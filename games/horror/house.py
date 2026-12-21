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
import vertical as V  # noqa: E402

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


_GROUND = {}


def _ground(r):
    """what stands on the floor in his way: the furniture, and one footprint for each low run of struct (a staircase
    from the floor, a ladder's foot) -- cached while the room's boxes do not change"""
    key = (id(r), len(r.boxes))
    if key not in _GROUND:
        out = [b for b in r.boxes if b.kind == ""]
        for f_ in r.flights:
            if f_.lo == 0:
                out.append(R.Box(f_.x0, f_.z0, f_.x1, f_.z1, 1.0, kind="struct"))
        lows = [b for b in r.boxes if b.kind == "struct" and b.y0 < 1.7 and not any(
            f_.lo == 0 and f_.x0 <= b.x0 and b.x1 <= f_.x1 and f_.z0 <= b.z0 and b.z1 <= f_.z1 for f_ in r.flights)]
        _GROUND[key] = out + lows
    return _GROUND[key]


def free(r, x, z, rad=RADIUS):
    if x < r.x0 + rad or x > r.x1 - rad or z < r.z0 + rad or z > r.z1 - rad:
        return False
    return not any(b.x0 - rad < x < b.x1 + rad and b.z0 - rad < z < b.z1 + rad for b in _ground(r))
                                                           # (a gallery overhead is no obstacle; a low step is)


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
            if COVER:                                       # against the nearest wall: a free pillar hides him
                gaps = {"w": x - r.x0, "e": r.x1 - (x + s), "s": z - r.z0, "n": r.z1 - (z + s)}   # from most shots
                wall = min(gaps, key=gaps.get)                  # (full traversability, 2026-12-20)
                x = r.x0 if wall == "w" else (r.x1 - s if wall == "e" else x)
                z = r.z0 if wall == "s" else (r.z1 - s if wall == "n" else z)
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
        if COVER and _sliver(r, b):
            continue
        r.boxes.append(b)
        if not connected(r, keep):
            r.boxes.pop()


def _sliver(r, b, shut=2 * RADIUS, room=1.0):
    """does box b leave a gap he can only just squeeze into -- to a wall or another box, between `shut` (closed) and
    `room` (comfortable)? Such a strip is a spot almost no shot can see into (full traversability, 2026-12-20)"""
    gaps = [b.x0 - r.x0, r.x1 - b.x1, b.z0 - r.z0, r.z1 - b.z1]
    for o in r.boxes:
        if b.z0 < o.z1 and o.z0 < b.z1:                   # side by side in x
            gaps += [b.x0 - o.x1, o.x0 - b.x1]
        if b.x0 < o.x1 and o.x0 < b.x1:                   # side by side in z
            gaps += [b.z0 - o.z1, o.z0 - b.z1]
    return any(shut <= g_ < room for g_ in gaps if g_ >= 0)


def _zones(r, n):
    """n slabs across the room's long axis"""
    if r.x1 - r.x0 >= r.z1 - r.z0:
        xs = np.linspace(r.x0, r.x1, n + 1)
        return [(float(xs[i]), r.z0, float(xs[i + 1]), r.z1) for i in range(n)]
    zs = np.linspace(r.z0, r.z1, n + 1)
    return [(r.x0, float(zs[i]), r.x1, float(zs[i + 1])) for i in range(n)]


def opens(lock, held):
    """does a door's lock give way to the keys held (a Counter by kind): a kind's key, or a sector lock's combo"""
    if not lock:
        return True
    if isinstance(lock, str):
        return held[lock] >= 1
    return all(held[KEYS[i]] >= n for i, n in enumerate(lock))


def solve(rooms, start):
    """from the start, taking every key in reach and opening what the keys allow: is every room reached"""
    import collections
    held, seen, got = collections.Counter(), {start}, set()
    while True:
        grew = False
        for name in list(seen):
            r = rooms[name]
            if r.key and name not in got:
                got.add(name)
                held[r.key[0]] += 1
                grew = True
            for d in r.doors:
                if d.to not in seen and opens(d.lock, held):
                    seen.add(d.to)
                    grew = True
            for h_ in r.holes:
                if h_.to not in seen:
                    seen.add(h_.to)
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
        for h_ in rooms[u].holes:                          # a broken floor: down, never back
            if h_.to not in seen:
                seen.add(h_.to)
                stack.append(h_.to)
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


