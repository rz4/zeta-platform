import sys, numpy as np
sys.path.insert(0, sys.path[0])
from PIL import Image, ImageDraw
import show_view
src, out = sys.argv[1], sys.argv[2]
z = np.load(f"{src}/boxer.npz"); F, C = z["F"], z["C"].astype(float)
ok = F[:, 0] != F[:, 1]; F, C = F[ok], C[ok]
gb = np.load(f"{src}/gunbody.npz")
rows = []
for name, V, idx in (("standing shot, locked out", z["V_gun"], 6), ("aimed stand (ga_gun)", gb["V_ga_gun"], 60), ("run with the gun, out", gb["V_gb_run"], 4 * 16 + 3), ("guard, for comparison", z["V_idle"], 0)):
    idx = min(idx, len(V) - 1)
    cells = [show_view.view(V[idx].astype(float)[F], C, a, True, w=170, h=150, sc=190, zoff=0.92) for a in (270, 315, 225, 180, 0)]
    rows.append((name, np.concatenate(cells, 1)))
ims = []
for label, row in rows:
    big = Image.fromarray(row).resize((row.shape[1] * 2, row.shape[0] * 2), Image.NEAREST); ImageDraw.Draw(big).text((6, 4), label + ": from his left, front-left, behind-left, behind, front", fill=(245, 235, 215)); ims.append(np.asarray(big))
Image.fromarray(np.concatenate(ims, 0)).save(out)
