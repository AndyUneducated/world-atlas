import clsx from "clsx";
import { motion } from "motion/react";
import {
  createContext,
  useContext,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type HTMLAttributes,
  type PointerEvent as ReactPointerEvent,
  type ReactNode,
  type RefObject,
} from "react";
import { ChevronRight } from "lucide-react";
import { BASE_URL } from "../lib/data";
import { inkOn } from "../lib/entity";
import { shortName, t } from "../lib/i18n";
import type { AtlasData, Entity, Lang } from "../lib/types";
import { registerCardScroller, useAtlas } from "../store";
import { Emblem, hasEmblem } from "./Emblem";
import { Lightbox } from "./Lightbox";
import { LINK, LinkedText } from "./LinkedText";

/** An opened-or-not part of a card, kept with the card so going back shows it as it was left. */
export function useCardOpen(key: string): [boolean, (open: boolean) => void] {
  const [open, setOpen] = useState(() => useAtlas.getState().cardView.open[key] ?? false);
  return [
    open,
    (next) => {
      setOpen(next);
      useAtlas.getState().setCardOpen(key, next);
    },
  ];
}

/** The card's scrolling element: scrolled back to where it was left when shown again on going back. */
export function useCardScroll<T extends HTMLElement>(id: string) {
  const ref = useRef<T>(null);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.dataset.cardScroller = "";
    registerCardScroller(id, el);
    const { scroll } = useAtlas.getState().cardView;
    el.scrollTop = scroll;
    // charts may settle their height a frame later
    const frame = scroll ? requestAnimationFrame(() => (el.scrollTop = scroll)) : 0;
    return () => {
      cancelAnimationFrame(frame);
      registerCardScroller(id, null);
    };
  }, [id]);
  return ref;
}

/** A scrolling box whose scrollbar floats over the content instead of taking a strip of the box's width:
 * a thin thumb at the right edge, shown while the box scrolls or the pointer is over it, and draggable. */
export function ScrollArea({
  scrollRef,
  className,
  innerClassName,
  children,
  ...inner
}: {
  scrollRef: RefObject<HTMLDivElement | null>;
  className?: string;
  innerClassName?: string;
  children: ReactNode;
} & Omit<HTMLAttributes<HTMLDivElement>, "className" | "children">) {
  const thumb = useRef<HTMLDivElement>(null);
  const [active, setActive] = useState(false);
  const drag = useRef<{ y0: number; top0: number } | null>(null);

  useLayoutEffect(() => {
    const el = scrollRef.current;
    const th = thumb.current;
    if (!el || !th) return;
    let idle = 0;
    const place = () => {
      const { scrollTop, scrollHeight, clientHeight } = el;
      const over = scrollHeight - clientHeight;
      th.hidden = over <= 1;
      if (th.hidden) return;
      const h = Math.max((clientHeight * clientHeight) / scrollHeight, 28);
      th.style.height = `${h}px`;
      th.style.transform = `translateY(${(scrollTop / over) * (clientHeight - h)}px)`;
    };
    const scrolled = () => {
      place();
      setActive(true);
      clearTimeout(idle);
      idle = window.setTimeout(() => setActive(false), 900);
    };
    place();
    el.addEventListener("scroll", scrolled, { passive: true });
    const resize = new ResizeObserver(place);
    resize.observe(el);
    if (el.firstElementChild) resize.observe(el.firstElementChild);
    return () => {
      clearTimeout(idle);
      el.removeEventListener("scroll", scrolled);
      resize.disconnect();
    };
  }, [scrollRef]);

  const grab = (e: ReactPointerEvent<HTMLDivElement>) => {
    const el = scrollRef.current;
    if (!el) return;
    e.preventDefault();
    e.stopPropagation();
    e.currentTarget.setPointerCapture(e.pointerId);
    drag.current = { y0: e.clientY, top0: el.scrollTop };
  };
  const pull = (e: ReactPointerEvent<HTMLDivElement>) => {
    const el = scrollRef.current;
    const th = thumb.current;
    if (!drag.current || !el || !th) return;
    const { scrollHeight, clientHeight } = el;
    const travel = clientHeight - th.offsetHeight;
    if (travel > 0) el.scrollTop = drag.current.top0 + ((e.clientY - drag.current.y0) / travel) * (scrollHeight - clientHeight);
  };
  const release = () => (drag.current = null);

  return (
    <div className={clsx("group/scroll relative flex min-h-0 flex-col", className)}>
      <div ref={scrollRef} {...inner} className={clsx("scrollbar-none min-h-0", innerClassName)}>
        {children}
      </div>
      <div
        ref={thumb}
        onPointerDown={grab}
        onPointerMove={pull}
        onPointerUp={release}
        onPointerCancel={release}
        aria-hidden
        className={clsx(
          "absolute top-0 right-0.5 w-1.5 cursor-default touch-none rounded-full bg-faint/60 transition-opacity duration-300 hover:bg-faint",
          active ? "opacity-100" : "opacity-0 group-hover/scroll:opacity-100",
        )}
      />
    </div>
  );
}

