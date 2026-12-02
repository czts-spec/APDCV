/**
 * EN — общие элементы панелей (shared.tsx): бейджи да/нет, причины остановки
 * прогона, направление/протокол, подписи SVG-диаграммы тайминга B2900.
 */
export const common: Record<string, string> = {
  "common.yes": "yes",
  "common.no": "no",

  // причины остановки прогона (stopReasonText)
  "stop.BREAKDOWN_OR_LEAKAGE_GROWTH": "breakdown / leakage growth",
  "stop.OVERLOAD": "measurement range overload",
  "stop.COMPLIANCE": "compliance tripped",
  "stop.INSTABILITY": "instability",
  "stop.TIMING_LOSS": "timing loss",
  "stop.TAIL_NOT_SETTLED": "tail did not pass the acceptance (stopOnTailFail)",
  "stop.PROTECTION_REVERSAL": "protection: ramp reversal by leakage derivative (one-shot)",
  "stop.PROTECTION_DUT_DAMAGED": "protection: DUT damaged (derivative did not settle on the reverse sweep)",

  // направление / протокол (directionLabel, protocolLabel)
  "common.direction.forward": "forward sweep",
  "common.direction.reverse": "reverse sweep",
  "common.protocol.b": "Protocol B — charge (apertures)",
  "common.protocol.a": "Protocol A — linear ramp (Kuhn)",

  // SVG-диаграмма тайминга (TimingDiagram)
  "td.aria": "Timing diagram: source transition and aperture windows",
  "td.positive": "Timer period must be positive — diagram unavailable",
  "td.vPrev": "V_before",
  "td.vNext": "V_after",
  "td.t": "t, s",
  "td.timerNote": "timer period ≠ aperture (§6)",
  "td.aperture": "aperture",
  "td.dead": "dead",
  "td.delayFirst": "delay to first aperture",
  "td.deadTime": "dead time = interval − aperture",
};
