"use client";
/**
 * Панель «Оборудование» — методика §4.
 * Паспорт прибора (InstrumentPassport), таблица подключения B2910BL ↔ DUT,
 * чек-лист подготовки, предупреждения безопасности, команды проверки.
 */
import { useMemo, useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, Check, Copy, Loader2, Save, ShieldAlert } from "lucide-react";
import { useQscvStore } from "@/lib/store";
import { api } from "@/lib/qscv/api-client";
import type { InstrumentPassport } from "@/lib/qscv/types";
import { useI18n } from "@/lib/i18n";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Checkbox } from "@/components/ui/checkbox";
import { Separator } from "@/components/ui/separator";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { copyToClipboard, PanelHeader } from "./shared";

// Подписи колонки DUT — ключи словаря equip.wiring.* (мультиязычные)
const WIRING_ROWS: { b2910: string; dutKey: string }[] = [
  { b2910: "Force HI", dutKey: "equip.wiring.gate" },
  { b2910: "Sense HI", dutKey: "equip.wiring.gate4w" },
  { b2910: "Force LO", dutKey: "equip.wiring.substrate" },
  { b2910: "Sense LO", dutKey: "equip.wiring.substrate4w" },
  { b2910: "Guard", dutKey: "equip.wiring.guard" },
];

// Пункты чек-листа §4: id — состояние отметок, textKey — подпись в словаре
const CHECKLIST: { id: string; textKey: string }[] = [
  { id: "passport", textKey: "equip.checklist.passport" },
  { id: "warmup", textKey: "equip.checklist.warmup" },
  { id: "cables", textKey: "equip.checklist.cables" },
  { id: "dut-conditions", textKey: "equip.checklist.dut" },
  { id: "four-wire", textKey: "equip.checklist.fourWire" },
  { id: "discharge", textKey: "equip.checklist.discharge" },
];

// Комментарии к командам — ключи словаря equip.commands.*
const CHECK_COMMANDS: { cmd: string; commentKey: string }[] = [
  { cmd: "*IDN?", commentKey: "equip.commands.idn" },
  { cmd: "*TST?", commentKey: "equip.commands.tst" },
  { cmd: "*CAL?", commentKey: "equip.commands.cal" },
  { cmd: ":SENS:REM ON", commentKey: "equip.commands.rem" },
];

