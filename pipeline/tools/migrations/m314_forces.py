"""M314, once: what a force is becomes fields, and the insignia registry is keyed by them.

Until M314 a force's service, its kind of troops, its number and whether it is a union's joint force were read out
of its NAME every time the build ran: 31 regular expressions in atlas/insignia.py and 204 more in
world/registry/insignia.yaml chose the charge and the band of 1,480 of 1,527 badges, `number_of` took the number,
`also: [{match: ^联盟}]` found the Ilmaran Union's forces, military.zone_branch found navies by 海军|Navy, and
verify.check_numbering took numbers and formations from names and the numbers no card bears from the prose of the
notes. This script runs that reading ONE last time (the old expressions live on only here) and writes what it finds
into the sources:

    world/military/*.yaml         branch, arms, echelon, number, union, charge / charges on each force that has them
    world/registry/insignia.yaml  services keyed by branch (arm_bands by arm), rules keyed by arm, main by force id,
                                  the union's tradition under the union's id; `also` and the per-force rules go
    world/registry/numbering.yaml which states and unions number by a system of their own, and the numbers no card bears

What the old reading got wrong is not carried over. A number is the force's own (the old reading took the first
ordinal in the name, a parent's as readily as its own, and missed the ones English spells out); a service is what
it is (the old reading made the Marine Corps a navy and a space force an air force because 太空军 contains 空军);
the cases are in m314_forces_by_hand.json (`branch`), and `--as-guessed` writes the old reading instead, which is
how the rewritten insignia step was shown to draw the same 1,527 badges before the corrections were let in.

    .venv/bin/python pipeline/tools/migrations/m314_forces.py            # report
    .venv/bin/python pipeline/tools/migrations/m314_forces.py --write
        [--before FILE]   # the built entities.json to take the states' names and unions from (default: the last build's)

On migrated sources (the registry has no `also` and no pattern keys) it reports 0 edits.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

import yaml

import m313_lib as lib

DRAWN = json.loads(Path(__file__).with_name("m314_forces_drawn.json").read_text(encoding="utf-8"))
HAND = json.loads(Path(__file__).with_name("m314_forces_by_hand.json").read_text(encoding="utf-8"))
REGISTRY = lib.WORLD / "registry" / "insignia.yaml"
NUMBERING = lib.WORLD / "registry" / "numbering.yaml"
BUILT = lib.ROOT / "public" / "data" / "entities.json"
AS_GUESSED = "--as-guessed" in sys.argv

# ------------------------------------------------------------------ the old reading (atlas/insignia.py before M314)

OLD_RULES: list[tuple[str, str]] = [
    ("airborne", r"空降|伞兵|Airborne|Parachut"),
    ("helicopter", r"直升机|Helicopter|Rotary|陆航|Army Aviation"),
    ("drone", r"无人机|Drone|UAV"),
    ("space", r"太空|深空|天军|Space"),
    ("missile", r"导弹|火箭军|Missile|Rocket"),
    ("air_defence", r"防空|雷达|Air Defen[cs]e|Radar"),
    ("air", r"空军|航空|飞行|Air Force|Air Wing|Aviation|Fighter|Bomber|Transport Wing|Airlift|Air Command|Air Mobility|Wing\b"),
    ("submarine", r"潜艇|Submarine"),
    ("marines", r"陆战|Marine"),
    ("amphibious", r"两栖|Amphibious"),
    ("coastal", r"海岸|Coast|灯塔"),
    ("naval", r"海军|舰队|分舰队|水师|巡逻艇|快艇|Navy|Naval|Fleet|Flotilla|Squadron|Boat|Maritime|港"),
    ("armour", r"装甲|坦克|Armou?r|Tank|Panzer|骑兵|Cavalry"),
    ("artillery", r"炮兵|Artillery|Fires"),
    ("engineers", r"工兵|Engineer|Pioneer"),
    ("signals", r"通信|信号|Signal|Communications|电子|Cyber|网络"),
    ("logistics", r"后勤|保障|补给|军需|Logistic|Supply|Sustainment|Quartermaster"),
    ("medical", r"医|卫生|Medical|Surgeon"),
    ("training", r"学院|学校|训练|Academy|School|Training|Cadet"),
    ("special", r"特种|突击|Special|Commando|Ranger|Assault|侦察|Recon"),
    ("mountain", r"山地|高原|山口|Mountain|Highland|Alpine|Pass"),
    ("arctic", r"北极|极地|雪|Arctic|Polar|Snow"),
    ("border", r"边防|边境|边界|Border|Frontier"),
    ("sector", r"停火线|地段|Ceasefire|Sector"),
    ("security", r"宪兵|内卫|安全|Gendarm|Military Police|Internal|Security|Provost"),
    ("guard", r"警卫|卫戍|卫队|仪仗|近卫|守备|警备|Guard|Garrison|Honou?r"),
    ("peacekeeping", r"维和|Peacekeep|Trust"),
    ("militia", r"民兵|赤卫|公社|游击|纵队|Militia|Red Guard|Commune|Guerrilla|Column|Detachment|Partisan"),
    ("mechanised", r"机械化|摩托化|Mechani[sz]ed|Motori[sz]ed"),
    ("infantry", r"步兵|Infantry|Rifle|Grenadier|Fusilier"),
    ("command", r"军区|战区|集团军|军团|Army|Corps|District|Theatre|Command|Group"),
]
# the charges each general rule offers stay in atlas/insignia.py (RULES), keyed by the same arms, in this order
ARMS = [k for k, _ in OLD_RULES]
TYPES = ("armed_forces", "service", "guard", "special", "border", "coast_guard", "gendarmerie", "militia", "peacekeeping", "theatre",
         "district", "command", "fleet", "army", "corps", "division", "brigade", "flotilla", "air_command", "regiment", "battalion",
         "garrison", "sector", "other")
# what a type's own word set off in the old reading (the type was appended to the name before matching): from M314
# the arms a type implies, `arms` on the values of force_type in schema/enums.json
TYPE_ARMS = {t: [k for k, rx in OLD_RULES if re.search(rx, t, re.I)] for t in TYPES}
TYPE_ARMS["coast_guard"].append("coast_guard")
# the armed forces as a whole and a service are higher formations, as an army or a district is (review, S3: every
# force is of at least one arm, its own or its type's)
TYPE_ARMS["armed_forces"].append("command")
TYPE_ARMS["service"].append("command")
# who may be joint: a body, not a formation (`types` on force_branch.joint in schema/enums.json)
JOINT_TYPES = ("armed_forces", "command", "theatre", "district", "garrison", "sector", "other")
# what the English name states that the Chinese patterns did not catch: read by eye, group by group (review, S1)
EN_FACTS = (("air", r"Air Wing|Aviation|Fighter"), ("airborne", r"Airborne"), ("arctic", r"Arctic"), ("armour", r"Tank"), ("artillery", r"Artillery"),
            ("border", r"Border|Frontier"), ("engineers", r"Engineer|Pioneer"), ("helicopter", r"Army Aviation"), ("infantry", r"Grenadier"),
            ("missile", r"Missile|Rocket"), ("mountain", r"Mountain|Pass\b"), ("naval", r"Naval|Maritime"), ("space", r"Space\b"),
            ("special", r"Ranger"), ("security", r"Security"), ("coastal", r"Coast"), ("guard", r"Guard\b"), ("submarine", r"\bSubmarine"))
PINS_FILE = Path(__file__).with_name("m314_forces_pins.json")
PINS = set(json.loads(PINS_FILE.read_text(encoding="utf-8"))) if PINS_FILE.exists() else None
TYPE_BRANCH = {"armed_forces": "joint", "guard": "guard", "border": "border_guard", "coast_guard": "coast_guard",
               "gendarmerie": "gendarmerie", "militia": "militia", "peacekeeping": "peacekeepers"}
TYPE_ECHELON = {t: t for t in ("army", "corps", "division", "brigade", "regiment", "battalion")}
TYPE_ZONE = {"fleet": "sea", "flotilla": "sea"}
BRANCH_ZONE = {"navy": "sea", "coast_guard": "sea", "marines": "sea",
               "guard": "security", "gendarmerie": "security", "militia": "security", "border_guard": "security", "peacekeepers": "security",
               "internal_troops": "security", "national_guard": "security", "reserve": "security", "territorial": "security",
               "party_guard": "security", "paramilitary": "security", "private_military": "security"}
SEA_TYPES = {"fleet", "flotilla", "coast_guard"}
SECURITY_TYPES = {"guard", "gendarmerie", "militia", "border", "peacekeeping"}
NAVY = re.compile(r"海军|Navy|Naval|舰队|Fleet|水师")

CN_DIGITS = "〇一二三四五六七八九"
CN_VAL = {c: i for i, c in enumerate(CN_DIGITS)} | {"零": 0, "两": 2}
ORDINAL_ZH = re.compile(r"第\s*([0-9]+|[〇零一二两三四五六七八九十百]+)\s*"
                        r"(?:近卫|步兵|装甲|坦克|山地|摩托化|机械化|高原|航空|炮兵|两栖|空降|海军陆战|边防|内卫|骑兵|守备|轻|重|独立|特种|作战)*"
                        r"(?:军团|集团军|军|师团|师|旅|团|营|联队|大队|支队|中队|舰队|纵队|分队|千人队|镇|哨|战斗群|突击队)")
ORDINAL_EN = re.compile(r"\b(\d+)(?:st|nd|rd|th)\b|\b(?:Group|Squadron|Wing|Fleet|Division|Brigade|Regiment|Battalion|Flotilla|District|Delta|Team|Base|Standard|Banner)\s+(\d+)\b")
ANY_ORDINAL = re.compile(r"第\s*([0-9]+|[〇零一二两三四五六七八九十百]+|[IVXLC]+(?![A-Za-z]))")
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
# verify.check_numbering before M314
REAL_NUMBERING = {"country:CN": ("沿用现实中的番号，名片只做其中一部分", "They keep the numbers they bear in the world as it is; the cards cover some of them"),
                  "country:US": ("沿用现实中的番号，名片只做其中一部分", "They keep the numbers they bear in the world as it is; the cards cover some of them")}
NUMBER_SYSTEMS = {"div_mj41d0": "十位是军区", "div_s07wh5": "番号故意不连着排", "div_r9whm0": "独立旅从第 11 起编"}
FORMATIONS = ("集团军", "军团", "师团", "军", "师", "旅", "联队")
WORD_ECHELON = {"集团军": "army", "军团": "corps", "军": "corps", "师团": "division", "师": "division", "旅": "brigade",
                "团": "regiment", "营": "battalion"}
SERIES = ("army", "corps", "division", "brigade")  # numbered through a state: `series` on force_echelon's values


def cn_number(s: str) -> int | None:
    if s.isdigit():
        return int(s)
    if all(c in ROMAN for c in s):
        return sum(-ROMAN[c] if ROMAN[c] < ROMAN.get(s[i + 1:i + 2], 0) else ROMAN[c] for i, c in enumerate(s))
    if all(c in CN_VAL for c in s):
        n = 0
        for c in s:
            n = n * 10 + CN_VAL[c]
        return n
    total, cur = 0, 0
    for c in s:
        if c in CN_VAL:
            cur = CN_VAL[c]
        elif c == "十":
            total += (cur or 1) * 10
            cur = 0
        elif c == "百":
            total += (cur or 1) * 100
            cur = 0
        else:
            return None
    return total + cur


def old_number(f: dict) -> int | None:
    m = ORDINAL_EN.search(f["names"]["en"])
    if m:
        return int(m.group(1) or m.group(2))
    m = ORDINAL_ZH.search(f["names"]["zh"])
    return cn_number(m.group(1)) if m else None


# ------------------------------------------------------------------ the forces as written


class Forces:
    def __init__(self):
        self.files = lib.sources("military/*.yaml")
        self.all: list[dict] = []
        for p in self.files:
            for f in (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("forces") or []:
                self.all.append({**f, "_file": p})
        self.by_id = {f["id"]: f for f in self.all}
        self.kids: dict[str, list[dict]] = {}
        for f in self.all:
            if f.get("parent"):
                self.kids.setdefault(f["parent"], []).append(f)

    def chain(self, f: dict) -> list[dict]:
        out = [f]
        while out[-1].get("parent"):
            out.append(self.by_id[out[-1]["parent"]])
        return out

    def level(self, f: dict) -> int:
        return len(self.chain(f)) - 1

    def top(self, f: dict) -> dict:
        return self.chain(f)[-1]

    def service(self, f: dict) -> dict | None:
        c = self.chain(f)
        return c[-2] if len(c) >= 2 else None


def names_of(f: dict) -> str:
    return f["names"]["zh"] + " " + f["names"]["en"]


def old_text(f: dict) -> str:
    return names_of(f) + " " + f["type"]


def old_family(fs: Forces, trad: dict, f: dict) -> str:
    for x in (trad.get(f["state"]) or {}).get("also") or []:
        if re.search(x["match"], fs.top(f)["names"]["zh"]):
            return x["tradition"]
    return f["state"]


def tradition(trad: dict, key: str) -> dict:
    t = dict(trad.get("_default") or {})
    t.update(trad.get(key) or {})
    return t


def old_candidates(f: dict, t: dict, charges: dict) -> tuple[list[str], str | None]:
    """atlas/insignia.py candidates() before M314, short of the generic charges and `avoid`: the charges the rules
    offer, and the charge a deciding rule (one with a single charge) settled on."""
    out: list[str] = []
    for rx, names in t.get("rules", []) + [(rx, charges[k]) for k, rx in OLD_RULES]:
        if re.search(rx, old_text(f), re.I):
            if isinstance(names, str):
                return [names], names
            out += [n for n in names if n not in out]
        if len(out) >= 3:
            break
    return out, None


def new_candidates(rec: dict, ftype: str, t_rules: list, charges: dict) -> list[str]:
    """atlas/insignia.py candidates() from M314, short of the generic charges and `avoid`."""
    if rec.get("charge"):
        return [rec["charge"]]
    out = list(rec.get("charges") or [])
    have = set(rec.get("arms") or []) | set(TYPE_ARMS[ftype])
    for keys, names in t_rules + [([k], charges[k]) for k in ARMS]:
        if have & set(keys):
            out += [n for n in names if n not in out]
        if len(out) >= 3:
            break
    return out


def old_zone(fs: Forces, f: dict) -> str:
    for x in fs.chain(f):
        t = x["type"]
        if t in SEA_TYPES or (t == "service" and NAVY.search(names_of(x))):
            return "sea"
        if t in SECURITY_TYPES:
            return "security"
    return "land"


REPORT: list[str] = []  # bands and zone colours that are not what the old reading gave: listed, not refused


def guess_under_joint(f: dict, arms: list[str], formation: bool) -> str | None:
    """The branch of a force that hangs under a joint body with no service between, read this once from its name,
    its type and its arms."""
    zh = f["names"]["zh"]
    for rx, b in ((r"陆战", "marines"), (r"太空|航天|空间态势", "space_force"), (r"网络", "cyber_force"), (r"防空|反导", "air_defence"),
                  (r"火箭军", "rocket_force"), (r"海军|舰|艇|水师", "navy"), (r"空军|航空|飞行|战斗机|运输机|加油机|无人作战飞机", "air_force"),
                  (r"陆军", "army"), (r"后勤|保障|补给|联勤", "logistics"), (r"医院|军医|卫生", "medical"), (r"学院|学校", "training")):
        if re.search(rx, zh):
            return b
    if f["type"] in ("fleet", "flotilla"):
        return "navy"
    if f["type"] == "air_command":
        return "air_force"
    if f["type"] == "special":
        return "special_forces"
    if formation or set(arms) & {"infantry", "armour", "artillery", "mechanised", "mountain", "engineers", "airborne", "combined_arms"}:
        return "army"
    return None


def guess_service(f: dict) -> str | None:
    """A service's branch from its name, read this once."""
    n = names_of(f)
    for rx, b in ((r"海军陆战|Marine", "marines"), (r"太空|Space Force|航天", "space_force"), (r"网络|Cyber", "cyber_force"),
                  (r"防空|Air Defen[cs]e", "air_defence"), (r"火箭|Rocket|Missile", "rocket_force"), (r"海军|Navy|水师|舰队|Fleet", "navy"),
                  (r"空军|Air Force|航空|Air ", "air_force"), (r"陆军|Army|Ground|Land", "army")):
        if re.search(rx, n):
            return b
    return None


