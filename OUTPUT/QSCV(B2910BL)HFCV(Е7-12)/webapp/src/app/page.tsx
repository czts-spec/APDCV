"use client";
/**
 * QSCV(B2910BL)HFCV(Е7-12) — рабочее место квазистатических C–V измерений
 * с ВЧ C–V (Е7-12, 1 МГц) — совмещённый опыт QS+HF (METHOD.pdf).
 *
 * ИНТЕРФЕЙС — «ПАНЕЛЬ ПРИБОРА + РАБОЧЕЕ МЕСТО» (instrument front panel +
 * dockable workbench), как Keysight EasyEXPERT, Quick I/V для B2900,
 * Keithley KickStart и лабораторные панели LabVIEW.
 *
 * НЕПРЕРЫВНЫЙ ДОКУМЕНТ (v3.0): документ прокручивается целиком, а верхняя
 * часть интерфейса ЗАКРЕПЛЕНА (CSS sticky):
 *  - ПАНЕЛЬ ПРИБОРА (sticky top:0): Run / ■ Abort и индикаторы состояния
 *    прибора всегда видны; Live-показания программы (DUT, V, ΔV, апертура,
 *    compliance);
 *  - ГРАФИК (sticky ниже панели прибора): Live-кривая видна при изменении
 *    параметров в активной панели настроек — панель настроек прокручивается
 *    ПОД закреплённым графиком; высота зоны графика регулируется ручкой
 *    (перетаскивание, запоминается);
 *  - ДОК СЛЕВА (sticky): панели в порядке опыта (оборудование → паспорт →
 *    верификация → измерение → результаты → анализ → журнал → SCPI →
 *    справка) + сохранённые прогоны;
 *  - остальная часть интерфейса (панели настроек, футер) — обычный поток
 *    документа: прокрутка естественная, футер прижат к низу (mt-auto).
 *
 * МУЛЬТИЯЗЫЧНОСТЬ: EN/RU, отдельные языковые файлы src/lib/i18n/{en,ru}/*;
 * терминология прибора — англоязычная (Live, Run, Abort, Compliance) в обеих
 * локалях; переключатель — на панели прибора; выбор хранится в localStorage.
 *
 * Полотно строго 1280 точек по горизонтали (как прежде): на экранах шире —
 * полный равномерный масштаб (CSS zoom), уже — горизонтальная прокрутка.
 *
 * Теоретическая и инструментальная основа (ничего не выдумано):
 *  - «Методика квазистатических измерений на Keysight B2910BL» (все §)
 *  - METHOD.pdf — одновременные QS C–V и HF C–V на MOS/MIS-структуре
 *  - qscv_final.py / physical_observer.py / QSCV_E7_12_B2910BL_FINAL.md
 *  - quasi_static_cv_B2910BL.md (SCPI), B2900B/BL Programming Guide / User's Guide
 *  - inbox/APD_LAYER/apd_layer_model.py — послойная модель APD (3D C_p(V,f))
 *  - Kuhn 1970, Berglund 1966, Terman 1962 (§14)
 */
import { useCallback, useEffect, useRef, useSyncExternalStore } from "react";
import {
  Activity,
  BookOpen,
  Cable,
  ClipboardList,
  FlaskConical,
  Cpu,
  Gauge,
  GripHorizontal,
  ScrollText,
  TerminalSquare,
} from "lucide-react";
import { useQscvStore, LANG_STORAGE_KEY } from "@/lib/store";
import { useI18n } from "@/lib/i18n";
import { api } from "@/lib/qscv/api-client";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

import FrontPanel from "@/components/qscv/FrontPanel";
import GraphZone from "@/components/qscv/GraphZone";
import EquipmentPanel from "@/components/qscv/EquipmentPanel";
import PassportForm from "@/components/qscv/PassportForm";
import VerificationPanel from "@/components/qscv/VerificationPanel";
import MeasurementPanel from "@/components/qscv/MeasurementPanel";
import ResultsPanel from "@/components/qscv/ResultsPanel";
import AnalysisPanel from "@/components/qscv/AnalysisPanel";
import JournalPanel from "@/components/qscv/JournalPanel";
import ScpiPanel from "@/components/qscv/ScpiPanel";
import ReferencePanel from "@/components/qscv/ReferencePanel";
import { scrollToSection } from "@/lib/qscv/nav";
import type { TabId } from "@/lib/store";

