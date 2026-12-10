import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, spec, measure
T = "build/tapes/20261210-154958"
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
def tap(b, wait=14):
    for _ in range(4): m.frame(b, 0, 0, 0)
    for _ in range(wait): m.frame(0, 0, 0, 0)
for _ in range(900): m.frame(0, 0, 0, 0)
tap(spec.PAD_A); tap(spec.PAD_DOWN); tap(spec.PAD_DOWN); ims = [pic()]       # REPLAY chosen
tap(spec.PAD_A, 60); ims.append(pic()); print("replay", m.vm.dmem[S["menu_replay"]], "film", m.vm.dmem[S["film_state"]])
for _ in range(400): m.frame(0, 0, 0, 0)
ims.append(pic())
tap(spec.PAD_B, 20); ims.append(pic()); print("after B: replay", m.vm.dmem[S["menu_replay"]], "forge", m.vm.dmem[S["menu_forge"]])
Image.fromarray(np.concatenate(ims, 1)).resize((1920, 432), Image.NEAREST).save(sys.argv[2])
