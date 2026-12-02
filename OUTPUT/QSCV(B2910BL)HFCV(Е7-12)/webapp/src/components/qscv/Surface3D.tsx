"use client";
/**
 * 3D-поверхность C_p(V, f) на <canvas> — воспроизведение графика из
 * inbox/APD_LAYER (mpl_toolkits.mplot3d: plot_surface, cmap viridis,
 * красный срез 1 МГц). Ортогональная проекция (azim/elev как в matplotlib),
 * алгоритм художника по глубине четырёхугольников, ламбертово затенение по
 * нормалям, оси с делениями и подписями, вращение перетаскиванием, зум
 * колесом, сброс двойным щелчком. Внешних зависимостей нет.
 */
import { useCallback, useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import { Maximize2, ZoomIn } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useI18n } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export interface Surface3DProps {
  /** сетка по X (напр. V, В) */
  xs: number[];
  /** сетка по Y (напр. lg f, Гц) */
  ys: number[];
  /** Z[i][j] — высота поверхности */
  z: number[][];
  /** индекс строки-среза (по Y), рисуется красной линией на поверхности */
  sliceJ?: number | null;
  /** подпись среза для легенды (оси — подписи передаются родителем, уже переведённые) */
  sliceLabel?: string;
  xLabel: string;
  yLabel: string;
  zLabel: string;
  /** тики осей: [шаг X, шаг Y, шаг Z] (0 — авто) */
  xTick?: number;
  yTick?: number;
  zTick?: number;
  className?: string;
  dark?: boolean;
}

/** Контрольные точки viridis (matplotlib, 5 якорей). */
const VIRIDIS: [number, number, number][] = [
  [0.251, 0.000, 0.647], // #440154
  [0.231, 0.318, 0.545], // #3b528b
  [0.130, 0.570, 0.549], // #21918c
  [0.369, 0.788, 0.384], // #5ec962
  [0.992, 0.906, 0.145], // #fde725
];

function viridis(t: number): [number, number, number] {
  const k = Math.min(1, Math.max(0, t)) * (VIRIDIS.length - 1);
  const i = Math.min(VIRIDIS.length - 2, Math.floor(k));
  const f = k - i;
  const a = VIRIDIS[i];
  const b = VIRIDIS[i + 1];
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
}

/** «Красивый» шаг делений оси. */
function niceStep(span: number, target = 6): number {
  if (!(span > 0) || !Number.isFinite(span)) return 1;
  const raw = span / target;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / mag;
  const mult = norm >= 5 ? 5 : norm >= 2.5 ? 5 : norm >= 2 ? 2 : 1;
  return mult * mag;
}

function fmtTick(v: number, step: number): string {
  const dec = Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
  if (Math.abs(v) < step * 1e-6) v = 0;
  return v.toFixed(Math.min(6, dec));
}

