"""test_far.py -- spec.FAR_GO: the far memory, by the mover."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from zeta import cabinet, carts, spec, vm


def _vm():
    m = vm.VM({"imem": [0], "dmem": {}})        # a program that halts at once
    return m


def _ask(m, go, addr, dmem, n):
    d = m.dmem
    d[spec.FAR_ADDR], d[spec.FAR_DMEM], d[spec.FAR_LEN], d[spec.FAR_GO] = \
        addr, dmem, n, go
    m.dma()


def test_what_is_stored_is_what_is_fetched():
    m = _vm()
    for i in range(200):
        m.dmem[1000 + i] = 0xA5000000 + i
    _ask(m, spec.FAR_STORE, 0x7FFFF0, 1000, 200)     # across a row, mid-memory
    assert m.dmem[spec.FAR_GO] == 0
    _ask(m, spec.FAR_FETCH, 0x7FFFF0, 4000, 200)
    assert m.dmem[4000:4200] == m.dmem[1000:1200]
    _ask(m, spec.FAR_FETCH, 0x7FFFF0 + 100, 5000, 50)   # a window of it
    assert m.dmem[5000:5050] == m.dmem[1100:1150]


def test_it_reads_as_zero_until_written():
    m = _vm()
    for i in range(64):
        m.dmem[2000 + i] = 0xFFFFFFFF
    _ask(m, spec.FAR_FETCH, 0xABCDE0, 2000, 64)
    assert m.dmem[2000:2064] == [0] * 64


def test_the_first_and_the_last_word():
    m = _vm()
    m.dmem[100], m.dmem[101] = 11, 22
    _ask(m, spec.FAR_STORE, 0, 100, 1)
    _ask(m, spec.FAR_STORE, spec.FAR_WORDS - 1, 101, 1)
    _ask(m, spec.FAR_FETCH, 0, 200, 1)
    _ask(m, spec.FAR_FETCH, spec.FAR_WORDS - 1, 201, 1)
    assert m.dmem[200:202] == [11, 22]


@pytest.mark.parametrize("go,addr,dmem,n", [
    (3, 0, 100, 4),                                   # no such verb
    (spec.FAR_FETCH, 0, 100, 0),                      # nothing asked
    (spec.FAR_FETCH, 0, 100, spec.FAR_MAX + 1),       # too long
    (spec.FAR_FETCH, spec.FAR_WORDS - 3, 100, 4),     # off the far end
    (spec.FAR_FETCH, spec.FAR_WORDS, 100, 1),
    (spec.FAR_FETCH, 0xFFFFFFFF, 100, 1),
    (spec.FAR_FETCH, 0, spec.DMEM_WORDS - 3, 4),      # off DMEM's end
    (spec.FAR_FETCH, 0, 0x80000000, 1),
])
def test_a_request_that_does_not_fit_moves_nothing_and_clears_go(go, addr, dmem, n):
    m = _vm()
    m.far[0] = m.far[spec.FAR_WORDS - 3] = 0x1234
    before = list(m.dmem)
    _ask(m, go, addr, dmem, n)
    after = list(m.dmem)
    for c in (spec.FAR_ADDR, spec.FAR_DMEM, spec.FAR_LEN, spec.FAR_GO):
        before[c] = after[c] = 0
    assert after == before
    assert m.dmem[spec.FAR_GO] == 0


def test_a_store_sends_what_the_movers_own_requests_just_landed():
    """The far run comes after both of the mover's: a cart can pull a run
    from its segment and send it far in one instant."""
    m = vm.VM({"imem": [0], "dmem": {}, "cram": {str(i): 900 + i for i in range(8)}})
    d = m.dmem
    d[spec.DMA_SRC], d[spec.DMA_DST], d[spec.DMA_LEN], d[spec.DMA_GO] = 0, 3000, 8, 1
    _ask(m, spec.FAR_STORE, 5000, 3000, 8)
    assert [m.far[5000 + i] for i in range(8)] == [900 + i for i in range(8)]


def test_a_machine_whose_far_memory_is_written_refuses_a_snapshot():
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("far")))
    m.frame(0)
    m.snapshot()                                     # nothing stored yet
    for _ in range(8):
        m.frame(0)
    with pytest.raises(cabinet.StateBusy):
        m.snapshot()


def test_no_cart_in_the_tree_already_lives_in_these_cells():
    for name in carts.names():
        if name == "far":
            continue
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        assert not any(m.vm.dmem[spec.FAR_ADDR:spec.FAR_GO + 1]), name
