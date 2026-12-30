"""Every type a card can carry has a name the site can show (M298).

A card looks its type up in a table of names in the site's code (src/lib/i18n.ts and a few components). Until M312 a
type with no entry there did not fail: the card fell back to a general word, or to the raw id. That is how 326
regiments, battalions, garrisons and sectors came to be labelled "Armed forces" after M262 added their types to the
pipeline only. Since M312 the site has no such fallback (typeName throws), so these two checks are what keeps a
nameless type out of a build:

- list_errors (world.validate: --check, --lint and every build): each list of allowed values in the pipeline is
  covered by its table, so a new type is refused until it has a name, before any card uses it;
- data_errors (verify.py): each value in the built entities.json is covered, following i18n.ts typeName, which
  also catches values that come from no list (a place's subtype), a force, order or route with no type at all, and a
  person who is seated or holds a post but has no line after their name (M311: the line is `post`, from their card).

SUBTYPE_LABELS is one table for places, features, organisations and divisions, so the check cannot tell a place
filed under an organisation's type from one with a name of its own. data_errors also asks that every type of place
in the data has an icon of its own: a `case` in src/components/EntityIcon.tsx (else it gets the government icon).

A table that cannot be found or read is itself an error, so renaming one cannot switch its check off.
"""
from __future__ import annotations

from . import conflicts, military, orders, partyorg
from . import world as W

I18N = "i18n.ts"
# (what the values are, the allowed values, file from src/lib, the table)
LISTS = (
    ("force type", military.TYPES, I18N, "FORCE_TYPES"),
    ("order type", orders.TYPES, I18N, "ORDER_TYPES"),
    ("organisation type", W.ORG_TYPES, I18N, "SUBTYPE_LABELS"),
    ("natural feature", W.FEATURE_SUBTYPES, I18N, "SUBTYPE_LABELS"),
    ("division level", W.DIVISION_SUBTYPES, I18N, "SUBTYPE_LABELS"),
    ("road or rail network", tuple(W.NETWORK_CLASS), I18N, "NETWORK_LABELS"),
    ("name language", W.NAME_LANGS, I18N, "NAME_LANG_LABELS"),
    ("name language tag", W.NAME_LANGS, I18N, "NAME_TAGS"),
    ("branch of the armed forces", W.FORCE_BRANCHES, "../components/Nation.tsx", "FORCE_BRANCH"),
    ("electoral system", W.POLITICS_SYSTEMS, "politics.ts", "SYSTEM_NAMES"),
    ("chamber basis", W.CHAMBER_BASES, "../components/Politics.tsx", "BASIS_NAMES"),
    ("party standing", (*W.PARTY_STANDINGS, *W.UNSEATED_STANDINGS), "../components/Politics.tsx", "STANDING_KEYS"),
    ("conflict status", conflicts.STATUS, "../components/Conflict.tsx", "WAR_STATUS"),
    ("standing in an international", partyorg.STATUSES, "../components/PartyOrg.tsx", "INTL_STATUS"),
)
_TABLES: dict[tuple[str, str], frozenset[str]] = {}
ICONS = W.ROOT / "src" / "components" / "EntityIcon.tsx"


def icon_errors(ents: dict) -> list[str]:
    """Every type of place in the data has a `case` in EntityIcon.tsx."""
    import re
    src = ICONS.read_text(encoding="utf-8") if ICONS.exists() else ""
    place = src.split('entity.kind === "place"', 1)[-1].split("\n  }\n", 1)[0] if 'entity.kind === "place"' in src else ""
    cases = set(re.findall(r'case "(\w+)":', place))
    if not cases or cases & {"country", "river"}:  # nothing found, or the cut ran on into the divisions' and features' switch
        return ["src/components/EntityIcon.tsx: the places' switch was not found (renamed or moved? update pipeline/atlas/labels.py)"]
    types = {e.get("subtype") for e in ents.values() if e.get("kind") == "place"} - {None}
    untyped = [f"{e['id']}: a place with no type, so it has no icon or label of its own" for e in ents.values() if e.get("kind") == "place" and not e.get("subtype")]
    return untyped + [f"place type {t!r} has no icon of its own in src/components/EntityIcon.tsx" for t in sorted(types - cases)]



