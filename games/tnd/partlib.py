"""what games/tnd/parts.py needs and the game did not have: pages for a mesh, Loop's subdivision, a rigid fit.
(Written in the lab, 2026-12; copied here whole so the game builds from the repository alone.)"""
import numpy as np
import scipy.sparse as sp

def patches(F, nv_cost, cap=255):
    """faces -> patches that fit a 1,024-word page: grown by whichever neighbour brings the fewest new corners.
    nv_cost: words a corner (3 flat, 4 with a colour, uv or normal word)"""
    byv = {}
    for i, f in enumerate(F):
        for q in f: byv.setdefault(int(q), []).append(i)
    free = set(range(len(F))); out = []; seed = 0
    while free:
        while seed not in free: seed += 1
        cur = []; ids = set(); edge = {seed}
        while True:
            if not edge:
                if not free or 1 + nv_cost * (len(ids) + 3) + 2 * (len(cur) + 1) > 1023 or len(ids) + 3 > cap: break
                edge = {min(free)}
            i = min(edge, key=lambda j: (sum(int(q) not in ids for q in F[j]), j)); new = sum(int(q) not in ids for q in F[i])
            if 1 + nv_cost * (len(ids) + new) + 2 * (len(cur) + 1) > 1023 or len(cur) == 511 or len(ids) + new > cap: break
            edge.discard(i); free.discard(i); cur.append(i); ids.update(int(q) for q in F[i])
            for q in F[i]:
                for j in byv[int(q)]:
                    if j in free: edge.add(j)
        out.append((sorted(ids), cur))
    return out

def page_words(P, F, vw=None, fw=None, pg=None):
    """P positions (world units), F faces, vw a word per corner (colour 0xRRGGBB, u|v<<8, or a normal) or None for flat,
    fw a word per face (colour, tint, alpha). -> list of 1,024-word pages"""
    P = np.asarray(P, float); F = np.asarray(F, int); nvc = 3 if vw is None else 4
    fw = np.zeros(len(F), np.int64) if fw is None else np.asarray(fw, np.int64)
    pg = patches(F, nvc) if pg is None else pg; out = []
    for ids, cur in pg:
        ix = {v: j for j, v in enumerate(ids)}; q = np.round(P[ids] * 65536).astype(np.int64) & 0xffffffff
        w = [len(ids) | len(cur) << 9 | 511 << 18] + q.ravel().tolist() + ([] if vw is None else [int(vw[v]) & 0xffffffff for v in ids])
        w += [x for i in cur for x in (ix[int(F[i][0])] | ix[int(F[i][1])] << 10 | ix[int(F[i][2])] << 20, int(fw[i]) & 0xffffffff)]
        assert len(w) <= 1024, len(w); out.append(w + [0] * (1024 - len(w)))
    return out

def loop(nv, F):
    """-> (S: fine corners from coarse, as a sparse matrix; fine faces; parent face of each fine face)"""
    F = np.asarray(F, int); E = {}; 
    for fi, (a, b, c) in enumerate(F):
        for u, v, w in ((a, b, c), (b, c, a), (c, a, b)): E.setdefault((min(u, v), max(u, v)), []).append(w)
    eid = {e: nv + i for i, e in enumerate(E)}; rows, cols, vals = [], [], []
    def add(r, c, v): rows.append(r); cols.append(c); vals.append(v)
    nb = {i: set() for i in range(nv)}; bnd = {i: [] for i in range(nv)}
    for (u, v), opp in E.items():
        nb[u].add(v); nb[v].add(u)
        if len(opp) == 2: add(eid[(u, v)], u, .375); add(eid[(u, v)], v, .375); add(eid[(u, v)], opp[0], .125); add(eid[(u, v)], opp[1], .125)
        else: add(eid[(u, v)], u, .5); add(eid[(u, v)], v, .5); bnd[u].append(v); bnd[v].append(u)
    for i in range(nv):
        if len(bnd[i]) == 2: add(i, i, .75); add(i, bnd[i][0], .125); add(i, bnd[i][1], .125)
        elif bnd[i] or not nb[i]: add(i, i, 1.0)
        else:
            n = len(nb[i]); beta = (0.625 - (0.375 + 0.25 * np.cos(2 * np.pi / n)) ** 2) / n; add(i, i, 1 - n * beta)
            for j in nb[i]: add(i, j, beta)
    S = sp.csr_matrix((vals, (rows, cols)), shape=(nv + len(E), nv)); F2 = []; par = []
    for fi, (a, b, c) in enumerate(F):
        ab, bc, ca = eid[(min(a, b), max(a, b))], eid[(min(b, c), max(b, c))], eid[(min(c, a), max(c, a))]
        F2 += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]; par += [fi] * 4
    return S, np.array(F2), np.array(par)

def kabsch(A, B, w):
    """the rotation R and shift t with R @ a + t nearest b, weights w"""
    w = w / w.sum(); ca = (A * w[:, None]).sum(0); cb = (B * w[:, None]).sum(0); H = ((A - ca) * w[:, None]).T @ (B - cb)
    U, S, Vt = np.linalg.svd(H); d = np.sign(np.linalg.det(Vt.T @ U.T)); R = Vt.T @ np.diag([1, 1, d]) @ U.T; return R, cb - R @ ca

