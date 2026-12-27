import type { FeatureCollection } from "geojson";
import { LAYER_FILES, type AtlasData, type Entity, type LayerFile, type Manifest, type RoadGraph } from "./types";

/** Absolute base URL of the app; MapLibre needs absolute URLs for tiles and glyphs. */
export const BASE_URL = new URL(import.meta.env.BASE_URL, window.location.href).href;

export const EMPTY_FC: FeatureCollection = { type: "FeatureCollection", features: [] };

/** A data file that did not arrive or could not be read: which one, the HTTP status if the server refused it, and
 * whether it was the content and not the connection that failed. */
export class LoadError extends Error {
  constructor(
    readonly file: string,
    readonly status?: number,
    readonly broken = false,
  ) {
    super(`Failed to load ${file}${status ? `: HTTP ${status}` : ""}`);
  }
}

/** How far the first load has come (M288), in bytes as they cross the network. `total` is null while it is not
 * known; `parsing`: every byte is here and the files are being read. */
export interface LoadProgress {
  received: number;
  total: number | null;
  parsing: boolean;
}

/** data/sizes.json, written with the site (vite.config.ts): each data file's size as stored and as gzip sends it. */
type Sizes = Record<string, [raw: number, gzip: number]>;

/** Long enough for the page to draw what was just reported before a large file is parsed, which blocks it. */
const paint = () => new Promise((done) => setTimeout(done, 50));

/** The data the map starts with. `report` hears how far the download has come, a few times a second.
 *
 * The server sends the files compressed, a stream hands over the bytes after decompression, and the compressed
 * size of what has arrived so far is not to be had. So each file's share is measured in decompressed bytes against
 * its stored size, and counted in its size on the wire: the response's own length where it gives one, else the
 * size sizes.json expects. What is reported never goes back and never passes the total. */
export async function loadAtlas(report: (p: LoadProgress) => void = () => {}, signal?: AbortSignal): Promise<AtlasData> {
  // one failure stops the other downloads
  const stop = new AbortController();
  signal?.addEventListener("abort", () => stop.abort());
  const files: { raw: number; wire: number; got: number; done: boolean }[] = [];
  let sizes: Sizes | null = null;
  let fraction = 0;
  let reported = 0;
  const tell = (now = false) => {
    if (!now && performance.now() - reported < 100) return;
    reported = performance.now();
    const parsing = files.every((f) => f.done);
    if (files.some((f) => !f.raw)) return report({ received: files.reduce((a, f) => a + f.got, 0), total: null, parsing });
    const total = files.reduce((a, f) => a + f.wire, 0);
    fraction = Math.max(fraction, files.reduce((a, f) => a + f.wire * Math.min(1, f.got / f.raw), 0) / total);
    report({ received: fraction * total, total, parsing });
  };

  async function get<T>(path: string, counted = true): Promise<T> {
    const [raw, gzip] = sizes?.[path] ?? [0, 0];
    const file = { raw, wire: gzip || raw, got: 0, done: false };
    if (counted) files.push(file);
    try {
      const res = await fetch(`${BASE_URL}data/${path}`, { signal: stop.signal });
      if (!res.ok) throw new LoadError(path, res.status);
      if (!counted || !res.body) return (await res.json()) as T;
      const length = Number(res.headers.get("content-length")) || 0;
      if (!res.headers.get("content-encoding")) file.raw = file.wire = length || file.raw;
      else if (length) file.wire = length;
      const chunks: Uint8Array<ArrayBuffer>[] = [];
      const reader = res.body.getReader();
      for (let part = await reader.read(); !part.done; part = await reader.read()) {
        chunks.push(part.value);
        file.got += part.value.length;
        tell();
      }
      file.raw ||= file.got;
      file.got = file.raw;
      file.done = true;
      tell(true);
      // the last file in: say that the files are being read before reading the largest of them
      if (files.every((f) => f.done)) await paint();
      return (await new Response(new Blob(chunks)).json()) as T;
    } catch (e) {
      stop.abort();
      throw e instanceof LoadError ? e : new LoadError(path, undefined, e instanceof SyntaxError);
    }
  }

  const manifestReq = get<Manifest>("manifest.json", false);
  // without the sizes the map still loads; the screen then counts what arrives and has no total to give
  const sizesReq = fetch(`${BASE_URL}data/sizes.json`, { signal: stop.signal }).then((res) => (res.ok ? (res.json() as Promise<Sizes>) : null));
  [sizes] = await Promise.all([sizesReq.catch(() => null), manifestReq]);
  // Layers in the tile archive are drawn from tiles; their GeoJSON is only fetched without one.
  const tiled = (await manifestReq).tiles?.layers ?? [];
  const [manifest, entities, graph, ...layerData] = await Promise.all([
    manifestReq,
    get<Record<string, Entity>>("entities.json"),
    get<RoadGraph>("graph.json"),
    ...LAYER_FILES.map((name) => (tiled.includes(name) ? EMPTY_FC : get<FeatureCollection>(`${name}.geojson`))),
  ]);
  const layers = Object.fromEntries(LAYER_FILES.map((name, i) => [name, layerData[i]])) as Record<LayerFile, FeatureCollection>;

  const colors: Record<string, string> = {};
  for (const f of layers.divisions.features) {
    const p = f.properties as { id: string; color?: string };
    if (p.color) colors[p.id] = p.color;
  }
  // no prototype: an id from a link (#sel=constructor) finds nothing rather than Object's members
  return { manifest, entities: Object.assign(Object.create(null) as Record<string, Entity>, entities), layers, colors, graph };
}
