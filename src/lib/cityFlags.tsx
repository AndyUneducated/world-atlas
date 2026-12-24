/**
 * City flags, drawn on the same 60×40 (3:2) box as the territory flags. A flag is a layout, its tinctures and a
 * charge; it comes from the design records in world/registry/flags/*.yaml (M201), which replace an entity's own `flag`,
 * and pipeline/atlas/flagcheck.py checks them against this file and src/lib/charges.tsx. The same specs serve
 * provinces, parties and organisations. Layouts follow the families of the territories' settlement layers:
 *
 * - ensign: the territory flag in the canton and a white badge in the fly (cities a territory founded,
 *   colonial ports and forts);
 * - banner: a banner of arms, one charge on a plain or divided field (the Norse towns);
 * - horizon: sky over ice or sea with a charge on the skyline (the Arctic financial zone, parties, organisations);
 * - border: a Tavrunaq patterned band at the hoist (Tavrunaq towns in every territory);
 * - ivuran: two bands parted by a stripe, with a disc in the middle (the old kingdom's towns);
 * - sun_canton: the territory's rising sun in the canton (the new industrial cities of the south);
 * - seal: a round seal with its legend on a plain field (the oldest flags still flown);
 * - nordic, bands, hoist, diagonal, mirror: one-off designs.
 *
 * Added in M159, so that no one layout carries the flags of a whole region:
 * - quartered, saltire, greek_cross, chevron, chief, canton, pall, stripes, checky, rings, gyronny, bend, dancetty,
 *   wavy_bars, fimbriated, wide_center, sunburst, star_ring, bordure_disc: the common partitions and ordinaries;
 * - tricolour_arms, shield: a tricolour or plain field with a shield of arms (Vedra's civic flags);
 * - badge, initials, wordmark, swoosh, split_disc, arc: logo flags for parties and organisations, some with
 *   their initials (`text`).
 *
 * Added in M200, after the families of real flags (docs/flags-research.md):
 * - soviet_stripe (communist provinces), lozenge, pale (1:2:1 upright), spanish_fess (1:2:1 across), bicolour_arms
 *   (a Land's colours and arms), paly, lozengy, bend_sinister, per_saltire, triangle_stars, canton_stars, cross_canton
 *   (an old town's arms in the canton of its territory's cross), base_wave, chief_stars, offset_disc, serrated_hoist,
 *   quarterly_cross.
 *
 * Added after M201: aurora (the Arctic territory flag's night sky, pole star and aurora, the town's device in the lower
 * fly, ringed for towns founded before 1900), for the six cities the territory governs directly.
 */
import type { ReactNode } from "react";
import { CHARGES } from "./charges";
import { FLAGS, star } from "./flags";
import { NATION_FLAGS } from "./nationFlags";
import type { CityFlagSpec, Entity } from "./types";

const W = 60;
const H = 40;

export const FLAG_LAYOUTS = [
  "ensign",
  "banner",
  "horizon",
  "border",
  "ivuran",
  "sun_canton",
  "seal",
  "nordic",
  "bands",
  "hoist",
  "diagonal",
  "mirror",
  "quartered",
  "saltire",
  "greek_cross",
  "chevron",
  "chief",
  "canton",
  "pall",
  "stripes",
  "checky",
  "rings",
  "tricolour_arms",
  "shield",
  "wide_center",
  "dancetty",
  "wavy_bars",
  "star_ring",
  "sunburst",
  "gyronny",
  "fimbriated",
  "bend",
  "bordure_disc",
  "badge",
  "initials",
  "wordmark",
  "swoosh",
  "split_disc",
  "arc",
  "aurora",
  "soviet_stripe",
  "lozenge",
  "pale",
  "spanish_fess",
  "bicolour_arms",
  "paly",
  "lozengy",
  "bend_sinister",
  "per_saltire",
  "triangle_stars",
  "canton_stars",
  "cross_canton",
  "base_wave",
  "chief_stars",
  "offset_disc",
  "serrated_hoist",
  "quarterly_cross",
] as const;

interface Ctx {
  id: string;
  spec: CityFlagSpec;
  /** The territory's own flag, for the canton of an ensign. */
  territory?: (id: string) => ReactNode;
  names: Entity["names"];
}

function waves(y: number, n: number, a: number, x0 = 0, x1 = W) {
  const half = (x1 - x0) / n / 2;
  let d = `M${x0} ${y}`;
  for (let i = 0; i < n * 2; i++)
    d += `q${half / 2} ${i % 2 ? a : -a} ${half} 0`;
  return d;
}

/**
 * A charge painted in one tincture through a mask, so its cut-outs show the field beneath. An outline
 * is the charge's solid silhouette, a little larger, under it.
 */
function Charge({
  id,
  name,
  color,
  x,
  y,
  size,
  outline,
}: {
  id: string;
  name?: string;
  color: string;
  x: number;
  y: number;
  size: number;
  outline?: string;
}) {
  const draw = name ? CHARGES[name] : undefined;
  if (!draw) return null;
  const key = `${id}-${name}-${Math.round(x * 10)}-${Math.round(y * 10)}`;
  const box = (s: number) => ({
    x: x - s * 0.6,
    y: y - s * 0.6,
    width: s * 1.2,
    height: s * 1.2,
  });
  const layer = (s: number, fill: string, k: string, solid: boolean) => (
    <>
      <mask id={k} maskUnits="userSpaceOnUse" {...box(s)}>
        <g transform={`translate(${x - s / 2} ${y - s / 2}) scale(${s / 48})`}>
          {draw(solid ? "#fff" : "#000")}
        </g>
      </mask>
      <rect {...box(s)} fill={fill} mask={`url(#${k})`} />
    </>
  );
  return (
    <>
      {outline && layer(size * 1.16, outline, `${key}-o`, true)}
      {layer(size, color, key, false)}
    </>
  );
}

const charge = (
  c: Ctx,
  x: number,
  y: number,
  size: number,
  color = c.spec.charge_color ?? "#fff",
) => (
  <Charge
    id={c.id}
    name={c.spec.charge}
    color={color}
    x={x}
    y={y}
    size={size}
    outline={c.spec.outline}
  />
);

