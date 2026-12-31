"""How a state's city is split into its districts and counties (wards): each grows over the city's land from its seed
and the places its card names (M275), until every one has the area its card gives. Used by region._wards."""
from __future__ import annotations

import heapq
import math
from collections import deque

import numpy as np
from .grid import hypot

SIDES = ((-1, 0), (1, 0), (0, -1), (0, 1))
RING = ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1))
EVEN = 0.02  # border land is traded until two neighbours are this close in how full they are
DONE = 0.08  # and no ward is further than this from its area
SWEEPS = 400
SHUT_IN = 0.2  # a ward with less than this share of its area may take even the ground another's place stands on


def _keeps_whole(lab: list, y: int, x: int, o: int) -> bool:
    """Whether a pixel can leave ward o without cutting it in two: the ward's pixels beside it hang together round it."""
    ring = [lab[y + a][x + b] == o for a, b in RING]
    runs = sum(ring[k] and not (ring[(k + 1) % 8] and ring[(k + 2) % 8]) for k in range(1, 8, 2))
    return runs <= 1


def grow(land: np.ndarray, dist: list[np.ndarray], points: list[list[tuple[int, int]]], want: list[float], first: list[int]) -> np.ndarray:
    """The ward of every pixel of a city, -2 off its land. land has a border of False round it.

    dist[j] is each pixel's distance from ward j's points, points[j] its seed and then the pixels it should hold,
    want[j] its area in pixels. The wards in `first` (the town's districts) grow before the rest (its counties), so
    a county never runs through the town. A ward is one piece wherever the land is; a place it cannot reach over
    free land for most of its own area is left to whoever holds the ground there."""
    n, h, w = len(want), *land.shape
    lab, have = np.where(land, -1, -2).tolist(), [0] * n
    near, edge, held, seats = [d.tolist() for d in dist], [[] for _ in range(n)], set(), set()

    def take(j: int, y: int, x: int) -> None:
        lab[y][x] = j
        have[j] += 1
        for a, b in SIDES:
            if lab[y + a][x + b] == -1:
                heapq.heappush(edge[j], (near[j][y + a][x + b], y + a, x + b))

    def free_near(y: int, x: int):
        seen, q = {(y, x)}, deque([(y, x)])
        while q:
            y, x = q.popleft()
            if lab[y][x] == -1:
                return y, x
            for a, b in SIDES:
                z = (y + a, x + b)
                if z not in seen and lab[z[0]][z[1]] != -2:
                    seen.add(z)
                    q.append(z)
        return None

    def path(j: int, goal: tuple[int, int], limit: float):
        """The fewest free pixels that join ward j to the goal, or None beyond the limit."""
        if lab[goal[0]][goal[1]] != -1:
            return None
        back, q = {goal: None}, deque([(goal, 0)])
        while q:
            z, k = q.popleft()
            if k > limit:
                return None
            for a, b in SIDES:
                t = (z[0] + a, z[1] + b)
                if lab[t[0]][t[1]] == j:
                    out = [z]
                    while back[out[-1]] is not None:
                        out.append(back[out[-1]])
                    return out
                if lab[t[0]][t[1]] == -1 and t not in back:
                    back[t] = z
                    q.append((t, k + 1))
        return None

    def spread(group: list[int], share: float = 1.0) -> None:
        """The wards take the free land nearest them, the emptiest first, up to this share of their areas."""
        q = [(have[j] / want[j], j) for j in group]
        heapq.heapify(q)
        while q:
            _, j = heapq.heappop(q)
            while have[j] < share * want[j] and edge[j]:
                _, y, x = heapq.heappop(edge[j])
                if lab[y][x] == -1:
                    take(j, y, x)
                    heapq.heappush(q, (have[j] / want[j], j))
                    break

    for j in sorted(range(n), key=lambda j: (want[j], j)):  # every ward has a foothold before any spreads
        if z := free_near(*points[j][0]):
            take(j, *z)
            seats.add(z)
            if j in first:  # and a town's district room to stand in at once, or the next ones' would shut it in
                spread([j], SHUT_IN)

    reach = [(math.dist(z, points[j][0]) / math.sqrt(want[j]), j, z) for j in range(n) for z in points[j][1:]]
    for _, j, z in sorted(reach):  # each reaches its other places, the nearer first
        if lab[z[0]][z[1]] == j:
            held.add(z)
        elif got := path(j, z, want[j] - have[j]):
            for y, x in got:
                take(j, y, x)
            held.add(z)
    spread(first)
    spread([j for j in range(n) if j not in first])
    left = [(y, x) for y in range(h) for x in range(w) if lab[y][x] == -1]
    while left:  # land left over: to the ward beside it with the most room
        rest = []
        for y, x in left:
            beside = {lab[y + a][x + b] for a, b in SIDES} - {-1, -2}
            if beside:
                j = min(beside, key=lambda j: (have[j] / want[j], j))
                lab[y][x] = j
                have[j] += 1
            else:
                rest.append((y, x))
        if len(rest) == len(left):  # islands with no ward on them, the largest first: each to the nearest with room
            free = set(rest)
            isles = []
            while free:
                isle, q = [], [free.pop()]
                while q:
                    y, x = q.pop()
                    isle.append((y, x))
                    for a, b in SIDES:
                        if (y + a, x + b) in free:
                            free.remove((y + a, x + b))
                            q.append((y + a, x + b))
                isles.append(isle)
            for isle in sorted(isles, key=lambda i: (-len(i), min(i))):
                away = [min(near[j][y][x] for y, x in isle) for j in range(n)]
                # a district of the town takes no island: that is a county's
                counties = [j for j in range(n) if j not in first] or list(range(n))
                room = [j for j in counties if have[j] + 0.5 * len(isle) <= want[j]]
                j = min(room or counties, key=lambda j: (away[j], j))
                for y, x in isle:
                    lab[y][x] = j
                have[j] += len(isle)
            break
        left = rest
    for sweep in range(SWEEPS):  # wards trade border pixels until their areas are even, never one a place stands on
        now, border, moved = np.array(lab), set(), 0
        for shift in SIDES:
            beside = np.roll(now, shift, (0, 1))
            border |= set(zip(*(v.tolist() for v in np.nonzero((now >= 0) & (beside >= 0) & (now != beside))), strict=True))
        for y, x in sorted(border, key=lambda p: ((p[0] * 7919 + p[1] * 104729 + sweep * 31) % 10007, p)):
            o = lab[y][x]
            if have[o] < 2 or (y, x) in seats:
                continue
            # the ground under a place is given up only to a ward that is shut in with less than half its area
            takers = [j for j in {lab[y + a][x + b] for a, b in SIDES} - {-2, o}
                      if (have[j] + 1) / want[j] < have[o] / want[o] - EVEN and ((y, x) not in held or have[j] < SHUT_IN * want[j])]
            if takers and _keeps_whole(lab, y, x, o):
                j = min(takers, key=lambda j: (have[j] / want[j] + EVEN * (near[j][y][x] - near[o][y][x]), j))
                lab[y][x] = j
                have[o] -= 1
                have[j] += 1
                moved += 1
        if not moved or max(abs(have[j] / want[j] - 1) for j in range(n)) < DONE:
            break
    return np.array(lab)


