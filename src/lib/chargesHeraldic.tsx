import type { ReactNode } from "react";
import { ILMARA_CHARGES } from "./chargesIlmara";

/**
 * Heraldic charges: beasts, birds, plants, crowns, arms, ships and buildings drawn the way they stand on real
 * flags and coats of arms. Same format as charges.tsx: white on a 48×48 box, `cut` where the field shows through.
 * Beasts face dexter (the viewer's left), as heraldry has them.
 */

const W = "#fff";
type P = readonly [number, number];
/** A point on a centre line with the width of the shape there. */
type Q = readonly [number, number, number];
type Draw = (cut: string) => ReactNode;

const r2 = (v: number) => String(Math.round(v * 100) / 100);
const pt = (p: readonly number[]) => `${r2(p[0])} ${r2(p[1])}`;

const polar = (deg: number, r: number, cx = 24, cy = 24): [number, number] => {
  const a = (deg * Math.PI) / 180;
  return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
};

function starPath(
  n: number,
  outer: number,
  inner: number,
  cx = 24,
  cy = 24,
  turn = -90,
) {
  const pts = Array.from({ length: n * 2 }, (_, k) =>
    polar(turn + (k * 180) / n, k % 2 ? inner : outer, cx, cy),
  );
  return `M${pts.map(pt).join("L")}Z`;
}

/** Cubic segments of a smooth (Catmull-Rom) curve through `pts`, starting from pts[0] (no move-to). */
function curveTo(pts: readonly P[], closed = false) {
  const n = pts.length;
  const at = (i: number) =>
    closed ? pts[(i + n) % n] : pts[Math.max(0, Math.min(n - 1, i))];
  let d = "";
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const [p0, p1, p2, p3] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    d += `C${pt([p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6])} ${pt([p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6])} ${pt(p2)}`;
  }
  return d;
}

/** A smooth closed shape through `pts`. */
const blob = (pts: readonly P[]) => `M${pt(pts[0])}${curveTo(pts, true)}Z`;
/** A smooth open line through `pts` (for strokes). */
const line = (pts: readonly P[]) => `M${pt(pts[0])}${curveTo(pts)}`;

/**
 * A tapering limb along a smooth centre line: each point carries the width there, so a leg can run thick at
 * the haunch and thin at the paw, a horn to a point, a feather to its tip. The ends are rounded.
 */
function taper(pts: readonly Q[]) {
  const n = pts.length;
  const dir = (i: number) => {
    const a = pts[Math.max(0, i - 1)];
    const b = pts[Math.min(n - 1, i + 1)];
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [(b[0] - a[0]) / l, (b[1] - a[1]) / l];
  };
  const L: P[] = [];
  const R: P[] = [];
  pts.forEach((p, i) => {
    const [dx, dy] = dir(i);
    const h = p[2] / 2;
    L.push([p[0] - dy * h, p[1] + dx * h]);
    R.push([p[0] + dy * h, p[1] - dx * h]);
  });
  const cap = (a: P, b: P, i: number, s: number) => {
    const [dx, dy] = dir(i);
    const k = pts[i][2] * 0.66 * s;
    return `C${pt([a[0] + dx * k, a[1] + dy * k])} ${pt([b[0] + dx * k, b[1] + dy * k])} ${pt(b)}`;
  };
  const Rr = [...R].reverse();
  return `M${pt(L[0])}${curveTo(L)}${cap(L[n - 1], R[n - 1], n - 1, 1)}${curveTo(Rr)}${cap(R[0], L[0], 0, -1)}Z`;
}

const F = ({ d }: { d: string }) => <path d={d} fill={W} />;
const T = ({ q }: { q: readonly Q[] }) => <path d={taper(q)} fill={W} />;
const cutLine = (cut: string, d: string, w = 1.2) => (
  <path
    d={d}
    fill="none"
    stroke={cut}
    strokeWidth={w}
    strokeLinecap="round"
    strokeLinejoin="round"
  />
);
const strokeW = (w: number) =>
  ({
    fill: "none",
    stroke: W,
    strokeWidth: w,
    strokeLinecap: "round",
    strokeLinejoin: "round",
  }) as const;
const mirror = (node: ReactNode) => (
  <g transform="translate(48 0) scale(-1 1)">{node}</g>
);

/** Three claws fanning from (x, y) towards `ang` degrees. */
function claws(x: number, y: number, ang: number, len = 3.4, w = 1.7) {
  return (
    <g>
      {[-34, 0, 34].map((o) => {
        const [mx, my] = polar(ang + o * 0.8, len * 0.55, x, y);
        const [ex, ey] = polar(ang + o, len, x, y);
        return (
          <path
            key={o}
            d={taper([
              [x, y, w],
              [mx, my, w * 0.75],
              [ex, ey, 0.25],
            ])}
            fill={W}
          />
        );
      })}
    </g>
  );
}

/** A lock of mane or a flame tongue: a curved taper from a root to a point. */
const lock = (
  x: number,
  y: number,
  ang: number,
  len: number,
  w: number,
  bend = 25,
) => {
  const [mx, my] = polar(ang + bend * 0.4, len * 0.55, x, y);
  const [ex, ey] = polar(ang + bend, len, x, y);
  return taper([
    [x, y, w],
    [mx, my, w * 0.7],
    [ex, ey, 0.3],
  ]);
};

/* ───────────────────────────── beasts ───────────────────────────── */

/** A maned head facing dexter, its jaws open and tongue out; `cx, cy` is the back of the skull. */
function lionHead(cut: string, cx: number, cy: number) {
  return (
    <g>
      {[-120, -80, -40, 0, 40, 80, 115].map((a, i) => (
        <path
          key={a}
          d={lock(...polar(a, 3.5, cx, cy), a, i % 2 ? 7.6 : 8.6, 5.2, 28)}
          fill={W}
        />
      ))}
      <circle cx={cx} cy={cy} r="5.6" fill={W} />
      <F
        d={`M${pt([cx - 1, cy - 5.6])}L${pt([cx - 6.6, cy - 4.4])}L${pt([cx - 9.6, cy - 2.8])}L${pt([cx - 10, cy - 0.6])}L${pt([cx - 6.2, cy + 0.6])}L${pt([cx - 9.2, cy + 1.8])}L${pt([cx - 8, cy + 4.2])}L${pt([cx - 1, cy + 5.2])}Z`}
      />
      <path
        d={taper([
          [cx - 7, cy + 0.9, 1.6],
          [cx - 10.4, cy + 1.6, 1.2],
          [cx - 11.6, cy + 0.4, 0.4],
        ])}
        fill={W}
      />
      <path d={`M${pt([cx - 3, cy - 6])}l1.2-3 2.2 3.2z`} fill={W} />
      <circle cx={cx - 5} cy={cy - 2.6} r="1" fill={cut} />
      {cutLine(
        cut,
        `M${pt([cx - 9.6, cy - 0.8])}L${pt([cx - 5.6, cy + 0.4])}`,
        0.9,
      )}
    </g>
  );
}

/** A lion rampant: rearing on one hind leg, forepaws raised, the tail curled up behind with its tuft. */
const lionRampant: Draw = (cut) => (
  <g>
    <T
      q={[
        [34, 30, 2.6],
        [40.5, 27.5, 2.4],
        [42, 20.5, 2.2],
        [38.4, 15.6, 2],
        [39, 10.6, 1.8],
        [42, 8.6, 1.6],
      ]}
    />
    {[-60, -10, 40].map((a) => (
      <path key={a} d={lock(42, 8.6, a, 4.6, 2.6, 18)} fill={W} />
    ))}
    <T
      q={[
        [20, 16.5, 10.5],
        [24, 23, 8.4],
        [28, 29, 9.4],
        [30.5, 32.5, 8.6],
      ]}
    />
    <T
      q={[
        [20, 18.5, 5.6],
        [14, 20.5, 4.2],
        [9, 18, 3.4],
      ]}
    />
    {claws(8.4, 17.6, -150)}
    <T
      q={[
        [22.5, 23.5, 5.4],
        [16.5, 27.5, 4.2],
        [11, 27, 3.4],
      ]}
    />
    {claws(10.4, 27, -175)}
    <T
      q={[
        [27, 31.5, 6.4],
        [20.5, 33.5, 4.6],
        [16, 38.5, 3.6],
      ]}
    />
    {claws(15.6, 39, 130)}
    <T
      q={[
        [31, 33.5, 6.6],
        [34, 39, 4.6],
        [30, 43.6, 3.6],
        [25.5, 44.2, 3.2],
      ]}
    />
    {claws(25, 44.2, 180, 3)}
    {lionHead(cut, 17, 10.5)}
    {cutLine(cut, "M24.6 28.6c-1.8 1.6-3 3.4-3.6 5.4", 1)}
  </g>
);

/** A walking beast for the lion passant, tiger and leopard: body level, the dexter forepaw raised, the tail up. */
function passant(cut: string, kind: "lion" | "tiger" | "leopard") {
  const lion = kind === "lion";
  return (
    <g>
      {lion ? (
        <>
          <T
            q={[
              [38, 22, 2.6],
              [43, 18, 2.4],
              [43, 11.6, 2.2],
              [39, 9, 2],
              [35.6, 11, 1.8],
            ]}
          />
          {[150, 200, 250].map((a) => (
            <path key={a} d={lock(35.6, 11, a, 4.4, 2.6, -18)} fill={W} />
          ))}
        </>
      ) : (
        <T
          q={[
            [38, 23, 3],
            [43, 26, 2.6],
            [45, 32, 2.4],
            [43.4, 37, 2.2],
            [45, 40, 2],
          ]}
        />
      )}
      <T
        q={[
          [14.5, 23, 10],
          [22, 24, 8.4],
          [30, 23.6, 8.6],
          [37.5, 23.4, 9],
        ]}
      />
      <T
        q={[
          [16, 25, 5],
          [11, 29, 4],
          [7, 27, 3.2],
        ]}
      />
      {claws(6.4, 26.6, -160)}
      <T
        q={[
          [19, 26, 5.6],
          [18.4, 33, 4.2],
          [17.6, 39, 3.6],
          [14, 40.4, 3],
        ]}
      />
      {claws(13.4, 40.4, 180, 2.8)}
      <T
        q={[
          [37, 25, 6.6],
          [39.6, 31.6, 4.4],
          [37.4, 38.6, 3.6],
          [34, 40.4, 3],
        ]}
      />
      {claws(33.4, 40.4, 180, 2.8)}
      <T
        q={[
          [32.4, 26, 5.6],
          [30.6, 32.4, 4.2],
          [30.4, 38.8, 3.4],
          [27, 40.4, 3],
        ]}
      />
      {claws(26.4, 40.4, 180, 2.8)}
      {lion ? (
        lionHead(cut, 13.4, 16)
      ) : (
        <g>
          <F d="M17 14.2c-2.2-2.6-6-3.4-9-2.2L5.6 15l-2 .6.4 2.6 2.2 1.4-.8 1.6c2 1 4.8 1.4 7.6.8 3-.6 5.4-2.4 6.4-4.6z" />
          <F d="M13.4 12.2l1.4-3.6 2.6 3.4z" />
          <circle cx="9.2" cy="15.2" r="1" fill={cut} />
          {cutLine(cut, "M4.4 18.2l3.2.2", 0.9)}
        </g>
      )}
      {kind === "tiger" &&
        cutLine(
          cut,
          "M20 19.6l1 4.2M24.2 19.8l1.2 5M28.4 19.4l.8 5.2M32.6 19.4l-.2 4.6M36.4 19.6l-1 4M16.8 21l1.4 3",
          1.5,
        )}
      {kind === "leopard" && (
        <g fill={cut}>
          {[
            [21, 21.6],
            [25.6, 22.6],
            [30, 21.2],
            [34.4, 22.6],
            [23.4, 25.6],
            [28, 25.8],
            [32.4, 25.8],
            [18.4, 24],
          ].map(([x, y]) => (
            <circle key={`${x}${y}`} cx={x} cy={y} r="1.15" />
          ))}
        </g>
      )}
    </g>
  );
}

/** An eagle's wing displayed: the arm raised to a point, the flight feathers fanning down and out. */
function eagleWing(cut: string, lift = 0) {
  const tips: [P, P][] = [
    [
      [8, 5.6],
      [2.6, 11.2],
    ],
    [
      [10, 8],
      [2.8, 16],
    ],
    [
      [12.4, 10.4],
      [4.4, 20.4],
    ],
    [
      [15, 12.6],
      [7.6, 24.2],
    ],
    [
      [17.6, 14.6],
      [12, 27],
    ],
    [
      [20, 16.6],
      [17, 28.4],
    ],
  ];
  return (
    <g transform={`translate(0 ${lift})`}>
      {tips.map(([b, t], i) => (
        <path
          key={i}
          d={taper([
            [b[0], b[1], 4.6],
            [(b[0] + t[0]) / 2, (b[1] + t[1]) / 2 + 0.4, 3.8],
            [t[0], t[1], 1.2],
          ])}
          fill={W}
        />
      ))}
      <F d="M22.6 15.4C17 13.8 11 9 6.4 2.6 6 6.4 7.4 9.6 9.6 12.4 12.6 16.4 17.4 19.6 21.6 21.6z" />
      {cutLine(cut, "M8.8 10.4c3.6 4.6 7.8 7.6 12.4 9.4", 1)}
    </g>
  );
}

/** An eagle's head facing dexter at (x, y): round crown, a strong hooked beak, the eye cut. */
function eagleHead(cut: string, x: number, y: number, s = 1) {
  const p = (dx: number, dy: number) => pt([x + dx * s, y + dy * s]);
  return (
    <g>
      <circle cx={x} cy={y} r={4.3 * s} fill={W} />
      <F
        d={`M${p(-2, -3.4)}C${p(-5.6, -4)} ${p(-8.6, -2.2)} ${p(-8.8, 1.8)}C${p(-8, 0.8)} ${p(-7.2, 0.4)} ${p(-6, 0.6)}L${p(-2.2, 2.6)}Z`}
      />
      <F
        d={`M${p(2.6, 2.4)}L${p(5.4, 5.6)}L${p(3.4, 5.4)}L${p(4.2, 7.4)}L${p(0.4, 4.2)}Z`}
      />
      <circle cx={x - 1.6 * s} cy={y - 1.2 * s} r={0.95 * s} fill={cut} />
      {cutLine(cut, `M${p(-6.2, -0.2)}L${p(-2.6, 0.4)}`, 0.8 * s)}
    </g>
  );
}

/** A displayed eagle's legs with talons spread, and its fanned tail. */
function eagleLower(cut: string) {
  return (
    <g>
      <F d="M20.4 31.6L15.2 44.4l4-1.6 2.4 2 2.4-2.4 2.4 2.4 2.4-2 4 1.6-5.2-12.8z" />
      {cutLine(cut, "M21.6 37.6l-1.2 4.6M24 37.6v5.4M26.4 37.6l1.2 4.6", 0.9)}
      <T
        q={[
          [21, 30, 3.4],
          [17, 33.4, 2.6],
          [14.6, 34.2, 2],
        ]}
      />
      {claws(14.2, 34.2, 150, 3.2, 1.5)}
      <T
        q={[
          [27, 30, 3.4],
          [31, 33.4, 2.6],
          [33.4, 34.2, 2],
        ]}
      />
      {claws(33.8, 34.2, 30, 3.2, 1.5)}
    </g>
  );
}

const eagleDisplayed: Draw = (cut) => (
  <g>
    {eagleWing(cut)}
    {mirror(eagleWing(cut))}
    <path
      d={blob([
        [24, 13.6],
        [28.6, 18],
        [28.4, 26],
        [24, 33],
        [19.6, 26],
        [19.4, 18],
      ])}
      fill={W}
    />
    {eagleLower(cut)}
    {cutLine(cut, "M21.4 22.4l2.6 2 2.6-2M21.4 26.4l2.6 2 2.6-2", 1)}
    {eagleHead(cut, 24.6, 10.2, 1.1)}
  </g>
);

const doubleEagle: Draw = (cut) => {
  const head = (
    <g>
      <T
        q={[
          [22.6, 17, 4.6],
          [19.4, 12.4, 3.8],
          [16.8, 9.6, 3.4],
        ]}
      />
      {eagleHead(cut, 16, 8)}
      <F d="M13 3.6l1.4 1.6 1.6-2.4 1.6 2.4 1.4-1.6v-1z" />
    </g>
  );
  return (
    <g>
      {eagleWing(cut, 2)}
      {mirror(eagleWing(cut, 2))}
      <path
        d={blob([
          [24, 15],
          [28.6, 19],
          [28.4, 26],
          [24, 33],
          [19.6, 26],
          [19.4, 19],
        ])}
        fill={W}
      />
      {eagleLower(cut)}
      {cutLine(cut, "M21.4 22.4l2.6 2 2.6-2M21.4 26.4l2.6 2 2.6-2", 1)}
      {head}
      {mirror(head)}
    </g>
  );
};

/** A griffin segreant: an eagle's head, wings and talons on a lion's hindquarters, rearing. */
const griffin: Draw = (cut) => (
  <g>
    <T
      q={[
        [33, 31, 2.6],
        [40, 30, 2.4],
        [43, 24, 2.2],
        [41, 18.6, 2],
      ]}
    />
    {[-130, -80, -30].map((a) => (
      <path key={a} d={lock(41, 18.6, a, 4.4, 2.6, 18)} fill={W} />
    ))}
    <g transform="translate(46 -2) scale(-1 1) rotate(-12 24 24)">
      {eagleWing(cut)}
    </g>
    <T
      q={[
        [19.5, 15, 9.6],
        [23.6, 22.6, 8.4],
        [27.6, 28.6, 9.2],
        [30, 32.4, 8.4],
      ]}
    />
    <T
      q={[
        [19.6, 18.4, 4.6],
        [14, 19.6, 3.4],
        [9.6, 16.4, 2.6],
      ]}
    />
    {claws(9, 15.8, -140, 3.8, 1.5)}
    <T
      q={[
        [22, 23, 4.6],
        [16, 26.6, 3.4],
        [10.6, 26, 2.6],
      ]}
    />
    {claws(10, 26, -170, 3.8, 1.5)}
    <T
      q={[
        [26.6, 31, 6.2],
        [20.4, 33.4, 4.6],
        [16, 38.4, 3.6],
      ]}
    />
    {claws(15.6, 39, 130)}
    <T
      q={[
        [30.6, 33.4, 6.4],
        [33.6, 39, 4.6],
        [29.6, 43.6, 3.6],
        [25.2, 44.2, 3.2],
      ]}
    />
    {claws(24.6, 44.2, 180, 3)}
    <T
      q={[
        [21, 17, 6.4],
        [18.6, 11, 5],
      ]}
    />
    <F d="M19.6 6.4l2.8-4.6.4 6.2z" />
    {eagleHead(cut, 17.8, 9.2, 1.05)}
    {cutLine(cut, "M18.4 14.6c1.6 2 3.4 3.4 5.4 4.2", 1)}
  </g>
);

/** A dragon passant, the Welsh way: a forepaw raised, a bat wing up, the tail curled and barbed. */
const dragon: Draw = (cut) => (
  <g>
    <F d="M23 23.6C21.4 18 21 13 23.4 9.4 25 6.6 27.6 4.6 31 3.2l4 .2c-1.2.6-2 1.4-2.6 2.2C36.6 4 40 4.8 42.4 7c-1.6.2-2.8.8-3.6 1.6 3.4.6 5.8 2.8 7 6-1.4-.4-2.8-.4-4 .2 2.2 1.6 3.4 4 3.4 6.8-2.6-1.6-5.8-1.4-8 .8-2.4-1.2-5.2-1.2-7.4.6-2.6-1.2-5.4-.8-7.8.4z" />
    {cutLine(
      cut,
      "M24.8 19.6c-.4-5.4 1.4-9.4 6.4-12.8M27.8 20.6c1.8-4.8 5.6-8.2 11-10.6M31.6 21.4c3.2-2.6 7-4 12-4.2",
      1.1,
    )}
    <T
      q={[
        [33, 28, 4],
        [39.6, 33, 3.2],
        [45, 30.4, 2.6],
        [45.6, 24.6, 2.2],
        [42.6, 22, 1.8],
      ]}
    />
    <F d="M43.4 21.6l-5.4-2.8 1.4 5.6 1.8-2.2z" />
    <T
      q={[
        [16.4, 26, 8.6],
        [25, 28, 10],
        [34, 27.6, 8],
      ]}
    />
    <T
      q={[
        [18.6, 25, 6.4],
        [15.6, 19, 5.2],
        [14.8, 13.6, 4.6],
      ]}
    />
    <F d="M17 9.4L14.6 8.2C10.6 8.4 7 9 3.6 10L2.4 11.8l2.4.8L11.4 13 4.4 14.4l-.8 1.6c3.4.8 7 1.2 10.6.8l3.4-1.8z" />
    <path
      d={taper([
        [15.2, 9, 2.4],
        [18.6, 6.4, 1.8],
        [22.4, 5.4, 0.4],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [5.6, 13.4, 1],
        [2.6, 14.6, 0.8],
        [1, 16.6, 0.3],
      ])}
      fill={W}
    />
    <F d="M1.2 17.8l-.6-2.6 2 1.4z" />
    <circle cx="11.6" cy="10.8" r="0.95" fill={cut} />
    {[
      [17.8, 13.6],
      [18.6, 17.4],
      [19.6, 21],
    ].map(([x, y]) => (
      <path key={x} d={`M${x} ${y}l2.8-1.4-.8 3.2z`} fill={W} />
    ))}
    <T
      q={[
        [17, 28, 4.8],
        [12.4, 31.4, 3.8],
        [8.6, 29, 3.2],
      ]}
    />
    {claws(8, 28.6, -150, 3.2)}
    <T
      q={[
        [20, 30, 5.4],
        [19.4, 35.6, 4],
        [17.4, 40.4, 3.4],
      ]}
    />
    {claws(17, 40.8, 160, 3.2)}
    <T
      q={[
        [32, 29.6, 6],
        [36, 35, 4.2],
        [33.4, 40.4, 3.4],
      ]}
    />
    {claws(33, 40.8, 160, 3.2)}
    <T
      q={[
        [28.6, 30.6, 5.4],
        [27.6, 35.6, 4],
        [25.6, 40.4, 3.4],
      ]}
    />
    {claws(25.2, 40.8, 160, 3.2)}
    {cutLine(cut, "M21.4 31.6c-.4-1.8-.2-3.4.6-5", 1)}
  </g>
);

