"""Build the rest-pose low-poly male boxer WITH skin weights preserved."""
from psx import Rig
import numpy as np, pickle, trimesh, fast_simplification
from scipy.spatial import cKDTree

r = Rig('Xbot.glb')
m = 'mixamorig:'
r.prims = pickle.load(open('male_prims.pkl','rb'))
W0 = Rig('Xbot.glb').world_matrices()
jn = {k: r.g.nodes[j].name.replace(m,'') for k,j in enumerate(r.joints)}

# --- deltoid pass (same constants as build_male.py) ---
DELT_PEAK, DELT_FALL = 0.32, 0.11
out = []
for V,J,Wt,F in r.prims:
    V2 = V.copy()
    names_all = np.array([[jn[j] for j in row] for row in J])
    for side, sgn in [('Left',1),('Right',-1)]:
        sh = W0[r.names[f'{m}{side}Arm']][:3,3]
        w = np.zeros(len(V))
        for k in range(J.shape[1]):
            sel = (names_all[:,k]==f'{side}Arm')|(names_all[:,k]==f'{side}Shoulder')
            w[sel]+=Wt[sel,k]
        cand = w>0.01
        d = np.maximum(sgn*(V2[cand,0]-sh[0]),0)
        f = 1 + DELT_PEAK*w[cand]*np.exp(-d/DELT_FALL)
        up = (V2[cand,1]>sh[1]).astype(float)
        V2[cand,1] = sh[1] + (V2[cand,1]-sh[1])*(f+0.10*up*(f-1))
        V2[cand,2] = sh[2] + (V2[cand,2]-sh[2])*f
    out.append((V2,J,Wt,F))

# --- mitt pass ---
FINGERS = tuple(f'{f}{k}' for f in ['HandThumb','HandIndex','HandMiddle','HandRing','HandPinky'] for k in '1234')
finger_names = {f'{s}{f}' for s in ['Left','Right'] for f in FINGERS}
SHRINK = 0.45
prims = []
for V,J,Wt,F in out:
    V2 = V.copy()
    names_all = np.array([[jn[j] for j in row] for row in J])
    fw = np.zeros(len(V)); side_of = np.full(len(V),'',dtype=object)
    for k in range(J.shape[1]):
        col = names_all[:,k]
        isf = np.array([n in finger_names for n in col])
        fw += Wt[:,k]*isf
        for s in ['Left','Right']:
            iss = np.array([str(n).startswith(s) for n in col])
            side_of[iss&isf] = s
    for s,sgn in [('Left',1),('Right',-1)]:
        hp = W0[r.names[f'{m}{s}Hand']][:3,3] + np.array([sgn*0.07,0,0])
        sel = (fw>0.01)&(side_of==s)
        t = 1 - fw[sel]*(1-SHRINK)
        V2[sel] = hp + (V2[sel]-hp)*t[:,None]
    prims.append((V2,J,Wt,F))

# --- foot pass: collapse the segmented shoe into a PS1 wedge ---
# feet are load-bearing for the ground clamp, so we also FLATTEN the sole to a
# single plane: fewer tris AND a cleaner floor contact than a rounded shoe.
FOOTB = {f'{s}{b}' for s in ['Left','Right'] for b in ['Foot','ToeBase','Toe_End']}
TOEB  = {f'{s}{b}' for s in ['Left','Right'] for b in ['ToeBase','Toe_End']}
FOOT_SHRINK = 0.42      # toe detail pulled toward the foot axis
sole_y = min(p[0][:,1].min() for p in prims)
foot_prims = []
for V,J,Wt,F in prims:
    V2 = V.copy()
    names_all = np.array([[jn[j] for j in row] for row in J])
    fw = np.zeros(len(V)); tw = np.zeros(len(V)); side_of = np.full(len(V),'',dtype=object)
    for k in range(J.shape[1]):
        col = names_all[:,k]
        isf = np.array([n in FOOTB for n in col])
        ist = np.array([n in TOEB for n in col])
        fw += Wt[:,k]*isf; tw += Wt[:,k]*ist
        for s_ in ['Left','Right']:
            iss = np.array([str(n).startswith(s_) for n in col])
            side_of[iss & isf] = s_
    for s_ in ['Left','Right']:
        anchor = W0[r.names[f'{m}{s_}Foot']][:3,3]
        sel = (tw > 0.01) & (side_of == s_)
        if sel.any():
            t = 1 - tw[sel]*(1-FOOT_SHRINK)
            # shrink laterally and vertically toward the foot axis; keep length (z)
            V2[sel,0] = anchor[0] + (V2[sel,0]-anchor[0])*t
            V2[sel,1] = anchor[1] + (V2[sel,1]-anchor[1])*t
    # flatten the sole: anything near the floor with foot weight snaps to one plane
    sole = (fw > 0.25) & (V2[:,1] < sole_y + 0.035)
    V2[sole,1] = sole_y
    foot_prims.append((V2,J,Wt,F))
