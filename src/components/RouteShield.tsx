import { useMemo } from "react";
import { shieldUrl, type Signed } from "../lib/shields";

/** The route's road sign as drawn on the map, `height` tall, or less where that would make it wider than `maxWidth`. */
export function RouteShield({ entity, height = 22, maxWidth }: { entity: Signed; height?: number; maxWidth?: number }) {
  const s = useMemo(() => shieldUrl(entity), [entity]);
  if (!s) return null;
  const scale = Math.min(height / s.height, (maxWidth ?? Infinity) / s.width);
  return <img src={s.src} alt={entity.ref} height={s.height * scale} width={s.width * scale} draggable={false} />;
}
