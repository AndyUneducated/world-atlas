"""Company logos (M309): a mark, a wordmark or both for every company, as world/registry/logos/*.yaml describe them.

    .venv/bin/python pipeline/tools/logos.py fonts              # which fonts are needed and whether they are there
    .venv/bin/python pipeline/tools/logos.py check              # what is wrong with the descriptions
    .venv/bin/python pipeline/tools/logos.py make [org_… …]     # write public/logos/<id>.svg and <id>-mark.svg; with no ids, also
                                                                 # remove files no longer described; refuses while check finds problems
    .venv/bin/python pipeline/tools/logos.py sheet out.html [org_… …]   # a page of them all, to look at

A logo is drawn here, not by the build: the wordmarks are set in open fonts kept outside the repository
($ATLAS_FONTS, default ~/.atlas-fonts; the list and where each comes from is FONTS below) and turned into outlines, so
the files show the same on every device and the site loads no font for them. The build puts `logo` and `logo_mark` on
a company's card when its two files are there.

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
import os
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

import yaml
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from atlas import logokit  # noqa: E402

SPECS = ROOT / "world" / "registry" / "logos"  # *.yaml, each with a `logos:` map; a company is described once
OUT = ROOT / "public" / "logos"
FONT_DIR = Path(os.environ.get("ATLAS_FONTS", Path.home() / ".atlas-fonts"))
SRC = "https://raw.githubusercontent.com/google/fonts/main/"
# key: (file, italic file, where it comes from in github.com/google/fonts; all under the SIL Open Font License but
# Roboto Slab, which is Apache 2.0)
FONTS = {
    "inter": ("inter.ttf", None, "ofl/inter/Inter[opsz,wght].ttf"),
    "montserrat": ("montserrat.ttf", None, "ofl/montserrat/Montserrat[wght].ttf"),
    "jost": ("jost.ttf", None, "ofl/jost/Jost[wght].ttf"),
    "oswald": ("oswald.ttf", None, "ofl/oswald/Oswald[wght].ttf"),
    "archivo": ("archivo.ttf", None, "ofl/archivo/Archivo[wdth,wght].ttf"),
    "spacegrotesk": ("spacegrotesk.ttf", None, "ofl/spacegrotesk/SpaceGrotesk[wght].ttf"),
    "bebas": ("bebas.ttf", None, "ofl/bebasneue/BebasNeue-Regular.ttf"),
    "anton": ("anton.ttf", None, "ofl/anton/Anton-Regular.ttf"),
    "playfair": ("playfair.ttf", "playfair-italic.ttf", "ofl/playfairdisplay/PlayfairDisplay[wght].ttf"),
    "cormorant": ("cormorant.ttf", "cormorant-italic.ttf", "ofl/cormorantgaramond/CormorantGaramond[wght].ttf"),
    "baskerville": ("baskerville.ttf", "baskerville-italic.ttf", "ofl/librebaskerville/LibreBaskerville[wght].ttf"),
    "sourceserif": ("sourceserif.ttf", None, "ofl/sourceserif4/SourceSerif4[opsz,wght].ttf"),
    "dmserif": ("dmserif.ttf", None, "ofl/dmserifdisplay/DMSerifDisplay-Regular.ttf"),
    "cinzel": ("cinzel.ttf", None, "ofl/cinzel/Cinzel[wght].ttf"),
    "robotoslab": ("robotoslab.ttf", None, "apache/robotoslab/RobotoSlab[wght].ttf"),
    "notoserifsc": ("notoserifsc.ttf", None, "ofl/notoserifsc/NotoSerifSC[wght].ttf"),
}
KEYS = ("layout", "text", "sub", "font", "weight", "italic", "case", "track", "mark", "mono", "mshape", "svg", "a", "b", "ink", "device")
LAYOUTS = ("H", "V", "W", "M")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
SVG_OK = re.compile(r"<(/?)(path|rect|circle|ellipse|g|polygon|polyline|line)\b([^<>]*)>")
ATTR_OK = re.compile(r'\s+(d|x|y|x1|y1|x2|y2|cx|cy|r|rx|ry|width|height|points|fill|stroke|stroke-width|stroke-linecap|stroke-linejoin|opacity|fill-opacity|fill-rule|transform)="[^"<>]*"')
MAX_PER_MARK = 5


@lru_cache(maxsize=None)
def face(key: str, weight: int, italic: bool):
    """A font at one weight: (glyph set, cmap, units per em, advance widths)."""
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    file, ital, _ = FONTS[key]
    f = TTFont(FONT_DIR / (ital if italic and ital else file))
    if "fvar" in f:
        axes = {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes}
        at = {t: (min(max(weight, lo), hi) if t == "wght" else d) for t, (lo, d, hi) in axes.items()}
        f = instancer.instantiateVariableFont(f, at, inplace=False)
    return f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm, f["hmtx"]


def outline(text: str, key: str, weight: int, italic: bool, size: float, track: float = 0.0) -> tuple[str, float]:
    """The text as one path, its baseline at y = 0 and its left edge at x = 0, and its width."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    glyphs, cmap, upm, hmtx = face(key, weight, italic)
    k, x, parts = size / upm, 0.0, []
    for ch in text:
        name = cmap.get(ord(ch)) or cmap.get(ord("?")) or ".notdef"
        pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}")
        glyphs[name].draw(TransformPen(pen, (k, 0, 0, -k, x, 0)))
        parts.append(pen.getCommands())
        x += hmtx[name][0] * k + track
    return " ".join(p for p in parts if p), max(x - track, 0.0)