prims = foot_prims

# --- concatenate, decimate REST mesh, transfer weights nearest-vertex ---
V   = np.vstack([p[0] for p in prims])
J   = np.vstack([p[1] for p in prims]).astype(np.int32)
Wt  = np.vstack([p[2] for p in prims])
off, Fs = 0, []
for p in prims: Fs.append(p[3]+off); off += len(p[0])
F = np.vstack(Fs).astype(np.int32)



import sys
from scipy import ndimage
from skimage import measure
OUT, TARGET = sys.argv[1], int(sys.argv[2])
names_v = np.array([[jn[j] for j in row] for row in J])
def wsum(pred):
    w = np.zeros(len(V))
    for k in range(J.shape[1]):
        w += Wt[:, k] * np.array([pred(n) for n in names_v[:, k]])
    return w
PITCH = 0.006
lo, hi = V.min(0) - 0.12, V.max(0) + 0.16
shape = np.ceil((hi - lo) / PITCH).astype(int) + 1
occ = np.zeros(shape, bool)
for Vp, _, _, Fp in prims:
    m_ = trimesh.Trimesh(Vp, Fp, process=False)
    try:
        vg = m_.voxelized(PITCH).fill()
        pts = vg.points
    except Exception as e:
        pts = m_.sample(20000)
    ix = np.round((pts - lo) / PITCH).astype(int)
    ix = ix[((ix >= 0) & (ix < shape)).all(1)]
    occ[ix[:, 0], ix[:, 1], ix[:, 2]] = True
occ = ndimage.binary_closing(occ, iterations=3)          # the joints' gaps closed
occ = ndimage.binary_fill_holes(occ)
hips_ = W0[r.names[m + 'Hips']][:3, 3]
ix0 = int(round((0 - lo[0]) / PITCH)); iy1 = int(round((hips_[1] - 0.10 - lo[1]) / PITCH))
occ[ix0 - 2:ix0 + 3, :iy1, :] = False                  # (the legs are two: a slot between them, below the crotch)
# THE TRUNK, FILLED: the mannequin's waist is a ball joint -- an athlete's taper from the armpits to the hips
neck_ = W0[r.names[m + 'Neck']][:3, 3]; arm_ = W0[r.names[m + 'LeftArm']][:3, 3]
gx, gy, gz = np.meshgrid(*[lo[i] + PITCH * np.arange(shape[i]) for i in range(3)], indexing="ij")
ty = np.clip((gy - (hips_[1] - 0.02)) / (arm_[1] - 0.03 - (hips_[1] - 0.02)), 0, 1)
hw, hd = 0.135 + 0.055 * ty, 0.085 + 0.025 * ty
occ |= (gy > hips_[1] - 0.02) & (gy < arm_[1] - 0.03) & ((gx / hw) ** 2 + ((gz - 0.005) / hd) ** 2 < 1)
# THE HAIR: a ragged mass on the head -- crown, back, sides, a fringe forward over the brow
head = W0[r.names[m + 'Head']][:3, 3]; top = W0[r.names[m + 'HeadTop_End']][:3, 3]
hc = (head + top) / 2 + np.array([0, 0.035, -0.01]); hr = np.linalg.norm(top - head) * 0.5
rs = np.random.RandomState(11)
hair = np.zeros(shape, bool)
def blob(c, rad):
    global hair
    hair |= ((gx - c[0]) ** 2 + (gy - c[1]) ** 2 + (gz - c[2]) ** 2) < rad * rad
blob(hc + np.array([0, 0.03, -0.02]), hr * 1.32)        # the mass
for _ in range(26):                                        # tufts: up, back, sides
    d_ = rs.randn(3); d_[1] = abs(d_[1]) * 0.8 + 0.15; d_[2] -= 0.35; d_ /= np.linalg.norm(d_)
    blob(hc + d_ * hr * (1.15 + 0.35 * rs.rand()), hr * (0.34 + 0.26 * rs.rand()))
