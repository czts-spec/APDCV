/**
 * Е7-12 — ВЧ C–V (1 МГц) в совмещённом опыте QS+HF (METHOD.pdf).
 *
 * У Е7-12 СОБСТВЕННЫЙ VISA-ресурс — отдельный USB-КОП адаптер UsbGpib V2
 * (VID 0x03EB, PID 0x2065), НЕ ресурс SMU B2910BL: два прибора = две
 * независимые VISA-сессии; КОП-адрес 1..30 задаётся адаптеру командой !addr.
 *
 * Протокол — из E712_GUI_v1_5_0.py (табл. 5/6 ТО 2.724.011), ТОЛЬКО режим CG;
 * логика и GUI того скрипта не используются — только адресация прибора:
 *   - адаптер UsbGpib V2 (xyphro): VID 0x03EB, PID 0x2065;
 *     «!addr N» — установка КОП-адреса; «!autoid off» — обязательно, иначе
 *     адаптер шлёт «*IDN?» КАК ДАННЫЕ и портит регистры прибора;
 *   - интерфейсные команды (табл. 6, только с линией УП/ATN):
 *     ЗАП = GET → instr.assert_trigger(); СБУ = DCL → instr.clear();
 *   - байты данных (табл. 5): CG = 0x03; уровень 0x14 (×1) / 0x10 (×0.1);
 *     пределы 0x20 (АВТ), 0x2E…0x2A (пределы 1…5);
 *     селекторы ОЗУ 0x38 (РС — реактивная, Cp) и 0x30 (АС — активная, Gp);
 *   - вывод: ASCII «[±]N.NNNN E [±]NN[единица]», 11 байт, конец = КП (EOI),
 *     значение = мантисса × 10^порядок в единицах СИ (Ф, См);
 *   - ОЗУ отдаёт прошлый отсчёт: свежесть гарантируется ЗАП + чтением
 *     по handshake (паспортное время цикла 0.15…0.5 с).
 *
 * СМЕЩЕНИЕ ОТ Е7-12 НИКОГДА НЕ ИСПОЛЬЗУЕТСЯ: байты вида смещения (0x48/0x40)
 * и разрядов значения (0x5x/0x6x/0x7x) включены в E712_FORBIDDEN_BYTES и
 * блокируются драйвером; смещение подаёт B2910BL через штатный вход Е7-12
 * (METHOD §2; 20 кОм — в DC-ветви, НЕ в тракте 1 МГц).
 *
 * Штатная коррекция электрической длины фикстуры Е7-12 уже входит в результат
 * (METHOD §10: «Не следует повторно вычитать компенсированную оснастку»).
 */

import { fastCapacitance, breakdownCurrent } from "./model";
import {
  E712_FREQUENCY_HZ,
  type Direction,
  type DutModel,
  type E712Config,
  type E712Level,
  type E712Range,
} from "./types";

// ============================== Коды протокола (табл. 5/6) ==============================

export const E712_MODE_CG = 0x03; // ёмкость, параллельная схема (C‖G)

export const E712_LEVEL_CODES: Record<E712Level, number> = {
  x1: 0x14, // высокий уровень (1.0 В)
  "x0.1": 0x10, // низкий уровень (0.1 В)
};

export const E712_RANGE_CODES: Record<E712Range, number> = {
  AUTO: 0x20,
  1: 0x2e,
  2: 0x2d,
  3: 0x2c,
  4: 0x2b,
  5: 0x2a,
};

export const E712_OUT_PC = 0x38; // вывод РС — реактивная составляющая (Cp, ОЗУ Мс15)
export const E712_OUT_AC = 0x30; // вывод АС — активная составляющая (Gp, ОЗУ Мс16)

/** Адаптер UsbGpib V2 (xyphro). */
export const USB_GPIB_V2_VID = 0x03eb;
export const USB_GPIB_V2_PID = 0x2065;

/**
 * Байты смещения Е7-12 (группы 0x4_/0x5_/0x6_/0x7_ табл. 5) — ЗАПРЕЩЕНЫ:
 * смещение от Е7-12 никогда не используется (METHOD §2), блокируются драйвером.
 */
