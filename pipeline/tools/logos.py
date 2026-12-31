"""Company logos (M309): a mark, a wordmark or both for every company, as world/registry/logos/*.yaml describe them.

    .venv/bin/python pipeline/tools/logos.py fonts              # which fonts are needed and whether they are there
    .venv/bin/python pipeline/tools/logos.py check              # what is wrong with the descriptions
    .venv/bin/python pipeline/tools/logos.py make [org_… …]     # write public/logos/<id>.svg and <id>-mark.svg; with no ids, also
                                                                 # remove files no longer described; refuses while check finds problems
    .venv/bin/python pipeline/tools/logos.py sheet out.html [org_… …]   # a page of them all, to look at

A logo is drawn here, not by the build: the wordmarks are set in open fonts kept outside the repository
($ATLAS_FONTS, default ~/.atlas-fonts; the list and where each comes from is FONTS below) and turned into outlines, so
the files show the same on every device and the site loads no font for them. The build puts `logo` and `logo_mark` on
a company's card when its two files are there. How it is drawn is atlas/logodraw.py; `make` writes each logo's recipe
with it (world/registry/pictures/logos.yaml, atlas/pictures.py, M316), so run it after any change to a description, a
company's colour or the drawing code.

A description (all but `text` optional):
    org_xxxxxx:
      layout: H | V | W | M      # mark left of the wordmark, mark above it, wordmark only, mark only
      text: "Lichtveld"          # the wordmark, as it is written on the logo (not needed for M)
      sub: "Semiconductor"       # a small second line
      font: jost                 # a key of FONTS
      weight: 600                # 100–900 where the font has weights
      italic: true               # where the font has an italic
      case: upper | lower        # else as written
      track: 2                   # letter-spacing, in units of a 100-unit-high wordmark line
      mark: grid                 # a mark of pipeline/atlas/logokit.py, or
      mono: "AO"                 # letters set as a monogram (mshape: circle | ring | square | diamond | none), or
      svg: "<path …/>"           # a mark of its own, drawn in a 48 by 48 box
      a: "#0B3C5D"               # the mark's colour (default: the company's colour)
      b: "#F2B705"               # the mark's second colour
      ink: "#1b1f24"             # the wordmark's colour
      device: underline | wave | overline | bar   # a line with a wordmark that stands alone
"""
from __future__ import annotations

import html
import re
import sys
from collections import Counter
from pathlib import Path

from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import logokit, pictures  # noqa: E402
from atlas.logodraw import FONT_DIR, FONTS, draw, face, normal  # noqa: E402

SPECS = ROOT / "world" / "registry" / "logos"  # *.yaml, each with a `logos:` map; a company is described once
OUT = ROOT / "public" / "logos"
SRC = "https://raw.githubusercontent.com/google/fonts/main/"
KEYS = ("layout", "text", "sub", "font", "weight", "italic", "case", "track", "mark", "mono", "mshape", "svg", "a", "b", "ink", "device")
LAYOUTS = ("H", "V", "W", "M")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
SVG_OK = re.compile(r"<(/?)(path|rect|circle|ellipse|g|polygon|polyline|line)\b([^<>]*)>")
ATTR_OK = re.compile(r'\s+(d|x|y|x1|y1|x2|y2|cx|cy|r|rx|ry|width|height|points|fill|stroke|stroke-width|stroke-linecap|stroke-linejoin|opacity|fill-opacity|fill-rule|transform)="[^"<>]*"')
MAX_PER_MARK = 5


def companies() -> tuple[dict[str, dict], dict[str, str | None]]:
    """Every company's record (for its name, in messages) and its colour, the latter from the one reader of it
    (pictures.company_colours), which the check of the recipes reads too."""
    from atlas.world import World
    w = World(ROOT / "world")
    return ({o["id"]: o for o in w.politics.get("organizations", []) or [] if o.get("org_type") == "company"}, pictures.company_colours(w))


