/**
 * RU — панель «Результаты» (ResultsPanel), панель «Анализ данных»
 * (AnalysisPanel) и описания флагов flag.* (фолбэк — lib/qscv/types.ts).
 * Терминология прибора — латиницей в тексте: Live, Run, Abort, Compliance,
 * DUT, guard, SCPI, PLC; единицы СИ — латиницей (V, A, F, s, C, J, Hz, Ω).
 */
export const results: Record<string, string> = {
  // ---------- ResultsPanel: заголовок, пустое состояние, сохранённые прогоны ----------
  "results.title": "Результаты",
  "results.subtitle":
    "Методика §8–12: заряд перехода, секущая C–V, хвост, энергия, неопределённость",
  "results.empty.hint":
    "Запустите измерение (▶ на панели прибора) или загрузите сохранённый прогон — кривая появится в верхней зоне.",
  "results.saved.title": "Сохранённые прогоны",
  "results.saved.desc": "Загрузка из базы данных журнала (§13)",
  "results.saved.load": "Загрузить",
  "results.loadRun.done": "Прогон загружен: {label}",
  "results.loadRun.fail": "Не удалось загрузить прогон: {msg}",

  // ---------- бейджи прогона и сводка ----------
  "results.runBadge": "{dir}, цикл {n}",
  "results.badge.damaged": "вердикт защиты: DUT повреждён (шаг {step})",
  "results.badge.reversal": "разворот защиты на {v} V (однократный)",
  "results.badge.stopped": "остановлен: {reason}",
  "results.badge.reversalFrom": "ветвь начата защитой от {v} V",
  "results.protoA": "протокол A",
  "results.protoB": "протокол B",
  "results.summary": "{proto} · шагов {n} · пригодно {ok}/{total}",

  // ---------- телеметрия защиты Е7-12 ----------
  "results.prot.title": "Защита Е7-12 — телеметрия детектора",
  // desc.pre / desc.post — вокруг HTML-разметки (a<sub>p</sub> > k·σ(a<sub>p</sub>))
  "results.prot.desc.pre":
    "Установившаяся утечка L_k (оценка хвоста апертур) по шагам рампы; сработавшие окна детектора",
  "results.prot.desc.post": "отмечены; подтверждение — подряд — разворот",
  "results.prot.reversalAt": "разворот: {v}",
  "results.prot.verdict": "вердикт: DUT повреждён",
  "results.prot.windows": "окон сработало: {n} / {total}",
  "results.prot.xLabel": "V середина шага, V",
  "results.prot.significance": "значимость a/σ",
  "results.prot.reversal": "разворот",
  "results.prot.leak": "утечка L_k",
  "results.prot.tripped": "окно сработало",
  "results.prot.note":
    "Линейная утечка — кривизна a₂≈0, окна не срабатывают; предпробой — суперлинейный рост, окна срабатывают (красные точки); подтверждение несколькими окнами подряд — однократный разворот рампы (не блокировка). Окно детектора — причинное: только прошедшие шаги.",

  // ---------- таблица шагов ----------
  "results.steps.title": "Шаги прогона",
  "results.steps.desc":
    "Щелчок по строке открывает деталь шага ниже (апертуры, флаги, подгонка, энергия)",
  "results.th.step": "шаг",
  "results.th.vBefore": "V до",
  "results.th.vAfter": "V после",
  "results.th.vMid": "V серед",
  "results.th.qCorr": "ΔQ корр",
  "results.th.tailB": "B хвоста",
  "results.th.tailS": "S хвоста",
  "results.th.tail": "хвост",
  "results.th.flags": "флаги",
  "results.th.usable": "годен",
  "results.badge.tailFail": "не сошёлся",

  // ---------- деталь шага ----------
  "results.stepDetail.title": "Деталь шага {n} ({dir}) — {from} → {to}",
  "results.stepDetail.desc":
    "Измерено/рассчитано из данных; «истина» — только для симуляции (разделение §13)",

  // ---------- апертурный график и таблица ----------
  "results.apertures.chartTitle": "Ток по апертурам: Ī_j − L_j",
  "results.apertures.xLabel": "t (середина окна), ms",
  "results.apertures.tailName": "хвост: B + S(t−t̄)",
  "results.apertures.modelName": "модель {m}",
  "results.apertures.note":
    "Линия хвоста продлена на весь домен для наглядности; окно подгонки — последние {n} окон (tailPoints = {tp}).",
  "results.apertures.records": "Апертурные записи шага ({n})",
  "results.th.lBg": "L (фон), A",
  "results.th.status": "статус",

  // ---------- пропуски ----------
  "results.gaps.total": "Суммарная длительность пропусков",
  "results.gaps.intervals": "Интервалы пропусков [l, r], s",

  // ---------- протокол А (Кун) ----------
  "results.kuhn.title": "Протокол A — одиночное измерение на ступени",
  "results.kuhn.cLeak": "C с коррекцией утечки",

  // ---------- флаги ----------
  "results.flags.title": "Флаги шага",
  "results.flags.none": "Флагов нет — шаг прошёл проверки.",

  // ---------- экспоненциальная подгонка ----------
  "results.fit.title": "Экспоненциальная подгонка (модель {m})",
  "results.fit.th.component": "компонента",
  "results.fit.th.q": "заряд A·τ, C",
  "results.fit.condition": "обусловленность",
  "results.fit.success": "успех подгонки",
  "results.fit.remaining": "оставшийся хвост",
  "results.fit.note":
    "Компонентный заряд A·τ не доказывает механизм ловушек (§9). Оставшийся экспоненциальный хвост записан, но к результату автоматически не прибавляется.",

  // ---------- истина (симуляция) ----------
  "results.truth.title":
    "Истина (модель симуляции) — разделение §13: измерено/рассчитано/восстановлено/истина",
  "results.truth.qFast": "Q быстрая ветвь",
  "results.truth.qBranch": "Q ветвь {n} (за окно)",
  "results.truth.qLeak": "Q утечка (за окно)",
  "results.truth.qReg": "Q истина в окнах",
  "results.truth.qGaps": "Q истина в пропусках",
  "results.truth.qTotal": "Q полного перехода",
  "results.truth.cSec": "C_sec истина",
  "results.truth.dev": "отклонение измеренной",

  // ---------- энергия (§10) ----------
  "results.energy.title": "Энергия шага (§10)",
  "results.energy.dU": "ΔU запасённой",
  "results.energy.dissip": "диссипация модели",
  "results.energy.residual": "невязка баланса (≈0)",
  "results.energy.wPortRun": "W_port за прогон",
  "results.energy.dURun": "ΔU за прогон",
  "results.energy.dissipRun": "диссипация за прогон",
  "results.energy.loop": "∮V dQ (гистерезис)",
  "results.energy.note":
    "W_port=∫V·I dt; при утечке, trapping, гистерезисе работа порта ≠ автоматически изменению запасённой энергии (§10). ∮V dQ за цикл — гистерезисные потери.",

  // ---------- неопределённость (§12) ----------
  "results.u.title": "Неопределённость шага (§12)",
  "results.u.qgapFit": "u(Qgap) только от fit",
  "results.u.note":
    "Общие offset/gain и корреляции не уменьшаются как независимый шум; полный бюджет C=Q/ΔV учитывает covariance(Q,ΔV). Q_obs и модельный Q_gap коррелированы.",

  // ---------- сходимость заряда (§9) ----------
  "results.conv.title": "Сходимость заряда по записи (§9)",
  "results.conv.desc":
    "Q(T) = Σ (Ī_j−L_j)(b_j−a_j) по окнам с b_j ≤ T; пунктир — скорректированный заряд шага",
  "results.conv.xLabel": "T (конец окна), ms",
  "results.conv.series": "накопленный заряд Q(T)",
  "results.conv.alert":
    "Решающая проверка — сходимость заряда при увеличении записи. Если сходимости нет, сообщают C_sec(V; T_obs, подготовка), а не безусловную равновесную C_qs.",

  // ---------- AnalysisPanel: заголовок и тосты ----------
  "analysis.title": "Анализ данных",
  "analysis.subtitle":
    "Порт qscv_final.py: офлайн-анализ апертурных записей — фиты, пропуски, пары forward/reverse",
  "analysis.toast.emptyCsv": "Пустой CSV: вставьте текст или выберите файл",
  "analysis.toast.imported": "Импортировано строк: {n}",
  "analysis.toast.importFail": "Ошибка импорта CSV: {msg}",
  "analysis.toast.noRows": "Нет строк для анализа — загрузите источник данных",
  "analysis.toast.done": "Анализ выполнен: шагов {n}, пригодно {ok}, пар {p}",
  "analysis.toast.fail": "Ошибка анализа: {msg}",
  "analysis.toast.rowsFromRun": "Загружено строк из прогона: {n}",
  "analysis.toast.rowsFromJournal": "Загружено строк из журнала: {n}",

  // ---------- источник апертурных строк ----------
  "analysis.source.title": "Источник апертурных строк",
  "analysis.source.desc":
    "Одна строка = одно окно [a_s, b_s] со средним током; обязательный заголовок qscv_final",
  "analysis.source.fromRun": "Из последнего прогона (симуляция)",
  "analysis.source.runSelect": "Прогон",
  "analysis.source.runLabel": "прогон «{label}»",
  "analysis.source.loadBtn": "Загрузить в анализатор",
  "analysis.source.clientNote":
    "Преобразование выполняется на клиенте: каждая апертура шага становится строкой (leak_A = фон, u_leak_ind_A = 0).",
  "analysis.source.csvTitle": "Импорт CSV (acquisition.csv)",
  "analysis.source.csvPlaceholder": "Вставьте CSV с заголовком:\n{header}",
  "analysis.source.importBtn": "Импортировать текст",
  "analysis.source.fileAria": "Файл CSV",
  "analysis.source.journalRows": "Строки, импортированные на вкладке «Журнал»",
  "analysis.source.availableRows": "Доступно строк: {n}",
  "analysis.source.journalLabel": "журнал (импорт)",
  "analysis.source.useBtn": "Использовать",
  "analysis.source.loaded": "Загружено: {n} строк",
  "analysis.source.source": "источник: {src}",
  "analysis.source.previewNote": "Показаны первые {n} строк из {total}.",
  "analysis.th.vBefore": "v до, V",
  "analysis.th.vAfter": "v после, V",

  // ---------- параметры анализа ----------
  "analysis.options.title": "Параметры анализа (qscv_final)",
  "analysis.options.desc":
    "Модель, обработка пропусков, критерии хвоста и члены неопределённости — как флаги qscv_final.py",
  "analysis.options.model": "Модель",
  "analysis.options.modelNone": "none — без подгонки",
  "analysis.options.gaps": "Пропуски",
  "analysis.options.gapsAria": "Обработка пропусков",
  "analysis.options.gapCurrent": "Граница тока пропуска, A",
  "analysis.options.tailPoints": "Окон в хвосте N",
  "analysis.options.tailLimit": "Предел тока I_lim, A",
  "analysis.options.slopeLimit": "Предел наклона S_lim, A/s",
  "analysis.options.kFactor": "Коэффициент k",
  "analysis.options.uCurrent": "u ток общий, A",
  "analysis.options.uLeak": "u фон общий, A",
  "analysis.options.uClock": "u тактовая, отн.",
  "analysis.options.uDv": "u(ΔV_DUT), V",
  "analysis.runBtn": "Анализировать",

  // ---------- таблица шагов анализа (steps.csv) ----------
  "analysis.steps.title": "Шаги (steps.csv)",
  "analysis.steps.desc":
    "Заряды по шагам: наблюдённый, модельный по пропускам, граница, скорректированный и секущая",
  "analysis.th.dir": "напр.",
  "analysis.th.step": "шаг",
  "analysis.th.vMid": "V серед",
  "analysis.th.qGapModel": "Q_gap модель",
  "analysis.th.qGapBound": "Q_gap граница",
  "analysis.th.qCorr": "Q корр",
  "analysis.th.tailB": "B хвоста",
  "analysis.th.tailS": "S хвоста",
  "analysis.th.tail": "хвост",
  "analysis.th.gaps": "пропуски, s",
  "analysis.th.usable": "годен",
  "analysis.th.flags": "флаги",

  // ---------- подгонка модели (fits.json) ----------
  "analysis.fits.title": "Подгонка экспоненциальной модели (fits.json)",
  "analysis.fits.desc":
    "i(t) = B + Σ A_m·e^(−t/τ_m); компонентный заряд A·τ не доказывает механизм ловушек (§9). Постоянный B не интегрируется до бесконечности; оставшийся хвост записан, но не прибавляется.",
  "analysis.th.model": "модель",
  "analysis.th.qAt": "заряд A·τ, C",
  "analysis.th.cond": "обусловл.",
  "analysis.th.conv": "сход.",
  "analysis.th.remTail": "ост. хвост, C",

  // ---------- строгие пары fwd/rev (forward_reverse.csv) ----------
  "analysis.pairs.title": "Строгие пары forward/reverse (forward_reverse.csv)",
  "analysis.pairs.desc":
    "Только допущенные QS-шаги одного прогона; reverse интерполируется в области перекрытия без экстраполяции",
  "analysis.pairs.empty":
    "Строгие пары пусты из-за пропусков/отсутствия reverse — это ожидаемо, не ошибка и не нулевой гистерезис.",
  "analysis.pairs.th.vMid": "V серед, V",
  "analysis.pairs.th.cFwd": "C прямой, F",
  "analysis.pairs.th.cRev": "C обратный (интерп.), F",

  // ---------- ошибки, пустое состояние, границы применения ----------
  "analysis.errors.title": "Ошибки анализа ({n})",
  "analysis.empty": "Загрузите строки и нажмите «Анализировать» — результаты появятся здесь.",
  "analysis.limits.title": "Границы применения",
  "analysis.limits.desc":
    "Офлайн-анализ, не драйвер прибора. Ни один флаг не является сертификатом метрологической аттестации. Q_obs и модельный Q_gap коррелированы; их u нельзя просто складывать квадратически.",

  // ---------- описания флагов (FLAG_DESCRIPTIONS, lib/qscv/types.ts) ----------
  "flag.PRECONDITION_NOT_CONFIRMED":
    "§7.1: начальное состояние не подтверждено отдельной подготовкой",
  "flag.TAIL_NOT_SETTLED":
    "§9: критерий хвоста |B|+k·u(B)≤I_lim или |S|+k·u(S)≤S_lim не выполнен",
  "flag.GAPS_UNACCOUNTED": "пропуски между окнами не учтены (gap-mode reject)",
  "flag.GAPS_BOUNDED_NOT_CORRECTED": "пропуски оценены границей, но не исправлены (bound)",
  "flag.MODEL_DEPENDENT_GAP_CORRECTION":
    "коррекция пропусков по экспоненциальной модели — модельно зависима",
  "flag.FIT_DIAGNOSTIC_WARNING":
    "диагностика подгонки: reduced chi² > 5 или обусловленность > 1e8",
  "flag.COMPLIANCE_EXCEEDED": "ток превысил compliance",
  "flag.RANGE_OVERLOAD": "перегрузка диапазона измерения тока",
  "flag.MISSED_START":
    "§6: начальный импульс мог пройти до первой апертуры (потеря привязки)",
  "flag.INITIAL_GAP_PRESENT": "ненулевая задержка до первой апертуры",
  "flag.FIRST_STEP_DIAGNOSTIC": "§7.1: первый шаг — только диагностический",
  "flag.RC_INITIAL_GAP_SIGNIFICANT":
    "METHOD §5: τ=R·C (20 kΩ в DC-ветви) — заметная доля заряда ступени проходит до первой апертуры",
  "flag.HF_NOT_ON_PLATEAU":
    "METHOD §9: окно HF ± граница синхронизации не лежит на плато шага",
  "flag.HF_DC_MISMATCH":
    "METHOD §9: разность DC (vdc HF против V_after QS) превышает допуск",
  "flag.RAMP_GUARD":
    "guard-шаг рампы: вне отчётного участка [V_нач, V_кон]; измеряется для полноты окна скользящего среднего",
  "flag.RAMP_GUARD_CLIPPED":
    "вынос рампы ограничен пределом системы (±200 V, METHOD §12) — окно скользящего среднего на границе усечено",
  "flag.RAMP_RATE_UNACHIEVABLE":
    "расписание шага длиннее ΔV/скорость — фактическая скорость рампы ниже заданной",
  "flag.PROTECTION_WINDOW_TRIPPED":
    "защита: окно детектора сработало (a_p > k·σ(a_p), верный знак)",
  "flag.PROTECTION_REVERSED":
    "защита: однократный разворот рампы — измерение продолжается обратной ветвью",
  "flag.PROTECTION_DUT_DAMAGED":
    "защита: производная утечки не успокаивается на обратном ходу — DUT повреждён, ускоренный возврат к V_нач",
  "flag.PROTECTION_FAST_RETURN":
    "ускоренный возврат защиты: апертуры и HF не измерялись (DUT повреждён)",
};
