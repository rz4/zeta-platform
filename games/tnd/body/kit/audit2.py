"""THE POSES, MEASURED AT THE JOINTS: markers ride the skeleton's own bones through every repose the game's baker applies."""
import sys, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
import importlib.resources

def load(tier=None):
    d = np.load(importlib.resources.files("zeta.virtual.assets") / "boxer_skeleton.npz"); skel = {k: d[k] for k in d.files}
    if tier:
        t = np.load(tier); skel.update(V=t["V"], F=t["F"], J=t["J"], W=t["W"], C=t["C"].copy())
        if "NB" in t.files: skel["_n_body_real"] = int(t["NB"])
    names = [str(n).replace("mixamorig:", "") for n in skel["names"]]; joints = list(skel["joints"])
    rest = {names[node]: np.linalg.inv(skel["ibm"][k])[:3, 3] for k, node in enumerate(joints)}
    sk = lambda n: joints.index(names.index(n))
    M = {}
    def mark(key, pos, bone):
        M[key] = len(skel["V"]) + len(M_pos); M_pos.append(pos); M_j.append(sk(bone))
    M_pos, M_j = [], []
    for s in ("Left", "Right"):
        mark(s + "shoulder", rest[s + "Arm"], s + "Arm"); mark(s + "elbow", rest[s + "ForeArm"], s + "ForeArm"); mark(s + "wrist", rest[s + "Hand"], s + "ForeArm")
        mark(s + "hip", rest[s + "UpLeg"], s + "UpLeg"); mark(s + "knee", rest[s + "Leg"], s + "Leg"); mark(s + "ankle", rest[s + "Foot"], s + "Foot")
        a = rest[s + "Foot"]; mark(s + "heel", np.array([a[0], 0.0, a[2] - 0.06]), s + "Foot"); mark(s + "toe", np.array([a[0], 0.0, a[2] + 0.17]), s + "Foot")
        mark(s + "sh_trunk", rest[s + "Arm"], "Spine2")
    mark("pelvis", rest["Hips"], "Hips"); mark("chest", rest["Spine2"], "Spine2"); mark("chin", rest["Head"] + np.array([0, 0.02, 0.09]), "Head"); mark("crown", rest["HeadTop_End"], "Head")
    nb = len(skel["V"])
    J = np.zeros((len(M_pos), 4), skel["J"].dtype); J[:, 0] = M_j; W = np.zeros((len(M_pos), 4), skel["W"].dtype); W[:, 0] = 1
    if tier:      # the designed body: its fists are its own last vertices -- the markers go before them
        pass
    skel["V"] = np.vstack([skel["V"], np.array(M_pos)]); skel["J"] = np.vstack([skel["J"], J]); skel["W"] = np.vstack([skel["W"], W])
    skel["_n_body"] = len(skel["V"])
    bm._ANATOMY.clear(); bm._augment_silhouette(skel); bm._SKEL = skel
    return skel, M

def verts(skel, faces_fn):
    """the posed vertices themselves (not the faces): the baker's own path, kept whole"""
    keep = {}
    orig = bm._shade
    def spy(faces, cols):
        return orig(faces, cols)
    return None

def ang(a, b, c):
    u, v = a - b, c - b; return np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
def yaw(l, r):
    d_ = l - r; return np.degrees(np.arctan2(d_[0], d_[1]))

def posed(skel, M, fn):
    """run a mesh function and catch the posed vertex array on its way to the faces"""
    got = {}
    rp = bm._reproportion
    def tap(Vt, sk_):
        rp(Vt, sk_); got["V"] = Vt.copy()
    bm._reproportion = tap
    try: fn()
    finally: bm._reproportion = rp
    Vt = got["V"]; return {k: Vt[i] for k, i in M.items()}, Vt

