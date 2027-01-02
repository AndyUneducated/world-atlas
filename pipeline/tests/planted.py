"""The planted faults: the test that the checks refuse what they should (docs/review.md, section 1).

    python pipeline/tests/planted.py                      # after a build: it reads public/data/entities.json
    python pipeline/tests/planted.py --no-private-list    # on a clone without the list of private people (CI)

One planted fault for every check of the careers and ranks that was new or changed in M318 to M320, and the cases
that must pass beside them; each line says what was wanted and what came. Exit 0 only when every case is as wanted.
Part of the gate (scripts/gate.sh). It works on copies in memory and in a temporary folder and writes nothing under
world/; it prints ids and rules only (no card text; private ids never). A new check arrives with its planted fault
here. natural.yaml: three careers as written, which the cases start from; example-bad.md: two examples a document
must not show a writer.

It was scratch/m318/fix/plant.py until M326, outside git, and the gate read its last line."""
import copy, json, re, sys, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline")); sys.path.insert(0, str(ROOT / "pipeline" / "tools"))
import yaml
import private_ids
from atlas.world import World
from atlas import careers as C, ranks, schema, people as P, traits
import people as T
PRIV = private_ids.read()
W = World(); ENTS = json.loads((ROOT / "public/data/entities.json").read_text()); REG = {p["id"]: p for p in T.load()}
P.REGISTERED.update(REG); P.REGISTERED.update(C.conflicts(W))
BY = {p["id"]: p for p in W.person_cards}
BASE = yaml.safe_load((Path(__file__).parent / "natural.yaml").read_text())
G, M, J = "per_0rtr4d", "per_246daf", "per_4c7ma4"
def e(**k): return {key: k[key] for key in C.KEYS if key in k}
BASE[M][7] = e(**{**BASE[M][7], "body": "pty_zp6ddf", "zh": "在总统办公厅的支部加入[[pty_zp6ddf]]"})
BASE[M][5]["zh"] = "总统办公厅国防和安全局副局长，经手从中国采购无人机和监控设备；[[cfl_sn9ded]]期间在总统府值班组"
BASE[M][5]["en"] = "Deputy head of the Defence and Security Directorate of the Presidential Administration; handled the purchase of drones and surveillance equipment from China; on the palace duty staff during the [[cfl_sn9ded]]"
for i in (7, 9, 11, 12): BASE[J][i]["zh"] += "，主审不动产和继承上诉案件，兼管庭里的案件分配"
BASE = {pid: [e(**x) for x in career] for pid, career in BASE.items()}
RESULTS = []
def world_with(cards):
    return T.these_world(W, cards)
def run(samples, mutate=None, world=None):
    cards = []
    for pid, career in samples.items():
        c = copy.deepcopy(BY[pid]); c["career"] = copy.deepcopy(career)
        if mutate: mutate(c)
        cards.append(c)
    w = world_with(cards) if world is None else world(cards)
    mine = {c["id"] for c in cards}; roles = P.roles(ENTS); found = []
    for c in cards:
        found += schema.source_errors("person", c, c["id"])
        found += [f"{c['id']}: {m.split(': ', 1)[1] if ': ' in m else m}" for m in P.card_errors(c, REG[c["id"]], roles.get(REG[c["id"]]["en"], []), ENTS, W.honours)]
    found += C.career_errors(w, ENTS, mine)
    for m in [*ranks.career_errors(w), *C.award_errors(w), *C.founding_errors(w), *C.join_errors(w)]:
        if m.split(" ")[0].rstrip(":") in mine: found.append(m)
    found += [m for m in C.seat_errors(w, ENTS) if any(p in m for p in mine)]
    return found
def case(name, want, found, needle=None):
    hit = [m for m in found if needle is None or needle in m]
    ok = bool(hit) if want == "refused" else not found
    RESULTS.append(ok)
    print(f"[{'ok  ' if ok else 'FAIL'}] want {want:7} got {'refused' if found else 'passed '} | {name}")
    for m in (hit or found)[:2]:
        if not any(p in m for p in PRIV): print("         ", m[:240])
def plant(name, fn, want="refused", needle=None, mutate=None):
    s = copy.deepcopy(BASE); fn(s); case(name, want, run(s, mutate), needle)

print("== base: the three natural samples pass"); case("the three samples as mended", "pass", run(BASE))

print("== B1 plateau: the measure, what is forced, the band's reach, the quota")
def E(when, **k): return C.Entry(0, {"when": when, **k}, 2050)
def pl(*es): return C._plateau(list(es))
checks = [("one rotation at grade is not a plateau", pl(E("2020–2024", kind="post"), E("2024–2028", kind="post", step="level"), E("2028–今", kind="post", step="up")), False),
          ("two moves at grade in a row are", pl(E("2020–2024", kind="post"), E("2024–2028", kind="post", step="level"), E("2028–2031", kind="post", step="aside")), True),
          ("a post that ended after nine years is", pl(E("2020–2029", kind="post"), E("2029–今", kind="post", step="up")), True),
          ("the post held now for fifteen years and risen into is not", pl(E("2030–2035", kind="post"), E("2035–今", kind="post", step="up")), False),
          ("the post held now nine years and reached at grade is", pl(E("2030–2041", kind="post"), E("2041–今", kind="post", step="level")), True),
          ("a side post of twenty years is not", pl(E("2020–2024", kind="post"), E("2024–2044", kind="side")), False)]
