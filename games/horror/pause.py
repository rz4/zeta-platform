"""pause.py -- the pause: ITEMS and MAP, as old Resident Evil had them, the map in layers as TND's sector map began.

The player, 2026-12-20: "can we also have a inventory and map menu on pause like old resident evil, but the map can be
a 3D layered map bashed of what we atarted in TND". Asked: "One pause, two tabs" (START pauses; L / R the tab),
"Exploded stack, yours lit", "Visited + map items" (a map item a floor shows the floor whole), "RE grid + examine".

TND's map (games/tnd/gen/04_style_card_music.py, SECTORMAP): blocks baked into cart meshes at the build, a block's
height and shade its kind's, the pause bringing the scene in. Here: the folded house's four floors, a room a block,
stacked with gaps; a stair, ladder or elevator a column from a room to the floor above; a door a slab between two
blocks, a locked one its key's colour. A ROW of a floor (four rooms) is one cart mesh, built 16 ways -- one for each
set of its rooms that is showing -- so the cart only picks which (a descriptor's face and colour streams).

Everything the screens show that does not move is painted here once: the tab, the frames, the labels. What moves are
cart meshes (the items, the cursor, the map) and the item's name, a PLATE out of the far memory's last words.
Layout, colours, sizes, the gun's shape: MINE, placeholders.
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np

import paint
import rooms as R

FONTS = Path(os.environ.get("TL_FONTS", Path.home() / "Workspace/scratch/Z/main/terminal-horizon/assets/fonts"))
ACCENT = (255, 25, 55)
W, H, FOCAL = 320, 288, 256
UI_Z = 4.0                                   # the items' plane: 64 pixels a unit
ITEMS = [("HANDGUN", "gun"), ("RED KEY", "red"), ("GREEN KEY", "green"), ("YELLOW KEY", "yellow")]
NAME_W, NAME_H = 160, 16

# the ITEMS screen
EX = (12, 40, 150, 176)                      # the examine window
SLOT_W, SLOT_H, SLOT_X, SLOT_Y, SLOT_GAP = 66, 30, 168, 40, 4
DESC = (12, 186, 308, 222)
TABS = (("ITEMS", 12), ("MAP", 92))

# the MAP's stack
CELL, BLOCK, SLAB, LAYER = 1.0, 0.8, 0.24, 2.3
PITCH_DEG = 21                               # how far down the map looks: low enough that the layers part


def slot_box(k):
    c, r = k & 1, k >> 1
    x = SLOT_X + c * (SLOT_W + SLOT_GAP)
    y = SLOT_Y + r * (SLOT_H + SLOT_GAP)
    return x, y, x + SLOT_W, y + SLOT_H


def to_world(sx, sy, z=UI_Z):
    """a glass pixel -> the point at depth z under it, for the pause's camera (at the origin, yaw 0, pitch 0)"""
    return (sx - W / 2) * z / FOCAL, -(sy - H / 2) * z / FOCAL, z


def project(cam, p):
    """a world point -> the glass (paint.rays undone)"""
    import house
    dx, dy, dz = p[0] - cam.x, p[1] - cam.y, p[2] - cam.z
    dx, dz = house._rot(dx, dz, -cam.yaw)
    dy, dz = house._rot(dy, dz, -cam.pitch)
    return W / 2 + dx / dz * FOCAL - 0.5, H / 2 - dy / dz * FOCAL - 0.5, dz


def _font(name, size):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONTS / name), size)


def _to555(img):
    a = np.asarray(img.convert("RGB")).astype(np.float64) / 255.0
    ys, xs = np.mgrid[0:H, 0:W]
    th = paint.BAYER[ys % 4, xs % 4][..., None]
    c5 = np.clip(np.floor(a * 31 + th * 0.999), 0, 31).astype(np.int64)
    return (c5[..., 0] << 10) | (c5[..., 1] << 5) | c5[..., 2]


