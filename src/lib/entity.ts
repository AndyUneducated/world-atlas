import { ROUTE_COLORS, TERRITORY_COLOR } from "./emblems";
import type { AtlasData, Entity, Lang } from "./types";
import { displayName, shortName, t } from "./i18n";
import { linkPattern } from "./people";

export function accentColor(data: AtlasData, e: Entity): string | undefined {
  if (e.kind === "route") return e.color ?? ROUTE_COLORS[e.network ?? ""];
  if (e.kind === "party") return e.color;
  if (e.kind === "person") {
    // their party's colour where the party line links one, else their state's
    const party = [...(e.person?.party?.zh ?? "").matchAll(linkPattern())].map((m) => m[1]).find((id) => id.startsWith("pty_"));
    return (party && data.entities[party]?.color) || data.colors[e.state ?? ""] || TERRITORY_COLOR;
  }
  if (e.kind === "force") return e.force?.colour ?? data.colors[e.state ?? ""];
  if (e.kind === "order") return e.order?.ribbon?.[Math.floor((e.order.ribbon.length - 1) / 2)]?.color ?? data.colors[e.state ?? ""];
  if (e.subtype === "station") {
    const line = data.entities[e.lines?.[0] ?? ""];
    return line?.color ?? ROUTE_COLORS.intercity_rail;
  }
  if (e.kind === "place" || e.subtype === "dependency") return TERRITORY_COLOR;
  return data.colors[e.id];
}

/** A state that controls none of the land it claims: the government in exile. */
export const holdsNoLand = (e: Entity) => !!e.uncontrolled?.includes("area");

/** Breadcrumb chain from the outermost ancestor down to the entity itself. A state that holds no land is no
 * one's ancestor here. */
export function lineage(data: AtlasData, e: Entity): Entity[] {
  const chain = (e.ancestors ?? []).map((id) => data.entities[id]).filter((a) => a && !holdsNoLand(a)).reverse();
  const ward = e.ward ? data.entities[e.ward] : undefined;  // M247: a place's district or county, after its city
  return [...chain, ...(ward ? [ward] : []), e];
}

/** China and the United States, from the registry rather than drawn on the map. */
export const isRegistryCountry = (e: Entity) => e.id.startsWith("country:");

/** The islands of states (Ranova, Vedra): each region that is not a territory, by its root, with the states holding
 * land on it by numeric code — every country there but the government in exile, which holds none. */
export function islands(data: AtlasData): { root: Entity; states: Entity[] }[] {
  const states = Object.values(data.entities)
    .filter((e) => e.kind === "division" && e.subtype === "country" && !isRegistryCountry(e) && !holdsNoLand(e))
    .sort((a, b) => (a.codes?.numeric ?? "").localeCompare(b.codes?.numeric ?? ""));
  return data.manifest.regions.flatMap((r) => {
    const root = data.entities[r.id];
    if (!root || root.subtype === "dependency") return [];
    const [w, s, e, n] = r.bounds;
    const inside = (x: Entity) => !!x.center && x.center[0] >= w && x.center[0] <= e && x.center[1] >= s && x.center[1] <= n;
    return [{ root, states: states.filter(inside) }];
  });
}

/** An island's name: its own where the region is rooted on the island (Vedra). Ranova's region is rooted on the
 * state that claims all of it, and the data names no island there, so that one name comes from the strings. */
export function islandName(root: Entity, lang: Lang): string {
  return root.kind === "natural" ? displayName(root, lang) : t("ranovaIsland", lang);
}

export function pathLabel(data: AtlasData, e: Entity, lang: Lang): string {
  return lineage(data, e)
    .slice(0, -1)
    .filter((x) => x.kind === "division" && !isRegistryCountry(x))
    .map((x) => shortName(x, lang))
    .join(" · ");
}

/** A wonder's own name: on a line, that of the structure it is. */
export function wonderName(e: Entity, lang: Lang): string {
  const s = e.wonder?.structure;
  return (s && e.structures?.[s]?.names[lang]) || displayName(e, lang);
}

/** Chainage in the GB style, e.g. 12.4 km -> "K12+400". */
export function chainage(km: number): string {
  const m = Math.round(km * 1000);
  return `K${Math.floor(m / 1000)}+${String(m % 1000).padStart(3, "0")}`;
}
