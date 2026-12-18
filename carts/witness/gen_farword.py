#!/usr/bin/env python3
"""gen_far.py -- writes carts/witness/farword.zol: THE FAR MEMORY A WORD AT A TIME (build 126, ISA generation 5).

ldf and stf against the far mover, both ways, across frames:
  frame 0   stf a pattern into 64 words spread over the far memory (0, the top word, every 262,139th between),
            and ldf each straight back in the same frame; the mover asked to store 32 DMEM words at 9,000,000
  frame 1   ldf the 64 again (they last); ldf the mover's 32 (its run landed after frame 0); stf 32 new words at
            12,000,000 and ask the mover to fetch them into DMEM
  frame 2   the mover's fetch landed: each word is the stf's
  then      every frame the counter at far 777 goes up by one, read-modify-write (ldf, add, stf); frame 9 checks it
The glass is green, or red with the failures in its low bits. A machine without ldf/stf traps at the first.

Run me after changing anything: python3 carts/witness/gen_far.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import spec                                    # noqa: E402
from zeta.forge import Cart                              # noqa: E402

ADDRS = [0, spec.FAR_WORDS - 1] + [7 + 262_139 * k for k in range(62)]
pat = lambda k: (0x9E3779B9 * (k + 1)) & 0xFFFFFFFF


def main():
    cart = Cart("farword")
    fail, fr, buf, buf2 = cart.var("fail"), cart.var("fr"), cart.var("buf", 32), cart.var("buf2", 32)
    p = cart.program()
    bad = lambda: p.load(fail).push(1).emit("add").store(fail)
    # frame 0
    p.load(fr).emit("jz f0", "jmp n0")
    p.mark("f0")
    p.set(fail, 0)
    for k, a in enumerate(ADDRS):
        p.push32(pat(k)).push32(a).emit("stf")
        p.push32(a).emit("ldf").push32(pat(k)).emit("eq", f"jz b0_{k}", f"jmp g0_{k}")
        p.mark(f"b0_{k}"); bad(); p.mark(f"g0_{k}")
    for i in range(32):
        p.push32(pat(100 + i)).store(int(buf) + i)
    p.push32(9_000_000).store(spec.FAR_ADDR).set(spec.FAR_DMEM, int(buf)).set(spec.FAR_LEN, 32).set(spec.FAR_GO, spec.FAR_STORE)
    p.emit("jmp end")
    # frame 1
    p.mark("n0")
    p.load(fr).push(1).emit("eq", "jz n1")
    for k, a in enumerate(ADDRS):
        p.push32(a).emit("ldf").push32(pat(k)).emit("eq", f"jz b1_{k}", f"jmp g1_{k}")
        p.mark(f"b1_{k}"); bad(); p.mark(f"g1_{k}")
    for i in range(32):
        p.push32(9_000_000 + i).emit("ldf").push32(pat(100 + i)).emit("eq", f"jz b2_{i}", f"jmp g2_{i}")
        p.mark(f"b2_{i}"); bad(); p.mark(f"g2_{i}")
        p.push32(pat(200 + i)).push32(12_000_000 + i).emit("stf")
    p.push32(12_000_000).store(spec.FAR_ADDR).set(spec.FAR_DMEM, int(buf2)).set(spec.FAR_LEN, 32).set(spec.FAR_GO, spec.FAR_FETCH)
    p.emit("jmp end")
    # frame 2
    p.mark("n1")
    p.load(fr).push(2).emit("eq", "jz n2")
    for i in range(32):
        p.load(int(buf2) + i).push32(pat(200 + i)).emit("eq", f"jz b3_{i}", f"jmp g3_{i}")
        p.mark(f"b3_{i}"); bad(); p.mark(f"g3_{i}")
    p.mark("n2")
    # every frame from 2: the counter at 777
    p.load(fr).push(2).emit("lt", "jz cnt", "jmp end")
    p.mark("cnt")
    p.push(777).emit("ldf").push(1).emit("add").push(777).emit("stf")
    p.load(fr).push(9).emit("eq", "jz end")
    p.push(777).emit("ldf").push(8).emit("eq", "jz b4", "jmp end")
    p.mark("b4"); bad()
    p.mark("end")
    p.load(fr).push(1).emit("add").store(fr)
    # the glass: from frame 10, green or red
    p.load(fr).push(11).emit("lt", "jz paint")
    p.set(spec.DL_BASE, 0).emit("halt")
    p.mark("paint")
    p.load(fail).emit("jz green")
    p.push32(0xFF0000).load(fail).push(0xFFFF).emit("and", "or").emit("jmp drawn")
    p.mark("green")
    p.push32(0x00C040)
    p.mark("drawn")
    col = cart.var("col")
    p.store(col)
    W1, H1 = spec.W - 1, spec.H - 1
    p.set(spec.DL_BASE, 2)
    for t, tri in enumerate(((0, 0, W1, 0, W1, H1), (0, 0, W1, H1, 0, H1))):
        b = spec.DL_BASE + 1 + t * spec.DL_STRIDE
        for j, v in enumerate(tri):
            p.set(b + j, v)
        p.load(col).store(b + 6)
    p.emit("halt")
    cart.write(HERE / "farword.zol")
    print(cart.report(), f"| {len(ADDRS)} far words, two runs of the mover, a counter")


if __name__ == "__main__":
    main()
