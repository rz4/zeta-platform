"""K4 (games/tnd/docs/TND-INCARNATION.md section 6): the laboratory the search runs in -- start states, the control
vocabulary as a player's thumbs hold it, one trial's trace and the events read from it.

Nothing here changes the game: a start state is the palace's own game (test_tnd_style._before_him), the bodies
stood where a scenario wants them (the yard's _stand), his place poked, a PRELUDE of pads played; it is pickled,
and every trial is a fork of it (the machine is deterministic: the same state and pads give the same frames).

THE VOCABULARY (the player's, frozen; read from gen_tnd.py and the fixtures, nothing invented):
  stance  T the tank (no shoulder) | B the boxer (L held) | R the run (L tapped, let go, L held) |
          G targeting (R held alone) | RG the run with R too (the gun up in the run)
  pad     none, Up, Down, Left, Right, Up+Left, Up+Right (the d-pad, held through the segment and its release)
  button  none, A (jump / dodge / flip), X (jab / dive / handspring / slam), Y (special / lance / sweep), B (gun)
A SEGMENT is (stance, pad, button, held, let go, times): the button held `held` frames and let go `let go`
frames, `times` times over (a mash); the shoulder and the pad are held all through. Changing stance inserts the
thumb's own transition (into the run: L 6 frames, let go 4, then held; out of the run into the boxer: L let go 4).

    k4_lab.py CART.zol SCENARIO "T,U,X,10,4,1 R,U,A,6,6,1"     -- one trial, its events printed
"""
from __future__ import annotations

import math
import os
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

ONE = 65536
U, D, LT, RT = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_LEFT, spec.PAD_RIGHT
L, R, A, X, Y, B = spec.PAD_L, spec.PAD_R, spec.PAD_A, spec.PAD_X, spec.PAD_Y, spec.PAD_B
PADS = {"-": 0, "U": U, "D": D, "L": LT, "R": RT, "UL": U | LT, "UR": U | RT}
BTNS = {"-": 0, "A": A, "X": X, "Y": Y, "B": B}
SHOULDER = {"T": 0, "B": L, "R": L, "G": R, "RG": L | R}
PAD_WORD = {"-": "no direction", "U": "Up", "D": "Down", "L": "Left", "R": "Right", "UL": "Up+Left", "UR": "Up+Right"}
STANCE_WORD = {"T": "tank (no shoulder)", "B": "boxer (L held)", "R": "run (L held)", "G": "targeting (R held)",
               "RG": "run with R (L+R held)"}
NB = 7                                                         # the palace's bodies (e0..e6; e6 the Tyrant)
TAIL = 40                                                      # frames after the last segment, the shoulder kept, the pad let go


def s32(v):
    return v - (1 << 32) if v & (1 << 31) else v


# ---- the start states --------------------------------------------------------------------------------------------
# Each: where he stands (u east, v north, the room's middle 0,0; walls at +-12.05 for him), his heading (256 north),
# the bodies (k, u, v, hp), who fights (crucible_stand 0) or stands, the stance he is in when the prelude ends, and the
# prelude (pads). Bodies not named are taken off the board (st 0).
RUNIN = [L] * 6 + [0] * 4                                       # (the run, entered: L tapped, let go; then L held)
SCEN = {
    # running north at a horde body 9 units ahead (he is ~3.5 off it when the trial begins)
    "run_at":   dict(him=(0.0, -9.0), bodies=[(2, 0.0, 0.0, 9)], stand=1, stance="R",
                     prelude=[0] * 3 + RUNIN + [L | U] * 30),
    # standing two units from the north wall, a horde body between him and it
    "wall":     dict(him=(0.0, 8.0), bodies=[(2, 0.0, 9.3, 9)], stand=1, stance="T", prelude=[0] * 4),
    # in the run, just jumped, a body near where he comes down (the pogo's own start, with someone to land on)
    "air":      dict(him=(0.0, -10.0), bodies=[(2, 0.0, 1.5, 9)], stand=1, stance="R",
                     prelude=[0] * 3 + [L] * 4 + [0] * 4 + [L] * 12 + [L | U] * 30 + [L | U | A] * 3 + [L | U] * 5),
    # a body a pace before him, just struck by a boxer's Y stepping in: it is reeling / sent
    "reel":     dict(him=(0.0, -2.0), bodies=[(2, 0.0, -0.4, 9)], stand=1, stance="B",
                     prelude=[0] * 3 + [L] * 4 + [L | U] * 4 + [L | U | Y] * 4 + [L] * 8),
    # the Tyrant fighting, 1.8 before him, nobody else
    "tyrant":   dict(him=(0.0, -2.0), bodies=[(6, 0.0, -0.2, None)], stand=0, stance="T", prelude=[0] * 4),
    # two bodies on his line: 1.2 and 2.5 before him
    "lined":    dict(him=(0.0, -2.0), bodies=[(2, 0.0, -0.8, 9), (3, 0.0, 0.5, 9)], stand=1, stance="T", prelude=[0] * 4),
}


