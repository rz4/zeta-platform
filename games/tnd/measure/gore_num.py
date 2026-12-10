import sys
sys.path.insert(0, 'games/tnd/measure')
import k4_lab as K
cart = sys.argv[1]; L, X = K.L, K.X
K.SCEN["gore"] = dict(K.SCEN["reel"]); K.SCEN["gore"]["bodies"] = [(2, 0.0, -0.4, 1)]
lab = K.Lab(cart); lab.load(lab.start("gore")); g = lab.g; S = g.syms
s = lambda v: K.s32(v) / 65536
for f in range(60):
    d = g.m.vm.dmem; d[S["s_rank"]] = 6; d[S["p_hp"]] = 140
    g.step(L | X if f < 3 else L); d = g.m.vm.dmem
    live = [i for i in range(8) if d[S["chunks"] + i * 8 + 7] in (1, 2)]
    if live:
        print("him", s(d[S["px"]]), s(d[S["pz"]]), "body", s(d[S["e2_pos"]]), s(d[S["e2_pos"] + 1]),
              "fd", s(d[S["chunk_dx"]]), s(d[S["chunk_dz"]]), "head", d[S["stain_head"]])
        for k in range(d[S["stain_head"]]):
            print("  stain", k, s(d[S["stains"] + 2 * k]), s(d[S["stains"] + 2 * k + 1]))
        for i in live:
            print("  piece", i, s(d[S["chunks"] + i * 8]), s(d[S["chunks"] + i * 8 + 2]), "v", s(d[S["chunks"] + i * 8 + 3]), s(d[S["chunks"] + i * 8 + 5]))
        break