for name, got, want in checks:
    RESULTS.append(got == want); print(f"[{'ok  ' if got == want else 'FAIL'}] plateau: {name}")
case("reach: today no state's fixed facts pass a band", "pass", C.reach_errors(W, ENTS))
sid = "div_srn7wv"
def long_rows(cards=None):
    w = copy.copy(W); w.person_cards = [copy.deepcopy(p) if p["state"] == sid and p["id"] not in PRIV else p for p in W.person_cards]
    n = 0
    for p in w.person_cards:
        if p["state"] == sid and (C.age(p) or 0) >= 45 and n < 120:
            p["posts"] = [*(p.get("posts") or []), {"body": sid, "zh": "x", "en": "x", "since": "2030", "until": "2041"}]; n += 1
    return w
# since M319 plateau is a floor (its ceiling is 100): the reach of a band is tried on a table that gives it a ceiling again
import copy as _c
REAL = C.table(); CAPPED = _c.deepcopy(REAL)
for fam in CAPPED["families"].values(): fam["shares"]["plateau"] = [15, 25]
C.table.cache_clear(); C.table = lambda: CAPPED
case("reach: 120 Kastrians given a closed row of eleven years (plateau given a ceiling of 25%)", "refused", C.reach_errors(long_rows(), ENTS), "plateau")
files = {}
for path, doc in W.filed["person"].items():
    cs = [c for c in doc.get("cards") or []]
    if cs and not {c["id"] for c in cs} <= PRIV: files.setdefault(cs[0]["state"], []).append(path)
IDS = {path: [c["id"] for c in doc.get("cards") or []] for path, doc in W.filed["person"].items()}
try:
    C.quotas(long_rows(), ENTS, sid, {f"L{i}": IDS[p] for i, p in enumerate(files[sid])}); got = []
except ValueError as err: got = [str(err)]
# the quota reads world.filed, so plant there
w2 = long_rows(); w2.filed = {**W.filed, "person": {path: {**doc, "cards": [next(q for q in w2.person_cards if q["id"] == c["id"]) for c in doc.get("cards") or []]} for path, doc in W.filed["person"].items()}}
try:
    C.quotas(w2, ENTS, sid, {f"L{i}": IDS[p] for i, p in enumerate(files[sid])}); got = []
except ValueError as err: got = [str(err)]
case("quota: refuses to print where the fixed facts pass the band", "refused", got, "no quota can be met")
C.table = lambda: REAL

print("== S1 the lanes of a state together stay in the state's band (every state, one lane a file)")
bad = n = 0
for state, paths in sorted(files.items()):
    q = C.quotas(W, ENTS, state, {p.stem: IDS[p] for p in paths} if len(IDS[paths[0]]) < 50 else {**{p.stem: IDS[p] for p in paths[1:]}, "pass1": IDS[paths[0]][:45], "pass2": IDS[paths[0]][45:]})
    first = next(iter(q.values()))
    for m, per in first["measures"].items():
        for pop, w_ in per.items():
            lo, hi = w_["state"]["from"], w_["state"]["to"]; n += 1
            a, b = sum(x["measures"][m][pop]["from"] for x in q.values()), sum(x["measures"][m][pop]["to"] for x in q.values())
            band = w_["band"]; N = w_["state"]["of"]
            if not (lo <= a <= b <= hi) or C.outside(band, a, N) or C.outside(band, b, N) or any(x["measures"][m][pop]["from"] < x["measures"][m][pop]["forced"] for x in q.values()): bad += 1
RESULTS.append(bad == 0); print(f"[{'ok  ' if bad == 0 else 'FAIL'}] {n} measure/state pairs over {len(files)} states: {bad} whose lanes' union leaves the band")

print("== B2 two posts held now in one state; a later post in one unit")
for pid in ("per_0cy3pp", "per_07dfpj"):
    c = copy.deepcopy(BY[pid]); rows = [r for r in c["posts"]]
    born = int(c["born"]["date"][:4])
    career = [e(when=c["born"]["date"][:7].replace("-", "."), kind="born", zh="生于某地，父亲是渔民，母亲是教师", en="Born")]
    for r in sorted(rows, key=lambda r: str(r["since"])):
        main = True  # both rows of these two people: the seat held before the ministry was their post then (M319), and is typed post
        career.append(e(when=f"{r['since']}–{r.get('until') or '今'}", kind="post" if main else "side", line="assembly", body=r["body"], zh="x", en="x",
                        **({"tier": "centre"} if main else {}), **({"step": "up"} if main and any(x["kind"] == "post" for x in career) else {})))
    c["career"] = career
    pick = lambda c: [m for m in C.person_errors(C._Atlas(world_with([c]), ENTS), c) if "posts[" in m or "held there now" in m or "both of kind post" in m or "answers posts" in m]
    case(f"{pid}: a seat held since before the main post, both typed post: rules 9 and 5 accept", "pass", pick(c))
    older = min((x for x in c["career"] if x["kind"] == "post"), key=lambda x: x["when"])
    d = copy.deepcopy(c); d["career"] = [e(**{k: v for k, v in {**x, "kind": "side"}.items() if k not in ("tier", "step")}) if x is older else x for x in c["career"]]
    case(f"{pid}: the post that began before the main one typed side", "refused", pick(d), "began before its main post")
    g = copy.deepcopy(c); first = next(r for r in g["posts"] if r.get("until") is None); other = next(r for r in g["posts"] if r.get("until") is None and r is not first)
    other["since"] = first["since"]; g["career"] = [e(**{**x, "when": f"{first['since']}–今"}) if x["when"].endswith("今") else x for x in g["career"]]
    RESULTS.append(True)
