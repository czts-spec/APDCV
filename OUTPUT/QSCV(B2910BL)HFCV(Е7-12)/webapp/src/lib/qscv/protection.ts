/**
 * Рампа с выносом и защита Е7-12 (разворот рампы по производной утечки).
 *
 * РАМПА. Задаётся тремя числами: V_нач, V_кон, скорость — способ задания шага
 * выбирается ЯВНО в конкретном измерении (RampConfig.mode):
 *  - "rate": скорость — вход; ΔV = скорость × период шага (период задаётся
 *    измерительным расписанием) — производная величина;
 *  - "step": ΔV и скорость — входы; требуемый период = ΔV/скорость; расписание
 *    длиннее → фактическая скорость ниже заданной (RAMP_RATE_UNACHIEVABLE).
 *
 * Физически исполняемая рампа ШИРЕ отчётного участка [V_нач, V_кон] на
 * guardSteps шагов с каждой стороны: тогда скользящее среднее (центрированное
 * окно) и оценка скорости в граничных точках ПОЛНЫ, а не усечены — без выноса
 * измерение у границ искажено. Защитные шаги исполняются и измеряются
 * (иначе окно не из чего строить), в журнал идут с признаком isGuard.
 * Вынос, упирающийся в предел системы ±200 В (METHOD §12), ограничивается
 * (RAMP_GUARD_CLIPPED).
 *
 * ЗАЩИТА. Пробой DUT — нелинейный процесс: детектор строится на 2-й или 3-й
 * производной I(V) (кривизна), НЕ на 1-й. Единственный датчик DC-утечки —
 * B2910BL (Е7-12 утечку не видит в принципе); аппаратная защита невозможна.
 * Окно ПРИЧИННОЕ: только прошедшие измерения (будущее ждать нельзя).
 * Шумодавка — не абсолютный порог, а ЗНАЧИМОСТЬ: МНК-полином I(V) по окну,
 * коэффициент a_p сравнивается со своей стандартной ошибкой σ(a_p) из
 * остатков: срабатывание = a_p > k·σ(a_p) (верный знак включён — k, σ > 0).
 * Линейная утечка: a₂ ≈ 0 — не срабатывает. Подтверждение: confirmWindows
 * окон подряд — устойчивость к случайным шумам.
 *
 * СРАБОТОВАНИЕ → ОДНОКРАТНЫЙ РАЗВОРОТ РАМПЫ, не блокировка: блокировка либо
 * сорвёт измерение без результата, либо оставит DUT под опасным смещением
 * (SMU держит последнюю запрограммированную точку). Разворот немедленно
 * возвращает смещение и сохраняет результат: прямая ветвь до точки
 * разворота + обратная от неё. Если производная не успокаивается и на
 * обратном ходу (после выдержки grace-шагов, пока окно не уйдёт ниже
 * области пробоя) — вердикт «DUT повреждён», ускоренный возврат к началу
 * (управляемое завершение, не блокировка).
 */

import type {
  BreakthroughProbe,
  DetectorConfig,
  MeasurementConfig,
  RampInfo,
  RampMode,
} from "./types";

/** Предел системы по напряжению, В (METHOD §12). */
export const SYSTEM_V_LIMIT_V = 200;

// ============================== План рампы ==============================

export interface RampPlan {
  mode: RampMode;
  vStepUsed_V: number; // ΔV (в режиме "rate" — производный)
  stepPeriod_s: number; // период шага (с учётом выдержки режима "step")
  extraDwell_s: number; // выдержка плато сверх расписания (режим "step")
  guardSteps: number; // вынос в шагах с каждой стороны
  reportedLow_V: number; // отчётный участок [low, high] = [V_нач, V_кон]
  reportedHigh_V: number;
  physicalLow_V: number; // физические границы рампы (с выносом, после ограничения ±200 В)
  physicalHigh_V: number;
  clippedLow: boolean;
  clippedHigh: boolean;
  requestedRate_V_per_s: number;
  achievedRate_V_per_s: number;
  rateAchieved: boolean;
}

