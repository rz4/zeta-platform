"""run_air.py -- the run's air game on a replayed tape (a trace from run_air_trace.py). Host side, read only.

    PYTHONPATH=$PWD python3 games/tnd/measure/run_air.py TRACE.npz [--json OUT.json] [--proven]

ACTIVE COMBAT and the contact causes are signature.py's (signature.Read). Here:
  stance      run f_frun == 1, boxer f_sty == 2, else tank (signature's)
  a FLIGHT    frames with f_py > 0, begun in the run (the stance on its first frame); a CHAIN is flights with three
              ground frames or fewer between them (the pogo's handsprings, a dive's spring)
  PRESSES     rising edges of A X Y B on the PAD (what his thumbs did, not a move cell), in a flight or on the ground
  LANDED      a press of X in a flight is landed if a DIRECT contact (blow / floor) is made from the press to 8 frames
              after the flight's landing (the burst lasts 6); Y (the lance, then the slide's 18 blow frames) to 24 after;
              on the ground, X/Y within 20 frames
  LAUNCH      a flight is a JUMP if A was down in the 12 frames before take-off, else a ground DIVE if X was (the
              dive tackle leaves the floor), else other
  ROUNDS      a round is bul_next changing (the two bullet slots alternate); landed if a contact of cause `round`
              is made within 12 frames
  NEAR        the nearest STANDING body (signature's Read.near) at take-off (the frame before) and landing
  THE MARK    land_x/land_z (the yellow mark, land_on set); on a body = within 0.75 of a standing body's middle
  STEERING    per tick (the fight's own frame) in a flight: the turn of his ground velocity and its change in pace,
              split by the pad (Up, Left/Right with and without Up, Down, none) and the gun held (B)
Weaknesses: `round` is signature's remainder cause; a press landed by a contact another action made at the same time
counts; slowed time is measured in ticks only for steering.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import signature as S                                            # noqa: E402
from zeta import spec                                            # noqa: E402

ONE = 65536
BTN = {"A": spec.PAD_A, "X": spec.PAD_X, "Y": spec.PAD_Y, "B": spec.PAD_B}
DIRS = {"U": spec.PAD_UP, "D": spec.PAD_DOWN, "L": spec.PAD_LEFT, "R": spec.PAD_RIGHT}


def rise(m):
    return np.flatnonzero(m[1:] & ~m[:-1]) + 1


def runs(m):
    e = np.flatnonzero(np.diff(np.concatenate([[0], m.astype(np.int8), [0]])))
    return list(zip(e[::2].tolist(), e[1::2].tolist()))


def pct(a, k):
    a = np.asarray(a, float)
    a = a[np.isfinite(a)]
    return round(float(np.percentile(a, k)), 2) if len(a) else None


def dist(a):
    a = np.asarray(a, float)
    a = a[np.isfinite(a)]
    if not len(a):
        return {"n": 0}
    return {"n": int(len(a)), "p10": pct(a, 10), "median": pct(a, 50), "p90": pct(a, 90), "mean": round(float(a.mean()), 2)}


def analyse(path, proven=False):
    t = S.Trace(path)
    R = S.Read(t)
    F = t.F
    if proven and t.proof.get("proven_to_frame"):
        lim = int(t.proof["proven_to_frame"]) + 1
    else:
        lim = F
    act = R.active.copy()
    act[lim:] = False
    pad = t.pad.astype(np.int64)
    st = R.stance                                                  # 0 tank 1 run 2 boxer
    air = R.air & R.alive
    mins = act.sum() / 3600
    out = {"trace": str(path), "proof": t.proof, "frames_read": int(lim),
           "active_frames": int(act.sum()), "active_min": round(mins, 2)}
    out["stance_frames"] = {n: int((act & (st == k)).sum()) for k, n in enumerate(("tank", "run", "boxer"))}
    out["stance_share"] = {n: round(v / max(1, act.sum()), 3) for n, v in out["stance_frames"].items()}
    run_min = out["stance_frames"]["run"] / 3600
    # ---- flights ----
    fl = [(a, b) for a, b in runs(air) if act[a] and st[a] == 1 and a < lim]
    chains, cur = [], None
    for a, b in fl:
        if cur and a - cur[1] <= 3:
            cur = (cur[0], b, cur[2] + 1)
        else:
            if cur:
                chains.append(cur)
            cur = (a, b, 1)
    if cur:
        chains.append(cur)
    first = [a for a, b, n in chains]
    out["flights"] = {"n": len(fl), "a_min_active": round(len(fl) / mins, 2), "a_min_in_run": round(len(fl) / run_min, 2) if run_min else None,
                      "frames_aloft": dist([b - a for a, b in fl]),
                      "chains": len(chains), "chain_flights": dist([n for _, _, n in chains]),
                      "chain_frames": dist([b - a for a, b, _ in chains]),
                      "chains_of_3_or_more": int(sum(n >= 3 for _, _, n in chains)),
                      "air_frames_in_run_share": round(float((air & act & (st == 1)).sum() / max(1, (act & (st == 1)).sum())), 3),
                      "slowed_share_of_flight_frames": round(float(np.mean([R.slow[a:b].mean() for a, b in fl])), 3) if fl else None}
    infl = np.zeros(F, bool)
    flid = np.full(F, -1)
    for i, (a, b) in enumerate(fl):
        infl[a:b] = True
        flid[a:b] = i
    fl_launch = []
    for a, b in fl:
        w = pad[max(0, a - 12):a + 1]
        fl_launch.append("A" if (w & BTN["A"]).any() else "X" if (w & BTN["X"]).any() else "o")
    out["flight_launch"] = {k: fl_launch.count(k) for k in ("A", "X", "o")}
    out["flight_frames_by_launch"] = {k: dist([b - a for (a, b), l in zip(fl, fl_launch) if l == k]) for k in ("A", "X")}
    # what launched each chain (the pad on the take-off frame and the 12 before)
    launch = {"A": 0, "X_ground_dive": 0, "other": 0}
    for a, b, n in chains:
        w = pad[max(0, a - 12):a + 1]
        if (w & BTN["A"]).any():
            launch["A"] += 1
        elif (w & BTN["X"]).any():
            launch["X_ground_dive"] += 1
        else:
            launch["other"] += 1
    out["chain_launch"] = launch
    # ---- the pad in the air ----
    m = infl & act
    nf = int(m.sum())
    dirs = pad & 15
    out["pad_in_flight"] = {
        "frames": nf,
        "Up_only": round(float((m & (dirs == DIRS["U"])).sum() / nf), 3),
        "Up_and_side": round(float((m & ((dirs & DIRS["U"]) > 0) & ((dirs & (DIRS["L"] | DIRS["R"])) > 0)).sum() / nf), 3),
        "side_without_Up": round(float((m & ((dirs & DIRS["U"]) == 0) & ((dirs & (DIRS["L"] | DIRS["R"])) > 0)).sum() / nf), 3),
        "Down": round(float((m & ((dirs & DIRS["D"]) > 0)).sum() / nf), 3),
        "none": round(float((m & (dirs == 0)).sum() / nf), 3),
        "B_held": round(float((m & ((pad & BTN["B"]) > 0)).sum() / nf), 3),
        "A_held": round(float((m & ((pad & BTN["A"]) > 0)).sum() / nf), 3),
        "R_shoulder_held": round(float((m & ((pad & spec.PAD_R) > 0)).sum() / nf), 3)}
    # ---- presses ----
    direct = np.isin(R.c_cause, S.DIRECT) & (R.c_cause != 2)        # blow / floor
    cf_dir = np.sort(R.c_f[direct])
    cf_round = np.sort(R.c_f[R.c_cause == 2])

    def any_in(arr, lo, hi):
        i = np.searchsorted(arr, lo)
        return i < len(arr) and arr[i] < hi

    presses = {}
    for name, bit in BTN.items():
        e = rise((pad & bit) > 0)
        e = e[(e < lim) & act[e]]
        rows = {"run_air": [], "run_air_jump": [], "run_air_dive": [], "run_ground": [], "tank": [], "boxer": []}
        for f in e:
            if infl[f]:
                a, b = fl[flid[f]]
                ok = any_in(cf_dir, f, b + (24 if name == "Y" else 8))
                rows["run_air"].append((f, ok))
                rows["run_air_" + ("jump" if fl_launch[flid[f]] == "A" else "dive")].append((f, ok))
            elif st[f] == 1:
                rows["run_ground"].append((f, any_in(cf_dir, f, f + 20)))
            elif st[f] == 0:
                rows["tank"].append((f, any_in(cf_dir, f, f + 20)))
            else:
                rows["boxer"].append((f, any_in(cf_dir, f, f + 20)))
        presses[name] = {k: {"n": len(v), "landed": int(sum(x for _, x in v)),
                             "share": round(sum(x for _, x in v) / len(v), 3) if v else None} for k, v in rows.items()}
        presses[name]["_air_frames"] = [int(f) for f, _ in rows["run_air"]]
        presses[name]["_air_landed"] = [bool(x) for _, x in rows["run_air"]]
    when = {}
    for name in ("X", "Y", "B"):
        fr_ = [f for f in presses[name]["_air_frames"] if fl_launch[flid[f]] == "A"]
        when[name] = {"frames_into_jump": dist([f - fl[flid[f]][0] for f in fr_]),
                      "share_of_jump_elapsed": dist([(f - fl[flid[f]][0]) / max(1, fl[flid[f]][1] - fl[flid[f]][0]) for f in fr_])}
    # B held in a flight: how long, and was it let go before the landing (a held B's round leaves when it is let go)
    bh = (pad & BTN["B"]) > 0
    held_rows = []
    for a, b in fl:
        if not bh[a:b].any():
            continue
        r_ = runs(bh[a:b])
        held_rows.append((max(e - s_ for s_, e in r_), bool(any(e < b - a for s_, e in r_)), int(bh[b - 1] and b < F and bh[b])))
    when["B_in_flight"] = {"flights_with_B": len(held_rows), "longest_hold": dist([h[0] for h in held_rows]),
                           "let_go_in_the_air": int(sum(h[1] for h in held_rows)),
                           "held_through_the_landing": int(sum(h[2] for h in held_rows))}
    out["air_press_timing"] = when
    out["presses"] = {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")} for k, v in presses.items()}
    # ---- rounds ----
    bn = t.col("bul_next")
    shots = np.flatnonzero(np.diff(bn) != 0) + 1
    shots = shots[(shots < lim) & act[shots]]
    rr = {"run_air": [], "run_ground": [], "tank": [], "boxer": []}
    for f in shots:
        k = "run_air" if infl[f] else ("run_ground" if st[f] == 1 else "tank" if st[f] == 0 else "boxer")
        rr[k].append((f, any_in(cf_round, f, f + 12)))
    out["rounds"] = {k: {"n": len(v), "landed": int(sum(x for _, x in v)), "share": round(sum(x for _, x in v) / len(v), 3) if v else None}
                     for k, v in rr.items()}
    # the mark at each air round: on a body?
    lx, lz, lon = t.col("land_x") / ONE, t.col("land_z") / ONE, t.col("land_on")
    dmark = np.hypot(R.ex - lx[:, None], R.ez - lz[:, None])
    dmark = np.where(R.standing, dmark, np.inf).min(1)
    air_sh = np.array([f for f, _ in rr["run_air"]], int)
    air_ok = np.array([x for _, x in rr["run_air"]], bool)
    if len(air_sh):
        on = lon[air_sh] != 0
        onb = on & (dmark[air_sh] < 0.75)
        out["air_rounds_and_the_mark"] = {
            "mark_shown": int(on.sum()), "mark_on_a_body": int(onb.sum()),
            "landed_when_mark_on_body": [int((air_ok & onb).sum()), int(onb.sum())],
            "landed_when_mark_off_body": [int((air_ok & on & ~onb).sum()), int((on & ~onb).sum())],
            "mark_to_nearest_body": dist(dmark[air_sh][on]),
            "frames_into_flight": dist([f - fl[flid[f]][0] for f in air_sh]),
            "share_of_flight_elapsed": dist([(f - fl[flid[f]][0]) / max(1, fl[flid[f]][1] - fl[flid[f]][0]) for f in air_sh]),
            "slowed_at_shot": round(float(R.slow[air_sh].mean()), 3),
            "R_shoulder_locked_at_shot": round(float(((pad[air_sh] & spec.PAD_R) > 0).mean()), 3)}
    near = R.near
    # ---- the mark at an air press of X / Y (the frame before: before the press moved it) against where he came down
    # (the first frame of the next ground, or the handspring's first frame -- yard_spring_t set -- whichever is first)
    spr = t.col("yard_spring_t")
    mk = {}
    for name in ("X", "Y"):
        rows_ = []
        for f, ok in zip(presses[name]["_air_frames"], presses[name]["_air_landed"]):
            a, b = fl[flid[f]]
            g_ = f + 1
            while g_ < b and not (spr[g_] > spr[g_ - 1]):
                g_ += 1
            land_f = min(g_, F - 1)
            if not lon[f - 1]:
                continue
            m_body = float(dmark[f - 1])
            l_body = float(near[land_f])
            moved = float(np.hypot(lx[f - 1] - R.x[land_f - 1], lz[f - 1] - R.z[land_f - 1]))
            rows_.append((m_body, l_body, moved, ok, fl_launch[flid[f]]))
        if rows_:
            r_ = np.array([x[:4] for x in rows_], float)
            mk[name] = {"n": len(rows_), "mark_to_body_at_press": dist(r_[:, 0]),
                        "landing_to_body": dist(r_[:, 1]), "landing_from_mark_at_press": dist(r_[:, 2]),
                        "mark_within_1.5_of_a_body": int((r_[:, 0] < 1.5).sum()),
                        "of_those_landed_within_1.5": int(((r_[:, 0] < 1.5) & (r_[:, 1] < 1.5)).sum()),
                        "of_those_contact": int(((r_[:, 0] < 1.5) & (r_[:, 3] > 0)).sum()),
                        "jump_launched": sum(1 for x in rows_ if x[4] == "A")}
    out["air_press_mark_vs_landing"] = mk
    # ---- near at take-off and landing ----
    near = R.near
    to = [near[a - 1] if a > 0 else np.nan for a, b in fl]
    ld = [near[min(b, F - 1)] for a, b in fl]
    out["near_takeoff"] = dist(to)
    out["near_landing"] = dist(ld)
    out["landing_within_1.5"] = round(float(np.mean(np.array(ld) < 1.5)), 3)
    ldA = [x for x, l in zip(ld, fl_launch) if l == "A"]
    toA = [x for x, l in zip(to, fl_launch) if l == "A"]
    out["jumps_only"] = {"near_takeoff": dist(toA), "near_landing": dist(ldA),
                         "landing_within_1.5": round(float(np.mean(np.array(ldA) < 1.5)), 3) if ldA else None}
    out["landing_within_2.2"] = round(float(np.mean(np.array(ld) < 2.2)), 3)
    out["takeoff_within_4"] = round(float(np.mean(np.array(to) < 4.0)), 3)
    # landing vs where the mark said when he took off+3 and at the top
    err3, errtop = [], []
    for a, b in fl:
        if b - a < 8 or b >= F:
            continue
        land = np.array([R.x[b - 1], R.z[b - 1]])
        if lon[a + 2]:
            err3.append(float(np.hypot(lx[a + 2] - land[0], lz[a + 2] - land[1])))
        top = a + int(np.argmax(t.col("f_py")[a:b]))
        if lon[top]:
            errtop.append(float(np.hypot(lx[top] - land[0], lz[top] - land[1])))
    out["mark_error_vs_landing"] = {"at_takeoff_plus_3": dist(err3), "at_the_top": dist(errtop)}
    # ---- steering ----
    tick = R.tick
    vx = np.diff(R.x, prepend=np.nan)
    vz = np.diff(R.z, prepend=np.nan)
    hd = np.arctan2(vz, vx)
    sp = np.hypot(vx, vz)
    groups = {"Up": lambda d: d == DIRS["U"], "Up+side": lambda d: ((d & DIRS["U"]) > 0) & ((d & (DIRS["L"] | DIRS["R"])) > 0),
              "side": lambda d: ((d & DIRS["U"]) == 0) & ((d & (DIRS["L"] | DIRS["R"])) > 0) & ((d & DIRS["D"]) == 0),
              "Down": lambda d: (d & DIRS["D"]) > 0, "none": lambda d: d == 0}
    stc = {}
    for where, msk in (("air", infl & act & tick), ("run_ground", act & tick & ~air & (st == 1))):
        for gn, gf in groups.items():
            for gun in (False, True):
                mm = msk & gf(dirs) & (((pad & BTN["B"]) > 0) == gun)
                fr = np.flatnonzero(mm)
                fr = fr[(fr > 1) & tick[fr - 1] & (sp[fr - 1] > 0.02) & (sp[fr] < 0.7)]
                if where == "air":
                    fr = fr[infl[fr - 1] & (flid[fr - 1] == flid[fr])]
                if len(fr) < 20:
                    continue
                dt = np.degrees(np.abs((hd[fr] - hd[fr - 1] + np.pi) % (2 * np.pi) - np.pi))
                dsp = (sp[fr] - sp[fr - 1]) * 60
                stc[f"{where}:{gn}{':gun' if gun else ''}"] = {"ticks": int(len(fr)), "turn_deg_tick": dist(dt),
                                                               "pace_u_s": dist(sp[fr] * 60), "pace_change_u_s_tick": dist(dsp)}
    out["steering"] = stc
    # lateral reach actually used: landing vs the take-off velocity carried straight for the flight's ticks
    lat = []
    for a, b in fl:
        if a < 2 or b >= F or b - a < 8:
            continue
        v0 = np.array([R.x[a] - R.x[a - 1], R.z[a] - R.z[a - 1]])
        if np.hypot(*v0) < 0.02:
            continue
        n_t = int(tick[a:b].sum())
        pred = np.array([R.x[a - 1], R.z[a - 1]]) + v0 * n_t
        off = np.array([R.x[b - 1], R.z[b - 1]]) - pred
        u = v0 / np.hypot(*v0)
        lat.append((float(off @ u), float(abs(u[0] * off[1] - u[1] * off[0]))))
    lat = np.array(lat)
    if len(lat):
        out["landing_vs_straight_line"] = {"along": dist(lat[:, 0]), "across_abs": dist(lat[:, 1])}
    # ---- blows taken ----
    hp = t.col("p_hp")
    taken = np.flatnonzero((np.diff(hp, prepend=hp[0]) < 0) & R.alive)
    taken = taken[taken < lim]
    after = np.zeros(F, bool)
    for a, b in fl:
        after[b:b + 30] = True
    cls = {"run_air": infl, "run_30_after_landing": after & ~infl, "run_ground_other": (st == 1) & ~infl & ~after,
           "tank": (st == 0) & ~infl & ~after, "boxer": (st == 2) & ~infl & ~after}
    tk = {}
    for k, mk in cls.items():
        n = int(mk[taken].sum())
        fr_ = int((mk & act).sum())
        tk[k] = {"blows_taken": n, "active_frames": fr_, "a_min": round(n / (fr_ / 3600), 2) if fr_ else None}
    out["blows_taken"] = tk
    dead = rise(t.col("f_dead") != 0)
    dead = dead[dead < lim]
    out["deaths"] = [{"frame": int(f), "stance": ("tank", "run", "boxer")[st[f - 1]], "in_run_flight_or_30_after": bool(infl[f - 1] or after[f - 1]),
                      "floor": int(t.col("palace_floor")[f - 1])} for f in dead]
    # ---- per-flight table for friction ranges ----
    rows = []
    xa = set(presses["X"]["_air_frames"]); ya = set(presses["Y"]["_air_frames"])
    for i, (a, b, n) in enumerate(chains):
        nx = sum(1 for f in xa if a <= f < b); ny = sum(1 for f in ya if a <= f < b)
        nr = sum(1 for f in air_sh if a <= f < b)
        hit = any_in(cf_dir, a, b + 8) or any_in(cf_round, a, b + 12)
        rows.append(dict(start=int(a), end=int(b), flights=int(n), X=nx, Y=ny, rounds=int(nr), contact=bool(hit),
                         near_to=round(float(near[a - 1]), 2) if a else None, near_land=round(float(near[min(b, F - 1)]), 2),
                         floor=int(t.col("palace_floor")[a])))
    out["_chains"] = rows
    # minute-by-minute: run share, chains, chains with presses and no contact
    seg = []
    for lo in range(0, lim, 3600):
        hi = min(lim, lo + 3600)
        cs = [r for r in rows if lo <= r["start"] < hi]
        seg.append(dict(lo=lo, hi=hi, run_frames=int((act[lo:hi] & (st[lo:hi] == 1)).sum()), chains=len(cs),
                        pressed_no_contact=sum(1 for r in cs if (r["X"] + r["Y"] + r["rounds"]) and not r["contact"]),
                        pressed_contact=sum(1 for r in cs if (r["X"] + r["Y"] + r["rounds"]) and r["contact"])))
    out["_minutes"] = seg
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trace"); ap.add_argument("--json"); ap.add_argument("--proven", action="store_true")
    a = ap.parse_args()
    o = analyse(a.trace, a.proven)
    if a.json:
        Path(a.json).write_text(json.dumps(o, indent=1, default=float))
    print(json.dumps({k: v for k, v in o.items() if not k.startswith("_") and k != "proof"}, indent=1, default=float))


if __name__ == "__main__":
    main()
