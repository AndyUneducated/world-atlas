import clsx from "clsx";
import {
  Banknote,
  Building2,
  CalendarDays,
  Car,
  ChartNoAxesColumn,
  ChevronLeft,
  Columns3,
  Droplets,
  Flag as FlagIcon,
  Gauge,
  Landmark,
  LandPlot,
  ListOrdered,
  Maximize2,
  Mountain,
  Ruler,
  Shell,
  Sparkles,
  Star,
  TrainFront,
  Users,
  X,
  type LucideIcon,
} from "lucide-react";
import { animate, AnimatePresence, motion, useMotionValue } from "motion/react";
import { useEffect, useMemo, useRef, useState, type CSSProperties, type PointerEvent as ReactPointerEvent, type ReactNode, type RefObject } from "react";
import { CardTabs, EntityLink, NotApplicable, Paragraphs, PartOf, Rows, ScrollArea, scrollerOf, Section, ShareBar, ShareRows, Sub, useCardScroll } from "./CardParts";
import { IndicatorRows, indicatorReference, type Reference } from "./Indicators";
import { CompaniesOf, CompanyLists, CompanyLogoPlate, companyRows, OperatedBy } from "./Company";
import { Emblem, Flag, FlagOrDot } from "./Emblem";
import { CouncilSection, ElectionSection, LegislatureSection, PartiesSection, PartySections } from "./Politics";
import { BackedSection, CardGroups } from "./Nation";
import { LicencePlate } from "./LicencePlate";
import { PersonSections } from "./Person";
import { assertNever } from "../lib/read/kind";
import { seatRow } from "./Seat";
import { ConflictImage, ConflictSections } from "./Conflict";
import { ForceList, ForceSections, zoneForces } from "./Force";
import { OrderSections } from "./Order";
import { RouteTimeline } from "./RouteTimeline";
import { RelationsSection, relationSummary } from "./Relations";
import { Climograph } from "./Climograph";
import { climateName } from "../lib/climate";
import { useMobile } from "../lib/viewport";
import { accentMark, wonderName } from "../lib/entity";
import { NOW } from "../lib/people";
import { displayName, shortName, t, type StringKey } from "../lib/i18n";
import { NAME_LANG, PARTY_STANDING } from "../lib/schema/tables.gen";
import { ETHNIC_GROUPS, NAME_LANGS, type AtlasData, type CardOf, type Entity, type Lang, type NaField, type Names } from "../lib/types";
import { useAtlas } from "../store";
import { EntityMark, FlagLightbox, HeadFlag } from "./EntityMark";
import {
  accentColor, acrossLabel, ancestorsOf, extentOf, formatDate, formatDuration, formatNumber, formatPopulation, formatQuantity, formatQuantityRange, formatUsd, fliesFlagOf, hasFlag, isA, isCompany, issuerOf, lineage,
  holdsNoLand, headLine, nearestAbove, ownParent, parentOf, personPostSince, pictureOf, quantity, scaleNumber, partyUnitWords, seatOf, spansOf, stateOf, unitName, unitWords, yearOf, type UnitWord,
} from "../lib/read";

type StatItem = { label: string; value: string; unit?: string; icon: LucideIcon };

function Stat({ label, value, unit, icon: Icon, accent }: StatItem & { accent: string }) {
  return (
    <div
      className="@container relative overflow-hidden rounded-2xl border px-3 pt-2.5 pb-2"
      style={{ background: `color-mix(in srgb, ${accent} 7%, var(--ui-hover))`, borderColor: `color-mix(in srgb, ${accent} 16%, transparent)` }}
    >
      <span className="absolute inset-x-3 top-0 h-px opacity-70" style={{ background: `linear-gradient(90deg, ${accent}, transparent)` }} />
      <div className="flex items-start gap-1.5 text-[11px] leading-tight text-muted">
        <Icon className="mt-px size-3 shrink-0" style={{ color: "var(--card-accent)" }} />
        <span className="min-w-0 break-words">{label}</span>
      </div>
      <div className="mt-1 text-[clamp(13px,17cqi,18px)] leading-tight font-semibold tracking-tight text-ink tabular-nums">{value}</div>
      {unit && <div className="mt-0.5 break-words text-[10.5px] leading-tight text-faint">{unit}</div>}
    </div>
  );
}

/** A range of large counts on one shared scale, "1.2–3.4" with the scale moved into the unit ("万辆/日"). */
function scaledSpan([lo, hi]: [number, number], lang: Lang, unit: string): { value: string; unit: string } {
  const [div, scale] =
    lang === "zh" ? (hi >= 1e8 ? [1e8, "亿"] : hi >= 1e4 ? [1e4, "万"] : [1, ""]) : hi >= 1e6 ? [1e6, "million "] : hi >= 1e3 ? [1e3, "thousand "] : [1, ""];
  const f = (v: number) => formatNumber(v / div, lang, div > 1 && v / div < 100 ? 1 : 0);
  return { value: lo === hi ? f(lo) : `${f(lo)}–${f(hi)}`, unit: `${scale}${unit}` };
}

/** A state's card block: a division's, and a union of states' (a bloc with `nation`), which has the same fields. */
type Land = CardOf<"division"> | CardOf<"bloc">;

function lengthStat(e: CardOf<"route"> | CardOf<"natural">, lang: Lang): StatItem[] {
  return e.stats.length_km ? [{ label: t("length", lang), ...quantity(e.stats.length_km, "km", lang), icon: Ruler }] : [];
}

function areaStat(e: Land | CardOf<"natural"> | CardOf<"place">, lang: Lang): StatItem[] {
  const label = t("area", lang);
  if ((e.kind === "division" || e.kind === "bloc") && e.area_km2) {
    const q = quantity(e.area_km2, "km2", lang);
    return [{ label, value: q.value, unit: holdsNoLand(e) ? `${q.unit} · ${t("uncontrolledShort", lang)}` : q.unit, icon: LandPlot }];
  }
  const mapped = e.kind === "bloc" ? undefined : e.stats?.area_km2_mapped;
  if (!mapped) return [];
  // a site under a square kilometre is measured in hectares
  return [{ label, ...(mapped < 1 ? quantity(mapped * 100, "ha", lang) : quantity(mapped, "km2", lang)), icon: LandPlot }];
}

function gdpStat(usd: number, lang: Lang): StatItem {
  const { value, unit } = scaleNumber(usd, lang, true);
  return { label: t("gdp", lang), value, unit: lang === "zh" ? `${unit}美元` : `${unit} USD`, icon: Banknote };
}

function partyStats(e: CardOf<"party">, lang: Lang, data: AtlasData): StatItem[] {
  const held = e.seats;
  const members: StatItem = { label: t("members", lang), value: formatNumber(e.members, lang), unit: t("membersUnit", lang), icon: Users };
  const sum = (type: "dependency" | "locality") => {
    const rows = held.filter((s) => isA(data.entities[s.at], "division", type));
    return [rows.reduce((a, s) => a + s.seats, 0), rows.length];
  };
  const nation = held.map((s) => data.entities[s.at]).find((at): at is CardOf<"division"> => isA(at, "division", "country"));
  const elected = nation?.legislature;
  if (nation && elected) {
    // its row in the chamber: a party seated only in the upper house has none, and then no figure for the chamber
    const row = elected.parties.find((p) => p.id === e.id);
    return [
      members,
      ...(row
        ? [
            { label: t("statNational", lang), value: String(row.seats), unit: lang === "zh" ? `席 · 共 ${elected.seats} 席` : `of ${elected.seats} seats`, icon: Landmark },
            { label: t("statVote", lang), value: formatQuantity(row.vote, "percent", lang), unit: shortName(nation, lang), icon: ChartNoAxesColumn },
          ]
        : []),
    ];
  }
  // a party of a fixed-chamber state: its seats in that chamber, if any, and where it stands
  const state = stateOf(data, e);
  const chamber = state && (state.kind === "division" || state.kind === "bloc") ? state.nation?.legislature : undefined;
  if (state && chamber && "groups" in chamber) {
    const seats = held.filter((s) => s.at === state.id).reduce((a, s) => a + s.seats, 0);
    return [
      members,
      { label: t("statNational", lang), value: seats ? String(seats) : "—", unit: lang === "zh" ? `席 · 共 ${chamber.seats} 席` : `of ${chamber.seats} seats`, icon: Landmark },
      { label: t("partyStanding", lang), value: PARTY_STANDING[e.standing][lang], unit: shortName(state, lang), icon: FlagIcon },
    ];
  }
  const [terr, nTerr] = sum("dependency");
  const [city, nCity] = sum("locality");
  // a party of territories: their parliaments are called as that kind of unit calls its own (partyUnitWords)
  const word = (what: UnitWord) => {
    const w = partyUnitWords(data, e, what, lang);
    if (w === undefined) throw new Error(`${e.id}: a party of a state with no seat in its chamber and no fixed chamber`);
    return w;
  };
  // "席 · 3 个领地" / "seats in 3": Chinese counts them by their word (the unit's own, a city's), English gives the number
  const across = (n: number, counted: () => string) => (lang === "zh" ? `席 · ${n} 个${counted()}` : `seats in ${n}`);
  return [
    members,
    { label: word("parliaments"), value: String(terr), unit: across(nTerr, () => word("counted")), icon: Landmark },
    { label: t("statCouncils", lang), value: String(city), unit: across(nCity, () => t("citiesCounted", lang)), icon: Building2 },
  ];
}

