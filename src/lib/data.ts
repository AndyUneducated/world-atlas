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

/** What the connection is doing, so that the screen can say it: data coming, coming slowly, not coming, the browser
 * off the network, a new connection being made, or one just made that cost the unfinished files what they had. */
export type LoadState = "ok" | "slow" | "stalled" | "offline" | "renewing" | "renewed";

/** How far the first load has come (M288), in bytes as they cross the network. `total` is null while it is not
 * known; `parsing`: every byte is here and the files are being read. Then how it is going: `rate` in bytes
 * a second, null until there is enough to average; `idle`, whole seconds since anything last arrived; `attempt`,
 * which new connection this is; `lost`: unfinished files were dropped with the old connection, and `received` fell. */
export interface LoadProgress {
  received: number;
  total: number | null;
  parsing: boolean;
  state: LoadState;
  rate: number | null;
  idle: number;
  attempt: number;
  lost: boolean;
}

/** data/sizes.json, written with the site (vite.config.ts): each data file's size as stored and as gzip sends it. */
type Sizes = Record<string, [raw: number, gzip: number]>;

/** The thresholds of the first load, in milliseconds unless they say otherwise. */
export const LOAD = {
  /** how often the state is looked at and reported when no bytes do it; the seconds on the screen count at this pace */
  TICK: 1000,
  /** the speed is the average over this long, and is not given before this much has been measured */
  RATE_WINDOW: 5000,
  RATE_MIN: 2000,
  /** bytes a second under which the network is called slow, and over which it no longer is */
  SLOW: 200e3,
  SLOW_END: 300e3,
  /** a silence shorter than this is not yet a pause: "slow" and "offline" are said only on the far side of it */
  QUIET: 2000,
  /** silence after which the screen says that nothing is arriving */
  STALL: 5000,
  /** silence after which the connections are given up and the unfinished files asked for again */
  RECONNECT: 20000,
  /** what the old connections get to come back to life once the browser is on the network again */
  ONLINE_GRACE: 5000,
  /** new connections in a row that bring nothing new before the load is given up */
  TRIES: 3,
  /** the pause before each of them after a connection that failed outright (one that went silent has waited enough) */
  BACKOFF: [1000, 3000, 8000],
  /** decompressed bytes a file must get beyond the furthest it ever broke off at to count as something new */
  PROGRESS: 1e6,
  /** how long the sizes may still take once the manifest is here */
  SIZES_GRACE: 3000,
  /** how long the screen goes on saying that files were started again */
  RENEWED: 4000,
};

/** Long enough for the page to draw what was just reported before a large file is parsed, which blocks it. */
const paint = () => new Promise((done) => setTimeout(done, 50));

/** A status worth another try: the server's own trouble, or its asking to wait. Any other refusal is an answer. */
const passing = (status: number) => status >= 500 || status === 408 || status === 429;

/** The data the map starts with. `report` hears how far the download has come, a few times a second while bytes
 * arrive and once a second when they do not.
 *
 * The server sends the files compressed, a stream hands over the bytes after decompression, and the compressed
 * size of what has arrived so far is not to be had. So each file's share is measured in decompressed bytes against
 * its stored size, and counted in its size on the wire: the response's own length where it gives one, else the
 * size sizes.json expects. What is reported never passes the total, and goes back only when a file starts again.
 *
 * A connection that fails or says nothing for too long is replaced, in rounds: a round asks again for every
 * file that has not arrived, from its first byte, since a compressed body cannot be picked up where it broke; the
 * files that are in stay in. Silence is that of all files together: over one HTTP/2 connection one file may well
 * wait while the others flow. All of it is measured on the clock and not in ticks, which a page in the background
 * gets late and a sleeping one not at all. */
