"""how many times is a face set up? The sequencer runs once a band (nine of 32 rows) and sets a face up again in
every band it touches. The law's own fills, counted: faces that reach the rasteriser, and the bands each spans.
python3 bands.py SCRATCH F..   (wants SCRATCH/light/dmem_F.npy from states.py)"""
import sys; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet
S = sys.argv[1]; FR = [int(x) for x in sys.argv[2:]]
cart = cabinet.load_cart("build/tapes/20261126-024254.palace.zol")
m = cabinet.VirtualMachine(cart)
real = gpu._fill; tally = []
def fill(fb, zbuf, x0, y0, x1, y1, x2, y2, *a, **k):
    lo = max(min(y0, y1, y2) >> spec.SUB, 0); hi = min(max(y0, y1, y2) >> spec.SUB, spec.H - 1)
    lx = max(min(x0, x1, x2) >> spec.SUB, 0); hx = min(max(x0, x1, x2) >> spec.SUB, spec.W - 1)
    if lo <= hi and lx <= hx and (len(a) > 7 and a[7] is not None or k.get("fog") is not None):
        tally.append((hi // spec.TILE_H) - (lo // spec.TILE_H) + 1)
    return real(fb, zbuf, x0, y0, x1, y1, x2, y2, *a, **k)
gpu._fill = fill
for f in FR:
    d = [int(x) for x in np.load(f"{S}/light/dmem_{f}.npy")]
    tally.clear(); gpu.render(d, m._cram, m._tex)
    t = np.array(tally)
    print(f"{f}: {len(t):,} faces reach the rasteriser; set up {int(t.sum()):,} times over the nine bands ({t.sum() / len(t):.2f} each); "
          f"in one band only {100 * (t == 1).mean():.0f}%, in four or more {100 * (t >= 4).mean():.0f}%")
