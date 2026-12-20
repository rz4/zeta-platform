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
import title  # noqa: E402

ONE = 65536
BODY = Path(os.environ.get("HORROR_BODY", Path.home() / "Workspace/limit/zeta-r1/build/him"))
CLIPS = ("idle", "walk", "run", "gun")          # horror.c's clip numbers 0..3
CUT = 1.009                                      # TND's hip cut (games/tnd/gen/00_setup.py)
NPAWN_MAX = 96                                   # pawns in the whole house, for now (a descriptor pair each)
PAWN_RGB = (21, 24, 17)                          # TND's PAWN_TINT (games/tnd/gen/06_yard_fight.py), multiplied by the light
PAWN_SLOTS = 3                                   # pawns drawn in one room at most (a descriptor pair each)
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


# ---- THE STREAM (his calls, 2026-12-19: "Stream from SD", "8x8, 64 rooms", then "~200 rooms, cache") ---------------
# The CRAM holds the angles nearest the start, as backdrops (BG_SRC), and every room's RECORD (its walls, cameras,
# doors, boxes and light map, moved into DMEM when he comes through a door). Every other angle lies on the card (slot
# ROOMS_SLOT, stream.bin) and is read into the FAR MEMORY, which is now a CACHE of NSLOT angles: the one he needs now,
# then his room's, then outward through the doors; when it is full, a new angle takes the slot of the one whose room
# is farthest from him by doors -- never one nearer than itself, so the cache settles instead of churning. A card
# read is at most SD_MAX words and one is in flight at a time, so a chunk is 1,024 words a SECOND frame: CH words of
# the picture and their checksum (seeded, so the zeros a card gives in its first second never pass). NCH chunks an
# angle, about 3 s. Drawn from the far memory as a full-glass PLATE (spec.PLATE_BASE).
ROOMS_SLOT = 5                                   # spec's slot table: "Stream", stream.bin, deferload (TND: 2, 4, 6, 7)
CH = spec.SD_MAX - 1
NCH = -(-spec.BG_WORDS // CH)                    # 91
FAR_STRIDE = NCH * CH                            # 93,093 words an angle in the far memory
NSLOT = spec.FAR_WORDS // FAR_STRIDE             # 180
CK_SEED = 0x5A5A5A5A
LBUF_N = 700                                     # the biggest room's light map (a great hall: 28 x 24 cells)
RB_N = 1024                                      # a room's record and light map, in DMEM
ROOM_FILE = paint.OUT / "horror-rooms.bin"
# the start menu, and room in the CRAM for the boot film in front of it (his, 2026-12-20: "and the zeta boot movie",
# then "no the short version of the zeta boot like in tnd": zeta/deploy.with_film(short=True) -- the white, ZETA,
# the fade to black -- no sky plates, a few thousand CRAM words below the game's; the whole film wanted 368,641)
TITLE = os.environ.get("HORROR_TITLE", "1") == "1"
FILM = os.environ.get("HORROR_FILM", "1") == "1"
FILM_WORDS = 16_000


def plate_words(col, z):
    """a far plate's word: depth high, colour low, bit 15 CLEAR (spec.PLATE_CLEAR set is a pixel that is not there --
    so the key lamp's shadow bit, which a backdrop keeps there, has no place in a streamed angle)"""
    return ((z.astype(np.int64) & 0xFFFF) << 16) | (col.astype(np.int64) & 0x7FFF)


def bfs_rooms(rooms, names, start):
    order, seen = [start], {start}
    for u in order:
        for d in rooms[u].doors:
            if d.to not in seen:
                seen.add(d.to)
                order.append(d.to)
    return order + [n for n in names if n not in seen]


def tables(cart, rooms, names, start, reserve=0):
    """paint every camera of every room. names is in door order from the start, so the first rooms' angles are the
    CRAM's (cam < NRES) and angle cam - NRES is the card's. -> the DMEM tables, NRES, NSTREAM"""
    rmap, dto, key_w = [], [], []
    zr, zx, zz, zh = [], [], [], []
    cams_before, n_cam = [], 0
    for name in names:
        cams_before.append(n_cam)
        n_cam += len(rooms[name].cams)
    door_before, n_door = [], 0
    for name in names:
        door_before.append(n_door)
        n_door += len(rooms[name].doors)
    # every room's record + light map, into the CRAM first (small), then backdrops while they fit
    recs = []
    for i, name in enumerate(names):
        r = rooms[name]
        gw, gh, lw = paint.body_light(r)
        assert gw * gh <= LBUF_N, (name, gw, gh)
        rec = [q(r.x0), q(r.z0), q(r.x1), q(r.z1), gw, gh, len(r.boxes), len(r.doors), len(r.cams)]
        rec += [0] * (10 * len(r.cams))                                 # the cameras: filled below (bg is placed later)
        for d in r.doors:
            x, z_ = {"n": (d.at, r.z1), "s": (d.at, r.z0), "e": (r.x1, d.at), "w": (r.x0, d.at)}[d.side]
            rec += [q(x), q(z_), SIDE[d.side]]
        for b in r.boxes:
            rec += [q(b.x0), q(b.z0), q(b.x1), q(b.z1)]
        rec += [w << spec.OBJ_OTINT_SHIFT for w in lw]
        assert len(rec) <= RB_N
        recs.append(rec)
    rec_at, at_ = [], 0
    for rec in recs:
        rec_at.append(at_)
        at_ += len(rec)
    blob = [w for rec in recs for w in rec]
    left = spec.CRAM_WORDS - 1 - sum(len(r.words()) for _, r in cart._cram) - len(blob) - RB_N - 64 - reserve
    nres = 0
    for name in names:
        k = len(rooms[name].cams)
        if (nres + k) * spec.BG_WORDS > left:
            break
        nres += k
    nstream = n_cam - nres
    # the card file, written as it is painted
    img = np.lib.format.open_memmap(str(ROOM_FILE) + ".tmp.npy", mode="w+", dtype=np.uint32,
                                    shape=(max(1, nstream) * NCH * spec.SD_MAX,))
    for i, name in enumerate(names):
        r = rooms[name]
        for j, cam in enumerate(r.cams):
            c = cams_before[i] + j
            col, z, sh = paint.paint(r, cam)
            if c < 8 or c % 37 == 0:
                paint.preview(col, paint.OUT / f"{name}_{j}.png")
            if c < nres:
                bg = int(cart.cram(Plate(col.reshape(-1).tolist(), z.reshape(-1).tolist(), sh.reshape(-1).tolist()),
                                   f"bg_{name}_{j}"))
            else:
                bg = 0
                w = plate_words(col.reshape(-1), z.reshape(-1))
                w = np.concatenate([w, np.zeros(FAR_STRIDE - len(w), np.int64)])
                s_ = c - nres
                for ch in range(NCH):
                    piece = w[ch * CH:(ch + 1) * CH]
                    at = (s_ * NCH + ch) * spec.SD_MAX
                    img[at:at + CH] = piece.astype(np.uint32)
                    img[at + CH] = (int(piece.sum()) + CK_SEED) & 0xFFFFFFFF
            zx0, zz0, zx1, zz1 = cam.zone
            recs[i][9 + 10 * j:9 + 10 * (j + 1)] = [bg, q(cam.x), q(cam.y), q(cam.z), cam.yaw & 1023,
                                                     cam.pitch & 1023, q(zx0), q(zz0), q(zx1), q(zz1)]
        if i % 20 == 0:
            print(f"  painted {i + 1}/{len(names)} rooms", flush=True)
    img.flush()
    img.tofile(ROOM_FILE)
    first = img[:spec.SD_SIM_SLOT_WORDS].tolist()
    del img
    Path(str(ROOM_FILE) + ".tmp.npy").unlink()
    blob = [w for rec in recs for w in rec] + [0] * RB_N                 # (a record's DMA may read past its end)
    rsym = int(cart.cram(Table(blob), "room_records"))
    for i, name in enumerate(names):
        r = rooms[name]
        assert len(recs[i]) < 1 << 10 and rsym + rec_at[i] < 1 << 22
        rmap += [len(r.cams) | cams_before[i] << 4, len(r.doors) | door_before[i] << 4,
                 (rsym + rec_at[i]) | len(recs[i]) << 22]
        for d in r.doors:
            lock = house.KEYS.index(d.lock) + 1 if d.lock else 0
            dto.append(names.index(d.to) | d.to_door << 12 | lock << 16)
        for x, z_, hd in r.pawns:
            zr.append(i); zx.append(q(x)); zz.append(q(z_)); zh.append(hd & 1023)
        if r.key:
            key_w += [i, house.KEYS.index(r.key[0]) + 1, q(r.key[1]), q(r.key[2])]
    cart.sd(ROOMS_SLOT, Table(first), "rooms")                         # (the modelled card: its first words)
    print(f"stream: {nres} angles in the CRAM, {nstream} on the card ({ROOM_FILE}, "
          f"{nstream * NCH * spec.SD_MAX * 4 / 1e6:.0f} MB); {len(blob)} CRAM words of room records")
    np_ = len(zr)
    return dict(RMAP=rmap, DTO=dto, KEY=key_w or [0] * 4, ZR=zr or [0], ZX=zx or [0], ZZ=zz or [0],
                ZH=zh or [0], ZF=[-1] * max(1, np_)), nres, nstream


def main():
    cart = Cart("horror")
    global ROOM_FILE
    variant = os.environ.get("HORROR_ROOMS", "")
    if variant == "hand":                                        # the first slice's two rooms
        rooms, names, start = R.ROOMS, list(R.ROOMS), "hall"
    else:
        if variant == "fold":                                    # his Hilbert fold: 8 x 8 -> 4 floors of 4 x 4
            ROOM_FILE = paint.OUT / "horror-fold-rooms.bin"
            h = house.generate_fold()
        else:
            h = house.generate()
        print(house.summary(h).splitlines()[0])
        rooms, start = h["rooms"], h["start"]
        names = bfs_rooms(rooms, h["order"], start)              # door order from the start: the CRAM's are first
    npawn = sum(len(r.pawns) for r in rooms.values())
    nkey = sum(1 for r in rooms.values() if r.key)
    assert max(len(r.pawns) for r in rooms.values()) <= PAWN_SLOTS
    kdesc, kcs = octahedron(cart)
    desc, clip_tab, bases = fighter(cart)
    # the start menu (his, 2026-12-20; title.py): two painted pictures in the CRAM, the flicker, the pawn's light
    tsyms, tdef = {}, dict(TITLE=0)
    if TITLE:
        (lit, dim), tcam = title.pictures()
        tbg = [int(cart.cram(Plate(c.reshape(-1).tolist(), z.reshape(-1).tolist(), sh.reshape(-1).tolist()), n_))
               for (c, z, sh), n_ in ((lit, "title_lit"), (dim, "title_dim"))]
        tl_lit, tl_dim = title.pawn_light()
        tint = lambda w: spec.OBJ_OTINT | ((((w >> 10) & 31) * PAWN_RGB[0] >> 5) << 10 |
                                           (((w >> 5) & 31) * PAWN_RGB[1] >> 5) << 5 |
                                           ((w & 31) * PAWN_RGB[2] >> 5)) << spec.OBJ_OTINT_SHIFT
        tsyms = {"FLK": cart.data(Table(title.flicker()), "flicker"),
                 "TLIT": cart.data(Table([tint(w) for w in tl_lit + tl_dim]), "title_light")}
        tdef = dict(TITLE=1, TBG_LIT=tbg[0], TBG_DIM=tbg[1], TCAM_X=q(tcam.x), TCAM_Y=q(tcam.y), TCAM_Z=q(tcam.z),
                    TCAM_YAW=tcam.yaw & 1023, TCAM_PITCH=tcam.pitch & 1023, TFAR=q(title.PAWN_FAR),
                    TNEAR=q(title.PAWN_NEAR), TPAWN_X=q(0.0), TL_GH=len(tl_lit), PAD_START=spec.PAD_START)
    else:
        tsyms = {"FLK": cart.data(Table([1]), "flicker"), "TLIT": cart.data(Table([0]), "title_light")}
        tdef.update(TBG_LIT=0, TBG_DIM=0, TCAM_X=0, TCAM_Y=0, TCAM_Z=0, TCAM_YAW=0, TCAM_PITCH=0, TFAR=0, TNEAR=0,
                    TPAWN_X=0, TL_GH=1, PAD_START=spec.PAD_START)
    T, nres, nstream = tables(cart, rooms, names, start, FILM_WORDS if FILM else 0)
    desc = desc * (1 + PAWN_SLOTS)                   # his two halves, then a pair a pawn drawn in his room
    syms = {"SIN": cart.data(Table(spec.SIN_Q14), "sin"),
            **{k: cart.data(Table(v), k.lower()) for k, v in T.items()},
            "KDESC": cart.data(Table(kdesc), "key_desc"),
            "CLIP": cart.data(Table(clip_tab), "clips"),
            "DESC": cart.data(Table(desc), "fighter_desc"), **tsyms}
    (v0, vs0, c0, cs0), (v1, vs1, c1, cs1) = bases
    defines = dict(
        NROOM=len(names), NKEY=nkey, KCS0=kcs[0], KCS1=kcs[1], KCS2=kcs[2], HYST=q(0.3),
        KEY_Y=q(0.9), KDESC_AT=int(syms["KDESC"]), NPAWN=npawn, PAWN_SLOTS=PAWN_SLOTS,
        PAWN_R=PAWN_RGB[0], PAWN_G=PAWN_RGB[1], PAWN_B=PAWN_RGB[2], RADIUS=q(0.3), STEP_IN=q(0.9), REACH=q(0.8),
        TURN=6, SHAMBLE=q(0.015), ZTURN=3, NEAR=q(0.7),
        WALK=q(0.03), RUN=q(0.07), BACK=q(0.018), FADE=40, START_ROOM=names.index(start), START_DOOR=0,
        PAD=spec.REG_PAD, PAD_UP=spec.PAD_UP, PAD_DOWN=spec.PAD_DOWN, PAD_LEFT=spec.PAD_LEFT,
        PAD_RIGHT=spec.PAD_RIGHT, PAD_A=spec.PAD_A, PAD_B=spec.PAD_B, PAD_R=spec.PAD_R, REG_FRAME=spec.REG_FRAME,
        CAM_X=spec.CAM_X, CAM_Y=spec.CAM_Y, CAM_Z=spec.CAM_Z, CAM_YAW=spec.CAM_YAW, CAM_PITCH=spec.CAM_PITCH,
        BG_SRC=spec.BG_SRC, OL_BASE=spec.OL_BASE, OBJ_CART=spec.OBJ_CART, OBJ_CULL=spec.OBJ_CULL,
        OBJ_OTINT=spec.OBJ_OTINT, TINT_SHIFT=spec.OBJ_OTINT_SHIFT, GRID_SH=15,
        DESC_AT=int(syms["DESC"]), V0=v0, VS0=vs0, C0=c0, CS0=cs0, V1=v1, VS1=vs1, C1=c1, CS1=cs1,
        # the stream and the cache
        NRES=nres, NSTREAM=max(1, nstream), NSLOT=NSLOT, NCH=NCH, CH=CH, FAR_STRIDE=FAR_STRIDE, CK_SEED=CK_SEED,
        ROOMS_SLOT=ROOMS_SLOT, RB_N=RB_N,
        SD_SLOT=spec.SD_SLOT, SD_OFF=spec.SD_OFF, SD_DST=spec.SD_DST, SD_LEN=spec.SD_LEN, SD_GO=spec.SD_GO,
        SD_ASK=spec.SD_READ | 1 << spec.SD_WAIT_SHIFT, SD_MAX=spec.SD_MAX, CARD_AWAKE=60,
        FAR_ADDR=spec.FAR_ADDR, FAR_DMEM=spec.FAR_DMEM, FAR_LEN=spec.FAR_LEN, FAR_GO=spec.FAR_GO,
        FAR_STORE=spec.FAR_STORE, PLATE_BASE=spec.PLATE_BASE, GLASS_WH=spec.H << 16 | spec.W,
        DMA_SRC=spec.DMA_SRC, DMA_DST=spec.DMA_DST, DMA_LEN=spec.DMA_LEN, DMA_GO=spec.DMA_GO, **tdef)
    p = cart.program()
    mod = zcc.Module((HERE / "horror.c").read_text(), prefix="hr", defines=defines,
                     externs={k: int(v) for k, v in syms.items()}, alloc=cart.var)
    mod.call(p, "frame")
    p.emit("halt")
    mod.emit(p)
    out = cart.write(HERE / ("horror-fold.zol" if variant == "fold" else "horror.zol"))
    print(cart.report())
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
