import { useState, type ReactNode } from "react";
import { BASE_URL } from "../lib/data";
import { displayName, formatNumber, shortName, t } from "../lib/i18n";
import type { AtlasData, Entity, Lang } from "../lib/types";
import { useAtlas } from "../store";
import { EntityLink, Section } from "./CardParts";
import { Lightbox } from "./Lightbox";
import { LINK } from "./LinkedText";
import { PersonName } from "./Person";

/** Companies (M300): a company's own facts and lists on its card, and the ways into it from the cards it touches,
 * a state's or city's (its companies), a factory's, a bank's or a railway's (the company it belongs to). */

const SHAPES = ["square", "circle", "hex", "shield"] as const;
/** Up to three letters for a company's mark: the capitals of its short English name, or its first letters. */
function monogram(e: Entity) {
  const name = (e.short_names?.en ?? e.names.en ?? "").replace(/[^\p{L}\p{N} &-]/gu, "");
  const words = name.split(/[\s&-]+/).filter((w) => w && !/^(of|the|and|de|van|der|den)$/i.test(w));
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return words.slice(0, 3).map((w) => w[0]).join("").toUpperCase();
}
const hash = (s: string) => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);

/** A company's mark where no logo has been drawn for it: its colour and its initials, in one of four outlines. */
function Monogram({ entity, size, className }: { entity: Entity; size: number; className?: string }) {
  const color = entity.color ?? "#334155";
  // white letters on a dark colour, dark ones on a light colour (relative luminance, sRGB)
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  const ink = 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.3 ? "#111827" : "#fff";
  const text = monogram(entity);
  const shape = SHAPES[hash(entity.id) % SHAPES.length];
  const outline =
    shape === "circle" ? <circle cx="20" cy="20" r="19" fill={color} /> :
    shape === "hex" ? <path d="M20 1 36.5 10.5v19L20 39 3.5 29.5v-19Z" fill={color} /> :
    shape === "shield" ? <path d="M3 3h34v19c0 9-7.5 14.5-17 17C10.5 36.5 3 31 3 22Z" fill={color} /> :
    <rect x="1" y="1" width="38" height="38" rx="8" fill={color} />;
  return (
    <svg viewBox="0 0 40 40" width={size} height={size} className={className} role="img" aria-hidden>
      {outline}
      <text x="20" y={shape === "shield" ? 19.5 : 20.5} textAnchor="middle" dominantBaseline="central" fill={ink} fontWeight="700"
        fontSize={text.length > 2 ? 13 : text.length > 1 ? 16 : 20} letterSpacing={text.length > 1 ? 0.3 : 0} style={{ fontFamily: "Inter Variable, system-ui, sans-serif" }}>
        {text}
      </text>
    </svg>
  );
}

/** The pale ground every logo stands on, in the light theme and the dark alike: a logo is drawn for paper. */
const PLATE = "#fbfaf7";

/** A company's mark for small places (lists, the card's head): its logo's mark on a pale tile, `size` px square. */
export function CompanyLogo({ entity, size, className }: { entity: Entity; size: number; className?: string }) {
  if (!entity.logo_mark) return <Monogram entity={entity} size={size} className={className} />;
  return (
    <span className={`inline-grid place-items-center ${className ?? ""}`} style={{ width: size, height: size, background: PLATE, borderRadius: size * 0.22 }}>
      <img src={`${BASE_URL}${entity.logo_mark}`} alt="" width={size * 0.76} height={size * 0.76} loading="lazy" draggable={false} />
    </span>
  );
}

/** A company's whole logo on its card, on a pale plate; a click opens it large, as a flag opens. */
export function CompanyLogoPlate({ entity, lang }: { entity: Entity; lang: Lang }) {
  const [open, setOpen] = useState(false);
  if (!entity.logo) return null;
  const src = `${BASE_URL}${entity.logo}`;
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} aria-label={`${displayName(entity, lang)} · ${t("enlarge", lang)}`}
        className="grid w-full cursor-zoom-in place-items-center rounded-2xl px-6 py-5 shadow-sm transition-transform hover:scale-[1.01]" style={{ background: PLATE }}>
        <img src={src} alt={displayName(entity, lang)} className="max-h-[84px] w-auto max-w-full" draggable={false} />
      </button>
      <Lightbox open={open} onClose={() => setOpen(false)} caption={displayName(entity, lang)}>
        <div className="grid place-items-center rounded-3xl p-10 drop-shadow-[0_12px_40px_rgba(0,0,0,0.45)]" style={{ background: PLATE, width: Math.min(window.innerWidth - 48, 760) }}>
          <img src={src} alt="" className="max-h-[46vh] w-full object-contain" draggable={false} />
        </div>
      </Lightbox>
    </>
  );
}

