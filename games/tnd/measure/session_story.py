"""A SESSION'S STORY: a tape on its cart, one pass on the law -- the page, the film, floors, courtyard fights, his
falls, spans he held a direction and did not move, pauses (and blank sector maps), how many stood in the streets,
the nodes and sectors he walked, the heaviest frames. The card's files beside the tape (STEM.film.bin, ...).
    PYTHONPATH=. python3 games/tnd/measure/session_story.py CART.zol TAPESTEM"""
import sys, math, collections, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import citybox
from zeta import measure, spec
zol, T = sys.argv[1:3]
S = {n: a for n, (a, w) in measure.names(zol).items()}
w = lambda p: np.fromfile(p, "<u4").tolist()[:spec.SD_SIM_SLOT_WORDS]
wf = lambda p: np.fromfile(p, "<u4").tolist()        # (the music's file whole: HUDCARD's part lies past the record)
m = measure._machine(zol, {7: wf(T + ".tnd-music.bin"), 6: w(T + ".film.bin"), 4: w(T + ".card4.bin")})
d = m.vm.dmem
s32 = lambda v: v - (1 << 32) if v >= 1 << 31 else v
CT = citybox.generate(64, 666142); sec, doors = citybox.sectors(CT)
AI = S["arena_block"] + 1
DIR = 15
pads = measure.pads_of(T + ".ztp")
ev = lambda f, s: print(f"{f:6d} {f/60/60:5.1f}m  {s}", flush=True)
prev = {}
still = 0; maxup = 0; falls = 0; worst = []; nodes = set(); secs = set(); pause_n = 0; blank = 0; court_t = 0; street_up = collections.Counter()
lastst = [0] * 7
with measure._Blind(senses=True):
    for f, p in enumerate(pads):
        x0, z0 = d[S["px"]], d[S["pz"]]
        m.frame(*p)
        fuel = spec.FUEL - m.vm.fuel_left
        worst.append((fuel, f))
        cur = dict(paused=d[S["paused"]], court=d[S["city_run"]], floor=d[S["palace_floor"]], hp=d[S["p_hp"]],
                   film=d[S["film_cut"]], page=d[S["city_page"]], dead=d[S["f_dead"]] if "f_dead" in S else 0)
        st = [d[S[f"e{k}_pos"] + 5] for k in range(7)]
        up = sum(1 for s in st if s == 1)
        for k in range(7):
            if lastst[k] and not st[k]: falls += 1 if not cur["paused"] else 0
        lastst = st
        if cur["paused"] and not prev.get("paused"):
            pause_n += 1
        if cur["paused"] and d[spec.CAM_ORTHO] == 2359296 and d[d[spec.OLX_PTR]] == 0:
            blank += 1
        if not cur["paused"] and not cur["film"] and cur["page"]:
            if cur["court"]: court_t += 1
            else: street_up[up] += 1
            maxup = max(maxup, up)
            try:
                k = d[AI] - 8; ax, ay = CT.anchors[k]
                x, z = s32(d[S["px"]]) / 65536, s32(d[S["pz"]]) / 65536
                u = (math.floor((z + 128) / 16) + ax - 7) + (math.floor((128 - x) / 16) + ay - 7) * 64
                if 0 <= u < 4096: nodes.add(u); secs.add(sec[u])
            except Exception: pass
        for c in ("court", "floor", "film", "page"):
            if c in prev and prev[c] != cur[c]:
                ev(f, f"{c} {prev[c]} -> {cur[c]}  hp {cur['hp']} standing {up}")
        if prev.get("hp") is not None and cur["hp"] == 0 and prev["hp"] > 0:
            ev(f, "HE FALLS (hp 0)")
        moved = (d[S["px"]], d[S["pz"]]) != (x0, z0)
        if (p[0] & DIR) and not cur["paused"] and not moved: still += 1
        else:
            if still >= 45: ev(f, f"held still {still} frames, pad {p[0]:#06x}")
            still = 0
        prev = cur
worst.sort(reverse=True)
print("SUMMARY")
print(" pauses", pause_n, "pause frames with a blank sector map", blank)
print(" street frames by how many stood:", dict(sorted(street_up.items())), "most at once", maxup, "falls", falls)
print(" courtyard-fight frames", court_t, "city nodes visited", len(nodes), "of 4096; sectors", len(secs), "of", len(set(sec)))
print(" worst frames (instructions, frame):", worst[:6])
