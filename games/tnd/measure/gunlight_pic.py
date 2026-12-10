"""the room's light at a gunshot (tank, B held and let go). python3 gunlight_pic.py CART OUT.png"""
import sys, numpy as np
from PIL import Image
sys.path.insert(0, 'games/tnd/measure')
import k4_lab as K
from zeta import gpu, spec
cart, out = sys.argv[1], sys.argv[2]
B = K.B
lab = K.Lab(cart); lab.load(lab.start("lined")); g = lab.g; S = g.syms
ims = []; t0 = None; seq = [0] * 20 + [B] * 12 + [0] * 60
for f, q in enumerate(seq):
    g.d[S["p_hp"]] = 140
    g.step(q); d = g.m.vm.dmem
    lg = d[S["roomlight_g"]] if "roomlight_g" in S else -1
    if t0 is None and lg == 31: t0 = f
    if f == 18 or (t0 is not None and (f - t0) in (0, 3, 6, 9, 14)):
        m = g.m; gpu.SENSE_ONLY = False
        ims.append(np.array(gpu.render(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)).astype(np.uint8))
        gpu.SENSE_ONLY = True
        print(f, "g", lg, "fog %06x" % d[spec.FOG_RGB])
    if len(ims) == 6: break
print("shot at", t0, "frames", len(ims))
n = len(ims); ims += [ims[-1]] * (6 - n)
row = np.concatenate([np.concatenate(ims[:3], 1), np.concatenate(ims[3:], 1)], 0)
Image.fromarray(row).resize((row.shape[1] * 2, row.shape[0] * 2), Image.NEAREST).save(out)
