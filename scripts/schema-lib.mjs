// The cards' definition (schema/, M313) as the site's scripts read it: the same files and the same notation as
// pipeline/atlas/schema.py (which documents the notation). Used by scripts/gen-schema.mjs, which writes the site's
// types and tables from it, and by scripts/site-test.mjs, which holds every built card to its kind's definition a
// second time, in the language the site is written in.
import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const ROOT = resolve(fileURLToPath(new URL("..", import.meta.url)));
const DIR = join(ROOT, "schema");
const read = (...p) => JSON.parse(readFileSync(join(DIR, ...p), "utf8"));
const plain = (o) => Object.fromEntries(Object.entries(o).filter(([k]) => !k.startsWith("$")));
const bare = (k) => (k.endsWith("?") ? k.slice(0, -1) : k);

/** {card, types, enums, parts, kinds}: each kind with the fields and seats of the parts it includes merged in. */
export function loadSchema() {
  const files = (d) => readdirSync(join(DIR, d)).filter((f) => f.endsWith(".json")).sort();
  const parts = Object.fromEntries(files("parts").map((f) => [f.slice(0, -5), read("parts", f)]));
  const card = read("card.json");
  const kinds = {};
  for (const f of files("kinds")) {
    const k = read("kinds", f);
    const fields = { ...card.fields };
    const seats = [];
    for (const name of k.include ?? []) {
      Object.assign(fields, parts[name].fields);
      seats.push(...(parts[name].seats ?? []));
    }
    for (const key of Object.keys(k.fields ?? {})) {
      delete fields[bare(key)];
      delete fields[bare(key) + "?"];
    }
    Object.assign(fields, k.fields);
    kinds[k.kind] = { ...k, fields, seats: [...(k.seats ?? []), ...seats] };
  }
  return { card, types: plain(read("types.json")), enums: plain(read("enums.json")), parts, kinds };
}

const SCALARS = ["str", "int", "num", "bool", "null", "text", "color"];

/** A type of the notation as a tree: {t, …}, with `doc` and `sealed` where the definition gives them. */
export function parse(t) {
  if (typeof t === "string") {
    if (t.includes(" | ")) return { t: "union", of: t.split(" | ").map((p) => parse(p.trim())) };
    if (t.endsWith("[]")) return { t: "list", of: parse(t.slice(0, -2)) };
    if (SCALARS.includes(t)) return { t };
    if (t === "id" || t.startsWith("id:")) return { t: "id", kinds: t.includes(":") ? t.slice(3).split("|") : [] };
    if (t.startsWith("@")) return { t: "ref", name: t.slice(1) };
    if (t.startsWith("#")) return { t: "enum", name: t.slice(1) };
    throw new Error(`unknown type ${JSON.stringify(t)}`);
  }
  if (!t || typeof t !== "object" || Array.isArray(t)) throw new Error(`a type is a string or an object, not ${JSON.stringify(t)}`);
  const meta = {};
  if ("$doc" in t) meta.doc = t.$doc;
  if ("$sealed" in t) meta.sealed = t.$sealed;
  if ("$type" in t) return { ...parse(t.$type), ...meta };
  if ("$list" in t) return { t: "list", of: parse(t.$list), ...meta };
  if ("$map" in t) return { t: "map", of: parse(t.$map), keys: parse(t.$keys ?? "str"), require: t.$require ?? [], ...meta };
  if ("$union" in t) return { t: "union", of: t.$union.map(parse), ...meta };
  if ("$tuple" in t) return { t: "tuple", of: t.$tuple.map(parse), ...meta };
  if ("$enum" in t) return { t: "lits", values: t.$enum, ...meta };
  if ("$const" in t) return { t: "lits", values: [t.$const], ...meta };
  const unknown = Object.keys(t).find((k) => k.startsWith("$") && !["$doc", "$sealed", "$source", "$extends", "$retired"].includes(k));
  if (unknown) throw new Error(`unknown directive ${unknown}`);
  const ext = t.$extends ?? [];
  return {
    t: "obj",
    extends: (Array.isArray(ext) ? ext : [ext]).map((e) => e.slice(1)),
    fields: Object.fromEntries(Object.entries(t).filter(([k]) => !k.startsWith("$")).map(([k, v]) => [bare(k), { type: parse(v), required: !k.endsWith("?") }])),
    ...meta,
  };
}

/** The fields of the shared shapes (schema/types.json) that have a reader: {field: readers} (M318). A shape's field
 * marked `$sealed` is left out of the shape a component sees, as a kind's own sealed fields are left out of its card. */
export function sealedInShapes(schema) {
  const out = {};
  for (const t of Object.values(schema.types)) {
    const node = parse(t);
    if (node.t === "obj") for (const [k, f] of Object.entries(node.fields)) if (f.type.sealed) out[k] = f.type.sealed;
  }
  return out;
}

