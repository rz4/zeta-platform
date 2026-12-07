"""W1 (games/tnd/docs/TND-WORLD-STREAM.md): would the TOWN's pieces fit the frame's cart-mesh store (spec.CM_VMAX vertices,
spec.CM_FMAX faces, admitted in list order) if they were cart meshes listed AFTER everything that is one today?
python3 town_store.py FILM_CART.zol GAME.zol TAPE.ztp [MUSIC.bin]"""
import sys, re; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
FILM, GAME, TP = sys.argv[1:4]
sym = {m.group(1): (int(m.group(3)), int(m.group(2))) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", open(GAME).read(), re.M)}
cart = cabinet.load_cart(FILM)
if len(sys.argv) > 4:
    cart["sd"][7] = [int(w) for w in np.fromfile(sys.argv[4], dtype="<u4")]
pieces = {a: n for n, (a, k) in sym.items() if n.startswith("piece_") and k > 8}
# (unlit, a piece's corners are not split by their light: TND_PIECES=1's "v" beside its "lit")
UNLIT = {"piece_0001": 63, "piece_0011": 71, "piece_0022": 52, "piece_0101": 71, "piece_0111": 89, "piece_0122": 60, "piece_0221": 60}
pads = ztape.read4(TP)
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
rows = []; LOST = []; BK = {(24,): [], (28,): [], (20, 28): [], (16, 22, 28): []}
def ZC(ox, oz):
    a = 2 * np.pi * (d[spec.CAM_YAW] & 1023) / 1024
    return float((oz - s32(d[spec.CAM_Z]) / 65536) * np.cos(a) - (ox - s32(d[spec.CAM_X]) / 65536) * np.sin(a))   # (L_VIS's, before its pitch)
for f, p in enumerate(pads):
    m.frame(*ztape.four(p))
    if f < 300 or d[sym["film_state"][0]] or d[sym["mode"][0]] != 1:
        continue
    ol, n = spec.object_list(d)
    cv = cf = tv = tf = tn = dropped = 0
    town = []
    for o in range(n):
        mb = s32(d[ol + 1 + o * spec.OL_STRIDE]); fl = d[ol + 1 + o * spec.OL_STRIDE + 5]
        if fl & spec.OBJ_CART and 0 <= mb < spec.DMEM_WORDS:
            nv, nf = d[mb] & 0xFFFF, d[mb] >> 16
            if cv + nv <= spec.CM_VMAX and cf + nf <= spec.CM_FMAX: cv += nv; cf += nf
            else: dropped += 1
        elif mb in pieces:
            ox, oz = s32(d[ol + 1 + o * spec.OL_STRIDE + 1]) / 65536, s32(d[ol + 1 + o * spec.OL_STRIDE + 3]) / 65536
            town.append((UNLIT[pieces[mb]], d[mb + 1], float(np.hypot(ox - s32(d[spec.CAM_X]) / 65536, oz - s32(d[spec.CAM_Z]) / 65536)), ZC(ox, oz)))
    v, fc, fit = cv, cf, 0
    for th, lost in BK.items():
        v, fc = cv, cf
        for nv, nf, ds, zc in sorted(town, key=lambda t: sum(t[3] >= x for x in th)):
            if v + nv <= spec.CM_VMAX and fc + nf <= spec.CM_FMAX: v += nv; fc += nf
            else: lost.append((f, ds, zc))
    v, fc = cv, cf
    for nv, nf, _, _ in town:                           # (after the bodies, in the order listed)
        if v + nv <= spec.CM_VMAX and fc + nf <= spec.CM_FMAX: v += nv; fc += nf; fit += 1
    v, fc = cv, cf
    for nv, nf, ds, _ in sorted(town, key=lambda t: t[2]):   # (or the nearest first)
        if v + nv <= spec.CM_VMAX and fc + nf <= spec.CM_FMAX: v += nv; fc += nf
        else: LOST.append((f, ds))
    rows.append((f, cv, cf, sum(t[0] for t in town), sum(t[1] for t in town), len(town), fit, dropped))
r = np.array(rows)
print(f"{len(r):,} frames of the fight")
print(f"cart meshes today: vertices median {int(np.median(r[:,1]))}, most {r[:,1].max()} of {spec.CM_VMAX}; faces median {int(np.median(r[:,2]))}, most {r[:,2].max()} of {spec.CM_FMAX}; frames with one dropped today: {(r[:,7] > 0).sum()}")
print(f"the town listed: vertices median {int(np.median(r[:,3]))}, most {r[:,3].max()}; faces median {int(np.median(r[:,4]))}, most {r[:,4].max()}")
tot_v, tot_f = r[:,1] + r[:,3], r[:,2] + r[:,4]
print(f"together: vertices median {int(np.median(tot_v))}, most {tot_v.max()}; faces median {int(np.median(tot_f))}, most {tot_f.max()}")
short = r[:,5] - r[:,6]
print(f"frames where a piece would NOT fit: {(short > 0).sum():,} ({100 * (short > 0).mean():.1f}%); pieces lost: {short.sum():,} of {r[:,5].sum():,}; the worst frame {r[short.argmax(),0]} loses {short.max()} of {r[short.argmax(),5]}")
for cap in (3072, 4096, 6144, 8192):
    print(f"  a store of {cap} vertices: frames over {(tot_v > cap).sum():,}")
L = np.array(LOST)
if len(L):
    print(f"nearest first: {len(L)} pieces lost in {len(set(L[:,0]))} frames; their middles from the lens: nearest {L[:,1].min():.1f}, median {np.median(L[:,1]):.1f} units")
    fr = sorted(set(int(x) for x in L[:,0])); runs = 1 + sum(b - a > 30 for a, b in zip(fr, fr[1:]))
    print(f"  in {runs} moments (frames within half a second of each other); bodies' vertices then: {sorted(set(int(r[r[:,0]==x][0,1]) for x in fr))[:3]}..{int(max(r[r[:,0]==x][0,1] for x in fr))}")
print("frames by the bodies' vertices:", {c: int((r[:,1] > c).sum()) for c in (1100, 1228, 1300, 1400, 1500)})
for th, lost in BK.items():
    b = np.array(lost)
    print(f"buckets by the middle's depth at {th}: {len(b)} lost; middles' depth nearest {b[:,2].min():.1f}, 5th {np.percentile(b[:,2], 5):.1f}; distance nearest {b[:,1].min():.1f}")