function ensign(c: Ctx) {
  const [field, badge = "#fff"] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <svg width={W / 2} height={H / 2} viewBox={`0 0 ${W} ${H}`}>
        {c.territory ? (
          c.territory(`${c.id}-t`)
        ) : (
          <rect width={W} height={H} fill="#fff" />
        )}
      </svg>
      <circle cx="45" cy="20" r="9" fill={badge} />
      {charge(c, 45, 20, 13)}
    </>
  );
}

function banner(c: Ctx) {
  const [field, second] = c.spec.colors;
  const d = c.spec.division;
  return (
    <>
      <rect width={W} height={H} fill={d === "bordure" ? second : field} />
      {d === "bordure" && (
        <rect x="3.2" y="3.2" width={W - 6.4} height={H - 6.4} fill={field} />
      )}
      {d === "pile" && <path d={`M4 ${H}L30 7L56 ${H}Z`} fill={second} />}
      {d === "wavy" && (
        <path d={waves(21.5, 4, 2.6) + `V${H}H0Z`} fill={second} />
      )}
      {c.spec.charge && charge(c, 30, 20, d === "bordure" ? 24 : 27)}
    </>
  );
}

function nordic(c: Ctx) {
  const [field, cross, inner] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <rect x="17" width="8" height={H} fill={cross} />
      <rect y="16" width={W} height="8" fill={cross} />
      {inner && (
        <>
          <rect x="19.2" width="3.6" height={H} fill={inner} />
          <rect y="18.2" width={W} height="3.6" fill={inner} />
        </>
      )}
      {c.spec.charge && charge(c, 8.5, 8, 10)}
    </>
  );
}

function bands(c: Ctx) {
  const colors = c.spec.colors;
  const ratio = c.spec.ratio ?? colors.map(() => 1);
  const total = ratio.reduce((a, b) => a + b, 0);
  const v = c.spec.vertical;
  let at = 0;
  const parts = colors.map((col, i) => {
    const from = (at / total) * (v ? W : H);
    at += ratio[i];
    const to = (at / total) * (v ? W : H);
    return v ? (
      <rect key={i} x={from} width={to - from} height={H} fill={col} />
    ) : (
      <rect key={i} y={from} width={W} height={to - from} fill={col} />
    );
  });
  // the charge sits in the middle of the band it names (default: the middle of the flag)
  const i = c.spec.charge_band;
  const mid =
    i === undefined
      ? (v ? W : H) / 2
      : ((ratio.slice(0, i).reduce((a, b) => a + b, 0) + ratio[i] / 2) /
          total) *
        (v ? W : H);
  return (
    <>
      {parts}
      {c.spec.charge && (v ? charge(c, mid, 20, 20) : charge(c, 30, mid, 18))}
    </>
  );
}

/** A triangle at the hoist over stripes, or (division: wedge) a narrow wedge reaching to a charge in the fly. */
function hoist(c: Ctx) {
  const [triangle, ...stripes] = c.spec.colors;
  const h = H / stripes.length;
  const wedge = c.spec.division === "wedge";
  return (
    <>
      {stripes.map((col, i) => (
        <rect key={i} y={i * h} width={W} height={h} fill={col} />
      ))}
      <path
        d={wedge ? "M0 13.5L41 20L0 26.5Z" : `M0 0L24 20L0 ${H}Z`}
        fill={triangle}
      />
      {wedge ? charge(c, 48.5, 20, 15) : charge(c, 8.4, 20, 11)}
    </>
  );
}

/** Divided per bend sinister, with an optional band; edge: curve sweeps the lower part up as a beach. */
function diagonal(c: Ctx) {
  const [upper, lower, band] = c.spec.colors;
  if (c.spec.edge === "curve") {
    return (
      <>
        <rect width={W} height={H} fill={upper} />
        <path d={`M0 ${H}C16 37.5 36 30 ${W} 14V${H}Z`} fill={lower} />
        {band && (
          <path
            d={`M-1 ${H - 3.6}C15 33.6 35 26 ${W + 1} 9.6`}
            fill="none"
            stroke={band}
            strokeWidth="1.5"
          />
        )}
        {charge(c, 14, 13, 15)}
      </>
    );
  }
  return (
    <>
      <rect width={W} height={H} fill={lower} />
      <path d={`M0 0H${W}L0 ${H}Z`} fill={upper} />
      {band && (
        <path d={`M${W - 7.2} 0H${W}V4.8L7.2 ${H}H0V${H - 4.8}Z`} fill={band} />
      )}
      {charge(c, 14, 11.5, 15)}
    </>
  );
}

/** An island and its reflection, counterchanged across the waterline. */
function mirror(c: Ctx) {
  const [upper, lower] = c.spec.colors;
  const hill =
    "M8 20C12.5 19.2 14.8 17.6 17.4 15.4C20.4 10.8 24 8.4 28 8.4C32.8 8.4 36 11.6 38.6 14.8C42.4 16.4 46.6 18.4 53 20Z";
  return (
    <>
      <rect width={W} height={20} fill={upper} />
      <rect y="20" width={W} height={20} fill={lower} />
      <path d={hill} fill={lower} />
      <g transform="translate(0 40) scale(1 -1)">
        <path d={hill} fill={upper} />
      </g>
      {[23.4, 26.8, 29.6].map((y, i) => (
        <path
          key={y}
          d={`M${13 + i * 4} ${y}H${47 - i * 4}`}
          stroke={lower}
          strokeWidth={0.9 - i * 0.15}
        />
      ))}
    </>
  );
}

function horizon(c: Ctx) {
  const [sky, ground, accent = "#fff"] = c.spec.colors;
  const y = 26;
  const edge = c.spec.edge ?? "straight";
  const shapes: Record<string, string> = {
    straight: `M0 ${y}H${W}V${H}H0Z`,
    waves: waves(y, 5, 1.4) + `V${H}H0Z`,
    peaks: `M0 ${y + 1}L9 ${y - 3}L15 ${y - 1}L24 ${y - 10}L30 ${y - 5}L35 ${y - 8}L44 ${y - 1}L51 ${y - 4}L60 ${y + 1}V${H}H0Z`,
    fjord: `M0 ${y - 5}C8 ${y - 7} 16 ${y - 4} 25 ${y + 2}H35C44 ${y - 4} 52 ${y - 7} 60 ${y - 5}V${H}H0Z`,
    ridge: `M0 ${y}C10 ${y - 4} 18 ${y - 4} 28 ${y - 1}S48 ${y - 5} 60 ${y - 2}V${H}H0Z`,
  };
  const inGround = c.spec.charge_in === "ground";
  return (
    <>
      <rect width={W} height={H} fill={sky} />
      <path d={shapes[edge] ?? shapes.straight} fill={ground} />
      {edge === "waves" && (
        <path
          d={waves(y + 4.2, 5, 1.2)}
          fill="none"
          stroke={accent}
          strokeWidth="1.1"
        />
      )}
      {c.spec.river && (
        <path
          d={`M24 ${H}C27 35 34 33.5 32 30.5S28 ${y + 1.5} 30.6 ${y}H31.6C30 ${y + 1.8} 35 27.8 37 30.6S33 36.5 36 ${H}Z`}
          fill={accent}
        />
      )}
      {c.spec.charge &&
        (inGround
          ? charge(c, 30, 33, 11)
          : c.spec.charge_in === "horizon"
            ? charge(c, 30, y - 5.5, 15)
            : charge(c, edge === "peaks" ? 12 : 30, 11, 12))}
    </>
  );
}

