import type { ReactNode } from "react";
import { displayName, shortName, t } from "../lib/i18n";
import type { AtlasData, CardOf, Honour, Lang } from "../lib/types";
import { useAtlas } from "../store";
import { EntityLink, Groups, Rows, Section, type GroupDef } from "./CardParts";
import { EntityMark, RibbonBar } from "./EntityMark";
import { LinkedText } from "./LinkedText";
import { formatDate, isA, issuerOf, personPost, stateOf } from "../lib/read";

/** A person's or a force's honour (M221, M314): the ribbon, then the sentence the build wrote of the record. `title`
 * is the honour's name, the order in it a link to its card; `detail`, the brackets (how it was conferred, the times
 * and years, the note), is set smaller and muted, so that a long list of years reads as a note. Nothing is looked
 * for in the text: the two parts come apart from the build (pipeline/atlas/orders.py `written`). */
export function HonourLine({ data, line, lang, self }: { data: AtlasData; line: Honour; lang: Lang; self: string }) {
  const select = useAtlas((s) => s.select);
  const o = line.order ? data.entities[line.order] : undefined;
  return (
    <li className="flex items-baseline gap-2">
      {o ? (
        <button onClick={() => select(o.id)} className="translate-y-[1px] self-center" aria-label={displayName(o, lang)}>
          <EntityMark entity={o} size="inline" />
        </button>
      ) : (
        <span className="text-amber-500">▪</span>
      )}
      <span>
        <LinkedText text={line.title[lang]} data={data} lang={lang} self={self} />
        {line.detail && (
          <span className="text-[12px] text-muted tabular-nums">
            {lang === "en" ? " " : ""}
            <LinkedText text={line.detail[lang]} data={data} lang={lang} self={self} />
          </span>
        )}
      </span>
    </li>
  );
}

/** An order's card (M221): the same parts for every order, how it came about first as every card's overview is
 * (M287); a part it has nothing for is left out. */
