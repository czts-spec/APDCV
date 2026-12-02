import { NextRequest, NextResponse } from "next/server";
import { markAborted } from "@/lib/qscv/abortRegistry";

export const dynamic = "force-dynamic";

/**
 * «■ Стоп» (панель прибора): отметить прогон отменённым — /api/run после
 * выполнения движка не сохранит его в базу журнала (§13).
 */
export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Некорректное тело запроса (не JSON)" }, { status: 400 });
  }
  const token = typeof (body as { token?: unknown })?.token === "string" ? (body as { token: string }).token : "";
  if (!token || token.length < 8 || token.length > 64) {
    return NextResponse.json({ error: "token обязателен (8–64 символа)" }, { status: 400 });
  }
  markAborted(token);
  return NextResponse.json({ ok: true });
}
