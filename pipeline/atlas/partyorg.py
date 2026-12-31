"""A party's organs and departments, the offices its people hold, the party internationals, and an organisation's
structure (M195–M197). Run last in politics.annotate, so that every name drawn here comes after everyone else's and
adding it renames no one.

A party's organs (its congress, committees and control bodies) and its departments come from its type's template
(PARTY_ORGANS, PARTY_DEPARTMENTS) unless world/party-structure/*.yaml gives the party its own
(`organs:`, `departments:`; merged into politics by World._merge_structure). An organ's
size is scaled to the party's membership; a department's head is the holder of the matching post the party already
has (组织部部长 …) or is drawn. The posts the departments take are left out of the leadership list, so nobody is shown
twice."""
from __future__ import annotations

import math

from . import schema

L = lambda zh, en: {"zh": zh, "en": en}  # noqa: E731


def _clip(x: float, lo: int, hi: int) -> int:
    return int(min(hi, max(lo, round(x))))


def _odd(n: int) -> int:
    return n + 1 - n % 2


# size rules: members → seats. The congress is roughly one delegate per few hundred members, the committee one per
# few thousand, so a small party has a small congress; every rule is clipped to what real parties of the kind have.
SIZE = {
    "congress": lambda m: _clip(m / 120, 60, 2500),
    "delegates_small": lambda m: _clip(m / 60, 40, 600),
    "committee": lambda m: _odd(_clip(m / 1500, 21, 205)),
    "council": lambda m: _odd(_clip(m / 2000, 25, 151)),
    "executive": lambda m: _odd(_clip(math.log10(max(m, 10)) * 2.6 - 2, 7, 15)),
    "politburo": lambda m: _odd(_clip(9 + math.log10(max(m, 10)) * 2, 13, 25)),
    "control": lambda m: _odd(_clip(m / 8000, 5, 99)),
    "tribunal": lambda m: _odd(_clip(3 + math.log10(max(m, 10)), 5, 9)),
    "elders": lambda m: _odd(_clip(m / 2000, 15, 61)),
    "small": lambda m: _odd(_clip(3 + math.log10(max(m, 10)), 5, 11)),
    "all": lambda m: m,
}


def unit_words(home: dict, pid: str) -> dict[str, dict]:
    """What a party's templates call the bodies of the first-level unit it is a party of: {unit, local} → {zh, en},
    from the unit's kind (schema/enums.json unit_type words `adjective`, `local_party`). A template that asks for a
    word its home has none of is an error naming the party and the word."""
    words = (schema.names("unit_type").get(home.get("unit_type")) or {}).get("words") or {}

    class Asked(dict):
        def __missing__(self, key):
            raise ValueError(f"{pid}: its party type's template names the {key} of its home, and {home.get('id')} "
                             f"({home.get('unit_type') or home.get('subtype')}) has no such word (schema/enums.json unit_type words)")
    return Asked({k: words[w] for k, w in (("unit", "adjective"), ("local", "local_party")) if w in words})


