import { useMemo } from "react";
import { shieldUrl } from "../lib/shields";
import type { Entity } from "../lib/types";

/** The route's road sign as drawn on the map, `height` tall, or less where that would make it wider than `maxWidth`. */
export function RouteShield({ entity, height = 22, maxWidth }: { entity: Entity; height?: number; maxWidth?: number }) {
  const s = useMemo(() => shieldUrl(entity), [entity]);
  if (!s) return null;
  const scale = Math.min(height / s.height, (maxWidth ?? Infinity) / s.width);
  return <img src={s.src} alt={entity.ref} height={s.height * scale} width={s.width * scale} draggable={false} />;
}
