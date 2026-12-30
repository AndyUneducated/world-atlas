import clsx from "clsx";
import { motion } from "motion/react";
import { useMemo } from "react";
import { chainage } from "../lib/entity";
import { displayName, t } from "../lib/i18n";
import type { AtlasData, BBox, CardOf, Entity, Lang, LngLat, RouteSegment } from "../lib/types";
import { cardPadding } from "../lib/viewport";
import { useAtlas } from "../store";
import { Section } from "./CardParts";
import { FlagOrDot } from "./Emblem";
import { SpeedSign } from "./SpeedSign";
import { accentColor, formatNumber, isA, parentOf, quantity } from "../lib/read";

interface Group {
  key: string;
  city: Entity | undefined;
  rows: { seg: RouteSegment; district: Entity | undefined; key: string; end: number }[];
  km: number;
}

function groupByCity(data: AtlasData, segments: RouteSegment[]): Group[] {
  const groups: Group[] = [];
  segments.forEach((seg, i) => {
    const district = seg.division ? data.entities[seg.division] : undefined;
    // a state's cities have no districts: the segment's division is the city itself
    const city = isA(district, "division", "locality") ? district : district && parentOf(data, district);
    const last = groups[groups.length - 1];
    const row = { seg, district, key: `s${i}`, end: segments[i + 1]?.from_km ?? seg.from_km + seg.km };
    if (last && last.city?.id === city?.id) {
      last.rows.push(row);
      last.km += seg.km;
    } else {
      groups.push({ key: `g${i}`, city, rows: [row], km: seg.km });
    }
  });
  return groups;
}

const union = (boxes: BBox[]): BBox => [
  Math.min(...boxes.map((b) => b[0])),
  Math.min(...boxes.map((b) => b[1])),
  Math.max(...boxes.map((b) => b[2])),
  Math.max(...boxes.map((b) => b[3])),
];

