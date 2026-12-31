"""Area-constrained partitioning of land into administrative divisions.

Each division grows from an anchor point; an additively weighted power diagram is
balanced iteratively until every division matches its target area, then cleaned
so that every division is a single contiguous region.
"""
from __future__ import annotations

import heapq
import math

import numpy as np
from scipy import ndimage

from .noise import value_noise
from .grid import hypot


def _nearest(D, w, best, lab, v):
    """argmin over seeds of D - w (first seed on ties), one seed row at a time into preallocated buffers."""
    np.subtract(D[0], w[0], out=best)
    lab.fill(0)
    for j in range(1, len(D)):
        np.subtract(D[j], w[j], out=v)
        m = v < best
        best[m] = v[m]
        lab[m] = j
    return lab


def _balance(px, py, seeds, targets, cell, w, iters):
    D = (px[None, :] - seeds[:, 0, None]) ** 2 + (py[None, :] - seeds[:, 1, None]) ** 2
    best, v, lab = np.empty(len(px)), np.empty(len(px)), np.empty(len(px), np.intp)
    for it in range(iters):
        _nearest(D, w, best, lab, v)
        area = np.bincount(lab, minlength=len(seeds)) * cell
        w = w + 0.8 * (targets - area) * (0.993 ** it + 0.05)
    return _nearest(D, w, best, lab, v).copy(), w


def _overland(out, hole):
    """Holes filled from their labelled land neighbours inward, so a fragment never goes to a division
    across a strait; what no land path reaches is left in `hole`."""
    lab, _ = ndimage.label(hole)
    for sl in ndimage.find_objects(lab):
        win = tuple(slice(max(s.start - 1, 0), s.stop + 1) for s in sl)
        sub, h = out[win], hole[win].copy()
        ny, nx = sub.shape
        while h.any():
            left = int(h.sum())
            for dy, dx in _SHIFTS:
                nb = np.full(sub.shape, -1)
                nb[max(dy, 0): ny + min(dy, 0), max(dx, 0): nx + min(dx, 0)] = \
                    sub[max(-dy, 0): ny + min(-dy, 0), max(-dx, 0): nx + min(-dx, 0)]
                take = h & (nb >= 0)
                sub[take] = nb[take]
                h &= ~take
            if int(h.sum()) == left:
                break
        hole[win] &= h


_FOOTHOLD_PX = 2  # a piece this close to another division's land borders it, though a strait a pixel wide parts them


def _contiguous(labels: np.ndarray, mask: np.ndarray, overland: bool = False, home=None) -> np.ndarray:
    """Each label cut to its largest piece and its offshore islands; land-locked fragments go to the
    nearest labelled pixel, or with `overland` to the labelled land they border. With `home`
    (a pixel (row, col) per label), a label keeps one piece on each landmass instead: the one
    holding its home pixel on its own, the largest on the others (an archipelago district keeps
    a strip of the mainland coast)."""
    out = labels.copy()
    boxes = ndimage.find_objects(out + 1)
    land = ndimage.label(mask)[0] if home is not None else None
    for v in np.unique(out[mask]):
        box = boxes[v]
        comp, n = ndimage.label(out[box] == v)
        if n > 1:
            sizes = np.bincount(comp.ravel())
            if home is None:
                keep = {1 + int(np.argmax(sizes[1:]))}
            else:
                mass = np.zeros(n + 1, int)
                mass[comp.ravel()] = land[box].ravel()
                hy, hx = int(home[v][0]) - box[0].start, int(home[v][1]) - box[1].start
                hk = int(comp[hy, hx]) if 0 <= hy < comp.shape[0] and 0 <= hx < comp.shape[1] else 0
                keep, seen = set(), set()
                for k in ([hk] if hk else []) + list(np.argsort(-sizes[1:], kind="stable") + 1):
                    if mass[k] not in seen:
                        keep.add(int(k))
                        seen.add(mass[k])
            for k, sl in enumerate(ndimage.find_objects(comp), start=1):
                if k in keep:
                    continue
                at = [b.start + s.start for b, s in zip(box, sl)]
                win = tuple(slice(max(a - 1, 0), min(a + (s.stop - s.start) + 1, size)) for a, s, size in zip(at, sl, out.shape))
                piece = np.zeros([w.stop - w.start for w in win], bool)
                piece[tuple(slice(a - w.start, a - w.start + s.stop - s.start) for a, w, s in zip(at, win, sl))] = comp[sl] == k
                ring = ndimage.binary_dilation(piece) & ~piece
                # offshore islands stay with their division; only land-locked fragments are reassigned
                if (labels[win][ring] >= 0).any():
                    out[win][piece] = -1
    hole = mask & (out < 0)
    if overland and hole.any():
        _overland(out, hole)
    if hole.any():
        valid = mask & (out >= 0)
        _, (iy, ix) = ndimage.distance_transform_edt(~valid, return_indices=True)
        out[hole] = out[iy, ix][hole]
    out[~mask] = -1
    return out


