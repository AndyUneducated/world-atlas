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
 * a second while bytes last came, null until there is enough to average; `idle`, whole seconds since anything last
 * arrived; `attempt`, how many times in a row the file that failed last has now failed (it is asked for again each
 * time, so this is the number of its new connection; at least 1); `lost`: unfinished files were dropped with their
 * connection, and `received` fell. */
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
  /** the browser's word that it is off the network is taken once nothing has arrived for this long either */
  QUIET: 2000,
  /** silence after which the screen says that nothing is arriving */
  STALL: 5000,
  /** Silence after which the open connections are given up and their files asked for again: as long as it would
   * take, at the speed so far, to fetch again what giving up throws away, within these bounds. A slow line with a
   * lot in hand is worth waiting for (TCP picks up after most outages); one with nothing to lose is not. */
  RECONNECT: 20000,
  RECONNECT_MAX: 90000,
  /** what the old connections get to come back to life once the browser is on the network again */
  ONLINE_GRACE: 5000,
  /** A file is given up, and the load with it, when it has failed more than this many times in a row and nothing
   * new has arrived of any file for GIVE_UP; a file that cannot be read needs only the tries. */
  TRIES: 3,
  GIVE_UP: 60000,
  /** the pause before a file is asked for again after a connection that failed outright (one that went silent has
   * waited enough); the last of them goes on for as long as the file is tried */
  BACKOFF: [1000, 3000, 8000],
  /** decompressed bytes a file must get beyond the furthest it ever broke off at for its tries to start afresh,
   * and to count as something new at all (less is the play in where a broken stream happens to end) */
  PROGRESS: 1e6,
  NEWS: 256e3,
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
 * A file whose connection fails, says nothing for too long or ends in something unreadable is asked for again from
 * its first byte, since a compressed body cannot be picked up where it broke; the files that are in stay in. Each
 * file counts its own failures. Silence is that of all files together: over one HTTP/2 connection one file may well
 * wait while the others flow. All of it is measured on the clock and not in ticks, which a page in the background
 * gets late and a sleeping one not at all. */
