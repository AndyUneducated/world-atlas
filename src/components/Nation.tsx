import clsx from "clsx";
import { motion } from "motion/react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  GroupTitle,
  NotApplicable,
  Paragraphs,
  Rows,
  Section,
  ShareBar,
  ShareRows,
  Sub,
} from "./CardParts";
import { Emblem, hasEmblem } from "./Emblem";
import {
  InternationalMembers,
  InternationalSection,
  OrgansSection,
  OrgProfileSection,
  OrgUnitsSection,
} from "./PartyOrg";
import {
  BodyName,
  Branch,
  CourtBody,
  FixedLegislatureView,
  Holder,
  MinisterList,
  OfficeRows,
  type PartyPart,
} from "./Politics";
import { isRegistryCountry } from "../lib/entity";
import {
  displayName,
  formatNumber,
  formatPopulation,
  shortName,
  t,
  type StringKey,
} from "../lib/i18n";
import type {
  AtlasData,
  Entity,
  Faith,
  ForceBranch,
  Lang,
  Localized,
  NationFacts,
  WarStatus,
} from "../lib/types";
import { useAtlas } from "../store";
import { PersonName } from "./Person";

const STRENGTH: Localized[] = [
  { zh: "微弱", en: "Token" },
  { zh: "有限", en: "Limited" },
  { zh: "中等", en: "Moderate" },
  { zh: "较强", en: "Strong" },
  { zh: "强大", en: "Powerful" },
];

const WAR_STATUS: Record<WarStatus, { label: Localized; className: string }> = {
  active: {
    label: { zh: "交战中", en: "Active" },
    className: "bg-rose-500/15 text-rose-500",
  },
  ceasefire: {
    label: { zh: "停火", en: "Ceasefire" },
    className: "bg-amber-500/15 text-amber-600",
  },
  frozen: {
    label: { zh: "冻结", en: "Frozen" },
    className: "bg-sky-500/15 text-sky-600",
  },
  ended: {
    label: { zh: "已结束", en: "Ended" },
    className: "bg-hover text-muted",
  },
};

const people = (n: number, lang: Lang) =>
  lang === "zh"
    ? `${formatPopulation(n, lang)}${t("peopleUnit", lang)}`
    : formatPopulation(n, lang);

/** The nearest scrolling ancestor: the card on a desktop, the sheet on a phone. */
function scrollerOf(el: HTMLElement | null) {
  for (let p = el?.parentElement; p; p = p.parentElement)
    if (/(auto|scroll)/.test(getComputedStyle(p).overflowY)) return p;
  return null;
}

/** The height of the card's pinned bar, which group titles stick under. */
const PINNED = 44;

/** A group of a card; `show: false` leaves out a group whose sections would all be empty. */
type GroupDef = { key: string; title: string; body: ReactNode; show?: boolean };

/** The card's groups under titles that stay pinned while their group scrolls past, with a row of jumps to each. */
function Groups({
  groups: all,
  accent,
}: {
  groups: GroupDef[];
  accent: string;
}) {
  const groups = all.filter((g) => g.show !== false);
  const refs = useRef<Record<string, HTMLDivElement | null>>({});
  const [current, setCurrent] = useState(groups[0]?.key);
  const keys = groups.map((g) => g.key).join(" ");
  useEffect(() => {
    const list = keys.split(" ");
    const scroller = scrollerOf(refs.current[list[0]] ?? null);
    if (!scroller) return;
    const update = () => {
      const top = scroller.getBoundingClientRect().top + PINNED + 8;
      let at = list[0];
      for (const k of list)
        if ((refs.current[k]?.getBoundingClientRect().top ?? Infinity) <= top)
          at = k;
      setCurrent(at);
    };
    update();
    scroller.addEventListener("scroll", update, { passive: true });
    return () => scroller.removeEventListener("scroll", update);
  }, [keys]);
  const jump = (key: string) => {
    const el = refs.current[key];
    const scroller = scrollerOf(el ?? null);
    if (!el || !scroller) return;
    const top =
      scroller.scrollTop +
      el.getBoundingClientRect().top -
      scroller.getBoundingClientRect().top -
      PINNED +
      1;
    scroller.scrollTo({ top, behavior: "smooth" });
  };
  return (
    <>
      <nav
        className="flex flex-wrap gap-1.5 px-5 pb-3"
        aria-label={groups.map((g) => g.title).join(" · ")}
      >
        {groups.map((g) => (
          <button
            key={g.key}
            onClick={() => jump(g.key)}
            className={clsx(
              "shrink-0 rounded-full border px-2.5 py-1 text-[11.5px] font-medium transition-colors",
              current === g.key
                ? "text-white"
                : "border-line text-muted hover:bg-hover hover:text-ink",
            )}
            style={
              current === g.key
                ? { background: accent, borderColor: accent }
                : undefined
            }
          >
            {g.title}
          </button>
        ))}
      </nav>
      {groups.map((g) => (
        <div
          key={g.key}
          ref={(el) => void (refs.current[g.key] = el)}
          className="[&>section:first-of-type]:border-t-0"
        >
          <h3
            className="sticky z-10 flex items-center gap-2 border-t border-line bg-panel-solid px-5 py-2 text-[12.5px] font-semibold text-ink"
            style={{ top: PINNED }}
          >
            <span
              className="h-3.5 w-1 rounded-full"
              style={{ background: accent }}
            />
            {g.title}
          </h3>
          <GroupTitle.Provider value={g.title}>{g.body}</GroupTitle.Provider>
        </div>
      ))}
    </>
  );
}