/** A bear rampant: heavy, rearing, its forepaws raised with long claws. */
const bearRampant: Draw = (cut) => (
  <g>
    <T
      q={[
        [21, 16, 12],
        [25.6, 25, 14],
        [28.6, 32.6, 11.4],
      ]}
    />
    <circle cx="34.4" cy="32.6" r="2.4" fill={W} />
    <path
      d={blob([
        [13, 6.4],
        [19.6, 4.8],
        [24.6, 8.6],
        [24, 14.6],
        [18, 16.4],
        [12, 14.4],
        [6.4, 12.6],
        [5, 10.2],
        [7.6, 8],
      ])}
      fill={W}
    />
    <circle cx="21" cy="4.4" r="2.6" fill={W} />
    {cutLine(cut, "M20.2 4.8l.8 1.2", 1.2)}
    <circle cx="13.4" cy="8.8" r="1" fill={cut} />
    {cutLine(cut, "M6.8 12.2c1.4.4 2.8.4 4.2 0", 1)}
    <T
      q={[
        [21, 18, 7.4],
        [14.4, 17.4, 6],
        [9.6, 13.6, 5],
      ]}
    />
    {claws(8.4, 12.6, -130, 4.4, 2)}
    <T
      q={[
        [22.6, 24.4, 7.4],
        [16, 27.4, 6],
        [10.4, 25.8, 5],
      ]}
    />
    {claws(8.8, 25.4, -170, 4.4, 2)}
    <T
      q={[
        [25, 34, 8.4],
        [21.6, 39.4, 6.6],
        [16.6, 42.6, 5.4],
      ]}
    />
    {claws(14.4, 42.8, 175, 3.6, 2)}
    <T
      q={[
        [31, 35, 8.4],
        [31, 40.8, 6.6],
        [26.4, 43.6, 5.4],
      ]}
    />
    {claws(24.4, 43.8, 180, 3.6, 2)}
    {cutLine(cut, "M20.4 32c1.6-1.8 3.8-2.8 6-3", 1.2)}
  </g>
);

/** Legs, each a list of widths along its line, ending in a hoof. */
function hoofLegs(legs: readonly (readonly Q[])[], hoof = 2.6) {
  return legs.map((q, i) => {
    const [x, y] = q[q.length - 1];
    return (
      <g key={i}>
        <T q={q} />
        <path
          d={`M${pt([x - hoof * 0.6, y - 0.6])}h${r2(hoof * 1.1)}l${r2(hoof * 0.2)} ${r2(hoof * 0.9)}h${r2(-hoof * 1.5)}z`}
          fill={W}
        />
      </g>
    );
  });
}

/** Antlers branching up and back from (x, y): a beam with tines, `scale` sized. */
function antler(x: number, y: number, s = 1, flip = false) {
  const k = flip ? -1 : 1;
  const P = (dx: number, dy: number, w: number): Q => [
    x + dx * s * k,
    y + dy * s,
    w * s,
  ];
  return (
    <g>
      <T
        q={[
          P(0, 0, 2.4),
          P(1.6, -4.6, 2),
          P(4.6, -8, 1.7),
          P(9, -9.6, 1.2),
          P(13, -8.4, 0.4),
        ]}
      />
      <T q={[P(0.8, -2.4, 1.6), P(-3, -4.4, 1.1), P(-5, -7.4, 0.3)]} />
      <T q={[P(2.6, -6.4, 1.5), P(1.6, -10.6, 0.9), P(2.4, -13.4, 0.3)]} />
      <T q={[P(6.2, -8.8, 1.4), P(6.8, -12.4, 0.8), P(8.4, -14.4, 0.3)]} />
      <T q={[P(10, -9.4, 1.1), P(12.4, -12.4, 0.6), P(13.2, -14, 0.3)]} />
    </g>
  );
}

/** A stag trippant: walking, the dexter forefoot raised, its antlers branching. */
const stag: Draw = (cut) => (
  <g>
    <path
      d={blob([
        [36, 21.4],
        [39.6, 19.6],
        [39.2, 23],
      ])}
      fill={W}
    />
    <T
      q={[
        [14.6, 25, 9],
        [24, 26, 8.2],
        [33.6, 24.6, 9],
      ]}
    />
    <T
      q={[
        [15.6, 24, 6.4],
        [13, 18, 4.8],
        [12.6, 13.6, 4.4],
      ]}
    />
    <path
      d={blob([
        [15, 11.4],
        [10.6, 11],
        [6.6, 12.6],
        [4, 14.6],
        [5, 16.2],
        [9.6, 16],
        [13.6, 16.4],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [13.6, 12.4, 2.4],
        [17, 11, 1.8],
        [19.4, 11.2, 0.4],
      ])}
      fill={W}
    />
    {antler(12.6, 11.2, 1.05)}
    {antler(11.2, 11.4, 0.85, true)}
    <circle cx="10" cy="13.4" r="0.9" fill={cut} />
    <T
      q={[
        [16.4, 27.6, 4],
        [12.6, 31.2, 2.8],
        [14.4, 35.6, 2.2],
      ]}
    />
    <path d="M13.2 35.6l2.6.4.2 2.2-2.6-.4z" fill={W} />
    {hoofLegs([
      [
        [18.6, 28.6, 4],
        [18, 34.6, 2.6],
        [17.6, 41, 2.2],
      ],
      [
        [31.6, 27.6, 5.4],
        [34.4, 33, 3],
        [33, 41, 2.2],
      ],
      [
        [28.4, 28.6, 4.2],
        [28.2, 34.6, 2.6],
        [27.6, 41, 2.2],
      ],
    ])}
    {cutLine(cut, "M30 23.6c1.6 1.4 2.6 3 3 4.8", 1)}
  </g>
);

/** A reindeer walking: heavy antlers with the brow shovel, the throat bearded. */
const reindeer: Draw = (cut) => (
  <g>
    <path
      d={blob([
        [37, 22],
        [40, 21],
        [39.4, 24],
      ])}
      fill={W}
    />
    <T
      q={[
        [14.6, 26, 10],
        [24, 27, 9.2],
        [34, 25.6, 9.6],
      ]}
    />
    <T
      q={[
        [15.6, 25, 7.4],
        [13.4, 19, 5.6],
        [12.8, 15, 4.8],
      ]}
    />
    <F d="M12 20.4l-1.8 5.4 3.6-1.2.8 3 2-3.4z" />
    <path
      d={blob([
        [15, 12.6],
        [10.4, 12.2],
        [6.2, 13.8],
        [3.6, 16],
        [4.8, 17.8],
        [9.6, 17.4],
        [13.6, 17.8],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [13.6, 13.6, 2.4],
        [17, 12.4, 1.8],
        [19.2, 12.8, 0.4],
      ])}
      fill={W}
    />
    <T
      q={[
        [13, 12.4, 2.6],
        [12.4, 7.4, 2.2],
        [15.4, 3.6, 1.8],
        [21, 2, 1.2],
        [25.6, 3, 0.5],
      ]}
    />
    <T
      q={[
        [15.4, 3.8, 1.4],
        [15, 0.6, 0.4],
      ]}
    />
    <T
      q={[
        [19, 2.4, 1.3],
        [19.6, -0.2, 0.4],
      ]}
    />
    <T
      q={[
        [12.6, 9.6, 1.8],
        [8.6, 8.6, 1.4],
        [5.6, 6, 0.6],
      ]}
    />
    <F d="M12.4 11.2c-2.6 0-4.6 1.2-6 3l1.6.6c1.2-1.2 2.6-1.6 4.2-1.4z" />
    <circle cx="9.6" cy="14.8" r="0.9" fill={cut} />
    {hoofLegs(
      [
        [
          [17, 29.4, 4.6],
          [16.6, 35.6, 3],
          [16.2, 41.6, 2.6],
        ],
        [
          [20.6, 29.6, 4],
          [21.4, 35.6, 2.8],
          [20.6, 41.6, 2.6],
        ],
        [
          [32, 29, 5.8],
          [34.4, 34.6, 3.4],
          [33.4, 41.6, 2.6],
        ],
        [
          [28.6, 29.6, 4.6],
          [28.6, 35.6, 3],
          [28, 41.6, 2.6],
        ],
      ],
      3,
    )}
  </g>
);

/** An ibex statant on a rock, its great ridged horns swept back over its shoulders. */
const ibex: Draw = (cut) => (
  <g>
    <F d="M4 44l6-6.4 4.4 2 5-4.6 7.4 3.4 5.4-3.2 5 3.6 4.6-1.6L46 44z" />
    <path
      d={blob([
        [36, 20.6],
        [38.8, 17.4],
        [38.6, 21.6],
      ])}
      fill={W}
    />
    <T
      q={[
        [15, 23, 9.4],
        [24, 24, 8.6],
        [34, 22.6, 9.4],
      ]}
    />
    <T
      q={[
        [16, 22, 6.6],
        [13.4, 16, 5],
        [12.6, 12.6, 4.6],
      ]}
    />
    <path
      d={blob([
        [15, 10.6],
        [11, 10.4],
        [7, 12],
        [5, 14],
        [6.4, 15.6],
        [10.4, 15],
        [13.6, 15],
      ])}
      fill={W}
    />
    <F d="M7.4 15l-.6 4.4 2.4-1.6.6-3z" />
    <T
      q={[
        [13.4, 10.6, 3.8],
        [15.6, 5, 3.4],
        [20.6, 2.6, 2.8],
        [26.6, 3.6, 2.2],
        [30.6, 8, 1.4],
        [31.4, 12.6, 0.4],
      ]}
    />
    {cutLine(
      cut,
      "M15.4 7.4l2.2 1.2M17.6 4.6l1.4 2.2M20.8 3.4l.6 2.4M24.2 3.2l-.2 2.6M27.4 4.4l-1 2.2M29.6 7l-1.8 1.4",
      0.9,
    )}
    <path
      d={taper([
        [13.6, 11, 2],
        [16.8, 11.4, 1.4],
        [18.6, 12.8, 0.4],
      ])}
      fill={W}
    />
    <circle cx="10" cy="12.4" r="0.9" fill={cut} />
    {hoofLegs([
      [
        [17, 26, 4.4],
        [16.4, 31.6, 2.8],
        [15.4, 37, 2.4],
      ],
      [
        [20.4, 26.6, 4],
        [21, 32, 2.6],
        [20.6, 36.4, 2.4],
      ],
      [
        [32, 25.6, 5.6],
        [34.4, 31, 3.2],
        [33, 37, 2.4],
      ],
      [
        [28.6, 26.4, 4.4],
        [28.4, 32, 2.8],
        [27.6, 37.4, 2.4],
      ],
    ])}
  </g>
);

/** A horse rampant: reared on its hind legs, forelegs tucked, mane and tail flying. */
const horseRampant: Draw = (cut) => (
  <g>
    <F d="M32 29c5.6-.4 9.4 3.4 10.6 9.4.6 2.6 1.6 4.4 3.4 5.6-4 .4-7.4-1-9.4-4-1.6-2.4-2.6-4.4-5.4-5.8z" />
    <T
      q={[
        [21, 18, 10],
        [25.4, 25, 9.2],
        [29.6, 31, 10],
      ]}
    />
    <T
      q={[
        [21.6, 20, 9.4],
        [18.6, 13, 7.6],
        [16.6, 8.6, 6.4],
      ]}
    />
    <path
      d={blob([
        [19.6, 6],
        [15.4, 3.6],
        [10.6, 6.6],
        [6, 10.6],
        [4.6, 13.4],
        [6.6, 15.2],
        [11, 13.6],
        [16.6, 11.6],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [16, 5.6, 2.6],
        [17, 2.6, 1.6],
        [16.6, 0.8, 0.4],
      ])}
      fill={W}
    />
    {[
      [18.4, 6, 30],
      [20.4, 9.6, 30],
      [22, 13.4, 35],
      [23.4, 17, 40],
    ].map(([x, y, a]) => (
      <path key={y} d={lock(x, y, a, 7, 3.6, 30)} fill={W} />
    ))}
    <circle cx="13" cy="8.6" r="1" fill={cut} />
    {cutLine(cut, "M7.2 12.2l1.4 1", 1)}
    <T
      q={[
        [20.4, 21.4, 4.6],
        [14.4, 22.4, 3.4],
        [12.2, 27.4, 2.8],
      ]}
    />
    <path d="M10.6 27.6l3.4-.6.4 2.6-3.4.6z" fill={W} />
    <T
      q={[
        [22.4, 25, 4.6],
        [17, 28, 3.4],
        [15.6, 32.6, 2.8],
      ]}
    />
    <path d="M14 32.8l3.4-.6.4 2.6-3.4.6z" fill={W} />
    {hoofLegs(
      [
        [
          [27.6, 33, 6.4],
          [24, 37.6, 3.8],
          [25, 42.4, 3],
        ],
        [
          [31, 33, 6.4],
          [34.6, 37.6, 3.8],
          [34.4, 42.4, 3],
        ],
      ],
      3,
    )}
  </g>
);

/** A fish naiant: swimming level, fins set, its scales and gill cut. */
const fishNaiant: Draw = (cut) => (
  <g>
    <F d="M18 17.6c2-3.4 5.4-5.8 9.6-6.6l-1 3.2 4-2.4-.4 3.4 3.6-1.6c-.4 2.4-1.4 4-3 5.4z" />
    <F d="M21 30c.4 2.6 2 4.4 4.6 5.4l.2-3.8 3 2.2-.2-4z" />
    <path
      d={blob([
        [3.6, 24],
        [9, 19.4],
        [20, 16.6],
        [31, 17.8],
        [38.4, 22.6],
        [38.4, 25.4],
        [31, 30.4],
        [20, 31.4],
        [9, 28.6],
      ])}
      fill={W}
    />
    <F d="M37 24l8-9.4c-.8 3-1 6.2-.6 9.4-.4 3.2-.2 6.4.6 9.4z" />
    {cutLine(cut, "M11.6 19.6c1.8 2.8 1.8 6 0 8.8", 1.2)}
    <circle cx="7.6" cy="22.6" r="1.1" fill={cut} />
    {cutLine(cut, "M3.8 24.6l3 .2", 0.9)}
    <g fill="none" stroke={cut} strokeWidth="0.9" strokeLinecap="round">
      {[16, 21, 26, 31].map((x) =>
        [21, 25.4].map((y) => (
          <path key={`${x}${y}`} d={`M${x} ${y - 2}a2.6 2.6 0 0 1 0 4.4`} />
        )),
      )}
    </g>
  </g>
);

/** A salmon hauriant: rising, the head up and the hooked jaw of a running fish, its back spotted. */
const salmon: Draw = (cut) => (
  <g>
    <T
      q={[
        [23.6, 3.4, 2],
        [23, 7, 7],
        [24, 14, 10.4],
        [25.4, 22, 9.6],
        [25, 30, 6.4],
        [23.6, 36.6, 3],
      ]}
    />
    <F d="M23.6 35.4l-8 9.2 8-3 8 3z" />
    <F d="M29 13.6l6.6 2.6-1.4 3 2.6 1.2-7.4 1z" />
    <F d="M20.4 26l-5 3.4 5.2 1z" />
    <F d="M26.8 28.6l4.6 3-4.8 1.2z" />
    <F d="M20 6.4c-1.4-.6-2-2-1.6-3.6l2.6 1.8z" />
    <circle cx="22" cy="8" r="1" fill={cut} />
    {cutLine(cut, "M20 11.4c2 1 4.6 1.2 7.2.6", 1.2)}
    {[
      [25.6, 16.4],
      [22, 18.4],
      [26.6, 21.6],
      [23, 23.4],
      [26, 26.4],
    ].map(([x, y]) => (
      <circle key={`${x}${y}`} cx={x} cy={y} r="0.95" fill={cut} />
    ))}
  </g>
);

/** A whale: the blunt head to dexter, spouting, its flukes raised behind. */
const whale: Draw = (cut) => (
  <g>
    <path
      d={taper([
        [4.6, 28, 12.6],
        [14, 28, 13],
        [25, 29.6, 10],
        [34, 29, 5.6],
        [40, 26, 2.6],
      ])}
      fill={W}
    />
    <F d="M39 26.6C40.4 22 43 19 47 18c-1.4 3-2 5.6-2 7.6 1 2 2.4 4.6 2.6 7.6-3.6-1-6.4-3.4-8.6-6.6z" />
    <F d="M16 33.6c-1.4 3.4-3.4 5.6-6.6 6.8 3.6.6 7-.6 9.8-3z" />
    <path d={lock(10, 21.4, -95, 8, 2.4, -30)} fill={W} />
    <path d={lock(10.6, 21.4, -85, 8, 2.4, 30)} fill={W} />
    {cutLine(cut, "M2.6 30.2c3.6.8 7.4.8 11 .2", 1)}
    <circle cx="13" cy="26.8" r="1" fill={cut} />
  </g>
);

/** A seal on an ice floe, its head raised, fore flipper planted. */
const sealAnimal: Draw = (cut) => (
  <g>
    <F d="M3 40.4l4.4-4.4h34l4.6 4.4-1.6 3.6H4.6z" />
    <T
      q={[
        [40, 34, 3],
        [34, 32.4, 8.4],
        [25, 30, 11],
        [17.4, 24.4, 8.6],
        [14.6, 17.4, 6.6],
      ]}
    />
    <path
      d={blob([
        [16.6, 13],
        [13, 11.6],
        [9, 13],
        [6.2, 15.4],
        [7, 17.4],
        [11, 17.4],
        [15.6, 18.4],
      ])}
      fill={W}
    />
    <F d="M38.6 33.6l7-4.6-1.8 4.4 2 3.4z" />
    <path
      d={taper([
        [19.6, 30.4, 4.4],
        [16.6, 34, 3.2],
        [13.4, 35.4, 1.6],
      ])}
      fill={W}
    />
    <circle cx="11.4" cy="14.4" r="1" fill={cut} />
    {cutLine(cut, "M6.4 16.2l2.6.2M7 17.6l-2.4.8", 0.8)}
  </g>
);

/** A wolf passant: lean, its jaws open and tongue out, the brush hanging. */
const wolf: Draw = (cut) => (
  <g>
    <T
      q={[
        [37, 21.6, 3.4],
        [41.6, 26, 4.4],
        [43.6, 33, 3.8],
        [44.6, 38, 0.6],
      ]}
    />
    <T
      q={[
        [15, 22.6, 9.4],
        [24, 24.4, 7.6],
        [33.4, 22.6, 8.4],
        [37.4, 21.6, 6.4],
      ]}
    />
    <T
      q={[
        [16, 22, 7],
        [13, 16.4, 5.4],
      ]}
    />
    <F d="M15.4 12.4l-1.4-6.2-3.2 4.4-3 .4L4 13l-2.2.6.2 1.8 4 .2-3.4 1.4.6 1.6 5.6.4 5.2-1z" />
    <path
      d={taper([
        [6, 15.8, 1.4],
        [3, 17, 1.2],
        [2, 18.6, 0.4],
      ])}
      fill={W}
    />
    <circle cx="10.8" cy="11.8" r="0.9" fill={cut} />
    {[
      [17, 17, 20],
      [18.6, 21.4, 30],
    ].map(([x, y, a]) => (
      <path key={y} d={lock(x, y, a, 5, 3, 30)} fill={W} />
    ))}
    {(
      [
        [
          [16.6, 26, 4.4],
          [16, 33, 3],
          [14.4, 40.4, 2.4],
        ],
        [
          [20, 26.6, 4],
          [21, 33, 2.8],
          [20.6, 40.4, 2.4],
        ],
        [
          [33, 25, 5.4],
          [36, 31, 3.2],
          [34.6, 40.4, 2.4],
        ],
        [
          [29.6, 26, 4.4],
          [29.4, 33, 3],
          [28.6, 40.4, 2.4],
        ],
      ] as Q[][]
    ).map((q, i) => (
      <g key={i}>
        <T q={q} />
        {claws(q[2][0] - 0.6, q[2][1] + 0.2, 175, 2.6, 1.5)}
      </g>
    ))}
  </g>
);

