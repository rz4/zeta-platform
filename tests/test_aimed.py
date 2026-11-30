"""test_aimed.py -- spec.TEXF_BASE: texture pages aimed out of the far memory."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zeta import cabinet, carts, spec  # noqa: E402


def _machine(frames=0):
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("aimed")))
    for _ in range(frames):
        m.frame(0)
    return m


def _page(m, slot):
    o = slot * spec.TEX_STRIDE
    return m._tex[o:o + spec.TEX_STRIDE].tolist()


def _far_page(m, at):
    out = []
    for i in range(spec.TEX_WORDS):
        w = m.vm.far.get(at + i, 0)
        out += [w & 0xFFFF, (w >> 16) & 0xFFFF]
    return out


def test_the_rules_of_the_list():
    d = [0] * spec.DMEM_WORDS
    assert spec.tex_aims(d) == []
    d[spec.TEXF_BASE] = 3
    d[spec.TEXF_BASE + 1] = (7 << 24) | 1000
    d[spec.TEXF_BASE + 2] = (1 << 24) | (spec.FAR_WORDS - spec.TEX_WORDS + 1)   # off the end
    d[spec.TEXF_BASE + 3] = (25 << 24) | (spec.FAR_WORDS - spec.TEX_WORDS)      # no such slot
    assert spec.tex_aims(d) == [(7, 1000), (0, spec.FAR_WORDS - spec.TEX_WORDS)]
    d[spec.TEXF_BASE + 1] |= 0xE0 << 24            # the slot is five bits, as an object's
    assert spec.tex_aims(d)[0] == (7, 1000)
    d[spec.TEXF_BASE] = 0xFFFFFFFF                 # read as TEXF_MAX
    assert len(spec.tex_aims(d)) == spec.TEXF_MAX - 1


def test_a_slot_holds_what_its_last_aim_named():
    m = _machine(8)                                # six to store, two aimed
    aims = spec.tex_aims(m.vm.dmem)
    assert len(aims) == 5
    last = {}
    for slot, at in aims:
        last[slot] = at
    assert set(last) == {0, 1, 2, 3}
    for slot, at in last.items():
        assert _page(m, slot) == _far_page(m, at)
    assert any(_page(m, 0))


def test_more_pages_in_a_frame_than_the_loader_moved():
    m = _machine(7)
    before = [_page(m, s) for s in range(4)]
    m.frame(0)
    assert sum(_page(m, s) != before[s] for s in range(4)) == 4


def test_an_aim_lands_after_the_page_from_dmem():
    """TEX_SRC and an aim at the same slot in one frame: the aim wins."""
    m = _machine(8)
    d = m.vm.dmem
    m2 = _machine(8)
    src = next(a for a in range(spec.USER_BASE, 8000) if any(d[a:a + 8]))
    m.vm.far.update({500000 + i: 0x7FFF7FFF for i in range(spec.TEX_WORDS)})

    def late(vm=m.vm, frame=m.vm.frame):           # after the program, before the loads
        def f(pad, *others):
            frame(pad, *others)
            vm.dmem[spec.TEX_SRC], vm.dmem[spec.TEX_PAGE] = src, 9
            vm.dmem[spec.TEXF_BASE], vm.dmem[spec.TEXF_BASE + 1] = 1, (9 << 24) | 500000
        return f
    m.vm.frame = late()
    m.frame(0)
    assert set(_page(m, 9)) == {0x7FFF}
    assert not any(_page(m2, 9))


def test_no_cart_in_the_tree_already_lives_in_these_cells():
    for name in carts.names():
        if name == "aimed":
            continue
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        for _ in range(3):
            m.frame(0)
        assert not any(m.vm.dmem[spec.TEXF_BASE:spec.TEXF_BASE + 1 + spec.TEXF_MAX]), name


def test_switched_off_no_aim_loads():
    spec.TEXF_ON = False
    try:
        m = _machine(10)
        assert not m._tex.any()
    finally:
        spec.TEXF_ON = True
    assert _machine(10)._tex.any()
