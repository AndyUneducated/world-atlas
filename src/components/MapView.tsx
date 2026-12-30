import * as maplibregl from "maplibre-gl";
import type { GeoJSONSource } from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import { Protocol } from "pmtiles";
import { useEffect, useMemo, useRef } from "react";
import type { Feature, FeatureCollection } from "geojson";
import { cardPadding, homePadding } from "../lib/viewport";
import { BASE_URL, EMPTY_FC } from "../lib/data";
import { conflictFocusIds } from "./Conflict";
import { indexFeatures } from "../lib/focus";
import { effectiveStep, graticuleFeatures, specialNames, viewOf } from "../lib/graticule";
import { t } from "../lib/i18n";
import { measureFeatures } from "../lib/measure";
import { useRoute } from "../lib/useRoute";
import { buildStyle, DIVISION_LABEL_LAYERS, HIT_LAYERS, insigniaImageId, ZONE_LABEL_LAYERS, LANDFORM_LABEL_LAYERS, PLACE_LABEL_LAYER, SHIELD_LAYERS } from "../lib/style";
import { drawShield, shieldImageId } from "../lib/shields";
import { THEMES } from "../lib/themes";
import type { CardOf } from "../lib/types";
import { extentOf, isA } from "../lib/read";
import { writeUrl } from "../lib/url";
import { initialView, useAtlas, useCursor } from "../store";

maplibregl.setWorkerUrl(workerUrl);
maplibregl.addProtocol("pmtiles", new Protocol().tile);

const CJK_FONT = '"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans SC", "Source Han Sans SC", sans-serif';
/** Clicks this close to a line, label or point still hit it. */
const HIT_SLOP_PX = 4;

function addRouteShield(map: maplibregl.Map, id: string, routes: Map<string, CardOf<"route">>) {
  const route = routes.get(id.slice(shieldImageId("").length));
  const s = route && drawShield(route, 2);
  if (!s) return;
  map.addImage(id, s.canvas.getContext("2d")!.getImageData(0, 0, s.canvas.width, s.canvas.height), { pixelRatio: s.ratio });
}

/** A force's insignia drawn small for its defence zone's name (M271): the build's SVG, which has only a viewBox, is
 * given a size so every browser can draw it, then rasterised at twice the size for sharp screens. Kept once loaded,
 * so a style change (theme, language, layers) needn't fetch it again. */
const INSIGNIA_W = 22;
const insigniaCache = new Map<string, Promise<ImageData | null>>();
function loadInsignia(forceId: string): Promise<ImageData | null> {
  let p = insigniaCache.get(forceId);
  if (!p) {
    p = (async () => {
      const res = await fetch(`${BASE_URL}insignia/${forceId}.svg`);
      if (!res.ok) return null;
      const ratio = 2;
      const w = INSIGNIA_W * ratio;
      const h = Math.round(w * 1.2);
      const svg = (await res.text()).replace("<svg ", `<svg width="${w}" height="${h}" `);
      const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
      try {
        const img = new Image(w, h);
        img.src = url;
        await img.decode();
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d")!;
        ctx.drawImage(img, 0, 0, w, h);
        return ctx.getImageData(0, 0, w, h);
      } finally {
        URL.revokeObjectURL(url);
      }
    })().catch(() => null);
    // a failed load is forgotten, so the next time the map asks for it it is tried again
    p.then((d) => d || insigniaCache.delete(forceId));
    insigniaCache.set(forceId, p);
  }
  return p;
}

/** `live` says whether the map is still there once the image has loaded: the view may have been taken down meanwhile. */
async function addInsignia(map: maplibregl.Map, id: string, live: () => boolean) {
  const data = await loadInsignia(id.slice(insigniaImageId("").length));
  if (data && live() && !map.hasImage(id)) map.addImage(id, data, { pixelRatio: 2 });
}

