"""signature.py -- K5 (games/tnd/docs/TND-INCARNATION.md, section 7): the fighting signature as a FEATURE LEDGER.

Host side only. Raw measurements along the six dimensions (space, momentum, time, rhythm, power, contact), each with
its count, its denominator and its time domain; the stance-transition graph; whole run and 60-second segments. No
normalised score, nothing about skill or intention: what a cell cannot tell apart is labelled "ambiguous" and what had
no opportunity is "not measured" (None), never zero.

    PYTHONPATH=$PWD python3 games/tnd/measure/signature.py trace CART.zol TAPE.ztp OUT.npz --card4 START.card4.bin \
        --film FILM.bin [--music tnd-music.bin] [--expect END.card4.bin]
    PYTHONPATH=$PWD python3 games/tnd/measure/signature.py ledger TRACE.npz [--json OUT.json] [--window 60]
    PYTHONPATH=$PWD python3 games/tnd/measure/signature.py compare A.npz B.npz ... [--md OUT.md]

`trace` replays the tape on the law and proves the replay is the session by the tape's seals, as far as they hold. The
seal is a running fold, so the first that parts ends the proof: frames up to `proven_to_frame` ARE the session; what is
after is the same pads on a machine no longer shown to be the Pocket's. The save the session left (--expect) is a
second, weaker check. A trace says all this in its own file; `ledger` repeats it; `--proven` reads only proven frames.
What was seen, 2026-12-07: the seal at a tape's LAST frame parted on both tapes that were otherwise whole (5,348 of
5,349; 9,167 of 9,168); on 20261207-144614 the seals part seven frames after his first death; the card's files fold
into the seal (the same tape with another day's tnd-music.bin parts at frame 393), and a film is only read by the cart
that stamped it (give --film the file whose word 2 is the cart's best_stamp, or the title differs and no seal holds).

THE CLOCKS (stated with every figure):
  wall    every frame of active combat, 60 a second: the player's own hands
  free    wall frames the world's stop (f_stop) did not hold -- a frame is HELD when f_stop was nonzero as it began
  tick    free frames on which the fight ran: in slowed time (slow_on) it runs when f_skip is 0, one frame in three
ACTIVE COMBAT: mode == 1, the title's film not playing (film_state == 0), f_dead == 0, not paused, at least one body standing (e*_st == 1), and no body's record
mid-move (a record being rewritten shows a state that is no state for a frame; those frames are left out).

A CONTACT is one body on one frame losing hp (1..100) or flashing (e*_fl set to 8 from less). Its CAUSE, from cells:
  blow    yard_struck_by gained that body's bit on that frame (his fist, foot or slide met it)
  floor   yard_jolt of that body was set (he struck it where it lay: a heel, or a round fired down) and no blow bit
  wall    kin_fly_walled of that body rose (it was thrown into a wall)
  body    yard_bowled of that body rose (a thrown body met it, or it was the thrown one)
  round   none of the above (what is left is his gun's round; nothing else in the cart takes hp)
DIRECT contacts (blow, floor, round) are his own action landing; wall and body are what a blow went on to do.
Weaknesses: `round` is a remainder, not a positive reading; a blow that lands on the frame a body is also bowled is
counted `blow`; in the Crucible's endless mode hp is put back to 99 so only the flash shows and the damage is not
measured; a second hurt of one body on the very next frame after a flash of 8 that did not count down is missed.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ONE = 65536
STANCE = ("tank", "run", "boxer")                 # 1: f_frun == 1; 2: f_sty == 2; else 0
MOVES = ("jab", "cross", "lead_hook", "rear_hook", "special", "lead_uppercut", "rear_uppercut", "gun", "gun_charged")
CAUSES = ("blow", "floor", "round", "wall", "body")
DIRECT = (0, 1, 2)
SCALARS = ("mode f_dead paused px pz f_py f_vx f_vz f_spd f_sty f_frun anim af f_mv yard_mv f_stop f_skip slow_on f_con "
           "f_evf p_hp p_iframes s_combo s_rank s_pts palace_floor crucible yard_struck_by yard_execution run_shot "
           "gun_shots land_on yard_severity yard_crit w_dmg w_stop run_frames slide_t yard_way film_state title_t best_playing "
           "yaw head cam_yaw f_fx f_fz f_act wall_t land_wall locked planted gun_draw bul0_hit bul1_hit s_idle yard_pay "
           "yard_way_worth yard_rhythm_gap yard_rhythm_n yard_rhythm_kind yard_rhythm_factor palace_light "
           # the kinetic cart's own cells (TND-INCARNATION K1-K3, K6): read where the cart has them, skipped where not
           "runcarry_d recover kin_drive_a tyrant_phase tyrant_third runbox_t step_m walk_v f_evk f_evt kin_sweep_pose "
           "yard_flip_kick yard_flip_kicking f_wave palace_judge_n palace_best_rank f_hm").split()
ARRAYS = ([f"e{k}_{c}" for k in range(7) for c in ("pos", "st", "hp", "stun", "fl")]
          + [f"e{k}_yaw" for k in range(7)]
          + ["lab_ey", "lab_evx", "lab_evz", "kin_fly_walled", "yard_bowled", "yard_jolt", "yard_stance_rank", "yard_struck",
             "yard_fall", "yard_tell", "yard_act", "yard_awake"])
MUSIC = "build/tnd-cart-yard/Assets/zeta/common/tnd-music.bin"


# ---- the trace -------------------------------------------------------------------------------------------------
def trace(zol, tape, out, card4=None, film=None, music=MUSIC, expect=None, stop_at_break=False):
    import time
    from zeta import cabinet, gpu, measure, tape as ztape
    words = lambda p: np.fromfile(p, "<u4").tolist()
    cart = cabinet.load_cart(zol)
    cart.setdefault("sd", {})
    for slot, f in ((7, music), (6, film), (4, card4)):
        if f:
            cart["sd"][slot] = words(f)
    sym = measure.names(zol)
    cells, addr = [], []
    for n in list(SCALARS) + list(ARRAYS):
        if n not in sym:
            continue
        a, w = sym[n]
        for i in range(w):
            cells.append(n if w == 1 else f"{n}[{i}]")
            addr.append(a + i)
    blob = Path(tape).read_bytes()
    head = ztape.decode(blob)[0] if ztape._is_image(blob) else {}
    why = ztape.check(head, cart) if head else "a tape with no header: nothing to check it against"
    seals = dict(head.get("seals", ()))
    pads = measure.pads_of(tape)
    gpu.SENSE_ONLY = True
    m = cabinet.VirtualMachine(cart)
    cols = np.zeros((len(pads), len(cells)), np.int64)
    pad = np.zeros(len(pads), np.int64)
    proven, proven_to, broke, t0 = 0, 0, None, time.time()
    for f, p in enumerate(pads):
        if f in seals and broke is None:
            if m.vm.seal != seals[f]:
                broke = f                     # (the seal is a running fold: once it parts nothing after can be proven by it)
                if stop_at_break:
                    break
            else:
                proven, proven_to = proven + 1, f
        m.frame(*p)
        d = m.vm.dmem
        pad[f] = p[0]
        cols[f] = [d[a] for a in addr]
        if f % 20000 == 19999:
            print(f"  {f + 1:,} of {len(pads):,} frames, {time.time() - t0:.0f} s", flush=True)
    n = broke if (broke is not None and stop_at_break) else len(pads)
    cols = np.where(cols >= 1 << 31, cols - (1 << 32), cols)[:n]
    card, got, want = None, [int(w_) for w_ in m.vm.sd.get(4, [])][:8], None
    if expect and n == len(pads):
        want = words(expect)[:8]
        k = max(len(got), len(want))
        card = (got + [0] * (k - len(got))) == (want + [0] * (k - len(want)))
    proof = {"cart": str(zol), "cart_sha256": hashlib.sha256(Path(zol).read_bytes()).hexdigest(),
             "tape": str(tape), "tape_sha256": hashlib.sha256(blob).hexdigest(),
             "card4": str(card4), "film": str(film), "music": str(music), "frames": int(n), "tape_frames": len(pads),
             "cart_check": why or "the tape's cart", "seals_on_tape": len(seals), "seals_held": proven,
             "proven_to_frame": int(proven_to), "seal_broke_at_frame": broke, "save_left_matches": card, "expect": str(expect),
             "save_left_words": got, "save_expected_words": want,
             "trapped": bool(getattr(m.vm, "trapped", False)),
             "faithful": bool(not why and broke is None and proven > 0 and card is not False)}
    np.savez_compressed(out, pad=pad[:n], cells=np.array(cells), cols=cols, proof=json.dumps(proof))
    print(json.dumps(proof, indent=1))
    return proof


class Trace:
    def __init__(self, path):
        z = np.load(path)
        self.path, self.pad, self.C = str(path), z["pad"], z["cols"]
        self.names = [str(n) for n in z["cells"]]
        self.at = {n: i for i, n in enumerate(self.names)}
        self.proof = json.loads(str(z["proof"])) if "proof" in z else {"faithful": None, "note": "a trace with no proof in it"}
        self.F = len(self.C)

    def has(self, n):
        return n in self.at or f"{n}[0]" in self.at

    def col(self, n):
        return self.C[:, self.at[n]]

    def arr(self, n):
        k = [i for i, c in enumerate(self.names) if c.startswith(n + "[")]
        return self.C[:, k]

    def bodies(self, c):
        return np.stack([self.col(f"e{k}_{c}") for k in range(7)], 1)


# ---- small things ----------------------------------------------------------------------------------------------
def _q(a, k, nd=2):
    a = np.asarray(a, float)
    a = a[np.isfinite(a)]
    return round(float(np.percentile(a, k)), nd) if len(a) else None


def _dist(a, nd=2):
    """a distribution as raw numbers, with its n"""
    a = np.asarray(a, float)
    a = a[np.isfinite(a)]
    if not len(a):
        return {"n": 0, "median": None}
    return {"n": int(len(a)), "median": _q(a, 50, nd), "p10": _q(a, 10, nd), "p90": _q(a, 90, nd), "mean": round(float(a.mean()), nd)}


def _share(mask, dom):
    d = int(dom.sum())
    return {"share": round(float((mask & dom).sum() / d), 4) if d else None, "frames": int((mask & dom).sum()), "of": d}


def _mad(a):
    a = np.asarray(a, float)
    return float(np.median(np.abs(a - np.median(a)))) if len(a) else None


def _runs(mask):
    e = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(np.int8), [0]])))
    return list(zip(e[::2].tolist(), (e[1::2] - 1).tolist()))


def _rise(mask):
    return np.flatnonzero(mask[1:] & ~mask[:-1]) + 1


# ---- what the trace holds, once ---------------------------------------------------------------------------------
class Read:
    """the derived per-frame things every dimension uses"""

    def __init__(self, t):
        self.t, F = t, t.F
        self.F = F
        st, hp = t.bodies("st"), t.bodies("hp")
        sane = ((st >= 0) & (st <= 8) & (hp > -200) & (hp < 400)).all(1)
        sane[1:] &= sane[:-1].copy()
        self.st, self.hp, self.sane = st, hp, sane
        self.standing = (st == 1) & sane[:, None]
        paused = t.col("paused") != 0 if t.has("paused") else np.zeros(F, bool)
        # (the title's film plays his recorded floor in mode 1: film_state is nonzero while it does, and that is not play)
        self.film_read = t.has("film_state")
        film = t.col("film_state") != 0 if self.film_read else np.zeros(F, bool)
        self.alive = (t.col("mode") == 1) & (t.col("f_dead") == 0) & ~paused & ~film & sane
        self.active = self.alive & self.standing.any(1)
        stop = t.col("f_stop")
        self.held = np.concatenate([[False], stop[:-1] > 0])                  # the stop held this frame as it began
        self.slow = t.col("slow_on") != 0
        self.free = self.active & ~self.held
        self.tick = self.free & ~(self.slow & (t.col("f_skip") != 0))
        self.x, self.z = t.col("px") / ONE, t.col("pz") / ONE
        step = np.hypot(np.diff(self.x, prepend=self.x[0]), np.diff(self.z, prepend=self.z[0]))
        step[(step > 40 / 60) | ~self.alive] = np.nan                         # (a respawn or a room is not a step)
        self.step = step
        self.v = step * 60                                                    # units a second OF ITS OWN FRAME
        self.stance = np.where(t.col("f_frun") == 1, 1, np.where(t.col("f_sty") == 2, 2, 0))
        self.air = t.col("f_py") > 0
        self.floor = t.col("palace_floor") if t.has("palace_floor") else None
        pos = [t.arr(f"e{k}_pos") / ONE for k in range(7)]
        self.ex, self.ez = np.stack([p[:, 0] for p in pos], 1), np.stack([p[:, 1] for p in pos], 1)
        d = np.hypot(self.ex - self.x[:, None], self.ez - self.z[:, None])
        self.dk = d
        self.near = np.where(self.standing, d, np.inf).min(1)
        self.near[~np.isfinite(self.near)] = np.nan
        self.tix = np.flatnonzero(self.tick)                                  # tick -> frame
        self.tick_no = np.cumsum(self.tick)                                   # frame -> ticks so far
        self.free_no = np.cumsum(self.free)
        self.act_no = np.cumsum(self.active)
        self._contacts()

    def _contacts(self):
        t, F = self.t, self.F
        d = np.diff(self.hp, axis=0, prepend=self.hp[:1])
        drop = (d < 0) & (d >= -100)
        fl = t.bodies("fl")
        flash = np.zeros_like(drop)
        flash[1:] = (fl[1:] == 8) & (fl[:-1] < 8)
        ok = self.sane[:, None] & np.concatenate([[False], self.sane[:-1]])[:, None] & (self.st != 0)
        hurt = (drop | flash) & ok
        sb = t.col("yard_struck_by")
        bits = (sb[:, None] >> np.arange(7)) & 1
        blow = np.zeros_like(drop)
        blow[1:] = (bits[1:] == 1) & (bits[:-1] == 0)
        self.blow_bit = blow

        def rose(n, set_to=None):
            if not t.has(n):
                return None
            a = t.arr(n)
            r = np.zeros_like(drop)
            r[1:] = (a[1:] > a[:-1]) if set_to is None else ((a[1:] == set_to) & (a[:-1] != set_to))
            return r
        jolt, wall, bowl = rose("yard_jolt", 6), rose("kin_fly_walled"), rose("yard_bowled")
        self.cause_cells = {"floor": jolt is not None, "wall": wall is not None, "body": bowl is not None}
        cause = np.full(drop.shape, 2)                                        # round: the remainder
        if bowl is not None:
            cause[bowl] = 4
        if wall is not None:
            cause[wall] = 3
        if jolt is not None:
            cause[jolt] = 1
        cause[blow] = 0
        f, k = np.nonzero(hurt & self.alive[:, None])
        self.c_f, self.c_k, self.c_cause = f, k, cause[f, k]
        self.c_dmg = np.where(drop[f, k], -d[f, k], 0)
        self.c_flash_only = ~drop[f, k]
        direct = np.isin(self.c_cause, DIRECT)
        self.hit_f = np.unique(f[direct])                                     # frames one of his own actions landed

    def before(self, f, n=3):
        """mean ground speed over the n ticks before frame f (None if there are not n inside active combat)"""
        i = self.tick_no[f - 1] if f > 0 else 0
        if i < n:
            return np.nan
        fr = self.tix[i - n:i]
        if f - fr[0] > 4 * n + 12:
            return np.nan
        return float(np.nanmean(self.v[fr]))

    def after(self, f, n=3):
        i = self.tick_no[f]
        if i + n > len(self.tix):
            return np.nan
        fr = self.tix[i:i + n]
        if fr[-1] - f > 4 * n + 12:
            return np.nan
        return float(np.nanmean(self.v[fr]))


# ---- the six dimensions over a frame range ------------------------------------------------------------------------
def ledger_of(R, lo=0, hi=None, brief=False):
    t = R.t
    hi = R.F if hi is None else hi
    inr = np.zeros(R.F, bool)
    inr[lo:hi] = True
    act, free, tick = R.active & inr, R.free & inr, R.tick & inr
    nact, nfree, ntick = int(act.sum()), int(free.sum()), int(tick.sum())
    mins = nact / 3600
    out = {"frames": [int(lo), int(hi)],
           "domain": {"active_wall_frames": nact, "active_minutes": round(mins, 2), "free_frames": nfree, "ticks": ntick,
                      "all_frames_in_range": int(hi - lo), "alive_in_mode_frames": int((R.alive & inr).sum()),
                      "title_film_left_out": R.film_read}}
    if nact < 600:
        out["note"] = "under ten seconds of active combat: not measured"
        return out
    if R.floor is not None:
        fl = R.floor[act]
        out["confounds"] = {"palace_floor_min_max": [int(fl.min()), int(fl.max())],
                            "bodies_standing_mean": round(float(R.standing[act].sum(1).mean()), 2),
                            "rank_mean_0_to_6": round(float(t.col("s_rank")[act].mean()), 2),
                            "crucible_frames": int((t.col("crucible")[act] != 0).sum()) if t.has("crucible") else None}
    cm = (R.c_f >= lo) & (R.c_f < hi) & R.alive[R.c_f]
    cf, ck, cc, cd = R.c_f[cm], R.c_k[cm], R.c_cause[cm], R.c_dmg[cm]
    hit = R.hit_f[(R.hit_f >= lo) & (R.hit_f < hi)]
    per = lambda n: round(n / mins, 2)

    # SPACE
    near = R.near[tick]
    sp = {"clock": "tick", "nearest_standing_units": _dist(near),
          "bands_share_of_ticks": {b: round(float(((near >= a) & (near < c)).mean()), 3)
                                   for b, a, c in (("under_1.5", 0, 1.5), ("1.5_to_4", 1.5, 4), ("4_to_8", 4, 8), ("over_8", 8, 1e9))},
          "in_the_air": _share(R.air, act) | {"clock": "wall"},
          "path_units_a_tick_minute": round(float(np.nansum(R.step[tick]) / (ntick / 3600)), 1) if ntick else None,
          "wall_relative_routing": "not measured: no arena-geometry cell was read",
          "approach_relative_to_the_bodys_facing": "not measured: e*_yaw's unit was not verified"}
    ang = []
    for f, k in zip(cf[np.isin(cc, DIRECT)], ck[np.isin(cc, DIRECT)]):
        i = R.tick_no[f - 1]
        if i < 6:
            continue
        a = R.tix[i - 6]
        if f - a > 40:
            continue
        mx, mz = R.x[f - 1] - R.x[a], R.z[f - 1] - R.z[a]
        tx, tz = R.ex[f - 1, k] - R.x[f - 1], R.ez[f - 1, k] - R.z[f - 1]
        if np.hypot(mx, mz) < 0.1 or np.hypot(tx, tz) < 1e-6:                 # (under one unit a second: no approach to speak of)
            continue
        ang.append(np.degrees(np.arccos(np.clip((mx * tx + mz * tz) / np.hypot(mx, mz) / np.hypot(tx, tz), -1, 1))))
    ang = np.asarray(ang)
    sp["approach_angle_at_direct_contact_deg"] = _dist(ang, 0) | {
        "of_direct_contacts": int(np.isin(cc, DIRECT).sum()),
        "what": "between his path over the six ticks before and the line to the body struck; only when he moved > 0.1 unit",
        "toward_under_45": int((ang < 45).sum()), "across_45_to_135": int(((ang >= 45) & (ang <= 135)).sum()),
        "away_over_135": int((ang > 135).sum())}
    out["space"] = sp

    # MOMENTUM
    v = R.v
    mo = {"clock": "tick", "unit": "units a second of the tick's own frame",
          "ground_speed": _dist(v[tick]), "still_share_of_ticks": round(float(np.nanmean(v[tick] < 0.2)), 3),
          "by_stance": {STANCE[s]: _dist(v[tick & (R.stance == s)]) | {"moving_share": (round(float(np.nanmean(v[tick & (R.stance == s)] >= 0.2)), 3)
                                                                                       if (tick & (R.stance == s)).any() else None)}
                        for s in range(3)}}
    b = np.array([R.before(f) for f in hit])
    a = np.array([R.after(f) for f in hit])
    both = np.isfinite(a) & np.isfinite(b)
    mo["at_direct_contact"] = {"contact_frames": int(len(hit)), "entry_speed_3_ticks_before": _dist(b),
                               "speed_3_ticks_after": _dist(a),
                               "entered_moving_over_2": int((b > 2).sum()),
                               "of_those_still_over_2_after": int(((b > 2) & (a > 2)).sum()),
                               "kept_share_median_when_entered_over_2": _q(a[both & (b > 2)] / b[both & (b > 2)], 50)}
    if not brief and ntick > 60:
        fr = np.flatnonzero(tick)
        vt = np.nan_to_num(v[fr])
        mov, still = vt > 2.0, vt < 0.2
        stops = [i for i in _rise(still) if i >= 10 and mov[i - 10:i].mean() >= 0.8 and still[i:i + 6].all()]
        hitset = np.zeros(R.F + 1, bool)
        hitset[hit] = True
        ch = np.cumsum(hitset)
        near_hit = sum(1 for i in stops if ch[min(R.F, fr[i] + 2)] - ch[max(0, fr[max(0, i - 10)])] > 0)
        mo["stops"] = {"count": len(stops), "a_minute": per(len(stops)), "within_ten_ticks_after_a_direct_contact": near_hit,
                       "what": "ten ticks mostly over 2 units/s, then six ticks under 0.2",
                       "intentional": "ambiguous: a tape does not say whether a stop was meant"}
        xs, zs = R.x[fr], R.z[fr]
        w = 6
        if len(fr) > 3 * w:
            d1 = np.stack([xs[w:-w] - xs[:-2 * w], zs[w:-w] - zs[:-2 * w]], 1)
            d2 = np.stack([xs[2 * w:] - xs[w:-w], zs[2 * w:] - zs[w:-w]], 1)
            n1, n2 = np.hypot(*d1.T), np.hypot(*d2.T)
            good = (n1 > 0.2) & (n2 > 0.2) & (fr[2 * w:] - fr[:-2 * w] < 60)
            cosv = np.where(good, (d1 * d2).sum(1) / np.maximum(n1 * n2, 1e-9), 1)
            red = _rise(cosv < 0)
            mo["redirects"] = {"count": int(len(red)), "a_minute": per(len(red)),
                               "what": "his path over six ticks turned more than 90 degrees from the six before, both over 2 units/s"}
    out["momentum"] = mo

    # TIME
    slow = R.slow
    sl_runs = [(a_, b_) for a_, b_ in _runs(slow & act)]
    ev = t.col("f_evf")
    evs = _rise((ev > 0) & act)
    php = t.col("p_hp")
    took = np.flatnonzero((np.diff(php, prepend=php[0]) < 0) & act)
    ti = {"slowed": _share(slow, act) | {"clock": "wall"},
          "slowings": {"count": len(sl_runs), "a_minute": per(len(sl_runs)),
                       "length_wall_frames": _dist([b_ - a_ + 1 for a_, b_ in sl_runs], 0)},
          "held_by_the_stop": _share(R.held, act) | {"clock": "wall"},
          "ticks_per_wall_frame": round(ntick / nact, 3),
          "direct_contact_frames_in_slowed_time": {"count": int(slow[hit].sum()), "of": int(len(hit))},
          "evades_begun": {"count": int(len(evs)), "a_minute": per(len(evs)), "what": "f_evf rose from 0"},
          "times_he_lost_hp": {"count": int(len(took)), "a_minute": per(len(took)), "hp_lost": int(-np.diff(php, prepend=php[0])[took].sum())},
          "threat_evasion": "not measured: no verified cell says a blow of theirs was on its way when he evaded"}
    out["time"] = ti

    # RHYTHM: gaps between consecutive frames one of his own actions landed
    rh = {"what": "gaps between consecutive direct-contact frames; a gap that crosses a break in active combat is dropped",
          "direct_contact_frames": int(len(hit)), "a_minute": per(len(hit))}
    if len(hit) > 1:
        whole = (R.act_no[hit[1:]] - R.act_no[hit[:-1]]) == (hit[1:] - hit[:-1])     # active all the way between
        g_wall = (hit[1:] - hit[:-1])[whole]
        g_free = (R.free_no[hit[1:]] - R.free_no[hit[:-1]])[whole]
        g_tick = (R.tick_no[hit[1:]] - R.tick_no[hit[:-1]])[whole]
        for lab, g in (("free", g_free), ("tick", g_tick), ("wall", g_wall)):
            ph = g[g <= 120]
            rh[f"gap_{lab}_frames"] = {"n_all": int(len(g)), "median_all": _q(g, 50, 1), "mad_all": (round(_mad(g), 1) if len(g) else None),
                                       "n_within_120": int(len(ph)), "median_within_120": _q(ph, 50, 1),
                                       "mad_within_120": (round(_mad(ph), 1) if len(ph) else None)} if len(g) >= 8 else \
                {"n_all": int(len(g)), "note": "fewer than 8 gaps: not measured"}
        rh["gaps_dropped_at_breaks"] = int((~whole).sum())
        rh["pauses_60_to_180_free_frames"] = int(((g_free > 60) & (g_free <= 180)).sum())
        rh["personal_time"] = ("ambiguous: 7.2 asks for 'personal time'; `free` (his hands' frames, stop removed) and `tick` "
                               "(the fight's own frames) are both given, and they part in slowed time")
        if not brief and len(g_free) >= 8:
            h, _ = np.histogram(g_free, bins=(0, 6, 10, 15, 20, 30, 45, 60, 120, 10 ** 9))
            rh["gap_free_histogram_6_10_15_20_30_45_60_120_more"] = [int(c) for c in h]
    rh["motifs"] = "not attempted (7.2: only if it tells observed examples apart)"
    out["rhythm"] = rh

    # POWER
    dmg_ok = ~R.c_flash_only[cm]
    po = {"unit": "hp off a body, as the cart took it (after its own rank and critical multipliers: w_dmg past L_DMGX)",
          "hp_taken": int(cd.sum()), "hp_taken_a_minute": per(int(cd.sum())),
          "per_contact_hp": _dist(cd[dmg_ok], 1),
          "by_cause_hp": {CAUSES[c]: int(cd[cc == c].sum()) for c in range(5)},
          "contacts_with_no_hp_read": int((~dmg_ok).sum())}
    stp, stn = R.st[max(lo, 1) - 1:hi - 1], R.st[max(lo, 1):hi]
    okp = (R.sane[max(lo, 1) - 1:hi - 1] & R.sane[max(lo, 1):hi] & R.alive[max(lo, 1):hi])[:, None]
    po["bodies_put_down"] = int(((stp == 1) & (stn == 2) & okp).sum())
    hpp, hpn = R.hp[max(lo, 1) - 1:hi - 1], R.hp[max(lo, 1):hi]
    po["bodies_brought_to_no_hp"] = int(((hpp > 0) & (hpn <= 0) & (stn != 0) & okp).sum())
    anim, af, mv = t.col("anim"), t.col("af"), t.col("f_mv")
    sw = np.flatnonzero((anim[1:] == 2) & ((anim[:-1] != 2) | (af[1:] < af[:-1]))) + 1
    sw = sw[(sw >= lo) & (sw < hi) & act[sw]]
    if len(sw):
        nxt = np.append(sw[1:], hi)
        blowf = cf[cc <= 1]
        cb = np.concatenate([[0], np.cumsum(np.bincount(blowf, minlength=R.F + 1))])
        landed = np.array([cb[min(n_, s + 40, R.F)] - cb[s] > 0 for s, n_ in zip(sw, nxt)])
        reach = R.near[sw] < 2.0
        gun = np.isin(mv[sw], (7, 8))
        po["swings"] = {"what": "anim became 2 or its frame count restarted (a shot fired on the run is not such a swing and is not "
                                "counted); gun moves apart; 'landed' = a blow/floor contact before the next swing and within 40 frames",
                        "thrown_not_gun": int((~gun).sum()), "landed": int((landed & ~gun).sum()),
                        "begun_with_a_standing_body_within_2_units": int((reach & ~gun).sum()),
                        "of_those_landed": int((landed & reach & ~gun).sum()),
                        "gun_moves_begun": int(gun.sum()),
                        "by_move_thrown": {MOVES[k]: int((mv[sw] == k).sum()) for k in range(len(MOVES)) if (mv[sw] == k).any()}}
        po["rounds"] = {"round_contacts": int((cc == 2).sum()),
                        "per_shot": "not measured: gun_shots is a magazine count, not shots fired" if t.has("gun_shots") else "not measured"}
    po["damage_per_valid_opportunity"] = "ambiguous: 'opportunity' is taken here as a swing begun within 2 units; see swings"
    out["power"] = po

    # CONTACT
    co = {"what": "one body, one frame; see the module's head for the causes and their weaknesses",
          "contacts": int(len(cf)), "a_minute": per(len(cf)),
          "by_cause": {CAUSES[c]: int((cc == c).sum()) for c in range(5)},
          "cause_cells_present": R.cause_cells}
    nb = int((cc == 0).sum())
    co["carried_on_per_blow_contact"] = {"wall": round(int((cc == 3).sum()) / nb, 3) if nb else None,
                                         "body": round(int((cc == 4).sum()) / nb, 3) if nb else None, "of_blow_contacts": nb}
    if len(hit):
        dc = np.isin(cc, DIRECT)
        u, n_ = np.unique(cf[dc], return_counts=True)
        co["direct_contact_frames_striking_two_or_more"] = {"count": int((n_ >= 2).sum()), "of": int(len(u))}
        co["he_was_in_the_air"] = {"count": int(R.air[hit].sum()), "of": int(len(hit))}
        if t.has("lab_ey"):
            ey = t.arr("lab_ey") / ONE
            up = ey[np.maximum(cf[dc] - 1, 0), ck[dc]] > 0.05
            co["the_body_was_off_the_floor"] = {"count": int(up.sum()), "of": int(dc.sum())}
        gt = R.tick_no[hit[1:]] - R.tick_no[hit[:-1]]
        ok = (R.act_no[hit[1:]] - R.act_no[hit[:-1]]) == (hit[1:] - hit[:-1])
        cut = np.flatnonzero((gt > 45) | ~ok) + 1
        ch = [len(c) for c in np.split(hit, cut)]
        co["chains"] = _dist(ch, 0) | {"max": int(max(ch)), "what": "direct-contact frames no more than 45 ticks apart", "clock": "tick",
                                       "of_three_or_more": int(sum(1 for c in ch if c >= 3))}
    ups = _rise(R.air & act)
    co["support_changes"] = {"left_the_floor": int(len(ups)), "a_minute": per(len(ups)),
                             "surface_kind": "ambiguous: f_py > 0 does not say whether he left a floor, a wall or a body"}
    co["the_carts_own_combo_most"] = int(t.col("s_combo")[act].max())
    out["contact"] = co

    # THE STANCE GRAPH
    stc = R.stance
    sg = {"stance_share_of_active_wall": {STANCE[s]: round(float((stc[act] == s).mean()), 3) for s in range(3)},
          "what": "0 tank, 1 run (f_frun), 2 boxer (f_sty == 2); speeds are the mean of the 3 ticks before / after the change"}
    chg = np.flatnonzero(stc[1:] != stc[:-1]) + 1
    chg = chg[(chg >= max(lo, 1)) & (chg < hi) & act[chg] & act[chg - 1]]
    edges = {}
    for a_ in range(3):
        for b_ in range(3):
            idx = chg[(stc[chg - 1] == a_) & (stc[chg] == b_)]
            if a_ == b_ or not len(idx):
                continue
            be = np.array([R.before(f) for f in idx])
            af_ = np.array([R.after(f - 1) for f in idx])
            edges[f"{STANCE[a_]}>{STANCE[b_]}"] = {"count": int(len(idx)), "a_minute": per(len(idx)),
                                                   "speed_leaving_mean": (round(float(np.nanmean(be)), 2) if np.isfinite(be).any() else None),
                                                   "speed_entering_mean": (round(float(np.nanmean(af_)), 2) if np.isfinite(af_).any() else None),
                                                   "n_with_speed": int((np.isfinite(be) & np.isfinite(af_)).sum())}
    sg["edges"] = edges
    sg["changes_a_minute"] = per(len(chg))
    if not brief:
        sg["dwell_wall_frames"] = {STANCE[s]: _dist([b_ - a_ + 1 for a_, b_ in _runs((stc == s) & act)], 0) for s in range(3)}
    out["stance_graph"] = sg

    # THE MOVE GRAPH: swing to next swing (move cell + stance at its start), when the next begins within 45 active
    # frames of the last; what follows a swing otherwise is "pause" (over 45) -- and the evade / the air between
    if not brief:
        swm = np.flatnonzero((anim[1:] == 2) & ((anim[:-1] != 2) | (af[1:] < af[:-1]))) + 1
        swm = swm[(swm >= lo) & (swm < hi) & act[swm]]
        lab = lambda f: f"{STANCE[int(stc[f])]}:{MOVES[int(mv[f])] if 0 <= mv[f] < len(MOVES) else int(mv[f])}"
        evf_ = t.col("f_evf")
        mg, nodes = {}, {}
        for i, f in enumerate(swm):
            nodes[lab(f)] = nodes.get(lab(f), 0) + 1
            if i + 1 >= len(swm):
                continue
            g = swm[i + 1]
            gap_act = int(R.act_no[g] - R.act_no[f])
            if gap_act > 45 or gap_act != g - f:
                key = f"{lab(f)} > (pause)"
            else:
                mid = ""
                if ((evf_[f + 1:g] > 0) & (evf_[f:g - 1] == 0)).any():
                    mid = " ~evade~"
                elif R.air[f + 1:g].any() and not R.air[f]:
                    mid = " ~air~"
                key = f"{lab(f)} >{mid} {lab(g)}"
            mg[key] = mg.get(key, 0) + 1
        out["move_graph"] = {"what": "swing -> next swing begun within 45 active frames, as stance:move-cell at each start; "
                                     "~evade~/~air~ = he evaded / left the floor between; (pause) = over 45 or a break",
                             "swings": int(len(swm)), "nodes": dict(sorted(nodes.items(), key=lambda x: -x[1])),
                             "edges_top": dict(sorted(mg.items(), key=lambda x: -x[1])[:40]),
                             "distinct_edges": len(mg),
                             "edge_entropy_bits": round(float(-sum(c / sum(mg.values()) * np.log2(c / sum(mg.values())) for c in mg.values())), 2) if mg else None}

    # EFFECTIVENESS, KEPT APART (7.3): not part of the signature, and nothing above is divided by it
    dead = t.col("f_dead")
    died = np.flatnonzero((dead[1:] > 0) & (dead[:-1] == 0) & (t.col("mode")[1:] == 1)) + 1
    died = died[(died >= lo) & (died < hi)]
    out["effectiveness_kept_apart"] = {"deaths": int(len(died)), "death_frames": [int(f) for f in died][:20],
                                       "hp_he_lost": ti["times_he_lost_hp"]["hp_lost"],
                                       "floor_first_last_most": ([int(R.floor[act][0]), int(R.floor[act][-1]), int(R.floor[act].max())]
                                                                 if R.floor is not None else None)}
    return out


def segments(R, seconds=60, end=None, step=None):
    """consecutive (or, with `step` seconds under `seconds`, ROLLING: overlapping) stretches of `seconds` of ACTIVE combat (not of the tape), each with its own wall-frame range. A
    segment never crosses a death or the title: each of his runs is cut on its own, and what is
    left at a run's end (under `seconds`) is in no segment (it is in the whole run's figures)"""
    need, out = seconds * 60, []
    alive = R.alive[:end]
    runs = [(a, b) for a, b in _runs(alive)]
    joined = []
    for a, b in runs:                                   # (a record mid-move is a frame or two; a death or the title is not)
        if joined and a - joined[-1][1] <= 5:
            joined[-1][1] = b
        else:
            joined.append([a, b])
    for a, b in joined:
        idx = a + np.flatnonzero(R.active[a:b + 1])
        for i in range(0, len(idx) - need + 1, (step or seconds) * 60):
            out.append(ledger_of(R, int(idx[i]), int(idx[i + need - 1]) + 1, brief=True))
    return out


FLAT = (("near_median", lambda L: L["space"]["nearest_standing_units"]["median"]),
        ("air_share", lambda L: L["space"]["in_the_air"]["share"]),
        ("approach_median_deg", lambda L: L["space"]["approach_angle_at_direct_contact_deg"]["median"]),
        ("speed_median", lambda L: L["momentum"]["ground_speed"]["median"]),
        ("speed_p90", lambda L: L["momentum"]["ground_speed"]["p90"]),
        ("entry_speed_median", lambda L: L["momentum"]["at_direct_contact"]["entry_speed_3_ticks_before"]["median"]),
        ("slowed_share", lambda L: L["time"]["slowed"]["share"]),
        ("held_share", lambda L: L["time"]["held_by_the_stop"]["share"]),
        ("contacts_in_slow_share", lambda L: (L["time"]["direct_contact_frames_in_slowed_time"]["count"]
                                              / L["time"]["direct_contact_frames_in_slowed_time"]["of"]) if L["time"]["direct_contact_frames_in_slowed_time"]["of"] else None),
        ("direct_contacts_a_minute", lambda L: L["rhythm"]["a_minute"]),
        ("gap_free_median_within_120", lambda L: L["rhythm"].get("gap_free_frames", {}).get("median_within_120")),
        ("gap_free_mad_within_120", lambda L: L["rhythm"].get("gap_free_frames", {}).get("mad_within_120")),
        ("gap_tick_median_within_120", lambda L: L["rhythm"].get("gap_tick_frames", {}).get("median_within_120")),
        ("hp_taken_a_minute", lambda L: L["power"]["hp_taken_a_minute"]),
        ("hp_per_contact_median", lambda L: L["power"]["per_contact_hp"]["median"]),
        ("blow_share_of_contacts", lambda L: L["contact"]["by_cause"]["blow"] / L["contact"]["contacts"] if L["contact"]["contacts"] else None),
        ("round_share_of_contacts", lambda L: L["contact"]["by_cause"]["round"] / L["contact"]["contacts"] if L["contact"]["contacts"] else None),
        ("floor_share_of_contacts", lambda L: L["contact"]["by_cause"]["floor"] / L["contact"]["contacts"] if L["contact"]["contacts"] else None),
        ("wall_and_body_per_blow", lambda L: ((L["contact"]["carried_on_per_blow_contact"]["wall"] or 0) + (L["contact"]["carried_on_per_blow_contact"]["body"] or 0))
         if L["contact"]["carried_on_per_blow_contact"]["of_blow_contacts"] else None),
        ("chain_median", lambda L: L["contact"].get("chains", {}).get("median")),
        ("swings_in_reach_landed_share", lambda L: (L["power"]["swings"]["of_those_landed"] / L["power"]["swings"]["begun_with_a_standing_body_within_2_units"])
         if L["power"]["swings"]["begun_with_a_standing_body_within_2_units"] >= 10 else None),
        ("tank_share", lambda L: L["stance_graph"]["stance_share_of_active_wall"]["tank"]),
        ("run_share", lambda L: L["stance_graph"]["stance_share_of_active_wall"]["run"]),
        ("boxer_share", lambda L: L["stance_graph"]["stance_share_of_active_wall"]["boxer"]),
        ("stance_changes_a_minute", lambda L: L["stance_graph"]["changes_a_minute"]),
        ("bodies_standing_mean", lambda L: L.get("confounds", {}).get("bodies_standing_mean")),
        ("floor", lambda L: (sum(L["confounds"]["palace_floor_min_max"]) / 2) if "confounds" in L else None),
        ("rank_mean", lambda L: L.get("confounds", {}).get("rank_mean_0_to_6")))


def flat(L):
    """a segment's or a run's raw figures in one row (None where not measured); NOT a normalised vector"""
    out = {}
    for n, f in FLAT:
        try:
            v = f(L)
        except (KeyError, TypeError, ZeroDivisionError):
            v = None
        out[n] = None if v is None else round(float(v), 3)
    return out


def signature(path, window=60, proven=False, step=None):
    """the ledger of a trace: the whole run and its segments. proven=True reads only the frames the tape's seals prove"""
    t = Trace(path)
    R = Read(t)
    end = R.F
    if proven:
        end = min(R.F, int(t.proof.get("proven_to_frame") or (t.proof.get("seal_broke_at_frame") or 0)))
        end = R.F if t.proof.get("faithful") else end
    seg = segments(R, window, end, step)
    return {"trace": str(path), "proof": t.proof, "cells_missing": [n for n in list(SCALARS) + list(ARRAYS) if not t.has(n)],
            "frames_read": [0, int(end)], "only_proven_frames": bool(proven),
            "whole_run": ledger_of(R, 0, end), "window_seconds_of_active_combat": window, "step_seconds": step or window,
            "segments": [{"frames": s["frames"], **flat(s)} for s in seg if "space" in s],
            "segments_full": seg}


