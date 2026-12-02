/**
 * Генератор SCPI-скрипта для Keysight B2910BL.
 *
 * Команды сверены с документами foundation:
 *  - docs/foundation/quasi_static_cv_B2910BL.md (минимальная последовательность sweep);
 *  - docs/foundation/B2900B-BL-Programming-Guide.txt (Edition 1):
 *      :SENS:FUNC / :SENS:REM / :SENS:CURR:PROT / :SENS:CURR:RANG:AUTO /
 *      :SENS:CURR:NPLC / :SOUR:FUNC:MODE / :SOUR:VOLT:MODE SWE|FIX /
 *      :SOUR:VOLT:STAR|STOP|STEP|POIN / :SOUR:SWE:DIR|STA|SPAC|RANG /
 *      :SOUR:VOLT:TRIG (уровень по триггеру) / :SOUR:LIST:VOLT /
 *      :TRIG:SOUR TIM / :TRIG:TIM / :TRIG:COUN / :TRIG:TRAN:DEL / :TRIG:ACQ:DEL /
 *      :SYST:TIME:TIM:COUN:RES:AUTO / :OUTP / :INIT:IMM / *WAI /
 *      :FETC:ARR:CURR? / *CAL? / *TST?
 *  Автоzero и измерительные фильтры — сверять по SCPI Command Reference (§14 №7).
 *
 * РАМПА С ВЫНОСОМ: физическая развёртка шире отчётного участка [V_нач, V_кон]
 * на guardSteps шагов с каждой стороны (RampConfig): скользящее среднее и
 * скорость на границах полны, а не усечены. Защитные шаги помечаются в
 * комментариях скрипта и в журнал идут с isGuard.
 *
 * ЗАЩИТА Е7-12 (пробой DUT): в пошаговом режиме (протокол B) после КАЖДОГО шага
 * управляющая программа читает токи, оценивает установившуюся утечку (хвост
 * апертур) и ведёт причинный детектор: МНК-полином I(V) порядка 2/3 по окну
 * windowSteps шагов; срабатывание = a_p > k·σ(a_p) (σ — стандартная ошибка из
 * остатков); подтверждение confirmWindows окон подряд → ОДНОКРАТНЫЙ РАЗВОРОТ
 * рампы (не блокировка: блокировка либо сорвёт измерение, либо оставит DUT под
 * опасным смещением). Повторное подтверждение на обратном ходу (после grace)
 * → вердикт «DUT повреждён», ускоренный возврат уровнями без измерений.
 */

import type { E712Config, MeasurementConfig, ScpiRequest, ScpiResult } from "./types";
import { apertureFromConfig, apertureTimes } from "./smu";
import { SYSTEM_V_LIMIT_V, buildRampPlan, type RampPlan } from "./protection";

function fmt(x: number): string {
  if (!isFinite(x)) return "NaN";
  // Компактная научная запись без лишних нулей: 0.05, 2E-3, 1E-6
  const s = x.toPrecision(9);
  const n = Number(s);
  if (Number.isInteger(n) && Math.abs(n) < 1e15) return String(n);
  return String(n).replace("e", "E");
}

function nplcOf(cfg: MeasurementConfig): { value: number; note: string } {
  // :SENS:CURR:NPLC — число периодов сети; aperture_s пересчитывается через
  // фактическую частоту сети (§5: «aperture либо NPLC и фактическая частота сети»).
  const aperture = apertureFromConfig(cfg);
  const nplc = cfg.apertureMode === "nplc" ? cfg.nplc : aperture * cfg.lineFreq_Hz;
  return {
    value: Math.round(nplc * 1e6) / 1e6,
    note: `апертура ≈ ${(aperture * 1e3).toPrecision(4)} мс при ${cfg.lineFreq_Hz} Гц`,
  };
}