/** A boar passant: bristled back, the tusk curling from its jaw, the tail curled. */
const boar: Draw = (cut) => (
  <g>
    <path
      d={blob([
        [5, 25],
        [9, 18.6],
        [16, 14.6],
        [24, 13.4],
        [33, 15.6],
        [40, 19.6],
        [42, 25],
        [38, 30],
        [26, 31.6],
        [14, 31],
        [7, 28.6],
      ])}
      fill={W}
    />
    {Array.from({ length: 9 }, (_, k) => {
      const x = 13 + k * 3.2;
      const y = 16.6 - Math.sin((k / 8) * Math.PI) * 2.6;
      return (
        <path
          key={k}
          d={`M${r2(x - 1.6)} ${r2(y + 1)}l${r2(1.6 + k * 0.1)} -4.4 1.6 4.4z`}
          fill={W}
        />
      );
    })}
    <F d="M3 25.6l-.8-2.2L5.6 21l1.2 4.4z" />
    <F d="M15 16.6l1-4.8 3 4z" />
    <path
      d={taper([
        [7.6, 26.4, 1.8],
        [6.6, 23, 1.4],
        [8, 20.6, 0.3],
      ])}
      fill={W}
    />
    <circle cx="11.6" cy="20.4" r="1" fill={cut} />
    {cutLine(cut, "M7.6 27.2c1.8-.2 3.4-.8 4.8-1.8", 1)}
    {cutLine(cut, "M7 23.4l1.6 1.6", 0.9)}
    {hoofLegs([
      [
        [13, 28.6, 4.4],
        [12.6, 34, 3.2],
        [12, 38.6, 2.6],
      ],
      [
        [17, 29, 4.2],
        [17.4, 34, 3],
        [17, 38.6, 2.6],
      ],
      [
        [36, 27, 5.4],
        [37.4, 33, 3.4],
        [36.4, 38.6, 2.6],
      ],
      [
        [31.6, 28.6, 4.4],
        [31.4, 34, 3.2],
        [30.6, 38.6, 2.6],
      ],
    ])}
    <path
      d="M41.6 21.6c2.6-1.4 4.6 0 4.2 2-.4 1.8-2.6 1.6-2.4.2"
      {...strokeW(1.6)}
    />
  </g>
);

/** A bull's head caboshed: horns rising outward, ears spread, a ring through the muzzle. */
const bullHead: Draw = (cut) => {
  const side = (
    <g>
      <path
        d={taper([
          [17, 12.4, 4.6],
          [10.6, 11.6, 4],
          [5.6, 8, 3],
          [4.4, 2.6, 0.6],
        ])}
        fill={W}
      />
      <path
        d={blob([
          [15, 15],
          [9.6, 14],
          [5, 16.6],
          [8.6, 19.4],
          [14.6, 19.4],
        ])}
        fill={W}
      />
      {cutLine(cut, "M8 16.8c2-.4 4-.2 5.6.6", 1)}
    </g>
  );
  return (
    <g>
      {side}
      {mirror(side)}
      <path
        d={blob([
          [24, 9.6],
          [31.4, 11.4],
          [32.6, 18.6],
          [30.4, 27],
          [30.6, 34.6],
          [27.6, 40],
          [24, 40.8],
          [20.4, 40],
          [17.4, 34.6],
          [17.6, 27],
          [15.4, 18.6],
          [16.6, 11.4],
        ])}
        fill={W}
      />
      <path
        d="M20.6 10.6c1-1.6 2.2-2.4 3.4-2.4s2.4.8 3.4 2.4"
        {...strokeW(2.2)}
      />
      <path
        d="M19 20.4l3 1.6M29 20.4l-3 1.6"
        stroke={cut}
        strokeWidth="2"
        strokeLinecap="round"
      />
      <ellipse cx="21.4" cy="35.6" rx="1.4" ry="2" fill={cut} />
      <ellipse cx="26.6" cy="35.6" rx="1.4" ry="2" fill={cut} />
      <circle
        cx="24"
        cy="42.2"
        r="3.4"
        fill="none"
        stroke={cut}
        strokeWidth="2.6"
      />
      <circle cx="24" cy="42.2" r="3.4" {...strokeW(1.5)} />
    </g>
  );
};

/** A ram's head caboshed, its ridged horns coiled at either side. */
const ramHead: Draw = (cut) => {
  const spiral: Q[] = Array.from({ length: 15 }, (_, k) => {
    const t = k / 14;
    const [x, y] = polar(-70 - t * 400, 9.6 - t * 7, 11.4, 20);
    return [x, y, 6.6 - t * 4.4];
  });
  const side = (
    <g>
      <path d={taper([[18.6, 12, 6], ...spiral])} fill={W} />
      {cutLine(
        cut,
        "M12.4 10.8l.4 2.4M7.4 13l1.6 1.8M4.2 18.4l2.4.4M4.6 24.4l2.2-1M8.6 28.4l1.2-2",
        0.9,
      )}
    </g>
  );
  return (
    <g>
      {side}
      {mirror(side)}
      <path
        d={blob([
          [24, 9.4],
          [30, 11],
          [30.6, 19],
          [29, 30],
          [27.6, 38.6],
          [24, 41.4],
          [20.4, 38.6],
          [19, 30],
          [17.4, 19],
          [18, 11],
        ])}
        fill={W}
      />
      <path
        d="M19.8 21.6l3 1.4M28.2 21.6l-3 1.4"
        stroke={cut}
        strokeWidth="1.8"
        strokeLinecap="round"
      />
      {cutLine(cut, "M21.4 37.4l2.6 1.8 2.6-1.8M24 33.4v5.6", 1.1)}
      {cutLine(cut, "M21.2 13.6l2.8 2 2.8-2", 1)}
    </g>
  );
};

/** An elephant statant, its trunk raised in a curl, tusk and ear showing. */
const elephant: Draw = (cut) => (
  <g>
    <path
      d={blob([
        [12, 16],
        [20, 10.6],
        [32, 11],
        [41, 15.6],
        [43, 24],
        [40, 30.6],
        [26, 32.6],
        [14, 30],
      ])}
      fill={W}
    />
    <path
      d={blob([
        [16, 9.6],
        [8.6, 10.4],
        [6.6, 16.4],
        [8.6, 22],
        [13.4, 24.6],
        [16, 20],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [8.4, 18.6, 5.2],
        [6, 24, 3.8],
        [5, 29, 3],
        [3.4, 31.6, 2.4],
        [2.6, 28.4, 1.8],
      ])}
      fill={W}
    />
    {cutLine(cut, "M14.6 12.4c3.4 2 4.2 6.6 2.4 10.2-1 2-2.6 3-4.4 3", 1.3)}
    <path
      d={taper([
        [9.6, 22.4, 2.2],
        [7.6, 25.4, 1.6],
        [7.8, 27.8, 0.4],
      ])}
      fill={cut}
    />
    <circle cx="10.4" cy="15.6" r="1" fill={cut} />
    <path
      d={taper([
        [42.4, 20.4, 1.4],
        [45, 25.6, 1.1],
        [45.2, 30, 0.8],
      ])}
      fill={W}
    />
    {[
      [16.4, 26, 0.8],
      [22.2, 27.6, 1],
      [31.4, 27.6, 1],
      [37, 26, 0.8],
    ].map(([x, y, k]) => (
      <g key={x}>
        <path
          d={taper([
            [x, y, 6.6 * k + 1],
            [x + 0.2, 35, 5.4],
            [x, 42.4, 6],
          ])}
          fill={W}
        />
        {cutLine(cut, `M${x - 1.4} 42.6v-1.2M${x + 1.4} 42.6v-1.2`, 0.7)}
      </g>
    ))}
    {cutLine(cut, "M19.4 30c-.2 4-.2 8 0 12.4M34.2 30c-.2 4-.2 8 0 12.4", 0.9)}
  </g>
);

/* ───────────────────────────── birds ───────────────────────────── */

/** A bird's foot: a leg down to (x, y) with three toes forward and one back. */
function birdFoot(x: number, y: number, w = 1.4) {
  return (
    <g>
      {[
        [-4, 0.6],
        [-3.6, 2.2],
        [3, 0.8],
      ].map(([dx, dy], i) => (
        <path
          key={i}
          d={taper([
            [x, y, w],
            [x + dx, y + dy, w * 0.4],
          ])}
          fill={W}
        />
      ))}
    </g>
  );
}

/** A raven close: standing, wings folded, its heavy beak to dexter. */
const raven: Draw = (cut) => (
  <g>
    <path
      d={taper([
        [16, 15, 9],
        [24, 21.4, 12.6],
        [32, 28.6, 9],
        [41, 35.6, 5.6],
        [45, 38.6, 3],
      ])}
      fill={W}
    />
    <circle cx="14.6" cy="12.6" r="5.6" fill={W} />
    <F d="M11 9.6C7.6 9.6 4.6 10.6 2.4 13c2.6.6 6 1 9.4 1.6z" />
    <F d="M11.4 14.4L4.4 14.6l7.4 2.2z" />
    <circle cx="13.2" cy="11.2" r="1.05" fill={cut} />
    {cutLine(
      cut,
      "M19 16.6c4.4 3 8.6 7.4 12.6 12.4l8 6M21.4 23.6c3.6 2 7 4.4 10 7.4M28.6 22c2.4 3 5 5.6 8.2 8",
      1.1,
    )}
    <T
      q={[
        [22.4, 27, 2.6],
        [21.6, 33, 2],
        [21, 38.4, 1.6],
      ]}
    />
    {birdFoot(21, 38.4)}
    <T
      q={[
        [26, 28.6, 2.6],
        [26.4, 34, 2],
        [26.6, 38.4, 1.6],
      ]}
    />
    {birdFoot(26.6, 38.4)}
    <path d="M10 41.4h26" {...strokeW(2.4)} />
  </g>
);

/** A falcon close, upright on its perch: hooked beak, the long wing folded down its back, the breast barred. */
const falcon: Draw = (cut) => (
  <g>
    <path
      d={taper([
        [21, 12, 9.6],
        [23.6, 20, 12.4],
        [26, 29, 10],
        [29, 37, 6],
        [31.6, 44, 4],
      ])}
      fill={W}
    />
    {eagleHead(cut, 19.4, 9.4, 1.2)}
    <F d="M27.6 13.6c3.6 4 5 10 4.4 17.4l1.6 11.4-4.2-7.4c-2.6-5-4.6-10.4-5.4-16.4z" />
    {cutLine(cut, "M26.4 15.4c2.4 4.6 3.4 9.6 3 15l2 9", 1.1)}
    {cutLine(cut, "M18.6 19.6l2.2.8M18.4 23.4l2.4.8M19 27.2l2.4.8", 1)}
    <T
      q={[
        [22.4, 30, 3],
        [21.6, 35.4, 2.2],
      ]}
    />
    <T
      q={[
        [25.4, 31, 3],
        [25.6, 35.4, 2.2],
      ]}
    />
    {claws(21.6, 35.6, 100, 2.6, 1.4)}
    {claws(25.6, 35.6, 80, 2.6, 1.4)}
    <rect x="10" y="37.4" width="24" height="3" rx="1.4" fill={W} />
    <path d="M22 37.4l-4 5.6" {...strokeW(1)} />
    <circle cx="17.4" cy="44" r="1.6" fill={W} />
  </g>
);

/** A crane in its vigilance: on one leg, the other raised and holding a stone. */
const crane: Draw = (cut) => (
  <g>
    <path
      d={blob([
        [19.6, 20.6],
        [27, 17.4],
        [36, 19.6],
        [40.4, 25],
        [36, 28.6],
        [27, 29],
        [21.4, 26.6],
      ])}
      fill={W}
    />
    {[
      [34, 25, 30],
      [36.4, 23.6, 15],
      [37.6, 26.6, 45],
    ].map(([x, y, a]) => (
      <path key={a} d={lock(x, y, a, 9.6, 3.4, 30)} fill={W} />
    ))}
    <path
      d={taper([
        [23, 21.4, 5],
        [19.4, 15, 3.2],
        [17.4, 10, 2.6],
        [17, 6.4, 3.4],
      ])}
      fill={W}
    />
    <circle cx="16.6" cy="5.6" r="2.8" fill={W} />
    <path
      d={taper([
        [14.6, 5, 1.8],
        [9, 6.6, 1.1],
        [3.4, 8.4, 0.3],
      ])}
      fill={W}
    />
    <path d={lock(18.4, 4.4, -10, 4.4, 1.6, 30)} fill={W} />
    <circle cx="16" cy="5" r="0.8" fill={cut} />
    {cutLine(
      cut,
      "M24.4 22c3.6-1.6 7.6-1.6 11.2 0M25.6 25.4c3.2-.8 6.4-.6 9.4.4",
      1,
    )}
    <T
      q={[
        [29, 28, 2.2],
        [29.4, 35, 1.6],
        [29, 42.6, 1.5],
      ]}
    />
    {birdFoot(29, 42.6)}
    <T
      q={[
        [25, 28, 2.2],
        [20.6, 31.6, 1.6],
        [21.6, 35.4, 1.4],
      ]}
    />
    <circle cx="21.4" cy="37.8" r="2.6" fill={W} />
  </g>
);

/** A heron standing in shallow water, its neck drawn back, the crest plumes trailing. */
const heron: Draw = (cut) => (
  <g>
    <path
      d={blob([
        [19.6, 21],
        [25, 17.6],
        [32, 18.6],
        [37, 23],
        [44, 29.6],
        [36, 29],
        [27.6, 29.4],
        [21.6, 26.6],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [22, 21, 4.6],
        [17.6, 18, 3],
        [17, 13.6, 2.6],
        [20.6, 10.6, 2.6],
        [20.6, 7.6, 3.4],
      ])}
      fill={W}
    />
    <circle cx="19.6" cy="6.6" r="2.8" fill={W} />
    <path
      d={taper([
        [17.4, 6.4, 1.9],
        [11, 7.4, 1.2],
        [3.4, 8.6, 0.2],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [21.4, 5, 1],
        [26.4, 4.4, 0.7],
        [30.4, 6.4, 0.2],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [21.6, 6.2, 0.9],
        [26, 7, 0.6],
        [28.4, 9.4, 0.2],
      ])}
      fill={W}
    />
    <circle cx="19.2" cy="6" r="0.8" fill={cut} />
    {cutLine(cut, "M25 21.6c4.4-.4 8.6 1.6 11.8 5.2", 1)}
    <T
      q={[
        [27, 28.4, 2],
        [26.6, 34, 1.6],
        [26, 39.4, 1.4],
      ]}
    />
    <T
      q={[
        [30.4, 28.6, 2],
        [31.6, 34, 1.6],
        [31.6, 39.4, 1.4],
      ]}
    />
    <path d="M6 41.6c3-2 6-2 9 0s6 2 9 0 6-2 9 0 6 2 9 0" {...strokeW(2.2)} />
    <path
      d="M12 45.6c2.2-1.4 4.4-1.4 6.6 0s4.4 1.4 6.6 0 4.4-1.4 6.6 0"
      {...strokeW(1.8)}
    />
  </g>
);

/** A pelican in her piety: wings raised, wounding her breast to feed the three young in the nest. */
const pelican: Draw = (cut) => {
  const wing = <g transform="translate(1 3) scale(0.9)">{eagleWing(cut)}</g>;
  return (
    <g>
      {wing}
      {mirror(wing)}
      <path
        d={blob([
          [24, 14],
          [29, 19],
          [29, 27],
          [24, 32.6],
          [19, 27],
          [19, 19],
        ])}
        fill={W}
      />
      <path
        d={taper([
          [25, 17, 4.4],
          [25, 11, 3.8],
          [21.6, 8.4, 3.4],
          [18.4, 10.4, 3.2],
        ])}
        fill={W}
      />
      <path
        d={taper([
          [17.6, 11.6, 2.2],
          [18.6, 17, 1.6],
          [21, 21, 0.6],
        ])}
        fill={W}
      />
      <circle cx="20.4" cy="9.4" r="0.85" fill={cut} />
      {[
        [22.6, 24.4],
        [23.4, 27.6],
      ].map(([x, y]) => (
        <circle key={y} cx={x} cy={y} r="0.9" fill={cut} />
      ))}
      <F d="M8.4 36.6h31.2l-3.4 7.4H11.8z" />
      {cutLine(cut, "M11 39.6l26 0M13 42.2h22", 0.9)}
      {[15.6, 24, 32.4].map((x) => (
        <g key={x}>
          <circle cx={x} cy="33.6" r="2.6" fill={W} />
          <path d={`M${x - 0.6} 31.6l1.4-3.6 1 3.4z`} fill={W} />
          <circle cx={x - 0.8} cy="33.2" r="0.6" fill={cut} />
        </g>
      ))}
    </g>
  );
};

/** A cockerel standing: comb and wattle, the hackles down its neck, sickle feathers arching over the tail. */
const cockerel: Draw = (cut) => (
  <g>
    {(
      [
        [33, 21, -70, 17, 4.6, 70],
        [34, 23, -40, 15, 4.2, 70],
        [34.4, 25.6, -12, 13, 3.8, 66],
        [33.6, 27.4, 14, 10, 3.4, 60],
      ] as const
    ).map(([x, y, a, l, w, b]) => (
      <path key={a} d={lock(x, y, a, l, w, b)} fill={W} />
    ))}
    <path
      d={blob([
        [13, 21],
        [20, 17.6],
        [30, 19.6],
        [36, 25],
        [31, 32],
        [21, 33.4],
        [14.6, 29.4],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [17.4, 23, 9],
        [14.6, 16, 6.6],
        [13, 11, 6],
      ])}
      fill={W}
    />
    {[
      [10.6, 5.6],
      [13.4, 4.6],
      [16.2, 5.4],
      [18.2, 7.4],
    ].map(([x, y]) => (
      <circle key={x} cx={x} cy={y} r="2" fill={W} />
    ))}
    <F d="M9.6 9.6l-5 2 5 1.8z" />
    <path
      d={blob([
        [9.6, 13.6],
        [11.6, 14],
        [11.2, 18],
        [9.4, 18.4],
        [8.6, 16],
      ])}
      fill={W}
    />
    <circle cx="12" cy="10" r="1" fill={cut} />
    {cutLine(
      cut,
      "M15.6 14.6c.6 3 1.8 5.4 3.6 7.4M18.4 13.6c.4 2.6 1.4 4.8 3 6.6M22.6 24.6c3.4-1 7-.6 10 1.2M23 28.4c3 0 6 .6 8.4 2",
      1,
    )}
    <T
      q={[
        [20, 32, 3],
        [19.4, 37.4, 2.2],
        [18.6, 41.6, 1.8],
      ]}
    />
    {birdFoot(18.6, 41.6, 1.6)}
    <T
      q={[
        [25.6, 32.6, 3],
        [26.4, 37.6, 2.2],
        [26.6, 41.6, 1.8],
      ]}
    />
    {birdFoot(26.6, 41.6, 1.6)}
  </g>
);

/** A swan with its wings raised and arched, the neck curved, swimming. */
const swan: Draw = (cut) => (
  <g>
    <F d="M24 27c1.6-8.6 6.4-16 14.6-21.4-.6 2.6-.6 4.6 0 6.4 2-2 4.4-3.6 7.4-4.4-1.2 2.8-1.6 5.4-1.2 7.6-2.6 6.6-8.6 11-15.4 13.6z" />
    {cutLine(
      cut,
      "M27.6 24.4c2.4-4.8 5.6-8.6 10.2-11.6M31 25.2c3.6-3 7.4-5.4 12-7",
      1,
    )}
    <path
      d={blob([
        [6.6, 30.6],
        [13, 27],
        [26, 26],
        [38, 26.4],
        [44.6, 29.4],
        [38.4, 35],
        [24, 36.4],
        [11, 35.4],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [14.6, 28, 4.8],
        [11, 22, 3.4],
        [11, 15.6, 3.2],
        [14.6, 10.6, 3.2],
        [13, 7, 3.6],
      ])}
      fill={W}
    />
    <circle cx="11.6" cy="7" r="2.6" fill={W} />
    <F d="M9.6 6.2L3.8 8.4l5.8 1.4z" />
    <circle cx="11.2" cy="6.4" r="0.8" fill={cut} />
    <path
      d="M4 40.4c3.3-2.2 6.6-2.2 9.9 0s6.4 2.2 9.6 0 6.4-2.2 9.6 0 6.6 2.2 9.9 0"
      {...strokeW(2.2)}
    />
  </g>
);

/** An owl affronty on a branch: ear tufts up, ringed eyes staring, its breast feathered. */
const owl: Draw = (cut) => (
  <g>
    <path
      d={blob([
        [24, 7.6],
        [32.6, 9.6],
        [35.6, 19],
        [35, 30],
        [30, 38.6],
        [24, 40.4],
        [18, 38.6],
        [13, 30],
        [12.4, 19],
        [15.4, 9.6],
      ])}
      fill={W}
    />
    <F d="M14.6 11.4L12 3.6l7 5.6zM33.4 11.4L36 3.6l-7 5.6z" />
    <circle cx="18.8" cy="17" r="4.6" fill={cut} />
    <circle cx="29.2" cy="17" r="4.6" fill={cut} />
    <circle cx="18.8" cy="17" r="2.6" fill={W} />
    <circle cx="29.2" cy="17" r="2.6" fill={W} />
    <F d="M22.4 20.4h3.2L24 25.4z" />
    {cutLine(
      cut,
      "M13.6 24c1.4 5.4 3.6 9.6 6.4 12.4M34.4 24c-1.4 5.4-3.6 9.6-6.4 12.4",
      1.2,
    )}
    {cutLine(cut, "M21.4 28.6l2.6 1.6 2.6-1.6M20.4 32.4l3.6 2 3.6-2", 1)}
    <path d="M4 42.6c6-1.6 12-2.4 20-2.4s14 .8 20 2.4" {...strokeW(2.6)} />
    {[19.4, 28.6].map((x) => (
      <g key={x}>{claws(x, 39.6, 90, 3, 1.4)}</g>
    ))}
  </g>
);

