"""the town's lit faces carry ONE level a face (P24) yet travel the gouraud path. LOD_FLAT set to 1 draws every
lit face flat at corner A's colour: is the picture the same to the pixel, and what does the silicon's meter say?"""
import sys, json, time, multiprocessing; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, profile, cabinet, silicon, deploy, tape as ztape
real_render = gpu.render
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
S = sys.argv[1]; FR = [int(x) for x in sys.argv[2:]]
Z, TP = "build/tapes/20261126-024254.palace.zol", "build/tapes/20261126-024254.ztp"
_, pads = ztape.decode(open(TP, "rb").read())
silicon.build()
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin")
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
OLB, ST = spec.OL_BASE, spec.OL_STRIDE
jobs = []; out = {}
t0 = time.time()
for f, p in enumerate(pads[:max(FR) + 1]):
    if f in FR:
        vm = m.vm; k0 = vm.imem[0]
        n = min(d[OLB], spec.OL_MAX)
        fl = [d[OLB + 1 + i * ST + 5] for i in range(n)]
        lit = [i for i in range(n) if fl[i] & spec.OBJ_LIT and not fl[i] & spec.OBJ_CART]
        nf = sum(d[d[OLB + 1 + i * ST] + 1] for i in lit)
        a = real_render(list(d), m._cram, m._tex)
        dd = list(d); dd[spec.LOD_FLAT] = 1
        b = real_render(dd, m._cram, m._tex)
        diff = int((a != b).any(axis=2).sum())
        out[f] = dict(lod_was=d[spec.LOD_FLAT], lit_objects=len(lit), lit_faces=nf, pixels_differ=diff)
        print("frame", f, out[f], flush=True)
        for nm, v in (("as it is", d[spec.LOD_FLAT]), ("LOD_FLAT 1", 1)):
            vm.imem[0] = 0; old = d[spec.LOD_FLAT]; d[spec.LOD_FLAT] = v
            jobs.append((f, nm, m.pack()))
            vm.imem[0] = k0; d[spec.LOD_FLAT] = old
    m.frame(p)
def run(j):
    f, nm, st = j
    return f, nm, profile.cost(dict(cart), [0, 0], st, f)[1]
with multiprocessing.get_context("fork").Pool(4) as pool:
    res = pool.map(run, jobs)
json.dump(dict(out=out, res=res), open(S + "/light/lodflat.json", "w"))
F = 864000
for f in FR:
    base = [r for ff, nm, r in res if ff == f and nm == "as it is"][0]["clk"]
    for ff, nm, r in res:
        if ff == f: print(f"  {f} {nm:12s} {r['clk']:8,} {100 * r['clk'] / F:5.1f}%  ({100 * (r['clk'] - base) / F:+5.1f})  " + " ".join(f"{k} {v:,}" for k, v in r.items() if k != "clk"))
print("done %.0f s" % (time.time() - t0))