def monogram(s: dict) -> str:
    """Letters as a mark in the 48 box: on a disc, in a ring, on a square or a diamond, or alone."""
    text, a, b = s["mono"], s["a"], s["b"]
    shape = s.get("mshape", "circle")
    key = s["font"] if s["font"] != "notoserifsc" or any(ord(c) > 0x2E80 for c in text) else "playfair"
    size = {1: 27, 2: 20, 3: 15}.get(len(text), 12)
    d, w = outline(text, key, s["weight"], s["italic"], size, 0.4)
    glyphs, cmap, upm, _ = face(key, s["weight"], s["italic"])
    cap = (getattr(glyphs.glyphSet if hasattr(glyphs, "glyphSet") else None, "x", None) or 0.7) * size
    ground = {"circle": f'<circle cx="24" cy="24" r="21.5" fill="{a}"/>', "square": f'<rect x="2.5" y="2.5" width="43" height="43" rx="4" fill="{a}"/>',
              "diamond": '<path d="M24 1 47 24 24 47 1 24Z" fill="%s"/>' % a,
              "ring": f'<circle cx="24" cy="24" r="21.5" fill="none" stroke="{a}" stroke-width="1.8"/><circle cx="24" cy="24" r="18" fill="none" stroke="{a}" stroke-width=".8"/>',
              "none": ""}[shape]
    ink = b if shape in ("circle", "square", "diamond") else a
    return ground + f'<path d="{d}" fill="{ink}" transform="translate({24 - w / 2:.2f} {24 + cap / 2:.2f})"/>'


def normal(oid: str, raw: dict, color: str | None) -> dict:
    s = {"layout": "H", "text": "", "sub": "", "font": "inter", "weight": 600, "italic": False, "case": "", "track": 0, "mark": "", "mono": "",
         "mshape": "circle", "svg": "", "a": color or "#1F3A4D", "b": "#C9A227", "ink": "#1b1f24", "device": "", **raw}
    s["text"] = s["text"].upper() if s["case"] == "upper" else s["text"].lower() if s["case"] == "lower" else s["text"]
    return s


def the_mark(s: dict) -> str:
    if s["svg"]:
        return s["svg"]
    if s["mono"]:
        return monogram(s)
    if s["mark"]:
        return logokit.M[s["mark"]](s["a"], s["b"])
    return ""


