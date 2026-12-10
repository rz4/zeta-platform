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
def pic(tag):
    gpu.SENSE_ONLY = False; m.frame(0, 0, 0, 0)
    im = np.array(gpu.compose(np.array(gpu.render(d, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)), d)).astype(np.uint8)
    gpu.SENSE_ONLY = True
    co = d[spec.CO_BASE]; ents = [(d[spec.CO_BASE + 1 + 3 * k] & 1023, d[spec.CO_BASE + 1 + 3 * k] >> 10 & 1023, d[spec.CO_BASE + 2 + 3 * k] & 1023, d[spec.CO_BASE + 2 + 3 * k] >> 10 & 1023, d[spec.CO_BASE + 3 + 3 * k] >> 24) for k in range(4)]
    print(tag, "co", co, ents); return im
def tap(b, wait=12):
    for _ in range(4): m.frame(b, 0, 0, 0)
    for _ in range(wait): m.frame(0, 0, 0, 0)
D_, U_, A_, B_ = spec.PAD_DOWN, spec.PAD_UP, spec.PAD_A, spec.PAD_B
for _ in range(900): m.frame(0, 0, 0, 0)
ims = [pic("title, fresh")]
tap(A_); tap(D_); tap(D_); tap(A_, 60); ims.append(pic("replay, fresh"))
tap(B_); tap(B_); tap(D_); tap(D_); tap(D_); tap(A_); ims.append(pic("settings"))
tap(B_); ims.append(pic("title after settings"))
tap(U_); tap(U_); tap(U_); tap(A_); tap(D_); tap(D_); tap(A_, 60); ims.append(pic("replay after settings"))
tap(B_); tap(B_); tap(U_); tap(U_); tap(A_); tap(A_, 200); ims.append(pic("play"))
row = np.concatenate([np.concatenate(ims[:3], 1), np.concatenate(ims[3:], 1)], 0)
Image.fromarray(row).resize((row.shape[1] * 3 // 2, row.shape[0] * 3 // 2), Image.NEAREST).save(sys.argv[2])
