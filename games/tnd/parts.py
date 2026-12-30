"""TND_PARTS (experiment; the law's figures, zeta/spec.py FIGURES_ON): the player's body as RIGID PARTS. His designed body (build/him/out/him_d7.npz) is
subdivided by Loop's rule and cut by half (upper, lower: the game's own two halves) and by skeleton part; each (half, part) is one
paged object, stored once. A pose is, for every part, a whole object record (6 words: mesh, place, turns, flags) with the part flag,
fitted to the game's baked pose. The records of pose k stand in the far memory at POSE + k * STRIDE: the upper half's, then the lower's.
The game lists, for each half, one FIGURE record (flags bit 10: zeta/spec.py OBJ_FIGURE) whose data words give that half's count of parts
and where its part records stand in the far memory.
    build(...) -> a namespace; the far memory's words are returned as {far address: [words]} (not yet loaded by the cart itself)"""
import sys, math, os
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import partlib as gchost, partlib as him, partlib as rigid
STEP = 2 * math.pi / 1024; OBJ_PART = 1 << 11; SCALE = 0.824
PAGE0 = int(os.environ.get('TND_PARTS_SLOT', 8))
def chip_rot(y, p, r):
    cy, sy, cp, sp, cr, sr = math.cos(y), math.sin(y), math.cos(p), math.sin(p), math.cos(r), math.sin(r)
    return np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
def angles(R):
    p = math.asin(max(-1, min(1, -R[1, 2]))); r = math.atan2(R[1, 0], R[1, 1]); y = math.atan2(-R[0, 2], R[2, 2]); return [int(round(v / STEP)) & 1023 for v in (y, p, r)]
class NS: pass
def build(root, d, seqs, clip_of, halves, to_zeta, levels=1, flags=OBJ_PART | 128):
    z = np.load(Path(root) / 'build/him/out/him_d7.npz'); V0 = z['V'].astype(float) * SCALE; F = z['F'].astype(int); J = z['J'].astype(int); nb = J.max() + 1
    W = np.zeros((len(V0), nb)); np.add.at(W, (np.arange(len(V0))[:, None].repeat(4, 1), J), z['W'].astype(float)); W /= W.sum(1, keepdims=True)
    S, F2, par = him.loop(len(V0), F)
    for _ in range(levels - 1): S_, F2, p2 = him.loop(S.shape[0], F2); S = S_ @ S; par = par[p2]
    fine0 = S @ V0; Wf = S @ W; dom = Wf.argmax(1); top = Wf.max(1)
    fpart = np.array([np.bincount(dom[f], weights=top[f], minlength=nb).argmax() for f in F2])
    fhalf = np.where(np.asarray(halves[0][0])[par], 0, 1); assert (np.asarray(halves[0][0]) ^ np.asarray(halves[1][0])).all(), 'the two halves do not share out the faces'
    col = np.asarray(d['S_idle'][0]).astype(np.int64); cw = ((col[:, 0] << 16) | (col[:, 1] << 8) | col[:, 2])[par]
    rest = to_zeta(fine0); far = {}; slot = PAGE0; groups = []                         # (half, bone, descriptor, middle in the body's own frame)
    def put(pages):
        nonlocal slot
        a = slot
        for w in pages: far[slot << 10] = [int(x) & 0xffffffff for x in w]; slot += 1
        return 0xA7000000 | len(pages) << 16 | a
    body = put(gchost.page_words(np.array([[-0.001, -9.0, 0], [0.001, -9.0, 0], [0, -9.0, 0.001]]), np.array([[0, 1, 2]]), None, fw=[0]))    # (a body draws nothing of its own: a speck far under the floor)
    for h in (0, 1):
        for b in sorted(set(int(x) for x in np.unique(fpart[fhalf == h]))):
            fs = [i for i in range(len(F2)) if fhalf[i] == h and (fpart[i] == b or b in dom[F2[i]])]
            ids = np.unique(F2[fs]); ix = {int(v): j for j, v in enumerate(ids)}; Fb = np.array([[ix[int(v)] for v in F2[i]] for i in fs])
            pg = gchost.patches(Fb, 3); sp = float(os.environ.get('TND_PARTS_SPLIT', 0))
            if sp and len(pg) == 1:               # (Astra's Frontier 57: a short first page, so the loader fetches the second while the first is worked;
                cut = max(1, min(len(Fb) - 1, int(round(sp * len(Fb)))))   #  on his real body a quarter to a third saved 2.4% of a frame)
                od_ = list(pg[0][1])                 # (the one page's own face order kept: an edge two faces share goes to the earlier)
                pg = [(sorted({int(q) for i in od_[:cut] for q in Fb[i]}), od_[:cut]), (sorted({int(q) for i in od_[cut:] for q in Fb[i]}), od_[cut:])]
            groups.append((h, b, put(gchost.page_words(rest[ids], Fb, None, fw=cw[fs], pg=pg)), fine0[ids].mean(0)))
    POSE = slot << 10                                   # (the pose records stand straight after the pages: one image, loaded in runs)
    n_up = sum(1 for g in groups if g[0] == 0); n_lo = len(groups) - n_up; stride = 6 * len(groups); k = 0; V0z = to_zeta(V0); worst = 0.0
    for s in seqs:
        for V in d['V_' + clip_of.get(s, s)]:
            Vz = to_zeta(np.asarray(V, float)); rec = []; fit = {}
            for h, b, desc, mid in groups:
                if b not in fit: fit[b] = rigid.kabsch(V0z, Vz, W[:, b])
                R, t = fit[b]; y, p, r = angles(R); Rq = chip_rot(y * STEP, p * STEP, r * STEP); m = to_zeta(mid[None])[0]; tq = R @ m + t - Rq @ m
                worst = max(worst, float(np.abs(Rq - R).max())); rec += [desc] + [int(round(v * 65536)) & 0xffffffff for v in tq] + [y | p << 10 | r << 20, flags]
            far[POSE + k * stride] = rec; k += 1
    o = NS(); o.far = far; o.body = body; o.n = (n_up, n_lo); o.stride = stride; o.pose = POSE; o.poses = k; o.pages = slot - PAGE0; o.faces = len(F2); o.far0 = PAGE0 << 10
    o.image = [w for a in sorted(far) for w in far[a]]; assert len(o.image) == POSE + k * stride - o.far0
    print(f"parts: {len(groups)} objects ({n_up} upper, {n_lo} lower), {o.faces} faces in {o.pages} pages from far slot {PAGE0}; {k} poses x {stride} words at far {POSE:#x}..{POSE + k * stride:#x}; worst turn rounding {worst:.4f}")
    return o
