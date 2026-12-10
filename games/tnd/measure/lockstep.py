"""two carts, one tape, in lockstep: the seal (every store folded) compared every frame. python3 lockstep.py A B TAPE CARDBASE"""
import sys, time, numpy as np
from zeta import cabinet, gpu, measure
za, zb, tape, cb = sys.argv[1:5]
words = lambda p: np.fromfile(p, "<u4").tolist()
ms = []
for z in (za, zb):
    cart = cabinet.load_cart(z); cart.setdefault("sd", {})
    for slot, f in ((7, cb + ".tnd-music.bin"), (6, cb + ".film.bin"), (4, cb + ".card4.bin")):
        cart["sd"][slot] = words(f)
    ms.append(cabinet.VirtualMachine(cart))
pads = measure.pads_of(tape); gpu.SENSE_ONLY = True; t0 = time.time()
for f, p in enumerate(pads):
    for m in ms: m.frame(*p)
    if ms[0].vm.seal != ms[1].vm.seal:
        d = [a for a in range(len(ms[0].vm.dmem)) if ms[0].vm.dmem[a] != ms[1].vm.dmem[a]]
        print("SEALS PART at frame", f, "cells differing", d[:12]); sys.exit(1)
    if f % 10000 == 9999: print(f + 1, "frames", int(time.time() - t0), "s", flush=True)
print("seals equal on all", len(pads), "frames; DMEM equal:", ms[0].vm.dmem == ms[1].vm.dmem)
