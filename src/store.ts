import type { Map as MaplibreMap } from "maplibre-gl";
import { create } from "zustand";
import type { GraticuleStep } from "./lib/graticule";
import { readUrl } from "./lib/url";
import type { Appearance, AtlasData, Lang, LngLat, ThemeId } from "./lib/types";

export interface LayerToggles {
  terrain: boolean;
  landcover: boolean;
  choropleth: boolean;
  /** Boundaries, each level on its own: national borders, provincial lines, city lines and district lines. */
  nationLines: boolean;
  provinceLines: boolean;
  cityLines: boolean;
  districtLines: boolean;
  nationalExpressway: boolean;
  territorialExpressway: boolean;
  territorialHighway: boolean;
  cityRoads: boolean;
  railways: boolean;
  metro: boolean;
  buildings: boolean;
  skyways: boolean;
  /** M229: the armed forces' defence zones; M241: each tier on its own switch (1 the outermost). The zones are
   * shown while any tier is on (see zonesShown). */
  zones1: boolean;
  zones2: boolean;
  zones3: boolean;
}

/** On-screen map furniture the user can hide from the settings panel. */
export interface DisplayToggles {
  legend: boolean;
  /** Scale bar and cursor coordinates. */
  scalePosition: boolean;
  zoomButtons: boolean;
}

/** The search box as it was when a card was opened from it, so going back can reopen it where it was. */
interface ListView {
  query: string;
  scope: string | null;
  expanded: Record<string, boolean>;
  scroll: number;
}

/** A card's own view: which of its parts are opened, and how far it is scrolled when it is shown again on going back. */
interface CardView {
  open: Record<string, boolean>;
  scroll: number;
}

const FRESH_CARD: CardView = { open: {}, scroll: 0 };

/** Where a card was opened from: the card shown before it as it was left, and the list it was picked from, if any. */
interface BackEntry {
  id: string | null;
  card: CardView;
  list?: ListView;
}

let scroller: { id: string; el: HTMLElement } | null = null;

/** The shown card's scrolling element, read when another card is opened from it. */
export function registerCardScroller(id: string, el: HTMLElement | null) {
  if (el) scroller = { id, el };
  else if (scroller?.id === id) scroller = null;
}

interface AtlasState {
  data: AtlasData | null;
  map: MaplibreMap | null;
  appearance: Appearance;
  /** Resolved from appearance and the system colour scheme. */
  theme: ThemeId;
  lang: Lang;
  selectedId: string | null;
  /** Bumped on every selection so the map re-focuses even when re-selecting the same id. */
  selectionNonce: number;
  /** Whether the map zooms to fit the selection: picks from search and cards do, clicks on the map do not. */
  fitSelection: boolean;
  layers: LayerToggles;
  display: DisplayToggles;
  route: { from: string | null; to: string | null };
  /** Measuring-tool vertices; null when the tool is off. */
  measure: [number, number][] | null;
  setMeasure: (points: [number, number][] | null) => void;
  /** The latitude–longitude grid: null when hidden, otherwise its spacing. */
  graticule: GraticuleStep | null;
  setGraticule: (step: GraticuleStep | null) => void;
  /** Lines drawn on top of the map, e.g. the route stretch picked in a card timeline. */
  highlight: { key: string; lines: LngLat[][] } | null;
  setHighlight: (highlight: { key: string; lines: LngLat[][] } | null) => void;
  setRoute: (patch: Partial<{ from: string | null; to: string | null }>) => void;
  setData: (data: AtlasData) => void;
  setMap: (map: MaplibreMap | null) => void;
  setAppearance: (appearance: Appearance) => void;
  setLang: (lang: Lang) => void;
  /**
   * Show a card. Picks from a card, the search box or the explore list can be stepped back through;
   * a click on the map, or closing the card, starts over.
   */
  select: (id: string | null, opts?: { fit?: boolean; list?: ListView }) => void;
  back: BackEntry[];
  /** Step back one card; the browser's back button does the same. */
  goBack: () => void;
  /** A list to reopen after going back, picked up by the search box. */
  restoreList: ListView | null;
  setRestoreList: (list: ListView | null) => void;
  /** Whether the search results or explore list are showing; the card steps aside while they are. */
  searchOpen: boolean;
  setSearchOpen: (open: boolean) => void;
  cardView: CardView;
  setCardOpen: (key: string, open: boolean) => void;
  /** Phones: whether the card sheet is pulled up to full height; every card opens as the last one was left. */
  sheetFull: boolean;
  setSheetFull: (full: boolean) => void;
  toggleLayer: (key: keyof LayerToggles) => void;
  toggleDisplay: (key: keyof DisplayToggles) => void;
}