# ------------------------------------------------------------------ what each force gets


def decide(fs: Forces, trad: dict, charges: dict, blocs: dict) -> tuple[dict, dict, list[str]]:
    """→ (id → the new keys of its record, the registry's new entries by tradition, what could not be settled)."""
    open_: list[str] = []
    fam = {f["id"]: old_family(fs, trad, f) for f in fs.all}
    recs: dict[str, dict] = {f["id"]: {} for f in fs.all}
    new_trad: dict[str, dict] = {}
    union_of = {k: None for k in fam.values()}

    # the union's forces: the tree under a top force whose name the state's `also` matched
    for f in fs.all:
        if fam[f["id"]] != f["state"]:
            bloc = blocs.get(f["state"])
            if not bloc:
                open_.append(f"{f['id']}: follows {fam[f['id']]} but its state is in no union")
                continue
            union_of[fam[f["id"]]] = bloc
            if not f.get("parent"):
                recs[f["id"]]["union"] = bloc

    # numbers: the force's own, the last ordinal of its name that is not part of the designation of a force above it
    own: dict[str, tuple[int, str] | None] = {}
    for f in sorted(fs.all, key=fs.level):
        # a gloss in brackets is another name: the number is the one before it, or the gloss's where the name has none
        zh = re.sub(r"（.*$", "", f["names"]["zh"])
        if not ANY_ORDINAL.search(zh):
            zh = f["names"]["zh"]
        taken = [False] * len(zh)
        for up in fs.chain(f)[1:]:
            d = own.get(up["id"])
            if d and d[1] in zh:
                i = zh.index(d[1])
                taken[i:i + len(d[1])] = [True] * len(d[1])
        mine = [m for m in ANY_ORDINAL.finditer(zh) if not taken[m.start()]]
        if f["id"] in HAND["number"]:
            n = HAND["number"][f["id"]]
            own[f["id"]] = None
            if n is not None:
                recs[f["id"]]["number"] = n
                m = next((m for m in mine if cn_number(m.group(1)) == n), None)
                own[f["id"]] = (n, re.sub(r"[「（(].*$", "", zh[m.start():])) if m else None
            continue
        if not mine:
            own[f["id"]] = None
            continue
        m = mine[-1]
        n = cn_number(m.group(1))
        recs[f["id"]]["number"] = n
        own[f["id"]] = (n, re.sub(r"[「（(].*$", "", zh[m.start():]))  # 第 3 步兵旅, without a nickname or a gloss

    # echelon: where the name ends in a formation word after its own number and the type is not that formation
    for f in fs.all:
        d = own.get(f["id"])
        if not d:
            continue
        m = re.search(r"(集团军|军团|师团|军|师|旅|团|营)$", d[1])
        if not m:
            continue
        e = WORD_ECHELON[m.group(1)]
        if f["id"] in HAND["echelon"]:
            e = HAND["echelon"][f["id"]]
        if e and TYPE_ECHELON.get(f["type"]) != e:
            if f["type"] in TYPE_ECHELON:
                open_.append(f"{f['id']} {f['names']['zh']}: type {f['type']} but its name ends in {m.group(1)} ({e}); settle it in the hand table (echelon)")
            else:
                recs[f["id"]]["echelon"] = e

    # arms: what the general rules read in the Chinese name, less what the type implies; then each tradition's own
    # rules. Not everything the old reading matched is carried over as a fact: the catch-all (Army, Corps, Group,
    # District, Command anywhere in the English name) said nothing of what a force is, the English words matched by
    # accident as often as not (a battalion's Left Wing took an air force's wings, a Trust Territory's police a
    # peacekeeper's olive branch), and 港 made a navy of every port. A force whose badge the fields alone would
    # no longer give says which charge it bears (`charge`, below).
    for f in fs.all:
        arms = [k for k, rx in OLD_RULES if k != "command" and k not in TYPE_ARMS[f["type"]]
                and re.search(rx.replace("|港", ""), f["names"]["zh"])]
        # what the English name states and the Chinese patterns missed; a harbour's troops are coastal; then the arms
        # settled by hand for the forces whose name gives none (m314_forces_by_hand.json `arms`)
        have = set(arms) | set(TYPE_ARMS[f["type"]])
        for k, rx in EN_FACTS:
            if k not in have and re.search(rx, f["names"]["en"]) and not (k == "guard" and "镇" in f["names"]["zh"]):
                arms.append(k)
                have.add(k)
        if "coastal" not in have and re.search(r"港口|港区|海港|军港", f["names"]["zh"]):
            arms.append("coastal")
        for k in HAND["arms"].get(f["id"]) or []:
            if k not in arms:
                arms.insert(0, k) if k not in ARMS else arms.append(k)
        arms = [k for k in arms if k not in TYPE_ARMS[f["type"]] and k not in (HAND["not_arms"].get(f["id"]) or [])]
        if arms:
            recs[f["id"]]["arms"] = arms
    for key in sorted(set(fam.values())):
        t = tradition(trad, key)
        members = [f for f in fs.all if fam[f["id"]] == key]
        rules_new: list = []
        for rx, names in t.get("rules") or []:
            to = (HAND["rules"].get(key) or {}).get(rx)
            hit = [f for f in members if re.search(rx, old_text(f), re.I)]
            if isinstance(names, str) or to == "charges":
                continue  # settled force by force below
            if to is None:
                open_.append(f"{key}: rule {rx!r} has no arm in the hand table (rules); it matches {len(hit)} forces")
                continue
            if to == "dead":  # a rule that never matched (its $ could not, with the type appended): dropped
                if hit:
                    open_.append(f"{key}: rule {rx!r} is marked dead but matches {len(hit)} forces")
                continue
            keys = [to] if isinstance(to, str) else list(to)
            for f in hit:
                have = set(recs[f["id"]].get("arms") or []) | set(TYPE_ARMS[f["type"]])
                if not have & set(keys):
                    own = [k for k in keys if k not in ARMS]  # the tradition's own arm, not a general one the name did not give
                    if not own:
                        open_.append(f"{key}: rule {rx!r} → {keys}: {f['id']} {f['names']['zh']} has none of them")
                    else:
                        recs[f["id"]].setdefault("arms", []).insert(0, own[0])
            rules_new.append([keys[0] if len(keys) == 1 else keys, names])
        new_trad[key] = {"rules": rules_new}
        # a force a deciding rule settled, and one a rule written for it alone offered charges
        for f in members:
            got, decided = old_candidates(f, t, charges)
            if decided:
                if PINS is None or f["id"] in PINS:
                    recs[f["id"]]["charge"] = decided
                continue
            mine: list[str] = []
            for rx, names in t.get("rules") or []:
                if not isinstance(names, str) and (HAND["rules"].get(key) or {}).get(rx) == "charges" and re.search(rx, old_text(f), re.I):
                    mine += [n for n in names if n not in mine]
            if mine:
                recs[f["id"]]["charges"] = mine

    # branch: the service a force belongs to. A type may give it (a coast guard); a force below takes the one above;
    # stated where neither is right. Level-1 forces are given the branch their tradition's band was keyed to.
    resolved: dict[str, str | None] = {}
    for key in sorted(set(fam.values())):
        t = tradition(trad, key)
        by_arm = key in HAND["arm_bands"]
        table = HAND["services"].get(key) or {}
        if missing := [rx for rx in t.get("services") or {} if rx not in table]:
            open_.append(f"{key}: services keys with no branch in the hand table: {missing}")
        bands: dict[str, str] = {}
        for rx, colour in (t.get("services") or {}).items():
            for to in ([table[rx]] if isinstance(table.get(rx), str) else table.get(rx) or []):
                if bands.get(to, colour) != colour:
                    open_.append(f"{key}: two services keys give {to} different colours")
                bands[to] = colour
        new_trad[key]["arm_bands" if by_arm else "services"] = bands
        new_trad[key]["by_arm"] = by_arm
    for f in sorted(fs.all, key=fs.level):
        key, fid = fam[f["id"]], f["id"]
        t = tradition(trad, key)
        table = HAND["services"].get(key) or {}
        base = TYPE_BRANCH.get(f["type"]) or (resolved.get(f["parent"]) if f.get("parent") else None)
        want = None
        matched = next((rx for rx in t.get("services") or {} if re.search(rx, names_of(f), re.I)), None) if fs.level(f) == 1 else None
        if key in HAND["arm_bands"]:
            if matched:  # the band goes by the first of its arms that has a colour: that arm first
                to = table[matched] if isinstance(table[matched], list) else [table[matched]]
                have = recs[fid].get("arms") or []
                first = next((a for a in [*have, *TYPE_ARMS[f["type"]]] if a in new_trad[key]["arm_bands"]), None)
                if first not in to:
                    pick = next((a for a in to if a in have), to[0])
                    recs[fid]["arms"] = [pick, *[a for a in have if a != pick]]
            elif fs.level(f) == 1:
                if first := next((a for a in [*(recs[fid].get("arms") or []), *TYPE_ARMS[f["type"]]] if a in new_trad[key]["arm_bands"]), None):
                    open_.append(f"{fid} {f['names']['zh']}: no band before, would gain {first}'s")
        elif matched:
            want = table[matched] if isinstance(table[matched], str) else table[matched][0]
        guessed = (HAND["as_guessed"] if AS_GUESSED else {}).get(fid)
        if guessed is not None:
            want = guessed or None
        elif fid in HAND["branch"]:
            want = HAND["branch"][fid]
        elif want is None and f["type"] == "service":
            want = guess_service(f)
            if want is None:
                open_.append(f"{fid} {f['names']['zh']}: a service whose branch the name does not give; settle it in the hand table (branch)")
        elif want is None and base is None:
            open_.append(f"{fid} {f['names']['zh']} ({f['type']}): at the top with no branch; settle it in the hand table (branch)")
        # joint is what a joint body is, not what a formation under one inherits (review, S2): a force that would
        # take `joint` from above says what it is, read from its name or type this once
        if want is None and base == "joint" and f["type"] != "armed_forces":
            formation = f["type"] in TYPE_ECHELON or "echelon" in recs[fid]
            want = guess_under_joint(f, recs[fid].get("arms") or [], formation)
            if want is None and (formation or f["type"] not in JOINT_TYPES):
                open_.append(f"{fid} {f['type']} {f['names']['zh']}: would be joint by inheritance; settle it in the hand table (branch)")
        if want and (want != base or f["type"] == "service"):
            recs[fid]["branch"] = want
        resolved[fid] = want or base
    # the same bands and the same zone colours as before, but for the corrections in the hand table
    for f in fs.all:
        key, fid = fam[f["id"]], f["id"]
        t = tradition(trad, key)
        svc = fs.service(f)
        old = next((c for rx, c in (t.get("services") or {}).items() if svc is not None and re.search(rx, names_of(svc), re.I)), None)
        if svc is None:
            new = None
        elif new_trad[key]["by_arm"]:
            new = next((new_trad[key]["arm_bands"][a] for a in [*(recs[svc["id"]].get("arms") or []), *TYPE_ARMS[svc["type"]]]
                        if a in new_trad[key]["arm_bands"]), None)
        else:
            new = new_trad[key]["services"].get(resolved[svc["id"]])
        if old != new and fid == svc["id"]:
            REPORT.append(f"{fid} {f['names']['zh']}: band {old} before, {new} now (branch {resolved[fid]})")
        zone_new = TYPE_ZONE.get(f["type"]) or BRANCH_ZONE.get(resolved[fid] or "", "land")
        if f.get("zone") and zone_new != old_zone(fs, f):
            REPORT.append(f"{fid} {f['names']['zh']}: zone {old_zone(fs, f)} before, {zone_new} now (branch {resolved[fid]})")
    # the same badge as before: where the fields would offer other charges than the old reading did, the force says
    # which charge it bears, the one it was drawn with (m314_forces_drawn.json, from the build before this change)
    for f in fs.all:
        key = fam[f["id"]]
        got, decided = old_candidates(f, tradition(trad, key), charges)
        now = new_candidates(recs[f["id"]], f["type"], [(r[0] if isinstance(r[0], list) else [r[0]], r[1]) for r in new_trad[key]["rules"]], charges)
        if got != now:
            if PINS is None or f["id"] in PINS:
                recs[f["id"]].pop("charges", None)
                recs[f["id"]]["charge"] = DRAWN[f["id"]]
    # main: the top force each tradition's pattern named
    for key in sorted(set(fam.values())):
        if rx := (trad.get(key) or {}).get("main"):
            tops = [f for f in fs.all if fam[f["id"]] == key and not f.get("parent") and re.search(rx, f["names"]["zh"])]
            if len(tops) != 1:
                open_.append(f"{key}: main {rx!r} names {len(tops)} top forces")
            else:
                new_trad[key]["main"] = tops[0]["id"]
        new_trad[key]["key"] = union_of.get(key) or key
    for f in fs.all:
        if not recs[f["id"]].get("arms") and not TYPE_ARMS[f["type"]]:
            open_.append(f"{f['id']} {f['type']} {f['names']['zh']} / {f['names']['en']}: of no arm; settle it in the hand table (arms)")
    decide.resolved = resolved
    return recs, new_trad, open_