/** The title of the card group a part sits in (null outside one). A card has two levels of heading: the group,
 * which has a tab, then each section or branch within it, ruled off from the next across the card. */
export const GroupTitle = createContext<string | null>(null);

/** The height of the card's pinned bar, which group titles stick under. */
const PINNED = 44;

/** A group of a card under a title that stays pinned while the group scrolls past; the card's tabs (`CardTabs`)
 * find it by its attribute. The bar takes the card's accent from `--card-accent`. */
function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div data-card-group={title} className="[&>section:first-of-type]:border-t-0">
      <h3 className="sticky z-10 flex items-center gap-2 border-t border-line bg-panel-solid px-5 py-2 text-[12.5px] font-semibold text-ink" style={{ top: PINNED }}>
        <span className="h-3.5 w-1 shrink-0 rounded-full" style={{ background: "var(--card-accent)" }} />
        {title}
      </h3>
      <GroupTitle.Provider value={title}>{children}</GroupTitle.Provider>
    </div>
  );
}

/** A section of a card. Outside a group it is a group of its own (M287), so every card has the same headings and
 * a tab for each. In a group, its title is a second-level heading, left out when it would only repeat the group's
 * title or when the section is `flat`: made of branches that are second-level headings of their own. */
export function Section({ title, flat, children }: { title?: string; flat?: boolean; children: ReactNode }) {
  const group = useContext(GroupTitle);
  if (group === null && title)
    return (
      <Group title={title}>
        <Section>{children}</Section>
      </Group>
    );
  return (
    <section className="border-t border-line px-5 py-4">
      {title && !flat && title !== group && <h3 className="mb-2.5 text-[13px] font-medium text-muted">{title}</h3>}
      {children}
    </section>
  );
}

/** A section whose figures do not apply to the entity (its na: fields), with the reason in their place. */
export function NotApplicable({ entity, field, title, lang }: { entity: Entity; field: string; title: string; lang: Lang }) {
  if (!entity.na?.fields.includes(field)) return null;
  return (
    <Section title={title}>
      <p className="text-[13px] leading-relaxed text-muted">{entity.na.note[lang]}</p>
    </Section>
  );
}

export function Rows({ rows, ddClassName = "text-ink tabular-nums" }: { rows: [string, ReactNode][]; ddClassName?: string }) {
  return (
    <dl className="grid grid-cols-[fit-content(45%)_minmax(0,1fr)] gap-x-4 gap-y-1.5 text-[13px]">
      {rows.map(([k, v], i) => (
        // labels can repeat (two deputy speakers), so the key carries the position too
        <div key={`${i}:${k}`} className="contents">
          <dt className="text-muted">{k}</dt>
          <dd className={ddClassName}>{v}</dd>
        </div>
      ))}
    </dl>
  );
}

