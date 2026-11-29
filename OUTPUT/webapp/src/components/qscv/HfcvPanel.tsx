"use client";
/**
 * Панель «ВЧ C–V (Е7-12)» — совмещённый опыт QS+HF (METHOD.pdf).
 *
 * Один DUT под медленным ступенчатым смещением B2910BL и малой синусоидальной
 * модуляцией 1 МГц: B2910BL задаёт смещение (через штатный вход Е7-12,
 * 20 кОм в DC-ветви) и измерает QS-ток апертурами; Е7-12 измеряет комплексную
 * проводимость на несущей (только CG). Смещение от Е7-12 НИКОГДА не
 * используется; коррекция электрической длины фикстуры — штатная в Е7-12.
 *
 * Код не приравнивает Cp_HF и C_sec (METHOD §9): кривые показываются вместе,
 * их совместное использование требует модели соответствующей физической задачи.
 */
import { useMemo, useState } from "react";
import { toast } from "sonner";
import {
  Activity,
  AlertTriangle,
  Download,
  Loader2,
  Radio,
  ShieldAlert,
  TerminalSquare,
} from "lucide-react";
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
import { api } from "@/lib/qscv/api-client";
import { apertureSuppression, e712KopLog } from "@/lib/qscv/e712";
import { hfCsv, jointCsv, journalCsv } from "@/lib/qscv/csv";
import { apertureFromConfig } from "@/lib/qscv/smu";
import { formatFarads, formatSci } from "@/lib/qscv/format";
import { DEFAULT_E712, type E712Level, type E712Range, type RunResult } from "@/lib/qscv/types";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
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
import { NumField, OkBadge, PanelHeader, ScrollBox, directionLabel, downloadText } from "./shared";

const EMERALD = "#10b981";
const ORANGE = "#f97316";
const VIOLET = "#8b5cf6";
const ROSE = "#e11d48";
const GRAY = "#71717a";

const HF_TAB_NOTE =
  "Смещение подаёт B2910BL через штатный вход Е7-12 (20 кОм — в DC-ветви, не в тракте 1 МГц). " +
  "Внутренний блок смещения Е7-12 не пригоден к измерениям и никогда не используется: " +
  "байты 0x48/0x40/0x5x/0x6x/0x7x запрещены на уровне драйвера.";

