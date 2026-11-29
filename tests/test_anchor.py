"""test_anchor.py -- spec.TEX_ANCHOR: the divide at anchors, a line between."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zeta import cabinet, carts, gpu, spec  # noqa: E402


def _both(name, frames):
    """(with the cell as the cart has it forced on, forced off, the tally)"""
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
    for _ in range(frames):
        m.frame(0)
    d = list(m.vm.dmem)
    tex = m._tex if m._tex_bands is None else m._tex_bands
    d[spec.TEX_ANCHOR] = 1
    on = np.asarray(gpu.render(list(d), m._cram, tex, far=m._far_words)).astype(int)
    tally = dict(gpu.LAST)
    d[spec.TEX_ANCHOR] = 0
    off = np.asarray(gpu.render(list(d), m._cram, tex, far=m._far_words)).astype(int)
    return on, off, tally


def test_at_an_anchor_the_pixel_is_the_divide_s_own():
    """A span of one segment or less begins at an anchor: a face narrower
    than a pixel wide per row draws what it drew."""
    on, off, tally = _both("lodspan", 6)
    assert tally["anchor_px"] > 0
    # the far plane is span-level; its rows are long and still nearly all agree
    assert int((on != off).any(axis=2).sum()) < 200


def test_it_is_close_to_the_divide_a_pixel_on_a_floor():
    on, off, tally = _both("paved", 30)
    assert tally["anchor_px"] > 40000
    differ = int((on != off).any(axis=2).sum())
    assert differ < tally["anchor_px"] // 500, differ      # a fifth of a percent


def test_it_spends_a_divide_every_sixteen_pixels():
    _, _, tally = _both("paved", 30)
    px, spans, n = tally["anchor_px"], tally["anchor_spans"], tally["anchor_n"]
    assert n <= 2 * spans + px // spec.ANCHOR_STEP
    assert 6 * px > 3 * (px + 6 * n + 5 * spans)           # the ladder's beats, halved and more


def test_what_the_cell_does_not_touch():
    for name in ("pages", "mural", "tex"):                 # per pixel, or joined
        on, off, tally = _both(name, 20)
        assert tally["anchor_px"] == 0 and (on == off).all(), name


def test_no_cart_but_its_witness_sets_the_cell():
    for name in carts.names():
        if name == "anchored":
            continue
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        for _ in range(3):
            m.frame(0)
        assert m.vm.dmem[spec.TEX_ANCHOR] == 0, name


def test_unread_it_is_the_divide_a_pixel():
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("anchored")))
    for _ in range(20):
        m.frame(0)
    a = np.asarray(m.framebuffer()).copy()
    spec.ANCHOR_ON = False
    try:
        n = cabinet.VirtualMachine(cabinet.load_cart(carts.path("anchored")))
        for _ in range(20):
            n.frame(0)
        b = np.asarray(n.framebuffer())
    finally:
        spec.ANCHOR_ON = True
    assert int((a != b).any(axis=2).sum()) > 1000
