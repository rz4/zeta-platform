"""the law only: with the sky's triangle KEPT (the cart as it is), which town pieces can go, and is it their distance that says so"""
import sys, math; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, deploy, tape as ztape
real_render = gpu.render
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
FR = [int(x) for x in sys.argv[1:]]
Z, TP = "build/tapes/20261126-024254.palace.zol", "build/tapes/20261126-024254.ztp"
_, pads = ztape.decode(open(TP, "rb").read())
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin")
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
OLB, ST = spec.OL_BASE, spec.OL_STRIDE
s32 = spec.s32
for f, p in enumerate(pads[:max(FR) + 1]):
    if f in FR:
        o = [list(d[OLB + 1 + i * ST: OLB + 1 + (i + 1) * ST]) for i in range(d[OLB])]
        ref = np.asarray(real_render(list(d), m._cram, m._tex)).copy()
        def pic(keep):
            dd = list(d); dd[OLB] = len(keep)
            for j, i in enumerate(keep): dd[OLB + 1 + j * ST: OLB + 1 + (j + 1) * ST] = o[i]
            return np.asarray(real_render(dd, m._cram, m._tex))
        keep = list(range(len(o))); gone = []
        for i in range(len(o)):
            x = o[i]
            if x[5] & spec.OBJ_CART or d[x[0] + 1] == 1: continue           # (bodies stay; the sky's triangle stays)
            t = [k for k in keep if k != i]
            if not (pic(t) != ref).any(): keep = t; gone.append(i)
        fog = gpu.fog_of(d); full = (fog[1] + (16 << fog[2])) * (1 << spec.ZSHIFT) / 65536.0
        cx, cz = s32(d[spec.CAM_X]) / 65536.0, s32(d[spec.CAM_Z]) / 65536.0
        print(f"== frame {f}: fog full at {full:.1f} units; town pieces that can go with the sky kept: {gone}")
        for i, x in enumerate(o):
            if x[5] & spec.OBJ_CART: continue
            nv, nf = d[x[0]], d[x[0] + 1]
            V = np.array([[s32(d[x[0] + 2 + 3 * k + j]) / 65536.0 for j in range(3)] for k in range(min(nv, 256))])
            r = float(np.hypot(V[:, 0], V[:, 2]).max()) if len(V) else 0
            dist = math.hypot(s32(x[1]) / 65536.0 - cx, s32(x[3]) / 65536.0 - cz)
            print(f"   obj {i:2d} nf {nf:3d} nv {nv:3d}  centre {dist:5.1f} from the lens, reach {r:5.1f}, nearest it can be {max(0, dist - r):5.1f}   {'CAN GO' if i in gone else ''}")
    m.frame(p)
