"""The working method's own tools, held to what they say (M328): a step of the gate (scripts/gate.sh, `workflow`).

    python pipeline/tests/workflow.py

It needs no build and reads nothing under world/: every case is made here, with ids no card has (per_fx…, div_fx…,
cfl_fx…). For each thing pipeline/tools/screen.py flags there is the fault as it happened on 2027-01-01 (DECISIONS.md:
the look backs of M320 and the closing of M322) and a case one step away that must pass; then the register of things
noticed (atlas/noticed.py) and the register of plots (atlas/plots.py). One line a case: what was wanted, what came.
Exit 0 only when every case is as wanted."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline")); sys.path.insert(0, str(ROOT / "pipeline" / "tools"))
from atlas import careers as C, noticed, plots  # noqa: E402
import screen as S  # noqa: E402

RESULTS = []


def case(name, want, found, needle=None):
    """want `refused`: something was found (and says `needle`); want `pass`: nothing was."""
    hit = [m for m in found if needle is None or needle in m]
    ok = bool(hit) if want == "refused" else not found
    RESULTS.append(ok)
    print(f"[{'ok  ' if ok else 'FAIL'}] want {want:7} got {'refused' if found else 'passed '} | {name}")
    for m in (hit or found)[:2]:
        print("         ", str(m)[:230])


# ---- the fixture: two states, five people, four wars ------------------------------------------------------------------
# each id stands here once and is registered in scripts/state-names.json (the check that no code names a card reads
# this file too); an id that is no id by the grammar (per_fxhon1: no `o` in one) needs no registering
A, B, ELSEWHERE, THIRD, FOURTH = "div_fxsta1", "div_fxsta2", "div_fxsta5", "div_fxsta3", "div_fxsta4"
DET1, DET2, DET3 = "per_fxdet1", "per_fxdet2", "per_fxdet3"
WAR1, WAR2, WAR3, WAR4 = "cfl_fxwar1", "cfl_fxwar2", "cfl_fxwar3", "cfl_fxwar4"
def e(when, kind, zh="在本地机关任职多年，管档案和收发", en="Served for years in the local office, keeping the files", **k): return {"when": when, "kind": kind, **k, "zh": zh, "en": en}  # noqa: E704
def person(pid, state, career, honours=()): return {"id": pid, "state": state, "born": {"date": "1990-01-01"}, "honours": [{"order": "ord_fxord1", "years": [y]} for y in honours], "career": career}  # noqa: E704
PEOPLE = {p["id"]: p for p in (
    person("per_fxhon1", A, [e("2012–2030", "post", line="command", tier="local"), e("2030–今", "post", step="up", line="command", tier="centre")], honours=(2038,)),
    person(DET1, A, [e("2012–2031", "post", line="command", tier="local"), e("2031–2032", "detained"), e("2032–今", "post", step="level", line="command", tier="local")]),
    person(DET2, B, [e("2012–2031", "post", line="command", tier="local"), e("2031–2032", "detained"), e("2032–今", "post", step="level", line="command", tier="local")]),
    person(DET3, B, [e("2012–2033", "post", line="command", tier="local"), e("2033–2034", "detained"), e("2034–今", "post", step="level", line="command", tier="local")]),
    person("per_fxcon1", ELSEWHERE, [e("2012–今", "post", zh="在港口的一家工程公司做合同", en="Contracts for an engineering firm of the port", line="business")]),
)}
WARS = {w["id"]: w for w in (
    {"id": WAR1, "start": "2018.02", "end": "2020.11", "sides": [{"states": [A]}, {"states": [THIRD]}]},
    {"id": WAR2, "start": "2019", "end": "2019.09", "sides": [{"states": [THIRD]}, {"states": [FOURTH]}]},
    {"id": WAR3, "start": "2019.05", "end": "2021", "sides": [{"states": [B]}, {"states": [FOURTH]}]},
    {"id": WAR4, "start": "2040", "end": "2041", "sides": [{"states": [A]}, {"states": [B]}]},
)}
BAND = {A: (1, 2), B: (1, 3)}  # the fewest and the most of each state's people the fixture's one band (`detained`) allows
PRIVATE = "per_fxpriv"
PLOTS = {"frostbitten-toes": {"what": "冻伤脚趾", "scope": "all", "words": ["冻伤", "frostbit"], "on": [DET1], "since": "M328"},
         "lorry-borrowed-for-water": {"what": "借车拉水", "scope": B, "words": ["借车"], "on": [DET2], "since": "M328"}}


def bands(state, cards):
    """The fixture's band, counted by the build's own measure over the fixture's people of the state."""
    if state not in BAND:
        return {}
    swapped = {c["id"]: c for c in cards}
    mine = [swapped.get(pid, p) for pid, p in PEOPLE.items() if p["state"] == state]
    return {"detained": (sum(1 for p in mine if C.MEASURES["detained"](C.entries(p))), len(mine), *BAND[state], "fixture")}


