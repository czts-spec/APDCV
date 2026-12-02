/**
 * EN — «Справка» (ReferencePanel: методика §2–3, §8–12, §14, механическая
 * аналогия, границы применимости) и графики воркбенча (CvChart, HfCombinedChart,
 * InteractiveChart, Surface3D): легенды, оси, подсказки, пустые состояния.
 */
export const reference: Record<string, string> = {
  // ==== Панель «Справка» ====
  "ref.title": "Reference",
  "ref.subtitle": "Methodology §2–3, §8–11, §14: terms, formulas, interactive examples, bibliography",

  // §2 — термины и энергия, механическая аналогия
  "ref.s2.title": "§2. Terms and energy",
  "ref.s2.mechTitle": "Mechanical analogy",
  "ref.s2.head.el": "Electrical quantity",
  "ref.s2.head.mech": "Mechanical analogy",
  "ref.s2.el.q": "Charge Q",
  "ref.s2.mech.q": "generalized displacement",
  "ref.s2.el.i": "Current dQ/dt",
  "ref.s2.mech.i": "velocity",
  "ref.s2.el.v": "Voltage V",
  "ref.s2.mech.v": "generalized force",
  "ref.s2.el.c": "Capacitance dQ/dV",
  "ref.s2.mech.c": "compliance",
  "ref.s2.el.ic": "Inverse capacitance dV/dQ",
  "ref.s2.mech.ic": "differential stiffness",
  "ref.s2.el.p": "V·I",
  "ref.s2.mech.p": "power",
  "ref.s2.el.w": "Integral of V dQ",
  "ref.s2.mech.w": "work",
  "ref.s2.note":
    "The analogy holds as a language of generalized coordinates, not as a claim about a literal mechanical spring. CV²/2 is the energy of an ideal linear capacitance, not the kinetic energy of carriers.",

  // §3 — теория квазистатической C–V
  "ref.s3.title": "§3. Theory of quasistatic C–V",
  "ref.s3.cqs":
    "The quasistatic capacitance is the derivative of the equilibrium charge with respect to voltage; the measurement must be slow enough for the state to follow the bias.",
  "ref.s3.kuhn": "Kuhn method: C = I / (dV/dt)",
  "ref.s3.kuhnNote": "Applicable with a continuous linear voltage ramp: the current is proportional to the sweep rate.",
  "ref.s3.sweep": "Stepped sweep: C_sec,k = ΔQ_k / ΔV_DUT,k",
  "ref.s3.sweepNote":
    "Secant at the interval midpoint: the result refers to the middle of the step and depends on the observation window duration and conditioning.",
  "ref.s3.alert": "A stepped SMU sweep requires recording the transition charge, not dividing a single current by ΔV/dwell.",

  // §8 — численный пример (интерактивный)
  "ref.s8.title": "§8. Numerical example (interactive)",
  "ref.s8.dv": "ΔV, V",
  "ref.s8.w": "Aperture duration w, s",
  "ref.s8.currents": "Aperture currents Ī_j, A — one per line",
  "ref.s8.currentsAria": "Aperture currents",
  "ref.s8.qobs": "ΔQ_obs = Σ Ī_j·w_j ({n} windows)",
  "ref.s8.check": "Check the §8 example",
  "ref.s8.pass": "PASS: ΔQ ≈ 10 pC, C_sec ≈ 1 nF",
  "ref.s8.fail": "FAIL: values do not match the §8 example",
  "ref.s8.desc":
    "ΔV=0.01 V. Five consecutive 1 ms apertures gave corrected currents of 5, 3, 1.5, 0.4 and 0.1 nA. Registered charge: 10 pC. Secant: 1 nF.",
  "ref.s8.note": "This is the full capacitance only if there is no significant missed start or tail.",

  // §9 — хвост; §12 — неопределённость
  "ref.s912.title": "§9. Tail and §12. Uncertainty",
  "ref.s9.tailTitle": "Tail settling criterion (§9)",
  "ref.s9.tailNote":
    "Fit of the last N windows: i = B + S(t − t̄). With k=1.96 the normal interpretation is only approximate; it is not proof that all slow processes have vanished.",
  "ref.s12.title": "Charge uncertainty (§12)",
  "ref.s12.note":
    "w_j = b_j − a_j. A small current can build up a large integral over a long time. Common offset/gain terms do not average out as independent noise.",

  // §10 — энергия (интерактивный расчёт)
  "ref.s10.title": "§10. Energy (interactive calculation)",
  "ref.s10.c": "C, nF",
  "ref.s10.v1": "V₁, V",
  "ref.s10.v2": "V₂, V",
  "ref.s10.preset": "Preset: C=1 nF, V1=0, V2=1 V → 0.5 nJ",
  "ref.s10.wport": "port work over the transition.",
  "ref.s10.u": "energy of an ideal linear capacitance.",
  "ref.s10.du": "for a nonlinear reversible Q(V).",
  "ref.s10.balance": "Balance:",
  "ref.s10.balanceNote":
    "with leakage, trapping and hysteresis, port work is not automatically equal to the change in stored energy.",
  "ref.s10.vi": "In general, the product of the separate averages of V and I is not equal to the average of V·I.",

  // §11 — кинетическая энергия носителей (интерактивный расчёт)
  "ref.s11.title": "§11. Carrier kinetic energy (interactive calculation)",
  "ref.s11.i": "Current I, A",
  "ref.s11.n": "n, cm⁻³",
  "ref.s11.nHint": "carrier concentration",
  "ref.s11.a": "A, cm²",
  "ref.s11.aHint": "cross-sectional area",
  "ref.s11.l": "L, cm",
  "ref.s11.lHint": "channel length",
  "ref.s11.mHint": "effective mass in units of m_e",
  "ref.s11.carriers": "carrier count n·A·L",
  "ref.s11.constants":
    "Constants: q = 1.602·10⁻¹⁹ C; m_e = 9.109·10⁻³¹ kg. Inputs are in cm/cm²/cm⁻³; conversion to SI is performed automatically.",
  "ref.s11.limitTitle": "Model limitations (§11)",
  "ref.s11.limitBody":
    "The B2910BL does not directly measure carrier velocity. Substituting the entire SMU current into this formula is invalid when it includes bias current, several carrier types, nonuniform channels, or charge exchange with traps. The MOS charging current does not prove conductive transport through the oxide. The modeled energy of directed motion is not the total thermal energy, not the field energy, and not V·I.",

  // §14 — библиография (титулы источников — как в цитатах; перевод — только глоссы)
  "ref.s14.title": "§14. Bibliography",
  "ref.bib.icmts": "ICMTS conference",
  "ref.bib.openstax": "(electric current, drift velocity).",

  // Границы применимости
  "ref.limits.title": "Limits of applicability",
  "ref.limits.subtitle": "What the model and analysis do NOT prove",
  "ref.limits.item1":
    "The passive linear model gives the structural causality of the chosen model class, not proof that the real DUT belongs to it.",
  "ref.limits.item2":
    "Fast/slow ≠ automatically capacitance/traps: a slow current can come from the path RC, generation, absorption, contacts, drift.",
  "ref.limits.item3":
    "Trap identification requires reference RC structures, conditioning/temperature variations, and independent electrostatics.",
  "ref.limits.doc":
    "Section numbering follows the “Methodology of quasistatic measurements on the Keysight B2910BL”.",

  // ==== Графики: общие подсказки/шкалы InteractiveChart ====
  "chart.hint.wheel": "wheel — zoom",
  "chart.hint.pan": "drag — pan",
  "chart.hint.panActive": "dragging — pan",
  "chart.hint.reset": "double click — reset",
  "chart.hint.crosshair": "crosshair — hover",
  "chart.scale.log": "log",
  "chart.scale.lin": "lin",
  "chart.scale.xAria": "Toggle X axis linear/log",
  "chart.scale.yAria": "Toggle Y axis linear/log",
  "chart.resetAria": "Reset chart zoom",
  "chart.resetTitle": "Reset zoom and scales",

  // ==== CvChart — секущая C–V ====
  "chart.empty": "No data: run a measurement (▶) or load a saved run",
  "chart.cv.mid": "C_sec = ΔQ/ΔV at the interval midpoint",
  "chart.cv.stepsCount": "{n} steps",
  "chart.showUnusable": "unusable steps",
  "chart.showUnusableAria": "Show unusable steps",
  "chart.cv.xLabel": "V interval midpoint, V",
  "chart.cv.yLabel": "C_sec, F",
  "chart.cv.protectionReversal": "protection reversal",
  "chart.cv.branchStart": "reverse branch start (protection)",
  "chart.legend.forward": "forward sweep",
  "chart.legend.reverse": "reverse sweep",
  "chart.legend.true": "true (model)",
  "chart.legend.fwdBad": "forward (unusable)",
  "chart.legend.revBad": "reverse (unusable)",
  "chart.legend.fwdGuard": "forward (guard step)",
  "chart.legend.revGuard": "reverse (guard step)",

  // ==== HfCombinedChart — QS+HF (§9) ====
  "chart.hf.empty":
    "No HF-option data: enable “HF option (E7-12)” in the Measurement panel and run the combined QS + HF measurement (▶)",
  "chart.hf.caption":
    "C_sec is the Q–V secant at the interval midpoint (vs V_mid); Cp is the parallel equivalent at 1 MHz on the plateau (vs V_after); the curves are NOT equated (METHOD §9)",
  "chart.hf.showUnusable": "unusable",
  "chart.hf.showUnusableAria": "Show unusable points",
  "chart.hf.runAria": "Run",
  "chart.hf.xLabel": "V_DUT, V",
  "chart.hf.cLabel": "C, F",
  "chart.hf.gLabel": "Gp, S",
  "chart.hf.cSecF": "C_sec, forward",
  "chart.hf.cSecR": "C_sec, reverse",
  "chart.hf.cpF": "Cp (1 MHz), forward",
  "chart.hf.cpR": "Cp (1 MHz), reverse",
  "chart.hf.cSecBad": "C_sec, unusable",
  "chart.hf.cpBad": "Cp, unusable",
  "chart.hf.gp": "Gp (1 MHz)",

  // ==== Surface3D — 3D-поверхность C_p(V,f) ====
  "chart.surface.slice": "slice",
  "chart.surface.hintRot": "drag — rotate",
  "chart.surface.hintRotActive": "dragging — rotate",
  "chart.surface.resetAria": "Reset camera",
  "chart.surface.resetTitle": "Reset camera (azim −60°, elev 22.5°)",
  "chart.surface.colorLegend": "color — height (viridis)",
  "chart.surface.aria": "3D surface: {z} vs {x} and {y}; red line — {slice}",
};
