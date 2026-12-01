"""the law's DMEM at chosen frames of his session, kept for mocks: python3 states.py SCRATCH F.. -> SCRATCH/light/dmem_F.npy"""
import sys; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, deploy, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
S = sys.argv[1]; FR = [int(x) for x in sys.argv[2:]]
Z, TP = "build/tapes/20261126-024254.palace.zol", "build/tapes/20261126-024254.ztp"
_, pads = ztape.decode(open(TP, "rb").read())
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin")
m = cabinet.VirtualMachine(cart)
for f, p in enumerate(pads[:max(FR) + 1]):
    if f in FR: np.save(f"{S}/light/dmem_{f}.npy", np.array(m.vm.dmem, np.int64)); print("kept", f, flush=True)
    m.frame(p)