export async function loadAtlas(report: (p: LoadProgress) => void = () => {}, signal?: AbortSignal): Promise<AtlasData> {
  // the end, good or bad or by the caller's leaving, stops the downloads, the ticker and every wait
  const stop = new AbortController();
  signal?.addEventListener("abort", () => stop.abort());
  const files: { path: string; raw: number; wire: number; got: number; best: number; done: boolean }[] = [];
  let sizes: Sizes | null = null;
  let fraction = 0;
  let reported = 0;

  // the round: its requests, its number, the tries spent since something new last came, and the next one if it is
  // already on its way
  let flying = new AbortController();
  let round = 0;
  let tries = 0;
  let next: Promise<void> | null = null;
  /** set when the ticker gives up; every request then fails with it */
  let fatal: LoadError | null = null;
  // the clocks: when anything last arrived, and since when the watchdog has been counting (a new round starts it
  // afresh); it does not act before `hold`, nor on the first tick that finds the time up
  const began = performance.now();
  let last = began;
  let since = began;
  let hold = 0;
  let due = false;
  let renewing = false;
  let lost = false;
  let renewedUntil = 0;
  // bytes over the network since the start, which no restart takes back, and what the ticker made of them
  let flow = 0;
  const samples: [at: number, flow: number][] = [[began, 0]];
  let rate: number | null = null;
  let slow = false;

  const inFiles = () => files.length > 0 && files.every((f) => f.done);
  const wait = (ms: number) =>
    new Promise<void>((done) => {
      const timer = setTimeout(done, ms);
      stop.signal.addEventListener("abort", () => (clearTimeout(timer), done()), { once: true });
    });

  const tell = (now = false) => {
    const at = performance.now();
    if (!now && at - reported < 100) return;
    reported = at;
    const parsing = inFiles();
    const quiet = at - last;
    // navigator.onLine is believed when it says no, and only once the bytes have stopped as well; its yes proves
    // nothing (a dead router), which is what the silence is measured for
    const state: LoadState = parsing
      ? "ok"
      : !navigator.onLine && quiet >= LOAD.QUIET
        ? "offline"
        : renewing && (next || at - since < LOAD.STALL)
          ? "renewing"
          : quiet >= LOAD.STALL
            ? "stalled"
            : at < renewedUntil
              ? "renewed"
              : slow && quiet < LOAD.QUIET
                ? "slow"
                : "ok";
    // nor is the average of a few seconds a speed once the bytes have stopped
    const status = { parsing, state, rate: quiet < LOAD.QUIET ? rate : null, idle: Math.floor(quiet / 1000), attempt: Math.max(1, tries), lost };
    if (!files.length || files.some((f) => !f.raw)) return report({ received: files.reduce((a, f) => a + f.got, 0), total: null, ...status });
    const total = files.reduce((a, f) => a + f.wire, 0);
    fraction = Math.max(fraction, files.reduce((a, f) => a + f.wire * Math.min(1, f.got / f.raw), 0) / total);
    report({ received: fraction * total, total, ...status });
  };

  /** The speed is measured from here on, and there is none to give until enough has been. */
  const measure = (at: number) => {
    samples.splice(0, samples.length, [at, flow]);
    rate = null;
    slow = false;
  };

  /** Something arrived: headers or bytes. */
  const alive = () => {
    const at = performance.now();
    // the average over a pause would call the first seconds after it slow
    if (at - last >= LOAD.STALL) measure(at);
    if (renewing && lost) renewedUntil = at + LOAD.RENEWED;
    last = since = at;
    due = renewing = lost = false;
  };

  /** What a file had is gone with its connection; the figure on the screen is let back down. */
  const drop = (file: (typeof files)[number]) => {
    if (!file.got) return;
    file.best = Math.max(file.best, file.got);
    file.got = 0;
    fraction = 0;
    lost = true;
  };

  /** A new round after a connection that failed outright: the first file to fail in a round asks for the next, the
   * others that fail in it wait for the same one, and all that are still flowing are left alone. Offline it costs
   * no try and waits for the network. */
  async function renew(cause: LoadError) {
    if (navigator.onLine) {
      if (tries === LOAD.TRIES) throw cause;
      tries++;
    }
    // not told at once: where other files are flowing, their next bytes say that the download goes on
    renewing = true;
    await wait(LOAD.BACKOFF[tries - 1] ?? 0);
    while (!navigator.onLine && !stop.signal.aborted) await wait(LOAD.TICK / 2);
    round++;
    next = null;
    since = performance.now();
  }

  /** A new round after a silence: every request still open is cut, since none of them has said anything. */
  function cut() {
    const cause = new LoadError(files.find((f) => !f.done)?.path ?? "manifest.json");
    if (tries === LOAD.TRIES) {
      fatal = cause;
      return stop.abort();
    }
    tries++;
    round++;
    renewing = true;
    since = performance.now();
    due = false;
    files.forEach((f) => f.done || drop(f));
    const old = flying;
    flying = new AbortController();
    old.abort();
  }

  const ticker = setInterval(() => {
    if (inFiles()) return clearInterval(ticker);
    const at = performance.now();
    samples.push([at, flow]);
    while (samples.length > 2 && at - samples[1][0] >= LOAD.RATE_WINDOW) samples.shift();
    const span = at - samples[0][0];
    rate = flow && span >= LOAD.RATE_MIN ? ((flow - samples[0][1]) / span) * 1000 : null;
    slow = rate !== null && rate < (slow ? LOAD.SLOW_END : LOAD.SLOW);
    // offline nothing is cut and nothing counts: what is open may yet go on when the network is back
    if (!navigator.onLine) hold = at + LOAD.ONLINE_GRACE;
    // a page that was not running (asleep, or busy reading a large file) may find the time up before it has been
    // handed the bytes that came meanwhile: they get one tick to be counted
    const up = at - since >= LOAD.RECONNECT && at >= hold && !next;
    if (up && due) cut();
    else due = up;
    tell(true);
  }, LOAD.TICK);
  stop.signal.addEventListener("abort", () => {
    clearInterval(ticker);
    flying.abort();
  });

  /** One file. `must`: the map cannot do without it, so it is asked for again when its connection fails. */
  async function get<T>(path: string, counted = true, must = true): Promise<T> {
    const [raw, gzip] = sizes?.[path] ?? [0, 0];
    const file = { path, raw, wire: gzip || raw, got: 0, best: 0, done: false };
    if (counted) files.push(file);
    for (;;) {
      const mine = round;
      try {
        const res = await fetch(`${BASE_URL}data/${path}`, { signal: flying.signal });
        alive();
        if (!res.ok) throw new LoadError(path, res.status);
        if (!counted || !res.body) {
          const data = (await res.json()) as T;
          alive();
          if (must) tries = 0;
          return data;
        }
        const length = Number(res.headers.get("content-length")) || 0;
        if (!res.headers.get("content-encoding")) file.raw = file.wire = length || file.raw;
        else if (length) file.wire = length;
        const chunks: Uint8Array<ArrayBuffer>[] = [];
        const reader = res.body.getReader();
        for (let part = await reader.read(); !part.done; part = await reader.read()) {
          chunks.push(part.value);
          // the speed is that of the download, not of the wait for the manifest before it
          if (!flow) measure(performance.now());
          file.got += part.value.length;
          flow += part.value.length * (file.raw ? file.wire / file.raw : 1);
          // clearly further than this file came on any connection before: the new one is worth its tries
          if (tries && file.got >= file.best + LOAD.PROGRESS) tries = 0;
          alive();
          tell();
        }
        file.raw ||= file.got;
        file.got = file.raw;
        file.done = true;
        tries = 0;
        tell(true);
        // the last file in: say that the files are being read before reading the largest of them
        if (inFiles()) await paint();
        return (await new Response(new Blob(chunks)).json()) as T;
      } catch (e) {
        const error = fatal ?? (e instanceof LoadError ? e : new LoadError(path, undefined, e instanceof SyntaxError));
        // an answer is final: a file that is not there, or one that is there and cannot be read
        if (!must || stop.signal.aborted || error.broken || (error.status && !passing(error.status))) throw error;
        drop(file);
        // cut by the ticker, or failed in a round that others have already left: the present round is the new try
        if (mine === round) await (next ??= renew(error));
        if (stop.signal.aborted) throw fatal ?? error;
      }
    }
  }

  try {
    const manifestReq = get<Manifest>("manifest.json", false);
    // Without the sizes the map still loads; the screen then counts what arrives and has no total to give. So they
    // are asked for once, and once more if they failed while the manifest was having trouble of its own (a round
    // had begun, and the files had not), and are not waited for long after it: a file that hangs here must not
    // hold up the map.
    const getSizes = () => get<Sizes>("sizes.json", false, false).catch(() => null);
    const sizesReq = getSizes();
    await manifestReq;
    sizes = await Promise.race([sizesReq.then((s) => s ?? (round && !files.length ? getSizes() : null)), wait(LOAD.SIZES_GRACE).then(() => null)]);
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
  } finally {
    stop.abort();
  }
}
