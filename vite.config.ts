import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { gzipSync } from "node:zlib";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

/** data/sizes.json (M288): each data file's size as stored and as gzip sends it, for the progress of the loading
 * screen, which counts decompressed bytes and shows compressed ones (src/lib/data.ts). Written into the build from
 * the data it ships; the dev server does not compress, so there it gives the stored sizes alone and no gzip size. */
function dataSizes(): Plugin {
  const dir = "public/data";
  const sizes = (size: (path: string) => [number, number]) =>
    JSON.stringify(Object.fromEntries((existsSync(dir) ? readdirSync(dir) : []).filter((f) => /\.(geo)?json$/.test(f)).map((f) => [f, size(`${dir}/${f}`)])));
  return {
    name: "atlas-data-sizes",
    configureServer(server) {
      server.middlewares.use("/data/sizes.json", (_req, res) => {
        res.setHeader("Content-Type", "application/json");
        res.end(sizes((path) => [statSync(path).size, 0]));
      });
    },
    generateBundle() {
      const source = sizes((path) => {
        const bytes = readFileSync(path);
        return [bytes.length, gzipSync(bytes).length];
      });
      this.emitFile({ type: "asset", fileName: "data/sizes.json", source });
    },
  };
}

export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss(), dataSizes()],
  worker: { format: "es" },
  build: {
    chunkSizeWarningLimit: 1500,
  },
});
