"""K6 (games/tnd/docs/TND-INCARNATION.md, section 8): the Tyrant fights in phases on his health -- fixtures.

    python3 games/tnd/measure/k6_tyrant.py CANDIDATE.zol          (built with TND_TRY="TND_TYRANT=1")

The Tyrant alone before him (the rest taken off the board). For each phase -- what he has left put at the middle of
its third, and held there -- the row his mind is given (pace, tell, wait, dodges of 256, his blows' weight), one over
his weight, the least a blow leaves him, his skin; the strings he begins over fifteen seconds of fighting (he stands
and takes it, made whole each frame); how far a jab from a stand and a boxer's Y stepping in send him (everyone
standing: crucible_stand poked; the furthest he was from where he stood); how many of his jabs' second frames, in reach of a free Tyrant, he slipped.

Then: one enormous blow from whole, and the next, and the next (what each left him: the marks); the change (the
flash's frames, the stagger, the skin); the run's body blow (park_super_q poked while a jab lands: is he down);
his going ends the floor; the rows on the eighth floor against the first, and after a new run; the endless Crucible
(crucible_endless poked)."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

U, L, X, Y, A = spec.PAD_UP, spec.PAD_L, spec.PAD_X, spec.PAD_Y, spec.PAD_A
ONE = 65536
PMN = ("jab", "cross", "lead_hook", "rear_hook", "special", "lead_uppercut", "rear_uppercut", "gun", "gun_charged")
NAME = {0: "as he was", 1: "ANCHOR", 2: "PURSUER", 3: "COUNTERFIGHTER"}
JAB = [0] * 6 + [X] * 3 + [0] * 50
HOOK_IN = [L | U] * 10 + [L | U | Y] * 3 + [L] * 60
K = 6


def before_him(cart, far=1.1, standing=True):
    """the palace's game, the Tyrant alone `far` before him; standing (crucible_stand poked) or fighting"""
    g = T._palace_bot(cart)
    y = T.Y13.Yard.__new__(T.Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / T.Y13.ONE - (-T.Y13.START_V), g.cell("pz") / T.Y13.ONE
    g.d[g.syms["crucible_stand"]] = 1 if standing else 0     # (THEY stand: the Crucible's own cell, poked)
    for k in range(6):
        g.d[g.syms[f"e{k}_st"]] = 0
    g.d[g.syms["e6_st"]] = 1
    T.Y13._stand(y, K, 0.0, far)
    y.put(0.0, 0.0, 256)
    for _ in range(5):
        g.step(0)
    return y, g


def mid(g, ph):
    """what he has left at the middle of phase ph's third"""
    t = g.cell("tyrant_third")
    return (3 - ph) * t + t // 2


def hold(g, ph):
    g.d[g.syms["e6_hp"]] = mid(g, ph)
    g.d[g.syms["tyrant_phase"]] = ph


def row_at(g, o, at="yard_sizes"):
    a = g.syms[at] + o
    return f"pace {g.d[a] / ONE:.3f} a frame, tell {g.d[a + 1]}, wait {g.d[a + 2]}, dodges {g.d[a + 3]}/256, his blows x{g.d[a + 4] / ONE:.2f}"


def row(g):
    return row_at(g, 0, "tyrant_row")


def skin(g):
    w = g.d[g.syms["row_draw_rows"] + 5 * K + 4]
    return f"{w >> 27 & 31},{w >> 22 & 31},{w >> 17 & 31} (word {w:#010x})"


def string_of(w):
    out = []
    while w & 15 != 15:
        out.append(PMN[w & 15])
        w >>= 4
    return "+".join(out)


def sent(cart, ph, far, pads):
    y, g = before_him(cart, far)
    hold(g, ph)
    for _ in range(3):
        g.step(0)
    b0, hp0, hits, went = y.body(K), g.cell("e6_hp"), 0, 0.0
    was = hp0
    for q in pads:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        if g.cell("e6_hp") < was:
            hits, was = hits + 1, g.cell("e6_hp")
        b1 = y.body(K)
        went = max(went, float(np.hypot(b1[0] - b0[0], b1[1] - b0[1])))
    return hits, went, hp0 - g.cell("e6_hp"), g.cell("tyrant_phase")


def fight(cart, ph, frames=900):
    """he stands; the Tyrant fights him: the strings begun, the tells' frames, his fastest step"""
    y, g = before_him(cart, 3.0, standing=False)
    strings, tells, t, fast, was, struck = {}, [], 0, 0.0, 0, 0
    for _ in range(frames):
        hold(g, ph)
        hp = 140
        g.d[g.syms["p_hp"]] = hp
        b0 = y.body(K)
        g.step(0)
        b1 = y.body(K)
        struck += g.cell("p_hp") < hp
        act = g.cell("yard_act", K)
        if act == 0:
            fast = max(fast, float(np.hypot(b1[0] - b0[0], b1[1] - b0[1])))
        if act == 1:
            t += 1
            if was != 1:
                s_ = string_of(g.d[g.syms["yard_sp"] + K])
                strings[s_] = strings.get(s_, 0) + 1
        elif was == 1:
            tells.append(t)
            t = 0
        was = act
    return strings, tells, fast, struck


def slips(cart, ph, frames=1500):
    """he jabs and jabs at a fighting Tyrant: of the swings' second frames that found him free and in reach, how many he slipped"""
    y, g = before_him(cart, 1.3, standing=False)
    asked = slipped = landed = 0
    for f in range(frames):
        hold(g, ph)
        g.d[g.syms["p_hp"]] = 140
        g.d[g.syms["yard_dazed"] + K] = 0
        free = g.cell("yard_act", K) == 0 and g.cell("e6_st") == 1 and not g.cell("e6_stun")
        hp = g.cell("e6_hp")
        g.step(X if f % 20 < 4 else 0)
        landed += g.cell("e6_hp") < hp
        if g.cell("yard_act", K) == 3 and free:
            slipped += 1
            asked += 1
        elif free and g.cell("anim") == 2 and g.cell("af") == 2 and y.far(K) < 2.4:
            asked += 1
    return asked, slipped, landed


def main():
    gpu.SENSE_ONLY = True
    cart = sys.argv[1]
    y, g = before_him(cart)
    print(f"stood on floor {g.cell('palace_floor')}: he has {g.cell('e6_hp')}, a third of it {g.cell('tyrant_third')}; phase {g.cell('tyrant_phase')}")
    print(f"the double's own row: {row_at(g, 21)}")
    for ph in (1, 2, 3):
        y, g = before_him(cart)
        hold(g, ph)
        g.step(0)
        print(f"\n{ph} {NAME[ph]} (he has {g.cell('e6_hp')})")
        print(f"  the row his mind reads{' (yard_size points at it)' if g.cell('yard_size') == g.syms['tyrant_row'] else ' -- NOT IN USE'}: {row(g)}")
        print(f"  one over his weight {g.d[g.syms['lab_invmass'] + K] / ONE:.2f}; the least a blow leaves him {g.cell('tyrant_least')}; skin {skin(g)}")
        strings, tells, fast, struck = fight(cart, ph)
        print(f"  900 frames of him fighting a man who stands: strings begun {dict(sorted(strings.items(), key=lambda kv: -kv[1]))}")
        print(f"    tells of {sorted(set(tells))} frames; his longest step free {fast:.3f} units a frame; struck him {struck} times")
        for name, far, pads in (("a jab from a stand", 1.1, JAB), ("a boxer's Y stepping in", 2.6, HOOK_IN)):
            hits, went, took, now = sent(cart, ph, far, pads)
            print(f"  {name}: landed {hits}, sent him {went:5.2f} units, took {took} (phase after {now})")
        asked, slipped, landed = slips(cart, ph)
        print(f"  75 jabs at him fighting: {asked} swings found him free and in reach, he slipped {slipped}; {landed} landed")

    print("\none enormous blow (fist_dmg's jab poked to 1000), from whole, and again, and again")
    y, g = before_him(cart)
    g.d[g.syms["fist_dmg"]] = 1000
    seen = []
    for n in range(4):
        hp0, ph0, fl, stun, down = g.cell("e6_hp"), g.cell("tyrant_phase"), 0, 0, False
        for q in [X] * 3 + [0] * 70:
            g.d[g.syms["p_hp"]] = 140
            g.step(q)
            fl, stun = max(fl, g.cell("e6_fl")), max(stun, g.cell("e6_stun"))
            down |= g.cell("e6_st") == 2
            seen.append(g.cell("e6_fl"))
        print(f"  blow {n + 1}: he had {hp0} ({NAME[ph0]}), has {g.cell('e6_hp')} ({NAME[g.cell('tyrant_phase')]}); flash {fl} frames, held {stun}, "
              f"{'DOWN' if down else 'on his feet'}; skin {skin(g)}; on the board {g.cell('e6_st')}, floor {g.cell('palace_floor')}")
        if not g.cell("e6_st") or g.cell("palace_floor") > 1:
            break
    for _ in range(260):
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
    print(f"  ...and after: floor {g.cell('palace_floor')}, the Tyrant stood again with {g.cell('e6_hp')}, phase {g.cell('tyrant_phase')}")

    print("\nthe run's body blow (park_super_q poked to 5 while a jab lands): is he put down")
    for ph in (1, 2, 3):
        y, g = before_him(cart)
        hold(g, ph)
        down = False
        for q in JAB:
            g.d[g.syms["p_hp"]] = 140
            g.d[g.syms["park_super_q"]] = 5
            g.step(q)
            down |= g.cell("e6_st") == 2
        print(f"  {NAME[ph]}: {'DOWN' if down else 'on his feet'} (has {g.cell('e6_hp')})")

    print("\nhis going ends the floor (his last point taken by a jab, the pawn still up)")
    g = T._palace_bot(cart)
    up = lambda: [g.cell(f"e{k}_st") for k in range(7)]
    print(f"  floor {g.cell('palace_floor')}, standing {up()}")
    g.d[g.syms["e6_hp"]], g.d[g.syms["e6_st"]], g.d[g.syms["e6_t"]] = 0, 2, 0
    for _ in range(200):
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
        if g.cell("palace_floor") == 2 and not g.cell("palace_light"):
            break
    print(f"  floor {g.cell('palace_floor')}, standing {up()}, the Tyrant has {g.cell('e6_hp')}")

    print("\nthe floors harden his rows; a new run begins them again")

    def rows(tag):
        print(f"  {tag}: floor {g.cell('palace_floor')}, he has {g.cell('e6_hp')}, a third {g.cell('tyrant_third')}; the double's own: {row_at(g, 21)}")
        hp = g.cell("e6_hp")
        for ph in (1, 2, 3):
            hold(g, ph)
            g.d[g.syms["p_hp"]] = 140
            g.step(0)
            print(f"    {NAME[ph]:15s} {row(g)}")
        g.d[g.syms["e6_hp"]] = hp
        g.d[g.syms["tyrant_phase"]] = 1
    g = T._palace_bot(cart)
    rows("the first floor")
    for _ in range(7):
        T._clear_floor(g)
    rows("the eighth")
    T._die(g)
    for i in range(80):
        g.step(A if i % 10 < 3 else 0)
    for _ in range(10):
        g.step(0)
    rows("dead, and A: a new run")

    print("\nthe endless Crucible (crucible_endless poked to 1): six jabs")
    y, g = before_him(cart)
    g.d[g.syms["crucible_endless"]] = 1
    for n in range(6):
        for q in [X] * 3 + [0] * 27:
            g.d[g.syms["p_hp"]] = 140
            g.step(q)
    print(f"  he has {g.cell('e6_hp')}, phase {g.cell('tyrant_phase')} ({NAME[g.cell('tyrant_phase')]}), on the board {g.cell('e6_st')}")



if __name__ == "__main__":
    main()