function routeStats(e: CardOf<"route">, lang: Lang): StatItem[] {
  if (e.road) {
    const [lo, hi] = e.road.lanes;
    return [
      ...lengthStat(e, lang),
      { label: t("lanes", lang), value: lo === hi ? String(lo * 2) : `${lo * 2}–${hi * 2}`, unit: t("bothWays", lang), icon: Columns3 },
      { label: t("dailyTraffic", lang), ...scaledSpan(e.road.aadt, lang, t("vehiclesPerDay", lang)), icon: Car },
    ];
  }
  const out = lengthStat(e, lang);
  if (e.tech || e.service) {
    if (e.tech?.operating_speed_kmh) out.push({ label: t("operatingSpeed", lang), value: String(e.tech.operating_speed_kmh), unit: "km/h", icon: Gauge });
    if (e.service && "freight_t_per_year" in e.service) {
      const n = e.service.freight_t_per_year;
      out.push({ label: t("freightVolume", lang), ...scaledSpan([n, n], lang, t("tonnesPerYear", lang)), icon: TrainFront });
    } else if (e.service) {
      const n = e.service.ridership_per_year;
      out.push({ label: t("ridership", lang), ...scaledSpan([n, n], lang, t("tripsPerYear", lang)), icon: TrainFront });
    }
    return out;
  }
  if (e.stats.undersea_tunnel_km) out.push({ label: t("underseaTunnel", lang), ...quantity(e.stats.undersea_tunnel_km, "km", lang), icon: Ruler });
  return out;
}

function landStats(e: Land, lang: Lang): StatItem[] {
  const out: StatItem[] = [];
  const na = (field: NaField) => e.kind === "division" && !!e.na?.fields.includes(field);
  if (e.population) out.push({ label: t("population", lang), value: formatPopulation(e.population, lang), icon: Users });
  else if (na("population")) out.push({ label: t("population", lang), value: t("notApplicable", lang), icon: Users });
  out.push(...areaStat(e, lang));
  if (e.economy) out.push(gdpStat(e.economy.gdp_usd, lang));
  else if (na("economy")) out.push({ label: t("gdp", lang), value: t("notApplicable", lang), icon: Banknote });
  if (e.stats?.density_per_km2) out.push({ label: t("density", lang), ...quantity(e.stats.density_per_km2, "perKm2", lang), icon: ChartNoAxesColumn });
  if (e.kind === "division") {
    if (e.stats.skyways_km) out.push({ label: t("skyways", lang), ...quantity(e.stats.skyways_km, "km", lang), icon: Ruler });
    if (e.stats.elev_max_m) out.push({ label: t("maxElevation", lang), ...quantity(e.stats.elev_max_m, "m", lang), icon: Mountain });
  }
  return out;
}

function naturalStats(e: CardOf<"natural">, lang: Lang): StatItem[] {
  const out = areaStat(e, lang);
  if (e.stats.islands) out.push({ label: t("islands", lang), value: formatNumber(e.stats.islands, lang), icon: Shell });
  out.push(...lengthStat(e, lang));
  if (e.stats.elevation_m) out.push({ label: t("elevation", lang), ...quantity(e.stats.elevation_m, "m", lang), icon: Mountain });
  if (e.stats.prominence_m) out.push({ label: t("prominence", lang), ...quantity(e.stats.prominence_m, "m", lang), icon: Mountain });
  if (e.stats.width_km) out.push({ label: t("width", lang), ...quantity(e.stats.width_km, "km", lang), icon: Ruler });
  if (e.stats.drainage_km2) out.push({ label: t("drainage", lang), ...quantity(e.stats.drainage_km2, "km2", lang), icon: Droplets });
  if (e.stats.elev_max_m) out.push({ label: t("maxElevation", lang), ...quantity(e.stats.elev_max_m, "m", lang), icon: Mountain });
  return out;
}

/** The headline figures, three at most: roads by length, lanes and traffic; railways by length, speed and riders;
 * divisions by people, area and GDP; natural features and places by what they are measured in. */
function stats(e: Entity, lang: Lang, data: AtlasData): StatItem[] {
  switch (e.kind) {
    case "person": {
      const { born, died } = e.person;
      const since = personPostSince(e);
      const inPost = since === undefined ? 0 : NOW - yearOf(since);
      return [
        ...(!died ? [{ label: t("personAge", lang), ...quantity(NOW - yearOf(born.date), "years", lang), icon: Users }] : []),
        ...(!died && inPost >= 1 ? [{ label: t("statInPost", lang), ...quantity(inPost, "yearSpan", lang), icon: CalendarDays }] : []),
      ];
    }
    case "order": {
      const people = [...new Set(e.holders.map((h) => h.id))].map((id) => data.entities[id]).filter((p): p is CardOf<"person"> => isA(p, "person"));
      const living = people.filter((p) => !p.person.died).length;
      return [
        ...(e.order.established ? [{ label: t("orderEstablished", lang), value: formatDate(e.order.established, lang, "figures"), icon: CalendarDays }] : []),
        ...(e.order.precedence ? [{ label: t("orderPrecedence", lang), value: lang === "zh" ? `第 ${e.order.precedence}` : `No. ${e.order.precedence}`, icon: ListOrdered }] : []),
        ...(people.length ? [{ label: t("statLivingHolders", lang), value: String(living), unit: t("membersUnit", lang), icon: Users }] : []),
      ];
    }
    case "force": {
      const f = e.force;
      return [
        ...(f.strength ? [{ label: t("forceStrength", lang), value: formatNumber(f.strength, lang), unit: t("membersUnit", lang), icon: Users }] : []),
        ...(f.founded ? [{ label: t("forceFounded", lang), value: formatDate(yearOf(f.founded), lang, "figures"), icon: CalendarDays }] : []),
      ];
    }
    case "party":
      return partyStats(e, lang, data);
    case "route":
      return routeStats(e, lang);
    case "division":
    case "bloc":
      return landStats(e, lang).slice(0, 3);
    case "natural":
      return naturalStats(e, lang).slice(0, 3);
    case "place": {
      const out = areaStat(e, lang);
      if (e.stats?.bridge_km) out.push({ label: t("seaBridge", lang), ...quantity(e.stats.bridge_km, "km", lang), icon: Ruler });
      return out;
    }
    case "organization":
    case "conflict":
      return [];
  }
}

function speedText(speed: NonNullable<CardOf<"route">["speed"]>, lang: Lang) {
  const nums = speed.limits.filter((v): v is number => v !== null);
  if (speed.limits.includes(null)) {
    if (!nums.length) return t("noLimit", lang);
    const lo = Math.min(...nums);
    const limit = formatQuantity(lo, "kmh", lang);
    return `${t("noLimit", lang)} · ${lang === "zh" ? `${t("inPlaces", lang)} ${limit}` : `${limit} ${t("inPlaces", lang)}`}`;
  }
  return formatQuantityRange(Math.min(...nums), Math.max(...nums), "kmh", lang);
}

/** A part's share of a whole, in per cent. */
const share = (part: number, whole: number) => (whole > 0 ? (100 * part) / whole : 0);