CTX = S.Ctx(set(PEOPLE) | set(WARS) | {A, B, ELSEWHERE, "mil_fxunit", "ord_fxord1"}, PEOPLE, WARS, PLOTS, {PRIVATE}, bands)


def rec(card, change, **k):
    r = {"card": card, "change": change, "done": False, "at": None, "entry": None, "zh": None, "en": None, "when": None, "turn": "none", "plot": None, "war": None,
         "echo": None, "evidence": "the card's own posts and the unit's card for those years", "rank": 1, "moves": {}, "note": ""}
    assert not set(k) - set(r), set(k) - set(r)
    return {**r, **k}


def flags(*records, kind=None, ctx=CTX):
    got = S.screen([json.dumps(r, ensure_ascii=False) for r in records], ctx)
    return [f"line {r['line']} [{f['flag']}] {f['why']}" for r in got["flagged"] for f in r["flags"] if kind is None or f["flag"] == kind]


print("== screen.py (a) a plot already used")
toes = rec(DET1, "extend", at="2012–2031", zh="那年冬天在山口冻伤了两个脚趾", en="That winter he lost two toes to frostbite on the pass", plot="frostbitten-toes")
case("a plot the register has, scope all", "refused", flags(toes, kind="plot"), "is used")
case("the same story under a new key: its words give it away", "refused", flags({**toes, "plot": "a-cold-winter"}, kind="plot"), "its words hold")
case("near miss: a plot the register holds for another state only", "pass",
     flags(rec(DET1, "extend", at="2012–2031", zh="旱季里借车给连队拉了一个月的水", en="In the dry season he borrowed a lorry and hauled water for the company for a month", plot="lorry-borrowed-for-water")))
case("the same plot, in the state the register holds it for", "refused",
     flags(rec(DET2, "extend", at="2012–2031", zh="旱季里借车给连队拉了一个月的水", en="In the dry season he borrowed a lorry and hauled water for the company for a month", plot="lorry-borrowed-for-water"), kind="plot"), "is used")
clinic = lambda pid, rank: rec(pid, "extend", at="2012–2031", zh="夜里的产科关了门，他开车送人去邻县", en="The night maternity ward had shut; he drove them to the next county", plot="night-ward-shut", rank=rank)  # noqa: E731
case("one new plot twice in one hand-back: the lower ranked is flagged", "refused", flags(clinic(DET1, 2), clinic(DET2, 1), kind="plot"), "line 1 [plot] the plot `night-ward-shut` is also that of line 2")
case("near miss: a new plot told once", "pass", flags(clinic(DET1, 1)))

print("== screen.py (b) an honour and a fall in one year (DECISIONS.md: 2038, a self-criticism in the year of an order)")
fall = lambda when: rec("per_fxhon1", "add", entry=e(when, "event", zh="在军区党委会上作检讨，调离军区", en="Made a self-criticism before the district's party committee and was moved out of the district"),  # noqa: E731
                        turn="self-criticism", plot="self-criticism-and-transfer", echo={"card": "mil_fxunit", "field": "notes", "zh": "当年军区一名副职作检讨后调离", "en": "A deputy of the district made a self-criticism that year and was moved"})
case("a self-criticism in 2038, the year of an order on the card", "refused", flags(fall("2038"), kind="honour"), "the year of an honour")
case("near miss: the same in 2037", "pass", flags(fall("2037")))
case("a demotion the record does not call a fall: the entry's own step says it", "refused",
     flags(rec("per_fxhon1", "add", entry=e("2038–2039", "post", step="down", line="command", tier="local"), moves={"setback": 1}), kind="honour"), "step down")
case("a detention that runs over the year of the order", "refused", flags(rec("per_fxhon1", "add", entry=e("2037–2039", "detained"), turn="detention"), kind="honour"), "in 2038")
case("an honour told in the year the career has a detention", "refused",
     flags(rec(DET1, "extend", at="2031–2032", zh="当年获颁一枚纪念章", en="He was given a commemorative medal that year", when="2031", turn="honour"), kind="honour"), "the year of a fall")

