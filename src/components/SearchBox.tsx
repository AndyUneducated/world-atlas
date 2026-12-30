import clsx from "clsx";
import { Check, ChevronDown, Search, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  accentColor,
  holdsNoLand,
  islandName,
  islands,
  isRegistryCountry,
  pathLabel,
  wonderName,
  orgState,
} from "../lib/entity";
import {
  displayName,
  formatNumber,
  kindLabel,
  onIsland,
  otherName,
  shortName,
  t,
  type StringKey,
} from "../lib/i18n";
import EXPLORE from "../lib/explore-groups.json";
import { personPost, roleRank } from "../lib/people";
import { RibbonBar } from "./Order";
import { SearchIndex } from "../lib/search";
import { ROAD_NETWORKS } from "../lib/style";
import { hasShield } from "../lib/shields";
import { RouteShield } from "./RouteShield";
import type { Entity, Lang } from "../lib/types";
import { useAtlas } from "../store";
import { CompanyLogo, isCompany } from "./Company";
import { Emblem, hasEmblem } from "./Emblem";
import { EntityIcon } from "./EntityIcon";

/** The territories' road networks (China's, California's) and their city roads with a card, then the islands of states'
 * trunk and secondary roads. */
const NETWORK_GROUPS = [
  "nationalExpressway",
  "territorialExpressway",
  "territorialHighway",
] as const;
const ROAD_GROUPS = [
  ...NETWORK_GROUPS,
  "cityRoads",
  "trunkRoads",
  "secondaryRoads",
] as const;
type RoadGroup = (typeof ROAD_GROUPS)[number];
type RailGroup = "rail" | "maglevs";
type NaturalGroup = keyof typeof EXPLORE.natural;
const NATURAL_GROUPS = Object.keys(EXPLORE.natural) as NaturalGroup[];
type ExploreGroup =
  | "nations"
  | "provinces"
  | "cities"
  | "districts"
  | "blocs"
  | "wonders"
  | "buildings"
  | "parties"
  | "organizations"
  | "companies"
  | "people"
  | "orders"
  | "forces"
  | "conflicts"
  | "roads"
  | "transit"
  | "stations"
  | "ports"
  | NaturalGroup
  | "airports"
  | "military";
/** M243: the explore list's six categories, each folding its groups, each group its subgroups. */
type ExploreCategory = "wondersAll" | "places" | "politics" | "economy" | "militaryAll" | "transport" | "nature" | "built";
const EXPLORE_CATEGORIES: { key: ExploreCategory; title: StringKey; groups: ExploreGroup[] }[] = [
  // wonders are mountains, lines and places alike, so a category of their own, first
  { key: "wondersAll", title: "wonders", groups: ["wonders"] },
  { key: "places", title: "exploreCatPlaces", groups: ["nations", "provinces", "cities", "districts"] },
  { key: "politics", title: "exploreCatPolitics", groups: ["blocs", "parties", "organizations", "people", "orders"] },
  { key: "economy", title: "exploreCatEconomy", groups: ["companies"] },
  { key: "militaryAll", title: "exploreCatMilitary", groups: ["conflicts", "forces", "military"] },
  { key: "transport", title: "exploreCatTransport", groups: ["roads", "transit", "stations", "ports", "airports"] },
  { key: "nature", title: "exploreCatNature", groups: [...NATURAL_GROUPS] },
  { key: "built", title: "exploreBuildings", groups: ["buildings"] },
];
/** Named places shown in groups of their own, so not again under buildings. */
const OWN_GROUP_PLACES = new Set(["station", "airport", "port", "heliport"]);
const EXPLORE_TITLES: Record<ExploreGroup, StringKey> = {
  nations: "exploreNations",
  provinces: "exploreProvinces",
  districts: "exploreDistricts",
  buildings: "exploreBuildings",
  stations: "exploreStations",
  ports: "explorePorts",
  blocs: "exploreBlocs",
  cities: "exploreCities",
  wonders: "wonders",
  parties: "parties",
  roads: "exploreRoads",
  transit: "exploreTransit",
  organizations: "exploreOrganizations",
  companies: "exploreCompanies",
  people: "explorePeople",
  orders: "exploreOrders",
  forces: "exploreForces",
  conflicts: "exploreConflicts",
  mountains: "exploreMountains",
  waters: "exploreWaters",
  coasts: "exploreCoasts",
  landforms: "exploreLandforms",
  airports: "exploreAirports",
  military: "exploreMilitary",
};
/** The military sites the explore list shows: bases, missile sites, patrol bases and supply depots. */
const MILITARY_SUBTYPES = new Set(EXPLORE.military);
/** The headings of the natural features' and organisations' subgroups, plural. */
const SUB_TITLES: Record<string, Record<Lang, string>> = {
  mountain_range: { zh: "山脉", en: "Ranges" },
  peak: { zh: "山峰", en: "Peaks" },
  river: { zh: "河流", en: "Rivers" },
  lake: { zh: "湖泊", en: "Lakes" },
  island: { zh: "岛屿", en: "Islands" },
  archipelago: { zh: "群岛", en: "Archipelagos" },
  bay: { zh: "海湾", en: "Bays" },
  fjord: { zh: "峡湾", en: "Fjords" },
  strait: { zh: "海峡", en: "Straits" },
  estuary: { zh: "河口", en: "Estuaries" },
  cape: { zh: "岬角", en: "Capes" },
  glacier: { zh: "冰川", en: "Glaciers" },
  volcano: { zh: "火山", en: "Volcanoes" },
  plateau: { zh: "高原", en: "Plateaus" },
  ridge: { zh: "山脊", en: "Ridges" },
  pass: { zh: "山口", en: "Passes" },
  union: { zh: "工会", en: "Trade unions" },
  business: { zh: "商会与财团", en: "Business groups" },
  religious: { zh: "宗教团体", en: "Religious bodies" },
  media: { zh: "媒体", en: "Media" },
  ngo: { zh: "非政府组织", en: "NGOs" },
  armed: { zh: "武装组织", en: "Armed groups" },
};
/** Natural features listed by their area, largest first; the rest by length, then height, then name. */
const BY_AREA = new Set([
  "lake",
  "island",
  "archipelago",
  "bay",
  "fjord",
  "glacier",
]);
/** The most results the search lists at once. */
const MAX_HITS = 50;
/** A row of an explore list: an entity with the figure shown at its right. */
type ExploreRow = { e: Entity; right?: string };
/** A part of an explore group: a subgroup that folds on its own (`title`), or the group's rows themselves (no title). */
type ExploreSub = { key: string; title?: string; rows: ExploreRow[] };
/** Where the arrow keys stop in the explore list. Groups and subgroups fold under one key: the group's, or `group:sub`. */
type ExploreStop =
  { kind: "fold"; key: string } | { kind: "item"; key: string; id: string };
