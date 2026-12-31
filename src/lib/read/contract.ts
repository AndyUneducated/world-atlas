import { CHARGES } from "../charges";
import { GLYPHS } from "../glyphs";
import { linkPattern } from "../people";
import { EXPLORE_GROUP, EXPLORE_TYPES, KINDS, TYPE_PICTURES } from "../schema/tables.gen";
import { FLAG_CHARGE_VALUES, GLYPH_VALUES, FLAG_DESIGN_VALUES, type AtlasData, type Entity, type EntityKind, type Lang } from "../types";
import type { DateValue, MarkType, Named } from "./index";
import * as layer from "./index";
import { raw } from "./raw";

/** The reading layer's contract with the data (M312): every reader run over every card of a build it can be called
 * on, and what each must give. scripts/site-test.mjs runs it on public/data after the data is built, in CI and in
 * `npm run data`, so a card the site could only show by guessing, or could not show at all, stops the deploy.
 *
 * Every function the layer exports (./index.ts) has to be exercised here: the readers are reached through `L`, which
 * notes each one used, and an export that was never used is itself a failure. A reader added to the layer without
 * its line in this contract does not pass.
 *
 * How each kind of card belongs is not restated here: it is read from the kinds' definition (schema/kinds/<kind>.json
 * `belongs`, through the generated KINDS), which the build writes the data by. Returns the problems, each naming a card by its id; never a card's text. */

const LANGS: Lang[] = ["zh", "en"];
const COLOUR = /^#[0-9a-fA-F]{6}$/;
const located = (k: EntityKind) => KINDS[k].belongs.how === "located";
const stateless = (k: EntityKind) => KINDS[k].belongs.how === "stateless";
const stated = (k: EntityKind) => { const b = KINDS[k].belongs; return b.how !== "stateless" && b.stated; };
/** The mark of a card whose mark is a picture the build guarantees (`pictures` in its kind's definition), by the picture's
 * field: a kind given pictures there and no mark here fails below. */
const PICTURE_MARK: Record<string, MarkType> = { "person.portrait": "portrait", "force.image": "insignia", "order.image": "medal", "organization.logo": "logo" };
/** A picture that is no mark of its own: another's small copy, or a painting (read with pictureOf). */
const COPIES = new Set(["person.portrait_thumb", "organization.logo_mark", "conflict.image"]);
/** The divisions that always lie under another. */
const UNDER = new Set(["dependency", "locality", "borough"]);
/** The networks whose cards have a sentence made from their data (components/Relations.tsx), which says where they lie and how long they are. */
const SENTENCED = new Set(["arterial_street", "collector_street", "municipal_road"]);

/** What the formatters must write: a figure to three significant digits below a hundred and whole above, units by
 * their one table, the three forms of date in full and in figures. */
const FORMATS: [string, (L: typeof layer) => string][] = [
  ["1.23 km", (L) => L.formatQuantity(1.234, "km", "en")],
  ["12.3 km", (L) => L.formatQuantity(12.34, "km", "zh")],
  ["650 km", (L) => L.formatQuantity(649.6, "km", "en")],
  ["2,159 km²", (L) => L.formatQuantity(2159.1, "km2", "en")],
  ["35.5%", (L) => L.formatQuantity(35.5, "percent", "zh")],
  ["1 year", (L) => L.formatQuantity(1, "yearSpan", "en")],
  ["0.0561 km", (L) => L.formatQuantity(0.05612, "km", "en")],
  ["14.1 亿", (L) => L.formatPopulation(1.41e9, "zh")],
  ["1.41 M", (L) => L.formatPopulation(1.41e6, "en")],
  ["63 岁", (L) => L.formatQuantity(63, "years", "zh")],
  ["80–120 km/h", (L) => L.formatQuantityRange(80, 120, "kmh", "en")],
  ["7.5 m", (L) => L.formatQuantityRange(7.5, 7.5, "m", "zh")],
  ["850 m", (L) => L.formatDistance(0.85, "en")],
  ["1.23 km", (L) => L.formatDistance(1.234, "zh")],
  ["人/km²", (L) => L.unitName("perKm2", "zh")],
  ["12.4|km", (L) => Object.values(L.quantity(12.44, "km", "en")).join("|")],
  ["1,234.5", (L) => L.formatNumber(1234.5, "en", 1)],
  ["22.8|万亿", (L) => Object.values(L.scaleNumber(22.8e12, "zh")).join("|")],
  ["US$3.12 billion", (L) => L.formatUsd(3.12e9, "en")],
  ["2 小时 5 分钟", (L) => L.formatDuration(125, "zh")],
  ["12.3 万", (L) => L.formatPopulation(123000, "zh")],
  ["2047 年 10 月 3 日", (L) => L.formatDate("2047-10-03", "zh")],
  ["October 2047", (L) => L.formatDate("2047.10", "en")],
  ["2047", (L) => L.formatDate(2047, "en", "figures")],
  ["2047 年起", (L) => L.formatSpan(2047, undefined, "zh")],
  ["March 2041 – October 2047", (L) => L.formatSpan("2041.03", "2047.10", "en")],
  ["2019.05–now", (L) => L.formatWhen("2019.05–今", "en")],
  ["2047", (L) => String(L.yearOf("2047-10-03"))],
  ["null", (L) => String(L.parseDate("2047/10"))],
];