# ------------------------------------------------------------------ numbering (verify.check_numbering before M314)


def numbering(fs: Forces, recs: dict, blocs: dict, names: dict) -> tuple[dict, list[str]]:
    """→ (world/registry/numbering.yaml's entries, the gaps the explicit numbers show that the old reading did not
    account for). The numbers no card bears are those the old check found named in the state's force notes."""
    def owner(f: dict) -> str:
        return recs[fs.top(f)["id"]].get("union") or f["state"]

    texts: dict[str, str] = {}
    for f in fs.all:
        texts[owner(f)] = texts.get(owner(f), "") + re.sub(r"\s", "", (f.get("notes") or {}).get("zh", "")) + "。"
    out: dict[str, dict] = {}
    for st, (zh, en) in REAL_NUMBERING.items():
        out[st] = {"system": {"zh": zh, "en": en}}
    for st, phrase in NUMBER_SYSTEMS.items():
        if phrase.replace(" ", "") in texts.get(st, ""):
            out[st] = {"system": HAND["number_systems"][st]}
    have: dict[tuple[str, str], set[int]] = {}
    for f in fs.all:
        e = recs[f["id"]].get("echelon") or TYPE_ECHELON.get(f["type"])
        if "number" in recs[f["id"]] and e in SERIES:
            have.setdefault((owner(f), e), set()).add(recs[f["id"]]["number"])
    gaps: list[str] = []
    for (st, e), nums in sorted(have.items()):
        if "system" in out.get(st, {}):
            continue
        named: set[int] = set()
        words = [w for w, x in WORD_ECHELON.items() if x == e]
        for run, word in re.findall(rf"(第\d+(?:(?:、|和|到|至|—|–|-)第?\d+)*)[^第\d，。；]{{0,14}}?({'|'.join(FORMATIONS)})", texts[st]):
            if word in words:  # 联队 names no echelon from M314 (a wing is a regiment in one force, a brigade in another)
                named |= {int(n) for n in re.findall(r"\d+", run)}
                for a, b in re.findall(r"(\d+)(?:到|至|—|–|-)第?(\d+)", run):
                    named |= set(range(int(a), int(b) + 1))
        # a number an existing force bore under another name (an other name of its card)
        for f in fs.all:
            if owner(f) == st:
                for alias in ((f.get("aliases") or {}).get("zh") or []):
                    if m := re.search(rf"第\s*(\d+)\s*([^第]*?)({'|'.join(FORMATIONS)})(?:「[^」]*」)?$", alias):
                        if WORD_ECHELON.get(m[3]) == e:
                            named.add(int(m[1]))
        missing = [n for n in range(1, max(nums) + 1) if n not in nums]
        absent = [n for n in missing if n in named]
        if absent:
            out.setdefault(st, {}).setdefault("absent", {})[e] = absent
        if left := [n for n in missing if n not in named]:
            gaps.append(f"{st} {names.get(st, '')} {e}: cards {sorted(nums)}, nothing says what became of {left}")
    return out, gaps


