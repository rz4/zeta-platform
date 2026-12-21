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
import paint
import vertical as V  # noqa: E402
import rooms as R  # noqa: E402
import title  # noqa: E402
import pause  # noqa: E402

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
    rgb = {"red": (31, 4, 3), "green": (6, 31, 8), "yellow": (31, 28, 4), "map": (27, 26, 22)}
    cs = []
    for k in house.KEYS + ("map",):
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
# THE STREAM'S HEADER (switch, off: HORROR_STREAM_HEAD=1; 2026-12-21, with the library core, zeta/library.py). The
# card file was a bare run of angles: a stream.bin of another build beside this cart passes every chunk's checksum
# and draws another house's rooms. With the switch the file opens with one block -- STREAM_MAGIC, this build's
# STREAM_ID (a CRC of the angles), NSTREAM, NCH, CH -- read once before any angle; a file that is not this cart's
# is never streamed from.
STREAM_HEAD = os.environ.get("HORROR_STREAM_HEAD", "0") == "1"
HEAD_W = spec.SD_MAX if STREAM_HEAD else 0
STREAM_MAGIC = 0x5A535452                        # "ZSTR"
STREAM_ID = 0
# the start menu, and room in the CRAM for the boot film in front of it (his, 2026-12-20: "and the zeta boot movie",
# then "no the short version of the zeta boot like in tnd": zeta/deploy.with_film(short=True) -- the white, ZETA,
# the fade to black -- no sky plates, a few thousand CRAM words below the game's; the whole film wanted 368,641)
TITLE = os.environ.get("HORROR_TITLE", "1") == "1"
FILM = os.environ.get("HORROR_FILM", "1") == "1"
FILM_WORDS = 64_000      # the film shelves the game's program (32,768 words) in the CRAM too: 16,000 failed once
                         # the pause took the slack ("CRAM segment full", 22,933 left of what it wanted)


def plate_words(col, z):
    """a far plate's word: depth high, colour low, bit 15 CLEAR (spec.PLATE_CLEAR set is a pixel that is not there --
    so the key lamp's shadow bit, which a backdrop keeps there, has no place in a streamed angle)"""
    return ((z.astype(np.int64) & 0xFFFF) << 16) | (col.astype(np.int64) & 0x7FFF)


