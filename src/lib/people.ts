import RULES from "./people-rules.json";

/** The person cards' shared rules (people-rules.json, also read by pipeline/atlas/people.py). */
export const NOW: number = RULES.now;
export const ROLE_ORDER: readonly string[] = RULES.role_order;

/** A [[id]] link in card text, matched globally; group 1 is the id. A new RegExp each call: a global one keeps state. */
export const linkPattern = () => new RegExp(RULES.link, "g");

/** Where a role stands in ROLE_ORDER; an unknown role after all the known ones. */
export const roleRank = (role?: string) => {
  const i = ROLE_ORDER.indexOf(role ?? "");
  return i < 0 ? ROLE_ORDER.length : i;
};
