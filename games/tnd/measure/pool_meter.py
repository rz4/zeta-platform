"""THE POOL, METERED: what one body of each kind costs the machine, in a Crucible run: he walks to them and stands

    PYTHONPATH=. python3 games/tnd/measure/pool_meter.py CART.zol [OUT.json]
For each choice of bodies: the law plays the Crucible to FIGHT frames past the begin, and the silicon costs the next
SPAN frames from that state (zeta.profile.cost). Per frame: clocks and the meter's stages, the program's instructions
(FUEL spent), cart faces admitted. A body's cost is its choice's less the next smaller choice's."""
import sys, json, copy
import numpy as np
from zeta import cabinet, gpu, spec, measure, profile, budget, silicon
T = "build/tapes/20261210-165628"
WALK, FIGHT, SPAN = 150, 300, 24
zol = sys.argv[1]
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(zol); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)[:spec.SD_SIM_SLOT_WORDS]            # (the modelled card's bound: the sound past it is nothing)
S = {n: a for n, (a, w) in measure.names(zol).items()}
gpu.SENSE_ONLY = True
D, A = spec.PAD_DOWN, spec.PAD_A
#          name            pawns common elite tyrant
CHOICES = (("1 pawn", 1, 0, 0, 0), ("2 pawns", 2, 0, 0, 0), ("3 pawns", 3, 0, 0, 0), ("4 pawns", 4, 0, 0, 0),
           ("common", 0, 1, 0, 0), ("elite", 0, 0, 1, 0), ("Tyrant", 0, 0, 0, 1),
           ("common + 1 pawn", 1, 1, 0, 0), ("elite + common", 0, 1, 1, 0),
           ("all seven", 4, 1, 1, 1))
def page():
    """a machine at the Crucible's page"""
    m = cabinet.VirtualMachine(cart); d = m.vm.dmem; n = 0
    while d[S["hud_runs"]] and n < 900: m.frame(0, 0, 0, 0); n += 1
    for _ in range(1400 - n): m.frame(0, 0, 0, 0)
    for b, w in ((D, 12), (A, 120)):
        for _ in range(4): m.frame(b, 0, 0, 0)
        for _ in range(w): m.frame(0, 0, 0, 0)
    assert d[S["setup_open"]] == 1, d[S["setup_open"]]
    return m
silicon.build()
rows = {}
for name, pw, co, el, ty in CHOICES + (("nobody (the pawn put out)", 1, 0, 0, 0),):
    m = page(); d = m.vm.dmem; sv = S["setup_values"]
    d[sv + 1], d[sv + 2], d[sv + 3], d[sv + 4], d[sv + 5] = pw, co, el, ty, 0          # (5: they fight)
    for _ in range(20): m.frame(0, 0, 0, 0)
    for _ in range(4): m.frame(A, 0, 0, 0)
    out = name.startswith("nobody")
    fuel, faces, up = [], [], []
    def step(b=0):
        if out:
            for k in range(7): d[S[f"e{k}_st"]] = 0
        m.frame(b, 0, 0, 0); fuel.append(spec.FUEL - m.vm.fuel_left); faces.append(gpu.LAST["cm_faces"])
        up.append(sum(1 for k in range(7) if d[S[f"e{k}_st"]]))
    for _ in range(WALK): step(spec.PAD_UP)        # (nobody is awake until he comes within seven and a half)
    for _ in range(FIGHT): step()
    while True:
        try: st = m.pack(); break
        except cabinet.StateBusy: step()
    sd = {k: list(v) for k, v in m.vm.sd.items()}
    f0 = len(fuel)
    for _ in range(SPAN): step()
    cost = profile.cost(dict(cart, sd=sd), [(0, 0, 0, 0)] * SPAN, st, 0)[1:]            # (the first: the cold cache's)
    r = dict(clk=float(np.mean([c["clk"] for c in cost])), clk_max=max(c["clk"] for c in cost),
             **{k: float(np.mean([c.get(k, 0) for c in cost])) for k in profile.STAGES},
             fuel=float(np.mean(fuel[f0 + 1:])), fuel_max=max(fuel[f0 + 1:]), faces=float(np.mean(faces[f0 + 1:])),
             up=float(np.mean(up[f0 + 1:])), hp=d[S["p_hp"]],
             far=sum(d[S["yard_far"] + k] for k in range(7) if d[S[f"e{k}_st"]]) if "yard_far" in S else -1)
    rows[name] = r
    print(f"{name:28s} clocks {r['clk']:9.0f} ({100 * r['clk'] / budget.FRAME_CLOCKS:5.1f}%) max {r['clk_max']:7d} | seq {r['seq']:8.0f} walk {r['walk']:8.0f}"
          f" | instr {r['fuel']:6.0f} max {r['fuel_max']:5d} | faces {r['faces']:6.0f} | up {r['up']:.1f} far {r['far']} hp {r['hp']}", flush=True)
if len(sys.argv) > 2: json.dump(rows, open(sys.argv[2], "w"), indent=1)
