import type { CityFlagSpec, Entity, Localized } from "../types";

/** The fields of a card that have a reader (M312, docs/engineering.md §4). They are left out of `Entity`, so a
 * component that reads one does not compile; only the modules of this folder see them, through `raw`. Each line names
 * the reader to use instead.
 *
 * To give another field one reader: move its declaration from `Entity` (src/lib/types.ts) to here, write the reader
 * in this folder, and fix what `tsc` then reports. What cannot be sealed by its type (a table of names, a way of
 * writing a number) is banned by pattern in ./layer.json, which scripts/check-reading-layer.mjs enforces.
 *
 * One nested field is sealed the same way: `company.unit` (the state or territory a company is based in, which
 * `state` says; reader: stateOf) is not in the type of `Entity.company`. */
export interface SealedFields {
  /** What the card lies under, nearest first (pipeline/atlas/belong.py). Readers: lineage, ancestorsOf, isWithin, nearestAbove. */
  ancestors?: string[];
  /** A division: the division directly above it, the first of its ancestors. Reader: parentOf. */
  parent?: string;
  /** A place: the division it stands in, the first of its ancestors. Reader: parentOf. */
  in?: string;
  /** A route or natural feature that crosses several states of an island: those states, by their share of it,
   * largest first; it then has no `state`. Readers: whereOf, spansOf. */
  spans?: string[];
  /** A territory or province with emblems: what it calls them (区花, 州花, 省花). Reader: emblemsAs. */
  emblems_as?: Localized;
  /** The state or territory the card is, or is part of; none for a card that belongs to no one state. Reader: stateOf. */
  state?: string;
  /** A party's state as its record names it; `state` says the same. Reader: stateOf. */
  home?: string;
  /** A party of a state with a fixed chamber: that state, again. Reader: stateOf. */
  seated?: string;
  /** An organisation: the state, province or city it works from, which need not be its state (a union of one
   * city). A party of a fixed-chamber state with no seat there: that state. Reader: seatOf. */
  based?: string;
  /** The district or county a place stands in, where its city has them (M247). Reader: lineage. */
  ward?: string;
  /** #RRGGBB: a city's, state's, party's, organisation's, bloc's or line's own colour. Reader: accentColor. */
  color?: string;
  /** A person's line (M311): the post written after their name, from their own card. Readers: personPost, personPostSince. */
  post?: Localized & { since: string; until?: string };
  /** The seats other cards give a person, the main one first. Readers: personRank (their place in a list), personSeats. */
  roles?: { at: string; role: string }[];
  /** A person's portrait and its small copy for lists, files under public/. Reader: markOf. */
  portrait?: string;
  portrait_thumb?: string;
  /** A force's insignia or an order's medal (readers: markOf); a conflict's or a wonder's painting (reader: pictureOf). */
  image?: string;
  /** A company's logo, whole and as a mark for small places (M309). Readers: markOf, logoOf. */
  logo?: string;
  logo_mark?: string;
  /** A flag: a design in lib/flags.tsx or lib/nationFlags.tsx, or a layout from lib/cityFlags.tsx with its tinctures.
   * Readers: flagOf, markOf. */
  flag?: string | CityFlagSpec;
  /** A place: the card whose flag heads its own (a ministry's state, a town hall's city). Reader: fliesFlagOf. */
  emblem_of?: string;
}

export type RawEntity = Entity & SealedFields;

/** A card with its sealed fields, for the readers of this folder alone. */
export const raw = (e: Entity): RawEntity => e;
