"""A FIGHTER'S SIGNATURE (the player, 2026-12-16: "the ultimate compliment to a TND player ... you recognize them by the
way they fight"; games/tnd/docs/TND-KINETIC.md, Part III). A tape read as a profile, the game unchanged.

    PYTHONPATH=. python3 games/tnd/measure/signature.py TAPE.ztp [TAPE.ztp ...]              the pad alone: fast
    PYTHONPATH=. python3 games/tnd/measure/signature.py --law CART.zol TAPESTEM [--json OUT]   and the game replayed

OBSERVED from the pad (what was pressed, held, let go -- 60 a second):
  pace        face presses a minute, and the median frames between two presses of the same button (its cadence)
  holds       how long a face button is held, median frames (a tap is 1-3; a thumb that waits holds)
  stillness   share of the play with nothing held; with only a shoulder held (planted)
  shoulders   share of the play in each: none (tank), L (boxer), R (targeting), both (run)
  ways        direction changes a second while a direction is held
OBSERVED from the game (--law: the reference machine replays it; slow, ~1 minute of tape in 3):
  blows       strikes started a minute, by move; enemy health taken a minute; bodies put down a minute
  taken       his health lost a minute
  flow        after a body is put down, frames until his next strike starts (median): one exchange into the next
  room        distinct half-unit squares stood on, a minute: how much of the floor he fights over
What these MEAN -- composed or frantic, a dancer or a berserker -- is supposed, not measured; the numbers are only the
signature's raw strokes, to be read beside the play."""
import sys, json, math, collections
import numpy as np

PAD_UP, PAD_DOWN, PAD_LEFT, PAD_RIGHT = 1, 2, 4, 8
FACE = {"A": 16, "B": 32, "X": 64, "Y": 128}
PAD_L, PAD_R, PAD_START = 256, 512, 1024
DIRS = PAD_UP | PAD_DOWN | PAD_LEFT | PAD_RIGHT


def from_pads(pads):
    """the pad's strokes: pads is a list of the first pad's words, a frame each"""
    n = len(pads)
    mins = n / 3600
    out = {"minutes": round(mins, 2)}
    presses, gaps, holds = collections.Counter(), [], collections.defaultdict(list)
    last_press, held_for = {}, collections.Counter()
    sh = collections.Counter()
    still = planted = 0
    turns, dir_frames, prev_dir = 0, 0, 0
    prev = 0
    for f, w in enumerate(pads):
        w &= 0xFFF
        if w & PAD_START:                          # (the menu: not the fight's)
            prev = w
            continue
        for nm, b in FACE.items():
            if w & b and not prev & b:
                presses[nm] += 1
                if f - last_press.get(nm, -9999) <= 120:
                    gaps.append(f - last_press[nm])
                last_press[nm] = f
            if w & b:
                held_for[nm] += 1
            elif prev & b:
                holds[nm].append(held_for[nm]); held_for[nm] = 0
        s = ("none", "L", "R", "both")[(1 if w & PAD_L else 0) + (2 if w & PAD_R else 0)]
        sh[s] += 1
        if not w:
            still += 1
        elif not w & (DIRS | sum(FACE.values())):
            planted += 1
        d = w & DIRS
        if d:
            dir_frames += 1
            if prev_dir and d != prev_dir:
                turns += 1
        prev_dir = d
        prev = w
    tot = sum(presses.values())
    out["pace"] = {"presses_a_minute": round(tot / max(mins, 1e-9), 1), "cadence_frames": float(np.median(gaps)) if gaps else None,
                   "by_button": {k: round(v / max(mins, 1e-9), 1) for k, v in sorted(presses.items())}}
    out["holds_median_frames"] = {k: float(np.median(v)) for k, v in sorted(holds.items()) if v}
    play = sum(sh.values())
    out["stillness"] = {"nothing_held": round(still / max(play, 1), 3), "shoulder_only": round(planted / max(play, 1), 3)}
    out["shoulders"] = {k: round(sh[k] / max(play, 1), 3) for k in ("none", "L", "R", "both")}
    out["ways"] = {"turns_a_second_while_moving": round(turns / max(dir_frames / 60, 1e-9), 2)}
    return out


