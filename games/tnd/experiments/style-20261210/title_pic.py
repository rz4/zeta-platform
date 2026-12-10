import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, spec
T = "build/tapes/20261210-114334"
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(sys.argv[1]); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)
m = cabinet.VirtualMachine(cart); gpu.SENSE_ONLY = True
def pic():
    gpu.SENSE_ONLY = False; m.frame(0, 0, 0, 0)
    im = np.array(gpu.render(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)).astype(np.uint8)
    gpu.SENSE_ONLY = True; return im
def run(n, pad=0):
    for _ in range(n): m.frame(pad, 0, 0, 0)
ims = []
run(int(sys.argv[3]) if len(sys.argv) > 3 else 700); ims.append(pic())
run(4, spec.PAD_DOWN); run(20); ims.append(pic())
run(4, spec.PAD_DOWN); run(20); ims.append(pic())            # RECORDS chosen
run(4, spec.PAD_A); run(40); ims.append(pic())               # the records' page
run(4, spec.PAD_B); run(20); run(4, spec.PAD_UP); run(10); run(4, spec.PAD_UP); run(10)
run(4, spec.PAD_A); run(260); ims.append(pic())              # the palace, begun
run(4, spec.PAD_START); run(30); ims.append(pic())           # the pause
row = np.concatenate([np.concatenate(ims[:3], 1), np.concatenate(ims[3:], 1)], 0)
Image.fromarray(row).resize((row.shape[1] * 2, row.shape[0] * 2), Image.NEAREST).save(sys.argv[2])