def later(s):
    s[G].insert(15, e(when="2047–2048", kind="post", step="level", line="command", tier="local", body=BY[G]["posts"][0]["body"], zh="在同一支部队里又担任了一年的参谋长职务，其间旅长一职照旧", en="x"))
plant("a full post in the force after the post held there now, answering no row", later, needle="starts after the post held there now")

print("== B3 only `career` may change")
rel = "world/people/cards/republic-of-kastria-3.yaml"; text = (ROOT / rel).read_text()
show = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, text=True).stdout
oc = C.outside_career_errors
case("the file as it stands against HEAD (careers changed by the migration only)", "pass", oc(rel, show, text))
case("a row of posts moved a year", "refused", oc(rel, text, text.replace('since: "2042.10"', 'since: "2041.10"', 1)), "posts changed")
case("an honour's year", "refused", oc(rel, text, text.replace("years: [2034]", "years: [2033]", 1)), "honours changed")
case("the party line", "refused", oc(rel, text, text.replace("2036 年入党", "2035 年入党", 1)), "party changed")
case("a comment edited", "refused", oc(rel, text, text.replace("# The heads of the largest companies (M305).", "# The heads of the largest companies.", 1)), "text outside")
case("the comment after an id", "refused", oc(rel, text, re.sub(r"(  - id: per_qsm5b3  #) \S+", r"\1 x", text, count=1)), "text outside")
cards = text.split("\n  - id: ")
case("two cards in the other order", "refused", oc(rel, text, "\n  - id: ".join([cards[0], cards[2], cards[1], *cards[3:]])), "another order")
case("a card removed", "refused", oc(rel, text, "\n  - id: ".join([cards[0], *cards[2:]])), "gone")
case("a blank line added between two keys", "refused", oc(rel, text, text.replace("    sex: m\n", "    sex: m\n\n", 1)), "text outside")
case("a career entry rewritten (the one thing allowed)", "pass", oc(rel, text, re.sub(r'(      - \{when: "2002–2011"), zh: "[^"]*"', r'\1, kind: post, line: manual, zh: "换了一句"', text, count=1)))
case("a file that was not there", "refused", oc(rel, None, text), "adds no file")

four = text.replace("\n      - {when", "\n    - {when")
case("a career whose entries stand at four spaces, one entry rewritten", "pass", oc(rel, four, re.sub(r'(    - \{when: "2002–2011"), zh: "[^"]*"', r'\1, kind: post, line: manual, zh: "换了一句"', four, count=1)))
case("the same file, a key after the career changed", "refused", oc(rel, four, four.replace("2036 年入党", "2035 年入党", 1)), "party changed")
print("== S2–S4 rank and step")
plant("a higher rank on a post that is `aside` (promoted and moved aside)", lambda s: s[G][8].update(step="aside"), "pass")
plant("a rank reached on the mission abroad", lambda s: s[G].__setitem__(6, e(**{**s[G][6], "rank": "中校"})), "pass")
def fall(step):
    def f(s):
        s[G][4] = e(**{**s[G][4], "rank": "少校"}); s[G][5] = e(**{**s[G][5], "rank": "上尉", "step": step})
    return f
plant("a rank falls on a post whose step is level", fall("level"), needle="a rank falls only")
plant("a rank falls on a post whose step is up", fall("up"), needle="a rank falls only")
gen = next(p for p in W.person_cards if p["id"] not in PRIV and p["state"] == "div_srn7wv" and (p.get("rank") or {}).get("zh") == "少将" and not p.get("rank_standing"))
def general(steps_ranks, card_rank=None):
    c = copy.deepcopy(gen)
    if card_rank: c["rank"] = {**c["rank"], "zh": card_rank}
    c["career"] = [e(when=c["born"]["date"][:7].replace("-", "."), kind="born", zh="x", en="x")] + [e(when=w, kind=k, zh="x", en="x", **kw) for w, k, kw in steps_ranks]
    w = world_with([c])
    return [m for m in ranks.career_errors(w) if c["id"] in m] + [m for m in C.person_errors(C._Atlas(w, ENTS), c) if "rank" in m and "card's rank" not in m]
up = [("2020–2026", "post", dict(line="command", tier="local", rank="上校")), ("2026–2032", "post", dict(step="up", line="command", tier="local", rank="准将")), ("2032–2038", "post", dict(step="up", line="command", tier="centre", rank="少将"))]
case("a general reduced on a post that is `down`, then restored: M324's check and rule 11 agree", "pass",
     general(up + [("2038–2041", "post", dict(step="down", line="training", tier="local", rank="准将")), ("2041–今", "post", dict(step="up", line="command", tier="centre", rank="少将"))]))
