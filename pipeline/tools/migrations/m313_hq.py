"""M313, once: `hq` is a building and `hq_in` is a division, on every kind of record.

Until M313 `hq` named a city on a party and a party international, a building on an organisation, and either on a
force (858 name a district, a city or the state, 669 a base); a company's city was `hq_city`. One word now means
one thing:

    hq      the building its headquarters is in: a place
    hq_in   the division its headquarters is in: a city, a district, or (a force's) the state

- a party's and an international's `hq`           → `hq_in`
- a company's `company.hq_city`                   → `company.hq_in`
- a force's `hq` that names a division            → `hq_in` (one that names a place stays `hq`)

    .venv/bin/python pipeline/tools/migrations/m313_hq.py          # report
    .venv/bin/python pipeline/tools/migrations/m313_hq.py --write
"""
import copy

import yaml

import m313_lib as lib

DIVISION = ("div_", "country:")


def edits_of(root, text):
    for path, key, v in lib.nodes(root):
        if len(path) == 3 and path[1] == "[]" and path[2] == "hq" and isinstance(v, yaml.ScalarNode):
            if path[0] in ("parties", "internationals") or (path[0] == "forces" and v.value.startswith(DIVISION)):
                yield (*lib.span(key), "hq_in")
        if len(path) == 4 and path[0] in ("organizations", "companies") and path[2:] == ("company", "hq_city"):
            yield (*lib.span(key), "hq_in")


def expect(data):
    data = copy.deepcopy(data)
    for top in ("parties", "internationals", "forces"):
        for r in data.get(top) or []:
            if isinstance(r.get("hq"), str) and (top != "forces" or r["hq"].startswith(DIVISION)):
                r["hq_in"] = r.pop("hq")
    for top in ("organizations", "companies"):
        for o in data.get(top) or []:
            if "hq_city" in (o.get("company") or {}):
                o["company"]["hq_in"] = o["company"].pop("hq_city")
    return data


if __name__ == "__main__":
    lib.run(__doc__, lib.sources("politics.yaml", "companies/*.yaml", "registry/internationals.yaml", "military/*.yaml"), edits_of, expect)
