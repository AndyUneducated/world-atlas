/**
 * The devices of Ilmara (伊尔马拉岛): the Union's four oars, the pearl crown of Vellamaa, the oath hand of Revon and
 * the falcon of Valkenoord, each drawn once and used three ways: on the hand-drawn flags in nationFlags.tsx, as
 * charges for city, party and organisation flags (registered in chargesHeraldic.tsx) and on the licence plate band
 * (plateMarks.tsx). With them the charges the island's towns needed and the library lacked: a rocket, a windmill and
 * a hot spring. Charge format as in charges.tsx: white on a 48×48 box, `cut` where the field shows through.
 */
import type { ReactNode } from "react";

const W = "#fff";
type Draw = (cut: string) => ReactNode;

/**
 * One oar standing to the north of the origin: a short length of its shaft from 6.2 out, then the blade, square
 * shoulders, nearly straight sides and a blunt rounded tip at 17.2. Units are those of a 60×40 flag.
 */
export const OAR_BLADE =
  "M-0.5 -6.2V-10.1C-0.5 -10.9 -1.95 -11 -2.05 -12.2L-2.25 -15.6C-2.25 -16.7 -1.3 -17.2 0 -17.2C1.3 -17.2 2.25 -16.7 2.25 -15.6L2.05 -12.2C1.95 -11 0.5 -10.9 0.5 -10.1V-6.2Z";
/** The radius of the disc the four blades pull towards, in the same units. */
export const OAR_DISC = 4.5;

/**
 * Four blades to the four winds round (cx, cy), none touching another nor the centre. `edge` grows each blade by
 * that much all round (a fimbriation, or the bed the blades lie on).
 */
export function oarBlades(
  cx: number,
  cy: number,
  scale: number,
  fill: string,
  edge = 0,
  count = 4,
): ReactNode {
  return (
    <g
      transform={`translate(${cx} ${cy}) scale(${scale})`}
      fill={fill}
      stroke={edge ? fill : "none"}
      strokeWidth={edge * 2}
      strokeLinejoin="round"
    >
      {Array.from({ length: count }, (_, i) => (
        <path key={i} d={OAR_BLADE} transform={`rotate(${(i * 360) / count})`} />
      ))}
    </g>
  );
}

const OAR_SCALE = 22.6 / 17.2;

/** Vellamaa's crown: a circlet and five points, a pearl on each, the middle one highest. */
export const CROWN_BODY =
  "M8.6 31L9.4 19.6L13.4 25.4L17 16.6L20.6 24.6L24 13.6L27.4 24.6L31 16.6L34.6 25.4L38.6 19.6L39.4 31Z";
export const CROWN_PEARLS: readonly (readonly [number, number, number])[] = [
  [9.6, 16.6, 2.5],
  [17, 13.2, 2.6],
  [24, 9.8, 2.9],
  [31, 13.2, 2.6],
  [38.4, 16.6, 2.5],
];
export function pearlCrown(fill: string, cut?: string): ReactNode {
  return (
    <>
      <path d={CROWN_BODY} fill={fill} />
      <rect x="8" y="32.6" width="32" height="5.6" rx="1.3" fill={fill} />
      {CROWN_PEARLS.map(([x, y, r]) => (
        <circle key={x} cx={x} cy={y} r={r} fill={fill} />
      ))}
      {cut && (
        <g fill={cut}>
          <circle cx="16" cy="35.4" r="1.1" />
          <circle cx="24" cy="35.4" r="1.1" />
          <circle cx="32" cy="35.4" r="1.1" />
        </g>
      )}
    </>
  );
}

/**
 * Valkenoord's falcon displayed: long pointed wings raised, the head turned to the hoist, a fanned tail and the
 * bells on its legs that tell a falcon from an eagle.
 */
const FALCON_WING =
  "M21.4 15.6C16.4 13.8 10.6 9.4 4.4 2.4C3 5.4 3 8.4 4.2 11L7.6 10.6C5.2 12.8 4.4 15.6 5 18.4L8.4 17.2C6.6 19.6 6.2 22.2 7 24.8L10.2 23C9 25.4 9 27.8 10.2 30L13 27.4C12.4 29.6 12.8 31.6 14.2 33.2L16.6 29.8C16.6 31.4 17.2 32.8 18.2 33.8L21 27.6Z";
export function falconDisplayed(fill: string, cut?: string): ReactNode {
  return (
    <g fill={fill}>
      <path d={FALCON_WING} />
      <path d={FALCON_WING} transform="translate(48 0) scale(-1 1)" />
      {/* body, neck and head with its hooked beak turned to the hoist */}
      <path d="M24 12.4C27.6 14.6 28.4 22.6 26.8 30.4H21.2C19.6 22.6 20.4 14.6 24 12.4Z" />
      <path d="M27.4 9.6A3.7 3.7 0 0 0 20.6 7.6L15.8 9.2C17.6 9.6 18.6 10.4 18.4 12.2L20.4 11.2A3.7 3.7 0 0 0 27.4 9.6Z" />
      {/* tail */}
      <path d="M21.6 30L18.4 41.6L21.6 40.2L24 44.6L26.4 40.2L29.6 41.6L26.4 30Z" />
      {/* legs, talons and bells */}
      <path
        d="M21 30.6L16.8 35.4M27 30.6L31.2 35.4"
        stroke={fill}
        strokeWidth="1.7"
        strokeLinecap="round"
        fill="none"
      />
      <path
        d="M16.6 35.6L13.2 36.2M16.6 35.6L14.4 38.8M16.6 35.6L17.2 39.2M31.4 35.6L34.8 36.2M31.4 35.6L33.6 38.8M31.4 35.6L30.8 39.2"
        stroke={fill}
        strokeWidth="1.1"
        strokeLinecap="round"
        fill="none"
      />
      <circle cx="19.4" cy="34.6" r="1.3" />
      <circle cx="28.6" cy="34.6" r="1.3" />
      {cut && <circle cx="22.6" cy="9" r="0.8" fill={cut} />}
    </g>
  );
}

