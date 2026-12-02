/**
 * Послойная модель APD (reach-through, обратное смещение) — ТОЧНЫЙ ПОРТ
 * inbox/APD_LAYER/apd_layer_model.py (репозиторий czts-spec/APDCV).
 *
 * Модель (1D, приближение полного обеднения, n+ сторона пренебрежимо тонкая):
 *  - обеднённая область = ёмкость C_dep(V) [квазистатика без медленных ловушек];
 *  - необеднённый стек слоёв = последовательные RC (σ = qμN);
 *  - V(w) = (q/ε)·∫₀ʷ x·N(x)·dx — напряжение, необходимое для полного
 *    обеднения до глубины w;
 *  - комплексный импеданс DUT: Z = Z_стек(w, ω) + 1/(iωC_dep);
 *    C_p = Im(1/Z)/ω, G_p/ω = Re(1/Z)/ω, ωτ_eff = ω·R_dc·C_dep.
 *
 * Выход: C_dep(V), C_p(V,f), δ(V) = 1 − C_p/C_dep, профиль N(x) из C_dep и
 * из C_p(1 МГц) — всё как в источнике. НИЧЕГО НЕ ПРИДУМАНО: формулы и
 * параметры по умолчанию — из apd_layer_model.py (CONFIG условный,
 * иллюстративный reach-through Si APD).
 */

export const APD_Q = 1.602176634e-19; // Кл (элементарный заряд, SI-2019)
export const APD_EPS0 = 8.8541878e-14; // Ф/см

export interface ApdLayer {
  name: string;
  /** легирование, см⁻³ */
  N: number;
  /** толщина, см */
  d: number;
  /** подвижность дырок, см²/(В·с) */
  mu: number;
}

export interface ApdConfig {
  layers: ApdLayer[];
  /** площадь, см² */
  area_cm2: number;
  eps_r: number;
  /** встроенный потенциал, В */
  Vbi: number;
  /** сетка обратного смещения: [Vmin, Vmax, N точек] (пробой не моделируется) */
  vFrom: number;
  vTo: number;
  vPoints: number;
  /** частота среза-измерения, Гц (красная линия на поверхности) */
  f_meas: number;
}

/** CONFIG из источника — условные (иллюстративные) значения reach-through Si APD. */
export const DEFAULT_APD_CONFIG: ApdConfig = {
  layers: [
    { name: "p (charge/multiplication)", N: 4e15, d: 5e-4, mu: 400 },
    { name: "π (absorption)", N: 1e13, d: 30e-4, mu: 450 },
    { name: "p+ (substrate)", N: 1e19, d: 10e-4, mu: 60 },
  ],
  area_cm2: (100e-4) ** 2, // 100×100 мкм (из λ/L в All_bridges.md)
  eps_r: 11.7,
  Vbi: 0.9,
  vFrom: 0.5,
  vTo: 120,
  vPoints: 400,
  f_meas: 1e6,
};

/** Частотная сетка поверхности: np.logspace(3, 9, 61) — как в источнике. */
export const APD_F_GRID: number[] = Array.from({ length: 61 }, (_, i) => 10 ** (3 + (6 * i) / 60));

export interface ApdSurface {
  /** сетка V (прореженная, как V[::8] в источнике для рисунка) */
  V: number[];
  /** lg f (по F_GRID) */
  lgF: number[];
  /** Z[i][j] = lg(C_p(V_i, f_j) / 1пФ) */
  lgCp_pF: number[][];
  /** индекс f_meas-среза в lgF */
  sliceJ: number;
}

export interface ApdModelResult {
  /** сетка V, В */
  V: number[];
  /** глубина обеднения, мкм */
  w_um: number[];
  /** квазистатическая ёмкость C_dep, Ф */
  Cdep_F: number[];
  /** C_p на f_meas, Ф */
  Cp_F: number[];
  /** G_p/ω на f_meas, Ф */
  Gpw_F: number[];
  /** δ = 1 − C_p/C_dep, % */
  delta_pct: number[];
  /** ωτ_eff на f_meas */
  wtau: number[];
  /** поверхность C_p(V,f) */
  surface: ApdSurface;
  /** истинный профиль N(x): сетка x [мкм] и N [см⁻³] */
  x_um: number[];
  N_true: number[];
  /** аппарентный профиль из C_dep: x [мкм], N [см⁻³] */
  profDep_um: number[];
  profDep_N: number[];
  /** аппарентный профиль из C_p(1 МГц) */
  profCp_um: number[];
  profCp_N: number[];
  /** удельные сопротивления слоёв, Ом·см */
  rho_ohm_cm: number[];
  /** суммарная толщина, см */
  Ltotal_cm: number;
}

function linspace(a: number, b: number, n: number): number[] {
  if (n <= 1) return [a];
  const step = (b - a) / (n - 1);
  return Array.from({ length: n }, (_, i) => a + step * i);
}

