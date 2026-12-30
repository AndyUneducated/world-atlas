/** Marks drawn for licence plates alone (M274): a territory's sign simplified from its flag so that it reads at the
 * size of a plate, on a 32×32 box. A style in world/registry/plates.yaml names one as `emblem: {mark: …}`. */
import type { ReactNode } from "react";
import type { PlateMark } from "./types";
import { OAR_DISC, oarBlades } from "./chargesIlmara";

const GOLD = "#F2C230";

export const PLATE_MARKS: Record<PlateMark, ReactNode> = {
  longship: (
    <>
      <path d="M3 20c4 5 22 5 26 0l1-5-3 3H6l-3-4z" fill={GOLD} />
      <path d="M27 18c1-4 3-5 3-8-2 1-3 3-3 5zM15.2 5h1.6v13h-1.6zM8 7h16v8H8z" fill={GOLD} />
      <path d="M11 7v8M14.2 7v8M17.8 7v8M21 7v8" stroke="#8f1a29" strokeWidth="1.3" />
      <g fill="#8f1a29">
        <circle cx="9" cy="19.5" r="1.3" />
        <circle cx="13.5" cy="19.8" r="1.3" />
        <circle cx="18.5" cy="19.8" r="1.3" />
        <circle cx="23" cy="19.5" r="1.3" />
      </g>
      <path d="M3 27q3-2 6 0t6 0 6 0 6 0" stroke="#fff" strokeWidth="1.5" fill="none" />
    </>
  ),
  nordic_star: (
    <>
      <path d="M0 13h32v6H0zM9 0h6v32H9z" fill="#fff" />
      <path d="M12 6l2 5.2 5.2-2.2-2.2 5.2L22 16l-5 1.8 2.2 5.2-5.2-2.2-2 5.2-2-5.2-5.2 2.2L7 17.8 2 16l5-1.8L4.8 9l5.2 2.2z" fill={GOLD} />
    </>
  ),
  rising_sun: (
    <>
      <path d="M6 23a10 10 0 0 1 20 0z" fill={GOLD} />
      <path d="M16 4v5M7.5 7l2.6 4.2M24.5 7l-2.6 4.2M2.5 13.5l4.4 2.4M29.5 13.5l-4.4 2.4" stroke={GOLD} strokeWidth="2" strokeLinecap="round" />
      <path d="M2 25.5h28v3H2z" fill={GOLD} />
    </>
  ),
  /** The Ilmaran Union: the four white oars and the gold disc of its flag, for the blue band of every plate on the island. */
  ilmara_oars: (
    <>
      {oarBlades(16, 16, 0.9, "#fff")}
      <circle cx="16" cy="16" r={OAR_DISC * 0.9} fill="#F2B705" />
    </>
  ),
  polar_cairn: (
    <>
      <path d="M2 22C8 8 20 6 30 9c-9 0-18 4-24 15z" fill="#4fe0a8" />
      <path d="M9 3l1.6 5.4L16 10l-5.4 1.6L9 17l-1.6-5.4L2 10l5.4-1.6z" fill="#fff" />
      <g fill="#e0483c">
        <rect x="19" y="24" width="10" height="3.4" rx="1" />
        <rect x="20.5" y="20" width="7" height="3.2" rx="1" />
        <rect x="19.5" y="16.4" width="9" height="2.8" rx="1" />
        <rect x="22" y="12.6" width="4" height="3" rx="1" />
      </g>
    </>
  ),
};
