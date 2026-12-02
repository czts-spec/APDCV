"use client";
/**
 * Общий контроллер запуска измерения — ЕДИНЫЙ для панели прибора
 * (постоянно видимые Run/Stop, как в Quick I/V / KickStart) и для панели
 * «Измерение»: один источник состояния busy, один AbortController.
 *
 * «■ Стоп» (Abort): отменяет запрос и помечает токен прогона на сервере —
 * отменённый прогон не сохраняется в базу журнала (§13). Симуляция
 * выполняется вычислителем (офлайн-модель DUT), поэтому отмена действует
 * на сохранение и приём результата, а не на физический прибор.
 */
import { useCallback, useRef } from "react";
import { toast } from "sonner";
import { useQscvStore } from "@/lib/store";
import { tNow } from "@/lib/i18n";
import { api } from "@/lib/qscv/api-client";

/** Активный прогон (модульный реестр: одна последовательность за раз). */
interface ActiveRun {
  controller: AbortController;
  token: string;
}
let activeRun: ActiveRun | null = null;

function newToken(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) return crypto.randomUUID();
  return `run-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function useMeasurementRun() {
  const busy = useQscvStore((s) => s.busy);
  const running = busy === "run";

  const run = useCallback(async () => {
    if (activeRun) return; // последовательность уже выполняется
    const s = useQscvStore.getState();
    const { config, dutLabel, e712, hfEnabled } = s;
    const controller = new AbortController();
    const token = newToken();
    activeRun = { controller, token };
    s.setBusy("run");
    try {
      const result = await api.runMeasurement(
        hfEnabled ? { config, dutLabel, e712, persist: true, token } : { config, dutLabel, token },
        controller.signal,
      );
      s.setRuns(result);
      if (hfEnabled) {
        const nHf = result.reduce((n, r) => n + r.steps.reduce((a, st) => a + (st.hf?.length ?? 0), 0), 0);
        toast.success(tNow("run.qsHfDone", { runs: result.length, hf: nHf }));
      } else {
        toast.success(
          tNow("run.done", {
            runs: result.length,
            steps: result.reduce((n, r) => n + r.steps.length, 0),
          }),
        );
      }
    } catch (e) {
      if (controller.signal.aborted) {
        toast.info(tNow("run.aborted"));
      } else {
        toast.error(
          s.hfEnabled
            ? tNow("run.qsHfError", { error: (e as Error).message })
            : tNow("run.error", { error: (e as Error).message }),
        );
      }
    } finally {
      activeRun = null;
      useQscvStore.getState().setBusy(null);
    }
  }, []);

  const abort = useCallback(async () => {
    const cur = activeRun;
    if (!cur) return;
    cur.controller.abort();
    try {
      await api.abortMeasurement(cur.token);
    } catch {
      // отмена сохранения — наилучшее усилие: запрос уже прерван локально
    }
  }, []);

  return { running, run, abort };
}