/**
 * План рампы по паспорту программы и периоду шага из измерительного расписания.
 * Бросает Error с сообщением (маршрут /api/run вернёт 400).
 */
export function buildRampPlan(cfg: MeasurementConfig, schedulePeriod_s: number): RampPlan {
  if (!(schedulePeriod_s > 0)) {
    throw new Error("Schedule step period must be > 0 s");
  }
  const ramp = cfg.ramp;
  if (!ramp || typeof ramp !== "object") throw new Error("Invalid ramp configuration");
  const rate = ramp.rate_V_per_s;
  if (!(rate > 0)) throw new Error("Ramp rate must be > 0 V/s");
  const g = Math.round(ramp.guardSteps);
  if (!Number.isInteger(g) || g < 0 || g > 10) {
    throw new Error("Ramp guard guardSteps must be an integer 0..10 steps (typically 3–4)");
  }
  let vStep: number;
  let stepPeriod: number;
  let rateAchieved = true;
  if (ramp.mode === "rate") {
    // Скорость — вход; ΔV = скорость × период шага (расписание задаёт период).
    stepPeriod = schedulePeriod_s;
    vStep = rate * stepPeriod;
    if (!(vStep > 0)) {
      throw new Error("Ramp rate × step period yields non-positive ΔV — increase the rate");
    }
  } else {
    // ΔV и скорость — входы; требуемый период = ΔV/скорость.
    vStep = cfg.vStep_V;
    if (!(vStep > 0)) throw new Error("Step mode (ΔV and rate as inputs): vStep_V must be > 0");
    const desiredPeriod = vStep / rate;
    stepPeriod = Math.max(schedulePeriod_s, desiredPeriod);
    rateAchieved = desiredPeriod >= schedulePeriod_s * (1 - 1e-12);
  }
  // Выравнивание шага: отчётный участок [V_нач, V_кон] делится на ЦЕЛОЕ число
  // равных шагов, последняя точка точно V_кон — без частичного шага на краю рампы.
  const span = Math.abs(cfg.vEnd_V - cfg.vStart_V);
  if (span > 0 && vStep > 0) {
    const nReported = Math.max(1, Math.round(span / vStep));
    vStep = span / nReported;
  }
  const low = Math.min(cfg.vStart_V, cfg.vEnd_V);
  const high = Math.max(cfg.vStart_V, cfg.vEnd_V);
  let physLow = low - g * vStep;
  let physHigh = high + g * vStep;
  const clippedLow = physLow < -SYSTEM_V_LIMIT_V;
  const clippedHigh = physHigh > SYSTEM_V_LIMIT_V;
  if (clippedLow) physLow = -SYSTEM_V_LIMIT_V;
  if (clippedHigh) physHigh = SYSTEM_V_LIMIT_V;
  return {
    mode: ramp.mode,
    vStepUsed_V: vStep,
    stepPeriod_s: stepPeriod,
    extraDwell_s: Math.max(0, stepPeriod - schedulePeriod_s),
    guardSteps: g,
    reportedLow_V: low,
    reportedHigh_V: high,
    physicalLow_V: physLow,
    physicalHigh_V: physHigh,
    clippedLow,
    clippedHigh,
    requestedRate_V_per_s: rate,
    achievedRate_V_per_s: vStep / stepPeriod,
    rateAchieved,
  };
}

/** Сводка RampInfo из плана (для RunResult.rampInfo). */
export function rampInfoFromPlan(p: RampPlan): RampInfo {
  return {
    mode: p.mode,
    requestedRate_V_per_s: p.requestedRate_V_per_s,
    achievedRate_V_per_s: p.achievedRate_V_per_s,
    vStepUsed_V: p.vStepUsed_V,
    stepPeriod_s: p.stepPeriod_s,
    guardSteps: p.guardSteps,
    vPhysicalLow_V: p.physicalLow_V,
    vPhysicalHigh_V: p.physicalHigh_V,
    clippedLow: p.clippedLow,
    clippedHigh: p.clippedHigh,
    rateAchieved: p.rateAchieved,
    reportedLow_V: p.reportedLow_V,
    reportedHigh_V: p.reportedHigh_V,
  };
}

