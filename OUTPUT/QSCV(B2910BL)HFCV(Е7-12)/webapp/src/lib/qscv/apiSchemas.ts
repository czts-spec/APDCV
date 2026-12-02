/**
 * Структурные схемы API-роутов (zod v4).
 *
 * Слои проверки (не дублируются):
 *  - СХЕМА (здесь): форма и типы тела запроса — строка/число/enum/массив,
 *    конечные числа; отказ 400 с перечнем полей;
 *  - ДОМЕН (движок lib/qscv): validateConfig / validateE712 — правила §5
 *    (диапазоны, знаки, согласованность протокола) — отказ 400 с текстом
 *    методики.
 *
 * До v1.8.0 тело запроса приводилось приведением типов (`as T`) —
 * malformed-тело доходило до движка и падало непонятной ошибкой.
 */
import { z } from "zod";

// ============================== Примитивы ==============================

const finiteNumber = z.number().refine((v) => Number.isFinite(v), {
  message: "должно быть конечным числом",
});

const nonNegativeNumber = finiteNumber.pipe(
  z.number().refine((v) => v >= 0, { message: "должно быть ≥ 0" }),
);

// ============================== Паспорт прибора (§4) ==============================

export const instrumentPassportSchema = z.object({
  model: z.string().default("B2910BL"),
  serialNumber: z.string().default(""),
  firmware: z.string().default(""),
  calibrationDate: z.string().default(""),
  temperatureC: finiteNumber.nullable().default(null),
  warmupMinutes: z.number().int().min(0).default(60),
  selfCalDone: z.boolean().default(false),
  selfTestDone: z.boolean().default(false),
  wiring: z.enum(["2w", "4w"]).default("4w"),
  notes: z.string().default(""),
});

// ============================== Е7-12 (ВЧ опция) ==============================

export const e712ConfigSchema = z.object({
  gpibAddr: z.number().int().min(1).max(30),
  visaResource: z.string().default(""),
  level: z.enum(["x0.1", "x1"]),
  range: z.union([z.literal("AUTO"), z.number().int().min(1).max(5)]),
  averages: z.number().int().min(1).max(100),
  cycleTime_s: finiteNumber,
  timeBoundS_s: nonNegativeNumber,
  vacRms_V: nonNegativeNumber,
  rBias_ohm: nonNegativeNumber,
  uC_rel: nonNegativeNumber,
  uGAbs_S: nonNegativeNumber,
});

// ============================== Паспорт программы (§5) ==============================

export const rampConfigSchema = z.object({
  mode: z.enum(["rate", "step"]),
  rate_V_per_s: finiteNumber,
  guardSteps: z.number().int().min(0).max(64),
});

export const detectorConfigSchema = z.object({
  order: z.union([z.literal(2), z.literal(3)]),
  windowSteps: z.number().int().min(2).max(16),
  significance_k: finiteNumber,
  confirmWindows: z.number().int().min(1).max(16),
});

export const protectionConfigSchema = z.object({
  enabled: z.boolean(),
  detector: detectorConfigSchema,
});

export const measurementConfigSchema = z.object({
  name: z.string(),
  protocol: z.enum(["kuhn_staircase", "aperture_charge"]),
  vStart_V: finiteNumber,
  vEnd_V: finiteNumber,
  vStep_V: finiteNumber,
  directions: z.array(z.enum(["forward", "reverse"])).min(1),
  cycles: z.number().int().min(1),
  ramp: rampConfigSchema,
  protection: protectionConfigSchema,
  iCompliance_A: finiteNumber,
  iRangeMode: z.enum(["auto", "fixed"]),
  iRange_A: finiteNumber,
  speedMode: z.enum(["auto", "short", "medium", "normal", "long", "manual"]),
  apertureMode: z.enum(["nplc", "seconds"]),
  nplc: finiteNumber,
  aperture_s: finiteNumber,
  lineFreq_Hz: finiteNumber,
  trigInterval_s: finiteNumber,
  trigCount: z.number().int().min(1),
  tranDelay_s: nonNegativeNumber,
  acqDelay_s: nonNegativeNumber,
  tranTime_s: finiteNumber,
  preBias_V: finiteNumber,
  preBiasDuration_s: nonNegativeNumber,
  settleDIdt_A_s: nonNegativeNumber,
  backgroundMode: z.enum(["none", "blank", "mean_tail", "linear_tail"]),
  tailPoints: z.number().int().min(3),
  tailLimit_A: finiteNumber,
  slopeLimit_A_s: finiteNumber,
  kFactor: finiteNumber,
  convergencePct: finiteNumber,
  gapMode: z.enum(["reject", "bound", "model"]),
  gapCurrentBound_A: finiteNumber,
  fitModel: z.enum(["none", "exp1", "exp2"]),
  stopOnTailFail: z.boolean(),
  uCurrentCommon_A: nonNegativeNumber,
  uLeakCommon_A: nonNegativeNumber,
  uClockRel: nonNegativeNumber,
  uDv_V: nonNegativeNumber,
  autozero: z.boolean(),
  outputFilter: z.boolean(),
  uIOffset_A: nonNegativeNumber,
  uIGainRel: nonNegativeNumber,
  iOffset_A: finiteNumber,
});

