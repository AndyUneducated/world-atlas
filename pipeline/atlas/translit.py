"""Chinese spellings of names in the regular-spelled languages of the world (M253): Ranovan (art-x-ranova) for now.

A Ranovan name is read syllable by syllable, as the atlas has always written it (拉科托 Rakoto, 兰德里亚 Randria,
拉钦巴 Ratsimba): an onset (b d f g h j k l m n p r s t v z, ts) and a vowel (a e i o, y read i) make one syllable; ai and
ao make one (奈 nai, 劳 lao); a nasal before a stop or ts closes the syllable before it (兰 ran + 德拉 dra, 钦 tsim + 巴
ba, 宁 nin + 措阿 tsoa); dr and tr give 德 and 特 before the r syllable; a word-initial he is 埃 (Hery 埃里); a woman's
name ending in na ends in 娜. `syllabic(name, sex)` gives the spelling (`SPELLERS[language]`); names written before M253 that read otherwise
keep their spelling (world/names/pools/ranova.yaml may give an entry's zh by hand, and verify only checks new names).
"""
from __future__ import annotations

import re

V = {"a": "阿", "e": "埃", "i": "伊", "o": "奥"}
CV = {  # onset + vowel
    "b": "巴贝比博", "d": "达德迪多", "f": "法费菲福", "g": "加格吉戈", "h": "哈赫希霍", "j": "贾杰吉乔", "k": "卡凯基科",
    "l": "拉莱利洛", "m": "马梅米莫", "n": "纳内尼诺", "p": "帕佩皮波", "r": "拉雷里罗", "s": "萨塞西索", "t": "塔泰蒂托",
    "v": "瓦韦维沃", "z": "扎泽齐佐", "ts": "察采齐措",
}
CVN = {  # onset + vowel + a closing nasal
    "": "安恩因翁", "b": "班本宾蓬", "d": "丹登丁东", "f": "凡芬芬丰", "g": "甘根金贡", "h": "汉亨欣洪", "j": "詹真金琼",
    "k": "坎肯金孔", "l": "兰伦林隆", "m": "曼门明蒙", "n": "南嫩宁农", "p": "潘彭平蓬", "r": "兰伦林龙", "s": "桑森辛松",
    "t": "坦滕廷通", "v": "万文文翁", "z": "赞曾津宗", "ts": "灿岑钦宗",
}
AI = {"": "艾", "b": "拜", "d": "代", "f": "法伊", "h": "海", "k": "凯", "l": "莱", "m": "迈", "n": "奈", "r": "赖", "s": "赛",
      "t": "泰", "v": "瓦伊", "z": "扎伊", "j": "贾伊", "ts": "柴"}
AO = {"": "奥", "b": "包", "d": "道", "f": "法奥", "h": "豪", "j": "乔", "k": "考", "l": "劳", "m": "毛", "n": "瑙", "r": "劳",
      "s": "绍", "t": "陶", "v": "沃", "z": "藻", "ts": "曹"}
VOW = "aeio"
ONSETS = ("ts", "b", "d", "f", "g", "h", "j", "k", "l", "m", "n", "p", "r", "s", "t", "v", "z")
BARE = {"b": "布", "d": "德", "f": "夫", "g": "格", "h": "赫", "j": "热", "k": "克", "l": "尔", "p": "普", "r": "尔", "s": "斯",
        "t": "特", "v": "夫", "z": "兹", "ts": "茨", "m": "姆", "n": "恩"}
AFTER_I = {"a": "亚", "o": "奥", "e": "耶"}  # a bare vowel after an i syllable (Randria 兰德里亚, Miora 米奥拉)


def _units(w: str) -> list[str]:
    out, i = [], 0
    while i < len(w):
        if w.startswith("ts", i):
            out.append("ts"); i += 2
        else:
            out.append(w[i]); i += 1
    return out


def _syllables(w: str) -> list[tuple[str, str, bool]]:
    """(onset, nucleus: a vowel, ai or ao, or '' for a consonant with no vowel; closed by a nasal) per syllable."""
    u = [c for c in _units(w.lower().replace("y", "i")) if c in VOW or c in ONSETS]
    out, i = [], 0
    vow = lambda k: k < len(u) and u[k] in VOW
    while i < len(u):
        on = ""
        if u[i] not in VOW:
            if not vow(i + 1):
                if u[i] in "mn" and out and out[-1][1] and not out[-1][2]:
                    out[-1] = (out[-1][0], out[-1][1], True)  # a nasal closing the syllable before
                else:
                    out.append((u[i], "", False))
                i += 1
                continue
            on, i = u[i], i + 1
        v, i = u[i], i + 1
        if v == "a" and i < len(u) and u[i] in "io" and not vow(i + 1):
            v, i = v + u[i], i + 1
        out.append((on, v, False))
    return out


def _cv(on: str, v: str) -> str:
    if v in ("ai", "ao"):
        return (AI if v == "ai" else AO).get(on) or _cv(on, "a") + V["i" if v == "ai" else "o"]
    return CV[on]["aeio".index(v)] if on else V[v]


def syllabic(name: str, sex: str = "u") -> str:
    """The Chinese spelling of a word of a language read syllable by syllable (a given name or a family name)."""
    syl, out = _syllables(name), []
    for k, (on, v, closed) in enumerate(syl):
        nxt = syl[k + 1] if k + 1 < len(syl) else None
        prev = syl[k - 1] if k else None
        if not v:
            out.append("德" if on == "d" and nxt and nxt[0] == "r" else "特" if on == "t" and nxt and nxt[0] == "r" else BARE[on])
        elif not on and prev and prev[1] in ("i",) and not prev[2] and v in AFTER_I and not closed:
            out.append(AFTER_I[v])
        elif on == "h" and v == "e" and k == 0 and not closed:
            out.append("埃")
        elif closed and v in VOW:
            out.append(CVN[on]["aeio".index(v)])
        elif closed:
            out.append(_cv(on, v) + "因")
        else:
            out.append(_cv(on, v))
    s = "".join(out)
    if sex == "f" and s.endswith("纳"):
        s = s[:-1] + "娜"
    return s


# The rules that spell a language's words in Chinese, by name (M315). Which language is spelled by which is said in
# the language's own row (world/names/languages.yaml zh_spelling), so no module has to say which language it
# means; a pool entry of such a language has the spelling its rule gives.
SPELLERS = {"syllabic": syllabic}


if __name__ == "__main__":  # python pipeline/atlas/translit.py <rule> Rakotondrabe Voahangy:f
    import sys
    for a in sys.argv[2:]:
        n, _, sx = a.partition(":")
        print(n, SPELLERS[sys.argv[1]](n, sx or "u"))
