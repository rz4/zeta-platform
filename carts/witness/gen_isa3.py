#!/usr/bin/env python3
"""gen_isa3.py -- writes carts/witness/isa3.zol: THE THIRD INSTRUCTION SET, EVERY EDGE.

Build 118 (frontier 48): addk, seti, jnz -- three idioms TEAR NOT DEMON's full program spelled out some 3,400
times in 32,560 words. Each is run on its edges and its answer compared, the first set's long way, with what
the law says it must be:

  addk   tos + imm, wrapping, the immediate at both its ends
  seti   DMEM[a] = v for v 0, 1, 512, 1,023; the stack as it was; a cell above it not touched
  jnz    taken and not, for 0, 1, -1 and the sign bit alone

The glass is all green, or red with the failed checks in its low bits. A machine without the set traps at
the first of them and draws nothing.

Run me after changing anything: python3 carts/witness/gen_isa3.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import spec                                    # noqa: E402
from zeta.forge import Cart                              # noqa: E402

M = 0xFFFFFFFF
IMIN, IMAX = -(1 << 23), (1 << 23) - 1


def s32(v):
    v &= M
    return v - (1 << 32) if v & (1 << 31) else v


def main():
    cart = Cart("isa3")
    fail, k = cart.var("fail"), cart.var("k")
    cells = cart.var("cells", 4)
    p = cart.program()
    p.set(fail, 0)
    checks = []

    def check(ops, want):
        """run ops (leaving one word), compare with want, the old way"""
        n = len(checks)
        checks.append(want)
        ok = p.label("ok")
        p.emit(*ops)
        p.push32(want & M).emit("eq", f"jz {ok}_bad", f"jmp {ok}")
        p.mark(f"{ok}_bad")
        p.load(fail).push32(1 << (n % 31)).emit("or").store(fail)
        p.mark(ok)

    # addk: the sum, wrapping, at the immediate's own ends
    for v, c in ((5, 3), (-5, 3), (0, 0), (7, -7), ((1 << 31) - 1, 1), (-(1 << 31), -1), (1, IMAX), (-1, IMIN),
                 ((1 << 31) - 1, IMAX), (-(1 << 31), IMIN)):
        check((*push(v), f"addk {c}"), s32(v + c))
    # seti: the value lands, the stack is as it was, the cell beside it is not touched
    for i, v in enumerate((0, 1, 512, spec.SETI_MAX)):
        a = int(cells) + (i & 1) * 2
        check((f"push 77", f"store {a + 1}", f"push -1", f"store {a}", f"seti {spec.seti_word(a, v)}", f"load {a}"), v)
        check((f"load {a + 1}",), 77)
        check(("push 1234", f"seti {spec.seti_word(a, v)}"), 1234)
    # jnz: both ways; the result word is which way it went
    for a in (0, 1, -1, -(1 << 31), 256):
        j = p.label("j")
        check((*push(a), f"jnz {j}_t", "push 0", f"jmp {j}_e", f"{j}_t:", "push 1", f"{j}_e:"), int(a != 0))
    assert len(checks) <= 64
    col = cart.var("col")
    p.load(fail).emit(f"jz {k}_ok")
    p.push32(0xFF0000).load(fail).push(0xFFFF).emit("and", "or").store(col).emit(f"jmp {k}_d")
    p.mark(f"{k}_ok")
    p.push32(0x00C040).store(col)
    p.mark(f"{k}_d")
    W1, H1 = spec.W - 1, spec.H - 1
    p.set(spec.DL_BASE, 2)
    for t, tri in enumerate(((0, 0, W1, 0, W1, H1), (0, 0, W1, H1, 0, H1))):
        b = spec.DL_BASE + 1 + t * spec.DL_STRIDE
        for i, v in enumerate(tri):
            p.set(b + i, v)
        p.load(col).store(b + 6)
    p.emit("halt")
    cart.write(HERE / "isa3.zol")
    print(cart.report(), f"| {len(checks)} checks")


def push(v):
    """the first set's way to push a word (the forge's push32), as ops"""
    v &= M
    sv = s32(v)
    if -(1 << 23) <= sv < (1 << 23):
        return (f"push {sv}",)
    parts = [(v >> 24) & 0xFF, (v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF]
    out = [f"push {parts[0]}"]
    for b in parts[1:]:
        out += ["shl 8", f"push {b}", "or"]
    return tuple(out)


if __name__ == "__main__":
    main()