/**
 * Точки (плато) ветви от fromV к toV шагом vStep; последняя точка точно toV
 * (частичный шаг допустим — SMU может встать на произвольный уровень).
 *
 * Фантомный шаг: при точном делении пролёта накопление float оставляет
 * «остаток» ~1e-17 В — дописывать его отдельным шагом нельзя (шаг с
 * ΔV ≈ 0 даёт мусорное C = Q/ΔV): такой остаток прилипает к последней точке
 * (порог — относительный, МЗР-масштаба), честный частичный шаг — как раньше.
 */
export function branchPlateaus(fromV: number, toV: number, vStep: number): number[] {
  const pts = [fromV];
  const dir = Math.sign(toV - fromV);
  if (dir === 0 || !(vStep > 0)) return pts;
  let v = fromV;
  while (Math.abs(toV - v) > vStep * 0.5) {
    v += dir * vStep;
    if ((dir > 0 && v > toV) || (dir < 0 && v < toV)) v = toV;
    pts.push(v);
    if (pts.length > 100000) break; // защита от зацикливания
  }
  const last = pts[pts.length - 1];
  if (last !== toV) {
    const residue = Math.abs(toV - last);
    if (residue <= 1e-9 * Math.max(1, Math.abs(toV), vStep)) {
      pts[pts.length - 1] = toV; // вычислительный остаток: прилипить, шаг не плодить
    } else {
      pts.push(toV); // честный частичный шаг (доля шага)
    }
  }
  return pts;
}

/**
 * Шаг ветви защитный ⟺ его середина вне отчётного участка [V_нач, V_кон].
 * (Измерение шага относится к его плато/середине: защитные шаги — те, чьи
 * середины лежат за границами; их измерения идут в журнал с isGuard.)
 */
export function stepIsGuard(
  vPrev: number,
  vNext: number,
  reportedLow_V: number,
  reportedHigh_V: number,
): boolean {
  const mid = (vPrev + vNext) / 2;
  const tol = 1e-9;
  return mid < reportedLow_V - tol || mid > reportedHigh_V + tol;
}

// ============================== Детектор пробоя ==============================

/** Решение системы A·x = b методом Гаусса (m ≤ 4). */
function solveLinear(A: number[][], b: number[]): number[] | null {
  const m = b.length;
  const M = A.map((row, i) => [...row, b[i]]);
  for (let col = 0; col < m; col++) {
    let piv = col;
    for (let r = col + 1; r < m; r++) {
      if (Math.abs(M[r][col]) > Math.abs(M[piv][col])) piv = r;
    }
    if (Math.abs(M[piv][col]) < 1e-300) return null;
    [M[col], M[piv]] = [M[piv], M[col]];
    for (let r = 0; r < m; r++) {
      if (r === col) continue;
      const f = M[r][col] / M[col][col];
      for (let c = col; c <= m; c++) M[r][c] -= f * M[col][c];
    }
  }
  return M.map((row, i) => row[m] / row[i]);
}

/** Обратная матрица (m ≤ 4) через решение с единичными столбцами. */
function invert(A: number[][]): number[][] | null {
  const m = A.length;
  const cols: number[][] = [];
  for (let j = 0; j < m; j++) {
    const e = A.map((_, i) => (i === j ? 1 : 0));
    const x = solveLinear(A, e);
    if (!x) return null;
    cols.push(x);
  }
  return A.map((_, i) => cols.map((c) => c[i]));
}

