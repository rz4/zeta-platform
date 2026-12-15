"""tutorial.py -- TEAR NOT DEMON's tutorial: its groups, its moves, each move's words and its SCRIPT.

The player (2026-12-10): "ok now the full tutorial, make the enemy a stationary enemy at the center of the ritual
circle and make sure no ui is shown for the example. each needs to land the hit as described. theres a lot of tech so
make sub menus as needed".

A move is (name, keys, what, script, options). The script is (frames, pad) steps, played from the cart's CRAM a word a
frame (gen_tnd.py: the TUTORIAL driver); every word of a move carries the move's own facts beside the pad, so the game
keeps no table and no cell for them:

    bits  9..0   the pad
    bit   16     END: the script is over, begin again
    bit   17     this move is the LAST ROW of its group
    bit   18     its group is the LAST GROUP
    bits 21..19  the body that stands at the circle's middle (its k: 2 a pawn, 1 the common, 0 the elite, 6 the Tyrant)
    bit   22     that body FIGHTS (else it stands)
    bit   23     that body begins LYING
    bits 29..24  the move's lines (which description plate)
    bits 31..30  where he begins: 1.3 + 2.5 * n units before the middle, facing it

games/tnd/measure/tut_lab.py plays a script on a built cart and says what landed.
"""
U, D, LF, RT, A, B, X, Y, L, R = 1, 2, 4, 8, 16, 32, 64, 128, 256, 512
import os
SLOT = int(os.environ.get("TND_TUTSLOT", "1024"))      # words a move in the CRAM (17 s; TND_TUTSLOT=512: the longest script is 284 frames, and the table is 65,536 words the less)
assert SLOT in (512, 1024)
ROWS = 16                                    # moves a group, at most
END, LASTROW, LASTGRP = 1 << 16, 1 << 17, 1 << 18
PAWN, COMMON, ELITE, TYRANT = 2, 1, 0, 6


def tap(btn, n=1, held=4, gap=8, with_=0):
    """a button tapped n times: held `held` frames, let go `gap`; `with_` (a shoulder, a direction) held all through"""
    return [(held, btn | with_), (gap, with_)] * n


RUN = [(6, L), (4, 0)]                       # (into the run: L tapped, let go; then L held)

REST = [(24, 0)]                             # (a script begins at rest)
TAIL = [(50, 0)]                             # (...and ends there, long enough for the blow to be seen)

IN = [(8, U)]                                # (a step in: the tank's blows are thrown from where they land)

