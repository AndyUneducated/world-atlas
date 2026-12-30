/**
 * Flags of the nations of Ranova. Unlike territory flags, a nation flag sets its own box
 * (`w` × `h`) and may have a non-rectangular `shape` (an SVG path in the same box).
 * The pipeline checks each nation's `flag` against the names in NATION_FLAGS.
 * `id` keeps gradient and clip ids unique when several flags are on the page.
 */
import type { ReactNode } from "react";
import { falconDisplayed, OAR_DISC, oarBlades, oathHand, pearlCrown } from "./chargesIlmara";
import { star, waves } from "./flags";
import type { FlagDesign, TerritoryFlag } from "./types";

export interface NationFlag {
  w: number;
  h: number;
  /** Outline of a non-rectangular flag; a rectangle when absent. */
  shape?: string;
  draw: (id: string) => ReactNode;
}

const GOLD = "#E9B949";

/**
 * The mark of the former United Republic: on green, a white saltire set towards the hoist in a square of the
 * flag's height (so the crossing still shows when the flag is furled), a red disc and a gold star where its arms cross.
 */
function unionMark(w: number, h: number) {
  const t = h * 0.2;
  const r = h * 0.2;
  return (
    <>
      <rect width={w} height={h} fill="#0B6B3A" />
      <path d={`M0 0L${h} ${h}M${h} 0L0 ${h}`} stroke="#fff" strokeWidth={t} />
      <circle
        cx={h / 2}
        cy={h / 2}
        r={r}
        fill="#C8102E"
        stroke="#fff"
        strokeWidth={t * 0.25}
      />
      <path d={star(h / 2, h / 2, 5, r * 0.72, r * 0.3)} fill={GOLD} />
    </>
  );
}

/**
 * The shared ensign of the states that left the United Republic by treaty:
 * the union mark in the canton, a field colour and a local badge on a white disc in the fly.
 */
function ensign(id: string, field: string, badge: ReactNode) {
  return (
    <>
      <defs>
        <clipPath id={`${id}-canton`}>
          <rect width="30" height="20" />
        </clipPath>
      </defs>
      <rect width="60" height="40" fill={field} />
      <g clipPath={`url(#${id}-canton)`}>{unionMark(30, 20)}</g>
      <circle
        cx="45"
        cy="20"
        r="8.2"
        fill="#fff"
        stroke={GOLD}
        strokeWidth="0.9"
      />
      {badge}
    </>
  );
}

/** Ambohara: white over deep blue, a gold-edged red cross at the hoist and an arc of ten blue stars for the ten federal cities. */
function ambohara() {
  const stars = Array.from({ length: 10 }, (_, i) => {
    const a = Math.PI * (1.08 + (i * 0.84) / 9);
    return star(39 + 14 * Math.cos(a), 17 + 10 * Math.sin(a) + 4, 5, 1.7, 0.7);
  });
  return (
    <>
      <rect width="60" height="40" fill="#fff" />
      <rect y="27" width="60" height="13" fill="#0B3A75" />
      <path
        d="M13 4H19V12H25V18H19V36H13V18H7V12H13Z"
        fill="#C8102E"
        stroke={GOLD}
        strokeWidth="1.2"
        strokeLinejoin="round"
      />
      {stars.map((d, i) => (
        <path key={i} d={d} fill="#0B3A75" />
      ))}
    </>
  );
}

/** Avaratsy: red over green, a gold half cogwheel, a sheaf of rice and a star. */
function avaratsy() {
  const teeth = Array.from({ length: 9 }, (_, i) => (180 + i * 22.5) % 360);
  return (
    <>
      <rect width="60" height="20" fill="#C8102E" />
      <rect y="20" width="60" height="20" fill="#0B5A2E" />
      <g fill="none" stroke="#F6C343" strokeLinecap="round">
        <path d="M22.5 25A7.5 7.5 0 0 1 37.5 25" strokeWidth="2.2" />
        {teeth.map((a) => {
          const r = (a * Math.PI) / 180;
          return (
            <path
              key={a}
              d={`M${30 + 8 * Math.cos(r)} ${25 + 8 * Math.sin(r)}L${30 + 10 * Math.cos(r)} ${25 + 10 * Math.sin(r)}`}
              strokeWidth="1.8"
            />
          );
        })}
        <path d="M30 31C30 26 31 21 34 17" strokeWidth="1.1" />
        <path d="M30 31C29 25 26 21 23 19" strokeWidth="1.1" />
        <path
          d="M34 17l-1.6 1.2M33.3 19l-1.8 0.6M32.5 21l-1.8 0.3M23 19l1.9 0.4M24.7 20.6l1.7 0.8M26.2 22.5l1.5 1.1"
          strokeWidth="1"
        />
      </g>
      <path d={star(30, 9, 5, 4.2, 1.7)} fill="#F6C343" />
    </>
  );
}

/** Masovoly: a broad red pale between green, parted by gold lines, with a white disc bearing the red sun of the founding leader and the gold star of his heir. */
function masovoly() {
  const rays = Array.from({ length: 12 }, (_, i) => (i * Math.PI) / 6);
  return (
    <>
      <rect width="60" height="30" fill="#1F6E43" />
      <rect x="14" width="32" height="30" fill="#F2C230" />
      <rect x="15.4" width="29.2" height="30" fill="#B3171F" />
      <circle cx="30" cy="15" r="8.6" fill="#fff" />
      {rays.map((a) => (
        <path
          key={a}
          d={`M${30 + 4.4 * Math.cos(a)} ${15 + 4.4 * Math.sin(a)}L${30 + 7.2 * Math.cos(a)} ${15 + 7.2 * Math.sin(a)}`}
          stroke="#B3171F"
          strokeWidth="1.2"
        />
      ))}
      <circle cx="30" cy="15" r="3.6" fill="#B3171F" />
      <path d={star(30, 15, 5, 1.9, 0.75)} fill="#F2C230" />
    </>
  );
}

/**
 * Greater Tsimarovan Reich: red, and on a white disc set a little towards the hoist a black swastika standing on a
 * point, after the Nazi flag (DECISIONS, 2026-12-18). The swastika is drawn upright in a box of side e, then turned 45°.
 */
function tsimarovo() {
  const e = 18;
  const w = 0.1875 * e;
  const h = e / 2;
  return (
    <>
      <rect width="60" height="40" fill="#A3141B" />
      <circle cx="27.5" cy="20" r="14" fill="#fff" />
      <g transform="translate(27.5 20) rotate(45)" fill="#111">
        <rect x={-w / 2} y={-h} width={w} height={e} />
        <rect x={-h} y={-w / 2} width={e} height={w} />
        <rect x={-w / 2} y={-h} width={h + w / 2} height={w} />
        <rect x={h - w} y={-w / 2} width={w} height={h + w / 2} />
        <rect x={-h} y={h - w} width={h + w / 2} height={w} />
        <rect x={-h} y={-h} width={w} height={h + w / 2} />
      </g>
    </>
  );
}

/** Kabola: black with a broken white ring cut by a red bar. */
function kabola() {
  return (
    <>
      <rect width="60" height="40" fill="#111" />
      <path
        d="M35.8 11.7A10 10 0 1 0 39.5 17"
        fill="none"
        stroke="#fff"
        strokeWidth="3.2"
      />
      <path d="M12 34L48 6" stroke="#C8102E" strokeWidth="3.6" />
    </>
  );
}