/** A dove volant, wings raised, an olive sprig in its beak. */
const dove: Draw = (cut) => (
  <g>
    <F d="M22 22c-1-7.6 1.4-14 7.6-19 .4 2.6 1.4 4.6 3 6 1-2.6 2.6-4.4 5-5.6-.2 2.6.4 4.8 1.6 6.6 1.8-1.4 3.8-2.2 6.2-2.2-3.2 8.6-10.4 14-23.4 14.2z" />
    {cutLine(
      cut,
      "M25.4 19.8c.4-4.6 2.4-8.6 5.4-12M28.6 20.2c2.2-3.6 5.2-6.4 8.8-8.4",
      1,
    )}
    <path
      d={blob([
        [8, 22],
        [13, 19.4],
        [22, 20],
        [31, 22.6],
        [36, 25.4],
        [30, 29],
        [20, 29.4],
        [11.6, 27],
      ])}
      fill={W}
    />
    <F d="M33 24.6l11.4-1.6-2.6 3 3.4 2.6-3.6 1-.6 3.4-8.6-5z" />
    <F d="M17.6 24c1-5 3.6-8.6 8-11 .4 4.4-1.6 8.4-5 11z" />
    <circle cx="8.6" cy="21.6" r="3.6" fill={W} />
    <F d="M5.6 20.4L2 22.4l3.8.8z" />
    <circle cx="8" cy="20.8" r="0.85" fill={cut} />
    <path d="M4.4 22.8c-1.6 2.6-1.8 5.6-.6 8.6" {...strokeW(1.2)} />
    {[
      [3, 25.4, 30],
      [5.4, 27.4, -40],
      [2.6, 29.6, 20],
    ].map(([x, y, a]) => (
      <ellipse
        key={y}
        cx={x}
        cy={y}
        rx="1.1"
        ry="2.4"
        transform={`rotate(${a} ${x} ${y})`}
        fill={W}
      />
    ))}
  </g>
);

/** A bee volant seen from above, the Napoleonic way: wings spread, abdomen banded, legs out. */
const bee: Draw = (cut) => (
  <g>
    {[[-1, 1]].flat().map((k) => (
      <g key={k} transform={k < 0 ? undefined : "translate(48 0) scale(-1 1)"}>
        <path
          d={blob([
            [21.6, 17],
            [14, 9.4],
            [7, 6.6],
            [4, 9.6],
            [7.6, 15.6],
            [15, 19.6],
          ])}
          fill={W}
        />
        <path
          d={blob([
            [21.6, 20.4],
            [13, 21.6],
            [7.6, 25.6],
            [9.6, 28.6],
            [16, 27],
            [21.4, 22.6],
          ])}
          fill={W}
        />
        {cutLine(
          cut,
          "M19.4 16.6c-3.4-2.4-7-4.6-11.4-6.6M19 21.6c-3 1-6 2.6-8.6 4.8",
          0.9,
        )}
        <path
          d="M20.6 24.6l-4.6 3.4-1.6 4M20.6 29l-4 4.4.4 4M21.4 33l-3 5.4"
          {...strokeW(1.4)}
        />
        <path d="M22.4 10.6c-1.4-2.6-3.4-4.6-6-5.4" {...strokeW(1.3)} />
      </g>
    ))}
    <circle cx="24" cy="12.6" r="3.8" fill={W} />
    <ellipse cx="24" cy="19.6" rx="4.6" ry="4.4" fill={W} />
    <path
      d={blob([
        [24, 23],
        [28.6, 27],
        [28.4, 34.4],
        [24, 43.6],
        [19.6, 34.4],
        [19.4, 27],
      ])}
      fill={W}
    />
    {cutLine(cut, "M19.6 28.4h8.8M19.6 32.4h8.8M20.6 36.4h6.8M22 40h4", 1.5)}
    <circle cx="22.4" cy="11.8" r="0.8" fill={cut} />
    <circle cx="25.6" cy="11.8" r="0.8" fill={cut} />
  </g>
);

/** A hornbill perched on a branch, the great casque riding on its curved bill, its long tail down. */
const hornbill: Draw = (cut) => (
  <g>
    <path
      d={taper([
        [22, 14.6, 8.6],
        [26, 22, 11],
        [29, 29, 8],
        [31.6, 37, 5],
        [33, 45, 3.6],
      ])}
      fill={W}
    />
    <circle cx="20" cy="12.4" r="5.4" fill={W} />
    <F d="M16.4 9.4C11 8.4 6.4 10 2.4 15.4c4.4-1.6 9.4-2.4 14.6-1.8z" />
    <F d="M16 8.6C13 5.6 8.6 5 4.6 6.6c1.6.8 2.6 2 3 3.4 2.6-1 5.4-1.4 8.4-1.4z" />
    <circle cx="20.4" cy="11" r="1.05" fill={cut} />
    {cutLine(cut, "M16.6 11.6C12 11 7.6 12 4 14.4", 0.9)}
    {cutLine(
      cut,
      "M24.6 18.4c2.6 3 4.4 7 5.2 11.6M22.6 22.6c2 3 3.2 6.4 3.6 10M30 33.6l1.6 9.6",
      1,
    )}
    <path d="M10 37.6c8-1.4 16-1.4 26 .4" {...strokeW(2.6)} />
    <T
      q={[
        [24, 30.4, 2.6],
        [23.4, 35.6, 1.6],
      ]}
    />
    {claws(23.4, 36, 90, 2.4, 1.3)}
  </g>
);

/** A heraldic dolphin embowed: arched, its snout down, fins and flukes spread. */
const dolphin: Draw = (cut) => (
  <g>
    <path
      d={taper([
        [9.6, 35.6, 5.6],
        [8.6, 26.6, 9.6],
        [13, 17, 10.6],
        [22, 11.4, 9.6],
        [31.6, 12.6, 7.6],
        [37.6, 19, 5.6],
        [39.6, 27, 3.6],
        [38.6, 32, 2.4],
      ])}
      fill={W}
    />
    <F d="M38.6 31.4c-3.6 1.4-6 4.4-6.6 8.6 2.4-1.6 4.6-2.2 7-2 1.6 2 2.4 4.4 2.4 7.4 2.6-3.6 3-7.4 1.2-11z" />
    <F d="M7 34.4C5.4 38 5.6 41.4 7.6 44.4l3.4-3.6 1.4 3.4c1.2-3 1-6-.6-9z" />
    {[
      [17, 12.6, -120],
      [22, 10.4, -95],
      [27, 10.6, -70],
      [32, 12.6, -45],
    ].map(([x, y, a]) => (
      <path key={a} d={lock(x, y, a, 5.6, 3.4, 25)} fill={W} />
    ))}
    <F d="M14.6 25.6c2.6 1.6 5.6 4.6 6.6 9.4-3-.6-5.4-2-7.4-4.4z" />
    <circle cx="8.4" cy="29" r="1.2" fill={cut} />
    {cutLine(cut, "M5.6 33.4c1.6 1 3.4 1.4 5.4 1", 1)}
    {cutLine(cut, "M13.4 22c3.6-4.6 8.6-7 14.6-7", 1)}
  </g>
);

/* ───────────────────────────── plants ───────────────────────────── */

/** Place a drawing made pointing up from the origin at (x, y), turned `a` degrees clockwise. */
const at = (x: number, y: number, a: number, node: ReactNode, s = 1) => (
  <g transform={`translate(${r2(x)} ${r2(y)}) rotate(${r2(a)}) scale(${s})`}>
    {node}
  </g>
);

/** A pointed leaf from (x, y) towards `ang` degrees, `len` long and `wid` wide. */
function leafPath(x: number, y: number, ang: number, len: number, wid: number) {
  const [tx, ty] = polar(ang, len, x, y);
  const [mx, my] = polar(ang, len * 0.45, x, y);
  const [ax, ay] = polar(ang - 90, wid, mx, my);
  const [bx, by] = polar(ang + 90, wid, mx, my);
  return `M${pt([x, y])}Q${pt([ax, ay])} ${pt([tx, ty])}Q${pt([bx, by])} ${pt([x, y])}Z`;
}

/** An ear of wheat pointing up from the origin: paired grains, a top grain and the awns. */
const earUp = (cut: string, grains = 5, awns = true) => (
  <g>
    {Array.from({ length: grains }, (_, k) => {
      const y = -2.6 - k * 2.5;
      return (
        <g key={k}>
          <ellipse
            cx="-1.45"
            cy={y}
            rx="1.35"
            ry="2.5"
            transform={`rotate(-24 -1.45 ${y})`}
            fill={W}
          />
          <ellipse
            cx="1.45"
            cy={y}
            rx="1.35"
            ry="2.5"
            transform={`rotate(24 1.45 ${y})`}
            fill={W}
          />
          {awns && (
            <path
              d={`M-2.2 ${y - 1.8}L-4.2 ${y - 6.4}M2.2 ${y - 1.8}L4.2 ${y - 6.4}`}
              stroke={W}
              strokeWidth="0.6"
              strokeLinecap="round"
            />
          )}
        </g>
      );
    })}
    <ellipse cx="0" cy={-2.6 - grains * 2.5} rx="1.3" ry="2.4" fill={W} />
    {awns && (
      <path
        d={`M0 ${-4.6 - grains * 2.5}V${-10 - grains * 2.5}`}
        stroke={W}
        strokeWidth="0.6"
        strokeLinecap="round"
      />
    )}
    {cutLine(cut, `M0 -1V${r2(-1.6 - grains * 2.5)}`, 0.5)}
  </g>
);

const wheat: Draw = (cut) => (
  <g>
    <path d="M24 44.6V22" {...strokeW(2)} />
    <path d={leafPath(24, 38, -140, 13, 2.2)} fill={W} />
    <path d={leafPath(24, 33, -38, 12, 2)} fill={W} />
    {at(24, 23, 0, earUp(cut, 6), 1.25)}
  </g>
);

const wheatEars: Draw = (cut) => (
  <g>
    {[-24, 0, 24].map((a) => {
      const [x, y] = polar(a - 90, 20, 24, 44);
      return (
        <g key={a}>
          <path d={`M24 44.6L${pt([x, y])}`} {...strokeW(1.8)} />
          {at(x, y, a, earUp(cut, 5), 1.1)}
        </g>
      );
    })}
  </g>
);

/** A garb: a sheaf of wheat bound at the waist, its ears fanned above and its stalks spread below. */
const wheatSheaf: Draw = (cut) => (
  <g>
    <F d="M20.8 26h6.4l7.6 18H13.2z" />
    {cutLine(
      cut,
      "M22 30.4l-4.4 13M24 30.4v13.4M26 30.4l4.4 13M23 30.4l-2.2 13.4M25 30.4l2.2 13.4",
      0.8,
    )}
    {[-48, -30, -14, 0, 14, 30, 48].map((a) => {
      const [x, y] = polar(
        a - 90,
        a === 0 ? 11 : 9.6 - Math.abs(a) / 18,
        24,
        25,
      );
      return (
        <g key={a}>
          <path d={`M24 26L${pt([x, y])}`} {...strokeW(1.5)} />
          {at(x, y, a, earUp(cut, 4, false), 1.05)}
        </g>
      );
    })}
    <rect x="19.6" y="24.4" width="8.8" height="4" rx="1.2" fill={W} />
    {cutLine(cut, "M19.8 24.4h8.4M19.8 28.4h8.4", 0.9)}
  </g>
);

/** A sheaf of rice, bound, its heavy heads bowing out to either side. */
const riceSheaf: Draw = (cut) => {
  const side = (
    <g>
      {[0, 1, 2].map((k) => {
        const pts: P[] = [
          [23.6, 26],
          [21 - k * 1.6, 15 + k * 2],
          [15 - k * 2.6, 10 + k * 3.4],
          [9.6 - k * 2.4, 13 + k * 4.4],
          [7.4 - k * 1.6, 19 + k * 4.6],
        ];
        return (
          <g key={k}>
            <path d={line(pts)} {...strokeW(1.3)} />
            {[0.25, 0.42, 0.58, 0.74, 0.9].map((t) => {
              const i = Math.floor(t * 4);
              const f = t * 4 - i;
              const x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f;
              const y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f;
              return (
                <ellipse
                  key={t}
                  cx={x}
                  cy={y}
                  rx="1.2"
                  ry="2"
                  transform={`rotate(${-30 - t * 90} ${x} ${y})`}
                  fill={W}
                />
              );
            })}
          </g>
        );
      })}
    </g>
  );
  return (
    <g>
      {side}
      {mirror(side)}
      <path d="M24 26V6" {...strokeW(1.6)} />
      {at(24, 12, 0, earUp(cut, 3, false), 1)}
      <F d="M21.2 26.6h5.6l6 17.4H15.2z" />
      {cutLine(cut, "M22.6 30.6l-3.2 13M24 30.6v13.4M25.4 30.6l3.2 13", 0.8)}
      <rect x="19.8" y="25.4" width="8.4" height="3.8" rx="1.2" fill={W} />
      {cutLine(cut, "M20 25.4h8M20 29.2h8", 0.9)}
    </g>
  );
};

/** A palm tree: a ringed trunk leaning a little, its fronds drooping round a cluster of nuts. */
const palmTree: Draw = (cut) => (
  <g>
    <path
      d={taper([
        [21.6, 44, 4.6],
        [22.6, 32, 3.6],
        [24.6, 20, 3],
        [25.4, 13, 2.8],
      ])}
      fill={W}
    />
    {cutLine(
      cut,
      "M20 40.4l3.4-.6M20.6 36l3.2-.6M21.2 31.6l3-.6M21.8 27.2l3-.6M22.6 22.8l2.8-.6",
      0.9,
    )}
    {(
      [
        [-170, 15, -30],
        [-140, 16, -40],
        [-110, 13, -30],
        [-70, 13, 30],
        [-40, 16, 40],
        [-10, 15, 30],
        [-90, 9, 0],
      ] as const
    ).map(([a, l, b]) => {
      const [mx, my] = polar(a + b * 0.35, l * 0.55, 25.4, 12.6);
      const [ex, ey] = polar(a + b, l, 25.4, 12.6);
      return (
        <path
          key={a}
          d={taper([
            [25.4, 12.6, 2],
            [mx, my, 4.4],
            [ex, ey, 0.3],
          ])}
          fill={W}
        />
      );
    })}
    {cutLine(
      cut,
      "M25.4 12.6L13 10.6M25.4 12.6l-10.4 4.6M25.4 12.6l12 -1.6M25.4 12.6l10 5.4",
      0.7,
    )}
    <circle cx="23.6" cy="15.4" r="1.7" fill={W} />
    <circle cx="27" cy="15.6" r="1.7" fill={W} />
    <path d="M10 44.4h26" {...strokeW(2)} />
  </g>
);

/** A pine: a straight trunk carrying tiers of level boughs, narrowing to the top. */
const pine: Draw = (cut) => (
  <g>
    <rect x="22.2" y="33" width="3.6" height="11" rx="0.8" fill={W} />
    {[
      [4, 9, 3.8],
      [11, 13.6, 4],
      [18.4, 17.4, 4.4],
      [26, 20.6, 4.6],
    ].map(([y, half, h], k) => (
      <path
        key={k}
        d={`M24 ${y - 1}C${24 - half * 0.3} ${y + h * 0.5} ${24 - half * 0.8} ${y + h} ${24 - half} ${y + h * 1.7}c${half * 0.4} .6 ${half * 0.7} .2 ${half} -.6c${half * 0.3} 1 ${half * 0.7} 1 ${half} 0 ${half * 0.3} 1 ${half * 0.7} 1 ${half} 0c${half * 0.3}.8 ${half * 0.6} 1.2 ${half} .6C${24 + half * 0.8} ${y + h} ${24 + half * 0.3} ${y + h * 0.5} 24 ${y - 1}z`}
        fill={W}
      />
    ))}
    {cutLine(cut, "M24 8v24", 0.8)}
  </g>
);

/** A fir: a narrow spire of drooping boughs, saw-edged down both sides. */
const fir: Draw = () => {
  const n = 7;
  const right: P[] = [];
  for (let k = 0; k < n; k++) {
    const y0 = 5 + k * 5;
    const w0 = 2 + k * 2.3;
    right.push([24 + w0 * 0.55, y0 + 0.6], [24 + w0 + 2.2, y0 + 5.4]);
  }
  const left = right.map(([x, y]) => [48 - x, y] as P).reverse();
  return (
    <g fill={W}>
      <path
        d={`M24 2L${right.map(pt).join("L")}L24 ${r2(5 + n * 5)}L${left.map(pt).join("L")}Z`}
      />
      <rect x="22" y="38" width="4" height="6.4" rx="0.8" />
    </g>
  );
};

/** An oak leaf pointing up from the origin, lobed along both sides. */
const oakLeafUp = (cut: string, s = 1) => {
  const half: P[] = [
    [1.2, -0.6],
    [3.2, -2.2],
    [2, -3.8],
    [3.8, -5.8],
    [2.2, -7.4],
    [3.4, -9.4],
    [1.6, -11],
    [0, -12.6],
  ];
  const pts = [
    ...half,
    ...half
      .slice(0, -1)
      .reverse()
      .map(([x, y]) => [-x, y] as P),
  ];
  return (
    <g transform={`scale(${s})`}>
      <path d={blob(pts)} fill={W} />
      <path d="M0 1.8V-1" {...strokeW(1)} />
      {cutLine(
        cut,
        "M0 -1V-11M0 -4l1.8-1.4M0 -4l-1.8-1.4M0 -7.6l1.6-1.2M0 -7.6l-1.6-1.2",
        0.55,
      )}
    </g>
  );
};
const acornUp = (cut: string, s = 1) => (
  <g transform={`scale(${s})`}>
    <ellipse cx="0" cy="-4.4" rx="2" ry="2.8" fill={W} />
    <path d="M-2.6 -3.4a2.6 2.6 0 0 0 5.2 0z" fill={W} />
    <path d="M0 -0.6V1.6" {...strokeW(0.9)} />
    {cutLine(cut, "M-2.4 -3.4h4.8", 0.6)}
  </g>
);

/** An oak tree: a broad crown of oak leaves with acorns, on a short trunk spreading into roots. */
const oak: Draw = (cut) => (
  <g>
    <path
      d={blob([
        [24, 4.4],
        [33, 6.4],
        [40.6, 12.6],
        [42, 20.6],
        [37.6, 27.6],
        [29, 29.4],
        [24, 28.6],
        [19, 29.4],
        [10.4, 27.6],
        [6, 20.6],
        [7.4, 12.6],
        [15, 6.4],
      ])}
      fill={W}
    />
    {Array.from({ length: 16 }, (_, k) => {
      const [x, y] = polar(k * 22.5, 17.4, 24, 17.4);
      return <circle key={k} cx={x} cy={y * 0.92 + 1.4} r="3.4" fill={W} />;
    })}
    <path
      d="M21.4 26.6h5.2l.6 11.4 4.6 5.4h-5.4L24 40.6l-2.4 2.8h-5.4l4.6-5.4z"
      fill={W}
    />
    {cutLine(
      cut,
      "M24 30V20M24 24.6l-6-5.4M24 22.4l5.6-6M18 19.2l-4.4.4M29.6 16.4l4.4-.6",
      1.4,
    )}
    {[
      [12, 31.6],
      [36, 31.6],
    ].map(([x, y]) => (
      <g key={x}>{at(x, y, 180, acornUp(cut, 0.9))}</g>
    ))}
  </g>
);

/** A lotus in flower, seen from the side: pointed petals rising in tiers from the water. */
const lotus: Draw = (cut) => (
  <g>
    {[
      [-60, 16, 5.6],
      [-35, 17, 5.6],
      [0, 19, 6],
      [35, 17, 5.6],
      [60, 16, 5.6],
    ].map(([a, l, w]) => (
      <path key={a} d={leafPath(24, 34, a - 90, l, w)} fill={W} />
    ))}
    {cutLine(cut, "M24 32.6V18M21.6 32.4l-8.4-11.6M26.4 32.4l8.4-11.6", 0.9)}
    <path d={leafPath(24, 35, 200, 18, 4)} fill={W} />
    <path d={leafPath(24, 35, -20, 18, 4)} fill={W} />
    <path
      d="M6 39.6c3-1.8 6-1.8 9 0s6 1.8 9 0 6-1.8 9 0 6 1.8 9 0"
      {...strokeW(2)}
    />
    <path
      d="M10.6 44c2.2-1.4 4.4-1.4 6.6 0s4.4 1.4 6.8 0 4.4-1.4 6.6 0 4.4 1.4 6.8 0"
      {...strokeW(1.6)}
    />
  </g>
);

/** A sprig of cotton: three open bolls, each a puff of lint in its pointed bracts, with leaves. */
const cotton: Draw = (cut) => {
  const boll = (x: number, y: number, s: number) => (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      {[-150, -90, -30, 30, 150].map((a) => {
        const [bx, by] = polar(a + 90, 5.4, 0, 0);
        return (
          <path
            key={a}
            d={leafPath(0, 1.6, a + 90, 7.6, 1.6)}
            fill={W}
            opacity={bx > 99 || by > 99 ? 0 : 1}
          />
        );
      })}
      {[
        [-2.8, -1.6],
        [2.8, -1.6],
        [0, -3.4],
        [-1.6, 1.4],
        [1.6, 1.4],
      ].map(([cx, cy]) => (
        <circle key={`${cx}${cy}`} cx={cx} cy={cy} r="3.1" fill={W} />
      ))}
      {cutLine(
        cut,
        "M-1.2 -4.2c.6 1.4.6 2.8 0 4.2M1.6 -2.4c-1 1.4-1 3 0 4.4M-3.8 .6c1.4.2 2.8-.2 3.8-1",
        0.7,
      )}
    </g>
  );
  return (
    <g>
      <path
        d="M24 44.6C24 36 23 28 21 18M23.6 34c3-3 6.4-5.4 10.4-6.6M22.6 27c-3.2-2-6.4-3-10-3"
        {...strokeW(1.8)}
      />
      <path d={leafPath(24, 40, -40, 11, 3.6)} fill={W} />
      <path d={leafPath(23.4, 37, -150, 10, 3.2)} fill={W} />
      {boll(20.6, 12.6, 1.2)}
      {boll(35, 24.4, 1)}
      {boll(11.6, 21.6, 1)}
    </g>
  );
};