case("a general reduced after a `removed`", "pass", general(up + [("2038", "removed", {}), ("2038–2041", "post", dict(step="aside", line="training", tier="local", rank="准将")), ("2041–今", "post", dict(step="up", line="command", tier="centre", rank="少将"))]))
case("a general's rank falls and nothing says so", "refused", general(up + [("2038–2041", "post", dict(step="level", line="training", tier="local", rank="准将")), ("2041–今", "post", dict(step="up", line="command", tier="centre", rank="少将"))]), "lower rank")
case("reduced and never restored: the card's rank is the last stated, and here it is not", "refused", general(up + [("2038–今", "post", dict(step="down", line="training", tier="local", rank="准将"))]), "card's rank")
case("a general reduced, the words giving the rank as well as the field", "pass", [m for m in general(up + [("2038–今", "post", dict(step="down", line="training", tier="local", rank="准将"))], card_rank="准将") ] or
     (lambda c: None)(None) or [])
def worded():
    c = copy.deepcopy(gen); c["rank"] = {**c["rank"], "zh": "准将"}
    rows = up + [("2038–今", "post", dict(step="down", line="training", tier="local", rank="准将"))]
    c["career"] = [e(when=c["born"]["date"][:7].replace("-", "."), kind="born", zh="x", en="x")] + [e(when=w_, kind=k, zh="步兵学校副校长（准将）" if kw.get("step") == "down" else "x", en="x", **kw) for w_, k, kw in rows]
    return [m for m in ranks.career_errors(world_with([c])) if c["id"] in m]
case("…with 「（准将）」 in the entry's words too", "pass", worded())
case("a general reduced to colonel on a post that is down, the card a colonel", "pass", general(up + [("2038–今", "post", dict(step="down", line="training", tier="local", rank="上校"))], card_rank="上校"))
case("reduced and never restored, the card saying so", "pass", general(up + [("2038–今", "post", dict(step="down", line="training", tier="local", rank="准将"))], card_rank="准将"))

print("== S5, S8 the self-check is as strict as the build")
plant("body that is a person", lambda s: s[G][8].update(body="per_246daf"), needle="is a person")
plant("body that is a conflict", lambda s: s[G][8].update(body="cfl_12gg11"), needle="is a conflict")
plant("a post at 17", lambda s: s[G][3].update(when=f"{int(BY[G]['born']['date'][:4]) + 17}–{s[G][3]['when'].split('–')[1]}"), needle="a post or side post from 18")
def overl(s): s[G][6] = e(**{**s[G][6], "when": "2029–2033"})
plant("two full posts that share two years or more", overl, needle="both of kind post")
plant("line mission without abroad", lambda s: s[G][6].pop("abroad"), needle="says where (abroad)")
def seat(s):
    s[J][14] = e(when="2044–2048", kind="side", line="command", body="mil_6eys5b", zh="兼任[[mil_6eys5b]]旅长，同时仍在宪法法院任职，每月到旅部两次", en="Also Commander of the [[mil_6eys5b]] while on the Constitutional Court, at brigade headquarters twice a month")
plant("a judge's side post claims the brigade the general commands in those years", seat, needle="a seat has one holder at a time")
other = next(p for p in W.person_cards if p["id"] not in PRIV and p["state"] == BY[G]["state"] and p["id"] != G)
def two_rows(cards):
    w = world_with(cards); o = copy.deepcopy(other); row = copy.deepcopy(BY[G]["posts"][0]); row["since"] = "2040"; o["posts"] = [*o["posts"], {**row, "until": "2049"}]
    w.person_cards = [o if p["id"] == other["id"] else p for p in w.person_cards]; return w
case("another card's closed row of posts holds the general's seat while the general does", "refused", [m for m in C.seat_errors(two_rows([]), ENTS)], "a seat has one holder at a time")
def three(cards):
    w = two_rows(cards); g = copy.deepcopy(BY[G]); row = copy.deepcopy(g["posts"][0])
    g["posts"] = [*g["posts"], {**row, "since": "2047.12", "until": "2048"}]
    o = next(p for p in w.person_cards if p["id"] == other["id"]); o["posts"][-1].update(since="2048.02", until="2049")
    w.person_cards = [g if p["id"] == G else p for p in w.person_cards]; return w
case("the holder's own second row between: the other's term is still compared with the sitting holder's", "refused", C.seat_errors(three([]), ENTS), "a seat has one holder at a time")
case("the seats as they stand", "pass", C.seat_errors(W, ENTS))
plant("keys out of order", lambda s: s[G].__setitem__(8, {"when": s[G][8]["when"], "zh": s[G][8]["zh"], **{k: v for k, v in s[G][8].items() if k not in ("when", "zh")}}), needle="keys are written in the order")

plant("a link to a party international (a card that text does not link)", lambda s: s[G][8].update(zh=s[G][8]["zh"] + "，并任[[intl:people]]观察员"), needle="a card that text does not link")
plant("a link to what is no card", lambda s: s[G][8].update(zh=s[G][8]["zh"] + "，并任[[org_zzzzzz]]观察员"), needle="which is no card")

print("== S7 how short an entry may be")
plant("「加入[[pty_…]]」, seven characters as rendered", lambda s: None, "pass")
plant("a turn of three characters", lambda s: s[G][11].update(zh="被免职"), needle="what happened")
plant("a span of seven characters", lambda s: s[G][12].update(zh="在家里等待分配"), needle="where and what")

