import type { ReactNode } from "react";
import { MOTIFS } from "./emblems";

/**
 * Flag charges: the symbols on city flags, drawn in white on a 48×48 box like the emblem motifs.
 * `cut` is drawn where the field shows through; a flag paints the white in the charge's tincture.
 */

const W = "#fff";
const stroke = (width: number) => ({ fill: "none", stroke: W, strokeWidth: width, strokeLinecap: "round", strokeLinejoin: "round" }) as const;

const polar = (deg: number, r: number, cx = 24, cy = 24): [number, number] => {
  const a = (deg * Math.PI) / 180;
  return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
};

function starPath(n: number, outer: number, inner: number, cx = 24, cy = 24, turn = -90) {
  const pts = Array.from({ length: n * 2 }, (_, k) => polar(turn + (k * 180) / n, k % 2 ? inner : outer, cx, cy));
  return `M${pts.map((p) => p.map((v) => v.toFixed(2)).join(" ")).join("L")}Z`;
}

function hammer(angle: number) {
  return (
    <g transform={`rotate(${angle} 24 24)`}>
      <rect x="22.6" y="9" width="2.8" height="31" rx="1.2" fill={W} />
      <path d="M16 6.5h16l-1.2 6.5H17.2z" fill={W} />
    </g>
  );
}

