"""house.py -- LIMIT-HORROR's house, generated: Terminal Limit's level generator (games/tnd/city.py) as rooms.

The player, 2026-12-19: "yes more cameras per rooms, and as many rooms as we can fit to push things". He carried over
"the generated lock-and-key city"; this is that generator at a house's size:

    a grid node          a room (its size and furniture from its piece and its danger)
    a tree edge          a door, on the wall that faces the neighbour
    the route            start .. core, the generator's longest path; the core is the house's far end
    a gate on the route  a LOCK (three of them, one a key colour: red, green, yellow -- citysectors.KINDS)
    a dead end           where a key lies: off the route, BEFORE the lock that wants it (solve() proves the house)
    danger               dimmer and colder lamps; pawns where it is high

How many rooms: the CRAM holds about 42 painted angles beside his body (4,063,248 words, 92,160 an angle). The grid
is 4 x 4, sixteen rooms, and the cameras are dealt out to fill CAM_BUDGET -- the bigger the room, the more.

Every choice here that is not the generator's is a placeholder (sizes, furniture, colours): MINE, his to change.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tnd"))
import city  # noqa: E402
import rooms as R  # noqa: E402

GRID = 15                     # nodes a side: 225, less three for each plaza folded into a great hall
SEED = 3                      # eight plazas: 201 rooms (his ask, 2026-12-19: "~200 rooms, cache")
CAM_BUDGET = 1000             # no ceiling: the far memory is a cache now; every room its two or three
KEYS = ("red", "green", "yellow")
RADIUS, STEP_IN = 0.3, 0.9    # gen_horror's: his radius, where a door puts him
FOCAL, W, H = 256, 320, 288   # spec.FOCAL, spec.W, spec.H
CAMS = __import__("os").environ.get("HORROR_CAMS", "tl")  # Terminal Limit's placement (his pick 2026-12-20: "TL's, no
                                                          # overhead"); HORROR_CAMS=mine: the high corners


def _side(C, n, m):
    (x, y), (mx, my) = C.xy(n), C.xy(m)
    return {(0, 1): "n", (0, -1): "s", (1, 0): "e", (-1, 0): "w"}[(mx - x, my - y)]


def _door_xz(r, d):
    return {"n": (d.at, r.z1), "s": (d.at, r.z0), "e": (r.x1, d.at), "w": (r.x0, d.at)}[d.side]


def _inside(r, d, step=STEP_IN):
    x, z = _door_xz(r, d)
    dx, dz = {"n": (0, -step), "s": (0, step), "e": (-step, 0), "w": (step, 0)}[d.side]
    return x + dx, z + dz


def free(r, x, z, rad=RADIUS):
    if x < r.x0 + rad or x > r.x1 - rad or z < r.z0 + rad or z > r.z1 - rad:
        return False
    return not any(b.x0 - rad < x < b.x1 + rad and b.z0 - rad < z < b.z1 + rad for b in r.boxes)


def connected(r, points, cell=0.1):
    """can he walk between every one of `points` (a flood over a 0.1 grid)"""
    nx, nz = int((r.x1 - r.x0) / cell), int((r.z1 - r.z0) / cell)
    ok = np.array([[free(r, r.x0 + (i + 0.5) * cell, r.z0 + (j + 0.5) * cell) for i in range(nx)] for j in range(nz)])
    cells = [(min(nz - 1, int((z - r.z0) / cell)), min(nx - 1, int((x - r.x0) / cell))) for x, z in points]
    if not all(ok[c] for c in cells):
        return False
    seen, stack = {cells[0]}, [cells[0]]
    while stack:
        j, i = stack.pop()
        for a, b in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
            if 0 <= a < nz and 0 <= b < nx and ok[a, b] and (a, b) not in seen:
                seen.add((a, b))
                stack.append((a, b))
    return all(c in seen for c in cells)


# ---- the cameras ----------------------------------------------------------------------------------------------------
def _rot(a, b, ang):
    t = ang * 2 * math.pi / 1024
    c, s = math.cos(t), math.sin(t)
    return a * c - b * s, a * s + b * c


def on_screen(cam, p, margin=0.9):
    """is world point p in cam's picture (paint.rays undone: yaw back, then pitch back)"""
    dx, dy, dz = p[0] - cam.x, p[1] - cam.y, p[2] - cam.z
    dx, dz = _rot(dx, dz, -cam.yaw)
    dy, dz = _rot(dy, dz, -cam.pitch)
    if dz < 0.3:
        return False
    return abs(dx / dz * FOCAL) < W / 2 * margin and abs(dy / dz * FOCAL) < H / 2 * margin