# ------------------------------------------------------------------ writing


FIELD_ORDER = ("branch", "arms", "echelon", "number", "union", "charge", "charges")


def line_of(key: str, v, note: str = "") -> str:
    if isinstance(v, list):
        s = "[" + ", ".join(v) + "]"
    else:
        s = str(v)
    return f"{key}: {s}" + (f"  # {note}" if note else "")


def force_edits(recs: dict, notes: dict):
    def edits_of(root, text):
        for path, key, v in lib.nodes(root):
            if len(path) == 2 and path == ("forces", "[]") and isinstance(v, yaml.MappingNode):
                fid = next(val.value for k, val in v.value if k.value == "id")
                rec = recs.get(fid) or {}
                if not rec:
                    continue
                tk, tv = next((k, val) for k, val in v.value if k.value == "type")
                eol = text.index("\n", tv.end_mark.index)
                indent = " " * tk.start_mark.column
                add = "".join(f"\n{indent}{line_of(k, rec[k], notes.get((fid, k), ''))}" for k in FIELD_ORDER if k in rec)
                yield (eol, eol, add)
    return edits_of


def force_expect(recs: dict):
    def expect(data):
        data = copy.deepcopy(data)
        for f in data.get("forces") or []:
            f.update(recs.get(f["id"]) or {})
        return data
    return expect