/** Период шага из расписания (тот же, что в движке): апертуры + выдержка плато ВЧ. */
function schedulePeriodOf(cfg: MeasurementConfig, e712?: E712Config | null): number {
  const { a: winA, b: winB } = apertureTimes(cfg);
  const isProtoB = cfg.protocol === "aperture_charge";
  const tHfHold = e712
    ? 2 * e712.timeBoundS_s + Math.max(1, Math.round(e712.averages)) * e712.cycleTime_s
    : 0;
  return (
    (isProtoB ? Math.max(winB[winB.length - 1], cfg.tranDelay_s + cfg.tranTime_s) : cfg.trigInterval_s) +
    tHfHold
  );
}

interface RampContext {
  plan: RampPlan;
  points: number[]; // плато ветви (текущего направления) в порядке движения
}

/** План рампы и точки ветви (с выносом guardSteps шагов за обе границы). */
function rampContext(req: ScpiRequest): RampContext {
  const cfg = req.config;
  const plan = buildRampPlan(cfg, schedulePeriodOf(cfg, req.e712));
  const g = plan.guardSteps;
  const vStep = plan.vStepUsed_V;
  const tFwd = Math.sign(cfg.vEnd_V - cfg.vStart_V) >= 0 ? 1 : -1;
  const fwdFrom = cfg.vStart_V - g * vStep * tFwd;
  const fwdTo = cfg.vEnd_V + g * vStep * tFwd;
  const from = req.direction === "forward" ? fwdFrom : fwdTo;
  const to = req.direction === "forward" ? fwdTo : fwdFrom;
  const points: number[] = [];
  {
    const dir = Math.sign(to - from) || 1;
    let v = from;
    points.push(v);
    while (Math.abs(to - v) > vStep * 0.5) {
      v += dir * vStep;
      if ((dir > 0 && v > to) || (dir < 0 && v < to)) v = to;
      points.push(v);
      if (points.length > 100000) break;
    }
    if (points[points.length - 1] !== to) points.push(to);
  }
  return { plan, points };
}

/** Комментарий-шапка рампы: режим, скорость, вынос, отчётный участок. */
function rampHeaderLines(ctx: RampContext): string[] {
  const p = ctx.plan;
  const out: string[] = [];
  out.push("' === РАМПА (явный выбор режима задания) ===");
  if (p.mode === "rate") {
    out.push(`' Режим «скорость — вход»: ${fmt(p.requestedRate_V_per_s)} В/с; ΔV = скорость × период шага`);
    out.push(`'   период шага (расписание) = ${fmt(p.stepPeriod_s)} с → ΔV = ${fmt(p.vStepUsed_V)} В (производная)`);
  } else {
    out.push(`' Режим «шаг и скорость — входы»: ΔV = ${fmt(p.vStepUsed_V)} В, скорость ${fmt(p.requestedRate_V_per_s)} В/с`);
    out.push(
      `'   требуемый период = ΔV/скорость = ${fmt(p.vStepUsed_V / p.requestedRate_V_per_s)} с; ` +
        `расписание ${fmt(p.stepPeriod_s)} с${p.rateAchieved ? "" : " → фактическая скорость НИЖЕ заданной (расписание длиннее)"}`,
    );
  }
  out.push(`' Фактическая скорость: ${fmt(p.achievedRate_V_per_s)} В/с`);
  out.push(
    `' ВЫНОС: ${p.guardSteps} шагов за отчётный участок [${fmt(p.reportedLow_V)} … ${fmt(p.reportedHigh_V)}] В → ` +
      `физическая рампа [${fmt(p.physicalLow_V)} … ${fmt(p.physicalHigh_V)}] В`,
  );
  out.push("' Зачем: скользящее среднее (центрированное окно) и скорость на ГРАНИЦАХ отчётного");
  out.push("' участка должны быть полны — без выноса измерение у границ искажено. Защитные шаги");
  out.push("' исполняются и измеряются (окно без них неполно), в журнал идут с признаком isGuard.");
  if (p.clippedLow || p.clippedHigh) {
    out.push(`' ! Вынос ограничен пределом системы ±${fmt(SYSTEM_V_LIMIT_V)} В (METHOD §12) — окно СС на границе усечено`);
  }
  out.push("");
  return out;
}

