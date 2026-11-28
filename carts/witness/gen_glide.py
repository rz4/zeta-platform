#!/usr/bin/env python3
"""gen_glide.py -- writes carts/witness/glide.zol: pitch moved INSIDE a frame.

EVENTS THAT CHANGE A VOICE'S STEP, on voices that read a page. Every
cart before this one automates the envelope and leaves the pitch for the
frame's own registers (pulse.zol says so: "only the envelope is
automated"). So nothing crossed the one thing a wave voice needs after
an event moves its step: the sample for the NEXT tick comes from another
word of its page, and has to have been fetched.

When each voice had its own table and its own read port that was true
without anyone arranging it. With sixteen tables in one memory, read in
turn, it is true only because an event starts a round -- and a silicon
that forgot to passed every cart in the tree.

Two voices on one bright page, thirty-two events a frame between them,
each a new step, and a burst of twenty-four more on a single sample. The steps walk with the frame counter, so no two
frames ask for the same words.

Run me after changing anything: python3 carts/witness/gen_glide.py
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import carts as _carts                         # noqa: E402
_carts.on_path()                 # sibling generators, wherever they live

from zeta import spec                                    # noqa: E402
from zeta.forge import Cart, Table                       # noqa: E402

VOICES = (5, 12)                 # two of the twelve that always read the page
BASE = (220.0, 147.0)
STEPS = 16                       # events a voice a frame
SPACING = 47                     # samples between them
LAG = 20                         # the second voice's events fall between
BURST, BURST_AT = 24, 400        # ...and two dozen more, all on one sample


def inc_for(hz):
    return int(round(hz * (1 << 24) / spec.SND_HZ)) & 0xFFFFFF


def page():
    out = []
    for i in range(spec.WAV_W):
        th = 2 * math.pi * i / spec.WAV_W
        v = (math.sin(th) + 0.5 * math.sin(3 * th) + 0.35 * math.sin(7 * th)
             + 0.25 * math.sin(13 * th))
        out.append(max(-127, min(127, int(round(v * 60)))))
    words = []
    for w in range(spec.WAV_WORDS):
        b = [out[4 * w + k] & 0xFF for k in range(4)]
        words.append(b[0] | (b[1] << 8) | (b[2] << 16) | (b[3] << 24))
    return words


def main():
    cart = Cart("glide")
    pg = cart.data(Table(page()), "page")
    evp = cart.var("evp")

    p = cart.program()
    p.set(spec.WAV_SRC, int(pg))
    p.set(evp, spec.AU_EV_BASE + 1)
    for v in VOICES:
        p.set(spec.AU_BASE + 2 * v + 1, 9)            # volume; the step is
                                                      # the events' to set
    assert (STEPS - 1) * SPACING + LAG < spec.SAMPLES_PER_FRAME
    for k in range(STEPS):
        if k * SPACING > BURST_AT and (k - 1) * SPACING + LAG < BURST_AT:
            # THE BURST: twenty-four events on ONE sample, a clock each to
            # fire, turn about between the two voices. A round that began
            # at the tick before has fetched both voices' words long before
            # the last of these lands; only a round begun by the EVENT
            # fetches the word the final step asks for.
            for j in range(BURST):
                v = VOICES[j & 1]
                p.push(BURST_AT | (v << spec.AU_EV_CH_SHIFT))
                p.load(evp).emit("storei")
                p.addi(evp, 1)
                p.load(spec.REG_FRAME).push(7 * j).emit("add")
                p.push(31).emit("and")
                p.push(inc_for(BASE[j & 1]) // 9).emit("mul")
                p.push(inc_for(BASE[j & 1])).emit("add")
                p.load(evp).emit("storei")
                p.addi(evp, 1)
        for n, v in enumerate(VOICES):                # in sample order
            off = k * SPACING + n * LAG
            # w0 = offset | channel << 10   (no CTRL bit: this sets the step)
            p.push(off | (v << spec.AU_EV_CH_SHIFT))
            p.load(evp).emit("storei")
            p.addi(evp, 1)
            # w1 = base + ((frame + 3k + 5n) & 15) * a semitone or so
            p.load(spec.REG_FRAME).push(3 * k + 5 * n).emit("add")
            p.push(15).emit("and")
            p.push(inc_for(BASE[n]) // 17).emit("mul")
            p.push(inc_for(BASE[n])).emit("add")
            p.load(evp).emit("storei")
            p.addi(evp, 1)
    p.set(spec.AU_EV_BASE, STEPS * len(VOICES) + BURST)
    p.emit("halt")

    cart.write(HERE / "glide.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
