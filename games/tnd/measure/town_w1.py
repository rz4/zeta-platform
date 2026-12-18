"""W1's proof (games/tnd/docs/TND-WORLD-STREAM.md): the LIT town's cart (A) and the FAR-MEMORY town's (B) on one tape.
Every frame of the fight: is the same number of town pieces listed; does B's store (list order) turn away anything
that is NOT the town; which town pieces does it turn away. Every EVERY'th frame, and every frame a piece is turned
away, painted by both: how many pixels differ, apart by whether the light is at rest.
python3 town_w1.py A_FILM.zol A_GAME.zol B_FILM.zol B_GAME.zol TAPE.ztp EVERY [A_MUSIC.bin B_MUSIC.bin]"""
import sys, re; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, tape as ztape
real = gpu.render; blank = np.zeros((spec.H, spec.W, 3), np.uint8)
AF, AG, BF, BG, TP, EVERY = *sys.argv[1:6], int(sys.argv[6])
def syms(z): return {m.group(1): (int(m.group(3)), int(m.group(2))) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", open(z).read(), re.M)}
sa, sb = syms(AG), syms(BG)
def mk(z, mus):
    c = cabinet.load_cart(z)
    if mus: c["sd"][7] = [int(w) for w in np.fromfile(mus, dtype="<u4")]
    return cabinet.VirtualMachine(c)
a, b = mk(AF, sys.argv[7] if len(sys.argv) > 7 else None), mk(BF, sys.argv[8] if len(sys.argv) > 8 else None)
pa_ = {v[0] for n, v in sa.items() if re.fullmatch(r"piece_\d+", n) and v[1] > 8}
pb_ = {v[0] for n, v in sb.items() if re.fullmatch(r"piece_\d+", n) and v[1] == 5}
pl_ = {v[0] for n, v in sb.items() if re.fullmatch(r"piece_\d+_plain", n)}
assert pa_ and pb_, (len(pa_), len(pb_))
s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
def listed(d, ps):
    ol, n = spec.object_list(d)
    return [(o, s32(d[ol + 1 + o * 6]), d[ol + 6 + o * 6]) for o in range(n)], ps
def paint(m): return real(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)
gpu.render = lambda *x, **k: blank
fr = cnt_bad = other_lost = plain = 0; plain_frames = 0; lost_frames = []; lost = 0; vmax = 0
P = {"rest": [], "light": [], "plain, at rest": [], "plain, light away": []}
for f, p in enumerate(ztape.read4(TP)):
    a.frame(*ztape.four(p)); b.frame(*ztape.four(p))
    da, db = a.vm.dmem, b.vm.dmem
    if f < 300 or da[sa["film_state"][0]] or da[sa["mode"][0]] != 1: continue
    fr += 1
    la, _ = listed(da, pa_); lb, _ = listed(db, pb_)
    ta = sum(mb in pa_ for _, mb, _ in la); tb = 0
    v = fc = 0; gone = 0; pl = False
    for _, mb, fl in lb:
        if mb in pl_ and not fl & spec.OBJ_CART: tb += 1; plain += 1; pl = True
        if not fl & spec.OBJ_CART or not 0 <= mb < spec.DMEM_WORDS: continue
        nv, nf = db[mb] & 0xFFFF, db[mb] >> 16
        ok = v + nv <= spec.CM_VMAX and fc + nf <= spec.CM_FMAX
        if ok: v += nv; fc += nf
        if mb in pb_:
            tb += 1; gone += not ok
        else: other_lost += not ok
    vmax = max(vmax, v)
    cnt_bad += ta != tb or len(la) != len(lb)
    if gone: lost += gone; lost_frames.append(f)
    plain_frames += pl
    if gone or pl or f % EVERY == 0:
        k = int((paint(a) != paint(b)).any(2).sum())
        rest = (da[spec.LIGHT_AMB], da[spec.LIGHT_DIF]) == (13, 20)
        P[("plain, at rest" if rest else "plain, light away") if gone or pl else "rest" if rest else "light"].append((k, f))
print(f"{fr:,} frames of the fight; frames where the town's count or the list's length differs: {cnt_bad}")
print(f"B's store: most vertices admitted {vmax} of {spec.CM_VMAX}; anything not the town turned away: {other_lost}; town pieces turned away: {lost} in {len(lost_frames)} frames; drawn PLAIN: {plain} in {plain_frames} frames")
for k, v in P.items():
    if not v: print(f"  {k}: none painted"); continue
    px = np.array([x[0] for x in v])
    print(f"  {k}: {len(v)} frames painted by both; identical {int((px == 0).sum())}; pixels that differ: median {int(np.median(px))}, most {px.max()} of {spec.W * spec.H} (frame {max(v)[1]})")
