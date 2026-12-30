import EXPLORE from "../explore-groups.json";
import { typeHeading, typeName } from "../i18n";
import { linkPattern } from "../people";
import type { AtlasData, Entity, Lang } from "../types";
import BELONGING from "./belonging.json";
import type { DateValue, MarkType } from "./index";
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
 * How each kind of card belongs is not restated here: it is read from ./belonging.json, the file the build writes
 * the data by. Returns the problems, each naming a card by its id; never a card's text. */

const LANGS: Lang[] = ["zh", "en"];
const COLOUR = /^#[0-9a-fA-F]{6}$/;
const [LOCATED, STATED, STATELESS] = [new Set(BELONGING.located), new Set(BELONGING.stated), new Set(BELONGING.stateless)];
const ANCHORED: Record<string, string> = BELONGING.anchored;
/** The mark of each kind of card whose mark is a picture the build guarantees (belonging.json `pictures`). */
const PICTURE_MARK: Record<keyof typeof BELONGING.pictures, MarkType> = { person: "portrait", force: "insignia", order: "medal", company: "logo" };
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

  for (const e of all) {
    const group = L.isCompany(e) ? "company" : e.kind;
    // where it belongs
    if (!LOCATED.has(e.kind) && !(e.kind in ANCHORED) && !STATELESS.has(e.kind)) bad.push(`${e.id}: no rule says where a ${e.kind} belongs (belonging.json)`);
    const above = attempt(e, "ancestorsOf", () => L.ancestorsOf(data, e));
    if (above?.length && attempt(e, "ancestorsOf", () => L.ancestorsOf(data, above[0]).map((a) => a.id).join()) !== above.slice(1).map((a) => a.id).join())
      bad.push(`${e.id}: what it lies under is not in order, nearest first`);
    if (LOCATED.has(e.kind) && above?.some(L.holdsNoLand)) bad.push(`${e.id}: lies under a state that holds no land`);
    if (above?.some((a) => !L.isWithin(e, a.id)) || !L.isWithin(e, e.id)) bad.push(`${e.id}: isWithin does not hold for what it lies under`);
    if (above?.length && L.nearestAbove(data, e, () => true) !== above[0]) bad.push(`${e.id}: nearestAbove does not start at the nearest`);
    const direct = raw(e).parent ?? raw(e).in;
    if (direct && attempt(e, "parentOf", () => L.parentOf(data, e)?.id) !== direct) bad.push(`${e.id}: its parent ${direct} is not the first thing it lies under`);
    if (e.kind === "place" || (e.kind === "division" && UNDER.has(e.subtype ?? ""))) attempt(e, "ownParent", () => L.ownParent(data, e));
    const state = attempt(e, "stateOf", () => L.stateOf(data, e));
    if (state && !(state.kind === "division" && (state.subtype === "country" || state.subtype === "dependency"))) bad.push(`${e.id}: its state ${state.id} is no state or territory`);
    if (STATED.has(e.kind)) attempt(e, "ownState", () => L.ownState(data, e));
    if (STATELESS.has(e.kind) && state) bad.push(`${e.id}: a ${e.kind} belongs to no one state, but has ${state.id}`);
    if (e.kind === "order") attempt(e, "issuerOf", () => L.issuerOf(data, e));
    attempt(e, "seatOf", () => L.seatOf(data, e));
    // a card across several states: two or more that hold land, and no one state
    const across = attempt(e, "spansOf", () => L.spansOf(data, e)) ?? [];
    if (across.length === 1 || across.some((s) => L.holdsNoLand(s) || L.isRegistryCountry(s))) bad.push(`${e.id}: spans what is not two or more states that hold land`);
    if (across.length && state) bad.push(`${e.id}: spans several states and has one state too`);
    if (across.length) for (const lang of LANGS) if (!L.acrossLabel(across, lang).trim()) bad.push(`${e.id}: nothing written for the states it crosses`);
    const where = attempt(e, "whereOf", () => L.whereOf(data, e));
    if (e.kind === "route") {
      if (!where) bad.push(`${e.id}: a route that lies in nothing and across nothing`);
      L.onIsland(e);
      if (SENTENCED.has(e.network ?? "") && e.stats?.length_km === undefined) bad.push(`${e.id}: a street or road without its length`);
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
    const want = group in PICTURE_MARK ? PICTURE_MARK[group as keyof typeof PICTURE_MARK] : undefined;
    if (mark && want && mark.type !== want) bad.push(`${e.id}: a ${group} has the mark ${want}, this one ${mark.type}`);
    if (mark?.type === "medal" && !mark.ribbon.length) bad.push(`${e.id}: its ribbon has no stripes`);
    if (mark?.type === "flag" && (mark.of !== e || !L.hasFlag(e) || L.flagOf(e) === undefined)) bad.push(`${e.id}: its mark is a flag that is not its own`);
    attempt(e, "fliesFlagOf", () => L.fliesFlagOf(data, e));
    if (group === "company") attempt(e, "logoOf", () => L.logoOf(e));
    attempt(e, "pictureOf", () => L.pictureOf(e));
    if (e.symbols) for (const lang of LANGS) if (attempt(e, `emblemsAs (${lang})`, () => L.emblemsAs(e, lang).trim()) === "") bad.push(`${e.id}: emblemsAs (${lang}) is empty`);

    // the name of its type, and the line over its name
    for (const lang of LANGS) {
      if (attempt(e, `typeName (${lang})`, () => typeName(e, lang).trim()) === "") bad.push(`${e.id}: typeName (${lang}) is empty`);
      if (attempt(e, `headLine (${lang})`, () => L.headLine(e, lang).trim()) === "") bad.push(`${e.id}: headLine (${lang}) is empty`);
    }

    // a person's line and place in a list
    if (e.kind === "person") {
      if (!L.personPost(e, "zh") !== !L.personPost(e, "en")) bad.push(`${e.id}: the line after their name is written in one language only`);
      attempt(e, "personRank", () => L.personRank(e));
      if (L.personSeats(e).some((id) => !id)) bad.push(`${e.id}: seated on a card with no id`);
      date(e, "post.since", L.personPostSince(e));
      date(e, "born.date", e.person?.born?.date);
      date(e, "died.date", e.person?.died?.date);
      for (const [i, p] of (e.person?.posts ?? []).entries()) attempt(e, `posts[${i}]`, () => LANGS.forEach((lang) => L.formatSpan(p.since, p.until, lang, "figures")));
      for (const [i, c] of (e.person?.career ?? []).entries()) attempt(e, `career[${i}].when`, () => LANGS.forEach((lang) => L.formatWhen(c.when, lang)));
    }

    // dates
    date(e, "order.established", e.order?.established);
    date(e, "force.founded", e.force?.founded);
    if (e.force?.founded !== undefined) attempt(e, "force.founded", () => L.yearOf(e.force!.founded!));
    date(e, "founded", e.founded);
    date(e, "international.since", e.international?.since);
    if (e.international?.since !== undefined) attempt(e, "international.since", () => LANGS.forEach((lang) => L.formatSpan(e.international!.since!, undefined, lang)));
    for (const [i, x] of (e.treaties ?? []).entries()) date(e, `treaties[${i}].year`, x.year);
    if (e.conflict) {
      const { start, end } = e.conflict;
      attempt(e, "conflict years", () => LANGS.forEach((lang) => L.formatSpan(start, end, lang)));
      attempt(e, "conflict years, in figures", () => LANGS.forEach((lang) => L.formatSpan(L.yearOf(start), end === undefined ? undefined : L.yearOf(end), lang, "figures")));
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
  if (flagged && L.flagOf(L.withFlag(flagged, "china")) !== "china") bad.push("withFlag does not give the card the flag");
  if (!COLOUR.test(L.ATLAS_COLOR)) bad.push("the atlas's own colour is not #RRGGBB");

  // every heading of the explore panel's lists by type
  for (const subtype of [...Object.values(EXPLORE.natural).flat(), ...EXPLORE.organizations])
    for (const lang of LANGS) {
      try {
        if (!typeHeading(subtype, lang).trim()) bad.push(`type ${subtype}: an empty heading (${lang})`);
      } catch (err) {
        bad.push(`type ${subtype}: ${err instanceof Error ? err.message : String(err)}`);
      }
    }

  // every reader of the layer was exercised above
  for (const name of Object.keys(layer)) if (!used.has(name)) bad.push(`the layer exports ${name}, which this contract never exercises (src/lib/read/contract.ts)`);
  return bad;
}