function EngineeringSection({ entity, lang }: { entity: CardOf<"route">; lang: Lang }) {
  const eng = entity.engineering;
  if (!eng) return null;
  if (!eng.length_km)
    return (
      <Section title={t("engineeringTitle", lang)}>
        <p className="text-[13px] text-muted">{t("nothingBuilt", lang)}</p>
      </Section>
    );
  const total = entity.stats.length_km;
  const pct = (part: number) => formatQuantity(share(part, eng.length_km), "percent", lang);
  const rows: [string, React.ReactNode][] = [];
  if (Math.abs(total - eng.length_km) > Math.max(1, total * 0.02)) rows.push([t("builtHere", lang), formatQuantity(eng.length_km, "km", lang)]);
  rows.push([
    t("bridges", lang),
    <>
      {formatQuantity(eng.bridge_km, "km", lang)} <span className="text-faint">· {pct(eng.bridge_km)}</span>
      {eng.river_bridges > 0 && <span className="text-faint"> · {eng.river_bridges} {t("riverBridges", lang)}</span>}
    </>,
  ]);
  rows.push([t("tunnels", lang), <>{formatQuantity(eng.tunnel_km, "km", lang)} <span className="text-faint">· {pct(eng.tunnel_km)}</span></>]);
  if (eng.snow_shed_km)
    rows.push([t("snowSheds", lang), <>{formatQuantity(eng.snow_shed_km, "km", lang)} <span className="text-faint">· {pct(eng.snow_shed_km)}</span></>]);
  rows.push([
    t("construction", lang),
    <>
      {formatUsd(eng.construction_usd, lang)}
      <span className="text-faint">
        {" "}· {t("perKmCost", lang)} {formatUsd(eng.construction_usd / Math.max(eng.length_km, 0.1), lang)}
        {eng.stations ? ` · ${t("stationsIncluded", lang)} ${eng.stations}` : ""}
      </span>
    </>,
  ]);
  rows.push([t("upkeep", lang), `${formatUsd(eng.upkeep_usd_per_year, lang)}${t("perYear", lang)}`]);
  for (const [kind, key] of [["bridge", "longestBridge"], ["tunnel", "longestTunnel"], ["snow_shed", "longestSnowShed"]] as const) {
    const s = entity.structures?.[kind];
    if (s) rows.push([t(key, lang), <>{s.names[lang]} <span className="text-faint">· {formatQuantity(s.km, "km", lang)}</span></>]);
  }
  if (entity.tech && eng.max_grade_permille) rows.push([t("maxGrade", lang), formatQuantity(eng.max_grade_permille, "permille", lang)]);
  const structures = pct(eng.bridge_km + eng.tunnel_km);
  return (
    <Section title={t("engineeringTitle", lang)}>
      <div className="mb-3 flex items-center gap-3">
        <div className="flex h-2 flex-1 overflow-hidden rounded-full bg-hover">
          <span className="h-full bg-sky-500" style={{ width: `${share(eng.bridge_km, eng.length_km)}%` }} />
          <span className="h-full bg-stone-500" style={{ width: `${share(eng.tunnel_km, eng.length_km)}%` }} />
          {eng.snow_shed_km ? <span className="h-full bg-stone-300" style={{ width: `${share(eng.snow_shed_km, eng.length_km)}%` }} /> : null}
        </div>
        <span className="text-[12px] text-muted tabular-nums">
          {lang === "zh" ? "桥隧比" : "Structures"} <span className="font-semibold text-ink">{structures}</span>
        </span>
      </div>
      {entity.straight && <p className="mb-2 text-[12.5px] font-medium text-accent">{t("straightLine", lang)}</p>}
      <Rows rows={rows} />
    </Section>
  );
}

function TechSection({ entity, lang }: { entity: CardOf<"route">; lang: Lang }) {
  const tech = entity.tech;
  if (!tech) return null;
  const rows: [string, string][] = [];
  if (tech.operating_speed_kmh) rows.push([t("operatingSpeed", lang), formatQuantity(tech.operating_speed_kmh, "kmh", lang)]);
  if (tech.design_speed_kmh) rows.push([t("designSpeed", lang), formatQuantity(tech.design_speed_kmh, "kmh", lang)]);
  if (tech.gauge_mm) rows.push([t("gauge", lang), `${formatQuantity(tech.gauge_mm, "mm", lang)}${tech.gauge_mm === 1435 ? ` · ${t("standardGauge", lang)}` : ""}`]);
  if (tech.electrification) rows.push([t("power", lang), `${tech.electrification} · ${t("overhead", lang)}`]);
  if (tech.power) rows.push([t("power", lang), `${tech.power.voltage} · ${t(tech.power.supply === "overhead" ? "overhead" : "thirdRail", lang)}`]);
  if (tech.tube) rows.push([t("tube", lang), tech.tube[lang]]);
  if (tech.levitation) rows.push([t("levitation", lang), tech.levitation[lang]]);
  if (tech.propulsion) rows.push([t("propulsion", lang), tech.propulsion[lang]]);
  if (tech.formation) {
    const f = tech.formation;
    rows.push([
      t("formation", lang),
      lang === "zh"
        ? `${f.cars} 辆${f.type ? ` ${f.type} 型车` : ""}${f.coupled ? `，可重联 ${f.coupled} 辆` : ""}`
        : `${f.cars} cars${f.type ? `, Type ${f.type}` : ""}${f.coupled ? `, ${f.coupled} coupled` : ""}`,
    ]);
  }
  if (tech.signalling) rows.push([t("signalling", lang), tech.signalling]);
  if (tech.tracks) rows.push([t("tracks", lang), lang === "zh" ? (tech.tracks === 2 ? "双线" : `${tech.tracks} 线`) : tech.tracks === 2 ? "Double track" : `${tech.tracks} tracks`]);
  if (tech.min_curve_radius_m) rows.push([t("minCurve", lang), formatQuantity(tech.min_curve_radius_m, "m", lang)]);
  if (tech.axle_load_t) rows.push([t("axleLoad", lang), formatQuantity(tech.axle_load_t, "t", lang)]);
  if (tech.train?.net_t && tech.train.wagons) {
    const { names, net_t, wagons } = tech.train;
    rows.push([
      t("trainModel", lang),
      lang === "zh"
        ? `${names.zh} · ${wagons} 节${tech.tube ? "货运舱" : "车皮"}，每列净载 ${formatQuantity(net_t, "t", lang)}`
        : `${names.en} · ${wagons} ${tech.tube ? "capsules" : "wagons"}, ${formatQuantity(net_t, "t", lang)} net a train`,
    ]);
  }
  if (tech.train?.seats && tech.formation) {
    const { names, seats } = tech.train;
    const f = tech.formation;
    const coupled = f.coupled ? Math.round((seats * f.coupled) / f.cars) : 0;
    rows.push([
      t("trainModel", lang),
      lang === "zh"
        ? `${names.zh} · ${f.cars} 辆 ${formatNumber(seats, lang)} 座${coupled ? `，重联 ${formatNumber(coupled, lang)} 座` : ""}`
        : `${names.en} · ${formatNumber(seats, lang)} seats in ${f.cars} cars${coupled ? `, ${formatNumber(coupled, lang)} coupled` : ""}`,
    ]);
  }
  return (
    <Section title={t("techTitle", lang)}>
      <Rows rows={rows} />
    </Section>
  );
}

const span = ([lo, hi]: [number, number], f: (v: number) => string) => (lo === hi ? f(lo) : `${f(lo)}–${f(hi)}`);

function RoadSection({ entity, lang }: { entity: CardOf<"route">; lang: Lang }) {
  const road = entity.road;
  if (!road) return null;
  const [lo, hi] = road.lanes;
  const xs = road.cross_section;
  const rows: [string, React.ReactNode][] = [
    [
      t("lanes", lang),
      <>
        {lang === "zh" ? `双向 ${lo * 2} 车道 + ${t("emergencyLane", lang)}` : `${lo} each way + ${t("emergencyLane", lang)}`}
        {hi > lo && <span className="text-faint"> · {t("busiest", lang)} {lang === "zh" ? `双向 ${hi * 2} 车道` : `${hi} each way`}</span>}
      </>,
    ],
    ...(entity.speed?.limits.length ? [[t("speedLimit", lang), speedText(entity.speed, lang)] as [string, string]] : []),
    [
      t("crossSection", lang),
      `${t("laneWidth", lang)} ${formatQuantity(xs.lane_m, "m", lang)} · ${t("emergencyLane", lang)} ${formatQuantity(xs.shoulder_m, "m", lang)} · ${t("median", lang)} ${formatQuantity(xs.median_m, "m", lang)}`,
    ],
    [t("roadbedWidth", lang), formatQuantityRange(road.width_m[0], road.width_m[1], "m", lang)],
    [t("driveTime", lang), formatDuration(road.drive_min, lang)],
    [t("dailyTraffic", lang), `${span(road.aadt, (v) => formatPopulation(v, lang))} ${t("vehiclesPerDay", lang)}`],
  ];
  if (road.operator) rows.push([t("roadOperator", lang), road.operator[lang]]);
  return (
    <Section title={t("roadTitle", lang)}>
      <Rows rows={rows} />
    </Section>
  );
}

