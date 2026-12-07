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



import collections
print("prims", [(len(p[0]), len(p[3])) for p in prims])
tm = trimesh.Trimesh(V, F, process=True); tm.merge_vertices(digits_vertex=3)
parts = tm.split(only_watertight=False)
print("full: %d verts %d tris, %d connected parts, watertight %d" % (len(tm.vertices), len(tm.faces), len(parts), sum(p.is_watertight for p in parts)))
names_v = np.array([[jn[j] for j in row] for row in J])
tree = cKDTree(V)
for p in sorted(parts, key=lambda p: -p.centroid[1]):
    _, i = tree.query(p.vertices); dom = collections.Counter(names_v[i, Wt[i].argmax(1)]).most_common(2)
    print("%5d tris  centre %s  size %s  wt %s  %s" % (len(p.faces), p.centroid.round(2), (p.bounds[1]-p.bounds[0]).round(2), p.is_watertight, dom))
