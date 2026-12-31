import { useId } from "react";
import { cityFlag } from "../lib/cityFlags";
import { FLAGS } from "../lib/flags";
import { isFlagDesign, NATION_FLAGS, type NationFlag } from "../lib/nationFlags";
import { flagOf, namesOf, parentOf } from "../lib/read";
import type { Entity } from "../lib/types";
import { useAtlas } from "../store";

/** The drawing of a flag. Every flag's art (the nations', the cities', the charges) comes in with this module, which
 * Emblem.tsx loads apart from the app's first script. */

type Props = { size: number; className?: string };

function useSvgId() {
  return useId().replace(/[^a-zA-Z0-9]/g, "");
}

/** A territory's or city's flag, `size` wide and two-thirds as tall, with a light cloth shading. */
export default function FlagArt({ entity, size, className }: Props & { entity: Entity }) {
  const id = useSvgId();
  const territoryFlag = useAtlas((s) => {
    const parent = s.data && parentOf(s.data, entity);
    const above = parent && flagOf(parent);
    return typeof above === "string" ? above : undefined;
  });
  const flag = flagOf(entity);
  if (flag === undefined) throw new Error(`${entity.id}: has no flag to draw`);
  // a design drawn one by one (a state's in its own proportions, a territory's on the 60×40 box), or a layout with its
  // tinctures: each name is one the cards' definition lists, and the tables of drawings are typed by those lists (M313)
  if (typeof flag === "string" && isFlagDesign(flag)) return <NationFlagSvg flag={NATION_FLAGS[flag]} id={id} size={size} className={className} />;
  const art = typeof flag === "string" ? FLAGS[flag](id) : cityFlag(flag, id, namesOf(entity), territoryFlag);
  return (
    <svg viewBox="-1 -1 62 42" width={size} height={(size * 2) / 3} className={className} role="img" aria-hidden>
      <defs>
        <clipPath id={`${id}-flag`}>
          <rect width="60" height="40" rx="2.2" />
        </clipPath>
        <linearGradient id={`${id}-cloth`} x1="0" y1="0" x2="1" y2="0.35">
          <stop offset="0" stopColor="#fff" stopOpacity="0.16" />
          <stop offset="0.4" stopColor="#fff" stopOpacity="0" />
          <stop offset="0.7" stopColor="#000" stopOpacity="0.08" />
          <stop offset="1" stopColor="#fff" stopOpacity="0.06" />
        </linearGradient>
      </defs>
      <g clipPath={`url(#${id}-flag)`}>
        {art}
        <rect width="60" height="40" fill={`url(#${id}-cloth)`} />
      </g>
      <rect width="60" height="40" rx="2.2" fill="none" stroke="#000" strokeOpacity="0.22" strokeWidth="0.8" />
    </svg>
  );
}

/** A nation flag in its own proportions and outline, fitted into the `size` × two-thirds box. */
function NationFlagSvg({ flag, id, size, className }: Props & { flag: NationFlag; id: string }) {
  const { w, h } = flag;
  const scale = Math.min(size / w, (size * 2) / 3 / h);
  const outline = flag.shape ?? `M0 0H${w}V${h}H0Z`;
  return (
    <svg viewBox={`-1 -1 ${w + 2} ${h + 2}`} width={(w + 2) * scale} height={(h + 2) * scale} className={className} role="img" aria-hidden>
      <defs>
        <clipPath id={`${id}-flag`}>{flag.shape ? <path d={flag.shape} /> : <rect width={w} height={h} rx="2.2" />}</clipPath>
        <linearGradient id={`${id}-cloth`} x1="0" y1="0" x2="1" y2="0.35">
          <stop offset="0" stopColor="#fff" stopOpacity="0.16" />
          <stop offset="0.4" stopColor="#fff" stopOpacity="0" />
          <stop offset="0.7" stopColor="#000" stopOpacity="0.08" />
          <stop offset="1" stopColor="#fff" stopOpacity="0.06" />
        </linearGradient>
      </defs>
      <g clipPath={`url(#${id}-flag)`}>
        {flag.draw(id)}
        <rect width={w} height={h} fill={`url(#${id}-cloth)`} />
      </g>
      {flag.shape ? (
        <path d={outline} fill="none" stroke="#000" strokeOpacity="0.22" strokeWidth="0.8" strokeLinejoin="round" />
      ) : (
        <rect width={w} height={h} rx="2.2" fill="none" stroke="#000" strokeOpacity="0.22" strokeWidth="0.8" />
      )}
    </svg>
  );
}
