"""a tape from the Pocket on the reference machine: how many of its seals hold (the silicon and the law, on his play)

The seal is a running fold, so one passing difference (a block of the card's sound that came late) breaks every seal
after it. So each interval is judged on its own: where the reference's seal differs, the tape's is taken and the replay
goes on. A seal that then holds says every store between the two was the same on both machines.

    PYTHONPATH=. python3 games/tnd/measure/seals.py TAPE.ztp CART.zol CARD_STEM [FRAMES]
CARD_STEM: the saves the session began with (STEM.film.bin, .card4.bin, .tnd-music.bin)."""
import sys, time
from pathlib import Path
import numpy as np
from zeta import cabinet, gpu, measure, spec
from zeta import tape as ztape
tp, zol, stem = sys.argv[1:4]
blob = Path(tp).read_bytes()
head = ztape.decode(blob)[0]
seals = dict(head.get("seals", ()))
pads = measure.pads_of(tp)
if len(sys.argv) > 4: pads = pads[:int(sys.argv[4])]
cart = cabinet.load_cart(zol); cart.setdefault("sd", {})
w = lambda p: np.fromfile(p, "<u4").tolist()
for slot, f in ((7, ".tnd-music.bin"), (6, ".film.bin"), (4, ".card4.bin")):
    cart["sd"][slot] = w(stem + f)
print("tape build", head.get("build"), "frames", len(pads), "seals on it", len(seals), "| check:", ztape.check(head, cart), flush=True)
gpu.SENSE_ONLY = True
m = cabinet.VirtualMachine(cart); ok = bad = last = 0; t0 = time.time()
for f, p in enumerate(pads):
    if f in seals:
        if m.vm.seal == seals[f]:
            ok += 1
        else:
            bad += 1
            print(f"interval {last:,} .. {f:,} BROKE ({f - last:,} frames); taking the tape's seal", flush=True)
            m.vm.seal = seals[f]; m.vm.dmem[spec.REG_SEAL] = seals[f]
        last = f
    m.frame(*p)
    if f % 20000 == 19999: print(f"{f + 1:,} frames, {time.time() - t0:.0f} s, intervals held {ok} broke {bad}", flush=True)
print(f"{ok} intervals held, {bad} broke, of {ok + bad}")
