"""if the clear were the fog's colour: which objects could go with the picture unchanged, and what the frame then costs"""
import sys, json, time, multiprocessing; sys.path.insert(0, ".")
import numpy as np, PIL.Image as I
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
def objs(dd): return [list(dd[OLB + 1 + i * ST: OLB + 1 + (i + 1) * ST]) for i in range(min(dd[OLB], spec.OL_MAX))]
def put(dd, o):
    dd[OLB] = len(o)
    for i, x in enumerate(o): dd[OLB + 1 + i * ST: OLB + 1 + (i + 1) * ST] = x
is_cart = lambda x: bool(x[5] & spec.OBJ_CART)
jobs, notes = [], {}
t0 = time.time()
for f, p in enumerate(pads[:max(FR) + 1]):
    if f in FR:
        fogc = gpu.fog_of(d)[0]
        word = (0xFFFF << 16) | (fogc[0] << 10) | (fogc[1] << 5) | fogc[2]
        BG0 = len(m._cram) + 16
        cram = np.zeros(BG0 + spec.BG_WORDS + 8, np.int64); cram[:len(m._cram)] = m._cram; cram[BG0:BG0 + spec.BG_WORDS] = word
        o = objs(d)
        ref = np.asarray(real_render(list(d), m._cram, m._tex)).copy()
        def pic(keep):                       # the law's picture with the clear in the fog's colour and only these objects
            dd = list(d); put(dd, [o[i] for i in keep]); dd[spec.BG_SRC] = BG0
            return np.asarray(real_render(dd, cram, m._tex))
        keep = list(range(len(o)))
        same0 = int((pic(keep) != ref).any(-1).sum())
        gone = []
        for i in range(len(o)):              # greedily: an object may go if the picture stays the same to the pixel
            if is_cart(o[i]) and (d[o[i][0]] >> 16) >= 300: continue          # (never him)
            t = [k for k in keep if k != i]
            if not (pic(t) != ref).any(): keep = t; gone.append(i)
        nf = lambda x: (d[x[0]] >> 16) if is_cart(x) else d[x[0] + 1]
        nv = lambda x: (d[x[0]] & 0xFFFF) if is_cart(x) else d[x[0]]
        notes[f] = dict(objects=len(o), with_fog_clear_differs=same0, gone=gone, gone_faces=sum(nf(o[i]) for i in gone), gone_verts=sum(nv(o[i]) for i in gone),
                        gone_town=[i for i in gone if not is_cart(o[i])], verts_left=sum(nv(o[i]) for i in keep), fog=list(fogc))
        vm = m.vm; k0 = vm.imem[0]
        saved = {a: d[a] for a in range(OLB, OLB + 1 + spec.OL_MAX * ST)}
        for nm, kp in (("as it is", list(range(len(o)))), ("clear in the fog's colour: what can go, gone", keep)):
            vm.imem[0] = 0; put(d, [o[i] for i in kp])
            jobs.append((f, nm, m.pack()))
            vm.imem[0] = k0
            for a, v in saved.items(): d[a] = v
        jobs.append((f, "whole, the program running", m.pack()))
    m.frame(p)
def run(j):
    f, nm, st = j
    return f, nm, profile.cost(dict(cart), [0, 0], st, f)[1]
with multiprocessing.get_context("fork").Pool(4) as pool:
    res = pool.map(run, jobs)
F = 864000
for f in FR:
    print(f"== frame {f}:", notes[f])
    base = [r for ff, nm, r in res if ff == f and nm == "as it is"][0]["clk"]
    for ff, nm, r in res:
        if ff == f: print(f"   {nm:48s} {r['clk']:8,} {100 * r['clk'] / F:5.1f}%  ({100 * (r['clk'] - base) / F:+5.1f})  walk {r['walk']:,} seq {r['seq']:,}")
print("done %.0f s" % (time.time() - t0))
