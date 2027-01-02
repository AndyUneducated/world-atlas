import { ROAD_SYSTEM, STATION_SERVICE, UNIT_TYPE, type Word } from "../schema/tables.gen";
import type { AtlasData, CardOf, Entity, Lang, Localized, Region } from "../types";
import { spansOf, stateOf } from "./belong";
import { isA } from "./kind";
import { raw } from "./raw";

/** What a state, a region or an island does differently (M315, docs/engineering.md principle 6). Every such trait is
 * data: written on the state's record or the region's (pipeline/atlas/traits.py lists where each lives and holds the
 * build to them), and read here. Nothing in the site tells a state by its id, its name or the island it is on: a
 * component that needs to know asks one of these readers. */

/** A state that is not drawn on the map (`off_map` on its record): only its territories are, and each of them is a
 * state-level body of its own, so a card there belongs to the territory and the state stands above the map's lists. */
export const offMap = (e: Entity): boolean => isA(e, "division", "country") && !!raw(e).off_map;

/** The regions of the map, in the order the build lays them out: each with the card it is rooted on (`id`), what its
 * land is called (`names`) and the state-level bodies that hold land in it (`states`, by code). */
export const regionsOf = (data: AtlasData): Region[] => data.manifest.regions;

const regionIndex = new WeakMap<AtlasData["manifest"], Map<string, Region>>();
function byMember(data: AtlasData): Map<string, Region> {
  let index = regionIndex.get(data.manifest);
  if (!index) {
    index = new Map();
    for (const r of data.manifest.regions) for (const id of [r.id, ...r.states]) index.set(id, r);
    regionIndex.set(data.manifest, index);
  }
  return index;
}

/** The region a card lies in: that of its state, or of the first state it crosses, or the one it is the root of.
 * Undefined for a card that lies in none: a state that is off the map, a bloc, a person of such a state. */
export function regionOf(data: AtlasData, e: Entity): Region | undefined {
  const index = byMember(data);
  const at = index.get(e.id) ? e : (stateOf(data, e) ?? spansOf(data, e).at(0));
  return at && index.get(at.id);
}

/** Whether a region's land is shared: its root is not the one state-level body that holds it (an island of several
 * states; the whole-island claim of a government in exile). A territory's region is its own. */
export const isShared = (region: Region): boolean => !(region.states.length === 1 && region.states[0] === region.id);

/** The lands that several states share, each with the states that hold land on it, by code. */
export function sharedLands(data: AtlasData): { region: Region; states: CardOf<"division">[] }[] {
  return regionsOf(data)
    .filter(isShared)
    .map((region) => ({
      region,
      states: region.states.map((id) => {
        const s = data.entities[id];
        if (!isA(s, "division")) throw new Error(`region ${region.key}: its state ${id} is no division card`);
        return s;
      }),
    }));
}

/** What a region's land is called: the island's name, the territory's. */
export const landName = (region: Region, lang: Lang): string => region.names[lang];

/** The list a class of road stands in: two systems that head the list of a network alike (市道 of a territory and of an
 * autonomous state) share it. */
const roadGroup = (network: string, heading: Localized): string => `${network}.${heading.en}`;

/** What a state calls a road of a route's class, and what a list of them is headed (`road_system` on the state's
 * record; the words are schema/enums.json road_system). A route is called by the system of its state, or of the
 * first state it crosses. Undefined for a route whose network no road system names: a street, a railway. */
export function roadClass(data: AtlasData, e: Entity): (Word & { heading: Localized; key: string }) | undefined {
  if (e.kind !== "route" || !Object.values(ROAD_SYSTEM).some((row) => e.network in row.words)) return undefined;
  const body = stateOf(data, e) ?? spansOf(data, e).at(0);
  const system = body && raw(body).road_system;
  if (!system) throw new Error(`${e.id}: a road of no state with a road system (road_system)`);
  const words: Partial<Record<string, Word>> = ROAD_SYSTEM[system].words;
  const word = words[e.network];
  if (!word?.heading) throw new Error(`${e.id}: a ${e.network} in ${body.id}, whose road system \`${system}\` names no such road (schema/enums.json)`);
  return { ...word, heading: word.heading, key: roadGroup(e.network, word.heading) };
}

/** Every class of road a road system names, in the order the explore panel lists them: each system's in the
 * definition's order, a list two systems share once. */
export function roadClasses(): { key: string; heading: Localized }[] {
  const groups = new Map<string, { key: string; heading: Localized }>();
  for (const [system, row] of Object.entries(ROAD_SYSTEM))
    for (const [network, word] of Object.entries(row.words)) {
      if (!word.heading) throw new Error(`road system ${system}: ${network} has no heading (schema/enums.json)`);
      const key = roadGroup(network, word.heading);
      if (!groups.has(key)) groups.set(key, { key, heading: word.heading });
    }
  return [...groups.values()];
}

export type UnitWord = keyof (typeof UNIT_TYPE)[keyof typeof UNIT_TYPE]["words"];

/** What a first-level unit calls something of its own (`unit_type` on its record; the words are schema/enums.json
 * unit_type): its capital, its emblems, and for a unit that is a state-level body its election, seats and
 * parliament. `name`: the kind of unit itself (领地, 自治州, 省). */
export function unitWords(e: Entity, what: UnitWord | "name", lang: Lang): string {
  const unit = isA(e, "division", "dependency") ? raw(e).unit_type : undefined;
  if (!unit) throw new Error(`${e.id}: no first-level unit that says what kind it is (unit_type)`);
  const row = UNIT_TYPE[unit];
  const word = what === "name" ? row : row.words[what];
  if (!word) throw new Error(`${e.id}: a ${unit} has no word for its ${what} (schema/enums.json unit_type)`);
  return word[lang];
}

/** What a party of first-level units calls what is theirs (its seats, its leaders, its self-rule, its parliaments):
 * the word of the kind of unit it stands in (unitWords). Undefined for a party of a state, which has its own words.
 * A party that stands in units of different kinds has no one word, and is an error: the build gives none today. */
export function partyUnitWords(data: AtlasData, party: Entity, what: UnitWord, lang: Lang): string | undefined {
  if (party.kind !== "party") throw new Error(`${party.id}: no party`);
  const at = party.territories.map((id) => {
    const e = data.entities[id];
    if (!e) throw new Error(`${party.id}: stands in ${id}, which is no card`);
    return e;
  });
  if (!at.length) throw new Error(`${party.id}: a party that stands nowhere`);
  if (at.some((e) => isA(e, "division", "country") || e.kind === "bloc")) return undefined;
  const kinds = new Set(at.map((e) => (isA(e, "division", "dependency") ? raw(e).unit_type : undefined)));
  if (kinds.size !== 1) throw new Error(`${party.id}: stands in units of different kinds (${[...kinds].join(", ")}); they share no word for their ${what}`);
  return unitWords(at[0], what, lang);
}

/** What a station serves, in words: 地铁站, 铁路车站 (`serves` on its card). */
export function stationService(e: Entity, lang: Lang): string {
  const service = isA(e, "place", "station") ? e.serves : undefined;
  if (!service) throw new Error(`${e.id}: no station that says what it serves (serves)`);
  return STATION_SERVICE[service][lang];
}
