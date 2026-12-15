"""citybox.py -- THE PUZZLE BOX: a bigger city for the city's page (the player, 2026-12-15).

His words: "the map itself is a puzzle box, 1 seed is a possible game setup"; percolation, sectors, routes and keys;
"some places have higher enemy difficulty"; enemies "as many as possible"; several orders; hot places "risks you
choose to take"; "64x64"; "lets just try this out".

The same maze as city.py (Terminal Limit's backbite tree, step for step), bigger, and over it:
  the run        START and the CORE at the ends of the tree's longest street (its diameter)
  traffic        betweenness on the tree, RANK-bucketed 0..11 (the archive's log buckets left 1..4 empty)
  sectors        stretches of the run and what hangs off them (gates and keys: the next step, kept here)
  hotspots       off the run (never forced on him): hubs, warrens of dead ends; SPREAD is percolation
                 centrality with those as its states
  danger         the run's progress raised by nearness to a hotspot, 0..11
  PLAZAS         every hotspot opens into a 2 x 2 plaza -- a courtyard's fight, its danger its plaza's -- and calm
                 plazas are added where a node would have none near: the game moves its 16 x 16 window from plaza
                 to plaza, so every node must lie in some plaza's window a node in from its edge

Runs when a cart is built. The game reads City's usual fields; `plaza_danger` is the new one.
"""
from __future__ import annotations

import collections
import random

import sys
import importlib.util
from pathlib import Path

if "tnd_city" not in sys.modules:            # (gen_tnd loads city.py under this name; standing alone, so do we)
    _s = importlib.util.spec_from_file_location("tnd_city", Path(__file__).with_name("city.py"))
    _m = importlib.util.module_from_spec(_s)
    sys.modules["tnd_city"] = _m
    _s.loader.exec_module(_m)
city_mod = sys.modules["tnd_city"]
City = city_mod.City


def _bfs(adj, src):
    d = {src: 0}
    par = {src: None}
    q = collections.deque([src])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in d:
                d[v] = d[u] + 1
                par[v] = u
                q.append(v)
    return d, par


