"""a mock, in COPIES of the law's fill (nothing in zeta/ is changed): THE CROWN AT ANCHORS. Today every textured
pixel recovers its own u, v by a divide (five beats and the commit). Here a row's first covered pixel and every
SEG-th pixel after it are recovered exactly as today, and the pixels between step straight from one anchor to
the next: u = uA + ((uB - uA) * k >> log2 SEG), an anchor past the face's edge kept unclamped (16 bits). The level is the span's (OBJ_LODSPAN's rule), as it is today.
What it reports: how far the picture moves from today's, and what the frame would cost by the beats counted
(today: 6 a covered pixel + 5 a row; anchored: 1 a covered pixel + 15 a row -- two ladders and the level before
the row's first pixel, every later anchor recovered while its sixteen pixels are being written).
python3 texspan.py SCRATCH"""
import sys, types; sys.path.insert(0, ".")
import numpy as np
from PIL import Image
from zeta import gpu, spec, cabinet
S = sys.argv[1]
SRC = open(gpu.__file__).read()
TALLY = {"cov": 0, "rows": 0}
def variant(seg):
    s = SRC
    a = "        pl = []\n        for ch in range(3):\n"; assert s.count(a) == 1
    s = s.replace(a, "        lodspan = True\n        NW = hi_x - lo_x + 1\n"
                     "        xsE = ((np.arange(lo_x, hi_x + 1 + SEG, dtype=np.int64) << spec.SUB) + spec.HALF)[None, :]\n"
                     "        TALLY['cov'] += int(ecov.sum()); TALLY['rows'] += int(ecov.any(axis=1).sum())\n" + a)
    b = "+ (xs - x0) * dcdx + (ys - y0) * dcdy)"; assert s.count(b) == 2
    i = s.index(b); s = s[:i] + "+ (xsE - x0) * dcdx + (ys - y0) * dcdy)" + s[i + len(b):]
    k_ = "+ (np.int64(1) << (e + 6))) >> (e + 7), 0, 8191)"; assert s.count(k_) == 1
    s = s.replace(k_, "+ (np.int64(1) << (e + 6))) >> (e + 7), -(1 << 15), (1 << 15) - 1)")   # (an anchor may lie past the face: kept unclamped)
    c = "                for ch in range(2)]\n"; assert s.count(c) == 1
    s = s.replace(c, c + "        ucfpX = ucfp\n        ucfp = [np.clip(q[:, :NW], 0, 8191) for q in ucfpX]\n        wc = wc[:, :NW]\n"
                         "        first = np.where(ecov.any(axis=1), np.argmax(ecov, axis=1), 0)[:, None]\n"
                         "        rel = np.maximum(np.arange(NW)[None, :] - first, 0)\n"
                         "        rws = np.arange(ecov.shape[0])[:, None]\n"
                         "        if SEG > 1:\n"
                         "            a0 = first + (rel // SEG) * SEG; kk = rel % SEG\n"
                         "            ucfpA = [np.clip(q[rws, a0] + (((q[rws, a0 + SEG] - q[rws, a0]) * kk) >> SEGB), 0, 8191) for q in ucfpX]\n"
                         "        else:\n"
                         "            ucfpA = ucfp\n")
    e = "        u5, v5 = ucfp[0] >> spec.CFP, ucfp[1] >> spec.CFP\n"; assert s.count(e) == 1
    s = s.replace(e, "        u5, v5 = ucfpA[0] >> spec.CFP, ucfpA[1] >> spec.CFP\n")
    mod = types.ModuleType(f"zeta.gpu_seg{seg}"); mod.__package__ = "zeta"; mod.__file__ = gpu.__file__
    mod.SEG = seg; mod.SEGB = seg.bit_length() - 1; mod.TALLY = TALLY
    exec(compile(s, mod.__name__, "exec"), mod.__dict__)
    return mod
G = {1: variant(1), 16: variant(16), 8: variant(8), 32: variant(32)}
big = lambda x: np.asarray(Image.fromarray(x).resize((spec.W * 2, spec.H * 2), Image.NEAREST))
def texpx(d):
    n = min(d[spec.OL_BASE], spec.OL_MAX)
    return sum(d[spec.VIS_BASE + i] for i in range(n) if d[spec.OL_BASE + 1 + i * 6 + 5] & spec.OBJ_TEX)
