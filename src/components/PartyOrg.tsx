import clsx from "clsx";
import { ChevronDown } from "lucide-react";
import type { ReactNode } from "react";
import { shortName, t, type StringKey } from "../lib/i18n";
import type { AtlasData, Entity, Lang, Localized } from "../lib/types";
import { useAtlas } from "../store";
import { Rows, Section, Sub, useCardOpen } from "./CardParts";
import { Emblem } from "./Emblem";
import { LinkedText } from "./LinkedText";
import { PersonName } from "./Person";
import { accentColor, formatNumber, formatQuantity, formatSpan, hasFlag, stateOf } from "../lib/read";

const OFFICES_SHOWN = 8;

function seats(n: number, lang: Lang) {
  return lang === "zh"
    ? `${formatNumber(n, lang)} 人`
    : `${formatNumber(n, lang)}`;
}

/** A party's or organisation's organs, from its congress down (M195): size, how chosen, how often it meets, who heads it. */
export function OrgansSection({
  entity,
  lang,
}: {
  entity: Entity;
  lang: Lang;
}) {
  const organs = entity.organs ?? [];
  if (!organs.length) return null;
  return (
    <Section title={t("organs", lang)}>
      <ol className="space-y-2.5">
        {organs.map((o, i) => (
          <li key={o.names.en} className="relative pl-4">
            <span className="absolute top-[7px] left-0 size-1.5 rounded-full bg-faint" />
            {i < organs.length - 1 && (
              <span className="absolute top-[15px] bottom-[-12px] left-[2.5px] w-px bg-line" />
            )}
            <p className="flex flex-wrap items-baseline gap-x-2 text-[13px] leading-snug">
              <span className="font-semibold text-ink">{o.names[lang]}</span>
              {o.size > 0 && (
                <span className="text-muted tabular-nums">
                  {o.key === "congress" && o.size === entity.members
                    ? t("allMembers", lang)
                    : seats(o.size, lang)}
                </span>
              )}
              {o.head && (
                <span className="text-muted">
                  · {o.head.title[lang]}{" "}
                  <PersonName name={o.head.name} lang={lang} />
                </span>
              )}
            </p>
            <p className="mt-0.5 text-[12px] leading-snug text-muted">
              {[
                o.chosen?.[lang],
                o.meets?.[lang],
                o.term
                  ? lang === "zh"
                    ? `任期 ${formatQuantity(o.term, "yearSpan", lang)}`
                    : `term of ${formatQuantity(o.term, "yearSpan", lang)}`
                  : null,
              ]
                .filter(Boolean)
                .join(lang === "zh" ? "；" : "; ")}
            </p>
            {o.notes && (
              <p className="mt-0.5 text-[12px] leading-snug text-ink">
                <LinkedText text={o.notes[lang]} lang={lang} />
              </p>
            )}
          </li>
        ))}
      </ol>
    </Section>
  );
}

/** Its departments and their heads (M195). */
export function DepartmentsSection({
  entity,
  lang,
}: {
  entity: Entity;
  lang: Lang;
}) {
  const deps = entity.departments ?? [];
  if (!deps.length) return null;
  return (
    <Section title={`${t("departments", lang)} · ${deps.length}`}>
      <ul className="divide-y divide-line/60">
        {deps.map((d) => (
          <li
            key={d.names.en}
            className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] items-baseline gap-3 py-1.5 text-[12.5px]"
          >
            <span className="leading-snug text-ink">{d.names[lang]}</span>
            <span className="leading-snug text-muted">
              {d.head.title[lang]}{" "}
              <PersonName name={d.head.name} lang={lang} />
            </span>
          </li>
        ))}
      </ul>
    </Section>
  );
}

