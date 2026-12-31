import { displayName, headLine, namesOf, shortName } from "./read";
import { NAME_LANGS, type AtlasData, type Entity } from "./types";

interface Doc {
  entity: Entity;
  keys: string[];
  latin: string[];
  /** What it is, in each language ("医院", "hospital"): a query naming the kind lists every one of it. */
  labels: string[];
  weight: number;
}

interface SearchHit {
  entity: Entity;
  score: number;
}

const KIND_WEIGHT: Record<string, number> = {
  dependency: 30,
  country: 29,
  bloc: 27,
  locality: 26,
  borough: 16,
  party: 15,
  mountain_range: 14,
  volcano: 13,
  river: 13,
  lake: 13,
  peak: 12,
  glacier: 10,
  pass: 9,
  bay: 12,
  fjord: 12,
  ridge: 11,
  island: 11,
  cape: 9,
  strait: 9,
  estuary: 8,
  motorway: 12,
  primary: 9,
  arterial: 6,
  secondary: 4,
  collector: 3,
  rail: 10,
  metro: 7,
  airport: 9,
  spaceport: 9,
  air_base: 8,
  launch_track: 8,
  command_centre: 7,
  port: 8,
  ferry_terminal: 6,
  station: 6,
};

const norm = (s: string) => s.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[\s\-–—·]/g, "");

function isSubsequence(q: string, s: string) {
  let i = 0;
  for (const ch of s) if (ch === q[i] && ++i === q.length) return true;
  return false;
}

type Pinyin = typeof import("pinyin-pro").pinyin;

export class SearchIndex {
  private docs: Doc[];

  /** pinyin-pro carries a large dictionary, so it is loaded on demand. */
  static async create(data: AtlasData): Promise<SearchIndex> {
    const { pinyin } = await import("pinyin-pro");
    return new SearchIndex(data, pinyin);
  }

  private constructor(data: AtlasData, pinyin: Pinyin) {
    this.docs = Object.values(data.entities)
      .map((e) => {
        const [zh, en] = [displayName(e, "zh"), displayName(e, "en")];
        const syllables = pinyin(zh, { toneType: "none", type: "array" });
        const names = namesOf(e);
        const short = shortName(e, "en") === en ? undefined : shortName(e, "en");
        const latin = [
          ...NAME_LANGS.filter((l) => l !== "zh").map((l) => names[l]),
          short,
          syllables.join(""),
          syllables.map((p) => p[0]).join(""),
          e.kind === "route" ? e.ref : undefined,
        ]
          .filter((x): x is string => !!x)
          .map(norm);
        // a division is also found by its plate prefix and its codes
        const codes = e.kind === "division" ? [e.plate, e.plate?.replace("·", ""), e.codes.admin, e.codes.city, e.codes.alpha3, e.codes.numeric, e.codes.zone, e.codes.iso3166_1?.alpha2, e.codes.iso3166_1?.alpha3] : [];
        const keys = [zh, shortName(e, "zh") === zh ? undefined : shortName(e, "zh"), ...codes]
          .filter((x): x is string => !!x)
          .map(norm);
        const weight =
          // a force's subtype (district, division …) is not a division's: forces weigh by their level, higher first
          (e.kind === "force" ? 12 - e.force.level * 3 : (KIND_WEIGHT[e.kind === "route" ? e.class : e.subtype] ?? 5)) +
          ((e.kind === "division" || e.kind === "bloc") && e.population ? Math.log10(e.population) : 0);
        // found by the line over its name: what it is, and for a person their post
        const labels = [headLine(data, e, "zh"), headLine(data, e, "en")].map(norm);
        return { entity: e, keys: [...keys, ...latin], latin, labels, weight };
      });
  }

  /** The best `limit` matches among the entities `accept` lets through, best first: an exact name, then one that
   * starts with the query, then one that contains it; failing all, Latin names with the query's letters in order. */
  search(query: string, limit: number, accept: (e: Entity) => boolean): SearchHit[] {
    const q = norm(query.trim());
    if (!q) return [];
    const docs = this.docs.filter((d) => accept(d.entity));
    const hits: SearchHit[] = [];
    for (const d of docs) {
      let best = 0;
      for (const k of d.keys) {
        if (k === q) best = Math.max(best, 100);
        else if (k.startsWith(q)) best = Math.max(best, 80 - Math.min(20, k.length - q.length));
        else if (k.includes(q)) best = Math.max(best, 55);
      }
      // a query that names the kind outranks a name that only contains it ("医院" finds hospitals before 医院路)
      if (d.labels.includes(q)) best = Math.max(best, 100);
      if (best) hits.push({ entity: d.entity, score: best + d.weight });
    }
    if (!hits.length && q.length >= 3) {
      for (const d of docs) if (d.latin.some((k) => isSubsequence(q, k))) hits.push({ entity: d.entity, score: 25 + d.weight });
    }
    return hits.sort((a, b) => b.score - a.score).slice(0, limit);
  }
}
