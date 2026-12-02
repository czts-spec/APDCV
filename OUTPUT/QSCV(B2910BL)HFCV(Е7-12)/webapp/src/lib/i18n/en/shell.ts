/**
 * EN — панель прибора (FrontPanel), оболочка воркбенча (page), зона графиков
 * (GraphZone), 3D-панель APD, тосты запуска и выбора языка.
 * Термины — как в Keysight EasyEXPERT / Quick I/V: Live, Run, Abort.
 */
export const shell: Record<string, string> = {
  // ---------- FrontPanel (панель прибора) ----------
  "fp.subtitle": "Instrument front panel + workbench · Methodology §1–14 · METHOD (QS+HF)",
  "fp.run": "▶ Run",
  "fp.runHf": "▶ QS + HF",
  "fp.running": "Running…",
  "fp.abort": "■ Abort",
  "fp.abortTitle":
    "Abort: cancel the run; the current run is discarded and is not saved to the journal (§13)",
  "fp.led.sim": "SIM",
  "fp.led.simTitle":
    "Webapp — offline DUT model (no instrument connected): engine calculator",
  "fp.led.run": "RUN",
  "fp.led.runTitle": "Measurement sequence is running",
  "fp.led.hf": "HF E7-12",
  "fp.led.hfTitle": "HF option on: combined QS+HF run, 1 MHz (CG)",
  "fp.led.prot": "PROT",
  "fp.led.protTitle.on": "E7-12 protection enabled (leakage-derivative detector)",
  "fp.led.protTitle.off": "E7-12 protection off",
  "fp.led.protTitle.tripped":
    "E7-12 protection tripped: ramp reversal / verdict (see the Measurement panel)",
  "fp.download.title":
    "Standalone single-file script: tkinter workbench + PyVISA (optional), femtofarads, combined QS+HF run (E7-12)",
  "fp.download.full": "qscvHF_b2910bl712.py · fF + HF (E7-12)",
  "fp.download.short": "script .py",
  "fp.theme": "Toggle theme",
  "fp.lang": "Interface language",
  "fp.readout.vrange": "V range",
  "fp.readout.vstep": "ΔV step",
  "fp.readout.apertures": "apertures/step",
  "fp.readout.aperture": "aperture",
  "fp.readout.icomp": "I comp",
  "fp.readout.protocol": "protocol",
  "fp.readout.protB": "B: charge",
  "fp.readout.protA": "A: ramp",
  "fp.readout.ramp": "ramp",
  "fp.readout.rampStepRate": "step+rate {rate} V/s",
  "fp.readout.rampRate": "rate {rate} V/s",
  "fp.busy": "busy: {what}",
  "fp.runsCount": "runs: {n}",
  "fp.simMode": "simulation mode (no instrument connected)",

  // ---------- busy-индикатор ----------
  "busy.run": "measuring",
  "busy.load-run": "loading run",
  "busy.load-run-results": "loading run results",
  "busy.verify": "verifying timing",

  // ---------- оболочка воркбенча (page.tsx) ----------
  "page.panelsAria": "Workbench panels",
  "page.dockTitle": "Panels (experiment order)",
  "page.savedRuns": "Saved runs",
  "page.dockNote":
    "The chart is pinned above the settings; drag the handle under the chart to change its height.",
  "page.graphZoneAria": "Charts — pinned top zone of the workbench",
  "page.panelZoneAria": "Active settings panel — continuous document below the pinned chart",
  "page.footer.wiring4": "4-wire (Force/Sense HI → gate)",
  "page.footer.wiring2": "2-wire",
  "page.footer.protocolB": "Protocol B: charge (apertures)",
  "page.footer.protocolA": "Protocol A: linear ramp (Kuhn)",
  "page.footer.dut": "DUT",
  "page.footer.ramp": "ramp",
  "page.footer.rampStep": "step+rate",
  "page.footer.rampRate": "rate",
  "page.footer.guardSteps": "guard {n} steps",
  "page.footer.icomp": "I comp",

  // ---------- тосты оболочки ----------
  "toast.instrumentDbError": "Instrument passport: database unavailable ({error})",
  "toast.runLoaded": "Run loaded: {label}",
  "toast.runLoadError": "Failed to load run: {error}",

  // ---------- тосты контроллера запуска (run-actions) ----------
  "run.done": "Measurement complete: {runs} run(s), {steps} steps total",
  "run.qsHfDone":
    "Combined QS+HF run complete: {runs} run(s), {hf} HF records (E7-12, CG, 1 MHz)",
  "run.aborted": "Measurement aborted (■ Abort): result discarded, not saved to the journal",
  "run.error": "Measurement failed: {error}",
  "run.qsHfError": "Combined QS+HF run failed: {error}",

  // ---------- навигация дока (порядок опыта) ----------
  "nav.equipment.label": "Equipment",
  "nav.equipment.hint": "§4: instrument passport, connections, self-cal; E7-12 — own VISA resource",
  "nav.passport.label": "Measurement passport",
  "nav.passport.hint": "§5: parameters before the run; ramp (mode, rate, guard), E7-12 protection",
  "nav.verification.label": "Verification",
  "nav.verification.hint": "§6: timing check on C and RC",
  "nav.measurement.label": "Measurement",
  "nav.measurement.hint": "§7: B2910BL SMU — step-by-step procedure; HF option (E7-12) — combined QS+HF run",
  "nav.results.label": "Results",
  "nav.results.hint": "§8–12: charge, C–V, tail, energy, uncertainty; protection reversal point",
  "nav.analysis.label": "Data analysis",
  "nav.analysis.hint": "qscv_final: fits, gaps, fwd/rev",
  "nav.journal.label": "CSV journal",
  "nav.journal.hint": "§13: one row per aperture, export/import; guard steps with isGuard",
  "nav.scpi.label": "SCPI script",
  "nav.scpi.hint": "Verified B2900B/BL commands; ramp with guard and protection reversal",
  "nav.reference.label": "Reference",
  "nav.reference.hint": "§2–3, §8–11: terms, formulas, examples",

  // ---------- GraphZone (закреплённая зона графиков) ----------
  "graph.resize": "Resize chart zone",
  "graph.resizeHint": "Drag to change the chart height (Arrow Up/Down when focused)",
  "graph.tab.cv": "C–V",
  "graph.tab.hf": "QS+HF",
  "graph.tab.apd": "3D C_p(V,f)",
  "graph.runningSuffix": " — running…",
  "graph.status.runs":
    "{n} run(s) in memory · chart pinned above the settings — the Live curve stays visible while you edit parameters",
  "graph.status.empty": "no runs yet · the chart appears after Run (▶)",
  "graph.status.hf": " · HF option (E7-12) enabled",

  // ---------- 3D-панель APD ----------
  "apd.intro":
    "Layered APD model (reach-through): C_dep(V) — quasistatic; the undepleted stack is a series RC (σ = qμN); C_p(V,f) is what frequency f \u201csees\u201d. The red line is the slice at f = {f}. Model parameters are nominal (source: inbox/APD_LAYER/apd_layer_model.py, czts-spec/APDCV).",
  "apd.slice": "slice {f}",
  "apd.modelParams": "Model parameters (nominal)",
  "apd.reset": "reset",
  "apd.resetAria": "Reset model parameters",
  "apd.resetTitle": "Reset to the CONFIG of the source",
  "apd.col.layer": "layer",
  "apd.col.N": "N, cm⁻³",
  "apd.col.d": "d, µm",
  "apd.col.mu": "µ, cm²/(V·s)",
  "apd.col.rho": "ρ, Ω·cm",
  "apd.aria.N": "N of layer {n}",
  "apd.aria.d": "thickness of layer {n}",
  "apd.aria.mu": "mobility of layer {n}",
  "apd.area": "A, cm²",
  "apd.fslice": "slice f, Hz",
  "apd.fsliceHint": "surface grid 1 kHz…1 GHz; slice lg f = {v}",
  "apd.suitability": "{f} suitability map vs bias",
  "apd.col.w": "w, µm",
  "apd.col.cdep": "C_dep, pF",
  "apd.col.cp": "C_p, pF",
  "apd.col.delta": "δ, %",
  "apd.col.wtau": "ωτ_eff",
  "apd.col.verdict": "verdict",
  "apd.col.v": "V, V",
  "apd.vbi": "Vbi, V",
  "apd.verdict.ok": "ok",
  "apd.verdict.borderline": "borderline",
  "apd.verdict.not-hf": "NOT HF",
  "apd.deltaNote":
    "δ = 1 − C_p/C_dep — deviation of the quasistatic value at {f} (R_neutral·C_depleted series). {bad} {mid}",
  "apd.zone.bad": "δ≥5 %: V∈[{a}, {b}] V.",
  "apd.zone.badNone": "δ≥5 %: none.",
  "apd.zone.mid": "1 %≤δ<5 %: V∈[{a}, {b}] V.",
  "apd.zone.midNone": "1 %≤δ<5 %: none.",
  "apd.axis.x": "V, V",
  "apd.axis.y": "lg f, Hz",
  "apd.axis.z": "lg C_p, pF",
};