const initial = readUrl();
/** Bump a key's version whenever its defaults change, so returning visitors pick them up. */
const STORAGE = { appearance: "atlas.appearance", layers: "atlas.layers.v2", display: "atlas.display.v3" };
const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");

/** localStorage may be blocked (private browsing, a sandbox) or full: reading falls back, writing is skipped. */
export function storageGet(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
export function storageSet(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* settings just won't persist */
  }
}

function readStored<T>(key: string, fallback: T): T {
  try {
    const raw = storageGet(key);
    return raw ? { ...fallback, ...JSON.parse(raw) } : fallback;
  } catch {
    return fallback;
  }
}

const resolveTheme = (a: Appearance): ThemeId => (a === "auto" ? (darkQuery.matches ? "dark" : "light") : a);
const storedAppearance = (storageGet(STORAGE.appearance) as Appearance | null) ?? "auto";
const appearance: Appearance = ["auto", "light", "dark"].includes(storedAppearance) ? storedAppearance : "auto";

const DEFAULT_LAYERS: LayerToggles = {
  terrain: false,
  landcover: true,
  choropleth: false,
  nationLines: true,
  provinceLines: true,
  cityLines: true,
  districtLines: true,
  nationalExpressway: true,
  territorialExpressway: true,
  territorialHighway: true,
  cityRoads: true,
  railways: false,
  metro: false,
  buildings: true,
  skyways: true,
  zones1: false,
  zones2: false,
  zones3: false,
};
/** Whether any defence zone is drawn: the tiers' switches stand for the layer. */
export const zonesShown = (l: LayerToggles) => l.zones1 || l.zones2 || l.zones3;
/** Settings saved before the boundary levels had a switch each (one switch and a level, city lines needing it on,
 * district lines needing both) become the four switches they showed. */
function migrateLines(l: LayerToggles & { boundaries?: boolean }): LayerToggles {
  if (l.boundaries === undefined) return l;
  const { boundaries, ...rest } = l;
  return { ...rest, nationLines: boundaries, provinceLines: boundaries, cityLines: boundaries && rest.cityLines, districtLines: boundaries && rest.cityLines && rest.districtLines };
}
/** Settings saved while the zones had a switch of their own over the tiers': off, no tier was drawn whatever the
 * tiers' switches said, so they are saved as off. */
function migrateZones(l: LayerToggles & { zones?: boolean }): LayerToggles {
  if (l.zones === undefined) return l;
  const { zones, ...rest } = l;
  return zones ? rest : { ...rest, zones1: false, zones2: false, zones3: false };
}
const DEFAULT_DISPLAY: DisplayToggles = { legend: false, scalePosition: false, zoomButtons: false };

