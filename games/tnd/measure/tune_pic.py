import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, spec, measure
T = "build/tapes/20261210-154958"
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(sys.argv[1]); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)
N = measure.names(sys.argv[1]); S = {n: a for n, (a, w) in N.items()}
m = cabinet.VirtualMachine(cart); gpu.SENSE_ONLY = True; d = m.vm.dmem
def pic():
    gpu.SENSE_ONLY = False; m.frame(0, 0, 0, 0)
    im = np.array(gpu.compose(np.array(gpu.render(d, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)), d)).astype(np.uint8)
    gpu.SENSE_ONLY = True; return im
def tap(b, wait=12):
    for _ in range(4): m.frame(b, 0, 0, 0)
    for _ in range(wait): m.frame(0, 0, 0, 0)
D_, U_, L_, R_, A_, B_, ST = spec.PAD_DOWN, spec.PAD_UP, spec.PAD_LEFT, spec.PAD_RIGHT, spec.PAD_A, spec.PAD_B, spec.PAD_START
knob = lambda i: d[S["knobs"] + i]
for _ in range(900): m.frame(0, 0, 0, 0)
for _ in range(3): tap(D_)
tap(A_); tap(D_); tap(D_); tap(D_); tap(A_); tap(D_); tap(D_); tap(A_)       # settings > dev > TUNER on
ims = [pic()]; print("settings word", hex(d[S["settings"]]))
tap(B_); tap(B_); tap(U_); tap(U_); tap(U_); tap(A_); tap(A_, 200)          # forge > enter
tap(ST, 30); tap(D_); tap(D_); tap(D_); ims.append(pic()); print("pause cur", d[S["p_cur"]] if "p_cur" in S else "?")
stun = 4                                                                        # (KNOBS index of stun: who weight knock lift stun)
before = knob(stun)
tap(A_); tap(D_); tap(D_); ims.append(pic())
tap(R_); tap(R_); ims.append(pic()); print("stun", before, "->", knob(stun), "notch", d[S["knob_n"] + stun], "knob_on", d[S["knob_on"]])
tap(B_); ims.append(pic()); print("back: knob_on", d[S["knob_on"]])
tap(U_); tap(U_); tap(U_); tap(A_, 30); ims.append(pic()); print("resumed: paused", d[S["paused"]])
row = np.concatenate([np.concatenate(ims[:3], 1), np.concatenate(ims[3:], 1)], 0)
Image.fromarray(row).resize((row.shape[1] * 3 // 2, row.shape[0] * 3 // 2), Image.NEAREST).save(sys.argv[2])
