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
      { error: `База недоступна, список конфигураций не прочитан: ${(e as Error).message}` },
      { status: 503 },
    );
  }
}

export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Некорректное тело запроса (не JSON)" }, { status: 400 });
  }
  // Структурная проверка (v1.8.0): config — объект с именем; сырой JSON
  // сохраняется как есть (полная доменная проверка — при загрузке в паспорт).
  const parsed = configRouteSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: `Конфигурация: ${zodErrorText(parsed.error)}` },
      { status: 400 },
    );
  }
  const cfgData = parsed.data.config as { name?: string } | null;
  if (!cfgData || typeof cfgData !== "object") {
    return NextResponse.json({ error: "Требуется config (объект)" }, { status: 400 });
  }
  try {
    const row = await db.measurementConfig.create({
      data: {
        name: typeof cfgData.name === "string" && cfgData.name ? cfgData.name : "Без названия",
        data: JSON.stringify({ config: parsed.data.config, dutLabel: parsed.data.dutLabel ?? null }),
      },
    });
    return NextResponse.json({ id: row.id });
  } catch (e) {
    return NextResponse.json(
      { error: `Не удалось сохранить конфигурацию: ${(e as Error).message}` },
      { status: 500 },
    );
  }
}
