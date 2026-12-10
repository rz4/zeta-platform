#!/usr/bin/env python3
# TND_BRIDGE: TWO-POSE IN-BETWEENS, BAKED ON THE RIG, FOR THE BIGGEST CLIP CHANGES (swarm poses-2, top 3 pairs).
# His tape 20261209-153238, drawn pose by drawn pose: the dive's end into the handspring popped 1.81 of his 1.39
# height in one frame, 7.5 times a minute; the handspring back into the dive 1.94, 3.4 a minute; the stride into
# the left leap and into the dive 0.75-1.5, 6.5 a minute together. No clip he has closes those gaps.
#
# For each pair (A = the pose he leaves, B = the pose he enters) this bakes two NEW poses at 1/3 and 2/3 of the way,
# on the archive's own skeleton and his designed body's own skin (build/him/out/him_d7.npz: J, W):
#   - every bone's transform is FITTED to A's and B's own vertices (a weighted similarity, rest -> posed);
#   - the root's place is lerped, every bone's LOCAL turn (to its parent) is slerped, every bone's offset from its
#     parent is lerped in the parent's frame (so a limb keeps its length through the turn), FK down the tree;
#   - the in-between is skinned with his weights, and what the fit could not say at A and B (his smoothing, the
#     reach of a hand) is carried across linearly, so the bridge ends exactly on his own two poses.
# His clips, his mesh and his weights are untouched: the bridges are their own file, bridge.npz, in the body folder
# given (never build/him: a private copy).
#
#   python3 games/tnd/tools/tnd_bridge.py BODY_DIR [TIER] [SKELETON]
#
# Clips written (archive axes, as every body file): V_br_ds/S_br_ds (dive end -> spring 0, 2 poses);
# V_br_sd (spring k -> dive 12, k = 0..13: 2 poses each); V_br_rl (stride k -> left leap 0, k = 0..15);
# V_br_rd (stride k -> dive 1, k = 0..15). Pose 2k is 1/3, 2k+1 is 2/3.
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
BODY = Path(sys.argv[1])
TIER = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "build" / "him" / "out" / "him_d7.npz"
SKEL = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT.parent.parent / "archive" / "TND" / "src" / "zeta" / "virtual" / "assets" / "boxer_skeleton.npz"
if not SKEL.exists():
    SKEL = Path("/home/dingosquid42/Workspace/limit/archive/TND/src/zeta/virtual/assets/boxer_skeleton.npz")
TS = (1.0 / 3.0, 2.0 / 3.0)

# the clips as gen_tnd draws them in the palace (its _Bake order: the first file that has a clip wins)
ORDER = ("moves", "gunbody", "react", "acro", "boxer", "falls", "strafebody", "runlean", "kicks")
_files = [np.load(BODY / f"{n}.npz") for n in ORDER]


def clip(name):
    for f in _files:
        if "V_" + name in f.files:
            return np.asarray(f["V_" + name], float), np.asarray(f["S_" + name])
    raise KeyError(name)


sk = np.load(SKEL)
tier = np.load(TIER)
J, W = np.asarray(tier["J"]), np.asarray(tier["W"], float)
REST = np.asarray(tier["V"], float)
joints = [int(j) for j in sk["joints"]]
parent_node = [int(p) for p in sk["parent"]]
rj = np.array([np.linalg.inv(m)[:3, 3] for m in sk["ibm"]])          # rest joint places (skin joint order)
NJ = len(joints)
used = sorted(set(J[W > 0].tolist()))


def par(k):
    """the nearest USED ancestor of skin joint k (None at the root)"""
    n = parent_node[joints[k]]
    while n >= 0:
        if n in joints and joints.index(n) in used:
            return joints.index(n)
        n = parent_node[n]
    return None


PAR = {k: par(k) for k in used}
TOPO = []
while len(TOPO) < len(used):
    for k in used:
        if k not in TOPO and (PAR[k] is None or PAR[k] in TOPO):
            TOPO.append(k)
ROOTJ = [k for k in used if PAR[k] is None]
assert len(ROOTJ) == 1, ROOTJ
# per joint, the skin weight of every vertex
WJ = np.zeros((len(REST), NJ))
for c in range(J.shape[1]):
    np.add.at(WJ, (np.arange(len(REST)), J[:, c]), W[:, c])


def umeyama(X, Y, w):
    """weighted similarity Y ~ s R X + t"""
    w = w / w.sum()
    mx, my = w @ X, w @ Y
    Xc, Yc = X - mx, Y - my
    S = (Yc * w[:, None]).T @ Xc
    U, D, Vt = np.linalg.svd(S)
    E = np.eye(3)
    if np.linalg.det(U @ Vt) < 0:
        E[2, 2] = -1
    R = U @ E @ Vt
    var = (w * (Xc ** 2).sum(1)).sum()
    s = float(np.trace(np.diag(D) @ E) / var)
    return s, R, my - s * R @ mx


def fit(V):
    """every used bone's similarity, rest -> this pose; a bone with too few of its own vertices takes its parent's turn"""
    out = {}
    for k in TOPO:
        m = WJ[:, k] > 0.3
        if m.sum() >= 4:
            s, R, t = umeyama(REST[m], V[m], WJ[m, k] ** 2)
        else:
            s, R, _ = out[PAR[k]]
            pj = out[PAR[k]]
            p = pj[0] * pj[1] @ rj[k] + pj[2]          # the parent's transform carries the joint
            t = p - s * R @ rj[k]
        out[k] = (s, R, t)
    pos = {k: out[k][0] * out[k][1] @ rj[k] + out[k][2] for k in TOPO}
    return out, pos