/** The posts its people hold in governments, parliaments and councils (M195), grouped by place, the top ones shown. */
export function OfficesHeldSection({
  data,
  entity,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const [open, setOpen] = useCardOpen("offices");
  const posts = entity.offices_held ?? [];
  if (!posts.length) return null;
  const shown = open ? posts : posts.slice(0, OFFICES_SHOWN);
  const groups: { at: string; posts: typeof posts }[] = [];
  for (const p of shown) {
    const last = groups[groups.length - 1];
    if (last?.at === p.at) last.posts.push(p);
    else groups.push({ at: p.at, posts: [p] });
  }
  return (
    <Section title={`${t("officesHeld", lang)} · ${posts.length}`}>
      <ul className="space-y-2">
        {groups.map((g) => {
          const at = data.entities[g.at];
          if (!at) return null;
          return (
            <li key={g.at}>
              <button
                onClick={() => select(at.id)}
                className="-mx-1 flex items-center gap-1.5 rounded-md px-1 text-[12px] font-medium text-muted hover:bg-hover hover:text-ink"
              >
                {hasFlag(at) && (
                  <Emblem entity={at} size={16} className="shrink-0" />
                )}
                {shortName(at, lang)}
              </button>
              <ul className="mt-0.5">
                {g.posts.map((p, i) => (
                  <li
                    key={i}
                    className="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)] items-baseline gap-3 py-0.5 text-[12.5px]"
                  >
                    <span className="leading-snug text-muted">
                      {p.body
                        ? `${p.body[lang]} · ${p.title[lang]}`
                        : p.title[lang]}
                    </span>
                    <span className="leading-snug text-ink">
                      <PersonName name={p.name} lang={lang} />
                    </span>
                  </li>
                ))}
              </ul>
            </li>
          );
        })}
      </ul>
      {posts.length > OFFICES_SHOWN && (
        <button
          onClick={() => setOpen(!open)}
          aria-expanded={open}
          className="mt-2 -ml-2 flex items-center gap-1 rounded-full px-2 py-1 text-[12px] font-medium text-muted transition-colors hover:bg-hover hover:text-ink"
        >
          <ChevronDown
            className={clsx(
              "size-3.5 transition-transform",
              open && "rotate-180",
            )}
          />
          {open
            ? t("showFewer", lang)
            : `${t("showAll", lang)} · ${posts.length}`}
        </button>
      )}
    </Section>
  );
}

const INTL_STATUS: Record<string, StringKey> = {
  member: "intlMember",
  observer: "intlObserver",
  associate: "intlAssociate",
  former: "intlFormer",
  expelled: "intlExpelled",
};

/** The party international it belongs to (M196), as a row that opens the international's card. */
export function InternationalSection({
  data,
  entity,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const i = entity.international;
  const intl = i && data.entities[i.id];
  if (!i || !intl) return null;
  return (
    <Section title={t("international", lang)}>
      <button
        onClick={() => select(intl.id)}
        className="-mx-2 flex w-[calc(100%+1rem)] items-center gap-2.5 rounded-lg px-2 py-1.5 text-left hover:bg-hover"
      >
        {hasFlag(intl) ? (
          <Emblem entity={intl} size={26} className="shrink-0" />
        ) : (
          <span
            className="size-3 shrink-0 rounded-full"
            style={{ background: accentColor(data, intl) }}
          />
        )}
        <span className="min-w-0 flex-1">
          <span className="block text-[13px] font-medium leading-snug text-ink">
            {intl.names[lang]}
          </span>
          <span className="block text-[12px] text-muted">
            {t(INTL_STATUS[i.status], lang)}
            {i.since ? ` · ${formatSpan(i.since, undefined, lang)}` : ""}
          </span>
        </span>
      </button>
    </Section>
  );
}

/** An international's members, by standing, each opening its card. */
export function InternationalMembers({
  data,
  entity,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const members = entity.member_parties ?? [];
  const by = new Map<string, Entity[]>();
  for (const m of members) {
    const e = data.entities[m.id];
    if (e) by.set(m.status, [...(by.get(m.status) ?? []), e]);
  }
  return (
    <Section>
      {[...by].map(([status, list]) => (
        <Sub
          key={status}
          label={`${t(INTL_STATUS[status], lang)} · ${list.length}`}
        >
          <ul className="-mx-2">
            {list.map((e) => {
              const home = stateOf(data, e);
              return (
                <li key={e.id}>
                  <button
                    onClick={() => select(e.id)}
                    className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-[13px] hover:bg-hover"
                  >
                    {hasFlag(e) ? (
                      <Emblem entity={e} size={20} className="shrink-0" />
                    ) : (
                      <span
                        className="size-2 shrink-0 rounded-full"
                        style={{ background: accentColor(data, e) }}
                      />
                    )}
                    <span className="min-w-0 flex-1 break-words leading-snug text-ink">
                      {e.names[lang]}
                    </span>
                    {home && (
                      <span className="shrink-0 text-[12px] text-muted">
                        {shortName(home, lang)}
                      </span>
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
        </Sub>
      ))}
    </Section>
  );
}

/** An organisation's figures (members, employees, circulation …) and its officers below the head (M197). */
export function OrgProfileSection({
  entity,
  lang,
}: {
  entity: Entity;
  lang: Lang;
}) {
  const rows: [string, ReactNode][] = [
    ...(entity.profile ?? []).map(
      (p) => [p.label[lang], p.value[lang]] as [string, ReactNode],
    ),
  ];
  const officers = entity.officers ?? [];
  if (!rows.length && !officers.length) return null;
  return (
    <>
      {rows.length > 0 && (
        <Section title={t("orgFigures", lang)}>
          <Rows rows={rows} ddClassName="text-ink" />
        </Section>
      )}
      {officers.length > 0 && (
        <Section title={t("leadership", lang)}>
          <Rows
            rows={officers.map(
              (o) => [o.title[lang], <PersonName name={o.name} lang={lang} />] as [string, ReactNode],
            )}
            ddClassName="text-ink"
          />
        </Section>
      )}
    </>
  );
}

/** Its units: member unions, subsidiaries, dioceses, titles, programmes, brigades (M197). */
export function OrgUnitsSection({
  data,
  entity,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const units = entity.units ?? [];
  if (!units.length) return null;
  return (
    <Section title={`${t("orgUnits", lang)} · ${units.length}`}>
      <ul className="space-y-2">
        {units.map((u) => {
          const at = u.at ? data.entities[u.at] : undefined;
          return (
            <li key={u.names.en} className="text-[12.5px] leading-snug">
              <p className="flex flex-wrap items-baseline gap-x-2">
                <span className="font-medium text-ink">{u.names[lang]}</span>
                {u.kind && <span className="text-muted">{u.kind[lang]}</span>}
                {at && (
                  <button
                    onClick={() => select(at.id)}
                    className="text-muted underline decoration-line underline-offset-2 hover:text-ink"
                  >
                    {shortName(at, lang)}
                  </button>
                )}
              </p>
              {u.notes && (
                <p className="mt-0.5 text-[12px] text-muted">
                  <LinkedText text={u.notes[lang]} lang={lang} />
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </Section>
  );
}

export type { Localized };
