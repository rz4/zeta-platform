"""two carts with the same boot, one synthetic session (seeded, thumbs' holds), the game's named cells every frame"""
import sys, time, random, numpy as np
sys.path.insert(0, "games/tnd/measure")
from zeta import cabinet, gpu, measure, spec
import signature as SG
za, zb, frames, cb = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
words = lambda p: np.fromfile(p, "<u4").tolist()
ms, adr = [], []
for z in (za, zb):
    cart = cabinet.load_cart(z); cart.setdefault("sd", {})
    for slot, f in ((7, cb + ".tnd-music.bin"), (6, cb + ".film.bin"), (4, cb + ".card4.bin")):
        cart["sd"][slot] = words(f)
    ms.append(cabinet.VirtualMachine(cart))
    sym = measure.names(z); a = {}
    for n in list(SG.SCALARS) + list(SG.ARRAYS):
        if n in sym:
            b_, w_ = sym[n]
            for i in range(w_): a[f"{n}[{i}]"] = b_ + i
    adr.append(a)
common = sorted(set(adr[0]) & set(adr[1])); print(len(common), "cells compared", flush=True)
U, D, LF, RT, A, B, X, Y, L, R = (spec.PAD_UP, spec.PAD_DOWN, spec.PAD_LEFT, spec.PAD_RIGHT, spec.PAD_A, spec.PAD_B, spec.PAD_X, spec.PAD_Y, spec.PAD_L, spec.PAD_R)
rnd = random.Random(20261210)
pads = [0] * 1400 + [U] * 4 + [0] * 12 + [U] * 4 + [0] * 12 + [A] * 4 + [0] * 12 + [A] * 4 + [0] * 200      # the Forge, ENTER
while len(pads) < frames:
    sh = rnd.choice([0, 0, L, L, R, L | R]); dr = rnd.choice([0, U, U, D, LF, RT, U | LF, U | RT]); bt = rnd.choice([0, A, X, X, Y, B, B])
    hold = rnd.choice([3, 5, 8, 12, 20, 34]); gap = rnd.choice([2, 4, 8, 14])
    if sh == L and rnd.random() < 0.3: pads += [L] * 6 + [0] * 4                      # (the run's tap)
    for _ in range(rnd.choice([1, 1, 2, 4])):
        pads += [sh | dr | bt] * hold + [sh | dr] * gap
    if rnd.random() < 0.02: pads += [spec.PAD_START] * 4 + [0] * 20 + [A] * 4 + [0] * 20   # (the pause, and out)
gpu.SENSE_ONLY = True; t0 = time.time(); S0 = {n: a for n, (a, _) in measure.names(za).items()}
floors, deaths = set(), 0
for f, p in enumerate(pads[:frames]):
    for m in ms: m.frame(p, 0, 0, 0)
    bad = [n for n in common if ms[0].vm.dmem[adr[0][n]] != ms[1].vm.dmem[adr[1][n]]]
    if bad: print("PART at frame", f, bad[:10]); sys.exit(1)
    floors.add(ms[0].vm.dmem[S0["palace_floor"]])
    if f % 5000 == 4999: print(f + 1, "frames", int(time.time() - t0), "s; floors seen", sorted(floors), flush=True)
print("all", len(common), "cells equal on all", frames, "frames; floors seen", sorted(floors))
