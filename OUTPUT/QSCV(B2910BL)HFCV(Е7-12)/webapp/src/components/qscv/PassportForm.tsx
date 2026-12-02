"use client";
/**
 * Панель «Паспорт программы» — методика §5 (плюс §7.1, §9, §12, qscv_final).
 * Редактор MeasurementConfig + модель DUT (симуляция) + пресеты + проверка согласованности.
 */
import { useMemo, useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, Loader2, Save, Settings2 } from "lucide-react";
import { useQscvStore, currentDut } from "@/lib/store";
import { api } from "@/lib/qscv/api-client";
import {
  DEFAULT_CONFIG,
  DUT_PRESETS,
  type BackgroundMode,
  type FitModel,
  type GapMode,
  type MeasurementConfig,
  type SpeedMode,
} from "@/lib/qscv/types";
import { formatAmps, formatEng, formatFarads, formatSeconds } from "@/lib/qscv/format";
import { useI18n } from "@/lib/i18n";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Separator } from "@/components/ui/separator";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { NumField, PanelHeader, TimingDiagram, effectiveAperture, protocolLabel } from "./shared";
import { buildRampPlan } from "@/lib/qscv/protection";
import { apertureTimes } from "@/lib/qscv/smu";

const CURRENT_RANGES: { value: number; label: string }[] = [
  { value: 10e-9, label: "10 nA" },
  { value: 100e-9, label: "100 nA" },
  { value: 1e-6, label: "1 µA" },
  { value: 10e-6, label: "10 µA" },
  { value: 100e-6, label: "100 µA" },
  { value: 1e-3, label: "1 mA" },
  { value: 10e-3, label: "10 mA" },
  { value: 100e-3, label: "100 mA" },
];

const BACKGROUND_MODES: { value: BackgroundMode; label: string; descKey: string }[] = [
  { value: "none", label: "none", descKey: "passport.bg.none" },
  { value: "mean_tail", label: "mean_tail", descKey: "passport.bg.meanTail" },
  { value: "linear_tail", label: "linear_tail", descKey: "passport.bg.linearTail" },
  { value: "blank", label: "blank", descKey: "passport.bg.blank" },
];

const SPEED_MODES: { value: SpeedMode; labelKey: string }[] = [
  { value: "auto", labelKey: "passport.speed.auto" },
  { value: "short", labelKey: "passport.speed.short" },
  { value: "medium", labelKey: "passport.speed.medium" },
  { value: "normal", labelKey: "passport.speed.normal" },
  { value: "long", labelKey: "passport.speed.long" },
  { value: "manual", labelKey: "passport.speed.manual" },
];

const SECTION_IDS = [
  "voltage",
  "ramp",
  "current",
  "integration",
  "timing",
  "preparation",
  "background",
  "tail",
  "gaps",
  "uncertainty",
  "housekeeping",
  "noise",
];

