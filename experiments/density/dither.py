"""a mock, in a COPY of the law's fill (nothing in zeta/ is changed): the fog's blend is in sixteenths and its
four low bits are thrown away at the commit -- what the palace looks like if a 4x4 ordered pattern is added
before they go. python3 dither.py SCRATCH F..  (wants SCRATCH/light/dmem_F.npy from states.py)"""
import sys, types; sys.path.insert(0, ".")
import numpy as np
from PIL import Image
from zeta import gpu, spec, cabinet
S = sys.argv[1]; FR = [int(x) for x in sys.argv[2:]]
src = open(gpu.__file__).read()
old = "        return (c5 * (16 - t) + f5[ch] * t) >> 4\n"
assert src.count(old) == 1
src = src.replace(old, "        return (c5 * (16 - t) + f5[ch] * t + BAYER[yy[:, None] & 3, xx[None, :] & 3]) >> 4\n")
mock = types.ModuleType("zeta.gpu_dither"); mock.__package__ = "zeta"; mock.__file__ = gpu.__file__
mock.BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.int64)
exec(compile(src, "gpu_dither", "exec"), mock.__dict__)
cart = cabinet.load_cart("build/tapes/20261126-024254.palace.zol")
m = cabinet.VirtualMachine(cart)
def panel(g, d):
    d = list(d); fb = g.render(d, m._cram, m._tex)
    return np.asarray(gpu.grade(gpu.compose(fb, d), d), np.uint8)
for f in FR:
    d = [int(x) for x in np.load(f"{S}/light/dmem_{f}.npy")]
    a, b = panel(gpu, d), panel(mock, d)
    print(f, "pixels that differ:", int((a != b).any(axis=2).sum()), "of", spec.W * spec.H,
          "; colours on the glass:", len(np.unique(a.reshape(-1, 3), axis=0)), "->", len(np.unique(b.reshape(-1, 3), axis=0)))
    big = lambda x: np.asarray(Image.fromarray(x).resize((spec.W * 3, spec.H * 3), Image.NEAREST))
    gap = np.zeros((spec.H * 3, 12, 3), np.uint8)
    Image.fromarray(np.concatenate([big(a), gap, big(b)], 1)).save(f"{S}/light/dither_{f}.png")
    Image.fromarray(big(b)).save(f"{S}/light/dither_only_{f}.png")