const NEW: Record<string, (cut: string) => ReactNode> = {
  star8: () => <path d={starPath(8, 17, 7.4)} fill={W} />,
  star4: () => (
    <g fill={W}>
      <path d={starPath(4, 18, 4.2)} />
      <path d={starPath(4, 9, 2.6, 24, 24, -45)} />
    </g>
  ),
  /** A longship's stem rising into a dragon's head, maned down the neck, with the shield row along the hull. */
  prow: (cut) => (
    <g>
      <path d="M2.5 33.5H24c4.4 0 7-2.6 7-7V18h7.5v9c0 8.6-6 14.5-14.5 14.5H5.5z" fill={W} />
      <path d="M31 18.5C30.6 11.6 32.6 7.4 37 6.2l10 .9-6.2 2.7 5.8 3.6-7.6-.6c-.8 1.8-.8 3.8-.5 5.7z" fill={W} />
      <path d="M33.6 7.2l-3.4-4.8 5.4 3.6z" fill={W} />
      <circle cx="37.6" cy="9.1" r="1" fill={cut} />
      <path d="M31 22.5h7.5M31 27h7.2" stroke={cut} strokeWidth="0.9" />
      {[7.5, 13.5, 19.5, 25.3].map((x) => (
        <g key={x}>
          <circle cx={x} cy="37.4" r="2.5" fill={cut} />
          <circle cx={x} cy="37.4" r="0.8" fill={W} />
        </g>
      ))}
    </g>
  ),
  /** Two longship steering oars crossed, blades down. */
  rudder: (cut) => {
    const oar = (angle: number) => (
      <g transform={`rotate(${angle} 24 24)`}>
        <rect x="22.7" y="2.5" width="2.6" height="28" rx="1.2" fill={W} />
        <path d="M24 24.5c3.8 1.6 4.8 6.6 4.5 11.2-.3 4-1.8 7-4.5 8.3-2.7-1.3-4.2-4.3-4.5-8.3-.3-4.6.7-9.6 4.5-11.2z" fill={W} />
        <path d="M24 29v11" stroke={cut} strokeWidth="0.9" strokeLinecap="round" />
        <path d="M20.6 6.5h6.8" stroke={W} strokeWidth="2.6" strokeLinecap="round" />
      </g>
    );
    return (
      <g>
        {oar(-34)}
        <g transform="rotate(34 24 24)">
          <rect x="21.7" y="2.5" width="4.6" height="28" fill={cut} />
        </g>
        {oar(34)}
      </g>
    );
  },
  /** A Tavrunaq frame drum held up by its handle, seen from a little below its rim, a stepped diamond painted on the skin. */
  frame_drum: (cut) => (
    <g>
      <path d="M5 17v4.5a19 12 0 0 0 38 0V17z" fill={W} />
      <ellipse cx="24" cy="17" rx="19" ry="12" fill={W} />
      <ellipse cx="24" cy="17" rx="19" ry="12" fill="none" stroke={cut} strokeWidth="1.1" />
      <ellipse cx="24" cy="17" rx="15.6" ry="9.4" fill="none" stroke={cut} strokeWidth="1" />
      <path d="M24 10.2L32.6 17 24 23.8 15.4 17z" fill={cut} />
      <path d="M24 13.4L28.6 17 24 20.6 19.4 17z" fill={W} />
      <path d="M24 15.6L25.8 17 24 18.4 22.2 17z" fill={cut} />
      <rect x="21.8" y="32" width="4.4" height="12.5" rx="1.6" fill={W} />
      <path d="M21.8 35.4h4.4M21.8 37.8h4.4" stroke={cut} strokeWidth="0.9" />
      <path d="M34 45l9.5-11.5" stroke={W} strokeWidth="2.4" strokeLinecap="round" />
      <circle cx="43.8" cy="33.2" r="2.3" fill={W} />
    </g>
  ),
  /** Houses standing in a ring round a round green: the commune's ring of homes and its assembly ground. */
  ring_homes: (cut) => (
    <g>
      {Array.from({ length: 8 }, (_, k) => {
        const [x, y] = polar(k * 45 - 90, 16.5);
        return (
          <g key={k} transform={`translate(${(x - 24).toFixed(2)} ${(y - 24).toFixed(2)})`}>
            <path d="M20.2 27.6v-4.8L24 19.4l3.8 3.4v4.8z" fill={W} />
            <rect x="23" y="24.6" width="2" height="3" fill={cut} />
          </g>
        );
      })}
      <circle cx="24" cy="24" r="7.4" fill="none" stroke={W} strokeWidth="2" />
      <circle cx="24" cy="24" r="3.2" fill={W} />
    </g>
  ),
  /** An observatory: a domed drum with its shutter open. */
  observatory: (cut) => (
    <g>
      <path d="M10 28a14 14 0 0 1 28 0z" fill={W} />
      <rect x="12" y="29.5" width="24" height="11" fill={W} />
      <path d="M21.8 14.2h4.4V28h-4.4z" fill={cut} />
      <rect x="21.5" y="33" width="5" height="7.5" fill={cut} />
      <path d="M5 43h38" stroke={W} strokeWidth="2.4" strokeLinecap="round" />
    </g>
  ),
  /** Three salt crystals, cubes seen from a corner. */
  salt: (cut) => (
    <g>
      {[
        [24, 13.5],
        [14.5, 30],
        [33.5, 30],
      ].map(([x, y]) => (
        <g key={x}>
          <path d={`M${x} ${y - 9}l8.2 4.7v9.6L${x} ${y + 9.9}l-8.2-4.7v-9.6z`} fill={W} />
          <path d={`M${x - 8.2} ${y - 4.3}L${x} ${y + 0.4}l8.2-4.7M${x} ${y + 0.4}v9.5`} fill="none" stroke={cut} strokeWidth="1.3" strokeLinejoin="round" />
        </g>
      ))}
    </g>
  ),
  /** Steam rising from a spring. */
  steam: () => (
    <g>
      {[15, 24, 33].map((x, i) => (
        <path key={x} d={`M${x} 29c-3.4-3.6-3.4-6.6 0-9.6s3.4-6.2 0-9.8`} {...stroke(i === 1 ? 3 : 2.6)} transform={i === 1 ? "translate(0 -2.5)" : undefined} />
      ))}
      <path d="M5.5 35.5c3.1-2.4 6.2-2.4 9.3 0s6.2 2.4 9.2 0 6.2-2.4 9.2 0 6.2 2.4 9.3 0" {...stroke(2.6)} />
      <path d="M11 41.5c2.2-1.6 4.4-1.6 6.6 0s4.4 1.6 6.4 0 4.4-1.6 6.4 0 4.4 1.6 6.6 0" {...stroke(2.2)} />
    </g>
  ),
  /** Basalt columns, the sea cliff of a lava shore. */
  basalt: (cut) => (
    <g>
      {[
        [6.5, 22],
        [14.5, 13],
        [22.5, 7.5],
        [30.5, 15],
        [38.5, 24.5],
      ].map(([x, top]) => (
        <path key={x} d={`M${x} ${top + 2}l3.5-2 3.5 2V41h-7z`} fill={W} />
      ))}
      <path d="M4 42h40" stroke={W} strokeWidth="2" strokeLinecap="round" />
      {[22, 13, 7.5, 15, 24.5].map((top, i) => (
        <path key={i} d={`M${6.5 + i * 8} ${top + 7}h7`} stroke={cut} strokeWidth="1.1" />
      ))}
    </g>
  ),
  /** A whale's flukes rising from the sea. */
  whaletail: () => (
    <g>
      <path
        d="M24 31.5c-1-5.6-2.6-10.6-6-13.6-3.4-3-8.6-3.8-13.5-2.2 1.4-3.6 5.4-6.6 10.2-6.6 4.6 0 7.8 2.6 9.3 6.4 1.5-3.8 4.7-6.4 9.3-6.4 4.8 0 8.8 3 10.2 6.6-4.9-1.6-10.1-.8-13.5 2.2-3.4 3-5 8-6 13.6z"
        fill={W}
      />
      <path d="M21.6 27h4.8l.6 8h-6z" fill={W} />
      <path d="M5 37.5c3.2-2.4 6.4-2.4 9.6 0s6.2 2.4 9.4 0 6.2-2.4 9.4 0 6.4 2.4 9.6 0" {...stroke(2.4)} />
    </g>
  ),
  /** A kayak and its paddler on the swell. */
  kayak: () => (
    <g>
      <path d="M3.5 29.5c6.5 2.4 13.4 3.4 20.5 3.4s14-1 20.5-3.4c-6-3-13-4.4-20.5-4.4S9.5 26.5 3.5 29.5z" fill={W} />
      <circle cx="24" cy="15" r="3.2" fill={W} />
      <path d="M20.2 26.5c0-5 1.6-7.8 3.8-7.8s3.8 2.8 3.8 7.8z" fill={W} />
      <path d="M11 31L37 14" {...stroke(2)} />
      <path d="M8.2 32.8l4.6-2.9-1.2-2.7-4.8 3.1zM39.8 12.2l-4.6 2.9 1.2 2.7 4.8-3.1z" fill={W} />
      <path d="M5 39c3.2-2 6.4-2 9.6 0s6.2 2 9.4 0 6.2-2 9.4 0 6.4 2 9.6 0" {...stroke(2)} />
    </g>
  ),
  flame: (cut) => (
    <g>
      <path d="M24 4.5c2 6 9.8 10.5 11.6 18.6C37.4 31.6 31.8 41 24 41s-13.4-9.4-11.6-17.9c.9-4.4 3.6-7.4 6.4-9.8-.2 3.8.8 6.6 2.6 8.2C21.2 15.6 21.6 9.6 24 4.5z" fill={W} />
      <path d="M24 22.5c1.4 3.4 5.4 5.6 5.4 10 0 4-2.6 6.4-5.4 6.4s-5.4-2.4-5.4-6.4c0-2.6 1.4-4.4 2.8-5.6.2 1.8.8 2.8 1.6 3.4.2-2.8.2-5.4 1-7.8z" fill={cut} />
    </g>
  ),
  /** Islands on the open sea. */
  isles: () => (
    <g>
      <path d="M3.5 32.5L14 17l6.2 9 4.8-5 7 11.5z" fill={W} />
      <path d="M29.5 32.5l7.5-10 7.5 10z" fill={W} />
      <path d="M4 37c3.3-2.2 6.6-2.2 9.9 0s6.4 2.2 9.6 0 6.4-2.2 9.6 0 6.6 2.2 9.9 0" {...stroke(2.4)} />
      <path d="M10 42.5c2.3-1.4 4.6-1.4 6.9 0s4.6 1.4 7 0 4.6-1.4 6.9 0 4.6 1.4 7 0" {...stroke(1.8)} />
    </g>
  ),
  /** A hexagon round the pole star: the vault and the exchange. */
  hexstar: () => {
    const hex = Array.from({ length: 6 }, (_, k) => polar(k * 60 - 90, 18).map((v) => v.toFixed(2)).join(" "));
    return (
      <g>
        <path d={`M${hex.join("L")}Z`} {...stroke(3)} />
        <path d={starPath(4, 11.5, 3)} fill={W} />
      </g>
    );
  },
  key: (cut) => (
    <g fill={W}>
      <circle cx="24" cy="11.5" r="7.4" />
      <circle cx="24" cy="11.5" r="3.4" fill={cut} />
      <rect x="22.2" y="17.5" width="3.6" height="24" rx="1" />
      <path d="M25.8 30.5h6.8v3.8h-3.2v3h3.2v3.8h-6.8z" />
    </g>
  ),
  anvil: (cut) => (
    <g fill={W}>
      <path d="M4.5 13.5h27.5c5.8 0 9.8 1.6 11.5 4.6-4.2.4-7.6 1.8-9.6 4.6-1.6 2.4-2.6 4.4-6 4.4h-1.8v4.5h-8.2v-4.5h-2.4c-5.2 0-9-3.4-11-9.6z" />
      <path d="M13 35.5h22l2.5 5.5H10.5z" />
      <rect x="19" y="31" width="10" height="5" />
      <path d="M8 17h22" stroke={cut} strokeWidth="1.1" strokeOpacity="0.6" />
    </g>
  ),
  /** A young shoot from tilled ground. */
  sprout: () => (
    <g>
      <path d="M24 38V18" {...stroke(2.8)} />
      <path d="M24 25c-1.2-6.6-6-10.4-13.5-10.2.6 7.4 5.6 11.4 13.5 10.2z" fill={W} />
      <path d="M24 20.5c.6-7.6 5.6-12.4 14-13 0 8.2-5.2 13.2-14 13z" fill={W} />
      <path d="M6 38h36M10.5 43h27" {...stroke(2.6)} />
    </g>
  ),
  tower: (cut) => (
    <g>
      <path d="M12 42V16.5h-2V7h5v3.6h3.6V7h4.6v3.6h1.6V7h4.6v3.6h3.6V7h5v9.5h-2V42z" fill={W} />
      <path d="M19.5 42V33a4.5 4.5 0 0 1 9 0v9z" fill={cut} />
      <rect x="22.4" y="20" width="3.2" height="6" rx="1.6" fill={cut} />
      <path d="M12 16.5h24" stroke={cut} strokeWidth="1.1" />
    </g>
  ),
  /** An outrigger boat under a crab-claw sail. */
  boat: (cut) => (
    <g>
      <path d="M24 6c7.4 5.4 11.2 12.6 11.6 21.5H24.8L24 6z" fill={W} />
      <path d="M22.6 9c-4.6 5.6-7.4 11.8-8 18.5h8z" fill={W} />
      <path d="M5.5 30h37c-2.6 5-8 7.4-18.5 7.4S8.1 35 5.5 30z" fill={W} />
      <path d="M12 40.5h24" {...stroke(2.2)} />
      <path d="M15.5 37v3.5M32.5 37v3.5" {...stroke(1.6)} />
      <path d="M24 9v18.5" stroke={cut} strokeWidth="1.1" />
    </g>
  ),
  /** A pearl in an open scallop shell. */
  pearl: (cut) => {
    const n = 7;
    const at = (k: number) => -155 + (k * 130) / n;
    let d = `M${polar(at(0), 25, 24, 43).join(" ")}`;
    for (let k = 0; k < n; k++) {
      const [x, y] = polar(at(k + 1), 25, 24, 43);
      d += `A3.4 3.4 0 0 1 ${x.toFixed(2)} ${y.toFixed(2)}`;
    }
    return (
      <g>
        <path d={`${d}L24 43Z`} fill={W} />
        {Array.from({ length: n - 1 }, (_, k) => {
          const [x, y] = polar(at(k + 1), 23.5, 24, 43);
          return <path key={k} d={`M24 41L${x.toFixed(2)} ${y.toFixed(2)}`} stroke={cut} strokeWidth="1" />;
        })}
        <path d="M17.5 39.5h13l1.5 4.5H16z" fill={W} />
        <circle cx="24" cy="28" r="7.6" fill={cut} />
        <circle cx="24" cy="28" r="6.2" fill={W} />
        <path d="M20.8 25.6a3.8 3.8 0 0 1 3.4-1.9" stroke={cut} strokeWidth="1.1" fill="none" strokeLinecap="round" />
      </g>
    );
  },
  /** A pepper vine: a sprig with its hanging cluster of berries. */
  pepper: () => (
    <g>
      <path d="M24 5c0 9-3 16-1 24s.4 12-1 14" {...stroke(2.2)} />
      <path d="M23.6 13c3.6-5.4 9.6-7 15.4-5.4-2.2 6-7.8 9-15.4 5.4z" fill={W} />
      <path d="M23 21.5c-3.8-5-9.6-6.4-15-4.6 2.4 5.6 7.8 8.4 15 4.6z" fill={W} />
      {[
        [27, 24],
        [30, 27.5],
        [26.6, 28.4],
        [29.6, 31.8],
        [26.4, 32.8],
        [28.8, 36.2],
        [26, 37.4],
      ].map(([x, y]) => (
        <circle key={`${x}-${y}`} cx={x} cy={y} r="2.1" fill={W} />
      ))}
      <path d="M24 22.5c1.6.6 3 1.2 3.6 1.4" {...stroke(1.4)} />
    </g>
  ),
  /** Hammer and pick crossed, the old sign of mining. */
  mining: () => (
    <g>
      {hammer(42)}
      {hammer(-42)}
    </g>
  ),
  antlers: () => (
    <g {...stroke(2.6)}>
      <path d="M21 40c-1.4-6-4.6-10-9-13.4-3.2-2.4-4.8-6.4-4-11.6M12 26.6c-2.6-.4-5-.2-7.4.6M10 21c2-2.6 2.4-5.4 1.8-8.6M8.4 16.6c-1.6-1.6-2.4-3.6-2.4-6" />
      <path d="M27 40c1.4-6 4.6-10 9-13.4 3.2-2.4 4.8-6.4 4-11.6M36 26.6c2.6-.4 5-.2 7.4.6M38 21c-2-2.6-2.4-5.4-1.8-8.6M39.6 16.6c1.6-1.6 2.4-3.6 2.4-6" />
      <path d="M21 40h6" />
    </g>
  ),
  /** Three peaks with a star over them. */
  peaks_star: (cut) => (
    <g>
      <path d="M3.5 41L15 22.5l5 7.4 4-6.6 3.6 5.4L33 20l11.5 21z" fill={W} />
      <path d="M12.4 26.6l2.6 1.6 2-2M30.4 24.2l2.6 1.6 2.2-2" fill="none" stroke={cut} strokeWidth="1.3" strokeLinejoin="round" />
      <path d={starPath(8, 8.2, 3.5, 24, 10)} fill={W} />
    </g>
  ),
  /** Two chain links, each passing through the other. */
  links: (cut) => {
    const halo = { fill: "none", stroke: cut, strokeWidth: 8, strokeLinecap: "butt" } as const;
    const over = "M21.22 17.11A7 7 0 0 1 26.06 20.5";
    return (
      <g transform="rotate(-32 24 24)">
        <rect x="6" y="17" width="21" height="14" rx="7" {...stroke(4)} />
        <rect x="21" y="17" width="21" height="14" rx="7" {...halo} />
        <rect x="21" y="17" width="21" height="14" rx="7" {...stroke(4)} />
        <path d={over} {...halo} />
        <path d={over} {...stroke(4)} strokeLinecap="butt" />
      </g>
    );
  },
  /** A speaking trumpet with its sound going out. */
  horn: () => (
    <g>
      <path d="M5 20.5h7l19-10.5v28L12 27.5H5z" fill={W} />
      <rect x="31" y="8.5" width="4.2" height="31" rx="1.6" fill={W} />
      <path d="M13.5 27.5l3 9.5h4.4l-2-8z" fill={W} />
      <path d="M39.5 17.5c1.8 1.9 2.8 4 2.8 6.5s-1 4.6-2.8 6.5M43.5 13.5c2.8 3 4 6.4 4 10.5s-1.2 7.5-4 10.5" {...stroke(2.2)} />
    </g>
  ),
  /** Angle brackets round a slash, the sign of source code. */
  brackets: () => (
    <g {...stroke(3.8)}>
      <path d="M15 13L5 24l10 11M33 13l10 11-10 11M27.6 8.5l-7.2 31" />
    </g>
  ),
  star5: () => <path d={starPath(5, 20, 8, 24, 25.5)} fill={W} />,
  /** A plain Latin cross. */
  cross: () => <path d="M21 5h6v11h10v6H27v21h-6V22H11v-6h10z" fill={W} />,
  /** A crescent opening to the fly. */
  crescent: () => <path d="M29 7.5a17 17 0 1 0 0 33a13.4 13.4 0 1 1 0-33z" fill={W} />,
  /** A dove in flight with an olive sprig. */
  dove: () => (
    <g>
      <path d="M6 29c7 0 11-3 15-8 3-4 7-7 12-7 2.2 0 4 .8 5.2 2l4.8-.6-3 3.6c.2 7.4-5.4 13.6-13.8 14.8-6 .9-10.8-.4-14.6-2.6L7 33z" fill={W} />
      <path d="M22 21c-2-6-7-10-13-11 1 6 5 10 11 12" fill={W} />
      <path d="M41 17.5l4 2.5M44 20c-1 1.6-2.6 2.4-4 2.2M43 18.4c1.6-.8 3.2-.6 4.2.4" {...stroke(1.4)} />
    </g>
  ),
  /** The scales of justice. */
  scales: () => (
    <g>
      <path d="M24 8v32M15 42h18M9 14h30" {...stroke(2.8)} />
      <circle cx="24" cy="8" r="2.6" fill={W} />
      <path d="M9 14L4 27M9 14l5 13M39 14l-5 13M39 14l5 13" {...stroke(1.6)} />
      <path d="M3 27h12a6 6 0 0 1-12 0zM33 27h12a6 6 0 0 1-12 0z" fill={W} />
    </g>
  ),
  /** An open book. */
  book: (cut) => (
    <g>
      <path d="M24 13c-5-3-12-4-19-3v25c7-1 14 0 19 3 5-3 12-4 19-3V10c-7-1-14 0-19 3z" fill={W} />
      <path d="M24 14v23" stroke={cut} strokeWidth="1.6" />
    </g>
  ),
  /** A sickle and a hammer crossed under a star, the old sign of workers and peasants together. */
  hammer_sickle: () => (
    <g>
      <path d={starPath(5, 6, 2.4, 24, 6.8)} fill={W} />
      <path d="M15.4 37.2A12.6 12.6 0 1 1 35.8 30.6" {...stroke(3.6)} />
      <path d="M15.4 37.2L10 42.6" {...stroke(4.6)} />
      <g transform="rotate(-45 27.5 29)">
        <rect x="26.1" y="18.5" width="2.8" height="23" rx="1.2" fill={W} />
        <rect x="21" y="15" width="13" height="5.6" rx="1" fill={W} />
      </g>
    </g>
  ),
  /** A cogwheel with a hammer at its hub. */
  gear_hammer: (cut) => (
    <g>
      {Array.from({ length: 10 }, (_, k) => (
        <rect key={k} x="21.2" y="3.2" width="5.6" height="7.4" rx="1" fill={W} transform={`rotate(${k * 36} 24 24)`} />
      ))}
      <circle cx="24" cy="24" r="15.4" fill={W} />
      <circle cx="24" cy="24" r="10.6" fill={cut} />
      <g transform="rotate(40 24 24)" fill={W}>
        <rect x="22.9" y="18.6" width="2.2" height="14.4" rx="1" />
        <rect x="19" y="15.4" width="10" height="4.2" rx="0.8" />
      </g>
    </g>
  ),
  /** Nine small stars in a ring. */
  star_ring: () => (
    <g fill={W}>
      {Array.from({ length: 9 }, (_, k) => {
        const [x, y] = polar(k * 40 - 90, 18);
        return <path key={k} d={starPath(5, 3.8, 1.55, x, y)} />;
      })}
    </g>
  ),
  /** A longhouse under its sagging ridge, with crossed gable boards at each end. */
  longhouse: (cut) => (
    <g>
      <path d="M4 15Q24 21.5 44 15L41 27.5Q24 31 7 27.5Z" fill={W} />
      <path d="M9 28.4Q24 31.6 39 28.4V41H9z" fill={W} />
      <path d="M2 9.5L8.5 17.5M8 9.5L1.8 17M46 9.5l-6.5 8M40 9.5l6.2 7.5" {...stroke(2.2)} />
      <path d="M8.5 21.6Q24 26.6 39.5 21.6" stroke={cut} strokeWidth="1" fill="none" />
      <path d="M20.5 41v-6.5a3.5 3.5 0 0 1 7 0V41z" fill={cut} />
    </g>
  ),
  /** A hoe and a rifle crossed, the rifle's muzzle to the upper right and the hoe's blade to the upper left (flag of the Ranovan People's War Party) */
  hoe_rifle: () => (
    <g>
      <path d="M8.3 38.0L12.7 42.4L14.8 40.3L18.8 31.5L16.5 29.2Z" fill={W} />
      <path d="M15.9 29.3L26.1 19.1L28.5 21.5L26.1 23.9L31.1 26.8L28.9 29.6L23.6 26.4L18.6 32.1Z" fill={W} />
      <path d="M26.1 19.8L37.8 8.1L39.1 9.4L27.7 21.4Z" fill={W} />
      <path d="M35.7 10.2L36.8 9.1L35.5 7.7L34.3 8.9Z" fill={W} />
      <path d="M37.2 39.1L12.5 14.3L14.3 12.5L39.1 37.2Z" fill={W} />
      <path d="M12.8 14.7L10.0 11.8L15.5 3.5L21.2 9.2Z" fill={W} />
    </g>
  ),
  /** A dhow: a pointed hull rising a little at the stern, with a single mast carrying a great lateen sail that dips towards the bow. */
  dhow: () => (
    <g>
      <path d="M2 29L46 27L43 36Q42 38.5 39 38.5H11Q8.5 38.5 7 36.5Z" fill={W} />
      <path d="M24 6h2.4v22h-2.4z" fill={W} />
      <path d="M8 25Q24 12 40 4Q38 16 33.5 26Q21 27 8 25Z" fill={W} />
      <path d="M4 43q2.5-2 5 0t5 0t5 0t5 0t5 0t5 0t5 0t5 0v2q-2.5-2-5 0t-5 0t-5 0t-5 0t-5 0t-5 0t-5 0t-5 0z" fill={W} />
    </g>
  ),
  /** An eight-spoked wheel of the law: a round rim, a hub and eight spokes, with a round knob outside the rim at the end of each spoke. */
  dharma_wheel: () => (
    <g>
      <path d="M24 6.5A17.5 17.5 0 1 1 24 41.5A17.5 17.5 0 1 1 24 6.5ZM24 10A14 14 0 1 0 24 38A14 14 0 1 0 24 10Z" fill={W} />
      <path d="M24 19.5A4.5 4.5 0 1 1 24 28.5A4.5 4.5 0 1 1 24 19.5Z" fill={W} />
      <path d="M23 9H25V39H23ZM9 23H39V25H9ZM14.1 12.69L35.32 33.9L33.9 35.32L12.69 14.1ZM33.9 12.69L35.32 14.1L14.1 35.32L12.69 33.9Z" fill={W} />
      <path d="M21.8 4.5a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0ZM21.8 43.5a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0ZM2.3 24a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0ZM41.3 24a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0ZM35.59 10.21a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0ZM35.59 37.79a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0ZM8.01 37.79a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0ZM8.01 10.21a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0Z" fill={W} />
    </g>
  ),
  /** An upright spear with a pair of upswept zebu horns across its shaft and a collar below the head. */
  zebu_spear: () => (
    <g>
      <path d="M5 6C6 18 13 27 24 27C35 27 42 18 43 6C40 15 33 21 24 21C15 21 8 15 5 6Z" fill={W} />
      <path d="M24 2C27.4 7 28.4 11.4 26.8 15H21.2C19.6 11.4 20.6 7 24 2Z" fill={W} />
      <path d="M22.6 15H25.4V45H22.6ZM20 16.4H28V18.6H20Z" fill={W} />
    </g>
  ),
};

