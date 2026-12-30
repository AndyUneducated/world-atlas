import clsx from "clsx";
import { lazy, Suspense } from "react";
import { TERRITORY_COLOR } from "../lib/emblems";
import { hasFlag } from "../lib/read";
import type { Entity } from "../lib/types";

type Props = { size: number; className?: string };

// The flags' art is a large share of the script, so it is loaded apart from the app, starting at once: the first
// flags are a plain cloth for the moment it takes, and every flag after that is drawn straight away.
const loadArt = () => import("./FlagArt");
const FlagArt = lazy(loadArt);
void loadArt().catch(() => {});

/** The cloth before its art has loaded: the plain territory colour in the usual 3:2 outline. */
function BlankFlag({ size, className }: Props) {
  return (
    <svg viewBox="-1 -1 62 42" width={size} height={(size * 2) / 3} className={className} role="img" aria-hidden>
      <rect width="60" height="40" rx="2.2" fill={TERRITORY_COLOR} stroke="#000" strokeOpacity="0.22" strokeWidth="0.8" />
    </svg>
  );
}

/** A territory's or city's flag, `size` wide and two-thirds as tall, with a light cloth shading. */
export function Flag(props: Props & { entity: Entity }) {
  return (
    <Suspense fallback={<BlankFlag size={props.size} className={props.className} />}>
      <FlagArt {...props} />
    </Suspense>
  );
}

/** The flag of a card that has one (src/lib/read/mark.ts flagOf), or nothing. */
export function Emblem(props: Props & { entity: Entity }) {
  return hasFlag(props.entity) ? <Flag {...props} /> : null;
}

/** A card in a list of states, cities, parties or bodies (M313): its flag, or, for a card that has none (a district,
 * a body without a flag), a dot. The one place that choice is made: a list says only how large the flag is and what
 * colour and size the dot is (`tint`: the card's own colour, or none for the list's plain grey). */
export function FlagOrDot({ entity, size, tint, dot = 2, className, dotClassName }: Props & { entity: Entity; tint?: string; dot?: 2 | 3; dotClassName?: string }) {
  if (hasFlag(entity)) return <Flag entity={entity} size={size} className={className} />;
  return <span className={clsx("shrink-0 rounded-full", dot === 3 ? "size-3" : "size-2", !tint && "bg-faint", dotClassName)} style={tint ? { background: tint } : undefined} />;
}
