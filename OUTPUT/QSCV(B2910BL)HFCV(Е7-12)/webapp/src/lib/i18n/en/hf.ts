/**
 * EN — ВЧ-опция Е7-12 (HfSection: HfOptionCard + HfResultsSection) и панель
 * SCPI-скрипта (ScpiPanel). Терминология Keysight: HF option, combined QS+HF
 * run, carrier 1 MHz, CG mode, level ×0.1/×1, range AUTO, averaging, cycle
 * time; КОП → GPIB. Единицы СИ — латиницей (METHOD §2–§12 сохранены).
 */
export const hf: Record<string, string> = {
  // ---------- HfOptionCard (паспорт и переключатель ВЧ-опции) ----------
  "hf.title": "HF option — E7-12 (combined QS+HF run, METHOD.pdf)",
  "hf.intro":
    "HF C–V is acquired SIMULTANEOUSLY with the SMU QS measurement on the same DUT: E7-12 (CG, 1 MHz) measures complex admittance on the plateau of every step. Requires protocol B (aperture_charge). Launched by the shared measurement Run button. E7-12 has its own VISA resource (UsbGpib V2 adapter), separate from the SMU B2910BL.",
  "hf.enableAria": "Enable the E7-12 HF option",
  "hf.enableLabel":
    "Allow HF C–V (E7-12, carrier 1 MHz, CG only) in the same run. The Run button becomes “QS + HF”; HF records, combined curves and exports appear below on this tab.",
  "hf.biasTitle": "Bias from E7-12 is never used",
  "hf.note":
    "Bias is sourced by the B2910BL through the native E7-12 input (20 kΩ in the DC branch, not in the 1 MHz path). The internal E7-12 bias unit is not fit for measurement and is never used: bytes 0x48/0x40/0x5x/0x6x/0x7x are rejected at the driver level.",
  "hf.gpibAddr": "GPIB address (1..30)",
  "hf.visaLabel": "E7-12 VISA resource — its own",
  "hf.visaPlaceholder": "USB0::0x03EB::0x2065::…::INSTR — empty = UsbGpib V2 autodetect",
  "hf.visaHint":
    "UsbGpib V2 adapter (VID 03EB / PID 2065) — a separate VISA session, not the SMU B2910BL resource. Empty — autodetect by VID/PID; the instrument GPIB address is set separately (!addr).",
  "hf.level": "Signal level",
  "hf.levelAria": "E7-12 signal level",
  "hf.level.x01": "×0.1 (0.1 V)",
  "hf.level.x1": "×1 (1.0 V)",
  "hf.range": "Range",
  "hf.rangeAria": "E7-12 range",
  "hf.range.auto": "AUTO",
  "hf.averages": "Averaging (GET triggers per plateau)",
  "hf.cycleTime": "Cycle time, s (0.15…0.5)",
  "hf.timeBound": "Sync boundary, s",
  "hf.vac": "Vac on DUT (RMS), V",
  "hf.rBias": "DC branch R, Ω (native input)",
  "hf.rBiasHint": "METHOD §2/§11: 20 kΩ; DC branch only, not the 1 MHz path",
  "hf.uC": "u(Cp)/Cp — noise (sim.)",
  "hf.uG": "u(Gp), S — noise (sim.)",
  "hf.simHint": "Simulation input, not a passport value",
  "hf.tau.pre": "τ = R·C ≈ ",
  "hf.tau.value": "{v} s",
  "hf.tau.post":
    " — RC estimate of the charge delivered through the DC branch (METHOD §5; does not guarantee the transition is fully captured)",
  "hf.sup.pre": "1 MHz suppression by the aperture |sin(πfT)/(πfT)| ≈ ",
  "hf.sup.post": " (T = {t} s; METHOD §8)",
  "hf.systemLimit": "System limit 200 V (§12): E7-12 + source + cables + fixture + DUT",
  "hf.reset": "Reset E7-12 passport",

  // ---------- HfResultsSection (совместные записи QS+HF и экспорт) ----------
  "hf.export.empty": "No data: run the combined QS + HF measurement first",
  "hf.export.written": "File written: {file}",
  "hf.recordsTitle": "Joint QS+HF records (§9)",
  "hf.recordsDesc":
    "Joined by run/direction/step; HF window ± sync boundary — on the plateau; DC difference (vdc vs V_after) — diagnostics",
  "hf.col.step": "Step",
  "hf.col.dir": "Dir.",
  "hf.col.vs": "V_S before→after, V",
  "hf.col.vdut": "V_DUT before→after, V",
  "hf.col.ibias": "I_bias, A",
  "hf.col.csec": "C_sec, F",
  "hf.col.cp": "Cp (1 MHz), F",
  "hf.col.gp": "Gp, S",
  "hf.col.delta": "Δ DC, V",
  "hf.col.plateau": "Plateau",
  "hf.col.hfRec": "HF rec.",
  "hf.plateau.ok": "window on plateau",
  "hf.plateau.fail": "off plateau",
  "hf.flagsTitle": "Methodology remarks",
  "hf.flag.HF_NOT_ON_PLATEAU": "HF window not on the plateau (§9)",
  "hf.flag.HF_DC_MISMATCH": "DC difference exceeds the tolerance (§9)",
  "hf.flag.rc": "τ=R·C: noticeable step charge before the first aperture (§5)",
  "hf.visaAutodetect": "autodetect (UsbGpib V2)",
  "hf.runConfig":
    "Run configuration: aperture {ap} s; E7-12 GPIB address — {addr}; E7-12 VISA resource — {visa} — its own, separate from the SMU; GET-trigger averaging — {avg}; Vac — {vac} V (RMS).",
  "hf.exportTitle": "HF option export (qscv_final.py formats, METHOD §11)",
  "hf.exportDesc":
    "hf.csv — one row per HF measurement; acquisition.csv — with --derive-voltage columns; GPIB log — E7-12 traffic for a real run",
  "hf.btn.hfCsv": "hf.csv (E7-12, §11)",
  "hf.btn.acqCsv": "acquisition.csv (+ derive-voltage)",
  "hf.btn.jointCsv": "joint_records.csv (§9)",
  "hf.kop.empty": "No data for the GPIB log",
  "hf.kop.written": "E7-12 GPIB log written",
  "hf.btn.kopLog": "E7-12 GPIB log",

  // ---------- ScpiPanel (панель SCPI-скрипта) ----------
  "scpi.title": "SCPI script",
  "scpi.subtitle": "Generates the command sequence for a real B2910BL from the current measurement passport",
  "scpi.paramsTitle": "Generation parameters",
  "scpi.paramsDesc": "Numeric values are taken from the “Measurement passport” tab",
  "scpi.protocol": "Protocol",
  "scpi.direction": "Primary direction",
  "scpi.directionAria": "Direction",
  "scpi.dir.forward": "forward sweep (UP)",
  "scpi.dir.reverse": "reverse sweep (DOWN)",
  "scpi.bothSweeps": "Both sweeps",
  "scpi.bothSweepsHint": "forward + reverse sweep in one script",
  "scpi.reverseAria": "Enable the reverse sweep",
  "scpi.generate": "Generate",
  "scpi.generated": "Script generated: {n} commands",
  "scpi.genError": "Generation failed: {error}",
  "scpi.scriptTitle": "Script",
  "scpi.scriptDesc": "One command per line; comments follow “—”",
  "scpi.copied": "Script copied to clipboard",
  "scpi.copyFail": "Failed to copy",
  "scpi.copy": "Copy",
  "scpi.saved": ".scpi file saved",
  "scpi.download": "Download .scpi",
  "scpi.commandsTitle": "Commands with comments ({n})",
  "scpi.col.cmd": "Command",
  "scpi.col.comment": "Comment",
  "scpi.empty": "Set the parameters and click “Generate” — the script will appear here.",
  "scpi.verifyTitle": "Cross-check required",
  "scpi.verifyDesc":
    "Numeric settings must be reconciled with the timing diagrams of the Programming Guide and SCPI Reference for this exact B2910BL (§5). Cross-check autozero/filters against the SCPI Command Reference.",
};
