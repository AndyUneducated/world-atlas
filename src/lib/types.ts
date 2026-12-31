import type { FeatureCollection } from "geojson";

export type Lang = "zh" | "en";
export type ThemeId = "light" | "dark";
export type Appearance = "auto" | ThemeId;

// The cards: their types are generated from the cards' definition (schema/, M313) by scripts/gen-schema.mjs. `Entity` is
// the union of the kinds of card, told apart by `kind`; the fields that have a reader (src/lib/read) are not in it.
export * from "./schema/cards.gen";
import { ETHNIC_GROUP_VALUES, NAME_LANG_VALUES, type BBox, type Entity, type LngLat, type Localized } from "./schema/cards.gen";

export const NAME_LANGS = NAME_LANG_VALUES;
export const ETHNIC_GROUPS = ETHNIC_GROUP_VALUES;

/** A region of the map as the build lays it out (manifest.json; pipeline/atlas/traits.py region_records). Read through
 * src/lib/read/region.ts. */
export interface Region {
  /** The card the region is rooted on: a territory, an island, or the state that claims all of it. */
  id: string;
  /** Its key: the name of its generator (world/generator/<key>.yaml). */
  key: string;
  /** What its land is called: the island's name, the territory's. */
  names: Localized;
  /** The state-level bodies that hold land in it, by code. */
  states: string[];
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