function ServiceSection({ entity, lang }: { entity: CardOf<"route">; lang: Lang }) {
  const s = entity.service;
  if (!s) return null;
  // a service is one of three kinds (schema/types.json RailService), each with all of its own figures
  const rows: [string, React.ReactNode][] = "freight_t_per_year" in s
    ? [
        [t("runTime", lang), formatDuration(s.fastest_min, lang)],
        [t("loadedTrains", lang), lang === "zh" ? `每天 ${s.loaded_trains_per_day} 列` : `${s.loaded_trains_per_day} a day`],
        [t("freightVolume", lang), `${formatPopulation(s.freight_t_per_year, lang)} ${unitName("t", lang)}`],
      ]
    : [
        [t("fastestRun", lang), <>{formatDuration(s.fastest_min, lang)} <span className="text-faint">· {t("nonStop", lang)}</span></>],
        "trains_per_day" in s
          ? [t("timetable", lang), lang === "zh" ? `每天 ${s.trains_per_day} 班` : `${s.trains_per_day} trains a day`]
          : [t("peakHeadway", lang), lang === "zh" ? `每 ${s.peak_headway_min} 分钟一班` : `every ${s.peak_headway_min} min`],
        [t("ridership", lang), lang === "zh" ? `${formatPopulation(s.ridership_per_year, lang)}人次` : formatPopulation(s.ridership_per_year, lang)],
      ];
  rows.push([t("railOperator", lang), s.operator[lang]]);
  return (
    <Section title={t("serviceTitle", lang)}>
      <Rows rows={rows} />
    </Section>
  );
}

function MilitarySection({ entity, lang }: { entity: CardOf<"place">; lang: Lang }) {
  const m = entity.military;
  if (!m) return null;
  const rows: [string, React.ReactNode][] = [
    [t("unit", lang), m.unit[lang]],
    [t("branch", lang), m.branch[lang]],
    [t("equipment", lang), m.equipment[lang]],
    [t("personnel", lang), lang === "zh" ? `约 ${formatPopulation(m.personnel, lang)}人` : `about ${formatPopulation(m.personnel, lang)}`],
    [t("publicAccess", lang), m.access[lang]],
  ];
  return (
    <Section title={t("militaryTitle", lang)}>
      <Rows rows={rows} />
    </Section>
  );
}

function EconomySection({ entity, reference, lang, accent }: { entity: Land; reference: Reference | null; lang: Lang; accent: string }) {
  const ec = entity.economy;
  if (!ec) return entity.kind === "division" ? <NotApplicable entity={entity} field="economy" title={t("economyTitle", lang)} lang={lang} /> : null;
  const s = ec.sectors;
  return (
    <Section title={t("economyTitle", lang)}>
      <Rows
        rows={[
          [t("gdp", lang), formatUsd(ec.gdp_usd, lang)],
          [t("gdpPerCapita", lang), formatUsd(ec.gdp_per_capita_usd, lang)],
          ...(ec.median_income_usd ? [[t("medianIncome", lang), formatUsd(ec.median_income_usd, lang)] as [string, string]] : []),
        ]}
      />
      <IndicatorRows entity={entity} keys={["gini", "unemployment", "inflation"]} reference={reference} accent={accent} lang={lang} className="mt-3.5" />
      <Sub label={t("sectorMix", lang)}>
        <ShareBar
          accent={accent}
          parts={[
            { label: t("primarySector", lang), value: s.primary },
            { label: t("secondarySector", lang), value: s.secondary },
            { label: t("tertiarySector", lang), value: s.tertiary },
          ]}
        />
      </Sub>
      {ec.industries.length > 0 && (
        <Sub label={t("leadingIndustries", lang)}>
          <ul className="flex flex-wrap gap-1.5">
            {ec.industries.map((ind) => (
              <li
                key={ind.en}
                className="rounded-full border px-2.5 py-0.5 text-[12px] text-ink"
                style={{ background: `color-mix(in srgb, ${accent} 7%, transparent)`, borderColor: `color-mix(in srgb, ${accent} 22%, transparent)` }}
              >
                {ind[lang]}
              </li>
            ))}
          </ul>
        </Sub>
      )}
    </Section>
  );
}

function PeopleSection({ entity, reference, lang, accent }: { entity: Land; reference: Reference | null; lang: Lang; accent: string }) {
  const dm = entity.demographics;
  if (!dm) return entity.kind === "division" ? <NotApplicable entity={entity} field="demographics" title={t("peopleTitle", lang)} lang={lang} /> : null;
  const [young, working, old] = dm.age;
  const langs = NAME_LANGS.filter((l) => dm.languages[l] !== undefined)
    .map((l) => ({ label: NAME_LANG[l][lang], value: dm.languages[l]! }))
    .sort((a, b) => b.value - a.value);
  const eth = dm.ethnicity;
  const origins = eth
    ? ETHNIC_GROUPS.filter((g) => eth[g] !== undefined).map((g) => ({ label: t(`eth_${g}` as StringKey, lang), value: eth[g]! }))
    : [];
  return (
    <Section title={t("peopleTitle", lang)}>
      <IndicatorRows entity={entity} keys={["life_expectancy", "literacy", "hdi"]} reference={reference} accent={accent} lang={lang} />
      <Sub label={t("ageStructure", lang)}>
        <ShareBar
          accent={accent}
          parts={[
            { label: t("ageYoung", lang), value: young },
            { label: t("ageWorking", lang), value: working },
            { label: t("ageOld", lang), value: old },
          ]}
        />
      </Sub>
      <Sub label={t("firstLanguage", lang)}>
        <ShareRows rows={langs} accent={accent} />
      </Sub>
      {origins.length > 0 && (
        <Sub label={t("ethnicOrigin", lang)}>
          <ShareRows rows={origins} accent={accent} />
        </Sub>
      )}
    </Section>
  );
}

/** A territory's climate overview, or a district's or city's monthly normals as a climograph. */
function ClimateSection({ data, entity, lang }: { data: AtlasData; entity: Land; lang: Lang }) {
  const select = useAtlas((s) => s.select);
  const c = entity.kind === "division" ? entity.climate : undefined;
  if (!c) {
    if (!entity.climate_notes) return null;
    return (
      <Section title={t("climateTitle", lang)}>
        <Paragraphs text={entity.climate_notes[lang]} className="text-[13px] leading-relaxed text-ink" />
      </Section>
    );
  }
  const deg = (v: number) => formatQuantity(v, "celsius", lang);
  const days = (n: number) => formatQuantity(n, "days", lang);
  const at = c.at ? data.entities[c.at] : undefined;
  const rows: [string, ReactNode][] = [
    [
      t("climateType", lang),
      <>
        <span className="font-mono text-[12.5px] font-semibold">{c.type}</span> <span className="text-muted">· {climateName(c.type, lang)}</span>
      </>,
    ],
    [t("meanTemp", lang), deg(c.mean_c)],
    [t("annualPrecip", lang), formatQuantity(c.precip_mm, "mm", lang)],
    [t("annualSun", lang), formatQuantity(c.sun_h, "hours", lang)],
    [
      t("recordTemps", lang),
      <>
        <span style={{ color: "#f97316" }}>{deg(c.record.hi)}</span> <span className="text-faint">/</span> <span style={{ color: "#0ea5e9" }}>{deg(c.record.lo)}</span>
      </>,
    ],
    c.polar_night_days || c.midnight_sun_days
      ? [t("polarDays", lang), `${days(c.polar_night_days)} / ${days(c.midnight_sun_days)}`]
      : [
          t("dayRange", lang),
          `${formatQuantityRange(Math.min(...c.months.daylight), Math.max(...c.months.daylight), "hours", lang)}${t("monthlyMean", lang)}`,
        ],
  ];
  return (
    <Section title={t("climateTitle", lang)}>
      {entity.climate_notes && <Paragraphs text={entity.climate_notes[lang]} className="mb-4 text-[13px] leading-relaxed text-ink" />}
      <Climograph climate={c} lang={lang} />
      <div className="mt-3">
        <Rows rows={rows} />
      </div>
      {at && (
        <p className="mt-2.5 text-[12px] text-muted">
          {t("climateAt", lang)}{" "}
          <button onClick={() => select(at.id)} className="font-medium text-ink underline decoration-line underline-offset-2 hover:decoration-current">
            {displayName(at, lang)}
          </button>
          {lang === "zh" ? "" : "."}
        </p>
      )}
    </Section>
  );
}

