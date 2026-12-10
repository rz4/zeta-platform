"""a rupture, rendered: scenario 'reel' at hp 1, rank SSS forced, a boxer jab; frames after the pieces fly.
   python3 gore_pic.py CART OUT.png"""
import sys, numpy as np
from PIL import Image
sys.path.insert(0, 'games/tnd/measure')
import k4_lab as K
from zeta import gpu
cart, out = sys.argv[1], sys.argv[2]
L, X = K.L, K.X
K.SCEN["gore"] = dict(K.SCEN["reel"]); K.SCEN["gore"]["bodies"] = [(2, 0.0, -0.4, 1)]
lab = K.Lab(cart); lab.load(lab.start("gore")); g = lab.g; S = g.syms
offs = [int(o) for o in (sys.argv[3].split(",") if len(sys.argv) > 3 else "0,4,10,25,60,150".split(","))]; ims = []; t0 = None
for f in range(400):
    d = g.m.vm.dmem; d[S["s_rank"]] = 6; d[S["p_hp"]] = 140
    g.step(L | X if f < 3 else L); d = g.m.vm.dmem
    live = sum(1 for i in range(8) if d[S["chunks"] + i * 8 + 7] in (1, 2))
    if t0 is None and live:
        t0 = f; print("rupture at", f, "severity", d[S["yard_severity"]], "pieces", live)
    if t0 is not None and (f - t0) in offs:
        m = g.m; gpu.SENSE_ONLY = False
        img = np.array(gpu.render(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words))
        gpu.SENSE_ONLY = True; ims.append(img.astype(np.uint8)); print("+", f - t0, "pieces", live)
    if len(ims) == len(offs): break
if not ims: raise SystemExit("no rupture")
top, bot = np.concatenate(ims[:3], 1), np.concatenate(ims[3:], 1)
row = np.concatenate([top, bot], 0)
Image.fromarray(row).resize((row.shape[1] * 2, row.shape[0] * 2), Image.NEAREST).save(out)
