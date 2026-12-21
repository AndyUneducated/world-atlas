import { useState, type ReactNode } from "react";
import { BASE_URL } from "../lib/data";
import { displayName, shortName, t } from "../lib/i18n";
import type { AtlasData, Entity, Lang, Localized } from "../lib/types";
import { useAtlas } from "../store";
import { Groups, OwnerPath, Rows, Section, type GroupDef } from "./CardParts";
import { Lightbox } from "./Lightbox";
import { LinkedText } from "./LinkedText";

const LINK = "underline decoration-dotted underline-offset-2 hover:text-accent";

/** An order's ribbon bar (M221), drawn from its stripes so the colours are exactly the ones recorded. */
export function RibbonBar({ ribbon, width = 30, height = 10 }: { ribbon?: { color: string; w: number }[]; width?: number; height?: number }) {
  if (!ribbon?.length) return null;
  const total = ribbon.reduce((s, x) => s + x.w, 0);
  let x = 0;
  return (
    <svg width={width} height={height} viewBox={`0 0 ${total} 10`} preserveAspectRatio="none" className="shrink-0 rounded-[2px] shadow-[0_0_0_0.5px_rgba(0,0,0,0.35)]" aria-hidden>
      {ribbon.map((s, i) => {
        const r = <rect key={i} x={x} y={0} width={s.w + 0.02} height={10} fill={s.color} />;
        x += s.w;
        return r;
      })}
    </svg>
  );
}

/** The picture of an order's highest grade, opening large; without one, its ribbon. */
export function OrderImage({ entity, size = 72 }: { entity: Entity; size?: number }) {
  const [open, setOpen] = useState(false);
  const lang = useAtlas((s) => s.lang);
  if (!entity.image) {
    return (
      <span className="grid shrink-0 place-items-center rounded-xl bg-hover" style={{ width: size, height: size }}>
        <RibbonBar ribbon={entity.order?.ribbon} width={size * 0.7} height={size * 0.24} />
      </span>
    );
  }
  const src = `${BASE_URL}${entity.image}`;
  const big = Math.min(768, window.innerWidth - 48, window.innerHeight - 96);
  return (
    <>
      <button onClick={() => setOpen(true)} className="shrink-0 cursor-zoom-in transition-transform duration-200 hover:scale-[1.03]" aria-label={t("enlarge", lang)}>
        <img src={src} alt="" loading="lazy" width={size} height={size} className="rounded-xl object-cover shadow-md" style={{ width: size, height: size }} />
      </button>
      <Lightbox open={open} onClose={() => setOpen(false)} caption={displayName(entity, lang)}>
        <img src={src} alt="" width={big} height={big} className="rounded-2xl shadow-[0_12px_40px_rgba(0,0,0,0.45)]" style={{ width: big, height: big }} />
      </Lightbox>
    </>
  );
}

/** What follows an order's name in an honour line: a grade in the line's own type, then the times and years in
 * brackets set smaller and muted, so that a long list of years (an honour received many times) reads as a note. */
