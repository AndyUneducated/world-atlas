import { ROUTE_COLORS, TERRITORY_COLOR } from "../emblems";
import type { AtlasData, Entity } from "../types";
import { linkPattern } from "../people";
import { ancestorsOf, stateOf } from "./belong";
import { raw } from "./raw";

/** The atlas's own colour: the accent of a card that neither has a colour nor lies under anything that has one. */
export const ATLAS_COLOR = TERRITORY_COLOR;

/** A colour a card has of its own: the one its record gives (a city, state, party, organisation, bloc, metro or
 * railway line), the centre stripe of an order's ribbon, a force's colour. */
function ownColor(e: Entity): string | undefined {
  const own = raw(e).color;
  if (own) return own;
  if (e.kind === "order") {
    const ribbon = e.order?.ribbon;
    return ribbon?.[Math.floor((ribbon.length - 1) / 2)]?.color;
  }
  if (e.kind === "force") return e.force?.colour;
  return undefined;
}

/** A colour a card takes from what it is tied to, before where it lies: a road's or railway's from its network
 * (the sign scheme: red national, amber territorial), a station's from the first line that stops there, a
 * person's from the party their party line links. */
function tiedColor(data: AtlasData, e: Entity): string | undefined {
  if (e.kind === "route") return ROUTE_COLORS[e.network ?? ""];
  if (e.subtype === "station") {
    const line = data.entities[e.lines?.[0] ?? ""];
    return line && accentColor(data, line);
  }
  if (e.kind === "person") {
    const party = [...(e.person?.party?.zh ?? "").matchAll(linkPattern())].map((m) => data.entities[m[1]]).find((p) => p?.kind === "party");
    return party && ownColor(party);
  }
  return undefined;
}

/** A card's colour (M312), always #RRGGBB, the same on its card, in every list, in search and in the explore
 * panel, and for a division the colour the map draws it in. The first of: its own; the one it takes from what it is
 * tied to; the own colour of the nearest thing it lies under (a district takes its city's, a place its district's
 * city's, a soldier or a force with no colour their state's, a territory its country's); its state's, for a card
 * that lies under nothing (a party, whose state is not among its ancestors); the atlas's. */
export function accentColor(data: AtlasData, e: Entity): string {
  const state = stateOf(data, e);
  const above = [...ancestorsOf(data, e), ...(state && state !== e ? [state] : [])];
  return ownColor(e) ?? tiedColor(data, e) ?? above.map(ownColor).find(Boolean) ?? ATLAS_COLOR;
}
