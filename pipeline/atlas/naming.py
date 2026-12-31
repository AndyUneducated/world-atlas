"""Naming a person from the name pools (M255; rules in docs/names.md): a person's profile — state, language, region and
other tags, religion layer, sex, year of birth — picks a given name and a family name, each weighted by its commonness
(freq), its fit to the birth year (era) and its tags, and puts them together the way the language does.

    namer = Namer()                       # loads world/names/pools/*.yaml and world/names/profiles.yaml
    prof = namer.profile(state="div_mj41d0", sex="f", born=1984, ethnicity="拉诺瓦人", religion="天主教")
    namer.name(prof, rng, taken)          # {"zh": "玛丽亚娜·拉科托马拉拉", "en": "Mariana Rakotomalala", …}
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

from . import languages
from . import pools as P

ROOT = Path(__file__).resolve().parents[2]
PROFILES = ROOT / "world" / "names" / "profiles.yaml"
ERA = re.compile(r"^(\d{4})-(\d{4})$")


@dataclass
class Profile:
    state: str
    lang: str
    sex: str = "u"
    born: int = 1980
    tags: list[str] = field(default_factory=list)   # wanted tags (region, class, ethnicity, state)
    layer: str | None = None                        # a layer the given name comes from (christian_catholic, …)
    family_layer: str | None = None                 # a layer the family name comes from (clan_x, merchant houses, …)
    form: str = "plain"                             # how the name is put together (see Namer.compose)
    avoid_tags: list[str] = field(default_factory=list)  # tags a name must not have (Masovoly bans noble surnames)


def era_fit(e: dict, born: int) -> float:
    if not e.get("era"):
        return 1.0
    a, b = map(int, ERA.match(str(e["era"])).groups())
    if a <= born <= b:
        return 1.0
    gap = a - born if born < a else born - b
    return 0.25 if gap <= 5 else 0.05 if gap <= 15 else 0.005


def tag_fit(e: dict, want: set[str], all_tags: set[str]) -> float:
    """Entries with no tags suit anyone; an entry sharing a wanted tag is favoured; one whose tags are all elsewhere
    (another region, another class) is rare but possible, as people move and marry."""
    t = set(e.get("tags") or [])
    if not t:
        return 1.0
    if t & want:
        return 3.0 * (1 + 0.5 * (len(t & want) - 1))
    return 0.08 if t & all_tags else 1.0


class Namer:
    def __init__(self, pool_paths: list[Path] | None = None, profiles: Path | None = PROFILES):
        self.lists: dict[tuple[str, str, str], list[dict]] = {}   # (lang, kind, layer) → entries
        self.tags: dict[str, set[str]] = {}
        for _path, doc in P.load(pool_paths):
            lang = doc["lang"]
            self.tags.setdefault(lang, set()).update(doc.get("tags") or {})
            for kind, layer, e in P.entries(doc):
                self.lists.setdefault((lang, kind, layer), []).append(e)
        self.profiles = yaml.safe_load(open(profiles, encoding="utf-8")) if profiles and profiles.exists() else {}

    def pick(self, lang: str, kind: str, layer: str, sex: str, born: int, want: set[str], avoid: set[str],
             rng: np.random.Generator, avoid_tags: set[str] = frozenset()) -> dict:
        """One entry of the language's list (or of a layer of it), weighted by commonness, era and tags; never of the
        wrong sex. A layer with nothing that fits falls back to the language's main list."""
        all_tags = self.tags.get(lang, set())
        for lay in ([layer, ""] if layer else [""]):
            xs = self.lists.get((lang, kind, lay)) or []
            w = np.array([
                0.0 if e["o"] in avoid or set(e.get("tags") or []) & avoid_tags
                or (kind == "given" and sex in ("m", "f") and e.get("sex") not in (sex, "u"))
                or (kind == "family" and e.get("sex") in ("m", "f") and sex in ("m", "f") and e["sex"] != sex)
                else P.WEIGHT[e["freq"]] * era_fit(e, born) * tag_fit(e, want, all_tags)
                for e in xs], dtype=float)
            if len(xs) and w.sum() > 0:
                return xs[int(rng.choice(len(xs), p=w / w.sum()))]
        raise ValueError(f"naming: nothing to pick for {lang} {kind} {layer} {sex} {born}")

    def compose(self, prof: Profile, g: dict, f: dict | None, f2: dict | None = None) -> dict:
        """The name as the language writes it: Chinese and Japanese family name first with no dot; a monk's 尊者 before
        the dharma name; others given name first, joined by a dot in Chinese."""
        if prof.form == "family_first":
            return {"zh": f["zh"] + g["zh"], "en": f"{f['o']} {g['o']}"}
        if prof.form == "japanese":
            return {"zh": f["zh"] + g["zh"], "en": f"{g['o']} {f['o']}"}
        if prof.form == "monastic":
            return {"zh": "尊者" + g["zh"], "en": f"Venerable {g['o']}"}
        if prof.form == "single" or f is None:
            return {"zh": g["zh"], "en": g["o"]}
        if prof.form == "double" and f2:
            return {"zh": f"{g['zh']}·{f['zh']}·{f2['zh']}", "en": f"{g['o']} {f['o']} {f2['o']}"}
        return {"zh": f"{g['zh']}·{f['zh']}", "en": f"{g['o']} {f['o']}"}

    def name(self, prof: Profile, rng: np.random.Generator, taken: set[str], avoid_given: set[str] = frozenset(),
             avoid_family: set[str] = frozenset(), tries: int = 200) -> dict:
        """A name no one in `taken` (English full names) has, drawn for the profile; also returns the entries used."""
        want = set(prof.tags)
        for _ in range(tries):
            av = set(prof.avoid_tags)
            g = self.pick(prof.lang, "given", prof.layer or "", prof.sex, prof.born, want, set(avoid_given), rng, av)
            f = f2 = None
            if prof.form == "patronymic":  # Kasiri: the father's given name, from men's names a generation older
                f = self.pick(prof.lang, "given", "", "m", prof.born - 30, want, set(avoid_family), rng)
            elif prof.form not in ("single", "monastic"):
                f = self.pick(prof.lang, "family", prof.family_layer or "", prof.sex, prof.born, want, set(avoid_family), rng, av)
                if prof.form == "double":
                    f2 = self.pick(prof.lang, "family", prof.family_layer or "", prof.sex, prof.born, want, set(avoid_family) | {f["o"]}, rng)
            out = self.compose(prof, g, f, f2)
            if out["en"] not in taken and out["zh"] not in taken:
                return {**out, "given": g, "family": f}
        raise ValueError(f"naming: no free name for {prof}")


