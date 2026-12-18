"""zcc (zeta/zcc.py): C for the Zeta -- each program compiled, run on the law, its answers what C says they are."""
import tempfile
from pathlib import Path

import pytest

pytest.importorskip("pycparser")                  # (zcc's parser; the gates image carries it from its next build)
from zeta import cabinet, spec, zcc  # noqa: E402
from zeta.forge import Cart


def run(src, calls, externs=None, frames=1, init=True):
    """compile src; a frame that calls each (fn, args) and stores its value in a cell; -> the values"""
    cart = Cart("zcc_test")
    p = cart.program()
    out = cart.var("out", len(calls))
    mod = zcc.Module(src, prefix="t", externs=externs or {}, alloc=cart.var)
    if init:
        mod.init(p)
    for i, (fn, args) in enumerate(calls):
        mod.call(p, fn, *args)
        if not mod.fns[fn].void:
            p.store(int(out) + i)
    p.emit("halt")
    mod.emit(p)
    with tempfile.TemporaryDirectory() as d:
        path = cart.write(Path(d) / "t.zol")
        m = cabinet.VirtualMachine(cabinet.load_cart(path))
        for _ in range(frames):
            m.frame(0, 0, 0, 0)
        assert not m.vm.trapped
        return [spec.s32(m.vm.dmem[int(out) + i]) for i in range(len(calls))], m


def test_arithmetic_and_precedence():
    src = "int f(int a, int b) { return a * b + (a - b) * 3 - -a; }"
    v, _ = run(src, [("f", (7, 4)), ("f", (-5, 9))])
    assert v == [7 * 4 + 3 * 3 + 7, -5 * 9 + (-14) * 3 - 5]


def test_comparisons_and_logic():
    src = """
    int c(int a, int b) { return (a < b) + 2 * (a > b) + 4 * (a <= b) + 8 * (a >= b) + 16 * (a == b) + 32 * (a != b); }
    int l(int a, int b) { return (a && b) + 2 * (a || b) + 4 * !a; }"""
    v, _ = run(src, [("c", (1, 2)), ("c", (2, 1)), ("c", (3, 3)), ("l", (0, 5)), ("l", (3, 0)), ("l", (0, 0))])
    assert v == [1 + 4 + 32, 2 + 8 + 32, 4 + 8 + 16, 2 + 4, 2, 4]


def test_shifts_and_power_of_two_division_truncate_as_c():
    src = "int d(int x) { return x / 8; } int m(int x) { return x % 8; } int s(int x) { return (x << 3) >> 1; }"
    xs = [37, -37, 8, -8, 0, -1]
    v, _ = run(src, [("d", (x,)) for x in xs] + [("m", (x,)) for x in xs] + [("s", (5,))])
    assert v == [int(x / 8) for x in xs] + [x - int(x / 8) * 8 for x in xs] + [20]


def test_loops_break_continue_and_globals():
    src = """
    int tab[10];
    int total;
    int fill(int n) { int i; for (i = 0; i < n; i++) tab[i] = i * i; return n; }
    int sum(int n) {
        int i = 0; total = 0;
        while (1) { if (i >= n) break; if (i % 2) { i++; continue; } total += tab[i]; i++; }
        return total;
    }"""
    v, _ = run(src, [("fill", (10,)), ("sum", (10,))])
    assert v == [10, sum(i * i for i in range(0, 10, 2))]


def test_initialised_globals_and_ternary_and_do_while():
    src = """
    int k[5] = {3, 1, 4, 1, 5};
    int big = 0x12345678;
    int best(void) { int i = 0, b = -1; do { b = k[i] > b ? k[i] : b; i++; } while (i < 5); return b; }
    int hi(void) { return big >> 16; }"""
    v, _ = run(src, [("best", ()), ("hi", ())])
    assert v == [5, 0x1234]


def test_far_memory_and_peek_poke():
    src = """
    extern int cell;
    void put(int a, int v) { __stf(a, v); }
    int get(int a) { return __ldf(a); }
    int poke_peek(int v) { __poke(cell, v); return __peek(cell) + 1; }"""
    cart_cell = 5000
    v, m = run(src, [("put", (0x123456, 99)), ("get", (0x123456,)), ("poke_peek", (41,))], externs={"cell": cart_cell})
    assert v[1:] == [99, 42]
    assert m.vm.far[0x123456] == 99


def test_no_recursion():
    with pytest.raises(zcc.ZccError):
        zcc.Module("int f(int n) { return n ? f(n - 1) : 0; }", prefix="r", alloc=lambda n, k=1: 4000)


def test_variable_shift_is_refused():
    with pytest.raises(zcc.ZccError):
        run("int f(int a, int b) { return a << b; }", [("f", (1, 2))])
