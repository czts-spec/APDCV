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
import { useI18n } from "@/lib/i18n";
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

const EMERALD = "#10b981";
const ORANGE = "#f97316";
const VIOLET = "#8b5cf6";
const GRAY = "#71717a";

// ============================== Паспорт и переключатель ==============================

export function HfOptionCard() {
  const { t } = useI18n();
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
          <Radio className="h-4 w-4" /> {t("hf.title")}
        </CardTitle>
        <CardDescription>{t("hf.intro")}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-start gap-3">
          <Switch
            id="hf-option-enabled"
            checked={hfEnabled}
            onCheckedChange={setHfEnabled}
            aria-label={t("hf.enableAria")}
          />
          <Label htmlFor="hf-option-enabled" className="cursor-pointer text-xs leading-relaxed text-muted-foreground">
            {t("hf.enableLabel")}
          </Label>
        </div>

        {hfEnabled && (
          <>
            <Alert>
              <ShieldAlert className="h-4 w-4" />
              <AlertTitle>{t("hf.biasTitle")}</AlertTitle>
              <AlertDescription>{t("hf.note")}</AlertDescription>
            </Alert>

            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
              <NumField
                label={t("hf.gpibAddr")}
                value={e712.gpibAddr}
                onChange={(v) => patchE712({ gpibAddr: Math.round(v) })}
                min={1}
              />
              {/* Собственный VISA-ресурс Е7-12 — отдельная VISA-сессия, НЕ ресурс SMU */}
              <div className="col-span-2 space-y-1.5 sm:col-span-2 lg:col-span-5">
                <Label className="text-xs" htmlFor="e712-visa-resource">
                  {t("hf.visaLabel")}
                </Label>
                <Input
                  id="e712-visa-resource"
                  className="font-mono text-xs"
                  placeholder={t("hf.visaPlaceholder")}
                  value={e712.visaResource}
                  onChange={(e) => patchE712({ visaResource: e.target.value })}
                  aria-describedby="e712-visa-hint"
                />
                <p id="e712-visa-hint" className="text-[11px] leading-snug text-muted-foreground">
                  {t("hf.visaHint")}
                </p>
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">{t("hf.level")}</Label>
                <Select
                  value={e712.level}
                  onValueChange={(v) => patchE712({ level: v as E712Level })}
                >
                  <SelectTrigger className="w-full" aria-label={t("hf.levelAria")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="x0.1">{t("hf.level.x01")}</SelectItem>
                    <SelectItem value="x1">{t("hf.level.x1")}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">{t("hf.range")}</Label>
                <Select
                  value={String(e712.range)}
                  onValueChange={(v) =>
                    patchE712({ range: (v === "AUTO" ? "AUTO" : Number(v)) as E712Range })
                  }
                >
                  <SelectTrigger className="w-full" aria-label={t("hf.rangeAria")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="AUTO">{t("hf.range.auto")}</SelectItem>
                    <SelectItem value="1">1</SelectItem>
                    <SelectItem value="2">2</SelectItem>
                    <SelectItem value="3">3</SelectItem>
                    <SelectItem value="4">4</SelectItem>
                    <SelectItem value="5">5</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <NumField
                label={t("hf.averages")}
                value={e712.averages}
                onChange={(v) => patchE712({ averages: Math.max(1, Math.round(v)) })}
                min={1}
              />
              <NumField
                label={t("hf.cycleTime")}
                value={e712.cycleTime_s}
                onChange={(v) => patchE712({ cycleTime_s: v })}
                min={0.05}
              />
              <NumField
                label={t("hf.timeBound")}
                value={e712.timeBoundS_s}
                onChange={(v) => patchE712({ timeBoundS_s: v })}
                min={0}
              />
              <NumField
                label={t("hf.vac")}
                value={e712.vacRms_V}
                onChange={(v) => patchE712({ vacRms_V: v })}
                min={0}
              />
              <NumField
                label={t("hf.rBias")}
                value={e712.rBias_ohm}
                onChange={(v) => patchE712({ rBias_ohm: v })}
                min={0}
                hint={t("hf.rBiasHint")}
              />
              <NumField
                label={t("hf.uC")}
                value={e712.uC_rel}
                onChange={(v) => patchE712({ uC_rel: v })}
                min={0}
                hint={t("hf.simHint")}
              />
              <NumField
                label={t("hf.uG")}
                value={e712.uGAbs_S}
                onChange={(v) => patchE712({ uGAbs_S: v })}
                min={0}
                hint={t("hf.simHint")}
              />
            </div>

            <div className="grid grid-cols-1 gap-2 text-xs text-muted-foreground sm:grid-cols-3">
              <div className="rounded-md border px-3 py-2">
                {t("hf.tau.pre")}
                <b>{t("hf.tau.value", { v: formatSci(tauRC, 2) })}</b>
                {t("hf.tau.post")}
              </div>
              <div className="rounded-md border px-3 py-2">
                {t("hf.sup.pre")}
                <b>{formatSci(suppression, 2)}</b>
                {t("hf.sup.post", { t: formatSci(apertureFromConfig(config), 2) })}
              </div>
              <div className="rounded-md border px-3 py-2">{t("hf.systemLimit")}</div>
            </div>

            <div>
              <Button variant="outline" onClick={() => setE712(DEFAULT_E712)}>
                {t("hf.reset")}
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
  const { t } = useI18n();
  const config = useQscvStore((s) => s.config);
  const e712 = useQscvStore((s) => s.e712);
  const runs = useQscvStore((s) => s.runs);

  const hasAnyHf = runs.some((r) => r.hfCurve && r.hfCurve.length > 0);
  const hfRuns = runs.filter((r) => r.hfCurve && r.hfCurve.length > 0);
  const run: RunResult | null = hfRuns.length > 0 ? hfRuns[0] : null;

  // ============================== Экспорты ==============================

  const exportCsv = (text: string, filename: string) => {
    if (!text || text.trim() === "") {
      toast.error(t("hf.export.empty"));
      return;
    }
    downloadText(text, filename, "text/csv", true);
    toast.success(t("hf.export.written", { file: filename }));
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

  if (!hasAnyHf || !run) return null;

  return (
    <>
      {/* График QS+HF — в верхней зоне воркбенча (компонент HfCombinedChart) */}

      {/* ====================== Совместные записи ====================== */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("hf.recordsTitle")}</CardTitle>
          <CardDescription>{t("hf.recordsDesc")}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <ScrollBox className="max-h-96">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>{t("hf.col.step")}</TableHead>
                  <TableHead>{t("hf.col.dir")}</TableHead>
                  <TableHead className="text-right">{t("hf.col.vs")}</TableHead>
                  <TableHead className="text-right">{t("hf.col.vdut")}</TableHead>
                  <TableHead className="text-right">{t("hf.col.ibias")}</TableHead>
                  <TableHead className="text-right">{t("hf.col.csec")}</TableHead>
                  <TableHead className="text-right">{t("hf.col.cp")}</TableHead>
                  <TableHead className="text-right">{t("hf.col.gp")}</TableHead>
                  <TableHead className="text-right">{t("hf.col.delta")}</TableHead>
                  <TableHead>{t("hf.col.plateau")}</TableHead>
                  <TableHead>{t("hf.col.hfRec")}</TableHead>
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
                        <TableCell>{directionLabel(st.direction, t)}</TableCell>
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
                          <OkBadge ok={allInside} okText={t("hf.plateau.ok")} failText={t("hf.plateau.fail")} />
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
              <AlertTitle>{t("hf.flagsTitle")}</AlertTitle>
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
                          ? t("hf.flag.HF_NOT_ON_PLATEAU")
                          : f === "HF_DC_MISMATCH"
                            ? t("hf.flag.HF_DC_MISMATCH")
                            : t("hf.flag.rc")
                      }`,
                  )
                  .join("; ")}
              </AlertDescription>
            </Alert>
          )}
          <p className="text-[11px] text-muted-foreground">
            {t("hf.runConfig", {
              ap: formatSci(apertureFromConfig(config), 2),
              addr: e712.gpibAddr,
              visa: (e712.visaResource ?? "").trim()
                ? (e712.visaResource ?? "").trim()
                : t("hf.visaAutodetect"),
              avg: e712.averages,
              vac: e712.vacRms_V,
            })}
          </p>
        </CardContent>
      </Card>

      {/* ====================== Экспорт ====================== */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm">
            <Download className="h-4 w-4" /> {t("hf.exportTitle")}
          </CardTitle>
          <CardDescription>{t("hf.exportDesc")}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button
            variant="outline"
            onClick={() => exportCsv(hfCsv(run), `hf_${run.direction}.csv`)}
          >
            {t("hf.btn.hfCsv")}
          </Button>
          <Button
            variant="outline"
            onClick={() =>
              exportCsv(journalCsv(run, "qscv_final_hf"), `acquisition_${run.direction}.csv`)
            }
          >
            {t("hf.btn.acqCsv")}
          </Button>
          <Button
            variant="outline"
            onClick={() => exportCsv(jointCsv(run), `joint_records_${run.direction}.csv`)}
          >
            {t("hf.btn.jointCsv")}
          </Button>
          <Button
            variant="outline"
            onClick={() => {
              if (!kopLog) {
                toast.error(t("hf.kop.empty"));
                return;
              }
              downloadText(kopLog, `e712_kop_${run.direction}.log`, "text/plain");
              toast.success(t("hf.kop.written"));
            }}
          >
            <TerminalSquare className="mr-2 h-4 w-4" /> {t("hf.btn.kopLog")}
          </Button>
        </CardContent>
      </Card>
    </>
  );
}