# (name, keys, what, script, options: k the body, fights, lying, start n)
# Every script here was played three loops over in games/tnd/measure/tut_lab.py and lands what its lines say.
GROUPS = (
    ("STANCES", (
        ("TANK", "NO SHOULDER", "UP WALKS  LEFT AND RIGHT TURN",
         REST + [(30, U)] + tap(X, 2, gap=12) + TAIL, {"start": 1}),
        ("BOXER", "L HELD", "ON YOUR TOES  THE PAD STRAFES",
         REST + [(10, L), (16, L | LF), (16, L | RT), (10, L)] + tap(X, 2, gap=12, with_=L) + [(10, L)] + TAIL, {}),
        ("RUN", "L  THEN L HELD", "TAP L  PRESS IT AGAIN AND HOLD",
         REST + RUN + [(50, L | U)] + TAIL, {"start": 3}),
    )),
    ("FISTS", (
        ("JAB STRING", "X  X  X  X", "THREE JABS  THE FOURTH A CROSS",
         REST + IN + tap(X, 4, gap=12) + TAIL, {}),
        ("HOOK", "Y", "Y ALONE  THE LEAD HOOK",
         REST + IN + tap(Y, 1) + TAIL, {}),
        ("UPPERCUT", "X  X  Y", "TWO JABS  Y ENDS IT RISING",
         REST + IN + tap(X, 2, gap=12) + tap(Y, 1) + TAIL, {}),
        ("HAYMAKER", "X  X  X  Y", "THREE JABS  Y ENDS IT HEAVY",
         REST + IN + tap(X, 3, gap=12) + tap(Y, 1) + TAIL, {}),
        ("TURN INTO IT", "DIRECTION + X", "THE BLOW TURNS YOU TO THE PAD",
         REST + tap(A, 1, gap=24) + tap(X, 1, with_=D, gap=30) + TAIL, {}),
        ("STOMP", "R HELD  X", "A BLOW OVER A BODY THAT LIES",
         REST + [(12, U), (10, R)] + tap(X, 1, with_=R) + [(20, R)] + TAIL, {"lying": 1}),
    )),
    ("TIME", (
        ("SLOW TIME", "ANY BUTTON HELD", "HELD IT SLOWS  LET GO IT RUNS",
         REST + IN + [(60, X), (10, 0)] + tap(X, 1) + TAIL, {}),
    )),
    ("GUN", (
        ("SHOT", "B", "B LET GO FIRES",
         REST + tap(B, 1, held=6) + TAIL, {"start": 1}),
        ("CHARGED SHOT", "B HELD", "HELD IT AIMS AND CHARGES",
         REST + [(34, B)] + TAIL, {"start": 1}),
        ("SNAP SHOT", "DIRECTION + B", "IT GOES WHERE THE PAD POINTS",
         REST + [(8, U | B)] + TAIL, {"start": 1}),
        ("EXECUTION", "RUN  DOWN + B", "DOWN AIMS AT A BODY THAT LIES",
         REST + RUN + [(10, L), (24, L | D | B), (10, L | D)] + TAIL, {"lying": 1, "start": 1}),
    )),
    ("TARGETING", (
        ("LOCK", "R HELD", "THE NEAREST  BLOWS GO TO HIM",
         REST + [(20, R)] + tap(X, 2, with_=R, gap=12) + [(10, R)] + TAIL, {}),
        ("THE SPOT", "R + B  UP DOWN", "HIGH  MID  LOW  THEN LET B GO",
         REST + [(10, R), (20, R | B), (5, R | B | U), (15, R | B), (10, R)] + TAIL, {"start": 1}),
        ("RUN LOCK", "L + R HELD", "LOCKED WHILE YOU RUN",
         REST + RUN + [(10, L | R), (40, L | R | LF)] + tap(B, 1, held=6, with_=L | R) + TAIL, {"start": 2}),
    )),
    ("MOVEMENT", (
        ("DODGE", "DIRECTION + A", "THE TANK STEPS ONE WIDTH",
         REST + tap(A, 1, with_=LF, gap=20) + tap(A, 1, with_=RT, gap=20) + TAIL, {}),
        ("QUICK TURN", "A", "A ALONE TURNS YOU ROUND",
         REST + tap(A, 1, gap=30) + tap(A, 1, gap=30) + TAIL, {}),
        ("FLIP", "L HELD  DIRECTION + A", "THE BOXER FLIPS FOUR WIDTHS",
         REST + [(10, L)] + tap(A, 1, with_=L | LF, gap=40) + tap(A, 1, with_=L | RT, gap=40) + TAIL, {}),
        ("JUMP", "L HELD  A  A", "A JUMPS  A AGAIN FLIPS",
         REST + [(10, L)] + tap(A, 1, with_=L, gap=10) + tap(A, 1, with_=L, gap=50) + TAIL, {"start": 1}),
        ("RUNNING JUMP", "RUN  A", "A TAPPED",
         REST + RUN + [(30, L | U)] + tap(A, 1, held=4, with_=L | U, gap=50) + TAIL, {"start": 3}),
        ("LONG JUMP", "RUN  A HELD", "A HELD  THEN LET GO",
         REST + RUN + [(30, L | U), (16, L | U | A), (60, L | U)] + TAIL, {"start": 3}),
        ("SLIDE", "RUN  Y", "Y SLIDES  HELD IT KEEPS SLIDING",
         REST + RUN + [(24, L | U), (30, L | U | Y), (20, L)] + TAIL, {"start": 2}),
        ("TACKLE", "RUN  X", "X DIVES AND TAKES HIM DOWN",
         REST + RUN + [(24, L | U)] + tap(X, 1, with_=L | U, gap=40) + TAIL, {"start": 2}),
    )),
    ("AIR", (
        ("HANDSPRING", "RUN  A  X", "X IN THE JUMP  DOWN THEN UP",
         REST + RUN + [(24, L | U)] + tap(A, 1, with_=L | U, gap=10) + tap(X, 1, with_=L | U, gap=50) + TAIL, {"start": 2}),
        ("POGO", "RUN  A  X X X", "X AGAIN AND AGAIN OFF THE BODY",
         REST + RUN + [(24, L | U)] + tap(A, 1, with_=L | U, gap=10) + tap(X, 5, held=4, with_=L, gap=14) + [(40, L)] + TAIL, {"start": 2}),
        ("SLAM", "RUN  A  A  X", "A AGAIN FLIPS  X SLAMS DOWN",
         REST + RUN + [(20, L | U)] + tap(A, 1, with_=L | U, gap=6) + tap(A, 1, with_=L | U, gap=6) + tap(X, 1, with_=L | U, gap=50) + TAIL, {"start": 3}),
        ("LANCE", "RUN  A  Y", "Y IN THE JUMP  STRAIGHT DOWN",
         REST + RUN + [(24, L | U)] + tap(A, 1, with_=L | U, gap=10) + tap(Y, 1, with_=L | U, gap=50) + TAIL, {"start": 2}),
        ("FLIP KICK", "L HELD  UP + A  X", "X IN THE BOXER'S FLIP",
         REST + [(10, L)] + tap(A, 1, with_=L | U, gap=6) + tap(X, 1, with_=L, gap=40) + TAIL, {}),
        ("SWEEP", "L HELD  UP + A  Y", "Y IN THE FLIP SENDS THEM OUT",
         REST + [(10, L)] + tap(A, 1, with_=L | U, gap=6) + tap(Y, 1, with_=L, gap=40) + TAIL, {}),
        ("AIR SHOT", "IN THE AIR  R + B", "B FIRES AT ONCE  R AIMS IT",
         REST + [(10, L)] + tap(A, 1, with_=L | LF, gap=6) + tap(B, 1, with_=L | R, gap=40) + TAIL, {"start": 1}),
        ("WALL JUMP", "RUN  A  A AT A WALL", "A OFF THE WALL TURNS YOU BACK",
         REST + tap(A, 1, gap=20) + RUN + [(30, L | U)] + tap(A, 1, with_=L | U, gap=12) + tap(A, 1, with_=L | U, gap=60) + TAIL, {"start": 3}),
    )),
    ("ENEMIES", (
        ("PAWN", "ONE HAYMAKER", "A LONG TELL  STEP ASIDE",
         REST + [(260, 0)], {"k": PAWN, "fights": 1, "start": 1}),
        ("COMMON", "JAB  CROSS", "A SHORTER TELL  TWO BLOWS",
         REST + [(260, 0)], {"k": COMMON, "fights": 1, "start": 1}),
        ("ELITE", "HOOKS  UPPERCUT", "QUICK  AND IT DODGES",
         REST + [(260, 0)], {"k": ELITE, "fights": 1, "start": 1}),
        ("TYRANT", "THE WHOLE KIT", "ITS TELL SHORTENS AS IT BLEEDS",
         REST + [(260, 0)], {"k": TYRANT, "fights": 1, "start": 1}),
    )),
)


