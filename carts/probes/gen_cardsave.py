#!/usr/bin/env python3
"""CARD SAVE -- can a cart keep TENS OF KILOBYTES on the card, at offsets, and have them back?

The best run's film (games/tnd/docs/TND-PORT.md) is 53 KB that must outlive the power. Until now a cart has saved 8 words (the
palace's record) and 64 (the rate probe's results); nothing has written past a file's first block. This probe writes
BLOCKS blocks of 1,024 words into slot 6 (sdprobe.bin, sized for it beforehand: the Pocket does not grow a file), each
word of the file its own (i * K + C), then reads every block back and counts the words that are not what was written.

The glass: grey while it works, GREEN when every word came back, RED when one did not; a bar of blocks written, a bar
of blocks read. The proof is the FILE: after the core is left, sdprobe.bin itself is read on the desk
(`python3 carts/probes/gen_cardsave.py --read FILE`) -- what is in it, block by block, is what the card kept.

    python3 carts/probes/gen_cardsave.py            the cart, and a blank file of the right size beside it
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))

from zeta import spec                                        # noqa: E402
from zeta.forge import Cart, Table                           # noqa: E402

K, C = 0x9E3779B1, 0x7F4A7C15
SLOT, BLOCKS, BLOCK = 6, 16, spec.SD_MAX
FIRST = 120                                                  # (not in the card's first second: spec, THE CARD)


def pattern(i: int) -> int:
    return (i * K + C) & 0xFFFFFFFF


def build(out: Path) -> Path:
    cart = Cart("cardsave")
    p = cart.program()
    buf = cart.var("block", BLOCK)
    ph, blk, pend, bad, badmap, wrote, readn, i_, base = (cart.var(n) for n in (
        "phase", "blk", "pend", "bad", "bad_blocks", "wrote", "read", "i", "base"))
    cart.sd(SLOT, Table([0] * min(BLOCKS * BLOCK, spec.SD_SIM_SLOT_WORDS)), "file")

    def word(h):                                             # ( -- the file's word base + i )
        h.load(base).load(i_).emit("add").push32(K).emit("mul").push32(C).emit("add")
    p.push(FIRST - 1).load(spec.REG_FRAME).emit("lt", "jz draw")
    p.load(spec.SD_GO).emit("jz idle", "jmp draw")           # one in flight: wait
    p.mark("idle")
    p.load(ph).emit("jz writing")
    p.load(ph).push(1).emit("eq", "jz draw")
    # ---- reading back: the block that landed is checked, the next asked for
    p.push(-1).load(pend).emit("lt", "jz ask")               # (-1 < pend: one has landed)
    p.load(pend).push(BLOCK).emit("mul").store(base).set(i_, 0)
    p.mark("chk")
    p.push(int(buf)).load(i_).emit("add", "loadi")
    word(p)
    p.emit("eq", "jz wrong", "jmp okw")
    p.mark("wrong")
    p.addi(bad, 1).addi(badmap, 1)
    p.mark("okw")
    p.addi(i_, 1).load(i_).push(BLOCK).emit("lt", "jz chkd", "jmp chk")
    p.mark("chkd")
    p.addi(readn, 1).push(-1).store(pend)
    p.mark("ask")
    p.load(blk).push(BLOCKS).emit("lt", "jz alldone")
    p.set(spec.SD_SLOT, SLOT).load(blk).push(BLOCK).emit("mul").store(spec.SD_OFF)
    p.set(spec.SD_DST, int(buf)).set(spec.SD_LEN, BLOCK).set(spec.SD_GO, spec.SD_READ)
    p.load(blk).store(pend).addi(blk, 1).emit("jmp draw")
    p.mark("alldone")
    p.set(ph, 2).emit("jmp draw")
    # ---- writing: a block filled with the file's own words, and saved
    p.mark("writing")
    p.load(blk).push(BLOCKS).emit("lt", "jz wdone")
    p.load(blk).push(BLOCK).emit("mul").store(base).set(i_, 0)
    p.mark("fill")
    word(p)
    p.push(int(buf)).load(i_).emit("add", "storei")
    p.addi(i_, 1).load(i_).push(BLOCK).emit("lt", "jz filled", "jmp fill")
    p.mark("filled")
    p.set(spec.SD_SLOT, SLOT).load(base).store(spec.SD_OFF)
    p.set(spec.SD_DST, int(buf)).set(spec.SD_LEN, BLOCK).set(spec.SD_GO, spec.SD_SAVE)
    p.addi(blk, 1).addi(wrote, 1).emit("jmp draw")
    p.mark("wdone")
    p.set(ph, 1).set(blk, 0).push(-1).store(pend)
    # ---- the glass
    p.mark("draw")
    p.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x2A2A33, 16)
    p.load(ph).push(2).emit("eq", "jz bars")
    p.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x1E8C3A, 16)
    p.load(bad).emit("jz bars")
    p.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0xC02020, 16)
    p.mark("bars")
    for k, (y, rgb, cell) in enumerate(((60, 0xEEEEEE, wrote), (120, 0xE6C010, readn))):
        p.rect(1 + k, 32, y, 33, y + 30, rgb, 16)
        b = spec.CO_BASE + 1 + (1 + k) * spec.CO_STRIDE
        p.load(cell).push(16).emit("mul").push(33).emit("add", "shl 10").push(32).emit("or").store(b)
    p.set(spec.CO_BASE, 3)
    p.emit("halt")
    cart.write(out)
    return out


def read(path: Path) -> dict:
    """what a file the probe wrote holds: for each block, the words that are not the file's own"""
    import numpy as np
    w = np.fromfile(path, dtype="<u4")
    want = np.array([pattern(i) for i in range(BLOCKS * BLOCK)], dtype=np.uint64).astype(np.uint32)
    n = min(len(w), len(want))
    wrong = [int((w[b * BLOCK:(b + 1) * BLOCK] != want[b * BLOCK:(b + 1) * BLOCK]).sum()) if (b + 1) * BLOCK <= n else BLOCK
             for b in range(BLOCKS)]
    return {"words": int(len(w)), "wrong_by_block": wrong, "whole": sum(wrong) == 0 and len(w) >= BLOCKS * BLOCK,
            "all_zero": bool((w == 0).all())}


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--read":
        print(read(Path(sys.argv[2])))
    else:
        z = build(HERE / "cardsave.zol")
        (HERE / "sdprobe-blank.bin").write_bytes(bytes(4 * BLOCKS * BLOCK))
        print("wrote", z, "and a blank", 4 * BLOCKS * BLOCK, "byte file")