/** A checker of built cards against the definition: cardProblems(card, cards) → [[path, message]]. */
export function checker(schema) {
  const types = Object.fromEntries(Object.entries(schema.types).map(([k, v]) => [k, parse(v)]));
  const enums = Object.fromEntries(Object.entries(schema.enums).map(([k, v]) => [k, new Set(Object.keys(v.values))]));
  const kinds = Object.fromEntries(
    Object.entries(schema.kinds).map(([k, d]) => [k, Object.fromEntries(Object.entries(d.fields).map(([f, v]) => [bare(f), { type: parse(v), required: !f.endsWith("?") }]))]),
  );
  const fieldsOf = (node) => {
    if (!node.all) {
      node.all = {};
      for (const name of node.extends) Object.assign(node.all, fieldsOf(types[name]));
      Object.assign(node.all, node.fields);
    }
    return node.all;
  };
  const isObj = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
  const scalar = {
    str: (v) => typeof v === "string",
    int: (v) => Number.isInteger(v),
    num: (v) => typeof v === "number" && Number.isFinite(v),
    bool: (v) => typeof v === "boolean",
    null: (v) => v === null,
    color: (v) => typeof v === "string" && /^#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$/.test(v),
    text: (v) => isObj(v) && Object.keys(v).length === 2 && typeof v.zh === "string" && typeof v.en === "string" && !!v.zh && !!v.en,
  };
  function check(v, node, cards) {
    const t = node.t;
    if (t === "ref") return check(v, types[node.name], cards);
    if (t in scalar) return scalar[t](v) ? null : [["", `is not ${t}`]];
    if (t === "id") {
      if (typeof v !== "string") return [["", "is not an id"]];
      const target = cards[v];
      if (!target) return [["", `names ${v}, which is no card`]];
      if (node.kinds.length && !node.kinds.includes(target.kind)) return [["", `names ${v}, a ${target.kind}, not a ${node.kinds.join(" or ")}`]];
      return null;
    }
    if (t === "enum") return typeof v === "string" && enums[node.name].has(v) ? null : [["", `${JSON.stringify(v)} is not one of ${node.name}`]];
    if (t === "lits") return node.values.includes(v) ? null : [["", `is not ${node.values.map((x) => JSON.stringify(x)).join(" or ")}`]];
    if (t === "list" || t === "tuple") {
      if (!Array.isArray(v) || (t === "tuple" && v.length !== node.of.length)) return [["", t === "list" ? "is not a list" : `is not a list of ${node.of.length}`]];
      const out = [];
      v.forEach((x, i) => {
        for (const [p, m] of check(x, t === "list" ? node.of : node.of[i], cards) ?? []) out.push(["[]" + p, m]);
      });
      return out.length ? out : null;
    }
    if (t === "map") {
      if (!isObj(v)) return [["", "is not a mapping"]];
      const out = node.require.filter((k) => !(k in v)).map((k) => ["", `has no ${k}`]);
      for (const [k, x] of Object.entries(v)) {
        const bad = check(k, node.keys, cards);
        if (bad) out.push(["", `key ${JSON.stringify(k)} ${bad[0][1]}`]);
        for (const [p, m] of check(x, node.of, cards) ?? []) out.push([".*" + p, m]);
      }
      return out.length ? out : null;
    }
    if (t === "union") {
      let best = null;
      for (const n of node.of) {
        const e = check(v, n, cards);
        if (!e) return null;
        if (v !== null && typeof v === "object" && (!best || e.length < best.length)) best = e;
      }
      return best ?? [["", "is none of the types it may be"]];
    }
    if (t === "obj") {
      if (!isObj(v)) return [["", "is not an object"]];
      const fields = fieldsOf(node);
      const out = Object.keys(v).filter((k) => !(k in fields)).map((k) => ["", `unknown key ${JSON.stringify(k)}`]);
      for (const [k, f] of Object.entries(fields)) {
        if (!(k in v)) {
          if (f.required) out.push(["", `has no ${k}`]);
        } else for (const [p, m] of check(v[k], f.type, cards) ?? []) out.push(["." + k + p, m]);
      }
      return out.length ? out : null;
    }
    throw new Error(`unknown node ${t}`);
  }
  const matches = (e, cond) => Object.entries(cond).every(([k, vs]) => vs.includes(e[k]));
  return function cardProblems(e, cards) {
    const fields = kinds[e.kind];
    if (!fields) return [["kind", `${JSON.stringify(e.kind)} is no kind of card`]];
    const out = Object.keys(e).filter((k) => !(k in fields)).map((k) => [k, "is not a field of this kind"]);
    for (const [k, f] of Object.entries(fields)) {
      if (!(k in e)) {
        if (f.required) out.push([k, "is missing"]);
      } else for (const [p, m] of check(e[k], f.type, cards) ?? []) out.push([k + p, m]);
    }
    for (const rule of schema.kinds[e.kind].when ?? []) {
      if ((rule.if && matches(e, rule.if)) || (rule.unless && !matches(e, rule.unless)) || (rule.lacks && !rule.lacks.some((f) => f in e))) {
        for (const f of rule.require ?? []) if (!(f in e)) out.push([f, "is missing for a card of its type"]);
        for (const f of rule.forbid ?? []) if (f in e) out.push([f, "does not apply to a card of its type"]);
      }
    }
    return out;
  };
}
