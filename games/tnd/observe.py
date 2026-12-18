"""observe.py -- what a tape of TEAR NOT DEMON shows, as numbers and frame ranges.

zeta/experience.py replays a tape on the law and reads the cells named here
after every frame; observe() turns that trace into the OBSERVED half of an
experiment record. Counts, rates and where in the tape they are -- nothing
about what the player wanted (docs/research/EXPERIENCE-IMPRINTING.md: an observation
is not an intention).

It reads what the build has: a cell a layer lacks is simply not measured.
"""
import numpy as np

PAD = {"up": 1, "down": 2, "left": 4, "right": 8, "a": 16, "b": 32, "x": 64, "y": 128, "l": 256, "r": 512,
       "start": 1024, "select": 2048}
MOVES = ("jab", "cross", "lead_hook", "rear_hook", "special", "lead_uppercut", "rear_uppercut", "gun", "gun_charged")
CELLS = ["px", "pz", "f_mv", "f_sty", "anim", "af", "f_py", "f_evf", "f_c3", "slow_on", "gun_draw", "knob_on", "t_spot",
         "lab_gh", "lab_si", "b_in", "p_hp", "lab_pass", "lab_seln", "bul0_hit", "bul1_hit", "rx_sent"] \
    + [f"e{k}_{c}" for k in range(7) for c in ("st", "hp")] \
    + ["s_rank", "s_combo", "f_dead", "yard_way"]                    # (ASCENSION: the kinetic signature's)
ARRAYS = ["lab_ey", "yard_stance_rank"] + [f"e{k}_pos" for k in range(7)]
ONE = 65536
HEAVY = (4, 5, 6, 8)                                 # the haymaker, the uppercuts, the charged shot: a blow's accent
STANCES = ("tank", "run", "boxer", "targeting")      # f_sty: 0 the tank, 1 the run (L twice), 2 the boxer (L), 3 targeting


def _pad_bits():
    try:
        from zeta import spec
        return {k: getattr(spec, "PAD_" + k.upper()) for k in PAD}
    except Exception:
        return PAD


def _press(held):
    return np.flatnonzero(held[1:] & ~held[:-1]) + 1


def _ranges(mask, least=1):
    """[first, last] frames of each run of a true mask, longest first"""
    edge = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(np.int8), [0]])))
    runs = [(int(a), int(b - 1)) for a, b in zip(edge[::2], edge[1::2]) if b - a >= least]
    return sorted(runs, key=lambda r: r[0] - r[1])


