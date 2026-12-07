import sys, itertools, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
import audit2
skel, M = audit2.load(sys.argv[1])
g0 = bm._guard_pose_dict()
def measure(p):
    bm._guard_pose_dict = lambda: p
    P, V = audit2.posed(skel, M, lambda: bm._pose_and_skin(p, np.zeros(3), None))
    fwd = (P["Leftankle"] - P["Rightankle"]); L, Wd = abs(fwd[0]), abs(fwd[1])
    floor = min(P[s + k][2] for s in ("Left", "Right") for k in ("heel", "toe"))
    w8 = 100 * (P["pelvis"][0] - P["Rightankle"][0]) / fwd[0]
    return dict(L=L, W=Wd, w8=w8, rheel=P["Rightheel"][2] - floor, lheel=P["Leftheel"][2] - floor, ltoe=P["Lefttoe"][2] - floor, rtoe=P["Righttoe"][2] - floor, floor=floor, pel=P["pelvis"][2] - floor,
                kl=audit2.ang(P["Lefthip"], P["Leftknee"], P["Leftankle"]), kr=audit2.ang(P["Righthip"], P["Rightknee"], P["Rightankle"]), H=P["crown"][2] - floor)
fmt = lambda m: "length %.2f width %.2f | pelvis %.0f%% to lead | heels L %.3f R %.3f toes L %.3f R %.3f | knees %.0f %.0f | pelvis height %.3f, crown %.2f" % (m["L"], m["W"], m["w8"], m["lheel"], m["rheel"], m["ltoe"], m["rtoe"], m["kl"], m["kr"], m["pel"], m["H"])
print("now:   ", fmt(measure(dict(g0))))
best = None
for lf, rf, ab, rk, lk, rfoot in itertools.product((-25, -28, -31, -34), (-4, 0, 4), (10, 11, 12), (18, 22, 26), (30, 36, 42), (-22, -16, -10, -6)):
    p = dict(g0); p["LeftUpLeg"] = [lf, 0, ab]; p["RightUpLeg"] = [rf, 0, -ab]; p["RightLeg"] = [rk, 0, 0]; p["LeftLeg"] = [lk, 0, 0]; p["RightFoot"] = [rfoot, 0, 0]
    m = measure(p)
    # targets: length 0.42, width 0.26, pelvis 54% to the lead foot, rear heel 0.03 up, both toes down, the lead foot flat
    cost = ((m["L"] - 0.42) / 0.05) ** 2 + ((m["W"] - 0.26) / 0.03) ** 2 + ((m["w8"] - 54) / 6) ** 2 + ((m["rheel"] - 0.03) / 0.02) ** 2 + (m["rtoe"] / 0.015) ** 2 + (m["ltoe"] / 0.015) ** 2 + (m["lheel"] / 0.015) ** 2
    if best is None or cost < best[0]: best = (cost, p, m)
print("tuned: ", fmt(best[2])); print({k: best[1][k] for k in ("LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "RightFoot", "LeftFoot")}, "cost %.2f" % best[0])
