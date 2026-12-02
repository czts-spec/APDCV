"use client";
/**
 * ПАНЕЛЬ ПРИБОРА — «instrument front panel» (Quick I/V / KickStart / LabVIEW):
 * ПОСТОЯННО видимые органы Run / ■ Стоп и индикаторы состояния. Приборный
 * статус — светодиоды, как на передней панели B2910BL/Е7-12: режим (симуляция),
 * выполнение, ВЧ опция, защита Е7-12, база журнала. Живые показания — DUT,
 * диапазон V, шаг, compliance, апертура.
 */
import { Loader2, Moon, Sun, Download, Zap, Square } from "lucide-react";
import { useTheme } from "next-themes";
import { useSyncExternalStore } from "react";
import { useQscvStore } from "@/lib/store";
import { useMeasurementRun } from "@/lib/qscv/run-actions";
import { effectiveAperture } from "./shared";
import { formatAmps, formatSeconds, formatVolts } from "@/lib/qscv/format";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

/** Подписка-пустышка для useSyncExternalStore без внешнего хранилища. */
const emptySubscribe = () => () => {};

/** Светодиод состояния прибора: круг + подпись; ярко — активен. */
function Led({
  on,
  color,
  label,
  title,
}: {
  on: boolean;
  color: "emerald" | "amber" | "red" | "violet";
  label: string;
  title: string;
}) {
  const palette = {
    emerald: "bg-emerald-500 shadow-[0_0_6px_rgba(16,185,129,0.9)]",
    amber: "bg-amber-500 shadow-[0_0_6px_rgba(217,119,6,0.9)]",
    red: "bg-red-500 shadow-[0_0_6px_rgba(220,38,38,0.9)]",
    violet: "bg-violet-500 shadow-[0_0_6px_rgba(139,92,246,0.9)]",
  };
  return (
    <div className="flex items-center gap-1.5 whitespace-nowrap" title={title}>
      <span
        aria-hidden
        className={cn(
          "h-2.5 w-2.5 shrink-0 rounded-full border border-black/10 transition-colors",
          on ? palette[color] : "bg-muted-foreground/25",
        )}
      />
      <span className={cn("font-mono text-[10px] uppercase tracking-wide", on ? "text-foreground" : "text-muted-foreground/60")}>
        {label}
      </span>
    </div>
  );
}

/** Показание прибора: подпись + моно-значение. */
function Readout({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border bg-card px-2 py-1">
      <div className="text-[9px] uppercase tracking-wide text-muted-foreground">{label}</div>
      <div className="font-mono text-[11px] leading-tight">{value}</div>
    </div>
  );
}