for x_ in (-0.05, -0.02, 0.01, 0.04, 0.065):               # the fringe, forward and down over the brow
    blob(hc + np.array([x_, 0.045 - 0.03 * rs.rand(), hr * (1.05 + 0.15 * rs.rand())]), hr * (0.3 + 0.12 * rs.rand()))
face_keep = (gz > hc[2] + hr * 0.25) & (gy < hc[1] + 0.012)   # the face itself stays bare
hair &= ~face_keep
hair &= gy > head[1] + 0.03                                 # not down the neck
hair[:] = False
occ &= gy < neck_[1] + 0.06                              # (the old head is kept: the fused body ends at the neck)
sm = ndimage.gaussian_filter((occ | hair).astype(np.float32), 1.3)
v_, f_, _, _ = measure.marching_cubes(sm, 0.5)
v_ = v_ * PITCH + lo
tm = trimesh.Trimesh(v_, f_, process=True)
parts = tm.split(only_watertight=False)
tm = max(parts, key=lambda c: len(c.faces))
print("fused: %d verts %d tris, %d part(s) dropped" % (len(tm.vertices), len(tm.faces), len(parts) - 1), flush=True)
hair_d = ndimage.binary_dilation(hair, iterations=2)
def is_hair(P):
    ix = np.clip(np.round((P - lo) / PITCH).astype(int), 0, shape - 1)
    return hair_d[ix[:, 0], ix[:, 1], ix[:, 2]] & ~occ[ix[:, 0], ix[:, 1], ix[:, 2]] | (hair[ix[:, 0], ix[:, 1], ix[:, 2]] & (P[:, 1] > hc[1] + 0.01))
# THE BUDGET GOES UP: the reducer spends triangles by size, so the body is made larger where they are wanted (the
# shoulders, the arms, the head and hair) for the reduction, and put back after
def gain(y):
    return 1.0 + 0.8 * np.clip((y - (hips_[1] + 0.05)) / 0.2, 0, 1) + 0.9 * np.clip((y - (arm_[1] - 0.16)) / 0.08, 0, 1)
ys = np.linspace(lo[1], hi[1], 2000); cum = np.concatenate([[0], np.cumsum(gain(ys[:-1]) * np.diff(ys))])
def warp(P):
    g = gain(P[:, 1]); Q = P.copy(); Q[:, 0] *= g; Q[:, 2] *= g; Q[:, 1] = np.interp(P[:, 1], ys, cum); return Q
def unwarp(Q):
    y = np.interp(Q[:, 1], cum, ys); g = gain(y); P = Q.copy(); P[:, 1] = y; P[:, 0] /= g; P[:, 2] /= g; return P
v2, f2 = fast_simplification.simplify(warp(np.asarray(tm.vertices)).astype(np.float32), tm.faces.astype(np.int32), 1 - 6000 / len(tm.faces), agg=3)
for agg_ in (3, 5, 7, 9):
    if len(f2) <= TARGET * 1.03: break
    v2, f2 = fast_simplification.simplify(v2, f2, 1 - TARGET / len(f2), agg=agg_)
    print('  agg', agg_, len(f2), flush=True)
v2 = unwarp(np.asarray(v2, float))
dm = trimesh.Trimesh(v2, f2, process=True)
dm.update_faces(dm.nondegenerate_faces(height=1e-4)); dm.remove_unreferenced_vertices()
v2, f2 = np.array(dm.vertices), np.array(dm.faces)
# THE BINDING: each vertex from its eight nearest on the full body, then EASED over the mesh's own edges in the
# shoulder's band, so the arm's pull fades across the armpit and the back instead of stopping at a line
nJ = int(J.max()) + 1
tree = cKDTree(V); dist, idx = tree.query(v2, k=8); ww = 1.0 / (dist + 2e-3)
dense = np.zeros((len(v2), nJ))
for k in range(8):
    for c in range(J.shape[1]):
        np.add.at(dense, (np.arange(len(v2)), J[idx[:, k], c]), ww[:, k] * Wt[idx[:, k], c])
dense /= dense.sum(1, keepdims=True)
nb = [set() for _ in range(len(v2))]
for a_, b_, c_ in f2:
    nb[a_] |= {b_, c_}; nb[b_] |= {a_, c_}; nb[c_] |= {a_, b_}
band = (v2[:, 1] > arm_[1] - 0.22) & (np.abs(v2[:, 0]) < abs(arm_[0]) + 0.16)
for _ in range(int(sys.argv[3]) if len(sys.argv) > 3 else 3):
    new_ = dense.copy()
    for i in np.where(band)[0]:
        new_[i] = 0.5 * dense[i] + 0.5 * dense[list(nb[i])].mean(0)
    dense = new_
