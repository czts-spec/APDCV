/**
 * Якорная навигация документа опыта (без вкладок): прокрутка к секции.
 * Единый документ 1280 — секции идут в порядке опыта, оглавление слева.
 */
export function scrollToSection(id: string): void {
  if (typeof document === "undefined") return;
  const el = document.getElementById(`section-${id}`);
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
}
