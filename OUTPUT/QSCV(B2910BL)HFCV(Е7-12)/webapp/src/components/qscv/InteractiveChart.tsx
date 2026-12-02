"use client";
/**
 * Интерактивный график-обёртка (recharts): перекрестие-отсчёт встроено в Tooltip,
 * зум колесом с привязкой к точке у курсора, панорама перетаскиванием, сброс
 * двойным щелчком, переключение осей лин/лог. Компоновка не меняется — график
 * занимает всю отведённую ширину документа (полотно 1280, см. page.tsx).
 *
 * Использование: render-prop получает текущие домен/шкалы осей:
 *   <InteractiveChart xBounds={[vMin, vMax]} height="h-72" allowYLog>
 *     {({ xDomain, xScale, yScale }) => (
 *       <ResponsiveContainer ...><ComposedChart data={...}>
 *         <XAxis type="number" domain={xDomain} scale={xScale} .../>
 *         <YAxis scale={yScale} .../>
 *         ...
 */
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Maximize2, ZoomIn } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useI18n } from "@/lib/i18n";
import { cn } from "@/lib/utils";

type AxisScale = "linear" | "log";

export interface InteractiveChartProps {
  xBounds: [number, number]; // полная область по X (из данных) — рамка зума
  height?: string; // класс высоты контейнера, напр. "h-72"
  fill?: boolean; // растянуть на всю высоту родителя (воркбенч: зона графика)
  allowXLog?: boolean; // переключатель лин/лог по X (только неотрицательные данные)
  allowYLog?: boolean; // переключатель лин/лог по Y
  zoomHint?: string; // подпись-подсказка к графику
  children: (props: {
    xDomain: [number, number];
    xScale: AxisScale;
    yScale: AxisScale;
  }) => ReactNode;
}

const ZOOM_IN = 0.8; // сжатие области при прокрутке вверх
const ZOOM_OUT = 1.25;
const MIN_SPAN = 1e-12;

export default function InteractiveChart({
  xBounds,
  height = "h-72",
  fill = false,
  allowXLog = false,
  allowYLog = false,
  zoomHint,
  children,
}: InteractiveChartProps) {
  const { t } = useI18n();
  const wrapRef = useRef<HTMLDivElement>(null);
  const [xDomain, setXDomain] = useState<[number, number]>(xBounds);
  const [xScale, setXScale] = useState<AxisScale>("linear");
  const [yScale, setYScale] = useState<AxisScale>("linear");
  const [panning, setPanning] = useState(false);
  const panRef = useRef<{ x0: number; dom0: [number, number] } | null>(null);

  // Сброс домена при смене данных — штатный паттерн «правка состояния при рендере»
  // (вместо setState в эффекте, который даёт каскад рендеров)
  const [prevBounds, setPrevBounds] = useState<[number, number]>(xBounds);
  if (prevBounds[0] !== xBounds[0] || prevBounds[1] !== xBounds[1]) {
    setPrevBounds(xBounds);
    setXDomain(xBounds);
  }

  const clampDomain = useCallback(
    (d: [number, number]): [number, number] => {
      const [b0, b1] = xBounds;
      const full = b1 - b0;
      if (!(full > 0)) return [b0, b1];
      let [lo, hi] = d;
      if (hi - lo < MIN_SPAN * Math.max(1, Math.abs(full))) {
        const mid = (lo + hi) / 2;
        lo = mid - MIN_SPAN;
        hi = mid + MIN_SPAN;
      }
      // не выходим за границы данных больше чем на полный диапазон
      if (hi - lo > full) return [b0, b1];
      if (lo < b0 - full) lo = b0 - full;
      if (hi > b1 + full) hi = b1 + full;
      return [lo, hi];
    },
    [xBounds],
  );

  // Зум колесом — с привязкой к позиции курсора (не пассивный слушатель,
  // чтобы блокировать прокрутку страницы только над графиком)
  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const rect = el.getBoundingClientRect();
      // Приближённая область построения: без левой оси и правого поля
      const left = 84;
      const right = 24;
      const w = Math.max(1, rect.width - left - right);
      const fx = Math.min(1, Math.max(0, (e.clientX - rect.left - left) / w));
      setXDomain((prev) => {
        const [lo, hi] = prev;
        const span = hi - lo;
        const anchor = lo + fx * span;
        const factor = e.deltaY < 0 ? ZOOM_IN : ZOOM_OUT;
        const newSpan = Math.min(Math.max(span * factor, MIN_SPAN), (xBounds[1] - xBounds[0]) * 1.0);
        return clampDomain([anchor - fx * newSpan, anchor + (1 - fx) * newSpan]);
      });
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, [clampDomain, xBounds]);

  // Панорама перетаскиванием
  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    panRef.current = { x0: e.clientX, dom0: [...xDomain] as [number, number] };
    setPanning(true);
    (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
  };
  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!panRef.current) return;
    const el = wrapRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const left = 84;
    const right = 24;
    const w = Math.max(1, rect.width - left - right);
    const dx = e.clientX - panRef.current.x0;
    const [lo, hi] = panRef.current.dom0;
    const span = hi - lo;
    const shift = (-dx / w) * span;
    setXDomain(clampDomain([lo + shift, hi + shift]));
  };
  const onPointerUp = () => {
    panRef.current = null;
    setPanning(false);
  };
  const onDoubleClick = () => setXDomain(xBounds);

  const toggleXLog = () => {
    const next: AxisScale = xScale === "linear" ? "log" : "linear";
    if (next === "log") {
      // логарифмическая ось требует положительной области
      setXDomain((d) => (d[0] <= 0 ? [Math.max(d[0], 1e-12), d[1]] : d));
    }
    setXScale(next);
  };

  return (
    <div className={cn("flex flex-col gap-1", fill && "h-full")}>
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
          <ZoomIn className="h-3.5 w-3.5" />
          <span>
            {t("chart.hint.wheel")} · {panning ? t("chart.hint.panActive") : t("chart.hint.pan")} · {t("chart.hint.reset")}
            {zoomHint ? ` · ${zoomHint}` : ""}
          </span>
        </div>
        <div className="flex items-center gap-1">
          {allowXLog && (
            <Button
              variant="outline"
              size="sm"
              className="h-7 px-2 text-[11px]"
              onClick={toggleXLog}
              aria-label={t("chart.scale.xAria")}
            >
              X: {xScale === "log" ? t("chart.scale.log") : t("chart.scale.lin")}
            </Button>
          )}
          {allowYLog && (
            <Button
              variant="outline"
              size="sm"
              className="h-7 px-2 text-[11px]"
              onClick={() => setYScale(yScale === "linear" ? "log" : "linear")}
              aria-label={t("chart.scale.yAria")}
            >
              Y: {yScale === "log" ? t("chart.scale.log") : t("chart.scale.lin")}
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            className="h-7 px-2 text-[11px]"
            onClick={() => {
              setXDomain(xBounds);
              setXScale("linear");
              setYScale("linear");
            }}
            aria-label={t("chart.resetAria")}
            title={t("chart.resetTitle")}
          >
            <Maximize2 className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>
      <div
        ref={wrapRef}
        className={cn(height, "select-none rounded-md", panning ? "cursor-grabbing" : "cursor-grab")}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerLeave={onPointerUp}
        onDoubleClick={onDoubleClick}
      >
        {children({
          xDomain,
          xScale,
          yScale: yScale as AxisScale,
        })}
      </div>
    </div>
  );
}