CHRISTIAN = re.compile(r"新教|天主教|基督|东正|教会")
MUSLIM = re.compile(r"伊斯兰|穆斯林")


@dataclass
class Told:
    """What a rule of naming is told of the person and of their state's profile."""
    state: str
    st: dict            # the state's profile (world/names/profiles.yaml states)
    rule: dict          # the row of `ethnicities` their card's ethnicity matched, or {}
    ethnicity: str | None
    religion: str | None
    sex: str
    born: int
    rng: np.random.Generator
    person: dict        # the language's own row (world/names/languages.yaml person)
    clans: dict         # world/names/profiles.yaml clans


def _state_layer(p: Profile, t: Told) -> bool:
    """Where the state's profile gives the language one layer of the pools for every name (`state_layer`: the names of
    a court, of a valley), the given and the family name come from it, with the tags it gives. `uncarded`: only for
    people whose card states no ethnicity, and for those whose ethnicity names the same layer. Settles the name: the
    rules after it do not apply."""
    own = (t.st.get("state_layer") or {}).get(p.lang)
    if not own or (own.get("uncarded") and t.ethnicity and t.rule.get("family_layer") != own["layer"]):
        return False
    p.layer, p.family_layer, p.tags = own["layer"], own["layer"], p.tags + list(own.get("tags") or [])
    return True


def _dialect_layers(p: Profile, t: Told) -> None:
    """A name of an overseas dialect group (the state's `diaspora`): the family name from the dialect's layer, the
    given name too for most of the old and some of the young."""
    if t.st.get("diaspora") and (t.rule.get("diaspora") or t.ethnicity is None):
        dialect = t.st["diaspora"][int(t.rng.integers(len(t.st["diaspora"])))]
        p.family_layer = dialect
        if t.rng.random() < (0.8 if t.born < 1985 else 0.35):
            p.layer = dialect


def _house_name(p: Profile, t: Told) -> None:
    """A house or clan name instead of the father's name, for the share of people the language's row gives."""
    if t.rng.random() < t.person["house_name_share"]:
        p.form = "plain"


