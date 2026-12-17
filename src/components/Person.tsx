import { useState, type ReactNode } from "react";
import { BASE_URL } from "../lib/data";
import { displayName, t } from "../lib/i18n";
import type { AtlasData, Entity, Lang, Localized } from "../lib/types";
import { useAtlas } from "../store";
import { Rows, Section } from "./CardParts";
import { Lightbox } from "./Lightbox";

/** A person's name wherever a card shows one (M205): a link to their card where they have one. */
export function PersonName({ name, lang, className = "text-ink", plain }: { name: Localized; lang: Lang; className?: string; plain?: boolean }) {
  const select = useAtlas((s) => s.select);
  const has = useAtlas((s) => !!(name.id && s.data?.entities[name.id]));
  // plain: inside a row that is itself a button, where a second button cannot go
  if (!has || plain) return <span className={className}>{name[lang]}</span>;
  return (
    <button onClick={() => select(name.id!)} className={`${className} text-left underline decoration-dotted underline-offset-2 hover:text-accent`}>
      {name[lang]}
    </button>
  );
}

/** Several people, separated as the language separates a list. */
export function PersonList({ names, lang }: { names: Localized[]; lang: Lang }) {
  return (
    <>
      {names.map((n, i) => (
        <span key={n.en}>
          {i > 0 && (lang === "zh" ? "、" : ", ")}
          <PersonName name={n} lang={lang} />
        </span>
      ))}
    </>
  );
}

const TOKEN = /\[\[([a-z]+_[0-9a-z]{6}|country:[A-Z]{2})\]\]/g;

/** Card text with each [[id]] written as that place's, party's or organisation's name, a link to its card. */
export function LinkedText({ text, data, lang }: { text: string; data: AtlasData; lang: Lang }) {
  const select = useAtlas((s) => s.select);
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(TOKEN)) {
    out.push(text.slice(last, m.index));
    const e = data.entities[m[1]];
    out.push(
      e ? (
        <button key={m.index} onClick={() => select(e.id)} className="underline decoration-dotted underline-offset-2 hover:text-accent">
          {displayName(e, lang)}
        </button>
      ) : (
        m[1]
      ),
    );
    last = (m.index ?? 0) + m[0].length;
  }
  out.push(text.slice(last));
  return <>{out}</>;
}

/** The portrait (M216), 3:4, or the person's initial on their accent while there is none. */
export function Portrait({ entity, accent, width = 72 }: { entity: Entity; accent: string; width?: number }) {
  const [open, setOpen] = useState(false);
  const lang = useAtlas((s) => s.lang);
  const height = Math.round((width * 4) / 3);
  if (entity.portrait) {
    const src = `${BASE_URL}${entity.portrait}`;
    // large: the picture's own 768×1024 at most, fitted inside the window (the card shows the same file, scaled down)
    const big = Math.min(768, window.innerWidth - 48, ((window.innerHeight - 96) * 3) / 4);
    return (
      <>
        <button onClick={() => setOpen(true)} className="shrink-0 cursor-zoom-in transition-transform duration-200 hover:scale-[1.03]" aria-label={t("enlarge", lang)}>
          <img src={src} alt="" loading="lazy" width={width} height={height} className="rounded-xl object-cover shadow-md" style={{ width, height }} />
        </button>
        <Lightbox open={open} onClose={() => setOpen(false)} caption={displayName(entity, lang)}>
          <img src={src} alt="" width={big} height={(big * 4) / 3} className="rounded-2xl shadow-[0_12px_40px_rgba(0,0,0,0.45)]" style={{ width: big, height: (big * 4) / 3 }} />
        </Lightbox>
      </>
    );
  }
  return (
    <span
      className="grid shrink-0 place-items-center rounded-xl text-[26px] font-semibold text-white shadow-sm"
      style={{ width, height, background: `linear-gradient(135deg, ${accent}, ${accent}bb)` }}
    >
      {entity.names.zh.slice(0, 1)}
    </span>
  );
}

const ymd = (date: string, lang: Lang) => {
  const [y, m, d] = date.split("-").map(Number);
  return lang === "zh" ? `${y} 年 ${m} 月 ${d} 日` : new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
};
const NOW = 2026; // the world's present year, as pipeline/atlas/people.py

