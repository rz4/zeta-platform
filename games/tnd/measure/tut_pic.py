import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, spec, measure
T = "build/tapes/20261210-165628"
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(sys.argv[1]); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)
S = {n: a for n, (a, w) in measure.names(sys.argv[1]).items()}
m = cabinet.VirtualMachine(cart); gpu.SENSE_ONLY = True; d = m.vm.dmem
def pic():
    gpu.SENSE_ONLY = False; m.frame(0, 0, 0, 0)
    im = np.array(gpu.compose(np.array(gpu.render(d, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)), d)).astype(np.uint8)
    gpu.SENSE_ONLY = True; return im
def tap(b, n=4, wait=12):
    for _ in range(n): m.frame(b, 0, 0, 0)
    for _ in range(wait): m.frame(0, 0, 0, 0)
D_, A_, B_ = spec.PAD_DOWN, spec.PAD_A, spec.PAD_B
for _ in range(1100): m.frame(0, 0, 0, 0)
tap(D_); tap(D_); tap(A_, 4, 150)
ims = []; mv = []
for t in range(110):
    m.frame(0, 0, 0, 0); mv.append(d[S["f_mv"]])
    if t in (30, 50): ims.append(pic())
print("jab string moves", sorted(set(mv)), "tutorial", d[S["setup_open"]], "row", d[S["setup_row"]])
tap(D_, 4, 30); mv = []
for t in range(100):
    m.frame(0, 0, 0, 0); mv.append(d[S["f_mv"]])
    if t == 50: ims.append(pic())
print("terminator moves", sorted(set(mv)), "row", d[S["setup_row"]])
tap(D_, 4, 30); mv = []
for t in range(100):
    m.frame(0, 0, 0, 0); mv.append(d[S["f_mv"]])
    if t == 40: ims.append(pic())
print("gun moves", sorted(set(mv)), "row", d[S["setup_row"]], "shots", d[S["gun_shots"]])
tap(B_, 4, 80); ims.append(pic()); print("after B: tutorial", d[S["setup_open"]], "film", d[S["film_state"]])
for _ in range(60): m.frame(0, 0, 0, 0)
ims.append(pic())
row = np.concatenate([np.concatenate(ims[:3], 1), np.concatenate(ims[3:6], 1)], 0)
Image.fromarray(row).resize((row.shape[1] * 3 // 2, row.shape[0] * 3 // 2), Image.NEAREST).save(sys.argv[2])
