import clsx from "clsx";
import { ChevronDown, ChevronRight } from "lucide-react";
import { motion } from "motion/react";
import { Fragment, useContext, useMemo, useState, type ReactNode } from "react";
import {
  displayName,
  formatNumber,
  shortName,
  t,
  type StringKey,
} from "../lib/i18n";
import {
  governmentSeats,
  majority,
  PARTY_AXES,
  SYSTEM_NAMES,
  systemText,
} from "../lib/politics";
import type {
  AtlasData,
  Chamber,
  ChamberBasis,
  Entity,
  FixedChamber,
  FixedLegislature,
  Lang,
  Legislature,
  Localized,
  Officeholder,
  Seating,
} from "../lib/types";
import { useAtlas } from "../store";
import {
  EntityLink,
  GroupTitle,
  Paragraphs,
  OwnerPath,
  Rows,
  Section,
  Sub,
  useCardOpen,
} from "./CardParts";
import { Emblem, hasEmblem } from "./Emblem";
import { LinkedText } from "./LinkedText";
import { PersonList, PersonName } from "./Person";
import { Hemicycle } from "./Hemicycle";
import {
  DepartmentsSection,
  InternationalSection,
  OfficesHeldSection,
  OrgansSection,
} from "./PartyOrg";

const COUNCILS_SHOWN = 6;
/** Parties with no seat are listed one by one from this share of the vote (%); the rest share a line. */
const MINOR_VOTE = 3;
const pct = (v: number, lang: Lang) => `${formatNumber(v, lang, 1)}%`;

function PartyChip({ party, lang }: { party: Entity; lang: Lang }) {
  const select = useAtlas((s) => s.select);
  return (
    <button
      onClick={() => select(party.id)}
      className="inline-flex max-w-full items-center gap-1.5 rounded-xl border px-2 py-px text-left text-[12px] leading-snug text-ink transition-colors hover:bg-hover"
      style={{
        borderColor: `color-mix(in srgb, ${party.color} 40%, transparent)`,
        background: `color-mix(in srgb, ${party.color} 10%, transparent)`,
      }}
    >
      <span
        className="size-2 shrink-0 rounded-full"
        style={{ background: party.color }}
      />
      <span className="min-w-0 break-words">{shortName(party, lang)}</span>
    </button>
  );
}

function Tag({
  tone,
  children,
}: {
  tone: "gov" | "mayor" | "plain";
  children: ReactNode;
}) {
  return (
    <span
      className={clsx(
        "shrink-0 rounded-lg px-1.5 py-px text-[10px] leading-tight font-semibold",
        tone === "gov"
          ? "bg-emerald-500/15 text-emerald-500"
          : tone === "mayor"
            ? "bg-amber-400/15 text-amber-500"
            : "bg-hover text-muted",
      )}
    >
      {children}
    </span>
  );
}

/** Standings in the order the parties of a place are listed, those in power first. */
const STANDING_ORDER: NonNullable<Entity["standing"]>[] = [
  "lead",
  "coalition",
  "majority",
  "allied",
  "opposition",
  "extra",
  "illegal",
];
const STANDING_TONES: Partial<
  Record<NonNullable<Entity["standing"]>, "gov" | "mayor" | "plain">
> = { lead: "gov", coalition: "gov", allied: "gov", majority: "gov" };

/** Every party of a country, territory or state, with where it stands there, folded until opened: the
 * parties standing in a territory's election, or a fixed-chamber state's parties with and without seats.
 * A country with no party cards of its own (China, the United States) lists its chamber's groups. */
