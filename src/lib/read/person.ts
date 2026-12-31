import { PERSON_ROLE_VALUES } from "../types";
import type { AtlasData, CardOf, Entity } from "../types";
import { typeName } from "./names";
import { raw } from "./raw";

/** What is written after a person's name, wherever it is written: the card's head, a list of an order's holders,
 * the explore panel, search (M311). The build takes it from the person's own card (`post`); nothing else is read
 * for it, so the places cannot disagree. Undefined for a person with no post, who then has no such line. */
export function personPost(e: Entity, lang: "zh" | "en"): string | undefined {
  return raw(e).post?.[lang];
}

/** The line over a card's name, and what search finds a card by besides its name: the kind of thing it is; for a
 * person their post, and for a person who holds and held none the kind again (DECISIONS M311). */
export function headLine(data: AtlasData, e: Entity, lang: "zh" | "en"): string {
  return personPost(e, lang) ?? typeName(data, e, lang);
}

/** Since when a person has held the post after their name; undefined for one who holds none (a former holder). */
export function personPostSince(e: Entity): string | undefined {
  const post = raw(e).post;
  return post && !post.until ? post.since : undefined;
}

/** A person's party (M314): the first of those their card says are theirs (`member_of`, written by the build from
 * the person's own card, which names the party they are known by first). Undefined for a person of no party
 * (`independent`), for one whose party has no card (`other_party`), and for one whose party line links no party. Their party line is words and is never read for this: it links parties they
 * left or may not join as well. */
export function partyOf(data: AtlasData, e: Entity): CardOf<"party"> | undefined {
  const id = raw(e).member_of?.[0];
  if (id === undefined) return undefined;
  const party = data.entities[id];
  // the build lets no id through that is not a party's card (schema: id:party[])
  if (party?.kind !== "party") throw new Error(`${e.id}: member_of names ${id}, which is no party`);
  return party;
}

/** A person's place in a list of people (M312): by the seat they are filed under, which the build writes as their
 * `subtype` from their own first post (M311), in the order of the person card's types (schema/enums.json person_role:
 * heads of state first, a person no card seats last). The build files no one under anything else. */
export function personRank(e: Entity): number {
  if (e.kind !== "person") throw new Error(`${e.id}: a ${e.kind} has no place in a list of people`);
  return PERSON_ROLE_VALUES.indexOf(e.subtype);
}

/** The cards that seat a person (the bodies they hold a seat or post on), each once, in the order of their seats. */
export function personSeats(e: Entity): string[] {
  return [...new Set((raw(e).roles ?? []).map((r) => r.at))];
}