def worded(template, home: dict, pid: str):
    """A template with the words of the party's home in place of its braces ({unit}委员会 → 州委员会), in both
    languages; a template with no braces is given back as it is."""
    asked = unit_words(home, pid)

    def fill(o, lang=None):
        if isinstance(o, dict) and set(o) >= {"zh", "en"} and all(isinstance(o[l], str) for l in ("zh", "en")):
            return {**o, **{l: fill(o[l], l) for l in ("zh", "en")}}
        if isinstance(o, dict):
            return {k: fill(v, lang) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return type(o)(fill(v, lang) for v in o)
        if isinstance(o, str) and lang and "{" in o:
            return o.format_map({k: asked[k][lang] for k in ("unit", "local") if "{" + k + "}" in o})
        return o
    return fill(template)


def _O(key, zh, en, size, term, chosen, meets, head=None):
    return {"key": key, "names": L(zh, en), "size": size, "term": term, "chosen": chosen, "meets": meets, "head": head}


C = L  # a phrase
ELECTED_BY_CONGRESS = C("由代表大会选举", "Elected by the congress")
FROM_BRANCHES = C("由各地支部按党员人数选派", "Sent by the branches in proportion to their members")
ZH_NUM = {2: "两", 3: "三", 4: "四", 5: "五", 6: "六"}
EVERY = lambda y: C(f"每{ZH_NUM[y]}年一次" if y > 1 else "每年一次", f"Every {y} years" if y > 1 else "Once a year")  # noqa: E731
# the organs that answer to the one before them, larger to smaller: each must be larger than the next one in the chain
CHAIN = ("congress", "committee", "politburo", "executive", "standing", "secretariat")

PARTY_ORGANS = {
    "leninist": [
        _O("congress", "全国代表大会", "National Congress", "congress", 5, C("由各省代表会议选举", "Elected by the provincial conferences"), EVERY(5)),
        _O("committee", "中央委员会", "Central Committee", "committee", 5, ELECTED_BY_CONGRESS, C("每年两次全体会议", "Two plenums a year"), "leader"),
        _O("politburo", "中央政治局", "Politburo", "politburo", 5, C("由中央委员会选举", "Elected by the Central Committee"), C("每月一次", "Monthly"), "leader"),
        _O("standing", "中央政治局常务委员会", "Politburo Standing Committee", "standing", 5, C("由中央委员会选举", "Elected by the Central Committee"), C("每周一次", "Weekly"), "leader"),
        _O("secretariat", "中央书记处", "Secretariat", "secretariat", 5, C("由政治局常委会提名，中央委员会通过", "Nominated by the Standing Committee, approved by the Central Committee"), C("每周一次", "Weekly"), "second"),
        _O("control", "中央纪律检查委员会", "Central Discipline Inspection Commission", "control", 5, ELECTED_BY_CONGRESS, C("常设", "Permanent"), "post:Secretary of the Discipline Inspection Commission"),
    ],
    "regime": [
        _O("congress", "全国代表大会", "National Congress", "congress", 5, FROM_BRANCHES, EVERY(5)),
        _O("committee", "中央委员会", "Central Committee", "committee", 5, C("由领袖提名，代表大会鼓掌通过", "Named by the leader and approved by acclamation"), C("每年一次", "Once a year"), "leader"),
        _O("executive", "常务委员会", "Standing Committee", "executive", 5, C("由领袖任命", "Appointed by the leader"), C("每周一次", "Weekly"), "leader"),
        _O("control", "纪律与安全委员会", "Discipline and Security Commission", "control", 5, C("由领袖任命", "Appointed by the leader"), C("常设", "Permanent"), "post:Head of Security"),
    ],
    "front": [
        _O("congress", "全国代表大会", "National Congress", "congress", 5, C("由成员党、团体和各地组织选派", "Sent by the member parties, bodies and local organisations"), EVERY(5)),
        _O("committee", "全国委员会", "National Committee", "council", 5, ELECTED_BY_CONGRESS, C("每年一次", "Once a year"), "leader"),
        _O("executive", "主席团", "Presidium", "executive", 5, C("由全国委员会推举", "Chosen by the National Committee"), C("每月一次", "Monthly"), "leader"),
    ],
    "socialist": [
        _O("congress", "党代会", "Party Conference", "congress", 2, FROM_BRANCHES, EVERY(2)),
        _O("committee", "全国执行委员会", "National Executive Committee", "council", 2, ELECTED_BY_CONGRESS, C("每月一次", "Monthly"), "post:Chair of the National Executive Committee"),
        _O("executive", "主席团", "Presidium", "executive", 2, C("由全国执行委员会选举", "Elected by the National Executive Committee"), C("每周一次", "Weekly"), "leader"),
        _O("tribunal", "仲裁委员会", "Arbitration Commission", "tribunal", 2, ELECTED_BY_CONGRESS, C("按需召开", "As needed")),
    ],
    "centre": [
        _O("congress", "全国代表大会", "National Congress", "congress", 2, FROM_BRANCHES, EVERY(2)),
        _O("committee", "全国委员会", "National Council", "council", 2, C("由代表大会选举，各地支部主席为当然委员", "Elected by the congress, with the branch chairs ex officio"), C("每季度一次", "Quarterly"), "leader"),
        _O("executive", "执行委员会", "Executive Board", "executive", 2, ELECTED_BY_CONGRESS, C("每周一次", "Weekly"), "leader"),
        _O("tribunal", "仲裁委员会", "Arbitration Board", "tribunal", 4, ELECTED_BY_CONGRESS, C("按需召开", "As needed")),
    ],
    "community": [
        _O("congress", "全体代表大会", "General Assembly", "delegates_small", 2, FROM_BRANCHES, EVERY(2)),
        _O("committee", "中央委员会", "Central Council", "council", 2, ELECTED_BY_CONGRESS, C("每季度一次", "Quarterly"), "leader"),
        _O("executive", "执行局", "Executive Bureau", "executive", 2, C("由中央委员会选举", "Elected by the Central Council"), C("每两周一次", "Fortnightly"), "leader"),
    ],
    "grassroots": [
        _O("congress", "党员大会", "Members' Assembly", "all", 1, C("全体党员均可出席和表决", "Open to every member, each with a vote"), EVERY(1), "post:Chair of the Members' Assembly"),
        _O("committee", "协调委员会", "Coordinating Council", "council", 1, C("由各地小组轮流派员", "Members sent by the local groups in rotation"), C("每月一次", "Monthly"), "second"),
        _O("executive", "联合主席团", "Co-Chairs' Board", "small", 2, C("由党员大会选举，男女各半", "Elected by the Members' Assembly, half women"), C("每周一次", "Weekly"), "leader"),
        _O("tribunal", "调解委员会", "Mediation Panel", "tribunal", 2, C("由党员大会抽签产生", "Drawn by lot at the Members' Assembly"), C("按需召开", "As needed")),
    ],
    # a party of a convention and a committee, in a first-level unit: the unit's own words stand where the braces are
    # (unit_words: its kind's `adjective` and `local_party`, schema/enums.json unit_type), M315
    "convention": [
        _O("congress", "全国代表大会", "National Convention", "congress", 4, C("由各{local}的初选选出", "Chosen in the {local}' primaries"), EVERY(4)),
        _O("committee", "{unit}委员会", "{unit} Committee", "council", 4, C("由各{local}选举", "Elected by the {local}"), C("每季度一次", "Quarterly"), "leader"),
        _O("executive", "执行委员会", "Executive Committee", "executive", 2, C("由{unit}委员会选举", "Elected by the {unit} Committee"), C("每月一次", "Monthly"), "leader"),
    ],
    "religious": [
        _O("congress", "信众大会", "Assembly of the Faithful", "congress", 4, FROM_BRANCHES, EVERY(4)),
        _O("committee", "协商会议", "Consultative Council", "council", 4, C("由信众大会选举，须经宗教顾问团认可", "Elected by the assembly and confirmed by the religious advisers"), C("每月一次", "Monthly"), "leader"),
        _O("advisers", "宗教顾问团", "Board of Religious Advisers", "small", 0, C("由宗教学者推举，终身任职", "Chosen by the religious scholars, for life"), C("按需召开", "As needed"), "post:Elder of Discipline"),
    ],
    "monarchist": [
        _O("congress", "全体大会", "General Assembly", "delegates_small", 3, FROM_BRANCHES, EVERY(3)),
        _O("patrons", "赞助人会议", "Council of Patrons", "small", 0, C("由主席邀请贵族、退役将领和大捐赠人", "Invited by the chair from nobles, retired generals and major donors"), C("每年一次", "Once a year")),
        _O("executive", "理事会", "Board", "executive", 3, C("由全体大会选举", "Elected by the General Assembly"), C("每月一次", "Monthly"), "leader"),
    ],
    "traditional": [
        _O("congress", "部族大会", "Assembly of the Clans", "delegates_small", 4, C("各氏族和村社按习惯推举", "Put forward by each clan and village by custom"), EVERY(4)),
        _O("elders", "长老会", "Council of Elders", "elders", 0, C("各氏族长老当然成员", "Each clan's elders sit by right"), C("每季度一次", "Quarterly"), "post:Convenor of the Council of Elders"),
        _O("executive", "执行委员会", "Executive Committee", "executive", 4, C("由部族大会选举", "Elected by the Assembly of the Clans"), C("每月一次", "Monthly"), "leader"),
    ],
    "armed": [
        _O("command", "最高指挥委员会", "Supreme Command Council", "small", 0, C("由创始人和各部队指挥官组成", "The founders and the commanders of its units"), C("不定期秘密召开", "In secret, at no fixed time"), "leader"),
        _O("politics", "政治委员会", "Political Council", "small", 0, C("由最高指挥委员会任命", "Appointed by the Supreme Command Council"), C("每月一次", "Monthly"), "post:Political Commissar"),
    ],
}
# the posts that stand for an organ's size (the standing committee is its members, the secretariat its secretaries)
COUNTED = {"standing": "Member of the Politburo Standing Committee", "secretariat": "Secretary of the Secretariat"}

_D = lambda zh, en, title_zh, title_en, post=None: {"names": L(zh, en), "title": L(title_zh, title_en), "post": post}  # noqa: E731
HEAD = ("部长", "Head")
PARTY_DEPARTMENTS = {
    "leninist": [_D("中央办公厅", "General Office", "主任", "Director", "Director of the General Office"),
                 _D("中央组织部", "Organisation Department", *HEAD, "Head of the Organisation Department"),
                 _D("中央宣传部", "Propaganda Department", *HEAD, "Head of the Propaganda Department"),
                 _D("中央统一战线工作部", "United Front Work Department", *HEAD, "Head of the United Front Work Department"),
                 _D("中央对外联络部", "International Department", *HEAD, "Head of the International Department"),
                 _D("中央政策研究室", "Policy Research Office", "主任", "Director"),
                 _D("中央财经委员会办公室", "Office of the Finance and Economy Commission", "主任", "Director"),
                 _D("中央党校", "Central Party School", "校长", "President", "President of the Party School"),
                 _D("中央政法委员会", "Political and Legal Affairs Commission", "书记", "Secretary"),
                 _D("中央档案馆", "Central Archives", "馆长", "Director")],
    "regime": [_D("办公厅", "General Office", "主任", "Director"),
               _D("组织部", "Organisation Department", *HEAD, "Head of Organisation"),
               _D("宣传部", "Propaganda Department", *HEAD, "Head of Propaganda"),
               _D("安全部", "Security Department", *HEAD, "Head of Security"),
               _D("民兵总部", "Militia Command", "总指挥", "Commander", "Commander of the Militia"),
               _D("经济事务部", "Economic Affairs Department", *HEAD),
               _D("对外联络部", "External Liaison Department", *HEAD)],
    "front": [_D("办公厅", "General Office", "主任", "Director", "Director of the General Office"),
              _D("组织部", "Organisation Department", *HEAD), _D("宣传部", "Publicity Department", *HEAD),
              _D("成员党联络部", "Member Parties Liaison Department", *HEAD), _D("社会团体部", "Mass Organisations Department", *HEAD)],
    "socialist": [_D("总书记办公室", "General Secretary's Office", "主任", "Director"),
                  _D("党务部", "Party Organisation Department", "主任", "Director"),
                  _D("政策部", "Policy Department", "主任", "Director", "Chair of the Policy Committee"),
                  _D("竞选部", "Campaigns Department", "主任", "Director"),
                  _D("传播部", "Communications Department", "主任", "Director"),
                  _D("财务部", "Finance Department", "主任", "Director", "Treasurer"),
                  _D("国际部", "International Department", "主任", "Director"),
                  _D("工会联络部", "Trade Union Liaison Department", "主任", "Director"),
                  _D("妇女工作部", "Women's Department", "主任", "Director"),
                  _D("法律部", "Legal Department", "主任", "Director")],
    "centre": [_D("秘书处", "Secretariat", "主任", "Director"),
               _D("党务部", "Party Organisation Department", "主任", "Director"),
               _D("政策部", "Policy Department", "主任", "Director"),
               _D("竞选部", "Campaigns Department", "主任", "Director", "Campaign Director"),
               _D("传播部", "Communications Department", "主任", "Director"),
               _D("财务部", "Finance Department", "主任", "Director", "Treasurer"),
               _D("国际部", "International Department", "主任", "Director"),
               _D("地方事务部", "Local Government Department", "主任", "Director"),
               _D("法律部", "Legal Department", "主任", "Director"),
               _D("数字部", "Digital Department", "主任", "Director")],
    "community": [_D("秘书处", "Secretariat", "主任", "Director"),
                  _D("政策部", "Policy Department", "主任", "Director"),
                  _D("宣传部", "Publicity Department", "主任", "Director"),
                  _D("地方支部联络部", "Branch Liaison Department", "主任", "Director", "Liaison Officer for the Branches"),
                  _D("财务部", "Finance Department", "主任", "Director", "Treasurer"),
                  _D("社区工作部", "Community Work Department", "主任", "Director")],
    "grassroots": [_D("联邦办公室", "Federal Office", "协调人", "Coordinator"),
                   _D("政策工作组", "Policy Working Groups", "召集人", "Convenor", "Convenor of the Policy Committee"),
                   _D("地方组织网络", "Local Groups Network", "协调人", "Coordinator", "Coordinator of the Local Groups"),
                   _D("传播组", "Communications Team", "协调人", "Coordinator"),
                   _D("财务组", "Finance Team", "司库", "Treasurer", "Treasurer"),
                   _D("行动组", "Campaigns and Actions Team", "协调人", "Coordinator")],
    "convention": [_D("竞选委员会", "Campaign Committee", "主任", "Director"),
           _D("筹款委员会", "Finance Committee", "主任", "Chair", "Treasurer"),
           _D("通讯办公室", "Communications Office", "主任", "Director"),
           _D("法律顾问办公室", "Office of the General Counsel", "法律顾问", "General Counsel", "General Counsel"),
           _D("选民登记部", "Voter Registration", "主任", "Director"),
           _D("数据与技术部", "Data and Technology", "主任", "Director")],
    "religious": [_D("总务处", "Stewardship Office", "总管事", "Steward", "Steward"),
                  _D("宣教处", "Mission Office", "主管", "Head", "Head of Mission"),
                  _D("宗教教育处", "Religious Education Office", "主管", "Head"),
                  _D("慈善与救济处", "Charity and Relief Office", "主管", "Head"),
                  _D("对外联络处", "Liaison Office", "联络人", "Liaison Officer", "Liaison Officer"),
                  _D("财务处", "Treasury", "司库", "Treasurer", "Treasurer")],
    "monarchist": [_D("秘书处", "Secretariat", "秘书长", "Secretary-General", "Secretary-General"),
                   _D("礼仪处", "Office of Ceremonies", "礼仪长", "Master of Ceremonies", "Master of Ceremonies"),
                   _D("王室联络处", "Royal Liaison Office", "联络官", "Liaison Officer", "Royal Liaison Officer"),
                   _D("宣传处", "Publicity Office", "发言人", "Spokesperson", "Spokesperson"),
                   _D("财务处", "Treasury", "司库", "Treasurer", "Treasurer")],
    "traditional": [_D("典礼司", "Office of Rites", "司仪", "Master of Rites", "Master of Rites"),
                    _D("氏族联络处", "Clan Liaison Office", "联络人", "Liaison Officer"),
                    _D("发言人办公室", "Spokesperson's Office", "发言人", "Spokesperson", "Spokesperson"),
                    _D("财务处", "Treasury", "司库", "Treasurer", "Treasurer"),
                    _D("青年与传承处", "Youth and Heritage Office", "主管", "Head")],
    "armed": [_D("军事部", "Military Department", "指挥官", "Commander", "Military Commander"),
              _D("政治部", "Political Department", "政治委员", "Political Commissar", "Political Commissar"),
              _D("情报部", "Intelligence Department", "主管", "Head", "Head of Intelligence"),
              _D("后勤部", "Logistics Department", "主管", "Head", "Head of Logistics"),
              _D("财务部", "Finance Department", "主管", "Head", "Head of Finance"),
              _D("宣传部", "Information Department", "发言人", "Spokesperson", "Spokesperson")],
}


def department_count(members: int, n: int) -> int:
    """How many of its type's departments a party has: a small party the first few, a large one all of them."""
    want = 3 if members < 5_000 else 4 if members < 15_000 else 6 if members < 60_000 else 8
    return min(n, want)


def structure(entities: dict, people, parties: dict, langs_of) -> None:
    """Every party's organs and departments (M195)."""
    for pid, p in parties.items():
        e = entities[pid]
        members = int(p.get("members") or 0)
        home = e["state"]
        langs = langs_of(entities, home)
        core = e.get("leadership", {}).get("core", [])
        by_post = {}
        for post in core:
            by_post.setdefault(post["title"]["en"], []).append(post)
        count = {k: len(by_post.get(v, [])) + 1 for k, v in COUNTED.items()}  # the leader or the second sits in it too
        taken: set[int] = set()  # posts a department or organ head takes, by index in core

        def holder(post_en: str):
            for i, post in enumerate(core):
                if post["title"]["en"] == post_en and i not in taken:
                    taken.add(i)
                    return post
            return None

        organs = []
        for o in p.get("organs") or worded(PARTY_ORGANS[p["party_type"]], entities[home], pid):
            size = o["size"]
            n = (count[size] if size in count else SIZE[size](members)) if isinstance(size, str) else int(size)
            head = None
            if (h := o.get("head")) == "leader":
                head = {"title": e["leader"]["title"], "name": p["leader"]["name"]}
            elif h == "second" and e.get("second"):
                head = e["second"]
            elif isinstance(h, str) and h.startswith("post:") and (post := holder(h[5:])):
                head = post
            elif isinstance(h, dict):  # written in politics.yaml: {title, name?}
                head = {"title": h["title"], "name": h.get("name") or people.draw(f"party:{pid}:organ:{o['key']}", langs, None, home)}
            organs.append({"key": o["key"], "names": o["names"], "size": n, **({"term": o["term"]} if o.get("term") else {}),
                           **({"chosen": o["chosen"]} if o.get("chosen") else {}), **({"meets": o["meets"]} if o.get("meets") else {}),
                           **({"notes": o["notes"]} if o.get("notes") else {}),
                           **({"head": head} if head else {})})
        chain = [o for o in organs if o["key"] in CHAIN]
        for big, small in zip(reversed(chain[:-1]), reversed(chain[1:])):
            if big["size"] <= small["size"] and big["key"] != "congress" or big["size"] < small["size"]:
                big["size"] = _odd(small["size"] * 2 + 1) if big["key"] != "congress" else small["size"] * 3
        template = PARTY_DEPARTMENTS[p["party_type"]]
        defs = p.get("departments") or template[:department_count(members, len(template))]
        departments = []
        for i, d in enumerate(defs):
            post = holder(d["post"]) if d.get("post") else None
            name = post["name"] if post else d.get("name") or people.draw(f"party:{pid}:dept:{d['names']['en']}", langs, None, home)
            departments.append({"names": d["names"], "head": {"title": d["title"], "name": name},
                                **({"notes": d["notes"]} if d.get("notes") else {})})
        e["organs"] = organs
        e["departments"] = departments
        if "leadership" in e:
            e["leadership"]["core"] = [post for i, post in enumerate(core) if i not in taken]


GOVERNING = ("lead", "majority", "coalition")


def _dhondt(seats: dict[str, int], n: int) -> list[str]:
    out = {p: 0 for p in seats}
    picks = []
    for _ in range(n):
        p = max(seats, key=lambda k: (seats[k] / (1 + out[k]), seats[k]))
        out[p] += 1
        picks.append(p)
    return picks


def nation_parties(world, entities: dict, parties: dict) -> None:
    """Which party holds each post of a nation's government (M195): the head of government from the leading party,
    the deputy from its first partner, the ministries shared out among the governing parties by their seats (D'Hondt,
    in the order the cabinet lists them, the leading party first); an allied party of a front (allied) takes one of
    the last ministries. A nation's executive may say partisan: false (a junta, a royal or clerical government), and a
    ministry nonpartisan: true; those posts stay without a party. The head's or the deputy's seat is held for the
    party the state's record writes on it (schema GovernmentSeatWritten `party`), where it writes one: that is a fact
    of the seat, taken before any rule and whatever parties govern (a government that is not of parties may still
    say which party one seat is held for: that is meant); the rule above is only what the build draws
    where the record is silent (seat_party_errors holds every seat's party, written or drawn, to the state)."""
    for nid, d in world.divisions.items():
        n = d.get("nation")
        ex = (entities.get(nid, {}).get("government") or {}).get("executive")
        if not n or not ex:
            continue
        written = n.get("executive", {})
        for k in ("head", "deputy"):
            if ex.get(k) and (written.get(k) or {}).get("party"):
                ex[k]["party"] = written[k]["party"]
        if "ministers" not in ex or written.get("partisan") is False:
            continue
        groups = {g["party"]: g["seats"] for g in n.get("legislature", {}).get("groups", []) if g.get("party")}
        gov = sorted((pid for pid, p in parties.items() if entities[pid]["state"] == nid and entities[pid]["standing"] in GOVERNING),
                     key=lambda pid: (entities[pid]["standing"] != "lead", -groups.get(pid, 0)))
        if not gov:
            continue
        allied = [pid for pid in parties if entities[pid]["state"] == nid and entities[pid]["standing"] == "allied"]
        for k, drawn in (("head", gov[0]), ("deputy", gov[1] if len(gov) > 1 else gov[0])):
            if ex.get(k) and "party" not in ex[k]:
                ex[k]["party"] = drawn
        specs = n.get("executive", {}).get("ministries", [])
        free = [i for i, m in enumerate(ex["ministers"]) if not (i < len(specs) and isinstance(specs[i], dict) and specs[i].get("nonpartisan"))]
        tail = free[-len(allied):] if allied and len(free) >= 8 else []
        for i, p in zip(tail, allied):
            ex["ministers"][i]["party"] = p
        rest = [i for i in free if i not in tail]
        for i, p in zip(rest, _dhondt({p: max(groups.get(p, 0), 1) for p in gov}, len(rest))):
            ex["ministers"][i]["party"] = p


def seat_party_errors(world, entities: dict) -> list[str]:
    """M317: the party a seat of a state's government is held for (its head's, its deputy's, a minister's) is a
    party card of that state. The build draws such parties from the state's own (nation_parties), and since M317 a
    state's record may write the head's or the deputy's itself (GovernmentSeatWritten `party`): one written for a
    party of another state, or for an id that is no party, would colour the seat for a party that does not sit
    there. Read on the built cards: by then the record's own executive block has been turned into `government`."""
    out = []
    for nid in world.divisions:
        ex = ((entities.get(nid) or {}).get("government") or {}).get("executive") or {}
        seats = [(k, ex[k]) for k in ("head", "deputy") if isinstance(ex.get(k), dict)]
        seats += [(f"ministers[{i}]", m) for i, m in enumerate(ex.get("ministers") or [])]
        for where, seat in seats:
            pid = seat.get("party")
            party = entities.get(pid) or {}
            if pid is not None and (party.get("kind") != "party" or party.get("state") != nid):
                out.append(f"{nid}: government.executive.{where} is held for {pid}, which is not a party of this state "
                           f"(a party the record writes on its head's or deputy's seat, `nation.executive.<seat>.party`, is one of the state's own)")
    return out


def _minister_title(ministry: dict) -> dict:
    zh = ministry["zh"]
    for end, t_zh, t_en in (("部", "部长", "Minister"), ("厅", "厅长", "Director"), ("局", "局长", "Director"), ("署", "署长", "Director"),
                            ("委员会", "主任", "Chair"), ("院", "院长", "President"), ("办公室", "主任", "Director")):
        if zh.endswith(end):
            return L(t_zh, t_en)
    return L("负责人", "Head")


LEVEL = {"country": 0, "dependency": 1, "province": 1, "locality": 2, "district": 3}


def offices_held(entities: dict, parties: dict) -> None:
    """The posts each party's people hold in governments, parliaments and councils (M195), gathered from the
    officeholders that carry a party: heads of government and their deputies, ministers, speakers, governors and
    mayors. Highest level first; within a place, the head first."""
    held: dict[str, list[dict]] = {pid: [] for pid in parties}

    def add(at: str, body: dict | None, title: dict, o: dict, rank: int) -> None:
        if (p := o.get("party")) in held and o.get("name"):
            held[p].append({"at": at, **({"body": body} if body else {}), "title": title, "name": o["name"], "_rank": rank})

    for eid, e in entities.items():
        if e.get("kind") != "division":
            continue
        ex = (e.get("government") or {}).get("executive") or {}
        if ex.get("names"):
            for rank, k in enumerate(("head", "deputy")):
                if o := ex.get(k):
                    add(eid, ex["names"], o["title"], o, rank)
            for m in ex.get("ministers", []):
                add(eid, m["ministry"], _minister_title(m["ministry"]), m, 5)
        if L_ := e.get("legislature"):
            for rank, k in ((0, "head"), (1, "deputy"), (3, "speaker")):
                if o := L_.get(k):
                    add(eid, None if k != "speaker" else L_["names"], o["title"], o, rank)
            for o in L_.get("deputy_speakers", []):
                add(eid, L_["names"], o["title"], o, 4)
            for m in L_.get("ministers", []):
                add(eid, m["ministry"], _minister_title(m["ministry"]), m, 5)
            if (u := L_.get("upper")) and (o := u.get("speaker")):
                add(eid, u["names"], o["title"], o, 3)
        if c := e.get("council"):
            for rank, k in ((0, "head"), (1, "deputy"), (3, "speaker")):
                if (o := c.get(k)) and o.get("title"):
                    add(eid, None if k != "speaker" else c["names"], o["title"], o, rank)
    for pid, posts in held.items():
        posts.sort(key=lambda x: (LEVEL.get(entities[x["at"]].get("subtype"), 4), entities[x["at"]].get("codes", {}).get("admin", x["at"]), x["_rank"]))
        for x in posts:
            del x["_rank"]
        if posts:
            entities[pid]["offices_held"] = posts


STATUSES = schema.values("intl_status")


def internationals(world, entities: dict, parties: dict) -> None:
    """A party international's members (M196), as world/registry/internationals.yaml lists them (membership: [{id,
    status, since?}]): parties and organisations, full members first; each member's card names its international."""
    for iid, intl in world.internationals.items():
        e = entities[iid]
        members = [dict(m) for m in intl.get("membership", [])]
        e.pop("membership", None)
        for m in members:
            entities[m["id"]]["international"] = {"id": iid, "status": m["status"], **({"since": m["since"]} if "since" in m else {})}
        members.sort(key=lambda m: (STATUSES.index(m["status"]), entities[m["id"]]["kind"] != "party", entities[m["id"]]["names"]["en"]))
        e["member_parties"] = members
        for k in ("head",):
            if k in intl:
                e[k] = intl[k]
        homes = {entities[m["id"]]["state" if entities[m["id"]]["kind"] == "party" else "based"] for m in members if m["status"] in ("member", "observer", "associate")}
        boxes = [entities[h]["bbox"] for h in homes if h and entities.get(h, {}).get("bbox")]
        if boxes:
            box = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
            e["bbox"], e["center"] = box, [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]


def organizations(model: dict, entities: dict, people, langs_of) -> None:
    """An organisation's structure (M197): its organs, its officers below the head, its units (member unions,
    subsidiaries, dioceses, titles, programmes, brigades) and the figures its kind has (members, employees,
    circulation …), as politics.yaml gives them; officers without a name are drawn."""
    for o in model.get("organizations", []) or []:
        oid, e = o["id"], entities[o["id"]]
        langs = langs_of(entities, o["based"])
        for k in ("units", "profile", "founded"):
            if k in o:
                e[k] = o[k]
        if "organs" in o:
            e["organs"] = [{k: v for k, v in g.items() if k != "head"} | (
                {"head": {"title": g["head"]["title"], "name": g["head"].get("name") or people.draw(f"org:{oid}:organ:{i}", langs, None, o["based"])}}
                if g.get("head") else {}) for i, g in enumerate(o["organs"])]
        if "officers" in o:
            e["officers"] = [{"title": x["title"], "name": x.get("name") or (HIDDEN if x.get("hidden") else people.draw(f"org:{oid}:officer:{i}", langs, None, o["based"]))}
                             for i, x in enumerate(o["officers"])]


HIDDEN = L("身份不详", "Identity unknown")