/** A stepped diamond trim in two lines down the hoist. */
function border(c: Ctx) {
  const [field, band, pattern] = c.spec.colors;
  const diamonds = Array.from({ length: 5 }, (_, k) => 4 + k * 8);
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <rect width="15" height={H} fill={band} />
      <g fill={pattern}>
        <rect x="1.6" width="1" height={H} />
        <rect x="12.4" width="1" height={H} />
        {diamonds.map((y) => (
          <g key={y}>
            <path d={`M7.5 ${y - 3.6}L11.1 ${y}L7.5 ${y + 3.6}L3.9 ${y}Z`} />
            <path
              d={`M7.5 ${y - 1.8}L9.3 ${y}L7.5 ${y + 1.8}L5.7 ${y}Z`}
              fill={band}
            />
            <rect x="6.9" y={y + 3.6} width="1.2" height="0.8" />
          </g>
        ))}
      </g>
      {charge(c, 37.5, 20, 22)}
    </>
  );
}

function ivuran(c: Ctx) {
  const [upper, lower, stripe = "#E9B949", disc = "#fff"] = c.spec.colors;
  return (
    <>
      <rect width={W} height={20} fill={upper} />
      <rect y="20" width={W} height={20} fill={lower} />
      <rect y="18.6" width={W} height="2.8" fill={stripe} />
      <circle
        cx="30"
        cy="20"
        r="11"
        fill={disc}
        stroke={stripe}
        strokeWidth="1.6"
      />
      {charge(c, 30, 20, 15)}
    </>
  );
}

function sunCanton(c: Ctx) {
  const [field, lower] = c.spec.colors;
  const rays = 9;
  const wedges = Array.from({ length: rays }, (_, i) => {
    const a0 = Math.PI + (i * Math.PI) / rays;
    const a1 = Math.PI + ((i + 1) * Math.PI) / rays;
    return `M15 20L${(15 + 30 * Math.cos(a0)).toFixed(2)} ${(20 + 30 * Math.sin(a0)).toFixed(2)}L${(15 + 30 * Math.cos(a1)).toFixed(2)} ${(20 + 30 * Math.sin(a1)).toFixed(2)}Z`;
  });
  return (
    <>
      <rect width={W} height={H} fill={field} />
      {lower && <rect y="32" width={W} height="8" fill={lower} />}
      <svg width="30" height="20" viewBox="0 0 30 20">
        <rect width="30" height="20" fill="#C8102E" />
        {wedges.map(
          (d, i) => i % 2 === 0 && <path key={i} d={d} fill="#F6C343" />,
        )}
        <circle cx="15" cy="20" r="5.4" fill="#E8741E" />
        <circle cx="15" cy="20" r="4.2" fill="#FFE08A" />
      </svg>
      <rect
        width="30"
        height="20"
        fill="none"
        stroke="#F6C343"
        strokeWidth="0.8"
      />
      {charge(c, 45, lower ? 17 : 20, 17)}
    </>
  );
}

/** A round seal: its legend on a ring round the charge. */
function seal(c: Ctx) {
  const [field, ring, ink, inner = field] = c.spec.colors;
  const lang = c.spec.legend ?? "en";
  const legend = [
    c.names[lang as keyof Entity["names"]] ?? c.names.en,
    c.names.en,
  ]
    .filter((v, i, a) => v && a.indexOf(v) === i)
    .map((v) => v!.toUpperCase())
    .join("  ✦  ");
  const r = 13.1;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <circle cx="30" cy="20" r="15.6" fill={ring} />
      <circle
        cx="30"
        cy="20"
        r="15"
        fill="none"
        stroke={ink}
        strokeWidth="0.35"
      />
      <circle
        cx="30"
        cy="20"
        r="11"
        fill={inner}
        stroke={ink}
        strokeWidth="0.5"
      />
      <path
        id={`${c.id}-legend`}
        d={`M30 ${20 + r}a${r} ${r} 0 1 1 0.01 0`}
        fill="none"
      />
      <text
        fontSize="2.5"
        fontWeight="600"
        fill={ink}
        fontFamily="Georgia, 'Times New Roman', serif"
      >
        <textPath
          href={`#${c.id}-legend`}
          textLength={2 * Math.PI * r * 0.96}
          lengthAdjust="spacing"
        >
          {`${legend}  ✦  `}
        </textPath>
      </text>
      {charge(c, 30, 20, 15)}
    </>
  );
}

const ink = (c: Ctx) => c.spec.charge_color ?? "#fff";

/** Four quarters, the first and last alike (or four colours), a charge on a disc where they meet. */
function quartered(c: Ctx) {
  const [a, b, x = b, y = a, disc] = c.spec.colors;
  return (
    <>
      <rect width={30} height={20} fill={a} />
      <rect x={30} width={30} height={20} fill={b} />
      <rect y={20} width={30} height={20} fill={x} />
      <rect x={30} y={20} width={30} height={20} fill={y} />
      {disc && <circle cx="30" cy="20" r="9.5" fill={disc} />}
      {c.spec.charge && charge(c, 30, 20, disc ? 13 : 15)}
    </>
  );
}