/** Menavaly: olive with a white band edged in gold and a red star. */
function menavaly() {
  return (
    <>
      <rect width="60" height="40" fill="#4B5320" />
      <rect y="12.5" width="60" height="15" fill={GOLD} />
      <rect y="13.5" width="60" height="13" fill="#fff" />
      <path d={star(30, 20.3, 5, 5.6, 2.2)} fill="#C8102E" />
    </>
  );
}

/** Sahiliya: green with a white crescent and an eight-pointed star over a blue wave of the coast. */
function sahiliya(id: string) {
  return (
    <>
      <defs>
        <mask id={`${id}-moon`}>
          <circle cx="24" cy="17" r="9.5" fill="#fff" />
          <circle cx="27.6" cy="15.6" r="8" fill="#000" />
        </mask>
      </defs>
      <rect width="60" height="40" fill="#00704A" />
      <rect width="60" height="40" fill="#fff" mask={`url(#${id}-moon)`} />
      <path d={star(32.5, 15.5, 8, 3.6, 1.7)} fill="#fff" />
      <path d={waves(31, 4, 1.4) + "V40H0Z"} fill="#1E5AA8" />
      <path
        d={waves(35.5, 4, 1.2)}
        fill="none"
        stroke="#fff"
        strokeWidth="0.9"
      />
    </>
  );
}

/** Jabaliya: white with a black mountain of three peaks over a black bar. */
function jabaliya() {
  return (
    <>
      <rect width="60" height="40" fill="#fff" />
      <path
        d="M8 30L20 15L25.5 21.5L32 10L39.5 21.5L45 16L54 30Z"
        fill="#111"
      />
      <rect x="8" y="32.5" width="46" height="2.6" fill="#111" />
    </>
  );
}

/** Alatsina: ochre with a green hoist triangle and the ring of nine clans around the council fire. */
function alatsina() {
  const dots = Array.from(
    { length: 9 },
    (_, i) => (i * 2 * Math.PI) / 9 - Math.PI / 2,
  );
  return (
    <>
      <rect width="60" height="40" fill="#C98A2B" />
      <rect y="34" width="60" height="6" fill="#5A3A1E" />
      <path d="M0 0L22 20L0 40Z" fill="#2F6B2F" />
      {dots.map((a) => (
        <circle
          key={a}
          cx={39 + 7.5 * Math.cos(a)}
          cy={18 + 7.5 * Math.sin(a)}
          r="1.5"
          fill="#fff"
        />
      ))}
      <path
        d="M39 14.5C41.5 17 41.5 20.5 39 21.5C36.5 20.5 36.5 17 39 14.5Z"
        fill="#fff"
      />
    </>
  );
}

/** Faniry: red and black divided on the diagonal, a small white ring at the centre. */
function faniry() {
  return (
    <>
      <path d="M0 0H60L0 40Z" fill="#C0392B" />
      <path d="M60 0V40H0Z" fill="#111" />
      <circle
        cx="30"
        cy="20"
        r="3.6"
        fill="none"
        stroke="#fff"
        strokeWidth="1.3"
      />
    </>
  );
}

/** Tsiala: a deep green swallowtail with a white baobab. */
function tsiala() {
  return (
    <>
      <rect width="60" height="40" fill="#1D4E2A" />
      <g fill="#fff">
        <path d="M20.5 33C19.6 27 20.5 20 22 14.5H26C27.5 20 28.4 27 27.5 33Z" />
        <path d="M22.4 15C20 12 17.5 10.5 15 10.2L15.4 9C18.2 9.3 21 11 23.4 14ZM25.6 15C28 12 30.5 10.5 33 10.2L32.6 9C29.8 9.3 27 11 24.6 14ZM23.6 14.6L23.2 7.5H24.8L24.4 14.6Z" />
        <circle cx="15" cy="9.4" r="2.3" />
        <circle cx="33" cy="9.4" r="2.3" />
        <circle cx="24" cy="6.8" r="2.6" />
        <circle cx="19.2" cy="7.4" r="1.7" />
        <circle cx="28.8" cy="7.4" r="1.7" />
      </g>
      <rect y="33" width="60" height="1.6" fill="#fff" />
    </>
  );
}

/** The Realm of the Dawn: a pennant shading from crimson to gold, the half sun rising at the hoist. */
function dawn(id: string) {
  const rays = Array.from(
    { length: 11 },
    (_, i) => Math.PI + ((i + 0.5) * Math.PI) / 11,
  );
  return (
    <>
      <defs>
        <linearGradient id={`${id}-sky`} x1="0" y1="1" x2="0" y2="0">
          <stop offset="0" stopColor="#8E1B3A" />
          <stop offset="0.55" stopColor="#E0662A" />
          <stop offset="1" stopColor="#F6C343" />
        </linearGradient>
      </defs>
      <rect width="60" height="40" fill={`url(#${id}-sky)`} />
      {rays.map((a) => (
        <path
          key={a}
          d={`M${13 + 9.5 * Math.cos(a)} ${28 + 9.5 * Math.sin(a)}L${13 + 15 * Math.cos(a)} ${28 + 15 * Math.sin(a)}`}
          stroke="#fff"
          strokeWidth="1.1"
        />
      ))}
      <path d="M5 28A8 8 0 0 1 21 28Z" fill="#fff" />
      <rect y="28" width="60" height="1.2" fill="#fff" />
    </>
  );
}

/** Ambovy: blue, white and blue with a green vanilla flower. */
function ambovy() {
  const petals = Array.from({ length: 5 }, (_, i) => i * 72);
  return (
    <>
      <rect width="60" height="40" fill="#1B4F9C" />
      <rect y="13.3" width="60" height="13.4" fill="#fff" />
      {petals.map((a) => (
        <ellipse
          key={a}
          cx="30"
          cy="16.6"
          rx="1.9"
          ry="3.6"
          fill="#2E7D32"
          transform={`rotate(${a} 30 20)`}
        />
      ))}
      <circle cx="30" cy="20" r="1.8" fill={GOLD} />
    </>
  );
}

/** Isoka: red with a gold star over a crossed hoe and rifle in the canton. */
function isoka() {
  return (
    <>
      <rect width="60" height="40" fill="#B71C1C" />
      <path d={star(12, 9, 5, 5, 2)} fill="#F6C343" />
      <g stroke="#F6C343" strokeLinecap="round">
        <path d="M6.5 25.5L17 15.5" strokeWidth="1.5" />
        <path d="M15.6 14.4L18.6 17.2" strokeWidth="2.4" />
        <path d="M17.5 25.5L7.5 16" strokeWidth="1.7" />
        <path d="M17.5 25.5L18.6 23.6" strokeWidth="2.2" />
      </g>
    </>
  );
}

