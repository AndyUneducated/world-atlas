"""The pins of the counted debt keep themselves (M327).

world/registry/debt-ceiling.yaml pins how many cases each class of known debt has (atlas/debt.py), and the numbers
only go down. Until M327 a count that fell failed the build until a person lowered the pin by hand to the number the
message gave: a step with nothing to decide. `lower()` does it: a build on a working machine writes each pin that is
above its count down to the count (and deletes the pin of a counted class that has no case left), and says so.

What is not weakened:
  - a count above its pin still fails (debt.file_errors): this module never raises a pin and never writes one that is
    not above its count;
  - a pin higher than in the commit before still fails verify.py and CI (debt.ratchet_errors), case by case;
  - a CI run (the CI variable is set) writes nothing: a pin committed above its count still fails there, so the
    lowered file has to be committed with the change that earned it;
  - a list in debt.yaml that has become empty is still deleted by hand with its pin (deleting a list is an edit to
    another file, with the stage it is due in).

It is the one thing `build.py --check` writes. The module is not among those the map is made with."""
from __future__ import annotations

import os
import re
from pathlib import Path

from . import debt


def counts() -> dict[str, int]:
    """How many cases each class has today: the listed by their lists, the counted by their own data."""
    out = {name: len(cases) for name, cases in debt._lists().items() if isinstance(cases, list)}
    out.update({name: len(cases_of()) for name, (cases_of, _kept) in debt.COUNTED.items()})
    return out


def lower(path: Path = debt.CEILING, have: dict[str, int] | None = None, ci: bool | None = None) -> list[str]:
    """Write every pin that is above its count down to the count; what was done, a line each (nothing in a CI run)."""
    if ci if ci is not None else bool(os.environ.get("CI")):
        return []
    if not path.exists():
        return []
    have = counts() if have is None else have
    text, said = path.read_text(encoding="utf-8"), []
    for name, n in sorted(have.items()):
        m = re.search(rf"^{re.escape(name)}:[ \t]*(\d+)[ \t]*\n?", text, re.M)
        if not m or int(m[1]) <= n:
            continue  # no pin, or a pin at or under the count: the second is a fault the checks report, not this
        if n == 0 and name in debt.COUNTED:
            text = text[:m.start()] + text[m.end():]
            said.append(f"{path.name}: {name} has no case left: its pin (it was {m[1]}) is deleted")
        elif n > 0:
            text = text[:m.start(1)] + str(n) + text[m.end(1):]
            said.append(f"{path.name}: {name} fell from {m[1]} to {n}: its pin is lowered to {n} (commit the file with the change)")
    if said:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return said