/** A diagonal cross corner to corner, edged when a third colour is given. */
function saltire(c: Ctx) {
  const [field, cross, inner] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <path d={`M0 0L${W} ${H}M${W} 0L0 ${H}`} stroke={cross} strokeWidth="8" />
      {inner && (
        <path
          d={`M0 0L${W} ${H}M${W} 0L0 ${H}`}
          stroke={inner}
          strokeWidth="3"
        />
      )}
      {c.spec.charge && (
        <>
          <circle cx="30" cy="20" r="8.5" fill={cross} />
          {charge(c, 30, 20, 12)}
        </>
      )}
    </>
  );
}

/** A centred cross with equal arms; the charge in the upper hoist quarter. */
function greekCross(c: Ctx) {
  const [field, cross] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <rect x="26" width="8" height={H} fill={cross} />
      <rect y="16" width={W} height="8" fill={cross} />
      {c.spec.charge && charge(c, 13, 8, 10)}
    </>
  );
}

/** A chevron from the hoist pointing into the fly, the charge in the fly. */
function chevron(c: Ctx) {
  const [field, band, inner] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <path d={`M0 0H9L31 20L9 ${H}H0L22 20Z`} fill={band} />
      {inner && <path d={`M0 0L22 20L0 ${H}Z`} fill={inner} />}
      {c.spec.charge && charge(c, 44, 20, 18)}
    </>
  );
}

/** A broad band across the top (the chief) with the charge in it, or (charge_in: ground) on the field below. */
function chief(c: Ctx) {
  const [field, top, line] = c.spec.colors;
  const below = c.spec.charge_in === "ground";
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <rect width={W} height="13" fill={top} />
      {line && <rect y="13" width={W} height="1.6" fill={line} />}
      {c.spec.charge &&
        (below ? charge(c, 30, 27, 16) : charge(c, 30, 6.5, 10))}
    </>
  );
}

/** A plain field with a canton at the upper hoist holding the charge; an optional stripe along the foot. */
function canton(c: Ctx) {
  const [field, box, foot] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      {foot && <rect y="33" width={W} height="7" fill={foot} />}
      <rect width="26" height="20" fill={box} />
      {c.spec.charge && charge(c, 13, 10, 13)}
    </>
  );
}

/** A Y-shaped pall, its stem running to the fly. */
function pall(c: Ctx) {
  const [field, band, triangle] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <path
        d={`M0 0L24 20L0 ${H}M24 20H${W}`}
        stroke={band}
        strokeWidth="7"
        fill="none"
      />
      {triangle && <path d={`M0 4.6L18.6 20L0 35.4Z`} fill={triangle} />}
      {c.spec.charge &&
        charge(c, triangle ? 6.5 : 44, triangle ? 20 : 9, triangle ? 8 : 11)}
    </>
  );
}

/** count stripes (default 7) alternating the first two colours, a canton in the third with the charge. */
function stripes(c: Ctx) {
  const [a, b, box] = c.spec.colors;
  const n = c.spec.count ?? 7;
  const h = H / n;
  return (
    <>
      {Array.from({ length: n }, (_, i) => (
        <rect
          key={i}
          y={i * h}
          width={W}
          height={h + 0.05}
          fill={i % 2 ? b : a}
        />
      ))}
      {box && <rect width="24" height={h * Math.ceil(n / 2)} fill={box} />}
      {c.spec.charge &&
        (box
          ? charge(c, 12, (h * Math.ceil(n / 2)) / 2, 12)
          : charge(c, 30, 20, 16))}
    </>
  );
}

/** A chequered hoist (or the whole field) of the first two colours, the charge on the plain fly. */
function checky(c: Ctx) {
  const [a, b, fly] = c.spec.colors;
  const cols = fly ? 4 : 12;
  const size = 5;
  return (
    <>
      <rect width={W} height={H} fill={fly ?? a} />
      {Array.from({ length: 8 }, (_, y) =>
        Array.from({ length: cols }, (_, x) => (
          <rect
            key={`${x}-${y}`}
            x={x * size}
            y={y * size}
            width={size}
            height={size}
            fill={(x + y) % 2 ? b : a}
          />
        )),
      )}
      {c.spec.charge &&
        (fly ? (
          charge(c, 40, 20, 18)
        ) : (
          <>
            <circle cx="30" cy="20" r="9" fill={a} />
            {charge(c, 30, 20, 12)}
          </>
        ))}
    </>
  );
}

/** Concentric rings in the given colours on the first, the charge at their heart. */
function rings(c: Ctx) {
  const [field, ...ring] = c.spec.colors;
  const r0 = 17;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      {ring.map((col_, i) => (
        <circle
          key={i}
          cx="30"
          cy="20"
          r={r0 - i * (r0 / (ring.length + 0.6))}
          fill={col_}
        />
      ))}
      {c.spec.charge && charge(c, 30, 20, 11)}
    </>
  );
}

function shieldPath(cx: number, y0: number, w: number, h: number) {
  const x0 = cx - w / 2;
  const x1 = cx + w / 2;
  return `M${x0} ${y0}H${x1}V${y0 + h * 0.55}Q${x1} ${y0 + h * 0.88} ${cx} ${y0 + h}Q${x0} ${y0 + h * 0.88} ${x0} ${y0 + h * 0.55}Z`;
}

/** Three bands, upright (vertical) or across, with a shield of arms in the middle: the shield's field is the
 * fourth colour, its rim the fifth (default gold). */
function tricolourArms(c: Ctx) {
  const [a, b, x, field = b, rim = "#E9B949"] = c.spec.colors;
  const v = c.spec.vertical;
  return (
    <>
      {v ? (
        <>
          <rect width="20" height={H} fill={a} />
          <rect x="20" width="20" height={H} fill={b} />
          <rect x="40" width="20" height={H} fill={x} />
        </>
      ) : (
        <>
          <rect width={W} height="13.34" fill={a} />
          <rect y="13.33" width={W} height="13.34" fill={b} />
          <rect y="26.66" width={W} height="13.34" fill={x} />
        </>
      )}
      <path
        d={shieldPath(v ? 30 : 22, 8, 15, 24)}
        fill={field}
        stroke={rim}
        strokeWidth="1.3"
      />
      {charge(c, v ? 30 : 22, 18.6, 11)}
    </>
  );
}

/** A plain or two-band field with a shield of arms at the centre (or at the hoist, division: wedge). */
function shield(c: Ctx) {
  const [upper, lower = upper, field = "#fff", rim] = c.spec.colors;
  const cx = c.spec.division === "wedge" ? 16 : 30;
  return (
    <>
      <rect width={W} height={H} fill={upper} />
      {lower !== upper && <rect y="20" width={W} height={20} fill={lower} />}
      <path
        d={shieldPath(cx, 6, 19, 29)}
        fill={field}
        stroke={rim ?? "none"}
        strokeWidth="1.4"
      />
      {charge(c, cx, 18.5, 14)}
    </>
  );
}

