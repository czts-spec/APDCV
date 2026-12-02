"use client";
/**
 * QSCV(B2910BL)HFCV(Е7-12) — рабочее место квазистатических C–V измерений
 * с ВЧ C–V (Е7-12, 1 МГц) — совмещённый опыт QS+HF (METHOD.pdf).
 *
 * ИНТЕРФЕЙС — «ПАНЕЛЬ ПРИБОРА + РАБОЧЕЕ МЕСТО» (instrument front panel +
 * dockable workbench), как Keysight EasyEXPERT, Quick I/V для B2900,
 * Keithley KickStart и лабораторные панели LabVIEW:
 *  - ПАНЕЛЬ ПРИБОРА (сверху, постоянна): Run / ■ Стоп и индикаторы состояния
 *    прибора всегда видны; живые показания программы (DUT, V, ΔV, апертура,
 *    compliance);
 *  - РАБОЧЕЕ МЕСТО: ГРАФИК НАД НАСТРОЙКАМИ (верхняя зона — ResultsPanel:
 *    секущая C–V / QS+HF / 3D C_p(V,f)), поэтому живая кривая видна при
 *    изменении параметров в активной панели настроек (нижняя зона —
 *    MeasurementPanel и др.);
 *  - ДОК СЛЕВА: панели в порядке опыта (оборудование → паспорт →
 *    верификация → измерение → результаты → анализ → журнал → SCPI →
 *    справка) + сохранённые прогоны;
 *  - сплит зон графика/настроек — перетаскиваемый (react-resizable-panels),
 *    положение запоминается (autoSaveId).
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
import { useCallback, useEffect, useSyncExternalStore, useState } from "react";
import {
  Activity,
  BookOpen,
  Cable,
  ClipboardList,
  FlaskConical,
  Cpu,
  Gauge,
  ScrollText,
  TerminalSquare,
} from "lucide-react";
import { useQscvStore } from "@/lib/store";
import { api } from "@/lib/qscv/api-client";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { toast } from "sonner";
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "@/components/ui/resizable";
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
const SECTIONS: { id: TabId; n: string; label: string; icon: React.ReactNode; hint: string }[] = [
  { id: "equipment", n: "1", label: "Оборудование", icon: <Cable className="h-4 w-4" />, hint: "§4: паспорт прибора, подключение, self-cal; Е7-12 — собственный VISA-ресурс" },
  { id: "passport", n: "2", label: "Паспорт программы", icon: <ClipboardList className="h-4 w-4" />, hint: "§5: параметры до запуска; рампа (режим, скорость, вынос), защита Е7-12" },
  { id: "verification", n: "3", label: "Верификация", icon: <FlaskConical className="h-4 w-4" />, hint: "§6: проверка временного режима на C и RC" },
  { id: "measurement", n: "4", label: "Измерение", icon: <Activity className="h-4 w-4" />, hint: "§7: SMU B2910BL — пошаговый регламент; ВЧ опция (Е7-12) — совмещённый опыт QS+HF" },
  { id: "results", n: "5", label: "Результаты", icon: <Gauge className="h-4 w-4" />, hint: "§8–12: заряд, C–V, хвост, энергия, неопределённость; точка разворота защиты" },
  { id: "analysis", n: "6", label: "Анализ данных", icon: <Cpu className="h-4 w-4" />, hint: "qscv_final: фиты, пропуски, fwd/rev" },
  { id: "journal", n: "7", label: "Журнал CSV", icon: <ScrollText className="h-4 w-4" />, hint: "§13: строка на апертуру, экспорт/импорт; защитные шаги с isGuard" },
  { id: "scpi", n: "8", label: "SCPI-скрипт", icon: <TerminalSquare className="h-4 w-4" />, hint: "Проверенные команды B2900B/BL; рампа с выносом и защита-разворот" },
  { id: "reference", n: "9", label: "Справка", icon: <BookOpen className="h-4 w-4" />, hint: "§2–3, §8–11: термины, формулы, примеры" },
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

/** Подписка-пустышка для useSyncExternalStore без внешнего хранилища. */
const emptySubscribe = () => () => {};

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

  useEffect(() => {
    // Загрузка паспорта прибора и списка прогонов (ошибка БД видна, не молчит)
    api
      .getInstrument()
      .then((p) => useQscvStore.getState().setInstrument(p))
      .catch((e) => toast.error(`Паспорт прибора: база недоступна (${(e as Error).message})`));
    api
      .listRuns()
      .then((items) => refreshRuns(items.map((r) => ({ id: r.id, label: r.label, createdAt: r.createdAt }))))
      .catch(() => {});
  }, [refreshRuns]);

  const openRun = useCallback(
    async (id: string) => {
      useQscvStore.getState().setBusy("load-run");
      try {
        const run = await api.getRun(id);
        setRuns([run]);
        scrollToSection("results");
        toast.success(`Прогон загружен: ${run.label}`);
      } catch (e) {
        toast.error(`Не удалось загрузить прогон: ${(e as Error).message}`);
      } finally {
        useQscvStore.getState().setBusy(null);
      }
    },
    [setRuns],
  );

  // Активная панель нижней зоны (график — всегда над ней)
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
      <div className="flex h-screen w-[1280px] flex-col overflow-hidden bg-background">
        {/* ПАНЕЛЬ ПРИБОРА — постоянно видимые Run/■ Стоп + индикаторы */}
        <FrontPanel />

        <div className="flex min-h-0 flex-1 items-stretch">
          {/* ДОК СЛЕВА: панели в порядке опыта + сохранённые прогоны */}
          <nav aria-label="Панели рабочего места" className="flex w-56 shrink-0 flex-col overflow-y-auto border-r bg-card/50 p-3">
            <div className="px-2 pb-2 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
              Панели (порядок опыта)
            </div>
            <div className="flex flex-col gap-0.5">
              {SECTIONS.map((s) => (
                <button
                  key={s.id}
                  onClick={() => scrollToSection(s.id)}
                  title={s.hint}
                  className={cn(
                    "flex items-center gap-2 rounded-md px-2.5 py-2 text-left text-[13px] font-medium transition-colors",
                    "hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                    activeTab === s.id ? "bg-accent text-accent-foreground" : "text-muted-foreground",
                  )}
                >
                  <span className="w-4 text-center font-mono text-[11px] text-muted-foreground/70">{s.n}</span>
                  {s.icon}
                  <span className="whitespace-nowrap">{s.label}</span>
                </button>
              ))}
            </div>
            {allRuns.length > 0 && (
              <div className="mt-3 border-t pt-2">
                <div className="px-2 py-1 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                  Сохранённые прогоны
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
            <div className="mt-auto px-2 pt-3 text-[10px] leading-snug text-muted-foreground/70">
              График — над настройками; перетащите разделитель зон, чтобы изменить долю графика.
            </div>
          </nav>

          {/* РАБОЧЕЕ МЕСТО: график (верх) / настройки (низ), сплит перетаскивается */}
          <main className="flex min-w-0 flex-1 flex-col p-3">
            <ResizablePanelGroup direction="vertical" autoSaveId="qscv-workbench-split" className="min-h-0 flex-1">
              <ResizablePanel defaultSize={55} minSize={20}>
                <section
                  aria-label="Графики — верхняя зона рабочего места"
                  className="flex h-full min-h-0 flex-col rounded-md border bg-card p-3"
                >
                  <GraphZone />
                </section>
              </ResizablePanel>
              <ResizableHandle withHandle />
              <ResizablePanel defaultSize={45} minSize={15}>
                <section
                  id="workbench-panel-zone"
                  aria-label="Активная панель настроек — нижняя зона рабочего места"
                  className="qscv-scroll h-full min-h-0 overflow-y-auto rounded-md border bg-background p-4"
                >
                  {panel}
                </section>
              </ResizablePanel>
            </ResizablePanelGroup>
          </main>
        </div>

        {/* Футер — прижат к низу рабочего места */}
        <footer className="mt-auto border-t bg-card">
          <div className="flex flex-col gap-1 px-4 py-2 text-[11px] text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
            <div>
              {instrument.model || "B2910BL"} · {instrument.wiring === "4w" ? "4-проводная схема (Force/Sense HI → затвор)" : "2-проводная схема"} ·{" "}
              {config.protocol === "aperture_charge" ? "Протокол B: зарядовый (апертуры)" : "Протокол A: линейная развёртка (Кун)"}
            </div>
            <div className="font-mono">
              DUT: {dutLabel} · I<sub>comp</sub> {(config.iCompliance_A * 1e6).toPrecision(3)} мкА · рампа:{" "}
              {config.ramp?.mode === "step" ? "шаг+скорость" : "скорость"} {config.ramp?.rate_V_per_s ?? "—"} В/с · вынос{" "}
              {config.ramp?.guardSteps ?? "—"} шагов
            </div>
          </div>
        </footer>
      </div>
      <Sonner position="bottom-right" richColors closeButton />
    </div>
  );
}
