#!/usr/bin/env python3
"""gen_cartcrowd.py -- writes carts/witness/cartcrowd.zol: cart meshes on the long list.

THE GAP crowd.zol LEFT. The long list (spec.OLX_PTR) moved the cart-mesh
store's table of objects from 64 entries read the clock they are asked
to 512 in block RAM read a clock late -- and the only cart that drew a
mesh from the cart was cartmesh.zol, on the short list, fourteen objects.
Nothing crossed a cart mesh whose place in the list is past the 64th.

Three hundred and twenty objects on the long list. Most are small
tetrahedra held in DMEM; among them, at places 3, 70, 130, 200, 257,
300 and 319, lumps drawn from the cart's segment through descriptors --
two of them outlined, one object-tinted, one refused (its vertices run
off the cart), and a tetrahedron after every one, so that an entry of
the table read for the wrong object shows at once. The lens turns.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
import numpy as np                                       # noqa: E402
from zeta import spec                                    # noqa: E402
from zeta.forge import Cart, Mesh, Table, ONE            # noqa: E402

SHIFT = 2
LISTED = 320
CARTS = {3: "a", 70: "b", 130: "a", 200: "bad", 257: "c", 300: "b", 319: "c"}


def lump(seed, nv, nf, r=7000):
    g = np.random.default_rng(seed)
    v = g.integers(-r, r, (nv, 3))
    f = [tuple(int(i) for i in g.choice(nv, 3, replace=False)) for _ in range(nf)]
    return v, f, g.integers(1, 1 << 15, nf)


def halves(h):
    h = [int(x) & 0xFFFF for x in h] + [0]
    return [h[i] | h[i + 1] << 16 for i in range(0, len(h) - 1, 2)]


def tetra(s=0.16, h=0.32):
    v = []
    for x, y, z in [(-s, 0, -s), (s, 0, -s), (0, 0, s), (0, h, 0)]:
        v += [int(x * ONE), int(y * ONE), int(z * ONE)]
    return v, [(0, 1, 3, 0xD8C060), (1, 2, 3, 0xA08840),
               (2, 0, 3, 0x786428), (0, 2, 1, 0x403010)]


def main():
    cart = Cart("cartcrowd")
    descs = {}

    def place(name, v, f, c, shift=SHIFT):
        vs = cart.cram(Table(halves(v.reshape(-1))), name + "_v")
        fs = cart.cram(Table([a | b << 10 | c_ << 20 for a, b, c_ in f]), name + "_f")
        cs = cart.cram(Table(halves(c)), name + "_c")
        descs[name] = int(cart.data(Table([len(v) | len(f) << 16, int(vs), int(fs),
                                           int(cs), shift]), name))

    place("a", *lump(11, 40, 60))
    place("b", *lump(12, 33, 41), shift=3)
    place("c", *lump(13, 52, 80))
    descs["bad"] = int(cart.data(Table([40 | 60 << 16, spec.CRAM_WORDS - 3, 1, 1,
                                        SHIFT]), "bad"))
    tv, tf = tetra()
    tet = int(cart.data(Mesh(tv, tf), "tet"))

    F = spec.OBJ_CART
    flags = {3: F | spec.OBJ_CULL, 70: F | spec.OBJ_EDGE, 130: F,
             200: F, 257: F | spec.OBJ_EDGE,
             300: F | spec.OBJ_OTINT | 25 << 27 | 12 << 22 | 30 << 17,
             319: F | spec.OBJ_CULL}
    words = [LISTED]
    for i in range(LISTED):
        col, row = i % 20, i // 20
        x = int((col - 9.5) * 0.55 * ONE)
        z = int((1.5 + row * 0.6) * ONE)
        y = int((row * 0.12 - 0.6) * ONE)
        if i in CARTS:
            words += [descs[CARTS[i]], x, y + int(0.4 * ONE), z,
                      (i * 53) & 1023, flags[i]]
        else:
            words += [tet, x, y, z, (i * 37) & 1023,
                      spec.OBJ_EDGE if i % 5 == 0 else 0]
    lst = cart.data(Table([w & spec.WORD_MASK for w in words]), "list")
    assert int(lst) <= spec.DMEM_WORDS - 1 - spec.OLX_MAX * spec.OL_STRIDE

    cart.boot(spec.OLX_PTR, int(lst))
    cart.boot(spec.CAM_Y, int(0.5 * ONE))
    cart.boot(spec.CAM_Z, int(-1.0 * ONE))
    p = cart.program()
    # the lens swings a few degrees each way
    p.load(spec.REG_FRAME).push(2).emit("mul").push(63).emit("and")
    p.push(32).emit("sub").push(1023).emit("and").store(spec.CAM_YAW)
    p.emit("halt")
    cart.write(HERE / "cartcrowd.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
