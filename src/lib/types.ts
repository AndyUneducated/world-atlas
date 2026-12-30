import type { FeatureCollection } from "geojson";

export type Lang = "zh" | "en";
export type ThemeId = "light" | "dark";
export type Appearance = "auto" | ThemeId;

// The cards: their types are generated from the cards' definition (schema/, M313) by scripts/gen-schema.mjs. `Entity` is
// the union of the kinds of card, told apart by `kind`; the fields that have a reader (src/lib/read) are not in it.
export * from "./schema/cards.gen";
import { ETHNIC_GROUP_VALUES, NAME_LANG_VALUES, type BBox, type Entity, type LngLat } from "./schema/cards.gen";

export const NAME_LANGS = NAME_LANG_VALUES;
export const ETHNIC_GROUPS = ETHNIC_GROUP_VALUES;

interface Region {
  id: string;
  bounds: BBox;
  frame_bounds: BBox;
  center: LngLat;
}

export interface Manifest {
  generated_at: string;
  planet: { id: string; names: { en: string; zh?: string } };
  regions: Region[];
  dem: { url: string; encoding: "terrarium"; tileSize: number; minzoom: number; maxzoom: number; bounds: BBox };
  /** Vector tile archive (PMTiles) holding some layers; absent when the build had no tippecanoe. */
  tiles?: { url: string; layers: LayerFile[]; maxzoom: number };
}

export const LAYER_FILES = [
  "divisions",
  "labels",
  "places",
  "landcover",
  "water",
  "coast",
  "glaciers",
  "rivers",
  "rivers-named",
  "ridges",
  "roads",
  "route-shared",
  "streets",
  "streets-named",
  "buildings",
  "parks",
  "skyways",
  "landmarks",
  "rail",
  "stations",
  "bathymetry",
  "zones",
] as const;
export type LayerFile = (typeof LAYER_FILES)[number];

/** Edge: [from node, to node, length km, minutes, road index, geometry]. */
type GraphEdge = [number, number, number, number, number, LngLat[]];

export interface RoadGraph {
  nodes: LngLat[];
  edges: GraphEdge[];
  /** Road entity ids, indexed by GraphEdge[4]. */
  roads: string[];
  /** Division id -> node index. */
  places: Record<string, number>;
}

export interface AtlasData {
  manifest: Manifest;
  entities: Record<string, Entity>;
  layers: Record<LayerFile, FeatureCollection>;
  graph: RoadGraph;
}
