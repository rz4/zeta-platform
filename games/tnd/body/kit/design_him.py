"""HIM, DESIGNED: rings of vertices on anatomical landmarks along each bone, skinned to the game's own skeleton.
Lean and cut (the player: "somewhere in between think brad pit from fightclub"); the old head kept."""
from psx import Rig
import numpy as np, sys
OUT = sys.argv[1]
r = Rig('Xbot.glb'); m = 'mixamorig:'
W0 = r.world_matrices()
jn = {k: r.g.nodes[j].name.replace(m, '') for k, j in enumerate(r.joints)}
JK = {v: k for k, v in jn.items()}
P = lambda n: W0[r.names[m + n]][:3, 3].copy()
SKIN, TANK, TROU, SHOE = (196, 148, 110), (30, 30, 36), (44, 42, 52), (15, 15, 16)
# (the player, 2026-12-06: "he's also the right muscular just too much volume need to reduce by just a bit": every limb's
#  girth and the trunk's are taken down 6%; his lengths, his joints and the neck's top ring are as they were)
VOL = 0.94
V, F, C, WJ = [], [], [], []          # WJ: a dict bone -> weight, a vertex

def ring(c, ax1, ax2, radii, w):
    """a ring about c in the plane (ax1, ax2): radii[k] at angle 2 pi k / n from ax1 toward ax2"""
    n = len(radii); i0 = len(V)
    radii = [x * VOL for x in radii]
    for k, rad in enumerate(radii):
        a = 2 * np.pi * k / n
        V.append(c + rad * (np.cos(a) * ax1 + np.sin(a) * ax2)); WJ.append(dict(w))
    return list(range(i0, i0 + n))

def band(r0, r1, col):
    n = len(r0)
    for k in range(n):
        a, b, c_, d = r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]
        cc = col(k) if callable(col) else col
        F.append((a, b, c_)); C.append(cc); F.append((a, c_, d)); C.append(cc)

def cap(rg, col, flip=False):
    c = np.mean([V[i] for i in rg], 0); i = len(V); V.append(c); WJ.append(dict(WJ[rg[0]]))
    n = len(rg)
    for k in range(n):
        F.append((rg[(k + 1) % n], rg[k], i) if not flip else (rg[k], rg[(k + 1) % n], i)); C.append(col)

def prof(n, base, **g):
    """radii round a ring: base, times a gain toward named directions (each a (angle in degrees, gain) lobe)"""
    out = []
    for k in range(n):
        a = 360.0 * k / n; s = 1.0
        for ang, gain in g.values():
            d = abs((a - ang + 180) % 360 - 180)
            s += (gain - 1.0) * max(0.0, np.cos(np.radians(min(d, 90)))) ** 1.5
        out.append(base * s)
    return out

X, Y, Z = np.eye(3)
hips, neck, head = P('Hips'), P('Neck'), P('Head')
spj = [("Hips", hips[1]), ("Spine", P('Spine')[1]), ("Spine1", P('Spine1')[1]), ("Spine2", P('Spine2')[1]), ("Neck", neck[1])]

def spine_w(y):
    if y <= spj[0][1]: return {"Hips": 1.0}
    for (a, ya), (b, yb) in zip(spj, spj[1:]):
        if y <= yb:
            t = (y - ya) / (yb - ya); return {a: 1 - t, b: t}
    return {"Neck": 1.0}

def broaden(y):                      # (the pose generator broadens the trunk at shoulder height: designed as it will be seen)
    return 1.0 + 0.16 * np.exp(-(((y * 0.779) - 1.16) / 0.14) ** 2)

# ---- THE TRUNK: ten rings of ten, front at 0, his left at 90, the back at 180 ----
arm_y = P('LeftArm')[1]
NT = 10
def trunk_ring(y, a, b, zc=0.0, **g):
    rad = prof(NT, 1.0, **g)
    i0 = len(V); w = spine_w(y)
    for k in range(NT):
        th = 2 * np.pi * k / NT
        vt = VOL if y < 1.55 else 1.0
        V.append(np.array([vt * a * np.sin(th) * rad[k] / broaden(y), y, zc + vt * b * np.cos(th) * rad[k]])); WJ.append(dict(w))
    return list(range(i0, i0 + NT))
