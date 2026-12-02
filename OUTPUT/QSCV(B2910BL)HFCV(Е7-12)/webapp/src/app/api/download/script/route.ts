import { NextResponse } from "next/server";
import { readFile } from "fs/promises";
import path from "path";

/**
 * Отдаёт автономный Python-скрипт qscvHF_b2910bl712.py (порт веб-приложения
 * с расширением диапазона ёмкостей до фемтофарад и совмещённым опытом
 * QS+HF по Е7-12) как загружаемый файл.
 *
 * Поиск: сначала webapp/download/qscvHF_b2910bl712.py, затем qscvHF_b2910bl712.py
 * рядом с корнем приложения (раскладка репозитория: скрипт лежит рядом
 * с папкой webapp/).
 */
const SCRIPT_CANDIDATES = [
  path.join(process.cwd(), "download", "qscvHF_b2910bl712.py"),
  path.join(process.cwd(), "..", "qscvHF_b2910bl712.py"),
];

export async function GET() {
  for (const filePath of SCRIPT_CANDIDATES) {
    try {
      const source = await readFile(filePath, "utf-8");
      return new NextResponse(source, {
        status: 200,
        headers: {
          "Content-Type": "text/x-python; charset=utf-8",
          "Content-Disposition": 'attachment; filename="qscvHF_b2910bl712.py"',
          "Cache-Control": "no-store",
        },
      });
    } catch {
      // пробуем следующий путь
    }
  }
  return NextResponse.json({ error: "Script not found on the server" }, { status: 404 });
}