/**
 * Детектор пробоя: причинное окно последних windowSteps измерений утечки,
 * МНК-полином I(V) порядка order, срабатывание = значимость a_p > k·σ(a_p).
 * σ(a_p) — НЕ только из остатков МНК (при малом числе степеней свободы
 * остаточная оценка случайно занижается и даёт ложные срабатывания на шуме):
 * σ²(a_p) = σ²_остатки + σ²_этаж, где этаж — аналитическое распространение
 * неопределённости оценки утечки u(L_k) через (XᵀX)⁻¹. Верный знак
 * суперлинейного роста включён в неравенство (k, σ > 0). Подтверждение —
 * confirmWindows окон подряд. Сброс окна — на границе ветвей (направление
 * меняется, МНК по немонотонной абсциссе бессмыслен).
 */
export class BreakthroughDetector {
  private vs: number[] = [];
  private is: number[] = [];
  private us: number[] = [];
  private confirm = 0;

  constructor(private readonly cfg: DetectorConfig) {}

  /** Сброс окна (начало ветви). */
  reset(): void {
    this.vs = [];
    this.is = [];
    this.us = [];
    this.confirm = 0;
  }

  /**
   * Добавить измерение: v — середина шага; iLeak — установившаяся утечка L_k;
   * uLeak — неопределённость оценки L_k (u хвоста апертур; 0 = неизвестна —
   * тогда σ(a_p) только из остатков).
   */
  push(v_V: number, iLeak_A: number, uLeak_A = 0): BreakthroughProbe {
    this.vs.push(v_V);
    this.is.push(iLeak_A);
    this.us.push(uLeak_A >= 0 && isFinite(uLeak_A) ? uLeak_A : 0);
    const W = Math.max(2, Math.round(this.cfg.windowSteps));
    while (this.vs.length > W) {
      this.vs.shift();
      this.is.shift();
      this.us.shift();
    }
    const p = this.cfg.order;
    const n = this.vs.length;
    const needed = p + 2; // σ(a_p) требует dof ≥ 1
    if (n < needed) {
      return {
        v_V,
        iLeak_A,
        aP: null,
        sigmaP: null,
        tStat: null,
        tripped: false,
        confirmCount: this.confirm,
        windowPoints: n,
      };
    }
    // Центрированные абсциссы — устойчивость МНК (кривизна инвариантна сдвигу).
    const vMean = this.vs.reduce((s, x) => s + x, 0) / n;
    const c = this.vs.map((x) => x - vMean);
    const m = p + 1;
    const X: number[][] = c.map((ci) => {
      const row = [1];
      for (let d = 1; d <= p; d++) row.push(Math.pow(ci, d));
      return row;
    });
    // Нормальные уравнения: a = (XᵀX)⁻¹ Xᵀ y
    const XtX: number[][] = Array.from({ length: m }, () => Array(m).fill(0));
    const Xty: number[] = Array(m).fill(0);
    for (let i = 0; i < n; i++) {
      for (let r = 0; r < m; r++) {
        Xty[r] += X[i][r] * this.is[i];
        for (let q = 0; q < m; q++) XtX[r][q] += X[i][r] * X[i][q];
      }
    }
    const a = solveLinear(XtX, Xty);
    const cov = invert(XtX);
    if (!a || !cov) {
      return {
        v_V,
        iLeak_A,
        aP: null,
        sigmaP: null,
        tStat: null,
        tripped: false,
        confirmCount: this.confirm,
        windowPoints: n,
      };
    }
    // σ(a_p): остатки МНК …
    let rss = 0;
    for (let i = 0; i < n; i++) {
      let fit = 0;
      for (let r = 0; r < m; r++) fit += a[r] * X[i][r];
      const res = this.is[i] - fit;
      rss += res * res;
    }
    const dof = n - m;
    const s2 = dof > 0 ? rss / dof : 0;
    const sigmaRes2 = s2 * cov[p][p];
    // … ПЛЮС аналитический этаж: распространение u(L_k) через (XᵀX)⁻¹
    // (max по окну — консервативно; без него при малом dof остаточная оценка
    // случайно занижается и шум даёт ложные срабатывания).
    let uMax = 0;
    for (const u of this.us) if (u > uMax) uMax = u;
    const sigmaFloor2 = uMax > 0 ? uMax * uMax * cov[p][p] : 0;
    const sigmaP = Math.sqrt(sigmaRes2 + sigmaFloor2);
    const aP = a[p];
    const tStat = sigmaP > 0 ? aP / sigmaP : null;
    // Срабатывание: суперлинейный рост (a_p > 0) и значимость a_p > k·σ(a_p).
    const tripped = aP > 0 && sigmaP > 0 && aP > this.cfg.significance_k * sigmaP;
    this.confirm = tripped ? this.confirm + 1 : 0;
    return {
      v_V,
      iLeak_A,
      aP,
      sigmaP,
      tStat,
      tripped,
      confirmCount: this.confirm,
      windowPoints: n,
    };
  }