/** A coffee branch: glossy paired leaves along the twig and clusters of ripe cherries in their axils. */
const coffeeBranch: Draw = (cut) => (
  <g>
    <path
      d={line([
        [8, 44],
        [14, 36],
        [22, 26],
        [31, 16],
        [40, 6],
      ])}
      {...strokeW(1.8)}
    />
    {[
      [14, 36],
      [22, 26],
      [31, 16],
    ].map(([x, y], i) => (
      <g key={i}>
        <path d={leafPath(x, y, -160 + i * 4, 13 - i, 4)} fill={W} />
        <path d={leafPath(x, y, -20 + i * 4, 13 - i, 4)} fill={W} />
        {cutLine(
          cut,
          `M${pt([x, y])}L${pt(polar(-160 + i * 4, 10 - i, x, y))}M${pt([x, y])}L${pt(polar(-20 + i * 4, 10 - i, x, y))}`,
          0.7,
        )}
        {[
          [2.6, 2],
          [0, 3.6],
          [4.4, 4.2],
          [1.6, 6],
        ].map(([dx, dy]) => (
          <circle key={`${dx}${dy}`} cx={x + dx} cy={y + dy} r="1.9" fill={W} />
        ))}
      </g>
    ))}
    <path d={leafPath(40, 6, -60, 8, 2.6)} fill={W} />
  </g>
);

/** A grape leaf pointing up from the origin: five rounded lobes. */
const vineLeafUp = (cut: string) => (
  <g>
    <path
      d={blob([
        [0, 0],
        [-4.6, 0.6],
        [-7.6, -2.6],
        [-6, -4.6],
        [-8, -7.6],
        [-4.6, -9.4],
        [-3, -12.6],
        [0, -13.6],
        [3, -12.6],
        [4.6, -9.4],
        [8, -7.6],
        [6, -4.6],
        [7.6, -2.6],
        [4.6, 0.6],
      ])}
      fill={W}
    />
    {cutLine(
      cut,
      "M0 -1V-11M0 -2.4l-5.6-2.4M0 -2.4l5.6-2.4M0 -5l-4-4.6M0 -5l4-4.6",
      0.7,
    )}
  </g>
);
/** A bunch of grapes hanging point down from (x, y). */
const bunch = (x: number, y: number, s = 1) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} fill={W}>
    {[
      [-5, 2.6],
      [0, 2.6],
      [5, 2.6],
      [-7.4, 2.6],
      [-2.5, 6.8],
      [2.5, 6.8],
      [7.4, 2.6],
      [-5, 11],
      [0, 11],
      [5, 11],
      [-2.5, 15.2],
      [2.5, 15.2],
      [0, 19.4],
    ].map(([cx, cy]) => (
      <circle key={`${cx}${cy}`} cx={cx} cy={cy} r="2.7" />
    ))}
  </g>
);

const grapes: Draw = (cut) => (
  <g>
    <path d="M24 12V4.6c0-1.6 1.4-2.4 3-2" {...strokeW(1.8)} />
    {at(23, 12, -60, vineLeafUp(cut), 1.05)}
    {bunch(25, 14.6, 1.15)}
    <path
      d="M27 9.6c3-1.4 6-.6 6.6 2.2.6 2.6-1.6 4-3.4 3-1.6-1-.8-3 .6-2.8"
      {...strokeW(1.1)}
    />
  </g>
);

/** A vine: a twisting stock with leaves and a bunch hanging, tendrils curling. */
const vine: Draw = (cut) => (
  <g>
    <path
      d={taper([
        [12, 44.6, 3.4],
        [16, 36, 2.8],
        [13, 28, 2.4],
        [18, 20, 2],
        [26, 15, 1.8],
        [36, 12, 1.4],
      ])}
      fill={W}
    />
    {at(14, 28, -70, vineLeafUp(cut), 0.95)}
    {at(27, 15, 20, vineLeafUp(cut), 0.95)}
    {bunch(32, 18, 0.95)}
    <path
      d="M36 12c3-2.6 6.6-1.4 7 1.4.4 2.4-2 3.6-3.4 2.4"
      {...strokeW(1.1)}
    />
    <path
      d="M16.6 36.4c3.4.4 5.6 2.6 5 5.4-.4 2-2.6 2.4-3.4 1"
      {...strokeW(1.1)}
    />
  </g>
);

/** The star leaf: a broad leaf of five pointed lobes on a stalk, smooth-edged and veined from the base. */
const starLeaf: Draw = (cut) => {
  const c: P = [24, 27];
  const lobes: [number, number][] = [
    [150, 12],
    [210, 16.6],
    [270, 19.6],
    [330, 16.6],
    [390, 12],
  ];
  let d = `M${pt(polar(90, 3.4, ...c))}L${pt(polar(118, 7.4, ...c))}`;
  lobes.forEach(([a, l], k) => {
    d += `Q${pt(polar(a - 16, l * 0.7, ...c))} ${pt(polar(a, l, ...c))}Q${pt(polar(a + 16, l * 0.7, ...c))} ${pt(polar(a + 30 - (k === 4 ? 2 : 0), k === 4 ? 7.4 : 8.4, ...c))}`;
  });
  return (
    <g>
      <path d={`${d}Z`} fill={W} />
      <path d="M24 29l1 15.4" {...strokeW(2.2)} />
      {cutLine(
        cut,
        lobes.map(([a, l]) => `M24 27L${pt(polar(a, l - 4.6, ...c))}`).join(""),
        1,
      )}
    </g>
  );
};

/** A shamrock: three heart-shaped leaflets on a curved stalk. */
const clover: Draw = (cut) => {
  const heart =
    "M0 0C-2.6-2-6.6-4.6-6.6-8.6c0-2.6 2-4.2 4-4.2 1.4 0 2.2.8 2.6 1.8.4-1 1.2-1.8 2.6-1.8 2 0 4 1.6 4 4.2C6.6-4.6 2.6-2 0 0z";
  return (
    <g>
      <path d="M24 24c0 7 1.4 13.4 5 20" {...strokeW(2.6)} />
      {[0, 120, -120].map((a) => (
        <g key={a} transform={`translate(24 22.6) rotate(${a})`}>
          <path d={heart} transform="scale(1.3)" fill={W} />
          {cutLine(cut, "M0 -1.4V-11", 0.9)}
        </g>
      ))}
    </g>
  );
};

/** A trefoil slipped: three round-tipped leaves and a curved stalk. */
const trefoil: Draw = (cut) => (
  <g>
    <path d="M24 26c0 6.6 1.4 12.4 4.4 18" {...strokeW(2.8)} />
    {[0, 120, -120].map((a) => (
      <g key={a} transform={`translate(24 22) rotate(${a})`}>
        <path
          d="M0 1C-4.8-1.6-8-5.4-8-9.6a8 8 0 0 1 16 0C8-5.4 4.8-1.6 0 1z"
          fill={W}
        />
        {cutLine(cut, "M0 -1.4V-12.6", 1)}
      </g>
    ))}
  </g>
);

/** A heraldic rose: five petals barbed between, a smaller rose within, the centre seeded. */
const rose: Draw = (cut) => (
  <g>
    {Array.from({ length: 5 }, (_, k) => (
      <path key={`b${k}`} d={leafPath(24, 24, k * 72 - 54, 21, 3)} fill={W} />
    ))}
    {Array.from({ length: 5 }, (_, k) => {
      const [x, y] = polar(k * 72 - 90, 9.6);
      return <circle key={k} cx={x} cy={y} r="8.6" fill={W} />;
    })}
    {Array.from({ length: 5 }, (_, k) => {
      const [x, y] = polar(k * 72 - 54, 5.6);
      return (
        <circle
          key={`i${k}`}
          cx={x}
          cy={y}
          r="5.2"
          fill="none"
          stroke={cut}
          strokeWidth="1.1"
        />
      );
    })}
    <circle cx="24" cy="24" r="5.2" fill={W} />
    <circle cx="24" cy="24" r="3.8" fill={cut} />
    {Array.from({ length: 5 }, (_, k) => {
      const [x, y] = polar(k * 72 - 90, 2);
      return <circle key={`s${k}`} cx={x} cy={y} r="0.9" fill={W} />;
    })}
  </g>
);

/** A fleur-de-lis, the heraldic lily: a centre petal, two curling outer petals, banded, with the foot below. */
const lily: Draw = (cut) => {
  const side = (
    <path
      d="M22.4 28.6C15.4 27.8 9.4 22.8 8.6 16.4 8 11.4 11 8.4 14.2 9.2c2.6.6 3.6 3.6 1.6 5.6-.2-2.2-2-3.4-3.6-2.6-1.6.8-1.8 3-1 5 1.6 3.8 5.6 6.4 11.2 7.2zM22.4 31.8c-3.4-.2-6.6 1.6-7.2 4.8-.4 2.4 1 4.2 3 4.2 1.6 0 2.6-1.4 2.2-2.6-1.2.6-2.6 0-2.4-1.4.2-1.6 2.4-2.4 4.4-1.8z"
      fill={W}
    />
  );
  return (
    <g>
      {side}
      {mirror(side)}
      <path
        d="M24 2.6c4.6 4.4 6.6 9.6 6 15.4-.6 4.6-2.6 8.4-6 11.4-3.4-3-5.4-6.8-6-11.4-.6-5.8 1.4-11 6-15.4z"
        fill={W}
      />
      <path d="M21.4 31.6h5.2L24 43z" fill={W} />
      <rect x="14.6" y="27.2" width="18.8" height="4.8" rx="1.2" fill={W} />
      {cutLine(cut, "M15 27.2h18M15 32h18", 1)}
      {cutLine(cut, "M24 8.6v16", 1)}
    </g>
  );
};

/** A tulip: a three-pointed cup between two broad leaves. */
const tulip: Draw = (cut) => (
  <g>
    <path d="M24 27v17.5" {...strokeW(2.8)} />
    <path d={leafPath(24, 44, -128, 18, 4.4)} fill={W} />
    <path d={leafPath(24, 44, -52, 18, 4.4)} fill={W} />
    <path
      d="M13.6 5.6l5.8 6.4L24 3.6l4.6 8.4 5.8-6.4c2.6 7.6 2 15.4-2 20-2.4 2.8-5.2 3.8-8.4 3.8s-6-1-8.4-3.8c-4-4.6-4.6-12.4-2-20z"
      fill={W}
    />
    {cutLine(
      cut,
      "M19.4 12.6c.4 6.2 2 11.4 4.6 16M28.6 12.6c-.4 6.2-2 11.4-4.6 16",
      1.2,
    )}
  </g>
);

/** A sunflower: a ring of pointed petals round a seeded disc, on a leafy stem. */
const sunflower: Draw = (cut) => (
  <g>
    <path d="M24 32v13" {...strokeW(2.8)} />
    <path d={leafPath(24, 41, -30, 12, 3.6)} fill={W} />
    <path d={leafPath(24, 38, -150, 10, 3.2)} fill={W} />
    {Array.from({ length: 16 }, (_, k) => (
      <path
        key={k}
        d={leafPath(...polar(k * 22.5, 7, 24, 18), k * 22.5, 9.6, 2.6)}
        fill={W}
      />
    ))}
    <circle cx="24" cy="18" r="8.4" fill={cut} />
    <circle cx="24" cy="18" r="7" fill={W} />
    {Array.from({ length: 12 }, (_, k) => {
      const [x, y] = polar(k * 30 + 15, k % 2 ? 2.6 : 4.8, 24, 18);
      return <circle key={k} cx={x} cy={y} r="0.85" fill={cut} />;
    })}
  </g>
);

/** A rosette of eight heart-shaped petals round a seeded centre. */
const rosette: Draw = (cut) => (
  <g>
    {Array.from({ length: 8 }, (_, k) => (
      <g key={k} transform={`rotate(${k * 45} 24 24)`}>
        <path
          d="M24 22C20.4 18 18.6 14 19.6 9.4c.6-3 2.8-4.4 4.4-2.6 1.6-1.8 3.8-.4 4.4 2.6 1 4.6-.8 8.6-4.4 12.6z"
          fill={W}
        />
      </g>
    ))}
    <circle cx="24" cy="24" r="6.4" fill={cut} />
    <circle cx="24" cy="24" r="4.8" fill={W} />
    <circle cx="24" cy="24" r="1.6" fill={cut} />
  </g>
);

/** A single leaf, its edge serrated, the midrib and veins cut. */
const leaf: Draw = (cut) => {
  const right: P[] = Array.from({ length: 9 }, (_, k) => {
    const t = (k + 1) / 10;
    const w = Math.sin(Math.PI * Math.pow(t, 0.8)) * 11;
    return [24 + w + (k % 2 ? 0 : 1.2), 40 - t * 36];
  });
  const left = right.map(([x, y]) => [48 - x, y] as P).reverse();
  return (
    <g transform="rotate(24 24 24)">
      <path
        d={`M24 40L${right.map(pt).join("L")}L24 3.6L${left.map(pt).join("L")}Z`}
        fill={W}
        strokeLinejoin="round"
        stroke={W}
        strokeWidth="1"
      />
      <path d="M24 39v7" {...strokeW(2.4)} />
      {cutLine(
        cut,
        "M24 38V8M24 32l7-6M24 32l-7-6M24 24.6l7.6-6.4M24 24.6l-7.6-6.4M24 17.6l5.4-5M24 17.6l-5.4-5",
        1.1,
      )}
    </g>
  );
};

/** An olive branch: paired pointed leaves along a curved twig, olives among them. */
const oliveBranch: Draw = (cut) => {
  const pts: P[] = [
    [9, 44],
    [14, 36],
    [20.6, 27.4],
    [28, 18.6],
    [37, 8.6],
  ];
  return (
    <g>
      <path d={line(pts)} {...strokeW(2.2)} />
      {pts.slice(1).map(([x, y], i) => (
        <g key={i}>
          <path d={leafPath(x, y, -100 - i * 3, 11, 2.6)} fill={W} />
          <path d={leafPath(x, y, -8 - i * 3, 11, 2.6)} fill={W} />
        </g>
      ))}
      <path d={leafPath(37, 8.6, -50, 7.6, 2.2)} fill={W} />
      <ellipse cx="17.4" cy="36" rx="2.4" ry="3" fill={W} />
      <ellipse cx="25.6" cy="27" rx="2.4" ry="3" fill={W} />
      {cutLine(cut, "M16.8 34.6l.6 1", 0.6)}
    </g>
  );
};

/** One side of a wreath: leaves paired along an arc from the foot up the left side. */
function wreathSide(
  kind: "laurel" | "oak" | "olive",
  cut: string,
  from = 112,
  to = 248,
  r = 16.6,
) {
  const n = kind === "oak" ? 6 : 8;
  return (
    <g>
      <path
        d={`M${pt(polar(from - 6, r))}A${r} ${r} 0 0 1 ${pt(polar(to + 4, r))}`}
        {...strokeW(1.8)}
      />
      {Array.from({ length: n }, (_, k) => {
        const a = from + ((to - from) * (k + 0.5)) / n;
        const [x, y] = polar(a, r);
        const along = a + 90;
        if (kind === "oak")
          return (
            <g key={k}>
              {at(x, y, along - 40 + 90, oakLeafUp(cut, 0.78))}
              {k % 2 === 1 &&
                at(...polar(a, r - 3.8), along + 120, acornUp(cut, 0.7))}
            </g>
          );
        return (
          <g key={k}>
            <path d={leafPath(x, y, along - 34, 7.6, 2.1)} fill={W} />
            <path
              d={leafPath(x, y, along + 34 - 180 + 180, 7.6, 2.1)}
              fill={W}
              transform={`rotate(0)`}
            />
            {kind === "laurel" && k % 2 === 0 && (
              <circle
                cx={polar(a, r - 3)[0]}
                cy={polar(a, r - 3)[1]}
                r="1.3"
                fill={W}
              />
            )}
          </g>
        );
      })}
    </g>
  );
}

/** Two laurel branches crossed at the foot and curving up, open at the top. */
const laurel: Draw = (cut) => (
  <g>
    {wreathSide("laurel", cut, 100, 250, 17)}
    {mirror(wreathSide("laurel", cut, 100, 250, 17))}
  </g>
);

/** A closed laurel wreath tied at the foot with a ribbon. */
const laurelWreath: Draw = (cut) => (
  <g>
    {wreathSide("laurel", cut, 108, 262, 17.4)}
    {mirror(wreathSide("laurel", cut, 108, 262, 17.4))}
    <F d="M24 39.4l-6 6.2-1.4-3.4-3.4.2 6.6-5.4zM24 39.4l6 6.2 1.4-3.4 3.4.2-6.6-5.4z" />
    <circle cx="24" cy="39.6" r="2.4" fill={W} />
    {cutLine(cut, "M21.4 39.6h5.2", 0.8)}
  </g>
);

const oakWreath: Draw = (cut) => (
  <g>
    {wreathSide("oak", cut, 108, 262, 16.4)}
    {mirror(wreathSide("oak", cut, 108, 262, 16.4))}
    <F d="M24 39.4l-6 6.2-1.4-3.4-3.4.2 6.6-5.4zM24 39.4l6 6.2 1.4-3.4 3.4.2-6.6-5.4z" />
    <circle cx="24" cy="39.6" r="2.4" fill={W} />
  </g>
);

/** The tree of life: a trunk dividing into curling boughs that bear leaves, its roots mirroring them below. */
const treeOfLife: Draw = (cut) => {
  const bough = (
    <g>
      <path
        d={line([
          [24, 26],
          [20, 18],
          [13, 15],
          [8.6, 18.6],
          [11, 22],
        ])}
        {...strokeW(2.4)}
      />
      <path
        d={line([
          [23.4, 20],
          [19, 10],
          [13, 6.4],
          [9.4, 9],
        ])}
        {...strokeW(2)}
      />
      <path d={leafPath(11, 22, 70, 5.6, 2)} fill={W} />
      <path d={leafPath(9.4, 9, 120, 5.6, 2)} fill={W} />
      <path d={leafPath(13, 15, -110, 6, 2.2)} fill={W} />
      <path d={leafPath(17, 12, -150, 6, 2.2)} fill={W} />
      <path d={leafPath(16.4, 7.4, -90, 6, 2.2)} fill={W} />
      <path d={leafPath(19.6, 17.4, 200, 5.6, 2)} fill={W} />
      <path
        d={line([
          [24, 33],
          [19, 37],
          [13, 37.4],
          [9.6, 41],
        ])}
        {...strokeW(2)}
      />
      <path
        d={line([
          [23.4, 36],
          [20.4, 41.6],
          [17, 44],
        ])}
        {...strokeW(1.6)}
      />
    </g>
  );
  return (
    <g>
      {bough}
      {mirror(bough)}
      <path
        d={taper([
          [24, 37, 4.6],
          [24, 24, 3.6],
          [24, 8, 2.4],
        ])}
        fill={W}
      />
      <path d={leafPath(24, 8, -90, 6.4, 2.4)} fill={W} />
      <path d="M8 44.4h32" {...strokeW(1.6)} />
      {cutLine(cut, "M24 34V26", 0.8)}
    </g>
  );
};

/* ───────────────────────────── crowns and regalia ───────────────────────────── */

/** The jewelled band of a crown, curved a little as if seen from below the brow. */
function crownBand(cut: string, y = 32) {
  return (
    <g>
      <path
        d={`M7 ${y}Q24 ${y - 3} 41 ${y}V${y + 8}Q24 ${y + 5} 7 ${y + 8}z`}
        fill={W}
      />
      <ellipse cx="24" cy={y + 3.4} rx="2.6" ry="1.8" fill={cut} />
      <rect
        x="13.4"
        y={y + 2.4}
        width="3.6"
        height="2.4"
        rx="0.6"
        fill={cut}
        transform={`rotate(4 15.2 ${y + 3.6})`}
      />
      <rect
        x="31"
        y={y + 2.4}
        width="3.6"
        height="2.4"
        rx="0.6"
        fill={cut}
        transform={`rotate(-4 32.8 ${y + 3.6})`}
      />
      <circle cx="9.8" cy={y + 4} r="0.9" fill={cut} />
      <circle cx="38.2" cy={y + 4} r="0.9" fill={cut} />
    </g>
  );
}

/** A fleuron (crown leaf) standing on the rim at (x, y), `h` tall. */
const fleuron = (x: number, y: number, h: number) => (
  <g>
    <path d={leafPath(x, y, -90, h, h * 0.24)} fill={W} />
    <path d={leafPath(x, y - h * 0.3, -150, h * 0.55, h * 0.16)} fill={W} />
    <path d={leafPath(x, y - h * 0.3, -30, h * 0.55, h * 0.16)} fill={W} />
  </g>
);
const pearl = (x: number, y: number, top: number, r = 2) => (
  <g>
    <path d={`M${x} ${y}V${top + r}`} {...strokeW(1.4)} />
    <circle cx={x} cy={top} r={r} fill={W} />
  </g>
);

/** An open crown: a jewelled band with three great fleurons and pearls between, the kind of the Nordic counts and towns. */
const crown: Draw = (cut) => (
  <g>
    <path
      d="M7.4 32.6L6.6 24c5.4 3.6 11.6 4 17.4 1.2 5.8 2.8 12 2.4 17.4-1.2l-.8 8.6z"
      fill={W}
    />
    {fleuron(24, 27, 20)}
    {fleuron(7.4, 26, 14)}
    {fleuron(40.6, 26, 14)}
    {pearl(15.6, 28, 20.6)}
    {pearl(32.4, 28, 20.6)}
    {crownBand(cut)}
  </g>
);

