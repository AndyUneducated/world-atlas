import { useState, type ReactNode } from "react";
import { BASE_URL } from "../lib/data";
import { displayName, formatNumber, kindLabel, t } from "../lib/i18n";
import type { AtlasData, Entity, Lang } from "../lib/types";
import { useAtlas } from "../store";
import { Groups, OwnerPath, Rows, Section, type GroupDef } from "./CardParts";
import { Lightbox } from "./Lightbox";
import { LinkedText } from "./LinkedText";
import { HonourLine } from "./Order";

const LINK = "underline decoration-dotted underline-offset-2 hover:text-accent";

/** An armed force's card (M229): the same parts for every force, from a state's armed forces down to a district or a
 * fleet; a part it has nothing for is left out. */
export function ForceSections({ data, entity, lang, accent }: { data: AtlasData; entity: Entity; lang: Lang; accent: string }) {
  const select = useAtlas((s) => s.select);
  const [allZone, setAllZone] = useState(false);
  const f = entity.force;
  if (!f) return null;
  const link = (id: string | undefined, label?: string): ReactNode => {
    const e = id ? data.entities[id] : undefined;
    if (!e) return label ?? null;
    return (
      <button onClick={() => select(e.id)} className={LINK}>
        {label ?? displayName(e, lang)}
      </button>
    );
  };
  const state = entity.state ? data.entities[entity.state] : undefined;
  const basic: [string, ReactNode][] = [];
  // M246: state › armed forces › the forces above it, outermost first
  const above: string[] = [];
  for (let p = f.parent ?? null; p && data.entities[p] && !above.includes(p); p = data.entities[p].force?.parent ?? null) above.unshift(p);
  if (state) basic.push([t("locatedIn", lang), <OwnerPath data={data} lang={lang} chain={[state.id, { label: t("pathForces", lang) }, ...above]} />]);
  if (f.founded) {
    const [y, mo] = String(f.founded).split(".");
    const month = mo ? Number(mo) : 0;
    const en = month ? `${new Date(2000, month - 1).toLocaleString("en", { month: "long" })} ${y}` : y;
    basic.push([t("forceFounded", lang), lang === "zh" ? `${y} 年${month ? ` ${month} 月` : ""}` : en]);
  }
  if (f.hq) basic.push([t("forceHq", lang), link(f.hq)]);
  if (f.strength) basic.push([t("forceStrength", lang), lang === "zh" ? `约 ${formatNumber(f.strength, lang)} 人` : `about ${formatNumber(f.strength, lang)}`]);
  const zone = (f.zone ?? []).map((id) => data.entities[id]).filter(Boolean);
  const people = [f.commander, ...(f.offices ?? [])].filter((x): x is NonNullable<typeof x> => !!x);
  const kids = f.children.map((id) => data.entities[id]).filter(Boolean);
  const garrisons = (f.garrisons ?? []).map((id) => data.entities[id]).filter(Boolean);
  const text = "text-[13.5px] leading-relaxed text-ink";
  const groups: GroupDef[] = [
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
                rows={people.map((p) => [p.title[lang] ?? p.title.zh, p.name.id && data.entities[p.name.id] ? link(p.name.id, p.name[lang]) : (p.name[lang] ?? p.name.zh)])}
                ddClassName="text-ink"
              />
            </Section>
          )}
        </>
      ),
    },
    {
      key: "about",
      title: t("forceAbout", lang),
      show: !!(f.motto) || !!(entity.notes),
      body: (
        <>
          {f.motto && (
            <Section title={t("forceMotto", lang)}>
              <blockquote className="border-l-2 border-line pl-3 text-[14px] leading-relaxed font-medium text-ink italic">{f.motto[lang]}</blockquote>
            </Section>
          )}
          {entity.notes && (
            <Section title={t("forceAbout", lang)}>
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
                  <li key={i} className="rounded-md bg-hover px-1.5 py-px">
                    {r[lang]}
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
                      {k.image && <img src={`${BASE_URL}${k.image}`} alt="" loading="lazy" width={15} height={18} className="shrink-0" />}
                      <span className="min-w-0">{link(k.id)}</span>
                    </span>
                    <span className="shrink-0 text-[12px] text-faint">{kindLabel(k, lang)}</span>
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
                    <span className="shrink-0 text-[12px] text-faint">{kindLabel(g, lang)}</span>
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
  return <Groups groups={groups} accent={accent} />;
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
              {k.image && <img src={`${BASE_URL}${k.image}`} alt="" loading="lazy" width={15} height={18} className="shrink-0" />}
              <span className="min-w-0">{displayName(k, lang)}</span>
            </button>
            <span className="shrink-0 text-[12px] text-faint">{kindLabel(k, lang)}</span>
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
  const mine = new Set([entity.id, ...(entity.ancestors ?? [])]);
  const below = new Set(entity.children ?? []);
  return Object.values(data.entities)
    .filter((f) => f.kind === "force" && f.state && mine.has(f.state) && (f.force?.zone ?? []).some((d) => mine.has(d) || below.has(d)))
    .sort((a, b) => (a.force?.level ?? 0) - (b.force?.level ?? 0))
    .map((f) => f.id);
}

/** A force's insignia (M266), drawn by rule at build time; it opens large like a flag or an order. */
export function Insignia({ entity, size = 60 }: { entity: Entity; size?: number }) {
  const [open, setOpen] = useState(false);
  const lang = useAtlas((s) => s.lang);
  if (!entity.image) return null;
  const src = `${BASE_URL}${entity.image}`;
  const big = Math.min(520, window.innerHeight - 140, (window.innerWidth - 48) * 1.2);
  return (
    <>
      <button onClick={() => setOpen(true)} className="shrink-0 cursor-zoom-in transition-transform duration-200 hover:scale-[1.04]" aria-label={t("enlarge", lang)}>
        <img src={src} alt="" width={size} height={size * 1.2} className="drop-shadow-[0_6px_14px_rgba(0,0,0,0.3)]" style={{ width: size, height: size * 1.2 }} />
      </button>
      <Lightbox open={open} onClose={() => setOpen(false)} caption={displayName(entity, lang)}>
        <img src={src} alt="" width={big / 1.2} height={big} className="drop-shadow-[0_12px_40px_rgba(0,0,0,0.45)]" style={{ width: big / 1.2, height: big }} />
      </Lightbox>
    </>
  );
}
