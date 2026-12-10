"""does a menu's press bleed into the fight? human-length presses (12 frames) at each seam; watch his jump, move, shots"""
import sys, numpy as np
from zeta import cabinet, gpu, spec, measure
T = "build/tapes/20261210-154958"
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(sys.argv[1]); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)
S = {n: a for n, (a, w) in measure.names(sys.argv[1]).items()}
HN = int(sys.argv[2]) if len(sys.argv) > 2 else 12
m = cabinet.VirtualMachine(cart); gpu.SENSE_ONLY = True; d = m.vm.dmem
s32 = lambda v: v - (1 << 32) if v & (1 << 31) else v
A, B, X, Y, ST, D_, U_ = spec.PAD_A, spec.PAD_B, spec.PAD_X, spec.PAD_Y, spec.PAD_START, spec.PAD_DOWN, spec.PAD_UP
def hold(b, n=12, after=10):
    for _ in range(n): m.frame(b, 0, 0, 0)
    for _ in range(after): m.frame(0, 0, 0, 0)
def watch(b, n, label, frames=40):
    """hold b for n frames, then nothing; report what the fight did"""
    py0, mv, anim, shots0 = [], set(), set(), d[S["gun_shots"]] if "gun_shots" in S else 0
    slow, ah = [], []
    for f in range(frames):
        m.frame(b if f < n else 0, 0, 0, 0)
        if not d[S["film_state"]] and not d[S["paused"]]:
            py0.append(s32(d[S["f_py"]])); mv.add(d[S["f_mv"]]); anim.add(d[S["anim"]]); slow.append(d[S["slow_on"]]); ah.append(d[S["a_hold"]])
    print(f"{label}: in play {len(py0)} frames; highest {max(py0) / 65536 if py0 else 0:.2f}; moves {sorted(mv)}; anims {sorted(anim)}; "
          f"shots {(d[S['gun_shots']] if 'gun_shots' in S else 0) - shots0}; slowed frames {sum(1 for v in slow if v)}; most held {max(ah) if ah else 0}")
for _ in range(900): m.frame(0, 0, 0, 0)
hold(A)                                                  # THE FORGE
watch(A, HN, "ENTER by A (held)")
for _ in range(120): m.frame(0, 0, 0, 0)
hold(ST)                                                 # the pause
watch(A, HN, "RESUME by A (held)")
for _ in range(60): m.frame(0, 0, 0, 0)
hold(ST)
watch(ST, HN, "RESUME by Start (held)")
for _ in range(60): m.frame(0, 0, 0, 0)
if "knob_on" in S and "settings" in S:
    d[S["settings"]] |= 1 << 14                          # (the dev's TUNER on)
    hold(ST); hold(D_); hold(D_); hold(D_); hold(A)      # TUNE
    hold(B)                                              # back to the pause
    hold(U_); hold(U_); hold(U_)
    watch(A, HN, "RESUME after TUNE, B pressed in it, A held")
    for _ in range(60): m.frame(0, 0, 0, 0)
    hold(ST); hold(D_); hold(D_); hold(D_); hold(A)
    watch(B, HN, "B held in TUNE (back), then the pause")
# the Crucible's start, and RETRY, by A held
m2 = cabinet.VirtualMachine(cart); m = m2; d = m.vm.dmem
for _ in range(900): m.frame(0, 0, 0, 0)
hold(D_)                                                 # THE CRUCIBLE
hold(A)                                                  # its setup
watch(A, HN, "the Crucible begun by A (held)")
for _ in range(60): m.frame(0, 0, 0, 0)
hold(ST); hold(D_)
watch(A, HN, "RETRY by A (held)")
# the control: a FRESH A in play (the instrument must see it)
for _ in range(40): m.frame(0, 0, 0, 0)
watch(A, 30, "CONTROL: a fresh A in play, 30 held")
watch(X, 6, "CONTROL: a fresh X in play")