/** A royal crown, closed: arches rising from the band to an orb and cross, pearled along their crests. */
const royalCrown: Draw = (cut) => (
  <g>
    <path d="M7.6 32.4C7.6 20 14.6 13 24 13s16.4 7 16.4 19.4z" fill={W} />
    {cutLine(
      cut,
      "M11.6 32c.4-7.6 3.6-13.2 9-16M36.4 32c-.4-7.6-3.6-13.2-9-16M21.6 31.6V16.4M26.4 31.6V16.4",
      1.2,
    )}
    {[
      [13.4, 25],
      [16, 19.6],
      [34.6, 25],
      [32, 19.6],
      [24, 20],
      [24, 26],
    ].map(([x, y]) => (
      <circle key={`${x}${y}`} cx={x} cy={y} r="0.95" fill={cut} />
    ))}
    <circle cx="24" cy="9.6" r="3.8" fill={W} />
    {cutLine(cut, "M20.4 9.8h7.2", 0.9)}
    <path d="M24 6.4V1.2M21.6 3.4h4.8" {...strokeW(1.8)} />
    {crownBand(cut)}
  </g>
);

/** A mural crown: a band of masonry with battlemented towers and a gate, the crown of a town. */
const muralCrown: Draw = (cut) => (
  <g>
    <path
      d="M7 41.4V22.6h3V19h3v3.6h3.4V19h3v3.6h3.2V16h2.4v-3h2.6v3h2.4v6.6h3.2V19h3v3.6H38V19h3v22.4z"
      fill={W}
    />
    <path d="M7 22.6h34" stroke={cut} strokeWidth="1" />
    {cutLine(
      cut,
      "M7 28.6h34M7 34.8h34M12 22.6v6M20 22.6v6M28 22.6v6M36 22.6v6M16 28.6v6.2M32 28.6v6.2M10 34.8v6.6M38 34.8v6.6",
      0.8,
    )}
    <path d="M20.6 41.4v-5a3.4 3.4 0 0 1 6.8 0v5z" fill={cut} />
    <rect x="22.6" y="18.4" width="2.8" height="4.2" rx="1.4" fill={cut} />
  </g>
);

/** A crown whose five rays each bear a star. */
const starCrown: Draw = (cut) => (
  <g>
    {[-60, -30, 0, 30, 60].map((a) => {
      const [x, y] = polar(a - 90, 19, 24, 38);
      const [bx1, by1] = polar(a - 90 - 6, 6, 24, 38);
      const [bx2, by2] = polar(a - 90 + 6, 6, 24, 38);
      return (
        <g key={a}>
          <path
            d={`M${pt([bx1, by1])}L${pt(polar(a - 90, 14.6, 24, 38))}L${pt([bx2, by2])}z`}
            fill={W}
          />
          <path d={starPath(5, 4.2, 1.7, x, y - 0.4)} fill={W} />
        </g>
      );
    })}
    {crownBand(cut)}
  </g>
);

/** A bishop's mitre: the two-horned cap banded with orphreys, its lappets hanging and fringed. */
const mitre: Draw = (cut) => (
  <g>
    <path
      d="M12.4 37.4L11 19.6C11 12.6 16.4 7 24 2.4c7.6 4.6 13 10.2 13 17.2l-1.4 17.8z"
      fill={W}
    />
    {cutLine(
      cut,
      "M21.6 6.6v30.8M26.4 6.6v30.8M11.8 29.6h24.4M11.8 33.6h24.4",
      1,
    )}
    <path d={starPath(4, 3.4, 1, 24, 18)} fill={cut} />
    <path
      d={taper([
        [15, 37, 4.2],
        [12.6, 41.6, 3.8],
        [10.4, 45, 3.6],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [33, 37, 4.2],
        [35.4, 41.6, 3.8],
        [37.6, 45, 3.6],
      ])}
      fill={W}
    />
    {cutLine(cut, "M8.6 44.2l3.6.8M35.8 45l3.6-.8", 0.8)}
  </g>
);

/** A crozier: a pastoral staff, its crook curling to dexter and crocketed, a knop on the shaft. */
const crozier: Draw = (cut) => {
  const curl: Q[] = Array.from({ length: 14 }, (_, k) => {
    const t = k / 13;
    const [x, y] = polar(0 - t * 300, 9.4 - t * 5.6, 19, 13.4);
    return [x, y, 4.4 - t * 1.8];
  });
  return (
    <g>
      <path
        d={taper([
          [28.4, 45, 3.2],
          [28.4, 22, 3.6],
          [28.4, 13.4, 4.4],
          ...curl,
        ])}
        fill={W}
      />
      {Array.from({ length: 5 }, (_, k) => {
        const a = -20 - k * 45;
        const [x, y] = polar(a, 10.6, 19, 13.4);
        return <path key={k} d={leafPath(x, y, a - 20, 4, 1.6)} fill={W} />;
      })}
      <ellipse cx="28.4" cy="24.6" rx="3.6" ry="2.4" fill={W} />
      <rect x="25.6" y="28" width="5.6" height="2" rx="0.8" fill={W} />
      {cutLine(cut, "M25 24.6h6.8", 0.8)}
    </g>
  );
};

/** A chalice with the host above it. */
const chalice: Draw = (cut) => (
  <g>
    <circle cx="24" cy="7.4" r="5.2" fill={W} />
    {cutLine(cut, "M24 4.2v6.4M20.8 7.4h6.4", 1.1)}
    <path
      d="M12.6 15h22.8c0 7.4-4.6 11.6-11.4 11.6S12.6 22.4 12.6 15z"
      fill={W}
    />
    {cutLine(cut, "M13.4 18h21.2", 1)}
    <rect x="22.4" y="26" width="3.2" height="11" fill={W} />
    <ellipse cx="24" cy="31" rx="4" ry="2.4" fill={W} />
    <path d="M13.6 44c1.6-4.6 5.6-7.2 10.4-7.2s8.8 2.6 10.4 7.2z" fill={W} />
    {cutLine(cut, "M20.2 31h7.6", 0.8)}
  </g>
);

/* ───────────────────────────── arms and tools ───────────────────────────── */

/** A drawing that takes an ink colour, so it can be laid again in the field colour as a halo under another. */
type Inked = (cut: string, ink: string) => ReactNode;

/** Two pieces in saltire, the second laid over the first with a narrow gap of field round it. */
function saltire(cut: string, a: Inked, b: Inked, angle = 40) {
  return (
    <g>
      <g transform={`rotate(${-angle} 24 24)`}>{a(cut, W)}</g>
      <g transform={`rotate(${angle} 24 24)`}>
        <g stroke={cut} strokeWidth="2.6" strokeLinejoin="round">
          {b(cut, cut)}
        </g>
        {b(cut, W)}
      </g>
    </g>
  );
}

/** A sword, point up: blade with its fuller, curved quillons, a bound grip and round pommel. */
const swordInk: Inked = (cut, ink) => (
  <g>
    <path d="M24 1.6l3 5.4V30.4h-6V7z" fill={ink} />
    <path
      d="M12 31.4c1.6-1.4 3.6-2 6-2h12c2.4 0 4.4.6 6 2-1.6.8-3.6 2.6-6 2.6H18c-2.4 0-4.4-1.8-6-2.6z"
      fill={ink}
    />
    <circle cx="11.4" cy="31.6" r="1.8" fill={ink} />
    <circle cx="36.6" cy="31.6" r="1.8" fill={ink} />
    <rect x="22" y="33.6" width="4" height="8" rx="1" fill={ink} />
    <circle cx="24" cy="43.4" r="2.8" fill={ink} />
    {ink !== cut && cutLine(cut, "M24 8.4V28M22 36l4-1M22 38.6l4-1", 1)}
  </g>
);

/** A key, bow down and wards up: a quatrefoil bow, the shank and a bit cut with its wards. */
const keyInk: Inked = (cut, ink) => (
  <g>
    {[
      [24, 36.6],
      [20.4, 40.2],
      [27.6, 40.2],
      [24, 43.8],
    ].map(([x, y]) => (
      <circle key={`${x}${y}`} cx={x} cy={y} r="3.6" fill={ink} />
    ))}
    <circle cx="24" cy="40.2" r="4" fill={ink} />
    <rect x="22.2" y="6" width="3.6" height="31" rx="1" fill={ink} />
    <rect x="20.6" y="31" width="6.8" height="2.6" rx="0.8" fill={ink} />
    <path d="M25.8 4.6h8.2v12.4h-8.2z" fill={ink} />
    {ink !== cut && (
      <g>
        <circle cx="24" cy="40.2" r="2" fill={cut} />
        <path d="M30 4.6v5.4M25.8 13h4.8" stroke={cut} strokeWidth="1.6" />
      </g>
    )}
  </g>
);

const key: Draw = (cut) => (
  <g transform="rotate(180 24 24)">{keyInk(cut, W)}</g>
);
const keysCrossed: Draw = (cut) =>
  saltire(
    cut,
    keyInk,
    (c, i) => <g transform="translate(48 0) scale(-1 1)">{keyInk(c, i)}</g>,
    38,
  );
const swordInPlace: Draw = (cut) => swordInk(cut, W);
const crossedSwords: Draw = (cut) => saltire(cut, swordInk, swordInk, 38);
const swordAndKey: Draw = (cut) =>
  saltire(
    cut,
    swordInk,
    (c, i) => <g transform="translate(48 0) scale(-1 1)">{keyInk(c, i)}</g>,
    38,
  );

/** A flanged mace, upright. */
const mace: Draw = (cut) => (
  <g>
    <path
      d={taper([
        [24, 44, 3.6],
        [24, 30, 2.8],
        [24, 18, 3],
      ])}
      fill={W}
    />
    <circle cx="24" cy="44" r="2.4" fill={W} />
    <path d="M24 2.6l2.4 4.4h-4.8z" fill={W} />
    <path
      d="M15 14C17 9.6 20.4 7 24 7s7 2.6 9 7c-2 4.4-5.4 7-9 7s-7-2.6-9-7z"
      fill={W}
    />
    {cutLine(
      cut,
      "M24 8.4v11.4M19.4 9.4c-1.4 3-1.4 6.2 0 9.2M28.6 9.4c1.4 3 1.4 6.2 0 9.2",
      1,
    )}
    <rect x="20.4" y="21" width="7.2" height="2.6" rx="1" fill={W} />
    {cutLine(cut, "M22.2 32h3.6M22.2 35h3.6M22.2 38h3.6", 0.9)}
  </g>
);

/** A trident, its three barbed prongs up. */
const trident: Draw = () => (
  <g fill={W}>
    <path d="M22.4 17h3.2v27.4h-3.2z" />
    <path d="M24 2l3.2 6.4h-2v9h-2.4v-9h-2z" />
    <path d="M10.6 5.6l3 5.4H12v4.6c0 2.4 1.6 3.6 4 3.6h16c2.4 0 4-1.2 4-3.6V11h-1.6l3-5.4 3 5.4h-1.6v4.6c0 4.4-3 7-7.4 7H16.6c-4.4 0-7.4-2.6-7.4-7V11H7.6z" />
    <path d="M12 11l-2.6 2.6M36 11l2.6 2.6" {...strokeW(1.4)} />
    <rect x="20.6" y="24.4" width="6.8" height="2.4" rx="0.8" />
  </g>
);

/** A spear blade on a shaft from (x1, y1) up to (x2, y2). */
function spear(x1: number, y1: number, x2: number, y2: number, ink = W) {
  const a = (Math.atan2(y2 - y1, x2 - x1) * 180) / Math.PI;
  return (
    <g>
      <path
        d={`M${x1} ${y1}L${x2} ${y2}`}
        stroke={ink}
        strokeWidth="2"
        strokeLinecap="round"
      />
      <path d={leafPath(x2, y2, a, 9, 2.6)} fill={ink} />
    </g>
  );
}

/** An oval hide shield before two crossed spears. */
const spearShield: Draw = (cut) => (
  <g>
    {spear(41, 44, 10, 6.6)}
    {spear(7, 44, 38, 6.6)}
    <ellipse cx="24" cy="25" rx="10.6" ry="16.6" fill={cut} />
    <ellipse cx="24" cy="25" rx="9.2" ry="15.2" fill={W} />
    <path d="M22.6 9.8h2.8v30.4h-2.8z" fill={cut} />
    <path
      d="M24 13.4l4.6 5.6L24 24.6 19.4 19zM24 25.4l4.6 5.6L24 36.6 19.4 31z"
      fill={W}
    />
    {cutLine(
      cut,
      "M17 14.6c-1.6 6.6-1.6 14.2 0 20.8M31 14.6c1.6 6.6 1.6 14.2 0 20.8",
      1,
    )}
  </g>
);

/** A strung bow with an arrow nocked and drawn, set on the diagonal. */
const bowArrow: Draw = () => (
  <g transform="rotate(45 24 24)">
    <path
      d={taper([
        [6, 30, 1.4],
        [8.6, 22, 2.6],
        [16, 13.4, 3],
        [24, 11, 3.2],
        [32, 13.4, 3],
        [39.4, 22, 2.6],
        [42, 30, 1.4],
      ])}
      fill={W}
    />
    <path
      d="M6.6 29.4L24 35.6l17.4-6.2"
      stroke={W}
      strokeWidth="0.9"
      fill="none"
    />
    <path d="M24 37V6" {...strokeW(1.8)} />
    <path d="M24 0.6l3 6h-6z" fill={W} />
    <path d="M24 33l-3 3.4v4.4l3-3 3 3v-4.4z" fill={W} />
  </g>
);

/** A hammer, head up: a squared head on a tapering haft. */
const hammerInk: Inked = (cut, ink) => (
  <g>
    <path d="M22.4 12h3.2l.8 32h-4.8z" fill={ink} />
    <path
      d="M14 4.6h17c1.6 0 3 1.4 3 3v4.4c0 1.6-1.4 3-3 3H14l-2.6-1.6V6.2z"
      fill={ink}
    />
    {ink !== cut && cutLine(cut, "M30 5.4v9", 0.9)}
  </g>
);
const hammersCrossed: Draw = (cut) =>
  saltire(
    cut,
    hammerInk,
    (c, i) => <g transform="translate(48 0) scale(-1 1)">{hammerInk(c, i)}</g>,
    40,
  );

/** A pick, head up. */
const pickInk: Inked = (_cut, ink) => (
  <g>
    <path d="M22.6 9h2.8l.6 35h-4z" fill={ink} />
    <path
      d="M24 5.6c6 0 12 2.4 17 7.4-5.6-2.6-11.2-3.4-17-3.2-5.8-.2-11.4.6-17 3.2 5-5 11-7.4 17-7.4z"
      fill={ink}
    />
    <rect x="21.4" y="5" width="5.2" height="6.2" rx="1" fill={ink} />
  </g>
);
/** A shovel, blade up, its D-grip at the foot. */
const shovelInk: Inked = (cut, ink) => (
  <g>
    <path
      d="M17.6 4.6h12.8v11.4c0 3.6-2.8 6.4-6.4 6.4s-6.4-2.8-6.4-6.4z"
      fill={ink}
    />
    <path d="M22.6 21h2.8v17h-2.8z" fill={ink} />
    <path d="M19 37.6h10v6.6H19z" fill={ink} />
    {ink !== cut && (
      <rect x="21.4" y="39.4" width="5.2" height="3" rx="1" fill={cut} />
    )}
    {ink !== cut && cutLine(cut, "M24 7v10", 0.9)}
  </g>
);
const pickAndShovel: Draw = (cut) => saltire(cut, pickInk, shovelInk, 40);

/** An oar, blade down. */
const oarInk: Inked = (cut, ink) => (
  <g>
    <rect x="22.6" y="2.6" width="2.8" height="30" rx="1.2" fill={ink} />
    <path
      d="M24 26c3.4 1.6 4.4 6.4 4.2 11-.2 4-1.8 6.8-4.2 8-2.4-1.2-4-4-4.2-8-.2-4.6.8-9.4 4.2-11z"
      fill={ink}
    />
    <rect x="21.4" y="8" width="5.2" height="2.4" rx="1" fill={ink} />
    {ink !== cut && cutLine(cut, "M24 31v11", 0.9)}
  </g>
);
const oarCrossed: Draw = (cut) => saltire(cut, oarInk, oarInk, 36);

/** A quill pen, nib down. */
const quillInk: Inked = (cut, ink) => (
  <g>
    <path d="M24 44.6l-1.4-6V30h2.8v8.6z" fill={ink} />
    <path
      d="M24 31c-4.6-4-6.6-9.6-6.6-15.4C17.4 10 20 5 24 2c4 3 6.6 8 6.6 13.6 0 5.8-2 11.4-6.6 15.4z"
      fill={ink}
    />
    {ink !== cut &&
      cutLine(cut, "M24 4v26M24 12l-3.4-2.4M24 17.4l4-3M24 22.4l-4-2.6", 0.9)}
  </g>
);
const quillCrossed: Draw = (cut) => saltire(cut, quillInk, quillInk, 34);

/** A cogwheel: twelve teeth, a broad rim, four spokes and the hub. */
const cog: Draw = (cut) => (
  <g>
    {Array.from({ length: 12 }, (_, k) => (
      <path
        key={k}
        d="M21.2 2.6h5.6l1 6.6h-7.6z"
        fill={W}
        transform={`rotate(${k * 30} 24 24)`}
      />
    ))}
    <circle cx="24" cy="24" r="16" fill={W} />
    <circle cx="24" cy="24" r="10.8" fill={cut} />
    {[0, 90].map((a) => (
      <rect
        key={a}
        x="22.2"
        y="13.4"
        width="3.6"
        height="21.2"
        fill={W}
        transform={`rotate(${a + 45} 24 24)`}
      />
    ))}
    <circle cx="24" cy="24" r="4.6" fill={W} />
    <circle cx="24" cy="24" r="1.8" fill={cut} />
  </g>
);

/** A wheel: rim, six turned spokes and the hub, as in the arms of Mainz. */
const wheel: Draw = (cut) => (
  <g>
    <circle cx="24" cy="24" r="20" fill={W} />
    <circle cx="24" cy="24" r="15" fill={cut} />
    {Array.from({ length: 6 }, (_, k) => (
      <path
        key={k}
        d={taper([
          [24, 24, 3.6],
          [24, 16, 2.4],
          [24, 9.4, 3.4],
        ])}
        fill={W}
        transform={`rotate(${k * 60} 24 24)`}
      />
    ))}
    <circle cx="24" cy="24" r="5" fill={W} />
    <circle cx="24" cy="24" r="1.8" fill={cut} />
    {Array.from({ length: 12 }, (_, k) => {
      const [x, y] = polar(k * 30 + 15, 17.5);
      return <circle key={k} cx={x} cy={y} r="0.8" fill={cut} />;
    })}
  </g>
);

/** An anchor: ring, stock with knobs, shank, and arms curving up to barbed flukes. */
const anchorInk: Inked = (cut, ink) => (
  <g>
    <circle
      cx="24"
      cy="6.4"
      r="3.6"
      fill="none"
      stroke={ink}
      strokeWidth="2.4"
    />
    <rect x="12" y="11" width="24" height="3.4" rx="1.4" fill={ink} />
    <circle cx="11.6" cy="12.7" r="2.2" fill={ink} />
    <circle cx="36.4" cy="12.7" r="2.2" fill={ink} />
    <path d="M22 9.6h4V40h-4z" fill={ink} />
    <path
      d="M7.6 27.6c1 8 7.6 13.6 16.4 13.6s15.4-5.6 16.4-13.6l-3.6 1.2C35.4 34.4 30.4 37.4 24 37.4s-11.4-3-12.8-8.6z"
      fill={ink}
    />
    <path d="M4.6 30.6l3.4-9.4 6.4 7.6z" fill={ink} />
    <path d="M43.4 30.6L40 21.2l-6.4 7.6z" fill={ink} />
    <path d="M20 41.4l4 3.4 4-3.4z" fill={ink} />
    {ink !== cut && cutLine(cut, "M24 17v20", 0.8)}
  </g>
);
const anchor: Draw = (cut) => anchorInk(cut, W);

/** A fouled anchor: the cable passed through the ring and twisting about the shank. */
const anchorRope: Draw = (cut) => {
  const rope =
    "M27.6 6.4c5 1.4 6.4 5.6 2.4 8-4.6 2.8-12.4 3.6-12.4 8.4 0 4.6 13.8 4 13.8 9.2 0 4.4-9 4.2-9.6 8.6";
  return (
    <g>
      {anchorInk(cut, W)}
      <path
        d={rope}
        fill="none"
        stroke={cut}
        strokeWidth="5"
        strokeLinecap="round"
      />
      <path d={rope} {...strokeW(2.4)} />
      {cutLine(
        cut,
        "M31 9.6l1.4 1M23.6 17l-.4 1.6M18 21.4l1.6.6M26.6 28.4l-.4 1.6M30 33.4l1.4-.4",
        0.8,
      )}
    </g>
  );
};

/** A balance: a pillar with its beam, the pans hung on chains. */
const scales: Draw = (cut) => (
  <g>
    <path d="M22.6 9h2.8v30h-2.8z" fill={W} />
    <path d="M15.4 44c1.2-3.2 4.6-5.2 8.6-5.2s7.4 2 8.6 5.2z" fill={W} />
    <circle cx="24" cy="6.6" r="2.8" fill={W} />
    <path
      d="M6.4 12.6c6-1.2 11.8-1.8 17.6-1.8s11.6.6 17.6 1.8v2.2c-6-1-11.8-1.6-17.6-1.6S12.4 13.8 6.4 14.8z"
      fill={W}
    />
    <circle cx="7.4" cy="13.6" r="1.8" fill={W} />
    <circle cx="40.6" cy="13.6" r="1.8" fill={W} />
    <path
      d="M7.4 14.4L2.6 28M7.4 14.4L12.2 28M40.6 14.4L35.8 28M40.6 14.4L45.4 28"
      {...strokeW(1.2)}
    />
    <path
      d="M1.4 28h12c0 3.6-2.6 6-6 6s-6-2.4-6-6zM34.6 28h12c0 3.6-2.6 6-6 6s-6-2.4-6-6z"
      fill={W}
    />
    {cutLine(cut, "M24 9.6v28", 0.8)}
  </g>
);

