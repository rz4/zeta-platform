"""THE BEST RUN'S FILM, its first question (games/tnd/docs/TND-PORT.md): can a FLOOR be taken at its start and played again
later in the same session, by the game's own code, and come out the same? On a tape (any pads will do): at each
floor's start take what the cart itself could take -- the state the title's film moves [LO, HI), the lens's words
(2..15) and the frame the minds see -- play on, then put it back LATER, tell the minds the frame through film_fofs,
feed the same pads, and compare every named cell of a body and of him, every frame, against a second machine that
simply played on.
python3 games/tnd/measure/floor_again.py FILM.zol GAME.zol MUSIC.bin TAPE.ztp LO HI [frames]"""
import sys; sys.path.insert(0, ".")
import numpy as np
from zeta import measure, spec, gpu
FILM, GAME, MUS, TP, LO, HI = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
K = int(sys.argv[7]) if len(sys.argv) > 7 else 900
n = measure.names(GAME); pads = measure.pads_of(TP)
blank = np.zeros((spec.H, spec.W, 3), np.uint8); gpu.render = lambda *a, **k: blank
mk = lambda: measure._machine(FILM, {7: [int(w) for w in np.fromfile(MUS, dtype="<u4")]})
a, b = mk(), mk()
da, db = a.vm.dmem, b.vm.dmem
s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
NAMES = ["px", "pz", "f_py", "p_hp", "s_pts", "s_combo", "f_mv", "f_sty", "yaw"] + [f"e{k}_{w}" for k in range(7) for w in ("hp", "stun")]
def look(d): return tuple(s32(d[n[k][0]]) for k in NAMES if k in n) + tuple(s32(d[n[f"e{k}_pos"][0] + o]) for k in range(7) for o in (0, 1, 5))
FOFS = n["film_fofs"][0]
f, floor, rows = 0, 0, []
while f + 2 * K + 10 < len(pads):
    a.frame(*pads[f]); b.frame(*pads[f]); f += 1
    c = lambda k: s32(da[n[k][0]])
    if f < 300 or c("film_state") or c("mode") != 1 or c("palace_light") or c("palace_floor") == floor:
        continue
    floor = c("palace_floor")
    snap, low, frame_next, fofs0 = list(da[LO:HI]), list(da[2:16]), a.vm.frame_no, da[FOFS]
    first = []
    for i in range(K):                                   # (B simply plays on; A too, and K frames more)
        a.frame(*pads[f + i]); b.frame(*pads[f + i]); first.append(look(db))
    for i in range(K, 2 * K):
        a.frame(*pads[f + i]); b.frame(*pads[f + i])
    keep = list(da)                                      # (A's own state, to go on from after the trial)
    hid = {k: getattr(a.vm, k) for k in ("frame_no",)}
    da[LO:HI] = snap; da[2:16] = low
    da[FOFS] = (fofs0 + a.vm.frame_no - frame_next) & 0xFFFFFFFF
    same, bad = 0, None
    for i in range(K):
        a.frame(*pads[f + i])
        if look(da) == first[i]: same += 1
        elif bad is None: bad = i
    rows.append((floor, f, same, bad))
    print(f"floor {floor} (tape frame {f:,}): played again {2 * K} frames later, {same} of {K} frames the same" + ("" if bad is None else f"; first otherwise at its frame {bad}"), flush=True)
    for i in range(len(da)): da[i] = keep[i]             # (A back where it was, one frame number on: B is brought level)
    a.vm.frame_no = b.vm.frame_no
    f += 2 * K
    for k in ("sd_wait", "sd_req", "sd_copied", "sd_staged", "sd_counted", "seal", "sd_go", "sd_snap", "sd_wait0", "sd_lat", "far_stores"):
        setattr(a.vm, k, getattr(b.vm, k))
    for i in range(len(da)): da[i] = db[i]
print(f"{len(rows)} floors tried; whole: {sum(r[3] is None for r in rows)}")
