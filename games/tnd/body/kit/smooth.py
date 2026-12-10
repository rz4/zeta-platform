"""THE CLIPS, MADE TO FLOW (a pass over the baked files, src -> dst).
1. CYCLES CLOSE: a loop whose last pose does not lead into its first has the gap spread back over its last poses."""
import os, sys, shutil, pathlib, numpy as np
src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); dst.mkdir(parents=True, exist_ok=True)
NBODY, FLOOR = int(sys.argv[3]), float(sys.argv[4])
# 4. THE RUN, REBUILT ON THE GROUND IT COVERS (runcycle.py): given the body's file, the stride's legs are solved again in
# every clip that runs on it, and the clips that hand to the run or take from it are eased onto its new poses
RUN = None
if len(sys.argv) > 5 and os.environ.get("HIM_RUN", "1") != "0":
    import runcycle
    RUN = runcycle.Run(sys.argv[5], __import__("os").environ.get("TND_ARCHIVE", "../archive/TND") + "/src/zeta/virtual/assets/boxer_skeleton.npz", pathlib.Path(__file__).with_name("markers.json"))
SHUFFLE = os.environ.get("HIM_SHUFFLE", "0") != "0"
RUN_CLIPS = {"acro": ("park_run",), "gunbody": ("gb_run",), "runlean": ("gl_run",)}
NEWRUN = {}
GROUNDED = {"idle", "walk", "walk2", "land", "jab", "cross", "lead_hook", "rear_hook", "special", "lead_uppercut", "rear_uppercut", "gun", "gun_charged", "mv_start", "mv_stop", "mv_stop_l"}
CYCLES = {"boxer": {"idle": (60, 10), "kite_fwd": (16, 5), "kite_back": (16, 5), "kite_left": (16, 5), "kite_right": (16, 5)}}
for f in ("boxer", "acro", "react", "gunbody", "moves", "falls", "strafebody", "runlean", "kicks"):
    z = np.load(src / f"{f}.npz"); out = {k: z[k] for k in z.files}
    for clip, (per, k) in CYCLES.get(f, {}).items():
        V = out["V_" + clip].astype(float)
        for c0 in range(0, len(V), per):                     # (a clip of several cycles: each closes on itself)
            seg = V[c0:c0 + per]
            ghost = seg[0] - (seg[1] - seg[0])                # the pose that leads into the first
            d = ghost - seg[-1]
            before = np.linalg.norm(seg[0] - seg[-1], axis=1).max()
            if before <= 1.5 * np.linalg.norm(seg[1] - seg[0], axis=1).max(): continue    # (it closes already)
            for j in range(k):
                u = (j + 1) / k; seg[per - k + j] += d * (u * u * (3 - 2 * u))
            print("%-10s closes: %.3f -> %.3f (its first step %.3f)" % (clip, before, np.linalg.norm(seg[0] - seg[-1], axis=1).max(), np.linalg.norm(seg[1] - seg[0], axis=1).max()))
        out["V_" + clip] = V.astype(z["V_" + clip].dtype)
    if RUN is not None:
        for clip in RUN_CLIPS.get(f, ()):
            if "V_" + clip not in out: continue
            V = out["V_" + clip].astype(float)
            for c0 in range(0, len(V) - 15, 16):
                V[c0:c0 + 16] = RUN.block(V[c0:c0 + 16]) if os.environ.get("HIM_RUN") == "solved" else RUN.parkour(V[c0:c0 + 16], arms=(clip == "park_run"))
            out["V_" + clip] = V.astype(z["V_" + clip].dtype)
            if clip == "park_run": NEWRUN["run"] = V[:16].copy()
        if f == "boxer" and "V_guard2" in out and os.environ.get("HIM_GROOVE", "1") != "0":
            out["V_guard2"] = RUN.groove(out["V_guard2"].astype(float)).astype(z["V_guard2"].dtype)
        if f == "boxer" and os.environ.get("HIM_SKIP", "1") != "0":
            for way in ("fwd", "back", "left", "right"):
                k_ = "V_hop_" + way
                how = os.environ.get("HIM_SKIP", "kb")
                if k_ in out: out[k_] = {"skip": RUN.skip, "prowl": RUN.prowl, "kb": RUN.kbounce}[how](out[k_].astype(float)).astype(z[k_].dtype)
                if k_ in out and how == "prowl": out[k_] = RUN.dance(out[k_].astype(float), "strafe").astype(z[k_].dtype)
            if "V_walk2" in out and os.environ.get("HIM_DANCE", "1") != "0":
                out["V_walk2"] = RUN.dance(out["V_walk2"].astype(float), "walk").astype(z["V_walk2"].dtype)
        # 5. THE BOXER'S STEP, A SHUFFLE ON ITS GROUND (HIM_SHUFFLE=1; unset: the four steps as they were): the steps the
        # palace draws (kite_*) and the same legs under the gun (sg_*, a cycle for each height of the draw)
        if SHUFFLE and f in ("boxer", "strafebody"):
            for way in ("fwd", "back", "left", "right"):
                for k_ in ("V_kite_" + way, "V_sg_" + way):
                    if k_ not in out: continue
                    V = out[k_].astype(float)
                    for c0 in range(0, len(V) - 15, 16):
                        V[c0:c0 + 16] = RUN.shuffle(V[c0:c0 + 16], way, gun=k_.startswith("V_sg_"), floor=FLOOR)
                    out[k_] = V.astype(z[k_].dtype)
        if f == "kicks" and "V_mv_sweep" in out and os.environ.get("HIM_DROPKICK", "1") == "flip":
            # 6. THE FLIP'S KICK, THE FLIP OPENED OUT (HIM_DROPKICK=flip): mv_sweep is the forward one; and a kick for each
            # way he flips beside it, four poses each as it is (the cart draws mv_sweep alone until it is told of them)
            A3 = np.load(src / "boxer.npz")["V_air"][3]
            for name, kind in (("mv_sweep", "fwd"), ("mv_dropk_fwd", "fwd"), ("mv_flashk_back", "back"), ("mv_wheelk_side", "side"), ("mv_dropk_left", "left"), ("mv_dropk_right", "right")):
                out["V_" + name] = RUN.flipkick(A3, kind).astype(z["V_mv_sweep"].dtype); out["S_" + name] = z["S_mv_sweep"]
        elif f == "kicks" and "V_mv_sweep" in out and os.environ.get("HIM_DROPKICK", "1") != "0":
            out["V_mv_sweep"] = RUN.dropkick(out["V_mv_sweep"].astype(float)).astype(z["V_mv_sweep"].dtype)
        if f == "acro" and "run" in NEWRUN:              # the landing and the roll hand to the stride's first pose
            for clip, n in (("park_land", 3), ("park_roll", 2)):
                if "V_" + clip in out:
                    V = out["V_" + clip].astype(float)
                    for j in range(n):
                        w = (j + 1) / n; V[len(V) - n + j] += (NEWRUN["run"][0] - V[-1]) * (w * w * (3 - 2 * w))
                    out["V_" + clip] = V.astype(z["V_" + clip].dtype)
        if f == "moves" and "run" in NEWRUN:             # into the run, and out of it from either foot
            V = out["V_mv_start"].astype(float); n = 3; last = V[-1].copy()
            for j in range(n):
                w = (j + 1) / n; V[len(V) - n + j] += (NEWRUN["run"][0] - last) * (w * w * (3 - 2 * w)) * 0.999
            out["V_mv_start"] = V.astype(z["V_mv_start"].dtype)
            for clip, k0 in (("mv_stop", 0), ("mv_stop_l", 8)):
                V = out["V_" + clip].astype(float); first = V[0].copy()
                for j in range(3):
                    V[j] += (NEWRUN["run"][k0] - first) * (1 - (j / 3) ** 0.8)
                out["V_" + clip] = V.astype(z["V_" + clip].dtype)
    # 2. HE STANDS ON THE FLOOR: every pose of a clip that keeps a foot down is set with its lowest point on it
    for k in list(out):
        if not k.startswith("V_") or out[k].ndim != 3: continue
        c = k[2:]
        if SHUFFLE and RUN is not None and c.startswith(("kite_", "sg_")): continue      # (the shuffle sets its own feet on the floor, and skims over it)
        if c in GROUNDED or c.startswith(("kite_", "dodge_", "sg_", "ga_", "hurt_", "gs_")):
            V = out[k].astype(float); V[:, :, 2] -= (V[:, :NBODY, 2].min(1) - FLOOR)[:, None]; out[k] = V.astype(z[k].dtype)
    # 3. INTO THE RUN FROM THE GUARD: its first pose was a fifth of his height from the guard in one frame -- its first
    # three poses are eased out of the guard's (the cart plays them after it)
    if f == "moves" and "V_mv_start" in out:
        G = np.load(dst / "boxer.npz")["V_idle"][0].astype(float); V = out["V_mv_start"].astype(float)
        for i, w in enumerate((0.35, 0.65, 0.88)):
            V[i] = G + (V[i] - G) * w
        out["V_mv_start"] = V.astype(z["V_mv_start"].dtype)
    np.savez_compressed(dst / f"{f}.npz", **out)
