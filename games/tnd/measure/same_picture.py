"""two film carts on one tape: every EVERY'th frame of the fight painted by both and held together, and the list's
length beside it. python3 same_picture.py A_FILM.zol B_FILM.zol GAME.zol TAPE.ztp EVERY [MUSIC.bin]"""
import sys, re; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, tape as ztape
real = gpu.render; blank = np.zeros((spec.H, spec.W, 3), np.uint8)
A_, B_, GAME, TP, EVERY = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
sym = {m.group(1): int(m.group(3)) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", open(GAME).read(), re.M)}
def mk(z):
    c = cabinet.load_cart(z)
    if len(sys.argv) > 6: c["sd"][7] = [int(w) for w in np.fromfile(sys.argv[6], dtype="<u4")]
    return cabinet.VirtualMachine(c)
a, b = mk(A_), mk(B_)
gpu.render = lambda *x, **k: blank
n = diff = 0; na = []; nb = []; worst = (0, 0)
for f, p in enumerate(ztape.read4(TP)):
    a.frame(*ztape.four(p)); b.frame(*ztape.four(p))
    if f < 300 or a.vm.dmem[sym["film_state"]] or a.vm.dmem[sym["mode"]] != 1: continue
    na.append(spec.object_list(a.vm.dmem)[1]); nb.append(spec.object_list(b.vm.dmem)[1])
    if f % EVERY: continue
    n += 1
    pa = real(a.vm.dmem, a._cram, a._tex if a._tex_bands is None else a._tex_bands, far=a._far_words)
    pb = real(b.vm.dmem, b._cram, b._tex if b._tex_bands is None else b._tex_bands, far=b._far_words)
    k = int((pa != pb).any(2).sum())
    if k: diff += 1; worst = max(worst, (k, f))
print(f"{n} frames painted by both; pictures that differ: {diff}" + (f" (the most: {worst[0]} pixels at frame {worst[1]})" if diff else ""))
print(f"objects a frame: A median {int(np.median(na))} most {max(na)}; B median {int(np.median(nb))} most {max(nb)}")