class Lab:
    """one machine and the palace's game, booted once; start states are pickles of it"""

    def __init__(self, cart):
        gpu.SENSE_ONLY = True
        self.cart = cart
        self.y, self.g = T._before_him(cart)
        self.base = pickle.dumps(self.g.m)
        self._s = None

    def _adopt(self, m):
        self.g.m = m
        self.g.d = m.vm.dmem
        self.y.g = self.g

    def start(self, name, dpre=0, du=0.0, dv=0.0):
        """the scenario's start state, perturbed: the prelude `dpre` frames longer (its last pad held) or shorter, the
        bodies moved (du, dv). -> pickled machine bytes"""
        sc = SCEN[name]
        self._adopt(pickle.loads(self.base))
        g, y = self.g, self.y
        g.d[g.syms["crucible_stand"]] = sc["stand"]
        live = {k for k, *_ in sc["bodies"]}
        for k in range(NB):
            if k not in live:
                g.d[g.syms[f"e{k}_st"]] = 0
        for k, u, v, hp in sc["bodies"]:
            g.d[g.syms[f"e{k}_st"]] = 1
            T.Y13._stand(y, k, u + du, v + dv)
            if hp is not None:
                g.d[g.syms[f"e{k}_hp"]] = hp
            for a in ("lab_evx", "lab_evz", "lab_ey", "lab_evy"):
                g.d[g.syms[a] + k] = 0
        y.put(sc["him"][0], sc["him"][1], 256)
        for _ in range(3):
            g.d[g.syms["p_hp"]] = 140
            g.step(0)
        pre = list(sc["prelude"])
        if dpre > 0:
            pre = pre + [pre[-1]] * dpre
        elif dpre < 0:
            pre = pre[:dpre]
        for q in pre:
            g.d[g.syms["p_hp"]] = 140
            g.step(q)
        return pickle.dumps(g.m)

    def load(self, blob):
        self._adopt(pickle.loads(blob))


# ---- the sequences -----------------------------------------------------------------------------------------------
def parse(text):
    """'T,U,X,10,4,1 R,U,A,6,6,1' -> [(stance, pad, button, held, let go, times)]"""
    out = []
    for w in text.split():
        s, pd, bt, h, r, n = w.split(",")
        out.append((s, pd, bt, int(h), int(r), int(n)))
    return out


def fmt(seq):
    return " ".join(",".join(str(x) for x in s) for s in seq)


def expand(seq, stance0):
    """-> the pads, frame by frame, and the frame each segment's button first goes down"""
    pads, marks, cur = [], [], stance0
    for st, pd, bt, h, r, n in seq:
        dpad = PADS[pd]
        if st != cur:
            if st in ("R", "RG") and cur not in ("R", "RG"):
                pads += [dpad | L] * 6 + [dpad] * 4               # into the run: L tapped and let go, then held
            elif st == "B" and cur in ("R", "RG"):
                pads += [dpad] * 4                                # out of the run into the boxer: L let go, then L
        sh = SHOULDER[st]
        marks.append(len(pads))
        for _ in range(n):
            pads += [sh | dpad | BTNS[bt]] * h + [sh | dpad] * r
        cur = st
    pads += [SHOULDER[cur]] * TAIL
    return pads, marks


