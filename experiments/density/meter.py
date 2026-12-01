"""the palace on the silicon's meter, at frames of his own 41-minute session: whole windows, and dense frames taken apart"""
import sys, json, time, multiprocessing; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, profile, cabinet, silicon, deploy, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
S = sys.argv[1]
Z, TP = "build/tapes/20261126-024254.palace.zol", "build/tapes/20261126-024254.ztp"
z = np.load(S + "/tape024254.npz"); names = list(map(str, z["names"])); R = z["R"]
col = lambda n: R[:, names.index(n)]
seen = sum((col(f"yard_seen[{k}]") != 0).astype(int) for k in range(7)); ycf = col("yard_faces"); fl = col("palace_floor")
LIMIT = 80000
rng = np.random.default_rng(7)
play = np.flatnonzero((fl[:LIMIT] > 0) & (col("p_hp")[:LIMIT] > 0))
dense = np.flatnonzero((seen[:LIMIT] == 7) & (ycf[:LIMIT] >= 1200))
pick = lambda a, n: sorted(int(x) for x in a[np.linspace(0, len(a) - 1, n).astype(int)])
D, T = pick(dense, 6), sorted(int(x) for x in rng.choice(play, 8, replace=False))
print("dense frames", D, "typical", T, flush=True)
WIN = 30
_, pads = ztape.decode(open(TP, "rb").read())
silicon.build()
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin")
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
def objs():
    n = d[spec.OL_BASE]; return [[d[spec.OL_BASE + 1 + i * spec.OL_STRIDE + j] for j in range(spec.OL_STRIDE)] for i in range(min(n, spec.OL_MAX))]
is_cart = lambda x: bool(x[5] & spec.OBJ_CART)
def tally():
    o = objs(); c = [x for x in o if is_cart(x)]; r = [x for x in o if not is_cart(x)]
    return dict(objects=len(o), cart_objs=len(c), cart_faces=sum(d[x[0]] >> 16 for x in c), cart_verts=sum(d[x[0]] & 0xFFFF for x in c),
                room_objs=len(r), room_faces=sum(d[x[0] + 1] for x in r), room_verts=sum(d[x[0]] for x in r), dl=int(d[spec.DL_BASE]))
def variants():
    """state images of this frame with parts taken away (the program halted, so the lists stand as edited)"""
    vm = m.vm; k0 = vm.imem[0]
    saved = {a: d[a] for a in range(spec.OL_BASE, spec.OL_BASE + 1 + spec.OL_MAX * spec.OL_STRIDE)}; saved[spec.DL_BASE] = d[spec.DL_BASE]
    out = {}
    def keep(pred):
        o = [x for x in objs() if pred(x)]
        d[spec.OL_BASE] = len(o)
        for i, x in enumerate(o):
            for j, w in enumerate(x): d[spec.OL_BASE + 1 + i * spec.OL_STRIDE + j] = w
    for nm, ed in (("whole", None), ("no_program", lambda: None), ("no_hud", lambda: d.__setitem__(spec.DL_BASE, 0)), ("no_cart", lambda: keep(lambda x: not is_cart(x))),
                   ("only_cart", lambda: keep(is_cart)), ("only_him", lambda: keep(lambda x: is_cart(x) and (d[x[0]] >> 16) >= 300 and x is not None and False)),
                   ("nothing", lambda: (keep(lambda x: False), d.__setitem__(spec.DL_BASE, 0)))):
        if nm == "only_him": continue
        if ed is not None:
            vm.imem[0] = 0; ed()
        out[nm] = m.pack()
        vm.imem[0] = k0
        for a, v in saved.items(): d[a] = v
    return out
jobs = []          # (kind, frame, name, state, pads)
want = sorted(set(D) | set(T)); t0 = time.time(); info = {}
for f, p in enumerate(pads[:max(want) + 1]):
    if f in want:
        try:
            info[f] = tally()
            if f in D:
                for nm, st in variants().items(): jobs.append(("part", f, nm, st, [0, 0]))
            jobs.append(("window", f, "window", m.pack(), list(pads[f:f + WIN])))
        except cabinet.StateBusy:
            print("busy at", f, flush=True)
    m.frame(p)
    if f % 20000 == 0: print("law", f, "%.0f s" % (time.time() - t0), flush=True)
print(len(jobs), "silicon jobs", flush=True)
def run(j):
    kind, f, nm, st, pp = j
    rows = profile.cost(dict(cart), pp, st, f)
    return kind, f, nm, rows[1:]
with multiprocessing.get_context("fork").Pool(4) as pool:
    res = pool.map(run, jobs)
json.dump(dict(info=info, dense=D, typical=T, res=res), open(S + "/density/meter.json", "w"))
print("done %.0f s" % (time.time() - t0))
