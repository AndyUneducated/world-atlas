import type { ReactNode } from "react";
import { t } from "../lib/i18n";
import type { AtlasData, CardOf, Lang, Localized } from "../lib/types";
import { careerOf, formatDate, formatQuantity, formatSpan, formatWhen, isA, parentOf, personSeats, stateOf, yearOf } from "../lib/read";
import { EntityLink, Groups, Rows, Section, type GroupDef } from "./CardParts";
import { NOW } from "../lib/people";
import { LinkedText } from "./LinkedText";
import { HonourLine } from "./Order";

/** A person's card (M205), the same parts in the same order for everyone, the life first as every card's overview
 * is (M287); a part they have nothing for is left out. */
export function PersonSections({ data, entity, lang }: { data: AtlasData; entity: CardOf<"person">; lang: Lang }) {
  const f = entity.person;
  const linked = (x?: Localized) => (x ? <LinkedText text={x[lang]} data={data} lang={lang} self={entity.id} /> : null);
  // M318: the career is read through its one reader (what each line is, which lines are labelled, which run beside)
  const career = careerOf(entity, lang);
  const place = (id?: string) => {
    const e = id ? data.entities[id] : undefined;
    if (!e) return null;
    const parent = parentOf(data, e);
    const up = parent && !isA(parent, "division", "country") ? parent.id : "";
    // 上奥斯塔瓦省科洛夫纳 · Kolovna, Upper Ostava
    const text = !up ? `[[${e.id}]]` : lang === "zh" ? `[[${up}]][[${e.id}]]` : `[[${e.id}]], [[${up}]]`;
    return <LinkedText text={text} data={data} lang={lang} />;
  };
  const born = f.born;
  const died = f.died;
  const age = born ? (died ? yearOf(died.date) : NOW) - yearOf(born.date) : null;
  // M247: the bodies their roles are in (a force, a party, an organisation, a city), other than the state itself
  const serves = personSeats(entity).filter((id) => id !== stateOf(data, entity)?.id && !!data.entities[id]);
  const basic: [string, ReactNode][] = [
    ...(born ? [[t("personBorn", lang), <>{formatDate(born.date, lang)}{born.place ? (lang === "zh" ? "，" : ", ") : ""}{place(born.place)}</>] as [string, ReactNode]] : []),
    ...(died
      ? [[t("personDied", lang), <>{formatDate(died.date, lang)}{died.place ? (lang === "zh" ? "，" : ", ") : ""}{place(died.place)}{age !== null ? ` (${age})` : ""}</>] as [string, ReactNode]]
      : age !== null
        ? [[t("personAge", lang), formatQuantity(age, "years", lang)] as [string, ReactNode]]
        : []),
    ...(died?.burial ? [[t("personBurial", lang), linked(died.burial)] as [string, ReactNode]] : []),
    ...(f.sex ? [[t("personSex", lang), t(f.sex === "f" ? "personFemale" : "personMale", lang)] as [string, ReactNode]] : []),
    ...(f.ethnicity ? [[t("personEthnicity", lang), linked(f.ethnicity)] as [string, ReactNode]] : []),
    ...(f.language ? [[t("personLanguage", lang), linked(f.language)] as [string, ReactNode]] : []),
    ...(f.religion ? [[t("personReligion", lang), linked(f.religion)] as [string, ReactNode]] : []),
    ...(f.rank ? [[t("personRank", lang), linked(f.rank)] as [string, ReactNode]] : []),
    ...(f.clergy ? [[t("personClergy", lang), linked(f.clergy)] as [string, ReactNode]] : []),
    ...(serves.length
      ? [[t("personServes", lang), <span className="flex flex-wrap gap-x-2.5 gap-y-0.5">{serves.map((id) => <EntityLink key={id} data={data} id={id} lang={lang} />)}</span>] as [string, ReactNode]]
      : []),
  ];
  const party: [string, ReactNode][] = [
    ...(f.party ? [[t("personParty", lang), linked(f.party)] as [string, ReactNode]] : []),
    ...(f.faction ? [[t("personFaction", lang), linked(f.faction)] as [string, ReactNode]] : []),
  ];
  const groups: GroupDef[] = [
    {
      key: "life",
      title: t("about", lang),
      show: !!(entity.notes),
      body: (
        <>
          {entity.notes && (
            <Section title={t("about", lang)}>
              <div className="space-y-2 text-[13.5px] leading-relaxed text-ink">
                {entity.notes[lang].split("\n").filter(Boolean).map((para, i) => (
                  <p key={i}>
                    <LinkedText text={para} data={data} lang={lang} self={entity.id} />
                  </p>
                ))}
              </div>
            </Section>
          )}
        </>
      ),
    },
    {
      key: "basic",
      title: t("personBasic", lang),
      show: !!(basic.length > 0),
      body: (
        <>
          {basic.length > 0 && (
            <Section title={t("personBasic", lang)}>
              <Rows rows={basic} ddClassName="text-ink" />
            </Section>
          )}
        </>
      ),
    },
    {
      key: "posts",
      title: t(f.posts?.some((p) => !p.until) ? "personPosts" : "personPastPosts", lang),
      show: !!(f.posts?.length),
      body: (
        <>
          {/* M311: the posts they hold, then the ones they held (a former holder's card has only those) */}
          {([["personPosts", false], ["personPastPosts", true]] as const).map(([title, closed]) => {
            const posts = (f.posts ?? []).filter((p) => !!p.until === closed);
            return posts.length ? (
              <Section key={title} title={t(title, lang)}>
                <ul className="space-y-1 text-[13px]">
                  {posts.map((p, i) => (
                    <li key={i} className="flex items-baseline justify-between gap-3">
                      <span className="font-medium text-ink">{linked(p)}</span>
                      <span className="shrink-0 text-[12px] text-muted tabular-nums">
                        {formatSpan(p.since, p.until, lang, "figures")}
                      </span>
                    </li>
                  ))}
                </ul>
              </Section>
            ) : null;
          })}
        </>
      ),
    },
    {
      key: "career",
      title: t("personCareer", lang),
      show: career.length > 0,
      body: (
        <>
          {career.length ? (
            <Section title={t("personCareer", lang)}>
              <ol className="space-y-1 text-[13px] leading-snug">
                {career.map((c, i) => (
                  <li key={i} className="flex gap-3">
                    <span className="w-[6.5em] shrink-0 text-accent tabular-nums">{formatWhen(c.when, lang)}</span>
                    {/* a post held beside the main one is set in the muted colour; a break, a dismissal and the like carry their kind as a small label */}
                    <span className={c.beside ? "min-w-0 text-muted" : "min-w-0 text-ink"}>
                      {c.tag ? <span className="mr-1.5 rounded-md border border-line px-1.5 py-px align-[1px] text-[10.5px] font-medium text-muted">{c.tag}</span> : null}
                      <LinkedText text={c.text} data={data} lang={lang} self={entity.id} />
                    </span>
                  </li>
                ))}
              </ol>
            </Section>
          ) : null}
        </>
      ),
    },
    {
      key: "party",
      title: t("personPartyFaction", lang),
      show: !!(party.length > 0),
      body: (
        <>
          {party.length > 0 && (
            <Section title={t("personPartyFaction", lang)}>
              <Rows rows={party} ddClassName="text-ink" />
            </Section>
          )}
        </>
      ),
    },
    {
      key: "honours",
      title: t("personHonours", lang),
      show: !!(f.honours?.length),
      body: (
        <>
          {f.honours?.length ? (
            <Section title={t("personHonours", lang)}>
              <ul className="space-y-0.5 text-[13px] text-ink">
                {f.honours.map((h, i) => (
                  <HonourLine key={i} data={data} line={h} lang={lang} self={entity.id} />
                ))}
              </ul>
            </Section>
          ) : null}
        </>
      ),
    },
  ];
  return <Groups groups={groups} />;
}
