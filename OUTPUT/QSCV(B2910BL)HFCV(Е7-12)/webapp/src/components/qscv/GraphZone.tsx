"use client";
/**
 * ЗАКРЕПЛЁННАЯ ВЕРХНЯЯ ЗОНА ВОРКБЕНЧА — график НАД настройками (sticky):
 * Live-кривая видна одновременно с изменением параметров и прокруткой панелей
 * (схема Quick I/V / KickStart: ResultsPanel над MeasurementPanel). Три вкладки:
 *  - «C–V» — секущая C–V текущего прогона (Live-график);
 *  - «QS+HF» — совместные кривые QS + ВЧ (Е7-12, 1 МГц) и Gp(V);
 *  - «3D C_p(V,f)» — модельная поверхность послойного APD с красным
 *    срезом 1 МГц (порт inbox/APD_LAYER: apd_layer_model.py — формулы и
 *    параметры по умолчанию из источника, см. lib/qscv/apdModel.ts).
 * Подписи — мультиязычные (useI18n, словари src/lib/i18n).
 */
import { useMemo, useState } from "react";
import { Activity, Box, RotateCcw, Radio } from "lucide-react";
import { useTheme } from "next-themes";
import { useQscvStore } from "@/lib/store";
import { useI18n } from "@/lib/i18n";
import {
  DEFAULT_APD_CONFIG,
  apdDeltaZones,
  apdSuitabilityTable,
  computeApdModel,
  type ApdConfig,
} from "@/lib/qscv/apdModel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { NumField } from "./shared";
import CvChart from "./CvChart";
import HfCombinedChart from "./HfCombinedChart";
import Surface3D from "./Surface3D";
import { cn } from "@/lib/utils";

// ============================== 3D-панель APD ==============================