_SHIFTS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _tolerance(targets, cell, tolerance):
    """Relative area tolerance per division: no tighter than one pixel, which a small division can't split."""
    return np.maximum(tolerance, cell / np.asarray(targets, float))


def _boundary(grid, mask):
    """Land pixels with a land neighbour of another label; neighbours as np.roll gives them (wrapping at the edges)."""
    out = np.zeros(grid.shape, bool)
    for dy, dx in _SHIFTS:
        nb = np.roll(grid, (dy, dx), axis=(0, 1))
        out |= mask & (grid >= 0) & (nb >= 0) & (nb != grid)
    return out


# Pixels only change on a boundary, which moves at most one pixel per step, so between two clean-ups
# (every 8 steps) every trade happens within this many pixels of the boundary at the last clean-up.
_BAND = 8


def _refine(grid, mask, targets, cell, tolerance, seed=0, iters=1200, frozen=None, keep=None, home=None):
    """Trade boundary pixels from oversized to undersized neighbours until areas match.

    A pixel goes to whichever neighbour is shorter of its target, so a small division at its target
    can be eaten by a large neighbour far short of its own, or pass pixels on and drift; divisions
    in `frozen` (a boolean per label) take pixels only while under their target and give them only
    while over it, so they never pass pixels on; pixels in `keep` never move. With `home`, clean-up
    is _contiguous overland around each label's home pixel."""
    rng = np.random.default_rng(seed)
    n = len(targets)
    overland = home is not None
    grid = grid.copy()
    ny, nx = grid.shape
    tol = _tolerance(targets, cell, tolerance * 0.8)
    # divisions with no land neighbour (whole islands) can't trade pixels, so they don't hold up the loop
    trading = np.zeros(n, bool)
    trading[grid[_boundary(grid, mask)]] = True
    if not trading.any():
        return _contiguous(grid, mask, overland, home)
    band = None
    for it in range(iters):
        if band is None:
            near = _boundary(grid, mask)
            for _ in range(_BAND):
                near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
            band = np.flatnonzero(near)
            by, bx = np.divmod(band, nx)
            nbs = [((by - dy) % ny) * nx + (bx - dx) % nx for dy, dx in _SHIFTS]
            inside = mask.ravel()[band] if keep is None else mask.ravel()[band] & ~keep.ravel()[band]
            flat = grid.ravel()
            pixels = np.bincount(grid[mask], minlength=n)
            clean = True
        area = pixels * cell
        if (np.abs(area - targets) / targets / tol)[trading].max() <= 1:
            # trading can cut a neck, and clean-up then hands the far side to a neighbour
            if clean or not overland:
                break
            grid = _contiguous(grid, mask, overland, home)
            band = None
            continue
        clean = False
        surplus = (area - targets) / cell
        g0 = flat[band]
        best_gain = np.zeros(len(band))
        dest = np.full(len(band), -1)
        for nbi in nbs:
            nb = flat[nbi]
            ok = inside & (g0 >= 0) & (nb >= 0) & (nb != g0)
            src, dst = np.where(g0 >= 0, g0, 0), np.where(nb >= 0, nb, 0)
            gain = surplus[src] - surplus[dst]
            if frozen is not None:
                # a frozen division trades only its own surplus or shortfall, however short its partner is
                gain = np.where(frozen[src], np.minimum(gain, surplus[src]), gain)
                gain = np.where(frozen[dst], np.minimum(gain, -surplus[dst]), gain)
            gain = np.where(ok, gain, 0)
            take = gain > best_gain
            best_gain[take], dest[take] = gain[take], nb[take]
        cand = best_gain > 0.5
        if not cand.any():
            break
        src, to = g0[cand], dest[cand]
        pair = src * n + to
        counts = np.bincount(pair, minlength=n * n)
        # move about half the pairwise imbalance per step, spread over the shared boundary and
        # split among each label's trading partners so a label between two donors doesn't overshoot
        linked = counts.reshape(n, n) > 0
        partners = np.maximum((linked | linked.T).sum(axis=1), 1)
        share = np.maximum(partners[src], partners[to])
        prob = np.minimum(1.0, best_gain[cand] / (2.0 * counts[pair] * share))
        move = rng.random(prob.shape) < prob
        flat[band[cand][move]] = to[move]
        pixels += np.bincount(to[move], minlength=n) - np.bincount(src[move], minlength=n)
        if it % 8 == 7:
            grid = _contiguous(grid, mask, overland, home)
            band = None
    return _contiguous(grid, mask, overland, home)