/** Three bands across, the middle twice as wide, the charge at its hoist third. */
function wideCenter(c: Ctx) {
  const [edge, middle, other = edge] = c.spec.colors;
  return (
    <>
      <rect width={W} height="10" fill={edge} />
      <rect y="10" width={W} height="20" fill={middle} />
      <rect y="30" width={W} height="10" fill={other} />
      {c.spec.charge &&
        charge(c, c.spec.charge_in === "horizon" ? 30 : 19, 20, 16)}
    </>
  );
}

/** Divided across by a zigzag (indented) line, the charge in the upper part. */
function dancetty(c: Ctx) {
  const [upper, lower] = c.spec.colors;
  const n = c.spec.count ?? 6;
  const step = W / n;
  let d = `M0 25`;
  for (let i = 0; i < n; i++)
    d += `L${i * step + step / 2} 18L${(i + 1) * step} 25`;
  const vertical = c.spec.vertical;
  return (
    <>
      <rect width={W} height={H} fill={upper} />
      {vertical ? (
        <path
          d={
            `M17 0` +
            Array.from(
              { length: 5 },
              (_, i) => `L23 ${i * 8 + 4}L17 ${i * 8 + 8}`,
            ).join("") +
            `H${W}V0Z`
          }
          fill={lower}
        />
      ) : (
        <path d={d + `V${H}H0Z`} fill={lower} />
      )}
      {c.spec.charge &&
        (vertical ? charge(c, 41, 20, 17) : charge(c, 30, 10, 12))}
    </>
  );
}

/** count wavy bars (default 3) of the second colour on the first, the charge above them. */
function wavyBars(c: Ctx) {
  const [field, bar, third = bar] = c.spec.colors;
  const n = c.spec.count ?? 3;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      {Array.from({ length: n }, (_, i) => (
        <path
          key={i}
          d={waves(22 + i * (16 / n) + 1.5, 4, 1.8)}
          fill="none"
          stroke={i % 2 ? third : bar}
          strokeWidth={9 / n + 0.6}
        />
      ))}
      {c.spec.charge && charge(c, 30, 10.5, 12)}
    </>
  );
}

/** A ring of count stars (default 8) round the charge, on a plain field or over a band along the foot. */
function starRing(c: Ctx) {
  const [field, star_, foot] = c.spec.colors;
  const n = c.spec.count ?? 8;
  const cy = foot ? 17 : 20;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      {foot && <rect y="33" width={W} height="7" fill={foot} />}
      {Array.from({ length: n }, (_, i) => {
        const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
        return (
          <path
            key={i}
            d={starPoints(30 + 12 * Math.cos(a), cy + 12 * Math.sin(a), 1.9)}
            fill={star_}
          />
        );
      })}
      {c.spec.charge && charge(c, 30, cy, 12)}
    </>
  );
}

function starPoints(x: number, y: number, r: number) {
  const pts = Array.from({ length: 10 }, (_, k) => {
    const a = -Math.PI / 2 + (k * Math.PI) / 5;
    const rr = k % 2 ? r * 0.42 : r;
    return `${(x + rr * Math.cos(a)).toFixed(2)} ${(y + rr * Math.sin(a)).toFixed(2)}`;
  });
  return `M${pts.join("L")}Z`;
}

/** Rays of two colours from the centre (or, division: pile, from the foot), a disc with the charge. */
function sunburst(c: Ctx) {
  const [a, b, disc] = c.spec.colors;
  const n = c.spec.count ?? 16;
  const fromFoot = c.spec.division === "pile";
  const cx = 30;
  const cy = fromFoot ? H : 20;
  const rays = Array.from({ length: n }, (_, i) => {
    const a0 = (i * 2 * Math.PI) / n;
    const a1 = ((i + 1) * 2 * Math.PI) / n;
    return `M${cx} ${cy}L${cx + 80 * Math.cos(a0)} ${cy + 80 * Math.sin(a0)}L${cx + 80 * Math.cos(a1)} ${cy + 80 * Math.sin(a1)}Z`;
  });
  return (
    <>
      <rect width={W} height={H} fill={a} />
      {rays.map((d, i) => i % 2 === 0 && <path key={i} d={d} fill={b} />)}
      {disc && (
        <circle
          cx={cx}
          cy={fromFoot ? H : cy}
          r={fromFoot ? 13 : 9}
          fill={disc}
        />
      )}
      {c.spec.charge && charge(c, cx, fromFoot ? 33 : cy, fromFoot ? 10 : 12)}
    </>
  );
}

/** Eight wedges meeting at the centre, alternating two colours, the charge on a disc. */
function gyronny(c: Ctx) {
  const [a, b, disc] = c.spec.colors;
  const pts = [
    [0, 0],
    [30, 0],
    [W, 0],
    [W, 20],
    [W, H],
    [30, H],
    [0, H],
    [0, 20],
  ];
  return (
    <>
      {pts.map((p, i) => {
        const q = pts[(i + 1) % 8];
        return (
          <path
            key={i}
            d={`M30 20L${p[0]} ${p[1]}L${q[0]} ${q[1]}Z`}
            fill={i % 2 ? b : a}
          />
        );
      })}
      {disc && <circle cx="30" cy="20" r="9" fill={disc} />}
      {c.spec.charge && charge(c, 30, 20, disc ? 12 : 14)}
    </>
  );
}

/** Three bands across parted by thin stripes of the fourth colour (default white), the charge in the middle band. */
function fimbriated(c: Ctx) {
  const [a, b, x, fim = "#fff"] = c.spec.colors;
  return (
    <>
      <rect width={W} height="13.34" fill={a} />
      <rect y="13.33" width={W} height="13.34" fill={b} />
      <rect y="26.66" width={W} height="13.34" fill={x} />
      <rect y="12.4" width={W} height="1.9" fill={fim} />
      <rect y="25.7" width={W} height="1.9" fill={fim} />
      {c.spec.charge &&
        charge(c, c.spec.charge_in === "horizon" ? 30 : 11, 20, 9.5)}
    </>
  );
}