def words():
    """the CRAM table: group g's move r at ((g * ROWS + r) * SLOT), SLOT words each; and the flat list of moves"""
    out, flat = [0] * (len(GROUPS) * ROWS * SLOT), []
    assert len(GROUPS) <= 16
    for g, (_, moves) in enumerate(GROUPS):
        assert 1 <= len(moves) <= ROWS
        for r, (name, keys, what, script, opt) in enumerate(moves):
            d = len(flat)
            assert d < 64, "more moves than the word's six bits of lines"
            flat.append((name, keys, what))
            tag = ((LASTROW if r == len(moves) - 1 else 0) | (LASTGRP if g == len(GROUPS) - 1 else 0)
                   | (opt.get("k", PAWN) << 19) | (int(bool(opt.get("fights"))) << 22) | (int(bool(opt.get("lying"))) << 23)
                   | (d << 24) | (opt.get("start", 0) << 30))
            fr = [pad for n, pad in script for _ in range(n)]
            assert fr and fr[0] == 0, f"{name}: a script begins with a frame at rest"
            assert len(fr) < SLOT, f"{name}: {len(fr)} frames, a move has {SLOT - 1}"
            at = (g * ROWS + r) * SLOT
            for i, pad in enumerate(fr):
                assert 0 <= pad < 1024
                out[at + i] = tag | pad
            out[at + len(fr)] = tag | END
    return out, flat


def flat():
    return words()[1]