def _along(px, py, a, b):
    """Distance of points from the segment a–b."""
    vx, vy = b[0] - a[0], b[1] - a[1]
    size = vx * vx + vy * vy
    t = np.clip(((px - a[0]) * vx + (py - a[1]) * vy) / size, 0, 1) if size else 0.0
    return hypot(px - a[0] - t * vx, py - a[1] - t * vy)


def _joined(points: list[tuple[float, float]], limit: float) -> list[tuple]:
    """The points and the lines that join each to its nearest, as segments, lines over the limit left out."""
    out, done = [(p, p) for p in points], {0}
    while len(done) < len(points):
        d, i, j = min((math.dist(points[i], points[j]), i, j) for i in done for j in range(len(points)) if j not in done)
        done.add(j)
        if 0 < d <= limit:
            out.append((points[i], points[j]))
    return out


def split(land: np.ndarray, xs: np.ndarray, ys: np.ndarray, wx: np.ndarray, wy: np.ndarray, points: list[list[tuple[float, float]]],
          areas: list[float]) -> np.ndarray:
    """Each pixel's ward (-1 off the city): `points` in the grid's kilometres, `areas` in any unit. wx, wy are the
    pixels' wandering coordinates: away from its points a ward's border follows them, so it does not run straight."""
    from scipy import ndimage  # noqa: PLC0415
    iy, ix = np.nonzero(land)
    y0, x0 = iy.min() - 1, ix.min() - 1
    city = np.zeros((iy.max() - y0 + 2, ix.max() - x0 + 2), bool)
    city[iy - y0, ix - x0] = True
    onto = ndimage.distance_transform_edt(~city, return_distances=False, return_indices=True)
    piece, _ = ndimage.label(city)
    size = np.bincount(piece.ravel())
    size[0] = 0
    res = float(xs[1] - xs[0])
    px, py, qx, qy = xs[ix], ys[iy], wx[iy, ix], wy[iy, ix]
    want = np.maximum(np.array(areas, float) / sum(areas) * len(iy), 1.0)
    radius = np.sqrt(want / math.pi) * res

    first = [j for j in range(len(want)) if radius[j] <= 2.2 * radius.min()]

    def seat(p, need, town):
        """The seed's pixel, on the nearest piece of the city's land that can hold a fair share of the ward: a county
        is not planted on an islet off its coast."""
        fit = size >= min(0.5 * need, size.max())
        if fit[piece[(z := pixel(p))]]:
            return z
        near = ndimage.distance_transform_edt(~fit[piece], return_distances=False, return_indices=True)
        to = int(near[0][z]), int(near[1][z])
        # but a town on a small island keeps its districts there
        return z if town and math.dist(z, to) > 3 * math.sqrt(need / math.pi) else to

    def pixel(p):
        y = min(max(int(round((p[1] - ys[0]) / res)) - y0, 0), city.shape[0] - 1)
        x = min(max(int(round((p[0] - xs[0]) / res)) - x0, 0), city.shape[1] - 1)
        return int(onto[0][y, x]), int(onto[1][y, x])

    dist = []
    for r, pts in zip(radius, points, strict=True):
        parts = _joined(pts, 2.2 * r)
        true = np.min([_along(px, py, a, b) for a, b in parts], axis=0)
        wander = np.min([_along(qx, qy, a, b) for a, b in parts], axis=0)
        t = np.clip(true / (r + 1), 0, 1)
        d = np.full(city.shape, 1e9)
        d[iy - y0, ix - x0] = true * (1 - t) + wander * t
        dist.append(d)
    held = [list(dict.fromkeys([seat(pts[0], want[j], j in first), *(pixel(p) for p in pts[1:])])) for j, pts in enumerate(points)]
    got = grow(city, dist, held, want.tolist(), first)
    out = np.full(land.shape, -1)
    out[iy, ix] = got[iy - y0, ix - x0]
    return out