HEADER_OLD = """# services      service name (regular expression) → the colour of its band on the badges below it
"""
HEADER_NEW = """# services      the branch of a level-1 force (`branch` on its record, or what its type or the force above gives:
#               docs/military.md) → the colour of its band on the badges below it
# arm_bands     instead of services, where the band goes by the level-1 force's kind of troops: arm → colour, for
#               the first of its `arms` that has one
"""
RULES_OLD = """# rules         extra (pattern, [charges]) tried before the common ones; avoid: charges the state would not use;
#               generic: what a force with nothing particular takes.
#               A rule with one charge instead of a list ([pattern, charge]) decides: the force takes that charge
# main          the top-level force that carries the arms (regular expression on its Chinese name); without it the
#               state's armed forces, else its largest force
"""
RULES_NEW = """# rules         extra [arm, [charges]] tried before the common ones (atlas/insignia.py RULES), for forces whose
#               `arms` or type give that arm ([[arm, arm], [charges]]: any of them); avoid: charges the state would
#               not use; generic: what a force with nothing particular takes. A force whose badge is settled says
#               so itself: `charge` (that one) or `charges` (these first) on its record in world/military
# main          the top-level force that carries the arms (its id); without it the state's armed forces, else its
#               largest force
"""
ALSO_OLD = """# also          forces of the state that follow another tradition: a list of {match, tradition}, where match is a
#               regular expression on the Chinese name of the top force of the tree (its lower forces follow it whatever
#               they are called) and tradition a key of this file. Forces under one key count as one family wherever
#               their state is: one of them carries the arms, and variety is checked over all of them together.
#               A key beginning with _ is not a state
"""
ALSO_NEW = """# A key is a state's id, or a union's: the joint forces of a union of states (`union` on the top force of their tree,
# in whichever member state its staff sits) follow the union's tradition and count as one family: one of them carries
# the arms, and variety is checked over all of them together. _default is what every tradition starts from
"""