const byRef = (a: Entity, b: Entity) =>
  (a.ref ?? "").localeCompare(b.ref ?? "", "en", { numeric: true });
const KIND_ORDER = ["natural", "place", "route"];

/** A folding part of the explore list: a group (capitals), or a subgroup within one (`sub`, smaller and indented). */
function ExploreSection({
  title,
  count,
  open,
  active,
  sub,
  category,
  onToggle,
  children,
}: {
  title: string;
  count: number;
  open: boolean;
  active?: boolean;
  sub?: boolean;
  /** A category's heading (M243): the top level, above the groups. */
  category?: boolean;
  onToggle: () => void;
  children: React.ReactNode;
}) {
  return (
    <div className={sub ? undefined : category ? "not-first:mt-0.5" : "not-first:mt-0.5 pl-2"}>
      <button
        onMouseDown={(ev) => ev.preventDefault()}
        onClick={onToggle}
        aria-expanded={open}
        data-explore={active ? "active" : undefined}
        className={clsx(
          "flex w-full items-center gap-2 rounded-lg px-2 text-faint hover:bg-hover hover:text-muted",
          category
            ? "py-2 text-[13.5px] font-semibold text-ink hover:text-ink"
            : sub
              ? "py-1 pl-4 text-[12px] font-medium"
              : "py-1.5 text-[12.5px] font-medium text-muted",
          active && "bg-hover text-muted",
        )}
      >
        <span className="flex-1 text-left">{title}</span>
        <span className="rounded-full bg-hover px-1.5 text-[11px] font-medium tabular-nums">
          {count}
        </span>
        <ChevronDown
          className={clsx(
            "size-3.5 transition-transform duration-200",
            !open && "-rotate-90",
          )}
        />
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
            className="overflow-hidden"
          >
            <div className={sub ? "pt-0.5 pb-1" : "pt-1 pb-1.5"}>
              {children}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export function SearchBox() {
  const data = useAtlas((s) => s.data);
  const lang = useAtlas((s) => s.lang);
  const selectedId = useAtlas((s) => s.selectedId);
  const select = useAtlas((s) => s.select);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [cursor, setCursor] = useState(0);
  const input = useRef<HTMLInputElement>(null);

  const [index, setIndex] = useState<SearchIndex | null>(null);
  useEffect(() => {
    if (!data) return;
    let cancelled = false;
    SearchIndex.create(Object.values(data.entities)).then(
      (made) => !cancelled && setIndex(made),
      (err) => console.error("Search index failed to load", err),
    );
    return () => {
      cancelled = true;
    };
  }, [data]);
  const selected = selectedId && data ? data.entities[selectedId] : undefined;
  const showResults =
    open &&
    query.trim() !== "" &&
    (!selected || query !== displayName(selected, lang));
  const showExplore = open && !showResults;
  /** Whether the explore list has been shown yet: its lists (a dozen passes over every entity) are first built then,
   * not while the box sits closed, and kept from then on. */
  const [explored, setExplored] = useState(false);
  if (showExplore && !explored) setExplored(true);
  /** The state or first-level unit the search and explore lists are limited to; null for everywhere. */
  const [scope, setScope] = useState<string | null>(null);
  const [scopeOpen, setScopeOpen] = useState(false);
  const territories = useMemo(
    () =>
      data
        ? data.manifest.regions.map((r) => data.entities[r.id]).filter(Boolean)
        : [],
    [data],
  );
  /** The islands of states, each with the states holding land on it by numeric code. */
  const isles = useMemo(() => (data ? islands(data) : []), [data]);
  /** The parts of the world the lists fall into: China, the United States, then each island of states, its states by
   * number (a state that holds no land with the island it governs from). */
  const areas = useMemo(() => {
    if (!data) return [];
    const registry = Object.values(data.entities).filter(
      (e) => e.subtype === "country" && e.bbox && isRegistryCountry(e),
    );
    const out: {
      key: string;
      title: string;
      island: boolean;
      nations: Entity[];
    }[] = registry.map((e) => ({
      key: e.id,
      title: shortName(e, lang),
      island: false,
      nations: [e],
    }));
    const landless = Object.values(data.entities).filter(
      (e) => e.subtype === "country" && e.bbox && holdsNoLand(e),
    );
    for (const { root, states } of isles) {
      const nations = [...landless.filter((x) => x.id === root.id), ...states];
      out.push({
        key: root.id,
        title: islandName(root, lang),
        island: true,
        nations,
      });
    }
    return out;
  }, [data, isles, lang]);
  /** Each state's first-level units (territories, provinces): China's in the order of the regions, the rest by code. */
  const divisionsOf = useMemo(() => {
    const out = new Map<string, Entity[]>();
    if (!data) return out;
    const order = new Map(data.manifest.regions.map((r, i) => [r.id, i]));
    for (const e of Object.values(data.entities)) {
      if (e.kind !== "division" || e.subtype !== "dependency") continue;
      const n = e.ancestors?.find(
        (a) => data.entities[a]?.subtype === "country",
      );
      if (n) out.set(n, [...(out.get(n) ?? []), e]);
    }
    for (const list of out.values())
      list.sort(
        (a, b) =>
          (order.get(a.id) ?? 1e9) - (order.get(b.id) ?? 1e9) ||
          (a.codes?.admin ?? "").localeCompare(b.codes?.admin ?? ""),
      );
    return out;
  }, [data]);
  /** The scope choices: each state followed by its first-level units, an island's states under its name. */
  const scopes = useMemo(() => {
    const out: { e: Entity; depth: number; area: string; header?: string }[] =
      [];
    for (const a of areas)
      a.nations.forEach((n, i) => {
        out.push({
          e: n,
          depth: 0,
          area: a.key,
          header: a.island && i === 0 ? a.title : undefined,
        });
        for (const r of divisionsOf.get(n.id) ?? [])
          out.push({ e: r, depth: 1, area: a.key });
      });
    return out;
  }, [areas, divisionsOf]);
  /** The area a state, unit or anything under them is in. */
  const areaOf = useMemo(() => {
    const at = new Map(scopes.map((x) => [x.e.id, x.area]));
    return (e: Entity) =>
      at.get(e.id) ?? e.ancestors?.map((a) => at.get(a)).find(Boolean);
  }, [scopes]);
  const inScope = useMemo(() => {
    const under = (e?: Entity) =>
      !!e && !!scope && (e.id === scope || !!e.ancestors?.includes(scope));
    return (e: Entity) =>
      !scope ||
      under(e) ||
      !!e.territories?.some((id) => under(data?.entities[id])) ||
      !!e.via?.some((id) => under(data?.entities[id]));
  }, [scope, data]);
  const allHits = useMemo(
    () => (index ? index.search(query, Infinity, inScope) : []),
    [index, query, inScope],
  );
  const hits = allHits.slice(0, MAX_HITS);
  /** Cities: those of each state and first-level unit, in the order of the scope choices. */
  const cities = useMemo(() => {
    if (!data || !explored) return [];
    return scopes.flatMap(({ e }) =>
      (e.children ?? [])
        .map((id) => data.entities[id])
        .filter(
          (c) =>
            c?.kind === "division" && c.subtype === "locality" && inScope(c),
        ),
    );
  }, [data, explored, scopes, inScope]);
  /** Countries, each followed by its territories (China's territories, California). */
  const nationList = useMemo(
    () => scopes.map((x) => x.e).filter(inScope),
    [scopes, inScope],
  );
  const routes = useMemo(() => {
    const out: Record<RoadGroup | RailGroup, Entity[]> = {
      nationalExpressway: [],
      territorialExpressway: [],
      territorialHighway: [],
      cityRoads: [],
      trunkRoads: [],
      secondaryRoads: [],
      rail: [],
      maglevs: [],
    };
    if (!data || !explored) return out;
    for (const e of Object.values(data.entities)) {
      if (e.kind !== "route" || !e.bbox || !inScope(e)) continue;
      // railways split by technology: wheeled lines (conventional and high-speed), and maglevs (open-air and
      // vacuum, the vacuum heavy-haul lines too; the wheeled heavy-haul lines are railways)
      const rail =
        e.network === "intercity_rail" || e.network === "freight_rail";
      // on an island of states: the highways are trunk roads, and the numbered branches with a card secondary roads
      const g = rail
        ? e.maglev || (e.network === "freight_rail" && !e.conventional)
          ? "maglevs"
          : "rail"
        : onIsland(e) && e.network === "territorial_highway"
          ? "trunkRoads"
          : e.network === "municipal_road"
            ? e.ref && e.notes
              ? onIsland(e)
                ? "secondaryRoads"
                : "cityRoads"
              : undefined
            : NETWORK_GROUPS.find((k) =>
                (ROAD_NETWORKS[k] as readonly string[]).includes(
                  e.network ?? "",
                ),
              );
      if (g) out[g].push(e);
    }
    for (const g of ROAD_GROUPS) out[g].sort(byRef);
    for (const g of ["rail", "maglevs"] as const)
      out[g].sort(
        (a, b) => (b.stats?.length_km ?? 0) - (a.stats?.length_km ?? 0),
      );
    return out;
  }, [data, explored, inScope]);
  /** Wonders by territory (those between two territories last), then landforms, places and lines. */
  const wonders = useMemo(() => {
    if (!data || !explored) return [];
    // a generated region is a territory, or an island with every state on it
    const states = new Map(
      areas.map((a) => [a.key, new Set(a.nations.map((n) => n.id))]),
    );
    const owns = (r: Entity, id: string) =>
      id === r.id ||
      (r.subtype !== "dependency" && !!states.get(r.id)?.has(id));
    const home = (e: Entity) => {
      const own = territories.filter(
        (r) =>
          e.ancestors?.some((a) => owns(r, a)) ||
          e.territories?.some((a) => owns(r, a)) ||
          e.via?.some((v) =>
            data.entities[v]?.ancestors?.some((a) => owns(r, a)),
          ),
      );
      return own.length === 1
        ? territories.indexOf(own[0])
        : territories.length;
    };
    const rank = (e: Entity) => home(e) * 10 + KIND_ORDER.indexOf(e.kind);
    return Object.values(data.entities)
      .filter((e) => e.wonder && e.bbox && inScope(e))
      .sort((a, b) => rank(a) - rank(b));
  }, [data, explored, territories, areas, inScope]);
  /** Parties standing in the scope, most seats in its parliaments first, then in every parliament. */
  const partyList = useMemo(() => {
    if (!data || !explored) return [];
    const parliament = (id: string) => {
      const at = data.entities[id];
      return at?.subtype === "dependency" || at?.subtype === "country";
    };
    const seats = (e: Entity, scoped: boolean) =>
      (e.seats ?? [])
        .filter(
          (s) => parliament(s.at) && (!scoped || inScope(data.entities[s.at])),
        )
        .reduce((a, s) => a + s.seats, 0);
    return Object.values(data.entities)
      .filter((e) => e.kind === "party" && inScope(e))
      .map((e) => ({ e, seats: seats(e, true), total: seats(e, false) }))
      .sort(
        (a, b) =>
          b.seats - a.seats ||
          (b.e.members ?? 0) - (a.e.members ?? 0) ||
          b.total - a.total,
      );
  }, [data, explored, inScope]);
  /** Every group's parts: subgroups that fold on their own where a group mixes kinds or places, else its rows. */
  const exploreParts = useMemo(() => {
    const parts = {} as Record<ExploreGroup, ExploreSub[]>;
    if (!data || !explored) return parts;
    const all = Object.values(data.entities).filter(
      (e) => e.bbox && inScope(e),
    );
    const km = (v?: number) =>
      v ? `${formatNumber(v, lang, 0)} km` : undefined;
    const m = (v?: number) => (v ? `${formatNumber(v, lang, 0)} m` : undefined);
    const flat = (rows: ExploreRow[]): ExploreSub[] => [{ key: "", rows }];
    const sub = (
      key: string,
      title: string,
      list: Entity[],
      right?: (e: Entity) => string | undefined,
    ): ExploreSub[] =>
      list.length
        ? [{ key, title, rows: list.map((e) => ({ e, right: right?.(e) })) }]
        : [];
    const length = (e: Entity) => km(e.stats?.length_km);
    // states and their units, and cities, under China, the United States and each island
    const byArea = (list: Entity[]) =>
      areas.flatMap((a) =>
        sub(
          a.key,
          a.title,
          list.filter((e) => areaOf(e) === a.key),
        ),
      );
    // M243: the states, then their first-level units (territories, provinces), then cities and their districts
    const unitIds = new Set(scopes.filter((x) => x.depth === 1).map((x) => x.e.id));
    parts.nations = byArea(nationList.filter((e) => !unitIds.has(e.id)));
    parts.provinces = byArea(nationList.filter((e) => unitIds.has(e.id)));
    parts.cities = byArea(cities);
    const cityOrder = new Map(cities.map((c, i) => [c.id, i]));
    parts.districts = byArea(
      all
        .filter((e) => e.kind === "division" && e.subtype === "borough")
        .sort((a, b) => (cityOrder.get(a.parent ?? "") ?? 1e9) - (cityOrder.get(b.parent ?? "") ?? 1e9) || (a.codes?.admin ?? "").localeCompare(b.codes?.admin ?? "")),
    ).map((p) => ({ ...p, rows: p.rows.map((r) => ({ ...r, right: data.entities[r.e.parent ?? ""] ? displayName(data.entities[r.e.parent ?? ""], lang) : undefined })) }));
    parts.wonders = flat(wonders.map((e) => ({ e })));
    parts.parties = flat(
      partyList.map((p) => ({
        e: p.e,
        right: `${p.seats} ${t("seatsUnit", lang)}`,
      })),
    );
    parts.roads = ROAD_GROUPS.flatMap((g) =>
      sub(g, t(g, lang), routes[g], length),
    );
    // organisations by kind, each under the state it is based in
    const stateOf = (e: Entity) => orgState(data, e);
    const stateAt = new Map(scopes.map((x, i) => [x.e.id, i]));
    parts.organizations = EXPLORE.organizations.flatMap((k) =>
      sub(
        k,
        SUB_TITLES[k][lang],
        Object.values(data.entities)
          .filter(
            (e) => e.kind === "organization" && e.subtype === k && inScope(e),
          )
          .sort(
            (a, b) =>
              (stateAt.get(stateOf(a)?.id ?? "") ?? 1e9) -
                (stateAt.get(stateOf(b)?.id ?? "") ?? 1e9) ||
              displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh"),
          ),
        (e) => {
          const s = stateOf(e);
          return s ? shortName(s, lang) : undefined;
        },
      ),
    );
    // M300: companies, those at work in many states first, then under the state or territory each is based in,
    // largest first; a company's trade at the right
    const companies = Object.values(data.entities).filter((e) => isCompany(e) && e.company && inScope(e));
    const bySize = (a: Entity, b: Entity) => (b.company?.employees ?? 0) - (a.company?.employees ?? 0);
    const trade = (e: Entity) => e.company?.sector[lang];
    // "across borders" is for a company at work in three or more other states; one with a branch next door stays under its own
    const wide = (e: Entity) => (e.company?.operates_in?.length ?? 0) >= 3;
    const abroad = companies.filter(wide).sort(bySize);
    const homeUnits = [...new Set(companies.map((e) => e.company?.unit ?? ""))]
      .sort((a, b) => (stateAt.get(a) ?? 1e9) - (stateAt.get(b) ?? 1e9) || a.localeCompare(b));
    parts.companies = [
      ...sub("abroad", t("crossBorderCompanies", lang), abroad, trade),
      ...homeUnits.flatMap((u) =>
        sub(u, data.entities[u] ? shortName(data.entities[u], lang) : "", companies.filter((e) => (e.company?.unit ?? "") === u && !wide(e)).sort(bySize), trade),
      ),
    ];
    // M205: people under their state, in the order of their highest role (leaders first)
    const rank = (e: Entity) => roleRank(e.roles?.[0]?.role);
    const persons = Object.values(data.entities).filter((e) => e.kind === "person" && inScope(e));
    const byState = new Map<string, Entity[]>();
    for (const e of persons) byState.set(e.state ?? "", [...(byState.get(e.state ?? "") ?? []), e]);
    parts.people = [...byState.entries()]
      .sort(([a], [b]) => (stateAt.get(a) ?? 1e9) - (stateAt.get(b) ?? 1e9) || a.localeCompare(b))
      .flatMap(([sid, list]) =>
        sub(
          sid,
          data.entities[sid] ? shortName(data.entities[sid], lang) : "",
          list.sort((a, b) => rank(a) - rank(b) || displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh")),
          (e) => personPost(e, lang),
        ),
      );
    // M221: each state's orders and decorations, in its order of wear
    const byOrderState = new Map<string, Entity[]>();
    for (const e of Object.values(data.entities))
      if (e.kind === "order" && inScope(e)) byOrderState.set(e.state ?? "", [...(byOrderState.get(e.state ?? "") ?? []), e]);
    parts.orders = [...byOrderState.entries()]
      .sort(([a], [b]) => (stateAt.get(a) ?? 1e9) - (stateAt.get(b) ?? 1e9) || a.localeCompare(b))
      .flatMap(([sid, list]) =>
        sub(
          sid,
          data.entities[sid] ? shortName(data.entities[sid], lang) : "",
          list.sort((a, b) => (a.order?.precedence ?? 99) - (b.order?.precedence ?? 99)),
          (e) => kindLabel(e, lang),
        ),
      );
    // M229: each state's armed forces, each force followed by those under it
    const byForceState = new Map<string, Entity[]>();
    for (const e of Object.values(data.entities))
      if (e.kind === "force" && !e.force?.parent && inScope(e)) byForceState.set(e.state ?? "", [...(byForceState.get(e.state ?? "") ?? []), e]);
    const tree = (e: Entity): Entity[] => [e, ...(e.force?.children ?? []).map((id) => data.entities[id]).filter(Boolean).flatMap(tree)];
    parts.forces = [...byForceState.entries()]
      .sort(([a], [b]) => (stateAt.get(a) ?? 1e9) - (stateAt.get(b) ?? 1e9) || a.localeCompare(b))
      .flatMap(([sid, list]) =>
        sub(
          sid,
          data.entities[sid] ? shortName(data.entities[sid], lang) : "",
          list.flatMap(tree),
          (e) => kindLabel(e, lang),
        ),
      );
    // M268: wars and conflicts with a side in the scope, the fighting ones first, then by when they began
    const STATUS_ORDER = ["active", "ceasefire", "frozen", "dispute", "ended"];
    parts.conflicts = flat(
      Object.values(data.entities)
        .filter((e) => e.kind === "conflict" && (!scope || e.conflict?.sides.some((s) => (s.states ?? []).some((id) => !!data.entities[id] && inScope(data.entities[id])))))
        .sort(
          (a, b) =>
            STATUS_ORDER.indexOf(a.conflict!.status) - STATUS_ORDER.indexOf(b.conflict!.status) ||
            a.conflict!.start.localeCompare(b.conflict!.start),
        )
        .map((e) => ({ e, right: `${e.conflict!.start.split(".")[0]}–${e.conflict!.end?.split(".")[0] ?? ""}` })),
    );
    // blocs: those with a member in the scope
    // M196: the states' blocs, then the party internationals (those with a member party in the scope)
    const blocs = Object.values(data.entities).filter((e) => e.kind === "bloc");
    const memberIn = (e: Entity) =>
      (e.member_parties ?? []).some(
        (m) =>
          (m.status === "member" ||
            m.status === "observer" ||
            m.status === "associate") &&
          inScope(data.entities[m.id]),
      );
    parts.blocs = [
      ...sub(
        "states",
        t("exploreStateBlocs", lang),
        blocs
          .filter(
            (e) =>
              e.subtype !== "international" &&
              (!scope ||
                e.member_nations?.some((id) => inScope(data.entities[id]))),
          )
          .sort(
            (a, b) =>
              (b.member_nations?.length ?? 0) - (a.member_nations?.length ?? 0),
          ),
        (e) =>
          t("blocMembers", lang).replace(
            "{n}",
            String(e.member_nations?.length ?? 0),
          ),
      ),
      ...sub(
        "internationals",
        t("exploreInternationals", lang),
        blocs
          .filter(
            (e) => e.subtype === "international" && (!scope || memberIn(e)),
          )
          .sort(
            (a, b) =>
              (b.member_parties?.length ?? 0) - (a.member_parties?.length ?? 0),
          ),
        (e) =>
          t("blocMembers", lang).replace(
            "{n}",
            String(
              (e.member_parties ?? []).filter((m) => m.status === "member")
                .length,
            ),
          ),
      ),
    ];
    // metro lines by their cities, in the order of the city list, then by line number
    const cityAt = new Map(cities.map((c, i) => [c.id, i]));
    const lineNo = (e: Entity) => Number(/(\d+)/.exec(e.names.zh)?.[1] ?? 0);
    const cityOf = (e: Entity) => e.ancestors?.find((a) => cityAt.has(a));
    const metro = all
      .filter((e) => e.kind === "route" && e.network === "metro")
      .sort(
        (a, b) =>
          (cityAt.get(cityOf(a) ?? "") ?? 1e9) -
            (cityAt.get(cityOf(b) ?? "") ?? 1e9) || lineNo(a) - lineNo(b),
      );
    parts.transit = [
      ...sub("rail", t("exploreRail", lang), routes.rail, length),
      ...sub("maglevs", t("exploreMaglev", lang), routes.maglevs, length),
      ...sub("metro", t("exploreMetro", lang), metro, length),
    ];
    const of = (subtype: string) =>
      all.filter((e) => e.kind === "natural" && e.subtype === subtype);
    // each natural feature's figure: its area, else its length, else its height
    const figure = (e: Entity): [number, string | undefined] => {
      const s = e.stats ?? {};
      if (BY_AREA.has(e.subtype ?? "") && s.area_km2_mapped)
        return [
          s.area_km2_mapped,
          `${formatNumber(s.area_km2_mapped, lang, 0)} km²`,
        ];
      if (s.length_km) return [s.length_km, km(s.length_km)];
      const h = s.elevation_m ?? s.elev_max_m;
      if (h) return [h, m(h)];
      return [0, undefined];
    };
    for (const g of NATURAL_GROUPS)
      parts[g] = EXPLORE.natural[g].flatMap((k) =>
        sub(
          k,
          SUB_TITLES[k][lang],
          of(k).sort(
            (a, b) =>
              figure(b)[0] - figure(a)[0] ||
              displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh"),
          ),
          (e) => figure(e)[1],
        ),
      );
    // airports and military sites under the territory or state they are in, in the order of the nations list
    const regionAt = new Map(nationList.map((n, i) => [n.id, i]));
    const regionOf = (e: Entity) => e.ancestors?.find((a) => regionAt.has(a));
    const byRegion = (
      list: Entity[],
      right: (e: Entity) => string | undefined,
    ): ExploreSub[] => {
      const groups = new Map<string, Entity[]>();
      for (const e of list) {
        const r = regionOf(e) ?? "";
        groups.set(r, [...(groups.get(r) ?? []), e]);
      }
      return [...groups.entries()]
        .sort(([a], [b]) => (regionAt.get(a) ?? 1e9) - (regionAt.get(b) ?? 1e9))
        .flatMap(([r, es]) =>
          sub(
            r || "other",
            r && data.entities[r]
              ? displayName(data.entities[r], lang)
              : t("otherPlaces", lang),
            es,
            right,
          ),
        );
    };
    const cityName = (e: Entity) => {
      const c = e.ancestors
        ?.map((a) => data.entities[a])
        .find((a) => a?.subtype === "locality");
      return c ? displayName(c, lang) : undefined;
    };
    parts.airports = byRegion(
      all
        .filter((e) => e.subtype === "airport")
        .sort((a, b) =>
          displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh"),
        ),
      cityName,
    );
    const byName = (a: Entity, b: Entity) => displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh");
    parts.stations = byRegion(all.filter((e) => e.kind === "place" && e.subtype === "station").sort(byName), cityName);
    parts.ports = byRegion(all.filter((e) => e.kind === "place" && e.subtype === "port").sort(byName), cityName);
    // every other named place: offices, factories, schools, palaces…, by kind within each territory or state
    parts.buildings = byRegion(
      all
        .filter((e) => e.kind === "place" && !OWN_GROUP_PLACES.has(e.subtype ?? "") && !MILITARY_SUBTYPES.has(e.subtype ?? ""))
        .sort((a, b) => kindLabel(a, lang).localeCompare(kindLabel(b, lang), lang) || byName(a, b)),
      (e) => kindLabel(e, lang),
    );
    parts.military = byRegion(
      all
        .filter((e) => MILITARY_SUBTYPES.has(e.subtype ?? ""))
        .sort(
          (a, b) =>
            (a.subtype ?? "").localeCompare(b.subtype ?? "") ||
            displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh"),
        ),
      (e) => kindLabel(e, lang),
    );
    return parts;
  }, [
    data,
    explored,
    inScope,
    scope,
    lang,
    scopes,
    areas,
    areaOf,
    nationList,
    cities,
    wonders,
    partyList,
    routes,
  ]);
  /** Which groups and subgroups are open, by key (`group`, or `group:sub`); every one starts folded. */
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const toggle = (key: string, open?: boolean) =>
    setExpanded((x) => ({ ...x, [key]: open ?? !x[key] }));
  /** Where the arrow keys stop in the explore list: a group's or subgroup's heading, or an item of an open one. */
  const exploreStops = useMemo(() => {
    const out: ExploreStop[] = [];
    for (const c of EXPLORE_CATEGORIES) {
      const groups = c.groups.filter((g) => (exploreParts[g] ?? []).some((p) => p.rows.length));
      if (!groups.length) continue;
      out.push({ kind: "fold", key: `cat:${c.key}` });
      if (!expanded[`cat:${c.key}`]) continue;
      for (const g of groups) {
        const parts = exploreParts[g] ?? [];
        out.push({ kind: "fold", key: g });
        if (!expanded[g]) continue;
        for (const p of parts) {
          const key = p.title ? `${g}:${p.key}` : g;
          if (p.title) out.push({ kind: "fold", key });
          if (expanded[key])
            for (const r of p.rows) out.push({ kind: "item", key, id: r.e.id });
        }
      }
    }
    return out;
  }, [exploreParts, expanded]);
  const [exploreAt, setExploreAt] = useState(-1);
  const exploreFocus = exploreAt >= 0 ? exploreStops[exploreAt] : undefined;

  useEffect(() => {
    setQuery(selected ? displayName(selected, lang) : "");
  }, [selected, lang]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const typing =
        e.target instanceof HTMLInputElement ||
        e.target instanceof HTMLTextAreaElement;
      if (
        (e.key === "k" && (e.ctrlKey || e.metaKey)) ||
        (e.key === "/" && !typing)
      ) {
        e.preventDefault();
        input.current?.focus();
        input.current?.select();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const scopeBox = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!scopeOpen) return;
    const onDown = (e: MouseEvent) => {
      if (!scopeBox.current?.contains(e.target as Node)) setScopeOpen(false);
    };
    window.addEventListener("mousedown", onDown);
    return () => window.removeEventListener("mousedown", onDown);
  }, [scopeOpen]);

  const setSearchOpen = useAtlas((s) => s.setSearchOpen);
  const panelShown = (showResults || showExplore) && !!data;
  useEffect(() => setSearchOpen(panelShown), [panelShown, setSearchOpen]);

  const panel = useRef<HTMLDivElement>(null);
  const choose = (id: string) => {
    select(id, {
      list: {
        query: showResults ? query : "",
        scope,
        expanded,
        scroll: panel.current?.scrollTop ?? 0,
      },
    });
    setOpen(false);
    input.current?.blur();
  };

  const restoreList = useAtlas((s) => s.restoreList);
  const setRestoreList = useAtlas((s) => s.setRestoreList);
  const pendingScroll = useRef<number | null>(null);
  // declared after the effect that shows the selection's name, so a restored query wins over it
  useEffect(() => {
    if (!restoreList) return;
    setScope(restoreList.scope);
    setExpanded((x) => ({ ...x, ...restoreList.expanded }));
    setQuery(
      restoreList.query || (selected ? displayName(selected, lang) : ""),
    );
    setCursor(0);
    setOpen(true);
    pendingScroll.current = restoreList.scroll;
    setRestoreList(null);
    input.current?.focus({ preventScroll: true });
  }, [restoreList]);
  useEffect(() => {
    if (pendingScroll.current === null || !panel.current) return;
    panel.current.scrollTop = pendingScroll.current;
    pendingScroll.current = null;
  });

  useEffect(() => setExploreAt(-1), [showExplore, scope]);
  useEffect(() => {
    if (exploreAt >= 0)
      panel.current
        ?.querySelector('[data-explore="active"]')
        ?.scrollIntoView({ block: "nearest" });
  }, [exploreAt, expanded]);

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    // an input method (pinyin) is still composing: Enter and the arrows belong to it
    if (e.nativeEvent.isComposing || e.keyCode === 229) return;
    if (showExplore && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
      e.preventDefault();
      setExploreAt((i) =>
        e.key === "ArrowDown"
          ? Math.min(i + 1, exploreStops.length - 1)
          : Math.max(i - 1, -1),
      );
      return;
    }
    if (
      showExplore &&
      exploreFocus?.kind === "fold" &&
      (e.key === "Enter" || e.key === "ArrowRight" || e.key === "ArrowLeft")
    ) {
      e.preventDefault();
      toggle(
        exploreFocus.key,
        e.key === "Enter" ? undefined : e.key === "ArrowRight",
      );
      return;
    }
    if (showExplore && exploreFocus?.kind === "item" && e.key === "Enter") {
      e.preventDefault();
      choose(exploreFocus.id);
      return;
    }
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setCursor((c) => Math.min(c + 1, hits.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setCursor((c) => Math.max(c - 1, 0));
    } else if (e.key === "Enter" && showResults && hits[cursor]) {
      choose(hits[cursor].entity.id);
    } else if (e.key === "Escape") {
      setOpen(false);
      input.current?.blur();
    }
  };

  const scopeEntity = scope && data ? data.entities[scope] : undefined;

  return (
    <div className="pointer-events-auto relative">
      <div
        className={clsx(
          "glass flex h-12 items-center gap-2 rounded-2xl pr-4 pl-1.5 transition-shadow",
          open && "ring-2 ring-accent/40",
        )}
      >
        <div ref={scopeBox} className="relative shrink-0">
          <button
            onMouseDown={(ev) => ev.preventDefault()}
            onClick={() => setScopeOpen((o) => !o)}
            aria-haspopup="listbox"
            aria-expanded={scopeOpen}
            aria-label={t("territoryScope", lang)}
            className={clsx(
              "flex h-9 max-w-[9.5rem] items-center gap-1.5 rounded-xl px-2.5 text-[13px] font-medium transition-colors",
              scope
                ? "bg-accent-soft text-accent"
                : "text-muted hover:bg-hover hover:text-ink",
            )}
          >
            {scopeEntity && hasEmblem(scopeEntity) ? (
              <Emblem entity={scopeEntity} size={16} className="shrink-0" />
            ) : (
              <Search className="size-4 shrink-0" strokeWidth={2} />
            )}
            <span className="truncate">
              {scopeEntity
                ? shortName(scopeEntity, lang)
                : t("allTerritories", lang)}
            </span>
            <ChevronDown
              className={clsx(
                "size-3.5 shrink-0 transition-transform duration-200",
                scopeOpen && "rotate-180",
              )}
            />
          </button>
          <AnimatePresence>
            {scopeOpen && (
              <motion.ul
                role="listbox"
                initial={{ opacity: 0, y: -4, scale: 0.97 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: -4, scale: 0.97 }}
                transition={{ duration: 0.14, ease: "easeOut" }}
                className="glass scrollbar-thin absolute top-11 left-0 z-30 max-h-[min(60dvh,480px)] min-w-52 origin-top-left overflow-y-auto rounded-xl p-1"
              >
                {[{ e: null, depth: 0, header: undefined }, ...scopes].map(
                  ({ e, depth, header }) => {
                    const id = e?.id ?? null;
                    return (
                      <li
                        key={id ?? "all"}
                        role="option"
                        aria-selected={scope === id}
                      >
                        {header && (
                          <div className="px-2.5 pt-2 pb-1 text-[11px] font-semibold tracking-wider text-faint uppercase">
                            {header}
                          </div>
                        )}
                        <button
                          onMouseDown={(ev) => ev.preventDefault()}
                          onClick={() => {
                            setScope(id);
                            setScopeOpen(false);
                            setCursor(0);
                            setOpen(true);
                            input.current?.focus();
                          }}
                          className={clsx(
                            "flex w-full items-center gap-2.5 rounded-lg py-2 pr-2.5 text-left text-[13px] text-ink hover:bg-hover",
                            depth ? "pl-7" : "pl-2.5",
                            scope === id && "font-medium",
                          )}
                        >
                          <span className="grid size-5 shrink-0 place-items-center">
                            {e && hasEmblem(e) ? (
                              <Emblem entity={e} size={20} />
                            ) : (
                              <Search
                                className="size-4 text-muted"
                                strokeWidth={2}
                              />
                            )}
                          </span>
                          <span className="flex-1 truncate">
                            {e ? shortName(e, lang) : t("allTerritories", lang)}
                          </span>
                          {scope === id && (
                            <Check
                              className="size-3.5 shrink-0 text-accent"
                              strokeWidth={3}
                            />
                          )}
                        </button>
                      </li>
                    );
                  },
                )}
              </motion.ul>
            )}
          </AnimatePresence>
        </div>
        <span className="h-5 w-px shrink-0 bg-line" />
        <input
          ref={input}
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setCursor(0);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 120)}
          onKeyDown={onKeyDown}
          placeholder={t("searchPlaceholder", lang)}
          aria-label={t("searchPlaceholder", lang)}
          className="h-full min-w-0 flex-1 bg-transparent text-[15px] text-ink outline-none placeholder:text-faint"
        />
        {query ? (
          <button
            onClick={() => {
              setQuery("");
              select(null);
              input.current?.focus();
            }}
            className="grid size-7 place-items-center rounded-full text-muted hover:bg-hover"
            aria-label={t("close", lang)}
          >
            <X className="size-4" />
          </button>
        ) : (
          <kbd className="hidden rounded-md border border-line px-1.5 py-0.5 font-sans text-[11px] text-faint sm:block">
            {/Mac|iPhone|iPad/.test(navigator.platform) ? "⌘K" : "Ctrl K"}
          </kbd>
        )}
      </div>

      <AnimatePresence>
        {(showResults || showExplore) && data && (
          <motion.div
            ref={panel}
            initial={{ opacity: 0, y: -6, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -6, scale: 0.98 }}
            transition={{ duration: 0.16, ease: "easeOut" }}
            className="glass scrollbar-thin absolute inset-x-0 top-14 z-20 max-h-[min(70dvh,560px)] overflow-y-auto rounded-2xl p-1.5"
          >
            {showResults &&
              (hits.length ? (
                <ul role="listbox">
                  {hits.map((h, i) => {
                    const e = h.entity;
                    const accent = accentColor(data, e);
                    return (
                      <li key={e.id} role="option" aria-selected={i === cursor}>
                        <button
                          onMouseDown={(ev) => ev.preventDefault()}
                          onClick={() => choose(e.id)}
                          onMouseEnter={() => setCursor(i)}
                          className={clsx(
                            "flex w-full items-center gap-3 rounded-xl px-2.5 py-2 text-left",
                            i === cursor && "bg-hover",
                          )}
                        >
                          {hasEmblem(e) ? (
                            <span className="grid size-9 shrink-0 place-items-center">
                              <Emblem entity={e} size={32} />
                            </span>
                          ) : (
                            <span
                              className="grid size-9 shrink-0 place-items-center rounded-xl bg-accent-soft text-accent"
                              style={
                                accent
                                  ? { background: `${accent}22`, color: accent }
                                  : undefined
                              }
                            >
                              <EntityIcon entity={e} className="size-[18px]" />
                            </span>
                          )}
                          <span className="min-w-0 flex-1">
                            <span className="flex items-baseline gap-2">
                              <span className="truncate text-[14px] font-medium text-ink">
                                {displayName(e, lang)}
                              </span>
                              <span className="truncate text-[12px] text-faint">
                                {otherName(e, lang)}
                              </span>
                            </span>
                            <span className="block truncate text-[12px] text-muted">
                              {pathLabel(data, e, lang) || kindLabel(e, lang)}
                            </span>
                          </span>
                          {e.ref &&
                            (hasShield(e) ? (
                              <RouteShield entity={e} height={20} />
                            ) : (
                              <span className="rounded-md border border-line px-1.5 py-0.5 text-[11px] font-medium text-muted">
                                {e.ref}
                              </span>
                            ))}
                        </button>
                      </li>
                    );
                  })}
                  {allHits.length > hits.length && (
                    <li className="px-3 py-2 text-center text-[12px] text-faint">
                      {t("moreResults", lang).replace(
                        "{n}",
                        String(allHits.length - hits.length),
                      )}
                    </li>
                  )}
                </ul>
              ) : (
                <p className="px-3 py-4 text-center text-[13px] text-muted">
                  {t("noResults", lang)}
                </p>
              ))}
            {showExplore && (
              <div className="card-text p-1">
                {EXPLORE_CATEGORIES.map((cat) => {
                  const counts = cat.groups.map((g) => (exploreParts[g] ?? []).reduce((n, p) => n + p.rows.length, 0));
                  const total = counts.reduce((a, b) => a + b, 0);
                  if (!total) return null;
                  const catKey = `cat:${cat.key}`;
                  return (
                    <ExploreSection
                      key={catKey}
                      title={t(cat.title, lang)}
                      count={total}
                      category
                      open={!!expanded[catKey]}
                      active={exploreFocus?.kind === "fold" && exploreFocus.key === catKey}
                      onToggle={() => toggle(catKey)}
                    >
                {cat.groups.map((g) => {
                  const parts = exploreParts[g] ?? [];
                  const count = parts.reduce((n, p) => n + p.rows.length, 0);
                  if (!count) return null;
                  const list = (key: string, rows: ExploreRow[]) => (
                    <div
                      className={clsx(
                        "grid gap-1",
                        g === "cities" || g === "nations" || g === "provinces"
                          ? "grid-cols-2"
                          : "grid-cols-1",
                      )}
                    >
                      {rows.map((r) => {
                        const e = r.e;
                        const accent = accentColor(data, e);
                        // a nation's cities fly the nation's flag
                        const flagOf = hasEmblem(e)
                          ? e
                          : (data.entities[e.parent ?? ""] ?? e);
                        const active =
                          exploreFocus?.kind === "item" &&
                          exploreFocus.key === key &&
                          exploreFocus.id === e.id;
                        return (
                          <button
                            key={e.id}
                            data-explore={active ? "active" : undefined}
                            onMouseDown={(ev) => ev.preventDefault()}
                            onClick={() => choose(e.id)}
                            className={clsx(
                              "flex min-w-0 items-center gap-2 rounded-lg px-2 py-1.5 text-left text-[13px] text-ink hover:bg-hover",
                              active && "bg-hover",
                            )}
                          >
                            {g === "nations" ||
                            g === "provinces" ||
                            g === "cities" ||
                            g === "parties" ||
                            (g === "organizations" && hasEmblem(e)) ? (
                              <Emblem
                                entity={flagOf}
                                size={20}
                                className="shrink-0"
                              />
                            ) : g === "companies" ? (
                              <CompanyLogo entity={e} size={24} className="mx-0.5 shrink-0" />
                            ) : g === "wonders" ? (
                              <span className="grid size-7 shrink-0 place-items-center rounded-lg bg-violet-500/15 text-violet-500">
                                <EntityIcon entity={e} className="size-3.5" />
                              </span>
                            ) : g === "blocs" ? (
                              <span
                                className="grid size-7 shrink-0 place-items-center rounded-lg"
                                style={{
                                  background: `color-mix(in srgb, ${accent} 15%, transparent)`,
                                  color: accent,
                                }}
                              >
                                <EntityIcon entity={e} className="size-3.5" />
                              </span>
                            ) : g === "transit" ? (
                              <span className="flex w-9 shrink-0 justify-center">
                                <span
                                  className="h-1.5 w-6 rounded-full"
                                  style={{ background: accent }}
                                />
                              </span>
                            ) : g === "orders" ? (
                              <span className="flex w-7 shrink-0 justify-center">
                                <RibbonBar ribbon={e.order?.ribbon} width={24} height={9} />
                              </span>
                            ) : g === "organizations" ||
                              g === "people" ||
                              NATURAL_GROUPS.includes(g as NaturalGroup) ||
                              g === "airports" ||
                              g === "stations" ||
                              g === "ports" ||
                              g === "buildings" ||
                              g === "districts" ||
                              g === "military" ? (
                              <span className="grid size-7 shrink-0 place-items-center rounded-lg bg-hover text-muted">
                                <EntityIcon entity={e} className="size-3.5" />
                              </span>
                            ) : (
                              <span className="flex w-9 shrink-0 justify-center">
                                {hasShield(e) ? (
                                  <RouteShield
                                    entity={e}
                                    height={
                                      key === "roads:nationalExpressway"
                                        ? 20
                                        : 22
                                    }
                                  />
                                ) : (
                                  <span className="rounded border border-line px-1 text-[10px] font-medium whitespace-nowrap text-muted">
                                    {e.ref}
                                  </span>
                                )}
                              </span>
                            )}
                            {g === "wonders" ? (
                              <span className="min-w-0 flex-1 leading-snug">
                                <span className="block">
                                  {wonderName(e, lang)}
                                </span>
                                <span className="block text-[11.5px] text-faint">
                                  {e.wonder![lang]}
                                </span>
                              </span>
                            ) : (
                              <span className="min-w-0 flex-1 leading-snug">
                                {displayName(e, lang)}
                              </span>
                            )}
                            {r.right ? (
                              <span className="ml-auto shrink-0 text-[11.5px] text-faint tabular-nums">
                                {r.right}
                              </span>
                            ) : null}
                          </button>
                        );
                      })}
                    </div>
                  );
                  const fold = (
                    key: string,
                    title: string,
                    n: number,
                    body: React.ReactNode,
                    sub?: boolean,
                  ) => (
                    <ExploreSection
                      key={key}
                      title={title}
                      count={n}
                      sub={sub}
                      open={!!expanded[key]}
                      active={
                        exploreFocus?.kind === "fold" &&
                        exploreFocus.key === key
                      }
                      onToggle={() => toggle(key)}
                    >
                      {body}
                    </ExploreSection>
                  );
                  return fold(
                    g,
                    t(EXPLORE_TITLES[g], lang),
                    count,
                    parts.map((p) =>
                      p.title ? (
                        fold(
                          `${g}:${p.key}`,
                          p.title,
                          p.rows.length,
                          list(`${g}:${p.key}`, p.rows),
                          true,
                        )
                      ) : (
                        <div key="rows">{list(g, p.rows)}</div>
                      ),
                    ),
                  );
                })}
                    </ExploreSection>
                  );
                })}
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
