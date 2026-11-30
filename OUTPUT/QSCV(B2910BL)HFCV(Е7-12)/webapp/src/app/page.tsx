"use client";
/**
 * QSCV(B2910BL)HFCV(Е7-12) — рабочее место квазистатических C–V измерений
 * с ВЧ C–V (Е7-12, 1 МГц) — совмещённый опыт QS+HF (METHOD.pdf).
 *
 * ИНТЕРФЕЙС — ЕДИНЫЙ ДОКУМЕНТ, А НЕ ВЛАДКИ:
 *  - полотно строго 1280 точек по горизонтали, компоновка внутренне фиксирована;
 *    никаких адаптивных вариантов (больше вариантов — больше ошибок отображения);
 *  - на экранах шире 1280 — ТОЛЬКО полный равномерный масштаб всей отрисовки
 *    (CSS zoom: ни один элемент не меняет компоновки), уже 1280 — горизонтальная
 *    прокрутка (вне области применения: 1280 доступен почти на всех экранах);
 *  - вертикаль — прокручиваемый документ в порядке опыта: оборудование →
 *    паспорт → верификация → измерение (SMU + ВЧ на одном листе) → результаты →
 *    анализ → журнал → скрипты → справка; быстрая навигация — якорное
 *    оглавление слева (без вкладок).
 *
 * Теоретическая и инструментальная основа (ничего не выдумано):
 *  - «Методика квазистатических измерений на Keysight B2910BL» (все §)
 *  - METHOD.pdf — одновременные QS C–V и HF C–V на MOS/MIS-структуре
 *  - qscv_final.py / physical_observer.py / QSCV_E7_12_B2910BL_FINAL.md
 *  - quasi_static_cv_B2910BL.md (SCPI), B2900B/BL Programming Guide / User's Guide
 *  - Kuhn 1970, Berglund 1966, Terman 1962 (§14)
 */
import { useCallback, useEffect, useSyncExternalStore, useState } from "react";
import { useTheme } from "next-themes";
import {
  Activity,
  BookOpen,
  Cable,
  ClipboardList,
  Cpu,
  FlaskConical,
  Gauge,
  Moon,
  ScrollText,
  Sun,
  TerminalSquare,
  Download,
} from "lucide-react";
import { useQscvStore } from "@/lib/store";
import { api } from "@/lib/qscv/api-client";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { toast } from "sonner";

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