def _finish(rooms, name, gadj, route, start_g, gdanger, deep, rnd, budget, placed=False):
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
    I = [i for i in range(len(route) - 1) if hanging(i)] if not placed else []   # (placed: the sectors' own)
    pick = sorted({I[round(k * (len(I) - 1) / (len(KEYS) - 1))] for k in range(len(KEYS))}) if I else []
    locks = []
    for j, i in enumerate(pick):
        g_ = pick[j + 1] if j + 1 < len(pick) else len(route) - 1
        u = rnd.choice(hanging(i))
        locks.append((KEYS[j], route[g_ - 1], route[g_], u))
    for kind, a_, b_, u in locks:
        for x, y in ((a_, b_), (b_, a_)):
            for d in rooms[name[x]].doors:
                if d.to == name[y]:
                    d.lock = kind
        rooms[name[u]].key = (kind,)
    # every lock is NEEDED: without its key (and every later one) its far side cannot be reached -- a plaza's loop
    # must not walk round it
    for j, (kind, a_, b_, u) in enumerate(locks):
        assert name[b_] not in reach(rooms, name[start_g], set(KEYS[:j])), f"the {kind} lock can be walked round"
    # what each room holds: furniture, the key's spot, a pawn where it is deep, lamps
    for g in range(G):
        r = rooms[name[g]]
        keep = [_inside(r, d, STEP_IN) for d in r.doors if d.level == 0 or r.lift]
        tall = not _flat(r) and not r.lift
        if tall:                                          # (the feet of its stairs and ladders, on the floor)
            keep += [((f_.x0 + f_.x1) / 2, f_.z0 - 0.5) for f_ in r.flights if f_.lo == 0]
            keep += [ld.foot for ld in r.ladders if ld.lo == 0]
        cx, cz = (r.x0 + r.x1) / 2, (r.z0 + r.z1) / 2
        if r.key:
            spot = (round(rnd.uniform(r.x0 + 1, r.x1 - 1), 2), round(rnd.uniform(cz, r.z1 - 1), 2))
            for _ in range(200 if tall else 0):
                if free(r, *spot) and connected(r, keep + [spot]):
                    break
                spot = (round(rnd.uniform(r.x0 + 1, r.x1 - 1), 2), round(rnd.uniform(r.z0 + 1, r.z1 - 1), 2))
            r.key = (r.key[0], *spot)
            keep.append(spot)
        if r.lift:                                        # an elevator car: no one waits in it, nothing stands in it
            r.lamps = [R.Lamp(0.0, r.h - 0.2, 1.4, rgb=(1.0, 0.92, 0.75), power=2.2, key=True)]
            continue
        if g != start_g and gdanger[g] >= 3 and rnd.random() < 0.75:
            for _ in range(2 if (gdanger[g] >= 7 and len(gadj[g]) > 1) else 1):
                for _ in range(50):
                    p = (round(rnd.uniform(r.x0 + 0.8, r.x1 - 0.8), 2), round(rnd.uniform(r.z0 + 0.8, r.z1 - 0.8), 2))
                    if all(math.hypot(p[0] - a, p[1] - b) > 2.0 for a, b in keep) and (not tall or free(r, *p)):
                        r.pawns.append((p[0], p[1], rnd.randrange(1024)))
                        keep.append(p)
                        break
        _furnish(r, rnd, keep)
        look = LOOK[min(len(LOOK) - 1, gdanger[g] * len(LOOK) // (deep + 1))]
        area = (r.x1 - r.x0) * (r.z1 - r.z0)
        power = (2.0 + area / 8.0) * (1.0 - 0.35 * gdanger[g] / deep)
        lx, lz = rnd.uniform(cx - 1, cx + 1), rnd.uniform(cz - 1, cz + 1)
        r.lamps = [R.Lamp(lx, r.h - 0.4, lz, rgb=getattr(r, "lamp_rgb", None) or look[3], power=power, key=True)]
        if area > 30 or rnd.random() < 0.4:
            cx2, cz2 = rnd.choice(((r.x0 + 0.4, r.z0 + 0.4), (r.x1 - 0.4, r.z1 - 0.4), (r.x0 + 0.4, r.z1 - 0.4)))
            r.lamps.append(R.Lamp(cx2, 2.0, cz2, rgb=rnd.choice(((0.55, 0.7, 1.0), (1.0, 0.5, 0.35), (0.6, 1.0, 0.7))),
                                  power=1.8))
        if tall:                                          # under each gallery, and on it: lamps along the walls
            for k_, y_ in enumerate(r.levels):
                for zl in (r.z0 + 1.0, r.z1 - 1.0):
                    r.lamps.append(R.Lamp(cx, y_ + V.STOREY - V.SLAB - 0.35, zl, rgb=r.lamps[0].rgb,
                                          power=2.2 * (1.0 - 0.35 * gdanger[g] / deep)))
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


# ---- the SECTOR house (his, 2026-12-20: "is the house room based on the sectors we have in TND?" -- "yes thats
# right"; asked, "Sector = wing" and "Flat first"). games/tnd/citysectors.py's city (his design of 2026-12-16) at a
# house's size: a room a node (a courtyard's 2 x 2 one great hall, as in generate()), a SECTOR a WING -- its theme the
# rooms' materials and lamp, its danger theirs. Its locks are the sectors': a door between two wings asks for a COMBO,
# counts of the three kinds held (keys are kept, not spent -- citysectors' reading, MINE); its keys lie where it put
# them (another room of the same wing if two fall in one, or in the start); its SHORTCUTS are doors the plan's tree
# does not have, all locked. The themes' looks are MINE, placeholders.
SECTOR_SEED, SECTOR_SIZE = 1, 15
SECTOR_FLOORS = __import__("os").environ.get("HORROR_SECTOR_FLOORS", "1") != "0"
SECTOR_FLOOR = {"industrial": 0, "laboratory": 0, "urban": 1, "civic": 1, "harbour": 1, "arcade": 2, "medical": 2}
THEME_LOOK = {   # theme -> floor, wall, key lamp
    "urban": ("tile", "plaster", (1.0, 0.78, 0.5)), "arcade": ("tile", "paper", (1.0, 0.55, 0.85)),
    "laboratory": ("tile", "metal", (0.75, 0.88, 1.0)), "medical": ("tile", "plaster", (0.82, 1.0, 0.92)),
    "industrial": ("stone", "metal", (1.0, 0.8, 0.5)), "civic": ("wood", "paper", (1.0, 0.88, 0.65)),
    "harbour": ("stone", "stone", (0.62, 0.8, 1.0)),
}


def generate_sectors(seed=SECTOR_SEED, size=SECTOR_SIZE, budget=CAM_BUDGET):
    import citysectors as CS
    city_ = CS.build(size, seed)
    C, lab = city_["C"], city_["lab"]
    rnd = random.Random(seed ^ 0x5EC7012)
    N = size * size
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
    name = [f"w{lab[members[names[g]][0]]:02d}-{g:03d}" for g in range(G)]
    wing = [lab[members[names[g]][0]] for g in range(G)]
    gadj, edges, short = [[] for _ in range(G)], {}, set()
    for n in range(N):
        for m in C.adj[n]:
            g, h_ = grp[n], grp[m]
            if g != h_ and (g, h_) not in edges:
                edges[(g, h_)] = (n, _side(C, n, m))
                gadj[g].append(h_)
    tree_k = [len(a) for a in gadj]
    for (sa, sb), (u, v) in city_["shortcuts"].items():
        g, h_ = grp[u], grp[v]
        if (g, h_) not in edges:
            edges[(g, h_)], edges[(h_, g)] = (u, _side(C, u, v)), (v, _side(C, v, u))
            gadj[g].append(h_)
            gadj[h_].append(g)
            short |= {(g, h_), (h_, g)}
    gdanger = [max(C.danger[n] for n in members[names[g]]) for g in range(G)]
    deep = max(C.danger) or 1
    # ON FLOORS (his "do all these", 2026-12-20): a wing's floor by its theme; where two wings meet across floors the
    # lower room grows galleries, and a staircase (a ladder from a dead end) climbs to the door into the upper wing --
    # each room stays a room, so a sector's lock stays a door; into the deep rooms an elevator car rides between them
    fl = [SECTOR_FLOOR.get(CS.THEMES[city_["theme"][wing[g]]], 1) if SECTOR_FLOORS else 0 for g in range(G)]
    gdanger = [min(deep, gdanger[g] + FLOOR_DANGER[fl[g]]) for g in range(G)]
    cross = {}
    for g in range(G):
        for h_ in gadj[g]:
            if g < h_ and fl[g] != fl[h_]:
                lo_, up_ = (g, h_) if fl[g] < fl[h_] else (h_, g)
                via = "ladder" if (tree_k[lo_] == 1 or tree_k[up_] == 1) else (
                    "elevator" if max(gdanger[g], gdanger[h_]) >= ELEVATOR_DANGER else "stairs")
                cross[(g, h_)] = cross[(h_, g)] = (lo_, up_, fl[up_] - fl[lo_], via)
    need = [max([c[2] for k_, c in cross.items() if k_[0] == g and c[0] == g and c[3] != "elevator"] or [0])
            for g in range(G)]
    rooms = {}
    for g in range(G):
        n = members[names[g]][0]
        k = tree_k[g]
        if names[g][0] == "p":
            w, d = rnd.choice(((12.0, 12.0), (12.0, 14.0), (14.0, 12.0)))
            h = 4.2
        elif k == 1:
            w, d = rnd.choice(((5.0, 5.0), (5.0, 6.0), (6.0, 5.0)))
            h = 3.0
        elif k == 2 and C.piece(n)[0] == city.STRAIGHT:
            long = rnd.choice((9.0, 10.0, 11.0))
            w, d = (3.4, long) if C.piece(n)[1] % 2 == 0 else (long, 3.4)
            h = rnd.choice((3.0, 3.2))
        else:
            w, d = rnd.choice(((7.0, 8.0), (8.0, 9.0), (9.0, 8.0), (8.0, 10.0), (10.0, 8.0)))
            h = rnd.choice((3.0, 3.2, 3.6))
        th = CS.THEMES[city_["theme"][wing[g]]]
        flr, wl, lamp = THEME_LOOK[th]
        amb = LOOK[min(len(LOOK) - 1, gdanger[g] * len(LOOK) // (deep + 1))][2]
        if need[g]:
            via = "ladder" if tree_k[g] == 1 else "stairs"
            links = [(i, i + 1, via) for i in range(need[g])]
            w, d = V.tall_size(need[g] + 1, need[g] if via == "stairs" else 0, need[g] if via == "ladder" else 0,
                               (max(10.0, w), max(12.0, d)))
        r = R.Room(name[g], -w / 2, 0.0, w / 2, d, h, floor=flr, wall=wl, ambient=amb)
        r.danger, r.wing, r.theme, r.lamp_rgb, r.level = gdanger[g], wing[g], th, lamp, fl[g]
        if need[g]:
            r.levels = [V.STOREY * i for i in range(need[g] + 1)]
            V.build_tall(r, links)
        rooms[name[g]] = r
    cars = []
    for g in range(G):
        r = rooms[name[g]]
        for h_ in gadj[g]:
            n, s_ = edges[(g, h_)]
            lev = 0
            if (g, h_) in cross:
                lo_, up_, dif, via = cross[(g, h_)]
                if via == "elevator":
                    if g == lo_:
                        cars.append((g, h_))
                    continue
                lev = dif if g == lo_ else 0
            lo, hi = (r.x0, r.x1) if s_ in "ns" else (r.z0, r.z1)
            if names[g][0] == "p":
                px, py = C.plazas[names[g][1]]
                half = (C.xy(n)[0] - px) if s_ in "ns" else (C.xy(n)[1] - py)
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if half == 0 else (mid, hi)
            if lev:
                lo, hi = (r.x0, r.x1) if s_ in "ns" else (r.z0, r.z1)
            taken = [d_.at for d_ in r.doors if d_.side == s_ and d_.level == lev]
            for _ in range(100):
                at = round(rnd.uniform(lo + 1.0, hi - 1.0), 2)
                if all(abs(at - t_) > 1.8 for t_ in taken):
                    break
            r.doors.append(R.Door(s_, at, name[h_], -1, shortcut=(g, h_) in short, level=lev))
    for lo_, up_ in cars:                                # a car between them: a door into it in each, on its floor
        nm = f"lift-{lo_:03d}-{up_:03d}"
        car = V.car(nm, [fl[lo_], fl[up_]])
        car.danger, car.wing = max(gdanger[lo_], gdanger[up_]), -1
        rooms[nm] = car
        name.append(nm)
        wing.append(-1)
        gdanger.append(car.danger)
        tree_k.append(2)
        for k_, g in enumerate((lo_, up_)):
            r = rooms[name[g]]
            use = {s_: sum(1 for o in r.doors if o.side == s_ and o.level == 0) for s_ in "nsew"}
            if r.x1 - r.x0 < 4:
                use["e"] = use["w"] = 99
            if r.z1 - r.z0 < 4:
                use["n"] = use["s"] = 99
            s_ = min("nsew", key=lambda x: (use[x], rnd.random()))
            lo, hi = (r.x0, r.x1) if s_ in "ns" else (r.z0, r.z1)
            taken = [d_.at for d_ in r.doors if d_.side == s_ and d_.level == 0]
            for _ in range(100):
                at = round(rnd.uniform(lo + 1.0, hi - 1.0), 2)
                if all(abs(at - t_) > 1.8 for t_ in taken):
                    break
            r.doors.append(R.Door(s_, at, nm, -1, via="car"))
            car.doors.append(R.Door("s", 0.0, name[g], -1, via="car", level=k_))
    G = len(name)
    for g in range(G):
        for d in rooms[name[g]].doors:
            d.to_door = next(i for i, e in enumerate(rooms[d.to].doors) if e.to == name[g])
    gadj = [sorted({name.index(d_.to) for d_ in rooms[name[g]].doors}) for g in range(G)]
    # the sectors' locks, on every door between the two wings
    locks = {}
    car_ends = {nm_: [name.index(d_.to) for d_ in rooms[nm_].doors] for nm_ in name if rooms[nm_].lift}
    for g in range(G):
        for d in rooms[name[g]].doors:
            h_ = name.index(d.to)
            wg, wh = wing[g], wing[h_]
            if rooms[name[g]].lift or rooms[d.to].lift:          # (a car: the crossing it rides; locked at the
                c_ = name[g] if rooms[name[g]].lift else d.to    # door between the car and the upper room)
                a_, b_ = car_ends[c_]
                if name.index(c_) == g:
                    if h_ != b_:
                        continue
                elif g != b_:
                    continue
                wg, wh = wing[a_], wing[b_]
            k = tuple(sorted((wg, wh)))
            if wg != wh and k in city_["combo"]:
                d.lock = tuple(city_["combo"][k])
                if g < h_:
                    locks[(g, h_)] = d.lock
    start_g, core_g = grp[C.start], grp[C.core]
    # the keys: where citysectors put them; a second in one room goes to another room of its wing (a dead end first)
    have = set()
    for kk in city_["keys"]:
        g = grp[kk["node"]]
        if g in have or g == start_g:
            pool = [h_ for h_ in range(G) if wing[h_] == wing[g] and h_ not in have and h_ != start_g]
            assert pool, f"no room left for a key in wing {wing[g]}"
            pool.sort(key=lambda h_: (tree_k[h_] != 1, h_))
            g = pool[0]
        have.add(g)
        rooms[name[g]].key = (KEYS[kk["kind"]],)
    route = []
    for n in C.route:
        if not route or route[-1] != grp[n]:
            if route and grp[n] not in gadj[route[-1]]:              # (ridden: the car between them)
                route.append(next(c for c in gadj[route[-1]] if c in gadj[grp[n]] and rooms[name[c]].lift))
            route.append(grp[n])
    _finish(rooms, name, gadj, route, start_g, gdanger, deep, rnd, budget, placed=True)
    C.start_room, C.core_room = start_g, core_g
    combo_s = lambda c: "+".join(f"{n}{KEYS[i][0]}" for i, n in enumerate(c) if n) or "-"
    return dict(rooms=rooms, order=name, start=name[start_g], core=name[core_g], city=C, sectors=city_,
                locks=[(combo_s(c) + (" shortcut" if (a, b) in short else ""), name[a], name[b], "-")
                       for (a, b), c in sorted(locks.items())])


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
    if VERT:
        return _fold_vertical(seed, C, cell, stats, gadj, how, route, dist, gdanger, deep, start_g, core_g, budget)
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


# ---- VERTICALITY (his, 2026-12-20, "do all these"; vertical.py): the fold's stacks walked, climbed and ridden ----
# Two cells the fold stacks and joins by STAIRS or a LADDER are one TALL ROOM (each cell a level of it: its doors open
# on that level; the link a flight through the void, or a ladder at its edge) -- RE's hall, a stair you walk up; a
# column of three or four is an ATRIUM. Cells joined by an ELEVATOR keep their rooms, and an elevator CAR serves them:
# a door into it on each floor, a panel inside. DROPS: a few floors broken through, one way down, where no lock is
# walked round. FLOORS WITH CHARACTER: the basement stone and cold, the top floor wood and paper (FLOOR_LOOK), and
# danger rises with depth. HORROR_VERT=0 brings back the fold of doors painted as stairs. The looks are MINE.
VERT = __import__("os").environ.get("HORROR_VERT", "1") != "0"
FLOOR_LOOK = {0: ("stone", "stone", (0.62, 0.8, 1.0)), 1: ("tile", "plaster", (1.0, 0.84, 0.6)),
              2: ("tile", "metal", (0.8, 1.0, 0.9)), 3: ("wood", "paper", (1.0, 0.78, 0.52))}
FLOOR_DANGER = {0: 3, 1: 1, 2: 0, 3: 0}     # danger added by depth (of 0..11)
DROPS = 3
OPP = {"n": "s", "s": "n", "e": "w", "w": "e"}


def _assemble(cells, hedges, vlinks, danger, rnd, look_of=None):
    """rooms from plan cells. cells: [(floor, x, z)]; hedges: [(g, h, side)] (side: h's wall from g); vlinks:
    [(g, h, via)] (g below h). -> rooms {name: Room}, names, gadj (room indices), room_of[g], level_of[g]"""
    G = len(cells)
    par = list(range(G))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    members = lambda root: [g for g in range(G) if find(g) == root]
    lifts = []
    for g, h_, via in sorted(vlinks, key=lambda t: (t[2] == "elevator", t)):
        if via in ("stairs", "ladder"):
            a, b = find(g), find(h_)
            floors_a = {cells[x][0] for x in members(a)}
            floors_b = {cells[x][0] for x in members(b)}
            if a != b and not floors_a & floors_b:
                par[b] = a
                continue
            via = "elevator"                              # (a level taken twice: ridden instead)
        lifts.append((g, h_))
    lp = list(range(G))
    def lfind(a):
        while lp[a] != a:
            lp[a] = lp[lp[a]]
            a = lp[a]
        return a
    for g, h_ in lifts:
        lp[lfind(h_)] = lfind(g)
    groups = {}
    for g in range(G):
        groups.setdefault(find(g), []).append(g)
    rooms, names, room_of, level_of = {}, [], [0] * G, [0] * G
    inner = {}                                            # room -> its links inside: (lo level, hi level, via)
    for root, gs in sorted(groups.items(), key=lambda kv: min(kv[1])):
        gs.sort(key=lambda g: cells[g][0])
        f0 = cells[gs[0]][0]
        for g in gs:
            room_of[g], level_of[g] = len(names), cells[g][0] - f0
        x, z = cells[gs[0]][1], cells[gs[0]][2]
        nm = f"f{f0}-{x}{z}" if len(gs) == 1 else f"t{f0}{cells[gs[-1]][0]}-{x}{z}"
        names.append(nm)
        inner[nm] = [(level_of[g], level_of[h_], via) for g, h_, via in vlinks
                     if find(g) == root and find(h_) == root]
    nroom0 = len(names)
    lgroups = {}
    for g, h_ in lifts:
        lgroups.setdefault(lfind(g), set()).update((g, h_))
    cars = []
    for root, gs in sorted(lgroups.items(), key=lambda kv: min(kv[1])):
        gs = sorted(gs, key=lambda g: cells[g][0])
        nm = f"lift-{cells[gs[0]][1]}{cells[gs[0]][2]}" + ("" if f"lift-{cells[gs[0]][1]}{cells[gs[0]][2]}" not in names
                                                          else f"-{len(cars)}")
        names.append(nm)
        cars.append((nm, gs))
    # the doors, as specs first: (room, side, level, to room, pair id, via); then each room's size; then their places
    specs = {nm: [] for nm in names}
    pid = 0
    for g, h_, side in hedges:
        A, B = names[room_of[g]], names[room_of[h_]]
        specs[A].append([side, level_of[g], B, pid, ""])
        specs[B].append([OPP[side], level_of[h_], A, pid, ""])
        pid += 1
    for nm, gs in cars:
        for k, g in enumerate(gs):
            A = names[room_of[g]]
            specs[A].append([None, level_of[g], nm, pid, "car"])
            specs[nm].append(["s", k, A, pid, "car"])
            pid += 1
    for i, nm in enumerate(names):
        gs = sorted((g for g in range(G) if room_of[g] == i), key=lambda g: cells[g][0]) if i < nroom0 else []
        dg = max(danger[g] for g in gs) if gs else max(danger[g] for c_nm, cg in cars if c_nm == nm for g in cg)
        if i >= nroom0:
            gsl = next(cg for c_nm, cg in cars if c_nm == nm)
            r = V.car(nm, [cells[g][0] for g in gsl])
            r.danger = dg
            r.cells = []
            rooms[nm] = r
            continue
        f0 = cells[gs[0]][0]
        fl, wl, lamp = (look_of or FLOOR_LOOK)[f0]
        amb = LOOK[min(len(LOOK) - 1, dg * len(LOOK) // 12)][2]
        sides = [sp[0] for sp in specs[nm] if sp[0]]
        k = len(specs[nm])
        if len(gs) > 1:
            links = inner[nm]
            w, d = V.tall_size(len(range(f0, cells[gs[-1]][0] + 1)),
                               sum(1 for t in links if t[2] == "stairs"), sum(1 for t in links if t[2] == "ladder"))
            r = R.Room(nm, -w / 2, 0.0, w / 2, d, 3.2, floor=fl, wall=wl, ambient=amb)
            r.levels = [V.STOREY * j for j in range(cells[gs[-1]][0] - f0 + 1)]
            V.build_tall(r, links)
        elif k == 1:
            w, d = rnd.choice(((5.0, 5.0), (5.0, 6.0), (6.0, 5.0)))
            r = R.Room(nm, -w / 2, 0.0, w / 2, d, 3.0, floor=fl, wall=wl, ambient=amb)
        elif k == 2 and sorted(sides) in (["n", "s"], ["e", "w"]):
            long = rnd.choice((9.0, 10.0, 11.0))
            w, d = (3.4, long) if sides[0] in "ns" else (long, 3.4)
            r = R.Room(nm, -w / 2, 0.0, w / 2, d, rnd.choice((3.0, 3.2)), floor=fl, wall=wl, ambient=amb)
        else:
            w, d = rnd.choice(((7.0, 8.0), (8.0, 9.0), (9.0, 8.0), (8.0, 10.0), (10.0, 8.0)))
            r = R.Room(nm, -w / 2, 0.0, w / 2, d, rnd.choice((3.0, 3.2, 3.6)), floor=fl, wall=wl, ambient=amb)
        r.danger, r.level, r.lamp_rgb = dg, f0, lamp
        r.cells = [cells[g] for g in gs]
        rooms[nm] = r
    # the doors' places: a car's doorway, a wall for each elevator door (the one with fewest at its level), apart
    made = {}
    for nm in names:
        r = rooms[nm]
        for sp in specs[nm]:
            side, lev, to, p_, via = sp
            if side is None:
                use = {s_: sum(1 for o in specs[nm] if o[0] == s_ and o[1] == lev) for s_ in "nsew"}
                if r.x1 - r.x0 < 4:
                    use["e"] = use["w"] = 99
                if r.z1 - r.z0 < 4:
                    use["n"] = use["s"] = 99
                side = sp[0] = min("nsew", key=lambda s_: (use[s_], rnd.random()))
            if r.lift:
                at = 0.0
            else:
                lo, hi = (r.x0, r.x1) if side in "ns" else (r.z0, r.z1)
                taken = [d_.at for d_ in r.doors if d_.side == side and d_.level == lev]
                for _ in range(100):
                    at = round(rnd.uniform(lo + 1.0, hi - 1.0), 2)
                    if all(abs(at - t_) > 1.8 for t_ in taken):
                        break
            dr = R.Door(side, at, to, -1, level=lev, via=via)
            r.doors.append(dr)
            made[(p_, nm)] = (dr, len(r.doors) - 1)
    for (p_, nm), (dr, i) in made.items():
        other = next((d2, j) for (q_, n2), (d2, j) in made.items() if q_ == p_ and n2 != nm)
        dr.to_door = other[1]
    gadj = [sorted({names.index(d_.to) for d_ in rooms[nm].doors}) for nm in names]
    return rooms, names, gadj, room_of, level_of


def _fold_vertical(seed, C, cell, stats, cgadj, how, croute, dist, cdanger, deep, start_c, core_c, budget):
    rnd = random.Random(seed ^ 0xF01D ^ 0x7A11)
    G = len(cell)
    # each floor-to-floor link: a LADDER from a dead end, an ELEVATOR into the deep rooms, STAIRS everywhere else
    # (the rule of the doors-as-stairs fold, kept)
    vlinks, hedges = [], []
    for g in range(G):
        for m in cgadj[g]:
            h_ = how[(g, m)]
            if h_ == "up":
                via = "ladder" if (len(cgadj[g]) == 1 or len(cgadj[m]) == 1) else (
                    "elevator" if max(cdanger[g], cdanger[m]) >= ELEVATOR_DANGER else "stairs")
                vlinks.append((g, m, via))
            elif h_ in "nsew" and g < m:
                hedges.append((g, m, h_))
    danger = [min(deep, cdanger[g] + FLOOR_DANGER[cell[g][2]]) for g in range(G)]
    cells = [(cell[g][2], cell[g][0], cell[g][1]) for g in range(G)]
    rooms, name, gadj, room_of, level_of = _assemble(cells, hedges, vlinks, danger, rnd)
    route = []
    for g in croute:
        if not route or route[-1] != room_of[g]:
            if route and room_of[g] not in gadj[route[-1]]:          # (ridden: the car between them)
                route.append(next(c for c in gadj[route[-1]] if c in gadj[room_of[g]] and rooms[name[c]].lift))
            route.append(room_of[g])
    start_g, core_g = room_of[start_c], room_of[core_c]
    gd = [rooms[nm].danger for nm in name]
    locks = _finish(rooms, name, gadj, route, start_g, gd, deep, rnd, budget)
    # drops: a floor broken through, one way down, between stacked rooms not otherwise joined
    drnd = random.Random(seed ^ 0xD20F)
    by_cell = {c: nm for nm in name for c in rooms[nm].cells}
    cands = []
    for nm in name:
        r = rooms[nm]
        if len(r.cells) != 1 or nm == name[start_g] or r.lift:
            continue
        f, x, z = r.cells[0]
        below = by_cell.get((f - 1, x, z))
        if below and len(rooms[below].cells) == 1 and below not in {d_.to for d_ in r.doors}:
            cands.append((nm, below))
    drnd.shuffle(cands)
    made = 0
    for up_, dn in cands:
        if made >= DROPS:
            break
        U, D = rooms[up_], rooms[dn]
        spot = _hole_spot(U, drnd)
        land = _land_spot(D, drnd)
        if not spot or not land:
            continue
        hx, hz = spot
        U.holes.append(R.Hole(hx - 0.5, hz - 0.5, hx + 0.5, hz + 0.5, dn, *land))
        ok = all(name[b_] not in reach(rooms, name[start_g], set(KEYS[:j])) for j, (kind, a_, b_, u) in enumerate(locks))
        if not ok or not solve(rooms, name[start_g]):
            U.holes.pop()
            continue
        D.ceil_holes.append((land[0] - 0.6, land[1] - 0.6, land[0] + 0.6, land[1] + 0.6))
        made += 1
    C.start_room, C.core_room = start_g, core_g
    # a MAP a floor (his pick, "Visited + map items"): in a room of that floor with no key, a dead end if there is one
    mrnd = random.Random(seed ^ 0x3A9)
    for f in range(4):
        cand = [g for g in range(len(name)) if rooms[name[g]].level == f and g != start_g and not rooms[name[g]].key
                and not rooms[name[g]].lift]
        ends = [g for g in cand if len(gadj[g]) == 1]
        r = rooms[name[mrnd.choice(ends or cand)]]
        doors_in = [_inside(r, d, STEP_IN) for d in r.doors if d.level == 0]
        for _ in range(400):
            spot = (round(mrnd.uniform(r.x0 + 0.8, r.x1 - 0.8), 2), round(mrnd.uniform(r.z0 + 0.8, r.z1 - 0.8), 2))
            if free(r, *spot) and all(math.hypot(spot[0] - px_, spot[1] - pz_) > 1.0 for px_, pz_, _ in r.pawns) \
                    and connected(r, doors_in + [spot]) and not any(_in_hole(h_, *spot) for h_ in r.holes):
                break
        r.key = (f"map{f}", *spot)
    return dict(rooms=rooms, order=name, start=name[start_g], core=name[core_g],
                locks=[(k, name[a_], name[b_], name[u]) for k, a_, b_, u in locks], city=C, fold=stats, vertical=True)


def _in_hole(h_, x, z, m=0.6):
    return h_.x0 - m < x < h_.x1 + m and h_.z0 - m < z < h_.z1 + m


def _hole_spot(r, rnd):
    """a square metre of floor clear of furniture, doors, the key, the pawns"""
    ins = [_inside(r, d, STEP_IN) for d in r.doors]
    for _ in range(200):
        x = round(rnd.uniform(r.x0 + 1.2, r.x1 - 1.2) * 2) / 2
        z = round(rnd.uniform(r.z0 + 1.2, r.z1 - 1.2) * 2) / 2
        if not all(free(r, x + a, z + b) for a in (-0.6, 0, 0.6) for b in (-0.6, 0, 0.6)):
            continue
        if any(math.hypot(x - a, z - b) < 1.6 for a, b in ins):
            continue
        if r.key and math.hypot(x - r.key[1], z - r.key[2]) < 1.5:
            continue
        if any(math.hypot(x - a, z - b) < 1.5 for a, b, _ in r.pawns):
            continue
        if not connected(r, ins):
            continue
        return x, z
    return None


def _land_spot(r, rnd):
    for _ in range(200):
        x, z = rnd.uniform(r.x0 + 1.0, r.x1 - 1.0), rnd.uniform(r.z0 + 1.0, r.z1 - 1.0)
        if free(r, x, z) and connected(r, [_inside(r, d, STEP_IN) for d in r.doors if d.level == 0] + [(x, z)]):
            return round(x, 2), round(z, 2)
    return None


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
        if COVER == "grow":
            r.cams = _cover_room(r, f, rng)
            if SHAFT and not _flat(r):
                r.cams = _shaft_shots(r) + r.cams
        elif COVER:
            r.cams = [c for z in _zones(r, ncam[name[g]]) for c in _cover(r, z, f, rng)]
        else:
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


# ---- FULL TRAVERSABILITY (his, 2026-12-20: "make sure the camera positions allows for full traversability while
# keeping the cinematic angles"). The cart shows the camera whose zone he stands in, and keeps the one it has until he
# is HYST past its edge. So a camera is accepted only if, from EVERY spot of its zone (grown by HYST) where he can
# stand, his whole body is in its picture -- feet and head on the screen -- and his chest is not hidden behind
# anything taller than it. The shot is still drawn from Terminal Limit's grid (_tl_cands); if none of COVER_TRIES
# sees all of the zone -- along the route, or TL's reverse shot back along it -- the zone is cut in two across its long axis and each half gets its own TL shot. Last, if a
# piece too small to cut still is not seen whole, the high corners are tried (the old shots); what is left uncovered
# is counted in COVER_LOG and printed. HORROR_COVER=0 brings back TL_SEE's 60%. The numbers are MINE.
COVER = {"0": "", "split": "split"}.get(__import__("os").environ.get("HORROR_COVER", "grow"), "grow")
COVER_TRIES, COVER_STEP, COVER_MIN, COVER_MARGIN = 240, 0.25, 1.0, 0.94
HYST_M = 0.3                                            # gen_horror's HYST
COVER_DRAWS = int(__import__("os").environ.get("HORROR_DRAWS", "10"))   # TL draws a (direction, stretch, near/far)
COVER_PLAN = float(__import__("os").environ.get("HORROR_PLAN", "0.02"))   # the plan's frame this much slimmer than the proof's
COVER_BODY = tuple(float(v) for v in __import__("os").environ.get("HORROR_BODY", "0.05,1.75").split(","))  # feet, head
COVER_LOG = {"zones": 0, "split": 0, "corner": 0, "short": [], "spots": 0}


def _flat(r):
    return len(r.levels) == 1 and not any(b.kind for b in r.boxes)


def _stand_spots(r, zone, grow=HYST_M, step=COVER_STEP, L=0):
    """the spots of the room's grid (from its corner) in zone, grown, where he can stand on level L: (x, z, his
    height there) each"""
    x0, z0, x1, z1 = zone                                # (the room's grid, from its corner, whatever the zone)
    xs = np.arange(r.x0 + step / 2, r.x1, step)
    zs = np.arange(r.z0 + step / 2, r.z1, step)
    xs = xs[(xs >= x0 - grow) & (xs <= x1 + grow)]
    zs = zs[(zs >= z0 - grow) & (zs <= z1 + grow)]
    if _flat(r):
        return np.array([(x, z, 0.0) for x in xs for z in zs if free(r, x, z)]).reshape(-1, 3)
    cs = V.codes(r)
    return np.array([(x, z, V.height(r, cs, x, z, L)) for x in xs for z in zs
                     if V.can_stand(r, cs, x, z, L)]).reshape(-1, 3)


def _occluders(r):
    """what hides him: furniture taller than his chest; galleries and treads -- but not a ladder's rails and rungs or
    a gallery's railing (thin: he is seen between them)"""
    return [b for b in r.boxes if (b.kind == "" and b.h > 1.1)
            or (b.kind == "struct" and min(b.x1 - b.x0, b.z1 - b.z0) > 0.1)]


def _sees(r, cam, P, margin=COVER_MARGIN, pad=0.0):
    """for each spot (x, z[, his height]) of P: is his whole body in cam's picture (within `margin` of its edges), and
    his chest not hidden"""
    if len(P) == 0:
        return np.ones(0, bool)
    Y = P[:, 2] if P.shape[1] > 2 else np.zeros(len(P))
    ok = np.ones(len(P), bool)
    t = cam.yaw * 2 * math.pi / 1024
    u = cam.pitch * 2 * math.pi / 1024
    for y in COVER_BODY:
        dx, dy, dz = P[:, 0] - cam.x, Y + y - cam.y, P[:, 1] - cam.z
        c, s_ = math.cos(-t), math.sin(-t)
        dx, dz = dx * c - dz * s_, dx * s_ + dz * c
        c, s_ = math.cos(-u), math.sin(-u)
        dy, dz = dy * c - dz * s_, dy * s_ + dz * c
        with np.errstate(divide="ignore", invalid="ignore"):
            ok &= (dz > 0.3) & (np.abs(dx / dz * FOCAL) < W / 2 * margin) & (np.abs(dy / dz * FOCAL) < H / 2 * margin)
    a = np.array([cam.x, cam.y, cam.z])
    Q = np.column_stack([P[:, 0], Y + 1.1, P[:, 1]])
    d = Q - a
    L = np.linalg.norm(d, axis=1)
    d = d / L[:, None]
    lo, hi = _occ_arrays(r)
    if len(lo):                                          # every box at once (paint._hits_box's test, broadcast)
        lo = lo - np.array([pad, 0, pad]); hi = hi + np.array([pad, 0, pad])
        for k in range(0, len(lo), 64):
            l_, h_ = lo[k:k + 64], hi[k:k + 64]
            with np.errstate(divide="ignore", invalid="ignore"):
                t1 = (l_[None] - a) / d[:, None]; t2 = (h_[None] - a) / d[:, None]
            tn = np.nanmax(np.minimum(t1, t2), -1); tf = np.nanmin(np.maximum(t1, t2), -1)
            hit = (tn < tf) & (tf > 1e-3) & (tn < L[:, None] - 1e-3)
            ok &= ~hit.any(1)
    return ok


_OCC = {}


def _occ_arrays(r):
    key = (id(r), len(r.boxes))
    if key not in _OCC:
        bs = _occluders(r)
        _OCC[key] = (np.array([[b.x0, b.y0, b.z0] for b in bs]).reshape(-1, 3),
                     np.array([[b.x1, b.y0 + b.h, b.z1] for b in bs]).reshape(-1, 3))
    return _OCC[key]


def _in_struct(r, x, y, z):
    return any(b.kind == "struct" and b.x0 <= x <= b.x1 and b.z0 <= z <= b.z1 and b.y0 - 0.1 <= y <= b.y0 + b.h + 0.1
               for b in r.boxes)


def _tl_cands(r, zone, f, rng, n, far=False, base=0.0, hh=None, level=0):
    """Terminal Limit's shots for this zone (as _tl_shot draws them), n draws. far: the same composition stood
    farther back along the route (up to the wall: clamped) and aimed at the zone's middle -- a wide zone does not fit
    TL's half-a-cell pull-back at this lens"""
    x0, z0, x1, z1 = zone
    c = np.array([(x0 + x1) / 2, (z0 + z1) / 2])
    hx, hz = (x1 - x0) / 2, (z1 - z0) / 2
    e = 0.25
    clampx = lambda v: min(max(v, r.x0 + e), r.x1 - e)
    clampz = lambda v: min(max(v, r.z0 + e), r.z1 - e)
    side = np.array([f[1], -f[0]])
    ext = abs(f[0]) * hx + abs(f[1]) * hz
    wid = abs(side[0]) * hx + abs(side[1]) * hz
    for _ in range(n):
        h_ = (rng.randrange(TL_GRID) - (TL_GRID - 1) / 2) / ((TL_GRID - 1) / 2)
        v_ = (rng.randrange(TL_GRID) - (TL_GRID - 1) / 2) / ((TL_GRID - 1) / 2)
        back = ext * 2 + (rng.random() * 2 * max(r.x1 - r.x0, r.z1 - r.z0) if far else 0.0)
        cam = c - f * back + side * h_ * 2 * wid * PHI ** 4
        H_ = r.h if hh is None else hh
        y = base + H_ * PHI ** 5 + v_ * H_ * PHI ** 4
        tgt = c + (f * ext * 0.5 if far else f * ext * 2) - side * h_ * wid * PHI ** 6
        cxw, czw = clampx(cam[0]), clampz(cam[1])
        y = min(max(y, base + 0.45), base + H_ - 0.25)
        tx, tz = clampx(tgt[0]), clampz(tgt[1])
        if not free(r, cxw, czw, 0.05) or math.hypot(tx - cxw, tz - czw) < 0.8:
            continue
        if hh is not None and _in_struct(r, cxw, y, czw):
            continue
        yaw, pitch = aim(cxw, y, czw, tx, base, tz)
        yield R.Camera(cxw, y, czw, yaw, pitch, zone, level)


def _cands(r, zone, f, rng, per=None):
    """the TL shots tried for a zone: looking along the route, then back along it (TL's reverse shot), then toward each
    of the room's doors (TL's camera looks at the door it leads to); each near (TL's pull-back) and far"""
    x0, z0, x1, z1 = zone
    c = np.array([(x0 + x1) / 2, (z0 + z1) / 2])
    dirs = [f, -f]
    for d in r.doors:
        v = np.array(_door_xz(r, d)) - c
        if np.linalg.norm(v) > 0.5:
            v = v / np.linalg.norm(v)
            if all(np.dot(v, u) < 0.95 for u in dirs):
                dirs.append(v)
    per = per or max(8, COVER_TRIES // (2 * len(dirs)))
    out = []
    for g_ in dirs:
        for far in (False, True):
            out += list(_tl_cands(r, zone, g_, rng, per, far))
    return out


def _corner_cands(r, zone, base=0.0, hh=None, level=0):
    x0, z0, x1, z1 = zone
    e, y = 0.25, base + (r.h if hh is None else hh) - 0.3 - (0 if hh is None else V.SLAB)
    tx, tz = (x0 + x1) / 2, (z0 + z1) / 2
    for cx, cz in ((r.x0 + e, r.z0 + e), (r.x1 - e, r.z0 + e), (r.x0 + e, r.z1 - e), (r.x1 - e, r.z1 - e),
                   ((r.x0 + r.x1) / 2, r.z0 + e), ((r.x0 + r.x1) / 2, r.z1 - e), (r.x0 + e, (r.z0 + r.z1) / 2),
                   (r.x1 - e, (r.z0 + r.z1) / 2)):
        if free(r, cx, cz, 0.05):
            for ty in (0.0, 0.5, 0.9):
                if hh is not None and _in_struct(r, cx, y, cz):
                    continue
                yaw, pitch = aim(cx, y, cz, tx, base + ty, tz)
                yield R.Camera(cx, y, cz, yaw, pitch, zone, level)


def _cover(r, zone, f, rng, depth=0):
    """cameras that tile `zone`, each seeing him whole wherever he stands in its own zone"""
    COVER_LOG["zones"] += depth == 0
    P = _stand_spots(r, zone)
    if len(P) == 0:
        return [_tl_shot(r, zone, f, rng)]
    best = None
    cands = _cands(r, zone, f, rng)
    for cam in cands:                                    # along the route first; then TL's reverse shot (phase 4):
        k = int(_sees(r, cam, P).sum())                  # from ahead, looking back at him coming
        if k == len(P):
            COVER_LOG["spots"] += len(P)
            return [cam]
        if best is None or k > best[0]:
            best = (k, cam)
    x0, z0, x1, z1 = zone
    cuts = []
    if x1 - x0 >= 2 * COVER_MIN:
        m = (x0 + x1) / 2
        cuts.append([(x0, z0, m, z1), (m, z0, x1, z1)])
    if z1 - z0 >= 2 * COVER_MIN:
        m = (z0 + z1) / 2
        cuts.append([(x0, z0, x1, m), (x0, m, x1, z1)])
    if cuts and depth < 7:
        COVER_LOG["split"] += 1
        if len(cuts) > 1:                                # the cut whose halves are best seen already (a quick look)
            def promise(halves):
                v = 0.0
                for h_ in halves:
                    Q = _stand_spots(r, h_)
                    if len(Q):
                        v += max(_sees(r, c, Q).mean() for c in _cands(r, h_, f, random.Random(1), 8))
                return v
            cuts.sort(key=lambda hs: -promise(hs))
        return [c for h_ in cuts[0] for c in _cover(r, h_, f, rng, depth + 1)]
    for cam in _corner_cands(r, zone):
        k = int(_sees(r, cam, P).sum())
        if k == len(P):
            COVER_LOG["corner"] += 1
            COVER_LOG["spots"] += len(P)
            return [cam]
        if best is None or k > best[0]:
            best = (k, cam)
    COVER_LOG["short"].append((r.name, len(P) - best[0], len(P)))
    COVER_LOG["spots"] += best[0]
    return [best[1]]


def _cover_room(r, f, rng, step=COVER_STEP, ring=2):
    """every level of the room its own zones (a flat room: one level, as it always was)"""
    if _flat(r):
        return _cover_level(r, f, rng, 0, step, ring)
    return [c for L in range(len(r.levels)) for c in _cover_level(r, f, rng, L, step, ring)]


def _cover_level(r, f, rng, L, step=COVER_STEP, ring=2):
    """the room's cameras by growing zones (the default): TL shots drawn for the whole room -- along the route, back
    along it, toward each door; near and far -- each marks the cells where it sees him whole AND sees him whole
    `ring` cells round about (the cart keeps a camera HYST past its zone). Then, until every cell he can stand on lies
    in a zone: the cell fewest shots see is taken, and for each shot that sees it a rectangle is grown about it over
    cells that shot sees; the rectangle holding the most cells not yet in a zone wins (a route-facing shot first, at
    equal size). The cart takes the first zone that holds him, so zones may overlap."""
    xs = np.arange(r.x0 + step / 2, r.x1, step)          # the proof's own points (_stand_spots): a cell each,
    zs = np.arange(r.z0 + step / 2, r.z1, step)          # step wide, from the room's corner
    nx, nz = len(xs), len(zs)
    bx = np.minimum(r.x0 + np.arange(nx + 1) * step, r.x1)
    bz = np.minimum(r.z0 + np.arange(nz + 1) * step, r.z1)
    flat = _flat(r)
    whole = (r.x0, r.z0, r.x1, r.z1)
    if flat:
        walk = np.array([[free(r, x, z) for x in xs] for z in zs])
        if not walk.any():
            return [_tl_shot(r, whole, f, rng)]
        SJ, SI = np.nonzero(walk)                        # every point of it he can stand on must be seen
        SP = np.column_stack([xs[SI], zs[SJ], np.zeros(len(SI))])
        base, hh = 0.0, None
    else:
        cs = V.codes(r)
        walk = np.array([[V.can_stand(r, cs, x, z, L) for x in xs] for z in zs])
        pts = [(j, i, xs[i], zs[j], V.height(r, cs, xs[i], zs[j], L)) for j, i in zip(*np.nonzero(walk))]
        for ld in r.ladders:                             # a ladder he climbs on level lo: the whole climb seen
            if ld.lo == L:
                i, j = int((ld.cx - r.x0) // step), int((ld.cz - r.z0) // step)
                walk[j, i] = True
                y = r.levels[ld.lo]
                while y <= r.levels[ld.hi] + 0.01:
                    pts.append((j, i, ld.cx, ld.cz, y))
                    y += 0.8
        if not walk.any():
            return []
        SJ = np.array([p[0] for p in pts]); SI = np.array([p[1] for p in pts])
        SP = np.array([p[2:] for p in pts], float)
        base = r.levels[L]
        hh = (r.levels[L + 1] if L + 1 < len(r.levels) else r.h) - base
    cands, pref = [], []
    c = np.array([(r.x0 + r.x1) / 2, (r.z0 + r.z1) / 2])
    dirs = [(f, 1.0), (-f, 0.9)]
    for d in r.doors:
        v = np.array(_door_xz(r, d)) - c
        if np.linalg.norm(v) > 0.5:
            v = v / np.linalg.norm(v)
            if all(np.dot(v, u) < 0.95 for u, _ in dirs):
                dirs.append((v, 0.8))
    subs = [whole] + [z for k in (2, 3) for z in _zones(r, k)]   # TL frames a stretch: the room, halves, thirds
    for v, w in dirs:
        for z in subs:
            for far in (False, True):
                for cam in _tl_cands(r, z, v, rng, COVER_DRAWS, far, base if not flat else 0.0, hh, L):
                    cands.append(cam)
                    pref.append(w)
                if not flat:                             # (and the tall room's whole height: up, or down, at him)
                    for cam in _tl_cands(r, z, v, rng, COVER_DRAWS // 2, far, 0.0, r.h, L):
                        cands.append(cam)
                        pref.append(w * 0.95)
    for cam in _corner_cands(r, whole, base, hh, L):
        cands.append(cam)
        pref.append(0.5)
    def masks(margin, pad, first=0):
      out = []
      for cam in cands[first:]:
        m = np.ones((nz, nx), bool)                      # (a cell he cannot stand on never spoils a zone)
        bad = ~_sees(r, cam, SP, margin, pad)
        m[SJ[bad], SI[bad]] = False
        e = m.copy()                                     # ...and he must be seen round about it too
        for dj in range(-ring, ring + 1):
            for di in range(-ring, ring + 1):
                sh = np.ones_like(m)
                sj, si = slice(max(0, dj), nz + min(0, dj)), slice(max(0, di), nx + min(0, di))
                tj, ti = slice(max(0, -dj), nz + min(0, -dj)), slice(max(0, -di), nx + min(0, -di))
                sh[tj, ti] = m[sj, si]
                e &= sh
        out.append(e)
      return np.array(out)
    ok = masks(COVER_MARGIN - COVER_PLAN, 0.08)                # planned a little tighter than the proof: a slimmer frame,
    raw = None                                           # fatter furniture; the true sight only where nothing else
    todo = walk.copy()                                   # ...and the cells beside them: he stands between points
    todo[1:] |= walk[:-1]; todo[:-1] |= walk[1:]         # too, and a spot in no zone gets the first camera
    todo[:, 1:] |= walk[:, :-1]; todo[:, :-1] |= walk[:, 1:]
    cams, targeted = [], {}
    while todo.any():
        tj, ti = np.nonzero(todo)
        k = np.argmin(seen_by_cell := ok[:, tj, ti].sum(0))
        j0, i0 = tj[k], ti[k]
        best = None
        for ci in np.nonzero(ok[:, j0, i0])[0]:
            m = ok[ci]
            a, b, c_, d_ = j0, j0, i0, i0                # grow: each side in turn while the new row/column is all seen
            grew = True
            while grew:
                grew = False
                if a > 0 and m[a - 1, c_:d_ + 1].all(): a -= 1; grew = True
                if b < nz - 1 and m[b + 1, c_:d_ + 1].all(): b += 1; grew = True
                if c_ > 0 and m[a:b + 1, c_ - 1].all(): c_ -= 1; grew = True
                if d_ < nx - 1 and m[a:b + 1, d_ + 1].all(): d_ += 1; grew = True
            gain = int(todo[a:b + 1, c_:d_ + 1].sum())
            score = (gain * pref[ci], gain)
            if best is None or score > best[0]:
                best = (score, ci, (a, b, c_, d_))
        if best is None and not ok[:, j0, i0].any() and not targeted.get((j0, i0)):
            targeted[(j0, i0)] = True                    # nothing sees him here: high wall shots aimed at the spot
            tx, tz = xs[i0], zs[j0]
            add = []
            for t_ in np.arange(0.25, 1.0, 0.125):
                for cx, cz in ((r.x0 + 0.25, r.z0 + t_ * (r.z1 - r.z0)), (r.x1 - 0.25, r.z0 + t_ * (r.z1 - r.z0)),
                               (r.x0 + t_ * (r.x1 - r.x0), r.z0 + 0.25), (r.x0 + t_ * (r.x1 - r.x0), r.z1 - 0.25)):
                    cy = base + (r.h if hh is None else hh) - 0.3 - (0 if hh is None else V.SLAB)
                    if free(r, cx, cz, 0.05) and math.hypot(cx - tx, cz - tz) > 1.5 and not _in_struct(r, cx, cy, cz):
                        yaw, pitch = aim(cx, cy, cz, tx, base + 0.6, tz)
                        add.append(R.Camera(cx, cy, cz, yaw, pitch, (r.x0, r.z0, r.x1, r.z1), L))
            if add:
                n0 = len(cands)
                cands += add
                pref += [0.5] * len(add)
                ok = np.concatenate([ok, masks(COVER_MARGIN - COVER_PLAN, 0.08, n0)])
                if raw is not None:
                    raw = np.concatenate([raw, masks(COVER_MARGIN, 0.0, n0)])
                continue
        if best is None and raw is None:
            raw = masks(COVER_MARGIN, 0.0)
        if best is None and not ok[:, j0, i0].any() and raw[:, j0, i0].any():
            ok[:, j0, i0] = raw[:, j0, i0]                   # (this cell alone, under its true sight)
            continue
        if best is None:                                 # no shot sees him here whole: the best partial one, logged
            COVER_LOG["short"].append((r.name, 1, 1))
            todo[j0, i0] = False
            continue
        _, ci, (a, b, c_, d_) = best
        cam = cands[ci]
        zx0, zx1, zz0, zz1 = bx[c_], bx[d_ + 1], bz[a], bz[b + 1]
        cams.append(R.Camera(cam.x, cam.y, cam.z, cam.yaw, cam.pitch, (zx0, zz0, zx1, zz1), L))
        if pref[ci] == 0.5:
            COVER_LOG["corner"] += 1
        todo[a:b + 1, c_:d_ + 1] = False
    COVER_LOG["zones"] += len(cams)
    return cams


# ---- THE SHAFT SHOTS (his "do both", 2026-12-21; switch HORROR_SHAFT=1, off). Of the folded start room's broken-looking
# shots he said "the one thing that does look cool is that it looks like we are in some sort of vertical corridor".
# So, on every staircase and ladder of a tall room, a shot straight up or down the void: from the foot looking up
# while he is on its lower level, from the top looking down once he is on its upper. Each is kept only if the proof's
# own test sees him whole over the whole of its zone (grown by HYST); else that stair keeps the shots it had. Its zone
# wins over every other where both hold him (the cart: the camera word's bit 12, PRIO). The numbers are MINE.
SHAFT = __import__("os").environ.get("HORROR_SHAFT", "0") == "1"
SHAFT_LOG = {"tried": 0, "kept": 0, "where": []}


def _shaft_cam(r, zone, L, up, extra=()):
    """the steepest shot from the void that sees him whole over zone on level L (and at the points of extra), or None"""
    P = _stand_spots(r, zone, grow=HYST_M, L=L)
    if extra:
        P = np.concatenate([P, np.array(extra)]) if len(P) else np.array(extra)
    if not len(P):
        return None
    vx0, vz0, vx1, vz1 = V.void(r) if not up else (r.x0, r.z0, r.x1, r.z1)   # (looking up: from under a gallery too)
    ys = ([r.levels[L] + 0.35, r.levels[L] + 0.8] if up else [r.h - 0.35, r.h - 1.0])
    best = None
    for pitch in ((-240, -208, -176, -144, -112, -96, -80, -64) if up else (240, 208, 176, 144, 112, 96)):
        for x in np.linspace(vx0 + 0.3, vx1 - 0.3, 9):
            for z in np.linspace(vz0 + 0.3, vz1 - 0.3, 9):
                for y in ys:
                    if _in_struct(r, x, y, z):
                        continue
                    for yaw in range(0, 1024, 64):
                        c = R.Camera(float(x), float(y), float(z), yaw, pitch, zone, L)
                        if _sees(r, c, P, COVER_MARGIN - COVER_PLAN, pad=0.08).all():
                            d = abs(y - r.levels[L])
                            if best is None or d > best[0]:
                                best = (d, c)
        if best:
            return best[1]                               # the steepest pitch that works at all
    return None


def _shaft_shots(r):
    out = []
    for f in r.flights:
        xm, zm = (f.x0 + f.x1) / 2, (f.z0 + f.z1) / 2      # on a flight he is on its lower level below half its
        low = {"z+": (f.x0, f.z0, f.x1, zm), "z-": (f.x0, zm, f.x1, f.z1),     # rise, its upper above: each half
               "x+": (f.x0, f.z0, xm, f.z1), "x-": (xm, f.z0, f.x1, f.z1)}[f.axis]   # is one level's shot
        high = {"z+": (f.x0, zm, f.x1, f.z1), "z-": (f.x0, f.z0, f.x1, zm),
                "x+": (xm, f.z0, f.x1, f.z1), "x-": (f.x0, f.z0, xm, f.z1)}[f.axis]
        for L, up, zone in ((f.lo, True, low), (f.hi, False, high)):
            SHAFT_LOG["tried"] += 1
            c = _shaft_cam(r, zone, L, up)
            if c:
                c.prio = True
                out.append(c)
                SHAFT_LOG["kept"] += 1
                SHAFT_LOG["where"].append((r.name, "flight", L, c.pitch))
    for ld in r.ladders:
        SHAFT_LOG["tried"] += 1
        zone = (ld.cx - 0.5, ld.cz - 0.5, ld.cx + 0.5, ld.cz + 0.5)
        col = [(ld.cx, ld.cz, y) for y in np.arange(r.levels[ld.lo], r.levels[ld.hi] + 0.01, 0.4)]
        c = _shaft_cam(r, zone, ld.lo, True, col)
        if c:
            c.prio = True
            out.append(c)
            SHAFT_LOG["kept"] += 1
            SHAFT_LOG["where"].append((r.name, "ladder", ld.lo, c.pitch))
    return out


def coverage(h, step=COVER_STEP, margin=COVER_MARGIN):
    """the proof, over the house as built: on every level, for every camera, every spot he can stand on in its zone
    grown by HYST (where the cart may show it) is seen whole; every spot of a level lies in some zone of it; and every
    ladder's climb is seen whole by the shot of its column -> (spots, unseen, worst rooms)"""
    tot, bad, where = 0, 0, {}
    for nm, r in h["rooms"].items():
        miss = 0
        for L in range(len(r.levels)):
            P = _stand_spots(r, (r.x0, r.z0, r.x1, r.z1), grow=0, step=step, L=L)
            extra = [(ld.cx, ld.cz, y) for ld in r.ladders if ld.lo == L
                     for y in np.arange(r.levels[ld.lo], r.levels[ld.hi] + 0.01, 0.4)]
            if extra:
                P = np.concatenate([P, np.array(extra)])
            held = np.zeros(len(P), bool)
            for cam in r.cams:
                if cam.level != L:
                    continue
                x0, z0, x1, z1 = cam.zone
                g = HYST_M
                inz = (P[:, 0] >= x0 - g) & (P[:, 0] <= x1 + g) & (P[:, 1] >= z0 - g) & (P[:, 1] <= z1 + g)
                held |= (P[:, 0] >= x0) & (P[:, 0] <= x1) & (P[:, 1] >= z0) & (P[:, 1] <= z1)
                miss += int((~_sees(r, cam, P[inz], margin)).sum())
                tot += int(inz.sum())
            miss += int((~held).sum())
        if miss:
            bad += miss
            where[nm] = miss
    return tot, bad, sorted(where.items(), key=lambda kv: -kv[1])[:8]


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
                     " ".join(f"{d.side}{'/' + d.via + '-' + d.stair if d.stair else ''}->{d.to}{'(' + str(d.lock) + ')' if d.lock else ''}" for d in r.doors) +
                     (f" KEY {r.key[0]}" if r.key else ""))
    return "\n".join(lines)


if __name__ == "__main__":
    if sys.argv[1:2] == ["sectors"]:
        h = generate_sectors(*(int(a) for a in sys.argv[2:3]))
        print(summary(h))
        print(coverage(h), coverage(h, COVER_STEP / 2))
    elif sys.argv[1:2] == ["fold"]:
        h = generate_fold(*(int(a) for a in sys.argv[2:3]))
        print(summary(h))
        import collections
        print("fold:", h["fold"], "links between floors:",
              dict(collections.Counter(d.via for r in h["rooms"].values() for d in r.doors if d.stair == "up")))
    else:
        print(summary(generate(int(sys.argv[1]) if len(sys.argv) > 1 else SEED)))
