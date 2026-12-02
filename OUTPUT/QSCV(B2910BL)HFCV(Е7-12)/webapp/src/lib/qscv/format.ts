/**
 * Форматирование величин в инженерной нотации (SCI/ENG): 10 pC, 1.000 nF, 20.0 ms.
 *
 * Префиксы и единицы — международная латинская запись СИ (T, G, M, k, m, µ, n,
 * p, f; V, A, F, s, Hz…) в ОБЕИХ локали интерфейса (en/ru): единицы СИ
 * передаются латиницей на всех языках вызова (как в документации Keysight).
 */

const PREFIXES: [number, string][] = [
  [1e12, "T"],
  [1e9, "G"],
  [1e6, "M"],
  [1e3, "k"],
  [1, ""],
  [1e-3, "m"],
  [1e-6, "µ"],
  [1e-9, "n"],
  [1e-12, "p"],
  [1e-15, "f"],
];

export function formatEng(value: number, unit: string, digits = 3): string {
  if (!isFinite(value)) return "—";
  if (value === 0) return `0 ${unit}`;
  const abs = Math.abs(value);
  for (const [factor, prefix] of PREFIXES) {
    if (abs >= factor) {
      const scaled = value / factor;
      const mag = Math.floor(Math.log10(Math.abs(scaled)));
      const decimals = Math.max(0, digits - 1 - mag);
      return `${scaled.toFixed(decimals)} ${prefix}${unit}`;
    }
  }
  // меньше 1 фемто — экспоненциальная запись
  return `${value.toExponential(2)} ${unit}`;
}

/** Форматирование секунд: 100 µs, 20.0 ms, 1.000 s */
export function formatSeconds(s: number, digits = 3): string {
  return formatEng(s, "s", digits);
}

/** Форматирование ампер */
export function formatAmps(a: number, digits = 3): string {
  return formatEng(a, "A", digits);
}

/** Форматирование фарад */
export function formatFarads(f: number, digits = 3): string {
  return formatEng(f, "F", digits);
}

/** Форматирование кулонов */
export function formatCoulombs(q: number, digits = 3): string {
  return formatEng(q, "C", digits);
}

/** Форматирование джоулей */
export function formatJoules(j: number, digits = 3): string {
  return formatEng(j, "J", digits);
}

/** Форматирование вольт */
export function formatVolts(v: number, digits = 3): string {
  return formatEng(v, "V", digits);
}

/** Компактное научное представление для таблиц: 1.23e-9 */
export function formatSci(value: number, digits = 3): string {
  if (!isFinite(value)) return "—";
  return value.toExponential(digits - 1);
}
