"use client";
/**
 * ВЧ опция (Е7-12) — часть вкладки «Измерение» (SMU B2910BL).
 *
 * Совмещённый опыт QS+HF (METHOD.pdf) — это ОДНО измерение на одном DUT:
 * B2910BL задаёт ступенчатое смещение (через штатный вход Е7-12, 20 кОм в
 * DC-ветви) и измерает QS-ток апертурами; Е7-12 измерает комплексную
 * проводимость на несущей 1 МГц (только CG). Поэтому ВЧ опция живёт на той же
 * вкладке, что и измерение SMU, а не в отдельном разделе.
 *
 * Смещение от Е7-12 НИКОГДА не используется; коррекция электрической длины
 * фикстуры — штатная в Е7-12. Кривые C_sec и Cp не приравниваются (§9).
 */
import { useMemo, useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, Download, Radio, ShieldAlert, TerminalSquare } from "lucide-react";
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
import { useQscvStore, currentDut } from "@/lib/store";
import { apertureSuppression, e712KopLog } from "@/lib/qscv/e712";
import { hfCsv, jointCsv, journalCsv } from "@/lib/qscv/csv";
import { apertureFromConfig } from "@/lib/qscv/smu";
import { formatFarads, formatSci } from "@/lib/qscv/format";
import { DEFAULT_E712, type E712Level, type E712Range, type RunResult } from "@/lib/qscv/types";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { NumField, OkBadge, ScrollBox, directionLabel, downloadText } from "./shared";
import InteractiveChart from "./InteractiveChart";

const EMERALD = "#10b981";
const ORANGE = "#f97316";
const VIOLET = "#8b5cf6";
const ROSE = "#e11d48";
const GRAY = "#71717a";

const HF_NOTE =
  "Смещение подаёт B2910BL через штатный вход Е7-12 (20 кОм — в DC-ветви, не в тракте 1 МГц). " +
  "Внутренний блок смещения Е7-12 не пригоден к измерениям и никогда не используется: " +
  "байты 0x48/0x40/0x5x/0x6x/0x7x запрещены на уровне драйвера.";

// ============================== Паспорт и переключатель ==============================

