"use client";
/**
 * Панель «Справка» — методика §2–3, §8–11, §14.
 * Термины, формулы, численный пример §8, энергия, кинетическая энергия носителей,
 * хвост/неопределённость, библиография и границы применимости.
 */
import { useMemo, useState } from "react";
import { AlertTriangle, BookOpen, Calculator, CheckCircle2, XCircle } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import { formatEng, formatJoules } from "@/lib/qscv/format";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { NumField, PanelHeader } from "./shared";

const Q_E = 1.602e-19; // Кл
const M_E = 9.109e-31; // кг

// ============================== §8: численный пример ==============================

function ExampleS8() {
  const { t } = useI18n();
  const [dv, setDv] = useState(0.01);
  const [width, setWidth] = useState(0.001);
  const [currentsText, setCurrentsText] = useState("5e-9\n3e-9\n1.5e-9\n0.4e-9\n1e-10");
  const [check, setCheck] = useState<null | boolean>(null);

  const currents = useMemo(
    () =>
      currentsText
        .split("\n")
        .map((l) => parseFloat(l.trim()))
        .filter((v) => Number.isFinite(v)),
    [currentsText],
  );

  const qObs = currents.reduce((s, i) => s + i * width, 0);
  const cSec = dv !== 0 ? qObs / dv : NaN;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <NumField label={t("ref.s8.dv")} value={dv} onChange={setDv} step="any" />
        <NumField label={t("ref.s8.w")} value={width} onChange={setWidth} step="any" />
      </div>
      <div className="space-y-1.5">
        <Label className="text-xs">{t("ref.s8.currents")}</Label>
        <Textarea
          rows={5}
          value={currentsText}
          onChange={(e) => {
            setCurrentsText(e.target.value);
            setCheck(null);
          }}
          className="font-mono text-xs"
          aria-label={t("ref.s8.currentsAria")}
        />
      </div>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <div className="rounded-md border p-3">
          <div className="text-[11px] text-muted-foreground">{t("ref.s8.qobs", { n: currents.length })}</div>
          <div className="font-mono text-sm">{formatEng(qObs, "C")}</div>
        </div>
        <div className="rounded-md border p-3">
          <div className="text-[11px] text-muted-foreground">C_sec = ΔQ/ΔV</div>
          <div className="font-mono text-sm">{formatEng(cSec, "F")}</div>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant="outline"
          onClick={() => {
            const qOk = Math.abs(qObs - 10e-12) <= 0.1e-12;
            const cOk = Math.abs(cSec - 1e-9) <= 0.01e-9;
            setCheck(qOk && cOk);
          }}
        >
          <Calculator className="h-4 w-4" />
          {t("ref.s8.check")}
        </Button>
        {check !== null &&
          (check ? (
            <Badge variant="outline" className="border-emerald-500/60 text-emerald-700 dark:text-emerald-400">
              <CheckCircle2 className="h-3.5 w-3.5" />
              {t("ref.s8.pass")}
            </Badge>
          ) : (
            <Badge variant="outline" className="border-red-500/60 text-red-600 dark:text-red-400">
              <XCircle className="h-3.5 w-3.5" />
              {t("ref.s8.fail")}
            </Badge>
          ))}
      </div>
      <div className="rounded-md bg-muted/50 p-3 text-sm">
        <p>{t("ref.s8.desc")}</p>
        <p className="mt-1 text-muted-foreground">{t("ref.s8.note")}</p>
      </div>
    </div>
  );
}

// ============================== §10: энергия ёмкости ==============================

