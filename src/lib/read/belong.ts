import type { AtlasData, Entity, Lang } from "../types";
import { typeOf } from "./kind";
import { shortName } from "./names";
import { raw } from "./raw";

/** Where a card belongs (M312). The build writes it one way for every kind of card (pipeline/atlas/belong.py, by
 * the `belongs` of each kind's definition, schema/kinds/<kind>.json): `ancestors`, nearest first, and `state`, the state or territory the card is or is
 * part of. Everything the site shows or decides about where a card belongs is read here. Nothing here guesses: what
 * the build guarantees is taken as given, and a card that breaks the guarantee is an error. */

/** A state that controls none of the land it claims: the government in exile. Nothing lies in it (the build files
 * nothing located under one), though its own people, forces and orders belong to it. */
export const holdsNoLand = (e: Entity) => e.kind === "division" && !!e.uncontrolled?.includes("area");

/** The ids of the registry's countries start with this (pipeline/atlas/world.py). */
const REGISTRY = "country:";

/** China and the United States, from the registry rather than drawn on the map. */
export const isRegistryCountry = (e: Entity) => e.id.startsWith(REGISTRY);

const card = (data: AtlasData, id: string, of: Entity, what: string): Entity => {
  const e = data.entities[id];
  if (!e) throw new Error(`${of.id}: its ${what}, ${id}, is no card`);
  return e;
};

/** The state or territory a card is, or is part of: a state's city has the state, a place in a Chinese territory
 * the territory, a minister of China has China, a party the state it is a party of, an order of a province the
 * province's state; a state or territory has itself. Undefined for what belongs to no one state: a bloc, a
 * conflict, an order a union of states awards, a road or a range that crosses several states of an island. */
export function stateOf(data: AtlasData, e: Entity): Entity | undefined {
  const id = raw(e).state;
  return id ? card(data, id, e, "state") : undefined;
}

/** The state of a card of a kind that always has one (`belongs.stated` in its definition: a division, a place, a person, a
 * force, a party, an organisation). */
export function ownState(data: AtlasData, e: Entity): Entity {
  const state = stateOf(data, e);
  if (!state) throw new Error(`${e.id}: a ${e.kind} with no state`);
  return state;
}

/** Everything a card lies under, nearest first: a place's city, its province, its state; a person's state and what
 * the state lies under. */
export function ancestorsOf(data: AtlasData, e: Entity): Entity[] {
  return (raw(e).ancestors ?? []).map((id) => card(data, id, e, "ancestor"));
}

/** What a card lies directly under: a district's city, a city's province or state, a place's district or city.
 * Undefined for a card under nothing. */
export function parentOf(data: AtlasData, e: Entity): Entity | undefined {
  return ancestorsOf(data, e).at(0);
}

/** What a card of a kind that always lies under something lies directly under: a district's city, a place's
 * district or city. */
export function ownParent(data: AtlasData, e: Entity): Entity {
  const parent = parentOf(data, e);
  if (!parent) throw new Error(`${e.id}: a ${typeOf(e)} under nothing`);
  return parent;
}

/** Whether a card is `id` or lies under it. */
export function isWithin(e: Entity, id: string): boolean {
  return e.id === id || !!raw(e).ancestors?.includes(id);
}

/** The nearest of the things a card lies under that passes `test`, the card itself not counted. */
export function nearestAbove(data: AtlasData, e: Entity, test: (a: Entity) => boolean): Entity | undefined {
  return ancestorsOf(data, e).find(test);
}

/** Breadcrumb chain from the outermost ancestor down to the card itself; a place in a city with districts or
 * counties has its own after the city (M247). */
export function lineage(data: AtlasData, e: Entity): Entity[] {
  const ward = raw(e).ward;
  return [...ancestorsOf(data, e).reverse(), ...(ward ? [card(data, ward, e, "ward")] : []), e];
}

/** The states a route or natural feature crosses, where it crosses several of an island: by their share of it,
 * largest first. Empty for a card that lies in one place. */
export function spansOf(data: AtlasData, e: Entity): Entity[] {
  return (raw(e).spans ?? []).map((id) => card(data, id, e, "spanned state"));
}

/** Where a card lies: `within` the thing directly above it (a street in its city, a road in its state), or `across`
 * the several states it crosses. Undefined for a card that lies in nothing: a state, an island, a bloc. */
export type Where = { within: Entity } | { across: Entity[] };
export function whereOf(data: AtlasData, e: Entity): Where | undefined {
  const across = spansOf(data, e);
  if (across.length) return { across };
  const above = parentOf(data, e);
  return above ? { within: above } : undefined;
}

/** "跨瓦尼亚、米罗港" / "crossing Vania and Miroport": the words for a card that lies across several states. */
export function acrossLabel(states: Entity[], lang: Lang): string {
  const names = states.map((s) => shortName(s, lang));
  return lang === "zh" ? `跨${names.join("、")}` : `crossing ${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;
}

/** Where a card lies, in words, for the line under its name: the divisions it lies in, outermost first, by their
 * short names ("北冰洋 · 努卡塔克市"); for a card across several states, those ("跨瓦尼亚、米罗港"). Empty for a card
 * that lies in nothing, or in nothing but China or the United States. */
export function pathLabel(data: AtlasData, e: Entity, lang: Lang): string {
  const across = spansOf(data, e);
  if (across.length) return acrossLabel(across, lang);
  return lineage(data, e)
    .slice(0, -1)
    .filter((x) => x.kind === "division" && !isRegistryCountry(x))
    .map((x) => shortName(x, lang))
    .join(" · ");
}

/** A route on an island of states rather than in a territory: it lies under no registry country (China, the
 * United States). */
export function onIsland(e: Entity): boolean {
  return !(raw(e).ancestors ?? []).some((id) => id.startsWith(REGISTRY));
}

/** Who awards an order: a state, a territory, a province or a union of states. Every order has one. */
export function issuerOf(data: AtlasData, order: Entity): Entity {
  if (order.kind !== "order") throw new Error(`${order.id}: no issuer (issuerOf is for orders)`);
  return card(data, order.order.issuer, order, "issuer");
}

/** Where an organisation works from, where that is not simply its state: a union of one city, a chamber of one
 * province. Undefined for a card based in its state. */
export function seatOf(data: AtlasData, e: Entity): Entity | undefined {
  const id = raw(e).based;
  return id && id !== raw(e).state ? card(data, id, e, "seat") : undefined;
}