export default function EquipmentPanel() {
  const instrument = useQscvStore((s) => s.instrument);
  const setInstrument = useQscvStore((s) => s.setInstrument);
  const busy = useQscvStore((s) => s.busy);
  const { t } = useI18n();
  const [saving, setSaving] = useState(false);
  const [checked, setChecked] = useState<Record<string, boolean>>({});

  const checkedCount = useMemo(() => CHECKLIST.filter((c) => checked[c.id]).length, [checked]);

  const upd = (patch: Partial<InstrumentPassport>) => setInstrument({ ...instrument, ...patch });

  const onSave = async () => {
    setSaving(true);
    try {
      await api.saveInstrument(instrument);
      toast.success(t("equip.saved"));
    } catch (e) {
      toast.error(t("equip.saveError", { error: (e as Error).message }));
    } finally {
      setSaving(false);
    }
  };

  const saveDisabled = saving || busy !== null;

  return (
    <div className="space-y-4">
      <PanelHeader title={t("equip.title")} subtitle={t("equip.subtitle")} />

      {/* Предупреждение безопасности §4 */}
      <Alert variant="destructive">
        <ShieldAlert />
        <AlertTitle>{t("equip.safety.title")}</AlertTitle>
        <AlertDescription>{t("equip.safety.body")}</AlertDescription>
      </Alert>

      {/* Паспорт прибора */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("equip.passport.title")}</CardTitle>
          <CardDescription>{t("equip.passport.desc")}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div className="space-y-1.5">
              <Label className="text-xs" htmlFor="eq-model">{t("equip.passport.model")}</Label>
              <Input id="eq-model" value={instrument.model} onChange={(e) => upd({ model: e.target.value })} />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs" htmlFor="eq-serial">{t("equip.passport.serial")}</Label>
              <Input
                id="eq-serial"
                placeholder="MY12345678"
                value={instrument.serialNumber}
                onChange={(e) => upd({ serialNumber: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs" htmlFor="eq-fw">{t("equip.passport.firmware")}</Label>
              <Input
                id="eq-fw"
                placeholder={t("equip.passport.fwPlaceholder")}
                value={instrument.firmware}
                onChange={(e) => upd({ firmware: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs" htmlFor="eq-cal">{t("equip.passport.calDate")}</Label>
              <Input
                id="eq-cal"
                type="date"
                value={instrument.calibrationDate}
                onChange={(e) => upd({ calibrationDate: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs" htmlFor="eq-temp">{t("equip.passport.temperature")}</Label>
              <Input
                id="eq-temp"
                type="number"
                step="0.1"
                value={instrument.temperatureC ?? ""}
                onChange={(e) => {
                  const v = parseFloat(e.target.value);
                  upd({ temperatureC: Number.isFinite(v) ? v : null });
                }}
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs" htmlFor="eq-warmup">{t("equip.passport.warmup")}</Label>
              <Input
                id="eq-warmup"
                type="number"
                step="1"
                min={0}
                value={instrument.warmupMinutes}
                onChange={(e) => {
                  const v = parseFloat(e.target.value);
                  if (Number.isFinite(v)) upd({ warmupMinutes: v });
                }}
              />
              <p className="text-[11px] leading-snug text-muted-foreground">{t("equip.passport.warmupHint")}</p>
            </div>
          </div>

          <Separator />

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="flex items-center justify-between gap-3 rounded-md border px-3 py-2.5">
              <div>
                <div className="text-sm font-medium">{t("equip.selftest.title")}</div>
                <div className="text-[11px] text-muted-foreground">{t("equip.selftest.subtitle")}</div>
              </div>
              <Switch
                checked={instrument.selfTestDone}
                onCheckedChange={(v) => upd({ selfTestDone: v })}
                aria-label={t("equip.selftest.aria")}
              />
            </div>
            <div className="flex items-center justify-between gap-3 rounded-md border px-3 py-2.5">
              <div>
                <div className="text-sm font-medium">{t("equip.selfcal.title")}</div>
                <div className="text-[11px] text-muted-foreground">{t("equip.selfcal.subtitle")}</div>
              </div>
              <Switch
                checked={instrument.selfCalDone}
                onCheckedChange={(v) => upd({ selfCalDone: v })}
                aria-label={t("equip.selfcal.aria")}
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">{t("equip.wiring.label")}</Label>
              <Select value={instrument.wiring} onValueChange={(v) => upd({ wiring: v as "2w" | "4w" })}>
                <SelectTrigger className="w-full" aria-label={t("equip.wiring.label")}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="4w">{t("equip.wiring.4w")}</SelectItem>
                  <SelectItem value="2w">{t("equip.wiring.2w")}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="space-y-1.5">
            <Label className="text-xs" htmlFor="eq-notes">{t("equip.notes.label")}</Label>
            <Textarea
              id="eq-notes"
              rows={2}
              placeholder={t("equip.notes.placeholder")}
              value={instrument.notes}
              onChange={(e) => upd({ notes: e.target.value })}
            />
          </div>

          <div className="flex justify-end">
            <Button onClick={onSave} disabled={saveDisabled}>
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
              {t("equip.save")}
            </Button>
          </div>
          <p className="text-[11px] text-muted-foreground">{t("equip.selfcalNote")}</p>
        </CardContent>
      </Card>

      {/* Подключение */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("equip.wiringCard.title")}</CardTitle>
          <CardDescription>{t("equip.wiringCard.desc")}</CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-1/3">B2910BL</TableHead>
                <TableHead>DUT (MOS)</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {WIRING_ROWS.map((r) => (
                <TableRow key={r.b2910}>
                  <TableCell className="font-mono text-xs">{r.b2910}</TableCell>
                  <TableCell className="text-xs">
                    {t(r.dutKey)}
                    {r.b2910 === "Guard" && (
                      <Badge variant="outline" className="ml-2 border-red-500/60 text-[10px] text-red-600 dark:text-red-400">
                        {t("equip.wiring.guardBadge")}
                      </Badge>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* Чек-лист §4 */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("equip.checklist.title")}</CardTitle>
          <CardDescription>
            {t("equip.checklist.desc", { done: checkedCount, total: CHECKLIST.length })}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-2">
          {CHECKLIST.map((c) => (
            <label
              key={c.id}
              className="flex cursor-pointer items-start gap-3 rounded-md border px-3 py-2.5 text-sm transition-colors hover:bg-accent/50"
            >
              <Checkbox
                checked={!!checked[c.id]}
                onCheckedChange={(v) => setChecked((prev) => ({ ...prev, [c.id]: v === true }))}
                className="mt-0.5"
              />
              <span className={checked[c.id] ? "text-muted-foreground line-through" : ""}>{t(c.textKey)}</span>
            </label>
          ))}
        </CardContent>
      </Card>

      {/* Команды проверки */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("equip.commands.title")}</CardTitle>
          <CardDescription>{t("equip.commands.desc")}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2">
          {CHECK_COMMANDS.map((c) => (
            <div
              key={c.cmd}
              className="flex flex-col gap-2 rounded-md border px-3 py-2 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0">
                <code className="block break-all font-mono text-xs font-semibold">{c.cmd}</code>
                <p className="mt-0.5 text-[11px] text-muted-foreground">{t(c.commentKey)}</p>
              </div>
              <Button
                variant="outline"
                size="sm"
                className="shrink-0"
                onClick={async () => {
                  const ok = await copyToClipboard(c.cmd);
                  if (ok) toast.success(t("equip.commands.copied", { cmd: c.cmd }));
                  else toast.error(t("equip.commands.copyError"));
                }}
              >
                <Copy className="h-3.5 w-3.5" />
                {t("equip.commands.copy")}
              </Button>
            </div>
          ))}
          <Alert>
            <AlertTriangle />
            <AlertDescription>{t("equip.commands.alert")}</AlertDescription>
          </Alert>
          {instrument.selfCalDone && (
            <div className="flex items-center gap-2 text-xs text-emerald-700 dark:text-emerald-400">
              <Check className="h-3.5 w-3.5" />
              {instrument.warmupMinutes >= 60 ? t("equip.selfcalDone.ok") : t("equip.selfcalDone.short")}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
