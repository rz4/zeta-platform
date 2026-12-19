#!/usr/bin/env python3
"""gen_horror.py -- builds LIMIT-HORROR (working title): games/horror/horror.zol.

    python3 games/horror/gen_horror.py            # then: zeta run games/horror/horror.zol, zeta cross ...

What goes in:
  the rooms      rooms.py, painted by paint.py through each room's camera into a backdrop (spec.BG_SRC): colour,
                 the law's depth, the key lamp's shadow -- in the cart's CRAM, one per camera
  the fighter    TND's body (build/him, HORROR_BODY to name another): his idle, walk, run and gun clips as cart
                 meshes, cut at the hip into two halves as TND cuts him (MESH_NV_MAX), a frame's vertices and
                 face colours a run of CRAM each, the faces once
  the tables     rooms, boxes, doors, clips, sines -- in DMEM, for the C (horror.c)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from zeta import spec, zcc  # noqa: E402
from zeta.forge import Cart, Plate, Table  # noqa: E402
import house  # noqa: E402
import paint  # noqa: E402
import rooms as R  # noqa: E402

ONE = 65536
BODY = Path(os.environ.get("HORROR_BODY", Path.home() / "Workspace/limit/zeta-r1/build/him"))
CLIPS = ("idle", "walk", "run", "gun")          # horror.c's clip numbers 0..3
CUT = 1.009                                      # TND's hip cut (games/tnd/gen/00_setup.py)
NPAWN_MAX = 24                                   # pawns in the whole house, for now (a descriptor pair each)
PAWN_RGB = (21, 24, 17)                          # TND's PAWN_TINT (games/tnd/gen/06_yard_fight.py), multiplied by the light
VSH = 2                                          # a cart vertex is int16 << VSH, Q16.16: +-2 units


def q(v):
    return int(round(v * ONE))


def halves16(vals):
    h = [int(x) & 0xFFFF for x in vals] + [0]
    return [h[i] | h[i + 1] << 16 for i in range(0, len(h) - 1, 2)]


def fighter(cart):
    """-> (descriptor words, clip table, the per-half bases and strides)"""
    him = np.load(BODY / "out" / "him_d7.npz")
    bake = np.load(BODY / "body" / "boxer.npz")
    F = him["F"]
    V0 = bake["V_idle"][0]
    upper = V0[F].mean(1)[:, 2] >= CUT
    parts = []
    for mask in (upper, ~upper):
        faces = F[mask]
        vids = np.unique(faces)
        remap = {int(v): i for i, v in enumerate(vids)}
        tri = [(remap[int(a)], remap[int(c)], remap[int(b)]) for a, b, c in faces]     # (TND's winding flip)
        assert len(vids) <= spec.MESH_NV_MAX and len(tri) <= spec.MESH_NF_MAX
        parts.append((mask, vids, tri))
    frames = [(k, i) for k in CLIPS for i in range(bake["V_" + k].shape[0])]
    clip_tab, at = [], 0
    for k in CLIPS:
        n = bake["V_" + k].shape[0]
        clip_tab += [at, n]
        at += n
    desc, bases = [], []
    for mask, vids, tri in parts:
        fsym = cart.cram(Table([a | b << 10 | c << 20 for a, b, c in tri]), None)
        vw, cw = [], []
        for k, i in frames:
            V = bake["V_" + k][i][vids]
            Z = np.stack((-V[:, 1], V[:, 2], V[:, 0]), 1)                               # archive -> zeta axes
            vw += halves16(np.round(Z * ONE / (1 << VSH)).astype(np.int64).reshape(-1))
            S = bake["S_" + k][i][mask].astype(np.int64)
            cw += halves16(((S[:, 0] >> 3) << 10) | ((S[:, 1] >> 3) << 5) | (S[:, 2] >> 3))
        vstride, cstride = (len(vids) * 3 + 1) // 2, (len(tri) + 1) // 2
        assert len(vw) == vstride * len(frames) and len(cw) == cstride * len(frames)
        vsym, csym = cart.cram(Table(vw), None), cart.cram(Table(cw), None)
        desc += [len(vids) | len(tri) << 16, int(vsym), int(fsym), int(csym), VSH]
        bases.append((int(vsym), vstride, int(csym), cstride))
    return desc, clip_tab, bases


SIDE = {"n": 0, "s": 1, "e": 2, "w": 3}


def octahedron(cart):
    """a key: a small octahedron, its faces a cart mesh, one colour stream a kind (red, green, yellow)"""
    r = 0.11
    V = [(r, 0, 0), (-r, 0, 0), (0, r * 1.6, 0), (0, -r * 1.6, 0), (0, 0, r * 0.5), (0, 0, -r * 0.5)]
    F = [(0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (4, 3, 0), (1, 3, 4), (5, 3, 1), (0, 3, 5)]
    fsym = cart.cram(Table([a | b << 10 | c << 20 for a, b, c in F]), "key_faces")
    vsym = cart.cram(Table(halves16([int(round(c * ONE)) for v in V for c in v])), "key_verts")
    rgb = {"red": (31, 4, 3), "green": (6, 31, 8), "yellow": (31, 28, 4)}
    cs = []
    for k in house.KEYS:
        R5, G5, B5 = rgb[k]
        shade = [(max(0, R5 - d) << 10) | (max(0, G5 - d) << 5) | max(0, B5 - d) for d in (0, 6, 10, 4, 3, 9, 12, 7)]
        cs.append(int(cart.cram(Table(halves16(shade)), f"key_{k}")))
    return [len(V) | len(F) << 16, int(vsym), int(fsym), cs[0], 0], cs


def tables(cart, rooms, names):
    """paint every camera of every room; -> the DMEM tables"""
    room_w, cam_w, box_w, door_w, light_w, pawn_w, key_w = [], [], [], [], [], [], []
    for name in names:
        r = rooms[name]
        cat = len(cam_w) // 10
        for i, cam in enumerate(r.cams):
            col, z, sh = paint.paint(r, cam)
            bg = cart.cram(Plate(col.reshape(-1).tolist(), z.reshape(-1).tolist(), sh.reshape(-1).tolist()),
                           f"bg_{name}_{i}")
            paint.preview(col, paint.OUT / f"{name}_{i}.png")
            zx0, zz0, zx1, zz1 = cam.zone
            cam_w += [int(bg), q(cam.x), q(cam.y), q(cam.z), cam.yaw & 1023, cam.pitch & 1023,
                      q(zx0), q(zz0), q(zx1), q(zz1)]
        nb, bat = len(r.boxes), len(box_w) // 4
        for b in r.boxes:
            box_w += [q(b.x0), q(b.z0), q(b.x1), q(b.z1)]
        nd, dat = len(r.doors), len(door_w) // 6
        for d in r.doors:
            x, z_ = {"n": (d.at, r.z1), "s": (d.at, r.z0), "e": (r.x1, d.at), "w": (r.x0, d.at)}[d.side]
            door_w += [q(x), q(z_), SIDE[d.side], names.index(d.to), d.to_door,
                       house.KEYS.index(d.lock) + 1 if d.lock else 0]
        gw, gh, lw = paint.body_light(r)
        lat = len(light_w)
        light_w += [w << spec.OBJ_OTINT_SHIFT for w in lw]
        for x, z_, hd in r.pawns:
            pawn_w += [names.index(name), q(x), q(z_), hd & 1023]
        if r.key:
            key_w += [names.index(name), house.KEYS.index(r.key[0]) + 1, q(r.key[1]), q(r.key[2])]
        room_w += [len(r.cams), cat, q(r.x0), q(r.z0), q(r.x1), q(r.z1), nb, bat, nd, dat, lat, gw, gh]
    return dict(ROOM=room_w, CAM=cam_w, BOX=box_w or [0] * 4, DOOR=door_w, LIGHT=light_w,
                PAWN=pawn_w or [0] * 4, KEY=key_w or [0] * 4)


def main():
    cart = Cart("horror")
    if os.environ.get("HORROR_ROOMS") == "hand":                 # the first slice's two rooms
        rooms, names, start = R.ROOMS, list(R.ROOMS), 0
    else:
        h = house.generate()
        print(house.summary(h))
        rooms, names, start = h["rooms"], h["order"], h["order"].index(h["start"])
    T = tables(cart, rooms, names)
    npawn = sum(len(r.pawns) for r in rooms.values())
    nkey = sum(1 for r in rooms.values() if r.key)
    assert npawn <= NPAWN_MAX
    kdesc, kcs = octahedron(cart)
    desc, clip_tab, bases = fighter(cart)
    desc = desc * (1 + NPAWN_MAX)                    # his two halves, then each pawn's: a pose is its own descriptor
    syms = {"SIN": cart.data(Table(spec.SIN_Q14), "sin"),
            **{k: cart.data(Table(v), k.lower()) for k, v in T.items()},
            "KDESC": cart.data(Table(kdesc), "key_desc"),
            "CLIP": cart.data(Table(clip_tab), "clips"),
            "DESC": cart.data(Table(desc), "fighter_desc")}
    (v0, vs0, c0, cs0), (v1, vs1, c1, cs1) = bases
    defines = dict(
        ROOM_W=13, CAM_W=10, NKEY=nkey, KCS0=kcs[0], KCS1=kcs[1], KCS2=kcs[2], HYST=q(0.3), KEY_Y=q(0.9),
        KDESC_AT=int(syms["KDESC"]), NPAWN=npawn, PAWN_R=PAWN_RGB[0], PAWN_G=PAWN_RGB[1], PAWN_B=PAWN_RGB[2], RADIUS=q(0.3), STEP_IN=q(0.9), REACH=q(0.8), TURN=6, SHAMBLE=q(0.015), ZTURN=3, NEAR=q(0.7),
        WALK=q(0.03), RUN=q(0.07), BACK=q(0.018), FADE=40, START_ROOM=start, START_DOOR=0,
        PAD=spec.REG_PAD, PAD_UP=spec.PAD_UP, PAD_DOWN=spec.PAD_DOWN, PAD_LEFT=spec.PAD_LEFT,
        PAD_RIGHT=spec.PAD_RIGHT, PAD_A=spec.PAD_A, PAD_B=spec.PAD_B, PAD_R=spec.PAD_R,
        CAM_X=spec.CAM_X, CAM_Y=spec.CAM_Y, CAM_Z=spec.CAM_Z, CAM_YAW=spec.CAM_YAW, CAM_PITCH=spec.CAM_PITCH,
        BG_SRC=spec.BG_SRC, OL_BASE=spec.OL_BASE, OBJ_CART=spec.OBJ_CART, OBJ_CULL=spec.OBJ_CULL,
        OBJ_OTINT=spec.OBJ_OTINT, TINT_SHIFT=spec.OBJ_OTINT_SHIFT, GRID_SH=15,
        DESC_AT=int(syms["DESC"]), V0=v0, VS0=vs0, C0=c0, CS0=cs0, V1=v1, VS1=vs1, C1=c1, CS1=cs1)
    p = cart.program()
    mod = zcc.Module((HERE / "horror.c").read_text(), prefix="hr", defines=defines,
                     externs={k: int(v) for k, v in syms.items()}, alloc=cart.var)
    mod.call(p, "frame")
    p.emit("halt")
    mod.emit(p)
    out = cart.write(HERE / "horror.zol")
    print(cart.report())
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
