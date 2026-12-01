"""the program's side: instructions run each frame of his session (the law counts them: FUEL less what is left),
against the ceiling of 65,536.  python3 fuel.py SCRATCH LAST_FRAME"""
import sys, json; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, deploy, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
S, N = sys.argv[1], int(sys.argv[2])
Z, TP = "build/tapes/20261126-024254.palace.zol", "build/tapes/20261126-024254.ztp"
_, pads = ztape.decode(open(TP, "rb").read())
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin")
m = cabinet.VirtualMachine(cart); used = []
for f, p in enumerate(pads[:N]):
    m.frame(p); used.append(spec.FUEL - m.vm.fuel_left)
u = np.array(used); np.save(f"{S}/cpu/fuel.npy", u)
play = u[u > 2000]
print(f"{len(u):,} frames; instructions a frame: median {int(np.median(u)):,}, 90th {int(np.percentile(u, 90)):,}, 99th {int(np.percentile(u, 99)):,}, peak {int(u.max()):,} of {spec.FUEL:,}; frames at the ceiling {int((u >= spec.FUEL).sum())}")
for f in (16212, 18015, 41413):
    if f < len(u): print("frame", f, "ran", int(u[f]), "(and the one before", int(u[f - 1]), ")")
