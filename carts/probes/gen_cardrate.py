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

THE RESULTS (sdprobe.bin, 64 words; version 2):
  0 'CRAT'  1 version  2 reads done  3 words wrong (of 32 sampled a read)  4 latency least  5 most  6 sum
  7 frames since the first read  8 the cart's own wait, most (frames)  9 the file's words  10..25 the histogram
  26 the offset of the first wrong block + 1 (0 none)  27..30 zero  31 the sum of 0..30
  32..47, by the wait asked for (index 1..4, four words each from 32 + 4 * (wait - 1)):
        reads at that wait, BLOCKS with any sampled word wrong, the measured latency's most, its sum
  48..62 zero  63 the sum of 32..62

VERSION 2 (build 109: SD_GO carries the wait). The probe asks for WAITS OF 4, 3, 2 AND 1 FRAMES in turn, 64 reads
each, round and round -- so one sitting says how often the card misses each. A block that had not arrived when its
wait ran out is whatever the staging buffer held: its sampled words are wrong, and it is counted against its wait.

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
MAGIC, VERSION = 0x43524154, 2
WAITS, TURN = (4, 3, 2, 1), 64                               # the waits asked for, and reads at each before the next
REC = 64
BLOCK = spec.SD_MAX
SAMPLES, STEP = 32, 33                                       # words 0, 33, .. 1023 of a block
FIRST = 120                                                  # (not in the card's first second: spec, THE CARD)


def pattern(i: int) -> int:
    return (i * K + C) & 0xFFFFFFFF


def build(out: Path) -> Path:
    cart = Cart("cardrate")
    p = cart.program()
    buf = cart.var("block", BLOCK)
    rec = cart.var("record", REC)
    byw = cart.var("by_wait", 16)                            # (wait - 1) * 4: reads, bad blocks, latency most, sum
    wtab = cart.data(Table(list(WAITS)), "waits")
    wi, wn, wq, lat = cart.var("wait_i"), cart.var("wait_n"), cart.var("wait_rec"), cart.var("lat")
    done, bad, lmin, lmax, lsum, own, off, pend, tiss, t0, saved, first_bad = (cart.var(n) for n in (
        "done", "bad", "lat_min", "lat_max", "lat_sum", "own_max", "off", "pend", "issued_at", "t0", "saved", "first_bad"))
    hist = cart.var("hist", 16)
    i_, t_, s_ = cart.var("i"), cart.var("t"), cart.var("s")
    cart.data(Table([255]), "lat_min_boot")                  # (lat_min starts high: set below, at the first frame)
    # the modelled card: the file's first words (the law's slot holds SD_SIM_SLOT_WORDS), and an empty result
    cart.sd(STREAM_SLOT, Table([pattern(i) for i in range(min(FILE_WORDS, spec.SD_SIM_SLOT_WORDS))]), "stream")
    cart.sd(RESULT_SLOT, Table([0] * REC), "result")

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
    p.load(spec.CARD_DIAG + 3).push(255).emit("and").emit("dup").store(lat).store(t_)
    # by the wait this read asked for
    p.push(int(wtab)).load(wi).emit("add", "loadi").push(1).emit("sub", "shl 2").push(int(byw)).emit("add").store(wq)
    p.load(wq).emit("loadi").push(1).emit("add").load(wq).emit("storei")
    p.load(wq).push(2).emit("add", "loadi").load(lat).emit("lt", "jz wl1")
    p.load(lat).load(wq).push(2).emit("add", "storei")
    p.mark("wl1")
    p.load(wq).push(3).emit("add", "loadi").load(lat).emit("add").load(wq).push(3).emit("add", "storei")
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
    p.load(wq).push(1).emit("add", "loadi").push(1).emit("add").load(wq).push(1).emit("add", "storei")   # this wait missed
    p.load(first_bad).emit("jz vset", "jmp vnf")
    p.mark("vset")
    p.load(off).push(1).emit("add").store(first_bad)
    p.mark("vnf")
    p.load(off).push(BLOCK).emit("add").store(off)
    p.load(off).push32(FILE_WORDS - BLOCK + 1).emit("lt", "jz wrap", "jmp nowrap2")
    p.mark("wrap")
    p.set(off, 0)
    p.mark("nowrap2")
    p.addi(wn, 1).load(wn).push(TURN).emit("lt", "jz turn", "jmp notread")       # the next wait's turn
    p.mark("turn")
    p.set(wn, 0).addi(wi, 1).load(wi).push(len(WAITS)).emit("lt", "jz turn0", "jmp notread")
    p.mark("turn0")
    p.set(wi, 0)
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
    for k in range(16):
        p.load(int(byw) + k).store(int(rec) + 32 + k)
    p.push(0)
    for k in range(32, 63):
        p.load(int(rec) + k).emit("add")
    p.store(int(rec) + 63)
    p.set(spec.SD_SLOT, RESULT_SLOT).set(spec.SD_OFF, 0).set(spec.SD_DST, int(rec)).set(spec.SD_LEN, REC)
    p.set(spec.SD_GO, spec.SD_SAVE).set(pend, 2).emit("jmp draw")
    # ---- the next block, at once ----------------------------------------------------------------------------------
    p.mark("ask")
    p.set(spec.SD_SLOT, STREAM_SLOT).load(off).store(spec.SD_OFF).set(spec.SD_DST, int(buf)).set(spec.SD_LEN, BLOCK)
    p.push(int(wtab)).load(wi).emit("add", "loadi").emit(f"shl {spec.SD_WAIT_SHIFT}").push(spec.SD_READ).emit("or").store(spec.SD_GO)
    p.set(pend, 1).load(F).store(tiss)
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
    raw = Path(path).read_bytes()
    w = struct.unpack("<32I", raw[:128])
    if w[0] != MAGIC:
        return {"written": False}
    n, frames = w[2], w[7]
    by = {}
    if w[1] >= 2 and len(raw) >= 256:
        x = struct.unpack("<32I", raw[128:256])
        by = {"by_wait_sum_ok": x[31] == sum(x[:31]) & 0xFFFFFFFF,
              "by_wait": {wait: {"reads": x[4 * (wait - 1)], "blocks_wrong": x[4 * (wait - 1) + 1],
                                 "latency_most": x[4 * (wait - 1) + 2],
                                 "latency_mean": round(x[4 * (wait - 1) + 3] / max(x[4 * (wait - 1)], 1), 3)}
                          for wait in (4, 3, 2, 1)}}
    return {**by, "written": True, "sum_ok": w[31] == sum(w[:31]) & 0xFFFFFFFF, "version": w[1], "reads": n,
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
