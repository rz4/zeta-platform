"""the instruction cache against the palace's program: the law's own fetches over frames of his session, run
through a direct-mapped cache of four-word lines at several sizes (the silicon's is 1,024 words).
python3 icache.py SCRATCH F..   (wants SCRATCH/vc/state_F.bin; counts the frame after the one that warms it)"""
import sys; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, deploy, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
S = sys.argv[1]; FR = [int(x) for x in sys.argv[2:]]
Z, TP = "build/tapes/20261126-024254.palace.zol", "build/tapes/20261126-024254.ztp"
_, pads = ztape.decode(open(TP, "rb").read())
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin")
class Traced(list):
    log = None
    def __getitem__(self, i):
        if Traced.log is not None and isinstance(i, int): Traced.log.append(i)
        return list.__getitem__(self, i)
for f in FR:
    m = cabinet.VirtualMachine(cart); m.restore(cabinet.VirtualMachine.unpack(open(f"{S}/vc/state_{f}.bin", "rb").read()))
    m.vm.imem[0] = cart["imem"][0]; m.vm.imem = Traced(m.vm.imem)
    tr = []
    for k in range(3):
        Traced.log = []; m.frame(pads[f + k]); tr.append(np.array(Traced.log)); Traced.log = None
    pcs = tr[2]; lines = np.unique(pcs >> 2)
    print(f"frame {f + 2}: {len(pcs):,} fetches over {len(np.unique(pcs)):,} different words, {len(lines):,} lines; the program is {len(cart['imem']):,} words")
    for words in (1024, 2048, 4096, 8192, 16384, 32768):
        n = words // 4; tag = np.full(n, -1); miss = 0
        for t in tr:
            miss = 0
            for ln in (t >> 2):
                i = ln % n
                if tag[i] != ln: tag[i] = ln; miss += 1
        print(f"    a cache of {words:6,} words: {miss:5,} misses in the frame ({100 * miss / len(pcs):4.1f}% of fetches)")
