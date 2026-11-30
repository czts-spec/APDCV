import { NextRequest, NextResponse } from "next/server";
import { executeVerification } from "@/lib/qscv/engine";
import { verificationRequestSchema, zodErrorText } from "@/lib/qscv/apiSchemas";

export const dynamic = "force-dynamic";

export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Некорректное тело запроса (не JSON)" }, { status: 400 });
  }
  const parsed = verificationRequestSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: `Верификация §6: ${zodErrorText(parsed.error)}` },
      { status: 400 },
    );
  }
  try {
    return NextResponse.json(executeVerification(parsed.data));
  } catch (e) {
    return NextResponse.json({ error: (e as Error).message }, { status: 400 });
  }
}
