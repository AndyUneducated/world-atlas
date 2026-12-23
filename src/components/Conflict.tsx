import clsx from "clsx";
import type { ReactNode } from "react";
import { BASE_URL } from "../lib/data";
import { displayName, t } from "../lib/i18n";
import type { AtlasData, Entity, Lang, Localized, WarStatus } from "../lib/types";
import { useAtlas } from "../store";
import { EntityLink, Groups, InsigniaIcon, Paragraphs, Rows, Section, Sub, ZoomImage, type GroupDef } from "./CardParts";
import { Emblem, hasEmblem } from "./Emblem";

const WAR_STATUS: Record<WarStatus, { key: "warStatusActive" | "warStatusCeasefire" | "warStatusFrozen" | "warStatusDispute" | "warStatusEnded"; className: string }> = {
  active: { key: "warStatusActive", className: "bg-rose-500/15 text-rose-500" },
  ceasefire: { key: "warStatusCeasefire", className: "bg-amber-500/15 text-amber-600" },
  frozen: { key: "warStatusFrozen", className: "bg-sky-500/15 text-sky-600" },
  dispute: { key: "warStatusDispute", className: "bg-violet-500/15 text-violet-600" },
  ended: { key: "warStatusEnded", className: "bg-hover text-muted" },
};

/** How a war stands, as a small coloured tag: on a conflict's card and in a state's list of wars. */
export function WarStatusTag({ status, lang }: { status: WarStatus; lang: Lang }) {
  const s = WAR_STATUS[status];
  return <span className={clsx("shrink-0 rounded-lg px-1.5 py-px text-[10.5px] leading-tight font-semibold", s.className)}>{t(s.key, lang)}</span>;
}

function years(start: string, end: string | undefined, lang: Lang): string {
  const y = (v: string) => {
    const [yy, mm] = v.split(".");
    if (!mm) return lang === "zh" ? `${yy} 年` : yy;
    return lang === "zh" ? `${yy} 年 ${Number(mm)} 月` : `${new Date(2000, Number(mm) - 1).toLocaleString("en", { month: "long" })} ${yy}`;
  };
  if (!end) return t("conflictSince", lang).replace("{y}", lang === "zh" ? start.split(".")[0] : y(start));
  return `${y(start)} – ${y(end)}`;
}

/** The painting of a conflict (M269), 4:3, opening large. */
export function ConflictImage({ entity }: { entity: Entity }) {
  const lang = useAtlas((s) => s.lang);
  if (!entity.image) return null;
  const w = Math.min(1024, window.innerWidth - 48, (window.innerHeight - 120) * (4 / 3));
  return (
    <ZoomImage
      src={`${BASE_URL}${entity.image}`}
      caption={displayName(entity, lang)}
      className="group relative -mx-5 mb-1 block w-[calc(100%+2.5rem)] cursor-zoom-in overflow-hidden"
      thumb={{ lazy: true, className: "aspect-[4/3] w-full object-cover transition-transform duration-500 group-hover:scale-[1.02]" }}
      large={{ width: w, height: (w * 3) / 4 }}
    />
  );
}

function Txt({ text, lang }: { text?: Localized; lang: Lang }) {
  if (!text) return null;
  return <Paragraphs text={text[lang] ?? text.zh} className="text-[13.5px] leading-relaxed text-ink" />;
}

/** A conflict's card (M268): who fights whom, since when and where, what started it, what it cost and how it stands. */
export function ConflictSections({ data, entity, lang, accent }: { data: AtlasData; entity: Entity; lang: Lang; accent: string }) {
  const c = entity.conflict;
  if (!c) return null;
  const link = (id: string) => {
    const e = data.entities[id];
    if (!e) return null;
    // a state under its flag and short name, a force under its insignia, anything else by its full name
    const icon = e.kind === "division" && hasEmblem(e) ? <Emblem entity={e} size={16} className="shrink-0" /> : e.kind === "force" && e.image ? <InsigniaIcon entity={e} width={13} /> : undefined;
    return <EntityLink key={id} data={data} id={id} lang={lang} icon={icon} label={e.kind === "division" ? undefined : displayName(e, lang)} className="inline-flex items-center gap-1.5" />;
  };
  const list = (ids?: string[]) =>
    ids?.length ? (
      <ul className="space-y-1 text-[13px] text-ink">
        {ids.map((id) => (
          <li key={id}>{link(id)}</li>
        ))}
      </ul>
    ) : null;
  const basic: [string, ReactNode][] = [
    [t("conflictStatus", lang), <WarStatusTag status={c.status} lang={lang} />],
    [t("conflictYears", lang), years(c.start, c.end, lang)],
  ];
  if (c.places?.length)
    basic.push([
      t("conflictPlaces", lang),
      <span className="flex flex-wrap gap-x-3 gap-y-1">{c.places.map((id) => link(id))}</span>,
    ]);
  const groups: GroupDef[] = [
    {
      key: "about",
      title: t("conflictGroupAbout", lang),
      body: (
        <>
          <Section title={t("conflictGroupAbout", lang)}>
            <Rows rows={basic} ddClassName="text-ink" />
          </Section>
          {entity.notes && (
            <Section title={t("conflictOverview", lang)}>
              <Txt text={entity.notes} lang={lang} />
            </Section>
          )}
        </>
      ),
    },
    {
      key: "sides",
      title: t("conflictGroupSides", lang),
      show: c.sides.length > 0,
      body: (
        <Section title={t("conflictSides", lang)}>
          <div className="space-y-3">
            {c.sides.map((s, i) => (
              <div key={i} className="rounded-xl border border-line px-3 py-2.5">
                <div className="text-[13.5px] font-medium text-ink">{s.names[lang]}</div>
                {s.role && <p className="mt-0.5 text-[12px] text-muted">{s.role[lang]}</p>}
                {!!s.states?.length && (
                  <Sub label={t("conflictStates", lang)}>
                    <span className="flex flex-wrap gap-x-3 gap-y-1 text-[13px]">{s.states.map((id) => link(id))}</span>
                  </Sub>
                )}
                {!!s.forces?.length && <Sub label={t("conflictForces", lang)}>{list(s.forces)}</Sub>}
                {!!s.commanders?.length && <Sub label={t("conflictCommanders", lang)}>{list(s.commanders)}</Sub>}
              </div>
            ))}
          </div>
        </Section>
      ),
    },
    {
      key: "story",
      title: t("conflictGroupStory", lang),
      body: (
        <>
          <Section title={t("conflictCause", lang)}>
            <Txt text={c.cause} lang={lang} />
          </Section>
          <Section title={t("conflictResult", lang)}>
            <Txt text={c.result} lang={lang} />
          </Section>
          {c.terms && (
            <Section title={t("conflictTerms", lang)}>
              <Txt text={c.terms} lang={lang} />
            </Section>
          )}
          <Section title={t("conflictCost", lang)}>
            <Sub label={t("conflictCasualties", lang)}>
              <Txt text={c.casualties} lang={lang} />
            </Sub>
            {c.refugees && (
              <Sub label={t("conflictRefugees", lang)}>
                <Txt text={c.refugees} lang={lang} />
              </Sub>
            )}
          </Section>
        </>
      ),
    },
  ];
  return <Groups groups={groups} accent={accent} />;
}

/** The ids a conflict lights up on the map: its states and its forces' defence zones. */
export function conflictFocusIds(entity: Entity): string[] {
  const c = entity.conflict;
  if (!c) return [];
  return [...new Set([...(c.places ?? []), ...c.sides.flatMap((s) => [...(s.states ?? []), ...(s.forces ?? [])])])];
}
