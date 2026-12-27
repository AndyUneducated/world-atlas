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

const channels = (color: string) => {
  const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(color);
  if (!m) return null;
  const hex = m[1].length === 3 ? m[1].replace(/./g, "$&$&") : m[1];
  return [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
};

/** WCAG relative luminance of a colour written #rgb or #rrggbb; null for any other notation. */
function luminance(color: string): number | null {
  const rgb = channels(color)?.map((v) => (v / 255 <= 0.03928 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
  return rgb ? 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2] : null;
}

/** The colour of text set on an accent (M287): black or white, whichever contrasts more, which is never less than
 * 4.5:1. Accents run from white (an order's ribbon) to near black (a party), so neither suits them all. */
export function inkOn(accent: string): string {
  const l = luminance(accent);
  return l === null ? "var(--ui-on-accent)" : l > 0.179 ? "#000" : "#fff";
}

/** The card's panel and text colours by theme, as index.css has them (--ui-panel-solid, --ui-ink). */
const PANEL = { light: ["#ffffff", "#0f172a"], dark: ["#0d1320", "#e6edf7"] };

/** An accent as a small mark on the card (a heading's bar, the current tab, a figure's icon): itself, or mixed
 * towards the text colour where it would be lost on the card, as white is in the light theme and near black in
 * the dark one. */
export function accentMark(accent: string, theme: "light" | "dark"): string {
  const [panel, ink] = PANEL[theme];
  const [l, p] = [luminance(accent), luminance(panel)!];
  if (l === null || (Math.max(l, p) + 0.05) / (Math.min(l, p) + 0.05) >= 2) return accent;
  const [from, to] = [channels(accent)!, channels(ink)!];
  return `#${from.map((v, i) => Math.round(v * 0.55 + to[i] * 0.45).toString(16).padStart(2, "0")).join("")}`;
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

/** The state an organisation belongs to: the one it is based in, or that the city or province it is based in lies in;
 * in China and the United States the territory (M286). */
export function orgState(data: AtlasData, e: Entity): Entity | undefined {
  return e.ancestors?.map((id) => data.entities[id]).find((a) => a && (a.parent?.startsWith("country:") || (a.subtype === "country" && !isRegistryCountry(a))));
}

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
