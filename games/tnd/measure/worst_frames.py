"""THE WORST FRAMES, BY ROUTINE (docs/research/ZETA-N-INSPECTION.md). A tape on its cart on the law, frames FROM..TO: every frame
over OVER instructions profiled by the routines of the page's listing (the build's ZETA_MAINDUMP or ZETA_CITYDUMP: the
listing must be of THIS cart -- the same switches, the same generator). Replays from the tape's start unless STATE (a
pickled snapshot) is given; with --keep it is written there for next time. The card's files beside the tape.
    PYTHONPATH=. python3 games/tnd/measure/worst_frames.py CART.zol TAPESTEM LISTING FROM TO [--over N] [--state F [--keep]]"""
import sys, re, pickle, collections, numpy as np
from pathlib import Path
from zeta import measure, spec, cabinet, gpu

a = sys.argv[1:]
zol, T, lst, F0, F1 = a[0], a[1], a[2], int(a[3]), int(a[4])
OVER = int(a[a.index("--over") + 1]) if "--over" in a else 58000
STATE = Path(a[a.index("--state") + 1]) if "--state" in a else None
w = lambda p: np.fromfile(p, "<u4").tolist()[:spec.SD_SIM_SLOT_WORDS]
sd = {slot: w(T + ext) for slot, ext in ((7, ".tnd-music.bin"), (6, ".film.bin"), (4, ".card4.bin")) if Path(T + ext).is_file()}
pads = measure.pads_of(T + ".ztp")
labs, n = [], 0
for ln in (l.split(";")[0].strip() for l in open(lst)):
    if not ln or ln.startswith("."):
        continue
    if ln.endswith(":"):
        labs.append((n, ln[:-1]))
    else:
        n += 1
addr = np.array([x for x, _ in labs]); name = [y for _, y in labs]
fam = lambda s: (re.match(r"[a-zA-Z]+", s) or [s])[0]
m = measure._machine(zol, sd)
gpu.SENSE_ONLY = True
f = 0
if STATE and STATE.is_file() and "--keep" not in a:
    m.restore(pickle.loads(STATE.read_bytes())); f = F0
else:
    while f < F0:
        m.frame(*pads[f]); f += 1
    if STATE:
        while True:
            try:
                STATE.write_bytes(pickle.dumps(m.snapshot())); break
            except cabinet.StateBusy:
                m.frame(*pads[f]); f += 1
tot, nf, fuels = collections.Counter(), 0, []
for g in range(f, F1):
    hits = collections.Counter()

    class C(list):
        def __getitem__(s, i):
            hits[i] += 1
            return list.__getitem__(s, i)
    old = m.vm.imem; m.vm.imem = C(old); m.frame(*pads[g]); m.vm.imem = old
    fuel = spec.FUEL - m.vm.fuel_left
    fuels.append(fuel)
    if fuel > OVER:
        nf += 1
        for pc, c in hits.items():
            tot[fam(name[np.searchsorted(addr, pc, "right") - 1])] += c
print(f"frames over {OVER}: {nf} of {len(fuels)} | worst {max(fuels)} median {int(np.median(fuels))}")
for k, v in tot.most_common(30):
    print(f"  {v / max(nf, 1):8.0f}  {k}")