def _frame(d, tab):
    """the screen's ground and its tabs"""
    from PIL import ImageDraw
    big = _font("Compacta Regular.otf", 22)
    for name, x in TABS:
        on = name == tab
        d.rectangle((x, 8, x + 72, 30), fill=(150, 14, 34) if on else (26, 22, 30),
                    outline=(255, 90, 110) if on else (70, 64, 78))
        bx0, by0, bx1, by1 = d.textbbox((0, 0), name, font=big)
        d.text((x + (72 - (bx1 - bx0)) // 2 - bx0, 8 + (22 - (by1 - by0)) // 2 - by0), name, font=big,
               fill=(255, 235, 235) if on else (110, 104, 116))
    d.line((8, 34, W - 9, 34), fill=(120, 20, 40))
    mono = _font("ShareTechMono-Regular.ttf", 11)
    d.text((12, H - 18), "L/R TAB    START RESUME", font=mono, fill=(120, 110, 124))


def backdrop_items():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), (8, 5, 12))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 2):                                     # TL's scanlines, faint
        d.line((0, y, W, y), fill=(11, 7, 16))
    _frame(d, "ITEMS")
    d.rectangle(EX, fill=(4, 3, 8), outline=(90, 80, 100))
    for k in range(8):
        d.rectangle(slot_box(k), fill=(16, 12, 20), outline=(70, 62, 80))
    d.rectangle(DESC, fill=(6, 4, 10), outline=(90, 80, 100))
    mono = _font("ShareTechMono-Regular.ttf", 11)
    d.text((168, 178 - 14), "A EXAMINE   B BACK", font=mono, fill=(120, 110, 124))
    col = _to555(img)
    return col, np.full((H, W), 0xFFFF, np.int64)


def backdrop_map(cam, floors=4):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), (6, 4, 10))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 2):
        d.line((0, y, W, y), fill=(9, 6, 14))
    _frame(d, "MAP")
    big = _font("Compacta Regular.otf", 20)
    for f in range(floors):                                     # the floors' names, left of their layer
        pts = [project(cam, (sx_ * 2 * CELL, f * LAYER, sz_ * 2 * CELL)) for sx_ in (-1, 1) for sz_ in (-1, 1)]
        lx = min(p_[0] for p_ in pts)
        ly = sum(p_[1] for p_ in pts) / 4
        d.text((max(4, lx - 30), ly - 12), f"{f + 1}F", font=big, fill=(200, 60, 80))
    mono = _font("ShareTechMono-Regular.ttf", 10)
    y = H - 34
    for label, c in (("STAIRS", (220, 220, 210)), ("LADDER", (170, 110, 60)), ("ELEVATOR", (110, 150, 200))):
        w_ = d.textbbox((0, 0), label, font=mono)[2]
        d.rectangle((W - 12 - w_ - 12, y + 2, W - 12 - w_ - 6, y + 9), fill=c)
        d.text((W - 12 - w_, y), label, font=mono, fill=(140, 130, 146))
        y -= 12
    d.text((12, H - 32), "UP/DOWN FLOOR", font=mono, fill=(120, 110, 124))
    return _to555(img), np.full((H, W), 0xFFFF, np.int64)


def name_plates():
    """each item's name, a plate's words: white mono on nothing (PLATE_CLEAR where there is no ink)"""
    from PIL import Image, ImageDraw
    from zeta import spec
    font = _font("ShareTechMono-Regular.ttf", 14)
    out = []
    for name, _ in ITEMS:
        img = Image.new("L", (NAME_W, NAME_H), 0)
        ImageDraw.Draw(img).text((2, 0), name, font=font, fill=255)
        a = np.asarray(img) > 110
        c = (28 << 10) | (27 << 5) | 26
        words = np.where(a, (1 << 16) | c, spec.PLATE_CLEAR).reshape(-1)       # depth 1: in front of everything
        out.append([int(w) for w in words])
    return out


