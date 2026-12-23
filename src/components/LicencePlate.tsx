import { lazy, Suspense } from "react";
import type { AtlasData, Entity, PlateStyle } from "../lib/types";

const PlateArt = lazy(() => import("./PlateArt"));

/** The look of an entity's plate: its state's style, changed by what the state gives the nearest of the entity's
 * divisions (a territory of China has its own colours). Null where the state issues none. */
export function plateStyle(data: AtlasData, entity: Entity): PlateStyle | null {
  const chain = [entity, ...(entity.ancestors ?? []).map((id) => data.entities[id])].filter(Boolean);
  const plates = chain.find((e) => e.plates)?.plates;
  if (!plates?.style) return null;
  const own = chain.find((e) => plates.styles?.[e.id]);
  return own ? { ...plates.style, ...plates.styles![own.id] } : plates.style;
}

/** A licence plate drawn whole, `size` px to the em (its height is about 1.6 em). */
export function LicencePlate({ data, entity, text, style, size = 19 }: { data: AtlasData; entity: Entity; text: string; style?: Partial<PlateStyle>; size?: number }) {
  const base = plateStyle(data, entity);
  if (!base) return <span className="font-mono text-[13px] font-semibold text-ink">{text}</span>;
  return (
    <span role="img" aria-label={text} className="inline-flex">
      <Suspense fallback={<span className="font-mono text-[13px] font-semibold text-ink">{text}</span>}>
        <PlateArt text={text} style={{ ...base, ...style }} entity={entity} data={data} size={size} />
      </Suspense>
    </span>
  );
}