function HonourTail({ text, render }: { text: string; render: (s: string) => ReactNode }) {
  const m = text.match(/^([^（(]*?)(\s*[（(][^（）()]*[）)])(.*)$/);
  if (!m) return <>{render(text)}</>;
  return (
    <>
      {render(m[1])}
      <span className="text-[12px] text-muted tabular-nums">{render(m[2])}</span>
      {render(m[3])}
    </>
  );
}

/** A person's honour line (M221): the ribbon and the order's name a link to its card, the rest of the line as written. */
export function HonourLine({ data, line, lang, self }: { data: AtlasData; line: Localized & { order?: string }; lang: Lang; self: string }) {
  const select = useAtlas((s) => s.select);
  const o = line.order ? data.entities[line.order] : undefined;
  const text = line[lang] ?? line.zh;
  const name = o ? displayName(o, lang) : "";
  const at = o && name ? text.indexOf(name) : -1;
  const rest = (s: string) => (s ? <LinkedText text={s} data={data} lang={lang} self={self} /> : null);
  return (
    <li className="flex items-baseline gap-2">
      {o ? (
        <button onClick={() => select(o.id)} className="translate-y-[1px] self-center" aria-label={displayName(o, lang)}>
          <RibbonBar ribbon={o.order?.ribbon} width={22} height={8} />
        </button>
      ) : (
        <span className="text-amber-500">▪</span>
      )}
      <span>
        {o && at >= 0 ? (
          <>
            {rest(text.slice(0, at))}
            <button onClick={() => select(o.id)} className={LINK}>
              {name}
            </button>
            <HonourTail text={text.slice(at + name.length)} render={rest} />
          </>
        ) : (
          rest(text)
        )}
      </span>
    </li>
  );
}

/** An order's card (M221): the same parts for every order; a part it has nothing for is left out. */
export function OrderSections({ data, entity, lang, accent }: { data: AtlasData; entity: Entity; lang: Lang; accent: string }) {
  const select = useAtlas((s) => s.select);
  const f = entity.order ?? {};
  const state = entity.state ? data.entities[entity.state] : undefined;
  // M229: forces hold an order too; they are listed apart from the people
  const holders = (entity.holders ?? []).filter((h) => data.entities[h.id]?.kind !== "force");
  const units = (entity.holders ?? []).filter((h) => data.entities[h.id]?.kind === "force");
  // people, not entries: one person may hold two grades of the same order
  const people = [...new Set(holders.map((h) => h.id))];
  const living = people.filter((id) => !data.entities[id]?.person?.died).length;
  const link = (id: string, label: string): ReactNode => (
    <button onClick={() => select(id)} className={LINK}>
      {label}
    </button>
  );
  const basic: [string, ReactNode][] = [];
  if (state) basic.push([t("locatedIn", lang), <OwnerPath data={data} lang={lang} chain={[state.id, { label: t("pathOrders", lang) }]} />]);
  if (f.established) basic.push([t("orderEstablished", lang), lang === "zh" ? `${f.established} 年` : String(f.established)]);
  if (f.precedence) basic.push([t("orderPrecedence", lang), lang === "zh" ? `本国第 ${f.precedence} 位` : `${f.precedence} in the state's order of wear`]);
  // M246: its neighbours in the state's order of wear
  const ladder = Object.values(data.entities)
    .filter((o) => o.kind === "order" && o.state === entity.state && o.order?.precedence)
    .sort((a, b) => a.order!.precedence! - b.order!.precedence!);
  const at = ladder.findIndex((o) => o.id === entity.id);
  if (at > 0) basic.push([t("orderHigher", lang), link(ladder[at - 1].id, displayName(ladder[at - 1], lang))]);
  if (at >= 0 && at < ladder.length - 1) basic.push([t("orderLower", lang), link(ladder[at + 1].id, displayName(ladder[at + 1], lang))]);
  if (people.length)
    basic.push([t("orderHolderCount", lang), lang === "zh" ? `名片所载 ${people.length} 人，在世 ${living} 人` : `${people.length} on the cards, ${living} living`]);
  const grades = f.grades ?? [];
  // holders under their grade, highest first; a single-class honour in one list
  const byGrade = grades.length
    ? [...grades.map((g, i) => ({ title: g[lang] ?? g.zh, list: holders.filter((h) => h.grade === i) })), { title: t("orderGradeUnknown", lang), list: holders.filter((h) => h.grade === undefined) }]
    : [{ title: "", list: holders }];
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
                    <span>{g[lang] ?? g.zh}</span>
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
      show: !!((f.design || f.ribbon)),
      body: (
        <>
          {(f.design || f.ribbon) && (
            <Section title={t("orderDesign", lang)}>
              {f.ribbon && (
                <div className="mb-2 flex items-center gap-2 text-[12px] text-muted">
                  <RibbonBar ribbon={f.ribbon} width={64} height={18} />
                  <span>{t("orderRibbon", lang)}</span>
                </div>
              )}
              {f.design && <p className="text-[13.5px] leading-relaxed text-ink">{f.design[lang]}</p>}
            </Section>
          )}
        </>
      ),
    },
    {
      key: "origin",
      title: t("orderOrigin", lang),
      show: !!(entity.notes),
      body: (
        <>
          {entity.notes && (
            <Section title={t("orderOrigin", lang)}>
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
                                {p.roles?.[0]?.title && <span className="ml-1.5 text-[12px] text-faint">{p.roles[0].title[lang]}</span>}
                              </span>
                              <span
                                // a long list of years (an honour received many times) wraps onto a second line
                                className={`text-right text-[12px] text-muted tabular-nums ${(h.years?.length ?? 0) > 4 ? "max-w-[55%]" : "shrink-0"}`}
                              >
                                {h.times && h.times > 1 ? `×${h.times}${h.years?.length ? (lang === "zh" ? "：" : ": ") : ""}` : ""}
                                {(h.years ?? []).join(lang === "zh" ? "、" : ", ")}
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
                  const st = u.state ? data.entities[u.state] : undefined;
                  return (
                    <li key={i} className="flex items-baseline justify-between gap-3">
                      <span className="min-w-0">
                        {link(u.id, displayName(u, lang))}
                        {st && <span className="ml-1.5 text-[12px] text-faint">{shortName(st, lang)}</span>}
                      </span>
                      <span className="shrink-0 text-[12px] text-muted tabular-nums">{(h.years ?? []).join(", ")}</span>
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
  return <Groups groups={groups} accent={accent} />;
}