def _double_surname(p: Profile, t: Told) -> None:
    """Two surnames, as often as the state's profile says (`double_surname`: 1 where every such name has two). A state
    whose people can bear such a name and whose profile does not say is refused (profile_errors, and here)."""
    if "double_surname" not in t.st:
        raise ValueError(f"world/names/profiles.yaml: {t.state} names someone in a language of two surnames and does not state double_surname")
    share = t.st["double_surname"]
    p.form = "double" if share >= 1 or t.rng.random() < share else "plain"


def _muslims_take_no_christian_name(p: Profile, t: Told) -> None:
    if t.religion and not CHRISTIAN.search(t.religion) and MUSLIM.search(t.religion):
        p.avoid_tags += ["catholic", "protestant"]


def _clans_and_layers(p: Profile, t: Told) -> None:
    """The family name of a clan (the one the ethnicity names, else one of the state's `clans`), of a village or of a
    merchant house, an alias, and the layers the state's profile gives by share, birth year, sex and religion."""
    st, rng = t.st, t.rng
    clans = st.get("clans")
    if clans:
        named = next((c for zh, c in t.clans.items() if t.ethnicity and zh in t.ethnicity), None)
        p.family_layer = named or clans[int(rng.integers(len(clans)))]
        if rng.random() < st.get("clan_given_share", 0):
            p.layer = p.family_layer
    if st.get("village_share") and rng.random() < st["village_share"]:
        p.family_layer = "sun_village"
        if rng.random() < 0.5:
            p.layer = "sun_village"
    if st.get("merchant_share") and rng.random() < st["merchant_share"]:
        p.family_layer = "merchant"
    if st.get("alias_share") and rng.random() < st["alias_share"]:
        p.layer, p.form = "alias", "single"
    for row in st.get("layers") or []:
        if "born" in row and not row["born"][0] <= t.born <= row["born"][1]:
            continue
        if "sex" in row and row["sex"] != t.sex:
            continue
        if "religion" in row and not (t.religion and re.search(row["religion"], t.religion)):
            continue
        if "religion" not in row and t.religion is not None and row.get("any_religion") is not True:
            continue  # a row with no religion is for people whose religion is not known (no card)
        if rng.random() < row["share"]:
            p.layer = row["layer"]
            break


# The customs of naming a language's row may name (world/names/languages.yaml person.rules), M315: which language
# follows which is said there, so no rule asks what language it is given.
RULES = {"state_layer": _state_layer, "dialect_layers": _dialect_layers, "house_name": _house_name, "double_surname": _double_surname,
         "muslims_take_no_christian_name": _muslims_take_no_christian_name, "clans_and_layers": _clans_and_layers}


def _choice(rng: np.random.Generator, shares: dict[str, float]) -> str:
    ks = list(shares)
    w = np.array([float(shares[k]) for k in ks])
    return ks[int(rng.choice(len(ks), p=w / w.sum()))]


def build_profile(namer: Namer, rng: np.random.Generator, state: str, sex: str = "u", born: int = 1980,
                  ethnicity: str | None = None, religion: str | None = None, lang: str | None = None,
                  where: str | None = None) -> Profile:
    """A person's naming profile from world/names/profiles.yaml: their card's ethnicity (or, with no card, a language
    drawn by the state's shares, unless `lang` keeps the one their old name was in), the state's tags and layers."""
    prof_all = namer.profiles
    st = (prof_all.get("states") or {}).get(where or "") or (prof_all.get("states") or {}).get(state) or {}
    rule: dict = {}
    if ethnicity is not None:
        rule = next((r for r in prof_all.get("ethnicities") or [] if re.search(r["match"], ethnicity)), {})
        lang = rule.get("lang") or lang
    if not lang:
        if not st.get("langs"):
            raise ValueError(f"world/names/profiles.yaml: {where or state} has no langs: the languages its people are named in, by share")
        lang = _choice(rng, st["langs"])
    person = languages.row(lang)["person"]
    form = rule.get("form") or (st.get("form") if person.get("state_form") else None) or person["form"]
    tags = list((st.get("tags") or {}).get(lang, [])) + list(rule.get("tags") or [])
    for pat, add in ((prof_all.get("tags_by") or {}).get(lang) or {}).items():
        if ethnicity and re.search(pat, ethnicity):
            tags += add
    p = Profile(state=state, lang=lang, sex=sex, born=born, tags=tags, form=form,
                layer=rule.get("given_layer"), family_layer=rule.get("family_layer"), avoid_tags=list(st.get("avoid_tags") or []))
    if religion and CHRISTIAN.search(religion):
        p.avoid_tags.append("islamic")  # a Christian of any people takes no Islamic name
    # the customs of the language, in the order its row gives them (world/names/languages.yaml person.rules)
    told = Told(state=state, st=st, rule=rule, ethnicity=ethnicity, religion=religion, sex=sex, born=born, rng=rng,
                person=person, clans=prof_all.get("clans") or {})
    for name in person["rules"]:
        if RULES[name](p, told):
            break  # the rule settled the name
    return p


