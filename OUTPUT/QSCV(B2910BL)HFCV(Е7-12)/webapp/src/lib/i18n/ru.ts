/**
 * RU — сборка русского словаря из языковых файлов src/lib/i18n/ru/*.
 * (панели добавляют свои файлы-чанки; сборка — только здесь)
 */
import { shell } from "./ru/shell";
import { common } from "./ru/common";
import { measurement } from "./ru/measurement";
import { results } from "./ru/results";
import { equipment } from "./ru/equipment";
import { hf } from "./ru/hf";
import { reference } from "./ru/reference";

export const ru: Record<string, string> = {
  ...shell,
  ...common,
  ...measurement,
  ...results,
  ...equipment,
  ...hf,
  ...reference,
};
