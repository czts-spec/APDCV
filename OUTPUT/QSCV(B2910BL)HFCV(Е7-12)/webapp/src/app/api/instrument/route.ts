import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { DEFAULT_INSTRUMENT, type InstrumentPassport, type Wiring } from "@/lib/qscv/types";
import { instrumentPassportSchema, zodErrorText } from "@/lib/qscv/apiSchemas";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const row = await db.instrumentPassport.findFirst({
      orderBy: { updatedAt: "desc" },
    });
    // Отсутствие записи — норма (первый запуск): паспорт по умолчанию, 200.
    if (!row) return NextResponse.json(DEFAULT_INSTRUMENT);
    return NextResponse.json({
      id: row.id,
      model: row.model,
      serialNumber: row.serialNumber,
      firmware: row.firmware,
      calibrationDate: row.calibrationDate,
      temperatureC: row.temperatureC,
      warmupMinutes: row.warmupMinutes,
      selfCalDone: row.selfCalDone,
      selfTestDone: row.selfTestDone,
      wiring: (row.wiring === "2w" ? "2w" : "4w") as Wiring,
      notes: row.notes,
    } satisfies InstrumentPassport);
  } catch (e) {
    // Ошибка БД — НЕ молчалимый возврат дефолтов (v1.8.0): паспорт по умолчанию
    // скрывал бы отказ базы; клиент показывает причину (503).
    return NextResponse.json(
      { error: `Database unavailable, instrument passport not read: ${(e as Error).message}` },
      { status: 503 },
    );
  }
}

export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Invalid request body (not JSON)" }, { status: 400 });
  }
  // Структурная проверка схемы (v1.8.0): прежде тело приводилось `as`
  // и malformed-поля молча становились «B2910BL»/пустыми строками.
  const parsed = instrumentPassportSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: `Instrument passport: ${zodErrorText(parsed.error)}` }, { status: 400 });
  }
  const data = {
    model: parsed.data.model,
    serialNumber: parsed.data.serialNumber,
    firmware: parsed.data.firmware,
    calibrationDate: parsed.data.calibrationDate,
    temperatureC: parsed.data.temperatureC,
    warmupMinutes: parsed.data.warmupMinutes,
    selfCalDone: parsed.data.selfCalDone,
    selfTestDone: parsed.data.selfTestDone,
    wiring: parsed.data.wiring,
    notes: parsed.data.notes,
  };
  try {
    const existing = await db.instrumentPassport.findFirst({
      orderBy: { updatedAt: "desc" },
    });
    const row = existing
      ? await db.instrumentPassport.update({ where: { id: existing.id }, data })
      : await db.instrumentPassport.create({ data });
    return NextResponse.json({ ...parsed.data, id: row.id });
  } catch (e) {
    return NextResponse.json(
      { error: `Failed to save the instrument passport: ${(e as Error).message}` },
      { status: 500 },
    );
  }
}