/** Licence plates, always drawn whole (M274). A state's card: its rule, a sample and its special series; a division's:
 * a plate of its own, with the prefix that marks it, or the plate of the city it belongs to. */
function PlatesSection({ data, entity, lang }: { data: AtlasData; entity: Land; lang: Lang }) {
  const plates = entity.plates;
  if (!plates) {
    if (entity.kind !== "division" || !entity.plate_sample) return null;
    const above = entity.plate ? undefined : nearestAbove(data, entity, (e) => e.kind === "division" && !!e.plate);
    const from = isA(above, "division") ? above : undefined;
    return (
      <Section title={t("plates", lang)}>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
          <LicencePlate data={data} entity={entity} text={entity.plate_sample} />
          <span className="text-[12px] text-muted">
            {t(from ? "plateFrom" : "platePrefix", lang)}{" "}
            {from ? <EntityLink data={data} id={from.id} lang={lang} /> : null}
            <span className="font-mono font-semibold text-ink"> {(from ?? entity).plate}</span>
          </span>
        </div>
      </Section>
    );
  }
  const own = Object.keys(plates.styles ?? {}).map((id) => data.entities[id]).filter((e): e is CardOf<"division"> => isA(e, "division") && !!e.plate_sample);
  return (
    <Section title={t("plates", lang)}>
      {plates.sample && (
        <div className="mb-2.5">
          <LicencePlate data={data} entity={entity} text={plates.sample} size={23} />
        </div>
      )}
      <p className="text-[13px] font-medium text-ink">{plates.rule[lang]}</p>
      <Paragraphs text={plates.notes[lang]} className="mt-2 text-[13px] leading-relaxed text-muted" />
      {own.length > 0 && (
        <ul className="mt-3 flex flex-wrap items-end gap-x-4 gap-y-2.5">
          {own.map((e) => (
            <li key={e.id} className="flex flex-col items-start gap-1">
              <LicencePlate data={data} entity={e} text={e.plate_sample!} size={17} />
              <EntityLink data={data} id={e.id} lang={lang} className="text-[12px] text-muted" />
            </li>
          ))}
        </ul>
      )}
      {plates.series?.length ? (
        <>
          <h4 className="mt-3 mb-1.5 text-[11px] font-semibold text-faint">{t("plateSeries", lang)}</h4>
          <ul className="flex flex-wrap items-end gap-x-4 gap-y-2.5">
            {plates.series.map((s) => (
              <li key={s.names.en} className="flex flex-col items-start gap-1">
                <LicencePlate data={data} entity={data.entities[s.in ?? ""] ?? entity} text={s.sample} style={s.style} size={17} />
                <span className="text-[12px] text-muted">{s.names[lang]}</span>
              </li>
            ))}
          </ul>
        </>
      ) : null}
    </Section>
  );
}

/** What a city is the capital of, in words: its state's (even where it lies in a province), or its first-level
 * unit's, called as that kind of unit calls its capital (领地首府, 州首府, 首府: unitWords). */
function capitalKind(data: AtlasData, city: Entity, lang: Lang): string {
  if (ancestorsOf(data, city).some((a) => isA(a, "division", "country") && a.capital === city.id)) return t("nationCapital", lang);
  const above = ownParent(data, city);
  return isA(above, "division", "country") ? t("nationCapital", lang) : unitWords(above, "capital", lang);
}

function codes(e: Entity, lang: Lang) {
  const c = e.kind === "division" ? e.codes : undefined;
  const out: [string, string][] = [];
  if (c?.alpha3) out.push([t("alphaCode", lang), c.alpha3]);
  if (c?.numeric) out.push([t("numericCode", lang), c.numeric]);
  if (c?.zone) out.push([t("zoneCode", lang), c.zone]);
  if (c?.admin) out.push([t("adminCode", lang), c.admin]);
  if (c?.city) out.push([t("cityCode", lang), c.city]);
  if ((e.kind === "division" || e.kind === "bloc") && e.plates?.intl) out.push([t("intlVehicleCode", lang), e.plates.intl]);
  if (c?.iso3166_1) out.push(["ISO 3166-1", `${c.iso3166_1.alpha2} · ${c.iso3166_1.alpha3} · ${c.iso3166_1.numeric}`]);
  if (e.kind === "route" && e.ref) out.push([lang === "zh" ? "路线编号" : "Route number", e.ref]);
  return out;
}

/** What a card lists under it: a division its divisions, a route what it runs through (a railway its stations), a
 * station the lines that serve it. */
function ChildList({ data, entity, lang }: { data: AtlasData; entity: CardOf<"division"> | CardOf<"route"> | CardOf<"place">; lang: Lang }) {
  const select = useAtlas((s) => s.select);
  const isLine = entity.kind === "route" && (entity.network === "intercity_rail" || entity.network === "freight_rail" || entity.network === "metro");
  const isStation = isA(entity, "place", "station");
  const ids = entity.kind === "route" ? entity.via : entity.kind === "division" ? entity.children : isStation ? (entity.lines ?? []) : [];
  const kids = ids.map((id) => data.entities[id]).filter((k): k is Entity => !!k && !!extentOf(k));
  if (!kids.length) return null;
  const people = (k: Entity) => ("population" in k ? k.population : undefined);
  const max = Math.max(...kids.map(people).filter((n): n is number => n !== undefined), 1);
  const lineColor = accentColor(data, entity);
  const title = isLine
    ? `${t("stations", lang)} · ${kids.length}`
    : isStation
      ? t("servedBy", lang)
      : entity.kind === "route"
        ? t("passesThrough", lang)
        : `${t("subdivisions", lang)} · ${kids.length}`;
  return (
    <Section title={title}>
      <ul className={clsx("-mx-2", isLine ? "relative" : "space-y-0.5")}>
        {isLine && <span className="absolute top-3 bottom-3 left-[11px] w-[3px] rounded-full opacity-70" style={{ background: lineColor }} />}
        {kids.map((k) => {
          const accent = accentColor(data, k);
          const population = people(k);
          const others = isLine && k.kind === "place" ? (k.lines ?? []).filter((l) => l !== entity.id).map((l) => data.entities[l]).filter(Boolean) : [];
          return (
            <li key={k.id} className="relative">
              <button onClick={() => select(k.id)} className="group w-full rounded-lg px-2 py-1.5 text-left hover:bg-hover">
                <div className="flex items-center gap-2">
                  {isLine ? (
                    <span className="relative size-[9px] shrink-0 rounded-full border-2 bg-panel-solid" style={{ borderColor: others.length ? "var(--ui-ink)" : lineColor }} />
                  ) : (
                    <FlagOrDot entity={k} size={22} className="-my-0.5 shrink-0 transition-transform group-hover:scale-110" tint={accent} />
                  )}
                  <span className="min-w-0 flex-1 break-words text-[13px] leading-snug text-ink">{displayName(k, lang)}</span>
                  {others.map((o) => (
                    <span key={o.id} title={displayName(o, lang)} className="h-1.5 w-3 shrink-0 rounded-full" style={{ background: accentColor(data, o) }} />
                  ))}
                  {population ? <span className="text-[12px] text-muted tabular-nums">{formatPopulation(population, lang)}</span> : null}
                </div>
                {entity.kind !== "route" && population ? (
                  <div className={clsx("mt-1 h-1 overflow-hidden rounded-full bg-hover", hasFlag(k) ? "ml-[30px]" : "ml-4")}>
                    <div className="h-full rounded-full opacity-80" style={{ width: `${(100 * population) / max}%`, background: accent }} />
                  </div>
                ) : null}
              </button>
            </li>
          );
        })}
      </ul>
    </Section>
  );
}

/** Where the entity belongs, outermost first (M246): a division, place, route or natural feature in the divisions
 * above it; a person, order, force, party or organisation in its state, under the kind of thing it is there. */
