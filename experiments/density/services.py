"""what of "the program's share" of a palace frame is the PROGRAM: the frame from his session three ways on the
silicon's meter -- halted; a stub of a few instructions that asks for exactly what the real program asked for
that frame (the movers, the overlay, the card, the pages, the wave bank); and the real program.
python3 services.py SCRATCH F..   (wants SCRATCH/vc/state_F.bin from vcache.py states)"""
import sys, json, multiprocessing; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, profile, cabinet, silicon, deploy, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
S = sys.argv[1]; FR = [int(x) for x in sys.argv[2:]]
Z, TP = "build/tapes/20261126-024254.palace.zol", "build/tapes/20261126-024254.ztp"
_, pads = ztape.decode(open(TP, "rb").read())
silicon.build()
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin")
CELLS = [spec.SEG_BASE, spec.DMA_SRC, spec.DMA_DST, spec.DMA_LEN, spec.DMA_GO, spec.DMA2_SRC, spec.DMA2_DST, spec.DMA2_LEN, spec.DMA2_GO,
         spec.OVL_SRC, spec.OVL_DST, spec.OVL_LEN, spec.OVL_GO, spec.SD_SLOT, spec.SD_OFF, spec.SD_DST, spec.SD_LEN, spec.SD_GO,
         spec.TEX_SRC, spec.TEX_PAGE, spec.WAV_SRC]
O = lambda n, i=0: spec.OPS[n][0] << 24 | (i & 0xFFFFFF)
jobs = []; note = {}
for f in FR:
    blob = open(f"{S}/vc/state_{f}.bin", "rb").read()
    m = cabinet.VirtualMachine(cart); m.restore(cabinet.VirtualMachine.unpack(blob))
    k0 = cart["imem"][0]; m.vm.imem[0] = k0
    snap = m.snapshot(); real = m.pack()
    m.vm.frame(pads[f], 0); asked = {a: m.vm.dmem[a] & 0xFFFFFFFF for a in CELLS}; ran = spec.FUEL - m.vm.fuel_left
    m.restore(snap)
    stub = []
    for a, v in asked.items(): stub += [O("pushh", v >> 8), O("ori", v & 0xFF), O("store", a)]
    stub.append(O("halt"))
    m.vm.imem[:len(stub)] = stub; st_stub = m.pack()
    note[f] = dict(ran=ran, asked={k: v for k, v in asked.items() if v}, stub=len(stub))
    jobs += [(f, "halted", blob, 0), (f, "the stub (what it asked for)", st_stub, 0), (f, "the real program", real, pads[f])]
def run(j): return j[0], j[1], profile.cost(dict(cart), [j[3], j[3]], j[2], j[0])[1]["clk"]
with multiprocessing.get_context("fork").Pool(4) as pool: res = pool.map(run, jobs)
F = 864000
for f in FR:
    r = {nm: c for ff, nm, c in res if ff == f}; h = r["halted"]
    print(f"{f}: program ran {note[f]['ran']:,} instructions; asked {note[f]['asked']}")
    for nm, c in r.items(): print(f"    {nm:30s} {c:8,} clocks {100 * c / F:5.1f}%  ({100 * (c - h) / F:+5.1f})")
json.dump(dict(note={str(k): v for k, v in note.items()}, res=res), open(S + "/cpu/services.json", "w"))