export function OrderSections({ data, entity, lang }: { data: AtlasData; entity: CardOf<"order">; lang: Lang }) {
  const f = entity.order;
  const issuer = issuerOf(data, entity);
  // M229: forces hold an order too; they are listed apart from the people
  const holders = entity.holders.filter((h) => data.entities[h.id].kind !== "force");
  const units = entity.holders.filter((h) => data.entities[h.id].kind === "force");
  // people, not entries: one person may hold two grades of the same order
  const people = [...new Set(holders.map((h) => h.id))];
  const living = people.filter((id) => { const p = data.entities[id]; return isA(p, "person") && !p.person.died; }).length;
  const link = (id: string, label: string): ReactNode => <EntityLink data={data} id={id} lang={lang} label={label} />;
  const basic: [string, ReactNode][] = [];
  if (f.established) basic.push([t("orderEstablished", lang), formatDate(f.established, lang)]);
  if (f.precedence) basic.push([t("orderPrecedence", lang), lang === "zh" ? `${shortName(issuer, lang)}第 ${f.precedence} 位` : `No. ${f.precedence} in ${shortName(issuer, lang)}'s order of wear`]);
  // M246: its neighbours in its issuer's order of wear
  const ladder = Object.values(data.entities)
    .filter((o): o is CardOf<"order"> => isA(o, "order") && issuerOf(data, o) === issuer)
    .sort((a, b) => a.order.precedence - b.order.precedence);
  const at = ladder.findIndex((o) => o.id === entity.id);
  if (at > 0) basic.push([t("orderHigher", lang), link(ladder[at - 1].id, displayName(ladder[at - 1], lang))]);
  if (at >= 0 && at < ladder.length - 1) basic.push([t("orderLower", lang), link(ladder[at + 1].id, displayName(ladder[at + 1], lang))]);
  if (people.length)
    basic.push([t("orderHolderCount", lang), lang === "zh" ? `名片所载 ${people.length} 人，在世 ${living} 人` : `${people.length} on the cards, ${living} living`]);
  const grades = f.grades ?? [];
  // holders under their grade (by its key), highest first; a single-class honour in one list. After the grades,
  // those who hold a graded order without one as the order says it may be held (the build marks them `ungraded`),
  // under what the order calls that (`ungraded`: the plain medal, the form given to its own people). Last, those
  // whose grade the cards do not record: each is a known fault the build names (world/registry/debt.yaml
  // honour_without_grade, docs/debt/honours.md), and the heading says so rather than let them read as holders of
  // the lowest grade. That heading, and its two words in i18n, go when that class of debt is empty (M317).
  const byGrade: { title?: string; list: typeof holders }[] = grades.length
    ? [
        ...grades.map((g) => ({ title: g[lang], list: holders.filter((h) => h.grade === g.key) })),
        { title: f.ungraded?.[lang], list: holders.filter((h) => h.ungraded) },
        { title: t("orderGradeNotRecorded", lang), list: holders.filter((h) => h.grade === undefined && !h.ungraded) },
      ]
    : [{ list: holders }];
  const groups: GroupDef[] = [
    {
      key: "origin",
      title: t("about", lang),
      show: !!(entity.notes),
      body: (
        <>
          {entity.notes && (
            <Section title={t("about", lang)}>
              <div className="space-y-2 text-[13.5px] leading-relaxed text-ink">
                {entity.notes[lang].split("\n").filter(Boolean).map((p, i) => (
                  <p key={i}>
                    <LinkedText text={p} data={data} lang={lang} />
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
      key: "grades",
      title: t("orderGrades", lang),
      show: !!(grades.length > 0) || !!(f.awarded_for),
      body: (
        <>
          {grades.length > 0 && (
            <Section title={t("orderGrades", lang)}>
              <ol className="space-y-0.5 text-[13px] text-ink">
                {grades.map((g, i) => (
                  <li key={i} className="flex gap-2">
                    <span className="w-4 text-right text-faint tabular-nums">{i + 1}</span>
                    <span>{g[lang]}</span>
                  </li>
                ))}
              </ol>
            </Section>
          )}
          {f.awarded_for && (
            <Section title={t("orderAwardedFor", lang)}>
              <p className="text-[13.5px] leading-relaxed text-ink">{f.awarded_for[lang]}</p>
            </Section>
          )}
        </>
      ),
    },
    {
      key: "design",
      title: t("orderDesign", lang),
      show: true,
      body: (
        <>
          <Section title={t("orderDesign", lang)}>
            <div className="mb-2 flex items-center gap-2 text-[12px] text-muted">
              <RibbonBar ribbon={f.ribbon} width={64} height={18} />
              <span>{t("orderRibbon", lang)}</span>
            </div>
            <p className="text-[13.5px] leading-relaxed text-ink">{f.design[lang]}</p>
          </Section>
        </>
      ),
    },
    {
      key: "holders",
      title: t("orderHolders", lang),
      show: !!(holders.length > 0) || !!(units.length > 0),
      body: (
        <>
          {holders.length > 0 && (
            <Section title={t("orderHolders", lang)}>
              <div className="space-y-2.5">
                {byGrade
                  .filter((g) => g.list.length)
                  .map((g, gi) => (
                    <div key={gi}>
                      {g.title && <div className="mb-0.5 text-[12px] font-medium text-muted">{g.title}</div>}
                      <ul className="space-y-0.5 text-[13px] text-ink">
                        {g.list.map((h, i) => {
                          const p = data.entities[h.id];
                          if (!p) return null;
                          return (
                            <li key={i} className="flex items-baseline justify-between gap-3">
                              <span className="min-w-0">
                                {link(p.id, displayName(p, lang))}
                                {personPost(p, lang) && <span className="ml-1.5 text-[12px] text-faint">{personPost(p, lang)}</span>}
                              </span>
                              <span
                                // a long list of years (an honour received many times) wraps onto a second line
                                className={`text-right text-[12px] text-muted tabular-nums ${(h.years?.length ?? 0) > 4 ? "max-w-[55%]" : "shrink-0"}`}
                              >
                                {h.years && h.years.length > 1 ? `×${h.years.length}${lang === "zh" ? "：" : ": "}` : ""}
                                {h.years?.join(lang === "zh" ? "、" : ", ")}
                              </span>
                            </li>
                          );
                        })}
                      </ul>
                    </div>
                  ))}
              </div>
            </Section>
          )}
          {units.length > 0 && (
            <Section title={t("orderUnits", lang)}>
              <ul className="space-y-0.5 text-[13px] text-ink">
                {units.map((h, i) => {
                  const u = data.entities[h.id];
                  const st = stateOf(data, u);
                  return (
                    <li key={i} className="flex items-baseline justify-between gap-3">
                      <span className="min-w-0">
                        {link(u.id, displayName(u, lang))}
                        {st && <span className="ml-1.5 text-[12px] text-faint">{shortName(st, lang)}</span>}
                      </span>
                      <span className="shrink-0 text-[12px] text-muted tabular-nums">{h.years?.join(", ")}</span>
                    </li>
                  );
                })}
              </ul>
            </Section>
          )}
        </>
      ),
    },
  ];
  return <Groups groups={groups} />;
}