def from_law(zol, stem):
    """the game's strokes, the tape replayed on the reference machine (zeta.measure)"""
    from zeta import measure, spec
    S = {k: a for k, (a, w) in measure.names(zol).items()}
    words = lambda p: np.fromfile(p, "<u4").tolist()[:spec.SD_SIM_SLOT_WORDS]
    sd = {}
    for slot, ext in ((7, ".tnd-music.bin"), (6, ".film.bin"), (4, ".card4.bin")):
        try:
            sd[slot] = words(stem + ext)
        except FileNotFoundError:
            pass
    m = measure._machine(zol, sd)
    d = m.vm.dmem
    s32 = lambda v: v - (1 << 32) if v >= 1 << 31 else v
    pads = measure.pads_of(stem + ".ztp")
    moves = ("jab", "cross", "lead_hook", "rear_hook", "special", "lead_uppercut", "rear_uppercut", "gun", "gun_charged")
    strikes, taken, dealt, downs, frames = collections.Counter(), 0, 0, 0, 0
    flow, since_down, squares = [], None, set()
    prev_act, prev_hp, prev_e = 0, None, None
    with measure._Blind(senses=True):
        for f, p in enumerate(pads):
            m.frame(*p)
            if d[S["paused"]] or d[S["film_cut"]]:
                continue
            frames += 1
            act, mv = d[S["f_act"]], d[S["f_mv"]]
            if act and not prev_act:
                strikes[moves[mv] if mv < len(moves) else str(mv)] += 1
                if since_down is not None:
                    flow.append(f - since_down); since_down = None
            prev_act = act
            hp = d[S["p_hp"]]
            if prev_hp is not None and hp < prev_hp:
                taken += prev_hp - hp
            prev_hp = hp
            e = [(d[S[f"e{k}_pos"] + 5], s32(d[S[f"e{k}_pos"] + 6])) for k in range(7)]
            if prev_e:
                for (st0, hp0), (st1, hp1) in zip(prev_e, e):
                    if st0 == 1 and st1 == 1 and hp1 < hp0:
                        dealt += hp0 - hp1
                    if st0 == 1 and st1 == 2:
                        downs += 1; since_down = f
            prev_e = e
            squares.add((round(s32(d[S["px"]]) / 32768), round(s32(d[S["pz"]]) / 32768), d[S["palace_floor"]]))
    mins = frames / 3600
    pm = lambda v: round(v / max(mins, 1e-9), 1)
    return {"play_minutes": round(mins, 2),
            "blows": {"strikes_a_minute": pm(sum(strikes.values())), "by_move": {k: pm(v) for k, v in strikes.most_common()},
                      "health_taken_a_minute": pm(dealt), "put_down_a_minute": pm(downs)},
            "taken_a_minute": pm(taken),
            "flow_median_frames": float(np.median(flow)) if flow else None,
            "room_squares_a_minute": pm(len(squares))}


def main():
    a = sys.argv[1:]
    if a and a[0] == "--law":
        zol, stem = a[1], a[2]
        stem = stem[:-4] if stem.endswith(".ztp") else stem
        from zeta import measure
        pads = [p[0] for p in measure.pads_of(stem + ".ztp")]
        out = {"tape": stem, "pad": from_pads(pads), "game": from_law(zol, stem)}
        if "--json" in a:
            json.dump(out, open(a[a.index("--json") + 1], "w"), indent=1)
        print(json.dumps(out, indent=1))
        return
    from zeta import measure
    for t in a:
        pads = [p[0] for p in measure.pads_of(t)]
        print(t, json.dumps(from_pads(pads)))


if __name__ == "__main__":
    main()