/** Everything inside a card that has names of its own (an office, a chamber, a faith), with where it stands. */
function namedIn(x: unknown, at = ""): [string, Named][] {
  if (!x || typeof x !== "object") return [];
  const below = Object.entries(x).flatMap(([k, v]) => namedIn(v, at ? `${at}.${k}` : k));
  return at && "names" in x ? [[at, x as Named], ...below] : below;
}

/** `mapColours`: the colour the map draws each division in (divisions.geojson), by id. */
export function checkContract(data: AtlasData, mapColours: Record<string, string>): string[] {
  const bad: string[] = [];
  const used = new Set<string>();
  /** The layer, noting each export reached. */
  const L = new Proxy(layer, {
    get(target, name) {
      used.add(String(name));
      return Reflect.get(target, name);
    },
  });
  const all = Object.values(data.entities);
  // the regions (M315): each has a root card, a name for its land and states that are cards; a shared land lists its
  // states once; the explore panel's road groups are those the road systems name
  const roadKeys = new Set<string>();
  try {
    for (const g of L.roadClasses()) {
      if (!g.heading.zh.trim() || !g.heading.en.trim()) bad.push(`road class ${g.key}: no heading`);
      roadKeys.add(g.key);
    }
    const held = new Map<string, string>();
    for (const region of L.regionsOf(data)) {
      if (!data.entities[region.id]) bad.push(`region ${region.key}: its root ${region.id} is no card`);
      for (const lang of LANGS) if (!L.landName(region, lang)?.trim()) bad.push(`region ${region.key}: its land has no name (${lang})`);
      if (!region.states.length) bad.push(`region ${region.key}: no state holds land in it`);
      for (const id of region.states) {
        const s = data.entities[id];
        if (!s || !L.isA(s, "division", "country", "dependency") || L.holdsNoLand(s) || L.offMap(s)) bad.push(`region ${region.key}: its state ${id} is no state or territory that holds land on the map`);
        if (held.has(id)) bad.push(`${id}: holds land in two regions (${held.get(id)}, ${region.key})`);
        held.set(id, region.key);
      }
      if (L.isShared(region) && region.states.includes(region.id)) bad.push(`region ${region.key}: shared, and rooted on one of its own states`);
    }
    if (L.sharedLands(data).some((x) => x.states.length !== x.region.states.length)) bad.push("a shared land does not list every one of its states");
  } catch (err) {
    bad.push(`regions: ${err instanceof Error ? err.message : String(err)}`);
  }
  /** Runs a reader; a reader that throws has met a card the build should not have let through. */
  const attempt = <T>(e: Entity, what: string, run: () => T): T | undefined => {
    try {
      return run();
    } catch (err) {
      bad.push(`${e.id}: ${what}: ${err instanceof Error ? err.message : String(err)}`);
      return undefined;
    }
  };
  const date = (e: Entity, field: string, value: DateValue | undefined) => {
    if (value === undefined || value === null) return;
    if (!L.parseDate(value)) bad.push(`${e.id}: ${field} is not a date the site can write (YYYY, YYYY.MM or YYYY-MM-DD)`);
    else for (const lang of LANGS) for (const style of ["long", "figures"] as const) attempt(e, field, () => L.formatDate(value, lang, style));
  };

  for (const [want, write] of FORMATS) {
    const got = write(L);
    if (got !== want) bad.push(`format: wrote ${JSON.stringify(got)} where ${JSON.stringify(want)} is due`);
  }

  // every picture the definitions ask for has its mark here
  const pictured = [...Object.entries(KINDS).flatMap(([k, d]) => Object.keys(d.pictures).map((f) => `${k}.${f}`)), ...TYPE_PICTURES.flatMap((r) => Object.keys(r.pictures).map((f) => `${r.kind}.${f}`))];
  for (const key of pictured) if (!(key in PICTURE_MARK) && !COPIES.has(key)) bad.push(`the definitions ask for the picture ${key}, and this contract does not say which mark it is (src/lib/read/contract.ts)`);

  for (const e of all) {
    const type = L.typeOf(e);
    const itself = (x: Entity): boolean => L.isA(x, x.kind) && (x.kind === "route" || L.isA(x, x.kind, x.subtype));
    if (!itself(e)) bad.push(`${e.id}: isA does not hold for its own kind and type`);
    if (!(type in EXPLORE_GROUP[e.kind])) bad.push(`${e.id}: its type ${type} is given no explore group (schema/enums.json)`);
    const extent = L.extentOf(e);
    if (located(e.kind) && !extent) bad.push(`${e.id}: a ${e.kind} with no place on the map`);
    // where it belongs
    const above = attempt(e, "ancestorsOf", () => L.ancestorsOf(data, e));
    if (above?.length && attempt(e, "ancestorsOf", () => L.ancestorsOf(data, above[0]).map((a) => a.id).join()) !== above.slice(1).map((a) => a.id).join())
      bad.push(`${e.id}: what it lies under is not in order, nearest first`);
    if (located(e.kind) && above?.some(L.holdsNoLand)) bad.push(`${e.id}: lies under a state that holds no land`);
    if (above?.some((a) => !L.isWithin(e, a.id)) || !L.isWithin(e, e.id)) bad.push(`${e.id}: isWithin does not hold for what it lies under`);
    if (above?.length && L.nearestAbove(data, e, () => true) !== above[0]) bad.push(`${e.id}: nearestAbove does not start at the nearest`);
    const direct = raw(e).parent ?? raw(e).in;
    if (direct && attempt(e, "parentOf", () => L.parentOf(data, e)?.id) !== direct) bad.push(`${e.id}: its parent ${direct} is not the first thing it lies under`);
    if (e.kind === "place" || (e.kind === "division" && UNDER.has(e.subtype))) attempt(e, "ownParent", () => L.ownParent(data, e));
    const state = attempt(e, "stateOf", () => L.stateOf(data, e));
    if (state && !L.isA(state, "division", "country", "dependency")) bad.push(`${e.id}: its state ${state.id} is no state or territory`);
    if (stated(e.kind)) attempt(e, "ownState", () => L.ownState(data, e));
    // a state-level body on the map that holds land lies in a region; what lies in nothing on the map lies in none
    const region = attempt(e, "regionOf", () => L.regionOf(data, e));
    if (state === e && !L.offMap(e) && !L.holdsNoLand(e) && !region) bad.push(`${e.id}: a state or territory on the map that is in no region`);
    if (L.offMap(e) && region) bad.push(`${e.id}: a state that is off the map, and in region ${region.key}`);
    if (stateless(e.kind) && state) bad.push(`${e.id}: a ${e.kind} belongs to no one state, but has ${state.id}`);
    if (e.kind === "order") attempt(e, "issuerOf", () => L.issuerOf(data, e));
    attempt(e, "seatOf", () => L.seatOf(data, e));
    // a card across several states: two or more that hold land, and no one state
    const across = attempt(e, "spansOf", () => L.spansOf(data, e)) ?? [];
    if (across.length === 1 || across.some((s) => L.holdsNoLand(s) || L.offMap(s))) bad.push(`${e.id}: spans what is not two or more states that hold land`);
    if (across.length && state) bad.push(`${e.id}: spans several states and has one state too`);
    if (across.length) for (const lang of LANGS) if (!L.acrossLabel(across, lang).trim()) bad.push(`${e.id}: nothing written for the states it crosses`);
    const where = attempt(e, "whereOf", () => L.whereOf(data, e));
    if (e.kind === "route") {
      if (!where) bad.push(`${e.id}: a route that lies in nothing and across nothing`);
      // a road is of a class its state's road system names, with a heading that is one of the explore panel's
      const road = attempt(e, "roadClass", () => L.roadClass(data, e));
      if (road && (!road.zh.trim() || !road.en.trim() || !roadKeys.has(road.key))) bad.push(`${e.id}: its road class ${road.key} has no name, or is no group of the explore panel`);
      if (SENTENCED.has(e.network) && e.stats.length_km === undefined) bad.push(`${e.id}: a street or road without its length`);
    }
    attempt(e, "lineage", () => {
      if (L.lineage(data, e).at(-1) !== e) throw new Error("does not end at the card");
    });
    for (const lang of LANGS) {
      attempt(e, `pathLabel (${lang})`, () => L.pathLabel(data, e, lang));
      if (attempt(e, `resultLine (${lang})`, () => L.resultLine(data, e, lang).trim()) === "") bad.push(`${e.id}: resultLine (${lang}) is empty`);
    }

    // its colour: a colour, and for a division the one the map draws it in
    const colour = attempt(e, "accentColor", () => L.accentColor(data, e));
    if (colour !== undefined && !COLOUR.test(colour)) bad.push(`${e.id}: accentColor: ${JSON.stringify(colour)} is not #RRGGBB`);
    const drawn = mapColours[e.id];
    if (drawn && colour && drawn.toLowerCase() !== colour.toLowerCase()) bad.push(`${e.id}: its card is ${colour}, the map draws it ${drawn}`);

    // its mark: the picture its kind always has; never another card's flag
    const mark = attempt(e, "markOf", () => L.markOf(e));
    const due = [...Object.keys(KINDS[e.kind].pictures), ...TYPE_PICTURES.filter((r) => r.kind === e.kind && r.types.includes(type)).flatMap((r) => Object.keys(r.pictures))];
    const want = due.map((f) => PICTURE_MARK[`${e.kind}.${f}`]).find((m) => m);
    if (mark && want && mark.type !== want) bad.push(`${e.id}: a ${type} ${e.kind} has the mark ${want}, this one ${mark.type}`);
    if (mark?.type === "medal" && !mark.ribbon.length) bad.push(`${e.id}: its ribbon has no stripes`);
    if (mark?.type === "flag" && (mark.of !== e || !L.hasFlag(e) || L.flagOf(e) === undefined)) bad.push(`${e.id}: its mark is a flag that is not its own`);
    attempt(e, "fliesFlagOf", () => L.fliesFlagOf(data, e));
    if (L.isCompany(e)) attempt(e, "logoOf", () => L.logoOf(e));
    attempt(e, "pictureOf", () => L.pictureOf(e));
    if ("symbols" in e && e.symbols) for (const lang of LANGS) if (attempt(e, `emblemsAs (${lang})`, () => L.emblemsAs(e, lang).trim()) === "") bad.push(`${e.id}: emblemsAs (${lang}) is empty`);

    // its names in every language it has, each written, and those of the things it lists
    const names = attempt(e, "namesOf", () => L.namesOf(e));
    if (names && (!names.zh || !names.en || Object.values(names).some((n) => !n.trim()))) bad.push(`${e.id}: namesOf gives an empty name, or none in zh or en`);
    for (const [at, thing] of namedIn(e)) for (const lang of LANGS) if (attempt(e, `nameIn ${at} (${lang})`, () => L.nameIn(thing, lang).trim()) === "") bad.push(`${e.id}: ${at}: its name is empty (${lang})`);

    // the name of its type, and the line over its name
    for (const lang of LANGS) {
      if (attempt(e, `typeName (${lang})`, () => L.typeName(data, e, lang).trim()) === "") bad.push(`${e.id}: typeName (${lang}) is empty`);
      if (!L.displayName(e, lang).trim() || !L.shortName(e, lang).trim() || !L.otherName(e, lang).trim()) bad.push(`${e.id}: a name is empty (${lang})`);
      if (attempt(e, `headLine (${lang})`, () => L.headLine(data, e, lang).trim()) === "") bad.push(`${e.id}: headLine (${lang}) is empty`);
      // a party of first-level units has their word for each thing of theirs; a party of a state has none
      if (e.kind === "party")
        for (const what of ["seats", "leaders", "self_rule", "parliaments", "counted"] as const) {
          const w = attempt(e, `partyUnitWords ${what} (${lang})`, () => L.partyUnitWords(data, e, what, lang));
          if (w !== undefined && !w.trim()) bad.push(`${e.id}: partyUnitWords ${what} (${lang}) is empty`);
        }
      if (L.isA(e, "place", "station") && attempt(e, `stationService (${lang})`, () => L.stationService(e, lang).trim()) === "") bad.push(`${e.id}: stationService (${lang}) is empty`);
      // a first-level unit has a word for its capital and its emblems; one that is a state-level body of its own
      // (its own state) for its election, seats, self-rule, leaders and parliament too
      if (L.isA(e, "division", "dependency"))
        for (const what of ["name", "capital", "emblems", ...(state === e ? (["election", "seats", "self_rule", "leaders", "parliaments", "counted"] as const) : [])] as const)
          if (attempt(e, `unitWords ${what} (${lang})`, () => L.unitWords(e, what, lang).trim()) === "") bad.push(`${e.id}: unitWords ${what} (${lang}) is empty`);
    }

    // honours (M314): the sentence the build wrote of each record links its order where the order's name stands,
    // and in both languages; an order's holders are cards, each under a grade the order has
    if (e.kind === "person" || e.kind === "force") {
      for (const [i, h] of ((e.kind === "person" ? e.person.honours : e.force.honours) ?? []).entries()) {
        for (const lang of LANGS) {
          if (!h.title[lang].trim()) bad.push(`${e.id}: honours[${i}].title (${lang}) is empty`);
          if (h.order && !h.title[lang].includes(`[[${h.order}]]`)) bad.push(`${e.id}: honours[${i}].title (${lang}) does not link its order ${h.order}`);
          if (h.detail && !/^[（(].+[）)]$/.test(h.detail[lang])) bad.push(`${e.id}: honours[${i}].detail (${lang}) is not the brackets`);
        }
        if (h.order && data.entities[h.order]?.kind !== "order") bad.push(`${e.id}: honours[${i}] names ${h.order}, which is no order`);
        // the record behind the sentence is on the card whole: an honour is of an order or has its own name
        if (!h.order === !h.name) bad.push(`${e.id}: honours[${i}] names an order or, having none, the honour (one of the two)`);
        for (const key of ["name", "inscription", "manner", "note"] as const) if (h[key] && LANGS.some((lang) => !h[key]?.[lang]?.trim())) bad.push(`${e.id}: honours[${i}].${key} is not written in both languages`);
      }
    }
    if (e.kind === "order") {
      const keys = new Set((e.order.grades ?? []).map((g) => g.key));
      for (const h of e.holders) {
        const holder = data.entities[h.id];
        if (holder?.kind !== "person" && holder?.kind !== "force") bad.push(`${e.id}: its holder ${h.id} is no person or force`);
        if (h.grade !== undefined && !keys.has(h.grade)) bad.push(`${e.id}: ${h.id} holds it in the grade ${h.grade}, which it does not have`);
        if (keys.size && h.grade === undefined && !h.ungraded) bad.push(`${e.id}: ${h.id} holds it in none of its grades, and not in the way the order says it is held without one (the card would not list this holder)`);
        if (h.ungraded && (h.grade !== undefined || !e.order.ungraded)) bad.push(`${e.id}: ${h.id} is marked as holding it without a grade, and the order has no such way of holding it (or the holder has a grade)`);
      }
    }

    // a person's line and place in a list
    if (e.kind === "person") {
      // their party is the first of those their card says are theirs, and their colour is that party's
      const party = attempt(e, "partyOf", () => L.partyOf(data, e));
      // one of no linked party says which: of no party at all, or of one that has no card
      if ((party ? 1 : 0) + (e.independent ? 1 : 0) + (e.other_party ? 1 : 0) > 1) bad.push(`${e.id}: has a party, or is independent, or is of a party with no card: not two of the three`);
      if (party && colour !== undefined && colour !== L.accentColor(data, party)) bad.push(`${e.id}: their party is ${party.id} and their colour is not its colour`);
      if (!L.personPost(e, "zh") !== !L.personPost(e, "en")) bad.push(`${e.id}: the line after their name is written in one language only`);
      attempt(e, "personRank", () => L.personRank(e));
      if (L.personSeats(e).some((id) => !id)) bad.push(`${e.id}: seated on a card with no id`);
      date(e, "post.since", L.personPostSince(e));
      date(e, "born.date", e.person.born.date);
      date(e, "died.date", e.person.died?.date);
      for (const [i, p] of (e.person.posts ?? []).entries()) attempt(e, `posts[${i}]`, () => LANGS.forEach((lang) => L.formatSpan(p.since, p.until, lang, "figures")));
      // M318: the career through its reader, in both languages; a labelled kind has its label, and no other has one
      for (const lang of LANGS) {
        const lines = attempt(e, "careerOf", () => L.careerOf(e, lang)) ?? [];
        if (!lines.length) bad.push(`${e.id}: has no career`);
        for (const [i, c] of lines.entries()) {
          attempt(e, `career[${i}].when`, () => L.formatWhen(c.when, lang));
          if (!c.text.trim()) bad.push(`${e.id}: career[${i}] has no text in ${lang}`);
          if (c.tag !== undefined && !c.tag.trim()) bad.push(`${e.id}: career[${i}] has an empty label`);
          if (c.beside !== (c.kind === "side")) bad.push(`${e.id}: career[${i}] is set beside the main line and is no side post (or the reverse)`);
        }
      }
    }

    // dates
    if (e.kind === "order") {
      date(e, "order.established", e.order.established);
      for (const y of e.order.award_years ?? []) date(e, "order.award_years", y);
    }
    if (e.kind === "force") {
      const founded = e.force.founded;
      date(e, "force.founded", founded);
      attempt(e, "force.founded", () => L.yearOf(founded));
    }
    if (e.kind === "organization" || e.kind === "bloc" || e.kind === "party") date(e, "founded", e.founded);
    if (e.kind === "division") date(e, "founded", e.founded);
    if (e.kind === "party" || e.kind === "organization") {
      const since = e.international?.since;
      date(e, "international.since", since);
      if (since !== undefined) attempt(e, "international.since", () => LANGS.forEach((lang) => L.formatSpan(since, undefined, lang)));
    }
    if (e.kind === "bloc") for (const [i, x] of (e.treaties ?? []).entries()) date(e, `treaties[${i}].year`, x.year);
    if (e.kind === "conflict") {
      const { start, end } = e.conflict;
      attempt(e, "conflict years", () => LANGS.forEach((lang) => L.formatSpan(start, end, lang)));
      attempt(e, "conflict years, in figures", () => LANGS.forEach((lang) => L.formatSpan(L.yearOf(start), end === undefined ? undefined : L.yearOf(end), lang, "figures")));
    }

    // the people it seats: each a name in both languages, and where it has an id, a person's card
    for (const h of attempt(e, "seatedPeople", () => L.seatedPeople(e)) ?? []) {
      if (!h.zh || !h.en) bad.push(`${e.id}: seats someone with no name in zh and en`);
      if (h.id !== undefined && data.entities[h.id]?.kind !== "person") bad.push(`${e.id}: seats ${h.id}, which is no person's card`);
    }

    // links
    const dead = new Set<string>();
    const walk = (x: unknown): void => {
      if (typeof x === "string") {
        if (x.includes("[[")) for (const m of x.matchAll(linkPattern())) if (!data.entities[m[1]]) dead.add(m[1]);
      } else if (Array.isArray(x)) x.forEach(walk);
      else if (x && typeof x === "object") Object.values(x).forEach(walk);
    };
    walk(e);
    for (const id of dead) bad.push(`${e.id}: links [[${id}]], which is no card`);
  }

  // a card drawn with another flag (the design sheet) keeps everything else
  const flagged = all.find(L.hasFlag);
  const another = FLAG_DESIGN_VALUES[0]; // any drawn design
  if (flagged && L.flagOf(L.withFlag(flagged, another)) !== another) bad.push("withFlag does not give the card the flag");
  if (!COLOUR.test(L.ATLAS_COLOR)) bad.push("the atlas's own colour is not #RRGGBB");

  // every heading of the explore panel's lists by type
  for (const [group, { kind, types }] of Object.entries(EXPLORE_TYPES)) {
    if (kind !== "natural" && group !== "organizations") continue; // the groups that list their types under headings (SearchBox)
    for (const type of types)
      for (const lang of LANGS) {
        try {
          if (kind !== "natural" && kind !== "organization") throw new Error(`a group of ${kind} is listed under type headings, which ${kind} has none of`);
          if (!L.typeHeading(kind, type, lang).trim()) bad.push(`${kind} type ${type}: an empty heading (${lang})`);
        } catch (err) {
          bad.push(`${kind} type ${type}: ${err instanceof Error ? err.message : String(err)}`);
        }
      }
  }

  // every charge and shield symbol the definition lists has its drawing (the designs and layouts of flags and the
  // marks of plates are held to their lists by their tables' types)
  for (const name of FLAG_CHARGE_VALUES) if (!CHARGES[name]) bad.push(`flag charge ${name} is listed (schema/enums.json flag_charge) and has no drawing (src/lib/charges.tsx)`);
  for (const name of GLYPH_VALUES) if (!GLYPHS[name]) bad.push(`shield symbol ${name} is listed (schema/enums.json glyph) and has no drawing (src/lib/glyphs.ts)`);

  // every reader of the layer was exercised above
  for (const name of Object.keys(layer)) if (!used.has(name)) bad.push(`the layer exports ${name}, which this contract never exercises (src/lib/read/contract.ts)`);
  return bad;
}
