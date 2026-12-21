"""vertical.py -- LIMIT-HORROR's verticality: tall rooms with galleries, staircases he walks up, ladders he climbs,
elevator cars he rides, floors he falls through.

The player, 2026-12-20: "regarding verticality of the map, i was thinking staircases that can we walked up, or
ladders or elevators but not just a replacement of doors. also we could use the 2d to 3d fold somehow, any ideas?";
shown stairwells from the fold's stacks, elevator rooms, ladders, atriums, drops, floors with character and the sector
house on floors, he said "do all these".

A TALL ROOM has LEVELS (floor heights, STOREY apart). Above the floor each level is a RING gallery round the walls
(RING wide), open over the middle (the VOID), with a railing along its edge. FLIGHTS climb through the void from one
level to the next, from the south edge to the north; LADDERS hang at the void's south edge. A door opens on a level.

THE WALK CODE. Where he may stand is not boxes any more but a code a cell (paint.GRID, the body-light grid): bit k
set, he may stand there on level k; FLIGHT set, the cell is on a staircase (its index in bits 5-7), and on the
flight's two levels his height is the flight's slope there, not the level's. He moves to a cell only if it is his
level's and the height there is within STEP_MAX of his -- so he cannot step off a staircase's side, or over a
gallery's edge. On a flight he is on its upper level once past half its rise. (horror.c does the same, word for word:
height(), the cart's walk; the coverage of the cameras, the tests and the nav below use these functions.)

Every size here is MINE, a placeholder.
"""
from __future__ import annotations

import math

import numpy as np

import rooms as R

STOREY = 3.2          # a level above the last
SLAB = 0.2            # a gallery's thickness
RING = 2.0            # a gallery's width, round the walls
FLIGHT_W = 1.5        # a staircase's width (three cells: he fits)
LADDER_W = 1.0
RISE = 0.2            # a step
RAIL_H, RAIL_T = 1.0, 0.08
STEP_MAX = 0.45       # the most he steps up or down from one cell to the next
GRID = 0.5            # paint.GRID
FLIGHT, IDX_SH = 1 << 4, 5
CLIMB_GAP = 0.45      # how far from the ladder he hangs


def void(r):
    return (r.x0 + RING, r.z0 + RING, r.x1 - RING, r.z1 - RING)


def tall_size(nlev, nflight, nladder, base=(10.0, 12.0)):
    """the room's (w, d) for nlev levels, n flights and ladders side by side in the void"""
    need = 1.0 + nflight * (FLIGHT_W + 0.5) + nladder * (LADDER_W + 0.5)
    w = max(base[0], math.ceil((2 * RING + need) / 1.0))
    d = max(base[1], 2 * RING + 6.0)
    return float(w), float(d)


