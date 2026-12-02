/**
 * RU — панель «Измерение» (MeasurementPanel) и «Паспорт программы»
 * (PassportForm): сводка параметров, запуск/воспроизведение, стоп-условия,
 * редактор MeasurementConfig, модель DUT и её пресеты, пресеты конфигурации.
 * Термины прибора — англоязычные (Live, Run, Abort, Compliance, guard, PLC);
 * единицы СИ — латиницей (V, A, F, s, Hz, Ω, S), как в документации Keysight.
 */
export const measurement: Record<string, string> = {
  // ---------- MeasurementPanel: заголовок ----------
  "meas.title": "Измерение",
  "meas.subtitle":
    "Методика §7: пошаговый регламент SMU, контроль условий и стоп-условия; ВЧ опция (Е7-12) — совмещённый опыт QS+HF на этой же вкладке (METHOD.pdf)",

  // ---------- тост ----------
  "meas.toast.halved": "Шаг уменьшен вдвое, регистрация удлинена — перезапустите измерение",

  // ---------- сводка параметров программы ----------
  "meas.summary.title": "Сводка параметров программы",
  "meas.summary.protoB": "Протокол B — зарядовый: C_sec = ΔQ/ΔV_DUT (апертурная регистрация)",
  "meas.summary.protoA": "Протокол A — линейная развёртка (Кун): C = |I/(ΔV/T)|",
  "meas.summary.vrange": "Диапазон V",
  "meas.summary.vstep": "Шаг ΔV",
  "meas.summary.transitions": "Переходов за развёртку",
  "meas.summary.apertures": "Апертур на шаг",
  "meas.summary.timerInterval": "Интервал таймера",
  "meas.summary.aperture": "Апертура",
  "meas.summary.compliance": "Compliance",
  "meas.summary.dirsLine": "Направления: {dirs} · циклов: {n} · подготовка: {v} в течение {dur} (§7.1)",
  "meas.summary.dirsNone": "не выбраны",

  // ---------- запуск ----------
  "meas.run.title": "Выполнение измерения",
  "meas.run.titleHf": "Выполнение совмещённого опыта QS + HF",
  "meas.run.descHf":
    "Один опыт на одном DUT: SMU B2910BL — ступенчатое смещение и QS-ток апертурами (протокол B); Е7-12 — комплексная проводимость на 1 MHz (CG) на плато каждого шага",
  "meas.run.desc":
    "Симуляция выполняется на выбранной модели DUT (паспорт программы); воспроизведение показывает зарегистрированные апертуры по шагам",
  "meas.run.start": "Запустить измерение",
  "meas.run.startHf": "Выполнить QS + HF (совмещённый опыт)",
  "meas.run.running": "Выполняется… (см. панель прибора)",
  "meas.run.halve": "Повторить с меньшим шагом (§7.3 п.4)",
  "meas.run.runningNote": "Последовательность выполняется; «■ Abort» — на панели прибора (постоянно видна)…",
  "meas.empty": "Измерение ещё не выполнялось. Настройте паспорт программы и нажмите «Запустить измерение».",

  // ---------- воспроизведение (Live-показания шага) ----------
  "meas.play.pauseAria": "Пауза",
  "meas.play.playAria": "Воспроизвести",
  "meas.play.speedAria": "Скорость ×{n}",
  "meas.play.done": "Готово: {n} шагов",
  "meas.play.stepOf": "Шаг {cur} из {n}",
  "meas.play.positionAria": "Положение воспроизведения",
  "meas.play.stepBadge": "шаг {n}",
  "meas.play.notSettled": "подготовка не подтверждена",
  "meas.play.vBeforeAfter": "V до → после",
  "meas.play.dqStep": "ΔQ_obs шага",
  "meas.play.qSum": "Σ ΔQ по прогону",
  "meas.play.dqNote":
    "ΔQ_obs = Σ (Ī_j − L_j)(b_j − a_j) по {n} окнам; накопление по воспроизведённым шагам прогона.",
  "meas.play.apertureCurrents": "Токи апертур Ī_j текущего шага",
  "meas.play.apertureTooltip": "апертура {n}",

  // ---------- завершение и оповещения ----------
  "meas.done.verdictDamaged": "Вердикт защиты: DUT повреждён ({reason})",
  "meas.done.reversal": "Защита: разворот рампы на {v} V — измерение продолжено обратной ветвью",
  "meas.done.damagedDesc":
    "Производная утечки не успокоилась и на обратном ходу за границей области пробоя: DUT повреждён; выполнен ускоренный возврат уровнями без измерений (управляемое завершение, не блокировка)",
  "meas.done.reversalDesc":
    "Детектор подтвердил нелинейный рост утечки (производная, данные B2910BL): смещение возвращено, опыт не сорван — прямая ветвь до точки разворота + обратная от неё. Разворот однократный",
  "meas.done.stepsDone": "Шагов выполнено: {n}",
  "meas.done.stopped": "Прогон «{label}» остановлен: {reason}",
  "meas.done.code": "Код:",
  "meas.done.journalNote": "Обстоятельства остановки фиксируют в журнале (§13) до перезапуска.",
  "meas.done.normal": "Последовательность завершена штатно: прогонов {runs}, всего шагов {steps}.",
  "meas.done.noStops": "Стоп-условия не сработали.",
  "meas.done.openResults": "Открыть результаты",

  // ---------- стоп-условия и безопасность (§7) ----------
  "meas.safety.title": "Стоп-условия и завершение (§7)",
  "meas.safety.desc": "Наблюдение за последовательностью выполняется во время всего измерения",
  "meas.safety.stopAlert":
    "Остановить последовательность при пробое/росте утечки, перегрузке, недопустимом compliance, неустойчивости или потере временной привязки.",
  "meas.safety.discharge": "После опыта безопасно вернуть bias и разрядить DUT по выбранному протоколу.",
  "meas.safety.codes":
    "Коды остановки: BREAKDOWN_OR_LEAKAGE_GROWTH · OVERLOAD · COMPLIANCE · INSTABILITY · TIMING_LOSS · TAIL_NOT_SETTLED.",

  // ---------- PassportForm: заголовок ----------
  "passport.title": "Паспорт программы",
  "passport.subtitle":
    "Методика §5: все параметры измерения задаются до запуска; численные значения согласуются с триггерной моделью B2900",

  // ---------- проверка согласованности параметров ----------
  "passport.warn.title": "Проверка согласованности параметров ({n})",
  "passport.warn.vstep": "Шаг напряжения должен быть положительным числом.",
  "passport.warn.vstartend": "Начальное и конечное напряжение совпадают: развёртка не выполнится.",
  "passport.warn.apertureOver":
    "Апертура ({a}) превышает период таймера ({b}): измерения будут накладываться либо триггеры будут пропущены.",
  "passport.warn.aperture90":
    "Апертура ({a}) занимает более 90% периода таймера ({b}): вместе со служебным временем измерения возможна потеря триггеров (сверить по Programming Guide). Апертура, равная периоду (соседние окна без мёртвого времени), предупреждением не отмечается.",
  "passport.warn.tailShort":
    "Число апертур на шаг ({n}) меньше tailPoints+2 ({m}): анализ хвоста §9 невозможен.",
  "passport.warn.kuhnSingle": "Для протокола A (Кун) на ступень выполняется одиночное измерение: trigCount обычно равен 1.",
  "passport.warn.noDirections": "Не выбрано ни одного направления развёртки.",

  // ---------- тосты ----------
  "passport.toast.saved": "Конфигурация сохранена",
  "passport.toast.saveError": "Не удалось сохранить конфигурацию: {error}",

  // ---------- секция «Напряжение» ----------
  "passport.sec.voltage": "Напряжение",
  "passport.v.start": "V начальное, V",
  "passport.v.stop": "V конечное, V",
  "passport.v.step": "Шаг ΔV, V",
  "passport.v.stepHint": "положительное число; направление задаётся Vнач → Vкон",
  "passport.v.cycles": "Повторы цикла",
  "passport.v.cyclesHint": "§7.3 п.3: повтор цикла прямого/обратного хода",
  "passport.v.directions": "Направления развёртки",

  // ---------- секция «Рампа и защита Е7-12» ----------
  "passport.sec.ramp": "Рампа и защита Е7-12 (пробой DUT)",
  "passport.ramp.title": "Рампа: три числа — V начальное, V конечное, скорость",
  "passport.ramp.desc":
    "Физически исполняемая рампа шире отчётного участка [Vнач, Vкон] на защитных шагов с каждой стороны: скользящее среднее и скорость на границах полны, а не усечены. Защитные шаги исполняются и измеряются, в журнал идут с признаком isGuard, в отчёт не входят. Режим задания шага — явный выбор в конкретном измерении.",
  "passport.ramp.mode": "Режим задания рампы",
  "passport.ramp.modeRate": "скорость — вход (ΔV производный)",
  "passport.ramp.modeStep": "шаг и скорость — входы",
  "passport.ramp.modeNoteRate": "ΔV = скорость × период шага (расписание задаёт период)",
  "passport.ramp.modeNoteStep": "требуемый период = ΔV/скорость; расписание длиннее — скорость ниже заданной",
  "passport.ramp.rate": "Скорость рампы, V/s",
  "passport.ramp.rateHint": "постоянная скорость на всей рампе — условие квазистатики",
  "passport.ramp.guardSteps": "Защитные шаги рампы",
  "passport.ramp.guardHint": "вынос за [Vнач, Vкон] в шагах; 3–4 = полуширина окна скользящего среднего",
  "passport.ramp.stepOnlyHint": "вход только в режиме «шаг и скорость»",
  "passport.ramp.derived": "Производный ΔV, V (расчёт)",
  "passport.ramp.derivedNote": "= скорость × период шага {p} s",
  "passport.ramp.achieved": "Фактическая скорость",
  "passport.ramp.belowRequested": "ниже заданной!",
  "passport.ramp.reported": "Отчётный участок",
  "passport.ramp.physical": "Физическая рампа (с выносом)",
  "passport.ramp.clip": "Ограничение выноса ±200 V",
  "passport.ramp.clipLow": "снизу",
  "passport.ramp.clipHigh": "сверху",
  "passport.ramp.clipNone": "нет",
  "passport.ramp.protectionTitle": "Защита Е7-12 — разворот рампы, не блокировка",
  "passport.ramp.protectionDesc":
    "Аппаратной защиты нет (любой элемент тракта на 1 MHz искажает измерение либо сложнее самого прибора). Единственный датчик DC-утечки — B2910BL: детектор по 2-й/3-й производной I(V) с порогом значимости и подтверждением; срабатывание → однократный разворот рампы; не успокаивается на обратном ходу — вердикт «DUT повреждён».",
  "passport.ramp.protectionOn": "защита включена",
  "passport.ramp.detectorOrder": "Производная детектора",
  "passport.ramp.detectorOrderAria": "Порядок производной детектора",
  "passport.ramp.order2": "2-я (кривизна — устойчивее)",
  "passport.ramp.order3": "3-я (ранняя чувствительность)",
  "passport.ramp.orderNote": "пробой — нелинейный процесс: не 1-я производная",
  "passport.ramp.window": "Причинное окно, шагов",
  "passport.ramp.windowHint": "3–4 измерения; ≥ порядок+2 (σ требует степеней свободы)",
  "passport.ramp.k": "Порог значимости k",
  "passport.ramp.kHint": "срабатывание окна: a_p > k·σ(a_p) — самонормировка под шум",
  "passport.ramp.confirm": "Подтверждение, окон",
  "passport.ramp.confirmHint": "окон подряд — устойчивость к случайным шумам; 3–4 устойчивее",

  // ---------- секция «Ток» ----------
  "passport.sec.current": "Ток",
  "passport.i.compliance": "Compliance, A",
  "passport.i.complianceHint": "ограничение тока защиты DUT (§4), не по максимуму SMU",
  "passport.i.rangeMode": "Режим диапазона",
  "passport.i.rangeModeAria": "Режим диапазона тока",
  "passport.i.auto": "auto (автопереключение)",
  "passport.i.fixed": "fixed (фиксированный)",
  "passport.i.autorangeNote": "autorange полезен, когда ток меняется на порядки",
  "passport.i.range": "Диапазон тока",
  "passport.i.rangesNote": "измерительные диапазоны B2900B/BL",

  // ---------- секция «Интегрирование» ----------
  "passport.sec.integration": "Интегрирование (§5)",
  "passport.int.speedMode": "Режим скорости (User's Guide)",
  "passport.int.speedModeAria": "Режим скорости",
  "passport.int.apertureEntry": "Задание апертуры (MANUAL)",
  "passport.int.apertureEntryAria": "Задание апертуры",
  "passport.int.nplc": "NPLC (число периодов сети)",
  "passport.int.seconds": "секунды",
  "passport.int.nplcHint": "число периодов сети на одно измерение",
  "passport.int.aperture": "Апертура, s",
  "passport.int.apertureHint": "длительность интегрирования одного отсчёта",
  "passport.int.lineFreq": "Частота сети, Hz",
  "passport.int.lineFreqAria": "Частота сети",
  "passport.int.lineFreqNote": "фактическая частота сети на объекте",
  "passport.int.apertureLine": "Апертура: {s} ({n} PLC)",
  "passport.speed.auto": "AUTO",
  "passport.speed.short": "SHORT (0.01 PLC)",
  "passport.speed.medium": "MEDIUM (0.1 PLC)",
  "passport.speed.normal": "NORMAL (1 PLC)",
  "passport.speed.long": "LONG (10 PLC)",
  "passport.speed.manual": "MANUAL (NPLC или апертура, s)",

  // ---------- секция «Тайминг» ----------
  "passport.sec.timing": "Тайминг — триггерная модель B2900",
  "passport.timing.timerPeriod": "Период таймера, s",
  "passport.timing.timerPeriodHint": ":TRIG:TIM — интервал между точками триггера ≠ апертура",
  "passport.timing.trigCount": "Апертур на шаг",
  "passport.timing.trigCountHint": ":TRIG:COUN (протокол B)",
  "passport.timing.tranDelay": "Задержка источника, s",
  "passport.timing.tranDelayHint": ":TRIG:TRAN:DEL — задержка изменения источника",
  "passport.timing.acqDelay": "Задержка измерения, s",
  "passport.timing.acqDelayHint": ":TRIG:ACQ:DEL — задержка первой апертуры от триггера",
  "passport.timing.tranTime": "Длительность перехода, s",
  "passport.timing.tranTimeHint": "модель линейного фронта источника",
  "passport.timing.schema":
    "Схема: переход источника и первые окна апертур a_j=(j−1)·интервал+задержка, b_j=a_j+апертура. Ось — относительное время от триггера перехода.",

  // ---------- секция «Подготовка» ----------
  "passport.sec.preparation": "Подготовка (§7.1)",
  "passport.prep.bias": "Предварительный bias, V",
  "passport.prep.biasHint": "напряжение подготовки до первого шага",
  "passport.prep.duration": "Длительность подготовки, s",
  "passport.prep.dIdt": "Критерий |dI/dt|, A/s",
  "passport.prep.dIdtHint": "0 = критерий установления только по времени",
  "passport.prep.note":
    "pre_settled=true допустим только после документированной подготовки; первый шаг ветви без неё — только диагностический (§7.1).",

  // ---------- секция «Фон» ----------
  "passport.sec.background": "Фон (§5)",
  "passport.bg.method": "Способ оценки фона (утечки)",
  "passport.bg.methodAria": "Способ оценки фона",
  "passport.bg.none": "фон не вычитается",
  "passport.bg.meanTail": "постоянный фон из среднего хвоста",
  "passport.bg.linearTail": "линейный фон B+S(t−t̄) из хвоста",
  "passport.bg.blank": "фон из blank-измерения (оснастка без DUT)",
  "passport.bg.note": "Весь хвост не обязательно является утечкой; blank измеряется в согласованной конфигурации.",

  // ---------- секция «Допуск хвоста и сходимости» ----------
  "passport.sec.tail": "Допуск хвоста и сходимости (§9)",
  "passport.tail.windows": "Окон в хвосте N",
  "passport.tail.iLim": "Предел тока I_lim, A",
  "passport.tail.iLimHint": "критерий |B|+k·u(B) ≤ I_lim",
  "passport.tail.sLim": "Предел наклона S_lim, A/s",
  "passport.tail.sLimHint": "критерий |S|+k·u(S) ≤ S_lim",
  "passport.tail.k": "Коэффициент k",
  "passport.tail.kHint": "при k=1.96 нормальная интерпретация лишь приближённая",
  "passport.tail.conv": "Допуск сходимости, %",
  "passport.tail.convHint": "сходимость заряда при удлинении записи",

  // ---------- секция «Пропуски и модель» ----------
  "passport.sec.gaps": "Пропуски и модель (qscv_final)",
  "passport.gaps.mode": "Обработка пропусков",
  "passport.gaps.reject": "reject — пропуск помечается",
  "passport.gaps.bound": "bound — граница по току",
  "passport.gaps.model": "model — интегрирование модели",
  "passport.gaps.rejectNote": "пропуски помечаются GAPS_UNACCOUNTED; Q остаётся только зарегистрированным",
  "passport.gaps.boundNote": "|Qgap| ≤ Ibound·Tgap — граница, не исправление",
  "passport.gaps.modelNote": "интегрирование экспоненциальной модели по пропускам — модельно зависимо",
  "passport.gaps.iBound": "Граница тока пропуска, A",
  "passport.gaps.iBoundHint": "для bound: |Qgap| ≤ Ibound·Tgap",
  "passport.gaps.fitModel": "Модель подгонки",
  "passport.gaps.none": "none — без подгонки",
  "passport.gaps.exp1": "exp1 — одна экспонента",
  "passport.gaps.exp2": "exp2 — две экспоненты",
  "passport.gaps.fitNote": "i(t)=B+Σ A·m e^(−t/τ_m); подгонка локальная, без гарантии глобального решения",
  "passport.gaps.stopTailTitle": "Стоп при непрошедшем хвосте",
  "passport.gaps.stopTailDesc": "остановить последовательность (TAIL_NOT_SETTLED)",

  // ---------- секция «Неопределённость» ----------
  "passport.sec.uncertainty": "Неопределённость (§12)",
  "passport.u.current": "u ток общий, A",
  "passport.u.currentHint": "общий offset-член тока (не усредняется)",
  "passport.u.leak": "u фон общий, A",
  "passport.u.leakHint": "общий член неопределённости фона",
  "passport.u.clock": "u тактовая, отн.",
  "passport.u.clockHint": "относительная неопределённость длительностей окон",
  "passport.u.dv": "u(ΔV_DUT), V",
  "passport.u.dvHint": "неопределённость действительного приращения напряжения DUT",

  // ---------- секция «Служебные циклы» ----------
  "passport.sec.housekeeping": "Служебные циклы (§5)",
  "passport.hk.autozeroNote": "сверять по SCPI Command Reference",
  "passport.hk.outputFilter": "Выходной фильтр",

  // ---------- секция «Шумовая модель SMU» ----------
  "passport.sec.noise": "Шумовая модель SMU (симуляция)",
  "passport.noise.ioffset": "u смещения шума, A",
  "passport.noise.ioffsetHint": "белый шум на апертуру: u_i = uIOffset + uIGainRel·|I|",
  "passport.noise.igain": "u усиления, отн.",
  "passport.noise.sysOffset": "Систематический offset, A",
  "passport.noise.sysOffsetHint": "постоянное смещение прибора — ловится blank-измерением",

  // ---------- модель DUT ----------
  "passport.dut.title": "Модель DUT (симуляция)",
  "passport.dut.desc":
    "Пассивная линейная модель PHYSICAL_OBSERVER: C0 ∥ G ∥ (R,C)-ветви. Демонстрация, не аттестованная модель DUT.",
  "passport.dut.preset": "Пресет модели",
  "passport.dut.presetAria": "Модель DUT",
  "passport.dut.c0": "C0 (быстрая ёмкость)",
  "passport.dut.g": "G (проводимость утечки)",
  "passport.dut.vfbWidth": "V_fb / ширина перехода",
  "passport.dut.branches": "Релаксационные ветви",
  "passport.dut.branchesNone": "нет",
  "passport.dut.col.branch": "Ветвь",
  "passport.dut.col.c": "C, F",
  "passport.dut.col.tau": "τ, s",
  "passport.dut.col.r": "R = τ/C, Ω",
  "passport.dut.mosNote":
    "Нелинейная Q_fast(V) (сигмоид C(V)) — только помеченная демонстрационная модель; методика §3: C_qs = dQ_eq/dV.",
  "passport.dut.linearNote":
    "Линейная пассивная схема; истинное разложение заряда доступно в результатах (разделение §13).",

  // ---------- пресеты конфигурации ----------
  "passport.presets.title": "Пресеты конфигурации",
  "passport.presets.desc": "Быстрая загрузка типовых протоколов (текущие значения будут заменены)",
  "passport.preset.protoB": "Протокол B — демо qscv_final",
  "passport.preset.protoBToast": "Загружен пресет: протокол B — демо qscv_final",
  "passport.preset.protoA": "Протокол A — линейная развёртка (SCPI-пример)",
  "passport.preset.protoAToast": "Загружен пресет: протокол A — линейная развёртка (r = 0.1 V/s)",
  "passport.preset.mos": "MOS-демо (протокол B)",
  "passport.preset.mosToast": "Загружен пресет: MOS-демо (протокол B)",

  // ---------- сохранение ----------
  "passport.save.summary": "Протокол: {proto} · апертура {ap} · интервал {int} · compliance {comp}",
  "passport.save.button": "Сохранить конфигурацию",

  // ---------- подписи пресетов модели DUT (DUT_PRESETS, types.ts) ----------
  "dut.demo_qscv.label": "Демо qscv_final: 1 nF (τ=3 ms) + 0.2 nF (τ=20 ms) + утечка",
  "dut.observer_demo.label": "Демо physical_observer: C0=1 nF, G=0.1 nS, C1=0.3 nF, τ=12 ms",
  "dut.mos_demo.label": "MOS-демо (нелинейная Q_fast + ловушки + утечка) — демонстрационная модель",
  "dut.breakdown_demo.label": "Демо пробоя (защита Е7-12): 0.5 nF + утечка 10 pS + мягкий пробой от 5 V",
  "dut.ref_c.label": "Эталонный конденсатор 1 nF (проверка §6)",
  "dut.ref_rc.label": "Эталон RC: 1 nF, τ=1 ms (R=1 MΩ) — проверка §6",
}
