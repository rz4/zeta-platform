"""a mock of the palace's town TEXTURED, made over the law's own picture (nothing in zeta/ is changed, and the
machine cannot do this today: a page does not REPEAT, see the README). Each pixel a town mesh owns takes a
32x32 page laid over the world a unit a tile -- brick on what stands, paving on what lies -- point-sampled, a
smaller level where it shrinks, times the pixel's own colour (the face tint's arithmetic), then the fog's.
python3 texmock.py SCRATCH F..   (wants SCRATCH/light/dmem_F.npy from states.py)"""
import sys, types, math; sys.path.insert(0, ".")
import numpy as np
from PIL import Image
from zeta import gpu, spec, cabinet
S = sys.argv[1]; FR = [int(x) for x in sys.argv[2:]]
src = open(gpu.__file__).read()
old = "    own = idbuf & 0x7F\n"; assert src.count(old) == 1
src = src.replace(old, "    global LAST\n    LAST = (zbuf.copy(), idbuf.copy())\n" + old)
g2 = types.ModuleType("zeta.gpu_peek"); g2.__package__ = "zeta"; g2.__file__ = gpu.__file__
exec(compile(src, "gpu_peek", "exec"), g2.__dict__)
rng = np.random.default_rng(15)
def brick():
    t = np.zeros((32, 32), np.int64)
    for y in range(32):
        for x in range(32):
            c = y // 8; xo = (x + 8 * (c % 2)) % 32
            t[y, x] = 13 if (y % 8 == 7 or xo % 16 == 15) else 0
    tone = rng.integers(24, 32, (4, 2))
    for y in range(32):
        for x in range(32):
            if t[y, x] == 0:
                c = y // 8; t[y, x] = tone[c, ((x + 8 * (c % 2)) % 32) // 16] - (rng.random() < 0.12)
    return t