export function HfOptionCard() {
  const config = useQscvStore((s) => s.config);
  const dutLabel = useQscvStore((s) => s.dutLabel);
  const e712 = useQscvStore((s) => s.e712);
  const setE712 = useQscvStore((s) => s.setE712);
  const hfEnabled = useQscvStore((s) => s.hfEnabled);
  const setHfEnabled = useQscvStore((s) => s.setHfEnabled);

  const patchE712 = (p: Partial<typeof e712>) => setE712({ ...e712, ...p });

  // τ = R·C и подавление 1 МГц апертурой (§5, §8)
  const tauRC = useMemo(() => {
    const dut = currentDut(dutLabel);
    let c = dut.c0_F;
    for (const br of dut.branches) c += br.c_F;
    return e712.rBias_ohm * c;
  }, [dutLabel, e712.rBias_ohm]);

  const suppression = useMemo(() => apertureSuppression(apertureFromConfig(config)), [config]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-sm">
          <Radio className="h-4 w-4" /> ВЧ опция — Е7-12 (совмещённый опыт QS+HF, METHOD.pdf)
        </CardTitle>
        <CardDescription>
          ВЧ C–V снимается ОДНОВРЕМЕННО с QS-измерением SMU на том же DUT: Е7-12 (CG, 1 МГц)
          измеряет комплексную проводимость на плато каждого шага. Требуется протокол B
          (aperture_charge). Запуск — общей кнопкой измерения. У Е7-12 собственный
          VISA-ресурс (адаптер UsbGpib V2), отдельный от SMU B2910BL.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-start gap-3">
          <Switch
            id="hf-option-enabled"
            checked={hfEnabled}
            onCheckedChange={setHfEnabled}
            aria-label="Включить ВЧ опцию Е7-12"
          />
          <Label htmlFor="hf-option-enabled" className="cursor-pointer text-xs leading-relaxed text-muted-foreground">
            Разрешить ВЧ C–V (Е7-12, несущая 1 МГц, только CG) в этом же опыте. Кнопка запуска
            станет «Выполнить QS + HF»; HF-записи, совместные кривые и экспорты появятся на этой
            вкладке ниже.
          </Label>
        </div>

        {hfEnabled && (
          <>
            <Alert>
              <ShieldAlert className="h-4 w-4" />
              <AlertTitle>Смещение от Е7-12 никогда не используется</AlertTitle>
              <AlertDescription>{HF_NOTE}</AlertDescription>
            </Alert>

            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
              <NumField
                label="КОП-адрес (1..30)"
                value={e712.gpibAddr}
                onChange={(v) => patchE712({ gpibAddr: Math.round(v) })}
                min={1}
              />
              {/* Собственный VISA-ресурс Е7-12 — отдельная VISA-сессия, НЕ ресурс SMU */}
              <div className="col-span-2 space-y-1.5 sm:col-span-2 lg:col-span-5">
                <Label className="text-xs" htmlFor="e712-visa-resource">
                  VISA-ресурс Е7-12 — собственный
                </Label>
                <Input
                  id="e712-visa-resource"
                  className="font-mono text-xs"
                  placeholder="USB0::0x03EB::0x2065::…::INSTR — пусто = автопоиск UsbGpib V2"
                  value={e712.visaResource}
                  onChange={(e) => patchE712({ visaResource: e.target.value })}
                  aria-describedby="e712-visa-hint"
                />
                <p id="e712-visa-hint" className="text-[11px] leading-snug text-muted-foreground">
                  Адаптер UsbGpib V2 (VID 03EB / PID 2065) — отдельная VISA-сессия, не ресурс SMU
                  B2910BL. Пусто — автопоиск по VID/PID; КОП-адрес прибору задаётся отдельно (!addr).
                </p>
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">Уровень сигнала</Label>
                <Select
                  value={e712.level}
                  onValueChange={(v) => patchE712({ level: v as E712Level })}
                >
                  <SelectTrigger className="w-full" aria-label="Уровень сигнала Е7-12">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="x0.1">×0.1 (0.1 В)</SelectItem>
                    <SelectItem value="x1">×1 (1.0 В)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">Предел</Label>
                <Select
                  value={String(e712.range)}
                  onValueChange={(v) =>
                    patchE712({ range: (v === "AUTO" ? "AUTO" : Number(v)) as E712Range })
                  }
                >
                  <SelectTrigger className="w-full" aria-label="Предел Е7-12">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="AUTO">АВТ</SelectItem>
                    <SelectItem value="1">1</SelectItem>
                    <SelectItem value="2">2</SelectItem>
                    <SelectItem value="3">3</SelectItem>
                    <SelectItem value="4">4</SelectItem>
                    <SelectItem value="5">5</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <NumField
                label="Усреднение (ЗАП на плато)"
                value={e712.averages}
                onChange={(v) => patchE712({ averages: Math.max(1, Math.round(v)) })}
                min={1}
              />
              <NumField
                label="Время цикла, с (0.15…0.5)"
                value={e712.cycleTime_s}
                onChange={(v) => patchE712({ cycleTime_s: v })}
                min={0.05}
              />
              <NumField
                label="Граница синхронизации, с"
                value={e712.timeBoundS_s}
                onChange={(v) => patchE712({ timeBoundS_s: v })}
                min={0}
              />
              <NumField
                label="Vac на DUT (СКЗ), В"
                value={e712.vacRms_V}
                onChange={(v) => patchE712({ vacRms_V: v })}
                min={0}
              />
              <NumField
                label="R DC-ветви, Ом (штатный вход)"
                value={e712.rBias_ohm}
                onChange={(v) => patchE712({ rBias_ohm: v })}
                min={0}
                hint="METHOD §2/§11: 20 кОм; только DC-ветвь, не тракт 1 МГц"
              />
              <NumField
                label="u(Cp)/Cp — шум (сим.)"
                value={e712.uC_rel}
                onChange={(v) => patchE712({ uC_rel: v })}
                min={0}
                hint="Входные данные симуляции, не паспорт"
              />
              <NumField
                label="u(Gp), См — шум (сим.)"
                value={e712.uGAbs_S}
                onChange={(v) => patchE712({ uGAbs_S: v })}
                min={0}
                hint="Входные данные симуляции, не паспорт"
              />
            </div>

            <div className="grid grid-cols-1 gap-2 text-xs text-muted-foreground sm:grid-cols-3">
              <div className="rounded-md border px-3 py-2">
                τ = R·C ≈ <b>{formatSci(tauRC, 2)} с</b> — оценка RC заряда через DC-ветвь
                (METHOD §5; не гарантирует полного измерения перехода)
              </div>
              <div className="rounded-md border px-3 py-2">
                Подавление 1 МГц апертурой |sin(πfT)/(πfT)| ≈{" "}
                <b>{formatSci(suppression, 2)}</b> (T = {formatSci(apertureFromConfig(config), 2)} с; METHOD §8)
              </div>
              <div className="rounded-md border px-3 py-2">
                Предел системы 200 В (§12): Е7-12 + источник + кабели + оснастка + DUT
              </div>
            </div>

            <div>
              <Button variant="outline" onClick={() => setE712(DEFAULT_E712)}>
                Сбросить паспорт Е7-12
              </Button>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}

// ============================== Результаты совмещённого опыта ==============================

export function HfResultsSection() {
  const config = useQscvStore((s) => s.config);
  const e712 = useQscvStore((s) => s.e712);
  const runs = useQscvStore((s) => s.runs);

  const [runIdx, setRunIdx] = useState(0);
  const [showUnusable, setShowUnusable] = useState(true);

  const hasAnyHf = runs.some((r) => r.hfCurve && r.hfCurve.length > 0);
  const hfRuns = runs.filter((r) => r.hfCurve && r.hfCurve.length > 0);
  const run: RunResult | null = hfRuns.length > 0 ? hfRuns[Math.min(runIdx, hfRuns.length - 1)] : null;

  // ============================== Данные графиков ==============================
  // (мемоизация — React Compiler; производные от run/runIdx пересчитываются при изменении)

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
      .map((p) => ({
        v: p.vdc_V,
        g: p.g_S,
        dir: p.direction,
      }));
  })();

  // ============================== Экспорты ==============================

  const exportCsv = (text: string, filename: string) => {
    if (!text || text.trim() === "") {
      toast.error("Нет данных: сначала выполните совмещённый опыт QS + HF");
      return;
    }
    downloadText(text, filename, "text/csv", true);
    toast.success(`Файл записан: ${filename}`);
  };

  const kopLog = (() => {
    if (!run) return "";
    const steps = run.steps.map((st) => ({
      direction: st.direction,
      step: st.step,
      vSourceNext_V: st.vSourceAfter_V ?? st.vAfter_V,
      nTrigger: e712.averages,
    }));
    return e712KopLog(e712, steps);
  })();

  const sciTick = (v: number): string => formatSci(v, 2);

  if (!hasAnyHf || !run) return null;

  return (
    <>
      {/* ====================== Совместные кривые ====================== */}
      <Card>
        <CardHeader>
          <CardTitle className="flex flex-wrap items-center gap-2 text-sm">
            <Radio className="h-4 w-4" />
            ВЧ C–V (Е7-12): QS C–V и HF C–V — вместе (не приравниваются, METHOD §9)
            {hfRuns.length > 1 && (
              <div className="ml-auto w-64">
                <Select value={String(runIdx)} onValueChange={(v) => setRunIdx(Number(v))}>
                  <SelectTrigger aria-label="Прогон">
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
          </CardTitle>
          <CardDescription>
            C_sec — секущая Q–V в середине интервала (относится к V_mid); Cp — параллельный
            эквивалент на 1 МГц на плато (относится к V_after). Разность кривых — не заряд
            ловушек без модели соответствующей физической задачи.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3">
            <Switch
              id="hf-show-unusable"
              checked={showUnusable}
              onCheckedChange={setShowUnusable}
              aria-label="Показывать непригодные точки"
            />
            <Label htmlFor="hf-show-unusable" className="text-xs text-muted-foreground">
              Показывать непригодные точки (пунктир) — флаги шагов см. в таблице ниже
            </Label>
          </div>
          <InteractiveChart
            xBounds={[
              cvData.length ? Math.min(...cvData.map((d) => d.v as number)) : 0,
              cvData.length ? Math.max(...cvData.map((d) => d.v as number)) : 1,
            ]}
            height="h-72"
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
                    label={{ value: "V_DUT, В", position: "insideBottom", offset: -10 }}
                  />
                  <YAxis
                    scale={yScale}
                    domain={yScale === "log" ? ["auto", "auto"] : undefined}
                    allowDataOverflow={yScale === "log"}
                    tickFormatter={(v: number) => formatFarads(v, 2)}
                    width={86}
                    label={{ value: "C, Ф", angle: -90, position: "insideLeft" }}
                  />
                  <Tooltip
                    formatter={(v: number | string, n: string) => [formatFarads(Number(v), 4), n]}
                    labelFormatter={(v: number) => `V = ${formatSci(v, 4)} В`}
                  />
                  <Legend />
                  <ReferenceLine y={0} stroke={GRAY} strokeDasharray="2 2" />
                  <Line
                    name="C_sec, прямой"
                    dataKey="cSecF"
                    stroke={EMERALD}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    connectNulls
                    isAnimationActive={false}
                  />
                  <Line
                    name="C_sec, обратный"
                    dataKey="cSecR"
                    stroke={ORANGE}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    connectNulls
                    isAnimationActive={false}
                  />
                  <Line
                    name="Cp (1 МГц), прямой"
                    dataKey="cpF"
                    stroke={VIOLET}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    connectNulls
                    isAnimationActive={false}
                  />
                  <Line
                    name="Cp (1 МГц), обратный"
                    dataKey="cpR"
                    stroke={ROSE}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    connectNulls
                    isAnimationActive={false}
                  />
                  <Line
                    name="C_sec, непригодн."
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
                    name="Cp, непригодн."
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
          <InteractiveChart
            xBounds={[
              gvData.length ? Math.min(...gvData.map((d) => d.v as number)) : 0,
              gvData.length ? Math.max(...gvData.map((d) => d.v as number)) : 1,
            ]}
            height="h-56"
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
                    label={{ value: "V_DUT, В", position: "insideBottom", offset: -10 }}
                  />
                  <YAxis
                    scale={yScale}
                    domain={yScale === "log" ? ["auto", "auto"] : undefined}
                    allowDataOverflow={yScale === "log"}
                    tickFormatter={(v: number) => formatSci(v, 2)}
                    width={86}
                    label={{ value: "Gp, См", angle: -90, position: "insideLeft" }}
                  />
                  <Tooltip
                    formatter={(v: number | string, n: string) => [formatSci(Number(v), 4), n]}
                    labelFormatter={(v: number) => `V = ${formatSci(v, 4)} В`}
                  />
                  <Legend />
                  <ReferenceLine y={0} stroke={GRAY} strokeDasharray="2 2" />
                  <Bar name="Gp (1 МГц)" dataKey="g" fill={VIOLET} opacity={0.7} />
                </ComposedChart>
              </ResponsiveContainer>
            )}
          </InteractiveChart>
        </CardContent>
      </Card>

      {/* ====================== Совместные записи ====================== */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">Совместные записи QS+HF (§9)</CardTitle>
          <CardDescription>
            Связь по run/direction/step; окно HF ± граница синхронизации — на плато;
            разность DC (vdc против V_after) — диагностика
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <ScrollBox className="max-h-96">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Шаг</TableHead>
                  <TableHead>Напр.</TableHead>
                  <TableHead className="text-right">V_S до→после, В</TableHead>
                  <TableHead className="text-right">V_DUT до→после, В</TableHead>
                  <TableHead className="text-right">I_bias, А</TableHead>
                  <TableHead className="text-right">C_sec, Ф</TableHead>
                  <TableHead className="text-right">Cp (1 МГц), Ф</TableHead>
                  <TableHead className="text-right">Gp, См</TableHead>
                  <TableHead className="text-right">Δ DC, В</TableHead>
                  <TableHead>Плато</TableHead>
                  <TableHead>HF-зап.</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {run.steps
                  .filter((st) => st.hf && st.hf.length > 0)
                  .map((st) => {
                    const cMean = st.hf!.reduce((s, r) => s + r.cP_F, 0) / st.hf!.length;
                    const gMean = st.hf!.reduce((s, r) => s + r.g_S, 0) / st.hf!.length;
                    const allInside = st.hf!.every((r) => r.insidePlateau);
                    return (
                      <TableRow key={`${st.direction}-${st.step}`}>
                        <TableCell>{st.step}</TableCell>
                        <TableCell>{directionLabel(st.direction)}</TableCell>
                        <TableCell className="text-right font-mono text-xs">
                          {formatSci(st.vSourceBefore_V ?? st.vBefore_V, 3)} →{" "}
                          {formatSci(st.vSourceAfter_V ?? st.vAfter_V, 3)}
                        </TableCell>
                        <TableCell className="text-right font-mono text-xs">
                          {formatSci(st.vBefore_V, 4)} → {formatSci(st.vAfter_V, 4)}
                        </TableCell>
                        <TableCell className="text-right font-mono text-xs">
                          {formatSci(st.iBiasAfter_A ?? 0, 2)}
                        </TableCell>
                        <TableCell className="text-right font-mono text-xs">
                          {formatFarads(st.cSec_F, 3)}
                        </TableCell>
                        <TableCell className="text-right font-mono text-xs">
                          {formatFarads(cMean, 3)}
                        </TableCell>
                        <TableCell className="text-right font-mono text-xs">
                          {formatSci(gMean, 2)}
                        </TableCell>
                        <TableCell className="text-right font-mono text-xs">
                          {formatSci(st.hf![0].vdcDiff_V, 2)}
                        </TableCell>
                        <TableCell>
                          <OkBadge ok={allInside} okText="окно на плато" failText="вне плато" />
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline" className="font-mono text-xs">
                            {st.hf!.length}
                          </Badge>
                        </TableCell>
                      </TableRow>
                    );
                  })}
              </TableBody>
            </Table>
          </ScrollBox>
          {run.steps.some((st) => st.flags.some((f) => f.startsWith("HF_") || f.startsWith("RC_"))) && (
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertTitle>Замечания методики</AlertTitle>
              <AlertDescription>
                {Array.from(
                  new Set(
                    run.steps.flatMap((st) =>
                      st.flags.filter((f) => f.startsWith("HF_") || f.startsWith("RC_")),
                    ),
                  ),
                )
                  .map(
                    (f) =>
                      `${f}: ${
                        f === "HF_NOT_ON_PLATEAU"
                          ? "окно HF не на плато (§9)"
                          : f === "HF_DC_MISMATCH"
                            ? "разность DC превышает допуск (§9)"
                            : "τ=R·C: заметный заряд ступени до первой апертуры (§5)"
                      }`,
                  )
                  .join("; ")}
              </AlertDescription>
            </Alert>
          )}
          <p className="text-[11px] text-muted-foreground">
            Конфигурация опыта: апертура {formatSci(apertureFromConfig(config), 2)} с; КОП-адрес
            Е7-12 — {e712.gpibAddr}; VISA-ресурс Е7-12 —{" "}
            {(e712.visaResource ?? "").trim()
              ? (e712.visaResource ?? "").trim()
              : "автопоиск (UsbGpib V2)"}{" "}
            — собственный, отдельный от SMU; усреднение ЗАП — {e712.averages}; Vac —{" "}
            {e712.vacRms_V} В (СКЗ).
          </p>
        </CardContent>
      </Card>

      {/* ====================== Экспорт ====================== */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm">
            <Download className="h-4 w-4" /> Экспорт ВЧ-опции (форматы qscv_final.py, METHOD §11)
          </CardTitle>
          <CardDescription>
            hf.csv — одна строка на HF-измерение; acquisition.csv — c колонками
            --derive-voltage; КОП-журнал — обмен с Е7-12 для реального прогона
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button
            variant="outline"
            onClick={() => exportCsv(hfCsv(run), `hf_${run.direction}.csv`)}
          >
            hf.csv (Е7-12, §11)
          </Button>
          <Button
            variant="outline"
            onClick={() =>
              exportCsv(journalCsv(run, "qscv_final_hf"), `acquisition_${run.direction}.csv`)
            }
          >
            acquisition.csv (+ derive-voltage)
          </Button>
          <Button
            variant="outline"
            onClick={() => exportCsv(jointCsv(run), `joint_records_${run.direction}.csv`)}
          >
            joint_records.csv (§9)
          </Button>
          <Button
            variant="outline"
            onClick={() => {
              if (!kopLog) {
                toast.error("Нет данных для КОП-журнала");
                return;
              }
              downloadText(kopLog, `e712_kop_${run.direction}.log`, "text/plain");
              toast.success("КОП-журнал Е7-12 записан");
            }}
          >
            <TerminalSquare className="mr-2 h-4 w-4" /> КОП-журнал Е7-12
          </Button>
        </CardContent>
      </Card>
    </>
  );
}