/** Панели дока — в порядке опыта. Идентификаторы = TabId стора. */
const SECTIONS: { id: TabId; n: string; icon: React.ReactNode }[] = [
  { id: "equipment", n: "1", icon: <Cable className="h-4 w-4" /> },
  { id: "passport", n: "2", icon: <ClipboardList className="h-4 w-4" /> },
  { id: "verification", n: "3", icon: <FlaskConical className="h-4 w-4" /> },
  { id: "measurement", n: "4", icon: <Activity className="h-4 w-4" /> },
  { id: "results", n: "5", icon: <Gauge className="h-4 w-4" /> },
  { id: "analysis", n: "6", icon: <Cpu className="h-4 w-4" /> },
  { id: "journal", n: "7", icon: <ScrollText className="h-4 w-4" /> },
  { id: "scpi", n: "8", icon: <TerminalSquare className="h-4 w-4" /> },
  { id: "reference", n: "9", icon: <BookOpen className="h-4 w-4" /> },
];

/** Полный равномерный масштаб: viewport > 1280 → zoom = viewport/1280 (иначе 1).
 *  useSyncExternalStore: значение читается подпиской на resize без установки
 *  состояния в эффекте (setState-in-effect запрещён: рендер-петля). */
function useViewportScale(): number {
  const subscribe = useCallback((onChange: () => void) => {
    window.addEventListener("resize", onChange);
    return () => window.removeEventListener("resize", onChange);
  }, []);
  const getSnapshot = useCallback(
    () => (window.innerWidth > 1280 ? window.innerWidth / 1280 : 1),
    [],
  );
  return useSyncExternalStore(subscribe, getSnapshot, () => 1);
}

/** Высота закреплённой зоны графика: localStorage + диапазон. */
const GRAPH_H_KEY = "qscv-graph-h";
const GRAPH_H_MIN = 280;
function clampGraphH(v: number, vhCanvas: number): number {
  const max = Math.max(GRAPH_H_MIN + 60, vhCanvas - 260);
  return Math.min(Math.max(v, GRAPH_H_MIN), Math.min(900, max));
}
function canvasViewportHeight(): number {
  if (typeof window === "undefined") return 900;
  const zoom = window.innerWidth > 1280 ? window.innerWidth / 1280 : 1;
  return window.innerHeight / zoom;
}

/** Текущая высота закреплённой зоны графика — из CSS-переменной (DOM-уровень). */
function readGraphH(): number {
  if (typeof window === "undefined") return 440;
  const raw = getComputedStyle(document.documentElement).getPropertyValue("--qscv-graph-h").trim();
  const v = parseFloat(raw);
  return Number.isFinite(v) && v > 0 ? v : 440;
}

/** Записать высоту закреплённой зоны графика в CSS-переменную (с клампом). */
function applyGraphH(h: number): number {
  const clamped = clampGraphH(h, canvasViewportHeight());
  document.documentElement.style.setProperty("--qscv-graph-h", `${clamped}px`);
  return clamped;
}