/** np.interp: линейная интерполяция с закреплением на краях (xp строго ↑). */
function interp(x: number, xp: readonly number[], fp: readonly number[]): number {
  const n = xp.length;
  if (n === 0) return Number.NaN;
  if (x <= xp[0]) return fp[0];
  if (x >= xp[n - 1]) return fp[n - 1];
  // двоичный поиск
  let lo = 0;
  let hi = n - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (xp[mid] <= x) lo = mid;
    else hi = mid;
  }
  const t = (x - xp[lo]) / (xp[hi] - xp[lo]);
  return fp[lo] + t * (fp[hi] - fp[lo]);
}

/** Дискретизация слоёв: dx = 5 нм (как в источнике). */
const APD_DX = 5e-7;

function buildLayers(cfg: ApdConfig): { x: number[]; N: number[]; mu: number[] } {
  const xs: number[] = [];
  const Ns: number[] = [];
  const mus: number[] = [];
  let x0 = 0;
  for (const L of cfg.layers) {
    const n = Math.max(1, Math.round(L.d / APD_DX));
    for (let i = 0; i < n; i++) {
      xs.push(x0 + (i + 0.5) * APD_DX);
      Ns.push(L.N);
      mus.push(L.mu);
    }
    x0 += L.d;
  }
  return { x: xs, N: Ns, mu: mus };
}

/** N(x) = 2/(q ε A² · d(1/C²)/dV), x = εA/C (восстановление профиля). */
function apparentProfile(
  C: readonly number[],
  V: readonly number[],
  A: number,
  eps: number,
): { x_um: number[]; N: number[] } {
  const n = C.length;
  const invC2 = C.map((c) => 1 / (c * c));
  const x_um: number[] = [];
  const N: number[] = [];
  for (let i = 0; i < n; i++) {
    // центральная разность (np.gradient)
    let d: number;
    if (i === 0) d = (invC2[1] - invC2[0]) / (V[1] - V[0]);
    else if (i === n - 1) d = (invC2[n - 1] - invC2[n - 2]) / (V[n - 1] - V[n - 2]);
    else d = (invC2[i + 1] - invC2[i - 1]) / (V[i + 1] - V[i - 1]);
    const x = (eps * A) / C[i]; // см
    const Na = 2 / (APD_Q * eps * A * A * d);
    if (Number.isFinite(Na) && Na > 0 && Number.isFinite(x)) {
      x_um.push(x * 1e4);
      N.push(Na);
    }
  }
  return { x_um, N };
}

