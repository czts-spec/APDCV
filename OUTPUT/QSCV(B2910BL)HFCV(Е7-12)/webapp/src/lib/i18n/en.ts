/**
 * EN — сборка английского словаря из языковых файлов src/lib/i18n/en/*.
 * (панели добавляют свои файлы-чанки; сборка — только здесь)
 */
import { shell } from "./en/shell";
import { common } from "./en/common";
import { measurement } from "./en/measurement";
import { results } from "./en/results";
import { equipment } from "./en/equipment";
import { hf } from "./en/hf";
import { reference } from "./en/reference";

export const en: Record<string, string> = {
  ...shell,
  ...common,
  ...measurement,
  ...results,
  ...equipment,
  ...hf,
  ...reference,
};
