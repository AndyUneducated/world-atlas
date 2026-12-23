import { lazy, Suspense } from "react";
import { TERRITORY_COLOR } from "../lib/emblems";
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

/** The flag of a country, territory, city, party or alliance, or null for everything else (districts, natural features). */
export function Emblem(props: Props & { entity: Entity }) {
  return hasEmblem(props.entity) ? <Flag {...props} /> : null;
}

export function hasEmblem(e: Entity) {
  return ((e.kind === "division" && (e.subtype === "dependency" || e.subtype === "locality" || e.subtype === "country")) || e.kind === "party" || e.kind === "bloc" || e.kind === "organization" || e.kind === "force") && !!e.flag;
}
