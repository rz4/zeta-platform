"""two palace carts on one tape, and EVERY cell that differs in the frames of the given windows (after same4.py has
said where): python3 same5.py A.zol B.zol TAPE.ztp LAG F0-F1[,F0-F1...]"""
import sys, re; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, deploy, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
ZA, ZB, TP, LAG, WIN = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), [tuple(map(int, w.split("-"))) for w in sys.argv[5].split(",")]
_, pads = ztape.decode4(open(TP, "rb").read())
def mk(z):
    names = {m.group(1): (int(m.group(3)), int(m.group(2))) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", open(z).read(), re.M) if int(m.group(2)) <= 8}
    cart = cabinet.load_cart(z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin"); return names, cabinet.VirtualMachine(cart)
nA, A = mk(ZA); nB, B = mk(ZB)
keys = [k for k in nA if k in nB and nA[k][1] == nB[k][1]]
for _ in range(LAG):
    B.frame(0, 0, 0, 0)
last = max(b for a, b in WIN)
for f, p in enumerate(pads[:last + 1]):
    A.frame(*p); B.frame(*p)
    if any(a <= f <= b for a, b in WIN):
        d = [(k, o, spec.s32(A.vm.dmem[nA[k][0] + o]), spec.s32(B.vm.dmem[nB[k][0] + o])) for k in keys for o in range(nA[k][1])
             if A.vm.dmem[nA[k][0] + o] != B.vm.dmem[nB[k][0] + o]]
        print(f, "frame A", A.vm.dmem[spec.REG_FRAME], "B", B.vm.dmem[spec.REG_FRAME], d, flush=True)
