import { useAtlas, useCursor } from "../store";

const NICE = [1, 2, 5];

/** The bar is at most this wide. */
const SCALE_MAX_PX = 96;

function scaleBar(metersPerPixel: number) {
  if (!metersPerPixel) return { px: 0, label: "" };
  const maxM = metersPerPixel * SCALE_MAX_PX;
  const pow = 10 ** Math.floor(Math.log10(maxM));
  const step = [...NICE].reverse().find((n) => n * pow <= maxM) ?? 1;
  const m = step * pow;
  return { px: m / metersPerPixel, label: m >= 1000 ? `${m / 1000} km` : `${m} m` };
}

function dms(v: number, pos: string, neg: string) {
  const total = Math.round(Math.abs(v) * 3600);
  const d = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return `${d}°${String(m).padStart(2, "0")}′${String(s).padStart(2, "0")}″${v >= 0 ? pos : neg}`;
}

/** Scale bar and cursor coordinates, behind one display toggle. */
export function StatusBar() {
  const shown = useAtlas((s) => s.display.scalePosition);
  return shown ? <StatusBarShown /> : null;
}

/** Follows the cursor and the scale only while shown: hidden, the map's moves re-render nothing here. */
function StatusBarShown() {
  const lngLat = useCursor((s) => s.lngLat);
  const metersPerPixel = useCursor((s) => s.metersPerPixel);
  const bar = scaleBar(metersPerPixel);

  return (
    <div className="glass pointer-events-auto flex h-8 items-center gap-3 rounded-full px-3 text-[11px] text-muted tabular-nums">
      <span className="flex items-center gap-2">
        <span className="relative h-1.5 border-x border-b border-current transition-[width] duration-150" style={{ width: bar.px }} />
        {bar.label}
      </span>
      <span className="h-3 w-px bg-line" />
      <span>{lngLat ? `${dms(lngLat[1], "N", "S")}  ${dms(lngLat[0], "E", "W")}` : "—"}</span>
    </div>
  );
}