def _blocked(r, a, p):
    d = np.array(p) - np.array(a)
    L = float(np.linalg.norm(d))
    from paint import _hits_box
    return any(bool(_hits_box(np.array([a]), np.array([d / L]), b, L)[0]) for b in r.boxes if b.h > 1.2)


def aim(x, y, z, tx, ty, tz):
    dx, dy, dz = tx - x, ty - y, tz - z
    yaw = int(round(math.atan2(-dx, dz) * 1024 / (2 * math.pi))) & 1023
    pitch = int(round(math.atan2(-dy, math.hypot(dx, dz)) * 1024 / (2 * math.pi))) & 1023
    return yaw, pitch


def place_camera(r, zone, rnd):
    """the best of the room's high corners and wall middles for this zone: most of the zone's floor (feet and head)
    in the picture and not behind a pillar; then the farther (RE's long, low-angled shot)"""
    x0, z0, x1, z1 = zone
    tx, tz = (x0 + x1) / 2, (z0 + z1) / 2
    pts = [(x, y, z) for x in np.linspace(x0 + 0.35, x1 - 0.35, 5) for z in np.linspace(z0 + 0.35, z1 - 0.35, 5)
           for y in (0.05, 1.7) if free(r, x, z, 0.0)]
    e, y = 0.25, r.h - 0.35
    cands = [(r.x0 + e, r.z0 + e), (r.x1 - e, r.z0 + e), (r.x0 + e, r.z1 - e), (r.x1 - e, r.z1 - e),
             ((r.x0 + r.x1) / 2, r.z0 + e), ((r.x0 + r.x1) / 2, r.z1 - e), (r.x0 + e, (r.z0 + r.z1) / 2),
             (r.x1 - e, (r.z0 + r.z1) / 2)]
    best = None
    for cx, cz in cands:
        if not free(r, cx, cz, 0.05):
            continue
        for ty in (0.6, 0.9):
            yaw, pitch = aim(cx, y, cz, tx, ty, tz)
            cam = R.Camera(cx, y, cz, yaw, pitch, zone)
            seen = sum(on_screen(cam, p) and not _blocked(r, (cx, y, cz), p) for p in pts) / max(1, len(pts))
            score = seen + 0.02 * math.hypot(cx - tx, cz - tz) + rnd.random() * 0.01
            if best is None or score > best[0]:
                best = (score, cam)
    return best[1]


# ---- the rooms ------------------------------------------------------------------------------------------------------
LOOK = [  # (floor, wall, ambient, key lamp rgb), quiet -> deep
    ("wood", "paper", (0.05, 0.05, 0.06), (1.0, 0.82, 0.55)),
    ("tile", "paper", (0.04, 0.05, 0.06), (1.0, 0.86, 0.62)),
    ("wood", "plaster", (0.04, 0.045, 0.055), (0.95, 0.85, 0.7)),
    ("tile", "plaster", (0.035, 0.045, 0.06), (0.8, 0.9, 1.0)),
    ("stone", "stone", (0.03, 0.035, 0.05), (0.7, 0.8, 1.0)),
    ("tile", "metal", (0.03, 0.04, 0.04), (0.6, 1.0, 0.7)),
]