def skin(T, pos):
    V = np.zeros_like(REST)
    for k in used:
        s, R, _ = T[k]
        V += WJ[:, k:k + 1] * (s * (REST - rj[k]) @ R.T + pos[k])
    return V


def q_of(R):
    w = np.sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = np.sqrt(max(0.0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2
    y = np.sqrt(max(0.0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2
    z = np.sqrt(max(0.0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2
    x = np.copysign(x, R[2, 1] - R[1, 2]); y = np.copysign(y, R[0, 2] - R[2, 0]); z = np.copysign(z, R[1, 0] - R[0, 1])
    q = np.array((w, x, y, z)); return q / np.linalg.norm(q)


def R_of(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(Ra, Rb, t):
    a, b = q_of(Ra), q_of(Rb)
    if a @ b < 0:
        b = -b
    d = float(np.clip(a @ b, -1, 1))
    if d > 0.9995:
        q = a + t * (b - a)
    else:
        th = np.arccos(d)
        q = (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.sin(th)
    return R_of(q / np.linalg.norm(q))


def local(T, pos):
    """each bone's turn and offset in its parent's frame"""
    L, E = {}, {}
    for k in TOPO:
        p = PAR[k]
        if p is None:
            L[k], E[k] = T[k][1], pos[k]
        else:
            Rp = T[p][1]
            L[k], E[k] = Rp.T @ T[k][1], Rp.T @ (pos[k] - pos[p])
    return L, E


def tween(VA, VB, t):
    TA, PA = fit(VA)
    TB, PB = fit(VB)
    LA, EA = local(TA, PA)
    LB, EB = local(TB, PB)
    T, pos = {}, {}
    for k in TOPO:
        p = PAR[k]
        s = TA[k][0] + (TB[k][0] - TA[k][0]) * t
        if p is None:
            R = slerp(LA[k], LB[k], t)
            pos[k] = EA[k] + (EB[k] - EA[k]) * t
        else:
            Rp = T[p][1]
            R = Rp @ slerp(LA[k], LB[k], t)
            pos[k] = pos[p] + Rp @ (EA[k] + (EB[k] - EA[k]) * t)
        T[k] = (s, R, None)
    resA = VA - skin(TA, PA)
    resB = VB - skin(TB, PB)
    return skin(T, pos) + (1 - t) * resA + t * resB, float(np.abs(resA).max()), float(np.abs(resB).max())


def bridge(VA, SA, VB, SB):
    Vs, Ss, res = [], [], 0.0
    for t in TS:
        V, ra, rb = tween(VA, VB, t)
        Vs.append(V)
        Ss.append(np.clip(np.round(SA.astype(float) * (1 - t) + SB.astype(float) * t), 0, 255).astype(SA.dtype))
        res = max(res, ra, rb)
    return Vs, Ss, res


def jump(a, b):
    return float(np.linalg.norm(a - b, axis=1).max())


if __name__ == "__main__":
    # (the palace is drawn as layer 13 draws: gen_tnd's _PARK_CLIPS -- the run's stride is park_run, the long jump
    #  the dive park_dive, the left leap park_leap_l)
    run_V, run_S = clip("park_run")
    long_V, long_S = clip("park_dive")
    spr_V, spr_S = clip("mv_spring")
    lpl_V, lpl_S = clip("park_leap_l")
    PAIRS = {
        "br_ds": [(long_V[12], long_S[12], spr_V[0], spr_S[0])],
        "br_sd": [(spr_V[k], spr_S[k], long_V[12], long_S[12]) for k in range(len(spr_V))],
        "br_rl": [(run_V[k], run_S[k], lpl_V[0], lpl_S[0]) for k in range(len(run_V))],
        "br_rd": [(run_V[k], run_S[k], long_V[1], long_S[1]) for k in range(len(run_V))],
    }
    out, worst = {}, 0.0
    for name, pairs in PAIRS.items():
        Vs, Ss = [], []
        for k, (VA, SA, VB, SB) in enumerate(pairs):
            v, s, res = bridge(VA, SA, VB, SB)
            worst = max(worst, res)
            Vs += v; Ss += s
            steps = [jump(VA, v[0]), jump(v[0], v[1]), jump(v[1], VB)]
            print(f"{name}[{k:2d}] direct {jump(VA, VB):.2f} -> steps {steps[0]:.2f} {steps[1]:.2f} {steps[2]:.2f}  fit residual {res:.3f}")
        out["V_" + name], out["S_" + name] = np.stack(Vs), np.stack(Ss)
    # THE METHOD'S OWN CHECK: the in-between of his stride k and k+2 at 1/2, against his own k+1
    e_rig, e_lin = [], []
    for k in range(len(run_V)):
        a, b, m = run_V[k], run_V[(k + 2) % len(run_V)], run_V[(k + 1) % len(run_V)]
        v, _, _ = tween(a, b, 0.5)
        e_rig.append(jump(v, m)); e_lin.append(jump((a + b) / 2, m))
    print(f"check: stride k..k+2 at 1/2 vs his k+1: rig max {max(e_rig):.3f} mean {np.mean(e_rig):.3f}; "
          f"plain vertex lerp max {max(e_lin):.3f} mean {np.mean(e_lin):.3f}")
    print(f"worst fit residual carried {worst:.3f}")
    np.savez_compressed(BODY / "bridge.npz", **out)
    print("wrote", BODY / "bridge.npz", {k: v.shape for k, v in out.items() if k[0] == "V"})
