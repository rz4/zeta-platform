"""the vertex cache at 3,832 corners instead of 2,048 (the block RAM it stands in is 4,096 deep as fitted, so it
asks for no more memory): the same frames of his session on the silicon's meter and the glass compared.
  python3 vcache.py states SCRATCH F..      the law's halted state at each frame -> SCRATCH/vc/state_F.bin
  python3 vcache.py meter ROOT SCRATCH TAG F..   meter them on the silicon built from ROOT (a tree with zeta/, silicon/)"""
import sys, json, hashlib, multiprocessing
mode = sys.argv[1]
sys.path.insert(0, "." if mode == "states" else sys.argv[2])
import numpy as np
from zeta import gpu, spec, profile, cabinet, silicon, deploy, tape as ztape
Z, TP = "build/tapes/20261126-024254.palace.zol", "build/tapes/20261126-024254.ztp"
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin")
if mode == "states":
    S = sys.argv[2]; FR = [int(x) for x in sys.argv[3:]]
    gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
    _, pads = ztape.decode(open(TP, "rb").read())
    m = cabinet.VirtualMachine(cart)
    for f, p in enumerate(pads[:max(FR) + 1]):
        if f in FR:
            k0 = m.vm.imem[0]; m.vm.imem[0] = 0
            open(f"{S}/vc/state_{f}.bin", "wb").write(m.pack()); m.vm.imem[0] = k0; print("kept", f, flush=True)
        m.frame(p)
else:
    S, TAG = sys.argv[3], sys.argv[4]; FR = [int(x) for x in sys.argv[5:]]
    silicon.build()
    def run(f):
        st = open(f"{S}/vc/state_{f}.bin", "rb").read()
        r = profile.cost(dict(cart), [0, 0], st, f)[1]
        s = silicon.SiliconMachine(dict(cart), state=st); s.frame(0); s.frame(0)
        h = hashlib.sha1(np.asarray(s.framebuffer()).tobytes()).hexdigest()[:12]; s.close()
        return f, r, h
    with multiprocessing.get_context("fork").Pool(4) as pool: res = pool.map(run, FR)
    json.dump(res, open(f"{S}/vc/meter_{TAG}.json", "w"))
    for f, r, h in res: print(TAG, f, f"{r['clk']:,} clocks = {100 * r['clk'] / 864000:.1f}%  glass {h}  " + " ".join(f"{k} {v:,}" for k, v in r.items() if k not in ("clk", "frame")))
