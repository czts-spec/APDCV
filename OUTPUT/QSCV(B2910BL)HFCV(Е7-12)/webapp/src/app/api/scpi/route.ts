import { NextRequest, NextResponse } from "next/server";
import { generateScpi } from "@/lib/qscv/scpi";
import { DEFAULT_CONFIG, type ScpiRequest } from "@/lib/qscv/types";
import { scpiRequestSchema, zodErrorText } from "@/lib/qscv/apiSchemas";

export const dynamic = "force-dynamic";

export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Некорректное тело запроса (не JSON)" }, { status: 400 });
  }
  // Структурная проверка (v1.8.0): прежде тело приводилось `as Partial<…>`;
  // невычисляемые значения подставлялись умолчаниями молча.
  const parsed = scpiRequestSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: `SCPI-запрос: ${zodErrorText(parsed.error)}` },
      { status: 400 },
    );
  }
  try {
    const request: ScpiRequest = {
      config: (parsed.data.config as ScpiRequest["config"]) ?? DEFAULT_CONFIG,
      protocol: parsed.data.protocol ?? "aperture_charge",
      direction: parsed.data.direction ?? "forward",
      includeReverse: parsed.data.includeReverse ?? false,
      e712: (parsed.data.e712 as ScpiRequest["e712"]) ?? null,
    };
    return NextResponse.json(generateScpi(request));
  } catch (e) {
    return NextResponse.json({ error: (e as Error).message }, { status: 400 });
  }
}