def painted(r, cam):
    """paint.paint, kept in build/horror/paintcache by what the room and the camera ARE (their full description and
    paint.py's own bytes): a picture is painted once until either changes"""
    import hashlib
    import contextlib
    import raytrace as T_
    cut = V.cutaway(r, cam)                      # (HORROR_CUTAWAY; empty, the key is the key it always was)
    by_ray = T_.TRACE and not house._flat(r)     # (HORROR_TRACE: the rooms the machine's pass paints wrong)
    key = hashlib.sha1((repr(r) + repr(cam) + open(paint.__file__).read()
                        + (f"cut{sorted(cut)}" if cut else "")
                        + ("trace" + open(T_.__file__).read() if by_ray else "")).encode()).hexdigest()
    f = paint.OUT / "paintcache" / f"{key}.npz"
    if f.exists():
        a = np.load(f)
        return a["col"], a["z"], a["sh"]
    if cut:                                      # the cut boxes are not drawn, but still cast their shadows: paint's
        import copy                              # pieces() see the room without them, its lamps the room with them
        bare = copy.copy(r)
        bare.boxes = [b for i, b in enumerate(r.boxes) if i not in cut]
        whole = paint.pieces
        paint.pieces = lambda room: whole(bare if room is r else room)
        try:
            with (T_.traced() if by_ray else contextlib.nullcontext()):
                col, z, sh = paint.paint(r, cam)
        finally:
            paint.pieces = whole
    else:
        with (T_.traced() if by_ray else contextlib.nullcontext()):
            col, z, sh = paint.paint(r, cam)
    f.parent.mkdir(parents=True, exist_ok=True)
    np.savez(f, col=col, z=z, sh=sh)
    return col, z, sh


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
        furn = [b for b in r.boxes if b.kind == ""]                    # (struct: painted; he stands by the walk code)
        rec = [q(r.x0), q(r.z0), q(r.x1), q(r.z1), gw, gh, len(furn), len(r.doors), len(r.cams)]
        rec += [0] * (10 * len(r.cams))                                 # the cameras: filled below (bg is placed later)
        for d in r.doors:
            x, z_ = {"n": (d.at, r.z1), "s": (d.at, r.z0), "e": (r.x1, d.at), "w": (r.x0, d.at)}[d.side]
            rec += [q(x), q(z_), SIDE[d.side] | d.level << 2]           # (its level: vertical.py)
        for b in furn:
            rec += [q(b.x0), q(b.z0), q(b.x1), q(b.z1)]
        codes = V.codes(r)                                              # the walk code, in the light word's low bits
        assert max(codes) < 1 << spec.OBJ_OTINT_SHIFT
        rec += [w << spec.OBJ_OTINT_SHIFT | c for w, c in zip(lw, codes)]
        rec += V.tail_words(r, names, q)
        assert len(rec) <= RB_N, (name, len(rec))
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
                                    shape=(HEAD_W + max(1, nstream) * NCH * spec.SD_MAX,))
    for i, name in enumerate(names):
        r = rooms[name]
        for j, cam in enumerate(r.cams):
            c = cams_before[i] + j
            col, z, sh = painted(r, cam)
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
                    at = HEAD_W + (s_ * NCH + ch) * spec.SD_MAX
                    img[at:at + CH] = piece.astype(np.uint32)
                    img[at + CH] = (int(piece.sum()) + CK_SEED) & 0xFFFFFFFF
            zx0, zz0, zx1, zz1 = cam.zone
            recs[i][9 + 10 * j:9 + 10 * (j + 1)] = [bg, q(cam.x), q(cam.y), q(cam.z),
                                                     cam.yaw & 1023 | cam.level << 10 | getattr(cam, "prio", False) << 12,
                                                     cam.pitch & 1023, q(zx0), q(zz0), q(zx1), q(zz1)]
        if i % 20 == 0:
            print(f"  painted {i + 1}/{len(names)} rooms", flush=True)
    global STREAM_ID
    if HEAD_W:
        import zlib
        STREAM_ID = zlib.crc32(memoryview(img[HEAD_W:])) & 0x7FFFFFFF
        img[:5] = [STREAM_MAGIC, STREAM_ID, max(1, nstream), NCH, CH]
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
            if not d.lock:
                lock = 0
            elif isinstance(d.lock, str):                      # a kind's lock: one of that kind
                lock = 1 << 2 * house.KEYS.index(d.lock)
            else:                                              # a sector lock's combo (counts 0..3 a kind)
                assert all(0 <= c <= 3 for c in d.lock), d.lock
                lock = d.lock[0] | d.lock[1] << 2 | d.lock[2] << 4
            assert len(r.doors) <= 16, (r.name, len(r.doors))  # (to_door is four bits)
            dto.append(names.index(d.to) | d.to_door << 12 | lock << 16)
        for x, z_, hd in r.pawns:
            zr.append(i); zx.append(q(x)); zz.append(q(z_)); zh.append(hd & 1023)
        if r.key:
            kind = house.KEYS.index(r.key[0]) + 1 if r.key[0] in house.KEYS else 4 + int(r.key[0][3])
            key_w += [i, kind, q(r.key[1]), q(r.key[2])]
    cart.sd(ROOMS_SLOT, Table(first), "rooms")                         # (the modelled card: its first words)
    print(f"stream: {nres} angles in the CRAM, {nstream} on the card ({ROOM_FILE}, "
          f"{nstream * NCH * spec.SD_MAX * 4 / 1e6:.0f} MB); {len(blob)} CRAM words of room records")
    np_ = len(zr)
    return dict(RMAP=rmap, DTO=dto, KEY=key_w or [0] * 4, ZR=zr or [0], ZX=zx or [0], ZZ=zz or [0],
                ZH=zh or [0], ZF=[-1] * max(1, np_)), nres, nstream


# ---- THE PAUSE (his, 2026-12-20: ITEMS and MAP on two tabs; pause.py) --------------------------------------------------
NAME_WORDS = pause.NAME_W * pause.NAME_H
MAP_SHIFT = 4                                    # the map's vertices: 16 bits << 4, so +-8 units (Q16.16)
UI_SHIFT = 2                                     # the items' and the cursor's: +-2 units


