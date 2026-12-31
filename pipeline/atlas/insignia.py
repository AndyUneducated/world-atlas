"""Unit insignia (M266): a badge for every armed force, drawn by rule rather than by hand.

A state's tradition (world/registry/insignia.yaml) gives the outline, the colours and the state's own symbols; the
force's place in the hierarchy gives the marks of rank (armed forces carry the state's arms, a service a band in its
colour, a division or brigade its number, a regiment or battalion its parent's field with a bend and its own number);
and what the force is (an air wing, a mountain brigade, a border detachment, a monastery's guard) picks the charge in
the middle from a library of some seventy symbols.

M314: nothing here reads a name. What a force is comes from its card's fields (its branch, arms, number, union,
level) and from its record (`charge`, `charges`: a badge that is settled says so); the registry is keyed by branch,
arm and id.

Everything is built as shapely geometry first and only then written out as SVG, so the checks are exact rather than
by eye: no two badges alike, every charge inside its outline with a margin, colours that stand apart, and enough
variety inside each state (no one symbol on more than two in five of its badges)."""
from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path

import yaml
from shapely import affinity

from . import schema
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "world" / "registry" / "insignia.yaml"
W, H = 100, 120  # every badge's box


# ---------------------------------------------------------------- primitives (unit box: x, y in −1…1, y down)

def poly(pts) -> Polygon:
    return Polygon(pts)


def disc(x, y, r, res=24):
    return Point(x, y).buffer(r, res)


def ring(x, y, r, w):
    return disc(x, y, r).difference(disc(x, y, r - w))


def bar(p, q, w, cap=2):
    return LineString([p, q]).buffer(w / 2, cap_style=cap)


