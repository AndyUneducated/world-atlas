"""M313, once: a party that stands in no election names its state as `state`.

Until M313 such a party wrote `seated: <state>` (it holds a group of the state's fixed chamber) or `based: <state>`
(it holds none), and the built card repeated the answer three ways (`home`, `seated`, `based`) beside `state`. Whether
a party is seated is already said once, by the chamber's groups naming it (world/divisions `nation.legislature`), and
the build checks the two against each other; so the party's record only needs to name its state, in the word every
other kind uses. (An organisation's `based` is another thing, the division it works from, and stays.)

    .venv/bin/python pipeline/tools/migrations/m313_party_state.py          # report
    .venv/bin/python pipeline/tools/migrations/m313_party_state.py --write
"""
import copy

import m313_lib as lib


def edits_of(root, text):
    for path, key, _v in lib.nodes(root):
        if len(path) == 3 and path[:2] == ("parties", "[]") and path[2] in ("seated", "based"):
            yield (*lib.span(key), "state")


def expect(data):
    data = copy.deepcopy(data)
    for p in data.get("parties") or []:
        for k in ("seated", "based"):
            if k in p:
                assert "state" not in p
                p["state"] = p.pop(k)
    return data


if __name__ == "__main__":
    lib.run(__doc__, lib.sources("politics.yaml"), edits_of, expect)