def _fit_islands(grid, mask, sea, targets, cell, seed=0):
    """Grow or erode the coast of divisions that own whole islands until they match their target.

    Such a division has no land neighbour to trade pixels with, so its area is set by the coastline.
    Growth only takes sea pixels at least two pixels away from any other land.
    """
    rng = np.random.default_rng(seed)
    grid, mask, sea = grid.copy(), mask.copy(), sea.copy()
    steps = 50
    for k in range(len(targets)):
        own = grid == k
        if not own.any():
            continue
        # the coast moves at most a pixel per step, so a window this much wider than the division holds all of it
        box = ndimage.find_objects(own.view(np.int8))[0]
        win = tuple(slice(max(s.start - steps - 6, 0), s.stop + steps + 6) for s in box)
        g, m, sw, own = grid[win], mask[win], sea[win], own[win]
        if (g[ndimage.binary_dilation(own) & ~own] >= 0).any():
            continue
        edge = [w.start == 0 for w in win], [w.stop >= size for w, size in zip(win, grid.shape)]
        for _ in range(steps):
            diff = int(round(targets[k] / cell)) - int(own.sum())
            if diff == 0:
                break
            if diff > 0:
                foreign = ndimage.binary_dilation(~sw & ~own, iterations=2)
                ring = ndimage.binary_dilation(own) & sw & ~foreign
                # no growth onto the frame's edge
                if edge[0][0]:
                    ring[0, :] = False
                if edge[1][0]:
                    ring[-1, :] = False
                if edge[0][1]:
                    ring[:, 0] = False
                if edge[1][1]:
                    ring[:, -1] = False
            else:
                ring = own & ~ndimage.binary_erosion(own)
            ys, xs = np.nonzero(ring)
            if not len(ys):
                break
            pick = rng.permutation(len(ys))[: min(abs(diff), max(1, len(ys) // 3))]
            g[ys[pick], xs[pick]] = k if diff > 0 else -1
            m[ys[pick], xs[pick]] = diff > 0
            sw[ys[pick], xs[pick]] = diff < 0
            own = g == k
    return grid, mask


# Under `anchored`, divisions smaller than this share of the whole are grown from their seed first.
_CARVE_SHARE = 0.05
# No real border is a circle, but a carved division is the pixels nearest its seed: a disc. Smooth noise at
# the division's own size (standard deviation this share of its radius) bends the outline so it wanders
# like a real border while staying compact. (Bending the weighted diagram the same way, M110, threw whole
# islands and districts off their areas, so the diagram's borders keep only the territory-wide warp.)
_CARVE_WARP = 0.4


def _claimed(comp, main, pts, res):
    """The islands (components of `comp` other than `main`) within 2 km of the points pts."""
    _, (jy, jx) = ndimage.distance_transform_edt((comp == 0) | (comp == main), return_indices=True)
    ids = set()
    for x, y in pts:
        iy, ix = min(max(int(y / res), 0), comp.shape[0] - 1), min(max(int(x / res), 0), comp.shape[1] - 1)
        if math.hypot(jy[iy, ix] - iy, jx[iy, ix] - ix) * res <= 2:
            ids.add(int(comp[jy[iy, ix], jx[iy, ix]]))
    return np.isin(comp, list(ids))


def _carve(free, mask, wx, wy, seed, n_px, res):
    """A compact region of the n_px pixels of `free` nearest `seed` (or the nearest free pixel), across
    straits too, so a city on an island takes the islets around it. Distances are in a half-warped
    plane, so the edge wanders like a diagram edge. The region is made to survive _contiguous as it
    is: a detached piece that touches other land (across a fjord) would go to a neighbour, so it is
    left out, and a pocket of free land it encloses would come to it, so it is taken in; the
    nearest pixels make up the rest."""
    ny, nx = free.shape
    iy, ix = min(max(int(seed[1] / res), 0), ny - 1), min(max(int(seed[0] / res), 0), nx - 1)
    if not free[iy, ix]:
        _, (jy, jx) = ndimage.distance_transform_edt(~free, return_indices=True)
        iy, ix = int(jy[iy, ix]), int(jx[iy, ix])
    r = int(4 * math.sqrt(n_px / math.pi)) + 8
    win = (slice(max(iy - r, 0), min(iy + r + 1, ny)), slice(max(ix - r, 0), min(ix + r + 1, nx)))
    f, m = free[win], mask[win]
    cy, cx = iy - win[0].start, ix - win[1].start
    # half the warp: the full warp is as large as a small division's radius and grows it arms
    yy, xx = np.mgrid[win]
    hx, hy = 0.5 * (wx[win] + (xx + 0.5) * res), 0.5 * (wy[win] + (yy + 0.5) * res)
    rk = math.sqrt(n_px / math.pi) * res
    ext = (f.shape[1] * res, f.shape[0] * res)
    key = (int(seed[0] * 977) * 31 + int(seed[1] * 613)) % 1000003
    hx = hx + _CARVE_WARP * rk * value_noise(key, 0.9 * rk, 2, 0.5, ext, f.shape)
    hy = hy + _CARVE_WARP * rk * value_noise(key + 1, 0.9 * rk, 2, 0.5, ext, f.shape)
    d2 = (hx - hx[cy, cx]) ** 2 + (hy - hy[cy, cx]) ** 2
    d2[cy, cx] = -1.0
    # only the seed's own landmass and islets that lie wholly in the window and are wholly free
    lc, _ = ndimage.label(m)
    edge = np.unique(np.concatenate([lc[0], lc[-1], lc[:, 0], lc[:, -1]]))
    taken = np.unique(lc[m & ~f])
    islet = np.ones(int(lc.max()) + 1, bool)
    islet[edge], islet[taken], islet[0] = False, False, False
    islet[lc[cy, cx]] = True
    ys, xs = np.nonzero(f & islet[lc])
    order = np.argsort(d2[ys, xs], kind="stable")
    ys, xs = ys[order], xs[order]
    ok = np.ones(len(ys), bool)
    extra = np.zeros(f.shape, bool)
    for _ in range(20):
        near = np.flatnonzero(ok & ~extra[ys, xs])[: max(n_px - int(extra.sum()), 0)]
        own = extra.copy()
        own[ys[near], xs[near]] = True
        changed = False
        comp, n = ndimage.label(own)
        if n > 1:
            main = comp[cy, cx]
            bad = np.unique(comp[own & ndimage.binary_dilation(m & ~own)])
            bad = bad[(bad > 0) & (bad != main)]
            if len(bad):
                ok &= ~np.isin(comp[ys, xs], bad)
                extra &= ~np.isin(comp, bad)
                own &= ~np.isin(comp, bad)
                changed = True
        rest, _ = ndimage.label(f & ~own)
        outside = np.unique(np.concatenate([rest[0], rest[-1], rest[:, 0], rest[:, -1]]))
        sizes = np.bincount(rest.ravel())
        pockets = np.unique(rest[ndimage.binary_dilation(own) & f & ~own])
        pockets = pockets[(pockets > 0) & ~np.isin(pockets, outside) & (sizes[pockets] <= n_px // 2)]
        if len(pockets):
            extra |= np.isin(rest, pockets)
            changed = True
        if not changed:
            break
    out = np.zeros(free.shape, bool)
    out[win] = own
    return out


def _onto(points, mask, res, min_px):
    """Points moved, when they lie outside mask, to the nearest pixel of a piece of it of at least
    min_px[i] pixels (not a rock in the harbour)."""
    points = np.array(points, float)
    comp, _ = ndimage.label(mask)
    sizes = np.bincount(comp.ravel())
    for s, need in zip(points, min_px):
        iy, ix = min(max(int(s[1] / res), 0), mask.shape[0] - 1), min(max(int(s[0] / res), 0), mask.shape[1] - 1)
        if mask[iy, ix]:
            continue
        big = sizes >= min(need, sizes[1:].max())
        big[0] = False
        _, (jy, jx) = ndimage.distance_transform_edt(~big[comp], return_indices=True)
        s[:] = (jx[iy, ix] + 0.5) * res, (jy[iy, ix] + 0.5) * res
    return points


def _scaled(px, py, seeds, targets, cell, v, iters):
    """Multiplicatively weighted Voronoi: each pixel goes to the seed with the least distance / v,
    v scaled until every cell covers its target. A seed always lies in its own cell."""
    D = np.sqrt((px[None, :] - seeds[:, 0, None]) ** 2 + (py[None, :] - seeds[:, 1, None]) ** 2)
    best, t, lab = np.empty(len(px)), np.empty(len(px)), np.empty(len(px), np.intp)

    def nearest():
        np.divide(D[0], v[0], out=best)
        lab.fill(0)
        for j in range(1, len(D)):
            np.divide(D[j], v[j], out=t)
            m = t < best
            best[m] = t[m]
            lab[m] = j
        return lab

    for _ in range(iters):
        area = np.bincount(nearest(), minlength=len(seeds)) * cell
        v = v * np.clip(np.sqrt(targets / np.maximum(area, cell)), 0.85, 1.15)
    return nearest().copy(), v


def _settle_islands(px, py, lab, comp, islands, seeds, v, targets, cell, need, claimed):
    """Owners for the pixels on islands (comp in `islands`). An island claimed by a division
    (claimed[comp] >= 0) is its own. A division whose seed is on an island can only grow by islands,
    so then each takes its nearest islands until it has its `need`; then, largest first, each other
    island goes whole to the division that has most of it in `lab`, else the nearest (distance / v)
    that still has room for it, so that every division keeps a tenth of its target for the land
    around its seed. Returns (pixels on islands, their owners)."""
    on = islands[comp]
    u, inv = np.unique(comp[on], return_inverse=True)
    n = np.bincount(inv)
    size = n * cell
    k_div = len(seeds)
    share = np.bincount(inv * k_div + lab[on], minlength=len(n) * k_div).reshape(len(n), k_div)
    cx, cy = np.bincount(inv, px[on]) / n, np.bincount(inv, py[on]) / n
    dist = hypot(cx[:, None] - seeds[None, :, 0], cy[:, None] - seeds[None, :, 1])
    owner = claimed[u].copy()
    held = np.bincount(owner[owner >= 0], size[owner >= 0], minlength=k_div)
    room = 0.9 * np.asarray(targets, float) - held
    need = np.array(need, float) - held
    for j in np.argsort(-need, kind="stable"):
        for k in np.argsort(dist[:, j], kind="stable"):
            if need[j] <= 0:
                break
            if owner[k] < 0 and size[k] <= need[j] + 0.01 * targets[j]:
                owner[k], need[j], room[j] = j, need[j] - size[k], room[j] - size[k]
    d = dist / v[None, :]
    for k in np.argsort(-n, kind="stable"):
        if owner[k] >= 0:
            continue
        pref = np.lexsort((d[k], -share[k]))
        fit = pref[room[pref] >= n[k] * cell]
        owner[k] = fit[0] if len(fit) else int(np.argmax(room))
        room[owner[k]] -= n[k] * cell
    return on, owner[inv]


def _zone_take(free, seed, n_px, res):
    """The n_px pixels of `free` (a zone) nearest the seed along the zone itself, so a zone that bends
    round a bay is taken from the seed's end rather than in pieces across the water."""
    ny, nx = free.shape
    iy, ix = min(max(int(seed[1] / res), 0), ny - 1), min(max(int(seed[0] / res), 0), nx - 1)
    if not free[iy, ix]:
        _, (jy, jx) = ndimage.distance_transform_edt(~free, return_indices=True)
        iy, ix = int(jy[iy, ix]), int(jx[iy, ix])
    if free.sum() <= n_px:
        return free.copy()
    dist = {(iy, ix): 0.0}
    heap, out = [(0.0, iy, ix)], np.zeros(free.shape, bool)
    taken = 0
    while heap and taken < n_px:
        d, y, x = heapq.heappop(heap)
        if out[y, x] or d > dist[(y, x)]:
            continue
        out[y, x] = True
        taken += 1
        for dy, dx, step in ((-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                             (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < ny and 0 <= xx < nx and free[yy, xx] and not out[yy, xx] and d + step < dist.get((yy, xx), 1e30):
                dist[(yy, xx)] = d + step
                heapq.heappush(heap, (d + step, yy, xx))
    return out


def partition(mask, wx, wy, seeds, targets, cell, tolerance=0.01, rounds=16, sea=None, anchored=False, claims=None,
              claims_first=False, zones=None):
    """Label mask so that label i covers ~targets[i] km².

    Returns (raster with -1 outside the mask, relative errors, mask). Divisions that own whole
    islands get their coastline adjusted into `sea` (default: everything outside the mask), so the
    returned mask can differ slightly from the input.

    With `anchored`, divisions stay around their seeds, for sizes too unequal for a power diagram,
    whose large cells swallow small cells' seeds and push those divisions elsewhere: seeds offshore
    (a port's anchor in its harbour) move to the nearest sizeable land; the small divisions (under
    _CARVE_SHARE of the whole) are grown outward from their seed first, smallest first, and trade
    only their own surplus or shortfall afterwards; the rest are a multiplicatively weighted Voronoi
    diagram of their seeds, in which every seed lies in its own cell, and an island with no seed on
    it goes whole to the nearest division with room for it (_settle_islands), or to the division
    that claims it: claims[i] lists points (x, y) on the islands division i is to have. Clean-up
    keeps each division's piece around its seed and hands fragments to the land they border.
    Grown divisions take only the islets nearest their seed, unless `claims_first`: then each takes
    its claimed islands whole before growing, and does not grow if its seed is on one of them.
    zones[i], (mask, whole) or None: with `anchored`, a division with a zone (any but the largest,
    which takes what is left) is grown too, first taking the part of its zone nearest its seed, up to
    its target, smallest division first; it grows beyond the zone only if the zone is too small. A
    whole zone is taken entire, after the others, and its division does not grow beyond it.
    """
    seeds = np.array(seeds, float)
    targets = np.asarray(targets, float)
    targets = targets * mask.sum() * cell / targets.sum()
    fixed = np.full(mask.shape, -1)
    carved = np.zeros(len(seeds), bool)
    res = math.sqrt(cell)
    if anchored:
        seeds = _onto(seeds, mask, res, targets / cell / 4)
        free = mask.copy()
        zoned = [zones is not None and zones[i] is not None for i in range(len(seeds))]
        order = [i for i in np.argsort(targets, kind="stable")[:-1] if targets[i] < _CARVE_SHARE * targets.sum() or zoned[i]]
        n_px = {i: int(round(targets[i] / cell)) for i in order}
        grow = dict.fromkeys(order, True)
        if claims_first and claims is not None:
            comp0, _ = ndimage.label(mask)
            main0 = int(np.argmax(np.bincount(comp0.ravel())[1:])) + 1
            # every claim is settled before any division grows, so none grows over another's island
            for i in order:
                if claims[i]:
                    own = _claimed(comp0, main0, claims[i], res) & free
                    fixed[own] = i
                    free &= ~own
                    n_px[i] -= int(own.sum())
                    sy, sx = min(max(int(seeds[i][1] / res), 0), mask.shape[0] - 1), min(max(int(seeds[i][0] / res), 0), mask.shape[1] - 1)
                    grow[i] = n_px[i] > 0 and not own[sy, sx]
        for whole in (False, True):
            for i in order:
                if zoned[i] and zones[i][1] == whole and grow[i]:
                    own = free & zones[i][0] if whole else _zone_take(free & zones[i][0], seeds[i], n_px[i], res)
                    fixed[own] = i
                    free &= ~own
                    n_px[i] -= int(own.sum())
                    grow[i] = not whole and n_px[i] > 0.01 * targets[i] / cell
        for i in order:
            if grow[i]:
                piece = _carve(free, mask, wx, wy, seeds[i], n_px[i], res)
                fixed[piece] = i
                free &= ~piece
            carved[i] = True
    home = None
    if anchored:
        home = np.array([(min(int(y / res), mask.shape[0] - 1), min(int(x / res), mask.shape[1] - 1)) for x, y in seeds])
        for i in np.flatnonzero(carved):
            if fixed[tuple(home[i])] != i:
                home[i] = np.argwhere(fixed == i)[0]
    big = np.flatnonzero(~carved)
    idx = np.flatnonzero(mask & (fixed < 0))
    px, py = wx.ravel()[idx], wy.ravel()[idx]
    w = np.sqrt(targets[big]) if anchored else np.zeros(len(big))
    if anchored:
        comp, n_comp = ndimage.label(mask)
        sizes = np.bincount(comp.ravel())
        islands = np.ones(n_comp + 1, bool)
        islands[0] = False
        main = np.argmax(sizes[1:]) + 1
        islands[main] = False
        at = comp[home[:, 0], home[:, 1]]
        islands[at] = False
        # what a division whose seed is on an island lacks beyond its share of that island
        need = np.where(at != main, targets - sizes[at] * cell / np.bincount(at)[at], 0.0)
        claimed = np.full(n_comp + 1, -1)
        if claims is not None:
            pos = {i: j for j, i in enumerate(big)}
            _, (jy, jx) = ndimage.distance_transform_edt(~islands[comp], return_indices=True)
            for i, pts in enumerate(claims):
                for x, y in pts:
                    iy, ix = min(max(int(y / res), 0), mask.shape[0] - 1), min(max(int(x / res), 0), mask.shape[1] - 1)
                    # a point off this mask's islands (another city's island) claims nothing
                    if i in pos and math.hypot(jy[iy, ix] - iy, jx[iy, ix] - ix) * res <= 2:
                        claimed[comp[jy[iy, ix], jx[iy, ix]]] = pos[i]
        comp = comp.ravel()[idx]
        # islands are settled once, after a first diagram, since whole islands flipping between
        # divisions from round to round never settle; the rounds balance the rest of the land
        lab0, w = _scaled(px, py, seeds[big], targets[big], cell, w, 200)
        on, owner = _settle_islands(px, py, lab0, comp, islands, seeds[big], w, targets[big], cell, need[big], claimed)
        lab0[on] = owner
        rest = ~on
        goal = np.maximum(targets[big] - np.bincount(lab0[on], minlength=len(big)) * cell, 0.05 * targets[big])
    tol = _tolerance(targets, cell, tolerance)
    best, best_err = None, None
    for rnd in range(rounds):
        if anchored:
            goal *= rest.sum() * cell / goal.sum()
            lab = lab0.copy()
            lab[rest], w = _scaled(px[rest], py[rest], seeds[big], goal, cell, w, 200 if rnd == 0 else 40)
        else:
            lab, w = _balance(px, py, seeds[big], targets[big], cell, w, 500 if rnd == 0 else 120)
        grid = fixed.ravel().copy()
        grid[idx] = big[lab]
        grid = _contiguous(grid.reshape(mask.shape), mask, anchored, home)
        area = np.bincount(grid[mask], minlength=len(seeds)) * cell
        err = np.abs(area - targets) / targets
        if best_err is None or (err / tol).max() < (best_err / tol).max():
            best, best_err = grid, err
        if (err / tol).max() <= 1:
            break
        if anchored:
            # _scaled meets its goals before clean-up; aim off by what clean-up moved
            goal = np.maximum(goal + 0.7 * (targets[big] - area[big]), 0.05 * targets[big])
        else:
            w = w + 0.8 * (targets[big] - area[big])
    if (best_err / tol).max() > 1:
        sea = ~mask if sea is None else sea
        for _ in range(4):
            best, mask = _fit_islands(best, mask, sea & ~mask, targets, cell)
            targets = targets * mask.sum() * cell / targets.sum()
        (y0, y1), (x0, x1) = [(max(int(a.min()) - 1, 0), int(a.max()) + 2) for a in np.nonzero(mask)]
        win = (slice(y0, y1), slice(x0, x1))
        keep = None
        if anchored:
            # trading goes round a disc of a quarter of each division's equivalent radius around its seed
            keep = np.zeros(mask.shape, bool)
            for i in big:
                (hx, hy), r = seeds[i], 0.25 * math.sqrt(targets[i] / math.pi)
                ys = slice(max(int((hy - r) / res), 0), min(int((hy + r) / res) + 1, mask.shape[0]))
                xs = slice(max(int((hx - r) / res), 0), min(int((hx + r) / res) + 1, mask.shape[1]))
                yy, xx = np.mgrid[ys, xs]
                disc = ((xx + 0.5) * res - hx) ** 2 + ((yy + 0.5) * res - hy) ** 2 <= r * r
                keep[ys, xs] |= disc & (best[ys, xs] == i)
            keep = keep[win]
        best[win] = _refine(best[win], mask[win], targets, cell, tolerance, frozen=carved if anchored else None, keep=keep,
                            home=None if home is None else home - (y0, x0))
        best_err = np.abs(np.bincount(best[mask], minlength=len(seeds)) * cell - targets) / targets
    return best, best_err, mask


def drop_footholds(city_r: np.ndarray, dist_r: np.ndarray, district_city, city_home=None, dist_home=None,
                   claimed=()) -> tuple[np.ndarray, np.ndarray]:
    """M237: the last pass after the cities and their districts are laid out: a piece of a city beside another city's
    land (within _FOOTHOLD_PX), other than its largest and the one holding its seat (city_home, a (row, col) per
    city), goes to that neighbour, and to the neighbour's nearest district; the same for districts within a city
    (dist_home). Only such pieces change, so the rest of the layout stays as it was. An island the layout gives a
    district by name (layout.islands; `claimed` holds a (row, col) on each) is no foothold, however near the
    neighbour's coast it lies."""
    city_r, dist_r = city_r.copy(), dist_r.copy()
    district_city = np.asarray(district_city)
    named = np.zeros(city_r.shape, bool)
    for y, x in claimed:
        named[max(y - _FOOTHOLD_PX, 0):y + _FOOTHOLD_PX + 1, max(x - _FOOTHOLD_PX, 0):x + _FOOTHOLD_PX + 1] = True

    def keep(comp, sizes, home):
        main = {1 + int(np.argmax(sizes[1:]))}
        if home is not None:
            y, x = home
            if 0 <= y < comp.shape[0] and 0 <= x < comp.shape[1] and comp[y, x]:
                main.add(int(comp[y, x]))
        return main

    for ci in np.unique(city_r[city_r >= 0]):
        comp, n = ndimage.label(city_r == ci)
        if n < 2:
            continue
        sizes = np.bincount(comp.ravel())
        main = keep(comp, sizes, None if city_home is None else city_home[ci])
        for k in range(1, n + 1):
            if k in main:
                continue
            piece = comp == k
            if (piece & named).any():
                continue
            # a piece holding most of one of the city's districts is that district's land, not a foothold
            here = dist_r[piece]
            own = np.flatnonzero(district_city == ci)
            if any((here == d).sum() * 2 > (dist_r == d).sum() for d in own if (dist_r == d).any()):
                continue
            near = ndimage.binary_dilation(piece, iterations=_FOOTHOLD_PX) & ~piece
            nb = city_r[near]
            nb = nb[(nb >= 0) & (nb != ci)]
            if not nb.size:
                continue
            to = int(np.bincount(nb).argmax())
            theirs = (city_r == to) & ~piece & (dist_r >= 0)
            if not theirs.any():
                continue
            city_r[piece] = to
            _, (iy, ix) = ndimage.distance_transform_edt(~theirs, return_indices=True)
            dist_r[piece] = dist_r[iy, ix][piece]
    # the same within each city: a district's stray piece beside a sibling district goes to that sibling
    for d in np.unique(dist_r[dist_r >= 0]):
        comp, n = ndimage.label(dist_r == d)
        if n < 2:
            continue
        sizes = np.bincount(comp.ravel())
        main = keep(comp, sizes, None if dist_home is None else dist_home[d])
        for k in range(1, n + 1):
            if k in main:
                continue
            piece = comp == k
            if (piece & named).any():
                continue
            near = ndimage.binary_dilation(piece, iterations=_FOOTHOLD_PX) & ~piece
            nb = dist_r[near]
            nb = nb[(nb >= 0) & (nb != d) & (district_city[np.maximum(nb, 0)] == district_city[d])]
            if nb.size:
                dist_r[piece] = int(np.bincount(nb).argmax())
    return city_r, dist_r


def _trim_far(grid, mask, k, target_px, home, res):
    """Take a division's coast back, pixel by pixel, from the coast farthest from its home (row, col) first, until it
    has target_px: a division that took back a foothold gives the land up away from its town, not around it."""
    hy, hx = home
    while True:
        own = (grid == k) & mask
        extra = int(own.sum()) - int(target_px)
        if extra <= 0:
            return
        coast = own & ndimage.binary_dilation(~mask)
        ys, xs = np.nonzero(coast)
        if not len(ys):
            return
        far = np.argsort(-((ys - hy) ** 2 + (xs - hx) ** 2), kind="stable")[: max(1, min(extra, len(ys) // 3))]  # equal distances: the first in scan order
        grid[ys[far], xs[far]] = -1
        mask[ys[far], xs[far]] = False


def refit_coasts(city_r, dist_r, land, targets, cell, cities, homes=None):
    """After drop_footholds: a city among `cities` that now holds only whole islands grows or trims its coast to its
    target area (km², scaled to the land), so a city that gave up a foothold on a neighbour's island makes up its area
    on its own island; no other city's coast moves. Returns (city_r, dist_r, land)."""
    city_r, dist_r = city_r.copy(), dist_r.copy()
    n = len(targets)
    t = np.asarray(targets, float)
    t = t * land.sum() * cell / t.sum()
    have = np.bincount(city_r[land & (city_r >= 0)], minlength=n) * cell
    want = np.where(np.isin(np.arange(n), list(cities)) & (t > have), t, have)
    grid, mask = _fit_islands(city_r, land, ~land, want, cell)
    for k in cities:  # one that took a foothold back trims its coast far from its seat
        if homes is not None and have[k] > t[k] and not (grid[ndimage.binary_dilation(grid == k) & ~(grid == k)] >= 0).any():
            _trim_far(grid, mask, k, t[k] / cell, homes[k], 1)
    grown = mask & ~land
    for ci in np.unique(grid[grown]):
        mine = (grid == ci) & land & (dist_r >= 0)
        if mine.any():
            _, (iy, ix) = ndimage.distance_transform_edt(~mine, return_indices=True)
            px = grown & (grid == ci)
            dist_r[px] = dist_r[iy, ix][px]
    dist_r[~mask] = -1
    grid[~mask] = -1
    return grid, dist_r, mask


def refit_district_coasts(city_r, dist_r, land, targets, district_city, cell, districts, homes=None):
    """The same for districts (M237): a district among `districts` holding only whole islands grows or trims its coast
    to its target (km², scaled to its city's land as the district split scaled it); its city's land follows."""
    city_r, dist_r = city_r.copy(), dist_r.copy()
    n = len(targets)
    district_city = np.asarray(district_city)
    t = np.asarray(targets, float)
    have = np.bincount(dist_r[land & (dist_r >= 0)], minlength=n) * cell
    want = have.copy()
    goal = have.copy()
    for d in districts:
        sib = np.flatnonzero(district_city == district_city[d])
        goal[d] = t[d] * have[sib].sum() / t[sib].sum()
        if goal[d] > have[d]:
            want[d] = goal[d]
    grid, mask = _fit_islands(dist_r, land, ~land, want, cell)
    for d in districts:  # one that took a foothold back trims its coast far from its seat
        if homes is not None and have[d] > goal[d] and not (grid[ndimage.binary_dilation(grid == d) & ~(grid == d)] >= 0).any():
            _trim_far(grid, mask, d, goal[d] / cell, homes[d], 1)
    grown = mask & ~land
    city_r[grown] = district_city[np.maximum(grid[grown], 0)]
    city_r[~mask] = -1
    grid[~mask] = -1
    return city_r, grid, mask


def pole_of_inaccessibility(mask: np.ndarray, xs, ys):
    d = ndimage.distance_transform_edt(mask)
    iy, ix = np.unravel_index(np.argmax(d), d.shape)
    return float(xs[ix]), float(ys[iy])


def label_pole(mask: np.ndarray, towns, g) -> tuple[float, float]:
    """Where a state's name goes: its pole of inaccessibility, unless one of its towns (design km) stands
    within half the state's inradius of it, as in a one-city state, whose town is centred on the same pole;
    the name then goes where it keeps furthest from both the border and the towns, so the two labels part."""
    ys_, xs_ = np.nonzero(mask)
    y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
    d = ndimage.distance_transform_edt(np.pad(mask[y0:y1, x0:x1], 1))[1:-1, 1:-1] * g.res
    iy, ix = np.unravel_index(np.argmax(d), d.shape)
    x, y, r = float(g.xs[x0 + ix]), float(g.ys[y0 + iy]), float(d[iy, ix])
    if not towns or min(math.hypot(x - tx, y - ty) for tx, ty in towns) >= r / 2:
        return x, y
    X, Y = np.meshgrid(g.xs[x0:x1], g.ys[y0:y1])
    clear = np.min([hypot(X - tx, Y - ty) for tx, ty in towns], axis=0)
    iy, ix = np.unravel_index(np.argmax(np.minimum(d, clear)), d.shape)
    return float(g.xs[x0 + ix]), float(g.ys[y0 + iy])