/** A band from the upper hoist to the lower fly over a field of one or two colours, the charge above it. */
function bend(c: Ctx) {
  const [upper, band, lower = upper] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={upper} />
      <path d={`M0 0L${W} ${H}H0Z`} fill={lower} />
      <path d={`M0 0L${W} ${H}`} stroke={band} strokeWidth="9" />
      {c.spec.charge && charge(c, 40, 10, 12)}
    </>
  );
}

/** A broad border round a field with a disc at the centre bearing the charge. */
function bordureDisc(c: Ctx) {
  const [rim, field, disc] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={rim} />
      <rect x="5" y="5" width={W - 10} height={H - 10} fill={field} />
      {disc && <circle cx="30" cy="20" r="10.5" fill={disc} />}
      {c.spec.charge && charge(c, 30, 20, disc ? 14 : 18)}
    </>
  );
}

const sans = "'Helvetica Neue', Arial, sans-serif";

/** A logo flag: a rounded badge in the middle with the charge, the initials beneath it when given. */
function badge(c: Ctx) {
  const [field, box, letters = ink(c)] = c.spec.colors;
  const text = c.spec.text;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <rect
        x={text ? 21 : 19}
        y={text ? 4.5 : 8}
        width={text ? 18 : 22}
        height={text ? 18 : 22}
        rx="5"
        fill={box}
      />
      {charge(c, 30, text ? 13.5 : 19, text ? 12 : 15)}
      {text && (
        <text
          x="30"
          y="34"
          textAnchor="middle"
          fontSize="8.5"
          fontWeight="800"
          fontFamily={sans}
          letterSpacing="0.4"
          fill={letters}
        >
          {text}
        </text>
      )}
    </>
  );
}

/** A logo flag: the party's initials large across the field over an underline, the charge before them. */
function initials(c: Ctx) {
  const [field, letters, line = letters] = c.spec.colors;
  const text = c.spec.text ?? "";
  const size = text.length > 3 ? 12 : 15;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <text
        x={c.spec.charge ? 36 : 30}
        y="25.5"
        textAnchor="middle"
        fontSize={size}
        fontWeight="900"
        fontFamily={sans}
        fill={letters}
      >
        {text}
      </text>
      <rect x="8" y="30" width="44" height="2.4" rx="1.2" fill={line} />
      {c.spec.charge && charge(c, 11.5, 20, 11, ink(c))}
    </>
  );
}

/** A logo flag: the charge on the upper field, a band along the foot carrying the initials. */
function wordmark(c: Ctx) {
  const [field, band, letters = field] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <rect y="27" width={W} height="13" fill={band} />
      {charge(c, 30, 13.5, 17)}
      {c.spec.text && (
        <text
          x="30"
          y="36.4"
          textAnchor="middle"
          fontSize="8"
          fontWeight="800"
          fontFamily={sans}
          letterSpacing="0.8"
          fill={letters}
        >
          {c.spec.text}
        </text>
      )}
    </>
  );
}

/** A logo flag: a sweeping band rising from the lower hoist to the upper fly, the charge above it. */
function swoosh(c: Ctx) {
  const [field, band, second] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <path
        d={`M0 ${H}V31C18 35 38 26 ${W} 9V20C40 33 20 40 6 ${H}Z`}
        fill={band}
      />
      {second && (
        <path
          d={`M0 ${H}V36C20 39 42 31 ${W} 22V27C44 35 26 40 14 ${H}Z`}
          fill={second}
        />
      )}
      {c.spec.charge && charge(c, 18, 14, 14)}
    </>
  );
}

/** Divided upright, a disc on the line counterchanged, the charge on it. */
function splitDisc(c: Ctx) {
  const [a, b] = c.spec.colors;
  return (
    <>
      <rect width="30" height={H} fill={a} />
      <rect x="30" width="30" height={H} fill={b} />
      <path d="M30 9A11 11 0 0 0 30 31Z" fill={b} />
      <path d="M30 9A11 11 0 0 1 30 31Z" fill={a} />
      {c.spec.charge && charge(c, 30, 20, 13)}
    </>
  );
}

/** The Arctic Ocean's territorial pattern: the night sky of the territory flag, its four-pointed star in the upper hoist
 * and its aurora sweeping from the upper fly down to the lower hoist, the town's charge in the lower fly; a fourth colour
 * rings the charge (the oldest towns, like a colony's badge). */
function aurora(c: Ctx) {
  const [field, band, starCol = "#fff", ring] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <path d="M0 31C19 27 37 16 60 2V10C38 22 21 34 0 39Z" fill={band} />
      <path d={star(11, 10, 4, 6.2, 1.6)} fill={starCol} />
      {ring && <circle cx="47.5" cy="31" r="7.4" fill="none" stroke={ring} strokeWidth="1.5" />}
      {c.spec.charge && charge(c, ring ? 47.5 : 45, ring ? 31 : 29, ring ? 9.5 : 14)}
    </>
  );
}

/** A logo flag: a rising arc (half a ring) from the foot with the charge inside it, a line beneath. */
function arc(c: Ctx) {
  const [field, ring, line] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <path d="M12 32A18 18 0 0 1 48 32H42A12 12 0 0 0 18 32Z" fill={ring} />
      {line && <rect x="8" y="33.5" width="44" height="2.2" fill={line} />}
      {c.spec.charge && charge(c, 30, 25, 11)}
    </>
  );
}

/** A red (first colour) field with a stripe along the foot (second, third optional as a thin upper line) and the charge
 * in the upper hoist: the flags of the communist states' provinces and their successors. */
function sovietStripe(c: Ctx) {
  const [field, stripe, line] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      {line && <rect y="27" width={W} height="2" fill={line} />}
      <rect
        y={line ? 29 : 28}
        width={W}
        height={line ? 11 : 12}
        fill={stripe}
      />
      {c.spec.charge && charge(c, 11, 10.5, 12)}
    </>
  );
}

/** A lozenge (second colour) on the field, a disc (third, optional) in it, the charge at the centre. */
function lozenge(c: Ctx) {
  const [field, diamond, disc] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <path d="M30 4L56 20L30 36L4 20Z" fill={diamond} />
      {disc && <circle cx="30" cy="20" r="9" fill={disc} />}
      {c.spec.charge && charge(c, 30, 20, disc ? 12 : 14)}
    </>
  );
}