/** An open book, its pages curving up from the spine, lines of text cut. */
const book: Draw = (cut) => (
  <g>
    <path
      d="M3.6 13.6c7-1.6 14-.8 20.4 2.6 6.4-3.4 13.4-4.2 20.4-2.6v24c-7-1.6-14-.8-20.4 2.6-6.4-3.4-13.4-4.2-20.4-2.6z"
      fill={W}
    />
    <path
      d="M2 16.4v23.4c7.4-1.4 14.8-.6 22 2.8 7.2-3.4 14.6-4.2 22-2.8V16.4"
      fill="none"
      stroke={W}
      strokeWidth="1.6"
      strokeLinejoin="round"
    />
    {cutLine(cut, "M24 16.6V40", 1.4)}
    {cutLine(
      cut,
      "M7.4 19.6c4.4-.6 8.4-.2 12.4 1.4M7.4 24c4.4-.6 8.4-.2 12.4 1.4M7.4 28.4c4.4-.6 8.4-.2 12.4 1.4M7.4 32.8c4.4-.6 8.4-.2 12.4 1.4M40.6 19.6c-4.4-.6-8.4-.2-12.4 1.4M40.6 24c-4.4-.6-8.4-.2-12.4 1.4M40.6 28.4c-4.4-.6-8.4-.2-12.4 1.4M40.6 32.8c-4.4-.6-8.4-.2-12.4 1.4",
      0.9,
    )}
  </g>
);

/** A closed book standing, bound in boards with corner pieces and two clasps. */
const bookClosed: Draw = (cut) => (
  <g>
    <path
      d="M11 5h24.6c1.4 0 2.4 1 2.4 2.4V41c0 1.4-1 2.4-2.4 2.4H11z"
      fill={W}
    />
    <path
      d="M9 6.4C9 5.6 9.6 5 10.4 5h2.6v38.4h-2.6c-.8 0-1.4-.6-1.4-1.4z"
      fill={W}
    />
    {cutLine(cut, "M13 5v38.4M17 9.4h16.6v29.6H17z", 1)}
    <path d={starPath(4, 7.4, 2.2, 25.2, 24.2)} fill={cut} />
    {cutLine(cut, "M38 15h3.6v4.4H38M38 29h3.6v4.4H38", 1.2)}
  </g>
);

/** A hand torch: a banded, tapering haft, the cup, and the flame burning in three tongues. */
const torch: Draw = (cut) => (
  <g>
    <path
      d="M24 2c1.4 3.6 5.2 6.2 7.2 10.4 1.6 3.4.2 7.6-3.2 8.6 1-2.2.6-4.4-.8-6-.2 3.4-1.4 5.6-3.2 6.6-1.8-1-3-3.2-3.2-6.6-1.4 1.6-1.8 3.8-.8 6-3.4-1-4.8-5.2-3.2-8.6C18.8 8.2 22.6 5.6 24 2z"
      fill={W}
    />
    <path
      d="M24 10.6c.8 2 2.4 3.4 2.4 5.6 0 1.4-1 2.6-2.4 2.6s-2.4-1.2-2.4-2.6c0-2.2 1.6-3.6 2.4-5.6z"
      fill={cut}
    />
    <path d="M15.6 21.6h16.8l-2 5H17.6z" fill={W} />
    <path d="M19 27.4h10l-2.6 17.2h-4.8z" fill={W} />
    {cutLine(cut, "M19.6 31.4l8.6-1.6M20.2 36l7.4-1.4M20.8 40.6l6.2-1.2", 1)}
  </g>
);

/** A bell: its crown loop, waist and flaring lip, the sound bow cut, the clapper below. */
const bell: Draw = (cut) => (
  <g>
    <path d="M21 8.4a3 3 0 0 1 6 0" {...strokeW(2.4)} />
    <path
      d="M24 9.2c-6.2 0-9.4 4.6-9.6 11.6l-.6 9.4c-.4 3.6-2.6 6-5.8 7.6v2.4h32v-2.4c-3.2-1.6-5.4-4-5.8-7.6l-.6-9.4c-.2-7-3.4-11.6-9.6-11.6z"
      fill={W}
    />
    {cutLine(cut, "M11.4 34.6c8.4-1.6 16.8-1.6 25.2 0M14.6 15.6h18.8", 1.1)}
    <circle cx="24" cy="43" r="3" fill={W} />
  </g>
);

/** A bundle of rods bound with crossing straps, an axe-head on one side: the old sign of authority. */
const rodBundle: Draw = (cut) => (
  <g>
    <path d="M18 4.6h12V44H18z" fill={W} />
    {cutLine(cut, "M20.4 4.6V44M22.8 4.6V44M25.2 4.6V44M27.6 4.6V44", 0.7)}
    {[11, 21, 31].map((y) => (
      <g key={y}>
        <path
          d={`M17 ${y}l14 5.4M31 ${y}l-14 5.4`}
          stroke={cut}
          strokeWidth="3.6"
        />
        <path
          d={`M17 ${y}l14 5.4M31 ${y}l-14 5.4`}
          stroke={W}
          strokeWidth="1.8"
        />
      </g>
    ))}
    <path
      d="M17.4 6.4h-2.2V9c-4 .4-7.6 3-9 6.6 2.6-1 5.4-1 8.2.2 1.2-1.8 2-3.4 3-4z"
      fill={W}
    />
    <path
      d="M17 8.6c-3.6.2-7 1.8-9.4 4.8M24 2.6v2"
      stroke={cut}
      strokeWidth="0.8"
      fill="none"
    />
    <circle cx="24" cy="3" r="1.8" fill={W} />
  </g>
);

/** A plain heater shield with a narrow border cut inside its edge. */
const shieldPlain: Draw = (cut) => (
  <g>
    <path d="M7 5h34v17c0 11.6-7 19.4-17 23.4C14 41.4 7 33.6 7 22z" fill={W} />
    <path
      d="M10.6 8.6h26.8V22c0 9.2-5.4 15.6-13.4 19.4C16 37.6 10.6 31.2 10.6 22z"
      fill="none"
      stroke={cut}
      strokeWidth="1.2"
    />
  </g>
);

/** A plough: the wheeled fore-carriage, beam and handles, the coulter, share and mouldboard. */
const plough: Draw = (cut) => (
  <g>
    <circle cx="10" cy="34.6" r="6" fill={W} />
    <circle cx="10" cy="34.6" r="3.6" fill={cut} />
    <circle cx="10" cy="34.6" r="1.4" fill={W} />
    <path d="M10 34.6L37.6 21" {...strokeW(3.2)} />
    <path d="M30 30L43.6 8.6M34 31.4L46 14" {...strokeW(2.6)} />
    <path d="M20.6 29.4l-2.4 11.4" {...strokeW(2.4)} />
    <path d="M21.6 40.8h18.6l2-6c-6.4-.4-12.8.8-18.2 3.6z" fill={W} />
    <path d="M26.6 26.6L30.6 40" {...strokeW(3)} />
  </g>
);

/** An anvil on its block: the horn to dexter, the heel squared. */
const anvil: Draw = (cut) => (
  <g>
    <path
      d="M3.6 14.6h29.6c4.4 0 8.4.8 11.2 2.6v4.4H38c-2.6 0-4.4 1.6-5.4 4l-.8 2h-15.6l-1-2.6c-1-2.6-3.4-4-6.6-4.2C5.6 20.6 3.6 18 3.6 14.6z"
      fill={W}
    />
    <path d="M17 27.6h14l1.6 5H15.4z" fill={W} />
    <path d="M12 34.6h24l2 7.6H10z" fill={W} />
    {cutLine(cut, "M4.8 17.6h37.6", 1)}
    <rect x="35" y="15.2" width="2.2" height="2.2" fill={cut} />
  </g>
);

/* ───────────────────────────── buildings ───────────────────────────── */

/** A battlemented tower outline from (x, bottom) up to `top`, `w` wide, with `n` merlons. */
function towerPath(x: number, w: number, top: number, bottom: number, n = 3) {
  const m = w / (2 * n - 1);
  let d = `M${r2(x)} ${r2(bottom)}V${r2(top)}`;
  for (let k = 0; k < n; k++) {
    d += `h${r2(m)}`;
    if (k < n - 1) d += `v3h${r2(m)}v-3`;
  }
  return `${d}V${r2(bottom)}z`;
}

/** Courses of masonry cut across a block, every `step` units, the joints staggered. */
function masonry(
  cut: string,
  x0: number,
  x1: number,
  y0: number,
  y1: number,
  step = 4.2,
) {
  let d = "";
  let row = 0;
  for (let y = y0 + step; y < y1 - 0.5; y += step, row++) {
    d += `M${r2(x0)} ${r2(y)}H${r2(x1)}`;
    for (let x = x0 + (row % 2 ? 3 : 6); x < x1 - 1; x += 6)
      d += `M${r2(x)} ${r2(y)}v${r2(Math.min(step, y1 - y))}`;
  }
  return cutLine(cut, d, 0.6);
}

/** A castle of three towers, the middle one tallest, its gate open: the castle of Castile. */
const castle: Draw = (cut) => (
  <g>
    <path d={towerPath(12, 24, 22, 44, 4)} fill={W} />
    <path d={towerPath(3.6, 10.6, 11.6, 44)} fill={W} />
    <path d={towerPath(33.8, 10.6, 11.6, 44)} fill={W} />
    <path d={towerPath(17.4, 13.2, 3.4, 30)} fill={W} />
    {cutLine(
      cut,
      "M3.6 15.4h10.6M33.8 15.4h10.6M17.4 7.2h13.2M14.2 26h19.6",
      1,
    )}
    {masonry(cut, 3.6, 14.2, 15.4, 44)}
    {masonry(cut, 33.8, 44.4, 15.4, 44)}
    {masonry(cut, 17.4, 30.6, 7.2, 26)}
    {masonry(cut, 14.2, 33.8, 26, 44)}
    <path d="M19.6 44v-7.4a4.4 4.4 0 0 1 8.8 0V44z" fill={cut} />
    <path d="M22.6 18.4v-4a1.4 1.4 0 0 1 2.8 0v4z" fill={cut} />
    <path
      d="M7.6 26.4v-3.6a1.3 1.3 0 0 1 2.6 0v3.6zM37.8 26.4v-3.6a1.3 1.3 0 0 1 2.6 0v3.6z"
      fill={cut}
    />
  </g>
);

/** A single tower, battlemented over a corbelled parapet, with door and windows. */
const tower: Draw = (cut) => (
  <g>
    <path d={towerPath(11.6, 24.8, 4.6, 13.4, 4)} fill={W} />
    <path d="M11.6 13.4h24.8l-2.4 3.4H14z" fill={W} />
    <path d="M14 16.6h20V44H14z" fill={W} />
    {cutLine(cut, "M11.6 8.2h24.8M14 17h20", 1)}
    {masonry(cut, 14, 34, 17, 44)}
    <path d="M19.6 44v-7.6a4.4 4.4 0 0 1 8.8 0V44z" fill={cut} />
    <path d="M22.6 28v-4.4a1.4 1.4 0 0 1 2.8 0V28z" fill={cut} />
  </g>
);

/** A town gate: a battlemented gatehouse between two towers, its portcullis half raised. */
const gate: Draw = (cut) => (
  <g>
    <path d={towerPath(3, 11, 6, 44)} fill={W} />
    <path d={towerPath(34, 11, 6, 44)} fill={W} />
    <path d={towerPath(14, 20, 14, 44, 4)} fill={W} />
    {cutLine(cut, "M3 9.6h11M34 9.6h11M14 17.6h20", 1)}
    {masonry(cut, 3, 14, 9.6, 44)}
    {masonry(cut, 34, 45, 9.6, 44)}
    <path d="M17 44V29a7 7 0 0 1 14 0v15z" fill={cut} />
    <path d="M17.8 29.4a6.2 6.2 0 0 1 12.4 0v6H17.8z" fill={W} />
    {cutLine(
      cut,
      "M20.4 24v11.4M24 22.8v12.6M27.6 24v11.4M17.8 28h12.4M17.8 31.8h12.4",
      1,
    )}
    {[19, 22.6, 26.2, 29].map((x) => (
      <path key={x} d={`M${x - 0.9} 35.2l.9 2.2.9-2.2z`} fill={W} />
    ))}
    <path
      d="M7.4 22v-4a1.2 1.2 0 0 1 2.4 0v4zM38.2 22v-4a1.2 1.2 0 0 1 2.4 0v4z"
      fill={cut}
    />
  </g>
);

/** A stone bridge of three arches over running water. */
const bridge: Draw = (cut) => (
  <g>
    <path d="M2 14h44v3H2z" fill={W} />
    {Array.from({ length: 11 }, (_, k) => (
      <rect key={k} x={2 + k * 4} y="10.6" width="2.4" height="3.6" fill={W} />
    ))}
    <path
      d="M2 18h44v20.6h-3v-6a4.5 4.5 0 0 0-9 0v6h-3V30a7 7 0 0 0-14 0v8.6h-3v-6a4.5 4.5 0 0 0-9 0v6H2z"
      fill={W}
    />
    {cutLine(cut, "M2 21.6h44", 0.8)}
    {cutLine(
      cut,
      "M15 30a9 9 0 0 1 18 0M3.1 32.6a6.4 6.4 0 0 1 12.8 0M32.1 32.6a6.4 6.4 0 0 1 12.8 0",
      0.8,
    )}
    <path
      d="M3 42.6c3.4-2.2 6.8-2.2 10.2 0s6.6 2.2 10 0 6.6-2.2 10 0 6.8 2.2 10.2 0"
      {...strokeW(2)}
    />
    <path
      d="M8 46.4c2.6-1.6 5.2-1.6 7.8 0s5.2 1.6 7.8 0 5.2-1.6 7.8 0 5.2 1.6 7.8 0"
      {...strokeW(1.6)}
    />
  </g>
);

/** A lighthouse on its rock: a banded, tapering tower, the gallery and lantern, its beams thrown wide. */
const lighthouse: Draw = (cut) => (
  <g>
    <path d="M16.6 40.6L20.4 15h7.2l3.8 25.6z" fill={W} />
    <path d="M19.8 21h8.4l.8 5H19zM18.6 30h10.8l.8 5.4H17.8z" fill={cut} />
    <rect x="17.4" y="12.6" width="13.2" height="2.8" rx="0.6" fill={W} />
    <rect x="20" y="6.6" width="8" height="6" fill={W} />
    <rect x="21.6" y="7.8" width="4.8" height="3.8" fill={cut} />
    <path d="M19.4 6.8a4.6 4.6 0 0 1 9.2 0z" fill={W} />
    <path d="M24 2.2v2.4" {...strokeW(1.4)} />
    <path d="M19 8.4L3 4.4v8.4zM29 8.4l16-4v8.4z" fill={W} />
    <path
      d="M4 46c1.4-4 4.6-6 8.4-6.4 2.4-2.4 6-3 9.4-2 3.4-1.4 7-1.2 9.8.8 4.6-.4 9 2.4 12.4 7.6z"
      fill={W}
    />
  </g>
);

/* ───────────────────────────── ships ───────────────────────────── */

const seaLines = (y = 41) => (
  <g>
    <path
      d={`M3 ${y}c3.4-2.2 6.8-2.2 10.2 0s6.6 2.2 10 0 6.6-2.2 10 0 6.8 2.2 10.2 0`}
      {...strokeW(2)}
    />
    <path
      d={`M8 ${y + 4}c2.6-1.6 5.2-1.6 7.8 0s5.2 1.6 7.8 0 5.2-1.6 7.8 0 5.2 1.6 7.8 0`}
      {...strokeW(1.6)}
    />
  </g>
);

/** A square sail on a mast at x between yard heights y0 and y1, bellied a little. */
const squareSail = (x: number, half: number, y0: number, y1: number) =>
  `M${r2(x - half)} ${r2(y0)}H${r2(x + half)}Q${r2(x + half + 1.6)} ${r2((y0 + y1) / 2)} ${r2(x + half)} ${r2(y1)}H${r2(x - half)}Q${r2(x - half + 1.6)} ${r2((y0 + y1) / 2)} ${r2(x - half)} ${r2(y0)}Z`;

/** A full-rigged ship under sail on the sea: three masts of square sails, pennants flying, the stern raised. */
const ship: Draw = (cut) => (
  <g>
    <path
      d="M4.6 28.6h38.8l1-4.6h-8.6v4.6M4.6 28.6l3.4 7c.8 1.4 2 2 3.6 2h24.8c1.6 0 2.8-.6 3.6-2l3.4-7"
      fill={W}
    />
    <path
      d="M4.6 28.6h38.8l-3.4 7c-.8 1.4-2 2-3.6 2H11.6c-1.6 0-2.8-.6-3.6-2z"
      fill={W}
    />
    <path d="M35.4 23.6h8.8l-.8 5h-8z" fill={W} />
    <path d="M4.6 28.6L1 22.6" {...strokeW(1.4)} />
    {cutLine(cut, "M9 31.4h30", 0.9)}
    {[12.6, 17.4, 22.2, 27, 31.8].map((x) => (
      <rect key={x} x={x} y="32.6" width="2" height="1.8" fill={cut} />
    ))}
    {[
      [13, 8, 6.4],
      [24, 4.4, 7.4],
      [34.6, 9, 5.6],
    ].map(([x, top, h]) => (
      <g key={x}>
        <path d={`M${x} ${top - 2}V28.6`} {...strokeW(1.3)} />
        <path d={squareSail(x, h * 0.8, top + 1, top + 7.6)} fill={W} />
        <path
          d={squareSail(x, h, top + 9, top + 18.4 - (x === 24 ? 0 : 2))}
          fill={W}
        />
        <path d={`M${x} ${top - 2}l5 1.4-5 1.4z`} fill={W} />
      </g>
    ))}
    {seaLines(41.4)}
  </g>
);

/** A lymphad: the Highland galley, its single sail set, oars out and flags flying. */
const shipGalley: Draw = (cut) => (
  <g>
    <path
      d="M3.4 22.6c2.6 7.6 9.4 11.4 20.6 11.4s18-3.8 20.6-11.4l-3.6 3.6c-3.8 2-9.6 3-17 3s-13.2-1-17-3z"
      fill={W}
    />
    <path
      d={taper([
        [5.4, 25.6, 2.6],
        [2.6, 20.4, 2],
        [4, 17.4, 1.6],
      ])}
      fill={W}
    />
    <path
      d={taper([
        [42.6, 25.6, 2.6],
        [45.4, 20.4, 2],
        [44, 17.4, 1.6],
      ])}
      fill={W}
    />
    <path d="M24 28.6V3.6" {...strokeW(1.6)} />
    <path d="M12 8.6h24" {...strokeW(1.8)} />
    <path d={squareSail(24, 11, 9.6, 23.6)} fill={W} />
    {cutLine(cut, "M24 10.4v12.4", 0.8)}
    <path d="M24 3.4l6.6 1.6-6.6 1.8z" fill={W} />
    {[10, 15, 20, 28, 33, 38].map((x) => (
      <path key={x} d={`M${x} 30.4L${x - 4} 42`} {...strokeW(1.5)} />
    ))}
    {cutLine(cut, "M9 27.6c4.4 1.8 9.4 2.6 15 2.6s10.6-.8 15-2.6", 0.9)}
  </g>
);

/** A longship: a dragon at the prow, shields along the side, the striped sail set. */
const longship: Draw = (cut) => (
  <g>
    <path d="M7.6 28.6h33c-1.4 4.6-7.6 7.6-16.6 7.6s-15-3-16.4-7.6z" fill={W} />
    <path
      d={taper([
        [9, 30.6, 3.4],
        [5.6, 26, 2.8],
        [4.6, 20, 2.6],
        [6.6, 16, 2.6],
      ])}
      fill={W}
    />
    <F d="M7.6 14.6L3.4 15l-1.6 1.6 3 .6L4 19l4.4-1z" />
    <path
      d={taper([
        [39, 30.6, 3.4],
        [42.6, 26, 2.8],
        [43.6, 20.6, 2.2],
        [41.4, 18.4, 1.8],
        [40.4, 20.4, 1.4],
      ])}
      fill={W}
    />
    <path d="M24 28.6V3.4" {...strokeW(1.6)} />
    <path d={squareSail(24, 11.6, 6, 24.6)} fill={W} />
    <path
      d="M15.8 6.4h3.4v18h-3.4zM22.4 6.4h3.4v18h-3.4zM29 6.4h3.4v18H29z"
      fill={cut}
    />
    {[12, 17, 22, 27, 32, 37].map((x) => (
      <g key={x}>
        <circle cx={x} cy="29" r="2.4" fill={W} />
        <circle
          cx={x}
          cy="29"
          r="2.4"
          fill="none"
          stroke={cut}
          strokeWidth="0.8"
        />
      </g>
    ))}
    {seaLines(40.6)}
  </g>
);

/** A caravel: high-sterned, three lateen sails bearing crosses, on the sea. */
const caravel: Draw = (cut) => (
  <g>
    <path
      d="M3 27.6l5.4 8.6c.6 1 1.8 1.6 3 1.6h24.8c3.6 0 6.6-4.6 8.2-13.6h-8.8v3.4z"
      fill={W}
    />
    {cutLine(cut, "M7 31h31", 0.9)}
    {[
      [12.4, 8.6, 9],
      [23.4, 3.4, 11],
      [34, 10, 7.6],
    ].map(([x, top, h]) => (
      <g key={x}>
        <path d={`M${x} ${top}V28`} {...strokeW(1.3)} />
        <path
          d={`M${r2(x - h)} ${r2(top + h * 1.7)}L${r2(x + h * 0.4)} ${r2(top - 1)}Q${r2(x + h * 0.6)} ${r2(top + h)} ${r2(x + 1)} ${r2(top + h * 1.9)}Z`}
          fill={W}
        />
        <path
          d={`M${r2(x - h * 0.3 - 1.4)} ${r2(top + h * 1.1)}h2.8M${r2(x - h * 0.3)} ${r2(top + h * 1.1 - 1.4)}v2.8`}
          stroke={cut}
          strokeWidth="1.2"
        />
      </g>
    ))}
    <path d="M23.4 3.4l5 1.2-5 1.4z" fill={W} />
    {seaLines(41)}
  </g>
);

