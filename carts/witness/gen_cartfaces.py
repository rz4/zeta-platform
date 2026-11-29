#!/usr/bin/env python3
"""gen_cartfaces.py -- writes carts/witness/cartfaces.zol: 4,000 cart faces a frame.

THE STORE HOLDS 4,096 FACES (spec.CM_FMAX), and held 2,048. One cart mesh
of 200 corners and 500 faces is listed nine times and a small one after:

    eight of them    1,600 corners and 4,000 faces: all admitted, all
                     drawn -- twice what the store took before
    the ninth        4,500 faces: it does not fit, and draws nothing
    the small one    30 more: 4,030. A mesh refused took no room.

The faces are small, so that four thousand of them are a frame's work and
not three; they turn, so the bins fill differently every frame.

Run me after changing anything: python3 carts/witness/gen_cartfaces.py
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import carts as _carts                         # noqa: E402
_carts.on_path()

from zeta import spec                                    # noqa: E402
from zeta.forge import ONE, Cart, Table                  # noqa: E402

SHIFT = 2


def shell(seed, nv, nf, r):
    """corners on a sphere, each face three NEAR corners: small faces"""
    g = np.random.default_rng(seed)
    d = g.normal(size=(nv, 3))
    v = (d / np.linalg.norm(d, axis=1)[:, None] * r).astype(int)
    f = []
    for _ in range(nf):
        a = int(g.integers(nv))
        near = np.argsort(((v - v[a]) ** 2).sum(axis=1))[1:6]
        b, c = (int(x) for x in g.choice(near, 2, replace=False))
        f.append((a, b, c))
    return v, f, g.integers(1, 1 << 15, nf)


def halves(h):
    h = [int(x) & 0xFFFF for x in h] + [0]
    return [h[i] | h[i + 1] << 16 for i in range(0, len(h) - 1, 2)]


def main():
    cart = Cart("cartfaces")
    descs = {}

    def place(name, v, f, c):
        vs = cart.cram(Table(halves(v.reshape(-1))), name + "_v")
        fs = cart.cram(Table([a | b << 10 | c_ << 20 for a, b, c_ in f]), name + "_f")
        cs = cart.cram(Table(halves(c)), name + "_c")
        descs[name] = int(cart.data(Table([len(v) | len(f) << 16, int(vs), int(fs),
                                           int(cs), SHIFT]), name))
    place("wide", *shell(5, 200, 500, 5200))
    place("small", *shell(6, 20, 30, 5200))
    assert 8 * 500 <= spec.CM_FMAX < 9 * 500 and 9 * 200 <= spec.CM_VMAX

    n = cart.var("n")
    p = cart.program()
    p.set(n, 0)
    spots = [(-2.4 + 1.6 * (k % 4), 0.9 - 1.8 * (k // 4)) for k in range(8)] + [(0.0, 0.0)]
    for k, (x, y) in enumerate(spots):
        p.object(n, descs["wide"], int(x * ONE), int(y * ONE), int(7 * ONE),
                 [f"load {spec.REG_FRAME}", f"push {3 + k}", "mul", "push 1023", "and"],
                 spec.OBJ_CART)
    p.object(n, descs["small"], 0, 0, int(5 * ONE), 0, spec.OBJ_CART)
    p.load(n).store(spec.OL_BASE)
    p.emit("halt")
    cart.boot(spec.CAM_Z, 0)
    cart.write(HERE / "cartfaces.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