export const E712_FORBIDDEN_BYTES: ReadonlySet<number> = new Set<number>([
  0x48, 0x40, // вид смещения U/I
  ...Array.from({ length: 10 }, (_, d) => 0x50 + d), // 1-й разряд (десятые)
  ...Array.from({ length: 10 }, (_, d) => 0x60 + d), // 2-й разряд (единицы)
  ...Array.from({ length: 4 }, (_, d) => 0x70 + d), // 3-й разряд (десятки 0..3)
]);

/** Белый список байтов ДАННЫХ для режима CG (без байтов смещения). */
export function e712AllowedBytes(): Set<number> {
  return new Set<number>([
    E712_MODE_CG,
    ...Object.values(E712_LEVEL_CODES),
    ...Object.values(E712_RANGE_CODES),
    E712_OUT_PC,
    E712_OUT_AC,
  ]);
}

/** Валидация паспорта Е7-12. Бросает Error — маршрут /api/run вернёт 400. */
export function validateE712(e712: E712Config): void {
  const bad = (msg: string): never => {
    throw new Error(msg);
  };
  if (!e712 || typeof e712 !== "object") bad("Invalid E7-12 passport");
  if (
    !Number.isInteger(e712.gpibAddr) || e712.gpibAddr < 1 || e712.gpibAddr > 30
  ) {
    bad("E7-12 GPIB address must be an integer 1..30");
  }
  // Собственный VISA-ресурс Е7-12 — опционален (пусто = автопоиск UsbGpib V2).
  // Отсутствующее поле (старые снимки/запросы) трактуется как автопоиск.
  const visaResource: unknown = (e712 as { visaResource?: unknown }).visaResource ?? "";
  if (typeof visaResource !== "string" || /\s/.test(visaResource)) {
    bad(
      "E7-12 VISA resource must be a string without whitespace (empty = auto-discovery of the UsbGpib V2 adapter); " +
        "this is the E7-12's own resource, not the B2910BL SMU resource",
    );
  }
  if (e712.level !== "x0.1" && e712.level !== "x1") bad("E7-12 level must be x0.1 or x1");
  const ranges: E712Range[] = ["AUTO", 1, 2, 3, 4, 5];
  if (!ranges.includes(e712.range)) bad("E7-12 range must be AUTO or 1..5");
  if (
    !Number.isInteger(e712.averages) || e712.averages < 1 || e712.averages > 100
  ) {
    bad("E7-12 averages must be an integer 1..100");
  }
  if (!(e712.cycleTime_s >= 0.05) || !(e712.cycleTime_s <= 5)) {
    bad("E7-12 cycle time must be 0.05…5 s (spec: 0.15…0.5 s)");
  }
  if (!(e712.timeBoundS_s >= 0)) bad("Sync bound timeBoundS_s must be ≥ 0");
  if (!(e712.vacRms_V > 0)) bad("Vac on the DUT must be > 0");
  if (!(e712.rBias_ohm >= 0)) bad("rBias_ohm must be ≥ 0 (0 = no V_DUT reconstruction)");
  if (!(e712.uC_rel >= 0) || !(e712.uGAbs_S >= 0)) {
    bad("E7-12 uncertainties must not be negative");
  }
}

// ============================== ВЧ-адмитанс модели DUT ==============================

export interface HfAdmittance {
  g_S: number; // Gp = Re Y — параллельная проводимость
  b_S: number; // B = Im Y > 0 — положительная B для ёмкости (METHOD §9)
  cP_F: number; // Cp = B/ω — параллельный эквивалент (НЕ Cs)
}

/**
 * Малосигнальный адмитанс модели DUT на частоте ω в рабочей точке vD:
 *   Y(ω) = G + jω·C_fast(vD) + Σ_m jω·C_m/(1 + jω·τ_m)
 * — точный линейный анализ цепи (Cp — параллельный эквивалент, §9).
 * G включает малосигнальную проводимость мягкого пробоя (ДЕМО защиты):
 * d(i_bd)/dV = i_bd/bdWidth_V.
 * Сопротивление 20 кОм в DC-ветви в тракт 1 МГц НЕ входит (METHOD §2).
 */