export function PartiesSection({
  data,
  entity,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const [open, setOpen] = useCardOpen("parties");
  const L = entity.legislature;
  const parties = Object.values(data.entities).filter(
    (p) => p.kind === "party" && p.territories?.includes(entity.id),
  );
  const groups =
    entity.nation?.legislature && "groups" in entity.nation.legislature
      ? entity.nation.legislature.groups
      : [];
  type Row = {
    key: string;
    party?: Entity;
    name: string;
    color: string;
    family?: string;
    standing?: NonNullable<Entity["standing"]>;
    seats: number;
  };
  let rows: Row[];
  if (parties.length) {
    rows = parties.map((p) => {
      const won =
        L?.parties.find((x) => x.id === p.id)?.seats ??
        p.seats
          ?.filter((x) => x.at === entity.id)
          .reduce((a, x) => a + x.seats, 0) ??
        0;
      const standing: Row["standing"] = L
        ? L.head.party === p.id
          ? "lead"
          : L.government.includes(p.id)
            ? "coalition"
            : won
              ? "opposition"
              : "extra"
        : p.standing;
      return {
        key: p.id,
        party: p,
        name: displayName(p, lang),
        color: p.color ?? NON_PARTISAN,
        family: p.family?.[lang],
        standing,
        seats: won,
      };
    });
  } else {
    rows = groups.map((g) => ({
      key: g.names.en,
      name: g.names[lang],
      color: g.color,
      seats: g.seats,
    }));
  }
  if (!rows.length) return null;
  rows.sort(
    (a, b) =>
      STANDING_ORDER.indexOf(a.standing ?? "extra") -
        STANDING_ORDER.indexOf(b.standing ?? "extra") || b.seats - a.seats,
  );
  return (
    <Section title={t("partiesTitle", lang)}>
      <button
        onClick={() => setOpen(!open)}
        className="-mx-2 flex w-[calc(100%+1rem)] items-center gap-1.5 rounded-lg px-2 py-1 text-left text-[12.5px] text-muted hover:bg-hover hover:text-ink"
        aria-expanded={open}
      >
        <ChevronRight
          className={clsx("size-3.5 transition-transform", open && "rotate-90")}
        />
        {open
          ? t("hideParties", lang)
          : `${t("showParties", lang)} · ${rows.length}`}
      </button>
      {open && (
        <ul className="-mx-2 mt-1.5">
          {rows.map((r) => {
            const cells = (
              <>
                <span
                  className="mt-[5px] size-2.5 shrink-0 rounded-full"
                  style={{ background: r.color }}
                />
                <span className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-0.5 leading-snug">
                  <span className="text-ink">{r.name}</span>
                  {r.standing && (
                    <Tag tone={STANDING_TONES[r.standing] ?? "plain"}>
                      {t(STANDING_KEYS[r.standing], lang)}
                    </Tag>
                  )}
                  {r.family && (
                    <span className="text-[11px] text-faint">{r.family}</span>
                  )}
                </span>
                <span className="text-right text-faint tabular-nums">
                  {r.seats ? `${r.seats} ${t("seatsUnit", lang)}` : "—"}
                </span>
              </>
            );
            const row =
              "grid w-full grid-cols-[auto_1fr_auto] items-start gap-2 rounded-lg px-2 py-[5px] text-left text-[12.5px]";
            return (
              <li key={r.key}>
                {r.party ? (
                  <button
                    onClick={() => select(r.party!.id)}
                    className={clsx(row, "hover:bg-hover")}
                  >
                    {cells}
                  </button>
                ) : (
                  <div className={row}>{cells}</div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </Section>
  );
}

/** How a further chamber is filled (M181). */
const BASIS_NAMES: Record<ChamberBasis, Localized> = {
  elected: { zh: "选举产生", en: "Elected" },
  delegated: { zh: "各单位派代表", en: "Delegated by the units" },
  appointed: { zh: "任命", en: "Appointed" },
  hereditary: { zh: "世袭", en: "Hereditary" },
  ex_officio: { zh: "当然议员", en: "Ex officio" },
  sortition: { zh: "抽签产生", en: "Chosen by lot" },
  corporate: { zh: "按行业和团体选出", en: "Chosen by trades and bodies" },
  mixed: { zh: "多种方式产生", en: "Filled several ways" },
};

/** A chamber of fixed seats: its seating, its groups and, for a further chamber, how it is filled and what it may do. */
function FixedChamberView({
  leg,
  lang,
}: {
  leg: FixedChamber;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const seats = useMemo(
    () =>
      leg.groups.map((g, i) => ({
        id: `g${i}`,
        seats: g.seats,
        color: g.color,
        order: i,
      })),
    [leg],
  );
  return (
    <>
      <BodyName
        name={leg.names[lang]}
        sub={[
          leg.basis && BASIS_NAMES[leg.basis][lang],
          `${leg.seats} ${t("seatsUnit", lang)}`,
        ]
          .filter(Boolean)
          .join(" · ")}
      />
      <div className="mx-auto max-w-[300px]">
        <Hemicycle parties={seats} total={leg.seats} lang={lang} />
      </div>
      <ul className="mt-3 -mx-2">
        {leg.groups.map((g) => {
          const cells = (
            <>
              <span
                className="size-2.5 rounded-sm"
                style={{ background: g.color }}
              />
              <span className="min-w-0 break-words leading-snug text-ink">
                {g.names[lang]}
              </span>
              <span className="text-ink tabular-nums">{g.seats}</span>
              <span className="text-right text-faint tabular-nums">
                {Math.round((100 * g.seats) / leg.seats)}%
              </span>
            </>
          );
          const row =
            "grid w-full grid-cols-[auto_1fr_auto_2.75rem] items-center gap-2 rounded-lg px-2 py-1 text-left text-[12.5px]";
          return (
            <li key={g.names.en}>
              {g.party ? (
                <button
                  onClick={() => select(g.party!)}
                  className={clsx(row, "hover:bg-hover")}
                >
                  {cells}
                </button>
              ) : (
                <div className={row}>{cells}</div>
              )}
            </li>
          );
        })}
      </ul>
      {leg.powers && (
        <p className="mt-2.5 text-[12.5px] leading-relaxed text-muted">
          {leg.powers[lang]}
        </p>
      )}
      {(leg.notes || !leg.basis) && (
        <p className="mt-2.5 text-[12px] text-faint">
          {leg.notes?.[lang] ?? t("fixedSeats", lang)}
        </p>
      )}
    </>
  );
}

/** A legislature's further chambers, one under another, and how the chambers settle a disagreement. */
function FurtherChambers({
  chambers,
  relations,
  lang,
}: {
  chambers?: FixedChamber[];
  relations?: Localized;
  lang: Lang;
}) {
  return (
    <>
      {(chambers ?? []).map((c) => (
        <div key={c.names.en} className="mt-5">
          <FixedChamberView leg={c} lang={lang} />
        </div>
      ))}
      {relations && (
        <p className="mt-3 text-[12.5px] leading-relaxed text-muted">
          {relations[lang]}
        </p>
      )}
    </>
  );
}

export function FixedLegislatureView({
  leg,
  lang,
}: {
  leg: FixedLegislature;
  lang: Lang;
}) {
  return (
    <>
      <FixedChamberView leg={leg} lang={lang} />
      <FurtherChambers
        chambers={leg.chambers}
        relations={leg.relations}
        lang={lang}
      />
    </>
  );
}

/** One branch of government under its own heading, ruled off across the card from the branch above. In a
 * card group the branch is a second-level heading, the same as a section's. */
export function Branch({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  const group = useContext(GroupTitle);
  return (
    <div className="-mx-5 mt-4 border-t border-line px-5 pt-4 first:mt-0 first:border-t-0 first:pt-0">
      <h4
        className={clsx(
          "mb-2.5",
          group !== null
            ? "text-[13px] font-medium text-muted"
            : "text-[11.5px] font-semibold text-muted",
        )}
      >
        {label}
      </h4>
      {children}
    </div>
  );
}

/** The formal name of a body, given room of its own above what it does. */
export function BodyName({ name, sub }: { name: string; sub?: string }) {
  return (
    <div className="mb-2.5">
      <p className="text-[14.5px] leading-snug font-semibold text-ink text-balance">
        {name}
      </p>
      {sub && <p className="mt-0.5 text-[12px] text-muted">{sub}</p>}
    </div>
  );
}

/** An officeholder's name, then their party (or a note such as who appointed them). */
export function Holder({
  data,
  name,
  party,
  note,
  lang,
}: {
  data: AtlasData;
  name: Localized;
  party?: string;
  note?: string;
  lang: Lang;
}) {
  const p = party ? data.entities[party] : undefined;
  return (
    <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
      <PersonName name={name} lang={lang} />
      {p ? (
        <PartyChip party={p} lang={lang} />
      ) : note ? (
        <Tag tone="plain">{note}</Tag>
      ) : null}
    </span>
  );
}

const holderRow = (
  data: AtlasData,
  title: Localized,
  h: { name: Localized; party?: string },
  lang: Lang,
  note?: string,
): [string, ReactNode] => [
  title[lang],
  <Holder data={data} name={h.name} party={h.party} note={note} lang={lang} />,
];

const NON_PARTISAN = "var(--ui-faint)";

/** The hemicycle and, under it, every party in the chamber; hovering a party lights its seats. */
function ChamberView({
  data,
  chamber,
  lang,
  note,
  govLabel,
}: {
  data: AtlasData;
  chamber: Seating;
  lang: Lang;
  note?: (id: string) => string | null;
  govLabel?: string;
}) {
  const select = useAtlas((s) => s.select);
  const [hover, setHover] = useState<string | null>(null);
  const seats = useMemo(
    () =>
      chamber.parties.map((p) => ({
        id: p.id,
        seats: p.seats,
        color: data.entities[p.id]?.color,
        order: data.entities[p.id]?.spectrum ?? 0,
      })),
    [data, chamber],
  );
  const listed = chamber.parties.filter((p) => p.seats || p.vote >= MINOR_VOTE);
  const rest = chamber.parties.filter((p) => !p.seats && p.vote < MINOR_VOTE);
  return (
    <>
      <Hemicycle
        parties={seats}
        total={chamber.seats}
        lang={lang}
        highlight={hover}
      />
      <div className="mt-2 grid grid-cols-[1fr_3.5rem_2rem] gap-2 px-2 text-[10.5px] text-faint">
        <span />
        <span className="text-right">{t("voteShare", lang)}</span>
        <span className="text-right">{t("seatsUnit", lang)}</span>
      </div>
      <ul className="-mx-2" onMouseLeave={() => setHover(null)}>
        {listed.map((p) => {
          const party = data.entities[p.id];
          if (!party) return null;
          const extra = note?.(p.id);
          return (
            <li key={p.id}>
              <button
                onClick={() => select(p.id)}
                onMouseEnter={() => setHover(p.seats ? p.id : null)}
                className={clsx(
                  "grid w-full grid-cols-[1fr_3.5rem_2rem] items-center gap-2 rounded-lg px-2 py-[5px] text-left text-[12.5px] hover:bg-hover",
                  !p.seats && "opacity-55",
                )}
              >
                <span className="flex min-w-0 items-start gap-2">
                  <span
                    className="mt-[5px] size-2.5 shrink-0 rounded-full"
                    style={{ background: party.color }}
                  />
                  <span className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-0.5 leading-snug">
                    <span className="text-ink">{displayName(party, lang)}</span>
                    {chamber.government.includes(p.id) && (
                      <Tag tone="gov">{govLabel ?? t("government", lang)}</Tag>
                    )}
                    {extra && (
                      <span className="text-[11px] whitespace-nowrap text-faint">
                        {extra}
                      </span>
                    )}
                  </span>
                </span>
                <span className="text-right text-muted tabular-nums">
                  {pct(p.vote, lang)}
                </span>
                <span className="text-right font-semibold text-ink tabular-nums">
                  {p.seats}
                </span>
              </button>
            </li>
          );
        })}
        {rest.length > 0 && (
          <li
            className="grid grid-cols-[1fr_3.5rem_2rem] items-center gap-2 px-2 py-[5px] text-[12px] text-faint"
            title={rest
              .map(
                (p) =>
                  data.entities[p.id] && shortName(data.entities[p.id], lang),
              )
              .join(lang === "zh" ? "、" : ", ")}
          >
            <span className="flex min-w-0 items-center gap-2">
              <span className="flex shrink-0 -space-x-1">
                {rest.slice(0, 4).map((p) => (
                  <span
                    key={p.id}
                    className="size-2.5 rounded-full ring-1 ring-white/70"
                    style={{ background: data.entities[p.id]?.color }}
                  />
                ))}
              </span>
              <span className="min-w-0 break-words">{`${t("otherParties", lang)} · ${rest.length}`}</span>
            </span>
            <span className="text-right tabular-nums">
              {pct(
                rest.reduce((a, p) => a + p.vote, 0),
                lang,
              )}
            </span>
            <span className="text-right tabular-nums">0</span>
          </li>
        )}
      </ul>
    </>
  );
}

/** An elected head's general election: their share, then who came second and theirs. */
function runoffRow(
  data: AtlasData,
  h: Chamber["head"],
  lang: Lang,
): [string, ReactNode][] {
  const r = h.runner_up;
  const p = r && data.entities[r.party];
  if (h.vote === undefined || !r) return [];
  return [
    [
      t("generalElection", lang),
      <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <span className="font-semibold text-ink tabular-nums">
          {pct(h.vote, lang)}
        </span>
        <span className="text-faint">{t("versus", lang)}</span>
        {r.name && <PersonName name={r.name} lang={lang} />}
        {p && <PartyChip party={p} lang={lang} />}
        <span className="text-muted tabular-nums">{pct(r.vote, lang)}</span>
      </span>,
    ],
  ];
}

/** The rows under a chamber: its speaker, who holds the majority and what that takes. */
function seatingRows(
  data: AtlasData,
  c: Seating,
  lang: Lang,
  elected: boolean,
): [string, ReactNode][] {
  return [
    holderRow(data, c.speaker.title, c.speaker, lang),
    governmentRow(
      data,
      c,
      lang,
      elected ? t("majorityParty", lang) : undefined,
    ),
    [t("majority", lang), `${majority(c)} ${t("seatsUnit", lang)}`],
    ...(c.same_party !== undefined
      ? [
          [t("sameParty", lang), `${c.same_party} / ${c.seats}`] as [
            string,
            string,
          ],
        ]
      : []),
  ];
}

function governmentRow(
  data: AtlasData,
  c: Seating,
  lang: Lang,
  label = t("government", lang),
): [string, ReactNode] {
  return [
    label,
    <span className="flex flex-wrap items-center gap-1">
      {c.government
        .map((id) => data.entities[id])
        .filter(Boolean)
        .map((p) => (
          <PartyChip key={p.id} party={p} lang={lang} />
        ))}
      <span className="ml-0.5 text-[12px] text-muted tabular-nums">
        {governmentSeats(c)} / {c.seats}
      </span>
    </span>,
  ];
}

/** Every ministry and its minister, folded until opened. */
export function MinisterList<
  M extends { ministry: Localized; name: Localized },
>({
  ministers,
  lang,
  holder,
}: {
  ministers: M[];
  lang: Lang;
  holder?: (m: M) => ReactNode;
}) {
  const [open, setOpen] = useCardOpen("ministers");
  const ministry = (m: Localized) =>
    lang === "en"
      ? m.en.replace(/^(Ministry|Department) of (the )?/, "")
      : m.zh;
  return (
    <>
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
          ? t("hideMinisters", lang)
          : `${t("showMinisters", lang)} · ${ministers.length}`}
      </button>
      {open && (
        <motion.ul
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          className="mt-1 divide-y divide-line/60"
        >
          {ministers.map((m) => (
            <li
              key={m.ministry.en}
              className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] items-center gap-3 py-1.5 text-[12.5px]"
            >
              <span className="leading-snug text-muted">
                {ministry(m.ministry)}
              </span>
              {holder ? (
                holder(m)
              ) : (
                <PersonName name={m.name} lang={lang} />
              )}
            </li>
          ))}
        </motion.ul>
      )}
    </>
  );
}

/** The highest court: its name and bench, the law it applies, the presiding judge and the others. */
export function CourtBody({
  court,
  lang,
}: {
  court: Officeholder & {
    names: Localized;
    judges: Localized[];
    law?: Localized;
    notes?: Localized;
  };
  lang: Lang;
}) {
  return (
    <>
      <BodyName
        name={court.names[lang]}
        sub={
          lang === "zh"
            ? `法官 ${court.judges.length + 1} 人`
            : `${court.judges.length + 1} judges`
        }
      />
      <Rows
        rows={[
          ...(court.law
            ? [[t("legalSystem", lang), court.law[lang]] as [string, ReactNode]]
            : []),
          [court.title[lang], <PersonName name={court.name} lang={lang} />],
          ...(court.judges.length
            ? [
                [
                  t("judges", lang),
                  <span className="leading-relaxed text-ink">
                    <PersonList names={court.judges} lang={lang} />
                  </span>,
                ] as [string, ReactNode],
              ]
            : []),
        ]}
      />
      {court.notes && (
        <Paragraphs
          text={court.notes[lang]}
          className="mt-2 text-[12.5px] leading-relaxed text-muted"
        />
      )}
    </>
  );
}

/** The ministries as one bar in the colours of the parties holding them; opened, every minister by ministry. */
function Cabinet({
  data,
  L,
  lang,
}: {
  data: AtlasData;
  L: Legislature;
  lang: Lang;
}) {
  const experts = L.ministers.filter((m) => !m.party).length;
  const parts = [
    ...L.cabinet.map((c) => ({
      key: c.id,
      n: c.seats,
      color: data.entities[c.id]?.color,
      label: data.entities[c.id] ? shortName(data.entities[c.id], lang) : c.id,
    })),
    ...(experts
      ? [
          {
            key: "",
            n: experts,
            color: NON_PARTISAN,
            label: t("nonPartisan", lang),
          },
        ]
      : []),
  ];
  const total = L.ministers.length;
  const departments = L.ministers.every((m) => m.ministry.zh.endsWith("厅"));
  return (
    <div className="mt-3">
      <p className="mb-1.5 flex items-baseline justify-between text-[11px] text-faint">
        <span>{t("cabinet", lang)}</span>
        <span className="tabular-nums">
          {lang === "zh"
            ? `${total} 个${departments ? "厅" : "部"}`
            : `${total} ${departments ? "departments" : "ministries"}`}
        </span>
      </p>
      <div className="flex h-2 gap-[2px] overflow-hidden rounded-full">
        {parts.map((c, i) => (
          <motion.span
            key={c.key}
            className="h-full first:rounded-l-full last:rounded-r-full"
            style={{ background: c.color }}
            initial={{ width: 0 }}
            animate={{ width: `${(100 * c.n) / total}%` }}
            transition={{ duration: 0.6, delay: 0.05 * i, ease: "easeOut" }}
          />
        ))}
      </div>
      <div className="mt-1.5 flex flex-wrap gap-x-3.5 gap-y-1 text-[12px]">
        {parts.map((c) => (
          <span key={c.key} className="flex items-center gap-1.5 text-muted">
            <span
              className="size-2 rounded-full"
              style={{ background: c.color }}
            />
            {c.label}
            <span className="text-ink tabular-nums">{c.n}</span>
          </span>
        ))}
      </div>
      <MinisterList
        ministers={L.ministers}
        lang={lang}
        holder={(m) => (
          <Holder
            data={data}
            name={m.name}
            party={m.party}
            note={t("nonPartisan", lang)}
            lang={lang}
          />
        )}
      />
    </div>
  );
}

/** Bodies or offices, each with its head: the body's name, then the title and holder. */
export function OfficeRows({
  list,
  lang,
}: {
  list: (Officeholder & { names: Localized })[];
  lang: Lang;
}) {
  return (
    <Rows
      rows={list.map(
        (a) =>
          [
            a.names[lang],
            <span className="text-ink">
              <span className="text-muted">{a.title[lang]}</span> <PersonName name={a.name} lang={lang} />
            </span>,
          ] as [string, ReactNode],
      )}
    />
  );
}

/** A territory's politics: who governs and how, the parliament that elects them, and the highest court. */
export function LegislatureSection({
  data,
  entity,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
}) {
  const L = entity.legislature;
  if (!L) return null;
  const note = (id: string) =>
    L.constituency?.[id]
      ? `${t("constituencySeats", lang)} ${L.constituency[id]}`
      : L.reserved_won?.[id]
        ? `${t("reservedSeats", lang)} ${L.reserved_won[id]}`
        : null;
  const elected = !!L.elected;
  const govLabel = elected ? t("majorityParty", lang) : undefined;
  const [speakerRow, ...majorityRows] = seatingRows(data, L, lang, elected);
  return (
    <Section title={t("politicsTitle", lang)} flat>
      <Branch label={t("executive", lang)}>
        <Rows
          rows={[
            ...(L.governor
              ? [
                  holderRow(
                    data,
                    L.governor.title,
                    L.governor,
                    lang,
                    L.governor.note?.[lang] ?? t("centralAppointee", lang),
                  ),
                ]
              : []),
            holderRow(data, L.head.title, L.head, lang),
            ...runoffRow(data, L.head, lang),
            ...(L.deputy
              ? [holderRow(data, L.deputy.title, L.deputy, lang)]
              : []),
          ]}
        />
        <Cabinet data={data} L={L} lang={lang} />
      </Branch>
      <Branch label={t("legislature", lang)}>
        <BodyName
          name={L.names[lang]}
          sub={`${SYSTEM_NAMES[L.system][lang]} · ${L.seats} ${t("seatsUnit", lang)}`}
        />
        <ChamberView
          data={data}
          chamber={L}
          lang={lang}
          note={note}
          govLabel={govLabel}
        />
        <div className="mt-3">
          <Rows
            rows={[
              speakerRow,
              ...(L.deputy_speakers ?? []).map((d) =>
                holderRow(data, d.title, d, lang),
              ),
              ...(L.opposition
                ? [
                    holderRow(
                      data,
                      L.opposition.title ?? {
                        zh: t("oppositionLeader", "zh"),
                        en: t("oppositionLeader", "en"),
                      },
                      L.opposition,
                      lang,
                    ),
                  ]
                : []),
              ...majorityRows,
              [t("turnout", lang), pct(L.turnout, lang)],
              ...(L.overhang
                ? [
                    [t("overhangSeats", lang), String(L.overhang)] as [
                      string,
                      string,
                    ],
                  ]
                : []),
            ]}
          />
        </div>
        {L.upper && (
          <div className="mt-5">
            <BodyName
              name={L.upper.names[lang]}
              sub={`${SYSTEM_NAMES[L.system][lang]} · ${L.upper.seats} ${t("seatsUnit", lang)}`}
            />
            <ChamberView
              data={data}
              chamber={L.upper}
              lang={lang}
              govLabel={govLabel}
            />
            <div className="mt-3">
              <Rows rows={seatingRows(data, L.upper, lang, elected)} />
            </div>
          </div>
        )}
        <FurtherChambers
          chambers={L.chambers}
          relations={L.relations}
          lang={lang}
        />
        <p className="mt-2.5 text-[12.5px] leading-relaxed text-muted">
          {L.system_notes?.[lang] ?? systemText(L, lang)}
        </p>
        {L.notes && (
          <Paragraphs
            text={L.notes[lang]}
            className="mt-2 text-[12.5px] leading-relaxed text-muted"
          />
        )}
      </Branch>
      <Branch label={t("judiciary", lang)}>
        <CourtBody court={L.court} lang={lang} />
      </Branch>
      {L.agencies?.length ? (
        <Branch label={t("agencies", lang)}>
          <OfficeRows list={L.agencies} lang={lang} />
        </Branch>
      ) : null}
      {entity.offices?.length ? (
        <Branch label={t("keyOffices", lang)}>
          <OfficeRows list={entity.offices} lang={lang} />
        </Branch>
      ) : null}
    </Section>
  );
}

/** A city's or province's politics: the mayor or governor, and the council with its speaker. */
export function CouncilSection({
  data,
  entity,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
}) {
  const c = entity.council;
  if (!c) return null;
  if ("appointed" in c)
    return (
      <Section title={t("politicsTitle", lang)} flat>
        <Branch label={t("executive", lang)}>
          <Rows rows={[[c.head.title[lang], <PersonName name={c.head.name} lang={lang} />]]} />
        </Branch>
        <Branch label={t("cityBody", lang)}>
          <BodyName
            name={c.names[lang]}
            sub={c.basis?.[lang] ?? t("appointedBody", lang)}
          />
          {c.notes && (
            <Paragraphs
              text={c.notes[lang]}
              className="text-[13px] leading-relaxed text-ink"
            />
          )}
        </Branch>
      </Section>
    );
  return (
    <Section title={t("politicsTitle", lang)} flat>
      <Branch label={t("executive", lang)}>
        <Rows
          rows={[
            holderRow(data, c.head.title, c.head, lang),
            ...runoffRow(data, c.head, lang),
            ...(c.deputy
              ? [holderRow(data, c.deputy.title, c.deputy, lang)]
              : []),
          ]}
        />
      </Branch>
      <Branch label={t("legislature", lang)}>
        <BodyName
          name={c.names[lang]}
          sub={`${c.seats} ${t("seatsUnit", lang)}`}
        />
        {c.notes && (
          <Paragraphs
            text={c.notes[lang]}
            className="mb-3 text-[13px] leading-relaxed text-ink"
          />
        )}
        <ChamberView
          data={data}
          chamber={c}
          lang={lang}
          govLabel={c.elected ? t("majorityParty", lang) : undefined}
        />
        <div className="mt-3">
          <Rows
            rows={[
              ...seatingRows(data, c, lang, !!c.elected),
              [t("turnout", lang), pct(c.turnout, lang)],
            ]}
          />
        </div>
      </Branch>
    </Section>
  );
}

/** How a district voted in the territorial election, the leading party's bar full length. */
export function ElectionSection({
  data,
  entity,
  lang,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const E = entity.election;
  const city = data.entities[entity.parent ?? ""];
  // a district of a city whose council is appointed holds no election: say who runs it instead (M273)
  if (!E && entity.subtype === "borough" && city?.council && "appointed" in city.council)
    return (
      <Section title={t("politicsTitle", lang)}>
        <Rows
          rows={[
            [city.council.names[lang], <EntityLink key="city" data={data} id={city.id} lang={lang} />],
            [city.council.head.title[lang], <PersonName key="head" name={city.council.head.name} lang={lang} />],
          ]}
        />
        <p className="mt-2 text-[12px] text-muted">{t("noElection", lang)}</p>
      </Section>
    );
  if (!E?.vote.length) return null;
  const max = E.vote[0].vote;
  const national = data.entities[entity.parent ?? ""]?.subtype === "country";
  return (
    <Section
      title={t(E.council ? "councilElectionTitle" : national ? "nationalElectionTitle" : "electionTitle", lang)}
    >
      <ul className="-mx-1 space-y-0.5">
        {E.vote.map((v, i) => {
          const p = data.entities[v.id];
          if (!p) return null;
          return (
            <li key={v.id}>
              <button
                onClick={() => select(v.id)}
                className="group grid w-full grid-cols-[6.5rem_1fr_2.75rem] items-center gap-2.5 rounded-md px-1 py-[3px] text-left text-[12px] hover:bg-hover"
              >
                <span className="min-w-0 break-words leading-snug text-muted group-hover:text-ink">
                  {shortName(p, lang)}
                </span>
                <span className="h-1.5 overflow-hidden rounded-full bg-hover">
                  <motion.span
                    className="block h-full rounded-full"
                    style={{ background: p.color }}
                    initial={{ width: 0 }}
                    animate={{ width: `${(100 * v.vote) / max}%` }}
                    transition={{
                      duration: 0.6,
                      delay: 0.04 * i,
                      ease: "easeOut",
                    }}
                  />
                </span>
                <span className="text-right text-ink tabular-nums">
                  {pct(v.vote, lang)}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      <div className="mt-3">
        <Rows rows={[[t("turnout", lang), pct(E.turnout, lang)]]} />
      </div>
    </Section>
  );
}

/** A position on a scale, as a dot on a track with its two poles named under it. */
function Scale({
  label,
  value,
  min,
  max,
  poles,
  color,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  poles: [string, string];
  color: string;
}) {
  const at = `${((value - min) / (max - min)) * 100}%`;
  return (
    <div className="grid grid-cols-[4.75rem_1fr] items-start gap-3">
      <span className="pt-px text-[12px] text-muted">{label}</span>
      <div>
        <span className="relative block h-1.5 rounded-full bg-hover">
          <span className="absolute top-1/2 left-1/2 h-2.5 w-px -translate-y-1/2 bg-faint/40" />
          <motion.span
            className="absolute top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full shadow ring-2 ring-white/90"
            style={{ background: color }}
            initial={{ left: "50%" }}
            animate={{ left: at }}
            transition={{ type: "spring", stiffness: 200, damping: 20 }}
          />
        </span>
        <span className="mt-1 flex justify-between text-[10.5px] text-faint">
          <span>{poles[0]}</span>
          <span>{poles[1]}</span>
        </span>
      </div>
    </div>
  );
}

const AXIS_KEYS: Record<
  (typeof PARTY_AXES)[number],
  [StringKey, StringKey, StringKey]
> = {
  econ: ["axisEcon", "spectrumLeft", "spectrumRight"],
  galtan: ["axisGaltan", "poleLibertarian", "poleTraditional"],
  autonomy: ["axisAutonomy", "poleSelfRule", "poleCentral"],
  green: ["axisGreen", "poleEcology", "poleGrowth"],
};

/** One line per chamber a party sits in: its flag, name, share of the seats and its role there. */
function SeatRow({
  party,
  at,
  seats,
  of,
  vote,
  upper,
  label,
  lang,
}: {
  party: Entity;
  at: Entity;
  seats: number;
  of: number;
  vote?: number;
  upper?: boolean;
  label?: Localized;
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  const chamber =
    at.legislature ??
    (at.council && !("appointed" in at.council) ? at.council : undefined);
  const seating = upper ? at.legislature?.upper : chamber;
  const gov = seating?.government.includes(party.id);
  const head =
    !upper &&
    (!at.legislature || chamber?.elected) &&
    chamber?.head.party === party.id;
  return (
    <li>
      <button
        onClick={() => select(at.id)}
        className="group w-full rounded-lg px-2 py-1.5 text-left hover:bg-hover"
      >
        <span className="flex items-center gap-2 text-[13px]">
          {hasEmblem(at) ? (
            <Emblem entity={at} size={20} className="shrink-0" />
          ) : (
            <span className="size-2 shrink-0 rounded-full bg-faint" />
          )}
          <span className="flex min-w-0 flex-1 flex-wrap items-center gap-x-2 gap-y-0.5 leading-snug">
            <span className="text-ink">
              {shortName(at, lang)}
              {(label || (upper && seating)) && (
                <span className="text-muted">
                  {" "}
                  · {(label ?? seating!.names)[lang]}
                </span>
              )}
            </span>
            {head && <Tag tone="mayor">{chamber.head.title[lang]}</Tag>}
            {gov && !head && (
              <Tag tone="gov">
                {t(chamber?.elected ? "inMajority" : "inGovernment", lang)}
              </Tag>
            )}
          </span>
          {vote !== undefined && (
            <span className="text-[11.5px] text-faint tabular-nums">
              {pct(vote, lang)}
            </span>
          )}
          <span className="min-w-12 text-right font-semibold whitespace-nowrap text-ink tabular-nums">
            {seats}
            <span className="font-normal text-faint"> / {of}</span>
          </span>
        </span>
        <span className="mt-1 ml-7 block h-1 overflow-hidden rounded-full bg-hover">
          <span
            className="block h-full rounded-full"
            style={{ width: `${(100 * seats) / of}%`, background: party.color }}
          />
        </span>
      </button>
    </li>
  );
}

function Chips({
  items,
  color,
  lang,
}: {
  items: Localized[];
  color?: string;
  lang: Lang;
}) {
  return (
    <ul className="flex flex-wrap gap-1.5">
      {items.map((x) => (
        <li
          key={x.en}
          className={clsx(
            "rounded-full border px-2.5 py-0.5 text-[12px]",
            color ? "text-ink" : "border-line text-muted",
          )}
          style={
            color
              ? {
                  background: `color-mix(in srgb, ${color} 9%, transparent)`,
                  borderColor: `color-mix(in srgb, ${color} 28%, transparent)`,
                }
              : undefined
          }
        >
          {x[lang]}
        </li>
      ))}
    </ul>
  );
}

/** The party's role in a territory: premier, leader of the opposition, or simply its leader there. */
function branchRole(at: Entity, party: string, lang: Lang): string | null {
  const L = at.legislature;
  if (!L) return null;
  if (L.head.party === party) return L.head.title[lang];
  if (L.opposition?.party === party)
    return L.opposition.title?.[lang] ?? t("oppositionLeader", lang);
  return null;
}

export type PartyPart =
  "profile" | "positions" | "organisation" | "seats" | "history" | "facts";

/** A party's card: who it is and where it stands, who votes for it, what it wants, how it is run and where it sits;
 * one `part` of it, or all. */
export function PartySections({
  data,
  entity,
  lang,
  part,
}: {
  data: AtlasData;
  entity: Entity;
  lang: Lang;
  part?: PartyPart;
}) {
  const select = useAtlas((s) => s.select);
  const [allCouncils, setAllCouncils] = useCardOpen("councils");
  if (entity.kind !== "party") return null;
  const show = (p: PartyPart) => !part || part === p;
  const color = entity.color ?? "var(--ui-accent)";
  const held = entity.seats ?? [];
  const national = (entity.territories ?? []).some(
    (id) => data.entities[id]?.subtype === "country",
  );
  const units = held
    .filter(
      (s) =>
        data.entities[s.at]?.subtype === "dependency" &&
        !entity.territories?.includes(s.at),
    )
    .sort((a, b) => b.seats / b.of - a.seats / a.of);
  const councils = held
    .filter((s) => data.entities[s.at]?.subtype === "locality")
    .sort((a, b) => b.seats / b.of - a.seats / a.of);
  const allies = (entity.allies ?? [])
    .map((id) => data.entities[id])
    .filter(Boolean);
  const org = entity.organisation ?? {};
  const backers = (entity.backers ?? [])
    .map((id) => data.entities[id])
    .filter(Boolean);
  const home = entity.home ? data.entities[entity.home] : undefined;
  const hq = entity.hq ? data.entities[entity.hq] : undefined;
  const heads = entity.leadership?.orgs ?? [];
  const withHead = (name: Localized): ReactNode => {
    const h =
      heads.find((x) => x.org.zh === name.zh) ??
      heads.find((x) => name.zh.startsWith(x.org.zh));
    return h ? (
      <span>
        {name[lang]}
        <span className="text-muted">
          {` · ${h.title[lang]} `}
          <PersonName name={h.name} lang={lang} className="text-muted" />
        </span>
      </span>
    ) : (
      name[lang]
    );
  };
  const orgRows: [string, ReactNode][] = [
    ...(entity.youth_wing
      ? [
          [t("youthWing", lang), withHead(entity.youth_wing)] as [
            string,
            ReactNode,
          ],
        ]
      : []),
    ...(["newspaper", "think_tank", "unions", "women"] as const)
      .filter((k) => org[k])
      .map(
        (k) => [t(ORG_KEYS[k], lang), withHead(org[k]!)] as [string, ReactNode],
      ),
  ];
  return (
    <>
      {show("profile") && (
        <Section>
          <Rows
            rows={[
              ...(home
                ? [
                    [
                      t("locatedIn", lang),
                      <OwnerPath data={data} lang={lang} chain={[home.id, { label: t("pathParties", lang) }]} />,
                    ] as [string, ReactNode],
                  ]
                : []),
              ...(entity.family
                ? [
                    [
                      t("partyFamily", lang),
                      <span className="font-medium">
                        {entity.family[lang]}
                      </span>,
                    ] as [string, ReactNode],
                  ]
                : []),
              ...(entity.standing
                ? [
                    [
                      t("partyStanding", lang),
                      <span className="font-medium">
                        {t(STANDING_KEYS[entity.standing], lang)}
                        {home && (
                          <span className="font-normal text-muted">
                            {" "}
                            ·{" "}
                            <button
                              onClick={() => select(home.id)}
                              className="underline decoration-line underline-offset-2 hover:text-ink hover:decoration-current"
                            >
                              {shortName(home, lang)}
                            </button>
                          </span>
                        )}
                      </span>,
                    ] as [string, ReactNode],
                  ]
                : []),
              ...((entity.territories?.length ?? 0) > 1
                ? [
                    [
                      t("partyActiveIn", lang),
                      <span className="flex flex-wrap gap-x-2.5 gap-y-1">
                        {entity
                          .territories!.map((id) => data.entities[id])
                          .filter(Boolean)
                          .map((e) => (
                            <button
                              key={e.id}
                              onClick={() => select(e.id)}
                              className="text-ink underline decoration-line underline-offset-2 hover:decoration-current"
                            >
                              {shortName(e, lang)}
                            </button>
                          ))}
                      </span>,
                    ] as [string, ReactNode],
                  ]
                : []),
              ...(entity.legal_status
                ? [
                    [t("legalStatus", lang), entity.legal_status[lang]] as [
                      string,
                      ReactNode,
                    ],
                  ]
                : []),
              ...(entity.leader
                ? [
                    [
                      entity.leader_title?.[lang] ?? t("partyLeader", lang),
                      <PersonName name={entity.leader} lang={lang} />,
                    ] as [string, ReactNode],
                  ]
                : []),
              ...(entity.second
                ? [
                    [entity.second.title[lang], <PersonName name={entity.second.name} lang={lang} />] as [
                      string,
                      ReactNode,
                    ],
                  ]
                : []),
              ...(hq && part !== "profile"
                ? [
                    [
                      t("partyHq", lang),
                      <button
                        onClick={() => select(hq.id)}
                        className="text-ink underline decoration-line underline-offset-2 hover:decoration-current"
                      >
                        {displayName(hq, lang)}
                      </button>,
                    ] as [string, ReactNode],
                  ]
                : []),
              ...(entity.slogan
                ? [
                    [
                      t("slogan", lang),
                      <span className="font-medium italic">
                        {lang === "zh"
                          ? `「${entity.slogan.zh}」`
                          : `“${entity.slogan.en}”`}
                      </span>,
                    ] as [string, ReactNode],
                  ]
                : []),
            ]}
          />
          {entity.ideology?.length ? (
            <Sub label={t("ideology", lang)}>
              <Chips items={entity.ideology} color={color} lang={lang} />
            </Sub>
          ) : null}
        </Section>
      )}
      {part === "facts" && (hq || entity.members) ? (
        <Section>
          <Rows
            rows={[
              ...(hq
                ? [
                    [
                      t("partyHq", lang),
                      <button
                        onClick={() => select(hq.id)}
                        className="text-ink underline decoration-line underline-offset-2 hover:decoration-current"
                      >
                        {displayName(hq, lang)}
                      </button>,
                    ] as [string, ReactNode],
                  ]
                : []),
              ...(entity.members
                ? [
                    [
                      t("members", lang),
                      lang === "zh"
                        ? `${formatNumber(entity.members, lang)} 人`
                        : `${formatNumber(entity.members, lang)} people`,
                    ] as [string, ReactNode],
                  ]
                : []),
            ]}
          />
        </Section>
      ) : null}
      {show("positions") && (entity.axes || entity.spectrum !== undefined) && (
        <Section title={t("positions", lang)}>
          <div className="space-y-2.5">
            {entity.spectrum !== undefined && (
              <Scale
                label={t("spectrumLabel", lang)}
                value={entity.spectrum}
                min={-3}
                max={3}
                poles={[t("spectrumLeft", lang), t("spectrumRight", lang)]}
                color={color}
              />
            )}
            {entity.axes &&
              PARTY_AXES.map((k) => {
                const [label, lo, hi] = AXIS_KEYS[k];
                return (
                  <Scale
                    key={k}
                    label={t(label, lang)}
                    value={entity.axes![k]}
                    min={0}
                    max={10}
                    poles={[t(lo, lang), t(hi, lang)]}
                    color={color}
                  />
                );
              })}
          </div>
        </Section>
      )}
      {show("positions") &&
        entity.base &&
        (entity.base.strong.length > 0 || entity.base.weak.length > 0) && (
          <Section title={t("voters", lang)}>
            {entity.base.strong.length > 0 && (
              <Sub label={t("strongAmong", lang)}>
                <Chips items={entity.base.strong} color={color} lang={lang} />
              </Sub>
            )}
            {entity.base.weak.length > 0 && (
              <Sub label={t("weakAmong", lang)}>
                <Chips items={entity.base.weak} lang={lang} />
              </Sub>
            )}
          </Section>
        )}
      {show("positions") && entity.policies?.length ? (
        <Section title={t("policies", lang)}>
          <ul className="space-y-2">
            {entity.policies.map((p) => (
              <li
                key={p.en}
                className="flex gap-2.5 text-[13px] leading-snug text-ink"
              >
                <span
                  className="mt-[6px] size-1.5 shrink-0 rounded-full"
                  style={{ background: color }}
                />
                {p[lang]}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}
      {show("positions") && entity.reunification && (
        <Section title={t("reunification", lang)}>
          <p className="text-[13px] leading-relaxed text-ink">
            {entity.reunification[lang]}
          </p>
        </Section>
      )}
      {show("positions") && entity.secession && (
        <Section title={t(data.entities[data.entities[entity.home ?? ""]?.nation?.bloc ?? ""]?.nation ? "stayOrLeave" : "secession", lang)}>
          <p className="text-[13px] leading-relaxed text-ink">
            {entity.secession[lang]}
          </p>
        </Section>
      )}
      {show("organisation") && <OrgansSection entity={entity} lang={lang} />}
      {show("organisation") && entity.leadership?.core.length ? (
        <LeadershipSection posts={entity.leadership.core} lang={lang} />
      ) : null}
      {show("organisation") && (
        <DepartmentsSection entity={entity} lang={lang} />
      )}
      {show("organisation") && orgRows.length > 0 && (
        <Section title={t("affiliatedBodies", lang)}>
          <Rows rows={orgRows} />
        </Section>
      )}
      {show("organisation") && entity.factions?.length ? (
        <Section title={t("factions", lang)}>
          <ul className="space-y-3">
            {entity.factions.map((f) => (
              <li
                key={f.names.en}
                className="border-l-2 pl-3"
                style={{
                  borderColor: `color-mix(in srgb, ${color} 55%, transparent)`,
                }}
              >
                <p className="text-[13px] font-semibold text-ink">
                  {f.names[lang]}
                </p>
                <p className="mt-0.5 text-[12.5px] leading-relaxed text-muted">
                  <LinkedText text={f.notes[lang]} lang={lang} />
                </p>
              </li>
            ))}
          </ul>
        </Section>
      ) : null}
      {show("organisation") && (entity.branches?.length ?? 0) > 1 && (
        <Section title={t("branches", lang)}>
          <ul className="-mx-2">
            {entity.branches!.map((b) => {
              const at = data.entities[b.at];
              if (!at) return null;
              const role = branchRole(at, entity.id, lang);
              return (
                <li key={b.at} className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-[13px] hover:bg-hover">
                  {/* the place and the person are two links side by side (a button cannot hold another) */}
                  <button onClick={() => select(b.at)} className="flex min-w-0 flex-1 items-center gap-2 text-left">
                    {hasEmblem(at) && (
                      <Emblem entity={at} size={20} className="shrink-0" />
                    )}
                    <span className="min-w-0 flex-1 break-words leading-snug text-muted">
                      {shortName(at, lang)}
                    </span>
                    {role && <Tag tone="gov">{role}</Tag>}
                  </button>
                  <PersonName name={b.name} lang={lang} className="shrink-0 text-ink" />
                </li>
              );
            })}
          </ul>
        </Section>
      )}
      {show("seats") && (
        <Section>
          <Sub label={t(national ? "nationalSeats" : "territorialSeats", lang)}>
            <ul className="-mx-2">
              {(entity.territories ?? []).map((tid) => {
                const at = data.entities[tid];
                const L = at?.legislature;
                if (!at) return null;
                const fixed =
                  at.nation?.legislature && "groups" in at.nation.legislature
                    ? at.nation.legislature
                    : undefined;
                const further = L?.chambers ?? fixed?.chambers ?? [];
                const extra = held
                  .filter((s) => s.at === tid && s.chamber !== undefined)
                  .map((s) => (
                    <SeatRow
                      key={`${tid}:${s.chamber}`}
                      party={entity}
                      at={at}
                      seats={s.seats}
                      of={s.of}
                      label={further[s.chamber!]?.names}
                      lang={lang}
                    />
                  ));
                if (!L) {
                  const s = held.find(
                    (s) => s.at === tid && s.chamber === undefined,
                  );
                  return (
                    <Fragment key={tid}>
                      {s && (
                        <SeatRow
                          party={entity}
                          at={at}
                          seats={s.seats}
                          of={s.of}
                          label={further.length ? fixed?.names : undefined}
                          lang={lang}
                        />
                      )}
                      {extra}
                    </Fragment>
                  );
                }
                const row = L.parties.find((p) => p.id === entity.id);
                const up = L.upper?.parties.find((p) => p.id === entity.id);
                return (
                  <Fragment key={tid}>
                    <SeatRow
                      party={entity}
                      at={at}
                      seats={row?.seats ?? 0}
                      of={L.seats}
                      vote={row?.vote}
                      lang={lang}
                    />
                    {L.upper && (
                      <SeatRow
                        party={entity}
                        at={at}
                        seats={up?.seats ?? 0}
                        of={L.upper.seats}
                        upper
                        lang={lang}
                      />
                    )}
                    {extra}
                  </Fragment>
                );
              })}
            </ul>
          </Sub>
          {entity.trend && entity.trend.length > 1 && (
            <Sub label={t("voteTrend", lang)}>
              <VoteTrend values={entity.trend} color={color} lang={lang} />
            </Sub>
          )}
          {units.length > 0 && (
            <Sub label={`${t("unitSeats", lang)} · ${units.length}`}>
              <ul className="-mx-2">
                {units.map((s) => (
                  <SeatRow
                    key={s.at}
                    party={entity}
                    at={data.entities[s.at]}
                    seats={s.seats}
                    of={s.of}
                    lang={lang}
                  />
                ))}
              </ul>
            </Sub>
          )}
          {(!national || councils.length > 0) && (
            <Sub label={`${t("councilSeats", lang)} · ${councils.length}`}>
              {councils.length ? (
                <>
                  <ul className="-mx-2">
                    {(allCouncils
                      ? councils
                      : councils.slice(0, COUNCILS_SHOWN)
                    ).map((s) => {
                      const at = data.entities[s.at];
                      return at ? (
                        <SeatRow
                          key={s.at}
                          party={entity}
                          at={at}
                          seats={s.seats}
                          of={s.of}
                          lang={lang}
                        />
                      ) : null;
                    })}
                  </ul>
                  {councils.length > COUNCILS_SHOWN && (
                    <button
                      onClick={() => setAllCouncils(!allCouncils)}
                      className="mt-1 -ml-2 rounded-full px-2 py-1 text-[12px] font-medium text-muted hover:bg-hover hover:text-ink"
                    >
                      {allCouncils
                        ? t("showFewer", lang)
                        : `${t("showAll", lang)} · ${councils.length}`}
                    </button>
                  )}
                </>
              ) : (
                <p className="text-[12.5px] text-muted">{t("noSeats", lang)}</p>
              )}
            </Sub>
          )}
        </Section>
      )}
      {show("seats") && (
        <OfficesHeldSection data={data} entity={entity} lang={lang} />
      )}
      {show("history") && (
        <InternationalSection data={data} entity={entity} lang={lang} />
      )}
      {show("history") && (
        <EntityGrid title={t("allies", lang)} entities={allies} lang={lang} />
      )}
      {show("history") && (
        <EntityGrid
          title={t("partyBackers", lang)}
          entities={backers}
          lang={lang}
        />
      )}
      {show("history") && entity.history && (
        <Section title={t("history", lang)}>
          <Paragraphs
            text={entity.history[lang]}
            className="text-[13px] leading-relaxed text-ink"
          />
        </Section>
      )}
    </>
  );
}

/** Parties or states in two columns, each with its flag and short name, opening its card. */
function EntityGrid({
  title,
  entities,
  lang,
}: {
  title: string;
  entities: Entity[];
  lang: Lang;
}) {
  const select = useAtlas((s) => s.select);
  if (!entities.length) return null;
  return (
    <Section title={title}>
      <ul className="-mx-2 grid grid-cols-2 gap-0.5">
        {entities.map((a) => (
          <li key={a.id}>
            <button
              onClick={() => select(a.id)}
              className="flex w-full min-w-0 items-center gap-2 rounded-lg px-2 py-1.5 text-left text-[13px] text-ink hover:bg-hover"
            >
              {hasEmblem(a) ? (
                <Emblem entity={a} size={22} className="shrink-0" />
              ) : (
                <span className="size-2 shrink-0 rounded-full bg-faint" />
              )}
              <span className="min-w-0 break-words leading-snug">
                {shortName(a, lang)}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </Section>
  );
}

export const STANDING_KEYS: Record<
  NonNullable<Entity["standing"]>,
  StringKey
> = {
  lead: "standingLead",
  coalition: "standingLead",
  majority: "standingLead",
  allied: "standingAllied",
  opposition: "standingOpposition",
  extra: "standingExtra",
  illegal: "standingIllegal",
};
const TREND_KEYS: StringKey[] = ["trendEarlier", "trendLast", "trendNow"];

/** The party's vote at home over the last elections, oldest first, the latest in full colour. */
function VoteTrend({
  values,
  color,
  lang,
}: {
  values: number[];
  color: string;
  lang: Lang;
}) {
  const top = Math.max(...values);
  const labels = TREND_KEYS.slice(-values.length);
  return (
    <ul className="space-y-1.5">
      {values.map((v, i) => (
        <li
          key={labels[i]}
          className="grid grid-cols-[5.5rem_1fr_3rem] items-center gap-2 text-[12.5px]"
        >
          <span className="text-muted">{t(labels[i], lang)}</span>
          <span className="h-1.5 overflow-hidden rounded-full bg-hover">
            <span
              className="block h-full rounded-full"
              style={{
                width: `${(100 * v) / top}%`,
                background: color,
                opacity: i === values.length - 1 ? 1 : 0.5,
              }}
            />
          </span>
          <span className="text-right text-ink tabular-nums">
            {pct(v, lang)}
          </span>
        </li>
      ))}
    </ul>
  );
}

const LEADERSHIP_SHOWN = 8;

/** The party's leadership past its leader and second office, a post held by several in one row ("政治局常委 · 5"), the
 * first rows shown and the rest opened. */
function LeadershipSection({
  posts,
  lang,
}: {
  posts: { title: Localized; name: Localized }[];
  lang: Lang;
}) {
  const [open, setOpen] = useCardOpen("leadership");
  const rows: { title: Localized; names: Localized[] }[] = [];
  for (const p of posts) {
    const last = rows[rows.length - 1];
    if (last && last.title.en === p.title.en) last.names.push(p.name);
    else rows.push({ title: p.title, names: [p.name] });
  }
  const shown = open ? rows : rows.slice(0, LEADERSHIP_SHOWN);
  return (
    <Section title={t("leadership", lang)}>
      <ul className="divide-y divide-line/60">
        {shown.map((r) => (
          <li
            key={r.title.en}
            className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] items-baseline gap-3 py-1.5 text-[12.5px]"
          >
            <span className="leading-snug text-muted">
              {r.title[lang]}
              {r.names.length > 1 && (
                <span className="text-faint tabular-nums">{` · ${r.names.length}`}</span>
              )}
            </span>
            <span className="leading-snug text-ink">
              {r.names.map((n, i) => (
                <span key={i}>
                  {i > 0 && (lang === "zh" ? "、" : ", ")}
                  <PersonName name={n} lang={lang} />
                </span>
              ))}
            </span>
          </li>
        ))}
      </ul>
      {rows.length > LEADERSHIP_SHOWN && (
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
            ? t("hideMinisters", lang)
            : `${t("showLeadership", lang)} · ${rows.length}`}
        </button>
      )}
    </Section>
  );
}

const ORG_KEYS: Record<
  "newspaper" | "think_tank" | "unions" | "women",
  StringKey
> = {
  newspaper: "newspaper",
  think_tank: "thinkTank",
  unions: "affiliates",
  women: "womensOrg",
};