/** A paddle steamer: the paddle box at its side, a tall funnel smoking, masts fore and aft. */
const steamship: Draw = (cut) => (
  <g>
    <path
      d="M2.4 28.6h43.2l-3.2 7.4c-.6 1.2-1.6 1.8-2.8 1.8H8.6c-1.2 0-2.2-.6-2.8-1.8z"
      fill={W}
    />
    <rect x="15.4" y="22.6" width="21" height="6" fill={W} />
    {[18, 22, 30, 34].map((x) => (
      <rect key={x} x={x} y="24.2" width="2" height="2.2" fill={cut} />
    ))}
    <path d="M16 29.6a8.6 8.6 0 0 1 17.2 0z" fill={W} />
    {cutLine(
      cut,
      "M24.6 29.6V22.4M24.6 29.6l-5.4-4.4M24.6 29.6l5.4-4.4M24.6 29.6l-7.4-1.6M24.6 29.6l7.4-1.6",
      0.9,
    )}
    <path d="M26 8.4h5.6v14.2H26z" fill={W} />
    {cutLine(cut, "M26 11.4h5.6", 1)}
    {[
      [32, 5.4, 2.8],
      [37, 4, 3.2],
      [42.4, 3.6, 2.8],
    ].map(([x, y, r]) => (
      <circle key={x} cx={x} cy={y} r={r} fill={W} />
    ))}
    <path
      d="M9.4 28.6V10M41 28.6V14M9.4 12l-6 16.6M41 16l4 12.6"
      {...strokeW(1.3)}
    />
    {seaLines(41.4)}
  </g>
);

/* ───────────────────────────── celestial ───────────────────────────── */

/** Sixteen rays, straight and wavy by turns, from radius r0 out to r1 round (cx, cy); `from`..`to` limits the arc. */
function rays(
  cx: number,
  cy: number,
  r0: number,
  r1: number,
  from = 0,
  to = 360,
) {
  const n = 16;
  return Array.from({ length: n }, (_, k) => {
    const a = (k * 360) / n - 90;
    const norm = ((a % 360) + 360) % 360;
    if (!(from === 0 && to === 360) && !(norm >= from && norm <= to))
      return null;
    if (k % 2 === 0) {
      const [x1, y1] = polar(a - 5.6, r0, cx, cy);
      const [x2, y2] = polar(a + 5.6, r0, cx, cy);
      return (
        <path
          key={k}
          d={`M${pt([x1, y1])}L${pt(polar(a, r1, cx, cy))}L${pt([x2, y2])}Z`}
          fill={W}
        />
      );
    }
    const q: Q[] = [0, 1, 2, 3, 4].map((j) => {
      const t = j / 4;
      const [x, y] = polar(
        a + Math.sin(t * Math.PI * 2) * 6,
        r0 + (r1 - 2 - r0) * t,
        cx,
        cy,
      );
      return [x, y, 2.8 - t * 2.4];
    });
    return <path key={k} d={taper(q)} fill={W} />;
  });
}

/** The sun in splendour: a face in a disc, rays straight and wavy by turns. */
const sunInSplendour: Draw = (cut) => (
  <g>
    {rays(24, 24, 9.6, 23)}
    <circle cx="24" cy="24" r="10.6" fill={W} />
    <path
      d="M19.2 21.4c.8-.8 2-.8 2.8 0M26 21.4c.8-.8 2-.8 2.8 0"
      fill="none"
      stroke={cut}
      strokeWidth="1"
      strokeLinecap="round"
    />
    <circle cx="20.6" cy="22.8" r="0.9" fill={cut} />
    <circle cx="27.4" cy="22.8" r="0.9" fill={cut} />
    {cutLine(cut, "M24 22.6l-1 4.2h1.8M21 29.4c1.8 1.2 4.2 1.2 6 0", 0.9)}
  </g>
);

/** The sun rising out of the sea, its rays straight and wavy by turns. */
const sunRising: Draw = () => (
  <g>
    {rays(24, 32, 11.4, 23, 180, 360)}
    <path d="M11.4 32a12.6 12.6 0 0 1 25.2 0z" fill={W} />
    <path d="M2 33h44" {...strokeW(1.8)} />
    {seaLines(38.4)}
  </g>
);

/** A crescent with its horns up and a star of eight points rising between them. */
const moonCrescentStar: Draw = () => (
  <g>
    <path
      d="M9.6 20.4A15.4 15.4 0 1 0 38.4 20.4A12.6 12.6 0 1 1 9.6 20.4Z"
      fill={W}
    />
    <path d={starPath(8, 7.4, 3.2, 24, 13.6)} fill={W} />
  </g>
);

/** A crescent opening to the fly with a five-pointed star beyond it. */
const crescentStar: Draw = () => (
  <g>
    <path
      d="M30.97 13.31A14 14 0 1 0 30.97 34.69A11.4 11.4 0 1 1 30.97 13.31Z"
      fill={W}
      transform="translate(-2 0)"
    />
    <path d={starPath(5, 7, 2.8, 36.6, 24, 180)} fill={W} />
  </g>
);

const star6: Draw = () => <path d={starPath(6, 21, 11.6)} fill={W} />;
const star7: Draw = () => <path d={starPath(7, 21, 9.6)} fill={W} />;

/** A cluster of seven stars, great and small, like the Pleiades. */
const starCluster: Draw = () => (
  <g fill={W}>
    {[
      [24, 22, 9],
      [11, 12, 5],
      [37.6, 11.4, 5.4],
      [9.4, 33, 4.6],
      [38.6, 34, 4.8],
      [24, 39.6, 4.4],
      [24, 6, 3.6],
    ].map(([x, y, r]) => (
      <path key={`${x}${y}`} d={starPath(5, r, r * 0.4, x, y)} />
    ))}
  </g>
);

/** A trimount: three rounded hills, the middle one highest. */
const mountain: Draw = (cut) => (
  <g>
    <path
      d="M2.6 44c0-8.6 4.6-14.6 10.4-14.6 1.8 0 3.4.6 4.6 1.4.6-10.8 3.4-17.8 6.4-17.8s5.8 7 6.4 17.8c1.2-.8 2.8-1.4 4.6-1.4 5.8 0 10.4 6 10.4 14.6z"
      fill={W}
    />
    {cutLine(
      cut,
      "M17.6 30.8c.8 4.4 1.2 8.8 1 13.2M30.4 30.8c-.8 4.4-1.2 8.8-1 13.2",
      1,
    )}
  </g>
);

/** Barry wavy: three wavy bars of water. */
const wavyWater: Draw = () => {
  const band = (y: number) => {
    const top: P[] = [];
    for (let x = 2; x <= 46; x += 1)
      top.push([x, y + Math.sin(((x - 2) / 11) * Math.PI * 2) * 2.4]);
    const bottom = top.map(([x, yy]) => [x, yy + 5.2] as P).reverse();
    return `M${top.map(pt).join("L")}L${bottom.map(pt).join("L")}Z`;
  };
  return (
    <g fill={W}>
      {[9, 20.4, 31.8].map((y) => (
        <path key={y} d={band(y)} />
      ))}
    </g>
  );
};

/* ───────────────────────────── religious and seals ───────────────────────────── */

const latinCross: Draw = () => (
  <path
    d="M20.8 3.6h6.4v10.2h10.6v6.4H27.2v24.2h-6.4V20.2H10.2v-6.4h10.6z"
    fill={W}
  />
);
const greekCross: Draw = () => (
  <path d="M19.6 5h8.8v14.6H43v8.8H28.4V43h-8.8V28.4H5v-8.8h14.6z" fill={W} />
);
/** The Orthodox cross: the title board above, the arms, and the footrest slanting below. */
const orthodoxCross: Draw = () => (
  <g fill={W}>
    <path d="M22 2h4v43.6h-4z" />
    <path d="M17.2 7.4h13.6v3.6H17.2z" />
    <path d="M9 15.4h30v4.6H9z" />
    <path d="M14.4 30.4l20 6.4-1.2 3.6-20-6.4z" />
  </g>
);

/** A sacred flame of three tongues burning in a footed dish. */
const sacredFlame: Draw = (cut) => (
  <g>
    <path
      d="M24 2c3 5 7 8 6.4 14 2.6-2.4 3.2-5.6 2.6-8.4 4.6 4.4 6 11 3.4 16.4-1.8 3.6-5.8 6-12.4 6s-10.6-2.4-12.4-6C9 18.6 10.4 12 15 7.6c-.6 2.8 0 6 2.6 8.4C17 10 21 7 24 2z"
      fill={W}
    />
    <path
      d="M24 13.4c2 3.6 4.4 6 4 9.6-.4 2.8-2 4.6-4 4.6s-3.6-1.8-4-4.6c-.4-3.6 2-6 4-9.6z"
      fill={cut}
    />
    <path d="M9.6 31h28.8c-1 4-6 6.4-14.4 6.4S10.6 35 9.6 31z" fill={W} />
    <rect x="21.4" y="37" width="5.2" height="4" fill={W} />
    <path d="M14 45c1.6-2.8 5-4.4 10-4.4s8.4 1.6 10 4.4z" fill={W} />
  </g>
);

/** A fire altar: the fire burning on a stepped plinth and fluted pillar. */
const fireAltar: Draw = (cut) => (
  <g>
    <path
      d="M24 2.4c2.2 3.6 5.2 5.8 4.8 10.2 1.8-1.6 2.4-4 2-6.2 3.4 3.2 4.4 8 2.4 12-1.4 2.6-4.2 4-9.2 4s-7.8-1.4-9.2-4c-2-4-1-8.8 2.4-12-.4 2.2.2 4.6 2 6.2-.4-4.4 2.6-6.6 4.8-10.2z"
      fill={W}
    />
    <path
      d="M24 10.6c1.4 2.6 3.2 4.4 3 7-.2 2-1.4 3.2-3 3.2s-2.8-1.2-3-3.2c-.2-2.6 1.6-4.4 3-7z"
      fill={cut}
    />
    <path d="M11.6 22.4h24.8l-1.4 3.4H13z" fill={W} />
    <path d="M14.6 26.4h18.8v2.8H14.6z" fill={W} />
    <path d="M18 29.6h12v8.6H18z" fill={W} />
    {cutLine(cut, "M21 30.4v7M24 30.4v7M27 30.4v7", 0.9)}
    <path d="M14.4 38.6h19.2v2.8H14.4zM10.4 41.8h27.2v3H10.4z" fill={W} />
  </g>
);

/** An annulet bordered within by a ring of beads, like the rim of a seal. */
const roundelRing: Draw = () => (
  <g fill={W}>
    <path
      d="M24 4.6a19.4 19.4 0 1 1 0 38.8a19.4 19.4 0 1 1 0-38.8zM24 9.4a14.6 14.6 0 1 0 0 29.2a14.6 14.6 0 1 0 0-29.2z"
      fillRule="evenodd"
    />
    {Array.from({ length: 20 }, (_, k) => {
      const [x, y] = polar(k * 18, 11.8);
      return <circle key={k} cx={x} cy={y} r="1.3" />;
    })}
  </g>
);

/* ───────────────────────────── hands and attires ───────────────────────────── */

/** A stag's attires: a pair of antlers on the frontlet of the skull, the tines turned inward. */
const antlers: Draw = (cut) => {
  const one = (
    <g>
      <T
        q={[
          [20.6, 36, 3.8],
          [16, 29, 3.2],
          [12.4, 21, 2.8],
          [10.6, 12, 2.2],
          [12, 3.6, 0.6],
        ]}
      />
      <T
        q={[
          [17.4, 31, 2.4],
          [21.6, 27.6, 1.6],
          [23, 23.6, 0.4],
        ]}
      />
      <T
        q={[
          [13.6, 24, 2.2],
          [18.4, 19.6, 1.4],
          [19.6, 15.4, 0.4],
        ]}
      />
      <T
        q={[
          [11.2, 15.4, 2],
          [15.4, 11, 1.2],
          [16, 7.4, 0.4],
        ]}
      />
      <T
        q={[
          [15, 28.2, 2],
          [9.6, 27.4, 1.4],
          [6, 24, 0.4],
        ]}
      />
    </g>
  );
  return (
    <g>
      {one}
      {mirror(one)}
      <path
        d="M17.6 34.6c2-1 4.2-1.6 6.4-1.6s4.4.6 6.4 1.6l-1.4 7.4c-1.4 1-3 1.4-5 1.4s-3.6-.4-5-1.4z"
        fill={W}
      />
      {cutLine(cut, "M21 38.4h6", 0.9)}
    </g>
  );
};

/** A clenched fist raised on its forearm, the thumb across the fingers. */
const fist: Draw = (cut) => (
  <g>
    <path d="M17 29.6h14.6l-1.4 14.8H18.4z" fill={W} />
    {cutLine(cut, "M17.6 35.4h13.4", 1.2)}
    <path
      d="M12.6 12.4c0-2.4 1.6-4 3.6-4 .8-1.8 2.4-2.8 4.2-2.6 1-1.4 2.6-2 4.4-1.6 1.2-1.2 2.8-1.6 4.4-1.2 2.4.6 3.8 2.6 3.8 5v15.4c0 4-2.6 7.6-6.6 7.6h-8c-3.4 0-5.8-2.6-5.8-6z"
      fill={W}
    />
    {cutLine(
      cut,
      "M16.2 8.4v9.4M20.4 5.8v11.6M24.8 4.2v13.4M29.2 3.6v13.6M12.8 15.6c5.4 1.6 11.4 2 19.6.4",
      1.1,
    )}
    <path
      d="M12.8 19.6c3.4-1.2 7.6-1.6 12-1.2 2.2.2 3.4 1.6 3 3.4-.4 1.6-1.8 2.4-3.6 2.4h-7.4"
      fill="none"
      stroke={cut}
      strokeWidth="1.2"
      strokeLinecap="round"
    />
  </g>
);

/** An open hand appaumé, couped at the wrist: the fingers together, the thumb spread. */
const openHand: Draw = (cut) => (
  <g>
    {[
      [16.6, 12.4, -6],
      [21.2, 7.4, -2],
      [25.8, 6.6, 2],
      [30.4, 10.4, 6],
    ].map(([x, y, a]) => (
      <path
        key={x}
        d={taper([
          [x + a * 0.6, 26, 4.8],
          [x + a * 0.3, (y + 26) / 2, 4.6],
          [x, y, 4.2],
        ])}
        fill={W}
      />
    ))}
    <path
      d={taper([
        [17, 31, 5.4],
        [11.6, 25.6, 4.6],
        [8.6, 19.6, 4],
      ])}
      fill={W}
    />
    <path
      d="M14.6 23h19.6l-.6 11.6c-.4 4.6-3.6 7.4-8.4 7.4h-1.4c-4.8 0-8.4-3-9.2-7.4z"
      fill={W}
    />
    <path d="M17.2 41.6h13.6v3.4H17.2z" fill={W} />
    {cutLine(cut, "M18.8 13.4v10M23.6 9v13.6M28.2 9.6v13", 1)}
    {cutLine(cut, "M19 33c2.4-3 5.6-4.6 9.4-5", 1)}
  </g>
);

/** An escallop: the ribbed fan of a scallop shell with its two ears at the hinge. */
const shell: Draw = (cut) => {
  const angles = Array.from({ length: 9 }, (_, k) => 198 + k * 18);
  const rim = angles.map((a) => polar(a, 19, 24, 31));
  const bulges = angles.slice(1).map((a) => polar(a - 9, 21.4, 24, 31));
  const d = `M24 36L${pt(rim[0])}${bulges.map((b, i) => `Q${pt(b)} ${pt(rim[i + 1])}`).join("")}Z`;
  return (
    <g>
      <path d={d} fill={W} />
      <path d="M15.6 34.6h16.8l2.4 4.2-3 4.6H16.2l-3-4.6z" fill={W} />
      {angles.slice(1, -1).map((a) => {
        const [x, y] = polar(a, 17.4, 24, 31);
        return (
          <path
            key={a}
            d={`M24 34L${pt([x, y])}`}
            stroke={cut}
            strokeWidth="1.4"
            strokeLinecap="round"
          />
        );
      })}
      {cutLine(cut, "M16.6 36h14.8M20 36v7M28 36v7", 1)}
    </g>
  );
};

/** A millstone, its furrows dressed round the eye, the millrind cut through the middle. */
const millstone: Draw = (cut) => (
  <g>
    <circle cx="24" cy="24" r="19.4" fill={W} />
    {Array.from({ length: 10 }, (_, k) => {
      const [x0, y0] = polar(k * 36, 9.6);
      const [x1, y1] = polar(k * 36 + 26, 17.4);
      return (
        <path
          key={k}
          d={`M${pt([x0, y0])}L${pt([x1, y1])}`}
          stroke={cut}
          strokeWidth="1.4"
          strokeLinecap="round"
        />
      );
    })}
    <path
      d="M24 15.4c1.4 2 2 3.6 2 5.4 1.8 0 3.4.6 5.4 2-2 1.4-3.6 2-5.4 2 0 1.8-.6 3.4-2 5.4-1.4-2-2-3.6-2-5.4-1.8 0-3.4-.6-5.4-2 2-1.4 3.6-2 5.4-2 0-1.8.6-3.4 2-5.4z"
      fill={cut}
    />
  </g>
);

export const HERALDIC: Record<string, Draw> = {
  lion_rampant: lionRampant,
  lion: lionRampant,
  lion_passant: (cut) => passant(cut, "lion"),
  tiger: (cut) => passant(cut, "tiger"),
  leopard: (cut) => passant(cut, "leopard"),
  eagle_displayed: eagleDisplayed,
  eagle: eagleDisplayed,
  double_eagle: doubleEagle,
  griffin,
  dragon,
  bear_rampant: bearRampant,
  stag_trippant: stag,
  stag,
  reindeer,
  ibex,
  horse_rampant: horseRampant,
  horse: horseRampant,
  fish_naiant: fishNaiant,
  fish: fishNaiant,
  salmon,
  whale,
  seal_animal: sealAnimal,
  wolf,
  boar,
  bull_head: bullHead,
  ram_head: ramHead,
  elephant,
  raven,
  falcon,
  crane,
  heron,
  pelican,
  cockerel,
  swan,
  owl,
  dove,
  bee,
  hornbill,
  dolphin,
  wheat,
  wheat_ears: wheatEars,
  wheat_sheaf: wheatSheaf,
  rice_sheaf: riceSheaf,
  palm_tree: palmTree,
  pine,
  fir,
  oak,
  lotus,
  cotton,
  coffee_branch: coffeeBranch,
  grapes,
  vine,
  star_leaf: starLeaf,
  clover,
  trefoil,
  rose,
  lily,
  tulip,
  sunflower,
  rosette,
  leaf,
  olive_branch: oliveBranch,
  laurel,
  laurel_wreath: laurelWreath,
  oak_wreath: oakWreath,
  tree_of_life: treeOfLife,
  crown,
  royal_crown: royalCrown,
  mural_crown: muralCrown,
  star_crown: starCrown,
  mitre,
  crozier,
  chalice,
  key,
  keys_crossed: keysCrossed,
  sword: swordInPlace,
  crossed_swords: crossedSwords,
  sword_and_key: swordAndKey,
  mace,
  trident,
  spear_shield: spearShield,
  bow_arrow: bowArrow,
  hammers_crossed: hammersCrossed,
  pick_and_shovel: pickAndShovel,
  oar_crossed: oarCrossed,
  quill_crossed: quillCrossed,
  cog,
  wheel,
  anchor,
  anchor_rope: anchorRope,
  scales,
  book,
  book_open: book,
  book_closed: bookClosed,
  torch,
  bell,
  rod_bundle: rodBundle,
  shield_plain: shieldPlain,
  plough,
  anvil,
  castle,
  tower,
  gate,
  bridge,
  lighthouse,
  ship,
  ship_galley: shipGalley,
  longship,
  caravel,
  steamship,
  sun_in_splendour: sunInSplendour,
  sun_rising: sunRising,
  moon_crescent_star: moonCrescentStar,
  crescent_star: crescentStar,
  star6,
  star7,
  star_cluster: starCluster,
  mountain,
  wavy_water: wavyWater,
  cross: latinCross,
  latin_cross: latinCross,
  greek_cross_charge: greekCross,
  orthodox_cross: orthodoxCross,
  sacred_flame: sacredFlame,
  fire_altar: fireAltar,
  roundel_ring: roundelRing,
  antlers,
  fist,
  open_hand: openHand,
  shell,
  millstone,
  // Ilmara (chargesIlmara.tsx): the Union's oars, three national devices and three charges its towns needed
  union_oars: ILMARA_CHARGES.union_oars,
  union_oars_ground: ILMARA_CHARGES.union_oars_ground,
  pearl_crown: ILMARA_CHARGES.pearl_crown,
  falcon_displayed: ILMARA_CHARGES.falcon_displayed,
  oath_hand: ILMARA_CHARGES.oath_hand,
  rocket: ILMARA_CHARGES.rocket,
  windmill: ILMARA_CHARGES.windmill,
  geyser: ILMARA_CHARGES.geyser,
};