def words(seq, stance0):
    """the inputs as a player would do them on the Pocket"""
    out, cur = [], stance0
    for st, pd, bt, h, r, n in seq:
        pre = ""
        if st != cur:
            if st in ("R", "RG") and cur not in ("R", "RG"):
                pre = "tap L (6 frames), let go 4, then hold L" + (" and R" if st == "RG" else "") + "; "
            elif st == "B" and cur in ("R", "RG"):
                pre = "let go of L 4 frames, then hold L again (the boxer); "
            else:
                pre = f"change to {STANCE_WORD[st]}; "
        hold = f"hold {PAD_WORD[pd]}" if pd != "-" else "no direction"
        if bt == "-":
            act = f"{hold} for {h + r} frames"
        elif n == 1:
            act = f"{hold}, press {bt} for {h} frames, let go {r}"
        else:
            act = f"{hold}, mash {bt} {n} times (each {h} down, {r} up)"
        out.append(pre + f"[{STANCE_WORD[st]}] " + act)
        cur = st
    return out


# ---- one trial ---------------------------------------------------------------------------------------------------
CELLS = ("px", "pz", "f_py", "f_sty", "anim", "slow_on", "f_stop", "palace_floor", "f_evf")


def run(lab, blob, seq, stance0, keep_trace=False):
    """play seq from the start state (blob None: the machine as it stands) -> (events, features, trace or None)"""
    if blob is not None:
        lab.load(blob)
    g, y = lab.g, lab.y
    S = g.syms
    pads, marks = expand(seq, stance0)
    a_pos = [S[f"e{k}_pos"] for k in range(NB)]
    a_hp = [S[f"e{k}_hp"] for k in range(NB)]
    a_st = [S[f"e{k}_st"] for k in range(NB)]
    a_ey, a_bowl, a_wall = S["lab_ey"], S["yard_bowled"], S["kin_fly_walled"]
    live = [k for k in range(NB) if g.d[a_st[k]]]
    rows = []
    bowl0 = [g.d[a_bowl + k] for k in range(NB)]
    wall0 = [g.d[a_wall + k] for k in range(NB)]
    hp0 = [s32(g.d[a_hp[k]]) for k in range(NB)]
    floor0 = g.cell("palace_floor")
    events = []
    taken = 0
    for i, q in enumerate(pads):
        g.step(q)
        hp = g.cell("p_hp")
        if hp < 140:
            taken += 1
            events.append((i, "T", -1, -1))                       # a blow taken
        g.d[S["p_hp"]] = 140
        if g.cell("palace_floor") != floor0:
            events.append((i, "F", -1, -1))
            break
        u, v = y.uv()
        row = [u, v, g.cell("f_py") / ONE, g.cell("f_sty"), g.cell("anim"), g.cell("slow_on"), g.cell("f_stop")]
        bw = [g.d[a_bowl + k] for k in range(NB)]
        wl = [g.d[a_wall + k] for k in range(NB)]
        gone = {k for k in live if g.d[a_st[k]] == 0}
        bowled = [k for k in live if bw[k] != bowl0[k] and k not in gone]
        walled = [k for k in live if wl[k] != wall0[k] and k not in gone]
        for k in live:                                            # (a wall or a body striking what is already gone:
            if k in gone and (wl[k] != wall0[k] or bw[k] != bowl0[k]):     # not a contact; kept as an anomaly)
                events.append((i, "G", k, -1))
        if len(bowled) >= 2:
            events.append((i, "B", bowled[0], bowled[1]))
        elif len(bowled) == 1:
            events.append((i, "B", bowled[0], -1))
        for k in walled:
            events.append((i, "W", k, -1))
        for k in live:
            h = s32(g.d[a_hp[k]])
            if h < hp0[k] and k not in bowled and k not in walled:
                events.append((i, "H", k, hp0[k] - h))          # struck by him (not by a wall or a body)
            hp0[k] = h
            bu, bv = y.body(k)
            row += [bu, bv, s32(g.d[a_ey + k]) / ONE, g.d[a_st[k]]]
        bowl0, wall0 = bw, wl
        rows.append(row)
    tr = np.array(rows, dtype=np.float64)
    feats = features(tr, events, live, marks, len(pads))
    return events, feats, (tr if keep_trace else None), live


