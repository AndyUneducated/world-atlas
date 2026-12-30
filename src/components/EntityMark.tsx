import { motion, useSpring } from "motion/react";
import { useState, type ReactNode } from "react";
import { BASE_URL } from "../lib/data";
import { inkOn } from "../lib/entity";
import { displayName, t } from "../lib/i18n";
import { accentColor, ATLAS_COLOR, markOf, type Mark } from "../lib/read";
import type { Entity, Lang } from "../lib/types";
import { useAtlas } from "../store";
import { Flag } from "./Emblem";
import { EntityIcon } from "./EntityIcon";
import { Lightbox, ZoomImage } from "./Lightbox";
import { RouteShield } from "./RouteShield";

/** Where a mark is drawn, which sets its size and nothing else: the head of the card, a search result, a row of the
 * explore panel, a line of a list inside a card. */
export type MarkSize = "head" | "result" | "row" | "inline";

/** The pale ground every logo stands on, in the light theme and the dark alike: a logo is drawn for paper. */
export const LOGO_PLATE = "#fbfaf7";

/** A ribbon bar: the stripes of an order's ribbon, side by side in their widths. */
export function RibbonBar({ ribbon, width = 30, height = 10 }: { ribbon: { color: string; w: number }[]; width?: number; height?: number }) {
  const total = ribbon.reduce((a, s) => a + s.w, 0);
  let x = 0;
  return (
    <svg width={width} height={height} viewBox={`0 0 ${total} 10`} preserveAspectRatio="none" className="shrink-0 rounded-[2px] shadow-[0_0_0_0.5px_rgba(0,0,0,0.35)]" aria-hidden>
      {ribbon.map((s, i) => {
        const r = <rect key={i} x={x} y={0} width={s.w + 0.02} height={10} fill={s.color} />;
        x += s.w;
        return r;
      })}
    </svg>
  );
}

/** An entity's flag, large, over the page: from the flag section or the mark at the head of the card. */
export function FlagLightbox({ entity, lang, open, onClose }: { entity: Entity; lang: Lang; open: boolean; onClose: () => void }) {
  return (
    <Lightbox open={open} onClose={onClose} caption={displayName(entity, lang)}>
      <Flag entity={entity} size={Math.min(window.innerWidth - 48, 720)} className="drop-shadow-[0_12px_40px_rgba(0,0,0,0.45)]" />
    </Lightbox>
  );
}

/** Emblem holder that leans towards the pointer and glows in the entity colour. */
function TiltBadge({ glow, children }: { glow: string; children: ReactNode }) {
  const rx = useSpring(0, { stiffness: 260, damping: 18 });
  const ry = useSpring(0, { stiffness: 260, damping: 18 });
  const onMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    ry.set(((e.clientX - r.left) / r.width - 0.5) * 26);
    rx.set(-((e.clientY - r.top) / r.height - 0.5) * 26);
  };
  return (
    <div className="relative shrink-0" onPointerMove={onMove} onPointerLeave={() => (rx.set(0), ry.set(0))}>
      <div className="absolute inset-1 rounded-full opacity-50 blur-xl" style={{ background: glow }} />
      <motion.div
        initial={{ scale: 0.6, rotate: -10, opacity: 0 }}
        animate={{ scale: 1, rotate: 0, opacity: 1 }}
        transition={{ type: "spring", stiffness: 300, damping: 16, delay: 0.05 }}
        style={{ rotateX: rx, rotateY: ry, transformPerspective: 380 }}
        className="relative"
      >
        {children}
      </motion.div>
    </div>
  );
}

/** A company's logo mark on its pale tile, `size` px square. */
function LogoTile({ src, size, className }: { src: string; size: number; className?: string }) {
  return (
    <span className={`inline-grid shrink-0 place-items-center ${className ?? ""}`} style={{ width: size, height: size, background: LOGO_PLATE, borderRadius: size * 0.22 }}>
      <img src={`${BASE_URL}${src}`} alt="" width={size * 0.76} height={size * 0.76} loading="lazy" draggable={false} />
    </span>
  );
}

