import { useState, type ReactNode } from "react";
import { displayName, typeName, t } from "../lib/i18n";
import type { AtlasData, CardOf, Entity, Lang } from "../lib/types";
import { useAtlas } from "../store";
import { EntityLink, Groups, Rows, Section, type GroupDef } from "./CardParts";
import { EntityMark } from "./EntityMark";
import { LINK, LinkedText } from "./LinkedText";
import { HonourLine } from "./Order";
import { formatDate, formatNumber, isA, isWithin, ownState } from "../lib/read";
import { seatRow } from "./Seat";
import { STRENGTH_APART } from "../lib/schema/tables.gen";

/** An armed force's card (M229): the same parts for every force, from a state's armed forces down to a district or a
 * fleet, its motto and what it is first as every card's overview is (M287); a part it has nothing for is left out. */
export function ForceSections({ data, entity, lang }: { data: AtlasData; entity: CardOf<"force">; lang: Lang }) {
  const [allZone, setAllZone] = useState(false);
  const f = entity.force;
  const link = (id: string | undefined, label?: string): ReactNode => {
    const e = id ? data.entities[id] : undefined;
    return e ? <EntityLink data={data} id={e.id} lang={lang} label={label ?? displayName(e, lang)} /> : (label ?? null);
  };
  const basic: [string, ReactNode][] = [];
  if (f.founded) {
    basic.push([t("forceFounded", lang), formatDate(f.founded, lang)]);
  }
  // where its headquarters is: the base (hq, a place) where it names one, else the district, city or state (hq_in)
  const hq = f.hq ?? f.hq_in;
  if (hq) basic.push([t("forceHq", lang), link(hq)]);
  if (f.strength) basic.push([t("forceStrength", lang), lang === "zh" ? `约 ${formatNumber(f.strength, lang)} 人` : `about ${formatNumber(f.strength, lang)}`]);
  // of them, those the force above does not count in its own total, and why (M317)
  if (f.strength_apart) {
    const apart = f.strength_apart;
    // the forces they are counted in (`in`, written with double_counted), each a link
    const counted = (typeof apart.in === "string" ? [apart.in] : (apart.in ?? [])).map((id, i) => (
      <span key={id}>
        {i ? (lang === "zh" ? "、" : ", ") : lang === "zh" ? "：" : ": "}
        {link(id)}
      </span>
    ));
    basic.push([
      t("forceStrengthApart", lang),
      <>
        {lang === "zh" ? `${formatNumber(apart.count, lang)} 人（${STRENGTH_APART[apart.as].zh}` : `${formatNumber(apart.count, lang)} (${STRENGTH_APART[apart.as].en.toLowerCase()}`}
        {counted}
        {lang === "zh" ? "）" : ")"}
      </>,
    ]);
  }
  const zone = (f.zone ?? []).map((id) => data.entities[id]).filter(Boolean);
  const people = [f.commander, ...f.offices];
  const kids = f.children.map((id) => data.entities[id]).filter(Boolean);
  const garrisons = (f.garrisons ?? []).map((id) => data.entities[id]).filter(Boolean);
  const text = "text-[13.5px] leading-relaxed text-ink";
  const groups: GroupDef[] = [
    {
      key: "about",
      title: t("about", lang),
      show: !!(f.motto) || !!(entity.notes),
      body: (
        <>
          {f.motto && (
            <Section title={t("forceMotto", lang)}>
              <blockquote className="border-l-2 border-line pl-3 text-[14px] leading-relaxed font-medium text-ink italic">{f.motto[lang]}</blockquote>
            </Section>
          )}
          {entity.notes && (
            <Section title={t("about", lang)}>
              <div className={`space-y-2 ${text}`}>
                {entity.notes[lang].split("\n").filter(Boolean).map((p, i) => (
                  <p key={i}>
                    <LinkedText text={p} data={data} lang={lang} self={entity.id} />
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
      key: "command",
      title: t("forceCommand", lang),
      show: !!(people.length > 0),
      body: (
        <>
          {people.length > 0 && (
            <Section title={t("forceCommand", lang)}>
              <Rows
                rows={people.map((p) => seatRow(p, lang))}
                ddClassName="text-ink"
              />
            </Section>
          )}
        </>
      ),
    },
    {
      key: "honours",
      title: t("forceGroupHonours", lang),
      show: !!(f.titles?.length) || !!(f.honours?.length),
      body: (
        <>
          {f.titles?.length ? (
            <Section title={t("forceTitles", lang)}>
              <ul className="flex flex-wrap gap-1">
                {f.titles.map((x) => (
                  <li key={x.zh} className="rounded-md border border-amber-400/40 bg-amber-400/10 px-1.5 py-px text-[12px] text-amber-600 dark:text-amber-400">
                    {x[lang]}
                  </li>
                ))}
              </ul>
            </Section>
          ) : null}
          {f.honours?.length ? (
            <Section title={t("forceHonours", lang)}>
              <ul className="space-y-1 text-[13px] text-ink">
                {f.honours.map((h, i) => (
                  <HonourLine key={i} data={data} line={h} lang={lang} self={entity.id} />
                ))}
              </ul>
            </Section>
          ) : null}
        </>
      ),
    },
    {
      key: "kit",
      title: t("forceGroupKit", lang),
      show: !!(f.equipment) || !!(f.uniform) || !!(f.ranks?.length),
      body: (
        <>
          {f.equipment && (
            <Section title={t("forceEquipment", lang)}>
              <p className={text}>
                <LinkedText text={f.equipment[lang]} data={data} lang={lang} self={entity.id} />
              </p>
            </Section>
          )}
          {f.uniform && (
            <Section title={t("forceUniform", lang)}>
              <p className={text}>{f.uniform[lang]}</p>
            </Section>
          )}
          {f.ranks?.length ? (
            <Section title={t("forceRanks", lang)}>
              <ol className="flex flex-wrap gap-x-1.5 gap-y-1 text-[12.5px] text-ink">
                {f.ranks.map((r, i) => (
                  // a rung a reform took off the ladder stays in its place, marked with the year (M324)
                  <li key={i} className={`rounded-md bg-hover px-1.5 py-px ${r.until ? "text-muted" : ""}`} title={r.until ? `${t("forceRankUntil", lang)} ${r.until}` : undefined}>
                    {r[lang]}
                    {r.until ? ` (${t("forceRankUntil", lang)} ${r.until})` : ""}
                  </li>
                ))}
              </ol>
            </Section>
          ) : null}
        </>
      ),
    },
    {
      key: "structure",
      title: t("forceGroupStructure", lang),
      show: !!(kids.length > 0) || !!(garrisons.length > 0) || !!(zone.length > 0),
      body: (
        <>
          {kids.length > 0 && (
            <Section title={t("forceChildren", lang)}>
              <ul className="space-y-0.5 text-[13px] text-ink">
                {kids.map((k) => (
                  <li key={k.id} className="flex items-center justify-between gap-3">
                    <span className="flex min-w-0 items-center gap-2">
                      <EntityMark entity={k} size="inline" />
                      <span className="min-w-0">{link(k.id)}</span>
                    </span>
                    <span className="shrink-0 text-[12px] text-faint">{typeName(data, k, lang)}</span>
                  </li>
                ))}
              </ul>
            </Section>
          )}
          {garrisons.length > 0 && (
            <Section title={t("forceGarrisons", lang)}>
              <ul className="space-y-0.5 text-[13px] text-ink">
                {garrisons.map((g) => (
                  <li key={g.id} className="flex items-baseline justify-between gap-3">
                    <span className="min-w-0">{link(g.id)}</span>
                    <span className="shrink-0 text-[12px] text-faint">{typeName(data, g, lang)}</span>
                  </li>
                ))}
              </ul>
            </Section>
          )}
          {zone.length > 0 && (
            <Section title={t("forceZone", lang)}>
              <p className="text-[13px] leading-relaxed text-ink">
                {(allZone ? zone : zone.slice(0, 12)).map((d, i) => (
                  <span key={d.id}>
                    {i > 0 && (lang === "zh" ? "、" : ", ")}
                    {link(d.id)}
                  </span>
                ))}
                {!allZone && zone.length > 12 && (
                  <button onClick={() => setAllZone(true)} className="ml-1 text-[12px] text-muted hover:text-ink">
                    {lang === "zh" ? `等 ${zone.length} 处，展开` : `and ${zone.length - 12} more`}
                  </button>
                )}
              </p>
            </Section>
          )}
        </>
      ),
    },
  ];
  return <Groups groups={groups} />;
}

/** On a state's card and a place's card: the forces that serve it or are stationed there. */
export function ForceList({ data, ids, title, lang }: { data: AtlasData; ids: string[]; title: string; lang: Lang }) {
  const select = useAtlas((s) => s.select);
  const list = ids.map((id) => data.entities[id]).filter(Boolean);
  if (!list.length) return null;
  return (
    <Section title={title}>
      <ul className="space-y-0.5 text-[13px] text-ink">
        {list.map((k) => (
          <li key={k.id} className="flex items-center justify-between gap-3">
            <button onClick={() => select(k.id)} className={`flex min-w-0 items-center gap-2 text-left ${LINK}`}>
              <EntityMark entity={k} size="inline" />
              <span className="min-w-0">{displayName(k, lang)}</span>
            </button>
            <span className="shrink-0 text-[12px] text-faint">{typeName(data, k, lang)}</span>
          </li>
        ))}
      </ul>
    </Section>
  );
}

/** The forces whose defence zone covers a division (M247): those naming it, the city or province above it, or, for a
 * city, one of its districts; outermost commands first. */
export function zoneForces(data: AtlasData, entity: Entity): string[] {
  if (entity.kind !== "division" || entity.subtype === "country") return [];
  const below = new Set(entity.children);
  const covers = (f: CardOf<"force">) => (f.force.zone ?? []).some((d) => isWithin(entity, d) || below.has(d));
  return Object.values(data.entities)
    .filter((f): f is CardOf<"force"> => isA(f, "force") && isWithin(entity, ownState(data, f).id) && covers(f))
    .sort((a, b) => a.force.level - b.force.level)
    .map((f) => f.id);
}
