"""Build 125 (spec.VPM_BASE): the program in the cart. The law reads instruction pc from the cart's words at
VPM_BASE + pc; VPM_BASE is latched at the frame's start; the overlay mover moves nothing while it is set; a pc past
spec.VPM_WORDS traps; VPM_BASE 0 is IMEM, as every cart before it."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from zeta import asm, cabinet, spec  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _cart(tmp_path, lines):
    p = tmp_path / "t.zol"
    p.write_text("\n".join(lines) + "\n")
    return asm.assemble(p)


def test_witness_is_green():
    m = cabinet.VirtualMachine(asm.assemble(ROOT / "carts/witness/vpm.zol"))
    d = m.vm.dmem
    for _ in range(12):
        m.frame(0)
    assert not m.vm.trapped
    assert d[13000] == 8 and d[13001] == 0 and d[13031] == 0x00C040


def test_latched_at_the_frames_start(tmp_path):
    # program A at 100 stores 5 into 2000, then VPM_BASE := 200 and stores 6 -- still A's frame;
    # program B at 200 stores 7
    a = [f"push 5", "store 2000", "push 200", f"store {spec.VPM_BASE}", "push 6", "store 2000", "halt"]
    b = ["push 7", "store 2000", "halt"]
    wa, wb = (asm.assemble(_write(tmp_path, n, x), spec.VPM_WORDS)["imem"] for n, x in (("a", a), ("b", b)))
    lines = [f".data {spec.VPM_BASE} 100", "halt", ".cram 100 " + " ".join(map(str, wa)), ".cram 200 " + " ".join(map(str, wb))]
    m = cabinet.VirtualMachine(_cart(tmp_path, lines)); d = m.vm.dmem
    m.frame(0)
    assert d[2000] == 6 and d[spec.VPM_BASE] == 200
    m.frame(0)
    assert d[2000] == 7


def _write(tmp_path, name, lines):
    p = tmp_path / f"{name}.zol"
    p.write_text("\n".join(lines) + "\n")
    return p


def test_overlay_refused_under_it(tmp_path):
    # (IMEM is the program's cache: its frame 0 holds the program's page 0 -- an overlay of the word at 5000 over it is
    #  refused, and its GO still clears)
    a = ["push 5000", f"store {spec.OVL_SRC}", "push 0", f"store {spec.OVL_DST}", "push 1", f"store {spec.OVL_LEN}",
         "push 1", f"store {spec.OVL_GO}", "halt"]
    wa = asm.assemble(_write(tmp_path, "a", a), spec.VPM_WORDS)["imem"]
    m = cabinet.VirtualMachine(_cart(tmp_path, [f".data {spec.VPM_BASE} 100", "halt", ".cram 100 " + " ".join(map(str, wa)),
                                                ".cram 5000 123456"]))
    m.frame(0)
    assert m.vm.imem[0] == wa[0] and m.vm.dmem[spec.OVL_GO] == 0


def test_imem_is_what_the_cache_left(tmp_path):
    # (a frame on the cart's program, then IMEM's again: IMEM's frame 0 holds the program's page 0, its frame 1 page 1)
    a = ["jmp far"] + ["halt"] * 1100 + ["far:", "push 0", f"store {spec.VPM_BASE}", "halt"]
    wa = asm.assemble(_write(tmp_path, "a", a), spec.VPM_WORDS)["imem"]
    m = cabinet.VirtualMachine(_cart(tmp_path, [f".data {spec.VPM_BASE} 100", "push 9", "store 2000", "halt",
                                                ".cram 100 " + " ".join(map(str, wa))]))
    m.frame(0)
    assert m.vm.imem[0] == wa[0] and m.vm.imem[1024 + 77] == wa[1024 + 77]
    m.frame(0)                           # (IMEM's own program -- gone: the cache's page 0 is there, jmp far, and far
    assert m.vm.dmem[2000] == 0          #  is in IMEM's frame 1: page 1's words)


def test_pc_past_the_megaword_traps(tmp_path):
    a = [f"jmp {spec.VPM_WORDS - 1}"]
    wa = asm.assemble(_write(tmp_path, "a", a), spec.VPM_WORDS)["imem"]
    lines = [f".data {spec.VPM_BASE} 100", "halt", ".cram 100 " + " ".join(map(str, wa)),
             f".cram {100 + spec.VPM_WORDS - 1} {(0x01 << 24) | 1}"]      # (the last word: a push -- then pc runs off)
    m = cabinet.VirtualMachine(_cart(tmp_path, lines))
    try:
        m.frame(0)
    except Exception:
        pass
    assert m.vm.trapped


def test_zero_is_imem(tmp_path):
    m = cabinet.VirtualMachine(_cart(tmp_path, ["push 9", "store 2000", "halt"]))
    m.frame(0)
    assert m.vm.dmem[2000] == 9
