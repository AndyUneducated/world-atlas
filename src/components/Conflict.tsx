import clsx from "clsx";
import type { ReactNode } from "react";
import { BASE_URL } from "../lib/data";
import { displayName, t } from "../lib/i18n";
import { WAR_STATUS } from "../lib/schema/tables.gen";
import type { AtlasData, CardOf, Entity, Lang, Localized, WarStatus } from "../lib/types";
import { useAtlas } from "../store";
import { formatSpan, nameIn, pictureOf } from "../lib/read";
import { EntityLink, Groups, Paragraphs, Rows, Section, Sub, type GroupDef } from "./CardParts";
import { EntityMark } from "./EntityMark";
import { ZoomImage } from "./Lightbox";

/** The colours of each standing's tag; its name is the generated WAR_STATUS (schema/enums.json war_status). */
const WAR_STATUS_TONE: Record<WarStatus, string> = {
  active: "bg-rose-500/15 text-rose-500",
  ceasefire: "bg-amber-500/15 text-amber-600",
  frozen: "bg-sky-500/15 text-sky-600",
  dispute: "bg-violet-500/15 text-violet-600",
  ended: "bg-hover text-muted",
};

/** How a war stands, as a small coloured tag: on a conflict's card and in a state's list of wars. */
export function WarStatusTag({ status, lang }: { status: WarStatus; lang: Lang }) {
  return <span className={clsx("shrink-0 rounded-lg px-1.5 py-px text-[10.5px] leading-tight font-semibold", WAR_STATUS_TONE[status])}>{WAR_STATUS[status][lang]}</span>;
}

/** The painting of a conflict (M269) or of a wonder (M308), 4:3, opening large. */
export function ConflictImage({ entity }: { entity: Entity }) {
  const lang = useAtlas((s) => s.lang);
  const picture = pictureOf(entity);
  if (!picture) return null;
  const w = Math.min(1024, window.innerWidth - 48, (window.innerHeight - 120) * (4 / 3));
  return (
    <ZoomImage
      src={`${BASE_URL}${picture}`}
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
export function ConflictSections({ data, entity, lang }: { data: AtlasData; entity: CardOf<"conflict">; lang: Lang }) {
  const c = entity.conflict;
  const link = (id: string) => {
    const e = data.entities[id];
    if (!e) return null;
    // each under its mark; a state by its short name, anything else by its full name
    return <EntityLink key={id} data={data} id={id} lang={lang} icon={<EntityMark entity={e} size="inline" />} label={e.kind === "division" ? undefined : displayName(e, lang)} className="inline-flex items-center gap-1.5" />;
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
    [t("conflictStatus", lang), <WarStatusTag status={entity.subtype} lang={lang} />],
    [t("conflictYears", lang), formatSpan(c.start, c.end, lang)],
  ];
  if (c.places?.length)
    basic.push([
      t("conflictPlaces", lang),
      <span className="flex flex-wrap gap-x-3 gap-y-1">{c.places.map((id) => link(id))}</span>,
    ]);
  const groups: GroupDef[] = [
    {
      key: "about",
      title: t("about", lang),
      show: !!entity.notes,
      body: (
        <Section>
          <Txt text={entity.notes} lang={lang} />
        </Section>
      ),
    },
    {
      key: "basic",
      title: t("basicFacts", lang),
      body: (
        <Section>
          <Rows rows={basic} ddClassName="text-ink" />
        </Section>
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
                <div className="text-[13.5px] font-medium text-ink">{nameIn(s, lang)}</div>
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
  return <Groups groups={groups} />;
}

/** The ids a conflict lights up on the map: its states and its forces' defence zones. */
export function conflictFocusIds(entity: CardOf<"conflict">): string[] {
  const c = entity.conflict;
  return [...new Set([...c.places, ...c.sides.flatMap((s) => [...(s.states ?? []), ...(s.forces ?? [])])])];
}
