"""paint.py -- LIMIT-HORROR's painter: a room and a camera -> a backdrop the machine clears to (spec.BG_SRC).

The DEPTH is the law's own: every flat piece of the room is drawn by zeta/gpu.py -- the reference machine -- through
the camera the game will set, so the depth a painted wall stores is the depth a live face at that pixel would have
had, to the count, and his figure passes behind a pillar exactly where the pillar is. Nothing about depth is guessed.

The COLOUR is painted after, per pixel, in numpy, with no budget: each piece is drawn in a flat colour that IS its
number, so a pixel says which plane it lies on; its world point is that plane met by the pixel's ray (the law's
camera undone), and it is lit there -- lamps with the room's boxes casting shadows, a soft darkening into the corners,
materials laid in world units -- then graded and dithered down to the machine's five bits a channel. Colour is
paint; depth is law.

THE SHADOW BIT (spec.BG_SHADOW, PICK_SH): a pixel the key lamp does not reach has it set, so the program can ask
whether he stands in shadow and dim him to match the room.

    python3 games/horror/paint.py hall      # -> build/horror/hall.png (and the words, for the cart)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from zeta import gpu, spec  # noqa: E402
from zeta.forge import Mesh  # noqa: E402
import rooms as R  # noqa: E402

ONE = 65536
CELL = 0.5                    # a piece's grid: the law interpolates depth flat in screen space, so keep pieces small
CHUNK = 14                    # cells a side a mesh at most (15 x 15 = 225 vertices, 392 faces)
OUT = ROOT / "build" / "horror"


# ---- the room as flat pieces ---------------------------------------------------------------------------------------
class Piece:
    """A rectangle: origin o, edges u and v (world units), its outward normal n, its material"""
    def __init__(self, o, u, v, n, mat):
        self.o, self.u, self.v = np.array(o, float), np.array(u, float), np.array(v, float)
        self.n, self.mat = np.array(n, float), mat


def pieces(room: R.Room) -> list[Piece]:
    out = []
    x0, z0, x1, z1, h = room.x0, room.z0, room.x1, room.z1, room.h
    out.append(Piece((x0, 0, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (0, 1, 0), room.floor))
    out.append(Piece((x0, h, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (0, -1, 0), "ceiling"))
    out.append(Piece((x0, 0, z1), (x1 - x0, 0, 0), (0, h, 0), (0, 0, -1), room.wall))      # north
    out.append(Piece((x0, 0, z0), (x1 - x0, 0, 0), (0, h, 0), (0, 0, 1), room.wall))       # south
    out.append(Piece((x1, 0, z0), (0, 0, z1 - z0), (0, h, 0), (-1, 0, 0), room.wall))      # east
    out.append(Piece((x0, 0, z0), (0, 0, z1 - z0), (0, h, 0), (1, 0, 0), room.wall))       # west
    for d in room.doors:                                                                     # a door: a leaf, set in
        e, o_ = 0.02, d.at - d.w / 2
        mat = (({"ladder": "ladder_", "elevator": "lift_"}.get(d.via, "stair_")) + d.stair) if d.stair else "door"
        if d.via == "car":
            mat = "lift_up"                                   # an elevator's doors (vertical.py: into the car, or out)
        y = 0.0 if room.lift else room.levels[d.level]        # (a car's doors are one doorway: its floor is the car's)
        if room.lift and any(o.side == d.side and abs(o.at - d.at) < 0.01 for o in room.doors[:room.doors.index(d)]):
            continue                                          # (painted once)
        if d.side == "n":
            out.append(Piece((o_, y, z1 - e), (d.w, 0, 0), (0, d.h, 0), (0, 0, -1), mat))
        elif d.side == "s":
            out.append(Piece((o_, y, z0 + e), (d.w, 0, 0), (0, d.h, 0), (0, 0, 1), mat))
        elif d.side == "e":
            out.append(Piece((x1 - e, y, o_), (0, 0, d.w), (0, d.h, 0), (-1, 0, 0), mat))
        else:
            out.append(Piece((x0 + e, y, o_), (0, 0, d.w), (0, d.h, 0), (1, 0, 0), mat))
    for h_ in room.holes:                                     # a broken floor (vertical.py): the dark under it
        out.append(Piece((h_.x0, 0.005, h_.z0), (h_.x1 - h_.x0, 0, 0), (0, 0, h_.z1 - h_.z0), (0, 1, 0), "hole"))
    for a, b, c, d_ in room.ceil_holes:                       # ...and from the room below, the hole in its ceiling
        out.append(Piece((a, h - 0.005, b), (c - a, 0, 0), (0, 0, d_ - b), (0, -1, 0), "hole"))
    for b in room.boxes:
        y0, y1 = b.y0, b.y0 + b.h
        out.append(Piece((b.x0, y1, b.z0), (b.x1 - b.x0, 0, 0), (0, 0, b.z1 - b.z0), (0, 1, 0), b.mat))
        out.append(Piece((b.x0, y0, b.z0), (b.x1 - b.x0, 0, 0), (0, y1 - y0, 0), (0, 0, -1), b.mat))
        out.append(Piece((b.x0, y0, b.z1), (b.x1 - b.x0, 0, 0), (0, y1 - y0, 0), (0, 0, 1), b.mat))
        out.append(Piece((b.x0, y0, b.z0), (0, 0, b.z1 - b.z0), (0, y1 - y0, 0), (-1, 0, 0), b.mat))
        out.append(Piece((b.x1, y0, b.z0), (0, 0, b.z1 - b.z0), (0, y1 - y0, 0), (1, 0, 0), b.mat))
        if y0 > 0.01:                                         # (a gallery, a step in the air: seen from below)
            out.append(Piece((b.x0, y0, b.z0), (b.x1 - b.x0, 0, 0), (0, 0, b.z1 - b.z0), (0, -1, 0), b.mat))
    return out


def meshes(ps: list[Piece]):
    """each piece cut into grids of CELL, CHUNK cells a side at most: (piece number, Mesh)"""
    out = []
    for k, p in enumerate(ps):
        lu, lv = np.linalg.norm(p.u), np.linalg.norm(p.v)
        nu, nv = max(1, math.ceil(lu / CELL)), max(1, math.ceil(lv / CELL))
        rgb = (((k + 1) >> 10 & 31) << 19) | (((k + 1) >> 5 & 31) << 11) | (((k + 1) & 31) << 3)
        for cu in range(0, nu, CHUNK):
            for cv in range(0, nv, CHUNK):
                iu = range(cu, min(nu, cu + CHUNK) + 1)
                iv = range(cv, min(nv, cv + CHUNK) + 1)
                verts, idx = [], {}
                for a in iu:
                    for b in iv:
                        w = p.o + p.u * (a / nu) + p.v * (b / nv)
                        idx[a, b] = len(verts) // 3
                        verts += [int(round(c * ONE)) for c in w]
                faces = []
                for a in list(iu)[:-1]:
                    for b in list(iv)[:-1]:
                        faces += [(idx[a, b], idx[a + 1, b], idx[a + 1, b + 1], rgb),
                                  (idx[a, b], idx[a + 1, b + 1], idx[a, b + 1], rgb)]
                out.append((k, Mesh(verts, faces)))
    return out


# ---- the law draws the pieces: depth, and which piece each pixel is ------------------------------------------------
def law_pass(cam: R.Camera, ms) -> tuple[np.ndarray, np.ndarray]:
    fb = np.zeros((spec.H, spec.W, 3), np.uint8)
    zbuf = np.full((spec.H, spec.W), spec.ZFAR, np.int64)
    LIST = 13000
    todo = list(ms)
    while todo:
        dmem = [0] * spec.DMEM_WORDS
        dmem[spec.CAM_X], dmem[spec.CAM_Y], dmem[spec.CAM_Z] = (int(round(c * ONE)) & spec.WORD_MASK
                                                                for c in (cam.x, cam.y, cam.z))
        dmem[spec.CAM_YAW], dmem[spec.CAM_PITCH] = cam.yaw & 1023, cam.pitch & 1023
        dmem[spec.OLX_PTR] = LIST
        at, n = 16, 0
        while todo and n < spec.OLX_MAX:
            w = todo[0][1].words()
            if at + len(w) > LIST - 16:
                break
            todo.pop(0)
            for i, v in enumerate(w):
                dmem[at + i] = v & spec.WORD_MASK
            b = LIST + 1 + n * spec.OL_STRIDE
            dmem[b:b + spec.OL_STRIDE] = [at, 0, 0, 0, 0, 0]          # flags 0: flat, both sides drawn
            at += len(w); n += 1
        dmem[LIST] = n
        gpu._geom(fb, zbuf, dmem, None, {"id": -1, "next": 0, "z": 0})
    c5 = fb.astype(np.int64) >> 3
    ids = (c5[..., 0] << 10) | (c5[..., 1] << 5) | c5[..., 2]
    return ids - 1, zbuf                                               # -1: nothing drawn there


# ---- the paint --------------------------------------------------------------------------------------------------------
def _rot(a, b, ang):
    t = ang * 2 * math.pi / 1024
    c, s = math.cos(t), math.sin(t)
    return a * c - b * s, a * s + b * c


def rays(cam: R.Camera) -> np.ndarray:
    """each pixel's ray, world space (the law's world -> camera, undone: pitch back, then yaw back)"""
    ys, xs = np.mgrid[0:spec.H, 0:spec.W].astype(float)
    dx = (xs + 0.5 - spec.W / 2) / spec.FOCAL
    dy = -(ys + 0.5 - spec.H / 2) / spec.FOCAL
    dz = np.ones_like(dx)
    dy, dz = _rot(dy, dz, cam.pitch)
    dx, dz = _rot(dx, dz, cam.yaw)
    return np.stack((dx, dy, dz), -1)


def _hits_box(p, d, b: R.Box, tmax):
    """does the segment p + t d, 0 < t < tmax, pass through box b (arrays)"""
    lo = np.array([b.x0, b.y0, b.z0]); hi = np.array([b.x1, b.y0 + b.h, b.z1])
    with np.errstate(divide="ignore", invalid="ignore"):
        t1 = (lo - p) / d; t2 = (hi - p) / d
    tn = np.nanmax(np.minimum(t1, t2), -1); tf = np.nanmin(np.maximum(t1, t2), -1)
    return (tn < tf) & (tf > 1e-3) & (tn < tmax - 1e-3)


def hash2(x, y):
    h = (np.floor(x).astype(np.int64) * 73856093) ^ (np.floor(y).astype(np.int64) * 19349663)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def material(mat, u, v):
    """albedo (h, w, 3) from a piece's own coordinates in world units"""
    one = np.ones_like(u)
    if mat == "tile":
        g = ((np.mod(u, 0.6) < 0.025) | (np.mod(v, 0.6) < 0.025))
        chk = (np.floor(u / 0.6) + np.floor(v / 0.6)) % 2
        base = np.where(chk[..., None] > 0, [0.55, 0.53, 0.48], [0.16, 0.16, 0.17])
        wear = 0.85 + 0.3 * hash2(u / 0.6, v / 0.6)[..., None]
        return np.where(g[..., None], [0.08, 0.08, 0.07], base * wear)
    if mat == "wood":
        plank = np.floor(u / 0.22)
        grain = 0.8 + 0.2 * np.sin(v * 9 + hash2(plank, 0) * 20)
        tone = 0.75 + 0.35 * hash2(plank, 1)
        seam = np.mod(u, 0.22) < 0.012
        c = np.stack([0.36 * one, 0.21 * one, 0.11 * one], -1) * (grain * tone)[..., None]
        return np.where(seam[..., None], c * 0.4, c)
    if mat == "paper":
        stripe = (np.mod(u, 0.3) < 0.15)
        c = np.where(stripe[..., None], [0.40, 0.33, 0.24], [0.33, 0.27, 0.20])
        dado = v < 1.0
        c = np.where(dado[..., None], [0.22, 0.13, 0.08], c)
        rail = (np.abs(v - 1.0) < 0.04)
        stain = 1.0 - 0.25 * np.clip(hash2(u / 1.7, v / 1.3) - 0.6, 0, 1)[..., None]
        return np.where(rail[..., None], [0.12, 0.07, 0.04], c * stain)
    if mat == "plaster":
        n = 0.9 + 0.1 * hash2(u / 0.4, v / 0.4)
        return np.stack([0.42 * n, 0.43 * n, 0.40 * n], -1)
    if mat == "stone":
        n = 0.8 + 0.2 * hash2(u / 0.35, v / 0.5)
        return np.stack([0.38 * n, 0.37 * n, 0.35 * n], -1)
    if mat == "metal":
        n = 0.9 + 0.1 * np.sin(v * 40)
        return np.stack([0.25 * n, 0.28 * n, 0.30 * n], -1)
    if mat == "door":
        panel = (np.mod(u, 0.6) > 0.08) & (np.mod(u, 0.6) < 0.52) & (np.mod(v, 1.1) > 0.12)
        c = np.where(panel[..., None], [0.24, 0.12, 0.06], [0.30, 0.16, 0.08])
        knob = ((np.mod(u, 1.2) - 1.0) ** 2 + (v - 1.0) ** 2) < 0.003
        return np.where(knob[..., None], [0.7, 0.6, 0.3], c)
    if mat in ("stair_up", "stair_down"):
        # a stairwell's mouth (the fold; a placeholder): steps seen through an opening, lit toward where they go --
        # up, the treads brighten as they rise; down, they fall away into the dark
        step = np.floor(v / 0.25)
        tread = np.mod(v, 0.25) < 0.07
        lift = np.clip(step / 9.0, 0, 1) if mat == "stair_up" else np.clip(1.0 - step / 6.0, 0, 1)
        k = (0.06 + 0.30 * lift) * np.where(tread, 1.0, 0.45)
        rail = (np.mod(u, 1.2) < 0.05) | (np.mod(u, 1.2) > 1.15)
        k = np.where(rail, 0.35, k)
        return np.stack([k * 1.0, k * 0.95, k * 0.85], -1)
    if mat in ("ladder_up", "ladder_down"):
        # a hatch's shaft (placeholder): two rails and rungs over the dark; up, the shaft's top is lit; down, the rungs
        # sink into black
        lift = np.clip(v / 2.3, 0, 1) if mat == "ladder_up" else np.clip(1.0 - v / 2.3, 0, 1) ** 2
        base = 0.03 + 0.12 * lift
        rung = (np.mod(v, 0.3) < 0.05) & (u > 0.1) & (u < 0.7)
        rail = ((u > 0.08) & (u < 0.14)) | ((u > 0.66) & (u < 0.72))
        k = np.where(rung | rail, 0.18 + 0.30 * lift, base)
        return np.stack([k * 0.95, k * 0.9, k * 0.8], -1)
    if mat in ("lift_up", "lift_down"):
        # an elevator (placeholder): two brushed-steel leaves and their seam; above them the lamp of where it goes
        n = 0.9 + 0.1 * np.sin(u * 90)
        seam = np.abs(u - 0.7) < 0.015
        frame = (u < 0.06) | (u > 1.34) | (v > 2.0)
        k = np.where(seam, 0.05, np.where(frame, 0.16, 0.34 * n))
        c = np.stack([k * 0.9, k * 0.95, k * 1.0], -1)
        lamp = ((u - 0.7) ** 2 + (v - 2.15) ** 2) < 0.006
        lit = [0.9, 0.75, 0.2] if mat == "lift_up" else [0.85, 0.25, 0.15]
        return np.where(lamp[..., None], lit, c)
    if mat == "hole":                                         # a broken floor: near black, a little grain
        k = 0.015 + 0.02 * hash2(u / 0.15, v / 0.15)
        return np.stack([k, k, k * 1.1], -1)
    if mat == "ceiling":
        return np.stack([0.18 * one, 0.18 * one, 0.17 * one], -1)
    return np.stack([0.5 * one] * 3, -1)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def paint(room: R.Room, cam: R.Camera):
    ps = pieces(room)
    ids, zbuf = law_pass(cam, meshes(ps))
    D = rays(cam)
    C = np.array([cam.x, cam.y, cam.z])
    img = np.zeros((spec.H, spec.W, 3))
    shadow = np.zeros((spec.H, spec.W), bool)
    P = np.zeros((spec.H, spec.W, 3)); N = np.zeros_like(P); A = np.zeros_like(P)
    for k, p in enumerate(ps):
        m = ids == k
        if not m.any():
            continue
        d = D[m]
        t = ((p.o - C) @ p.n) / (d @ p.n)
        w = C + d * t[:, None]
        P[m], N[m] = w, p.n
        uu = (w - p.o) @ (p.u / np.linalg.norm(p.u))
        vv = (w - p.o) @ (p.v / np.linalg.norm(p.v))
        A[m] = material(p.mat, uu, vv)
    seen = ids >= 0
    light = np.zeros_like(P) + np.array(room.ambient)
    for L in room.lamps:
        lp = np.array([L.x, L.y, L.z])
        to = lp - P
        dist = np.linalg.norm(to, axis=-1) + 1e-6
        ldir = to / dist[..., None]
        lam = np.clip((N * ldir).sum(-1), 0, 1)
        fall = L.power / (1.0 + dist * dist)
        blocked = np.zeros(seen.shape, bool)
        for b in room.boxes:
            blocked[seen] |= _hits_box(P[seen] + N[seen] * 1e-3, ldir[seen], b, dist[seen])
        if L.key:
            shadow = seen & (blocked | (lam <= 0.02))
        light += (lam * fall * ~blocked)[..., None] * np.array(L.rgb)
    # the corners: a soft darkening near the floor's edges and the boxes' feet
    ao = np.ones(seen.shape)
    fl = seen & (N[..., 1] > 0.5) & (P[..., 1] < 0.01)
    if fl.any():
        x, z = P[..., 0], P[..., 2]
        dmin = np.minimum.reduce([x - room.x0, room.x1 - x, z - room.z0, room.z1 - z])
        for b in room.boxes:
            dx = np.maximum(np.maximum(b.x0 - x, x - b.x1), 0); dz = np.maximum(np.maximum(b.z0 - z, z - b.z1), 0)
            dmin = np.minimum(dmin, np.hypot(dx, dz))
        ao = np.where(fl, 0.55 + 0.45 * np.clip(dmin / 0.7, 0, 1), ao)
    img = A * light * ao[..., None]
    # the grade: a cold room, warm where the lamps fall; the edges of the glass in the dark
    lum = img.mean(-1, keepdims=True)
    img = img * 0.85 + lum * 0.15 * np.array([0.8, 1.0, 1.05])
    ys, xs = np.mgrid[0:spec.H, 0:spec.W]
    vig = 1.0 - 0.45 * (((xs - spec.W / 2) / (spec.W / 2)) ** 2 + ((ys - spec.H / 2) / (spec.H / 2)) ** 2) / 2
    img = np.clip(img * vig[..., None], 0, 1) ** (1 / 1.25)
    img[~seen] = 0
    # five bits a channel, ordered-dithered
    th = BAYER[ys % 4, xs % 4][..., None]
    c5 = np.clip(np.floor(img * 31 + th), 0, 31).astype(np.int64)
    color555 = (c5[..., 0] << 10) | (c5[..., 1] << 5) | c5[..., 2]
    return color555, zbuf, shadow