def draw(s: dict) -> tuple[str, str]:
    """A logo as (the whole of it, its mark for small places), each a complete SVG cut close to what is drawn."""
    mark = the_mark(s) if s["layout"] != "W" else ""
    pad = 10
    if s["layout"] == "M":
        body, w, h = f'<g transform="translate({pad} {pad}) scale(1.5)">{mark}</g>', 72 + 2 * pad, 72 + 2 * pad
    else:
        size = 34 if s["layout"] != "V" else 26
        n = len(s["text"])
        size = min(size, 300 / max(n * (0.56 + max(s["track"], 0) / 100), 1))  # a long or widely spaced name is set smaller
        track = s["track"] * size / 100
        d, tw = outline(s["text"], s["font"], s["weight"], s["italic"], size, track)
        sub_d, sw = outline(s["sub"].upper(), "inter", 500, False, 8.2, 1.6) if s["sub"] else ("", 0)
        text_h = size * 0.74
        block_h = text_h + (15 if s["sub"] else 0) + (10 if s["device"] and s["layout"] == "W" else 0)
        if s["layout"] == "H" and mark:
            mh = 58
            w, h = pad + mh + 16 + max(tw, sw) + pad, max(mh, block_h) + 2 * pad
            ty = h / 2 - block_h / 2 + text_h
            body = f'<g transform="translate({pad} {(h - mh) / 2:.2f}) scale({mh / 48:.4f})">{mark}</g>'
            tx = pad + mh + 16
            body += f'<path d="{d}" fill="{s["ink"]}" transform="translate({tx:.2f} {ty:.2f})"/>'
            if sub_d:
                body += f'<path d="{sub_d}" fill="{s["ink"]}" opacity=".62" transform="translate({tx + 0.6:.2f} {ty + 14:.2f})"/>'
        elif s["layout"] == "V" and mark:
            mh = 52
            w = max(tw, sw, mh) + 2 * pad
            h = pad + mh + 12 + block_h + pad
            ty = pad + mh + 12 + text_h
            body = f'<g transform="translate({(w - mh) / 2:.2f} {pad}) scale({mh / 48:.4f})">{mark}</g>'
            body += f'<path d="{d}" fill="{s["ink"]}" transform="translate({(w - tw) / 2:.2f} {ty:.2f})"/>'
            if sub_d:
                body += f'<path d="{sub_d}" fill="{s["ink"]}" opacity=".62" transform="translate({(w - sw) / 2:.2f} {ty + 14:.2f})"/>'
        else:  # the wordmark alone
            w, h = max(tw, sw) + 2 * pad + 8, block_h + 2 * pad + 6
            ty = (h - block_h) / 2 + text_h + (3 if s["device"] == "overline" else 0)
            x0 = (w - tw) / 2
            body = f'<path d="{d}" fill="{s["ink"]}" transform="translate({x0:.2f} {ty:.2f})"/>'
            if sub_d:
                body += f'<path d="{sub_d}" fill="{s["ink"]}" opacity=".62" transform="translate({(w - sw) / 2:.2f} {ty + 14:.2f})"/>'
            ly = ty + (22 if s["sub"] else 9)
            if s["device"] == "underline":
                body += f'<path d="M{x0:.1f} {ly:.1f}h{tw:.1f}" stroke="{s["b"]}" stroke-width="2.6"/>'
            elif s["device"] == "overline":
                body += f'<path d="M{x0:.1f} {ty - text_h - 7:.1f}h{tw:.1f}" stroke="{s["b"]}" stroke-width="2.6"/>'
            elif s["device"] == "bar":
                body += f'<path d="M{x0 - 9:.1f} {ty - text_h:.1f}v{text_h:.1f}" stroke="{s["b"]}" stroke-width="4"/>'
                w += 6
            elif s["device"] == "wave":
                step, path, x = 14, f"M{x0:.1f} {ly:.1f}", x0
                while x < x0 + tw - step / 2:
                    path += f"q{step / 4:.1f} -4 {step / 2:.1f} 0t{step / 2:.1f} 0"
                    x += step
                body += f'<path d="{path}" fill="none" stroke="{s["b"]}" stroke-width="1.8" stroke-linecap="round"/>'
    full = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} {h:.1f}" width="{w:.1f}" height="{h:.1f}">{body}</svg>\n'
    if not mark:  # a wordmark's small form: its first letter, in its own face and colour
        mark = monogram({**s, "mono": next((c for c in s["text"] if c.isalnum()), "?").upper() if s["case"] != "lower" else next((c for c in s["text"] if c.isalnum()), "?"),
                         "mshape": "none", "a": s["ink"]})
    small = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="48" height="48">{mark}</svg>\n'
    return full, small


def companies() -> dict[str, dict]:
    from atlas.world import World
    w = World(ROOT / "world")
    return {o["id"]: o for o in w.politics.get("organizations", []) or [] if o.get("org_type") == "company"}


def problems(specs: dict, comps: dict) -> list[str]:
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
        s = normal(oid, raw, comps[oid].get("color"))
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
    specs, twice = {}, []
    for f in sorted(SPECS.glob("*.yaml")):
        for oid, raw in ((yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("logos") or {}).items():
            if oid in specs:
                twice.append(f"{oid}: described twice ({f.name})")
            specs[oid] = raw
    comps = companies()
    bad = twice + problems(specs, comps)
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
            drawn[oid] = draw(normal(oid, specs[oid], comps[oid].get("color")))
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
