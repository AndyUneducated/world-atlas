import clsx from "clsx";
import { Check, ChevronDown, Search, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { islandName, islands, wonderName } from "../lib/entity";
import { displayName, otherName, shortName, t, typeHeading, typeName, type StringKey } from "../lib/i18n";
import { EXPLORE_TYPES, type ExploreGroup as ListedGroup } from "../lib/schema/tables.gen";
import { SearchIndex } from "../lib/search";
import { ROAD_NETWORKS } from "../lib/style";
import type { CardOf, Entity } from "../lib/types";
import { useAtlas } from "../store";
import { Emblem } from "./Emblem";
import { EntityMark } from "./EntityMark";
import { ErrorBoundary } from "./ErrorBoundary";
import {
  ancestorsOf, extentOf, formatQuantity, formatSpan, hasFlag, holdsNoLand, isA, isRegistryCountry, issuerOf, isWithin, nearestAbove, onIsland, ownParent, ownState, parentOf, personPost, resultLine, personRank, yearOf,
} from "../lib/read";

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
type NaturalGroup = "mountains" | "waters" | "coasts" | "landforms";
/** The groups of natural features, in the order of the cards' definition. */
const NATURAL_GROUPS = (Object.keys(EXPLORE_TYPES) as ListedGroup[]).filter(
  (g): g is NaturalGroup => EXPLORE_TYPES[g].kind === "natural",
);
/** The groups of the explore list: those the cards' definition gives (`explore` in schema/enums.json), and the wonders,
 * which are cards of several kinds. */
type ExploreGroup = ListedGroup | "wonders";
/** M243: the explore list's six categories, each folding its groups, each group its subgroups. */
type ExploreCategory = "wondersAll" | "places" | "politics" | "economy" | "militaryAll" | "transport" | "nature" | "built";
const EXPLORE_CATEGORIES = [
  // wonders are mountains, lines and places alike, so a category of their own, first
  { key: "wondersAll", title: "wonders", groups: ["wonders"] },
  { key: "places", title: "exploreCatPlaces", groups: ["nations", "provinces", "cities", "districts"] },
  { key: "politics", title: "exploreCatPolitics", groups: ["blocs", "parties", "organizations", "people", "orders"] },
  { key: "economy", title: "exploreCatEconomy", groups: ["companies"] },
  { key: "militaryAll", title: "exploreCatMilitary", groups: ["conflicts", "forces", "military"] },
  { key: "transport", title: "exploreCatTransport", groups: ["roads", "transit", "stations", "ports", "airports"] },
  { key: "nature", title: "exploreCatNature", groups: [...NATURAL_GROUPS] },
  { key: "built", title: "exploreBuildings", groups: ["buildings"] },
] satisfies { key: ExploreCategory; title: StringKey; groups: ExploreGroup[] }[];
/** Every group is in a category: a group the cards' definition adds and no category lists does not compile. */
type Categorised = (typeof EXPLORE_CATEGORIES)[number]["groups"][number];
((listed: [ExploreGroup] extends [Categorised] ? true : never) => listed)(true);
/** The types of place shown in groups of their own (stations, ports, airports, military sites), so not again under
 * buildings. */
const OWN_GROUP_PLACES = new Set(
  Object.entries(EXPLORE_TYPES).flatMap(([g, x]) => (x.kind === "place" && g !== "buildings" ? x.types : [])),
);
/** A title for every group: the list's own, and every group the cards' definition names. */
const EXPLORE_TITLES: Record<ExploreGroup | ListedGroup, StringKey> = {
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
const MILITARY_SUBTYPES = new Set(EXPLORE_TYPES.military.types);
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
/** A company: an organisation with its `company` block. */
type Company = CardOf<"organization"> & { company: NonNullable<CardOf<"organization">["company"]> };
const byRef = (a: CardOf<"route">, b: CardOf<"route">) =>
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
      (e) => isA(e, "division", "country") && isRegistryCountry(e),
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
      (e) => isA(e, "division", "country") && holdsNoLand(e),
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
    const out = new Map<string, CardOf<"division">[]>();
    if (!data) return out;
    const order = new Map(data.manifest.regions.map((r, i) => [r.id, i]));
    for (const e of Object.values(data.entities)) {
      if (!isA(e, "division", "dependency")) continue;
      const n = nearestAbove(data, e, (a) => isA(a, "division", "country"))?.id;
      if (n) out.set(n, [...(out.get(n) ?? []), e]);
    }
    for (const list of out.values())
      list.sort(
        (a, b) =>
          (order.get(a.id) ?? 1e9) - (order.get(b.id) ?? 1e9) ||
          (a.codes.admin ?? "").localeCompare(b.codes.admin ?? ""),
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
      [e, ...(data ? ancestorsOf(data, e) : [])].map((a) => at.get(a.id)).find(Boolean);
  }, [scopes, data]);
  const inScope = useMemo(() => {
    const under = (e?: Entity) =>
      !!e && !!scope && isWithin(e, scope);
    return (e: Entity) =>
      !scope ||
      under(e) ||
      ((e.kind === "party" || e.kind === "route") && !!e.territories?.some((id) => under(data?.entities[id]))) ||
      (e.kind === "route" && e.via.some((id) => under(data?.entities[id])));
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
      e.kind === "division"
        ? e.children
            .map((id) => data.entities[id])
            .filter((c): c is CardOf<"division"> => isA(c, "division", "locality") && inScope(c))
        : [],
    );
  }, [data, explored, scopes, inScope]);
  /** Countries, each followed by its territories (China's territories, California). */
  const nationList = useMemo(
    () => scopes.map((x) => x.e).filter(inScope),
    [scopes, inScope],
  );
  const routes = useMemo(() => {
    const out: Record<RoadGroup | RailGroup, CardOf<"route">[]> = {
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
      if (e.kind !== "route" || !inScope(e)) continue;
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
                (ROAD_NETWORKS[k] as readonly string[]).includes(e.network),
              );
      if (g) out[g].push(e);
    }
    for (const g of ROAD_GROUPS) out[g].sort(byRef);
    for (const g of ["rail", "maglevs"] as const)
      out[g].sort(
        (a, b) => b.stats.length_km - a.stats.length_km,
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
      (!isA(r, "division", "dependency") && !!states.get(r.id)?.has(id));
    const home = (e: Entity) => {
      const own = territories.filter(
        (r) =>
          ancestorsOf(data, e).some((a) => owns(r, a.id)) ||
          (e.kind === "route" &&
            (e.territories?.some((a) => owns(r, a)) ||
              e.via.some((v) =>
                !!data.entities[v] && ancestorsOf(data, data.entities[v]).some((a) => owns(r, a.id)),
              ))),
      );
      return own.length === 1
        ? territories.indexOf(own[0])
        : territories.length;
    };
    const rank = (e: Entity) => home(e) * 10 + KIND_ORDER.indexOf(e.kind);
    return Object.values(data.entities)
      .filter((e) => "wonder" in e && e.wonder && inScope(e))
      .sort((a, b) => rank(a) - rank(b));
  }, [data, explored, territories, areas, inScope]);
  /** Parties standing in the scope, most seats in its parliaments first, then in every parliament. */
  const partyList = useMemo(() => {
    if (!data || !explored) return [];
    const parliament = (id: string) => {
      return isA(data.entities[id], "division", "dependency", "country");
    };
    const seats = (e: CardOf<"party">, scoped: boolean) =>
      e.seats
        .filter(
          (s) => parliament(s.at) && (!scoped || inScope(data.entities[s.at])),
        )
        .reduce((a, s) => a + s.seats, 0);
    return Object.values(data.entities)
      .filter((e): e is CardOf<"party"> => isA(e, "party") && inScope(e))
      .map((e) => ({ e, seats: seats(e, true), total: seats(e, false) }))
      .sort(
        (a, b) =>
          b.seats - a.seats ||
          b.e.members - a.e.members ||
          b.total - a.total,
      );
  }, [data, explored, inScope]);
  /** Every group's parts: subgroups that fold on their own where a group mixes kinds or places, else its rows. */
  const exploreParts = useMemo(() => {
    const none: Partial<Record<ExploreGroup, ExploreSub[]>> = {};
    if (!data || !explored) return none;
    const all = Object.values(data.entities).filter(
      (e) => !!extentOf(e) && inScope(e),
    );
    const km = (v?: number) => (v ? formatQuantity(v, "km", lang) : undefined);
    const m = (v?: number) => (v ? formatQuantity(v, "m", lang) : undefined);
    const flat = (rows: ExploreRow[]): ExploreSub[] => [{ key: "", rows }];
    const sub = <E extends Entity>(
      key: string,
      title: string,
      list: E[],
      right?: (e: E) => string | undefined,
    ): ExploreSub[] =>
      list.length
        ? [{ key, title, rows: list.map((e) => ({ e, right: right?.(e) })) }]
        : [];
    const length = (e: CardOf<"route">) => km(e.stats.length_km);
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
    const list_nations: ExploreSub[] = byArea(nationList.filter((e) => !unitIds.has(e.id)));
    const list_provinces: ExploreSub[] = byArea(nationList.filter((e) => unitIds.has(e.id)));
    const list_cities: ExploreSub[] = byArea(cities);
    const cityOrder = new Map(cities.map((c, i) => [c.id, i]));
    const list_districts: ExploreSub[] = byArea(
      all
        .filter((e): e is CardOf<"division"> => isA(e, "division", "borough"))
        .sort((a, b) => (cityOrder.get(parentOf(data, a)?.id ?? "") ?? 1e9) - (cityOrder.get(parentOf(data, b)?.id ?? "") ?? 1e9) || (a.codes.admin ?? "").localeCompare(b.codes.admin ?? "")),
    ).map((p) => ({ ...p, rows: p.rows.map((r) => ({ ...r, right: displayName(ownParent(data, r.e), lang) })) }));
    const list_wonders: ExploreSub[] = flat(wonders.map((e) => ({ e })));
    const list_parties: ExploreSub[] = flat(
      partyList.map((p) => ({
        e: p.e,
        right: `${p.seats} ${t("seatsUnit", lang)}`,
      })),
    );
    const list_roads: ExploreSub[] = ROAD_GROUPS.flatMap((g) =>
      sub(g, t(g, lang), routes[g], length),
    );
    // organisations by kind, each under the state it is based in
    const state = (e: Entity) => ownState(data, e);
    const stateAt = new Map(scopes.map((x, i) => [x.e.id, i]));
    // cards under the one each belongs to (its state, or who awards it), the owners in the order of the scope choices
    // (an owner that is no scope choice, a province or a union that awards an order, after those that are)
    const byOwner = <E extends Entity>(list: E[], ownerOf: (e: E) => Entity): [Entity, E[]][] => {
      const groups = new Map<Entity, E[]>();
      for (const e of list) groups.set(ownerOf(e), [...(groups.get(ownerOf(e)) ?? []), e]);
      return [...groups.entries()].sort(([a], [b]) => (stateAt.get(a.id) ?? 1e9) - (stateAt.get(b.id) ?? 1e9) || a.id.localeCompare(b.id));
    };
    const list_organizations: ExploreSub[] = EXPLORE_TYPES.organizations.types.flatMap((k) =>
      sub(
        k,
        typeHeading("organization", k, lang),
        Object.values(data.entities)
          .filter(
            (e) => e.kind === "organization" && e.subtype === k && inScope(e),
          )
          .sort(
            (a, b) =>
              (stateAt.get(state(a).id) ?? 1e9) -
                (stateAt.get(state(b).id) ?? 1e9) ||
              displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh"),
          ),
        (e) => {
          return shortName(state(e), lang);
        },
      ),
    );
    // M300: companies, those at work in many states first, then under the state or territory each is based in,
    // largest first; a company's trade at the right
    const companies = Object.values(data.entities).filter((e): e is Company => isA(e, "organization", "company") && !!e.company && inScope(e));
    const bySize = (a: Company, b: Company) => b.company.employees - a.company.employees;
    const trade = (e: Company) => e.company.sector[lang];
    // "across borders" is for a company at work in three or more other states; one with a branch next door stays under its own
    const wide = (e: Company) => (e.company.operates_in?.length ?? 0) >= 3;
    const abroad = companies.filter(wide).sort(bySize);
    const list_companies: ExploreSub[] = [
      ...sub("abroad", t("crossBorderCompanies", lang), abroad, trade),
      ...byOwner(companies.filter((e) => !wide(e)), state).flatMap(([owner, list]) => sub(owner.id, shortName(owner, lang), list.sort(bySize), trade)),
    ];
    // M205: people under their state, in the order of their highest role (leaders first)
    const persons = Object.values(data.entities).filter((e): e is CardOf<"person"> => isA(e, "person") && inScope(e));
    const list_people: ExploreSub[] = byOwner(persons, state).flatMap(([owner, list]) =>
      sub(
        owner.id,
        shortName(owner, lang),
        list.sort((a, b) => personRank(a) - personRank(b) || displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh")),
        (e) => personPost(e, lang),
      ),
    );
    // M221: the orders and decorations of each state, province or union that awards them, in its order of wear
    const orders = Object.values(data.entities).filter((e): e is CardOf<"order"> => isA(e, "order") && inScope(e));
    const list_orders: ExploreSub[] = byOwner(orders, (e) => issuerOf(data, e)).flatMap(([owner, list]) =>
      sub(
        owner.id,
        shortName(owner, lang),
        list.sort((a, b) => a.order.precedence - b.order.precedence),
        (e) => typeName(e, lang),
      ),
    );
    // M229: each state's armed forces, each force followed by those under it
    const topForces = Object.values(data.entities).filter((e): e is CardOf<"force"> => isA(e, "force") && !e.force.parent && inScope(e));
    const tree = (e: CardOf<"force">): CardOf<"force">[] => [e, ...e.force.children.map((id) => data.entities[id]).filter((c): c is CardOf<"force"> => isA(c, "force")).flatMap(tree)];
    const list_forces: ExploreSub[] = byOwner(topForces, state).flatMap(([owner, list]) => sub(owner.id, shortName(owner, lang), list.flatMap(tree), (e) => typeName(e, lang)));
    // M268: wars and conflicts with a side in the scope, the fighting ones first, then by when they began
    const STATUS_ORDER = ["active", "ceasefire", "frozen", "dispute", "ended"];
    const list_conflicts: ExploreSub[] = flat(
      Object.values(data.entities)
        .filter((e): e is CardOf<"conflict"> => isA(e, "conflict") && (!scope || e.conflict.sides.some((s) => (s.states ?? []).some((id) => !!data.entities[id] && inScope(data.entities[id])))))
        .sort(
          (a, b) =>
            STATUS_ORDER.indexOf(a.conflict.status) - STATUS_ORDER.indexOf(b.conflict.status) ||
            a.conflict.start.localeCompare(b.conflict.start),
        )
        .map((e) => ({ e, right: formatSpan(yearOf(e.conflict.start), e.conflict.end === undefined ? undefined : yearOf(e.conflict.end), lang, "figures") })),
    );
    // blocs: those with a member in the scope
    // M196: the states' blocs, then the party internationals (those with a member party in the scope)
    const blocs = Object.values(data.entities).filter((e): e is CardOf<"bloc"> => isA(e, "bloc"));
    const memberIn = (e: CardOf<"bloc">) =>
      (e.member_parties ?? []).some(
        (m) =>
          (m.status === "member" ||
            m.status === "observer" ||
            m.status === "associate") &&
          inScope(data.entities[m.id]),
      );
    const list_blocs: ExploreSub[] = [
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
    const cityOf = (e: Entity) => nearestAbove(data, e, (a) => cityAt.has(a.id))?.id;
    const metro = all
      .filter((e): e is CardOf<"route"> => isA(e, "route", "metro"))
      .sort(
        (a, b) =>
          (cityAt.get(cityOf(a) ?? "") ?? 1e9) -
            (cityAt.get(cityOf(b) ?? "") ?? 1e9) || lineNo(a) - lineNo(b),
      );
    const list_transit: ExploreSub[] = [
      ...sub("rail", t("exploreRail", lang), routes.rail, length),
      ...sub("maglevs", t("exploreMaglev", lang), routes.maglevs, length),
      ...sub("metro", t("exploreMetro", lang), metro, length),
    ];
    const of = (subtype: string) =>
      all.filter((e): e is CardOf<"natural"> => e.kind === "natural" && e.subtype === subtype);
    // each natural feature's figure: its area, else its length, else its height
    const figure = (e: CardOf<"natural">): [number, string | undefined] => {
      const s = e.stats;
      if (BY_AREA.has(e.subtype) && s.area_km2_mapped)
        return [
          s.area_km2_mapped,
          formatQuantity(s.area_km2_mapped, "km2", lang),
        ];
      if (s.length_km) return [s.length_km, km(s.length_km)];
      const h = s.elevation_m ?? s.elev_max_m;
      if (h) return [h, m(h)];
      return [0, undefined];
    };
    const natural = (g: NaturalGroup): ExploreSub[] =>
      EXPLORE_TYPES[g].types.flatMap((k) =>
        sub(
          k,
          typeHeading("natural", k, lang),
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
    const regionOf = (e: Entity) => nearestAbove(data, e, (a) => regionAt.has(a.id))?.id;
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
      const c = nearestAbove(data, e, (a) => isA(a, "division", "locality"));
      return c ? displayName(c, lang) : undefined;
    };
    const list_airports: ExploreSub[] = byRegion(
      all
        .filter((e) => isA(e, "place", "airport"))
        .sort((a, b) =>
          displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh"),
        ),
      cityName,
    );
    const byName = (a: Entity, b: Entity) => displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh");
    const list_stations: ExploreSub[] = byRegion(all.filter((e) => isA(e, "place", "station")).sort(byName), cityName);
    const list_ports: ExploreSub[] = byRegion(all.filter((e) => isA(e, "place", "port")).sort(byName), cityName);
    // every other named place: offices, factories, schools, palaces…, by kind within each territory or state
    const list_buildings: ExploreSub[] = byRegion(
      all
        .filter((e) => e.kind === "place" && !OWN_GROUP_PLACES.has(e.subtype))
        .sort((a, b) => typeName(a, lang).localeCompare(typeName(b, lang), lang) || byName(a, b)),
      (e) => typeName(e, lang),
    );
    const list_military: ExploreSub[] = byRegion(
      all
        .filter((e): e is CardOf<"place"> => e.kind === "place" && MILITARY_SUBTYPES.has(e.subtype))
        .sort(
          (a, b) =>
            a.subtype.localeCompare(b.subtype) ||
            displayName(a, "zh").localeCompare(displayName(b, "zh"), "zh"),
        ),
      (e) => typeName(e, lang),
    );
    // Every group with its list, by name: a group the cards' definition adds (`explore` in schema/enums.json, a new
    // kind's or a new type's) and this does not list does not compile, and neither does one listed here and not built.
    const every: Record<ExploreGroup, ExploreSub[]> = {
      nations: list_nations,
      provinces: list_provinces,
      cities: list_cities,
      districts: list_districts,
      wonders: list_wonders,
      parties: list_parties,
      roads: list_roads,
      organizations: list_organizations,
      companies: list_companies,
      people: list_people,
      orders: list_orders,
      forces: list_forces,
      conflicts: list_conflicts,
      blocs: list_blocs,
      transit: list_transit,
      airports: list_airports,
      stations: list_stations,
      ports: list_ports,
      buildings: list_buildings,
      military: list_military,
      mountains: natural("mountains"),
      waters: natural("waters"),
      coasts: natural("coasts"),
      landforms: natural("landforms"),
    };
    const parts: Partial<Record<ExploreGroup, ExploreSub[]>> = every;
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
            {scopeEntity && hasFlag(scopeEntity) ? (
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
                            {e && hasFlag(e) ? (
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
            {/* the lists are tried afresh whenever what is searched for changes */}
            <ErrorBoundary name={t("searchBroken", lang)} resetKey={`${scope ?? ""} ${query}`}>
            {showResults &&
              (hits.length ? (
                <ul role="listbox">
                  {hits.map((h, i) => {
                    const e = h.entity;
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
                          <EntityMark entity={e} size="result" />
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
                              {resultLine(data, e, lang)}
                            </span>
                          </span>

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
                            <EntityMark entity={e} size="row" />
                            {g === "wonders" && "wonder" in e && e.wonder ? (
                              <span className="min-w-0 flex-1 leading-snug">
                                <span className="block">
                                  {wonderName(e, lang)}
                                </span>
                                <span className="block text-[11.5px] text-faint">
                                  {e.wonder[lang]}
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
            </ErrorBoundary>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