/** Секции документа — в порядке опыта. Идентификаторы = якоря оглавления. */
const SECTIONS: { id: string; n: string; label: string; icon: React.ReactNode; hint: string }[] = [
  { id: "equipment", n: "1", label: "Оборудование", icon: <Cable className="h-4 w-4" />, hint: "§4: паспорт прибора, подключение, self-cal; Е7-12 — собственный VISA-ресурс" },
  { id: "passport", n: "2", label: "Паспорт программы", icon: <ClipboardList className="h-4 w-4" />, hint: "§5: параметры до запуска; рампа (режим, скорость, вынос), защита Е7-12" },
  { id: "verification", n: "3", label: "Верификация", icon: <FlaskConical className="h-4 w-4" />, hint: "§6: проверка временного режима на C и RC" },
  { id: "measurement", n: "4", label: "Измерение + ВЧ (Е7-12)", icon: <Activity className="h-4 w-4" />, hint: "§7: SMU B2910BL — пошаговый регламент; ВЧ опция (Е7-12) — совмещённый опыт QS+HF" },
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

/** Прокрутка документа к секции (якорная навигация вместо вкладок). */
export { scrollToSection } from "@/lib/qscv/nav";

export default function Home() {
  const { instrument, config, dutLabel, runs, allRuns, refreshRuns, setRuns, busy } = useQscvStore();
  const { theme, setTheme } = useTheme();
  // Канонический признак «на клиенте» без установки состояния в эффекте:
  // useSyncExternalStore c серверным снимком false (hydration-safe).
  const mounted = useSyncExternalStore(emptySubscribe, () => true, () => false);
  const [activeSection, setActiveSection] = useState<string>("equipment");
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

  // Якорная подсветка оглавления: секция, видимая у верха окна
  useEffect(() => {
    const onScroll = () => {
      const headY = window.scrollY + 140;
      let current = SECTIONS[0].id;
      for (const s of SECTIONS) {
        const el = document.getElementById(`section-${s.id}`);
        if (el && el.offsetTop <= headY) current = s.id;
      }
      setActiveSection(current);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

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

  return (
    <div className="min-h-screen bg-background" style={{ zoom: scale }}>
      {/* Полотно строго 1280 точек; компоновка фиксирована; масштаб — только полный */}
      <div className="flex min-h-screen w-[1280px] flex-col bg-background">
        {/* Заголовок документа */}
        <header className="sticky top-0 z-40 border-b bg-card/95 backdrop-blur supports-[backdrop-filter]:bg-card/80">
          <div className="flex h-14 items-center gap-3 px-4">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary text-primary-foreground font-mono text-[10px] font-bold leading-none">
                QS<br />CV
              </div>
              <div className="leading-tight">
                <div className="text-sm font-semibold tracking-tight">
                  QSCV(B2910BL)HFCV(Е7-12){" "}
                  <span className="text-muted-foreground font-normal">
                    — квазистатическая C–V + ВЧ C–V (Е7-12, 1 МГц)
                  </span>
                </div>
                <div className="text-[11px] text-muted-foreground">
                  Единый документ опыта · Методика §1–14 · METHOD (QS+HF) · Keysight B2900B/BL Programming Guide
                </div>
              </div>
            </div>
            <div className="ml-auto flex items-center gap-2">
              <a
                href="/api/download/script"
                className="inline-flex h-9 items-center gap-1.5 rounded-md border bg-card px-3 text-[12px] font-medium transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                title="Автономный однофайловый скрипт: tkinter-GUI + PyVISA (опционально), диапазон расширен до фемтофарад, совмещённый опыт QS+HF (Е7-12); единый документ опыта, рампа с выносом и защита Е7-12; стандартная библиотека Python"
              >
                <Download className="h-4 w-4" />
                <span className="whitespace-nowrap">qscvHF_b2910bl712.py · фФ + ВЧ (Е7-12)</span>
              </a>
              <div className="flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] text-muted-foreground">
                <span
                  className={cn(
                    "h-2 w-2 rounded-full",
                    busy ? "bg-amber-500 animate-pulse" : runs.length > 0 ? "bg-emerald-500" : "bg-muted-foreground/40",
                  )}
                />
                {busy ? "Выполняется…" : runs.length > 0 ? `Прогонов: ${runs.length}` : "Режим симуляции (прибор не подключён)"}
              </div>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Переключить тему"
                onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              >
                {mounted && theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </Button>
            </div>
          </div>
        </header>

        <div className="flex flex-1 items-stretch">
          {/* Оглавление — якорная навигация (без вкладок) */}
          <nav aria-label="Разделы документа" className="sticky top-14 h-fit w-56 shrink-0 border-r bg-card/50 p-3">
            <div className="px-2 pb-2 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
              Документ опыта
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
                    activeSection === s.id ? "bg-accent text-accent-foreground" : "text-muted-foreground",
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
                      className="w-full truncate rounded-md px-2 py-1.5 text-left text-xs text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                    >
                      {r.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </nav>

          {/* Документ опыта: секции в порядке выполнения, вертикальная прокрутка */}
          <main className="min-w-0 flex-1 px-6 py-6">
            <div className="flex flex-col gap-10">
              <section id="section-equipment" className="scroll-mt-20">
                <EquipmentPanel />
              </section>
              <section id="section-passport" className="scroll-mt-20">
                <PassportForm />
              </section>
              <section id="section-verification" className="scroll-mt-20">
                <VerificationPanel />
              </section>
              <section id="section-measurement" className="scroll-mt-20">
                <MeasurementPanel />
              </section>
              <section id="section-results" className="scroll-mt-20">
                <ResultsPanel />
              </section>
              <section id="section-analysis" className="scroll-mt-20">
                <AnalysisPanel />
              </section>
              <section id="section-journal" className="scroll-mt-20">
                <JournalPanel />
              </section>
              <section id="section-scpi" className="scroll-mt-20">
                <ScpiPanel />
              </section>
              <section id="section-reference" className="scroll-mt-20">
                <ReferencePanel />
              </section>
            </div>
          </main>
        </div>

        {/* Футер — прижат к низу документа */}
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
