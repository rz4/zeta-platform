"""the room's light at SSS: the rupture's frames. python3 roomlight_pic.py CART OUT.png"""
import sys, numpy as np
from PIL import Image
sys.path.insert(0, 'games/tnd/measure')
import k4_lab as K
from zeta import gpu
cart, out = sys.argv[1], sys.argv[2]
L, X = K.L, K.X
K.SCEN["gore"] = dict(K.SCEN["reel"]); K.SCEN["gore"]["bodies"] = [(2, 0.0, -0.4, 1)]
lab = K.Lab(cart); lab.load(lab.start("gore")); g = lab.g; S = g.syms
ims = []; t0 = None; want = {"abs": [22], "off": [0, 3, 8, 16, 90]}
for f in range(400):
    d = g.m.vm.dmem; d[S["s_rank"]] = 6; d[S["p_hp"]] = 140
    g.step(L | X if f < 3 else L); d = g.m.vm.dmem
    live = sum(1 for i in range(8) if d[S["chunks"] + i * 8 + 7] in (1, 2))
    if t0 is None and live: t0 = f
    if f in want["abs"] or (t0 is not None and (f - t0) in want["off"]):
        m = g.m; gpu.SENSE_ONLY = False
        ims.append(np.array(gpu.render(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)).astype(np.uint8))
        gpu.SENSE_ONLY = True
        print(f, "g", d[S["roomlight_g"]] if "roomlight_g" in S else "-", "t", d[S["roomlight_t"]] if "roomlight_t" in S else "-")
    if len(ims) == 6: break
row = np.concatenate([np.concatenate(ims[:3], 1), np.concatenate(ims[3:], 1)], 0)
Image.fromarray(row).resize((row.shape[1] * 2, row.shape[0] * 2), Image.NEAREST).save(out)