function EnergyCalc() {
  const { t } = useI18n();
  const [cNf, setCnf] = useState(1);
  const [v1, setV1] = useState(0);
  const [v2, setV2] = useState(1);

  const c = cNf * 1e-9;
  const dU = 0.5 * c * (v2 * v2 - v1 * v1);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <NumField label={t("ref.s10.c")} value={cNf} onChange={setCnf} step="any" />
        <NumField label={t("ref.s10.v1")} value={v1} onChange={setV1} step="any" />
        <NumField label={t("ref.s10.v2")} value={v2} onChange={setV2} step="any" />
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant="outline"
          onClick={() => {
            setCnf(1);
            setV1(0);
            setV2(1);
          }}
        >
          {t("ref.s10.preset")}
        </Button>
      </div>
      <div className="rounded-md border p-3">
        <div className="text-[11px] text-muted-foreground">ΔU = ½·C·(V₂² − V₁²)</div>
        <div className="font-mono text-sm">{formatJoules(dU)}</div>
      </div>
      <ul className="list-disc space-y-1 pl-5 text-sm text-muted-foreground">
        <li>
          <span className="font-mono text-foreground">W_port = ∫ V·I dt</span> — {t("ref.s10.wport")}
        </li>
        <li>
          <span className="font-mono text-foreground">U = ½·C·V²</span> — {t("ref.s10.u")}
        </li>
        <li>
          <span className="font-mono text-foreground">ΔU = ∫ V dQ</span> — {t("ref.s10.du")}
        </li>
        <li>
          {t("ref.s10.balance")} <span className="font-mono text-foreground">W_port = ΔU + Q_heat,out</span> —{" "}
          {t("ref.s10.balanceNote")}
        </li>
        <li>{t("ref.s10.vi")}</li>
      </ul>
    </div>
  );
}

// ============================== §11: кинетическая энергия носителей ==============================

function DriftCalc() {
  const { t } = useI18n();
  const [iA, setIA] = useState(1e-9);
  const [nCm3, setNCm3] = useState(1e16);
  const [aCm2, setACm2] = useState(1e-4);
  const [lCm, setLCm] = useState(1e-4);
  const [mStar, setMStar] = useState(1);

  const nM3 = nCm3 * 1e6;
  const aM2 = aCm2 * 1e-4;
  const lM = lCm * 1e-2;
  const mKg = mStar * M_E;

  const vd = nM3 > 0 && aM2 > 0 ? iA / (nM3 * Q_E * aM2) : NaN;
  const eDrift = 0.5 * mKg * vd * vd;
  const nCarriers = nCm3 * aCm2 * lCm;
  const eTotal = 0.5 * nCarriers * mKg * vd * vd;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <NumField label={t("ref.s11.i")} value={iA} onChange={setIA} step="any" />
        <NumField label={t("ref.s11.n")} value={nCm3} onChange={setNCm3} step="any" hint={t("ref.s11.nHint")} />
        <NumField label={t("ref.s11.a")} value={aCm2} onChange={setACm2} step="any" hint={t("ref.s11.aHint")} />
        <NumField label={t("ref.s11.l")} value={lCm} onChange={setLCm} step="any" hint={t("ref.s11.lHint")} />
        <NumField label="m*/m_e" value={mStar} onChange={setMStar} step="any" hint={t("ref.s11.mHint")} />
      </div>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-md border p-3">
          <div className="text-[11px] text-muted-foreground">v_d = I/(n·q·A)</div>
          <div className="font-mono text-sm">{formatEng(vd, "m/s")}</div>
        </div>
        <div className="rounded-md border p-3">
          <div className="text-[11px] text-muted-foreground">E_drift = ½·m*·v_d²</div>
          <div className="font-mono text-sm">
            {formatJoules(eDrift)} ({formatEng(eDrift / Q_E, "eV")})
          </div>
        </div>
        <div className="rounded-md border p-3">
          <div className="text-[11px] text-muted-foreground">{t("ref.s11.carriers")}</div>
          <div className="font-mono text-sm">{Number.isFinite(nCarriers) ? nCarriers.toExponential(3) : "—"}</div>
        </div>
        <div className="rounded-md border p-3">
          <div className="text-[11px] text-muted-foreground">E_total = ½·n·A·L·m*·v_d²</div>
          <div className="font-mono text-sm">{formatJoules(eTotal)}</div>
        </div>
      </div>
      <p className="text-[11px] text-muted-foreground">{t("ref.s11.constants")}</p>
      <Alert variant="destructive">
        <AlertTriangle />
        <AlertTitle>{t("ref.s11.limitTitle")}</AlertTitle>
        <AlertDescription>{t("ref.s11.limitBody")}</AlertDescription>
      </Alert>
    </div>
  );
}

// ============================== Основная панель ==============================