# ---- the meshes ----------------------------------------------------------------------------------------------------
def _box(x0, y0, z0, x1, y1, z1, top, side, side2=None, bottom=False):
    """a box's vertices and faces (outward), and each face's colour: the top, the sides (two shades)"""
    side2 = side2 or side
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    F = [((4, 7, 6), top), ((4, 6, 5), top),
         ((0, 1, 5), side), ((0, 5, 4), side), ((2, 3, 7), side), ((2, 7, 6), side),
         ((1, 2, 6), side2), ((1, 6, 5), side2), ((3, 0, 4), side2), ((3, 4, 7), side2)]
    if bottom:
        F += [((0, 2, 1), side), ((0, 3, 2), side)]
    return V, F


def _merge(parts):
    V, F = [], []
    for v, f in parts:
        b = len(V)
        V += v
        F += [((a + b, c + b, e + b), col) for (a, c, e), col in f]
    return V, F


def c5(rgb):
    return (rgb[0] * 31 // 255) << 10 | (rgb[1] * 31 // 255) << 5 | (rgb[2] * 31 // 255)


def gun_mesh():
    steel, dark, grip = c5((120, 124, 132)), c5((70, 72, 80)), c5((60, 44, 34))
    return _merge([_box(-0.16, 0.02, -0.03, 0.16, 0.09, 0.03, steel, dark, dark, True),       # the slide
                   _box(-0.15, -0.14, -0.028, -0.06, 0.02, 0.028, grip, grip, dark, True),    # the grip
                   _box(-0.04, -0.04, -0.012, 0.02, 0.02, 0.012, dark, dark, dark, True)])    # the guard


def frame_mesh(w, h, t):
    """the cursor: a rectangle of four bars facing the camera, w x h world units, t thick"""
    c = c5(ACCENT)
    parts = []
    for x0, y0, x1, y1 in ((-w / 2, h / 2 - t, w / 2, h / 2), (-w / 2, -h / 2, w / 2, -h / 2 + t),
                           (-w / 2, -h / 2, -w / 2 + t, h / 2), (w / 2 - t, -h / 2, w / 2, h / 2)):
        v = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
        parts.append((v, [((0, 2, 1), c), ((0, 3, 2), c)]))
    return _merge(parts)


VIA_COL = {"stairs": (220, 220, 210), "ladder": (170, 110, 60), "elevator": (110, 150, 200)}
LOCK_COL = {"red": (255, 40, 40), "green": (40, 230, 70), "yellow": (250, 220, 40), "": (110, 104, 120)}


def map_rows(h):
    """the folded house's map: for each (floor, row) its vertices, and for each of the 16 sets of its four cells the
    faces and colours to draw. -> rows: [(V, [faces(mask) for mask in 0..15]], and room -> its cells [(floor, row,
    column)], a tall room's by level (an elevator car has none: it is the columns between floors)"""
    rooms = h["rooms"]
    where, at = {}, {}
    for nm, r in rooms.items():
        cl = list(r.cells) or ([] if r.lift else [(int(nm[1]), int(nm[3]), int(nm[4]))])
        where[nm] = [(f, z, x) for f, x, z in cl]
        for lev, (f, x, z) in enumerate(cl):
            at[(f, x, z)] = (r, lev)
    up = {}                                                     # a cell -> how it goes up to the cell above
    for (f, x, z), (r, lev) in at.items():
        for fl in r.flights:
            if fl.lo == lev:
                up[(f, x, z)] = "stairs"
        for ld in r.ladders:
            if ld.lo == lev:
                up[(f, x, z)] = "ladder"
        for d in r.doors:
            if d.stair == "up":
                up[(f, x, z)] = d.via
    for car in rooms.values():                                  # a car: a column between the floors it stops at
        if car.lift:
            stops = []
            for c in car.doors:
                o = rooms[c.to]
                lev = o.doors[c.to_door].level
                cl = list(o.cells) or [(int(o.name[1]), int(o.name[3]), int(o.name[4]))]
                stops.append(cl[lev])
            stops.sort()
            for a_, b_ in zip(stops, stops[1:]):
                up[a_] = "elevator"
    rows = []
    for f in range(4):
        for z in range(4):
            per = []
            for x in range(4):
                r, lev = at[(f, x, z)]
                X, Z, Y = (x - 1.5) * CELL, (z - 1.5) * CELL, f * LAYER
                b = BLOCK / 2
                shade = 165 - 9 * min(r.danger, 11)
                top = c5((shade, shade + 6, shade + 22))
                parts = [_box(X - b, Y, Z - b, X + b, Y + SLAB, Z + b, top, c5((70, 72, 90)), c5((50, 50, 66)))]
                if (f, x, z) in up:                             # the column to the floor above
                    col = c5(VIA_COL[up[(f, x, z)]])
                    cx, cz = X + 0.2, Z + 0.2
                    parts.append(_box(cx - 0.05, Y + SLAB, cz - 0.05, cx + 0.05, Y + LAYER, cz + 0.05, col, col,
                                      c5(tuple(v * 2 // 3 for v in VIA_COL[up[(f, x, z)]]))))
                for d in r.doors:
                    if d.level == lev and not d.stair and d.via != "car" and d.side in "en":   # east or north: a slab
                        lk = d.lock if isinstance(d.lock, str) else ""
                        col = c5(LOCK_COL[lk])
                        if d.side == "e":
                            parts.append(_box(X + b, Y + 0.05, Z - 0.09, X + CELL - b, Y + 0.13, Z + 0.09, col, col))
                        else:
                            parts.append(_box(X - 0.09, Y + 0.05, Z + b, X + 0.09, Y + 0.13, Z + CELL - b, col, col))
                per.append(_merge(parts))
            V = []
            faces = []
            for v, f_ in per:
                b0 = len(V)
                V += v
                faces.append([((a + b0, c + b0, e + b0), col) for (a, c, e), col in f_])
            masks = [[fc for k in range(4) if m >> k & 1 for fc in faces[k]] for m in range(16)]
            rows.append((V, masks))
    return rows, where


def map_camera():
    """the stack seen from above a corner, as far back as it takes to fit the glass between the tabs and the legend"""
    import house
    pts = [(sx * 2 * CELL, f * LAYER + y, sz * 2 * CELL) for sx in (-1, 1) for sz in (-1, 1) for f in range(4)
           for y in (0, SLAB, LAYER if f < 3 else SLAB)]
    tgt = (0.0, 1.5 * LAYER, 0.0)
    for dist in np.arange(6.0, 30.0, 0.25):
        yaw = 128 + 512                                   # from the (-x, -z) corner, looking in
        ex = tgt[0] + dist * math.cos(math.radians(PITCH_DEG)) * math.sin(math.radians(45))
        ez = tgt[2] - dist * math.cos(math.radians(PITCH_DEG)) * math.cos(math.radians(45))
        cam = R.Camera(-ex, tgt[1] + dist * math.sin(math.radians(PITCH_DEG)), ez, 0, 0, (0, 0, 0, 0))
        cam.yaw, cam.pitch = house.aim(cam.x, cam.y, cam.z, *tgt)
        s = [project(cam, p) for p in pts]
        if all(36 <= x <= W - 16 and 40 <= y <= H - 44 and dz > 0.5 for x, y, dz in s):
            return cam
    raise AssertionError("the map does not fit the glass")


if __name__ == "__main__":
    import house
    cam = map_camera()
    print("map camera", round(cam.x, 2), round(cam.y, 2), round(cam.z, 2), cam.yaw, cam.pitch)
    for nm, (col, z) in (("pause_items", backdrop_items()), ("pause_map", backdrop_map(cam))):
        paint.preview(col, paint.OUT / f"{nm}.png")
    h = house.generate_fold()
    rows, where = map_rows(h)
    print("rows", len(rows), "vertices", sum(len(v) for v, _ in rows), "faces, all shown",
          sum(len(m[15]) for _, m in rows))
