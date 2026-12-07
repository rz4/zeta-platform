import sys, numpy as np, glob
src = sys.argv[1] if len(sys.argv) > 1 else "assets/tnd"
D = {}
for f in ("boxer", "acro", "react", "gunbody", "moves", "falls", "strafebody", "runlean", "kicks"):
    try: z = np.load(f"{src}/{f}.npz")
    except FileNotFoundError: continue
    for k in z.files:
        if k.startswith("V_") and z[k].ndim == 3: D[k[2:]] = z[k].astype(float)
for a, b in (("acro_run", "park_run"), ("acro_leap", "park_leap"), ("acro_leap_l", "park_leap_l"), ("acro_land", "park_land"), ("acro_roll", "park_roll"), ("acro_long", "park_dive")):
    if b in D: D[a] = D[b]                      # (the palace plays the park's)
H = max(v[..., 2].max() for v in D.values() if v.shape[1] == D["idle"].shape[1])
def gap(A, B):
    """how far the body is from one pose to another: its vertices' mean and worst move, as a share of his height"""
    if A.shape != B.shape: return None
    A = A - A.mean(0) * np.array([1, 1, 0]); B = B - B.mean(0) * np.array([1, 1, 0])      # (his place on the floor is the cart's)
    d = np.linalg.norm(A - B, axis=1); return 100 * d.mean() / H, 100 * d.max() / H
G = D["idle"][0]
print("his height %.2f; %d clips, %d poses" % (H, len(D), sum(len(v) for v in D.values())))
print("\nINSIDE EACH CLIP: the largest step between two poses, against the clip's usual step (a pop is a step several times the usual)")
rows = []
for k, v in sorted(D.items()):
    if len(v) < 3 or v.shape[1] != G.shape[0]: continue
    st = np.array([gap(v[i], v[i + 1])[1] for i in range(len(v) - 1)])
    rows.append((st.max() / max(1e-6, np.median(st)), k, len(v), st.max(), np.median(st), int(st.argmax())))
for r in sorted(rows, reverse=True)[:16]:
    print("  %-16s %3d poses: largest step %5.1f%% of his height at pose %d, usual %4.1f%%  (x%.1f)" % (r[1], r[2], r[3], r[5], r[4], r[0]))
print("\nLOOPS: the step from a cycle's last pose back to its first, against its usual step")
for k in ("idle", "walk", "run", "kite_fwd", "kite_back", "kite_left", "kite_right", "gb_run", "gl_run", "sg_fwd", "sg_back", "sg_left", "sg_right", "run_gun_r", "run_gun_l", "run_gun_f"):
    if k not in D: continue
    v = D[k]; n = len(v)
    per = {"gb_run": 16, "gl_run": 16, "sg_fwd": 16, "sg_back": 16, "sg_left": 16, "sg_right": 16}.get(k, n)
    st = np.median([gap(v[i], v[i + 1])[1] for i in range(per - 1)]); c = gap(v[per - 1], v[0])[1]
    print("  %-12s %2d a cycle: closing step %5.1f%%, usual %4.1f%%  (x%.1f)" % (k, per, c, st, c / max(1e-6, st)))
print("\nJOINS TO THE GUARD (idle's first pose): how far a clip's first and last pose are from it (mean / worst vertex, %% of his height)")
J = []
for k, v in sorted(D.items()):
    if v.shape[1] != G.shape[0]: continue
    a, b = gap(v[0], G), gap(v[-1], G); J.append((k, len(v), a, b))
for grp, ks in (("strikes", ("jab", "cross", "lead_hook", "rear_hook", "lead_uppercut", "rear_uppercut", "special", "gun", "gun_charged", "gs_stomp", "gs_stomp_r")),
                ("evasion", ("dodge_fwd", "dodge_back", "dodge_left", "dodge_right", "slide", "sj_fwd", "sj_back", "sj_left", "sj_right")),
                ("footwork", ("walk", "kite_fwd", "kite_back", "kite_left", "kite_right", "land", "mv_start", "mv_stop", "mv_stop_l")),
                ("hits", ("hurt_hi", "hurt_lo", "down", "getup"))):
    print(" ", grp)
    for k, n, a, b in J:
        if k in ks: print("    %-14s %3d poses: starts %4.1f / %5.1f from the guard, ends %4.1f / %5.1f" % (k, n, a[0], a[1], b[0], b[1]))
print("\nOTHER JOINS (last pose of one to first of the next: mean / worst)")
for a, b in (("mv_start", "run"), ("run", "mv_stop"), ("getup", "idle"), ("down", "getup"), ("acro_land", "run"), ("acro_leap", "acro_land"), ("land", "idle"), ("mv_spring", "acro_land"), ("acro_roll", "run"), ("gb_land", "gb_run"), ("gb_leap", "gb_land")):
    if a in D and b in D:
        g = gap(D[a][-1], D[b][0])
        if g: print("  %-10s -> %-10s %4.1f / %5.1f" % (a, b, g[0], g[1]))