/** A flag at the head of a card, leaning towards the pointer; a click opens it large. */
export function HeadFlag({ entity, glow }: { entity: Entity; glow: string }) {
  const lang = useAtlas((s) => s.lang);
  const [open, setOpen] = useState(false);
  return (
    <>
      <button onClick={() => setOpen(true)} className="shrink-0 cursor-zoom-in" aria-label={t("enlarge", lang)}>
        <TiltBadge glow={glow}>
          <Flag entity={entity} size={64} className="drop-shadow-[0_6px_14px_rgba(0,0,0,0.35)]" />
        </TiltBadge>
      </button>
      <FlagLightbox entity={entity} lang={lang} open={open} onClose={() => setOpen(false)} />
    </>
  );
}

/** A bar in a line's colour: the mark of a railway or metro line. */
function LineBar({ color, width, height }: { color: string; width: number; height: number }) {
  return <span className="block shrink-0 rounded-full" style={{ width, height, background: color }} />;
}

/** A road's number on a plate: the mark of a numbered road that has no shield. The number breaks at its hyphen
 * where the plate is narrower than it. */
function NumberPlate({ text, className }: { text: string; className: string }) {
  return <span className={`block rounded border border-line text-center font-medium text-muted ${className}`}>{text}</span>;
}

/** The mark at the head of a card: the largest, and the one that opens large (a portrait, a medal, an insignia, a flag). */
function HeadMark({ entity, mark, accent }: { entity: Entity; mark: Mark; accent: string }) {
  const lang = useAtlas((s) => s.lang);
  const caption = displayName(entity, lang);
  const zoom = "shrink-0 cursor-zoom-in transition-transform duration-200 hover:scale-[1.03]";
  const tile = "mt-1 grid size-12 shrink-0 place-items-center rounded-2xl shadow-sm";
  switch (mark.type) {
    case "portrait": {
      // 3:4; large: the picture's own 768×1024 at most, fitted inside the window (the card shows the same file, scaled down)
      const big = Math.min(768, window.innerWidth - 48, ((window.innerHeight - 96) * 3) / 4);
      return (
        <ZoomImage src={`${BASE_URL}${mark.src}`} caption={caption} className={zoom} thumb={{ width: 72, height: 96, lazy: true, className: "rounded-xl object-cover shadow-md" }} large={{ width: big, height: (big * 4) / 3 }} />
      );
    }
    case "medal": {
      const big = Math.min(768, window.innerWidth - 48, window.innerHeight - 96);
      return <ZoomImage src={`${BASE_URL}${mark.src}`} caption={caption} className={zoom} thumb={{ width: 72, height: 72, lazy: true, className: "rounded-xl object-cover shadow-md" }} large={{ width: big, height: big }} />;
    }
    case "insignia": {
      const big = Math.min(520, window.innerHeight - 140, (window.innerWidth - 48) * 1.2);
      return (
        <ZoomImage
          src={`${BASE_URL}${mark.src}`}
          caption={caption}
          className="shrink-0 cursor-zoom-in transition-transform duration-200 hover:scale-[1.04]"
          thumb={{ width: 60, height: 72, className: "drop-shadow-[0_6px_14px_rgba(0,0,0,0.3)]" }}
          large={{ width: big / 1.2, height: big, className: "drop-shadow-[0_12px_40px_rgba(0,0,0,0.45)]" }}
        />
      );
    }
    case "logo":
      return <LogoTile src={mark.src} size={56} className="mt-1 drop-shadow-[0_4px_10px_rgba(0,0,0,0.3)]" />;
    case "flag":
      return <HeadFlag entity={mark.of} glow={accent} />;
    case "shield":
      return (
        <span className="mt-1 grid h-12 shrink-0 place-items-center drop-shadow-[0_3px_8px_rgba(0,0,0,0.25)]">
          <RouteShield entity={mark.of} height={44} />
        </span>
      );
    case "line":
      return (
        <span className={tile} style={{ background: `color-mix(in srgb, ${accent} 16%, transparent)` }}>
          <LineBar color={accent} width={30} height={7} />
        </span>
      );
    case "number":
      return <NumberPlate text={mark.ref} className="mt-1 px-2 py-1.5 text-[13px] whitespace-nowrap" />;
    case "icon":
      return (
        <span className={tile} style={{ background: `linear-gradient(135deg, ${accent}, color-mix(in srgb, ${accent} 73%, transparent))`, color: inkOn(accent) }}>
          <EntityIcon entity={entity} className="size-5" />
        </span>
      );
  }
}

