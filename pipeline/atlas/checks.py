"""The checks every command runs: one table (M316, atlas/pipeline.py).

A row is a check, registered once, with what it needs. `--check` runs the rows that need only the sources; `--lint`,
`--text` and a full build those that need the sources and the cards, before anything is written; verify.py every row,
its own (needs: output, registered in verify.py) included, on the files as written. So a check cannot be in one
command and missing from another, and none is called from two places.

Each check lives in the module of what it checks; this module only lists them. Add a row when a new rule gets its
check (docs/engineering.md: every fault class fixed leaves a check that fails the build). Known debt is set aside by
atlas/debt.py and nowhere else.

Until M316 the sources' checks stood in World.validate (since M331 atlas/worldcheck.py, a module the map's cache key
does not hold) and (for --lint only) lint.source_errors, the fact checks in
facts.py, and the card checks were called from both bodies of build.py and again, wrapped, from verify.py."""
from __future__ import annotations

import json

from . import ages, agree, belong, careers, debt, figures, insignia, linux, lint, military, noticed, numerics, orders, partyorg, people, pictures, pipeline, plots, ranks, schema, seen, traits, worldcheck
from .cardstage import SOURCE_KEYS_REWRITTEN, slim
from .pipeline import Have, check
from .world import TEXT_KEYS

SOURCES, CARDS = ("sources",), ("sources", "cards")
# the kinds of card the map stage makes (the others are made by the cards stage from source records of their own)
MAP_KINDS = ("division", "natural", "route", "place")


# ---- the sources ------------------------------------------------------------------------------------------------------

@check("the sources hold together", *SOURCES)
def _sources(h: Have) -> list[str]:
    return worldcheck.source_errors(h.world)


@check("the pipeline's steps and checks hold together (M316)", *SOURCES)
def _pipeline(h: Have) -> list[str]:
    return pipeline.definition_errors()


@check("the map's arithmetic is the same on every machine of one kind (M316)", *SOURCES)
def _numerics(h: Have) -> list[str]:
    return numerics.errors()


@check("the record of the Linux build is there, and is a Linux build's (M316)", *SOURCES)
def _linux_record(h: Have) -> list[str]:
    return linux.form_errors()


@check("a short name is made of its full name, and the full name says the same in both languages (M323)", *SOURCES)
def _names(h: Have) -> list[str]:
    return traits.name_errors(h.world)


@check("a state's general officers are within the band of its regime and regular strength (M324)", *SOURCES)
def _rank_bands(h: Have) -> list[str]:
    return ranks.errors(h.world)


@check("the ranks a career states rise with its years and do not pass the card's rank (M324)", *SOURCES)
def _career_ranks(h: Have) -> list[str]:
    return ranks.career_errors(h.world)


@check("English text names a rank as the state's own ladder does (M324)", *SOURCES)
def _rank_words(h: Have) -> list[str]:
    return ranks.word_errors(h.world)


# M318: a career is a list of records. The table of what each family of regimes holds, and what needs only the sources
@check("the table of careers states every measure for every family of regimes (M318)", *SOURCES)
def _career_table(h: Have) -> list[str]:
    return careers.file_errors(h.world)


@check("no post starts before its body was founded (M318)", *SOURCES)
def _founding(h: Have) -> list[str]:
    return careers.founding_errors(h.world)


@check("nobody joined a party before it was founded (M318)", *SOURCES)
def _joined(h: Have) -> list[str]:
    return careers.join_errors(h.world)


@check("a seat's former holders follow one another (M318)", *SOURCES)
def _succession(h: Have) -> list[str]:
    return careers.succession_errors(h.world)


@check("a campaign medal is not dated before its war (M318)", *SOURCES)
def _campaign_medals(h: Have) -> list[str]:
    return careers.award_errors(h.world)


@check("a conflict's English name carries no article (M318)", *SOURCES)
def _war_names(h: Have) -> list[str]:
    return careers.war_name_errors(h.world)


