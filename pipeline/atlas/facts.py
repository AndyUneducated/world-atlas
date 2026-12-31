"""Facts are fields (M314, docs/engineering.md principle 5): the checks that hold the cards to it, in one place.

A force's arm, number and echelon, a person's honours and party, a record a card claims and a figure its text quotes
are fields; names and prose are not read for them. Each of those has its checks in the module that builds it; this
module only gathers them, so that both builds, --lint and verify.py run the same list and stop on the same faults
(build.py hold_to_facts; verify.py "facts are fields"). Known debt is set aside by atlas/debt.py and nowhere else.

A check is a function (world, entities) -> [problem]. Add one here when a new fact becomes a field."""
from __future__ import annotations

from . import debt


def checks() -> list:
    """Every check, imported here so that this module can be read by the modules it gathers."""
    from . import orders  # noqa: PLC0415
    out: list = [lambda world, entities: debt.file_errors()]
    out.append(orders.honour_errors)  # each honour is a record its order bears out
    from . import people  # noqa: PLC0415
    out.append(people.party_errors)  # a person's party is a field, tied to their party line
    from . import insignia, military  # noqa: PLC0415
    # a force's name agrees with its number and echelon; numbers run without gaps; the forces under a force are not
    # stronger than it; the insignia registry is keyed by branch, arm and id
    out += [military.name_errors, military.numbering_errors, military.strength_errors, insignia.registry_errors]
    from . import figures  # noqa: PLC0415  records hold, figures and records are tokens, no token is left unfilled
    out += figures.CHECKS
    from . import traits  # noqa: PLC0415  M315: a road is of a class its state's road system names; a station serves what its lines are
    out.append(traits.card_errors)
    return out


def errors(world, entities: dict) -> list[str]:
    out: list[str] = []
    for check in checks():
        out += check(world, entities)
    return out
