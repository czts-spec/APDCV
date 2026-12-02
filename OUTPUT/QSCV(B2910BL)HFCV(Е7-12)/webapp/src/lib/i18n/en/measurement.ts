/**
 * EN — панель «Измерение» (MeasurementPanel) и «Паспорт программы»
 * (PassportForm): сводка параметров, запуск/воспроизведение, стоп-условия,
 * редактор MeasurementConfig, модель DUT и её пресеты, пресеты конфигурации.
 * Термины — как в Keysight EasyEXPERT / Quick I/V: Run, Abort, Live,
 * aperture, compliance, tail, sweep, ramp, guard steps; единицы СИ — латиницей.
 */
export const measurement: Record<string, string> = {
  // ---------- MeasurementPanel: заголовок ----------
  "meas.title": "Measurement",
  "meas.subtitle":
    "Methodology §7: SMU step-by-step procedure, condition monitoring and stop conditions; HF option (E7-12) — combined QS+HF run on the same tab (METHOD.pdf)",

  // ---------- тост ----------
  "meas.toast.halved": "Step halved, acquisition lengthened — restart the measurement",

  // ---------- сводка параметров программы ----------
  "meas.summary.title": "Program parameters summary",
  "meas.summary.protoB": "Protocol B — charge: C_sec = ΔQ/ΔV_DUT (aperture acquisition)",
  "meas.summary.protoA": "Protocol A — linear ramp (Kuhn): C = |I/(ΔV/T)|",
  "meas.summary.vrange": "V range",
  "meas.summary.vstep": "ΔV step",
  "meas.summary.transitions": "Transitions per sweep",
  "meas.summary.apertures": "Apertures per step",
  "meas.summary.timerInterval": "Timer interval",
  "meas.summary.aperture": "Aperture",
  "meas.summary.compliance": "Compliance",
  "meas.summary.dirsLine": "Directions: {dirs} · cycles: {n} · pre-bias: {v} for {dur} (§7.1)",
  "meas.summary.dirsNone": "none selected",

  // ---------- запуск ----------
  "meas.run.title": "Measurement run",
  "meas.run.titleHf": "Combined QS + HF run",
  "meas.run.descHf":
    "One run on one DUT: SMU B2910BL — stepped bias and QS current by apertures (Protocol B); E7-12 — complex conductance at 1 MHz (CG) on the plateau of every step",
  "meas.run.desc":
    "The simulation runs on the selected DUT model (measurement passport); playback shows the registered apertures of each step",
  "meas.run.start": "Run measurement",
  "meas.run.startHf": "Run QS + HF (combined run)",
  "meas.run.running": "Running… (see the instrument panel)",
  "meas.run.halve": "Retry with a smaller step (§7.3, item 4)",
  "meas.run.runningNote": "The sequence is running; “■ Abort” is on the instrument panel (always visible)…",
  "meas.empty": "No measurement has been run yet. Set up the measurement passport and press “Run measurement”.",

  // ---------- воспроизведение (Live-показания шага) ----------
  "meas.play.pauseAria": "Pause",
  "meas.play.playAria": "Play",
  "meas.play.speedAria": "Speed ×{n}",
  "meas.play.done": "Done: {n} steps",
  "meas.play.stepOf": "Step {cur} of {n}",
  "meas.play.positionAria": "Playback position",
  "meas.play.stepBadge": "step {n}",
  "meas.play.notSettled": "pre-bias not confirmed",
  "meas.play.vBeforeAfter": "V before → after",
  "meas.play.dqStep": "step ΔQ_obs",
  "meas.play.qSum": "Σ ΔQ over the run",
  "meas.play.dqNote":
    "ΔQ_obs = Σ (Ī_j − L_j)(b_j − a_j) over {n} windows; accumulated over the played-back steps of the run.",
  "meas.play.apertureCurrents": "Aperture currents Ī_j of the current step",
  "meas.play.apertureTooltip": "aperture {n}",

  // ---------- завершение и оповещения ----------
  "meas.done.verdictDamaged": "Protection verdict: DUT damaged ({reason})",
  "meas.done.reversal": "Protection: ramp reversal at {v} V — the measurement continues with the reverse branch",
  "meas.done.damagedDesc":
    "The leakage derivative did not settle on the reverse sweep either, beyond the breakdown-region boundary: the DUT is damaged; an accelerated stepwise return without measurements was performed (controlled completion, not a blocking stop)",
  "meas.done.reversalDesc":
    "The detector confirmed nonlinear leakage growth (derivative, B2910BL data): the bias was returned, the run is not spoiled — the forward branch up to the reversal point + the reverse branch from it. The reversal is one-shot",
  "meas.done.stepsDone": "Steps completed: {n}",
  "meas.done.stopped": "Run “{label}” stopped: {reason}",
  "meas.done.code": "Code:",
  "meas.done.journalNote": "The circumstances of the stop are recorded in the journal (§13) before restarting.",
  "meas.done.normal": "The sequence completed normally: {runs} run(s), {steps} steps total.",
  "meas.done.noStops": "No stop conditions were triggered.",
  "meas.done.openResults": "Open results",

  // ---------- стоп-условия и безопасность (§7) ----------
  "meas.safety.title": "Stop conditions and completion (§7)",
  "meas.safety.desc": "The sequence is monitored throughout the entire measurement",
  "meas.safety.stopAlert":
    "Stop the sequence on breakdown/leakage growth, overload, compliance violation, instability, or loss of timing.",
  "meas.safety.discharge": "After the run, safely return the bias and discharge the DUT according to the selected protocol.",
  "meas.safety.codes":
    "Stop codes: BREAKDOWN_OR_LEAKAGE_GROWTH · OVERLOAD · COMPLIANCE · INSTABILITY · TIMING_LOSS · TAIL_NOT_SETTLED.",

  // ---------- PassportForm: заголовок ----------
  "passport.title": "Measurement passport",
  "passport.subtitle":
    "Methodology §5: all measurement parameters are set before the run; the numerical values are consistent with the B2900 trigger model",

  // ---------- проверка согласованности параметров ----------
  "passport.warn.title": "Parameter consistency check ({n})",
  "passport.warn.vstep": "The voltage step must be a positive number.",
  "passport.warn.vstartend": "Start and stop voltages coincide: the sweep will not run.",
  "passport.warn.apertureOver":
    "The aperture ({a}) exceeds the timer period ({b}): measurements will overlap or triggers will be missed.",
  "passport.warn.aperture90":
    "The aperture ({a}) occupies more than 90% of the timer period ({b}): together with the measurement overhead, trigger loss is possible (check against the Programming Guide). An aperture equal to the period (adjacent windows without dead time) is not flagged.",
  "passport.warn.tailShort":
    "The number of apertures per step ({n}) is less than tailPoints+2 ({m}): the §9 tail analysis is impossible.",
  "passport.warn.kuhnSingle": "For Protocol A (Kuhn) a single measurement is taken per step: trigCount is usually 1.",
  "passport.warn.noDirections": "No sweep direction is selected.",

  // ---------- тосты ----------
  "passport.toast.saved": "Configuration saved",
  "passport.toast.saveError": "Failed to save the configuration: {error}",

  // ---------- секция «Напряжение» ----------
  "passport.sec.voltage": "Voltage",
  "passport.v.start": "V start, V",
  "passport.v.stop": "V stop, V",
  "passport.v.step": "ΔV step, V",
  "passport.v.stepHint": "positive number; the direction is set by Vstart → Vstop",
  "passport.v.cycles": "Cycle repeats",
  "passport.v.cyclesHint": "§7.3 item 3: repeat of the forward/reverse sweep cycle",
  "passport.v.directions": "Sweep directions",

  // ---------- секция «Рампа и защита E7-12» ----------
  "passport.sec.ramp": "Ramp and E7-12 protection (DUT breakdown)",
  "passport.ramp.title": "Ramp: three numbers — V start, V stop, rate",
  "passport.ramp.desc":
    "The physically executed ramp is wider than the reported span [Vstart, Vstop] by guard steps on each side: the moving average and the rate are complete at the boundaries, not truncated. Guard steps are executed and measured, go to the journal with the isGuard flag, and are excluded from the report. The step entry mode is an explicit choice in a particular measurement.",
  "passport.ramp.mode": "Ramp entry mode",
  "passport.ramp.modeRate": "rate — input (ΔV derived)",
  "passport.ramp.modeStep": "step and rate — inputs",
  "passport.ramp.modeNoteRate": "ΔV = rate × step period (the schedule sets the period)",
  "passport.ramp.modeNoteStep": "required period = ΔV/rate; if the schedule is longer, the rate is below the requested value",
  "passport.ramp.rate": "Ramp rate, V/s",
  "passport.ramp.rateHint": "constant rate over the whole ramp — the quasistatic condition",
  "passport.ramp.guardSteps": "Ramp guard steps",
  "passport.ramp.guardHint": "overhang beyond [Vstart, Vstop] in steps; 3–4 = half-width of the moving-average window",
  "passport.ramp.stepOnlyHint": "input only in the “step and rate” mode",
  "passport.ramp.derived": "Derived ΔV, V (computed)",
  "passport.ramp.derivedNote": "= rate × step period {p} s",
  "passport.ramp.achieved": "Achieved rate",
  "passport.ramp.belowRequested": "below requested!",
  "passport.ramp.reported": "Reported span",
  "passport.ramp.physical": "Physical ramp (with overhang)",
  "passport.ramp.clip": "Overhang limit ±200 V",
  "passport.ramp.clipLow": "low side",
  "passport.ramp.clipHigh": "high side",
  "passport.ramp.clipNone": "none",
  "passport.ramp.protectionTitle": "E7-12 protection — ramp reversal, not a blocking stop",
  "passport.ramp.protectionDesc":
    "There is no hardware protection (any element in the path at 1 MHz distorts the measurement or is more complex than the instrument itself). The only DC-leakage sensor is the B2910BL: a detector on the 2nd/3rd derivative of I(V) with a significance threshold and confirmation; a trigger → a one-shot ramp reversal; if it does not settle on the reverse sweep — the verdict is “DUT damaged”.",
  "passport.ramp.protectionOn": "protection enabled",
  "passport.ramp.detectorOrder": "Detector derivative",
  "passport.ramp.detectorOrderAria": "Order of the detector derivative",
  "passport.ramp.order2": "2nd (curvature — more robust)",
  "passport.ramp.order3": "3rd (early sensitivity)",
  "passport.ramp.orderNote": "breakdown is a nonlinear process: not the 1st derivative",
  "passport.ramp.window": "Causal window, steps",
  "passport.ramp.windowHint": "3–4 measurements; ≥ order+2 (σ needs degrees of freedom)",
  "passport.ramp.k": "Significance threshold k",
  "passport.ramp.kHint": "window trigger: a_p > k·σ(a_p) — self-normalization to the noise",
  "passport.ramp.confirm": "Confirmation, windows",
  "passport.ramp.confirmHint": "consecutive windows — robustness to random noise; 3–4 is more robust",

  // ---------- секция «Ток» ----------
  "passport.sec.current": "Current",
  "passport.i.compliance": "Compliance, A",
  "passport.i.complianceHint": "DUT protection current limit (§4), not the SMU maximum",
  "passport.i.rangeMode": "Range mode",
  "passport.i.rangeModeAria": "Current range mode",
  "passport.i.auto": "auto (autoranging)",
  "passport.i.fixed": "fixed",
  "passport.i.autorangeNote": "autorange is useful when the current varies by orders of magnitude",
  "passport.i.range": "Current range",
  "passport.i.rangesNote": "measurement ranges of the B2900B/BL",

  // ---------- секция «Интегрирование» ----------
  "passport.sec.integration": "Integration (§5)",
  "passport.int.speedMode": "Speed mode (User's Guide)",
  "passport.int.speedModeAria": "Speed mode",
  "passport.int.apertureEntry": "Aperture entry (MANUAL)",
  "passport.int.apertureEntryAria": "Aperture entry",
  "passport.int.nplc": "NPLC (number of power-line cycles)",
  "passport.int.seconds": "seconds",
  "passport.int.nplcHint": "power-line cycles per single measurement",
  "passport.int.aperture": "Aperture, s",
  "passport.int.apertureHint": "integration time of a single reading",
  "passport.int.lineFreq": "Line frequency, Hz",
  "passport.int.lineFreqAria": "Line frequency",
  "passport.int.lineFreqNote": "actual line frequency at the site",
  "passport.int.apertureLine": "Aperture: {s} ({n} PLC)",
  "passport.speed.auto": "AUTO",
  "passport.speed.short": "SHORT (0.01 PLC)",
  "passport.speed.medium": "MEDIUM (0.1 PLC)",
  "passport.speed.normal": "NORMAL (1 PLC)",
  "passport.speed.long": "LONG (10 PLC)",
  "passport.speed.manual": "MANUAL (NPLC or aperture, s)",

  // ---------- секция «Тайминг» ----------
  "passport.sec.timing": "Timing — B2900 trigger model",
  "passport.timing.timerPeriod": "Timer period, s",
  "passport.timing.timerPeriodHint": ":TRIG:TIM — interval between trigger points ≠ aperture",
  "passport.timing.trigCount": "Apertures per step",
  "passport.timing.trigCountHint": ":TRIG:COUN (Protocol B)",
  "passport.timing.tranDelay": "Source delay, s",
  "passport.timing.tranDelayHint": ":TRIG:TRAN:DEL — source-change delay",
  "passport.timing.acqDelay": "Measurement delay, s",
  "passport.timing.acqDelayHint": ":TRIG:ACQ:DEL — delay of the first aperture from the trigger",
  "passport.timing.tranTime": "Transition duration, s",
  "passport.timing.tranTimeHint": "linear source-edge model",
  "passport.timing.schema":
    "Diagram: source transition and the first aperture windows a_j=(j−1)·interval+delay, b_j=a_j+aperture. The axis is the relative time from the transition trigger.",

  // ---------- секция «Подготовка» ----------
  "passport.sec.preparation": "Preparation (§7.1)",
  "passport.prep.bias": "Pre-bias, V",
  "passport.prep.biasHint": "preparation voltage before the first step",
  "passport.prep.duration": "Preparation duration, s",
  "passport.prep.dIdt": "|dI/dt| criterion, A/s",
  "passport.prep.dIdtHint": "0 = settling criterion by time only",
  "passport.prep.note":
    "pre_settled=true is allowed only after a documented preparation; without it, the first step of a branch is diagnostic only (§7.1).",

  // ---------- секция «Фон» ----------
  "passport.sec.background": "Background (§5)",
  "passport.bg.method": "Background (leakage) estimation method",
  "passport.bg.methodAria": "Background estimation method",
  "passport.bg.none": "background is not subtracted",
  "passport.bg.meanTail": "constant background from the tail mean",
  "passport.bg.linearTail": "linear background B+S(t−t̄) from the tail",
  "passport.bg.blank": "background from a blank measurement (fixture without DUT)",
  "passport.bg.note": "The whole tail is not necessarily leakage; the blank is measured in a consistent configuration.",

  // ---------- секция «Допуск хвоста и сходимости» ----------
  "passport.sec.tail": "Tail and convergence acceptance (§9)",
  "passport.tail.windows": "Tail windows N",
  "passport.tail.iLim": "Current limit I_lim, A",
  "passport.tail.iLimHint": "criterion |B|+k·u(B) ≤ I_lim",
  "passport.tail.sLim": "Slope limit S_lim, A/s",
  "passport.tail.sLimHint": "criterion |S|+k·u(S) ≤ S_lim",
  "passport.tail.k": "Factor k",
  "passport.tail.kHint": "at k=1.96 the normal interpretation is only approximate",
  "passport.tail.conv": "Convergence tolerance, %",
  "passport.tail.convHint": "charge convergence when the record is lengthened",

  // ---------- секция «Пропуски и модель» ----------
  "passport.sec.gaps": "Gaps and model (qscv_final)",
  "passport.gaps.mode": "Gap handling",
  "passport.gaps.reject": "reject — the gap is flagged",
  "passport.gaps.bound": "bound — current-based bound",
  "passport.gaps.model": "model — integration of the model",
  "passport.gaps.rejectNote": "gaps are flagged GAPS_UNACCOUNTED; Q remains only what was registered",
  "passport.gaps.boundNote": "|Qgap| ≤ Ibound·Tgap — a bound, not a correction",
  "passport.gaps.modelNote": "integration of the exponential model over the gaps — model-dependent",
  "passport.gaps.iBound": "Gap current bound, A",
  "passport.gaps.iBoundHint": "for bound: |Qgap| ≤ Ibound·Tgap",
  "passport.gaps.fitModel": "Fit model",
  "passport.gaps.none": "none — no fit",
  "passport.gaps.exp1": "exp1 — single exponential",
  "passport.gaps.exp2": "exp2 — two exponentials",
  "passport.gaps.fitNote": "i(t)=B+Σ A·m e^(−t/τ_m); the fit is local, with no guarantee of a global solution",
  "passport.gaps.stopTailTitle": "Stop on failed tail",
  "passport.gaps.stopTailDesc": "stop the sequence (TAIL_NOT_SETTLED)",

  // ---------- секция «Неопределённость» ----------
  "passport.sec.uncertainty": "Uncertainty (§12)",
  "passport.u.current": "u current common, A",
  "passport.u.currentHint": "common current offset term (not averaged)",
  "passport.u.leak": "u background common, A",
  "passport.u.leakHint": "common background uncertainty term",
  "passport.u.clock": "u clock, rel.",
  "passport.u.clockHint": "relative uncertainty of the window durations",
  "passport.u.dv": "u(ΔV_DUT), V",
  "passport.u.dvHint": "uncertainty of the actual DUT voltage increment",

  // ---------- секция «Служебные циклы» ----------
  "passport.sec.housekeeping": "Housekeeping cycles (§5)",
  "passport.hk.autozeroNote": "check against the SCPI Command Reference",
  "passport.hk.outputFilter": "Output filter",

  // ---------- секция «Шумовая модель SMU» ----------
  "passport.sec.noise": "SMU noise model (simulation)",
  "passport.noise.ioffset": "Noise offset u, A",
  "passport.noise.ioffsetHint": "white noise per aperture: u_i = uIOffset + uIGainRel·|I|",
  "passport.noise.igain": "Gain u, rel.",
  "passport.noise.sysOffset": "Systematic offset, A",
  "passport.noise.sysOffsetHint": "constant instrument offset — caught by a blank measurement",

  // ---------- модель DUT ----------
  "passport.dut.title": "DUT model (simulation)",
  "passport.dut.desc":
    "Passive linear PHYSICAL_OBSERVER model: C0 ∥ G ∥ (R,C) branches. A demonstration, not a certified DUT model.",
  "passport.dut.preset": "Model preset",
  "passport.dut.presetAria": "DUT model",
  "passport.dut.c0": "C0 (fast capacitance)",
  "passport.dut.g": "G (leakage conductance)",
  "passport.dut.vfbWidth": "V_fb / transition width",
  "passport.dut.branches": "Relaxation branches",
  "passport.dut.branchesNone": "none",
  "passport.dut.col.branch": "Branch",
  "passport.dut.col.c": "C, F",
  "passport.dut.col.tau": "τ, s",
  "passport.dut.col.r": "R = τ/C, Ω",
  "passport.dut.mosNote":
    "Nonlinear Q_fast(V) (sigmoid C(V)) — a labeled demonstration model only; methodology §3: C_qs = dQ_eq/dV.",
  "passport.dut.linearNote":
    "Linear passive circuit; the true charge decomposition is available in the results (§13 separation).",

  // ---------- пресеты конфигурации ----------
  "passport.presets.title": "Configuration presets",
  "passport.presets.desc": "Quick loading of typical protocols (current values will be replaced)",
  "passport.preset.protoB": "Protocol B — demo qscv_final",
  "passport.preset.protoBToast": "Preset loaded: Protocol B — demo qscv_final",
  "passport.preset.protoA": "Protocol A — linear ramp (SCPI example)",
  "passport.preset.protoAToast": "Preset loaded: Protocol A — linear ramp (r = 0.1 V/s)",
  "passport.preset.mos": "MOS demo (Protocol B)",
  "passport.preset.mosToast": "Preset loaded: MOS demo (Protocol B)",

  // ---------- сохранение ----------
  "passport.save.summary": "Protocol: {proto} · aperture {ap} · interval {int} · compliance {comp}",
  "passport.save.button": "Save configuration",

  // ---------- подписи пресетов модели DUT (DUT_PRESETS, types.ts) ----------
  "dut.demo_qscv.label": "Demo qscv_final: 1 nF (τ=3 ms) + 0.2 nF (τ=20 ms) + leakage",
  "dut.observer_demo.label": "Demo physical_observer: C0=1 nF, G=0.1 nS, C1=0.3 nF, τ=12 ms",
  "dut.mos_demo.label": "MOS demo (nonlinear Q_fast + traps + leakage) — demonstration model",
  "dut.breakdown_demo.label": "Breakdown demo (E7-12 protection): 0.5 nF + 10 pS leakage + soft breakdown from 5 V",
  "dut.ref_c.label": "Reference capacitor 1 nF (verification §6)",
  "dut.ref_rc.label": "Reference RC: 1 nF, τ=1 ms (R=1 MΩ) — verification §6",
}