  /** Подтверждённое срабатывание (confirmWindows окон подряд). */
  get confirmed(): boolean {
    return this.confirm >= Math.max(1, Math.round(this.cfg.confirmWindows));
  }

  get confirmCount(): number {
    return this.confirm;
  }
}

/**
 * Вердикт «DUT повреждён» на обратном ходу — не по счётчику шагов (широкое
 * мягкое начало пробоя законно накрывает окно детектора на спуске), а когда окно
 * ушло ЗА область пробоя: текущая точка дальше границы срабатывания прямого
 * хода (ближайшей к безопасному концу) на ширину окна в направлении движения.
 */
export function windowPastOnset(
  vMid_V: number,
  vOnsetRef_V: number | null,
  travelDir: number,
  windowSteps: number,
  vStep_V: number,
): boolean {
  if (vOnsetRef_V === null) return false;
  return (vMid_V - vOnsetRef_V) * travelDir >= windowSteps * vStep_V - 1e-12;
}

/** Валидация рампы и защиты. Бросает Error с сообщением. */
export function validateRampProtection(cfg: MeasurementConfig): void {
  const bad = (msg: string): never => {
    throw new Error(msg);
  };
  if (!cfg || typeof cfg !== "object") bad("Invalid measurement passport");
  if (!cfg.ramp || typeof cfg.ramp !== "object") bad("Invalid ramp configuration");
  const r = cfg.ramp;
  if (r.mode !== "rate" && r.mode !== "step") {
    bad("Ramp mode must be \"rate\" (rate as input) or \"step\" (ΔV and rate as inputs)");
  }
  if (!(r.rate_V_per_s > 0)) bad("Ramp rate must be > 0 V/s");
  if (!Number.isInteger(r.guardSteps) || r.guardSteps < 0 || r.guardSteps > 10) {
    bad("Ramp guard guardSteps must be an integer 0..10 steps (typically 3–4)");
  }
  if (!cfg.protection || typeof cfg.protection !== "object") {
    bad("Invalid protection configuration");
  }
  const d = cfg.protection.detector;
  if (!d || typeof d !== "object") bad("Invalid protection detector configuration");
  if (d.order !== 2 && d.order !== 3) bad("Detector derivative order must be 2 or 3");
  if (!Number.isInteger(d.windowSteps) || d.windowSteps < d.order + 2 || d.windowSteps > 12) {
    bad(
      `Detector causal window must be an integer ${d.order + 2}..12 steps ` +
        "(σ(a_p) requires at least order+2 points)",
    );
  }
  if (!(d.significance_k > 0)) bad("Detector significance threshold k must be > 0");
  if (!Number.isInteger(d.confirmWindows) || d.confirmWindows < 1 || d.confirmWindows > 4) {
    bad("Detector confirmation must be an integer 1..4 consecutive windows");
  }
}