def _furnish(r, rnd, keep):
    """pillars, cabinets, desks, crates -- none in a doorway, and every door, the key and the pawns still joined"""
    w, d = r.x1 - r.x0, r.z1 - r.z0
    want = rnd.randint(1, 2 + int(w * d // 25))
    for _ in range(200):
        if len(r.boxes) >= want:
            break
        kind = rnd.choice(("pillar", "pillar", "cabinet", "desk", "crate", "shelf"))
        if kind == "pillar" and min(w, d) < 5:
            continue                                        # (no pillar in a corridor)
        if kind == "pillar":
            s = 0.6
            x, z = rnd.uniform(r.x0 + 1.2, r.x1 - 1.8), rnd.uniform(r.z0 + 1.2, r.z1 - 1.8)
            b = R.Box(x, z, x + s, z + s, r.h, "stone")
        elif kind in ("cabinet", "shelf"):
            lw, lh = (1.0, 2.0) if kind == "cabinet" else (1.8, 2.2)
            side = rnd.choice("nsew")
            if side in "ns":
                x = rnd.uniform(r.x0 + 0.2, r.x1 - 0.2 - lw)
                z = r.z1 - 0.55 if side == "n" else r.z0 + 0.05
                b = R.Box(x, z, x + lw, z + 0.5, lh, "metal" if kind == "cabinet" else "wood")
            else:
                z = rnd.uniform(r.z0 + 0.2, r.z1 - 0.2 - lw)
                x = r.x1 - 0.55 if side == "e" else r.x0 + 0.05
                b = R.Box(x, z, x + 0.5, z + lw, lh, "metal" if kind == "cabinet" else "wood")
        elif kind == "desk":
            x, z = rnd.uniform(r.x0 + 0.8, r.x1 - 2.8), rnd.uniform(r.z0 + 0.8, r.z1 - 1.8)
            b = R.Box(x, z, x + 2.0, z + 1.0, 0.8, "wood")
        else:
            s = rnd.uniform(0.7, 1.0)
            x, z = rnd.uniform(r.x0 + 0.3, r.x1 - 0.3 - s), rnd.uniform(r.z0 + 0.3, r.z1 - 0.3 - s)
            b = R.Box(x, z, x + s, z + s, s, "wood")
        if b.x1 <= b.x0 or b.z1 <= b.z0:
            continue
        clear = 1.3
        if any(b.x0 - clear < px < b.x1 + clear and b.z0 - clear < pz < b.z1 + clear for px, pz in keep):
            continue
        if any(b.x0 < o.x1 + 0.7 and o.x0 < b.x1 + 0.7 and b.z0 < o.z1 + 0.7 and o.z0 < b.z1 + 0.7 for o in r.boxes):
            continue
        r.boxes.append(b)
        if not connected(r, keep):
            r.boxes.pop()


def _zones(r, n):
    """n slabs across the room's long axis"""
    if r.x1 - r.x0 >= r.z1 - r.z0:
        xs = np.linspace(r.x0, r.x1, n + 1)
        return [(float(xs[i]), r.z0, float(xs[i + 1]), r.z1) for i in range(n)]
    zs = np.linspace(r.z0, r.z1, n + 1)
    return [(r.x0, float(zs[i]), r.x1, float(zs[i + 1])) for i in range(n)]


def solve(rooms, start):
    """from the start, taking every key in reach and opening what the keys allow: is every room reached"""
    held, seen = set(), {start}
    while True:
        grew = False
        for name in list(seen):
            r = rooms[name]
            if r.key and r.key[0] not in held:
                held.add(r.key[0])
                grew = True
            for d in r.doors:
                if d.to not in seen and (not d.lock or d.lock in held):
                    seen.add(d.to)
                    grew = True
        if not grew:
            return len(seen) == len(rooms)


def reach(rooms, start, held):
    """the rooms reached from start holding `held` (no key picked up on the way)"""
    seen, stack = {start}, [start]
    while stack:
        u = stack.pop()
        for d in rooms[u].doors:
            if d.to not in seen and (not d.lock or d.lock in held):
                seen.add(d.to)
                stack.append(d.to)
    return seen


def generate(seed=SEED, budget=CAM_BUDGET, grid=GRID):
    C = city.generate(grid, seed)
    rnd = random.Random(seed ^ 0x40B5E)
    N = grid * grid
    # a room a node -- but a PLAZA (the generator's 2 x 2 of open nodes) is one great hall
    grp, names, members = [None] * N, [], {}
    for n in range(N):
        key = ("p", C.plaza[n]) if C.plaza and C.plaza[n] >= 0 else ("n", n)
        if key not in members:
            members[key] = []
            names.append(key)
        members[key].append(n)
    for i, key in enumerate(names):
        for n in members[key]:
            grp[n] = i
    G = len(names)
    name = [f"r{g:02d}" for g in range(G)]
    gadj = [[] for _ in range(G)]
    edges = {}                                  # (g, h) -> the node of g the edge leaves from, and its side
    for n in range(N):
        for m in C.adj[n]:
            g, h = grp[n], grp[m]
            if g != h and (g, h) not in edges:
                edges[(g, h)] = (n, _side(C, n, m))
                gadj[g].append(h)
    gdanger = [max(C.danger[n] for n in members[names[g]]) for g in range(G)]
    rooms = {}
    deep = max(C.danger) or 1
    for g in range(G):
        n = members[names[g]][0]
        k = len(gadj[g])
        if names[g][0] == "p":
            w, d = rnd.choice(((12.0, 12.0), (12.0, 14.0), (14.0, 12.0)))     # a plaza: a great hall
            h = 4.2
        elif k == 1:
            w, d = rnd.choice(((5.0, 5.0), (5.0, 6.0), (6.0, 5.0)))          # a dead end: a small room
            h = 3.0
        elif k == 2 and C.piece(n)[0] == city.STRAIGHT:
            long = rnd.choice((9.0, 10.0, 11.0))                               # a straight: a corridor
            w, d = (3.4, long) if C.piece(n)[1] % 2 == 0 else (long, 3.4)
            h = rnd.choice((3.0, 3.2))
        else:
            w, d = rnd.choice(((7.0, 8.0), (8.0, 9.0), (9.0, 8.0), (8.0, 10.0), (10.0, 8.0)))
            h = rnd.choice((3.0, 3.2, 3.6))
        look = LOOK[min(len(LOOK) - 1, gdanger[g] * len(LOOK) // (deep + 1))]
        rooms[name[g]] = R.Room(name[g], -w / 2, 0.0, w / 2, d, h, floor=look[0], wall=look[1], ambient=look[2])
        rooms[name[g]].danger = gdanger[g]
    # doors: one an edge between two rooms, on the wall facing the neighbour (a great hall: in the half of the wall its
    # node stands in, so two doors on one wall never meet)
    for g in range(G):
        r = rooms[name[g]]
        for h_ in gadj[g]:
            n, s_ = edges[(g, h_)]
            lo, hi = (r.x0, r.x1) if s_ in "ns" else (r.z0, r.z1)
            if names[g][0] == "p":
                px, py = C.plazas[names[g][1]]
                half = (C.xy(n)[0] - px) if s_ in "ns" else (C.xy(n)[1] - py)
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if half == 0 else (mid, hi)
            r.doors.append(R.Door(s_, round(rnd.uniform(lo + 1.0, hi - 1.0), 2), name[h_], -1))
    for g in range(G):
        for d in rooms[name[g]].doors:
            d.to_door = next(i for i, e in enumerate(rooms[d.to].doors) if e.to == name[g])
    route = []
    for n in C.route:
        if not route or route[-1] != grp[n]:
            route.append(grp[n])
    locks = _finish(rooms, name, gadj, route, grp[C.start], gdanger, deep, rnd, budget)
    C.start_room, C.core_room = grp[C.start], grp[C.core]
    house = dict(rooms=rooms, order=name, start=name[grp[C.start]], core=name[grp[C.core]],
                 locks=[(k, name[a_], name[b_], name[u]) for k, a_, b_, u in locks], city=C)
    return house


def _finish(rooms, name, gadj, route, start_g, gdanger, deep, rnd, budget):
    """locks and keys on the route, then what each room holds, then the cameras (the same for the plan and the
    fold; split out of generate() unchanged, so the 201-room house is the same house)"""
    G = len(name)
    on_route = set(route)

    def hanging(i):   # dead-end rooms reached from route[i] without stepping on the route
        out, stack = [], [m for m in gadj[route[i]] if m not in on_route]
        seen = set(stack)
        while stack:
            u = stack.pop()
            if len(gadj[u]) == 1:
                out.append(u)
            for v in gadj[u]:
                if v not in seen and v not in on_route:
                    seen.add(v)
                    stack.append(v)
        return out

    # three keys at dead ends hanging off the route, spread along it; each key's lock is the route's door into the
    # stretch where the next key hangs -- and the last lock is the door into the far end
    I = [i for i in range(len(route) - 1) if hanging(i)]
    pick = sorted({I[round(k * (len(I) - 1) / (len(KEYS) - 1))] for k in range(len(KEYS))}) if I else []
    locks = []
    for j, i in enumerate(pick):
        g_ = pick[j + 1] if j + 1 < len(pick) else len(route) - 1
        u = rnd.choice(hanging(i))
        locks.append((KEYS[j], route[g_ - 1], route[g_], u))
    for kind, a_, b_, u in locks:
        for x, y in ((a_, b_), (b_, a_)):
            next(d for d in rooms[name[x]].doors if d.to == name[y]).lock = kind
        rooms[name[u]].key = (kind,)
    # every lock is NEEDED: without its key (and every later one) its far side cannot be reached -- a plaza's loop
    # must not walk round it
    for j, (kind, a_, b_, u) in enumerate(locks):
        assert name[b_] not in reach(rooms, name[start_g], set(KEYS[:j])), f"the {kind} lock can be walked round"
    # what each room holds: furniture, the key's spot, a pawn where it is deep, lamps
    for g in range(G):
        r = rooms[name[g]]
        keep = [_inside(r, d, STEP_IN) for d in r.doors]
        cx, cz = (r.x0 + r.x1) / 2, (r.z0 + r.z1) / 2
        if r.key:
            spot = (round(rnd.uniform(r.x0 + 1, r.x1 - 1), 2), round(rnd.uniform(cz, r.z1 - 1), 2))
            r.key = (r.key[0], *spot)
            keep.append(spot)
        if g != start_g and gdanger[g] >= 3 and rnd.random() < 0.75:
            for _ in range(2 if (gdanger[g] >= 7 and len(gadj[g]) > 1) else 1):
                for _ in range(50):
                    p = (round(rnd.uniform(r.x0 + 0.8, r.x1 - 0.8), 2), round(rnd.uniform(r.z0 + 0.8, r.z1 - 0.8), 2))
                    if all(math.hypot(p[0] - a, p[1] - b) > 2.0 for a, b in keep):
                        r.pawns.append((p[0], p[1], rnd.randrange(1024)))
                        keep.append(p)
                        break
        _furnish(r, rnd, keep)
        look = LOOK[min(len(LOOK) - 1, gdanger[g] * len(LOOK) // (deep + 1))]
        area = (r.x1 - r.x0) * (r.z1 - r.z0)
        power = (2.0 + area / 8.0) * (1.0 - 0.35 * gdanger[g] / deep)
        lx, lz = rnd.uniform(cx - 1, cx + 1), rnd.uniform(cz - 1, cz + 1)
        r.lamps = [R.Lamp(lx, r.h - 0.4, lz, rgb=look[3], power=power, key=True)]
        if area > 30 or rnd.random() < 0.4:
            cx2, cz2 = rnd.choice(((r.x0 + 0.4, r.z0 + 0.4), (r.x1 - 0.4, r.z1 - 0.4), (r.x0 + 0.4, r.z1 - 0.4)))
            r.lamps.append(R.Lamp(cx2, 2.0, cz2, rgb=rnd.choice(((0.55, 0.7, 1.0), (1.0, 0.5, 0.35), (0.6, 1.0, 0.7))),
                                  power=1.8))
    # cameras: one a room, then the rest of the budget to the biggest rooms' long axes (at most three a room)
    ncam = {nm: 1 for nm in name}
    span = lambda r: max(r.x1 - r.x0, r.z1 - r.z0)
    while sum(ncam.values()) < budget:
        cap = lambda n: 2 if span(rooms[n]) <= 6 else 3                    # (a small room: two)
        nm = max((n for n in name if ncam[n] < cap(n)), key=lambda n: span(rooms[n]) / (ncam[n] + 1), default=None)
        if nm is None:
            break
        ncam[nm] += 1
    if CAMS != "mine":
        _tl_cameras(rooms, name, gadj, route, start_g, ncam)
    else:
        for nm in name:
            r = rooms[nm]
            r.cams = [place_camera(r, z, rnd) for z in _zones(r, ncam[nm])]
    assert solve(rooms, name[start_g]), "the house cannot be finished"
    return locks


# ---- the fold: the plan, folded into floors by a Hilbert curve (his, 2026-12-20; games/horror/fold.py) -------------
FOLD_SEED = 3
ELEVATOR_DANGER = 8      # (of 0..11) the deep rooms, by the far end, are reached by elevator


def _diameter(adj):
    """the tree's longest path, end to end (Terminal Limit's way: the farthest from node 0, then the farthest from
    that)"""
    def far(s):
        dist, prev, stack = {s: 0}, {s: None}, [s]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in dist:
                    dist[v], prev[v] = dist[u] + 1, u
                    stack.append(v)
        e = max(dist, key=lambda k: (dist[k], -k))
        return e, dist, prev
    a, _, _ = far(0)
    b, dist, prev = far(a)
    path = [b]
    while prev[path[-1]] is not None:
        path.append(prev[path[-1]])
    return path[::-1], dist


def generate_fold(seed=FOLD_SEED, budget=CAM_BUDGET):
    """an 8 x 8 plan, folded to four floors of 4 x 4; a room a cell; a door where a kept edge joins two rooms on a
    floor, a STAIR where it joins two floors (a door on a wall, painted as a stair; through it is the floor above
    or below). Start and far end: the ends of the folded tree's longest path; danger: how far along it, 0..11"""
    import fold as F
    C = city.generate(F.N2, seed)
    rnd = random.Random(seed ^ 0xF01D)
    cell, edges, stats = F.fold(C.adj)
    G = len(cell)
    gadj = [[] for _ in range(G)]
    how = {}
    opp = {"n": "s", "s": "n", "e": "w", "w": "e", "up": "down", "down": "up"}
    for n, m, h_ in edges:
        gadj[n].append(m)
        gadj[m].append(n)
        how[(n, m)], how[(m, n)] = h_, opp[h_]
    route, dist = _diameter(gadj)
    start_g, core_g = route[0], route[-1]
    deep = city.LEVELS - 1
    gdanger = [min(deep, dist[g] * city.LEVELS // (max(dist.values()) + 1)) for g in range(G)]
    # names: the floor first, then the cell (f2-31: floor 2, x 3, z 1)
    name = [f"f{cell[g][2]}-{cell[g][0]}{cell[g][1]}" for g in range(G)]
    rooms = {}
    for g in range(G):
        flat = [how[(g, m)] for m in gadj[g] if how[(g, m)] in "nsew"]
        k = len(gadj[g])
        if k == 1:
            w, d = rnd.choice(((5.0, 5.0), (5.0, 6.0), (6.0, 5.0)))
            h = 3.0
        elif k == 2 and sorted(flat) in (["n", "s"], ["e", "w"]):
            long = rnd.choice((9.0, 10.0, 11.0))
            w, d = (3.4, long) if flat[0] in "ns" else (long, 3.4)
            h = rnd.choice((3.0, 3.2))
        else:
            w, d = rnd.choice(((7.0, 8.0), (8.0, 9.0), (9.0, 8.0), (8.0, 10.0), (10.0, 8.0)))
            h = rnd.choice((3.0, 3.2, 3.6))
        look = LOOK[min(len(LOOK) - 1, gdanger[g] * len(LOOK) // (deep + 1))]
        r = R.Room(name[g], -w / 2, 0.0, w / 2, d, h, floor=look[0], wall=look[1], ambient=look[2])
        r.danger, r.level = gdanger[g], cell[g][2]
        rooms[name[g]] = r
    # doors: a flat one on the wall facing the neighbour; a stair on the wall with fewest doors, apart from them
    for g in range(G):
        r = rooms[name[g]]
        for m in sorted(gadj[g], key=lambda m: how[(g, m)] in ("up", "down")):
            h_ = how[(g, m)]
            if h_ in "nsew":
                side, stair = h_, ""
            else:
                stair = h_
                use = {s_: sum(1 for d in r.doors if d.side == s_) for s_ in "nsew"}
                if r.x1 - r.x0 < 4:                       # a corridor's long walls only
                    use["e"] = use["w"] = 99
                if r.z1 - r.z0 < 4:
                    use["n"] = use["s"] = 99
                side = min("nsew", key=lambda s_: (use[s_], rnd.random()))
            lo, hi = (r.x0, r.x1) if side in "ns" else (r.z0, r.z1)
            taken = [d.at for d in r.doors if d.side == side]
            for _ in range(100):
                at = round(rnd.uniform(lo + 1.0, hi - 1.0), 2)
                if all(abs(at - t_) > 1.8 for t_ in taken):
                    break
            r.doors.append(R.Door(side, at, name[m], -1, stair=stair))
    for g in range(G):
        for d in rooms[name[g]].doors:
            d.to_door = next(i for i, e in enumerate(rooms[d.to].doors) if e.to == name[g])
    # how each floor-to-floor link is made (his, 2026-12-20: "Mix, by the room"): from a small dead-end room a LADDER
    # through a hatch; into the deep rooms by the far end an ELEVATOR; stairs everywhere else. Both ends agree.
    # (The thresholds are MINE: a dead end is one way out; deep is danger >= ELEVATOR_DANGER.)
    for g in range(G):
        for d in rooms[name[g]].doors:
            if not d.stair:
                continue
            m = name.index(d.to)
            if len(gadj[g]) == 1 or len(gadj[m]) == 1:
                d.via = "ladder"
                d.w = 0.8
            elif max(gdanger[g], gdanger[m]) >= ELEVATOR_DANGER:
                d.via = "elevator"
                d.w = 1.4
            else:
                d.via = "stairs"
    locks = _finish(rooms, name, gadj, route, start_g, gdanger, deep, rnd, budget)
    C.start_room, C.core_room = start_g, core_g
    # a MAP a floor (his pick, "Visited + map items"): it shows the whole floor in the pause's map. In a room of that
    # floor with no key, a dead end if there is one; drawn with its own random, so the house is the house it was
    mrnd = random.Random(seed ^ 0x3A9)
    for f in range(4):
        cand = [g for g in range(G) if cell[g][2] == f and g != start_g and not rooms[name[g]].key]
        ends = [g for g in cand if len(gadj[g]) == 1]
        r = rooms[name[mrnd.choice(ends or cand)]]
        doors_in = [_inside(r, d, STEP_IN) for d in r.doors]
        for _ in range(400):
            spot = (round(mrnd.uniform(r.x0 + 0.8, r.x1 - 0.8), 2), round(mrnd.uniform(r.z0 + 0.8, r.z1 - 0.8), 2))
            if free(r, *spot) and all(math.hypot(spot[0] - px_, spot[1] - pz_) > 1.0 for px_, pz_, _ in r.pawns) \
                    and connected(r, doors_in + [spot]):
                break
        r.key = (f"map{f}", *spot)
    return dict(rooms=rooms, order=name, start=name[start_g], core=name[core_g],
                locks=[(k, name[a_], name[b_], name[u]) for k, a_, b_, u in locks], city=C, fold=stats)


# ---- Terminal Limit's cameras (HORROR_CAMS=tl) -----------------------------------------------------------------------
# His question, 2026-12-20: "have you used the same camera placement from terminal limit, they were trying to be more
# cinematic". Ported from terminal-horizon (.archive/temp/game/scenario/generator/utils/cameras.py, set_cameras, and
# game/cameras/utils.py), a room for a cell:
#   - a camera stands at the BACK of its stretch and looks along the route, at where he is going (phases 1-3: the node
#     camera targets its successor edge; merged runs look down the line)
#   - by a LOCK the camera is swapped: it stands at the locked door and looks back at him coming (phase 4)
#   - camera and target in one cell: OVERHEAD -- not used (his pick: no overhead); a dead end gets a low shot
#     from its doorway, looking in
#   - placement: a point of a 257 x 257 grid, (h, v) in -1..1: height wall * PHI^5 + v * wall * PHI^4, sideways
#     h * cell * PHI^4; the target on the floor, shifted the other way by h * cell/2 * PHI^6; PHI = 23/13 - 1
# What is MINE: a shot must still show >= TL_SEE of its stretch (feet and head) or another grid point is drawn (a
# camera here is a painted background; one that loses him cannot be fixed by easing), the clamps inside the walls.
PHI = 23 / 13 - 1
TL_GRID = 2 ** 8 + 1
TL_SEE = 0.6


def _tl_cameras(rooms, name, gadj, route, start_g, ncam):
    rng = random.Random(0x7E1)                          # its own: the rest of the house is drawn as before
    G = len(name)
    parent, order, seen = {start_g: None}, [start_g], {start_g}
    for u in order:
        for v in gadj[u]:
            if v not in seen:
                seen.add(v)
                parent[v] = u
                order.append(v)
    size = {}
    for u in reversed(order):
        size[u] = 1 + sum(size[v] for v in gadj[u] if parent.get(v) == u)
    nxt = {route[i]: route[i + 1] for i in range(len(route) - 1)}
    for g in range(G):
        r = rooms[name[g]]
        door = {d.to: d for d in r.doors}
        kids = [v for v in gadj[g] if parent.get(v) == g]
        fwd = nxt.get(g) if g in nxt else (max(kids, key=lambda v: size[v]) if kids else None)
        entry = door[name[parent[g]]] if parent[g] is not None else None
        cx, cz = (r.x0 + r.x1) / 2, (r.z0 + r.z1) / 2
        ex, ez = _door_xz(r, entry) if entry else (cx, cz)
        if fwd is None:                                  # a dead end: NOT TL's overhead (his pick, "TL's, no
            fx, fz = cx, cz                              # overhead") -- a low shot from the doorway, into the room
        else:
            fd = door[name[fwd]]
            fx, fz = _door_xz(r, fd)
            if fd.lock:                                  # the swap: from the lock, back at him
                fx, fz, ex, ez = ex, ez, fx, fz
        f = np.array([fx - ex, fz - ez])
        if np.linalg.norm(f) < 0.5:
            f = np.array([fx - cx, fz - cz])
        f = f / max(1e-6, np.linalg.norm(f))
        r.cams = [_tl_shot(r, z, f, rng) for z in _zones(r, ncam[name[g]])]


def _tl_shot(r, zone, f, rng):
    x0, z0, x1, z1 = zone
    c = np.array([(x0 + x1) / 2, (z0 + z1) / 2])
    hx, hz = (x1 - x0) / 2, (z1 - z0) / 2
    pts = [(x, y, z) for x in np.linspace(x0 + 0.35, x1 - 0.35, 5) for z in np.linspace(z0 + 0.35, z1 - 0.35, 5)
           for y in (0.05, 1.7) if free(r, x, z, 0.0)]
    e = 0.25
    clampx = lambda v: min(max(v, r.x0 + e), r.x1 - e)
    clampz = lambda v: min(max(v, r.z0 + e), r.z1 - e)
    best = None
    for _ in range(60):
        h_ = (rng.randrange(TL_GRID) - (TL_GRID - 1) / 2) / ((TL_GRID - 1) / 2)
        v_ = (rng.randrange(TL_GRID) - (TL_GRID - 1) / 2) / ((TL_GRID - 1) / 2)
        if f is None:                                    # overhead
            cell = 2 * max(hx, hz)
            cam = c + np.array([h_, v_]) * cell * PHI ** 4
            y = r.h * PHI + h_ * v_ * r.h * PHI ** 4
            tgt = c - np.array([h_, v_]) * cell / 2 * PHI ** 6
        else:
            side = np.array([f[1], -f[0]])
            ext = abs(f[0]) * hx + abs(f[1]) * hz        # the stretch's half-length along the route
            wid = abs(side[0]) * hx + abs(side[1]) * hz
            cam = c - f * ext * 2 + side * h_ * 2 * wid * PHI ** 4        # pushed back half a cell (a cell: 2 ext)
            y = r.h * PHI ** 5 + v_ * r.h * PHI ** 4
            tgt = c + f * ext * 2 - side * h_ * wid * PHI ** 6            # the next cell along, on the floor
        cxw, czw = clampx(cam[0]), clampz(cam[1])
        y = min(max(y, 0.45), r.h - 0.25)
        tx, tz = clampx(tgt[0]), clampz(tgt[1])
        if not free(r, cxw, czw, 0.05) or math.hypot(tx - cxw, tz - czw) < 0.8:
            continue
        yaw, pitch = aim(cxw, y, czw, tx, 0.0, tz)
        cam_ = R.Camera(cxw, y, czw, yaw, pitch, zone)
        see = sum(on_screen(cam_, q) and not _blocked(r, (cxw, y, czw), q) for q in pts) / max(1, len(pts))
        if see >= TL_SEE:
            return cam_
        if best is None or see > best[0]:
            best = (see, cam_)
    return best[1] if best else place_camera(r, zone, rng)


def summary(h):
    C = h["city"]
    lines = [f"house: {len(h['rooms'])} rooms, {sum(len(r.cams) for r in h['rooms'].values())} cameras, "
             f"start {h['start']}, the far end {h['core']}"]
    for kind, a, b, u in h["locks"]:
        lines.append(f"  {kind} lock {a}-{b}, its key in {u}")
    for nm in h["order"]:
        r = h["rooms"][nm]
        lines.append(f"  {nm} {r.x1 - r.x0:.0f}x{r.z1 - r.z0:.0f} {r.floor}/{r.wall} cams {len(r.cams)} boxes "
                     f"{len(r.boxes)} pawns {len(r.pawns)} doors " +
                     " ".join(f"{d.side}{'/' + d.via + '-' + d.stair if d.stair else ''}->{d.to}{'(' + d.lock + ')' if d.lock else ''}" for d in r.doors) +
                     (f" KEY {r.key[0]}" if r.key else ""))
    return "\n".join(lines)


if __name__ == "__main__":
    if sys.argv[1:2] == ["fold"]:
        h = generate_fold(*(int(a) for a in sys.argv[2:3]))
        print(summary(h))
        import collections
        print("fold:", h["fold"], "links between floors:",
              dict(collections.Counter(d.via for r in h["rooms"].values() for d in r.doors if d.stair == "up")))
    else:
        print(summary(generate(int(sys.argv[1]) if len(sys.argv) > 1 else SEED)))
