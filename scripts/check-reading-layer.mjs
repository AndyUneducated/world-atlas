// The reading layer's boundary (M312, docs/engineering.md §4): fails when a file of src/ outside src/lib/read reads
// what has a reader. The rules are data, kept beside the readers: src/lib/read/layer.json.
//
//   node scripts/check-reading-layer.mjs            check src/
//   node scripts/check-reading-layer.mjs <file>...  check these files instead, with no exceptions (used to show
//                                                   the check failing)
//
// What is guaranteed, and by what:
//   1. tsc: the sealed fields (`$sealed` in the cards' definition, schema/kinds/) are not in the generated card
//      types, so a read of one from a value typed Entity does not compile. This is the mechanism; everything below is a second net for the ways round a type.
//   2. this script, in every file of src/ outside the layer:
//      - no sealed name is read as a property of anything: .name, ?.name, a quoted key;
//      - no sealed name is destructured out of a cast (over any number of lines);
//      - no inline object type names a sealed field (an annotation, a parameter's type, an intersection, a cast:
//        `const s: { id: string; state?: string } = e`), so a card cannot be given a second, unsealed type on the
//        spot;
//      - no cast or `any` (as any, as unknown as, a cast to a written shape, an `any` annotation, keyof Entity);
//      - no card copied out of its type (JSON.parse(JSON.stringify(…)), structuredClone);
//      - not the raw type itself, nor the patterns of layer.json.
//      The same holds for a field of a shared shape marked `$sealed` in schema/types.json (M318: `career`).
//      Comments are taken out first (block comments too, and not the text of a template literal, which is code's
//      own text). An exception is a named place where the same word is something else; one that no longer matches
//      anything is itself a failure, so the list cannot rot.
// What is NOT guaranteed: a sealed field can still be read without tripping either, by code written to do so:
//   - through a type declared by name outside the layer that has the field (`type Shape = { state?: string }`,
//     then `const s: Shape = e; const { state } = s`): a declared type cannot be told from the atlas's own honest
//     types that happen to share a word (a plate's `color`, a download's `state`);
//   - a card walked as a bag of keys (Object.entries(e), for…in), a key that arrives as a variable through a helper
//     (get(e, key)), `"state" in e`.
// These are left to review. The site test does not depend on them: it holds the data to the readers, not the
// components to the layer.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { loadSchema, parse, sealedInShapes } from "./schema-lib.mjs";

const root = resolve(fileURLToPath(new URL("..", import.meta.url)));
const rules = JSON.parse(readFileSync(join(root, "src/lib/read/layer.json"), "utf8"));
const problems = [];

// 1. which fields are sealed is said by the cards' definition (`$sealed` in schema/kinds/<kind>.json, M313), from
//    which scripts/gen-schema.mjs writes the types: a sealed field is in no card type a component sees. layer.json
//    only lists, per field, the places where the same word is something else.
const sealedBy = {};
for (const d of Object.values(loadSchema().kinds))
  for (const [k, v] of Object.entries(d.fields)) {
    const node = parse(v);
    if (node.sealed) sealedBy[k.replace(/\?$/, "")] = node.sealed;
  }
// and a field of a shared shape that has a reader (schema/types.json, M318: a person's career)
Object.assign(sealedBy, sealedInShapes(loadSchema()));
const listed = new Set(Object.keys(sealedBy));
for (const f of Object.keys(rules.sealed)) if (!listed.has(f)) problems.push(`src/lib/read/layer.json: exceptions are listed for \`${f}\`, which no kind's definition seals (schema/kinds/: $sealed)`);
const readerOf = (f) => sealedBy[f];
const exceptOf = (f) => rules.sealed[f]?.except ?? {};
// and the generated types are those the definition gives (a sealed field hand-added to a card type would show here)
const gen = spawnSync(process.execPath, [join(root, "scripts/gen-schema.mjs"), "--check"], { encoding: "utf8" });
if (gen.status !== 0) problems.push((gen.stderr || gen.stdout).trim().split("\n")[0]);

