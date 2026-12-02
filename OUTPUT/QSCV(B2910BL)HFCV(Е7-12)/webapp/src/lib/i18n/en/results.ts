/**
 * EN — панель «Результаты» (ResultsPanel), панель «Анализ данных»
 * (AnalysisPanel) и описания флагов flag.* (фолбэк — lib/qscv/types.ts).
 * Терминология Keysight EasyEXPERT / Quick I/V: Run, Live, aperture,
 * compliance, tail, sweep, ramp, guard, DUT, SCPI, PLC.
 */
export const results: Record<string, string> = {
  // ---------- ResultsPanel: заголовок, пустое состояние, сохранённые прогоны ----------
  "results.title": "Results",
  "results.subtitle":
    "Methodology §8–12: transition charge, secant C–V, tail, energy, uncertainty",
  "results.empty.hint":
    "Start a measurement (▶ on the instrument panel) or load a saved run — the curve appears in the top zone.",
  "results.saved.title": "Saved runs",
  "results.saved.desc": "Loading from the journal database (§13)",
  "results.saved.load": "Load",
  "results.loadRun.done": "Run loaded: {label}",
  "results.loadRun.fail": "Failed to load the run: {msg}",

  // ---------- бейджи прогона и сводка ----------
  "results.runBadge": "{dir}, cycle {n}",
  "results.badge.damaged": "protection verdict: DUT damaged (step {step})",
  "results.badge.reversal": "protection reversal at {v} V (one-shot)",
  "results.badge.stopped": "stopped: {reason}",
  "results.badge.reversalFrom": "branch started by protection from {v} V",
  "results.protoA": "protocol A",
  "results.protoB": "protocol B",
  "results.summary": "{proto} · steps {n} · usable {ok}/{total}",

  // ---------- телеметрия защиты Е7-12 ----------
  "results.prot.title": "E7-12 protection — detector telemetry",
  // desc.pre / desc.post — вокруг HTML-разметки (a<sub>p</sub> > k·σ(a<sub>p</sub>))
  "results.prot.desc.pre":
    "Steady-state leakage L_k (aperture tail estimate) across the ramp steps; tripped detector windows",
  "results.prot.desc.post": "are marked; confirmation by several consecutive windows — reversal",
  "results.prot.reversalAt": "reversal: {v}",
  "results.prot.verdict": "verdict: DUT damaged",
  "results.prot.windows": "windows tripped: {n} / {total}",
  "results.prot.xLabel": "V step midpoint, V",
  "results.prot.significance": "significance a/σ",
  "results.prot.reversal": "reversal",
  "results.prot.leak": "leakage L_k",
  "results.prot.tripped": "window tripped",
  "results.prot.note":
    "Linear leakage — curvature a₂≈0, windows do not trip; pre-breakdown — superlinear growth, windows trip (red points); confirmation by several consecutive windows — a one-shot ramp reversal (not a stop). The detector window is causal: only elapsed steps.",

  // ---------- таблица шагов ----------
  "results.steps.title": "Run steps",
  "results.steps.desc":
    "Click a row to open the step detail below (apertures, flags, fit, energy)",
  "results.th.step": "step",
  "results.th.vBefore": "V before",
  "results.th.vAfter": "V after",
  "results.th.vMid": "V mid",
  "results.th.qCorr": "ΔQ corr",
  "results.th.tailB": "tail B",
  "results.th.tailS": "tail S",
  "results.th.tail": "tail",
  "results.th.flags": "flags",
  "results.th.usable": "usable",
  "results.badge.tailFail": "not settled",

  // ---------- деталь шага ----------
  "results.stepDetail.title": "Step {n} detail ({dir}) — {from} → {to}",
  "results.stepDetail.desc":
    "Measured / computed from the data; “truth” is for the simulation only (§13 separation)",

  // ---------- апертурный график и таблица ----------
  "results.apertures.chartTitle": "Current across apertures: Ī_j − L_j",
  "results.apertures.xLabel": "t (window midpoint), ms",
  "results.apertures.tailName": "tail: B + S(t−t̄)",
  "results.apertures.modelName": "model {m}",
  "results.apertures.note":
    "The tail line is extended across the whole domain for clarity; the fit window is the last {n} windows (tailPoints = {tp}).",
  "results.apertures.records": "Aperture records of the step ({n})",
  "results.th.lBg": "L (background), A",
  "results.th.status": "status",

  // ---------- пропуски ----------
  "results.gaps.total": "Total gap duration",
  "results.gaps.intervals": "Gap intervals [l, r], s",

  // ---------- протокол А (Кун) ----------
  "results.kuhn.title": "Protocol A — single measurement on the step",
  "results.kuhn.cLeak": "C with leakage correction",

  // ---------- флаги ----------
  "results.flags.title": "Step flags",
  "results.flags.none": "No flags — the step passed the checks.",

  // ---------- экспоненциальная подгонка ----------
  "results.fit.title": "Exponential fit (model {m})",
  "results.fit.th.component": "component",
  "results.fit.th.q": "charge A·τ, C",
  "results.fit.condition": "condition number",
  "results.fit.success": "fit success",
  "results.fit.remaining": "remaining tail",
  "results.fit.note":
    "The component charge A·τ does not prove a trap mechanism (§9). The remaining exponential tail is recorded but is not added to the result automatically.",

  // ---------- истина (симуляция) ----------
  "results.truth.title":
    "Truth (simulation model) — §13 separation: measured / computed / recovered / truth",
  "results.truth.qFast": "Q fast branch",
  "results.truth.qBranch": "Q branch {n} (in windows)",
  "results.truth.qLeak": "Q leakage (in windows)",
  "results.truth.qReg": "Q true in windows",
  "results.truth.qGaps": "Q true in gaps",
  "results.truth.qTotal": "Q total transition",
  "results.truth.cSec": "C_sec true",
  "results.truth.dev": "measured deviation",

  // ---------- энергия (§10) ----------
  "results.energy.title": "Step energy (§10)",
  "results.energy.dU": "ΔU stored",
  "results.energy.dissip": "model dissipation",
  "results.energy.residual": "balance residual (≈0)",
  "results.energy.wPortRun": "W_port per run",
  "results.energy.dURun": "ΔU per run",
  "results.energy.dissipRun": "dissipation per run",
  "results.energy.loop": "∮V dQ (hysteresis)",
  "results.energy.note":
    "W_port = ∫V·I dt; with leakage, trapping and hysteresis the port work is not automatically the change of the stored energy (§10). ∮V dQ per cycle is the hysteresis loss.",

  // ---------- неопределённость (§12) ----------
  "results.u.title": "Step uncertainty (§12)",
  "results.u.qgapFit": "u(Qgap) fit-only",
  "results.u.note":
    "Common offset/gain and correlations do not average down as independent noise; the full budget C=Q/ΔV includes covariance(Q,ΔV). Q_obs and the model Q_gap are correlated.",

  // ---------- сходимость заряда (§9) ----------
  "results.conv.title": "Charge convergence by record (§9)",
  "results.conv.desc":
    "Q(T) = Σ (Ī_j−L_j)(b_j−a_j) over windows with b_j ≤ T; the dashed line is the corrected step charge",
  "results.conv.xLabel": "T (window end), ms",
  "results.conv.series": "accumulated charge Q(T)",
  "results.conv.alert":
    "The decisive check is charge convergence as the record grows. Without convergence the reported quantity is C_sec(V; T_obs, preconditioning), not the unconditional equilibrium C_qs.",

  // ---------- AnalysisPanel: заголовок и тосты ----------
  "analysis.title": "Data analysis",
  "analysis.subtitle":
    "A port of qscv_final.py: offline analysis of aperture records — fits, gaps, forward/reverse pairs",
  "analysis.toast.emptyCsv": "Empty CSV: paste text or choose a file",
  "analysis.toast.imported": "Rows imported: {n}",
  "analysis.toast.importFail": "CSV import error: {msg}",
  "analysis.toast.noRows": "No rows to analyze — load a data source",
  "analysis.toast.done": "Analysis complete: steps {n}, usable {ok}, pairs {p}",
  "analysis.toast.fail": "Analysis error: {msg}",
  "analysis.toast.rowsFromRun": "Rows loaded from the run: {n}",
  "analysis.toast.rowsFromJournal": "Rows loaded from the journal: {n}",

  // ---------- источник апертурных строк ----------
  "analysis.source.title": "Aperture row source",
  "analysis.source.desc":
    "One row = one window [a_s, b_s] with the average current; the qscv_final header is mandatory",
  "analysis.source.fromRun": "From the latest run (simulation)",
  "analysis.source.runSelect": "Run",
  "analysis.source.runLabel": "run “{label}”",
  "analysis.source.loadBtn": "Load into the analyzer",
  "analysis.source.clientNote":
    "The conversion runs on the client: each aperture of a step becomes a row (leak_A = background, u_leak_ind_A = 0).",
  "analysis.source.csvTitle": "CSV import (acquisition.csv)",
  "analysis.source.csvPlaceholder": "Paste CSV with the header:\n{header}",
  "analysis.source.importBtn": "Import text",
  "analysis.source.fileAria": "CSV file",
  "analysis.source.journalRows": "Rows imported on the “Journal” tab",
  "analysis.source.availableRows": "Rows available: {n}",
  "analysis.source.journalLabel": "journal (import)",
  "analysis.source.useBtn": "Use",
  "analysis.source.loaded": "Loaded: {n} rows",
  "analysis.source.source": "source: {src}",
  "analysis.source.previewNote": "Showing the first {n} of {total} rows.",
  "analysis.th.vBefore": "v before, V",
  "analysis.th.vAfter": "v after, V",

  // ---------- параметры анализа ----------
  "analysis.options.title": "Analysis parameters (qscv_final)",
  "analysis.options.desc":
    "Model, gap handling, tail criteria and uncertainty terms — as in the qscv_final.py flags",
  "analysis.options.model": "Model",
  "analysis.options.modelNone": "none — no fit",
  "analysis.options.gaps": "Gaps",
  "analysis.options.gapsAria": "Gap handling",
  "analysis.options.gapCurrent": "Gap current bound, A",
  "analysis.options.tailPoints": "Windows in tail N",
  "analysis.options.tailLimit": "Current limit I_lim, A",
  "analysis.options.slopeLimit": "Slope limit S_lim, A/s",
  "analysis.options.kFactor": "Factor k",
  "analysis.options.uCurrent": "u current common, A",
  "analysis.options.uLeak": "u background common, A",
  "analysis.options.uClock": "u clock, rel.",
  "analysis.options.uDv": "u(ΔV_DUT), V",
  "analysis.runBtn": "Analyze",

  // ---------- таблица шагов анализа (steps.csv) ----------
  "analysis.steps.title": "Steps (steps.csv)",
  "analysis.steps.desc":
    "Step charges: observed, model-based over gaps, bound, corrected and the secant",
  "analysis.th.dir": "dir",
  "analysis.th.step": "step",
  "analysis.th.vMid": "V mid",
  "analysis.th.qGapModel": "Q_gap model",
  "analysis.th.qGapBound": "Q_gap bound",
  "analysis.th.qCorr": "Q corr",
  "analysis.th.tailB": "tail B",
  "analysis.th.tailS": "tail S",
  "analysis.th.tail": "tail",
  "analysis.th.gaps": "gaps, s",
  "analysis.th.usable": "usable",
  "analysis.th.flags": "flags",

  // ---------- подгонка модели (fits.json) ----------
  "analysis.fits.title": "Exponential model fit (fits.json)",
  "analysis.fits.desc":
    "i(t) = B + Σ A_m·e^(−t/τ_m); the component charge A·τ does not prove a trap mechanism (§9). The constant B is not integrated to infinity; the remaining tail is recorded but not added.",
  "analysis.th.model": "model",
  "analysis.th.qAt": "charge A·τ, C",
  "analysis.th.cond": "cond.",
  "analysis.th.conv": "conv.",
  "analysis.th.remTail": "rem. tail, C",

  // ---------- строгие пары fwd/rev (forward_reverse.csv) ----------
  "analysis.pairs.title": "Strict forward/reverse pairs (forward_reverse.csv)",
  "analysis.pairs.desc":
    "Only admitted QS steps of the same run; reverse is interpolated within the overlap region without extrapolation",
  "analysis.pairs.empty":
    "Strict pairs are empty because of gaps / missing reverse — this is expected, not an error and not zero hysteresis.",
  "analysis.pairs.th.vMid": "V mid, V",
  "analysis.pairs.th.cFwd": "C forward, F",
  "analysis.pairs.th.cRev": "C reverse (interp.), F",

  // ---------- ошибки, пустое состояние, границы применения ----------
  "analysis.errors.title": "Analysis errors ({n})",
  "analysis.empty": "Load rows and press “Analyze” — the results appear here.",
  "analysis.limits.title": "Scope and limitations",
  "analysis.limits.desc":
    "Offline analysis, not an instrument driver. No flag is a certificate of metrological attestation. Q_obs and the model Q_gap are correlated; their u cannot simply be added in quadrature.",

  // ---------- описания флагов (FLAG_DESCRIPTIONS, lib/qscv/types.ts) ----------
  "flag.PRECONDITION_NOT_CONFIRMED":
    "§7.1: initial state not confirmed by a separate preconditioning",
  "flag.TAIL_NOT_SETTLED":
    "§9: tail criterion |B|+k·u(B)≤I_lim or |S|+k·u(S)≤S_lim not met",
  "flag.GAPS_UNACCOUNTED": "gaps between windows not accounted for (gap-mode reject)",
  "flag.GAPS_BOUNDED_NOT_CORRECTED": "gaps bounded but not corrected (bound)",
  "flag.MODEL_DEPENDENT_GAP_CORRECTION":
    "gap correction via the exponential model is model-dependent",
  "flag.FIT_DIAGNOSTIC_WARNING":
    "fit diagnostics: reduced chi² > 5 or condition number > 1e8",
  "flag.COMPLIANCE_EXCEEDED": "current exceeded compliance",
  "flag.RANGE_OVERLOAD": "current measurement range overload",
  "flag.MISSED_START":
    "§6: the initial transient may have passed before the first aperture (timing loss)",
  "flag.INITIAL_GAP_PRESENT": "non-zero delay before the first aperture",
  "flag.FIRST_STEP_DIAGNOSTIC": "§7.1: the first step is diagnostic only",
  "flag.RC_INITIAL_GAP_SIGNIFICANT":
    "METHOD §5: τ=R·C (20 kΩ in the DC branch) — a noticeable share of the step charge passes before the first aperture",
  "flag.HF_NOT_ON_PLATEAU":
    "METHOD §9: the HF window ± sync margin does not lie on the step plateau",
  "flag.HF_DC_MISMATCH":
    "METHOD §9: DC difference (HF vdc vs QS V_after) exceeds the tolerance",
  "flag.RAMP_GUARD":
    "ramp guard step: outside the reporting span [V_start, V_end]; measured for completeness of the moving average window",
  "flag.RAMP_GUARD_CLIPPED":
    "ramp overshoot is limited by the system limit (±200 V, METHOD §12) — the moving average window is clipped at the boundary",
  "flag.RAMP_RATE_UNACHIEVABLE":
    "the step schedule is longer than ΔV/rate — the actual ramp rate is below the setpoint",
  "flag.PROTECTION_WINDOW_TRIPPED":
    "protection: detector window tripped (a_p > k·σ(a_p), correct sign)",
  "flag.PROTECTION_REVERSED":
    "protection: one-shot ramp reversal — the measurement continues on the reverse branch",
  "flag.PROTECTION_DUT_DAMAGED":
    "protection: the leakage derivative does not settle on the reverse sweep — DUT damaged, fast return to V_start",
  "flag.PROTECTION_FAST_RETURN":
    "protection fast return: apertures and HF were not measured (DUT damaged)",
};
