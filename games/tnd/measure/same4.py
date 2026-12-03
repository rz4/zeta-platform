"""two palace carts on one tape: EVERY named cell (<= 4 words, each word) every frame. A cell that differs is a
POINTER when, every frame it differs, B's value is A's value moved by the layout (some cell's address shift) --
reported apart from cells that really differ. python3 same3.py A.zol B.zol TAPE.ztp [skip,prefixes] [frames]"""
import sys, re; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, deploy, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
ZA, ZB, TP = sys.argv[1:4]; SKIP = tuple(x for x in (sys.argv[4].split(",") if len(sys.argv) > 4 else ()) if x)
_, pads = ztape.decode4(open(TP, "rb").read())
if len(sys.argv) > 5: pads = pads[:int(sys.argv[5])]
def mk(z):
    names = {m.group(1): (int(m.group(3)), int(m.group(2))) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", open(z).read(), re.M) if int(m.group(2)) <= 4 or m.group(1) in ('film_state','hud_runs')}
    cart = cabinet.load_cart(z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin"); return names, cabinet.VirtualMachine(cart)
nA, A = mk(ZA); nB, B = mk(ZB)
keys = [k for k in nA if k in nB and nA[k][1] == nB[k][1] and not k.startswith(SKIP)]
shifts = {nB[k][0] - nA[k][0] for k in nA if k in nB}
seen = {}
MOV = [k for k in ("film_state", "hud_runs") if k in nA and k in nB]
quiet = 0
import os
LAG = int(os.environ.get("SAME_LAG", "0"))      # (B's boot is LAG frames longer -- its plates' runs: B idles them first)
for _ in range(LAG):
    B.frame(0, 0, 0, 0)
for f, p in enumerate(pads):
    A.frame(*p); B.frame(*p)
    # (the film's state and the boot's plates MOVE THROUGH the state's region a run of words a frame, in address
    #  order: while they move, a cell that the layout shifted across a run's edge lands a frame apart. Not compared
    #  then, nor the frame after)
    fa = A.vm.dmem[nA["film_state"][0]] if "film_state" in nA else 0
    ha = A.vm.dmem[nA["hud_runs"][0]] if "hud_runs" in nA else 0
    if fa in (1, 2, 4, 5) or ha > 0:
        quiet = 2
    if quiet:
        quiet -= 1; continue
    for k in keys:
        for o in range(nA[k][1]):
            a, b = A.vm.dmem[nA[k][0] + o], B.vm.dmem[nB[k][0] + o]
            if a != b:
                r = seen.setdefault((k, o), [f, 0, True, a, b])
                r[1] += 1
                if (b - a) not in shifts or a < 4096: r[2] = False
real = {k: v for k, v in seen.items() if not v[2]}
print(f"{len(pads):,} frames; {len(keys)} cells; pointer cells (moved with the layout): {sorted(k for k, v in seen.items() if v[2])}")
print(f"REALLY DIFFERENT: {len(real)}", sorted(real.items(), key=lambda kv: kv[1][0])[:60])