def registry_text(old: str, trad: dict, new_trad: dict, names: dict) -> tuple[str, dict]:
    """The registry rewritten line by line, and what it must then hold. Returns the trailing comments of the rules
    that moved to their forces, by pattern, in `moved`."""
    root = yaml.compose(old, Loader=yaml.SafeLoader)
    lines = old.split("\n")
    drop: set[int] = set()
    replace: dict[int, str] = {}
    moved: dict[tuple[str, str], str] = {}
    by_new = {}
    for tk, tv in root.value:
        key = tk.value
        if key not in new_trad:
            continue
        nt = new_trad[key]
        if nt["key"] != key:
            replace[tk.start_mark.line] = lines[tk.start_mark.line].replace(key, json.dumps(nt["key"]) if ":" in nt["key"] else nt["key"], 1)
        for k, v in tv.value:
            ln = k.start_mark.line
            if k.value == "also":
                drop.add(ln)
            elif k.value == "main":
                replace[ln] = f"  main: {nt['main']}  # {names[nt['main']]}"
            elif k.value == "services":
                bands = nt["arm_bands" if nt["by_arm"] else "services"]
                body = ", ".join(f'{a}: "{c}"' for a, c in bands.items())
                replace[ln] = f"  {'arm_bands' if nt['by_arm'] else 'services'}: {{{body}}}"
            elif k.value == "rules":
                kept = iter(nt["rules"])
                first, last = v.start_mark.line, v.end_mark.line
                item_lines = set()
                for item in v.value:
                    il = item.start_mark.line
                    item_lines.add(il)
                    rx = item.value[0].value
                    comment = lines[il].split("  # ", 1)[1] if "  # " in lines[il] else ""
                    single = isinstance(item.value[1], yaml.ScalarNode)
                    to = (HAND["rules"].get(key) or {}).get(rx)
                    if single or to in ("charges", "dead"):
                        drop.add(il)
                        if comment:
                            moved[(key, rx)] = comment
                    else:
                        keys, charges = next(kept)
                        ks = "[" + ", ".join(keys) + "]" if isinstance(keys, list) else keys
                        replace[il] = f"    - [{ks}, [{', '.join(charges)}]]" + (f"  # {comment}" if comment else "")
                if not nt["rules"]:  # nothing left: the key and the comments between its items go too
                    for i in range(ln, max(item_lines) + 1):
                        drop.add(i)
                else:  # a comment that headed only items that went goes with them
                    for i in range(first, max(item_lines) + 1):
                        if lines[i].lstrip().startswith("#"):
                            j = i + 1
                            while j <= max(item_lines) and (j in drop or lines[j].lstrip().startswith("#")):
                                j += 1
                            if j > max(item_lines) or lines[j].lstrip().startswith("#"):
                                drop.add(i)
    out = [replace.get(i, s) for i, s in enumerate(lines) if i not in drop]
    text = "\n".join(out)
    for a, b in ((HEADER_OLD, HEADER_NEW), (RULES_OLD, RULES_NEW), (ALSO_OLD, ALSO_NEW)):
        if a not in text:
            sys.exit("world/registry/insignia.yaml: its heading is not as this migration expects; nothing written")
        text = text.replace(a, b)
    # what it must hold
    want = {}
    for key, t in trad.items():
        t = copy.deepcopy(t)
        nt = new_trad.get(key)
        if nt:
            t.pop("also", None)
            if "main" in t:
                t["main"] = nt["main"]
            if "services" in t:
                del t["services"]
                t["arm_bands" if nt["by_arm"] else "services"] = nt["arm_bands" if nt["by_arm"] else "services"]
            if "rules" in t:
                del t["rules"]
                if nt["rules"]:
                    t["rules"] = [list(r) for r in nt["rules"]]
            key = nt["key"]
        want[key] = t
    return text, want, moved


