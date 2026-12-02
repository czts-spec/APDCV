/**
 * MULTILANG-ЯДРО интерфейса воркбенча.
 *
 * Отдельные языковые файлы: src/lib/i18n/en/* и src/lib/i18n/ru/*
 * (собираются в en.ts / ru.ts). Термины прибора — англоязычные в обеих
 * локалях (Live, Run, Abort, Compliance, Aperture…) — так устроены
 * Keysight EasyEXPERT / Quick I/V и их локализованные версии: неудачные
 * кальки («живой график», «живая кривая») заменены терминологией источника.
 *
 * Правила:
 *  - ключи плоские с точками: "fp.run", "meas.title";
 *  - подстановки в фигурных скобках: t("run.done", { n: 3 }) → "runs: 3";
 *  - фолбэк: ru → en → ключ (незакрытый ключ виден сразу);
 *  - единицы СИ — латиницей в обеих локалях (format.ts).
 */
import { useCallback, useMemo } from "react";
import { useQscvStore, type Lang } from "@/lib/store";
import {
  formatAmps,
  formatCoulombs,
  formatEng,
  formatFarads,
  formatJoules,
  formatSci,
  formatSeconds,
  formatVolts,
} from "@/lib/qscv/format";
import { en } from "./en";
import { ru } from "./ru";

export type { Lang };
export type Dict = Record<string, string>;

const DICTS: Record<Lang, Dict> = { en, ru };

export type TParams = Record<string, string | number>;
export type TFn = (key: string, params?: TParams) => string;

/** Перевод: текущая локаль → en → ключ. Подстановки {name}. */
export function translate(lang: Lang, key: string, params?: TParams): string {
  let s = DICTS[lang][key] ?? DICTS.en[key] ?? key;
  if (params) {
    for (const [k, v] of Object.entries(params)) {
      s = s.split(`{${k}}`).join(String(v));
    }
  }
  return s;
}

/** t() вне компонентов (обработчики, модульный код): язык — из стора. */
export function tNow(key: string, params?: TParams): string {
  return translate(useQscvStore.getState().lang, key, params);
}

export interface I18nFormatters {
  /** Инженерная нотация с латинскими СИ-префиксами: 10 pC, 1.000 nF, 20.0 ms. */
  eng: (value: number, unit: string, digits?: number) => string;
  seconds: (s: number, digits?: number) => string;
  amps: (a: number, digits?: number) => string;
  farads: (f: number, digits?: number) => string;
  coulombs: (q: number, digits?: number) => string;
  joules: (j: number, digits?: number) => string;
  volts: (v: number, digits?: number) => string;
  /** Экспоненциальная запись для таблиц: 1.23e-9. */
  sci: (value: number, digits?: number) => string;
}

function makeFormatters(): I18nFormatters {
  return {
    eng: formatEng,
    seconds: formatSeconds,
    amps: formatAmps,
    farads: formatFarads,
    coulombs: formatCoulombs,
    joules: formatJoules,
    volts: formatVolts,
    sci: formatSci,
  };
}

/** Хук i18n компонентов: { lang, setLang, t, f }. */
export function useI18n(): {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: TFn;
  f: I18nFormatters;
} {
  const lang = useQscvStore((s) => s.lang);
  const setLang = useQscvStore((s) => s.setLang);
  const t = useCallback<TFn>((key, params) => translate(lang, key, params), [lang]);
  const f = useMemo(() => makeFormatters(), []);
  return { lang, setLang, t, f };
}