@check("a conflict's commanders were of age in its years (M318)", *SOURCES)
def _war_commanders(h: Have) -> list[str]:
    return careers.commander_errors(h.world)


@check("the career entries the documents show writers pass the rules (M318)", *SOURCES)
def _career_examples(h: Have) -> list[str]:
    return careers.example_errors(h.world)


@check("no age a card gives is beyond what a life allows (M327)", *SOURCES)
def _ages(h: Have) -> list[str]:
    return ages.errors(h.world)


@check("one thing has one name: text that names a card in one language names it in the other by that card's name (M327)", *SOURCES)
def _one_name(h: Have) -> list[str]:
    return agree.name_errors(h.world)


@check("a year written beside a conflict's link is a year of that conflict, and its end where the text says it ended (M327)", *SOURCES)
def _war_years(h: Have) -> list[str]:
    return agree.year_errors(h.world)


@check("a party or organisation names its own people in both languages of a text or in neither (M327)", *SOURCES)
def _leaders(h: Have) -> list[str]:
    return agree.leader_errors(h.world)


@check("a region has what it needs to be built", *SOURCES)
def _regions(h: Have) -> list[str]:
    return lint.source_errors(h.world)


@check("the lists of known debt are in order (M314)", *SOURCES)
def _debt(h: Have) -> list[str]:
    return debt.file_errors()


@check("known debt only shrinks (M314)", *SOURCES, holds="publish")
def _ratchet(h: Have) -> list[str]:
    return debt.ratchet_errors()


@check("a picture drawn since the commit before carries a record that someone looked at it (M327)", *SOURCES, holds="publish")
def _seen(h: Have) -> list[str]:
    return seen.errors()


@check("the registers of things noticed and of plots used are in form, and nothing noticed is due at a stage that is done (M328)", *SOURCES)
def _registers(h: Have) -> list[str]:
    return noticed.form_errors() + plots.errors()


@check("a thing noticed leaves the register only with its ruling (M328)", *SOURCES, holds="publish")
def _noticed(h: Have) -> list[str]:
    return noticed.shrink_errors()


# ---- the cards --------------------------------------------------------------------------------------------------------

def source_key_errors(base: dict, cards: dict, world) -> list[str]:
    """M312: every key of a source record is in the built card as the source has it, its text's {{tokens}} filled as
    the build fills them. A key the cards stage does not carry (a new field of a registry country, say) would be
    missing from the data, and a reader would meet a card without it. Reported once per key, with how many cards
    and the first of them."""
    off: dict[str, list[str]] = {}
    for eid, src in base.items():
        built = cards.get(eid)
        if built is None:
            continue
        for k, v in slim(src).items():
            if k in SOURCE_KEYS_REWRITTEN:
                continue
            v = figures.filled(v, eid, cards, world)
            if k not in built or json.dumps(built[k], sort_keys=True, default=str) != json.dumps(v, sort_keys=True, default=str):
                off.setdefault(k, []).append(eid)
    return [f"source key {k!r} is not in the built data as the sources have it on {len(ids)} cards (first: {ids[0]}): a full build is "
            f"needed (it is no text key: atlas/world.py TEXT_KEYS), or a step rewrites it" for k, ids in sorted(off.items())]


def text_key_errors(base: dict, cards: dict) -> list[str]:
    """A text key (atlas/world.py TEXT_KEYS) is the sources' alone: the map is built without them, and no step may
    write one onto a card whose source does not state it."""
    off: dict[str, list[str]] = {}
    for eid, src in base.items():
        for k in TEXT_KEYS:
            if k in cards.get(eid, {}) and k not in src:
                off.setdefault(k, []).append(eid)
    return [f"text key {k!r} is on {len(ids)} cards whose sources do not state it (first: {ids[0]}): a step of the build writes it; "
            f"it is no text key (atlas/world.py TEXT_KEYS), or the step must not write it" for k, ids in sorted(off.items())]


