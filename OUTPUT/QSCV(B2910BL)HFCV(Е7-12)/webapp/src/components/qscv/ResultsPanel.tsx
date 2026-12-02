"use client";
/**
 * Панель «Результаты» — методика §8–12.
 * Таблица шагов, деталь шага (апертуры, флаги, фит, истина, энергия,
 * неопределённость), телеметрия защиты и карта сходимости заряда.
 * Секущая C–V — главный график — в ВЕРХНЕЙ зоне воркбенча (CvChart):
 * график над настройками (Quick I/V / KickStart).
 */
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { Download, FolderOpen, Loader2, MousePointerClick } from "lucide-react";
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useQscvStore } from "@/lib/store";
import { useI18n, type TFn } from "@/lib/i18n";
import { api } from "@/lib/qscv/api-client";
import { FLAG_DESCRIPTIONS, type StepResult } from "@/lib/qscv/types";
import { formatAmps, formatCoulombs, formatFarads, formatJoules, formatSci, formatSeconds, formatVolts } from "@/lib/qscv/format";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Separator } from "@/components/ui/separator";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { FlagBadge, OkBadge, PanelHeader, directionLabel, meanExp, stopReasonText, ScrollBox } from "./shared";
import InteractiveChart from "./InteractiveChart";
import { cn } from "@/lib/utils";

const EMERALD = "#10b981";
const ORANGE = "#f97316";
const GRAY = "#71717a";
const AMBER = "#d97706";

function runLabel(r: { direction: string; cycle: number }, t: TFn): string {
  return t("results.runBadge", { dir: directionLabel(r.direction, t), n: r.cycle });
}

function msTick(v: number): string {
  if (!Number.isFinite(v)) return "";
  return Math.abs(v) >= 100 ? v.toFixed(0) : Math.abs(v) >= 10 ? v.toFixed(1) : v.toFixed(2);
}

