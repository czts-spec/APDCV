"use client";
/**
 * Навигация воркбенча (v3.0, непрерывный документ): выбор активной панели в
 * НИЖНЕЙ прокручиваемой части интерфейса (док слева) + прокрутка документа к
 * началу зоны панели. Закреплённая верхняя часть (панель прибора + график)
 * остаётся на месте — scroll-margin зоны панели компенсирует их высоту.
 * Совместимость по имени scrollToSection сохранена: панели вызывают её,
 * чтобы «перейти к …» (например, «Open results»).
 */
import { useQscvStore, type TabId } from "@/lib/store";

const PANEL_IDS: ReadonlySet<string> = new Set([
  "equipment",
  "passport",
  "verification",
  "measurement",
  "results",
  "analysis",
  "journal",
  "scpi",
  "reference",
]);

export function scrollToSection(id: string): void {
  if (typeof window === "undefined") return;
  if (PANEL_IDS.has(id)) {
    useQscvStore.getState().setTab(id as TabId);
  }
  // непрерывный документ: прокрутить к началу зоны активной панели; закреплённые
  // панель прибора и график учтены через scroll-margin (page.tsx)
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      const zone = document.getElementById("workbench-panel-zone");
      zone?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });
}