/** A person's card (M205), the same parts in the same order for everyone; a part they have nothing for is left out. */
export function PersonSections({ data, entity, lang }: { data: AtlasData; entity: Entity; lang: Lang }) {
  const f = entity.person;
  if (entity.kind !== "person" || !f) return null;
  const linked = (x?: Localized) => (x ? <LinkedText text={x[lang]} data={data} lang={lang} /> : null);
  const place = (id?: string) => {
    const e = id ? data.entities[id] : undefined;
    if (!e) return null;
    const parent = e.parent ? data.entities[e.parent] : undefined;
    const up = parent && parent.subtype !== "country" ? parent.id : "";
    // 上奥斯塔瓦省科洛夫纳 · Kolovna, Upper Ostava
    const text = !up ? `[[${e.id}]]` : lang === "zh" ? `[[${up}]][[${e.id}]]` : `[[${e.id}]], [[${up}]]`;
    return <LinkedText text={text} data={data} lang={lang} />;
  };
  const born = f.born;
  const died = f.died;
  const age = born ? (died ? Number(died.date.slice(0, 4)) : NOW) - Number(born.date.slice(0, 4)) : null;
  const basic: [string, ReactNode][] = [
    ...(born ? [[t("personBorn", lang), <>{ymd(born.date, lang)}{born.place ? (lang === "zh" ? "，" : ", ") : ""}{place(born.place)}</>] as [string, ReactNode]] : []),
    ...(died
      ? [[t("personDied", lang), <>{ymd(died.date, lang)}{died.place ? (lang === "zh" ? "，" : ", ") : ""}{place(died.place)}{age !== null ? ` (${age})` : ""}</>] as [string, ReactNode]]
      : age !== null
        ? [[t("personAge", lang), lang === "zh" ? `${age} 岁` : String(age)] as [string, ReactNode]]
        : []),
    ...(died?.burial ? [[t("personBurial", lang), linked(died.burial)] as [string, ReactNode]] : []),
    ...(f.sex ? [[t("personSex", lang), t(f.sex === "f" ? "personFemale" : "personMale", lang)] as [string, ReactNode]] : []),
    ...(f.ethnicity ? [[t("personEthnicity", lang), linked(f.ethnicity)] as [string, ReactNode]] : []),
    ...(f.language ? [[t("personLanguage", lang), linked(f.language)] as [string, ReactNode]] : []),
    ...(f.religion ? [[t("personReligion", lang), linked(f.religion)] as [string, ReactNode]] : []),
    ...(f.rank ? [[t("personRank", lang), linked(f.rank)] as [string, ReactNode]] : []),
    ...(f.clergy ? [[t("personClergy", lang), linked(f.clergy)] as [string, ReactNode]] : []),
  ];
  const party: [string, ReactNode][] = [
    ...(f.party ? [[t("personParty", lang), linked(f.party)] as [string, ReactNode]] : []),
    ...(f.faction ? [[t("personFaction", lang), linked(f.faction)] as [string, ReactNode]] : []),
  ];
  return (
    <>
      {basic.length > 0 && (
        <Section title={t("personBasic", lang)}>
          <Rows rows={basic} ddClassName="text-ink" />
        </Section>
      )}
      {f.posts?.length ? (
        <Section title={t("personPosts", lang)}>
          <ul className="space-y-1 text-[13px]">
            {f.posts.map((p, i) => (
              <li key={i} className="flex items-baseline justify-between gap-3">
                <span className="font-medium text-ink">{linked(p)}</span>
                <span className="shrink-0 text-[12px] text-muted tabular-nums">{lang === "zh" ? `${p.since} 起` : `since ${p.since}`}</span>
              </li>
            ))}
          </ul>
        </Section>
      ) : null}
      {f.career?.length ? (
        <Section title={t("personCareer", lang)}>
          <ol className="space-y-1 text-[13px] leading-snug">
            {f.career.map((c, i) => (
              <li key={i} className="flex gap-3">
                <span className="w-[6.5em] shrink-0 text-accent tabular-nums">{c.when.replace("今", lang === "zh" ? "今" : "now")}</span>
                <span className="min-w-0 text-ink">{linked(c)}</span>
              </li>
            ))}
          </ol>
        </Section>
      ) : null}
      {party.length > 0 && (
        <Section title={t("personPartyFaction", lang)}>
          <Rows rows={party} ddClassName="text-ink" />
        </Section>
      )}
      {entity.notes && (
        <Section title={t("personLife", lang)}>
          <div className="space-y-2 text-[13.5px] leading-relaxed text-ink">
            {entity.notes[lang].split("\n").filter(Boolean).map((para, i) => (
              <p key={i}>
                <LinkedText text={para} data={data} lang={lang} />
              </p>
            ))}
          </div>
        </Section>
      )}
      {f.honours?.length ? (
        <Section title={t("personHonours", lang)}>
          <ul className="space-y-0.5 text-[13px] text-ink">
            {f.honours.map((h, i) => (
              <li key={i} className="flex gap-1.5">
                <span className="text-amber-500">▪</span>
                <span>{linked(h)}</span>
              </li>
            ))}
          </ul>
        </Section>
      ) : null}
    </>
  );
}
