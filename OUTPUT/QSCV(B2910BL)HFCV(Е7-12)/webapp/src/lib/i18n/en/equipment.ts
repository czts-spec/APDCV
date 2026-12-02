/**
 * EN — панели «Оборудование» (EquipmentPanel, методика §4), «Верификация»
 * (VerificationPanel, §6) и «Журнал» (JournalPanel, §13).
 * Термины — Keysight EasyEXPERT / Quick I/V: self-cal, wiring, Force/Sense,
 * guard, aperture, compliance, DUT, VISA, SCPI; команды *IDN?/*TST?/*CAL? — verbatim.
 * Единицы СИ — латиницей (V, A, F, s, Ω, Hz) в обеих локалях.
 */
export const equipment: Record<string, string> = {
  // ---------- EquipmentPanel (методика §4) ----------
  "equip.title": "Equipment",
  "equip.subtitle":
    "Methodology §4: instrument passport, wiring, warm-up, self-calibration and pre-measurement checks",
  "equip.safety.title": "Limit voltage and current (§4)",
  "equip.safety.body":
    "The limit voltage of the B2910BL is not an allowed voltage for thin oxide. The compliance current is selected for the DUT, not for the maximum capability of the SMU.",

  "equip.passport.title": "Instrument passport",
  "equip.passport.desc":
    "SMU instance data and measurement conditions; stored in the database and included in the journal metadata (§13)",
  "equip.passport.model": "Model",
  "equip.passport.serial": "Serial number",
  "equip.passport.firmware": "Firmware",
  "equip.passport.fwPlaceholder": "e.g., 1.8.0",
  "equip.passport.calDate": "Calibration date",
  "equip.passport.temperature": "Temperature, °C",
  "equip.passport.warmup": "Warm-up before self-cal, min",
  "equip.passport.warmupHint": "User's Guide: 60 minutes of warm-up before *CAL?",

  "equip.selftest.title": "Self-test (*TST?)",
  "equip.selftest.subtitle": "done and passed",
  "equip.selftest.aria": "Self-test completed",
  "equip.selfcal.title": "Self-calibration (*CAL?)",
  "equip.selfcal.subtitle": "after 60 min of warm-up",
  "equip.selfcal.aria": "Self-calibration completed",

  "equip.wiring.label": "Wiring",
  "equip.wiring.4w": "4-wire (Force/Sense HI and LO, :SENS:REM ON)",
  "equip.wiring.2w": "2-wire",

  "equip.notes.label": "Notes: cables, shielding, guard, fixture",
  "equip.notes.placeholder": "Triax cable, length …, shield …, fixture …, reproducible sample position",

  "equip.save": "Save passport",
  "equip.saved": "Instrument passport saved",
  "equip.saveError": "Failed to save the passport: {error}",
  "equip.selfcalNote":
    "Self-calibration does not replace service calibration or the characterization of external fixtures.",

  "equip.wiringCard.title": "B2910BL to DUT wiring (MOS structure)",
  "equip.wiringCard.desc":
    "The 4-wire configuration removes the voltage drop across the current leads; guard reduces parasitic leakage currents",
  "equip.wiring.gate": "Gate",
  "equip.wiring.gate4w": "Gate (in the 4-wire configuration)",
  "equip.wiring.substrate": "Substrate / common contact",
  "equip.wiring.substrate4w": "Substrate (in the 4-wire configuration)",
  "equip.wiring.guard": "Cable shield; do NOT connect to Force/Sense LO",
  "equip.wiring.guardBadge": "do not connect to LO",

  "equip.checklist.title": "Pre-measurement checklist (§4)",
  "equip.checklist.desc": "Check off the completed items: {done} of {total}",
  "equip.checklist.passport": "Record the model, serial number, firmware, calibration date, and temperature",
  "equip.checklist.warmup": "60-minute warm-up and self-calibration (*CAL?)",
  "equip.checklist.cables": "Clean contacts, short fixed cables, shielding, reproducible sample position",
  "equip.checklist.dut": "Set the temperature, illumination, area, and DUT structure",
  "equip.checklist.fourWire": "Four-wire configuration (Force/Sense HI and LO connected to the DUT)",
  "equip.checklist.discharge": "With the output off — verify the absence of external charge and a safe discharge",

  "equip.commands.title": "Check commands",
  "equip.commands.desc":
    "Copy to the clipboard to send to the instrument via a VISA/SCPI terminal. Source: B2900B/BL Programming Guide / User's Guide",
  "equip.commands.copy": "Copy",
  "equip.commands.copied": "Copied: {cmd}",
  "equip.commands.copyError": "Failed to copy to the clipboard",
  "equip.commands.idn": "identification: manufacturer, model, serial number, firmware version",
  "equip.commands.tst": "instrument self-test",
  "equip.commands.cal": "self-calibration — after 60 minutes of warm-up",
  "equip.commands.rem": "four-wire configuration (remote sense)",
  "equip.commands.alert":
    "Verify exact parameters, ranges, and command behavior against the B2900B/BL Programming Guide and SCPI Command Reference for the installed firmware version.",
  "equip.selfcalDone.ok": "Self-calibration marked as done (warm-up ≥ 60 min)",
  "equip.selfcalDone.short": "Self-calibration marked as done (warm-up under 60 min — check §4)",

  // ---------- VerificationPanel (методика §6) ----------
  "verify.title": "Verification",
  "verify.subtitle":
    "Methodology §6: timing check on a reference C or RC before measuring the DUT — C·ΔV charge recovery",
  "verify.params.title": "Reference and verification parameters",
  "verify.params.desc":
    "The reference is connected in place of the DUT; the ΔV step and timing must match the working measurement settings",
  "verify.refType.label": "Reference type",
  "verify.refType.c": "C (capacitor)",
  "verify.ref.c": "Reference C, F",
  "verify.ref.r": "Reference R, Ω",
  "verify.dv": "ΔV step, V",
  "verify.timing.interval": "Interval, s",
  "verify.timing.aperture": "Aperture, s",
  "verify.timing.tranDelay": "Source delay, s",
  "verify.timing.acqDelay": "Measurement delay, s",
  "verify.timing.tranTime": "Transition time, s",
  "verify.timing.count": "Number of apertures",
  "verify.tolerance": "Recovery tolerance, %",
  "verify.noise": "Current noise, A",
  "verify.noise.hint": "instrument noise model used in the check",
  "verify.run": "Run verification",
  "verify.demoMissedStart": "Missed start (demo)",
  "verify.demoToast": "Measurement delay set to {delay} — demonstrates losing the start of the pulse (§6)",
  "verify.passToast": "Verification passed: charge recovered within tolerance",
  "verify.failToast": "Verification NOT passed: charge out of tolerance",
  "verify.errorToast": "Verification error: {error}",

  "verify.result.title": "Verification result",
  "verify.result.desc.pass": "Reference: charge recovered on a known network",
  "verify.result.desc.fail": "Reference: charge NOT recovered on a known network",
  "verify.result.passBadge": "Charge recovered within ±{pct}% tolerance",
  "verify.result.failBadge": "OUT OF TOLERANCE (±{pct}%)",
  "verify.result.qExpected": "Q expected = C·ΔV",
  "verify.result.qRecovered": "Q recovered = ΔQ_obs",
  "verify.result.error": "Error, %",
  "verify.result.trueWindows": "Truth (model) in windows",
  "verify.result.trueGaps": "Truth (model) in gaps",
  "verify.result.firstAperture": "First aperture: [{a}, {b}]",
  "verify.result.deadTime": "dead time: {v}",
  "verify.result.initialGap": "delay to the first aperture: {v}",

  "verify.apertures.title": "Aperture records ({n})",
  "verify.apertures.col.j": "j",
  "verify.apertures.col.a": "a, s",
  "verify.apertures.col.b": "b, s",
  "verify.apertures.col.duration": "duration",
  "verify.apertures.col.iavg": "Ī, A",
  "verify.apertures.col.ui": "u_i, A",
  "verify.apertures.col.status": "status",

  "verify.checks.title": "Control checks",
  "verify.checks.info": "info",

  "verify.quote.title": "Methodology §6",
  "verify.quote.body":
    "The timer period is not equal to the aperture. The rate at which readings are output does not by itself characterize the bandwidth or the ability to capture a short peak. If the start of the pulse is missed, a late zero current does not prove that the charge is correct.",
  "verify.empty": "Set the reference parameters and run the verification — the result will appear here.",
  "verify.visaAlert":
    "A Python/VISA loop does not provide microsecond synchronization; the actual delays are set by the instrument's trigger model. The verification runs on a known C and RC before the DUT is connected.",
  "verify.rcLine": "Parameters of the current form: C = {c}, R = {r}, τ = {tau} — compare with the actual reference.",

  // ---------- JournalPanel (методика §13) ----------
  "journal.title": "Journal",
  "journal.subtitle": "Methodology §13: one row per aperture; CSV and metadata export, import for offline analysis",

  "journal.source.title": "Run to export",
  "journal.source.desc": "Current session runs or runs saved in the database",
  "journal.source.empty": "No runs: run a measurement or wait for saved runs to appear in the database.",
  "journal.source.selectAria": "Run",
  "journal.source.placeholder": "Select a run",
  "journal.source.current": "Current: {label}",
  "journal.source.saved": "Saved: {label}",
  "journal.source.load": "Load",
  "journal.source.noRun": "No run selected",
  "journal.source.selectFirst": "Select a run first",
  "journal.run.steps": "{n} steps",
  "journal.run.apertures": "{n} apertures",
  "journal.run.stopped": "stopped ({reason})",
  "journal.run.completed": "completed normally",
  "journal.run.loadedCurrent": "Selected the current run: {label}",
  "journal.run.loaded": "Run loaded: {label}",
  "journal.run.loadError": "Failed to load the run: {error}",

  "journal.format.label": "Journal format",
  "journal.format.methodology": "methodology (§13: per-aperture status and background)",
  "journal.format.qscvFinal": "qscv_final (acquisition.csv)",
  "journal.format.qscvFinalHf": "qscv_final_hf (acquisition.csv + derive-voltage, METHOD §11)",

  "journal.preview": "Preview",
  "journal.downloadCsv": "Download CSV",
  "journal.downloadJson": "Download metadata (JSON)",
  "journal.metaNote":
    "Metadata: separately save range settings, NPLC/aperture, timers, autozero/filters, calibration, temperature, fixture, and preparation (§13).",
  "journal.preview.title": "Preview: {n} data rows",
  "journal.preview.done": "Journal preview ready",
  "journal.export.error": "Journal export failed: {error}",
  "journal.csv.saved": "CSV saved (UTF-8 with BOM for Excel)",
  "journal.csv.error": "Download failed: {error}",
  "journal.json.saved": "Metadata saved",

  "journal.import.title": "CSV import",
  "journal.import.desc": "Rows go to the Data analysis tab; the header matches the qscv_final format",
  "journal.import.placeholder": "Paste CSV with the header:\n{header}",
  "journal.import.button": "Import text",
  "journal.import.fileAria": "CSV file to import",
  "journal.import.empty": "Empty CSV — paste the text or select a file",
  "journal.import.done": "Rows imported: {n}. Next — the Data analysis tab",
  "journal.import.error": "Import failed: {error}",

  "journal.alert.title": "Journal — primary data (§13)",
  "journal.alert.body":
    "One row per aperture with the actual [a_s, b_s] boundaries: this is the primary record from which any processing (C–V, fits, pairs) is reproducible offline. Imported rows are passed to the Data analysis tab without re-querying the instrument.",
};