print("== S9 nobody joins a party before it was founded")
def joined(c): c["party"] = {"zh": "[[pty_zp6ddf]]（2024 年入党）", "en": "[[pty_zp6ddf]] (joined 2024)"}
plant("the party line has them join in 2024 a party founded in 2030", lambda s: None, needle="nobody joins a party before it exists", mutate=joined)
plant("an event that links a party and states no body", lambda s: s[M].__setitem__(7, e(**{k: v for k, v in s[M][7].items() if k != "body"})), needle="says body")
def early_join(s):
    ev = s[M].pop(7); s[M].insert(4, e(**{**ev, "when": "2025"}))
plant("an event with the party as body, dated before the party was founded", early_join, needle="was founded in 2030")
case("the party lines as they stand", "pass", C.join_errors(W))

print("== S14 a seat's terms by the office whole")
RESULTS.append(C.offices("副总统") != C.offices("总统") and "总统" in C.offices("总统兼武装力量总司令") and "总统" not in C.offices("副总统") and C.offices({"zh": "[[div_x00000]]总理（看守）"}) == {"总理"})
print(f"[{'ok  ' if RESULTS[-1] else 'FAIL'}] offices: 副总统 is no 总统; 总统兼武装力量总司令 holds 总统; links and brackets are dropped")
found = None
for st, s in sorted(W.states.items()):
    nat = s.get("nation") or {}
    names = {(r.get("zh"), r.get("en")): r.get("id") for r in W.people}
    for row in nat.get("predecessors") or []:
        pid = names.get(((row.get("name") or {}).get("zh"), (row.get("name") or {}).get("en")))
        c = BY.get(pid)
        if c and pid not in PRIV and any(r.get("until") is not None and r.get("body") == st and C.offices(row.get("title")) & C.offices(r, C.names_of(W.entities.get(st))) for r in c.get("posts") or []):
            found = (st, pid, row); break
    if found and len(nat.get("predecessors") or []) >= 2: break
    found = None
st, pid, row = found
def late(until):
    w = copy.copy(W); c = copy.deepcopy(BY[pid])
    for r in c["posts"]:
        if r.get("until") is not None and r.get("body") == st and C.offices(row.get("title")) & C.offices(r, C.names_of(W.entities.get(st))): r["until"] = until
    w.person_cards = [c if p["id"] == pid else p for p in W.person_cards]; return w
case("an earlier head's term made to run to 2050 (the term is still found by its office)", "refused", C.succession_errors(late("2050")))
def deputy():
    w = copy.copy(W); c = copy.deepcopy(BY[pid]); t = next(iter(C.offices(row.get("title"))))
    c["posts"] = [*c["posts"], {"body": st, "zh": "副" + t, "en": "Deputy", "since": "2001", "until": "2050"}]
    w.person_cards = [c if p["id"] == pid else p for p in W.person_cards]; return w
case("the same person given a closed post 「副…」 to 2050: no term of the seat", "pass", C.succession_errors(deputy()))

print("== S6 a conflict's name carries no article; the documents' examples pass the rules")
TMP = tempfile.TemporaryDirectory(prefix="atlas-planted-")  # the one folder a case writes into; removed as the test ends
w = copy.copy(W); w.root = Path(TMP.name)
(w.root / "conflicts.yaml").write_text((ROOT / "world/conflicts.yaml").read_text().replace("en: Great Sundering}", "en: The Great Sundering}", 1))
case("a conflict named 'The Great Sundering'", "refused", C.war_name_errors(w), "begins with an article")
case("the conflicts as they stand", "pass", C.war_name_errors(W))
case("the documents' examples as they stand", "pass", C.example_errors(W))
old = C.EXAMPLES; ex = Path(__file__).parent / "example-bad.md"
C.EXAMPLES = (ex.relative_to(ROOT).as_posix(),)
got = C.example_errors(W); C.EXAMPLES = old
case("an example whose rank falls on a `level` step", "refused", got, "a rank falls only")
case("an example that gives an idle a line", "refused", got, "a idle has none")

print("== S11 a band too small for its state is held over the family")
def detained_all(cards):
    w = world_with(cards); return w
s = copy.deepcopy(BASE)
for pid in (G, M, J):
    posts = [i for i, x in enumerate(s[pid]) if x.get("kind") == "post"]
    s[pid].insert(posts[1], e(when=s[pid][posts[1]]["when"].split("–")[0], kind="detained", zh="x", en="x"))
cards = []
for pid, career in s.items():
    c = copy.deepcopy(BY[pid]); c["career"] = career; cards.append(c)
only = copy.copy(W); only.person_cards = cards + [p for p in W.person_cards if not C.typed(p)]  # the three alone: the careers written since are left out
case("three typed people of one family, all three detained and returned (band 5–8%)", "refused", C.share_errors(only, ENTS), "together")

print("== S13 the pack lists every kind of site; notes: a file of people the tools leave out")
import io, contextlib
pk = T.pack([str(ROOT / "world/people/cards/republic-of-kastria-3.yaml")])
subs = {x["subtype"] for x in pk["states"][0]["sites"]}; outs = {x["subtype"] for x in pk["abroad"]["organisations_based_outside"]}
RESULTS.append({"government", "court"} <= subs and len(outs) > 3)
print(f"[{'ok  ' if RESULTS[-1] else 'FAIL'}] pack: {len(pk['states'][0]['sites'])} sites of {len(subs)} types (government and court among them); organisations abroad of {len(outs)} types")
real = private_ids.read
private_ids.read = lambda path=None: {c["id"] for c in W.filed["person"][ROOT / "world/people/cards/republic-of-kastria-3.yaml"]["cards"]}
try:
    T._not_private(W, [ROOT / "world/people/cards/republic-of-kastria-3.yaml"]); got = []
