/**
 * Реестр отменённых прогонов (Abort): клиент командой «■ Стоп» (панель
 * прибора) отменяет fetch и отмечает токен прогона здесь; роут /api/run
 * после выполнения движка проверяет токен и НЕ сохраняет отменённый
 * прогон в базу журнала (§13). Симуляция выполняется быстро, поэтому
 * отмена действует на сохранение; сама последовательность в webapp —
 * вычислитель (офлайн-модель DUT), а не физический прибор.
 */

const aborted = new Map<string, number>();
const TTL_MS = 5 * 60 * 1000;

function prune(): void {
  const now = Date.now();
  for (const [k, t] of aborted) {
    if (now - t > TTL_MS) aborted.delete(k);
  }
}

export function markAborted(token: string): void {
  prune();
  aborted.set(token, Date.now());
}

export function isAborted(token: string | undefined | null): boolean {
  if (!token) return false;
  prune();
  return aborted.has(token);
}