/** Комментарий-шапка защиты Е7-12 (детектор + разворот + вердикт). */
function protectionHeaderLines(cfg: MeasurementConfig): string[] {
  const pr = cfg.protection;
  const out: string[] = [];
  out.push("' === ЗАЩИТА Е7-12 (пробой DUT) — ПО ДАННЫМ SMU, только программная ===");
  out.push("' Аппаратная защита в ВЧ-тракте невозможна (любой элемент на 1 МГц искажает измерение");
  out.push("' либо сложнее самого Е7-12). Единственный датчик DC-утечки — B2910BL: у Е7-12 защиты нет,");
  out.push("' di/dt при пробое DUT на 1 МГц пропускает огромный ток через мосты и губит прибор.");
  out.push("' Поэтому ограничение тока предусмотрено ЗАРАНЕЕ — программной политикой разворота.");
  if (!pr || !pr.enabled) {
    out.push("' !!! ЗАЩИТА ВЫКЛЮЧЕНА (protection.enabled = false) — по решению оператора.");
    out.push("");
    return out;
  }
  const d = pr.detector;
  out.push(`' Детектор (после КАЖДОГО шага, непрерывно): установившаяся утечка L_k = оценка хвоста апертур;`);
  out.push(
    `'   причинное окно ${d.windowSteps} шагов (только прошедшие измерения — будущее ждать нельзя);`,
  );
  out.push(`'   МНК-полином I(V) порядка ${d.order} (пробой — НЕлинейный процесс: 2-я/3-я производная, не 1-я);`);
  out.push(`'   срабатывание окна = a_${d.order} > ${fmt(d.significance_k)}·σ(a_${d.order}) (σ — стандартная ошибка из остатков МНК:`);
  out.push("'   самонормировка под шум — аналитический порог под каждый DUT не нужен); линейная утечка a₂≈0 — не срабатывает;");
  out.push(`'   подтверждение ${d.confirmWindows} окнами подряд — устойчивость к случайным шумам.`);
  out.push("' СРАБОТОВАНИЕ → ОДНОКРАТНЫЙ РАЗВОРОТ РАМПЫ, НЕ БЛОКИРОВКА: блокировка либо сорвёт измерение");
  out.push("' без результата, либо оставит DUT под опасным смещением (SMU держит последнюю точку).");
  out.push("' Разворот немедленно возвращает смещение и сохраняет результат: прямая ветвь до точки");
  out.push("' разворота + обратная от неё. Вердикт «DUT повреждён» — когда окно ушло ЗА область");
  out.push("' пробоя (ниже самой ранней точки срабатывания прямого хода на ширину окна), а производная");
  out.push("' не успокаивается и там: ускоренный возврат уровнями БЕЗ измерений (управляемое");
  out.push("' завершение, не блокировка).");
  out.push("' σ(a_p) — из остатков МНК ПЛЮС аналитический этаж от неопределённости оценки утечки u(L_k):");
  out.push("' при малом числе степеней свободы остаточная оценка случайно занижается и даёт ложные");
  out.push("' срабатывания на шуме; этаж это исключает.");
  out.push("' ВЧ-измерения (ЗАП Е7-12) продолжаются на плато обратной ветви; при вердикте — прекращаются.");
  out.push("");
  return out;
}

/** Пометка защитного шага в комментариях скрипта. */
function guardComment(cfg: MeasurementConfig, ctx: RampContext, vPrev: number, vNext: number): string {
  const mid = (vPrev + vNext) / 2;
  const outside = mid < ctx.plan.reportedLow_V - 1e-9 || mid > ctx.plan.reportedHigh_V + 1e-9;
  if (!outside) return "";
  return `  ' [ЗАЩИТНЫЙ ШАГ — вне отчётного участка ${fmt(ctx.plan.reportedLow_V)}…${fmt(ctx.plan.reportedHigh_V)} В; в журнал с isGuard]`;
}