def report(skel, M, label):
    print("==== %s ====" % label)
    P0, V0 = posed(skel, M, lambda: bm._pose_and_skin(bm._guard_pose_dict(), np.zeros(3), None))
    floor = min(P0["Leftheel"][2], P0["Lefttoe"][2], P0["Rightheel"][2], P0["Righttoe"][2])
    fwd = (P0["Leftankle"] - P0["Rightankle"]) * np.array([1, 1, 0]); bide = np.linalg.norm(P0["Leftshoulder"] - P0["Rightshoulder"])
    w8 = lambda P: 100 * ((P["pelvis"] - P["Rightankle"])[:2] @ fwd[:2]) / (fwd[:2] @ fwd[:2])
    fy = lambda P, s: np.degrees(np.arctan2((P[s + "toe"] - P[s + "heel"])[1], (P[s + "toe"] - P[s + "heel"])[0]))
    print("GUARD: crown %.2f, chin %.2f, shoulders %.2f; stance length %.2f, width %.2f (shoulder joints %.2f apart)" % (P0["crown"][2], P0["chin"][2], P0["Leftshoulder"][2], abs(fwd[0]), abs(fwd[1]), bide))
    for s in ("Left", "Right"):
        print("  %-5s knee %.0f, elbow %.0f; fist at %.2f high, %.2f ahead of the chin, %.2f to its side; heel %.3f up; foot turned %.0f deg" % (s, ang(P0[s + "hip"], P0[s + "knee"], P0[s + "ankle"]), ang(P0[s + "shoulder"], P0[s + "elbow"], P0[s + "wrist"]),
              P0[s + "wrist"][2], P0[s + "wrist"][0] - P0["chin"][0], P0[s + "wrist"][1] - P0["chin"][1], P0[s + "heel"][2] - floor, fy(P0, s)))
    print("  hips' yaw %.0f, shoulders' %.0f (0 square on, + left side forward); pelvis %.0f%% toward the lead foot; chin %.2f ahead of the pelvis" % (yaw(P0["Lefthip"], P0["Righthip"]), yaw(P0["Leftsh_trunk"], P0["Rightsh_trunk"]), w8(P0), P0["chin"][0] - P0["pelvis"][0]))
    for mv, arm_ in (("jab", "Left"), ("cross", "Right"), ("lead_hook", "Left"), ("rear_hook", "Right"), ("rear_uppercut", "Right"), ("lead_uppercut", "Left")):
        other = "Right" if arm_ == "Left" else "Left"; R = []
        ts = np.linspace(0, 1, 41)
        for tt in ts:
            P, Vt = posed(skel, M, lambda: bm.move_mesh(mv, float(tt))); R.append(P)
        fx = np.array([P[arm_ + "wrist"] for P in R]); reach = np.linalg.norm(fx - fx[0], axis=1)
        if "uppercut" in mv: ie = int(np.argmax(fx[:, 2]))
        else: ie = int(np.argmin(np.abs(ts - 0.46)))            # (the contact window: the reshape is whole from 0.30 to 0.62)
        hy = np.unwrap(np.radians([yaw(P["Lefthip"], P["Righthip"]) for P in R])) * 57.3; sy = np.unwrap(np.radians([yaw(P["Leftsh_trunk"], P["Rightsh_trunk"]) for P in R])) * 57.3
        sp = lambda a: np.abs(np.gradient(a)); fs = np.linalg.norm(np.gradient(fx, axis=0), axis=1)
        pk = lambda a: ts[int(np.argmax(a[:ie + 1]))]
        P = R[ie]; pz = np.array([q["pelvis"][2] for q in R])
        print("%s: at t=%.2f (contact); fist has travelled %.2f" % (mv.upper(), ts[ie], reach[ie]))
        print("  end: elbow %.0f; fist %.2f high (own chin %.2f, shoulder %.2f); %.2f ahead of own chin, %.2f off the centre line" % (ang(P[arm_ + "shoulder"], P[arm_ + "elbow"], P[arm_ + "wrist"]), P[arm_ + "wrist"][2], P["chin"][2], P[arm_ + "shoulder"][2], P[arm_ + "wrist"][0] - P["chin"][0], P[arm_ + "wrist"][1] - P["pelvis"][1]))
        print("  hips turn %+.0f, shoulders %+.0f from the start; fastest: hips t=%.2f, shoulders t=%.2f, fist t=%.2f" % (hy[ie] - hy[0], sy[ie] - sy[0], pk(sp(hy)), pk(sp(sy)), pk(fs)))
        print("  other hand %.2f from the chin (start %.2f); rear heel %.3f up (start %.3f), rear foot turns %+.0f; lead foot turns %+.0f; pelvis %.0f%% toward lead (start %.0f%%), %+.3f in height, lowest %+.3f at t=%.2f" % (
            np.linalg.norm(P[other + "wrist"] - P["chin"]), np.linalg.norm(R[0][other + "wrist"] - R[0]["chin"]), P["Rightheel"][2] - floor, R[0]["Rightheel"][2] - floor, fy(P, "Right") - fy(R[0], "Right"), fy(P, "Left") - fy(R[0], "Left"),
            w8(P), w8(R[0]), pz[ie] - pz[0], pz.min() - pz[0], ts[int(np.argmin(pz))]))
        print("  chin moves %+.2f forward, %+.2f sideways, %+.2f up; striking shoulder %+.2f up" % (P["chin"][0] - R[0]["chin"][0], P["chin"][1] - R[0]["chin"][1], P["chin"][2] - R[0]["chin"][2], P[arm_ + "shoulder"][2] - R[0][arm_ + "shoulder"][2]))

if __name__ == "__main__":
    skel, M = load(); report(skel, M, "the fighter now")
