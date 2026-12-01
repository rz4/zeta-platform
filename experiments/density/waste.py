"""a dense palace frame of his session on the silicon's meter, with the suspected waste taken out one piece at a time"""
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
# a plate of the fog's own colour, far: in the cart's segment past what it carries
fog = gpu.fog_of
KT = type(next(iter(cart["cram"])))
BG0 = max(int(k) for k in cart["cram"]) + 64
OLB, ST = spec.OL_BASE, spec.OL_STRIDE
def objs(dd): return [list(dd[OLB + 1 + i * ST: OLB + 1 + (i + 1) * ST]) for i in range(min(dd[OLB], spec.OL_MAX))]
def put(o):
    d[OLB] = len(o)
    for i, x in enumerate(o): d[OLB + 1 + i * ST: OLB + 1 + (i + 1) * ST] = x
is_cart = lambda x: bool(x[5] & spec.OBJ_CART)
jobs = []; table = {}
t0 = time.time()
for f, p in enumerate(pads[:max(FR) + 1]):
    if f in FR:
        vm = m.vm; k0 = vm.imem[0]
        saved = {a: d[a] for a in range(OLB, OLB + 1 + spec.OL_MAX * ST)}; saved[spec.BG_SRC] = d[spec.BG_SRC]
        dd = list(d); real_render(dd, m._cram, m._tex)                      # (the law's own count of what each object showed)
        o = objs(d); vis = [dd[spec.VIS_BASE + i] for i in range(len(o))]
        nfv = lambda x: ((d[x[0]] >> 16, d[x[0]] & 0xFFFF) if is_cart(x) else (d[x[0] + 1], d[x[0]]))
        table[f] = [dict(i=i, cart=is_cart(x), nf=nfv(x)[0], nv=nfv(x)[1], vis=vis[i], blend=bool(x[5] & spec.OBJ_BLEND)) for i, x in enumerate(o)]
        fg = fog(d); table[str(f) + "_fog"] = [list(fg[0]), fg[1], fg[2]] if fg else None
        sky = [i for i, x in enumerate(o) if not is_cart(x) and nfv(x)[0] == 1]
        unseen = [i for i, x in enumerate(o) if vis[i] == 0]
        V = {"as it is": lambda: None,
             "no sky triangle": lambda: put([x for i, x in enumerate(o) if i not in sky]),
             "sky triangle -> a plate": lambda: (put([x for i, x in enumerate(o) if i not in sky]), d.__setitem__(spec.BG_SRC, BG0)),
             "nothing the glass did not show": lambda: put([x for i, x in enumerate(o) if i not in unseen]),
             "bodies listed first": lambda: put([x for x in o if is_cart(x)] + [x for x in o if not is_cart(x)]),
             "no town at all": lambda: put([x for x in o if is_cart(x)]),
             "unseen out, plate for the sky, bodies first": lambda: (put([x for i, x in enumerate(o) if is_cart(x) and i not in unseen] + [x for i, x in enumerate(o) if not is_cart(x) and i not in unseen and i not in sky]), d.__setitem__(spec.BG_SRC, BG0))}
        for nm, ed in V.items():
            vm.imem[0] = 0; ed()
            jobs.append((f, nm, m.pack()))
            vm.imem[0] = k0
            for a, v in saved.items(): d[a] = v
    m.frame(p)
    if f % 10000 == 0: print("law", f, "%.0f s" % (time.time() - t0), flush=True)
fogc = table[str(FR[0]) + "_fog"][0]
word = (0xFFFF << 16) | (fogc[0] << 10) | (fogc[1] << 5) | fogc[2]
c2 = dict(cart); cr = dict(cart["cram"]) if isinstance(cart["cram"], dict) else None
print("cram is", type(cart["cram"]).__name__, "plate at", BG0, "fog", fogc, flush=True)
if cr is not None:
    for i in range(spec.BG_WORDS): cr[KT(BG0 + i)] = word
    c2["cram"] = cr
else:
    cc = list(cart["cram"]) + [0] * 64 + [word] * spec.BG_WORDS; c2["cram"] = cc
def run(j):
    f, nm, st = j
    return f, nm, profile.cost(dict(c2), [0, 0], st, f)[1]
with multiprocessing.get_context("fork").Pool(4) as pool:
    res = pool.map(run, jobs)
json.dump(dict(table=table, res=res), open(S + "/density/waste.json", "w"))
F = 864000
for f in FR:
    T = table[f]
    print(f"== frame {f}: {len(T)} objects; unseen {sum(1 for t in T if t['vis'] == 0)} (their faces {sum(t['nf'] for t in T if t['vis'] == 0)}, vertices {sum(t['nv'] for t in T if t['vis'] == 0)}); all vertices {sum(t['nv'] for t in T)}")
    for t in T: print("   obj %2d %s nf %4d nv %4d shown %6d px%s" % (t["i"], "cart" if t["cart"] else "dmem", t["nf"], t["nv"], t["vis"], " blend" if t["blend"] else ""))
    base = [r for ff, nm, r in res if ff == f and nm == "as it is"][0]["clk"]
    for ff, nm, r in res:
        if ff == f: print(f"   {nm:46s} {r['clk']:8,} {100 * r['clk'] / F:5.1f}%  ({100 * (r['clk'] - base) / F:+5.1f})  walk {r['walk']:,} seq {r['seq']:,} clr {r['clr']:,}")
print("done %.0f s" % (time.time() - t0))