def mesh_cram(cart, V, F, shift, tag):
    """a mesh's vertex stream, and its faces' and colours' -> (VSRC, FSRC, CSRC)"""
    s = ONE >> shift
    vs = cart.cram(Table(halves16([int(round(c * s)) for v in V for c in v])), f"{tag}_v")
    fs = cart.cram(Table([a | b << 10 | c << 20 for (a, b, c), _ in F] or [0]), f"{tag}_f")
    cs = cart.cram(Table(halves16([col for _, col in F] or [0])), f"{tag}_c")
    return int(vs), int(fs), int(cs)


def pause_pieces(cart, rooms, names, kdesc, kcs):
    """the pause's pictures, meshes and tables -> (DMEM symbols, defines)"""
    fold = all(nm[0] == "f" and nm[2] == "-" for nm in names) or any(rooms[nm].cells for nm in names)
    # the items: a descriptor each (the handgun, then the keys red, green, yellow), and the cursor
    gv, gf = pause.gun_mesh()
    g_ = mesh_cram(cart, gv, gf, UI_SHIFT, "gun")
    idesc = [len(gv) | len(gf) << 16, g_[0], g_[1], g_[2], UI_SHIFT]
    for k in range(3):
        idesc += [kdesc[0], kdesc[1], kdesc[2], kcs[k], 0]
    ww, hh = pause.SLOT_W / 64 * (pause.UI_Z / 4), pause.SLOT_H / 64 * (pause.UI_Z / 4)
    cv, cf = pause.frame_mesh(ww, hh, 0.035)
    c_ = mesh_cram(cart, cv, cf, UI_SHIFT, "cursor")
    cdesc = [len(cv) | len(cf) << 16, c_[0], c_[1], c_[2], UI_SHIFT]
    sx, sy = [], []
    for k in range(8):
        x0, y0, x1, y1 = pause.slot_box(k)
        wx, wy, _ = pause.to_world((x0 + x1) / 2, (y0 + y1) / 2)
        sx.append(q(wx)); sy.append(q(wy))
    ex0, ey0, ex1, ey1 = pause.EX
    exx, exy, _ = pause.to_world((ex0 + ex1) / 2, (ey0 + ey1) / 2, 1.6)
    exxn, exyn, _ = pause.to_world((ex0 + ex1) / 2, (ey0 + ey1) / 2, 1.15)      # examined: closer, still in its window
    # the two screens' pictures
    ic, iz = pause.backdrop_items()
    mcam = pause.map_camera()
    mc, mz = pause.backdrop_map(mcam)
    pbg = [int(cart.cram(Plate(c.reshape(-1).tolist(), z.reshape(-1).tolist()), n_))
           for (c, z), n_ in (((ic, iz), "pause_items"), ((mc, mz), "pause_map"))]
    for col, nm in ((ic, "pause_items"), (mc, "pause_map")):
        paint.preview(col, paint.OUT / f"{nm}.png")
    # the names: plates in the far memory's last words, put there in the first frames (uiw: their CRAM copy)
    words = [w for p in pause.name_plates() for w in p]
    uiw = int(cart.cram(Table(words), "item_names"))
    far_ui = NSLOT * FAR_STRIDE
    assert far_ui + len(words) <= spec.FAR_WORDS
    # the map: a row of a floor, sixteen ways
    mapv, mapnv, mapf, mapc, mapn = [0] * 16, [0] * 16, [0] * 256, [0] * 256, [0] * 256
    roommap, rpx, rpy, rpz = [0] * len(names), [0] * len(names), [0] * len(names), [0] * len(names)
    if fold:
        import house as H_
        h = {"rooms": rooms}
        rows, where = pause.map_rows(h)
        for i, (V, masks) in enumerate(rows):
            vs = cart.cram(Table(halves16([int(round(c * (ONE >> MAP_SHIFT))) for v in V for c in v])), f"map{i}_v")
            mapv[i], mapnv[i] = int(vs), len(V)
            for m, F in enumerate(masks):
                if F:
                    fs = cart.cram(Table([a | b << 10 | c << 20 for (a, b, c), _ in F]), f"map{i}_{m}_f")
                    cs = cart.cram(Table(halves16([col for _, col in F])), f"map{i}_{m}_c")
                    mapf[i * 16 + m], mapc[i * 16 + m], mapn[i * 16 + m] = int(fs), int(cs), len(F)
        for k, nm in enumerate(names):                                 # a room's cells, a byte each (a tall
            cl = where[nm]                                             # room's, by level): 128 | x << 4 | f*4+z
            for i, (f, z, x) in enumerate(cl[:4]):
                roommap[k] |= (128 | x << 4 | (f * 4 + z)) << 8 * i
            if cl:
                f, z, x = cl[0]
                rpx[k] = q((x - 1.5) * pause.CELL)
                rpy[k] = q(f * pause.LAYER + pause.SLAB + 0.25)
                rpz[k] = q((z - 1.5) * pause.CELL)
    syms = {"IDESC": cart.data(Table(idesc), "item_desc"), "CDESC": cart.data(Table(cdesc), "cursor_desc"),
            "MDESC": cart.data(Table([0] * 80), "map_desc"), "SX": cart.data(Table(sx), "slot_x"),
            "SY": cart.data(Table(sy), "slot_y"), "KB": cart.data(Table([1 << k for k in range(8)]), "kbits"),
            "KCSK": cart.data(Table([0, kcs[0], kcs[1], kcs[2], kcs[3], kcs[3], kcs[3], kcs[3]]), "kind_colour"),
            "MAPV": cart.data(Table(mapv), "map_v"), "MAPNV": cart.data(Table(mapnv), "map_nv"),
            "MAPF": cart.data(Table(mapf), "map_f"), "MAPC": cart.data(Table(mapc), "map_c"),
            "MAPN": cart.data(Table(mapn), "map_n"), "ROOMMAP": cart.data(Table(roommap), "room_map"),
            "RPX": cart.data(Table(rpx), "room_px"), "RPY": cart.data(Table(rpy), "room_py"),
            "RPZ": cart.data(Table(rpz), "room_pz")}
    dim = (9 << 10 | 9 << 5 | 11) << spec.OBJ_OTINT_SHIFT
    defs = dict(HAS_MAP=1 if fold else 0, PBG_ITEMS=pbg[0], PBG_MAP=pbg[1], UIZ=q(pause.UI_Z), EXX=q(exx),
                EXY=q(exy), EXZ=q(1.6), EXZN=q(1.15), EXXN=q(exxn), EXYN=q(exyn), FAR_UI=far_ui, NAME_WORDS=NAME_WORDS, UIW=uiw,
                UP_N=len(words), UP_CH=-(-len(words) // 1024),
                NAME_AT=(pause.DESC[1] + 10) << 16 | (pause.DESC[0] + 10), NAME_WH=pause.NAME_H << 16 | pause.NAME_W,
                MCAM_X=q(mcam.x), MCAM_Y=q(mcam.y), MCAM_Z=q(mcam.z), MCAM_YAW=mcam.yaw & 1023,
                MCAM_PITCH=mcam.pitch & 1023, MAP_SHIFT=MAP_SHIFT, MAP_DIM=spec.OBJ_OTINT | dim,
                PAD_L=spec.PAD_L, DMA2_SRC=spec.DMA2_SRC, DMA2_DST=spec.DMA2_DST, DMA2_LEN=spec.DMA2_LEN,
                DMA2_GO=spec.DMA2_GO)
    return syms, defs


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
        elif variant == "sectors":                               # his sectors as wings (citysectors), flat
            ROOM_FILE = paint.OUT / "horror-sectors-rooms.bin"
            h = house.generate_sectors()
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
    psyms, pdef = pause_pieces(cart, rooms, names, kdesc, kcs)
    ddesc = []                                               # the cars' counters: B, 1, 2, 3
    for fl in range(4):
        gv, gf = V.glyph(V.LABEL[fl], pause.c5((255, 170, 40)), pause.c5((14, 12, 10)))
        g_ = mesh_cram(cart, gv, gf, UI_SHIFT, f"floor{fl}")
        ddesc += [len(gv) | len(gf) << 16, g_[0], g_[1], g_[2], UI_SHIFT]
    psyms["DDESC"] = cart.data(Table(ddesc), "floor_digits")
    psyms["HOLE_TO"] = cart.data(Table([names.index(rooms[nm].holes[0].to) if rooms[nm].holes else -1 for nm in names]),
                                 "hole_to")
    assert max(len(r.doors) for r in rooms.values()) < 15                  # (15: a fall, not a door)
    T, nres, nstream = tables(cart, rooms, names, start, FILM_WORDS if FILM else 0)
    desc = desc * (1 + PAWN_SLOTS)                   # his two halves, then a pair a pawn drawn in his room
    syms = {"SIN": cart.data(Table(spec.SIN_Q14), "sin"),
            **{k: cart.data(Table(v), k.lower()) for k, v in T.items()},
            "KDESC": cart.data(Table(kdesc), "key_desc"),
            "CLIP": cart.data(Table(clip_tab), "clips"),
            "DESC": cart.data(Table(desc), "fighter_desc"), **tsyms, **psyms}
    (v0, vs0, c0, cs0), (v1, vs1, c1, cs1) = bases
    defines = dict(
        NROOM=len(names), NKEY=nkey, KCS0=kcs[0], KCS1=kcs[1], KCS2=kcs[2], HYST=q(0.3),
        WALK_MASK=(1 << spec.OBJ_OTINT_SHIFT) - 1, FLIGHT=V.FLIGHT, IDX_SH=V.IDX_SH, STEP_MAX=q(V.STEP_MAX),
        CLIMB=q(0.025), RIDE_F=64, FALL_DOOR=15, FALL_T=16, FALLV=q(0.07), LAYER_Q=q(pause.LAYER),
        CTR_X=q(V.COUNTER[0]), CTR_Y=q(V.COUNTER[1]), CTR_Z=q(V.COUNTER[2]),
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
        ROOMS_SLOT=ROOMS_SLOT, RB_N=RB_N, HEAD_W=HEAD_W, STREAM_MAGIC=STREAM_MAGIC, STREAM_ID=STREAM_ID,
        SD_SLOT=spec.SD_SLOT, SD_OFF=spec.SD_OFF, SD_DST=spec.SD_DST, SD_LEN=spec.SD_LEN, SD_GO=spec.SD_GO,
        SD_ASK=spec.SD_READ | 1 << spec.SD_WAIT_SHIFT, SD_MAX=spec.SD_MAX, CARD_AWAKE=60,
        FAR_ADDR=spec.FAR_ADDR, FAR_DMEM=spec.FAR_DMEM, FAR_LEN=spec.FAR_LEN, FAR_GO=spec.FAR_GO,
        FAR_STORE=spec.FAR_STORE, PLATE_BASE=spec.PLATE_BASE, GLASS_WH=spec.H << 16 | spec.W,
        DMA_SRC=spec.DMA_SRC, DMA_DST=spec.DMA_DST, DMA_LEN=spec.DMA_LEN, DMA_GO=spec.DMA_GO, **tdef, **pdef)
    p = cart.program()
    src = (HERE / "horror.c").read_text()
    import re                                    # a switch that is off is the cart it was, word for word: its code is
    for tag, on in (("HEAD", STREAM_HEAD), ("SHAFT", house.SHAFT)):     # not there (/*TAG{*/ ... /*}TAG*/)
        if not on:
            src = re.sub(r"/\*%s\{\*/.*?/\*\}%s\*/" % (tag, tag), "", src, flags=re.S)
    mod = zcc.Module(src, prefix="hr", defines=defines,
                     externs={k: int(v) for k, v in syms.items()}, alloc=cart.var)
    mod.call(p, "frame")
    p.emit("halt")
    mod.emit(p)
    out = cart.write(HERE / {"fold": "horror-fold.zol", "sectors": "horror-sectors.zol"}.get(variant, "horror.zol"))
    print(cart.report())
    print(f"wrote {out}")
    if FILM:                                     # prove the short film takes it, now rather than at the plug
        from zeta import deploy
        work = paint.OUT / "film"
        work.mkdir(parents=True, exist_ok=True)
        print(f"behind the short film: {deploy.with_film(Path(out), work, short=True)}")


if __name__ == "__main__":
    main()
