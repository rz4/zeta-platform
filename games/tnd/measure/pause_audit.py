"""THE PAUSE AUDIT (docs/research/ZETA-N-INSPECTION.md; the player: "audit to make sure effects and controls don't bleed between
menus and modes of play"). A tape on a cart: for each pause, the named cells that CHANGE while it is paused (its third
frame to its last) -- what keeps running behind the menu. The card's files beside the tape (STEM.film.bin, ...).
    PYTHONPATH=. python3 games/tnd/measure/pause_audit.py CART.zol TAPESTEM [FRAMES]"""
import sys, numpy as np, collections
from zeta import measure, spec
zol, T = sys.argv[1:3]
N = measure.names(zol)
S = {n: a for n, (a, w) in N.items()}
cells = [(n, a, w) for n, (a, w) in N.items() if w <= 64]
w_ = lambda p: np.fromfile(p, "<u4").tolist()[:spec.SD_SIM_SLOT_WORDS]
m = measure._machine(zol, {7: w_(T + ".tnd-music.bin"), 6: w_(T + ".film.bin"), 4: w_(T + ".card4.bin")})
d = m.vm.dmem
snap = lambda: {n: tuple(d[a:a + w]) for n, a, w in cells}
tally, run, start = collections.Counter(), 0, None
pads = measure.pads_of(T + ".ztp")
lim = int(sys.argv[3]) if len(sys.argv) > 3 else len(pads)
with measure._Blind(senses=True):
    for f, p in enumerate(pads[:lim]):
        m.frame(*p)
        if d[S["paused"]]:
            run += 1
            if run == 3:
                start = snap()
        else:
            if run > 6 and start:
                end = prev
                ch = [n for n in start if start[n] != end[n]]
                tally.update(ch)
                if "glass_seen" in ch or "glass_view" in ch:
                    print("pause ending", f, "frames", run, "seen", start["glass_seen"], "->", end["glass_seen"], "view", start["glass_view"], "->", end["glass_view"], "ortho", d[spec.CAM_ORTHO], flush=True)
            run, start = 0, None
        prev = snap() if d[S["paused"]] and run >= 3 else None
print("cells that changed during pauses (count of pauses):")
for n, c in tally.most_common(80):
    print(f"  {c:3d}  {n}")
