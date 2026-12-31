import RULES from "./people-rules.json";
import { ID_LOOSE } from "./schema/tables.gen";

/** The person cards' shared rules (people-rules.json, also read by pipeline/atlas/people.py). */
export const NOW: number = RULES.now;

/** A [[id]] link in card text, matched globally; group 1 is the id. A new RegExp each call: a global one keeps state. */
const PLACEHOLDER = new RegExp(RULES.placeholder); // a withheld name or a rule, not a person

export const linkPattern = () => new RegExp(`\\[\\[(${ID_LOOSE})\\]\\]`, "g");

import { displayName } from "./read/names";
import { seatedPeople } from "./read/seats";
import type { AtlasData, Holder } from "./types";

type NameIndex = { re: RegExp | null; ids: Map<string, string | null> };
const indexes = new WeakMap<object, Record<"zh" | "en", NameIndex>>();

/** Every officeholder's full name in each language, longest first, for finding names in card text (M218). The names of
 * people without a card are in it too, as null, so that a shorter name inside a longer one is never linked by mistake
 * (里沃·兰德里亚 inside 里沃·兰德里亚纳索洛). Short or one-word names are left out: too likely to be words. */
export function personNames(data: AtlasData): Record<"zh" | "en", NameIndex> {
  const cached = indexes.get(data.entities);
  if (cached) return cached;
  const ids = { zh: new Map<string, string | null>(), en: new Map<string, string | null>() };
  const add = ({ zh, en, id }: Holder) => {
    if (PLACEHOLDER.test(en)) return;
    const pid = id ?? null; // a holder's id is their card (the build writes it only for a card that exists)
    if (zh.length >= 3 && !ids.zh.get(zh)) ids.zh.set(zh, pid);
    if (/\s/.test(en.trim()) && !ids.en.get(en)) ids.en.set(en, pid);
  };
  // everyone a card seats, by the seats its kind's definition lists (M313), and everyone with a card
  for (const e of Object.values(data.entities)) {
    if (e.kind === "person") add({ zh: displayName(e, "zh"), en: displayName(e, "en"), id: e.id });
    else seatedPeople(e).forEach(add);
  }
  // M229: a force's name and its other names link its card wherever a text gives them in full (the build checks that
  // no name belongs to two forces); a person's name of the same spelling keeps the link
  const forces = { zh: new Map<string, string | null>(), en: new Map<string, string | null>() };
  const put = (m: Map<string, string | null>, n: string, id: string) => m.set(n, m.has(n) && m.get(n) !== id ? null : id);
  for (const e of Object.values(data.entities)) {
    if (e.kind !== "force") continue;
    for (const zh of [displayName(e, "zh"), ...(e.force.aliases?.zh ?? [])]) if (zh.length >= 3) put(forces.zh, zh, e.id);
    for (const en of [displayName(e, "en"), ...(e.force.aliases?.en ?? [])]) if (/\s/.test(en.trim())) put(forces.en, en, e.id);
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
