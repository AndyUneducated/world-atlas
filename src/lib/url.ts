import type { Lang } from "./types";

interface UrlState {
  sel?: string;
  lang?: Lang;
  view?: { zoom: number; lat: number; lng: number; bearing: number };
}

export function readUrl(): UrlState {
  const params = new URLSearchParams(window.location.hash.replace(/^#/, ""));
  const out: UrlState = {};
  const sel = params.get("sel");
  if (sel) out.sel = sel;
  const lang = params.get("lang");
  if (lang === "zh" || lang === "en") out.lang = lang;
  const map = params.get("map")?.split("/").map(Number);
  if (map && map.length >= 3 && map.every(Number.isFinite) && Math.abs(map[1]) <= 90 && map[0] >= 0 && map[0] <= 24) {
    out.view = { zoom: map[0], lat: map[1], lng: map[2], bearing: map[3] ?? 0 };
  }
  return out;
}

export function writeUrl(state: UrlState) {
  const params = new URLSearchParams();
  if (state.sel) params.set("sel", state.sel);
  if (state.lang) params.set("lang", state.lang);
  if (state.view) {
    const v = state.view;
    const parts = [v.zoom.toFixed(2), v.lat.toFixed(4), v.lng.toFixed(4)];
    if (Math.abs(v.bearing) > 0.5) parts.push(v.bearing.toFixed(0));
    params.set("map", parts.join("/"));
  }
  const hash = `#${params.toString().replace(/%2F/g, "/")}`;
  // the entry's own state is kept: the store marks each entry with its place among the cards, for Back and Forward
  if (hash !== window.location.hash) window.history.replaceState(window.history.state, "", hash);
}
