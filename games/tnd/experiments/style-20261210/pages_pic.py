import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, spec, measure
T = "build/tapes/20261210-125229"
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(sys.argv[1]); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)
S = {n: a for n, (a, w) in measure.names(sys.argv[1]).items()}
m = cabinet.VirtualMachine(cart); gpu.SENSE_ONLY = True
def pic():
    gpu.SENSE_ONLY = False; m.frame(0, 0, 0, 0)
    im = np.array(gpu.render(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)).astype(np.uint8)
    gpu.SENSE_ONLY = True; return im
def run(n, pad=0):
    for _ in range(n): m.frame(pad, 0, 0, 0)
ims = []
run(900); run(4, spec.PAD_A); run(300)
m.vm.dmem[S["palace_floor"]] = 41
run(4, spec.PAD_START); run(40); ims.append(pic())            # the pause
run(4, spec.PAD_DOWN); run(12); ims.append(pic())             # RETRY chosen
run(4, spec.PAD_UP); run(12); run(4, spec.PAD_A); run(60); ims.append(pic())   # resumed: the fight again
for f in range(400):                                          # let them kill him
    m.vm.dmem[S["p_hp"]] = min(m.vm.dmem[S["p_hp"]], 1); m.frame(0, 0, 0, 0)
    if m.vm.dmem[S["f_dead"]] > 60: break
print("dead", m.vm.dmem[S["f_dead"]], "at", f)
ims.append(pic()); run(60); ims.append(pic())
run(4, spec.PAD_A); run(120); ims.append(pic())               # again
row = np.concatenate([np.concatenate(ims[:3], 1), np.concatenate(ims[3:], 1)], 0)
Image.fromarray(row).resize((row.shape[1] * 2, row.shape[0] * 2), Image.NEAREST).save(sys.argv[2])
