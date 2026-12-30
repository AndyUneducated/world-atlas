import { lazy, Suspense, useState } from "react";
import { displayName, t } from "../lib/i18n";
import { ancestorsOf } from "../lib/read";
import type { AtlasData, Entity, PlateStyle } from "../lib/types";
import { useAtlas } from "../store";
import { Lightbox } from "./Lightbox";

const PlateArt = lazy(() => import("./PlateArt"));

/** The look of an entity's plate: its state's style, changed by what the state gives the nearest of the entity's
 * divisions (a territory of China has its own colours). Null where the state issues none. */
export function plateStyle(data: AtlasData, entity: Entity): PlateStyle | null {
  const chain = [entity, ...ancestorsOf(data, entity)];
  const plates = chain.flatMap((e) => ((e.kind === "division" || e.kind === "bloc") && e.plates ? [e.plates] : []))[0];
  if (!plates?.style) return null;
  const own = chain.find((e) => plates.styles?.[e.id]);
  return own ? { ...plates.style, ...plates.styles![own.id] } : plates.style;
}

/** A licence plate drawn whole, `size` px to the em (its height is about 1.6 em). A click opens it large, as a flag
 * opens (user's rule, 2026-12-29); `zoom={false}` for a plate inside something that is itself a button. */
export function LicencePlate({ data, entity, text, style, size = 19, zoom = true }: { data: AtlasData; entity: Entity; text: string; style?: Partial<PlateStyle>; size?: number; zoom?: boolean }) {
  const lang = useAtlas((s) => s.lang);
  const [open, setOpen] = useState(false);
  const base = plateStyle(data, entity);
  if (!base) return <span className="font-mono text-[13px] font-semibold text-ink">{text}</span>;
  const plain = <span className="font-mono text-[13px] font-semibold text-ink">{text}</span>;
  const art = (px: number) => (
    <Suspense fallback={plain}>
      <PlateArt text={text} style={{ ...base, ...style }} entity={entity} data={data} size={px} />
    </Suspense>
  );
  if (!zoom) {
    return (
      <span role="img" aria-label={text} className="inline-flex">
        {art(size)}
      </span>
    );
  }
  // a plate is at most about 9 em wide: as large as the window allows, up to 72 px to the em
  const large = Math.max(size, Math.min(72, (window.innerWidth - 64) / 9));
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} className="inline-flex cursor-zoom-in rounded-[0.2em] transition-transform hover:scale-[1.03]" aria-label={`${text} · ${t("enlarge", lang)}`}>
        {art(size)}
      </button>
      <Lightbox open={open} onClose={() => setOpen(false)} caption={`${displayName(entity, lang)} · ${text}`}>
        <span className="inline-flex drop-shadow-[0_12px_40px_rgba(0,0,0,0.45)]">{open && art(large)}</span>
      </Lightbox>
    </>
  );
}
