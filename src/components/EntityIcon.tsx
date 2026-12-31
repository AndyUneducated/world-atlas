import { SPECIAL_STATUS_ICON, STATION_SERVICE_ICON, TYPE_ICON } from "../lib/schema/icons.gen";
import { isA, typeOf } from "../lib/read";
import type { Entity } from "../lib/types";

/** The icon of the kind of thing a card is. Which icon each type of each kind has is said in the cards' definition
 * (`icon` in schema/enums.json: the type's own, or its enumeration's), from which scripts/gen-schema.mjs writes
 * TYPE_ICON (M313); a type with no icon there does not pass `build.py --check`, so there is no icon to fall back on.
 * Two cards differ from their type's icon by another of their facts: a station by what it serves (`serves`, whose
 * values have their icons in the same definition) and a city under special rules. */
export function EntityIcon({ entity, className }: { entity: Entity; className?: string }) {
  const props = { className, strokeWidth: 1.8 };
  if (isA(entity, "place", "station") && entity.serves) {
    const Service = STATION_SERVICE_ICON[entity.serves];
    return <Service {...props} />;
  }
  if (isA(entity, "division", "locality") && entity.special_status) return <SPECIAL_STATUS_ICON {...props} />;
  const Icon = TYPE_ICON[entity.kind][typeOf(entity)];
  if (!Icon) throw new Error(`${entity.id}: no icon for ${entity.kind} type ${JSON.stringify(typeOf(entity))} (schema/enums.json)`);
  return <Icon {...props} />;
}