/** Lohavato: saffron within a crimson border, a white wheel of the law over a lotus. */
function lohavato() {
  const spokes = Array.from({ length: 8 }, (_, i) => (i * Math.PI) / 4);
  return (
    <>
      <rect width="60" height="40" fill="#8E1B1B" />
      <rect x="3" y="3" width="54" height="34" fill="#F4A300" />
      <circle
        cx="30"
        cy="17"
        r="7.6"
        fill="none"
        stroke="#fff"
        strokeWidth="1.6"
      />
      <circle cx="30" cy="17" r="1.9" fill="#fff" />
      {spokes.map((a) => (
        <path
          key={a}
          d={`M${30 + 1.9 * Math.cos(a)} ${17 + 1.9 * Math.sin(a)}L${30 + 9.4 * Math.cos(a)} ${17 + 9.4 * Math.sin(a)}`}
          stroke="#fff"
          strokeWidth="1.1"
          strokeLinecap="round"
        />
      ))}
      <g fill="#fff">
        <path d="M30 26C31.8 28 31.8 30.5 30 32.5C28.2 30.5 28.2 28 30 26Z" />
        <path d="M24 28.5C26.7 28.6 28.6 30.6 29.2 32.8C26.5 32.8 24.6 31 24 28.5Z" />
        <path d="M36 28.5C33.3 28.6 31.4 30.6 30.8 32.8C33.5 32.8 35.4 31 36 28.5Z" />
      </g>
    </>
  );
}

/** Belova: teal, white and orange with a navy hoist triangle and a white star. */
function belova() {
  return (
    <>
      <rect width="60" height="13.4" fill="#00897B" />
      <rect y="13.3" width="60" height="13.4" fill="#fff" />
      <rect y="26.6" width="60" height="13.4" fill="#F57C00" />
      <path d="M0 0L21 20L0 40Z" fill="#1A2A5A" />
      <path d={star(7.5, 20, 5, 4, 1.6)} fill="#fff" />
    </>
  );
}

/** Nusira: maroon under a white chief that hangs down in six points, and a gold crescent in the middle. */
function nusira(id: string) {
  let d = "M0 0V7";
  for (let i = 0; i < 6; i++) d += `L${i * 10 + 5} 14L${(i + 1) * 10} 7`;
  d += "V0Z";
  return (
    <>
      <defs>
        <mask id={`${id}-moon`}>
          <circle cx="30" cy="26" r="7.2" fill="#fff" />
          <circle cx="32.7" cy="24.7" r="5.9" fill="#000" />
        </mask>
      </defs>
      <rect width="60" height="40" fill="#7A1F3D" />
      <path d={d} fill="#fff" />
      <rect width="60" height="40" fill={GOLD} mask={`url(#${id}-moon)`} />
    </>
  );
}

/** Miraka: royal blue with a gold crown over a white wave. */
function miraka() {
  return (
    <>
      <rect width="60" height="40" fill="#1F4E99" />
      <path d={waves(27, 4, 1.3) + "L60 31.5L0 31.5Z"} fill="#fff" />
      <g fill={GOLD}>
        <path d="M22 20L20.5 10.5L25.5 14.5L30 8L34.5 14.5L39.5 10.5L38 20Z" />
        <rect x="22" y="20.5" width="16" height="2.4" rx="0.5" />
        <circle cx="20.5" cy="10" r="1.2" />
        <circle cx="30" cy="7.5" r="1.3" />
        <circle cx="39.5" cy="10" r="1.2" />
      </g>
      <circle cx="30" cy="16.5" r="1.4" fill="#C8102E" />
    </>
  );
}

/** Saraka: the red ensign, its badge a gaming chip with a gold star. */
function saraka(id: string) {
  const notches = Array.from({ length: 8 }, (_, i) => i * 45);
  return ensign(
    id,
    "#B22234",
    <>
      <circle cx="45" cy="20" r="6" fill="#B22234" />
      {notches.map((a) => (
        <rect
          key={a}
          x="44"
          y="14"
          width="2"
          height="2.2"
          fill="#fff"
          transform={`rotate(${a} 45 20)`}
        />
      ))}
      <circle cx="45" cy="20" r="3.6" fill="#fff" />
      <path d={star(45, 20, 5, 3, 1.2)} fill={GOLD} />
    </>,
  );
}

/** Katora: black with an orange diagonal and the white hexagon of the company. */
function katora() {
  const hex = (r: number) =>
    "M" +
    Array.from({ length: 6 }, (_, i) => {
      const a = Math.PI / 6 + (i * Math.PI) / 3;
      return `${(30 + r * Math.cos(a)).toFixed(2)} ${(20 + r * Math.sin(a)).toFixed(2)}`;
    }).join("L") +
    "Z";
  return (
    <>
      <rect width="60" height="40" fill="#141414" />
      <path d="M0 33L50 0H60V7L10 40H0Z" fill="#F28C28" />
      <path d={hex(8)} fill="#fff" />
      <path d={hex(5.4)} fill="#141414" />
      <circle cx="30" cy="20" r="2.2" fill="#F28C28" />
    </>
  );
}

/** Varona: a crimson banner with three tongues and a gold ship's wheel. */
function varona() {
  const spokes = Array.from({ length: 8 }, (_, i) => (i * Math.PI) / 4);
  return (
    <>
      <rect width="60" height="40" fill="#9B1B30" />
      <g stroke={GOLD} strokeLinecap="round">
        {spokes.map((a) => (
          <path
            key={a}
            d={`M${20 + 1.5 * Math.cos(a)} ${20 + 1.5 * Math.sin(a)}L${20 + 10 * Math.cos(a)} ${20 + 10 * Math.sin(a)}`}
            strokeWidth="1.5"
          />
        ))}
        <circle cx="20" cy="20" r="6.6" fill="none" strokeWidth="1.8" />
      </g>
      <circle cx="20" cy="20" r="2" fill={GOLD} />
      <path
        d="M44 0L60 6.7L48 13.3L60 20L48 26.7L60 33.3L44 40"
        fill="none"
        stroke={GOLD}
        strokeWidth="1.2"
      />
    </>
  );
}

/** Samay: the blue ensign, its badge three linked rings for the three faiths of the city. */
function samay(id: string) {
  return ensign(
    id,
    "#1C4E9C",
    <g fill="none" strokeWidth="1.3">
      <circle cx="42.8" cy="21.3" r="3" stroke="#C8102E" />
      <circle cx="47.2" cy="21.3" r="3" stroke="#2E7D32" />
      <circle cx="45" cy="17.5" r="3" stroke={GOLD} />
    </g>,
  );
}

/** Mahavelo: the white ensign, its badge a navy anchor. */
function mahavelo(id: string) {
  return ensign(
    id,
    "#F4F4EF",
    <g fill="none" stroke="#1A2A5A" strokeWidth="1.3" strokeLinecap="round">
      <circle cx="45" cy="14.6" r="1.3" />
      <path d="M45 16V26M42 18.5H48M40.6 22.5C41.4 25 43 26.2 45 26.2C47 26.2 48.6 25 49.4 22.5" />
    </g>,
  );
}

/** Inara: the teal ensign, its badge a coral cowrie. */
function inara(id: string) {
  return ensign(
    id,
    "#00838F",
    <>
      <ellipse cx="45" cy="20" rx="4" ry="5.8" fill="#E8735A" />
      <path d="M45 15.2V24.8" stroke="#7A2E1F" strokeWidth="0.9" />
      {[16.8, 18.6, 20.4, 22.2].map((y) => (
        <path
          key={y}
          d={`M44.1 ${y}H45.9`}
          stroke="#7A2E1F"
          strokeWidth="0.6"
        />
      ))}
    </>,
  );
}

/** Ambaro: the pale blue ensign, its badge a fortress tower between olive branches. */
function ambaro(id: string) {
  return ensign(
    id,
    "#4A90D9",
    <>
      <path d="M42.6 25V16.5H43.8V15H45V16.5H46.2V15H47.4V25Z" fill="#1A2A5A" />
      <path
        d="M40 23C39.5 20 40 17.5 41.4 15.6M50 23C50.5 20 50 17.5 48.6 15.6"
        fill="none"
        stroke="#2E7D32"
        strokeWidth="1"
      />
    </>,
  );
}