def build_tall(r, links):
    """make r (its x0..z1 set) a tall room: len(r.levels) levels; links: [(lo, hi, via)] with via "stairs" or
    "ladder" -- each a flight or a ladder from level lo to hi. Galleries, railings, steps and ladders go in as struct
    boxes; r.decks, r.flights and r.ladders are set; r.h is the whole height"""
    n = len(r.levels)
    r.h = r.levels[-1] + STOREY
    vx0, vz0, vx1, vz1 = void(r)
    r.decks = []
    for k in range(1, n):
        y = r.levels[k]
        for x0, z0, x1, z1 in ((r.x0, r.z0, r.x1, vz0), (r.x0, vz1, r.x1, r.z1),
                               (r.x0, vz0, vx0, vz1), (vx1, vz0, r.x1, vz1)):
            r.decks.append((k, x0, z0, x1, z1))
            r.boxes.append(R.Box(x0, z0, x1, z1, SLAB, "stone", y - SLAB, kind="struct"))
    # the slots across the void, west to east: flights, then ladders
    x = vx0 + 1.0                                  # (a comfortable gap: half a metre left a nook no shot saw)
    gaps = {k: [] for k in range(n)}               # (edge "n"/"s", x0, x1): no railing there, on level k
    for lo, hi, via in sorted(links, key=lambda t: (t[2] != "stairs", t[0])):
        if via == "stairs":
            f = R.Flight(x, vz0, x + FLIGHT_W, vz1, "z+", lo, hi)
            r.flights.append(f)
            ylo, yhi = r.levels[lo], r.levels[hi]
            steps = max(1, round((yhi - ylo) / RISE))
            sd = (vz1 - vz0) / steps
            for i in range(steps):
                top = ylo + (i + 1) * (yhi - ylo) / steps
                base = top - 0.35                     # open treads: seen through beneath (a solid run hid
                                                      # the floor beside its high end from every shot)
                r.boxes.append(R.Box(x, vz0 + i * sd, x + FLIGHT_W, vz0 + (i + 1) * sd, top - base, "stone", base,
                                     kind="struct"))
            gaps[hi].append(("n", x, x + FLIGHT_W))
            if lo > 0:
                gaps[lo].append(("s", x, x + FLIGHT_W))
            x += FLIGHT_W + 0.5
        else:
            cx = x + LADDER_W / 2
            ylo, yhi = r.levels[lo], r.levels[hi]
            foot = (cx, vz0 + CLIMB_GAP + 0.5) if lo == 0 else (cx, vz0 - 0.6)
            top = (cx, vz0 - 0.6)
            r.ladders.append(R.Ladder(cx, vz0 + CLIMB_GAP, 512, lo, hi, foot, top))
            for xr in (x + 0.08, x + LADDER_W - 0.16):                          # the rails, past the gallery's edge
                r.boxes.append(R.Box(xr, vz0, xr + 0.08, vz0 + 0.08, yhi + 1.0 - ylo, "metal", ylo, kind="struct"))
            y = ylo + 0.3
            while y < yhi + 0.9:                                                # the rungs
                r.boxes.append(R.Box(x + 0.08, vz0, x + LADDER_W - 0.08, vz0 + 0.06, 0.05, "metal", y, kind="struct"))
                y += 0.3
            gaps[hi].append(("s", x, x + LADDER_W))
            if lo > 0:
                gaps[lo].append(("s", x, x + LADDER_W))
            x += LADDER_W + 0.5
    # railings round the void, on each gallery, but where a flight or a ladder comes up
    for k in range(1, n):
        y = r.levels[k]
        for edge, z in (("s", vz0), ("n", vz1)):
            cuts = sorted((a, b) for e, a, b in gaps[k] if e == edge)
            a = vx0
            for c0, c1 in cuts + [(vx1, vx1)]:
                if c0 - a > 0.05:
                    zz = z - RAIL_T if edge == "s" else z
                    r.boxes.append(R.Box(a, zz, c0, zz + RAIL_T, RAIL_H, "metal", y, kind="struct"))
                a = max(a, c1)
        for xx in (vx0 - RAIL_T, vx1):
            r.boxes.append(R.Box(xx, vz0, xx + RAIL_T, vz1, RAIL_H, "metal", y, kind="struct"))


# ---- the walk code -----------------------------------------------------------------------------------------------
def grid(r):
    gw = int(np.ceil((r.x1 - r.x0) / GRID)); gh = int(np.ceil((r.z1 - r.z0) / GRID))
    return gw, gh


def _in(x, z, x0, z0, x1, z1):
    return x0 <= x < x1 and z0 <= z < z1


def codes(r):
    """the walk code of every GRID cell of r, row by row along z (as paint.body_light's words)"""
    gw, gh = grid(r)
    out = []
    for j in range(gh):
        for i in range(gw):
            x, z = r.x0 + (i + 0.5) * GRID, r.z0 + (j + 0.5) * GRID
            c = 1                                                   # the floor: everywhere
            for k, x0, z0, x1, z1 in r.decks:
                if _in(x, z, x0, z0, x1, z1):
                    c |= 1 << k
            for fi, f in enumerate(r.flights):
                if _in(x, z, f.x0, f.z0, f.x1, f.z1):
                    c |= FLIGHT | fi << IDX_SH | 1 << f.lo | 1 << f.hi
            out.append(c)
    return out


