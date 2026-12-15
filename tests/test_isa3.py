"""ISA generation 3 (spec.OPS: addk, seti, jnz; forge.isa3): the rewrite is exact -- the same memory, the same
stores in the same order (the same seal), fewer words."""
import random

from zeta import asm, spec, vm
from zeta.forge import isa3


def _run(lines, tmp):
    src = tmp / "p.zol"
    src.write_text("\n".join(lines) + "\n")
    cart = asm.assemble(src)
    m = vm.VM(cart)
    m.frame(0)
    return m


def _program(seed):
    r = random.Random(seed)
    out = ["push 3", "store 100"]
    for i in range(120):
        k = r.choice(("set", "setbig", "addk", "idx", "jz", "arith"))
        a = 100 + r.randrange(40)
        if k == "set":
            out += [f"push {r.choice((0, 1, 512, 1023, r.randrange(1024)))}", f"store {a}"]
        elif k == "setbig":                 # (past seti's ten bits, and below nothing: left as it was)
            out += [f"push {r.choice((1024, -1, 70000))}", f"store {a}"]
        elif k == "addk":
            out += [f"load {a}", f"push {r.choice((1, -1, 5, 8388607, -8388608))}", "add", f"store {a}"]
        elif k == "idx":
            out += [f"push {r.randrange(8)}", "push 100", "add", "loadi", f"store {a}"]
        elif k == "jz":
            out += [f"load {a}", f"jz s{i}", f"jmp t{i}", f"s{i}:", "push 9", f"store {a}", f"t{i}:"]
        else:
            out += [f"load {a}", f"load {100 + r.randrange(40)}", "xor", f"store {a}"]
    return out + ["halt"]


def test_isa3_is_exact_and_shorter(tmp_path):
    for seed in range(12):
        long_ = _program(seed)
        short = isa3(long_)
        a, b = _run(long_, tmp_path), _run(short, tmp_path)
        assert not a.trapped and not b.trapped
        assert a.dmem == b.dmem and a.seal == b.seal, seed
        words = lambda ls: sum(1 for ln in ls if not ln.endswith(":"))
        assert words(short) < words(long_)
        assert any(ln.startswith(op) for op in ("addk", "seti", "jnz") for ln in short)


def test_isa3_keeps_what_it_cannot_say():
    assert isa3(["push 1024", "store 5"]) == ["push 1024", "store 5"]          # past ten bits
    assert isa3(["push -1", "store 5"]) == ["push -1", "store 5"]
    assert isa3(["push 5", "x:", "add"]) == ["push 5", "x:", "add"]            # a label between
    assert isa3(["jz a", "jmp b", "c:"]) == ["jz a", "jmp b", "c:"]            # not the next label
    assert isa3(["jz a", "jmp b", "a:"]) == ["jnz b", "a:"]
    assert isa3(["push 7", "store 5"]) == [f"seti {spec.seti_word(5, 7)}"]