/** Charges of the California Autonomous State's cities. */
const CALIFORNIA: Record<string, (cut: string) => ReactNode> = {
  /** A microchip: a square die with pins on all four sides and a circuit trace on its face. */
  chip: (cut) => (
    <g>
      <rect x="12" y="12" width="24" height="24" rx="2.5" fill={W} />
      {[16, 21, 27, 32].map((v) => (
        <g key={v} fill={W}>
          <rect x={v - 1.1} y="5" width="2.2" height="7" rx="0.8" />
          <rect x={v - 1.1} y="36" width="2.2" height="7" rx="0.8" />
          <rect x="5" y={v - 1.1} width="7" height="2.2" rx="0.8" />
          <rect x="36" y={v - 1.1} width="7" height="2.2" rx="0.8" />
        </g>
      ))}
      <path d="M17 19h7v5h7M17 29h4v-5" fill="none" stroke={cut} strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="31" cy="24" r="1.8" fill={cut} />
      <circle cx="17" cy="19" r="1.5" fill={cut} />
      <circle cx="17" cy="29" r="1.5" fill={cut} />
    </g>
  ),
  /** A fan palm leaning over a low sun. */
  palm: (cut) => (
    <g>
      <path d="M8 43a16 16 0 0 1 32 0z" fill={W} />
      <path d="M24.5 43C25 33 25.5 24 23.5 15" fill="none" stroke={cut} strokeWidth="5" strokeLinecap="round" />
      <path d="M24.5 43C25 33 25.5 24 23.5 15" {...stroke(2.6)} />
      {[-160, -125, -95, -60, -25].map((a) => {
        const [x, y] = polar(a, 14, 23.5, 15);
        const [mx, my] = polar(a + 18, 9, 23.5, 15);
        return <path key={a} d={`M23.5 15Q${mx.toFixed(1)} ${(my - 3).toFixed(1)} ${x.toFixed(1)} ${(y + 3).toFixed(1)}`} {...stroke(3)} />;
      })}
    </g>
  ),
  /** A bunch of grapes under a vine leaf. */
  grapes: () => (
    <g fill={W}>
      <path d="M24 13c-1-4-4-7-8-7.5 1 4 3.6 6.6 8 7.5zM24 13c1.2-4.6 5-7.6 10-8-1.2 4.8-4.8 7.6-10 8z" />
      <path d="M24 13V8" {...stroke(1.8)} />
      {[[17, 18], [24, 18], [31, 18], [20.5, 24.5], [27.5, 24.5], [17, 31], [24, 31], [31, 31], [20.5, 37.5], [27.5, 37.5], [24, 43]].map(([x, y]) => (
        <circle key={`${x}-${y}`} cx={x} cy={y - 1} r="3.4" />
      ))}
    </g>
  ),
  /** A film clapperboard, its striped clapper raised. */
  clapper: (cut) => (
    <g>
      <rect x="7" y="20" width="34" height="22" rx="2" fill={W} />
      <path d="M6.5 17.5L39 9.5l1.4 5.6L8 23z" fill={W} />
      {[0, 1, 2, 3].map((k) => (
        <path key={k} d={`M${12 + k * 7.6} ${15.8 - k * 1.85}l4.2-1 -2.6 6.8 -4.2 1z`} fill={cut} />
      ))}
      <path d="M11 27h26M11 32h18M11 37h22" stroke={cut} strokeWidth="1.4" strokeLinecap="round" />
    </g>
  ),
  /** An oil derrick over a nodding pump. */
  derrick: (cut) => (
    <g>
      <path d="M15 42L22 6h4l7 36h-4.4l-1.2-6.5h-6.8L19.4 42zM21.4 31h5.2l-1.4-8h-2.4z" fill={W} />
      <path d="M19 18h10M17.5 26h13" stroke={W} strokeWidth="1.6" />
      <path d="M33 30l10-6" {...stroke(3)} />
      <circle cx="38" cy="27" r="2" fill={cut} />
      <path d="M2.5 43h43" {...stroke(2.4)} />
    </g>
  ),
  /** A police badge: a seven-pointed star in a ring. */
  badge: (cut) => (
    <g>
      <circle cx="24" cy="24" r="19" fill={W} />
      <circle cx="24" cy="24" r="15.5" fill={cut} />
      <path d={starPath(7, 14, 6.4)} fill={W} />
      <circle cx="24" cy="24" r="3.4" fill={cut} />
    </g>
  ),
  /** A grizzly walking to the left. */
  bear: (cut) => (
    <g>
      <path d="M38 16c3 0 6 3 6 7.5V34h-4.2l-.8-6-4 1-1 5h-4l.6-5.4H16.6L16 34h-4l.4-6.2-2-.8-1 7h-4l.6-9.4C4.6 22.6 3 21 1.8 21L1 19.5l2-1.5 3.5-1 1.2-1.8 1.6.8C13 13 20 12 27 12.5 31 12.8 35 15 38 16z" fill={W} />
      <circle cx="6.3" cy="18.4" r="0.9" fill={cut} />
      <path d="M2 38h44" {...stroke(2.4)} />
    </g>
  ),
  /** A robot's head with antenna and screen eyes. */
  robot: (cut) => (
    <g>
      <rect x="9" y="14" width="30" height="24" rx="6" fill={W} />
      <path d="M24 14V7" {...stroke(2.4)} />
      <circle cx="24" cy="6" r="2.8" fill={W} />
      <rect x="4" y="21" width="5" height="10" rx="1.6" fill={W} />
      <rect x="39" y="21" width="5" height="10" rx="1.6" fill={W} />
      <rect x="15" y="20" width="6" height="6" rx="1.2" fill={cut} />
      <rect x="27" y="20" width="6" height="6" rx="1.2" fill={cut} />
      <path d="M17 32h14" stroke={cut} strokeWidth="2" strokeLinecap="round" />
      <path d="M14 43h20" {...stroke(2.4)} />
    </g>
  ),
};

