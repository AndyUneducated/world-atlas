"""M313, once: one way of writing who holds an office, in the sources as in the built cards.

A seat is `{title: {zh, en}, name: {zh, en}}` wherever a record names who heads or holds something, and each kind's
definition (schema/kinds/<kind>.json `seats`) says where its seats are and what each one's holder is: a person with a
card, a person of the registry, or a name only. Until M313 the sources had four other spellings:

- a party's `leader: {zh, en}` with its title beside it in `leader_title`  → `leader: {name: {zh, en}, title: {zh, en}}`
  (title only where the party writes one: the party's kind gives the usual one);
- an organisation's or company's `leader: {title, name}`, built as `head`    → `head:` in the source too;
- a company's `chief: {title, holder}`, so named because every `name` on a card was taken for a registered person
                                                                              → `chief: {title, name}`; that a chief
  is a name only is now said by the company's definition (holder: named), not by the key;
- a bloc's `leader: <state>`, built a second time as `leader_nation`          → `leader_nation:` in the source.

    .venv/bin/python pipeline/tools/migrations/m313_seats.py          # report
    .venv/bin/python pipeline/tools/migrations/m313_seats.py --write
"""
import copy

import yaml

import m313_lib as lib

ORGS = ("organizations", "companies")


def edits_of(root, text):
    line_of = lambda node: (text.rfind("\n", 0, node.start_mark.index) + 1)  # noqa: E731
    for path, key, v in lib.nodes(root):
        if len(path) == 3 and path[1] == "[]":
            top, _, k = path
            if top == "parties" and k == "leader" and isinstance(v, yaml.MappingNode) and not any(kk.value == "name" for kk, _ in v.value):
                record = next(val for p, _k, val in lib.nodes(root) if p == path[:2] and val.start_mark.index <= v.start_mark.index <= val.end_mark.index)
                title = next((x for kk, x in record.value if kk.value == "leader_title"), None)
                name = text[slice(*lib.span(v))]
                yield (*lib.span(v), "{ name: " + name + (", title: " + text[slice(*lib.span(title))] if title is not None else "") + " }")
            elif top == "parties" and k == "leader_title":
                end = text.index("\n", v.end_mark.index) + 1
                yield (line_of(key), end, "")
            elif top in ORGS and k == "leader":
                yield (*lib.span(key), "head")
            elif top == "blocs" and k == "leader" and isinstance(v, yaml.ScalarNode):
                yield (*lib.span(key), "leader_nation")
        if len(path) == 5 and path[0] in ORGS and path[2:] == ("company", "chief", "holder"):
            yield (*lib.span(key), "name")


def expect(data):
    data = copy.deepcopy(data)
    for p in data.get("parties") or []:
        if isinstance(p.get("leader"), dict) and "name" not in p["leader"]:  # already a seat: left as it is
            p["leader"] = {"name": p["leader"], **({"title": p.pop("leader_title")} if "leader_title" in p else {})}
    for top in ORGS:
        for o in data.get(top) or []:
            if "leader" in o:
                o["head"] = o.pop("leader")
            chief = (o.get("company") or {}).get("chief")
            if isinstance(chief, dict) and "holder" in chief:
                chief["name"] = chief.pop("holder")
    for b in data.get("blocs") or []:
        if isinstance(b.get("leader"), str):
            b["leader_nation"] = b.pop("leader")
    return data


def same(a, b) -> bool:
    """Equal, and with the keys of every mapping in the same order where order shows (it does not, here)."""
    return a == b


if __name__ == "__main__":
    lib.run(__doc__, lib.sources("politics.yaml", "companies/*.yaml", "registry/blocs.yaml"), edits_of, expect)