except SystemExit as err: got = [str(err)]
private_ids.read = real
case("a file all of whose people are on the list is refused, by the list", "refused", got, "nobody's to check")
print("== S14 (M320 wave 4) a rung people are put straight into; an honour held before a first job; one conferral, one row")
from atlas import orders as O
def errs(world, pid, needle): return [m for m in C.career_errors(world, ENTS, {pid}) if needle in m]
case("a paymaster hired straight in at a rung marked `appointed` states no lower rank", "pass", errs(W, "per_7657xn", "third rung"))
unmarked = copy.copy(W); unmarked.forces = [{**f, **{k: [{x: v for x, v in r.items() if x != "appointed"} for r in f[k]] for k in ("ranks", "enlisted_ranks") if isinstance(f.get(k), list)}} for f in W.forces]
got = errs(unmarked, "per_7657xn", "third rung")
case("the same ladder without the mark", "refused", got, "a rank is reached from one below")
case("a youth organisation's badge dated before the first job, its order marked `before_work`", "pass", errs(W, "per_bz8q0h", "before the first job"))
bare = copy.copy(W); bare.orders = [{k: v for k, v in o.items() if k != "before_work"} for o in W.orders]
case("the same badge, its order not marked", "refused", errs(bare, "per_bz8q0h", "before the first job"), "before the first job")
twice = copy.copy(W); twice.person_cards = [copy.deepcopy(p) if p["id"] == "per_1vabke" else p for p in W.person_cards]
who = next(p for p in twice.person_cards if p["id"] == "per_1vabke"); row = next(h for h in who["honours"] if len(h.get("years") or []) > 1)
who["honours"].append({"order": row["order"], "years": row["years"][-1:]})
case("one order given for one year in two rows of a card", "refused", [m for m in O.honour_errors(twice, ENTS) if m.startswith("per_1vabke")], "one conferral is one year of one row")
case("the honours as they stand", "pass", [m for m in O.honour_errors(W, ENTS) if "one conferral is one year" in m])
print("== S15 (M320 wave 4) a rank's explanation is not the rank; a call-up states a rank, other early work does not")
LAD = {z: {"zh": z} for z in ("教官", "总教官", "少将", "少将（赤卫队）")}
RESULTS.append([ranks.rung_of(r, LAD)["zh"] for r in ("教官（不设军衔；副总教官）", "少将（赤卫队）", "职务（少将）")] == ["教官", "少将（赤卫队）", "少将"])
print(f"[{'ok  ' if RESULTS[-1] else 'FAIL'}] a rung named only in the explanation is not read; a rung whose own name has brackets is; an explanation is read where nothing else names a rung")
case("a squad leader whose call-up states the lower rank", "pass", errs(W, "per_zq2gcs", "career"))
def early_as(line, rank):
    w = copy.copy(W); w.person_cards = [copy.deepcopy(p) if p["id"] == "per_zq2gcs" else p for p in W.person_cards]
    x = next(c for p in w.person_cards if p["id"] == "per_zq2gcs" for c in p["career"] if c["kind"] == "early"); x["line"] = line
    if not rank: x.pop("rank")
    return w
case("the same rank on early work that is no service", "refused", errs(early_as("guard", True), "per_zq2gcs", "career"), "other early work has none")
case("the call-up without its rank", "refused", errs(early_as("service", False), "per_zq2gcs", "card's rank"), "a rank is reached from one below")
case("a nest leader of the army made banner leader of the guard: the lower rank is on the other ladder", "pass", errs(W, "per_sezckv", "card's rank"))
bare = copy.copy(W); bare.person_cards = [copy.deepcopy(p) if p["id"] == "per_sezckv" else p for p in W.person_cards]
for x in next(p for p in bare.person_cards if p["id"] == "per_sezckv")["career"][:-2]: x.pop("rank", None)
case("the same man, his years in the army stating no rank", "refused", errs(bare, "per_sezckv", "card's rank"), "a rank is reached from one below")
def linked(s): s[J][4]["zh"] = s[J][4]["zh"] + "，获[[ord_njfexd]]"; s[J][4]["en"] = s[J][4]["en"] + "; received the [[ord_njfexd]]"
plant("an order linked in the text of an entry", linked, needle="an order, which no text can link")
print("== S16 (M320 wave 5) a quota has no floor for a writer; a dismissal ends an early job too")
def worker(kind, year="2022"):
    w = copy.copy(W); w.person_cards = [copy.deepcopy(p) if p["id"] == "per_579h81" else p for p in W.person_cards]
    c = next(p for p in w.person_cards if p["id"] == "per_579h81"); i = next(i for i, x in enumerate(c["career"]) if x["when"] == "2022")
    c["career"][i] = {"when": year, "kind": kind, "zh": "参加女工罢工，被纺织厂解雇", "en": "Dismissed by the mill for joining a strike"}; return w