export async function loadAtlas(report: (p: LoadProgress) => void = () => {}, signal?: AbortSignal): Promise<AtlasData> {
  // the end, good or bad or by the caller's leaving, stops the downloads, the ticker and every wait
  const stop = new AbortController();
  signal?.addEventListener("abort", () => stop.abort());
  const files: { path: string; raw: number; wire: number; got: number; best: number; tries: number; done: boolean }[] = [];
  let sizes: Sizes | null = null;
  let fraction = 0;
  let reported = 0;

  // the requests now open, which a silence cuts all at once; how many files are waiting to be asked for again, how
  // often that has happened, and the count of the one it happened to last
  let flying = new AbortController();
  let pending = 0;
  let renewals = 0;
  let attempt = 0;
  // the clocks: when anything last arrived; when anything new did (bytes a file had before and lost are not new);
  // since when the watchdog has been counting, which a cut starts afresh, and when a file was last asked for
  // again. The watchdog does not act before `hold`, nor on the first tick that finds the time up
  const began = performance.now();
  let last = began;
  let news = began;
  let since = began;
  let asked = began;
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
        : (pending ? renewing || quiet >= LOAD.QUIET : renewing && at - Math.max(since, asked) < LOAD.STALL)
          ? "renewing"
          : quiet >= LOAD.STALL
            ? "stalled"
            : at < renewedUntil
              ? "renewed"
              : slow
                ? "slow"
                : "ok";
    const status = { parsing, state, rate, idle: Math.floor(quiet / 1000), attempt: Math.max(1, attempt), lost };
    const total = files.reduce((a, f) => a + f.wire, 0);
    if (!total || files.some((f) => !f.raw)) return report({ received: files.reduce((a, f) => a + f.got, 0), total: null, ...status });
    fraction = Math.max(fraction, files.reduce((a, f) => a + f.wire * Math.min(1, f.got / f.raw), 0) / total);
    report({ received: fraction * total, total, ...status });
  };

  /** The speed is measured from here on, and there is none to give until enough has been. Whether the line was
   * slow is kept: it is likelier the same line than a better one. */
  const measure = (at: number) => {
    samples.splice(0, samples.length, [at, flow]);
    rate = null;
  };

  /** Data arrived: bytes of a file, or a whole small one. */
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

  /** After a silence every request still open is cut, since none of them has said anything; each then goes the way
   * of any failed request. */
  const cut = (at: number) => {
    since = at;
    due = false;
    const old = flying;
    flying = new AbortController();
    old.abort();
  };

  const ticker = setInterval(() => {
    // all in and being read; the ticker stays, for a file that turns out unreadable is fetched again
    if (inFiles()) return;
    const at = performance.now();
    // The speed is that of the last few seconds in which bytes came. A tick without any leaves it as it was, and
    // the words with it, rather than have both flicker at every hiccup; if the silence lasts, STALL says so.
    if (flow !== samples[samples.length - 1][1]) {
      samples.push([at, flow]);
      while (samples.length > 2 && at - samples[1][0] >= LOAD.RATE_WINDOW) samples.shift();
      const span = at - samples[0][0];
      rate = span >= LOAD.RATE_MIN ? ((flow - samples[0][1]) / span) * 1000 : null;
      if (rate !== null) slow = rate < (slow ? LOAD.SLOW_END : LOAD.SLOW);
    }
    // offline nothing is cut and nothing given up: what is open may yet go on when the network is back
    if (!navigator.onLine) hold = at + LOAD.ONLINE_GRACE;
    if (!navigator.onLine) news = at;
    // what a cut would throw away, in bytes on the wire, and how long that took to come at the speed so far
    const stake = files.reduce((a, f) => a + (f.done ? 0 : f.got * (f.raw ? f.wire / f.raw : 1)), 0);
    const patience = Math.min(LOAD.RECONNECT_MAX, Math.max(LOAD.RECONNECT, flow ? stake / (flow / (last - began)) : 0));
    // a page that was not running (asleep, or busy reading a large file) may find the time up before it has been
    // handed the bytes that came meanwhile: they get one tick to be counted
    const up = at - since >= patience && at >= hold;
    // (and nothing is told on the tick that cuts: the files' own failures follow it, and the next tick has them)
    if (up && due) return cut(at);
    due = up;
    tell(true);
  }, LOAD.TICK);
  stop.signal.addEventListener("abort", () => {
    clearInterval(ticker);
    flying.abort();
  });

  /** One file. `must`: the map cannot do without it, so it is asked for again when it fails. */
  async function get<T>(path: string, counted = true, must = true): Promise<T> {
    // the sizes are a convenience and are not trusted to be numbers
    const [raw, gzip] = [0, 1].map((i) => Number((sizes?.[path] as unknown[] | undefined)?.[i])).map((n) => (n > 0 && Number.isFinite(n) ? n : 0));
    const file = { path, raw, wire: gzip || raw, got: 0, best: 0, tries: 0, done: false };
    if (counted) files.push(file);
    let chunks: Uint8Array<ArrayBuffer>[] = [];
    for (;;) {
      const { signal } = flying;
      try {
        const res = await fetch(`${BASE_URL}data/${path}`, { signal });
        if (!res.ok) throw new LoadError(path, res.status);
        // a good answer has begun: the connection lives, and the watchdog starts over; it is not yet data
        since = performance.now();
        due = false;
        let data: T;
        if (!counted || !res.body) data = (await res.json()) as T;
        else {
          const length = Number(res.headers.get("content-length")) || 0;
          if (!res.headers.get("content-encoding")) file.raw = file.wire = length || file.raw;
          else if (length) file.wire = length;
          const reader = res.body.getReader();
          for (let part = await reader.read(); !part.done; part = await reader.read()) {
            chunks.push(part.value);
            // the speed is that of the download, not of the wait for the manifest before it
            if (!flow) measure(performance.now());
            file.got += part.value.length;
            flow += part.value.length * (file.raw ? file.wire / file.raw : 1);
            alive();
            if (file.got >= file.best + LOAD.NEWS) news = last;
            // clearly further than this file came on any connection before: this one is worth its tries
            if (file.got >= file.best + LOAD.PROGRESS) file.tries = 0;
            tell();
          }
          // A stream can end cleanly and short (HTTP/2 lets a server do that), and only reading the file shows it.
          // So one that is short by what was expected is not called in before it has been read.
          const whole = file.got >= file.raw;
          file.raw ||= file.got;
          file.wire ||= file.raw;
          file.done = whole;
          tell(true);
          // the last file in: say that the files are being read before reading the largest of them
          if (inFiles()) await paint();
          data = (await new Response(new Blob(chunks)).json()) as T;
          file.got = file.raw;
          file.done = true;
        }
        alive();
        news = last;
        return data;
      } catch (e) {
        // what came of it is no use, and is not kept while the file is fetched again
        chunks = [];
        const error = e instanceof LoadError ? e : new LoadError(path, undefined, e instanceof SyntaxError);
        // a refusal is final: the file is not there
        if (!must || stop.signal.aborted || (error.status && !passing(error.status))) throw error;
        const at = performance.now();
        file.done = false;
        drop(file);
        file.tries++;
        if (navigator.onLine && file.tries > LOAD.TRIES && (error.broken || at - news >= LOAD.GIVE_UP)) throw error;
        // not told at once: where other files are flowing, their next bytes say that the download goes on
        attempt = file.tries;
        renewing = true;
        renewals++;
        pending++;
        if (!signal.aborted) await wait(LOAD.BACKOFF[Math.min(file.tries, LOAD.BACKOFF.length) - 1]);
        // Off the network the file waits for it. The browser's word for that can be wrong, though, so it also
        // goes on as soon as anything else has arrived.
        while (!navigator.onLine && last <= at && !stop.signal.aborted) await wait(LOAD.TICK / 2);
        pending--;
        asked = performance.now();
        if (stop.signal.aborted) throw error;
      }
    }
  }

  if (signal?.aborted) stop.abort();
  try {
    const manifestReq = get<Manifest>("manifest.json", false);
    // Without the sizes the map still loads; the screen then counts what arrives and has no total to give. So they
    // are asked for once, and once more if they failed while the manifest was having trouble of its own (it was
    // asked for again, and the files have not begun), and are not waited for long after it: a file that hangs
    // here must not hold up the map.
    const getSizes = () => get<Sizes>("sizes.json", false, false).catch(() => null);
    const sizesReq = getSizes();
    await manifestReq;
    sizes = await Promise.race([sizesReq.then((s) => s ?? (renewals && !files.length ? getSizes() : null)), wait(LOAD.SIZES_GRACE).then(() => null)]);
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
