"""what a pixel costs in each way the machine can draw it: one square (two faces), a grid of small faces and a
floor running away from the lens, drawn flat, lit, gouraud, textured -- on the silicon's meter, each against the
same frame with nothing listed. The pixels are counted by the law (VIS)."""
import sys, json, multiprocessing; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, profile, cabinet, silicon
S = sys.argv[1]
ONE = 65536
silicon.build()
cart = cabinet.load_cart("carts/witness/cube.zol")
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
for _ in range(3): m.frame(0)
m.vm.imem[0] = 0                                             # the program halts: the frame is what is listed
for a in (spec.CAM_X, spec.CAM_Y, spec.CAM_Z, spec.CAM_YAW, spec.CAM_PITCH, spec.CAM_ROLL, spec.BG_SRC, spec.TEX_SRC,
          spec.FOG_SHIFT, spec.LOD_FLAT, spec.GRADE_SRC): d[a] = 0
d[spec.DL_BASE] = 0; d[spec.OL_BASE] = 0
d[spec.LIGHT_DIR], d[spec.LIGHT_AMB], d[spec.LIGHT_DIF] = 0x000081, 8, 26        # from the lens
# a page: a checker of four colours, and its three smaller levels
def lvl(w):
    px = [((x * 8 // w + y * 8 // w) % 2 * 0x4210 + ((x * 2 // w) * 0x1C00) + ((y * 2 // w) * 0x00E0) + 0x0C63) & 0x7FFF for y in range(w) for x in range(w)]
    return px
tx = lvl(32) + lvl(16) + lvl(8) + lvl(4)
m._tex[:len(tx)] = tx
M0 = 4000
def mesh(verts, faces, vwords=None):
    """-> the words of a DMEM mesh"""
    w = [len(verts), len(faces)]
    for v in verts: w += [int(round(c * ONE)) & 0xFFFFFFFF for c in v]
    if vwords is not None: w += vwords
    for a, b, c, rgb in faces: w += [a | b << 10 | c << 20, rgb]
    return w
def grid(nx, ny, at):
    """a sheet of nx x ny quads; at(u, v) -> the place of a corner"""
    V = [at(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    uv = [(round(31 * i / nx)) | (round(31 * j / ny)) << 8 for j in range(ny + 1) for i in range(nx + 1)]
    F = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; b = a + 1; c = a + nx + 2; e = a + nx + 1
            F += [(a, b, c), (a, c, e)]
    return V, uv, F
SHAPES = {"a square 128 px (2 faces)": grid(1, 1, lambda u, v: ((u - .5) * 2, (v - .5) * 2, 4.0)),
          "a square 256 px (2 faces)": grid(1, 1, lambda u, v: ((u - .5) * 4, (v - .5) * 4, 4.0)),
          "the 256 px square as 450 faces": grid(15, 15, lambda u, v: ((u - .5) * 4, (v - .5) * 4, 4.0)),
          "a floor running away (2 faces)": grid(1, 1, lambda u, v: ((u - .5) * 6, -1.0, 2.0 + v * 14))}
COL = 0xC08040
def nrm(x, y, z): return (x & 255) << 16 | (y & 255) << 8 | (z & 255)
MODES = {  # name -> (flags, per-vertex words or None, face colour word, cells)
    "flat": (0, None, COL, {}),
    "flat, fogged": (0, None, COL, {spec.FOG_RGB: 0x682020, spec.FOG_NEAR: 64, spec.FOG_SHIFT: 6}),
    "flat, object tint": (spec.OBJ_OTINT | 20 << 27 | 20 << 22 | 20 << 17, None, COL, {}),
    "flat, blended half": (spec.OBJ_BLEND, None, COL | 8 << 24, {}),
    "lit, one level a face": (spec.OBJ_LIT, "n1", COL, {}),
    "lit, one level a face, LOD_FLAT 1": (spec.OBJ_LIT, "n1", COL, {spec.LOD_FLAT: 1}),
    "lit, a level a corner": (spec.OBJ_LIT, "nv", COL, {}),
    "gouraud": (spec.OBJ_GOURAUD, "gc", COL, {}),
    "textured": (spec.OBJ_TEX, "uv", 0, {}),
    "textured, level a span": (spec.OBJ_TEX | spec.OBJ_LODSPAN, "uv", 0, {}),
    "textured, level a span, face tint": (spec.OBJ_TEX | spec.OBJ_LODSPAN | spec.OBJ_TINT, "uv", 0xA0A0A0, {}),
}
jobs, rows = [], []
saved = list(d)
def stage(nm, edit):
    d[:] = saved; edit()
    dd = list(d); fb = gpu.render(dd, m._cram, m._tex)
    jobs.append((nm, m.pack())); return dd[spec.VIS_BASE], fb
stage("nothing listed", lambda: None)
from PIL import Image
for sn, (V, uv, F) in SHAPES.items():
    for mn, (fl, vw, col, cells) in MODES.items():
        def edit():
            n = len(V)
            words = {None: None, "uv": uv, "gc": [(40 + 200 * (i % 3 == 0)) << 16 | (40 + 200 * (i % 3 == 1)) << 8 | (40 + 200 * (i % 3 == 2)) for i in range(n)],
                     "n1": [nrm(0, 0, -100)] * n, "nv": [nrm(0, 0, -(30 + 97 * (i * 7 % 4) // 3)) for i in range(n)]}[vw]
            w = mesh(V, [(a, b, c, col) for a, b, c in F], words)
            assert M0 + len(w) < spec.DL_BASE
            d[M0:M0 + len(w)] = w
            d[spec.OL_BASE] = 1
            d[spec.OL_BASE + 1:spec.OL_BASE + 7] = [M0, 0, 0, 0, 0, fl]
            for a, v in cells.items(): d[a] = v
        px, fb = stage(sn + " | " + mn, edit)
        if mn == "flat": px_flat = px
        px = px or px_flat                                  # (a blended face owns no pixel: the flat one's count)
        rows.append((sn, mn, len(F), px))
        if mn in ("textured", "lit, a level a corner", "flat"): Image.fromarray(fb).save(f"{S}/light/fill_{len(rows):02d}.png")
        assert px > 0, (sn, mn)
d[:] = saved
def run(j): return j[0], profile.cost(dict(cart), [0, 0], j[1], 0)[1]
with multiprocessing.get_context("fork").Pool(4) as pool:
    res = dict(pool.map(run, jobs))
base = res["nothing listed"]
out = []
print("nothing listed:", base)
for sn, mn, nf, px in rows:
    r = res[sn + " | " + mn]; ex = r["clk"] - base["clk"]
    out.append(dict(shape=sn, mode=mn, faces=nf, pixels=px, clocks=ex, per_pixel=ex / px, walk=r["walk"] - base["walk"], seq=r["seq"] - base["seq"], stall=r.get("stall", 0) - base.get("stall", 0)))
    print(f"{sn:32s} {mn:36s} faces {nf:3d} px {px:6d} clocks {ex:8,} = {ex / px:5.2f} a pixel   walk {out[-1]['walk']:8,} seq {out[-1]['seq']:7,} stall {out[-1]['stall']:7,}")
json.dump(out, open(S + "/light/fillmodes.json", "w"))
