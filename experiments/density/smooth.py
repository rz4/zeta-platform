"""a mock, in COPIES of the law's fill (nothing in zeta/ is changed): the town's light carried corner to corner
(as P22 first had it) instead of one level a face (P24) -- at today's colour precision (CFP 8), and at a finer
one (CFP 16), with and without an ordered pattern over the bits the commit throws away.
The corner levels are RECOVERED from the cart's one-level faces (the mean of the levels meeting at a place; what
burns keeps its own), so this is the look, not the town's own bake.
python3 smooth.py SCRATCH F..   (wants SCRATCH/light/dmem_F.npy from states.py)"""
import sys, types; sys.path.insert(0, ".")
import numpy as np
from PIL import Image
from zeta import gpu, spec, cabinet
S = sys.argv[1]; FR = [int(x) for x in sys.argv[2:]]
SRC = open(gpu.__file__).read()
def variant(cfp, dither):
    s = SRC
    parts = s.split("cl = spec.ZGRAD_MAX"); assert len(parts) == 4
    s = "cl = spec.ZGRAD_MAX".join(parts[:3]) + "cl = spec.ZGRAD_MAX << (CFPM - 8)" + parts[3]     # (the colour's own clamp, scaled)
    old = ("            c5 = np.minimum(np.maximum(cfp >> spec.CFP, 0), 31)\n"
           "            if tint is not None:      # OBJ_OTINT: a lit ACTOR, not a\n"
           "                c5 = ((tint[ch] + 1) * c5) >> 5    # lit surface\n"
           "            _put(ch, _fogged(c5, ch))\n")
    assert s.count(old) == 1
    if dither:
        new = ("            c9 = np.minimum(np.maximum((cfp - (1 << (CFPM - 1))) >> (CFPM - 4), 0), 31 * 16)\n"
               "            if tint is not None:\n"
               "                c9 = ((tint[ch] + 1) * c9) >> 5\n"
               "            B = BAYER[yy[:, None] & 3, xx[None, :] & 3]\n"
               "            if fog is None:\n"
               "                o = (c9 + B) >> 4\n"
               "            else:\n"
               "                f5, near, sh = fog\n"
               "                t = np.minimum(np.maximum((zpx - near) >> sh, 0), 16)\n"
               "                o = (c9 * (16 - t) + f5[ch] * 16 * t + B * 16 + 8) >> 8\n"
               "            _put(ch, np.minimum(31, o))\n")
        s = s.replace(old, new)
    s = s.replace("spec.CFP", "CFPM")
    mod = types.ModuleType(f"zeta.gpu_mock_{cfp}_{dither}"); mod.__package__ = "zeta"; mod.__file__ = gpu.__file__
    mod.CFPM = cfp
    mod.BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.int64)
    exec(compile(s, mod.__name__, "exec"), mod.__dict__)
    return mod
def corners(d):
    """the lit meshes listed, their levels spread corner to corner -> a copy of DMEM"""
    d = list(d); seen = set()
    for i in range(min(d[spec.OL_BASE], spec.OL_MAX)):
        b = spec.OL_BASE + 1 + i * spec.OL_STRIDE; mb, fl = d[b], d[b + 5]
        if not fl & spec.OBJ_LIT or fl & spec.OBJ_CART or mb in seen: continue
        seen.add(mb); nv = d[mb]; at = {}
        for v in range(nv):
            q = (d[mb + 2 + nv * 3 + v] >> 8) & 255
            if q < 127: at.setdefault(tuple(d[mb + 2 + v * 3: mb + 5 + v * 3]), []).append(q)
        for v in range(nv):
            q = (d[mb + 2 + nv * 3 + v] >> 8) & 255
            if q < 127:
                qs = at[tuple(d[mb + 2 + v * 3: mb + 5 + v * 3])]
                d[mb + 2 + nv * 3 + v] = int(round(sum(qs) / len(qs))) << 8
    return d
cart = cabinet.load_cart("build/tapes/20261126-024254.palace.zol")
m = cabinet.VirtualMachine(cart)
def panel(g, d):
    d = list(d); fb = g.render(d, m._cram, m._tex)
    return np.asarray(gpu.grade(gpu.compose(fb, d), d), np.uint8)
V = [("a_today", gpu, False), ("b_corners_cfp8", variant(8, False), True), ("c_corners_cfp16", variant(16, False), True),
     ("d_corners_cfp16_pattern", variant(16, True), True), ("e_faces_pattern", variant(8, True), False)]
big = lambda x: np.asarray(Image.fromarray(x).resize((spec.W * 3, spec.H * 3), Image.NEAREST))
for f in FR:
    d0 = [int(x) for x in np.load(f"{S}/light/dmem_{f}.npy")]
    ref = None
    for nm, g, sm in V:
        p = panel(g, corners(d0) if sm else d0)
        if ref is None: ref = p
        print(f, nm, "differs from today in", int((p != ref).any(axis=2).sum()), "pixels")
        Image.fromarray(big(p)).save(f"{S}/light/smooth_{f}_{nm}.png")
