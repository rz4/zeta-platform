"""test_lamp.py -- spec.LIGHT_TAB: a corner's turned normal picks its level."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from zeta import cabinet, carts, gpu, spec

TAB = 2000


def _dmem(levels):
    d = [0] * spec.DMEM_WORDS
    d[spec.LIGHT_TAB] = TAB
    for w in range(spec.LIGHT_TAB_WORDS):
        d[TAB + w] = (levels[4 * w] | levels[4 * w + 1] << 8
                      | levels[4 * w + 2] << 16 | levels[4 * w + 3] << 24)
    return d


def _pack(x, y, z):
    b = lambda v: max(-127, min(127, int(round(v * 127)))) & 0xFF
    return b(x) << 16 | b(y) << 8 | b(z)


def test_the_index_is_the_tops_of_the_three_components():
    d = _dmem(list(range(256)))             # every cell answers its own index
    spec_full = spec.LIGHT_FULL
    spec.LIGHT_FULL = 255                   # (so the clamp does not hide it)
    try:
        for x, y, z in ((127, 0, 0), (-127, 0, 0), (0, 127, 0), (0, -127, 0),
                        (0, 0, 127), (0, 0, -127), (73, -73, 73), (-40, 90, -70)):
            w = (x & 0xFF) << 16 | (y & 0xFF) << 8 | (z & 0xFF)
            want = ((x >> 5) & 7) << 5 | ((y >> 5) & 7) << 2 | ((z >> 6) & 3)
            assert spec.light_of(w, d, 0) == want, (x, y, z)
    finally:
        spec.LIGHT_FULL = spec_full


def test_a_byte_past_full_is_full():
    d = _dmem([200] * 256)
    assert spec.light_of(_pack(1, 0, 0), d, 0) == spec.LIGHT_FULL


def test_the_lamp_stays_in_the_room_while_the_body_turns():
    """A table that lights whatever faces +x. Whatever heading a body has,
    the corner of it that faces +x in the WORLD is the lit one."""
    d = _dmem([32 if ((i >> 5) & 7) < 4 else 0 for i in range(256)])
    for yaw in range(0, 1024, 37):
        a = yaw * 2 * math.pi / 1024
        c, s = math.cos(a), math.sin(a)
        for wx, wz in ((0.9, 0.3), (0.9, -0.3), (-0.9, 0.3), (-0.9, -0.3)):
            mx, mz = wx * c + wz * s, -wx * s + wz * c     # the model's normal
            lit = spec.light_of(_pack(mx, 0.2, mz), d, yaw)
            assert lit == (32 if wx > 0 else 0), (yaw, wx, wz, lit)


def test_only_the_heading_turns_it():
    """Pitch and roll are not applied: light_of is not even told them."""
    d = _dmem([32 if ((i >> 5) & 7) < 4 else 0 for i in range(256)])
    assert spec.light_of(_pack(0.9, 0.1, 0.1), d, 0) == 32


def test_the_cell_is_off_unless_64_words_fit_where_it_points():
    d = _dmem([7] * 256)
    n = _pack(0, 1, 0)
    assert spec.light_of(n, d, 0) == 7
    for p in (0, spec.DMEM_WORDS - 63, 0x80000000, 0xFFFFFFFF):
        d[spec.LIGHT_TAB] = p
        assert spec.light_tab(d) == 0
        d[spec.LIGHT_AMB], d[spec.LIGHT_DIF], d[spec.LIGHT_DIR] = 3, 0, 0
        assert spec.light_of(n, d, 0) == 3          # LIGHT_DIR's own answer
    d[spec.LIGHT_TAB] = spec.DMEM_WORDS - 64
    assert spec.light_tab(d) == spec.DMEM_WORDS - 64


def test_every_lit_cart_before_this_is_untouched():
    for name in carts.names():
        if name == "lamp":
            continue
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        assert m.vm.dmem[spec.LIGHT_TAB] == 0, f"{name} boots a light table"
