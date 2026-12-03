import sys, re, collections; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, deploy, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
CART, SYMS, TP = sys.argv[1:4]
_, pads = ztape.decode4(open(TP, "rb").read())
nm = {m.group(1): int(m.group(3)) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", open(SYMS).read(), re.M)}
cart = cabinet.load_cart(CART); m = cabinet.VirtualMachine(cart); d = m.vm.dmem
fight = frozen = 0; eps = []; cur = 0; peaks = []; pk = 0
for f, p in enumerate(pads):
    m.frame(*p)
    if f < 240 or d[nm["film_state"]] or d[nm["f_dead"]] or d[nm["mode"]] != 1:
        continue
    fight += 1
    st = spec.s32(d[nm["f_stop"]])
    if st > 0:
        frozen += 1; cur += 1; pk = max(pk, st)
    elif cur:
        eps.append(cur); peaks.append(pk); cur = pk = 0
eps = np.array(eps)
print(f"fight frames {fight:,}; frozen {frozen:,} ({100*frozen/fight:.1f}%); freezes {len(eps)}; per minute {len(eps)/(fight/3600):.0f}")
print("freeze length: median", np.median(eps), "p90", np.percentile(eps, 90), "max", eps.max())
print("frozen with a cap of 10:", int(np.minimum(eps,10).sum()), f"({100*np.minimum(eps,10).sum()/fight:.1f}%)"); print("length histogram", sorted(collections.Counter(np.minimum(eps, 20)).items()))
