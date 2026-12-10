import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, spec, measure
T = "build/tapes/20261210-154958"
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
def tap(b, wait=12):
    for _ in range(4): m.frame(b, 0, 0, 0)
    for _ in range(wait): m.frame(0, 0, 0, 0)
D_, U_, L_, R_, A_, B_ = spec.PAD_DOWN, spec.PAD_UP, spec.PAD_LEFT, spec.PAD_RIGHT, spec.PAD_A, spec.PAD_B
st = lambda: (d[S["settings"]] & 15, d[S["settings"]] >> 4 & 15, d[S["settings"]] >> 8 & 15, d[S["settings"]] >> 12 & 1, d[S["settings"]] >> 13 & 1)
for _ in range(900): m.frame(0, 0, 0, 0)
for _ in range(3): tap(D_)
ims = [pic()]
tap(A_); ims.append(pic()); print("settings page: mset", d[S["setup_open"]], st())
tap(L_); tap(L_); tap(L_); tap(D_); tap(R_); tap(R_); ims.append(pic()); print("after: ", st(), "row", d[S["setup_row"]])
tap(D_); tap(D_); tap(A_); tap(A_); tap(D_); tap(R_); ims.append(pic()); print("dev:", d[S["setup_open"]], st())
tap(B_); tap(B_); print("back: mset", d[S["setup_open"]], "sel", d[S["menu_sel"]])
for _ in range(3): tap(U_)
tap(A_); tap(A_, 200); print("run: floor", d[S["palace_floor"]], "inputs col", d[S["crucible_inputs"]] if "crucible_inputs" in S else "?", "room", d[S["roomlight_g"]])
ims.append(pic())
row = np.concatenate([np.concatenate(ims[:3], 1), np.concatenate(ims[3:] + [np.zeros_like(ims[0])], 1)], 0)
Image.fromarray(row).resize((row.shape[1] * 3 // 2, row.shape[0] * 3 // 2), Image.NEAREST).save(sys.argv[2])
