#!/usr/bin/env python3
"""gen_sinq.py -- writes carts/witness/sinq.zol: THE FOURTH INSTRUCTION SET, EVERY ANGLE.

Build 124 (docs/research/ZETA-N-BODIES.md H8): sinq, the quarter-wave sine from a cart's own table -- the routine TEAR NOT
DEMON calls some forty times a body a frame, in one instruction. Every angle of the turn (0..1,023), the same angles a
turn and two up and below zero, and the table's own ends: sinq's answer against the first set's long way (the
routine as TND wrote it: and 1,023; the index, folded in the second quarter; the table; negated in the lower half).

The glass is all green, or red with the failures' count in its low bits. A machine without sinq traps at the first.

Run me after changing anything: python3 carts/witness/gen_sinq.py
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import spec                                    # noqa: E402
from zeta.forge import Cart, Table                       # noqa: E402

ONE = 1 << 16


def main():
    cart = Cart("sinq")
    qsin = cart.data(Table([int(round(math.sin(i * 2 * math.pi / 1024) * ONE)) for i in range(257)]), "qsin")
    fail, a, i, k, col, turn = (cart.var(n) for n in ("fail", "a", "i", "k", "col", "turn"))
    p = cart.program()
    p.load(turn).emit("jz first", "jmp go")              # (a turn of angles a frame: 1,024 checks fit its fuel)
    p.mark("first")
    p.set(fail, 0)
    p.mark("go")
    # the long way, as a routine: ( a -- sin a )
    p.emit("jmp main")
    p.mark("long")
    p.push(1023).emit("and", "dup").store(a)
    p.push(255).emit("and").store(i)
    p.load(a).push(256).emit("and", "jz long_q")
    p.push(256).load(i).emit("sub").store(i)
    p.mark("long_q")
    p.push(int(qsin)).load(i).emit("add", "loadi")
    p.load(a).push(512).emit("and", "jz long_p")
    p.push(0).emit("swap", "sub")
    p.mark("long_p")
    p.emit("ret")
    p.mark("main")
    # every angle of the turn, and each again a turn and two up and below zero: k - 2048 .. k + 2048 by 1,024
    for n_, off in enumerate((0, 1024, 2048, -1024, -2048)):
        lab = p.label("turn")
        p.load(turn).push(n_).emit("eq", f"jz {lab}_e")
        p.set(k, 0)
        p.mark(lab)
        p.load(k).push(off).emit("add", "dup", "call long", "swap", f"sinq {int(qsin)}", "eq", f"jz {lab}_bad")
        p.emit(f"jmp {lab}_n")
        p.mark(f"{lab}_bad")
        p.load(fail).push(1).emit("add").store(fail)
        p.mark(f"{lab}_n")
        p.load(k).push(1).emit("add", "dup").store(k).push(1024).emit("lt", f"jz {lab}_e", f"jmp {lab}")
        p.mark(f"{lab}_e")
    p.load(turn).push(1).emit("add").store(turn)
    p.load(turn).push(5).emit("lt", "jz done")
    p.set(spec.DL_BASE, 0).emit("halt")
    p.mark("done")
    p.set(turn, 5)
    p.load(fail).emit("jz green")
    p.push32(0xFF0000).load(fail).push(0xFFFF).emit("and", "or").store(col).emit("jmp drawn")
    p.mark("green")
    p.push32(0x00C040).store(col)
    p.mark("drawn")
    W1, H1 = spec.W - 1, spec.H - 1
    p.set(spec.DL_BASE, 2)
    for t, tri in enumerate(((0, 0, W1, 0, W1, H1), (0, 0, W1, H1, 0, H1))):
        b = spec.DL_BASE + 1 + t * spec.DL_STRIDE
        for j, v in enumerate(tri):
            p.set(b + j, v)
        p.load(col).store(b + 6)
    p.emit("halt")
    cart.write(HERE / "sinq.zol")
    print(cart.report(), "| 5,120 angles")


if __name__ == "__main__":
    main()
