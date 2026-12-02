"use client";
/**
 * ПАНЕЛЬ ПРИБОРА — «instrument front panel» (Quick I/V / KickStart / LabVIEW):
 * ПОСТОЯННО видимые (sticky) органы Run / ■ Abort и индикаторы состояния.
 * Приборный статус — светодиоды, как на передней панели B2910BL/Е7-12: режим
 * (симуляция), выполнение, HF-опция, защита Е7-12. Live-показания — DUT,
 * диапазон V, шаг, compliance, апертура. Переключатель EN/RU — мультиязычный
 * интерфейс (словари src/lib/i18n; терминология прибора — англоязычная).
 */
import { Loader2, Moon, Sun, Download, Zap, Square, Languages } from "lucide-react";
import { useTheme } from "next-themes";
import { useSyncExternalStore } from "react";
import { useQscvStore } from "@/lib/store";
import { useI18n, type Lang } from "@/lib/i18n";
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
  const { lang, setLang, t } = useI18n();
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

  const langBtn = (l: Lang, text: string) => (
    <button
      key={l}
      onClick={() => setLang(l)}
      aria-pressed={lang === l}
      className={cn(
        "rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wide transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
        lang === l
          ? "bg-primary text-primary-foreground"
          : "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
      )}
    >
      {text}
    </button>
  );

  return (
    <div className="border-b bg-card/95 backdrop-blur supports-[backdrop-filter]:bg-card/80">
      {/* Строка 1: логотип, название, Run/Abort, индикаторы, сервисные кнопки */}
      <div className="flex h-14 items-center gap-3 px-4">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary font-mono text-[10px] font-bold leading-none text-primary-foreground">
            QS<br />CV
          </div>
          <div className="leading-tight">
            <div className="text-sm font-semibold tracking-tight">
              QSCV(B2910BL)HFCV(Е7-12)
            </div>
            <div className="text-[11px] text-muted-foreground">{t("fp.subtitle")}</div>
          </div>
        </div>

        {/* Run / Abort — постоянно видимые (требование воркбенча) */}
        <div className="ml-4 flex items-center gap-2">
          <Button size="lg" onClick={run} disabled={busy !== null} className="min-w-40">
            {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Zap className="h-4 w-4" />}
            {running ? t("fp.running") : hfEnabled ? t("fp.runHf") : t("fp.run")}
          </Button>
          <Button
            size="lg"
            variant="outline"
            onClick={abort}
            disabled={!running}
            className="min-w-24 border-red-500/50 text-red-600 hover:bg-red-500/10 hover:text-red-600 dark:text-red-400 dark:hover:text-red-400"
            title={t("fp.abortTitle")}
          >
            <Square className="h-4 w-4" /> {t("fp.abort")}
          </Button>
        </div>

        {/* Индикаторы состояния прибора — постоянно видимые */}
        <div className="ml-4 hidden items-center gap-3 rounded-md border px-3 py-1.5 lg:flex">
          <Led on={!running} color="emerald" label={t("fp.led.sim")} title={t("fp.led.simTitle")} />
          <Led on={running} color="amber" label={t("fp.led.run")} title={t("fp.led.runTitle")} />
          <Led on={hfEnabled} color="violet" label={t("fp.led.hf")} title={t("fp.led.hfTitle")} />
          <Led
            on={protectionTripped ? true : protEnabled}
            color={protectionTripped ? "red" : "emerald"}
            label={t("fp.led.prot")}
            title={t(
              protectionTripped
                ? "fp.led.protTitle.tripped"
                : protEnabled
                  ? "fp.led.protTitle.on"
                  : "fp.led.protTitle.off",
            )}
          />
        </div>

        <div className="ml-auto flex items-center gap-2">
          <a
            href="/api/download/script"
            className="inline-flex h-9 items-center gap-1.5 rounded-md border bg-card px-3 text-[12px] font-medium transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            title={t("fp.download.title")}
          >
            <Download className="h-4 w-4" />
            <span className="hidden whitespace-nowrap xl:inline">{t("fp.download.full")}</span>
            <span className="whitespace-nowrap xl:hidden">{t("fp.download.short")}</span>
          </a>
          {/* Мультиязычный интерфейс: EN / RU */}
          <div
            className="flex items-center gap-0.5 rounded-md border bg-card px-1 py-0.5"
            title={t("fp.lang")}
            role="group"
            aria-label={t("fp.lang")}
          >
            <Languages className="mx-0.5 h-3.5 w-3.5 text-muted-foreground" aria-hidden />
            {langBtn("en", "EN")}
            {langBtn("ru", "RU")}
          </div>
          <Button
            variant="ghost"
            size="icon"
            aria-label={t("fp.theme")}
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          >
            {mounted && theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
        </div>
      </div>

      {/* Строка 2: Live-показания программы измерения */}
      <div className="flex flex-wrap items-stretch gap-2 border-t px-4 py-1.5">
        <Readout label="DUT" value={dutLabel} />
        <Readout label={t("fp.readout.vrange")} value={`${formatVolts(config.vStart_V)} … ${formatVolts(config.vEnd_V)}`} />
        <Readout label={t("fp.readout.vstep")} value={formatVolts(config.vStep_V)} />
        <Readout label={t("fp.readout.apertures")} value={String(config.trigCount)} />
        <Readout label={t("fp.readout.aperture")} value={formatSeconds(aperture.seconds)} />
        <Readout label={t("fp.readout.icomp")} value={formatAmps(config.iCompliance_A)} />
        <Readout
          label={t("fp.readout.protocol")}
          value={config.protocol === "aperture_charge" ? t("fp.readout.protB") : t("fp.readout.protA")}
        />
        <Readout
          label={t("fp.readout.ramp")}
          value={t(config.ramp?.mode === "step" ? "fp.readout.rampStepRate" : "fp.readout.rampRate", {
            rate: config.ramp?.rate_V_per_s ?? "—",
          })}
        />
        <div className="ml-auto flex items-center gap-2 text-[11px] text-muted-foreground">
          {busy ? (
            <span className="font-medium text-amber-600 dark:text-amber-400">
              {t("fp.busy", { what: t(`busy.${busy}`) })}
            </span>
          ) : runs.length > 0 ? (
            <span>{t("fp.runsCount", { n: runs.length })}</span>
          ) : (
            <span>{t("fp.simMode")}</span>
          )}
        </div>
      </div>
    </div>
  );
}
