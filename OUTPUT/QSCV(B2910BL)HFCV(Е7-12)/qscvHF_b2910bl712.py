#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QSCV(B2910BL)HFCV(Е7-12) — квазистатическая C-V + ВЧ C-V (Е7-12, 1 МГц).

Автономный однофайловый скрипт qscvHF_b2910bl712.py (только стандартная
библиотека Python; pyvisa — опционально, только для реального прибора).

Порт веб-приложения QSCV(B2910BL)HFCV(Е7-12) (Next.js) с расширением
диапазона ёмкостей до фемтофарад. Текущая версия — APP_VERSION (ниже), она же
в pyproject.toml; история версий — CHANGELOG.md (метки (vX.Y.Z) в комментариях
кода — версия ПОЯВЛЕНИЯ возможности, не текущая версия). Основания — документы docs/foundation/:
  * quasi_static_cv_B2910BL.md — методика и SCPI-последовательность;
  * QSCV_E7_12_B2910BL_FINAL.md — методика измерений (§ указаны в коде);
  * physical_observer.py / PHYSICAL_OBSERVER.md — пассивная модель
    DUT: C0 || G || Σ (R_m последовательно с C_m), точное аналитическое
    распространение по линейным сегментам;
  * qscv_final.py — офлайн-анализатор (экспоненциальная подгонка,
    пропуски, хвост, пары прямой/обратный ход);
  * B2900B-BL Series User's Guide, Edition 1 — диапазоны и параметры:
      таблица 2-1:  B2910BL: set 0.1 пА / 1 мкВ, measure 0.01 пА (10 фА) / 0.1 мкВ, ±210 В;
      таблица 2-7:  диапазоны измерения тока: 10 нА (разрешение 10 фА), 100 нА (100 фА),
                    1 мкА (1 пА), 10 мкА, 100 мкА, 1 мА, 10 мА, 100 мА;
      «Performing Low Current Measurements»: по умолчанию диапазоны 10 нА и 100 нА
                    НЕ используются — для малых токов задавать FIXED 10 нА/100 нА;
      Measurement Time = Aperture time + Overhead time; MANUAL speed — апертура
                    в секундах или NPLC.
  * METHOD.pdf — одновременные QS C-V и HF C-V на MOS/MIS-структуре:
    B2910BL задаёт смещение (через штатный вход Е7-12, 20 кОм в DC-ветви) и
    измерает QS-ток; Е7-12 измерает комплексную проводимость на 1 МГц;
    СМЕЩЕНИЕ ОТ Е7-12 НИКОГДА НЕ ИСПОЛЬЗУЕТСЯ (байты 0x48/0x40/0x5x/0x6x/0x7x
    табл. 5 запрещены на уровне драйвера); коррекция электрической длины
    фикстуры — штатная в Е7-12 (повторно не вычитается, §10);
  * E712_GUI_v1_5_0.py — протокол Е7-12 (табл. 5/6 ТО 2.724.011): взяты
    ТОЛЬКО адресация прибора (UsbGpib V2, !addr, !autoid off, GET/DCL) и
    команды режима CG; логика и GUI того скрипта не используются.
    Е7-12 — САМОСТОЯТЕЛЬНЫЙ АВТОНОМНЫЙ ПРИБОР с цифровым портом управления
    КОП (не карта и не модуль): у него СОБСТВЕННЫЙ VISA-ресурс — отдельный
    USB-КОП адаптер UsbGpib V2 (VID 0x03EB, PID 0x2065), НЕ ресурс SMU
    B2910BL: два прибора = две независимые VISA-сессии (КОП-адрес задаётся
    адаптеру командой !addr);
  * B2900B-BL Series Programming Guide, Edition 1 — триггерная модель
    (:TRIG:SOUR TIM / :TRIG:TIM / :TRIG:COUN / :TRIG:TRAN:DEL / :TRIG:ACQ:DEL,
    :SOUR:VOLT:TRIG, :FETC:ARR:CURR?, *WAI и др.).

Режимы:
  python qscvHF_b2910bl712.py              GUI (tkinter), по умолчанию офлайн-режим;
  python qscvHF_b2910bl712.py --demo DIR   офлайн-прогон: журналы CSV, метаданные, SCPI;
  python qscvHF_b2910bl712.py --demo DIR --mtype qs_hf   ... + квазистатическая с ВЧ
                                         (Е7-12, CG, 1 МГц): hf.csv (§11), acquisition
                                         с --derive-voltage, КОП-журнал Е7-12;
                                         --mtype: qs | qs_hf | hf_zero | hf_bias —
                                         4 разновидности на двух приборах (таблица
                                         типов; --hf — сокращение --mtype qs_hf);
  python qscvHF_b2910bl712.py --self-check  самопроверка таблиц: валидация, план
                                         ветвей, типы измерения, безопасные
                                         операции — таблицы ищут ошибки в себе
                                         и в программе;
  python qscvHF_b2910bl712.py --help       справка.

  ИНТЕРФЕЙС — ПАНЕЛЬ ПРИБОРА + РАБОЧЕЕ МЕСТО (v2.0.0, порт рабочей
  области веб-приложения; предшественник — единый документ опыта
  v1.4.0): как Keysight EasyEXPERT, Quick I/V для B2900, Keithley
  KickStart, LabVIEW-панели. Run/«■ Стоп» и индикаторы состояния
  (СИМ|ПРИБОР, ВЫП, ВЧ Е7-12, ЗАЩИТА) — постоянно видимая панель
  сверху; график — ВЫШЕ настроек (вертикальный сплит PanedWindow:
  Live-секущая C–V видна при изменении параметров); оглавление
  слева переключает секции рабочего места (порядок опыта:
  оборудование → паспорт → фемтофарады → верификация → измерение
  (SMU + ВЧ на одном листе) → результаты → анализ → журнал → SCPI →
  справка); 3D C_p(V,f) — модельная поверхность послойного APD
  (reach-through) с красным срезом 1 МГц (viridis, вращение
  перетаскиванием, зум колесом). Приборы и тип измерения — панель
  в секции «Измерение (§7)»: конфигурации VISA B2910BL и Е7-12
  РЯДОМ (у каждого — своя кнопка «Подключить»; у Е7-12 — собственный
  ресурс UsbGpib V2 + КОП-адрес + тест ЗАП), тип измерения задаётся
  там же (4 разновидности, таблица типов). Графики интерактивные:
  перекрестие-отсчёт, зум колесом с привязкой к курсору, панорама,
  сброс двойным щелчком, лин/лог оси (порт InteractiveChart.tsx).

  ПАНЕЛЬ ПРИБОРА + РАБОЧЕЕ МЕСТО (v2.0.0):
  * панель прибора сверху (sticky): «▶ Выполнить»/«■ Стоп», индикаторы
    СИМ|ПРИБОР · ВЫП · ВЧ Е7-12 · ЗАЩИТА, прогресс и Live-показания
    (DUT, рампа, I_comp, протокол) — видны ВСЕГДА, любой секцией;
  * рабочее место: верхняя зона — график (Live-секущая C–V по текущим
    прогонам либо 3D C_p(V,f)), нижняя зона — настройки активной
    секции; секции переключает оглавление слева (та же навигация,
    что раньше вела прокрутку документа);
  * 3D C_p(V,f): послойная модель APD (inbox/APD_LAYER/
    apd_layer_model.py, репозиторий czts-spec/APDCV), перенесённая
    на чистую стандартную библиотеку; параметры УСЛОВНЫЕ
    (иллюстративный reach-through Si APD), поверхность C_p(V,f)
    в палитре viridis, красная линия — срез 1 МГц, таблица пригодности
    1 МГц по смещению (δ = 1 − C_p/C_dep).

  РАМПА С ВЫНОСОМ (v1.4.0, защита E7-12): физически исполняемая рампа шире
  отчётного участка [V_нач, V_кон] на guardSteps шагов с каждой стороны:
  скользящее среднее и оценка скорости на границах полны, а не усечены.
  Защитные шаги измеряются, в журнал идут с признаком isGuard, в отчёт не
  входят. Режим задания шага — явный: «скорость — вход» (ΔV = скорость ×
  период шага, производная) или «шаг и скорость — входы» (проверка
  достижимости скорости). Вынос упирается в предел системы ±200 В
  (METHOD §12) — ограничивается (RAMP_GUARD_CLIPPED).

  ДЕКЛАРАТИВНЫЕ ТАБЛИЦЫ И ПЛАН ВЕТВЕЙ С ЗАЩИТОЙ (v1.5.0, методика
  phicore/ФIOS адаптирована: czts-spec/THz ENV/Qwen/lib/phicore — ФIOS,
  Гольджи; простое копирование выгоды не даёт — другая задача):
  * лестница if в валидации паспорта ЗАМЕНЕНА ТАБЛИЦЕЙ ValRow (область,
    поле, операция, сообщение, условие): валидация — ПРОГОН ПО ТАБЛИЦЕ,
    таблица самопроверяется (схема, дубли, покрытие полей dataclass,
    контрольные точки операций) — таблица находит ошибки и в себе, и в
    программе под её управлением (--self-check);
  * ЦИКЛ НАПРАВЛЕНИЙ ЗАМЕНЁН ПЛАНОМ ВЕТВЕЙ С ЗАЩИТОЙ: семантика ветвей
    (метки, точки входа/выхода, противоположность, цвета) — ДАННЫЕ
    DIRECTION_TABLE, план — типизированные записи Branch с защитой
    (границы рампы, вынос, предел системы); разворот рампы защитой —
    ПОПРАВКА ПЛАНА amend_reversal по правилу таблицы, не inline-условия;
    непрерывность и полнота плана проверяются самопроверкой;
  * БЕЗОПАСНЫЕ ОПЕРАЦИИ (sdiv/smean): проверки деления на ноль и выхода
    за шкалу — САМИ БЕЗОПАСНЫЕ ДЕЙСТВИЯ, не проверки перед действием;
    0 и inf — математические абстракции: SMU и Е7-12 — физические
    приборы, «ноль» — область меньше МЗР (замещение: число чуть меньше
    МЗР и значительно больше 0, знак сохраняется), «inf» — ограничение
    максимумом шкалы, nan — отказ по имени Refusal, не подстановка.

  ПРИБОРЫ И ТИП ИЗМЕРЕНИЯ (v1.6.0): конфигурации VISA ОБОИХ приборов
  находятся РЯДОМ — панель «Приборы и тип измерения» в секции «Измерение
  (§7)»: слева B2910BL (SMU, режим офлайн/прибор), справа Е7-12 — автономный
  RLC-метр с портом КОП (СОБСТВЕННЫЙ VISA-ресурс UsbGpib V2 + КОП-адрес +
  «Подключить»/«Отключить» + тест ЗАП). ТИП ИЗМЕРЕНИЯ ЗАДАЁТСЯ ТАМ ЖЕ —
  4 разновидности на двух приборах, все данные в ТАБЛИЦЕ
  MEASUREMENT_TYPE_TABLE (v1.6.0):
  1) квазистатическая (только B2910BL; Е7-12 ОБЕСТОЧЕН вручную);
  2) квазистатическая с ВЧ — нойзшейпинг 1 МГц квазистатической методики
     (оба прибора, совмещённый опыт QS+HF, METHOD.pdf);
  3) ВЧ без смещения (только Е7-12, DUT при 0 В);
  4) ВЧ со смещением (B2910BL ведёт рампу смещения, Е7-12 измеряет Cp‖Gp
     на каждом плато; QS-ток не измеряется).
  1 МГц — НЕОТКЛЮЧАЕМЫЙ АППАРАТНЫЙ ГЕНЕРАТОР Е7-12: программного выключения
  нет и быть не может; «отключить 1 МГц» = СНЯТЬ ПИТАНИЕ Е7-12 (сетевым
  выключателем, руками). Поэтому тип без Е7-12 — это тип, где Е7-12
  обесточен вручную; типы «ВЧ …» — Е7-12 под питанием, несущая есть всегда.

  ТЕРМИНОЛОГИЯ ПЕРВОИСТОЧНИКОВ И ПЕРЕНОС ТЕКСТА (v1.7.0):
  * режим без прибора — ОФЛАЙН (offline), по первоисточникам
    docs/foundation/ (qscv_final.py — «офлайн-анализатор»,
    PHYSICAL_OBSERVER.md — «офлайн-наблюдатель-модель»): слово «симуляция»
    убрано из интерфейса и текстов;
  * Е7-12 — самостоятельный автономный прибор с цифровым портом управления
    КОП (не карта, не модуль, не опция SMU) — во всех текстах;
  * «правдоподобное число», «не выдумано», «истина» — заменены терминами
    первоисточников: фиктивное значение (отказ), истинное значение
    (метрология, Кун/Берглунд);
  * перенос текста в интерфейсе — ПО СЛОВАМ по фактической ширине панели
    (wrap_label): текст не обрезается, высота — по заполнению.

  ВОСПРОИЗВОДИМОСТЬ И КОДЫ ВОЗВРАТА (v1.8.0):
  * --self-check сверяет таблицы И ДВИЖОК с эталонными контрольными числами
    (GOLDEN_DEMO_TABLE: канонические прогоны, seed 31); байт-уровень —
    золотые файлы golden/ в репозитории;
  * гейт §6 в --demo: FAIL верификации останавливает измерение
    (самодокументирующийся отказ), код возврата EXIT_VERIFY (3);
    коды: 0 — OK, 1 — конфигурация/находки таблиц, 3 — гейт §6;
  * дефолтный паспорт — СОСЕДНИЕ окна (апертура == интервалу): эталонный
    случай точного интегрирования §8, пары fwd/rev строятся; фФ-пресеты
    держат ~10 % мёртвого времени (запас на overhead реального прибора) —
    пары не строятся (задокументировано), флаг
    --verify-deadtime демонстрирует чувствительность гейта §6;
  * шаговые движки вынесены из execute_measurement/HardwareRunner.run в
    модульные функции (_run_qs_step, _run_hf_bias_step, _attach_hf_plateau,
    _protection_after_step, _loop_areas): монолиты CC 104/84 → 60/43,
    поведение подтверждено эталонными прогонами до/после (байт-в-байт).

  ЗАЩИТА Е7-12 (ПРОБОЙ DUT) — ПРОГРАММНАЯ, ТОЛЬКО ПО ДАННЫМ SMU (v1.4.0):
  единственный датчик DC-утечки — B2910BL (Е7-12 утечку не видит в
  принципе; аппаратная защита в ВЧ-тракте искажает измерение). Детектор
  НЕлинейности: 2-я/3-я производная I(V) (кривизна), причинное окно 3–4
  шагов, МНК-полином; срабатывание a_p > k·σ(a_p), σ = остатки МНК +
  аналитический этаж от u(L_k) (без этажа при малом dof шум даёт ложные
  срабатывания); подтверждение confirmWindows окнами подряд. Срабатывание
  → ОДНОКРАТНЫЙ РАЗВОРОТ РАМПЫ, не блокировка (блокировка либо сорвёт опыт,
  либо оставит DUT под смещением — SMU держит последнюю точку). Вердикт
  «DUT повреждён» — когда окно ушло ЗА область пробоя (windowPastOnset),
  а производная не успокаивается: ускоренный возврат уровнями без
  измерений.

Что скрипт НЕ делает (границы области применения):
  * не содержит неподтверждённых SCPI-команд — только сверенные с
    Programming Guide / quasi_static_cv_B2910BL.md; autozero и измерительные
    фильтры задаются по SCPI Command Reference пользователем отдельно;
  * не гарантирует микросекундную синхронизацию Python/VISA-цикла — тайминг
    обеспечивается триггерной моделью прибора (методика §6);
  * параметры шумовой модели (u_i, offset) — ВХОДНЫЕ ДАННЫЕ ОФЛАЙН-РЕЖИМА,
    а не паспортные значения; для реальных измерений их задают из
    свидетельства о калибровке/фактического шума (§12).

  * не приравнивает Cp_HF и C_sec и не объявляет их разность зарядом ловушек
    (METHOD §9): совместное использование требует физической модели;
  * QS-часть совмещённого опыта в офлайн-режиме — идеальное 4-проводное
    измерение на зажимах DUT; влияние 20 кОм — в реконструкции концов шага
    (V_DUT = V_S − R·I_bias, §11) и диагностике τ=R·C (§5).

Все величины СИ: В, А, Кл (C), Ф, с, Ом, См, Дж.
"""

from __future__ import annotations

import argparse
import json
import math
import queue
import sys
import threading
import time
import uuid as _uuid
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Dict, List, Optional, Sequence, Tuple

APP_VERSION = "2.2.0"
APP_TITLE = ("QSCV(B2910BL)HFCV(Е7-12) — квазистатическая C-V (фемтофарады) "
             "+ ВЧ C-V (Е7-12) · панель прибора + рабочее место")

# Коды возврата CLI (--demo/--self-check; пакетная обработка, см. README):
EXIT_OK = 0       # прогон завершён, файлы записаны / таблицы согласованы
EXIT_CONFIG = 1   # ошибка конфигурации (паспорт не согласован / находки таблиц)
EXIT_VERIFY = 3   # гейт верификации §6: FAIL — измерение НЕ запущено

# Аннотации GUI-типов без исполнения tkinter при импорте (CLI без GUI)
if TYPE_CHECKING:  # pragma: no cover — только для проверки типов
    import tkinter.ttk as ttk

# ============================== PRNG (порт smu.ts) ==============================

def mulberry32(seed: int) -> Callable[[], float]:
    """Детерминированный PRNG mulberry32 — тот же seed, та же последовательность,
    что и в веб-приложении (JS Math.imul семантика, 32-битные операции)."""
    state = seed & 0xFFFFFFFF

    def imul(a: int, b: int) -> int:
        # JS Math.imul: 32-битное знаковое умножение
        p = (a * b) & 0xFFFFFFFF
        return p - 0x100000000 if p & 0x80000000 else p

    def rnd() -> float:
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = state
        t = imul(t ^ (t >> 15), 1 | t) & 0xFFFFFFFF
        t = (t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF
        t = t ^ (t >> 14)
        return (t & 0xFFFFFFFF) / 4294967296.0

    return rnd


def gauss(rng: Callable[[], float]) -> float:
    """Нормальное распределение N(0,1), метод Бокса–Мюллера (порт smu.ts)."""
    u = 0.0
    v = 0.0
    while u == 0:
        u = rng()
    while v == 0:
        v = rng()
    return math.sqrt(-2.0 * math.log(u)) * math.cos(2.0 * math.pi * v)


# ============================== Форматирование (порт format.ts) ==============================

PREFIXES: List[Tuple[float, str]] = [
    (1e12, "Т"), (1e9, "Г"), (1e6, "М"), (1e3, "к"), (1.0, ""),
    (1e-3, "м"), (1e-6, "мк"), (1e-9, "н"), (1e-12, "п"), (1e-15, "ф"),
]


def format_eng(value: float, unit: str, digits: int = 3) -> str:
    """Инженерная нотация: 10 пКл, 1.000 нФ, 20.0 мс (порт format.ts)."""
    if value is None or not math.isfinite(value):
        return "—"
    if value == 0:
        return f"0 {unit}"
    a = abs(value)
    for factor, prefix in PREFIXES:
        if a >= factor:
            scaled = value / factor
            mag = math.floor(math.log10(abs(scaled)))
            decimals = max(0, digits - 1 - mag)
            return f"{scaled:.{decimals}f} {prefix}{unit}"
    return f"{value:.2e} {unit}"


def format_seconds(s: float, digits: int = 3) -> str:
    return format_eng(s, "с", digits)


def format_amps(a: float, digits: int = 3) -> str:
    return format_eng(a, "А", digits)


def format_farads(f: float, digits: int = 3) -> str:
    return format_eng(f, "Ф", digits)


def format_coulombs(q: float, digits: int = 3) -> str:
    return format_eng(q, "Кл", digits)


def format_joules(j: float, digits: int = 3) -> str:
    return format_eng(j, "Дж", digits)


def format_volts(v: float, digits: int = 3) -> str:
    return format_eng(v, "В", digits)


def format_ohms(r: float, digits: int = 3) -> str:
    return format_eng(r, "Ом", digits)


def format_sci(value: float, digits: int = 3) -> str:
    """Компактная научная запись для таблиц: 1.23e-9."""
    if value is None or not math.isfinite(value):
        return "—"
    return f"{value:.{digits - 1}e}"


def fmt_scpi(x: float) -> str:
    """Компактная научная запись для SCPI: 0.05, 2E-3, 1E-6 (порт scpi.ts fmt)."""
    if not math.isfinite(x):
        return "NaN"
    s = f"{x:.9g}"
    n = float(s)
    if n.is_integer() and abs(n) < 1e15:
        return str(int(n))
    return s.replace("e", "E")


# ============================== Безопасные операции ==============================
# ============================== Физический ноль и отказ по имени ====================
# (адаптация методики phicore/ФIOS: czts-spec/THz ENV/Qwen/lib/phicore)
#
# 0 и inf — МАТЕМАТИЧЕСКИЕ абстракции. SMU B2910BL и измеритель Е7-12 —
# ФИЗИЧЕСКИЕ приборы: у каждого есть МЗР (младший значащий разряд шкалы) и
# максимум шкалы. Потому для прибора:
#   «ноль»    — ОБЛАСТЬ меньше МЗР: любое |x| < МЗР неотличимо от нуля;
#               замена — число чуть меньше МЗР и значительно больше 0;
#   «inf»     — оверрейндж: величина за максимумом шкалы заменяется
#               максимумом с меткой провенанса (физическая «бесконечность»
#               конечна);
#   nan       — из этого вытекает: nan у прибора БЫТЬ НЕ МОЖЕТ (не из чего
#               возникнуть: деления на точный ноль и inf-inf здесь нет);
#               появление nan — отказ с именем операции, а не подстановка
#               фиктивного значения.
#
# Отказ — ответ, а не сбой (первый принцип ФIOS): несведённое действие
# получает ОТКАЗ `Refusal`, называющий операнды и причину; ноль — состояние
# С ПРОВЕНАНСОМ: знак знаменателя не теряется (copysign), метка пишется в
# flags шага. Методика адаптирована, не скопирована: там таблицы сводят
# классы Ф-чисел, здесь — физика приборов и вычисление C = Q/ΔV.
#
# ДЕКЛАРАТИВНАЯ ТАБЛИЦА ШКАЛ: величина → (МЗР, максимум). Ниже — физические
# шкалы опыта (B2910BL: ±200 В / разрешение 1 мкВ, диапазоны тока 10 нА…100 мА
# с разрешением до 10 фА; Е7-12: 5 значащих разрядов). Встречная сверка таблицы
# с константами приборов — в self_check_safeops.


class Refusal(Exception):
    """Отказ безопасной операции — ответ, а не сбой (адаптация Unresolved).

    Несёт имя действия и явные записи операндов: отказ обязан называть,
    ЧТО не сведено. Никогда не подменяется фиктивным значением."""

    def __init__(self, op: str, left: str, right: str = "", hint: str = ""):
        self.op, self.left, self.right, self.hint = op, left, right, hint
        msg = f"не сведено: {left} {op} {right}".rstrip()
        if hint:
            msg += f"; {hint}"
        super().__init__(msg)


@dataclass(frozen=True)
class PhysScale:
    """Физическая шкала величины: МЗР (граница нулевой области) и максимум
    (граница «бесконечности»). Обе границы — свойства ПРИБОРА, не математики."""
    lsb: float     # МЗР шкалы — ниже него область физического нуля
    vmax: float    # максимум шкалы — физический предел «бесконечности»


#: Таблица шкал: имя величины → (МЗР, максимум). Данные, не ветвления.
#: B2910BL (User's Guide табл. 2-7): напряжение ±200 В / разрешение 1 мкВ;
#: ток: диапазон 10 нА с МЗР 10 фА … 100 мА; Е7-12 — 5 разрядов индикации.
PHYS_SCALES: Dict[str, PhysScale] = {
    "V":        PhysScale(lsb=1e-6,   vmax=200.0),     # напряжение B2910BL (METHOD §12: ±200 В)
    "I":        PhysScale(lsb=10e-15, vmax=100e-3),    # ток B2910BL (младший диапазон 10 нА)
    "F":        PhysScale(lsb=1e-18,  vmax=1.0),       # ёмкость (фемтофарадная область…шкалы Е7-12)
    "S":        PhysScale(lsb=1e-15,  vmax=1.0),       # проводимость (G Е7-12, 5 разрядов)
    "C":        PhysScale(lsb=1e-21,  vmax=1e-2),      # заряд (Кл; фК-область QS)
    "J":        PhysScale(lsb=1e-18,  vmax=1.0),       # энергия
    "s":        PhysScale(lsb=1e-9,   vmax=1e5),       # время
    "ohm":      PhysScale(lsb=1e-3,   vmax=1e12),      # сопротивление (вход Е7-12 20 кОм / изоляция)
    "Hz":       PhysScale(lsb=1e-3,   vmax=1e7),       # частота (Е7-12: 1 МГц)
    "V_per_s":  PhysScale(lsb=1e-9,   vmax=1e6),       # скорость рампы
}

#: доля МЗР, отделяющая замещение нуля от самого МЗР: замещение — число
#: ЧУТЬ МЕНЬШЕ МЗР (не равно — иначе различимо прибором) и ЗНАЧИТЕЛЬНО
#: больше 0. 1 − 2⁻¹⁰ ≈ 0.99902: меньше МЗР на ~0.1%, больше нуля на порядки.
ZERO_FRACTION = 1.0 - 2.0 ** -10


def zero_of(scale: PhysScale) -> float:
    """Физический ноль шкалы: число чуть меньше МЗР и значительно больше 0.

    Область |x| < МЗР для прибора — ноль; замещение берётся СНАРУЖИ области
    снизу (чуть меньше МЗР), чтобы деление давало конечный результат, но
    помнило, что знаменатель был в нулевой области (метка в flags)."""
    return scale.lsb * ZERO_FRACTION


def _phys(x: float, name: str) -> float:
    """Пропуск операнда: nan — отказ по имени (у прибора nan не бывает)."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise Refusal("операнд", repr(x), name,
                      hint="операнд не число")
    x = float(x)
    if math.isnan(x):
        raise Refusal("nan", repr(x), name,
                      hint="nan — математическая абстракция; SMU/Е7-12 — "
                           "физические приборы, nan не выдают (нуль-область < МЗР "
                           "и максимум шкалы закрыты построением)")
    return x


def sdiv(a: float, b: float, den_scale: str,
         res_scale: Optional[str] = None,
         note: Optional[List[str]] = None, where: str = "") -> float:
    """Деление, безопасное ПО ПОСТРОЕНИЮ — не проверкой перед делением.

    Проверки деления на ноль и выхода за шкалу записаны САМИМ БЕЗОПАСНЫМ
    ДЕЙСТВИЕМ: нулевая область знаменателя (|b| < МЗР шкалы знаменателя)
    замещается знаковым физическим нулём (знак ±0 сохраняется — ноль с
    провенансом), частное за максимумом шкалы результата ограничивается
    (физическая бесконечность конечна). Метки пишутся в note (список
    flags шага), провенанс не теряется.

    den_scale — шкала ЗНАМЕНАТЕЛЯ (нулевая область), res_scale — шкала
    РЕЗУЛЬТАТА (ограничение; по умолчанию — та же); nan операндов —
    отказ Refusal. Пример: C = Q/ΔV — sdiv(q, dv, "V", "F")."""
    if den_scale not in PHYS_SCALES:
        raise Refusal("деление", den_scale, "",
                      hint=f"шкалы знаменателя {den_scale!r} нет в таблице PHYS_SCALES")
    if res_scale is None:
        res_scale = den_scale
    elif res_scale not in PHYS_SCALES:
        raise Refusal("деление", res_scale, "",
                      hint=f"шкалы результата {res_scale!r} нет в таблице PHYS_SCALES")
    dsc = PHYS_SCALES[den_scale]
    rsc = PHYS_SCALES[res_scale]
    a = _phys(a, "делимое")
    b = _phys(b, "знаменатель")
    b_eff = b
    if abs(b) < dsc.lsb:
        b_eff = math.copysign(zero_of(dsc), b)   # знак ±0 сохраняется
        if note is not None:
            tag = f"DIV_ZERO_REGION:{den_scale}" + (f"@{where}" if where else "")
            if tag not in note:
                note.append(tag)
    q = a / b_eff
    if abs(q) > rsc.vmax:
        q = math.copysign(rsc.vmax, q)           # физический inf = максимум шкалы
        if note is not None:
            tag = f"OVERSCALE:{res_scale}" + (f"@{where}" if where else "")
            if tag not in note:
                note.append(tag)
    return q


def smean(xs: Sequence[float], note: Optional[List[str]] = None,
          where: str = "") -> float:
    """Среднее, безопасное по построению: пустой ряд и nan-члены — отказ по
    имени (среднее «ничего» — не ноль, а несведённое действие)."""
    xs = list(xs)
    if not xs:
        raise Refusal("среднее", "пустой ряд", where,
                      hint="среднее пустого ряда не сведено")
    acc = 0.0
    for x in xs:
        acc += _phys(x, "член ряда")
    return acc / len(xs)


def self_check_safeops(deep: bool = False) -> List[str]:
    """Самопроверка безопасных операций ВСТРЕЧНОЙ дорогой (ось самоприменения).

    `[вычислено здесь]` (1) замещение нуля: zero_of чуть меньше МЗР и
    значительно больше 0 — сверка границ с самим определением МЗР шкалы;
    (2) встречный счёт: sdiv с знаменателем в нулевой области равен делению
    на знаковый физический ноль ДО МЗРНЫХ ПОДМЕН (иначе подмена не
    нейтральна), метка DIV_ZERO_REGION пишется, знак знаменателя не
    теряется (±0 → ±eps); (3) ограничение: частное за максимумом шкалы
    сходится к максимуму с меткой OVERSCALE; (4) отказы по договору:
    nan-операнд и пустой ряд — Refusal с именем «nan»/«пустой», а не
    фиктивное значение; (5) таблица шкал против констант приборов —
    ВСТРЕЧНАЯ декларация (сверка с SYSTEM_V_LIMIT_V и МЗР диапазонов тока
    B2910BL ниже по файлу). Возвращает список находок; исключений не бросит.
    """
    out: List[str] = []
    # (1) замещение нуля — границы области
    for name, sc in PHYS_SCALES.items():
        eps = zero_of(sc)
        if not (0.0 < eps < sc.lsb):
            out.append(f"шкала {name}: замещение нуля {eps} не внутри (0, МЗР)")
        if eps < sc.lsb * 0.99:
            out.append(f"шкала {name}: замещение {eps} не «чуть меньше» МЗР "
                       f"{sc.lsb} (значительно меньше — другая величина)")
        if not sc.lsb > 0 or not sc.vmax > sc.lsb:
            out.append(f"шкала {name}: МЗР/максимум не согласованы ({sc})")
    # (2) встречный счёт (без ограничения частного — контрольные точки ниже)
    try:
        sc = PHYS_SCALES["V"]
        eps = zero_of(sc)
        for a, b in ((1e-5, 0.0), (2e-5, -0.0), (1e-9, 1e-7)):
            note: List[str] = []
            got = sdiv(a, b, "V", note=note)
            want = a / math.copysign(eps, b)
            if got != want:
                out.append(f"sdiv({a}, {b}) = {got} ≠ встречному {want}")
            if not any(t.startswith("DIV_ZERO_REGION") for t in note):
                out.append(f"sdiv({a}, {b}) не пометил нулевую область")
            # знак знаменателя не теряется: +a / −0 обязан уйти в минус
            if b == 0.0 and math.copysign(1.0, b) < 0 and got >= 0:
                out.append(f"sdiv({a}, {b}): знак −0 потерян (итог {got} ≥ 0)")
        # разные шкалы знаменателя и результата: C = Q/ΔV — знаменатель V,
        # результат F; нулевая область метится шкалой знаменателя
        note = []
        got = sdiv(1e-12, 0.0, "V", "F", note)
        if got != 1e-12 / zero_of(PHYS_SCALES["V"]):
            out.append(f"sdiv с разными шкалами изменил частное: {got}")
        if not any(t.startswith("DIV_ZERO_REGION:V") for t in note):
            out.append("sdiv с разными шкалами не пометил нулевую область знаменателя")
    except Exception as e:                                       # noqa: BLE001
        out.append(f"встречный счёт sdiv упал: {type(e).__name__}: {e}")
    # нормальное деление не оставляет меток и не подменяет знаменатель
    try:
        note = []
        if sdiv(1.0, 0.5, "V", note=note) != 2.0 or note:
            out.append("sdiv на здоровом знаменателе подменил результат или пометил метку")
    except Exception as e:                                       # noqa: BLE001
        out.append(f"sdiv на здоровом знаменателе отказал: {type(e).__name__}: {e}")
    # (3) ограничение частного
    try:
        note = []
        got = sdiv(1.0, zero_of(PHYS_SCALES["V"]), "V", note=note)
        if got != PHYS_SCALES["V"].vmax or "OVERSCALE:V" not in note:
            out.append(f"частное за шкалой не ограничено/не помечено: {got}, {note}")
    except Exception as e:                                       # noqa: BLE001
        out.append(f"ограничение частного упало: {type(e).__name__}: {e}")
    # (4) отказы по договору
    for args, word in ((((float("nan")), 1.0, "V"), "nan"),
                       ((1.0, float("nan"), "V"), "nan"),
                       ((1.0, 2.0, "нет_шкалы"), "шкалы"),
                       (tuple(), "пустой")):
        try:
            if word == "пустой":
                smean([])
            else:
                sdiv(*args)
            out.append(f"безопасная операция {args} не отказала, хотя обязана")
        except Refusal as e:
            if word not in str(e):
                out.append(f"отказ не называет «{word}»: {e}")
        except Exception as e:                                   # noqa: BLE001
            out.append(f"отказ чужим исключением {type(e).__name__}, не Refusal")
    # (5) встречная сверка таблицы шкал с константами приборов (другая декларация)
    if PHYS_SCALES["V"].vmax != SYSTEM_V_LIMIT_V:
        out.append(f"таблица шкал: максимум V {PHYS_SCALES['V'].vmax} ≠ "
                   f"пределу системы SYSTEM_V_LIMIT_V {SYSTEM_V_LIMIT_V}")
    if PHYS_SCALES["I"].lsb != CURRENT_RANGE_RESOLUTIONS[CURRENT_RANGES[0]]:
        out.append("таблица шкал: МЗР тока ≠ разрешению младшего диапазона B2910BL")
    if not deep:
        return out
    for name in PHYS_SCALES:                                     # каждая шкала жива
        try:
            sdiv(1.0, 2.0 * PHYS_SCALES[name].lsb, name)
        except Exception as e:                                   # noqa: BLE001
            out.append(f"шкала {name}: sdiv на здоровом знаменателе отказал: "
                       f"{type(e).__name__}: {e}")
    return out


# ============================== Типы (порт types.ts) ==============================

# ------------------------------ Паспорт прибора (§4) ------------------------------

@dataclass
class InstrumentPassport:
    model: str = "B2910BL"
    serial_number: str = ""
    firmware: str = ""
    calibration_date: str = ""
    temperature_c: Optional[float] = 23.0
    warmup_minutes: int = 60  # прогрев до self-cal (User's Guide: 60 минут)
    self_cal_done: bool = False  # *CAL? выполнена
    self_test_done: bool = False  # *TST? выполнен
    wiring: str = "4w"  # "4w": :SENS:REM ON — Force/Sense HI→затвор, LO→подложка
    notes: str = ""  # кабели, экранирование, guard, положение образца


# ------------------------------ Модель DUT (офлайн) ------------------------------
# Пассивная линейная модель PHYSICAL_OBSERVER: параллельные ветви
#   C0 (быстрая, Q_fast = C0·V) || G (утечка, i = G·V)
#   || (R1 последовательно с C1): tau = R1·C1, x — напряжение на C1.
# Нелинейная Q_fast(V) — только помеченная демонстрационная модель (сигмоид C(V)).

@dataclass
class DutBranch:
    c_F: float
    tau_s: float  # tau = R·C; R = tau/C


@dataclass
class DutModel:
    kind: str = "linear"  # linear | mos_demo | ref_c | ref_rc
    label: str = ""
    c0_F: float = 0.0
    g_S: float = 0.0
    branches: List[DutBranch] = field(default_factory=list)
    # Нелинейная Q_fast(V) — только kind == "mos_demo":
    # C_fast(V) = cMin + (cOx − cMin)·σ((vfb − V)/width)
    cOx_F: float = 0.0
    cMin_F: float = 0.0
    vfb_V: float = 0.0
    width_V: float = 0.0
    # МЯГКИЙ ПРОБОЙ (только ДЕМО-модель защиты Е7-12): экспоненциальное
    # начало утечки i_bd(V) = bdG_S·exp((V − bdStart_V)/bdWidth_V) — нелинейный
    # рост, который должен ловить детектор защиты (2-я/3-я производная I(V)).
    # bdStart_V = 0 — пробоя нет (все штатные пресеты).
    bdStart_V: float = 0.0
    bdG_S: float = 0.0
    bdWidth_V: float = 0.25


def _dut(**kw) -> DutModel:
    base = dict(kind="linear", label="", c0_F=0.0, g_S=0.0, branches=[],
                cOx_F=0.0, cMin_F=0.0, vfb_V=0.0, width_V=0.0,
                bdStart_V=0.0, bdG_S=0.0, bdWidth_V=0.25)
    base["branches"] = [DutBranch(**b) for b in base["branches"]]
    branches = [DutBranch(**b) for b in kw.pop("branches", [])]
    base.update(kw)
    base["branches"] = branches
    return DutModel(**base)


DUT_PRESETS: Dict[str, DutModel] = {
    "demo_qscv": _dut(
        kind="linear",
        label="Демо qscv_final: 1 нФ (τ=3 мс) + 0.2 нФ (τ=20 мс) + утечка",
        g_S=2e-11,
        branches=[dict(c_F=1e-9, tau_s=0.003), dict(c_F=0.2e-9, tau_s=0.02)],
    ),
    "observer_demo": _dut(
        kind="linear",
        label="Демо physical_observer: C0=1 нФ, G=0.1 нС, C1=0.3 нФ, τ=12 мс",
        c0_F=1e-9, g_S=1e-10,
        branches=[dict(c_F=3e-10, tau_s=0.012)],
    ),
    "mos_demo": _dut(
        kind="mos_demo",
        label="MOS-демо (нелинейная Q_fast + ловушки + утечка) — демонстрационная модель",
        g_S=1e-11,
        branches=[dict(c_F=1.5e-10, tau_s=0.02)],
        cOx_F=1e-9, cMin_F=2e-10, vfb_V=0.05, width_V=0.03,
    ),
    # ----- Мягкий пробой: ДЕМО защиты Е7-12 (v1.4.0) -----
    "breakdown_demo": _dut(
        kind="linear",
        label=("Демо пробоя (защита Е7-12): 0.5 нФ + утечка 10 пС + мягкий пробой от 5 В"),
        c0_F=5e-10,
        g_S=1e-11,
        branches=[dict(c_F=1e-9, tau_s=0.003)],
        # Мягкий пробой от 5 В: нелинейный рост утечки — детектор защиты обязан
        # поймать его по производной (2-й/3-й) и развернуть рампу ДО пробоя.
        bdStart_V=5, bdG_S=5e-9, bdWidth_V=0.25,
    ),
    # ----- Расширение диапазона: фемтофарады -----
    "mos_ff_demo": _dut(
        kind="mos_demo",
        label="MOS-демо фФ: cOx=100 фФ, cMin=20 фФ, ловушка 15 фФ (τ=0.5 с) + утечка 2 фС",
        g_S=2e-15,
        branches=[dict(c_F=15e-15, tau_s=0.5)],
        cOx_F=100e-15, cMin_F=20e-15, vfb_V=0.05, width_V=0.03,
    ),
    "ref_c": _dut(
        kind="ref_c",
        label="Эталонный конденсатор 1 нФ (проверка §6)",
        c0_F=1e-9,
    ),
    "ref_rc": _dut(
        kind="ref_rc",
        label="Эталон RC: 1 нФ, τ=1 мс (R=1 МОм) — проверка §6",
        branches=[dict(c_F=1e-9, tau_s=1e-3)],
    ),
    "ref_c_100f": _dut(
        kind="ref_c",
        label="Эталонный конденсатор 100 фФ (проверка §6, малые ёмкости)",
        c0_F=100e-15,
    ),
    "ref_c_10f": _dut(
        kind="ref_c",
        label="Эталонный конденсатор 10 фФ (проверка §6, малые ёмкости)",
        c0_F=10e-15,
    ),
    "ref_c_1f": _dut(
        kind="ref_c",
        label="Эталонный конденсатор 1 фФ (проверка §6, малые ёмкости)",
        c0_F=1e-15,
    ),
    "ref_rc_100f": _dut(
        kind="ref_rc",
        label="Эталон RC фФ: 100 фФ, R=1 ГОм (τ=0.1 с) — проверка §6",
        branches=[dict(c_F=100e-15, tau_s=0.1)],
    ),
}


# ------------------------------ Рампа и защита Е7-12 (v1.4.0) ------------------------------


@dataclass
class RampConfig:
    """Рампа задаётся тремя числами: V_нач, V_кон, скорость — НО способ задания
    шага выбирается ЯВНО в конкретном измерении (два режима):
      - "rate": вход = скорость (В/с); ΔV = скорость × период шага (период задаётся
        измерительным расписанием) — производная величина, отображается в паспорте;
      - "step": вход = ΔV (vStep_V) и скорость; требуемый период = ΔV/скорость;
        если расписание шага длиннее — фактическая скорость ниже заданной
        (флаг RAMP_RATE_UNACHIEVABLE).

    ВЫНОС РАМПЫ: физически исполняемая рампа начинается на guardSteps шагов
    РАНЬШЕ V_нач и заканчивается на guardSteps шагов ПОЗЖЕ V_кон. Отчётный
    участок — только [V_нач, V_кон]: без выноса скользящее среднее и оценка
    скорости в граничных точках усечены — измерение у границ искажено.
    Защитные шаги исполняются и измеряются, в журнал идут с признаком
    isGuard, в отчёт не входят. Вынос, упирающийся в предел системы ±200 В
    (METHOD §12), ограничивается (RAMP_GUARD_CLIPPED).
    """
    mode: str = "rate"           # "rate" | "step"
    rate_V_per_s: float = 0.05   # скорость рампы, В/с (> 0)
    guardSteps: int = 4          # вынос за [V_нач, V_кон] в шагах (3–4 = полуширина окна СС)


@dataclass
class DetectorConfig:
    """Детектор пробоя по производной тока утечки (данные B2910BL — единственный
    датчик DC-утечки; Е7-12 утечку не видит в принципе).

    Пробой — нелинейный процесс: детектор строится на 2-й или 3-й производной
    I(V) (кривизна), а не на 1-й. Шумодавка — не абсолютный порог, а
    ЗНАЧИМОСТЬ: МНК-полином по причинному окну (последние windowSteps шагов,
    только прошедшие измерения); коэффициент a_p сравнивается со своей
    стандартной ошибкой σ(a_p) из остатков МНК: срабатывание =
    a_p > k·σ(a_p) с верным знаком (суперлинейный рост). Для линейной
    утечки a₂ ≈ 0 — не срабатывает. Подтверждение: confirmWindows окон подряд.

    СРАБОТОВАНИЕ → РАЗВОРОТ РАМПЫ (однократный), НЕ блокировка.
    """
    order: int = 2                # 2 | 3 — порядок производной I(V)
    windowSteps: int = 4         # причинное окно МНК (3–4 измерения, ≥ order+2)
    significance_k: float = 4.0  # порог значимости a_p > k·σ(a_p)
    confirmWindows: int = 3      # подтверждение: окон подряд (1..4)


@dataclass
class ProtectionConfig:
    """Защита Е7-12 включена (умолчание: включена)."""
    enabled: bool = True
    detector: DetectorConfig = field(default_factory=DetectorConfig)


# ------------------------------ Паспорт программы (§5) ------------------------------

@dataclass
class MeasurementConfig:
    name: str = "Зарядовый протокол — демо qscv_final"
    protocol: str = "aperture_charge"  # kuhn_staircase | aperture_charge

    # Напряжение (§5)
    vStart_V: float = 0.0
    vEnd_V: float = 0.1
    vStep_V: float = 0.02
    directions: List[str] = field(default_factory=lambda: ["forward", "reverse"])
    cycles: int = 1

    # --- Рампа: явный выбор режима задания, скорость, вынос защитных шагов (v1.4.0)
    ramp: RampConfig = field(default_factory=RampConfig)
    # --- Защита Е7-12: разворот рампы по производной утечки (данные B2910BL)
    protection: ProtectionConfig = field(default_factory=ProtectionConfig)

    # --- Ток (§5)
    iCompliance_A: float = 1e-6
    iRangeMode: str = "auto"  # auto | fixed
    iRange_A: float = 10e-9

    # Интегрирование (§5)
    speedMode: str = "manual"  # auto|short|medium|normal|long|manual (User's Guide)
    apertureMode: str = "seconds"  # nplc | seconds
    nplc: float = 1.0
    # Апертура == интервалу триггера: СОСЕДНИЕ окна, мёртвого времени нет —
    # эталонный случай точного интегрирования §8 (парный анализ fwd/rev
    # требует беспропускных окон; реальному прибору нужен запас на overhead —
    # тогда включается учёт пропусков, см. ff-пресеты и README «Пропуски»).
    aperture_s: float = 0.001
    lineFreq_Hz: float = 50.0

    # Тайминг (§5): триггерная модель B2900 (Programming Guide, Fig. 1-2)
    trigInterval_s: float = 0.001
    trigCount: int = 250
    tranDelay_s: float = 0.0
    acqDelay_s: float = 0.0
    tranTime_s: float = 1e-6

    # Подготовка (§5, §7.1)
    preBias_V: float = 0.0
    preBiasDuration_s: float = 0.3
    settleDIdt_A_s: float = 0.0

    # Фон (§5): mean_tail — оценка утечки средним хвоста (демо-DUT с утечкой:
    # без вычитания хвост не проходит допуск tailLimit при G·V > I_limit)
    backgroundMode: str = "mean_tail"  # none|blank|mean_tail|linear_tail

    # Допуск (§5, §9)
    tailPoints: int = 25
    tailLimit_A: float = 1e-12
    slopeLimit_A_s: float = 1e-10
    kFactor: float = 1.96
    convergencePct: float = 1.0

    # Пропуски и модель (qscv_final: --gap-mode, --model)
    gapMode: str = "reject"  # reject | bound | model
    gapCurrentBound_A: float = 1e-11
    fitModel: str = "exp2"  # none | exp1 | exp2
    stopOnTailFail: bool = False

    # Неопределённость (§12)
    uCurrentCommon_A: float = 0.0
    uLeakCommon_A: float = 0.0
    uClockRel: float = 0.0
    uDv_V: float = 0.0

    # Служебные циклы (§5)
    autozero: bool = True   # сверять по SCPI Reference
    outputFilter: bool = False

    # Шумовая модель SMU (офлайн-режим)
    uIOffset_A: float = 2e-13
    uIGainRel: float = 0.0
    iOffset_A: float = 0.0


# ------------------------------ Данные апертур (§13) ------------------------------

@dataclass
class ApertureRecord:
    j: int
    a_s: float
    b_s: float
    i_avg_A: float
    i_background_A: float
    u_i_A: float
    status: str = "OK"  # OK | OVLD | COMP | ...


# ------------------------------ Результаты анализа шага ------------------------------

@dataclass
class FitComponent:
    tau_s: float
    a_A: float
    q_C: float  # компонентный заряд A·τ (§9: не доказывает механизм ловушек)


@dataclass
class FitInfo:
    model: str
    baseline_A: float
    components: List[FitComponent]
    reducedChi2: float
    condition: float
    success: bool
    remainingTail_C: float
    uGapFitOnly_C: float


@dataclass
class TruthInfo:
    """Только для офлайн-режима: истинное значение разложения заряда
    перехода (§13)."""
    qFast_C: float
    qBranch_C: List[float]
    qLeak_C: float
    qRegistered_C: float
    qInGaps_C: float
    qTotal_C: float
    cSecTrue_F: float


@dataclass
class KuhnInfo:
    iMeas_A: float
    rampRate_Vps: float
    cKuhn_F: float
    cKuhnLeakCorrected_F: float
    apertureStart_s: float


@dataclass
class StepResult:
    step: int
    direction: str
    vBefore_V: float
    vAfter_V: float
    vMid_V: float
    dv_V: float
    preSettled: bool
    apertures: List[ApertureRecord]
    gaps_s: List[Tuple[float, float]]
    gapDuration_s: float
    qObs_C: float
    uQ_C: float
    qGapModel_C: float
    qGapBound_C: float
    qCorrected_C: float
    cSec_F: float
    uC_F: float
    tailB_A: float
    tailS_A_s: float
    tailUB_A: float
    tailUS_A_s: float
    tailOk: bool
    fit: Optional[FitInfo]
    wPort_J: float
    dU_J: float
    dissipated_J: float
    energyResidual_J: float
    flags: List[str]
    usableForPair: bool
    kuhn: Optional[KuhnInfo] = None
    truth: Optional[TruthInfo] = None
    # Защитный шаг рампы (v1.4.0): середина вне отчётного участка [V_нач, V_кон]
    isGuard: bool = False
    # Телеметрия детектора защиты на этом шаге (None = окно ещё неполно / защита выключена)
    protection: Optional["BreakthroughProbe"] = None
    # Быстрый возврат защиты (DUT повреждён): апертуры не измерялись
    fastReturn: bool = False
    # Совмещённый опыт QS+HF (METHOD §11 --derive-voltage):
    # vBefore/vAfter — реальные установившиеся напряжения DUT (V_S − R·I_bias)
    vSourceBefore_V: Optional[float] = None
    vSourceAfter_V: Optional[float] = None
    iBiasBefore_A: Optional[float] = None
    iBiasAfter_A: Optional[float] = None
    rBias_ohm: Optional[float] = None
    hf: Optional[List["HfRecord"]] = None


@dataclass
class CvPoint:
    vMid_V: float
    cSec_F: float
    uC_F: float
    cSecTrue_F: Optional[float]
    direction: str
    usable: bool
    isGuard: bool = False  # защитный шаг рампы — вне отчётного участка


# ------------------------------ Телеметрия защиты (v1.4.0) ------------------------------


@dataclass
class BreakthroughProbe:
    """Телеметрия детектора пробоя на одном шаге (причинное окно)."""
    v_V: float                 # напряжение конца шага (V_after)
    iLeak_A: float             # установившаяся утечка L_k (оценка хвоста апертур)
    aP: Optional[float]        # коэффициент a_p при V^p (2-я/3-я производная / p!)
    sigmaP: Optional[float]    # σ(a_p) из остатков МНК + аналитический этаж
    tStat: Optional[float]     # a_p/σ(a_p) — значимость
    tripped: bool              # окно сработало: a_p > k·σ(a_p) и верный знак
    confirmCount: int          # сколько окон подряд сработало к этому шагу
    windowPoints: int          # фактически использовано точек окна


@dataclass
class ProtectionSummary:
    """Сводка защиты прогона."""
    enabled: bool
    triggered: bool                          # разворот рампы выполнен
    triggerStep: Optional[int]               # шаг разворота (последний исполненный шаг прямой ветви)
    triggerV_V: Optional[float]              # напряжение разворота (V_after шага разворота)
    damaged: bool                            # вердикт «DUT повреждён»
    damagedStep: Optional[int]
    probeLog: List[BreakthroughProbe] = field(default_factory=list)


@dataclass
class RampInfo:
    """Сводка рампы прогона (режим, скорость, вынос)."""
    mode: str
    requestedRate_V_per_s: float
    achievedRate_V_per_s: float
    vStepUsed_V: float
    stepPeriod_s: float
    guardSteps: int
    vPhysicalLow_V: float
    vPhysicalHigh_V: float
    clippedLow: bool
    clippedHigh: bool
    rateAchieved: bool
    reportedLow_V: float
    reportedHigh_V: float


@dataclass
class ReversalMark:
    """Метка на ОБРАТНОЙ ветви: начало после разворота защиты."""
    step: int
    v_V: float


# ------------------------------ Е7-12: ВЧ C-V (METHOD.pdf) ------------------------------

E712_FREQUENCY_HZ = 1_000_000.0  # частота тест-сигнала Е7-12 (ТО п.2.1)


@dataclass
class E712Config:
    """Паспорт Е7-12 — только адресация и режим CG (E712_GUI_v1_5_0.py).

    Е7-12 — самостоятельный автономный прибор с цифровым портом управления
    КОП. У него СОБСТВЕННЫЙ VISA-ресурс — отдельный USB-КОП адаптер UsbGpib
    V2 (VID 0x03EB, PID 0x2065), НЕ ресурс SMU B2910BL: два прибора = две
    независимые VISA-сессии. visaResource — строка ресурса (пусто =
    автопоиск адаптера по VID/PID); КОП-адрес 1..30 задаётся командой !addr.

    Смещение от Е7-12 НИКОГДА не используется: байты групп 0x4_/0x5_/0x6_/0x7_
    (вид смещения и его разряды) запрещены на уровне драйвера; смещение подаёт
    B2910BL через штатный вход Е7-12 (METHOD §2, 20 кОм в DC-ветви).
    Коррекция электрической длины фикстуры — штатная в Е7-12 (§10).
    """
    gpibAddr: int = 1            # КОП-адрес 1..30
    visaResource: str = ""       # СОБСТВЕННЫЙ VISA-ресурс Е7-12 (UsbGpib V2); "" = автопоиск
    level: str = "x0.1"          # x0.1 (0x10, 0.1 В) | x1 (0x14, 1.0 В)
    range: object = "AUTO"       # "AUTO" (0x20) | 1..5 (0x2E…0x2A)
    averages: int = 1            # усреднение: GET-запусков на плато (1..100)
    cycleTime_s: float = 0.3     # паспортное время цикла 0.15…0.5 с
    timeBoundS_s: float = 0.05   # граница ошибки синхронизации (--time-bound-s)
    vacRms_V: float = 0.1        # действительное (или обоснованное) Vac на DUT
    rBias_ohm: float = 20000.0   # 20 кОм — DC-ветвь штатного входа (§2, §11)
    # Шумовая модель Е7-12 (ВХОДНЫЕ ДАННЫЕ ОФЛАЙН-РЕЖИМА, не паспорт):
    uC_rel: float = 1e-4         # относительная неопределённость Cp
    uGAbs_S: float = 1e-10       # абсолютная неопределённость Gp, См


@dataclass
class HfRecord:
    """Одна HF-запись (METHOD §11, hf.csv): строка на HF-измерение.

    Служебные поля (cP_F, insidePlateau, vdcDiff_V) в hf.csv НЕ экспортируются.
    """
    run: str
    direction: str
    step: int
    start_s: float        # окно HF на шкале шага (от начала перехода), с
    end_s: float
    plateauStart_s: float  # фактические границы плато, с
    plateauEnd_s: float
    frequency_Hz: float
    g_S: float            # Gp — параллельная проводимость (после штатных коррекций)
    b_S: float            # ω·Cp > 0 — положительная B для ёмкости (§9)
    vacRms_V: float
    vdc_V: float          # V_DUT на плато (реконструкция V_S − R·I_bias, §11)
    cP_F: float = 0.0
    insidePlateau: bool = True
    vdcDiff_V: float = 0.0


@dataclass
class HfCurvePoint:
    """Точка ВЧ C-V (Е7-12): Cp‖Gp на плато шага, относится к V_after (§4)."""
    vdc_V: float
    cP_F: float
    g_S: float
    direction: str
    insidePlateau: bool
    usable: bool
    isGuard: bool = False


@dataclass
class RunTiming:
    tranDelay_s: float
    acqDelay_s: float
    tranTime_s: float
    interval_s: float
    aperture_s: float
    firstA_s: float
    firstB_s: float
    lastB_s: float
    initialGap_s: float
    deadTime_s: float


@dataclass
class RunResult:
    id: str
    label: str
    direction: str
    cycle: int
    protocol: str
    config: MeasurementConfig
    dut: DutModel
    steps: List[StepResult] = field(default_factory=list)
    stopped: bool = False
    stopReason: Optional[str] = None
    cvCurve: List[CvPoint] = field(default_factory=list)
    hfCurve: List["HfCurvePoint"] = field(default_factory=list)  # ВЧ C-V (Е7-12)
    rBias_ohm: Optional[float] = None  # 20 кОм DC-ветви штатного входа Е7-12
    # Рампа (режим задания, скорость, вынос) и защита (детектор, разворот, вердикт) — v1.4.0
    rampInfo: Optional[RampInfo] = None
    protection: Optional[ProtectionSummary] = None
    reversal: Optional[ReversalMark] = None  # метка: ветвь начата защитой (разворот)
    wPortTotal_J: float = 0.0
    dUTotal_J: float = 0.0
    dissipatedTotal_J: float = 0.0
    loopArea_J: float = 0.0
    timing: Optional[RunTiming] = None
    createdAt: str = ""


# ------------------------------ Верификация (§6) ------------------------------

@dataclass
class VerificationTiming:
    interval_s: float
    aperture_s: float
    tranDelay_s: float
    acqDelay_s: float
    tranTime_s: float
    count: int


@dataclass
class VerificationRequest:
    refType: str = "rc"  # "c" | "rc"
    cRef_F: float = 1e-9
    rRef_ohm: float = 1e6
    dv_V: float = 0.02
    # Верификация по умолчанию — СОСЕДНИЕ окна (апертура == интервалу):
    # весь заряд RC-эталона регистрируется, ошибка — только шум (PASS).
    # Мёртвое время между окнами теряет долю ~T_мёртв/τ экспоненциального
    # хвоста — это ДЕМОНСТРАЦИЯ гейта §6 (см. README «Верификация §6»,
    # флаг --verify-deadtime): FAIL останавливает измерение.
    timing: VerificationTiming = field(default_factory=lambda: VerificationTiming(
        interval_s=0.001, aperture_s=0.001, tranDelay_s=0.0,
        acqDelay_s=0.0, tranTime_s=0.0001, count=60))
    tolerancePct: float = 2.0
    noise_A: float = 2e-13


@dataclass
class VerificationCheck:
    label: str
    value: str
    ok: Optional[bool]  # None = информационное
    note: str = ""


@dataclass
class VerificationResult:
    apertures: List[ApertureRecord]
    qExpected_C: float
    qRecovered_C: float
    qRegisteredTrue_C: float
    qInGaps_C: float
    errorRelPct: float
    tolerancePct: float
    pass_: bool
    checks: List[VerificationCheck]
    timing: RunTiming


# ------------------------------ Офлайн-анализ (порт qscv_final) ------------------------------

@dataclass
class AcquisitionRow:
    run: str
    direction: str
    step: float
    v_before_V: float
    v_after_V: float
    a_s: float
    b_s: float
    i_A: float
    u_i_A: float
    leak_A: float
    u_leak_ind_A: float
    u_dt_s: float
    pre_settled: bool


@dataclass
class AnalyzeOptions:
    model: str = "exp2"
    gapMode: str = "reject"
    gapCurrentBound_A: float = 1e-11
    tailPoints: int = 10
    tailLimit_A: float = 1e-12
    slopeLimit_A_s: float = 1e-10
    kFactor: float = 1.96
    uCurrentCommon_A: float = 0.0
    uLeakCommon_A: float = 0.0
    uClockRel: float = 0.0
    uDv_V: float = 0.0


@dataclass
class AnalyzeStepRow:
    run: str
    direction: str
    step: float
    vMid_V: float
    qObserved_C: float
    uQ_C: float
    qGapModel_C: float
    qGapBound_C: float
    qCorrected_C: float
    cSec_F: float
    uC_F: float
    tailCurrent_A: float
    tailSlope_A_s: float
    tailSettled: bool
    preSettled: bool
    gapDuration_s: float
    usableForPair: bool
    flags: List[str]
    fit: Optional[FitInfo]
    gaps_s: List[Tuple[float, float]]


@dataclass
class FwdRevPair:
    run: str
    vMid_V: float
    cForward_F: float
    cReverseInterpolated_F: float
    deltaC_F: float


@dataclass
class AnalyzeResult:
    steps: List[AnalyzeStepRow]
    pairs: List[FwdRevPair]
    errors: List[str]


# ------------------------------ Прочее ------------------------------

STOP_REASONS = [
    "BREAKDOWN_OR_LEAKAGE_GROWTH",
    "OVERLOAD",
    "COMPLIANCE",
    "INSTABILITY",
    "TIMING_LOSS",
    "TAIL_NOT_SETTLED",
    "PROTECTION_REVERSAL",       # защита: разворот рампы (не сбой — событие защиты)
    "PROTECTION_DUT_DAMAGED",    # защита: DUT повреждён (ускоренный возврат)
]

STOP_REASON_RU: Dict[str, str] = {
    "BREAKDOWN_OR_LEAKAGE_GROWTH": "Пробой или рост утечки",
    "OVERLOAD": "Перегрузка диапазона",
    "COMPLIANCE": "Превышение compliance",
    "INSTABILITY": "Неустойчивость (знакочередующиеся остатки)",
    "TIMING_LOSS": "Потеря временной привязки (заряд в начальном пропуске)",
    "TAIL_NOT_SETTLED": "Хвост не прошёл допуск (stopOnTailFail)",
    "PROTECTION_REVERSAL": "Защита Е7-12: разворот рампы по производной утечки (не сбой)",
    "PROTECTION_DUT_DAMAGED": "Защита Е7-12: DUT повреждён — ускоренный возврат",
    "USER_STOP": "Остановлено пользователем",
}

FLAG_DESCRIPTIONS: Dict[str, str] = {
    "PRECONDITION_NOT_CONFIRMED": "§7.1: начальное состояние не подтверждено отдельной подготовкой",
    "TAIL_NOT_SETTLED": "§9: критерий хвоста |B|+k·u(B)≤I_lim или |S|+k·u(S)≤S_lim не выполнен",
    "GAPS_UNACCOUNTED": "пропуски между окнами не учтены (gap-mode reject)",
    "GAPS_BOUNDED_NOT_CORRECTED": "пропуски оценены границей, но не исправлены (bound)",
    "MODEL_DEPENDENT_GAP_CORRECTION": "коррекция пропусков по экспоненциальной модели — модельно зависима",
    "FIT_DIAGNOSTIC_WARNING": "диагностика подгонки: reduced chi² > 5 или обусловленность > 1e8",
    "COMPLIANCE_EXCEEDED": "ток превысил compliance",
    "RANGE_OVERLOAD": "перегрузка диапазона измерения тока",
    "MISSED_START": "§6: начальный импульс мог пройти до первой апертуры (потеря привязки)",
    "INITIAL_GAP_PRESENT": "ненулевая задержка до первой апертуры",
    "RC_INITIAL_GAP_SIGNIFICANT": "METHOD §5: τ=R·C (20 кОм в DC-ветви) — заметная доля заряда ступени до первой апертуры",
  "HF_NOT_ON_PLATEAU": "METHOD §9: окно HF ± граница синхронизации не лежит на плато шага",
  "HF_DC_MISMATCH": "METHOD §9: разность DC (vdc HF против V_after QS) превышает допуск",
  "FIRST_STEP_DIAGNOSTIC": "§7.1: первый шаг — только диагностический",
    "BLANK_UNAVAILABLE": "режим blank: отдельный фоновый проход не реализован в этом прогоне",
    "BACKGROUND_UNAVAILABLE": "протокол A: вычитание фона недоступно (одиночное окно)",
    "TAIL_FIT_SINGULAR": "взвешенная подгонка хвоста вырождена (окна с нулевым разбросом)",
    # ----- v1.4.0: рампа с выносом и защита Е7-12 -----
    "RAMP_GUARD": ("защитный шаг рампы: вне отчётного участка [V_нач, V_кон]; измеряется "
                   "для полноты окна скользящего среднего"),
    "RAMP_GUARD_CLIPPED": ("вынос рампы ограничен пределом системы (±200 В, METHOD §12) — "
                           "окно СС на границе усечено"),
    "RAMP_RATE_UNACHIEVABLE": ("расписание шага длиннее ΔV/скорость — фактическая скорость "
                               "рампы ниже заданной"),
    "PROTECTION_WINDOW_TRIPPED": "защита: окно детектора сработало (a_p > k·σ(a_p), верный знак)",
    "PROTECTION_REVERSED": "защита: однократный разворот рампы — измерение продолжается обратной ветвью",
    "PROTECTION_DUT_DAMAGED": ("защита: производная утечки не успокаивается на обратном ходу — "
                               "DUT повреждён, ускоренный возврат к V_нач"),
    "PROTECTION_FAST_RETURN": "ускоренный возврат защиты: апертуры и ВЧ не измерялись (DUT повреждён)",
}

WIRING_ROWS = [
    ("Force HI", "затвор (gate)", "выход источника напряжения"),
    ("Force LO", "подложка/тыльный контакт (back contact)", "возвратный ток"),
    ("Sense HI", "затвор, отдельным выводом", "удалённое измерение потенциала затвора (Kelvin)"),
    ("Sense LO", "подложка, отдельным выводом", "компенсация падения на цепи возврата"),
    ("Guard", "экран кабеля затвора", "не соединять с Force LO; Guard следует потенциалу HI"),
]

EQUIPMENT_CHECKLIST = [
    "Прогрев прибора ≥ 60 минут до self-cal (User's Guide)",
    "*TST? пройден; *CAL? выполнена и записана в паспорт",
    "Четырёхпроводная схема (Kelvin), :SENS:REM ON",
    "Экран (guard) подключён к Guard прибора, НЕ к Force LO",
    "Воспроизводимое положение образца и кабелей (§4)",
    "Температура зафиксирована в паспорте прибора",
]

SAFETY_TEXT = (
    "При работе с заряженными ёмкостями и полупроводниковыми структурами соблюдайте "
    "меры §4: перед подключением/отключением DUT выход прибора выключен (:OUTP OFF), "
    "напряжение источника — 0 В; после завершения — безопасный разряд DUT по выбранному "
    "протоколу (§7.3). Максимальное напряжение B2910BL: ±210 В (User's Guide, табл. 2-1)."
)

# ============================== Рампа с выносом и защита Е7-12 (порт protection.ts) ==============================
#
# РАМПА. Задаётся тремя числами: V_нач, V_кон, скорость — способ задания шага
# выбирается ЯВНО в конкретном измерении (RampConfig.mode):
#  - "rate": скорость — вход; ΔV = скорость × период шага (период задаётся
#    измерительным расписанием) — производная величина;
#  - "step": ΔV и скорость — входы; требуемый период = ΔV/скорость; расписание
#    длиннее → фактическая скорость ниже заданной (RAMP_RATE_UNACHIEVABLE).
#
# Физически исполняемая рампа ШИРЕ отчётного участка [V_нач, V_кон] на
# guardSteps шагов с каждой стороны: тогда скользящее среднее (центрированное
# окно) и оценка скорости в граничных точках ПОЛНЫ, а не усечены. Защитные шаги
# исполняются и измеряются, в журнал идут с признаком isGuard.
#
# ЗАЩИТА. Пробой DUT — нелинейный процесс: детектор строится на 2-й или 3-й
# производной I(V) (кривизна), НЕ на 1-й. Единственный датчик DC-утечки —
# B2910BL (Е7-12 утечку не видит в принципе). Окно ПРИЧИННОЕ. Срабатывание —
# не абсолютный порог, а ЗНАЧИМОСТЬ: a_p > k·σ(a_p). СРАБОТОВАНИЕ →
# ОДНОКРАТНЫЙ РАЗВОРОТ РАМПЫ, не блокировка.

SYSTEM_V_LIMIT_V = 200.0  # предел системы по напряжению, В (METHOD §12)


@dataclass
class RampPlan:
    """План физически исполняемой рампы (с выносом и после ограничения ±200 В)."""
    mode: str
    vStepUsed_V: float       # ΔV (в режиме "rate" — производный)
    stepPeriod_s: float      # период шага (с учётом выдержки режима "step")
    extraDwell_s: float     # выдержка плато сверх расписания (режим "step")
    guardSteps: int          # вынос в шагах с каждой стороны
    reportedLow_V: float    # отчётный участок [low, high] = [V_нач, V_кон]
    reportedHigh_V: float
    physicalLow_V: float     # физические границы рампы (с выносом, после ограничения)
    physicalHigh_V: float
    clippedLow: bool
    clippedHigh: bool
    requestedRate_V_per_s: float
    achievedRate_V_per_s: float
    rateAchieved: bool


def build_ramp_plan(cfg: MeasurementConfig, schedule_period_s: float) -> RampPlan:
    """План рампы по паспорту программы и периоду шага из измерительного
    расписания. Бросает ValueError с русским сообщением."""
    if not (schedule_period_s > 0):
        raise ValueError("Период шага из расписания должен быть > 0 с")
    ramp = cfg.ramp
    if ramp is None:
        raise ValueError("Некорректная конфигурация рампы")
    rate = ramp.rate_V_per_s
    if not (rate > 0):
        raise ValueError("Скорость рампы должна быть > 0 В/с")
    g = int(round(ramp.guardSteps))
    if g != ramp.guardSteps or g < 0 or g > 10:
        raise ValueError("Вынос рампы guardSteps — целое 0..10 шагов (типично 3–4)")
    rate_achieved = True
    if ramp.mode == "rate":
        # Скорость — вход; ΔV = скорость × период шага (расписание задаёт период).
        step_period = schedule_period_s
        v_step = rate * step_period
        if not (v_step > 0):
            raise ValueError("Скорость × период шага даёт неположительный ΔV — увеличьте скорость")
    else:
        # ΔV и скорость — входы; требуемый период = ΔV/скорость — БЕЗОПАСНОЕ
        # ДЕЛЕНИЕ ПО ПОСТРОЕНИЮ (v1.5.0): скорость в нулевой области шкалы
        # замещается физическим нулём (чуть меньше МЗР), период ограничен
        # максимумом шкалы времени.
        v_step = cfg.vStep_V
        if not (v_step > 0):
            raise ValueError("Режим «шаг и скорость»: vStep_V должен быть > 0")
        desired_period = sdiv(v_step, rate, "V_per_s", "s")
        step_period = max(schedule_period_s, desired_period)
        rate_achieved = desired_period >= schedule_period_s * (1 - 1e-12)
    # Выравнивание шага: отчётный участок [V_нач, V_кон] делится на ЦЕЛОЕ число
    # равных шагов, последняя точка точно V_кон — без частичного шага на краю.
    span = abs(cfg.vEnd_V - cfg.vStart_V)
    if span > 0 and v_step > 0:
        n_reported = max(1, int(round(span / v_step)))
        v_step = span / n_reported
    low = min(cfg.vStart_V, cfg.vEnd_V)
    high = max(cfg.vStart_V, cfg.vEnd_V)
    phys_low = low - g * v_step
    phys_high = high + g * v_step
    clipped_low = phys_low < -SYSTEM_V_LIMIT_V
    clipped_high = phys_high > SYSTEM_V_LIMIT_V
    if clipped_low:
        phys_low = -SYSTEM_V_LIMIT_V
    if clipped_high:
        phys_high = SYSTEM_V_LIMIT_V
    return RampPlan(
        mode=ramp.mode, vStepUsed_V=v_step, stepPeriod_s=step_period,
        extraDwell_s=max(0.0, step_period - schedule_period_s),
        guardSteps=g, reportedLow_V=low, reportedHigh_V=high,
        physicalLow_V=phys_low, physicalHigh_V=phys_high,
        clippedLow=clipped_low, clippedHigh=clipped_high,
        requestedRate_V_per_s=rate,
        # фактическая скорость ΔV/период — безопасное деление по построению
        achievedRate_V_per_s=sdiv(v_step, step_period, "s", "V_per_s"),
        rateAchieved=rate_achieved,
    )


def ramp_info_from_plan(p: RampPlan) -> RampInfo:
    """Сводка RampInfo из плана (для RunResult.rampInfo)."""
    return RampInfo(
        mode=p.mode, requestedRate_V_per_s=p.requestedRate_V_per_s,
        achievedRate_V_per_s=p.achievedRate_V_per_s, vStepUsed_V=p.vStepUsed_V,
        stepPeriod_s=p.stepPeriod_s, guardSteps=p.guardSteps,
        vPhysicalLow_V=p.physicalLow_V, vPhysicalHigh_V=p.physicalHigh_V,
        clippedLow=p.clippedLow, clippedHigh=p.clippedHigh,
        rateAchieved=p.rateAchieved, reportedLow_V=p.reportedLow_V,
        reportedHigh_V=p.reportedHigh_V,
    )


def branch_plateaus(from_v: float, to_v: float, v_step: float) -> List[float]:
    """Точки (плато) ветви от from_v к to_v шагом v_step; последняя точка точно
    to_v (частичный шаг допустим — SMU может встать на произвольный уровень).

    Фантомный шаг: при точном делении пролёта накопление float оставляет
    «остаток» ~1e-17 В — дописывать его отдельным шагом нельзя (шаг с
    ΔV ≈ 0 даёт мусорное C = Q/ΔV): такой остаток прилипает к последней
    точке (порог — относительный, МЗР-масштаба), честный частичный шаг
    (доля шага, а не вычислительный шум) — дописывается как раньше."""
    pts = [from_v]
    direction = (1 if to_v > from_v else (-1 if to_v < from_v else 0))
    if direction == 0 or not (v_step > 0):
        return pts
    v = from_v
    while abs(to_v - v) > v_step * 0.5:
        v += direction * v_step
        if (direction > 0 and v > to_v) or (direction < 0 and v < to_v):
            v = to_v
        pts.append(v)
        if len(pts) > 100000:  # защита от зацикливания
            break
    if pts[-1] != to_v:
        residue = abs(to_v - pts[-1])
        if residue <= 1e-9 * max(1.0, abs(to_v), v_step):
            pts[-1] = to_v          # вычислительный остаток: прилипить, шаг не плодить
        else:
            pts.append(to_v)        # честный частичный шаг (доля шага)
    return pts


def step_is_guard(v_prev: float, v_next: float, reported_low_v: float,
                  reported_high_v: float) -> bool:
    """Шаг ветви защитный ⟺ его середина вне отчётного участка [V_нач, V_кон].
    (Измерение шага относится к его плато/середине: защитные шаги — те, чьи
    середины лежат за границами; их измерения идут в журнал с isGuard.)"""
    mid = (v_prev + v_next) / 2
    tol = 1e-9
    return mid < reported_low_v - tol or mid > reported_high_v + tol


# ------------------------------ Детектор пробоя ------------------------------

def _solve_lin(A: List[List[float]], b: List[float]) -> Optional[List[float]]:
    """Решение системы A·x = b методом Гаусса (m ≤ 4)."""
    m = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(m):
        piv = col
        for r in range(col + 1, m):
            if abs(M[r][col]) > abs(M[piv][col]):
                piv = r
        if abs(M[piv][col]) < 1e-300:
            return None
        M[col], M[piv] = M[piv], M[col]
        for r in range(m):
            if r == col:
                continue
            f = M[r][col] / M[col][col]
            for c in range(col, m + 1):
                M[r][c] -= f * M[col][c]
    return [M[i][m] / M[i][i] for i in range(m)]


def _invert_mat(A: List[List[float]]) -> Optional[List[List[float]]]:
    """Обратная матрица (m ≤ 4) через решение с единичными столбцами."""
    m = len(A)
    cols: List[List[float]] = []
    for j in range(m):
        e = [1.0 if i == j else 0.0 for i in range(m)]
        x = _solve_lin(A, e)
        if x is None:
            return None
        cols.append(x)
    return [[cols[c][i] for c in range(m)] for i in range(m)]


class BreakthroughDetector:
    """Детектор пробоя: причинное окно последних windowSteps измерений утечки,
    МНК-полином I(V) порядка order, срабатывание = значимость a_p > k·σ(a_p).

    σ(a_p) — НЕ только из остатков МНК (при малом числе степеней свободы
    остаточная оценка случайно занижается и даёт ложные срабатывания на шуме):
    σ²(a_p) = σ²_остатки + σ²_этаж, где этаж — аналитическое распространение
    неопределённости оценки утечки u(L_k) через (XᵀX)⁻¹. Верный знак
    суперлинейного роста включён в неравенство (k, σ > 0). Подтверждение —
    confirmWindows окон подряд. Сброс окна — на границе ветвей (направление
    меняется, МНК по немонотонной абсциссе бессмыслен).
    """

    def __init__(self, cfg: DetectorConfig):
        self.cfg = cfg
        self.vs: List[float] = []
        self.is_: List[float] = []
        self.us: List[float] = []
        self.confirm = 0

    def reset(self) -> None:
        """Сброс окна (начало ветви)."""
        self.vs = []
        self.is_ = []
        self.us = []
        self.confirm = 0

    def push(self, v_v: float, i_leak_a: float, u_leak_a: float = 0.0) -> BreakthroughProbe:
        """Добавить измерение: v — середина шага; i_leak — установившаяся утечка
        L_k; u_leak — неопределённость оценки L_k (u хвоста апертур; 0 =
        неизвестна — тогда σ(a_p) только из остатков)."""
        self.vs.append(v_v)
        self.is_.append(i_leak_a)
        self.us.append(u_leak_a if (u_leak_a >= 0 and math.isfinite(u_leak_a)) else 0.0)
        W = max(2, int(round(self.cfg.windowSteps)))
        while len(self.vs) > W:
            self.vs.pop(0)
            self.is_.pop(0)
            self.us.pop(0)
        p = self.cfg.order
        n = len(self.vs)
        needed = p + 2  # σ(a_p) требует dof ≥ 1
        if n < needed:
            return BreakthroughProbe(v_V=v_v, iLeak_A=i_leak_a, aP=None, sigmaP=None,
                                     tStat=None, tripped=False,
                                     confirmCount=self.confirm, windowPoints=n)
        # Центрированные абсциссы — устойчивость МНК (кривизна инвариантна сдвигу).
        v_mean = sum(self.vs) / n
        c = [x - v_mean for x in self.vs]
        m = p + 1
        X = []
        for ci in c:
            row = [1.0]
            for d in range(1, p + 1):
                row.append(ci ** d)
            X.append(row)
        # Нормальные уравнения: a = (XᵀX)⁻¹ Xᵀ y
        XtX = [[0.0] * m for _ in range(m)]
        Xty = [0.0] * m
        for i in range(n):
            for r in range(m):
                Xty[r] += X[i][r] * self.is_[i]
                for q in range(m):
                    XtX[r][q] += X[i][r] * X[i][q]
        a = _solve_lin(XtX, Xty)
        cov = _invert_mat(XtX)
        if a is None or cov is None:
            return BreakthroughProbe(v_V=v_v, iLeak_A=i_leak_a, aP=None, sigmaP=None,
                                     tStat=None, tripped=False,
                                     confirmCount=self.confirm, windowPoints=n)
        # σ(a_p): остатки МНК …
        rss = 0.0
        for i in range(n):
            fit = sum(a[r] * X[i][r] for r in range(m))
            res = self.is_[i] - fit
            rss += res * res
        dof = n - m
        s2 = rss / dof if dof > 0 else 0.0
        sigma_res2 = s2 * cov[p][p]
        # … ПЛЮС аналитический этаж: распространение u(L_k) через (XᵀX)⁻¹
        # (max по окну — консервативно; без него при малом dof остаточная оценка
        # случайно занижается и шум даёт ложные срабатывания).
        u_max = max(self.us) if self.us else 0.0
        sigma_floor2 = u_max * u_max * cov[p][p] if u_max > 0 else 0.0
        sigma_p = math.sqrt(sigma_res2 + sigma_floor2)
        a_p = a[p]
        t_stat = (a_p / sigma_p) if sigma_p > 0 else None
        # Срабатывание: суперлинейный рост (a_p > 0) и значимость a_p > k·σ(a_p).
        tripped = a_p > 0 and sigma_p > 0 and a_p > self.cfg.significance_k * sigma_p
        self.confirm = self.confirm + 1 if tripped else 0
        return BreakthroughProbe(v_V=v_v, iLeak_A=i_leak_a, aP=a_p, sigmaP=sigma_p,
                                 tStat=t_stat, tripped=tripped,
                                 confirmCount=self.confirm, windowPoints=n)

    @property
    def confirmed(self) -> bool:
        """Подтверждённое срабатывание (confirmWindows окон подряд)."""
        return self.confirm >= max(1, int(round(self.cfg.confirmWindows)))

    @property
    def confirm_count(self) -> int:
        return self.confirm


def window_past_onset(v_mid_v: float, v_onset_ref_v: Optional[float],
                      travel_dir: int, window_steps: int, v_step_v: float) -> bool:
    """Вердикт «DUT повреждён» на обратном ходу — не по счётчику шагов (широкое
    мягкое начало пробоя законно накрывает окно детектора на спуске), а когда
    окно ушло ЗА область пробоя: текущая точка дальше границы срабатывания
    прямого хода (ближайшей к безопасному концу) на ширину окна в направлении
    движения."""
    if v_onset_ref_v is None:
        return False
    return (v_mid_v - v_onset_ref_v) * travel_dir >= window_steps * v_step_v - 1e-12


# ============================== Таблица валидации ==============================
# ============================== (замена лестницы if; методика ФIOS адаптирована) ==
#
# Лестница if — путь в бесконечные ошибки и их исправление: каждая новая
# проверка — новое ветвление, порядок ветвлений — скрытая часть контракта,
# и «запутанное выражение» из вложенных условий не читается. Выход прост:
# ДЕКЛАРАТИВНАЯ ТАБЛИЦА. Строка = (область, поле, операция, сообщение,
# условие применимости). Валидация — ПРОГОН ПО ТАБЛИЦЕ: один цикл, ни одного
# ветвления по полям в коде. Таблица способна найти ошибки И В СЕБЕ (сборка
# падает на противоречии и неизвестной операции; самопроверка ловит поля,
# которых нет в dataclass, пустые сообщения, дыры покрытия), И В ПРОГРАММЕ
# ПОД ЕЁ УПРАВЛЕНИЕМ: каждое числовое поле паспорта обязано быть покрыто
# строкой — новое поле dataclass без строки валидации всплывает поимённо
# самопроверкой (--self-check). Контрольные точки операций — встречная
# дорога: операция, принимающая заведомо больное значение или отвергающая
# заведомо здоровое, найдена по имени.
#
# Условие применимости `when` — имя предиката по объекту области: какие
# строки действуют — тоже данные, не ветвления. Операции вида «check:*» —
# воркеры, которым разрешено смотреть весь объект области (значение-
# зависимые случаи не живут в таблице полей — как post_check у ФIOS):
# межполевые проверки (vEnd ≠ vStart, апертура ≤ периода триггера).

@dataclass(frozen=True)
class ValRow:
    """Строка таблицы валидации: область → поле → операция → сообщение.

    when — имя условия применимости (WHEN_OPS) или "" (действует всегда).
    Пустое поле — объектная проверка check:* (поле не одно, сообщение
    собирает воркер)."""
    scope: str
    field: str
    op: str
    message: str
    when: str = ""


def _val_is_num(x: object) -> bool:
    """Число для таблицы валидации: bool — НЕ число (true/false — не величина)."""
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


def _op_finite_number(x, _args):
    return _val_is_num(x)


def _op_positive(x, _args):
    return _val_is_num(x) and x > 0


def _op_non_negative(x, _args):
    return _val_is_num(x) and x >= 0


def _op_at_least(x, args):
    return _val_is_num(x) and x >= args[0]


def _op_int_at_least(x, args):
    return isinstance(x, int) and not isinstance(x, bool) and x >= args[0]


def _op_int_range(x, args):
    return (isinstance(x, int) and not isinstance(x, bool)
            and args[0] <= x <= args[1])


def _op_one_of(x, args):
    return x in args


def _op_interval(x, args):
    return _val_is_num(x) and args[0] <= x <= args[1]


def _op_no_spaces(x, _args):
    """Строка без ПРОБЕЛОВ; обрамляющие пробелы стерпимы (как прежняя
    проверка: strip() до контроля)."""
    if not isinstance(x, str):
        return False
    return not any(ch.isspace() for ch in x.strip())


def _op_e712_range(x, _args):
    """Предел Е7-12 — ключ таблицы кодов прибора (встречная декларация:
    строка валидации и E712_RANGE_CODES сверяются самопроверкой).
    bool — НЕ предел (True == 1 в Python — ловушка равенства, не диапазон)."""
    if isinstance(x, bool):
        return False
    return x in E712_RANGE_KEYS


#: Реестр операций: имя → воркер (значение, аргументы) → исправность.
#: Индекс НЕ вычисляет ничего сложнее предиката — межполевые проверки
#: живут в CHECK_WORKERS (ниже), как post_check у ФIOS.
VAL_OPS = {
    "finiteNumber": _op_finite_number,
    "positive": _op_positive,
    "nonNegative": _op_non_negative,
    "atLeast": _op_at_least,
    "intAtLeast": _op_int_at_least,
    "intRange": _op_int_range,
    "oneOf": _op_one_of,
    "interval": _op_interval,
    "noSpaces": _op_no_spaces,
    "e712Range": _op_e712_range,
}

#: Спецификации аргументов операций: имя → типы (разбор при СБОРКЕ таблицы —
#: кривой аргумент ловится падением сборки, не в рантайме); «+» — один и более.
VAL_OP_ARGS = {
    "finiteNumber": (), "positive": (), "nonNegative": (),
    "atLeast": ("number",), "intAtLeast": ("int",),
    "intRange": ("int", "int"), "oneOf": ("str", "+"),
    "interval": ("number", "number"), "noSpaces": (), "e712Range": (),
}

_ARG_PARSERS = {
    "number": (lambda s: float(s)),
    "int": (lambda s: int(s)),
    "str": (lambda s: s),
}


def _parse_val_op(op: str) -> Tuple[str, Tuple[object, ...]]:
    """«atLeast:3» → («atLeast», (3.0,)); имя без аргументов — ().

    Спецификация аргументов — в VAL_OP_ARGS: точное число либо «+»
    (один и более). Кривой аргумент ловится ЗДЕСЬ, при сборке таблицы,
    не в рантайме."""
    name, _, arg_s = op.partition(":")
    if name not in VAL_OPS:
        raise ValueError(f"таблица валидации: неизвестная операция {op!r}")
    specs = VAL_OP_ARGS[name]
    parts = arg_s.split("|") if arg_s else []
    variadic = bool(specs) and specs[-1] == "+"
    if variadic:
        base = list(specs[:-1])
        repeat = base[-1] if base else "str"
        spec_list = base + [repeat] * max(0, len(parts) - len(base))
    else:
        spec_list = list(specs)
    if len(parts) != len(spec_list):
        want = (f"не менее {len(base) if variadic else len(spec_list)} "
                if variadic else f"ровно {len(spec_list)} ")
        raise ValueError(f"таблица валидации: операция {op!r} требует "
                         f"{want}аргументов, получено {len(parts)}")
    if not specs and parts:
        raise ValueError(f"таблица валидации: операция {name!r} не принимает аргументы")
    args = tuple(_ARG_PARSERS[s](p) for p, s in zip(parts, spec_list))
    return name, args


# ------------------------------ условия применимости ------------------------------

def _when_if_fixed_range(cfg):
    return cfg.iRangeMode == "fixed"


def _when_if_proto_b(cfg):
    return cfg.protocol == "aperture_charge"


def _when_if_proto_a(cfg):
    return cfg.protocol != "aperture_charge"


def _when_if_gap_model(cfg):
    return cfg.gapMode == "model"


def _when_if_gap_bound(cfg):
    return cfg.gapMode == "bound"


#: Реестр условий: имя → предикат по объекту области (применимость — данные).
WHEN_OPS = {
    "ifFixedRange": _when_if_fixed_range,
    "ifProtoB": _when_if_proto_b,
    "ifProtoA": _when_if_proto_a,
    "ifGapModel": _when_if_gap_model,
    "ifGapBound": _when_if_gap_bound,
}


# ------------------------------ межполевые воркеры (check:*) -----------------------

def _check_v_end_differs_start(cfg):
    if cfg.vEnd_V == cfg.vStart_V:
        return "vEnd_V не должен совпадать с vStart_V"
    return None


def _check_proto_b_aperture(cfg):
    aperture = aperture_from_config(cfg)
    if aperture > cfg.trigInterval_s:
        return (f"Длительность апертуры ({aperture:.6g} с) превышает период триггера "
                f"({cfg.trigInterval_s:.6g} с): уменьшите апертуру или увеличьте интервал")
    return None


def _check_proto_b_uncertainty(cfg):
    if cfg.uIOffset_A <= 0 and cfg.uIGainRel <= 0:
        return ("Для протокола B требуется положительная неопределённость тока "
                "(uIOffset_A или uIGainRel)")
    return None


def _check_proto_a_acq_fits(cfg):
    aperture = aperture_from_config(cfg)
    if cfg.acqDelay_s + aperture > cfg.trigInterval_s:
        return ("Протокол A: апертура должна укладываться в период ступени "
                "(acqDelay + апертура ≤ trigInterval)")
    return None


def _check_proto_a_tran_fits(cfg):
    if cfg.tranDelay_s + cfg.tranTime_s > cfg.trigInterval_s:
        return ("Протокол A: переход источника должен завершаться внутри периода ступени")
    return None


def _check_gap_model_needs_fit(cfg):
    if cfg.gapMode == "model" and cfg.fitModel == "none":
        return "Коррекция пропусков по модели требует fitModel = exp1 или exp2"
    return None


def _check_directions_non_empty(cfg):
    if not cfg.directions:
        return "directions: укажите хотя бы одно направление (forward/reverse)"
    return None


def _check_directions_no_duplicates(cfg):
    if len(set(cfg.directions)) != len(cfg.directions):
        return "directions: дубликаты направлений"
    return None


def _check_directions_allowed(cfg):
    for d in cfg.directions:
        if d not in DIRECTION_NAMES:
            return f"directions: недопустимое направление «{d}»"
    return None


def _check_detector_window_for_order(det):
    if (not isinstance(det.windowSteps, int) or isinstance(det.windowSteps, bool)
            or det.windowSteps < det.order + 2 or det.windowSteps > 12):
        return (f"Причинное окно детектора — целое {det.order + 2}..12 шагов "
                "(σ(a_p) требует минимум порядок+2 точек)")
    return None


#: Межполевые воркеры: имя → (объект области) → сообщение-находка | None.
CHECK_WORKERS = {
    "check:vEndDiffersStart": _check_v_end_differs_start,
    "check:protoBAperture": _check_proto_b_aperture,
    "check:protoBUncertainty": _check_proto_b_uncertainty,
    "check:protoAAcqFits": _check_proto_a_acq_fits,
    "check:protoATranFits": _check_proto_a_tran_fits,
    "check:gapModelNeedsFit": _check_gap_model_needs_fit,
    "check:directionsNonEmpty": _check_directions_non_empty,
    "check:directionsNoDuplicates": _check_directions_no_duplicates,
    "check:directionsAllowed": _check_directions_allowed,
    "check:detectorWindowForOrder": _check_detector_window_for_order,
}


# ------------------------------ строки таблицы ------------------------------------
# Порядок строк = порядок проверок (протокол прежнего поведения сохранён):
# конечность чисел → структура (cycles, directions) → величины → режимные
# условия (ifFixedRange, ifProtoA/B, ifGapModel/Bound). Сообщения — прежние.

#: Числовые поля паспорта программы (§5) — конечность каждого — строка таблицы.
NUMERIC_CONFIG_FIELDS = [
    "vStart_V", "vEnd_V", "vStep_V", "iCompliance_A", "iRange_A", "nplc", "aperture_s",
    "lineFreq_Hz", "trigInterval_s", "trigCount", "tranDelay_s", "acqDelay_s", "tranTime_s",
    "preBias_V", "preBiasDuration_s", "settleDIdt_A_s", "tailPoints", "tailLimit_A",
    "slopeLimit_A_s", "kFactor", "convergencePct", "gapCurrentBound_A", "uCurrentCommon_A",
    "uLeakCommon_A", "uClockRel", "uDv_V", "uIOffset_A", "uIGainRel", "iOffset_A",
]

_FINITE_MSG = "Нечисловое значение поля {field}"

VAL_ROWS: Tuple[ValRow, ...] = tuple(
    [ValRow("config", f, "finiteNumber", _FINITE_MSG)
     for f in NUMERIC_CONFIG_FIELDS]
    + [
        # ---- структура паспорта (§5) ----
        ValRow("config", "cycles", "intAtLeast:1", "cycles должен быть целым ≥ 1"),
        ValRow("config", "directions", "check:directionsNonEmpty", ""),
        ValRow("config", "directions", "check:directionsNoDuplicates", ""),
        ValRow("config", "directions", "check:directionsAllowed", ""),
        # ---- величины (§5) ----
        ValRow("config", "vStep_V", "positive", "Шаг напряжения vStep_V должен быть > 0"),
        ValRow("config", "vEnd_V", "check:vEndDiffersStart", ""),
        ValRow("config", "lineFreq_Hz", "positive", "Частота сети lineFreq_Hz должна быть > 0"),
        ValRow("config", "iCompliance_A", "positive", "Комплаенс iCompliance_A должен быть > 0"),
        ValRow("config", "iRange_A", "positive",
               "Фиксированный диапазон iRange_A должен быть > 0", "ifFixedRange"),
        ValRow("config", "trigInterval_s", "positive", "Период триггера trigInterval_s должен быть > 0"),
        ValRow("config", "tranDelay_s", "nonNegative", "Задержка источника tranDelay_s должна быть ≥ 0"),
        ValRow("config", "acqDelay_s", "nonNegative", "Задержка измерения acqDelay_s должна быть ≥ 0"),
        ValRow("config", "tranTime_s", "positive", "Длительность перехода источника tranTime_s должна быть > 0"),
        ValRow("config", "preBiasDuration_s", "nonNegative", "Длительность подготовки preBiasDuration_s должна быть ≥ 0"),
        ValRow("config", "tailPoints", "atLeast:3", "tailPoints должен быть ≥ 3"),
        ValRow("config", "tailLimit_A", "positive", "Допуск хвоста tailLimit_A должен быть > 0"),
        ValRow("config", "slopeLimit_A_s", "positive", "Допуск наклона slopeLimit_A_s должен быть > 0"),
        ValRow("config", "kFactor", "positive", "Коэффициент k должен быть > 0"),
        # ---- неопределённости (§12) ----
        ValRow("config", "uCurrentCommon_A", "nonNegative", "Неопределённости не могут быть отрицательными"),
        ValRow("config", "uLeakCommon_A", "nonNegative", "Неопределённости не могут быть отрицательными"),
        ValRow("config", "uClockRel", "nonNegative", "Неопределённости не могут быть отрицательными"),
        ValRow("config", "uDv_V", "nonNegative", "Неопределённости не могут быть отрицательными"),
        ValRow("config", "uIOffset_A", "nonNegative", "Неопределённости не могут быть отрицательными"),
        ValRow("config", "uIGainRel", "nonNegative", "Неопределённости не могут быть отрицательными"),
        # ---- режимные условия ----
        ValRow("config", "fitModel", "check:gapModelNeedsFit", "", "ifGapModel"),
        ValRow("config", "gapCurrentBound_A", "positive",
               "Режим пропусков bound требует gapCurrentBound_A > 0", "ifGapBound"),
        ValRow("config", "trigCount", "atLeast:8",
               "Протокол B (aperture_charge) требует trigCount ≥ 8 окон на шаг (анализ хвоста)",
               "ifProtoB"),
        ValRow("config", "", "check:protoBAperture", "", "ifProtoB"),
        ValRow("config", "", "check:protoBUncertainty", "", "ifProtoB"),
        ValRow("config", "", "check:protoAAcqFits", "", "ifProtoA"),
        ValRow("config", "", "check:protoATranFits", "", "ifProtoA"),
        # ---- рампа (RampConfig) ----
        ValRow("ramp", "mode", "oneOf:rate|step",
               "Режим рампы: «rate» (скорость — вход) или «step» (шаг и скорость — входы)"),
        ValRow("ramp", "rate_V_per_s", "positive", "Скорость рампы должна быть > 0 В/с"),
        ValRow("ramp", "guardSteps", "intRange:0|10",
               "Вынос рампы guardSteps — целое 0..10 шагов (типично 3–4)"),
        # ---- детектор защиты (DetectorConfig) ----
        ValRow("detector", "order", "intRange:2|3", "Порядок производной детектора: 2 или 3"),
        ValRow("detector", "windowSteps", "check:detectorWindowForOrder", ""),
        ValRow("detector", "significance_k", "positive", "Порог значимости детектора k должен быть > 0"),
        ValRow("detector", "confirmWindows", "intRange:1|4",
               "Подтверждение детектора — целое 1..4 окон подряд"),
        # ---- паспорт Е7-12 (E712Config) ----
        ValRow("e712", "gpibAddr", "intRange:1|30", "КОП-адрес Е7-12 должен быть целым 1..30"),
        ValRow("e712", "visaResource", "noSpaces",
               "VISA-ресурс Е7-12 — строка без пробелов (пусто = автопоиск адаптера UsbGpib V2); "
               "это собственный ресурс Е7-12, а не ресурс SMU B2910BL"),
        ValRow("e712", "level", "oneOf:x0.1|x1", "Уровень Е7-12: x0.1 или x1"),
        ValRow("e712", "range", "e712Range", "Предел Е7-12: AUTO или 1..5"),
        ValRow("e712", "averages", "intRange:1|100", "Усреднение Е7-12: целое 1..100"),
        ValRow("e712", "cycleTime_s", "interval:0.05|5",
               "Время цикла Е7-12 должно быть 0.05…5 с (паспорт 0.15…0.5 с)"),
        ValRow("e712", "timeBoundS_s", "nonNegative", "Граница синхронизации timeBoundS_s >= 0"),
        ValRow("e712", "vacRms_V", "positive", "Vac на DUT должен быть > 0"),
        ValRow("e712", "rBias_ohm", "nonNegative", "rBias_ohm >= 0 (0 = без реконструкции V_DUT)"),
        ValRow("e712", "uC_rel", "nonNegative", "Неопределённости Е7-12 не могут быть отрицательными"),
        ValRow("e712", "uGAbs_S", "nonNegative", "Неопределённости Е7-12 не могут быть отрицательными"),
    ])

#: Области таблицы: имя → dataclass (для самопроверки полей и покрытия).
VAL_SCOPES: Dict[str, type] = {
    "config": MeasurementConfig,
    "ramp": RampConfig,
    "detector": DetectorConfig,
    "e712": E712Config,
}

#: Поля БЕЗ числовых строк — объявлены с причиной (строки-режимы, булевы
#: флаги, вложенные объекты, заголовок): самопроверка сверяет, что список
#: НЕ ЛЖЁТ (числовое поле в этом списке — находка).
VAL_NOT_NUMERIC: Dict[Tuple[str, str], str] = {
    ("config", "name"): "заголовок опыта — строка",
    ("config", "protocol"): "имя протокола — строка",
    ("config", "directions"): "список имён направлений — отдельные check-строки",
    ("config", "ramp"): "вложенная конфигурация рампы — своя область",
    ("config", "protection"): "вложенная конфигурация защиты — своя область",
    ("config", "iRangeMode"): "имя режима диапазона — строка",
    ("config", "speedMode"): "имя скорости интегрирования — строка",
    ("config", "apertureMode"): "имя режима апертуры — строка",
    ("config", "backgroundMode"): "имя режима фона — строка",
    ("config", "gapMode"): "имя режима пропусков — строка",
    ("config", "fitModel"): "имя модели подгонки — строка",
    ("config", "stopOnTailFail"): "булев флаг",
    ("config", "autozero"): "булев флаг (задаётся SCPI отдельно)",
    ("config", "outputFilter"): "булев флаг (задаётся SCPI отдельно)",
}


def _build_val_table(rows: Sequence[ValRow]) -> Dict[Tuple[str, str, str, str], ValRow]:
    """Сборка таблицы — падает на противоречии/неизвестном имени: таблица
    сама ловит ошибку составителя ДО рантайма (первый принцип ФIOS)."""
    table: Dict[Tuple[str, str, str, str], ValRow] = {}
    for r in rows:
        if r.scope not in VAL_SCOPES:
            raise ValueError(f"таблица валидации: неизвестная область {r.scope!r}")
        if r.when and r.when not in WHEN_OPS:
            raise ValueError(f"таблица валидации: неизвестное условие {r.when!r} "
                             f"({r.scope}.{r.field})")
        if r.op.startswith("check:"):
            if r.op not in CHECK_WORKERS:
                raise ValueError(f"таблица валидации: неизвестный воркер {r.op!r}")
        else:
            _parse_val_op(r.op)          # разбор + сверка аргументов — при сборке
        key = (r.scope, r.field, r.when, r.op)
        if key in table:
            raise ValueError(f"противоречие таблицы валидации: строка {key} задана дважды")
        table[key] = r
    return table


VAL_TABLE = _build_val_table(VAL_ROWS)


def table_validate(obj: object, scopes: Sequence[str]) -> None:
    """Прогон таблицы валидации по областям: НИ ОДНОГО ветвления по полям.

    Строка действует, если её условие (when) истинно по объекту области.
    Нарушение — ValueError с сообщением строки (шаблон {field} подставляет
    имя поля). Воркеры check:* возвращают сообщение-находку или None."""
    for r in VAL_ROWS:
        if r.scope not in scopes:
            continue
        if r.when and not WHEN_OPS[r.when](obj):
            continue
        if r.op.startswith("check:"):
            finding = CHECK_WORKERS[r.op](obj)
            if finding is not None:
                raise ValueError(finding)
            continue
        value = getattr(obj, r.field) if r.field else None
        op_name, args = _parse_val_op(r.op)
        if not VAL_OPS[op_name](value, args):
            raise ValueError(r.message.format(field=r.field, value=value))


def validate_ramp_protection(cfg: MeasurementConfig) -> None:
    """Валидация рампы и защиты — ПРОГОН ПО ТАБЛИЦЕ (бросает ValueError)."""
    if cfg is None:
        raise ValueError("Некорректный паспорт программы")
    if cfg.ramp is None:
        raise ValueError("Некорректная конфигурация рампы")
    if cfg.protection is None:
        raise ValueError("Некорректная конфигурация защиты")
    if cfg.protection.detector is None:
        raise ValueError("Некорректная конфигурация детектора защиты")
    table_validate(cfg.ramp, ("ramp",))
    table_validate(cfg.protection.detector, ("detector",))


def val_coverage() -> Dict[str, Dict[str, int]]:
    """Аудит покрытия: строки/покрытые поля/дыры по областям (зеро-инструмент:
    неполнота объявляется числом, а не молчанием)."""
    out: Dict[str, Dict[str, int]] = {}
    for scope, cls in VAL_SCOPES.items():
        rows = [r for r in VAL_ROWS if r.scope == scope]
        covered = {r.field for r in rows if r.field}
        holes = sorted(set(getattr(cls, "__dataclass_fields__", {}).keys()) - covered
                       - {f for (s, f) in VAL_NOT_NUMERIC if s == scope})
        out[scope] = {"строк": len(rows), "полей_покрыто": len(covered), "дыр": len(holes)}
    return out


#: Контрольные точки операций (встречная дорога): заведомо здоровые и
#: заведомо больные значения. Операция, не различающая их, найдена по имени.
VAL_CONTROL_POINTS = {
    "finiteNumber": ([0, -1, 0.5, 1e-12], [None, "x", float("nan"), float("inf"), True]),
    "positive": ([1e-12, 0.1, 7], [0, -1e-9, float("nan"), None, "x", True]),
    "nonNegative": ([0, 1e-12, 3], [-1e-9, float("nan"), None, "x", True]),
    "atLeast": ([3.0, 4, 1e6], [2.9999, float("nan"), None]),
    "intAtLeast": ([1, 2, 100], [0, -1, True, 1.5, "3", None]),
    "intRange": ([0, 10, 5], [-1, 11, 3.5, True, "5", None, float("nan")]),
    "oneOf": (["rate", "step"], ["fast", "", None, 3]),
    "interval": ([0.05, 5.0, 1.0], [0.0499, 5.001, float("nan"), None]),
    "noSpaces": (["USB0::X::INSTR", ""], ["USB0 ::X", "a b", None, 3]),
    "e712Range": (["AUTO", 1, 5], [0, 6, "auto", 2.5, True, None]),
}


def validation_self_check(deep: bool = False) -> List[str]:
    """Самопроверка таблицы валидации — таблица ищет ошибки В СЕБЕ и В
    ПРОГРАММЕ ПОД СВОИМ УПРАВЛЕНИЕМ.

    `[вычислено здесь]` (1) СХЕМА: каждая строка называет существующие
    область, поле, операцию и условие — поле сверяется с dataclass области
    (поля нет — находка: таблица разошлась с программой); (2) ПОКРЫТИЕ:
    каждое поле dataclass области покрыто строкой либо объявлено вне чисел
    с причиной; объявление сверяется встречно — числовое (int/float)
    ПОЛЕ в списке вне-чисел — находка (список лжёт); новое поле dataclass
    без строки — дыра, найдена поимённо; (3) СООБЩЕНИЯ: пустое сообщение
    допускается только у check-воркеров (сообщение собирает воркер);
    (4) КОНТРОЛЬНЫЕ ТОЧКИ: каждая операция из таблицы прогоняется на
    здоровых и больных точках — операция, принимающая больное или
    отвергающая здоровое, найдена по имени; (5) ВСТРЕЧНАЯ СБОРКА:
    таблица, собранная из строк заново, тождественна объявленной.
    Возвращает список находок; исключений не бросает."""
    out: List[str] = []
    # (1) схема
    for r in VAL_ROWS:
        cls = VAL_SCOPES[r.scope]
        fields = getattr(cls, "__dataclass_fields__", {})
        if r.field and r.field not in fields:
            out.append(f"строка {r.scope}.{r.field}: поля нет в dataclass {cls.__name__}")
        if not r.field and not r.op.startswith("check:"):
            out.append(f"строка {r.scope}.{r.op}: пустое поле допущено только у check-воркеров")
    # (3) сообщения
    for r in VAL_ROWS:
        if not r.message and not r.op.startswith("check:"):
            out.append(f"строка {r.scope}.{r.field} ({r.op}): немое сообщение")
    # (2) покрытие — дыры и лживые объявления
    for scope, cls in VAL_SCOPES.items():
        fields = getattr(cls, "__dataclass_fields__", {})
        # дыры: поле покрыто ЛЮБОЙ строкой (числовой или check-воркером) —
        # воркер межполевой проверки — тоже покрытие;
        covered_any = {r.field for r in VAL_ROWS
                       if r.scope == scope and r.field}
        # числовое покрытие — только НЕ-check-строки (для сверки объявлений
        # вне-чисел: check-воркер может законно проверять и строковые поля)
        covered_num = {r.field for r in VAL_ROWS
                       if r.scope == scope and r.field and not r.op.startswith("check:")}
        for f in fields:
            if f in covered_any:
                continue
            if (scope, f) not in VAL_NOT_NUMERIC:
                out.append(f"поле {scope}.{f} не покрыто строкой валидации "
                           "и не объявлено вне чисел — таблица нашла дыру в программе")
        for (s, f), reason in VAL_NOT_NUMERIC.items():
            if s != scope:
                continue
            if f not in fields:
                out.append(f"объявление вне-чисел {s}.{f}: поля нет в dataclass")
            elif f in covered_num:
                out.append(f"объявление вне-чисел {s}.{f} покрыто числовой строкой — "
                           "объявление устарело")
            elif fields[f].type in ("int", "float"):
                out.append(f"объявление вне-чисел {s}.{f} лжёт: поле числовое "
                           f"({fields[f].type}) без строки валидации ({reason})")
    # (4) контрольные точки
    used_ops = {r.op.split(":")[0] for r in VAL_ROWS if not r.op.startswith("check:")}
    for op_name in sorted(used_ops):
        if op_name not in VAL_CONTROL_POINTS:
            out.append(f"операция {op_name!r} без контрольных точек")
            continue
        good, bad = VAL_CONTROL_POINTS[op_name]
        sample_args: Tuple[object, ...] = ()
        if op_name == "atLeast":
            sample_args = (3.0,)
        elif op_name == "intAtLeast":
            sample_args = (1,)
        elif op_name == "intRange":
            sample_args = (0, 10)
        elif op_name == "oneOf":
            sample_args = ("rate", "step")
        elif op_name == "interval":
            sample_args = (0.05, 5.0)
        for v in good:
            if not VAL_OPS[op_name](v, sample_args):
                out.append(f"операция {op_name!r} отвергает здоровое {v!r}")
        for v in bad:
            if VAL_OPS[op_name](v, sample_args):
                out.append(f"операция {op_name!r} принимает больное {v!r}")
    # контрольные точки unused-операций — встречная чистка
    for op_name in VAL_CONTROL_POINTS:
        if op_name not in used_ops:
            out.append(f"контрольные точки {op_name!r} принадлежат неиспользуемой операции")
    # (6) встречные декларации: строки таблицы против констант приборов
    try:
        level_row = next((r for r in VAL_ROWS
                          if r.scope == "e712" and r.field == "level"), None)
        if level_row is not None:
            if set(_parse_val_op(level_row.op)[1]) != set(E712_LEVEL_CODES):
                out.append("строка level ≠ ключам E712_LEVEL_CODES: две декларации разошлись")
        if set(E712_RANGE_KEYS) != {"AUTO", 1, 2, 3, 4, 5}:
            out.append("E712_RANGE_KEYS ≠ {AUTO, 1..5}: встречная декларация кодов разошлась")
    except Exception as e:                                           # noqa: BLE001
        out.append(f"встречные декларации не сверились: {type(e).__name__}: {e}")
    if not deep:
        # (5) встречная сборка
        try:
            rebuilt = _build_val_table(VAL_ROWS)
            if set(rebuilt) != set(VAL_TABLE):
                out.append("встречная сборка таблицы расходится с объявленной")
        except Exception as e:                                       # noqa: BLE001
            out.append(f"встречная сборка таблицы упала: {type(e).__name__}: {e}")
        return out
    # deep: воркеры check:* на контрольных паспортах (здоровый принимается)
    try:
        good_cfg = MeasurementConfig()
        for r in VAL_ROWS:
            if r.scope != "config" or not r.when:
                continue
            if WHEN_OPS[r.when](good_cfg) and r.op.startswith("check:"):
                finding = CHECK_WORKERS[r.op](good_cfg)
                if finding is not None:
                    out.append(f"воркер {r.op} находит болезнь в здоровом паспорте: {finding}")
        bad_det = DetectorConfig(order=2, windowSteps=3)   # < order+2 — больное окно
        if _check_detector_window_for_order(bad_det) is None:
            out.append("воркер detectorWindowForOrder пропустил больное окно 3 < 2+2")
        bad_cfg = replace(MeasurementConfig(), vEnd_V=0.0, vStart_V=0.0)
        if _check_v_end_differs_start(bad_cfg) is None:
            out.append("воркер vEndDiffersStart пропустил vEnd == vStart")
    except Exception as e:                                           # noqa: BLE001
        out.append(f"глубокая проверка воркеров упала: {type(e).__name__}: {e}")
    return out


# ============================== План ветвей с защитой ==============================
# ============================== (замена цикла направлений; методика ФIOS) ==========
#
# Прежний «цикл направлений» собирал ветви ИМПЕРАТИВНО: вложенные for по
# циклам и направлениям, тернарники «fwd_from if direction == "forward"
# else rev_from» в трёх местах (движок, разворот защиты, генератор SCPI)
# и словари-записи без типов. Это запутанное выражение — путь в бесконечные
# ошибки: каждая новая ветка судьбы — новое ветвление в каждом месте.
#
# Теперь семантика ветвей — ДАННЫЕ (таблица DIRECTION_TABLE): имя, метка,
# подпись, точка входа (якорь), точка выхода, противоположность, цвета
# графиков. План строится по таблице и несёт ТИПИЗИРОВАННЫЕ записи Branch
# С ЗАЩИТОЙ (BranchProtection: границы физической рампы, вынос, предел
# системы ±200 В). Исполнитель — ПРОГОН ПО ПЛАНУ; разворот рампы защитой —
# ПОПРАВКА ПЛАНА amend_reversal по правилу таблицы (opposite), не
# inline-условия. План и таблица самопроверяются (branch_plan_self_check):
# непрерывность рампы (выход ветви = вход следующей), полнота (циклы ×
# направления), границы (предел системы) — таблица находит ошибки и в себе,
# и в программе под её управлением.

#: Якоря плана ветвей: физические границы рампы с выносом (guardSteps шагов
#: за [V_нач, V_кон]): ramp_entry — откуда приходит прямой ход, ramp_exit —
#: куда идёт. Имена якорей — замкнутое множество ANCHOR_NAMES.
ANCHOR_NAMES = ("ramp_entry", "ramp_exit")


@dataclass(frozen=True)
class DirectionRule:
    """Правило движения по ветви — строка таблицы направлений, не код.

    entry/exit — якоря плана (ANCHOR_NAMES): откуда ветвь выходит и куда
    приходит; opposite — имя противоположного направления (разворот защиты);
    colorCv — цвет серии C-V в анализе; colorHf — в совмещённых графиках ВЧ
    (встречная сверка цветов с константами GUI — в самопроверке)."""
    direction: str
    label: str          # метка прогона: «Прямой ход» / «Обратный ход»
    short: str          # подпись серий графиков: «прямой» / «обратный»
    entry: str          # якорь входа ветви
    exit: str           # якорь выхода ветви
    opposite: str       # противоположное направление (для разворота защиты)
    colorCv: str        # серия C-V в анализе (AnalysisTab)
    colorHf: str        # серия в совмещённых графиках ВЧ (HfSection)


#: ТАБЛИЦА НАПРАВЛЕНИЙ: семантика ветвей — данные, не ветвления.
#: Прямой ход: из начала рампы (ramp_entry) в конец (ramp_exit);
#: обратный — навстречу (ramp_exit → ramp_entry). Цвета — встречная
#: декларация констант GUI (COLOR_OK/COLOR_WARN/COLOR_REV, сверка ниже).
DIRECTION_TABLE: Dict[str, DirectionRule] = {
    "forward": DirectionRule("forward", "Прямой ход", "прямой",
                             "ramp_entry", "ramp_exit", "reverse",
                             "#059669", "#059669"),      # COLOR_OK
    "reverse": DirectionRule("reverse", "Обратный ход", "обратный",
                             "ramp_exit", "ramp_entry", "forward",
                             "#EA580C", "#D97706"),      # COLOR_REV / COLOR_WARN
}

#: Имена направлений — ключи таблицы (для валидации directions и GUI).
DIRECTION_NAMES = tuple(DIRECTION_TABLE)

#: Направления вне таблицы (точка без движения по рампе) — подписи по месту:
#: «hold» — ВЧ-точка без смещения (тип hf_zero): DUT покоится, рампы нет.
_OUT_OF_TABLE_DIRECTION_LABELS: Dict[str, str] = {"hold": "0 В (покой)"}


def direction_short(direction: str) -> str:
    """Подпись направления — ДАННЫЕ таблицы DIRECTION_TABLE (v1.6.0).

    Направление вне таблицы помечается по месту (_OUT_OF_TABLE_DIRECTION_
    LABELS), а не молчит и не угадывается: таблица называет незнакомца
    именем, а не прячет его. Используется GUI и журналами вместо
    inline-условий «прямой if forward else обратный»."""
    rule = DIRECTION_TABLE.get(direction)
    if rule is not None:
        return rule.short
    return _OUT_OF_TABLE_DIRECTION_LABELS.get(direction, direction)


@dataclass(frozen=True)
class BranchProtection:
    """Защита ветви: границы ИСПОЛНЯЕМОЙ рампы (с выносом) и предел системы.

    Присоединяется к каждой ветви плана: исполнитель не обязан знать, где
    предел ±200 В (METHOD §12), — план несёт защиту с собой."""
    vLow_V: float          # физическая нижняя граница рампы (с выносом)
    vHigh_V: float          # физическая верхняя граница
    guardSteps: int        # вынос защитных шагов за отчётный участок
    systemLimit_V: float   # предел системы по напряжению (±200 В)


@dataclass(frozen=True)
class Branch:
    """Ветвь плана — типизированная запись, не словарь.

    injected — ветвь добавлена ЗАЩИТОЙ (разворот рампы после срабатывания
    детектора): начинается от точки срабатывания, reversalFrom — метка
    шага срабатывания (провенанс)."""
    cycle: int
    direction: str
    fromV: float
    toV: float
    injected: bool = False
    reversalFrom: Optional[ReversalMark] = None
    protection: Optional[BranchProtection] = None


@dataclass
class BranchPlan:
    """План ветвей с защитой: якоря рампы + записи ветвей.

    anchors — якоря (ANCHOR_NAMES → напряжения): ramp_entry/ramp_exit —
    физические концы прямого хода. План ИЗМЕНЯЕМ: amend_reversal снимает
    остаток и добавляет обратную ветвь от точки срабатывания защиты."""
    anchors: Dict[str, float]
    branches: List[Branch]

    def rule(self, branch: Branch) -> DirectionRule:
        """Правило таблицы для ветви; неизвестное направление — отказ по имени."""
        try:
            return DIRECTION_TABLE[branch.direction]
        except KeyError:
            raise Refusal("план ветвей", f"ветвь {branch!r}", branch.direction,
                          hint=f"направление вне таблицы DIRECTION_TABLE "
                               f"({', '.join(DIRECTION_NAMES)})") from None


def build_branch_plan(cfg: MeasurementConfig, ramp_plan: RampPlan) -> BranchPlan:
    """Собрать план ветвей С ЗАЩИТОЙ по таблице направлений — НЕ по ветвлениям.

    Якоря рампы: физические концы прямого хода (вынос guardSteps шагов за
    [V_нач, V_кон]); направление прямого хода — знак V_кон − V_нач. Для
    каждого цикла × направления берётся ПРАВИЛО ТАБЛИЦЫ: ветвь идёт от
    якоря entry к якорю exit — ни одного тернарника по направлению."""
    v_step = ramp_plan.vStepUsed_V
    g = ramp_plan.guardSteps
    t_fwd = 1.0 if cfg.vEnd_V >= cfg.vStart_V else -1.0
    anchors = {
        "ramp_entry": cfg.vStart_V - g * v_step * t_fwd,
        "ramp_exit": cfg.vEnd_V + g * v_step * t_fwd,
    }
    protection = BranchProtection(
        vLow_V=ramp_plan.physicalLow_V, vHigh_V=ramp_plan.physicalHigh_V,
        guardSteps=g, systemLimit_V=SYSTEM_V_LIMIT_V)
    branches = [Branch(cycle=cycle, direction=rule.direction,
                       fromV=anchors[rule.entry], toV=anchors[rule.exit],
                       protection=protection)
                for cycle in range(1, cfg.cycles + 1)
                for rule in (DIRECTION_TABLE[d] for d in cfg.directions)]
    if not branches:                      # защита от пустого плана (directions пуст)
        branches = [Branch(1, "forward", anchors["ramp_entry"],
                           anchors["ramp_exit"], protection=protection)]
    return BranchPlan(anchors=anchors, branches=branches)


def amend_reversal(plan: BranchPlan, bi: int, trigger_step: int,
                   trigger_v: float) -> Branch:
    """ПОПРАВКА ПЛАНА защитой: ОДНОКРАТНЫЙ разворот рампы по правилу таблицы.

    Остальной план снимается; добавляется обратная ветвь ОТ точки
    срабатывания ДО безопасного конца — якоря входа обратного правила
    (DIRECTION_TABLE[opposite].exit). Блокировка не используется: она либо
    сорвёт измерение без результата, либо оставит DUT под опасным смещением
    (SMU держит последнюю точку) — разворот возвращает смещение и сохраняет
    результат. Возвращает добавленную ветвь."""
    branch = plan.branches[bi]
    rule = plan.rule(branch)                    # правило ветви, где сработала защита
    back = DIRECTION_TABLE[rule.opposite]       # обратное движение — из таблицы
    del plan.branches[bi + 1:]                  # остаток плана снимается
    amended = Branch(
        cycle=branch.cycle, direction=back.direction,
        fromV=trigger_v, toV=plan.anchors[back.exit],
        injected=True, reversalFrom=ReversalMark(step=trigger_step, v_V=trigger_v),
        protection=branch.protection)
    plan.branches.append(amended)
    return amended


def branch_plan_self_check(plan: Optional[BranchPlan] = None) -> List[str]:
    """Самопроверка таблицы направлений и плана ветвей — ВСТРЕЧНЫМИ дорогами.

    `[вычислено здесь]` ТАБЛИЦА: (1) противоположность симметрична и
    неравна себе (forward↔reverse замкнуты); (2) якоря входа/выхода — из
    ANCHOR_NAMES и различны (ветвь — движение, не точка); (3) метки и
    подписи уникальны (путаница серий в GUI); (4) ЦВЕТА — встречная
    сверка с константами GUI (COLOR_OK/COLOR_WARN/COLOR_REV): две
    декларации одних и тех же цветов обязаны сойтись. ПЛАН (когда дан):
    (5) якоря полны (оба имени); (6) каждая ветвь называет направление из
    таблицы; (7) границы: |fromV|, |toV| не выходят за предел системы
    (±systemLimit_V — защита при ветви); (8) НЕПРЕРЫВНОСТЬ рампы: выход
    ветви = вход следующей (не-инъектированной) — рампа физически
    непрерывна; инъекция защиты — единственное законное разрывное начало;
    (9) ПОЛНОТА: не-инъектированные ветви покрывают циклы без пропусков,
    и в каждом цикле — одно и то же множество направлений.
    Возвращает список находок; исключений не бросает."""
    out: List[str] = []
    # (1) противоположность
    for name, rule in DIRECTION_TABLE.items():
        if rule.direction != name:
            out.append(f"ключ {name!r} ≠ имени правила {rule.direction!r}")
        if rule.opposite not in DIRECTION_TABLE:
            out.append(f"правило {name}: противоположность {rule.opposite!r} вне таблицы")
        elif DIRECTION_TABLE[rule.opposite].opposite != name:
            out.append(f"противоположность не симметрична: {name} → {rule.opposite} "
                       f"→ {DIRECTION_TABLE[rule.opposite].opposite}")
        if rule.opposite == name:
            out.append(f"правило {name} противоположно себе")
    # (2) якоря
    for name, rule in DIRECTION_TABLE.items():
        for anchor in (rule.entry, rule.exit):
            if anchor not in ANCHOR_NAMES:
                out.append(f"правило {name}: якорь {anchor!r} вне {ANCHOR_NAMES}")
        if rule.entry == rule.exit:
            out.append(f"правило {name}: вход = выход — ветвь не движение")
    # (3) метки
    labels = [r.label for r in DIRECTION_TABLE.values()]
    if len(set(labels)) != len(labels):
        out.append(f"метки направлений не уникальны: {labels}")
    shorts = [r.short for r in DIRECTION_TABLE.values()]
    if len(set(shorts)) != len(shorts):
        out.append(f"подписи направлений не уникальны: {shorts}")
    # (4) цвета — встречная сверка с константами GUI (другая декларация)
    try:
        want_cv = {"forward": COLOR_OK, "reverse": COLOR_REV}
        want_hf = {"forward": COLOR_OK, "reverse": COLOR_WARN}
        for name, rule in DIRECTION_TABLE.items():
            if rule.colorCv != want_cv.get(name):
                out.append(f"цвет C-V {name}: {rule.colorCv} ≠ константе GUI "
                           f"{want_cv.get(name)} — две декларации разошлись")
            if rule.colorHf != want_hf.get(name):
                out.append(f"цвет ВЧ {name}: {rule.colorHf} ≠ константе GUI "
                           f"{want_hf.get(name)} — две декларации разошлись")
    except NameError:
        out.append("константы цветов GUI не определены — сверка невозможна")
    if plan is None:
        return out
    # (5) якоря плана
    for anchor in ANCHOR_NAMES:
        if anchor not in plan.anchors:
            out.append(f"якорь {anchor!r} отсутствует в плане")
    if not plan.branches:
        out.append("план ветвей пуст")
        return out
    # (6) направления из таблицы
    for b in plan.branches:
        if b.direction not in DIRECTION_TABLE:
            out.append(f"ветвь (цикл {b.cycle}) называет направление "
                       f"{b.direction!r} вне таблицы")
    # (7) границы с защитой
    for b in plan.branches:
        prot = b.protection
        if prot is None:
            out.append(f"ветвь (цикл {b.cycle}, {b.direction}) без защиты "
                       "(BranchProtection)")
            continue
        for v_name, v in (("fromV", b.fromV), ("toV", b.toV)):
            if abs(v) > prot.systemLimit_V + 1e-9:
                out.append(f"ветвь (цикл {b.cycle}, {b.direction}) {v_name}={v} "
                           f"за пределом системы ±{prot.systemLimit_V}")
            if not (prot.vLow_V - 1e-9 <= v <= prot.vHigh_V + 1e-9):
                out.append(f"ветвь (цикл {b.cycle}, {b.direction}) {v_name}={v} "
                           f"вне физической рампы [{prot.vLow_V}, {prot.vHigh_V}]")
        if b.injected and b.reversalFrom is None:
            out.append(f"инъектированная ветвь (цикл {b.cycle}) без метки разворота")
        if not b.injected and b.reversalFrom is not None:
            out.append(f"обычная ветвь (цикл {b.cycle}) несёт метку разворота")
    # (8) непрерывность рампы (инъекция защиты — единственный разрыв:
    # точка срабатывания лежит НА пути ветви, где сработала защита)
    for b1, b2 in zip(plan.branches, plan.branches[1:]):
        if b2.injected:
            lo, hi = sorted((b1.fromV, b1.toV))
            if not (lo - 1e-9 <= b2.fromV <= hi + 1e-9):
                out.append(f"инъекция после ветви цикла {b1.cycle} начинается "
                           f"вне пути сработавшей защиты: {b2.fromV} не в [{lo}, {hi}]")
            continue
        if abs(b1.toV - b2.fromV) > 1e-9:
            out.append(f"разрыв рампы: ветвь цикла {b1.cycle} ({b1.direction}) "
                       f"кончается в {b1.toV}, следующая ({b2.direction}) "
                       f"начинается в {b2.fromV}")
    # (9) полнота покрытия циклов
    natural = [b for b in plan.branches if not b.injected]
    cycles = sorted({b.cycle for b in natural})
    if cycles != list(range(1, len(cycles) + 1)):
        out.append(f"циклы не-инъектированных ветвей с пропусками: {cycles}")
    if cycles:
        first_dirs = {b.direction for b in natural if b.cycle == cycles[0]}
        for c in cycles[1:]:
            dirs = {b.direction for b in natural if b.cycle == c}
            if dirs != first_dirs:
                out.append(f"цикл {c}: направления {sorted(dirs)} ≠ первому "
                           f"циклу {sorted(first_dirs)}")
    return out




# ============================== Модель SMU (порт smu.ts) ==============================

# Измерительные диапазоны тока B2900B/BL (А) — User's Guide, табл. 2-7.
# B2910BL: доступны все, включая 10 нА (разрешение 10 фА) и 100 нА (100 фА).
CURRENT_RANGES = [10e-9, 100e-9, 1e-6, 10e-6, 100e-6, 1e-3, 10e-3, 100e-3]

# Разрешение измерения по диапазонам (А) — User's Guide, табл. 2-7.
CURRENT_RANGE_RESOLUTIONS: Dict[float, float] = {
    10e-9: 10e-15,   # 10 фА — младший диапазон B2910BL
    100e-9: 100e-15,
    1e-6: 1e-12,
    10e-6: 10e-12,
    100e-6: 100e-12,
    1e-3: 1e-9,
    10e-3: 10e-9,
    100e-3: 100e-9,
}

SMU_V_MAX = 210.0  # B2910BL: ±210 В (User's Guide, табл. 2-1/2-3)


def aperture_from_config(cfg: MeasurementConfig) -> float:
    """Длительность апертуры (с) из паспорта программы (§5).

    speedMode: short = 0.01 PLC, medium = 0.1 PLC, normal/auto = 1 PLC,
    long = 10 PLC, manual: nplc/lineFreq либо aperture_s."""
    if cfg.speedMode == "short":
        return 0.01 / cfg.lineFreq_Hz
    if cfg.speedMode == "medium":
        return 0.1 / cfg.lineFreq_Hz
    if cfg.speedMode in ("normal", "auto"):
        return 1.0 / cfg.lineFreq_Hz
    if cfg.speedMode == "long":
        return 10.0 / cfg.lineFreq_Hz
    if cfg.speedMode == "manual":
        if cfg.apertureMode == "nplc":
            if not (cfg.lineFreq_Hz > 0):
                raise ValueError("Некорректная частота сети (lineFreq_Hz должна быть > 0)")
            return cfg.nplc / cfg.lineFreq_Hz
        return cfg.aperture_s
    raise ValueError(f"Неизвестный speedMode: {cfg.speedMode}")


def aperture_times(cfg: MeasurementConfig) -> Tuple[List[float], List[float]]:
    """Границы окон [a_j, b_j] от триггера перехода (§5, §6).

    Протокол B: a_j = (j−1)·trigInterval + acqDelay; b_j = a_j + aperture.
    Протокол A: одна апертура a_1 = acqDelay."""
    aperture = aperture_from_config(cfg)
    if not (aperture > 0) or not math.isfinite(aperture):
        raise ValueError(f"Некорректная длительность апертуры: {aperture} с")
    if cfg.protocol == "kuhn_staircase":
        return [cfg.acqDelay_s], [cfg.acqDelay_s + aperture]
    if cfg.trigCount < 1:
        raise ValueError("trigCount должен быть ≥ 1")
    if aperture > cfg.trigInterval_s:
        raise ValueError(
            f"Длительность апертуры ({aperture:.6g} с) превышает период триггера "
            f"({cfg.trigInterval_s:.6g} с): уменьшите апертуру или увеличьте интервал")
    a: List[float] = []
    b: List[float] = []
    for j in range(1, cfg.trigCount + 1):
        aj = (j - 1) * cfg.trigInterval_s + cfg.acqDelay_s
        a.append(aj)
        b.append(aj + aperture)
    return a, b


def pick_range(i_abs: float, cfg: MeasurementConfig) -> Tuple[float, bool]:
    """Выбор диапазона измерения тока по |I|.

    fixed: диапазон iRange_A; перегрузка — |iAbs| > 1.05·range.
    auto: наименьший диапазон ≥ |iAbs|/1.05."""
    if cfg.iRangeMode == "fixed":
        return cfg.iRange_A, i_abs > 1.05 * cfg.iRange_A
    rng = CURRENT_RANGES[-1]
    for r in CURRENT_RANGES:
        if r >= i_abs / 1.05:
            rng = r
            break
    return rng, i_abs > 1.05 * rng


def smu_noise_config(cfg: MeasurementConfig) -> Tuple[Callable[[float], float], float]:
    """Шумовая модель SMU (офлайн-режим): uI(i) = uIOffset_A + uIGainRel·|i|."""
    return (lambda i_abs: cfg.uIOffset_A + cfg.uIGainRel * abs(i_abs)), cfg.iOffset_A


# ============================== Физическая модель DUT (порт model.ts) ==============================

def _softplus(z: float) -> float:
    return z + math.log1p(math.exp(-z)) if z > 0 else math.log1p(math.exp(z))


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-z))


def fast_charge(v: float, dut: DutModel) -> float:
    """Q_fast(V): быстрый заряд ветви. linear/ref_*: c0·v;
    mos_demo: cMin·V − (cOx − cMin)·width·softplus((vfb − V)/width) + const."""
    if dut.kind != "mos_demo":
        return dut.c0_F * v
    w = dut.width_V
    z = (dut.vfb_V - v) / w
    return dut.cMin_F * v - (dut.cOx_F - dut.cMin_F) * w * _softplus(z)


def fast_capacitance(v: float, dut: DutModel) -> float:
    """C_fast(V) = dQ_fast/dV; mos_demo: cMin + (cOx − cMin)·sigmoid((vfb−v)/width)."""
    if dut.kind != "mos_demo":
        return dut.c0_F
    z = (dut.vfb_V - v) / dut.width_V
    return dut.cMin_F + (dut.cOx_F - dut.cMin_F) * _sigmoid(z)


def equilibrium_charge(v: float, dut: DutModel) -> float:
    """Q_eq(V) = Q_fast(V) + Σ c_m·V. Методика §3: C_qs = dQ_eq/dV."""
    q = fast_charge(v, dut)
    for br in dut.branches:
        q += br.c_F * v
    return q


# U_fast для mos_demo: кумулятивная трапеция по сетке (кэш на объекте dut).
_UFAST_POINTS = 20000


def _build_ufast_grid(dut: DutModel, half_width: float) -> Tuple[float, List[float]]:
    h = (2 * half_width) / _UFAST_POINTS
    cum = [0.0] * (_UFAST_POINTS + 1)
    prev = -half_width * fast_capacitance(-half_width, dut)
    for i in range(1, _UFAST_POINTS + 1):
        x = -half_width + i * h
        f = x * fast_capacitance(x, dut)
        cum[i] = cum[i - 1] + ((prev + f) / 2) * h
        prev = f
    return half_width, cum


def _ufast_interp(entry: Tuple[float, List[float]], v: float) -> float:
    half_width, cum = entry
    h = (2 * half_width) / _UFAST_POINTS
    pos = (v + half_width) / h
    i = max(0, min(_UFAST_POINTS - 1, int(math.floor(pos))))
    frac = pos - i
    return cum[i] + (cum[i + 1] - cum[i]) * frac


def fast_stored_energy(v: float, dut: DutModel) -> float:
    """Запасённая энергия быстрой ветви: ½·c0·v² (линейные) или Ufast(v) (mos_demo)."""
    if dut.kind != "mos_demo":
        return 0.5 * dut.c0_F * v * v
    entry = getattr(dut, "_ufast_cache", None)
    if entry is None or abs(v) > entry[0]:
        entry = _build_ufast_grid(dut, abs(v) + 1)
        dut._ufast_cache = entry  # type: ignore[attr-defined]
    return _ufast_interp(entry, v) - _ufast_interp(entry, 0.0)


# ============================== Мягкий пробой (ДЕМО защиты Е7-12) ==============================


def breakdown_current(v: float, dut: DutModel) -> float:
    """Ток мягкого пробоя: i_bd(V) = bdG_S·exp((V − bdStart_V)/bdWidth_V).
    bdStart_V ≤ 0 или bdG_S ≤ 0 — пробоя нет (штатные пресеты). Экспоненциальное
    начало — нелинейный рост утечки, который обязан ловить детектор защиты
    (2-я/3-я производная I(V)) ДО того как DUT реально ушёл в пробой."""
    if not (dut.bdG_S > 0) or not (dut.bdStart_V > 0) or not (dut.bdWidth_V > 0):
        return 0.0
    e = (v - dut.bdStart_V) / dut.bdWidth_V
    if e < -60:
        return 0.0            # глубоко ниже начала — вклад ничтожен
    if e > 500:
        return dut.bdG_S * math.exp(500)  # защита от переполнения
    return dut.bdG_S * math.exp(e)


def leak_current(v: float, dut: DutModel) -> float:
    """Полный ток утечки: G·V + i_bd(V)."""
    return dut.g_S * v + breakdown_current(v, dut)


def _breakdown_segment(v0: float, s: float, d: float,
                       dut: DutModel) -> Tuple[float, float]:
    """Заряд и работа тока пробоя на ЛИНЕЙНОМ сегменте v(t) = v0 + s·t,
    t ∈ [0, d] — ТОЧНЫЕ замкнутые формы (∫ G_bd·e^{(v−Vbd)/w} dt и
    ∫ G_bd·v·e^{(v−Vbd)/w} dt):
      Q_bd = (w/s)·G_bd·(e^{(v1−Vbd)/w} − e^{(v0−Vbd)/w})   [s→0: G_bd·e^{(v0−Vbd)/w}·d]
      W_bd = G_bd·e^{(v0−Vbd)/w}·(v0·(e^{kd}−1)/k + s·(e^{kd}(kd−1)+1)/k²), k = s/w
             [k→0: G_bd·e^{…}·(v0·d + s·d²/2)]
    """
    if not (dut.bdG_S > 0) or not (dut.bdStart_V > 0) or not (dut.bdWidth_V > 0):
        return 0.0, 0.0
    w = dut.bdWidth_V

    def clip(x: float) -> float:
        return min(max(x, -60.0), 500.0)

    e0 = math.exp(clip((v0 - dut.bdStart_V) / w))
    v1 = v0 + s * d
    e1 = math.exp(clip((v1 - dut.bdStart_V) / w))
    g = dut.bdG_S
    # Заряд: (w/s)·g·(e1 − e0); s→0 — предел g·e0·d.
    if abs(s) > 1e-15:
        q = (w / s) * g * (e1 - e0)
        if not math.isfinite(q):
            q = 0.0
    else:
        q = g * e0 * d
    # Работа: g·e0·(v0·(e^{kd}−1)/k + s·(e^{kd}(kd−1)+1)/k²), k = s/w; k→0 — g·e0·(v0·d + s·d²/2)
    k = s / w
    kd = k * d
    if abs(kd) < 1e-9:
        wd = v0 * d + (s * d * d) / 2
    else:
        ekd = math.exp(min(kd, 500.0))
        wd = (v0 * (ekd - 1)) / k + (s * (ekd * (kd - 1) + 1)) / (k * k)
        if not math.isfinite(wd):
            wd = 0.0
    return q, g * e0 * wd


@dataclass
class ModelState:
    x: List[float] = field(default_factory=list)  # напряжения на C_m релаксационных ветвей


@dataclass
class VoltKnot:
    t: float
    v: float


@dataclass
class SegmentResult:
    xNew: List[float]
    qFast: float
    qBranch: List[float]
    qLeak: float
    wPort: float
    dissipated: float
    dU: float


def propagate_segment(state: ModelState, v0: float, s: float, d: float,
                      dut: DutModel) -> SegmentResult:
    """Точное распространение состояния по ЛИНЕЙНОМУ сегменту v(t) = v0 + s·t,
    t ∈ [0, d] (порт physical_observer.py, trajectory). Все интегралы точные."""
    v1 = v0 + s * d
    n = len(dut.branches)

    v_integral = v0 * d + (s * d * d) / 2
    v2_integral = v0 * v0 * d + v0 * s * d * d + (s * s * d * d * d) / 3
    leak_work = dut.g_S * v2_integral
    leak_charge = dut.g_S * v_integral
    # Мягкий пробой — точные замкнутые формы заряда и работы на сегменте.
    bd_q, bd_w = _breakdown_segment(v0, s, d, dut)
    leak_charge += bd_q
    leak_work_total = leak_work + bd_w

    x_new: List[float] = [0.0] * n
    q_branch: List[float] = [0.0] * n
    branch_work_sum = 0.0
    branch_loss_sum = 0.0
    branch_du = 0.0

    for m in range(n):
        C = dut.branches[m].c_F
        tau = dut.branches[m].tau_s
        x = state.x[m] if m < len(state.x) else 0.0
        z = d / tau
        e = math.exp(-z)
        one = -math.expm1(-z)
        A = (v0 - x) / tau - s
        x2 = x + s * d + A * tau * one
        if z > 1e-3:
            moment = tau * tau * (one - z * e)
        else:
            z2 = z * z
            z3 = z2 * z
            z4 = z3 * z
            z5 = z4 * z
            z6 = z5 * z
            moment = tau * tau * (z2 / 2 - z3 / 3 + z4 / 8 - z5 / 30 + z6 / 144)
        branch_work = C * (s * v_integral + A * (v0 * tau * one + s * moment))
        branch_loss = C * tau * (s * s * d + 2 * s * A * tau * one +
                                 (A * A * tau * -math.expm1(-2 * z)) / 2)
        x_new[m] = x2
        q_branch[m] = C * (x2 - x)
        branch_work_sum += branch_work
        branch_loss_sum += branch_loss
        branch_du += 0.5 * C * (x2 * x2 - x * x)

    u0 = fast_stored_energy(v0, dut)
    u1 = fast_stored_energy(v1, dut)
    q_fast = fast_charge(v1, dut) - fast_charge(v0, dut)

    return SegmentResult(
        xNew=x_new, qFast=q_fast, qBranch=q_branch, qLeak=leak_charge,
        wPort=u1 - u0 + leak_work_total + branch_work_sum,
        dissipated=leak_work_total + branch_loss_sum,
        dU=u1 - u0 + branch_du,
    )


def settle_state(v: float, dut: DutModel) -> ModelState:
    """Полностью релаксированное состояние при напряжении v: x_m = v."""
    return ModelState([v for _ in dut.branches])


def relax_state(state: ModelState, v_hold: float, duration: float, dut: DutModel) -> ModelState:
    """Аналитическая релаксация при постоянном vHold за время duration:
    x_m' = vHold + (x_m − vHold)·e^(−duration/tau_m)."""
    xs: List[float] = []
    for m, br in enumerate(dut.branches):
        x = state.x[m] if m < len(state.x) else v_hold
        if duration <= 0:
            xs.append(x)
        else:
            xs.append(v_hold + (x - v_hold) * math.exp(-duration / br.tau_s))
    return ModelState(xs)


def didt_at(state: ModelState, v: float, dut: DutModel) -> float:
    """|dI/dt| при постоянном v: Σ_m C_m·|v − x_m|/tau_m²."""
    total = 0.0
    for m, br in enumerate(dut.branches):
        x = state.x[m] if m < len(state.x) else v
        total += (br.c_F * abs(v - x)) / (br.tau_s * br.tau_s)
    return total


@dataclass
class WalkRange:
    l: float
    r: float
    qFast: float = 0.0
    qBranch: List[float] = field(default_factory=list)
    qLeak: float = 0.0


@dataclass
class ProfileWalk:
    stateEnd: ModelState
    wPort: float
    dissipated: float
    dU: float
    residual: float  # wPort − dissipated − dU (контроль баланса §10)
    qFast: float
    qBranch: List[float]
    qLeak: float


def walk_profile(knots: List[VoltKnot], state0: ModelState, ranges: List[WalkRange],
                 dut: DutModel) -> ProfileWalk:
    """Один проход по кусочно-линейному профилю: точное распространение состояния
    через ВСЕ сегменты (включая пропуски наблюдения) с накоплением зарядов
    в заданные диапазоны [l, r]. Границы диапазонов — узлы профиля."""
    state = ModelState(list(state0.x))
    w_port = 0.0
    dissipated = 0.0
    d_u = 0.0
    q_leak = 0.0

    for k in range(len(knots) - 1):
        t0 = knots[k].t
        t1 = knots[k + 1].t
        d = t1 - t0
        if d <= 0:
            continue
        v0 = knots[k].v
        s = (knots[k + 1].v - v0) / d
        res = propagate_segment(state, v0, s, d, dut)
        state = ModelState(res.xNew)
        w_port += res.wPort
        dissipated += res.dissipated
        d_u += res.dU
        q_leak += res.qLeak
        mid = (t0 + t1) / 2
        for rg in ranges:
            if rg.l <= mid <= rg.r:
                rg.qFast += res.qFast
                for m in range(len(res.qBranch)):
                    if m >= len(rg.qBranch):
                        rg.qBranch.extend([0.0] * (m + 1 - len(rg.qBranch)))
                    rg.qBranch[m] += res.qBranch[m]
                rg.qLeak += res.qLeak
                break

    q_branch_total = [0.0] * len(dut.branches)
    for m, br in enumerate(dut.branches):
        x0 = state0.x[m] if m < len(state0.x) else 0.0
        x1 = state.x[m] if m < len(state.x) else 0.0
        q_branch_total[m] = br.c_F * (x1 - x0)
    q_fast_total = (fast_charge(knots[-1].v, dut) - fast_charge(knots[0].v, dut)
                    if knots else 0.0)

    return ProfileWalk(state, w_port, dissipated, d_u,
                       w_port - dissipated - d_u, q_fast_total, q_branch_total, q_leak)


@dataclass
class WindowChargeResult:
    iAvg: float
    qFast: float
    qBranch: List[float]
    qLeak: float
    stateAtB: ModelState


def window_charge(knots: List[VoltKnot], t_start_state: ModelState, a: float, b: float,
                  dut: DutModel) -> WindowChargeResult:
    """Истинный заряд окна [a, b]: состояние непрерывно переносится от knots[0].t до b."""
    if len(knots) < 2:
        raise ValueError("windowCharge: профиль напряжения должен содержать минимум 2 узла")
    t_first = knots[0].t
    t_last = knots[-1].t
    if not (a >= t_first) or not (b <= t_last) or not (b > a):
        raise ValueError(f"windowCharge: окно [{a}, {b}] вне профиля [{t_first}, {t_last}] или пусто")

    state = ModelState(list(t_start_state.x))
    q_fast = 0.0
    q_branch = [0.0] * len(dut.branches)
    q_leak = 0.0

    for k in range(len(knots) - 1):
        t0 = knots[k].t
        t1 = knots[k + 1].t
        d = t1 - t0
        if d <= 0:
            continue
        if t0 >= b:
            break
        v0k = knots[k].v
        s = (knots[k + 1].v - v0k) / d

        pre_end = min(t1, a)
        if pre_end > t0:
            res = propagate_segment(state, v0k, s, pre_end - t0, dut)
            state = ModelState(res.xNew)

        l = max(t0, a)
        r = min(t1, b)
        if r > l:
            v0sub = v0k + s * (l - t0)
            res = propagate_segment(state, v0sub, s, r - l, dut)
            q_fast += res.qFast
            for m in range(len(res.qBranch)):
                q_branch[m] += res.qBranch[m]
            q_leak += res.qLeak
            state = ModelState(res.xNew)
        if b <= t1:
            break

    total = q_fast + q_leak + sum(q_branch)
    return WindowChargeResult(total / (b - a), q_fast, q_branch, q_leak, state)

# ============================== Е7-12: протокол и физика ВЧ (METHOD.pdf) ==============================
# Коды табл. 5/6 ТО 2.724.011 (из E712_GUI_v1_5_0.py; только режим CG).
E712_MODE_CG = 0x03          # ёмкость, параллельная схема (C‖G)
E712_LEVEL_CODES = {"x1": 0x14, "x0.1": 0x10}       # уровень тест-сигнала
E712_RANGE_CODES = {"AUTO": 0x20, 1: 0x2E, 2: 0x2D, 3: 0x2C, 4: 0x2B, 5: 0x2A}
#: Допустимые пределы как КЛЮЧИ кодов прибора — встречная декларация для
#: строки валидации «e712Range» (сверяются самопроверкой таблицы).
E712_RANGE_KEYS = frozenset(E712_RANGE_CODES)
E712_OUT_PC = 0x38           # вывод РС — Cp (ОЗУ Мс15)
E712_OUT_AC = 0x30           # вывод АС — Gp (ОЗУ Мс16)
USB_GPIB_V2_VID = 0x03EB     # адаптер UsbGpib V2 (xyphro)
USB_GPIB_V2_PID = 0x2065
# Байты смещения Е7-12 (0x48/0x40 — вид U/I; 0x5x/0x6x/0x7x — разряды) — ЗАПРЕЩЕНЫ:
# смещение от Е7-12 никогда не используется (METHOD §2), блокируются драйвером.
E712_FORBIDDEN_BYTES = frozenset(
    [0x48, 0x40]
    + [0x50 + d for d in range(10)]
    + [0x60 + d for d in range(10)]
    + [0x70 + d for d in range(4)])


def e712_allowed_bytes() -> set:
    """Белый список байтов ДАННЫХ для режима CG (без байтов смещения)."""
    return ({E712_MODE_CG} | set(E712_LEVEL_CODES.values())
            | set(E712_RANGE_CODES.values()) | {E712_OUT_PC, E712_OUT_AC})


def validate_e712(e712: E712Config) -> None:
    """Валидация паспорта Е7-12 — ПРОГОН ПО ТАБЛИЦЕ (область e712).

    Сообщения прежние; ни одного ветвления по полям — только таблица."""
    if e712 is None:
        raise ValueError("Некорректный паспорт Е7-12")
    table_validate(e712, ("e712",))


def hf_admittance(dut: DutModel, v_d: float, omega: float) -> Tuple[float, float, float]:
    """Малосигнальный адмитанс модели DUT на частоте omega в точке v_d:

      Y(omega) = G + j*omega*C_fast(v_d) + Sum_m j*omega*C_m/(1 + j*omega*tau_m)

    точный линейный анализ цепи (Cp — параллельный эквивалент, §9).
    G включает малосигнальную проводимость мягкого пробоя (ДЕМО защиты):
    d(i_bd)/dV = i_bd/bdWidth_V.
    Сопротивление 20 кОм в DC-ветви в тракт 1 МГц НЕ входит (METHOD §2).
    Возвращает (g_S, b_S, cP_F): B > 0 для ёмкости, Cp = B/omega.
    """
    g_small = dut.g_S + (breakdown_current(v_d, dut) / dut.bdWidth_V
                         if (dut.bdG_S > 0 and dut.bdStart_V > 0 and dut.bdWidth_V > 0)
                         else 0.0)
    re_y = g_small
    im_y = omega * fast_capacitance(v_d, dut)
    for br in dut.branches:
        w_tau = omega * br.tau_s
        denom = 1.0 + w_tau * w_tau
        re_y += (w_tau * w_tau * br.c_F) / denom / br.tau_s  # -> C/tau при w*tau >> 1
        im_y += (omega * br.c_F) / denom
    return re_y, im_y, im_y / omega


def bias_endpoint(dut: DutModel, x: Sequence[float], v_source: float,
                  r_bias: float) -> Tuple[float, float, float]:
    """Установившаяся рабочая точка DUT при источнике v_source через R
    (METHOD §2, §11):

      i_bias = G·v_d + i_bd(v_d) + Sum_m C_m*(v_d − x_m)/tau_m
      (ёмкости в установившемся режиме не проводят: DC-ток дают только
      утечка — в т.ч. мягкий пробой — и недорелаксировавшие ветви)
      v_d = v_source − R·i_bias

    Линейно по v_d без i_bd → прямое решение; член мягкого пробоя i_bd(v_d) —
    неподвижная точка (сжимающее отображение: R·(di_bd/dV) ≪ 1+R·k),
    12 итераций. Возвращает (v_source, i_bias, v_dut).
    """
    k = dut.g_S
    s = 0.0
    for m, br in enumerate(dut.branches):
        xm = x[m] if m < len(x) else v_source
        k += br.c_F / br.tau_s
        s -= br.c_F * xm / br.tau_s
    # v_d·(1 + R·k) = v_source − R·(s + i_bd(v_d)) — итерации по i_bd
    denom = 1.0 + r_bias * k
    v_d = (v_source - r_bias * s) / denom
    for _it in range(12):
        i_bd = breakdown_current(v_d, dut)
        v_next = (v_source - r_bias * (s + i_bd)) / denom
        if abs(v_next - v_d) < 1e-15 * (1 + abs(v_d)):
            v_d = v_next
            break
        v_d = v_next
    return v_source, k * v_d + s + breakdown_current(v_d, dut), v_d


def quantize5(value: float) -> float:
    """Квантование показания Е7-12: мантисса 5 цифр x 10^порядок
    (формат «[±]N.NNNN E [±]NN[ед.]», E712_GUI_v1_5_0.py: decode_measurement)."""
    if not math.isfinite(value) or value == 0:
        return value
    a = abs(value)
    exp10 = math.floor(math.log10(a))
    scale = 10.0 ** (exp10 - 4)
    mantissa = round(a / scale)
    q = mantissa * scale
    if mantissa >= 100000:
        q = 10.0 ** (exp10 + 1)
    return -q if value < 0 else q


def aperture_suppression(aperture_s: float, freq_hz: float = E712_FREQUENCY_HZ) -> float:
    """Подавление несущей прямоугольной апертурой (METHOD §8): |sin(pi*f*T)/(pi*f*T)|."""
    x_ = math.pi * freq_hz * aperture_s
    if abs(x_) < 1e-12:
        return 1.0
    return abs(math.sin(x_) / x_)


# ============================== Таблица типов измерения ==============================
# ============================== (v1.6.0: 4 разновидности на двух приборах) ============
#
# Тип измерения — НЕ ветвление в коде, а СТРОКА ТАБЛИЦЫ. Раньше «ВЧ опция»
# была чекбоксом в недрах секции измерения, а конфигурация подключения
# Е7-12 (СОБСТВЕННЫЙ VISA-ресурс + КОП-адрес) пряталась в её паспорте —
# подключение Е7-12 вообще не имело кнопки. Теперь:
#   * конфигурации VISA ОБОИХ приборов — РЯДОМ (панель «Приборы и тип
#     измерения»: слева B2910BL, справа Е7-12, у каждого «Подключить»);
#   * тип измерения задаётся ТАМ ЖЕ — 4 разновидности на двух приборах;
#   * движок, валидация запуска, подписи кнопок, видимость секции ВЧ —
#     ПРОГОН ПО ТАБЛИЦЕ (движок не ветвится по типам сам: он читает
#     smu/e712/qs/hf/smu_bias правила строки).
# Таблица самопроверяется (measurement_type_self_check): 1 МГц принадлежит
# только Е7-12, QS-ток измеряет только B2910BL, развёртку ведёт только
# SMU, тип без Е7-12 ровно один (иначе исчезает различие типов) — таблица
# находит ошибки и в себе, и в программе под её управлением.
#
# 1 МГц — НЕОТКЛЮЧАЕМЫЙ АППАРАТНЫЙ ГЕНЕРАТОР Е7-12: программного выключения
# несущей не существует; «отключение 1 МГц» — это отключение ПИТАНИЯ Е7-12,
# явное и руками (сетевой выключатель). Отсюда семантика строк: тип без
# Е7-12 (qs) — прибор ОБЕСТОЧЕН вручную (несущей физически нет); типы с
# Е7-12 — прибор под питанием, несущая есть ВСЕГДА (и работает нойзшейпинг
# квазистатической методики либо ВЧ-измерение как есть).


@dataclass(frozen=True)
class MeasurementTypeRule:
    """Правило типа измерения — строка таблицы типов, не код (v1.6.0).

    Роли приборов: smu — B2910BL участвует; e712 — Е7-12 участвует (под
    питанием, несущая 1 МГц есть); роли измерения: qs — квазистатическое
    измерение тока (апертуры, протокол A/B, анализ); hf — ВЧ-измерение
    Е7-12 (CG, 1 МГц, нойзшейпинг или самостоятельное); smu_bias — B2910BL
    ведёт развёртку смещения. hwReady — аппаратный путь реализован (для
    режима «Прибор»: остальное — только офлайн-модель ВЧ-части)."""
    key: str
    label: str          # подпись радиокнопки в GUI
    short: str          # краткое имя для статусов/сообщений
    smu: bool           # B2910BL участвует
    e712: bool          # Е7-12 участвует (под питанием => 1 МГц есть)
    qs: bool            # QS-измерение тока B2910BL (апертуры/анализ)
    hf: bool            # ВЧ-измерение Е7-12 (CG, 1 МГц)
    smu_bias: bool      # B2910BL ведёт развёртку смещения
    hwReady: bool       # аппаратный путь (режим «Прибор») реализован
    runButton: str      # подпись кнопки запуска (GUI)
    note: str           # смысл типа: для GUI и самопроверки согласованности


#: ТАБЛИЦА ТИПОВ ИЗМЕРЕНИЯ: 4 разновидности на двух приборах (v1.6.0).
#: Порядок строк = порядок радиокнопок GUI (прогон по таблице, не список).
MEASUREMENT_TYPE_TABLE: Dict[str, MeasurementTypeRule] = {
    "qs": MeasurementTypeRule(
        key="qs", label="Квазистатическая C–V", short="QS",
        smu=True, e712=False, qs=True, hf=False, smu_bias=True, hwReady=True,
        runButton="▶ Выполнить квазистатическую C–V",
        note="Только B2910BL. Е7-12 ОБЕСТОЧЕН вручную (сетевой выключатель): "
             "1 МГц — неотключаемый аппаратный генератор, «отключение 1 МГц» "
             "— это снятие питания Е7-12 руками, программного пути нет."),
    "qs_hf": MeasurementTypeRule(
        key="qs_hf", label="Квазистатическая с ВЧ (нойзшейпинг 1 МГц)", short="QS+HF",
        smu=True, e712=True, qs=True, hf=True, smu_bias=True, hwReady=False,
        runButton="▶ Выполнить QS + HF (совмещённый опыт)",
        note="Оба прибора, ОДИН опыт (METHOD.pdf): B2910BL — ступенчатое "
             "смещение и QS-ток апертурами (протокол B); Е7-12 — Cp‖Gp на "
             "несущей 1 МГц на каждом плато: нойзшейпинг 1 МГц квазистатической "
             "методики. Смещение от Е7-12 не используется никогда."),
    "hf_zero": MeasurementTypeRule(
        key="hf_zero", label="ВЧ без смещения (0 В)", short="HF@0В",
        smu=False, e712=True, qs=False, hf=True, smu_bias=False, hwReady=True,
        runButton="▶ Выполнить ВЧ измерение при 0 В",
        note="Только Е7-12, смещения нет вовсе: DUT покоится при 0 В, "
             "одиночная точка Cp‖Gp на 1 МГц с усреднением. Рампа, паспорт "
             "QS и защита не участвуют (движению нет — защищать нечего)."),
    "hf_bias": MeasurementTypeRule(
        key="hf_bias", label="ВЧ со смещением (рампа B2910BL)", short="HF+bias",
        smu=True, e712=True, qs=False, hf=True, smu_bias=True, hwReady=False,
        runButton="▶ Выполнить ВЧ C–V со смещением",
        note="Оба прибора: B2910BL ведёт рампу смещения (без QS-апертур), "
             "Е7-12 измеряет Cp‖Gp на 1 МГц на каждом плато. Итог — только "
             "ВЧ C-V кривая; QS C-V не строится (ток не измеряется)."),
}

#: Ключи таблицы типов (для валидации mtype, GUI и CLI).
MEASUREMENT_TYPE_KEYS = tuple(MEASUREMENT_TYPE_TABLE)


def measurement_type_rule(mtype: Optional[str], e712_present: bool) -> MeasurementTypeRule:
    """Правило типа по ключу; mtype=None — вывод по наличию Е7-12 (v1.6.0).

    Совместимость прежних вызовов: без явного типа движок выбирает qs_hf,
    если передан паспорт Е7-12, иначе qs. Пустая строка — НЕ «не задан»,
    а испорченный ключ: отказ по имени (пустой ключ ≠ вывод). Несогласованность
    данных со строкой таблицы (e712 передан, а тип без Е7-12, и наоборот) —
    ОТКАЗ ПО ИМЕНИ, не тихое угадывание: таблица управляет, данные ей
    не противоречат."""
    if mtype is not None and not mtype.strip():
        raise Refusal("таблица типов измерения", f"тип {mtype!r}",
                      ", ".join(MEASUREMENT_TYPE_KEYS),
                      hint="пустой ключ типа — не «не задан», а испорченный ключ")
    key = mtype or ("qs_hf" if e712_present else "qs")
    rule = MEASUREMENT_TYPE_TABLE.get(key)
    if rule is None:
        raise Refusal("таблица типов измерения", f"тип {key!r}",
                      ", ".join(MEASUREMENT_TYPE_KEYS),
                      hint="ключ типа вне MEASUREMENT_TYPE_TABLE")
    if rule.hf != e712_present:
        raise Refusal(
            "таблица типов измерения", f"тип {rule.key!r} (e712={'да' if rule.hf else 'нет'})",
            f"паспорт Е7-12 {'передан' if e712_present else 'НЕ передан'}",
            hint="строка таблицы и данные расходятся: тип с hf требует e712, "
                 "тип без hf его запрещает")
    return rule


def measurement_type_self_check() -> List[str]:
    """Таблица типов измерения ищет ошибки в себе и в программе (v1.6.0).

    Четыре разновидности на двух приборах заявлены СТРОГО: (1) ровно 4
    строки — и РАЗНЫЕ по ролям приборов (2^2: {smu}, {smu,e712}, {e712} —
    пара {ничего} не имеет смысла); (2) 1 МГц принадлежит только Е7-12:
    hf ⇒ e712 (несущая существует, пока прибор под питанием; «отключение
    1 МГц» — снятие питания руками, программного пути нет); (3) QS-ток
    измеряет только B2910BL: qs ⇒ smu; (4) развёртку смещения ведёт только
    SMU: smu_bias ⇒ smu; (5) измерение есть всегда: qs или hf; (6) тип без
    Е7-12 РОВНО один — «квазистатическая» (иначе исчезает различие типов:
    1 МГц либо есть, либо прибор обесточен); (7) нойзшейпинг (qs и hf
    вместе) — ровно один тип qs_hf; (8) «ВЧ без смещения» — тип без SMU и
    без развёртки (DUT покоится при 0 В), «ВЧ со смещением» — SMU есть,
    QS-тока нет; (9) уникальность ключей/меток/кнопок; (10) встречная
    сверка с программой: ключи CLI/GUI — из MEASUREMENT_TYPE_KEYS, движок
    принимает каждый ключ (execute_measurement диспетчеризует по таблице).
    Возвращает находки; исключений не бросает."""
    out: List[str] = []
    t = MEASUREMENT_TYPE_TABLE
    # (1) ровно четыре разновидности — и РАЗЛИЧИМЫЕ ПОЛНЫМИ правилами
    # (роли приборов + роли измерений: smu, e712, qs, hf, smu_bias — вектор
    # строки; одних приборов мало: qs_hf и hf_bias оба на двух приборах,
    # их различает роль измерения qs)
    if len(t) != 4:
        out.append(f"заявлено 4 разновидности, в таблице {len(t)}: "
                   f"{list(t)}")
    rule_vectors = {(r.smu, r.e712, r.qs, r.hf, r.smu_bias) for r in t.values()}
    if len(rule_vectors) != len(t):
        out.append(f"правила типов не различают все строки "
                   f"(приборы+измерения): {sorted(rule_vectors)}")
    for r in t.values():
        if not (r.smu or r.e712):
            out.append(f"тип {r.key}: без приборов — измерять нечем")
    # (2) 1 МГц принадлежит только Е7-12
    for r in t.values():
        if r.hf and not r.e712:
            out.append(f"тип {r.key}: hf без e712 — несущую 1 МГц измеряет только Е7-12, "
                       "отдельно от прибора её не измерить")
        # (3) QS-ток измеряет только B2910BL
        if r.qs and not r.smu:
            out.append(f"тип {r.key}: qs без smu — QS-ток измеряет B2910BL, "
                       "никто больше")
        # (4) развёртку ведёт только SMU
        if r.smu_bias and not r.smu:
            out.append(f"тип {r.key}: smu_bias без smu — развёртку смещения "
                       "ведёт B2910BL")
        # (5) измерение есть всегда
        if not r.qs and not r.hf:
            out.append(f"тип {r.key}: ни qs, ни hf — запуск без измерения")
        if r.key != r.key.strip() or not r.key:
            out.append(f"ключ типа {r.key!r} пуст или с пробелами")
        for name, text in (("label", r.label), ("short", r.short),
                           ("runButton", r.runButton), ("note", r.note)):
            if not text or not text.strip():
                out.append(f"тип {r.key}: пустое поле {name}")
    # (6) тип без Е7-12 ровно один — «квазистатическая»
    no_e712 = [r.key for r in t.values() if not r.e712]
    if no_e712 != ["qs"]:
        out.append(f"тип без Е7-12 обязан быть один и только «qs» (1 МГц "
                   f"выключается только снятием питания вручную): {no_e712}")
    # (7) нойзшейпинг — ровно один тип
    both = [r.key for r in t.values() if r.qs and r.hf]
    if both != ["qs_hf"]:
        out.append(f"тип с qs и hf вместе (нойзшейпинг 1 МГц квазистатической "
                   f"методики) обязан быть один — «qs_hf»: {both}")
    # (8) семантика «ВЧ без смещения» / «ВЧ со смещением»
    if "hf_zero" in t:
        r = t["hf_zero"]
        if r.smu or r.smu_bias or r.qs:
            out.append(f"тип hf_zero: DUT покоится при 0 В — без SMU, без "
                       f"развёртки, без QS (smu={r.smu}, smu_bias={r.smu_bias}, "
                       f"qs={r.qs})")
    else:
        out.append("тип hf_zero отсутствует: «ВЧ без смещения» не задан")
    if "hf_bias" in t:
        r = t["hf_bias"]
        if not (r.smu and r.e712 and r.hf and not r.qs):
            out.append(f"тип hf_bias: смещение от SMU + ВЧ от Е7-12 без QS "
                       f"(smu={r.smu}, e712={r.e712}, hf={r.hf}, qs={r.qs})")
    else:
        out.append("тип hf_bias отсутствует: «ВЧ со смещением» не задан")
    # (9) уникальность подписей
    for attr in ("label", "short", "runButton"):
        vals = [getattr(r, attr) for r in t.values()]
        if len(set(vals)) != len(vals):
            out.append(f"поле {attr} типов не уникально: {vals}")
    # (10) встречная сверка с программой: движок принимает каждый ключ и
    # согласует e712 с правилом; пустой/чужой ключ — отказ; None — вывод
    for key in MEASUREMENT_TYPE_KEYS:
        try:
            rule = measurement_type_rule(key, MEASUREMENT_TYPE_TABLE[key].hf)
            if rule.key != key:
                out.append(f"measurement_type_rule({key!r}) вернула {rule.key!r}")
        except Refusal as e:
            out.append(f"measurement_type_rule({key!r}) отказала: {e}")
    for key in ("", "   ", "qs_hf?"):
        try:
            measurement_type_rule(key, False)
            out.append(f"measurement_type_rule({key!r}) приняла испорченный ключ")
        except Refusal:
            pass
    if measurement_type_rule(None, True).key != "qs_hf":
        out.append("вывод по умолчанию сломан: None + e712 должно давать qs_hf")
    if measurement_type_rule(None, False).key != "qs":
        out.append("вывод по умолчанию сломан: None без e712 должно давать qs")
    return out


def hf_records_for_plateau(run_label: str, direction: str, step: int,
                           dut: DutModel, e712: E712Config,
                           rng: Callable[[], float], vd_hf: float, vd_aft: float,
                           plateau_start_s: float, plateau_end_s: float) -> List[HfRecord]:
    """ВЧ-записи Е7-12 (CG, 1 МГц) на плато — ОБЩАЯ операция всех hf-строк
    таблицы типов (qs_hf, hf_zero, hf_bias): ОДНА физическая операция —
    ОДНА реализация (v1.6.0).

    Окна: n = averages запуск ЗАП с границей синхронизации timeBoundS_s
    (внутри плато — insidePlateau); шум Е7-12 (uC_rel, uGAbs_S) и квант
    показания 5 знаками (quantize5); V_DUT на плато — vd_hf, дрейф к концу
    шага — vd_aft (vdcDiff_V, §11 --derive-voltage)."""
    omega = 2.0 * math.pi * E712_FREQUENCY_HZ
    n_hf = max(1, int(e712.averages))
    records: List[HfRecord] = []
    for n_i in range(n_hf):
        w_start = plateau_start_s + e712.timeBoundS_s + n_i * e712.cycleTime_s
        w_end = w_start + e712.cycleTime_s
        inside = (w_start - e712.timeBoundS_s >= plateau_start_s - 1e-12 and
                  w_end + e712.timeBoundS_s <= plateau_end_s + 1e-12)
        g_true, _b_true, cp_true = hf_admittance(dut, vd_hf, omega)
        g_q = quantize5(g_true + gauss(rng) * e712.uGAbs_S)
        c_q = quantize5(cp_true * (1.0 + gauss(rng) * e712.uC_rel))
        records.append(HfRecord(
            run=run_label, direction=direction, step=step,
            start_s=w_start, end_s=w_end,
            plateauStart_s=plateau_start_s, plateauEnd_s=plateau_end_s,
            frequency_Hz=E712_FREQUENCY_HZ, g_S=g_q,
            b_S=omega * c_q, vacRms_V=e712.vacRms_V, vdc_V=vd_hf,
            cP_F=c_q, insidePlateau=inside,
            vdcDiff_V=vd_hf - vd_aft))
    return records


# ============================== Офлайн-анализатор (порт analysis.ts / qscv_final.py) ==============================
#
# Чистые функции. Нарушения данных собираются в flags 'DATA_INVALID:…' / 'INVALID_UI'
# вместо исключений. Постоянная составляющая B подгонки НЕ интегрируется в хвосте
# до бесконечности — remainingTail записывается, но НЕ прибавляется к результату.

@dataclass
class StepAnalysisInput:
    a: List[float]
    b: List[float]
    i: List[float]
    uI: List[float]
    leak: List[float]
    uLeakInd: List[float]
    uDt: List[float]
    preSettled: bool
    dv: float
    vBefore: float
    vAfter: float
    options: AnalyzeOptions


@dataclass
class StepAnalysisOutput:
    qObs: float
    uQ: float
    qGapModel: float
    qGapBound: float
    qCorrected: float
    cSec: float
    uC: float
    tailB: float
    tailS: float
    tailUB: float
    tailUS: float
    tailOk: bool
    gaps: List[Tuple[float, float]]
    gapDuration: float
    fit: Optional[FitInfo]
    flags: List[str]
    usableForPair: bool


def _zero_output(flags: List[str]) -> StepAnalysisOutput:
    return StepAnalysisOutput(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, False, [], 0.0, None, flags, False)


def mean_exp(a: float, b: float, tau: float) -> float:
    """Среднее значение e^(−t/τ) по окну [a, b] (порт mean_exp)."""
    return tau * math.exp(-a / tau) * -math.expm1(-(b - a) / tau) / (b - a)


def exp_integral(p: Sequence[float], l: float, r: float, n: int) -> float:
    """∫ по [l, r] модели i(t) = B + Σ A_m·e^(−t/τ_m) (порт exp_integral)."""
    val = p[0] * (r - l)
    for m in range(n):
        tau = math.exp(p[2 + 2 * m])
        val += p[1 + 2 * m] * tau * (math.exp(-l / tau) - math.exp(-r / tau))
    return val


def exp_pred(p: Sequence[float], a: Sequence[float], b: Sequence[float], n: int) -> List[float]:
    """Предсказанные средние токи окон (параметры в масштабированных единицах)."""
    y = [p[0]] * len(a)
    for m in range(n):
        tau = math.exp(p[2 + 2 * m])
        amp = p[1 + 2 * m]
        for j in range(len(a)):
            y[j] += amp * mean_exp(a[j], b[j], tau)
    return y


def geomspace(start: float, end: float, n: int) -> List[float]:
    if n <= 1:
        return [start]
    return [start * (end / start) ** (i / (n - 1)) for i in range(n)]


# ------------------------------ Линейная алгебра ------------------------------

def solve_linear(A: List[List[float]], b: List[float]) -> Optional[List[float]]:
    """Решение A·x = b (Гаусс с частичным выбором ведущего элемента); None при вырождении."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = col
        for i in range(col + 1, n):
            if abs(M[i][col]) > abs(M[piv][col]):
                piv = i
        if not math.isfinite(M[piv][col]) or abs(M[piv][col]) < 1e-300:
            return None
        if piv != col:
            M[piv], M[col] = M[col], M[piv]
        for i in range(col + 1, n):
            f = M[i][col] / M[col][col]
            if f == 0:
                continue
            for k in range(col, n + 1):
                M[i][k] -= f * M[col][k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = M[i][n]
        for k in range(i + 1, n):
            s -= M[i][k] * x[k]
        x[i] = s / M[i][i]
    return x


def jacobi_eigen(A_in: List[List[float]]) -> Tuple[List[float], List[List[float]]]:
    """Собственные значения/векторы симметричной матрицы (метод вращений Якоби)."""
    n = len(A_in)
    A = [row[:] for row in A_in]
    V = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _sweep in range(100):
        off = 0.0
        for i in range(n):
            for j in range(i + 1, n):
                off += A[i][j] * A[i][j]
        if off < 1e-28:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                apq = A[p][q]
                if apq == 0 or not math.isfinite(apq):
                    continue
                app = A[p][p]
                aqq = A[q][q]
                theta = (aqq - app) / (2 * apq)
                t = (1 if theta >= 0 else -1) / (abs(theta) + math.sqrt(theta * theta + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                A[p][p] = app - t * apq
                A[q][q] = aqq + t * apq
                A[p][q] = 0.0
                A[q][p] = 0.0
                for r in range(n):
                    if r == p or r == q:
                        continue
                    arp = A[r][p]
                    arq = A[r][q]
                    nrp = c * arp - s * arq
                    nrq = s * arp + c * arq
                    A[r][p] = nrp
                    A[p][r] = nrp
                    A[r][q] = nrq
                    A[q][r] = nrq
                for r in range(n):
                    vrp = V[r][p]
                    vrq = V[r][q]
                    V[r][p] = c * vrp - s * vrq
                    V[r][q] = s * vrp + c * vrq
    return [A[i][i] for i in range(n)], V


def pinv_sym(H: List[List[float]]) -> Tuple[List[List[float]], float]:
    """Псевдообратная симметричной матрицы через собственное разложение;
    tol = max|λ|·1e-12; cond = sqrt(λmax/λmin>tol)."""
    n = len(H)
    if n == 0:
        return [], math.inf
    values, vectors = jacobi_eigen(H)
    max_abs = max(abs(v) for v in values) if values else 0.0
    if not (max_abs > 0):
        return [[0.0] * n for _ in range(n)], math.inf
    tol = max_abs * 1e-12
    lambda_max = -math.inf
    lambda_min = math.inf
    for v in values:
        lambda_max = max(lambda_max, v)
        if v > tol:
            lambda_min = min(lambda_min, v)
    cond = (math.sqrt(lambda_max / lambda_min)
            if lambda_max > 0 and math.isfinite(lambda_min) and lambda_min > 0
            else math.inf)
    inv = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            s = 0.0
            for k in range(n):
                if values[k] > tol:
                    s += (vectors[i][k] * vectors[j][k]) / values[k]
            inv[i][j] = s
    return inv, cond


# ------------------------------ Levenberg–Marquardt ------------------------------

def numerical_jacobian(residual: Callable[[List[float]], List[float]], p: List[float],
                       r0: List[float], lower: List[float],
                       upper: List[float]) -> List[List[float]]:
    """Центрально-разностный якобиан с ограничением шага рамками параметров."""
    n = len(p)
    m = len(r0)
    J = [[0.0] * n for _ in range(m)]
    for j in range(n):
        h = max(abs(p[j]) * 1e-6, 1e-8)
        hi = min(upper[j], p[j] + h)
        lo = max(lower[j], p[j] - h)
        step = hi - lo
        if not (step > 0) or not math.isfinite(step):
            continue
        p_hi = p[:]
        p_hi[j] = hi
        p_lo = p[:]
        p_lo[j] = lo
        r_hi = residual(p_hi)
        r_lo = residual(p_lo)
        for i in range(m):
            J[i][j] = (r_hi[i] - r_lo[i]) / step
    return J


def lm_fit(residual: Callable[[List[float]], List[float]], p0: List[float],
           lower: List[float], upper: List[float],
           max_nfev: int) -> Tuple[List[float], bool, int]:
    """Ограниченный LM-подгонщик (порт lmFit из analysis.ts)."""
    n = len(p0)

    def clamp(p: List[float]) -> List[float]:
        return [min(max(v, lower[i]), upper[i]) for i, v in enumerate(p)]

    p = clamp(p0[:])
    r = residual(p)
    nfev = 1
    cost = 0.5 * sum(v * v for v in r)
    lam = 1e-3
    converged = False
    stall = 0
    no_progress = 0
    rejections = 0

    for _it in range(2000):
        J = numerical_jacobian(residual, p, r, lower, upper)
        g = [0.0] * n
        H = [[0.0] * n for _ in range(n)]
        for i in range(len(J)):
            for j in range(n):
                g[j] += J[i][j] * r[i]
                for k in range(j, n):
                    H[j][k] += J[i][j] * J[i][k]
        for j in range(n):
            for k in range(j):
                H[j][k] = H[k][j]
        M = [[H[j][k] * (1 + lam) + 1e-12 if j == k else H[j][k] for k in range(n)]
             for j in range(n)]
        delta = solve_linear(M, [-v for v in g])
        if delta is None:
            lam *= 10
            if lam > 1e14:
                break
            continue
        p_new = clamp([v + delta[i] for i, v in enumerate(p)])
        r_new = residual(p_new)
        nfev += 1
        cost_new = 0.5 * sum(v * v for v in r_new)
        if cost_new < cost:
            d_cost = cost - cost_new
            p, r, cost = p_new, r_new, cost_new
            lam = max(lam / 3, 1e-12)
            rejections = 0
            if d_cost <= 1e-12 * max(1, cost):
                stall += 1
                if stall >= 2:
                    converged = True
                    break
            else:
                stall = 0
            # ftol-подобный критерий (ослабленный относительно scipy ftol=1e-8)
            if d_cost <= 1e-6 * max(1, cost):
                no_progress += 1
                if no_progress >= 8:
                    converged = True
                    break
            else:
                no_progress = 0
            if max(abs(v) for v in delta) < 1e-12:
                converged = True
                break
        else:
            lam *= 4
            stall = 0
            rejections += 1
            if rejections >= 20:
                converged = True
                break
            if lam > 1e14:
                break
        if nfev >= max_nfev:
            break
    return p, converged, nfev


@dataclass
class ExpFitResult:
    physical: List[float]
    covPhys: List[List[float]]
    red: float
    cond: float
    success: bool


def fit_exponential(a: List[float], b: List[float], y: List[float], u: List[float],
                    nexp: int) -> ExpFitResult:
    """Порт fit_exponential (qscv_final.py): масштабированные параметры
    [B/scale, A1/scale, ln τ1, ...], LM-подгонка, ковариация через pinv."""
    length = len(y)
    scale = max(max(abs(v) for v in y), max(u) if u else 0.0, 1e-30)

    min_dt = min(bj - aj for aj, bj in zip(a, b))
    lo = max(min_dt / 100, 1e-9)
    hi = max(b[-1] * 100, lo * 1000)

    p0: List[float] = [y[-1] / scale]
    for tau in geomspace(max(lo * 10, b[-1] / 100), max(lo * 20, b[-1] / 2), nexp):
        p0.append((y[0] - y[-1]) / scale / nexp)
        p0.append(math.log(tau))
    lower: List[float] = [-math.inf]
    upper: List[float] = [math.inf]
    for _m in range(nexp):
        lower += [-math.inf, math.log(lo)]
        upper += [math.inf, math.log(hi)]

    def residual(p: List[float]) -> List[float]:
        pred = exp_pred(p, a, b, nexp)
        return [(pred[j] - y[j] / scale) / (u[j] / scale) for j in range(length)]

    p, converged, _nfev = lm_fit(residual, p0, lower, upper, 10000)

    # Диагностика в точке решения.
    r = residual(p)
    J = numerical_jacobian(residual, p, r, lower, upper)
    pc = 1 + 2 * nexp
    H = [[0.0] * pc for _ in range(pc)]
    for i in range(len(J)):
        for j in range(pc):
            for k in range(pc):
                H[j][k] += J[i][j] * J[i][k]
    ssq = sum(v * v for v in r)
    dof = length - pc
    red = ssq / (dof if dof > 0 else 1)
    inv, cond = pinv_sym(H)
    scale_red = max(1, red)
    cov_scaled = [[v * scale_red for v in row] for row in inv]

    transform = [1.0] * pc
    transform[0] = scale
    for m in range(nexp):
        transform[1 + 2 * m] = scale
    physical = [p[i] * transform[i] for i in range(pc)]
    cov_phys = [[cov_scaled[i][j] * transform[i] * transform[j] for j in range(pc)]
                for i in range(pc)]
    return ExpFitResult(physical, cov_phys, red, cond, converged)


def numerical_uncertainty(fun: Callable[[List[float]], float], p: List[float],
                          cov: List[List[float]]) -> float:
    """Порт numerical_uncertainty: центральные разности, шаг из qscv_final."""
    n = len(p)
    grad = [0.0] * n
    for j in range(n):
        floor_ = 1e-18 if (j == 0 or j % 2 == 1) else 1e-6
        h = max(abs(p[j]) * 1e-5, floor_)
        pp = p[:]
        pp[j] = p[j] + h
        pm = p[:]
        pm[j] = p[j] - h
        grad[j] = (fun(pp) - fun(pm)) / (2 * h)
    acc = 0.0
    for i in range(n):
        for j in range(n):
            acc += grad[i] * cov[i][j] * grad[j]
    return math.sqrt(max(0, acc))


# ------------------------------ Анализ шага (порт analyseStep) ------------------------------

def analyse_step(inp: StepAnalysisInput) -> StepAnalysisOutput:
    a, b, i, uI, leak, uLeakInd, uDt = (inp.a, inp.b, inp.i, inp.uI, inp.leak,
                                        inp.uLeakInd, inp.uDt)
    options = inp.options
    length = len(a)
    flags: List[str] = []

    def invalid(flag: str) -> StepAnalysisOutput:
        return _zero_output([flag])

    if length == 0 or any(len(arr) != length for arr in (b, i, uI, leak, uLeakInd, uDt)):
        return invalid("DATA_INVALID:length_mismatch")
    all_numeric = [a, b, i, uI, leak, uLeakInd, uDt, [inp.vBefore], [inp.vAfter], [inp.dv]]
    for arr in all_numeric:
        for v in arr:
            if not math.isfinite(v):
                return invalid("DATA_INVALID:nonfinite")
    for arr in (uI, uLeakInd, uDt):
        for v in arr:
            if v < 0:
                return invalid("DATA_INVALID:negative_uncertainty")
    for j in range(length):
        if not (b[j] - a[j] > 0):
            return invalid("DATA_INVALID:nonpositive_window")
    if a[0] < 0:
        return invalid("DATA_INVALID:negative_start")
    for j in range(1, length):
        if a[j] < b[j - 1] - 1e-12:
            return invalid("DATA_INVALID:overlap")
    if length < max(options.tailPoints, 8):
        return invalid("DATA_INVALID:too_few_windows")
    dv = inp.dv
    if dv == 0:
        return invalid("DATA_INVALID:zero_voltage_step")

    y = [i[j] - leak[j] for j in range(length)]
    ui = [math.hypot(uI[j], uLeakInd[j]) for j in range(length)]
    for v in ui:
        if not (v > 0):
            return invalid("INVALID_UI")

    # Пропуски: от 0 до первой, между окнами.
    gaps: List[Tuple[float, float]] = []
    edge = 0.0
    for j in range(length):
        if a[j] - edge > 1e-12:
            gaps.append((edge, a[j]))
        edge = b[j]
    gap_duration = sum(r - l for l, r in gaps)

    # Хвост: взвешенная линейная подгонка y = B + S·(t − t̄) по последним n окнам.
    n = min(options.tailPoints, length)
    t: List[float] = []
    yy: List[float] = []
    uu: List[float] = []
    for j in range(length - n, length):
        t.append((a[j] + b[j]) / 2)
        yy.append(y[j])
        uu.append(ui[j])
    t_mean = sum(t) / n

    S11 = S1x = Sxx = Sy = Sxy = 0.0
    for j in range(n):
        w = 1 / (uu[j] * uu[j])
        x = t[j] - t_mean
        S11 += w
        S1x += w * x
        Sxx += w * x * x
        Sy += w * yy[j]
        Sxy += w * x * yy[j]
    det = S11 * Sxx - S1x * S1x
    tail_b = tail_s = 0.0
    tail_ub = tail_us = 0.0
    tail_ok = False
    if not math.isfinite(det) or abs(det) < 1e-300:
        flags.append("TAIL_FIT_SINGULAR")
        tail_ub = tail_us = math.inf
    else:
        inv00 = Sxx / det
        inv01 = -S1x / det
        inv11 = S11 / det
        tail_b = inv00 * Sy + inv01 * Sxy
        tail_s = inv01 * Sy + inv11 * Sxy
        chi2 = 0.0
        for j in range(n):
            resid = tail_b + tail_s * (t[j] - t_mean) - yy[j]
            chi2 += (resid * resid) / (uu[j] * uu[j])
        red_tail = chi2 / max(1, n - 2)
        scale_cov = max(1, red_tail)
        cov00 = inv00 * scale_cov
        cov11 = inv11 * scale_cov
        tail_ub = math.sqrt(cov00 + options.uCurrentCommon_A ** 2 + options.uLeakCommon_A ** 2)
        tail_us = math.sqrt(cov11)
        tail_ok = (abs(tail_b) + options.kFactor * tail_ub <= options.tailLimit_A and
                   abs(tail_s) + options.kFactor * tail_us <= options.slopeLimit_A_s)

    # Заряд и бюджет неопределённости (§12).
    q = 0.0
    u_ind_sq = 0.0
    duration = 0.0
    for j in range(length):
        dt = b[j] - a[j]
        q += y[j] * dt
        u_ind_sq += (dt * ui[j]) ** 2 + (y[j] * uDt[j]) ** 2
        duration += dt
    u_ind = math.sqrt(u_ind_sq)
    u_q = math.sqrt(u_ind ** 2 +
                    (duration * options.uCurrentCommon_A) ** 2 +
                    (duration * options.uLeakCommon_A) ** 2 +
                    (q * options.uClockRel) ** 2)

    if not inp.preSettled:
        flags.append("PRECONDITION_NOT_CONFIRMED")
    if not tail_ok:
        flags.append("TAIL_NOT_SETTLED")

    # Экспоненциальная подгонка.
    q_gap = 0.0
    gap_bound = 0.0
    fit: Optional[FitInfo] = None
    nexp = 0
    fit_physical: Optional[List[float]] = None
    fit_cov: Optional[List[List[float]]] = None

    if options.model in ("exp1", "exp2"):
        nexp = 1 if options.model == "exp1" else 2
        if length <= 1 + 2 * nexp:
            return invalid("DATA_INVALID:insufficient_samples_for_fit")
        f = fit_exponential(a, b, y, ui, nexp)
        fit_physical = f.physical
        fit_cov = f.covPhys
        components: List[FitComponent] = []
        remaining_tail = 0.0
        for m in range(nexp):
            tau = math.exp(f.physical[2 + 2 * m])
            amp = f.physical[1 + 2 * m]
            qc = amp * tau
            components.append(FitComponent(tau, amp, qc))
            remaining_tail += qc * math.exp(-b[-1] / tau)
        components.sort(key=lambda c: c.tau_s)
        fit = FitInfo(model=options.model, baseline_A=f.physical[0], components=components,
                      reducedChi2=f.red, condition=f.cond, success=f.success,
                      remainingTail_C=remaining_tail, uGapFitOnly_C=0.0)
        if not f.success or f.red > 5 or f.cond > 1e8:
            flags.append("FIT_DIAGNOSTIC_WARNING")

    # Пропуски: reject / bound / model.
    if gaps:
        if options.gapMode == "reject":
            flags.append("GAPS_UNACCOUNTED")
        elif options.gapMode == "bound":
            gap_bound = gap_duration * options.gapCurrentBound_A
            flags.append("GAPS_BOUNDED_NOT_CORRECTED")
        else:
            if fit_physical is not None and fit_cov is not None:
                def fun(pp: List[float]) -> float:
                    return sum(exp_integral(pp, l, r, nexp) for l, r in gaps)
                q_gap = fun(fit_physical)
                if fit is not None:
                    fit.uGapFitOnly_C = numerical_uncertainty(fun, fit_physical, fit_cov)
                flags.append("MODEL_DEPENDENT_GAP_CORRECTION")
            else:
                flags.append("GAPS_UNACCOUNTED")

    corrected = q + q_gap
    c_sec = corrected / dv
    u_c = math.sqrt((u_q / dv) ** 2 + ((corrected * options.uDv_V) / (dv * dv)) ** 2)

    return StepAnalysisOutput(
        qObs=q, uQ=u_q, qGapModel=q_gap, qGapBound=gap_bound, qCorrected=corrected,
        cSec=c_sec, uC=u_c, tailB=tail_b, tailS=tail_s, tailUB=tail_ub, tailUS=tail_us,
        tailOk=tail_ok, gaps=gaps, gapDuration=gap_duration, fit=fit, flags=flags,
        usableForPair=inp.preSettled and tail_ok and not gaps,
    )


# ------------------------------ Пары прямой/обратный ход ------------------------------

def interp_linear(xs: List[float], ys: List[float], x: float) -> float:
    if len(xs) == 1:
        return ys[0]
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) >> 1
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    f = (x - xs[lo]) / (xs[hi] - xs[lo])
    return ys[lo] + f * (ys[hi] - ys[lo])


def pair_forward_reverse(rows: List[AnalyzeStepRow]) -> Tuple[List[FwdRevPair], List[str]]:
    """Порт main из qscv_final.py: интерполяция обратного хода к vMid прямого."""
    pairs: List[FwdRevPair] = []
    errors: List[str] = []
    runs: Dict[str, List[AnalyzeStepRow]] = {}
    for row in rows:
        runs.setdefault(row.run, []).append(row)
    for run, rs in runs.items():
        f = sorted((r for r in rs if r.direction == "forward" and r.usableForPair),
                   key=lambda r: r.vMid_V)
        r = sorted((x for x in rs if x.direction == "reverse" and x.usableForPair),
                   key=lambda x: x.vMid_V)
        if not f or not r:
            continue
        if any(r[k].vMid_V == r[k - 1].vMid_V for k in range(1, len(r))):
            errors.append(f"Прогон «{run}»: дубликаты vMid в обратном ходе — "
                          "разделите циклы на отдельные прогоны")
            continue
        for fr in f:
            x = fr.vMid_V
            if len(r) < 2 or x < r[0].vMid_V or x > r[-1].vMid_V:
                continue
            c_rev = interp_linear([q.vMid_V for q in r], [q.cSec_F for q in r], x)
            pairs.append(FwdRevPair(run, x, fr.cSec_F, c_rev, fr.cSec_F - c_rev))
    return pairs, errors


def analyze_acquisition(rows: List[AcquisitionRow], options: AnalyzeOptions) -> AnalyzeResult:
    """Порт analyse_qs + main из qscv_final.py: группировка по (run, direction, step)."""
    steps: List[AnalyzeStepRow] = []
    errors: List[str] = []
    groups: Dict[Tuple[str, str, float], List[AcquisitionRow]] = {}
    order: List[Tuple[str, str, float]] = []
    for r in rows:
        key = (r.run, r.direction, r.step)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(r)

    for key in order:
        g = sorted(groups[key], key=lambda r: r.a_s)
        req = ["v_before_V", "v_after_V", "a_s", "b_s", "i_A", "u_i_A", "leak_A",
               "u_leak_ind_A", "u_dt_s"]
        if any(not math.isfinite(getattr(g[0], c)) for c in req):
            errors.append(f"{key}: нечисловые данные")
            continue
        v_bef = g[0].v_before_V
        v_aft = g[0].v_after_V
        if len({r.v_before_V for r in g}) != 1 or len({r.v_after_V for r in g}) != 1:
            errors.append(f"{key}: непоследовательное напряжение шага")
            continue
        a = [r.a_s for r in g]
        b = [r.b_s for r in g]
        dv = v_aft - v_bef
        if dv == 0:
            errors.append(f"{key}: нулевой шаг напряжения")
            continue
        pre = all(r.pre_settled for r in g)
        inp = StepAnalysisInput(
            a=a, b=b,
            i=[r.i_A for r in g],
            uI=[r.u_i_A for r in g],
            leak=[r.leak_A for r in g],
            uLeakInd=[r.u_leak_ind_A for r in g],
            uDt=[r.u_dt_s for r in g],
            preSettled=pre, dv=dv, vBefore=v_bef, vAfter=v_aft,
            options=options,
        )
        out = analyse_step(inp)
        if out.flags and out.flags[0].startswith("DATA_INVALID"):
            errors.append(f"{key}: {out.flags[0]}")
            continue
        steps.append(AnalyzeStepRow(
            run=key[0], direction=key[1], step=key[2],
            vMid_V=(v_bef + v_aft) / 2,
            qObserved_C=out.qObs, uQ_C=out.uQ,
            qGapModel_C=out.qGapModel, qGapBound_C=out.qGapBound,
            qCorrected_C=out.qCorrected, cSec_F=out.cSec, uC_F=out.uC,
            tailCurrent_A=out.tailB, tailSlope_A_s=out.tailS,
            tailSettled=out.tailOk, preSettled=pre,
            gapDuration_s=out.gapDuration, usableForPair=out.usableForPair,
            flags=out.flags, fit=out.fit, gaps_s=out.gaps,
        ))

    pairs, pair_errors = pair_forward_reverse(steps)
    return AnalyzeResult(steps=steps, pairs=pairs, errors=errors + pair_errors)

# ============================== Движок измерений (порт engine.ts) ==============================
#
# Протокол B (aperture_charge): N апертур на шаг, анализ хвоста, пропуски.
# Протокол A (kuhn_staircase): одиночное измерение на ступень, C = |Ī/r|.
# Верификация §6: восстановление известного заряда C·ΔV на эталоне.
#
# Состояние ModelState переносится НЕПРЕРЫВНО через все шаги, направления
# и циклы (physical_observer). Условия остановки §7.3 проверяются после
# каждого шага; при срабатывании остальные шаги не выполняются.


def validate_config(cfg: MeasurementConfig) -> None:
    """Валидация паспорта программы (§5) — ПРОГОН ПО ТАБЛИЦЕ ВАЛИДАЦИИ.

    Лестница if прежней валидации заменена декларативной таблицей (см.
    секцию «Таблица валидации»): сообщения и порядок проверок прежние,
    ветвлений по полям в коде нет. Бросает ValueError с русским сообщением."""
    if cfg is None:
        raise ValueError("Некорректный паспорт программы")
    validate_ramp_protection(cfg)  # рампа (режим, скорость, вынос) + защита Е7-12
    table_validate(cfg, ("config",))


def build_step_knots(v_prev: float, v_next: float, tran_delay: float, tran_time: float,
                     end_t: float, win_a: List[float], win_b: List[float]) -> List[VoltKnot]:
    """Узлы профиля напряжения шага: 3 опорные точки + все границы окон."""
    def v_at(t: float) -> float:
        if t <= tran_delay:
            return v_prev
        if t >= tran_delay + tran_time:
            return v_next
        return v_prev + ((v_next - v_prev) * (t - tran_delay)) / tran_time

    times = sorted({0.0, tran_delay, tran_delay + tran_time, end_t,
                    *win_a, *win_b})
    return [VoltKnot(t, v_at(t)) for t in times]


def _range_total(rg: WalkRange) -> float:
    return rg.qFast + rg.qLeak + sum(rg.qBranch)


def _gap_ranges_for(win_a: List[float], win_b: List[float], end_t: float,
                    mk: Callable[[float, float], WalkRange]) -> List[WalkRange]:
    """Диапазоны пропусков: [0, a_1], между окнами, [b_N, endT]."""
    out: List[WalkRange] = []
    if win_a[0] > 0:
        out.append(mk(0.0, win_a[0]))
    for j in range(len(win_a) - 1):
        if win_a[j + 1] > win_b[j]:
            out.append(mk(win_b[j], win_a[j + 1]))
    if end_t > win_b[-1]:
        out.append(mk(win_b[-1], end_t))
    return out


def _new_run_id() -> str:
    return "run-" + _uuid.uuid4().hex[:12]


# ============================== Шаговые движки офлайн-модели (v1.8.0) ==============================
# execute_measurement был монолитом (664 строки, цикломатическая сложность ~104):
# шаговые движки вынесены в МОДУЛЬНЫЕ функции с ЯВНЫМ контекстом _StepEngine.
# Поведение не изменилось: журнал/анализ эталонных прогонов до и после выноса
# совпадают байт-в-байт (сверка встроена в --self-check «эталонный прогон»).


@dataclass
class _StepEngine:
    """Контекст шага офлайн-модели: всё, чем живут QS- и ВЧ-шаги (без if-лестниц:
    конфигурация, DUT, расписание окон, шум SMU, опции анализа, PRNG)."""

    cfg: MeasurementConfig
    dut: DutModel
    win_a: List[float]
    win_b: List[float]
    n_win: int
    is_proto_b: bool
    eff_tail_points: int
    options: AnalyzeOptions
    rng: Callable[[], float]
    noise_offset: float
    noise_ui: Callable[[float], float]

    def mk_range(self, left: float, right: float) -> WalkRange:
        return WalkRange(left, right, 0.0, [0.0] * len(self.dut.branches), 0.0)


def _run_qs_step(ctx: _StepEngine, direction: str, k: int, v_prev: float, v_next: float,
                 pre_settled: bool, state: ModelState,
                 tail_b_history: List[float]) -> Tuple[StepResult, ModelState, Optional[str]]:
    """Один QS-шаг (типы qs/qs_hf — строки таблицы MEASUREMENT_TYPE_TABLE):
    апертуры с шумом SMU, истинное значение модели (§13), анализ (хвост,
    пропуски, подгонка), флаги шага и условия остановки §7.3. Состояние DUT
    входит и выходит ЯВНО (последовательностью ведёт вызывающий)."""
    cfg, dut = ctx.cfg, ctx.dut
    win_a, win_b, n_win = ctx.win_a, ctx.win_b, ctx.n_win
    is_proto_b, eff_tail_points = ctx.is_proto_b, ctx.eff_tail_points
    analysis_options, rng = ctx.options, ctx.rng
    noise_offset, noise_ui = ctx.noise_offset, ctx.noise_ui
    mk_range = ctx.mk_range
    # state — входной параметр; состояние после шага возвращается вызывающему
    dv = v_next - v_prev
    v_mid = (v_prev + v_next) / 2
    end_t = (max(win_b[-1], cfg.tranDelay_s + cfg.tranTime_s) if is_proto_b
             else cfg.trigInterval_s)

    knots = build_step_knots(v_prev, v_next, cfg.tranDelay_s, cfg.tranTime_s,
                             end_t, win_a, win_b)
    ap_ranges = [mk_range(aj, win_b[j]) for j, aj in enumerate(win_a)]
    gap_ranges = _gap_ranges_for(win_a, win_b, end_t, mk_range)
    initial_gap_range = gap_ranges[0] if win_a[0] > 0 else None
    walk = walk_profile(knots, state, ap_ranges + gap_ranges, dut)
    state_after = walk.stateEnd

    # ---- Измерение апертур (шум + offset прибора, диапазон, комплаенс) ----
    apertures: List[ApertureRecord] = []
    i_meas_arr: List[float] = []
    u_i_arr: List[float] = []
    step_flags: set = set()
    for j in range(n_win):
        dt = win_b[j] - win_a[j]
        i_avg_true = _range_total(ap_ranges[j]) / dt
        i_meas = i_avg_true + noise_offset + gauss(rng) * noise_ui(abs(i_avg_true))
        u_i_rec = noise_ui(abs(i_meas))
        _range, overload = pick_range(abs(i_meas), cfg)
        status = "OK"
        if overload:
            status = "OVLD"
            step_flags.add("RANGE_OVERLOAD")
        if abs(i_meas) > cfg.iCompliance_A:
            status = "COMP"
            step_flags.add("COMPLIANCE_EXCEEDED")
        i_meas_arr.append(i_meas)
        u_i_arr.append(u_i_rec)
        apertures.append(ApertureRecord(j + 1, win_a[j], win_b[j], i_meas, 0.0, u_i_rec, status))

    # ---- Истинное значение модели (§13: разложение заряда перехода) ----
    q_fast_total = fast_charge(v_next, dut) - fast_charge(v_prev, dut)
    q_branch_total = [br.c_F * ((state_after.x[m] if m < len(state_after.x) else 0) -
                                (state.x[m] if m < len(state.x) else 0))
                      for m, br in enumerate(dut.branches)]
    q_eq_branches = sum(br.c_F * (v_next - v_prev) for br in dut.branches)
    q_total = q_fast_total + q_eq_branches
    q_registered = sum(_range_total(rg) for rg in ap_ranges)
    q_in_gaps = sum(rg.qFast + sum(rg.qBranch) for rg in gap_ranges)
    truth = TruthInfo(
        qFast_C=q_fast_total, qBranch_C=q_branch_total, qLeak_C=walk.qLeak,
        qRegistered_C=q_registered, qInGaps_C=q_in_gaps, qTotal_C=q_total,
        cSecTrue_F=q_total / dv,
    )

    # ---- Анализ ----
    u_dt = [(cfg.uClockRel * (win_b[j] - win_a[j]) if cfg.uClockRel > 0 else 0.0)
            for j in range(n_win)]
    u_leak_ind = [0.0] * n_win

    if is_proto_b:
        base_input = StepAnalysisInput(
            a=win_a[:], b=win_b[:], i=i_meas_arr[:], uI=u_i_arr[:],
            leak=[0.0] * n_win, uLeakInd=u_leak_ind[:], uDt=u_dt,
            preSettled=pre_settled, dv=dv, vBefore=v_prev, vAfter=v_next,
            options=analysis_options,
        )
        leak = [0.0] * n_win
        if cfg.backgroundMode in ("mean_tail", "linear_tail"):
            pass1 = analyse_step(replace(base_input,
                options=replace(analysis_options, model="none")))
            p1bad = any(f.startswith("DATA_INVALID") for f in pass1.flags)
            if not p1bad and math.isfinite(pass1.tailB):
                if cfg.backgroundMode == "mean_tail":
                    leak = [pass1.tailB] * n_win
                else:
                    t_mean = sum((win_a[j] + win_b[j]) / 2
                                 for j in range(n_win - eff_tail_points, n_win)) / eff_tail_points
                    leak = [pass1.tailB + pass1.tailS * ((win_a[j] + win_b[j]) / 2 - t_mean)
                            for j in range(n_win)]
        elif cfg.backgroundMode == "blank":
            step_flags.add("BLANK_UNAVAILABLE")
        for j in range(n_win):
            apertures[j].i_background_A = leak[j]
        analysis = analyse_step(replace(base_input, leak=leak[:]))
    else:
        # Протокол A: одиночное окно, Kuhn C = |Ī/r|; анализ хвоста неприменим.
        if cfg.backgroundMode != "none":
            step_flags.add("BACKGROUND_UNAVAILABLE")
        r = dv / cfg.trigInterval_s
        dt = win_b[0] - win_a[0]
        q_obs = i_meas_arr[0] * dt
        u_q = u_i_arr[0] * dt
        analysis = StepAnalysisOutput(
            qObs=q_obs, uQ=u_q, qGapModel=0.0, qGapBound=0.0, qCorrected=q_obs,
            cSec=abs(i_meas_arr[0] / r), uC=u_i_arr[0] / abs(r),
            tailB=0.0, tailS=0.0, tailUB=0.0, tailUS=0.0, tailOk=True,
            gaps=[], gapDuration=0.0, fit=None, flags=[],
            usableForPair=pre_settled,
        )

    # ---- Флаги шага ----
    flags = list(dict.fromkeys(list(analysis.flags) + sorted(step_flags)))
    if not pre_settled and "PRECONDITION_NOT_CONFIRMED" not in flags:
        flags.append("FIRST_STEP_DIAGNOSTIC")
    initial_gap = win_a[0] - (cfg.tranDelay_s + cfg.tranTime_s)
    if initial_gap > 0:
        flags.append("MISSED_START")
    elif (win_a[0] > 0 and initial_gap_range is not None and
          abs(initial_gap_range.qFast) > 0.5 * abs(q_fast_total)):
        flags.append("MISSED_START")
    if win_a[0] > 0:
        flags.append("INITIAL_GAP_PRESENT")
    flags = list(dict.fromkeys(flags))

    step = StepResult(
        step=k, direction=direction, vBefore_V=v_prev, vAfter_V=v_next,
        vMid_V=v_mid, dv_V=dv, preSettled=pre_settled, apertures=apertures,
        gaps_s=analysis.gaps, gapDuration_s=analysis.gapDuration,
        qObs_C=analysis.qObs, uQ_C=analysis.uQ,
        qGapModel_C=analysis.qGapModel, qGapBound_C=analysis.qGapBound,
        qCorrected_C=analysis.qCorrected, cSec_F=analysis.cSec, uC_F=analysis.uC,
        tailB_A=analysis.tailB, tailS_A_s=analysis.tailS,
        tailUB_A=analysis.tailUB, tailUS_A_s=analysis.tailUS, tailOk=analysis.tailOk,
        fit=analysis.fit, wPort_J=walk.wPort, dU_J=walk.dU,
        dissipated_J=walk.dissipated, energyResidual_J=walk.residual,
        flags=flags, usableForPair=analysis.usableForPair, truth=truth,
    )
    if not is_proto_b:
        r = dv / cfg.trigInterval_s
        step.kuhn = KuhnInfo(
            iMeas_A=i_meas_arr[0], rampRate_Vps=r,
            cKuhn_F=abs(i_meas_arr[0] / r),
            cKuhnLeakCorrected_F=abs((i_meas_arr[0] - apertures[0].i_background_A) / r),
            apertureStart_s=win_a[0],
        )

    # ---- Условия остановки §7.3 ----
    tail_b_history.append(abs(analysis.tailB))
    stop: Optional[str] = None
    if "RANGE_OVERLOAD" in step_flags:
        stop = "OVERLOAD"
    elif "COMPLIANCE_EXCEEDED" in step_flags:
        stop = "COMPLIANCE"
    else:
        # Грубый легаси-стоп «рост утечки» ЗАМЕНЯЕТСЯ защитой-разворотом, когда
        # защита включена: блокировка недопустима (сорвёт измерение или
        # оставит DUT под смещением) — вместо неё работает детектор
        # производной с разворотом рампы. При выключенной защите — прежний
        # стоп §7.3.
        if (not (cfg.protection is not None and cfg.protection.enabled) and
                abs(analysis.tailB) > 10 * cfg.tailLimit_A and len(tail_b_history) >= 3):
            L = len(tail_b_history)
            if tail_b_history[L - 3] < tail_b_history[L - 2] < tail_b_history[L - 1]:
                stop = "BREAKDOWN_OR_LEAKAGE_GROWTH"
        if not stop and is_proto_b:
            # Неустойчивость: знакочередующиеся остатки хвоста ≥ 5 окон подряд.
            prev_sign = 0
            alt = 0
            max_alt = 0
            t_mean = sum((win_a[j] + win_b[j]) / 2
                         for j in range(n_win - eff_tail_points, n_win)) / eff_tail_points
            for j in range(n_win - eff_tail_points, n_win):
                yj = i_meas_arr[j] - apertures[j].i_background_A
                uj = u_i_arr[j]
                res = yj - (analysis.tailB + analysis.tailS * ((win_a[j] + win_b[j]) / 2 - t_mean))
                if abs(res) > 2 * uj:
                    sg = 1 if res > 0 else -1
                    if sg == prev_sign:
                        alt = 1
                    else:
                        alt = 1 if prev_sign == 0 else alt + 1
                    prev_sign = sg
                    max_alt = max(max_alt, alt)
                else:
                    prev_sign = 0
                    alt = 0
            if max_alt >= 5:
                stop = "INSTABILITY"
        if not stop:
            q_missed = (initial_gap_range.qFast + sum(initial_gap_range.qBranch)
                        if initial_gap_range is not None else 0.0)
            if initial_gap > 0 and abs(q_missed) > (cfg.convergencePct / 100) * abs(q_total):
                stop = "TIMING_LOSS"
        if not stop and cfg.stopOnTailFail and not analysis.tailOk:
            stop = "TAIL_NOT_SETTLED"

    return step, state_after, stop


def _run_hf_bias_step(ctx: _StepEngine, run: RunResult, direction: str, k: int,
                      v_prev: float, v_next: float, pre_settled: bool,
                      state: ModelState, e712: E712Config,
                      extra_dwell_s: float) -> Tuple[StepResult, ModelState]:
    """Шаг типа «ВЧ со смещением» (hf_bias — строка таблицы типов).

    Рампу ведёт B2910BL (smu_bias=True), QS-ток НЕ измеряется (qs=False):
    апертур и анализа нет ПО ОПРЕДЕЛЕНИЮ ТИПА — флаг HF_ONLY_STEP, пригодность
    для пар отключена. Профиль шага: переход (tranDelay + tranTime) + выдержка
    плато ВЧ (2·tbound + n·cycleTime + extraDwell); на плато — ВЧ-записи Е7-12
    (ОБЩАЯ hf_records_for_plateau всех hf-строк таблицы). Возвращает состояние
    ПОСЛЕ выдержки плато (ветви релаксируют и во время ВЧ-измерений)."""
    cfg, dut = ctx.cfg, ctx.dut
    mk_range = ctx.mk_range
    rng = ctx.rng
    r_bias = e712.rBias_ohm
    n_hf = max(1, int(e712.averages))
    t_hold = (2 * e712.timeBoundS_s + n_hf * e712.cycleTime_s
              + extra_dwell_s)
    tran_end = cfg.tranDelay_s + cfg.tranTime_s
    plateau_start = tran_end
    plateau_end = tran_end + t_hold
    # Переход v_prev → v_next — точное распространение состояния (§7).
    knots_tran = [VoltKnot(0.0, v_prev), VoltKnot(cfg.tranDelay_s, v_prev),
                  VoltKnot(tran_end, v_next)]
    walk_tran = walk_profile(knots_tran, state, [], dut)
    state_tran = walk_tran.stateEnd
    # Выдержка плато: релаксация при v_next во время ВЧ-измерений.
    knots_hold = [VoltKnot(0.0, v_next), VoltKnot(t_hold, v_next)]
    walk_hold = walk_profile(knots_hold, state_tran, [mk_range(0.0, t_hold)], dut)
    state_plateau = walk_hold.stateEnd
    # Концы шага (§11 --derive-voltage): V_DUT = V_S − R·I_bias
    _, i_bef, vd_bef = bias_endpoint(dut, state.x, v_prev, r_bias)
    _, i_aft, vd_aft = bias_endpoint(dut, state_tran.x, v_next, r_bias)
    _, i_hf, vd_hf = bias_endpoint(dut, state_plateau.x, v_next, r_bias)
    step = StepResult(
        step=k, direction=direction,
        vBefore_V=vd_bef, vAfter_V=vd_aft,
        vMid_V=(vd_bef + vd_aft) / 2.0, dv_V=vd_aft - vd_bef,
        preSettled=pre_settled, apertures=[], gaps_s=[], gapDuration_s=0.0,
        qObs_C=0.0, uQ_C=0.0, qGapModel_C=0.0, qGapBound_C=0.0,
        qCorrected_C=0.0, cSec_F=0.0, uC_F=0.0,
        tailB_A=0.0, tailS_A_s=0.0, tailUB_A=0.0, tailUS_A_s=0.0,
        tailOk=True, fit=None,
        wPort_J=walk_tran.wPort + walk_hold.wPort,
        dU_J=walk_tran.dU + walk_hold.dU,
        dissipated_J=walk_tran.dissipated + walk_hold.dissipated,
        energyResidual_J=walk_tran.residual + walk_hold.residual,
        flags=["HF_ONLY_STEP"], usableForPair=False,
        vSourceBefore_V=v_prev, vSourceAfter_V=v_next,
        iBiasBefore_A=i_bef, iBiasAfter_A=i_aft, rBias_ohm=r_bias,
        hf=hf_records_for_plateau(
            run.label, direction, k, dut, e712, rng,
            vd_hf, vd_aft, plateau_start, plateau_end))
    if any(not r_.insidePlateau for r_ in step.hf):
        step.flags.append("HF_NOT_ON_PLATEAU")
    # §11: дрейф V_DUT на плато против конца шага — без QS-апертур
    # сравнение с ΔV шага не определено — метка по дрейфу плато (шаг 1 мВ).
    if step.hf and abs(step.hf[0].vdcDiff_V) > 0.01 * max(abs(step.dv_V), 1e-3):
        step.flags.append("HF_DC_MISMATCH")
    # Состояние на следующий шаг — после выдержки плато.



def _attach_hf_plateau(step: StepResult, run: RunResult, ctx: _StepEngine, e712: E712Config,
                       branch, k: int, state_before: ModelState, state_after: ModelState,
                       v_prev: float, v_next: float, extra_dwell_s: float,
                       is_guard: bool) -> ModelState:
    """Совмещённый опыт QS+HF (METHOD.pdf): ВЧ-записи Е7-12 на плато QS-шага.

    (таблица типов: qs=True и hf=True — нойзшейпинг 1 МГц; запись ВЧ — ОБЩАЯ
    hf_records_for_plateau всех hf-строк таблицы). Возвращает состояние ПОСЛЕ
    выдержки плато (ветви релаксируют и во время ВЧ-измерений)."""
    cfg, dut = ctx.cfg, ctx.dut
    win_a, win_b = ctx.win_a, ctx.win_b
    rng = ctx.rng
    r_bias = e712.rBias_ohm
    n_hf = max(1, int(e712.averages))
    t_hold = (2 * e712.timeBoundS_s + n_hf * e712.cycleTime_s
              + extra_dwell_s)
    # Концы шага (§11 --derive-voltage): V_DUT = V_S − R·I_bias
    _, i_bef, vd_bef = bias_endpoint(dut, state_before.x, v_prev, r_bias)
    _, i_aft, vd_aft = bias_endpoint(dut, state_after.x, v_next, r_bias)
    # Выдержка плато: ветви релаксируют и во время HF-измерений
    state_plateau = relax_state(state_after, v_next, t_hold, dut)
    _, i_hf, vd_hf = bias_endpoint(dut, state_plateau.x, v_next, r_bias)
    plateau_start = max(win_b[-1], cfg.tranDelay_s + cfg.tranTime_s)
    plateau_end = plateau_start + t_hold
    records = hf_records_for_plateau(
        run.label, branch.direction, k, dut, e712, rng,
        vd_hf, vd_aft, plateau_start, plateau_end)
    step.hf = records
    step.vSourceBefore_V = v_prev
    step.vSourceAfter_V = v_next
    step.iBiasBefore_A = i_bef
    step.iBiasAfter_A = i_aft
    step.rBias_ohm = r_bias
    if r_bias > 0:
        # §11: напряжения — реальные установившиеся напряжения DUT.
        # C_sec = Q/ΔV — БЕЗОПАСНОЕ ДЕЛЕНИЕ ПО ПОСТРОЕНИЮ (v1.5.0):
        # ΔV_DUT в нулевой области шкалы V (|ΔV| < МЗР) замещается
        # знаковым физическим нулём (чуть меньше МЗР, знак сохранён),
        # частное за максимумом шкалы F ограничивается; метки
        # провенанса (DIV_ZERO_REGION/OVERSCALE) — в flags шага.
        step.vBefore_V = vd_bef
        step.vAfter_V = vd_aft
        dv_dut = vd_aft - vd_bef
        step.dv_V = dv_dut
        step.vMid_V = (vd_bef + vd_aft) / 2.0
        step.cSec_F = sdiv(step.qCorrected_C, dv_dut, "V", "F",
                           step.flags, "cSec")
        step.uC_F = sdiv(step.uQ_C, abs(dv_dut), "V", "F",
                         step.flags, "uC")
    if any(not r_.insidePlateau for r_ in records):
        step.flags.append("HF_NOT_ON_PLATEAU")
    vdc_diff = records[0].vdcDiff_V if records else 0.0
    if abs(vdc_diff) > 0.01 * max(abs(step.dv_V), 1e-3):
        step.flags.append("HF_DC_MISMATCH")
    # §5: τ = R·C — доля заряда ступени до первой апертуры RC
    c_tot = fast_capacitance(step.vMid_V, dut) + sum(
        br.c_F for br in dut.branches)
    tau_rc = r_bias * c_tot
    if win_a[0] > 0 and tau_rc > 0:
        missed_frac = -math.expm1(-win_a[0] / tau_rc)
        if missed_frac > cfg.convergencePct / 100.0:
            step.flags.append("RC_INITIAL_GAP_SIGNIFICANT")
    step.flags = list(dict.fromkeys(step.flags))
    c_mean = smean([r_.cP_F for r_ in records], step.flags, "cP")
    g_mean = smean([r_.g_S for r_ in records], step.flags, "gP")
    run.hfCurve.append(HfCurvePoint(
        vdc_V=vd_hf, cP_F=c_mean, g_S=g_mean, direction=branch.direction,
        insidePlateau=all(r_.insidePlateau for r_ in records),
        usable=(step.preSettled and step.usableForPair
                and all(r_.insidePlateau for r_ in records)),
        isGuard=is_guard))
    return state_plateau


@dataclass
class _GuardAction:
    """Решение защиты после шага (детектор производной утечки): мутации шага и
    прогона (флаги, сводки) выполнены; вызывающий исполняет само решение."""
    reversal: bool = False            # однократный разворот рампы (план уже поправлен)
    damaged: bool = False             # вердикт «DUT повреждён» — остановка прогона
    v_onset: Optional[float] = None   # обновлённая граница области пробоя


def _protection_after_step(detector: BreakthroughDetector, step: StepResult, run: RunResult,
                           branch, k: int, v_next: float, det_window: int,
                           branch_step_count: int, v_onset_ref: Optional[float],
                           v_step: float, cfg: MeasurementConfig, rule,
                           is_proto_b: bool, branch_probes: List[BreakthroughProbe],
                           travel_dir: int, reversal_done: bool,
                           branch_plan, bi: int) -> _GuardAction:
    """Защита Е7-12 после шага: телеметрия детектора, значимость, решение.

    Срабатывание → ОДНОКРАТНЫЙ РАЗВОРОТ РАМПЫ, НЕ БЛОКИРОВКА: блокировка либо
    сорвёт измерение без результата, либо оставит DUT под опасным смещением
    (SMU держит последнюю точку). Разворот немедленно возвращает смещение и
    сохраняет результат: прямая ветвь до точки разворота + обратная от неё.
    Вердикт «DUT повреждён» — НЕ по счётчику шагов (широкое мягкое начало
    пробоя законно накрывает окно на спуске), а когда окно ушло ЗА область
    пробоя и производная не успокаивается (управляемое завершение, не блокировка).

    Установившаяся утечка L_k — по таблице типов: QS-шаги (qs/hf_bias) — оценка
    хвоста апертур (протокол B) или ток единственного окна (протокол A), с ней —
    неопределённость оценки: σ(a_p) детектора получает аналитический этаж.
    hf_bias-шаги — ток DC-ветви на конце шага (данные B2910BL: смещение держит
    SMU); апертур нет — аналитического этажа σ нет (нуль)."""
    action = _GuardAction(v_onset=v_onset_ref)
    if rule.qs:
        if is_proto_b:
            i_leak = step.tailB_A
            u_leak = step.tailUB_A
        else:
            i_leak = (step.kuhn.iMeas_A if step.kuhn is not None
                      else (step.apertures[0].i_avg_A if step.apertures else 0.0))
            u_leak = step.apertures[0].u_i_A if step.apertures else 0.0
    else:
        i_leak = step.iBiasAfter_A or 0.0
        u_leak = 0.0
    probe = detector.push(step.vMid_V, i_leak, u_leak)
    branch_probes.append(probe)
    step.protection = probe
    if probe.tripped:
        if "PROTECTION_WINDOW_TRIPPED" not in step.flags:
            step.flags.append("PROTECTION_WINDOW_TRIPPED")
        # Граница области пробоя: срабатывание прямого хода, ближайшее
        # к безопасному концу рампы (для вердикта на обратном ходу).
        if not branch.injected:
            if (action.v_onset is None or
                    abs(step.vMid_V - branch.fromV) < abs(action.v_onset - branch.fromV)):
                action.v_onset = step.vMid_V
        elif action.v_onset is None:
            action.v_onset = step.vMid_V  # деградация на обратном ходу
    if detector.confirmed:
        if not reversal_done:
            # ОДНОКРАТНЫЙ РАЗВОРОТ: прямая ветвь до точки разворота + обратная
            # от неё (штатная пара fwd/rev, начатая раньше).
            run.stopped = True
            run.stopReason = "PROTECTION_REVERSAL"
            if "PROTECTION_REVERSED" not in run.steps[-1].flags:
                run.steps[-1].flags.append("PROTECTION_REVERSED")
            run.protection = ProtectionSummary(
                enabled=True, triggered=True, triggerStep=k,
                triggerV_V=v_next, damaged=False, damagedStep=None,
                probeLog=branch_probes)
            # Остальной план снимается; добавляется обратная ветвь от разворота
            # до безопасного конца — ПОПРАВКА ПЛАНА (amend_reversal, v1.5.0).
            amend_reversal(branch_plan, bi, k, v_next)
            action.reversal = True
        else:
            # Окно ушло ЗА область пробоя и производная не успокаивается:
            # ускоренный возврат уровнями БЕЗ измерений.
            past_onset = window_past_onset(step.vMid_V, action.v_onset,
                                           travel_dir, det_window, v_step)
            grace = max(1, int(round(cfg.protection.detector.confirmWindows)))
            if past_onset and branch_step_count >= grace:
                run.stopped = True
                run.stopReason = "PROTECTION_DUT_DAMAGED"
                if "PROTECTION_DUT_DAMAGED" not in run.steps[-1].flags:
                    run.steps[-1].flags.append("PROTECTION_DUT_DAMAGED")
                run.protection = ProtectionSummary(
                    enabled=True, triggered=True, triggerStep=None,
                    triggerV_V=None, damaged=True, damagedStep=k,
                    probeLog=branch_probes)
                action.damaged = True
    return action


def _loop_areas(runs: List[RunResult]) -> None:
    """Площадь петли ∮V dQ по циклу (прямой + обратный ход, §10) — общий блок
    офлайн- и аппаратного прогонов (v1.8.0: вынос дубликата)."""
    by_cycle: Dict[int, List[RunResult]] = {}
    for r_ in runs:
        by_cycle.setdefault(r_.cycle, []).append(r_)
    for rs in by_cycle.values():
        fwd = next((r_ for r_ in rs if r_.direction == "forward"), None)
        rev = next((r_ for r_ in rs if r_.direction == "reverse"), None)
        if fwd is None or rev is None:
            continue
        path = fwd.steps + rev.steps
        if len(path) < 2:
            continue
        qs: List[float] = []
        q_acc = 0.0
        for st in path:
            qs.append(q_acc)
            q_acc += st.qObs_C
        area = 0.0
        for k in range(len(path)):
            q_next = qs[k + 1] if k + 1 < len(path) else 0.0  # замыкание петли: Q → Q_0
            area += path[k].vMid_V * (q_next - qs[k])
        fwd.loopArea_J = abs(area)
        rev.loopArea_J = abs(area)



def execute_measurement(cfg: MeasurementConfig, dut: DutModel, seed: int = 31,
                        progress: Optional[Callable[[str], bool]] = None,
                        e712: Optional[E712Config] = None,
                        mtype: Optional[str] = None) -> List[RunResult]:
    """Выполнение последовательности (§7): циклы × направления × шаги (офлайн-модель).

    progress(direction_label, ...) — необязательный колбэк после каждого шага;
    возврат False из колбэка немедленно останавливает последовательность
    (кнопка «Стоп» в GUI).

    ТИП ИЗМЕРЕНИЯ — СТРОКА ТАБЛИЦЫ MEASUREMENT_TYPE_TABLE (v1.6.0):
    движок читает роли правила (smu/e712/qs/hf/smu_bias), а не ветвится по
    типам сам. mtype=None — вывод по наличию e712 (qs_hf/qs — прежние
    вызовы). Типы: qs — квазистатическая (B2910BL, Е7-12 обесточен вручную);
    qs_hf — квазистатическая с ВЧ, нойзшейпинг 1 МГц квазистатической
    методики (METHOD.pdf: e712 != None на каждом плато шага — HF-измерения
    Е7-12 (CG, 1 МГц), записи с окнами на плато, реконструкция концов шага
    V_DUT = V_S − R·I_bias (§11 --derive-voltage), состояние ветвей
    релаксирует и через выдержку плато; QS-часть — та же точная аналитика
    (идеальное 4-проводное измерение); влияние 20 кОм — в реконструкции
    концов и диагностике τ=R·C (§2, §5)); hf_zero — ВЧ без смещения (только
    Е7-12, DUT при 0 В, без рампы — отдельный путь _execute_hf_zero);
    hf_bias — ВЧ со смещением: рампу ведёт B2910BL, на каждом плато —
    HF-записи Е7-12, QS-ток НЕ измеряется (апертур и анализа нет —
    шаг без QS по определению типа)."""
    rule = measurement_type_rule(mtype, e712 is not None)
    if rule.hf:
        validate_e712(e712)
    if rule.key == "hf_zero":
        # ВЧ без смещения: рампы и паспорта QS нет по определению типа —
        # отдельный путь (одиночная точка Cp‖Gp при 0 В).
        return _execute_hf_zero(dut, e712, seed=seed, progress=progress)
    validate_config(cfg)
    if rule.qs and rule.hf and cfg.protocol != "aperture_charge":
        raise ValueError("Совмещённый опыт QS+HF требует протокол B "
                         "(aperture_charge): несколько апертурных средних "
                         "на шаг (METHOD §3)")
    rng = mulberry32(seed)
    noise_ui, noise_offset = smu_noise_config(cfg)
    aperture = aperture_from_config(cfg)
    win_a, win_b = aperture_times(cfg)
    n_win = len(win_a)
    is_proto_b = cfg.protocol == "aperture_charge"
    eff_tail_points = min(cfg.tailPoints, n_win)

    # ---- Рампа (вынос + режим задания): период шага из расписания (v1.4.0) ----
    # Период шага: апертуры/переход (§5) + выдержка плато ВЧ (Е7-12, METHOD §9).
    # Таблица типов (v1.6.0): у hf_bias-шагов апертур нет — базовый период
    # шага = переход (tranDelay + tranTime), выдержка плато ВЧ та же.
    n_hf_cfg = max(1, int(e712.averages)) if e712 is not None else 0
    t_hf_hold = (2 * e712.timeBoundS_s + n_hf_cfg * e712.cycleTime_s
                 if e712 is not None else 0.0)
    if rule.qs:
        base_period_s = (max(win_b[-1], cfg.tranDelay_s + cfg.tranTime_s)
                         if is_proto_b else cfg.trigInterval_s)
    else:
        base_period_s = cfg.tranDelay_s + cfg.tranTime_s
    schedule_period_s = base_period_s + t_hf_hold
    ramp_plan = build_ramp_plan(cfg, schedule_period_s)
    v_step = ramp_plan.vStepUsed_V
    extra_dwell_s = ramp_plan.extraDwell_s
    ramp_info = ramp_info_from_plan(ramp_plan)
    # ---- План ветвей с защитой (v1.5.0): семантика ветвей — ТАБЛИЦА
    # DIRECTION_TABLE (вход/выход по якорям рампы, противоположность,
    # метки, цвета); записи типизированы; у каждой ветви — защита
    # (границы физической рампы, вынос, предел системы ±200 В).
    # Якоря: ramp_entry — физическое начало прямого хода (вынос g шагов
    # ЗА vStart), ramp_exit — конец (g шагов ЗА vEnd).
    branch_plan = build_branch_plan(cfg, ramp_plan)

    # Подготовка §7.1: релаксация на preBias; если начальное напряжение первой
    # развёртки (физическое начало рампы с выносом) отличается от preBias —
    # не наблюдаемый переход к нему и повторная выдержка той же длительности
    # (состояние ветвей непрерывно переносится).
    max_tau = max((br.tau_s for br in dut.branches), default=0.0)
    state0 = relax_state(settle_state(cfg.preBias_V, dut), cfg.preBias_V,
                         cfg.preBiasDuration_s, dut)
    first_point = branch_plan.branches[0].fromV   # вход первой ветви плана
    if abs(first_point - cfg.preBias_V) > 1e-12:
        state0 = relax_state(state0, first_point, cfg.preBiasDuration_s, dut)
    prebias_confirmed = (cfg.preBiasDuration_s >= 5 * max_tau and
                         (cfg.settleDIdt_A_s <= 0 or
                          didt_at(state0, first_point, dut) <= cfg.settleDIdt_A_s))

    runs: List[RunResult] = []
    tail_b_history: List[float] = []
    executed_steps = 0
    stop_reason: Optional[str] = None
    state = state0
    interrupted = False

    analysis_options = AnalyzeOptions(
        model=cfg.fitModel, gapMode=cfg.gapMode, gapCurrentBound_A=cfg.gapCurrentBound_A,
        tailPoints=eff_tail_points, tailLimit_A=cfg.tailLimit_A,
        slopeLimit_A_s=cfg.slopeLimit_A_s, kFactor=cfg.kFactor,
        uCurrentCommon_A=cfg.uCurrentCommon_A, uLeakCommon_A=cfg.uLeakCommon_A,
        uClockRel=cfg.uClockRel, uDv_V=cfg.uDv_V,
    )

    def make_run(direction: str, cycle: int) -> RunResult:
        label = DIRECTION_TABLE[direction].label   # метка — данные таблицы
        if cfg.cycles > 1:
            label += f", цикл {cycle}"
        return RunResult(
            id=_new_run_id(), label=label, direction=direction, cycle=cycle,
            protocol=cfg.protocol, config=replace(cfg), dut=replace(dut,
                branches=[DutBranch(b.c_F, b.tau_s) for b in dut.branches]),
            timing=RunTiming(
                tranDelay_s=cfg.tranDelay_s, acqDelay_s=cfg.acqDelay_s,
                tranTime_s=cfg.tranTime_s, interval_s=cfg.trigInterval_s,
                aperture_s=aperture, firstA_s=win_a[0], firstB_s=win_b[0],
                lastB_s=win_b[-1],
                initialGap_s=win_a[0] - (cfg.tranDelay_s + cfg.tranTime_s),
                deadTime_s=cfg.trigInterval_s - aperture,
            ),
            createdAt=datetime.now().astimezone().isoformat(timespec="seconds"),
        )

    ctx = _StepEngine(
        cfg=cfg, dut=dut, win_a=win_a, win_b=win_b, n_win=n_win,
        is_proto_b=is_proto_b, eff_tail_points=eff_tail_points,
        options=analysis_options, rng=rng, noise_offset=noise_offset,
        noise_ui=noise_ui)

    # ---- Защита Е7-12: детектор пробоя по производной утечки (данные B2910BL) ----
    protection_enabled = bool(cfg.protection is not None and cfg.protection.enabled)
    detector = (BreakthroughDetector(cfg.protection.detector)
                if protection_enabled and cfg.protection is not None else None)
    det_window = (max(2, int(round(cfg.protection.detector.windowSteps)))
                  if detector is not None else 0)
    reversal_done = False  # ОДНОКРАТНОСТЬ разворота: дошёл до предпробоя — неминуемый возврат
    # Самая ранняя точка срабатывания прямого хода (ближайшая к безопасному концу):
    # граница области пробоя для вердикта «DUT повреждён» на обратном ходу.
    v_onset_ref: Optional[float] = None

    # ---- Ветви × шаги: ПРОГОН ПО ПЛАНУ (v1.8.0: движки — модульные функции) ----
    bi = 0
    while bi < len(branch_plan.branches) and not stop_reason and not interrupted:
        branch = branch_plan.branches[bi]
        points = branch_plateaus(branch.fromV, branch.toV, v_step)
        run: Optional[RunResult] = None
        # Окно детектора причинное и сбрасывается на границе ветвей: МНК по
        # немонотонной абсциссе бессмыслен.
        if detector is not None:
            detector.reset()
        branch_probes: List[BreakthroughProbe] = []
        branch_step_count = 0
        n_branch_steps = len(points) - 1

        for k in range(n_branch_steps):
            if stop_reason or interrupted:
                break
            v_prev = points[k]
            v_next = points[k + 1]
            # Направление движения ветви (для «окно ушло за область пробоя»)
            travel_dir = 1 if branch.toV >= branch.fromV else -1
            # §7.1/§7.3: первый шаг ветви без отдельной подготовки — false. Вынос
            # рампы лечит и это: первый ОТЧЁТНЫЙ шаг имеет g защитных шагов до себя.
            pre_settled = prebias_confirmed if executed_steps == 0 else k > 0
            state_before = state
            if run is None:
                run = make_run(branch.direction, branch.cycle)
                runs.append(run)
                run.rampInfo = ramp_info
                if branch.injected and branch.reversalFrom is not None:
                    run.reversal = branch.reversalFrom  # метка: ветвь начата защитой
            # Таблица типов: шаг С QS-измерением (qs/qs_hf) или ВЧ-шаг без QS
            # (hf_bias). Движки — модульные, контекст шага — _StepEngine.
            stop: Optional[str] = None
            if rule.qs:
                step, state_after, stop = _run_qs_step(
                    ctx, branch.direction, k, v_prev, v_next, pre_settled,
                    state, tail_b_history)
            else:
                step, state_after = _run_hf_bias_step(
                    ctx, run, branch.direction, k, v_prev, v_next, pre_settled,
                    state, e712, extra_dwell_s)
            state = state_after

            # Защитный шаг рампы: середина вне отчётного участка [V_нач, V_кон]
            is_guard = (ramp_plan.guardSteps > 0 and
                        step_is_guard(v_prev, v_next, ramp_plan.reportedLow_V,
                                      ramp_plan.reportedHigh_V))
            if is_guard:
                step.isGuard = True
                if "RAMP_GUARD" not in step.flags:
                    step.flags.append("RAMP_GUARD")

            # ---- Совмещённый опыт QS+HF (METHOD.pdf): HF на плато шага QS ----
            if e712 is not None and rule.qs:
                state = _attach_hf_plateau(
                    step, run, ctx, e712, branch, k, state_before, state_after,
                    v_prev, v_next, extra_dwell_s, is_guard)
            elif rule.qs and extra_dwell_s > 0:
                # Выдержка плато сверх расписания (режим «шаг и скорость»):
                # DUT релаксирует и во время выдержки. (hf_bias: выдержка уже
                # внутри _run_hf_bias_step — второго раза не нужно.)
                state = relax_state(state_after, v_next, extra_dwell_s, dut)

            run.steps.append(step)
            if rule.qs:
                run.cvCurve.append(CvPoint(
                    vMid_V=step.vMid_V, cSec_F=step.cSec_F, uC_F=step.uC_F,
                    cSecTrue_F=step.truth.cSecTrue_F if step.truth else None,
                    direction=branch.direction, usable=step.usableForPair,
                    isGuard=is_guard,
                ))
            elif step.hf:
                # hf_bias: QS-кривой нет по определению типа — точка только на
                # ВЧ-кривой (Cp‖Gp на плато); C_sec не строится (§9 не нарушается).
                c_mean = smean([r_.cP_F for r_ in step.hf], step.flags, "cP")
                g_mean = smean([r_.g_S for r_ in step.hf], step.flags, "gP")
                run.hfCurve.append(HfCurvePoint(
                    vdc_V=(step.hf[0].vdc_V if step.hf else step.vAfter_V),
                    cP_F=c_mean, g_S=g_mean, direction=branch.direction,
                    insidePlateau=all(r_.insidePlateau for r_ in step.hf),
                    usable=(step.preSettled
                            and all(r_.insidePlateau for r_ in step.hf)),
                    isGuard=is_guard))
            run.wPortTotal_J += step.wPort_J
            run.dUTotal_J += step.dU_J
            run.dissipatedTotal_J += step.dissipated_J
            executed_steps += 1
            branch_step_count += 1
            if progress is not None:
                if not progress(f"{run.label}: шаг {k + 1}/{n_branch_steps}"):
                    interrupted = True
                    stop = "USER_STOP"

            # ---- Защита: непрерывное наблюдение производной утечки (после шага) ----
            if detector is not None and not stop:
                action = _protection_after_step(
                    detector, step, run, branch, k, v_next, det_window,
                    branch_step_count, v_onset_ref, v_step, cfg, rule,
                    is_proto_b, branch_probes, travel_dir, reversal_done,
                    branch_plan, bi)
                v_onset_ref = action.v_onset
                if action.reversal:
                    # ОДНОКРАТНОСТЬ разворота: дошёл до предпробоя — неминуемый возврат
                    reversal_done = True
                    break
                if action.damaged:
                    stop_reason = "PROTECTION_DUT_DAMAGED"
                    break

            if stop:
                stop_reason = stop
                run.stopped = True
                run.stopReason = stop

        # Сводка защиты прогона (телеметрия детектора; для UI), если ещё не заполнена
        if run is not None and run.protection is None:
            run.protection = ProtectionSummary(
                enabled=protection_enabled, triggered=False, triggerStep=None,
                triggerV_V=None, damaged=False, damagedStep=None,
                probeLog=(branch_probes if protection_enabled else []))
        bi += 1

    if interrupted and not stop_reason:
        stop_reason = "USER_STOP"
        if runs:
            runs[-1].stopped = True
            runs[-1].stopReason = "USER_STOP"

    _loop_areas(runs)
    return runs


def _execute_hf_zero(dut: DutModel, e712: E712Config, seed: int = 31,
                     progress: Optional[Callable[[str], bool]] = None) -> List[RunResult]:
    """Тип «ВЧ без смещения» (hf_zero, v1.6.0 — таблица типов): только Е7-12.

    Смещения нет вовсе: НЕ от Е7-12 (никогда) и не от B2910BL (smu=False —
    прибор не участвует, выход обесточен/отключён): DUT покоится при 0 В.
    Одиночная точка Cp‖Gp на несущей 1 МГц с усреднением averages запуск ЗАП
    (записи — ОБЩАЯ hf_records_for_plateau). Рампы, паспорта QS и защиты
    нет по определению типа: движению нет — защищать и останавливать нечего.
    Прогон — один шаг-точка с направлением «hold» (вне DIRECTION_TABLE:
    точки без движения по рампе; подпись — direction_short)."""
    validate_e712(e712)
    rng = mulberry32(seed)
    n_hf = max(1, int(e712.averages))
    t_hold = 2.0 * e712.timeBoundS_s + n_hf * e712.cycleTime_s
    # DUT покоится: равновесие при 0 В + выдержка той же длительности, что и
    # плато ВЧ (ветви релаксируют и во время усреднения — как на плато шага).
    state0 = settle_state(0.0, dut)
    state_plateau = relax_state(state0, 0.0, t_hold, dut)
    r_bias = e712.rBias_ohm
    _, i_bias, vd = bias_endpoint(dut, state_plateau.x, 0.0, r_bias)
    run = RunResult(
        id=_new_run_id(), label="ВЧ без смещения (Е7-12, 1 МГц)", direction="hold",
        cycle=1, protocol="hf", config=MeasurementConfig(),
        dut=replace(dut, branches=[DutBranch(b.c_F, b.tau_s) for b in dut.branches]),
        createdAt=datetime.now().astimezone().isoformat(timespec="seconds"))
    records = hf_records_for_plateau(run.label, "hold", 0, dut, e712, rng,
                                     vd, vd, 0.0, t_hold)
    step = StepResult(
        step=0, direction="hold", vBefore_V=vd, vAfter_V=vd, vMid_V=vd, dv_V=0.0,
        preSettled=True, apertures=[], gaps_s=[], gapDuration_s=0.0,
        qObs_C=0.0, uQ_C=0.0, qGapModel_C=0.0, qGapBound_C=0.0,
        qCorrected_C=0.0, cSec_F=0.0, uC_F=0.0,
        tailB_A=0.0, tailS_A_s=0.0, tailUB_A=0.0, tailUS_A_s=0.0, tailOk=True,
        fit=None, wPort_J=0.0, dU_J=0.0, dissipated_J=0.0, energyResidual_J=0.0,
        flags=["HF_ZERO_BIAS"], usableForPair=False,
        vSourceBefore_V=0.0, vSourceAfter_V=0.0,
        iBiasBefore_A=i_bias, iBiasAfter_A=i_bias, rBias_ohm=r_bias, hf=records)
    run.steps.append(step)
    c_mean = smean([r_.cP_F for r_ in records], step.flags, "cP")
    g_mean = smean([r_.g_S for r_ in records], step.flags, "gP")
    run.hfCurve.append(HfCurvePoint(
        vdc_V=vd, cP_F=c_mean, g_S=g_mean, direction="hold",
        insidePlateau=all(r_.insidePlateau for r_ in records), usable=True))
    run.rBias_ohm = r_bias
    if progress is not None:
        progress("ВЧ без смещения: точка 0 В")
    return [run]


# ============================== Верификация (§6) ==============================

def execute_verification(req: VerificationRequest) -> VerificationResult:
    """Проверка восстановления известного заряда C·ΔV на эталоне
    (конденсатор или RC), одиночный переход 0 → dv_V."""
    t = req.timing
    numeric = [req.cRef_F, req.rRef_ohm, req.dv_V, req.tolerancePct, req.noise_A,
               t.interval_s, t.aperture_s, t.tranDelay_s, t.acqDelay_s, t.tranTime_s, t.count]
    for v in numeric:
        if not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("Верификация: все параметры должны быть конечными числами")
    if req.refType not in ("c", "rc"):
        raise ValueError("Верификация: refType должен быть «c» или «rc»")
    if req.cRef_F <= 0:
        raise ValueError("Верификация: cRef_F должен быть > 0")
    if req.dv_V == 0:
        raise ValueError("Верификация: dv_V не должен быть нулевым")
    if req.tolerancePct <= 0:
        raise ValueError("Верификация: допуск tolerancePct должен быть > 0")
    if req.noise_A < 0:
        raise ValueError("Верификация: шум не может быть отрицательным")
    if req.refType == "rc" and not (req.rRef_ohm > 0):
        raise ValueError("Верификация: для refType = rc требуется rRef_ohm > 0")
    if t.count < 1:
        raise ValueError("Верификация: количество апертур должно быть ≥ 1")
    if t.aperture_s <= 0:
        raise ValueError("Верификация: апертура должна быть > 0")
    if t.interval_s <= 0:
        raise ValueError("Верификация: интервал триггера должен быть > 0")
    if t.aperture_s > t.interval_s:
        raise ValueError("Верификация: апертура превышает интервал триггера (окна перекрываются)")
    if t.tranDelay_s < 0 or t.acqDelay_s < 0:
        raise ValueError("Верификация: задержки не могут быть отрицательными")
    if t.tranTime_s <= 0:
        raise ValueError("Верификация: длительность фронта должна быть > 0")

    if req.refType == "c":
        dut = DutModel(kind="ref_c", label=f"Эталонный конденсатор {req.cRef_F} Ф",
                       c0_F=req.cRef_F)
    else:
        dut = DutModel(kind="ref_rc",
                       label=f"Эталон RC: {req.cRef_F} Ф, R = {req.rRef_ohm} Ом",
                       branches=[DutBranch(req.cRef_F, req.rRef_ohm * req.cRef_F)])

    n = max(1, round(t.count))
    win_a: List[float] = []
    win_b: List[float] = []
    for j in range(1, n + 1):
        aj = (j - 1) * t.interval_s + t.acqDelay_s
        win_a.append(aj)
        win_b.append(aj + t.aperture_s)
    v_prev = 0.0
    v_next = req.dv_V
    end_t = max(win_b[-1], t.tranDelay_s + t.tranTime_s)

    knots = build_step_knots(v_prev, v_next, t.tranDelay_s, t.tranTime_s, end_t, win_a, win_b)

    def mk_range(l: float, r: float) -> WalkRange:
        return WalkRange(l, r, 0.0, [0.0] * len(dut.branches), 0.0)

    ap_ranges = [mk_range(aj, win_b[j]) for j, aj in enumerate(win_a)]
    gap_ranges = _gap_ranges_for(win_a, win_b, end_t, mk_range)
    state0 = settle_state(v_prev, dut)
    walk_profile(knots, state0, ap_ranges + gap_ranges, dut)

    # Шум: постоянная неопределённость noise_A, смещения нет, seed 31.
    rng = mulberry32(31)
    apertures: List[ApertureRecord] = []
    i_meas_arr: List[float] = []
    for j in range(n):
        dt = win_b[j] - win_a[j]
        i_avg_true = _range_total(ap_ranges[j]) / dt
        i_meas = i_avg_true + gauss(rng) * req.noise_A
        i_meas_arr.append(i_meas)
        apertures.append(ApertureRecord(j + 1, win_a[j], win_b[j], i_meas, 0.0,
                                        req.noise_A, "OK"))

    q_recovered = sum(i_meas_arr[j] * (win_b[j] - win_a[j]) for j in range(n))
    q_expected = req.cRef_F * req.dv_V
    error_rel_pct = (q_recovered - q_expected) / q_expected * 100
    pass_ = abs(error_rel_pct) <= req.tolerancePct

    q_registered_true = sum(_range_total(rg) for rg in ap_ranges)
    q_in_gaps = sum(rg.qFast + sum(rg.qBranch) for rg in gap_ranges)
    bad_status = any(ap.status != "OK" for ap in apertures)

    checks = [
        VerificationCheck("Начало изменения напряжения",
                          f"t = {format_seconds(t.tranDelay_s)}, фронт {format_seconds(t.tranTime_s)}",
                          None, ""),
        VerificationCheck("Задержка до первой апертуры", format_seconds(win_a[0]),
                          win_a[0] <= t.tranDelay_s + t.tranTime_s, ""),
        VerificationCheck("Длительность апертуры / вес", format_seconds(t.aperture_s),
                          t.aperture_s > 0, ""),
        VerificationCheck("Мёртвое время между апертурами",
                          format_seconds(t.interval_s - t.aperture_s), None,
                          "период таймера ≠ апертура (§6)"),
        VerificationCheck("Перегрузка / compliance",
                          "обнаружены" if bad_status else "не обнаружены", not bad_status, ""),
        VerificationCheck("Восстановление известного заряда C·ΔV",
                          f"{error_rel_pct:.3e} %", pass_, ""),
        VerificationCheck("Заряд в пропусках (истинное значение)", format_coulombs(q_in_gaps), None,
                          "если ≠ 0 — часть заряда не зарегистрирована"),
    ]

    return VerificationResult(
        apertures=apertures, qExpected_C=q_expected, qRecovered_C=q_recovered,
        qRegisteredTrue_C=q_registered_true, qInGaps_C=q_in_gaps,
        errorRelPct=error_rel_pct, tolerancePct=req.tolerancePct, pass_=pass_,
        checks=checks,
        timing=RunTiming(
            tranDelay_s=t.tranDelay_s, acqDelay_s=t.acqDelay_s, tranTime_s=t.tranTime_s,
            interval_s=t.interval_s, aperture_s=t.aperture_s,
            firstA_s=win_a[0], firstB_s=win_b[0], lastB_s=win_b[-1],
            initialGap_s=win_a[0] - (t.tranDelay_s + t.tranTime_s),
            deadTime_s=t.interval_s - t.aperture_s,
        ),
    )

# ============================== Генератор SCPI (порт scpi.ts) ==============================
#
# Команды сверены с документами foundation:
#  * quasi_static_cv_B2910BL.md (минимальная последовательность sweep);
#  * B2900B-BL Programming Guide, Edition 1:
#      :SENS:FUNC / :SENS:REM / :SENS:CURR:PROT / :SENS:CURR:RANG:AUTO /
#      :SENS:CURR:NPLC / :SOUR:FUNC:MODE / :SOUR:VOLT:MODE SWE|FIX /
#      :SOUR:VOLT:STAR|STOP|STEP|POIN / :SOUR:SWE:DIR|STA|SPAC|RANG /
#      :SOUR:VOLT (уровень) / :SOUR:VOLT:TRIG (уровень по триггеру) /
#      :TRIG:SOUR TIM / :TRIG:TIM / :TRIG:COUN / :TRIG:TRAN:DEL / :TRIG:ACQ:DEL /
#      :SYST:TIME:TIM:COUN:RES:AUTO / :OUTP / :INIT:IMM / *WAI /
#      :FETC:ARR:CURR? / *CAL? / *TST?
#  Autozero и измерительные фильтры — сверять по SCPI Command Reference (§14 №7).
#
# РАМПА С ВЫНОСОМ (v1.4.0): физическая развёртка шире отчётного участка
# [V_нач, V_кон] на guardSteps шагов с каждой стороны (RampConfig):
# скользящее среднее и скорость на границах полны, а не усечены. Защитные
# шаги помечаются в комментариях скрипта и в журнал идут с isGuard.
#
# ЗАЩИТА Е7-12 (пробой DUT): в пошаговом режиме (протокол B) после КАЖДОГО шага
# управляющая программа читает токи, оценивает установившуюся утечку (хвост
# апертур) и ведёт причинный детектор: МНК-полином I(V) порядка 2/3 по окну
# windowSteps шагов; срабатывание = a_p > k·σ(a_p); подтверждение
# confirmWindows окон подряд → ОДНОКРАТНЫЙ РАЗВОРОТ рампы (не блокировка).


def _schedule_period_of(cfg: MeasurementConfig, e712: Optional[E712Config] = None) -> float:
    """Период шага из расписания (тот же, что в движке): апертуры + выдержка плато ВЧ."""
    _wa, wb = aperture_times(cfg)
    is_proto_b = cfg.protocol == "aperture_charge"
    t_hf_hold = (2 * e712.timeBoundS_s + max(1, int(e712.averages)) * e712.cycleTime_s
                 if e712 is not None else 0.0)
    return ((max(wb[-1], cfg.tranDelay_s + cfg.tranTime_s) if is_proto_b
             else cfg.trigInterval_s) + t_hf_hold)


def _ramp_context(cfg: MeasurementConfig, direction: str,
                  e712: Optional[E712Config] = None) -> Tuple[RampPlan, List[float]]:
    """План рампы и точки ветви (с выносом guardSteps шагов за обе границы).

    Точки ветви — по ПЛАНУ ВЕТВЕЙ (build_branch_plan): правило таблицы
    DIRECTION_TABLE знает якоря входа/выхода — ни одного тернарника по
    направлению."""
    plan = build_ramp_plan(cfg, _schedule_period_of(cfg, e712))
    branch_plan = build_branch_plan(cfg, plan)
    rule = DIRECTION_TABLE[direction]
    from_v = branch_plan.anchors[rule.entry]
    to_v = branch_plan.anchors[rule.exit]
    return plan, branch_plateaus(from_v, to_v, plan.vStepUsed_V)


def _ramp_header_lines(plan: RampPlan) -> List[str]:
    """Комментарий-шапка рампы: режим, скорость, вынос, отчётный участок."""
    out = ["' === РАМПА (явный выбор режима задания) ==="]
    if plan.mode == "rate":
        out.append(f"' Режим «скорость — вход»: {fmt_scpi(plan.requestedRate_V_per_s)} В/с; "
                   "ΔV = скорость × период шага")
        out.append(f"'   период шага (расписание) = {fmt_scpi(plan.stepPeriod_s)} с → "
                   f"ΔV = {fmt_scpi(plan.vStepUsed_V)} В (производная)")
    else:
        out.append(f"' Режим «шаг и скорость — входы»: ΔV = {fmt_scpi(plan.vStepUsed_V)} В, "
                   f"скорость {fmt_scpi(plan.requestedRate_V_per_s)} В/с")
        out.append(f"'   требуемый период = ΔV/скорость = "
                   f"{fmt_scpi(plan.vStepUsed_V / plan.requestedRate_V_per_s)} с; "
                   f"расписание {fmt_scpi(plan.stepPeriod_s)} с"
                   + ("" if plan.rateAchieved else
                      " → фактическая скорость НИЖЕ заданной (расписание длиннее)"))
    out.append(f"' Фактическая скорость: {fmt_scpi(plan.achievedRate_V_per_s)} В/с")
    out.append(f"' ВЫНОС: {plan.guardSteps} шагов за отчётный участок "
               f"[{fmt_scpi(plan.reportedLow_V)} … {fmt_scpi(plan.reportedHigh_V)}] В → "
               f"физическая рампа [{fmt_scpi(plan.physicalLow_V)} … "
               f"{fmt_scpi(plan.physicalHigh_V)}] В")
    out.append("' Зачем: скользящее среднее (центрированное окно) и скорость на ГРАНИЦАХ отчётного")
    out.append("' участка должны быть полны — без выноса измерение у границ искажено. Защитные шаги")
    out.append("' исполняются и измеряются (окно без них неполно), в журнал идут с признаком isGuard.")
    if plan.clippedLow or plan.clippedHigh:
        out.append(f"' ! Вынос ограничен пределом системы ±{fmt_scpi(SYSTEM_V_LIMIT_V)} В "
                   "(METHOD §12) — окно СС на границе усечено")
    out.append("")
    return out


def _protection_header_lines(cfg: MeasurementConfig) -> List[str]:
    """Комментарий-шапка защиты Е7-12 (детектор + разворот + вердикт)."""
    out = ["' === ЗАЩИТА Е7-12 (пробой DUT) — ПО ДАННЫМ SMU, только программная ===",
           "' Аппаратная защита в ВЧ-тракте невозможна (любой элемент на 1 МГц искажает измерение",
           "' либо сложнее самого Е7-12). Единственный датчик DC-утечки — B2910BL: у Е7-12 защиты нет,",
           "' di/dt при пробое DUT на 1 МГц пропускает огромный ток через мосты и губит прибор.",
           "' Поэтому ограничение тока предусмотрено ЗАРАНЕЕ — программной политикой разворота."]
    pr = cfg.protection
    if pr is None or not pr.enabled:
        out += ["' !!! ЗАЩИТА ВЫКЛЮЧЕНА (protection.enabled = false) — по решению оператора.", ""]
        return out
    d = pr.detector
    out += [
        "' Детектор (после КАЖДОГО шага, непрерывно): установившаяся утечка L_k = оценка хвоста апертур;",
        f"'   причинное окно {d.windowSteps} шагов (только прошедшие измерения — будущее ждать нельзя);",
        f"'   МНК-полином I(V) порядка {d.order} (пробой — НЕлинейный процесс: 2-я/3-я производная, не 1-я);",
        f"'   срабатывание окна = a_{d.order} > {fmt_scpi(d.significance_k)}·σ(a_{d.order}) (σ — стандартная ошибка из остатков МНК:",
        "'   самонормировка под шум — аналитический порог под каждый DUT не нужен); линейная утечка a₂≈0 — не срабатывает;",
        f"'   подтверждение {d.confirmWindows} окнами подряд — устойчивость к случайным шумам.",
        "' СРАБОТОВАНИЕ → ОДНОКРАТНЫЙ РАЗВОРОТ РАМПЫ, НЕ БЛОКИРОВКА: блокировка либо сорвёт измерение",
        "' без результата, либо оставит DUT под опасным смещением (SMU держит последнюю точку).",
        "' Разворот немедленно возвращает смещение и сохраняет результат: прямая ветвь до точки",
        "' разворота + обратная от неё. Вердикт «DUT повреждён» — когда окно ушло ЗА область",
        "' пробоя (ниже самой ранней точки срабатывания прямого хода на ширину окна), а производная",
        "' не успокаивается и там: ускоренный возврат уровнями БЕЗ измерений (управляемое",
        "' завершение, не блокировка).",
        "' σ(a_p) — из остатков МНК ПЛЮС аналитический этаж от неопределённости оценки утечки u(L_k):",
        "' при малом числе степеней свободы остаточная оценка случайно занижается и даёт ложные",
        "' срабатывания на шуме; этаж это исключает.",
        "' ВЧ-измерения (ЗАП Е7-12) продолжаются на плато обратной ветви; при вердикте — прекращаются.",
        "",
    ]
    return out


def _guard_comment(plan: RampPlan, v_prev: float, v_next: float) -> str:
    """Пометка защитного шага в комментариях скрипта."""
    mid = (v_prev + v_next) / 2
    outside = mid < plan.reportedLow_V - 1e-9 or mid > plan.reportedHigh_V + 1e-9
    if not outside:
        return ""
    return (f"  ' [ЗАЩИТНЫЙ ШАГ — вне отчётного участка {fmt_scpi(plan.reportedLow_V)}…"
            f"{fmt_scpi(plan.reportedHigh_V)} В; в журнал с isGuard]")

@dataclass
class ScpiCommandDoc:
    cmd: str
    comment: str


def _nplc_of(cfg: MeasurementConfig) -> Tuple[float, str]:
    """:SENS:CURR:NPLC — число периодов сети; апертура пересчитывается через
    фактическую частоту сети (§5)."""
    aperture = aperture_from_config(cfg)
    nplc = cfg.nplc if cfg.apertureMode == "nplc" else aperture * cfg.lineFreq_Hz
    return (round(nplc * 1e6) / 1e6,
            f"апертура ≈ {aperture * 1e3:.4g} мс при {cfg.lineFreq_Hz:g} Гц")


def _protocol_a(cfg: MeasurementConfig, direction: str,
                e712: Optional[E712Config] = None) -> Tuple[List[str], List[ScpiCommandDoc]]:
    """Протокол A — линейная развёртка (метод Куна на staircase sweep).

    Развёртка — ФИЗИЧЕСКАЯ рампа с выносом guardSteps шагов за отчётный
    участок: точки за границами [V_нач, V_кон] — ЗАЩИТНЫЕ (isGuard)."""
    nplc, nplc_note = _nplc_of(cfg)
    plan, points = _ramp_context(cfg, direction, e712)
    n_points = len(points)
    rev = direction == "reverse"
    lines: List[str] = []

    lines += ["*RST", "*CLS", ":OUTP OFF", ""]
    lines += ["' --- Измерение тока (quasi_static_cv_B2910BL.md)",
              ':SENS:FUNC "CURR"',
              ":SENS:REM ON  ' 4-проводная схема; для 2-проводной — OFF (§4)",
              f":SENS:CURR:PROT {fmt_scpi(cfg.iCompliance_A)}  ' compliance: по DUT, не по максимуму SMU (§4)"]
    if cfg.iRangeMode == "auto":
        lines.append(":SENS:CURR:RANG:AUTO ON")
    else:
        lines.append(f":SENS:CURR:RANG {fmt_scpi(cfg.iRange_A)}  ' фиксированный диапазон")
    lines.append(f":SENS:CURR:NPLC {fmt_scpi(nplc)}  ' {nplc_note}")
    lines.append("")
    lines += _ramp_header_lines(plan)
    lines += ["' --- Источник напряжения: линейная развёртка (физическая рампа с выносом)",
              ":SOUR:FUNC:MODE VOLT",
              ":SOUR:VOLT:MODE SWE"]
    if rev:
        lines += [f":SOUR:VOLT:STAR {fmt_scpi(points[-1])}",
                  f":SOUR:VOLT:STOP {fmt_scpi(points[0])}",
                  ":SOUR:SWE:DIR DOWN  ' обратный ход (от физического конца к началу)"]
    else:
        lines += [f":SOUR:VOLT:STAR {fmt_scpi(points[0])}",
                  f":SOUR:VOLT:STOP {fmt_scpi(points[-1])}",
                  ":SOUR:SWE:DIR UP  ' прямой ход (от физического начала к концу)"]
    lines += [f":SOUR:VOLT:STEP {fmt_scpi(plan.vStepUsed_V)}  ' ΔV "
               + ("(производный: скорость × период)" if plan.mode == "rate" else "(задан)"),
              f":SOUR:VOLT:POIN {n_points}  ' точек: отчётные + защитные "
              f"(вынос {plan.guardSteps} шагов с каждой стороны)",
              ":SOUR:SWE:SPAC LIN  ' линейный шаг",
              ":SOUR:SWE:RANG FIX  ' диапазон источника не менять на развёртке",
              "",
              "' --- Триггерная модель: таймер, период точки = период ступени",
              ":TRIG:SOUR TIM",
              f":TRIG:TIM {fmt_scpi(cfg.trigInterval_s)}  ' T; скорость развёртки "
              f"r = ΔV/T = {fmt_scpi(plan.achievedRate_V_per_s)} В/с",
              f":TRIG:COUN {n_points}  ' точек развёртки",
              f":TRIG:TRAN:DEL {fmt_scpi(cfg.tranDelay_s)}",
              ""]
    lines += _protection_header_lines(cfg)
    lines += ["' ВНИМАНИЕ: аппаратная развёртка SWE необратима посреди — защита-разворот требует",
              "' пошагового управления (протокол B); для протокола A решение принимается по :FETC",
              "' после развёртки. Совмещённый опыт QS+HF (Е7-12) требует протокол B (METHOD §3).",
              "",
              ":OUTP ON",
              ":INIT:IMM",
              "*WAI",
              ":FETC:ARR:CURR?  ' массив токов: C_i = |I_i/(ΔV/T)| (Кун на staircase)",
              "' --> точки за границами [V_нач, V_кон] — ЗАЩИТНЫЕ: в отчёт не включать (isGuard в журнале §13)",
              ":OUTP OFF"]

    commands = [
        ScpiCommandDoc("*RST / *CLS", "сброс и очистка статусов"),
        ScpiCommandDoc(':SENS:FUNC "CURR"', "измеряемая величина — ток"),
        ScpiCommandDoc(":SENS:REM ON", "4-проводная схема (Kelvin); OFF — 2-проводная"),
        ScpiCommandDoc(":SENS:CURR:PROT <А>", "compliance — ограничение тока защиты DUT"),
        ScpiCommandDoc(":SENS:CURR:RANG:AUTO ON | :SENS:CURR:RANG <А>", "диапазон измерения тока"),
        ScpiCommandDoc(":SENS:CURR:NPLC <n>", "интегрирование: n периодов сети (апертура = n/lineFreq)"),
        ScpiCommandDoc(":SOUR:FUNC:MODE VOLT", "источник напряжения"),
        ScpiCommandDoc(":SOUR:VOLT:MODE SWE", "режим развёртки (staircase sweep)"),
        ScpiCommandDoc(":SOUR:VOLT:STAR <В> / :STOP <В> / :STEP <В> / :POIN <n>",
                       "физическая рампа (с выносом) и шаг ΔV"),
        ScpiCommandDoc(":SOUR:SWE:DIR UP|DOWN", "направление (обратный ход)"),
        ScpiCommandDoc(":SOUR:SWE:SPAC LIN", "линейное распределение точек"),
        ScpiCommandDoc(":SOUR:SWE:RANG FIX", "диапазон источника фиксирован на развёртке"),
        ScpiCommandDoc(":TRIG:SOUR TIM", "источник триггера — таймер"),
        ScpiCommandDoc(":TRIG:TIM <с>", "интервал триггера (период ступени T)"),
        ScpiCommandDoc(":TRIG:COUN <n>", "число точек развёртки (отчётные + защитные)"),
        ScpiCommandDoc(":TRIG:TRAN:DEL <с>", "задержка изменения источника от триггера"),
        ScpiCommandDoc(":OUTP ON / :INIT:IMM / *WAI", "запуск и ожидание завершения"),
        ScpiCommandDoc(":FETC:ARR:CURR?", "чтение массива результатов"),
    ]
    return lines, commands


def _protocol_b(cfg: MeasurementConfig, direction: str,
                e712: Optional[E712Config] = None) -> Tuple[List[str], List[ScpiCommandDoc]]:
    """Протокол B — зарядовый (апертурный) регламент §7.2:
    :SOUR:VOLT:TRIG + :FETC:ARR. Рампа — физическая, с выносом guardSteps
    шагов за отчётный участок; после каждого шага — детектор защиты."""
    nplc, nplc_note = _nplc_of(cfg)
    plan, seq = _ramp_context(cfg, direction, e712)
    n_steps = len(seq) - 1
    rev = direction == "reverse"
    lines: List[str] = []

    lines += ["*RST", "*CLS", ":OUTP OFF", ""]
    lines += ["' --- Измерение тока",
              ':SENS:FUNC "CURR"',
              ":SENS:REM ON",
              f":SENS:CURR:PROT {fmt_scpi(cfg.iCompliance_A)}  ' compliance по DUT (§4)"]
    if cfg.iRangeMode == "auto":
        lines.append(":SENS:CURR:RANG:AUTO ON")
    else:
        lines.append(f":SENS:CURR:RANG {fmt_scpi(cfg.iRange_A)}")
    lines += [f":SENS:CURR:NPLC {fmt_scpi(nplc)}  ' {nplc_note}",
              ":SYST:TIME:TIM:COUN:RES:AUTO ON  ' разрешение таймера (Programming Guide)",
              ""]
    lines += _ramp_header_lines(plan)
    lines += _protection_header_lines(cfg)
    lines += ["' --- Источник: фиксированный уровень, изменение по триггеру",
              ":SOUR:FUNC:MODE VOLT",
              ":SOUR:VOLT:MODE FIX",
              ""]

    # Подготовка §7.1: начальный bias — физическое начало рампы (с выносом)
    lines += [f"' === Подготовка §7.1: preBias {fmt_scpi(cfg.preBias_V)} В → "
              f"физическое начало рампы {fmt_scpi(seq[0])} В (вынос), "
              f"выдержка {fmt_scpi(cfg.preBiasDuration_s)} с ===",
              ":OUTP ON",
              f":SOUR:VOLT {fmt_scpi(cfg.preBias_V)}",
              "' ... выдержка до критерия установления (|dI/dt| ≤ заданного) ...",
              f":SOUR:VOLT {fmt_scpi(seq[0])}  ' физическое начало рампы "
              "(защитные шаги ниже — часть окна СС)",
              f"' ... выдержка {fmt_scpi(cfg.preBiasDuration_s)} с ...",
              ""]

    # Защита: после каждого шага — детектор (комментарии-инструкция управляющей программе)
    pr = cfg.protection
    detector_on = pr is not None and pr.enabled

    def after_step_comment(k: int) -> List[str]:
        if not detector_on:
            return []
        d = pr.detector
        return [
            f"' --> ЗАЩИТА: окно {d.windowSteps} шагов: МНК I(V) порядка {d.order} "
            "по последним шагам (включая защитные);",
            f"'     срабатывание a_{d.order} > {fmt_scpi(d.significance_k)}·σ(a_{d.order}); "
            f"подтверждение {d.confirmWindows} подряд → РАЗВОРОТ:",
            f"'     продолжить с уровня {fmt_scpi(seq[k + 1])} В ОБРАТНО "
            f"(шагами {fmt_scpi(plan.vStepUsed_V)} В) до "
            f"{fmt_scpi(plan.physicalHigh_V if rev else plan.physicalLow_V)} В;",
            "'     разворот ОДНОКРАТНЫЙ; повторное подтверждение на обратном ходу после grace → DUT повреждён:",
            "'     ускоренный возврат уровнями БЕЗ измерений (:SOUR:VOLT на уровень и :OUTP OFF).",
        ]

    def emit_step(k: int) -> None:
        v_prev = seq[k]
        v_next = seq[k + 1]
        gc = _guard_comment(plan, v_prev, v_next)
        lines.append(f"' === Шаг {k + 1}/{n_steps}: {fmt_scpi(v_prev)} В → {fmt_scpi(v_next)} В ===")
        if gc:
            lines.append(gc)
        lines.append(f":SOUR:VOLT {fmt_scpi(v_prev)}  ' зафиксировать V_prev (наследуется от предыдущего шага)")
        lines.append(f":SOUR:VOLT:TRIG {fmt_scpi(v_next)}  ' уровень V_next — выводится по триггеру")
        lines.append(":TRIG:SOUR TIM")
        lines.append(f":TRIG:TIM {fmt_scpi(cfg.trigInterval_s)}  ' период апертур "
                     "(период таймера ≠ апертура, §6)"
                     + (f"; + выдержка плато {fmt_scpi(plan.extraDwell_s)} с (режим «шаг и скорость»)"
                        if plan.extraDwell_s > 0 else ""))
        lines.append(f":TRIG:COUN {cfg.trigCount}  ' апертур на шаг")
        lines.append(f":TRIG:TRAN:DEL {fmt_scpi(cfg.tranDelay_s)}  ' задержка источника")
        lines.append(f":TRIG:ACQ:DEL {fmt_scpi(cfg.acqDelay_s)}  ' задержка первой апертуры")
        lines.append(":INIT:IMM")
        lines.append("*WAI")
        lines.append(":FETC:ARR:CURR?  ' средние токи апертур → строки журнала §13; хвост → утечка L_k")
        lines.extend(after_step_comment(k))
        lines.append("")

    max_emit = 8
    for k in range(n_steps):
        if k >= max_emit:
            lines.append(f"' === Шаги {max_emit + 1}…{n_steps}: повторить блок для каждого перехода "
                         f"(включая ЗАЩИТНЫЕ за границами {fmt_scpi(plan.reportedLow_V)}…"
                         f"{fmt_scpi(plan.reportedHigh_V)} В) ===")
            lines.append("' === (V_prev наследуется от предыдущего шага; триггерная модель неизменна; "
                         "защита — после каждого шага) ===")
            break
        emit_step(k)

    lines += ["' === Завершение: безопасный возврат bias и разряд DUT (§7.3) ===",
              f":SOUR:VOLT {fmt_scpi(cfg.preBias_V)}",
              "' ... безопасный разряд по выбранному протоколу ...",
              ":OUTP OFF"]

    commands = [
        ScpiCommandDoc(":SYST:TIME:TIM:COUN:RES:AUTO ON", "автоматическое разрешение таймера триггера"),
        ScpiCommandDoc(":SOUR:VOLT:MODE FIX", "фиксированный уровень источника"),
        ScpiCommandDoc(":SOUR:VOLT <В>", "немедленная установка уровня (V_prev, подготовка)"),
        ScpiCommandDoc(":SOUR:VOLT:TRIG <В>", "уровень по триггеру — синхронизация перехода с измерением"),
        ScpiCommandDoc(":TRIG:ACQ:DEL <с>", "задержка измерения от триггера (граница первого окна a_1)"),
        ScpiCommandDoc(":INIT:IMM", "запуск триггерной последовательности шага"),
        ScpiCommandDoc(":FETC:ARR:CURR?", "чтение N средних токов апертур шага (хвост → L_k детектора защиты)"),
    ]
    return lines, commands


SCPI_NOTES = [
    "Сверьте синтаксис и допустимые значения по B2900B/BL SCPI Command Reference для установленной версии прошивки (методика §14, №7).",
    "Autozero и измерительные фильтры задаются по SCPI Command Reference — их синтаксис в Programming Guide не приведён (в паспорте программы §5 они фиксируются отдельными полями).",
    "*WAI блокирует выполнение до завершения; время ответа VISA не является временем физического перехода (§6).",
    "Период таймера (:TRIG:TIM) не равен апертуре; фактические границы окон [a_j, b_j] фиксируются в журнале §13.",
    "Рампа физически шире отчётного участка на guardSteps шагов с каждой стороны: скользящее среднее и скорость "
    "на границах полны; защитные шаги идут в журнал с isGuard и в отчёт не включаются.",
    "Защита Е7-12 — программная, только по данным SMU: детектор нелинейности I(V) (МНК по причинному окну, "
    "значимость a_p > k·σ(a_p), подтверждение) → однократный разворот рампы; на обратном ходу без успокоения — "
    "вердикт «DUT повреждён» и ускоренный возврат уровнями без измерений.",
    "Команды сверены с B2900B/BL Series Programming Guide, Edition 1 и quasi_static_cv_B2910BL.md (документы в docs/foundation/).",
    "До DUT выполнить опыт на известных C и RC (§6) — раздел «Верификация».",
    "Малые токи (фемтофарады): User's Guide «Performing Low Current Measurements» — по умолчанию диапазоны 10 нА и 100 нА НЕ используются; задайте FIXED 10 нА (:SENS:CURR:RANG 1E-8) или AUTO с явно заданным минимумом.",
]


def generate_scpi(cfg: MeasurementConfig, protocol: Optional[str] = None,
                  direction: str = "forward",
                  include_reverse: bool = False,
                  e712: Optional[E712Config] = None) -> Tuple[str, List[ScpiCommandDoc], List[str]]:
    """Полный SCPI-скрипт с комментариями + справочник команд + предупреждения.

    e712 — паспорт Е7-12 (если ВЧ опция включена): задаёт выдержку плато ВЧ,
    которая увеличивает период шага рампы (расписание)."""
    proto = protocol or cfg.protocol
    gen = _protocol_a if proto == "kuhn_staircase" else _protocol_b
    lines, commands = gen(cfg, direction, e712)

    if include_reverse:
        # Противоположное направление — правило таблицы DIRECTION_TABLE (v1.5.0)
        rev_dir = DIRECTION_TABLE[direction].opposite
        rev_lines, _rev_cmds = gen(cfg, rev_dir, e712)
        lines += ["",
                  "' ============================================================",
                  "' === ОБРАТНЫЙ ХОД (§7.3: с документированной историей на развороте) ===",
                  "' === Если защита уже развернула рампу — обратный ход НАЧИНАЕТСЯ от точки разворота ===",
                  "' ============================================================"]
        lines += rev_lines

    return "\n".join(lines) + "\n", commands, SCPI_NOTES


# ============================== Журнал данных §13 (порт csv.ts) ==============================

HEADER_METHODOLOGY = ("run,direction,step,v_before_V,v_after_V,a_s,b_s,"
                      "i_avg_A,i_background_A,u_i_A,pre_settled,status,is_guard")
HEADER_QSCV_FINAL = ("run,direction,step,v_before_V,v_after_V,a_s,b_s,"
                     "i_A,u_i_A,leak_A,u_leak_ind_A,u_dt_s,pre_settled,is_guard")


def _num(x: float) -> str:
    """Минимальная потеря точности: repr — кратчайшая точная запись числа."""
    if x is None or not math.isfinite(x):
        return ""
    return repr(x)


def _csv_escape(s: str) -> str:
    if any(ch in s for ch in ',\n;'):
        return '"' + s.replace('"', '""') + '"'
    return s


HEADER_QSCV_FINAL_HF = (HEADER_QSCV_FINAL +
    ",vsource_before_V,vsource_after_V,ibias_before_A,ibias_after_A")
HEADER_HF = ("run,direction,step,start_s,end_s,plateau_start_s,plateau_end_s,"
             "frequency_Hz,g_S,b_S,vac_rms_V,vdc_V,is_guard")
HEADER_JOINT = ("run,direction,step,v_before_dut_V,v_after_dut_V,vdc_V,dc_diff_V,"
                "c_sec_F,u_c_F,c_p_hf_F,g_S,b_S,plateau_ok,pre_settled,is_guard,"
                "leak_A,det_t_stat,det_tripped,flags")


def journal_csv(run: RunResult, fmt: str = "methodology") -> str:
    """Журнал: одна строка на апертуру (методика §13).

    methodology:    run,direction,step,v_before_V,v_after_V,a_s,b_s,i_avg_A,
                    i_background_A,u_i_A,pre_settled,status
    qscv_final:     acquisition.csv офлайн-анализатора qscv_final.py;
    qscv_final_hf:  то же + колонки --derive-voltage (METHOD §11):
                    vsource_before/after_V, ibias_before/after_A
                    (v_before/v_after — реальные установившиеся напряжения DUT)."""
    if fmt == "methodology":
        header = HEADER_METHODOLOGY
    elif fmt == "qscv_final_hf":
        header = HEADER_QSCV_FINAL_HF
    else:
        header = HEADER_QSCV_FINAL
    rows: List[str] = [header]
    for step in run.steps:
        for ap in step.apertures:
            if fmt == "methodology":
                status = ";".join(step.flags) if step.flags else "OK"
                rows.append(",".join([
                    _csv_escape(run.label), step.direction, str(step.step),
                    _num(step.vBefore_V), _num(step.vAfter_V),
                    _num(ap.a_s), _num(ap.b_s),
                    _num(ap.i_avg_A), _num(ap.i_background_A), _num(ap.u_i_A),
                    "true" if step.preSettled else "false",
                    _csv_escape(status),
                    "true" if step.isGuard else "false",
                ]))
            else:
                cells = [
                    _csv_escape(run.label), step.direction, str(step.step),
                    _num(step.vBefore_V), _num(step.vAfter_V),
                    _num(ap.a_s), _num(ap.b_s),
                    _num(ap.i_avg_A), _num(ap.u_i_A),
                    _num(ap.i_background_A), _num(0), _num(0),
                    "true" if step.preSettled else "false",
                    "true" if step.isGuard else "false",
                ]
                if fmt == "qscv_final_hf":
                    # --derive-voltage (METHOD §11): исходные данные концов шага
                    cells += [
                        _num(step.vSourceBefore_V
                             if step.vSourceBefore_V is not None else step.vBefore_V),
                        _num(step.vSourceAfter_V
                             if step.vSourceAfter_V is not None else step.vAfter_V),
                        _num(step.iBiasBefore_A or 0.0),
                        _num(step.iBiasAfter_A or 0.0),
                    ]
                rows.append(",".join(cells))
    return "\n".join(rows) + "\n"


def hf_csv(run: RunResult) -> str:
    """HF-журнал (METHOD §11, hf.csv): одна строка на HF-измерение Е7-12.

    Времена — на общей шкале шага (от начала перехода); границы плато —
    фактические, не время приёма VISA. G/B — после штатных коррекций
    в известной опорной плоскости; B > 0 для ёмкости (§9)."""
    rows: List[str] = [HEADER_HF]
    for step in run.steps:
        if not step.hf:
            continue
        for r in step.hf:
            rows.append(",".join([
                _csv_escape(run.label), r.direction, str(r.step),
                _num(r.start_s), _num(r.end_s),
                _num(r.plateauStart_s), _num(r.plateauEnd_s),
                _num(r.frequency_Hz), _num(r.g_S), _num(r.b_S),
                _num(r.vacRms_V), _num(r.vdc_V),
                "true" if step.isGuard else "false",
            ]))
    return "\n".join(rows) + "\n"


def joint_csv(run: RunResult) -> str:
    """Совместные записи QS+HF (METHOD §9): связь по run/direction/step."""
    rows: List[str] = [HEADER_JOINT]
    for step in run.steps:
        if not step.hf:
            continue
        c_mean = sum(r.cP_F for r in step.hf) / len(step.hf)
        g_mean = sum(r.g_S for r in step.hf) / len(step.hf)
        all_inside = all(r.insidePlateau for r in step.hf)
        rows.append(",".join([
            _csv_escape(run.label), step.direction, str(step.step),
            _num(step.vBefore_V), _num(step.vAfter_V),
            _num(step.hf[0].vdc_V), _num(step.hf[0].vdcDiff_V),
            _num(step.cSec_F), _num(step.uC_F),
            _num(c_mean), _num(g_mean), _num(step.hf[0].b_S),
            "true" if all_inside else "false",
            "true" if step.preSettled else "false",
            "true" if step.isGuard else "false",
            _num(step.protection.iLeak_A) if step.protection is not None else "",
            (_num(step.protection.tStat) if step.protection.tStat is not None else "")
            if step.protection is not None else "",
            "true" if (step.protection is not None and step.protection.tripped) else "false",
            _csv_escape(";".join(step.flags) if step.flags else "OK"),
        ]))
    return "\n".join(rows) + "\n"


def journal_metadata(run: RunResult) -> str:
    """Метаданные прогона (§13: «отдельно сохранить настройки»).

    В разделе run — сводка рампы (rampInfo), защиты (protection: разворот,
    вердикт, шаги) и метка reversal (ветвь начата защитой)."""
    protection = None
    if run.protection is not None:
        protection = {
            "enabled": run.protection.enabled,
            "triggered": run.protection.triggered,
            "triggerStep": run.protection.triggerStep,
            "triggerV_V": run.protection.triggerV_V,
            "damaged": run.protection.damaged,
            "damagedStep": run.protection.damagedStep,
        }
    payload = {
        "run": {
            "id": run.id, "label": run.label, "direction": run.direction,
            "cycle": run.cycle, "protocol": run.protocol, "createdAt": run.createdAt,
            "stopped": run.stopped, "stopReason": run.stopReason,
            "rampInfo": (run.rampInfo.__dict__ if run.rampInfo is not None else None),
            "protection": protection,
            "reversal": (run.reversal.__dict__ if run.reversal is not None else None),
        },
        "config": _config_to_dict(run.config),
        "dut": _dut_to_dict(run.dut),
        "timing": run.timing.__dict__ if run.timing else None,
        "energy": {
            "wPortTotal_J": run.wPortTotal_J, "dUTotal_J": run.dUTotal_J,
            "dissipatedTotal_J": run.dissipatedTotal_J, "loopArea_J": run.loopArea_J,
        },
        "note": ("Журнал: одна строка на апертуру (методика §13). Настройки сохранены "
                 "отдельно. В отчёте разделить непосредственно измеренное, рассчитанное "
                 "из данных и восстановленное по модели."),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _config_to_dict(cfg) -> Dict:
    d = {}
    for k in cfg.__dataclass_fields__:
        v = getattr(cfg, k)
        if isinstance(v, list):
            d[k] = list(v)
        elif hasattr(v, "__dataclass_fields__"):
            d[k] = _config_to_dict(v)  # вложенные паспорта: ramp, protection
        else:
            d[k] = v
    return d


def _dut_to_dict(dut: DutModel) -> Dict:
    return {
        "kind": dut.kind, "label": dut.label, "c0_F": dut.c0_F, "g_S": dut.g_S,
        "branches": [{"c_F": b.c_F, "tau_s": b.tau_s} for b in dut.branches],
        "cOx_F": dut.cOx_F, "cMin_F": dut.cMin_F, "vfb_V": dut.vfb_V, "width_V": dut.width_V,
        "bdStart_V": dut.bdStart_V, "bdG_S": dut.bdG_S, "bdWidth_V": dut.bdWidth_V,
    }


def _split_csv_line(line: str) -> List[str]:
    out: List[str] = []
    cur = ""
    in_quotes = False
    i = 0
    while i < len(line):
        ch = line[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < len(line) and line[i + 1] == '"':
                    cur += '"'
                    i += 1
                else:
                    in_quotes = False
            else:
                cur += ch
        elif ch == '"':
            in_quotes = True
        elif ch == ",":
            out.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    out.append(cur)
    return out


QSCV_REQUIRED = ["run", "direction", "step", "v_before_V", "v_after_V", "a_s", "b_s",
                 "i_A", "u_i_A", "leak_A", "u_leak_ind_A", "u_dt_s", "pre_settled"]


def parse_acquisition_csv(text: str) -> Tuple[List[AcquisitionRow], List[str]]:
    """Разбор acquisition.csv (формат qscv_final.py). Ошибки собираются в список."""
    rows: List[AcquisitionRow] = []
    errors: List[str] = []
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return rows, ["Пустой CSV"]
    header = [h.strip() for h in _split_csv_line(lines[0])]
    missing = [c for c in QSCV_REQUIRED if c not in header]
    if missing:
        return rows, [f"Отсутствуют обязательные столбцы: {', '.join(missing)}"]
    idx = {h: i for i, h in enumerate(header)}
    for li in range(1, len(lines)):
        cells = _split_csv_line(lines[li])
        line_no = li + 1

        def get_num(col: str) -> float:
            v = float(cells[idx[col]])
            if not math.isfinite(v):
                errors.append(f"Строка {line_no}: нечисловое значение «{col}» = «{cells[idx[col]]}»")
                return math.nan
            return v

        pre_raw = (cells[idx["pre_settled"]] if idx["pre_settled"] < len(cells) else "").strip().lower()
        try:
            row = AcquisitionRow(
                run=(cells[idx["run"]] or "").strip(),
                direction=(cells[idx["direction"]] or "").strip(),
                step=get_num("step"), v_before_V=get_num("v_before_V"),
                v_after_V=get_num("v_after_V"), a_s=get_num("a_s"), b_s=get_num("b_s"),
                i_A=get_num("i_A"), u_i_A=get_num("u_i_A"), leak_A=get_num("leak_A"),
                u_leak_ind_A=get_num("u_leak_ind_A"), u_dt_s=get_num("u_dt_s"),
                pre_settled=pre_raw in ("true", "1"),
            )
        except (ValueError, IndexError):
            errors.append(f"Строка {line_no}: нечисловое значение")
            continue
        if any(e.startswith(f"Строка {line_no}:") for e in errors):
            continue
        if not row.run or not row.direction:
            errors.append(f"Строка {line_no}: пустые run/direction")
            continue
        rows.append(row)
    if not rows and not errors:
        errors.append("Нет строк данных")
    return rows, errors


def steps_csv(runs: List[RunResult]) -> str:
    """Итоговая таблица шагов всех прогонов (для экспорта)."""
    header = ("run,direction,cycle,step,v_before_V,v_after_V,v_mid_V,dv_V,pre_settled,is_guard,"
              "q_obs_C,u_q_C,q_gap_model_C,q_gap_bound_C,q_corrected_C,c_sec_F,u_c_F,"
              "tail_B_A,tail_S_A_s,tail_uB_A,tail_uS_A_s,tail_settled,usable_for_pair,"
              "det_t_stat,det_tripped,w_port_J,d_U_J,dissipated_J,energy_residual_J,flags")
    rows = [header]
    for run in runs:
        for st in run.steps:
            rows.append(",".join([
                _csv_escape(run.label), st.direction, str(run.cycle), str(st.step),
                _num(st.vBefore_V), _num(st.vAfter_V), _num(st.vMid_V), _num(st.dv_V),
                "true" if st.preSettled else "false",
                "true" if st.isGuard else "false",
                _num(st.qObs_C), _num(st.uQ_C), _num(st.qGapModel_C), _num(st.qGapBound_C),
                _num(st.qCorrected_C), _num(st.cSec_F), _num(st.uC_F),
                _num(st.tailB_A), _num(st.tailS_A_s), _num(st.tailUB_A), _num(st.tailUS_A_s),
                "true" if st.tailOk else "false", "true" if st.usableForPair else "false",
                (_num(st.protection.tStat) if st.protection is not None
                 and st.protection.tStat is not None else ""),
                "true" if (st.protection is not None and st.protection.tripped) else "false",
                _num(st.wPort_J), _num(st.dU_J), _num(st.dissipated_J), _num(st.energyResidual_J),
                _csv_escape(";".join(st.flags) if st.flags else "OK"),
            ]))
    return "\n".join(rows) + "\n"


def pairs_csv(pairs: List[FwdRevPair]) -> str:
    header = "run,v_mid_V,c_forward_F,c_reverse_interpolated_F,delta_c_F"
    rows = [header] + [
        ",".join([_csv_escape(p.run), _num(p.vMid_V), _num(p.cForward_F),
                  _num(p.cReverseInterpolated_F), _num(p.deltaC_F)])
        for p in pairs
    ]
    return "\n".join(rows) + "\n"


def analysis_steps_csv(steps: List[AnalyzeStepRow]) -> str:
    header = ("run,direction,step,v_mid_V,q_observed_C,u_q_C,q_gap_model_C,q_gap_bound_C,"
              "q_corrected_C,c_sec_F,u_c_F,tail_current_A,tail_slope_A_s,tail_settled,"
              "pre_settled,gap_duration_s,usable_for_pair,flags")
    rows = [header]
    for r in steps:
        rows.append(",".join([
            _csv_escape(r.run), r.direction, _num(r.step), _num(r.vMid_V),
            _num(r.qObserved_C), _num(r.uQ_C), _num(r.qGapModel_C), _num(r.qGapBound_C),
            _num(r.qCorrected_C), _num(r.cSec_F), _num(r.uC_F),
            _num(r.tailCurrent_A), _num(r.tailSlope_A_s),
            "true" if r.tailSettled else "false", "true" if r.preSettled else "false",
            _num(r.gapDuration_s), "true" if r.usableForPair else "false",
            _csv_escape(";".join(r.flags) if r.flags else "OK"),
        ]))
    return "\n".join(rows) + "\n"

# ============================== Фемтофарадный консультант (расширение диапазона) ==============================
#
# Диапазон ёмкостей расширен до фемтофарад (1 фФ = 1e-15 Ф). Всё, что ниже —
# расчёт по явным формулам на документированных параметрах B2910BL:
#   * минимальный диапазон измерения тока 10 нА, разрешение 10 фА (User's Guide,
#     табл. 2-7; примечание «a» — доступно для B2910BL);
#   * минимальное разрешение измерения B2910BL 0.01 пА = 10 фА (табл. 2-1);
#   * максимальное напряжение ±210 В (табл. 2-1/2-3);
#   * «Performing Low Current Measurements»: по умолчанию диапазоны 10 нА и 100 нА
#     НЕ используются — для малых токов задавать FIXED 10 нА/100 нА;
#   * Measurement Time = Aperture + Overhead (тайминг обеспечивает триггерная
#     модель прибора, §6).
# Шумовая неопределённость на апертуру u_i — ВХОД модели (по умолчанию 10 фА,
# консервативно равно разрешению диапазона 10 нА); фактическое значение берут
# из свидетельства о калибровке/измерений фона (§12).

@dataclass
class FFInput:
    c_F: float = 100e-15          # ожидаемая ёмкость DUT
    dv_V: float = 1.0             # шаг напряжения
    t_step_s: float = 2.7         # длительность шага ≥ времени релаксации DUT
    aperture_s: float = 0.2       # апертура (10 PLC @ 50 Гц — speed LONG)
    duty: float = 0.9             # доля апертуры в периоде (interval = aperture/duty)
    u_i_A: float = 10e-15         # шумовая неопределённость на апертуру (МОДЕЛЬ)
    target_snr: float = 10.0      # целевое отношение сигнал/шум по заряду
    leak_S: float = 0.0           # ожидаемая утечка DUT (для оценки фона)


@dataclass
class FFResult:
    dq_C: float                 # ΔQ = C·ΔV
    n_windows: int              # число апертур на шаг
    interval_s: float           # период триггера
    i_typ_A: float              # типичный ток сигнала ΔQ/T_step
    u_q_C: float                # неопределённость заряда u_Q = u_i·τ·√N
    snr: float                  # ΔQ/u_Q
    q_lsb_C: float              # заряд, соответствующий одному кванту (u_i·τ)
    i_peak_A: float             # пиковый ток фронта ΔQ/tranTime (модель)
    tran_time_min_s: float      # минимальный фронт, чтобы пик ≤ 10 нА
    q_leak_C: float             # заряд утечки за шаг G·V̄·T_step
    verdict: str                # OK | MARGINAL | BELOW_FLOOR
    verdict_ru: str
    notes: List[str]
    dv_required_V: float        # ΔV, необходимое для target SNR
    feasible: bool              # достижимо в пределах ±210 В


def ff_evaluate(inp: FFInput) -> FFResult:
    """Оценка осуществимости квазистатического измерения ёмкости C.

    Формулы (показываются в интерфейсе):
      ΔQ = C·ΔV;                       T_step = N·(τ + dead)
      I_typ = ΔQ/T_step;               u_Q = u_i·τ·√N   (независимые окна)
      SNR = ΔQ/u_Q;                    q_lsb = u_i·τ
    """
    if inp.c_F <= 0 or inp.dv_V <= 0 or inp.t_step_s <= 0 or inp.aperture_s <= 0:
        raise ValueError("Консультант: C, ΔV, T_step и апертура должны быть > 0")
    if not (0 < inp.duty <= 1):
        raise ValueError("Консультант: duty должен быть в (0, 1]")
    if inp.u_i_A <= 0:
        raise ValueError("Консультант: u_i должна быть > 0")

    interval = inp.aperture_s / inp.duty
    n_windows = max(1, int(math.floor(inp.t_step_s / interval)))
    t_actual = n_windows * interval

    dq = inp.c_F * inp.dv_V
    i_typ = dq / t_actual
    u_q = inp.u_i_A * inp.aperture_s * math.sqrt(n_windows)
    snr = dq / u_q if u_q > 0 else math.inf
    q_lsb = inp.u_i_A * inp.aperture_s
    # Пиковый ток при линейном фронте tranTime: I_peak = ΔQ/tranTime.
    # Минимальный фронт, чтобы пик не перегружал диапазон 10 нА (0 ≤ |I| ≤ 10.6 нА):
    tran_time_min = dq / 10e-9
    i_peak = dq / max(tran_time_min, 1e-9)
    v_avg = inp.dv_V / 2  # грубая оценка среднего напряжения на шаге от нуля
    q_leak = inp.leak_S * v_avg * t_actual

    # Требуемое ΔV для целевого SNR (u_Q фиксирован таймингом):
    dv_required = inp.target_snr * u_q / inp.c_F if inp.c_F > 0 else math.inf
    feasible = dv_required <= 2 * SMU_V_MAX  # амплитуда развёртки в пределах ±210 В

    if snr >= 20 and i_typ >= 0.5 * inp.u_i_A:
        verdict = "OK"
        verdict_ru = "ДОСТИЖИМО: запас по шуму достаточен"
    elif snr >= 5:
        verdict = "MARGINAL"
        verdict_ru = "НА ГРАНИ: результат будет сильно зашумлён; увеличьте ΔV/апертуру или усредните циклы"
    else:
        verdict = "BELOW_FLOOR"
        verdict_ru = ("НИЖЕ ПОЛА: при заданном шуме u_i заряд C·ΔV не разрешим; "
                      "увеличьте ΔV (до ±210 В) или пересмотрите метод")

    notes: List[str] = []
    if i_typ < inp.u_i_A:
        notes.append(f"Типичный ток {format_amps(i_typ)} ниже u_i = {format_amps(inp.u_i_A)}: "
                     "отдельные отсчёты субквантовые — результат держится только на интеграле заряда.")
    if dv_required > inp.dv_V:
        notes.append(f"Для целевого SNR = {inp.target_snr:g} требуется ΔV ≥ "
                     f"{format_volts(dv_required)} (задано {format_volts(inp.dv_V)}).")
    if not feasible:
        notes.append(f"Требуемое ΔV ({format_volts(dv_required)}) превышает возможности "
                     f"B2910BL (±{SMU_V_MAX:g} В) — прямое QSCV для этой ёмкости невозможно.")
    if tran_time_min > 1e-5:
        notes.append(f"Фронт перехода ≥ {format_seconds(tran_time_min)}, чтобы пиковый ток "
                     "не перегружал диапазон 10 нА (задайте tranTime в паспорте).")
    if q_leak > 0.1 * dq:
        notes.append(f"Ожидаемый заряд утечки за шаг {format_coulombs(q_leak)} превышает 10 % "
                     f"сигнала {format_coulombs(dq)} — обязательно вычитание фона (blank/mean_tail).")
    notes.append("Диапазон 10 нА по умолчанию НЕ используется (User's Guide, «Performing Low "
                 "Current Measurements») — задавайте FIXED 10 нА (:SENS:CURR:RANG 1E-8).")

    return FFResult(
        dq_C=dq, n_windows=n_windows, interval_s=interval, i_typ_A=i_typ,
        u_q_C=u_q, snr=snr, q_lsb_C=q_lsb, i_peak_A=i_peak,
        tran_time_min_s=tran_time_min, q_leak_C=q_leak,
        verdict=verdict, verdict_ru=verdict_ru, notes=notes,
        dv_required_V=dv_required, feasible=feasible,
    )


def ff_recommend_config(base: MeasurementConfig, res: FFResult, inp: FFInput) -> MeasurementConfig:
    """Патч паспорта программы под фемтофарадный режим (кнопка «Применить к паспорту»).

    FIXED 10 нА; апертура LONG-класса; допуски хвоста масштабированы под
    типичный ток (5 % сигнала, но не ниже шумового порога k·u_i/√n_tail)."""
    n_tail = max(3, min(res.n_windows, 8))
    tail_floor = 1.96 * inp.u_i_A / math.sqrt(n_tail)
    tail_limit = max(0.05 * res.i_typ_A, tail_floor)
    slope_limit = tail_limit / max(res.interval_s * res.n_windows, 1e-3)
    return replace(
        base,
        protocol="aperture_charge",
        iRangeMode="fixed",
        iRange_A=10e-9,
        speedMode="manual",
        apertureMode="seconds",
        aperture_s=inp.aperture_s,
        trigInterval_s=round(res.interval_s, 9),
        trigCount=max(8, min(res.n_windows, 10000)),
        tranTime_s=max(base.tranTime_s, res.tran_time_min_s),
        backgroundMode="mean_tail" if inp.leak_S > 0 else "none",
        tailPoints=n_tail,
        tailLimit_A=tail_limit,
        slopeLimit_A_s=slope_limit,
        gapMode="model",
        fitModel="exp2",
        uIOffset_A=inp.u_i_A,
    )


# ------------------------------ Пресеты фемтофарадного режима ------------------------------

def _ff_config(**over) -> MeasurementConfig:
    base = MeasurementConfig(
        name="Фемтофарадный протокол B",
        protocol="aperture_charge",
        iCompliance_A=1e-8,
        iRangeMode="fixed",
        iRange_A=10e-9,
        speedMode="manual",
        apertureMode="seconds",
        aperture_s=0.2,           # 10 PLC @ 50 Гц (speed LONG)
        lineFreq_Hz=50.0,
        trigInterval_s=0.222,
        trigCount=12,
        tranDelay_s=0.0,
        acqDelay_s=0.0,
        tranTime_s=1e-5,
        preBias_V=0.0,
        preBiasDuration_s=1.0,
        backgroundMode="mean_tail",
        tailPoints=6,
        tailLimit_A=2e-14,
        slopeLimit_A_s=1e-13,
        gapMode="model",
        fitModel="exp2",
        uIOffset_A=10e-15,
    )
    return replace(base, **over)


FF_CONFIG_PRESETS: List[Tuple[str, str, str, MeasurementConfig]] = [
    # (ключ, заголовок, подпись, конфигурация)
    ("ff_100f", "100 фФ — эталон (протокол B)",
     "Развёртка 0…1 В, шаг 0.25 В, 12 апертур по 200 мс, FIXED 10 нА",
     _ff_config(name="100 фФ эталон — протокол B",
                vStart_V=0.0, vEnd_V=1.0, vStep_V=0.25)),
    ("ff_10f", "10 фФ — эталон (протокол B)",
     "Развёртка 0…5 В (шаг 1 В) — заряд шага 1e-14 Кл, SNR ≈ 2–3 на 10 фА шума",
     _ff_config(name="10 фФ эталон — протокол B",
                vStart_V=0.0, vEnd_V=5.0, vStep_V=1.0)),
    ("ff_1f", "1 фФ — эталон (протокол B)",
     "Развёртка 0…20 В (шаг 5 В): предел метода; заряд шага 5e-15 Кл",
     _ff_config(name="1 фФ эталон — протокол B",
                vStart_V=0.0, vEnd_V=20.0, vStep_V=5.0)),
    ("ff_mos", "MOS-фФ демо (протокол B)",
     "cOx=100 фФ, cMin=20 фФ, ловушка 15 фФ (τ=0.5 с); развёртка ±0.6 В",
     _ff_config(name="MOS-фФ демо — протокол B",
                vStart_V=-0.6, vEnd_V=0.6, vStep_V=0.2,
                trigCount=60, tailLimit_A=1e-14,
                uIOffset_A=3e-15)),
]

# Соответствие пресетов конфигурации → DUT
FF_DUT_OF_PRESET = {
    "ff_100f": "ref_c_100f",
    "ff_10f": "ref_c_10f",
    "ff_1f": "ref_c_1f",
    "ff_mos": "mos_ff_demo",
}

# Верификация фФ-пресета (§6): эталонный конденсатор + характерный ΔV — те же
# точки, что и кнопки быстрой верификации GUI-консультанта (100 фФ @ 1 В и т.д.).
# Таблица — НЕ if-лестница: CLI и GUI читают ОДНИ строки (v1.8.0: устранено
# расхождение CLI --preset с GUI, из-за которого пресет проверялся RC-эталоном
# по умолчанию и гейт §6 падал на шумовом несоответствии).
FF_VERIFY_OF_PRESET: Dict[str, Tuple[float, float, float]] = {
    "ff_100f": (100e-15, 1.0, 30.0),
    "ff_10f": (10e-15, 5.0, 30.0),
    "ff_1f": (1e-15, 20.0, 50.0),
    "ff_mos": (100e-15, 1.0, 30.0),  # cOx MOS-демо = 100 фФ
}


def ff_verification_request(c_F: float, dv_V: float, tolerance_pct: float) -> VerificationRequest:
    """Верификация §6 на фемтофарадном эталоне с таймингом fF-режима."""
    return VerificationRequest(
        refType="c", cRef_F=c_F, rRef_ohm=0.0, dv_V=dv_V,
        timing=VerificationTiming(
            interval_s=0.222, aperture_s=0.2, tranDelay_s=0.0,
            acqDelay_s=0.0, tranTime_s=1e-5, count=12),
        tolerancePct=tolerance_pct, noise_A=10e-15,
    )

# ============================== Бэкенд реального прибора (PyVISA, опционально) ==============================
#
# Тот же конвейер анализа, что и в офлайн-режиме: апертуры → analyse_step →
# StepResult/RunResult → журнал §13. Тайминг обеспечивается триггерной моделью
# прибора (:TRIG:SOUR TIM / :TRIG:COUN / :TRIG:ACQ:DEL / *WAI), Python/VISA-цикл
# синхронизацию не гарантирует (методика §6).
#
# Используемые команды — только сверенные (см. заголовок генератора SCPI).
# pyvisa импортируется ЛЕНИВО — скрипт работает и без него (офлайн-режим).

class InstrumentError(Exception):
    pass


class VisaInstrument:
    """Обёртка pyvisa: подключение, транзакции, журнал обмена TX/RX."""

    def __init__(self, resource: str):
        self.resource = resource
        self.rm = None
        self.inst = None
        self.idn = ""
        self.log: List[str] = []

    def _record(self, direction: str, data: str) -> None:
        self.log.append(f"{direction} {data.strip()[:200]}")
        if len(self.log) > 4000:
            del self.log[:2000]

    def note(self, text: str) -> None:
        """Служебная запись в журнал обмена (не TX/RX): отказы лучшего усилия
        пишутся СЮДА, а не глотаются молча (закрытие, возврат bias)."""
        self._record("!!", text)

    def connect(self) -> str:
        try:
            import pyvisa  # ленивый импорт
        except ImportError as e:
            raise InstrumentError(
                "Модуль pyvisa не установлен: pip install pyvisa pyvisa-py "
                "(+ бэкенд NI-VISA/Keysight IO Libraries)") from e
        try:
            self.rm = pyvisa.ResourceManager()
        except Exception as e:  # noqa: BLE001 — сообщение драйвера важно пользователю
            raise InstrumentError(
                "ResourceManager не открыт — установите VISA-бэкенд "
                "(NI-VISA / Keysight IO Libraries / pyvisa-py): " + str(e)) from e
        try:
            self.inst = self.rm.open_resource(self.resource)
            self.inst.timeout = 10000
            self.idn = self.query("*IDN?")
            return self.idn
        except Exception as e:  # noqa: BLE001
            raise InstrumentError(f"Не удалось открыть ресурс «{self.resource}»: {e}") from e

    @property
    def connected(self) -> bool:
        return self.inst is not None

    def write(self, cmd: str) -> None:
        if self.inst is None:
            raise InstrumentError("Прибор не подключён")
        self._record(">>", cmd)
        self.inst.write(cmd)

    def query(self, cmd: str) -> str:
        if self.inst is None:
            raise InstrumentError("Прибор не подключён")
        self._record(">>", cmd)
        resp = self.inst.query(cmd)
        self._record("<<", resp)
        return resp.strip()

    def query_values(self, cmd: str) -> List[float]:
        """Чтение массива (:FETC:ARR:CURR?) без numpy: разбор CSV-ответа."""
        resp = self.query(cmd)
        try:
            return [float(x) for x in resp.split(",") if x.strip()]
        except ValueError as e:
            raise InstrumentError(f"Нечисловый ответ на {cmd}: {resp[:120]}") from e

    def set_timeout_ms(self, ms: int) -> None:
        if self.inst is not None:
            self.inst.timeout = max(1000, int(ms))

    def close(self) -> None:
        # Лучшее усилие, НО НЕ МОЛЧАЛИВОЕ: каждый отказ пишется в журнал
        # обмена (self.log) — оператор видит, что выход остался включён.
        try:
            if self.inst is not None:
                try:
                    self.inst.write(":OUTP OFF")
                except Exception as e:  # noqa: BLE001 — лучшее усилие при закрытии
                    self.note(f"закрытие: :OUTP OFF не прошёл: {e}")
                self.inst.close()
        finally:
            self.inst = None
            if self.rm is not None:
                try:
                    self.rm.close()
                except Exception as e:  # noqa: BLE001 — лучшее усилие при закрытии
                    self.note(f"закрытие: ResourceManager не закрылся: {e}")
                self.rm = None


class HardwareRunner:
    """Выполнение passports программы на реальном B2910BL (протоколы A и B)."""

    def __init__(self, visa: VisaInstrument, cfg: MeasurementConfig, wiring: str = "4w"):
        self.visa = visa
        self.cfg = cfg
        self.wiring = wiring

    # ------------------------------ Конфигурация ------------------------------

    def _configure(self) -> None:
        cfg = self.cfg
        validate_config(cfg)
        v = self.visa
        v.write("*RST")
        v.write("*CLS")
        v.write(":OUTP OFF")
        v.write(':SENS:FUNC "CURR"')
        v.write(":SENS:REM ON" if self.wiring == "4w" else ":SENS:REM OFF")
        v.write(f":SENS:CURR:PROT {fmt_scpi(cfg.iCompliance_A)}")
        if cfg.iRangeMode == "auto":
            v.write(":SENS:CURR:RANG:AUTO ON")
        else:
            v.write(f":SENS:CURR:RANG {fmt_scpi(cfg.iRange_A)}")
        nplc, _note = _nplc_of(cfg)
        v.write(f":SENS:CURR:NPLC {fmt_scpi(nplc)}")
        if cfg.protocol == "aperture_charge":
            v.write(":SYST:TIME:TIM:COUN:RES:AUTO ON")
        v.write(":SOUR:FUNC:MODE VOLT")
        v.write(":SOUR:VOLT:MODE FIX" if cfg.protocol == "aperture_charge" else ":SOUR:VOLT:MODE SWE")

    def _sweep_setup(self, direction: str, from_v: float = None, to_v: float = None,
                     v_step: float = None) -> None:
        """Развёртка протокола A — ФИЗИЧЕСКАЯ рампа с выносом (v1.4.0):
        границы [from_v, to_v] включают guardSteps шагов за отчётный участок."""
        cfg = self.cfg
        v = self.visa
        if cfg.protocol == "kuhn_staircase":
            star = cfg.vStart_V if from_v is None else from_v
            stop = cfg.vEnd_V if to_v is None else to_v
            step = cfg.vStep_V if v_step is None else v_step
            if direction == "reverse":
                v.write(f":SOUR:VOLT:STAR {fmt_scpi(max(star, stop))}")
                v.write(f":SOUR:VOLT:STOP {fmt_scpi(min(star, stop))}")
                v.write(":SOUR:SWE:DIR DOWN")
            else:
                v.write(f":SOUR:VOLT:STAR {fmt_scpi(min(star, stop))}")
                v.write(f":SOUR:VOLT:STOP {fmt_scpi(max(star, stop))}")
                v.write(":SOUR:SWE:DIR UP")
            v.write(f":SOUR:VOLT:STEP {fmt_scpi(step)}")
            v.write(":SOUR:SWE:SPAC LIN")
            v.write(":SOUR:SWE:RANG FIX")

    def _settle_check(self, n: int = 5, interval: float = 0.1) -> float:
        """Оценка |dI/dt| на preBias: n отсчётов с периодом interval (§7.1).
        Использует те же команды триггерной модели."""
        cfg = self.cfg
        v = self.visa
        v.write(f":SOUR:VOLT {fmt_scpi(cfg.preBias_V)}")
        v.write(":TRIG:SOUR TIM")
        v.write(f":TRIG:TIM {fmt_scpi(interval)}")
        v.write(f":TRIG:COUN {n}")
        v.write(":TRIG:ACQ:DEL 0")
        v.write(":INIT:IMM")
        v.write("*WAI")
        vals = v.query_values(":FETC:ARR:CURR?")
        if len(vals) < 2:
            return math.inf
        return max(abs(vals[k + 1] - vals[k]) / interval for k in range(len(vals) - 1))

    # ------------------------------ Протокол B ------------------------------

    def _run_step_B(self, v_prev: float, v_next: float) -> List[float]:
        cfg = self.cfg
        v = self.visa
        v.write(f":SOUR:VOLT {fmt_scpi(v_prev)}")
        v.write(f":SOUR:VOLT:TRIG {fmt_scpi(v_next)}")
        v.write(":TRIG:SOUR TIM")
        v.write(f":TRIG:TIM {fmt_scpi(cfg.trigInterval_s)}")
        v.write(f":TRIG:COUN {cfg.trigCount}")
        v.write(f":TRIG:TRAN:DEL {fmt_scpi(cfg.tranDelay_s)}")
        v.write(f":TRIG:ACQ:DEL {fmt_scpi(cfg.acqDelay_s)}")
        step_timeout = int((cfg.trigCount * cfg.trigInterval_s + 30) * 1000)
        v.set_timeout_ms(step_timeout)
        v.write(":INIT:IMM")
        v.write("*WAI")
        vals = v.query_values(":FETC:ARR:CURR?")
        if len(vals) != cfg.trigCount:
            raise InstrumentError(
                f"Ожидалось {cfg.trigCount} апертур, получено {len(vals)}")
        return vals

    # ------------------------------ Основной прогон ------------------------------

    def _analyze_step(self, direction: str, k: int, v_prev: float, v_next: float,
                      pre_settled: bool, i_arr: List[float], u_arr: List[float],
                      win_a: List[float], win_b: List[float], n_win: int,
                      is_proto_b: bool, eff_tail_points: int,
                      analysis_options: AnalyzeOptions,
                      tail_b_history: List[float]) -> Tuple[StepResult, Optional[str]]:
        """Анализ одного аппаратного шага: апертуры (диапазон/комплаенс),
        фон (mean/linear tail), анализ (порт qscv_final), флаги, StepResult
        и условия остановки §7.3 (v1.8.0: вынос из run — монолит CC≈84)."""
        cfg = self.cfg
        dv = v_next - v_prev
        apertures: List[ApertureRecord] = []
        step_flags: set = set()
        for j in range(len(i_arr)):
            i_meas = i_arr[j]
            u_rec = u_arr[j]
            _r, overload = pick_range(abs(i_meas), cfg)
            status = "OK"
            if overload:
                status = "OVLD"
                step_flags.add("RANGE_OVERLOAD")
            if abs(i_meas) > cfg.iCompliance_A:
                status = "COMP"
                step_flags.add("COMPLIANCE_EXCEEDED")
            apertures.append(ApertureRecord(
                j + 1, win_a[j] if j < n_win else 0.0,
                win_b[j] if j < n_win else 0.0,
                i_meas, 0.0, u_rec, status))

        if is_proto_b:
            base_input = StepAnalysisInput(
                a=win_a[:], b=win_b[:], i=list(i_arr), uI=list(u_arr),
                leak=[0.0] * n_win, uLeakInd=[0.0] * n_win,
                uDt=[(cfg.uClockRel * (win_b[j] - win_a[j])
                      if cfg.uClockRel > 0 else 0.0) for j in range(n_win)],
                preSettled=pre_settled, dv=dv,
                vBefore=v_prev, vAfter=v_next, options=analysis_options,
            )
            leak = [0.0] * n_win
            if cfg.backgroundMode in ("mean_tail", "linear_tail"):
                pass1 = analyse_step(replace(base_input,
                    options=replace(analysis_options, model="none")))
                if not any(f.startswith("DATA_INVALID") for f in pass1.flags) \
                        and math.isfinite(pass1.tailB):
                    if cfg.backgroundMode == "mean_tail":
                        leak = [pass1.tailB] * n_win
                    else:
                        t_mean = sum((win_a[j] + win_b[j]) / 2 for j in
                                     range(n_win - eff_tail_points, n_win)) / eff_tail_points
                        leak = [pass1.tailB + pass1.tailS *
                                ((win_a[j] + win_b[j]) / 2 - t_mean)
                                for j in range(n_win)]
            for j in range(n_win):
                apertures[j].i_background_A = leak[j]
            analysis = analyse_step(replace(base_input, leak=leak[:]))
        else:
            r = dv / cfg.trigInterval_s
            dt = win_b[0] - win_a[0]
            q_obs = i_arr[0] * dt
            analysis = StepAnalysisOutput(
                qObs=q_obs, uQ=u_arr[0] * dt, qGapModel=0.0, qGapBound=0.0,
                qCorrected=q_obs, cSec=abs(i_arr[0] / r),
                uC=u_arr[0] / abs(r), tailB=0.0, tailS=0.0, tailUB=0.0,
                tailUS=0.0, tailOk=True, gaps=[], gapDuration=0.0,
                fit=None, flags=[], usableForPair=pre_settled)

        flags = list(dict.fromkeys(list(analysis.flags) + sorted(step_flags)))
        if not pre_settled:
            flags.append("FIRST_STEP_DIAGNOSTIC")
        initial_gap = win_a[0] - (cfg.tranDelay_s + cfg.tranTime_s)
        if initial_gap > 0:
            flags.append("MISSED_START")
        if win_a[0] > 0:
            flags.append("INITIAL_GAP_PRESENT")
        flags = list(dict.fromkeys(flags))

        step = StepResult(
            step=k, direction=direction, vBefore_V=v_prev, vAfter_V=v_next,
            vMid_V=(v_prev + v_next) / 2, dv_V=dv, preSettled=pre_settled,
            apertures=apertures, gaps_s=analysis.gaps,
            gapDuration_s=analysis.gapDuration,
            qObs_C=analysis.qObs, uQ_C=analysis.uQ,
            qGapModel_C=analysis.qGapModel, qGapBound_C=analysis.qGapBound,
            qCorrected_C=analysis.qCorrected, cSec_F=analysis.cSec,
            uC_F=analysis.uC, tailB_A=analysis.tailB, tailS_A_s=analysis.tailS,
            tailUB_A=analysis.tailUB, tailUS_A_s=analysis.tailUS,
            tailOk=analysis.tailOk, fit=analysis.fit,
            wPort_J=0.0, dU_J=0.0, dissipated_J=0.0, energyResidual_J=0.0,
            flags=flags, usableForPair=analysis.usableForPair, truth=None,
        )
        if not is_proto_b:
            r = dv / cfg.trigInterval_s
            step.kuhn = KuhnInfo(
                iMeas_A=i_arr[0], rampRate_Vps=r,
                cKuhn_F=abs(i_arr[0] / r),
                cKuhnLeakCorrected_F=abs((i_arr[0] - apertures[0].i_background_A) / r),
                apertureStart_s=win_a[0])

        tail_b_history.append(abs(analysis.tailB))
        stop: Optional[str] = None
        if "RANGE_OVERLOAD" in step_flags:
            stop = "OVERLOAD"
        elif "COMPLIANCE_EXCEEDED" in step_flags:
            stop = "COMPLIANCE"
        else:
            # Легаси-стоп «рост утечки» выключен при включённой
            # защите (v1.4.0): работает детектор-разворот.
            if (not (cfg.protection is not None and cfg.protection.enabled) and
                    abs(analysis.tailB) > 10 * cfg.tailLimit_A and
                    len(tail_b_history) >= 3):
                L = len(tail_b_history)
                if tail_b_history[L - 3] < tail_b_history[L - 2] < tail_b_history[L - 1]:
                    stop = "BREAKDOWN_OR_LEAKAGE_GROWTH"
            if not stop and cfg.stopOnTailFail and not analysis.tailOk:
                stop = "TAIL_NOT_SETTLED"
        return step, stop

    def run(self, progress: Optional[Callable[[str], bool]] = None) -> List[RunResult]:
        cfg = self.cfg
        validate_config(cfg)
        self._configure()
        aperture = aperture_from_config(cfg)
        win_a, win_b = aperture_times(cfg)
        n_win = len(win_a)
        is_proto_b = cfg.protocol == "aperture_charge"
        eff_tail_points = min(cfg.tailPoints, n_win)
        # ---- Рампа с выносом (v1.4.0): период шага из расписания (без ВЧ) ----
        schedule_period_s = (max(win_b[-1], cfg.tranDelay_s + cfg.tranTime_s) if is_proto_b
                             else cfg.trigInterval_s)
        ramp_plan = build_ramp_plan(cfg, schedule_period_s)
        v_step = ramp_plan.vStepUsed_V
        ramp_info = ramp_info_from_plan(ramp_plan)
        # ---- План ветвей с защитой (v1.5.0): семантика ветвей — таблица
        # DIRECTION_TABLE; HardwareRunner идёт по плану (защита здесь
        # ОСТАНАВЛИВАЕТ прогон с возвратом к preBias, план не правит).
        branch_plan = build_branch_plan(cfg, ramp_plan)
        fwd_from = branch_plan.anchors["ramp_entry"]
        fwd_to = branch_plan.anchors["ramp_exit"]
        fwd_points = branch_plateaus(fwd_from, fwd_to, v_step)
        n_steps = len(fwd_points) - 1

        runs: List[RunResult] = []
        executed = 0
        stop_reason: Optional[str] = None
        tail_b_history: List[float] = []
        interrupted = False

        analysis_options = AnalyzeOptions(
            model=cfg.fitModel, gapMode=cfg.gapMode, gapCurrentBound_A=cfg.gapCurrentBound_A,
            tailPoints=eff_tail_points, tailLimit_A=cfg.tailLimit_A,
            slopeLimit_A_s=cfg.slopeLimit_A_s, kFactor=cfg.kFactor,
            uCurrentCommon_A=cfg.uCurrentCommon_A, uLeakCommon_A=cfg.uLeakCommon_A,
            uClockRel=cfg.uClockRel, uDv_V=cfg.uDv_V,
        )

        def make_run(direction: str, cycle: int) -> RunResult:
            label = DIRECTION_TABLE[direction].label   # метка — данные таблицы
            if cfg.cycles > 1:
                label += f", цикл {cycle}"
            return RunResult(
                id=_new_run_id(), label=label, direction=direction, cycle=cycle,
                protocol=cfg.protocol, config=replace(cfg),
                dut=DutModel(kind="hardware", label="Реальный DUT (прибор)"),
                timing=RunTiming(
                    tranDelay_s=cfg.tranDelay_s, acqDelay_s=cfg.acqDelay_s,
                    tranTime_s=cfg.tranTime_s, interval_s=cfg.trigInterval_s,
                    aperture_s=aperture, firstA_s=win_a[0], firstB_s=win_b[0],
                    lastB_s=win_b[-1],
                    initialGap_s=win_a[0] - (cfg.tranDelay_s + cfg.tranTime_s),
                    deadTime_s=cfg.trigInterval_s - aperture,
                ),
                createdAt=datetime.now().astimezone().isoformat(timespec="seconds"),
                rampInfo=ramp_info,
            )

        try:
            # Подготовка §7.1.
            self.visa.set_timeout_ms(max(10000, int(cfg.preBiasDuration_s * 1000 + 30000)))
            self.visa.write(":OUTP ON")
            prebias_confirmed = cfg.preBiasDuration_s > 0
            if cfg.preBiasDuration_s > 0:
                self.visa.write(f":SOUR:VOLT {fmt_scpi(cfg.preBias_V)}")
                time.sleep(cfg.preBiasDuration_s)
                if cfg.settleDIdt_A_s > 0:
                    prebias_confirmed = self._settle_check() <= cfg.settleDIdt_A_s

            # Защита Е7-12 (v1.4.0): детектор пробоя по данным B2910BL.
            # Срабатывание → немедленный однократный разворот (возврат к preBias):
            # SMU держит последнюю запрограммированную точку — блокировка
            # оставила бы DUT под опасным смещением.
            hw_detector = (BreakthroughDetector(cfg.protection.detector)
                           if cfg.protection is not None and cfg.protection.enabled else None)
            hw_probes: List[BreakthroughProbe] = []
            hw_reversal_done = False

            # ---- ПРОГОН ПО ПЛАНУ ВЕТВЕЙ (v1.5.0): записи плана несут цикл,
            # направление и границы ветви — ни одного тернарника по направлению.
            for branch in branch_plan.branches:
                if stop_reason or interrupted:
                    break
                direction = branch.direction
                cycle = branch.cycle
                points = branch_plateaus(branch.fromV, branch.toV, v_step)
                run: Optional[RunResult] = None
                i_all: List[float] = []
                if is_proto_b:
                    first_point = points[0]
                    if abs(first_point - cfg.preBias_V) > 1e-9:
                        self.visa.write(f":SOUR:VOLT {fmt_scpi(first_point)}")
                        time.sleep(max(cfg.preBiasDuration_s, 0.1))
                else:
                    # Протокол A: вся развёртка одним блоком — читаем до цикла шагов.
                    # Развёртка — ФИЗИЧЕСКАЯ рампа с выносом (v1.4.0).
                    self._sweep_setup(direction,
                                      from_v=branch.fromV,
                                      to_v=branch.toV,
                                      v_step=v_step)
                    n_points = n_steps + 1
                    self.visa.write(f":TRIG:TIM {fmt_scpi(cfg.trigInterval_s)}")
                    self.visa.write(f":TRIG:COUN {n_points}")
                    self.visa.write(f":TRIG:TRAN:DEL {fmt_scpi(cfg.tranDelay_s)}")
                    self.visa.set_timeout_ms(int((n_points * cfg.trigInterval_s + 60) * 1000))
                    self.visa.write(":OUTP ON")
                    self.visa.write(":INIT:IMM")
                    self.visa.write("*WAI")
                    i_all = self.visa.query_values(":FETC:ARR:CURR?")
                    self.visa.write(":OUTP OFF")
                    if len(i_all) < n_points:
                        raise InstrumentError(
                            f"Развёртка: ожидалось {n_points} точек, получено {len(i_all)}")
                for k in range(n_steps):
                    if stop_reason or interrupted:
                        break
                    v_prev = points[k]
                    v_next = points[k + 1]
                    pre_settled = prebias_confirmed if executed == 0 else k > 0

                    if is_proto_b:
                        i_arr = self._run_step_B(v_prev, v_next)
                        u_arr = [cfg.uIOffset_A + cfg.uIGainRel * abs(x) for x in i_arr]
                    else:
                        # Точки развёртки уже прочитаны одним блоком (выше).
                        i_arr = [i_all[k]]
                        u_arr = [cfg.uIOffset_A + cfg.uIGainRel * abs(i_all[k])]

                    step, stop = self._analyze_step(
                        direction, k, v_prev, v_next, pre_settled, i_arr, u_arr,
                        win_a, win_b, n_win, is_proto_b, eff_tail_points,
                        analysis_options, tail_b_history)
                    if run is None:
                        run = make_run(direction, cycle)
                        runs.append(run)

                    # Защитный шаг рампы (v1.4.0): середина вне отчётного участка
                    is_guard = (ramp_plan.guardSteps > 0 and
                                step_is_guard(v_prev, v_next,
                                              ramp_plan.reportedLow_V,
                                              ramp_plan.reportedHigh_V))
                    if is_guard:
                        step.isGuard = True
                        if "RAMP_GUARD" not in step.flags:
                            step.flags.append("RAMP_GUARD")

                    run.steps.append(step)
                    run.cvCurve.append(CvPoint(
                        vMid_V=step.vMid_V, cSec_F=step.cSec_F, uC_F=step.uC_F,
                        cSecTrue_F=None, direction=direction,
                        usable=step.usableForPair, isGuard=is_guard))
                    executed += 1
                    if progress is not None:
                        if not progress(f"{run.label}: шаг {k + 1}/{n_steps}"):
                            interrupted = True
                            stop = "USER_STOP"

                    # ---- Защита Е7-12: детектор производной утечки (v1.4.0) ----
                    if hw_detector is not None and not stop:
                        if is_proto_b:
                            i_leak = step.tailB_A
                            u_leak = step.tailUB_A
                        else:
                            i_leak = (step.kuhn.iMeas_A if step.kuhn is not None
                                      else (step.apertures[0].i_avg_A
                                            if step.apertures else 0.0))
                            u_leak = step.apertures[0].u_i_A if step.apertures else 0.0
                        probe = hw_detector.push(step.vMid_V, i_leak, u_leak)
                        hw_probes.append(probe)
                        step.protection = probe
                        if probe.tripped and "PROTECTION_WINDOW_TRIPPED" not in step.flags:
                            step.flags.append("PROTECTION_WINDOW_TRIPPED")
                        if hw_detector.confirmed and not hw_reversal_done:
                            # ОДНОКРАТНЫЙ РАЗВОРОТ РАМПЫ: немедленный возврат
                            # смещения к preBias (SMU держит последнюю точку —
                            # блокировка недопустима), измерение завершено.
                            hw_reversal_done = True
                            run.stopped = True
                            run.stopReason = "PROTECTION_REVERSAL"
                            if "PROTECTION_REVERSED" not in run.steps[-1].flags:
                                run.steps[-1].flags.append("PROTECTION_REVERSED")
                            run.protection = ProtectionSummary(
                                enabled=True, triggered=True, triggerStep=k,
                                triggerV_V=v_next, damaged=False, damagedStep=None,
                                probeLog=hw_probes[:])
                            stop_reason = "PROTECTION_REVERSAL"
                    if stop:
                        stop_reason = stop
                        run.stopped = True
                        run.stopReason = stop
                if run is not None and run.protection is None and hw_detector is not None:
                    run.protection = ProtectionSummary(
                        enabled=True, triggered=False, triggerStep=None,
                        triggerV_V=None, damaged=False, damagedStep=None,
                        probeLog=hw_probes[:])
            # Площадь петли (§10) — общий блок с офлайн-моделью (_loop_areas).
            _loop_areas(runs)
            if interrupted and runs and not stop_reason:
                runs[-1].stopped = True
                runs[-1].stopReason = "USER_STOP"
            return runs
        finally:
            try:
                # Безопасный возврат bias и выключение выхода — в т.ч. после
                # разворота защиты (SMU держит последнюю запрограммированную точку).
                self.visa.write(f":SOUR:VOLT {fmt_scpi(self.cfg.preBias_V)}")
                self.visa.write(":OUTP OFF")
            except Exception as e:  # noqa: BLE001 — лучшее усилие: отказ в журнал
                self.visa.note(f"возврат bias/выключение выхода не прошли: {e}")

# ============================== Е7-12: КОП-журнал и драйвер реального прибора ==============================


def e712_kop_log(cfg: E712Config, steps: List[Tuple[str, int, float, int]]) -> str:
    """Журнал КОП-обмена с Е7-12 для реального прогона (аналог .scpi).

    Только адресация и режим CG из E712_GUI_v1_5_0.py; байты смещения отсутствуют.
    steps: список (direction, step, vSourceNext_V, nTrigger).
    """
    def hx(b: int) -> str:
        return "0x" + hex(b)[2:].upper().zfill(2)

    lines: List[str] = [
        "' Е7-12 — КОП-журнал для реального прогона (только режим CG)",
        "' Протокол: E712_GUI_v1_5_0.py (табл. 5/6 ТО 2.724.011); адресация — UsbGpib V2",
        "' СМЕЩЕНИЕ ОТ Е7-12 НЕ ИСПОЛЬЗУЕТСЯ НИКОГДА: байты 0x48/0x40/0x5x/0x6x/0x7x запрещены;",
        "' смещение подаёт B2910BL через штатный вход Е7-12 (20 кОм в DC-ветви, METHOD §2).",
        "' Коррекция электрической длины фикстуры — штатная в Е7-12 (§10). Предел системы: 200 В (§12).",
        "",
        "' --- Подключение: СОБСТВЕННЫЙ VISA-ресурс Е7-12 — адаптер UsbGpib V2 (VID 03EB, PID 2065)",
        "' Два прибора = две независимые VISA-сессии: ресурс Е7-12 НЕ является ресурсом SMU B2910BL",
    ]
    visa_resource = (getattr(cfg, "visaResource", "") or "").strip()
    if visa_resource:
        lines.append(f"OPEN {visa_resource}  ' rm.open_resource({visa_resource!r}) — "
                     "собственный VISA-ресурс Е7-12")
    else:
        lines.append("' VISA-ресурс не задан — автопоиск адаптера UsbGpib V2 по VID 03EB / PID 2065")
    lines += [
        f"!addr {cfg.gpibAddr}",
        "!autoid off",
        "' --- СБУ (DCL) — исходное состояние прибора (запись регистров не читается)",
        "<DCL>  ' instr.clear() — интерфейсная команда с ATN, НЕ байт данных",
        "",
        "' --- Настройка CG одним пакетом: режим, предел, уровень (табл. 5)",
        f"<DATA {hx(E712_MODE_CG)}>  ' режим CG (C‖G, параллельная схема)",
        f"<DATA {hx(E712_RANGE_CODES[cfg.range])}>  ' предел {cfg.range}",
        f"<DATA {hx(E712_LEVEL_CODES[cfg.level])}>  ' уровень {cfg.level}",
        "",
        "' --- На каждое плато шага: ЗАП (GET, с ATN) → чтение РС и АС по handshake до КП (EOI)",
        "' Формат ответа: 11 байт ASCII «[±]N.NNNN E [±]NN[ед.]», значение в СИ (Ф, См).",
    ]
    for direction, step, v_next, n_trigger in steps:
        # Подпись — данные таблицы DIRECTION_TABLE; направления вне таблицы
        # («hold» — ВЧ-точка без смещения, hf_zero) — direction_short (v1.6.0):
        # без хода по рампе нет и «хода» в подписи.
        rule = DIRECTION_TABLE.get(direction)
        ru = f"{rule.short} ход" if rule is not None else direction_short(direction)
        lines.append(f"' шаг {step} ({ru}): плато V_S = {v_next} В")
        for _ in range(n_trigger):
            lines += [
                "<GET>  ' ЗАП — запуск цикла измерения (счётчик тактов → 0)",
                f"<DATA {hx(E712_OUT_PC)}>  ' вывод РС — Cp (ОЗУ Мс15)",
                "<READ 11>  ' чтение 11 байт до EOI",
                f"<DATA {hx(E712_OUT_AC)}>  ' вывод АС — Gp (ОЗУ Мс16)",
                "<READ 11>  ' чтение 11 байт до EOI",
            ]
    lines += ["", "' --- Завершение: СБУ (DCL); выход адаптера — закрыть VISA-сессию", "<DCL>"]
    return "\n".join(lines) + "\n"


def e712_decode_measurement(data: bytes) -> Tuple[float, str]:
    """Декодирует одну посылку Е7-12 (11 байт ASCII) → (значение_СИ, единица).

    Порт decode_measurement из E712_GUI_v1_5_0.py (табл. 9):
    значение = мантисса(5 цифр) × 10^порядок; C → Ф, G → См.
    """
    digits: List[str] = []
    exp_digits: List[str] = []
    sign = 1.0
    exp_sign = 1
    saw_sep = False
    unit = ""
    unit_codes = {0x03: ("C", "F"), 0x0C: ("L", "H"), 0x07: ("G", "S"),
                  0x02: ("R", "Ohm"), 0x04: ("D", ""), 0x05: ("E", "")}
    for byte in data:
        if isinstance(byte, str):
            byte = ord(byte)
        upper = byte & 0xF0
        lower = byte & 0x0F
        if upper == 0x20:  # знак
            if lower == 0x0D and not saw_sep:
                sign = -1.0
            elif lower == 0x0D:
                exp_sign = -1
        elif upper == 0x30 and lower <= 9:  # цифра
            (exp_digits if saw_sep else digits).append(str(lower))
        elif upper in (0x40, 0x50):  # единица/разделитель
            ch = unit_codes.get(lower, ("?", "?"))[0]
            if ch == "E":
                saw_sep = True
            elif ch != "?":
                unit = unit_codes[lower][1]
    mantissa = int("".join(digits).rjust(5, "0")) if digits else 0
    exponent = int("".join(exp_digits)) if exp_digits else 0
    return sign * mantissa * (10.0 ** (exp_sign * exponent)), unit


class E712Driver:
    """Драйвер реального Е7-12 через адаптер UsbGpib V2 (pyvisa) — только CG.

    Е7-12 — самостоятельный автономный прибор с цифровым портом управления
    КОП. У него СОБСТВЕННЫЙ VISA-ресурс — отдельный USB-КОП адаптер UsbGpib
    V2 (VID 0x03EB, PID 0x2065), НЕ ресурс SMU B2910BL: два прибора = две
    независимые VISA-сессии. Порядок выбора ресурса при connect():
      1) аргумент resource (если задан);
      2) cfg.visaResource — собственный VISA-ресурс из паспорта ВЧ-опции;
      3) автопоиск адаптера UsbGpib V2 по VID/PID в rm.list_resources().

    Из E712_GUI_v1_5_0.py взяты ТОЛЬКО адресация и команды CG:
      - адаптер UsbGpib V2: «!addr N» (КОП-адрес), «!autoid off» (обязательно —
        иначе адаптер шлёт «*IDN?» КАК ДАННЫЕ и портит регистры прибора);
      - интерфейсные команды (табл. 6, с ATN): ЗАП = GET → assert_trigger(),
        СБУ = DCL → clear(); байтом данных их посылать НЕЛЬЗЯ;
      - байты данных (табл. 5): CG 0x03, уровень/предел, селекторы ОЗУ 0x38/0x30;
      - вывод: 11 байт ASCII до КП (EOI); ОЗУ отдаёт прошлый отсчёт —
        свежесть гарантируется ЗАП + чтением по handshake (цикл 0.15…0.5 с).

    СМЕЩЕНИЕ ОТ Е7-12 НИКОГДА НЕ ИСПОЛЬЗУЕТСЯ: байты E712_FORBIDDEN_BYTES
    блокируются _write_data_bytes (белый список только CG).
    """

    def __init__(self, cfg: E712Config, resource: Optional[str] = None):
        self.cfg = cfg
        self.resource = resource
        self.rm = None
        self.inst = None
        self.log: List[str] = []
        self._pulse_warned = False  # однократная фиксация отказа pulse indicator

    def _record(self, direction: str, data: str) -> None:
        self.log.append(f"{direction} {data.strip()[:200]}")
        if len(self.log) > 4000:
            del self.log[:2000]

    def note(self, text: str) -> None:
        """Служебная запись в журнал обмена (не TX/RX): отказы лучшего усилия
        пишутся СЮДА, а не глотаются молча (закрытие, возврат bias)."""
        self._record("!!", text)

    def _pulse_indicator(self) -> None:
        """USBTMC pulse indicator request — нужен перед командами адаптера
        (E712_GUI_v1_5_0.py: _pulse_indicator)."""
        try:
            self.inst.control_in(request_type=0xA1, request=0x40, value=0, index=0, length=1)
        except Exception as e:  # noqa: BLE001 — лучшее усилие (не все адаптеры
            # отвечают): отказ пишется в журнал ОДНОКРАТНО (иначе — spam на
            # каждую команду; без журнала — молчаливое глотание)
            if not self._pulse_warned:
                self._pulse_warned = True
                self._record("!!", f"pulse indicator не поддержан адаптером: {e}")

    def _adapter_cmd(self, cmd: str) -> None:
        self._pulse_indicator()
        self.inst.write(cmd)
        self._record(">>", cmd)

    def _find_usbgpib_resource(self) -> Optional[str]:
        for r in self.rm.list_resources():
            low = r.lower()
            if (f"0x{USB_GPIB_V2_VID:04x}" in low and f"0x{USB_GPIB_V2_PID:04x}" in low) or \
               (f"{USB_GPIB_V2_VID:04x}" in low and f"{USB_GPIB_V2_PID:04x}" in low):
                return r
        return None

    def connect(self) -> str:
        """Открытие сессии: адаптер → !addr → !autoid off → СБУ (DCL).

        Собственный VISA-ресурс Е7-12: resource > cfg.visaResource > автопоиск
        (VID/PID адаптера UsbGpib V2). Байты смещения (группы 0x4_/0x5_/0x6_/0x7_)
        НЕ отправляются никогда; аппаратный выключатель внутреннего смещения
        Е7-12 должен быть ОТКЛ.
        """
        try:
            import pyvisa  # ленивый импорт
        except ImportError as e:
            raise InstrumentError(
                "Модуль pyvisa не установлен: pip install pyvisa pyvisa-py") from e
        try:
            self.rm = pyvisa.ResourceManager()
        except Exception as e:  # noqa: BLE001
            raise InstrumentError(
                "ResourceManager не открыт — установите VISA-бэкенд: " + str(e)) from e
        # Собственный VISA-ресурс Е7-12 (НЕ ресурс SMU): аргумент > паспорт > автопоиск
        resource = (self.resource
                    or (getattr(self.cfg, "visaResource", "") or "").strip()
                    or self._find_usbgpib_resource())
        if not resource:
            raise InstrumentError(
                f"Адаптер UsbGpib V2 (VID 0x{USB_GPIB_V2_VID:04X}, "
                f"PID 0x{USB_GPIB_V2_PID:04X}) не найден: "
                f"{list(self.rm.list_resources())}")
        self.inst = self.rm.open_resource(resource, open_timeout=5000)
        self.inst.timeout = 5000
        self.inst.write_termination = "\n"
        try:
            self._adapter_cmd(f"!addr {self.cfg.gpibAddr}")
        except Exception as e:  # noqa: BLE001 — некритично: адрес может быть
            # в конфиге адаптера, но отказ фиксируется в журнале КОП-обмена
            self._record("!!", f"!addr {self.cfg.gpibAddr} не принят (адрес в "
                               f"конфиге адаптера?): {e}")
        # AutoID OFF: иначе адаптер шлёт «*IDN?» как данные — портит регистры (e712_kop.py).
        self._adapter_cmd("!autoid off")
        # СБУ (DCL): исходное состояние. Смещение не трогаем — оно никогда не используется.
        self.inst.clear()
        self._record(">>", "<DCL> (СБУ)")
        # Настройка CG одним пакетом: режим, предел, уровень (табл. 5).
        self.setup_cg()
        return resource

    @property
    def connected(self) -> bool:
        return self.inst is not None

    def _write_data_bytes(self, codes: Sequence[int], label: str = "") -> None:
        """Отправляет байты ДАННЫХ (без ATN) с белым списком CG.

        Байт вне e712_allowed_bytes() (в т.ч. любые байты смещения) — ошибка:
        посторонний байт пишет чужой регистр (дешифрация старшего ниббла ROM Мс9).
        """
        allowed = e712_allowed_bytes()
        for c in codes:
            if c not in allowed:
                raise InstrumentError(
                    f"Байт 0x{c:02X} вне белого списка CG (смещение Е7-12 "
                    "не используется никогда) — передача заблокирована")
        payload = bytes(codes)
        self.inst.write_raw(payload)
        self._record(">>", f"<DATA {payload.hex(' ').upper()}> {label}")

    def setup_cg(self) -> None:
        """Режим CG: [CG, предел, уровень] одним пакетом (measure_once pattern)."""
        self._write_data_bytes(
            [E712_MODE_CG, E712_RANGE_CODES[self.cfg.range],
             E712_LEVEL_CODES[self.cfg.level]],
            label="SETUP CG")

    def trigger(self) -> None:
        """ЗАП = GET (интерфейсная команда с ATN) — не байт данных."""
        self.inst.assert_trigger()
        self._record(">>", "<GET> (ЗАП)")

    def _read_measurement(self, out_code: int, label: str) -> Tuple[float, str]:
        self._write_data_bytes([out_code], label=f"SELECT {label}")
        data = self.inst.read_raw()
        self._record("<<", repr(data[:24]))
        if not data:
            raise InstrumentError(f"Е7-12 не ответил на селектор {label} (таймаут)")
        return e712_decode_measurement(data[:11])

    def measure_once(self) -> Tuple[float, float]:
        """Одно измерение CG: ЗАП (GET) → чтение РС (Cp) и АС (Gp) по handshake.

        Е7-12 не выдаёт данные автоматически после ЗАП: пишутся в ОЗУ Мс15/Мс16;
        чтение — селекторами 0x38/0x30, адаптер ждёт КП (EOI), sleep не нужен.
        Возвращает (Cp_Ф, Gp_См).
        """
        self.trigger()
        c_p, unit_c = self._read_measurement(E712_OUT_PC, "РС")
        g_p, unit_g = self._read_measurement(E712_OUT_AC, "АС")
        if unit_c not in ("F", ""):
            raise InstrumentError(f"Неожиданная единица Cp: «{unit_c}» (ожидалась Ф)")
        if unit_g not in ("S", ""):
            raise InstrumentError(f"Неожиданная единица Gp: «{unit_g}» (ожидалась См)")
        return c_p, g_p

    def measure_averaged(self) -> Tuple[float, float]:
        """Усреднение по cfg.averages запускам (темп задаёт сам прибор)."""
        n = max(1, self.cfg.averages)
        c_acc = g_acc = 0.0
        for _ in range(n):
            c_p, g_p = self.measure_once()
            c_acc += c_p
            g_acc += g_p
        return c_acc / n, g_acc / n

    def close(self) -> None:
        # Лучшее усилие, но не молчаливое: отказы — в журнал КОП-обмена.
        try:
            if self.inst is not None:
                try:
                    self.inst.clear()  # СБУ — исходное состояние
                except Exception as e:  # noqa: BLE001 — лучшее усилие при закрытии
                    self._record("!!", f"СБУ при закрытии не прошла: {e}")
                self.inst.close()
        finally:
            self.inst = None
            if self.rm is not None:
                try:
                    self.rm.close()
                except Exception as e:  # noqa: BLE001 — лучшее усилие при закрытии
                    self._record("!!", f"ResourceManager не закрылся: {e}")
                self.rm = None


def execute_hf_zero_hw(driver: E712Driver, e712: E712Config,
                      progress: Optional[Callable[[str], bool]] = None) -> List[RunResult]:
    """Тип «ВЧ без смещения» — АППАРАТНЫЙ путь (v1.6.0): реальный Е7-12.

    Панель «Приборы и тип измерения» подключает Е7-12 (СОБСТВЕННЫЙ VISA-ресурс
    UsbGpib V2 + КОП-адрес + режим CG уже установлены в connect); здесь —
    одно усреднённое измерение Cp‖Gp через measure_averaged() (n = averages
    запуск ЗАП, темп задаёт сам прибор). Структуры прогона — те же, что и в
    офлайн-модели (_execute_hf_zero), чтобы GUI и экспорт работали одинаково.
    Вызывается из рабочего потока (pyvisa-сессия Е7-12 однопоточная)."""
    if driver is None or not driver.connected:
        raise InstrumentError("Е7-12 не подключён: нажмите «Подключить» на панели "
                              "«Приборы и тип измерения» (собственный VISA-ресурс "
                              "UsbGpib V2, НЕ ресурс SMU)")
    validate_e712(e712)
    n_hf = max(1, int(e712.averages))
    t_hold = 2.0 * e712.timeBoundS_s + n_hf * e712.cycleTime_s
    if progress is not None:
        progress(f"Е7-12: ЗАП ×{n_hf} (усреднение)")
    c_p, g_p = driver.measure_averaged()
    run = RunResult(
        id=_new_run_id(), label="ВЧ без смещения (Е7-12, 1 МГц, прибор)", direction="hold",
        cycle=1, protocol="hf", config=MeasurementConfig(),
        # Аппаратный путь: DUT — реальный, модель неприменима (kind="hw");
        # числовые поля — физический ноль (< МЗР), НЕ nan: nan — отказ по
        # имени, а не значение поля (v1.5.0).
        dut=DutModel(kind="hw", label="(реальный DUT — модель неприменима)"),
        createdAt=datetime.now().astimezone().isoformat(timespec="seconds"))
    record = HfRecord(
        run=run.label, direction="hold", step=0,
        start_s=e712.timeBoundS_s, end_s=e712.timeBoundS_s + n_hf * e712.cycleTime_s,
        plateauStart_s=0.0, plateauEnd_s=t_hold,
        frequency_Hz=E712_FREQUENCY_HZ, g_S=g_p, b_S=2.0 * math.pi * E712_FREQUENCY_HZ * c_p,
        vacRms_V=e712.vacRms_V, vdc_V=0.0, cP_F=c_p, insidePlateau=True, vdcDiff_V=0.0)
    step = StepResult(
        step=0, direction="hold", vBefore_V=0.0, vAfter_V=0.0, vMid_V=0.0, dv_V=0.0,
        preSettled=True, apertures=[], gaps_s=[], gapDuration_s=0.0,
        qObs_C=0.0, uQ_C=0.0, qGapModel_C=0.0, qGapBound_C=0.0,
        qCorrected_C=0.0, cSec_F=0.0, uC_F=0.0,
        tailB_A=0.0, tailS_A_s=0.0, tailUB_A=0.0, tailUS_A_s=0.0, tailOk=True,
        fit=None, wPort_J=0.0, dU_J=0.0, dissipated_J=0.0, energyResidual_J=0.0,
        flags=["HF_ZERO_BIAS", "HF_HW"], usableForPair=False,
        vSourceBefore_V=0.0, vSourceAfter_V=0.0,
        iBiasBefore_A=0.0, iBiasAfter_A=0.0, rBias_ohm=e712.rBias_ohm, hf=[record])
    run.steps.append(step)
    run.hfCurve.append(HfCurvePoint(
        vdc_V=0.0, cP_F=c_p, g_S=g_p, direction="hold",
        insidePlateau=True, usable=True))
    run.rBias_ohm = e712.rBias_ohm
    return [run]


# ============================== Послойная модель APD (reach-through) ==============================
# Порт inbox/APD_LAYER/apd_layer_model.py (репозиторий czts-spec/APDCV) на
# ЧИСТУЮ СТАНДАРТНУЮ БИБЛИОТЕКУ: numpy → списки/комплексные числа Python,
# формулы и параметры ПО УМОЛЧАНИЮ — вербатим из первоисточника.
#
# Модель: 1D, приближение полного обеднения, n+ сторона пренебрежимо тонкая;
# обеднённая область = ёмкость C_dep; необеднённый стек слоёв = последова-
# тельные RC (σ = qμN). Выход: C_dep(V) [= квазистатика без медленных ловушек],
# C_p(V, f), G_p/ω, ωτ_eff(V) и поверхность C_p(V, f) для 3D-графика.
#
# ВСЕ ПАРАМЕТРЫ В APD_CONFIG_DEFAULT — УСЛОВНЫЕ (иллюстративный reach-through
# Si APD), замените своими. Пробой НЕ моделируется (обратное смещение до 120 В).
# Эталонные числа (apd_layer_model.csv, строки V=0.5 и V=120) зашиты в
# apd_model_self_check() и сверяются в --self-check с допуском 1e-9 (отн.).

#: Эталонные постоянные первоисточника (q, Кл; eps0, Ф/см).
APD_Q = 1.602176634e-19
APD_EPS0 = 8.8541878e-14


@dataclass(frozen=True)
class ApdLayerConfig:
    """Один слой стека APD — от p-n перехода вглубь (строка таблицы слоёв).

    N — легирование, см⁻³; d — толщина, см; mu — подвижность дырок,
    см²/(В·с) (удельное сопротивление слоя ρ = 1/(q·mu·N))."""
    name: str
    N: float
    d: float
    mu: float


#: КОНФИГУРАЦИЯ ПО УМОЛЧАНИЮ — ВЕРБАТИМ CONFIG из apd_layer_model.py:
#: слои p (заряд/умножение) → π (поглощение) → p+ (подложка), площадь
#: 100×100 мкм, eps_r = 11.7 (Si), Vbi = 0.9 В; сетка V — linspace(0.5, 120,
#: 400) (обратное смещение, пробой не моделируется); f_meas = 1 МГц; сетка
#: частот — logspace(1e3…1e9, 61 точка).
APD_CONFIG_DEFAULT: Dict = dict(
    layers=[
        ApdLayerConfig("p (заряд/умножение)", 4e15, 5e-4, 400),
        ApdLayerConfig("π (поглощение)", 1e13, 30e-4, 450),
        ApdLayerConfig("p+ (подложка)", 1e19, 10e-4, 60),
    ],
    area_cm2=(100e-4) ** 2,   # 100×100 мкм (из λ/L в All_bridges.md)
    eps_r=11.7, Vbi=0.9,      # В
    V=[i * (120.0 - 0.5) / 399 + 0.5 for i in range(400)],  # linspace(0.5, 120, 400)
    f_meas=1e6,               # частота измерения, Гц
    f_grid=[10.0 ** (3 + 6 * i / 60) for i in range(61)],   # logspace(3, 9, 61)
)


def _apd_build(cfg: Dict) -> Tuple[List[float], List[float], float]:
    """Дискретизация слоёв (порт build()): шаг dx = 5 нм, центры ячеек
    x = (i + 0.5)·dx + x0. Возвращает (x, N, dx) — центры и легирование."""
    dx = 5e-7  # 5 нм
    xs: List[float] = []
    Ns: List[float] = []
    x0 = 0.0
    for L in cfg["layers"]:
        n = int(round(L.d / dx))
        for k in range(n):
            xs.append((k + 0.5) * dx + x0)
            Ns.append(L.N)
        x0 += L.d
    return xs, Ns, dx


def _apd_interp(xp: List[float], fp: List[float], x: float) -> float:
    """np.interp на списках: кусочно-линейная интерполяция, значения за
    краями диапазона ОГРАНИЧЕНЫ крайними (numpy.interp: clamped)."""
    if x <= xp[0]:
        return fp[0]
    if x >= xp[-1]:
        return fp[-1]
    lo, hi = 0, len(xp) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xp[mid] <= x:
            lo = mid
        else:
            hi = mid
    slope = (fp[hi] - fp[lo]) / (xp[hi] - xp[lo])
    return slope * (x - xp[lo]) + fp[lo]


def compute_apd_model(cfg: Optional[Dict] = None) -> Dict:
    """Послойная модель APD (порт model()): C_dep(V), C_p(V, f_meas),
    G_p/ω, ωτ_eff и поверхность C_p(V, f) — чистая стандартная библиотека.

    V(w) = q/ε ∫₀^w x·N dx (полное обеднение до w) — накопительная сумма по
    ячейкам; w(V) = interp(V + Vbi, Vw, x) с ограничением по краям, затем
    clamp к полной толщине Lt; C_dep = ε·A/w. Необеднённый стек: у каждого
    слоя остаток t_i = d_i − min(max(w − start_i, 0), d_i); слой с t ≤ 1e-9
    пропускается; G_i = A/(ρ_i·t_i), C_i = ε·A/t_i — последовательные RC:
    Z += 1/(G_i + i·ω·C_i), R_dc += ρ_i·t_i/A (комплексная арифметика Python).
    На f_meas: Y = 1/(Z + 1/(i·ω·C_dep)); C_p = Im Y/ω; G_p/ω = Re Y/ω;
    ωτ_eff = ω·R_dc·C_dep; δ = 100·(1 − C_p/C_dep).

    Поверхность C_p(V, f) — ДЛЯ ФИГУРЫ: V прорежен ::8 (50 точек) × все 61
    частота (как рисунок первоисточника); CSV-величины (V, w, C_dep, C_p,
    G_p/ω, ωτ, δ) считаются на полной сетке 400 точек."""
    cfg = cfg if cfg is not None else APD_CONFIG_DEFAULT
    A = cfg["area_cm2"]
    eps = cfg["eps_r"] * APD_EPS0
    x, N, dx = _apd_build(cfg)
    # V(w) = q/ε ∫ x N dx (полное обеднение до w) — накопительная сумма.
    Vw: List[float] = []
    s = 0.0
    for xi, Ni in zip(x, N):
        s += APD_Q * xi * Ni * dx
        Vw.append(s / eps)
    Lt = sum(L.d for L in cfg["layers"])
    V = cfg["V"]
    w = [min(_apd_interp(Vw, x, v + cfg["Vbi"]), Lt) for v in V]
    Cdep = [eps * A / wi for wi in w]
    # Необеднённый стек: начала слоёв и удельные сопротивления.
    starts: List[float] = []
    acc = 0.0
    for L in cfg["layers"]:
        starts.append(acc)
        acc += L.d
    rho = [1.0 / (APD_Q * L.mu * L.N) for L in cfg["layers"]]

    def stack_Z(wv: float, om: float) -> Tuple[complex, float]:
        """Последовательные RC остатков слоёв: (Z, R_dc)."""
        Z = 0j
        Rdc = 0.0
        for L, st, r in zip(cfg["layers"], starts, rho):
            t = L.d - min(max(wv - st, 0.0), L.d)
            if t <= 1e-9:
                continue
            Gi = A / (r * t)
            Ci = eps * A / t
            Z += 1.0 / (Gi + 1j * om * Ci)
            Rdc += r * t / A
        return Z, Rdc

    om_m = 2.0 * math.pi * cfg["f_meas"]
    Cp_m: List[float] = []
    Gpw_m: List[float] = []
    wtau: List[float] = []
    for wv, Cd in zip(w, Cdep):
        Zn, Rdc = stack_Z(wv, om_m)
        Y = 1.0 / (Zn + 1.0 / (1j * om_m * Cd))
        Cp_m.append(Y.imag / om_m)
        Gpw_m.append(Y.real / om_m)
        wtau.append(om_m * Rdc * Cd)
    delta = [100.0 * (1.0 - cp / cd) for cp, cd in zip(Cp_m, Cdep)]
    # Поверхность для ФИГУРЫ (3D C_p(V,f)): V[::8] × f_grid.
    Fg = cfg["f_grid"]
    Cp_f: List[List[float]] = []
    for wv, Cd in zip(w[::8], Cdep[::8]):
        row: List[float] = []
        for f in Fg:
            om = 2.0 * math.pi * f
            Zn, _rdc = stack_Z(wv, om)
            row.append((1.0 / (Zn + 1.0 / (1j * om * Cd))).imag / om)
        Cp_f.append(row)
    return dict(V=V, w=w, Cdep=Cdep, Cp=Cp_m, Gpw=Gpw_m, wtau=wtau,
                delta=delta, V_surf=V[::8], Cp_f=Cp_f, Fg=Fg,
                x=x, N=N, A=A, eps=eps)


#: Кэш модели по умолчанию (сетка считается один раз; GUI не «замерзает»).
_APD_MODEL_CACHE: Optional[Dict] = None


def get_apd_model() -> Dict:
    """Модель APD по умолчанию с кэшем (compute_apd_model(APD_CONFIG_DEFAULT))."""
    global _APD_MODEL_CACHE
    if _APD_MODEL_CACHE is None:
        _APD_MODEL_CACHE = compute_apd_model(APD_CONFIG_DEFAULT)
    return _APD_MODEL_CACHE


def apd_suitability_table(model: Optional[Dict] = None,
                          probe: Sequence[float] = (1, 2, 5, 10, 20, 40, 60, 80, 100, 120)
                          ) -> List[Tuple]:
    """Карта пригодности 1 МГц по смещению (как __main__ эталона).

    Строка на пробное напряжение: (V, w_мкм, C_dep_пФ, C_p_пФ, δ %, ωτ_eff,
    G_p/ω_пФ, вердикт). Вердикт: «ok» при δ < 1 %, «граница» при δ < 5 %,
    иначе «НЕ HF» — на 1 МГц C_p уже не квазистатическая C_dep (серия
    R_нейтр·C_обедн съедает часть ёмкости)."""
    model = model if model is not None else get_apd_model()
    V = model["V"]
    rows: List[Tuple] = []
    for v in probe:
        k = min(range(len(V)), key=lambda i: abs(V[i] - v))
        dv = model["delta"][k]
        verdict = "ok" if dv < 1 else ("граница" if dv < 5 else "НЕ HF")
        rows.append((V[k], model["w"][k] * 1e4, model["Cdep"][k] * 1e12,
                     model["Cp"][k] * 1e12, dv, model["wtau"][k],
                     model["Gpw"][k] * 1e12, verdict))
    return rows


def apd_model_self_check() -> List[str]:
    """Перенос послойной модели APD против эталонных чисел apd_layer_model.csv.

    Контрольные строки — CSV первоисточника (numpy): первая (V = 0.5 В) и
    последняя (V = 120 В; δ там ~5.7e-7 — проверка наименее благоприятного
    случая вычитания близких чисел). Допуск 1e-9 относительный: чистая
    стандартная библиотека против numpy-эталона."""
    findings: List[str] = []
    r = compute_apd_model(APD_CONFIG_DEFAULT)
    checks = (
        ("w, мкм", 0.5, r["w"][0] * 1e4, 0.6702568860747713),
        ("C_dep, Ф", 0.5, r["Cdep"][0], 1.5455864671033527e-12),
        ("C_p(1МГц), Ф", 0.5, r["Cp"][0], 1.3250407408383723e-12),
        ("G_p/ω, Ф", 0.5, r["Gpw"][0], 5.336559812512713e-13),
        ("δ, %", 0.5, r["delta"][0], 14.269387766982344),
        ("ωτ_eff", 0.5, r["wtau"][0], 0.40424890996458096),
        ("w, мкм", 120.0, r["w"][-1] * 1e4, 34.99756334367391),
        ("C_dep, Ф", 120.0, r["Cdep"][-1], 2.9600345670558076e-14),
        ("C_p(1МГц), Ф", 120.0, r["Cp"][-1], 2.9600345502587513e-14),
        ("δ, %", 120.0, r["delta"][-1], 5.674614889095153e-07),
    )
    for name, v, fact, expect in checks:
        if not (math.isfinite(fact) and math.isfinite(expect)):
            findings.append(f"послойная модель APD: V = {v:g} В, {name} — "
                            "не число (отказ, а не значение)")
        elif abs(fact - expect) > 1e-9 * abs(expect):
            findings.append(f"послойная модель APD: V = {v:g} В, {name} = "
                            f"{fact!r}, эталон apd_layer_model.csv = {expect!r} "
                            "(допуск 1e-9 отн.)")
    return findings


# ============================== Виджеты tkinter ==============================
# Собственные облегчённые компоненты: числовые поля с научной записью,
# график на Canvas (без внешних зависимостей), таблица, бейджи, диаграмма тайминга.
#
# Приглашены только стандартные библиотеки; tkinter импортируется в run_gui().

COLOR_OK = "#059669"      # изумрудный — pass
COLOR_WARN = "#D97706"    # янтарный — предупреждение
COLOR_FAIL = "#DC2626"    # красный — ошибка
COLOR_INFO = "#52525B"    # нейтральный
COLOR_REV = "#EA580C"     # оранжевый — обратный ход
COLOR_TRUE = "#71717A"    # серый — истинное значение модели (офлайн)
COLOR_HF = "#7C3AED"      # фиолетовый — ВЧ опция Е7-12 (панель прибора, v2.0.0)

FONT_MONO = ("Courier New", 9)
FONT_SMALL = ("TkDefaultFont", 9)


def wrap_label(parent, text: str = "", **kwargs):
    """Метка с переносом текста ПО СЛОВАМ по фактической ширине (v1.7.0).

    Фиксированный wraplength и обрезает текст: на полотне уже него
    последняя часть строки исчезает за краем. Здесь перенос следит за
    фактической шириной виджета (событие <Configure>): текст переносится
    по словам при любой ширине окна, ничего не обрезается, а высота
    метки растёт по заполнению — по числу строк, а не по константе.
    Аргумент wraplength не принимается — фиксированный перенос и есть
    причина обрезания. Укладывать метку fill="x" (pack) или
    sticky="ew" (grid): ширину задаёт контейнер, а не сам текст.
    """
    from tkinter import ttk
    kwargs.pop("wraplength", None)          # фиксированный перенос запрещён
    kwargs.setdefault("justify", "left")   # перенос по словам — влево
    lbl = ttk.Label(parent, text=text, wraplength=320, **kwargs)

    def _refit(event, _lbl=lbl) -> None:
        # фактическая ширина изменилась — перенос следует за ней
        if event.width > 32:
            _lbl.configure(wraplength=event.width)

    lbl.bind("<Configure>", _refit)
    return lbl


def _tk() -> "object":
    import tkinter as tk
    return tk


# ------------------------------ Числовое поле ------------------------------

class NumField:
    """Entry для числа в научной записи: «2e-11», «0.05», запятая → точка.
    Красный фон при недопустимом значении; get() → float | None."""

    def __init__(self, master, label: str, width: int = 12, unit: str = "",
                 on_change: Optional[Callable[[], None]] = None):
        import tkinter as tk
        from tkinter import ttk
        self.frame = ttk.Frame(master)
        self.label = label
        self.unit = unit
        self.on_change = on_change
        self.var = tk.StringVar()
        self.entry = ttk.Entry(self.frame, textvariable=self.var, width=width, font=FONT_MONO)
        self.entry.pack(side="left")
        if unit:
            ttk.Label(self.frame, text=unit, foreground=COLOR_INFO).pack(side="left", padx=(3, 0))
        self._valid_state = True
        self.var.trace_add("write", self._validate)
        self.frame.numfield = self

    def _validate(self, *_args) -> None:
        s = self.var.get().strip().replace(",", ".")
        ok = True
        if s not in ("", "-", "+", ".", "-.", "+."):
            try:
                float(s)
            except ValueError:
                ok = False
        self._valid_state = ok
        self.entry.configure(foreground=COLOR_FAIL if not ok else "black")
        if self.on_change and ok:
            self.on_change()

    def get(self) -> Optional[float]:
        if not self._valid_state:
            return None
        s = self.var.get().strip().replace(",", ".")
        if s in ("", "-", "+", ".", "-.", "+."):
            return None
        try:
            v = float(s)
            return v if math.isfinite(v) else None
        except ValueError:
            return None

    def set(self, value: float) -> None:
        self.var.set(repr(value) if isinstance(value, float) else str(value))
        self._validate()


class EngField(NumField):
    """NumField + Live-подпись значения в инженерной нотации."""

    def __init__(self, master, label: str, unit_si: str, width: int = 12,
                 on_change: Optional[Callable[[], None]] = None):
        super().__init__(master, label, width, on_change=on_change)
        import tkinter as tk
        from tkinter import ttk
        self.eng_var = tk.StringVar(value="")
        self.eng_label = ttk.Label(self.frame, textvariable=self.eng_var,
                                   foreground=COLOR_INFO, font=FONT_SMALL)
        self.eng_label.pack(side="left", padx=(6, 0))
        self._unit_si = unit_si
        self._refresh()

    def _validate(self, *args) -> None:
        super()._validate(*args)
        self._refresh()

    def _refresh(self) -> None:
        v = self.get()
        self.eng_var.set(f"= {format_eng(v, self._unit_si)}" if v is not None else "")

    def set(self, value: float) -> None:
        super().set(value)
        self._refresh()


class LabeledNumRow:
    """Строка «подпись : [EngField]» в сетке grid."""

    def __init__(self, master, row: int, label: str, unit_si: str = "",
                 on_change: Optional[Callable[[], None]] = None, width: int = 12):
        from tkinter import ttk
        ttk.Label(master, text=label).grid(row=row, column=0, sticky="w", pady=2)
        self.field = EngField(master, label, unit_si, width=width, on_change=on_change)
        self.field.frame.grid(row=row, column=1, sticky="w", pady=2)


# ------------------------------ Бейджи ------------------------------

def badge(parent, text: str, kind: str = "info", wrap: bool = False) -> "ttk.Label":
    """Цветной текстовый бейдж: ok | warn | fail | info | rev.

    wrap=True — перенос по словам по фактической ширине (длинные
    пояснения в вертикальной стопке; высота — по заполнению)."""
    from tkinter import ttk
    color = {"ok": COLOR_OK, "warn": COLOR_WARN, "fail": COLOR_FAIL,
             "info": COLOR_INFO, "rev": COLOR_REV, "true": COLOR_TRUE}.get(kind, COLOR_INFO)
    if wrap:
        return wrap_label(parent, text=text, foreground=color, font=("", 9, "bold"))
    lbl = ttk.Label(parent, text=text, foreground=color, font=("", 9, "bold"))
    return lbl


def flag_badges(parent, flags: List[str], wrap: bool = True) -> None:
    """Раскраска флагов шага: TAIL/GAPS/PRECONDITION — янтарным, остальное — красным."""
    from tkinter import ttk
    if not flags:
        badge(parent, "OK — проверенные допущения всё равно требуются (§9)", "ok",
              wrap=True).pack(fill="x")
        return
    frame = ttk.Frame(parent)
    frame.pack(anchor="w", fill="x")
    amber = {"TAIL_NOT_SETTLED", "GAPS_UNACCOUNTED", "GAPS_BOUNDED_NOT_CORRECTED",
             "MODEL_DEPENDENT_GAP_CORRECTION", "PRECONDITION_NOT_CONFIRMED",
             "INITIAL_GAP_PRESENT", "BLANK_UNAVAILABLE", "BACKGROUND_UNAVAILABLE",
             "FIRST_STEP_DIAGNOSTIC", "TAIL_FIT_SINGULAR", "MISSED_START"}
    for i, f in enumerate(flags):
        kind = "warn" if f in amber else "fail"
        badge(frame, f"• {f}" + (f" — {FLAG_DESCRIPTIONS[f]}" if f in FLAG_DESCRIPTIONS else ""),
              kind, wrap=True).pack(fill="x")


# ------------------------------ Таблица ------------------------------

class DataTable:
    """Treeview с прокруткой, фиксированной шапкой и раскраской строк."""

    def __init__(self, master, columns: List[Tuple[str, str, int, str]],
                 max_height: int = 16, on_select: Optional[Callable[[str], None]] = None):
        from tkinter import ttk
        self.frame = ttk.Frame(master)
        cols = [c[0] for c in columns]
        self.tree = ttk.Treeview(self.frame, columns=cols, show="headings",
                                 height=max_height, selectmode="browse")
        vsb = ttk.Scrollbar(self.frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        for key, title, width, anchor in columns:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor=anchor, stretch=False)
        self.tree.tag_configure("ok", foreground=COLOR_OK)
        self.tree.tag_configure("warn", foreground=COLOR_WARN)
        self.tree.tag_configure("fail", foreground=COLOR_FAIL)
        self.tree.tag_configure("dim", foreground=COLOR_TRUE)
        self.on_select = on_select
        if on_select:
            self.tree.bind("<<TreeviewSelect>>", self._selected)

    def _selected(self, _event) -> None:
        sel = self.tree.selection()
        if sel and self.on_select:
            self.on_select(sel[0])

    def set_rows(self, rows: List[Tuple], tags: Optional[List[str]] = None) -> None:
        self.tree.delete(*self.tree.get_children())
        for i, row in enumerate(rows):
            self.tree.insert("", "end", iid=str(i),
                             values=[str(v) for v in row],
                             tags=(tags[i],) if tags and tags[i] else ())

    def clear(self) -> None:
        self.tree.delete(*self.tree.get_children())


# ------------------------------ График на Canvas ------------------------------

class PlotCanvas:
    """Лёгкий график: линии, точки, столбцы, границы погрешности, легенда."""

    def __init__(self, master, x_label: str = "", y_label: str = "", title: str = "",
                 height: int = 260, min_width: int = 420):
        import tkinter as tk
        from tkinter import ttk
        self.frame = ttk.Frame(master)
        self.canvas = tk.Canvas(self.frame, height=height, bg="white",
                                highlightthickness=1, highlightbackground="#E4E4E7")
        self.canvas.pack(fill="both", expand=True)
        self.x_label = x_label
        self.y_label = y_label
        self.title = title
        self.series: List[Dict] = []
        self.min_width = min_width
        self.canvas.bind("<Configure>", lambda e: self.render())

    def clear(self) -> None:
        self.series = []
        self.render()

    def add_series(self, name: str, xs: Sequence[float], ys: Sequence[float],
                   color: str = COLOR_OK, style: str = "line", dash=None,
                   err: Optional[Sequence[float]] = None, legend: bool = True) -> None:
        if not xs:
            return
        self.series.append(dict(name=name, xs=list(xs), ys=list(ys), color=color,
                                style=style, dash=dash, err=list(err) if err else None,
                                legend=legend))

    def render(self) -> None:
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), self.min_width)
        h = max(c.winfo_height(), 120)
        left, right, top, bottom = 76, 18, 16, 42
        plot_w = w - left - right
        plot_h = h - top - bottom
        if plot_w < 40 or plot_h < 40 or not self.series:
            c.create_text(w // 2, h // 2, text="нет данных", fill=COLOR_TRUE)
            return

        xs_all: List[float] = []
        ys_all: List[float] = []
        for s in self.series:
            xs_all += [x for x in s["xs"] if math.isfinite(x)]
            ys_all += [y for y in s["ys"] if math.isfinite(y)]
        if not xs_all or not ys_all:
            c.create_text(w // 2, h // 2, text="нет данных", fill=COLOR_TRUE)
            return
        xmin, xmax = min(xs_all), max(xs_all)
        ymin, ymax = min(ys_all), max(ys_all)
        if xmin == xmax:
            xmin -= 1.0
            xmax += 1.0
        if ymin == ymax:
            pad = abs(ymin) * 0.1 + 1e-30
            ymin -= pad
            ymax += pad
        else:
            pad = (ymax - ymin) * 0.06
            ymin -= pad
            ymax += pad
        # Погрешности в масштаб оси Y.
        for s in self.series:
            if s["err"]:
                for y, e in zip(s["ys"], s["err"]):
                    if math.isfinite(y) and math.isfinite(e):
                        ymin = min(ymin, y - e)
                        ymax = max(ymax, y + e)

        def px(x: float) -> float:
            return left + (x - xmin) / (xmax - xmin) * plot_w

        def py(y: float) -> float:
            return top + (1 - (y - ymin) / (ymax - ymin)) * plot_h

        # Сетка и деления.
        for i in range(6):
            yy = top + plot_h * i / 5
            val = ymax - (ymax - ymin) * i / 5
            c.create_line(left, yy, left + plot_w, yy, fill="#F4F4F5")
            c.create_text(left - 6, yy, text=_tick_label(val), anchor="e",
                          fill=COLOR_INFO, font=FONT_SMALL)
        for i in range(6):
            xx = left + plot_w * i / 5
            val = xmin + (xmax - xmin) * i / 5
            c.create_line(xx, top, xx, top + plot_h, fill="#F4F4F5")
            c.create_text(xx, top + plot_h + 8, text=_tick_label(val),
                          fill=COLOR_INFO, font=FONT_SMALL)
        c.create_rectangle(left, top, left + plot_w, top + plot_h, outline="#D4D4D8")
        if ymin < 0 < ymax:
            c.create_line(left, py(0), left + plot_w, py(0), fill="#A1A1AA", dash=(2, 3))
        if self.title:
            c.create_text(left + plot_w / 2, 8, text=self.title, fill="#18181B")
        if self.x_label:
            c.create_text(left + plot_w / 2, top + plot_h + 28, text=self.x_label,
                          fill=COLOR_INFO)
        if self.y_label:
            c.create_text(12, top + plot_h / 2, text=self.y_label, fill=COLOR_INFO,
                          angle=90)

        # Ряды данных.
        for s in self.series:
            xs, ys = s["xs"], s["ys"]
            color, style = s["color"], s["style"]
            if style == "bar":
                n = len(xs)
                bar_w = max(2.0, min(0.8 * plot_w / max(n - 1, 1), 26.0))
                x0_base = px(xs[0])
                for x, y in zip(xs, ys):
                    if not (math.isfinite(x) and math.isfinite(y)):
                        continue
                    xpix = px(x)
                    ypix = py(y)
                    y0 = py(0)
                    c.create_rectangle(xpix - bar_w / 2, min(ypix, y0),
                                       xpix + bar_w / 2, max(ypix, y0),
                                       fill=color, outline=color)
                _ = x0_base
            elif style == "scatter":
                r = 3
                for x, y in zip(xs, ys):
                    if not (math.isfinite(x) and math.isfinite(y)):
                        continue
                    c.create_oval(px(x) - r, py(y) - r, px(x) + r, py(y) + r,
                                  fill=color, outline=color)
            else:
                pts = []
                for x, y in zip(xs, ys):
                    if not (math.isfinite(x) and math.isfinite(y)):
                        continue
                    pts += [px(x), py(y)]
                if len(pts) >= 4:
                    c.create_line(*pts, fill=color, dash=s["dash"] or "", width=2)
            if s["err"]:
                for x, y, e in zip(xs, ys, s["err"]):
                    if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(e) and e > 0):
                        continue
                    xpix = px(x)
                    c.create_line(xpix, py(y - e), xpix, py(y + e), fill=color)
                    c.create_line(xpix - 2, py(y - e), xpix + 2, py(y - e), fill=color)
                    c.create_line(xpix - 2, py(y + e), xpix + 2, py(y + e), fill=color)

        # Легенда.
        legends = [s for s in self.series if s["legend"]]
        if legends:
            lx = left + plot_w - 8
            ly = top + 8
            cwid = 30 + max(len(s["name"]) for s in legends) * 7
            c.create_rectangle(lx - cwid, ly, lx, ly + 16 * len(legends) + 6,
                               fill="#FFFFFF", outline="#D4D4D8")
            for i, s in enumerate(legends):
                yy = ly + 12 + 16 * i
                c.create_line(lx - cwid + 8, yy, lx - cwid + 26, yy,
                              fill=s["color"], width=2,
                              dash=s["dash"] or "" if s["style"] == "line" else "")
                c.create_text(lx - cwid + 30, yy, text=s["name"], anchor="w",
                              fill="#18181B", font=FONT_SMALL)


# ---------- Интерактивный график (порт InteractiveChart.tsx, v1.4.0) ----------

ZOOM_IN = 0.8     # сжатие области при прокрутке вверх
ZOOM_OUT = 1.25
ZOOM_MIN_SPAN = 1e-12


class InteractivePlotCanvas(PlotCanvas):
    """Интерактивный график: перекрестие-отсчёт, зум колесом с привязкой к
    точке у курсора, панорама перетаскиванием, сброс двойным щелчком,
    переключение осей лин/лог (порт InteractiveChart.tsx).

    Дополнительно к PlotCanvas: вертикальные линии-метки (add_vline) —
    например, точка разворота защиты.
    """

    def __init__(self, master, x_label: str = "", y_label: str = "", title: str = "",
                 height: int = 260, min_width: int = 420,
                 allow_x_log: bool = False, allow_y_log: bool = False,
                 zoom_hint: str = ""):
        from tkinter import ttk
        self.wrap = ttk.Frame(master)
        # Панель инструментов: подсказка + переключатели шкал + сброс
        bar = ttk.Frame(self.wrap)
        bar.pack(fill="x")
        self.hint_label = ttk.Label(
            bar, text="колесо — зум · перетаскивание — панорама · двойной щелчок — сброс"
                      + (f" · {zoom_hint}" if zoom_hint else ""),
            foreground=COLOR_INFO, font=FONT_SMALL)
        self.hint_label.pack(side="left")
        btns = ttk.Frame(bar)
        btns.pack(side="right")
        self._allow_x_log = allow_x_log
        self._allow_y_log = allow_y_log
        if allow_x_log:
            self._xscale_btn = ttk.Button(btns, text="X: лин", width=7,
                                         command=self._toggle_x_log)
            self._xscale_btn.pack(side="left", padx=2)
        if allow_y_log:
            self._yscale_btn = ttk.Button(btns, text="Y: лин", width=7,
                                         command=self._toggle_y_log)
            self._yscale_btn.pack(side="left", padx=2)
        ttk.Button(btns, text="⤢ Сброс", width=8,
                   command=self._reset_view).pack(side="left", padx=2)
        super().__init__(self.wrap, x_label=x_label, y_label=y_label, title=title,
                         height=height, min_width=min_width)
        # Полотно графика — ВНУТРИ wrap (панель инструментов сверху): без
        # этой упаковки callers пакуют только .wrap и полотно остаётся 1×1
        # (латентный дефект v1.8.0 — интерактивные графики секций «Результаты»
        # и ВЧ-опции показывали только панель инструментов). v2.0.0: рама
        # пакуется здесь, сам график виден у всех callers.
        self.frame.pack(fill="both", expand=True)
        self.canvas.pack(fill="both", expand=True)
        # Состояние вида: домен по X, шкалы, линии-метки, перекрестие.
        self._xdom: Optional[Tuple[float, float]] = None   # текущий домен (None = данные)
        self._xlog = False
        self._ylog = False
        self.vlines: List[Dict] = []
        self._pan_ref = None
        self._cross_items: List = []
        self.canvas.bind("<Button-4>", lambda e: self._wheel(e, -1))
        self.canvas.bind("<Button-5>", lambda e: self._wheel(e, +1))
        # Win/mac: MouseWheel (delta); Linux — Button-4/5. "break" — документ
        # не прокручивается при зуме графика.
        self.canvas.bind("<MouseWheel>", lambda e: self._wheel(e, -1 if e.delta > 0 else +1))
        self.canvas.bind("<Button-1>", self._pan_start)
        self.canvas.bind("<B1-Motion>", self._pan_move)
        self.canvas.bind("<ButtonRelease-1>", self._pan_end)
        self.canvas.bind("<Double-Button-1>", lambda e: self._reset_view())
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", lambda e: self._clear_cross())

    # ------------------------------ API ------------------------------

    def add_vline(self, x: float, color: str = COLOR_WARN, label: str = "") -> None:
        """Вертикальная линия-метка (например, точка разворота защиты)."""
        self.vlines.append(dict(x=x, color=color, label=label))

    def clear(self) -> None:
        self.series = []
        self.vlines = []
        self._xdom = None
        self.render()

    # ------------------------------ вид ------------------------------

    def _data_bounds(self) -> Optional[Tuple[float, float]]:
        xs = [x for s in self.series for x in s["xs"] if math.isfinite(x)]
        if not xs:
            return None
        return min(xs), max(xs)

    def _clamp_domain(self, dom: Tuple[float, float]) -> Tuple[float, float]:
        b = self._data_bounds()
        if b is None or not (b[1] - b[0] > 0):
            return dom
        b0, b1 = b
        full = b1 - b0
        lo, hi = dom
        if hi - lo < ZOOM_MIN_SPAN * max(1.0, abs(full)):
            mid = (lo + hi) / 2
            lo, hi = mid - ZOOM_MIN_SPAN, mid + ZOOM_MIN_SPAN
        if hi - lo > full:
            return b0, b1
        if lo < b0 - full:
            lo = b0 - full
        if hi > b1 + full:
            hi = b1 + full
        return lo, hi

    def _wheel(self, event, sign: int) -> None:
        """Зум колесом с привязкой к позиции курсора (порт InteractiveChart)."""
        b = self._data_bounds()
        if b is None:
            return
        dom = self._xdom if self._xdom is not None else b
        lo, hi = dom
        if hi <= lo:
            return
        w = max(1, self.canvas.winfo_width() - 76 - 18)  # без левой оси и правого поля
        fx = min(1.0, max(0.0, (event.x - 76) / w))
        span = hi - lo
        anchor = lo + fx * span
        factor = ZOOM_IN if sign < 0 else ZOOM_OUT
        new_span = min(max(span * factor, ZOOM_MIN_SPAN), b[1] - b[0])
        self._xdom = self._clamp_domain((anchor - fx * new_span, anchor + (1 - fx) * new_span))
        self.render()
        return "break"

    def _pan_start(self, event) -> None:
        self._pan_ref = (event.x, self._xdom or self._data_bounds())
        self.canvas.configure(cursor="fleur")

    def _pan_move(self, event) -> None:
        if not self._pan_ref:
            return
        x0, dom = self._pan_ref
        b = self._data_bounds()
        if b is None or dom is None:
            return
        lo, hi = dom
        if hi <= lo:
            return
        w = max(1, self.canvas.winfo_width() - 76 - 18)
        shift = -(event.x - x0) / w * (hi - lo)
        self._xdom = self._clamp_domain((lo + shift, hi + shift))
        self.render()

    def _pan_end(self, _event) -> None:
        self._pan_ref = None
        self.canvas.configure(cursor="")

    def _reset_view(self) -> None:
        self._xdom = None
        self._xlog = False
        self._ylog = False
        self._update_scale_buttons()
        self.render()

    def _toggle_x_log(self) -> None:
        self._xlog = not self._xlog
        if self._xlog and self._xdom is not None and self._xdom[0] <= 0:
            b = self._data_bounds()
            lo = max(self._xdom[0], ZOOM_MIN_SPAN)
            hi = self._xdom[1]
            if b is not None and b[1] > 0:
                hi = max(hi, b[1] * 1e-12 if b[1] > 0 else hi)
            self._xdom = (lo, hi)
        self._update_scale_buttons()
        self.render()

    def _toggle_y_log(self) -> None:
        self._ylog = not self._ylog
        self._update_scale_buttons()
        self.render()

    def _update_scale_buttons(self) -> None:
        if self._allow_x_log:
            self._xscale_btn.configure(text="X: лог" if self._xlog else "X: лин")
        if self._allow_y_log:
            self._yscale_btn.configure(text="Y: лог" if self._ylog else "Y: лин")

    # ------------------------------ перекрестие ------------------------------

    def _clear_cross(self) -> None:
        for it in self._cross_items:
            self.canvas.delete(it)
        self._cross_items = []

    def _on_motion(self, event) -> None:
        if self._pan_ref:
            return
        if event.x < 76 or event.x > self.canvas.winfo_width() - 18:
            self._clear_cross()
            return
        best = None  # (пикс. расстояние, x, y, серия)
        for s in self.series:
            for x, y in zip(s["xs"], s["ys"]):
                if not (math.isfinite(x) and math.isfinite(y)):
                    continue
                px = self._px_x(x)
                py = self._px_y(y)
                if px is None or py is None:
                    continue
                d = abs(px - event.x) + abs(py - event.y)
                if best is None or d < best[0]:
                    best = (d, x, y, s)
        self._clear_cross()
        if best is None or best[0] > 60:
            return
        _, x, y, s = best
        c = self.canvas
        py = self._px_y(y)
        vline = c.create_line(event.x, 12, event.x, max(60, c.winfo_height() - 40),
                              fill="#A1A1AA", dash=(3, 3))
        label = (f"x = {format_eng(x, '')}  y = {format_eng(y, '')}"
                 if not s.get("unit_y") else
                 f"x = {format_eng(x, '')}  y = {format_eng(y, s['unit_y'])}")
        txt = c.create_text(event.x + 6, 18, text=label, anchor="nw",
                            fill="#18181B", font=FONT_MONO)
        self._cross_items = [vline, txt]

    # Кэш масштабных функций рендера (для перекрестия).
    def _px_x(self, x: float):
        sc = getattr(self, "_last_x_scale", None)
        return sc(x) if sc else None

    def _px_y(self, y: float):
        sc = getattr(self, "_last_y_scale", None)
        return sc(y) if sc else None

    # ------------------------------ рендер ------------------------------

    def render(self) -> None:
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), self.min_width)
        h = max(c.winfo_height(), 120)
        left, right, top, bottom = 76, 18, 16, 42
        plot_w = w - left - right
        plot_h = h - top - bottom
        self._cross_items = []
        if plot_w < 40 or plot_h < 40 or not self.series:
            c.create_text(w // 2, h // 2, text="нет данных", fill=COLOR_TRUE)
            return

        # Домен по X: текущий вид или полные данные; сброс при смене данных.
        bounds = self._data_bounds()
        if bounds is None:
            c.create_text(w // 2, h // 2, text="нет данных", fill=COLOR_TRUE)
            return
        if self._xdom is None:
            xmin, xmax = bounds
        else:
            xmin, xmax = self._xdom
            if xmax - xmin <= 0:
                xmin, xmax = bounds
                self._xdom = None
        # Лог-оси требуют положительных значений — неположительные отфильтрованы.
        def x_ok(x: float) -> bool:
            return math.isfinite(x) and (x > 0 if self._xlog else True)

        def y_ok(y: float) -> bool:
            return math.isfinite(y) and (y > 0 if self._ylog else True)

        ys_all = [y for s in self.series for y in s["ys"] if y_ok(y)]
        if not ys_all:
            c.create_text(w // 2, h // 2,
                          text="нет данных (лог-ось требует положительных значений)",
                          fill=COLOR_TRUE)
            return
        if self._xlog:
            xmin = max(xmin, ZOOM_MIN_SPAN)
        ymin, ymax = min(ys_all), max(ys_all)
        if xmin == xmax:
            xmin -= 1.0
            xmax += 1.0
        if ymin == ymax:
            pad = abs(ymin) * 0.1 + 1e-30
            ymin -= pad
            ymax += pad
        else:
            pad = (ymax - ymin) * 0.06
            ymin -= pad
            ymax += pad
        for s in self.series:
            if s["err"]:
                for y, e in zip(s["ys"], s["err"]):
                    if y_ok(y) and math.isfinite(e) and e > 0:
                        ymin = min(ymin, y - e)
                        ymax = max(ymax, y + e)
        if self._ylog:
            ymin = max(ymin, ZOOM_MIN_SPAN)

        def px(x: float) -> float:
            if self._xlog:
                lx0, lx1 = math.log10(xmin), math.log10(xmax)
                lx = math.log10(x) if x > 0 else lx0
                return left + (lx - lx0) / (lx1 - lx0) * plot_w
            return left + (x - xmin) / (xmax - xmin) * plot_w

        def py(y: float) -> float:
            if self._ylog:
                ly0, ly1 = math.log10(ymin), math.log10(ymax)
                ly = math.log10(y) if y > 0 else ly0
                return top + (1 - (ly - ly0) / (ly1 - ly0)) * plot_h
            return top + (1 - (y - ymin) / (ymax - ymin)) * plot_h

        self._last_x_scale = px
        self._last_y_scale = py

        # Сетка и деления.
        for i in range(6):
            yy = top + plot_h * i / 5
            if self._ylog:
                val = 10 ** (math.log10(ymax) + (math.log10(ymin) - math.log10(ymax)) * i / 5)
            else:
                val = ymax - (ymax - ymin) * i / 5
            c.create_line(left, yy, left + plot_w, yy, fill="#F4F4F5")
            c.create_text(left - 6, yy, text=_tick_label(val), anchor="e",
                          fill=COLOR_INFO, font=FONT_SMALL)
        for i in range(6):
            xx = left + plot_w * i / 5
            if self._xlog:
                val = 10 ** (math.log10(xmin) + (math.log10(xmax) - math.log10(xmin)) * i / 5)
            else:
                val = xmin + (xmax - xmin) * i / 5
            c.create_line(xx, top, xx, top + plot_h, fill="#F4F4F5")
            c.create_text(xx, top + plot_h + 8, text=_tick_label(val),
                          fill=COLOR_INFO, font=FONT_SMALL)
        c.create_rectangle(left, top, left + plot_w, top + plot_h, outline="#D4D4D8")
        if not self._ylog and ymin < 0 < ymax:
            c.create_line(left, py(0), left + plot_w, py(0), fill="#A1A1AA", dash=(2, 3))
        if not self._xlog and xmin < 0 < xmax:
            c.create_line(px(0), top, px(0), top + plot_h, fill="#A1A1AA", dash=(2, 3))
        if self.title:
            c.create_text(left + plot_w / 2, 8, text=self.title, fill="#18181B")
        if self.x_label:
            c.create_text(left + plot_w / 2, top + plot_h + 28, text=self.x_label,
                          fill=COLOR_INFO)
        if self.y_label:
            c.create_text(12, top + plot_h / 2, text=self.y_label, fill=COLOR_INFO,
                          angle=90)

        # Линии-метки (разворот защиты и др.).
        for vl in self.vlines:
            if not (xmin <= vl["x"] <= xmax) and not (self._xdom is None):
                continue
            xpix = px(vl["x"])
            c.create_line(xpix, top, xpix, top + plot_h, fill=vl["color"],
                          dash=(5, 4), width=2)
            if vl["label"]:
                c.create_text(xpix - 6, top + 8, text=vl["label"], anchor="ne",
                              fill=vl["color"], font=FONT_SMALL)

        # Ряды данных.
        for s in self.series:
            xs, ys = s["xs"], s["ys"]
            color, style = s["color"], s["style"]
            pts = [(px(x), py(y)) for x, y in zip(xs, ys) if x_ok(x) and y_ok(y)]
            if style == "bar":
                n = len(pts)
                bar_w = max(2.0, min(0.8 * plot_w / max(n - 1, 1), 26.0))
                y0 = py(max(ymin, min(ymax, 0.0)))
                for xpix, ypix in pts:
                    c.create_rectangle(xpix - bar_w / 2, min(ypix, y0),
                                       xpix + bar_w / 2, max(ypix, y0),
                                       fill=color, outline=color)
            elif style == "scatter":
                r = 3
                for xpix, ypix in pts:
                    c.create_oval(xpix - r, ypix - r, xpix + r, ypix + r,
                                  fill=color, outline=color)
            else:
                flat = [c_ for p in pts for c_ in p]
                if len(flat) >= 4:
                    c.create_line(*flat, fill=color, dash=s["dash"] or "", width=2)
            if s["err"]:
                for x, y, e in zip(xs, ys, s["err"]):
                    if not (x_ok(x) and y_ok(y) and math.isfinite(e) and e > 0):
                        continue
                    xpix = px(x)
                    c.create_line(xpix, py(y - e), xpix, py(y + e), fill=color)
                    c.create_line(xpix - 2, py(y - e), xpix + 2, py(y - e), fill=color)
                    c.create_line(xpix - 2, py(y + e), xpix + 2, py(y + e), fill=color)

        # Легенда.
        legends = [s for s in self.series if s["legend"]]
        if legends:
            lx = left + plot_w - 8
            ly = top + 8
            cwid = 30 + max(len(s["name"]) for s in legends) * 7
            c.create_rectangle(lx - cwid, ly, lx, ly + 16 * len(legends) + 6,
                               fill="#FFFFFF", outline="#D4D4D8")
            for i, s in enumerate(legends):
                yy = ly + 12 + 16 * i
                c.create_line(lx - cwid + 8, yy, lx - cwid + 26, yy,
                              fill=s["color"], width=2,
                              dash=s["dash"] or "" if s["style"] == "line" else "")
                c.create_text(lx - cwid + 30, yy, text=s["name"], anchor="w",
                              fill="#18181B", font=FONT_SMALL)


def _tick_label(v: float) -> str:
    if v == 0:
        return "0"
    a = abs(v)
    if 0.01 <= a < 10000:
        return f"{v:.3g}"
    return format_eng(v, "", 3).strip()


# ------------------------------ 3D-поверхность (v2.0.0) ------------------------------

#: viridis — 5 якорных цветов палитры (matplotlib), линейная интерполяция между ними.
VIRIDIS_ANCHORS = ((0.251, 0.000, 0.647), (0.231, 0.318, 0.545),
                   (0.130, 0.570, 0.549), (0.369, 0.788, 0.384),
                   (0.992, 0.906, 0.145))

#: Затенение Ламберта: доля фоновой освещённости и доля направленного света
#: (источник — азимут −45°, высота 45°; нормали, отвёрнутые от света, не чернеют).
SURFACE3D_AMBIENT = 0.42
SURFACE3D_DIFFUSE = 0.58


def viridis_rgb(t: float) -> Tuple[int, int, int]:
    """Цель viridis по нормированной высоте t ∈ [0, 1]: якоря + линейная
    интерполяция; t вне [0,1] ограничивается (выше/ниже диапазона данных нет)."""
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    pos = t * (len(VIRIDIS_ANCHORS) - 1)
    i = min(int(pos), len(VIRIDIS_ANCHORS) - 2)
    frac = pos - i
    c0, c1 = VIRIDIS_ANCHORS[i], VIRIDIS_ANCHORS[i + 1]
    return tuple(int(255 * (c0[k] + (c1[k] - c0[k]) * frac) + 0.5) for k in range(3))


def rgb_hex(rgb: Tuple[int, int, int]) -> str:
    """(#rrggbb) для fill/outline tk.Canvas."""
    return "#{:02x}{:02x}{:02x}".format(*rgb)


class Surface3DCanvas:
    """3D-поверхность на чистом tk.Canvas (v2.0.0): C_p(V, f) — ортогональная
    проекция с камерой «азимут −60°, высота 22.5°» (как в matplotlib),
    палитра viridis, затенение Ламберта по нормалям граней, красная линия —
    срез заданной частоты, стенки-подложки с сеткой делений.

    Данные задаются set_surface(xs, ys, z, slice_j, slice_label): xs/ys —
    значения осей, z[i][j] — высота (обычно логарифм, например lg C_p в пФ),
    slice_j — индекс ys, по которому идёт красный срез. Отрисовка — алгоритм
    художника: дальние от камеры грани рисуются раньше, ближние позже
    (глубина = проекция точки на направление НА камеру).

    Взаимодействие: перетаскивание — вращение камеры (азимут/высота),
    колесо — зум (0.45…3, событие "break" — документ не прокручивается,
    как у InteractivePlotCanvas), двойной щелчок — сброс вида."""

    def __init__(self, master, x_label: str = "V, В", y_label: str = "lg f, Гц",
                 z_label: str = "lg C_p, пФ", height: int = 380, min_width: int = 520,
                 tick_x: float = 20.0, tick_y: float = 1.0, tick_z: float = 0.2):
        import tkinter as tk
        from tkinter import ttk
        self.frame = ttk.Frame(master)
        self.canvas = tk.Canvas(self.frame, height=height, bg="white",
                                highlightthickness=1, highlightbackground="#E4E4E7")
        self.canvas.pack(fill="both", expand=True)
        self.x_label = x_label
        self.y_label = y_label
        self.z_label = z_label
        self.min_width = min_width
        self.tick_x = tick_x
        self.tick_y = tick_y
        self.tick_z = tick_z
        # Данные поверхности: xs/ys — оси, z[i][j] — высота, slice_j — срез.
        self.xs: List[float] = []
        self.ys: List[float] = []
        self.z: List[List[float]] = []
        self.slice_j = 0
        self.slice_label = ""
        # Вид: камера (азимут/высота, градусы) и зум.
        self.azim = -60.0
        self.elev = 22.5
        self.zoom = 1.0
        self._drag = None
        self.canvas.bind("<Configure>", lambda _e: self.render())
        # Вращение перетаскиванием; двойной щелчок — сброс вида.
        self.canvas.bind("<Button-1>", self._drag_start)
        self.canvas.bind("<B1-Motion>", self._drag_move)
        self.canvas.bind("<Double-Button-1>", lambda _e: self._reset_view())
        # Зум колесом: Linux — Button-4/5, Win/mac — MouseWheel; "break" —
        # документ не прокручивается при зуме поверхности (как у графиков).
        self.canvas.bind("<Button-4>", lambda e: self._zoom(e, +1))
        self.canvas.bind("<Button-5>", lambda e: self._zoom(e, -1))
        self.canvas.bind("<MouseWheel>",
                         lambda e: self._zoom(e, -1 if e.delta > 0 else +1))

    # ------------------------------ API ------------------------------

    def set_surface(self, xs: Sequence[float], ys: Sequence[float],
                    z: Sequence[Sequence[float]], slice_j: int = 0,
                    slice_label: str = "") -> None:
        """Задать поверхность: xs × ys + матрица высот z[i][j] (i — по xs),
        slice_j — индекс ys для красной линии-среза."""
        self.xs = list(xs)
        self.ys = list(ys)
        self.z = [list(row) for row in z]
        self.slice_j = slice_j if 0 <= slice_j < len(self.ys) else 0
        self.slice_label = slice_label
        self.render()

    def _reset_view(self) -> None:
        self.azim = -60.0
        self.elev = 22.5
        self.zoom = 1.0
        self.render()

    def _zoom(self, event, sign: int):
        self.zoom = min(3.0, max(0.45, self.zoom * (1.1 if sign > 0 else 0.9)))
        self.render()
        return "break"

    def _drag_start(self, event) -> None:
        self._drag = (event.x, event.y, self.azim, self.elev)

    def _drag_move(self, event) -> None:
        if not self._drag:
            return
        x0, y0, az0, el0 = self._drag
        self.azim = az0 + (event.x - x0) * 0.45
        self.elev = min(85.0, max(-85.0, el0 + (event.y - y0) * 0.45))
        self.render()

    # ------------------------------ проекция ------------------------------

    def _camera(self) -> Tuple[Tuple[float, float, float], ...]:
        """Базис камеры: d (НА камеру), right, up (ортогональная проекция).
        Направление на камеру — из азимута/высоты, как в matplotlib."""
        az, el = math.radians(self.azim), math.radians(self.elev)
        d = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
        rx, ry = -d[1], d[0]
        rn = math.hypot(rx, ry) or 1.0
        right = (rx / rn, ry / rn, 0.0)
        # up = d × right (z-компонента > 0 при elev > 0 — «верх кверху»).
        up = (d[1] * right[2] - d[2] * right[1],
              d[2] * right[0] - d[0] * right[2],
              d[0] * right[1] - d[1] * right[0])
        return d, right, up

    @staticmethod
    def _ticks(lo: float, hi: float, step: float) -> List[float]:
        """Деления оси: значения lo..hi с шагом step (первое — кратно шагу)."""
        if not (step > 0) or not (hi > lo):
            return []
        out: List[float] = []
        k = math.ceil(lo / step - 1e-9)
        top = hi + 1e-9 * step
        while k * step <= top:
            out.append(k * step)
            k += 1
        return out

    # ------------------------------ рендер ------------------------------

    def render(self) -> None:
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), self.min_width)
        h = max(c.winfo_height(), 200)
        if not self.xs or not self.ys or not self.z:
            c.create_text(w // 2, h // 2, text="нет данных", fill=COLOR_TRUE)
            return
        xs, ys, z = self.xs, self.ys, self.z
        zflat = [v for row in z for v in row if v is not None and math.isfinite(v)]
        if not zflat:
            c.create_text(w // 2, h // 2, text="нет данных", fill=COLOR_TRUE)
            return
        xmin, xmax = min(xs), max(xs)
        ymin, ymax = min(ys), max(ys)
        zmin, zmax = min(zflat), max(zflat)
        span_x = (xmax - xmin) or 1.0
        span_y = (ymax - ymin) or 1.0
        span_z = (zmax - zmin) or 1.0
        # Нормировка в КУБ [−0.5, 0.5]³: каждая ось — своему размаху (как
        # бокс matplotlib 3D), поэтому все три оси занимают весь бокс —
        # «равные масштабы осей» на экране (по построению).
        cxm, cym, czm = (xmin + xmax) / 2, (ymin + ymax) / 2, (zmin + zmax) / 2
        sx, sy, sz = 1.0 / span_x, 1.0 / span_y, 1.0 / span_z
        ex = ey = ez = 0.5

        def norm(x: float, y: float, zv: float) -> Tuple[float, float, float]:
            return ((x - cxm) * sx, (y - cym) * sy, (zv - czm) * sz)

        d, right, up = self._camera()
        scale = 0.45 * min(w, h) * self.zoom

        def screen(p: Tuple[float, float, float]) -> Tuple[float, float]:
            sx = w / 2 + scale * (p[0] * right[0] + p[1] * right[1] + p[2] * right[2])
            sy = h / 2 - scale * (p[0] * up[0] + p[1] * up[1] + p[2] * up[2])
            return sx, sy

        def depth(p: Tuple[float, float, float]) -> float:
            """Глубина = проекция на направление НА камеру: больше — ближе."""
            return p[0] * d[0] + p[1] * d[1] + p[2] * d[2]

        # --- Дальние грани бокса (пол + две задние стенки при elev > 0):
        #     грань «дальняя», если её внешняя нормаль отвёрнута от камеры.
        half = {"x": ex, "y": ey, "z": ez}
        dmap = {"x": d[0], "y": d[1], "z": d[2]}
        ticks = {"x": self._ticks(xmin, xmax, self.tick_x),
                 "y": self._ticks(ymin, ymax, self.tick_y),
                 "z": self._ticks(zmin, zmax, self.tick_z)}
        for axis in ("x", "y", "z"):
            if dmap[axis] == 0.0:
                continue  # грань ребром — не видна и не нужна
            others = [a for a in ("x", "y", "z") if a != axis]

            def face_pt(fu: float, fv: float, _axis=axis, _others=others) -> Tuple[float, float, float]:
                p = {"x": 0.0, "y": 0.0, "z": 0.0}
                p[_axis] = -half[_axis] if dmap[_axis] > 0 else half[_axis]
                p[_others[0]] = fu
                p[_others[1]] = fv
                return (p["x"], p["y"], p["z"])

            corners = [face_pt(-half[others[0]], -half[others[1]]),
                       face_pt(half[others[0]], -half[others[1]]),
                       face_pt(half[others[0]], half[others[1]]),
                       face_pt(-half[others[0]], half[others[1]])]
            flat = [c_ for p in corners for c_ in screen(p)]
            c.create_polygon(*flat, fill="#FAFAFA", outline="#D4D4D8")
            # Сетка делений на панели.
            for u_axis, v_axis in ((others[0], others[1]), (others[1], others[0])):
                for t in ticks[u_axis]:
                    p1 = face_pt(t, -half[v_axis])
                    p2 = face_pt(t, half[v_axis])
                    c.create_line(*screen(p1), *screen(p2), fill="#E4E4E7")

        # --- Поверхность: сетка квдов, прореженная до ~50×25 (i — по xs, j — по ys).
        nx, ny = len(xs), len(ys)
        step_i = max(1, math.ceil((nx - 1) / 50))
        step_j = max(1, math.ceil((ny - 1) / 25))
        zrange = (zmax - zmin) or 1.0
        # Источник света — азимут −45°, высота 45° (лёгкое верхнее освещение).
        el_l = math.radians(45.0)
        az_l = math.radians(-45.0)
        light = (math.cos(el_l) * math.cos(az_l), math.cos(el_l) * math.sin(az_l),
                 math.sin(el_l))

        def quad_item(i0: int, i1: int, j0: int, j1: int):
            """Квад поверхности или None: (глубина, порядок, плоские координаты,
            цвет). Глубина — средняя по вершинам, цвет — viridis средней
            высоты, затемнение — по нормали грани (Ламберт)."""
            zc = (z[i0][j0], z[i0][j1], z[i1][j0], z[i1][j1])
            if any(v is None or not math.isfinite(v) for v in zc):
                return None
            p00, p10 = norm(xs[i0], ys[j0], zc[0]), norm(xs[i1], ys[j0], zc[2])
            p01, p11 = norm(xs[i0], ys[j1], zc[1]), norm(xs[i1], ys[j1], zc[3])
            # Нормаль грани: (p1−p0) × (p3−p0).
            ax_, ay_, az_ = p10[0] - p00[0], p10[1] - p00[1], p10[2] - p00[2]
            bx_, by_, bz_ = p01[0] - p00[0], p01[1] - p00[1], p01[2] - p00[2]
            nx_ = ay_ * bz_ - az_ * by_
            ny_ = az_ * bx_ - ax_ * bz_
            nz_ = ax_ * by_ - ay_ * bx_
            nn = math.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_) or 1.0
            lam = max(0.0, (nx_ * light[0] + ny_ * light[1] + nz_ * light[2]) / nn)
            shade = SURFACE3D_AMBIENT + SURFACE3D_DIFFUSE * lam
            zm = sum(zc) / 4.0
            rgb = viridis_rgb((zm - zmin) / zrange)
            color = rgb_hex((min(255, int(rgb[0] * shade + 0.5)),
                             min(255, int(rgb[1] * shade + 0.5)),
                             min(255, int(rgb[2] * shade + 0.5))))
            mdepth = (depth(p00) + depth(p10) + depth(p01) + depth(p11)) / 4.0
            coords = [c_ for p in (p00, p10, p11, p01) for c_ in screen(p)]
            return (mdepth, i0 * 61 + j0, coords, color)

        items: List[Tuple] = []
        i = 0
        while i < nx - 1:
            j = 0
            while j < ny - 1:
                q = quad_item(i, min(i + step_i, nx - 1), j, min(j + step_j, ny - 1))
                if q is not None:
                    items.append(q)
                j += step_j
            i += step_i

        # --- Красный срез (по всем xs при ys[slice_j]): приподнят к камере,
        #     сортируется вместе с квадами по средней глубине сегмента.
        lift = 0.012
        if 0 <= self.slice_j < ny:
            js = self.slice_j
            for i in range(nx - 1):
                z_a, z_b = z[i][js], z[i + 1][js]
                if z_a is None or z_b is None or not (math.isfinite(z_a) and math.isfinite(z_b)):
                    continue
                pa = norm(xs[i], ys[js], z_a)
                pb = norm(xs[i + 1], ys[js], z_b)
                pa = (pa[0] + lift * d[0], pa[1] + lift * d[1], pa[2] + lift * d[2])
                pb = (pb[0] + lift * d[0], pb[1] + lift * d[1], pb[2] + lift * d[2])
                md = (depth(pa) + depth(pb)) / 2.0
                # Срез рисуется поверх квада той же глубины: смещение порядка.
                items.append((md, 1e7 + i,
                              [c_ for p in (pa, pb) for c_ in screen(p)], "#DC2626"))

        # Алгоритм художника: дальние (меньшая проекция НА камеру) — раньше.
        items.sort(key=lambda it: (it[0], it[1]))
        for _md, _key, coords, color in items:
            if color == "#DC2626":
                c.create_line(*coords, fill=color, width=2)
            else:
                c.create_polygon(*coords, fill=color, outline="")

        # --- Оси: деления вдоль дальних рёбер (X — по дальнему-y ребру пола,
        #     Y — по дальнему-x ребру пола, Z — вертикаль в дальнем углу).
        far = {a: (-half[a] if dmap[a] > 0 else half[a]) for a in ("x", "y", "z")}

        def outward(sx: float, sy: float, dist: float) -> Tuple[float, float]:
            """Смещение подписи от центра бокса — наружу (подписи не налезают)."""
            vx, vy = sx - w / 2, sy - h / 2
            n = math.hypot(vx, vy) or 1.0
            return sx + vx / n * dist, sy + vy / n * dist

        for t in ticks["x"]:
            px, py = screen((norm(t, 0.0, zmin)[0], far["y"], norm(0, 0, zmin)[2]))
            lx, ly = outward(px, py, 16)
            c.create_text(lx, ly, text=_tick_label(t), fill=COLOR_INFO, font=FONT_SMALL)
        for t in ticks["y"]:
            px, py = screen((far["x"], norm(0.0, t, zmin)[1], norm(0, 0, zmin)[2]))
            lx, ly = outward(px, py, 16)
            c.create_text(lx, ly, text=_tick_label(t), fill=COLOR_INFO, font=FONT_SMALL)
        for t in ticks["z"]:
            px, py = screen((far["x"], far["y"], norm(0, 0, t)[2]))
            lx, ly = outward(px, py, 16)
            c.create_text(lx, ly, text=_tick_label(t), fill=COLOR_INFO, font=FONT_SMALL)
        # Названия осей — у середин соответствующих рёбер.
        for axis_name, text in (("x", self.x_label), ("y", self.y_label),
                                ("z", self.z_label)):
            if not text:
                continue
            if axis_name == "x":
                p = (0.0, far["y"], norm(0, 0, zmin)[2])
            elif axis_name == "y":
                p = (far["x"], 0.0, norm(0, 0, zmin)[2])
            else:
                p = (far["x"], far["y"], 0.0)
            px, py = screen(p)
            lx, ly = outward(px, py, 30)
            c.create_text(lx, ly, text=text, fill="#18181B", font=("", 9, "bold"))

        # --- Легенда (сверху слева): красная линия — срез; цвет — высота.
        lx, ly = 10, 8
        c.create_rectangle(lx - 4, ly - 2, lx + 236, ly + 36,
                           fill="#FFFFFF", outline="#D4D4D8")
        c.create_line(lx + 6, ly + 9, lx + 30, ly + 9, fill="#DC2626", width=3)
        c.create_text(lx + 36, ly + 9, text=self.slice_label or "срез",
                      anchor="w", fill="#18181B", font=FONT_SMALL)
        for k in range(8):
            c.create_rectangle(lx + 6 + k * 15, ly + 20, lx + 6 + (k + 1) * 15, ly + 26,
                               fill=rgb_hex(viridis_rgb(k / 7.0)), outline="")
        c.create_text(lx + 6 + 8 * 15 + 6, ly + 23,
                      text="цвет — высота (viridis)", anchor="w",
                      fill="#18181B", font=FONT_SMALL)


# ------------------------------ Диаграмма тайминга ------------------------------

class TimingDiagram:
    """Схема шага: профиль напряжения, фронт, окна [a_j, b_j] (§5, §6)."""

    def __init__(self, master, height: int = 150):
        import tkinter as tk
        from tkinter import ttk
        self.frame = ttk.Frame(master)
        self.canvas = tk.Canvas(self.frame, height=height, bg="white",
                                highlightthickness=1, highlightbackground="#E4E4E7")
        self.canvas.pack(fill="both", expand=True)

    def draw(self, tran_delay: float, tran_time: float, interval: float,
             aperture: float, n_windows: int, v_prev: float = 0.0, v_next: float = 1.0) -> None:
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), 380)
        h = max(c.winfo_height(), 100)
        end_t = max((n_windows - 1) * interval + aperture, tran_delay + tran_time) * 1.05
        if end_t <= 0:
            end_t = 1.0
        left, right, top, bottom = 56, 16, 18, 44
        pw, ph = w - left - right, h - top - bottom

        def tx(t: float) -> float:
            return left + t / end_t * pw

        def ty(v: float) -> float:
            vmin, vmax = min(v_prev, v_next), max(v_prev, v_next)
            if vmin == vmax:
                vmin, vmax = vmin - 1, vmax + 1
            return top + (1 - (v - vmin) / (vmax - vmin)) * ph

        # Профиль напряжения.
        pts = [left, ty(v_prev), tx(tran_delay), ty(v_prev),
               tx(tran_delay + tran_time), ty(v_next),
               left + pw, ty(v_next)]
        c.create_line(*pts, fill="#18181B", width=2)

        # Окна апертур.
        for j in range(n_windows):
            a = j * interval
            b = a + aperture
            c.create_rectangle(tx(a), top + 6, tx(b), top + ph - 6,
                               fill="#34D39955", outline=COLOR_OK)
        # Аннотации.
        c.create_line(left, top + ph, left, top, fill="#D4D4D8")
        c.create_text(left + pw / 2, h - 26,
                      text=f"период τ = {format_seconds(interval)}, апертура = "
                           f"{format_seconds(aperture)}, окон = {n_windows}",
                      fill=COLOR_INFO, font=FONT_SMALL)
        c.create_text(left + pw / 2, h - 10,
                      text=f"задержка источника {format_seconds(tran_delay)}, "
                           f"фронт {format_seconds(tran_time)}; a₁ = {format_seconds(0.0)}",
                      fill=COLOR_INFO, font=FONT_SMALL)
        c.create_text(6, ty(v_prev), text=f"{v_prev:g} В", anchor="w", fill=COLOR_INFO)
        c.create_text(6, ty(v_next), text=f"{v_next:g} В", anchor="w", fill=COLOR_INFO)


# ------------------------------ Журнал (текст с тегами) ------------------------------

class LogBox:
    def __init__(self, master, height: int = 12):
        import tkinter as tk
        from tkinter import ttk
        self.frame = ttk.Frame(master)
        self.text = tk.Text(self.frame, height=height, wrap="word", state="disabled",
                            font=FONT_MONO, bg="#FAFAFA")
        vsb = ttk.Scrollbar(self.frame, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=vsb.set)
        self.text.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        for tag, color in (("ok", COLOR_OK), ("warn", COLOR_WARN), ("fail", COLOR_FAIL),
                           ("info", "#18181B"), ("dim", COLOR_TRUE)):
            self.text.tag_configure(tag, foreground=color)

    def write(self, message: str, tag: str = "info") -> None:
        self.text.configure(state="normal")
        self.text.insert("end", message.rstrip("\n") + "\n", tag)
        self.text.see("end")
        self.text.configure(state="disabled")

    def clear(self) -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")

# ============================== Панели GUI: часть 1 ==============================
# Оборудование (§4), Паспорт программы (§5), фФ-консультант, Верификация (§6).


def _bind_cfg_field(container, row: int, label: str, unit: str,
                    cfg_get: Callable[[], float], cfg_set: Callable[[float], None],
                    width: int = 12) -> EngField:
    """Строка «подпись : [поле]» с записью в паспорт программы при каждом изменении."""
    from tkinter import ttk
    field = EngField(container, label, unit, width=width)
    ttk.Label(container, text=label).grid(row=row, column=0, sticky="w", pady=2)
    field.frame.grid(row=row, column=1, sticky="w", pady=2)
    field.set(cfg_get())  # начальное значение — без записи в конфигурацию

    def on_change() -> None:
        v = field.get()
        if v is not None:
            cfg_set(v)

    field.on_change = on_change
    return field


def _bind_selector(container, row: int, label: str, values: List[str],
                   get: Callable[[], str], set_: Callable[[str], None],
                   width: int = 20) -> None:
    import tkinter as tk
    from tkinter import ttk
    ttk.Label(container, text=label).grid(row=row, column=0, sticky="w", pady=2)
    var = tk.StringVar(value=get())

    def on_sel(_e=None) -> None:
        set_(var.get())

    cb = ttk.Combobox(container, textvariable=var, values=values, state="readonly",
                      width=width)
    cb.grid(row=row, column=1, sticky="w", pady=2)
    cb.bind("<<ComboboxSelected>>", on_sel)


def _bind_check(parent, label: str, get: Callable[[], bool],
                set_: Callable[[bool], None]) -> None:
    import tkinter as tk
    from tkinter import ttk
    var = tk.BooleanVar(value=get())
    ttk.Checkbutton(parent, text=label, variable=var,
                    command=lambda: set_(var.get())).pack(anchor="w")


class EquipmentTab:
    """§4: паспорт прибора, схема подключения, чек-лист, контрольные команды."""

    def __init__(self, notebook, app):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        self.state = app.state
        outer = ttk.Frame(getattr(notebook, "content", notebook), padding=10)
        notebook.add(outer, text=" Оборудование (§4) ")
        canvas_wrap = ttk.Frame(outer)
        canvas_wrap.pack(fill="both", expand=True)

        # --- Паспорт прибора ---
        card = ttk.LabelFrame(canvas_wrap, text="Паспорт прибора", padding=8)
        card.pack(fill="x", pady=(0, 6))
        instr = self.state.instrument
        self.e_model = self._text_row(card, 0, "Модель", instr.model)
        self.e_serial = self._text_row(card, 1, "Заводской номер", instr.serial_number)
        self.e_fw = self._text_row(card, 2, "Прошивка", instr.firmware)
        self.e_cal = self._text_row(card, 3, "Дата калибровки (ISO)", instr.calibration_date)
        self.e_temp = self._text_row(card, 4, "Температура, °C", str(instr.temperature_c or ""))
        self.e_warm = self._text_row(card, 5, "Прогрев, мин", str(instr.warmup_minutes))
        flags_frame = ttk.Frame(card)
        flags_frame.grid(row=6, column=0, columnspan=2, sticky="w")
        _bind_check(flags_frame, "Self-cal (*CAL?) выполнена",
                    lambda: self.state.instrument.self_cal_done,
                    self._set_flag("self_cal_done"))
        _bind_check(flags_frame, "Self-test (*TST?) пройден",
                    lambda: self.state.instrument.self_test_done,
                    self._set_flag("self_test_done"))
        self.wiring_var = self._combo_row(card, "Схема", ["4w", "2w"], instr.wiring,
                                          self._set_wiring)
        self.e_notes = self._text_row(card, 8, "Примечания (кабели, guard, оснастка)",
                                      instr.notes, width=60)

        # --- Схема подключения ---
        wiring = ttk.LabelFrame(canvas_wrap, text="Подключение B2910BL ↔ DUT (§4)", padding=8)
        wiring.pack(fill="x", pady=6)
        self.wiring_table = DataTable(wiring, [
            ("term", "Вывод прибора", 120, "w"),
            ("dut", "DUT", 260, "w"),
            ("role", "Назначение", 300, "w"),
        ], max_height=5)
        self.wiring_table.frame.pack(fill="x")
        self.wiring_table.set_rows(WIRING_ROWS)

        # --- Чек-лист §4 ---
        chk = ttk.LabelFrame(canvas_wrap, text="Чек-лист подготовки (§4)", padding=8)
        chk.pack(fill="x", pady=6)
        self.check_vars: List = []
        for item in EQUIPMENT_CHECKLIST:
            var = tk.BooleanVar(value=False)
            ttk.Checkbutton(chk, text=item, variable=var).pack(anchor="w")
            self.check_vars.append(var)

        # --- Контрольные команды ---
        cmds = ttk.LabelFrame(canvas_wrap, text="Контрольные команды", padding=8)
        cmds.pack(fill="x", pady=6)
        wrap_label(cmds, text="*IDN? — идентификация; *TST? — самотест (прибор занят на время теста); "
                              "*CAL? — self-cal (длительная операция; после 60 мин прогрева).",
                   foreground=COLOR_INFO).pack(fill="x")
        row = ttk.Frame(cmds)
        row.pack(fill="x", pady=4)
        ttk.Button(row, text="Отправить *IDN?",
                   command=lambda: self._send_check("*IDN?")).pack(side="left", padx=4)
        ttk.Button(row, text="Отправить *TST? (самотест)",
                   command=lambda: self._send_check("*TST?")).pack(side="left", padx=4)
        ttk.Button(row, text="Отправить *CAL? (self-cal)",
                   command=lambda: self._send_check("*CAL?")).pack(side="left", padx=4)
        ttk.Button(row, text="Копировать :SENS:REM ON",
                   command=lambda: self.app.copy_to_clipboard(":SENS:REM ON")).pack(side="left", padx=4)

        # --- Предупреждение ---
        safety = ttk.LabelFrame(canvas_wrap, text="Безопасность", padding=8)
        safety.pack(fill="x", pady=6)
        badge(safety, SAFETY_TEXT, "fail", wrap=True).pack(fill="x")
        wrap_label(safety, text="Self-cal не заменяет сервисную (поверочную) калибровку.",
                   foreground=COLOR_INFO).pack(fill="x")

    # ------------------------------ вспомогательные ------------------------------

    def _text_row(self, parent, row, label, value, width=30):
        import tkinter as tk
        from tkinter import ttk
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=2)
        var = tk.StringVar(value=value)
        ttk.Entry(parent, textvariable=var, width=width).grid(row=row, column=1,
                                                              sticky="w", pady=2)
        return var

    def _combo_row(self, parent, label, values, current, setter):
        import tkinter as tk
        from tkinter import ttk
        ttk.Label(parent, text=label).grid(row=6, column=0, sticky="w", pady=2)
        var = tk.StringVar(value=current)
        cb = ttk.Combobox(parent, textvariable=var, values=values, state="readonly", width=10)
        cb.grid(row=6, column=1, sticky="w", pady=2)
        cb.bind("<<ComboboxSelected>>", lambda e: setter(var.get()))
        return var

    def _set_flag(self, name):
        def setter(value: bool) -> None:
            setattr(self.state.instrument, name, value)
        return setter

    def _set_wiring(self, value: str) -> None:
        self.state.instrument.wiring = value

    def _send_check(self, cmd: str) -> None:
        visa: VisaInstrument = self.state.visa
        if not visa.connected:
            self.app.status(f"{cmd}: прибор не подключён — команда скопирована в буфер",
                            "warn")
            self.app.copy_to_clipboard(cmd)
            return
        try:
            self.app.status(f"Отправка {cmd} …", "info")
            if cmd == "*CAL?":
                visa.set_timeout_ms(600000)
            elif cmd == "*TST?":
                visa.set_timeout_ms(120000)
            resp = visa.query(cmd)
            if cmd == "*IDN?":
                parts = resp.split(",")
                if len(parts) >= 4:
                    self.state.instrument.model = parts[1].strip()
                    self.state.instrument.serial_number = parts[2].strip()
                    self.state.instrument.firmware = parts[3].strip()
            self.app.status(f"{cmd} → {resp}", "ok")
        except Exception as e:  # noqa: BLE001
            self.app.status(f"{cmd} → ошибка: {e}", "fail")

    def refresh(self) -> None:
        pass


class PassportTab:
    """§5: паспорт программы — все параметры протокола + модель DUT + пресеты."""

    def __init__(self, notebook, app):
        from tkinter import ttk
        self.app = app
        self.state = app.state
        outer = ttk.Frame(getattr(notebook, "content", notebook), padding=10)
        notebook.add(outer, text=" Паспорт программы (§5) ")
        self._master_ref = outer
        self.body = ttk.Frame(outer)
        self.body.pack(fill="both", expand=True)
        self._build(self.body)
        self._warnings = ttk.LabelFrame(outer, text="Проверка значений", padding=6)
        self._warnings.pack(fill="x", pady=(6, 0))
        self._warn_text = wrap_label(self._warnings, text="", foreground=COLOR_WARN)
        self._warn_text.pack(fill="x")
        self.refresh_warnings()

    def _cfg(self) -> MeasurementConfig:
        return self.state.config

    def _set(self, name: str):
        def setter(v) -> None:
            setattr(self.state.config, name, v)
            self.refresh_warnings()
        return setter

    def _build(self, parent) -> None:
        from tkinter import ttk
        cfg = self._cfg()

        # ----- Напряжение и последовательность -----
        v_card = ttk.LabelFrame(parent, text="Напряжение и последовательность (§5, §7.3)", padding=8)
        v_card.grid(row=0, column=0, sticky="nw", padx=(0, 6))
        _bind_cfg_field(v_card, 0, "vStart, В", "В", lambda: cfg.vStart_V, self._set("vStart_V"))
        _bind_cfg_field(v_card, 1, "vEnd, В", "В", lambda: cfg.vEnd_V, self._set("vEnd_V"))
        _bind_cfg_field(v_card, 2, "Шаг vStep, В", "В", lambda: cfg.vStep_V, self._set("vStep_V"))
        _bind_cfg_field(v_card, 3, "Циклов", "", lambda: float(cfg.cycles),
                        self._set_int("cycles"))
        dirf = ttk.Frame(v_card)
        dirf.grid(row=4, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Label(dirf, text="Направления:").pack(side="left")
        self.fwd_var = self._dir_check(dirf, "прямой ход", "forward")
        self.rev_var = self._dir_check(dirf, "обратный ход", "reverse")
        _bind_selector(v_card, 5, "Протокол",
                       ["aperture_charge (B — зарядовый)", "kuhn_staircase (A — Кун)"],
                       self._proto_get, self._proto_set, width=28)

        # ----- Ток -----
        i_card = ttk.LabelFrame(parent, text="Ток (§5)", padding=8)
        i_card.grid(row=0, column=1, sticky="nw", padx=6)
        _bind_cfg_field(i_card, 0, "Compliance, А", "А", lambda: cfg.iCompliance_A,
                        self._set("iCompliance_A"))
        _bind_selector(i_card, 1, "Диапазон", ["auto", "fixed"],
                       lambda: cfg.iRangeMode, self._set("iRangeMode"))
        _bind_cfg_field(i_card, 2, "Фикс. диапазон, А", "А", lambda: cfg.iRange_A,
                        self._set("iRange_A"))
        ttk.Label(i_card, text="Диапазоны B2900B/BL: 10 нА … 100 мА (табл. 2-7);\n"
                               "10 нА — разрешение 10 фА (B2910BL).",
                  foreground=COLOR_INFO, justify="left").grid(row=3, column=0,
                                                              columnspan=2, sticky="w")

        # ----- Интегрирование -----
        ap_card = ttk.LabelFrame(parent, text="Интегрирование (§5)", padding=8)
        ap_card.grid(row=1, column=0, sticky="nw", padx=(0, 6), pady=6)
        _bind_selector(ap_card, 0, "Скорость (User's Guide)",
                       ["auto", "short", "medium", "normal", "long", "manual"],
                       lambda: cfg.speedMode, self._set_speed)
        _bind_selector(ap_card, 1, "Режим апертуры", ["seconds", "nplc"],
                       lambda: cfg.apertureMode, self._set("apertureMode"))
        _bind_cfg_field(ap_card, 2, "NPLC", "", lambda: cfg.nplc, self._set("nplc"))
        _bind_cfg_field(ap_card, 3, "Апертура, с", "с", lambda: cfg.aperture_s,
                        self._set("aperture_s"))
        _bind_cfg_field(ap_card, 4, "Частота сети, Гц", "Гц", lambda: cfg.lineFreq_Hz,
                        self._set("lineFreq_Hz"))
        self.ap_label = ttk.Label(ap_card, text="", foreground=COLOR_OK)
        self.ap_label.grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))

        # ----- Тайминг -----
        t_card = ttk.LabelFrame(parent, text="Тайминг — триггерная модель B2900 (§5, §6)", padding=8)
        t_card.grid(row=1, column=1, sticky="nw", padx=6, pady=6)
        _bind_cfg_field(t_card, 0, "Интервал триггера, с", "с", lambda: cfg.trigInterval_s,
                        self._set("trigInterval_s"))
        _bind_cfg_field(t_card, 1, "Апертур на шаг", "", lambda: float(cfg.trigCount),
                        self._set_int("trigCount"))
        _bind_cfg_field(t_card, 2, "Задержка источника, с", "с", lambda: cfg.tranDelay_s,
                        self._set("tranDelay_s"))
        _bind_cfg_field(t_card, 3, "Задержка измерения, с", "с", lambda: cfg.acqDelay_s,
                        self._set("acqDelay_s"))
        _bind_cfg_field(t_card, 4, "Длительность фронта, с", "с", lambda: cfg.tranTime_s,
                        self._set("tranTime_s"))
        self.diagram = TimingDiagram(t_card)
        self.diagram.frame.grid(row=5, column=0, columnspan=2, sticky="we", pady=(4, 0))

        # ----- Подготовка и фон -----
        p_card = ttk.LabelFrame(parent, text="Подготовка (§7.1) и фон (§5)", padding=8)
        p_card.grid(row=2, column=0, sticky="nw", padx=(0, 6), pady=6)
        _bind_cfg_field(p_card, 0, "Начальный bias, В", "В", lambda: cfg.preBias_V,
                        self._set("preBias_V"))
        _bind_cfg_field(p_card, 1, "Выдержка, с", "с", lambda: cfg.preBiasDuration_s,
                        self._set("preBiasDuration_s"))
        _bind_cfg_field(p_card, 2, "Критерий |dI/dt|, А/с", "А/с", lambda: cfg.settleDIdt_A_s,
                        self._set("settleDIdt_A_s"))
        _bind_selector(p_card, 3, "Фон",
                       ["none", "blank", "mean_tail", "linear_tail"],
                       lambda: cfg.backgroundMode, self._set("backgroundMode"), width=14)

        # ----- Допуски и пропуски -----
        tol_card = ttk.LabelFrame(parent, text="Допуски (§9), пропуски, модель", padding=8)
        tol_card.grid(row=2, column=1, sticky="nw", padx=6, pady=6)
        _bind_cfg_field(tol_card, 0, "Окон в хвосте", "", lambda: float(cfg.tailPoints),
                        self._set_int("tailPoints"))
        _bind_cfg_field(tol_card, 1, "I_limit хвоста, А", "А", lambda: cfg.tailLimit_A,
                        self._set("tailLimit_A"))
        _bind_cfg_field(tol_card, 2, "S_limit наклона, А/с", "А/с", lambda: cfg.slopeLimit_A_s,
                        self._set("slopeLimit_A_s"))
        _bind_cfg_field(tol_card, 3, "k (доверительный)", "", lambda: cfg.kFactor,
                        self._set("kFactor"))
        _bind_cfg_field(tol_card, 4, "Сходимость, %", "%", lambda: cfg.convergencePct,
                        self._set("convergencePct"))
        _bind_cfg_field(tol_card, 5, "Граница тока пропусков, А", "А",
                        lambda: cfg.gapCurrentBound_A, self._set("gapCurrentBound_A"))
        _bind_selector(tol_card, 6, "Пропуски", ["reject", "bound", "model"],
                       lambda: cfg.gapMode, self._set("gapMode"))
        _bind_selector(tol_card, 7, "Модель подгонки", ["none", "exp1", "exp2"],
                       lambda: cfg.fitModel, self._set("fitModel"))
        stopf = ttk.Frame(tol_card)
        stopf.grid(row=8, column=0, columnspan=2, sticky="w")
        _bind_check(stopf, "Останавливать при непрошедшем хвосте",
                    lambda: cfg.stopOnTailFail, self._set("stopOnTailFail"))

        # ----- Неопределённость и шум -----
        u_card = ttk.LabelFrame(parent, text="Неопределённость (§12) и шумовая модель (офлайн)", padding=8)
        u_card.grid(row=3, column=0, sticky="nw", padx=(0, 6), pady=6)
        _bind_cfg_field(u_card, 0, "u(ток) общий, А", "А", lambda: cfg.uCurrentCommon_A,
                        self._set("uCurrentCommon_A"))
        _bind_cfg_field(u_card, 1, "u(фон) общий, А", "А", lambda: cfg.uLeakCommon_A,
                        self._set("uLeakCommon_A"))
        _bind_cfg_field(u_card, 2, "u(часы) отн.", "", lambda: cfg.uClockRel,
                        self._set("uClockRel"))
        _bind_cfg_field(u_card, 3, "u(ΔV), В", "В", lambda: cfg.uDv_V, self._set("uDv_V"))
        _bind_cfg_field(u_card, 4, "u_i смещение, А", "А", lambda: cfg.uIOffset_A,
                        self._set("uIOffset_A"))
        _bind_cfg_field(u_card, 5, "u_i относительная", "", lambda: cfg.uIGainRel,
                        self._set("uIGainRel"))
        _bind_cfg_field(u_card, 6, "Offset прибора, А", "А", lambda: cfg.iOffset_A,
                        self._set("iOffset_A"))
        wrap_label(u_card, text="u_i и offset — параметры шумовой МОДЕЛИ офлайн-режима; "
                                "для реальных измерений задаются из калибровки/фона (§12).",
                   foreground=COLOR_INFO).grid(row=7, column=0,
                                               columnspan=2, sticky="ew")
        house = ttk.Frame(u_card)
        house.grid(row=8, column=0, columnspan=2, sticky="w")
        _bind_check(house, "Autozero", lambda: cfg.autozero,
                    lambda v: setattr(cfg, "autozero", v))
        _bind_check(house, "Выходной фильтр", lambda: cfg.outputFilter,
                    lambda v: setattr(cfg, "outputFilter", v))
        ttk.Label(u_card, text="(сверять по SCPI Command Reference)", foreground=COLOR_TRUE).grid(
            row=9, column=0, columnspan=2, sticky="w")

        # ----- DUT -----
        d_card = ttk.LabelFrame(parent, text="Модель DUT (офлайн/верификация)", padding=8)
        d_card.grid(row=3, column=1, sticky="nw", padx=6, pady=6)
        import tkinter as tk
        self.dut_var = tk.StringVar(value=self.state.dut_label)
        cb = ttk.Combobox(d_card, textvariable=self.dut_var,
                          values=list(DUT_PRESETS.keys()), state="readonly", width=36)
        cb.grid(row=0, column=0, sticky="w")
        cb.bind("<<ComboboxSelected>>", lambda e: self._select_dut(self.dut_var.get()))
        self.dut_info = wrap_label(d_card, text="", foreground=COLOR_INFO)
        self.dut_info.grid(row=1, column=0, sticky="ew", pady=4)
        self._render_dut_info()

        # ----- Рампа и защита Е7-12 (v1.4.0) -----
        r_card = ttk.LabelFrame(parent, text="Рампа и защита Е7-12 — пробой DUT (v1.4.0)", padding=8)
        r_card.grid(row=4, column=0, columnspan=2, sticky="nw", pady=6)
        ttk.Label(r_card, text=(
            "Рампа задаётся тремя числами (V_нач, V_кон, скорость); физическая рампа ШИРЕ "
            "отчётного участка\nна guardSteps шагов с каждой стороны — скользящее среднее и "
            "скорость на границах полны.\nЗащитные шаги измеряются, в журнал идут с isGuard, "
            "в отчёт не входят. Защита Е7-12 — программная,\nтолько по данным SMU: детектор "
            "нелинейности I(V) → ОДНОКРАТНЫЙ РАЗВОРОТ рампы, не блокировка."),
            foreground=COLOR_INFO, justify="left").grid(row=0, column=0, columnspan=2,
                                                        sticky="w")

        def _set_ramp(name):
            def setter(value: float) -> None:
                setattr(cfg.ramp, name, value)
                self._refresh_ramp_preview()
                self.refresh_warnings()
            return setter

        def _ramp_mode_set(value: str) -> None:
            cfg.ramp.mode = "rate" if "скорость — вход" in value else "step"
            self._build_ramp_mode_rows()
            self._refresh_ramp_preview()
            self.refresh_warnings()

        _bind_selector(r_card, 1, "Режим задания шага",
                      ["rate (скорость — вход)", "step (шаг и скорость — входы)"],
                      lambda: ("rate (скорость — вход)" if cfg.ramp.mode == "rate"
                               else "step (шаг и скорость — входы)"),
                      _ramp_mode_set, width=28)
        self._ramp_rows_frame = ttk.Frame(r_card)
        self._ramp_rows_frame.grid(row=2, column=0, columnspan=2, sticky="w")
        _bind_cfg_field(self._ramp_rows_frame, 0, "Скорость рампы, В/с", "В/с",
                        lambda: cfg.ramp.rate_V_per_s, _set_ramp("rate_V_per_s"))
        _bind_cfg_field(self._ramp_rows_frame, 1, "Вынос guardSteps, шагов", "",
                        lambda: float(cfg.ramp.guardSteps),
                        lambda v: (setattr(cfg.ramp, "guardSteps", int(round(v))),
                                   self._refresh_ramp_preview(), self.refresh_warnings()))
        self._vstep_row_container = ttk.Frame(self._ramp_rows_frame)
        self._vstep_row_container.grid(row=2, column=0, columnspan=2, sticky="w")
        self._ramp_preview_label = ttk.Label(r_card, text="", foreground=COLOR_OK,
                                             font=FONT_MONO, justify="left")
        self._ramp_preview_label.grid(row=3, column=0, columnspan=2, sticky="w",
                                      pady=(4, 0))

        # Защита Е7-12: детектор (значимость a_p > k·σ(a_p), подтверждение)
        prot = ttk.LabelFrame(r_card, text="Защита Е7-12 — разворот рампы, не блокировка",
                              padding=6)
        prot.grid(row=4, column=0, columnspan=2, sticky="we", pady=(6, 0))

        def _set_prot_enabled(v: bool) -> None:
            cfg.protection.enabled = v
            self.refresh_warnings()

        _bind_check(prot, "Защита включена (после КАЖДОГО шага: детектор производной утечки)",
                    lambda: cfg.protection.enabled, _set_prot_enabled)

        det_row = ttk.Frame(prot)
        det_row.pack(anchor="w", pady=(4, 0))

        def _set_det(name):
            def setter(value: float) -> None:
                setattr(cfg.protection.detector, name,
                        int(round(value)) if name in ("order", "windowSteps", "confirmWindows")
                        else value)
                self.refresh_warnings()
            return setter

        _bind_cfg_field(det_row, 0, "Порядок произв. (2|3)", "", lambda: float(cfg.protection.detector.order), _set_det("order"))
        _bind_cfg_field(det_row, 1, "Окно, шагов", "", lambda: float(cfg.protection.detector.windowSteps), _set_det("windowSteps"))
        _bind_cfg_field(det_row, 2, "Порог k", "", lambda: cfg.protection.detector.significance_k, _set_det("significance_k"))
        _bind_cfg_field(det_row, 3, "Подтверждение, окон", "", lambda: float(cfg.protection.detector.confirmWindows), _set_det("confirmWindows"))
        ttk.Label(prot, text=(
            "Пробой — НЕлинейный процесс: детектор на 2-й/3-й производной I(V) (кривизна), "
            "причинное окно.\nСрабатывание = значимость a_p > k·σ(a_p) (σ — остатки МНК + этаж "
            "от u(L_k)); линейная утечка a₂≈0 — не срабатывает.\nПодтверждение окнами подряд → "
            "однократный разворот рампы; без успокоения на обратном ходу — вердикт «DUT повреждён»."),
            foreground=COLOR_INFO, justify="left").pack(anchor="w")
        self._build_ramp_mode_rows()
        self._refresh_ramp_preview()

        # ----- Пресеты -----
        preset_card = ttk.LabelFrame(parent, text="Пресеты конфигурации "
                                                  "(текущие значения будут заменены)", padding=8)
        preset_card.grid(row=5, column=0, columnspan=2, sticky="nw", pady=6)
        rowf = ttk.Frame(preset_card)
        rowf.pack(anchor="w")
        ttk.Button(rowf, text="Протокол B — демо qscv_final",
                   command=self._preset_demo_b).pack(side="left", padx=3)
        ttk.Button(rowf, text="Протокол A — линейная развёртка (Кун)",
                   command=self._preset_proto_a).pack(side="left", padx=3)
        ttk.Button(rowf, text="MOS-демо (протокол B)",
                   command=self._preset_mos).pack(side="left", padx=3)
        for key, title, _sub, _cfg in FF_CONFIG_PRESETS:
            ttk.Button(rowf, text=f"фФ: {title}",
                       command=lambda k=key: self._preset_ff(k)).pack(side="left", padx=3)

    # ------------------------------ обработчики ------------------------------

    # ------------------------------ рампа и защита (v1.4.0) ------------------------------

    def _build_ramp_mode_rows(self) -> None:
        """Поле шага vStep — только в режиме «step» (vStep и скорость — входы);
        в режиме «rate» ΔV = скорость × период шага — производная величина."""
        from tkinter import ttk
        for w in self._vstep_row_container.winfo_children():
            w.destroy()
        cfg = self._cfg()
        if cfg.ramp is None or cfg.ramp.mode != "step":
            ttk.Label(self._vstep_row_container,
                      text="ΔV = скорость × период шага — производная (режим «скорость — вход»)",
                      foreground=COLOR_INFO).pack(anchor="w")
            return

        def setter(value: float) -> None:
            cfg.vStep_V = value
            self._refresh_ramp_preview()
            self.refresh_warnings()

        _bind_cfg_field(self._vstep_row_container, 0, "Шаг vStep, В", "В",
                        lambda: cfg.vStep_V, setter)

    def _refresh_ramp_preview(self) -> None:
        """Живой предпросмотр плана рампы (build_ramp_plan): ΔV, фактическая
        скорость, отчётный/физический участок, ограничение выноса ±200 В
        (порт PassportForm v1.4.0)."""
        if not hasattr(self, "_ramp_preview_label"):
            return
        cfg = self._cfg()
        try:
            _wa, wb = aperture_times(cfg)
            sched = (max(wb[-1], cfg.tranDelay_s + cfg.tranTime_s)
                     if cfg.protocol == "aperture_charge" else cfg.trigInterval_s)
            plan = build_ramp_plan(cfg, sched)
        except Exception as e:  # noqa: BLE001 — предпросмотр не должен падать
            self._ramp_preview_label.configure(text=f"рампа: {e}", foreground=COLOR_FAIL)
            return
        lines = [
            f"ΔV = {plan.vStepUsed_V:.4g} В · период шага {plan.stepPeriod_s:.4g} с · "
            f"фактическая скорость {plan.achievedRate_V_per_s:.4g} В/с"
            + ("" if plan.rateAchieved else "  ! НИЖЕ заданной (расписание длиннее)"),
            f"отчётный участок [{plan.reportedLow_V:.4g} … {plan.reportedHigh_V:.4g}] В · "
            f"вынос {plan.guardSteps} шагов → физическая рампа "
            f"[{plan.physicalLow_V:.4g} … {plan.physicalHigh_V:.4g}] В",
        ]
        warn = not plan.rateAchieved
        if plan.clippedLow or plan.clippedHigh:
            warn = True
            lines.append(
                f"! вынос ограничен пределом системы ±{SYSTEM_V_LIMIT_V:g} В (METHOD §12) — "
                f"окно СС на границе усечено "
                f"({'снизу ' if plan.clippedLow else ''}{'сверху' if plan.clippedHigh else ''})")
        self._ramp_preview_label.configure(
            text="\n".join(lines), foreground=(COLOR_WARN if warn else COLOR_OK))

    def _dir_check(self, parent, text, value):
        import tkinter as tk
        from tkinter import ttk
        var = tk.BooleanVar(value=value in self.state.config.directions)

        def toggle() -> None:
            # Допустимые направления — ключи таблицы DIRECTION_TABLE (v1.5.0):
            # семантика направлений — данные, не список в коде.
            dirs = [d for d in DIRECTION_NAMES
                    if (self.fwd_var.get() and d == "forward") or
                       (self.rev_var.get() and d == "reverse")]
            if not dirs:
                dirs = [value]
                var.set(True)
            self.state.config.directions = dirs
            self.refresh_warnings()

        box = ttk.Checkbutton(parent, text=text, variable=var, command=toggle)
        box.pack(side="left", padx=6)
        return var

    def _proto_get(self) -> str:
        return ("aperture_charge (B — зарядовый)"
                if self.state.config.protocol == "aperture_charge"
                else "kuhn_staircase (A — Кун)")

    def _proto_set(self, value: str) -> None:
        self.state.config.protocol = ("aperture_charge"
                                      if value.startswith("aperture") else "kuhn_staircase")
        self.refresh_warnings()

    def _set_speed(self, value: str) -> None:
        self.state.config.speedMode = value
        self.refresh_warnings()

    def _set_int(self, name: str):
        def setter(v: float) -> None:
            if v is not None:
                setattr(self.state.config, name, max(1, int(round(v))))
                self.refresh_warnings()
        return setter

    def _select_dut(self, key: str) -> None:
        self.state.dut_label = key
        self._render_dut_info()

    def _render_dut_info(self) -> None:
        dut = self.state.current_dut()
        parts = [dut.label]
        if dut.c0_F:
            parts.append(f"C0 = {format_farads(dut.c0_F)}")
        if dut.g_S:
            parts.append(f"G = {format_eng(dut.g_S, 'См')}")
        for b in dut.branches:
            parts.append(f"ветвь {format_farads(b.c_F)}, τ = {format_seconds(b.tau_s)} "
                         f"(R = {format_ohms(b.tau_s / b.c_F)})")
        if dut.kind == "mos_demo":
            parts.append(f"cOx = {format_farads(dut.cOx_F)}, cMin = {format_farads(dut.cMin_F)}, "
                         f"Vfb = {dut.vfb_V:g} В, ширина = {dut.width_V:g} В")
        self.dut_info.configure(text="\n".join(parts))

    def _preset_demo_b(self) -> None:
        self.state.config = MeasurementConfig()
        self.state.dut_label = "demo_qscv"
        self._reload("Загружен пресет: протокол B — демо qscv_final")

    def _preset_proto_a(self) -> None:
        cfg = MeasurementConfig(
            protocol="kuhn_staircase", vStart_V=-2, vEnd_V=2, vStep_V=0.01,
            directions=["forward", "reverse"], cycles=1, speedMode="manual",
            apertureMode="nplc",
            # Апертура должна накрывать период ступени: NPLC 5 @ 50 Гц = 100 мс = T,
            # иначе C = |I/(ΔV/T)| завышается в T/T_ап раз (методика §3).
            nplc=5, trigInterval_s=0.1, trigCount=1)
        self.state.config = cfg
        self.state.dut_label = "demo_qscv"
        self._reload("Загружен пресет: протокол A — линейная развёртка (r = 0.1 В/с)")

    def _preset_mos(self) -> None:
        cfg = MeasurementConfig(
            vStart_V=-0.2, vEnd_V=0.2, vStep_V=0.01,
            trigCount=60, trigInterval_s=0.001, aperture_s=0.0008,
            backgroundMode="none")
        self.state.config = cfg
        self.state.dut_label = "mos_demo"
        self._reload("Загружен пресет: MOS-демо (протокол B)")

    def _preset_ff(self, key: str) -> None:
        for _k, title, _sub, cfg in FF_CONFIG_PRESETS:
            if _k == key:
                self.state.config = replace(cfg)
                self.state.dut_label = FF_DUT_OF_PRESET.get(key, self.state.dut_label)
                self._reload(f"Загружен пресет: {title}")
                return

    def _reload(self, message: str) -> None:
        from tkinter import ttk
        self.body.destroy()
        self.body = ttk.Frame(self._master_ref)
        self.body.pack(fill="both", expand=True)
        self._build(self.body)
        self.refresh_warnings()
        self.app.status(message, "ok")

    # ------------------------------ проверка значений ------------------------------

    def refresh_warnings(self) -> None:
        import tkinter as tk
        if not hasattr(self, "_warn_text") or not hasattr(self, "ap_label"):
            return
        cfg = self.state.config
        msgs: List[str] = []
        try:
            aperture = aperture_from_config(cfg)
            self.ap_label.configure(
                text=f"Апертура: {format_seconds(aperture)}"
                     + (f" (NPLC {aperture * cfg.lineFreq_Hz:.4g})"
                        if cfg.lineFreq_Hz > 0 else ""))
        except ValueError as e:
            aperture = None
            msgs.append(str(e))
        try:
            validate_config(cfg)
        except ValueError as e:
            msgs.append(str(e))
        if aperture is not None:
            if (cfg.protocol == "aperture_charge" and aperture < cfg.trigInterval_s
                    and aperture > 0.9 * cfg.trigInterval_s):
                msgs.append(f"Апертура {format_seconds(aperture)} ≥ 90 % интервала "
                            f"{format_seconds(cfg.trigInterval_s)} — запас на overhead мал."
                            " (апертура == интервалу — соседние окна без мёртвого "
                            "времени: предупреждение не показывается)")
            if (cfg.protocol == "aperture_charge" and
                    cfg.trigCount < cfg.tailPoints + 2):
                msgs.append("trigCount < tailPoints + 2: анализ хвоста захватит почти все окна.")
            if (cfg.protocol == "kuhn_staircase" and cfg.trigCount != 1):
                msgs.append("Протокол A: одиночное измерение на ступень (trigCount = 1).")
        if cfg.vEnd_V == cfg.vStart_V:
            msgs.append("vEnd совпадает с vStart.")
        if abs(cfg.vEnd_V) > SMU_V_MAX or abs(cfg.vStart_V) > SMU_V_MAX:
            msgs.append(f"Напряжение за пределами ±{SMU_V_MAX:g} В (B2910BL).")
        if cfg.iRangeMode == "auto" and cfg.iRange_A <= 10e-9 and cfg.uIOffset_A <= 20e-15:
            pass  # подсказка о 10 нА — в фФ-консультанте
        self._warn_text.configure(
            text="\n".join(f"⚠ {m}" for m in msgs) if msgs else "✓ Паспорт программы согласован.")
        try:
            self.diagram.draw(cfg.tranDelay_s, cfg.tranTime_s, cfg.trigInterval_s,
                              aperture_from_config(cfg),
                              1 if cfg.protocol == "kuhn_staircase" else cfg.trigCount,
                              v_prev=0.0, v_next=cfg.vStep_V)
        except (ValueError, tk.TclError):
            pass  # ошибка конфигурации уже показана выше (validate_config → msgs)

    def refresh(self) -> None:
        self.refresh_warnings()


class FfTab:
    """Фемтофарадный консультант: осуществимость, авто-тайминг, пресеты, верификация."""

    def __init__(self, notebook, app):
        from tkinter import ttk
        self.app = app
        self.state = app.state
        outer = ttk.Frame(getattr(notebook, "content", notebook), padding=10)
        notebook.add(outer, text=" Фемтофарады ")
        self._outer = outer

        head = wrap_label(outer, text=(
            "Диапазон расширен до фемтофарад (1 фФ = 1e-15 Ф). Оценка осуществимости — по "
            "документированным параметрам B2910BL: минимальный диапазон измерения 10 нА с "
            "разрешением 10 фА (User's Guide, табл. 2-7), максимум ±210 В. Шум u_i — вход "
            "модели (по умолчанию 10 фА = разрешению диапазона); фактическое значение — из "
            "калибровки/фона (§12)."), foreground=COLOR_INFO)
        head.pack(fill="x", pady=(0, 6))

        top = ttk.Frame(outer)
        top.pack(fill="x")
        left = ttk.LabelFrame(top, text="Исходные данные", padding=8)
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))
        right = ttk.LabelFrame(top, text="Оценка (пересчитывается при изменении)", padding=8)
        right.pack(side="left", fill="both", expand=True)

        # ----- Ввод -----
        import tkinter as tk
        self.c_var = tk.StringVar(value="100")
        self.c_unit = tk.StringVar(value="фФ (1e-15 Ф)")
        ttk.Label(left, text="Ожидаемая ёмкость").grid(row=0, column=0, sticky="w")
        cf = ttk.Frame(left)
        cf.grid(row=0, column=1, sticky="w", pady=2)
        ttk.Entry(cf, textvariable=self.c_var, width=10, font=FONT_MONO).pack(side="left")
        ccb = ttk.Combobox(cf, textvariable=self.c_unit, width=12, state="readonly",
                           values=["фФ (1e-15 Ф)", "пФ (1e-12 Ф)", "нФ (1e-9 Ф)",
                                   "мкФ (1e-6 Ф)"])
        ccb.pack(side="left", padx=4)
        self.f_dv = self._eng(left, 1, "Шаг напряжения ΔV", "В", 1.0)
        self.f_tstep = self._eng(left, 2, "Длительность шага T (≥ релаксации DUT)", "с", 2.7)
        self.f_ap = self._eng(left, 3, "Апертура τ (10 PLC @ 50 Гц = 0.2 с)", "с", 0.2)
        self.f_duty = self._eng(left, 4, "Скважность апертур (τ/период)", "", 0.9)
        self.f_ui = self._eng(left, 5, "Шум на апертуру u_i", "А", 10e-15)
        self.f_snr = self._eng(left, 6, "Целевое SNR по заряду", "", 10.0)
        self.f_leak = self._eng(left, 7, "Утечка DUT G", "См", 0.0)
        for w in (self.f_dv, self.f_tstep, self.f_ap, self.f_duty, self.f_ui,
                  self.f_snr, self.f_leak):
            w.on_change = self._recompute
        self.c_var.trace_add("write", lambda *_: self._recompute())
        ccb.bind("<<ComboboxSelected>>", lambda e: self._recompute())

        ttk.Label(left, text=(
            "Формулы: ΔQ = C·ΔV;  N = ⌊T/период⌋;  I_typ = ΔQ/T;\n"
            "u_Q = u_i·τ·√N (независимые окна);  SNR = ΔQ/u_Q;\n"
            "q_lsb = u_i·τ;  ΔV_req(SNR) = SNR·u_Q/C."), foreground=COLOR_TRUE,
            justify="left").grid(row=8, column=0, columnspan=2, sticky="w", pady=(6, 0))

        # ----- Результат -----
        self.v_verdict = ttk.Label(right, text="", font=("", 10, "bold"))
        self.v_verdict.grid(row=0, column=0, columnspan=2, sticky="w")
        self.v_stats = ttk.Label(right, text="", justify="left", font=FONT_MONO)
        self.v_stats.grid(row=1, column=0, columnspan=2, sticky="w", pady=4)
        self.v_notes = wrap_label(right, text="", foreground=COLOR_WARN)
        self.v_notes.grid(row=2, column=0, columnspan=2, sticky="ew")
        wrap_label(right, text=(
            "Физическое ограничение метода: заряд шага фиксирован (C·ΔV), а шум заряда "
            "растёт как √T — удлинение шага не улучшает SNR; улучшают ΔV (до ±210 В) и "
            "снижение фона. Долговременная стабильность нуля, трибоэлектрика кабелей и "
            "утечка доминируют на шагах длиннее ~10 с — сверяйте с фактическим blank-фоном."),
            foreground=COLOR_INFO).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        actions = ttk.Frame(right)
        actions.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(actions, text="Применить рекомендованный тайминг к паспорту",
                   command=self._apply).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Пересчитать").pack(side="left")

        # ----- Быстрая верификация на фФ-эталонах -----
        ver = ttk.LabelFrame(outer, text="Быстрая верификация §6 на фемтофарадных эталонах "
                                         "(офлайн-модель с шумом u_i = 10 фА)", padding=8)
        ver.pack(fill="x", pady=8)
        vf = ttk.Frame(ver)
        vf.pack(anchor="w")
        ttk.Button(vf, text="100 фФ @ 1 В (допуск 30 %)",
                   command=lambda: self._verify(100e-15, 1.0, 30)).pack(side="left", padx=3)
        ttk.Button(vf, text="10 фФ @ 5 В (допуск 30 %)",
                   command=lambda: self._verify(10e-15, 5.0, 30)).pack(side="left", padx=3)
        ttk.Button(vf, text="1 фФ @ 20 В (допуск 50 %)",
                   command=lambda: self._verify(1e-15, 20.0, 50)).pack(side="left", padx=3)
        self.ver_result = ttk.Label(ver, text="", justify="left", font=FONT_MONO)
        self.ver_result.pack(anchor="w", pady=(4, 0))
        self._recompute()

    def _eng(self, parent, row, label, unit, value):
        f = EngField(parent, label, unit, width=12)
        from tkinter import ttk
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=2)
        f.frame.grid(row=row, column=1, sticky="w", pady=2)
        f.set(value)
        return f

    def _c_value(self) -> Optional[float]:
        try:
            v = float(self.c_var.get().strip().replace(",", "."))
        except ValueError:
            return None
        unit = self.c_unit.get()
        factor = {"фФ (1e-15 Ф)": 1e-15, "пФ (1e-12 Ф)": 1e-12,
                  "нФ (1e-9 Ф)": 1e-9, "мкФ (1e-6 Ф)": 1e-6}.get(unit, 1e-15)
        return v * factor if v > 0 else None

    def _collect(self) -> Optional[FFInput]:
        c = self._c_value()
        dv = self.f_dv.get()
        tstep = self.f_tstep.get()
        ap = self.f_ap.get()
        duty = self.f_duty.get()
        ui = self.f_ui.get()
        snr = self.f_snr.get()
        leak = self.f_leak.get()
        if None in (c, dv, tstep, ap, duty, ui, snr, leak):
            return None
        return FFInput(c_F=c, dv_V=dv, t_step_s=tstep, aperture_s=ap,
                       duty=duty, u_i_A=ui, target_snr=snr, leak_S=leak or 0.0)

    def _recompute(self) -> None:
        inp = self._collect()
        if inp is None:
            self.v_verdict.configure(text="— заполните поля —", foreground=COLOR_INFO)
            self.v_stats.configure(text="")
            self.v_notes.configure(text="")
            return
        try:
            res = ff_evaluate(inp)
        except ValueError as e:
            self.v_verdict.configure(text=str(e), foreground=COLOR_FAIL)
            return
        color = {"OK": COLOR_OK, "MARGINAL": COLOR_WARN,
                 "BELOW_FLOOR": COLOR_FAIL}[res.verdict]
        self.v_verdict.configure(
            text=f"{res.verdict_ru}   (SNR = {res.snr:.4g})", foreground=color)
        self.v_stats.configure(text=(
            f"ΔQ = C·ΔV          = {format_coulombs(res.dq_C)}\n"
            f"окон на шаг N       = {res.n_windows}  (период {format_seconds(res.interval_s)})\n"
            f"типичный ток I_typ  = {format_amps(res.i_typ_A)}\n"
            f"u_Q = u_i·τ·√N      = {format_coulombs(res.u_q_C)}\n"
            f"квант q_lsb = u_i·τ = {format_coulombs(res.q_lsb_C)}\n"
            f"заряд утечки за шаг = {format_coulombs(res.q_leak_C)}\n"
            f"ΔV для SNR {inp.target_snr:g}      = {format_volts(res.dv_required_V)}"
            + ("" if res.feasible else "  ← превышает ±210 В")))
        self.v_notes.configure(text="\n".join(f"⚠ {n}" for n in res.notes))

    def _apply(self) -> None:
        inp = self._collect()
        if inp is None:
            self.app.status("фФ: заполните поля консультанта", "warn")
            return
        res = ff_evaluate(inp)
        self.state.config = ff_recommend_config(self.state.config, res, inp)
        self.state.dut_label = self.state.dut_label  # DUT не меняем
        self.app.status("фФ: рекомендованный тайминг применён к паспорту программы "
                        "(FIXED 10 нА, апертура LONG, допуски масштабированы)", "ok")
        if self.app.passport_tab is not None:
            self.app.passport_tab._reload("фФ: паспорт программы обновлён")

    def _verify(self, c_F: float, dv_V: float, tol_pct: float) -> None:
        req = ff_verification_request(c_F, dv_V, tol_pct)
        try:
            res = execute_verification(req)
        except ValueError as e:
            self.ver_result.configure(text=f"Ошибка: {e}", foreground=COLOR_FAIL)
            return
        color = COLOR_OK if res.pass_ else COLOR_FAIL
        mark = "ПРОЙДЕНА" if res.pass_ else "НЕ ПРОЙДЕНА"
        self.ver_result.configure(
            text=(f"{format_farads(c_F)} @ {dv_V:g} В: {mark};  "
                  f"Q_ожид = {format_coulombs(res.qExpected_C)},  "
                  f"Q_восст = {format_coulombs(res.qRecovered_C)},  "
                  f"ошибка = {res.errorRelPct:+.1f} % (допуск ±{tol_pct:g} %),  "
                  f"истинное значение в пропусках = {format_coulombs(res.qInGaps_C)}"),
            foreground=color)
        self.state.verification = res
        self.app.status(f"Верификация фФ {format_farads(c_F)}: {mark} "
                        f"({res.errorRelPct:+.1f} %)", "ok" if res.pass_ else "fail")

    def refresh(self) -> None:
        self._recompute()


class VerificationTab:
    """§6: проверка восстановления известного заряда C·ΔV на эталоне."""

    def __init__(self, notebook, app):
        from tkinter import ttk
        self.app = app
        self.state = app.state
        outer = ttk.Frame(getattr(notebook, "content", notebook), padding=10)
        notebook.add(outer, text=" Верификация (§6) ")
        top = ttk.Frame(outer)
        top.pack(fill="x")
        left = ttk.LabelFrame(top, text="Эталон и тайминг", padding=8)
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))
        right = ttk.LabelFrame(top, text="Результат", padding=8)
        right.pack(side="left", fill="both", expand=True)

        req = self.state.verification_request
        import tkinter as tk
        self.type_var = tk.StringVar(value=req.refType)

        def on_type(_e=None):
            self.state.verification_request.refType = self.type_var.get()
        ttk.Label(left, text="Тип эталона").grid(row=0, column=0, sticky="w")
        tcb = ttk.Combobox(left, textvariable=self.type_var, values=["c", "rc"],
                           state="readonly", width=8)
        tcb.grid(row=0, column=1, sticky="w", pady=2)
        tcb.bind("<<ComboboxSelected>>", on_type)

        self.f_cref = self._row(left, 1, "Эталонная ёмкость, Ф", req.cRef_F,
                                lambda v: setattr(req, "cRef_F", v))
        self.f_rref = self._row(left, 2, "Эталонный R, Ом (для rc)", req.rRef_ohm,
                                lambda v: setattr(req, "rRef_ohm", v))
        self.f_dv = self._row(left, 3, "Переход ΔV, В", req.dv_V,
                              lambda v: setattr(req, "dv_V", v))
        self.f_int = self._row(left, 4, "Интервал, с", req.timing.interval_s,
                               lambda v: setattr(req.timing, "interval_s", v))
        self.f_ap = self._row(left, 5, "Апертура, с", req.timing.aperture_s,
                              lambda v: setattr(req.timing, "aperture_s", v))
        self.f_td = self._row(left, 6, "Задержка источника, с", req.timing.tranDelay_s,
                              lambda v: setattr(req.timing, "tranDelay_s", v))
        self.f_ta = self._row(left, 7, "Задержка измерения, с", req.timing.acqDelay_s,
                              lambda v: setattr(req.timing, "acqDelay_s", v))
        self.f_tt = self._row(left, 8, "Фронт, с", req.timing.tranTime_s,
                              lambda v: setattr(req.timing, "tranTime_s", v))
        self.f_n = self._row(left, 9, "Апертур", float(req.timing.count),
                             lambda v: setattr(req.timing, "count", max(1, int(round(v)))))
        self.f_tol = self._row(left, 10, "Допуск, %", req.tolerancePct,
                               lambda v: setattr(req, "tolerancePct", v))
        self.f_noise = self._row(left, 11, "Шум, А", req.noise_A,
                                 lambda v: setattr(req, "noise_A", v))
        self.tau_label = ttk.Label(left, text="", foreground=COLOR_INFO)
        self.tau_label.grid(row=12, column=0, columnspan=2, sticky="w", pady=(4, 0))

        btns = ttk.Frame(left)
        btns.grid(row=13, column=0, columnspan=2, sticky="w", pady=6)
        ttk.Button(btns, text="Выполнить проверку", command=self._run).pack(side="left",
                                                                            padx=(0, 6))
        ttk.Button(btns, text="Пресет «Начало пропущено» (acqDelay = 5·фронт + интервал)",
                   command=self._preset_missed_start).pack(side="left")
        wrap_label(left, text=(
            "До DUT: опыт на известных C и RC обязателен (§6). Python/VISA-цикл не "
            "гарантирует микросекундную синхронизацию — окна задаёт триггерная модель прибора."),
            foreground=COLOR_INFO).grid(
            row=14, column=0, columnspan=2, sticky="ew", pady=(6, 0))

        self.res_verdict = ttk.Label(right, text="— проверка не выполнялась —",
                                     foreground=COLOR_INFO, font=("", 10, "bold"))
        self.res_verdict.pack(anchor="w")
        self.res_stats = ttk.Label(right, text="", justify="left", font=FONT_MONO)
        self.res_stats.pack(anchor="w", pady=4)
        self.checks_table = DataTable(right, [
            ("label", "Проверка", 250, "w"),
            ("value", "Значение", 160, "w"),
            ("ok", "Итог", 90, "w"),
        ], max_height=8)
        self.checks_table.frame.pack(fill="x", pady=(4, 0))
        self.ap_table = DataTable(right, [
            ("j", "j", 40, "e"),
            ("a", "a_s, с", 100, "e"),
            ("b", "b_s, с", 100, "e"),
            ("i", "Ī_j, А", 130, "e"),
            ("u", "u_i, А", 120, "e"),
            ("st", "статус", 70, "w"),
        ], max_height=10)
        self.ap_table.frame.pack(fill="x", pady=(6, 0))
        self._refresh_tau()

    def _row(self, parent, row, label, value, setter):
        f = EngField(parent, label, "", width=12)

        def on_change():
            v = f.get()
            if v is not None:
                setter(v)
                self._refresh_tau()

        from tkinter import ttk
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=2)
        f.frame.grid(row=row, column=1, sticky="w", pady=2)
        f.set(value)
        f.on_change = on_change
        return f

    def _refresh_tau(self) -> None:
        if not hasattr(self, "tau_label"):
            return
        req = self.state.verification_request
        if req.refType == "rc" and req.rRef_ohm > 0:
            self.tau_label.configure(
                text=f"τ = R·C = {format_seconds(req.rRef_ohm * req.cRef_F)}")
        else:
            self.tau_label.configure(text="τ = 0 (идеальный конденсатор)")

    def _preset_missed_start(self) -> None:
        req = self.state.verification_request
        req.timing.acqDelay_s = 5 * req.timing.tranTime_s + req.timing.interval_s
        self.f_ta.set(req.timing.acqDelay_s)
        self.app.status("Пресет «Начало пропущено» загружен: первый импульс пройдёт "
                        "до первой апертуры (§6)", "warn")

    def _run(self) -> None:
        try:
            res = execute_verification(self.state.verification_request)
        except ValueError as e:
            self.app.status(f"Верификация: {e}", "fail")
            return
        self.state.verification = res
        mark = "ПРОЙДЕНА" if res.pass_ else "НЕ ПРОЙДЕНА"
        self.res_verdict.configure(
            text=f"{mark}: заряд восстановлен с ошибкой {res.errorRelPct:+.3f} % "
                 f"(допуск ±{res.tolerancePct:g} %)",
            foreground=COLOR_OK if res.pass_ else COLOR_FAIL)
        self.res_stats.configure(text=(
            f"Q_ожид = C·ΔV        = {format_coulombs(res.qExpected_C)}\n"
            f"Q_восст = Σ Ī_j·Δt_j = {format_coulombs(res.qRecovered_C)}\n"
            f"истинное в окнах     = {format_coulombs(res.qRegisteredTrue_C)}\n"
            f"истинное в пропусках = {format_coulombs(res.qInGaps_C)}"))
        rows = []
        tags = []
        for ch in res.checks:
            rows.append((ch.label, ch.value + (f"  ({ch.note})" if ch.note else ""),
                         "—" if ch.ok is None else ("OK" if ch.ok else "ОШИБКА")))
            tags.append(None if ch.ok is None else ("ok" if ch.ok else "fail"))
        self.checks_table.set_rows(rows, tags)
        self.ap_table.set_rows(
            [(ap.j, f"{ap.a_s:.6g}", f"{ap.b_s:.6g}", format_sci(ap.i_avg_A),
              format_sci(ap.u_i_A), ap.status) for ap in res.apertures])
        self.app.status(f"Верификация {mark} ({res.errorRelPct:+.1f} %)",
                        "ok" if res.pass_ else "fail")

    def refresh(self) -> None:
        if self.state.verification is not None:
            res = self.state.verification
            mark = "ПРОЙДЕНА" if res.pass_ else "НЕ ПРОЙДЕНА"
            self.res_verdict.configure(
                text=f"{mark}: ошибка {res.errorRelPct:+.3f} % (допуск ±{res.tolerancePct:g} %)",
                foreground=COLOR_OK if res.pass_ else COLOR_FAIL)

# ============================== Приборы и тип измерения (v1.6.0) =====================
# Панель секции «Измерение (§7)»: конфигурации VISA ОБОИХ приборов — РЯДОМ
# (слева B2910BL, справа Е7-12), тип измерения задаётся ЗДЕСЬ ЖЕ. Прежде
# кнопка «Подключить» была одна (SMU), а конфигурация подключения Е7-12
# (СОБСТВЕННЫЙ VISA-ресурс UsbGpib V2 + КОП-адрес) пряталась в паспорте
# ВЧ-опции без кнопки вовсе — «находится в неожиданном месте».


class InstrumentsPanel:
    """Панель «Приборы и тип измерения» (v1.6.0) — 4 разновидности на двух
    приборах, обе конфигурации VISA — РЯДОМ, подключение каждого прибора —
    своей кнопкой.

    Типы измерения — СТРОКИ ТАБЛИЦЫ MEASUREMENT_TYPE_TABLE (радиокнопки в
    порядке таблицы): квазистатическая (B2910BL; Е7-12 ОБЕСТОЧЕН вручную),
    квазистатическая с ВЧ (нойзшейпинг 1 МГц — оба прибора), ВЧ без
    смещения (только Е7-12, 0 В), ВЧ со смещением (рампа B2910BL + Е7-12).

    1 МГц — НЕОТКЛЮЧАЕМЫЙ АППАРАТНЫЙ ГЕНЕРАТОР Е7-12: программного
    выключения несущей не существует; «отключить 1 МГц» = снять питание
    Е7-12 (сетевым выключателем, руками). Панель это и показывает: тип
    без Е7-12 помечает прибор «не участвует (обесточен вручную)», типы с
    Е7-12 — «требуется (под питанием)».

    Слева — B2910BL (SMU): режим офлайн/прибор, VISA-ресурс,
    «Подключить»/«Отключить» (сессия state.visa). Справа — Е7-12:
    самостоятельный автономный прибор с цифровым портом управления КОП
    (не карта, не модуль, не опция SMU), несущая 1 МГц, режим CG,
    СОБСТВЕННЫЙ VISA-ресурс UsbGpib V2 (НЕ ресурс SMU), КОП-адрес 1..30,
    «Подключить»/«Отключить» (сессия state.e712_driver, отдельная
    VISA-сессия) и «Тест ЗАП» — одно усреднённое измерение CG (проверка
    связи: Cp‖Gp живым прибором)."""

    def __init__(self, parent, app, on_type_change=None):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        self.state = app.state
        self.on_type_change = on_type_change

        # --- Тип измерения: 4 радиокнопки из ТАБЛИЦЫ (порядок = порядок строк) ---
        type_panel = ttk.LabelFrame(
            parent, text="Тип измерения — 4 разновидности на двух приборах "
                         "(задаётся здесь, рядом с конфигурациями VISA)", padding=8)
        type_panel.pack(fill="x")
        row = ttk.Frame(type_panel)
        row.pack(fill="x")
        self.type_var = tk.StringVar(value=self.state.mtype)
        self.type_buttons: Dict[str, object] = {}
        for key, rule in MEASUREMENT_TYPE_TABLE.items():
            rb = ttk.Radiobutton(
                row, text=f"{rule.label}  [{rule.short}]", value=key,
                variable=self.type_var, command=self._type_selected)
            rb.pack(side="left", padx=(0, 10))
            self.type_buttons[key] = rb
        self.type_note = wrap_label(type_panel, text="", foreground=COLOR_INFO)
        self.type_note.pack(fill="x", pady=(2, 0))

        # --- Конфигурации VISA обоих приборов — РЯДОМ ---
        panels = ttk.Frame(parent)
        panels.pack(fill="x", pady=(6, 0))
        panels.columnconfigure(0, weight=1, uniform="instr")
        panels.columnconfigure(1, weight=1, uniform="instr")

        # Панель слева: B2910BL (SMU).
        smu_panel = ttk.LabelFrame(
            panels, text="B2910BL — SMU (квазистатический источник-измеритель)",
            padding=8)
        smu_panel.grid(row=0, column=0, sticky="new", padx=(0, 6))
        self.mode_var = tk.StringVar(value="offline")
        mode_row = ttk.Frame(smu_panel)
        mode_row.pack(fill="x")
        ttk.Radiobutton(mode_row, text="Офлайн (модель DUT)",
                        value="offline", variable=self.mode_var,
                        command=self._mode_changed).pack(side="left")
        ttk.Radiobutton(mode_row, text="Прибор (PyVISA)",
                        value="hw", variable=self.mode_var,
                        command=self._mode_changed).pack(side="left", padx=(8, 0))
        res_row = ttk.Frame(smu_panel)
        res_row.pack(fill="x", pady=(4, 0))
        ttk.Label(res_row, text="VISA-ресурс:").pack(side="left")
        self.res_var = tk.StringVar(value=self.state.smu_visa_resource)
        ttk.Entry(res_row, textvariable=self.res_var, width=20).pack(side="left", padx=4)
        ttk.Button(res_row, text="Подключить",
                   command=self.smu_connect).pack(side="left", padx=2)
        ttk.Button(res_row, text="Отключить",
                   command=self.smu_disconnect).pack(side="left", padx=2)
        self.idn_label = wrap_label(smu_panel, text="не подключён", foreground=COLOR_WARN)
        self.idn_label.pack(fill="x")
        self.smu_need_label = wrap_label(smu_panel, text="", foreground=COLOR_INFO)
        self.smu_need_label.pack(fill="x")

        # Панель справа: Е7-12 — самостоятельный автономный прибор с портом
        # управления КОП (RLC, 1 МГц) — СОБСТВЕННЫЙ VISA-ресурс.
        e712_panel = ttk.LabelFrame(
            panels, text="Е7-12 — автономный RLC-метр (порт КОП; несущая 1 МГц, "
                         "режим CG)", padding=8)
        e712_panel.grid(row=0, column=1, sticky="new", padx=(6, 0))
        evisa_row = ttk.Frame(e712_panel)
        evisa_row.pack(fill="x")
        ttk.Label(evisa_row, text="VISA-ресурс (собств., UsbGpib V2):").pack(side="left")
        self.e712_res_var = tk.StringVar(value=self.state.e712.visaResource)
        ttk.Entry(evisa_row, textvariable=self.e712_res_var, width=20).pack(
            side="left", padx=4)
        addr_row = ttk.Frame(e712_panel)
        addr_row.pack(fill="x", pady=(4, 0))
        ttk.Label(addr_row, text="КОП-адрес (1..30):").pack(side="left")
        self.e712_addr_var = tk.StringVar(value=str(self.state.e712.gpibAddr))
        self.e712_addr_entry = ttk.Entry(addr_row, textvariable=self.e712_addr_var,
                                         width=6, font=FONT_MONO)
        self.e712_addr_entry.pack(side="left", padx=4)
        ttk.Label(addr_row, text="пусто VISA = автопоиск (VID 03EB, PID 2065)",
                  foreground=COLOR_INFO).pack(side="left", padx=(6, 0))
        btn_row = ttk.Frame(e712_panel)
        btn_row.pack(fill="x", pady=(4, 0))
        ttk.Button(btn_row, text="Подключить",
                   command=self.e712_connect).pack(side="left", padx=2)
        ttk.Button(btn_row, text="Отключить",
                   command=self.e712_disconnect).pack(side="left", padx=2)
        ttk.Button(btn_row, text="Тест ЗАП (одно измерение CG)",
                   command=self.e712_test).pack(side="left", padx=2)
        self.e712_status = wrap_label(e712_panel, text="не подключён", foreground=COLOR_WARN)
        self.e712_status.pack(fill="x")
        self.e712_need_label = wrap_label(e712_panel, text="", foreground=COLOR_INFO)
        self.e712_need_label.pack(fill="x")
        wrap_label(e712_panel, text=(
            "1 МГц — неотключаемый аппаратный генератор: программного "
            "выключения НЕТ; «отключить 1 МГц» = снять питание Е7-12 "
            "(сетевым выключателем, вручную). Смещение от Е7-12 не "
            "используется никогда (байты 0x4_/0x5_/0x6_/0x7_ запрещены); "
            "смещение подаёт B2910BL через штатный вход (20 кОм, DC-ветвь)."),
            foreground=COLOR_TRUE).pack(fill="x", pady=(3, 0))
        # Запись в паспорт (state) при изменении полей — панель ЕДИНСТВЕННЫЙ
        # редактор адресации Е7-12 (VISA + КОП-адрес; collect читает из state).
        self.e712_res_var.trace_add("write", lambda *_: self._store_e712_addr())
        self.e712_addr_var.trace_add("write", lambda *_: self._store_e712_addr())
        self.refresh_need_labels()

    # ------------------------------ тип измерения ------------------------------

    def current_rule(self) -> MeasurementTypeRule:
        """Правило выбранного типа — из ТАБЛИЦЫ (ключ обязан быть в таблице)."""
        return MEASUREMENT_TYPE_TABLE.get(self.type_var.get(),
                                          MEASUREMENT_TYPE_TABLE["qs"])

    def _type_selected(self) -> None:
        self.state.mtype = self.current_rule().key
        self.refresh_need_labels()
        if self.on_type_change is not None:
            self.on_type_change()

    def refresh_need_labels(self) -> None:
        """Индикаторы «требуется/не участвует» — по правилу строки таблицы."""
        rule = self.current_rule()
        self.type_note.configure(text=rule.note)
        if rule.smu:
            self.smu_need_label.configure(
                text=f"Требуется для типа «{rule.label}»: QS-ток и/или развёртка "
                     f"смещения (данные B2910BL).", foreground=COLOR_OK)
        else:
            self.smu_need_label.configure(
                text="Не участвует в выбранном типе: смещение не подаётся, "
                     "DUT покоится при 0 В (только Е7-12).", foreground=COLOR_INFO)
        if rule.e712:
            self.e712_need_label.configure(
                text=f"Требуется для типа «{rule.label}»: прибор под питанием — "
                     f"несущая 1 МГц есть всегда.", foreground=COLOR_OK)
        else:
            self.e712_need_label.configure(
                text="Не участвует в выбранном типе: Е7-12 ОБЕСТОЧЬ вручную "
                     "(выключить питание = выключить 1 МГц; иного пути нет).",
                foreground=COLOR_INFO)

    # ------------------------------ SMU (B2910BL) ------------------------------

    def _mode_changed(self) -> None:
        if self.mode_var.get() == "hw" and not self.state.visa.connected:
            self.app.status("Режим прибора: нажмите «Подключить» (B2910BL) "
                            "и проверьте *IDN?", "warn")
        self.app.refresh_footer()

    def smu_connect(self) -> None:
        visa = self.state.visa
        if visa.connected:
            return
        visa.resource = self.res_var.get().strip()
        try:
            idn = visa.connect()
            self.state.smu_visa_resource = visa.resource
            self.idn_label.configure(text=idn, foreground=COLOR_OK)
            self.app.status(f"B2910BL подключён: {idn}", "ok")
        except InstrumentError as e:
            self.idn_label.configure(text="ошибка подключения", foreground=COLOR_FAIL)
            self.app.status(str(e), "fail")

    def smu_disconnect(self) -> None:
        self.state.visa.close()
        self.idn_label.configure(text="не подключён", foreground=COLOR_WARN)
        self.app.status("B2910BL отключён", "info")

    # ------------------------------ Е7-12 (RLC, 1 МГц) -------------------------

    def _store_e712_addr(self) -> None:
        """Адресация Е7-12 → state.e712 (панель — единственный редактор).
        Некорректный КОП-адрес не пишется: его поймает validate_e712
        (таблица валидации, область e712) при следующем запуске."""
        res = (self.e712_res_var.get() or "").strip()
        self.state.e712.visaResource = res
        raw = self.e712_addr_var.get().strip()
        try:
            addr = int(raw)
        except ValueError:
            return
        if 1 <= addr <= 30:
            self.state.e712.gpibAddr = addr

    def _collect_e712_for_connect(self) -> E712Config:
        """Паспорт Е7-12 для подключения: state.e712 + адресация с панели.
        Бросает ValueError при некорректном КОП-адресе (таблица валидации
        доделает остальное при запуске опыта)."""
        self._store_e712_addr()
        cfg = replace(self.state.e712)
        raw = self.e712_addr_var.get().strip()
        try:
            addr = int(raw)
        except ValueError as e:
            raise ValueError(f"КОП-адрес Е7-12 — целое 1..30, получено «{raw}»") from e
        if not (1 <= addr <= 30):
            raise ValueError(f"КОП-адрес Е7-12 вне 1..30: {addr}")
        cfg.gpibAddr = addr
        cfg.visaResource = (self.e712_res_var.get() or "").strip()
        return cfg

    def e712_connect(self) -> None:
        driver = self.state.e712_driver
        if driver is not None and driver.connected:
            return
        try:
            cfg = self._collect_e712_for_connect()
        except ValueError as e:
            self.e712_status.configure(text=str(e), foreground=COLOR_FAIL)
            self.app.status(str(e), "fail")
            return
        driver = E712Driver(cfg)
        try:
            self.app.status("Е7-12: открываю VISA-сессию (UsbGpib V2: !addr, "
                            "!autoid off, СБУ, CG)…", "info")
            resource = driver.connect()
            self.state.e712_driver = driver
            self.e712_status.configure(
                text=f"подключён: {resource}", foreground=COLOR_OK)
            self.app.status(f"Е7-12 подключён (собственная VISA-сессия): "
                            f"{resource}; режим CG задан", "ok")
        except InstrumentError as e:
            driver.close()
            self.e712_status.configure(text="ошибка подключения", foreground=COLOR_FAIL)
            self.app.status(f"Е7-12: {e}", "fail")

    def e712_disconnect(self) -> None:
        driver = self.state.e712_driver
        if driver is not None:
            driver.close()
        self.state.e712_driver = None
        self.e712_status.configure(text="не подключён", foreground=COLOR_WARN)
        self.app.status("Е7-12 отключён (VISA-сессия закрыта); 1 МГц прекращается "
                        "только снятием питания прибора (вручную)", "info")

    def e712_test(self) -> None:
        """Тест ЗАП: одно усреднённое измерение CG живым прибором (Cp‖Gp).
        Проверка связи «подключил — вижу показание», до всякого опыта."""
        driver = self.state.e712_driver
        if driver is None or not driver.connected:
            self.e712_status.configure(
                text="сначала «Подключить» (Е7-12)", foreground=COLOR_WARN)
            self.app.status("Тест ЗАП: Е7-12 не подключён", "warn")
            return
        try:
            self.app.status("Тест ЗАП: измерение CG (усреднение)…", "info")
            c_p, g_p = driver.measure_averaged()
            self.e712_status.configure(
                text=f"ЗАП: Cp = {format_farads(c_p)}, Gp = {format_sci(g_p, 3)} См",
                foreground=COLOR_OK)
            self.app.status(f"Тест ЗАП (Е7-12, CG, 1 МГц): Cp = {format_farads(c_p)}, "
                            f"Gp = {format_sci(g_p, 3)} См", "ok")
        except InstrumentError as e:
            self.e712_status.configure(text="ЗАП не удался", foreground=COLOR_FAIL)
            self.app.status(f"Тест ЗАП: {e}", "fail")
        except Exception as e:  # noqa: BLE001 — ошибка прибора не должна ронять GUI
            self.e712_status.configure(text="ЗАП не удался", foreground=COLOR_FAIL)
            self.app.status(f"Тест ЗАП: {type(e).__name__}: {e}", "fail")

    def refresh(self) -> None:
        self.refresh_need_labels()


# ============================== ВЧ опция (Е7-12): секция вкладки «Измерение (§7)» ==============================


class HfSection:
    """ВЧ опция (Е7-12, 1 МГц, CG) — секция вкладки «Измерение (§7)».

    Все типы с Е7-12 (v1.6.0: qs_hf / hf_zero / hf_bias — таблица типов
    MEASUREMENT_TYPE_TABLE): запуск — общей кнопкой «Измерение»; здесь —
    паспорт Е7-12 (БЕЗ адресации: VISA-ресурс и КОП-адрес — панель
    «Приборы и тип измерения», рядом с конфигурацией B2910BL), совместные
    кривые, записи и экспорт.

    Смещение от Е7-12 НИКОГДА не используется; смещение подаёт B2910BL через
    штатный вход Е7-12 (20 кОм в DC-ветви). Кривые C_sec и Cp показываются
    вместе, но НЕ приравниваются (§9)."""

    def __init__(self, app):
        self.app = app
        self.state = app.state
        self.settings_frame = None   # создаётся в build_settings()
        self.results_frame = None    # создаётся в build_results()

    # ------------------------------ сборка UI ------------------------------

    def build_settings(self, parent):
        """Паспорт Е7-12 (режим CG) и диагностика (видимость управляется
        таблицей типов: секция видна для типов с e712=True)."""
        import tkinter as tk
        from tkinter import ttk
        self.settings_frame = ttk.Frame(parent)

        head = wrap_label(self.settings_frame, text=(
            "Типы с Е7-12 (таблица типов измерения): QS+HF — B2910BL задаёт "
            "ступенчатое смещение и измеряет QS-ток апертурами (протокол B), "
            "Е7-12 — проводимость на несущей 1 МГц (нойзшейпинг); ВЧ без "
            "смещения — одиночная точка при 0 В; ВЧ со смещением — рампу ведёт "
            "B2910BL, Е7-12 измеряет Cp‖Gp на каждом плато (QS-ток не измеряется). "
            "СМЕЩЕНИЕ ОТ Е7-12 НИКОГДА НЕ ИСПОЛЬЗУЕТСЯ — смещение подаёт B2910BL "
            "через штатный вход Е7-12 (20 кОм в DC-ветви, не в тракте 1 МГц). "
            "Коррекция электрической длины фикстуры — штатная в Е7-12 (§10). "
            "ПОДКЛЮЧЕНИЕ (СОБСТВЕННЫЙ VISA-ресурс UsbGpib V2 + КОП-адрес) — на "
            "панели «Приборы и тип измерения», РЯДОМ с конфигурацией B2910BL."),
            foreground=COLOR_INFO)
        head.pack(fill="x", pady=(0, 6))

        # --- Паспорт Е7-12: режим CG (адресация — на панели приборов) ---
        passp = ttk.LabelFrame(self.settings_frame, text="Паспорт Е7-12 (режим CG; "
                                           "табл. 5/6 ТО 2.724.011)", padding=8)
        passp.pack(fill="x")
        pf = ttk.Frame(passp)
        pf.pack(fill="x")
        ttk.Label(pf, text="Уровень сигнала").grid(row=0, column=2, sticky="w", padx=(12, 2))
        self.level_var = tk.StringVar(value="x0.1")
        ttk.Combobox(pf, textvariable=self.level_var, width=8, state="readonly",
                     values=["x0.1 (0.1 В)", "x1 (1.0 В)"]).grid(row=0, column=3, sticky="w")
        ttk.Label(pf, text="Предел").grid(row=0, column=4, sticky="w", padx=(12, 2))
        self.range_var = tk.StringVar(value="AUTO")
        ttk.Combobox(pf, textvariable=self.range_var, width=6, state="readonly",
                     values=["AUTO", "1", "2", "3", "4", "5"]).grid(row=0, column=5, sticky="w")
        self.f_avg = self._row(pf, 1, 0, "Усреднение (ЗАП на плато)", "", width=6)
        self.f_avg.set(1)
        self.f_cycle = self._row(pf, 1, 2, "Время цикла (паспорт 0.15…0.5)", "с")
        self.f_cycle.set(0.3)
        self.f_tbound = self._row(pf, 2, 0, "Граница синхронизации", "с")
        self.f_tbound.set(0.05)
        self.f_vac = self._row(pf, 2, 2, "Vac на DUT (СКЗ)", "В")
        self.f_vac.set(0.1)
        self.f_rb = self._row(pf, 3, 0, "R DC-ветви штатного входа", "Ом")
        self.f_rb.set(20000.0)
        self.f_uc = self._row(pf, 3, 2, "u(Cp)/Cp — шум (офлайн)", "")
        self.f_uc.set(1e-4)
        self.f_ug = self._row(pf, 4, 0, "u(Gp) — шум (офлайн)", "См")
        self.f_ug.set(1e-10)
        for f in (self.f_avg, self.f_cycle, self.f_tbound,
                  self.f_vac, self.f_rb, self.f_uc, self.f_ug):
            f.on_change = self._refresh_diagnostics
        for var in (self.level_var, self.range_var):
            var.trace_add("write", lambda *_: self._refresh_diagnostics())
        self.diag_label = wrap_label(passp, text="", font=FONT_MONO,
                                     foreground=COLOR_TRUE)
        self.diag_label.pack(fill="x", pady=(6, 0))

    def build_results(self, parent):
        """Совместные кривые, записи и экспорт (видимость управляется вкладкой «Измерение»)."""
        from tkinter import ttk
        self.results_frame = ttk.Frame(parent)

        # --- Совместные кривые ---
        curves = ttk.LabelFrame(self.results_frame, text="ВЧ C-V (Е7-12): QS C-V и HF C-V — вместе "
                                            "(НЕ приравниваются, METHOD §9)", padding=6)
        curves.pack(fill="both", expand=True)
        sel = ttk.Frame(curves)
        sel.pack(fill="x", pady=(0, 2))
        ttk.Label(sel, text="Прогон:").pack(side="left")
        self.run_selector = ttk.Combobox(sel, width=28, state="readonly",
                                         values=[])
        self.run_selector.pack(side="left", padx=4)
        self.run_selector.bind("<<ComboboxSelected>>", lambda e: self._show_run())
        self.plot = InteractivePlotCanvas(curves, x_label="V_DUT, В", y_label="C, Ф",
                               height=230)
        self.plot.wrap.pack(fill="both", expand=True)
        wrap_label(curves, text=(
            "C_sec — секущая Q-V в середине интервала (V_mid); Cp — параллельный эквивалент "
            "на 1 МГц на плато (V_after). Разность кривых — не заряд ловушек без модели "
            "соответствующей физической задачи (§9). Gp — активная составляющая (1 МГц)."),
            foreground=COLOR_TRUE).pack(fill="x")
        self.gplot = InteractivePlotCanvas(curves, x_label="V_DUT, В", y_label="Gp, См",
                                height=150)
        self.gplot.wrap.pack(fill="both", expand=True)

        # --- Совместные записи ---
        recs = ttk.LabelFrame(self.results_frame, text="Совместные записи QS+HF (§9): связь по "
                                          "run/direction/step", padding=6)
        recs.pack(fill="both", expand=True)
        self.table = DataTable(recs, [
            ("step", "Шаг", 44, "e"),
            ("dir", "Напр.", 70, "w"),
            ("vs", "V_S до→после, В", 150, "e"),
            ("vd", "V_DUT до→после, В", 160, "e"),
            ("ib", "I_bias, А", 90, "e"),
            ("csec", "C_sec, Ф", 95, "e"),
            ("cp", "Cp (1 МГц), Ф", 100, "e"),
            ("gp", "Gp, См", 90, "e"),
            ("ddc", "Δ DC, В", 80, "e"),
            ("plat", "Плато", 90, "center"),
        ], max_height=10)
        self.table.frame.pack(fill="both", expand=True)

        # --- Экспорт ---
        exp = ttk.LabelFrame(self.results_frame, text="Экспорт ВЧ-опции (форматы qscv_final.py, METHOD §11)",
                             padding=8)
        exp.pack(fill="x")
        for text, cmd in (
                ("hf.csv (Е7-12, §11)", self._export_hf),
                ("acquisition.csv (+ derive-voltage)", self._export_acq),
                ("joint_records.csv (§9)", self._export_joint),
                ("КОП-журнал Е7-12", self._export_kop)):
            ttk.Button(exp, text=text, command=cmd).pack(side="left", padx=4)
        self._refresh_diagnostics()

    # ------------------------------ вспомогательное ------------------------------

    def _row(self, master, row, col, label, unit, width=12):
        from tkinter import ttk
        frame = ttk.Frame(master)
        frame.grid(row=row, column=col, columnspan=2, sticky="w", padx=(0, 12), pady=2)
        ttk.Label(frame, text=label).pack(side="left")
        f = EngField(frame, label, unit, width=width)
        f.entry.pack(side="left", padx=4)
        return f

    def collect_e712(self) -> E712Config:
        """Собирает E712Config: режим CG — из полей паспорта здесь, АДРЕСАЦИЯ
        (СОБСТВЕННЫЙ VISA-ресурс + КОП-адрес) — из state, куда её пишет панель
        «Приборы и тип измерения» (единственный редактор адресации, v1.6.0).
        Бросает ValueError при некорректном вводе."""
        avg = self.f_avg.get()
        cycle = self.f_cycle.get()
        tbound = self.f_tbound.get()
        vac = self.f_vac.get()
        rb = self.f_rb.get()
        uc = self.f_uc.get()
        ug = self.f_ug.get()
        vals = [avg, cycle, tbound, vac, rb, uc, ug]
        if any(v is None for v in vals):
            raise ValueError("Заполните все поля паспорта Е7-12 корректно")
        level = "x0.1" if self.level_var.get().startswith("x0.1") else "x1"
        rng = self.range_var.get()
        rng_val: object = rng if rng == "AUTO" else int(rng)
        return E712Config(
            gpibAddr=self.state.e712.gpibAddr,
            visaResource=(self.state.e712.visaResource or "").strip(),
            level=level, range=rng_val,
            averages=int(avg),
            cycleTime_s=float(cycle), timeBoundS_s=float(tbound), vacRms_V=float(vac),
            rBias_ohm=float(rb), uC_rel=float(uc), uGAbs_S=float(ug))

    def _refresh_diagnostics(self) -> None:
        """τ=R·C и подавление 1 МГц апертурой (METHOD §5, §8)."""
        try:
            dut = self.state.current_dut()
            rb = self.f_rb.get() or 0.0
            c_tot = dut.c0_F + sum(br.c_F for br in dut.branches)
            tau_rc = rb * c_tot
            aperture = aperture_from_config(self.state.config)
            supp = aperture_suppression(aperture)
            self.diag_label.configure(text=(
                f"τ = R·C ≈ {format_seconds(tau_rc)} (оценка RC заряда через DC-ветвь, §5; "
                f"не гарантирует полного измерения перехода)\n"
                f"Подавление 1 МГц апертурой |sin(πfT)/(πfT)| ≈ {supp:.3e} "
                f"(T = {format_seconds(aperture)}, §8)\n"
                f"Предел системы 200 В (§12): Е7-12 + источник + кабели + оснастка + DUT"))
        except Exception:  # noqa: BLE001 — диагностика не должна ломать UI
            self.diag_label.configure(text="")

    # ------------------------------ результаты опыта ------------------------------

    def show_runs(self, runs: List[RunResult]) -> None:
        """Обновляет селектор прогонов и совместные кривые после запуска
        (вызывается вкладкой «Измерение» по завершении любого ВЧ-типа
        из таблицы: qs_hf / hf_zero / hf_bias)."""
        hf_runs = [r for r in runs if r.hfCurve]
        if not hf_runs:
            self.run_selector.configure(values=[])
            self.plot.clear()
            self.gplot.clear()
            self.plot.render()
            self.gplot.render()
            return
        self.run_selector.configure(values=[r.label for r in hf_runs])
        self.run_selector.current(0)
        self._show_run()

    def _current_hf_run(self) -> Optional[RunResult]:
        labels = [r.label for r in self.state.runs if r.hfCurve]
        if not labels:
            return None
        idx = max(0, self.run_selector.current())
        hf_runs = [r for r in self.state.runs if r.hfCurve]
        return hf_runs[min(idx, len(hf_runs) - 1)]

    def _show_run(self) -> None:
        run = self._current_hf_run()
        if run is None:
            return
        rows: List[Tuple] = []
        tags: List[str] = []
        for st in run.steps:
            if not st.hf:
                continue
            c_mean = sum(r.cP_F for r in st.hf) / len(st.hf)
            g_mean = sum(r.g_S for r in st.hf) / len(st.hf)
            all_inside = all(r.insidePlateau for r in st.hf)
            rows.append((
                st.step, direction_short(st.direction),
                f"{st.vSourceBefore_V if st.vSourceBefore_V is not None else st.vBefore_V:.4g}"
                f"→{st.vSourceAfter_V if st.vSourceAfter_V is not None else st.vAfter_V:.4g}",
                f"{st.vBefore_V:.5g}→{st.vAfter_V:.5g}",
                format_sci(st.iBiasAfter_A or 0.0, 2),
                format_farads(st.cSec_F), format_farads(c_mean),
                format_sci(g_mean, 2), format_sci(st.hf[0].vdcDiff_V, 2),
                "на плато" if all_inside else "ВНЕ ПЛАТО",
            ))
            flags = set(st.flags)
            tags.append("fail" if not all_inside or "HF_DC_MISMATCH" in flags
                        else ("warn" if flags - {"HF_NOT_ON_PLATEAU", "HF_DC_MISMATCH",
                                                 "RC_INITIAL_GAP_SIGNIFICANT",
                                                 "HF_ONLY_STEP", "HF_ZERO_BIAS"} else "ok"))
        self.table.set_rows(rows, tags)
        # Совместные кривые: C_sec (середины, только QS-типы) + Cp (плато) + Gp.
        # Направления — те, что ЕСТЬ В ДАННЫХ (v1.6.0: «hold» точки hf_zero вне
        # DIRECTION_TABLE — своя серия); цвета/подписи — ДАННЫЕ таблицы
        # DIRECTION_TABLE (v1.5.0), незнакомое направление — direction_short.
        dirs: List[str] = []
        for p in list(run.cvCurve) + list(run.hfCurve):
            if p.direction not in dirs:
                dirs.append(p.direction)
        self.plot.clear()
        for d in dirs:
            rule = DIRECTION_TABLE.get(d)
            short = rule.short if rule else direction_short(d)
            color = rule.colorHf if rule else COLOR_TRUE
            pts = [(p.vMid_V, p.cSec_F) for p in run.cvCurve
                   if p.direction == d]
            if pts:
                self.plot.add_series(f"C_sec ({short})",
                                     [p[0] for p in pts], [p[1] for p in pts],
                                     color=color, style="line")
            hpts = [(p.vdc_V, p.cP_F) for p in run.hfCurve
                    if p.direction == d]
            self.plot.add_series(f"Cp 1 МГц ({short})",
                                 [p[0] for p in hpts], [p[1] for p in hpts],
                                 color="#7C3AED", style="scatter")
        self.gplot.clear()
        for d in dirs:
            rule = DIRECTION_TABLE.get(d)
            short = rule.short if rule else direction_short(d)
            hpts = [(p.vdc_V, p.g_S) for p in run.hfCurve
                    if p.direction == d]
            self.gplot.add_series(f"Gp ({short})",
                                  [p[0] for p in hpts], [p[1] for p in hpts],
                                  color="#7C3AED", style="bar")
        self.plot.render()
        self.gplot.render()

    # ------------------------------ экспорт ------------------------------

    def _save_dialog(self, default_name: str, ext: str) -> Optional[Path]:
        from tkinter import filedialog
        fname = filedialog.asksaveasfilename(
            defaultextension=ext, initialfile=default_name,
            filetypes=[(ext.upper().lstrip("."), f"*{ext}"), ("Все файлы", "*.*")])
        return Path(fname) if fname else None

    def _export_hf(self) -> None:
        run = self._current_hf_run()
        if run is None:
            from tkinter import messagebox
            messagebox.showinfo("QSCV+HF", "Сначала выполните совмещённый опыт")
            return
        path = self._save_dialog("hf.csv", ".csv")
        if path:
            path.write_text(hf_csv(run), encoding="utf-8")
            self.app.status(f"hf.csv записан: {path}", "ok")

    def _export_acq(self) -> None:
        run = self._current_hf_run()
        if run is None:
            from tkinter import messagebox
            messagebox.showinfo("QSCV+HF", "Сначала выполните совмещённый опыт")
            return
        path = self._save_dialog("acquisition.csv", ".csv")
        if path:
            path.write_text(journal_csv(run, "qscv_final_hf"), encoding="utf-8")
            self.app.status(f"acquisition.csv записан: {path}", "ok")

    def _export_joint(self) -> None:
        run = self._current_hf_run()
        if run is None:
            from tkinter import messagebox
            messagebox.showinfo("QSCV+HF", "Сначала выполните совмещённый опыт")
            return
        path = self._save_dialog("joint_records.csv", ".csv")
        if path:
            path.write_text(joint_csv(run), encoding="utf-8")
            self.app.status(f"joint_records.csv записан: {path}", "ok")

    def _export_kop(self) -> None:
        try:
            e712 = self.collect_e712()
        except ValueError as e:
            from tkinter import messagebox
            messagebox.showerror("QSCV+HF", str(e))
            return
        run = self._current_hf_run()
        if run is None:
            from tkinter import messagebox
            messagebox.showinfo("QSCV+HF", "Сначала выполните совмещённый опыт")
            return
        steps = [(st.direction, st.step,
                  st.vSourceAfter_V if st.vSourceAfter_V is not None else st.vAfter_V,
                  e712.averages) for st in run.steps if st.hf]
        path = self._save_dialog("e712_kop.log", ".log")
        if path:
            path.write_text(e712_kop_log(e712, steps), encoding="utf-8")
            self.app.status(f"КОП-журнал Е7-12 записан: {path}", "ok")

    def refresh(self) -> None:
        self._refresh_diagnostics()
        self._show_run()


# ============================== Панели GUI: часть 2 ==============================
# Измерение (§7), Результаты (§8–12), SCPI, Анализ (порт qscv_final),
# Журнал (§13), Справочник (§2–3, §8–11, §14).

Q_E = 1.602e-19   # Кл
M_E = 9.109e-31   # кг


class MeasurementTab:
    """§7: запуск последовательности (офлайн или прибор), прогресс, воспроизведение."""

    def __init__(self, notebook, app):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        self.state = app.state
        outer = ttk.Frame(getattr(notebook, "content", notebook))
        notebook.add(outer, text=" Измерение (§7) ")
        self.notebook = notebook

        # --- Прокручиваемая область: контент выше окна при включённой ВЧ опции ---
        canvas = tk.Canvas(outer, highlightthickness=0, bg="#FAFAFA")
        vsb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        inner = ttk.Frame(canvas, padding=10)
        inner_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _inner_configure(_event) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _canvas_configure(event) -> None:
            canvas.itemconfigure(inner_id, width=event.width)

        def _mousewheel(event) -> None:
            first, last = canvas.yview()
            if first > 0.0 or last < 1.0:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        inner.bind("<Configure>", _inner_configure)
        canvas.bind("<Configure>", _canvas_configure)
        inner.bind("<Enter>", lambda _e: inner.bind_all("<MouseWheel>", _mousewheel))
        inner.bind("<Leave>", lambda _e: (inner.unbind_all("<MouseWheel>"),
                                           getattr(app, "doc", None) is not None and
                                           app.doc.install_wheel()))
        self.scroll_canvas = canvas

        # --- Приборы и тип измерения (v1.6.0): конфигурации VISA ОБОИХ
        #     приборов — РЯДОМ, тип задаётся ЗДЕСЬ (таблица типов) ---
        self.instruments = InstrumentsPanel(inner, app, on_type_change=self._type_changed)
        self.mode_var = self.instruments.mode_var       # режим SMU (офлайн/прибор)
        self.res_var = self.instruments.res_var         # VISA-ресурс B2910BL
        self.type_var = self.instruments.type_var       # тип измерения (таблица)

        # --- Паспорт Е7-12 (режим CG; видимость — по таблице типов) ---
        self.hf_section = HfSection(app)
        self.hf_settings_wrap = ttk.Frame(inner)
        self.hf_settings_wrap.pack(fill="x")
        self.hf_section.build_settings(self.hf_settings_wrap)

        # --- Сводка ---
        summ = ttk.LabelFrame(inner, text="Сводка паспорта программы", padding=8)
        summ.pack(fill="x", pady=6)
        self.summary_label = wrap_label(summ, text="", font=FONT_MONO)
        self.summary_label.pack(fill="x")

        # --- Управление ---
        run_frame = ttk.Frame(inner)
        run_frame.pack(fill="x", pady=4)
        self.run_button = ttk.Button(run_frame, text="▶ Выполнить последовательность",
                                     command=self._start)
        self.run_button.pack(side="left")
        self.stop_button = ttk.Button(run_frame, text="■ Стоп", command=self._stop,
                                      state="disabled")
        self.stop_button.pack(side="left", padx=6)
        self.progress = ttk.Progressbar(run_frame, length=320, mode="determinate")
        self.progress.pack(side="left", padx=8)
        self.progress_label = ttk.Label(run_frame, text="")
        self.progress_label.pack(side="left")
        ttk.Button(run_frame, text="Открыть результаты →",
                   command=lambda: self.app.select_tab("results")).pack(side="right")

        # --- Живой вид шага ---
        step_card = ttk.LabelFrame(inner, text="Шаг (воспроизведение)", padding=8)
        step_card.pack(fill="both", expand=True, pady=6)
        self.step_info = ttk.Label(step_card, text="— прогон не выполнялся —",
                                   justify="left", font=FONT_MONO)
        self.step_info.pack(anchor="w")
        self.step_plot = PlotCanvas(step_card, x_label="t от триггера, с",
                                    y_label="Ī_j − L_j, А", height=220)
        self.step_plot.frame.pack(fill="both", expand=True, pady=4)
        pb = ttk.Frame(step_card)
        pb.pack(fill="x")
        self.play_button = ttk.Button(pb, text="▶ Проиграть", command=self._toggle_play,
                                      state="disabled")
        self.play_button.pack(side="left")
        self.speed_var = tk.StringVar(value="×4")
        ttk.Combobox(pb, textvariable=self.speed_var, values=["×1", "×4", "×16"],
                     state="readonly", width=5).pack(side="left", padx=6)
        self.slider_var = tk.IntVar(value=0)
        self.slider = ttk.Scale(pb, from_=0, to=1, orient="horizontal",
                                variable=self.slider_var, command=self._on_slide)
        self.slider.pack(side="left", fill="x", expand=True)
        self.slider.configure(state="disabled")

        # --- Останов ---
        self.stop_label = ttk.Label(inner, text="", foreground=COLOR_FAIL,
                                    font=("", 10, "bold"))
        self.stop_label.pack(anchor="w")

        # Служебное.
        self.queue: "queue.Queue" = queue.Queue()
        self.worker: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        self.all_steps: List[StepResult] = []
        self.playing = False
        self.play_after_id = None

        wrap_label(inner, text=(
            "§7: до и после развёртки — безопасное состояние (bias 0 В, :OUTP OFF, разряд DUT). "
            "Первый шаг ветви без отдельной подготовки — диагностический (§7.1). "
            "При сработавшем критерии остановки остальные шаги не выполняются (§7.3)."),
            foreground=COLOR_INFO).pack(fill="x", pady=(6, 0))

        # --- Результаты ВЧ-опции (Е7-12): кривые, записи, экспорт ---
        self.hf_results_wrap = ttk.Frame(inner)
        self.hf_results_wrap.pack(fill="both", expand=True, pady=(6, 0))
        self.hf_section.build_results(self.hf_results_wrap)
        self._type_changed()   # применить видимость по выбранному типу (таблица)
        self.refresh()

    # --------------------- тип измерения (таблица, v1.6.0) ---------------------

    def _type_changed(self) -> None:
        """Видимость секции ВЧ и подпись кнопки запуска — ПО ПРАВИЛУ строки
        таблицы MEASUREMENT_TYPE_TABLE (замена чекбокса «ВЧ опция"): типы
        с e712=True показывают паспорт и результаты Е7-12, тип qs (Е7-12
        обесточен вручную) их прячет."""
        rule = self.instruments.current_rule()
        if rule.e712:
            self.hf_section.settings_frame.pack(fill="x")
            self.hf_section.results_frame.pack(fill="both", expand=True)
        else:
            self.hf_section.settings_frame.pack_forget()
            self.hf_section.results_frame.pack_forget()
        self.refresh()

    # ------------------------------ запуск ------------------------------

    def refresh(self) -> None:
        cfg = self.state.config
        rule = self.instruments.current_rule()
        self.run_button.configure(text=rule.runButton)   # подпись — данные таблицы
        try:
            aperture = aperture_from_config(cfg)
            ap_text = format_seconds(aperture)
        except Exception:  # noqa: BLE001
            ap_text = "?"
        proto = ("B — зарядовый (апертуры)" if cfg.protocol == "aperture_charge"
                 else "A — линейная развёртка (Кун)")
        # Рампа с выносом (v1.4.0): живой предпросмотр плана — ΔV, скорость, границы
        try:
            _wa, wb = aperture_times(cfg)
            sched = (max(wb[-1], cfg.tranDelay_s + cfg.tranTime_s)
                     if cfg.protocol == "aperture_charge" else cfg.trigInterval_s)
            plan = build_ramp_plan(cfg, sched)
            ramp_text = (f"\nРампа: {'скорость — вход' if plan.mode == 'rate' else 'шаг и скорость — входы'} · "
                         f"ΔV = {plan.vStepUsed_V:.4g} В · факт. скорость "
                         f"{plan.achievedRate_V_per_s:.4g} В/с · вынос {plan.guardSteps} ш. → "
                         f"[{plan.physicalLow_V:.4g} … {plan.physicalHigh_V:.4g}] В"
                         + ("" if plan.rateAchieved else " · ! СКОРОСТЬ НИЖЕ заданной"))
        except Exception:  # noqa: BLE001
            ramp_text = "\nРампа: конфигурация некорректна"
        prot = cfg.protection
        prot_text = ""
        if prot is not None and prot.enabled:
            d = prot.detector
            prot_text = (f"\nЗащита Е7-12: ВКЛ · детектор {d.order}-й производной, окно "
                         f"{d.windowSteps} ш., k = {d.significance_k:g}, подтверждение "
                         f"{d.confirmWindows} → однократный разворот рампы")
        # Тип измерения (v1.6.0) — первая строка сводки: приборы по правилу строки
        instruments = " + ".join(
            name for name, on in (("B2910BL", rule.smu), ("Е7-12", rule.e712)) if on)
        type_line = (f"Тип: {rule.label} [{rule.short}] · приборы: {instruments} · "
                     f"QS-ток: {'да' if rule.qs else 'НЕТ (по типу)'} · "
                     f"ВЧ 1 МГц: {'да' if rule.hf else 'НЕТ (Е7-12 обесточен вручную)'}")
        # Для hf_zero рампа/протокол не участвуют — не показывать сводку паспорта QS
        if not rule.smu_bias:
            self.summary_label.configure(text=type_line)
            self.hf_section.refresh()
            return
        self.summary_label.configure(text=(
            type_line + "\n" +
            f"Протокол: {proto} ·  {cfg.vStart_V:g} → {cfg.vEnd_V:g} В\n"
            f"Направления: {' + '.join(cfg.directions)} · циклов: {cfg.cycles} · "
            f"апертур на шаг: {cfg.trigCount} · интервал {format_seconds(cfg.trigInterval_s)} · "
            f"апертура {ap_text}"
            + ramp_text + prot_text +
            f"\nCompliance {format_amps(cfg.iCompliance_A)} · диапазон "
            f"{'AUTO' if cfg.iRangeMode == 'auto' else format_amps(cfg.iRange_A)} · "
            f"DUT (офлайн): {self.state.current_dut().label}"))
        self.hf_section.refresh()

    def _start(self) -> None:
        if self.worker is not None and self.worker.is_alive():
            return
        cfg = self.state.config
        mode = self.mode_var.get()
        # ТИП ИЗМЕРЕНИЯ — строка таблицы MEASUREMENT_TYPE_TABLE (v1.6.0):
        # движок, валидация запуска и подписи — читают правило строки,
        # не ветвятся по типам сами.
        rule = self.instruments.current_rule()
        from tkinter import messagebox

        e712 = None
        if rule.e712:
            # Паспорт Е7-12 (адресация — с панели приборов, режим CG — здесь)
            try:
                e712 = self.hf_section.collect_e712()
                validate_e712(e712)
            except (ValueError, TypeError) as e:
                messagebox.showerror("Паспорт Е7-12", str(e))
                return
        if rule.qs or rule.smu_bias:
            # Рампа/паспорт QS участвуют — валидация паспорта программы
            try:
                validate_config(cfg)
            except (ValueError, TypeError) as e:
                messagebox.showerror("Паспорт программы (§5)", str(e))
                return
        if rule.qs and rule.hf and cfg.protocol != "aperture_charge":
            messagebox.showerror(
                "QS + HF (нойзшейпинг 1 МГц)",
                "Совмещённый опыт QS+HF требует протокол B (aperture_charge): "
                "несколько апертурных средних на шаг (METHOD §3)")
            return
        if mode == "hw" and rule.smu and not self.state.visa.connected:
            self.app.status("Сначала подключите B2910BL (панель «Приборы и тип "
                            "измерения»)", "fail")
            return
        if mode == "hw" and not rule.hwReady:
            # Таблица: аппаратный путь этого типа не реализован (hf-часть —
            # только офлайн-модель); подключение Е7-12 служит «Тесту ЗАП».
            messagebox.showerror(
                rule.label,
                f"Аппаратный путь типа «{rule.label}» пока не реализован: ВЧ-часть "
                "выполняется офлайн (кнопка «Тест ЗАП» на панели приборов "
                "работает с реальным Е7-12). Выберите режим «Офлайн».")
            return
        if rule.hf:
            self.state.e712 = e712

        self.stop_event.clear()
        self.queue = queue.Queue()
        self.run_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.progress.configure(value=0)
        self.app.set_busy(True)

        # Прогресс: шаги рампы для развёрточных типов; hf_zero — одна точка.
        if rule.smu_bias:
            total = (max(1, round(abs(cfg.vEnd_V - cfg.vStart_V) / cfg.vStep_V)) *
                     len(cfg.directions) * cfg.cycles)
        else:
            total = 1
        self._total_steps = total
        self._progress_count = 0

        def progress_cb(msg: str) -> bool:
            self.queue.put(("progress", msg))
            return not self.stop_event.is_set()

        hf_hw_driver = self.state.e712_driver if (mode == "hw" and rule.hf) else None

        def worker() -> None:
            try:
                if mode == "hw" and rule.key == "hf_zero":
                    # Единственный аппаратный ВЧ-путь (таблица: hwReady=True):
                    # реальный Е7-12, одиночная точка CG при 0 В.
                    runs = execute_hf_zero_hw(hf_hw_driver, e712, progress_cb)
                elif mode == "hw":
                    runner = HardwareRunner(self.state.visa, cfg,
                                            self.state.instrument.wiring)
                    runs = runner.run(progress_cb)
                else:
                    runs = execute_measurement(cfg, self.state.current_dut(),
                                               seed=31, progress=progress_cb,
                                               e712=e712, mtype=rule.key)
                self.queue.put(("done", runs))
            except Exception as e:  # noqa: BLE001 — ошибка в поток попадает в UI
                self.queue.put(("error", f"{type(e).__name__}: {e}"))

        self.worker = threading.Thread(target=worker, daemon=True)
        self.worker.start()
        self._poll()
        self.app.status(f"Тип «{rule.label}» запущен (" +
                        ("прибор" if mode == "hw" else "офлайн") + ")", "info")

    def _stop(self) -> None:
        self.stop_event.set()
        self.app.status("Остановка по кнопке «Стоп»…", "warn")

    def _poll(self) -> None:
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "progress":
                    done = getattr(self, "_progress_count", 0) + 1
                    self._progress_count = done
                    frac = 100 * min(done, self._total_steps) / max(1, self._total_steps)
                    self.progress.configure(value=frac)
                    self.progress_label.configure(text=payload)
                    # Панель прибора (v2.0.0): прогресс виден любой секцией.
                    fp = getattr(self.app, "front_panel", None)
                    if fp is not None:
                        fp.set_progress(self.app, frac, payload)
                elif kind == "done":
                    self._finish(payload)
                    return
                elif kind == "error":
                    self._finish_error(payload)
                    return
        except queue.Empty:
            pass
        self.app.after(80, self._poll)

    def _finish(self, runs: List[RunResult]) -> None:
        self.run_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.progress.configure(value=100)
        self.state.runs = runs
        self.all_steps = [st for r in runs for st in r.steps]
        self.step_runs = [r for r in runs for _st in r.steps]
        n = len(self.all_steps)
        self.progress_label.configure(text=f"Готово: {n} шагов")
        self._progress_count = 0
        self.app.set_busy(False)
        # Панель прибора: прогресс = 100 %, живой C–V — новый прогон (v2.0.0).
        fp = getattr(self.app, "front_panel", None)
        if fp is not None:
            fp.set_progress(self.app, 100.0, f"Готово: {n} шагов")
        gs = getattr(self.app, "graph_strip", None)
        if gs is not None:
            try:
                gs.refresh()
            except Exception:  # noqa: BLE001 — индикация не роняет GUI
                pass  # виджеты уже разрушены (закрытие окна)
        # Остановки §7.3 — сбои; события защиты (разворот/вердикт) — НЕ сбои:
        # показываем отдельно (порт MeasurementPanel v1.4.0).
        protection_runs = [r for r in runs if r.stopReason in
                           ("PROTECTION_REVERSAL", "PROTECTION_DUT_DAMAGED")]
        failures = [r for r in runs if r.stopped and r not in protection_runs]
        if failures:
            reason = failures[-1].stopReason or "?"
            self.stop_label.configure(
                text=f"⛔ Останов: {STOP_REASON_RU.get(reason, reason)} ({reason})")
        elif protection_runs:
            pr = protection_runs[-1]
            if pr.stopReason == "PROTECTION_DUT_DAMAGED":
                txt = (f"⚠ Вердикт защиты: DUT ПОВРЕЖДЁН (шаг {pr.protection.damagedStep}) — "
                       "ускоренный возврат; производная утечки не успокоилась на обратном ходу")
            else:
                txt = (f"⚠ Защита: разворот рампы на "
                       f"{pr.protection.triggerV_V:.4g} В (однократный) — измерение "
                       "продолжено обратной ветвью")
            self.stop_label.configure(text=txt)
        else:
            self.stop_label.configure(text="")
        # Воспроизведение.
        self.slider.configure(state="normal", from_=0, to=max(0, n - 1))
        self.slider_var.set(0)
        self.play_button.configure(state="normal" if n else "disabled")
        self._show_step(0)
        self.app.results_tab.refresh()
        self.app.refresh_footer()
        # ВЧ-типы (таблица, v1.6.0): обновить кривые и записи Е7-12
        rule = self.instruments.current_rule()
        n_hf = sum(len(st.hf or []) for r in runs for st in r.steps)
        if n_hf:
            self.hf_section.show_runs(runs)
            self.app.status(f"Тип «{rule.label}» выполнен: {n} шагов, "
                            f"прогонов {len(runs)}, HF-записей {n_hf}", "ok")
        else:
            self.app.status(f"Измерение завершено: {n} шагов, прогонов {len(runs)}", "ok")
        if protection_runs:
            pr = protection_runs[0]
            if pr.protection is not None and pr.protection.damaged:
                self.app.status("Защита Е7-12: вердикт «DUT повреждён» — производная не "
                                "успокаивается на обратном ходу", "fail")
            else:
                self.app.status(f"Защита Е7-12: разворот рампы на "
                                f"{pr.protection.triggerV_V:.4g} В — опыт не сорван "
                                "(прямая ветвь до разворота + обратная от него)", "warn")

    def _finish_error(self, message: str) -> None:
        self.run_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.progress_label.configure(text="ошибка")
        self.app.set_busy(False)
        fp = getattr(self.app, "front_panel", None)
        if fp is not None:
            fp.set_progress(self.app, 0.0, "ошибка")
        self.app.status(f"Ошибка измерения: {message}", "fail")

    # ------------------------------ воспроизведение ------------------------------

    def _show_step(self, index: int) -> None:
        if not self.all_steps:
            return
        index = max(0, min(index, len(self.all_steps) - 1))
        st = self.all_steps[index]
        aps = st.apertures
        run_cfg = (self.step_runs[index].config if index < len(self.step_runs)
                   else self.state.config)
        xs = [(ap.a_s + ap.b_s) / 2 for ap in aps]
        ys = [ap.i_avg_A - ap.i_background_A for ap in aps]
        self.step_plot.clear()
        self.step_plot.add_series("Ī_j − L_j", xs, ys, color=COLOR_OK, style="bar")
        # Линия подгонки хвоста.
        n_tail = min(run_cfg.tailPoints, len(aps))
        if n_tail >= 2:
            t0 = xs[-n_tail]
            t1 = xs[-1]
            # t̄ по последним n_tail окнам.
            t_mean = sum(xs[-n_tail:]) / n_tail
            y0 = st.tailB_A + st.tailS_A_s * (t0 - t_mean)
            y1 = st.tailB_A + st.tailS_A_s * (t1 - t_mean)
            self.step_plot.add_series("хвост B + S·(t − t̄)", [t0, t1], [y0, y1],
                                      color=COLOR_WARN, dash=(4, 3))
        self.step_plot.render()
        cum_q = 0.0
        for k in range(index):
            cum_q += self.all_steps[k].qObs_C
        self.step_info.configure(text=(
            f"Шаг {index + 1}/{len(self.all_steps)}: {st.vBefore_V:g} В → {st.vAfter_V:g} В "
            f"(ΔV = {st.dv_V:g} В, середина {st.vMid_V:g} В)\n"
            f"ΔQ_obs = {format_coulombs(st.qObs_C)} ± {format_coulombs(st.uQ_C)} · "
            f"C_sec = {format_farads(st.cSec_F)} ± {format_farads(st.uC_F)} · "
            f"хвост {'OK' if st.tailOk else 'НЕ установлен'}\n"
            f"Σ ΔQ по прогонам = {format_coulombs(cum_q)} · "
            f"флаги: {'; '.join(st.flags) if st.flags else 'OK'}"))

    def _on_slide(self, _value) -> None:
        if not self.playing:
            self._show_step(int(self.slider_var.get()))

    def _toggle_play(self) -> None:
        self.playing = not self.playing
        self.play_button.configure(text="⏸ Пауза" if self.playing else "▶ Проиграть")
        if self.playing:
            self._tick_play()

    def _tick_play(self) -> None:
        if not self.playing:
            return
        idx = int(self.slider_var.get()) + 1
        if idx >= len(self.all_steps):
            self.playing = False
            self.play_button.configure(text="▶ Проиграть")
            return
        self.slider_var.set(idx)
        self._show_step(idx)
        speed = {"×1": 600, "×4": 150, "×16": 40}.get(self.speed_var.get(), 150)
        self.play_after_id = self.app.after(speed, self._tick_play)


class ResultsTab:
    """§8–12: C–V кривая, таблица шагов, деталь шага, энергия, неопределённость."""

    def __init__(self, notebook, app):
        from tkinter import ttk
        self.app = app
        self.state = app.state
        outer = ttk.Frame(getattr(notebook, "content", notebook), padding=10)
        notebook.add(outer, text=" Результаты (§8–12) ")
        self.outer = outer

        top = ttk.Frame(outer)
        top.pack(fill="x")
        import tkinter as tk
        self.run_var = tk.StringVar()
        self.run_cb = ttk.Combobox(top, textvariable=self.run_var, state="readonly",
                                   width=40, values=[])
        self.run_cb.pack(side="left")
        self.run_cb.bind("<<ComboboxSelected>>", lambda e: self._render_run())
        ttk.Button(top, text="Экспорт: шаги CSV",
                   command=self._export_steps).pack(side="left", padx=10)
        self.show_true = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="показывать истинное значение модели (офлайн)",
                        variable=self.show_true,
                        command=self._render_run).pack(side="left")
        self.show_unusable = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="показывать непригодные шаги",
                        variable=self.show_unusable,
                        command=self._render_run).pack(side="left")
        self.show_guard = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="защитные шаги рампы (isGuard)",
                        variable=self.show_guard,
                        command=self._render_run).pack(side="left")

        # C–V кривая: интерактивный график (зум/панорама/лин-лог, порт InteractiveChart)
        self.cv_plot = InteractivePlotCanvas(
            outer, x_label="V середины шага, В", y_label="C_sec, Ф", height=280,
            title="Квазистатическая C–V (секущая ΔQ/ΔV)", allow_y_log=True,
            zoom_hint="красные точки — защитные шаги вне отчётного участка")
        self.cv_plot.wrap.pack(fill="x", pady=6)

        # --- Телеметрия защиты Е7-12 (детектор производной утечки, v1.4.0) ---
        self.protection_card = ttk.LabelFrame(
            outer, text="Защита Е7-12 — телеметрия детектора (v1.4.0)", padding=8)
        self.protection_card.pack(fill="x", pady=(0, 6))
        prot_top = ttk.Frame(self.protection_card)
        prot_top.pack(fill="x")
        self.protection_badges = ttk.Frame(prot_top)
        self.protection_badges.pack(side="left")
        self.protection_note = wrap_label(
            self.protection_card, foreground=COLOR_INFO,
            text=("Установившаяся утечка L_k (оценка хвоста апертур) по шагам рампы; "
                  "сработавшие окна детектора (a_p > k·σ(a_p)) отмечены красным; "
                  "подтверждение подряд — однократный разворот рампы (не блокировка). "
                  "Окно детектора — причинное: только прошедшие шаги."))
        self.protection_note.pack(fill="x", pady=(2, 0))
        self.protection_plot = InteractivePlotCanvas(
            self.protection_card, x_label="V середина шага, В", y_label="L_k, А",
            height=200, title="Утечка L_k и срабатывания окон детектора",
            allow_y_log=True)
        self.protection_plot.wrap.pack(fill="x", pady=(4, 0))

        mid = ttk.Frame(outer)
        mid.pack(fill="x")
        table_card = ttk.LabelFrame(mid, text="Шаги", padding=6)
        table_card.pack(side="left", fill="both", expand=True)
        self.steps_table = DataTable(table_card, [
            ("step", "шаг", 40, "e"),
            ("dir", "ход", 70, "w"),
            ("guard", "защ.", 44, "w"),
            ("vmid", "V серед.", 80, "e"),
            ("dv", "ΔV, В", 70, "e"),
            ("csec", "C_sec, Ф", 110, "e"),
            ("uc", "u(C), Ф", 100, "e"),
            ("tail", "хвост", 60, "w"),
            ("flags", "флаги", 130, "w"),
        ], max_height=12, on_select=self._on_step_select)
        self.steps_table.frame.pack(fill="x")

        # --- Деталь шага ---
        detail = ttk.LabelFrame(outer, text="Деталь шага (выберите строку таблицы)",
                                padding=8)
        detail.pack(fill="both", expand=True, pady=6)
        dtop = ttk.Frame(detail)
        dtop.pack(fill="x")
        self.ap_plot = PlotCanvas(dtop, x_label="t от триггера, с", y_label="ток, А",
                                  height=200, title="Апертуры шага")
        self.ap_plot.frame.pack(side="left", fill="both", expand=True)
        info = ttk.Frame(dtop)
        info.pack(side="left", fill="y", padx=(8, 0))
        self.detail_label = wrap_label(info, text="—", font=FONT_MONO)
        self.detail_label.pack(anchor="nw", fill="x")
        self.flags_frame = ttk.Frame(info)
        self.flags_frame.pack(anchor="nw", fill="x", pady=(6, 0))

        dbottom = ttk.Frame(detail)
        dbottom.pack(fill="x", pady=(6, 0))
        fit_card = ttk.LabelFrame(dbottom, text="Компоненты подгонки (§9)", padding=6)
        fit_card.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.fit_table = DataTable(fit_card, [
            ("tau", "τ, с", 100, "e"),
            ("a", "A, А", 110, "e"),
            ("q", "A·τ, Кл", 110, "e"),
        ], max_height=5)
        self.fit_table.frame.pack(fill="x")
        self.fit_stats = ttk.Label(fit_card, text="", foreground=COLOR_INFO,
                                   font=FONT_MONO, justify="left")
        self.fit_stats.pack(anchor="w", pady=(4, 0))
        energy_card = ttk.LabelFrame(dbottom, text="Энергия (§10)", padding=6)
        energy_card.pack(side="left", fill="x", expand=True)
        self.energy_label = ttk.Label(energy_card, text="—", justify="left", font=FONT_MONO)
        self.energy_label.pack(anchor="w")
        self.refresh()

    # ------------------------------ рендер ------------------------------

    def _runs(self) -> List[RunResult]:
        return self.state.runs

    def refresh(self) -> None:
        runs = self._runs()
        self.run_cb.configure(values=[f"{r.label} — {len(r.steps)} шагов" for r in runs])
        if runs:
            if not self.run_var.get():
                self.run_var.set(f"{runs[0].label} — {len(runs[0].steps)} шагов")
            self._render_run()
        else:
            self.cv_plot.clear()
            self.protection_plot.clear()
            self.steps_table.clear()
            self.detail_label.configure(text="— прогонов нет —")
            self.fit_table.clear()
            self.energy_label.configure(text="—")
            for w in self.flags_frame.winfo_children():
                w.destroy()
            for w in self.protection_badges.winfo_children():
                w.destroy()

    def _selected_run(self) -> Optional[RunResult]:
        runs = self._runs()
        if not runs:
            return None
        sel = self.run_var.get()
        for i, r in enumerate(runs):
            if sel == f"{r.label} — {len(r.steps)} шагов":
                return r
        return runs[0]

    def _render_run(self) -> None:
        run = self._selected_run()
        if run is None:
            return
        self.cv_plot.clear()
        # Отчётные точки: прямой/обратный ход (непригодные — по флагу);
        # защитные шаги рампы — отдельными сериями (isGuard, вне отчётного
        # участка). Цвета и подписи — ДАННЫЕ таблицы DIRECTION_TABLE (v1.5.0).
        show_unus = self.show_unusable.get()
        show_guard = self.show_guard.get()
        for rule in DIRECTION_TABLE.values():
            pts = [p for p in run.cvCurve if p.direction == rule.direction and
                   (p.usable or show_unus) and not p.isGuard]
            self.cv_plot.add_series(
                f"{rule.short} ход",
                [p.vMid_V for p in pts], [p.cSec_F for p in pts],
                color=rule.colorCv, style="scatter", err=[p.uC_F for p in pts])
            if show_guard:
                gpts = [p for p in run.cvCurve if p.direction == rule.direction and p.isGuard]
                if gpts:
                    self.cv_plot.add_series(
                        f"{rule.short} (защитный шаг)",
                        [p.vMid_V for p in gpts], [p.cSec_F for p in gpts],
                        color="#94a3b8", style="scatter")
        if self.show_true.get():
            tr = [p for p in run.cvCurve if p.cSecTrue_F is not None]
            if tr:
                self.cv_plot.add_series("истинное значение модели",
                                        [p.vMid_V for p in tr],
                                        [p.cSecTrue_F for p in tr],
                                        color=COLOR_TRUE, dash=(5, 4), legend=True)
        # Точка разворота защиты (v1.4.0): метка на C–V.
        if run.protection is not None and run.protection.triggered \
                and run.protection.triggerV_V is not None:
            self.cv_plot.add_vline(run.protection.triggerV_V, color="#d97706",
                                   label="разворот защиты")
        if run.reversal is not None:
            self.cv_plot.add_vline(run.reversal.v_V, color=COLOR_REV,
                                   label="ветвь от разворота")
        self.cv_plot.render()

        # --- Телеметрия защиты Е7-12 (v1.4.0) ---
        self._render_protection(run)

        rows = []
        tags = []
        for st in run.steps:
            rows.append((st.step, direction_short(st.direction),
                         "защ." if st.isGuard else "",
                         f"{st.vMid_V:.4g}", f"{st.dv_V:.4g}",
                         format_sci(st.cSec_F), format_sci(st.uC_F),
                         "OK" if st.tailOk else "не уст.",
                         ";".join(st.flags) if st.flags else "OK"))
            if st.isGuard:
                tags.append("info")
            elif not st.usableForPair:
                tags.append("warn" if st.tailOk else "fail")
            else:
                tags.append("ok")
        self.steps_table.set_rows(rows, tags)
        if run.steps:
            self._show_detail(run.steps[0])

    def _render_protection(self, run: RunResult) -> None:
        """Телеметрия детектора защиты: бейджи + график L_k(V) со сработавшими
        окнами и линией разворота (порт ResultsPanel v1.4.0)."""
        self.protection_plot.clear()
        for w in self.protection_badges.winfo_children():
            w.destroy()
        prot = run.protection
        probes = prot.probeLog if prot is not None else []
        if prot is None or not prot.enabled or not probes:
            self.protection_plot.add_series("", [], [], legend=False)
            self.protection_plot.render()
            badge(self.protection_badges, "защита выключена / телеметрии нет" if prot is None
                  or not prot.enabled else "окон детектора нет", "info").pack(side="left", padx=2)
            return
        if prot.triggered and prot.triggerV_V is not None:
            badge(self.protection_badges, f"разворот: {format_volts(prot.triggerV_V, 3)}",
                  "warn").pack(side="left", padx=2)
        if prot.damaged:
            badge(self.protection_badges, "вердикт: DUT повреждён", "fail").pack(
                side="left", padx=2)
        tripped = sum(1 for p in probes if p.tripped)
        badge(self.protection_badges,
              f"окон сработало: {tripped} / {len(probes)}", "info").pack(
            side="left", padx=2)
        if run.reversal is not None:
            badge(self.protection_badges,
                  f"ветвь начата защитой от {run.reversal.v_V:.4g} В", "warn").pack(
                side="left", padx=2)
        xs = [p.v_V for p in probes]
        ys = [p.iLeak_A for p in probes]
        self.protection_plot.add_series("утечка L_k", xs, ys, color=COLOR_OK)
        tx = [p.v_V for p in probes if p.tripped]
        ty = [p.iLeak_A for p in probes if p.tripped]
        if tx:
            self.protection_plot.add_series("окно сработало", tx, ty, color="#dc2626",
                                           style="scatter")
        if prot.triggered and prot.triggerV_V is not None:
            self.protection_plot.add_vline(prot.triggerV_V, color="#d97706", label="разворот")
        if run.rampInfo is not None:
            self.protection_plot.add_vline(run.rampInfo.reportedLow_V, color="#94a3b8",
                                           label="V нач")
            self.protection_plot.add_vline(run.rampInfo.reportedHigh_V, color="#94a3b8",
                                           label="V кон")
        self.protection_plot.render()

    def _on_step_select(self, iid: str) -> None:
        run = self._selected_run()
        if run is None:
            return
        try:
            st = run.steps[int(iid)]
        except (ValueError, IndexError):
            return
        self._show_detail(st)

    def _show_detail(self, st: StepResult) -> None:
        self.ap_plot.clear()
        xs = [(ap.a_s + ap.b_s) / 2 for ap in st.apertures]
        ys = [ap.i_avg_A - ap.i_background_A for ap in st.apertures]
        self.ap_plot.add_series("Ī_j − L_j", xs, ys, color=COLOR_OK, style="bar")
        run_cfg = self._selected_run()
        n_tail = min(run_cfg.config.tailPoints, len(st.apertures)) if run_cfg else 0
        if n_tail >= 2 and st.apertures:
            t_mean = sum(xs[-n_tail:]) / n_tail
            t0, t1 = xs[0], xs[-1]
            self.ap_plot.add_series(
                "хвост B + S·(t−t̄)",
                [t0, t1], [st.tailB_A + st.tailS_A_s * (t0 - t_mean),
                           st.tailB_A + st.tailS_A_s * (t1 - t_mean)],
                color=COLOR_WARN, dash=(4, 3))
        if st.fit is not None and st.apertures:
            fit_ys = []
            for ap in st.apertures:
                y = st.fit.baseline_A
                for comp in st.fit.components:
                    y += comp.a_A * mean_exp(ap.a_s, ap.b_s, comp.tau_s)
                fit_ys.append(y)
            self.ap_plot.add_series("модель exp", xs, fit_ys, color=COLOR_REV,
                                    dash=(2, 2))
        self.ap_plot.render()

        lines = [
            f"шаг {st.step} ({direction_short(st.direction)}): "
            f"{st.vBefore_V:g} → {st.vAfter_V:g} В",
            f"ΔQ_obs = {format_coulombs(st.qObs_C)} ± {format_coulombs(st.uQ_C)}",
            f"коррекция пропусков (модель) = {format_coulombs(st.qGapModel_C)} "
            f"(граница {format_coulombs(st.qGapBound_C)})",
            f"ΔQ_испр = {format_coulombs(st.qCorrected_C)}",
            f"C_sec = ΔQ/ΔV = {format_farads(st.cSec_F)} ± {format_farads(st.uC_F)}",
            f"хвост: B = {format_amps(st.tailB_A)} ± {format_amps(st.tailUB_A)}, "
            f"S = {format_eng(st.tailS_A_s, 'А/с')} ± {format_eng(st.tailUS_A_s, 'А/с')}",
            f"пригоден для пары: {'да' if st.usableForPair else 'НЕТ'}",
        ]
        if "HF_ONLY_STEP" in st.flags or "HF_ZERO_BIAS" in st.flags:
            lines.append("ВЧ-тип (таблица типов): QS-апертур нет — ΔQ/C_sec не "
                         "определяются (только Cp‖Gp на 1 МГц)")
        if st.kuhn is not None:
            lines.append(f"Кун: |Ī/r| = {format_farads(st.kuhn.cKuhn_F)} "
                         f"(r = {st.kuhn.rampRate_Vps:.4g} В/с)")
        if st.isGuard:
            lines.append("защитный шаг рампы: вне отчётного участка [V_нач, V_кон] (isGuard)")
        if st.protection is not None:
            p = st.protection
            tstat = f"{p.tStat:.2f}" if p.tStat is not None else "—"
            lines.append(
                f"детектор защиты: L_k = {format_amps(p.iLeak_A)}, a_p = "
                f"{format_sci(p.aP) if p.aP is not None else '—'}, "
                f"σ = {format_sci(p.sigmaP) if p.sigmaP is not None else '—'}, "
                f"a_p/σ = {tstat}"
                + ("  → ОКНО СРАБОТАЛО" if p.tripped else ""))
        if st.truth is not None:
            t = st.truth
            lines.append(
                f"истинное значение: Q_полный = {format_coulombs(t.qTotal_C)} (быстрая "
                f"{format_coulombs(t.qFast_C)}, ветви {[format_coulombs(q) for q in t.qBranch_C]}), "
                f"в окнах {format_coulombs(t.qRegistered_C)}, в пропусках "
                f"{format_coulombs(t.qInGaps_C)}; утечка {format_coulombs(t.qLeak_C)}")
        self.detail_label.configure(text="\n".join(lines))
        for w in self.flags_frame.winfo_children():
            w.destroy()
        flag_badges(self.flags_frame, st.flags)
        # Подгонка.
        if st.fit is not None:
            self.fit_table.set_rows(
                [(format_seconds(c.tau_s), format_sci(c.a_A), format_sci(c.q_C))
                 for c in st.fit.components])
            self.fit_stats.configure(text=(
                f"модель {st.fit.model} · χ²_red = {st.fit.reducedChi2:.3g} · "
                f"cond = {st.fit.condition:.3g} · успех: {'да' if st.fit.success else 'нет'}\n"
                f"оставшийся хвост Σ A·τ·e^(−b_N/τ) = {format_coulombs(st.fit.remainingTail_C)} "
                "(записан, НЕ прибавляется)"))
        else:
            self.fit_table.clear()
            self.fit_stats.configure(text="подгонка не выполнялась (fitModel = none)")
        # Энергия.
        run = self._selected_run()
        run_txt = ""
        if run is not None:
            run_txt = (f"\nпрогон: W_port = {format_joules(run.wPortTotal_J)}, "
                       f"ΔU = {format_joules(run.dUTotal_J)}, "
                       f"диссипация = {format_joules(run.dissipatedTotal_J)}, "
                       f"петля ∮V dQ = {format_joules(run.loopArea_J)}")
        self.energy_label.configure(text=(
            f"шаг: W_port = {format_joules(st.wPort_J)}, ΔU = {format_joules(st.dU_J)}, "
            f"диссипация = {format_joules(st.dissipated_J)}, "
            f"баланс (остаток) = {format_joules(st.energyResidual_J)}" + run_txt))

    def _export_steps(self) -> None:
        from tkinter import filedialog, messagebox
        if not self.state.runs:
            messagebox.showinfo("Экспорт", "Нет прогонов для экспорта")
            return
        fname = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile="qscv_steps.csv",
            filetypes=[("CSV", "*.csv")])
        if not fname:
            return
        Path(fname).write_text(steps_csv(self.state.runs), encoding="utf-8-sig")
        self.app.status(f"Экспортировано: {fname}", "ok")


class ScpiTab:
    """Генератор SCPI-скрипта (порт ScpiPanel)."""

    def __init__(self, notebook, app):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        self.state = app.state
        outer = ttk.Frame(getattr(notebook, "content", notebook), padding=10)
        notebook.add(outer, text=" SCPI ")
        top = ttk.Frame(outer)
        top.pack(fill="x")
        ttk.Label(top, text="Протокол:").pack(side="left")
        self.proto_var = tk.StringVar(value=self._proto_label())
        pcb = ttk.Combobox(top, textvariable=self.proto_var, state="readonly", width=30,
                           values=["B — зарядовый (апертуры)", "A — линейная развёртка (Кун)"])
        pcb.pack(side="left", padx=4)
        ttk.Label(top, text="Направление:").pack(side="left", padx=(10, 0))
        self.dir_var = tk.StringVar(value="forward")
        ttk.Combobox(top, textvariable=self.dir_var, state="readonly", width=14,
                     values=["forward", "reverse"]).pack(side="left", padx=4)
        self.rev_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="добавить обратный ход", variable=self.rev_var).pack(
            side="left", padx=8)
        ttk.Button(top, text="Сгенерировать", command=self._generate).pack(side="left",
                                                                           padx=8)
        ttk.Button(top, text="Копировать", command=self._copy).pack(side="left")
        ttk.Button(top, text="Сохранить .scpi", command=self._save).pack(side="left", padx=4)

        mid = ttk.Frame(outer)
        mid.pack(fill="both", expand=True, pady=6)
        script_card = ttk.LabelFrame(mid, text="Скрипт", padding=4)
        script_card.pack(side="left", fill="both", expand=True, padx=(0, 6))
        self.script_text = tk.Text(script_card, wrap="none", font=FONT_MONO, height=28,
                                   width=64)
        sbar = ttk.Scrollbar(script_card, orient="vertical", command=self.script_text.yview)
        self.script_text.configure(yscrollcommand=sbar.set)
        self.script_text.pack(side="left", fill="both", expand=True)
        sbar.pack(side="right", fill="y")
        cmds_card = ttk.LabelFrame(mid, text="Справочник команд", padding=4)
        cmds_card.pack(side="left", fill="y")
        self.cmd_table = DataTable(cmds_card, [
            ("cmd", "Команда", 230, "w"),
            ("comment", "Назначение", 190, "w"),
        ], max_height=24)
        self.cmd_table.frame.pack(fill="both", expand=True)
        self.notes_label = wrap_label(outer, text="", foreground=COLOR_WARN)
        self.notes_label.pack(fill="x")
        self._generate()

    def _proto_label(self) -> str:
        return ("B — зарядовый (апертуры)"
                if self.state.config.protocol == "aperture_charge"
                else "A — линейная развёртка (Кун)")

    def _generate(self) -> None:
        cfg = self.state.config
        proto = "aperture_charge" if self.proto_var.get().startswith("B") else "kuhn_staircase"
        # Тип измерения с Е7-12 (таблица типов, v1.6.0) → период шага рампы
        # учитывает выдержку плато ВЧ (Е7-12, METHOD §9) — паспорт Е7-12
        # передаётся в генератор (v1.4.0; прежде — чекбокс «ВЧ опция»).
        e712 = None
        mt = getattr(self.app, "measurement_tab", None)
        if mt is not None:
            try:
                if mt.instruments.current_rule().e712:
                    e712 = self.state.e712
            except (AttributeError, ValueError):
                # панель приборов ещё не построена (AttributeError) или тип
                # измерения несогласован с паспортами (ValueError): без ВЧ-части
                e712 = None
        script, commands, notes = generate_scpi(cfg, protocol=proto,
                                                direction=self.dir_var.get(),
                                                include_reverse=self.rev_var.get(),
                                                e712=e712)
        self.script_text.delete("1.0", "end")
        self.script_text.insert("1.0", script)
        self.cmd_table.set_rows([(c.cmd, c.comment) for c in commands])
        self.notes_label.configure(text="\n".join(f"⚠ {n}" for n in notes))

    def _copy(self) -> None:
        self.app.copy_to_clipboard(self.script_text.get("1.0", "end"))

    def _save(self) -> None:
        from tkinter import filedialog
        fname = filedialog.asksaveasfilename(defaultextension=".scpi",
                                             initialfile="qscvHF_b2910bl712.scpi",
                                             filetypes=[("SCPI", "*.scpi"), ("Все файлы", "*.*")])
        if fname:
            Path(fname).write_text(self.script_text.get("1.0", "end"), encoding="utf-8")
            self.app.status(f"Скрипт сохранён: {fname}", "ok")

    def refresh(self) -> None:
        self.proto_var.set(self._proto_label())
        self._generate()


class AnalysisTab:
    """Офлайн-анализатор (порт qscv_final): acquisition.csv → шаги, пары, флаги."""

    def __init__(self, notebook, app):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        self.state = app.state
        outer = ttk.Frame(getattr(notebook, "content", notebook), padding=10)
        notebook.add(outer, text=" Анализ данных (qscv_final) ")
        self.outer = outer

        # --- Источник данных ---
        src = ttk.LabelFrame(outer, text="Источник acquisition.csv", padding=8)
        src.pack(fill="x")
        self.source_var = tk.StringVar(value="session")
        ttk.Radiobutton(src, text="Прогоны текущей сессии",
                        value="session", variable=self.source_var).pack(side="left", padx=6)
        ttk.Radiobutton(src, text="Файл CSV", value="file",
                        variable=self.source_var).pack(side="left", padx=6)
        ttk.Radiobutton(src, text="Вставить текст", value="paste",
                        variable=self.source_var).pack(side="left", padx=6)
        ttk.Button(src, text="Выбрать файл…", command=self._pick_file).pack(side="left",
                                                                            padx=6)
        self.file_label = ttk.Label(src, text="файл не выбран", foreground=COLOR_INFO)
        self.file_label.pack(side="left", padx=4)
        self.paste_text = tk.Text(outer, height=5, font=FONT_MONO, wrap="none")
        header_lbl = wrap_label(outer, text="Формат qscv_final: " + HEADER_QSCV_FINAL,
                                foreground=COLOR_TRUE, font=FONT_MONO)
        header_lbl.pack(fill="x")
        self.paste_text.pack(fill="x")

        # --- Опции ---
        opts = ttk.LabelFrame(outer, text="Опции анализа", padding=8)
        opts.pack(fill="x", pady=6)
        self.opt_model = self._sel(opts, 0, "Модель", ["none", "exp1", "exp2"], "exp2")
        self.opt_gap = self._sel(opts, 1, "Пропуски", ["reject", "bound", "model"], "reject")
        self.opt_bound = self._num(opts, 2, "Граница тока пропусков, А", 1e-11)
        self.opt_tail = self._num(opts, 3, "Окон в хвосте", 10)
        self.opt_ilim = self._num(opts, 4, "I_limit хвоста, А", 1e-12)
        self.opt_slim = self._num(opts, 5, "S_limit, А/с", 1e-10)
        self.opt_k = self._num(opts, 6, "k", 1.96)
        self.opt_ucur = self._num(opts, 7, "u(ток) общий, А", 0.0)
        self.opt_uleak = self._num(opts, 8, "u(фон) общий, А", 0.0)
        self.opt_uclock = self._num(opts, 9, "u(часы) отн.", 0.0)
        self.opt_udv = self._num(opts, 10, "u(ΔV), В", 0.0)
        ttk.Button(opts, text="Анализировать", command=self._analyze).grid(
            row=11, column=0, pady=6)
        ttk.Button(opts, text="Экспорт: шаги CSV", command=self._export_steps).grid(
            row=11, column=1, sticky="w", pady=6)
        ttk.Button(opts, text="Экспорт: пары CSV", command=self._export_pairs).grid(
            row=11, column=2, sticky="w", pady=6)
        self.err_label = wrap_label(opts, text="", foreground=COLOR_FAIL)
        self.err_label.grid(row=12, column=0, columnspan=3, sticky="ew")

        # --- Результаты: таблицы одна ПОД другой (полная ширина каждой —
        #     ничего не обрезается по горизонтали; высота — по заполнению) ---
        res = ttk.Frame(outer)
        res.pack(fill="both", expand=True)
        steps_card = ttk.LabelFrame(res, text="Шаги", padding=4)
        steps_card.pack(fill="x", padx=(0, 0), pady=(0, 6))
        self.steps_table = DataTable(steps_card, [
            ("run", "прогон", 130, "w"),
            ("dir", "ход", 70, "w"),
            ("vmid", "V серед.", 70, "e"),
            ("qobs", "Q_obs, Кл", 100, "e"),
            ("qcorr", "Q_испр, Кл", 100, "e"),
            ("csec", "C_sec, Ф", 100, "e"),
            ("uc", "u(C), Ф", 90, "e"),
            ("tail", "хвост", 60, "w"),
            ("usable", "пара", 50, "w"),
            ("flags", "флаги", 120, "w"),
        ], max_height=14)
        self.steps_table.frame.pack(fill="x")
        pairs_card = ttk.LabelFrame(res, text="Пары прямой/обратный ход "
                                              "(интерполяция обратного к vMid прямого)", padding=4)
        pairs_card.pack(fill="x")
        self.pairs_table = DataTable(pairs_card, [
            ("run", "прогон", 130, "w"),
            ("vmid", "V серед.", 70, "e"),
            ("cf", "C_прямой, Ф", 100, "e"),
            ("cr", "C_обратный, Ф", 100, "e"),
            ("dc", "ΔC, Ф", 100, "e"),
        ], max_height=14)
        self.pairs_table.frame.pack(fill="x")
        wrap_label(outer, text=(
            "Постоянная составляющая B подгонки НЕ интегрируется в хвосте до бесконечности; "
            "оставшийся хвост записывается, но не прибавляется. Прогоны с непрошедшими "
            "допусками в пары не включаются."),
            foreground=COLOR_WARN).pack(fill="x", pady=(6, 0))

    def _sel(self, parent, row, label, values, current):
        import tkinter as tk
        from tkinter import ttk
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=1)
        var = tk.StringVar(value=current)
        cb = ttk.Combobox(parent, textvariable=var, values=values, state="readonly",
                          width=10)
        cb.grid(row=row, column=1, sticky="w")
        return var

    def _num(self, parent, row, label, value):
        from tkinter import ttk
        f = EngField(parent, label, "", width=12)
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=1)
        f.frame.grid(row=row, column=1, sticky="w")
        f.set(value)
        return f

    def _options(self) -> Optional[AnalyzeOptions]:
        vals = {}
        # поле field (dataclasses) не затеняется: элемент управления — ctrl
        for name, ctrl in (("tailPoints", self.opt_tail), ("tailLimit_A", self.opt_ilim),
                           ("slopeLimit_A_s", self.opt_slim), ("kFactor", self.opt_k),
                           ("gapCurrentBound_A", self.opt_bound),
                           ("uCurrentCommon_A", self.opt_ucur),
                           ("uLeakCommon_A", self.opt_uleak),
                           ("uClockRel", self.opt_uclock), ("uDv_V", self.opt_udv)):
            v = ctrl.get()
            if v is None:
                self.app.status(f"Анализ: заполните поле «{name}»", "warn")
                return None
            vals[name] = v
        return AnalyzeOptions(
            model=self.opt_model.get(), gapMode=self.opt_gap.get(),
            gapCurrentBound_A=vals["gapCurrentBound_A"],
            tailPoints=max(3, int(round(vals["tailPoints"]))),
            tailLimit_A=vals["tailLimit_A"], slopeLimit_A_s=vals["slopeLimit_A_s"],
            kFactor=vals["kFactor"], uCurrentCommon_A=vals["uCurrentCommon_A"],
            uLeakCommon_A=vals["uLeakCommon_A"], uClockRel=vals["uClockRel"],
            uDv_V=vals["uDv_V"])

    def _pick_file(self) -> None:
        from tkinter import filedialog
        fname = filedialog.askopenfilename(filetypes=[("CSV", "*.csv"), ("Все файлы", "*.*")])
        if fname:
            self.state.imported_csv_text = Path(fname).read_text(encoding="utf-8-sig")
            self.file_label.configure(text=fname)

    def _rows_from_source(self) -> Tuple[List[AcquisitionRow], List[str]]:
        mode = self.source_var.get()
        if mode == "session":
            rows: List[AcquisitionRow] = []
            for run in self.state.runs:
                for st in run.steps:
                    for ap in st.apertures:
                        rows.append(AcquisitionRow(
                            run=run.label, direction=st.direction, step=st.step,
                            v_before_V=st.vBefore_V, v_after_V=st.vAfter_V,
                            a_s=ap.a_s, b_s=ap.b_s, i_A=ap.i_avg_A, u_i_A=ap.u_i_A,
                            leak_A=ap.i_background_A, u_leak_ind_A=0.0, u_dt_s=0.0,
                            pre_settled=st.preSettled))
            return rows, []
        if mode == "file":
            text = getattr(self.state, "imported_csv_text", "")
            if not text:
                return [], ["Файл не выбран"]
            return parse_acquisition_csv(text)
        text = self.paste_text.get("1.0", "end")
        return parse_acquisition_csv(text)

    def _analyze(self) -> None:
        options = self._options()
        if options is None:
            return
        rows, errors = self._rows_from_source()
        if errors:
            self.err_label.configure(text="\n".join(errors[:12]))
        else:
            self.err_label.configure(text="")
        if not rows:
            self.app.status("Анализ: нет строк данных", "warn")
            return
        res = analyze_acquisition(rows, options)
        self.state.analysis = res
        tags = []
        table_rows = []
        for r in res.steps:
            table_rows.append((r.run, r.direction, f"{r.vMid_V:.4g}",
                               format_sci(r.qObserved_C), format_sci(r.qCorrected_C),
                               format_sci(r.cSec_F), format_sci(r.uC_F),
                               "OK" if r.tailSettled else "не уст.",
                               "да" if r.usableForPair else "нет",
                               ";".join(r.flags) if r.flags else "OK"))
            tags.append("ok" if r.usableForPair else ("warn" if r.tailSettled else "fail"))
        self.steps_table.set_rows(table_rows, tags)
        self.pairs_table.set_rows(
            [(p.run, f"{p.vMid_V:.4g}", format_sci(p.cForward_F),
              format_sci(p.cReverseInterpolated_F), format_sci(p.deltaC_F))
             for p in res.pairs])
        if res.errors:
            self.err_label.configure(text=(self.err_label.cget("text") + "\n" if
                                           self.err_label.cget("text") else "") +
                                     "\n".join(res.errors[:12]))
        self.app.status(f"Анализ: {len(res.steps)} шагов, {len(res.pairs)} пар", "ok")

    def _export_steps(self) -> None:
        from tkinter import filedialog, messagebox
        if not self.state.analysis:
            messagebox.showinfo("Экспорт", "Сначала выполните анализ")
            return
        fname = filedialog.asksaveasfilename(defaultextension=".csv",
                                             initialfile="analysis_steps.csv",
                                             filetypes=[("CSV", "*.csv")])
        if fname:
            Path(fname).write_text(analysis_steps_csv(self.state.analysis.steps),
                                   encoding="utf-8-sig")
            self.app.status(f"Экспортировано: {fname}", "ok")

    def _export_pairs(self) -> None:
        from tkinter import filedialog, messagebox
        if not self.state.analysis:
            messagebox.showinfo("Экспорт", "Сначала выполните анализ")
            return
        fname = filedialog.asksaveasfilename(defaultextension=".csv",
                                             initialfile="analysis_pairs.csv",
                                             filetypes=[("CSV", "*.csv")])
        if fname:
            Path(fname).write_text(pairs_csv(self.state.analysis.pairs),
                                   encoding="utf-8-sig")
            self.app.status(f"Экспортировано: {fname}", "ok")

    def refresh(self) -> None:
        pass


class JournalTab:
    """§13: журнал CSV (две схемы), метаданные JSON, импорт."""

    def __init__(self, notebook, app):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        self.state = app.state
        outer = ttk.Frame(getattr(notebook, "content", notebook), padding=10)
        notebook.add(outer, text=" Журнал (§13) ")
        top = ttk.Frame(outer)
        top.pack(fill="x")
        ttk.Label(top, text="Прогон:").pack(side="left")
        self.run_var = tk.StringVar()
        self.run_cb = ttk.Combobox(top, textvariable=self.run_var, state="readonly",
                                   width=40, values=[])
        self.run_cb.pack(side="left", padx=4)
        self.run_cb.bind("<<ComboboxSelected>>", lambda e: self._preview())
        ttk.Label(top, text="Формат:").pack(side="left", padx=(12, 0))
        self.fmt_var = tk.StringVar(value="methodology")
        ttk.Combobox(top, textvariable=self.fmt_var, state="readonly", width=36,
                     values=["methodology", "qscv_final"]).pack(side="left", padx=4)
        self.fmt_var.trace_add("write", lambda *_: self._preview())
        ttk.Button(top, text="Предпросмотр", command=self._preview).pack(side="left",
                                                                         padx=6)
        ttk.Button(top, text="Сохранить CSV (BOM)", command=self._save_csv).pack(side="left",
                                                                                 padx=4)
        ttk.Button(top, text="Сохранить метаданные JSON",
                   command=self._save_meta).pack(side="left", padx=4)
        ttk.Button(top, text="Импорт CSV → «Анализ»",
                   command=self._import).pack(side="left", padx=4)

        self.header_label = wrap_label(outer, text=HEADER_METHODOLOGY, font=FONT_MONO,
                                       foreground=COLOR_TRUE)
        self.header_label.pack(fill="x", pady=(6, 2))
        self.preview = LogBox(outer, height=20)
        self.preview.frame.pack(fill="both", expand=True)
        wrap_label(outer, text=(
            "Одна строка = одна апертура. Настройки (диапазоны, NPLC/апертура, таймеры, "
            "autozero/фильтры, подготовка) сохраняются отдельно (метаданные JSON)."),
            foreground=COLOR_INFO).pack(fill="x", pady=(4, 0))
        self.refresh()

    def _selected_run(self) -> Optional[RunResult]:
        runs = self.state.runs
        if not runs:
            return None
        sel = self.run_var.get()
        for r in runs:
            if sel == f"{r.label} — {len(r.steps)} шагов":
                return r
        return runs[0]

    def refresh(self) -> None:
        runs = self.state.runs
        self.run_cb.configure(values=[f"{r.label} — {len(r.steps)} шагов" for r in runs])
        if runs:
            self.run_var.set(f"{runs[0].label} — {len(runs[0].steps)} шагов")
        self._preview()

    def _preview(self) -> None:
        run = self._selected_run()
        self.preview.clear()
        fmt = self.fmt_var.get()
        self.header_label.configure(
            text=HEADER_METHODOLOGY if fmt == "methodology" else HEADER_QSCV_FINAL)
        if run is None:
            self.preview.write("— прогонов нет —", "dim")
            return
        text = journal_csv(run, fmt)
        lines = text.splitlines()
        self.preview.write(lines[0], "dim")
        for line in lines[1:]:
            self.preview.write(line)
        self.preview.write(f"… всего строк данных: {len(lines) - 1}", "dim")

    def _save_csv(self) -> None:
        from tkinter import filedialog, messagebox
        run = self._selected_run()
        if run is None:
            messagebox.showinfo("Журнал", "Нет прогонов")
            return
        fmt = self.fmt_var.get()
        fname = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=f"qscv_journal_{fmt}_{run.id}.csv",
            filetypes=[("CSV", "*.csv")])
        if not fname:
            return
        Path(fname).write_text(journal_csv(run, fmt), encoding="utf-8-sig")
        self.app.status(f"Журнал сохранён: {fname}", "ok")

    def _save_meta(self) -> None:
        from tkinter import filedialog, messagebox
        run = self._selected_run()
        if run is None:
            messagebox.showinfo("Метаданные", "Нет прогонов")
            return
        fname = filedialog.asksaveasfilename(
            defaultextension=".json", initialfile=f"qscv_meta_{run.id}.json",
            filetypes=[("JSON", "*.json")])
        if not fname:
            return
        Path(fname).write_text(journal_metadata(run), encoding="utf-8")
        self.app.status(f"Метаданные сохранены: {fname}", "ok")

    def _import(self) -> None:
        from tkinter import filedialog, messagebox
        fname = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not fname:
            return
        text = Path(fname).read_text(encoding="utf-8-sig")
        rows, errors = parse_acquisition_csv(text)
        if errors and not rows:
            messagebox.showerror("Импорт", "\n".join(errors[:8]))
            return
        self.state.imported_csv_text = text
        self.app.analysis_tab.source_var.set("file")
        self.app.analysis_tab.file_label.configure(text=fname + f" ({len(rows)} строк)")
        self.app.status(f"Импортировано {len(rows)} строк — вкладка «Анализ данных»", "ok")
        if errors:
            self.app.status("\n".join(errors[:6]), "warn")
        self.app.select_tab("analysis")

    def refresh_if_needed(self) -> None:
        self.refresh()


class ReferenceTab:
    """§2–3, §8–11, §14: термины, формулы, интерактивные примеры, библиография."""

    BIBLIOGRAPHY = [
        ("F. E. Terman. An investigation of surface states at a silicon/silicon oxide "
         "interface employing metal-oxide-silicon diodes. Solid-State Electronics, 5 (1962).",
         "DOI: 10.1016/0038-1101(62)90111-9"),
        ("C. N. Berglund. Surface states at steam-grown silicon–silicon dioxide interfaces. "
         "IEEE Transactions on Electron Devices, ED-13 (1966) 701–705.",
         "DOI: 10.1109/T-ED.1966.15827"),
        ("M. Kuhn. A quasi-static technique for MOS C–V and surface state measurements. "
         "Solid-State Electronics, 13 (1970) 873–885.",
         "DOI: 10.1016/0038-1101(70)90073-0"),
        ("M. Kuhn, E. H. Nicollian. Fundamental limitations in the use of the quasi-static "
         "technique for MOS C–V measurements. J. Electrochem. Soc., 118 (1971).",
         "DOI: 10.1149/1.2408053"),
        ("J. Schmitz et al. Leakage current correction in quasi-static C–V measurements. "
         "ICMTS 2004.", "конференция ICMTS"),
        ("Keysight. B2900B/BL Series Precision Source/Measure Unit — Programming Guide.",
         "keysight.com"),
        ("Keysight. B2900B/BL Series Precision Source/Measure Unit — SCPI Command Reference.",
         "keysight.com"),
        ("Keysight. B2900B/BL Series Precision Source/Measure Unit — User's Guide.",
         "keysight.com"),
        ("Keysight. Quasi-Static C–V Measurement (Application Note 5992-0436).",
         "keysight.com"),
        ("Stampfer. Capacitance–Voltage Measurements — раздел диссертации (TU Wien, "
         "Institut für Mikroelektronik): времена отклика дефектов и их влияние на C–V.",
         "iue.tuwien.ac.at/phd/stampfer"),
        ("Static Capacitance-Voltage Measurements (отчёт OSTI 2311448).",
         "osti.gov/servlets/purl/2311448"),
        ("OpenStax. University Physics Vol. 2, §9.1 (электрический ток, скорость дрейфа).",
         "openstax.org"),
    ]

    def __init__(self, notebook, app):
        from tkinter import ttk
        self.app = app
        outer = ttk.Frame(getattr(notebook, "content", notebook), padding=10)
        notebook.add(outer, text=" Справочник ")
        canvas = ttk.Frame(outer)
        canvas.pack(fill="both", expand=True)

        # --- §2 ---
        s2 = ttk.LabelFrame(canvas, text="§2. Термины и энергия", padding=8)
        s2.pack(fill="x", pady=3)
        ttk.Label(s2, text="I = dQ/dt [А = Кл/с]     V = dW/dQ [В = Дж/Кл]\n"
                           "P(t) = V·I               W_port = ∫ V·I dt",
                  font=FONT_MONO, justify="left").pack(anchor="w")
        analogy = ttk.Frame(s2)
        analogy.pack(anchor="w", pady=4)
        self._analogy_table = DataTable(analogy, [
            ("el", "Электрическая величина", 200, "w"),
            ("mech", "Механическая аналогия", 240, "w"),
        ], max_height=7)
        self._analogy_table.frame.pack(fill="x")
        self._analogy_table.set_rows([
            ("Заряд Q", "обобщённое перемещение"),
            ("Ток dQ/dt", "скорость"),
            ("Напряжение V", "обобщённая сила"),
            ("Ёмкость dQ/dV", "податливость"),
            ("Обратная ёмкость dV/dQ", "дифференциальная жёсткость"),
            ("V·I", "мощность"),
            ("Интеграл V dQ", "работа"),
        ])
        wrap_label(s2, text="Аналогия верна как язык обобщённых координат, а не как "
                            "утверждение о буквальной механической пружине. CV²/2 — энергия "
                            "идеальной линейной ёмкости, не кинетическая энергия носителей.",
                   foreground=COLOR_INFO).pack(fill="x")

        # --- §3 ---
        s3 = ttk.LabelFrame(canvas, text="§3. Теория квазистатической C–V", padding=8)
        s3.pack(fill="x", pady=3)
        wrap_label(s3, text=(
            "C_qs(V) = dQ_eq/dV — производная равновесного заряда; измерение должно быть "
            "достаточно медленным, чтобы состояние успевало следовать за смещением.\n"
            "Метод Куна: C = I/(dV/dt) — при непрерывном линейном ramp.\n"
            "Ступенчатый sweep: C_sec,k = ΔQ_k/ΔV_DUT,k — секущая на середине интервала; "
            "зависит от длительности окна наблюдения и подготовки.")).pack(fill="x")
        badge(s3, "Ступенчатый sweep SMU требует регистрировать заряд перехода, а не делить "
                  "одиночный ток на ΔV/dwell.", "warn", wrap=True).pack(fill="x", pady=2)

        # --- §8 интерактивный ---
        s8 = ttk.LabelFrame(canvas, text="§8. Численный пример (интерактивный)", padding=8)
        s8.pack(fill="x", pady=3)
        import tkinter as tk
        s8f = ttk.Frame(s8)
        s8f.pack(anchor="w")
        self.s8_dv = self._ref_num(s8f, "ΔV, В", 0.01)
        self.s8_w = self._ref_num(s8f, "Длительность апертуры w, с", 0.001)
        self.s8_text = tk.Text(s8, height=5, width=44, font=FONT_MONO)
        self.s8_text.pack(anchor="w", pady=4)
        self.s8_text.insert("1.0", "5e-9\n3e-9\n1.5e-9\n0.4e-9\n1e-10")
        s8b = ttk.Frame(s8)
        s8b.pack(anchor="w")
        ttk.Button(s8b, text="Пересчитать", command=self._s8_calc).pack(side="left")
        ttk.Button(s8b, text="Проверить пример §8", command=self._s8_check).pack(
            side="left", padx=6)
        self.s8_result = ttk.Label(s8, text="", font=FONT_MONO, justify="left")
        self.s8_result.pack(anchor="w", pady=2)
        wrap_label(s8, text=(
            "ΔV=0.01 В. Пять последовательных апертур по 1 мс дали после коррекции токи "
            "5, 3, 1.5, 0.4 и 0.1 нА. Зарегистрированный заряд: 10 пКл. Секущая: 1 нФ.\n"
            "Это полная ёмкость только если отсутствуют существенные пропущенное начало и хвост."),
            foreground=COLOR_INFO).pack(fill="x")

        # --- §10 интерактивный ---
        s10 = ttk.LabelFrame(canvas, text="§10. Энергия (интерактивный расчёт)", padding=8)
        s10.pack(fill="x", pady=3)
        s10f = ttk.Frame(s10)
        s10f.pack(anchor="w")
        self.s10_c = self._ref_num(s10f, "C, нФ", 1.0)
        self.s10_v1 = self._ref_num(s10f, "V₁, В", 0.0)
        self.s10_v2 = self._ref_num(s10f, "V₂, В", 1.0)
        ttk.Button(s10f, text="Пересчитать", command=self._s10_calc).pack(side="left",
                                                                          padx=6)
        ttk.Button(s10f, text="Пресет: C=1 нФ, V1=0, V2=1 В → 0.5 нДж",
                   command=self._s10_preset).pack(side="left")
        self.s10_result = ttk.Label(s10, text="", font=FONT_MONO)
        self.s10_result.pack(anchor="w", pady=2)
        wrap_label(s10, text=(
            "W_port = ∫ V·I dt — работа порта за переход.  U = ½·C·V² — энергия идеальной "
            "линейной ёмкости.  ΔU = ∫ V dQ — для нелинейной обратимой Q(V).\n"
            "Баланс: W_port = ΔU + Q_heat,out — при утечке, trapping и гистерезисе работа "
            "порта не равна автоматически изменению запасённой энергии.\n"
            "Произведение отдельных средних V и I в общем случае не равно среднему V·I."),
            foreground=COLOR_INFO).pack(fill="x")

        # --- §11 интерактивный ---
        s11 = ttk.LabelFrame(canvas, text="§11. Кинетическая энергия носителей "
                                          "(интерактивный расчёт)", padding=8)
        s11.pack(fill="x", pady=3)
        s11f = ttk.Frame(s11)
        s11f.pack(anchor="w")
        self.s11_i = self._ref_num(s11f, "Ток I, А", 1e-9)
        self.s11_n = self._ref_num(s11f, "n, см⁻³", 1e16)
        self.s11_a = self._ref_num(s11f, "A, см²", 1e-4)
        self.s11_l = self._ref_num(s11f, "L, см", 1e-4)
        self.s11_m = self._ref_num(s11f, "m*/m_e", 1.0)
        ttk.Button(s11f, text="Пересчитать", command=self._s11_calc).pack(side="left",
                                                                          padx=6)
        self.s11_result = ttk.Label(s11, text="", font=FONT_MONO, justify="left")
        self.s11_result.pack(anchor="w", pady=2)
        wrap_label(s11, text="Константы: q = 1.602·10⁻¹⁹ Кл; m_e = 9.109·10⁻³¹ кг. "
                             "Единицы ввода — см/см²/см⁻³, перевод в СИ автоматически.",
                   foreground=COLOR_TRUE).pack(fill="x")
        badge(s11, "Ограничения модели (§11): B2910BL непосредственно не измеряет скорость "
                   "носителей. Подставлять весь ток SMU в эту формулу нельзя, если он "
                   "включает ток смещения, несколько типов носителей, неоднородные каналы и "
                   "обмен зарядом с ловушками. Ток зарядки MOS не доказывает проводниковый "
                   "перенос через оксид. Модельная энергия направленного движения — не полная "
                   "тепловая энергия, не энергия поля и не V·I.", "fail", wrap=True).pack(
            fill="x", pady=2)

        # --- §9/§12 ---
        s912 = ttk.LabelFrame(canvas, text="§9. Хвост и §12. Неопределённость", padding=8)
        s912.pack(fill="x", pady=3)
        wrap_label(s912, text=(
            "Критерий установления хвоста (§9): |B| + k·u(B) ≤ I_lim,  |S| + k·u(S) ≤ S_lim\n"
            "Аппроксимация последних N окон: i = B + S(t − t̄). При k=1.96 нормальная "
            "интерпретация лишь приближённая; это не доказательство исчезновения всех "
            "медленных процессов.\n"
            "Неопределённость заряда (§12): u²(Q_obs) ≈ Σ [w_j²·u²(I_j−L_j) + "
            "(I_j−L_j)²·u²(w_j)],  w_j = b_j − a_j.\n"
            "Малый ток может иметь большой интеграл на длинном времени. Общие offset/gain-"
            "члены не усредняются как независимый шум.")).pack(fill="x")

        # --- §14 ---
        s14 = ttk.LabelFrame(canvas, text="§14. Библиография", padding=8)
        s14.pack(fill="x", pady=3)
        for i, (text, ref) in enumerate(self.BIBLIOGRAPHY, 1):
            wrap_label(s14, text=f"{i}. {text}  [{ref}]",
                       foreground=COLOR_INFO).pack(fill="x")

        # --- Границы применимости ---
        lim = ttk.LabelFrame(canvas, text="Границы применимости — что модель и анализ "
                                          "НЕ доказывают", padding=8)
        lim.pack(fill="x", pady=3)
        for line in (
            "Пассивная линейная модель — структурная причинность выбранного класса моделей, "
            "не доказательство, что реальный DUT относится к нему.",
            "Fast/slow ≠ автоматически capacitance/traps: медленный ток дают RC тракта, "
            "генерация, абсорбция, контакты, drift.",
            "Для идентификации ловушек нужны эталонные RC, вариации подготовки/температуры "
            "и независимая электростатика.",
        ):
            wrap_label(lim, text="• " + line).pack(fill="x")

        self._s8_calc()
        self._s10_calc()
        self._s11_calc()

    def _ref_num(self, parent, label, value):
        from tkinter import ttk
        f = EngField(parent, label, "", width=11)
        box = ttk.Frame(parent)
        box.pack(side="left", padx=6)
        ttk.Label(box, text=label).pack(side="left")
        f.frame.pack(side="left")
        f.set(value)
        return f

    def _s8_calc(self) -> None:
        dv = self.s8_dv.get() or 0.0
        w = self.s8_w.get() or 0.0
        currents = []
        for line in self.s8_text.get("1.0", "end").splitlines():
            try:
                v = float(line.strip().replace(",", "."))
                if math.isfinite(v):
                    currents.append(v)
            except ValueError:
                continue
        q_obs = sum(i * w for i in currents)
        c_sec = q_obs / dv if dv else math.nan
        self._s8_q, self._s8_c = q_obs, c_sec
        self.s8_result.configure(text=(
            f"ΔQ_obs = Σ Ī_j·w_j ({len(currents)} окон) = {format_coulombs(q_obs)}\n"
            f"C_sec = ΔQ/ΔV = {format_farads(c_sec)}"))

    def _s8_check(self) -> None:
        self._s8_calc()
        q_ok = abs(self._s8_q - 10e-12) <= 0.1e-12
        c_ok = abs(self._s8_c - 1e-9) <= 0.01e-9
        if q_ok and c_ok:
            self.app.status("Пример §8: PASS — ΔQ ≈ 10 пКл, C_sec ≈ 1 нФ", "ok")
        else:
            self.app.status("Пример §8: FAIL — значения не соответствуют примеру", "fail")

    def _s10_calc(self) -> None:
        c = (self.s10_c.get() or 0.0) * 1e-9
        v1 = self.s10_v1.get() or 0.0
        v2 = self.s10_v2.get() or 0.0
        du = 0.5 * c * (v2 * v2 - v1 * v1)
        self.s10_result.configure(text=f"ΔU = ½·C·(V₂² − V₁²) = {format_joules(du)}")

    def _s10_preset(self) -> None:
        self.s10_c.set(1.0)
        self.s10_v1.set(0.0)
        self.s10_v2.set(1.0)
        self._s10_calc()

    def _s11_calc(self) -> None:
        i_a = self.s11_i.get() or 0.0
        n_cm3 = self.s11_n.get() or 0.0
        a_cm2 = self.s11_a.get() or 0.0
        l_cm = self.s11_l.get() or 0.0
        m_star = self.s11_m.get() or 1.0
        n_m3 = n_cm3 * 1e6
        a_m2 = a_cm2 * 1e-4
        m_kg = m_star * M_E
        vd = i_a / (n_m3 * Q_E * a_m2) if n_m3 > 0 and a_m2 > 0 else math.nan
        e_drift = 0.5 * m_kg * vd * vd
        n_carriers = n_cm3 * a_cm2 * l_cm
        e_total = 0.5 * n_carriers * m_kg * vd * vd
        self.s11_result.configure(text=(
            f"v_d = I/(n·q·A) = {format_eng(vd, 'м/с')}\n"
            f"E_drift = ½·m*·v_d² = {format_joules(e_drift)} ({format_eng(e_drift / Q_E, 'эВ')})\n"
            f"число носителей n·A·L = {n_carriers:.3e}\n"
            f"E_total = ½·n·A·L·m*·v_d² = {format_joules(e_total)}"))

    def refresh(self) -> None:
        pass

# ============================== Приложение и точка входа ==============================

CONFIG_FILENAME = "qscvHF_b2910bl712_config.json"


class AppState:
    """Общее состояние: паспорта, конфигурация, результаты, подключение VISA."""

    def __init__(self, config_path: Optional[Path] = None):
        self.instrument = InstrumentPassport()
        self.config = MeasurementConfig()
        self.dut_label = "demo_qscv"
        self.runs: List[RunResult] = []
        self.verification: Optional[VerificationResult] = None
        self.analysis: Optional[AnalyzeResult] = None
        self.verification_request = VerificationRequest()
        self.e712 = E712Config()  # паспорт Е7-12 (адресация — панель приборов)
        self.imported_csv_text = ""
        self.visa = VisaInstrument("GPIB0::17::INSTR")
        # v1.6.0: панель «Приборы и тип измерения» — конфигурации VISA обоих
        # приборов РЯДОМ; адресация Е7-12 и тип сохраняются в конфиге.
        self.smu_visa_resource = "GPIB0::17::INSTR"
        self.mtype = "qs"  # выбранный тип измерения (ключ MEASUREMENT_TYPE_TABLE)
        # VISA-сессия Е7-12 (СОБСТВЕННЫЙ ресурс UsbGpib V2, отдельная от SMU);
        # открывает/закрывает панель приборов, движок использует в hf_zero-hw.
        self.e712_driver: Optional[E712Driver] = None
        self.config_path = config_path or (Path(__file__).parent / CONFIG_FILENAME)

    def current_dut(self) -> DutModel:
        return DUT_PRESETS.get(self.dut_label, DUT_PRESETS["demo_qscv"])

    # ------------------------------ сохранение/загрузка ------------------------------

    def save(self) -> None:
        payload = {
            "version": APP_VERSION,
            "instrument": self.instrument.__dict__,
            "config": _config_to_dict(self.config),
            "dut_label": self.dut_label,
            # v1.6.0: панель приборов — обе конфигурации VISA и тип измерения
            "smu_visa_resource": self.smu_visa_resource,
            "mtype": self.mtype,
            "e712": {
                "gpibAddr": self.e712.gpibAddr, "level": self.e712.level,
                "range": self.e712.range if self.e712.range == "AUTO" else int(self.e712.range),
                "averages": self.e712.averages, "cycleTime_s": self.e712.cycleTime_s,
                "timeBoundS_s": self.e712.timeBoundS_s, "vacRms_V": self.e712.vacRms_V,
                "rBias_ohm": self.e712.rBias_ohm,
                "uC_rel": self.e712.uC_rel, "uGAbs_S": self.e712.uGAbs_S,
                "visaResource": self.e712.visaResource,
            },
            "verification_request": {
                "refType": self.verification_request.refType,
                "cRef_F": self.verification_request.cRef_F,
                "rRef_ohm": self.verification_request.rRef_ohm,
                "dv_V": self.verification_request.dv_V,
                "tolerancePct": self.verification_request.tolerancePct,
                "noise_A": self.verification_request.noise_A,
                "timing": self.verification_request.timing.__dict__,
            },
        }
        try:
            self.config_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
        except OSError:
            pass

    def load(self) -> bool:
        if not self.config_path.exists():
            return False
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False
        try:
            instr = data.get("instrument", {})
            for k, v in instr.items():
                if hasattr(self.instrument, k):
                    setattr(self.instrument, k, v)
            cfg = MeasurementConfig()
            for k, v in data.get("config", {}).items():
                if k in ("ramp", "protection"):
                    continue  # вложенные паспорта — разбираются ниже как объекты
                if hasattr(cfg, k):
                    setattr(cfg, k, v)
            # Рампа и защита (v1.4.0): вложенные паспорта — из словарей
            rcfg = data.get("config", {}).get("ramp")
            if isinstance(rcfg, dict):
                for k, v in rcfg.items():
                    if hasattr(cfg.ramp, k):
                        setattr(cfg.ramp, k, v)
            pcfg = data.get("config", {}).get("protection")
            if isinstance(pcfg, dict):
                if "enabled" in pcfg:
                    cfg.protection.enabled = bool(pcfg["enabled"])
                dcfg = pcfg.get("detector") or {}
                for k, v in dcfg.items():
                    if hasattr(cfg.protection.detector, k):
                        setattr(cfg.protection.detector, k, v)
            self.config = cfg
            if data.get("dut_label") in DUT_PRESETS:
                self.dut_label = data["dut_label"]
            # v1.6.0: панель приборов — ресурс SMU и тип (неизвестный ключ типа
            # отбрасывается — тип обязан быть строкой таблицы типов)
            smu_res = data.get("smu_visa_resource")
            if isinstance(smu_res, str) and smu_res.strip():
                self.smu_visa_resource = smu_res.strip()
            mtype = data.get("mtype")
            if isinstance(mtype, str) and mtype in MEASUREMENT_TYPE_TABLE:
                self.mtype = mtype
            e7 = data.get("e712", {})
            if e7:
                self.e712.gpibAddr = int(e7.get("gpibAddr", 1))
                self.e712.level = str(e7.get("level", "x0.1"))
                rng = e7.get("range", "AUTO")
                self.e712.range = rng if rng == "AUTO" else int(rng)
                self.e712.averages = int(e7.get("averages", 1))
                self.e712.cycleTime_s = float(e7.get("cycleTime_s", 0.3))
                self.e712.timeBoundS_s = float(e7.get("timeBoundS_s", 0.05))
                self.e712.vacRms_V = float(e7.get("vacRms_V", 0.1))
                self.e712.rBias_ohm = float(e7.get("rBias_ohm", 20000.0))
                self.e712.uC_rel = float(e7.get("uC_rel", 1e-4))
                self.e712.uGAbs_S = float(e7.get("uGAbs_S", 1e-10))
                self.e712.visaResource = str(e7.get("visaResource", ""))
            vr = data.get("verification_request", {})
            if vr:
                self.verification_request.refType = vr.get("refType", "rc")
                self.verification_request.cRef_F = float(vr.get("cRef_F", 1e-9))
                self.verification_request.rRef_ohm = float(vr.get("rRef_ohm", 1e6))
                self.verification_request.dv_V = float(vr.get("dv_V", 0.02))
                self.verification_request.tolerancePct = float(vr.get("tolerancePct", 2))
                self.verification_request.noise_A = float(vr.get("noise_A", 2e-13))
                t = vr.get("timing", {})
                for k in ("interval_s", "aperture_s", "tranDelay_s", "acqDelay_s",
                          "tranTime_s", "count"):
                    if k in t:
                        setattr(self.verification_request.timing, k, t[k])
            return True
        except (TypeError, ValueError, KeyError):
            return False


class FrontPanelStrip:
    """ПАНЕЛЬ ПРИБОРА (v2.0.0) — постоянно видимая полоса НАД рабочим местом.

    Как передняя панель прибора (Keysight EasyEXPERT, Quick I/V для B2900,
    Keithley KickStart, LabVIEW-панели): «▶ Выполнить» и «■ Стоп» — всегда
    на экране при любой секции рабочего места; индикаторы состояния
    (СИМ|ПРИБОР · ВЫП · ВЧ Е7-12 · ЗАЩИТА); тонкий прогресс с подписью;
    Live-показания (DUT, рампа, I_comp, протокол). Панель НЕ содержит
    собственной логики измерения — только индикация и вызов методов секции
    «Измерение (§7)» (MeasurementTab._start/_stop); состояние — из App."""

    def __init__(self, root, app):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        self._busy = False
        self.frame = ttk.Frame(root, padding=(12, 6, 12, 4))
        self.frame.pack(side="top", fill="x")

        # --- Строка 1: заголовок + кнопки Run/Стоп (всегда под рукой) ---
        row1 = ttk.Frame(self.frame)
        row1.pack(fill="x")
        title_box = ttk.Frame(row1)
        title_box.pack(side="left")
        ttk.Label(title_box, text="QSCV(B2910BL)HFCV(Е7-12)",
                  font=("", 12, "bold")).pack(side="left")
        ttk.Label(title_box, text="   Панель прибора + рабочее место · Методика §1–14 "
                                  "· METHOD (QS+HF)",
                  foreground=COLOR_INFO, font=FONT_SMALL).pack(side="left")
        btns = ttk.Frame(row1)
        btns.pack(side="right")
        self.run_button = ttk.Button(btns, text="▶ Выполнить", padding=(14, 6),
                                     command=self._run)
        self.run_button.pack(side="left")
        self.stop_button = ttk.Button(btns, text="■ Стоп", padding=(10, 6),
                                      command=self._stop, state="disabled")
        self.stop_button.pack(side="left", padx=(10, 0))

        # --- Строка 2: индикаторы состояния + прогресс + показания ---
        row2 = ttk.Frame(self.frame)
        row2.pack(fill="x", pady=(4, 0))
        self.led_frame = ttk.Frame(row2)
        self.led_frame.pack(side="left")
        self.leds: Dict[str, Dict] = {}
        for key, label in (("mode", "СИМ"), ("busy", "ВЫП"),
                           ("hf", "ВЧ Е7-12"), ("prot", "ЗАЩИТА")):
            self.leds[key] = self._make_led(self.led_frame, label)
        self.progress = ttk.Progressbar(row2, length=240, mode="determinate")
        self.progress.pack(side="left", padx=(16, 6))
        self.progress_label = ttk.Label(row2, text="", foreground=COLOR_INFO,
                                        font=FONT_SMALL)
        self.progress_label.pack(side="left")
        self.readout_var = tk.StringVar(value="")
        ttk.Label(row2, textvariable=self.readout_var, font=FONT_MONO,
                  foreground=COLOR_INFO).pack(side="right")

    # ------------------------------ индикаторы ------------------------------

    @staticmethod
    def _make_led(parent, label: str) -> Dict:
        """Индикатор-«светодиод»: символ ● цветом состояния + подпись."""
        from tkinter import ttk
        box = ttk.Frame(parent)
        box.pack(side="left", padx=(0, 14))
        dot = ttk.Label(box, text="●", foreground=COLOR_TRUE, font=("", 11, "bold"))
        dot.pack(side="left")
        cap = ttk.Label(box, text=label, foreground=COLOR_INFO, font=FONT_SMALL)
        cap.pack(side="left", padx=(3, 0))
        return dict(box=box, dot=dot, cap=cap)

    def _set_led(self, key: str, color: str, caption: Optional[str] = None) -> None:
        """Зажечь индикатор: цвет точки и (по желанию) подпись."""
        led = self.leds.get(key)
        if led is None:
            return
        try:
            led["dot"].configure(foreground=color)
            if caption is not None:
                led["cap"].configure(text=caption)
        except Exception:  # noqa: BLE001 — индикация не роняет панель
            pass  # виджеты уже разрушены (закрытие окна)

    # ------------------------------ состояние ------------------------------

    def set_busy(self, app, busy: bool) -> None:
        """Пуск/завершение измерения: кнопки Run/Стоп и индикатор ВЫП."""
        self._busy = busy
        try:
            self.run_button.configure(state="disabled" if busy else "normal")
            self.stop_button.configure(state="normal" if busy else "disabled")
            if busy:
                self._set_led("busy", COLOR_WARN)
                self.progress.configure(value=0)
                self.progress_label.configure(text="выполняется…")
            else:
                self._set_led("busy", COLOR_TRUE)
        except Exception:  # noqa: BLE001 — индикация не роняет панель
            pass  # виджеты уже разрушены (закрытие окна)
        self.refresh_readouts(app)

    def set_progress(self, app, fraction: float, text: str) -> None:
        """Прогресс измерения (зеркало прогресса секции «Измерение (§7)»)."""
        try:
            self.progress.configure(value=max(0.0, min(100.0, fraction)))
            self.progress_label.configure(text=text)
        except Exception:  # noqa: BLE001 — индикация не роняет панель
            pass  # виджеты уже разрушены (закрытие окна)

    def refresh_readouts(self, app) -> None:
        """Живые показания и индикаторы — по текущему состоянию App/паспорта."""
        state = getattr(app, "state", None)
        if state is None:
            return
        cfg = state.config
        # СИМ|ПРИБОР: режим SMU с панели «Приборы и тип измерения» (§7).
        mode_var = getattr(getattr(app, "measurement_tab", None), "mode_var", None)
        if mode_var is not None and mode_var.get() == "hw":
            self._set_led("mode", COLOR_WARN, "ПРИБОР")
        else:
            self._set_led("mode", COLOR_OK, "СИМ")
        # ВЫП: выполняется измерение (amber) / покой (серый).
        self._set_led("busy", COLOR_WARN if self._busy else COLOR_TRUE)
        # ВЧ Е7-12: выбранный тип измерения включает ВЧ (таблица типов).
        rule = MEASUREMENT_TYPE_TABLE.get(state.mtype)
        self._set_led("hf", COLOR_HF if rule is not None and rule.hf else COLOR_TRUE)
        # ЗАЩИТА: включена (зелёный) / сработала в последнем прогоне (красный).
        prot = getattr(cfg, "protection", None)
        if prot is not None and prot.enabled:
            tripped = any(r.protection is not None and
                          (r.protection.triggered or r.protection.damaged)
                          for r in state.runs)
            self._set_led("prot", COLOR_FAIL if tripped else COLOR_OK)
        else:
            self._set_led("prot", COLOR_TRUE)
        proto = "B" if cfg.protocol == "aperture_charge" else "A"
        try:
            self.readout_var.set(
                f"DUT: {state.dut_label} · V {cfg.vStart_V:g}…{cfg.vEnd_V:g} В · "
                f"ΔV {cfg.vStep_V:g} В · I_comp {format_eng(cfg.iCompliance_A, 'А')} · "
                f"протокол {proto}")
        except Exception:  # noqa: BLE001 — индикация не роняет панель
            pass  # виджеты уже разрушены (закрытие окна)

    # ------------------------------ запуск ------------------------------

    def _run(self) -> None:
        """«▶ Выполнить» — запуск измерения секцией «Измерение (§7)» (§7)."""
        if self._busy:
            return
        tab = getattr(self.app, "measurement_tab", None)
        if tab is not None and hasattr(tab, "_start"):
            tab._start()

    def _stop(self) -> None:
        """«■ Стоп» — остановка измерения (§7.3)."""
        tab = getattr(self.app, "measurement_tab", None)
        if tab is not None and hasattr(tab, "_stop"):
            tab._stop()


class GraphStrip:
    """ВЕРХНЯЯ зона рабочего места (v2.0.0): график — НАД настройками.

    Живая кривая видна ПРИ ИЗМЕНЕНИИ ПАРАМЕТРОВ (панель прибора сверху,
    график посередине, настройки внизу — как Keysight EasyEXPERT / Quick I/V
    для B2900 / Keithley KickStart). Две панели-вида, радиокнопки:

    * «C–V (Live)» — интерактивная секущая C–V текущих прогонов
      (InteractivePlotCanvas: прямой/обратный ход, истинное значение модели,
      метка разворота защиты);
    * «3D C_p(V,f)» — модельная поверхность послойного APD (reach-through,
      порт inbox/APD_LAYER) с красным срезом 1 МГц + таблица пригодности
      1 МГц по смещению. Модель считается один раз (кэш модуля) при первом
      выборе вида — GUI не «замерзает»."""

    def __init__(self, parent, app):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        self.frame = ttk.Frame(parent)
        self._3d_built = False

        # --- Панель инструментов: переключатели вида + подпись ---
        bar = ttk.Frame(self.frame, padding=(6, 2))
        bar.pack(fill="x")
        self.mode_var = tk.StringVar(value="cv")
        ttk.Radiobutton(bar, text="C–V (Live)", value="cv", variable=self.mode_var,
                        command=self._mode_changed).pack(side="left")
        ttk.Radiobutton(bar, text="3D C_p(V,f)", value="3d", variable=self.mode_var,
                        command=self._mode_changed).pack(side="left", padx=(10, 0))
        self.caption = ttk.Label(bar, text="", foreground=COLOR_INFO, font=FONT_SMALL)
        self.caption.pack(side="left", padx=(12, 0))

        # --- Вид «C–V (Live)»: секущая C–V текущих прогонов ---
        self.cv_holder = ttk.Frame(self.frame)
        self.cv_holder.pack(fill="both", expand=True)
        self.cv_plot = InteractivePlotCanvas(
            self.cv_holder, x_label="V середины шага, В", y_label="C_sec, Ф",
            title="Секущая C–V (Live)", allow_y_log=True,
            zoom_hint="Live-кривая — обновляется после каждого прогона")
        self.cv_plot.wrap.pack(fill="both", expand=True)

        # --- Вид «3D C_p(V,f)»: поверхность + таблица пригодности (лениво) ---
        self.surf_holder = ttk.Frame(self.frame)
        surf_top = ttk.Frame(self.surf_holder)
        surf_top.pack(fill="both", expand=True)
        self.surface = Surface3DCanvas(surf_top)
        self.surface.frame.pack(side="left", fill="both", expand=True)
        side = ttk.Frame(surf_top)
        side.pack(side="left", fill="y", padx=(8, 0))
        self.suit_table = DataTable(side, [
            ("v", "V, В", 64, "e"),
            ("w", "w, мкм", 70, "e"),
            ("cdep", "C_dep, пФ", 88, "e"),
            ("cp", "C_p(1МГц), пФ", 100, "e"),
            ("delta", "δ, %", 72, "e"),
            ("wtau", "ωτ_eff", 72, "e"),
            ("gpw", "G_p/ω, пФ", 84, "e"),
            ("verdict", "вердикт", 92, "w"),
        ], max_height=10)
        self.suit_table.frame.pack(fill="y")
        wrap_label(self.surf_holder, foreground=COLOR_TRUE, text=(
            "Послойная модель APD (reach-through): параметры условные; источник — "
            "inbox/APD_LAYER/apd_layer_model.py (репозиторий czts-spec/APDCV). "
            "Красная линия — срез f = 1 МГц; цвет — высота (lg C_p, пФ). "
            "δ = 1 − C_p/C_dep: 1 МГц «видит» C_dep только при малом ωτ_eff."
        )).pack(fill="x", pady=(2, 0))
        self.refresh()

    # ------------------------------ переключение вида ------------------------------

    def _mode_changed(self) -> None:
        self.select_mode(self.mode_var.get())

    def select_mode(self, mode: str) -> None:
        """Показать панель графика: «cv» — Live-секущая C–V, «3d» — модельная
        поверхность C_p(V,f) (радиокнопки панели инструментов)."""
        if mode not in ("cv", "3d"):
            mode = "cv"
        self.mode_var.set(mode)
        if mode == "cv":
            self.surf_holder.pack_forget()
            self.cv_holder.pack(fill="both", expand=True)
            self.cv_plot.render()
        else:
            self.cv_holder.pack_forget()
            self._build_3d()
            self.surf_holder.pack(fill="both", expand=True)

    def _build_3d(self) -> None:
        """Поверхность C_p(V,f) — один раз (кэш модели модуля), при первом
        выборе вида «3D»."""
        if self._3d_built:
            return
        self._3d_built = True
        model = get_apd_model()
        ys = [math.log10(f) for f in model["Fg"]]
        z = [[math.log10(v * 1e12) if v > 0 else None for v in row]
             for row in model["Cp_f"]]
        f_meas = APD_CONFIG_DEFAULT["f_meas"]
        j = min(range(len(ys)), key=lambda k: abs(ys[k] - math.log10(f_meas)))
        label = ("срез 1 МГц" if f_meas == 1e6 else f"срез {f_meas:g} Гц")
        self.surface.set_surface(model["V_surf"], ys, z, j, label)
        rows = apd_suitability_table(model)
        self.suit_table.set_rows(
            [(f"{r[0]:.1f}", f"{r[1]:.2f}", f"{r[2]:.3f}", f"{r[3]:.3f}",
              f"{r[4]:.2f}", f"{r[5]:.3f}", f"{r[6]:.3f}", r[7]) for r in rows],
            [("ok" if r[7] == "ok" else ("warn" if r[7] == "граница" else "fail"))
             for r in rows])

    # ------------------------------ Live-обзор C–V ------------------------------

    def refresh(self) -> None:
        """Перестроить Live-секущую C–V по текущим прогонам (после прогона,
        загрузки, смены секции). Прогон — первый с пригодными точками, иначе
        последний; линии+точки по направлениям (таблица DIRECTION_TABLE),
        истинное значение модели (офлайн) — пунктиром, разворот защиты —
        линией-меткой."""
        self.cv_plot.clear()
        runs = getattr(getattr(self.app, "state", None), "runs", [])
        run = None
        for r in runs:
            if any(p.usable and not p.isGuard for p in r.cvCurve):
                run = r
                break
        if run is None and runs:
            run = runs[-1]
        if run is not None and run.cvCurve:
            for rule in DIRECTION_TABLE.values():
                pts = [p for p in run.cvCurve if p.direction == rule.direction
                       and p.usable and not p.isGuard]
                if pts:
                    xs = [p.vMid_V for p in pts]
                    ys = [p.cSec_F for p in pts]
                    self.cv_plot.add_series(f"{rule.short} ход", xs, ys,
                                            color=rule.colorCv, style="line")
                    self.cv_plot.add_series("", xs, ys, color=rule.colorCv,
                                            style="scatter", legend=False)
            tr = [p for p in run.cvCurve if p.cSecTrue_F is not None]
            if tr:
                self.cv_plot.add_series("истинное значение модели",
                                        [p.vMid_V for p in tr],
                                        [p.cSecTrue_F for p in tr],
                                        color=COLOR_TRUE, dash=(5, 4))
            if run.protection is not None and run.protection.triggered \
                    and run.protection.triggerV_V is not None:
                self.cv_plot.add_vline(run.protection.triggerV_V, color="#d97706",
                                       label="разворот защиты")
            self.caption.configure(
                text=f"Live: {run.label} — {len(run.steps)} шагов")
        else:
            self.caption.configure(
                text="Live: прогонов нет — задайте параметры и «▶ Выполнить»")
        self.cv_plot.render()

    def on_run_state(self, busy: bool, n_runs: int) -> None:
        """Состояние прогона в подписи панели (порт page.tsx busy/runs)."""
        if busy:
            self.caption.configure(text="выполняется… (Live C–V обновится "
                                       "по завершении)")
        elif n_runs:
            self.caption.configure(text=f"прогонов: {n_runs}")


class DocumentShell:
    """РАБОЧЕЕ МЕСТО вместо единого документа (v2.0.0; предшественник —
    единый документ опыта v1.4.0, порт page.tsx).

    Панель прибора — сверху (FrontPanelStrip в App, постоянна); здесь —
    оглавление-док слева (те же кнопки-секции в порядке опыта) и ВЕРТИ-
    КАЛЬНЫЙ СПЛИТ PanedWindow: ВЕРХНЯЯ зона — график (GraphStrip: Live-
    секущая C–V / 3D C_p(V,f)), НИЖНЯЯ — настройки АКТИВНОЙ секции
    (прокручиваемый документ одной секции). Кнопка оглавления теперь
    ПЕРЕКЛЮЧАЕТ секцию (как вкладка), а не прокручивает полотно; каждая
    секция при переключении получает refresh (как смена вкладки).

    Интерфейс совместим с прежним ttk.Notebook: кадры секций создаются с
    self.content как master (табы используют getattr(notebook, "content",
    notebook)) и регистрируются add(); install_wheel() сохранён — прокрутка
    документа колесом (bind_all; вложенные холсты секций подменяют
    обработчик на Enter и возвращают его здесь на Leave)."""

    SECTION_KEYS = ["equipment", "passport", "ff", "verification", "measurement",
                    "results", "analysis", "journal", "scpi", "reference"]

    def __init__(self, master, app):
        import tkinter as tk
        from tkinter import ttk
        self.app = app
        self.sections: List[Dict] = []  # {key, title, frame, button}
        self._active_key: Optional[str] = None

        self._host = ttk.Frame(master)
        self._host.pack(fill="both", expand=True)

        body = ttk.Frame(self._host)
        body.pack(fill="both", expand=True)
        self.body = body

        # --- Оглавление-док (слева): переключение секций рабочего места ---
        toc = ttk.Frame(body, padding=(10, 8))
        toc.pack(side="left", fill="y")
        ttk.Label(toc, text="РАБОЧЕЕ МЕСТО", font=FONT_SMALL,
                  foreground=COLOR_INFO).pack(anchor="w", pady=(0, 6))
        self.toc_buttons_frame = ttk.Frame(toc)
        self.toc_buttons_frame.pack(anchor="nw", fill="x")

        # --- Вертикальный сплит: график НАД настройками (v2.0.0) ---
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)
        self.split = ttk.PanedWindow(right, orient="vertical")
        self.split.pack(fill="both", expand=True)
        # ВЕРХНЯЯ зона — график (вес 3): Live-кривая видна при изменении
        # параметров (EasyEXPERT/Quick I/KickStart-парадигма).
        self.graph_strip = GraphStrip(self.split, app)
        self.split.add(self.graph_strip.frame, weight=3)
        # НИЖНЯЯ зона — настройки активной секции (прокручиваемый документ).
        wrap = ttk.Frame(self.split)
        self.split.add(wrap, weight=2)
        self.canvas = tk.Canvas(wrap, highlightthickness=0, bg="#FAFAFA")
        self.vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="right", fill="y")
        self.content = ttk.Frame(self.canvas, padding=(14, 10))
        self._win = self.canvas.create_window((0, 0), window=self.content, anchor="nw")

        def _inner_configure(_event) -> None:
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        def _canvas_configure(event) -> None:
            self.canvas.itemconfigure(self._win, width=event.width)

        self.content.bind("<Configure>", _inner_configure)
        self.canvas.bind("<Configure>", _canvas_configure)
        # Колесо — прокрутка документа активной секции; график сам блокирует
        # событие ("break").
        self.install_wheel()

    def _wheel_all(self, event):
        """Прокрутка нижней зоны (настройки активной секции) колесом
        (Win/mac: MouseWheel; Linux: Button-4/5)."""
        down = 1
        if getattr(event, "num", 0) == 4:
            down = -1
        elif getattr(event, "delta", 0) < 0:
            down = 1
        elif getattr(event, "delta", 0) > 0:
            down = -1
        first, last = self.canvas.yview()
        if first > 0.0 or last < 1.0:
            self.canvas.yview_scroll(down, "units")
        return "break"

    def install_wheel(self) -> None:
        """(Пере)установка прокрутки документа колесом (bind_all: указатель
        может быть над любым вложенным виджетом). Вложенные холсты секций
        подменяют обработчик на Enter и возвращают его здесь на Leave."""
        self.canvas.bind_all("<MouseWheel>", self._wheel_all)
        self.canvas.bind_all("<Button-4>", self._wheel_all)
        self.canvas.bind_all("<Button-5>", self._wheel_all)

    # ------------------------------ интерфейс Notebook ------------------------------

    def add(self, frame, text: str = "") -> None:
        """Регистрирует секцию рабочего места (вместо notebook.add).

        Кадр НЕ упаковывается: упаковывает scroll_to (активная секция видна
        одна; неактивные — pack_forget)."""
        from tkinter import ttk
        key = self.SECTION_KEYS[len(self.sections)] if len(self.sections) < len(self.SECTION_KEYS) \
            else f"section{len(self.sections)}"
        title = text.strip().strip("§§ ")

        def go(_key=key) -> None:
            self.scroll_to(_key)

        btn = ttk.Button(self.toc_buttons_frame, text=text.strip(), command=go)
        btn.pack(anchor="w", fill="x", pady=1)
        self.sections.append(dict(key=key, title=title, frame=frame, button=btn))

    # ------------------------------ навигация ------------------------------

    def scroll_to(self, key: str) -> None:
        """Переключить активную секцию рабочего места (бывший якорь: та же
        навигация по оглавлению, но вместо прокрутки — показ секции)."""
        import tkinter as tk
        for sec in self.sections:
            if sec["key"] == key:
                try:
                    for other in self.sections:
                        if other is not sec:
                            other["frame"].pack_forget()
                    sec["frame"].pack(fill="both", expand=True)
                    self.canvas.yview_moveto(0.0)
                except tk.TclError:
                    pass  # виджеты уже разрушены (закрытие окна)
                self._set_active(key)
                return

    def _set_active(self, key: str) -> None:
        """Подсветка оглавления + refresh активной секции (как смена вкладки)."""
        import tkinter as tk
        if key == self._active_key:
            return
        self._active_key = key
        for sec in self.sections:
            if sec["key"] == key:
                sec["button"].configure(state="disabled")  # выделение текущей секции
            else:
                try:
                    sec["button"].configure(state="normal")
                except tk.TclError:
                    pass  # виджеты уже разрушены (закрытие окна)
        tab = self.app.tabs.get(key) if getattr(self.app, "tabs", None) else None
        if tab is not None and hasattr(tab, "refresh"):
            try:
                tab.refresh()
            except tk.TclError:
                pass  # секция в процессе разрушения (закрытие окна)
        if hasattr(self.app, "refresh_footer"):
            try:
                self.app.refresh_footer()
            except tk.TclError:
                pass  # секция в процессе разрушения (закрытие окна)
        # Живой обзор (верхняя зона) следует за переключением секции: после
        # прогона/загрузки кривая обязана быть свежей на любой секции.
        try:
            self.graph_strip.refresh()
        except tk.TclError:
            pass  # секция в процессе разрушения (закрытие окна)


class App:
    """Главное окно: ПАНЕЛЬ ПРИБОРА + РАБОЧЕЕ МЕСТО (v2.0.0, порт рабочей
    области веб-приложения; как Keysight EasyEXPERT, Quick I/V для B2900,
    Keithley KickStart, LabVIEW): панель прибора сверху (Run/«■ Стоп» и
    индикаторы СИМ|ПРИБОР · ВЫП · ВЧ Е7-12 · ЗАЩИТА — видны всегда), рабочее
    место — оглавление-док слева, вертикальный сплит: график НАД настройками
    (Live-секущая C–V / 3D C_p(V,f)), ниже — активная секция в порядке
    опыта (оборудование → паспорт → фемтофарады → верификация → измерение
    (SMU + ВЧ на одном листе) → результаты → анализ → журнал → SCPI →
    справка), футер с текущими параметрами и строка состояния."""

    TAB_ORDER = DocumentShell.SECTION_KEYS

    def __init__(self, root):
        import tkinter as tk
        self.root = root
        self.state = AppState()
        self.state.load()
        root.title(APP_TITLE)
        # Полотно 1280 точек (порт рабочей области: компоновка фиксирована)
        root.geometry("1280x900")
        root.minsize(1040, 640)

        # Меню.
        menubar = tk.Menu(root)
        filemenu = tk.Menu(menubar, tearoff=0)
        filemenu.add_command(label="Сохранить конфигурацию", command=self._save_config)
        filemenu.add_command(label="Сбросить к заводским значениям",
                             command=self._reset_config)
        filemenu.add_separator()
        filemenu.add_command(label="Выход", command=root.destroy)
        menubar.add_cascade(label="Файл", menu=filemenu)
        helpmenu = tk.Menu(menubar, tearoff=0)
        helpmenu.add_command(label="О программе", command=self._about)
        menubar.add_cascade(label="Справка", menu=helpmenu)
        root.config(menu=menubar)

        # ПАНЕЛЬ ПРИБОРА (v2.0.0): заголовок + «▶ Выполнить»/«■ Стоп» +
        # индикаторы СИМ|ПРИБОР · ВЫП · ВЧ Е7-12 · ЗАЩИТА + прогресс + Live-
        # показания — постоянно видимая полоса НАД рабочим местом.
        self.front_panel = FrontPanelStrip(root, self)

        # Строка состояния (низ окна): перенос по словам — длинные сообщения
        # не обрезаются, высота растёт по заполнению.
        self.status_var = tk.StringVar(value="Готово. Режим по умолчанию — офлайн.")
        self.status_label = wrap_label(root, textvariable=self.status_var,
                                       relief="sunken", anchor="w", padding=4)
        self.status_label.pack(side="bottom", fill="x")

        # Футер документа (модель/схема/протокол + DUT/рампа) — прижат к низу.
        self.footer_var = tk.StringVar(value="")
        wrap_label(root, textvariable=self.footer_var, relief="groove", anchor="w",
                   padding=(8, 3), foreground=COLOR_INFO,
                   font=FONT_MONO).pack(side="bottom", fill="x")

        # РАБОЧЕЕ МЕСТО (v2.0.0): оглавление-док слева + сплит «график над
        # настройками» (создаётся ПЕРЕД секциями: GraphStrip внутри).
        self.doc = DocumentShell(root, self)
        self.graph_strip = self.doc.graph_strip
        self.tabs: Dict[str, object] = {}
        self.equipment_tab = EquipmentTab(self.doc, self)
        self.passport_tab = PassportTab(self.doc, self)
        self.ff_tab = FfTab(self.doc, self)
        self.verification_tab = VerificationTab(self.doc, self)
        # ВЧ опция (Е7-12) — секция документа «Измерение (§7)», не отдельный раздел
        self.measurement_tab = MeasurementTab(self.doc, self)
        self.results_tab = ResultsTab(self.doc, self)
        self.analysis_tab = AnalysisTab(self.doc, self)
        self.journal_tab = JournalTab(self.doc, self)
        self.scpi_tab = ScpiTab(self.doc, self)
        self.reference_tab = ReferenceTab(self.doc, self)
        self.tabs = {
            "equipment": self.equipment_tab, "passport": self.passport_tab,
            "ff": self.ff_tab, "verification": self.verification_tab,
            "measurement": self.measurement_tab,
            "results": self.results_tab,
            "scpi": self.scpi_tab, "analysis": self.analysis_tab,
            "journal": self.journal_tab, "reference": self.reference_tab,
        }
        # Стартовая секция — «Измерение (§7)» (v2.0.0): оператор сразу видит
        # панель прибора, Live-график и параметры на одном экране.
        self.doc.scroll_to("measurement")
        self.refresh_footer()
        root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------ сервис ------------------------------

    def status(self, message: str, kind: str = "info") -> None:
        import tkinter as tk
        self.status_var.set(message)
        color = {"ok": COLOR_OK, "warn": COLOR_WARN, "fail": COLOR_FAIL,
                 "info": "#18181B"}.get(kind, "#18181B")
        try:
            self.status_label.configure(foreground=color)
        except tk.TclError:
            pass  # строка состояния уже разрушена (закрытие окна)

    def set_busy(self, busy: bool) -> None:
        """Индикация режима на панели прибора (порт page.tsx busy/runs):
        кнопки Run/«■ Стоп», светодиод ВЫП и Live-показания; подпись зоны
        графика — «выполняется…» (кривая обновится по завершении)."""
        fp = getattr(self, "front_panel", None)
        if fp is not None:
            fp.set_busy(self, busy)
        gs = getattr(self, "graph_strip", None)
        if gs is not None:
            try:
                gs.on_run_state(busy, len(self.state.runs))
            except Exception:  # noqa: BLE001 — индикация не роняет GUI
                pass  # виджеты уже разрушены (закрытие окна)

    def refresh_footer(self) -> None:
        """Футер: схема/протокол + DUT/compliance/рампа (порт page.tsx)."""
        cfg = self.state.config
        instr = self.state.instrument
        proto = ("Протокол B: зарядовый (апертуры)" if cfg.protocol == "aperture_charge"
                 else "Протокол A: линейная развёртка (Кун)")
        wiring = ("4-проводная схема (Force/Sense HI → затвор)" if instr.wiring == "4w"
                  else "2-проводная схема")
        ramp = cfg.ramp
        ramp_txt = (f"рампа: {'шаг+скорость' if ramp.mode == 'step' else 'скорость'} "
                    f"{ramp.rate_V_per_s:g} В/с · вынос {ramp.guardSteps} шагов"
                    if ramp is not None else "")
        self.footer_var.set(
            f" {instr.model or 'B2910BL'} · {wiring} · {proto}   |   "
            f"DUT: {self.state.dut_label} · I_comp {format_eng(cfg.iCompliance_A, 'А')}"
            f" · {ramp_txt} · защита Е7-12: "
            f"{'ВКЛ' if cfg.protection is not None and cfg.protection.enabled else 'ВЫКЛ'}")
        # Живые показания панели прибора следуют за футером (v2.0.0).
        fp = getattr(self, "front_panel", None)
        if fp is not None:
            fp.refresh_readouts(self)

    def copy_to_clipboard(self, text: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status("Скопировано в буфер обмена", "ok")

    def select_tab(self, key: str) -> None:
        """Прокрутка документа к секции по ключу (якорная навигация)."""
        self.doc.scroll_to(key)

    def _save_config(self) -> None:
        self.state.save()
        self.status(f"Конфигурация сохранена: {self.state.config_path}", "ok")

    def _reset_config(self) -> None:
        self.state.config = MeasurementConfig()
        self.state.dut_label = "demo_qscv"
        self.passport_tab._reload("Конфигурация сброшена к значениям по умолчанию")
        self.refresh_footer()

    def _about(self) -> None:
        from tkinter import messagebox
        messagebox.showinfo("О программе", (
            f"{APP_TITLE}\nВерсия {APP_VERSION}\n\n"
            "Автономный однофайловый скрипт qscvHF_b2910bl712.py — порт веб-приложения "
            "QSCV(B2910BL)HFCV(Е7-12) с расширением диапазона ёмкостей до фемтофарад "
            "и совмещённым опытом QS+HF (METHOD.pdf).\n\n"
            "ИНТЕРФЕЙС — ПАНЕЛЬ ПРИБОРА + РАБОЧЕЕ МЕСТО (как Keysight EasyEXPERT, "
            "Quick I/V для B2900, Keithley KickStart, LabVIEW): Run/■ Стоп и "
            "индикаторы состояния прибора — постоянно видимая панель сверху; "
            "график — ВЫШЕ настроек (Live-кривая видна при изменении параметров); "
            "3D C_p(V,f) — модельная поверхность послойного APD с красным срезом "
            "1 МГц (viridis, вращение перетаскиванием).\n\n"
            "Рампа с выносом (guardSteps шагов за [V_нач, V_кон]) и защита Е7-12 (пробой "
            "DUT): детектор нелинейности I(V) по данным B2910BL, срабатывание → "
            "ОДНОКРАТНЫЙ РАЗВОРОТ РАМПЫ, не блокировка; не успокаивается на обратном "
            "ходу — вердикт «DUT повреждён».\n\n"
            "ВЧ опция (Е7-12, CG, 1 МГц) — в секции «Измерение (§7)» рядом с режимом "
            "SMU: один опыт на одном DUT, запуск общей кнопкой измерения. Смещение от "
            "Е7-12 никогда не используется.\n\n"
            "Основания: методика квазистатических измерений на Keysight B2910BL; "
            "METHOD.pdf (одновременные QS C-V и HF C-V); physical_observer.py (модель DUT); "
            "qscv_final.py (офлайн-анализатор); B2900B/BL Programming Guide и User's Guide "
            "(сверенные SCPI-команды и диапазоны; табл. 2-1/2-7: 10 нА — 10 фА, ±210 В).\n\n"
            "SCPI-команды сверены с официальными документами; autozero и измерительные "
            "фильтры — по SCPI Command Reference. Параметры шумовой модели — входные "
            "данные, не паспортные значения."))

    def _on_close(self) -> None:
        self.state.save()
        if self.state.visa.connected:
            self.state.visa.close()
        # Е7-12 — СОБСТВЕННАЯ VISA-сессия (v1.6.0): закрывается отдельно от SMU.
        if self.state.e712_driver is not None:
            try:
                self.state.e712_driver.close()
            except Exception as e:  # noqa: BLE001 — закрытие не должно ронять
                # выход: отказ виден оператору (строка состояния + журнал КОП)
                self.status(f"Закрытие Е7-12 не завершено: {e}", "warn")
            self.state.e712_driver = None
        self.root.destroy()

    def after(self, ms: int, func) -> None:
        self.root.after(ms, func)


def run_gui() -> int:
    import tkinter as tk
    root = tk.Tk()
    app = App(root)  # якорь lifetime: объект жив на всё время mainloop
    root.mainloop()
    del app
    return EXIT_OK


# ============================== Самопроверка таблиц (v1.5.0) ========================

# ============================== Эталонный офлайн-прогон (v1.8.0) ==============================
# --self-check сверяет не только таблицы с собой, но и ДВИЖОК с ЭТАЛОННЫМИ
# данными: канонические прогоны (фиксированный seed 31) обязаны воспроизводить
# контрольные числа. Числа, а не байты: сравнение с относительным допуском
# устойчиво к libm-различиям платформ (байт-уровень — золотые файлы golden/
# в репозитории, см. README «Воспроизводимость»).


@dataclass(frozen=True)
class GoldenCase:
    """Строка таблицы эталонных прогонов: ключ, рецепт и контрольные числа."""
    key: str
    label: str
    mtype: str                       # строка MEASUREMENT_TYPE_TABLE
    preset: Optional[str]           # ключ FF_CONFIG_PRESETS; None — паспорт по умолчанию
    dut: str                         # ключ DUT_PRESETS
    ver_pass: bool                   # ожидание гейта §6
    ver_err_pct: float               # ошибка верификации, % (допуск сравнения ±0.05)
    verify_deadtime_s: float         # >0 — демонстрация гейта (мёртвое время)
    n_runs: int
    n_steps: int
    n_usable: int
    n_guards: int
    n_pairs: int
    c_first_F: float                 # C_sec первого отчётного (неза щитного) шага
    u_first_F: float                 # его неопределённость


GOLDEN_DEMO_TABLE: List[GoldenCase] = [
    GoldenCase(
        key="default", label="паспорт по умолчанию (qs, соседние окна, RC-эталон §6)",
        mtype="qs", preset=None, dut="demo_qscv",
        ver_pass=True, ver_err_pct=-0.003155914029725768, verify_deadtime_s=0.0,
        n_runs=2, n_steps=32, n_usable=31, n_guards=16, n_pairs=14,
        c_first_F=1.2001845299807664e-09, u_first_F=2.529822128134705e-13),
    GoldenCase(
        key="ff_mos_hf", label="README --preset ff_mos --hf (qs_hf, фФ-эталон §6)",
        mtype="qs_hf", preset="ff_mos", dut="mos_ff_demo",
        ver_pass=True, ver_err_pct=3.008133836339559, verify_deadtime_s=0.0,
        n_runs=2, n_steps=20, n_usable=0, n_guards=16, n_pairs=0,
        c_first_F=1.1117336750927429e-13, u_first_F=7.745966692724658e-15),
    GoldenCase(
        key="gate_deadtime", label="гейт §6: мёртвое время 200 мкс (RC) — FAIL, без измерения",
        mtype="qs", preset=None, dut="demo_qscv",
        ver_pass=False, ver_err_pct=-10.039344656069993, verify_deadtime_s=0.0002,
        n_runs=0, n_steps=0, n_usable=0, n_guards=0, n_pairs=0,
        c_first_F=float("nan"), u_first_F=float("nan")),
]


def _golden_session_rows(runs: List[RunResult]) -> List[AcquisitionRow]:
    """Строки acquisition для парного анализа — СЕССИЯ, как в run_demo:
    обе ветви цикла в одном прогоне (реальный acquisition.csv одной сессии)."""
    rows: List[AcquisitionRow] = []
    for run in runs:
        for st in run.steps:
            for ap in st.apertures:
                rows.append(AcquisitionRow(
                    run="офлайн-опыт", direction=st.direction, step=st.step,
                    v_before_V=st.vBefore_V, v_after_V=st.vAfter_V,
                    a_s=ap.a_s, b_s=ap.b_s, i_A=ap.i_avg_A, u_i_A=ap.u_i_A,
                    leak_A=ap.i_background_A, u_leak_ind_A=0.0, u_dt_s=0.0,
                    pre_settled=st.preSettled))
    return rows


def pyproject_version_self_check() -> List[str]:
    """Согласованность версий: pyproject.toml (если лежит рядом со скриптом)
    обязан объявлять ту же версию, что APP_VERSION (дрейф версий — находка)."""
    findings: List[str] = []
    pyproject = Path(__file__).parent / "pyproject.toml"
    if not pyproject.is_file():
        return findings  # автономный скрипт: pyproject.toml не обязателен
    import re
    text = pyproject.read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if m is None:
        findings.append("pyproject.toml: нет строки version = \"…\" —"
                        " версия не сверена с APP_VERSION")
    elif m.group(1) != APP_VERSION:
        findings.append(f"pyproject.toml: version = {m.group(1)!r}, APP_VERSION = "
                         f"{APP_VERSION!r} — дрейф версий")
    return findings


def golden_demo_self_check() -> List[str]:
    """Эталонный офлайн-прогон: движок против контрольных чисел GOLDEN_DEMO_TABLE.

    Каждый шаг — сверка чисел (с допуском), а не молчаливое прохождение:
    несоответствие становится НАХОДКОЙ с ожиданием и фактом."""
    findings: List[str] = []
    seen: set = set()
    for case in GOLDEN_DEMO_TABLE:
        tag = f"эталон «{case.key}»"
        if case.key in seen:
            findings.append(f"{tag}: дубликат ключа в GOLDEN_DEMO_TABLE")
            continue
        seen.add(case.key)
        if case.preset is None:
            cfg = MeasurementConfig()
        else:
            cfg = next((c for k, _t, _s, c in FF_CONFIG_PRESETS if k == case.preset), None)
            if cfg is None:
                findings.append(f"{tag}: пресет {case.preset} не найден")
                continue
        dut = DUT_PRESETS.get(case.dut)
        if dut is None:
            findings.append(f"{tag}: DUT {case.dut} не найден")
            continue
        # Верификация §6 (гейт): пресет — с фФ-эталоном, иначе паспорт по умолчанию.
        req = VerificationRequest()
        if case.preset is not None:
            c_ff, dv_ff, tol_ff = FF_VERIFY_OF_PRESET.get(case.preset, (100e-15, 1.0, 30.0))
            req = ff_verification_request(c_ff, dv_ff, tol_ff)
        if case.verify_deadtime_s > 0:
            req.timing = replace(req.timing,
                                 interval_s=req.timing.aperture_s + case.verify_deadtime_s)
        ver = execute_verification(req)
        if ver.pass_ != case.ver_pass:
            findings.append(f"{tag}: гейт §6 {'PASS' if ver.pass_ else 'FAIL'}, "
                            f"ожидалось {'PASS' if case.ver_pass else 'FAIL'}")
        if abs(ver.errorRelPct - case.ver_err_pct) > 0.05:
            findings.append(f"{tag}: ошибка верификации {ver.errorRelPct:+.4f} %, "
                            f"ожидалась {case.ver_err_pct:+.4f} %")
        if not case.ver_pass:
            continue  # гейт: измерение не запускается — числа прогона не проверяются
        e712 = (E712Config(gpibAddr=1, visaResource="", level="x0.1", range="AUTO",
                           averages=1, rBias_ohm=20000.0)
                if MEASUREMENT_TYPE_TABLE[case.mtype].hf else None)
        runs = execute_measurement(cfg, dut, seed=31, e712=e712, mtype=case.mtype)
        n_steps = sum(len(r.steps) for r in runs)
        n_usable = sum(1 for r in runs for s in r.steps if s.usableForPair)
        n_guards = sum(1 for r in runs for s in r.steps if s.isGuard)
        analysis = analyze_acquisition(
            _golden_session_rows(runs), AnalyzeOptions(
                model=cfg.fitModel, gapMode=cfg.gapMode,
                gapCurrentBound_A=cfg.gapCurrentBound_A,
                tailPoints=min(cfg.tailPoints, cfg.trigCount),
                tailLimit_A=cfg.tailLimit_A, slopeLimit_A_s=cfg.slopeLimit_A_s,
                kFactor=cfg.kFactor, uCurrentCommon_A=cfg.uCurrentCommon_A,
                uLeakCommon_A=cfg.uLeakCommon_A, uClockRel=cfg.uClockRel,
                uDv_V=cfg.uDv_V))
        counts = (("прогонов", len(runs), case.n_runs),
                  ("шагов", n_steps, case.n_steps),
                  ("пригодных", n_usable, case.n_usable),
                  ("защитных", n_guards, case.n_guards),
                  ("пар", len(analysis.pairs), case.n_pairs))
        for name, fact, expect in counts:
            if fact != expect:
                findings.append(f"{tag}: {name} {fact}, ожидалось {expect}")
        rep = next((s for r in runs for s in r.steps if not s.isGuard), None)
        if rep is None:
            if not math.isnan(case.c_first_F):
                findings.append(f"{tag}: отчётных шагов нет, ожидался C_sec "
                                f"{format_farads(case.c_first_F)}")
        else:
            for name, fact, expect in (("C_sec", rep.cSec_F, case.c_first_F),
                                       ("uC", rep.uC_F, case.u_first_F)):
                if not math.isfinite(expect):
                    findings.append(f"{tag}: эталон {name} не число, а шаг есть")
                elif abs(fact - expect) > 1e-4 * abs(expect):
                    findings.append(f"{tag}: {name} первого отчётного шага "
                                    f"{format_farads(fact)}, ожидалось "
                                    f"{format_farads(expect)}")
    return findings


def run_self_checks(deep: bool = False) -> int:
    """Прогон всех самопроверок таблиц и безопасных операций (ось самоприменения).

    Таблица способна найти ошибки И В СЕБЕ, И В ПРОГРАММЕ ПОД ЕЁ
    УПРАВЛЕНИЕМ — этот прогон и есть доказательство: (1) безопасные
    операции (физический ноль < МЗР, ограничение шкалой, nan-отказ);
    (2) таблица валидации (схема, покрытие полей dataclass, контрольные
    точки операций, встречные декларации); (3) план ветвей с защитой
    (таблица направлений + план по умолчанию: непрерывность рампы,
    полнота циклов, границы ±200 В). Печатает находки; 0 — таблицы
    согласованы с собой и с программой. Возвращает код возврата CLI."""
    # План по умолчанию (cycles=1, forward+reverse) — типовой паспорт
    # программы: план ветвей проверяется и как таблица, и как план.
    default_plan = build_branch_plan(
        MeasurementConfig(),
        build_ramp_plan(MeasurementConfig(),
                        _schedule_period_of(MeasurementConfig())))
    sections: List[Tuple[str, Callable[[], List[str]]]] = [
        ("безопасные операции (физический ноль < МЗР)",
         lambda: self_check_safeops(deep)),
        ("таблица валидации",
         lambda: validation_self_check(False)),
        ("таблица валидации, глубокая",
         lambda: validation_self_check(True)),
        ("таблица типов измерения (4 разновидности на двух приборах)",
         measurement_type_self_check),
        ("таблица направлений (план ветвей с защитой)",
         lambda: branch_plan_self_check(None)),
        ("план ветвей с защитой (план типового паспорта)",
         lambda: branch_plan_self_check(default_plan)),
        ("эталонный офлайн-прогон (движок vs контрольные числа)",
         golden_demo_self_check),
        ("послойная модель APD (порт apd_layer_model.py, чистая стандартная "
         "библиотека)", apd_model_self_check),
        ("версия pyproject.toml (согласованность с APP_VERSION)",
         pyproject_version_self_check),
    ]
    total = 0
    for title, check in sections:
        findings = check()
        if findings:
            total += len(findings)
            print(f"[{title}] находок: {len(findings)}")
            for f in findings:
                print(f"  — {f}")
        else:
            print(f"[{title}] согласовано")
    # Аудит покрытия таблицы — ЧИСЛА (зеро-инструмент: неполнота объявляется
    # числом, а не молчанием): строки/покрытые поля/дыры по каждой области.
    for scope, nums in val_coverage().items():
        print(f"[покрытие {scope}] строк: {nums['строк']}, "
              f"полей покрыто: {nums['полей_покрыто']}, дыр: {nums['дыр']}")
    if total:
        print(f"ИТОГО: {total} находок — таблицы нашли ошибки (в себе или в программе)")
        return 1
    print("ИТОГО: 0 находок — таблицы согласованы и с собой, и с программой")
    return 0


# ============================== CLI: офлайн-демонстрация ==============================

def run_demo(output: Path, dut_label: str = "demo_qscv",
             cfg: Optional[MeasurementConfig] = None,
             e712: Optional[E712Config] = None,
             mtype: Optional[str] = None,
             verification: Optional[VerificationRequest] = None) -> int:
    """Полный офлайн-прогон: верификация-гейт → измерение → журнал/экспорт/SCPI.

    Тип измерения — СТРОКА ТАБЛИЦЫ MEASUREMENT_TYPE_TABLE (введена в v1.6.0):
    mtype=None — вывод по наличию e712 (qs_hf/qs — прежние вызовы). Типы с
    hf=True пишут hf.csv (§11), acquisition с --derive-voltage,
    joint_records (§9) и КОП-журнал Е7-12; типы без QS не пишут QS-кривых
    и SCPI-скрипта развёртки (SMU не участвует или не измеряет ток).
    verification=None — запрос из AppState (эталон RC по умолчанию).

    ГЕЙТ §6: FAIL верификации останавливает измерение (методика §6:
    временной режим не подтверждён — измерение не запускается).

    КОДЫ ВОЗВРАТА (пакетная обработка):
      EXIT_OK (0)      — прогон завершён, файлы записаны;
      EXIT_CONFIG (1)  — ошибка конфигурации (паспорт не согласован);
      EXIT_VERIFY (3)  — гейт верификации §6: FAIL, измерение НЕ запущено.
    Проверяет весь конвейер без GUI (для проверки воспроизводимости
    и пакетной обработки)."""
    output.mkdir(parents=True, exist_ok=True)
    state = AppState(output / "demo_config.json")
    if cfg is None:
        cfg = state.config
    dut = DUT_PRESETS.get(dut_label, DUT_PRESETS["demo_qscv"])
    rule = measurement_type_rule(mtype, e712 is not None)
    if rule.hf:
        validate_e712(e712)

    print(f"QSCV(B2910BL)HFCV(Е7-12) v{APP_VERSION} — офлайн-прогон")
    print(f"Тип измерения: {rule.label} [{rule.short}] — {rule.note}")
    print(f"DUT: {dut.label}")
    if rule.smu_bias:
        print(f"Протокол: {cfg.protocol}, {cfg.vStart_V:g}…{cfg.vEnd_V:g} В, шаг {cfg.vStep_V:g} В, "
              f"направления {'+'.join(cfg.directions)}, циклов {cfg.cycles}")
        try:
            aperture = aperture_from_config(cfg)
            print(f"Апертура: {format_seconds(aperture)}, интервал: "
                  f"{format_seconds(cfg.trigInterval_s)}, окон на шаг: {cfg.trigCount}")
        except ValueError as e:
            print(f"ОШИБКА конфигурации: {e}")
            return EXIT_CONFIG

    # --- Верификация §6 — ГЕЙТ (методика: FAIL останавливает измерение) ---
    ver_req = verification if verification is not None else state.verification_request
    ver = execute_verification(ver_req)
    print(f"Верификация §6 ({ver_req.refType.upper()}, "
          f"{format_farads(ver_req.cRef_F)}): "
          f"{'PASS' if ver.pass_ else 'FAIL'}, ошибка {ver.errorRelPct:+.3f} % "
          f"(допуск ±{ver_req.tolerancePct:g} %)")
    if not ver.pass_:
        # Самодокументирующийся отказ: ЧТО потеряно и ГДЕ (гейт объясняет себя,
        # а не молчит кодом возврата)
        dead = ver_req.timing.interval_s - ver_req.timing.aperture_s
        print(f"ГЕЙТ §6: FAIL — измерение НЕ запущено (код возврата {EXIT_VERIFY}).")
        print(f"  Заряд C·ΔV = {format_coulombs(ver.qExpected_C)}, восстановлено "
              f"{format_coulombs(ver.qRecovered_C)} "
              f"({100 + ver.errorRelPct:.2f} %).")
        if ver.qInGaps_C != 0.0:
            print(f"  Истинное значение заряда в пропусках между окнами: "
                  f"{format_coulombs(ver.qInGaps_C)} — окна не накрывают "
                  "хвост RC (мёртвое время между окнами).")
        if dead > 0:
            print(f"  Мёртвое время между окнами: {format_seconds(dead)} "
                  f"(апертура {format_seconds(ver_req.timing.aperture_s)} < "
                  f"интервал {format_seconds(ver_req.timing.interval_s)}): уменьшите "
                  "интервал до апертуры (соседние окна) или учтите пропуски.")
        print("  Сверьте тайминг с методикой §6 и повторите (см. README «Верификация §6»).")
        return EXIT_VERIFY

    # --- Измерение ---
    t0 = time.time()
    runs = execute_measurement(cfg, dut, seed=31, e712=e712, mtype=rule.key)
    dt = time.time() - t0
    n_steps = sum(len(r.steps) for r in runs)
    print(f"Измерение: {len(runs)} прогонов, {n_steps} шагов за {dt:.2f} с")

    # --- Вывод CSV/JSON/SCPI ---
    for run in runs:
        safe = run.label.replace(", ", "_").replace(" ", "_")
        (output / f"journal_methodology_{safe}.csv").write_text(
            journal_csv(run, "methodology"), encoding="utf-8")
        (output / f"journal_qscv_final_{safe}.csv").write_text(
            journal_csv(run, "qscv_final"), encoding="utf-8")
        (output / f"metadata_{run.id}.json").write_text(journal_metadata(run),
                                                        encoding="utf-8")
        if e712 is not None and run.hfCurve:
            # METHOD §11: hf.csv (строка на HF-измерение) + acquisition с
            # --derive-voltage + joint_records (§9) + КОП-журнал Е7-12
            (output / f"hf_{safe}.csv").write_text(hf_csv(run), encoding="utf-8")
            (output / f"acquisition_derive_{safe}.csv").write_text(
                journal_csv(run, "qscv_final_hf"), encoding="utf-8")
            (output / f"joint_records_{safe}.csv").write_text(
                joint_csv(run), encoding="utf-8")
            kop_steps = [(st.direction, st.step,
                          st.vSourceAfter_V if st.vSourceAfter_V is not None else st.vAfter_V,
                          e712.averages) for st in run.steps if st.hf]
            (output / f"e712_kop_{safe}.log").write_text(
                e712_kop_log(e712, kop_steps), encoding="utf-8")
    (output / "steps.csv").write_text(steps_csv(runs), encoding="utf-8")
    if rule.smu:
        # SCPI-скрипт развёртки — только для типов с SMU (у hf_zero его роль
        # отсутствует: рампы и смещения нет по определению типа). Имя ОДНО —
        # имя скрипта этого приложения (дубликат под старым именем
        # qscv_b2910bl.scpi больше не пишется: байт-в-байт тот же текст).
        script, _cmds, _notes = generate_scpi(cfg, protocol=cfg.protocol,
                                              direction="forward", include_reverse=True,
                                              e712=e712)
        (output / "qscvHF_b2910bl712.scpi").write_text(script, encoding="utf-8")

    # --- Офлайн-анализ (кругозам: журнал → acquisition → шаги/пары) ---
    # Парный анализ (qscv_final) ожидает ОБЕ ветви в ОДНОМ прогоне
    # (реальный acquisition.csv одной сессии несёт обе ветви): строки
    # объединяются по циклу — метка прогона = опыт цикла, направления —
    # в колонке direction (как в журнале прибора).
    rows: List[AcquisitionRow] = []
    for run in runs:
        session = f"офлайн-опыт, цикл {run.cycle}" if cfg.cycles > 1 else "офлайн-опыт"
        for st in run.steps:
            for ap in st.apertures:
                rows.append(AcquisitionRow(
                    run=session, direction=st.direction, step=st.step,
                    v_before_V=st.vBefore_V, v_after_V=st.vAfter_V,
                    a_s=ap.a_s, b_s=ap.b_s, i_A=ap.i_avg_A, u_i_A=ap.u_i_A,
                    leak_A=ap.i_background_A, u_leak_ind_A=0.0, u_dt_s=0.0,
                    pre_settled=st.preSettled))
    analysis = analyze_acquisition(rows, AnalyzeOptions(
        model=cfg.fitModel, gapMode=cfg.gapMode, gapCurrentBound_A=cfg.gapCurrentBound_A,
        tailPoints=min(cfg.tailPoints, cfg.trigCount), tailLimit_A=cfg.tailLimit_A,
        slopeLimit_A_s=cfg.slopeLimit_A_s, kFactor=cfg.kFactor,
        uCurrentCommon_A=cfg.uCurrentCommon_A, uLeakCommon_A=cfg.uLeakCommon_A,
        uClockRel=cfg.uClockRel, uDv_V=cfg.uDv_V))
    (output / "analysis_steps.csv").write_text(analysis_steps_csv(analysis.steps),
                                               encoding="utf-8")
    (output / "analysis_pairs.csv").write_text(pairs_csv(analysis.pairs),
                                               encoding="utf-8")

    # --- Сводка ---
    print("\nСводка по шагам (C_sec на серединах интервалов):")
    for run in runs:
        if not run.cvCurve:
            # ВЧ-типы без QS (таблица: hf_zero / hf_bias): QS-кривой нет,
            # C_sec не определяется — только Cp‖Gp на 1 МГц
            print(f"  {run.label}: {len(run.steps)} шагов — ВЧ-тип без QS: "
                  "C_sec не строится (Cp‖Gp на 1 МГц, см. сводку ВЧ ниже)")
            continue
        usable = sum(1 for s in run.steps if s.usableForPair)
        guards = sum(1 for s in run.steps if s.isGuard)
        stopped = f" ⛔ {STOP_REASON_RU.get(run.stopReason or '', run.stopReason)}" if run.stopped else ""
        print(f"  {run.label}: {len(run.steps)} шагов, пригодно {usable}, "
              f"защитных {guards}{stopped}")
        for st in run.steps[:4]:
            truth = f", истинное значение {format_farads(st.truth.cSecTrue_F)}" if st.truth else ""
            print(f"    шаг {st.step}: {st.vBefore_V:g}→{st.vAfter_V:g} В, "
                  f"C_sec = {format_farads(st.cSec_F)} ± {format_farads(st.uC_F)}{truth}, "
                  f"флаги: {';'.join(st.flags) if st.flags else 'OK'}")
        if len(run.steps) > 4:
            print(f"    … ещё {len(run.steps) - 4} шагов")
    total_guards = sum(1 for r in runs for s in r.steps if s.isGuard)
    if total_guards:
        print(f"  Защитные шаги рампы (RAMP_GUARD) — {total_guards} шт.: исполняются "
              "и измеряются (окно СС/детектора у границ полно), в журнал идут с "
              "isGuard, в отчётный участок [V_нач, V_кон] не входят (вынос рампы).")
    print(f"\nПары прямой/обратный: {len(analysis.pairs)}")
    if not analysis.pairs and rows:
        n_gap_steps = sum(1 for s in analysis.steps if s.gapDuration_s > 0)
        if n_gap_steps:
            print(f"  0 пар: у {n_gap_steps} шагов есть мёртвое время между окнами "
                  "(интервал > апертуры) — парный критерий требует соседних окон "
                  "(интервал == апертуре); ff-пресеты сознательно держат ~10 % "
                  "мёртвого времени (запас на overhead) — пары не строятся "
                  "(задокументированное поведение, см. README «Пропуски и пары»).")
        else:
            print("  0 пар: направления не пересекаются по vMid (см. analysis_steps.csv).")

    # --- Сводка ВЧ C-V (Е7-12) ---
    if e712 is not None:
        for run in runs:
            if not run.hfCurve:
                continue
            n_hf = sum(len(st.hf or []) for st in run.steps)
            inside = sum(1 for p in run.hfCurve if p.insidePlateau)
            print(f"\nВЧ C-V (Е7-12, CG, 1 МГц) — {run.label}: "
                  f"{n_hf} HF-записей, точек на плато {inside}/{len(run.hfCurve)}")
            print(f"  R DC-ветви = {format_ohms(e712.rBias_ohm)}; "
                  f"реконструкция V_DUT = V_S − R·I_bias (§11)")
            for p in run.hfCurve[:4]:
                print(f"    V_DUT = {p.vdc_V:+.5g} В: Cp = {format_farads(p.cP_F)}, "
                      f"Gp = {format_sci(p.g_S, 3)} См, "
                      f"{'плато' if p.insidePlateau else 'ВНЕ ПЛАТО'}")
            if len(run.hfCurve) > 4:
                print(f"    … ещё {len(run.hfCurve) - 4} точек")
        print("\n  Кривые C_sec и Cp НЕ приравниваются (METHOD §9): их разность — "
              "не заряд ловушек без модели соответствующей физической задачи.")
    if analysis.errors:
        print("Замечания анализа:")
        for e in analysis.errors[:10]:
            print(f"  ⚠ {e}")

    # --- фФ-консультант ---
    print("\nфФ-консультант (примеры):")
    for c, dv in ((100e-15, 1.0), (10e-15, 5.0), (1e-15, 20.0), (1e-12, 0.05)):
        res = ff_evaluate(FFInput(c_F=c, dv_V=dv, t_step_s=2.7, aperture_s=0.2,
                                  duty=0.9, u_i_A=10e-15, target_snr=10))
        print(f"  C = {format_farads(c):>9}, ΔV = {dv:>4g} В: SNR = {res.snr:6.2f} — "
              f"{res.verdict}")

    print(f"\nФайлы записаны в: {output.resolve()}")
    return EXIT_OK


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="qscvHF_b2910bl712",
        description="QSCV(B2910BL)HFCV(Е7-12) — квазистатическая C-V + ВЧ C-V (Е7-12) "
                    "(GUI / офлайн-демо). Автономный скрипт: стандартная библиотека Python; "
                    "pyvisa — опционально для реального прибора. Интерфейс — ПАНЕЛЬ ПРИБОРА + "
                    "РАБОЧЕЕ МЕСТО (Run/«■ Стоп» и индикаторы состояния — постоянно видимая "
                    "панель сверху; график — над настройками); тип измерения — 4 разновидности "
                    "на двух приборах (таблица MEASUREMENT_TYPE_TABLE), конфигурации VISA "
                    "обоих приборов — РЯДОМ на панели «Приборы и тип измерения» в секции "
                    "«Измерение (§7)». Рампа с выносом и защита Е7-12 (детектор "
                    "производной утечки → однократный разворот рампы).")
    parser.add_argument("--demo", metavar="DIR", nargs="?", const="qscv_demo",
                        help="офлайн-прогон без GUI: записать CSV/JSON/SCPI в DIR")
    parser.add_argument("--dut", default="demo_qscv",
                        choices=list(DUT_PRESETS.keys()),
                        help="модель DUT для --demo (по умолчанию demo_qscv)")
    parser.add_argument("--preset", default=None,
                        choices=[k for k, *_ in FF_CONFIG_PRESETS],
                        help="фемтофарадный пресет для --demo")
    parser.add_argument("--no-gui", action="store_true",
                        help="не запускать GUI (совместно с --demo)")
    parser.add_argument("--mtype", default=None, metavar="KEY",
                        choices=list(MEASUREMENT_TYPE_TABLE),
                        help="тип измерения — строка ТАБЛИЦЫ типов (v1.6.0, 4 разновидности "
                             "на двух приборах): qs — квазистатическая (только B2910BL; "
                             "Е7-12 ОБЕСТОЧЕН вручную: 1 МГц — неотключаемый аппаратный "
                             "генератор, «выключение 1 МГц» = снятие питания); qs_hf — "
                             "квазистатическая с ВЧ, нойзшейпинг 1 МГц квазистатической "
                             "методики (оба прибора, совмещённый опыт); hf_zero — ВЧ без "
                             "смещения (только Е7-12, точка 0 В); hf_bias — ВЧ со смещением "
                             "(рампа B2910BL, Е7-12 на каждом плато, без QS-тока); "
                             "по умолчанию — вывод по --hf (qs_hf/qs)")
    parser.add_argument("--hf", action="store_true",
                        help="сокращение --mtype qs_hf (совмещённый опыт QS+HF, Е7-12, "
                             "CG, 1 МГц) для --demo: hf.csv (METHOD §11), acquisition "
                             "с --derive-voltage, joint_records.csv (§9), КОП-журнал Е7-12")
    parser.add_argument("--e712-addr", type=int, default=1, metavar="N",
                        help="КОП-адрес Е7-12 (1..30, по умолчанию 1)")
    parser.add_argument("--e712-visa", default="", metavar="RESOURCE",
                        help="собственный VISA-ресурс Е7-12 — адаптер UsbGpib V2 "
                             "(напр. USB0::0x03EB::0x2065::...::INSTR), НЕ ресурс SMU; "
                             "по умолчанию — автопоиск по VID/PID")
    parser.add_argument("--e712-level", default="x0.1", choices=["x0.1", "x1"],
                        help="уровень тест-сигнала Е7-12 (по умолчанию x0.1)")
    parser.add_argument("--e712-range", default="AUTO",
                        choices=["AUTO", "1", "2", "3", "4", "5"],
                        help="предел Е7-12 (по умолчанию АВТ)")
    parser.add_argument("--e712-avg", type=int, default=1, metavar="N",
                        help="усреднение Е7-12: ЗАП-запусков на плато (по умолчанию 1)")
    parser.add_argument("--r-bias-ohm", type=float, default=20000.0, metavar="R",
                        help="сопротивление DC-ветви штатного входа Е7-12 "
                             "(METHOD §2/§11, по умолчанию 20000)")
    parser.add_argument("--verify-deadtime", type=float, default=0.0, metavar="S",
                        help="ДЕМОНСТРАЦИЯ гейта §6: мёртвое время между окнами "
                             "верификации (интервал = апертура + S; по умолчанию 0 — "
                             "соседние окна, PASS). RC-эталон: заряд ~T_мёртв/τ хвоста "
                             "теряется в пропусках → FAIL → код возврата 3, измерение "
                             "не запускается (документировано в README «Верификация §6»)")
    parser.add_argument("--self-check", action="store_true",
                        help="самопроверка таблиц (валидация, план ветвей, "
                             "безопасные операции) + эталонный офлайн-прогон "
                             "(числовые контрольные точки): таблицы ищут ошибки "
                             "в себе, в программе под их управлением и в движке; "
                             "выход 0 — согласовано. Коды возврата: 0 — OK, "
                             "1 — находки, 3 — гейт верификации §6 (только --demo)")
    args = parser.parse_args(argv)

    if args.self_check:
        return run_self_checks(deep=True)

    if args.demo is not None:
        cfg = None
        dut = args.dut
        verification: Optional[VerificationRequest] = None
        if args.preset:
            for key, _title, _sub, preset_cfg in FF_CONFIG_PRESETS:
                if key == args.preset:
                    cfg = preset_cfg
                    dut = FF_DUT_OF_PRESET.get(key, dut)
                    # Верификация фФ-пресета — тот же запрос, что в GUI-консультанте
                    # (кнопки «100 фФ @ 1 В» и т.д.): эталонный конденсатор, шум 10 фА.
                    # БЕЗ этого пресет проверялся бы RC-эталоном по умолчанию —
                    # расхождение CLI c GUI (v1.8.0: исправлено).
                    c_ff, dv_ff, tol_ff = FF_VERIFY_OF_PRESET.get(
                        key, (100e-15, 1.0, 30.0))
                    verification = ff_verification_request(c_ff, dv_ff, tol_ff)
                    break
        if verification is None and args.verify_deadtime > 0:
            # Демонстрация гейта §6: мёртвое время в тайминге верификации
            base = VerificationRequest()
            base.timing = replace(base.timing,
                                   interval_s=base.timing.aperture_s + args.verify_deadtime)
            verification = base
        # Тип измерения — строка таблицы (введена в v1.6.0): явный --mtype; иначе
        # --hf выбирает qs_hf (нойзшейпинг), иначе qs. Таблица сама проверит
        # согласованность типа с наличием паспорта Е7-12 (measurement_type_rule).
        mtype = args.mtype or ("qs_hf" if args.hf else "qs")
        rule = MEASUREMENT_TYPE_TABLE[mtype]
        e712 = None
        if rule.hf:
            e712 = E712Config(
                gpibAddr=args.e712_addr,
                visaResource=(args.e712_visa or "").strip(),
                level=args.e712_level,
                range=("AUTO" if args.e712_range == "AUTO" else int(args.e712_range)),
                averages=args.e712_avg, rBias_ohm=args.r_bias_ohm)
        return run_demo(Path(args.demo), dut_label=dut, cfg=cfg, e712=e712,
                        mtype=mtype, verification=verification)
    if args.no_gui:
        parser.print_help()
        return 0
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
