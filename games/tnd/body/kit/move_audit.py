import sys, json, pathlib, numpy as np
src = pathlib.Path(sys.argv[1]); info = json.loads(pathlib.Path(__file__).with_name("markers.json").read_text()); M = info["markers"]
D = {}
for f in ("boxer", "acro", "react", "gunbody", "moves", "falls", "strafebody", "runlean", "kicks"):
    z = np.load(src / f"{f}.npz")
    for k in z.files:
        if k.startswith("V_") and z[k].ndim == 3 and z[k].shape[1] > max(M.values()): D[k[2:]] = z[k].astype(float)
def P(V, k): return V[:, M[k]]
def ang(a, b, c):
    u, v = a - b, c - b; return np.degrees(np.arccos(np.clip((u * v).sum(-1) / np.linalg.norm(u, axis=-1) / np.linalg.norm(v, axis=-1), -1, 1)))
H = 1.35 * 1.25
print("heights and lengths as %% of his height (%.2f)" % H); pc = lambda x: 100 * x / H
for name in ("park_run", "run", "gb_run", "gl_run", "walk", "kite_fwd", "kite_back", "kite_left", "kite_right", "sg_fwd", "sg_left"):
    if name not in D: continue
    V = D[name][:32 if name == "walk" else 16]; n = len(V)
    pel, chest, chin = P(V, "pelvis"), P(V, "chest"), P(V, "chin")
    lean = np.degrees(np.arctan2((chest - pel)[:, 0], (chest - pel)[:, 2]))
    la, ra, lw, rw = P(V, "Leftankle"), P(V, "Rightankle"), P(V, "Leftwrist"), P(V, "Rightwrist")
    floor = min(P(V, s + k)[:, 2].min() for s in ("Left", "Right") for k in ("heel", "toe"))
    out = "%-10s lean %4.1f (%.0f..%.0f) deg; pelvis bobs %.1f, head %.1f; " % (name, lean.mean(), lean.min(), lean.max(), pc(np.ptp(pel[:, 2])), pc(np.ptp(chin[:, 2])))
    sep = np.linalg.norm((la - ra)[:, :2], axis=1); lat = np.abs((la - ra)[:, 1])
    out += "feet apart %.0f..%.0f (sideways %.0f..%.0f); " % (pc(sep.min()), pc(sep.max()), pc(lat.min()), pc(lat.max()))
    if "run" in name:
        strike = []
        for a_, s in ((la, "Left"), (ra, "Right")):
            z_ = np.minimum(P(V, s + "heel")[:, 2], P(V, s + "toe")[:, 2]); i = int(np.argmax((a_ - pel)[:, 0] * (z_ < floor + 0.06)))
            strike.append((a_ - pel)[i, 0])
        opp = np.corrcoef((lw - pel)[:, 0], (ra - pel)[:, 0])[0, 1]; same = np.corrcoef((lw - pel)[:, 0], (la - pel)[:, 0])[0, 1]
        kn = np.minimum(ang(P(V, "Lefthip"), P(V, "Leftknee"), la), ang(P(V, "Righthip"), P(V, "Rightknee"), ra)).min()
        el = np.concatenate([ang(P(V, "Leftshoulder"), P(V, "Leftelbow"), lw), ang(P(V, "Rightshoulder"), P(V, "Rightelbow"), rw)])
        air = ((np.minimum.reduce([P(V, s + k)[:, 2] for s in ("Left", "Right") for k in ("heel", "toe")]) - floor) > 0.02).mean()
        out += "foot lands %.0f / %.0f ahead of the hips; arm with the far leg %+.2f, with its own %+.2f; tightest knee %.0f deg; elbows %.0f..%.0f; in the air %.0f%% of the stride" % (pc(strike[0]), pc(strike[1]), opp, same, kn, el.min(), el.max(), 100 * air)
    else:
        hw = np.linalg.norm(P(V, "Leftwrist") - chin, axis=1), np.linalg.norm(P(V, "Rightwrist") - chin, axis=1)
        out += "hands from the chin L %.0f..%.0f R %.0f..%.0f" % (pc(hw[0].min()), pc(hw[0].max()), pc(hw[1].min()), pc(hw[1].max()))
    print(out)
print()
G = D["idle"][0]
for name in ("dodge_fwd", "dodge_back", "dodge_left", "dodge_right", "land", "acro_land", "hurt_hi", "hurt_lo", "air"):
    if name not in D: continue
    V = D[name]; chin = P(V, "chin"); pel = P(V, "pelvis"); g = G[M["chin"]]; d = chin - g
    i = int(np.argmax(np.linalg.norm(d, axis=1)))
    kn = np.minimum(ang(P(V, "Lefthip"), P(V, "Leftknee"), P(V, "Leftankle")), ang(P(V, "Righthip"), P(V, "Rightknee"), P(V, "Rightankle")))
    hw = np.maximum(np.linalg.norm(P(V, "Leftwrist") - chin, axis=1), np.linalg.norm(P(V, "Rightwrist") - chin, axis=1))
    print("%-11s %2d poses: head goes furthest at pose %d: %+.0f fwd %+.0f side %+.0f up; pelvis drops %.0f at most; deepest knee %.0f deg; farthest hand from chin %.0f" % (name, len(V), i, pc(d[i, 0]), pc(d[i, 1]), pc(d[i, 2]), pc((G[M["pelvis"]][2] - pel[:, 2]).max()), kn.min(), pc(hw.max())))
