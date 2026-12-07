#!/usr/bin/env python3
# ZETA MASSACRE (games/tnd/docs/TND-ASCENSION.md XIII, Phase 02's acceptance: "stress-test the most destructive legal
# encounter"). A real moment of his -- the busiest frame of a tape, by what the GPU is given -- and then the most of
# the palace's violence the game allows laid over it: every ruptured piece flying or lying in view, every stain on the
# floor (when the cart has them), and the frames after it costed on the SILICON from that state (zeta/profile.py: the
# meter's own counters; a frame is 864,000 clocks). The same window without the laying-over is costed beside it.
#
# It does not play: his pads go on as he pressed them. Where the gore is laid it is laid as the game itself lays it
# (the pieces' own cells; a ring about him, in front of the lens), so what is costed is a state the game can reach.
#
#   python3 games/tnd/tools/tnd_massacre.py FILM_CART.zol GAME.zol TAPE.ztp [--frames 60] [--at F] [--scan N]
#     FILM_CART  the cart the tape was played on (the card's: the ZETA intro and the game behind it)
#     GAME       the game's own .zol, for its cells' names (the forge's comments)

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from zeta import cabinet, experience, gpu, profile, spec, tape as ztape  # noqa: E402

FRAME = 864_000
ONE = 1 << 16


def s32(v):
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v & 0x80000000 else v


def faces_given(d):
    """(objects, faces) the GPU is handed this frame -- DMEM meshes' faces as their headers say"""
    ol, n = spec.object_list(d)
    fc = 0
    for o in range(n):
        mb = s32(d[ol + 1 + o * spec.OL_STRIDE])
        flags = d[ol + 1 + o * spec.OL_STRIDE + 5]
        if 0 <= mb < spec.DMEM_WORDS - 2 and not flags & spec.OBJ_CART:
            fc += d[mb + 1]
    return n, fc


def lay(d, sym):
    """every piece and stain the game keeps, in a ring about him, ahead of the lens"""
    px, pz = s32(d[sym["px"][0]]), s32(d[sym["pz"][0]])
    yaw = d[spec.CAM_YAW] & 1023
    ahead = 2 * math.pi * yaw / 1024
    laid = {}
    if "chunks" in sym:
        a, n = sym["chunks"]
        k = n // 8
        for i in range(k):
            t = ahead + (i - k / 2) * 0.35
            r = 1.3 + 0.25 * (i % 3)
            q = a + 8 * i
            d[q + 0] = (px + int(r * math.sin(t) * ONE)) & 0xFFFFFFFF
            d[q + 1] = int((0.06 if i % 2 else 0.6) * ONE)
            d[q + 2] = (pz + int(r * math.cos(t) * ONE)) & 0xFFFFFFFF
            d[q + 3], d[q + 4], d[q + 5] = int(0.05 * ONE), int(0.08 * ONE), int(-0.04 * ONE) & 0xFFFFFFFF
            d[q + 6] = 137 * i
            d[q + 7] = 1 + (i % 2)               # half flying, half lying
        laid["pieces"] = k
    if "stains" in sym:
        a, n = sym["stains"]
        k = n // 2
        for i in range(k):
            t = ahead + (i - k / 2) * 0.3
            r = 0.9 + 0.3 * (i % 4)
            d[a + 2 * i] = (px + int(r * math.sin(t) * ONE)) & 0xFFFFFFFF
            d[a + 2 * i + 1] = (pz + int(r * math.cos(t) * ONE)) & 0xFFFFFFFF
        laid["stains"] = k
    return laid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film_cart"), ap.add_argument("game_zol"), ap.add_argument("tape")
    ap.add_argument("--frames", type=int, default=60)
    ap.add_argument("--at", type=int, default=None, help="the frame to lay it over (default: the busiest)")
    ap.add_argument("--scan", type=int, default=None, help="frames of the tape to look through")
    a = ap.parse_args()
    sym = experience.symbols(Path(a.game_zol).read_text())
    cart = cabinet.load_cart(a.film_cart)
    pads = ztape.read4(a.tape)
    blank = None
    keep = gpu.render
    import numpy as np
    blank = np.zeros((spec.H, spec.W, 3), np.uint8)
    at = a.at
    if at is None:                                  # the law, without pictures, to find the busiest frame
        gpu.render = lambda *x, **k: blank
        m = cabinet.VirtualMachine(cart)
        best = (-1, 0, 0)
        upto = min(len(pads) - a.frames - 1, a.scan or len(pads))
        for f in range(upto):
            m.frame(*ztape.four(pads[f]))
            if f > 300:
                n, fc = faces_given(m.vm.dmem)
                if fc > best[0]:
                    best = (fc, f, n)
        gpu.render = keep
        at = best[1] + 1
        print(f"the busiest frame of {upto:,}: {best[1]:,} ({best[2]} objects, {best[0]} DMEM faces)")
    gpu.render = lambda *x, **k: blank
    m = cabinet.VirtualMachine(cart)
    for f in range(at):
        m.frame(*ztape.four(pads[f]))
    gpu.render = keep
    win = pads[at:at + a.frames]
    while True:
        try:
            plain = m.pack()
            break
        except cabinet.StateBusy:                   # (a card request in flight: a frame later)
            m.frame(*ztape.four(pads[at])); at += 1; win = pads[at:at + a.frames]
    laid = lay(m.vm.dmem, sym)
    full = m.pack()
    print(f"from frame {at:,}, {len(win)} frames on the silicon; laid over: {laid}")
    out = {}
    for name, st in (("as he played it", plain), ("the massacre", full)):
        rows = profile.cost(cart, win, state=st, first=at)
        clk = [r["clk"] for r in rows]
        w = max(range(len(rows)), key=lambda i: clk[i])
        out[name] = rows
        stages = " ".join(f"{k} {rows[w].get(k, 0):,}" for k in profile.STAGES)
        print(f"  {name:16s} worst {clk[w]:,} clocks ({100 * clk[w] / FRAME:.1f}% of the frame) at {rows[w]['frame']:,}; "
              f"median {sorted(clk)[len(clk) // 2]:,}; over 100%: {sum(c > FRAME for c in clk)} | {stages}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
