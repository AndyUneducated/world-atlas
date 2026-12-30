import RULES from "./people-rules.json";

/** The person cards' shared rules (people-rules.json, also read by pipeline/atlas/people.py). */
export const NOW: number = RULES.now;
const ROLE_ORDER: readonly string[] = RULES.role_order;

/** A [[id]] link in card text, matched globally; group 1 is the id. A new RegExp each call: a global one keeps state. */
const PLACEHOLDER = new RegExp(RULES.placeholder); // a withheld name or a rule, not a person

export const linkPattern = () => new RegExp(RULES.link, "g");

/** Where a role stands in ROLE_ORDER; an unknown role after all the known ones. */
export const roleRank = (role?: string) => {
  const i = ROLE_ORDER.indexOf(role ?? "");
  return i < 0 ? ROLE_ORDER.length : i;
};

import type { AtlasData, Entity } from "./types";

type NameIndex = { re: RegExp | null; ids: Map<string, string | null> };
const indexes = new WeakMap<object, Record<"zh" | "en", NameIndex>>();

/** Every officeholder's full name in each language, longest first, for finding names in card text (M218). The names of
 * people without a card are in it too, as null, so that a shorter name inside a longer one is never linked by mistake
 * (里沃·兰德里亚 inside 里沃·兰德里亚纳索洛). Short or one-word names are left out: too likely to be words. */
/** What is written after a person's name, wherever it is written: the card's head, a list of an order's holders,
 * the explore panel, search (M311). The build takes it from the person's own card (`post`); nothing else is read
 * for it, so the places cannot disagree. Undefined for a person with no post, who then has no such line. */
export function personPost(e: Entity, lang: "zh" | "en"): string | undefined {
  return e.post?.[lang];
}

/** Since when a person has held the post after their name; undefined for one who holds none (a former holder). */
export function personPostSince(e: Entity): string | undefined {
  return e.post && !e.post.until ? e.post.since : undefined;
}

export function personNames(data: AtlasData): Record<"zh" | "en", NameIndex> {
  const cached = indexes.get(data.entities);
  if (cached) return cached;
  const ids = { zh: new Map<string, string | null>(), en: new Map<string, string | null>() };
  const add = (n: unknown) => {
    if (!n || typeof n !== "object") return;
    const { zh, en, id } = n as { zh?: unknown; en?: unknown; id?: unknown };
    if (typeof zh !== "string" || typeof en !== "string" || PLACEHOLDER.test(en)) return;
    const pid = typeof id === "string" && data.entities[id] ? id : null;
    if (zh.length >= 3 && !ids.zh.get(zh)) ids.zh.set(zh, pid);
    if (/\s/.test(en.trim()) && !ids.en.get(en)) ids.en.set(en, pid);
  };
  const walk = (x: unknown): void => {
    if (Array.isArray(x)) x.forEach(walk);
    else if (x && typeof x === "object") {
      const o = x as Record<string, unknown>;
      add(o.name);
      if (Array.isArray(o.judges)) o.judges.forEach(add);
      for (const v of Object.values(o)) if (v && typeof v === "object") walk(v);
    }
  };
  for (const e of Object.values(data.entities) as Entity[]) {
    if (e.kind === "person") add({ ...e.names, id: e.id });
    else if (e.kind === "division" || e.kind === "party" || e.kind === "organization" || e.kind === "bloc" || e.kind === "force") walk(e);
  }
  // M229: a force's name and its other names link its card wherever a text gives them in full (the build checks that
  // no name belongs to two forces); a person's name of the same spelling keeps the link
  const forces = { zh: new Map<string, string | null>(), en: new Map<string, string | null>() };
  const put = (m: Map<string, string | null>, n: string, id: string) => m.set(n, m.has(n) && m.get(n) !== id ? null : id);
  for (const e of Object.values(data.entities) as Entity[]) {
    if (e.kind !== "force") continue;
    for (const zh of [e.names.zh, ...(e.force?.aliases?.zh ?? [])]) if (zh.length >= 3) put(forces.zh, zh, e.id);
    for (const en of [e.names.en, ...(e.force?.aliases?.en ?? [])]) if (/\s/.test(en.trim())) put(forces.en, en, e.id);
  }
  for (const l of ["zh", "en"] as const) for (const [n, id] of forces[l]) if (id && !ids[l].get(n)) ids[l].set(n, id);
  const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const build = (m: Map<string, string | null>, latin: boolean): NameIndex => {
    const names = [...m.keys()].sort((a, b) => b.length - a.length).map(esc);
    if (!names.length) return { re: null, ids: m };
    const body = `(${names.join("|")})`;
    return { re: new RegExp(latin ? `(?<![\\p{L}])${body}(?![\\p{L}])` : body, latin ? "gu" : "g"), ids: m };
  };
  const out = { zh: build(ids.zh, false), en: build(ids.en, true) };
  indexes.set(data.entities, out);
  return out;
}
