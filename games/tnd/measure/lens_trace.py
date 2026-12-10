"""lens_trace.py -- LENS stage L0 (games/tnd/docs/TND-LENS.md, section 8), scoped to the kinetic candidates.

Host side only. What the camera DID, frame by frame, around the kinetic moments of a played session.

    PYTHONPATH=$PWD python3 games/tnd/measure/lens_trace.py trace CART.zol TAPE.ztp OUT.npz --card4 C4.bin --film FILM.bin
            [--music tnd-music.bin] [--frames N] [--stop-at-break]
    PYTHONPATH=$PWD python3 games/tnd/measure/lens_trace.py report OUT.npz [--json OUT.json] [--all-frames]
    PYTHONPATH=$PWD python3 games/tnd/measure/lens_trace.py sheet CART.zol TAPE.ztp OUT.png --at F [F ...] --card4 .. --film ..
            [--before 3 --after 5 --step 1]

`trace` is signature.py's trace (the same proof by the tape's seals, the same file layout, so signature.Trace reads
it) with the lens's cells added. `report` reads ONLY the frames the seals prove unless --all-frames. `sheet` replays
with the senses only up to the frames asked for and paints those in full.

UNITS: angles are 1,024 to the turn (0.3516 degrees a unit); positions Q16.16 world units, given here in units;
every rate is per DISPLAYED frame (60 a second), whatever the world's clock is doing (stop, slowed time).

WHAT IS READ, and at what point of the frame: every cell is read after the frame ran, so the machine's CAM_X/Y/Z,
CAM_YAW, CAM_PITCH (spec: words 8, 9, 10, 11, 6) are the FINAL pose -- after the spring, the shake, THERE and the
execution lens -- the pose the frame was drawn with. Along the way the cart names:
    cam_yaw            the grammar's yaw (before the look-at stages re-aim it)
    seam_t0..2         the DESIRED offset from him (x, y, z) the spring was given this frame
    seam_o0..2/v0..2   the spring's offset and its velocity; seam_a0/1, seam_av0/1 the yaw and pitch (x 65,536) and theirs
    seam_k, seam_c     the spring's stiffness as used (0.09/0.6 free; 0.36/1.2 locked)
    there_in           THERE's share (the lens nearer); exec_lens the execution's share (of 32)
WHAT NO CELL KEEPS: the DESIRED yaw and pitch (the spring reads them out of the machine's registers and writes its
own over them), the reason a snap-in was taken, and whether a body is on the glass (that is the paint's answer; this
report derives a horizontal bearing from the final pose instead -- a body behind a wall or behind him still counts as
"in the lens"). The lag of the angle is therefore given as the spring's own velocity, not as desired - final.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import signature as sig                                                  # noqa: E402

ONE = 65536
DEG = 360 / 1024
CAMREG = (("CAM_X", 8), ("CAM_Y", 9), ("CAM_Z", 10), ("CAM_YAW", 11), ("CAM_PITCH", 6))
LENS = ("cam_yaw cam_pitch_base cam_sp cam_kind cam_who cam_hal cam_halt cam_ch cam_chh cam_pu cam_sh cam_cv cam_d3 cam_d "
        "seam_live seam_px seam_pz seam_o0 seam_o1 seam_o2 seam_v0 seam_v1 seam_v2 seam_a0 seam_a1 seam_av0 seam_av1 "
        "seam_t0 seam_t1 seam_t2 seam_k seam_c there_in exec_lens exec_x exec_z shooter_lens shooter_lens_w strafe "
        "strafe_draw f_shake f_evk f_evt f_evx f_evz f_flipu f_kdir f_tgt f_latch f_slow f_aim f_aimh f_brg f_pvy f_fy "
        "lock_brg aimed kin_sweep_pose kin_drive_a walk_v walk_acc land_x land_z land_y hud_shake f_hs f_ph f_plc f_foe "
        "run_land run_flipped f_tilt").split()


def trace(zol, tape, out, card4=None, film=None, music=sig.MUSIC, frames=None, stop_at_break=False, keep=None, every=6000):
    """keep: a folder for the machine's whole state every `every` frames (pickled, zlib), so `sheet --keep` need not
    replay from the start. A kept state is the replay's, and is as proven as the frame it was taken at."""
    import pickle
    import time
    import zlib
    from zeta import cabinet, gpu, measure, tape as ztape
    words = lambda p: np.fromfile(p, "<u4").tolist()
    cart = cabinet.load_cart(zol)
    cart.setdefault("sd", {})
    for slot, f in ((7, music), (6, film), (4, card4)):
        if f:
            cart["sd"][slot] = words(f)
    sym = measure.names(zol)
    cells, addr, missing = [], [], []
    for n, a in CAMREG:
        cells.append(n), addr.append(a)
    for n in list(sig.SCALARS) + [x for x in LENS if x not in sig.SCALARS] + list(sig.ARRAYS):
        if n not in sym:
            missing.append(n)
            continue
        a, w = sym[n]
        for i in range(w):
            cells.append(n if w == 1 else f"{n}[{i}]")
            addr.append(a + i)
    blob = Path(tape).read_bytes()
    head = ztape.decode(blob)[0] if ztape._is_image(blob) else {}
    why = ztape.check(head, cart) if head else "a tape with no header: nothing to check it against"
    seals = dict(head.get("seals", ()))
    pads = measure.pads_of(tape)
    total = len(pads)
    pads = pads[:frames]
    gpu.SENSE_ONLY = True
    m = cabinet.VirtualMachine(cart)
    cols = np.zeros((len(pads), len(cells)), np.int64)
    pad = np.zeros(len(pads), np.int64)
    proven, proven_to, broke, t0 = 0, 0, None, time.time()
    for f, p in enumerate(pads):
        if f in seals and broke is None:
            if m.vm.seal != seals[f]:
                broke = f
                if stop_at_break:
                    break
            else:
                proven, proven_to = proven + 1, f
        if keep and f and f % every == 0:
            Path(keep).mkdir(parents=True, exist_ok=True)
            (Path(keep) / f"state-{f:07d}.pz").write_bytes(zlib.compress(pickle.dumps(m, protocol=4), 1))
        m.frame(*p)
        d = m.vm.dmem
        pad[f] = p[0]
        cols[f] = [d[a] for a in addr]
        if f % 10000 == 9999:
            print(f"  {f + 1:,} of {len(pads):,} frames, {time.time() - t0:.0f} s, seals held {proven}, broke {broke}", flush=True)
    n = broke if (broke is not None and stop_at_break) else len(pads)
    cols = np.where(cols >= 1 << 31, cols - (1 << 32), cols)[:n]
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest() if p else None
    proof = {"cart": str(zol), "cart_sha256": sha(zol), "tape": str(tape), "tape_sha256": hashlib.sha256(blob).hexdigest(),
             "card4": str(card4), "card4_sha256": sha(card4), "film": str(film), "film_sha256": sha(film),
             "music": str(music), "music_sha256": sha(music), "frames": int(n), "tape_frames": total,
             "cart_check": why or "the tape's cart", "seals_on_tape": len(seals),
             "seal_frames_first_last": [min(seals), max(seals)] if seals else None, "seals_held": proven,
             "proven_to_frame": int(proven_to), "seal_broke_at_frame": broke, "cells_missing": missing,
             "save_left_matches": None, "trapped": bool(getattr(m.vm, "trapped", False)),
             "faithful": bool(not why and broke is None and proven > 0 and n == total)}
    np.savez_compressed(out, pad=pad[:n], cells=np.array(cells), cols=cols, proof=json.dumps(proof))
    print(json.dumps(proof, indent=1))
    return proof


