// The site's test (M312, M313): every card of the built data held to its kind's definition (schema/, by the checker
// of scripts/schema-lib.mjs: the same definition the site's types are generated from, so a card that passes is one
// those types describe), then every reader of src/lib/read run over every card, by the contract in
// src/lib/read/contract.ts. Needs a build in public/data (or --data <folder> with entities.json, manifest.json and divisions.geojson).
//
//   node scripts/site-test.mjs
//   node scripts/site-test.mjs --data <folder>     another build (used to show the test failing)
//
// The site's modules are TypeScript with JSX and JSON imports, so they are loaded through Vite, as the app is.
import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createServer } from "vite";
import { checker, loadSchema } from "./schema-lib.mjs";

const root = resolve(fileURLToPath(new URL("..", import.meta.url)));
const at = process.argv.indexOf("--data");
const folder = at > 0 ? resolve(process.argv[at + 1]) : join(root, "public/data");
const read = (name) => {
  try {
    return JSON.parse(readFileSync(join(folder, name), "utf8"));
  } catch (err) {
    console.error(`site test: cannot read ${join(folder, name)} (${err.message}); build the data first: python pipeline/build.py`);
    process.exit(2);
  }
};
const data = { manifest: read("manifest.json"), entities: read("entities.json"), layers: {}, graph: { nodes: [], edges: [], roads: [], places: {} } };

// 1. every card parses against its kind (one line per kind, field and fault, as the build reports them)
const cardProblems = checker(loadSchema());
const faults = new Map();
for (const e of Object.values(data.entities))
  for (const [path, message] of cardProblems(e, data.entities)) {
    const key = `${e.kind} \`${path}\` ${message.replace(/names \S+, /, "names an id, ")}`;
    faults.set(key, [...(faults.get(key) ?? []), e.id]);
  }
const parseProblems = [...faults].map(([key, ids]) => `schema: ${key}: ${ids.length} card${ids.length > 1 ? "s" : ""} (first: ${ids[0]})`);

// 1b. no card shows a {{token}}: the build fills every figure and record its text names (M314, pipeline/atlas/figures.py)
const unfilled = (o, at) =>
  typeof o === "string" ? (o.includes("{{") || o.includes("}}") ? [at] : [])
  : o && typeof o === "object" ? Object.entries(o).flatMap(([k, v]) => unfilled(v, at ? `${at}.${k}` : k)) : [];
for (const e of Object.values(data.entities))
  for (const at of unfilled(e, "")) parseProblems.push(`${e.id} \`${at}\`: a {{token}} the build did not fill`);

// 2. every reader gives what it must
const server = await createServer({ root, configFile: false, appType: "custom", logLevel: "error", server: { middlewareMode: true, hmr: false, ws: false }, optimizeDeps: { noDiscovery: true } });
// the colour the map draws each division in
const mapColours = Object.fromEntries(read("divisions.geojson").features.map((f) => [f.properties.id, f.properties.color]).filter(([, c]) => c));
let problems;
try {
  const { checkContract } = await server.ssrLoadModule("/src/lib/read/contract.ts");
  problems = [...parseProblems, ...checkContract(data, mapColours)];
} finally {
  await server.close();
}

const n = Object.keys(data.entities).length;
if (problems.length) {
  console.error(`site test: ${problems.length} problem${problems.length > 1 ? "s" : ""} in ${n} cards`);
  for (const p of problems.slice(0, 40)) console.error("  - " + p);
  if (problems.length > 40) console.error(`  … and ${problems.length - 40} more`);
  if (process.env.GITHUB_ACTIONS) console.log(`::error title=site test::${problems.length} problems, first: ${problems[0]}`);
  process.exit(1);
}
console.log(`site test ok: ${n} cards are each as their kind's definition says, and every reader gave what it must for them`);