export default function Home() {
  const instrument = useQscvStore((s) => s.instrument);
  const config = useQscvStore((s) => s.config);
  const dutLabel = useQscvStore((s) => s.dutLabel);
  const activeTab = useQscvStore((s) => s.activeTab);
  const setRuns = useQscvStore((s) => s.setRuns);
  const allRuns = useQscvStore((s) => s.allRuns);
  const refreshRuns = useQscvStore((s) => s.refreshRuns);
  const busy = useQscvStore((s) => s.busy);
  const scale = useViewportScale();
  const { t } = useI18n();

  // Высота закреплённой зоны графика живёт В CSS-переменной --qscv-graph-h
  // (DOM-уровень, без state): и перетаскивание ручки, и стрелки меняют её
  // императивно — без ререндеров на каждый mousemove.
  const headerRef = useRef<HTMLElement>(null);
  const dragRef = useRef<{ startY: number; startH: number; zoom: number } | null>(null);

  // язык из localStorage (без рассинхронизации SSR: эффект после монтирования)
  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(LANG_STORAGE_KEY);
      const s = useQscvStore.getState();
      if ((saved === "en" || saved === "ru") && s.lang !== saved) s.setLang(saved);
    } catch {
      // приватный режим — остаётся значение по умолчанию
    }
  }, []);

  // высота закреплённой зоны графика: восстановление из localStorage → CSS-var
  useEffect(() => {
    let h = 440;
    try {
      const saved = Number(window.localStorage.getItem(GRAPH_H_KEY));
      if (Number.isFinite(saved) && saved > 0) h = saved;
    } catch {
      // нет доступа — значение по умолчанию
    }
    applyGraphH(h);
  }, []);

  // высота панели прибора → CSS-переменная sticky-смещений (док, график)
  useEffect(() => {
    const el = headerRef.current;
    if (!el) return;
    const apply = () => {
      document.documentElement.style.setProperty("--qscv-sticky-top", `${el.offsetHeight + 8}px`);
    };
    apply();
    const ro = new ResizeObserver(apply);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  // высота вьюпорта В КААНВЕ (с учётом zoom) — для max-h дока/графика
  useEffect(() => {
    const apply = () => {
      document.documentElement.style.setProperty("--qscv-vh-canvas", `${canvasViewportHeight()}px`);
    };
    apply();
    window.addEventListener("resize", apply);
    return () => window.removeEventListener("resize", apply);
  }, []);

  // перетаскивание ручки высоты закреплённого графика (CSS-var, без state)
  const onHandlePointerDown = useCallback(
    (e: React.PointerEvent<HTMLDivElement>) => {
      e.preventDefault();
      e.currentTarget.setPointerCapture(e.pointerId);
      dragRef.current = { startY: e.clientY, startH: readGraphH(), zoom: scale };
    },
    [scale],
  );
  const onHandlePointerMove = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    const d = dragRef.current;
    if (!d) return;
    const delta = (e.clientY - d.startY) / d.zoom; // канва-пиксели (с учётом zoom)
    applyGraphH(d.startH + delta);
  }, []);
  const onHandlePointerUp = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragRef.current) return;
    dragRef.current = null;
    e.currentTarget.releasePointerCapture(e.pointerId);
    try {
      window.localStorage.setItem(GRAPH_H_KEY, String(readGraphH()));
    } catch {
      // приватный режим — без сохранения
    }
  }, []);

  useEffect(() => {
    // Загрузка паспорта прибора и списка прогонов (ошибка БД видна, не молчит)
    api
      .getInstrument()
      .then((p) => useQscvStore.getState().setInstrument(p))
      .catch((e) => toast.error(t("toast.instrumentDbError", { error: (e as Error).message })));
    api
      .listRuns()
      .then((items) => refreshRuns(items.map((r) => ({ id: r.id, label: r.label, createdAt: r.createdAt }))))
      .catch(() => {});
  }, [refreshRuns, t]);

  const openRun = useCallback(
    async (id: string) => {
      useQscvStore.getState().setBusy("load-run");
      try {
        const run = await api.getRun(id);
        setRuns([run]);
        scrollToSection("results");
        toast.success(t("toast.runLoaded", { label: run.label }));
      } catch (e) {
        toast.error(t("toast.runLoadError", { error: (e as Error).message }));
      } finally {
        useQscvStore.getState().setBusy(null);
      }
    },
    [setRuns, t],
  );

  // Активная панель нижней (прокручиваемой) зоны — график закреплён над ней
  const panel = (() => {
    switch (activeTab) {
      case "equipment":
        return <EquipmentPanel />;
      case "passport":
        return <PassportForm />;
      case "verification":
        return <VerificationPanel />;
      case "measurement":
        return <MeasurementPanel />;
      case "results":
        return <ResultsPanel />;
      case "analysis":
        return <AnalysisPanel />;
      case "journal":
        return <JournalPanel />;
      case "scpi":
        return <ScpiPanel />;
      case "reference":
        return <ReferencePanel />;
      default:
        return <MeasurementPanel />;
    }
  })();

  return (
    <div className="min-h-screen bg-background" style={{ zoom: scale }}>
      {/* Полотно строго 1280 точек; компоновка фиксирована; масштаб — только полный */}
      <div className="flex min-h-screen w-[1280px] flex-col bg-background">
        {/* ПАНЕЛЬ ПРИБОРА — закреплена (sticky): Run/■ Abort + индикаторы всегда видны */}
        <header ref={headerRef} className="sticky top-0 z-40">
          <FrontPanel />
        </header>

        <div className="flex flex-1 items-start gap-3 p-3">
          {/* ДОК СЛЕВА — закреплён ниже панели прибора: панели в порядке опыта + прогоны */}
          <nav
            aria-label={t("page.panelsAria")}
            className="qscv-scroll sticky z-30 w-56 shrink-0 self-start overflow-y-auto rounded-md border bg-card/60 p-3"
            style={{
              top: "var(--qscv-sticky-top, 120px)",
              maxHeight: "calc(var(--qscv-vh-canvas, 900px) - var(--qscv-sticky-top, 120px) - 12px)",
            }}
          >
            <div className="px-2 pb-2 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
              {t("page.dockTitle")}
            </div>
            <div className="flex flex-col gap-0.5">
              {SECTIONS.map((s) => (
                <button
                  key={s.id}
                  onClick={() => scrollToSection(s.id)}
                  title={t(`nav.${s.id}.hint`)}
                  className={cn(
                    "flex items-center gap-2 rounded-md px-2.5 py-2 text-left text-[13px] font-medium transition-colors",
                    "hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                    activeTab === s.id ? "bg-accent text-accent-foreground" : "text-muted-foreground",
                  )}
                >
                  <span className="w-4 text-center font-mono text-[11px] text-muted-foreground/70">{s.n}</span>
                  {s.icon}
                  <span className="whitespace-nowrap">{t(`nav.${s.id}.label`)}</span>
                </button>
              ))}
            </div>
            {allRuns.length > 0 && (
              <div className="mt-3 border-t pt-2">
                <div className="px-2 py-1 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                  {t("page.savedRuns")}
                </div>
                <div className="max-h-56 overflow-y-auto">
                  {allRuns.map((r) => (
                    <button
                      key={r.id}
                      onClick={() => openRun(r.id)}
                      disabled={busy !== null}
                      className="w-full truncate rounded-md px-2 py-1.5 text-left text-xs text-muted-foreground hover:bg-accent hover:text-accent-foreground disabled:opacity-50"
                    >
                      {r.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
            <div className="px-2 pt-3 text-[10px] leading-snug text-muted-foreground/70">
              {t("page.dockNote")}
            </div>
          </nav>

          {/* РАБОЧЕЕ МЕСТО: непрерывный документ.
              График — закреплён (sticky) над настройками: Live-кривая видна,
              панель настроек прокручивается под ним. */}
          <main className="flex min-w-0 flex-1 flex-col">
            <section
              aria-label={t("page.graphZoneAria")}
              className="sticky z-20 rounded-md border bg-card shadow-md"
              style={{ top: "var(--qscv-sticky-top, 120px)" }}
            >
              <div className="p-3" style={{ height: "var(--qscv-graph-h, 440px)" }}>
                <GraphZone />
              </div>
              {/* ручка высоты закреплённой зоны графика */}
              <div
                role="separator"
                aria-orientation="horizontal"
                tabIndex={0}
                onPointerDown={onHandlePointerDown}
                onPointerMove={onHandlePointerMove}
                onPointerUp={onHandlePointerUp}
                onPointerCancel={onHandlePointerUp}
                onKeyDown={(e) => {
                  // доступность: стрелки меняют высоту зоны графика
                  if (e.key === "ArrowDown") applyGraphH(readGraphH() + 24);
                  else if (e.key === "ArrowUp") applyGraphH(readGraphH() - 24);
                  else return;
                  e.preventDefault();
                }}
                className="group flex h-4 cursor-row-resize touch-none select-none items-center justify-center border-t bg-card/60 transition-colors hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
                title={t("graph.resizeHint")}
                aria-label={t("graph.resize")}
              >
                <GripHorizontal className="h-3.5 w-3.5 text-muted-foreground/40 group-hover:text-muted-foreground" />
              </div>
            </section>

            {/* АКТИВНАЯ ПАНЕЛЬ — прокручивается вместе с документом */}
            <section
              id="workbench-panel-zone"
              aria-label={t("page.panelZoneAria")}
              className="qscv-scroll mt-3 rounded-md border bg-background p-4"
              style={{
                scrollMarginTop:
                  "calc(var(--qscv-sticky-top, 120px) + var(--qscv-graph-h, 440px) + 48px)",
              }}
            >
              {panel}
            </section>
          </main>
        </div>

        {/* Футер — прижат к низу непрерывного документа (mt-auto) */}
        <footer className="mt-auto border-t bg-card">
          <div className="flex flex-col gap-1 px-4 py-2 text-[11px] text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
            <div>
              {instrument.model || "B2910BL"} ·{" "}
              {instrument.wiring === "4w" ? t("page.footer.wiring4") : t("page.footer.wiring2")} ·{" "}
              {config.protocol === "aperture_charge" ? t("page.footer.protocolB") : t("page.footer.protocolA")}
            </div>
            <div className="font-mono">
              {t("page.footer.dut")}: {dutLabel} · {t("page.footer.icomp")}{" "}
              {(config.iCompliance_A * 1e6).toPrecision(3)} µA · {t("page.footer.ramp")}:{" "}
              {config.ramp?.mode === "step" ? t("page.footer.rampStep") : t("page.footer.rampRate")}{" "}
              {config.ramp?.rate_V_per_s ?? "—"} V/s ·{" "}
              {t("page.footer.guardSteps", { n: config.ramp?.guardSteps ?? "—" })}
            </div>
          </div>
        </footer>
      </div>
      <Sonner position="bottom-right" richColors closeButton />
    </div>
  );
}
