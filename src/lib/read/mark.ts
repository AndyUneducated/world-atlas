import { hasShield, type Signed } from "../shields";
import type { AtlasData, Entity, Flag } from "../types";
import { isA, typeOf } from "./kind";
import { raw, type RawEntity } from "./raw";

/** What stands for a card wherever it is shown small (M312): its card's head, a search result, a row of the explore
 * panel, a row of a list on another card. One function says which mark a card has; one component draws it at the
 * size the place asks for (components/EntityMark.tsx). No place decides for itself. The first that applies:
 *
 * - a person: their portrait (in a list, its small copy)
 * - a force: its insignia
 * - an order: its ribbon, and at the head of its card the medal that hangs from it
 * - a company: its logo
 * - a state, territory, province, city, party, bloc, organisation or force with a flag: the flag
 * - a numbered national or territorial road: its shield
 * - a railway or metro line: a bar in the line's colour, as the map draws it
 * - any other road with a number: the number, on a plate
 * - everything else: the icon of its type, in the card's colour
 *
 * A person, a force, an order and a company always have their picture: verify.py fails a build in which one does
 * not (pipeline/atlas/belong.py picture_errors), so a card without it is an error here, not a case. */
export type Mark =
  | { type: "portrait"; src: string; thumb: string }
  | { type: "insignia"; src: string }
  | { type: "medal"; ribbon: { color: string; w: number }[]; src: string }
  | { type: "logo"; src: string }
  | { type: "flag"; of: Entity }
  | { type: "shield"; of: Signed }
  | { type: "line" }
  | { type: "number"; ref: string }
  | { type: "icon" };

export type MarkType = Mark["type"];

/** The kinds of card that may have a flag of their own. */
const FLAG_BEARERS: Record<string, (e: Entity) => boolean> = {
  division: (e) => isA(e, "division", "country", "dependency", "locality"),
  party: () => true,
  bloc: () => true,
  organization: () => true,
  force: () => true,
};

/** The classes of route that are lines on rails. */
const RAIL_CLASSES: readonly string[] = ["rail", "metro"];

/** A flag: a design drawn one by one, by its name, or a layout with its tinctures (schema/types.json Flag). */
export type FlagSpec = Flag;

/** A card's own flag: the design's name or the layout with its tinctures; undefined for a card with none. */
export function flagOf(e: Entity): FlagSpec | undefined {
  return FLAG_BEARERS[e.kind]?.(e) ? raw(e).flag : undefined;
}

export const hasFlag = (e: Entity) => flagOf(e) !== undefined;

/** A card as it would be with another flag: the design sheet (src/flagsheet.tsx) draws a flag before it is the card's. */
export function withFlag(e: Entity, flag: FlagSpec | undefined): Entity {
  const next: RawEntity = { ...e, flag };
  return next;
}

/** A picture the build guarantees for a kind of card. */
function picture(e: Entity, key: "portrait" | "portrait_thumb" | "image" | "logo" | "logo_mark"): string {
  const file = raw(e)[key];
  if (!file) throw new Error(`${e.id}: a ${typeOf(e)} ${e.kind} without its ${key}`);
  return file;
}

export const isCompany = (e: Entity) => isA(e, "organization", "company");

export function markOf(e: Entity): Mark {
  if (e.kind === "person") return { type: "portrait", src: picture(e, "portrait"), thumb: picture(e, "portrait_thumb") };
  if (e.kind === "force") return { type: "insignia", src: picture(e, "image") };
  if (e.kind === "order") {
    return { type: "medal", ribbon: e.order.ribbon, src: picture(e, "image") };
  }
  if (isCompany(e)) return { type: "logo", src: picture(e, "logo_mark") };
  if (hasFlag(e)) return { type: "flag", of: e };
  if (e.kind === "route") {
    if (hasShield(e)) return { type: "shield", of: e };
    if (RAIL_CLASSES.includes(e.class)) return { type: "line" };
    if (e.ref) return { type: "number", ref: e.ref };
  }
  return { type: "icon" };
}

/** The card whose flag a place flies over its own card's head: a ministry its state's, a town hall its city's, a
 * union's office the union's. Not the place's mark (a list of ministries is not a list of one flag): its mark is the
 * icon of its type. Undefined for a card that flies no one's flag. */
export function fliesFlagOf(data: AtlasData, e: Entity): Entity | undefined {
  const id = raw(e).emblem_of;
  if (!id) return undefined;
  const of = data.entities[id];
  if (!of || !hasFlag(of)) throw new Error(`${e.id}: flies the flag of ${id}, which has none`);
  return of;
}

/** A company's whole logo, for its card. */
export function logoOf(company: Entity): string {
  return picture(company, "logo");
}

/** The painting of a conflict or a wonder; undefined for a card with none. A force's and an order's picture is its
 * mark, not a painting. */
export function pictureOf(e: Entity): string | undefined {
  if (e.kind === "force" || e.kind === "order") return undefined;
  return e.kind === "conflict" || ("wonder" in e && e.wonder) ? raw(e).image : undefined;
}
