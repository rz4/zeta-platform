"""Which DMEM words a session ever READS (CPU loads and the GPU's walk), after a given frame."""
import sys, time, numpy as np
from zeta import cabinet, tape as ztape, gpu, spec
cart_p, tape_p, out_p, after = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
lim = int(sys.argv[5]) if len(sys.argv) > 5 else None
seen = np.zeros(spec.DMEM_WORDS, np.uint8)
on = [False]
class Track(list):
    def __getitem__(self, k):
        if on[0]:
            if isinstance(k, slice):
                a, b, _ = k.indices(len(self)); seen[a:b] = 1
            else:
                seen[k] = 1
        return list.__getitem__(self, k)
cart = cabinet.load_cart(cart_p)
pads = ztape.read4(tape_p)
if lim: pads = pads[:lim]
m = cabinet.VirtualMachine(cart)
m.vm.dmem = Track(m.vm.dmem)
t0 = time.time()
for f, p in enumerate(pads):
    on[0] = f >= after
    m.frame(*ztape.four(p))
    if f % 3000 == 2999:
        print(f"{f+1}/{len(pads)} {time.time()-t0:.0f}s", flush=True)
np.save(out_p, seen)
print("done", len(pads), "frames", f"{time.time()-t0:.0f}s", int(seen.sum()), "words read")
