import { NextResponse } from "next/server";
import { db } from "@/lib/db";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const rows = await db.run.findMany({
      orderBy: { createdAt: "desc" },
      take: 50,
      select: {
        id: true,
        label: true,
        protocol: true,
        direction: true,
        cycle: true,
        stepsCount: true,
        stopped: true,
        stopReason: true,
        createdAt: true,
      },
    });
    return NextResponse.json(rows);
  } catch (e) {
    // Ошибка БД — НЕ молчаливый пустой список (v1.8.0): пустой список
    // неотличим от «прогонов нет»; отказ базы виден (503).
    return NextResponse.json(
      { error: `База недоступна, список прогонов не прочитан: ${(e as Error).message}` },
      { status: 503 },
    );
  }
}