/**
 * Revon's oath hand: a right hand raised palm outward, the thumb and the first two fingers up and the other two
 * folded, as the seven valleys swore in 1356 and as the cantons still vote.
 */
export function oathHand(fill: string): ReactNode {
  return (
    <g fill={fill}>
      {/* middle and index fingers */}
      <rect x="19.3" y="3.6" width="5.1" height="24" rx="2.5" />
      <rect x="25" y="5.4" width="5.1" height="22" rx="2.5" />
      {/* ring and little fingers, folded */}
      <rect x="13.6" y="18.4" width="5.1" height="9" rx="2.5" />
      <rect x="8.4" y="20.6" width="4.7" height="8" rx="2.3" />
      {/* thumb */}
      <path d="M30.4 27.6L36.2 17.4A2.5 2.5 0 0 1 40.6 19.8L35.4 31.6Z" />
      {/* palm */}
      <path d="M8.4 24.6H30.6L35.6 30.4C35.2 35.4 32.4 38.4 30.4 39.6H13.4C10.4 37.6 8.4 34 8.4 29.6Z" />
      {/* cuff */}
      <rect x="12.6" y="40.8" width="18.6" height="4.4" rx="1" />
    </g>
  );
}

export const ILMARA_CHARGES: Record<string, Draw> = {
  /** The Union's oars alone: four blades to the four winds, the centre left open. */
  union_oars: () => oarBlades(24, 24, OAR_SCALE, W),
  /** The bed the Union's oars lie on where the field is light: the disc at the centre and a wider shadow of each blade. */
  union_oars_ground: () => (
    <>
      {oarBlades(24, 24, OAR_SCALE, W, 0.62)}
      <circle cx="24" cy="24" r={OAR_DISC * OAR_SCALE} fill={W} />
    </>
  ),
  /** The pearl crown of Vellamaa. */
  pearl_crown: (cut) => pearlCrown(W, cut),
  /** The falcon of Valkenoord, displayed. */
  falcon_displayed: (cut) => falconDisplayed(W, cut),
  /** The oath hand of Revon. */
  oath_hand: () => oathHand(W),
  /** A rocket standing on its fire: Sterrenhoek's launch site. */
  rocket: (cut) => (
    <g fill={W}>
      <path d="M24 2.6C29.4 8 30.8 15.4 30.8 22V33.4H17.2V22C17.2 15.4 18.6 8 24 2.6Z" />
      <path d="M16.2 24.6L9.6 38H16.2ZM31.8 24.6L38.4 38H31.8Z" />
      <path d="M20.6 34.6H27.4L28.6 38H19.4Z" />
      <path d="M20.4 39.4C20.8 42.6 22.8 44 24 46.6C25.2 44 27.2 42.6 27.6 39.4Z" />
      <circle cx="24" cy="17" r="2.9" fill={cut} />
      <rect x="17.2" y="26.6" width="13.6" height="1.5" fill={cut} />
    </g>
  ),
  /** A polder windmill, its four sails a little off the upright. */
  windmill: (cut) => (
    <g fill={W}>
      <path d="M18.4 44L21 23H27L29.6 44Z" />
      <path d="M20 23.6C20.6 19.4 22.2 17.4 24 17.4S27.4 19.4 28 23.6Z" />
      <rect x="15.6" y="32.4" width="16.8" height="1.7" rx="0.6" />
      <rect x="12" y="43.6" width="24" height="2" rx="0.8" />
      <rect x="22.4" y="37.6" width="3.2" height="6" rx="1.2" fill={cut} />
      {[24, 114, 204, 294].map((a) => (
        <g key={a} transform={`rotate(${a} 24 20)`}>
          <rect x="23.25" y="1.6" width="1.5" height="18.4" />
          <path
            d="M25.2 3h4.4v12.4h-4.4zM25.2 7.1h4.4M25.2 11.2h4.4M27.4 3v12.4"
            fill="none"
            stroke={W}
            strokeWidth="1"
          />
        </g>
      ))}
      <circle cx="24" cy="20" r="1.9" />
    </g>
  ),
  /** A hot spring breaking from the ground: a column of water, its head of steam and the drops it throws. */
  geyser: (cut) => (
    <g fill={W}>
      <path d="M21.8 40.6C22.6 31 22 23.6 19.8 18.4C18.2 15 14.8 14.8 13.4 18C10.2 12.4 14.6 6.6 19.6 9.4C20.2 3.4 27.8 3.4 28.4 9.4C33.4 6.6 37.8 12.4 34.6 18C33.2 14.8 29.8 15 28.2 18.4C26 23.6 25.4 31 26.2 40.6Z" />
      <path d="M8 45.4C11.6 40.6 17 40 21 40.2H27C31 40 36.4 40.6 40 45.4Z" />
      <circle cx="9.6" cy="23.4" r="1.7" />
      <circle cx="38.4" cy="23.4" r="1.7" />
      <circle cx="12.8" cy="29.6" r="1.4" />
      <circle cx="35.2" cy="29.6" r="1.4" />
      <path d="M24 13.6C25.8 16 26.6 17.6 26.6 19.4A2.6 2.6 0 0 1 21.4 19.4C21.4 17.6 22.2 16 24 13.6Z" fill={cut} />
    </g>
  ),
};