export default function HfcvPanel() {
  const config = useQscvStore((s) => s.config);
  const dutLabel = useQscvStore((s) => s.dutLabel);
  const e712 = useQscvStore((s) => s.e712);
  const setE712 = useQscvStore((s) => s.setE712);
  const runs = useQscvStore((s) => s.runs);
  const setRuns = useQscvStore((s) => s.setRuns);
  const busy = useQscvStore((s) => s.busy);
  const setBusy = useQscvStore((s) => s.setBusy);

  const [running, setRunning] = useState(false);
  const [runIdx, setRunIdx] = useState(0);
  const [showUnusable, setShowUnusable] = useState(true);

  const run: RunResult | null = runs.length > 0 ? runs[Math.min(runIdx, runs.length - 1)] : null;
  const hfRun = run && run.hfCurve ? run : null;

  const patchE712 = (p: Partial<typeof e712>) => setE712({ ...e712, ...p });

  // τ = R·C и подавление 1 МГц апертурой (§5, §8)
  const tauRC = useMemo(() => {
    const dut = currentDut(dutLabel);
    let c = dut.c0_F;
    for (const br of dut.branches) c += br.c_F;
    return e712.rBias_ohm * c;
  }, [dutLabel, e712.rBias_ohm]);

  const suppression = useMemo(
    () => apertureSuppression(apertureFromConfig(config)),
    [config],
  );

  const onRun = async () => {
    setRunning(true);
    setBusy("hfcv-run");
    try {
      const res = await api.runMeasurement({
        config,
        dutLabel,
        e712,
        persist: true,
      });
      setRuns(res);
      setRunIdx(0);
      const nHf = res.reduce((s, r) => s + (r.steps.reduce((a, st) => a + (st.hf?.length ?? 0), 0)), 0);
      toast.success(
        `Совмещённый опыт выполнен: прогонов ${res.length}, HF-записей ${nHf} (Е7-12, CG, 1 МГц)`,
      );
    } catch (e) {
      toast.error(`Ошибка совмещённого опыта: ${(e as Error).message}`);
    } finally {
      setRunning(false);
      setBusy(null);
    }
  };

  // ============================== Данные графиков ==============================

  const cvData = useMemo(() => {
    if (!hfRun) return [];
    const byV = new Map<number, Record<string, number | null>>();
    const put = (v: number, key: string, val: number | null) => {
      const row = byV.get(v) ?? { v };
      row[key] = val;
      byV.set(v, row);
    };
    for (const p of hfRun.cvCurve) {
      const dir = p.direction === "forward" ? "F" : "R";
      if (p.usable) put(p.vMid_V, `cSec${dir}`, p.cSec_F);
      else if (showUnusable) put(p.vMid_V, `cSecBad${dir}`, p.cSec_F);
    }
    for (const p of hfRun.hfCurve ?? []) {
      const dir = p.direction === "forward" ? "F" : "R";
      if (p.usable) put(p.vdc_V, `cp${dir}`, p.cP_F);
      else if (showUnusable) put(p.vdc_V, `cpBad${dir}`, p.cP_F);
    }
    return [...byV.values()].sort((a, b) => (a.v as number) - (b.v as number));
  }, [hfRun, showUnusable]);

  const gvData = useMemo(() => {
    if (!hfRun) return [];
    return [...(hfRun.hfCurve ?? [])]
      .filter((p) => p.usable || showUnusable)
      .sort((a, b) => a.vdc_V - b.vdc_V)
      .map((p) => ({
        v: p.vdc_V,
        g: p.g_S,
        dir: p.direction,
      }));
  }, [hfRun, showUnusable]);

  // ============================== Экспорты ==============================

  const exportCsv = (text: string, filename: string) => {
    if (!text || text.trim() === "") {
      toast.error("Нет данных: сначала выполните совмещённый опыт");
      return;
    }
    downloadText(text, filename, "text/csv", true);
    toast.success(`Файл записан: ${filename}`);
  };

  const kopLog = useMemo(() => {
    if (!hfRun) return "";
    const steps = hfRun.steps.map((st) => ({
      direction: st.direction,
      step: st.step,
      vSourceNext_V: st.vSourceAfter_V ?? st.vAfter_V,
      nTrigger: e712.averages,
    }));
    return e712KopLog(e712, steps);
  }, [hfRun, e712]);

  const sciTick = (v: number): string => formatSci(v, 2);

  return (
    <div className="space-y-4">
      <PanelHeader
        title="ВЧ C–V (Е7-12)"
        subtitle="Совмещённые QS C–V (B2910BL) и HF C–V (Е7-12, 1 МГц, CG) на одном DUT — METHOD.pdf"
      />

      <Alert>
        <ShieldAlert className="h-4 w-4" />
        <AlertTitle>Смещение от Е7-12 никогда не используется</AlertTitle>
        <AlertDescription>{HF_TAB_NOTE}</AlertDescription>
      </Alert>

      {/* ====================== Паспорт Е7-12 ====================== */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm">
            <Radio className="h-4 w-4" /> Паспорт Е7-12 (только адресация и CG)
          </CardTitle>
          <CardDescription>
            Протокол — E712_GUI_v1_5_0.py (табл. 5/6 ТО 2.724.011): адаптер UsbGpib V2,
            «!addr N», «!autoid off», ЗАП = GET, СБУ = DCL, вывод РС/АС по 11 байт до EOI
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
            <NumField
              label="КОП-адрес (1..30)"
              value={e712.gpibAddr}
              onChange={(v) => patchE712({ gpibAddr: Math.round(v) })}
              min={1}
            />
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
        </CardContent>
      </Card>

      {/* ====================== Запуск ====================== */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">Совмещённый опыт</CardTitle>
          <CardDescription>
            Протокол B (апертурные средние на шаг, METHOD §3) + HF-измерения Е7-12 на плато
            каждого шага. Параметры развёртки — вкладка «Паспорт программы».
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center gap-3">
          <Button onClick={onRun} disabled={running || busy !== null}>
            {running ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Activity className="mr-2 h-4 w-4" />}
            Выполнить QS + HF (симуляция)
          </Button>
          <Button
            variant="outline"
            onClick={() => setE712(DEFAULT_E712)}
            disabled={running}
          >
            Сбросить паспорт Е7-12
          </Button>
          {runs.length > 1 && (
            <div className="w-64">
              <Select value={String(runIdx)} onValueChange={(v) => setRunIdx(Number(v))}>
                <SelectTrigger aria-label="Прогон">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {runs.map((r, i) => (
                    <SelectItem key={r.id} value={String(i)}>
                      {r.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}
        </CardContent>
      </Card>

      {!hfRun && (
        <Alert>
          <AlertTriangle className="h-4 w-4" />
          <AlertTitle>Нет HF-данных</AlertTitle>
          <AlertDescription>
            Выполните совмещённый опыт QS + HF — HF-записи и совместные таблицы появятся здесь.
            Обычные QS-прогоны (вкладка «Измерение») HF-записей не содержат.
          </AlertDescription>
        </Alert>
      )}

      {/* ====================== Совместные кривые ====================== */}
      {hfRun && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">
              QS C–V и HF C–V — вместе (не приравниваются, METHOD §9)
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
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={cvData} margin={{ top: 8, right: 16, bottom: 18, left: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                  <XAxis
                    dataKey="v"
                    type="number"
                    domain={["auto", "auto"]}
                    tickFormatter={sciTick}
                    label={{ value: "V_DUT, В", position: "insideBottom", offset: -10 }}
                  />
                  <YAxis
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
                  />
                  <Line
                    name="C_sec, обратный"
                    dataKey="cSecR"
                    stroke={ORANGE}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    connectNulls
                  />
                  <Line
                    name="Cp (1 МГц), прямой"
                    dataKey="cpF"
                    stroke={VIOLET}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    connectNulls
                  />
                  <Line
                    name="Cp (1 МГц), обратный"
                    dataKey="cpR"
                    stroke={ROSE}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    connectNulls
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
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={gvData} margin={{ top: 8, right: 16, bottom: 18, left: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                  <XAxis
                    dataKey="v"
                    type="number"
                    domain={["auto", "auto"]}
                    tickFormatter={sciTick}
                    label={{ value: "V_DUT, В", position: "insideBottom", offset: -10 }}
                  />
                  <YAxis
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
            </div>
          </CardContent>
        </Card>
      )}

      {/* ====================== Совместные записи ====================== */}
      {hfRun && (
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
                  {hfRun.steps
                    .filter((st) => st.hf && st.hf.length > 0)
                    .map((st) => {
                      const cMean =
                        st.hf!.reduce((s, r) => s + r.cP_F, 0) / st.hf!.length;
                      const gMean =
                        st.hf!.reduce((s, r) => s + r.g_S, 0) / st.hf!.length;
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
            {hfRun.steps.some((st) => st.flags.some((f) => f.startsWith("HF_") || f.startsWith("RC_"))) && (
              <Alert variant="destructive">
                <AlertTriangle className="h-4 w-4" />
                <AlertTitle>Замечания методики</AlertTitle>
                <AlertDescription>
                  {Array.from(
                    new Set(
                      hfRun.steps.flatMap((st) =>
                        st.flags.filter((f) => f.startsWith("HF_") || f.startsWith("RC_")),
                      ),
                    ),
                  )
                    .map((f) => `${f}: ${f === "HF_NOT_ON_PLATEAU" ? "окно HF не на плато (§9)" : f === "HF_DC_MISMATCH" ? "разность DC превышает допуск (§9)" : "τ=R·C: заметный заряд ступени до первой апертуры (§5)"}`)
                    .join("; ")}
                </AlertDescription>
              </Alert>
            )}
          </CardContent>
        </Card>
      )}

      {/* ====================== Экспорт ====================== */}
      {hfRun && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Download className="h-4 w-4" /> Экспорт (форматы qscv_final.py, METHOD §11)
            </CardTitle>
            <CardDescription>
              hf.csv — одна строка на HF-измерение; acquisition.csv — c колонками
              --derive-voltage; КОП-журнал — обмен с Е7-12 для реального прогона
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-3">
            <Button
              variant="outline"
              onClick={() => exportCsv(hfCsv(hfRun), `hf_${hfRun.direction}.csv`)}
            >
              hf.csv (Е7-12, §11)
            </Button>
            <Button
              variant="outline"
              onClick={() =>
                exportCsv(journalCsv(hfRun, "qscv_final_hf"), `acquisition_${hfRun.direction}.csv`)
              }
            >
              acquisition.csv (+ derive-voltage)
            </Button>
            <Button
              variant="outline"
              onClick={() => exportCsv(jointCsv(hfRun), `joint_records_${hfRun.direction}.csv`)}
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
                downloadText(kopLog, `e712_kop_${hfRun.direction}.log`, "text/plain");
                toast.success("КОП-журнал Е7-12 записан");
              }}
            >
              <TerminalSquare className="mr-2 h-4 w-4" /> КОП-журнал Е7-12
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
