import { isA } from "./kind";
import { shortName, typeName } from "./names";
import type { AtlasData, Entity, Lang, Localized } from "../types";
import { ownState, pathLabel } from "./belong";
import { personPost } from "./person";
import { unitWords } from "./region";

/** The line under a card's name in a search result (M312), one rule for each kind of card:
 * - a person: their state and their post ("加州 · 州长"); the state alone for one who holds and held no post;
 * - anything else: where it lies (`pathLabel`); for a card that lies in nothing (a state, a bloc, a conflict, an
 *   order of China) what it is (`typeName`). */
export function resultLine(data: AtlasData, e: Entity, lang: Lang): string {
  if (e.kind === "person") return [shortName(ownState(data, e), lang), personPost(e, lang)].filter(Boolean).join(" · ");
  return pathLabel(data, e, lang) || typeName(data, e, lang);
}

/** A city's emblems are the city's: 市花, 市鸟. */
const CITY_EMBLEMS: Localized = { zh: "市", en: "City" };

/** What a card with emblems (`symbols`) calls them: a city 市花 / City flower; a territory or province by the usage
 * of its kind of unit (区, 州, 省: `unit_type` on its record, schema/enums.json unit_type). */
export function emblemsAs(e: Entity, lang: Lang): string {
  if (isA(e, "division", "locality")) return CITY_EMBLEMS[lang];
  return unitWords(e, "emblems", lang);
}
