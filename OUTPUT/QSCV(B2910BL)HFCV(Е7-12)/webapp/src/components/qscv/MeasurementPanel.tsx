"use client";
/**
 * Панель «Измерение» — методика §7.
 * Сводка параметров, запуск (симуляция), воспроизведение зарегистрированных шагов,
 * стоп-условия и безопасность.
 *
 * Здесь же — ВЧ опция (Е7-12): совмещённый опыт QS+HF (METHOD.pdf) выполняется
 * той же кнопкой запуска SMU-измерения, HF-результаты отображаются ниже.
 */
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import {
  AlertOctagon,
  Gauge,
  Pause,
  Play,
  Radio,
  ShieldAlert,
  SquareArrowOutUpRight,
  Zap,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useQscvStore } from "@/lib/store";
import { useI18n } from "@/lib/i18n";
import { api } from "@/lib/qscv/api-client";
import { useMeasurementRun } from "@/lib/qscv/run-actions";
import { formatAmps, formatCoulombs, formatSeconds, formatVolts } from "@/lib/qscv/format";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Slider } from "@/components/ui/slider";
import { cn } from "@/lib/utils";
import { PanelHeader, directionLabel, effectiveAperture, stopReasonText } from "./shared";
import { scrollToSection } from "@/lib/qscv/nav";
import { HfOptionCard, HfResultsSection } from "./HfSection";

const SPEEDS = [1, 4, 16];

