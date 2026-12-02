import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { configRouteSchema, zodErrorText } from "@/lib/qscv/apiSchemas";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const rows = await db.measurementConfig.findMany({
      orderBy: { createdAt: "desc" },
      take: 50,
      select: { id: true, name: true, createdAt: true },
    });
    return NextResponse.json(rows);
  } catch (e) {
    // Ошибка БД — НЕ молчаливый пустой список (v1.8.0): пустой список
    // неотличим от «конфигураций нет»; отказ базы виден (503).
    return NextResponse.json(
      { error: `Database unavailable, configuration list not read: ${(e as Error).message}` },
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
  // Структурная проверка (v1.8.0): config — объект с именем; сырой JSON
  // сохраняется как есть (полная доменная проверка — при загрузке в паспорт).
  const parsed = configRouteSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: `Configuration: ${zodErrorText(parsed.error)}` },
      { status: 400 },
    );
  }
  const cfgData = parsed.data.config as { name?: string } | null;
  if (!cfgData || typeof cfgData !== "object") {
    return NextResponse.json({ error: "config (object) is required" }, { status: 400 });
  }
  try {
    const row = await db.measurementConfig.create({
      data: {
        name: typeof cfgData.name === "string" && cfgData.name ? cfgData.name : "Untitled",
        data: JSON.stringify({ config: parsed.data.config, dutLabel: parsed.data.dutLabel ?? null }),
      },
    });
    return NextResponse.json({ id: row.id });
  } catch (e) {
    return NextResponse.json(
      { error: `Failed to save the configuration: ${(e as Error).message}` },
      { status: 500 },
    );
  }
}