// Титулы источников — цитаты, не переводятся (§14); глоссы — ключами словаря
const BIBLIOGRAPHY: { text: string; ref?: string; refKey?: string; noteKey?: string }[] = [
  {
    text: "F. E. Terman. An investigation of surface states at a silicon/silicon oxide interface employing metal-oxide-silicon diodes. Solid-State Electronics, 5 (1962).",
    ref: "DOI: 10.1016/0038-1101(62)90111-9",
  },
  {
    text: "C. N. Berglund. Surface states at steam-grown silicon–silicon dioxide interfaces. IEEE Transactions on Electron Devices, ED-13 (1966) 701–705.",
    ref: "DOI: 10.1109/T-ED.1966.15827",
  },
  {
    text: "M. Kuhn. A quasi-static technique for MOS C–V and surface state measurements. Solid-State Electronics, 13 (1970) 873–885.",
    ref: "DOI: 10.1016/0038-1101(70)90073-0",
  },
  {
    text: "M. Kuhn, E. H. Nicollian. Fundamental limitations in the use of the quasi-static technique for MOS C–V measurements. J. Electrochem. Soc., 118 (1971).",
    ref: "DOI: 10.1149/1.2408053",
  },
  {
    text: "J. Schmitz et al. Leakage current correction in quasi-static C–V measurements. ICMTS 2004.",
    refKey: "ref.bib.icmts",
  },
  {
    text: "Keysight. B2900B/BL Series Precision Source/Measure Unit — Programming Guide.",
    ref: "keysight.com",
  },
  {
    text: "Keysight. B2900B/BL Series Precision Source/Measure Unit — SCPI Command Reference.",
    ref: "keysight.com",
  },
  {
    text: "Keysight. B2900B/BL Series Precision Source/Measure Unit — User's Guide.",
    ref: "keysight.com",
  },
  {
    text: "Keysight. Quasi-Static C–V Measurement (Application Note 5992-0436).",
    ref: "keysight.com",
  },
  {
    text: "OpenStax. University Physics Vol. 2, §9.1",
    ref: "openstax.org",
    noteKey: "ref.bib.openstax",
  },
];

// Пары «ключ словаря электрической величины» — «ключ словаря механической аналогии»
const MECHANICAL_ANALOGY: [string, string][] = [
  ["ref.s2.el.q", "ref.s2.mech.q"],
  ["ref.s2.el.i", "ref.s2.mech.i"],
  ["ref.s2.el.v", "ref.s2.mech.v"],
  ["ref.s2.el.c", "ref.s2.mech.c"],
  ["ref.s2.el.ic", "ref.s2.mech.ic"],
  ["ref.s2.el.p", "ref.s2.mech.p"],
  ["ref.s2.el.w", "ref.s2.mech.w"],
];

