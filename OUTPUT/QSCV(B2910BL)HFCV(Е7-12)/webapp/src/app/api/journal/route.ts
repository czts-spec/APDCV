import { NextRequest, NextResponse } from "next/server";
import { journalCsv, journalMetadata, parseAcquisitionCsv } from "@/lib/qscv/csv";
import type { JournalFormat, RunResult } from "@/lib/qscv/types";
import {
  journalImportRouteSchema,
  journalPatchRouteSchema,
  journalRouteSchema,
  zodErrorText,
} from "@/lib/qscv/apiSchemas";

export const dynamic = "force-dynamic";

/** Экспорт журнала прогона: POST {run, format} → CSV (text/plain). */
export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Некорректное тело запроса (не JSON)" }, { status: 400 });
  }
  // Структурная проверка (v1.8.0): непустой прогон и допустимый формат;
  // полный разбор полей шага — задача генератора CSV (строгие поля).
  const parsed = journalRouteSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: `Журнал: ${zodErrorText(parsed.error)}` },
      { status: 400 },
    );
  }
  try {
    const csv = journalCsv(parsed.data.run as RunResult, parsed.data.format);
    return new NextResponse(csv, {
      headers: {
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": `attachment; filename="qscv_journal_${parsed.data.format}.csv"`,
      },
    });
  } catch (e) {
    return NextResponse.json({ error: (e as Error).message }, { status: 400 });
  }
}

/** Метаданные прогона: PATCH {run} → JSON настроек (§13). */
export async function PATCH(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Некорректное тело запроса (не JSON)" }, { status: 400 });
  }
  const parsed = journalPatchRouteSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: `Метаданные: ${zodErrorText(parsed.error)}` },
      { status: 400 },
    );
  }
  try {
    const run = (body as { run: RunResult }).run; // форма проверена схемой выше
    return new NextResponse(journalMetadata(run), {
      headers: {
        "Content-Type": "application/json; charset=utf-8",
        "Content-Disposition": 'attachment; filename="qscv_metadata.json"',
      },
    });
  } catch (e) {
    return NextResponse.json({ error: (e as Error).message }, { status: 400 });
  }
}

/** Импорт acquisition.csv: PUT {csvText} → {rows, errors}. */
export async function PUT(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Некорректное тело запроса (не JSON)" }, { status: 400 });
  }
  const parsed = journalImportRouteSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: `Импорт: ${zodErrorText(parsed.error)}` },
      { status: 400 },
    );
  }
  try {
    const { rows, errors } = parseAcquisitionCsv(parsed.data.csvText);
    return NextResponse.json({ rows, errors });
  } catch (e) {
    return NextResponse.json({ error: (e as Error).message }, { status: 400 });
  }
}