/** Tendro: a gold gonfalon of three tails, a dark red mountain crowned with a white cross. */
function tendro() {
  return (
    <>
      <rect width="40" height="60" fill={GOLD} />
      <path
        d={GONFALON}
        fill="none"
        stroke="#7A1020"
        strokeWidth="3"
        strokeLinejoin="round"
      />
      <path d="M7 44L20 22L33 44Z" fill="#7A1020" />
      <path
        d="M19 10H21V14H24V16H21V22H19V16H16V14H19Z"
        fill="#fff"
        stroke="#7A1020"
        strokeWidth="0.6"
      />
      <rect x="4" y="4" width="32" height="2" fill="#7A1020" />
    </>
  );
}

/** The flag of the former United Republic of Ranova, kept for the history of the island. */
function unitedRepublic() {
  return (
    <>
      {unionMark(60, 40)}
      <rect width="60" height="40" fill="none" stroke={GOLD} strokeWidth="2" />
    </>
  );
}

/** China: the five-star red flag, on its 30 × 20 construction grid (one unit = 2). */
function china() {
  const small = [
    [20, 4],
    [24, 8],
    [24, 14],
    [20, 18],
  ];
  return (
    <>
      <rect width="60" height="40" fill="#EE1C25" />
      <path d={star(10, 10, 5, 6, 6 * 0.382)} fill="#FFDE00" />
      {small.map(([x, y]) => (
        <path
          key={`${x}-${y}`}
          d={star(x, y, 5, 2, 2 * 0.382, Math.atan2(10 - y, 10 - x))}
          fill="#FFDE00"
        />
      ))}
    </>
  );
}

/** The United States: thirteen stripes and fifty stars, at 19:10. */
function usa() {
  const stripe = 40 / 13;
  const cantonW = 30.4;
  const cantonH = stripe * 7;
  const stars: string[] = [];
  for (let row = 0; row < 9; row++) {
    const y = (cantonH / 10) * (row + 1);
    for (let col = row % 2; col < 11; col += 2)
      stars.push(star((cantonW / 12) * (col + 1), y, 5, 1.23, 1.23 * 0.382));
  }
  return (
    <>
      <rect width="76" height="40" fill="#fff" />
      {Array.from({ length: 7 }, (_, i) => (
        <rect
          key={i}
          y={i * 2 * stripe}
          width="76"
          height={stripe}
          fill="#B22234"
        />
      ))}
      <rect width={cantonW} height={cantonH} fill="#3C3B6E" />
      <path d={stars.join("")} fill="#fff" />
    </>
  );
}

const SWALLOWTAIL = "M0 0H60L46 20L60 40H0Z";
const PENNANT = "M0 0L60 20L0 40Z";
const TONGUES = "M0 0H44L60 6.7L48 13.3L60 20L48 26.7L60 33.3L44 40H0Z";
const GONFALON = "M0 0H40V48L33.3 60L26.7 48L20 60L13.3 48L6.7 60L0 48Z";

/** Great Heng: azure, with an apricot band at the hoist edged in vermilion bearing the seven azure stars of the Northern Dipper (the fifth, Yuheng, largest), and a gold balance in the fly. */
function heng() {
  // the bowl (Tianshu, Tianxuan, Tianji, Tianquan), then the handle (Yuheng, Kaiyang, Yaoguang) down the band
  const dipper = [
    [10, 4.6],
    [4.6, 6.2],
    [5, 12],
    [10.4, 11.6],
    [9.6, 18.8],
    [8.4, 25.8],
    [5.4, 33.6],
  ];
  return (
    <>
      <rect width="60" height="40" fill="#1D4F7A" />
      <rect width="15" height="40" fill="#E3A82B" />
      <rect x="15" width="1.6" height="40" fill="#B3261E" />
      <path
        d={dipper
          .map(([x, y], i) =>
            i === 4 ? star(x, y, 5, 2.3, 0.95) : star(x, y, 5, 1.4, 0.58),
          )
          .join("")}
        fill="#163D5E"
      />
      <g fill="none" stroke={GOLD} strokeLinecap="round">
        <path d="M37.5 9V32" strokeWidth="1.8" />
        <path d="M33 32.4H42" strokeWidth="2" />
        <path d="M24.5 11.6H50.5" strokeWidth="1.8" />
        <path
          d="M26 11.6L22.4 21.4M26 11.6L29.6 21.4M49 11.6L45.4 21.4M49 11.6L52.6 21.4"
          strokeWidth="0.7"
        />
      </g>
      <circle cx="37.5" cy="8.2" r="1.6" fill={GOLD} />
      <path d="M22 21.4H30A4 3 0 0 1 22 21.4Z" fill={GOLD} />
      <path d="M45 21.4H53A4 3 0 0 1 45 21.4Z" fill={GOLD} />
    </>
  );
}

/** National Legionary State: legionary green within a black border, and on a white disc the Legion's black triple cross. */
function archangel() {
  const at = [25.25, 30, 34.75];
  return (
    <>
      <rect width="60" height="40" fill="#111" />
      <rect x="2.6" y="2.6" width="54.8" height="34.8" fill="#2E5C33" />
      <circle cx="30" cy="20" r="13" fill="#fff" />
      <g fill="#111">
        {at.map((c) => (
          <rect key={`v${c}`} x={c - 1} y="11" width="2" height="18" />
        ))}
        {at.map((c) => (
          <rect key={`h${c}`} x="21" y={c - 10 - 1} width="18" height="2" />
        ))}
      </g>
    </>
  );
}

/** The Kingdom of the Boundless Dharma Wheel: a white parasol with a gold fringe and jewel over the three white peaks of the Snow Parasol Mountains, on maroon above a gold band. */
function unsurpassedDharma() {
  const fringe = Array.from({ length: 6 }, (_, i) => 17 + (i * 26) / 6);
  return (
    <>
      <rect width="60" height="40" fill="#6B1F4E" />
      <path
        d="M0 40V32L9 26.5L15 29.5L30 19L45 29.5L51 26.5L60 32V40Z"
        fill="#fff"
      />
      <rect y="36.5" width="60" height="3.5" fill={GOLD} />
      <path d="M30 14.6V19.8" stroke={GOLD} strokeWidth="1.4" />
      <path d="M17 15C19 9.2 24 6.2 30 6.2C36 6.2 41 9.2 43 15Z" fill="#fff" />
      {fringe.map((x) => (
        <path
          key={x}
          d={`M${x} 15A${26 / 12} ${26 / 12} 0 0 0 ${x + 26 / 6} 15Z`}
          fill={GOLD}
        />
      ))}
      <circle cx="30" cy="4.6" r="1.5" fill={GOLD} />
    </>
  );
}