@check("every card says where it belongs, one way, and every link has its card (M312)", *CARDS)
def _contract(h: Have) -> list[str]:
    return belong.contract_errors(h.world, h.cards)


@check("a source names only generated cards the Linux build has (M316)", *CARDS)
def _linux_references(h: Have) -> list[str]:
    return linux.reference_errors(h.world, {eid for eid in h.cards if eid not in h.base and h.cards[eid].get("kind") in MAP_KINDS})


@check("every source key is in the built data as the sources have it (M312)", *CARDS)
def _source_keys(h: Have) -> list[str]:
    return source_key_errors(h.base, h.cards, h.world)


@check("a text key is the sources' alone (M315)", *CARDS)
def _text_keys(h: Have) -> list[str]:
    return text_key_errors(h.base, h.cards)


@check("every card is as its kind's definition says (M313)", *CARDS)
def _schema(h: Have) -> list[str]:
    return schema.card_errors({eid: slim(e) for eid, e in h.cards.items()})


@check("each seat's holder is what the seat says: a card, a registered person, a name (M313)", *CARDS)
def _seats(h: Have) -> list[str]:
    return people.seat_errors(h.world, h.cards)


@check("a rank is one of its state's ladder (M229)", *CARDS)
def _ranks(h: Have) -> list[str]:
    return military.rank_errors(h.world, h.cards)


@check("every typed career passes the rules of a career (M318)", *CARDS)
def _careers(h: Have) -> list[str]:
    return careers.career_errors(h.world, h.cards)


@check("each state's careers are within the shares of its family of regimes (M318)", *CARDS)
def _career_shares(h: Have) -> list[str]:
    return careers.share_errors(h.world, h.cards)


@check("every band of careers can be met from the facts a writer may not change (M318)", *CARDS)
def _career_reach(h: Have) -> list[str]:
    return careers.reach_errors(h.world, h.cards)


@check("a seat has one holder at a time (M318)", *CARDS)
def _one_holder(h: Have) -> list[str]:
    return careers.seat_errors(h.world, h.cards)


# M314: facts are fields. A force's arm, number and echelon, a person's honours and party, a record a card claims and a
# figure its text quotes are fields; names and prose are not read for them.
for _name, _fn in (
    ("each honour is a record its order bears out (M314)", orders.honour_errors),
    ("a person's party is a field, tied to their party line (M314)", people.party_errors),
    ("a seat of a state's government is held for a party of that state (M317)", partyorg.seat_party_errors),
    ("a force's name agrees with its number and echelon (M314)", military.name_errors),
    ("a state's forces are numbered as its numbering says (M314)", military.numbering_errors),
    ("the forces under a force are not stronger than it (M314)", military.strength_errors),
    ("the insignia registry is keyed by branch, arm and id (M314)", insignia.registry_errors),
    ("a record a card claims holds (M314)", figures.record_errors),
    ("a figure card text quotes is a token (M314)", figures.quote_errors),
    ("a record card text claims is a token (M314)", figures.claim_errors),
    ("no token is left unfilled (M314)", figures.unfilled_errors),
    ("a road is of a class its state's road system names; a station serves what its lines are (M315)", traits.card_errors),
    ("card text calls a road what its state's road system calls it (M317)", traits.road_word_errors),
    ("a division's text links only streets that run in it or in its city (M317)", lint.street_link_errors),
):
    check(_name, *CARDS)(lambda h, fn=_fn: fn(h.world, h.cards))


# The picture files are committed apart from the cards: a stale picture does not stop the data being written (the tool
# that redraws it reads the built cards), it stops them being published.
@check("every picture has its recipe and is what its card says (M316)", "sources", "pictures", "cards", holds="publish")
def _pictures(h: Have) -> list[str]:
    return pictures.errors(h.world, h.cards)
