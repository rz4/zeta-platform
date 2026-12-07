import sys, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
import importlib.resources
d = np.load(importlib.resources.files("zeta.virtual.assets") / "boxer_skeleton.npz"); skel = {k: d[k] for k in d.files}
t = np.load(sys.argv[1]); skel.update(V=t["V"], F=t["F"], J=t["J"], W=t["W"], C=t["C"].copy()); skel["_n_body"] = len(skel["V"])
bm._augment_silhouette(skel); bm._SKEL = skel
names = [str(n).replace("mixamorig:", "") for n in skel["names"]]; joints = list(skel["joints"])
J, W, F = skel["J"], skel["W"], skel["F"]
def wt(name):
    k = joints.index(names.index(name)); return (W * (J == k)).sum(1)
def grp(*conds):
    m = np.ones(len(J), bool)
    for c in conds: m &= c
    assert m.any(); return m
G = {}
for s in ("Left", "Right"):
    G[s + "fist"] = grp(wt(s + "Hand") > 0.9)
    G[s + "elbow"] = grp(wt(s + "Arm") > 0.4, wt(s + "ForeArm") > 0.4)
    G[s + "shoulder"] = grp(wt(s + "Arm") > 0.8, wt(s + "Shoulder") > 0.1)
    G[s + "hip"] = grp(wt(s + "UpLeg") > 0.5, wt("Hips") > 0.05)
    G[s + "knee"] = grp(wt(s + "UpLeg") > 0.4, wt(s + "Leg") > 0.4)
    G[s + "ankle"] = grp(wt(s + "Leg") > 0.5, wt(s + "Foot") > 0.3)
    ft = wt(s + "Foot") + wt(s + "ToeBase") > 0.95
    G[s + "foot"] = ft
G["head"] = grp(wt("Head") > 0.5); G["pelvis"] = grp(wt("Hips") > 0.9)
def verts(faces):
    Vt = np.zeros((len(J), 3)); Vt[F.reshape(-1)] = np.asarray(faces).reshape(-1, 3); return Vt
def pts(faces):
    Vt = verts(faces); P = {k: Vt[m].mean(0) for k, m in G.items()}
    for s in ("Left", "Right"):
        fv = Vt[G[s + "foot"]]; P[s + "heel_z"] = fv[fv[:, 2] < fv[:, 2].min() + 0.03][:, 2].min()
        ax = fv[np.argmax(fv @ P["fwd"])] - fv[np.argmin(fv @ P["fwd"])] if "fwd" in P else None
        lo = fv[fv[:, 2] < fv[:, 2].min() + 0.02]
        # heel = the sole's rearmost, toe its foremost (along the foot's own long axis)
        c = lo.mean(0); u, s_, vh = np.linalg.svd(lo[:, :2] - c[:2]); a = vh[0]
        e0, e1 = lo[np.argmin((lo[:, :2] - c[:2]) @ a)], lo[np.argmax((lo[:, :2] - c[:2]) @ a)]
        P[s + "foot_axis"] = a; P[s + "foot_ends"] = (e0, e1)
    return P, Vt
def ang(a, b, c):
    u, v = a - b, c - b; return np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
def yaw(l, r):
    d_ = l - r; return np.degrees(np.arctan2(d_[0], d_[1]))        # 0 square to +x; + = left side forward
faces, _ = bm._pose_and_skin(bm._guard_pose_dict(), np.zeros(3), None)
P0, V0 = pts(faces)
fwd = P0["Leftfoot"] - P0["Rightfoot"]; fwd[2] = 0
print("GUARD (orthodox: left leads). forward = +x? lead foot ahead of rear by %.2f in x, %.2f in y" % (fwd[0], fwd[1]))
H = V0[:, 2].max()
feet_len, feet_wid = abs(fwd[0]), abs(fwd[1]); shw = np.linalg.norm(P0["Leftshoulder"] - P0["Rightshoulder"])
print("  height %.2f; stance length %.2f, width %.2f (shoulder width %.2f): length %.2f x shoulders, width %.2f x" % (H, feet_len, feet_wid, shw, feet_len / shw, feet_wid / shw))
for s in ("Left", "Right"):
    print("  %s knee %.0f deg (180 = straight), elbow %.0f deg, fist height %.2f (head %.2f, shoulder %.2f), fist ahead of head %.2f, heel %.3f off the floor" % (
        s, ang(P0[s + "hip"], P0[s + "knee"], P0[s + "ankle"]), ang(P0[s + "shoulder"], P0[s + "elbow"], P0[s + "fist"]), P0[s + "fist"][2], P0["head"][2], P0[s + "shoulder"][2],
        P0[s + "fist"][0] - P0["head"][0], P0[s + "heel_z"] - V0[:, 2].min()))