T = [trunk_ring(0.925, .112, .104, -0.010, gl=(144, 1.07), gr=(216, 1.07)),
     trunk_ring(0.995, .150, .110, -0.010, gl=(144, 1.10), gr=(216, 1.10), cleft=(180, 1.03)),          # two rounded cheeks, not a point
     trunk_ring(1.065, .146, .104, -0.006, gl=(144, 1.07), gr=(216, 1.07)),
     trunk_ring(1.155, .146, .091, 0.004, spine=(180, 0.92), abs_=(0, 1.04)),                              # the waist
     trunk_ring(1.245, .158, .100, 0.008, spine=(180, 0.84), abs_=(0, 1.06), serl=(70, 1.05), serr=(290, 1.05)),              # the ribs' foot
     trunk_ring(1.325, .196, .116, 0.006, spine=(180, 0.80), latl=(115, 1.22), latr=(245, 1.22), pl=(36, 1.07), pr=(324, 1.07), st=(0, 1.04)),   # the lats flare
     trunk_ring(1.392, .208, .124, 0.010, spine=(180, 0.80), pl=(36, 1.13), pr=(324, 1.13), st=(0, 1.08), latl=(130, 1.18), latr=(230, 1.18)),   # a broad plate across the chest
     trunk_ring(1.448, .180, .108, 0.004, pl=(36, 1.09), pr=(324, 1.09), st=(0, 1.06), trap=(180, 1.22)),                 # the shoulder line
     trunk_ring(1.502, .122, .074, -0.024, trap=(180, 1.36)),                             # the traps to the neck
     trunk_ring(1.565, .060, .060, -0.012)]
ty = [0.925, 0.995, 1.065, 1.155, 1.245, 1.325, 1.392, 1.448, 1.502, 1.565]
cap(T[0], TROU)
for i in range(len(T) - 1):
    y0, y1 = ty[i], ty[i + 1]
    def col(k, y0=y0, y1=y1):
        mid = (y0 + y1) / 2
        if mid < 1.07: return TROU
        ang = 360.0 * (k + 0.5) / NT; front_back = min(abs((ang + 180) % 360 - 180), abs(ang - 180))
        if mid > 1.53: return SKIN                                   # the neck, over a crew collar
        return TANK
    band(T[i], T[i + 1], col)
# (no cap on the neck: the head sits on it)

# ---- AN ARM: one skin from the deltoid's cap to the fist; six round, up at 0, front at 90, under at 180, back at 270 ----
def arm(side):
    sg = 1.0 if side == "Left" else -1.0
    S_, E_, Wr = P(side + 'Arm'), P(side + 'ForeArm'), P(side + 'Hand')
    a1 = (E_ - S_) / np.linalg.norm(E_ - S_); a2 = (Wr - E_) / np.linalg.norm(Wr - E_)
    L1, L2 = np.linalg.norm(E_ - S_), np.linalg.norm(Wr - E_)
    up, fr = Y, Z
    A, FA, H, SH = side + "Arm", side + "ForeArm", side + "Hand", side + "Shoulder"
    n = 6
    st = [(S_ - 0.22 * L1 * a1, prof(n, .062, up=(0, 1.25)), {A: .6, SH: .4}),
          (S_ + 0.00 * L1 * a1, prof(n, .086, up=(0, 1.30), fr=(90, 1.20), bk=(270, 1.20), un=(180, .74)), {A: .85, SH: .15}),
          (S_ + 0.20 * L1 * a1, prof(n, .092, up=(0, 1.28), fr=(90, 1.24), bk=(270, 1.26), un=(180, .72)), {A: 1}),   # the deltoid's peak
          (S_ + 0.44 * L1 * a1, prof(n, .056, up=(0, 0.92), fr=(90, 1.22), bk=(270, 1.55)), {A: 1}),                   # its insertion; the triceps' head
          (S_ + 0.64 * L1 * a1, prof(n, .060, fr=(90, 1.62), bk=(270, 1.22), up=(0, 0.92)), {A: 1}),                                 # the biceps' belly
          (E_ + 0.00 * L2 * a2, prof(n, .038, bk=(270, 1.18)), {A: .5, FA: .5}),                                       # the elbow
          (E_ + 0.20 * L2 * a2, prof(n, .064, up=(0, 1.32), fr=(90, 1.16)), {FA: .9, A: .1}),                          # the forearm's belly
          (E_ + 0.55 * L2 * a2, prof(n, .046, up=(0, 1.10)), {FA: 1}),
          (E_ + 0.92 * L2 * a2, prof(n, .032, fr=(90, 1.12), bk=(270, 1.12)), {FA: .6, H: .4}),                        # the wrist, flat
          (Wr + 0.035 * a2, prof(n, .058, fr=(90, 1.12), bk=(270, 1.12)), {H: 1}),                                     # the fist
          (Wr + 0.130 * a2, prof(n, .030), {H: 1})]
    rs = [ring(c, up, fr * sg, rad, w) for c, rad, w in st]
    f0 = len(F)
    cap(rs[0], TANK)
    for i_, (q0, q1) in enumerate(zip(rs, rs[1:])): band(q0, q1, TANK if i_ < 3 else SKIN)     # (the sleeve: to the deltoid's insertion)
    cap(rs[-1], SKIN, flip=True)
    return f0