def generate(size: int = 64, seed: int = 666142, win: int = 16, px0: int = 7, py0: int = 7,
             sectors: int = 9, hot_per: int = 110,
             courts: int = 56, court_sep: int = 6) -> City:
    rng = random.Random(seed)
    N = size * size
    path, o = city_mod.snake_path(size)
    for _ in range(size ** 3):
        o = city_mod.mutate_path(path, o, rng)
    tree = [[] for _ in range(N)]
    for i, p in enumerate(path):
        if p != -1:
            tree[i].append(p)
            tree[p].append(i)
    xy = lambda n: (n % size, n // size)
    d0, _ = _bfs(tree, o)
    start = max(range(N), key=lambda v: (d0[v], -v))
    dist, par = _bfs(tree, start)
    core = max(range(N), key=lambda v: (dist[v], -v))
    route = [core]
    while route[-1] != start:
        route.append(par[route[-1]])
    route.reverse()
    on_route = {v: k for k, v in enumerate(route)}

    order, parent = [start], {start: None}
    for u in order:
        for v in tree[u]:
            if v != parent[u]:
                parent[v] = u
                order.append(v)
    sz = [1] * N
    for u in reversed(order):
        if parent[u] is not None:
            sz[parent[u]] += sz[u]

    def pieces(v):
        out = [sz[c] for c in tree[v] if c != parent[v]]
        if parent[v] is not None:
            out.append(N - sz[v])
        return out

    btw = [((N - 1) ** 2 - sum(x * x for x in pieces(v))) // 2 for v in range(N)]
    inner = sorted((v for v in range(N) if len(tree[v]) > 1), key=lambda v: btw[v])
    traffic = [0] * N
    for r, v in enumerate(inner):
        traffic[v] = 1 + r * 11 // len(inner)

    # what hangs off the run: its attachment, its distance from the run
    attach, drun = {}, {}
    q = collections.deque(route)
    for r in route:
        attach[r], drun[r] = r, 0
    while q:
        u = q.popleft()
        for v in tree[u]:
            if v not in attach:
                attach[v], drun[v] = attach[u], drun[u] + 1
                q.append(v)
    prog = [on_route[attach[v]] / (len(route) - 1) for v in range(N)]
    # sectors: the run cut by ground into `sectors` stretches (city.py's rule), for the districts' looks
    hang = [0] * len(route)
    for v in range(N):
        hang[on_route[attach[v]]] += 1
    cut_at, acc = [], 0
    for w in hang:
        acc += w
        cut_at.append(min(sectors - 1, (acc - 1) * sectors // N))
    district = [cut_at[on_route[attach[v]]] for v in range(N)]

    # HOTSPOTS: off the run; hubs, warrens; spread apart
    leaves_below = [0] * N
    for u in reversed(order):
        if len(tree[u]) == 1 and u != start:
            leaves_below[u] = 1
        if parent[u] is not None:
            leaves_below[parent[u]] += leaves_below[u]
    cand = []
    for v in range(N):
        if drun[v] < 2 or dist[v] < 8:
            continue
        w = 0.0
        if len(tree[v]) >= 3:
            w += 0.4 + traffic[v] / 11
        if len(tree[v]) >= 2 and 6 <= leaves_below[v] <= 30:
            w += 0.6
        if w:
            cand.append((w * (0.5 + rng.random()), v))
    cand.sort(reverse=True)
    hot = []
    sep = max(6, size // 8)
    for _, v in cand:
        if all(abs(xy(v)[0] - xy(h)[0]) + abs(xy(v)[1] - xy(h)[1]) >= sep for h in hot):
            hot.append(v)
        if len(hot) >= max(4, N // hot_per):
            break

    # SPREAD: percolation centrality on the tree, the hotspots its states (and the core, half)
    x = [0.0] * N
    for h in hot:
        x[h] = 1.0
    x[core] = max(x[core], 0.5)
    xs = [0.0] * N
    for u in reversed(order):
        xs[u] += x[u]
        if parent[u] is not None:
            xs[parent[u]] += xs[u]
    X = sum(x)
    spread = [0.0] * N
    for v in range(N):
        parts = [(sz[c], xs[c]) for c in tree[v] if c != parent[v]]
        if parent[v] is not None:
            parts.append((N - sz[v], X - xs[v]))
        spread[v] = sum(s_ * (N - 1 - n_) for n_, s_ in parts) / max(1e-9, X - x[v]) / (N - 2)
    dh = [99] * N
    for h in hot:
        for v, dv in _bfs(tree, h)[0].items():
            dh[v] = min(dh[v], dv)
    mx = max(spread) or 1.0
    heat = [0.6 * spread[v] / mx + 0.6 * (0.8 ** dh[v]) for v in range(N)]
    danger = [min(11, int(11.99 * min(1.0, 0.45 * prog[v] + 0.75 * heat[v]))) for v in range(N)]

    # PLAZAS: each hotspot's 2 x 2 (the square about it that fits, takes no plaza's node nor one next to it), then
    # calm ones until every node lies in a plaza's window a node in from its edge
    adj = [list(t) for t in tree]
    plaza, plazas = [-1] * N, []

    def cells_at(x0, y0):
        return [(x0 + i) + (y0 + j) * size for j in (0, 1) for i in (0, 1)]

    def free(x0, y0):
        if not (0 <= x0 < size - 1 and 0 <= y0 < size - 1):
            return False
        for j in range(-1, 3):
            for i in range(-1, 3):
                xx, yy = x0 + i, y0 + j
                if 0 <= xx < size and 0 <= yy < size and plaza[xx + yy * size] >= 0:
                    return False
        return True

    def place(x0, y0):
        pid = len(plazas)
        plazas.append((x0, y0))
        cs = cells_at(x0, y0)
        for c in cs:
            plaza[c] = pid
        for c in cs:
            for e in cs:
                if e > c and abs(c % size - e % size) + abs(c // size - e // size) == 1 and e not in adj[c]:
                    adj[c].append(e)
                    adj[e].append(c)
        d_ = collections.Counter(district[c] for c in cs).most_common(1)[0][0]
        for c in cs:
            district[c] = d_

    def covered(v, k):
        (tx, ty), (px, py) = xy(v), plazas[k]
        return 1 - px0 <= tx - px <= win - 2 - px0 and 1 - py0 <= ty - py <= win - 2 - py0

    # ANCHORS (the player, of city17: "make courtyards more prevalent and have them look organically placed"): the
    # points the game's 16 x 16 window is cut about -- the fewest that cover the city, a window's reach apart, even (five
    # bits a half). They are nothing in the streets: no plaza, no mark.
    reach = win - 2
    lo, hi = px0 - 1, size - (win - 1 - px0)
    nb = -(-size // reach)
    ax = [min(size - 2, max(0, 2 * round((lo + (hi - lo) * i / (nb - 1)) / 2))) for i in range(nb)]
    anchors = [(x0, y0) for y0 in ax for x0 in ax]
    for v in range(N):
        tx, ty = xy(v)
        assert any(1 - px0 <= tx - x0 <= win - 2 - px0 and 1 - py0 <= ty - y0 <= win - 2 - py0 for x0, y0 in anchors), v
    # COURTYARDS where the streets would make one: a square off the run (a risk he chooses, never forced), scored by its
    # heat and by how many streets come into it, a little chance in it; then taken best first, none nearer another
    # than `court_sep` -- so they fall where the city is busy and hot, unevenly, as a town's squares do
    def mouths(x0, y0):
        cs_ = set(cells_at(x0, y0))
        return sum(1 for c in cs_ for m in tree[c] if m not in cs_)
    cand = []
    for y0 in range(size - 1):
        for x0 in range(size - 1):
            cs_ = cells_at(x0, y0)
            if any(c in on_route for c in cs_):
                continue
            cand.append((max(heat[c] for c in cs_) + 0.12 * mouths(x0, y0) + 0.35 * rng.random(), x0, y0))
    cand.sort(reverse=True)
    for _, x0, y0 in cand:
        if len(plazas) >= courts:
            break
        if free(x0, y0) and all(max(abs(x0 - qx), abs(y0 - qy)) >= court_sep for qx, qy in plazas):
            place(x0, y0)
    for a in adj:
        a.sort()
    plaza_danger = [max(danger[c] for c in cells_at(px, py)) for px, py in plazas]
    gates = {}
    c = City(size, seed, adj, start, core, danger, [d_ % 7 for d_ in district], gates, route, [0],
             traffic, plaza, plazas)
    c.plaza_danger = plaza_danger
    c.anchors = anchors
    c.hot = hot
    c.dist = dist
    return c


import collections as _co  # noqa: E402
import numpy as np  # noqa: E402


def sectors(C, maxd=8, minn=6):
    """THE SECTORS (the player, of city19: "look at how sectors work in terminal limit ... having the maps work like they
    do"; asked: the map only, the city seamless). Terminal Limit's own cut: its FLOW (the archive's, city.py _flow, on
    the tree) changes across a street going away from the start, into a deeper street not a dead end's -- a door; a
    sector is what the streets join without one; a sector too wide (maxd nodes) is cut at its median along its longer
    spread, as partition_large_sectors did. Then (mine, for a map that reads) a sector of fewer than minn streets
    joins its smallest neighbour that keeps it maxd + 2 across. -> (each node's sector, the doors as node pairs)"""
    S, N = C.size, C.size ** 2
    same_pl = lambda u, v: C.plaza[u] >= 0 and C.plaza[u] == C.plaza[v]
    tree = [[v for v in C.adj[u] if not same_pl(u, v)] for u in range(N)]
    flow = city_mod._flow(tree, C.start)
    dist = C.dist
    doors = set()
    for u in range(N):
        for v in C.adj[u]:
            if u < v and not same_pl(u, v):
                a, b = (u, v) if dist.get(u, 0) <= dist.get(v, 0) else (v, u)
                if flow[a] != flow[b] and flow[b] != 0:
                    doors.add(frozenset((u, v)))
    def comps():
        sec = [-1] * N; k = 0
        for s in range(N):
            if sec[s] >= 0: continue
            q = [s]; sec[s] = k
            while q:
                u = q.pop()
                for v in C.adj[u]:
                    if sec[v] < 0 and frozenset((u, v)) not in doors:
                        sec[v] = k; q.append(v)
            k += 1
        return sec, k
    changed = True
    while changed:                                   # (the archive's: a sector too wide is cut at its median)
        changed = False
        sec, k = comps()
        groups = _co.defaultdict(list)
        for n in range(N): groups[sec[n]].append(n)
        for g in groups.values():
            xs = [n % S for n in g]; ys = [n // S for n in g]
            if max(xs) - min(xs) >= maxd or max(ys) - min(ys) >= maxd:
                ax = 0 if np.var(xs) > np.var(ys) else 1
                pos = {n: (n % S, n // S)[ax] for n in g}
                med = sorted(pos.values())[len(pos) // 2]
                gs = set(g)
                for u in g:
                    for v in C.adj[u]:
                        if v in gs and (pos[u] < med) != (pos[v] < med) and not same_pl(u, v):
                            if frozenset((u, v)) not in doors:
                                doors.add(frozenset((u, v))); changed = True
    # (mine: a sector of a few streets joins a neighbour -- union-find over the sectors, smallest first, a merged one
    #  never wider than maxd + 2 across)
    sec, k = comps()
    par = list(range(k))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    size = _co.Counter(sec)
    box = {}
    for n in range(N):
        x, y = n % S, n // S
        b = box.get(sec[n])
        box[sec[n]] = (x, x, y, y) if b is None else (min(b[0], x), max(b[1], x), min(b[2], y), max(b[3], y))
    nbrs = _co.defaultdict(set)
    for d in doors:
        u, v = tuple(d)
        nbrs[sec[u]].add(sec[v]); nbrs[sec[v]].add(sec[u])
    for sid in sorted(range(k), key=lambda s: size[s]):
        r = find(sid)
        if size[r] >= minn:
            continue
        best = None
        for o in nbrs[sid]:
            ro = find(o)
            if ro == r:
                continue
            b1, b2 = box[r], box[ro]
            bb = (min(b1[0], b2[0]), max(b1[1], b2[1]), min(b1[2], b2[2]), max(b1[3], b2[3]))
            if bb[1] - bb[0] > maxd + 2 or bb[3] - bb[2] > maxd + 2:
                continue
            if best is None or size[ro] < best[0]:
                best = (size[ro], ro, bb)
        if best:
            _, ro, bb = best
            par[r] = ro; size[ro] += size[r]; box[ro] = bb
            nbrs[ro] |= nbrs[r]
    doors = {d for d in doors if find(sec[tuple(d)[0]]) != find(sec[tuple(d)[1]])}
    sec, k = comps()
    return sec, doors


if __name__ == "__main__":
    c = generate(int(sys.argv[1]) if len(sys.argv) > 1 else 64)
    print(f"{c.size}x{c.size}: run {len(c.route)}, plazas {len(c.plazas)} "
          f"(hot {len(c.hot)}), plaza danger {sorted(collections.Counter(c.plaza_danger).items())}")