function ApdSurfaceTab() {
  const { resolvedTheme } = useTheme();
  const { t, f } = useI18n();
  const dark = resolvedTheme === "dark";
  const [cfg, setCfg] = useState<ApdConfig>(DEFAULT_APD_CONFIG);
  const model = useMemo(() => computeApdModel(cfg), [cfg]);
  const table = useMemo(() => apdSuitabilityTable(model), [model]);
  const zones = useMemo(() => apdDeltaZones(model), [model]);

  const setLayer = (i: number, patch: Partial<ApdConfig["layers"][number]>) => {
    setCfg((c) => ({
      ...c,
      layers: c.layers.map((L, k) => (k === i ? { ...L, ...patch } : L)),
    }));
  };

  const fMeasLg = Math.log10(cfg.f_meas);
  const fHz = f.eng(cfg.f_meas, "Hz");

  return (
    <div className="flex h-full min-h-[480px] flex-col gap-2">
      <div className="text-[11px] leading-snug text-muted-foreground">{t("apd.intro", { f: fHz })}</div>
      <div className="flex min-h-0 flex-[3] flex-col">
        <Surface3D
          xs={model.surface.V}
          ys={model.surface.lgF}
          z={model.surface.lgCp_pF}
          sliceJ={model.surface.sliceJ}
          sliceLabel={t("apd.slice", { f: fHz })}
          xLabel={t("apd.axis.x")}
          yLabel={t("apd.axis.y")}
          zLabel={t("apd.axis.z")}
          xTick={20}
          yTick={1}
          zTick={0.2}
          dark={dark}
        />
      </div>
      <div className="flex min-h-0 flex-[2] flex-wrap gap-3 overflow-y-auto">
        {/* Параметры модели */}
        <div className="min-w-64 flex-1 rounded-md border p-3">
          <div className="mb-2 flex items-center justify-between gap-2">
            <div className="text-xs font-semibold">{t("apd.modelParams")}</div>
            <Button
              variant="outline"
              size="sm"
              className="h-7 px-2 text-[11px]"
              onClick={() => setCfg(DEFAULT_APD_CONFIG)}
              aria-label={t("apd.resetAria")}
              title={t("apd.resetTitle")}
            >
              <RotateCcw className="h-3.5 w-3.5" /> {t("apd.reset")}
            </Button>
          </div>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{t("apd.col.layer")}</TableHead>
                <TableHead className="text-right">{t("apd.col.N")}</TableHead>
                <TableHead className="text-right">{t("apd.col.d")}</TableHead>
                <TableHead className="text-right">{t("apd.col.mu")}</TableHead>
                <TableHead className="text-right">{t("apd.col.rho")}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {cfg.layers.map((L, i) => (
                <TableRow key={i}>
                  <TableCell className="text-xs">{L.name}</TableCell>
                  <TableCell className="text-right">
                    <input
                      className="w-20 rounded border bg-transparent px-1 py-0.5 text-right font-mono text-xs"
                      value={L.N.toExponential(1)}
                      onChange={(e) => {
                        const v = parseFloat(e.target.value);
                        if (Number.isFinite(v) && v > 0) setLayer(i, { N: v });
                      }}
                      aria-label={t("apd.aria.N", { n: i + 1 })}
                    />
                  </TableCell>
                  <TableCell className="text-right">
                    <input
                      className="w-16 rounded border bg-transparent px-1 py-0.5 text-right font-mono text-xs"
                      value={(L.d * 1e4).toFixed(1)}
                      onChange={(e) => {
                        const v = parseFloat(e.target.value);
                        if (Number.isFinite(v) && v > 0) setLayer(i, { d: v * 1e-4 });
                      }}
                      aria-label={t("apd.aria.d", { n: i + 1 })}
                    />
                  </TableCell>
                  <TableCell className="text-right">
                    <input
                      className="w-16 rounded border bg-transparent px-1 py-0.5 text-right font-mono text-xs"
                      value={String(L.mu)}
                      onChange={(e) => {
                        const v = parseFloat(e.target.value);
                        if (Number.isFinite(v) && v > 0) setLayer(i, { mu: v });
                      }}
                      aria-label={t("apd.aria.mu", { n: i + 1 })}
                    />
                  </TableCell>
                  <TableCell className="text-right font-mono text-xs text-muted-foreground">
                    {model.rho_ohm_cm[i] < 0.01
                      ? model.rho_ohm_cm[i].toExponential(2)
                      : model.rho_ohm_cm[i].toFixed(3)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <div className="mt-2 grid grid-cols-2 gap-2 md:grid-cols-4">
            <NumField
              label={t("apd.area")}
              value={cfg.area_cm2}
              onChange={(v) => setCfg((c) => ({ ...c, area_cm2: v > 0 ? v : c.area_cm2 }))}
            />
            <NumField
              label="εr"
              value={cfg.eps_r}
              onChange={(v) => setCfg((c) => ({ ...c, eps_r: v > 0 ? v : c.eps_r }))}
            />
            <NumField
              label={t("apd.vbi")}
              value={cfg.Vbi}
              onChange={(v) => setCfg((c) => ({ ...c, Vbi: v }))}
            />
            <NumField
              label={t("apd.fslice")}
              value={cfg.f_meas}
              onChange={(v) => setCfg((c) => ({ ...c, f_meas: v > 0 ? v : c.f_meas }))}
              hint={t("apd.fsliceHint", { v: fMeasLg.toFixed(2) })}
            />
          </div>
        </div>
        {/* Карта пригодности 1 МГц */}
        <div className="min-w-72 flex-1 rounded-md border p-3">
          <div className="mb-2 text-xs font-semibold">{t("apd.suitability", { f: fHz })}</div>
          <div className="qscv-scroll max-h-56 overflow-y-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="text-right">{t("apd.col.v")}</TableHead>
                  <TableHead className="text-right">{t("apd.col.w")}</TableHead>
                  <TableHead className="text-right">{t("apd.col.cdep")}</TableHead>
                  <TableHead className="text-right">{t("apd.col.cp")}</TableHead>
                  <TableHead className="text-right">{t("apd.col.delta")}</TableHead>
                  <TableHead className="text-right">{t("apd.col.wtau")}</TableHead>
                  <TableHead>{t("apd.col.verdict")}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {table.map((r) => (
                  <TableRow key={r.v}>
                    <TableCell className="text-right font-mono text-xs">{r.v.toFixed(1)}</TableCell>
                    <TableCell className="text-right font-mono text-xs">{r.w_um.toFixed(2)}</TableCell>
                    <TableCell className="text-right font-mono text-xs">{r.cdep_pF.toFixed(3)}</TableCell>
                    <TableCell className="text-right font-mono text-xs">{r.cp_pF.toFixed(3)}</TableCell>
                    <TableCell className="text-right font-mono text-xs">{r.delta_pct.toFixed(2)}</TableCell>
                    <TableCell className="text-right font-mono text-xs">{r.wtau.toFixed(3)}</TableCell>
                    <TableCell>
                      <Badge
                        variant="outline"
                        className={cn(
                          "font-mono text-[10px]",
                          r.verdict === "ok"
                            ? "border-emerald-500/60 text-emerald-700 dark:text-emerald-400"
                            : r.verdict === "borderline"
                              ? "border-amber-500/60 text-amber-700 dark:text-amber-400"
                              : "border-red-500/60 text-red-600 dark:text-red-400",
                        )}
                      >
                        {t(`apd.verdict.${r.verdict}`)}
                      </Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          <p className="mt-1 text-[11px] leading-snug text-muted-foreground">
            {t("apd.deltaNote", {
              f: fHz,
              bad: zones.bad
                ? t("apd.zone.bad", { a: zones.bad[0].toFixed(1), b: zones.bad[1].toFixed(1) })
                : t("apd.zone.badNone"),
              mid: zones.mid
                ? t("apd.zone.mid", { a: zones.mid[0].toFixed(1), b: zones.mid[1].toFixed(1) })
                : t("apd.zone.midNone"),
            })}
          </p>
        </div>
      </div>
    </div>
  );
}

// ============================== Зона графиков ==============================

export default function GraphZone() {
  const { t } = useI18n();
  const runs = useQscvStore((s) => s.runs);
  const hfEnabled = useQscvStore((s) => s.hfEnabled);
  const busy = useQscvStore((s) => s.busy);

  return (
    <div className="flex h-full min-h-0 flex-col">
      <Tabs defaultValue="cv" className="flex h-full min-h-0 flex-col gap-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <TabsList>
            <TabsTrigger value="cv">
              <Activity className="h-3.5 w-3.5" /> {t("graph.tab.cv")}
              {busy === "run" ? t("graph.runningSuffix") : ""}
            </TabsTrigger>
            <TabsTrigger value="hf">
              <Radio className="h-3.5 w-3.5" /> {t("graph.tab.hf")}
            </TabsTrigger>
            <TabsTrigger value="apd">
              <Box className="h-3.5 w-3.5" /> {t("graph.tab.apd")}
            </TabsTrigger>
          </TabsList>
          <div className="text-[11px] text-muted-foreground">
            {runs.length > 0 ? t("graph.status.runs", { n: runs.length }) : t("graph.status.empty")}
            {hfEnabled ? t("graph.status.hf") : ""}
          </div>
        </div>
        <TabsContent value="cv" className="min-h-0 flex-1">
          <div className="qscv-scroll h-full min-h-0 overflow-y-auto">
            <div className="h-full min-h-[320px]">
              <CvChart />
            </div>
          </div>
        </TabsContent>
        <TabsContent value="hf" className="min-h-0 flex-1">
          <div className="qscv-scroll h-full min-h-0 overflow-y-auto">
            <div className="h-full min-h-[420px]">
              <HfCombinedChart />
            </div>
          </div>
        </TabsContent>
        <TabsContent value="apd" className="min-h-0 flex-1">
          <div className="qscv-scroll h-full min-h-0 overflow-y-auto">
            <ApdSurfaceTab />
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