export default function ReferencePanel() {
  const { t } = useI18n();
  return (
    <div className="space-y-4">
      <PanelHeader title={t("ref.title")} subtitle={t("ref.subtitle")} />

      <Accordion type="multiple" defaultValue={["s2", "s3"]} className="rounded-xl border bg-card px-6">
        <AccordionItem value="s2">
          <AccordionTrigger className="text-sm font-semibold">{t("ref.s2.title")}</AccordionTrigger>
          <AccordionContent>
            <div className="space-y-3">
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <div className="rounded-md bg-muted/50 p-3 font-mono text-sm">I = dQ/dt [A = C/s]</div>
                <div className="rounded-md bg-muted/50 p-3 font-mono text-sm">V = dW/dQ [V = J/C]</div>
                <div className="rounded-md bg-muted/50 p-3 font-mono text-sm">P(t) = V·I</div>
                <div className="rounded-md bg-muted/50 p-3 font-mono text-sm">W_port = ∫ V·I dt</div>
              </div>
              <div>
                <div className="mb-2 text-xs font-semibold">{t("ref.s2.mechTitle")}</div>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t("ref.s2.head.el")}</TableHead>
                      <TableHead>{t("ref.s2.head.mech")}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {MECHANICAL_ANALOGY.map(([el, mech]) => (
                      <TableRow key={el}>
                        <TableCell className="text-xs">{t(el)}</TableCell>
                        <TableCell className="text-xs text-muted-foreground">{t(mech)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
              <p className="text-[11px] text-muted-foreground">{t("ref.s2.note")}</p>
            </div>
          </AccordionContent>
        </AccordionItem>

        <AccordionItem value="s3">
          <AccordionTrigger className="text-sm font-semibold">{t("ref.s3.title")}</AccordionTrigger>
          <AccordionContent>
            <div className="space-y-3 text-sm">
              <div className="rounded-md bg-muted/50 p-3 font-mono">C_qs(V) = dQ_eq/dV</div>
              <p>{t("ref.s3.cqs")}</p>
              <div className="rounded-md bg-muted/50 p-3 font-mono">{t("ref.s3.kuhn")}</div>
              <p>{t("ref.s3.kuhnNote")}</p>
              <div className="rounded-md bg-muted/50 p-3 font-mono">{t("ref.s3.sweep")}</div>
              <p>{t("ref.s3.sweepNote")}</p>
              <Alert>
                <AlertTriangle />
                <AlertDescription>{t("ref.s3.alert")}</AlertDescription>
              </Alert>
            </div>
          </AccordionContent>
        </AccordionItem>

        <AccordionItem value="s8">
          <AccordionTrigger className="text-sm font-semibold">{t("ref.s8.title")}</AccordionTrigger>
          <AccordionContent>
            <ExampleS8 />
          </AccordionContent>
        </AccordionItem>

        <AccordionItem value="s10">
          <AccordionTrigger className="text-sm font-semibold">{t("ref.s10.title")}</AccordionTrigger>
          <AccordionContent>
            <EnergyCalc />
          </AccordionContent>
        </AccordionItem>

        <AccordionItem value="s11">
          <AccordionTrigger className="text-sm font-semibold">{t("ref.s11.title")}</AccordionTrigger>
          <AccordionContent>
            <DriftCalc />
          </AccordionContent>
        </AccordionItem>

        <AccordionItem value="s912">
          <AccordionTrigger className="text-sm font-semibold">{t("ref.s912.title")}</AccordionTrigger>
          <AccordionContent>
            <div className="space-y-3 text-sm">
              <p className="font-medium">{t("ref.s9.tailTitle")}</p>
              <div className="rounded-md bg-muted/50 p-3 font-mono text-sm">|B| + k·u(B) ≤ I_lim,&nbsp;&nbsp; |S| + k·u(S) ≤ S_lim</div>
              <p className="text-muted-foreground">{t("ref.s9.tailNote")}</p>
              <p className="font-medium">{t("ref.s12.title")}</p>
              <div className="rounded-md bg-muted/50 p-3 font-mono text-sm">
                u²(Q_obs) ≈ Σ [w_j²·u²(I_j−L_j) + (I_j−L_j)²·u²(w_j)]
              </div>
              <p className="text-muted-foreground">{t("ref.s12.note")}</p>
            </div>
          </AccordionContent>
        </AccordionItem>

        <AccordionItem value="s14">
          <AccordionTrigger className="text-sm font-semibold">{t("ref.s14.title")}</AccordionTrigger>
          <AccordionContent>
            <ol className="list-decimal space-y-2 pl-5 text-sm">
              {BIBLIOGRAPHY.map((b, i) => (
                <li key={i}>
                  {b.text}
                  {b.noteKey ? ` ${t(b.noteKey)}` : ""}{" "}
                  <span className="font-mono text-xs text-muted-foreground">[{b.refKey ? t(b.refKey) : b.ref}]</span>
                </li>
              ))}
            </ol>
          </AccordionContent>
        </AccordionItem>
      </Accordion>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("ref.limits.title")}</CardTitle>
          <CardDescription>{t("ref.limits.subtitle")}</CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="list-disc space-y-2 pl-5 text-sm text-muted-foreground">
            <li>{t("ref.limits.item1")}</li>
            <li>{t("ref.limits.item2")}</li>
            <li>{t("ref.limits.item3")}</li>
          </ul>
          <div className="mt-3 flex items-center gap-2 text-[11px] text-muted-foreground">
            <BookOpen className="h-3.5 w-3.5" />
            {t("ref.limits.doc")}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
