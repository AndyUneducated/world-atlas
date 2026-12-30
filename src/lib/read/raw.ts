import type { Entity, RawEntity } from "../types";

/** The fields of a card that have a reader (M312, docs/engineering.md §4). They are left out of the type a component
 * sees (`Entity`, the union of the kinds' cards), so a component that reads one does not compile; only the modules of
 * this folder see them, through `raw`.
 *
 * Which fields those are is said once, in the cards' definition: a field marked `$sealed` in schema/kinds/<kind>.json,
 * with the readers to use instead (M313). scripts/gen-schema.mjs leaves each out of the kind's card type and gathers
 * them in `SealedFields` (src/lib/schema/cards.gen.ts). To give another field one reader: mark it `$sealed` there, run
 * `npm run gen`, write the reader in this folder, list the field in ./layer.json, and fix what `tsc` then reports. What
 * cannot be sealed by its type (a table of names, a way of writing a number) is banned by pattern in ./layer.json, which
 * scripts/check-reading-layer.mjs enforces. */
export type { RawEntity, SealedFields } from "../types";

/** A card with its sealed fields, for the readers of this folder alone. */
export const raw = (e: Entity): RawEntity => e as RawEntity;