def features(tr, events, live, marks, npads):
    """what happened, as numbers the search ranks by (physical, not damage)"""
    f = {}
    if len(tr) == 0:
        return dict(frames=0)
    py = tr[:, 2]
    air = py > 0.0
    # air spans, and the relays between them: down for 1..3 frames between two flights of 6 or more
    spans, i, n = [], 0, len(air)
    while i < n:
        if air[i]:
            j = i
            while j < n and air[j]:
                j += 1
            spans.append((i, j))
            i = j
        else:
            i += 1
    best, ch0, last = 0, None, None
    inchain = np.zeros(n, bool)
    for a_, b_ in spans:
        if last is None or a_ - last[1] > 3:
            ch0 = a_
        inchain[ch0:b_] = True
        best = max(best, b_ - ch0)
        last = (a_, b_)
    # relays: inside one flight (down 3 frames or less counts as still aloft), a low point under 0.1 he rises
    # 0.3 or more from within 12 frames -- the pogo's dive into its handspring, a spring off a body, a wall kick
    relays = 0
    for t in range(1, n - 1):
        if inchain[t] and py[t] < 0.1 and py[t] <= py[t - 1] and py[t] < py[t + 1] and py[t:t + 13].max() - py[t] > 0.3:
            relays += 1
    f["relays"], f["max_air"] = relays, best
    f["air_frames"] = int(air.sum())
    # momentum through transitions: frames covering >= 0.06 a frame, and the (stance, action) changes inside one stretch
    dp = np.hypot(np.diff(tr[:, 0]), np.diff(tr[:, 1]))
    fast = np.concatenate([[False], dp >= 0.06])
    chg, best_c, run_len, best_len = 0, 0, 0, 0
    for t in range(1, len(tr)):
        if fast[t] and fast[t - 1]:
            run_len += 1
            if tr[t, 3] != tr[t - 1, 3] or tr[t, 4] != tr[t - 1, 4]:
                chg += 1
        else:
            chg, run_len = 0, 0
        best_c, best_len = max(best_c, chg), max(best_len, run_len)
    f["carry_changes"], f["carry_frames"] = best_c, best_len
    f["dist"] = float(dp.sum())
    # slowed time: frames, and his ground covered in them while a body was moving
    slow = tr[:, 5] > 0
    f["slow_frames"] = int(slow.sum())
    bodymove = np.zeros(len(tr), bool)
    for j, k in enumerate(live):
        c = 7 + 4 * j
        bodymove[1:] |= np.hypot(np.diff(tr[:, c]), np.diff(tr[:, c + 1])) > 0.01
    f["slow_reposition"] = float(dp[(slow[1:] & bodymove[1:])].sum()) if len(dp) else 0.0
    # events
    kinds = [e[1] for e in events]
    f["hits"] = kinds.count("H")
    f["bowls"] = kinds.count("B")
    f["walls"] = kinds.count("W")
    f["taken"] = kinds.count("T")
    f["ghost"] = kinds.count("G")
    # a body sent (by any contact) and struck by him again from a place two units or more from where it was sent
    rec = 0
    for j, k in enumerate(live):
        c = 7 + 4 * j
        evs = [e for e in events if e[2] == k or (e[1] == "B" and e[3] == k)]
        for a_ in range(len(evs)):
            for b_ in range(a_ + 1, len(evs)):
                if evs[b_][1] == "H" and evs[b_][0] - evs[a_][0] >= 8:
                    p0 = tr[max(evs[a_][0] - 1, 0), c:c + 2]
                    p1 = tr[min(evs[b_][0], len(tr) - 1), c:c + 2]
                    if np.hypot(*(p1 - p0)) >= 2.0:
                        rec += 1
                        break
            else:
                continue
            break
    f["recontact"] = rec
    # juggles: struck by him while off the floor
    jug = 0
    for t, kd, k, _ in events:
        if kd == "H" and k in live:
            c = 7 + 4 * live.index(k)
            if tr[min(t, len(tr) - 1), c + 2] > 0.2:
                jug += 1
    f["juggles"] = jug
    # the longest chain: events each within 45 frames of the last, sharing a body, of 2+ kinds
    best_chain, kinds_chain = 0, ""
    evs = [e for e in events if e[1] in "HBW"]
    for s_ in range(len(evs)):
        who = lambda e: ({e[2], e[3]} if e[1] == "B" else {e[2]}) - {-1}
        chain, bodies, last = [evs[s_]], who(evs[s_]), evs[s_][0]
        for e in evs[s_ + 1:]:
            if e[0] - last > 45:
                break
            if who(e) & bodies:
                if (e[1], e[2]) != (chain[-1][1], chain[-1][2]):
                    chain.append(e)
                bodies |= who(e)
                last = e[0]
        if len(chain) > best_chain and len({c[1] for c in chain}) >= 2:
            best_chain, kinds_chain = len(chain), "".join(c[1] for c in chain)
    f["chain"], f["chain_kinds"] = best_chain, kinds_chain
    # the bodies' flight: the furthest any went, the most frames any was off the floor
    far, aloft = 0.0, 0
    for j, k in enumerate(live):
        c = 7 + 4 * j
        far = max(far, float(np.hypot(*(tr[:, c:c + 2] - tr[0, c:c + 2]).T).max()))
        aloft = max(aloft, int((tr[:, c + 2] > 0.05).sum()))
    f["body_far"], f["body_aloft"] = far, aloft
    f["frames"] = len(tr)
    f["seq_frames"] = npads - TAIL
    return f