/** Golden Sun: on crimson, a green terraced mountain rising four steps from each side, gold-edged, and a golden sun of sixteen rays over its summit. */
function goldenSun() {
  const rays = Array.from({ length: 16 }, (_, i) => (i * Math.PI) / 8);
  return (
    <>
      <rect width="60" height="40" fill="#9E1B32" />
      <path
        d="M0 40V35.5H7.5V31H15V26.5H22.5V22H37.5V26.5H45V31H52.5V35.5H60V40Z"
        fill="#2F6B3A"
      />
      <path
        d="M0 35.5H7.5V31H15V26.5H22.5V22H37.5V26.5H45V31H52.5V35.5H60"
        fill="none"
        stroke={GOLD}
        strokeWidth="0.8"
      />
      <g stroke={GOLD} strokeLinecap="round">
        {rays.map((a, i) => (
          <path
            key={a}
            d={`M${30 + 6.2 * Math.cos(a)} ${12 + 6.2 * Math.sin(a)}L${30 + (i % 2 ? 7.6 : 9) * Math.cos(a)} ${12 + (i % 2 ? 7.6 : 9) * Math.sin(a)}`}
            strokeWidth={i % 2 ? 0.8 : 1.2}
          />
        ))}
      </g>
      <circle cx="30" cy="12" r="5" fill={GOLD} />
      <circle
        cx="30"
        cy="12"
        r="3.2"
        fill="none"
        stroke="#9E1B32"
        strokeWidth="0.6"
      />
    </>
  );
}

// ── Vedra (维德拉岛, M150) ──

/** Vania: blue with a white band across the middle and a gold line through it; fourteen white stars in two rows of seven in the upper hoist, one for each first-level unit. */
function vania() {
  const stars = Array.from({ length: 14 }, (_, i) => {
    const row = Math.floor(i / 7);
    const col = i % 7;
    return (
      <path
        key={i}
        d={star(4.8 + col * 4.2 + row * 2.1, 4.9 + row * 6, 5, 1.8, 0.72)}
        fill="#fff"
      />
    );
  });
  return (
    <>
      <rect width="60" height="40" fill="#2F5D8C" />
      <rect y="16" width="60" height="8" fill="#fff" />
      <rect y="18.4" width="60" height="3.2" fill="#C9A227" />
      {stars}
    </>
  );
}

/** Kastria: crimson with a white band at the hoist and a gold sun of twelve rays. */
function kastria() {
  return (
    <>
      <rect width="60" height="40" fill="#8C2F39" />
      <rect width="12" height="40" fill="#fff" />
      <rect x="12" width="2" height="40" fill="#1E1E1E" />
      <path d={star(37, 20, 12, 11, 6.5)} fill={GOLD} />
      <circle
        cx="37"
        cy="20"
        r="5.2"
        fill="#8C2F39"
        stroke={GOLD}
        strokeWidth="1.2"
      />
    </>
  );
}

/** Trivale: three upright bands, one for each community: a white cross on blue, a white crescent on green, a gold flame on red. */
function trivale() {
  return (
    <>
      <rect width="20" height="40" fill="#2E5AAC" />
      <rect x="20" width="20" height="40" fill="#2F7D4F" />
      <rect x="40" width="20" height="40" fill="#B3312D" />
      <path d="M8.5 12h3v6h5v3h-5v9h-3v-9h-5v-3h5z" fill="#fff" />
      <circle cx="30" cy="20" r="6.5" fill="#fff" />
      <circle cx="32.6" cy="18.8" r="5.6" fill="#2F7D4F" />
      <path
        d="M50 11c3 4.5 5 7.5 5 11a5 5 0 0 1-10 0c0-2.6 1.4-4.2 2.6-5.6.2 2 1 3 2 3.4-.4-2.6-.2-5.6.4-8.8z"
        fill={GOLD}
      />
    </>
  );
}

/** Severna: green with a white cross set towards the hoist, edged in deep blue. */
function severna() {
  return (
    <>
      <rect width="60" height="40" fill="#2E8B57" />
      <path d="M17 0v40M0 20h60" stroke="#fff" strokeWidth="9" />
      <path d="M17 0v40M0 20h60" stroke="#1D3557" strokeWidth="4.5" />
    </>
  );
}

/** Talash: amber over sea blue, divided by a white wave, with the white token of the lot in the upper hoist. */
function talash() {
  return (
    <>
      <rect width="60" height="40" fill="#E09F3E" />
      <path d={`${waves(24, 4, 2.6, 60)}V40H0Z`} fill="#fff" />
      <path d={`${waves(27, 4, 2.6, 60)}V40H0Z`} fill="#1F5F8B" />
      <circle cx="14" cy="11" r="6" fill="#fff" />
      <circle
        cx="14"
        cy="11"
        r="3.4"
        fill="none"
        stroke="#1F5F8B"
        strokeWidth="1.2"
      />
    </>
  );
}

/** Kalmira: teal with nine white squares in a three-by-three grid, one of them gold: the ledger and the city in it. */
function kalmira() {
  const cells = [];
  for (let r = 0; r < 3; r++)
    for (let c = 0; c < 3; c++)
      cells.push(
        <rect
          key={`${r}${c}`}
          x={19 + c * 8}
          y={8 + r * 8}
          width="6"
          height="6"
          fill={r === 1 && c === 2 ? GOLD : "#fff"}
        />,
      );
  return (
    <>
      <rect width="60" height="40" fill="#1B998B" />
      {cells}
    </>
  );
}

/** Miroport: the blue of Vania and the crimson of Kastria divided by a white wave, the lake that both share. */
function miroport() {
  return (
    <>
      <rect width="60" height="40" fill="#2F5D8C" />
      <path d={`${waves(20, 3, 4, 60)}V40H0Z`} fill="#fff" />
      <path d={`${waves(23, 3, 4, 60)}V40H0Z`} fill="#8C2F39" />
    </>
  );
}

/* ---- Movement flags: party and organisation flags drawn after real models (DECISIONS, 2026-12-18) ---- */

/** A swastika standing on a point, centred at (cx, cy), drawn upright in a box of side e and turned 45°. */
function swastika(cx: number, cy: number, e: number, fill: string) {
  const w = 0.1875 * e;
  const h = e / 2;
  return (
    <g transform={`translate(${cx} ${cy}) rotate(45)`} fill={fill}>
      <rect x={-w / 2} y={-h} width={w} height={e} />
      <rect x={-h} y={-w / 2} width={e} height={w} />
      <rect x={-w / 2} y={-h} width={h + w / 2} height={w} />
      <rect x={h - w} y={-w / 2} width={w} height={h + w / 2} />
      <rect x={-h} y={h - w} width={h + w / 2} height={w} />
      <rect x={-h} y={-h} width={w} height={h + w / 2} />
    </g>
  );
}

/** The sickle's blade (a crescent opening to the lower right) and handle, in a 48 box. */
const SICKLE = "M13.74 30.28A16 16 0 1 1 41.04 25.47L40.74 21.49A12 12 0 1 0 19.17 25.88Z";

/** The hammer and sickle of the Soviet model in a 48 box at (x, y), `size` wide: the hammer's head at the upper left. */
function hammerSickle(x: number, y: number, size: number, fill: string) {
  return (
    <g transform={`translate(${x} ${y}) scale(${size / 48})`} fill={fill}>
      <path d={SICKLE} />
      <path d="M15.4 28.6L9 38.4" stroke={fill} strokeWidth="4.6" strokeLinecap="round" />
      <g transform="translate(18 19) rotate(-45)">
        <rect x="-7.5" y="-3.25" width="15" height="6.5" rx="0.6" />
        <rect x="-2" y="3" width="4" height="28" rx="1" />
      </g>
    </g>
  );
}

