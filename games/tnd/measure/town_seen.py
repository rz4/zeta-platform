"""W0: which of the TOWN's listed pieces change the picture, and how far they stand -- sampled frames of a tape, each
piece taken off the list in turn and the frame painted again.
python3 town_seen.py FILM_CART.zol GAME.zol TAPE.ztp EVERY [MUSIC.bin]"""
import sys, re; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, tape as ztape
real = gpu.render
blank = np.zeros((spec.H, spec.W, 3), np.uint8)
FILM, GAME, TP, EVERY = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
sym = {m.group(1): (int(m.group(3)), int(m.group(2))) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", open(GAME).read(), re.M)}
cart = cabinet.load_cart(FILM)
if len(sys.argv) > 5:
    cart["sd"][7] = [int(w) for w in np.fromfile(sys.argv[5], dtype="<u4")]
pieces = {a for n, (a, k) in sym.items() if n.startswith("piece_") and k > 8}
empty = sym["piece_1111"][0]
pads = ztape.read4(TP)
gpu.render = lambda *a, **k: blank
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
rows = []; frames = 0
for f, p in enumerate(pads):
    m.frame(*ztape.four(p))
    if f < 300 or d[sym["film_state"][0]] or d[sym["mode"][0]] != 1 or f % EVERY:
        continue
    frames += 1
    tex = m._tex if m._tex_bands is None else m._tex_bands
    base = real(d, m._cram, tex, far=m._far_words)
    cx, cz = s32(d[spec.CAM_X]) / 65536, s32(d[spec.CAM_Z]) / 65536
    px, pz = s32(d[sym["px"][0]]) / 65536, s32(d[sym["pz"][0]]) / 65536
    ol, n = spec.object_list(d)
    for o in range(n):
        a = ol + 1 + o * spec.OL_STRIDE
        if s32(d[a]) not in pieces:
            continue
        x, z = s32(d[a + 1]) / 65536, s32(d[a + 3]) / 65536
        d2 = list(d); d2[a] = empty
        px_changed = int((real(d2, m._cram, tex, far=m._far_words) != base).any(2).sum())
        rows.append((float(np.hypot(x - px, z - pz)), float(np.hypot(x - cx, z - cz)), d[s32(d[a]) + 1], px_changed))
r = np.array(rows)
print(f"{frames} frames sampled, {len(r)} pieces listed in them ({len(r) / frames:.1f} a frame)")
seen = r[:, 3] > 0
print(f"pieces that change the picture at all: {int(seen.sum())} ({100 * seen.mean():.0f}%); faces listed for nothing: {int(r[~seen, 2].sum())} of {int(r[:, 2].sum())}")
for lo, hi in ((0, 12), (12, 20), (20, 28), (28, 40), (40, 999)):
    k = (r[:, 0] >= lo) & (r[:, 0] < hi)
    if k.any():
        print(f"  {lo:3d}-{hi:<3d} units from him: {int(k.sum()):4d} listed, {int((k & seen).sum()):4d} seen, pixels changed (median of the seen) {int(np.median(r[k & seen, 3])) if (k & seen).any() else 0}")
print("the farthest piece that changed the picture:", round(float(r[seen, 0].max()), 1), "units from him;", "pixels it changed:", int(r[seen][np.argmax(r[seen, 0]), 3]))