order = np.argsort(-dense, 1)[:, :4]
J2 = order.astype(np.int32); W2 = np.take_along_axis(dense, order, 1); W2 /= W2.sum(1, keepdims=True)
# colours, a face at a time
cen = v2[f2].mean(1)
_, ni = tree.query(cen)
def fw(pred):
    return wsum(pred)[ni]
foot = fw(lambda n: any(k in n for k in ("Foot", "Toe")))
leg = fw(lambda n: ("UpLeg" in n) or (n.endswith("Leg")) or n == "Hips")
spine = fw(lambda n: n.startswith("Spine"))
arm = fw(lambda n: any(k in n for k in ("Arm", "Hand", "Shoulder")))
neck = W0[r.names[m + 'Neck']][:3, 3]; hips = W0[r.names[m + 'Hips']][:3, 3]
sh = abs(W0[r.names[m + 'LeftArm']][:3, 3][0])
SKIN, TANK, TROU, SHOE, HAIR = (196, 148, 110), (27, 27, 32), (34, 33, 40), (15, 15, 16), (50, 32, 21)
C2 = np.tile(np.array(SKIN), (len(f2), 1))
ax, ay = np.abs(cen[:, 0]), cen[:, 1]
vx_, vy_ = np.abs(v2[:, 0])[f2], v2[:, 1][f2]
trunk = ((vx_ < abs(arm_[0]) + 0.02).sum(1) >= 2) & (ay > hips[1]) & (ay < neck[1] + 0.035) & (vy_.min(1) < arm_[1] + 0.03)
scoop = (ay > neck[1] - 0.085 + 0.5 * ax) & (ax < 0.075)                       # the neckline, front and back
bare = (ay > arm_[1] + 0.0) & (ax > abs(arm_[0]) * 0.7)                    # the shoulder caps are bare
C2[trunk & ~scoop & ~bare] = TANK
C2[(ay <= hips[1] + 0.03) & (ax < 0.3)] = TROU
C2[(leg > 0.5) & (ay < hips[1] + 0.06)] = TROU
C2[foot > 0.5] = SHOE
# THE OLD HEAD, KEPT (the player: "just keep the old head"): the part of the present fighter that holds his crown
ref = np.load(__import__("os").environ.get("TND_ARCHIVE", "../archive/TND") + "/src/zeta/virtual/assets/boxer_skeleton.npz")
rV, rF, rJ, rW = ref["V"], ref["F"], ref["J"], ref["W"]
par = list(range(len(rV)))
def root(a):
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
for a_, b_, c_ in rF:
    par[root(a_)] = root(b_); par[root(b_)] = root(c_)
comp = np.array([root(i) for i in range(len(rV))])
hv = np.where(comp == comp[int(np.argmax(rV[:, 1]))])[0]
hf = rF[np.isin(rF, hv).all(1)]
remap = -np.ones(len(rV), int); remap[hv] = np.arange(len(hv)) + len(v2)
NH = len(hf)
v2 = np.vstack([v2, rV[hv]]); f2 = np.vstack([f2, remap[hf]]); J2 = np.vstack([J2, rJ[hv]]).astype(np.int32); W2 = np.vstack([W2, rW[hv]])
C2 = np.vstack([C2, np.tile(np.array(SKIN), (NH, 1))])
print("old head: %d verts %d faces, from y %.2f" % (len(hv), NH, rV[hv][:, 1].min()))
np.savez(OUT, V=v2, F=f2, J=J2, W=W2, C=C2.astype(np.uint8), NH=NH)
import collections
print("tier: %d verts %d tris; parts %d; colours %s; weight NN max %.3f" % (len(v2), len(f2), len(trimesh.Trimesh(v2, f2, process=False).split(only_watertight=False)), dict(collections.Counter(map(tuple, C2))), float(dist[:, 0].max())))
print("arm", arm_.round(3), "neck", neck.round(3), "hips", hips.round(3), "head", head.round(3))
box = (ay > hips[1]) & (ay < neck[1] + 0.035)
print("faces between hips and neck", box.sum(), "with ax<arm", (box & (ax < abs(arm_[0]) + 0.005)).sum(), "scoop", (trunk & scoop).sum(), "bare", (trunk & bare).sum(), "trou overwrote", ((ay <= hips[1] + 0.03) & trunk).sum(), ((leg > 0.5) & (ay < hips[1] + 0.06) & trunk).sum(), "hair", (is_hair(cen) & trunk).sum())
