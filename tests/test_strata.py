"""test_strata.py -- spec.TEXB_PTR: slots aimed again between the bands."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zeta import cabinet, carts, spec  # noqa: E402

N, X = spec.TEXB_NEXT, spec.TEXB_NONE


def _d(entries, n=None, ptr=1000):
    d = [0] * spec.DMEM_WORDS
    d[spec.TEXB_PTR] = ptr
    if 0 <= ptr < spec.DMEM_WORDS - len(entries) - 1:
        d[ptr] = len(entries) if n is None else n
        d[ptr + 1:ptr + 1 + len(entries)] = entries
    return d


def test_the_rules_of_the_list():
    a = lambda slot, at, bits=0: (slot << 24) | at | bits
    got = spec.tex_band_aims(_d([a(0, 10), a(1, 20), a(2, 30, N), a(0, 0, N | X),
                                 a(3, 40, N), a(4, 50)]))
    assert got[:4] == [[(0, 10), (1, 20)], [(2, 30)], [], [(3, 40), (4, 50)]]
    assert not any(got[4:])
    # the first aim begins the NEXT band: band 1 has none
    assert spec.tex_band_aims(_d([a(5, 7, N)]))[:2] == [[], [(5, 7)]]
    # off the far end, and a slot that does not exist
    got = spec.tex_band_aims(_d([a(1, spec.FAR_WORDS - spec.TEX_WORDS + 1), a(25, 9)]))
    assert got[0] == [(0, 9)]
    # past the last band: never reached, nor anything after it
    every = [a(0, i, N) for i in range(12)]
    got = spec.tex_band_aims(_d(every))
    assert [b for b in got] == [[]] + [[(0, i)] for i in range(7)]


def test_a_pointer_that_does_not_fit_is_no_list():
    a = (0 << 24) | 5
    for ptr in (0, spec.DMEM_WORDS - spec.TEXB_MAX, spec.DMEM_WORDS + 5, 0xFFFFFFFF):
        assert not any(spec.tex_band_aims(_d([a], ptr=ptr))), ptr
    assert any(spec.tex_band_aims(_d([a], ptr=spec.DMEM_WORDS - 1 - spec.TEXB_MAX)))


def test_the_count_is_read_as_the_most():
    d = _d([5] * 200, n=0xFFFFFFFF)
    assert sum(len(b) for b in spec.tex_band_aims(d)) == spec.TEXB_MAX


def test_a_band_is_painted_from_the_pages_in_the_slots_then():
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("strata")))
    for _ in range(8):
        m.frame(0)
    assert m._tex_bands is not None and m._tex_bands.shape[0] == spec.TILE_ROWS
    assert (m._tex_bands[-1] == m._tex).all()      # the frame ends as band 8 left it
    fb = np.asarray(m.framebuffer())
    col = fb[:, 20].astype(int)                    # down the wall, clear of the box
    rows = [tuple(col[b * spec.TILE_H:(b + 1) * spec.TILE_H].sum(axis=0))
            for b in range(spec.TILE_ROWS)]
    assert len(set(rows)) >= 5, "the wall is not a different page down the glass"


def test_unread_the_glass_is_band_zero_s():
    def run(on):
        spec.TEXB_ON = on
        try:
            m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("strata")))
            for _ in range(8):
                m.frame(0)
            return np.asarray(m.framebuffer()).copy(), m._tex_bands
        finally:
            spec.TEXB_ON = True
    (a, ta), (b, tb) = run(True), run(False)
    assert tb is None and ta is not None
    assert int((a != b).any(axis=2).sum()) > 15000
    assert (a[:spec.TILE_H] == b[:spec.TILE_H]).all()      # band 0 is the same


def test_no_cart_but_its_witness_sets_the_pointer():
    for name in carts.names():
        if name == "strata":
            continue
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        for _ in range(3):
            m.frame(0)
        assert m.vm.dmem[spec.TEXB_PTR] == 0, name
