"use client";
/**
 * Панель «Журнал» — методика §13.
 * Экспорт апертурного журнала (CSV двух форматов), метаданные (JSON), импорт CSV.
 */
import { useMemo, useState } from "react";
import { toast } from "sonner";
import { Braces, Download, Eye, Loader2, ScrollText, Upload } from "lucide-react";
import { useQscvStore } from "@/lib/store";
import { api } from "@/lib/qscv/api-client";
import type { JournalFormat, RunResult } from "@/lib/qscv/types";
import { useI18n } from "@/lib/i18n";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Textarea } from "@/components/ui/textarea";
import { HEADER_METHODOLOGY, HEADER_QSCV_FINAL, HEADER_QSCV_FINAL_HF } from "@/lib/qscv/csv";
import { PanelHeader, downloadText, ScrollBox, stopReasonText } from "./shared";

const HEADERS: Record<JournalFormat, string> = {
  methodology: HEADER_METHODOLOGY,
  qscv_final: HEADER_QSCV_FINAL,
  qscv_final_hf: HEADER_QSCV_FINAL_HF,
};

export default function JournalPanel() {
  const runs = useQscvStore((s) => s.runs);
  const allRuns = useQscvStore((s) => s.allRuns);
  const setImportedRows = useQscvStore((s) => s.setImportedRows);
  const busy = useQscvStore((s) => s.busy);

  const [selected, setSelected] = useState<string>(runs.length > 0 ? "current:0" : "");
  const [run, setRun] = useState<RunResult | null>(runs.length > 0 ? runs[0] : null);
  const { t, lang } = useI18n();
  const [format, setFormat] = useState<JournalFormat>("methodology");
  const [previewCsv, setPreviewCsv] = useState<string | null>(null);
  const [previewRows, setPreviewRows] = useState(0);
  const [loading, setLoading] = useState(false);
  const [csvText, setCsvText] = useState("");
  const [importing, setImporting] = useState(false);

  const options = useMemo(() => {
    const list: { value: string; label: string }[] = [];
    runs.forEach((r, i) => list.push({ value: `current:${i}`, label: t("journal.source.current", { label: r.label }) }));
    allRuns.forEach((r) => list.push({ value: `saved:${r.id}`, label: t("journal.source.saved", { label: r.label }) }));
    return list;
  }, [runs, allRuns, t]);

  const onPreview = async () => {
    if (!run) {
      toast.error(t("journal.source.noRun"));
      return;
    }
    setLoading(true);
    try {
      const csv = await api.exportJournal(run, format);
      setPreviewCsv(csv);
      setPreviewRows(Math.max(0, csv.trim().split("\n").length - 1));
      toast.success(t("journal.preview.done"));
    } catch (e) {
      toast.error(t("journal.export.error", { error: (e as Error).message }));
    } finally {
      setLoading(false);
    }
  };

  const onDownloadCsv = async () => {
    if (!run) {
      toast.error(t("journal.source.noRun"));
      return;
    }
    setLoading(true);
    try {
      const csv = previewCsv ?? (await api.exportJournal(run, format));
      if (!previewCsv) {
        setPreviewCsv(csv);
        setPreviewRows(Math.max(0, csv.trim().split("\n").length - 1));
      }
      downloadText(csv, `qscv_journal_${format}_${run.id}.csv`, "text/csv;charset=utf-8", true);
      toast.success(t("journal.csv.saved"));
    } catch (e) {
      toast.error(t("journal.csv.error", { error: (e as Error).message }));
    } finally {
      setLoading(false);
    }
  };

  const onDownloadJson = () => {
    if (!run) {
      toast.error(t("journal.source.noRun"));
      return;
    }
    const meta = {
      config: run.config,
      dut: run.dut,
      timing: run.timing,
      createdAt: run.createdAt,
      stopReason: run.stopReason,
    };
    downloadText(JSON.stringify(meta, null, 2), `qscv_metadata_${run.id}.json`, "application/json");
    toast.success(t("journal.json.saved"));
  };

  const onLoadSelected = async () => {
    if (!selected) {
      toast.error(t("journal.source.selectFirst"));
      return;
    }
    if (selected.startsWith("current:")) {
      const r = runs[parseInt(selected.slice("current:".length), 10)];
      if (r) {
        setRun(r);
        setPreviewCsv(null);
        toast.info(t("journal.run.loadedCurrent", { label: r.label }));
      }
      return;
    }
    const id = selected.slice("saved:".length);
    setLoading(true);
    try {
      const r = await api.getRun(id);
      setRun(r);
      setPreviewCsv(null);
      toast.success(t("journal.run.loaded", { label: r.label }));
    } catch (e) {
      toast.error(t("journal.run.loadError", { error: (e as Error).message }));
    } finally {
      setLoading(false);
    }
  };

  const onImport = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) {
      toast.error(t("journal.import.empty"));
      return;
    }
    setImporting(true);
    try {
      const rows = await api.importJournal(trimmed);
      setImportedRows(rows);
      toast.success(t("journal.import.done", { n: rows.length }));
    } catch (e) {
      toast.error(t("journal.import.error", { error: (e as Error).message }));
    } finally {
      setImporting(false);
    }
  };

  return (
    <div className="space-y-4">
      <PanelHeader title={t("journal.title")} subtitle={t("journal.subtitle")} />

      {/* Источник прогона */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("journal.source.title")}</CardTitle>
          <CardDescription>{t("journal.source.desc")}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {options.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t("journal.source.empty")}</p>
          ) : (
            <div className="flex flex-col gap-2 sm:flex-row">
              <Select value={selected} onValueChange={setSelected}>
                <SelectTrigger className="w-full sm:w-80" aria-label={t("journal.source.selectAria")}>
                  <SelectValue placeholder={t("journal.source.placeholder")} />
                </SelectTrigger>
                <SelectContent>
                  {options.map((o) => (
                    <SelectItem key={o.value} value={o.value}>
                      {o.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button variant="outline" onClick={onLoadSelected} disabled={loading || busy !== null}>
                {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
                {t("journal.source.load")}
              </Button>
            </div>
          )}

          {run && (
            <div className="rounded-md border bg-muted/30 p-3 text-xs">
              <div className="font-medium">{run.label}</div>
              <div className="mt-1 text-muted-foreground">
                {t("journal.run.steps", { n: run.steps.length })} ·{" "}
                {t("journal.run.apertures", { n: run.steps.reduce((n, s) => n + s.apertures.length, 0) })} ·{" "}
                {run.stopped
                  ? t("journal.run.stopped", { reason: run.stopReason ? stopReasonText(run.stopReason, t) : "?" })
                  : t("journal.run.completed")}{" "}
                · {new Date(run.createdAt).toLocaleString(lang === "ru" ? "ru-RU" : "en-GB")}
              </div>
            </div>
          )}

          <Separator />

          {/* Формат */}
          <div className="space-y-1.5">
            <Label className="text-xs">{t("journal.format.label")}</Label>
            <Select value={format} onValueChange={(v) => setFormat(v as JournalFormat)}>
              <SelectTrigger className="w-full sm:w-96" aria-label={t("journal.format.label")}>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="methodology">{t("journal.format.methodology")}</SelectItem>
                <SelectItem value="qscv_final">{t("journal.format.qscvFinal")}</SelectItem>
                <SelectItem value="qscv_final_hf">{t("journal.format.qscvFinalHf")}</SelectItem>
              </SelectContent>
            </Select>
            <div className="rounded-md bg-muted/50 px-3 py-2 font-mono text-[11px] break-all">{HEADERS[format]}</div>
          </div>

          {/* Действия */}
          <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
            <Button onClick={onPreview} disabled={!run || loading}>
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Eye className="h-4 w-4" />}
              {t("journal.preview")}
            </Button>
            <Button variant="outline" onClick={onDownloadCsv} disabled={!run || loading}>
              <Download className="h-4 w-4" />
              {t("journal.downloadCsv")}
            </Button>
            <Button variant="outline" onClick={onDownloadJson} disabled={!run}>
              <Braces className="h-4 w-4" />
              {t("journal.downloadJson")}
            </Button>
          </div>
          <p className="text-[11px] text-muted-foreground">{t("journal.metaNote")}</p>

          {/* Предпросмотр */}
          {previewCsv !== null && (
            <div>
              <div className="mb-2 text-xs font-semibold">{t("journal.preview.title", { n: previewRows })}</div>
              <ScrollBox className="max-h-96">
                <pre className="p-3 font-mono text-[11px] leading-relaxed whitespace-pre">{previewCsv}</pre>
              </ScrollBox>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Импорт */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("journal.import.title")}</CardTitle>
          <CardDescription>{t("journal.import.desc")}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <Textarea
            rows={4}
            placeholder={t("journal.import.placeholder", { header: HEADERS.qscv_final })}
            value={csvText}
            onChange={(e) => setCsvText(e.target.value)}
            className="font-mono text-[11px]"
          />
          <div className="flex flex-col gap-2 sm:flex-row">
            <Button variant="outline" onClick={() => onImport(csvText)} disabled={importing}>
              {importing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
              {t("journal.import.button")}
            </Button>
            <Input
              type="file"
              accept=".csv,.txt"
              aria-label={t("journal.import.fileAria")}
              className="max-w-72 text-xs"
              onChange={async (e) => {
                const f = e.target.files?.[0];
                if (!f) return;
                const text = await f.text();
                setCsvText(text.slice(0, 100000));
                await onImport(text);
              }}
            />
          </div>
        </CardContent>
      </Card>

      <Alert>
        <ScrollText />
        <AlertTitle>{t("journal.alert.title")}</AlertTitle>
        <AlertDescription>{t("journal.alert.body")}</AlertDescription>
      </Alert>
    </div>
  );
}
