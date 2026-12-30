import { typeName } from "../i18n";
import RULES from "../people-rules.json";
import type { Entity } from "../types";
import { raw } from "./raw";

/** The seats in the order of a list of people, then the place of a person no card seats (people-rules.json). */
const SEAT_ORDER: readonly string[] = [...RULES.role_order, RULES.unseated];

/** What is written after a person's name, wherever it is written: the card's head, a list of an order's holders,
 * the explore panel, search (M311). The build takes it from the person's own card (`post`); nothing else is read
 * for it, so the places cannot disagree. Undefined for a person with no post, who then has no such line. */
export function personPost(e: Entity, lang: "zh" | "en"): string | undefined {
  return raw(e).post?.[lang];
}

/** The line over a card's name, and what search finds a card by besides its name: the kind of thing it is; for a
 * person their post, and for a person who holds and held none the kind again (DECISIONS M311). */
export function headLine(e: Entity, lang: "zh" | "en"): string {
  return personPost(e, lang) ?? typeName(e, lang);
}

/** Since when a person has held the post after their name; undefined for one who holds none (a former holder). */
export function personPostSince(e: Entity): string | undefined {
  const post = raw(e).post;
  return post && !post.until ? post.since : undefined;
}

/** A person's place in a list of people (M312): by the seat they are filed under, which the build writes as their
 * `subtype` from their own first post (M311), in the order of people-rules.json (heads of state first, a person no
 * card seats last). The build files no one under anything else. */
export function personRank(e: Entity): number {
  const i = SEAT_ORDER.indexOf(e.subtype ?? "");
  if (i < 0) throw new Error(`${e.id}: filed under a seat people-rules.json does not order: ${JSON.stringify(e.subtype)}`);
  return i;
}

/** The cards that seat a person (the bodies they hold a seat or post on), each once, in the order of their seats. */
export function personSeats(e: Entity): string[] {
  return [...new Set((raw(e).roles ?? []).map((r) => r.at))];
}