/** The three small sizes. Each has a column of one width for every kind of mark, so the names beside the marks line
 * up whatever is listed (`inline`, a mark in a line of text, takes its own width), and how large each kind is drawn
 * in it; a shield wider than the column is drawn smaller to fit. */
const SMALL = {
  result: { box: "grid size-9 shrink-0 place-items-center", column: 36, thumb: 34, insignia: 26, ribbon: [28, 10], logo: 32, flag: 32, shield: 24, bar: [24, 6], plate: "w-9 py-0.5 text-[8px] leading-[1.15] tracking-tight break-normal", tile: "grid size-9 place-items-center rounded-xl", icon: "size-[18px]" },
  row: { box: "grid w-9 shrink-0 place-items-center", column: 36, thumb: 26, insignia: 20, ribbon: [24, 9], logo: 24, flag: 22, shield: 22, bar: [24, 6], plate: "w-9 py-px text-[8px] leading-[1.15] tracking-tight break-normal", tile: "grid size-7 place-items-center rounded-lg", icon: "size-3.5" },
  inline: { box: "inline-grid shrink-0 place-items-center", column: 28, thumb: 16, insignia: 14, ribbon: [22, 8], logo: 16, flag: 16, shield: 14, bar: [14, 4], plate: "px-1 text-[10px] leading-tight whitespace-nowrap", tile: "", icon: "size-3.5" },
} as const;

/** A card's mark (M312): which one is `markOf`'s to say (src/lib/read/mark.ts), the same on every surface; `size`
 * is the surface's. The icon of a type and the bar of a line are drawn in the card's colour. */
export function EntityMark({ entity, size }: { entity: Entity; size: MarkSize }) {
  const accent = useAccent(entity);
  const mark = markOf(entity);
  if (size === "head") return <HeadMark entity={entity} mark={mark} accent={accent} />;
  const s = SMALL[size];
  const draw = (): ReactNode => {
    switch (mark.type) {
      case "portrait":
        return <img src={`${BASE_URL}${mark.thumb}`} alt="" loading="lazy" decoding="async" width={s.thumb} height={s.thumb} className="rounded-full" />;
      case "insignia":
        return <img src={`${BASE_URL}${mark.src}`} alt="" loading="lazy" width={s.insignia} height={Math.round(s.insignia * 1.2)} />;
      case "medal":
        return <RibbonBar ribbon={mark.ribbon} width={s.ribbon[0]} height={s.ribbon[1]} />;
      case "logo":
        return <LogoTile src={mark.src} size={s.logo} />;
      case "flag":
        return <Flag entity={mark.of} size={s.flag} />;
      case "shield":
        return <RouteShield entity={mark.of} height={s.shield} maxWidth={s.column} />;
      case "line":
        return <LineBar color={accent} width={s.bar[0]} height={s.bar[1]} />;
      case "number":
        return <NumberPlate text={mark.ref} className={s.plate} />;
      case "icon":
        return s.tile ? (
          <span className={s.tile} style={{ background: `color-mix(in srgb, ${accent} 14%, transparent)`, color: accent }}>
            <EntityIcon entity={entity} className={s.icon} />
          </span>
        ) : (
          <EntityIcon entity={entity} className={s.icon} />
        );
    }
  };
  return <span className={s.box}>{draw()}</span>;
}

/** A card's colour (`accentColor`), for a component that is handed a card and not the data. */
export function useAccent(entity: Entity): string {
  const data = useAtlas((s) => s.data);
  return data ? accentColor(data, entity) : ATLAS_COLOR;
}