export function hfAdmittance(dut: DutModel, vD: number, omega: number): HfAdmittance {
  // Быстрая ветвь: jω·C_fast(vD)
  const gSmall =
    dut.g_S + (dut.bdG_S > 0 && dut.bdStart_V > 0 && dut.bdWidth_V > 0
      ? breakdownCurrent(vD, dut) / dut.bdWidth_V
      : 0);
  let re = gSmall;
  let im = omega * fastCapacitance(vD, dut);
  // Релаксационные ветви: jωC/(1 + jωτ) = (ω²Cτ + jωC)/(1 + (ωτ)²)
  // (Re → C/τ при ωτ ≫ 1 — размерность См; Im → ωC·(1+(ωτ)²)⁻¹)
  for (const br of dut.branches) {
    const wTau = omega * br.tau_s;
    const denom = 1 + wTau * wTau;
    re += (wTau * wTau * br.c_F) / denom / br.tau_s;
    im += (omega * br.c_F) / denom;
  }
  return { g_S: re, b_S: im, cP_F: im / omega };
}

// ============================== Реконструкция V_DUT (§11) ==============================

export interface BiasEndpoint {
  vSource_V: number; // выход B2910BL (V_S)
  iBias_A: number; // установившийся DC-ток через R
  vDut_V: number; // V_DUT = V_S − R·iBias
}

/**
 * Установившаяся рабочая точка DUT при источнике vSource через R (METHOD §2, §11):
 *   iBias = G·vD + i_bd(vD) + Σ_m C_m·(vD − x_m)/τ_m   (ёмкости в установившемся
 *   режиме не проводят: DC-ток дают только утечка — в т.ч. мягкий пробой — и
 *   недорелаксировавшие ветви)
 *   vD = vSource − R·iBias
 * Линейно по vD без i_bd → прямое решение; член мягкого пробоя i_bd(vD) —
 * неподвижная точка (сжимающее отображение: R·(di_bd/dV) ≪ 1+R·k), 12 итераций.
 */
export function biasEndpoint(
  dut: DutModel,
  x: number[],
  vSource: number,
  rBias: number,
): BiasEndpoint {
  let k = dut.g_S; // коэффициент при vD
  let s = 0; // свободный член (вклад состояния ветвей)
  for (let m = 0; m < dut.branches.length; m++) {
    const br = dut.branches[m];
    const xm = m < x.length ? x[m] : vSource;
    k += br.c_F / br.tau_s;
    s -= (br.c_F * xm) / br.tau_s;
  }
  // vD·(1 + R·k) = vSource − R·(s + i_bd(vD)) — итерации по i_bd
  const denom = 1 + rBias * k;
  let vD = (vSource - rBias * s) / denom;
  for (let it = 0; it < 12; it++) {
    const iBd = breakdownCurrent(vD, dut);
    const vNext = (vSource - rBias * (s + iBd)) / denom;
    if (Math.abs(vNext - vD) < 1e-15 * (1 + Math.abs(vD))) {
      vD = vNext;
      break;
    }
    vD = vNext;
  }
  const iBias = k * vD + s + breakdownCurrent(vD, dut);
  return { vSource_V: vSource, iBias_A: iBias, vDut_V: vD };
}

// ============================== Чтение Е7-12 (симуляция) ==============================

/**
 * Квантование показания Е7-12: мантисса 5 цифр × 10^порядок
 * (формат вывода «[±]N.NNNN E [±]NN[ед.]», E712_GUI_v1_5_0.py: decode_measurement).
 */
export function quantize5(value: number): number {
  if (!isFinite(value) || value === 0) return value;
  const abs = Math.abs(value);
  const exp = Math.floor(Math.log10(abs));
  const scale = Math.pow(10, exp - 4); // 5 значащих цифр
  const mantissa = Math.round(abs / scale);
  let q = mantissa * scale;
  if (mantissa >= 100000) q = Math.pow(10, exp + 1); // перенос разряда 99999→100000
  return value < 0 ? -q : q;
}

/** Множитель подавления 1 МГц прямоугольной апертурой (METHOD §8): |sin(πfT)/(πfT)|. */
export function apertureSuppression(aperture_s: number, freq_Hz = E712_FREQUENCY_HZ): number {
  const x = Math.PI * freq_Hz * aperture_s;
  if (Math.abs(x) < 1e-12) return 1;
  return Math.abs(Math.sin(x) / x);
}

// ============================== КОП-журнал для реального прогона ==============================

export interface KopLogStep {
  direction: Direction;
  step: number;
  vSourceNext_V: number;
  nTrigger: number; // GET-запусков (averages)
}