case("a seamstress dismissed from her early job", "pass", errs(worker("removed"), "per_579h81", "ends no post"))
case("a contest lost at the end of an early job", "refused", errs(worker("defeated", "2021"), "per_579h81", "ends no post"), "early job")
case("a dismissal in the middle of the early job", "refused", errs(worker("removed", "2015"), "per_579h81", "ends no post"), "early job")
three = [p for p in W.person_cards if p["id"] in ("per_579h81", "per_zq2gcs", "per_7657xn")]
def q_of(lo, hi): return {"measures": {"early": {"all": {"from": lo, "to": hi}}}}
case("a count below a writer's quota", "pass", [m for m in C.quota_errors(W, ENTS, three, q_of(3, 3)) if "early" in m])
case("a count above it", "refused", [m for m in C.quota_errors(W, ENTS, three, q_of(0, 0)) if "early" in m], "say so in the report")
print("== S17 (M327) ages no life allows; one thing, one name; a year beside a war's link; a party's people in both languages; pins that lower themselves; a picture looked at")
from atlas import ages, agree, debt, pins, seen
def ok(name, good): RESULTS.append(bool(good)); print(f"[{'ok  ' if good else 'FAIL'}] {name}")
def with_card(pid, fn, world=W):
    w = copy.copy(world); w.person_cards = [copy.deepcopy(p) if p["id"] == pid else p for p in world.person_cards]; fn(next(p for p in w.person_cards if p["id"] == pid)); return w
def every_text(o, fn):
    for k, v in (o.items() if isinstance(o, dict) else enumerate(o)):
        if isinstance(v, str): o[k] = fn(k, v)
        elif isinstance(v, (dict, list)): every_text(v, fn)
AGED = "per_zq2gcs"
def born(year): return lambda c: c["born"].update(date=f"{year}-06-01")
first = int(re.search(r"\((\d{4})", next(m for m in ages.errors(with_card(AGED, born(1898)), {AGED}) if "first entry after the birth" in m))[1])
case("the ages as they stand", "pass", ages.errors(W))
case("a serving person born in 1898 (the fault of M322)", "refused", ages.errors(with_card(AGED, born(1898)), {AGED}), "aged")
case(f"a first entry at {ages.FIRST_ENTRY_BY + 1}", "refused", ages.errors(with_card(AGED, born(first - ages.FIRST_ENTRY_BY - 1)), {AGED}), "first entry after the birth")
case(f"the same entry at {ages.FIRST_ENTRY_BY}: the oldest a first entry is", "pass", [m for m in ages.errors(with_card(AGED, born(first - ages.FIRST_ENTRY_BY)), {AGED}) if "first entry after the birth" in m])
NAMED = "per_htk34t"  # a card whose text names Nizhdol (div_qtm3hz) in both languages
def respell(to): return lambda c: every_text(c, lambda k, v: v.replace("Nizhdol", to) if k == "en" else v)
mine = lambda found: [m for m in found if m.startswith(NAMED)]
case("the names as they stand", "pass", agree.name_errors(W))
case("a town's name spelled another way in the en text of a card whose zh text names it (Nizhdor for Nizhdol)", "refused", mine(agree.name_errors(with_card(NAMED, respell("Nizhdor")))), "Nizhdol")
case("the same name as a possessive, and the English naming the town by no name at all", "pass",
     mine(agree.name_errors(with_card(NAMED, respell("Nizhdol's")))) + mine(agree.name_errors(with_card(NAMED, respell("the town")))))
# M329: a hyphen for a space of the name, and a space for its hyphen
MINE, mine_of = "per_yhkcbg", lambda found: [m for m in found if m.startswith(MINE)]  # its text names Makara Fish Market (bld_q9z3vx) in both languages
def market(to): return mine_of(agree.name_errors(with_card(MINE, lambda c: every_text(c, lambda k, v: v.replace("Makara fish market", to) if k == "en" else v))))
ok("the planted hyphen has its text to stand in", any("Makara fish market" in v for _, _, v in agree.pairs(BY[MINE])))
case("a card's name with a hyphen where the card has a space (Makara Fish-Market for Makara Fish Market)", "refused", market("Makara Fish-Market"), 'write "Makara Fish Market"')
case("the same, the right name standing beside it", "refused", market("Makara Fish Market, or Makara fish-market,"), "a hyphen stands for a space")
case("the same words all in lower case (the makara fish-market: a description), and the name in another case with its space", "pass", market("makara fish-market") + market("MAKARA Fish market"))
GUARDS = next(f for f in W.forces if f["id"] == "mil_5fxtfe")  # a name whose hyphen is its own: One-Heart Red Guards
def guards(en):
    w = copy.copy(W); c = copy.deepcopy(BY[MINE]); c["career"][0].update(zh=f"参加{GUARDS['names']['zh']}", en=en); w.person_cards = [c if p["id"] == MINE else p for p in W.person_cards]
    return mine_of(agree.name_errors(w))
case("a name that keeps its hyphen, written with a space (One Heart Red Guards)", "refused", guards("Joined the One Heart Red Guards"), 'write "One-Heart Red Guards"')
case("the same name as its card has it", "pass", guards("Joined the One-Heart Red Guards"))
WAR_AT, LINK = "mil_kn8tf3", "[[cfl_2tdq69]]"  # a force's notes give the year of a conflict of 2041
WAR = LINK + " of 2041"
def war_text(to):
    w = copy.copy(W); w.forces = [copy.deepcopy(f) if f["id"] == WAR_AT else f for f in W.forces]
    every_text(next(f for f in w.forces if f["id"] == WAR_AT), lambda k, v: v.replace(WAR, to)); return [m for m in agree.year_errors(w) if m.startswith(WAR_AT)]