GRID = 0.5                    # a body-light cell, world units (horror.c steps it as Q16 >> 15)
BODY_Y = (0.45, 1.0, 1.5)     # where on a standing body the light is sampled: shin, hip, chest
BODY_FACING = 0.6             # a body is no plane: the mean of a lamp's cosine over the side it lights


def grade(light):
    """the painter's own grade (without the glass's vignette), for a light that falls on white"""
    lum = light.mean(-1, keepdims=True)
    g = light * 0.85 + lum * 0.15 * np.array([0.8, 1.0, 1.05])
    return np.clip(g, 0, 1) ** (1 / 1.25)


def body_light(room: R.Room):
    """-> (gw, gh, words): the light a body standing in each GRID cell gets from the room's lamps, box shadows
    included, graded as the room is graded -- one 5:5:5 word a cell, row by row along z, for OBJ_OTINT"""
    gw = int(np.ceil((room.x1 - room.x0) / GRID)); gh = int(np.ceil((room.z1 - room.z0) / GRID))
    xs = room.x0 + (np.arange(gw) + 0.5) * GRID; zs = room.z0 + (np.arange(gh) + 0.5) * GRID
    Z, X = np.meshgrid(zs, xs, indexing="ij")
    light = np.zeros((gh, gw, 3))
    for y in BODY_Y:
        P = np.stack((X, np.full_like(X, y), Z), -1).reshape(-1, 3)
        acc = np.zeros_like(P) + np.array(room.ambient)
        for L in room.lamps:
            to = np.array([L.x, L.y, L.z]) - P
            dist = np.linalg.norm(to, axis=-1) + 1e-6
            ldir = to / dist[:, None]
            blocked = np.zeros(len(P), bool)
            for b in room.boxes:
                blocked |= _hits_box(P, ldir, b, dist)
            acc += (BODY_FACING * L.power / (1.0 + dist * dist) * ~blocked)[:, None] * np.array(L.rgb)
        light += acc.reshape(gh, gw, 3) / len(BODY_Y)
    c5 = np.clip(np.round(grade(light) * 31), 3, 31).astype(np.int64)
    words = (c5[..., 0] << 10) | (c5[..., 1] << 5) | c5[..., 2]
    return gw, gh, words.reshape(-1).tolist()


def preview(color555, path):
    from PIL import Image
    c = np.stack(((color555 >> 10) & 31, (color555 >> 5) & 31, color555 & 31), -1).astype(np.uint8)
    Image.fromarray((c << 3) | (c >> 2)).resize((spec.W * 2, spec.H * 2), 0).save(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in (sys.argv[1:] or list(R.ROOMS)):
        room = R.ROOMS[name]
        for i, cam in enumerate(room.cams):
            col, z, sh = paint(room, cam)
            preview(col, OUT / f"{name}{i}.png")
            print(f"{name} camera {i}: {int((z < spec.ZFAR).sum())} pixels with depth, "
                  f"{int(sh.sum())} in the key lamp's shadow -> {OUT / f'{name}{i}.png'}")


if __name__ == "__main__":
    main()