function PartOfSection({ data, entity, lang }: { data: AtlasData; entity: Entity; lang: Lang }) {
  const under = (state: string | undefined, kind: StringKey, ...below: string[]) => (state && data.entities[state] ? [state, { label: t(kind, lang) }, ...below] : []);
  const state = stateOf(data, entity)?.id;
  if (entity.kind === "person") return <PartOf data={data} lang={lang} chain={under(state, "pathPeople")} />;
  // an order under who awards it: a state, a province, a union of states
  if (entity.kind === "order") return <PartOf data={data} lang={lang} chain={under(issuerOf(data, entity)?.id, "pathOrders")} />;
  if (entity.kind === "party") return <PartOf data={data} lang={lang} chain={under(state, "pathParties")} />;
  if (entity.kind === "organization") return <PartOf data={data} lang={lang} chain={under(state, "pathOrgs")} />;
  if (entity.kind === "force") {
    // state › armed forces › the forces above it
    const above: string[] = [];
    for (let p = entity.force.parent; p && data.entities[p] && !above.includes(p); ) {
      above.unshift(p);
      const up = data.entities[p];
      p = up.kind === "force" ? up.force.parent : null;
    }
    return <PartOf data={data} lang={lang} chain={under(state, "pathForces", ...above)} />;
  }
  // what it lies under, outermost first; then, for a road or range that crosses several states, those
  const across = spansOf(data, entity);
  return <PartOf data={data} lang={lang} chain={[...lineage(data, entity).slice(0, -1).map((e) => e.id), ...(across.length ? [{ label: acrossLabel(across, lang) }] : [])]} mapped />;
}

/** The flag, its proportions and tinctures and what they stand for; the flag opens full size. */
function FlagSection({ entity, lang }: { entity: Land | CardOf<"party"> | CardOf<"organization">; lang: Lang }) {
  const [open, setOpen] = useState(false);
  if (!hasFlag(entity)) return null;
  const motto = entity.kind === "division" || entity.kind === "bloc" ? entity.motto : undefined;
  return (
    <Section title={t(motto ? "symbols" : "flag", lang)}>
      {motto && (
        <p className="mb-3 text-[13px] text-muted">
          {t("motto", lang)} · <span className="italic text-ink">{motto[lang]}</span>
        </p>
      )}
      <button onClick={() => setOpen(true)} className="group relative block w-full transition-transform duration-200 hover:scale-[1.01]" aria-label={t("enlarge", lang)}>
        <Flag entity={entity} size={360} className="h-auto w-full drop-shadow-[0_6px_16px_rgba(0,0,0,0.22)]" />
        <Maximize2 className="absolute right-3 bottom-3 size-4 text-white opacity-0 drop-shadow transition-opacity group-hover:opacity-90" />
      </button>
      {entity.flag_notes && <Paragraphs text={entity.flag_notes[lang]} className="mt-3.5 text-[13px] leading-relaxed text-ink" />}
      <FlagLightbox entity={entity} lang={lang} open={open} onClose={() => setOpen(false)} />
    </Section>
  );
}

/** A slim bar pinned to the top of the card once its header has scrolled away: the name, back and close. */
function StickyBar({ entity, lang, head }: { entity: Entity; lang: Lang; head: RefObject<HTMLDivElement | null> }) {
  const select = useAtlas((s) => s.select);
  const back = useAtlas((s) => s.back.length > 0);
  const goBack = useAtlas((s) => s.goBack);
  const bar = useRef<HTMLDivElement>(null);
  const [shown, setShown] = useState(false);
  useEffect(() => {
    const scroller = scrollerOf(bar.current);
    if (!scroller) return;
    const update = () => setShown(scroller.scrollTop > (head.current?.offsetHeight ?? 120) - 12);
    update();
    scroller.addEventListener("scroll", update, { passive: true });
    return () => scroller.removeEventListener("scroll", update);
  }, [head]);
  const mobile = useMobile();
  const button = "grid size-8 shrink-0 place-items-center rounded-full text-muted hover:bg-hover hover:text-ink";
  return (
    <div ref={bar} className="sticky top-0 z-20 h-0">
      <div
        aria-hidden={!shown}
        className={clsx(
          "absolute inset-x-0 top-0 flex items-center gap-1 border-b border-line bg-panel-solid px-2 py-1.5 transition-[opacity,translate] duration-200",
          !mobile && "rounded-t-3xl",
          shown ? "opacity-100" : "pointer-events-none -translate-y-1 opacity-0",
        )}
      >
        {back && (
          <button onClick={goBack} className={button} aria-label={t("back", lang)} tabIndex={shown ? 0 : -1}>
            <ChevronLeft className="size-4" />
          </button>
        )}
        <span className={clsx("min-w-0 flex-1 text-[14px] leading-tight font-semibold text-ink", !back && "pl-3")}>{displayName(entity, lang)}</span>
        <button onClick={() => select(null)} className={button} aria-label={t("close", lang)} tabIndex={shown ? 0 : -1}>
          <X className="size-4" />
        </button>
      </div>
    </div>
  );
}

