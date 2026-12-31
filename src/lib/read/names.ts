import { t } from "../i18n";
import {
  BLOC_TYPE, DIVISION_TYPE, FORCE_TYPE, KINDS, NATURAL_TYPE, NETWORK, ORDER_TYPE, ORG_TYPE, PARTY_TYPE, PLACE_TYPE, SPECIAL_STATUS, TYPE_NAMES, type Name,
} from "../schema/tables.gen";
import type { AtlasData, Entity, Lang, Localized, Names } from "../types";
import { roadClass, stationService, unitWords } from "./region";
import { raw } from "./raw";

/** A card's names, and the name of the kind of thing it is (M312, M313). Every table of type names is generated
 * from the cards' definition (schema/enums.json): a type with no row there is not a type a card can have, so the
 * build refuses the card before the site could meet it. */

/** A card's name in every language it has one, zh and en always: for what goes through the languages (the card's head,
 * search) or picks one the site is not in (the legend of a flag's seal). For one name, displayName or otherName. */
export function namesOf(e: Entity): Names {
  const names = raw(e).names;
  if (!names) throw new Error(`${e.id}: a ${e.kind} without names`);
  return names;
}

export function displayName(e: Entity, lang: Lang): string {
  const names = namesOf(e);
  return names[lang] ?? names.zh;
}

/** The short name where there is one (a territory's or party's), else the full name. */
export function shortName(e: Entity, lang: Lang): string {
  return raw(e).short_names?.[lang] ?? displayName(e, lang);
}

export function otherName(e: Entity, lang: Lang): string {
  const names = namesOf(e);
  return lang === "zh" ? names.en : names.zh;
}

/** A thing a card lists that has names of its own and is no card: an office, a chamber, a faith, a bridge. A card is
 * not one, by its type: its `names` are sealed. */
export type Named = { names: Localized };

/** The name of a thing a card lists (M316). A card's own name is displayName. */
export function nameIn(thing: Named, lang: Lang): string {
  const name = thing.names[lang];
  if (!name) throw new Error(`a thing on a card without a name in ${lang}: ${JSON.stringify(thing.names)}`);
  return name;
}

/** The row of names of a card's own type, for the kinds headed by their type's name. */
function typeRow(e: Entity): Name {
  switch (e.kind) {
    case "division":
      return DIVISION_TYPE[e.subtype];
    case "place":
      return PLACE_TYPE[e.subtype];
    case "natural":
      return NATURAL_TYPE[e.subtype];
    case "route":
      return NETWORK[e.network];
    case "party":
      return PARTY_TYPE[e.subtype];
    case "bloc":
      return BLOC_TYPE[e.subtype];
    case "organization":
      return ORG_TYPE[e.subtype];
    case "force":
      return FORCE_TYPE[e.subtype];
    case "order":
      return ORDER_TYPE[e.subtype];
    case "person":
    case "conflict":
      return KINDS[e.kind].name;
  }
}

/** The name of the kind of thing a card is (M312): the one place a type is turned into words, for the card's head,
 * the lists, search and the explore panel. Every card has one. A person's is "人物"; what is written after a
 * person's name is their post, read with personPost. */
export function typeName(data: AtlasData, e: Entity, lang: Lang): string {
  if (e.kind === "route") {
    if (e.maglev) return t(e.maglev === "open" ? "maglevOpenLine" : "maglevLine", lang);
    if (e.conventional) return t(e.network === "freight_rail" ? "conventionalFreight" : "conventionalLine", lang);
    // a road is called what its state calls roads of its class (a trunk road, a territorial highway): roadClass
    const road = roadClass(data, e);
    if (road) return road[lang];
  }
  if (e.kind === "place" && e.subtype === "station") return stationService(e, lang); // 地铁站, 铁路车站
  if (e.kind === "division" && e.special_status) return SPECIAL_STATUS[e.special_status][lang];
  if (e.kind === "division" && e.subtype === "dependency") return unitWords(e, "name", lang); // a first-level unit: 领地, 自治州, 省 …
  return typeRow(e)[lang];
}

/** The kinds whose types head a list in the explore panel. */
type ListedKind = keyof typeof TYPE_NAMES;

/** The heading over a list of cards of one type (the explore panel's subgroups): the type's own name, in English
 * its plural (`many` in the same row of schema/enums.json, so the heading and the card cannot name a type two ways). */
export function typeHeading(kind: ListedKind, type: string, lang: Lang): string {
  const row: Name | undefined = (TYPE_NAMES[kind] as Record<string, Name>)[type];
  if (!row) throw new Error(`${JSON.stringify(type)} is no type of ${kind} (schema/enums.json)`);
  if (lang === "zh") return row.zh;
  if (!row.many) throw new Error(`no plural for ${kind} type ${JSON.stringify(type)} (schema/enums.json: many)`);
  return row.many;
}