# ---- A LEG: hip to ankle, six round: front at 0, outside at 90, back at 180, inside at 270; and a shoe ----
def leg(side):
    sg = 1.0 if side == "Left" else -1.0
    H_, K_, A_ = P(side + 'UpLeg'), P(side + 'Leg'), P(side + 'Foot')
    a1 = (K_ - H_) / np.linalg.norm(K_ - H_); a2 = (A_ - K_) / np.linalg.norm(A_ - K_)
    L1, L2 = np.linalg.norm(K_ - H_), np.linalg.norm(A_ - K_)
    U, L, Ft = side + "UpLeg", side + "Leg", side + "Foot"
    n = 6; out = X * sg
    st = [(H_ - 0.10 * L1 * a1, prof(n, .078), {U: .6, "Hips": .4}),
          (H_ + 0.10 * L1 * a1, prof(n, .090, o=(90, 1.05), b=(180, 1.22)), {U: .9, "Hips": .1}),
          (H_ + 0.42 * L1 * a1, prof(n, .094, f=(0, 1.40), o=(90, 1.20), b=(180, 1.20)), {U: 1}),     # the quads' sweep
          (H_ + 0.80 * L1 * a1, prof(n, .066, f=(0, 1.18), i=(270, 1.34), o=(90, 1.06)), {U: .85, L: .15}),         # the teardrop
          (K_, prof(n, .050, f=(0, 1.08)), {U: .5, L: .5}),                                           # the knee
          (K_ + 0.26 * L2 * a2, prof(n, .064, b=(180, 1.70), f=(0, .88), o=(90, 1.18), i=(270, 1.10)), {L: .95, U: .05}),   # the calf
          (A_ + 0.02 * a2, prof(n, .036), {L: .6, Ft: .4})]
    rs = [ring(c, Z, out, rad, w) for c, rad, w in st]
    cap(rs[0], TROU)
    for q0, q1 in zip(rs, rs[1:]): band(q0, q1, TROU)
    cap(rs[-1], TROU, flip=True)
    # the shoe: a wedge, heel to toe, its sole flat
    toe = P(side + 'ToeBase'); i0 = len(V)
    hw = 0.052
    for (dz, top, wj) in ((-0.065, 0.082, {Ft: 1}), (0.185, 0.042, {side + "ToeBase": .6, Ft: .4})):
        for dx in (-hw, hw):
            for yy in (0.0, top):
                V.append(np.array([A_[0] + dx * (0.85 if dz > 0.15 else 1), yy, A_[2] + dz])); WJ.append(dict(wj))
    q = lambda s, dxi, yi: i0 + 4 * s + 2 * dxi + yi
    for (a, b, c_, d) in ((q(0, 0, 1), q(0, 1, 1), q(1, 1, 1), q(1, 0, 1)), (q(0, 1, 0), q(0, 0, 0), q(1, 0, 0), q(1, 1, 0)),
                          (q(0, 0, 0), q(0, 0, 1), q(1, 0, 1), q(1, 0, 0)), (q(0, 1, 1), q(0, 1, 0), q(1, 1, 0), q(1, 1, 1)),
                          (q(0, 0, 0), q(0, 1, 0), q(0, 1, 1), q(0, 0, 1)), (q(1, 1, 0), q(1, 0, 0), q(1, 0, 1), q(1, 1, 1))):
        F.append((a, b, c_)); C.append(SHOE); F.append((a, c_, d)); C.append(SHOE)

# ---- THE HOLSTER AND THE PISTOL'S GRIP, on his right hip (the player: "would be cool if the gun was on hip and reaches for
# it and returns it back"): a holster on the belt, canted forward, and the grip standing out of it. The grip's vertices
# are named (GRIP): a clip with the gun in his hand draws them shut inside the holster.
def box(x0, x1, y0, y1, z0, z1, col, w, shear=0.0, top=True, bottom=True):
    i0 = len(V)
    for x in (x0, x1):
        for y in (y0, y1):
            for z in (z0, z1):
                V.append(np.array([x, y, z + shear * (y - y0)])); WJ.append(dict(w))
    v = lambda a, b, c_: i0 + 4 * a + 2 * b + c_
    quads = [(v(0, 0, 0), v(0, 0, 1), v(0, 1, 1), v(0, 1, 0)), (v(1, 0, 0), v(1, 1, 0), v(1, 1, 1), v(1, 0, 1)),
             (v(0, 0, 0), v(0, 1, 0), v(1, 1, 0), v(1, 0, 0)), (v(0, 0, 1), v(1, 0, 1), v(1, 1, 1), v(0, 1, 1))]
    if bottom: quads.append((v(0, 0, 0), v(1, 0, 0), v(1, 0, 1), v(0, 0, 1)))
    if top: quads.append((v(0, 1, 0), v(0, 1, 1), v(1, 1, 1), v(1, 1, 0)))
    for a, b, c_, d in quads:
        F.append((a, b, c_)); C.append(col); F.append((a, c_, d)); C.append(col)
    return list(range(i0, i0 + 8))
