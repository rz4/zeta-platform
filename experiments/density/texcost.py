"""what the palace's town would cost TEXTURED, by the beats counted over the law's own fills (every pixel inside
a town face's edges pays, hidden or not, as the silicon has it): today's sampler at a level a span (6 a pixel +
5 a row) and the anchored one of texspan.py (1 a pixel + 15 a row), each as the EXTRA over the flat face it replaces.
python3 texcost.py SCRATCH F..   (wants SCRATCH/light/dmem_F.npy from states.py)"""
import sys; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet
S = sys.argv[1]; FR = [int(x) for x in sys.argv[2:]]
cart = cabinet.load_cart("build/tapes/20261126-024254.palace.zol")
m = cabinet.VirtualMachine(cart)
real = gpu._fill; T = {}; TOWN = set()
def fill(fb, zbuf, x0, y0, x1, y1, x2, y2, *a, **k):
    if (k.get("oid", 0) & 0x7F) in TOWN:
        lx = max(min(x0, x1, x2) >> spec.SUB, 0); hx = min(max(x0, x1, x2) >> spec.SUB, spec.W - 1)
        ly = max(min(y0, y1, y2) >> spec.SUB, 0); hy = min(max(y0, y1, y2) >> spec.SUB, spec.H - 1)
        if lx <= hx and ly <= hy:
            ys = ((np.arange(ly, hy + 1, dtype=np.int64) << spec.SUB) + spec.HALF)[:, None]
            xs = ((np.arange(lx, hx + 1, dtype=np.int64) << spec.SUB) + spec.HALF)[None, :]
            e0 = (x1 - x0) * (ys - y0) - (y1 - y0) * (xs - x0); e1 = (x2 - x1) * (ys - y1) - (y2 - y1) * (xs - x1); e2 = (x0 - x2) * (ys - y2) - (y0 - y2) * (xs - x2)
            c = ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
            T["cov"] += int(c.sum()); T["rows"] += int(c.any(axis=1).sum()); T["faces"] += 1
    return real(fb, zbuf, x0, y0, x1, y1, x2, y2, *a, **k)
gpu._fill = fill
F = 864000
for f in FR:
    d = [int(x) for x in np.load(f"{S}/light/dmem_{f}.npy")]
    n = min(d[spec.OL_BASE], spec.OL_MAX); TOWN.clear(); T.update(cov=0, rows=0, faces=0)
    for i in range(n):
        b = spec.OL_BASE + 1 + i * spec.OL_STRIDE
        if not d[b + 5] & (spec.OBJ_CART | spec.OBJ_BLEND) and d[d[b] + 1] > 1: TOWN.add(i + 1)
    gpu.render(d, m._cram, m._tex)
    cov, rows = T["cov"], T["rows"]
    print(f"{f}: the town's faces drawn {T['faces']:,}, their pixels inside the edges {cov:,} ({cov / 92160:.2f} glasses), rows {rows:,} ({cov / max(rows, 1):.0f} pixels a row); "
          f"textured today +{100 * (5 * cov + 5 * rows) / F:.1f} points of the frame; anchored +{100 * 15 * rows / F:.1f}")