// 2. no file outside the layer reads a sealed name, casts, or matches a ban
const walk = (dir) =>
  readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path) : /\.(ts|tsx)$/.test(name) ? [path] : [];
  });
/** The source with its comments blanked (a comment may name what it explains), line for line. Strings and template
 * literals are kept, and read as such: `//` inside one is text, and the code inside `${…}` is code. */
function uncommented(src) {
  let out = "";
  const stack = []; // "'" | '"' | "`" for a string being read, a number for the brace depth inside a template's ${…}
  for (let i = 0; i < src.length; i++) {
    const [c, d] = [src[i], src[i + 1]];
    const top = stack.at(-1);
    if (typeof top === "string") {
      out += c;
      if (c === "\\") out += src[++i] ?? "";
      else if (top === "`" && c === "$" && d === "{") (stack.push(0), (out += src[++i]));
      else if (c === top || (c === "\n" && top !== "`")) stack.pop();
    } else if (c === "/" && d === "/") {
      while (i < src.length && src[i] !== "\n") i++;
      out += "\n";
    } else if (c === "/" && d === "*") {
      const end = src.indexOf("*/", i + 2);
      const stop = end < 0 ? src.length : end + 2;
      out += src.slice(i, stop).replace(/[^\n]/g, " ");
      i = stop - 1;
    } else {
      out += c;
      if (c === "'" || c === '"' || c === "`") stack.push(c);
      else if (typeof top === "number" && c === "{") stack[stack.length - 1]++;
      else if (typeof top === "number" && c === "}") top === 0 ? stack.pop() : stack[stack.length - 1]--;
    }
  }
  return out;
}

