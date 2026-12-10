import sys
sys.path.insert(0, 'games/tnd/measure')
import k4_lab as K
cart = sys.argv[1]; L, X = K.L, K.X
K.SCEN["gore"] = dict(K.SCEN["reel"]); K.SCEN["gore"]["bodies"] = [(2, 0.0, -0.4, 1)]
lab = K.Lab(cart); lab.load(lab.start("gore")); g = lab.g; S = g.syms
s = lambda v: K.s32(v) / 65536
t0 = None
for f in range(220):
    d = g.m.vm.dmem; d[S["s_rank"]] = 6; d[S["p_hp"]] = 140
    g.step(L | X if f < 3 else L); d = g.m.vm.dmem
    live = [i for i in range(8) if d[S["chunks"] + i * 8 + 7] in (1, 2)]
    if live and t0 is None: t0 = f
    if t0 is not None and (f - t0) in (0, 10, 25, 40, 60, 150):
        print("+", f - t0, [(i, d[S["chunks"] + i * 8 + 7], round(s(d[S["chunks"] + i * 8 + 1]), 2), d[S["chunks"] + i * 8 + 6] >> 24, d[S["chunks"] + i * 8 + 6] & 1023) for i in live])