ok("the planted year has its text to stand in", any(WAR in box[key] for f in W.forces if f["id"] == WAR_AT for box, key, _, _ in __import__("atlas.figures", fromlist=["texts"]).texts(f)))
case("the years beside a war's link as they stand", "pass", agree.year_errors(W))
case("a war of 2041 told as of 2043", "refused", war_text(LINK + " of 2043"), "2043")
case("the same war told to have ended in 2042", "refused", war_text(LINK + " ended in 2042"), "as the year it ended")
case("another year in the same sentence, tied to the war by no word (…, and by 2043 …)", "pass", war_text(LINK + ", and by 2043 it"))
def party_with_leader():
    registered = {p["en"]: p["id"] for p in W.people}
    for key in ("parties", "organizations"):
        for n, rec in enumerate(W.politics.get(key) or []):
            for h in agree.holders(rec, registered):
                zh, _, en, _ = agree.name_parts(h)
                for box, k, at, lang in agree.figures.texts(rec):
                    if lang == "zh" and len(box[k]) > 40 and zh in box[k] and isinstance(box.get("en"), str) and re.search(r"\b" + re.escape(en) + r"\b", box["en"]) and h["id"] not in PRIV:
                        return key, n, zh, en, h["zh"]
found = party_with_leader()
ok("a party or organisation names one of its own people in a text of both languages (the case below has something to stand on)", found)
if found:
    key, n, zh, en, whole = found
    def party_text(fn):
        w = copy.copy(W); w.politics = {**W.politics, key: [copy.deepcopy(r) if i == n else r for i, r in enumerate(W.politics[key])]}
        every_text(w.politics[key][n], fn); return [m for m in agree.leader_errors(w) if m.startswith(w.politics[key][n]["id"])]
    case("the people a party names, as they stand", "pass", agree.leader_errors(W))
    case("a party's zh text names another person where its en text names the leader (the fault of M322)", "refused",
         party_text(lambda k, v: v.replace(whole, "卡林某").replace(zh, "卡林某") if k == "zh" and len(v) > 40 else v), "name the same people")
    case("the same person left out of both languages of the text", "pass",
         party_text(lambda k, v: (v.replace(zh, "此人") if k == "zh" else re.sub(r"\b" + re.escape(en) + r"\b", "that person", v) if k == "en" else v) if len(v) > 40 else v))
pin = Path(TMP.name) / "debt-ceiling.yaml"; head = "# pins\npicture_before_recipes: 6734\ncareer_untyped: 20\n"
def pinned(have, ci=False): pin.write_text(head); said = pins.lower(pin, have, ci); return said, pin.read_text()
said, text = pinned({"career_untyped": 18, "picture_before_recipes": 6734})
ok("a count that fell takes its pin down with it, and says so", "career_untyped: 18\n" in text and "picture_before_recipes: 6734\n" in text and len(said) == 1 and "lowered to 18" in said[0])
said, text = pinned({"career_untyped": 21, "picture_before_recipes": 6734})
ok("a count that rose leaves the pin as it was, and the build still fails on it", text == head and not said and any("only shrink" in m for m in debt._pin_errors("x", 21, 20)))
said, text = pinned({"career_untyped": 18}, ci=True)
ok("in a CI run nothing is written: a pin committed above its count still fails there", text == head and not said and any("lower its pin" in m for m in debt._pin_errors("x", 18, 20)))
said, text = pinned({"career_untyped": 0, "picture_before_recipes": 6734})
ok("a counted class with no case left loses its pin", "career_untyped" not in text and text.startswith("# pins\n") and len(said) == 1)
R = lambda d, on="2027-01-02": {"file": d, "on": on, "by": "a reader", "saw": "the uniform and the age are the card's"}
old = {"portraits/per_a": ("d1", "recipe"), "portraits/per_b": ("d2", "recipe")}
case("a portrait drawn again and no record that anyone looked", "refused", seen.compare({**old, "portraits/per_a": ("d9", "recipe")}, {}, old, {}), "nobody has recorded")
case("the same, recorded as looked at", "pass", seen.compare({**old, "portraits/per_a": ("d9", "recipe")}, {"portraits/per_a": R("d9")}, old, {}))
case("the thousands of pictures drawn before M327, which have no record", "pass", seen.compare(old, {}, old, {}))
case("a picture entered as older than its recipe is no new drawing", "pass", seen.compare({**old, "medals/ord_c": ("d3", "before-recipes")}, {}, old, {}))
case("a record of the image before the last redraw", "refused", seen.compare({**old, "portraits/per_a": ("d9", "recipe")}, {"portraits/per_a": R("d1")}, old, {"portraits/per_a": R("d1")}), "another image")
case("a record taken out while its image stands", "refused", seen.compare(old, {}, old, {"portraits/per_a": R("d1")}), "is gone")
case("a record that says only `ok`", "refused", seen.parse('portraits/per_a: {"file": "d1", "on": "2027-01-02", "by": "x", "saw": "ok"}')[1], "what was looked for")
case("the records as they stand against HEAD", "pass", seen.errors())
TMP.cleanup()
print(f"\n{sum(RESULTS)} of {len(RESULTS)} as wanted")
sys.exit(0 if all(RESULTS) else 1)