/** International Communist Party: red, with the gold hammer and sickle and an outlined star in the canton, after the Soviet flag. */
function communistCanton() {
  return (
    <>
      <rect width="60" height="40" fill="#CC0000" />
      <path d={star(12.6, 6.2, 5, 3.1, 1.25)} fill="none" stroke="#FFD700" strokeWidth="0.75" />
      {hammerSickle(3.6, 9.2, 18, "#FFD700")}
    </>
  );
}

/** People's War Party (Maoist): red, with a large gold hammer and sickle in the upper hoist, after the Chinese Communist Party's flag. */
function maoistBanner() {
  return (
    <>
      <rect width="60" height="40" fill="#B71C1C" />
      {hammerSickle(3, 2.5, 22, "#F6C343")}
    </>
  );
}

/** Communist Party of Avaratsy: red, with a large gold hammer and sickle in the middle. */
function communistCentre() {
  return (
    <>
      <rect width="60" height="40" fill="#C8102E" />
      {hammerSickle(17, 7, 26, "#F6C343")}
    </>
  );
}

/**
 * Workers' Party of Masovoly: red, with a gold hammer, sickle and writing brush in the middle and the heir's gold star in
 * the upper hoist, after the Workers' Party of Korea; its youth league flies the same on green.
 */
function labourBrush(field: string) {
  const g = "#F2C230";
  return (
    <>
      <rect width="60" height="40" fill={field} />
      <path d={star(7.5, 7.5, 5, 3.6, 1.45)} fill={g} />
      <g transform="translate(17.5 7.5) scale(0.52)" fill={g}>
        <path d={SICKLE} transform="translate(-4 2)" />
        <path d="M11.4 30.6L5 40.4" stroke={g} strokeWidth="4.6" strokeLinecap="round" />
        <rect x="17" y="5" width="14" height="6.5" rx="0.6" />
        <rect x="22" y="11" width="4" height="33" rx="1" />
        <g transform="rotate(32 24 24)">
          <rect x="38.4" y="2" width="2.6" height="34" rx="1" />
          <path d="M39.7 36C37.6 39 37.6 42 39.7 47.5C41.8 42 41.8 39 39.7 36Z" />
        </g>
      </g>
    </>
  );
}

/** National Socialist Tsimarovan Workers' Party: red, a white disc in the middle and a black swastika on a point, after the Nazi party flag. */
function nsParty() {
  return (
    <>
      <rect width="60" height="40" fill="#A3141B" />
      <circle cx="30" cy="20" r="14" fill="#fff" />
      {swastika(30, 20, 18, "#111")}
    </>
  );
}

/** Reich Labour Front: dark red, a white disc and on it a black cogwheel with a swastika at its hub, after the German Labour Front. */
function labourFront() {
  const teeth = Array.from({ length: 12 }, (_, i) => i * 30);
  return (
    <>
      <rect width="60" height="40" fill="#7A1F1F" />
      <circle cx="30" cy="20" r="14" fill="#fff" />
      <g fill="#111">
        {teeth.map((d) => (
          <rect key={d} x="28.4" y="7.6" width="3.2" height="4" transform={`rotate(${d} 30 20)`} />
        ))}
        <circle cx="30" cy="20" r="9.2" />
      </g>
      <circle cx="30" cy="20" r="6.6" fill="#fff" />
      {swastika(30, 20, 8.4, "#111")}
    </>
  );
}

/** Legion of the Archangel Michael: legionary green with a large black triple cross, after the Iron Guard's flag. */
function legionBanner() {
  const at = [-6.6, 0, 6.6].map((d) => 20 + d);
  return (
    <>
      <rect width="60" height="40" fill="#2E5C33" />
      <g fill="#111">
        {at.map((c) => (
          <rect key={`v${c}`} x={c + 10 - 1.4} y="7.4" width="2.8" height="25.2" />
        ))}
        {at.map((c) => (
          <rect key={`h${c}`} x="17.4" y={c - 1.4} width="25.2" height="2.8" />
        ))}
      </g>
    </>
  );
}

/* ---- Alliance flags (M278): the three blocs of Ranova and the nine party internationals ---- */

/** Points on a circle of radius r about (cx, cy), at the given angles in degrees (0 = towards the fly, 90 = down). */
function polar(cx: number, cy: number, r: number, deg: number) {
  const a = (deg * Math.PI) / 180;
  return `${(cx + r * Math.cos(a)).toFixed(2)} ${(cy + r * Math.sin(a)).toFixed(2)}`;
}

/** Secular Accord: red, with a white ring broken into six arcs, the six members round one table with nothing at its centre. */
function secularAccord() {
  const r = 12.4;
  const half = 22.5;
  const arcs = Array.from({ length: 6 }, (_, i) => -90 + i * 60);
  return (
    <>
      <rect width="60" height="40" fill="#C8102E" />
      <g fill="none" stroke="#fff" strokeWidth="3.6">
        {arcs.map((a) => (
          <path key={a} d={`M${polar(30, 20, r, a - half)}A${r} ${r} 0 0 1 ${polar(30, 20, r, a + half)}`} />
        ))}
      </g>
    </>
  );
}

/** Covenant League: deep blue, with a gold seven-pointed star drawn as one unbroken line, the seven states bound by one covenant. */
function covenantLeague() {
  const pts = Array.from({ length: 7 }, (_, i) => polar(30, 20.7, 14.6, -90 + (i * 720) / 7));
  return (
    <>
      <rect width="60" height="40" fill="#0B3A75" />
      <path d={`M${pts.join("L")}Z`} fill="none" stroke={GOLD} strokeWidth="2.6" strokeLinejoin="miter" />
    </>
  );
}

/**
 * Origin Axis: dark red over black parted by a white line, with four white spears spreading from one point on the
 * black, 'lineage' over 'ancestral land' and the four states of one root. Fascist imagery by decision (M278).
 */
function originAxis() {
  const spears = [-39, -13, 13, 39];
  return (
    <>
      <rect width="60" height="40" fill="#6E1712" />
      <rect y="29" width="60" height="11" fill="#111" />
      <rect y="28.2" width="60" height="1.1" fill="#fff" />
      <g fill="#fff">
        {spears.map((a) => (
          <g key={a} transform={`rotate(${a} 30 29)`}>
            <rect x="29.05" y="10" width="1.9" height="19" />
            <path d="M30 4L32.6 10L30 13.2L27.4 10Z" />
          </g>
        ))}
      </g>
    </>
  );
}

/** Conference of Working People's Parties: vermilion, with the gold hammer and sickle inside a gold ring, the one table of its motto. */
function labourConference() {
  return (
    <>
      <rect width="60" height="40" fill="#D4380D" />
      <circle cx="30" cy="20" r="14.4" fill="none" stroke="#F6C343" strokeWidth="2.2" />
      {hammerSickle(19.6, 9.2, 21.6, "#F6C343")}
    </>
  );
}

/** A heraldic rose of five round petals about (cx, cy). */
function rosePetals(cx: number, cy: number, r: number) {
  return Array.from({ length: 5 }, (_, i) => {
    const a = ((-90 + i * 72) * Math.PI) / 180;
    return <circle key={i} cx={cx + r * Math.cos(a)} cy={cy + r * Math.sin(a)} r={r * 0.74} />;
  });
}

