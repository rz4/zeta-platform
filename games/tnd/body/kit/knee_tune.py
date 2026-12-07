"""the guard's knees (the player, 2026-12-06: "the knees are too close when boxing"): measured, and searched wider"""
import sys, itertools, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
import audit2, newbody
skel, M = audit2.load(sys.argv[1])
g0 = bm._guard_pose_dict()
def measure(p):
    P, V = audit2.posed(skel, M, lambda: bm._pose_and_skin(p, np.zeros(3), None))
    d = lambda a, b: P["Left" + a] - P["Right" + a]
    floor = min(P[s + k][2] for s in ("Left", "Right") for k in ("heel", "toe"))
    fwd = d("ankle", 0)
    return dict(L=abs(fwd[0]), W=abs(fwd[1]), kW=abs(d("knee", 0)[1]), hW=abs(d("hip", 0)[1]), kgap=float(np.linalg.norm(d("knee", 0))),
                w8=100 * (P["pelvis"][0] - P["Rightankle"][0]) / fwd[0], rheel=P["Rightheel"][2] - floor, lheel=P["Leftheel"][2] - floor, ltoe=P["Lefttoe"][2] - floor, rtoe=P["Righttoe"][2] - floor,
                pel=P["pelvis"][2] - floor, kl=audit2.ang(P["Lefthip"], P["Leftknee"], P["Leftankle"]), kr=audit2.ang(P["Righthip"], P["Rightknee"], P["Rightankle"]),
                ltoeout=np.degrees(np.arctan2(*(P["Lefttoe"] - P["Leftheel"])[[1, 0]])), rtoeout=np.degrees(np.arctan2(*(P["Righttoe"] - P["Rightheel"])[[1, 0]])))
fmt = lambda m: "long %.2f wide %.2f | knees %.2f apart sideways (hips %.2f), %.2f between | pelvis %.0f%% fwd, %.3f high | heels L %.3f R %.3f toes L %.3f R %.3f | knee angles %.0f %.0f | toes out L %.0f R %.0f" % (m["L"], m["W"], m["kW"], m["hW"], m["kgap"], m["w8"], m["pel"], m["lheel"], m["rheel"], m["ltoe"], m["rtoe"], m["kl"], m["kr"], m["ltoeout"], m["rtoeout"])
now = dict(g0); now.update({k: list(v) for k, v in newbody.TUNED.items()})
print("guard keys:", {k: g0[k] for k in g0 if "Leg" in k or "Foot" in k})
print("now:  ", fmt(measure(now)))
if len(sys.argv) > 2:
    for tw in (0, 12, 24):
        for ab in (10, 16, 22):
            p = dict(now); p["LeftUpLeg"] = [-28, tw, ab]; p["RightUpLeg"] = [0, -tw, -ab]
            print("twist %2d abduct %2d:" % (tw, ab), fmt(measure(p)))