export default function FrontPanel() {
  const { theme, setTheme } = useTheme();
  const mounted = useSyncExternalStore(emptySubscribe, () => true, () => false);
  const config = useQscvStore((s) => s.config);
  const dutLabel = useQscvStore((s) => s.dutLabel);
  const hfEnabled = useQscvStore((s) => s.hfEnabled);
  const runs = useQscvStore((s) => s.runs);
  const busy = useQscvStore((s) => s.busy);
  const { running, run, abort } = useMeasurementRun();

  const aperture = effectiveAperture(config);
  const protEnabled = config.protection !== undefined && (config.protection?.enabled ?? false);
  const protectionTripped = runs.some(
    (r) => r.protection && (r.protection.triggered || r.protection.damaged),
  );

  return (
    <div className="border-b bg-card/95 backdrop-blur supports-[backdrop-filter]:bg-card/80">
      {/* Строка 1: логотип, название, Run/Stop, индикаторы, сервисные кнопки */}
      <div className="flex h-14 items-center gap-3 px-4">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary font-mono text-[10px] font-bold leading-none text-primary-foreground">
            QS<br />CV
          </div>
          <div className="leading-tight">
            <div className="text-sm font-semibold tracking-tight">
              QSCV(B2910BL)HFCV(Е7-12)
            </div>
            <div className="text-[11px] text-muted-foreground">
              Панель прибора + рабочее место · Методика §1–14 · METHOD (QS+HF)
            </div>
          </div>
        </div>

        {/* Run / Abort — постоянно видимые (требование воркбенча) */}
        <div className="ml-4 flex items-center gap-2">
          <Button size="lg" onClick={run} disabled={busy !== null} className="min-w-40">
            {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Zap className="h-4 w-4" />}
            {running ? "Выполняется…" : hfEnabled ? "▶ QS + HF" : "▶ Запуск"}
          </Button>
          <Button
            size="lg"
            variant="outline"
            onClick={abort}
            disabled={!running}
            className="min-w-24 border-red-500/50 text-red-600 hover:bg-red-500/10 hover:text-red-600 dark:text-red-400 dark:hover:text-red-400"
            title="Стоп: отменить выполнение; текущий прогон не сохраняется в журнал (§13)"
          >
            <Square className="h-4 w-4" /> ■ Стоп
          </Button>
        </div>

        {/* Индикаторы состояния прибора — постоянно видимые */}
        <div className="ml-4 hidden items-center gap-3 rounded-md border px-3 py-1.5 lg:flex">
          <Led on={!running} color="emerald" label="СИМ" title="Webapp — офлайн-модель DUT (прибор не подключён): движок-вычислитель" />
          <Led on={running} color="amber" label="ВЫП" title="Выполняется последовательность измерения" />
          <Led on={hfEnabled} color="violet" label="ВЧ Е7-12" title="ВЧ опция включена: совмещённый опыт QS+HF, 1 МГц (CG)" />
          <Led
            on={protectionTripped ? true : protEnabled}
            color={protectionTripped ? "red" : "emerald"}
            label="ЗАЩИТА"
            title={
              protectionTripped
                ? "Защита Е7-12 сработала: разворот рампы / вердикт (см. панель «Измерение»)"
                : protEnabled
                  ? "Защита Е7-12 включена (детектор производной утечки)"
                  : "Защита Е7-12 выключена"
            }
          />
        </div>

        <div className="ml-auto flex items-center gap-2">
          <a
            href="/api/download/script"
            className="inline-flex h-9 items-center gap-1.5 rounded-md border bg-card px-3 text-[12px] font-medium transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            title="Автономный однофайловый скрипт: tkinter-воркбенч + PyVISA (опционально), фемтофарады, совмещённый опыт QS+HF (Е7-12)"
          >
            <Download className="h-4 w-4" />
            <span className="hidden whitespace-nowrap xl:inline">qscvHF_b2910bl712.py · фФ + ВЧ (Е7-12)</span>
            <span className="whitespace-nowrap xl:hidden">скрипт .py</span>
          </a>
          <Button
            variant="ghost"
            size="icon"
            aria-label="Переключить тему"
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          >
            {mounted && theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
        </div>
      </div>

      {/* Строка 2: живые показания программы измерения */}
      <div className="flex flex-wrap items-stretch gap-2 border-t px-4 py-1.5">
        <Readout label="DUT" value={dutLabel} />
        <Readout label="V диапазон" value={`${formatVolts(config.vStart_V)} … ${formatVolts(config.vEnd_V)}`} />
        <Readout label="ΔV шаг" value={formatVolts(config.vStep_V)} />
        <Readout label="апертур/шаг" value={String(config.trigCount)} />
        <Readout label="апертура" value={formatSeconds(aperture.seconds)} />
        <Readout label="I comp" value={formatAmps(config.iCompliance_A)} />
        <Readout
          label="протокол"
          value={config.protocol === "aperture_charge" ? "B: зарядовый" : "A: развёртка"}
        />
        <Readout
          label="рампа"
          value={`${config.ramp?.mode === "step" ? "шаг+скорость" : "скорость"} ${config.ramp?.rate_V_per_s ?? "—"} В/с`}
        />
        <div className="ml-auto flex items-center gap-2 text-[11px] text-muted-foreground">
          {busy ? (
            <span className="font-medium text-amber-600 dark:text-amber-400">занят: {busy}</span>
          ) : runs.length > 0 ? (
            <span>прогонов: {runs.length}</span>
          ) : (
            <span>режим симуляции (прибор не подключён)</span>
          )}
        </div>
      </div>
    </div>
  );
}