type Share = { label: string; value: number; color?: string };

const SHARE_TONES = [100, 58, 28];
const tone = (accent: string, i: number) => `color-mix(in srgb, ${accent} ${SHARE_TONES[i % SHARE_TONES.length]}%, var(--ui-hover))`;

/** Shares of a whole (%) as one segmented bar, with the legend under it. A share without a colour of its own
 * takes a tone of `accent`, the largest share the strongest. */
export function ShareBar({ parts, accent, barClassName = "h-2" }: { parts: Share[]; accent: string; barClassName?: string }) {
  const color = (p: Share) => p.color ?? tone(accent, parts.filter((q) => q.value > p.value).length);
  return (
    <>
      <div className={clsx("flex gap-[2px] overflow-hidden rounded-full", barClassName)}>
        {parts.map((p, i) => (
          <motion.span
            key={p.label}
            className="h-full first:rounded-l-full last:rounded-r-full"
            style={{ background: color(p) }}
            initial={{ width: 0 }}
            animate={{ width: `${p.value}%` }}
            transition={{ duration: 0.6, delay: 0.05 * i, ease: "easeOut" }}
          />
        ))}
      </div>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[12px]">
        {parts.map((p) => (
          <span key={p.label} className="flex items-center gap-1.5 text-muted">
            <span className="size-2 rounded-full" style={{ background: color(p) }} />
            {p.label}
            <span className="text-ink tabular-nums">{p.value}%</span>
          </span>
        ))}
      </div>
    </>
  );
}

/** One thin bar per share (0–100) in its own colour or `accent`, with its label and figure. */
export function ShareRows({
  rows,
  accent,
  unit = "%",
  gridClassName = "grid-cols-[6rem_1fr_2.25rem]",
}: {
  rows: Share[];
  accent?: string;
  unit?: string;
  gridClassName?: string;
}) {
  return (
    <div className="space-y-1.5">
      {rows.map((r, i) => (
        <div key={r.label} className={clsx("grid items-center gap-2.5 text-[12px]", gridClassName)}>
          <span className="min-w-0 break-words leading-tight text-muted">{r.label}</span>
          <span className="h-1.5 overflow-hidden rounded-full bg-hover">
            <motion.span
              className="block h-full rounded-full"
              style={{ background: r.color ?? accent }}
              initial={{ width: 0 }}
              animate={{ width: `${r.value}%` }}
              transition={{ duration: 0.6, delay: 0.05 * i, ease: "easeOut" }}
            />
          </span>
          <span className="text-right text-ink tabular-nums">
            {r.value}
            {unit}
          </span>
        </div>
      ))}
    </div>
  );
}

/** A labelled figure inside a section: a field, not a heading level of its own. */
export function Sub({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="mt-3.5 first:mt-0">
      <h4 className="mb-1.5 text-[12px] text-muted">{label}</h4>
      {children}
    </div>
  );
}

/** Text written with line breaks between its paragraphs. */
export function Paragraphs({ text, className }: { text: string; className: string }) {
  const lang = useAtlas((s) => s.lang);
  return (
    <div className={clsx("space-y-2", className)}>
      {text
        .split(/\n+/)
        .map((p) => p.trim())
        .filter(Boolean)
        .map((p, i) => (
          <p key={i}>
            <LinkedText text={p} lang={lang} />
          </p>
        ))}
    </div>
  );
}

/** What the card scrolls in: the card on a desktop, the sheet on a phone (also at half height, where it is held
 * still). `useCardScroll` marks it. */
export const scrollerOf = (el: HTMLElement | null) => el?.closest<HTMLElement>("[data-card-scroller]") ?? null;

/** A group of a card; `show: false` leaves out a group whose sections would all be empty. */
export type GroupDef = { key: string; title: string; body: ReactNode; show?: boolean };

