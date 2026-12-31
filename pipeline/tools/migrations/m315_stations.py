"""M315, once: a station says what it serves (`serves: rail | metro`).

Until M315 the site told a metro station from a railway station by the card's `source` (the string the region build
stamps on what it lays out, "generated:metro"). What a station serves is a fact of the station, so it is a field,
required on every station (schema/kinds/place.json). The region build writes it on the stations it lays out; this
script writes it on the stations written by hand in world/places, which are all railway stations (the metro's are
laid out by the build from the generator's lines and have no record).

    .venv/bin/python pipeline/tools/migrations/m315_stations.py          # report
    .venv/bin/python pipeline/tools/migrations/m315_stations.py --write  # edit world/places/*.yaml

On converted data it finds nothing to do."""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m313_lib import nodes, run, sources  # noqa: E402
from m315_states import add_after, key_of  # noqa: E402


def stations(root):
    """Every mapping of the file that is a station that does not say what it serves yet (a place, or a member of a group)."""
    seen = [root, *(v for _p, _k, v in nodes(root))]
    return [n for n in seen if isinstance(n, yaml.MappingNode) and (s := key_of(n, "subtype")[1]) is not None
            and s.value == "station" and key_of(n, "serves")[0] is None]


def expect(old):
    def walk(o):
        if isinstance(o, dict):
            o = {k: walk(v) for k, v in o.items()}
            if o.get("subtype") == "station" and "serves" not in o:
                o["serves"] = "rail"
            return o
        return [walk(v) for v in o] if isinstance(o, list) else o
    return walk(old)


if __name__ == "__main__":
    run(__doc__, sources("places/*.yaml"), lambda root, text: [add_after(text, n, "subtype", "serves: rail") for n in stations(root)], expect)