def kinetic(t, start=None, hit=None):
    """ASCENSION (games/tnd/docs/TND-KINETIC.md: "can two players perform nominally the same attacks, yet produce substantially
    different fights?"): the tape along the six dimensions -- space, momentum, time, rhythm, power, contact -- as
    distributions, so two tapes can be set side by side. Measures only; nothing here says what is good."""
    F, mins = t.frames, t.frames / 3600
    out = {}
    alive = (t.col("f_dead") == 0) if t.has("f_dead") else np.ones(F, bool)
    v = d = None
    if t.has("px"):
        x, z = t.col("px") / ONE, t.col("pz") / ONE
        v = np.hypot(np.diff(x, prepend=x[0]), np.diff(z, prepend=z[0])) * 60          # units a second
        v[(v > 40) | ~alive] = np.nan                                                    # (a respawn is not a step)
        q = lambda a, k: round(float(np.nanpercentile(a, k)), 2) if np.isfinite(a).any() else None
        out["momentum"] = {"speed_median": q(v, 50), "speed_p90": q(v, 90), "still_share": round(float(np.nanmean(v < 0.2)), 3),
                           "path_units_a_minute": round(float(np.nansum(v) / 60 / mins), 1)}
        if start is not None and len(start):
            out["momentum"]["speed_at_a_blow_median"] = q(v[start], 50)
            out["momentum"]["speed_at_a_blow_p90"] = q(v[start], 90)
        if t.has("f_sty"):
            sty = t.col("f_sty")
            out["momentum"]["by_stance"] = {n: {"speed_median": q(np.where(sty == k, v, np.nan), 50),
                                                "speed_p90": q(np.where(sty == k, v, np.nan), 90),
                                                "moving_share": round(float((v[(sty == k) & np.isfinite(v)] >= 0.2).mean()), 3)}
                                            for k, n in enumerate(STANCES) if (sty == k).any()}   # (half his run is stood in)
        bodies = [k for k in range(7) if t.has(f"e{k}_pos") and t.has(f"e{k}_st")]
        if bodies:
            d = np.full(F, np.inf)
            for k in bodies:
                p_ = t.arr(f"e{k}_pos") / ONE
                dk = np.hypot(p_[:, 0] - x, p_[:, 1] - z)
                d = np.minimum(d, np.where(t.col(f"e{k}_st") == 1, dk, np.inf))
            d[~np.isfinite(d) | ~alive] = np.nan
            out["space"] = {"nearest_standing_median": q(d, 50), "within_two_units_share": round(float(np.nanmean(d < 2.0)), 3),
                            "beyond_six_units_share": round(float(np.nanmean(d > 6.0)), 3)}
    if t.has("f_py"):
        out.setdefault("space", {})["in_the_air_share"] = round(float((t.col("f_py") > 0).mean()), 3)
    if t.has("f_sty"):
        sty = t.col("f_sty")
        ch = np.flatnonzero(sty[1:] != sty[:-1]) + 1
        out["stance_changes"] = {"a_minute": round(len(ch) / mins, 1),
                                 "from_to": {f"{STANCES[a]}>{STANCES[b]}": int(((sty[ch - 1] == a) & (sty[ch] == b)).sum())
                                             for a in range(4) for b in range(4) if a != b and ((sty[ch - 1] == a) & (sty[ch] == b)).any()},
                                 "held_seconds_median": round(float(np.median(np.diff(np.concatenate([[0], ch, [F]]))) / 60), 2)}
    if t.has("slow_on"):
        sl = t.col("slow_on") != 0
        out["time"] = {"slowed_share": round(float(sl.mean()), 3), "slowings_a_minute": round(len(_press(sl)) / mins, 1)}
    if start is not None and len(start) > 2:
        gap = np.diff(start)
        inside = gap[gap <= 120]                                                          # (within a fight's breath: 2 s)
        mv = t.col("f_mv")
        acc = sum(1 for i in range(2, len(start)) if mv[start[i]] in HEAVY and start[i] - start[i - 2] <= 120
                  and mv[start[i - 1]] not in HEAVY and mv[start[i - 2]] not in HEAVY)
        r = {"blow_gap_frames_median": int(np.median(inside)) if len(inside) else None,
             "blow_gap_iqr": [int(np.percentile(inside, 25)), int(np.percentile(inside, 75))] if len(inside) else None,
             "evenness_cv": round(float(np.std(inside) / np.mean(inside)), 2) if len(inside) else None,
             "pauses_1_to_3_s_a_minute": round(int(((gap > 60) & (gap <= 180)).sum()) / mins, 1),
             "accents_a_minute": round(acc / mins, 1)}
        if len(inside) > 8:                                                               # (the gaps' own shape, coarse)
            h, _ = np.histogram(inside, bins=(0, 8, 12, 16, 20, 25, 30, 40, 60, 121))
            r["gap_histogram_8_12_16_20_25_30_40_60_120"] = [int(c) for c in h]
        out["rhythm"] = r
    if t.has("s_rank"):
        rk = t.col("s_rank")
        out["power"] = {"rank_share": {str(int(k)): round(float((rk == k).mean()), 3) for k in np.unique(rk)}}
        if t.has("yard_stance_rank"):
            out["power"]["each_stance_at_sss_share"] = [round(float((t.arr("yard_stance_rank")[:, k] >= 6).mean()), 3) for k in range(3)]
    # THE SITUATION GRAPH (TND-KINETIC II §8: nodes are physical situations, edges the ways out of them; "reset-
    # oriented combat" returns to a common condition, "kinetic combat" branches). A situation, coarse on purpose so
    # tiny numbers cannot inflate it: stance x on the ground or in the air x still or moving x a standing body within
    # two units or not x what his body is doing (the anim word). NEUTRAL: the tank, on the ground, still, idle.
    if t.has("f_sty") and t.has("anim") and t.has("f_py") and "momentum" in out:
        mov = np.nan_to_num(v, nan=0.0) >= 0.2
        near = np.nan_to_num(d, nan=99.0) < 2.0 if "space" in out and "nearest_standing_median" in out["space"] else np.zeros(F, bool)
        sit = (((t.col("f_sty") * 2 + (t.col("f_py") > 0)) * 2 + mov) * 2 + near) * 16 + np.clip(t.col("anim"), 0, 15)
        sit = np.where(alive, sit, -1)
        ch = np.flatnonzero((sit[1:] != sit[:-1]) & (sit[1:] >= 0) & (sit[:-1] >= 0)) + 1
        edges = sit[ch - 1] * 4096 + sit[ch]
        if len(edges):
            u, c = np.unique(edges, return_counts=True)
            pr = c / c.sum()
            src = u // 4096
            neutral = (sit[ch] // 16 == 0) & (sit[ch] % 16 == 0)
            out["situations"] = {"visited": int(len(np.unique(sit[sit >= 0]))), "edges_used": int(len(u)),
                                 "edge_entropy_bits": round(float(-(pr * np.log2(pr)).sum()), 2),
                                 "ways_out_of_a_situation_mean": round(float(len(u) / len(np.unique(src))), 2),
                                 "changes_a_minute": round(len(ch) / mins, 1),
                                 "back_to_neutral_share": round(float(neutral.mean()), 3)}
    if hit is not None and len(hit):
        # EXPRESSIVE RECOVERY (II §9): a blow that met nothing in its 14 frames, then a blow that landed within 30
        # more, without passing through the neutral situation between
        if start is not None and len(start) and "situations" in out:
            landed = np.zeros(F, bool)
            landed[hit] = True
            cum = np.concatenate([[0], np.cumsum(landed)])
            neu = np.concatenate([[0], np.cumsum((sit // 16 == 0) & (sit % 16 == 0))])
            miss = [f for f in start if cum[min(F, f + 14)] - cum[f] == 0]
            rec = sum(1 for f in miss if cum[min(F, f + 44)] - cum[min(F, f + 14)] > 0 and neu[min(F, f + 44)] - neu[f] == 0)
            out["recovery"] = {"blows_that_met_nothing": len(miss), "then_a_landed_blow_unbroken": rec,
                               "share": round(rec / len(miss), 3) if miss else None}
        bodies = [k for k in range(7) if t.has(f"e{k}_pos") and t.has(f"e{k}_hp")]
        sent = []
        for f in hit:
            for k in bodies:
                hp = t.col(f"e{k}_hp")
                if f < F and hp[f] < hp[f - 1]:
                    p_ = t.arr(f"e{k}_pos")
                    g = min(F - 1, f + 30)
                    sent.append(float(np.hypot(*(p_[g, :2] - p_[f - 1, :2])) / ONE))
        if sent:
            sent = np.asarray(sent)
            out["contact"] = {"bodies_struck": len(sent), "sent_units_median": round(float(np.median(sent)), 2),
                              "sent_units_p90": round(float(np.percentile(sent, 90)), 2),
                              "sent_over_three_units": int((sent > 3).sum())}
    return out


def observe(t):
    P = _pad_bits()
    pad, F = t.pad, t.frames
    held = {k: (pad & v) != 0 for k, v in P.items()}
    mins = F / 3600
    out = {"minutes": round(mins, 2)}
    out["buttons"] = {k: {"presses": int(len(_press(h))), "held_share": round(float(h.mean()), 3)} for k, h in held.items()
                      if k in ("a", "b", "x", "y", "l", "r", "select")}
    out["held_together_share"] = {f"{a}+{b}": round(float((held[a] & held[b]).mean()), 3)
                                  for a, b in (("l", "r"), ("b", "r"), ("y", "b"), ("x", "a"), ("l", "a"))}
    if t.has("slow_on"):
        out["slowed_share"] = round(float((t.col("slow_on") != 0).mean()), 3)
    if t.has("f_sty"):
        s = t.col("f_sty")
        out["stance_share"] = {n: round(float((s == k).mean()), 3) for k, n in enumerate(STANCES)}
    if not (t.has("anim") and t.has("f_mv") and t.has("af")):
        return out
    anim, mv, af = t.col("anim"), t.col("f_mv"), t.col("af")
    start = np.flatnonzero((anim[1:] == 2) & ((anim[:-1] != 2) | (af[1:] < af[:-1]))) + 1      # a blow begins
    out["blows"] = {"thrown": int(len(start)), "a_minute": round(len(start) / mins, 1),
                    "by_move": {MOVES[k]: int((mv[start] == k).sum()) for k in range(len(MOVES)) if (mv[start] == k).any()}}
    if t.has("slow_on"):
        out["blows"]["begun_in_slowed_time_share"] = round(float((t.col("slow_on")[start] != 0).mean()), 3) if len(start) else 0
    bodies = [k for k in range(7) if t.has(f"e{k}_hp")]
    if bodies:
        hp = np.stack([t.col(f"e{k}_hp") for k in bodies], 1)
        st = np.stack([t.col(f"e{k}_st") for k in bodies], 1)
        hit = np.flatnonzero((np.diff(hp, axis=0) < 0).any(1)) + 1
        out["bodies"] = {"blows_landed": int(len(hit)), "landed_a_minute": round(len(hit) / mins, 1),
                         "put_down": int(((st[1:] == 2) & (st[:-1] == 1)).sum())}
        # JAB STRINGS: presses of the jab less than half a second apart; how many of a string's landed before one missed
        jabs = start[np.isin(mv[start], (0, 1))]
        strings = np.split(jabs, np.flatnonzero(np.diff(jabs) > 30) + 1) if len(jabs) else []
        by, long_ = {}, []
        for s in strings:
            landed = [bool(((hit >= f) & (hit < f + 14)).any()) for f in s]
            if not len(s) or not landed[0]:
                continue
            run = next((i for i, ok in enumerate(landed) if not ok), len(landed))
            by.setdefault(min(len(s), 8), []).append(run)
            if run >= 5:
                long_.append([int(s[0]), int(s[-1]), int(run)])
        out["jab_strings"] = {"that_began_with_a_hit": int(sum(len(v) for v in by.values())),
                              "mean_landed_in_a_row_by_length": {str(k): round(float(np.mean(v)), 2) for k, v in sorted(by.items())},
                              "five_or_more_in_a_row": {"count": len(long_), "frames": sorted(long_, key=lambda r: -r[2])[:8]}}
        if t.has("lab_ey"):
            ey = t.arr("lab_ey") / 65536
            up = ey.max(1)
            out["bodies"]["highest_thrown"] = round(float(up.max()), 2)
            out["bodies"]["frames_one_was_above_half_a_unit"] = int((up > 0.5).sum())
            out["bodies"]["above_three_units"] = {"frames": int((up > 3.0).sum()), "ranges": [list(r) for r in _ranges(up > 3.0)[:6]]}
            out["bodies"]["struck_in_the_air"] = int((up[np.clip(hit - 1, 0, F - 1)] > 0.05).sum())
    # THE PASS: Y pressed with B down (or let go within 8 frames), and B pressed with Y down
    def recent(h, f, n=8):
        return bool(h[max(0, f - n):f + 1].any())
    y_on_b = [int(f) for f in _press(held["y"]) if recent(held["b"], f)]
    b_on_y = [int(f) for f in _press(held["b"]) if recent(held["y"], f)]
    x_on_a = [int(f) for f in _press(held["x"]) if recent(held["a"], f)]
    out["passes"] = {"y_with_b_held": {"count": len(y_on_b), "frames": y_on_b[:40]},
                     "b_with_y_held": {"count": len(b_on_y)}, "x_with_a_held": {"count": len(x_on_a)}}
    if t.has("slow_on") and y_on_b:
        out["passes"]["y_with_b_held"]["in_slowed_time"] = int((t.col("slow_on")[y_on_b] != 0).sum())
    if t.has("f_sty") and y_on_b:
        s = t.col("f_sty")[y_on_b]
        out["passes"]["y_with_b_held"]["stance"] = {n: int((s == k).sum()) for k, n in enumerate(STANCES)}
    if t.has("lab_pass"):                                # (P44: the pass's own moves, as the cart named them)
        k = t.col("lab_pass")
        out["passes"]["thrown_as"] = {"the_boxers_stun": int(((k[1:] == 1) & (k[:-1] != 1)).sum()),
                                      "the_runs_tackle": int(((k[1:] == 2) & (k[:-1] != 2)).sum())}
    if t.has("lab_seln"):                                # (P44: Y under a held X steps the choice; letting X go throws it)
        n = t.col("lab_seln")
        thrown = n[:-1][(n[1:] == 0) & (n[:-1] > 0)]
        out["special_chosen_under_a_held_jab"] = {"steps": int((n[1:] > n[:-1]).sum()), "thrown": int(len(thrown)),
                                                  "as": {m: int((thrown == i + 1).sum())
                                                         for i, m in enumerate(("lead_hook", "rear_uppercut", "haymaker"))}}
    if t.has("bul0_hit"):                                # (P44: a round's word carries 256 when its mark was within 2.6 units)
        cq = 0
        for b in ("bul0_hit", "bul1_hit"):
            h = t.col(b)
            cq += int(((h[1:] != h[:-1]) & ((h[1:] & 256) != 0)).sum())
        out["close_quarters_rounds_at_least"] = cq       # (two alike in a row on one slot count once)
    if t.has("f_py"):
        py = t.col("f_py")
        out["jumps"] = int(((py[1:] > 0) & (py[:-1] == 0)).sum())
    if t.has("f_evf"):
        e = t.col("f_evf")
        out["dodges_and_flips"] = int(((e[1:] > 0) & (e[:-1] == 0)).sum())
    if t.has("lab_si"):
        si = t.col("lab_si")
        out["structures"] = {"minutes_on_one": round(float((si >= 0).mean() * mins), 2),
                             "frames_on_each": {str(int(k)): int(v) for k, v in zip(*np.unique(si[si >= 0], return_counts=True))},
                             "highest_stood": round(float(t.col("lab_gh").max() / 65536), 2)}
    if t.has("knob_on"):
        out["tuner_open_minutes"] = round(float((t.col("knob_on") != 0).mean() * mins), 2)
    out["kinetic"] = kinetic(t, start, hit if bodies else None)
    if t.has("gun_draw") and held["b"].any():
        b = held["b"]
        out["b_held"] = {"share": round(float(b.mean()), 3),
                         "of_which": {n: round(float((b & m).sum() / b.sum()), 3) for n, m in
                                      (("standing", anim == 0), ("walking", anim == 1), ("running", anim == 5))}}
    return out