/** Vertical, city-grouped list of the districts a route passes through, in travel order. */
export function RouteTimeline({ data, entity, lang }: { data: AtlasData; entity: CardOf<"route">; lang: Lang }) {
  const map = useAtlas((s) => s.map);
  const highlight = useAtlas((s) => s.highlight);
  const setHighlight = useAtlas((s) => s.setHighlight);
  const segments = entity.segments ?? [];
  const groups = useMemo(() => groupByCity(data, segments), [data, segments]);
  if (!segments.length) return null;

  const total = segments.reduce((s, x) => s + x.km, 0);
  const longest = Math.max(...segments.map((s) => s.km));
  const districtCount = new Set(segments.flatMap((s) => (s.division && isA(data.entities[s.division], "division", "borough") ? [s.division] : []))).size;
  const cityCount = new Set(groups.flatMap((g) => (g.city ? [g.city.id] : []))).size;

  const locate = (key: string, lines: LngLat[][], bbox: BBox) => {
    setHighlight({ key, lines });
    map?.fitBounds(bbox, {
      padding: cardPadding(20),
      maxZoom: 11,
      duration: 900,
    });
  };
  const preview = (key: string, lines: LngLat[][]) => {
    if (useAtlas.getState().highlight?.key.startsWith("pin:")) return;
    setHighlight({ key, lines });
  };
  const endPreview = () => {
    if (!useAtlas.getState().highlight?.key.startsWith("pin:")) setHighlight(null);
  };
  const active = highlight?.key.replace(/^pin:/, "");

  return (
    <Section title={t("route_segments", lang)}>
      <div className="mb-3 flex items-end justify-between gap-3">
        <p className="text-[12px] text-muted">
          {cityCount} {t("route_cities", lang)}
          {districtCount > 0 && ` · ${districtCount} ${t("route_districts", lang)}`}
        </p>
        <div className="flex items-center gap-1.5">
          {entity.ring && <span className="rounded-full bg-accent-soft px-2 py-0.5 text-[10.5px] font-semibold text-accent">{t("route_loop", lang)}</span>}
          {entity.ends_at_network && <span className="rounded-full bg-accent-soft px-2 py-0.5 text-[10.5px] font-semibold text-accent">{t("route_spur", lang)}</span>}
          <span className="text-[17px] font-semibold tracking-tight text-ink tabular-nums">
            {quantity(total, "km", lang).value}
            <span className="ml-0.5 text-[11px] font-normal text-faint">{quantity(total, "km", lang).unit}</span>
          </span>
        </div>
      </div>

      <ol className="relative -mx-2">
        {groups.map((g, gi) => {
          // a stretch over water lies in no city and takes the interface's own accent
          const color = g.city ? accentColor(data, g.city) : "var(--ui-accent)";
          const groupLines = g.rows.flatMap((r) => r.seg.lines);
          const groupBox = union(g.rows.map((r) => r.seg.bbox));
          const isLast = gi === groups.length - 1;
          return (
            <motion.li
              key={g.key}
              initial={{ opacity: 0, x: -6 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: Math.min(gi * 0.035, 0.4), duration: 0.25 }}
              className="relative"
            >
              <span
                className="absolute top-6 bottom-0 left-[19px] w-[3px] rounded-full"
                style={{ background: `linear-gradient(${color}, ${color}${isLast ? "00" : "aa"})` }}
              />
              <button
                onClick={() => locate(`pin:${g.key}`, groupLines, groupBox)}
                onMouseEnter={() => preview(g.key, groupLines)}
                onMouseLeave={endPreview}
                className={clsx("relative flex w-full items-center gap-2.5 rounded-xl px-2 py-1.5 text-left transition-colors hover:bg-hover", active === g.key && "bg-hover")}
              >
                <span className="relative grid size-[26px] shrink-0 place-items-center">
                  {g.city ? <FlagOrDot entity={g.city} size={24} dot={3} tint={color} /> : <span className="size-3 rounded-full" style={{ background: color }} />}
                </span>
                <span className="min-w-0 flex-1 break-words text-[13.5px] leading-snug font-semibold text-ink">
                  {g.city ? <CardName entity={g.city} lang={lang} /> : t("route_water", lang)}
                </span>
                <span className="text-[12px] font-medium text-muted tabular-nums">
                  {quantity(g.km, "km", lang).value} <span className="text-faint">{quantity(g.km, "km", lang).unit}</span>
                </span>
              </button>
              <ol className="pb-1.5">
                {g.rows.map(({ seg, district, key, end }) => (
                  <li key={key}>
                    <button
                      onClick={() => locate(`pin:${key}`, seg.lines, seg.bbox)}
                      onMouseEnter={() => preview(key, seg.lines)}
                      onMouseLeave={endPreview}
                      className={clsx(
                        "group relative flex w-full items-center gap-2.5 rounded-lg py-1 pr-2 pl-[36px] text-left transition-colors hover:bg-hover",
                        active === key && "bg-hover",
                      )}
                    >
                      <span
                        className={clsx(
                          "absolute left-[15.5px] size-[10px] rounded-full border-2 transition-transform duration-200 group-hover:scale-125",
                          active === key && "scale-125",
                        )}
                        style={{ borderColor: color, background: active === key ? color : "var(--ui-panel-solid)" }}
                      />
                      <span className="min-w-0 flex-1">
                        <span className="block break-words text-[13px] leading-snug text-ink">{district ? <CardName entity={district} lang={lang} /> : t("route_water", lang)}</span>
                        <span className="block font-mono text-[10.5px] text-faint">
                          {chainage(seg.from_km)} – {chainage(end)}
                          {seg.lanes && entity.road && seg.lanes > entity.road.lanes[0] && (
                            <span className="text-accent"> · {lang === "zh" ? `每向 ${seg.lanes} 车道` : `${seg.lanes} lanes each way`}</span>
                          )}
                        </span>
                      </span>
                      {seg.speed_kmh !== undefined && <SpeedSign kmh={seg.speed_kmh} size={18} lang={lang} />}
                      <span className="relative h-1 w-12 overflow-hidden rounded-full bg-hover">
                        <span className="absolute inset-y-0 left-0 rounded-full" style={{ width: `${(100 * seg.km) / longest}%`, background: color }} />
                      </span>
                      <span className="w-12 text-right text-[12px] text-muted tabular-nums">{formatNumber(seg.km, lang, 1)}</span>
                    </button>
                  </li>
                ))}
              </ol>
            </motion.li>
          );
        })}
      </ol>
    </Section>
  );
}

/** A city's or district's name on the timeline (M247): the row moves the map to that stretch; the name opens the card. */
function CardName({ entity, lang }: { entity: Entity; lang: Lang }) {
  const select = useAtlas((s) => s.select);
  return (
    <span
      role="link"
      tabIndex={0}
      title={t("openCard", lang)}
      onClick={(ev) => {
        ev.stopPropagation();
        select(entity.id);
      }}
      onKeyDown={(ev) => {
        if (ev.key !== "Enter") return;
        ev.stopPropagation();
        select(entity.id);
      }}
      className="cursor-pointer underline decoration-dotted decoration-transparent underline-offset-2 hover:decoration-current"
    >
      {displayName(entity, lang)}
    </span>
  );
}
