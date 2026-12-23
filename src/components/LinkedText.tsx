import { useMemo, type ReactNode } from "react";
import { displayName } from "../lib/i18n";
import { linkPattern, personNames } from "../lib/people";
import type { AtlasData, Lang } from "../lib/types";
import { useAtlas } from "../store";

/** How a link to another card looks inside text: a dotted underline, the accent on hover. */
export const LINK = "underline decoration-dotted underline-offset-2 hover:text-accent";

/** Card text with its links (M205, M218): each [[id]] written as that place's, party's, organisation's or person's name,
 * and every full name of a person with a card, wherever the text names them, a link to their card. `self`: the person
 * whose own card this is, not linked to itself. */
export function LinkedText({ text, lang, data: given, self }: { text: string; lang: Lang; data?: AtlasData; self?: string }) {
  const select = useAtlas((s) => s.select);
  const stored = useAtlas((s) => s.data);
  const data = given ?? stored;
  // matching every name is the costly part: done once per text, not on every render
  const nodes = useMemo(() => (data ? link(text, lang, data, self, select) : [text]), [text, lang, data, self, select]);
  return <>{nodes}</>;
}

function link(text: string, lang: Lang, data: AtlasData, self: string | undefined, select: (id: string) => void): ReactNode[] {
  const names = personNames(data)[lang];
  // "3rd Infantry Division" is a name several states' armies could use: it links only on a card of the force's own state
  const card = data.entities[useAtlas.getState().selectedId ?? ""];
  const home = card && (card.kind === "bloc" || card.kind === "conflict" ? undefined : (card.state ?? [card.id, ...(card.ancestors ?? [])].find((a) => data.entities[a]?.subtype === "country")));
  const elsewhere = (id: string, name: string) => {
    const e = data.entities[id];
    return e?.kind === "force" && !!home && e.state !== home && /^(?:\d|第)/.test(name);
  };
  const button = (key: string | number, id: string, label: string) => (
    <button key={key} onClick={() => select(id)} className={LINK}>
      {label}
    </button>
  );
  const plain = (s: string, base: number): ReactNode[] => {
    if (!names.re || !s) return [s];
    const out: ReactNode[] = [];
    let last = 0;
    for (const m of s.matchAll(names.re)) {
      const id = names.ids.get(m[1]);
      if (!id || id === self || elsewhere(id, m[1])) continue;
      out.push(s.slice(last, m.index));
      out.push(button(`n${base + (m.index ?? 0)}`, id, m[1]));
      last = (m.index ?? 0) + m[1].length;
    }
    out.push(s.slice(last));
    return out;
  };
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(linkPattern())) {
    out.push(...plain(text.slice(last, m.index), last));
    const e = data.entities[m[1]];
    out.push(e ? button(m.index ?? 0, e.id, displayName(e, lang)) : m[1]);
    last = (m.index ?? 0) + m[0].length;
  }
  out.push(...plain(text.slice(last), last));
  return out;
}
