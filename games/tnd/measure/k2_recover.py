"""K2 (games/tnd/docs/TND-INCARNATION.md): a fist's recovery is the pad's to choose -- paired fixtures.

    python3 games/tnd/measure/k2_recover.py BASE.zol CANDIDATE.zol

The same pads on both carts, nobody in the way. A blow is thrown with the pad its way (a thumb's lengths: the
button four frames, the pad ten and more); two frames on -- before the blow's live frames are over, where the pad
does nothing to his feet on either cart -- the pad is kept THE BLOW'S WAY, LET GO, or turned AGAINST it, and held
to the swing's end and past it. For each: how far along the blow's way the swing took him (from the frame before the blow
to the swing's last frame; signed), his speed on the swing's last frame (units a second, from his velocity cells), where along it a
second on left him (less than nothing: behind where he threw it -- the pad held against it walks him back), the frames the candidate called followed / planted (its cell `recover`), and the first frame
the two carts part (none: the candidate IS the base there; else it must not be before the recovery's first frame).

Then: a second jab pressed in the first's recovery (the frame it starts, on both); the blow thrown into a wall he
is already against (how far past the base's furthest he gets along his way: nothing); and the same with the
button held until time slows."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

U, D, LT, RT, X, Y, L = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_LEFT, spec.PAD_RIGHT, spec.PAD_X, spec.PAD_Y, spec.PAD_L
ONE = 65536
SEEN = ("px", "pz", "f_vx", "f_vz", "anim", "af", "f_mv", "head", "yaw", "punch_to", "f_sty", "f_c3", "f_buf")
WAYS = (("the blow's way", U), ("let go       ", 0), ("against it   ", D))
# (the stance's shoulder, the lead-in, the button, the frames it is held)
FIX = {
    "tank: a jab from a walk":               (0, [U] * 40, X, 4),
    "tank: Y from a walk":                   (0, [U] * 40, Y, 4),
    "tank: a jab from a stand, pad its way": (0, [0] * 30 + [U] * 2, X, 4),
    "boxer: a jab stepping in":              (L, [L] * 10 + [L | U] * 20, X, 4),
    "boxer: Y stepping in":                  (L, [L] * 10 + [L | U] * 20, Y, 4),
    "tank: a jab from a walk, X held till time slows": (0, [U] * 40, X, 60),
}


def play(cart, pads):
    """-> a row of SEEN (and the candidate's `recover`, 0 on a cart without it) for every frame"""
    g = T._palace_bot(cart)
    for k in range(7):
        if g.cell(f"e{k}_st"):
            g.d[g.syms[f"e{k}_st"]] = 0
    has = "recover" in g.syms
    out = []
    for q in pads:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        out.append([g.cell(n) for n in SEEN] + [g.cell("recover") if has else 0])
    return np.array(out, dtype=np.int64)


def swing(t, i):
    """the swing begun at or after frame i: its first frame, its last"""
    a = t[:, SEEN.index("anim")]
    s = i + int(np.flatnonzero(a[i:] == 2)[0])
    e = s + int(np.flatnonzero(a[s:] != 2)[0]) - 1
    return s, e


def along(t, i):
    """every frame's place along the way the pad pointed at frame i - 1 (his steering's: the blow's own way), from
    where he stood then -- signed: behind it is less than nothing"""
    yaw = t[i - 1, SEEN.index("yaw")] * 2 * np.pi / 1024
    return (-np.sin(yaw) * (t[:, 0] - t[i - 1, 0]) + np.cos(yaw) * (t[:, 1] - t[i - 1, 1])) / ONE


def told(t, i):
    s, e = swing(t, i)
    a = along(t, i)
    spd = float(np.hypot(t[e, 2], t[e, 3])) / ONE * 60
    return s, e, float(a[e]), spd, float(a[min(e + 60, len(t) - 1)])


def parts(a, b):
    """the first frame two traces differ in what both carts have (None: never)"""
    d = np.flatnonzero((a[:, :len(SEEN)] != b[:, :len(SEEN)]).any(axis=1))
    return int(d[0]) if len(d) else None


def moves(cart):
    g = T._palace_bot(cart)
    base = g.syms["p_moves"]
    return {n: [g.d[base + 15 * k + f] for f in range(3)] for k, n in enumerate(("jab", "cross", "lead_hook", "rear_hook", "special"))}


def main():
    gpu.SENSE_ONLY = True
    base, cand = sys.argv[1:3]
    rows = moves(base)
    print("the moves (first live frame, live frames over, swing over):", rows)
    bad = []
    for name, (sh, lead, btn, n) in FIX.items():
        print(name)
        for way, pad in WAYS:
            blow = [sh | U | btn] * min(n, 2) + [sh | pad | btn] * (n - min(n, 2)) + [sh | pad] * 40 + [sh] * 60
            i = len(lead)
            a, b = play(base, lead + blow), play(cand, lead + blow)
            sa, ea, wa, va, oa = told(a, i)
            sb, eb, wb, vb, ob = told(b, i)
            k = parts(a, b)
            f, pl = int((b[:, -1] == 1).sum()), int((b[:, -1] == 2).sum())
            first = int(np.flatnonzero(b[:, -1])[0]) - sb if f + pl else None
            print(f"  {way}: swing {ea - sa + 1:3d} frames | took him {wa:5.2f} -> {wb:5.2f} units | speed at its end {va:5.2f} -> {vb:5.2f}"
                  f" | a second on {oa:5.2f} -> {ob:5.2f} | followed {f:2d}, planted {pl:2d} frames"
                  f" | " + ("IDENTICAL" if k is None else f"parts at the swing's frame {k - sb} (the choice's first: {first})"))
            if pad == 0 and k is not None:
                bad.append(f"{name}: let go, and the carts part at {k}")
            if k is not None and (first is None or k - sb < first):
                bad.append(f"{name} / {way.strip()}: the carts part before the recovery")
            if (sa, ea) != (sb, eb):
                bad.append(f"{name} / {way.strip()}: the swing's frames changed ({sa}..{ea} -> {sb}..{eb})")
    jab_endact = rows["jab"][1]
    for sh, tag in ((0, "tank"), (L, "boxer")):
        print(f"{tag}: a second jab pressed in the first's recovery")
        for way, pad in WAYS:
            lead = [sh] * 10 + [sh | U] * 30
            wait = jab_endact + 1 - 4                              # (so X goes down again one frame into the recovery)
            blow = [sh | U | X] * 2 + [sh | pad | X] * 2 + [sh | pad] * wait + [sh | pad | X] * 4 + [sh | pad] * 30 + [sh] * 40
            i = len(lead)
            got = []
            for cart in (base, cand):
                t = play(cart, lead + blow)
                af = t[:, SEEN.index("af")]
                s, _ = swing(t, i)
                again = s + 1 + int(np.flatnonzero((af[s + 1:] == 0) & (t[s + 1:, 4] == 2))[0])
                got.append((again - s, int(t[again, SEEN.index("punch_to")] - t[again, SEEN.index("yaw")]) & 1023,
                            float(along(t, i)[-1]), int((t[:, -1] != 0).sum())))
            print(f"  {way}: the second starts on the first's frame {got[0][0]} -> {got[1][0]} | its way from his steering"
                  f" {got[0][1] * 360 // 1024} -> {got[1][1] * 360 // 1024} degrees | both left him {got[0][2]:5.2f} -> {got[1][2]:5.2f} along the first's way"
                  f" | frames chosen {got[1][3]}")
            if got[0][:2] != got[1][:2]:
                bad.append(f"{tag} / {way.strip()}: the buffered jab changed")
    for btn, tag in ((X, "a jab"), (Y, "Y")):
        print(f"tank: into the wall, then {tag}, the pad kept its way")
        lead = [U] * 420
        blow = [U | btn] * 4 + [U] * 50 + [0] * 30
        i = len(lead)
        far = []
        for cart in (base, cand):
            t = play(cart, lead + blow)
            far.append((float(along(t, i)[i:].max()), t[-1, 0] / ONE, t[-1, 1] / ONE, int((t[:, -1] == 1).sum())))
        print(f"  furthest along his way past where he stood: {far[0][0]:.4f} -> {far[1][0]:.4f} | ends ({far[0][1]:.3f}, {far[0][2]:.3f})"
              f" -> ({far[1][1]:.3f}, {far[1][2]:.3f}) | followed {far[1][3]} frames")
        print(f"  (the candidate's furthest less the base's: {(far[1][0] - far[0][0]) * ONE:+.0f} 65536ths of a unit; the wall gives a few"
              f" hundred of them on either cart)")
        if far[1][0] > far[0][0] + 0.001:                          # (a thousandth of a unit: nothing he could see)
            bad.append(f"into the wall, {tag}: {far[1][0] - far[0][0]:.4f} units further than the base")
    print("FAILED: " + "; ".join(bad) if bad else "held: let go is the base, nothing parts before the recovery, the buffered jab is on its frame, the wall holds")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
