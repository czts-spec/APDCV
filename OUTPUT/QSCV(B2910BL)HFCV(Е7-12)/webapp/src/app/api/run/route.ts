import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { executeMeasurement } from "@/lib/qscv/engine";
import { isAborted } from "@/lib/qscv/abortRegistry";
import { DUT_PRESETS, type E712Config, type MeasurementConfig } from "@/lib/qscv/types";
import { runRouteSchema, zodErrorText } from "@/lib/qscv/apiSchemas";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Invalid request body (not JSON)" }, { status: 400 });
  }
  // Структурная проверка схемы (v1.8.0): прежде тело приводилось `as T` —
  // malformed-поля доходили до движка и падали непонятной ошибкой. Доменные
  // правила (§5) проверяет validateConfig внутри executeMeasurement.
  const parsed = runRouteSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: `Measurement passport: ${zodErrorText(parsed.error)}` },
      { status: 400 },
    );
  }
  const cfg = parsed.data.config as MeasurementConfig;
  const dutLabel = parsed.data.dutLabel;
  const persist = parsed.data.persist !== false;
  const seed = parsed.data.seed ?? 31;
  const e712 = (parsed.data.e712 ?? null) as E712Config | null; // совмещённый опыт QS+HF (Е7-12)
  const token = parsed.data.token ?? null; // «■ Стоп» (панель прибора): отмена сохранения

  let runs;
  try {
    const dut = (dutLabel && DUT_PRESETS[dutLabel]) || DUT_PRESETS.demo_qscv;
    runs = executeMeasurement(cfg, dut, seed, e712);
  } catch (e) {
    return NextResponse.json({ error: (e as Error).message }, { status: 400 });
  }

  // «■ Стоп» успел раньше завершения — прогон НЕ сохраняется в журнал (§13)
  if (persist && !isAborted(token)) {
    try {
      for (const run of runs) {
        await db.run.create({
          data: {
            label: run.label,
            protocol: run.protocol,
            direction: run.direction,
            cycle: run.cycle,
            stepsCount: run.steps.length,
            stopped: run.stopped,
            stopReason: run.stopReason,
            configJson: JSON.stringify(run.config),
            dutJson: JSON.stringify(run.dut),
            resultJson: JSON.stringify(run),
          },
        });
      }
    } catch (e) {
      // Сохранение не должно ломать выполнение — вернуть результат с предупреждением.
      return NextResponse.json({ runs, warning: `Run not saved to the database: ${(e as Error).message}` });
    }
  }
  return NextResponse.json(runs);
}
