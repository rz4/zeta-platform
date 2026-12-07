import sys, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
import importlib.resources
from PIL import Image, ImageDraw
out = sys.argv[-1]
path = importlib.resources.files("zeta.virtual.assets") / "boxer_skeleton.npz"

def posed(tier):
    d = np.load(path); skel = {k: d[k] for k in d.files}
    mine = None
    if tier != "ref":
        t = np.load(tier)
        skel.update(V=t["V"], F=t["F"], J=t["J"], W=t["W"], C=t["C"].copy())
        mine = t["C"]; NH = int(t["NH"]) if "NH" in t.files else 0
    skel["_n_body"] = len(skel["V"])
    nf = len(skel["F"])
    bm._augment_silhouette(skel)
    if mine is not None:
        hc_ = np.asarray(skel["C"][nf - NH:nf]).copy()
        skel["C"][:nf] = mine
        hairy = (np.abs(hc_.astype(int) - np.array((196, 148, 110))).sum(1) > 30)
        hc_[hairy] = (62, 40, 24)                              # (dark brown)
        skel["C"][nf - NH:nf] = hc_
    bm._SKEL = skel
    G = bm._guard_pose_dict()
    res = {}
    for name, fn in (("guard", lambda: bm._pose_and_skin(G, np.zeros(3), None)), ("jab", lambda: bm.move_mesh("jab", 0.45)),
                     ("run", lambda: bm.run_mesh(0.25))):
        faces, cols = fn()
        T = np.asarray(faces).reshape(-1, 3, 3)
        base = np.asarray(skel["C"], float)[:len(T)] if len(skel["C"]) >= len(T) else np.asarray(cols, float)
        res[name] = (T, base if mine is not None else np.asarray(skel["C"], float)[:len(T)])
    return res, nf

def view(T, C, ang, two_tone, w=110, h=150, sc=92):
    a = np.radians(ang); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]
    cen = T.mean(1); n *= np.sign((n * (cen - cen.mean(0))).sum(1) + 1e-9)[:, None] if False else 1
    key = n @ np.array((0.2, 0.3, 0.93))
    if two_tone:
        dark = (C.sum(1) < 150)[:, None]
        col = np.where((key > 0.15)[:, None], C, C * np.where(dark, 0.5, 0.6))
    else:
        col = C * (0.72 + 0.4 * np.clip(key, -0.5, 1))[:, None]
    P = T @ R.T
    p = np.radians(14); Rp = np.array([[np.cos(p), 0, np.sin(p)], [0, 1, 0], [-np.sin(p), 0, np.cos(p)]])
    P = P @ Rp.T
    im = Image.new("RGB", (w, h), (92, 30, 34)); dr = ImageDraw.Draw(im)
    dr.rectangle((0, h - 40, w, h), fill=(58, 44, 58))
    mk = Image.new("L", (w, h), 0); dm = ImageDraw.Draw(mk)
    for i in np.argsort(P.mean(1)[:, 0]):
        pts = [(w / 2 + sc * q[1], h - 12 - sc * q[2]) for q in P[i]]
        c = tuple(int(v) for v in np.clip(col[i], 0, 255))
        dr.polygon(pts, fill=c, outline=c); dm.polygon(pts, fill=255, outline=255)
    A = np.asarray(im).copy(); M = np.asarray(mk) > 0
    e = np.zeros_like(M); e[:, 1:] |= M[:, 1:] != M[:, :-1]; e[1:, :] |= M[1:, :] != M[:-1, :]
    A[e] = 0
    return A

sheets = []
for tier, label, tt in ((("ref", "now", False),) + tuple((t, l, True) for t, l in zip(sys.argv[1:-1:2], sys.argv[2:-1:2]))):
    res, nf = posed(tier)
    g, j, r_ = res["guard"], res["jab"], res["run"]
    fwd = 0
    cells = [view(*g, a, tt) for a in (0, 40, 140, 180)] + [view(*j, 20, tt), view(*r_, 0, tt)]
    row = np.concatenate(cells, 1)
    big = Image.fromarray(row).resize((row.shape[1] * 3, row.shape[0] * 3), Image.NEAREST)
    ImageDraw.Draw(big).text((6, 4), f"{label}: {nf} triangles", fill=(240, 230, 210))
    sheets.append(np.asarray(big))
Image.fromarray(np.concatenate(sheets, 0)).save(out)