/** The groups of a card that is written as a list of them. */
export function Groups({ groups }: { groups: GroupDef[] }) {
  return groups.map((g) =>
    g.show === false ? null : (
      <Group key={g.key} title={g.title}>
        {g.body}
      </Group>
    ),
  );
}

/** The card's tabs (M287): a jump to each group beside them in the card, the one being read marked. They are read
 * from the page and not passed in, so a section that turns out empty has no tab, whichever component decided so. A
 * card of one group has none. `accent`: the card's, as a mark (`accentMark`). */
export function CardTabs({ accent }: { accent: string }) {
  const nav = useRef<HTMLElement>(null);
  const [titles, setTitles] = useState<string[]>([]);
  const [current, setCurrent] = useState(0);
  // a tab just clicked stays marked until the reader scrolls: near the end of a card its group cannot reach the top
  const chosen = useRef(false);
  const found = () => [...(nav.current?.parentElement?.querySelectorAll<HTMLElement>("[data-card-group]") ?? [])];
  // after every render of the card: its groups change with the language and with what its sections find
  useLayoutEffect(() => {
    const next = found().map((el) => el.dataset.cardGroup ?? "");
    if (next.join("\n") !== titles.join("\n")) setTitles(next);
  });
  useEffect(() => {
    const scroller = scrollerOf(nav.current);
    if (!scroller) return;
    chosen.current = false;
    const update = () => {
      if (chosen.current) return;
      const groups = found();
      const top = scroller.getBoundingClientRect().top + PINNED + 8;
      const end = scroller.scrollTop > 0 && scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 2;
      setCurrent(end ? groups.length - 1 : Math.max(0, groups.findLastIndex((el) => el.getBoundingClientRect().top <= top)));
    };
    const byHand = () => (chosen.current = false);
    const HANDS = ["wheel", "touchmove", "keydown"] as const;
    update();
    scroller.addEventListener("scroll", update, { passive: true });
    for (const h of HANDS) scroller.addEventListener(h, byHand, { passive: true });
    // the scroll thumb lies beside the scroller; a tab's own click comes after this and marks it again
    const frame = scroller.parentElement;
    frame?.addEventListener("pointerdown", byHand);
    return () => {
      scroller.removeEventListener("scroll", update);
      for (const h of HANDS) scroller.removeEventListener(h, byHand);
      frame?.removeEventListener("pointerdown", byHand);
    };
  }, [titles.length]);
  const jump = (i: number) => {
    const el = found()[i];
    const scroller = scrollerOf(el ?? null);
    if (!el || !scroller) return;
    chosen.current = true;
    setCurrent(i);
    useAtlas.getState().setSheetFull(true); // on a phone at half height there is no room to read what was asked for
    const top = scroller.scrollTop + el.getBoundingClientRect().top - scroller.getBoundingClientRect().top - PINNED + 1;
    scroller.scrollTo({ top, behavior: "smooth" });
  };
  return (
    <nav ref={nav} hidden={titles.length < 2} className="flex flex-wrap gap-1.5 px-5 pb-3" aria-label={titles.join(" · ")}>
      {titles.map((title, i) => (
        <button
          key={`${i}:${title}`}
          onClick={() => jump(i)}
          aria-current={current === i || undefined}
          className={clsx("rounded-full border px-2.5 py-1 text-[11.5px] font-medium transition-colors", current !== i && "border-line text-muted hover:bg-hover hover:text-ink")}
          // on the accent, black or white, whichever reads
          style={current === i ? { background: accent, color: inkOn(accent), borderColor: accent } : undefined}
        >
          {title}
        </button>
      ))}
    </nav>
  );
}

/** Where the subject belongs (M246), the last section of every card (M287): a chain of entities, outermost first,
 * each opening its card, with plain words between where a step is the kind of thing and not an entity (its state,
 * the kind of thing it is among the state's, then whatever stands above it). `mapped`: a place's chain of divisions,
 * where a level with nothing on the map does not open. */
