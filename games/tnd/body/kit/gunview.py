import sys, numpy as np
sys.path.insert(0, sys.path[0])
from PIL import Image, ImageDraw
import show_view
src, out = sys.argv[1], sys.argv[2]
z = np.load(f"{src}/boxer.npz"); F, C = z["F"], z["C"].astype(float); HR = z["HAND_R"]
def box(x0, x1, y0, y1, z0, z1, col):
    v = np.array([[x, y, zz] for x in (x0, x1) for y in (y0, y1) for zz in (z0, z1)], float)
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    T = []
    for a, b, c, d in q: T += [v[[a, b, c]], v[[a, c, d]]]
    return np.array(T), np.tile(np.array(col, float), (12, 1))
SL, FR = (40, 42, 50), (24, 24, 28)
parts = [box(-0.050, 0.170, -0.016, 0.016, 0.020, 0.058, SL), box(-0.036, 0.158, -0.014, 0.014, 0.000, 0.020, FR), box(-0.052, 0.006, -0.015, 0.015, -0.062, 0.000, FR),
         box(-0.070, -0.012, -0.015, 0.015, -0.124, -0.062, FR), box(0.006, 0.070, -0.008, 0.008, -0.046, -0.036, FR), box(0.060, 0.070, -0.008, 0.008, -0.036, 0.000, FR),
         box(-0.046, -0.034, -0.014, 0.014, 0.058, 0.067, (14, 14, 16)), box(0.150, 0.160, -0.005, 0.005, 0.058, 0.068, (255, 60, 40))]
GT = np.concatenate([p[0] for p in parts]); GC = np.concatenate([p[1] for p in parts]) * 2.2      # (lifted so it shows on the sheet)
V = z["V_gun"].astype(float)
cells = []
for i in (2, 4, 6, 8):
    hand = V[i][HR].mean(0) + np.array((0, 0, 0.05))
    T = np.concatenate([V[i][F], GT + hand]); Cc = np.concatenate([C, GC])
    for ang in (90, 35, 180):
        cells.append(show_view.view(T, Cc, ang, True, w=150, h=120, sc=150, zoff=0.95)[:, :])
rows = [np.concatenate(cells[k:k + 6], 1) for k in (0, 6)]
im = Image.fromarray(np.concatenate(rows, 0)); im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
ImageDraw.Draw(im).text((6, 4), "the standing shot at four moments: from his right, front-right, behind", fill=(245, 235, 215)); im.save(out)
