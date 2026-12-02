"use client";
/**
 * Совместные кривые QS+HF (METHOD §9) — график верхней зоны воркбенча:
 * C_sec (квазистатика) и Cp (1 МГц, Е7-12) на общих осях V + проводимость
 * Gp(V). Извлечено из HfSection без изменения расчёта данных; записи
 * (таблица) и экспорт остаются в секции «Измерение».
 */
import { useState } from "react";
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useQscvStore } from "@/lib/store";
import { useI18n } from "@/lib/i18n";
import { formatFarads, formatSci } from "@/lib/qscv/format";
import type { RunResult } from "@/lib/qscv/types";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import InteractiveChart from "./InteractiveChart";

const EMERALD = "#10b981";
const ORANGE = "#f97316";
const VIOLET = "#7c3aed";
const ROSE = "#e11d48";
const GRAY = "#71717a";

export default function HfCombinedChart() {
  const runs = useQscvStore((s) => s.runs);
  const { t } = useI18n();
  const [runIdx, setRunIdx] = useState(0);
  const [showUnusable, setShowUnusable] = useState(true);

  const hasAnyHf = runs.some((r) => r.hfCurve && r.hfCurve.length > 0);
  const hfRuns = runs.filter((r) => r.hfCurve && r.hfCurve.length > 0);
  const run: RunResult | null = hfRuns.length > 0 ? hfRuns[Math.min(runIdx, hfRuns.length - 1)] : null;

  // Производные от run — без ручной мемоизации (React Compiler; как в HfSection)
  const cvData = (() => {
    if (!run) return [];
    const byV = new Map<number, Record<string, number | null>>();
    const put = (v: number, key: string, val: number | null) => {
      const row = byV.get(v) ?? { v };
      row[key] = val;
      byV.set(v, row);
    };
    for (const p of run.cvCurve) {
      const dir = p.direction === "forward" ? "F" : "R";
      if (p.usable) put(p.vMid_V, `cSec${dir}`, p.cSec_F);
      else if (showUnusable) put(p.vMid_V, `cSecBad${dir}`, p.cSec_F);
    }
    for (const p of run.hfCurve ?? []) {
      const dir = p.direction === "forward" ? "F" : "R";
      if (p.usable) put(p.vdc_V, `cp${dir}`, p.cP_F);
      else if (showUnusable) put(p.vdc_V, `cpBad${dir}`, p.cP_F);
    }
    return [...byV.values()].sort((a, b) => (a.v as number) - (b.v as number));
  })();

  const gvData = (() => {
    if (!run) return [];
    return [...(run.hfCurve ?? [])]
      .filter((p) => p.usable || showUnusable)
      .sort((a, b) => a.vdc_V - b.vdc_V)
      .map((p) => ({ v: p.vdc_V, g: p.g_S, dir: p.direction }));
  })();

  if (!hasAnyHf || !run || cvData.length === 0) {
    return (
      <div className="flex h-full min-h-40 items-center justify-center rounded-md border border-dashed p-4 text-center text-sm text-muted-foreground">
        {t("chart.hf.empty")}
      </div>
    );
  }

  const sciTick = (v: number): string => formatSci(v, 2);

  return (
    <div className="flex h-full flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs text-muted-foreground">{t("chart.hf.caption")}</div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <Label htmlFor="hfz-show-unusable" className="text-xs text-muted-foreground">
              {t("chart.hf.showUnusable")}
            </Label>
            <Switch
              id="hfz-show-unusable"
              checked={showUnusable}
              onCheckedChange={setShowUnusable}
              aria-label={t("chart.hf.showUnusableAria")}
            />
          </div>
          {hfRuns.length > 1 && (
            <div className="w-56">
              <Select value={String(Math.min(runIdx, hfRuns.length - 1))} onValueChange={(v) => setRunIdx(Number(v))}>
                <SelectTrigger aria-label={t("chart.hf.runAria")}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {hfRuns.map((r, i) => (
                    <SelectItem key={r.id} value={String(i)}>
                      {r.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}
        </div>
      </div>
      <div className="min-h-0 flex-[3]">
        <InteractiveChart
          xBounds={[
            Math.min(...cvData.map((d) => d.v as number)),
            Math.max(...cvData.map((d) => d.v as number)),
          ]}
          height="h-full"
          fill
          allowYLog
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
                  tickFormatter={sciTick}
                  label={{ value: t("chart.hf.xLabel"), position: "insideBottom", offset: -10 }}
                />
                <YAxis
                  scale={yScale}
                  domain={yScale === "log" ? ["auto", "auto"] : undefined}
                  allowDataOverflow={yScale === "log"}
                  tickFormatter={(v: number) => formatFarads(v, 2)}
                  width={86}
                  label={{ value: t("chart.hf.cLabel"), angle: -90, position: "insideLeft" }}
                />
                <Tooltip
                  formatter={(v, n) => [formatFarads(Number(v), 4), String(n)]}
                  labelFormatter={(v) => `V = ${formatSci(Number(v), 4)} V`}
                />
                <Legend />
                <ReferenceLine y={0} stroke={GRAY} strokeDasharray="2 2" />
                <Line
                  name={t("chart.hf.cSecF")}
                  dataKey="cSecF"
                  stroke={EMERALD}
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  connectNulls
                  isAnimationActive={false}
                />
                <Line
                  name={t("chart.hf.cSecR")}
                  dataKey="cSecR"
                  stroke={ORANGE}
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  connectNulls
                  isAnimationActive={false}
                />
                <Line
                  name={t("chart.hf.cpF")}
                  dataKey="cpF"
                  stroke={VIOLET}
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  connectNulls
                  isAnimationActive={false}
                />
                <Line
                  name={t("chart.hf.cpR")}
                  dataKey="cpR"
                  stroke={ROSE}
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  connectNulls
                  isAnimationActive={false}
                />
                <Line
                  name={t("chart.hf.cSecBad")}
                  dataKey="cSecBadF"
                  stroke={EMERALD}
                  strokeWidth={1}
                  strokeDasharray="5 4"
                  dot={false}
                  connectNulls
                  hide={!showUnusable}
                  isAnimationActive={false}
                />
                <Line
                  name={t("chart.hf.cpBad")}
                  dataKey="cpBadF"
                  stroke={VIOLET}
                  strokeWidth={1}
                  strokeDasharray="5 4"
                  dot={false}
                  connectNulls
                  hide={!showUnusable}
                  isAnimationActive={false}
                />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </InteractiveChart>
      </div>
      <div className="min-h-0 flex-[2]">
        <InteractiveChart
          xBounds={[
            gvData.length ? Math.min(...gvData.map((d) => d.v as number)) : 0,
            gvData.length ? Math.max(...gvData.map((d) => d.v as number)) : 1,
          ]}
          height="h-full"
          fill
          allowYLog
        >
          {({ xDomain, yScale }) => (
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={gvData} margin={{ top: 8, right: 16, bottom: 18, left: 8 }}>
                <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                <XAxis
                  dataKey="v"
                  type="number"
                  domain={xDomain}
                  allowDataOverflow
                  tickFormatter={sciTick}
                  label={{ value: t("chart.hf.xLabel"), position: "insideBottom", offset: -10 }}
                />
                <YAxis
                  scale={yScale}
                  domain={yScale === "log" ? ["auto", "auto"] : undefined}
                  allowDataOverflow={yScale === "log"}
                  tickFormatter={(v: number) => formatSci(v, 2)}
                  width={86}
                  label={{ value: t("chart.hf.gLabel"), angle: -90, position: "insideLeft" }}
                />
                <Tooltip
                  formatter={(v, n) => [formatSci(Number(v), 4), String(n)]}
                  labelFormatter={(v) => `V = ${formatSci(Number(v), 4)} V`}
                />
                <Legend />
                <ReferenceLine y={0} stroke={GRAY} strokeDasharray="2 2" />
                <Bar name={t("chart.hf.gp")} dataKey="g" fill={VIOLET} opacity={0.7} />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </InteractiveChart>
      </div>
    </div>
  );
}