def _spearman(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 6 or np.ptp(a[ok]) == 0 or np.ptp(b[ok]) == 0:
        return None
    ra, rb = (np.argsort(np.argsort(x[ok])).astype(float) for x in (a, b))
    return round(float(np.corrcoef(ra, rb)[0, 1]), 2)


def compare(sigs, labels):
    """the runs side by side, and each figure's spread: within a run's segments, between runs, and against the floor.
    One player: every line of this is WITHIN-PLAYER."""
    rows = [flat(s["whole_run"]) for s in sigs]
    lines = ["| figure | " + " | ".join(labels) + " | between runs: spread/median | within runs: segment MAD/median | rank corr. with floor (segments) |",
             "|---|" + "---|" * (len(labels) + 3)]
    allseg = [g for s in sigs for g in s["segments"]]
    stats = {}
    for n, _ in FLAT:
        vals = np.array([np.nan if r[n] is None else r[n] for r in rows], float)
        segv = np.array([np.nan if g[n] is None else g[n] for g in allseg], float)
        med = np.nanmedian(vals) if np.isfinite(vals).any() else np.nan
        between = (np.nanmax(vals) - np.nanmin(vals)) / abs(med) if np.isfinite(med) and med else np.nan
        sm = np.nanmedian(segv) if np.isfinite(segv).any() else np.nan
        within = _mad(segv[np.isfinite(segv)]) / abs(sm) if np.isfinite(sm) and sm else np.nan
        rho = _spearman(segv, [np.nan if g["floor"] is None else g["floor"] for g in allseg]) if n != "floor" else None
        stats[n] = {"between": None if not np.isfinite(between) else round(float(between), 2),
                    "within": None if not np.isfinite(within) else round(float(within), 2), "rho_floor": rho,
                    "segments_measured": int(np.isfinite(segv).sum())}
        f = lambda x: "n/m" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:g}"
        lines.append(f"| {n} | " + " | ".join(f(r[n]) for r in rows) + f" | {f(stats[n]['between'])} | {f(stats[n]['within'])} | {f(rho)} (n={stats[n]['segments_measured']}) |")
    return "\n".join(lines), stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("trace")
    p.add_argument("cart"), p.add_argument("tape"), p.add_argument("out")
    p.add_argument("--card4"), p.add_argument("--film"), p.add_argument("--music", default=MUSIC), p.add_argument("--expect")
    p.add_argument("--stop-at-break", action="store_true", help="stop at the first seal that does not hold (default: go on, unproven)")
    p = sub.add_parser("ledger")
    p.add_argument("trace"), p.add_argument("--json"), p.add_argument("--window", type=int, default=60)
    p.add_argument("--proven", action="store_true", help="only the frames the tape's seals prove")
    p.add_argument("--step", type=int, help="rolling segments: start one every STEP seconds (default: --window, no overlap)")
    p = sub.add_parser("compare")
    p.add_argument("traces", nargs="+"), p.add_argument("--md"), p.add_argument("--window", type=int, default=60)
    p.add_argument("--proven", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "trace":
        return 0 if trace(a.cart, a.tape, a.out, a.card4, a.film, a.music, a.expect, a.stop_at_break)["faithful"] else 1
    if a.cmd == "ledger":
        s = signature(a.trace, a.window, a.proven, a.step)
        if s["proof"].get("faithful") is not True and not a.proven:
            print("NOT PROVEN FAITHFUL:", json.dumps(s["proof"]), file=sys.stderr)
        text = json.dumps(s, indent=1)
        Path(a.json).write_text(text) if a.json else print(json.dumps({k: v for k, v in s.items() if k != "segments_full"}, indent=1))
        return 0
    sigs = [signature(p_, a.window, a.proven) for p_ in a.traces]
    table, stats = compare(sigs, [Path(p_).stem for p_ in a.traces])
    text = "WITHIN-PLAYER (one player's runs). n/m = not measured.\n\n" + table + "\n"
    Path(a.md).write_text(text) if a.md else print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