/** Протокол A — линейная развёртка (метод Куна на staircase sweep). */
function protocolA(req: ScpiRequest): { lines: string[]; commands: { cmd: string; comment: string }[] } {
  const cfg = req.config;
  const { value: nplc, note: nplcNote } = nplcOf(cfg);
  const ctx = rampContext(req);
  const rev = req.direction === "reverse";
  const lines: string[] = [];

  lines.push("*RST", "*CLS");
  lines.push(':OUTP OFF', "");
  lines.push("' --- Измерение тока (quasi_static_cv_B2910BL.md)");
  lines.push(':SENS:FUNC "CURR"');
  lines.push(":SENS:REM ON  ' 4-проводная схема; для 2-проводной — OFF (§4)");
  lines.push(`:SENS:CURR:PROT ${fmt(cfg.iCompliance_A)}  ' compliance: по DUT, не по максимуму SMU (§4)`);
  if (cfg.iRangeMode === "auto") {
    lines.push(":SENS:CURR:RANG:AUTO ON");
  } else {
    lines.push(`:SENS:CURR:RANG ${fmt(cfg.iRange_A)}  ' фиксированный диапазон`);
  }
  lines.push(`:SENS:CURR:NPLC ${fmt(nplc)}  ' ${nplcNote}`);
  lines.push("");
  lines.push(...rampHeaderLines(ctx));
  lines.push("' --- Источник напряжения: линейная развёртка (физическая рампа с выносом)");
  lines.push(":SOUR:FUNC:MODE VOLT");
  lines.push(":SOUR:VOLT:MODE SWE");
  const nPoints = ctx.points.length;
  if (rev) {
    lines.push(`:SOUR:VOLT:STAR ${fmt(ctx.points[nPoints - 1])}`);
    lines.push(`:SOUR:VOLT:STOP ${fmt(ctx.points[0])}`);
    lines.push(":SOUR:SWE:DIR DOWN  ' обратный ход (от физического конца к началу)");
  } else {
    lines.push(`:SOUR:VOLT:STAR ${fmt(ctx.points[0])}`);
    lines.push(`:SOUR:VOLT:STOP ${fmt(ctx.points[nPoints - 1])}`);
    lines.push(":SOUR:SWE:DIR UP  ' прямой ход (от физического начала к концу)");
  }
  lines.push(
    `:SOUR:VOLT:STEP ${fmt(ctx.plan.vStepUsed_V)}  ' ΔV ${ctx.plan.mode === "rate" ? "(производный: скорость × период)" : "(задан)"}`,
  );
  lines.push(`:SOUR:VOLT:POIN ${nPoints}  ' точек: отчётные + защитные (вынос ${ctx.plan.guardSteps} шагов с каждой стороны)`);
  lines.push(":SOUR:SWE:SPAC LIN  ' линейный шаг");
  lines.push(":SOUR:SWE:RANG FIX  ' диапазон источника не менять на развёртке");
  lines.push("");
  lines.push("' --- Триггерная модель: таймер, период точки = период ступени");
  lines.push(":TRIG:SOUR TIM");
  lines.push(
    `:TRIG:TIM ${fmt(cfg.trigInterval_s)}  ' T; скорость развёртки r = ΔV/T = ${fmt(ctx.plan.achievedRate_V_per_s)} В/с`,
  );
  lines.push(`:TRIG:COUN ${nPoints}  ' точек развёртки`);
  lines.push(`:TRIG:TRAN:DEL ${fmt(cfg.tranDelay_s)}`);
  lines.push("");
  lines.push(...protectionHeaderLines(cfg));
  lines.push("' ВНИМАНИЕ: аппаратная развёртка SWE необратима посреди — защита-разворот требует");
  lines.push("' пошагового управления (протокол B); для протокола A решение принимается по :FETC");
  lines.push("' после развёртки. Совмещённый опыт QS+HF (Е7-12) требует протокол B (METHOD §3).");
  lines.push("");
  lines.push(":OUTP ON");
  lines.push(":INIT:IMM");
  lines.push("*WAI");
  lines.push(":FETC:ARR:CURR?  ' массив токов: C_i = |I_i/(ΔV/T)| (Кун на staircase)");
  lines.push("' --> точки за границами [V_нач, V_кон] — ЗАЩИТНЫЕ: в отчёт не включать (isGuard в журнале §13)");
  lines.push(":OUTP OFF");

  const commands = [
    { cmd: "*RST / *CLS", comment: "сброс и очистка статусов" },
    { cmd: ':SENS:FUNC "CURR"', comment: "измеряемая величина — ток" },
    { cmd: ":SENS:REM ON", comment: "4-проводная схема (Kelvin); OFF — 2-проводная" },
    { cmd: ":SENS:CURR:PROT <А>", comment: "compliance — ограничение тока защиты DUT" },
    { cmd: ":SENS:CURR:RANG:AUTO ON | :SENS:CURR:RANG <А>", comment: "диапазон измерения тока" },
    { cmd: ":SENS:CURR:NPLC <n>", comment: "интегрирование: n периодов сети (апертура = n/lineFreq)" },
    { cmd: ":SOUR:FUNC:MODE VOLT", comment: "источник напряжения" },
    { cmd: ":SOUR:VOLT:MODE SWE", comment: "режим развёртки (staircase sweep)" },
    { cmd: ":SOUR:VOLT:STAR <В> / :STOP <В> / :STEP <В> / :POIN <n>", comment: "физическая рампа (с выносом) и шаг ΔV" },
    { cmd: ":SOUR:SWE:DIR UP|DOWN", comment: "направление (обратный ход)" },
    { cmd: ":SOUR:SWE:SPAC LIN", comment: "линейное распределение точек" },
    { cmd: ":SOUR:SWE:RANG FIX", comment: "диапазон источника фиксирован на развёртке" },
    { cmd: ":TRIG:SOUR TIM", comment: "источник триггера — таймер" },
    { cmd: ":TRIG:TIM <с>", comment: "интервал триггера (период ступени T)" },
    { cmd: ":TRIG:COUN <n>", comment: "число точек развёртки (отчётные + защитные)" },
    { cmd: ":TRIG:TRAN:DEL <с>", comment: "задержка изменения источника от триггера" },
    { cmd: ":OUTP ON / :INIT:IMM / *WAI", comment: "запуск и ожидание завершения" },
    { cmd: ":FETC:ARR:CURR?", comment: "чтение массива результатов" },
  ];
  return { lines, commands };
}