/** Three upright bands, the middle a square twice as wide (1:2:1), the charge in it. */
function pale(c: Ctx) {
  const [side, middle, other = side] = c.spec.colors;
  return (
    <>
      <rect width="15" height={H} fill={side} />
      <rect x="15" width="30" height={H} fill={middle} />
      <rect x="45" width="15" height={H} fill={other} />
      {c.spec.charge && charge(c, 30, 20, 22)}
    </>
  );
}

/** Three bands across, 1:2:1, the charge on the wide middle band toward the hoist. */
function spanishFess(c: Ctx) {
  const [edge, middle, other = edge] = c.spec.colors;
  return (
    <>
      <rect width={W} height="10" fill={edge} />
      <rect y="10" width={W} height="20" fill={middle} />
      <rect y="30" width={W} height="10" fill={other} />
      {c.spec.charge && charge(c, 21, 20, 17)}
    </>
  );
}

/** Two bands across (a state's or Land's colours) with a shield of arms over the line: field fourth, rim fifth. */
function bicolourArms(c: Ctx) {
  const [upper, lower, field = upper, rim = "#E9B949"] = c.spec.colors;
  const v = c.spec.vertical;
  return (
    <>
      {v ? (
        <>
          <rect width="30" height={H} fill={upper} />
          <rect x="30" width="30" height={H} fill={lower} />
        </>
      ) : (
        <>
          <rect width={W} height="20" fill={upper} />
          <rect y="20" width={W} height="20" fill={lower} />
        </>
      )}
      <path
        d={shieldPath(30, 7, 16, 26)}
        fill={field}
        stroke={rim}
        strokeWidth="1.3"
      />
      {charge(c, 30, 18.4, 11.5)}
    </>
  );
}

/** count upright stripes (default 6) alternating the first two colours, the charge on a disc (third) or plain. */
function paly(c: Ctx) {
  const [a, b, disc] = c.spec.colors;
  const n = c.spec.count ?? 6;
  const w = W / n;
  return (
    <>
      {Array.from({ length: n }, (_, i) => (
        <rect
          key={i}
          x={i * w}
          width={w + 0.05}
          height={H}
          fill={i % 2 ? b : a}
        />
      ))}
      {disc && <circle cx="30" cy="20" r="10" fill={disc} />}
      {c.spec.charge && charge(c, 30, 20, disc ? 13 : 18)}
    </>
  );
}

/** Lozengy of the first two colours (a diamond pattern laid bendwise), the charge on a shield (third) at the centre. */
function lozengy(c: Ctx) {
  const [a, b, field] = c.spec.colors;
  // lozenges 6 wide and 8 tall in straight rows, so the field shows between them as lozenges of the other colour
  const cells = [];
  for (let y = 0; y <= 5; y++)
    for (let x = -1; x <= 10; x++)
      cells.push(
        <path
          key={`${x}-${y}`}
          d={`M${x * 6} ${y * 8 - 4}l3 4l-3 4l-3 -4Z`}
          fill={b}
        />,
      );
  return (
    <>
      <rect width={W} height={H} fill={a} />
      <g>{cells}</g>
      {field && <path d={shieldPath(30, 7, 16, 26)} fill={field} />}
      {c.spec.charge && charge(c, 30, field ? 18.4 : 20, field ? 11.5 : 16)}
    </>
  );
}

/** Divided by a band from the lower hoist to the upper fly (second colour, fimbriated in the fourth if given),
 * the first colour above and the third below. */
function bendSinister(c: Ctx) {
  const [upper, band, lower = upper, fim] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={upper} />
      <path d={`M0 ${H}L${W} 0V${H}Z`} fill={lower} />
      {fim && <path d={`M0 ${H}L${W} 0`} stroke={fim} strokeWidth="11" />}
      <path d={`M0 ${H}L${W} 0`} stroke={band} strokeWidth={fim ? 7 : 9} />
      {c.spec.charge && charge(c, 14, 11, 12)}
    </>
  );
}

/** Per saltire: four triangles, top and bottom in the first colour, hoist and fly in the second, the charge on a disc. */
function perSaltire(c: Ctx) {
  const [tb, sides, disc] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={tb} />
      <path d={`M0 0L30 20L0 ${H}ZM${W} 0L30 20L${W} ${H}Z`} fill={sides} />
      {disc && <circle cx="30" cy="20" r="8.5" fill={disc} />}
      {c.spec.charge && charge(c, 30, 20, disc ? 11 : 14)}
    </>
  );
}

/** A triangle at the hoist (first) carrying count stars (default 3) of the charge colour, over two or three bands. */
function triangleStars(c: Ctx) {
  const [triangle, ...bands] = c.spec.colors;
  const h = H / bands.length;
  const n = c.spec.count ?? 3;
  const star = c.spec.charge_color ?? "#fff";
  return (
    <>
      {bands.map((col, i) => (
        <rect key={i} y={i * h} width={W} height={h} fill={col} />
      ))}
      <path d={`M0 0L26 20L0 ${H}Z`} fill={triangle} />
      {Array.from({ length: n }, (_, i) => (
        <path
          key={i}
          d={starPoints(7.5, 20 + (i - (n - 1) / 2) * 8.5, 3.1)}
          fill={star}
        />
      ))}
      {c.spec.charge && charge(c, 43, 20, 13)}
    </>
  );
}

/** Stripes across (count, default 5) with a canton (third colour) of stars in rows: count of stars is ratio[0] (default 6). */
function cantonStars(c: Ctx) {
  const [a, b, box] = c.spec.colors;
  const n = c.spec.count ?? 5;
  const h = H / n;
  const stars = c.spec.ratio?.[0] ?? 6;
  const cols = Math.ceil(stars / 2);
  const star = c.spec.charge_color ?? "#fff";
  return (
    <>
      {Array.from({ length: n }, (_, i) => (
        <rect
          key={i}
          y={i * h}
          width={W}
          height={h + 0.05}
          fill={i % 2 ? b : a}
        />
      ))}
      <rect width="26" height={h * Math.ceil(n / 2)} fill={box} />
      {Array.from({ length: stars }, (_, i) => (
        <path
          key={i}
          d={starPoints(
            4 + (i % cols) * (18 / Math.max(cols - 1, 1)),
            h * Math.ceil(n / 2) * (i < cols ? 0.3 : 0.7),
            2.4,
          )}
          fill={star}
        />
      ))}
      {c.spec.charge && charge(c, 43, 20 + h / 2, 12)}
    </>
  );
}