export default function MeasurementPanel() {
  const config = useQscvStore((s) => s.config);
  const setConfig = useQscvStore((s) => s.setConfig);
  const dutLabel = useQscvStore((s) => s.dutLabel);
  const e712 = useQscvStore((s) => s.e712);
  const hfEnabled = useQscvStore((s) => s.hfEnabled);
  const runs = useQscvStore((s) => s.runs);
  const setRuns = useQscvStore((s) => s.setRuns);
  const busy = useQscvStore((s) => s.busy);
  const setBusy = useQscvStore((s) => s.setBusy);
  const { t } = useI18n();

  // Запуск — ЕДИНЫЙ контроллер (панель прибора и эта панель): кнопка «▶»
  // вверху и кнопка здесь запускают одну и ту же последовательность;
  // «■ Стоп» на панели прибора отменяет её.
  const { running, run: onRun } = useMeasurementRun();

  const [playIdx, setPlayIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);

  const aperture = useMemo(() => effectiveAperture(config), [config]);
  const transitionsPerSweep = useMemo(() => {
    if (config.vStep_V <= 0) return 0;
    return Math.ceil(Math.abs(config.vEnd_V - config.vStart_V) / config.vStep_V);
  }, [config.vStart_V, config.vEnd_V, config.vStep_V]);

  const allSteps = useMemo(
    () => runs.flatMap((r) => r.steps.map((st) => ({ run: r, step: st }))),
    [runs],
  );

  // Новый прогон — сброс воспроизведения В РЕНДЕРЕ (паттерн React
  // «adjusting state when props change»; setState-in-effect запрещён:
  // рендер-петля). Подпись прогона — детерминированная строка его состава.
  const runsSignature = useMemo(() => runs.map((r) => r.id).join("|"), [runs]);
  const [resetSignature, setResetSignature] = useState(runsSignature);
  if (resetSignature !== runsSignature) {
    setResetSignature(runsSignature);
    setPlayIdx(0);
    setPlaying(runs.length > 0 && runs.some((r) => r.steps.length > 1));
  }

  // Такт воспроизведения: продвижение и остановка — В ТАЙМЕРЕ (не в теле
  // эффекта); эффект только планирует следующий такт
  useEffect(() => {
    if (!playing || playIdx >= allSteps.length - 1) return;
    const t = setTimeout(() => {
      const next = playIdx + 1;
      setPlayIdx(next);
      if (next >= allSteps.length - 1) setPlaying(false);
    }, 500 / speed);
    return () => clearTimeout(t);
  }, [playing, playIdx, speed, allSteps.length]);

  const current = allSteps.length > 0 ? allSteps[Math.min(playIdx, allSteps.length - 1)] : null;

  const cumulativeQ = useMemo(() => {
    if (!current) return 0;
    let q = 0;
    for (const item of allSteps.slice(0, playIdx + 1)) {
      if (item.run.id === current.run.id) q += item.step.qObs_C;
    }
    return q;
  }, [allSteps, playIdx, current]);

  const barData = useMemo(() => {
    if (!current) return [];
    return current.step.apertures.map((ap, idx) => ({ j: idx + 1, i: ap.i_avg_A }));
  }, [current]);

  const finished = allSteps.length > 0 && playIdx >= allSteps.length - 1 && !playing;
  // Остановки: события защиты (разворот/вердикт) — НЕ сбои: показываем отдельно,
  // янтарным; настоящие стоп-условия §7.3 — как прежде, красным.
  const protectionRuns = runs.filter(
    (r) => r.stopped && (r.stopReason === "PROTECTION_REVERSAL" || r.stopReason === "PROTECTION_DUT_DAMAGED"),
  );
  const stoppedRuns = runs.filter(
    (r) => r.stopped && r.stopReason !== "PROTECTION_REVERSAL" && r.stopReason !== "PROTECTION_DUT_DAMAGED",
  );
  const busyAny = running || busy !== null;

  const onHalveStep = () => {
    const newStep = config.vStep_V / 2;
    const newCount = Math.max(1, Math.round(config.trigCount * 2));
    setConfig({ ...config, vStep_V: newStep, trigCount: newCount });
    toast.info(t("meas.toast.halved"));
  };

  return (
    <div className="space-y-4">
      <PanelHeader title={t("meas.title")} subtitle={t("meas.subtitle")} />

      {/* Сводка параметров */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("meas.summary.title")}</CardTitle>
          <CardDescription>
            {config.protocol === "aperture_charge" ? t("meas.summary.protoB") : t("meas.summary.protoA")}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-7">
            <div className="rounded-md border p-3">
              <div className="text-[11px] text-muted-foreground">{t("meas.summary.vrange")}</div>
              <div className="font-mono text-xs">
                {formatVolts(config.vStart_V)} … {formatVolts(config.vEnd_V)}
              </div>
            </div>
            <div className="rounded-md border p-3">
              <div className="text-[11px] text-muted-foreground">{t("meas.summary.vstep")}</div>
              <div className="font-mono text-xs">{formatVolts(config.vStep_V)}</div>
            </div>
            <div className="rounded-md border p-3">
              <div className="text-[11px] text-muted-foreground">{t("meas.summary.transitions")}</div>
              <div className="font-mono text-xs">{transitionsPerSweep}</div>
            </div>
            <div className="rounded-md border p-3">
              <div className="text-[11px] text-muted-foreground">{t("meas.summary.apertures")}</div>
              <div className="font-mono text-xs">{config.trigCount}</div>
            </div>
            <div className="rounded-md border p-3">
              <div className="text-[11px] text-muted-foreground">{t("meas.summary.timerInterval")}</div>
              <div className="font-mono text-xs">{formatSeconds(config.trigInterval_s)}</div>
            </div>
            <div className="rounded-md border p-3">
              <div className="text-[11px] text-muted-foreground">{t("meas.summary.aperture")}</div>
              <div className="font-mono text-xs">{formatSeconds(aperture.seconds)}</div>
            </div>
            <div className="rounded-md border p-3">
              <div className="text-[11px] text-muted-foreground">{t("meas.summary.compliance")}</div>
              <div className="font-mono text-xs">{formatAmps(config.iCompliance_A)}</div>
            </div>
          </div>
          <p className="mt-3 text-[11px] text-muted-foreground">
            {t("meas.summary.dirsLine", {
              dirs: config.directions.map((d) => directionLabel(d, t)).join(", ") || t("meas.summary.dirsNone"),
              n: config.cycles,
              v: formatVolts(config.preBias_V),
              dur: formatSeconds(config.preBiasDuration_s),
            })}
          </p>
        </CardContent>
      </Card>

      {/* ВЧ опция (Е7-12) — на одной вкладке с измерением SMU */}
      <HfOptionCard />

      {/* Запуск и воспроизведение */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm">
            {hfEnabled && <Radio className="h-4 w-4 text-violet-600 dark:text-violet-400" />}
            {hfEnabled ? t("meas.run.titleHf") : t("meas.run.title")}
          </CardTitle>
          <CardDescription>
            {hfEnabled ? t("meas.run.descHf") : t("meas.run.desc")}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
            <Button size="lg" onClick={onRun} disabled={busyAny} className="min-w-56">
              <Zap className="h-4 w-4" />
              {running ? t("meas.run.running") : hfEnabled ? t("meas.run.startHf") : t("meas.run.start")}
            </Button>
            <Button variant="outline" onClick={onHalveStep} disabled={busyAny || runs.length === 0}>
              {t("meas.run.halve")}
            </Button>
          </div>

          {running && (
            <div className="space-y-2">
              <div className="h-2 animate-pulse rounded bg-amber-500/40" />
              <p className="text-xs text-muted-foreground">{t("meas.run.runningNote")}</p>
            </div>
          )}

          {allSteps.length === 0 && !running && (
            <div className="flex flex-col items-center gap-2 rounded-md border border-dashed py-10 text-center">
              <Gauge className="h-8 w-8 text-muted-foreground/50" />
              <p className="text-sm text-muted-foreground">{t("meas.empty")}</p>
            </div>
          )}

          {allSteps.length > 0 && (
            <div className="space-y-3">
              {/* Панель воспроизведения */}
              <div className="flex flex-wrap items-center gap-2">
                <Button
                  variant="outline"
                  size="icon"
                  aria-label={playing ? t("meas.play.pauseAria") : t("meas.play.playAria")}
                  onClick={() => {
                    if (finished) {
                      setPlayIdx(0);
                      setPlaying(true);
                    } else {
                      setPlaying((p) => !p);
                    }
                  }}
                >
                  {playing ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
                </Button>
                <div className="flex items-center gap-1">
                  {SPEEDS.map((s) => (
                    <Button
                      key={s}
                      type="button"
                      size="sm"
                      variant={speed === s ? "default" : "outline"}
                      onClick={() => setSpeed(s)}
                      aria-label={t("meas.play.speedAria", { n: s })}
                    >
                      ×{s}
                    </Button>
                  ))}
                </div>
                <div className="ml-auto text-xs text-muted-foreground">
                  {finished ? (
                    <span className="font-medium text-emerald-700 dark:text-emerald-400">
                      {t("meas.play.done", { n: allSteps.length })}
                    </span>
                  ) : (
                    <>{t("meas.play.stepOf", { cur: playIdx + 1, n: allSteps.length })}</>
                  )}
                </div>
              </div>

              <Slider
                value={[Math.min(playIdx, allSteps.length - 1)]}
                max={Math.max(0, allSteps.length - 1)}
                step={1}
                onValueChange={(v) => {
                  setPlaying(false);
                  setPlayIdx(v[0] ?? 0);
                }}
                aria-label={t("meas.play.positionAria")}
                disabled={allSteps.length <= 1}
              />
              <Progress value={allSteps.length > 1 ? (playIdx / (allSteps.length - 1)) * 100 : 100} className="h-1.5" />

              {current && (
                <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
                  {/* Live-показания шага */}
                  <div className="space-y-3 rounded-md border p-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="secondary">{current.run.label}</Badge>
                      <Badge variant="outline">{directionLabel(current.step.direction, t)}</Badge>
                      <Badge variant="outline">{t("meas.play.stepBadge", { n: current.step.step })}</Badge>
                      {current.step.preSettled ? (
                        <Badge variant="outline" className="border-emerald-500/60 text-emerald-700 dark:text-emerald-400">
                          pre_settled
                        </Badge>
                      ) : (
                        <Badge variant="outline" className="border-amber-500/60 text-amber-700 dark:text-amber-400">
                          {t("meas.play.notSettled")}
                        </Badge>
                      )}
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                      <div>
                        <div className="text-muted-foreground">{t("meas.play.vBeforeAfter")}</div>
                        <div className="font-mono">
                          {formatVolts(current.step.vBefore_V, 3)} → {formatVolts(current.step.vAfter_V, 3)}
                        </div>
                      </div>
                      <div>
                        <div className="text-muted-foreground">ΔV_DUT</div>
                        <div className="font-mono">{formatVolts(current.step.dv_V, 3)}</div>
                      </div>
                      <div>
                        <div className="text-muted-foreground">{t("meas.play.dqStep")}</div>
                        <div className="font-mono">{formatCoulombs(current.step.qObs_C)}</div>
                      </div>
                      <div>
                        <div className="text-muted-foreground">{t("meas.play.qSum")}</div>
                        <div className="font-mono">{formatCoulombs(cumulativeQ)}</div>
                      </div>
                    </div>
                    <p className="text-[11px] text-muted-foreground">
                      {t("meas.play.dqNote", { n: current.step.apertures.length })}
                    </p>
                  </div>

                  {/* Мини-график токов апертур */}
                  <div className="rounded-md border p-3">
                    <div className="mb-1 text-xs font-semibold">{t("meas.play.apertureCurrents")}</div>
                    <div className="h-44">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={barData} margin={{ top: 4, right: 8, bottom: 4, left: 8 }}>
                          <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                          <XAxis
                            dataKey="j"
                            tick={{ fontSize: 10 }}
                            label={{ value: "j", position: "insideBottomRight", offset: -2, fontSize: 10 }}
                          />
                          <YAxis
                            tick={{ fontSize: 10 }}
                            tickFormatter={(v: number) => formatAmps(v, 2)}
                            width={72}
                          />
                          <Tooltip
                            formatter={(v) => [formatAmps(Number(v)), "Ī_j"]}
                            labelFormatter={(l) => t("meas.play.apertureTooltip", { n: Number(l) })}
                          />
                          <Bar dataKey="i" fill="#10b981" radius={[2, 2, 0, 0]} isAnimationActive={false} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>
              )}

              {/* Завершение */}
              {finished && (
                <div className="space-y-2">
                  {protectionRuns.map((r) => (
                    <Alert key={`p-${r.id}`} className="border-amber-500/50 text-amber-700 dark:text-amber-400">
                      <ShieldAlert />
                      <AlertTitle>
                        {r.stopReason === "PROTECTION_DUT_DAMAGED"
                          ? t("meas.done.verdictDamaged", { reason: stopReasonText(r.stopReason, t) })
                          : t("meas.done.reversal", { v: r.protection?.triggerV_V?.toPrecision(4) ?? "—" })}
                      </AlertTitle>
                      <AlertDescription>
                        {r.stopReason === "PROTECTION_DUT_DAMAGED" ? t("meas.done.damagedDesc") : t("meas.done.reversalDesc")}
                        . {t("meas.done.stepsDone", { n: r.steps.length })}.
                      </AlertDescription>
                    </Alert>
                  ))}
                  {stoppedRuns.length > 0 ? (
                    stoppedRuns.map((r) => (
                      <Alert key={r.id} variant="destructive">
                        <AlertOctagon />
                        <AlertTitle>
                          {t("meas.done.stopped", { label: r.label, reason: stopReasonText(r.stopReason, t) })}
                        </AlertTitle>
                        <AlertDescription>
                          {t("meas.done.code")} <span className="font-mono">{r.stopReason}</span> ·{" "}
                          {t("meas.done.stepsDone", { n: r.steps.length })}. {t("meas.done.journalNote")}
                        </AlertDescription>
                      </Alert>
                    ))
                  ) : protectionRuns.length === 0 ? (
                    <Alert>
                      <Gauge />
                      <AlertDescription>
                        {t("meas.done.normal", { runs: runs.length, steps: allSteps.length })}{" "}
                        {t("meas.done.noStops")}
                      </AlertDescription>
                    </Alert>
                  ) : null}
                  <Button onClick={() => scrollToSection("results")}>
                    <SquareArrowOutUpRight className="h-4 w-4" />
                    {t("meas.done.openResults")}
                  </Button>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Результаты ВЧ-опции (Е7-12): совместные кривые, записи, экспорт */}
      <HfResultsSection />

      {/* Безопасность §7 */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("meas.safety.title")}</CardTitle>
          <CardDescription>{t("meas.safety.desc")}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2">
          <Alert variant="destructive">
            <ShieldAlert />
            <AlertDescription>{t("meas.safety.stopAlert")}</AlertDescription>
          </Alert>
          <Alert>
            <ShieldAlert />
            <AlertDescription>{t("meas.safety.discharge")}</AlertDescription>
          </Alert>
          <p className={cn("text-[11px] text-muted-foreground")}>{t("meas.safety.codes")}</p>
        </CardContent>
      </Card>
    </div>
  );
}
