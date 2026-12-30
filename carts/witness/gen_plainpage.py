#!/usr/bin/env python3
"""gen_plainpage.py -- writes carts/witness/plainpage.zol: A PAGE RUN IS ONLY WHAT spec.page_run SAYS IT IS.

The forms the law refuses, and the header bits it does not read. One page (a box) goes to the far memory in the first
frame, and a second copy of it whose header's nine band bits are all CLEAR. Then every frame lists

    A   a record whose first word carries the tag 0xA8 (an old trusted track): no page run. Nothing is drawn.
    B   a run with bit 14 of its word set (an old yaw header): refused. Nothing is drawn.
    C   a run with bit 15 set (an old every-height mask): refused. Nothing is drawn.
    D   a run with bit 23 set, and a run of no pages: refused. Nothing is drawn.
    H   THE HEADER'S BAND BITS ARE NOT READ: the copy with all nine clear, as an object with no turns, level with the
        default camera and four units before it -- the one pose under which a machine that read those bits as a mask
        would leave the page out. It is drawn, whole.
    R   the plain run, turning: drawn. (The control, and the pick's object.)

A machine that honours any of A to D draws a box where the law draws none; one that reads H's bits draws none where the
law draws one.

Run me after changing anything: python3 carts/witness/gen_plainpage.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import carts as _carts                         # noqa: E402
_carts.on_path()

from zeta import spec                                    # noqa: E402
from zeta.forge import ONE, Cart, Mesh, Table            # noqa: E402
from gen_cube import cube_mesh                           # noqa: E402

SLOT = 40


def page(words, nv, nf, bands=511):
    out = [nv | nf << 9 | bands << 18] + list(words)
    return out + [0] * (spec.PAGE_WORDS - len(out))


def main():
    cart = Cart("plainpage")
    cv, cf = cube_mesh()
    box = Mesh(cv, cf)
    bw = box.words()
    far = cart.data(Table(page(bw[2:], bw[0], bw[1]) + page(bw[2:], bw[0], bw[1], bands=0)), "far")
    t, boot, nobj = cart.var("t"), cart.var("boot"), cart.var("n")
    TAG = spec.PAGE_TAG << 24

    p = cart.program()
    p.addi(t, 1)
    go, done = p.label("go"), p.label("done")
    p.load(boot).emit(f"jz {go}_send", f"jmp {go}")
    p.mark(f"{go}_send")
    p.push32(SLOT * spec.PAGE_WORDS).store(spec.FAR_ADDR)
    p.set(spec.FAR_DMEM, int(far)).set(spec.FAR_LEN, 2 * spec.PAGE_WORDS).set(spec.FAR_GO, spec.FAR_STORE)
    p.set(boot, 1).set(spec.OL_BASE, 0)
    p.emit(f"jmp {done}")
    p.mark(go)
    p.set(nobj, 0)
    T = f"load {int(t)}"
    turn = [T, "push 7", "mul", "push 1023", "and"]
    refused = [0xA8 << 24 | 1 << 19 | SLOT,              # A: the old track's own layout (count in 23:19)
               0xA8 << 24 | 1 << 16 | SLOT,              #    and the tag over a run's layout
               TAG | 1 << 16 | 1 << 14 | SLOT,           # B
               TAG | 1 << 16 | 1 << 15 | SLOT,           # C
               TAG | 1 << 23 | 1 << 16 | SLOT,           # D
               TAG | 0 << 16 | SLOT]
    for k, w in enumerate(refused):
        p.object(nobj, lambda q, w=w: q.push32(w), int((k - 2.5) * 1.3 * ONE), int(1.6 * ONE), int(6 * ONE),
                 0 if k % 2 else turn, box.flags)
    # H: no turns, level with the camera, four units before it; its page's band bits all clear
    p.object(nobj, lambda q: q.push32(TAG | 1 << 16 | (SLOT + 1)), 0, 0, int(4 * ONE), 0, box.flags)
    # R: the plain run
    p.object(nobj, lambda q: q.push32(TAG | 1 << 16 | SLOT), int(-2.4 * ONE), int(-1.2 * ONE), int(6 * ONE), turn, box.flags)
    p.load(nobj).store(spec.OL_BASE)
    p.mark(done)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.write(HERE / "plainpage.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
