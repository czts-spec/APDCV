/**
 * RU — панели «Оборудование» (EquipmentPanel, методика §4), «Верификация»
 * (VerificationPanel, §6) и «Журнал» (JournalPanel, §13).
 * Приборные термины — латиницей инлайн (self-cal, Force/Sense, DUT, guard,
 * SCPI, VISA, PLC); «апертура», «развёртка», «верификация» — по-русски.
 * Единицы СИ — латиницей (V, A, F, s, Ω, Hz) в обеих локалях.
 */
export const equipment: Record<string, string> = {
  // ---------- EquipmentPanel (методика §4) ----------
  "equip.title": "Оборудование",
  "equip.subtitle":
    "Методика §4: паспорт прибора, подключение, прогрев, self-calibration и проверки перед измерением",
  "equip.safety.title": "Предельное напряжение и ток (§4)",
  "equip.safety.body":
    "Предельное напряжение B2910BL не является разрешённым напряжением тонкого оксида. Ток compliance выбирают по DUT, а не по максимальной возможности SMU.",

  "equip.passport.title": "Паспорт прибора",
  "equip.passport.desc":
    "Данные экземпляра SMU и условия измерения; сохраняются в базе и попадают в метаданные журнала (§13)",
  "equip.passport.model": "Модель",
  "equip.passport.serial": "Серийный номер",
  "equip.passport.firmware": "Прошивка",
  "equip.passport.fwPlaceholder": "например, 1.8.0",
  "equip.passport.calDate": "Дата калибровки",
  "equip.passport.temperature": "Температура, °C",
  "equip.passport.warmup": "Прогрев до self-cal, мин",
  "equip.passport.warmupHint": "User's Guide: 60 минут прогрева перед *CAL?",

  "equip.selftest.title": "Self-test (*TST?)",
  "equip.selftest.subtitle": "выполнен и пройден",
  "equip.selftest.aria": "Self-test выполнен",
  "equip.selfcal.title": "Self-calibration (*CAL?)",
  "equip.selfcal.subtitle": "после 60 мин прогрева",
  "equip.selfcal.aria": "Self-calibration выполнена",

  "equip.wiring.label": "Схема подключения",
  "equip.wiring.4w": "4-проводная (Force/Sense HI и LO, :SENS:REM ON)",
  "equip.wiring.2w": "2-проводная",

  "equip.notes.label": "Примечания: кабели, экранирование, guard, оснастка",
  "equip.notes.placeholder": "Триаксиальный кабель, длина …, экран …, fixture …, воспроизводимое положение образца",

  "equip.save": "Сохранить паспорт",
  "equip.saved": "Паспорт прибора сохранён",
  "equip.saveError": "Не удалось сохранить паспорт: {error}",
  "equip.selfcalNote":
    "Self-calibration не заменяет сервисную калибровку или характеристику внешней оснастки.",

  "equip.wiringCard.title": "Подключение B2910BL к DUT (MOS-структура)",
  "equip.wiringCard.desc":
    "Четырёхпроводная схема устраняет падение напряжения на токовых кабелях; guard снижает паразитные токи утечки",
  "equip.wiring.gate": "Затвор",
  "equip.wiring.gate4w": "Затвор (при 4-проводной схеме)",
  "equip.wiring.substrate": "Подложка / общий контакт",
  "equip.wiring.substrate4w": "Подложка (при 4-проводной схеме)",
  "equip.wiring.guard": "Экран кабеля; НЕ соединять с Force/Sense LO",
  "equip.wiring.guardBadge": "не соединять с LO",

  "equip.checklist.title": "Чек-лист перед измерением (§4)",
  "equip.checklist.desc": "Отметьте выполненные пункты: {done} из {total}",
  "equip.checklist.passport": "Записать модель, серийный номер, прошивку, дату калибровки и температуру",
  "equip.checklist.warmup": "Прогрев 60 минут и self-calibration (*CAL?)",
  "equip.checklist.cables": "Чистые контакты, короткие неподвижные кабели, экранирование, воспроизводимое положение образца",
  "equip.checklist.dut": "Задать температуру, освещение, площадь и структуру DUT",
  "equip.checklist.fourWire": "Четырёхпроводная схема (Force/Sense HI и LO подключены к DUT)",
  "equip.checklist.discharge": "При выключенном выходе — проверить отсутствие внешнего заряда и безопасный разряд",

  "equip.commands.title": "Команды проверки",
  "equip.commands.desc":
    "Копирование в буфер обмена для отправки прибору через VISA/SCPI-терминал. Источник: B2900B/BL Programming Guide / User's Guide",
  "equip.commands.copy": "Копировать",
  "equip.commands.copied": "Скопировано: {cmd}",
  "equip.commands.copyError": "Не удалось скопировать в буфер обмена",
  "equip.commands.idn": "идентификация: производитель, модель, серийный номер, версия прошивки",
  "equip.commands.tst": "self-test прибора",
  "equip.commands.cal": "self-calibration — после 60 минут прогрева",
  "equip.commands.rem": "четырёхпроводная схема (remote sense)",
  "equip.commands.alert":
    "Точные параметры, диапазоны и поведение команд сверять с B2900B/BL Programming Guide и SCPI Command Reference для установленной версии прошивки.",
  "equip.selfcalDone.ok": "Self-calibration отмечена выполненной (прогрев ≥ 60 мин)",
  "equip.selfcalDone.short": "Self-calibration отмечена выполненной (прогрев менее 60 мин — проверьте §4)",

  // ---------- VerificationPanel (методика §6) ----------
  "verify.title": "Верификация",
  "verify.subtitle":
    "Методика §6: проверка временно́го режима на эталонном C или RC до измерения DUT — восстановление заряда C·ΔV",
  "verify.params.title": "Эталон и параметры проверки",
  "verify.params.desc": "Эталон подключается вместо DUT; шаг ΔV и тайминг должны совпадать с рабочими настройками измерения",
  "verify.refType.label": "Тип эталона",
  "verify.refType.c": "C (конденсатор)",
  "verify.ref.c": "C эталона, F",
  "verify.ref.r": "R эталона, Ω",
  "verify.dv": "Шаг ΔV, V",
  "verify.timing.interval": "Интервал, s",
  "verify.timing.aperture": "Апертура, s",
  "verify.timing.tranDelay": "Задержка источника, s",
  "verify.timing.acqDelay": "Задержка измерения, s",
  "verify.timing.tranTime": "Длительность перехода, s",
  "verify.timing.count": "Число апертур",
  "verify.tolerance": "Допуск восстановления, %",
  "verify.noise": "Шум тока, A",
  "verify.noise.hint": "модель шума прибора при проверке",
  "verify.run": "Выполнить проверку",
  "verify.demoMissedStart": "Начало пропущено (демо)",
  "verify.demoToast": "Установлена задержка измерения {delay} — демонстрация потери начала импульса (§6)",
  "verify.passToast": "Проверка пройдена: заряд восстановлен в допуске",
  "verify.failToast": "Проверка НЕ пройдена: заряд вне допуска",
  "verify.errorToast": "Ошибка проверки: {error}",

  "verify.result.title": "Результат проверки",
  "verify.result.desc.pass": "Эталон: заряд восстановлен на известной цепи",
  "verify.result.desc.fail": "Эталон: заряд НЕ восстановлен на известной цепи",
  "verify.result.passBadge": "Заряд восстановлен в допуске ±{pct}%",
  "verify.result.failBadge": "ВНЕ ДОПУСКА (±{pct}%)",
  "verify.result.qExpected": "Q ожидаемый = C·ΔV",
  "verify.result.qRecovered": "Q восстановленный = ΔQ_obs",
  "verify.result.error": "Ошибка, %",
  "verify.result.trueWindows": "Истина (модель) в окнах",
  "verify.result.trueGaps": "Истина (модель) в пропусках",
  "verify.result.firstAperture": "Первая апертура: [{a}, {b}]",
  "verify.result.deadTime": "мёртвое время: {v}",
  "verify.result.initialGap": "задержка до первой апертуры: {v}",

  "verify.apertures.title": "Апертурные записи ({n})",
  "verify.apertures.col.j": "j",
  "verify.apertures.col.a": "a, s",
  "verify.apertures.col.b": "b, s",
  "verify.apertures.col.duration": "длительность",
  "verify.apertures.col.iavg": "Ī, A",
  "verify.apertures.col.ui": "u_i, A",
  "verify.apertures.col.status": "статус",

  "verify.checks.title": "Контрольные проверки",
  "verify.checks.info": "инфо",

  "verify.quote.title": "Методика §6",
  "verify.quote.body":
    "Период таймера не равен апертуре. Частота выдачи отсчётов не характеризует полностью полосу и способность измерить короткий пик. Если начало импульса пропущено, поздний нулевой ток не доказывает правильность заряда.",
  "verify.empty": "Задайте параметры эталона и выполните проверку — результат появится здесь.",
  "verify.visaAlert":
    "Python/VISA-цикл не обеспечивает микросекундной синхронизации; фактические задержки задаёт триггерная модель прибора. Проверка выполняется на известном C и RC до подключения DUT.",
  "verify.rcLine": "Параметры текущей формы: C = {c}, R = {r}, τ = {tau} — сверьте с фактическим эталоном.",

  // ---------- JournalPanel (методика §13) ----------
  "journal.title": "Журнал",
  "journal.subtitle": "Методика §13: строка на каждую апертуру; экспорт CSV и метаданных, импорт для офлайн-анализа",

  "journal.source.title": "Прогон для экспорта",
  "journal.source.desc": "Текущие прогоны сессии или сохранённые в базе данных",
  "journal.source.empty": "Нет прогонов: выполните измерение или дождитесь сохранённых прогонов в базе.",
  "journal.source.selectAria": "Прогон",
  "journal.source.placeholder": "Выберите прогон",
  "journal.source.current": "Текущий: {label}",
  "journal.source.saved": "Сохранённый: {label}",
  "journal.source.load": "Загрузить",
  "journal.source.noRun": "Прогон не выбран",
  "journal.source.selectFirst": "Выберите прогон",
  "journal.run.steps": "{n} шагов",
  "journal.run.apertures": "{n} апертур",
  "journal.run.stopped": "остановлен ({reason})",
  "journal.run.completed": "завершён штатно",
  "journal.run.loadedCurrent": "Выбран текущий прогон: {label}",
  "journal.run.loaded": "Прогон загружен: {label}",
  "journal.run.loadError": "Не удалось загрузить прогон: {error}",

  "journal.format.label": "Формат журнала",
  "journal.format.methodology": "methodology (§13: статус и фон по апертурам)",
  "journal.format.qscvFinal": "qscv_final (acquisition.csv)",
  "journal.format.qscvFinalHf": "qscv_final_hf (acquisition.csv + derive-voltage, METHOD §11)",

  "journal.preview": "Предпросмотр",
  "journal.downloadCsv": "Скачать CSV",
  "journal.downloadJson": "Скачать метаданные (JSON)",
  "journal.metaNote":
    "Метаданные: отдельно сохранить настройки диапазонов, NPLC/aperture, таймеров, autozero/фильтров, калибровки, температуры, оснастки и подготовки (§13).",
  "journal.preview.title": "Предпросмотр: {n} строк данных",
  "journal.preview.done": "Предпросмотр журнала готов",
  "journal.export.error": "Ошибка экспорта журнала: {error}",
  "journal.csv.saved": "CSV сохранён (UTF-8 с BOM для Excel)",
  "journal.csv.error": "Ошибка скачивания: {error}",
  "journal.json.saved": "Метаданные сохранены",

  "journal.import.title": "Импорт CSV",
  "journal.import.desc": "Строки попадают в «Анализ данных»; заголовок — как в формате qscv_final",
  "journal.import.placeholder": "Вставьте CSV с заголовком:\n{header}",
  "journal.import.button": "Импортировать текст",
  "journal.import.fileAria": "Файл CSV для импорта",
  "journal.import.empty": "Пустой CSV — вставьте текст или выберите файл",
  "journal.import.done": "Импортировано строк: {n}. Далее — вкладка «Анализ данных»",
  "journal.import.error": "Ошибка импорта: {error}",

  "journal.alert.title": "Журнал — первичные данные (§13)",
  "journal.alert.body":
    "Строка на каждую апертуру с фактическими границами [a_s, b_s]: это первичная запись, из которой любая обработка (C–V, фиты, пары) воспроизводима офлайн. Импортированные строки передаются на вкладку «Анализ данных» без повторного запроса к прибору.",
};
