import { PERSON_ROLE_VALUES } from "../types";
import type { AtlasData, CardOf, CareerKind, Entity, Lang, PersonFactsSealed } from "../types";
import { CAREER_KIND } from "../schema/tables.gen";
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

/** One line of a person's career as the card shows it (M318). */
export type CareerLine = {
  /** When, as the card writes it: one date or a span (`formatWhen`). */
  when: string;
  /** The entry's words, with their [[links]]. */
  text: string;
  /** What the entry is; absent on a career written before M318 that no one has typed yet. */
  kind?: CareerKind;
  /** The kind's name, for the kinds that are not ordinary work (a break, an investigation, exile, retirement, a lost
   * election, a dismissal, a resignation): set before the text as a small label. The others are said by the text. */
  tag?: string;
  /** A post held beside the main one: the row is set in the muted colour. */
  beside: boolean;
};

/** A person's career, line by line (M318): the one reader of `person.career`. Each entry says what it is (`kind`);
 * which kinds are labelled is the enumeration's own (`label` in schema/enums.json career_kind). The entry's other
 * fields (`step`, `line`, `tier`, `rank`, `abroad`, `body`) are the build's, for its checks: no card shows them.
 * An entry without a kind (a career not yet typed, which the build counts as debt) has no label: a field that is
 * absent is not shown, and nothing stands in for it. */
export function careerOf(e: CardOf<"person">, lang: Lang): CareerLine[] {
  // the build holds every person's card to the definition: `career` is a list (schema/types.json PersonFacts)
  const career = (e.person as typeof e.person & PersonFactsSealed).career;
  if (!Array.isArray(career)) throw new Error(`${e.id}: a person's card has a career`);
  return career.map((c) => {
    const row = c.kind === undefined ? undefined : CAREER_KIND[c.kind];
    if (c.kind !== undefined && !row) throw new Error(`${e.id}: ${c.kind} is no kind of career entry`);
    return { when: c.when, text: c[lang], ...(c.kind ? { kind: c.kind } : {}), ...(row?.label ? { tag: row[lang] } : {}), beside: c.kind === "side" };
  });
}