export default function PassportForm() {
  const { t } = useI18n();
  const config = useQscvStore((s) => s.config);
  const setConfig = useQscvStore((s) => s.setConfig);
  const dutLabel = useQscvStore((s) => s.dutLabel);
  const setDutLabel = useQscvStore((s) => s.setDutLabel);
  const busy = useQscvStore((s) => s.busy);
  const e712 = useQscvStore((s) => s.e712);
  const hfEnabled = useQscvStore((s) => s.hfEnabled);
  const [saving, setSaving] = useState(false);

  const upd = (patch: Partial<MeasurementConfig>) => setConfig({ ...config, ...patch });

  const aperture = useMemo(() => effectiveAperture(config), [config]);

  // Предпросмотр рампы: период шага из расписания (апертуры/переход + выдержка плато ВЧ)
  const rampPreview = useMemo(() => {
    try {
      const { a, b } = apertureTimes(config);
      const isProtoB = config.protocol === "aperture_charge";
      const tHfHold = hfEnabled
        ? 2 * e712.timeBoundS_s + Math.max(1, Math.round(e712.averages)) * e712.cycleTime_s
        : 0;
      const period =
        (isProtoB
          ? Math.max(b[b.length - 1], config.tranDelay_s + config.tranTime_s)
          : config.trigInterval_s) + tHfHold;
      return { plan: buildRampPlan(config, period), error: null as string | null };
    } catch (e) {
      return { plan: null, error: (e as Error).message };
    }
  }, [config, e712, hfEnabled]);

  const updRamp = (patch: Partial<MeasurementConfig["ramp"]>) =>
    setConfig({ ...config, ramp: { ...config.ramp, ...patch } });
  const updDetector = (patch: Partial<MeasurementConfig["protection"]["detector"]>) =>
    setConfig({
      ...config,
      protection: { ...config.protection, detector: { ...config.protection.detector, ...patch } },
    });

  const warnings = useMemo(() => {
    const w: string[] = [];
    if (config.vStep_V <= 0) w.push(t("passport.warn.vstep"));
    if (config.vStart_V === config.vEnd_V) w.push(t("passport.warn.vstartend"));
    if (config.trigInterval_s > 0 && aperture.seconds > config.trigInterval_s)
      w.push(
        t("passport.warn.apertureOver", {
          a: formatSeconds(aperture.seconds),
          b: formatSeconds(config.trigInterval_s),
        }),
      );
    else if (
      config.trigInterval_s > 0 &&
      aperture.seconds < config.trigInterval_s &&
      aperture.seconds > 0.9 * config.trigInterval_s
    )
      w.push(
        t("passport.warn.aperture90", {
          a: formatSeconds(aperture.seconds),
          b: formatSeconds(config.trigInterval_s),
        }),
      );
    if (config.trigCount < config.tailPoints + 2)
      w.push(t("passport.warn.tailShort", { n: config.trigCount, m: config.tailPoints + 2 }));
    if (config.protocol === "kuhn_staircase" && config.trigCount !== 1)
      w.push(t("passport.warn.kuhnSingle"));
    if (config.directions.length === 0) w.push(t("passport.warn.noDirections"));
    return w;
  }, [config, aperture, t]);

  const dut = currentDut(dutLabel);

  const onSave = async () => {
    setSaving(true);
    try {
      await api.saveConfig({ config, dutLabel });
      toast.success(t("passport.toast.saved"));
    } catch (e) {
      toast.error(t("passport.toast.saveError", { error: (e as Error).message }));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <PanelHeader title={t("passport.title")} subtitle={t("passport.subtitle")} />

      {/* Соглашения по значению полей см. в методике §5; предупреждения ниже — не блокирующие */}
      {warnings.length > 0 && (
        <Alert>
          <AlertTriangle />
          <AlertTitle>{t("passport.warn.title", { n: warnings.length })}</AlertTitle>
          <AlertDescription>
            <ul className="list-disc space-y-1 pl-4">
              {warnings.map((w, i) => (
                <li key={i}>{w}</li>
              ))}
            </ul>
          </AlertDescription>
        </Alert>
      )}

      <Accordion type="multiple" defaultValue={SECTION_IDS} className="rounded-xl border bg-card px-6">
        {/* ============================== Напряжение ============================== */}
        <AccordionItem value="voltage">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.voltage")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <NumField
                label={t("passport.v.start")}
                value={config.vStart_V}
                onChange={(v) => upd({ vStart_V: v })}
                step="any"
              />
              <NumField
                label={t("passport.v.stop")}
                value={config.vEnd_V}
                onChange={(v) => upd({ vEnd_V: v })}
                step="any"
              />
              <NumField
                label={t("passport.v.step")}
                value={config.vStep_V}
                onChange={(v) => upd({ vStep_V: v })}
                step="any"
                min={0}
                hint={t("passport.v.stepHint")}
              />
              <NumField
                label={t("passport.v.cycles")}
                value={config.cycles}
                onChange={(v) => upd({ cycles: Math.max(1, Math.round(v)) })}
                step="1"
                min={1}
                hint={t("passport.v.cyclesHint")}
              />
            </div>
            <Separator className="my-4" />
            <div className="space-y-2">
              <Label className="text-xs">{t("passport.v.directions")}</Label>
              <div className="flex flex-wrap gap-4">
                <label className="flex cursor-pointer items-center gap-2 text-sm">
                  <Checkbox
                    checked={config.directions.includes("forward")}
                    onCheckedChange={(v) =>
                      upd({
                        directions: v
                          ? [...config.directions, "forward"]
                          : config.directions.filter((d) => d !== "forward"),
                      })
                    }
                  />
                  {t("common.direction.forward")}
                </label>
                <label className="flex cursor-pointer items-center gap-2 text-sm">
                  <Checkbox
                    checked={config.directions.includes("reverse")}
                    onCheckedChange={(v) =>
                      upd({
                        directions: v
                          ? [...config.directions, "reverse"]
                          : config.directions.filter((d) => d !== "reverse"),
                      })
                    }
                  />
                  {t("common.direction.reverse")}
                </label>
              </div>
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Рампа и защита Е7-12 ============================== */}
        <AccordionItem value="ramp">
          <AccordionTrigger className="text-sm font-semibold">
            {t("passport.sec.ramp")}
          </AccordionTrigger>
          <AccordionContent>
            <Alert className="mb-4">
              <Settings2 />
              <AlertTitle>{t("passport.ramp.title")}</AlertTitle>
              <AlertDescription>{t("passport.ramp.desc")}</AlertDescription>
            </Alert>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="space-y-1.5">
                <Label className="text-xs">{t("passport.ramp.mode")}</Label>
                <Select
                  value={config.ramp.mode}
                  onValueChange={(v) => updRamp({ mode: v as "rate" | "step" })}
                >
                  <SelectTrigger className="w-full" aria-label={t("passport.ramp.mode")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="rate">{t("passport.ramp.modeRate")}</SelectItem>
                    <SelectItem value="step">{t("passport.ramp.modeStep")}</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-[11px] text-muted-foreground">
                  {config.ramp.mode === "rate" ? t("passport.ramp.modeNoteRate") : t("passport.ramp.modeNoteStep")}
                </p>
              </div>
              <NumField
                label={t("passport.ramp.rate")}
                value={config.ramp.rate_V_per_s}
                onChange={(v) => updRamp({ rate_V_per_s: v })}
                step="any"
                min={0}
                hint={t("passport.ramp.rateHint")}
              />
              <NumField
                label={t("passport.ramp.guardSteps")}
                value={config.ramp.guardSteps}
                onChange={(v) => updRamp({ guardSteps: Math.max(0, Math.round(v)) })}
                step="1"
                min={0}
                hint={t("passport.ramp.guardHint")}
              />
              {config.ramp.mode === "step" ? (
                <NumField
                  label={t("passport.v.step")}
                  value={config.vStep_V}
                  onChange={(v) => upd({ vStep_V: v })}
                  step="any"
                  min={0}
                  hint={t("passport.ramp.stepOnlyHint")}
                />
              ) : (
                <div className="space-y-1.5">
                  <Label className="text-xs">{t("passport.ramp.derived")}</Label>
                  <div className="flex h-9 items-center rounded-md border bg-muted/50 px-3 font-mono text-sm">
                    {rampPreview.plan ? rampPreview.plan.vStepUsed_V.toPrecision(4) : "—"}
                  </div>
                  <p className="text-[11px] text-muted-foreground">
                    {t("passport.ramp.derivedNote", {
                      p: rampPreview.plan ? rampPreview.plan.stepPeriod_s.toPrecision(4) : "—",
                    })}
                  </p>
                </div>
              )}
            </div>
            {rampPreview.error && (
              <Alert variant="destructive" className="mt-3">
                <AlertTriangle />
                <AlertDescription>{rampPreview.error}</AlertDescription>
              </Alert>
            )}
            {rampPreview.plan && (
              <div className="mt-3 grid grid-cols-2 gap-2 rounded-md border bg-muted/40 p-3 text-[12px] sm:grid-cols-4">
                <div>
                  <div className="text-muted-foreground">{t("passport.ramp.achieved")}</div>
                  <div className="font-mono">
                    {rampPreview.plan.achievedRate_V_per_s.toPrecision(4)} V/s
                    {!rampPreview.plan.rateAchieved && (
                      <span className="ml-1 text-amber-600 dark:text-amber-400">
                        {t("passport.ramp.belowRequested")}
                      </span>
                    )}
                  </div>
                </div>
                <div>
                  <div className="text-muted-foreground">{t("passport.ramp.reported")}</div>
                  <div className="font-mono">
                    {rampPreview.plan.reportedLow_V.toPrecision(4)} … {rampPreview.plan.reportedHigh_V.toPrecision(4)} V
                  </div>
                </div>
                <div>
                  <div className="text-muted-foreground">{t("passport.ramp.physical")}</div>
                  <div className="font-mono">
                    {rampPreview.plan.physicalLow_V.toPrecision(4)} … {rampPreview.plan.physicalHigh_V.toPrecision(4)} V
                  </div>
                </div>
                <div>
                  <div className="text-muted-foreground">{t("passport.ramp.clip")}</div>
                  <div className="font-mono">
                    {rampPreview.plan.clippedLow || rampPreview.plan.clippedHigh ? (
                      <span className="text-amber-600 dark:text-amber-400">
                        {rampPreview.plan.clippedLow ? `${t("passport.ramp.clipLow")} ` : ""}
                        {rampPreview.plan.clippedHigh ? t("passport.ramp.clipHigh") : ""}
                      </span>
                    ) : (
                      t("passport.ramp.clipNone")
                    )}
                  </div>
                </div>
              </div>
            )}

            <Separator className="my-4" />

            <div className="mb-3 flex items-center justify-between gap-4">
              <div>
                <div className="text-sm font-semibold">{t("passport.ramp.protectionTitle")}</div>
                <p className="text-[11px] text-muted-foreground">{t("passport.ramp.protectionDesc")}</p>
              </div>
              <label className="flex shrink-0 cursor-pointer items-center gap-2 text-sm">
                <Switch
                  checked={config.protection.enabled}
                  onCheckedChange={(v) =>
                    setConfig({ ...config, protection: { ...config.protection, enabled: v } })
                  }
                />
                {t("passport.ramp.protectionOn")}
              </label>
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="space-y-1.5">
                <Label className="text-xs">{t("passport.ramp.detectorOrder")}</Label>
                <Select
                  value={String(config.protection.detector.order)}
                  onValueChange={(v) => updDetector({ order: Number(v) === 3 ? 3 : 2 })}
                  disabled={!config.protection.enabled}
                >
                  <SelectTrigger className="w-full" aria-label={t("passport.ramp.detectorOrderAria")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="2">{t("passport.ramp.order2")}</SelectItem>
                    <SelectItem value="3">{t("passport.ramp.order3")}</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-[11px] text-muted-foreground">{t("passport.ramp.orderNote")}</p>
              </div>
              <NumField
                label={t("passport.ramp.window")}
                value={config.protection.detector.windowSteps}
                onChange={(v) => updDetector({ windowSteps: Math.max(2, Math.round(v)) })}
                step="1"
                min={2}
                hint={t("passport.ramp.windowHint")}
              />
              <NumField
                label={t("passport.ramp.k")}
                value={config.protection.detector.significance_k}
                onChange={(v) => updDetector({ significance_k: v })}
                step="any"
                min={0}
                hint={t("passport.ramp.kHint")}
              />
              <NumField
                label={t("passport.ramp.confirm")}
                value={config.protection.detector.confirmWindows}
                onChange={(v) => updDetector({ confirmWindows: Math.max(1, Math.round(v)) })}
                step="1"
                min={1}
                hint={t("passport.ramp.confirmHint")}
              />
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Ток ============================== */}
        <AccordionItem value="current">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.current")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <NumField
                label={t("passport.i.compliance")}
                value={config.iCompliance_A}
                onChange={(v) => upd({ iCompliance_A: v })}
                step="any"
                hint={t("passport.i.complianceHint")}
              />
              <div className="space-y-1.5">
                <Label className="text-xs">{t("passport.i.rangeMode")}</Label>
                <Select
                  value={config.iRangeMode}
                  onValueChange={(v) => upd({ iRangeMode: v as "auto" | "fixed" })}
                >
                  <SelectTrigger className="w-full" aria-label={t("passport.i.rangeModeAria")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="auto">{t("passport.i.auto")}</SelectItem>
                    <SelectItem value="fixed">{t("passport.i.fixed")}</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-[11px] text-muted-foreground">{t("passport.i.autorangeNote")}</p>
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">{t("passport.i.range")}</Label>
                <Select
                  value={String(config.iRange_A)}
                  onValueChange={(v) => upd({ iRange_A: parseFloat(v) })}
                  disabled={config.iRangeMode === "auto"}
                >
                  <SelectTrigger className="w-full" aria-label={t("passport.i.range")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {CURRENT_RANGES.map((r) => (
                      <SelectItem key={r.value} value={String(r.value)}>
                        {r.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <p className="text-[11px] text-muted-foreground">{t("passport.i.rangesNote")}</p>
              </div>
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Интегрирование ============================== */}
        <AccordionItem value="integration">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.integration")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <div className="space-y-1.5">
                <Label className="text-xs">{t("passport.int.speedMode")}</Label>
                <Select value={config.speedMode} onValueChange={(v) => upd({ speedMode: v as SpeedMode })}>
                  <SelectTrigger className="w-full" aria-label={t("passport.int.speedModeAria")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {SPEED_MODES.map((m) => (
                      <SelectItem key={m.value} value={m.value}>
                        {t(m.labelKey)}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <p className="text-[11px] text-muted-foreground">{aperture.note}</p>
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">{t("passport.int.apertureEntry")}</Label>
                <Select
                  value={config.apertureMode}
                  onValueChange={(v) => upd({ apertureMode: v as "nplc" | "seconds" })}
                  disabled={config.speedMode !== "manual"}
                >
                  <SelectTrigger className="w-full" aria-label={t("passport.int.apertureEntryAria")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="nplc">{t("passport.int.nplc")}</SelectItem>
                    <SelectItem value="seconds">{t("passport.int.seconds")}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              {config.speedMode === "manual" && config.apertureMode === "nplc" && (
                <NumField
                  label="NPLC"
                  value={config.nplc}
                  onChange={(v) => upd({ nplc: v })}
                  step="0.01"
                  min={0.01}
                  hint={t("passport.int.nplcHint")}
                />
              )}
              {config.speedMode === "manual" && config.apertureMode === "seconds" && (
                <NumField
                  label={t("passport.int.aperture")}
                  value={config.aperture_s}
                  onChange={(v) => upd({ aperture_s: v })}
                  step="any"
                  min={0}
                  hint={t("passport.int.apertureHint")}
                />
              )}
              <div className="space-y-1.5">
                <Label className="text-xs">{t("passport.int.lineFreq")}</Label>
                <Select value={String(config.lineFreq_Hz)} onValueChange={(v) => upd({ lineFreq_Hz: parseFloat(v) })}>
                  <SelectTrigger className="w-full" aria-label={t("passport.int.lineFreqAria")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="50">50 Hz</SelectItem>
                    <SelectItem value="60">60 Hz</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-[11px] text-muted-foreground">{t("passport.int.lineFreqNote")}</p>
              </div>
            </div>
            <div className="mt-3 rounded-md bg-muted/50 px-3 py-2 font-mono text-xs">
              {t("passport.int.apertureLine", {
                s: formatSeconds(aperture.seconds),
                n: aperture.nplc.toFixed(aperture.nplc < 0.1 ? 3 : 2),
              })}
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Тайминг ============================== */}
        <AccordionItem value="timing">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.timing")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
              <NumField
                label={t("passport.timing.timerPeriod")}
                value={config.trigInterval_s}
                onChange={(v) => upd({ trigInterval_s: v })}
                step="any"
                hint={t("passport.timing.timerPeriodHint")}
              />
              <NumField
                label={t("passport.timing.trigCount")}
                value={config.trigCount}
                onChange={(v) => upd({ trigCount: Math.max(1, Math.round(v)) })}
                step="1"
                min={1}
                hint={t("passport.timing.trigCountHint")}
              />
              <NumField
                label={t("passport.timing.tranDelay")}
                value={config.tranDelay_s}
                onChange={(v) => upd({ tranDelay_s: v })}
                step="any"
                hint={t("passport.timing.tranDelayHint")}
              />
              <NumField
                label={t("passport.timing.acqDelay")}
                value={config.acqDelay_s}
                onChange={(v) => upd({ acqDelay_s: v })}
                step="any"
                hint={t("passport.timing.acqDelayHint")}
              />
              <NumField
                label={t("passport.timing.tranTime")}
                value={config.tranTime_s}
                onChange={(v) => upd({ tranTime_s: v })}
                step="any"
                hint={t("passport.timing.tranTimeHint")}
              />
            </div>
            <div className="mt-4 rounded-md border p-3">
              <TimingDiagram
                interval={config.trigInterval_s}
                aperture={aperture.seconds}
                tranDelay={config.tranDelay_s}
                acqDelay={config.acqDelay_s}
                tranTime={config.tranTime_s}
                windows={5}
                mode="config"
              />
              <p className="mt-1 text-[11px] text-muted-foreground">{t("passport.timing.schema")}</p>
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Подготовка ============================== */}
        <AccordionItem value="preparation">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.preparation")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <NumField
                label={t("passport.prep.bias")}
                value={config.preBias_V}
                onChange={(v) => upd({ preBias_V: v })}
                step="any"
                hint={t("passport.prep.biasHint")}
              />
              <NumField
                label={t("passport.prep.duration")}
                value={config.preBiasDuration_s}
                onChange={(v) => upd({ preBiasDuration_s: v })}
                step="any"
              />
              <NumField
                label={t("passport.prep.dIdt")}
                value={config.settleDIdt_A_s}
                onChange={(v) => upd({ settleDIdt_A_s: v })}
                step="any"
                hint={t("passport.prep.dIdtHint")}
              />
            </div>
            <p className="mt-3 text-[11px] text-muted-foreground">{t("passport.prep.note")}</p>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Фон ============================== */}
        <AccordionItem value="background">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.background")}</AccordionTrigger>
          <AccordionContent>
            <div className="space-y-1.5">
              <Label className="text-xs">{t("passport.bg.method")}</Label>
              <Select value={config.backgroundMode} onValueChange={(v) => upd({ backgroundMode: v as BackgroundMode })}>
                <SelectTrigger className="w-full sm:w-80" aria-label={t("passport.bg.methodAria")}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {BACKGROUND_MODES.map((m) => (
                    <SelectItem key={m.value} value={m.value}>
                      {m.label} — {t(m.descKey)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-[11px] text-muted-foreground">
                {t(BACKGROUND_MODES.find((m) => m.value === config.backgroundMode)?.descKey ?? "")}{" "}
                {t("passport.bg.note")}
              </p>
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Допуск ============================== */}
        <AccordionItem value="tail">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.tail")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
              <NumField
                label={t("passport.tail.windows")}
                value={config.tailPoints}
                onChange={(v) => upd({ tailPoints: Math.max(1, Math.round(v)) })}
                step="1"
                min={1}
              />
              <NumField
                label={t("passport.tail.iLim")}
                value={config.tailLimit_A}
                onChange={(v) => upd({ tailLimit_A: v })}
                step="any"
                hint={t("passport.tail.iLimHint")}
              />
              <NumField
                label={t("passport.tail.sLim")}
                value={config.slopeLimit_A_s}
                onChange={(v) => upd({ slopeLimit_A_s: v })}
                step="any"
                hint={t("passport.tail.sLimHint")}
              />
              <NumField
                label={t("passport.tail.k")}
                value={config.kFactor}
                onChange={(v) => upd({ kFactor: v })}
                step="0.01"
                hint={t("passport.tail.kHint")}
              />
              <NumField
                label={t("passport.tail.conv")}
                value={config.convergencePct}
                onChange={(v) => upd({ convergencePct: v })}
                step="0.1"
                hint={t("passport.tail.convHint")}
              />
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Пропуски и модель ============================== */}
        <AccordionItem value="gaps">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.gaps")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="space-y-1.5">
                <Label className="text-xs">{t("passport.gaps.mode")}</Label>
                <Select value={config.gapMode} onValueChange={(v) => upd({ gapMode: v as GapMode })}>
                  <SelectTrigger className="w-full" aria-label={t("passport.gaps.mode")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="reject">{t("passport.gaps.reject")}</SelectItem>
                    <SelectItem value="bound">{t("passport.gaps.bound")}</SelectItem>
                    <SelectItem value="model">{t("passport.gaps.model")}</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-[11px] leading-snug text-muted-foreground">
                  {config.gapMode === "reject" && t("passport.gaps.rejectNote")}
                  {config.gapMode === "bound" && t("passport.gaps.boundNote")}
                  {config.gapMode === "model" && t("passport.gaps.modelNote")}
                </p>
              </div>
              <NumField
                label={t("passport.gaps.iBound")}
                value={config.gapCurrentBound_A}
                onChange={(v) => upd({ gapCurrentBound_A: v })}
                step="any"
                hint={t("passport.gaps.iBoundHint")}
              />
              <div className="space-y-1.5">
                <Label className="text-xs">{t("passport.gaps.fitModel")}</Label>
                <Select value={config.fitModel} onValueChange={(v) => upd({ fitModel: v as FitModel })}>
                  <SelectTrigger className="w-full" aria-label={t("passport.gaps.fitModel")}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">{t("passport.gaps.none")}</SelectItem>
                    <SelectItem value="exp1">{t("passport.gaps.exp1")}</SelectItem>
                    <SelectItem value="exp2">{t("passport.gaps.exp2")}</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-[11px] text-muted-foreground">{t("passport.gaps.fitNote")}</p>
              </div>
              <div className="flex items-center justify-between gap-3 rounded-md border px-3 py-2.5">
                <div>
                  <div className="text-sm font-medium">{t("passport.gaps.stopTailTitle")}</div>
                  <div className="text-[11px] text-muted-foreground">{t("passport.gaps.stopTailDesc")}</div>
                </div>
                <Switch
                  checked={config.stopOnTailFail}
                  onCheckedChange={(v) => upd({ stopOnTailFail: v })}
                  aria-label={t("passport.gaps.stopTailTitle")}
                />
              </div>
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Неопределённость ============================== */}
        <AccordionItem value="uncertainty">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.uncertainty")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <NumField
                label={t("passport.u.current")}
                value={config.uCurrentCommon_A}
                onChange={(v) => upd({ uCurrentCommon_A: v })}
                step="any"
                hint={t("passport.u.currentHint")}
              />
              <NumField
                label={t("passport.u.leak")}
                value={config.uLeakCommon_A}
                onChange={(v) => upd({ uLeakCommon_A: v })}
                step="any"
                hint={t("passport.u.leakHint")}
              />
              <NumField
                label={t("passport.u.clock")}
                value={config.uClockRel}
                onChange={(v) => upd({ uClockRel: v })}
                step="any"
                hint={t("passport.u.clockHint")}
              />
              <NumField
                label={t("passport.u.dv")}
                value={config.uDv_V}
                onChange={(v) => upd({ uDv_V: v })}
                step="any"
                hint={t("passport.u.dvHint")}
              />
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Служебные циклы ============================== */}
        <AccordionItem value="housekeeping">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.housekeeping")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="flex items-center justify-between gap-3 rounded-md border px-3 py-2.5">
                <div>
                  <div className="text-sm font-medium">Autozero</div>
                  <div className="text-[11px] text-muted-foreground">{t("passport.hk.autozeroNote")}</div>
                </div>
                <Switch checked={config.autozero} onCheckedChange={(v) => upd({ autozero: v })} aria-label="Autozero" />
              </div>
              <div className="flex items-center justify-between gap-3 rounded-md border px-3 py-2.5">
                <div>
                  <div className="text-sm font-medium">{t("passport.hk.outputFilter")}</div>
                  <div className="text-[11px] text-muted-foreground">:OUTP:FILT</div>
                </div>
                <Switch
                  checked={config.outputFilter}
                  onCheckedChange={(v) => upd({ outputFilter: v })}
                  aria-label={t("passport.hk.outputFilter")}
                />
              </div>
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* ============================== Шумовая модель SMU ============================== */}
        <AccordionItem value="noise">
          <AccordionTrigger className="text-sm font-semibold">{t("passport.sec.noise")}</AccordionTrigger>
          <AccordionContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <NumField
                label={t("passport.noise.ioffset")}
                value={config.uIOffset_A}
                onChange={(v) => upd({ uIOffset_A: v })}
                step="any"
                hint={t("passport.noise.ioffsetHint")}
              />
              <NumField
                label={t("passport.noise.igain")}
                value={config.uIGainRel}
                onChange={(v) => upd({ uIGainRel: v })}
                step="any"
              />
              <NumField
                label={t("passport.noise.sysOffset")}
                value={config.iOffset_A}
                onChange={(v) => upd({ iOffset_A: v })}
                step="any"
                hint={t("passport.noise.sysOffsetHint")}
              />
            </div>
          </AccordionContent>
        </AccordionItem>
      </Accordion>

      {/* ============================== Модель DUT ============================== */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("passport.dut.title")}</CardTitle>
          <CardDescription>{t("passport.dut.desc")}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-1.5">
            <Label className="text-xs">{t("passport.dut.preset")}</Label>
            <Select value={dutLabel} onValueChange={setDutLabel}>
              <SelectTrigger className="w-full" aria-label={t("passport.dut.presetAria")}>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {Object.entries(DUT_PRESETS).map(([key]) => (
                  <SelectItem key={key} value={key}>
                    {t(`dut.${key}.label`)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-md border p-3">
              <div className="text-muted-foreground">{t("passport.dut.c0")}</div>
              <div className="font-mono">{formatFarads(dut.c0_F)}</div>
            </div>
            <div className="rounded-md border p-3">
              <div className="text-muted-foreground">{t("passport.dut.g")}</div>
              <div className="font-mono">{formatEng(dut.g_S, "S")}</div>
            </div>
            {dut.kind === "mos_demo" && (
              <>
                <div className="rounded-md border p-3">
                  <div className="text-muted-foreground">C_ox / C_min</div>
                  <div className="font-mono">
                    {formatFarads(dut.cOx_F)} / {formatFarads(dut.cMin_F)}
                  </div>
                </div>
                <div className="rounded-md border p-3">
                  <div className="text-muted-foreground">{t("passport.dut.vfbWidth")}</div>
                  <div className="font-mono">
                    {formatEng(dut.vfb_V, "V")} / {formatEng(dut.width_V, "V")}
                  </div>
                </div>
              </>
            )}
            {dut.branches.length === 0 && (
              <div className="rounded-md border p-3">
                <div className="text-muted-foreground">{t("passport.dut.branches")}</div>
                <div className="font-mono">{t("passport.dut.branchesNone")}</div>
              </div>
            )}
          </div>
          {dut.branches.length > 0 && (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>{t("passport.dut.col.branch")}</TableHead>
                  <TableHead>{t("passport.dut.col.c")}</TableHead>
                  <TableHead>{t("passport.dut.col.tau")}</TableHead>
                  <TableHead>{t("passport.dut.col.r")}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {dut.branches.map((b, i) => (
                  <TableRow key={i}>
                    <TableCell className="text-xs">{i + 1}</TableCell>
                    <TableCell className="font-mono text-xs">{formatFarads(b.c_F)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatSeconds(b.tau_s)}</TableCell>
                    <TableCell className="font-mono text-xs">{formatEng(b.tau_s / b.c_F, "Ω")}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
          <p className="text-[11px] text-muted-foreground">
            {dut.kind === "mos_demo" ? t("passport.dut.mosNote") : t("passport.dut.linearNote")}
          </p>
        </CardContent>
      </Card>

      {/* ============================== Пресеты ============================== */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("passport.presets.title")}</CardTitle>
          <CardDescription>{t("passport.presets.desc")}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
          <Button
            variant="outline"
            onClick={() => {
              setConfig(DEFAULT_CONFIG);
              setDutLabel("demo_qscv");
              toast.success(t("passport.preset.protoBToast"));
            }}
          >
            <Settings2 className="h-4 w-4" />
            {t("passport.preset.protoB")}
          </Button>
          <Button
            variant="outline"
            onClick={() => {
              setConfig({
                ...DEFAULT_CONFIG,
                protocol: "kuhn_staircase",
                vStart_V: -2,
                vEnd_V: 2,
                vStep_V: 0.01,
                directions: ["forward", "reverse"],
                cycles: 1,
                speedMode: "manual",
                apertureMode: "nplc",
                // Апертура должна накрывать период ступени: NPLC 5 @ 50 Гц = 100 мс = T,
                // иначе C = |I/(ΔV/T)| завышается в T/T_ап раз (методика §3 — одиночное
                // измерение внутри ступени не делится на ΔV/dwell без проверки).
                nplc: 5,
                trigInterval_s: 0.1,
                trigCount: 1,
              });
              setDutLabel("demo_qscv");
              toast.success(t("passport.preset.protoAToast"));
            }}
          >
            {t("passport.preset.protoA")}
          </Button>
          <Button
            variant="outline"
            onClick={() => {
              setConfig({
                ...DEFAULT_CONFIG,
                vStart_V: -0.2,
                vEnd_V: 0.2,
                vStep_V: 0.01,
                trigCount: 60,
                trigInterval_s: 0.001,
                aperture_s: 0.0008,
                backgroundMode: "none",
              });
              setDutLabel("mos_demo");
              toast.success(t("passport.preset.mosToast"));
            }}
          >
            {t("passport.preset.mos")}
          </Button>
        </CardContent>
      </Card>

      {/* ============================== Сохранение ============================== */}
      <Card>
        <CardContent className="flex flex-col gap-3 pt-6 sm:flex-row sm:items-center sm:justify-between">
          <div className="text-xs text-muted-foreground">
            {t("passport.save.summary", {
              proto: protocolLabel(config.protocol, t),
              ap: formatSeconds(aperture.seconds),
              int: formatSeconds(config.trigInterval_s),
              comp: formatAmps(config.iCompliance_A),
            })}
          </div>
          <Button onClick={onSave} disabled={saving || busy !== null}>
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            {t("passport.save.button")}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
