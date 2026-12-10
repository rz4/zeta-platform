import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, spec, measure
T = "build/tapes/20261210-142514"
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(sys.argv[1]); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)
S = {n: a for n, (a, w) in measure.names(sys.argv[1]).items()}
m = cabinet.VirtualMachine(cart); gpu.SENSE_ONLY = True
def run(n, pad=0):
    for _ in range(n): m.frame(pad, 0, 0, 0)
run(900); run(4, spec.PAD_A); run(300)
d = m.vm.dmem
for f in range(600):
    d[S["p_hp"]] = min(d[S["p_hp"]], 1); m.frame(0, 0, 0, 0)
    if d[S["f_dead"]] > 0: break
want = [2, 15, 30, 44, 52, 60, 68, 76, 90, 120, 146, 156]; ims = []
for t in range(200):
    dd = d[S["f_dead"]]
    if want and dd >= want[0]:
        want.pop(0); gpu.SENSE_ONLY = False; m.frame(0, 0, 0, 0)
        ims.append(np.array(gpu.render(d, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)).astype(np.uint8))
        gpu.SENSE_ONLY = True
        print(dd, "pose", d[S["pose"]] if "pose" in S else "", "rl", d[S["roomlight_g"]], d[S["roomlight_b"]], "cam y", round(d[spec.CAM_Y] / 65536, 2), "pitch", d[spec.CAM_PITCH])
    else:
        m.frame(0, 0, 0, 0)
    if not want: break
run(20); run(4, spec.PAD_A); run(90); gpu.SENSE_ONLY = False; m.frame(0, 0, 0, 0)
ims.append(np.array(gpu.render(d, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)).astype(np.uint8)); print("after A: dead", d[S["f_dead"]], "rl", d[S["roomlight_g"]])
ims = ims[:12]
row = np.concatenate([np.concatenate(ims[i:i + 4], 1) for i in (0, 4, 8)], 0)
Image.fromarray(row).resize((row.shape[1] * 3 // 2, row.shape[0] * 3 // 2), Image.NEAREST).save(sys.argv[2])