export const useAtlas = create<AtlasState>((set) => ({
  data: null,
  map: null,
  appearance,
  theme: resolveTheme(appearance),
  lang: initial.lang ?? "zh",
  selectedId: initial.sel ?? null,
  selectionNonce: 0,
  fitSelection: true,
  layers: migrateZones(migrateLines(readStored(STORAGE.layers, DEFAULT_LAYERS))),
  display: readStored(STORAGE.display, DEFAULT_DISPLAY),
  route: { from: null, to: null },
  measure: null,
  setMeasure: (measure) => set({ measure }),
  graticule: null,
  setGraticule: (graticule) => set({ graticule }),
  highlight: null,
  setHighlight: (highlight) => set({ highlight }),
  setRoute: (patch) => set((s) => ({ route: { ...s.route, ...patch } })),
  // a selection read from the link before the data came (#sel=…) is dropped if nothing has that id
  setData: (data) => set((s) => ({ data, selectedId: s.selectedId !== null && !data.entities[s.selectedId] ? null : s.selectedId })),
  setMap: (map) => set({ map }),
  setAppearance: (a) => {
    storageSet(STORAGE.appearance, a);
    set({ appearance: a, theme: resolveTheme(a) });
  },
  setLang: (lang) => set({ lang }),
  select: (picked, opts) =>
    set((s) => {
      // an id nothing answers to (a map feature without a card) selects nothing, so no empty card is laid out
      const id = picked !== null && s.data && !s.data.entities[picked] ? null : picked;
      const fit = opts?.fit ?? true;
      let back = s.back;
      if (id === null || !fit) {
        // a new history: the entries pushed so far no longer lead anywhere
        if (back.length || forward.length) historyEra++;
        back = [];
        forward.length = 0;
      } else if (id !== s.selectedId && (s.selectedId !== null || opts?.list)) {
        const scroll = scroller && scroller.id === s.selectedId ? scroller.el.scrollTop : 0;
        back = [...s.back, { id: s.selectedId, card: { open: s.cardView.open, scroll }, list: opts?.list }];
        // the entry being left is marked too, so Back from the new one is known to belong to this history
        window.history.replaceState(historyMark(s.back.length), "");
        window.history.pushState(historyMark(back.length), "");
        forward.length = 0;
      }
      const cardView = id === s.selectedId ? s.cardView : FRESH_CARD;
      return { selectedId: id, selectionNonce: s.selectionNonce + 1, fitSelection: fit, highlight: null, back, cardView };
    }),
  back: [],
  goBack: () => window.history.back(),
  restoreList: null,
  setRestoreList: (restoreList) => set({ restoreList }),
  searchOpen: false,
  setSearchOpen: (searchOpen) => set({ searchOpen }),
  cardView: FRESH_CARD,
  setCardOpen: (key, open) => set((s) => ({ cardView: { ...s.cardView, open: { ...s.cardView.open, [key]: open } } })),
  sheetFull: true,
  setSheetFull: (sheetFull) => set({ sheetFull }),
  toggleLayer: (key) =>
    set((s) => {
      const layers = { ...s.layers, [key]: !s.layers[key] };
      storageSet(STORAGE.layers, JSON.stringify(layers));
      return { layers };
    }),
  toggleDisplay: (key) =>
    set((s) => {
      const display = { ...s.display, [key]: !s.display[key] };
      storageSet(STORAGE.display, JSON.stringify(display));
      return { display };
    }),
}));

/** Cards left by the browser's Back, for its Forward; cleared when a new card is opened or the history starts over. */
const forward: BackEntry[] = [];
/** Which run of cards a history entry belongs to: a map click or closing the card starts a new run, and entries of
 * an earlier run (or an earlier page load, hence the clock) are passed over by Back and Forward. */
let historyEra = Date.now();
const historyMark = (depth: number) => ({ atlasBack: depth, atlasEra: historyEra });

window.addEventListener("popstate", (ev) => {
  const s = useAtlas.getState();
  // each marked history entry records how many cards were behind it: fewer than now is Back, more is Forward
  const mark = ev.state as { atlasBack?: unknown; atlasEra?: unknown } | null;
  if (typeof mark?.atlasBack !== "number" || mark.atlasEra !== historyEra) return;
  const depth = mark.atlasBack;
  const here: BackEntry = { id: s.selectedId, card: { open: s.cardView.open, scroll: 0 } };
  let entry: BackEntry | undefined;
  let back = s.back;
  if (depth < back.length) {
    entry = back.at(-1);
    back = back.slice(0, -1);
    if (entry) forward.push(here);
  } else if (depth > back.length) {
    entry = forward.pop();
    if (entry) back = [...back, here];
  }
  if (!entry) return;
  const to = entry;
  useAtlas.setState((st) => ({
    back,
    selectedId: to.id,
    selectionNonce: st.selectionNonce + 1,
    fitSelection: to.id !== null,
    highlight: null,
    restoreList: to.list ?? null,
    cardView: to.card,
  }));
});

darkQuery.addEventListener("change", () => {
  const s = useAtlas.getState();
  if (s.appearance === "auto") useAtlas.setState({ theme: resolveTheme("auto") });
});

interface CursorState {
  lngLat: [number, number] | null;
  zoom: number;
  bearing: number;
  metersPerPixel: number;
  set: (patch: Partial<Omit<CursorState, "set">>) => void;
}

/** High-frequency map readouts, kept separate so they don't re-render the app shell. */
export const useCursor = create<CursorState>((set) => ({
  lngLat: null,
  zoom: 0,
  bearing: 0,
  metersPerPixel: 0,
  set: (patch) => set(patch),
}));

export const initialView = initial.view;

