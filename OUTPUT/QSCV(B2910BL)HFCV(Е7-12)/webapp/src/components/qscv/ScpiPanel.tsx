"use client";
/**
 * Панель «SCPI-скрипт» — генерация проверенной последовательности команд
 * для B2910BL (quasi_static_cv_B2910BL.md, B2900B/BL Programming Guide).
 */
import { useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, Copy, Download, Loader2, TerminalSquare, Wand2 } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import { useQscvStore } from "@/lib/store";
import { api } from "@/lib/qscv/api-client";
import type { Direction, Protocol, ScpiResult } from "@/lib/qscv/types";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PanelHeader, copyToClipboard, downloadText, protocolLabel, ScrollBox } from "./shared";

export default function ScpiPanel() {
  const { t } = useI18n();
  const config = useQscvStore((s) => s.config);
  const e712 = useQscvStore((s) => s.e712);
  const hfEnabled = useQscvStore((s) => s.hfEnabled);
  const [protocol, setProtocol] = useState<Protocol>(config.protocol);
  const [direction, setDirection] = useState<Direction>("forward");
  const [includeReverse, setIncludeReverse] = useState(true);
  const [result, setResult] = useState<ScpiResult | null>(null);
  const [generating, setGenerating] = useState(false);

  const onGenerate = async () => {
    setGenerating(true);
    try {
      const res = await api.scpi({ config, protocol, direction, includeReverse, e712: hfEnabled ? e712 : null });
      setResult(res);
      toast.success(t("scpi.generated", { n: res.commands.length }));
    } catch (e) {
      toast.error(t("scpi.genError", { error: (e as Error).message }));
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-4">
      <PanelHeader title={t("scpi.title")} subtitle={t("scpi.subtitle")} />

      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("scpi.paramsTitle")}</CardTitle>
          <CardDescription>{t("scpi.paramsDesc")}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label className="text-xs">{t("scpi.protocol")}</Label>
              <Select value={protocol} onValueChange={(v) => setProtocol(v as Protocol)}>
                <SelectTrigger className="w-full" aria-label={t("scpi.protocol")}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="kuhn_staircase">{protocolLabel("kuhn_staircase", t)}</SelectItem>
                  <SelectItem value="aperture_charge">{protocolLabel("aperture_charge", t)}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">{t("scpi.direction")}</Label>
              <Select value={direction} onValueChange={(v) => setDirection(v as Direction)}>
                <SelectTrigger className="w-full" aria-label={t("scpi.directionAria")}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="forward">{t("scpi.dir.forward")}</SelectItem>
                  <SelectItem value="reverse">{t("scpi.dir.reverse")}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-center justify-between gap-3 rounded-md border px-3 py-2.5">
              <div>
                <div className="text-sm font-medium">{t("scpi.bothSweeps")}</div>
                <div className="text-[11px] text-muted-foreground">{t("scpi.bothSweepsHint")}</div>
              </div>
              <Switch checked={includeReverse} onCheckedChange={setIncludeReverse} aria-label={t("scpi.reverseAria")} />
            </div>
          </div>
          <Button onClick={onGenerate} disabled={generating}>
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />}
            {t("scpi.generate")}
          </Button>
        </CardContent>
      </Card>

      {result && (
        <>
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <CardTitle className="text-sm">{t("scpi.scriptTitle")}</CardTitle>
                  <CardDescription>{t("scpi.scriptDesc")}</CardDescription>
                </div>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={async () => {
                      const ok = await copyToClipboard(result.script);
                      if (ok) toast.success(t("scpi.copied"));
                      else toast.error(t("scpi.copyFail"));
                    }}
                  >
                    <Copy className="h-3.5 w-3.5" />
                    {t("scpi.copy")}
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      downloadText(result.script, `qscv_${protocol}_${direction}.scpi`, "text/plain");
                      toast.success(t("scpi.saved"));
                    }}
                  >
                    <Download className="h-3.5 w-3.5" />
                    {t("scpi.download")}
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <ScrollBox className="max-h-[600px]">
                <pre className="p-3 font-mono text-xs leading-relaxed whitespace-pre">{result.script}</pre>
              </ScrollBox>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm">{t("scpi.commandsTitle", { n: result.commands.length })}</CardTitle>
            </CardHeader>
            <CardContent>
              <ScrollBox className="max-h-72">
                <Table>
                  <TableHeader className="sticky top-0 z-10 bg-card">
                    <TableRow>
                      <TableHead className="w-1/2">{t("scpi.col.cmd")}</TableHead>
                      <TableHead>{t("scpi.col.comment")}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {result.commands.map((c, i) => (
                      <TableRow key={i}>
                        <TableCell className="font-mono text-xs break-all">{c.cmd}</TableCell>
                        <TableCell className="text-xs text-muted-foreground">{c.comment}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </ScrollBox>
            </CardContent>
          </Card>

          {result.notes.length > 0 && (
            <div className="space-y-2">
              {result.notes.map((n, i) => (
                <Alert key={i}>
                  <AlertTriangle />
                  <AlertDescription>{n}</AlertDescription>
                </Alert>
              ))}
            </div>
          )}
        </>
      )}

      {!result && (
        <Card>
          <CardContent className="flex flex-col items-center gap-2 py-10 text-center">
            <TerminalSquare className="h-8 w-8 text-muted-foreground/50" />
            <p className="text-sm text-muted-foreground">{t("scpi.empty")}</p>
          </CardContent>
        </Card>
      )}

      <Alert>
        <AlertTriangle />
        <AlertTitle>{t("scpi.verifyTitle")}</AlertTitle>
        <AlertDescription>{t("scpi.verifyDesc")}</AlertDescription>
      </Alert>
    </div>
  );
}
