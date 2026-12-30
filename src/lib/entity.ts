import type { AtlasData, CardOf, Entity, Lang } from "./types";
import { displayName, t } from "./i18n";
import { holdsNoLand, isRegistryCountry } from "./read/belong";
import { extentOf, isA } from "./read/kind";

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

/** The islands of states (Ranova, Vedra): each region that is not a territory, by its root, with the states holding
 * land on it by numeric code — every country there but the government in exile, which holds none. */
export function islands(data: AtlasData): { root: Entity; states: Entity[] }[] {
  const states = Object.values(data.entities)
    .filter((e): e is CardOf<"division"> => isA(e, "division", "country") && !isRegistryCountry(e) && !holdsNoLand(e))
    .sort((a, b) => (a.codes.numeric ?? "").localeCompare(b.codes.numeric ?? ""));
  return data.manifest.regions.flatMap((r) => {
    const root = data.entities[r.id];
    if (!root || isA(root, "division", "dependency")) return [];
    const [w, s, e, n] = r.bounds;
    const inside = (x: Entity) => {
      const c = extentOf(x)?.center;
      return !!c && c[0] >= w && c[0] <= e && c[1] >= s && c[1] <= n;
    };
    return [{ root, states: states.filter(inside) }];
  });
}

/** An island's name: its own where the region is rooted on the island (Vedra). Ranova's region is rooted on the
 * state that claims all of it, and the data names no island there, so that one name comes from the strings. */
export function islandName(root: Entity, lang: Lang): string {
  return root.kind === "natural" ? displayName(root, lang) : t("ranovaIsland", lang);
}

/** A wonder's own name: on a line, that of the structure it is. */
export function wonderName(e: Entity, lang: Lang): string {
  const s = e.kind === "route" ? e.wonder?.structure : undefined;
  return (e.kind === "route" && s && e.structures?.[s]?.names[lang]) || displayName(e, lang);
}

/** Chainage in the GB style, e.g. 12.4 km -> "K12+400". */
export function chainage(km: number): string {
  const m = Math.round(km * 1000);
  return `K${Math.floor(m / 1000)}+${String(m % 1000).padStart(3, "0")}`;
}