export function computeApdModel(cfg: ApdConfig): ApdModelResult {
  const A = cfg.area_cm2;
  const eps = cfg.eps_r * APD_EPS0;
  const { x, N } = buildLayers(cfg);
  const dx = APD_DX;

  // V(w) = q/ε · Σ x_j·N_j·dx (накопительная сумма — как np.cumsum в источнике)
  const Vw: number[] = new Array(x.length);
  let acc = 0;
  for (let i = 0; i < x.length; i++) {
    acc += APD_Q * x[i] * N[i] * dx;
    Vw[i] = acc / eps;
  }
  const Lt = cfg.layers.reduce((s, L) => s + L.d, 0);

  const V = linspace(cfg.vFrom, cfg.vTo, Math.max(2, cfg.vPoints));
  const nV = V.length;
  const w = new Array<number>(nV);
  for (let i = 0; i < nV; i++) {
    const wi = interp(V[i] + cfg.Vbi, Vw, x);
    w[i] = Math.min(wi, Lt);
  }
  const Cdep = w.map((wi) => (eps * A) / wi);

  // необеднённый стек: у слоя i остаток t_i = d_i − clamp(w − start_i, 0, d_i)
  const starts: number[] = [];
  let sAcc = 0;
  for (const L of cfg.layers) {
    starts.push(sAcc);
    sAcc += L.d;
  }
  const rho = cfg.layers.map((L) => 1 / (APD_Q * L.mu * L.N));

  const stackZ = (wv: number, om: number): { Zre: number; Zim: number; Rdc: number } => {
    let Zre = 0;
    let Zim = 0;
    let Rdc = 0;
    for (let i = 0; i < cfg.layers.length; i++) {
      const L = cfg.layers[i];
      const t = L.d - Math.min(Math.max(wv - starts[i], 0), L.d);
      if (t <= 1e-9) continue;
      const Gi = A / (rho[i] * t);
      const Ci = (eps * A) / t;
      // Z += 1/(Gi + i·om·Ci)
      const den = Gi * Gi + om * om * Ci * Ci;
      Zre += Gi / den;
      Zim += (-om * Ci) / den;
      Rdc += (rho[i] * t) / A;
    }
    return { Zre, Zim, Rdc };
  };

  // ===== линия f_meas: C_p(V), G_p/ω(V), ωτ_eff(V) =====
  const omM = 2 * Math.PI * cfg.f_meas;
  const Cp = new Array<number>(nV);
  const Gpw = new Array<number>(nV);
  const wtau = new Array<number>(nV);
  for (let i = 0; i < nV; i++) {
    const { Zre, Zim, Rdc } = stackZ(w[i], omM);
    // Zn + 1/(iωC_dep) = (Zre + 0) + i(Zim − 1/(om·Cdep))
    const zRe = Zre;
    const zIm = Zim - 1 / (omM * Cdep[i]);
    // Y = 1/Z
    const den = zRe * zRe + zIm * zIm;
    const Yre = zRe / den;
    const Yim = -zIm / den;
    Cp[i] = Yim / omM;
    Gpw[i] = Yre / omM;
    wtau[i] = omM * Rdc * Cdep[i];
  }
  const delta = Cp.map((c, i) => 100 * (1 - c / Cdep[i]));

  // ===== поверхность C_p(V,f): прореживание по V как в источнике (V[::8]) =====
  const decim = 8;
  const Vs: number[] = [];
  for (let i = 0; i < nV; i += decim) Vs.push(V[i]);
  const lgF = APD_F_GRID.map((f) => Math.log10(f));
  const lgCp: number[][] = [];
  for (let i = 0; i < nV; i += decim) {
    const row: number[] = [];
    for (let j = 0; j < APD_F_GRID.length; j++) {
      const om = 2 * Math.PI * APD_F_GRID[j];
      const { Zre, Zim } = stackZ(w[i], om);
      const zRe = Zre;
      const zIm = Zim - 1 / (om * Cdep[i]);
      const den = zRe * zRe + zIm * zIm;
      const Yim = -zIm / den;
      const cp = Yim / om; // Ф
      row.push(Math.log10(Math.max(cp * 1e12, 1e-30))); // lg C_p, пФ
    }
    lgCp.push(row);
  }
  // индекс среза f_meas на сетке частот (как в источнике: ближайший к lg f_meas)
  const lgM = Math.log10(cfg.f_meas);
  let sliceJ = 0;
  let bestD = Number.POSITIVE_INFINITY;
  for (let j = 0; j < lgF.length; j++) {
    const d = Math.abs(lgF[j] - lgM);
    if (d < bestD) {
      bestD = d;
      sliceJ = j;
    }
  }

  // ===== профили =====
  const profDep = apparentProfile(Cdep, V, A, eps);
  const profCp = apparentProfile(Cp, V, A, eps);

  return {
    V,
    w_um: w.map((wi) => wi * 1e4),
    Cdep_F: Cdep,
    Cp_F: Cp,
    Gpw_F: Gpw,
    delta_pct: delta,
    wtau,
    surface: { V: Vs, lgF, lgCp_pF: lgCp, sliceJ },
    x_um: x.map((xi) => xi * 1e4),
    N_true: N,
    profDep_um: profDep.x_um,
    profDep_N: profDep.N,
    profCp_um: profCp.x_um,
    profCp_N: profCp.N,
    rho_ohm_cm: rho,
    Ltotal_cm: Lt,
  };
}

export interface ApdSuitabilityRow {
  /** V, В */
  v: number;
  /** w, мкм */
  w_um: number;
  /** C_dep, пФ */
  cdep_pF: number;
  /** C_p(1 МГц), пФ */
  cp_pF: number;
  /** δ, % */
  delta_pct: number;
  /** ωτ_eff */
  wtau: number;
  /** G_p/ω, пФ */
  gpw_pF: number;
  /** ok (δ<1) / borderline (δ<5) / not-hf (δ≥5) — как в источнике */
  verdict: "ok" | "borderline" | "not-hf";
}

/** Таблица пригодности 1 МГц по смещению — V из {1,2,5,...,120} В (как печать источника). */
export function apdSuitabilityTable(r: ApdModelResult): ApdSuitabilityRow[] {
  const probe = [1, 2, 5, 10, 20, 40, 60, 80, 100, 120];
  return probe.map((v) => {
    let k = 0;
    let best = Number.POSITIVE_INFINITY;
    for (let i = 0; i < r.V.length; i++) {
      const d = Math.abs(r.V[i] - v);
      if (d < best) {
        best = d;
        k = i;
      }
    }
    const d = r.delta_pct[k];
    return {
      v: r.V[k],
      w_um: r.w_um[k],
      cdep_pF: r.Cdep_F[k] * 1e12,
      cp_pF: r.Cp_F[k] * 1e12,
      delta_pct: d,
      wtau: r.wtau[k],
      gpw_pF: r.Gpw_F[k] * 1e12,
      verdict: d < 1 ? "ok" : d < 5 ? "borderline" : "not-hf",
    };
  });
}

/** Диапазоны δ-зон (как печать источника): V с δ≥5 % и 1 %≤δ<5 %. */
export function apdDeltaZones(r: ApdModelResult): { bad: [number, number] | null; mid: [number, number] | null } {
  const badV = r.V.filter((_, i) => r.delta_pct[i] >= 5);
  const midV = r.V.filter((_, i) => r.delta_pct[i] >= 1 && r.delta_pct[i] < 5);
  return {
    bad: badV.length ? [Math.min(...badV), Math.max(...badV)] : null,
    mid: midV.length ? [Math.min(...midV), Math.max(...midV)] : null,
  };
}