def table(file: str, const: str) -> frozenset[str]:
    """The keys of one table of names; raises ValueError when the table is not where it is expected."""
    if (file, const) not in _TABLES:
        try:
            keys = W.ts_names(file, const)
        except (OSError, IndexError):
            keys = ()
        if not keys:
            raise ValueError(f"src/lib/{file}: no table {const} (renamed or moved? update pipeline/atlas/labels.py)")
        _TABLES[file, const] = frozenset(keys)
    return _TABLES[file, const]


def _missing(what: str, values, file: str, const: str) -> list[str]:
    try:
        keys = table(file, const)
    except ValueError as e:
        return [str(e)]
    return [f"{what} {v!r} has no name in {const} (src/lib/{file}): cards of that type would show a wrong or raw label"
            for v in sorted(set(values) - keys)]


def list_errors() -> list[str]:
    return [e for row in LISTS for e in _missing(*row)]


def data_errors(ents: dict) -> list[str]:
    """Each type in the built data, by the table typeName (i18n.ts) reads for that kind of card."""
    seen: dict[tuple[str, str, str], set[str]] = {}

    def add(what: str, file: str, const: str, value) -> None:
        if value is not None:
            seen.setdefault((what, file, const), set()).add(value)

    untyped = []

    for e in ents.values():
        kind, sub = e.get("kind"), e.get("subtype")
        if kind in ("force", "order") and not sub or kind == "route" and not e.get("network"):
            untyped.append(f"{e['id']}: a {kind} with no {'network' if kind == 'route' else 'type'}, so its card has no proper label")
        if kind == "person" and (e.get("roles") or (e.get("person") or {}).get("posts")) and not all((e.get("post") or {}).get(l) for l in ("zh", "en")):
            untyped.append(f"{e['id']}: a person who is seated or holds a post, with no line after their name")
        if kind == "force":
            add("force type", I18N, "FORCE_TYPES", sub)
        elif kind == "order":
            add("order type", I18N, "ORDER_TYPES", sub)
        elif kind == "route":
            add("road or rail network", I18N, "NETWORK_LABELS", e.get("network"))
        elif kind not in ("person", "conflict") and sub != "station" and not e.get("title"):
            add(f"{kind} subtype", I18N, "SUBTYPE_LABELS", sub)
        add("special status", I18N, "SPECIAL_LABELS", e.get("special_status"))
        for lang in e.get("names") or {}:
            add("name language", I18N, "NAME_LANG_LABELS", lang)
        if kind == "conflict":
            add("conflict status", "../components/Conflict.tsx", "WAR_STATUS", (e.get("conflict") or {}).get("status"))
        if kind == "party":
            add("party standing", "../components/Politics.tsx", "STANDING_KEYS", e.get("standing"))
        for m in (e.get("international"), *(e.get("member_parties") or [])):
            add("standing in an international", "../components/PartyOrg.tsx", "INTL_STATUS", (m or {}).get("status"))
        nation = e.get("nation") or {}
        for f in (nation.get("military") or {}).get("forces") or []:
            for b in f.get("branches") or []:
                add("branch of the armed forces", "../components/Nation.tsx", "FORCE_BRANCH", b)
        for w in nation.get("wars") or []:
            add("conflict status", "../components/Conflict.tsx", "WAR_STATUS", w.get("status"))
        for leg in (e.get("legislature"), nation.get("legislature")):
            add("electoral system", "politics.ts", "SYSTEM_NAMES", (leg or {}).get("system"))
            for c in (leg or {}, *((leg or {}).get("chambers") or [])):
                add("chamber basis", "../components/Politics.tsx", "BASIS_NAMES", c.get("basis"))
    return untyped + icon_errors(ents) + [x for (what, file, const), values in sorted(seen.items()) for x in _missing(what, values, file, const)]
