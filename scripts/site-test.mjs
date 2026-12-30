// The site's test (M312): every reader of src/lib/read run over every card of the built data, by the contract in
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

const server = await createServer({ root, configFile: false, appType: "custom", logLevel: "error", server: { middlewareMode: true, hmr: false, ws: false }, optimizeDeps: { noDiscovery: true } });
// the colour the map draws each division in
const mapColours = Object.fromEntries(read("divisions.geojson").features.map((f) => [f.properties.id, f.properties.color]).filter(([, c]) => c));
let problems;
try {
  const { checkContract } = await server.ssrLoadModule("/src/lib/read/contract.ts");
  problems = checkContract(data, mapColours);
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
console.log(`site test ok: every reader gave what it must for ${n} cards`);