/** Summit triangle with a snow cap, or the pass mark ")(" used on topographic maps. */
function drawSymbol(map: maplibregl.Map, id: string) {
  const [kind, color] = id.split("|");
  const ratio = 2;
  const s = 14 * ratio;
  const canvas = document.createElement("canvas");
  canvas.width = s;
  canvas.height = s;
  const ctx = canvas.getContext("2d")!;
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  if (kind === "peak") {
    const tri = new Path2D();
    tri.moveTo(s / 2, s * 0.14);
    tri.lineTo(s * 0.9, s * 0.84);
    tri.lineTo(s * 0.1, s * 0.84);
    tri.closePath();
    ctx.fillStyle = color;
    ctx.strokeStyle = "rgba(255,255,255,0.9)";
    ctx.lineWidth = 1.6 * ratio;
    ctx.stroke(tri);
    ctx.fill(tri);
    ctx.beginPath();
    ctx.moveTo(s / 2, s * 0.14);
    ctx.lineTo(s * 0.64, s * 0.38);
    ctx.lineTo(s * 0.36, s * 0.38);
    ctx.closePath();
    ctx.fillStyle = "#ffffff";
    ctx.fill();
  } else {
    ctx.strokeStyle = "rgba(255,255,255,0.9)";
    ctx.lineWidth = 3.4 * ratio;
    const arcs = () => {
      ctx.beginPath();
      ctx.arc(s * 0.08, s / 2, s * 0.34, -0.8, 0.8);
      ctx.moveTo(s * 0.92 + s * 0.34 * Math.cos(Math.PI - 0.8), s / 2 + s * 0.34 * Math.sin(Math.PI - 0.8));
      ctx.arc(s * 0.92, s / 2, s * 0.34, Math.PI - 0.8, Math.PI + 0.8);
      ctx.stroke();
    };
    arcs();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.6 * ratio;
    arcs();
  }
  map.addImage(id, ctx.getImageData(0, 0, s, s), { pixelRatio: ratio });
}

function syncUrl(map: maplibregl.Map) {
  const s = useAtlas.getState();
  const c = map.getCenter();
  writeUrl({
    sel: s.selectedId ?? undefined,
    lang: s.lang,
    view: { zoom: map.getZoom(), lat: c.lat, lng: c.lng, bearing: map.getBearing() },
  });
}

/** The grid lines for the current view, or nothing while the grid is off. */
function graticuleFc(map: maplibregl.Map): FeatureCollection {
  const { graticule, lang } = useAtlas.getState();
  if (!graticule) return EMPTY_FC;
  const view = viewOf(map);
  return graticuleFeatures(effectiveStep(graticule, view), view, specialNames(t, lang));
}

/** Sets a GeoJSON source's data now if the style has loaded, else once it has. The data is read only then, so of
 * several calls waiting on the style each sets what is current and none puts back an older value. */
function setSourceData(map: maplibregl.Map, id: string, fc: () => FeatureCollection) {
  const apply = () => (map.getSource(id) as GeoJSONSource | undefined)?.setData(fc());
  if (map.isStyleLoaded()) apply();
  else map.once("idle", apply);
}

/** The focused features, drawn as an outline with a glow. */
const focusOf = (features: Feature[] | undefined): FeatureCollection => (features?.length ? { type: "FeatureCollection", features } : EMPTY_FC);

function metersPerPixel(map: maplibregl.Map) {
  const lat = map.getCenter().lat;
  return (40075016.686 * Math.cos((lat * Math.PI) / 180)) / (512 * 2 ** map.getZoom());
}

