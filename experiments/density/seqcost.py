"""what the sequencer charges: a vertex, a face it culls, a face off the glass, a face it sets up -- one DMEM mesh
of 256 corners and 450 faces placed five ways, each against the same frame with nothing listed (the silicon's
meter; whole-frame clocks, so the price includes whatever the rasteriser does with the face)."""
import sys, json, multiprocessing; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, profile, cabinet, silicon
S = sys.argv[1]; ONE = 65536
silicon.build()
cart = cabinet.load_cart("carts/witness/cube.zol")
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
for _ in range(3): m.frame(0)
m.vm.imem[0] = 0
for a in (spec.CAM_X, spec.CAM_Y, spec.CAM_Z, spec.CAM_YAW, spec.CAM_PITCH, spec.CAM_ROLL, spec.BG_SRC, spec.TEX_SRC, spec.FOG_SHIFT, spec.LOD_FLAT, spec.GRADE_SRC): d[a] = 0
d[spec.DL_BASE] = 0; d[spec.OL_BASE] = 0
M0 = 4000
def grid(size, z, x0=0.0, flip=False, faces=True):
    V = [((i / 15 - .5) * size + x0, (j / 15 - .5) * size, z) for j in range(16) for i in range(16)]
    F = []
    for j in range(15):
        for i in range(15):
            a = j * 16 + i; b = a + 1; c = a + 17; e = a + 16
            F += [(a, c, b), (a, e, c)] if flip else [(a, b, c), (a, c, e)]
    w = [len(V), len(F) if faces else 0]
    for v in V: w += [int(round(c * ONE)) & 0xFFFFFFFF for c in v]
    if faces:
        for a, b, c in F: w += [a | b << 10 | c << 20, 0xC08040]
    return w
jobs = []; saved = list(d)
def stage(nm, w, flags=spec.OBJ_CULL, copies=1):
    d[:] = saved
    if w:
        d[M0:M0 + len(w)] = w; d[spec.OL_BASE] = copies
        for k in range(copies): d[spec.OL_BASE + 1 + 6 * k:spec.OL_BASE + 7 + 6 * k] = [M0, 0, 0, 0, 0, flags]
    dd = list(d); gpu.render(dd, m._cram, m._tex)
    jobs.append((nm, m.pack())); return dd[spec.VIS_BASE]
vis = {}
stage("nothing listed", None)
vis["256 corners, no face"] = stage("256 corners, no face", grid(4, 4.0, faces=False))
for flip in (False, True):
    vis[f"450 faces on the glass, winding {int(flip)}"] = stage(f"450 faces on the glass, winding {int(flip)}", grid(4, 4.0, flip=flip))
    vis[f"450 faces, a speck far off, winding {int(flip)}"] = stage(f"450 faces, a speck far off, winding {int(flip)}", grid(0.2, 30.0, flip=flip))
vis["450 faces off the glass to one side"] = stage("450 faces off the glass to one side", grid(4, 4.0, x0=9.0), flags=0)
vis["450 faces behind the lens"] = stage("450 faces behind the lens", grid(4, -4.0), flags=0)
vis["the 450 on the glass, eight times over (2,048 corners)"] = stage("the 450 on the glass, eight times over (2,048 corners)", grid(4, 4.0, flip=True), copies=8)
vis["...and nine times (2,304: past the cache)"] = stage("...and nine times (2,304: past the cache)", grid(4, 4.0, flip=True), copies=9)
d[:] = saved
def run(j): return j[0], profile.cost(dict(cart), [0, 0], j[1], 0)[1]
with multiprocessing.get_context("fork").Pool(4) as pool: res = dict(pool.map(run, jobs))
base = res["nothing listed"]["clk"]; out = {}
for nm, v in vis.items():
    r = res[nm]; out[nm] = dict(shown=v, clocks=r["clk"] - base, **{k: r[k] for k in ("walk", "seq", "idle", "blkd", "skp") if k in r})
    print(f"{nm:58s} shown {v:6d} px   {r['clk'] - base:8,} clocks   seq {r['seq']:8,} walk {r['walk']:8,} skp {r.get('skp', 0):6,}")
json.dump(out, open(S + "/light/seqcost.json", "w"))
