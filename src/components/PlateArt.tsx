import { useId, type CSSProperties, type ReactNode } from "react";
import { CHARGES } from "../lib/charges";
import { cityFlag } from "../lib/cityFlags";
import { FLAGS } from "../lib/flags";
import { isFlagDesign, NATION_FLAGS } from "../lib/nationFlags";
import { PLATE_MARKS } from "../lib/plateMarks";
import type { AtlasData, Entity, PlateEmblem, PlateStyle } from "../lib/types";
import { flagOf, namesOf, parentOf } from "../lib/read";

/** The drawing of a licence plate (M274). It shares the flags' art, so LicencePlate.tsx loads it apart from the app's
 * first script. Every length is in em: the plate's `fontSize` sets its size. */

const PLATE_FONT = '"DIN Alternate","Bahnschrift","DIN Condensed","Arial Narrow",sans-serif';
const HANZI_FONT = '"Kaiti SC","STKaiti","KaiTi","Songti SC",serif';
const SHIELD = "M3 2h18v10c0 5.5-4.5 8.6-9 10-4.5-1.4-9-4.5-9-10z";

/** A flag's middle (or the square `crop` gives: x, y, side), cut to a shield of arms. */
function FlagShield({ entity, data, crop, id }: { entity: Entity; data: AtlasData; crop?: [number, number, number]; id: string }) {
  // A division with no flag of its own (211 districts whose plate is their city's, of a state whose plates carry "own"
  // arms) has an empty shield, as it had before M313: whose arms belong on such a plate is not settled (ROADMAP M317).
  const flag = flagOf(entity);
  const nation = typeof flag === "string" && isFlagDesign(flag) ? NATION_FLAGS[flag] : undefined;
  const above = parentOf(data, entity);
  const parent = above && flagOf(above);
  const art =
    flag === undefined ? null
    : nation ? nation.draw(id)
    : typeof flag === "string" ? (isFlagDesign(flag) ? null : FLAGS[flag](id))
    : cityFlag(flag, id, namesOf(entity), typeof parent === "string" ? parent : undefined);
  const [w, h] = nation ? [nation.w, nation.h] : [60, 40];
  const side = Math.min(w, h);
  const [x, y, s] = crop ?? [(w - side) / 2, (h - side) / 2, side];
  return (
    <>
      <clipPath id={`${id}-shield`}>
        <path d={SHIELD} />
      </clipPath>
      <g clipPath={`url(#${id}-shield)`}>
        <svg x="1" y="1" width="22" height="22" viewBox={`${x} ${y} ${s} ${s}`} preserveAspectRatio="xMidYMid slice">
          {art}
        </svg>
      </g>
      <path d={SHIELD} fill="none" stroke="#000" strokeOpacity="0.45" strokeWidth="0.9" />
    </>
  );
}

function PlateMark({ emblem, entity, data, em }: { emblem: PlateEmblem; entity: Entity; data: AtlasData; em: number }) {
  const id = `pl${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const of = emblem.own ? entity : emblem.flag ? data.entities[emblem.flag] : undefined;
  let box = "0 0 24 24";
  let art: ReactNode = null;
  if (emblem.mark) [box, art] = ["0 0 32 32", PLATE_MARKS[emblem.mark]];
  else if (of) art = <FlagShield entity={of} data={data} crop={emblem.crop} id={id} />;
  else if (emblem.charge)
    [box, art] = [
      "0 0 48 48",
      <>
        <mask id={id} maskUnits="userSpaceOnUse" x="-6" y="-6" width="60" height="60">
          {CHARGES[emblem.charge]?.("#000")}
        </mask>
        <rect x="-6" y="-6" width="60" height="60" fill={emblem.color ?? "currentColor"} mask={`url(#${id})`} />
      </>,
    ];
  const size = `${em}em`;
  return (
    <svg
      viewBox={box}
      style={{ width: size, height: size, flex: "none", ...(emblem.tile ? { background: emblem.tile, borderRadius: "0.16em", padding: "0.06em" } : {}) }}
      aria-hidden
    >
      {art}
    </svg>
  );
}