/** Federation of Social Democratic Parties: rose red over white, with one rose counterchanged across the two, a single flower on two islands. */
function socialFederation(id: string) {
  const red = "#DB3A6C";
  return (
    <>
      <defs>
        <clipPath id={`${id}-up`}>
          <rect width="60" height="20" />
        </clipPath>
        <clipPath id={`${id}-down`}>
          <rect y="20" width="60" height="20" />
        </clipPath>
      </defs>
      <rect width="60" height="40" fill="#fff" />
      <rect width="60" height="20" fill={red} />
      <g clipPath={`url(#${id}-up)`} fill="#fff">
        {rosePetals(30, 20, 8.6)}
      </g>
      <g clipPath={`url(#${id}-down)`} fill={red}>
        {rosePetals(30, 20, 8.6)}
      </g>
      <circle cx="30" cy="20" r="3.4" fill={GOLD} />
    </>
  );
}

/** Union for Liberty and Constitution: yellow under a deep blue bar, the one law over everyone, with an open book, the constitution anyone may read. */
function liberalUnion() {
  const page = "M30 19.5C26.5 16.6 20.5 16.2 15 18V31.5C20.5 29.7 26.5 30.1 30 33Z";
  return (
    <>
      <rect width="60" height="40" fill="#F2B90F" />
      <rect width="60" height="9" fill="#1B2F6E" />
      <g fill="#1B2F6E">
        <path d={page} transform="translate(-0.9 0)" />
        <path d={page} transform="translate(60.9 0) scale(-1 1)" />
      </g>
    </>
  );
}

/** Union of Christian Democratic and People's Parties: blue, with three arches one inside another rising from the foot, a gold door within two white ones: the person, the family, the community. */
function peopleUnion() {
  return (
    <>
      <rect width="60" height="40" fill="#2F7FC1" />
      <g fill="none" stroke="#fff" strokeWidth="3.4">
        <path d="M12.5 40V24.5A17.5 17.5 0 0 1 47.5 24.5V40" />
        <path d="M19.3 40V24.5A10.7 10.7 0 0 1 40.7 24.5V40" />
      </g>
      <path d="M24.6 40V24.5A5.4 5.4 0 0 1 35.4 24.5V40Z" fill={GOLD} />
    </>
  );
}

/** Green Islands Network: green over sea blue parted by a white wave, with a white river that comes in over the top edge and winds down to the sea. */
function greenNetwork() {
  return (
    <>
      <rect width="60" height="40" fill="#2F8F3A" />
      <path d="M23 -2C23 6.5 36.5 6.5 36.5 14.5C36.5 21.5 27.5 22 27.5 30" fill="none" stroke="#fff" strokeWidth="3.4" />
      <path d={`${waves(29, 3, 2.6, 60)}V40H0Z`} fill="#1C5FA8" />
      <path d={waves(29, 3, 2.6, 60)} fill="none" stroke="#fff" strokeWidth="1.5" />
    </>
  );
}

/** Shura of Muslim Democrats: teal with a white bar at the hoist and eleven white discs in an arc, the seats of a council that read from afar as a crescent. */
function shuraCouncil() {
  const n = 11;
  const R = 13;
  const gap = 1.1;
  const radii = Array.from({ length: n }, (_, i) => 0.95 + 1.25 * Math.sin((Math.PI * i) / (n - 1)));
  // each seat sits one gap from the last, so the arc is evenly beaded whatever the seats' sizes
  const along = radii.map((_, i) => radii.slice(0, i).reduce((sum, r, j) => sum + r + radii[j + 1] + gap, 0));
  const span = along[n - 1] / R;
  const seats = radii.map((r, i) => {
    const a = Math.PI - span / 2 + along[i] / R;
    return { x: 41 + R * Math.cos(a), y: 20 - R * Math.sin(a), r };
  });
  return (
    <>
      <rect width="60" height="40" fill="#0E8C7F" />
      <rect width="12" height="40" fill="#fff" />
      {seats.map((s, i) => (
        <circle key={i} cx={s.x} cy={s.y} r={s.r} fill="#fff" />
      ))}
    </>
  );
}

/** Council of Many Fires: dark earth, with one flame, gold within orange, over two crossed logs of different woods. */
function manyFires() {
  return (
    <>
      <rect width="60" height="40" fill="#33200F" />
      <rect x="17.5" y="30.4" width="25" height="3.4" rx="1.7" fill="#E8D9B5" transform="rotate(13 30 32.1)" />
      <rect x="17.5" y="30.4" width="25" height="3.4" rx="1.7" fill="#B8742A" transform="rotate(-13 30 32.1)" />
      <path
        d="M30.4 4.5C31.8 10 38.6 13.6 38.6 21.4C38.6 26.6 34.9 30.4 30 30.4C25.1 30.4 21.4 26.6 21.4 21.4C21.4 18.2 22.7 15.9 24.3 14C24.7 16.2 25.6 17.5 26.9 18.2C26.3 13 27.7 7.8 30.4 4.5Z"
        fill="#E0802B"
      />
      <path
        d="M30.4 16.4C31.2 19.6 34.4 21.2 34.4 24.9C34.4 27.9 32.5 29.8 30 29.8C27.5 29.8 25.6 27.9 25.6 24.9C25.6 21.4 29.2 20.2 30.4 16.4Z"
        fill="#F6C343"
      />
    </>
  );
}

/** Free Association Correspondence Bureau: black, with a red flap edged in white coming down from the top, the flag as the back of an envelope. */
function correspondenceBureau() {
  return (
    <>
      <rect width="60" height="40" fill="#1C1C1C" />
      <path d="M0 0H60L30 23Z" fill="#C8102E" />
      <path d="M-1 -0.77L30 23L61 -0.77" fill="none" stroke="#fff" strokeWidth="1.3" strokeLinejoin="miter" />
    </>
  );
}

/**
 * Federation of Origin Movements: olive drab, with a white lozenge and on it a black mark, an arrow pointing up whose
 * foot splits into two roots. Fascist imagery by decision (M278).
 */
function originFederation() {
  return (
    <>
      <rect width="60" height="40" fill="#55553A" />
      <path d="M30 3.5L46.5 20L30 36.5L13.5 20Z" fill="#fff" />
      <g fill="none" stroke="#111" strokeWidth="2.7" strokeLinejoin="miter" strokeMiterlimit="6">
        <path d="M30 10.2V28" />
        <path d="M24 17L30 10.6L36 17" />
        <path d="M24 30.4L30 24L36 30.4" />
      </g>
    </>
  );
}

// ── Ilmara (伊尔马拉岛) ──

const UNION_BLUE = "#1466A8";
const UNION_GOLD = "#F2B705";

/**
 * The Ilmaran Union: Union blue, a gold disc at the centre and four white oar blades to the four winds, no blade
 * touching another nor the disc. The blades are the four member states, the gaps the sovereignty each keeps; all four
 * pull towards one centre ('Four oars, one boat'), the disc is the solstice sun of the treaty's day, the blue the sea
 * the four share. `count` three gives the flag of 2012–2026, before Revon joined.
 */
function ilmaranUnion(count = 4) {
  return (
    <>
      <rect width="60" height="40" fill={UNION_BLUE} />
      {oarBlades(30, 20, 1, "#fff", 0, count)}
      <circle cx="30" cy="20" r={OAR_DISC} fill={UNION_GOLD} />
    </>
  );
}