# ---- the sheet ----------------------------------------------------------------------------------------------------
def sheet(zol, tape, out, at, card4=None, film=None, music=sig.MUSIC, before=3, after=5, step=1, label_cells=(), keep=None):
    """one PNG a frame asked for: a row of full paints, frames F-before*step .. F+after*step. One replay for all,
    from the start or (keep) from the last kept state before the first frame wanted."""
    import pickle
    import zlib
    from PIL import Image, ImageDraw
    from zeta import cabinet, gpu, measure, spec
    words = lambda p: np.fromfile(p, "<u4").tolist()
    cart = cabinet.load_cart(zol)
    cart.setdefault("sd", {})
    for slot, f in ((7, music), (6, film), (4, card4)):
        if f:
            cart["sd"][slot] = words(f)
    sym = measure.names(zol)
    pads = measure.pads_of(tape)
    want = {}
    for F in at:
        for k in range(-before, after + 1):
            want.setdefault(F + k * step, []).append((F, k))
    last = max(want)
    real = gpu.render
    gpu.SENSE_ONLY = True
    first, m, start = min(want), None, 0
    if keep:
        ks = sorted(int(q.stem.split("-")[1]) for q in Path(keep).glob("state-*.pz"))
        ks = [k for k in ks if k <= first]
        if ks:
            start = ks[-1]
            m = pickle.loads(zlib.decompress((Path(keep) / f"state-{start:07d}.pz").read_bytes()))
    if m is None:
        m = cabinet.VirtualMachine(cart)
    got = {}
    for f in range(start, last + 1):
        p = pads[f]
        m.frame(*p)
        if f in want:
            gpu.SENSE_ONLY = False
            img = np.array(real(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words))
            gpu.SENSE_ONLY = True
            d = m.vm.dmem
            got[f] = (img, {n: (d[sym[n][0]] if n in sym else None) for n in label_cells},
                      (d[11], d[6]))
    outs = []
    for F in at:
        fr = [F + k * step for k in range(-before, after + 1)]
        W, H = spec.W, spec.H
        im = Image.new("RGB", (W * len(fr), H + 22), (0, 0, 0))
        dr = ImageDraw.Draw(im)
        for i, f in enumerate(fr):
            img, lab, (cy, cp) = got[f]
            im.paste(Image.fromarray(img.astype(np.uint8)), (W * i, 22))
            t = f"f{f} ({f - F:+d}) yaw{cy} " + " ".join(f"{k.replace('f_', '')}={v}" for k, v in lab.items())
            dr.text((W * i + 3, 5), t, fill=(255, 255, 0) if f == F else (255, 255, 255))
        o = str(out).replace(".png", f"-{F}.png") if len(at) > 1 else str(out)
        im.save(o)
        outs.append(o)
        print(o)
    return outs