export function PartOf({ data, lang, chain, mapped }: { data: AtlasData; lang: Lang; chain: (string | { label: string })[]; mapped?: boolean }) {
  const select = useAtlas((s) => s.select);
  const steps = chain.map((c) => (typeof c === "string" ? data.entities[c] : c)).filter(Boolean) as (Entity | { label: string })[];
  if (!steps.length) return null;
  return (
    <Section title={t("locatedIn", lang)}>
      <ol className="-mx-1 flex flex-wrap items-center gap-y-1">
        {steps.map((c, i) => {
          const opens = "label" in c || !mapped || !!c.bbox;
          return (
            <li key={i} className="flex items-center">
              {i > 0 && <ChevronRight className="size-3.5 shrink-0 text-faint" />}
              {"label" in c ? (
                <span className="px-1.5 py-1 text-[13px] text-muted">{c.label}</span>
              ) : (
                <button disabled={!opens} onClick={() => select(c.id)} className={clsx("flex items-center gap-1.5 rounded-lg px-1.5 py-1 text-left text-[13px] text-ink", opens && "hover:bg-hover")}>
                  {hasEmblem(c) && <Emblem entity={c} size={18} className="shrink-0" />}
                  {shortName(c, lang)}
                </button>
              )}
            </li>
          );
        })}
      </ol>
    </Section>
  );
}

/** A link to an entity's card (M247): its short name, or `label`, after `icon` if there is one. Nothing for an id
 * without an entity. */
export function EntityLink({ data, id, lang, label, icon, className }: { data: AtlasData; id: string; lang: Lang; label?: ReactNode; icon?: ReactNode; className?: string }) {
  const select = useAtlas((s) => s.select);
  const e = data.entities[id];
  if (!e) return null;
  return (
    <button onClick={() => select(id)} className={clsx("text-left", icon && "inline-flex items-center gap-1.5", LINK, className)}>
      {icon}
      {label ?? shortName(e, lang)}
    </button>
  );
}

/** A force's insignia beside its name in a list; left out if the file does not load. */
export function InsigniaIcon({ entity, width = 15 }: { entity: Entity; width?: number }) {
  if (!entity.image) return null;
  return <img src={`${BASE_URL}${entity.image}`} alt="" loading="lazy" width={width} height={Math.round(width * 1.2)} className="shrink-0" onError={(ev) => (ev.currentTarget.style.display = "none")} />;
}

/** A picture on a card that opens large over the page (a portrait, an order, an insignia, a conflict's painting): the
 * small picture is the button, and the same file is shown at `large`. A file that does not load gives way to
 * `fallback`, nothing unless one is given. */
export function ZoomImage({
  src,
  caption,
  className,
  thumb,
  large,
  fallback = null,
}: {
  src: string;
  caption: string;
  /** The button's classes. */
  className: string;
  thumb: { className: string; width?: number; height?: number; lazy?: boolean };
  large: { width: number; height: number; className?: string };
  fallback?: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);
  const lang = useAtlas((s) => s.lang);
  if (failed === src) return <>{fallback}</>;
  const size = thumb.width !== undefined ? { width: thumb.width, height: thumb.height } : undefined;
  return (
    <>
      <button onClick={() => setOpen(true)} className={className} aria-label={t("enlarge", lang)}>
        <img src={src} alt="" loading={thumb.lazy ? "lazy" : undefined} {...size} className={thumb.className} style={size} onError={() => setFailed(src)} />
      </button>
      <Lightbox open={open} onClose={() => setOpen(false)} caption={caption}>
        <img src={src} alt="" width={large.width} height={large.height} className={large.className ?? "rounded-2xl shadow-[0_12px_40px_rgba(0,0,0,0.45)]"} style={{ width: large.width, height: large.height }} />
      </Lightbox>
    </>
  );
}