/** A state as a small flag and its short name, opening its card. */
function StateChip({
  data,
  id,
  lang,
  tone,
}: {
  data: AtlasData;
  id: string;
  lang: Lang;
  tone?: string;
}) {
  const select = useAtlas((s) => s.select);
  const e = data.entities[id];
  if (!e) return null;
  return (
    <button
      onClick={() => select(id)}
      disabled={!e.bbox}
      className="flex items-center gap-1.5 rounded-full border border-line py-0.5 pr-2.5 pl-1 text-[12px] text-ink transition-colors enabled:hover:bg-hover"
      style={
        tone
          ? { borderColor: `color-mix(in srgb, ${tone} 35%, transparent)` }
          : undefined
      }
    >
      {hasEmblem(e) ? (
        <Emblem entity={e} size={18} className="shrink-0" />
      ) : (
        <span
          className="ml-1 size-2 rounded-full"
          style={{ background: e.color ?? "var(--ui-faint)" }}
        />
      )}
      {shortName(e, lang)}
    </button>
  );
}

function Chips({ children }: { children: ReactNode }) {
  return <div className="flex flex-wrap gap-1.5">{children}</div>;
}

function BlocBadge({
  data,
  facts,
  lang,
}: {
  data: AtlasData;
  facts: NationFacts;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const bloc = facts.bloc ? data.entities[facts.bloc] : undefined;
  if (!bloc)
    return (
      <span className="rounded-full border border-line px-2 py-0.5 text-[12px] text-muted">
        {t("neutral", lang)}
      </span>
    );
  return (
    <button
      onClick={() => select(bloc.id)}
      className="flex items-center gap-1.5 rounded-full py-0.5 pr-2.5 pl-2 text-[12px] font-semibold text-white shadow-sm transition-transform hover:scale-[1.03]"
      style={{ background: bloc.color }}
    >
      {shortName(bloc, lang)}
      {facts.bloc_role && (
        <span className="font-normal opacity-80">
          · {facts.bloc_role[lang]}
        </span>
      )}
    </button>
  );
}

/** The states that may recognise it: every state in the world but itself (the island states, China and the United States). */
function otherStates(data: AtlasData, entity: Entity) {
  return Object.values(data.entities).filter(
    (e) =>
      e.kind === "division" && e.subtype === "country" && e.id !== entity.id,
  ).length;
}

function IdentitySection({
  data,
  entity,
  facts,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  facts: NationFacts;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const capital =
    typeof entity.capital === "string"
      ? data.entities[entity.capital]
      : undefined;
  const capitalName =
    entity.capital && typeof entity.capital === "object"
      ? entity.capital[lang]
      : undefined;
  const others = otherStates(data, entity);
  const uncontrolled = entity.uncontrolled?.includes("capital") && (
    <span className="text-muted">{t("uncontrolled", lang)}</span>
  );
  const recognised = facts.recognition
    ? t("recognisedBy", lang)
        .replace("{n}", String(facts.recognition))
        .replace("{of}", String(others))
    : t("unrecognised", lang);
  return (
    <Section>
      <div className="mb-3 flex flex-wrap items-center gap-1.5">
        {/* a country stands outside the islands' blocs, not neutral among them */}
        {(facts.bloc || !isRegistryCountry(entity)) && (
          <BlocBadge data={data} facts={facts} lang={lang} />
        )}
        {facts.ideology.map((i) => (
          <span
            key={i.en}
            className="rounded-full bg-hover px-2 py-0.5 text-[12px] text-ink"
          >
            {i[lang]}
          </span>
        ))}
      </div>
      <Rows
        rows={[
          [t("governmentForm", lang), facts.government[lang]],
          [facts.head.title[lang], <PersonName name={facts.head.name} lang={lang} />],
          ...(facts.heir
            ? ([[facts.heir.title[lang], <PersonName name={facts.heir.name} lang={lang} />]] as [
                string,
                ReactNode,
              ][])
            : []),
          ...(facts.predecessors?.length
            ? ([
                [
                  t("predecessors", lang),
                  <ul key="p" className="space-y-1">
                    {facts.predecessors.map((p) => (
                      <li key={p.name.en} className="leading-snug">
                        <PersonName name={p.name} lang={lang} />
                        <span className="text-muted"> · {p.title[lang]}</span>
                        {p.note && (
                          <span className="block text-[12px] text-muted">
                            {p.note[lang]}
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>,
                ],
              ] as [string, ReactNode][])
            : []),
          [t("powerHolder", lang), facts.power[lang]],
          ...(capital
            ? ([
                [
                  t("capital", lang),
                  <span key="c">
                    <button
                      onClick={() => select(capital.id)}
                      className="text-left underline decoration-line underline-offset-2 hover:decoration-current"
                    >
                      {displayName(capital, lang)}
                    </button>
                    {uncontrolled}
                  </span>,
                ],
              ] as [string, ReactNode][])
            : capitalName
              ? ([
                  [
                    t("capital", lang),
                    <span key="c">
                      {capitalName}
                      {uncontrolled}
                    </span>,
                  ],
                ] as [string, ReactNode][])
              : []),
          [
            t("recognition", lang),
            <span
              key="r"
              className="flex flex-wrap items-center gap-x-2 gap-y-1"
            >
              <span className="flex flex-wrap gap-[2px]">
                {Array.from({ length: others }, (_, i) => (
                  <span
                    key={i}
                    className={clsx(
                      "h-2.5 w-1 rounded-full",
                      i < facts.recognition ? "bg-emerald-500" : "bg-hover",
                    )}
                  />
                ))}
              </span>
              <span className="text-[12px] text-muted">{recognised}</span>
            </span>,
          ],
        ]}
      />
    </Section>
  );
}

/** A chamber whose seats the system hands out: the half circle and its groups. */
const Without = ({ text, lang }: { text: Localized; lang: Lang }) => (
  <p className="text-[12.5px] leading-relaxed text-muted">{text[lang]}</p>
);

/** A nation without an elected parliament: its government and ministers, the chamber the system fills (or
 * none) and its courts (or none). */
function GovernmentSection({
  entity,
  facts,
  lang,
}: {
  entity: Entity;
  facts: NationFacts;
  lang: Lang;
}) {
  const data = useAtlas((s) => s.data)!;
  const g = entity.government;
  const leg = facts.legislature;
  const ex = g?.executive;
  const ju = g?.judiciary;
  return (
    <Section title={t("politicsTitle", lang)} flat>
      {ex && (
        <Branch label={t("executive", lang)}>
          {"none" in ex ? (
            <Without text={ex.none} lang={lang} />
          ) : (
            <>
              <BodyName
                name={ex.names[lang]}
                sub={
                  ex.ministers.length
                    ? lang === "zh"
                      ? `${ex.ministers.length} 个部门`
                      : `${ex.ministers.length} departments`
                    : undefined
                }
              />
              {(ex.head || ex.deputy) && (
                <Rows
                  rows={[ex.head, ex.deputy]
                    .filter((o) => !!o)
                    .map(
                      (o) =>
                        [
                          o.title[lang],
                          o.party ? (
                            <Holder
                              data={data}
                              name={o.name}
                              party={o.party}
                              note=""
                              lang={lang}
                            />
                          ) : (
                            <PersonName name={o.name} lang={lang} />
                          ),
                        ] as [string, ReactNode],
                    )}
                />
              )}
              {ex.ministers.length > 0 && (
                <MinisterList
                  ministers={ex.ministers}
                  lang={lang}
                  holder={
                    ex.ministers.some((m) => m.party)
                      ? (m) => (
                          <Holder
                            data={data}
                            name={m.name}
                            party={m.party}
                            note={t("nonPartisan", lang)}
                            lang={lang}
                          />
                        )
                      : undefined
                  }
                />
              )}
              {ex.notes && (
                <Paragraphs
                  text={ex.notes[lang]}
                  className="mt-2 text-[12.5px] leading-relaxed text-muted"
                />
              )}
            </>
          )}
        </Branch>
      )}
      {leg && (
        <Branch label={t("legislature", lang)}>
          {"none" in leg ? (
            <Without text={leg.none} lang={lang} />
          ) : (
            <FixedLegislatureView leg={leg} lang={lang} />
          )}
        </Branch>
      )}
      {ju && (
        <Branch label={t("judiciary", lang)}>
          {"none" in ju ? (
            <Without text={ju.none} lang={lang} />
          ) : (
            <CourtBody court={ju} lang={lang} />
          )}
        </Branch>
      )}
      {entity.offices?.length ? (
        <Branch label={t("keyOffices", lang)}>
          <OfficeRows list={entity.offices} lang={lang} />
        </Branch>
      ) : null}
    </Section>
  );
}

function RelationsSection({
  data,
  facts,
  lang,
}: {
  data: AtlasData;
  facts: NationFacts;
  lang: Lang;
}) {
  const rows: [StringKey, string[] | undefined, string][] = [
    ["nationAllies", facts.allies, "#10b981"],
    ["rivals", facts.rivals, "#f43f5e"],
    ["partyBackers", facts.backers, "#8b5cf6"],
  ];
  if (!rows.some(([, ids]) => ids?.length)) return null;
  return (
    <Section title={t("relations", lang)}>
      {rows.map(([key, ids, tone]) =>
        ids?.length ? (
          <Sub key={key} label={t(key, lang)}>
            <Chips>
              {ids.map((id) => (
                <StateChip
                  key={id}
                  data={data}
                  id={id}
                  lang={lang}
                  tone={tone}
                />
              ))}
            </Chips>
          </Sub>
        ) : null,
      )}
    </Section>
  );
}

/** Generic service branches (the forces' own names are proper nouns in the data). */
const FORCE_BRANCH: Record<ForceBranch, { zh: string; en: string }> = {
  army: { zh: "陆军", en: "Army" },
  navy: { zh: "海军", en: "Navy" },
  air_force: { zh: "空军", en: "Air Force" },
  marines: { zh: "海军陆战队", en: "Marines" },
  coast_guard: { zh: "海岸警卫队", en: "Coast Guard" },
  air_defence: { zh: "防空部队", en: "Air Defence" },
  special_forces: { zh: "特种部队", en: "Special Forces" },
  gendarmerie: { zh: "宪兵", en: "Gendarmerie" },
  border_guard: { zh: "边防部队", en: "Border Guard" },
  paramilitary: { zh: "准军事部队", en: "Paramilitary" },
  militia: { zh: "民兵", en: "Militia" },
  guard: { zh: "警卫部队", en: "Guard" },
  peacekeepers: { zh: "维和部队", en: "Peacekeepers" },
  private_military: { zh: "私营军事部队", en: "Private Military" },
  police: { zh: "警察", en: "Police" },
  rocket_force: { zh: "火箭军", en: "Rocket Force" },
  space_force: { zh: "太空军", en: "Space Force" },
  cyber_force: { zh: "网络空间部队", en: "Cyberspace Force" },
};

function ArmedForces({
  facts,
  lang,
  accent,
  links = {},
}: {
  facts: NationFacts;
  lang: Lang;
  accent: string;
  /** M229: each force's Chinese name to its force card, where it has one. */
  links?: Record<string, string>;
}) {
  const m = facts.military;
  const select = useAtlas((s) => s.select);
  return (
    <Section title={t("military", lang)}>
      <div className="mb-3.5 flex items-center gap-3">
        <div className="flex items-end gap-1" aria-label={`${m.strength} / 5`}>
          {[1, 2, 3, 4, 5].map((i) => (
            <motion.span
              key={i}
              className="w-2.5 rounded-sm"
              style={{
                background: i <= m.strength ? accent : "var(--ui-hover)",
              }}
              initial={{ height: 0 }}
              animate={{ height: 6 + i * 4 }}
              transition={{ duration: 0.4, delay: 0.05 * i }}
            />
          ))}
        </div>
        <div>
          <div className="text-[11px] text-muted">{t("strength", lang)}</div>
          <div className="text-[14px] font-semibold text-ink">
            {STRENGTH[m.strength - 1][lang]}
          </div>
        </div>
      </div>
      <Rows
        rows={[
          [t("active", lang), people(m.active, lang)],
          [t("reserve", lang), people(m.reserve, lang)],
          ...(m.budget_gdp
            ? ([
                [t("budget", lang), `${formatNumber(m.budget_gdp, lang, 1)}%`],
              ] as [string, ReactNode][])
            : []),
          ...(m.service
            ? ([[t("service", lang), m.service[lang]]] as [string, ReactNode][])
            : []),
          [
            t("forces", lang),
            m.forces.length ? (
              <span key="f" className="flex flex-col gap-1.5">
                {m.forces.map((f) => (
                  <span key={f.names.en} className="flex flex-col gap-1">
                    <span className="font-medium text-ink">
                      {links[f.names.zh] ? (
                        <button onClick={() => select(links[f.names.zh])} className="text-left underline decoration-dotted underline-offset-2 hover:text-accent">
                          {f.names[lang]}
                        </button>
                      ) : (
                        f.names[lang]
                      )}
                    </span>
                    <span className="flex flex-wrap gap-1">
                      {f.branches.map((b) => (
                        <span
                          key={b}
                          className="rounded-md bg-hover px-1.5 py-px text-[12px]"
                        >
                          {FORCE_BRANCH[b][lang]}
                        </span>
                      ))}
                    </span>
                  </span>
                ))}
              </span>
            ) : (
              t("noForces", lang)
            ),
          ],
          [t("militaryEquipment", lang), m.equipment[lang]],
        ]}
      />
    </Section>
  );
}

/** M229: a state's top-level forces with a card, by Chinese name. */
function forceLinks(data: AtlasData, state: string): Record<string, string> {
  const out: Record<string, string> = {};
  for (const e of Object.values(data.entities)) if (e.kind === "force" && e.state === state && !e.force?.parent) out[e.names.zh] = e.id;
  return out;
}

function WarsSection({ facts, lang }: { facts: NationFacts; lang: Lang }) {
  if (!facts.wars?.length) return null;
  return (
    <Section title={t("wars", lang)}>
      <ul className="space-y-2">
        {facts.wars.map((w) => (
          <li
            key={w.names.en}
            className="rounded-xl border border-line px-3 py-2"
          >
            <div className="flex items-start gap-2">
              <span className="flex-1 text-[13px] font-medium text-ink">
                {w.names[lang]}
              </span>
              <span
                className={clsx(
                  "shrink-0 rounded-lg px-1.5 py-px text-[10.5px] leading-tight font-semibold",
                  WAR_STATUS[w.status].className,
                )}
              >
                {WAR_STATUS[w.status].label[lang]}
              </span>
            </div>
            <p className="mt-0.5 text-[12px] text-muted">{w.role[lang]}</p>
          </li>
        ))}
      </ul>
    </Section>
  );
}

function Tile({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: string;
}) {
  return (
    <div
      className="rounded-2xl border px-3 py-2"
      style={{
        borderColor: `color-mix(in srgb, ${tone} 25%, transparent)`,
        background: `color-mix(in srgb, ${tone} 7%, transparent)`,
      }}
    >
      <div className="text-[11px] text-muted">{label}</div>
      <div className="mt-0.5 text-[17px] font-semibold text-ink tabular-nums">
        {value}
      </div>
    </div>
  );
}

function RefugeeSection({ facts, lang }: { facts: NationFacts; lang: Lang }) {
  const r = facts.refugees;
  return (
    <Section title={t("refugees", lang)}>
      <div className="grid grid-cols-2 gap-2">
        <Tile
          label={t("hosted", lang)}
          value={people(r.hosted, lang)}
          tone="#0ea5e9"
        />
        <Tile
          label={t("abroad", lang)}
          value={people(r.abroad, lang)}
          tone="#f59e0b"
        />
      </div>
    </Section>
  );
}

/** Faiths by share, largest first; a faith without a colour of its own takes a tone of the accent by rank. */
function ReligionSection({
  religion,
  lang,
  accent,
}: {
  religion: Faith[];
  lang: Lang;
  accent: string;
}) {
  const parts = [...religion]
    .sort((a, b) => b.share - a.share)
    .map((p, i) => ({
      label: p.names[lang],
      value: p.share,
      color:
        p.color ??
        `color-mix(in srgb, ${accent} ${[100, 62, 36, 20][i % 4]}%, var(--ui-hover))`,
    }));
  return (
    <Section title={t("religion", lang)}>
      <ShareBar parts={parts} accent={accent} barClassName="h-2.5" />
    </Section>
  );
}

const freedomTone = (v: number) =>
  v < 30 ? "#f43f5e" : v < 60 ? "#f59e0b" : "#10b981";

function FreedomSection({ facts, lang }: { facts: NationFacts; lang: Lang }) {
  const keys = ["political", "civil", "press", "economic"] as const;
  const fr = facts.freedom;
  if (!fr) return null;
  return (
    <Section title={t("freedom", lang)}>
      <ShareRows
        rows={keys.map((k) => ({
          label: t(k, lang),
          value: fr[k],
          color: freedomTone(fr[k]),
        }))}
        unit=""
        gridClassName="grid-cols-[5.5rem_1fr_2rem]"
      />
      <p className="mt-2 text-[11px] text-faint">{t("freedomNote", lang)}</p>
    </Section>
  );
}

function SymbolsSection({ facts, lang }: { facts: NationFacts; lang: Lang }) {
  const s = facts.symbols;
  return (
    <Section title={t("national", lang)}>
      <Rows
        rows={[
          [t("anthem", lang), s.anthem[lang]],
          [t("flower", lang), s.flower[lang]],
          [t("animal", lang), s.animal[lang]],
        ]}
      />
    </Section>
  );
}

function CultureSection({ facts, lang }: { facts: NationFacts; lang: Lang }) {
  const c = facts.culture;
  const keys = (["holiday", "dish", "sport"] as const).filter((k) => c?.[k]);
  if (!c || !keys.length) return null;
  return (
    <Section title={t("culture", lang)}>
      <Rows
        rows={keys.map((k) => [t(k, lang), c[k]![lang]] as [string, ReactNode])}
      />
    </Section>
  );
}

const TRAVEL_TONES = ["#10b981", "#f59e0b", "#f97316", "#f43f5e"];

function TravelSection({ facts, lang }: { facts: NationFacts; lang: Lang }) {
  const tr = facts.travel;
  if (!tr) return null;
  const tone = TRAVEL_TONES[tr.level - 1];
  return (
    <Section title={t("travel", lang)}>
      <span
        className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[12px] font-medium"
        style={{
          color: tone,
          background: `color-mix(in srgb, ${tone} 12%, transparent)`,
        }}
      >
        <span className="size-2 rounded-full" style={{ background: tone }} />
        {t(`travel${tr.level}`, lang)}
      </span>
      <p className="mt-2 text-[12.5px] leading-relaxed text-muted">
        {tr.note[lang]}
      </p>
    </Section>
  );
}

function FactsSection({ facts, lang }: { facts: NationFacts; lang: Lang }) {
  const f = facts.facts;
  return (
    <Section title={t("basicFacts", lang)}>
      <Rows
        rows={[
          [t("currency", lang), `${f.currency[lang]} (${f.currency_code})`],
          [t("timeZone", lang), f.time_zone],
          [t("countryCallingCode", lang), f.calling_code],
          [
            t("tld", lang),
            <span key="t" className="font-mono text-[12.5px]">
              {f.tld}
            </span>,
          ],
          [
            t("driving", lang),
            t(f.driving === "left" ? "driveLeft" : "driveRight", lang),
          ],
        ]}
      />
    </Section>
  );
}

const SYMBOL_KEYS = ["anthem", "flower", "tree", "animal", "bird"] as const;
const SYMBOL_NAMES: Record<(typeof SYMBOL_KEYS)[number], Localized> = {
  anthem: { zh: "歌", en: "anthem" },
  flower: { zh: "花", en: "flower" },
  tree: { zh: "树", en: "tree" },
  animal: { zh: "动物", en: "animal" },
  bird: { zh: "鸟", en: "bird" },
};

/** A territory's or city's emblems, named as such places name them: 区花 in a Chinese territory, 州花 in a
 * state, 市花 in a city. */
export function LocalSymbolsSection({
  entity,
  lang,
}: {
  entity: Entity;
  lang: Lang;
}) {
  const s = entity.symbols;
  if (!s) return null;
  const level: Localized =
    entity.subtype !== "dependency"
      ? { zh: "市", en: "City" }
      : entity.parent === "country:US"
        ? { zh: "州", en: "State" }
        : { zh: "区", en: "Territorial" };
  return (
    <Section title={t("emblems", lang)}>
      <Rows
        rows={SYMBOL_KEYS.filter((k) => s[k]).map(
          (k) =>
            [
              lang === "zh"
                ? level.zh + SYMBOL_NAMES[k].zh
                : `${level.en} ${SYMBOL_NAMES[k].en}`,
              s[k]![lang],
            ] as [string, ReactNode],
        )}
      />
    </Section>
  );
}

function LocalFactsSection({ entity, lang }: { entity: Entity; lang: Lang }) {
  const f = entity.facts;
  if (!f) return null;
  return (
    <Section title={t("basicFacts", lang)}>
      <Rows
        rows={[
          ...(f.time_zone
            ? [[t("timeZone", lang), f.time_zone] as [string, ReactNode]]
            : []),
          ...(f.calling_code
            ? [[t("callingCode", lang), f.calling_code] as [string, ReactNode]]
            : []),
          ...(f.driving
            ? [
                [
                  t("driving", lang),
                  t(f.driving === "left" ? "driveLeft" : "driveRight", lang),
                ] as [string, ReactNode],
              ]
            : []),
        ]}
      />
    </Section>
  );
}

/** Parts of the default card a grouped card reuses, placed in its groups. */
type SharedParts = {
  about: ReactNode;
  legislature: ReactNode;
  council: ReactNode;
  election: ReactNode;
  people: ReactNode;
  economy: ReactNode;
  climate: ReactNode;
  children: ReactNode;
  backed: ReactNode;
  flag: ReactNode;
  lineage: ReactNode;
  codes: ReactNode;
  parties: ReactNode;
  party: (part: PartyPart) => ReactNode;
  organization: ReactNode;
};

/** Every administrative division (country, territory, city, district), bloc and party comes in groups with jumps, in
 * the same order and with the same two heading levels; places and routes are one column. */
export function isGroupedCard(e: Entity) {
  return (
    !!e.nation ||
    e.kind === "bloc" ||
    e.kind === "party" ||
    e.kind === "division" ||
    e.kind === "organization"
  );
}

/** A territory's, city's or district's groups, in the order a nation's card uses (CIA World Factbook), without the
 * groups it has nothing for; cities and districts have no military and security group. */
function divisionGroups(
  entity: Entity,
  lang: Lang,
  accent: string,
  shared: SharedParts,
): GroupDef[] {
  return [
    {
      key: "overview",
      title: t("about", lang),
      body: shared.about,
      show: !!(entity.notes || entity.background),
    },
    {
      key: "politics",
      title: t("groupPolitics", lang),
      body: (
        <>
          {shared.legislature}
          {shared.council}
          {shared.election}
          {shared.parties}
          {shared.children}
        </>
      ),
      show: !!(
        entity.legislature ||
        entity.council ||
        entity.election ||
        entity.children?.length
      ),
    },
    {
      key: "society",
      title: t("groupSociety", lang),
      body: (
        <>
          {entity.religion && (
            <ReligionSection
              religion={entity.religion}
              lang={lang}
              accent={accent}
            />
          )}
          {shared.people}
        </>
      ),
      show: !!(entity.demographics || entity.religion),
    },
    {
      key: "economy",
      title: t("economyTitle", lang),
      body: shared.economy,
      show: !!entity.economy,
    },
    {
      key: "geography",
      title: t("groupGeography", lang),
      body: shared.climate,
      show: !!(entity.climate || entity.climate_notes),
    },
    {
      key: "symbols",
      title: t("symbols", lang),
      body: (
        <>
          {shared.flag}
          <LocalSymbolsSection entity={entity} lang={lang} />
        </>
      ),
      show: !!(entity.flag || entity.symbols),
    },
    {
      key: "facts",
      title: t("basicFacts", lang),
      body: (
        <>
          <LocalFactsSection entity={entity} lang={lang} />
          {shared.lineage}
          {shared.codes}
        </>
      ),
      show: !!(shared.codes || entity.parent || entity.facts),
    },
  ];
}

function partyGroups(
  entity: Entity,
  lang: Lang,
  shared: SharedParts,
): GroupDef[] {
  return [
    {
      key: "overview",
      title: t("about", lang),
      body: (
        <>
          {shared.party("profile")}
          {shared.about}
        </>
      ),
    },
    {
      key: "positions",
      title: t("groupPositions", lang),
      body: shared.party("positions"),
      show: !!(
        entity.axes ||
        entity.policies?.length ||
        entity.base ||
        entity.reunification ||
        entity.secession
      ),
    },
    {
      key: "organisation",
      title: t("organisation", lang),
      body: shared.party("organisation"),
      show: !!(
        entity.organs?.length ||
        entity.youth_wing ||
        entity.organisation ||
        entity.factions?.length ||
        (entity.branches?.length ?? 0) > 1
      ),
    },
    {
      key: "seats",
      title: t("groupSeatsOffices", lang),
      body: shared.party("seats"),
    },
    {
      key: "history",
      title: t("groupRelations", lang),
      body: shared.party("history"),
      show: !!(
        entity.history ||
        entity.allies?.length ||
        entity.backers?.length ||
        entity.international
      ),
    },
    {
      key: "symbols",
      title: t("symbols", lang),
      body: shared.flag,
      show: !!entity.flag,
    },
    {
      key: "facts",
      title: t("basicFacts", lang),
      body: shared.party("facts"),
      show: !!(entity.hq || entity.members),
    },
  ];
}

export function CardGroups({
  data,
  entity,
  lang,
  accent,
  shared,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
  accent: string;
  shared: SharedParts;
}) {
  const f = entity.nation;
  const groups: GroupDef[] = !f
    ? entity.kind === "bloc"
      ? entity.subtype === "international"
        ? internationalGroups(data, entity, lang, accent, shared)
        : blocGroups(data, entity, lang, accent, shared)
      : entity.kind === "organization"
        ? organizationGroups(data, entity, lang, shared)
        : entity.kind === "party"
          ? partyGroups(entity, lang, shared)
          : divisionGroups(entity, lang, accent, shared)
    : [
        {
          key: "overview",
          title: t("about", lang),
          body: (
            <>
              <IdentitySection
                data={data}
                entity={entity}
                facts={f}
                lang={lang}
              />
              {shared.about}
            </>
          ),
        },
        {
          key: "politics",
          title: t("groupPolitics", lang),
          body: (
            <>
              {entity.legislature ? (
                shared.legislature
              ) : (
                <GovernmentSection entity={entity} facts={f} lang={lang} />
              )}
              <NotApplicable
                entity={entity}
                field="elections"
                title={t("elections", lang)}
                lang={lang}
              />
              {shared.parties}
              <RelationsSection data={data} facts={f} lang={lang} />
              {shared.backed}
              {shared.children}
            </>
          ),
        },
        {
          key: "society",
          title: t("groupSociety", lang),
          body: (
            <>
              <ReligionSection
                religion={f.religion}
                lang={lang}
                accent={accent}
              />
              <FreedomSection facts={f} lang={lang} />
              <CultureSection facts={f} lang={lang} />
              {shared.people}
              <RefugeeSection facts={f} lang={lang} />
            </>
          ),
        },
        {
          key: "economy",
          title: t("economyTitle", lang),
          body: shared.economy,
        },
        {
          key: "military",
          title: t("groupMilitary", lang),
          body: (
            <>
              <ArmedForces facts={f} lang={lang} accent={accent} links={forceLinks(data, entity.id)} />
              <WarsSection facts={f} lang={lang} />
            </>
          ),
        },
        {
          key: "geography",
          title: t("groupGeography", lang),
          body: shared.climate,
        },
        {
          key: "symbols",
          title: t("symbols", lang),
          body: (
            <>
              {shared.flag}
              <SymbolsSection facts={f} lang={lang} />
            </>
          ),
        },
        {
          key: "facts",
          title: t("basicFacts", lang),
          body: (
            <>
              <FactsSection facts={f} lang={lang} />
              <TravelSection facts={f} lang={lang} />
              {shared.lineage}
              {shared.codes}
            </>
          ),
        },
      ];
  return <Groups groups={groups} accent={accent} />;
}

function MemberList({
  data,
  ids,
  leader,
  lang,
}: {
  data: AtlasData;
  ids: string[];
  leader?: string;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const members = ids
    .map((id) => data.entities[id])
    .filter((e): e is Entity => !!e)
    .sort(
      (a, b) =>
        Number(b.id === leader) - Number(a.id === leader) ||
        (b.population ?? 0) - (a.population ?? 0),
    );
  const max = Math.max(...members.map((m) => m.population ?? 0), 1);
  return (
    <ul className="-mx-2 space-y-0.5">
      {members.map((m) => (
        <li key={m.id}>
          <button
            onClick={() => select(m.id)}
            className="group w-full rounded-lg px-2 py-1.5 text-left hover:bg-hover"
          >
            <div className="flex items-center gap-2">
              {hasEmblem(m) && (
                <Emblem
                  entity={m}
                  size={22}
                  className="-my-0.5 shrink-0 transition-transform group-hover:scale-110"
                />
              )}
              <span className="min-w-0 flex-1 break-words text-[13px] leading-snug text-ink">
                {displayName(m, lang)}
              </span>
              {m.nation?.bloc_role && (
                <span className="shrink-0 text-[11px] text-faint">
                  {m.nation.bloc_role[lang]}
                </span>
              )}
              {m.population ? (
                <span className="text-[12px] text-muted tabular-nums">
                  {formatPopulation(m.population, lang)}
                </span>
              ) : null}
            </div>
            {m.population ? (
              <div className="mt-1 ml-[30px] h-1 overflow-hidden rounded-full bg-hover">
                <div
                  className="h-full rounded-full opacity-80"
                  style={{
                    width: `${(100 * m.population) / max}%`,
                    background: m.color,
                  }}
                />
              </div>
            ) : null}
          </button>
        </li>
      ))}
    </ul>
  );
}

function blocGroups(
  data: AtlasData,
  entity: Entity,
  lang: Lang,
  accent: string,
  shared: SharedParts,
): GroupDef[] {
  const ids = entity.member_nations ?? [];
  const members = ids
    .map((id) => data.entities[id])
    .filter((e): e is Entity => !!e);
  const area = members.reduce((a, m) => a + (m.area_km2 ?? 0), 0);
  const troops = members.reduce(
    (a, m) => a + (m.nation?.military.active ?? 0),
    0,
  );
  const leader = entity.leader_nation
    ? data.entities[entity.leader_nation]
    : undefined;
  return [
    {
      key: "overview",
      title: t("about", lang),
      body: (
        <>
          <Section title={t("doctrine", lang)}>
            <div className="grid grid-cols-3 gap-2">
              <Tile
                label={t("memberCount", lang)}
                value={String(members.length)}
                tone={accent}
              />
              <Tile
                label={t("area", lang)}
                value={`${formatNumber(Math.round(area / 1000), lang)}k km²`}
                tone={accent}
              />
              <Tile
                label={t("troops", lang)}
                value={formatPopulation(troops, lang)}
                tone={accent}
              />
            </div>
            {entity.doctrine && (
              <p className="mt-3 text-[13.5px] leading-relaxed text-ink">
                {entity.doctrine[lang]}
              </p>
            )}
            {entity.motto && (
              <p className="mt-2 text-[13px] text-muted">
                {t("motto", lang)} ·{" "}
                <span className="italic text-ink">{entity.motto[lang]}</span>
              </p>
            )}
            {leader && (
              <div className="mt-3 flex items-center gap-2 text-[13px]">
                <span className="text-muted">{t("leaderNation", lang)}</span>
                <StateChip
                  data={data}
                  id={leader.id}
                  lang={lang}
                  tone={accent}
                />
              </div>
            )}
          </Section>
          {shared.about}
        </>
      ),
    },
    {
      key: "members",
      title: `${t("groupMembers", lang)} · ${members.length}`,
      body: (
        <Section>
          <MemberList
            data={data}
            ids={ids}
            leader={entity.leader_nation}
            lang={lang}
          />
        </Section>
      ),
    },
  ];
}

/** A party international's card (M196): what it stands for, then its members by standing. */
function internationalGroups(
  data: AtlasData,
  entity: Entity,
  lang: Lang,
  accent: string,
  shared: SharedParts,
): GroupDef[] {
  const members = entity.member_parties ?? [];
  const full = members.filter((m) => m.status === "member").length;
  const homes = new Set(
    members
      .filter((m) => m.status === "member")
      .map((m) => data.entities[m.id]?.home)
      .filter(Boolean),
  );
  const rows: [string, ReactNode][] = [
    ...(entity.founded
      ? [[t("orgFounded", lang), String(entity.founded)] as [string, ReactNode]]
      : []),
    ...(entity.head
      ? [
          [entity.head.title[lang], <PersonName name={entity.head.name} lang={lang} />] as [
            string,
            ReactNode,
          ],
        ]
      : []),
    ...(entity.hq
      ? [
          [
            t("orgHq", lang),
            data.entities[entity.hq]
              ? shortName(data.entities[entity.hq], lang)
              : "",
          ] as [string, ReactNode],
        ]
      : []),
  ];
  return [
    {
      key: "overview",
      title: t("about", lang),
      body: (
        <>
          <Section title={t("internationalKind", lang)}>
            <div className="grid grid-cols-2 gap-2">
              <Tile
                label={t("intlMember", lang)}
                value={String(full)}
                tone={accent}
              />
              <Tile
                label={t("intlStates", lang)}
                value={String(homes.size)}
                tone={accent}
              />
            </div>
            {entity.doctrine && (
              <p className="mt-3 text-[13.5px] leading-relaxed text-ink">
                {entity.doctrine[lang]}
              </p>
            )}
            {entity.motto && (
              <p className="mt-2 text-[13px] text-muted">
                {t("motto", lang)} ·{" "}
                <span className="italic text-ink">{entity.motto[lang]}</span>
              </p>
            )}
            {rows.length > 0 && (
              <div className="mt-3">
                <Rows rows={rows} ddClassName="text-ink" />
              </div>
            )}
          </Section>
          {shared.about}
        </>
      ),
    },
    {
      key: "members",
      title: `${t("groupMembers", lang)} · ${members.length}`,
      body: <InternationalMembers data={data} entity={entity} lang={lang} />,
    },
    {
      key: "history",
      title: t("history", lang),
      body: entity.history ? (
        <Section>
          <Paragraphs
            text={entity.history[lang]}
            className="text-[13px] leading-relaxed text-ink"
          />
        </Section>
      ) : null,
      show: !!entity.history,
    },
    {
      key: "symbols",
      title: t("symbols", lang),
      body: shared.flag,
      show: !!entity.flag,
    },
  ];
}

/** An organisation's card (M197), in the order a party's uses: who it is, how it is organised, whom it stands with. */
function organizationGroups(
  data: AtlasData,
  entity: Entity,
  lang: Lang,
  shared: SharedParts,
): GroupDef[] {
  return [
    {
      key: "overview",
      title: t("about", lang),
      body: (
        <>
          {shared.organization}
          {shared.about}
        </>
      ),
    },
    {
      key: "organisation",
      title: t("organisation", lang),
      body: (
        <>
          <OrgansSection entity={entity} lang={lang} />
          <OrgProfileSection entity={entity} lang={lang} />
          <OrgUnitsSection data={data} entity={entity} lang={lang} />
        </>
      ),
      show: !!(
        entity.organs?.length ||
        entity.officers?.length ||
        entity.profile?.length ||
        entity.units?.length
      ),
    },
    {
      key: "history",
      title: t("groupRelations", lang),
      body: (
        <>
          <InternationalSection data={data} entity={entity} lang={lang} />
          {entity.history && (
            <Section title={t("history", lang)}>
              <Paragraphs
                text={entity.history[lang]}
                className="text-[13px] leading-relaxed text-ink"
              />
            </Section>
          )}
        </>
      ),
      show: !!(entity.history || entity.international),
    },
    {
      key: "symbols",
      title: t("symbols", lang),
      body: shared.flag,
      show: !!entity.flag,
    },
  ];
}

/** Countries: the island nations they back, grouped by bloc. */
export function BackedSection({
  data,
  entity,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
}) {
  const ids = isRegistryCountry(entity) ? (entity.member_nations ?? []) : [];
  if (!ids.length) return null;
  const byBloc = new Map<string, string[]>();
  for (const id of ids) {
    const b = data.entities[id]?.nation?.bloc ?? "";
    byBloc.set(b, [...(byBloc.get(b) ?? []), id]);
  }
  return (
    <Section title={t("backedNations", lang)}>
      <p className="mb-2.5 text-[12px] text-faint">{t("backedNote", lang)}</p>
      {[...byBloc].map(([b, list]) => {
        const bloc = data.entities[b];
        return (
          <Sub
            key={b}
            label={bloc ? displayName(bloc, lang) : t("neutral", lang)}
          >
            <Chips>
              {list.map((id) => (
                <StateChip
                  key={id}
                  data={data}
                  id={id}
                  lang={lang}
                  tone={bloc?.color}
                />
              ))}
            </Chips>
          </Sub>
        );
      })}
    </Section>
  );
}
