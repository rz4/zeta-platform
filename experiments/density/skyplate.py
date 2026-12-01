"""a mock, in the law as it stands: the palace with a baked dusk sky as its backdrop plate, slid by the lens (BG_SRC only)"""
import sys, math; sys.path.insert(0, ".")
import numpy as np, PIL.Image as I
from zeta import cabinet, gpu, spec, experience as X
z, out = sys.argv[1], sys.argv[2]
sy = X.symbols(open(z).read())
m = cabinet.VirtualMachine(cabinet.load_cart(z)); d = m.vm.dmem
(fr, fg, fb5), fnear, fshift = gpu.fog_of(d) if gpu.fog_of(d) else ((13, 4, 4), 768, 9)
# ---- the plate: 320 wide (one turn of the lens is five of it), ROWS tall; the horizon at row HZ ----
ROWS, HZ = 720, 400
rng = np.random.default_rng(3)
P = np.zeros((ROWS, 320, 3), int)
top, mid, hor = np.array([3, 2, 9]), np.array([14, 5, 10]), np.array([26, 11, 5])     # 5-bit: deep violet, plum, ember
for y in range(ROWS):
    t = min(1.0, max(0.0, (HZ - y) / 330.0))                 # 0 at the horizon, 1 high up
    c = hor + (mid - hor) * min(1, t * 2.2) if t < 0.45 else mid + (top - mid) * ((t - 0.45) / 0.55)
    P[y] = np.round(c)
    if y > HZ: P[y] = (fr, fg, fb5)
# dither the gradient a little (ordered), so 5 bits do not band
by = np.array([[0, 2], [3, 1]])
for y in range(HZ):
    for ch in range(3):
        pass
stars = rng.random((ROWS, 320)) < 0.004
for y, x in zip(*np.nonzero(stars)):
    if y < HZ - 170: P[y, x] = (22, 20, 26) if rng.random() < 0.5 else (14, 12, 20)
# a skyline against the ember: blocks of roofs, periodic over 320, a few lit windows; and a far, paler rank behind it
def rank(h0, h1, col, lit, seed):
    r = np.random.default_rng(seed); x = 0
    while x < 320:
        w = int(r.integers(14, 44)); h = int(r.integers(h0, h1))
        for xx in range(x, min(320, x + w)):
            P[HZ - h:HZ + 1, xx] = col
        if lit:
            for wy in range(HZ - h + 4, HZ - 3, 7):
                for wx in range(x + 3, min(320, x + w) - 3, 6):
                    if r.random() < 0.16: P[wy:wy + 3, wx:wx + 2] = (30, 22, 8)
        x += w
rank(40, 120, (11, 4, 7), False, 11)
rank(18, 80, (6, 2, 4), True, 5)
P[HZ - 2:HZ + 1] = (fr, fg, fb5)
words = ((0xFFFF << 16) | (P[..., 0] << 10) | (P[..., 1] << 5) | P[..., 2]).astype(np.int64).reshape(-1)
BG0 = len(m._cram) + 16
cram = np.zeros(BG0 + len(words) + 320, np.int64); cram[:len(m._cram)] = m._cram; cram[BG0:BG0 + len(words)] = words
def shot(name, sky=True):
    dd = list(d); n = dd[spec.OL_BASE]
    if sky:
        keep = [dd[spec.OL_BASE + 1 + j * 6: spec.OL_BASE + 7 + j * 6] for j in range(n)]
        keep = [w for w in keep if not (not (w[5] & spec.OBJ_CART) and dd[w[0] + 1] == 1)]       # (the sky's one triangle)
        dd[spec.OL_BASE] = len(keep)
        for j, x in enumerate(keep): dd[spec.OL_BASE + 1 + j * 6: spec.OL_BASE + 7 + j * 6] = x
        yaw, pit = dd[spec.CAM_YAW] & 1023, spec.s32(dd[spec.CAM_PITCH])
        hrow = 144 - int(round(256 * math.tan(pit * math.tau / 1024)))          # where the horizon stands on the glass
        col = (yaw * 1600 // 1024) % 320
        dd[spec.BG_SRC] = BG0 + (HZ - hrow) * 320 + col
    fbuf = gpu.render(dd, cram, m._tex)
    I.fromarray(np.asarray(gpu.grade(gpu.compose(fbuf, dd), dd), np.uint8)).save(f"{out}/{name}.png")
    return int(dd[spec.BG_SRC])
for p in [0] * 20 + [spec.PAD_START] * 6 + [0] * 6: m.frame(p)
k = 0
for f in range(900):
    d[sy["p_hp"][0]] = 140
    m.frame(spec.PAD_LEFT if f % 150 < 70 else spec.PAD_UP if f % 150 < 120 else 0)
    if f in (200, 420, 560, 700, 880):
        shot(f"a{k}", False); print(k, "yaw", d[spec.CAM_YAW], "pitch", spec.s32(d[spec.CAM_PITCH]), "bg", shot(f"b{k}", True)); k += 1
ims = [np.concatenate([np.asarray(I.open(f"{out}/{r}{i}.png").convert("RGB")) for i in range(k)], 1) for r in "ab"]
I.fromarray(np.concatenate(ims, 0)).save(out + "/sky_sheet.png")