/** Vellamaa: fjord blue, at the hoist a white band with a wavy edge (the ice above the fjords) and on it the gold crown of five pearls, one for each historic province. */
function vellamaa() {
  let edge = "M0 0H17.2";
  for (let i = 0; i < 8; i++) edge += `q${i % 2 ? -1.7 : 1.7} 2.5 0 5`;
  return (
    <>
      <rect width="60" height="40" fill="#1D4E89" />
      <path d={`${edge}H0Z`} fill="#fff" />
      <g
        transform="translate(0.1 11.4) scale(0.36)"
        stroke="#1D4E89"
        strokeWidth="1.7"
        strokeLinejoin="round"
        paintOrder="stroke"
      >
        {pearlCrown("#E8C872", "#1D4E89")}
      </g>
    </>
  );
}

/** Stroomland: polder teal, white and brick red across, 2:1:2, and through the white a thin blue wave, the Vloet; the flag of the 1849 rising. */
function stroomland() {
  return (
    <>
      <rect width="60" height="40" fill="#1F7A6D" />
      <rect y="16" width="60" height="8" fill="#fff" />
      <rect y="24" width="60" height="16" fill="#B5452C" />
      <path d={waves(20, 5, 1.5, 60)} fill="none" stroke="#2A6FB0" strokeWidth="1.5" />
    </>
  );
}

/** Revon: a square of spruce green, fourteen white discs in a ring for the fourteen cantons, and in the ring the vermilion hand of the oath, edged white. */
function revon() {
  const dots = Array.from({ length: 14 }, (_, i) => {
    const a = -Math.PI / 2 + (i * 2 * Math.PI) / 14;
    return <circle key={i} cx={20 + 15 * Math.cos(a)} cy={20 + 15 * Math.sin(a)} r="1.8" fill="#fff" />;
  });
  return (
    <>
      <rect width="40" height="40" fill="#1E5B3A" />
      {dots}
      <g transform="translate(9.2 8.9) scale(0.45)">
        <g stroke="#fff" strokeWidth="3.4" strokeLinejoin="round">
          {oathHand("#fff")}
        </g>
        {oathHand("#C6362C")}
      </g>
    </>
  );
}

/** Valkenoord: crimson over black, and across both the gold falcon displayed, the arms of the House of Valken. */
function valkenoord() {
  return (
    <>
      <rect width="60" height="20" fill="#8E1B2D" />
      <rect y="20" width="60" height="20" fill="#1A1A1A" />
      <g transform="translate(12.5 2.2) scale(0.73)">{falconDisplayed("#D9A62E", "#8E1B2D")}</g>
    </>
  );
}

/** Every design by its name: the names are the definition's (schema/enums.json flag_design), so one without a drawing,
 * or a drawing under a name the definition does not list, does not compile. */
export const NATION_FLAGS: Record<FlagDesign, NationFlag> = {
  communist_canton: { w: 60, h: 40, draw: communistCanton },
  maoist_banner: { w: 60, h: 40, draw: maoistBanner },
  communist_centre: { w: 60, h: 40, draw: communistCentre },
  labour_brush: { w: 60, h: 40, draw: () => labourBrush("#B3171F") },
  labour_brush_green: { w: 60, h: 40, draw: () => labourBrush("#1F6E43") },
  ns_party: { w: 60, h: 40, draw: nsParty },
  labour_front: { w: 60, h: 40, draw: labourFront },
  legion_banner: { w: 60, h: 40, draw: legionBanner },
  secular_accord: { w: 60, h: 40, draw: secularAccord },
  covenant_league: { w: 60, h: 40, draw: covenantLeague },
  origin_axis: { w: 60, h: 40, draw: originAxis },
  labour_conference: { w: 60, h: 40, draw: labourConference },
  social_federation: { w: 60, h: 40, draw: socialFederation },
  liberal_union: { w: 60, h: 40, draw: liberalUnion },
  people_union: { w: 60, h: 40, draw: peopleUnion },
  green_network: { w: 60, h: 40, draw: greenNetwork },
  shura_council: { w: 60, h: 40, draw: shuraCouncil },
  many_fires: { w: 60, h: 40, draw: manyFires },
  correspondence_bureau: { w: 60, h: 40, draw: correspondenceBureau },
  origin_federation: { w: 60, h: 40, draw: originFederation },
  ambohara: { w: 60, h: 40, draw: ambohara },
  avaratsy: { w: 60, h: 40, draw: avaratsy },
  masovoly: { w: 60, h: 30, draw: masovoly },
  tsimarovo: { w: 60, h: 40, draw: tsimarovo },
  kabola: { w: 60, h: 40, draw: kabola },
  menavaly: { w: 60, h: 40, draw: menavaly },
  sahiliya: { w: 60, h: 40, draw: sahiliya },
  jabaliya: { w: 60, h: 40, draw: jabaliya },
  alatsina: { w: 60, h: 40, draw: alatsina },
  faniry: { w: 60, h: 40, draw: faniry },
  tsiala: { w: 60, h: 40, shape: SWALLOWTAIL, draw: tsiala },
  dawn: { w: 60, h: 40, shape: PENNANT, draw: dawn },
  ambovy: { w: 60, h: 40, draw: ambovy },
  isoka: { w: 60, h: 40, draw: isoka },
  lohavato: { w: 60, h: 40, draw: lohavato },
  belova: { w: 60, h: 40, draw: belova },
  nusira: { w: 60, h: 40, draw: nusira },
  miraka: { w: 60, h: 40, draw: miraka },
  saraka: { w: 60, h: 40, draw: saraka },
  katora: { w: 60, h: 40, draw: katora },
  varona: { w: 60, h: 40, shape: TONGUES, draw: varona },
  samay: { w: 60, h: 40, draw: samay },
  mahavelo: { w: 60, h: 40, draw: mahavelo },
  inara: { w: 60, h: 40, draw: inara },
  ambaro: { w: 60, h: 40, draw: ambaro },
  tendro: { w: 40, h: 60, shape: GONFALON, draw: tendro },
  heng: { w: 60, h: 40, draw: heng },
  archangel: { w: 60, h: 40, draw: archangel },
  unsurpassed_dharma: { w: 60, h: 40, draw: unsurpassedDharma },
  golden_sun: { w: 60, h: 40, draw: goldenSun },
  united_republic: { w: 60, h: 40, draw: unitedRepublic },
  china: { w: 60, h: 40, draw: china },
  usa: { w: 76, h: 40, draw: usa },
  vania: { w: 60, h: 40, draw: vania },
  kastria: { w: 60, h: 40, draw: kastria },
  trivale: { w: 60, h: 40, draw: trivale },
  severna: { w: 60, h: 40, draw: severna },
  talash: { w: 60, h: 40, draw: talash },
  kalmira: { w: 60, h: 40, draw: kalmira },
  miroport: { w: 60, h: 40, draw: miroport },
  ilmaran_union: { w: 60, h: 40, draw: () => ilmaranUnion() },
  ilmaran_union_2012: { w: 60, h: 40, draw: () => ilmaranUnion(3) },
  vellamaa: { w: 60, h: 40, draw: vellamaa },
  stroomland: { w: 60, h: 40, draw: stroomland },
  revon: { w: 40, h: 40, draw: revon },
  valkenoord: { w: 60, h: 40, draw: valkenoord },
};

/** Whether a flag named by a card is one of these designs (else it is a territory's, src/lib/flags.tsx). */
export const isFlagDesign = (name: FlagDesign | TerritoryFlag): name is FlagDesign => name in NATION_FLAGS;
