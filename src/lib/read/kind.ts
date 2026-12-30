import type { BBox, CardOf, Entity, EntityKind, LngLat, Network } from "../types";

/** What kind of card something is, and what type of that kind (M313). The kinds are the members of `Entity`, told
 * apart by `kind`; each kind's definition (schema/kinds/<kind>.json) names the field that says what type of it a
 * card is. These are the ways the site asks; a component that needs a field of one kind narrows to it first. */

type Typed = Exclude<EntityKind, "route">;

/** Whether a card is of a kind and, where types are given, one of those types of it. Narrows to that kind's card
 * (and to those types: where the answer is no, the card may still be of the kind, of another type). */
export function isA<K extends EntityKind>(e: Entity | undefined | null, kind: K): e is CardOf<K>;
export function isA<K extends Typed, T extends CardOf<K>["subtype"]>(e: Entity | undefined | null, kind: K, ...types: [T, ...T[]]): e is CardOf<K> & { subtype: T };
export function isA<T extends Network>(e: Entity | undefined | null, kind: "route", ...types: [T, ...T[]]): e is CardOf<"route"> & { network: T };
export function isA(e: Entity | undefined | null, kind: EntityKind, ...types: string[]): boolean {
  return !!e && e.kind === kind && (!types.length || types.includes(typeOf(e)));
}

/** What type of its kind a card is: a route's network, any other card's subtype. */
export function typeOf(e: Entity): string {
  return e.kind === "route" ? e.network : e.subtype;
}

/** Where a card is on the map: its box and centre. Undefined for the kinds that have no place of their own (a party,
 * an organisation, a person, an order), which open on the map through the state they belong to. */
export function extentOf(e: Entity): { bbox: BBox; center: LngLat } | undefined {
  return "bbox" in e ? { bbox: e.bbox, center: e.center } : undefined;
}

/** The end of a list of cases by kind: reached by no kind there is, so a kind the cards' definition adds and a list does
 * not handle does not compile (the argument is then no longer `never`). */
export function assertNever(e: never): never {
  throw new Error(`no case for ${JSON.stringify((e as { kind?: unknown }).kind)}`);
}
