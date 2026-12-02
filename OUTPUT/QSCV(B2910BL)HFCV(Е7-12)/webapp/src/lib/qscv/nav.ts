"use client";
/**
 * Навигация воркбенча (v2.0): выбор активной панели в НИЖНЕЙ зоне рабочего
 * места (док слева) — вместо прокрутки документа. Совместимость по имени
 * scrollToSection сохранена: панели вызывают её, чтобы «перейти к …»
 * (например, «Открыть результаты») — теперь это переключение панели, и
 * график текущего прогона уже виден в верхней зоне.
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
  // зона панели — прокрутить к её началу (переключение панели сбрасывает позицию)
  const zone = document.getElementById("workbench-panel-zone");
  if (zone) zone.scrollTo({ top: 0 });
}