function CardBody({ data, entity, lang }: { data: AtlasData; entity: Entity; lang: Lang }) {
  const head = useRef<HTMLDivElement>(null);
  const theme = useAtlas((s) => s.theme);
  const select = useAtlas((s) => s.select);
  const setRoute = useAtlas((s) => s.setRoute);
  const routable = data.graph.places[entity.id] !== undefined;
  const accent = accentColor(data, entity);
  // over the name: what kind of thing the card is; for a person their post, and for one who holds and held none
  // the kind again (DECISIONS M311: such a card is headed 人物; there is no post to show, which is not a gap)
  const over = headLine(data, entity, lang);
  const flown = fliesFlagOf(data, entity);
  // the accent where it is drawn small and has to be seen: a white ribbon's on a white card is not
  const mark = accentMark(accent, theme);
  const items = stats(entity, lang, data);
  const codeRows = codes(entity, lang);
  // both look through every entity: once per card, not on every render
  const reference = useMemo(
    () => ((entity.kind === "division" || entity.kind === "bloc") && (entity.economy || entity.demographics) ? indicatorReference(data, entity, lang) : null),
    [data, entity, lang],
  );
  const zoneForceIds = useMemo(() => (entity.kind === "division" ? zoneForces(data, entity) : []), [data, entity]);
  // an order and a conflict are named in the two languages of the site alone
  const written: Names = entity.names;
  const names = NAME_LANGS.filter((l) => written[l]);

  const parent = parentOf(data, entity);
  const city = isA(entity, "division", "borough") ? parent : undefined;
  const isCapital = !!parent && (parent.kind === "division" || parent.kind === "bloc") && parent.capital === entity.id;
  const wonder = "wonder" in entity ? entity.wonder : undefined;
  const back = useAtlas((s) => s.back.at(-1));
  const goBack = useAtlas((s) => s.goBack);
  const backTo = back?.list ? t(back.list.query ? "backToResults" : "backToExplore", lang) : back?.id && data.entities[back.id] ? displayName(data.entities[back.id], lang) : null;

  // streets, city roads and stations have no hand-written text: one sentence from their data instead (M137)
  const background = entity.kind === "route" ? entity.background : undefined;
  const summary = entity.notes || background || (entity.kind !== "route" && entity.kind !== "place") ? null : relationSummary(data, entity, lang);
  const about = (entity.notes || background || summary) && (
    <Section title={t("about", lang)}>
      {entity.notes && <Paragraphs text={entity.notes[lang]} className="text-[13.5px] leading-relaxed text-ink" />}
      {summary && <Paragraphs text={summary} className="text-[13.5px] leading-relaxed text-ink" />}
      {background && (
        <>
          <h4 className="mt-3 mb-1 text-[11px] font-semibold text-faint">{t("background", lang)}</h4>
          <Paragraphs text={background[lang]} className="text-[13px] leading-relaxed text-muted" />
        </>
      )}
    </Section>
  );
  // a state's card block (a division's, a union of states'), which the sections of a state's card are drawn from
  const land = entity.kind === "division" || entity.kind === "bloc" ? entity : undefined;
  const plated = !!land && !!(land.plates || (land.kind === "division" && land.plate_sample));
  const codeSection = (codeRows.length > 0 || plated) && (
    <>
      {codeRows.length > 0 && (
        <Section title={t("codes", lang)}>
          <Rows rows={codeRows} ddClassName="font-mono text-[12.5px] text-ink" />
        </Section>
      )}
      {land && <PlatesSection data={data} entity={land} lang={lang} />}
    </>
  );

  return (
    <div style={{ "--card-accent": mark } as CSSProperties}>
      <StickyBar entity={entity} lang={lang} head={head} />
      <div ref={head} className={clsx("relative overflow-hidden px-5 pb-4", back ? "pt-3" : "pt-5")}>
        <div className="pointer-events-none absolute inset-x-0 top-0 h-32 opacity-[0.2]" style={{ background: `linear-gradient(180deg, ${accent}, transparent)` }} />
        {back && (
          <button
            onClick={goBack}
            className="relative -ml-2 mb-2 flex max-w-full items-start gap-0.5 rounded-2xl py-1 pr-2.5 pl-1 text-left text-[12px] leading-snug font-medium text-muted transition-colors hover:bg-hover hover:text-ink"
          >
            <ChevronLeft className="size-4 shrink-0" />
            <span className="shrink-0">{t("back", lang)}</span>
            {backTo && <span className="min-w-0 break-words text-faint">· {backTo}</span>}
          </button>
        )}
        <div className="relative flex items-start gap-3.5">
          <span className="relative flex shrink-0">
            {/* a place that flies another card's flag is headed by it; everything else by its own mark */}
            {flown ? <HeadFlag entity={flown} glow={accent} /> : <EntityMark entity={entity} size="head" />}
            {city && hasFlag(city) && (
              <button onClick={() => select(city.id)} className="absolute -right-3 -bottom-1.5 transition-transform hover:scale-110" title={displayName(city, lang)}>
                <Emblem entity={city} size={26} className="drop-shadow-[0_2px_4px_rgba(0,0,0,0.35)]" />
              </button>
            )}
          </span>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] font-medium tracking-wide text-muted uppercase">{over}</span>
              {isCapital && (
                <span className="flex items-center gap-1 rounded-full bg-amber-400/15 px-1.5 py-px text-[10.5px] font-semibold text-amber-500">
                  <Star className="size-2.5 fill-current" />
                  {capitalKind(data, entity, lang)}
                </span>
              )}
              {wonder && (
                <span className="flex items-center gap-1 rounded-full bg-violet-500/15 px-1.5 py-px text-[10.5px] font-semibold text-violet-500">
                  <Sparkles className="size-2.5" />
                  {t("wonder", lang)}
                </span>
              )}
            </div>
            <h2 className="mt-0.5 text-[22px] leading-tight font-semibold tracking-tight text-ink">{displayName(entity, lang)}</h2>
            <ul className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1" aria-label={t("names", lang)}>
              {names
                .filter((l) => l !== lang)
                .map((l) => (
                  <li key={l} className="flex min-w-0 items-baseline gap-1.5 text-[12.5px]" title={NAME_LANG[l][lang]}>
                    <span className="shrink-0 text-[10px] font-semibold tracking-wide text-faint">{NAME_LANG[l].tag[lang]}</span>
                    <span className="min-w-0 break-words text-muted">{written[l]}</span>
                  </li>
                ))}
            </ul>
            {entity.kind === "person" && entity.person.titles?.length ? (
              <ul className="mt-2 flex flex-wrap gap-1">
                {entity.person.titles.map((x) => (
                  <li key={x.zh} className="rounded-md border border-amber-400/40 bg-amber-400/10 px-1.5 py-px text-[11px] text-amber-600 dark:text-amber-400">
                    {x[lang]}
                  </li>
                ))}
              </ul>
            ) : null}
            {wonder && (
              <p className="mt-2 text-[12.5px] leading-snug text-violet-500">
                {entity.kind === "route" && entity.wonder?.structure && <span className="font-semibold">{wonderName(entity, lang)} · </span>}
                {wonder[lang]}
              </p>
            )}
          </div>
          <button onClick={() => select(null)} className="grid size-8 shrink-0 place-items-center rounded-full text-muted hover:bg-hover" aria-label={t("close", lang)}>
            <X className="size-4" />
          </button>
        </div>
      </div>

      {/* the one to three figures there are share the row; a card without any has no row */}
      {items.length > 0 && (
        <div className="grid auto-cols-fr grid-flow-col gap-2 px-5 pb-4">
          {items.map((s) => (
            <Stat key={s.label} accent={accent} {...s} />
          ))}
        </div>
      )}

      {entity.kind === "organization" && isCompany(entity) && (
        <div className="px-5 pb-3">
          <CompanyLogoPlate entity={entity} lang={lang} />
        </div>
      )}
      {/* a conflict's painting (M269) and a wonder's (M308) */}
      {pictureOf(entity) && (
        <div className="px-5 pb-3">
          <ConflictImage entity={entity} />
        </div>
      )}

      <CardTabs accent={mark} />

      {entity.kind === "person" ? (
        <PersonSections data={data} entity={entity} lang={lang} />
      ) : entity.kind === "order" ? (
        <OrderSections data={data} entity={entity} lang={lang} />
      ) : entity.kind === "force" ? (
        <ForceSections data={data} entity={entity} lang={lang} />
      ) : entity.kind === "conflict" ? (
        <ConflictSections data={data} entity={entity} lang={lang} />
      ) : entity.kind === "division" || entity.kind === "bloc" || entity.kind === "party" || entity.kind === "organization" ? (
        // every division, bloc, party and organisation comes in groups; each part is drawn for the kinds that have it
        <CardGroups
          data={data}
          entity={entity}
          lang={lang}
          accent={accent}
          shared={{
            about,
            legislature: entity.kind === "division" && <LegislatureSection data={data} entity={entity} lang={lang} />,
            council: entity.kind === "division" && <CouncilSection data={data} entity={entity} lang={lang} />,
            election: entity.kind === "division" && <ElectionSection data={data} entity={entity} lang={lang} />,
            people: land && <PeopleSection entity={land} reference={reference} lang={lang} accent={accent} />,
            economy: land && (
              <>
                <EconomySection entity={land} reference={reference} lang={lang} accent={accent} />
                {land.kind === "division" && <CompaniesOf data={data} entity={land} lang={lang} />}
              </>
            ),
            climate: land && <ClimateSection data={data} entity={land} lang={lang} />,
            children: entity.kind === "division" && <ChildList data={data} entity={entity} lang={lang} />,
            backed: entity.kind === "division" && <BackedSection data={data} entity={entity} lang={lang} />,
            flag: <FlagSection entity={entity} lang={lang} />,
            zones: zoneForceIds.length > 0 && <ForceList data={data} ids={zoneForceIds} title={t("divisionZones", lang)} lang={lang} />,
            codes: codeSection,
            parties: land && <PartiesSection data={data} entity={land} lang={lang} />,
            party: (part) => entity.kind === "party" && <PartySections data={data} entity={entity} lang={lang} part={part} />,
            organization: entity.kind === "organization" && <OrganizationSection data={data} entity={entity} lang={lang} />,
          }}
        />
      ) : (
        // a place, a route or a natural feature: one column
        <>
          {about}
          {entity.kind === "route" ? (
            <>
              {!entity.segments?.length && <ChildList data={data} entity={entity} lang={lang} />}
              <RelationsSection data={data} entity={entity} lang={lang} />
              <OperatedBy data={data} entity={entity} lang={lang} />
              {entity.segments?.length ? <RouteTimeline data={data} entity={entity} lang={lang} /> : null}
              <RoadSection entity={entity} lang={lang} />
              <ServiceSection entity={entity} lang={lang} />
              <TechSection entity={entity} lang={lang} />
              <EngineeringSection entity={entity} lang={lang} />
            </>
          ) : entity.kind === "place" ? (
            <>
              <ChildList data={data} entity={entity} lang={lang} />
              <RelationsSection data={data} entity={entity} lang={lang} />
              <OperatedBy data={data} entity={entity} lang={lang} />
              <MilitarySection entity={entity} lang={lang} />
              {entity.garrisons?.length ? <ForceList data={data} ids={entity.garrisons} title={t("placeGarrison", lang)} lang={lang} /> : null}
            </>
          ) : entity.kind === "natural" ? null : (
            // every kind of card has its sections named above: a kind the definition adds and this does not draw does not compile
            assertNever(entity)
          )}
          {codeSection}
        </>
      )}

      <PartOfSection data={data} entity={entity} lang={lang} />

      {routable && (
        <div className="flex gap-2 border-t border-line px-5 py-4">
          <button onClick={() => setRoute({ from: entity.id })} className="flex flex-1 items-center justify-center gap-1.5 rounded-full border border-line px-3 py-2 text-[12.5px] font-medium text-ink hover:bg-hover">
            <span className="size-2 rounded-full bg-emerald-500" />
            {t("routeFrom", lang)}
          </button>
          <button onClick={() => setRoute({ to: entity.id })} className="flex flex-1 items-center justify-center gap-1.5 rounded-full border border-line px-3 py-2 text-[12.5px] font-medium text-ink hover:bg-hover">
            <span className="size-2 rounded-full bg-rose-500" />
            {t("routeTo", lang)}
          </button>
        </div>
      )}
    </div>
  );
}

export function InfoCard() {
  const data = useAtlas((s) => s.data);
  const lang = useAtlas((s) => s.lang);
  const selectedId = useAtlas((s) => s.selectedId);
  const entity = selectedId && data ? data.entities[selectedId] : undefined;
  const mobile = useMobile();

  return (
    <AnimatePresence mode="wait">
      {data && entity && (mobile ? <BottomSheet key={entity.id} data={data} entity={entity} lang={lang} /> : <Card key={entity.id} data={data} entity={entity} lang={lang} />)}
    </AnimatePresence>
  );
}

