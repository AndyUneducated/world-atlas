"""How a company's logo is drawn from its description (M309): the fonts, the wordmark set in them, the monogram and the
layouts. pipeline/tools/logos.py reads the descriptions, checks them and writes the files; the marks are logokit.py's.

A logo's recipe (M316, atlas/pictures.py) holds the digest of this file, and of logokit.py for a logo that takes its
mark from there, so whatever changes how logos are drawn belongs in one of the two, and nothing else does. After an
edit here run `python pipeline/tools/logos.py make`: it draws them all again in seconds. The fonts are kept outside
the repository, and fontTools is imported only where a logo is drawn: the build reads this module without either."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from . import logokit

FONT_DIR = Path(os.environ.get("ATLAS_FONTS", Path.home() / ".atlas-fonts"))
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
SUB_FONT = "inter"  # the small second line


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


def mono_font(s: dict) -> str:
    """A monogram's font: the logo's own, but for Latin letters under a Chinese face, which are set in Playfair."""
    return s["font"] if s["font"] != "notoserifsc" or any(ord(c) > 0x2E80 for c in s["mono"]) else "playfair"


def monogram(s: dict) -> str:
    """Letters as a mark in the 48 box: on a disc, in a ring, on a square or a diamond, or alone."""
    text, a, b = s["mono"], s["a"], s["b"]
    shape = s.get("mshape", "circle")
    key = mono_font(s)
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


def normal(raw: dict, color: str | None) -> dict:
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


def initial(s: dict) -> dict:
    """The small form of a logo with no mark: its wordmark's first letter, as a monogram on no ground."""
    first = next((c for c in s["text"] if c.isalnum()), "?")
    return {**s, "mono": first if s["case"] == "lower" else first.upper(), "mshape": "none", "a": s["ink"]}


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
        sub_d, sw = outline(s["sub"].upper(), SUB_FONT, 500, False, 8.2, 1.6) if s["sub"] else ("", 0)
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
        mark = monogram(initial(s))
    small = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="48" height="48">{mark}</svg>\n'
    return full, small


def font_files(s: dict) -> list[str]:
    """The font files a logo (as normal() gives it) is set in: its wordmark's, its monogram's or its first letter's,
    and the one every second line is set in."""
    marked = s["layout"] != "W" and (s["svg"] or s["mono"] or s["mark"])
    keys = [] if s["layout"] == "M" else [s["font"], *([SUB_FONT] if s["sub"] else [])]
    if not marked or (s["mono"] and not s["svg"]):
        keys.append(mono_font(s if marked else initial(s)))
    files = {k: FONTS[k][1] if s["italic"] and FONTS[k][1] else FONTS[k][0] for k in keys}
    return sorted({*files.values()})