print("== screen.py (c) a war two wars could be (DECISIONS.md: a contract signed in 2019 'between the lines', four wars that year)")
lines = lambda when, war: rec("per_fxcon1", "extend", at="2012–今", zh=f"{when[:4]} 年在[[{war}]]的两军阵地之间签下一份合同", en=f"In {when[:4]} he signed a contract between the lines of the [[{war}]]", when=when, war=war)  # noqa: E731
case("2019, a war linked by inference: two others fit by the years", "refused", flags(lines("2019", WAR1), kind="war"), f"2 other wars fit as well ({WAR2}, {WAR3}")
case("near miss: 2040, when one war was fought", "pass", flags(lines("2040", WAR4)))
case("near miss: 2019, a person whose own state fought the war linked and no other", "pass",
     flags(rec("per_fxhon1", "extend", at="2012–2030", zh=f"2019 年随团参加[[{WAR1}]]", en=f"In 2019 he went with his regiment to the [[{WAR1}]]", when="2019", war=WAR1)))
case("a war linked in years it was not fought", "refused", flags(lines("2030", WAR1), kind="war"), "the years do not meet")

print("== screen.py (d) a proposal that moves a band (DECISIONS.md: a suspension taken out, the state's `detained` under its band)")
lift = lambda pid, moves: rec(pid, "remove", at="|detained", moves=moves)  # noqa: E731
case("the one detention of a state held to one at least, taken out", "refused", flags(lift(DET1, {"detained": -1}), kind="band"), "outside its band: detained: 1 of 2 → 0 of 2")
case("near miss: one of two detentions taken out, and the record says what it moves", "pass", flags(lift(DET2, {"detained": -1})))
case("the same, and the record says it moves nothing", "refused", flags(lift(DET2, {}), kind="band"), "it moves detained, and its `moves` says none")
case("two proposals that each stay within the band and together leave it", "refused", flags(lift(DET2, {"detained": -1}), lift(DET3, {"detained": -1}), kind="band"), "with the other kept proposals")
case("a removal a fixer has already made is in the counts as they stand, and is not made again", "pass", flags({**lift(DET1, {"detained": -1}), "done": True}))
case("words added to an entry that claim to move a count", "refused", flags(rec(DET2, "extend", at="2012–2031", zh="其间在团部值了两年夜班", en="He kept the night watch at regimental headquarters for two of those years", moves={"gap": 1}), kind="band"), "changes no entry")

print("== screen.py (e) a card there is not, and a person whose card is private")
case("a proposal on a card that does not exist", "refused", flags(rec("per_fxnone", "extend", at="2012–2031", zh="其间在团部值了两年夜班", en="He kept the night watch for two years"), kind="id"), "no such card")
case("an echo on a card that does not exist", "refused", flags({**fall("2037"), "echo": {"card": "mil_fxgone", "field": "notes", "zh": "当年一名副职调离", "en": "A deputy was moved that year"}}, kind="id"), "mil_fxgone")
case("an entry the card has not", "refused", flags(rec(DET1, "extend", at="2013–2031", zh="其间在团部值了两年夜班", en="He kept the night watch for two years"), kind="id"), "no entry of the career")
case("near miss: every card named is there", "pass", flags(fall("2037")))
case("what a writer could not settle is kept for whoever rules", "pass", flags(rec("per_fxhon1", "open", at="honours", note="the order of 2038 cannot be met from the true career")))
got = S.screen([json.dumps(rec(PRIVATE, "extend", at="2012–2031", zh="其间在团部值了两年夜班", en="He kept the night watch for two years")),
                json.dumps({**fall("2037"), "note": f"the same evening as {PRIVATE}"}), json.dumps(fall("2037")), "{not json", json.dumps({"card": "per_fxhon1"})], CTX)
told = json.dumps(got, ensure_ascii=False)
case("a private person's card, and a note that names one: both dropped and counted, neither shown", "pass",
     [m for m, bad in ((f"withheld is {got['withheld']}, not 2", got["withheld"] != 2), ("the id is in what the screening gives back", PRIVATE in told),
                       (f"kept is {len(got['kept'])}, not 1", len(got["kept"]) != 1)) if bad])
case("a line that is not JSON and a record with keys missing are dropped, each with its line", "pass", [] if [n for n, _ in got["dropped"]] == [4, 5] else [str(got["dropped"])])

