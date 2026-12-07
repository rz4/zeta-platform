"""strips of baked clips: clipview.py DIR OUT.png  clip:ang[:n] ...   (reads the baked files; draws them as the look sheets do)"""
import sys, numpy as np
sys.path.insert(0, sys.path[0])
from PIL import Image, ImageDraw
import show_view
src, out = sys.argv[1], sys.argv[2]
D = {}; F = C = None
for f in ("boxer", "acro", "react", "gunbody", "moves", "falls", "strafebody", "runlean", "kicks"):
    z = np.load(f"{src}/{f}.npz")
    if f == "boxer": F, C = z["F"], z["C"].astype(float)
    for k in z.files:
        if k.startswith("V_") and z[k].ndim == 3 and z[k].shape[1] > int(F.max()) - 1: D[k[2:]] = z[k]
ok = (F[:, 0] != F[:, 1])                       # (the markers' faces have no size)
F, C = F[ok], C[ok]
rows = []
for spec in sys.argv[3:]:
    p = spec.split(":"); clip, ang, n = p[0], float(p[1]), int(p[2]) if len(p) > 2 else 8
    V = D[clip].astype(float); idx = np.unique(np.round(np.linspace(0, len(V) - 1, n)).astype(int))
    cells = [show_view.view(V[i][F], C, ang, True, w=118, h=150, sc=92) for i in idx]
    row = np.concatenate(cells, 1); rows.append((f"{clip} ({len(V)} poses), from {'the front' if ang == 0 else 'his right' if ang == 90 else 'behind' if ang == 180 else 'his left' if ang == 270 else ang}", row))
W = max(r.shape[1] for _, r in rows); ims = []
for label, row in rows:
    row = np.concatenate([row, np.zeros((row.shape[0], W - row.shape[1], 3), np.uint8) + np.array((92, 30, 34), np.uint8)], 1)
    big = Image.fromarray(row).resize((W * 2, row.shape[0] * 2), Image.NEAREST); ImageDraw.Draw(big).text((6, 4), label, fill=(245, 235, 215)); ims.append(np.asarray(big))
Image.fromarray(np.concatenate(ims, 0)).save(out)
