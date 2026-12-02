/**
 * RU — общие элементы панелей (shared.tsx): бейджи да/нет, причины остановки
 * прогона, направление/протокол, подписи SVG-диаграммы тайминга B2900.
 */
export const common: Record<string, string> = {
  "common.yes": "да",
  "common.no": "нет",

  // причины остановки прогона (stopReasonText)
  "stop.BREAKDOWN_OR_LEAKAGE_GROWTH": "пробой / рост утечки",
  "stop.OVERLOAD": "перегрузка диапазона измерения",
  "stop.COMPLIANCE": "недопустимый compliance",
  "stop.INSTABILITY": "неустойчивость",
  "stop.TIMING_LOSS": "потеря временной привязки",
  "stop.TAIL_NOT_SETTLED": "хвост не прошёл допуск (stopOnTailFail)",
  "stop.PROTECTION_REVERSAL": "защита: разворот рампы по производной утечки (однократный)",
  "stop.PROTECTION_DUT_DAMAGED": "защита: DUT повреждён (производная не успокоилась на обратном ходу)",

  // направление / протокол (directionLabel, protocolLabel)
  "common.direction.forward": "прямой ход",
  "common.direction.reverse": "обратный ход",
  "common.protocol.b": "Protocol B — зарядовый (апертуры)",
  "common.protocol.a": "Protocol A — линейная развёртка (Кун)",

  // SVG-диаграмма тайминга (TimingDiagram)
  "td.aria": "Временная диаграмма: переход источника и окна апертур",
  "td.positive": "Период таймера должен быть положительным — диаграмма недоступна",
  "td.vPrev": "V_до",
  "td.vNext": "V_после",
  "td.t": "t, с",
  "td.timerNote": "период таймера ≠ апертура (§6)",
  "td.aperture": "апертура",
  "td.dead": "мёртвое",
  "td.delayFirst": "задержка до первой апертуры",
  "td.deadTime": "мёртвое время = интервал − апертура",
};