def paving():
    t = np.zeros((32, 32), np.int64); tone = rng.integers(25, 32, (2, 2))
    for y in range(32):
        for x in range(32):
            t[y, x] = 14 if (y % 16 == 15 or x % 16 == 15) else tone[y // 16, x // 16] - 2 * (rng.random() < 0.10)
    return t
def chain(t):
    out = [t]
    for _ in range(3): t = (t[0::2, 0::2] + t[1::2, 0::2] + t[0::2, 1::2] + t[1::2, 1::2] + 2) // 4; out.append(t)
    return out
PAGES = {"wall": chain(brick()), "floor": chain(paving())}
cart = cabinet.load_cart("build/tapes/20261126-024254.palace.zol")
m = cabinet.VirtualMachine(cart)
def rot(a, b, ang):
    th = 2 * math.pi * ang / 1024; return a * math.cos(th) - b * math.sin(th), a * math.sin(th) + b * math.cos(th)
big = lambda x: np.asarray(Image.fromarray(x).resize((spec.W * 3, spec.H * 3), Image.NEAREST))
for f in FR:
    d0 = [int(x) for x in np.load(f"{S}/light/dmem_{f}.npy")]
    d = list(d0); today = gpu.render(d, m._cram, m._tex)
    d = list(d0); d[spec.FOG_SHIFT] = 0; bare = g2.render(d, m._cram, m._tex); z16, idb = g2.LAST
    n = min(d0[spec.OL_BASE], spec.OL_MAX)
    fl = [d0[spec.OL_BASE + 1 + i * spec.OL_STRIDE + 5] for i in range(n)]
    mbs = [d0[spec.OL_BASE + 1 + i * spec.OL_STRIDE] for i in range(n)]
    # the town: every mesh in DMEM of more than one face that is not blended (the sky is one face; bodies are the cart's)
    town = np.array([False] + [not x & (spec.OBJ_CART | spec.OBJ_BLEND) and d0[mb + 1] > 1 for x, mb in zip(fl, mbs)] + [False] * 64)
    own = idb & 0x7F
    c5 = bare.astype(np.int64) >> 3
    mask = town[own] & (c5.max(axis=2) < 22)                            # (what burns keeps its own colour)
    s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
    cam = [s32(d0[c]) / 65536 for c in (spec.CAM_X, spec.CAM_Y, spec.CAM_Z)]
    yy, xx = np.mgrid[0:spec.H, 0:spec.W]
    vz = (z16 + 0.5) / 512; vx = (xx + 0.5 - spec.W / 2) * vz / spec.FOCAL; vy = -(yy + 0.5 - spec.H / 2) * vz / spec.FOCAL
    vx, vy = rot(vx, vy, d0[spec.CAM_ROLL] & 1023); vy, vz2 = rot(vy, vz, d0[spec.CAM_PITCH] & 1023); vx, vz2 = rot(vx, vz2, d0[spec.CAM_YAW] & 1023)
    P = np.stack([vx + cam[0], vy + cam[1], vz2 + cam[2]], 2)
    dx = np.zeros_like(P); dy = np.zeros_like(P)
    dx[:, 1:-1] = P[:, 2:] - P[:, :-2]; dy[1:-1] = P[2:] - P[:-2]
    nrm = np.abs(np.cross(dx, dy)); ax = nrm.argmax(axis=2)             # 0: faces x, 1: lies flat, 2: faces z
    u = np.where(ax == 0, P[..., 2], P[..., 0]); v = np.where(ax == 1, P[..., 2], P[..., 1])
    step = np.maximum(np.hypot(np.gradient(u, axis=1), np.gradient(v, axis=1)), np.hypot(np.gradient(u, axis=0), np.gradient(v, axis=0))) * 32
    lod = np.clip(np.ceil(np.log2(np.maximum(step, 1e-6))), 0, 3).astype(int)
    tex = np.zeros((spec.H, spec.W), np.int64)
    for L in range(4):
        w = 32 >> L
        ui = np.floor(u * w).astype(int) % w; vi = np.floor(-v * w).astype(int) % w
        tex = np.where(lod == L, np.where(ax == 1, PAGES["floor"][L][vi, ui], PAGES["wall"][L][vi, ui]), tex)
    fog = gpu.fog_of(d0); out = today.copy()
    for ch in range(3):
        t5 = ((tex + 1) * c5[..., ch]) >> 5                             # texel times the face's colour: OBJ_TINT's own rule
        if fog:
            f5, near, sh = fog; t = np.clip((z16 - near) >> sh, 0, 16); t5 = (t5 * (16 - t) + f5[ch] * t) >> 4
        out[..., ch][mask] = ((t5 << 3) | (t5 >> 2))[mask]
    px = int(mask.sum()); fpx = int((mask & (ax == 1)).sum())
    print(f"{f}: what lies flat is {fpx:,} pixels ({100 * fpx / mask.size:.0f}% of the glass): at 6 clocks {100 * 6 * fpx / 864000:.1f}% of the frame, at 2 {100 * 2 * fpx / 864000:.1f}%")
    print(f"{f}: {px:,} pixels of the glass textured ({100 * px / mask.size:.0f}%); at 6 clocks each {6 * px:,} = {100 * 6 * px / 864000:.1f}% of the frame, "
          f"at 2 (an affine sampler, supposed) {100 * 2 * px / 864000:.1f}%; flat they are {100 * px / 864000:.1f}%")
    a = np.asarray(gpu.grade(gpu.compose(today, list(d0)), d0), np.uint8); b = np.asarray(gpu.grade(gpu.compose(out, list(d0)), d0), np.uint8)
    gap = np.zeros((spec.H * 3, 12, 3), np.uint8)
    Image.fromarray(np.concatenate([big(a), gap, big(b)], 1)).save(f"{S}/light/tex_{f}.png")
    Image.fromarray(big(b)).save(f"{S}/light/tex_only_{f}.png")
