"""what an instruction costs on the silicon: two small loops in place of a cart's program (one on the stack alone,
one through DMEM), the frame's clocks against the same frame with the program halted; the law counts the
instructions.  python3 vmcost.py SCRATCH"""
import sys, json, multiprocessing; sys.path.insert(0, ".")
from zeta import gpu, spec, profile, cabinet, silicon
S = sys.argv[1]
silicon.build()
cart = cabinet.load_cart("carts/witness/cube.zol")
m = cabinet.VirtualMachine(cart)
for _ in range(3): m.frame(0)
m.vm.dmem[spec.OL_BASE] = 0; m.vm.dmem[spec.DL_BASE] = 0
O = lambda n, i=0: spec.OPS[n][0] << 24 | (i & 0xFFFFFF)
P = {"halted": [O("halt")],
     "a loop on the stack": [O("push", 10000), O("push", 1), O("sub"), O("dup"), O("jz", 6), O("jmp", 1), O("halt")],
     "a loop through DMEM": [O("push", 8000), O("store", 20), O("load", 20), O("push", 1), O("sub"), O("dup"), O("store", 20), O("jz", 10), O("jmp", 2), O("halt"), O("halt")],
     "multiplies": [O("push", 10000), O("dup"), O("dup"), O("mulq"), O("drop"), O("push", 1), O("sub"), O("dup"), O("jz", 10), O("jmp", 1), O("halt")]}
jobs = []; ran = {}
keep = list(m.vm.imem[:16])
for nm, prog in P.items():
    m.vm.imem[:16] = keep; m.vm.imem[:len(prog)] = prog
    st = m.pack(); snap = m.snapshot()
    m.frame(0); ran[nm] = spec.FUEL - m.vm.fuel_left; m.restore(snap)
    jobs.append((nm, st))
def run(j): return j[0], profile.cost(dict(cart), [0, 0], j[1], 0)[1]["clk"]
with multiprocessing.get_context("fork").Pool(4) as pool: res = dict(pool.map(run, jobs))
for nm in P:
    if nm != "halted": print(f"{nm:22s} {ran[nm]:6,} instructions, {res[nm] - res['halted']:7,} clocks = {(res[nm] - res['halted']) / (ran[nm] - ran['halted']):.2f} an instruction")
json.dump(dict(ran=ran, clk=res), open(S + "/cpu/vmcost.json", "w"))