print("== the brief shows the format the screening reads (pipeline/tools/briefs/careers.md)")
BRIEF = (ROOT / "pipeline" / "tools" / "briefs" / "careers.md").read_text(encoding="utf-8").split("HAND BACK, as your last message", 1)[-1]
shown = [ln.strip() for ln in BRIEF.splitlines() if ln.strip().startswith('{"card"')]
case("the brief gives one example record, and it is in the format", "pass", [m for ln in shown if (m := S.form(json.loads(ln)))] if len(shown) == 1 else [f"{len(shown)} example records"])
keys_of = lambda text: [k for ln in text.splitlines() if ln.startswith("  ") and not ln.startswith("   ") for k in ln.strip().split("  ")[0].split(", ")]  # noqa: E731
listed = keys_of(BRIEF.split("keys in this order:", 1)[-1].split("What gets a record", 1)[0])
case("the keys the brief lists are the format's, in its order", "pass", [] if tuple(listed) == S.KEYS else [f"the brief lists {listed}"])
case("the tool's own account of the format lists the same keys", "pass", [] if tuple(keys_of(S.RECORD.split("\n", 1)[1])) == S.KEYS else ["screen.py RECORD"])

print("== the register of things noticed (atlas/noticed.py)")
ITEM = {"what": "部队名里用连字符还是空格，两种都是卡名", "where": ["world/military"], "who": "owner", "opened": "M327", "due": "M329"}
OLD = {"unit-names-hyphen-or-space": ITEM, "readme-road-number-forms": {**ITEM, "who": "coordinator"}}
ONE = {"readme-road-number-forms": OLD["readme-road-number-forms"]}
BEFORE = "- M327：留给用户的：部队名里的连字符还是空格。\n"
case("a line taken out and no ruling", "refused", noticed.compare(ONE, OLD, BEFORE, BEFORE), "unit-names-hyphen-or-space is gone")
case("the same, and DECISIONS.md rules on it by its key in new text", "pass", noticed.compare(ONE, OLD, BEFORE + "- 用户定：部队名用空格（unit-names-hyphen-or-space）。\n", BEFORE))
case("the key already stood in the old text, and nothing new names it", "refused", noticed.compare(ONE, OLD, BEFORE + "unit-names-hyphen-or-space\n", BEFORE + "unit-names-hyphen-or-space\n"), "is gone")
case("new text that names only a longer key", "refused", noticed.compare(ONE, OLD, BEFORE + "- 定了 unit-names-hyphen-or-space-in-english。\n", BEFORE), "is gone")
case("a line added", "pass", noticed.compare({**OLD, "two-names-for-one-festival": ITEM}, OLD, BEFORE, BEFORE))
case("a line that stays and says something else (a later `due`), no ruling", "refused", noticed.compare({**OLD, "unit-names-hyphen-or-space": {**ITEM, "due": "M340"}}, OLD, BEFORE, BEFORE), "no longer says what it said")
case("the commit that brings the register in", "pass", noticed.compare(OLD, None, BEFORE, ""))
row = lambda key, item: f"{key}: {json.dumps(item, ensure_ascii=False)}"  # noqa: E731
case("a well-formed file", "pass", noticed.parse("# heading\n" + row("readme-road-number-forms", ITEM) + "\n" + row("unit-names-hyphen-or-space", ITEM))[1])
case("an item with nobody to decide it", "refused", noticed.parse(row("unit-names-hyphen-or-space", {**ITEM, "who": "someone"}))[1], "who (owner or coordinator)")
case("an item due before it was opened", "refused", noticed.parse(row("unit-names-hyphen-or-space", {**ITEM, "due": "M320"}))[1], "due not before opened")
case("an item that says only `ok`", "refused", noticed.parse(row("unit-names-hyphen-or-space", {**ITEM, "what": "ok"}))[1], "what (a sentence)")
case("a key of one word (it could not be told in DECISIONS.md)", "refused", noticed.parse(row("hyphen", ITEM))[1], "two or more")
case("a stage ticked is done, one not ticked is not", "pass", [] if noticed.stages_done("- M327 ✅ x\n- M328 y\n- M329 z\n") == {"M327"} else ["stages_done"])
case("the register as it stands, against HEAD", "pass", noticed.form_errors() + noticed.shrink_errors())

print("== the register of plots (atlas/plots.py)")
case("a well-formed file", "pass", plots.parse("# heading\n" + "\n".join(row(k, p) for k, p in sorted(PLOTS.items())))[1])
case("a plot nobody carries", "refused", plots.parse(row("frostbitten-toes", {**PLOTS["frostbitten-toes"], "on": []}))[1], "at least one")
case("a scope that is no id", "refused", plots.parse(row("frostbitten-toes", {**PLOTS["frostbitten-toes"], "scope": "the north"}))[1], "scope")
case("the register as it stands", "pass", plots.errors())

print(f"\n{sum(RESULTS)} of {len(RESULTS)} cases as wanted")
sys.exit(0 if all(RESULTS) else 1)