export function MapView() {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const focusRef = useRef<FeatureCollection | null>(null);
  const hoverRef = useRef<string | null>(null);
  const styledRef = useRef(false);
  const data = useAtlas((s) => s.data)!;
  const theme = useAtlas((s) => s.theme);
  const lang = useAtlas((s) => s.lang);
  const layers = useAtlas((s) => s.layers);
  const selectedId = useAtlas((s) => s.selectedId);
  const nonce = useAtlas((s) => s.selectionNonce);
  const features = useMemo(() => indexFeatures(data), [data]);
  const region = data.manifest.regions[0];

  const route = useRoute();
  const routeFc: FeatureCollection = useMemo(() => ({ type: "FeatureCollection", features: route ? [route.line] : [] }), [route]);
  const routeRef = useRef(routeFc);
  routeRef.current = routeFc;

  const measure = useAtlas((s) => s.measure);
  const measureFc = () => measureFeatures(useAtlas.getState().measure, null, useAtlas.getState().lang);
  const highlight = useAtlas((s) => s.highlight);
  const highlightFc = (): FeatureCollection => {
    const h = useAtlas.getState().highlight;
    return { type: "FeatureCollection", features: h ? [{ type: "Feature", properties: {}, geometry: { type: "MultiLineString", coordinates: h.lines } }] : [] };
  };
  const graticule = useAtlas((s) => s.graticule);
  const styleOpts = () => {
    const s = useAtlas.getState();
    const grid = mapRef.current ? graticuleFc(mapRef.current) : EMPTY_FC;
    return { theme: THEMES[s.theme], lang: s.lang, data, layers: s.layers, focus: currentFocus(), route: routeRef.current, measure: measureFc(), highlight: highlightFc(), graticule: grid };
  };

  const currentFocus = () => focusRef.current ?? focusOf(features.get(useAtlas.getState().selectedId ?? ""));

  useEffect(() => {
    const map = new maplibregl.Map({
      container: container.current!,
      style: buildStyle(styleOpts()),
      ...(initialView
        ? { center: [initialView.lng, initialView.lat], zoom: initialView.zoom, bearing: initialView.bearing }
        : { bounds: region.bounds, fitBoundsOptions: { padding: homePadding() } }),
      minZoom: 1.2,
      maxZoom: 17,
      maxPitch: 0,
      attributionControl: false,
      localIdeographFontFamily: CJK_FONT,
      fadeDuration: 180,
    });
    mapRef.current = map;
    let removed = false;

    map.on("error", (e) => {
      const err = e.error as Error & { status?: number; url?: string };
      // A style change while tiles are downloading cancels them, and MapLibre reports the cancelled
      // requests as status-0 fetch failures; the tiles are requested again with the new style.
      if (err?.status === 0 && err.url?.startsWith(BASE_URL)) return;
      console.error(err ?? e);
    });

    const routesByRef = new Map(Object.values(data.entities).flatMap((e) => (e.kind === "route" && e.ref ? [[e.ref, e] as const] : [])));
    map.setMissingStyleImageResolver((id) => {
      if (map.hasImage(id)) return;
      if (id.startsWith(shieldImageId(""))) addRouteShield(map, id, routesByRef);
      else if (id.startsWith("peak|") || id.startsWith("pass|")) drawSymbol(map, id);
      // the one asynchronous image: MapLibre waits for the promise before laying out the zone names
      else if (id.startsWith(insigniaImageId(""))) return addInsignia(map, id, () => !removed);
    });

    const readouts = () => {
      const c = map.getCenter();
      useCursor.getState().set({ zoom: map.getZoom(), bearing: map.getBearing(), metersPerPixel: metersPerPixel(map), ...(useCursor.getState().lngLat ? {} : { lngLat: [c.lng, c.lat] }) });
    };
    map.on("move", readouts);
    map.on("load", readouts);

    // Names under the cursor win over the lines beneath them, then the most specific thing; divisions
    // are picked only by their names.
    const order = [
      HIT_LAYERS.station, HIT_LAYERS.metroStation, ...DIVISION_LABEL_LAYERS, HIT_LAYERS.city, ...ZONE_LABEL_LAYERS, ...SHIELD_LAYERS, ...LANDFORM_LABEL_LAYERS, PLACE_LABEL_LAYER,
      HIT_LAYERS.road, HIT_LAYERS.cityRoad, HIT_LAYERS.rail, HIT_LAYERS.metro, HIT_LAYERS.landmark, HIT_LAYERS.site, HIT_LAYERS.street, HIT_LAYERS.river, HIT_LAYERS.lake, HIT_LAYERS.ridge,
    ];
    const divisionLayers = new Set<string>([...DIVISION_LABEL_LAYERS, HIT_LAYERS.city]);
    const queryHit = (point: maplibregl.Point) => {
      const box: [maplibregl.PointLike, maplibregl.PointLike] = [[point.x - HIT_SLOP_PX, point.y - HIT_SLOP_PX], [point.x + HIT_SLOP_PX, point.y + HIT_SLOP_PX]];
      const hits = map.queryRenderedFeatures(box, { layers: order.filter((l) => map.getLayer(l)) });
      // a defence zone's name carries its force's id as label_of (its area, which is not clickable, carries it as id)
      const idOf = (h: maplibregl.MapGeoJSONFeature) => (h.properties as { id?: string; label_of?: string }).id ?? (h.properties as { label_of?: string }).label_of;
      for (const layer of order) {
        const f = hits.find((h) => h.layer.id === layer && idOf(h));
        if (f) return { layer, id: idOf(f)!, division: divisionLayers.has(layer) };
      }
      return null;
    };

    map.on("click", (e) => {
      const { measure, setMeasure, select } = useAtlas.getState();
      if (measure) {
        setMeasure([...measure, [e.lngLat.lng, e.lngLat.lat]]);
        return;
      }
      const hit = queryHit(e.point);
      select(hit?.id ?? null, { fit: false });
    });

    const setHover = (hoverId: string | null) => {
      if (hoverId === hoverRef.current) return;
      if (hoverRef.current) map.setFeatureState({ source: "divisions", id: hoverRef.current }, { hover: false });
      if (hoverId) map.setFeatureState({ source: "divisions", id: hoverId }, { hover: true });
      hoverRef.current = hoverId;
    };
    // what is under the cursor is looked up once a frame, at the latest point, however fast the mouse reports
    let hoverFrame = 0;
    let hoverPoint: maplibregl.Point | null = null;
    const clearHover = () => {
      cancelAnimationFrame(hoverFrame);
      hoverFrame = 0;
      hoverPoint = null;
      setHover(null);
    };

    map.on("mousemove", (e) => {
      const cursor: [number, number] = [e.lngLat.lng, e.lngLat.lat];
      useCursor.getState().set({ lngLat: cursor });
      const measure = useAtlas.getState().measure;
      if (measure) {
        clearHover();
        (map.getSource("measure") as GeoJSONSource | undefined)?.setData(measureFeatures(measure, cursor, useAtlas.getState().lang));
        map.getCanvas().style.cursor = "crosshair";
        return;
      }
      hoverPoint = e.point;
      if (hoverFrame) return;
      hoverFrame = requestAnimationFrame(() => {
        hoverFrame = 0;
        if (!hoverPoint || useAtlas.getState().measure) return;
        const hit = queryHit(hoverPoint);
        map.getCanvas().style.cursor = hit ? "pointer" : "";
        setHover(hit?.division ? hit.id : null);
      });
    });
    // the cursor leaving the map takes the hover outline with it
    map.on("mouseout", clearHover);

    map.on("moveend", () => syncUrl(map));

    let gridFrame = 0;
    map.on("move", () => {
      if (!useAtlas.getState().graticule || gridFrame) return;
      gridFrame = requestAnimationFrame(() => {
        gridFrame = 0;
        (map.getSource("graticule") as GeoJSONSource | undefined)?.setData(graticuleFc(map));
      });
    });

    useAtlas.getState().setMap(map);
    return () => {
      removed = true;
      cancelAnimationFrame(gridFrame);
      cancelAnimationFrame(hoverFrame);
      useAtlas.getState().setMap(null);
      map.remove();
      mapRef.current = null;
      styledRef.current = false;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (!styledRef.current) {
      styledRef.current = true;
      return;
    }
    map.setStyle(buildStyle(styleOpts()), { diff: true });
    syncUrl(map);
  }, [theme, lang, layers, data]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const sel = selectedId ? data.entities[selectedId] : undefined;
    // M268: a conflict lights up its states and its forces' defence zones
    const feature = sel?.kind === "conflict" ? conflictFocusIds(sel).flatMap((id) => features.get(id) ?? []) : selectedId ? features.get(selectedId) : undefined;
    focusRef.current = focusOf(feature);
    setSourceData(map, "focus-outline", () => focusRef.current ?? EMPTY_FC);

    const entity = selectedId ? data.entities[selectedId] : undefined;
    const extent = entity && extentOf(entity);
    if (entity && extent && nonce > 0 && useAtlas.getState().fitSelection) {
      map.fitBounds(extent.bbox, {
        padding: cardPadding(),
        maxZoom: isA(entity, "place", "station") ? 14.5 : entity.kind === "place" ? 15.5 : isA(entity, "division", "borough") ? 11 : 10.5,
        duration: 1200,
        essential: true,
      });
    }
    syncUrl(map);
  }, [selectedId, nonce, features, data]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    setSourceData(map, "route", () => routeRef.current);
    const coords = routeFc.features[0]?.geometry.type === "LineString" ? routeFc.features[0].geometry.coordinates : null;
    if (coords?.length) {
      const lngs = coords.map((c) => c[0]);
      const lats = coords.map((c) => c[1]);
      map.fitBounds([Math.min(...lngs), Math.min(...lats), Math.max(...lngs), Math.max(...lats)], {
        padding: cardPadding(),
        duration: 1000,
      });
    }
  }, [routeFc]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    setSourceData(map, "highlight", highlightFc);
  }, [highlight]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    setSourceData(map, "graticule", () => graticuleFc(map));
  }, [graticule, lang]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    setSourceData(map, "measure", measureFc);
    map.getCanvas().style.cursor = measure ? "crosshair" : "";
    if (measure) map.doubleClickZoom.disable();
    else map.doubleClickZoom.enable();
  }, [measure]);

  return (
    <div className="absolute inset-0">
      <div ref={container} className="h-full w-full" aria-label={t("mapLabel", lang)} />
    </div>
  );
}
