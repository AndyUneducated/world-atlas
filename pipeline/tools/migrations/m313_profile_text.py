"""M313, once: an organisation's profile values are text.

Four values in world/party-structure/organizations.yaml were written bare (`zh: 30`, `en: 14`), which YAML reads as
numbers; the card's definition (schema/kinds/organization.json: `profile[].value` is text in zh and en) refuses
them. Each is quoted, so it is the same characters as text.

    .venv/bin/python pipeline/tools/migrations/m313_profile_text.py          # report
    .venv/bin/python pipeline/tools/migrations/m313_profile_text.py --write
"""
import copy

import yaml

import m313_lib as lib


def edits_of(root, text):
    for path, _key, v in lib.nodes(root):
        if path[-3:-1] == ("profile", "[]") and path[-1] == "value" and isinstance(v, yaml.MappingNode):
            for k, x in v.value:
                if isinstance(x, yaml.ScalarNode) and x.tag != "tag:yaml.org,2002:str":
                    yield (*lib.span(x), f"'{x.value}'")


def expect(data):
    def fix(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "profile" and isinstance(v, list):
                    for row in v:
                        if isinstance(row.get("value"), dict):
                            row["value"] = {l: str(t) if not isinstance(t, str) else t for l, t in row["value"].items()}
                fix(v)
        elif isinstance(x, list):
            for v in x:
                fix(v)
        return x
    return fix(copy.deepcopy(data))


if __name__ == "__main__":
    lib.run(__doc__, lib.sources("party-structure/*.yaml", "politics.yaml", "companies/*.yaml"), edits_of, expect)