// ============================== Верификация (§6) ==============================

export const verificationRequestSchema = z.object({
  refType: z.enum(["c", "rc"]),
  cRef_F: finiteNumber,
  rRef_ohm: finiteNumber,
  dv_V: finiteNumber,
  timing: z.object({
    interval_s: finiteNumber,
    aperture_s: finiteNumber,
    tranDelay_s: nonNegativeNumber,
    acqDelay_s: nonNegativeNumber,
    tranTime_s: finiteNumber,
    count: z.number().int().min(1),
  }),
  tolerancePct: finiteNumber,
  noise_A: nonNegativeNumber,
});

// ============================== Офлайн-анализ (порт qscv_final) ==============================

export const analyzeOptionsSchema = z.object({
  model: z.enum(["none", "exp1", "exp2"]).default("none"),
  gapMode: z.enum(["reject", "bound", "model"]).default("reject"),
  gapCurrentBound_A: finiteNumber.default(0),
  tailPoints: z.number().int().min(3).default(10),
  tailLimit_A: finiteNumber.default(1e-12),
  slopeLimit_A_s: finiteNumber.default(1e-10),
  kFactor: finiteNumber.default(1.96),
  uCurrentCommon_A: nonNegativeNumber.default(0),
  uLeakCommon_A: nonNegativeNumber.default(0),
  uClockRel: nonNegativeNumber.default(0),
  uDv_V: nonNegativeNumber.default(0),
});

export const acquisitionRowSchema = z.object({
  run: z.string(),
  direction: z.string(),
  step: finiteNumber,
  v_before_V: finiteNumber,
  v_after_V: finiteNumber,
  a_s: finiteNumber,
  b_s: finiteNumber,
  i_A: finiteNumber,
  u_i_A: nonNegativeNumber,
  leak_A: finiteNumber,
  u_leak_ind_A: nonNegativeNumber,
  u_dt_s: nonNegativeNumber,
  pre_settled: z.boolean(),
});

// ============================== Прогоны/журнал/SCPI ==============================

/** Минимальная структурная схема RunResult (журнал §13): полный разбор —
 * задача генератора CSV (там строгие поля), здесь — форма и непустота. */
export const runResultSchema = z.object({
  id: z.string().optional(),
  label: z.string(),
  direction: z.string(),
  steps: z
    .array(
      z.object({
        step: z.number(),
        direction: z.string(),
        apertures: z
          .array(
            z.object({
              j: z.number(),
              i_avg_A: finiteNumber,
              u_i_A: nonNegativeNumber,
            }),
          )
          .default([]),
      }),
    )
    .min(1),
});

export const scpiRequestSchema = z.object({
  config: measurementConfigSchema.optional(),
  protocol: z.enum(["kuhn_staircase", "aperture_charge"]).optional(),
  direction: z.enum(["forward", "reverse"]).optional(),
  includeReverse: z.boolean().optional(),
  e712: e712ConfigSchema.nullish(),
});

// ============================== Тела роутов ==============================

export const runRouteSchema = z.object({
  config: measurementConfigSchema,
  dutLabel: z.string().optional(),
  persist: z.boolean().optional(),
  seed: z.number().int().optional(),
  e712: e712ConfigSchema.nullish(),
  /** токен прогона (клиентский uuid): /api/run/abort может отменить сохранение */
  token: z.string().min(8).max(64).optional(),
});

export const analyzeRouteSchema = z.object({
  rows: z.array(acquisitionRowSchema).min(1),
  options: analyzeOptionsSchema.partial().optional(),
});

export const journalRouteSchema = z.object({
  run: runResultSchema,
  format: z.enum(["methodology", "qscv_final"]).default("methodology"),
});

export const journalPatchRouteSchema = z.object({
  run: z.object({
    config: z.unknown(),
    steps: z.array(z.unknown()).min(1),
  }),
});

export const journalImportRouteSchema = z.object({
  csvText: z.string(),
});

export const configRouteSchema = z.object({
  config: z.unknown(),
  dutLabel: z.string().optional(),
});

/** Ошибки схемы → один текст (поля через «; ») для ответа 400. */
export function zodErrorText(error: z.ZodError): string {
  return error.issues
    .map((issue) => `${issue.path.join(".") || "(корень)"}: ${issue.message}`)
    .join("; ");
}