/** Протокол B — зарядовый (апертурный) регламент §7.2: :SOUR:VOLT:TRIG + :FETC:ARR. */
function protocolB(req: ScpiRequest): { lines: string[]; commands: { cmd: string; comment: string }[] } {
  const cfg = req.config;
  const { value: nplc, note: nplcNote } = nplcOf(cfg);
  const ctx = rampContext(req);
  const seq = ctx.points; // плато ветви в порядке движения (физическая рампа с выносом)
  const nSteps = seq.length - 1;
  const lines: string[] = [];
  const rev = req.direction === "reverse";

  lines.push("*RST", "*CLS");
  lines.push(':OUTP OFF', "");
  lines.push("' --- Измерение тока");
  lines.push(':SENS:FUNC "CURR"');
  lines.push(":SENS:REM ON");
  lines.push(`:SENS:CURR:PROT ${fmt(cfg.iCompliance_A)}  ' compliance по DUT (§4)`);
  if (cfg.iRangeMode === "auto") {
    lines.push(":SENS:CURR:RANG:AUTO ON");
  } else {
    lines.push(`:SENS:CURR:RANG ${fmt(cfg.iRange_A)}`);
  }
  lines.push(`:SENS:CURR:NPLC ${fmt(nplc)}  ' ${nplcNote}`);
  lines.push(":SYST:TIME:TIM:COUN:RES:AUTO ON  ' разрешение таймера (Programming Guide)");
  lines.push("");
  lines.push(...rampHeaderLines(ctx));
  lines.push(...protectionHeaderLines(cfg));
  lines.push("' --- Источник: фиксированный уровень, изменение по триггеру");
  lines.push(":SOUR:FUNC:MODE VOLT");
  lines.push(":SOUR:VOLT:MODE FIX");
  lines.push("");

  // Подготовка §7.1: начальный bias — физическое начало рампы (с выносом)
  lines.push(
    `' === Подготовка §7.1: preBias ${fmt(cfg.preBias_V)} В → физическое начало рампы ${fmt(seq[0])} В (вынос), выдержка ${fmt(cfg.preBiasDuration_s)} с ===`,
  );
  lines.push(":OUTP ON");
  lines.push(`:SOUR:VOLT ${fmt(cfg.preBias_V)}`);
  lines.push("' ... выдержка до критерия установления (|dI/dt| ≤ заданного) ...");
  lines.push(`:SOUR:VOLT ${fmt(seq[0])}  ' физическое начало рампы (защитные шаги ниже — часть окна СС)`);
  lines.push(`' ... выдержка ${fmt(cfg.preBiasDuration_s)} с ...`);
  lines.push("");

  // Защита: после каждого шага — детектор (комментарии-инструкция управляющей программе)
  const pr = cfg.protection;
  const detectorOn = pr && pr.enabled;
  const afterStepComment = (k: number): string[] => {
    if (!detectorOn) return [];
    const d = pr!.detector;
    return [
      `' --> ЗАЩИТА: окно ${d.windowSteps} шагов: МНК I(V) порядка ${d.order} по последним шагам (включая защитные);`,
      `'     срабатывание a_${d.order} > ${fmt(d.significance_k)}·σ(a_${d.order}); подтверждение ${d.confirmWindows} подряд → РАЗВОРОТ:`,
      `'     продолжить с уровня ${fmt(seq[k + 1])} В ОБРАТНО (шагами ${fmt(ctx.plan.vStepUsed_V)} В) до ${fmt(rev ? ctx.plan.physicalHigh_V : ctx.plan.physicalLow_V)} В;`,
      "'     разворот ОДНОКРАТНЫЙ; повторное подтверждение на обратном ходу после grace → DUT повреждён:",
      "'     ускоренный возврат уровнями БЕЗ измерений (:SOUR:VOLT на уровень и :OUTP OFF).",
    ];
  };

  const emitStep = (k: number) => {
    const vPrev = seq[k];
    const vNext = seq[k + 1];
    const gc = guardComment(cfg, ctx, vPrev, vNext);
    lines.push(`' === Шаг ${k + 1}/${nSteps}: ${fmt(vPrev)} В → ${fmt(vNext)} В ===${gc ? "" : ""}`);
    if (gc) lines.push(gc);
    lines.push(`:SOUR:VOLT ${fmt(vPrev)}  ' зафиксировать V_prev (наследуется от предыдущего шага)`);
    lines.push(`:SOUR:VOLT:TRIG ${fmt(vNext)}  ' уровень V_next — выводится по триггеру`);
    lines.push(":TRIG:SOUR TIM");
    lines.push(
      `:TRIG:TIM ${fmt(cfg.trigInterval_s)}  ' период апертур (период таймера ≠ апертура, §6)${
        ctx.plan.extraDwell_s > 0 ? `; + выдержка плато ${fmt(ctx.plan.extraDwell_s)} с (режим «шаг и скорость»)` : ""
      }`,
    );
    lines.push(`:TRIG:COUN ${cfg.trigCount}  ' апертур на шаг`);
    lines.push(`:TRIG:TRAN:DEL ${fmt(cfg.tranDelay_s)}  ' задержка источника`);
    lines.push(`:TRIG:ACQ:DEL ${fmt(cfg.acqDelay_s)}  ' задержка первой апертуры`);
    lines.push(":INIT:IMM");
    lines.push("*WAI");
    lines.push(":FETC:ARR:CURR?  ' средние токи апертур → строки журнала §13; хвост → утечка L_k");
    lines.push(...afterStepComment(k));
    lines.push("");
  };

  const maxEmit = 8;
  for (let k = 0; k < nSteps; k++) {
    if (k >= maxEmit) {
      lines.push(`' === Шаги ${maxEmit + 1}…${nSteps}: повторить блок для каждого перехода (включая ЗАЩИТНЫЕ за границами ${fmt(ctx.plan.reportedLow_V)}…${fmt(ctx.plan.reportedHigh_V)} В) ===`);
      lines.push("' === (V_prev наследуется от предыдущего шага; триггерная модель неизменна; защита — после каждого шага) ===");
      break;
    }
    emitStep(k);
  }

  lines.push("' === Завершение: безопасный возврат bias и разряд DUT (§7.3) ===");
  lines.push(`:SOUR:VOLT ${fmt(cfg.preBias_V)}`);
  lines.push("' ... безопасный разряд по выбранному протоколу ...");
  lines.push(":OUTP OFF");

  const commands = [
    { cmd: ":SYST:TIME:TIM:COUN:RES:AUTO ON", comment: "автоматическое разрешение таймера триггера" },
    { cmd: ":SOUR:VOLT:MODE FIX", comment: "фиксированный уровень источника" },
    { cmd: ":SOUR:VOLT <В>", comment: "немедленная установка уровня (V_prev, подготовка)" },
    { cmd: ":SOUR:VOLT:TRIG <В>", comment: "уровень по триггеру — синхронизация перехода с измерением" },
    { cmd: ":TRIG:ACQ:DEL <с>", comment: "задержка измерения от триггера (граница первого окна a_1)" },
    { cmd: ":INIT:IMM", comment: "запуск триггерной последовательности шага" },
    { cmd: ":FETC:ARR:CURR?", comment: "чтение N средних токов апертур шага (хвост → L_k детектора защиты)" },
  ];
  return { lines, commands };
}

