import type { ReactNode } from "react";
import type { Holder, Lang, Localized } from "../lib/types";
import { useAtlas } from "../store";
import { LINK } from "./LinkedText";

/** Who holds an office, wherever a card says so (M313). The data writes it one way on every kind of card:
 * `{ title, name }`, the holder under `name` as `{ zh, en, id? }` (schema/types.json Seat and Holder), where `id` is
 * the person's card and is there exactly when they have one. Each kind's definition lists where its seats are
 * (schema/kinds/<kind>.json `seats`); the site draws every one of them with what is in this file, so a holder is a
 * link, or not, by the same rule everywhere. */

/** A holder's name: a link to their card where they have one (the build writes `id` only for a card that exists). */
export function PersonName({ name, lang, className = "text-ink" }: { name: Holder; lang: Lang; className?: string }) {
  const select = useAtlas((s) => s.select);
  const id = name.id;
  if (!id) return <span className={className}>{name[lang]}</span>;
  return (
    <button onClick={() => select(id)} className={`${className} text-left ${LINK}`}>
      {name[lang]}
    </button>
  );
}

/** Several holders, separated as the language separates a list. */
export function PersonList({ people, lang }: { people: Holder[]; lang: Lang }) {
  return (
    <>
      {people.map((n, i) => (
        <span key={n.en}>
          {i > 0 && (lang === "zh" ? "、" : ", ")}
          <PersonName name={n} lang={lang} />
        </span>
      ))}
    </>
  );
}

/** A seat as a row of a card's table (`Rows`): its title, then its holder. */
export function seatRow(seat: { title: Localized; name: Holder }, lang: Lang, className?: string): [string, ReactNode] {
  return [seat.title[lang], <PersonName key={seat.name.en} name={seat.name} lang={lang} className={className} />];
}