def main() -> None:
    old = REGISTRY.read_text(encoding="utf-8")
    trad = yaml.safe_load(old)
    migrated = not any("also" in (t or {}) for t in trad.values()) and not any(
        re.search(r"[|^$一-鿿A-Z]", k) for t in trad.values() for k in (t or {}).get("services") or {})
    if migrated:
        print("0 edits to make: the registry is keyed by fields")
        return
    fs = Forces()
    before = lib.option("--before", BUILT)
    if not before.is_file():
        sys.exit(f"{before}: no such file; the names and unions of the states are read from a build")
    if before == BUILT:
        print("no snapshot given (--before): the names and unions of the states are those of the last build")
    built = json.loads(before.read_text(encoding="utf-8"))
    built = built.get("entities", built)
    blocs = {k: (e.get("nation") or {}).get("bloc") for k, e in built.items() if e.get("kind") == "division" and (e.get("nation") or {}).get("bloc")}
    names = {k: e["names"]["zh"] for k, e in built.items() if e.get("kind") == "division"} | {f["id"]: f["names"]["zh"] for f in fs.all}
    charges = HAND["general_charges"]
    recs, new_trad, open_ = decide(fs, trad, charges, blocs)
    table, gaps = numbering(fs, recs, blocs, names)
    # the comments of rules that moved go beside the force's charge
    notes: dict[tuple[str, str], str] = {}
    text, want, moved = registry_text(old, trad, new_trad, names)
    fam = {f["id"]: old_family(fs, trad, f) for f in fs.all}
    for (key, rx), comment in moved.items():
        for f in fs.all:
            if fam[f["id"]] == key and re.search(rx, old_text(f), re.I):
                k = "charge" if "charge" in recs[f["id"]] else "charges"
                if k in recs[f["id"]]:
                    notes[(f["id"], k)] = comment
    if open_:
        print("\n".join(open_))
        sys.exit(f"{len(open_)} cases not settled; nothing written")
    if yaml.safe_load(text) != want:
        got = yaml.safe_load(text)
        for k in want:
            if got.get(k) != want[k]:
                print("registry differs at", k, {x: (got.get(k) or {}).get(x) for x in want[k] if (got.get(k) or {}).get(x) != want[k][x]})
        sys.exit("world/registry/insignia.yaml: the rewritten file would not hold what the migration means; nothing written")
    write = "--write" in sys.argv
    total = 0
    for p in fs.files:
        total += lib.rewrite(p, force_edits(recs, notes), force_expect(recs), write)
    count = {k: sum(1 for r in recs.values() if k in r) for k in FIELD_ORDER}
    changed = [f for f in fs.all if recs[f["id"]].get("number") != old_number(f)]
    print(f"{total} force records gain fields: " + ", ".join(f"{k} {n}" for k, n in count.items()))
    print(f"numbers that differ from the old reading: {len(changed)}")
    for f in changed:
        print(f"  {f['id']} {f['names']['zh']} / {f['names']['en']}: {old_number(f)} → {recs[f['id']].get('number')}")
    print(f"numbering: {sum(1 for v in table.values() if 'system' in v)} systems, "
          f"{sum(len(ns) for v in table.values() for ns in (v.get('absent') or {}).values())} numbers no card bears; {len(gaps)} series with a gap nothing accounts for")
    print(f"bands and zone colours that are not what the old reading gave: {len(REPORT)}")
    for g in gaps:
        print("  " + g)
    if write:
        REGISTRY.write_text(text, encoding="utf-8")
        head = ("# How forces are numbered (M314; atlas/military.py numbering_errors). A state's, or a union's, numbered armies, corps,\n"
                "# divisions, brigades and wings run from 1 without a gap: every number up to the highest is a force with a card,\n"
                "# or is listed here under `absent` for its echelon (disbanded, never raised, or told of only in the notes of the\n"
                "# cards). A state whose numbers follow a system of their own says so in `system`, in both languages, and is not\n"
                "# checked for gaps. Keys are the ids of states and unions; a state with nothing to say is not listed.\n")
        body = yaml.safe_dump(table, allow_unicode=True, sort_keys=False, default_flow_style=None, width=200)
        NUMBERING.write_text(head + body, encoding="utf-8")
    print(f"{total + 2} {'edits made' if write else 'edits to make (run with --write)'}")


if __name__ == "__main__":
    main()