/** An upright sword, point up: blade with its fuller, crossguard, grip and pommel. */
function sword(cut: string) {
  return (
    <g>
      <path d="M24 3l3.2 5V29h-6.4V8z" fill={W} />
      <path d="M24 9.5V26" stroke={cut} strokeWidth="1.2" strokeLinecap="round" />
      <rect x="13" y="29" width="22" height="3.6" rx="1.6" fill={W} />
      <rect x="22.2" y="32" width="3.6" height="8" fill={W} />
      <circle cx="24" cy="41.6" r="2.8" fill={W} />
    </g>
  );
}

/** A spiral of `turns` turns out to radius `r`, as a polyline path. */
function spiralPath(turns: number, r: number) {
  const steps = Math.round(turns * 48);
  const pts = Array.from({ length: steps + 1 }, (_, k) => {
    const t = k / steps;
    return polar(t * turns * 360 - 90, 1.5 + t * (r - 1.5));
  });
  return `M${pts.map((p) => p.map((v) => v.toFixed(2)).join(" ")).join("L")}`;
}

/** Party and organisation emblems, civic and heraldic charges. */
const MORE: Record<string, (cut: string) => ReactNode> = {
  /** A single rose bloom on a short stem with one leaf. */
  rose: (cut) => (
    <g>
      <path d="M24 30V44" {...stroke(2.8)} />
      <path d="M24 38c1.4-4.6 5.6-7.6 11.4-7.2-1.6 5-6 7.8-11.4 7.2z" fill={W} />
      <path d="M11.5 13.5c2.6-3 6-3.6 8.4-2 1.8-3.4 6.4-3.4 8.2 0 2.4-1.6 5.8-1 8.4 2 .8 9.6-4.2 17-12.5 17s-13.3-7.4-12.5-17z" fill={W} />
      <path d="M15.2 17.6c3.2 4.4 14.4 4.4 17.6 0M20.2 12.2c-1 3.6 1 6.4 3.8 6.6 2.8-.2 4.8-3 3.8-6.6" fill="none" stroke={cut} strokeWidth="1.5" strokeLinecap="round" />
    </g>
  ),
  /** A hand torch held up, its flame burning. */
  torch: (cut) => (
    <g>
      <path d="M24 3.5c4.6 4.6 8.2 8.4 8.2 12.6a8.2 8.2 0 0 1-16.4 0c0-2.8 1.6-4.8 3-6.6.6 2.4 1.6 3.6 2.8 4.2-.4-3.8.4-7.2 2.4-10.2z" fill={W} />
      <path d="M24 13.4c1.8 2 3.4 3.6 3.4 5.4a3.4 3.4 0 0 1-6.8 0c0-1.8 1.6-3.4 3.4-5.4z" fill={cut} />
      <path d="M15.5 23h17l-1.6 4.4H17.1z" fill={W} />
      <path d="M18.6 28.6h10.8L26.6 44.5h-5.2z" fill={W} />
    </g>
  ),
  /** An open palm, fingers up, the thumb spread. */
  open_hand: (cut) => (
    <g>
      {[
        [13.4, 11],
        [18.6, 7],
        [23.8, 6.6],
        [29, 9.6],
      ].map(([x, y]) => (
        <rect key={x} x={x} y={y} width="4.4" height="24" rx="2.2" fill={W} />
      ))}
      <rect x="11.6" y="19" width="4.6" height="18" rx="2.3" transform="rotate(-36 13.9 36)" fill={W} />
      <path d="M13.4 24h20v10.5c0 6-4.2 9.5-10 9.5s-10-3.5-10-9.5z" fill={W} />
      <path d="M18.3 14v8M23.5 12v8M28.7 14v8" stroke={cut} strokeWidth="0.9" strokeLinecap="round" />
    </g>
  ),
  /** A raised fist, knuckles up, the thumb across the fingers. */
  fist: (cut) => (
    <g>
      <rect x="11" y="6" width="26" height="23" rx="5" fill={W} />
      <path d="M17.6 6.5v10M24 6.5v10M30.4 6.5v10" stroke={cut} strokeWidth="1.6" />
      <path d="M11 17.5h19a3.8 3.8 0 0 1 0 7.6H12" fill="none" stroke={cut} strokeWidth="1.6" strokeLinecap="round" />
      <path d="M14.5 30.5h19l-1 13.5h-17z" fill={W} />
    </g>
  ),
  /** Two hands clasped in a handshake, cuffs at either side. */
  two_hands: (cut) => (
    <g>
      <path d="M2.5 27l8-8.5 6 5.6-8 8.5z" fill={W} />
      <path d="M45.5 27l-8-8.5-6 5.6 8 8.5z" fill={W} />
      <path d="M13 23.5c4-4.6 8.6-7.4 13.6-7.4 3 0 5.4 1.2 7.4 3l3.4 3.6-1.2 7.4-8.6 8.2c-1.8 1.8-4.6 1.8-6.4 0L11.8 29z" fill={W} />
      <path d="M21.4 24.8l7 7M24.6 22.4l7 6.6M27.8 20.4l6 5.4M19 24.6c3.2-1.6 5.6-4.4 6.8-8" fill="none" stroke={cut} strokeWidth="1.5" strokeLinecap="round" />
      <path d="M11.4 20l5.6 5.4M36.6 20l-5.8 5.6" stroke={cut} strokeWidth="1.6" />
    </g>
  ),
  /** A single broad leaf, its midrib and veins cut. */
  leaf: (cut) => (
    <g transform="rotate(30 24 24)">
      <path d="M24 3.5C36 10.4 40 23 33.6 34c-2.6 4.4-6.2 6.8-9.6 7.6-3.4-.8-7-3.2-9.6-7.6C8 23 12 10.4 24 3.5z" fill={W} />
      <path d="M24 41v5.5" {...stroke(2.6)} />
      <path d="M24 9.5V40M24 21l6-4.6M24 29l7.4-5.6M24 21l-6-4.6M24 29l-7.4-5.6" fill="none" stroke={cut} strokeWidth="1.5" strokeLinecap="round" />
    </g>
  ),
  /** An olive branch, leaves paired along the twig, with two olives. */
  olive_branch: () => {
    const dir = (Math.atan2(-31, 26) * 180) / Math.PI;
    return (
      <g>
        <path d="M9 43Q20 30 37 8" {...stroke(2.4)} />
        {[0.2, 0.4, 0.6, 0.8, 0.97].flatMap((t) => {
          const x = 9 + 28 * t;
          const y = 43 - 35 * t + 4.2 * Math.sin(Math.PI * t);
          return [-1, 1].map((side) => {
            if (t > 0.95 && side > 0) return null;
            const a = t > 0.95 ? dir : dir + side * 42;
            const [cx, cy] = polar(a, t > 0.95 ? 3 : 5.2, x, y);
            return <ellipse key={`${t}${side}`} cx={cx} cy={cy} rx="2.3" ry="5.6" transform={`rotate(${a + 90} ${cx} ${cy})`} fill={W} />;
          });
        })}
        <circle cx="21.5" cy="34.5" r="2.8" fill={W} />
        <circle cx="31.4" cy="24.2" r="2.8" fill={W} />
      </g>
    );
  },
  /** An open laurel wreath, the branches crossed at the foot. */
  laurel: () => {
    const side = (
      <g>
        <path d="M27 42.5A17 17 0 0 1 12 12" {...stroke(2.2)} />
        {[112, 136, 160, 184, 208, 232].map((a) => {
          const [ox, oy] = polar(a, 19.2);
          const [ix, iy] = polar(a + 6, 13.4);
          return (
            <g key={a} fill={W}>
              <ellipse cx={ox} cy={oy} rx="2.4" ry="5" transform={`rotate(${a - 30} ${ox} ${oy})`} />
              <ellipse cx={ix} cy={iy} rx="2.2" ry="4.4" transform={`rotate(${a + 40} ${ix} ${iy})`} />
            </g>
          );
        })}
        <ellipse cx="11.2" cy="9.6" rx="2.3" ry="4.6" transform="rotate(30 11.2 9.6)" fill={W} />
      </g>
    );
    return (
      <g>
        {side}
        <g transform="translate(48 0) scale(-1 1)">{side}</g>
      </g>
    );
  },
  /** A bold upward arrow. */
  arrow_up: () => <path d="M24 4.5L41 22H30.5v21h-13V22H7z" fill={W} />,
  /** A globe, its meridians and parallels cut. */
  globe: (cut) => (
    <g>
      <circle cx="24" cy="24" r="18" fill={W} />
      <g fill="none" stroke={cut} strokeWidth="1.6">
        <ellipse cx="24" cy="24" rx="7.6" ry="18" />
        <path d="M24 6v36M6 24h36M9.4 14.5h29.2M9.4 33.5h29.2" />
      </g>
    </g>
  ),
  /** A heart. */
  heart: () => (
    <path d="M24 42C13.6 34 5.5 27 5.5 17.6 5.5 11.6 10 7.5 15.2 7.5c4 0 7 2.2 8.8 5.6 1.8-3.4 4.8-5.6 8.8-5.6 5.2 0 9.7 4.1 9.7 10.1C42.5 27 34.4 34 24 42z" fill={W} />
  ),
  /** An open eye. */
  eye: (cut) => (
    <g>
      <path d="M2.5 24C9.6 13.6 16.4 9.5 24 9.5s14.4 4.1 21.5 14.5C38.4 34.4 31.6 38.5 24 38.5S9.6 34.4 2.5 24z" fill={W} />
      <circle cx="24" cy="24" r="9" fill={cut} />
      <circle cx="24" cy="24" r="5.4" fill={W} />
      <circle cx="26.4" cy="21.6" r="1.6" fill={cut} />
    </g>
  ),
  /** A bold tick. */
  check: () => <path d="M5.5 25.5l6.4-6.4 7.8 7.8L36.1 10.5l6.4 6.4-22.8 22.8z" fill={W} />,
  /** A looped ribbon, its tails crossed below the loop. */
  ribbon: (cut) => (
    <g fill="none" strokeLinecap="butt">
      <path d="M24 5.5c-5.6 0-8.8 6.4-5 14L32 43" stroke={W} strokeWidth="5.4" />
      <path d="M24 5.5c5.6 0 8.8 6.4 5 14L16 43" stroke={cut} strokeWidth="8.6" />
      <path d="M24 5.5c5.6 0 8.8 6.4 5 14L16 43" stroke={W} strokeWidth="5.4" />
      <path d="M22 5.6h4" stroke={W} strokeWidth="5.4" />
    </g>
  ),
  /** Three figures, heads and shoulders, the middle one in front. */
  people: (cut) => (
    <g>
      {[11.5, 36.5].map((x) => (
        <g key={x} fill={W}>
          <circle cx={x} cy="17" r="5" />
          <path d={`M${x - 10} 40c0-8 4.4-13 10-13s10 5 10 13z`} />
        </g>
      ))}
      <circle cx="24" cy="14.5" r="7.6" fill={cut} />
      <path d="M10.5 44c0-10 5.4-16.6 13.5-16.6S37.5 34 37.5 44z" fill={cut} />
      <circle cx="24" cy="14.5" r="6" fill={W} />
      <path d="M12.5 43c0-9 4.6-14 11.5-14s11.5 5 11.5 14z" fill={W} />
    </g>
  ),
  /** A simple house: pitched roof, chimney and door. */
  house: (cut) => (
    <g>
      <rect x="31" y="8" width="4.6" height="10" fill={W} />
      <path d="M24 5.5L44 23h-5.5v19h-29V23H4z" fill={W} />
      <rect x="20.5" y="29" width="7" height="13" rx="1" fill={cut} />
    </g>
  ),
  /** A half sun on the horizon with three rays. */
  sunrise_arc: () => (
    <g>
      <path d="M11.5 35a12.5 12.5 0 0 1 25 0z" fill={W} />
      <path d="M4 38.6h40" {...stroke(2.8)} />
      {[-90, -135, -45].map((a) => {
        const [x0, y0] = polar(a, 16, 24, 35);
        const [x1, y1] = polar(a, 25, 24, 35);
        return <path key={a} d={`M${x0} ${y0}L${x1} ${y1}`} {...stroke(3.4)} />;
      })}
    </g>
  ),
  /** A lightning bolt. */
  lightning: () => <path d="M29 3L10 27.5h11.4L17 45l21.5-26.6H27.2z" fill={W} />,
  /** A spiral winding out from the centre. */
  spiral: () => <path d={spiralPath(2.6, 18)} {...stroke(3.4)} />,
  /** An endless knot: a looped square, its strands passing over and under. */
  knot: (cut) => {
    const d = "M17 38V10A4.95 4.95 0 1 0 10 17H38A4.95 4.95 0 1 0 31 10V38A4.95 4.95 0 1 0 38 31H10A4.95 4.95 0 1 0 17 38Z";
    const over: readonly (readonly [number, number, boolean])[] = [
      [17, 17, true],
      [31, 17, false],
      [31, 31, true],
      [17, 31, false],
    ];
    return (
      <g transform="translate(24 24) scale(1.2) translate(-24 -24)">
        <path d={d} {...stroke(3.2)} />
        {over.map(([x, y, vertical]) => {
          const seg = (h: number) => (vertical ? `M${x} ${y - h}V${y + h}` : `M${x - h} ${y}H${x + h}`);
          return (
            <g key={`${x}${y}`}>
              <path d={seg(3.6)} stroke={cut} strokeWidth="6.2" />
              <path d={seg(4.4)} stroke={W} strokeWidth="3.2" />
            </g>
          );
        })}
      </g>
    );
  },
  /** A ring with a dot at its centre. */
  circle_dot: () => (
    <g>
      <circle cx="24" cy="24" r="15.5" {...stroke(5)} />
      <circle cx="24" cy="24" r="6" fill={W} />
    </g>
  ),
  /** A bridge of three arches, the middle one widest. */
  bridge: (cut) => (
    <g>
      <rect x="3" y="15" width="42" height="26" fill={W} />
      <rect x="3" y="10" width="42" height="3" fill={W} />
      <path d="M17.5 41V31.5a6.5 6.5 0 0 1 13 0V41z" fill={cut} />
      <path d="M6.5 41v-6.4a3.75 3.75 0 0 1 7.5 0V41zM34 41v-6.4a3.75 3.75 0 0 1 7.5 0V41z" fill={cut} />
      <path d="M3 44.5h42" {...stroke(2.2)} />
    </g>
  ),
  /** A city gate: a battlemented gatehouse over a round-arched opening. */
  gate: (cut) => (
    <g>
      <path d="M8 42V7h5v6h4V7h5v6h4V7h5v6h4V7h5v35z" fill={W} />
      <path d="M17 42V29a7 7 0 0 1 14 0v13z" fill={cut} />
      <rect x="11" y="18" width="3" height="5" rx="1.5" fill={cut} />
      <rect x="34" y="18" width="3" height="5" rx="1.5" fill={cut} />
    </g>
  ),
  /** A quill pen, the feather swept up to the right, its nib down. */
  quill: (cut) => (
    <g>
      <path d="M42 4C29 6 19 15 14 29l-2.4 5.4 4.8-2.6C29.4 26 38.6 17 42 4z" fill={W} />
      <path d="M40 6.5C31.4 14 22.4 23 13.4 32.6" fill="none" stroke={cut} strokeWidth="1.4" strokeLinecap="round" />
      <path d="M26 12.6l1.4 3.6M33.2 16.4l-3.6.2" stroke={cut} strokeWidth="1.4" strokeLinecap="round" />
      <path d="M13.4 32.6L7 42.5" {...stroke(2.6)} />
    </g>
  ),
  /** An oil lamp burning at its spout. */
  lamp: () => (
    <g fill={W}>
      <path d="M42.4 24c-3.2 0-5-2.2-5-4.8 0-3.2 2.8-5.4 4.2-9.7 1.6 4.3 4.4 6.5 4.4 9.7 0 2.6-1.4 4.8-3.6 4.8z" />
      <path d="M9 28h22c4 0 6.2-1 9-3.8l3.6 1.2C41.4 31 37 36 30.4 36H18.6C13 36 9 33 9 28z" />
      <path d="M18 24.6c0-3 2.6-5 6-5s6 2 6 5z" />
      <path d="M18 36h12l2.2 5.5H15.8z" />
      <path d="M9.6 29.4C4.6 28.6 3 34.6 7.8 36.6" {...stroke(2.6)} />
    </g>
  ),
  /** A bell with its clapper showing below. */
  bell: () => (
    <g fill={W}>
      <path d="M24 4.5c-1.8 0-2.8 1.1-2.8 2.6v1.6C15.4 10 12.6 15 12.6 21.6v8.4l-4.6 6.2V38h32v-1.8l-4.6-6.2v-8.4c0-6.6-2.8-11.6-8.6-12.9V7.1c0-1.5-1-2.6-2.8-2.6z" />
      <circle cx="24" cy="41.4" r="3.6" />
    </g>
  ),
  /** An hourglass, most of the sand run through. */
  hourglass: (cut) => (
    <g>
      <path d="M10 4h28v4.4h-2.2c0 7-3.8 11.4-8.4 15.6 4.6 4.2 8.4 8.6 8.4 15.6H38V44H10v-4.4h2.2c0-7 3.8-11.4 8.4-15.6-4.6-4.2-8.4-8.6-8.4-15.6H10z" fill={W} />
      <path d="M16.2 8.4h15.6c-.3 3.2-1.3 5.6-2.8 7.6H19c-1.5-2-2.5-4.4-2.8-7.6z" fill={cut} />
      <path d="M16.6 39.6c.5-5 3.2-8.6 7.4-12 4.2 3.4 6.9 7 7.4 12z" fill={cut} />
      <path d="M17.8 39.6c1.2-3.4 3.4-5.6 6.2-5.6s5 2.2 6.2 5.6z" fill={W} />
    </g>
  ),
  /** A megaphone with sound going out from its bell. */
  megaphone: () => (
    <g>
      <path d="M4.5 19.5h4.5v9H4.5zM9 18.5h5L32.5 8.5v31L14 29.5H9z" fill={W} />
      <path d="M14.5 29.5l2.6 10.5h4.6L19.6 31z" fill={W} />
      <path d="M37 18.5c1.8 3.4 1.8 7.6 0 11M41.6 14c3.4 6 3.4 14 0 20" {...stroke(2.6)} />
    </g>
  ),
  /** A pen nib, point down, with its slit and breather hole. */
  pen_nib: (cut) => (
    <g>
      <rect x="16" y="4" width="16" height="7" rx="1.2" fill={W} />
      <path d="M17 12.5h14l4.4 13.5L24 44.5 12.6 26z" fill={W} />
      <path d="M24 44V27.5" stroke={cut} strokeWidth="1.6" />
      <circle cx="24" cy="25" r="2.8" fill={cut} />
    </g>
  ),

  /** A lion rampant facing left: raised forepaws, one hind leg down, tail curled up. */
  lion: (cut) => (
    <g>
      <path d="M21 19.5Q25 27 29.5 32.5" {...stroke(10)} />
      <path d={starPath(11, 9.6, 6.8, 18.6, 12.4)} fill={W} />
      <path d="M13 9.6L6 12.2l1.2 3.8 6.4 1z" fill={W} />
      <path d="M16.4 19L9.4 14.4 5 16.4M18 23.4l-7.2 1.8-3-3.4" {...stroke(3.6)} />
      <path d="M27 33.5l-7 3.8-5-2.8M31 34l-1.6 7.6-5 2.6" {...stroke(3.8)} />
      <path d="M32.5 30.5c7.6-2.4 6.6-11 4.4-16.6-1-2.8.6-5.4 3.4-5.2" {...stroke(2.6)} />
      <path d={starPath(6, 3.6, 1.8, 40.6, 8.2)} fill={W} />
      <circle cx="12.4" cy="11.4" r="1.1" fill={cut} />
    </g>
  ),
  /** A single-headed eagle displayed: wings raised and spread, head turned to the left. */
  eagle: (cut) => {
    const wing = <path d="M21 18C14 18 7.6 13.8 3.5 6.5L4.4 21.4l3.2-2.2.4 6 3.4-2.2 1 5.2 3.6-3 1.4 4.2 4.6-3.2z" fill={W} />;
    return (
      <g>
        {wing}
        <g transform="translate(48 0) scale(-1 1)">{wing}</g>
        <ellipse cx="24" cy="25" rx="5.6" ry="9.6" fill={W} />
        <circle cx="24" cy="12.2" r="4.4" fill={W} />
        <path d="M20.4 11l-4.8 2.4 4.6 1.8z" fill={W} />
        <path d="M19.4 32.5L15 43l9-3.4 9 3.4-4.4-10.5z" fill={W} />
        <path d="M20.6 31.5l-4.8 4.6M27.4 31.5l4.8 4.6" {...stroke(2.6)} />
        <circle cx="22.6" cy="11.4" r="1.1" fill={cut} />
      </g>
    );
  },
  /** A stag leaping to the left, its antlers branching. */
  stag: (cut) => (
    <g>
      <ellipse cx="27" cy="25.5" rx="11.5" ry="5.6" transform="rotate(-14 27 25.5)" fill={W} />
      <path d="M18.5 23.5L13.6 15" {...stroke(5)} />
      <path d="M13.6 12.4c-2.4.2-5 1.4-7.4 3.6l1.2 1.8c3-.4 5.6-.8 7.4-2z" fill={W} />
      <path d="M14.4 13C15 8.6 17.6 5.6 21.4 4.4M16.2 8.6l-4-3.6M19 5.2l.4-3" {...stroke(2.2)} />
      <path d="M19.6 27.6l-8.2 1.6-4.4 4.6M21 29.6l-6 5.2" {...stroke(2.8)} />
      <path d="M34.6 27l6 6 4.4.8M33.4 29.4l4.2 7.4 3.8 3.8" {...stroke(2.8)} />
      <path d="M37.6 20.6l3.2-2.4" {...stroke(2.4)} />
      <circle cx="12.4" cy="13.8" r="0.9" fill={cut} />
    </g>
  ),
  /** A horse rearing to the left, forelegs raised, mane and tail flying. */
  horse: (cut) => (
    <g>
      <path d="M21.4 21Q26.5 27 31 33" {...stroke(10.5)} />
      <path d="M21 22L17.6 11" {...stroke(8)} />
      <path d="M15.4 5.6L20.6 9l-.6 5.4-8.4 4.6-4-1.8-.6-3.8z" fill={W} />
      <path d="M15.4 6.4l.6-4.4 2.8 4.2z" fill={W} />
      <path d="M18.4 22.4L11 23.4l-.6 5M21 25.4l-5.4 4.4.6 4.4" {...stroke(3.2)} />
      <path d="M29.4 35.6L28.4 42l-3.2 2.4M33.4 35l2.6 6.4-1.6 3" {...stroke(3.4)} />
      <path d="M34.6 30c5.4-.4 9 4 8.6 12.4-1.6-2.6-3.4-4-6-5.4z" fill={W} />
      <path d="M19.8 8.4c3.4 2 5.6 6 6 10.8" fill="none" stroke={cut} strokeWidth="1.3" strokeLinecap="round" />
      <circle cx="14.6" cy="10.4" r="1.1" fill={cut} />
    </g>
  ),
  /** A wolf's head in profile facing left, ears pricked. */
  wolf: (cut) => (
    <g>
      <path d="M40 43L37.6 30 36 20l-4-12.5-3.6 7.6L24 7.5l-2.6 9.2C17 18.4 12 20.4 4.5 23.6l.4 3.4 8.4.6-2.2 3.2 8.6.6L21 43l3-3.6 3 3.6 3-3.6 3 3.6 3-3.6z" fill={W} />
      <path d="M16.6 20.2l4.4-.6" stroke={cut} strokeWidth="1.6" strokeLinecap="round" />
      <path d="M6 26.6h6" stroke={cut} strokeWidth="1.1" strokeLinecap="round" />
      <path d="M26.6 28c2.4 3.4 3 8.6 2.6 14.6" fill="none" stroke={cut} strokeWidth="1.3" strokeLinecap="round" />
    </g>
  ),
  /** A wild boar facing left, bristled back and tusk showing. */
  boar: (cut) => (
    <g>
      <path d="M5 27.5c.4-5 6-9.4 14.4-11L22.6 12l2.6 3 3-3.4 2.8 3.2 3-2.4 1.4 3.4C40.8 17.6 44 22 43.2 28.4L42.4 35h-3.6l-.8-4.6-3.6.8-.8 5.4h-3.8l-.6-5.6H17.6L16.8 37H13l-.2-6.2C9.4 30.4 6.4 29.6 5 27.5z" fill={W} />
      <path d="M15.2 17.8l1.6-4.8 3 3.8z" fill={W} />
      <path d="M11.2 27.6c-1.6-1.4-1.6-3.8 0-5.6" fill="none" stroke={cut} strokeWidth="1.6" strokeLinecap="round" />
      <circle cx="14" cy="21.6" r="1.1" fill={cut} />
      <path d="M43 22.4c2.4-.4 2.8 2.4 1 3" {...stroke(1.6)} />
    </g>
  ),
  /** A bull's head affronty, its horns curving up. */
  bull_head: (cut) => {
    const horn = <path d="M15.4 17.6C7 17.4 2.6 11.6 4.4 3.6 6.4 9 9.6 11.2 15.6 12z" fill={W} />;
    return (
      <g>
        {horn}
        <g transform="translate(48 0) scale(-1 1)">{horn}</g>
        <path d="M5.6 16.4c2.6 1.6 5 2 8 2l3 2.4h14.8l3-2.4c3 0 5.4-.4 8-2-1 4-3.6 6.6-7 6.8l-3.8 3.4L30 39c-.6 3.4-3 5.2-6 5.2s-5.4-1.8-6-5.2l-1.6-12.8-3.8-3.4c-3.4-.2-6-2.8-7-6.8z" fill={W} />
        <path d="M15.2 12.6h17.6l-1.4 8.2H16.6z" fill={W} />
        <circle cx="19.2" cy="25.4" r="1.6" fill={cut} />
        <circle cx="28.8" cy="25.4" r="1.6" fill={cut} />
        <ellipse cx="21.2" cy="39" rx="1.3" ry="1.8" fill={cut} />
        <ellipse cx="26.8" cy="39" rx="1.3" ry="1.8" fill={cut} />
      </g>
    );
  },
  /** A ram's head affronty, its horns curled round at the sides. */
  ram_head: (cut) => {
    const horn = <path d="M20 12.6C13 6.6 4.4 10.6 4.6 19c.2 7.2 9.6 8.6 10.4 2.6.4-3.2-2.8-4.4-4.4-2.6" {...stroke(4.4)} />;
    return (
      <g>
        {horn}
        <g transform="translate(48 0) scale(-1 1)">{horn}</g>
        <path d="M17.2 10.4h13.6l2.4 11-3 14.8c-.8 4.4-3.2 7-6.2 7s-5.4-2.6-6.2-7l-3-14.8z" fill={W} />
        <path d="M19.6 21.4l3 .8M28.4 21.4l-3 .8" stroke={cut} strokeWidth="1.8" strokeLinecap="round" />
        <path d="M21.6 37.6l2.4 1.8 2.4-1.8" fill="none" stroke={cut} strokeWidth="1.3" strokeLinecap="round" strokeLinejoin="round" />
      </g>
    );
  },
  /** A swan swimming, its neck curved and wing raised. */
  swan: (cut) => (
    <g>
      <path d="M8 29c3.6 9 26 11 35.5-1-1.4-8.6-6-15-14.4-15.4 3.4 3.6 3.6 8.6 1 11.6-3 3.4-9.4 4.8-14 4.8z" fill={W} />
      <path d="M15 30.5C12 22.4 6.6 18.4 9 11.6c1.6-4.4 7-4.6 8.4-.8" {...stroke(4.4)} />
      <path d="M17 9.4l6 3.2-6.4.6z" fill={W} />
      <path d="M30 17c2.6 3.6 2.2 8-1 10.6" fill="none" stroke={cut} strokeWidth="1.3" strokeLinecap="round" />
      <path d="M5 40c3.2-2 6.4-2 9.6 0s6.2 2 9.4 0 6.2-2 9.4 0 6.4 2 9.6 0" {...stroke(2.2)} />
    </g>
  ),
  /** An owl affronty on a branch, ear tufts up, its round eyes staring. */
  owl: (cut) => (
    <g>
      <path d="M11.4 6.5l5.4 5.6c4.4-1.4 10-1.4 14.4 0l5.4-5.6.6 14c2 9.4-2 19.6-13.2 21.4C12.8 40.1 8.8 29.9 10.8 20.5z" fill={W} />
      <circle cx="18" cy="21.4" r="5.4" fill={cut} />
      <circle cx="30" cy="21.4" r="5.4" fill={cut} />
      <circle cx="18" cy="21.4" r="2.4" fill={W} />
      <circle cx="30" cy="21.4" r="2.4" fill={W} />
      <path d="M22 27.8l2 3.6 2-3.6" fill={cut} />
      <path d="M18.6 34l2.4 2 3-2 3 2 2.4-2" fill="none" stroke={cut} strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M5 43.5h38" {...stroke(2.6)} />
    </g>
  ),
  /** A bee seen from above, wings spread, its abdomen banded. */
  bee: (cut) => (
    <g>
      <ellipse cx="14.6" cy="17" rx="8.4" ry="5" transform="rotate(30 14.6 17)" fill={W} />
      <ellipse cx="33.4" cy="17" rx="8.4" ry="5" transform="rotate(-30 33.4 17)" fill={W} />
      <ellipse cx="24" cy="30" rx="8.6" ry="11.6" fill={cut} />
      <circle cx="24" cy="15.4" r="5.8" fill={cut} />
      <ellipse cx="24" cy="30" rx="7" ry="10.4" fill={W} />
      <circle cx="24" cy="15.4" r="4.4" fill={W} />
      <path d="M17.4 27h13.2M17.4 32.6h13.2M19.4 37.6h9.2" stroke={cut} strokeWidth="2.2" />
      <path d="M22 11.4l-3.4-6M26 11.4l3.4-6" {...stroke(1.8)} />
      <path d="M22.4 40l1.6 5 1.6-5z" fill={W} />
    </g>
  ),
  /** A dolphin arching to the right, its dorsal fin up and flukes down. */
  dolphin: (cut) => (
    <g>
      <path d="M9.6 31C11 20 19 13 28 13c6 0 10 3.6 11.6 8.6l5.9 3-.5 1.8-6.2.2c-3.4-3.2-8.2-5.2-13.2-4.8-6 .6-10.2 5.2-11.2 10.2l3.2 7.6-5.4-2.4-6.8 2.6z" fill={W} />
      <path d="M22.4 14c1.6-3 2.6-5.6 2.2-8.4 2.8 2.2 4.8 5 5.4 7.8z" fill={W} />
      <path d="M29.6 21.8l-2.2 6.4 5.2-5z" fill={W} />
      <circle cx="36.8" cy="20.4" r="1.1" fill={cut} />
    </g>
  ),
  /** A simple crown of three points, each tipped with a ball. */
  crown: (cut) => (
    <g>
      <path d="M8.6 34.5L6 14.5l9.4 8.6L24 9.5l8.6 13.6 9.4-8.6-2.6 20z" fill={W} />
      <rect x="8.4" y="36.5" width="31.2" height="5.6" rx="1" fill={W} />
      <circle cx="6" cy="12.6" r="2.8" fill={W} />
      <circle cx="24" cy="7.4" r="2.8" fill={W} />
      <circle cx="42" cy="12.6" r="2.8" fill={W} />
      <circle cx="16" cy="39.3" r="1.5" fill={cut} />
      <circle cx="24" cy="39.3" r="1.5" fill={cut} />
      <circle cx="32" cy="39.3" r="1.5" fill={cut} />
    </g>
  ),
  /** An upright sword, point up. */
  sword: (cut) => sword(cut),
  /** Two swords crossed in saltire, points up. */
  crossed_swords: (cut) => (
    <g>
      <g transform="rotate(-38 24 24)">{sword(cut)}</g>
      <g transform="rotate(38 24 24)">
        <path d="M24 3l3.2 5V29h-6.4V8z" fill="none" stroke={cut} strokeWidth="2.8" />
        <rect x="13" y="29" width="22" height="3.6" rx="1.6" fill="none" stroke={cut} strokeWidth="2.8" />
        <rect x="22.2" y="32" width="3.6" height="8" fill="none" stroke={cut} strokeWidth="2.8" />
        {sword(cut)}
      </g>
    </g>
  ),
  /** A castle of three battlemented towers, the middle one tallest, its gate open. */
  castle: (cut) => {
    const tower = (x: number, w: number, top: number) => {
      const m = w / 3.6;
      const g = (w - 3 * m) / 2;
      return `M${x} 43V${top}h${m}v3h${g}v-3h${m}v3h${g}v-3h${m}V43z`;
    };
    return (
      <g>
        <rect x="12" y="24" width="24" height="19" fill={W} />
        <path d={tower(4, 10.5, 13)} fill={W} />
        <path d={tower(33.5, 10.5, 13)} fill={W} />
        <path d={tower(17.5, 13, 5)} fill={W} />
        <path d="M19.5 43v-6.6a4.5 4.5 0 0 1 9 0V43z" fill={cut} />
        <rect x="22.6" y="14" width="2.8" height="5.6" rx="1.4" fill={cut} />
        <rect x="7.8" y="22" width="2.8" height="5" rx="1.4" fill={cut} />
        <rect x="37.4" y="22" width="2.8" height="5" rx="1.4" fill={cut} />
      </g>
    );
  },
  /** A plough: beam, handles, coulter, and the share with its mouldboard. */
  plough: () => (
    <g>
      <path d="M4 14.5L33 24.5M31 26L42.6 8M34 32l11-15.6" {...stroke(3)} />
      <path d="M14.6 18l-2.2 16" {...stroke(2.6)} />
      <path d="M6 42L34 42V25.6c-7.4 1-13 5.6-15.6 11.4z" fill={W} />
    </g>
  ),
  /** A millstone, its furrows dressed round the eye. */
  millstone: (cut) => (
    <g>
      <circle cx="24" cy="24" r="18.5" fill={W} />
      {Array.from({ length: 8 }, (_, k) => {
        const [x0, y0] = polar(k * 45, 7.2);
        const [x1, y1] = polar(k * 45 + 28, 16);
        return <path key={k} d={`M${x0.toFixed(2)} ${y0.toFixed(2)}L${x1.toFixed(2)} ${y1.toFixed(2)}`} stroke={cut} strokeWidth="1.8" strokeLinecap="round" />;
      })}
      <circle cx="24" cy="24" r="4.4" fill={cut} />
    </g>
  ),
  /** An oak, its broad crown lobed and its trunk spreading at the root. */
  oak: (cut) => (
    <g>
      <path d="M21 28.5l-.8 10.8-5.6 3.7h18.8l-5.6-3.7-.8-10.8z" fill={W} />
      <g fill={W}>
        <circle cx="24" cy="13" r="8.6" />
        <circle cx="14.4" cy="18.6" r="8" />
        <circle cx="33.6" cy="18.6" r="8" />
        <circle cx="16.6" cy="26.4" r="6.6" />
        <circle cx="31.4" cy="26.4" r="6.6" />
        <circle cx="24" cy="24" r="8.4" />
      </g>
      <path d="M24 32V22M24 27l-5.4-4.4M24 25.6l5-4" fill="none" stroke={cut} strokeWidth="1.6" strokeLinecap="round" />
    </g>
  ),
  /** A lily in flower: three petals curling out of the cup, on a stem with two leaves. */
  lily: () => (
    <g fill={W}>
      <path d="M24 3.5c3.6 5.6 4.4 13 0 21.5-4.4-8.5-3.6-15.9 0-21.5z" />
      <path d="M22.2 24.6C16 23.4 9.6 18.4 6 10.6c5.8 1 11 4.4 15.6 9.6z" />
      <path d="M25.8 24.6c6.2-1.2 12.6-6.2 16.2-14-5.8 1-11 4.4-15.6 9.6z" />
      <path d="M18.4 22.6h11.2L27.4 29h-6.8z" />
      <path d="M24 28.5V44.5" {...stroke(2.6)} />
      <path d="M24 42.5c-5.8-.6-10-4.4-11.6-10 5.4 1 9.6 4.2 11.6 10zM24 39c5.6-.4 9.8-3.8 11.4-9-5.2.6-9.4 3.6-11.4 9z" />
    </g>
  ),
  /** A trefoil: three round leaves on a short stalk. */
  trefoil: () => (
    <g fill={W}>
      <circle cx="24" cy="12.6" r="7.6" />
      <circle cx="15.6" cy="26.2" r="7.6" />
      <circle cx="32.4" cy="26.2" r="7.6" />
      <circle cx="24" cy="22" r="5" />
      <path d="M24 26c0 6.6 1 12 3.6 17.5" {...stroke(3)} />
    </g>
  ),
  /** An eight-petalled rosette round a seeded centre. */
  rosette: (cut) => (
    <g>
      {Array.from({ length: 8 }, (_, k) => {
        const [x, y] = polar(k * 45 - 90, 10.6);
        return <ellipse key={k} cx={x} cy={y} rx="4.8" ry="8.2" transform={`rotate(${k * 45} ${x} ${y})`} fill={W} />;
      })}
      <circle cx="24" cy="24" r="6.6" fill={cut} />
      <circle cx="24" cy="24" r="4.4" fill={W} />
    </g>
  ),
  /** A sunflower: a ring of petals round a seeded disc, on a stem with a leaf. */
  sunflower: (cut) => (
    <g>
      <path d="M24 32v13" {...stroke(2.8)} />
      <path d="M24 40c1.4-4 5.2-6.6 10.6-6.2-1.6 4.4-5.6 6.8-10.6 6.2z" fill={W} />
      {Array.from({ length: 14 }, (_, k) => {
        const [x, y] = polar((k * 360) / 14 - 90, 12, 24, 19);
        return <ellipse key={k} cx={x} cy={y} rx="2.6" ry="4.6" transform={`rotate(${(k * 360) / 14} ${x} ${y})`} fill={W} />;
      })}
      <circle cx="24" cy="19" r="8.6" fill={cut} />
      <circle cx="24" cy="19" r="7.2" fill={W} />
      {[
        [21.4, 16.4],
        [26.6, 16.4],
        [24, 19],
        [21.4, 21.6],
        [26.6, 21.6],
      ].map(([x, y]) => (
        <circle key={`${x}-${y}`} cx={x} cy={y} r="1.1" fill={cut} />
      ))}
    </g>
  ),
  /** A tulip: a three-pointed cup on a stem between two leaves. */
  tulip: (cut) => (
    <g>
      <path d="M24 27v17.5" {...stroke(2.8)} />
      <path d="M23 44c-6-1.6-10.4-7-11.6-14.4 6.2 2.6 10.2 7.6 11.6 14.4zM25 44c6-1.6 10.4-7 11.6-14.4-6.2 2.6-10.2 7.6-11.6 14.4z" fill={W} />
      <path d="M14 6.5l5.6 6L24 4.5l4.4 8 5.6-6c2.4 7 2 14.6-1.8 19-2.4 2.8-5.2 3.8-8.2 3.8s-5.8-1-8.2-3.8c-3.8-4.4-4.2-12-1.8-19z" fill={W} />
      <path d="M19.6 12.5c.4 6 1.8 11 4.4 16" fill="none" stroke={cut} strokeWidth="1.4" strokeLinecap="round" />
    </g>
  ),
  /** A scallop shell, its ribs fanning from the hinge. */
  shell: (cut) => {
    const angles = Array.from({ length: 8 }, (_, k) => 200 + k * 20);
    const rim = angles.map((a) => polar(a, 18, 24, 27));
    const bulges = angles.slice(1).map((a) => polar(a - 10, 20.6, 24, 27));
    const f = (p: [number, number]) => p.map((v) => v.toFixed(2)).join(" ");
    const d = `M24 41L${f(rim[0])}${bulges.map((b, i) => `Q${f(b)} ${f(rim[i + 1])}`).join("")}Z`;
    return (
      <g>
        <path d={d} fill={W} />
        <path d="M17.6 38h12.8l-1.6 5.6h-9.6z" fill={W} />
        {angles.slice(1, -1).map((a) => {
          const [x, y] = polar(a, 16.6, 24, 27);
          return <path key={a} d={`M24 37.6L${x.toFixed(2)} ${y.toFixed(2)}`} stroke={cut} strokeWidth="1.5" strokeLinecap="round" />;
        })}
        <path d="M17.6 38h12.8" stroke={cut} strokeWidth="1.2" />
      </g>
    );
  },
  /** A two-masted sailing ship, square sails set and pennants flying, a raised stern. */
  ship: () => (
    <g fill={W}>
      <path d="M3 31.5h42l-5 9H9.4z" />
      <path d="M34 27h10.5v4.5H34z" />
      <path d="M16.5 4v28M31.5 6v26" {...stroke(1.8)} />
      <path d="M9.6 12.6h13.8c1.8 4 1.8 9.4 0 13.4H9.6c1.8-4 1.8-9.4 0-13.4zM24.6 14h13.8c1.8 3.8 1.8 8.8 0 12.6H24.6c1.8-3.8 1.8-8.8 0-12.6z" />
      <path d="M12 6.8h9c1 1.4 1 3.2 0 4.6h-9c1-1.4 1-3.2 0-4.6zM27 8.6h9c1 1.4 1 3.2 0 4.6h-9c1-1.4 1-3.2 0-4.6z" />
      <path d="M16.5 3.4l6 1.6-6 1.6zM31.5 5.4l6 1.6-6 1.6z" />
    </g>
  ),
};

export const CHARGES: Record<string, (cut: string) => ReactNode> = { ...MOTIFS, ...NEW, ...CALIFORNIA, ...MORE };
