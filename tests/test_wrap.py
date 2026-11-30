"""test_wrap.py -- spec.OBJ_WRAP: u and v repeat."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zeta import cabinet, carts, spec  # noqa: E402


def _frames(name, n, **sw):
    old = {k: getattr(spec, k) for k in sw}
    for k, v in sw.items():
        setattr(spec, k, v)
    try:
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        out = []
        for _ in range(n):
            m.frame(0)
            out.append(np.asarray(m.framebuffer()).copy())
        return out
    finally:
        for k, v in old.items():
            setattr(spec, k, v)


def test_the_bit_is_free_and_seventeen_bits_still_hold():
    used = [v for n, v in vars(spec).items()
            if n.startswith("OBJ_") and isinstance(v, int) and n not in
            ("OBJ_WRAP", "OBJ_JOIN", "OBJ_PAGE_SHIFT", "OBJ_PAGE_MASK")]
    assert not any(v & (spec.OBJ_WRAP | spec.OBJ_JOIN) for v in used)
    assert spec.OBJ_JOIN != spec.OBJ_WRAP
    assert spec.OBJ_JOIN & (spec.OBJ_PAGE_MASK << spec.OBJ_PAGE_SHIFT) == 0
    assert spec.OBJ_WRAP & (spec.OBJ_PAGE_MASK << spec.OBJ_PAGE_SHIFT) == 0
    assert spec.OBJ_WRAP < 1 << 17                 # below OBJ_OTINT's colour
    assert spec.WRAP_UV_MASK * ((1 << spec.WRAP_W_BITS) - 1) < 1 << 17


def test_no_cart_but_its_witness_sets_the_bit():
    for name in carts.names():
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        m.frame(0)
        ol, n = spec.object_list(m.vm.dmem)
        got = any(m.vm.dmem[ol + 1 + k * spec.OL_STRIDE + 5] & spec.OBJ_WRAP
                  for k in range(n))
        # (anchored.zol is the anchors' witness, and its floor repeats:
        # frontier 32 -- the second cart that may set it)
        assert got == (name in ("paved", "anchored")), name
        got = any(m.vm.dmem[ol + 1 + k * spec.OL_STRIDE + 5] & spec.OBJ_JOIN
                  for k in range(n))
        assert got == (name == "mural"), name


def test_a_cart_that_does_not_set_it_is_the_cart_it_was():
    for name in ("pages", "lodspan", "tex"):
        a, b = _frames(name, 6), _frames(name, 6, WRAP_ON=False)
        assert all((x == y).all() for x, y in zip(a, b)), name


def test_unread_the_page_is_stretched_once():
    a, b = _frames("paved", 12), _frames("paved", 12, WRAP_ON=False)
    moved = max(int((x != y).any(axis=2).sum()) for x, y in zip(a, b))
    assert moved > 20000


def test_the_floor_shows_the_page_many_times():
    """Along a row of the floor the page's dark joints come round far more
    often repeated than stretched."""
    def joints(fb):
        row = fb[250].astype(int).sum(axis=1)
        dark = row < 60
        return int((dark[1:] & ~dark[:-1]).sum())
    a, b = _frames("paved", 6)[-1], _frames("paved", 6, WRAP_ON=False)[-1]
    assert joints(a) >= 3 * max(1, joints(b)), (joints(a), joints(b))


def test_sixteen_slots_read_as_the_picture_they_were_cut_from():
    """The mural, face on: across its middle the picture's own rings, not
    one page sixteen times. Unread (JOIN_ON off) the same panel shows a
    single page stretched."""
    a, b = _frames("mural", 24), _frames("mural", 24, JOIN_ON=False)
    moved = max(int((x != y).any(axis=2).sum()) for x, y in zip(a, b))
    assert moved > 20000


def test_a_slot_past_the_last_is_page_zero():
    """The stray panel sits on page 12 with coordinates to 127: its third
    and fourth rows of slots do not exist. With page 0 blanked those rows
    go dark, so page 0 is what they read."""
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("mural")))
    for _ in range(20):
        m.frame(0)
    before = np.asarray(m.framebuffer()).copy()
    m._tex[:spec.TEX_STRIDE] = 0
    m.vm.dmem[spec.TEXF_BASE] = 0
    frame = m.vm.frame
    m.vm.frame = lambda pad, *others: None          # the same scene again
    m.frame(0)
    m.vm.frame = frame
    after = np.asarray(m.framebuffer())
    panel = (slice(40, 115), slice(0, 70))         # where the stray stands
    lit = lambda fb: int((fb[panel].sum(axis=2) > 0).sum())
    assert lit(after) < lit(before) - 500, (lit(before), lit(after))
