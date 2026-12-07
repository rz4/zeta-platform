import sys, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
from PIL import Image, ImageDraw
import audit2, poses2, show_view
mode, tier, out = sys.argv[1], (sys.argv[2] if sys.argv[2] != "ref" else None), sys.argv[3]
skel, M = audit2.load(tier)
if tier:
    t = np.load(tier); nf = len(t["F"]); NH = int(t["NH"]); hc = np.asarray(skel["C"][nf - NH:nf]).copy()
    skel["C"][:nf] = t["C"]; hairy = np.abs(hc.astype(int) - np.array((196, 148, 110))).sum(1) > 30; hc[hairy] = (62, 40, 24); skel["C"][nf - NH:nf] = hc
if mode == "new": poses2.install(skel, M)
C = np.asarray(skel["C"], float)
def cell(faces, ang):
    T = np.asarray(faces).reshape(-1, 3, 3); return show_view.view(T, C[:len(T)], ang, True, w=118, h=150, sc=92)
rows = []
g = bm._pose_and_skin(bm._guard_pose_dict(), np.zeros(3), None)[0]
rows.append(("guard: from behind, three-quarter, his left side, the front", [cell(g, a) for a in (0, 40, 90, 180)] + [cell(g, 270)]))
for mv in ("jab", "cross"):
    for ang, nm in ((90, "from his left side"), (0, "from behind")):
        rows.append((mv + ", " + nm, [cell(bm.move_mesh(mv, tt)[0], ang) for tt in (0.0, 0.14, 0.22, 0.30, 0.46, 0.62, 0.74, 0.9)]))
W = max(sum(c.shape[1] for c in cs) for _, cs in rows)
ims = []
for label, cs in rows:
    row = np.concatenate(cs, 1); pad = np.zeros((row.shape[0], W - row.shape[1], 3), np.uint8) + np.array((92, 30, 34), np.uint8)
    big = Image.fromarray(np.concatenate([row, pad], 1)).resize((W * 2, row.shape[0] * 2), Image.NEAREST)
    ImageDraw.Draw(big).text((6, 4), ("NOW  " if mode == "old" else "NEW  ") + label, fill=(245, 235, 215))
    ims.append(np.asarray(big))
np.save(out, np.array(ims, dtype=object), allow_pickle=True)