export function generateScpi(req: ScpiRequest): ScpiResult {
  const cfg = req.config;
  const isA = (req.protocol ?? cfg.protocol) === "kuhn_staircase";
  const gen = isA ? protocolA(req) : protocolB(req);
  const lines = [...gen.lines];

  if (req.includeReverse) {
    const revReq: ScpiRequest = { ...req, direction: req.direction === "forward" ? "reverse" : "forward" };
    const genRev = isA ? protocolA(revReq) : protocolB(revReq);
    lines.push("");
    lines.push("' ============================================================");
    lines.push("' === ОБРАТНЫЙ ХОД (§7.3: с документированной историей на развороте) ===");
    lines.push("' === Если защита уже развернула рампу — обратный ход НАЧИНАЕТСЯ от точки разворота ===");
    lines.push("' ============================================================");
    lines.push(...genRev.lines);
  }

  const notes = [
    "Verify syntax and allowed values against the B2900B/BL SCPI Command Reference for the installed firmware version (methodology §14, No. 7).",
    "Autozero and measurement filters are set per the SCPI Command Reference — their syntax is not given in the Programming Guide (in the measurement passport §5 they are fixed by separate fields).",
    "*WAI blocks execution until completion; the VISA response time is not the time of the physical transition (§6).",
    "The timer period (:TRIG:TIM) is not equal to the aperture; the actual window boundaries [a_j, b_j] are recorded in the journal §13.",
    "The ramp is physically wider than the reporting interval by guardSteps steps on each side: the moving average and the rate at the boundaries are complete; guard steps go to the journal with isGuard and are excluded from the report.",
    "The E7-12 protection is software-only, driven by SMU data: an I(V) nonlinearity detector (least squares over a causal window, significance a_p > k·σ(a_p), confirmation) → one-shot ramp reversal; if it does not settle on the reverse sweep — verdict «DUT damaged» and accelerated return in steps without measurements.",
    "Commands verified against B2900B/BL Series Programming Guide, Edition 1 and quasi_static_cv_B2910BL.md (documents in docs/foundation/).",
    "Before the DUT, run the experiment on known C and RC references (§6) — the Verification panel.",
  ];

  return {
    script: lines.join("\n") + "\n",
    commands: gen.commands,
    notes,
  };
}
