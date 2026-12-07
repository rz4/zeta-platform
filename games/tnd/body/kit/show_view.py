import numpy as np
from PIL import Image, ImageDraw
def view(T, C, ang, two_tone, w=110, h=150, sc=92, zoff=0.0):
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
        pts = [(w / 2 + sc * q[1], h - 12 - sc * (q[2] - zoff)) for q in P[i]]
        c = tuple(int(v) for v in np.clip(col[i], 0, 255))
        dr.polygon(pts, fill=c, outline=c); dm.polygon(pts, fill=255, outline=255)
    A = np.asarray(im).copy(); M = np.asarray(mk) > 0
    e = np.zeros_like(M); e[:, 1:] |= M[:, 1:] != M[:, :-1]; e[1:, :] |= M[1:, :] != M[:-1, :]
    A[e] = 0
    return A