def trait_errors(profiles: Path = PROFILES) -> list[str]:
    """What a state's profile says of its own custom is written as such (build.py --check, atlas/traits.py)."""
    doc = (yaml.safe_load(open(profiles, encoding="utf-8")) or {}) if profiles.exists() else {}
    out = []
    for sid, st in (doc.get("states") or {}).items():
        st = st or {}
        if not (isinstance(st.get("langs"), dict) and st["langs"]):
            out.append(f"world/names/profiles.yaml: {sid}: no langs: the languages its people are named in, by share")
        share = st.get("double_surname")
        if share is not None and not (isinstance(share, (int, float)) and not isinstance(share, bool) and 0 <= share <= 1):
            out.append(f"world/names/profiles.yaml: {sid}: double_surname is the share of its Spanish names that have two surnames (0 to 1)")
        if share is None and set(languages.with_rule("double_surname")) & set(st.get("langs") or {}):
            out.append(f"world/names/profiles.yaml: {sid}: names people in a language of two surnames and does not state double_surname (the "
                       f"share of those names with two surnames: 1 where they all have)")
    clans = doc.get("clans")
    if not (isinstance(clans, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in clans.items())):
        out.append("world/names/profiles.yaml: clans maps a clan an ethnicity names to the layer of its family names")
    return out


def profile_errors(namer: Namer, states_with_people: set[str]) -> list[str]:
    """world/names/profiles.yaml names only languages, layers and tags the pools have, and every state with people
    has a profile."""
    out = []
    langs = {lang for lang, _k, _l in namer.lists}
    layers = {(lang, lay) for lang, _k, lay in namer.lists if lay}
    prof = namer.profiles
    for r in prof.get("ethnicities") or []:
        if r.get("lang") not in langs:
            out.append(f"ethnicity {r.get('match')!r}: no pool for {r.get('lang')}")
        for k in ("given_layer", "family_layer"):
            if r.get(k) and (r.get("lang"), r[k]) not in layers:
                out.append(f"ethnicity {r.get('match')!r}: {r.get('lang')} has no layer {r[k]}")
        if bad := set(r.get("tags") or []) - namer.tags.get(r.get("lang"), set()):
            out.append(f"ethnicity {r.get('match')!r}: tags {sorted(bad)} are not in the {r.get('lang')} pools")
    for lang, pats in (prof.get("tags_by") or {}).items():
        for pat, add in pats.items():
            if bad := set(add) - namer.tags.get(lang, set()):
                out.append(f"tags_by {lang} {pat!r}: tags {sorted(bad)} are not in its pools")
    for sid, st in (prof.get("states") or {}).items():
        for lang in st.get("langs") or {}:
            if lang not in langs:
                out.append(f"{sid}: no pool for {lang}")
        for lang, ts in (st.get("tags") or {}).items():
            if bad := set(ts) - namer.tags.get(lang, set()):
                out.append(f"{sid}: tags {sorted(bad)} are not in the {lang} pools")
        for layered in languages.with_rule("clans_and_layers"):  # the languages whose names come in layers by region and clan
            for lay in [row["layer"] for row in st.get("layers") or []] + list(st.get("clans") or []):
                if (layered, lay) not in layers:
                    out.append(f"{sid}: {layered} has no layer {lay}")
        for lang, own in (st.get("state_layer") or {}).items():
            if not (isinstance(own, dict) and set(own) <= {"layer", "tags", "uncarded"} and (lang, own.get("layer")) in layers):
                out.append(f"{sid}: state_layer.{lang} gives a layer of the {lang} pools (layer), and may give tags and uncarded: true")
            elif "state_layer" not in languages.row(lang)["person"]["rules"]:
                out.append(f"{sid}: state_layer.{lang}, and {lang} is not named by that rule (world/names/languages.yaml person.rules)")
        for d in st.get("diaspora") or []:
            if ("zh", d) not in layers:
                out.append(f"{sid}: zh has no layer {d}")
    for sid in sorted(states_with_people - set(prof.get("states") or {})):
        out.append(f"{sid}: has people but no naming profile")
    return out