print("  hips' yaw %.0f deg, shoulders' yaw %.0f deg (0 = square on; + = left side forward)" % (yaw(P0["Lefthip"], P0["Righthip"]), yaw(P0["Leftshoulder"], P0["Rightshoulder"])))
mid = (P0["Leftfoot"] + P0["Rightfoot"]) / 2
print("  pelvis over the feet: %.0f%% of the way from rear foot to lead foot; head %.2f ahead of pelvis" % (100 * ((P0["pelvis"] - P0["Rightfoot"])[:2] @ fwd[:2]) / (fwd[:2] @ fwd[:2]), P0["head"][0] - P0["pelvis"][0]))
for mv, arm_ in (("jab", "Left"), ("cross", "Right"), ("lead_hook", "Left"), ("rear_uppercut", "Right"), ("special", "Right")):
    other = "Right" if arm_ == "Left" else "Left"
    rows = []
    for tt in np.linspace(0, 1, 25):
        faces, _ = bm.move_mesh(mv, float(tt)); P, Vt = pts(faces)
        rows.append((tt, yaw(P["Lefthip"], P["Righthip"]), yaw(P["Leftshoulder"], P["Rightshoulder"]), P[arm_ + "fist"].copy(), ang(P[arm_ + "shoulder"], P[arm_ + "elbow"], P[arm_ + "fist"]),
                     np.linalg.norm(P[other + "fist"] - P["head"]), P["Rightheel_z"] - Vt[:, 2].min(), 100 * ((P["pelvis"] - P["Rightfoot"])[:2] @ fwd[:2]) / (fwd[:2] @ fwd[:2]),
                     P["head"].copy(), P[arm_ + "shoulder"].copy(), ang(P["Righthip"], P["Rightknee"], P["Rightankle"]), ang(P["Lefthip"], P["Leftknee"], P["Leftankle"]), P["pelvis"][2]))
    R = rows; fx = np.array([r[3] for r in R]); reach = np.linalg.norm(fx - fx[0], axis=1); ie = int(np.argmax(reach))
    hy, sy = np.array([r[1] for r in R]), np.array([r[2] for r in R])
    dh, ds, dfist = np.abs(np.gradient(hy)), np.abs(np.gradient(sy)), np.linalg.norm(np.gradient(fx, axis=0), axis=1)
    r = R[ie]
    print("%s (%s hand): furthest at t=%.2f" % (mv.upper(), arm_.lower(), r[0]))
    print("  fist travels %.2f; at the end: elbow %.0f deg, fist height %.2f (own head %.2f, shoulder %.2f)" % (reach[ie], r[4], r[3][2], r[8][2], r[9][2]))
    print("  hips turn %.0f deg, shoulders %.0f deg (from the guard); fastest hips t=%.2f, shoulders t=%.2f, fist t=%.2f" % (hy[ie] - hy[0], sy[ie] - sy[0], R[int(np.argmax(dh[:ie + 1]))][0], R[int(np.argmax(ds[:ie + 1]))][0], R[int(np.argmax(dfist[:ie + 1]))][0]))
    print("  other hand %.2f from the head (guard %.2f); rear heel %.3f up (guard %.3f); pelvis %.0f%% toward the lead foot (guard %.0f%%); head moves %.2f fwd, %.2f sideways, %.2f down" % (
        r[5], R[0][5], r[6], R[0][6], r[7], R[0][7], r[8][0] - R[0][8][0], r[8][1] - R[0][8][1], R[0][8][2] - r[8][2]))
    print("  knees at the end: rear %.0f, lead %.0f (start %.0f, %.0f); pelvis height %+.3f; lowest pelvis %+.3f at t=%.2f" % (r[10], r[11], R[0][10], R[0][11], r[12] - R[0][12], min(x[12] for x in R) - R[0][12], R[int(np.argmin([x[12] for x in R]))][0]))
