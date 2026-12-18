"""THE STREET'S ENVELOPE (docs/research/ZETA-N-BODIES.md, experiment E1): how many bodies a street of the box city affords.

    PYTHONPATH=. python3 games/tnd/measure/street_envelope.py CART.zol OUT.json [--law] [CARDSTEM]

He is put in a straight street of the box city (CITYBOX), facing along it; a scene is some bodies STOOD before him at
a distance, the rest of the slots empty -- every frame, so nothing the game does moves them. The law settles SETTLE
frames; the simulated silicon (zeta/profile.py) costs the next SPAN from that state, by its stage counters. A scene's
price is its row less the row with nobody. --law: the reference machine only (faces, instructions), no silicon.
No card is needed (the title has no film then); CARDSTEM gives the card's files as the measures elsewhere do."""
import sys, json, math
from collections import deque
from pathlib import Path
import numpy as np
from zeta import cabinet, gpu, spec, measure, profile, budget

SETTLE, SPAN, ONE = 120, 16, 65536
zol, OUT = sys.argv[1], sys.argv[2]
LAW = "--law" in sys.argv
CARD = next((a for a in sys.argv[3:] if not a.startswith("--")), None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import citybox                                             # noqa: E402

words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(zol); cart.setdefault("sd", {})
if CARD:
    for slot, f in ((7, CARD + ".tnd-music.bin"), (6, CARD + ".film.bin"), (4, CARD + ".card4.bin")):
        if Path(f).is_file():
            cart["sd"][slot] = words(f)[:spec.SD_SIM_SLOT_WORDS]
S = {n: a for n, (a, w) in measure.names(zol).items()}
CT = citybox.generate(64, 666142)
AI = S["arena_block"] + 1
s32 = lambda v: v - (1 << 32) if v >= 1 << 31 else v
gpu.SENSE_ONLY = True
KIND = {0: "elite", 1: "common", 2: "pawn", 3: "pawn", 4: "pawn", 5: "pawn", 6: "double"}


def boot():
    """a cold boot to the box city's start: the loader out, the title, THE CITY chosen"""
    m = cabinet.VirtualMachine(cart); d = m.vm.dmem
    run = lambda n, pad=0: [m.frame(pad, 0, 0, 0) for _ in range(n)]
    n = 0
    while d[S["hud_runs"]] and n < 1500:
        m.frame(0, 0, 0, 0); n += 1
    run(120); run(10, spec.PAD_UP); run(20); run(10, spec.PAD_A); run(150)
    k = d[AI] - 8
    assert 0 <= k < len(CT.anchors) and d[S["film_cut"]] == 0, f"not in the city: block {k}, film_cut {d[S['film_cut']]}"
    return m


def where(m):
    d = m.vm.dmem
    k = d[AI] - 8
    x, z = s32(d[S["px"]]) / ONE, s32(d[S["pz"]]) / ONE
    nx, ny = math.floor((z + 128) / 16), math.floor((128 - x) / 16)
    return k, x, z, nx + CT.anchors[k][0] - 7, ny + CT.anchors[k][1] - 7


def glide(m, v):
    """moved, not walked, a street at a time, from where he stands to node v; bodies put down on the way"""
    d = m.vm.dmem
    k, x, z, nx, ny = where(m)
    s = nx + ny * CT.size
    prev, q = {s: None}, deque([s])
    while q:
        u = q.popleft()
        for w in CT.adj[u]:
            if w not in prev:
                prev[w] = u; q.append(w)
    path = [v]
    while prev[path[-1]] is not None:
        path.append(prev[path[-1]])
    for u in path[::-1][1:]:
        tx, ty = CT.xy(u)
        for _ in range(400):
            k, x, z, nx, ny = where(m); ax, ay = CT.anchors[k]
            gx, gz = 120 - (ty - ay + 7) * 16, (tx - ax + 7) * 16 - 120
            dx, dz = gx - x, gz - z; dist = math.hypot(dx, dz)
            if dist < 1.0:
                break
            st = min(1.5, dist) / dist
            d[S["px"]] = int((x + dx * st) * ONE) & 0xFFFFFFFF; d[S["pz"]] = int((z + dz * st) * ONE) & 0xFFFFFFFF
            for e in range(7):
                d[S[f"e{e}_st"]] = 0
            m.frame(0, 0, 0, 0)


def _none():
    raise SystemExit("no straight street")


def straight_street():
    """the node nearest the start (or, --centre, the city's middle) with four straight streets ahead of it, east or
    north, none a plaza's"""
    if "--centre" in sys.argv:
        mid = (CT.size // 2) + (CT.size // 2) * CT.size
        dist = {u: abs(u % CT.size - CT.size // 2) + abs(u // CT.size - CT.size // 2) for u in range(CT.size ** 2)}
        dist = {u: dd for u, dd in dist.items() if CT.plaza[u] < 0}
        return next(((v, yaw) for v in sorted(dist, key=dist.get) for step, yaw in ((1, 0), (CT.size, 512))
                     if all(0 <= v + i * step < CT.size ** 2 and CT.plaza[v + i * step] < 0 for i in range(5))
                     and all(v + (i + 1) * step in CT.adj[v + i * step] for i in range(4))
                     and (step != 1 or len({(v + i) // CT.size for i in range(5)}) == 1)), None) or _none()
    dist, q = {CT.start: 0}, deque([CT.start])
    while q:
        u = q.popleft()
        for w in CT.adj[u]:
            if w not in dist:
                dist[w] = dist[u] + 1; q.append(w)
    for v in sorted(dist, key=dist.get):
        for step, yaw in ((1, 0), (CT.size, 512)):           # (east: +z, yaw 0; north: -x, yaw 512)
            run_ = [v + i * step for i in range(5)]
            if all(0 <= r < CT.size ** 2 and CT.plaza[r] < 0 for r in run_) and \
               all(run_[i + 1] in CT.adj[run_[i]] for i in range(4)) and \
               (step != 1 or len({r // CT.size for r in run_}) == 1):
                return v, yaw
    raise SystemExit("no straight street")


m = boot()
v, yaw = straight_street()
glide(m, v)
d = m.vm.dmem
_, x0, z0, nx0, ny0 = where(m)
x0, z0 = round(x0 / 16 - 0.5) * 16 + 8, round(z0 / 16 - 0.5) * 16 + 8         # (the node's middle)
print(f"in the street at node {(nx0, ny0)}, facing {yaw}; block {d[AI] - 8}", flush=True)
fwd = (-math.sin(2 * math.pi * yaw / 1024), math.cos(2 * math.pi * yaw / 1024))
side = (fwd[1], -fwd[0])
ROWS = [("nobody", [], 0.0)]
for n_ in (1, 2, 4):
    for dist_ in (3.0, 6.0, 10.0):
        ROWS.append((f"{n_} pawn{'s' * (n_ > 1)} at {dist_:g}", [2, 3, 4, 5][:n_], dist_))
ROWS.append(("all seven at 6", list(range(7)), 6.0))
while True:                                                # (no card request in flight: a state can be kept)
    try:
        snap = m.snapshot(); break
    except cabinet.StateBusy:
        m.frame(0, 0, 0, 0)
if not LAW:
    from zeta import silicon
    silicon.build()
out = {}
for name, ks, dist_ in ROWS:
    m = cabinet.VirtualMachine(cart); m.restore(snap); d = m.vm.dmem
    fuel, faces = [], []

    def step():
        d[S["px"]], d[S["pz"]] = int(x0 * ONE) & 0xFFFFFFFF, int(z0 * ONE) & 0xFFFFFFFF
        d[S["yaw"]] = d[S["cam_yaw"]] = d[S["head"]] = yaw
        for e in range(7):
            if e not in ks:
                d[S[f"e{e}_st"]] = 0
        for j, k in enumerate(ks):
            lat = (j - (len(ks) - 1) / 2) * 1.4
            bx, bz = x0 + fwd[0] * dist_ + side[0] * lat, z0 + fwd[1] * dist_ + side[1] * lat
            for a in (S[f"e{k}_pos"], S[f"e{k}_old"], S["yard_marks"] + 2 * k):
                d[a], d[a + 1] = int(bx * ONE) & 0xFFFFFFFF, int(bz * ONE) & 0xFFFFFFFF
            d[S[f"e{k}_st"]] = 1
        m.frame(0, 0, 0, 0)
        fuel.append(spec.FUEL - m.vm.fuel_left); faces.append(gpu.LAST["cm_faces"])
    for _ in range(SETTLE):
        step()
    r = dict(kinds=[KIND[k] for k in ks], dist=dist_)
    f0 = len(fuel)
    if not LAW:
        while True:
            try:
                st = m.pack(); break
            except cabinet.StateBusy:
                step()
        sd = {s_: list(v_) for s_, v_ in m.vm.sd.items()}
        cost = profile.cost(dict(cart, sd=sd), [(0, 0, 0, 0)] * SPAN, st, 0)[1:]
        r.update(clk=float(np.mean([c["clk"] for c in cost])), worst=float(max(c["clk"] for c in cost)),
                 **{s_: float(np.mean([c.get(s_, 0) for c in cost])) for s_ in profile.STAGES})
        f0 = len(fuel)
    for _ in range(SPAN):
        step()
    r.update(fuel=float(np.mean(fuel[f0:])), faces=float(np.mean(faces[f0:])),
             standing=sum(d[S[f"e{k}_st"]] == 1 for k in range(7)))
    out[name] = r
    b = out["nobody"]
    line = f"{name:18s} faces {r['faces']:6.0f} (+{r['faces'] - b['faces']:5.0f}) instructions {r['fuel']:6.0f} (+{r['fuel'] - b['fuel']:5.0f})"
    if not LAW:
        line += (f" | clocks {r['clk']:8.0f} ({100 * r['clk'] / budget.FRAME_CLOCKS:5.1f}%, worst {100 * r['worst'] / budget.FRAME_CLOCKS:5.1f}%)"
                 f" +{r['clk'] - b['clk']:7.0f}: seq +{r['seq'] - b['seq']:6.0f} idle +{r['idle'] - b['idle']:6.0f} walk +{r['walk'] - b['walk']:6.0f}")
    print(line, flush=True)
json.dump(out, open(OUT, "w"), indent=1)