def problems(specs: dict, comps: dict, colours: dict) -> list[str]:
    out = [f"{i} {comps[i]['names']['zh']}: no logo described" for i in comps if i not in specs]
    out += [f"{i}: not a company" for i in specs if i not in comps]
    used: Counter = Counter()
    pairs: dict[tuple, str] = {}
    for oid, raw in specs.items():
        if oid not in comps:
            continue
        say = lambda m: out.append(f"{oid} {comps[oid]['names']['zh']}: {m}")
        if not isinstance(raw, dict):
            say("a description is a mapping")
            continue
        if bad := [k for k in raw if k not in KEYS]:
            say(f"unknown keys {', '.join(bad)}")
        if wrong := [k for k in ("text", "sub", "font", "mark", "mono", "svg", "a", "b", "ink", "device", "mshape", "case", "layout") if k in raw and not isinstance(raw[k], str)]:
            say(f"{', '.join(wrong)}: text in quotes (a colour as \"#RRGGBB\": unquoted, YAML reads # as a comment)")
            continue
        if not isinstance(raw.get("weight", 400), int) or not isinstance(raw.get("track", 0), (int, float)) or not isinstance(raw.get("italic", False), bool):
            say("weight is a whole number, track a number, italic true or false")
            continue
        s = normal(raw, colours[oid])
        if s["layout"] not in LAYOUTS:
            say(f"layout is one of {', '.join(LAYOUTS)}")
        if s["font"] not in FONTS:
            say(f"font is one of {', '.join(FONTS)}")
            continue
        if s["italic"] and not FONTS[s["font"]][1]:
            say(f"{s['font']} has no italic (playfair, cormorant and baskerville have)")
        if s["layout"] != "M" and not str(s["text"]).strip():
            say("needs its wordmark (text)")
        marks = [k for k in ("mark", "mono", "svg") if s[k]]
        if len(marks) > 1:
            say("one of mark, mono and svg")
        if s["layout"] in ("H", "V", "M") and not marks:
            say("this layout needs a mark, a monogram or an svg of its own")
        if s["mark"] and s["mark"] not in logokit.M:
            say(f"no mark {s['mark']!r} in pipeline/atlas/logokit.py")
        if s["svg"]:
            rest = SVG_OK.sub("", s["svg"]).strip()
            attrs = [ATTR_OK.sub("", m.group(3)).strip(" /") for m in SVG_OK.finditer(s["svg"])]
            if rest or any(attrs):
                say(f"svg may hold only plain shapes and their plain attributes (found {(rest or next(a for a in attrs if a))[:50]!r})")
            elif "url(" in s["svg"] or "&" in s["svg"]:
                say("svg: no url(…) and no entities; colours as #RRGGBB or none")
            else:
                try:
                    ElementTree.fromstring(f"<svg>{s['svg']}</svg>")
                except ElementTree.ParseError as e:
                    say(f"svg is not well formed: {e}")
        for k in ("a", "b", "ink"):
            if not HEX.match(str(s[k])):
                say(f"{k} is #RRGGBB")
        if s["mshape"] not in ("circle", "ring", "square", "diamond", "none"):
            say("mshape is circle, ring, square, diamond or none")
        if s["device"] not in ("", "underline", "wave", "overline", "bar"):
            say("device is underline, wave, overline or bar")
        if s["mono"] and not 1 <= len(str(s["mono"])) <= 4:
            say("a monogram has one to four letters")
        if s["mark"] and s["layout"] != "W":
            used[s["mark"]] += 1
            if pairs.setdefault((s["mark"], s["a"].lower()), oid) != oid:
                say(f"the same mark in the same colour as {pairs[(s['mark'], s['a'].lower())]}")
        try:
            glyphs, cmap, _, _ = face(s["font"], int(s["weight"]), bool(s["italic"]))
            if missing := sorted({c for c in str(s["text"]) + str(s["mono"]) if ord(c) not in cmap and not c.isspace()}):
                say(f"{s['font']} has no glyph for {''.join(missing)}")
        except FileNotFoundError as e:
            say(f"font file missing: {e.filename} (logos.py fonts)")
    out += [f"mark {m!r} is on {n} logos: at most {MAX_PER_MARK} (draw some their own with svg)" for m, n in used.items() if n > MAX_PER_MARK]
    return out


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("fonts", "check", "make", "sheet"):
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "fonts":
        for key, (file, ital, src) in FONTS.items():
            for f in filter(None, (file, ital)):
                print(f"{'ok     ' if (FONT_DIR / f).is_file() else 'MISSING'} {key:13} {FONT_DIR / f}   <- {SRC}{src if f == file else src.replace('[', '-Italic[', 1)}")
        return
    specs, twice = pictures.logo_specs(SPECS)
    comps, colours = companies()
    bad = twice + problems(specs, comps, colours)
    if cmd == "check":
        print("\n".join(bad) or f"{len(specs)} logos, no problems")
        sys.exit(1 if bad else 0)
    only = [a for a in sys.argv[(3 if cmd == "sheet" else 2):]]
    if unknown := [a for a in only if a not in specs]:
        sys.exit(f"no description for {', '.join(unknown)}")
    ids = [i for i in specs if i in comps and (not only or i in only)]
    # nothing is drawn from a description with a problem: what is written here is served to every visitor
    faulty = {i for i in ids if any(b.startswith(i + " ") or b.startswith(i + ":") for b in bad)}
    if faulty and cmd == "make":
        sys.exit("\n".join(b for b in bad if b.split()[0].rstrip(":") in faulty) + f"\n{len(faulty)} logos have problems: nothing written")
    ids = [i for i in ids if i not in faulty]
    drawn = {}
    for oid in ids:
        try:
            drawn[oid] = draw(normal(specs[oid], colours[oid]))
        except Exception as e:  # a bad description: say which, draw the rest
            print(f"{oid} {comps[oid]['names']['zh']}: {type(e).__name__}: {e}")
    if cmd == "make":
        OUT.mkdir(parents=True, exist_ok=True)
        for oid, (full, small) in drawn.items():
            (OUT / f"{oid}.svg").write_text(full, encoding="utf-8")
            (OUT / f"{oid}-mark.svg").write_text(small, encoding="utf-8")
        if not only:  # a full run: files of companies no longer described go
            for f in OUT.glob("*.svg"):
                if f.stem.removesuffix("-mark") not in drawn:
                    f.unlink()
        # M316: each logo's recipe with it (world/registry/pictures/logos.yaml)
        import fontTools  # noqa: PLC0415
        made = {oid: pictures.recipe("logos", pictures.logo_inputs(specs[oid], colours[oid]), f"fontTools {fontTools.version}") for oid in drawn}
        pictures.keep("logos", made, gone=set() if only else pictures.read("logos")[0].keys() - drawn.keys())
        print(f"{len(drawn)} logos written to {OUT}" + (f"; {len(bad)} problems (logos.py check)" if bad else ""))
        return
    tiles = "".join(f'<div class="c"><div class="t">{full}</div><span class="s"><span class="m">{small}</span>{html.escape(comps[oid]["names"]["zh"])}</span></div>' for oid, (full, small) in drawn.items())
    Path(sys.argv[2]).write_text('<!DOCTYPE html><meta charset="utf-8"><style>body{margin:0;padding:24px;background:#0d1a1e;color:#e6edf3;font:13px -apple-system,"PingFang SC",sans-serif}'
                                 '.g{display:flex;flex-wrap:wrap;gap:16px 14px;align-items:flex-end}.c{display:flex;flex-direction:column;align-items:center;gap:6px}'
                                 '.t{border-radius:10px;background:#fbfaf7;line-height:0;padding:2px}.t svg{height:78px;width:auto;max-width:300px}.s{display:flex;align-items:center;gap:6px;font-size:12px;color:#dbe6ea}'
                                 '.m{width:24px;height:24px;border-radius:5px;background:#fbfaf7;display:grid;place-items:center}.m svg{width:19px;height:19px}</style><div class="g">' + tiles + "</div>", encoding="utf-8")
    print(f"{len(drawn)} logos on {sys.argv[2]}")


if __name__ == "__main__":
    main()