const given = process.argv.slice(2).map((f) => resolve(f));
const files = given.length ? given : walk(join(root, "src"));
const used = new Set(); // the exceptions that matched something
const fields = [...listed];
// .name / ?.name with what it is read from (the last word before it), a quoted key, a key of a destructuring pattern
const property = new RegExp(`([\\w$]*)[\\])!]*\\??\\.(${fields.join("|")})\\b(?!\\s*[:(]\\s*\\w*\\s*=>)`, "g");
const quoted = new RegExp(`\\[\\s*["'\`](${fields.join("|")})["'\`]\\s*(?:as\\b[^\\]]*)?\\]`, "g");
// over the whole file, not line by line: a destructuring from a cast, and an inline object type that names a sealed field
const destructured = new RegExp(`(?:const|let|var)\\s*\\{[^}]*\\b(${fields.join("|")})\\b[^}]*\\}\\s*=\\s*[^;]*?\\bas\\b`, "g");
const TYPE_WORD = "(?:string|number|boolean|unknown|any|never|null|undefined|[A-Z][\\w.]*)(?:\\[\\])?";
const inlineType = new RegExp(`(?::|&|\\bas\\b|<|\\|)\\s*\\{[^{}]*?\\b(${fields.join("|")})(?:\\?\\s*:|\\s*:\\s*${TYPE_WORD}\\s*[;,}|&\\[])`, "g");
const casts = rules.casts.patterns.map((p) => new RegExp(p));
// `whole`: matched over the whole file, so a pattern may run from one line to the next
// `words: "roads"`: the ban's pattern is made from the definition, not typed: the name of every class of road in every road
// system and of every network (schema/enums.json), in zh anywhere and in en where a sentence says "is a …" of it
const enums = JSON.parse(readFileSync(join(root, "schema/enums.json"), "utf8"));
const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
function roadWords() {
  const rows = [...Object.values(enums.network.values), ...Object.values(enums.road_system.values).flatMap((v) => Object.values(v.words))];
  const zh = [...new Set(rows.map((r) => r.zh))].sort((a, b) => b.length - a.length).map(escape);
  const en = [...new Set(rows.map((r) => r.en.toLowerCase()))].sort((a, b) => b.length - a.length).map(escape);
  return `${zh.join("|")}|\\b(?:is|are) an? (?:${en.join("|")})\\b`;
}
const patternOf = (b) => {
  if (b.words === "roads") return roadWords();
  if (typeof b.pattern !== "string") throw new Error(`src/lib/read/layer.json: a ban has a pattern, or words: "roads"`);
  return b.pattern;
};
const bans = rules.bans.map((b) => ({ re: new RegExp(patternOf(b), b.whole ? "gm" : ""), why: b.why, allow: b.allow ?? [], whole: !!b.whole }));
let checked = 0;
for (const path of files) {
  const rel = relative(root, path).replaceAll("\\", "/");
  if (!given.length && [...rules.layer, ...rules.generated].some((p) => rel.startsWith(p))) continue;
  checked++;
  const report = (i, line, why) => problems.push(`${rel}:${i + 1}: ${why}\n      ${line.trim().slice(0, 170)}`);
  const source = readFileSync(path, "utf8");
  const lines = source.split("\n");
  const code = uncommented(source);
  const lineOf = (at) => code.slice(0, at).split("\n").length - 1;
  for (const m of code.matchAll(destructured)) report(lineOf(m.index), lines[lineOf(m.index)], `\`${m[1]}\` is destructured from a cast; it has a reader: ${readerOf(m[1])} (src/lib/read)`);
  for (const m of code.matchAll(inlineType)) {
    const i = lineOf(m.index + m[0].length - 1);
    if (!given.length && rules.shapes.files.includes(rel)) continue;
    const ok = !given.length && rules.shapes.allow.find((a) => a.file === rel && lines[i].includes(a.has));
    if (ok) used.add(`shape|${ok.file}|${ok.has}`);
    else report(i, lines[i], `an inline object type names \`${m[1]}\`, a sealed field of a card (${readerOf(m[1])}); a shape that is no card is listed in layer.json \`shapes.allow\``);
  }
  for (const b of bans) if (b.whole && (given.length || !b.allow.includes(rel))) for (const m of code.matchAll(b.re)) report(lineOf(m.index), lines[lineOf(m.index)], b.why);
  code
    .split("\n")
    .forEach((code, i) => {
      const line = lines[i];
      for (const m of code.matchAll(property)) {
        const key = `${rel}: ${m[1]}`;
        if (!given.length && exceptOf(m[2])[key]) used.add(`${m[2]}|${key}`);
        else report(i, line, `\`${m[2]}\` has a reader: ${readerOf(m[2])} (src/lib/read)`);
      }
      for (const m of code.matchAll(quoted)) report(i, line, `\`${m[1]}\` has a reader: ${readerOf(m[1])} (src/lib/read)`);
      if (casts.some((re) => re.test(code))) {
        const ok = !given.length && rules.casts.allow.find((a) => a.file === rel && code.includes(a.has));
        if (ok) used.add(`cast|${ok.file}|${ok.has}`);
        else report(i, line, rules.casts.why);
      }
      for (const b of bans) if (!b.whole && (given.length || !b.allow.includes(rel)) && b.re.test(code)) report(i, line, b.why);
    });
}
// 3. no exception is left over from code that has gone
if (!given.length) {
  for (const [field, v] of Object.entries(rules.sealed)) for (const key of Object.keys(v.except ?? {})) if (!used.has(`${field}|${key}`)) problems.push(`src/lib/read/layer.json: the exception for \`${field}\` at "${key}" matches nothing any more; remove it`);
  for (const a of rules.shapes.allow) if (!used.has(`shape|${a.file}|${a.has}`)) problems.push(`src/lib/read/layer.json: the shape allowed in ${a.file} ("${a.has}") matches nothing any more; remove it`);
  for (const a of rules.casts.allow) if (!used.has(`cast|${a.file}|${a.has}`)) problems.push(`src/lib/read/layer.json: the cast allowed in ${a.file} ("${a.has}") matches nothing any more; remove it`);
}

if (problems.length) {
  console.error(`reading layer: ${problems.length} problem${problems.length > 1 ? "s" : ""}`);
  for (const p of problems) console.error("  - " + p);
  process.exit(1);
}
console.log(`reading layer ok: ${checked} files outside src/lib/read, ${listed.size} sealed fields, ${casts.length} kinds of cast and ${bans.length} patterns banned`);