def signature(events, feats, live):
    """the outcome, for deduplication: the event kinds in order (bodies by first appearance), the relays' bucket,
    and whether momentum ran through three changes"""
    names, out = {}, []
    for t, kd, k, j in events:
        if kd not in "HBW":
            continue
        if kd == "H":
            j = -1
        for b_ in (k, j):
            if b_ >= 0 and b_ not in names:
                names[b_] = str(len(names) + 1)
        tok = kd + names.get(k, "") + (names.get(j, "") if j >= 0 else "")
        if not out or out[-1] != tok:
            out.append(tok)
    r, ma = feats.get("relays", 0), feats.get("max_air", 0)
    tags = [f"relays{0 if r == 0 else 1 if r < 3 else 3}", f"air{0 if ma < 40 else 40 if ma < 80 else 80 if ma < 140 else 140}",
            f"carry{int(feats.get('carry_changes', 0) >= 3)}"]
    if feats.get("recontact", 0):
        tags.append("again")
    if feats.get("juggles", 0):
        tags.append("juggle")
    if feats.get("slow_reposition", 0) >= 1.0:
        tags.append("slowmove")
    return " ".join(out[:8]) + " | " + " ".join(tags)


def novelty(f):
    """the physical score (not damage): what a chain of consequences looks like"""
    return (2.0 * min(f.get("relays", 0), 8) + 0.02 * min(f.get("max_air", 0), 200)
            + 3.0 * min(f.get("bowls", 0), 4) + 3.0 * min(f.get("walls", 0), 4)
            + 4.0 * min(f.get("recontact", 0), 2) + 1.5 * max(f.get("chain", 0) - 1, 0)
            + 2.0 * min(f.get("juggles", 0), 4) + 0.7 * max(min(f.get("carry_changes", 0), 8) - 2, 0)
            + 0.5 * min(f.get("slow_reposition", 0.0), 6.0)
            - 1.5 * f.get("taken", 0))


def main():
    cart, name, text = sys.argv[1:4]
    lab = Lab(cart)
    blob = lab.start(name)
    seq = parse(text)
    ev, f, tr, live = run(lab, blob, seq, SCEN[name]["stance"])
    for w in words(seq, SCEN[name]["stance"]):
        print("  " + w)
    print("events:", ev)
    print("features:", f)
    print("signature:", signature(ev, f, live), " novelty %.2f" % novelty(f))


if __name__ == "__main__":
    main()