export const isCompany = (e?: Entity) => e?.kind === "organization" && e.subtype === "company";

/** The rows a company adds to an organisation's basic facts. */
export function companyRows(data: AtlasData, entity: Entity, lang: Lang): [string, ReactNode][] {
  const c = entity.company;
  if (!c) return [];
  const link = (id: string) => <EntityLink key={id} data={data} id={id} lang={lang} />;
  return [
    ...(c.chief && !entity.head ? [[c.chief.title[lang], <PersonName name={c.chief.holder} lang={lang} />] as [string, ReactNode]] : []),
    [t("companySector", lang), c.sector[lang]],
    [t("companyForm", lang), c.form[lang]],
    ...(c.owner ? [[t("companyOwner", lang), c.owner[lang]] as [string, ReactNode]] : []),
    [t("companyEmployees", lang), formatNumber(c.employees, lang, 0)],
    ...(c.parent && data.entities[c.parent] ? [[t("companyParent", lang), link(c.parent)] as [string, ReactNode]] : []),
    ...(c.hq_city && data.entities[c.hq_city] ? [[t("companyHqCity", lang), link(c.hq_city)] as [string, ReactNode]] : []),
    ...(c.products ? [[t("companyProducts", lang), c.products[lang]] as [string, ReactNode]] : []),
  ];
}

function CompanyRow({ data, id, lang, right }: { data: AtlasData; id: string; lang: Lang; right?: (e: Entity) => string | undefined }) {
  const select = useAtlas((s) => s.select);
  const k = data.entities[id];
  if (!k) return null;
  return (
    <li className="flex items-center justify-between gap-3">
      <button onClick={() => select(k.id)} className={`flex min-w-0 items-center gap-2 text-left ${LINK}`}>
        {isCompany(k) && <CompanyLogo entity={k} size={16} className="shrink-0" />}
        <span className="min-w-0">{displayName(k, lang)}</span>
      </button>
      {right?.(k) && <span className="shrink-0 text-[12px] text-faint">{right(k)}</span>}
    </li>
  );
}

function IdList({ data, ids, title, lang, right }: { data: AtlasData; ids?: string[]; title: string; lang: Lang; right?: (e: Entity) => string | undefined }) {
  const list = (ids ?? []).filter((id) => data.entities[id]);
  if (!list.length) return null;
  return (
    <Section title={title}>
      <ul className="space-y-0.5 text-[13px] text-ink">
        {list.map((id) => <CompanyRow key={id} data={data} id={id} lang={lang} right={right} />)}
      </ul>
    </Section>
  );
}

const sector = (lang: Lang) => (e: Entity) => e.company?.sector[lang];

/** A company's subsidiaries, its sites (factories, buildings, lines) and the other states it works in. */
export function CompanyLists({ data, entity, lang }: { data: AtlasData; entity: Entity; lang: Lang }) {
  const c = entity.company;
  if (!c) return null;
  return (
    <>
      <IdList data={data} ids={c.subsidiaries} title={t("companySubsidiaries", lang)} lang={lang} right={sector(lang)} />
      <IdList data={data} ids={c.sites} title={t("companySites", lang)} lang={lang} />
      <IdList data={data} ids={c.operates_in} title={t("companyOperatesIn", lang)} lang={lang} />
    </>
  );
}

/** On a state's, territory's or city's card: its own companies, largest first, then those from elsewhere at work there. */
export function CompaniesOf({ data, entity, lang }: { data: AtlasData; entity: Entity; lang: Lang }) {
  const c = entity.companies;
  if (!c) return null;
  const from = (e: Entity) => {
    const unit = data.entities[e.company?.unit ?? ""];
    return unit ? shortName(unit, lang) : undefined;
  };
  return (
    <>
      <IdList data={data} ids={c.home} title={t("majorCompanies", lang)} lang={lang} right={sector(lang)} />
      <IdList data={data} ids={c.guest} title={t("guestCompanies", lang)} lang={lang} right={from} />
    </>
  );
}

/** On a place's or a line's card: the company it belongs to. */
export function OperatedBy({ data, entity, lang }: { data: AtlasData; entity: Entity; lang: Lang }) {
  const id = entity.operated_by;
  if (!id || !data.entities[id]) return null;
  return <IdList data={data} ids={[id]} title={t("operatedBy", lang)} lang={lang} right={sector(lang)} />;
}
