"""k5_kinetic.py -- which of the kinetic cart's candidates FIRED in his play, and what he did next (host side only).

    PYTHONPATH=$PWD python3 games/tnd/measure/k5_kinetic.py TRACE.npz [--json OUT.json] [--after 30] [--end F]

TRACE.npz is a `signature.py trace` of a tape on its own kept cart (the trace reads the kinetic cells where the cart
has them: runcarry_d, recover, kin_drive_a, tyrant_phase, step_m, walk_v, f_evk, kin_sweep_pose ...). A candidate whose
cell the cart does not hold is reported "not on this cart", never zero.

WHAT "FIRED" MEANS, per candidate, read from the cells the candidate itself writes or reads (gen_tnd.py):
  RUNCARRY  the frame the run is entered (f_frun 0 -> 1); runcarry_d is what of the walk's ground went his way.
            "carried" = runcarry_d over 1 unit a second; "raised the pace" = runcarry_d above the frame before's f_spd.
  WALKBLOW  a fist swing begun in the tank (anim -> 2, f_sty 0, f_mv under gun) with walk_v over 0.2 units a second on
            the frame before: the walk he had goes into his velocity.
  DRIVE     a frame his fist met a body (yard_struck_by gained a bit, f_mv under gun) with kin_drive_a > 0: his approach
            added to the body's send (capped at the blow's own send).
  RECOVER   frames `recover` is 1 (the pad kept the blow's way: follow-through) or 2 (held against it: plant); one event
            per swing, its kind the first nonzero value.
  KICKDIR   kin_sweep_pose rose from 0 (the flip's kick began); f_evk says which way (0 fwd, 1 back, 2 left, 3 right).
            The shape only: a pose. Read from the cells it uses; the cart's poses themselves are not checked here.
  STEPRATE  (with BEATSTEP=0) presentation only: the boxer's step paced by ground. Usage = boxer ground frames moving.
  TYRANT    tyrant_phase changes (1 anchor, 2 pursuer, 3 counterfighter) -- only where the cart has the cell. The
            Tyrant himself (e6, the double) is on every floor of every cart and only his going ends a floor; every
            fifth floor is the Judgment (palace_judge_n 0), him alone with whoever was left. `runs` counts both.
AFTER (the next --after frames, wall clock): the pad's presses (buttons going DOWN, from the tape's pad word -- what he
pressed, not what a move cell says), the stance(s) he was in, the next swing and its move cell, direct contacts.
A CHAIN is one candidate's event followed within --after frames by another's (DRIVE after WALKBLOW, etc.), plus
DRIVE followed by the same body striking a wall (kin_fly_walled) or another body (yard_bowled).
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import signature as S                                          # noqa: E402

ONE = 65536
BTN = ((16, "A"), (32, "B"), (64, "X"), (128, "Y"), (256, "L"), (512, "R"), (1, "U"), (2, "D"), (4, "Lf"), (8, "Rt"))
FACE = (16, 32, 64, 128, 256, 512)


def presses(pad, a, b):
    """buttons going down in frames a..b-1, in order (shoulders and face buttons; the d-pad as what was held)"""
    out = []
    for f in range(max(a, 1), b):
        dn = int(pad[f]) & ~int(pad[f - 1])
        for bit, n in BTN:
            if bit in FACE and dn & bit:
                out.append(n)
    return out


def dpad(word):
    s = "".join(n for bit, n in BTN if bit < 16 and word & bit)
    return s or "-"


def held_face(word):
    return "+".join(n for bit, n in BTN if bit in FACE and word & bit) or "-"


class K:
    def __init__(self, path, after=30, end=None):
        self.t = S.Trace(path)
        self.R = S.Read(self.t)
        self.after = after
        self.end = self.R.F if end is None else min(end, self.R.F)
        t, R = self.t, self.R
        self.pad = t.pad
        anim, af = t.col("anim"), t.col("af")
        sw = np.flatnonzero((anim[1:] == 2) & ((anim[:-1] != 2) | (af[1:] < af[:-1]))) + 1
        self.sw = sw[R.active[sw] & (sw < self.end)]
        self.mv = t.col("f_mv")
        self.dset = np.zeros(R.F + 1, int)
        direct = np.isin(R.c_cause, S.DIRECT)
        np.add.at(self.dset, R.c_f[direct], 1)
        self.dcum = np.concatenate([[0], np.cumsum(self.dset)])

    def has(self, n):
        return self.t.has(n)

    def window(self, f):
        """what he did in the `after` frames after frame f"""
        R, a, b = self.R, f, min(self.end, f + 1 + self.after)
        nxt = self.sw[(self.sw > f) & (self.sw < b)]
        st = R.stance[a:b]
        seq = [S.STANCE[int(st[0])]] + [S.STANCE[int(x)] for i, x in enumerate(st[1:]) if x != st[i]]
        ev = self.t.col("f_evf")
        return {"presses": presses(self.pad, a + 1, b),
                "dpad_at": dpad(int(self.pad[f])),
                "stances": ">".join(seq),
                "next_move": (S.MOVES[int(self.mv[nxt[0]])] if 0 <= self.mv[nxt[0]] < len(S.MOVES) else str(int(self.mv[nxt[0]])))
                if len(nxt) else None,
                "next_move_in": int(nxt[0] - f) if len(nxt) else None,
                "swings": int(len(nxt)),
                "direct_contacts": int(self.dcum[b] - self.dcum[a + 1]),
                "air": bool(R.air[a + 1:b].any()),
                "evade": bool(((ev[a + 1:b] > 0) & (ev[a:b - 1] == 0)).any()),
                "died": bool((self.t.col("f_dead")[a:b] > 0).any())}

    # ---- the candidates ----------------------------------------------------------------------------------------
    def events(self):
        t, R = self.t, self.R
        ok = R.active.copy()
        ok[self.end:] = False
        ev = {}
        # RUNCARRY
        if self.has("runcarry_d"):
            fr = t.col("f_frun")
            ent = np.flatnonzero((fr[1:] == 1) & (fr[:-1] != 1)) + 1
            ent = ent[ok[ent]]
            d, spd = t.col("runcarry_d"), t.col("f_spd")
            ev["RUNCARRY"] = [{"f": int(f), "carried_ups": round(d[f] * 60 / ONE, 2),
                               "carried": bool(d[f] * 60 / ONE > 1.0), "raised_pace": bool(d[f] > spd[f - 1]),
                               "written": bool(d[f] != d[f - 1])} for f in ent]
        # WALKBLOW
        if self.has("walk_v"):
            wv, sty = t.col("walk_v"), t.col("f_sty")
            lst = []
            for f in self.sw:
                if sty[f] == 0 and t.col("f_frun")[f] != 1 and self.mv[f] < 7:
                    w = wv[f - 1] * 60 / ONE
                    lst.append({"f": int(f), "walk_ups": round(w, 2), "fired": bool(w > 0.2),
                                "move": S.MOVES[int(self.mv[f])]})
            ev["WALKBLOW_all_tank_fist_swings"] = lst
            ev["WALKBLOW"] = [e for e in lst if e["fired"]]
        # DRIVE
        if self.has("kin_drive_a"):
            kd = t.col("kin_drive_a")
            bb = R.blow_bit
            fs, ks = np.nonzero(bb)
            lst, seen = [], set()
            for f, k in zip(fs, ks):
                if not ok[f] or self.mv[f] >= 7 or f in seen:
                    continue
                seen.add(int(f))
                lst.append({"f": int(f), "k": int(k), "drive": round(kd[f] / ONE, 4), "fired": bool(kd[f] > 0),
                            "move": S.MOVES[int(self.mv[f])] if 0 <= self.mv[f] < len(S.MOVES) else str(int(self.mv[f])),
                            "stance": S.STANCE[int(R.stance[f])]})
            ev["DRIVE_all_fist_contact_frames"] = lst
            ev["DRIVE"] = [e for e in lst if e["fired"]]
        # RECOVER
        if self.has("recover"):
            rc = t.col("recover")
            lst = []
            for i, f in enumerate(self.sw):
                nx = self.sw[i + 1] if i + 1 < len(self.sw) else min(self.end, f + 120)
                seg = rc[f:nx]
                nz = np.flatnonzero(seg)
                if len(nz):
                    g = f + int(nz[0])
                    lst.append({"f": int(g), "swing_f": int(f), "kind": "follow" if rc[g] == 1 else "plant",
                                "frames_1": int((seg == 1).sum()), "frames_2": int((seg == 2).sum()),
                                "move": S.MOVES[int(self.mv[f])] if 0 <= self.mv[f] < len(S.MOVES) else str(int(self.mv[f])),
                                "stance": S.STANCE[int(R.stance[f])], "dpad": dpad(int(self.pad[g]))})
            ev["RECOVER"] = lst
            ev["RECOVER_eligible_swings"] = int(sum(1 for f in self.sw if self.mv[f] < 7 and R.stance[f] != 1))
        # KICKDIR (the sweep's pose begun)
        if self.has("kin_sweep_pose"):
            sp, ek = t.col("kin_sweep_pose"), t.col("f_evk")
            r = np.flatnonzero((sp[1:] > 0) & (sp[:-1] == 0)) + 1
            r = r[ok[r] | R.alive[r]]
            r = r[r < self.end]
            ev["KICKDIR"] = [{"f": int(f), "way": {0: "forward", 1: "back", 2: "left", 3: "right"}.get(int(min(ek[f], 3)), str(ek[f])),
                              "evk": int(ek[f])} for f in r]
        # STEPRATE: boxer steps on the ground (presentation)
        if self.has("step_m"):
            m = ok & (R.stance == 2) & ~R.air & (np.nan_to_num(R.v) > 0.2)
            ev["STEPRATE_frames"] = {"boxer_ground_moving_frames": int(m.sum()), "of_active": int(ok.sum()),
                                     "boxer_active_frames": int((ok & (R.stance == 2)).sum())}
        # TYRANT
        if self.has("tyrant_phase"):
            tp = t.col("tyrant_phase")
            ch = np.flatnonzero(tp[1:] != tp[:-1]) + 1
            ev["TYRANT"] = [{"f": int(f), "phase": int(tp[f]), "was": int(tp[f - 1])} for f in ch if f < self.end]
        return ev

    # ---- the run's facts (effectiveness, kept apart) -------------------------------------------------------------
    def runs(self):
        t, R = self.t, self.R
        mode, dead = t.col("mode"), t.col("f_dead")
        fl = t.col("palace_floor")
        died = np.flatnonzero((dead[1:] > 0) & (dead[:-1] == 0) & (mode[1:] == 1)) + 1
        died = died[died < self.end]
        alive = R.alive.copy()
        alive[self.end:] = False
        runs = []
        joined = []
        for a, b in S._runs(alive):
            # (one run of the palace: a pause or a record mid-move parts the alive frames, a death or a new run does not
            # join -- no death between, and the floor did not go back)
            if joined and not ((died > joined[-1][1]) & (died < a)).any() and fl[a] >= fl[joined[-1][1]] and \
                    (a - joined[-1][1] <= 5 or (mode[joined[-1][1]:a] == 1).all()):
                joined[-1][1] = b
            else:
                joined.append([a, b])
        for a, b in joined:
            if b - a < 600:
                continue
            act = R.active[a:b + 1]
            rk = t.col("s_rank")[a:b + 1][act] if act.any() else np.array([0])
            e6 = (R.st[a:b + 1, 6] != 0) & R.sane[a:b + 1]
            # THE TYRANT (e6, the double: on every floor, and only his going ends it; every fifth floor he stands
            # alone -- the Judgment). A floor where no other body ever stood is counted a Judgment.
            fls = fl[a:b + 1]
            judg, cleared = [], 0
            for v in sorted(set(int(x) for x in fls)):
                m = (fls == v) & R.sane[a:b + 1]
                if m.sum() < 60:
                    continue
                if v > 0 and t.has("palace_judge_n") and np.median(t.col("palace_judge_n")[a:b + 1][m]) == 0:
                    judg.append(v)                     # (palace_judge_n is set to 0 on the floor of a Judgment)
            st6 = R.st[a:b + 1, 6]
            cleared = int(((st6[1:] == 0) & (st6[:-1] != 0) & R.sane[a + 1:b + 1] & R.sane[a:b]).sum())
            runs.append({"tyrant_gone_count": cleared, "judgment_floors": judg,"frames": [int(a), int(b)], "minutes": round((b - a + 1) / 3600, 2),
                         "active_minutes": round(int(act.sum()) / 3600, 2),
                         "floor_first_last_max": [int(fl[a]), int(fl[b]), int(fl[a:b + 1].max())],
                         "ended_in_death": bool(any(b - 5 <= d <= b + 5 for d in died)),
                         "rank_mean_max": [round(float(rk.mean()), 2), int(rk.max())],
                         "rank_share_at_6": round(float((rk >= 6).mean()), 3),
                         "e6_present_frames": int(e6.sum()),
                         "e6_floors": sorted(set(int(x) for x in fl[a:b + 1][e6])) if e6.any() else []})
        return {"deaths": int(len(died)), "death_frames": [int(x) for x in died], "runs": runs,
                "best_rank_cell_end": int(t.col("palace_best_rank")[self.end - 1]) if self.has("palace_best_rank") else None}


def summarise(k, ev):
    out = {}
    for name, lst in ev.items():
        if not isinstance(lst, list) or name.endswith("_all_fist_contact_frames") or name.endswith("_all_tank_fist_swings"):
            out[name] = lst if not isinstance(lst, list) else len(lst)
            continue
        ws = [k.window(e["f"]) for e in lst]
        n = len(lst)
        s = {"count": n, "a_minute_of_active": round(n / (k.R.active[:k.end].sum() / 3600), 2) if n else 0}
        if n:
            s["next_move"] = Counter(w["next_move"] or "none" for w in ws).most_common(6)
            s["next_move_in_median"] = S._q([w["next_move_in"] for w in ws if w["next_move_in"] is not None], 50, 0)
            s["dpad_at_event"] = Counter(w["dpad_at"] for w in ws).most_common(5)
            s["first_press"] = Counter((w["presses"][0] if w["presses"] else "none") for w in ws).most_common(6)
            s["press_strings_top"] = Counter(" ".join(w["presses"][:4]) or "none" for w in ws).most_common(6)
            s["stances_top"] = Counter(w["stances"] for w in ws).most_common(5)
            s["with_direct_contact"] = sum(1 for w in ws if w["direct_contacts"])
            s["direct_contacts_total"] = sum(w["direct_contacts"] for w in ws)
            s["went_airborne"] = sum(1 for w in ws if w["air"])
            s["evaded"] = sum(1 for w in ws if w["evade"])
            s["died_within"] = sum(1 for w in ws if w["died"])
        out[name] = s
    # candidate-specific
    if "RUNCARRY" in ev and ev["RUNCARRY"]:
        rc = ev["RUNCARRY"]
        out["RUNCARRY"]["carried_over_1ups"] = sum(e["carried"] for e in rc)
        out["RUNCARRY"]["raised_pace"] = sum(e["raised_pace"] for e in rc)
        out["RUNCARRY"]["carried_ups"] = S._dist([e["carried_ups"] for e in rc if e["carried"]])
    if "WALKBLOW" in ev:
        allw = ev["WALKBLOW_all_tank_fist_swings"]
        out["WALKBLOW"]["of_tank_fist_swings"] = len(allw)
        out["WALKBLOW"]["walk_ups"] = S._dist([e["walk_ups"] for e in ev["WALKBLOW"]])
        out["WALKBLOW"]["by_move"] = Counter(e["move"] for e in ev["WALKBLOW"]).most_common()
    if "DRIVE" in ev:
        alld = ev["DRIVE_all_fist_contact_frames"]
        out["DRIVE"]["of_fist_contact_frames"] = len(alld)
        out["DRIVE"]["drive_units"] = S._dist([e["drive"] for e in ev["DRIVE"]], 4)
        out["DRIVE"]["by_stance"] = Counter(e["stance"] for e in ev["DRIVE"]).most_common()
        out["DRIVE"]["by_stance_all_fist_contacts"] = Counter(e["stance"] for e in alld).most_common()
        out["DRIVE"]["by_move"] = Counter(e["move"] for e in ev["DRIVE"]).most_common()
    if "RECOVER" in ev and ev["RECOVER"]:
        out["RECOVER"]["by_kind"] = Counter(e["kind"] for e in ev["RECOVER"]).most_common()
        out["RECOVER"]["by_kind_stance"] = Counter(f'{e["kind"]}/{e["stance"]}' for e in ev["RECOVER"]).most_common()
        out["RECOVER"]["by_move"] = Counter(e["move"] for e in ev["RECOVER"]).most_common()
        for kind in ("follow", "plant"):
            sub = [e for e in ev["RECOVER"] if e["kind"] == kind]
            ws = [k.window(e["f"]) for e in sub]
            out["RECOVER"][f"{kind}_next_move"] = Counter(w["next_move"] or "none" for w in ws).most_common(5)
            out["RECOVER"][f"{kind}_with_contact"] = sum(1 for w in ws if w["direct_contacts"])
            out["RECOVER"][f"{kind}_n"] = len(sub)
    if "KICKDIR" in ev and ev["KICKDIR"]:
        out["KICKDIR"]["by_way"] = Counter(e["way"] for e in ev["KICKDIR"]).most_common()
        out["KICKDIR"]["evk_raw"] = Counter(e["evk"] for e in ev["KICKDIR"]).most_common()
    return out


def chains(k, ev, after=30):
    """one candidate's event followed within `after` frames by another's"""
    names = [n for n in ("RUNCARRY", "WALKBLOW", "DRIVE", "RECOVER", "KICKDIR", "TYRANT") if ev.get(n)]
    fr = {n: np.array(sorted(e["f"] for e in ev[n])) for n in names}
    pairs, ex = Counter(), {}
    for a in names:
        for b in names:
            for f in fr[a]:
                j = fr[b][(fr[b] > f) & (fr[b] <= f + after)]
                if len(j):
                    pairs[f"{a}>{b}"] += 1
                    ex.setdefault(f"{a}>{b}", []).append([int(f), int(j[0])])
    # DRIVE -> the same body into a wall or a body
    wall_body = Counter()
    wex = []
    if ev.get("DRIVE"):
        t = k.t
        kw = t.arr("kin_fly_walled") if t.has("kin_fly_walled") else None
        yb = t.arr("yard_bowled") if t.has("yard_bowled") else None
        for e in ev["DRIVE"]:
            f, b = e["f"], e["k"]
            hi = min(k.end, f + after + 1)
            w = kw is not None and (np.diff(kw[f:hi, b]) > 0).any()
            bo = yb is not None and (np.diff(yb[f:hi, b]) > 0).any()
            wall_body["wall"] += bool(w)
            wall_body["body"] += bool(bo)
            if w or bo:
                wex.append([f, b, "wall" if w else "body"])
        # the same for fist contacts without drive, as the comparison
        nd = [e for e in ev["DRIVE_all_fist_contact_frames"] if not e["fired"]]
        c0 = Counter()
        for e in nd:
            f, b = e["f"], e["k"]
            hi = min(k.end, f + after + 1)
            c0["wall"] += bool(kw is not None and (np.diff(kw[f:hi, b]) > 0).any())
            c0["body"] += bool(yb is not None and (np.diff(yb[f:hi, b]) > 0).any())
        wall_body = {"with_drive": dict(wall_body), "of_drive": len(ev["DRIVE"]),
                     "without_drive": dict(c0), "of_without": len(nd)}
    # three-step: RUNCARRY or WALKBLOW -> DRIVE -> wall/body
    return {"pairs": dict(pairs.most_common()), "examples": {p: v[:6] for p, v in ex.items()},
            "drive_then_same_body_into_wall_or_body": wall_body, "drive_wall_body_examples": wex[:12]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("trace"), ap.add_argument("--json"), ap.add_argument("--after", type=int, default=30)
    ap.add_argument("--end", type=int, help="read only frames before this (e.g. a trace's proven_to_frame)")
    a = ap.parse_args(argv)
    k = K(a.trace, a.after, a.end)
    ev = k.events()
    missing = [n for n, c in (("RUNCARRY", "runcarry_d"), ("WALKBLOW", "walk_v"), ("DRIVE", "kin_drive_a"),
                              ("RECOVER", "recover"), ("KICKDIR", "kin_sweep_pose"), ("STEPRATE", "step_m"),
                              ("TYRANT", "tyrant_phase")) if not k.has(c)]
    out = {"trace": a.trace, "proof": k.t.proof, "frames_read": [0, k.end], "after_frames": a.after,
           "not_on_this_cart (no cell)": missing,
           "active_frames": int(k.R.active[:k.end].sum()),
           "usage": summarise(k, ev), "chains": chains(k, ev, a.after), "runs": k.runs(),
           "events": {n: v for n, v in ev.items() if isinstance(v, list) and not n.endswith("_all_fist_contact_frames")
                      and not n.endswith("_all_tank_fist_swings")}}
    text = json.dumps(out, indent=1, default=int)
    if a.json:
        Path(a.json).write_text(text)
        print(json.dumps({k_: v for k_, v in out.items() if k_ != "events"}, indent=1, default=int))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
