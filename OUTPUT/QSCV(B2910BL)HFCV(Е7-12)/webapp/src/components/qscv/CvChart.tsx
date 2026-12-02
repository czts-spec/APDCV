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
import { formatFarads, formatVolts } from "@/lib/qscv/format";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import InteractiveChart from "./InteractiveChart";

const EMERALD = "#10b981";
const ORANGE = "#f97316";
const GRAY = "#71717a";

export default function CvChart() {
  const runs = useQscvStore((s) => s.runs);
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
        Нет данных: запустите измерение (▶) или загрузите сохранённый прогон
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col gap-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs text-muted-foreground">
          C_sec = ΔQ/ΔV на середине интервала · {run.steps.length} шагов ·{" "}
          {run.protocol === "aperture_charge" ? "протокол B" : "протокол A"}
        </div>
        <div className="flex items-center gap-2">
          <Label htmlFor="cv-show-unusable" className="text-xs text-muted-foreground">
            непригодные шаги
          </Label>
          <Switch
            id="cv-show-unusable"
            checked={showUnusable}
            onCheckedChange={setShowUnusable}
            aria-label="Показать непригодные шаги"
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
          zoomHint="перекрестие — наведение"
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
                  label={{ value: "V середина интервала, В", position: "insideBottom", offset: -10, fontSize: 11 }}
                />
                <YAxis
                  scale={yScale}
                  domain={yScale === "log" ? ["auto", "auto"] : undefined}
                  allowDataOverflow={yScale === "log"}
                  tick={{ fontSize: 11 }}
                  tickFormatter={(v) => formatFarads(Number(v), 2)}
                  width={76}
                  label={{ value: "C_sec, Ф", angle: -90, position: "insideLeft", fontSize: 11 }}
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
                    label={{ value: "разворот защиты", fontSize: 10, fill: "#d97706", position: "insideTopRight" }}
                  />
                )}
                {run.reversal && (
                  <ReferenceLine
                    x={run.reversal.v_V}
                    stroke="#d97706"
                    strokeDasharray="2 4"
                    label={{ value: "начало ветви (защита)", fontSize: 10, fill: "#d97706", position: "insideTopLeft" }}
                  />
                )}
                <Line
                  name="прямой ход"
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
                  name="обратный ход"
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
                  name="истина (модель)"
                  dataKey="cTrue"
                  stroke={GRAY}
                  strokeWidth={1.5}
                  strokeDasharray="6 4"
                  dot={false}
                  connectNulls={false}
                  isAnimationActive={false}
                />
                <Scatter name="прямой (не годен)" dataKey="fwdBad" fill={GRAY} fillOpacity={0.55} isAnimationActive={false} />
                <Scatter name="обратный (не годен)" dataKey="revBad" fill={GRAY} fillOpacity={0.55} isAnimationActive={false} />
                <Scatter name="прямой (защитный шаг)" dataKey="fwdGuard" fill="#94a3b8" fillOpacity={0.4} isAnimationActive={false} />
                <Scatter name="обратный (защитный шаг)" dataKey="revGuard" fill="#94a3b8" fillOpacity={0.4} isAnimationActive={false} />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </InteractiveChart>
      </div>
    </div>
  );
}
