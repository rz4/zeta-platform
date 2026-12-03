#!/usr/bin/env python3
"""gen_cardrate.py -- writes carts/probes/cardrate.zol: HOW FAST IS THE CARD, REALLY?

The player (2026-12-03): "we essentially [have] unlimited space of the SD card since its 500 gbs, could we use that
more effectively?" -- and of measuring it first: "yes this is very important".

The card is behind a legislated pipe (spec.SD_MAX words a request, landing spec.SD_LATENCY frames later, one in
flight): 1,024 words every 4 frames is 15,360 words a second ON PAPER. Whether the card keeps that -- back to back,
for minutes, at offsets megabytes into a big file -- has never been asked. If it does with room to spare the pipe can
be legislated wider; if it ever takes longer than the law's wait, streaming is not safe as legislated.

THE PROBE reads a big file of a known pattern, 1,024 words at a time, as fast as the law allows, forever:

  slot 5  stream.bin    word i is  i * K + C  (mod 2^32) -- any block can be checked without holding the file
  slot 6  cardrate.bin  the results, saved every 64 reads (so pulling the card loses a second, not the session)

and keeps, of every read: the card's own MEASURED latency (spec.CARD_DIAG word 3, [7:0] -- hardware only: the law
writes zero there), its least, most, sum and a histogram of sixteen; the frames this cart itself waited; and how many
of 32 sampled words were not the pattern's.

ON THE GLASS: the screen is green while every sampled word has been right, red from the first that was not; three
bars -- reads done (wrapping), the worst measured latency (a tick a frame), words wrong.

THE RESULTS (cardrate.bin, 32 words):
  0 'CRAT'  1 version  2 reads done  3 words wrong (of 32 sampled a read)  4 latency least  5 most  6 sum
  7 frames since the first read  8 the cart's own wait, most (frames)  9 the file's words  10..25 the histogram
  26 the offset of the first wrong block + 1 (0 none)  27..30 zero  31 the sum of 0..30

    python3 carts/probes/gen_cardrate.py            the cart, and the pattern file beside it
    CARDRATE_WORDS=4096 python3 ...                 (the modelled card holds 4,096 words a slot: for the law)
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))

from zeta import spec                                        # noqa: E402
from zeta.forge import Cart, Table                           # noqa: E402

K, C = 0x9E3779B1, 0x7F4A7C15
FILE_WORDS = int(os.environ.get("CARDRATE_WORDS", str(1 << 22)))     # 4,194,304 words: 16 MiB
STREAM_SLOT, RESULT_SLOT = 5, 6
MAGIC, VERSION = 0x43524154, 1
BLOCK = spec.SD_MAX
SAMPLES, STEP = 32, 33                                       # words 0, 33, .. 1023 of a block
FIRST = 120                                                  # (not in the card's first second: spec, THE CARD)


def pattern(i: int) -> int:
    return (i * K + C) & 0xFFFFFFFF


def build(out: Path) -> Path:
    cart = Cart("cardrate")
    p = cart.program()
    buf = cart.var("block", BLOCK)
    rec = cart.var("record", 32)
    done, bad, lmin, lmax, lsum, own, off, pend, tiss, t0, saved, first_bad = (cart.var(n) for n in (
        "done", "bad", "lat_min", "lat_max", "lat_sum", "own_max", "off", "pend", "issued_at", "t0", "saved", "first_bad"))
    hist = cart.var("hist", 16)
    i_, t_, s_ = cart.var("i"), cart.var("t"), cart.var("s")
    cart.data(Table([255]), "lat_min_boot")                  # (lat_min starts high: set below, at the first frame)
    # the modelled card: the file's first words (the law's slot holds SD_SIM_SLOT_WORDS), and an empty result
    cart.sd(STREAM_SLOT, Table([pattern(i) for i in range(min(FILE_WORDS, spec.SD_SIM_SLOT_WORDS))]), "stream")
    cart.sd(RESULT_SLOT, Table([0] * 32), "result")

    F = spec.REG_FRAME
    p.push(FIRST - 1).load(F).emit("lt", "jz draw")          # FIRST <= frame
    p.load(spec.SD_GO).emit("jz idle", "jmp draw")           # one in flight: wait
    p.mark("idle")
    p.load(pend).push(1).emit("eq", "jz notread")
    # ---- a read has landed ------------------------------------------------------------------------------------
    p.set(pend, 0).addi(done, 1)
    p.load(done).push(1).emit("eq", "jz l0")                 # (the first: the least starts from it)
    p.set(lmin, 255).load(tiss).store(t0)
    p.mark("l0")
    p.load(spec.CARD_DIAG + 3).push(255).emit("and").store(t_)
    p.load(t_).load(lmin).emit("lt", "jz l1")
    p.load(t_).store(lmin)
    p.mark("l1")
    p.load(lmax).load(t_).emit("lt", "jz l2")
    p.load(t_).store(lmax)
    p.mark("l2")
    p.load(lsum).load(t_).emit("add").store(lsum)
    p.load(t_).push(15).emit("lt", "jz l3", "jmp l4")        # the histogram: sixteen, the last "15 or more"
    p.mark("l3")
    p.set(t_, 15)
    p.mark("l4")
    p.push(int(hist)).load(t_).emit("add", "dup", "loadi").push(1).emit("add", "swap", "storei")
    p.load(F).load(tiss).emit("sub").store(t_)               # this cart's own wait
    p.load(own).load(t_).emit("lt", "jz l5")
    p.load(t_).store(own)
    p.mark("l5")
    # the block against the pattern, 32 words of it
    p.set(i_, 0).set(s_, 0)
    p.mark("v")
    p.load(off).load(i_).emit("add").push32(K).emit("mul").push32(C).emit("add")
    p.push(int(buf)).load(i_).emit("add", "loadi", "eq", "jz vbad", "jmp vok")
    p.mark("vbad")
    p.addi(bad, 1).set(s_, 1)
    p.mark("vok")
    p.load(i_).push(STEP).emit("add").store(i_)
    p.load(i_).push(BLOCK).emit("lt", "jz vend", "jmp v")
    p.mark("vend")
    p.load(s_).emit("jz vnf")
    p.load(first_bad).emit("jz vset", "jmp vnf")
    p.mark("vset")
    p.load(off).push(1).emit("add").store(first_bad)
    p.mark("vnf")
    p.load(off).push(BLOCK).emit("add").store(off)
    p.load(off).push32(FILE_WORDS - BLOCK + 1).emit("lt", "jz wrap", "jmp notread")
    p.mark("wrap")
    p.set(off, 0)
    p.mark("notread")
    p.set(pend, 0)
    # ---- every 64 reads: the results to the card ----------------------------------------------------------------
    p.load(done).push(63).emit("and", "jz maysave", "jmp ask")
    p.mark("maysave")
    p.load(done).load(saved).emit("eq", "jz save", "jmp ask")
    p.mark("save")
    p.load(done).store(saved)
    p.push32(MAGIC).store(int(rec)).set(int(rec) + 1, VERSION)
    for k, cell in ((2, done), (3, bad), (4, lmin), (5, lmax), (6, lsum), (8, own), (26, first_bad)):
        p.load(cell).store(int(rec) + k)
    p.load(F).load(t0).emit("sub").store(int(rec) + 7)
    p.push32(FILE_WORDS).store(int(rec) + 9)
    for k in range(16):
        p.load(int(hist) + k).store(int(rec) + 10 + k)
    p.push(0)
    for k in range(31):
        p.load(int(rec) + k).emit("add")
    p.store(int(rec) + 31)
    p.set(spec.SD_SLOT, RESULT_SLOT).set(spec.SD_OFF, 0).set(spec.SD_DST, int(rec)).set(spec.SD_LEN, 32)
    p.set(spec.SD_GO, spec.SD_SAVE).set(pend, 2).emit("jmp draw")
    # ---- the next block, at once ----------------------------------------------------------------------------------
    p.mark("ask")
    p.set(spec.SD_SLOT, STREAM_SLOT).load(off).store(spec.SD_OFF).set(spec.SD_DST, int(buf)).set(spec.SD_LEN, BLOCK)
    p.set(spec.SD_GO, spec.SD_READ).set(pend, 1).load(F).store(tiss)
    # ---- the glass ------------------------------------------------------------------------------------------------
    p.mark("draw")
    p.set(spec.CO_BASE, 4)
    p.load(bad).emit("jz green")
    p.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0xC42020, 16)
    p.emit("jmp bars")
    p.mark("green")
    p.load(done).emit("jz grey")
    p.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x20B040, 16)
    p.emit("jmp bars")
    p.mark("grey")
    p.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x2A2A33, 16)
    p.mark("bars")
    for k, (y, rgb, ops) in enumerate(((40, 0xEEEEEE, lambda: p.load(done).push(255).emit("and")),          # reads (wrapping)
                                       (100, 0xE6C010, lambda: p.load(lmax).push(16).emit("mul").push(255).emit("and")),   # worst latency
                                       (160, 0x101014, lambda: p.load(bad).push(255).emit("and")))):         # words wrong
        p.rect(1 + k, 32, y, 33, y + 30, rgb, 16)
        b = spec.CO_BASE + 1 + (1 + k) * spec.CO_STRIDE
        ops()
        p.push(33).emit("add", "shl 10").push(32).emit("or").store(b)
    p.emit("halt")
    cart.write(out)
    return out


def write_stream(path: Path, words: int = FILE_WORDS) -> Path:
    import numpy as np
    i = np.arange(words, dtype=np.uint64)
    ((i * K + C) & 0xFFFFFFFF).astype("<u4").tofile(path)
    return path


def read(path: Path) -> dict:
    """cardrate.bin as the probe saved it, in words a person can use"""
    import struct
    w = struct.unpack("<32I", Path(path).read_bytes()[:128])
    if w[0] != MAGIC:
        return {"written": False}
    n, frames = w[2], w[7]
    return {"written": True, "sum_ok": w[31] == sum(w[:31]) & 0xFFFFFFFF, "version": w[1], "reads": n,
            "words_wrong": w[3], "of_sampled": n * SAMPLES, "first_wrong_block_at": w[26] - 1 if w[26] else None,
            "latency_frames": {"least": w[4], "most": w[5], "mean": round(w[6] / max(n, 1), 3)},
            "histogram": {k: c for k, c in enumerate(w[10:26]) if c},
            "carts_own_wait_most": w[8], "frames": frames, "seconds": round(frames / 60, 1),
            "words_a_second": round(n * BLOCK * 60 / max(frames, 1)), "kB_a_second": round(n * BLOCK * 4 * 60 / max(frames, 1) / 1000, 1),
            "file_words": w[9], "megabytes_read": round(n * BLOCK * 4 / 2 ** 20, 1)}


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--read":
        import json
        print(json.dumps(read(Path(sys.argv[2])), indent=1))
        sys.exit(0)
    out = build(HERE / "cardrate.zol")
    print(f"wrote {out.name}; the file's words {FILE_WORDS:,} ({FILE_WORDS * 4 / 2 ** 20:.0f} MiB), slot {STREAM_SLOT}; results slot {RESULT_SLOT}")