def study(name, states, tex, cram, shot):
    tot = {k: 0 for k in G}; px = 0; cov = rows = 0; worst = {k: 0 for k in G}
    for j, d0 in enumerate(states):
        TALLY["cov"] = TALLY["rows"] = 0
        d = list(d0); ref = G[1].render(d, cram, tex); px += texpx(d); cov += TALLY["cov"]; rows += TALLY["rows"]
        for k in (8, 16, 32):
            p = G[k].render(list(d0), cram, tex); n = int((p != ref).any(axis=2).sum()); tot[k] += n; worst[k] = max(worst[k], n)
            if j == shot and k == 16:
                Image.fromarray(np.concatenate([big(ref), np.zeros((spec.H * 2, 8, 3), np.uint8), big(p)], 1)).save(f"{S}/tex/{name}.png")
    today, anch = 6 * cov + 5 * rows, cov + 15 * rows
    print(f"{name:26s} textured pixels shown {px:9,}; moved by anchors at 8: {100 * tot[8] / max(px, 1):5.2f}%  16: {100 * tot[16] / max(px, 1):5.2f}%  32: {100 * tot[32] / max(px, 1):5.2f}%"
          f"   | beats a frame: today {today // len(states):9,} ({100 * today / len(states) / 864000:5.1f}%)  anchored {anch // len(states):8,} ({100 * anch / len(states) / 864000:5.1f}%)  = x{today / max(anch, 1):.1f}")
# the textured carts, as they run
for z in ("carts/witness/tex.zol", "carts/witness/lodspan.zol", "carts/witness/pages.zol", "carts/witness/pagemax.zol", "carts/examples/microtex.zol"):
    m = cabinet.VirtualMachine(cabinet.load_cart(z)); states = []
    for f in range(240):
        m.frame(0)
        if f % 12 == 11: states.append(list(m.vm.dmem))
    study(z.split("/")[-1][:-4], states, m._tex, m._cram, 9)
# the hard cases: one page across a floor running from the lens, and across a wall seen along its length
m = cabinet.VirtualMachine(cabinet.load_cart("carts/witness/cube.zol")); d = m.vm.dmem
for _ in range(3): m.frame(0)
for a in (spec.CAM_X, spec.CAM_Y, spec.CAM_Z, spec.CAM_YAW, spec.CAM_PITCH, spec.CAM_ROLL, spec.BG_SRC, spec.TEX_SRC, spec.FOG_SHIFT, spec.LOD_FLAT, spec.GRADE_SRC): d[a] = 0
d[spec.DL_BASE] = 0
def lvl(w): return [((x * 8 // w + y * 8 // w) % 2 * 0x4210 + ((x * 2 // w) * 0x1C00) + ((y * 2 // w) * 0x00E0) + 0x0C63) & 0x7FFF for y in range(w) for x in range(w)]
tx = lvl(32) + lvl(16) + lvl(8) + lvl(4); tex = m._tex.copy(); tex[:len(tx)] = tx
def quad(c):
    w = [4, 2]
    for v in c: w += [int(round(q * 65536)) & 0xFFFFFFFF for q in v]
    return w + [0, 31, 31 | 31 << 8, 31 << 8] + [0 | 1 << 10 | 2 << 20, 0, 0 | 2 << 10 | 3 << 20, 0]
for name, c in (("floor_running_away", [(-3, -1, 2), (3, -1, 2), (3, -1, 16), (-3, -1, 16)]),
                ("wall_along_its_length", [(-1.5, -2, 1.2), (-1.5, -2, 14), (-1.5, 2, 14), (-1.5, 2, 1.2)]),
                ("square_face_on", [(-2, -2, 4), (2, -2, 4), (2, 2, 4), (-2, 2, 4)])):
    dd = list(d); w = quad(c); dd[4000:4000 + len(w)] = w; dd[spec.OL_BASE] = 1
    dd[spec.OL_BASE + 1:spec.OL_BASE + 7] = [4000, 0, 0, 0, 0, spec.OBJ_TEX]
    study(name, [dd], tex, m._cram, 0)
