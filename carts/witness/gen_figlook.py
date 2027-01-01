#!/usr/bin/env python3
"""gen_figlook.py -- writes carts/witness/figlook.zol: A FIGURE'S LOOK (spec.figure_look, LAW58).

A figure draws nothing itself. Its own light (spec.OBJ_OTINT) and its own outline (spec.OBJ_EDGE, and the colour its
angles word names) are read into every record it brings. Two pages and the part records go to the far memory in the
first frame. Then every frame lists six figures of the SAME three parts (a plain box, a lit box, a gouraud box):

    A   says neither: its parts are drawn by their own words (the middle one outlined in colour 1, by its own).
    B   says a LIGHT, a different one every frame: all three parts take it, the lit and the gouraud ones too.
    C   says an OUTLINE, and a colour that steps through the four: one line round the whole figure, in that colour;
        the middle part's own colour 1 is not read.
    D   says both, and walks through the camera: its faces are cut by the near plane with the look on them.
    E   says both; a part listed in the data memory after it is no record of it, and keeps its own plain words.
    F   names a MATERIAL (spec.MAT_SRC), stepping through none and the three: NOT read into its parts, which are drawn
        as A's are (a part's material is its own word).

With the rule switched off (spec.FIGURE_LOOK) B to E are drawn as A is.

Run me after changing anything: python3 carts/witness/gen_figlook.py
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
from gen_figrule import SLOT, RECS, run, page, lit_cube, rec     # noqa: E402

PART = spec.OBJ_PART | spec.OBJ_CULL


def main():
    cart = Cart("figlook")
    cv, cf = cube_mesh()
    box = Mesh(cv, cf)
    bw = box.words()
    recs = (rec(SLOT, -0.75, 0, 0, 60, PART)
            + rec(SLOT + 1, 0, 0.1, 0, 200 | 1 << spec.EDGE_SEL_SHIFT, PART | spec.OBJ_LIT | spec.OBJ_GOURAUD | spec.OBJ_EDGE)
            + rec(SLOT + 1, 0.75, 0, 0, 500, PART | spec.OBJ_GOURAUD))
    far = cart.data(Table(page(bw[2:], bw[0], bw[1]) + lit_cube() + recs), "far")
    fig = cart.data(Table([3, RECS]), "fig")
    lamp = cart.data(Table([sum((((4 * w + b) * 5) % (spec.LIGHT_FULL + 1)) << (8 * b) for b in range(4)) for w in range(spec.LIGHT_TAB_WORDS)]), "lamp")
    m_box = cart.data(box, "box")
    mats = cart.data(Table([((i * 7 + m * 11) % 32) << 10 | (31 - i) << 5 | (i * 3 + m * 9) % 32 for m in range(3) for i in range(32)]), "mats")
    t, boot, nobj = cart.var("t"), cart.var("boot"), cart.var("n")

    p = cart.program()
    p.addi(t, 1)
    go, done = p.label("go"), p.label("done")
    p.load(boot).emit(f"jz {go}_send", f"jmp {go}")
    p.mark(f"{go}_send")
    p.push32(SLOT * spec.PAGE_WORDS).store(spec.FAR_ADDR)
    p.set(spec.FAR_DMEM, int(far)).set(spec.FAR_LEN, 2 * spec.PAGE_WORDS + len(recs)).set(spec.FAR_GO, spec.FAR_STORE)
    p.set(boot, 1).set(spec.OL_BASE, 0)
    p.emit(f"jmp {done}")
    p.mark(go)
    p.set(spec.LIGHT_TAB, int(lamp))
    p.set(spec.MAT_SRC, int(mats))
    p.set(nobj, 0)
    T = f"load {int(t)}"
    FIG = spec.OBJ_FIGURE
    turn = lambda k: [T, f"push {k}", "mul", "push 1023", "and"]
    light = lambda q: q.emit(T, "push 7", "mul", "push 31", "and", "shl 27", T, "push 3", "mul", "push 31", "and", "shl 22", "or",
                             T, "push 31", "and", "push 31", "xor", "shl 17", "or").push(FIG | spec.OBJ_OTINT).emit("or")
    colour = lambda k: [T, f"push {k}", "mul", "push 1023", "and", T, "shr 3", "push 3", "and", f"shl {spec.EDGE_SEL_SHIFT}", "or"]
    # A: neither
    p.object(nobj, int(fig), int(-2.4 * ONE), int(1.3 * ONE), int(7 * ONE), turn(5), FIG)
    # B: a light
    p.object(nobj, int(fig), int(2.4 * ONE), int(1.3 * ONE), int(7 * ONE), turn(9), light)
    # C: an outline and its colour
    p.object(nobj, int(fig), int(-2.4 * ONE), int(-1.6 * ONE), int(7 * ONE), colour(7), FIG | spec.OBJ_EDGE)
    # D: both, through the camera (z from 6 down past the near plane and back)
    p.object(nobj, int(fig), int(0.2 * ONE), int(-0.5 * ONE),
             [T, "push 63", "and", "push 32", "sub", "dup", "mul", f"push {6 * ONE // 1024}", "mul", f"push {ONE // 4}", "add"],
             colour(3), lambda q: (light(q), q.push(spec.OBJ_EDGE).emit("or")))
    # E: both, and a part listed after it with plain words
    p.object(nobj, int(fig), int(2.4 * ONE), int(-1.6 * ONE), int(7 * ONE), colour(11), lambda q: (light(q), q.push(spec.OBJ_EDGE).emit("or")))
    p.object(nobj, lambda q: q.push32(run(SLOT)), 0, int(1.2 * ONE), 0, 300, PART)
    # F: a material, stepping 0..3
    p.object(nobj, int(fig), 0, int(2.6 * ONE), int(8 * ONE), turn(6), [T, "shr 3", "push 3", "and", f"shl {spec.OBJ_MAT_SHIFT}", f"push {FIG}", "or"])
    # an ordinary box last
    p.object(nobj, int(m_box), 0, int(-2.8 * ONE), int(8 * ONE), turn(4), box.flags)
    p.load(nobj).store(spec.OL_BASE)
    p.mark(done)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.boot(spec.EDGE_RGB, 0x20FF40)
    cart.boot(spec.EDGE_PAL, 31 << 10 | (31 << 5 | 31 << 10) << 16)
    cart.boot(spec.EDGE_PAL + 1, 31 | 31 << 10)
    cart.write(HERE / "figlook.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
