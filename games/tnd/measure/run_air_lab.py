"""run_air_lab.py -- the run's air, measured in the lab (k4_lab's start states; nothing in the game changed).

    PYTHONPATH=$PWD python3 games/tnd/measure/run_air_lab.py CART.zol OUT.json [--only arc,steer,reach,gun]

  arc    the run's jump from full pace: A held 3 / 8 / 13 / 30 frames; a flip (A again at the top) -- height, length,
         frames aloft, with Up held throughout
  steer  the same jump (A 8 frames) with the pad held from the take-off: Up, none, Left, Up+Left, Down, Right; and the
         gun held (B, the aimed fall: the pad nudges) -- the velocity's turn and pace a frame, the landing's offset from
         the straight jump
  reach  a body stood at the landing's offset (along / across his line): X (the dive -> handspring) and Y (the lance ->
         slide) pressed 4 frames after the top; struck or not
  gun    the same grid with B tapped 3 frames at the top (the round on the landing mark), and B held from the take-off

Coordinates: u east, v north (k4_lab / test_tnd_yard); his line is north (heading 256).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_lab as K                                             # noqa: E402

ONE = K.ONE
L, U, D, LT, RT, A, X, Y, B = K.L, K.U, K.D, K.LT, K.RT, K.A, K.X, K.Y, K.B
FAR = (2, 11.0, 11.5, 9)                                       # a body stood in the far corner (a floor with nobody ends)
PRE = [0] * 3 + [L] * 4 + [0] * 4 + [L] * 12 + [L | U] * 30    # into the run, then 30 frames of Up: full pace
K.SCEN["air_lab"] = dict(him=(0.0, -10.0), bodies=[FAR], stand=1, stance="R", prelude=PRE)


def s32(v):
    return v - (1 << 32) if v >= (1 << 31) else v


def play(lab, blob, pads, n_after=60, watch=()):
    """-> per-frame rows: u v py yaw vx vz spd mark_u mark_v mark_on slow, and the hp of the watched bodies"""
    lab.load(blob)
    g, y = lab.g, lab.y
    rows, hps = [], []
    for q in list(pads) + [L] * n_after:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        u, v = y.uv()
        mu = s32(g.cell("land_z")) / ONE - y.hz
        mv = y.hx - s32(g.cell("land_x")) / ONE
        rows.append([u, v, s32(g.cell("f_py")) / ONE, g.cell("yaw"), s32(g.cell("f_vx")) / ONE, s32(g.cell("f_vz")) / ONE,
                     s32(g.cell("f_spd")) / ONE, mu, mv, g.cell("land_on"), g.cell("slow_on"), g.cell("yard_air_aim"),
                     g.cell("p_iframes"), g.cell("yard_spring_t"), g.cell("yard_burst"), g.cell("f_flipu")])
        hps.append([s32(g.d[g.syms[f"e{k}_hp"]]) for k in watch])
    return np.array(rows), np.array(hps)


def flight(tr, t0):
    """the first flight starting at or after t0 -> (takeoff, landing) indexes"""
    air = tr[:, 2] > 0
    i = t0
    while i < len(tr) and not air[i]:
        i += 1
    j = i
    while j < len(tr) and air[j]:
        j += 1
    return i, j


def flights(tr):
    air = tr[:, 2] > 0
    e = np.flatnonzero(np.diff(np.concatenate([[0], air.astype(int), [0]])))
    return list(zip(e[::2], e[1::2]))


def uv_vel(row):
    """(vx, vz) world -> (du, dv) per frame; u = z - hz, v = hx - x"""
    return row[5], -row[4]


def arc(lab, blob):
    out = {}
    for name, pads in (("A3", [L | U | A] * 3), ("A8", [L | U | A] * 8), ("A13", [L | U | A] * 13),
                       ("A30", [L | U | A] * 30), ("A8_flip", [L | U | A] * 8 + [L | U] * 8 + [L | U | A] * 3)):
        tr, _ = play(lab, blob, pads + [L | U] * 60, 20)              # (Up held through the flight: the pace kept)
        fl = flights(tr)
        i, j = fl[0]
        jj = fl[-1][1] if name.endswith("flip") else j
        d = math.hypot(tr[jj - 1, 0] - tr[i - 1, 0], tr[jj - 1, 1] - tr[i - 1, 1])
        out[name] = dict(frames_aloft=int(jj - i), peak=round(float(tr[i:jj, 2].max()), 2), length=round(d, 2),
                         speed_at_takeoff=round(float(np.hypot(tr[i - 1, 4], tr[i - 1, 5])), 3),
                         slowed_frames=int(tr[i:jj, 10].sum()), flights=len(fl),
                         mark_vs_landing=round(float(math.hypot(tr[i + 2, 7] - tr[jj - 1, 0], tr[i + 2, 8] - tr[jj - 1, 1])), 2)
                         if tr[i + 2, 9] else None)
        out[name]["mark_err_by_frame"] = [round(float(math.hypot(tr[k, 7] - tr[jj - 1, 0], tr[k, 8] - tr[jj - 1, 1])), 2)
                                          if tr[k, 9] else None for k in range(i, jj)]
        print(name, out[name], flush=True)
    return out


def steer(lab, blob):
    out = {}
    ref = None
    cases = (("Up", L | U), ("none", L), ("Left", L | LT), ("Up+Left", L | U | LT), ("Down", L | D), ("Right", L | RT),
             ("gun+none", L | B), ("gun+Left", L | B | LT), ("gun+Up+Left", L | B | U | LT), ("gun+Down", L | B | D))
    for name, held in cases:
        pads = [L | U | A] * 2 + [held | A] * 6 + [held] * 40       # A 8 frames; the pad from the third frame
        tr, _ = play(lab, blob, pads, 40)
        i, j = flight(tr, 0)
        vel = np.array([uv_vel(r) for r in tr[i:j]])
        hdg = np.degrees(np.arctan2(vel[:, 0], vel[:, 1]))          # 0 = north, + = east
        spd = np.hypot(vel[:, 0], vel[:, 1])
        dturn = np.diff(np.unwrap(np.radians(hdg)))
        land = tr[j - 1, :2]
        if ref is None:
            ref = land.copy()
        out[name] = dict(frames_aloft=int(j - i), land_u=round(float(land[0]), 2), land_v=round(float(land[1]), 2),
                         off_from_straight=[round(float(land[0] - ref[0]), 2), round(float(land[1] - ref[1]), 2)],
                         turn_total_deg=round(float(hdg[-1] - hdg[0]), 1),
                         turn_max_deg_frame=round(float(np.degrees(np.abs(dturn)).max()), 2) if len(dturn) else 0,
                         speed_first_last=[round(float(spd[0]), 3), round(float(spd[-1]), 3)],
                         slowed=int(tr[i:j, 10].sum()), aim=int(tr[i:j, 11].sum()),
                         mark_moved=round(float(math.hypot(tr[j - 2, 7] - tr[i + 1, 7], tr[j - 2, 8] - tr[i + 1, 8])), 2)
                         if tr[i + 1, 9] and tr[j - 2, 9] else None)
        out[name]["mark_err_by_frame"] = [round(float(math.hypot(tr[k, 7] - land[0], tr[k, 8] - land[1])), 2)
                                          if tr[k, 9] else None for k in range(i, j)]
        out[name]["speed_by_frame"] = [round(float(x_), 3) for x_ in spd]
        print(name, out[name], flush=True)
    return out, ref


def reach(lab, blob, ref, btn, press_at, grid, label, hold_from=None):
    """a body stood at ref + (du, dv); btn pressed for 3 frames `press_at` frames after take-off -> struck?"""
    res = []
    for du, dv in grid:
        sc = dict(K.SCEN["air_lab"])
        sc["bodies"] = [FAR, (3, ref[0] + du, ref[1] + dv, 9)]
        K.SCEN["_r"] = sc
        b = lab.start("_r")
        pads = [L | U | A] * 8 + [L | U] * max(0, press_at - 8)
        if press_at < 8:
            pads = [L | U | A] * press_at + [L | U | A | btn] * 3 + [L | U | A] * (5 - press_at)
        else:
            pads += [L | U | btn] * 3
        if hold_from is not None:
            pads = [q | (btn if k >= hold_from else 0) for k, q in enumerate([L | U | A] * 8 + [L | U] * 30)]
        tr, hp = play(lab, b, pads, 30, watch=(3,))
        struck = bool((hp[:, 0] < 9).any())
        first = int(np.argmax(hp[:, 0] < 9)) if struck else None
        res.append(dict(du=du, dv=dv, struck=struck, frame=first, lost=int(9 - hp[:, 0].min())))
    hit = [(r["du"], r["dv"]) for r in res if r["struck"]]
    print(label, f"{len(hit)}/{len(res)} struck:", hit, flush=True)
    return res


def main():
    cart, outp = sys.argv[1:3]
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else ["arc", "steer", "reach", "gun"]
    lab = K.Lab(cart)
    blob = lab.start("air_lab")
    out = {"cart": cart, "start": "air_lab: him at (0,-10) heading north, in the run, 30 frames of Up (full pace)"}
    if "arc" in only:
        out["arc"] = arc(lab, blob)
    out["steer"], ref = steer(lab, blob)
    ref = [float(ref[0]), float(ref[1])]
    out["landing_ref"] = ref
    along = [(0.0, dv) for dv in np.arange(-3.0, 3.01, 0.25)]
    across = [(du, 0.0) for du in np.arange(0.25, 3.01, 0.25)]
    grid = along + across
    if "reach" in only:
        out["reach_dive_X"] = reach(lab, blob, ref, X, 14, grid, "dive X at +14")
        out["reach_lance_Y"] = reach(lab, blob, ref, Y, 14, grid, "lance Y at +14")
        out["reach_none"] = reach(lab, blob, ref, 0, 14, grid, "nothing pressed")
    if "gun" in only:
        out["gun_tap_top"] = reach(lab, blob, ref, B, 12, grid, "B tapped at the top")
        out["gun_held"] = reach(lab, blob, ref, B, 0, grid, "B held from frame 3", hold_from=3)
    Path(outp).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