# ---- the report ---------------------------------------------------------------------------------------------------
def wrap(a, mod=1024):
    return (np.asarray(a) + mod // 2) % mod - mod // 2


def pct(a, nd=2):
    a = np.asarray(a, float)
    a = a[np.isfinite(a)]
    if not len(a):
        return {"n": 0}
    return {"n": int(len(a)), "p50": round(float(np.percentile(a, 50)), nd), "p95": round(float(np.percentile(a, 95)), nd),
            "p99": round(float(np.percentile(a, 99)), nd), "max": round(float(a.max()), nd)}


class Lens:
    def __init__(self, path, all_frames=False):
        t = sig.Trace(path)
        self.t, self.proof = t, t.proof
        end = t.F
        if not all_frames and t.proof.get("faithful") is not True:
            end = min(t.F, int(t.proof.get("proven_to_frame") or 0))
        self.end = end
        self.R = R = sig.Read(t)
        c = lambda n: t.col(n)
        self.c = c
        F = t.F
        self.F = F
        self.cx, self.cy, self.cz = c("CAM_X") / ONE, c("CAM_Y") / ONE, c("CAM_Z") / ONE
        self.yaw, self.pitch = c("CAM_YAW"), c("CAM_PITCH")
        self.px, self.pz, self.py = R.x, R.z, c("f_py") / ONE
        d1 = lambda a: np.concatenate([[0], np.diff(a)])
        self.dyaw = np.concatenate([[0], wrap(np.diff(self.yaw))]).astype(float)
        self.dpitch = np.concatenate([[0], wrap(np.diff(self.pitch))]).astype(float)
        self.ddyaw, self.ddpitch = d1(self.dyaw), d1(self.dpitch)
        self.jyaw = d1(self.ddyaw)
        # the lens relative to him, and how that changes: the lens's own motion with his taken out
        self.ox, self.oy, self.oz = self.cx - self.px, self.cy - self.py, self.cz - self.pz
        self.rel = np.sqrt(d1(self.ox) ** 2 + d1(self.oy) ** 2 + d1(self.oz) ** 2)
        self.relh = np.hypot(d1(self.ox), d1(self.oz))
        self.jump = np.sqrt(d1(self.cx) ** 2 + d1(self.cy) ** 2 + d1(self.cz) ** 2)
        self.dist = np.hypot(self.ox, self.oz)
        # the lens's own axes on the floor, from the published yaw. Checked in the report against the offset's bearing
        # (the lens stands behind him and looks at him: forward = -offset), so the sign convention is the data's, not assumed
        self.live = R.alive.copy()
        self.live[1:] &= R.alive[:-1]
        self.live[end:] = False
        self.cut = (np.abs(d1(self.px)) + np.abs(d1(self.pz)) > 2.0)            # SEAM_CUT's own test
        self.ok = self.live & ~self.cut
        self._axes()
        # sideways and along parts of the lens's own motion relative to him
        dox, doz = d1(self.ox), d1(self.oz)
        self.side = dox * self.rx + doz * self.rz
        self.along = dox * self.fx + doz * self.fz
        # where he is in the lens: bearing of him off the lens's axis (degrees), by the same axes
        self.him_off = np.degrees(np.arctan2(-(self.ox * self.rx + self.oz * self.rz), -(self.ox * self.fx + self.oz * self.fz)))
        self.shake, self.stop = c("f_shake"), c("f_stop")
        self.stance = R.stance
        # WHERE HE IS ON THE GLASS, across it: 160 + FOCAL tan(bearing), by the floor only (spec: sx = W/2 + x FOCAL / z).
        # A derived figure from the published pose, not the paint's. Its step a frame is what the eye sees as a jolt;
        # a REVERSAL is a step of a pixel or more against the last step of a pixel or more (a shake, not a pan).
        self.gx = 160 + 256 * np.tan(np.radians(np.clip(self.him_off, -80, 80)))
        self.gstep = d1(self.gx)
        prev = np.concatenate([[0], self.gstep[:-1]])
        self.rev = (np.abs(self.gstep) >= 1) & (np.abs(prev) >= 1) & (np.sign(self.gstep) != np.sign(prev))
        self.world_x_is_sideways = np.abs(self.rx)                              # 1: world X is across the lens; 0: along it

    def _axes(self):
        """forward on the floor for yaw y: try the four conventions, keep the one the offset agrees with over the
        frames he is alive (median |bearing of him off axis| smallest)"""
        a = self.yaw * (2 * np.pi / 1024)
        best = None
        for name, fx, fz in (("(sin, cos)", np.sin(a), np.cos(a)), ("(-sin, cos)", -np.sin(a), np.cos(a)),
                             ("(sin, -cos)", np.sin(a), -np.cos(a)), ("(-sin, -cos)", -np.sin(a), -np.cos(a)),
                             ("(cos, sin)", np.cos(a), np.sin(a)), ("(cos, -sin)", np.cos(a), -np.sin(a)),
                             ("(-cos, sin)", -np.cos(a), np.sin(a)), ("(-cos, -sin)", -np.cos(a), -np.sin(a))):
            cross = -(self.ox * fz - self.oz * fx)
            dot = -(self.ox * fx + self.oz * fz)
            off = np.abs(np.degrees(np.arctan2(cross, dot)))[self.ok]
            m = float(np.median(off)) if len(off) else 999
            if best is None or m < best[0]:
                best = (m, name, fx, fz)
        self.axis_fit, self.axis_name, self.fx, self.fz = best
        self.rx, self.rz = self.fz, -self.fx                                     # a right-hand side; its SIGN is not verified

    def stats(self, mask):
        m = mask & self.ok
        return {"frames": int(m.sum()),
                "yaw_speed_deg": pct(np.abs(self.dyaw[m]) * DEG), "yaw_accel_deg": pct(np.abs(self.ddyaw[m]) * DEG),
                "pitch_speed_deg": pct(np.abs(self.dpitch[m]) * DEG), "pitch_accel_deg": pct(np.abs(self.ddpitch[m]) * DEG),
                "lens_move_rel_him_units": pct(self.rel[m], 3), "sideways_part_units": pct(np.abs(self.side[m]), 3),
                "along_part_units": pct(np.abs(self.along[m]), 3),
                "lens_jump_world_units": pct(self.jump[m], 3), "him_off_axis_deg": pct(np.abs(self.him_off[m]), 1),
                "him_glass_x_step_px": pct(np.abs(self.gstep[m]), 1),
                "him_glass_x_reversal_share": round(float(self.rev[m].mean()), 3) if m.any() else None,
                "lens_to_him_floor_units": pct(self.dist[m], 2)}

    def worst(self, mask, key, n=6, gap=20):
        m = mask & self.ok
        idx = np.flatnonzero(m)
        if not len(idx):
            return []
        order = idx[np.argsort(-np.abs(key[idx]))]
        out = []
        for f in order:
            if all(abs(int(f) - g) > gap for g, _ in out):
                out.append((int(f), round(float(key[f]), 3)))
            if len(out) == n:
                break
        return out


def windows(F, starts, lo, hi):
    m = np.zeros(F, bool)
    for s in starts:
        m[max(0, s + lo):min(F, s + hi)] = True
    return m


def report(path, all_frames=False):
    L = Lens(path, all_frames)
    t, R, c, F = L.t, L.R, L.c, L.F
    out = {"trace": str(path), "proof": L.proof, "frames_read": [0, int(L.end)], "only_proven": not all_frames,
           "units": "angles degrees a displayed frame (1 unit = 0.3516 deg); positions world units a displayed frame",
           "axis": {"forward_on_floor_for_yaw": L.axis_name, "median_abs_bearing_of_him_off_axis_deg": round(L.axis_fit, 2),
                    "note": "fitted to the data: the convention under which he sits nearest the lens's axis"},
           "alive_frames": int(L.ok.sum()), "cuts_past_SEAM_CUT_while_alive": [int(f) for f in np.flatnonzero(L.cut & L.live)][:40]}
    st, anim, af, mv = L.stance, c("anim"), c("af"), c("f_mv")
    A = L.ok
    sec = {}

    def add(name, mask, what, events=None, extra=None):
        s = L.stats(mask)
        s["what"] = what
        if events is not None:
            s["events"] = int(len(events))
        s["worst_yaw_speed_units"] = L.worst(mask, L.dyaw)
        s["worst_yaw_accel_units"] = L.worst(mask, L.ddyaw)
        s["worst_sideways_units"] = L.worst(mask, L.side)
        s["worst_lens_move_rel_him"] = L.worst(mask, L.rel)
        s["worst_him_off_axis_deg"] = L.worst(mask, L.him_off)
        s["worst_him_glass_x_step_px"] = L.worst(mask, L.gstep)
        if extra:
            s.update(extra)
        sec[name] = s

    add("overall", A, "every frame he is alive in play (mode 1, not the film, not paused), cuts left out")
    for s_ in range(3):
        add(f"stance_{sig.STANCE[s_]}", A & (st == s_), f"alive frames in the {sig.STANCE[s_]}")
    quiet = A & (L.shake == 0) & (c("exec_lens") == 0) & (c("land_on") == 0)
    add("no_shake_no_execution_no_landing", quiet, "alive, f_shake 0 after the frame, no execution lens, no landing view")

    # (a) the run entered from a walk
    ent = np.flatnonzero((st[1:] == 1) & (st[:-1] != 1)) + 1
    ent = ent[A[ent] & A[ent - 1]]
    vb = np.array([R.before(f) for f in ent]) if len(ent) else np.array([])
    walk_e, stand_e = ent[vb > 1.0], ent[~(vb > 1.0)]
    for nm, e in (("a_run_entered_from_a_walk", walk_e), ("a0_run_entered_from_a_stand", stand_e)):
        mk = windows(F, e, 0, 30)
        ex = {"entries": [int(x) for x in e][:80]}
        if len(e):
            # the lag: how far behind his travel the lens trails -- the offset's part along his velocity, against frame 0
            lag = []
            for f in e:
                w = slice(f, min(F, f + 30))
                d0 = L.dist[f - 1]
                lag.append(float(np.nanmax(L.dist[w]) - d0))
            ex["lens_to_him_distance_gain_over_30_frames_units"] = pct(lag, 2)
            ex["speed_before_units_s"] = pct(vb[np.isin(ent, e)], 2)
        add(nm, mk, "the 30 frames from the frame f_frun became 1; 'walk' = ground over 1.0 units/s over the 3 ticks before",
            e, ex)

    # (b) a tank fist begun while walking
    sw = np.flatnonzero((anim[1:] == 2) & ((anim[:-1] != 2) | (af[1:] < af[:-1]))) + 1
    sw = sw[A[sw]]
    gun = np.isin(mv[sw], (7, 8))
    tank_sw = sw[(st[sw] == 0) & ~gun]
    tv = np.array([R.before(f) for f in tank_sw]) if len(tank_sw) else np.array([])
    for nm, e in (("b_tank_fist_begun_walking", tank_sw[tv > 1.0]), ("b0_tank_fist_begun_standing", tank_sw[~(tv > 1.0)])):
        mk = np.zeros(F, bool)
        for f in e:
            g = f
            while g < F and anim[g] == 2 and st[g] == 0 and g - f < 60 and (g == f or af[g] >= af[g - 1]):
                mk[g] = True
                g += 1
        add(nm, mk, "the frames of a tank blow (anim 2, not the gun) from its first frame to its last; walking = over 1.0 units/s before", e,
            {"swings": [int(x) for x in e][:120]})

    # (c) contact: f_shake / f_stop
    con = A & ((L.shake > 0) | (L.stop > 0))
    hit = R.hit_f[A[R.hit_f]]
    hv = np.array([R.before(f) for f in hit]) if len(hit) else np.array([])
    fast_h, slow_h = hit[hv > 2.0], hit[~(hv > 2.0)]
    add("c_contact_frames_all", con, "frames with f_shake or f_stop nonzero after the frame (any cause: his blows, his gun, theirs, a landing)")
    shk = A & (np.concatenate([[0], L.shake[:-1]]) > 0)
    add("c_frames_the_shake_was_applied", shk, "f_shake was nonzero as the frame began (the lens was pushed +-J on world X this frame)")
    add("c_shake_applied_world_x_across_the_lens", shk & (L.world_x_is_sideways > 0.87), "... and world X within 30 deg of straight ACROSS the lens (the shake reads sideways)")
    add("c_shake_applied_world_x_along_the_lens", shk & (L.world_x_is_sideways < 0.5), "... and world X within 30 deg of ALONG the lens (the same shake is an in-and-out)")
    add("c_shake_applied_between", shk & (L.world_x_is_sideways >= 0.5) & (L.world_x_is_sideways <= 0.87), "... between the two")
    for nm, e in (("c_after_his_direct_contact_moving_over_2", fast_h), ("c_after_his_direct_contact_under_2", slow_h)):
        mk = windows(F, e, 0, 16)
        ex = {"contacts": [int(x) for x in e][:200]}
        if len(e):
            # is the struck body in the lens: bearing of each body struck off the lens's axis at contact and its worst over 16 frames
            cm = np.isin(R.c_f, e) & np.isin(R.c_cause, sig.DIRECT)
            offs0, offsmax = [], []
            for f, k in zip(R.c_f[cm], R.c_k[cm]):
                w = np.arange(f, min(F, f + 16))
                bx, bz = R.ex[w, k] - L.cx[w], R.ez[w, k] - L.cz[w]
                o = np.abs(np.degrees(np.arctan2(bx * L.rx[w] + bz * L.rz[w], bx * L.fx[w] + bz * L.fz[w])))
                offs0.append(o[0]), offsmax.append(o.max())
            ex["struck_body_off_axis_at_contact_deg"] = pct(offs0, 1)
            ex["struck_body_off_axis_worst_in_16_frames_deg"] = pct(offsmax, 1)
            ex["struck_body_past_30_deg_within_16_frames"] = int((np.array(offsmax) > 30).sum())
            ex["of_struck_bodies"] = int(len(offs0))
        add(nm, mk, "the 16 frames from a frame one of his own actions landed; speed = ground over the 3 ticks before", e, ex)

    # (d) boxer flips with a kick
    if t.has("kin_sweep_pose"):
        ks = c("kin_sweep_pose")
        evf, evk = c("f_evf"), c("f_evk")
        runs = [(a_, b_) for a_, b_ in sig._runs((ks > 0) & A)]
        byd = {}
        for a_, b_ in runs:
            byd.setdefault((int(st[a_]), int(evk[a_]) if t.has("f_evk") else -1), []).append((a_, b_))
        allk = np.zeros(F, bool)
        for (pose, k_), rr in sorted(byd.items()):
            mk = np.zeros(F, bool)
            for a_, b_ in rr:
                mk[max(0, a_ - 4):b_ + 12] = True
            allk |= mk
            add(f"d_flip_kick_{sig.STANCE[pose]}_evk{k_}", mk, "frames kin_sweep_pose > 0 (4 before to 12 after), keyed by the stance and f_evk (the flip's direction) as it began",
                rr, {"runs": [[int(a_), int(b_)] for a_, b_ in rr][:60]})
        add("d_flip_kick_all", allk, "all of the above")
        ev = sig._rise((evf > 0) & A)
        byk = {}
        for f in ev:
            byk.setdefault(int(evk[f]), []).append(f)
        for k_, e in sorted(byk.items()):
            add(f"d0_evade_evk{k_}", windows(F, e, 0, 30), "the 30 frames from f_evf rising, by f_evk (every evade, kick or no)", e,
                {"with_a_kick": int(sum(1 for f in e if (ks[f:f + 30] > 0).any())), "starts": [int(x) for x in e][:80]})

    # (e) boxer strafing steps
    pad = t.pad
    box = A & (st == 2) & (anim != 2) & (c("f_evf") == 0) & (L.py == 0)
    vx, vz = np.concatenate([[0], np.diff(L.px)]), np.concatenate([[0], np.diff(L.pz)])
    spd = np.hypot(vx, vz) * 60
    lat = (vx * L.rx + vz * L.rz) * 60                                         # across the lens
    fwd = (vx * L.fx + vz * L.fz) * 60
    mv_ = box & (spd > 0.5)
    ang = np.degrees(np.arctan2(np.abs(lat), np.abs(fwd)))
    add("e_boxer_moving_all", mv_, "boxer on the floor, not in a blow or an evade, ground over 0.5 units/s (speed of the frame)")
    add("e_boxer_steps_sideways", mv_ & (ang > 67.5), "... moving within 22.5 deg of straight across the lens")
    add("e_boxer_steps_diagonal", mv_ & (ang > 22.5) & (ang <= 67.5), "... moving on a diagonal of the lens")
    add("e_boxer_steps_fore_aft", mv_ & (ang <= 22.5), "... moving along the lens")
    add("e0_boxer_still", box & (spd <= 0.5), "boxer on the floor, not in a blow or an evade, under 0.5 units/s")
    out["boxer_pad_note"] = "pad bits were not decoded here: the steps are told from his motion against the published lens, not from the d-pad"

    # (f) run -> tank and landings
    r2t = np.flatnonzero((st[1:] == 0) & (st[:-1] == 1)) + 1
    r2t = r2t[A[r2t] & A[r2t - 1]]
    add("f_run_to_tank", windows(F, r2t, 0, 30), "the 30 frames from the run ending into the tank", r2t, {"starts": [int(x) for x in r2t][:80]})
    r2b = np.flatnonzero((st[1:] == 2) & (st[:-1] == 1)) + 1
    r2b = r2b[A[r2b] & A[r2b - 1]]
    add("f_run_to_boxer", windows(F, r2b, 0, 30), "the 30 frames from the run ending into the boxer", r2b, {"starts": [int(x) for x in r2b][:80]})
    land = np.flatnonzero((L.py[1:] == 0) & (L.py[:-1] > 0)) + 1
    land = land[A[land]]
    add("f_landings", windows(F, land, -6, 20), "6 frames before to 20 after f_py returning to 0", land, {"starts": [int(x) for x in land][:120]})
    lon = c("land_on")
    add("f_landing_view_on", A & (lon != 0), "frames the landing view (land_on) is on")
    lr = [a_ for a_, _ in sig._runs((lon != 0) & A)] + [b_ + 1 for _, b_ in sig._runs((lon != 0) & A) if b_ + 1 < F]
    add("f_landing_view_edges", windows(F, lr, 0, 12), "the 12 frames from land_on turning on or off", lr)
    add("x_execution_lens", A & (c("exec_lens") > 0), "frames exec_lens > 0")
    lk = c("locked")
    le = np.flatnonzero(lk[1:] != lk[:-1]) + 1
    le = le[A[le]]
    add("x_lock_edges", windows(F, le, 0, 12), "the 12 frames from `locked` changing", le)
    add("x_locked", A & (lk != 0), "frames locked")
    add("x_slowed", A & R.slow, "frames in slowed time")

    # the spring's snap-in (o reset to t): count, and what the lens did on those frames
    if t.has("seam_o0"):
        o = np.stack([c(f"seam_o{i}") for i in range(3)], 1)
        tt = np.stack([c(f"seam_t{i}") for i in range(3)], 1)
        v = np.stack([c(f"seam_v{i}") for i in range(3)], 1)
        snap = A & (o[:, 0] == tt[:, 0]) & (o[:, 2] == tt[:, 2]) & (v[:, 0] == 0) & (v[:, 2] == 0)
        prev_far = np.concatenate([[False], (np.abs(o[:-1, 0] - tt[1:, 0]) + np.abs(o[:-1, 2] - tt[1:, 2])) > ONE // 8])
        hard = snap & prev_far
        add("s_spring_snapped_in", hard, "frames the spring's floor offset was SET to the desired one (velocity 0) from over 0.125 units away: "
            "the snap-in on a smaller desired radius, or a cut", extra={"by_stance": {sig.STANCE[s_]: int((hard & (st == s_)).sum()) for s_ in range(3)},
                                                                      "with_shake_or_stop": int((hard & con).sum()),
                                                                      "all_resets_incl_small": int(snap.sum())})
        err = np.hypot(tt[:, 0] - o[:, 0], tt[:, 2] - o[:, 2]) / ONE
        out["spring_offset_error_units"] = {"what": "|desired - spring| offset on the floor, after the frame (the lens's lag behind its own shot)",
                                            "overall": pct(err[A], 3),
                                            **{sig.STANCE[s_]: pct(err[A & (st == s_)], 3) for s_ in range(3)}}
        av = np.abs(c("seam_av0")) / ONE * DEG
        out["spring_yaw_velocity_deg"] = {"overall": pct(av[A]), **{sig.STANCE[s_]: pct(av[A & (st == s_)]) for s_ in range(3)}}
    out["sections"] = sec
    return out


def table(rep):
    rows = ["| moment | events | frames | yaw speed deg/f p50/p95/p99/max | yaw accel p95/p99/max | lens move rel. him u/f p50/p95/p99/max | sideways part p95/p99/max | him off axis deg p50/p95/max | him on glass: x step px p50/p95/p99/max | reversals |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    g = lambda d, ks: "/".join("-" if d.get(k) is None else f"{d[k]:g}" for k in ks)
    for n, s in rep["sections"].items():
        rows.append(f"| {n} | {s.get('events', '')} | {s['frames']} | {g(s['yaw_speed_deg'], ('p50', 'p95', 'p99', 'max'))} | "
                    f"{g(s['yaw_accel_deg'], ('p95', 'p99', 'max'))} | {g(s['lens_move_rel_him_units'], ('p50', 'p95', 'p99', 'max'))} | "
                    f"{g(s['sideways_part_units'], ('p95', 'p99', 'max'))} | {g(s['him_off_axis_deg'], ('p50', 'p95', 'max'))} | "
                    f"{g(s['him_glass_x_step_px'], ('p50', 'p95', 'p99', 'max'))} | {s['him_glass_x_reversal_share']} |")
    return "\n".join(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("trace")
    p.add_argument("cart"), p.add_argument("tape"), p.add_argument("out")
    p.add_argument("--card4"), p.add_argument("--film"), p.add_argument("--music", default=sig.MUSIC)
    p.add_argument("--frames", type=int), p.add_argument("--stop-at-break", action="store_true")
    p.add_argument("--keep", help="a folder for the machine's state every --every frames"), p.add_argument("--every", type=int, default=6000)
    p = sub.add_parser("report")
    p.add_argument("trace"), p.add_argument("--json"), p.add_argument("--all-frames", action="store_true")
    p = sub.add_parser("sheet")
    p.add_argument("cart"), p.add_argument("tape"), p.add_argument("out")
    p.add_argument("--at", type=int, nargs="+", required=True)
    p.add_argument("--card4"), p.add_argument("--film"), p.add_argument("--music", default=sig.MUSIC)
    p.add_argument("--before", type=int, default=3), p.add_argument("--after", type=int, default=5), p.add_argument("--step", type=int, default=1)
    p.add_argument("--label", default="f_shake,f_stop,f_sty,f_frun,anim"), p.add_argument("--keep")
    a = ap.parse_args(argv)
    if a.cmd == "trace":
        trace(a.cart, a.tape, a.out, a.card4, a.film, a.music, a.frames, a.stop_at_break, a.keep, a.every)
        return 0
    if a.cmd == "sheet":
        sheet(a.cart, a.tape, a.out, a.at, a.card4, a.film, a.music, a.before, a.after, a.step, [x for x in a.label.split(",") if x], a.keep)
        return 0
    rep = report(a.trace, a.all_frames)
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "sections"}, indent=1))
    print(table(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