def arc(x, y, r, a0, a1, w, n=24):
    pts = [(x + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    return LineString(pts).buffer(w / 2, cap_style=2)


def star(x, y, r, n=5, inner=0.42, rot=-90):
    return poly([(x + (r if k % 2 == 0 else r * inner) * math.cos(math.radians(rot + k * 180 / n)),
                  y + (r if k % 2 == 0 else r * inner) * math.sin(math.radians(rot + k * 180 / n))) for k in range(2 * n)])


def rot(g, deg, o=(0, 0)):
    return affinity.rotate(g, deg, origin=o)


def mirror(g):
    return affinity.scale(g, -1, 1, origin=(0, 0))


def both(g):
    return unary_union([g, mirror(g)])


def U(*gs):
    return unary_union([g for g in gs if g is not None and not g.is_empty])


def leaf(x, y, l, w, ang):
    return affinity.translate(rot(affinity.scale(disc(0, 0, 1, 12), w, l), ang), x, y)


def branch(side, r=0.8, n=7, cy=0.05):
    """A wreath half: leaves along an arc on one side."""
    parts = [arc(0, cy, r, 100 if side < 0 else 80, 230 if side < 0 else -50, 0.05)]
    for k in range(n):
        a = math.radians((110 + k * 17) if side < 0 else (70 - k * 17))
        x, y = r * math.cos(a), cy + r * math.sin(a)
        parts.append(leaf(x, y, 0.14, 0.06, math.degrees(a) + (60 if side < 0 else -60)))
    return U(*parts)


# ---------------------------------------------------------------- the library: name → [(geometry, role)]
# role: "main" (the charge's colour), "second" (a second colour on it), "cut" (the field showing through, drawn last)

def _wreath():
    return [(U(branch(-1), branch(1)), "main")]


C = {}


def charge(name):
    def deco(fn):
        C[name] = fn
        return fn
    return deco


@charge("star")
def _star():
    return [(star(0, 0.02, 0.95), "main")]


@charge("star_ring")
def _star_ring():
    return [(ring(0, 0, 0.95, 0.12), "main"), (star(0, 0.02, 0.7), "main")]


@charge("stars3")
def _stars3():
    return [(U(star(-0.6, 0.25, 0.38), star(0.6, 0.25, 0.38), star(0, -0.35, 0.45)), "main")]


@charge("sun")
def _sun(n=12):
    rays = U(*[rot(poly([(-0.12, -0.55), (0, -1), (0.12, -0.55)]), k * 360 / n) for k in range(n)])
    return [(U(rays, disc(0, 0, 0.5)), "main")]


@charge("sun16")
def _sun16():
    return _sun(16)


@charge("half_sun")
def _half_sun():
    rays = U(*[rot(poly([(-0.1, -0.6), (0, -1), (0.1, -0.6)]), -90 + k * 18) for k in range(11)])
    d = disc(0, 0.35, 0.55).intersection(box(-1, -1, 1, 0.35))
    r = rays.intersection(box(-1, -1, 1, 0.3))
    return [(U(affinity.translate(r, 0, 0.35), d, box(-0.9, 0.4, 0.9, 0.5)), "main")]


@charge("crescent")
def _crescent():
    c = disc(-0.1, 0, 0.85).difference(disc(0.18, -0.08, 0.7))
    return [(U(c, star(0.4, -0.05, 0.32, 8, 0.55)), "main")]


@charge("cross")
def _cross():
    return [(U(box(-0.14, -0.95, 0.14, 0.95), box(-0.62, -0.5, 0.62, -0.22)), "main")]


@charge("cross_greek")
def _cross_greek():
    return [(U(box(-0.2, -0.85, 0.2, 0.85), box(-0.85, -0.2, 0.85, 0.2)), "main")]


@charge("cross_pattee")
def _cross_pattee():
    arm = poly([(-0.12, 0), (-0.45, -0.95), (0.45, -0.95), (0.12, 0)])
    g = U(*[rot(arm, k * 90) for k in range(4)])
    return [(g, "main"), (g.buffer(-0.09), "second")]


@charge("cross_maltese")
def _cross_maltese():
    arm = poly([(0, -0.15), (-0.5, -0.95), (0, -0.7), (0.5, -0.95)])
    return [(U(*[rot(arm, k * 90) for k in range(4)], disc(0, 0, 0.18)), "main")]


@charge("grille")
def _grille():
    return [(U(*[box(k * 0.42 - 0.08, -0.8, k * 0.42 + 0.08, 0.8) for k in (-1, 0, 1)],
               *[box(-0.8, k * 0.42 - 0.08, 0.8, k * 0.42 + 0.08) for k in (-1, 0, 1)]), "main")]


@charge("swastika")
def _swastika():
    a = 0.2
    arm = U(box(-a / 2, -0.85, a / 2, 0), box(-a / 2, -0.85, 0.55, -0.85 + a))
    return [(rot(U(*[rot(arm, k * 90) for k in range(4)]), 45), "main")]


def _bolt(x=0.0, s=1.0):
    p = poly([(0.25, -1), (-0.35, 0.1), (-0.02, 0.1), (-0.25, 1), (0.38, -0.15), (0.04, -0.15)])
    return affinity.translate(affinity.scale(p, s, s, origin=(0, 0)), x, 0)


@charge("sig")
def _sig():
    return [(U(_bolt(-0.4, 0.85), _bolt(0.4, 0.85)), "main")]


@charge("bolt")
def _bolt_c():
    """A lightning flash in a ring: signals, cyber, electronic warfare."""
    return [(ring(0, 0, 0.95, 0.12), "main"), (affinity.scale(_bolt(), 0.85, 0.72, origin=(0, 0)), "second")]


@charge("skull")
def _skull():
    head = U(disc(0, -0.25, 0.55), box(-0.32, 0.05, 0.32, 0.45))
    holes = U(disc(-0.22, -0.2, 0.15), disc(0.22, -0.2, 0.15), poly([(0, 0.02), (-0.08, 0.16), (0.08, 0.16)]),
              *[box(-0.25 + k * 0.13, 0.32, -0.21 + k * 0.13, 0.45) for k in range(4)])
    bones = U(bar((-0.85, 0.55), (0.85, 0.95), 0.12, 1), bar((-0.85, 0.95), (0.85, 0.55), 0.12, 1))
    return [(U(head, bones).difference(holes), "main")]


@charge("dharma_wheel")
def _dharma():
    g = U(ring(0, 0, 0.75, 0.13), disc(0, 0, 0.18), *[rot(box(-0.04, -0.75, 0.04, 0), k * 45) for k in range(8)],
          *[rot(disc(0, -0.88, 0.08), k * 45 + 22.5) for k in range(8)])
    return [(g, "main")]


@charge("cog")
def _cog():
    teeth = U(*[rot(box(-0.13, -0.95, 0.13, -0.6), k * 30) for k in range(12)])
    return [(U(teeth, ring(0, 0, 0.72, 0.25)), "main")]


@charge("cog_rice")
def _cog_rice():
    teeth = U(*[rot(box(-0.11, -0.95, 0.11, -0.65), k * 30) for k in range(-3, 4)])
    half = U(teeth, ring(0, 0, 0.75, 0.2)).intersection(box(-1, -1, 1, 0.1))
    half = affinity.translate(half, 0, 0.75)
    return [(half, "main")] + [(g, "main") for g, _ in _rice(0.75)] + [(star(0, -0.75, 0.22), "second")]


def _rice(s=1.0):
    parts = [bar((0, 0.9 * s), (0, -0.7 * s), 0.06)]
    for k in range(6):
        y = -0.65 * s + k * 0.22 * s
        for side in (-1, 1):
            parts.append(leaf(side * 0.12, y, 0.13 * s, 0.055, 25 * side))
    return [(U(*parts), "main")]


@charge("rice")
def _rice_c():
    g = _rice()[0][0]
    return [(U(rot(g, -18, (0, 0.9)), rot(g, 18, (0, 0.9)), g), "main")]


@charge("mountain")
def _mountain():
    return [(poly([(-1, 0.7), (-0.5, -0.1), (-0.25, 0.2), (0.1, -0.7), (0.45, 0.05), (0.65, -0.2), (1, 0.7)]), "main"),
            (poly([(-0.06, -0.48), (0.1, -0.7), (0.26, -0.45), (0.16, -0.38), (0.1, -0.5), (0.02, -0.38)]), "second")]


@charge("peak")
def _peak():
    return [(poly([(-0.95, 0.75), (0, -0.85), (0.95, 0.75)]), "main"), (poly([(-0.28, -0.35), (0, -0.85), (0.28, -0.35), (0.1, -0.42), (0, -0.3), (-0.12, -0.42)]), "second")]


@charge("peaks3")
def _peaks3():
    return [(U(poly([(-1, 0.6), (-0.55, -0.2), (-0.1, 0.6)]), poly([(-0.5, 0.6), (0, -0.75), (0.5, 0.6)]), poly([(0.1, 0.6), (0.55, -0.2), (1, 0.6)])), "main")]


@charge("edelweiss")
def _edelweiss():
    petal = poly([(0, 0), (-0.13, -0.45), (0, -0.85), (0.13, -0.45)])
    return [(U(*[rot(petal, k * 360 / 7) for k in range(7)]), "main"), (disc(0, 0, 0.2), "second")]


@charge("waves")
def _waves():
    def wave(y):
        pts = [(-1 + k * 0.05, y + 0.12 * math.sin(k * 0.05 * math.pi * 2)) for k in range(41)]
        return LineString(pts).buffer(0.09, cap_style=2)
    return [(U(wave(-0.35), wave(0.05), wave(0.45)), "main")]


@charge("anchor")
def _anchor():
    g = U(ring(0, -0.78, 0.16, 0.07), bar((0, -0.62), (0, 0.75), 0.12), bar((-0.38, -0.45), (0.38, -0.45), 0.11),
          arc(0, 0.12, 0.65, 15, 165, 0.12), poly([(-0.72, 0.22), (-0.5, 0.05), (-0.82, 0.02)]), poly([(0.72, 0.22), (0.5, 0.05), (0.82, 0.02)]))
    return [(g, "main")]


@charge("trident")
def _trident():
    g = U(bar((0, -0.55), (0, 0.95), 0.12), arc(0, -0.55, 0.45, 0, 180, 0.11), bar((-0.45, -0.55), (-0.45, -0.85), 0.1),
          bar((0.45, -0.55), (0.45, -0.85), 0.1), bar((0, -0.55), (0, -0.95), 0.1),
          poly([(-0.55, -0.82), (-0.45, -1), (-0.35, -0.82)]), poly([(0.35, -0.82), (0.45, -1), (0.55, -0.82)]), poly([(-0.1, -0.92), (0, -1), (0.1, -0.92)]))
    return [(g, "main")]


@charge("ship")
def _ship():
    hull = poly([(-0.95, 0.15), (0.95, 0.15), (0.7, 0.5), (-0.75, 0.5)])
    upper = U(box(-0.45, -0.1, 0.35, 0.15), box(-0.2, -0.38, 0.15, -0.1), box(-0.04, -0.75, 0.02, -0.38), box(0.45, 0.0, 0.85, 0.06))
    return [(U(hull, upper), "main"), (_waves()[0][0].intersection(box(-1, 0.3, 1, 1)), "main")]


@charge("wings")
def _wings():
    parts = []
    for side in (-1, 1):
        for k in range(4):
            y = -0.25 + k * 0.17
            x1 = side * (1 - k * 0.15)
            parts.append(poly([(side * 0.18, y), (x1, y - 0.22 + k * 0.03), (x1 * 0.92, y - 0.08), (side * 0.18, y + 0.13)]))
    return [(affinity.scale(U(*parts, disc(0, -0.05, 0.22)), 1, 1.5, origin=(0, 0)), "main")]


@charge("wings_star")
def _wings_star():
    return [(_wings()[0][0].difference(disc(0, -0.08, 0.3)), "main"), (star(0, -0.08, 0.28), "second")]


@charge("aircraft")
def _aircraft():
    g = U(poly([(0, -0.95), (0.09, -0.7), (0.09, 0.6), (0, 0.8), (-0.09, 0.6), (-0.09, -0.7)]),
          poly([(-0.95, 0.1), (-0.08, -0.25), (0.08, -0.25), (0.95, 0.1), (0.95, 0.2), (0.08, 0.05), (-0.08, 0.05), (-0.95, 0.2)]),
          poly([(-0.38, 0.75), (-0.06, 0.55), (0.06, 0.55), (0.38, 0.75), (0.38, 0.82), (-0.38, 0.82)]))
    return [(g, "main")]


@charge("rotor")
def _rotor():
    body = U(affinity.scale(disc(0, 0.25, 0.32), 1.2, 0.8), bar((0.3, 0.25), (0.95, 0.15), 0.08), bar((-0.3, 0.6), (0.4, 0.6), 0.05))
    blades = U(bar((-0.95, -0.25), (0.95, -0.25), 0.07), bar((0, -0.25), (0, 0.05), 0.07))
    return [(U(body, blades), "main")]


@charge("parachute")
def _parachute():
    can = disc(0, 0, 0.85).intersection(box(-1, -1, 1, 0)).difference(U(*[disc(x, 0.05, 0.2) for x in (-0.64, -0.21, 0.21, 0.64)]))
    lines = U(*[bar((x, -0.02), (0, 0.78), 0.035) for x in (-0.8, -0.4, 0, 0.4, 0.8)], disc(0, 0.82, 0.1))
    return [(affinity.translate(U(can, lines), 0, -0.05), "main")]


@charge("parachute_wings")
def _parachute_wings():
    w = affinity.scale(_wings()[0][0], 1, 0.7, origin=(0, 0))
    p = affinity.scale(_parachute()[0][0], 0.55, 0.55, origin=(0, 0))
    return [(affinity.translate(w, 0, 0.35), "main"), (affinity.translate(p, 0, -0.35), "second")]


@charge("rocket")
def _rocket():
    g = U(poly([(0, -1), (0.2, -0.6), (0.2, 0.5), (-0.2, 0.5), (-0.2, -0.6)]), poly([(-0.2, 0.15), (-0.5, 0.65), (-0.2, 0.5)]),
          poly([(0.2, 0.15), (0.5, 0.65), (0.2, 0.5)]))
    flame = poly([(-0.13, 0.55), (0, 1), (0.13, 0.55)])
    return [(g, "main"), (flame, "second"), (disc(0, -0.25, 0.09), "cut")]


@charge("orbit")
def _orbit():
    o = ring(0, 0, 0.85, 0.08)
    o = affinity.scale(o, 1, 0.42)
    return [(U(rot(o, 25), disc(0, 0, 0.3)), "main"), (star(0.62, -0.62, 0.22), "second")]


@charge("globe")
def _globe():
    g = U(ring(0, 0, 0.85, 0.1), affinity.scale(ring(0, 0, 0.85, 0.1), 0.45, 1), box(-0.85, -0.04, 0.85, 0.04),
          arc(0, -1.15, 0.95, 55, 125, 0.07), arc(0, 1.15, 0.95, 235, 305, 0.07))
    return [(g.intersection(disc(0, 0, 0.86)), "main")]


@charge("olive_globe")
def _olive_globe():
    gl = affinity.scale(_globe()[0][0], 0.55, 0.55, origin=(0, 0))
    return [(U(branch(-1, 0.85), branch(1, 0.85)), "main"), (affinity.translate(gl, 0, -0.05), "main")]


@charge("sword")
def _sword():
    g = U(poly([(-0.11, 0.42), (-0.11, -0.8), (0, -1), (0.11, -0.8), (0.11, 0.42)]), box(-0.45, 0.42, 0.45, 0.55).buffer(0.03),
          box(-0.06, 0.55, 0.06, 0.85), disc(0, 0.9, 0.1))
    return [(g, "main")]


@charge("swords")
def _swords():
    s = _sword()[0][0]
    return [(U(rot(s, 35), rot(s, -35)), "main")]


@charge("sword_wreath")
def _sword_wreath():
    s = affinity.scale(_sword()[0][0], 0.85, 0.85, origin=(0, 0))
    return [(U(branch(-1, 0.85), branch(1, 0.85)), "main"), (s, "main")]


@charge("dagger_bolt")
def _dagger_bolt():
    d = affinity.scale(_sword()[0][0], 0.8, 1, origin=(0, 0))
    return [(affinity.translate(d, -0.25, 0), "main"), (affinity.translate(affinity.scale(_bolt(), 0.6, 0.75, origin=(0, 0)), 0.35, 0), "second")]


def _rifle():
    return U(box(-0.05, -0.95, 0.05, 0.35), poly([(-0.05, 0.3), (-0.2, 0.8), (0.12, 0.8), (0.05, 0.3)]), box(0.05, -0.15, 0.14, 0.05),
             poly([(-0.03, -0.95), (0, -1.05), (0.03, -0.95)]))


@charge("rifles")
def _rifles():
    r = _rifle()
    return [(U(rot(r, 30), rot(mirror(r), -30)), "main")]


@charge("hoe_rifle")
def _hoe_rifle():
    hoe = U(box(-0.04, -0.85, 0.04, 0.85), poly([(-0.04, -0.85), (-0.42, -0.85), (-0.42, -0.62), (-0.04, -0.7)]))
    return [(U(rot(_rifle(), 30), rot(hoe, -30)), "main"), (star(0, -0.72, 0.25), "second")]


@charge("rifle_spade")
def _rifle_spade():
    spade = U(box(-0.04, -0.85, 0.04, 0.35), poly([(-0.2, 0.3), (0.2, 0.3), (0.16, 0.85), (0, 0.98), (-0.16, 0.85)]), box(-0.18, -0.92, 0.18, -0.82))
    return [(U(rot(_rifle(), 30), rot(spade, -30)), "main")]


@charge("star_rifles")
def _star_rifles():
    return [(_rifles()[0][0], "main"), (star(0, -0.05, 0.55), "second")]


@charge("tank")
def _tank():
    g = U(box(-0.85, 0.05, 0.85, 0.45).buffer(0.12, 8), poly([(-0.55, 0.05), (-0.4, -0.3), (0.35, -0.3), (0.5, 0.05)]),
          box(0.3, -0.2, 1.0, -0.12))
    wheels = U(*[disc(-0.62 + k * 0.31, 0.27, 0.1) for k in range(5)])
    return [(g.difference(wheels.buffer(0.03)), "main"), (wheels, "main")]


@charge("tank_swords")
def _tank_swords():
    t = affinity.scale(_tank()[0][0], 0.75, 0.75, origin=(0, 0))
    return [(affinity.scale(_swords()[0][0], 1, 1), "second"), (affinity.translate(t, 0, 0.1).buffer(0.06), "cut"), (affinity.translate(t, 0, 0.1), "main")]


@charge("gauntlet")
def _gauntlet():
    g = U(box(-0.4, -0.2, 0.42, 0.45).buffer(0.08, 6), *[box(-0.4 + k * 0.21, -0.75 + abs(k - 1.5) * 0.08, -0.24 + k * 0.21, -0.1).buffer(0.04, 4) for k in range(4)],
          poly([(0.42, 0.05), (0.75, -0.25), (0.8, -0.05), (0.45, 0.35)]), box(-0.45, 0.5, 0.48, 0.92))
    return [(g, "main"), (box(-0.45, 0.62, 0.48, 0.68), "cut")]


@charge("cannon")
def _cannon():
    g = U(rot(box(-0.95, -0.12, 0.55, 0.12), -20, (0, 0)), ring(-0.2, 0.45, 0.38, 0.11), disc(-0.2, 0.45, 0.08),
          *[rot(box(-0.02, -0.38, 0.02, 0), k * 60, (0, 0)) for k in range(0)])
    spokes = U(*[affinity.translate(rot(box(-0.025, -0.36, 0.025, 0.36), k * 60), -0.2, 0.45) for k in range(3)])
    balls = U(disc(0.45, 0.7, 0.12), disc(0.7, 0.7, 0.12), disc(0.575, 0.5, 0.12))
    return [(U(g, spokes), "main"), (balls, "main")]


@charge("missile")
def _missile():
    m = U(poly([(0, -1), (0.12, -0.75), (0.12, 0.55), (-0.12, 0.55), (-0.12, -0.75)]), poly([(-0.12, 0.3), (-0.35, 0.75), (-0.12, 0.6)]),
          poly([(0.12, 0.3), (0.35, 0.75), (0.12, 0.6)]))
    return [(U(rot(m, 35), rot(m, -35)), "main")]


@charge("radar")
def _radar():
    dish = disc(0.05, -0.15, 0.75).difference(disc(0.35, -0.45, 0.75)).intersection(box(-1, -1, 1, 0.45))
    g = U(rot(dish, -20), bar((0, 0.2), (0, 0.85), 0.12), box(-0.45, 0.8, 0.45, 0.92), bar((-0.1, -0.2), (0.35, -0.6), 0.06), disc(0.38, -0.63, 0.09))
    waves = U(arc(0.38, -0.63, 0.25, -80, 10, 0.06), arc(0.38, -0.63, 0.42, -80, 10, 0.06))
    return [(g, "main"), (waves, "second")]


@charge("tower")
def _tower():
    t = U(box(-0.45, -0.55, 0.45, 0.9), *[box(-0.5 + k * 0.28, -0.85, -0.32 + k * 0.28, -0.55) for k in range(4)])
    cut = U(box(-0.15, 0.4, 0.15, 0.9).union(disc(0, 0.4, 0.15)), box(-0.07, -0.25, 0.07, 0.0))
    return [(t.difference(cut), "main")]


@charge("castle")
def _castle():
    towers = U(box(-0.95, -0.45, -0.5, 0.9), box(0.5, -0.45, 0.95, 0.9), box(-0.5, -0.1, 0.5, 0.9),
               *[box(x, -0.65, x + 0.13, -0.45) for x in (-0.95, -0.79, -0.63, 0.5, 0.66, 0.82)],
               *[box(x, -0.3, x + 0.13, -0.1) for x in (-0.4, -0.13, 0.14, 0.37)], box(-0.25, -0.75, 0.25, -0.1), *[box(x, -0.95, x + 0.12, -0.75) for x in (-0.25, -0.06, 0.13)])
    gate = box(-0.2, 0.4, 0.2, 0.9).union(disc(0, 0.4, 0.2))
    return [(towers.difference(gate), "main")]


@charge("portcullis")
def _portcullis():
    g = U(box(-0.75, -0.8, 0.75, -0.62), *[box(x - 0.06, -0.62, x + 0.06, 0.8) for x in (-0.6, -0.2, 0.2, 0.6)],
          *[box(-0.72, y - 0.05, 0.72, y + 0.05) for y in (-0.3, 0.1, 0.5)], *[poly([(x - 0.08, 0.8), (x, 0.98), (x + 0.08, 0.8)]) for x in (-0.6, -0.2, 0.2, 0.6)])
    return [(g, "main")]


@charge("bridge")
def _bridge():
    deck = box(-0.95, -0.25, 0.95, 0.05)
    piers = box(-0.95, 0.05, 0.95, 0.7).difference(U(*[disc(x, 0.7, 0.32) for x in (-0.55, 0.55)], disc(0, 0.7, 0.18)))
    return [(U(deck, piers, *[box(x, -0.45, x + 0.1, -0.25) for x in (-0.95, -0.6, -0.25, 0.15, 0.5, 0.85)]), "main"), (_waves()[0][0].intersection(box(-1, 0.6, 1, 1)), "second")]


@charge("lighthouse")
def _lighthouse():
    t = U(poly([(-0.3, 0.85), (-0.18, -0.4), (0.18, -0.4), (0.3, 0.85)]), box(-0.28, -0.6, 0.28, -0.4), poly([(-0.25, -0.6), (0, -0.85), (0.25, -0.6)]))
    beams = U(poly([(0.28, -0.55), (1, -0.85), (1, -0.25)]), poly([(-0.28, -0.55), (-1, -0.85), (-1, -0.25)]))
    return [(t, "main"), (beams, "second"), (U(box(-0.22, -0.1, 0.22, 0.0), box(-0.26, 0.35, 0.26, 0.45)), "cut")]


@charge("eagle")
def _eagle():
    body = poly([(0, -0.55), (0.12, -0.3), (0.15, 0.25), (0.3, 0.75), (0, 0.6), (-0.3, 0.75), (-0.15, 0.25), (-0.12, -0.3)])
    head = U(disc(0, -0.62, 0.15), poly([(0.1, -0.68), (0.32, -0.62), (0.12, -0.55)]))
    wing = poly([(0.1, -0.3), (0.55, -0.75), (0.98, -0.65), (0.9, -0.4), (0.98, -0.3), (0.82, -0.12), (0.88, 0.02), (0.62, 0.05), (0.2, 0.15)])
    return [(U(body, head, wing, mirror(wing)), "main")]


@charge("eagle_wreath")
def _eagle_wreath():
    e = affinity.scale(_eagle()[0][0], 0.72, 0.72, origin=(0, 0))
    return [(U(branch(-1, 0.88, 6, 0.1), branch(1, 0.88, 6, 0.1)), "second"), (affinity.translate(e, 0, -0.08), "main")]


@charge("key")
def _key():
    g = U(ring(0, -0.6, 0.32, 0.12), box(-0.06, -0.3, 0.06, 0.9), box(0.06, 0.55, 0.32, 0.65), box(0.06, 0.75, 0.25, 0.85))
    return [(g, "main")]


@charge("keys")
def _keys():
    k = _key()[0][0]
    return [(U(rot(k, 35), rot(mirror(k), -35)), "main")]


@charge("torch")
def _torch():
    h = U(poly([(-0.25, -0.25), (0.25, -0.25), (0.08, 0.95), (-0.08, 0.95)]), box(-0.32, -0.3, 0.32, -0.18))
    f = U(poly([(-0.42, -0.3), (-0.35, -0.72), (-0.12, -0.52), (0, -1), (0.12, -0.55), (0.34, -0.8), (0.42, -0.3)]))
    return [(h, "main"), (f, "second")]


@charge("flame")
def _flame():
    f = poly([(-0.55, 0.7), (-0.6, 0.1), (-0.3, -0.35), (-0.25, 0.05), (-0.05, -0.55), (0.05, -1), (0.3, -0.4), (0.35, -0.05), (0.5, -0.3), (0.6, 0.15), (0.55, 0.7)])
    return [(f.buffer(0.04), "main"), (affinity.scale(f, 0.5, 0.55, origin=(0, 0.7)), "second")]


@charge("helmet")
def _helmet():
    """A crested helmet with cheek guards, seen from the front."""
    dome = disc(0, 0.05, 0.62).intersection(box(-1, -1, 1, 0.05))
    cheeks = U(poly([(-0.62, 0.05), (-0.62, 0.7), (-0.3, 0.85), (-0.25, 0.25), (-0.4, 0.05)]), poly([(0.62, 0.05), (0.62, 0.7), (0.3, 0.85), (0.25, 0.25), (0.4, 0.05)]))
    crest = poly([(-0.12, -0.5), (-0.5, -0.95), (0.6, -0.9), (0.12, -0.5)])
    return [(U(dome, cheeks), "main"), (crest, "second"), (box(-0.45, -0.1, 0.45, 0.0), "cut")]


@charge("laurel")
def _laurel():
    return [(U(branch(-1), branch(1)), "main"), (star(0, 0.05, 0.38), "second")]


@charge("olive")
def _olive():
    return [(U(branch(-1, 0.85, 8), branch(1, 0.85, 8)), "main"), (affinity.scale(_tower()[0][0], 0.45, 0.45, origin=(0, 0)), "second")]


@charge("balance")
def _balance():
    pans = U(disc(-0.65, 0.12, 0.27).intersection(box(-1, 0.12, 1, 1)), disc(0.65, 0.12, 0.27).intersection(box(-1, 0.12, 1, 1)))
    g = U(box(-0.05, -0.75, 0.05, 0.7), box(-0.75, -0.55, 0.75, -0.47), bar((-0.65, -0.5), (-0.85, 0.12), 0.04), bar((-0.65, -0.5), (-0.45, 0.12), 0.04),
          bar((0.65, -0.5), (0.85, 0.12), 0.04), bar((0.65, -0.5), (0.45, 0.12), 0.04), pans, box(-0.35, 0.7, 0.35, 0.82), disc(0, -0.8, 0.09))
    return [(g, "main")]


@charge("dipper")
def _dipper():
    pts = [(-0.95, -0.15), (-0.6, -0.3), (-0.25, -0.22), (0.02, 0.0), (0.12, 0.42), (0.6, 0.5), (0.68, 0.05)]
    return [(U(*[star(x, y, 0.22 if k == 4 else 0.15) for k, (x, y) in enumerate(pts)]), "main")]


@charge("dipper_balance")
def _dipper_balance():
    d = affinity.translate(affinity.scale(_dipper()[0][0], 0.8, 0.6, origin=(0, 0)), 0, -0.62)
    b = affinity.translate(affinity.scale(_balance()[0][0], 0.6, 0.6, origin=(0, 0)), 0, 0.42)
    return [(d, "second"), (b, "main")]


@charge("halberds")
def _halberds():
    h = U(box(-0.04, -0.8, 0.04, 0.95), poly([(0.04, -0.7), (0.4, -0.85), (0.38, -0.45), (0.04, -0.5)]), poly([(-0.04, -0.75), (-0.18, -0.65), (-0.04, -0.58)]),
          poly([(-0.06, -0.8), (0, -1.0), (0.06, -0.8)]))
    return [(U(rot(h, 28), rot(mirror(h), -28)), "main")]


@charge("parasol")
def _parasol():
    top = disc(0, 0.05, 0.8).intersection(box(-1, -1, 1, 0.05)).difference(U(*[disc(x, 0.1, 0.13) for x in (-0.6, -0.2, 0.2, 0.6)]))
    g = U(top, box(-0.04, 0.05, 0.04, 0.9), poly([(-0.08, -0.75), (0, -0.98), (0.08, -0.75)]))
    fringe = U(*[box(x - 0.035, 0.05, x + 0.035, 0.22) for x in (-0.7, -0.45, -0.2, 0.2, 0.45, 0.7)])
    return [(g, "main"), (fringe, "second")]


@charge("parasol_peaks")
def _parasol_peaks():
    p = affinity.translate(affinity.scale(_parasol()[0][0], 0.75, 0.6, origin=(0, 0)), 0, -0.4)
    k = affinity.translate(affinity.scale(_peaks3()[0][0], 0.85, 0.45, origin=(0, 0)), 0, 0.6)
    return [(p, "main"), (k, "second")]


@charge("lotus")
def _lotus():
    petal = poly([(0, 0.5), (-0.28, 0.0), (0, -0.75), (0.28, 0.0)])
    g = U(petal, rot(petal, 38, (0, 0.5)), rot(petal, -38, (0, 0.5)), rot(petal, 72, (0, 0.5)), rot(petal, -72, (0, 0.5)), box(-0.8, 0.55, 0.8, 0.68))
    return [(g.intersection(box(-1, -1, 1, 0.7)), "main")]


@charge("wheel_lotus")
def _wheel_lotus():
    w = affinity.translate(affinity.scale(_dharma()[0][0], 0.55, 0.55, origin=(0, 0)), 0, -0.4)
    l = affinity.translate(affinity.scale(_lotus()[0][0], 0.7, 0.5, origin=(0, 0)), 0, 0.55)
    return [(w, "main"), (l, "second")]


@charge("terraces")
def _terraces():
    steps = U(*[box(-0.95 + k * 0.22, 0.7 - k * 0.3, 0.95 - k * 0.22, 0.9 - k * 0.3) for k in range(4)])
    s = affinity.translate(affinity.scale(_sun(16)[0][0], 0.42, 0.42, origin=(0, 0)), 0, -0.6)
    return [(steps, "second"), (s, "main")]


@charge("maces")
def _maces():
    m = U(box(-0.04, -0.5, 0.04, 0.95), star(0, -0.65, 0.3, 6, 0.6))
    return [(U(rot(m, 30), rot(mirror(m), -30)), "main")]


@charge("crown")
def _crown():
    g = U(box(-0.75, 0.2, 0.75, 0.55), poly([(-0.75, 0.2), (-0.85, -0.45), (-0.4, -0.05), (0, -0.65), (0.4, -0.05), (0.85, -0.45), (0.75, 0.2)]),
          disc(-0.85, -0.5, 0.1), disc(0, -0.72, 0.11), disc(0.85, -0.5, 0.1))
    return [(g, "main"), (disc(0, 0.37, 0.1), "second")]


@charge("crown_anchor")
def _crown_anchor():
    c = affinity.translate(affinity.scale(_crown()[0][0], 0.5, 0.5, origin=(0, 0)), 0, -0.68)
    a = affinity.translate(affinity.scale(_anchor()[0][0], 0.7, 0.7, origin=(0, 0)), 0, 0.28)
    return [(c, "second"), (a, "main")]


@charge("flower5")
def _flower5():
    petal = affinity.translate(affinity.scale(disc(0, 0, 1, 12), 0.25, 0.42), 0, -0.48)
    return [(U(*[rot(petal, k * 72) for k in range(5)]), "main"), (disc(0, 0, 0.2), "second")]


@charge("shipwheel")
def _shipwheel():
    g = U(ring(0, 0, 0.62, 0.12), disc(0, 0, 0.16), *[rot(box(-0.05, -0.98, 0.05, 0), k * 45) for k in range(8)],
          *[rot(disc(0, -0.92, 0.09), k * 45) for k in range(8)])
    return [(g, "main")]


@charge("ring")
def _ring():
    return [(ring(0, 0, 0.6, 0.22), "main")]


@charge("broken_ring")
def _broken_ring():
    r = ring(0, 0, 0.7, 0.2).difference(rot(box(-0.06, -1, 0.06, 1), 30))
    return [(r, "main"), (rot(box(-1, -0.1, 1, 0.1), -40), "second")]


@charge("rings3")
def _rings3():
    return [(U(ring(-0.38, 0.2, 0.42, 0.11), ring(0.38, 0.2, 0.42, 0.11), ring(0, -0.4, 0.42, 0.11)), "main")]


@charge("hexagon")
def _hexagon():
    h = poly([(math.cos(math.radians(30 + k * 60)) * 0.85, math.sin(math.radians(30 + k * 60)) * 0.85) for k in range(6)])
    return [(h.difference(h.buffer(-0.16)), "main"), (disc(0, 0, 0.25), "second")]


@charge("grid")
def _grid():
    cells = [box(-0.9 + c * 0.62, -0.9 + r * 0.62, -0.9 + c * 0.62 + 0.52, -0.9 + r * 0.62 + 0.52) for r in range(3) for c in range(3)]
    return [(U(*[x for k, x in enumerate(cells) if k != 5]), "main"), (cells[5], "second")]


@charge("chip")
def _chip():
    g = ring(0, 0, 0.85, 0.3).difference(U(*[rot(box(-0.08, -1, 0.08, -0.5), k * 45) for k in range(8)]))
    return [(U(g, ring(0, 0, 0.45, 0.06)), "main"), (star(0, 0, 0.3), "second")]


@charge("saltire_star")
def _saltire_star():
    s = U(rot(box(-0.13, -1, 0.13, 1), 45), rot(box(-0.13, -1, 0.13, 1), -45))
    return [(s, "main"), (disc(0, 0, 0.36), "second"), (star(0, 0.02, 0.26), "main")]


@charge("compass")
def _compass():
    pts = U(*[rot(poly([(0, -1), (0.14, -0.14), (0, 0), (-0.14, -0.14)]), k * 90) for k in range(4)],
            *[rot(poly([(0, -0.6), (0.09, -0.09), (0, 0), (-0.09, -0.09)]), k * 90 + 45) for k in range(4)])
    return [(pts, "main"), (ring(0, 0, 0.42, 0.06), "second")]


@charge("eye")
def _eye():
    outer = disc(0, 0.55, 0.95).intersection(disc(0, -0.55, 0.95))
    return [(outer.difference(disc(0, 0, 0.32)), "main"), (disc(0, 0, 0.18), "main")]


@charge("snowflake")
def _snowflake():
    arm = U(box(-0.05, -0.95, 0.05, 0), bar((0, -0.6), (-0.25, -0.82), 0.07), bar((0, -0.6), (0.25, -0.82), 0.07))
    return [(U(*[rot(arm, k * 60) for k in range(6)]), "main")]


@charge("axe")
def _axe():
    a = U(box(-0.05, -0.85, 0.05, 0.95), poly([(0.05, -0.75), (0.6, -0.95), (0.6, -0.15), (0.05, -0.35)]))
    return [(U(rot(a, 25), rot(mirror(a), -25)), "main")]


@charge("arrows")
def _arrows():
    a = U(box(-0.035, -0.7, 0.035, 0.95), poly([(-0.15, -0.65), (0, -1), (0.15, -0.65)]), poly([(-0.15, 0.95), (-0.04, 0.6), (-0.04, 0.95)]),
          poly([(0.15, 0.95), (0.04, 0.6), (0.04, 0.95)]))
    return [(U(rot(a, 30), rot(a, -30), a), "main")]


@charge("hammer_sickle")
def _hammer_sickle():
    sickle = arc(0.05, -0.05, 0.62, 200, 470, 0.14).union(bar((-0.35, 0.45), (-0.75, 0.85), 0.14))
    hammer = U(rot(box(-0.06, -0.55, 0.06, 0.85), 45), rot(box(-0.32, -0.75, 0.32, -0.5), 45))
    return [(U(sickle.intersection(disc(0, 0, 1.2)), hammer), "main")]


@charge("book_torch")
def _book_torch():
    book = U(poly([(-0.9, 0.35), (0, 0.5), (0, 0.85), (-0.9, 0.7)]), poly([(0.9, 0.35), (0, 0.5), (0, 0.85), (0.9, 0.7)]))
    t = affinity.translate(affinity.scale(U(*[g for g, _ in _torch()]), 0.6, 0.55, origin=(0, 0)), 0, -0.3)
    return [(book, "main"), (t, "second")]


@charge("caduceus")
def _caduceus():
    staff = U(box(-0.05, -0.75, 0.05, 0.95), disc(0, -0.82, 0.1))
    snake = U(*[arc(0, -0.45 + k * 0.4, 0.22, 200 if k % 2 == 0 else 20, 340 if k % 2 == 0 else 160, 0.08) for k in range(4)])
    wings = affinity.translate(affinity.scale(_wings()[0][0], 0.55, 0.45, origin=(0, 0)), 0, -0.65)
    return [(staff, "main"), (U(snake, wings), "second")]


@charge("hourglass_shield")
def _escutcheon():
    s = poly([(-0.7, -0.85), (0.7, -0.85), (0.7, 0.05), (0, 0.9), (-0.7, 0.05)])
    return [(s.difference(s.buffer(-0.14)), "main"), (star(0, -0.1, 0.38), "second")]


@charge("spearhead")
def _spearhead():
    g = U(poly([(0, -1), (0.45, -0.3), (0.2, -0.15), (0.14, 0.05), (0.1, 0.95), (-0.1, 0.95), (-0.14, 0.05), (-0.2, -0.15), (-0.45, -0.3)]))
    wings_ = U(poly([(0.14, 0.15), (0.55, 0.45), (0.45, 0.6), (0.1, 0.35)]), poly([(-0.14, 0.15), (-0.55, 0.45), (-0.45, 0.6), (-0.1, 0.35)]))
    return [(U(g, wings_), "main"), (box(-0.3, 0.02, 0.3, 0.12), "second")]


@charge("oak")
def _oak():
    leaf_ = poly([(0, -0.95), (0.2, -0.75), (0.32, -0.8), (0.3, -0.5), (0.45, -0.45), (0.3, -0.2), (0.42, -0.05), (0.15, 0.05), (0.05, 0.4),
                  (-0.05, 0.4), (-0.15, 0.05), (-0.42, -0.05), (-0.3, -0.2), (-0.45, -0.45), (-0.3, -0.5), (-0.32, -0.8), (-0.2, -0.75)])
    acorn = U(disc(0.42, 0.55, 0.16), box(0.27, 0.32, 0.57, 0.45).buffer(0.04))
    return [(U(rot(leaf_, -25), rot(leaf_, 25), bar((0, 0.3), (0, 0.9), 0.06)), "main"), (U(acorn, mirror(acorn)), "second")]


@charge("pickaxe_rifle")
def _pickaxe():
    p = U(box(-0.04, -0.6, 0.04, 0.95), arc(0, 0.3, 0.95, 230, 310, 0.12))
    return [(U(rot(p, 30), rot(mirror(_rifle()), -30)), "main")]


@charge("shield_sword")
def _shield_sword():
    sh = affinity.scale(poly([(-0.7, -0.75), (0.7, -0.75), (0.7, 0.1), (0, 0.85), (-0.7, 0.1)]), 0.85, 0.85, origin=(0, 0))
    sw = _sword()[0][0]
    return [(sh.difference(sh.buffer(-0.12)), "main"), (affinity.scale(sw, 0.9, 0.95, origin=(0, 0)), "second")]


@charge("drone")
def _drone():
    g = U(box(-0.25, -0.15, 0.25, 0.15).buffer(0.08), *[bar((0, 0), (x, y), 0.08) for x, y in ((-0.6, -0.6), (0.6, -0.6), (-0.6, 0.6), (0.6, 0.6))],
          *[ring(x, y, 0.3, 0.06) for x, y in ((-0.6, -0.6), (0.6, -0.6), (-0.6, 0.6), (0.6, 0.6))])
    return [(g, "main")]


@charge("submarine")
def _submarine():
    hull = affinity.scale(disc(0, 0, 1, 24), 0.95, 0.24)
    g = U(hull, box(-0.22, -0.55, 0.12, -0.12).buffer(0.04), box(-0.08, -0.85, -0.04, -0.55), poly([(0.85, -0.25), (1, -0.35), (1, 0.35), (0.85, 0.25)]))
    return [(g, "main"), (_waves()[0][0].intersection(box(-1, 0.45, 1, 1)), "second")]


# Ilmara (伊尔马拉岛): the Union's oars and the four states' devices, after src/lib/chargesOars.tsx

def _outline(d: str, w=48.0) -> Polygon:
    """An SVG path (M, L, H, V, C and Z, absolute) on a w×w box as a polygon in the unit box."""
    pts, x, y = [], 0.0, 0.0
    for cmd, args in re.findall(r"([MLHVC])([^MLHVCZ]*)", d):
        a = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", args)]
        if cmd == "C":
            for i in range(0, len(a), 6):
                x1, y1, x2, y2, x3, y3 = a[i:i + 6]
                for k in range(1, 9):
                    t = k / 8
                    u = 1 - t
                    pts.append((u ** 3 * x + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3,
                                u ** 3 * y + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y3))
                x, y = x3, y3
            continue
        for i in range(0, len(a), 2 if cmd in "ML" else 1):
            x, y = (a[i], a[i + 1]) if cmd in "ML" else (a[i], y) if cmd == "H" else (x, a[i])
            pts.append((x, y))
    return affinity.affine_transform(Polygon(pts).buffer(0), [2 / w, 0, 0, 2 / w, -1, -1])


def _px(g):
    """Geometry drawn on the 48×48 box of the site's charges, moved to the unit box."""
    return affinity.affine_transform(g, [1 / 24, 0, 0, 1 / 24, -1, -1])


@charge("union_oars")
def _union_oars():
    blade = affinity.translate(_outline(
        "M-0.5 -6.2V-10.1C-0.5 -10.9 -1.95 -11 -2.05 -12.2L-2.25 -15.6C-2.25 -16.7 -1.3 -17.2 0 -17.2C1.3 -17.2 2.25 -16.7 "
        "2.25 -15.6L2.05 -12.2C1.95 -11 0.5 -10.9 0.5 -10.1V-6.2Z", 34.4), 1, 1)
    blade = affinity.scale(blade, 1.3, 1, origin=(0, 0))  # a little broader than on the flag, to read at 22 pixels
    return [(U(*[rot(blade, k * 90) for k in range(4)]), "main"), (disc(0, 0, 0.29), "metal")]


def _pearls():
    return _px(U(*[disc(x, y, r) for x, y, r in ((9.6, 16.6, 2.5), (17, 13.2, 2.6), (24, 9.8, 2.9), (31, 13.2, 2.6), (38.4, 16.6, 2.5))]))


@charge("pearl_crown")
def _pearl_crown():
    body = _outline("M8.6 31L9.4 19.6L13.4 25.4L17 16.6L20.6 24.6L24 13.6L27.4 24.6L31 16.6L34.6 25.4L38.6 19.6L39.4 31Z")
    band = _px(box(8, 32.6, 40, 38.2).difference(U(disc(16, 35.4, 1.1), disc(24, 35.4, 1.1), disc(32, 35.4, 1.1))))
    return [(U(body, band, _pearls()), "main")]


@charge("crown_lighthouse")
def _crown_lighthouse():
    crown = affinity.translate(affinity.scale(_pearl_crown()[0][0], 0.62, 0.62, origin=(0, 0)), 0, -0.62)
    t, beams, bands = (g for g, _ in _lighthouse())
    tower = affinity.translate(affinity.scale(U(t.difference(bands), beams), 0.68, 0.68, origin=(0, 0)), 0, 0.4)
    return [(crown, "second"), (tower, "main")]


@charge("rowan")
def _rowan():
    stem = LineString([(0, 0.95), (0.03, 0.3), (0, -0.75)]).buffer(0.045)
    leaves = [leaf(sx * 0.36, 0.55 - k * 0.32, 0.33, 0.11, sx * 62) for k in range(4) for sx in (-1, 1)]
    berries = U(*[disc(x, y, 0.13) for x, y in ((0, -0.78), (-0.24, -0.7), (0.24, -0.7), (-0.13, -0.93), (0.13, -0.93))])
    return [(U(stem, *leaves), "main"), (berries, "second")]


@charge("heron")
def _heron():
    g = U(_outline("M33 9L44.5 11.4L33.6 13.2C33.4 15.6 31.4 16.8 30.4 18.6C28.8 21.6 32.6 23.6 31.6 28C30.8 31.6 27.4 33.4 23.6 33.6"
                   "C18.6 33.8 14 36.4 7 39.4C9.4 32.4 15 25.4 23.6 23.6C26.6 23 26.4 20.6 26.6 17.6C26.8 14.4 25.6 12 27.6 9.4C29 7.6 31.6 7.4 33 9Z"),
          _outline("M28.6 8.2L15.4 5.6L27.6 10.8Z"),
          _px(U(bar((24.6, 32), (24.6, 46), 1.7), bar((21, 32), (18.4, 38.4), 1.7), bar((18.4, 38.4), (23.4, 40.4), 1.6),
                bar((20.6, 46), (29.4, 46), 1.7))))
    return [(g, "main")]


@charge("windmill")
def _windmill():
    body = U(_outline("M18.4 44L21 23H27L29.6 44Z"), _outline("M20 23.6C20.6 19.4 22.2 17.4 24 17.4C25.8 17.4 27.4 19.4 28 23.6Z"),
             _px(U(box(12, 43.6, 36, 45.8), box(15.6, 32.4, 32.4, 34.1))))
    sail = U(box(23.1, 1.6, 24.9, 20), box(24.9, 2.6, 30, 15.8).difference(U(box(25.6, 6.6, 29, 7.6), box(25.6, 10.8, 29, 11.8))))
    return [(body, "main"), (_px(U(*[rot(sail, a, (24, 20)) for a in (24, 114, 204, 294)], disc(24, 20, 2))), "main")]


@charge("oath_hand")
def _oath_hand():
    def finger(x0, y0, x1, y1):
        w = (x1 - x0) / 2
        return LineString([(x0 + w, y0 + w), (x0 + w, y1)]).buffer(w)
    g = U(_px(U(finger(19.3, 3.6, 24.4, 27), finger(25, 5.4, 30.1, 27), finger(13.6, 18.4, 18.7, 27), finger(8.4, 20.6, 13.1, 28),
                box(12.6, 40.8, 31.2, 45.2))),
          _outline("M30.4 27.6L36.2 17.4C37.4 15.6 41.4 17.4 40.6 19.8L35.4 31.6Z"),
          _outline("M8.4 24.6H30.6L35.6 30.4C35.2 35.4 32.4 38.4 30.4 39.6H13.4C10.4 37.6 8.4 34 8.4 29.6Z"))
    return [(g, "main")]


@charge("canton_ring")
def _canton_ring():
    hand = affinity.scale(_oath_hand()[0][0], 0.6, 0.6, origin=(0, 0))
    return [(hand, "main"), (U(*[disc(0.86 * math.cos(math.radians(k * 360 / 14 - 90)), 0.86 * math.sin(math.radians(k * 360 / 14 - 90)), 0.1)
                                 for k in range(14)]), "main")]


@charge("skis")
def _skis():
    ski = U(bar((0, -0.8), (0, 0.95), 0.13), LineString([(0, -0.78), (0.03, -0.9), (0.12, -1)]).buffer(0.05), box(-0.11, 0.0, 0.11, 0.2))
    return [(U(rot(ski, 38), rot(mirror(ski), -38)), "main")]


def _falcon_geom():
    wing = _outline("M21.4 15.6C16.4 13.8 10.6 9.4 4.4 2.4C3 5.4 3 8.4 4.2 11L7.6 10.6C5.2 12.8 4.4 15.6 5 18.4L8.4 17.2C6.6 19.6 6.2 22.2 7 24.8"
                    "L10.2 23C9 25.4 9 27.8 10.2 30L13 27.4C12.4 29.6 12.8 31.6 14.2 33.2L16.6 29.8C16.6 31.4 17.2 32.8 18.2 33.8L21 27.6Z")
    legs = U(bar((21, 30.6), (16.8, 35.4), 1.8), bar((16.6, 35.6), (13.2, 36.2), 1.3), bar((16.6, 35.6), (14.4, 38.8), 1.3),
             bar((16.6, 35.6), (17.2, 39.2), 1.3), disc(19.4, 34.6, 1.3))
    legs = U(legs, affinity.scale(legs, -1, 1, origin=(24, 0)))
    head = U(disc(23.8, 9.2, 3.7), Polygon([(20.8, 7.4), (15.8, 9.2), (18.2, 10.4), (18.4, 12.2), (21, 11)]))
    return U(wing, mirror(wing), _outline("M24 12.4C27.6 14.6 28.4 22.6 26.8 30.4H21.2C19.6 22.6 20.4 14.6 24 12.4Z"),
             _outline("M21.6 30L18.4 41.6L21.6 40.2L24 44.6L26.4 40.2L29.6 41.6L26.4 30Z"), _px(U(legs, head.difference(disc(22.4, 8.8, 0.8)))))


@charge("falcon")
def _falcon():
    return [(_falcon_geom(), "main")]


@charge("falcon_anchor")
def _falcon_anchor():
    f = affinity.translate(affinity.scale(_falcon_geom(), 0.62, 0.62, origin=(0, 0)), 0, -0.5)
    a = affinity.translate(affinity.scale(_anchor()[0][0], 0.72, 0.72, origin=(0, 0)), 0, 0.42)
    return [(a, "second"), (f.buffer(0.05), "cut"), (f, "main")]


@charge("horseshoe")
def _horseshoe():
    shoe = arc(0, -0.08, 0.64, 128, 412, 0.32, 40)
    nails = U(*[disc(0.64 * math.cos(math.radians(a)), -0.08 + 0.64 * math.sin(math.radians(a)), 0.055) for a in (160, 195, 230, 310, 345, 380)])
    return [(shoe.difference(nails), "main")]


@charge("sea_mine")
def _sea_mine():
    horns = U(*[rot(U(bar((0, -0.5), (0, -0.84), 0.12), disc(0, -0.86, 0.1)), a) for a in range(0, 360, 45)])
    return [(U(disc(0, 0, 0.58), horns), "main"), (U(box(-0.58, -0.05, 0.58, 0.05), disc(0, 0, 0.17)), "second")]


# ---------------------------------------------------------------- what a force is → which charges may stand for it
# By arm (schema/enums.json force_arm), in the order they are tried: a force's arms are those its record states
# (`arms`) and those its type gives (`arms` on force_type's values). M314: until then these were patterns on names.

RULES: list[tuple[str, list[str]]] = [
    ("airborne", ["parachute_wings", "parachute"]),
    ("helicopter", ["rotor"]),
    ("drone", ["drone"]),
    ("space", ["rocket", "orbit"]),
    ("missile", ["missile", "rocket"]),
    ("air_defence", ["radar", "missile"]),
    ("air", ["wings", "wings_star", "aircraft"]),
    ("submarine", ["submarine"]),
    ("marines", ["anchor", "trident"]),
    ("amphibious", ["trident", "waves"]),
    ("coastal", ["lighthouse", "anchor", "waves"]),
    ("naval", ["anchor", "ship", "trident", "waves"]),
    ("armour", ["tank", "gauntlet", "tank_swords"]),
    ("artillery", ["cannon", "missile"]),
    ("engineers", ["castle", "bridge"]),
    ("signals", ["bolt", "radar"]),
    ("logistics", ["cog", "key"]),
    ("medical", ["caduceus"]),
    ("training", ["book_torch", "torch"]),
    ("special", ["dagger_bolt", "spearhead", "eye"]),
    ("mountain", ["edelweiss", "peak", "peaks3"]),
    ("arctic", ["snowflake", "peak"]),
    ("border", ["tower", "portcullis", "keys"]),
    ("sector", ["portcullis", "tower", "spearhead"]),
    ("security", ["balance", "keys", "torch"]),
    ("guard", ["castle", "helmet", "keys", "sword_wreath"]),
    ("peacekeeping", ["olive_globe", "olive"]),
    ("militia", ["rifles", "rifle_spade", "star_rifles", "pickaxe_rifle"]),
    ("mechanised", ["tank_swords", "rifles", "spearhead"]),
    ("infantry", ["swords", "rifles", "spearhead", "sword", "oak"]),
    ("command", ["swords", "shield_sword", "eagle", "oak", "arrows", "laurel"]),
]
FALLBACK = ["swords", "shield_sword", "spearhead", "laurel", "oak", "arrows", "eagle", "sword_wreath", "star_ring", "compass"]
TYPE = schema.names("force_type")
# a state's own symbols take the place of generic ones it would not use (no eagles in a theocracy, no swords on a
# commune's militia); `avoid` in the tradition lists them


# ---------------------------------------------------------------- outlines

def outline(kind: str) -> Polygon:
    if kind == "heater":
        pts = [(8, 8), (92, 8), (92, 56)] + [(50 + 42 * math.cos(math.radians(a)), 56 + 56 * math.sin(math.radians(a))) for a in range(0, 91, 10)]
        right = [(92, 8), (92, 56)] + [(50 + 42 * math.cos(math.radians(a)), 56 + 56 * math.sin(math.radians(a))) for a in range(0, 91, 10)]
        left = [(100 - x, y) for x, y in reversed(right)]
        return Polygon([(8, 8), *right, *left[1:]]).buffer(0)
    if kind == "roundel":
        return disc(50, 60, 47, 48)
    if kind == "octagon":
        return Polygon([(30, 8), (70, 8), (92, 30), (92, 90), (70, 112), (30, 112), (8, 90), (8, 30)])
    if kind == "tab":
        top = [(10 + k * 4, 20 - 14 * math.sin(math.pi * k / 20)) for k in range(21)]
        bot = [(90 - k * 4, 100 + 14 * math.sin(math.pi * k / 20)) for k in range(21)]
        return Polygon(top + bot)
    if kind == "gonfalon":
        return Polygon([(10, 8), (90, 8), (90, 86), (77, 112), (63, 92), (50, 112), (37, 92), (23, 112), (10, 86)])
    if kind == "pennant":
        return Polygon([(8, 12), (94, 60), (8, 108)])
    if kind == "square":
        return box(10, 12, 90, 108)
    if kind == "oval":
        return affinity.scale(disc(50, 60, 1, 32), 43, 52)
    if kind == "arch":
        return Polygon([(10, 112), (10, 45)] + [(50 + 40 * math.cos(math.radians(a)), 45 - 37 * math.sin(math.radians(a))) for a in range(180, -1, -10)] + [(90, 112)])
    if kind == "hexagon":
        return Polygon([(50 + 46 * math.cos(math.radians(90 + k * 60)), 60 + 52 * math.sin(math.radians(90 + k * 60))) for k in range(6)])
    if kind == "lozenge":
        return Polygon([(50, 6), (94, 60), (50, 114), (6, 60)])
    if kind == "french":
        return Polygon([(10, 8), (90, 8), (90, 82), (80, 100), (50, 112), (20, 100), (10, 82)]).buffer(2, join_style=1)
    raise ValueError(kind)


# where the charge sits, by outline: (x0, y0, x1, y1)
SAFE = {"heater": (24, 28, 76, 84), "roundel": (27, 37, 73, 83), "octagon": (24, 30, 76, 90), "tab": (24, 30, 76, 88),
        "gonfalon": (24, 26, 76, 80), "pennant": (16, 38, 58, 82), "square": (22, 26, 78, 90), "arch": (24, 36, 76, 96),
        "hexagon": (26, 32, 74, 88), "lozenge": (30, 38, 70, 82), "french": (24, 28, 76, 88), "oval": (24, 31, 76, 89)}
# where a number goes: (x, y, size)
NUMBER_AT = {"heater": (50, 22, 12), "roundel": (50, 89, 8), "octagon": (50, 24, 11), "tab": (50, 26, 11), "gonfalon": (50, 21, 11),
             "pennant": (60, 64, 10), "square": (50, 23, 12), "arch": (50, 32, 11), "hexagon": (50, 27, 11), "lozenge": (50, 34, 10),
             "french": (50, 22, 12), "oval": (50, 26, 11)}


# ---------------------------------------------------------------- colours

def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def luminance(h):
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


MIN_CONTRAST = 2.0


# ---------------------------------------------------------------- numbers

def roman(n):
    out = ""
    for v, s in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += s
            n -= v
    return out


HANZI_DIGITS = "〇一二三四五六七八九"


def hanzi(n):
    if n < 10:
        return HANZI_DIGITS[n]
    if n < 20:
        return "十" + (HANZI_DIGITS[n % 10] if n % 10 else "")
    if n < 100:
        return HANZI_DIGITS[n // 10] + "十" + (HANZI_DIGITS[n % 10] if n % 10 else "")
    return str(n)


def number_of(force: dict) -> int | None:
    """Its own number, as its record states it."""
    return force["force"].get("number")


# ---------------------------------------------------------------- composing a badge

def _h(*parts) -> int:
    return int(hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def fit(geoms, safe, scale=1.0):
    """Place a charge (unit-box geometries) in the safe box, keeping its proportions."""
    allg = unary_union([g for g, _ in geoms])
    x0, y0, x1, y1 = allg.bounds
    sx0, sy0, sx1, sy1 = safe
    s = min((sx1 - sx0) / (x1 - x0), (sy1 - sy0) / (y1 - y0)) * scale
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tx, ty = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    return [(affinity.translate(affinity.scale(g, s, s, origin=(cx, cy)), tx - cx, ty - cy), r) for g, r in geoms]


DIVISIONS = ("plain", "chief", "per_pale", "per_fess", "per_bend", "per_bend_sinister", "bordure", "chevron", "base", "pale")


def division(kind: str, shape: Polygon) -> Polygon | None:
    x0, y0, x1, y1 = shape.bounds
    w, h = x1 - x0, y1 - y0
    if kind == "plain":
        return None
    if kind == "chief":
        return box(x0, y0, x1, y0 + h * 0.2)
    if kind == "base":
        return box(x0, y1 - h * 0.22, x1, y1)
    if kind == "per_pale":
        return box(x0 + w / 2, y0, x1, y1)
    if kind == "per_fess":
        return box(x0, y0 + h / 2, x1, y1)
    if kind == "pale":
        return box(x0 + w * 0.34, y0, x1 - w * 0.34, y1)
    if kind == "per_bend":
        return Polygon([(x0, y0), (x1, y1), (x0, y1)])
    if kind == "per_bend_sinister":
        return Polygon([(x1, y0), (x1, y1), (x0, y1)])
    if kind == "bordure":
        return shape.difference(shape.buffer(-6.5))
    if kind == "chevron":
        return Polygon([(x0, y1 - h * 0.15), (50, y0 + h * 0.45), (x1, y1 - h * 0.15), (x1, y1), (50, y0 + h * 0.65), (x0, y1)])
    raise ValueError(kind)


def path(g) -> str:
    """SVG path data for a polygon or multipolygon (holes kept with evenodd)."""
    polys = [g] if isinstance(g, Polygon) else list(getattr(g, "geoms", []))
    out = []
    for p in polys:
        if not isinstance(p, Polygon) or p.is_empty:
            continue
        for r in [p.exterior, *p.interiors]:
            cs = list(r.coords)
            out.append("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in cs[:-1]) + "Z")
    return " ".join(out)


def _polys(g):
    if g.is_empty:
        return g
    if isinstance(g, (Polygon, MultiPolygon)):
        return g
    return unary_union([x for x in getattr(g, "geoms", []) if isinstance(x, (Polygon, MultiPolygon))])


class Badge:
    """One force's insignia: the layers as geometry (for the checks) and the SVG."""

    def __init__(self, fid):
        self.fid = fid
        self.layers: list[tuple[object, str]] = []  # (geometry, colour), drawn in order
        self.texts: list[str] = []
        self.shape: Polygon | None = None
        self.charge_geom = None
        self.charge_name = ""
        self.charge_colour = ""
        self.ground_colour = ""
        self.problems: list[str] = []

    def visible(self, region) -> dict[str, float]:
        """The colours showing in a region as drawn so far, and how much of each (the top layer wins)."""
        left, out = region, {}
        for g, c in reversed(self.layers):
            if left.is_empty:
                break
            hit = g.intersection(left)
            if hit.area > 0:
                out[c] = out.get(c, 0) + hit.area
                left = left.difference(g)
        return out

    def svg(self, size=None) -> str:
        body = "".join(f'<path d="{path(g)}" fill="{c}" fill-rule="evenodd"/>' for g, c in self.layers if not g.is_empty) + "".join(self.texts)
        dim = f' width="{size}" height="{size * H // W}"' if size else ""
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"{dim}>{body}</svg>'


def _tradition(trad: dict, st: str) -> dict:
    t = dict(trad.get("_default") or {})
    t.update(trad.get(st) or {})
    t["family"] = st
    return t


def family_of(f: dict) -> str:
    """The registry key of the tradition a force follows: its union's, for a union's joint force (whose card hangs
    in the member state where its staff sits), else its state's."""
    return f["force"].get("union") or f["state"]


def arms_of(f: dict) -> list[str]:
    """What kind of troops a force is: the arms its record states, then those its type gives."""
    stated = f["force"].get("arms") or []
    return [*stated, *[a for a in TYPE[f["subtype"]].get("arms") or [] if a not in stated]]


def _service_of(f: dict, by_id: dict) -> dict:
    """The level-1 force a force serves under (itself at level 1), or None at level 0."""
    chain, seen = [f], {f["id"]}
    while chain[-1]["force"].get("parent") in by_id and chain[-1]["force"]["parent"] not in seen:
        seen.add(chain[-1]["force"]["parent"])
        chain.append(by_id[chain[-1]["force"]["parent"]])
    return chain[-2] if len(chain) >= 2 else None


def candidates(f: dict, t: dict, record: dict) -> list[str]:
    """The charges a force's badge is chosen from. A record that settles it (`charge`) gives that one; else the
    charges its record offers (`charges`), then those of the tradition's and the common rules for its arms, until
    there are three, then the tradition's generic ones."""
    if record.get("charge"):
        return [record["charge"]]
    out: list[str] = list(record.get("charges") or [])
    have = set(arms_of(f))
    for arms, names in [*t.get("rules", []), *RULES]:
        if have & set([arms] if isinstance(arms, str) else arms):
            out += [n for n in names if n not in out]
        if len(out) >= 3:
            break
    out += [n for n in t.get("generic", FALLBACK) if n not in out]
    avoid = set(t.get("avoid") or [])
    return [n for n in out if n in C and n not in avoid] or ["star_ring"]


def main_tops(by_id: dict, fam: dict | None = None, trad: dict | None = None) -> dict[str, str]:
    """Each family's (state's) main top-level force: the one its tradition's `main` names, else its armed forces as a
    whole, else its largest, ties by id."""
    out: dict[str, str] = {}
    fam = fam or {k: e["state"] for k, e in by_id.items()}

    def rank(k):
        return (((trad or {}).get(fam[k]) or {}).get("main") == k, by_id[k]["subtype"] == "armed_forces", by_id[k]["force"]["strength"])
    for k in sorted(by_id):
        if by_id[k]["force"].get("parent"):
            continue
        cur = out.get(fam[k])
        if cur is None or rank(k) > rank(cur):
            out[fam[k]] = k
    return out


def band_of(svc: dict | None, t: dict) -> str | None:
    """The colour of the band a force's badge takes from the level-1 force it serves under: by that force's branch
    (the tradition's `services`), or where the tradition goes by kind of troops (`arm_bands`), by the first of its
    arms that has a colour."""
    if svc is None:
        return None
    if "arm_bands" in t:
        return next((t["arm_bands"][a] for a in arms_of(svc) if a in t["arm_bands"]), None)
    return (t.get("services") or {}).get(svc["force"]["branch"])


def compose(f: dict, by_id: dict, t: dict, taken: dict, used: dict, main_top: str | None = None, salt: int = 0,
            record: dict | None = None) -> Badge:
    """Build a force's badge. `taken` maps (parent, charge) to a sibling already using it and `used` counts the charges
    used in the state so far, both to keep siblings apart and a state varied."""
    fid, lv = f["id"], f["force"]["level"]
    b = Badge(fid)
    shp_kind = t.get("shape", "heater")
    shape = outline(shp_kind)
    b.shape = shape
    pal = t["colours"]
    field, alt, metal, light, dark = pal["field"], pal.get("alt", pal["dark"]), pal["metal"], pal["light"], pal["dark"]
    record = record or {}
    svc_colour = band_of(_service_of(f, by_id), t)
    # the field: level 0 the state's arms; below, the field varies with the force so siblings differ
    st = t.get("family", f["state"])
    if main_top is None:
        main_top = main_tops(by_id).get(st, fid)
    if lv == 0 and fid == main_top:
        div = t.get("arms_division", "plain")
        chosen = t.get("motif", ["star"])[0]
        taken[("top", st, "div", div)] = fid
        taken[("top", st, chosen)] = fid
    elif lv == 0:
        divs = [t.get("arms_division", "plain"), *[d for d in t.get("divisions", DIVISIONS) if d != t.get("arms_division", "plain")]]
        k = _h(fid, "div", salt) % len(divs)
        for step in range(len(divs)):
            div = divs[(k + step) % len(divs)]
            if ("top", st, "div", div) not in taken:
                break
        taken[("top", st, "div", div)] = fid
        cands = [*candidates(f, t, record), *t.get("motif", [])]
        chosen = next((n for n in cands if ("top", st, n) not in taken), cands[0])
        taken[("top", st, chosen)] = fid
    else:
        divs = [d for d in t.get("divisions", DIVISIONS)]
        parent = f["force"].get("parent")
        k = _h(fid, "div", salt) % len(divs)
        # siblings take different divisions where they can
        for step in range(len(divs)):
            d = divs[(k + step) % len(divs)]
            if (parent, "div", d) not in taken:
                break
        div = d
        taken[(parent, "div", div)] = fid
        if lv == 3 and parent in by_id:  # a regiment or battalion keeps its parent's field and adds a bend
            div = taken.get(("field", parent), div)
        taken[("field", fid)] = div
        cands = candidates(f, t, record)
        best, score = cands[0], None
        for i, name in enumerate(cands):
            s = (1000 if (parent, name) in taken else 0) + i * 2 + (_h(fid, name, salt) % 5)
            if score is None or s < score:
                best, score = name, s
        chosen = best
        taken[(parent, chosen)] = fid
    used[chosen] = used.get(chosen, 0) + 1
    b.charge_name = chosen

    # field layers (a roundel's field is its inner disc; the ring of text goes round it)
    area = disc(50, 60, 35, 48) if shp_kind == "roundel" else shape
    b.field = area
    ground = field if lv == 0 or not svc_colour or lv >= 2 else svc_colour
    b.layers.append((area, ground))
    over = division(div, area)
    second_field = alt if lv == 0 else (svc_colour if svc_colour and svc_colour != ground else alt)
    if contrast(second_field, ground) < 1.25:
        second_field = metal if contrast(metal, ground) >= 1.25 else light
    if over is not None:
        b.layers.append((over.intersection(area), second_field))
    if lv >= 1 and svc_colour and lv >= 2 and div != "chief":  # below a service, a chief band in its colour
        x0, y0, x1, y1 = area.bounds
        band = box(x0, y0, x1, y0 + (y1 - y0) * 0.16).intersection(area)
        b.layers.append((band, svc_colour))
        b.layers.append((box(x0, y0 + (y1 - y0) * 0.16, x1, y0 + (y1 - y0) * 0.16 + 1.6).intersection(area), light))
    if lv == 3:
        x0, y0, x1, y1 = area.bounds
        hh = y1 - y0
        bend = Polygon([(x0, y1 - hh * 0.24), (x1, y0 + hh * 0.38), (x1, y0 + hh * 0.47), (x0, y1 - hh * 0.15)]).intersection(area)
        b.layers.append((bend, metal if contrast(metal, ground) > contrast(light, ground) else light))

    # the charge, in whichever of metal, light and dark stands out best from what lies under it
    geoms = C[chosen]()
    safe = SAFE[shp_kind]
    n = number_of(f)
    numbered = n is not None and lv >= t.get("numbers_from", 2)
    if shp_kind == "roundel" and numbered:
        safe = (safe[0] + 3, safe[1] - 1, safe[2] - 3, 78)
    if (lv >= 2 or numbered) and shp_kind not in ("roundel",):
        safe = (safe[0] + 3, safe[1] + 6, safe[2] - 3, safe[3])
    placed = fit(geoms, safe, 0.98 if lv == 0 else 0.92)
    allg = unary_union([g for g, r in placed if r != "cut"])
    under = [(a, c) for c, a in b.visible(allg).items()]
    under_c = max(under)[1] if under else ground
    tones = [metal, light, dark]
    main_c = max(tones, key=lambda c: contrast(c, under_c))
    sec_c = max([c for c in tones if c != main_c], key=lambda c: contrast(c, main_c))
    if t.get("tones"):  # the tradition's own colours for a charge, wherever they stand out from the field
        first, second = (pal[k] for k in t["tones"])
        if contrast(first, under_c) >= MIN_CONTRAST:
            main_c = first
            sec_c = max([c for c in tones if c != main_c], key=lambda c: contrast(c, main_c))
        if second != main_c and contrast(second, under_c) >= MIN_CONTRAST:
            sec_c = second
    # a field divided under the charge: outline the charge (fimbriation) so it reads on every part of it
    parts = [(a, c) for a, c in under if a > 0.08 * allg.area]
    if len({c for _, c in parts}) > 1 or any(contrast(main_c, c) < MIN_CONTRAST for _, c in parts):
        fimb = max([dark, light], key=lambda c: contrast(c, main_c))
        b.layers.append((_polys(allg.buffer(1.3, join_style=1)), fimb))
        b.fimbriated = fimb
    for g, role in placed:
        g = _polys(g)
        if role == "cut":
            b.layers.append((g, under_c))
        else:
            b.layers.append((g, main_c if role == "main" else metal if role == "metal" else sec_c))
    b.charge_geom = allg
    b.charge_colour, b.ground_colour = main_c, under_c

    # a badge drawn again because it came out the same as another's gets one to three pips at its foot
    if salt >= 4:
        k = salt - 3
        row = lambda y: unary_union([disc(50 + (i - (k - 1) / 2) * 6, y, 2.0, 12) for i in range(k)])  # noqa: E731
        inside = shape.buffer(-(rim_w_of(lv) + 1.5))
        if shp_kind == "roundel":  # above the charge, below the ring (the number's disc is at the foot)
            pips = row(31)
        else:  # the lowest row that fits inside the outline and clear of the charge
            pips = None
            x0, y0, x1, y1 = shape.bounds
            y = y1 - 4
            while y > y0 + 20:
                r = row(y)
                if r.within(inside) and not r.intersects(allg.buffer(1.5)):
                    pips = r
                    break
                y -= 1
        if pips is not None:
            b.pips = pips
            b.layers.append((pips, metal if contrast(metal, ground) > 1.5 else light))

    # the outline's rim
    rim_c = t.get("rim") or (metal if lv <= 1 else dark)
    rim_w = rim_w_of(lv)
    b.layers.append((shape.difference(shape.buffer(-rim_w)), rim_c))

    # the number
    if numbered:
        x, y, size = NUMBER_AT[shp_kind]
        style = t.get("numerals", "roman")
        s = hanzi(n) if style == "hanzi" else roman(n) if style == "roman" and n < 40 else str(n)
        if style == "hanzi":
            size *= 0.9
        num_ground = svc_colour if (svc_colour and lv >= 2 and div != "chief") else ground
        nc = max([metal, light, dark], key=lambda c: contrast(c, num_ground))
        font = "Noto Serif SC, Songti SC, serif" if style == "hanzi" else "Georgia, 'Times New Roman', serif"
        if shp_kind == "roundel":
            half = max(0, len(s) - 2) * size * 0.3  # a third figure widens the disc into a pill
            d = disc(x, y - size * 0.35, size * 0.75)
            b.layers.append((U(affinity.translate(d, -half), affinity.translate(d, half)).convex_hull, metal))
            nc = max([field, dark, light], key=lambda c: contrast(c, metal))
        else:
            # the number's box: where it crosses more than one colour, or one it does not stand out on, a plaque
            wbox = len(s) * size * (0.95 if style == "hanzi" else 0.62) / 2 + 1.5
            tb = box(x - wbox, y - size * 0.8, x + wbox, y + size * 0.15)
            vis = b.visible(tb)
            cols = [c for c, a in vis.items() if a > 0.08 * tb.area]
            if len(cols) > 1 or (cols and contrast(nc, cols[0]) < 3):
                plaque = tb.buffer(1.2, join_style=1)
                b.layers.append((plaque, dark))
                b.layers.append((plaque.exterior.buffer(0.5), metal))
                nc = max([metal, light], key=lambda c: contrast(c, dark))
        b.texts.append(f'<text x="{x}" y="{y:.1f}" font-family="{font}" font-size="{size:.1f}" font-weight="700" fill="{nc}" text-anchor="middle">{s}</text>')
        b.number = s
    # the roundel's ring of text
    if shp_kind == "roundel":
        inner = disc(50, 60, 35, 48)
        rim_i = next(i for i, (g, c) in enumerate(b.layers) if g.equals(shape.difference(shape.buffer(-rim_w))))
        b.layers.insert(rim_i, (shape.difference(inner), t.get("ring_colour", dark)))
        if t.get("ring_mark"):  # the family's own device at the foot of the ring, on a small disc of the field's colour
            b.layers.append((disc(50, 100.6, 6.6), rim_c))
            b.layers.append((disc(50, 100.6, 5.8), field))
            for g, role in fit(C[t["ring_mark"]](), (45, 95.6, 55, 105.6)):
                b.layers.append((_polys(g), metal if role == "metal" else light))
        lang = t.get("ring_lang", "en")
        names = [f["names"]["zh"]] if lang == "zh" else [f["names"]["en"].upper(), re.sub(r"\s*\(.*?\)|,.*$", "", f["names"]["en"]).upper(),
                                                          re.sub(r"\s+OF THE .*$|\s+OF .*$", "", f["names"]["en"].upper())]
        name = names[0]
        per = 1.0 if lang == "zh" else 0.62
        size = top_size = 7.0
        arc_len, ring_path = math.pi * 37.6 * (200 / 360), "M12.4,60 A37.6,37.6 0 0 1 87.6,60"
        if span := t.get("ring_span"):  # a longer arc, and the letters' true width (small capitals of a bold serif, spaced)
            a = math.radians(span / 2)
            dx, y0 = 37.6 * math.sin(a), 60 - 37.6 * math.cos(a)
            arc_len, per, top_size = 2 * 37.6 * a, 0.8, 6.0  # clear of the broad rim of a top-level badge
            ring_path = f"M{50 - dx:.1f},{y0:.1f} A37.6,37.6 0 {int(span > 180)} 1 {50 + dx:.1f},{y0:.1f}"
        for name in names:
            size = top_size
            while size > 4.6 and len(name) * size * per > arc_len:
                size -= 0.2
            if len(name) * size * per <= arc_len:
                break
        if len(name) * size * per <= arc_len:
            rc = max([metal, light, dark], key=lambda c: contrast(c, t.get("ring_colour", dark)))
            pid = f"r{fid[-6:]}"
            b.texts.insert(0, f'<defs><path id="{pid}" d="{ring_path}"/></defs>'
                              f'<text font-family="Georgia, serif" font-size="{size:.1f}" font-weight="700" fill="{rc}" letter-spacing="0.4" text-anchor="middle">'
                              f'<textPath href="#{pid}" startOffset="50%">{_esc(name)}</textPath></text>')
    return b


def rim_w_of(lv: int) -> float:
    return {0: 4.5, 1: 3.5, 2: 2.6, 3: 1.8}[min(lv, 3)]


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def check(badges: dict[str, Badge], by_id: dict, fam: dict | None = None) -> list[str]:
    """The checks the user asked for: none alike, nothing outside its outline, colours that stand apart, variety."""
    errs = []
    seen: dict[str, str] = {}
    for fid, b in badges.items():
        s = b.svg()
        if s in seen:
            errs.append(f"{fid}: insignia identical to {seen[s]}'s")
        seen[s] = fid
        if getattr(b, "pips", None) is not None and not b.pips.within(b.shape.buffer(-1.5)):
            errs.append(f"{fid}: insignia pips reach outside its outline")
        if b.charge_geom is not None and not b.charge_geom.within(b.shape.buffer(-1.5)):
            errs.append(f"{fid}: insignia charge {b.charge_name} reaches outside its outline")
        edge = getattr(b, "fimbriated", None)
        if contrast(b.charge_colour, edge or b.ground_colour) < MIN_CONTRAST:
            errs.append(f"{fid}: insignia charge {b.charge_name} too close in colour to its field ({b.charge_colour} on {b.ground_colour})")
        if b.charge_geom is not None:
            x0, y0, x1, y1 = b.charge_geom.bounds
            share = max(b.charge_geom.convex_hull.area, 0.6 * (x1 - x0) * (y1 - y0)) / getattr(b, "field", b.shape).area
            if share < 0.07:
                errs.append(f"{fid}: insignia charge {b.charge_name} too small ({share:.0%} of the badge)")
    by_state: dict[str, list[str]] = {}
    for fid, b in badges.items():
        by_state.setdefault((fam or {}).get(fid, by_id[fid]["state"]), []).append(b.charge_name)
    for st, names in by_state.items():
        if len(names) >= 8:
            top, n = max(((x, names.count(x)) for x in sorted(set(names))), key=lambda p: p[1])
            if n / len(names) > 0.4:
                errs.append(f"{st}: insignia: {n} of its {len(names)} forces carry {top}; vary them")
    # siblings never share a charge unless their numbers tell them apart
    kids: dict[str, list[str]] = {}
    for fid in badges:
        kids.setdefault(by_id[fid]["force"].get("parent") or "", []).append(fid)
    for p, ks in kids.items():
        if not p:
            continue
        for i, a in enumerate(ks):
            for c in ks[i + 1:]:
                if badges[a].charge_name == badges[c].charge_name and not (getattr(badges[a], "number", None) and getattr(badges[c], "number", None)):
                    errs.append(f"{a} / {c}: sibling insignia carry the same {badges[a].charge_name} and no number to tell them apart")
    return errs


def registry_errors(world, entities: dict) -> list[str]:
    """M314: the registry is keyed by what the cards' definition knows, and the charges drawn here are the charges
    the definition lists: a band by a branch (`services`) or an arm (`arm_bands`), a rule by an arm, the main force
    by the id of a top-level force of that family, a key by the id of a state or a union that has forces."""
    trad = yaml.safe_load(REGISTRY.read_text(encoding="utf-8")) or {}
    forces = {k: e for k, e in entities.items() if e.get("kind") == "force"}
    arms, branches, charges = set(schema.values("force_arm")), set(schema.values("force_branch")), set(schema.values("insignia_charge"))
    out = [f"atlas/insignia.py draws {n}, which schema/enums.json insignia_charge does not list" for n in sorted(set(C) - charges)]
    out += [f"schema/enums.json insignia_charge lists {n}, which atlas/insignia.py does not draw" for n in sorted(charges - set(C))]
    out += [f"atlas/insignia.py RULES: {a} is not an arm (schema/enums.json force_arm)" for a, _ in RULES if a not in arms]
    for name, row in TYPE.items():
        out += [f"schema/enums.json force_type.{name}: arms lists {a}, which is not an arm" for a in row.get("arms") or [] if a not in arms]
    families = {family_of(e) for e in forces.values()}
    for key, t in trad.items():
        where = f"world/registry/insignia.yaml: {key}"
        if key != "_default" and key not in families:
            out.append(f"{where} is not a state or a union that has forces")
        for k in ("also", "match"):
            if k in t:
                out.append(f"{where}: `{k}` is not read from M314: a union's joint force says `union` on its record, and its tradition is keyed by the union's id")
        if "services" in t and "arm_bands" in t:
            out.append(f"{where}: bands go by branch (services) or by arm (arm_bands), not both")
        out += [f"{where}: services is keyed by branch (schema/enums.json force_branch), not {b!r}: a pattern on names is not read from M314"
                for b in t.get("services") or {} if b not in branches]
        out += [f"{where}: arm_bands is keyed by arm (schema/enums.json force_arm), not {a!r}" for a in t.get("arm_bands") or {} if a not in arms]
        for rule in t.get("rules") or []:
            keys = rule[0] if isinstance(rule[0], list) else [rule[0]]
            if any(a not in arms for a in keys) or not isinstance(rule[1], list):
                out.append(f"{where}: rule {rule[0]!r}: a rule is [arm, [charges]] or [[arm, arm], [charges]] (schema/enums.json force_arm); "
                           f"a force whose charge is settled says `charge` on its own record, and a pattern on names is not read from M314")
        for k in ("motif", "generic", "avoid", "ring_mark"):
            vs = t.get(k) or []
            out += [f"{where}: {k} names {n}, which is not a charge" for n in ([vs] if isinstance(vs, str) else vs) if n not in C]
        if "main" in t and not (t["main"] in forces and not forces[t["main"]]["force"].get("parent") and family_of(forces[t["main"]]) == key):
            out.append(f"{where}: main is the id of a top-level force of this family (a pattern on names is not read from M314)")
    return out


def build(entities: dict, out: Path | None = None, records: list[dict] | None = None) -> list[str]:
    """Draw every force's insignia; write public/insignia/<id>.svg when `out` is given and set each force's `image`.
    `records` are the forces' source records (world.forces), for what only the insignia step reads of them: `charge`
    and `charges`. Returns the problems the checks found."""
    trad = yaml.safe_load(REGISTRY.read_text(encoding="utf-8")) or {}
    forces = {k: e for k, e in entities.items() if e.get("kind") == "force"}
    record = {r.get("id"): r for r in records or []}
    # parents before children, in a stable order, so a battalion finds its parent's field
    fam = {k: family_of(e) for k, e in forces.items()}
    tops = main_tops(forces, fam, trad)
    order = sorted(forces, key=lambda k: (fam[k], forces[k]["force"]["level"], tops.get(fam[k]) != k,
                                          forces[k]["force"].get("parent") or "", k))
    badges: dict[str, Badge] = {}
    drawn: set[str] = set()
    taken: dict = {}
    used: dict[str, dict] = {}
    errs = []
    for fid in order:
        f = forces[fid]
        t = _tradition(trad, fam[fid])
        if "colours" not in t:
            msg = f"{fam[fid]}: no insignia tradition in world/registry/insignia.yaml"
            if msg not in errs:
                errs.append(msg)
            continue
        try:
            # a badge that came out the same as one already drawn is drawn again with another salt (M266 review)
            for salt in range(8):
                b = compose(f, forces, t, dict(taken), used.setdefault(fam[fid], {}), tops.get(fam[fid]), salt, record.get(fid))
                if b.svg() not in drawn:
                    break
            b = compose(f, forces, t, taken, {}, tops.get(fam[fid]), salt, record.get(fid))  # the same badge, its choices recorded in `taken`
            badges[fid] = b
            drawn.add(b.svg())
        except Exception as ex:  # noqa: BLE001  a broken charge should name its force, not stop the build
            errs.append(f"{fid}: insignia could not be drawn ({ex!r})")
    errs += check(badges, forces, fam)
    if out is not None:
        d = out / "insignia"
        d.mkdir(parents=True, exist_ok=True)
        keep = set()
        for fid, b in badges.items():
            p = d / f"{fid}.svg"
            s = b.svg()
            if not p.exists() or p.read_text(encoding="utf-8") != s:
                p.write_text(s, encoding="utf-8")
            keep.add(p.name)
        for p in d.glob("*.svg"):
            if p.name not in keep:
                p.unlink()
    for fid in badges:
        entities[fid]["image"] = f"insignia/{fid}.svg"
    return errs
