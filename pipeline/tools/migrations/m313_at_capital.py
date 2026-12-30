"""M313, once: `at` and `capital` each mean one thing.

`at` was three things: on a party's seats, branches and posts and on a climate, the card where it is held (an id);
on a place, a fixed spot in its region's frame (`at: [x, y]`, design km, a build input); on a licence plate's emblem,
which side it sits on (`at: mid`). `at` now always names a card:

- a place's `at: [x, y]`          → `at_km: [x, y]` (read by the build only; the card carries `center`)
- a plate emblem's `at: mid`      → `align: mid`

`capital` was a city's id on every state but China and the United States, whose capitals are not on the map and were
written as names. `capital` is now always a city's id:

- a country's `capital: {zh, en}` → `capital_name: {zh, en}`

    .venv/bin/python pipeline/tools/migrations/m313_at_capital.py          # report
    .venv/bin/python pipeline/tools/migrations/m313_at_capital.py --write
"""
import copy

import yaml

import m313_lib as lib

EMBLEMS = ("emblem", "emblem2")


def renamed(key, text, new):
    start, end = lib.span(key)
    quote = text[start] if text[start] in "\"'" else ""
    return start, end, f"{quote}{new}{quote}"


def edits_of(root, text):
    for path, key, v in lib.nodes(root):
        if path == ("places", "[]", "at") and isinstance(v, yaml.SequenceNode):
            yield renamed(key, text, "at_km")
        elif path == ("countries", "[]", "capital") and isinstance(v, yaml.MappingNode):
            yield renamed(key, text, "capital_name")
        elif len(path) >= 2 and path[-1] == "at" and path[-2] in EMBLEMS and path[0] == "states":
            yield renamed(key, text, "align")


def expect(data):
    data = copy.deepcopy(data)
    for p in data.get("places") or []:
        if isinstance(p.get("at"), list):
            p["at_km"] = p.pop("at")
    for c in data.get("countries") or []:
        if isinstance(c.get("capital"), dict):
            c["capital_name"] = c.pop("capital")

    def emblems(x, top):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in EMBLEMS and isinstance(v, dict) and "at" in v:
                    v["align"] = v.pop("at")
                emblems(v, top)
        elif isinstance(x, list):
            for v in x:
                emblems(v, top)
    emblems(data.get("states"), "states")
    return data


if __name__ == "__main__":
    lib.run(__doc__, lib.sources("places/*.yaml", "registry/countries.yaml", "registry/plates.yaml"), edits_of, expect)