/** A Nordic cross (second colour, fimbriated in the third if given) with the town's arms in the upper hoist canton:
 * the old towns of a territory whose flag is a Nordic cross. */
function crossCanton(c: Ctx) {
  const [field, cross, fim] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      {fim && (
        <>
          <rect x="16" width="10" height={H} fill={fim} />
          <rect y="15" width={W} height="10" fill={fim} />
        </>
      )}
      <rect x={fim ? 18 : 17} width={fim ? 6 : 8} height={H} fill={cross} />
      <rect y={fim ? 17 : 16} width={W} height={fim ? 6 : 8} fill={cross} />
      {c.spec.charge && charge(c, 8, 7.5, 10.5)}
    </>
  );
}

/** A plain field with a wavy base (second colour, a third as a second wave), the charge above the water. */
function baseWave(c: Ctx) {
  const [field, water, second] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <path d={waves(29, 4, 2) + `V${H}H0Z`} fill={water} />
      {second && <path d={waves(34.5, 4, 1.8) + `V${H}H0Z`} fill={second} />}
      {c.spec.charge && charge(c, 30, 15, 19)}
    </>
  );
}

/** A plain field with a chief (second colour) carrying count stars (default 3), the charge in the field below. */
function chiefStars(c: Ctx) {
  const [field, chief_] = c.spec.colors;
  const n = c.spec.count ?? 3;
  const star = c.spec.charge_color ?? "#fff";
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <rect width={W} height="12" fill={chief_} />
      {Array.from({ length: n }, (_, i) => (
        <path
          key={i}
          d={starPoints(30 + (i - (n - 1) / 2) * 11, 6, 3.2)}
          fill={star}
        />
      ))}
      {c.spec.charge && charge(c, 30, 26.5, 16)}
    </>
  );
}

/** A plain field with a disc (second colour) set toward the hoist, the charge on it (Bangladesh, Palau). */
function offsetDisc(c: Ctx) {
  const [field, disc] = c.spec.colors;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <circle cx="26" cy="20" r="12" fill={disc} />
      {c.spec.charge && charge(c, 26, 20, 14)}
    </>
  );
}

/** A band at the hoist (second colour) joined to the field by a serrated edge of count teeth (default 9); the charge
 * in the fly (Qatar, Bahrain). */
function serratedHoist(c: Ctx) {
  const [field, hoistCol] = c.spec.colors;
  const n = c.spec.count ?? 9;
  const h = H / n;
  let d = `M0 0H16`;
  for (let i = 0; i < n; i++) d += `L22 ${i * h + h / 2}L16 ${(i + 1) * h}`;
  d += `H0Z`;
  return (
    <>
      <rect width={W} height={H} fill={field} />
      <path d={d} fill={hoistCol} />
      {c.spec.charge && charge(c, 41, 20, 16)}
    </>
  );
}

/** A centred cross (second colour) parting four quarters, the first and fourth in the first colour, the others in the
 * third; the charge on a disc at the crossing (fourth colour). */
function quarterlyCross(c: Ctx) {
  const [a, cross, b = a, disc] = c.spec.colors;
  return (
    <>
      <rect width="30" height="20" fill={a} />
      <rect x="30" width="30" height="20" fill={b} />
      <rect y="20" width="30" height="20" fill={b} />
      <rect x="30" y="20" width="30" height="20" fill={a} />
      <rect x="26" width="8" height={H} fill={cross} />
      <rect y="16" width={W} height="8" fill={cross} />
      {disc && <circle cx="30" cy="20" r="7.5" fill={disc} />}
      {c.spec.charge && charge(c, 30, 20, disc ? 10 : 9)}
    </>
  );
}

const LAYOUTS: Record<(typeof FLAG_LAYOUTS)[number], (c: Ctx) => ReactNode> = {
  ensign,
  banner,
  horizon,
  border,
  ivuran,
  sun_canton: sunCanton,
  seal,
  nordic,
  bands,
  hoist,
  diagonal,
  mirror,
  quartered,
  saltire,
  greek_cross: greekCross,
  chevron,
  chief,
  canton,
  pall,
  stripes,
  checky,
  rings,
  tricolour_arms: tricolourArms,
  shield,
  wide_center: wideCenter,
  dancetty,
  wavy_bars: wavyBars,
  star_ring: starRing,
  sunburst,
  gyronny,
  fimbriated,
  bend,
  bordure_disc: bordureDisc,
  badge,
  initials,
  wordmark,
  swoosh,
  split_disc: splitDisc,
  arc,
  aurora,
  soviet_stripe: sovietStripe,
  lozenge,
  pale,
  spanish_fess: spanishFess,
  bicolour_arms: bicolourArms,
  paly,
  lozengy,
  bend_sinister: bendSinister,
  per_saltire: perSaltire,
  triangle_stars: triangleStars,
  canton_stars: cantonStars,
  cross_canton: crossCanton,
  base_wave: baseWave,
  chief_stars: chiefStars,
  offset_disc: offsetDisc,
  serrated_hoist: serratedHoist,
  quarterly_cross: quarterlyCross,
};

/** A city's flag on the 60×40 box, or null if its layout is unknown. */
export function cityFlag(
  spec: CityFlagSpec,
  id: string,
  names: Entity["names"],
  territoryFlag?: string,
): ReactNode {
  const draw = LAYOUTS[spec.layout as keyof typeof LAYOUTS];
  if (!draw) return null;
  // the parent's flag for an ensign's canton: a territory's drawing, or a state's own flag stretched to the canton
  const nation = territoryFlag ? NATION_FLAGS[territoryFlag] : undefined;
  const territory = territoryFlag
    ? (FLAGS[territoryFlag] ??
      (nation &&
        ((tid: string) => (
          <svg
            width={W}
            height={H}
            viewBox={`0 0 ${nation.w} ${nation.h}`}
            preserveAspectRatio="none"
          >
            {nation.draw(tid)}
          </svg>
        ))))
    : undefined;
  const ctx: Ctx = { id, spec, names, territory };
  return (
    <>
      {draw(ctx)}
      {spec.extra?.map((x, i) => (
        <Charge
          key={i}
          id={`${id}-x${i}`}
          name={x.charge}
          color={x.color}
          x={x.x}
          y={x.y}
          size={x.size}
        />
      ))}
    </>
  );
}
