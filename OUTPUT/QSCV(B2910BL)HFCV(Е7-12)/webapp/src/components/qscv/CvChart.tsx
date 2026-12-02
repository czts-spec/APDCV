"use client";
/**
 * Секущая C–V (§8) — главный график рабочего места: строится из текущего
 * прогона (store.runs) и живёт в верхней зоне воркбенча (над настройками):
 * кривая видна одновременно с изменением параметров (Quick I/V, KickStart).
 * Извлечено из ResultsPanel без изменения расчёта данных.
 */
import { useMemo, useState } from "react";
import {
  CartesianGrid,
  ComposedChart,
  ErrorBar,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useQscvStore } from "@/lib/store";
import { useI18n } from "@/lib/i18n";
import { formatFarads, formatVolts } from "@/lib/qscv/format";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import InteractiveChart from "./InteractiveChart";
import { protocolLabel } from "./shared";

const EMERALD = "#10b981";
const ORANGE = "#f97316";
const GRAY = "#71717a";

export default function CvChart() {
  const runs = useQscvStore((s) => s.runs);
  const { t } = useI18n();
  const [showUnusable, setShowUnusable] = useState(true);

  const cvData = useMemo(() => {
    if (runs.length === 0) return [];
    const run = runs[0];
    return [...run.cvCurve]
      .sort((a, b) => a.vMid_V - b.vMid_V)
      .map((p) => ({
        v: p.vMid_V,
        // Отчётные линии: только пригодные НЕзащитные шаги (защитные — вне
        // отчётного участка [Vнач, Vкон], идут приглушёнными точками ниже)
        fwd: p.direction === "forward" && p.usable && !p.isGuard ? p.cSec_F : null,
        fwdU: p.direction === "forward" && p.usable && !p.isGuard ? p.uC_F : null,
        rev: p.direction === "reverse" && p.usable && !p.isGuard ? p.cSec_F : null,
        revU: p.direction === "reverse" && p.usable && !p.isGuard ? p.uC_F : null,
        cTrue: p.cSecTrue_F,
        fwdBad: showUnusable && !p.usable && !p.isGuard && p.direction === "forward" ? p.cSec_F : null,
        revBad: showUnusable && !p.usable && !p.isGuard && p.direction === "reverse" ? p.cSec_F : null,
        fwdGuard: showUnusable && p.isGuard && p.direction === "forward" ? p.cSec_F : null,
        revGuard: showUnusable && p.isGuard && p.direction === "reverse" ? p.cSec_F : null,
      }));
  }, [runs, showUnusable]);

  const run = runs[0] ?? null;
  if (!run || cvData.length === 0) {
    return (
      <div className="flex h-full min-h-40 items-center justify-center rounded-md border border-dashed text-sm text-muted-foreground">
        {t("chart.empty")}
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col gap-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs text-muted-foreground">
          {t("chart.cv.mid")} · {t("chart.cv.stepsCount", { n: run.steps.length })} · {protocolLabel(run.protocol, t)}
        </div>
        <div className="flex items-center gap-2">
          <Label htmlFor="cv-show-unusable" className="text-xs text-muted-foreground">
            {t("chart.showUnusable")}
          </Label>
          <Switch
            id="cv-show-unusable"
            checked={showUnusable}
            onCheckedChange={setShowUnusable}
            aria-label={t("chart.showUnusableAria")}
          />
        </div>
      </div>
      <div className="min-h-0 flex-1">
        <InteractiveChart
          xBounds={[
            Math.min(...cvData.map((d) => d.v)),
            Math.max(...cvData.map((d) => d.v)),
          ]}
          height="h-full"
          fill
          allowYLog
          zoomHint={t("chart.hint.crosshair")}
        >
          {({ xDomain, yScale }) => (
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={cvData} margin={{ top: 8, right: 16, bottom: 18, left: 8 }}>
                <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                <XAxis
                  dataKey="v"
                  type="number"
                  domain={xDomain}
                  allowDataOverflow
                  tick={{ fontSize: 11 }}
                  tickFormatter={(v) => formatVolts(Number(v), 2)}
                  label={{ value: t("chart.cv.xLabel"), position: "insideBottom", offset: -10, fontSize: 11 }}
                />
                <YAxis
                  scale={yScale}
                  domain={yScale === "log" ? ["auto", "auto"] : undefined}
                  allowDataOverflow={yScale === "log"}
                  tick={{ fontSize: 11 }}
                  tickFormatter={(v) => formatFarads(Number(v), 2)}
                  width={76}
                  label={{ value: t("chart.cv.yLabel"), angle: -90, position: "insideLeft", fontSize: 11 }}
                />
                <Tooltip
                  formatter={(v, name) => [formatFarads(Number(v)), String(name)]}
                  labelFormatter={(l) => `V = ${formatVolts(Number(l), 3)}`}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {run.protection?.triggered && run.protection.triggerV_V !== null && (
                  <ReferenceLine
                    x={run.protection.triggerV_V}
                    stroke="#d97706"
                    strokeDasharray="5 4"
                    label={{ value: t("chart.cv.protectionReversal"), fontSize: 10, fill: "#d97706", position: "insideTopRight" }}
                  />
                )}
                {run.reversal && (
                  <ReferenceLine
                    x={run.reversal.v_V}
                    stroke="#d97706"
                    strokeDasharray="2 4"
                    label={{ value: t("chart.cv.branchStart"), fontSize: 10, fill: "#d97706", position: "insideTopLeft" }}
                  />
                )}
                <Line
                  name={t("chart.legend.forward")}
                  dataKey="fwd"
                  stroke={EMERALD}
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  connectNulls={false}
                  isAnimationActive={false}
                >
                  <ErrorBar dataKey="fwdU" direction="y" width={3} strokeWidth={1} stroke={EMERALD} />
                </Line>
                <Line
                  name={t("chart.legend.reverse")}
                  dataKey="rev"
                  stroke={ORANGE}
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  connectNulls={false}
                  isAnimationActive={false}
                >
                  <ErrorBar dataKey="revU" direction="y" width={3} strokeWidth={1} stroke={ORANGE} />
                </Line>
                <Line
                  name={t("chart.legend.true")}
                  dataKey="cTrue"
                  stroke={GRAY}
                  strokeWidth={1.5}
                  strokeDasharray="6 4"
                  dot={false}
                  connectNulls={false}
                  isAnimationActive={false}
                />
                <Scatter name={t("chart.legend.fwdBad")} dataKey="fwdBad" fill={GRAY} fillOpacity={0.55} isAnimationActive={false} />
                <Scatter name={t("chart.legend.revBad")} dataKey="revBad" fill={GRAY} fillOpacity={0.55} isAnimationActive={false} />
                <Scatter name={t("chart.legend.fwdGuard")} dataKey="fwdGuard" fill="#94a3b8" fillOpacity={0.4} isAnimationActive={false} />
                <Scatter name={t("chart.legend.revGuard")} dataKey="revGuard" fill="#94a3b8" fillOpacity={0.4} isAnimationActive={false} />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </InteractiveChart>
      </div>
    </div>
  );
}
