import { useState, type ReactNode } from "react";
import { BASE_URL } from "../lib/data";
import { displayName, shortName, t } from "../lib/i18n";
import type { AtlasData, Entity, Lang } from "../lib/types";
import { useAtlas } from "../store";
import { EntityLink, Section } from "./CardParts";
import { Lightbox } from "./Lightbox";
import { LINK } from "./LinkedText";
import { PersonName } from "./Person";
import { formatNumber, logoOf, ownState } from "../lib/read";
import { EntityMark, LOGO_PLATE } from "./EntityMark";

/** Companies (M300): a company's own facts and lists on its card, and the ways into it from the cards it touches,
 * a state's or city's (its companies), a factory's, a bank's or a railway's (the company it belongs to). */

/** A company's whole logo on its card, on a pale plate; a click opens it large, as a flag opens. */
export function CompanyLogoPlate({ entity, lang }: { entity: Entity; lang: Lang }) {
  const [open, setOpen] = useState(false);
  const src = `${BASE_URL}${logoOf(entity)}`;
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} aria-label={`${displayName(entity, lang)} · ${t("enlarge", lang)}`}
        className="grid w-full cursor-zoom-in place-items-center rounded-2xl px-6 py-5 shadow-sm transition-transform hover:scale-[1.01]" style={{ background: LOGO_PLATE }}>
        <img src={src} alt={displayName(entity, lang)} className="max-h-[84px] w-auto max-w-full" draggable={false} />
      </button>
      <Lightbox open={open} onClose={() => setOpen(false)} caption={displayName(entity, lang)}>
        <div className="grid place-items-center rounded-3xl p-10 drop-shadow-[0_12px_40px_rgba(0,0,0,0.45)]" style={{ background: LOGO_PLATE, width: Math.min(window.innerWidth - 48, 760) }}>
          <img src={src} alt="" className="max-h-[46vh] w-full object-contain" draggable={false} />
        </div>
      </Lightbox>
    </>
  );
}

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
        <EntityMark entity={k} size="inline" />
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
    return shortName(ownState(data, e), lang);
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