export default function ResultsPanel() {
  const runs = useQscvStore((s) => s.runs);
  const setRuns = useQscvStore((s) => s.setRuns);
  const allRuns = useQscvStore((s) => s.allRuns);
  const busy = useQscvStore((s) => s.busy);
  const setBusy = useQscvStore((s) => s.setBusy);
  const { lang, t } = useI18n();

  const [runIdx, setRunIdx] = useState(0);
  const [stepIdx, setStepIdx] = useState(0);
  const [loadingRunId, setLoadingRunId] = useState<string | null>(null);

  const run = runs.length > 0 ? runs[Math.min(runIdx, runs.length - 1)] : null;

  // Смена прогона — сброс выбранного шага В РЕНДЕРЕ (паттерн React
  // «adjusting state when props change»; setState-in-effect запрещён)
  const runId = run?.id ?? "";
  const [prevRunId, setPrevRunId] = useState(runId);
  if (prevRunId !== runId) {
    setPrevRunId(runId);
    setStepIdx(0);
  }

  const loadRun = async (id: string) => {
    setLoadingRunId(id);
    setBusy("load-run-results");
    try {
      const r = await api.getRun(id);
      setRuns([r]);
      setRunIdx(0);
      setStepIdx(0);
      toast.success(t("results.loadRun.done", { label: r.label }));
    } catch (e) {
      toast.error(t("results.loadRun.fail", { msg: (e as Error).message }));
    } finally {
      setLoadingRunId(null);
      setBusy(null);
    }
  };

  // ============================== Данные (guarded, hooks до любого return) ==============================

  // Телеметрия детектора защиты: утечка L_k(V) и срабатывания окон
  const protectionData = useMemo(() => {
    if (!run?.protection) return [];
    return run.protection.probeLog.map((p) => ({
      v: p.v_V,
      leak: p.iLeak_A,
      // сработавшие окна — точки на кривой утечки (для Scatter)
      trippedV: p.tripped ? p.iLeak_A : null,
      tStat: p.tStat,
      tripped: p.tripped,
      windowPoints: p.windowPoints,
    }));
  }, [run]);

  const step: StepResult | null = useMemo(() => {
    if (!run || run.steps.length === 0) return null;
    return run.steps[Math.min(stepIdx, run.steps.length - 1)];
  }, [run, stepIdx]);

  const tailWindows = useMemo(() => {
    if (!step) return [];
    const tp = Math.max(1, run?.config.tailPoints ?? 10);
    return step.apertures.slice(-Math.min(tp, step.apertures.length));
  }, [step, run]);

  const tMean = useMemo(
    () =>
      tailWindows.length
        ? tailWindows.reduce((s, ap) => s + (ap.a_s + ap.b_s) / 2, 0) / tailWindows.length
        : 0,
    [tailWindows],
  );

  const apertureData = useMemo(() => {
    if (!step) return [];
    return step.apertures.map((ap) => {
      const tMid = (ap.a_s + ap.b_s) / 2;
      const iCorr = ap.i_avg_A - ap.i_background_A;
      const tailFit = step.tailB_A + step.tailS_A_s * (tMid - tMean);
      let model: number | null = null;
      if (step.fit) {
        let m = step.fit.baseline_A;
        for (const c of step.fit.components) m += c.a_A * meanExp(ap.a_s, ap.b_s, c.tau_s);
        model = m;
      }
      return { tMs: tMid * 1000, iCorr, tailFit, model, j: ap.j };
    });
  }, [step, tMean]);

  const convData = useMemo(() => {
    if (!step) return [];
    let q = 0;
    const pts: { tMs: number; q: number }[] = [{ tMs: (step.apertures[0]?.a_s ?? 0) * 1000, q: 0 }];
    for (const ap of step.apertures) {
      q += (ap.i_avg_A - ap.i_background_A) * (ap.b_s - ap.a_s);
      pts.push({ tMs: ap.b_s * 1000, q });
    }
    return pts;
  }, [step]);

  // ============================== Пустое состояние ==============================
  if (!run) {
    return (
      <div className="space-y-4">
        <PanelHeader title={t("results.title")} subtitle={t("results.subtitle")} />
        <Card>
          <CardContent className="flex flex-col items-center gap-2 py-10 text-center">
            <FolderOpen className="h-8 w-8 text-muted-foreground/50" />
            <p className="text-sm text-muted-foreground">{t("results.empty.hint")}</p>
          </CardContent>
        </Card>
        {allRuns.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">{t("results.saved.title")}</CardTitle>
              <CardDescription>{t("results.saved.desc")}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2">
              {allRuns.map((r) => (
                <div key={r.id} className="flex items-center justify-between gap-3 rounded-md border px-3 py-2">
                  <div className="min-w-0">
                    <div className="truncate text-sm">{r.label}</div>
                    <div className="text-[11px] text-muted-foreground">
                      {new Date(r.createdAt).toLocaleString(lang === "ru" ? "ru-RU" : "en-GB")}
                    </div>
                  </div>
                  <Button variant="outline" size="sm" onClick={() => loadRun(r.id)} disabled={busy !== null}>
                    {loadingRunId === r.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
                    {t("results.saved.load")}
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>
        )}
      </div>
    );
  }

  // ============================== Основной вывод ==============================

  const usableCount = run.cvCurve.filter((p) => p.usable).length;

  return (
    <div className="space-y-4">
      <PanelHeader title={t("results.title")} subtitle={t("results.subtitle")} />

      {/* Выбор прогона */}
      <Card>
        <CardContent className="flex flex-col gap-3 pt-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-2">
            {runs.length > 1 && (
              <div className="flex flex-wrap gap-1">
                {runs.map((r, i) => (
                  <Button
                    key={r.id}
                    size="sm"
                    variant={i === Math.min(runIdx, runs.length - 1) ? "default" : "outline"}
                    onClick={() => {
                      setRunIdx(i);
                      setStepIdx(0);
                    }}
                  >
                    {runLabel(r, t)}
                  </Button>
                ))}
              </div>
            )}
            {runs.length === 1 && <Badge variant="secondary">{run.label}</Badge>}
            {run.stopped &&
              (run.stopReason === "PROTECTION_REVERSAL" || run.stopReason === "PROTECTION_DUT_DAMAGED" ? (
                <Badge
                  variant="outline"
                  className={cn(
                    "border-amber-500/60 text-amber-700 dark:text-amber-400",
                    run.stopReason === "PROTECTION_DUT_DAMAGED" && "border-red-500/60 text-red-600 dark:text-red-400",
                  )}
                >
                  {run.stopReason === "PROTECTION_DUT_DAMAGED"
                    ? t("results.badge.damaged", { step: run.protection?.damagedStep ?? "—" })
                    : t("results.badge.reversal", { v: run.protection?.triggerV_V?.toPrecision(4) ?? "—" })}
                </Badge>
              ) : (
                <Badge variant="outline" className="border-red-500/60 text-red-600 dark:text-red-400">
                  {t("results.badge.stopped", { reason: stopReasonText(run.stopReason, t) })}
                </Badge>
              ))}
            {run.reversal && (
              <Badge variant="outline" className="border-amber-500/40 text-amber-700/90 dark:text-amber-400/90">
                {t("results.badge.reversalFrom", { v: run.reversal.v_V.toPrecision(4) })}
              </Badge>
            )}
          </div>
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <span>
              {t("results.summary", {
                proto: t(run.protocol === "aperture_charge" ? "results.protoB" : "results.protoA"),
                n: run.steps.length,
                ok: usableCount,
                total: run.cvCurve.length,
              })}
            </span>
          </div>
        </CardContent>
      </Card>

      {/* Секущая C–V — в ВЕРХНЕЙ зоне воркбенча (график над настройками, CvChart);
          здесь — детали: телеметрия защиты, таблица шагов, деталь шага, сходимость */}

      {/* Телеметрия защиты Е7-12 (детектор производной утечки) */}
      {run.protection && run.protection.enabled && protectionData.length > 0 && (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <CardTitle className="text-sm">{t("results.prot.title")}</CardTitle>
                <CardDescription>
                  {t("results.prot.desc.pre")} (a<sub>p</sub> &gt; k·σ(a<sub>p</sub>)) {t("results.prot.desc.post")}
                </CardDescription>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {run.protection.triggered && run.protection.triggerV_V !== null && (
                  <Badge variant="outline" className="border-amber-500/60 text-amber-700 dark:text-amber-400">
                    {t("results.prot.reversalAt", { v: formatVolts(run.protection.triggerV_V, 3) })}
                  </Badge>
                )}
                {run.protection.damaged && (
                  <Badge variant="outline" className="border-red-500/60 text-red-600 dark:text-red-400">
                    {t("results.prot.verdict")}
                  </Badge>
                )}
                <Badge variant="outline" className="border-muted-foreground/40 text-muted-foreground">
                  {t("results.prot.windows", {
                    n: protectionData.filter((p) => p.tripped).length,
                    total: protectionData.length,
                  })}
                </Badge>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <InteractiveChart
              xBounds={[
                protectionData.length ? Math.min(...protectionData.map((d) => d.v)) : 0,
                protectionData.length ? Math.max(...protectionData.map((d) => d.v)) : 1,
              ]}
              height="h-56"
              allowYLog
            >
              {({ xDomain, yScale }) => (
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={protectionData} margin={{ top: 8, right: 16, bottom: 18, left: 8 }}>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                    <XAxis
                      dataKey="v"
                      type="number"
                      domain={xDomain}
                      allowDataOverflow
                      tick={{ fontSize: 11 }}
                      tickFormatter={(v) => formatVolts(Number(v), 2)}
                      label={{ value: t("results.prot.xLabel"), position: "insideBottom", offset: -10, fontSize: 11 }}
                    />
                    <YAxis
                      scale={yScale}
                      domain={yScale === "log" ? ["auto", "auto"] : undefined}
                      allowDataOverflow={yScale === "log"}
                      tick={{ fontSize: 11 }}
                      tickFormatter={(v) => formatAmps(Number(v), 2)}
                      width={76}
                      label={{ value: "L_k, A", angle: -90, position: "insideLeft", fontSize: 11 }}
                    />
                    <Tooltip
                      formatter={(v, name) => [name === t("results.prot.significance") ? Number(v).toFixed(1) : formatAmps(Number(v)), String(name)]}
                      labelFormatter={(l) => `V = ${formatVolts(Number(l), 3)}`}
                    />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    {run.protection?.triggerV_V !== null && run.protection?.triggered && (
                      <ReferenceLine
                        x={run.protection.triggerV_V ?? undefined}
                        stroke="#d97706"
                        strokeDasharray="5 4"
                        label={{ value: t("results.prot.reversal"), fontSize: 10, fill: "#d97706", position: "insideTopRight" }}
                      />
                    )}
                    <Line
                      name={t("results.prot.leak")}
                      dataKey="leak"
                      stroke={EMERALD}
                      strokeWidth={2}
                      dot={{ r: 2 }}
                      isAnimationActive={false}
                    />
                    <Scatter
                      name={t("results.prot.tripped")}
                      dataKey="trippedV"
                      fill="#dc2626"
                      fillOpacity={0.85}
                      isAnimationActive={false}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              )}
            </InteractiveChart>
            <p className="mt-1 text-[11px] text-muted-foreground">{t("results.prot.note")}</p>
          </CardContent>
        </Card>
      )}

      {/* Таблица шагов */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("results.steps.title")}</CardTitle>
          <CardDescription>{t("results.steps.desc")}</CardDescription>
        </CardHeader>
        <CardContent>
          <ScrollBox className="max-h-96">
            <Table>
              <TableHeader className="sticky top-0 z-10 bg-card">
                <TableRow>
                  <TableHead>{t("results.th.step")}</TableHead>
                  <TableHead>{t("results.th.vBefore")}</TableHead>
                  <TableHead>{t("results.th.vAfter")}</TableHead>
                  <TableHead>{t("results.th.vMid")}</TableHead>
                  <TableHead>ΔV</TableHead>
                  <TableHead>ΔQ_obs</TableHead>
                  <TableHead>{t("results.th.qCorr")}</TableHead>
                  <TableHead>C_sec</TableHead>
                  <TableHead>u(C)</TableHead>
                  <TableHead>{t("results.th.tailB")}</TableHead>
                  <TableHead>{t("results.th.tailS")}</TableHead>
                  <TableHead>{t("results.th.tail")}</TableHead>
                  <TableHead>pre_settled</TableHead>
                  <TableHead>{t("results.th.flags")}</TableHead>
                  <TableHead>{t("results.th.usable")}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {run.steps.map((st, i) => (
                  <TableRow
                    key={st.step}
                    className={`cursor-pointer ${i === Math.min(stepIdx, run.steps.length - 1) ? "bg-muted" : ""}`}
                    onClick={() => setStepIdx(i)}
                  >
                    <TableCell className="font-mono text-xs">{st.step}</TableCell>
                    <TableCell className="font-mono text-xs">{formatVolts(st.vBefore_V, 3)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatVolts(st.vAfter_V, 3)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatVolts(st.vMid_V, 3)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatVolts(st.dv_V, 3)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatCoulombs(st.qObs_C)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatCoulombs(st.qCorrected_C)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatFarads(st.cSec_F)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatFarads(st.uC_F)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatAmps(st.tailB_A, 2)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatSci(st.tailS_A_s, 2)}</TableCell>
                    <TableCell>
                      <OkBadge ok={st.tailOk} okText="ok" failText={t("results.badge.tailFail")} />
                    </TableCell>
                    <TableCell>
                      <OkBadge ok={st.preSettled} />
                    </TableCell>
                    <TableCell>
                      <div className="flex max-w-56 flex-wrap gap-1">
                        {st.flags.length === 0 && <span className="text-xs text-muted-foreground">—</span>}
                        {st.flags.map((f) => (
                          <FlagBadge key={f} flag={f} />
                        ))}
                      </div>
                    </TableCell>
                    <TableCell>
                      <OkBadge ok={st.usableForPair} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </ScrollBox>
        </CardContent>
      </Card>

      {/* ============================== Деталь шага ============================== */}
      {step && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">
              {t("results.stepDetail.title", {
                n: step.step,
                dir: directionLabel(step.direction, t),
                from: formatVolts(step.vBefore_V, 3),
                to: formatVolts(step.vAfter_V, 3),
              })}
            </CardTitle>
            <CardDescription>{t("results.stepDetail.desc")}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Апертурный график */}
            <div>
              <div className="mb-2 text-xs font-semibold">{t("results.apertures.chartTitle")}</div>
              <InteractiveChart
                xBounds={[
                  apertureData.length ? apertureData[0].tMs : 0,
                  apertureData.length ? apertureData[apertureData.length - 1].tMs : 1,
                ]}
                height="h-64"
                allowYLog
              >
                {({ xDomain, yScale }) => (
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart data={apertureData} margin={{ top: 8, right: 16, bottom: 18, left: 8 }}>
                      <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                      <XAxis
                        dataKey="tMs"
                        type="number"
                        domain={xDomain}
                        tick={{ fontSize: 11 }}
                        tickFormatter={(v) => msTick(Number(v))}
                        label={{ value: t("results.apertures.xLabel"), position: "insideBottom", offset: -10, fontSize: 11 }}
                      />
                      <YAxis
                        scale={yScale}
                        domain={yScale === "log" ? ["auto", "auto"] : undefined}
                        allowDataOverflow={yScale === "log"}
                        tick={{ fontSize: 11 }}
                        tickFormatter={(v) => formatAmps(Number(v), 2)}
                        width={76}
                        label={{ value: "I, A", angle: -90, position: "insideLeft", fontSize: 11 }}
                      />
                      <Tooltip
                        formatter={(v, name) => [formatAmps(Number(v)), String(name)]}
                        labelFormatter={(l) => `t = ${msTick(Number(l))} ms`}
                      />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <ReferenceLine y={0} stroke={GRAY} strokeDasharray="2 2" />
                      <Bar name="Ī_j − L_j" dataKey="iCorr" fill={EMERALD} fillOpacity={0.8} isAnimationActive={false} />
                      <Line
                        name={t("results.apertures.tailName")}
                        dataKey="tailFit"
                        stroke={GRAY}
                        strokeWidth={1.5}
                        strokeDasharray="6 4"
                        dot={false}
                        isAnimationActive={false}
                      />
                      {step.fit && (
                        <Line
                          name={t("results.apertures.modelName", { m: step.fit.model })}
                          dataKey="model"
                          stroke={AMBER}
                          strokeWidth={1.5}
                          dot={{ r: 2 }}
                          connectNulls={false}
                          isAnimationActive={false}
                        />
                      )}
                    </ComposedChart>
                  </ResponsiveContainer>
                )}
              </InteractiveChart>
              <p className="mt-1 text-[11px] text-muted-foreground">
                {t("results.apertures.note", { n: tailWindows.length, tp: run.config.tailPoints })}
              </p>
            </div>

            {/* Таблица апертур */}
            <div>
              <div className="mb-2 text-xs font-semibold">{t("results.apertures.records", { n: step.apertures.length })}</div>
              <div className="max-h-72 overflow-y-auto rounded-md border">
                <Table>
                  <TableHeader className="sticky top-0 z-10 bg-card">
                    <TableRow>
                      <TableHead>j</TableHead>
                      <TableHead>a, s</TableHead>
                      <TableHead>b, s</TableHead>
                      <TableHead>Ī, A</TableHead>
                      <TableHead>{t("results.th.lBg")}</TableHead>
                      <TableHead>Ī − L, A</TableHead>
                      <TableHead>u_i, A</TableHead>
                      <TableHead>{t("results.th.status")}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {step.apertures.map((ap) => (
                      <TableRow key={ap.j}>
                        <TableCell className="font-mono text-xs">{ap.j}</TableCell>
                        <TableCell className="font-mono text-xs">{formatSci(ap.a_s, 3)}</TableCell>
                        <TableCell className="font-mono text-xs">{formatSci(ap.b_s, 3)}</TableCell>
                        <TableCell className="font-mono text-xs">{formatAmps(ap.i_avg_A)}</TableCell>
                        <TableCell className="font-mono text-xs">{formatAmps(ap.i_background_A)}</TableCell>
                        <TableCell className="font-mono text-xs">{formatAmps(ap.i_avg_A - ap.i_background_A)}</TableCell>
                        <TableCell className="font-mono text-xs">{formatAmps(ap.u_i_A)}</TableCell>
                        <TableCell>
                          <Badge
                            variant="outline"
                            className={
                              ap.status === "OK"
                                ? "border-emerald-500/60 text-emerald-700 dark:text-emerald-400"
                                : "border-red-500/60 text-red-600 dark:text-red-400"
                            }
                          >
                            {ap.status}
                          </Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            </div>

            {/* Пропуски */}
            <div className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-3">
              <div className="rounded-md border p-3">
                <div className="text-muted-foreground">{t("results.gaps.total")}</div>
                <div className="font-mono">{formatSeconds(step.gapDuration_s)}</div>
              </div>
              <div className="rounded-md border p-3 sm:col-span-2">
                <div className="text-muted-foreground">{t("results.gaps.intervals")}</div>
                <div className="font-mono break-all">
                  {step.gaps_s.length === 0
                    ? "—"
                    : step.gaps_s.map(([l, r]) => `[${l.toExponential(2)}, ${r.toExponential(2)}]`).join("  ")}
                </div>
              </div>
            </div>

            {/* Протокол А (Кун) */}
            {step.kuhn && (
              <div>
                <div className="mb-2 text-xs font-semibold">{t("results.kuhn.title")}</div>
                <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">Ī, A</div>
                    <div className="font-mono">{formatAmps(step.kuhn.iMeas_A)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">r = ΔV/T, V/s</div>
                    <div className="font-mono">{formatSci(step.kuhn.rampRate_Vps, 3)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">C = |Ī/r|</div>
                    <div className="font-mono">{formatFarads(step.kuhn.cKuhn_F)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.kuhn.cLeak")}</div>
                    <div className="font-mono">{formatFarads(step.kuhn.cKuhnLeakCorrected_F)}</div>
                  </div>
                </div>
              </div>
            )}

            {/* Флаги */}
            <div>
              <div className="mb-2 text-xs font-semibold">{t("results.flags.title")}</div>
              {step.flags.length === 0 ? (
                <p className="text-xs text-muted-foreground">{t("results.flags.none")}</p>
              ) : (
                <div className="space-y-1.5">
                  {step.flags.map((fl) => {
                    const desc = t(`flag.${fl}`);
                    const shown = desc.startsWith("flag.") ? (FLAG_DESCRIPTIONS[fl] ?? fl) : desc;
                    return (
                      <div key={fl} className="flex flex-col gap-1 rounded-md border px-3 py-2 sm:flex-row sm:items-center sm:gap-3">
                        <FlagBadge flag={fl} />
                        <span className="text-xs text-muted-foreground">{shown}</span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Подгонка */}
            {step.fit && (
              <div>
                <div className="mb-2 text-xs font-semibold">{t("results.fit.title", { m: step.fit.model })}</div>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t("results.fit.th.component")}</TableHead>
                      <TableHead>τ, s</TableHead>
                      <TableHead>A, A</TableHead>
                      <TableHead>{t("results.fit.th.q")}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {step.fit.components.map((c, i) => (
                      <TableRow key={i}>
                        <TableCell className="text-xs">{i + 1}</TableCell>
                        <TableCell className="font-mono text-xs">{formatSeconds(c.tau_s)}</TableCell>
                        <TableCell className="font-mono text-xs">{formatAmps(c.a_A)}</TableCell>
                        <TableCell className="font-mono text-xs">{formatCoulombs(c.q_C)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
                <div className="mt-2 grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">reduced χ²</div>
                    <div className="font-mono">{step.fit.reducedChi2.toFixed(2)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.fit.condition")}</div>
                    <div className="font-mono">{step.fit.condition.toExponential(2)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.fit.success")}</div>
                    <div>
                      <OkBadge ok={step.fit.success} />
                    </div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.fit.remaining")}</div>
                    <div className="font-mono">{formatCoulombs(step.fit.remainingTail_C)}</div>
                  </div>
                </div>
                <p className="mt-2 text-[11px] text-muted-foreground">{t("results.fit.note")}</p>
              </div>
            )}

            {/* Истина (симуляция) */}
            {step.truth && (
              <div>
                <div className="mb-2 text-xs font-semibold">{t("results.truth.title")}</div>
                <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-3 lg:grid-cols-4">
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.truth.qFast")}</div>
                    <div className="font-mono">{formatCoulombs(step.truth.qFast_C)}</div>
                  </div>
                  {step.truth.qBranch_C.map((q, i) => (
                    <div key={i} className="rounded-md border p-3">
                      <div className="text-muted-foreground">{t("results.truth.qBranch", { n: i + 1 })}</div>
                      <div className="font-mono">{formatCoulombs(q)}</div>
                    </div>
                  ))}
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.truth.qLeak")}</div>
                    <div className="font-mono">{formatCoulombs(step.truth.qLeak_C)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.truth.qReg")}</div>
                    <div className="font-mono">{formatCoulombs(step.truth.qRegistered_C)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.truth.qGaps")}</div>
                    <div className="font-mono">{formatCoulombs(step.truth.qInGaps_C)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.truth.qTotal")}</div>
                    <div className="font-mono">{formatCoulombs(step.truth.qTotal_C)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.truth.cSec")}</div>
                    <div className="font-mono">{formatFarads(step.truth.cSecTrue_F)}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">{t("results.truth.dev")}</div>
                    <div className="font-mono">
                      {step.truth.cSecTrue_F !== 0
                        ? `${(((step.cSec_F - step.truth.cSecTrue_F) / step.truth.cSecTrue_F) * 100).toFixed(2)} %`
                        : "—"}
                    </div>
                  </div>
                </div>
              </div>
            )}

            <Separator />

            {/* Энергия */}
            <div>
              <div className="mb-2 text-xs font-semibold">{t("results.energy.title")}</div>
              <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                <div className="rounded-md border p-3">
                  <div className="text-muted-foreground">W_port = ∫V·I dt</div>
                  <div className="font-mono">{formatJoules(step.wPort_J)}</div>
                </div>
                <div className="rounded-md border p-3">
                  <div className="text-muted-foreground">{t("results.energy.dU")}</div>
                  <div className="font-mono">{formatJoules(step.dU_J)}</div>
                </div>
                <div className="rounded-md border p-3">
                  <div className="text-muted-foreground">{t("results.energy.dissip")}</div>
                  <div className="font-mono">{formatJoules(step.dissipated_J)}</div>
                </div>
                <div className="rounded-md border p-3">
                  <div className="text-muted-foreground">{t("results.energy.residual")}</div>
                  <div
                    className={`font-mono ${
                      Math.abs(step.energyResidual_J) < 1e-18
                        ? "text-emerald-700 dark:text-emerald-400"
                        : "text-amber-700 dark:text-amber-400"
                    }`}
                  >
                    {formatJoules(step.energyResidual_J)}
                  </div>
                </div>
              </div>
              <div className="mt-2 grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                <div className="rounded-md border bg-muted/30 p-3">
                  <div className="text-muted-foreground">{t("results.energy.wPortRun")}</div>
                  <div className="font-mono">{formatJoules(run.wPortTotal_J)}</div>
                </div>
                <div className="rounded-md border bg-muted/30 p-3">
                  <div className="text-muted-foreground">{t("results.energy.dURun")}</div>
                  <div className="font-mono">{formatJoules(run.dUTotal_J)}</div>
                </div>
                <div className="rounded-md border bg-muted/30 p-3">
                  <div className="text-muted-foreground">{t("results.energy.dissipRun")}</div>
                  <div className="font-mono">{formatJoules(run.dissipatedTotal_J)}</div>
                </div>
                <div className="rounded-md border bg-muted/30 p-3">
                  <div className="text-muted-foreground">{t("results.energy.loop")}</div>
                  <div className="font-mono">{formatJoules(run.loopArea_J)}</div>
                </div>
              </div>
              <p className="mt-2 text-[11px] text-muted-foreground">{t("results.energy.note")}</p>
            </div>

            {/* Неопределённость */}
            <div>
              <div className="mb-2 text-xs font-semibold">{t("results.u.title")}</div>
              <div className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-3">
                <div className="rounded-md border p-3">
                  <div className="text-muted-foreground">u(ΔQ_obs)</div>
                  <div className="font-mono">{formatCoulombs(step.uQ_C)}</div>
                </div>
                <div className="rounded-md border p-3">
                  <div className="text-muted-foreground">u(C_sec)</div>
                  <div className="font-mono">{formatFarads(step.uC_F)}</div>
                </div>
                <div className="rounded-md border p-3">
                  <div className="text-muted-foreground">{t("results.u.qgapFit")}</div>
                  <div className="font-mono">{formatCoulombs(step.fit?.uGapFitOnly_C ?? 0)}</div>
                </div>
              </div>
              <div className="mt-2 rounded-md bg-muted/50 px-3 py-2 font-mono text-[11px] leading-relaxed">
                u²(Q_obs) ≈ Σ [w_j²·u²(I_j−L_j) + (I_j−L_j)²·u²(w_j)]
              </div>
              <p className="mt-2 text-[11px] text-muted-foreground">{t("results.u.note")}</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Сходимость */}
      {step && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">{t("results.conv.title")}</CardTitle>
            <CardDescription>{t("results.conv.desc")}</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={convData} margin={{ top: 8, right: 16, bottom: 18, left: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                  <XAxis
                    dataKey="tMs"
                    type="number"
                    domain={["dataMin", "dataMax"]}
                    tick={{ fontSize: 11 }}
                    tickFormatter={(v) => msTick(Number(v))}
                    label={{ value: t("results.conv.xLabel"), position: "insideBottom", offset: -10, fontSize: 11 }}
                  />
                  <YAxis
                    tick={{ fontSize: 11 }}
                    tickFormatter={(v) => formatCoulombs(Number(v), 2)}
                    width={80}
                    label={{ value: "Q, C", angle: -90, position: "insideLeft", fontSize: 11 }}
                  />
                  <Tooltip
                    formatter={(v) => [formatCoulombs(Number(v)), "Q(T)"]}
                    labelFormatter={(l) => `T = ${msTick(Number(l))} ms`}
                  />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <ReferenceLine
                    y={step.qCorrected_C}
                    stroke={AMBER}
                    strokeDasharray="6 4"
                    label={{ value: t("results.th.qCorr"), fontSize: 10, fill: AMBER, position: "insideTopRight" }}
                  />
                  <Line
                    name={t("results.conv.series")}
                    dataKey="q"
                    stroke={EMERALD}
                    strokeWidth={2}
                    dot={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <Alert className="mt-3">
              <MousePointerClick />
              <AlertDescription>{t("results.conv.alert")}</AlertDescription>
            </Alert>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