function Card({ data, entity, lang }: { data: AtlasData; entity: Entity; lang: Lang }) {
  const scroll = useCardScroll<HTMLDivElement>(entity.id);
  const aside = useAtlas((s) => s.searchOpen);
  return (
    <motion.article
      initial={{ opacity: 0, y: 12, scale: 0.98 }}
      animate={aside ? { opacity: 0, y: 8, scale: 0.98 } : { opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: 8, scale: 0.98 }}
      transition={{ type: "spring", stiffness: 380, damping: 32 }}
      aria-hidden={aside || undefined}
      className={clsx("glass flex min-h-0 flex-col overflow-hidden rounded-3xl select-text", aside ? "pointer-events-none" : "pointer-events-auto")}
    >
      <ScrollArea scrollRef={scroll} innerClassName="card-text overflow-y-auto">
        <CardBody data={data} entity={entity} lang={lang} />
      </ScrollArea>
    </motion.article>
  );
}

const SHEET_FULL = 0.88;
const SHEET_HALF = 0.46;
const SHEET_SPRING = { type: "spring", stiffness: 420, damping: 40 } as const;
const viewHeight = () => window.visualViewport?.height ?? window.innerHeight;

/** Phone layout: the card is a sheet from the bottom, full height or half (map showing above). The sheet's
 * height follows the finger: half height, a swipe anywhere on it resizes it; full height, the card scrolls,
 * and pulling down once it is scrolled to the top resizes it. Let go and it settles at full, half or closed,
 * by how fast it was moving and where it is. */
function BottomSheet({ data, entity, lang }: { data: AtlasData; entity: Entity; lang: Lang }) {
  const select = useAtlas((s) => s.select);
  const full = useAtlas((s) => s.sheetFull);
  const setFull = useAtlas((s) => s.setSheetFull);
  const scroll = useCardScroll<HTMLDivElement>(entity.id);
  const aside = useAtlas((s) => s.searchOpen);
  const height = useMotionValue(viewHeight() * (full ? SHEET_FULL : SHEET_HALF));
  // `pull`: begun on the scrolled-to-top card at full height, where only a pull downwards resizes the sheet
  const gesture = useRef<{ y0: number; h0: number; y: number; t: number; v: number; moved: boolean; pull: boolean } | null>(null);
  const dragged = useRef(false);

  useEffect(() => {
    const settle = () => animate(height, viewHeight() * (full ? SHEET_FULL : SHEET_HALF), SHEET_SPRING);
    const run = settle();
    window.visualViewport?.addEventListener("resize", settle);
    return () => {
      run.stop();
      window.visualViewport?.removeEventListener("resize", settle);
    };
  }, [full, height]);

  const begin = (y: number, pull = false) => {
    gesture.current = { y0: y, h0: height.get(), y, t: performance.now(), v: 0, moved: false, pull };
  };
  const move = (y: number) => {
    const g = gesture.current;
    if (!g || (!g.moved && Math.abs(y - g.y0) < 6)) return false;
    // a pull that starts upwards is the card scrolling, whichever event (pointer or touch) sees it first
    if (g.pull && !g.moved && y < g.y0) {
      gesture.current = null;
      return false;
    }
    const now = performance.now();
    g.v = (y - g.y) / Math.max(now - g.t, 1);
    g.y = y;
    g.t = now;
    g.moved = true;
    const vh = viewHeight();
    height.set(Math.min(Math.max(g.h0 - (y - g.y0), vh * 0.18), vh * 0.94));
    return true;
  };
  const end = () => {
    const g = gesture.current;
    gesture.current = null;
    if (!g?.moved) return;
    dragged.current = true;
    const vh = viewHeight();
    const h = height.get();
    let next: "full" | "half" | "close";
    if (g.v < -0.4) next = "full";
    else if (g.v > 0.4) next = full && h > vh * SHEET_HALF * 0.8 ? "half" : "close";
    else if (h < vh * SHEET_HALF * 0.7) next = "close";
    else next = h > vh * (SHEET_HALF + SHEET_FULL) / 2 ? "full" : "half";
    if (next === "close") return select(null);
    animate(height, vh * (next === "full" ? SHEET_FULL : SHEET_HALF), SHEET_SPRING);
    setFull(next === "full");
  };

  // at full height the card scrolls; a pull down from its top resizes the sheet instead
  useEffect(() => {
    const el = scroll.current;
    if (!el || !full) return;
    const start = (e: TouchEvent) => {
      if (el.scrollTop <= 0) begin(e.touches[0].clientY, true);
    };
    const pull = (e: TouchEvent) => {
      if (move(e.touches[0].clientY)) e.preventDefault();
    };
    el.addEventListener("touchstart", start, { passive: true });
    el.addEventListener("touchmove", pull, { passive: false });
    el.addEventListener("touchend", end);
    el.addEventListener("touchcancel", end);
    return () => {
      el.removeEventListener("touchstart", start);
      el.removeEventListener("touchmove", pull);
      el.removeEventListener("touchend", end);
      el.removeEventListener("touchcancel", end);
    };
  });

  // the pointer is captured only once it has moved, so a tap still reaches the link or button under it; at
  // full height the card's content scrolls and leaves resizing to the touch listeners above
  const pointer = (whole: boolean) =>
    whole || !full
      ? {
          onPointerDown: (e: ReactPointerEvent) => begin(e.clientY),
          onPointerMove: (e: ReactPointerEvent) => {
            if (move(e.clientY) && !e.currentTarget.hasPointerCapture(e.pointerId)) e.currentTarget.setPointerCapture(e.pointerId);
          },
          onPointerUp: end,
          onPointerCancel: end,
        }
      : {}

  return (
    <motion.article
      initial={{ y: "100%" }}
      animate={{ y: aside ? "100%" : 0 }}
      exit={{ y: "100%" }}
      transition={{ type: "spring", stiffness: 340, damping: 34 }}
      aria-hidden={aside || undefined}
      style={{ height }}
      onClickCapture={(e) => {
        if (!dragged.current) return;
        dragged.current = false;
        e.stopPropagation();
        e.preventDefault();
      }}
      className="glass pointer-events-auto fixed inset-x-0 bottom-0 z-30 flex flex-col rounded-t-[28px] border-b-0 pb-[env(safe-area-inset-bottom)]"
    >
      <div
        {...pointer(true)}
        onClick={() => setFull(!full)}
        className="flex shrink-0 cursor-grab touch-none justify-center pt-3 pb-2 active:cursor-grabbing"
        role="button"
        aria-label={t(full ? "collapse" : "expand", lang)}
      >
        <span className="h-1.5 w-11 rounded-full bg-faint/50" />
      </div>
      <ScrollArea
        scrollRef={scroll}
        {...pointer(false)}
        className="flex-1"
        innerClassName={clsx("card-text flex-1 overscroll-contain", full ? "overflow-y-auto select-text" : "touch-none overflow-hidden")}
      >
        <CardBody data={data} entity={entity} lang={lang} />
      </ScrollArea>
    </motion.article>
  );
}

/** An organisation's facts (M149): its leader, where it works, its headquarters and the parties it stands with. */
function OrganizationSection({ data, entity, lang }: { data: AtlasData; entity: CardOf<"organization">; lang: Lang }) {
  const link = (id: string) => <EntityLink key={id} data={data} id={id} lang={lang} />;
  // "based in" where that is a city or province: the state itself is the card's last section
  const seat = seatOf(data, entity);
  const rows: [string, ReactNode][] = [
    ...(entity.head ? [seatRow(entity.head, lang)] : []),
    ...(seat ? [[t("orgBased", lang), link(seat.id)] as [string, ReactNode]] : []),
    ...(entity.hq ? [[t("orgHq", lang), link(entity.hq)] as [string, ReactNode]] : []),
    ...(entity.founded ? [[t("orgFounded", lang), formatDate(entity.founded, lang)] as [string, ReactNode]] : []),
    ...companyRows(data, entity, lang),
    ...(entity.parties?.length ? [[t("orgParties", lang), <span className="flex flex-wrap gap-x-2">{entity.parties.map(link)}</span>] as [string, ReactNode]] : []),
  ];
  return rows.length ? (
    <>
      <Section title={t("basicFacts", lang)}>
        <Rows rows={rows} ddClassName="text-ink" />
      </Section>
      <CompanyLists data={data} entity={entity} lang={lang} />
    </>
  ) : null;
}