export default function Surface3D({
  xs,
  ys,
  z,
  sliceJ = null,
  sliceLabel,
  xLabel,
  yLabel,
  zLabel,
  xTick = 0,
  yTick = 0,
  zTick = 0,
  className,
  dark = false,
}: Surface3DProps) {
  const { t } = useI18n();
  const wrapRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const [view, setView] = useState({ azim: -60, elev: 22.5, zoom: 1 });
  const dragRef = useRef<{ x: number; y: number; azim: number; elev: number } | null>(null);
  const [dragging, setDragging] = useState(false);

  // Размер холста — ResizeObserver (без setState в эффекте: обсервер — внешний стор)
  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      const r = entries[0].contentRect;
      setSize({ w: Math.max(1, Math.round(r.width)), h: Math.max(1, Math.round(r.height)) });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas || size.w < 40 || size.h < 40 || xs.length < 2 || ys.length < 2) return;
    const sliceText = sliceLabel ?? t("chart.surface.slice");
    const dpr = Math.min(2, globalThis.devicePixelRatio || 1);
    canvas.width = Math.round(size.w * dpr);
    canvas.height = Math.round(size.h * dpr);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, size.w, size.h);

    const C = {
      bg: dark ? "#101014" : "#FFFFFF",
      pane: dark ? "rgba(140,140,150,0.10)" : "rgba(120,120,130,0.08)",
      grid: dark ? "rgba(150,150,160,0.22)" : "rgba(120,120,130,0.22)",
      frame: dark ? "#52525b" : "#a1a1aa",
      text: dark ? "#d4d4d8" : "#3f3f46",
      textDim: dark ? "#8b8b93" : "#71717a",
      slice: "#DC2626",
    };

    // ---- нормировка в куб [-0.5, 0.5] (равные осевые масштабы) ----
    const x0 = xs[0];
    const x1 = xs[xs.length - 1];
    const y0 = ys[0];
    const y1 = ys[ys.length - 1];
    let zmin = Number.POSITIVE_INFINITY;
    let zmax = Number.NEGATIVE_INFINITY;
    for (const row of z) for (const v of row) {
      if (Number.isFinite(v)) {
        if (v < zmin) zmin = v;
        if (v > zmax) zmax = v;
      }
    }
    if (!Number.isFinite(zmin) || !Number.isFinite(zmax) || zmax <= zmin) {
      zmin -= 0.5;
      zmax += 0.5;
    }
    const spanX = Math.max(1e-12, x1 - x0);
    const spanY = Math.max(1e-12, y1 - y0);
    const spanZ = Math.max(1e-12, zmax - zmin);
    const nx = (v: number) => (v - (x0 + x1) / 2) / spanX;
    const ny = (v: number) => (v - (y0 + y1) / 2) / spanY;
    const nz = (v: number) => (v - (zmin + zmax) / 2) / spanZ;

    // ---- камера: направление d, право/верх; ортогональная проекция ----
    const az = (view.azim * Math.PI) / 180;
    const el = (view.elev * Math.PI) / 180;
    const dx = Math.cos(el) * Math.cos(az);
    const dy = Math.cos(el) * Math.sin(az);
    const dz = Math.sin(el);
    // right = normalize(z_world × d); up = d × right
    let rx = -dy;
    let ry = dx;
    let rz = 0;
    const rl = Math.hypot(rx, ry, rz) || 1;
    rx /= rl;
    ry /= rl;
    rz /= rl;
    const ux = dy * rz - dz * ry;
    const uy = dz * rx - dx * rz;
    const uz = dx * ry - dy * rx;

    const cx = size.w / 2;
    const cy = size.h / 2;
    const scale = (Math.min(size.w, size.h) * 0.82 * view.zoom) / 1.55;
    const proj = (px: number, py: number, pz: number) => {
      const sx = (px * rx + py * ry + pz * rz) * scale + cx;
      const sy = -(px * ux + py * uy + pz * uz) * scale + cy;
      const depth = px * dx + py * dy + pz * dz;
      return { sx, sy, depth };
    };

    // ---- нормали и цвет четырёхугольников ----
    const nxV = xs.length;
    const nyV = ys.length;
    const stepX = Math.max(1, Math.floor(nxV / 50)); // прореживание сетки (как в источнике)
    const stepY = Math.max(1, Math.floor(nyV / 25));
    type Item = { depth: number; draw: () => void };
    const items: Item[] = [];

    // свет для ламбертова затенения (как LightSource matplotlib: азимут -45°)
    const lx = Math.cos(Math.PI / 4) * 0.7;
    const ly = -Math.sin(Math.PI / 4) * 0.7;
    const lz = 0.14;

    for (let i = 0; i + stepX < nxV; i += stepX) {
      for (let j = 0; j + stepY < nyV; j += stepY) {
        const i2 = Math.min(nxV - 1, i + stepX);
        const j2 = Math.min(nyV - 1, j + stepY);
        const ax = xs[i];
        const bx = xs[i2];
        const ay = ys[j];
        const by = ys[j2];
        const za = z[i][j];
        const zb = z[i2][j];
        const zc = z[i2][j2];
        const zd = z[i][j2];
        if (!Number.isFinite(za) || !Number.isFinite(zb) || !Number.isFinite(zc) || !Number.isFinite(zd)) continue;
        // углы в нормированных координатах
        const pA = [nx(ax), ny(ay), nz(za)];
        const pB = [nx(bx), ny(ay), nz(zb)];
        const pC = [nx(bx), ny(by), nz(zc)];
        const pD = [nx(ax), ny(by), nz(zd)];
        // нормаль = cross(B−A, D−A)
        const u = [pB[0] - pA[0], pB[1] - pA[1], pB[2] - pA[2]];
        const v = [pD[0] - pA[0], pD[1] - pA[1], pD[2] - pA[2]];
        let n0 = u[1] * v[2] - u[2] * v[1];
        let n1 = u[2] * v[0] - u[0] * v[2];
        let n2 = u[0] * v[1] - u[1] * v[0];
        const nl = Math.hypot(n0, n1, n2) || 1;
        n0 /= nl;
        n1 /= nl;
        n2 /= nl;
        if (n2 < 0) {
          n0 = -n0;
          n1 = -n1;
          n2 = -n2;
        }
        const lam = Math.max(0, n0 * lx + n1 * ly + n2 * lz);
        const shade = 0.42 + 0.58 * lam;
        const tNorm = ((za + zb + zc + zd) / 4 - zmin) / spanZ;
        const [r, g, b] = viridis(tNorm);
        const fill = `rgb(${Math.round(255 * r * shade)},${Math.round(255 * g * shade)},${Math.round(255 * b * shade)})`;
        const sA = proj(pA[0], pA[1], pA[2]);
        const sB = proj(pB[0], pB[1], pB[2]);
        const sC = proj(pC[0], pC[1], pC[2]);
        const sD = proj(pD[0], pD[1], pD[2]);
        const depth = (sA.depth + sB.depth + sC.depth + sD.depth) / 4;
        items.push({
          depth,
          draw: () => {
            ctx.beginPath();
            ctx.moveTo(sA.sx, sA.sy);
            ctx.lineTo(sB.sx, sB.sy);
            ctx.lineTo(sC.sx, sC.sy);
            ctx.lineTo(sD.sx, sD.sy);
            ctx.closePath();
            ctx.fillStyle = fill;
            ctx.fill();
            if (stepX <= 2 || stepY <= 2) {
              ctx.strokeStyle = fill;
              ctx.lineWidth = 0.5;
              ctx.stroke();
            }
          },
        });
      }
    }

    // ---- стены-панели: пол + две задние (как panes mplot3d) ----
    // дальнейшая от камеры X-стена и Y-стена
    const xBack = dx > 0 ? x0 : x1;
    const yBack = dy > 0 ? y0 : y1;
    const walls: { pts: [number, number, number][] }[] = [
      {
        pts: [
          [x0, y0, zmin],
          [x1, y0, zmin],
          [x1, y1, zmin],
          [x0, y1, zmin],
        ],
      }, // пол
      {
        pts: [
          [xBack, y0, zmin],
          [xBack, y1, zmin],
          [xBack, y1, zmax],
          [xBack, y0, zmax],
        ],
      }, // X-стена
      {
        pts: [
          [x0, yBack, zmin],
          [x1, yBack, zmin],
          [x1, yBack, zmax],
          [x0, yBack, zmax],
        ],
      }, // Y-стена
    ];
    const wallPts = walls.map((w) => w.pts.map((p) => proj(nx(p[0]), ny(p[1]), nz(p[2]))));
    // стены всегда позади поверхности — рисуем первыми
    for (const wp of wallPts) {
      ctx.beginPath();
      ctx.moveTo(wp[0].sx, wp[0].sy);
      for (let i = 1; i < wp.length; i++) ctx.lineTo(wp[i].sx, wp[i].sy);
      ctx.closePath();
      ctx.fillStyle = C.pane;
      ctx.fill();
      ctx.strokeStyle = C.grid;
      ctx.lineWidth = 1;
      ctx.stroke();
    }

    // ---- деления и подписи осей ----
    const tx = xTick || niceStep(spanX);
    const ty = yTick || niceStep(spanY);
    const tz = zTick || niceStep(spanZ);
    ctx.font = "10px ui-sans-serif, system-ui, sans-serif";
    ctx.fillStyle = C.textDim;
    ctx.strokeStyle = C.grid;
    ctx.lineWidth = 1;
    // X: по полу на дальней Y-кромке
    for (let v = Math.ceil(x0 / tx) * tx; v <= x1 + tx * 1e-9; v += tx) {
      const p = proj(nx(v), ny(yBack), nz(zmin));
      ctx.beginPath();
      ctx.moveTo(p.sx, p.sy);
      ctx.lineTo(p.sx, p.sy + 5);
      ctx.stroke();
      ctx.textAlign = "center";
      ctx.fillText(fmtTick(v, tx), p.sx, p.sy + 16);
    }
    // Y: по полу на дальней X-кромке
    for (let v = Math.ceil(y0 / ty) * ty; v <= y1 + ty * 1e-9; v += ty) {
      const p = proj(nx(xBack), ny(v), nz(zmin));
      ctx.beginPath();
      ctx.moveTo(p.sx, p.sy);
      ctx.lineTo(p.sx, p.sy + 5);
      ctx.stroke();
      ctx.textAlign = "center";
      ctx.fillText(fmtTick(v, ty), p.sx, p.sy + 16);
    }
    // Z: вертикаль на заднем углу
    const zCornerX = xBack;
    const zCornerY = yBack;
    for (let v = Math.ceil(zmin / tz) * tz; v <= zmax + tz * 1e-9; v += tz) {
      const p = proj(nx(zCornerX), ny(zCornerY), nz(v));
      ctx.beginPath();
      ctx.moveTo(p.sx, p.sy);
      ctx.lineTo(p.sx - 5, p.sy);
      ctx.stroke();
      ctx.textAlign = "right";
      ctx.fillText(fmtTick(v, tz), p.sx - 8, p.sy + 3);
    }

    // ---- заголовки осей ----
    ctx.fillStyle = C.text;
    ctx.font = "11px ui-sans-serif, system-ui, sans-serif";
    const pXm = proj(nx((x0 + x1) / 2), ny(yBack), nz(zmin));
    ctx.textAlign = "center";
    ctx.fillText(xLabel, pXm.sx, pXm.sy + 30);
    const pYm = proj(nx(xBack), ny((y0 + y1) / 2), nz(zmin));
    ctx.textAlign = "center";
    ctx.fillText(yLabel, pYm.sx + 6, pYm.sy + 30);
    const pZm = proj(nx(zCornerX), ny(zCornerY), nz((zmin + zmax) / 2));
    ctx.save();
    ctx.translate(pZm.sx - 34, pZm.sy);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillText(zLabel, 0, 0);
    ctx.restore();

    // ---- поверхность: сортировка по глубине и отрисовка (алгоритм художника) ----
    items.sort((a, b) => b.depth - a.depth);

    // ---- красный срез: линия на поверхности (в общем списке глубин) ----
    if (sliceJ !== null && sliceJ >= 0 && sliceJ < ys.length) {
      const j = sliceJ;
      const lift = 0.012; // приподнять к камере, чтобы не тонуть в поверхности
      const pts: { sx: number; sy: number; depth: number }[] = [];
      for (let i = 0; i < nxV; i++) {
        const zv = z[i][j];
        if (!Number.isFinite(zv)) continue;
        const px = nx(xs[i]) + dx * lift;
        const py = ny(ys[j]) + dy * lift;
        const pz = nz(zv) + dz * lift;
        pts.push(proj(px, py, pz));
      }
      for (let k = 0; k + 1 < pts.length; k++) {
        const a = pts[k];
        const b = pts[k + 1];
        const depth = (a.depth + b.depth) / 2;
        items.push({
          depth,
          draw: () => {
            ctx.beginPath();
            ctx.moveTo(a.sx, a.sy);
            ctx.lineTo(b.sx, b.sy);
            ctx.strokeStyle = C.slice;
            ctx.lineWidth = 2.5;
            ctx.stroke();
          },
        });
      }
      items.sort((a, b) => b.depth - a.depth);
    }

    for (const it of items) it.draw();

    // ---- легенда ----
    const legY = 14;
    ctx.font = "11px ui-sans-serif, system-ui, sans-serif";
    ctx.fillStyle = C.slice;
    ctx.fillRect(10, legY - 5, 22, 3);
    ctx.fillStyle = C.text;
    ctx.textAlign = "left";
    ctx.fillText(sliceText, 38, legY + 2);
    const [vr, vg, vb] = viridis(0.7);
    ctx.fillStyle = `rgb(${Math.round(255 * vr)},${Math.round(255 * vg)},${Math.round(255 * vb)})`;
    ctx.fillRect(10, legY + 12, 22, 6);
    ctx.fillStyle = C.textDim;
    ctx.fillText(t("chart.surface.colorLegend"), 38, legY + 19);
  }, [xs, ys, z, sliceJ, sliceLabel, xLabel, yLabel, zLabel, xTick, yTick, zTick, view, size, dark, t]);

  useEffect(() => {
    draw();
  }, [draw]);

  // ---- взаимодействие: перетаскивание — вращение, колесо — зум ----
  const onPointerDown = (e: ReactPointerEvent<HTMLDivElement>) => {
    (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
    dragRef.current = { x: e.clientX, y: e.clientY, azim: view.azim, elev: view.elev };
    setDragging(true);
  };
  const onPointerMove = (e: ReactPointerEvent<HTMLDivElement>) => {
    const d = dragRef.current;
    if (!d) return;
    const dAz = (e.clientX - d.x) * 0.45;
    const dEl = (-e.clientY + d.y) * 0.45;
    setView((v) => ({
      ...v,
      azim: d.azim + dAz,
      elev: Math.min(85, Math.max(-85, d.elev + dEl)),
    }));
  };
  const onPointerUp = () => {
    dragRef.current = null;
    setDragging(false);
  };
  const onWheel = (e: React.WheelEvent<HTMLDivElement>) => {
    const factor = e.deltaY < 0 ? 1.12 : 0.9;
    setView((v) => ({ ...v, zoom: Math.min(3, Math.max(0.45, v.zoom * factor)) }));
  };

  return (
    <div className={cn("flex h-full min-h-0 flex-col gap-1", className)}>
      <div className="flex shrink-0 items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
          <ZoomIn className="h-3.5 w-3.5" />
          <span>
            {dragging ? t("chart.surface.hintRotActive") : t("chart.surface.hintRot")} · {t("chart.hint.wheel")} ·{" "}
            {t("chart.hint.reset")}
          </span>
        </div>
        <Button
          variant="outline"
          size="sm"
          className="h-7 px-2 text-[11px]"
          onClick={() => setView({ azim: -60, elev: 22.5, zoom: 1 })}
          aria-label={t("chart.surface.resetAria")}
          title={t("chart.surface.resetTitle")}
        >
          <Maximize2 className="h-3.5 w-3.5" />
        </Button>
      </div>
      <div
        ref={wrapRef}
        className={cn(
          "relative min-h-0 flex-1 touch-none select-none rounded-md border",
          dragging ? "cursor-grabbing" : "cursor-grab",
        )}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerLeave={onPointerUp}
        onWheel={onWheel}
        onDoubleClick={() => setView({ azim: -60, elev: 22.5, zoom: 1 })}
        role="img"
        aria-label={t("chart.surface.aria", {
          z: zLabel,
          x: xLabel,
          y: yLabel,
          slice: sliceLabel ?? t("chart.surface.slice"),
        })}
      >
        <canvas ref={canvasRef} className="h-full w-full" style={{ display: "block" }} />
      </div>
    </div>
  );
}