/**
 * Журнал КОП-обмена с Е7-12 для реального прогона (аналог .scpi для B2910BL).
 * Только адресация и режим CG из E712_GUI_v1_5_0.py; байты смещения отсутствуют.
 */
export function e712KopLog(cfg: E712Config, steps: KopLogStep[]): string {
  const hex = (b: number) => "0x" + b.toString(16).toUpperCase().padStart(2, "0");
  const lines: string[] = [];
  lines.push("' Е7-12 — КОП-журнал для реального прогона (только режим CG)");
  lines.push("' Протокол: E712_GUI_v1_5_0.py (табл. 5/6 ТО 2.724.011); адресация — UsbGpib V2");
  lines.push("' СМЕЩЕНИЕ ОТ Е7-12 НЕ ИСПОЛЬЗУЕТСЯ НИКОГДА: байты 0x48/0x40/0x5x/0x6x/0x7x запрещены;");
  lines.push("' смещение подаёт B2910BL через штатный вход Е7-12 (20 кОм в DC-ветви, METHOD §2).");
  lines.push("' Коррекция электрической длины фикстуры — штатная в Е7-12 (§10). Предел системы: 200 В (§12).");
  lines.push("");
  lines.push("' --- Подключение: СОБСТВЕННЫЙ VISA-ресурс Е7-12 — адаптер UsbGpib V2 (VID 03EB, PID 2065), pyvisa");
  lines.push("' Два прибора = две независимые VISA-сессии: ресурс Е7-12 НЕ является ресурсом SMU B2910BL.");
  const visaResource = (cfg.visaResource ?? "").trim();
  if (visaResource) {
    lines.push(`OPEN ${visaResource}  ' rm.open_resource(«${visaResource}») — собственный VISA-ресурс Е7-12`);
  } else {
    lines.push("' VISA-ресурс не задан — автопоиск адаптера UsbGpib V2 по VID 03EB / PID 2065");
  }
  lines.push(`!addr ${cfg.gpibAddr}`);
  lines.push("!autoid off");
  lines.push("' --- СБУ (DCL) — исходное состояние прибора (запись регистров не читается)");
  lines.push("<DCL>  ' instr.clear() — интерфейсная команда с ATN, НЕ байт данных");
  lines.push("");
  lines.push("' --- Настройка CG одним пакетом: режим, предел, уровень (табл. 5)");
  const rangeByte =
    cfg.range === "AUTO" ? E712_RANGE_CODES.AUTO : E712_RANGE_CODES[cfg.range];
  lines.push(
    `<DATA ${hex(E712_MODE_CG)}>  ' режим CG (C‖G, параллельная схема)`,
  );
  lines.push(`<DATA ${hex(rangeByte)}>  ' предел ${cfg.range === "AUTO" ? "АВТ" : cfg.range}`);
  lines.push(`<DATA ${hex(E712_LEVEL_CODES[cfg.level])}>  ' уровень ${cfg.level === "x1" ? "×1 (1.0 В)" : "×0.1 (0.1 В)"}`);
  lines.push("");
  lines.push("' --- На каждое плато шага: ЗАП (GET, с ATN) → чтение РС и АС по handshake до КП (EOI)");
  lines.push("' Формат ответа: 11 байт ASCII «[±]N.NNNN E [±]NN[ед.]», значение в СИ (Ф, См).");
  for (const st of steps) {
    lines.push(
      `' шаг ${st.step} (${st.direction === "forward" ? "прямой" : "обратный"} ход): плато V_S = ${st.vSourceNext_V} В`,
    );
    for (let n = 1; n <= st.nTrigger; n++) {
      lines.push(`<GET>  ' ЗАП — запуск цикла измерения (счётчик тактов → 0)`);
      lines.push(`<DATA ${hex(E712_OUT_PC)}>  ' вывод РС — Cp (ОЗУ Мс15)`);
      lines.push(`<READ 11>  ' чтение 11 байт до EOI`);
      lines.push(`<DATA ${hex(E712_OUT_AC)}>  ' вывод АС — Gp (ОЗУ Мс16)`);
      lines.push(`<READ 11>  ' чтение 11 байт до EOI`);
    }
  }
  lines.push("");
  lines.push("' --- Завершение: СБУ (DCL); выход адаптера — закрыть VISA-сессию");
  lines.push("<DCL>");
  return lines.join("\n") + "\n";
}
