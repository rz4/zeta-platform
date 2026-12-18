#!/usr/bin/env python3
"""gen_vpm.py -- writes carts/witness/vpm.zol: THE PROGRAM IN THE CART (build 125, docs/research/ZETA-N-BODIES.md H10).

IMEM holds one instruction: halt. The program is two images in the cart's CRAM: A, of 200,000 words, and B, short.
VPM_BASE is A's at boot. A's frame calls routines laid at 1,000, past 32,768, past 65,536, at 131,000 and at 199,000
-- each a page or more from the next, so a machine that caches pages must fill and refill -- and one routine that
calls the next across them all (return addresses past 32,768, five deep). Each stores its mark; the frame checks
every mark, counts the frames that came out right; on the fourth asks the overlay mover to put B's first page over
IMEM's first (the program is the cart's: nothing must move -- a machine that moved it would run B's code in A's next
frames); and on the eighth stores B's base into VPM_BASE. B's frames paint: green if A's
eight frames were all right AND A's next frame was B's (the store took at the frame's start, not at once), red with
the failures in its low bits otherwise.

A machine without build 125 runs IMEM's halt: the glass is the clear, never green.

Run me after changing anything: python3 carts/witness/gen_vpm.py
"""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import spec, asm                               # noqa: E402

A_BASE, B_BASE = 4096, 4096 + 2 * 200_000 + 64            # (CRAM word offsets; a cart word is one CRAM word in the law)
OK, BAD, SEEN_B, NFR = 13000, 13001, 13002, 13003        # (DMEM: the count of good frames, bad ones, B seen, A's frames)
MARK = 13010                                             # (13010..13016: the routines' marks)
SITES = (1000, 40_000, 70_000, 131_000, 199_000)


def words(lines, limit):
    with tempfile.NamedTemporaryFile("w", suffix=".zol", delete=False) as f:
        f.write("\n".join(lines) + "\n")
    w = asm.assemble(f.name, limit)["imem"]
    Path(f.name).unlink()
    return w


def program_a():
    L = []
    # the frame: clear the marks, call every site, and the chain; check
    for k in range(len(SITES) + 1):
        L += ["push 0", f"store {MARK + k}"]
    for k, at in enumerate(SITES):
        L += [f"call site{k}"]
    L += ["call chain0"]
    L += ["push 0"]                                      # (the frame's failures)
    for k in range(len(SITES)):
        L += [f"load {MARK + k}", f"push {SITES[k]}", "eq", "push 1", "xor", "add"]
    L += [f"load {MARK + len(SITES)}", "push 31", "eq", "push 1", "xor", "add"]
    L += ["jz good", f"load {BAD}", "push 1", "add", f"store {BAD}", "jmp counted",
          "good:", f"load {OK}", "push 1", "add", f"store {OK}", "counted:"]
    L += [f"load {NFR}", "push 1", "add", f"store {NFR}",
          # (on the fourth: the overlay mover asked to write B's first page over IMEM's first -- the SRAM frame that
          #  holds A's first page. Refused while the program is the cart's: A's next frames are A's)
          f"load {NFR}", "push 4", "eq", "jz noovl",
          f"push {B_BASE}", f"store {spec.OVL_SRC}", "push 0", f"store {spec.OVL_DST}", f"push {spec.VPM_PAGE}",
          f"store {spec.OVL_LEN}", "push 1", f"store {spec.OVL_GO}",
          "noovl:",
          f"load {NFR}", "push 8", "lt", "jz switch", "halt",
          "switch:",
          f"push {B_BASE}", f"store {spec.VPM_BASE}",
          # and this frame goes on in A: a mark B's frame will check
          f"push 77", f"store {SEEN_B}", "halt"]
    # the chain: site to site, five deep, adding its bit
    chain = [(f"chain{k}", 1 << k, f"chain{k + 1}" if k < 4 else None) for k in range(5)]
    body = {at: [] for at in SITES}
    for k, at in enumerate(SITES):
        body[at] += [f"site{k}:", f"push {at}", f"store {MARK + k}", "ret"]
    for k, (name, bit, nxt) in enumerate(chain):
        at = SITES[k]
        body[at] += [f"{name}:", f"load {MARK + len(SITES)}", f"push {bit}", "or", f"store {MARK + len(SITES)}"]
        body[at] += ([f"call {nxt}"] if nxt else []) + ["ret"]
    out = list(L)
    for at in SITES:
        n = sum(1 for x in out if not x.endswith(":"))   # (an instruction a line, a label none)
        assert n <= at, (at, n)
        out += ["halt"] * (at - n)                      # (nothing runs into the gaps: every site is called)
        out += body[at]
    return out


def program_b():
    return [f"load {SEEN_B}", "push 77", "eq", "jz red",
            f"load {OK}", "push 8", "eq", "jz red", f"load {BAD}", "jz green",
            "red:", "push 16711680", f"load {BAD}", "push 65535", "and", "or", "push 1", "store 13030", "jmp paint",
            "green:", "push 49216",
            "paint:", "store 13031",
            f"push 2", f"store {spec.DL_BASE}"] + [
            x for t, tri in enumerate(((0, 0, spec.W - 1, 0, spec.W - 1, spec.H - 1), (0, 0, spec.W - 1, spec.H - 1, 0, spec.H - 1)))
            for x in (sum(([f"push {v}", f"store {spec.DL_BASE + 1 + t * spec.DL_STRIDE + j}"] for j, v in enumerate(tri)), []) +
                      ["load 13031", f"store {spec.DL_BASE + 1 + t * spec.DL_STRIDE + 6}"])] + ["halt"]


def main():
    a = words(program_a(), spec.VPM_WORDS)
    b = words(program_b(), spec.VPM_WORDS)
    assert A_BASE + len(a) <= B_BASE
    lines = [f".data {spec.VPM_BASE} {A_BASE}", "halt"]
    for base, w in ((A_BASE, a), (B_BASE, b)):
        for i in range(0, len(w), 64):
            lines.append(f".cram {base + i} " + " ".join(str(x) for x in w[i:i + 64]))
    (HERE / "vpm.zol").write_text(
        "; vpm.zol -- THE PROGRAM IN THE CART (build 125). Generated by gen_vpm.py: do not edit.\n" + "\n".join(lines) + "\n")
    print(f"vpm.zol: IMEM one halt; program A {len(a)} words at {A_BASE}, B {len(b)} at {B_BASE}")


if __name__ == "__main__":
    main()