def code_at(r, cs, x, z):
    gw, gh = grid(r)
    i = min(gw - 1, max(0, int((x - r.x0) // GRID)))
    j = min(gh - 1, max(0, int((z - r.z0) // GRID)))
    return cs[j * gw + i]


def height(r, cs, x, z, L):
    """his height standing at (x, z) on level L (as horror.c's height())"""
    c = code_at(r, cs, x, z)
    if c & FLIGHT:
        f = r.flights[(c >> IDX_SH) & 7]
        if L in (f.lo, f.hi):
            t = {"z+": (z - f.z0) / (f.z1 - f.z0), "z-": (f.z1 - z) / (f.z1 - f.z0),
                 "x+": (x - f.x0) / (f.x1 - f.x0), "x-": (f.x1 - x) / (f.x1 - f.x0)}[f.axis]
            t = min(1.0, max(0.0, t))
            return r.levels[f.lo] + t * (r.levels[f.hi] - r.levels[f.lo])
    return r.levels[L]


def level_after(r, cs, x, z, L):
    """on a flight, past half its rise he is on its upper level; below, its lower"""
    c = code_at(r, cs, x, z)
    if c & FLIGHT:
        f = r.flights[(c >> IDX_SH) & 7]
        if L in (f.lo, f.hi):
            y = height(r, cs, x, z, L)
            n = f.hi if y * 2 > r.levels[f.lo] + r.levels[f.hi] else f.lo
            if n != L and not can_stand(r, cs, x, z, n):   # (only where he fits on the other: half up a stair by
                return L                                    # its edge he stays, and is not caught)
            return n
    return L


def furniture_ok(r, x, z, rad=0.3):
    if x < r.x0 + rad or x > r.x1 - rad or z < r.z0 + rad or z > r.z1 - rad:
        return False
    return not any(b.kind == "" and b.x0 - rad < x < b.x1 + rad and b.z0 - rad < z < b.z1 + rad for b in r.boxes)


def can_stand(r, cs, x, z, L, rad=0.3):
    """may he stand at (x, z) on level L: in the room, clear of furniture on the floor, the four corners of his
    footprint on cells of his level -- and a corner off the staircase he stands on only where that floor is within a
    step of his height: he cannot straddle a staircase's side (as horror.c's free_at)"""
    if L == 0 and not furniture_ok(r, x, z, rad):
        return False
    if not (r.x0 + rad <= x <= r.x1 - rad and r.z0 + rad <= z <= r.z1 - rad):
        return False
    hc = height(r, cs, x, z, L)
    for dx in (-rad, rad):
        for dz in (-rad, rad):
            c = code_at(r, cs, x + dx, z + dz)
            if not c >> L & 1:
                return False
            if not c & FLIGHT and abs(r.levels[L] - hc) > STEP_MAX:   # (no foot beside a staircase, in the air)
                return False
    return True


def can_step(r, cs, x, z, L, nx, nz):
    """from (x, z) on L, may he move to (nx, nz) (as horror.c's frame: the new spot's own level, its height no more
    than STEP_MAX from his)"""
    if not can_stand(r, cs, nx, nz, L):
        return False
    return abs(height(r, cs, nx, nz, L) - height(r, cs, x, z, L)) <= STEP_MAX


# ---- the record's tail (gen_horror): levels, flights, ladders, holes, the car --------------------------------------
def tail_words(r, names, q):
    """after the light map: nlev, the levels' heights | nflight, each: axis z0/x0 z1/x1 lo hi 2^32/length | nladder, each: cx cz
    head lo hi fx fz tx tz | nhole, each: x0 z0 x1 z1 to tx tz | lift: 0, or 1 px pz nfloor"""
    w = [len(r.levels)] + [q(y) for y in r.levels]
    w.append(len(r.flights))
    for f in r.flights:
        ax = {"z+": 0, "z-": 1, "x+": 2, "x-": 3}[f.axis]
        a, b = (q(f.z0), q(f.z1)) if f.axis[0] == "z" else (q(f.x0), q(f.x1))
        w += [ax, a, b, f.lo, f.hi, round(2 ** 32 / (b - a))]       # (its length's reciprocal: the cart has no /)
    w.append(len(r.ladders))
    for l in r.ladders:
        w += [q(l.cx), q(l.cz), l.head & 1023, l.lo, l.hi, q(l.foot[0]), q(l.foot[1]), q(l.top[0]), q(l.top[1])]
    w.append(len(r.holes))
    for h in r.holes:
        w += [q(h.x0), q(h.z0), q(h.x1), q(h.z1), names.index(h.to), q(h.tx), q(h.tz)]
    if r.lift:
        w += [1, q(r.lift["panel"][0]), q(r.lift["panel"][1]), len(r.lift["floors"])] + list(r.lift["floors"])
    else:
        w += [0]
    return w


# ---- an elevator car -------------------------------------------------------------------------------------------------
def car(name, floors):
    """a freight car, 4 m square: its doorway in the south wall (every one of its doors is there -- the one that opens
    is the floor it stands at), the panel on the east wall by the doors (a small car cannot be seen whole from
    inside at this lens)"""
    r = R.Room(name, -2.0, 0.0, 2.0, 4.0, 3.0, floor="metal", wall="metal", ambient=(0.05, 0.05, 0.055))
    r.lift = {"panel": (1.6, 1.0), "floors": list(floors)}
    r.boxes.append(R.Box(1.9, 0.8, 2.0, 1.2, 0.5, "metal", 1.0, kind="struct"))        # the panel
    return r


# ---- the car's counter: the floor, seven segments ------------------------------------------------------------------
COUNTER = (0.0, 2.6, 0.04)          # over the doorway, inside (the doorway is the south wall, z = 0)
SEGS = {"B": "cdefg", "1": "bc", "2": "abged", "3": "abgcd"}
LABEL = {0: "B", 1: "1", 2: "2", 3: "3"}


def glyph(ch, amber, plate):
    """(vertices, faces) of a floor's label: a dark plate and its segments, facing into the car (seen from +z, so its
    right is -x)"""
    w, h, t = 0.16, 0.28, 0.035
    V, F = [], []
    def quad(x0, y0, x1, y1, z, col):
        b = len(V)
        V.extend([(-x0, y0, z), (-x1, y0, z), (-x1, y1, z), (-x0, y1, z)])
        F.extend([((b, b + 1, b + 2), col), ((b, b + 2, b + 3), col)])
    quad(-w / 2 - 0.06, -0.06, w / 2 + 0.06, h + 0.06, 0.0, plate)
    seg = {"a": (-w / 2, h - t, w / 2, h), "d": (-w / 2, 0, w / 2, t), "g": (-w / 2, h / 2 - t / 2, w / 2, h / 2 + t / 2),
           "f": (-w / 2, h / 2, -w / 2 + t, h), "b": (w / 2 - t, h / 2, w / 2, h),
           "e": (-w / 2, 0, -w / 2 + t, h / 2), "c": (w / 2 - t, 0, w / 2, h / 2)}
    for k in SEGS[ch]:
        x0, y0, x1, y1 = seg[k]
        quad(x0, y0, x1, y1, 0.01, amber)
    return V, F


# ---- THE CUT-AWAY (his "do both", 2026-12-21; switch HORROR_CUTAWAY=1, off) -----------------------------------------
# A tall room's shots stood in a shaft of galleries, rails and rungs: what passed by the lens filled the picture as
# great dark wedges ("i think the folded had a corruption"). Per shot, the struct near the lens and in FRONT of him is
# not painted -- an RE wall opened toward the camera. It still casts its shadow (the room's light is one room in
# every shot), and he still collides with it and stands on it. Kept always: anything under a spot of the shot's zone.
import os as _os

CUTAWAY = _os.environ.get("HORROR_CUTAWAY", "0") == "1"
CUT_NEAR = 2.5        # a struct box nearer the lens than this...
CUT_FRONT = 0.5       # ...and this much nearer than the nearest of him, is cut


def cutaway(r, cam, step=0.25, grow=0.3):
    """the indices of r.boxes not painted in cam's picture (empty when the switch is off, or the room is flat)"""
    if not CUTAWAY or len(r.levels) < 2:
        return frozenset()
    cs, L = codes(r), cam.level
    x0, z0, x1, z1 = cam.zone
    S = [(x, z, height(r, cs, x, z, L)) for x in np.arange(x0 - grow, x1 + grow + 1e-9, step)
         for z in np.arange(z0 - grow, z1 + grow + 1e-9, step) if can_stand(r, cs, x, z, L)]
    S += [(ld.cx, ld.cz, y) for ld in r.ladders if ld.lo == L and x0 - grow <= ld.cx <= x1 + grow
          and z0 - grow <= ld.cz <= z1 + grow for y in np.arange(r.levels[ld.lo], r.levels[ld.hi] + 0.01, 0.4)]
    if not S:
        return frozenset()
    C = np.array([cam.x, cam.y, cam.z])
    dmin = min(np.linalg.norm(np.array([x, y + 1.0, z]) - C) for x, z, y in S)
    out = []
    for i, b in enumerate(r.boxes):
        if b.kind != "struct":
            continue
        lo, hi = np.array([b.x0, b.y0, b.z0]), np.array([b.x1, b.y0 + b.h, b.z1])
        near = float(np.linalg.norm(np.maximum(np.maximum(lo - C, 0), C - hi)))
        if near > CUT_NEAR or near > dmin - CUT_FRONT:
            continue
        top = b.y0 + b.h
        if any(b.x0 - 0.35 <= x <= b.x1 + 0.35 and b.z0 - 0.35 <= z <= b.z1 + 0.35 and abs(y - top) < 0.4
               for x, z, y in S):
            continue                                   # he stands on it in this shot
        out.append(i)
    return frozenset(out)
