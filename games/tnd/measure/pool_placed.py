"""THE POOL, METERED, PLACED: one body of a kind STOOD at a fixed distance straight before him, and nothing else changed

    PYTHONPATH=. python3 games/tnd/measure/pool_placed.py CART.zol OUT.json [SHEET.png]
pool_meter.py let them fight, and no two choices were the same scene. Here: a Crucible run, they STAND; each frame he
is put at his starting place facing -x (yaw 256) and the body and its mark at D before him. The law plays SETTLE
frames, the silicon costs the next SPAN from that state. A body's cost is its row less the row with nobody."""
import sys, json
import numpy as np
from zeta import cabinet, gpu, spec, measure, profile, budget, silicon
T = "build/tapes/20261210-165628"
SETTLE, SPAN, ONE = 200, 16, 65536
zol = sys.argv[1]
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(zol); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)[:spec.SD_SIM_SLOT_WORDS]
S = {n: a for n, (a, w) in measure.names(zol).items()}
gpu.SENSE_ONLY = True
KIND = {"pawn": (2, (1, 0, 0, 0)), "common": (1, (0, 1, 0, 0)), "elite": (0, (0, 0, 1, 0)), "Tyrant": (6, (0, 0, 0, 1))}
ROWS = [("nobody", "pawn", None)] + [(f"{n} at {d}", n, d) for n in KIND for d in (2.0, 4.0, 8.0)]
silicon.build()
out, ims = {}, []
for name, kind, dist in ROWS:
    k, sv_ = KIND[kind]
    m = cabinet.VirtualMachine(cart); d = m.vm.dmem; n = 0
    while d[S["hud_runs"]] and n < 900: m.frame(0, 0, 0, 0); n += 1
    for _ in range(1400 - n): m.frame(0, 0, 0, 0)
    for b, w in ((spec.PAD_DOWN, 12), (spec.PAD_A, 120)):
        for _ in range(4): m.frame(b, 0, 0, 0)
        for _ in range(w): m.frame(0, 0, 0, 0)
    sv = S["setup_values"]; d[sv + 1:sv + 5] = sv_; d[sv + 5] = 1                         # (5: they stand)
    for _ in range(20): m.frame(0, 0, 0, 0)
    for _ in range(4): m.frame(spec.PAD_A, 0, 0, 0)
    for _ in range(30): m.frame(0, 0, 0, 0)
    p0 = (d[S["px"]], d[S["pz"]]); fuel, faces = [], []
    def step():
        d[S["px"]], d[S["pz"]] = p0; d[S["yaw"]] = d[S["cam_yaw"]] = d[S["head"]] = 256
        for j in range(7):
            if dist is None or j != k: d[S[f"e{j}_st"]] = 0
        if dist is not None:
            x = (p0[0] - int(dist * ONE)) & 0xFFFFFFFF
            for a in (S[f"e{k}_pos"], S[f"e{k}_old"], S["yard_marks"] + 2 * k): d[a], d[a + 1] = x, p0[1]
        m.frame(0, 0, 0, 0); fuel.append(spec.FUEL - m.vm.fuel_left); faces.append(gpu.LAST["cm_faces"])
    for _ in range(SETTLE): step()
    while True:
        try: st = m.pack(); break
        except cabinet.StateBusy: step()
    sd = {s_: list(v) for s_, v in m.vm.sd.items()}
    cost = profile.cost(dict(cart, sd=sd), [(0, 0, 0, 0)] * SPAN, st, 0)[1:]
    f0 = len(fuel)
    for _ in range(SPAN): step()
    if len(sys.argv) > 3:
        gpu.SENSE_ONLY = False; step()
        ims.append(np.array(gpu.compose(np.array(gpu.render(d, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)), d)).astype(np.uint8))
        gpu.SENSE_ONLY = True
    r = dict(clk=float(np.mean([c["clk"] for c in cost])), **{s_: float(np.mean([c.get(s_, 0) for c in cost])) for s_ in profile.STAGES},
             fuel=float(np.mean(fuel[f0:])), faces=float(np.mean(faces[f0:])), far=d[S["yard_far"] + k] if dist is not None else 0,
             st=d[S[f"e{k}_st"]])
    out[name] = r; b = out["nobody"]
    print(f"{name:16s} clocks {r['clk']:8.0f} ({100 * r['clk'] / budget.FRAME_CLOCKS:5.1f}%) | over nobody: clocks {r['clk'] - b['clk']:7.0f} ({100 * (r['clk'] - b['clk']) / budget.FRAME_CLOCKS:4.1f} pts)"
          f" seq-blkd {(r['seq'] - r['blkd']) - (b['seq'] - b['blkd']):7.0f} walk {r['walk'] - b['walk']:7.0f} instr {r['fuel'] - b['fuel']:6.0f} faces {r['faces'] - b['faces']:5.0f} | far {r['far']} st {r['st']}", flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
if ims:
    from PIL import Image
    while len(ims) % 4: ims.append(np.zeros_like(ims[0]))
    Image.fromarray(np.concatenate([np.concatenate(ims[i:i + 4], 1) for i in range(0, len(ims), 4)], 0)).save(sys.argv[3])