hx = -(0.150 + 0.004)                                   # the hip's side, his right
box(hx - 0.040, hx, 0.905, 1.035, -0.045, 0.030, (16, 16, 18), {"Hips": 1.0}, shear=-0.12, top=False)
GRIP = box(hx - 0.034, hx - 0.006, 1.035, 1.105, -0.085, -0.035, (52, 54, 62), {"Hips": 1.0}, shear=-0.30, bottom=False)
parts = [(0, None)]
for s in ("Left", "Right"):
    arm(s)
for s in ("Left", "Right"):
    leg(s)
V = np.array(V); F = np.array(F, int); C = np.array(C, np.uint8)
# every part's faces turned outward (by its own centre)
import collections
par = list(range(len(V)))
def root(a):
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
for a, b, c_ in F:
    par[root(a)] = root(b); par[root(b)] = root(c_)
comp = np.array([root(i) for i in range(len(V))])
for cid in set(comp):
    fs = np.where(comp[F[:, 0]] == cid)[0]
    t = V[F[fs]]; vol = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum()
    cen = V[comp == cid].mean(0); t = t - cen
    vol = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum()
    if vol < 0: F[fs] = F[fs][:, ::-1]
J = np.zeros((len(V), 4), np.int32); W = np.zeros((len(V), 4))
for i, w in enumerate(WJ):
    it = sorted(w.items(), key=lambda kv: -kv[1])[:4]
    for k, (nme, val) in enumerate(it):
        J[i, k], W[i, k] = JK[nme], val
W /= W.sum(1, keepdims=True)
NB = len(F)
# THE OLD HEAD, KEPT
ref = np.load(__import__("os").environ.get("TND_ARCHIVE", "../archive/TND") + "/src/zeta/virtual/assets/boxer_skeleton.npz")
rV, rF, rJ, rW = ref["V"], ref["F"], ref["J"], ref["W"]
par = list(range(len(rV)))
for a, b, c_ in rF:
    par[root(a)] = root(b); par[root(b)] = root(c_)
rc = np.array([root(i) for i in range(len(rV))])
hv = np.where(rc == rc[int(np.argmax(rV[:, 1]))])[0]
hf = rF[np.isin(rF, hv).all(1)]
remap = -np.ones(len(rV), int); remap[hv] = np.arange(len(hv)) + len(V)
V = np.vstack([V, rV[hv]]); F = np.vstack([F, remap[hf]]); J = np.vstack([J, rJ[hv]]).astype(np.int32); W = np.vstack([W, rW[hv]])
C = np.vstack([C, np.tile(np.array(SKIN, np.uint8), (len(hf), 1))])
sh_w = 2 * (abs(P('LeftArm')[0]) + .092 * 1.28); wa_w = 2 * .146; hip_w = 2 * (abs(P('LeftUpLeg')[0]) + .090 * 1.05); ch_w = 2 * .208
sc = np.pi * (sh_w / 2 + .125); wc = np.pi * (.146 + .091)
print("round the shoulders %.2f m, round the waist %.2f m: %.3f" % (sc, wc, sc / wc))
print("widths, arms down: shoulders %.3f, chest %.3f, waist %.3f, hips %.3f; shoulders:waist %.2f, chest:waist %.2f, shoulders:hips %.2f" % (sh_w, ch_w, wa_w, hip_w, sh_w / wa_w, ch_w / wa_w, sh_w / hip_w))
HAND_R = np.array([i for i, w in enumerate(WJ) if w.get("RightHand", 0) > 0.99])
np.savez(OUT, V=V, F=F, J=J, W=W, C=C, NH=len(hf), HAND_R=HAND_R, GRIP=np.array(GRIP), HOLSTER_TOP=np.array((hx - 0.020, 1.03, -0.03)))
print("designed: %d verts %d tris (%d the old head's); colours %s" % (len(V), len(F), len(hf), dict(collections.Counter(map(tuple, C.tolist())))))