const Dot = () => <span style={{ width: "0.13em", height: "0.13em", borderRadius: "50%", background: "currentColor", opacity: 0.85 }} />;

/** One plate: `text` is its number (KA·1 1234 AB), `entity` whose own arms or flag it may carry. */
export default function PlateArt({ text, style: s, entity, data, size }: { text: string; style: PlateStyle; entity: Entity; data: AtlasData; size: number }) {
  const border = s.border ?? s.fg;
  const emblem = (at: "left" | "mid" | "right") =>
    [s.emblem, s.emblem2].map((e, i) => (e && (e.align ?? "left") === at ? <PlateMark key={i} emblem={e} entity={entity} data={data} em={e.size ?? (e.tile ? 1.22 : 0.9)} /> : null));
  const [prefix, ...rest] = text.split(" ");
  const font = s.font === "hanzi" ? HANZI_FONT : PLATE_FONT;
  const glyphs: CSSProperties = { fontFamily: font, letterSpacing: "0.05em" };
  const groups = rest.length ? prefix.split("·") : [];
  const body = (
    <span style={{ display: "flex", alignItems: "center", gap: "0.14em", padding: "0 0.34em", flexDirection: s.upright ? "column" : "row", height: s.upright ? "auto" : "1.5em" }}>
      {emblem("left")}
      {groups.map((g, i) => (
        <span key={i} style={{ display: "contents" }}>
          {i > 0 && (s.emblem?.align === "mid" ? emblem("mid") : <Dot />)}
          <span style={glyphs}>{g}</span>
        </span>
      ))}
      {(rest.length ? rest : [prefix]).map((g, i) => (
        <span key={`s${i}`} style={{ ...glyphs, marginLeft: i || groups.length ? "0.24em" : 0, color: s.serial_color, ...(s.upright ? { writingMode: "vertical-rl", textOrientation: "upright", margin: 0 } : {}) }}>
          {g}
        </span>
      ))}
      {(s.arabic || s.side) && (
        <span style={{ fontSize: "0.42em", marginLeft: "0.6em", fontFamily: "system-ui, sans-serif", display: "flex", flexDirection: "column", alignItems: "center", gap: "0.25em" }}>
          {s.side && <span>{s.side}</span>}
          {s.arabic && <span>{rest.join("").replace(/\d/g, (d) => "٠١٢٣٤٥٦٧٨٩"[+d])}</span>}
        </span>
      )}
      {emblem("right")}
    </span>
  );
  const strip = (b: { color: string; text: string; fg?: string }) => (
    <span
      style={{ background: b.color, color: b.fg ?? "#fff", fontSize: "0.27em", letterSpacing: "0.3em", textIndent: "0.3em", textAlign: "center", padding: "0.3em 0.6em 0.34em", fontFamily: "Inter Variable, system-ui, sans-serif" }}
    >
      {b.text}
    </span>
  );
  return (
    <span
      style={{
        fontSize: size,
        display: "inline-flex",
        flexDirection: s.top || s.foot ? "column" : "row",
        alignItems: "stretch",
        borderRadius: "0.2em",
        overflow: "hidden",
        whiteSpace: "nowrap",
        lineHeight: 1,
        fontWeight: 700,
        background: s.bg,
        color: s.fg,
        boxShadow: `0 0.05em 0.14em rgba(0,0,0,.3)`,
        border: `0.055em solid ${border}`,
        padding: s.upright ? "0.2em 0" : 0,
      }}
    >
      {s.top && strip(s.top)}
      {s.band && (
        <span
          style={{ background: s.band.color, color: s.band.fg ?? "#fff", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: "0.08em", padding: "0.1em 0.14em", minWidth: "0.95em" }}
        >
          {s.band.emblem && <PlateMark emblem={s.band.emblem} entity={entity} data={data} em={s.band.emblem.size ?? 0.72} />}
          {s.band.text && <span style={{ fontSize: "0.36em", fontFamily: PLATE_FONT }}>{s.band.text}</span>}
        </span>
      )}
      {body}
      {s.foot && strip(s.foot)}
    </span>
  );
}
