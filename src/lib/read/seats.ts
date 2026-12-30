import { SEATS, type SeatSpec } from "../schema/tables.gen";
import type { Entity, Holder } from "../types";

/** Who a card seats (M313). Where a kind's card names the holder of an office is said in its definition
 * (schema/kinds/<kind>.json `seats`, generated as SEATS), each with what its holder is: `card` (a person with a card,
 * tied by id), `listed` (a person of the registry, with no card from this seat) or `named` (a name only). Nothing
 * finds holders by looking for a key called `name`. */

function at(x: unknown, steps: string[], out: Holder[]): void {
  if (x === null || typeof x !== "object") return;
  const [step, ...rest] = steps;
  const many = step.endsWith("[]");
  const below = (x as Record<string, unknown>)[many ? step.slice(0, -2) : step];
  for (const v of many && Array.isArray(below) ? below : below === undefined ? [] : [below]) {
    if (rest.length) at(v, rest, out);
    else if (v !== null && typeof v === "object") out.push(v as Holder);
  }
}

/** The holders a card names at one of its seats. */
function holdersAt(e: Entity, seat: SeatSpec): Holder[] {
  const out: Holder[] = [];
  at(e, seat.at.split("."), out);
  return out;
}

/** Every person a card seats who is a person of the atlas (a seat whose holder is `card` or `listed`); the holders
 * who are a name only (a company's chief) are left out: they are no one a text could mean or link. */
export function seatedPeople(e: Entity): Holder[] {
  return SEATS[e.kind].filter((s) => s.holder !== "named").flatMap((s) => holdersAt(e, s));
}
