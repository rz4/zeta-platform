# THE TND BAKER, STAGE ONE: freeze the July game's animation.
#
# TEAR NOT DEMON's fighter (archive/TND, 2026-07) animates by float FK,
# linear-blend skinning and IK, recomputed every frame. None of that can
# run on the Zeta -- and none of it needs to: the alien thesis is that
# expensive things are BAKED EXACTLY and played back. So the archive's
# own posing functions are called here, offline, and their output is
# frozen to a file the forge quantises (games/tnd/gen_tnd.py).
#
# Runs UNDER THE ARCHIVE's import path, in its own process, because both
# trees name their package `zeta`. Reads the archive by path and writes
# the gitignored assets/tnd/ -- the boxer is third-party PS1-style art
# (tear-charkit/data/boxer_ps1_rigged.glb), so the source and this
# intermediate stay out of git, and the baked cart carries the result,
# exactly as carts/system/face.zol carries the Grey.
#
#   python3 games/tnd/tools/tnd_extract.py [path/to/archive/TND]

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = Path(sys.argv[1] if len(sys.argv) > 1
               else ROOT.parent / "archive" / "TND")
OUT = ROOT / "assets" / "tnd" / "boxer.npz"
DEMONS = ROOT / "assets" / "tnd" / "demons.npz"

# ---- the sequences, as the archive's own calls ---------------------------
# Each entry: name -> (frames, the archive expression for frame f). These
# are the game's clips at the game's own timing (tear.py: a move's clip
# fraction is frame / (total - 1)).
CHILD = r'''
import sys, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
from zeta.virtual import combat
skel = bm._load_skeleton()
F = np.asarray(skel["F"], np.int64)
C = np.asarray(skel["C"])
nv = int(F.max()) + 1
TOTAL = {m.name: m.total for m in combat.MOVES.values()} \
    if hasattr(combat, "MOVES") else {}
def frozen(res):
    faces, cols = res
    V = np.zeros((nv, 3))
    V[F.reshape(-1)] = np.asarray(faces).reshape(-1, 3)
    return V, np.asarray(cols)
seqs = {}
# THE SLOW CLIPS AT 30 Hz: the idle sway (a 2 s loop) and the walk cycle
# keep every other frame, each held two -- the recorded music needed the
# cart storage, and a sway this slow does not show it. Strikes stay 60.
seqs["idle"] = [frozen(bm.idle_mesh(f / 60.0)) for f in range(0, 120, 2)]
# THE WALK, PLANTED (P15). The archive's walk is a step-drag shuffle whose
# feet travel a fifth of the ground he covers; what keeps them from
# sliding there is leg IK, solved every frame against a foot latched in
# the world (tear.py 645, FOOT_PLANT_WEIGHT). That solve cannot run on
# the Zeta -- but the cart walks at ONE speed (gen_tnd.py WALK, 0.032 a
# frame, no momentum), so the whole stride can be solved HERE, with the
# archive's own IK (walk_mesh's `plant`), and frozen: the stance foot is
# aimed at a point that falls behind him by exactly the ground he covers
# each frame, so on the glass it stays where it was put.
#   Two departures from the archive's rule, both for what it looks like
# at 320 x 288: each foot lands HALF a step ahead and lifts half a step
# behind (the archive lands it under him, so he walks ahead of his own
# support) and keeps its own side of the body (the archive pulls both to
# his centre line); and the swinging foot is carried forward on an arc
# (the archive lets it snap to the authored pose in one frame).
#   At 60 Hz, 32 poses a stride: a planted foot held two frames slides a
# frame's ground and snaps back -- two pixels of shimmer. (The 30 Hz walk
# was a storage economy from before the second dies.)
WALK, STEP = 0.032, 16
anat = bm.anatomy(skel)
def _foot(V, who):
    return V[anat.leg(who).foot].mean(0)
_guard = frozen(bm.walk_mesh(0.0, "fwd"))[0]
_rest = {w: _foot(_guard, w) for w in ("lead", "rear")}
# The solver aims the limb's own end, not the sole's centre, and the
# difference turns with the leg -- so each frame is solved, measured, and
# re-aimed by its own error until the SOLE is where the plant says (four
# passes: the residue is under a millimetre).
def _planted(t, wants):
    aim = {w: np.array(p) for w, p in wants.items()}
    for _ in range(4):
        res = frozen(bm.walk_mesh(t, "fwd", plant=[(w, tuple(aim[w]), 1.0) for w in aim]))
        for w in aim:
            aim[w] += np.array(wants[w]) - _foot(res[0], w)
    return frozen(bm.walk_mesh(t, "fwd", plant=[(w, tuple(aim[w]), 1.0) for w in aim]))
def _at(who, x, lift):
    return (x, _rest[who][1], _rest["lead"][2] + lift)
_half = WALK * (STEP - 1) / 2
walk = []
for f in range(2 * STEP):
    s, fs = divmod(f, STEP)
    down, swing = (("rear", "lead"), ("lead", "rear"))[s]
    u = (fs + 1) / (STEP + 1)
    walk.append(_planted(f / (2.0 * STEP), {
        down: _at(down, _half - WALK * fs, 0.0),
        swing: _at(swing, -_half + 2 * _half * u * u * (3 - 2 * u), 0.10 * np.sin(np.pi * u))}))
seqs["walk"] = walk
# THE WALK AT A LONGER STRIDE (TND-PORT P26). On glass the player set his
# pace to 0.066 a frame, twice the archive's, and the walk above -- played by
# the ground covered, to stay planted -- ran its 0.48 steps at 7.5 a second:
# "comedically fast, should look more intimidating". The rig's legs are 0.7
# long and its hips do not drop, so no stride is long enough to plant at
# that pace and look slow. This is the same solve at 0.050 a frame -- steps
# of 0.75, as far as the legs reach before the plant fails by more than a
# tenth -- and the cart plays it slower than the ground asks (its legs
# knob), trading a third of the plant for a third of the cadence.
def _walk_at(pace, lift):
    half = pace * (STEP - 1) / 2
    out = []
    for f in range(2 * STEP):
        s, fs = divmod(f, STEP)
        down, swing = (("rear", "lead"), ("lead", "rear"))[s]
        u = (fs + 1) / (STEP + 1)
        out.append(_planted(f / (2.0 * STEP), {
            down: _at(down, half - pace * fs, 0.0),
            swing: _at(swing, -half + 2 * half * u * u * (3 - 2 * u), lift * np.sin(np.pi * u))}))
    return out
seqs["walk2"] = _walk_at(0.050, 0.13)
# THE LANDING'S SQUASH (P15): the archive's own absorb (idle_mesh's
# `squash`, tear.py land_squash) at four strengths -- the touchdown's
# knees, frozen, since an object on this machine cannot be scaled
seqs["land"] = [frozen(bm.idle_mesh(0.0, squash=q)) for q in (1.0, 0.75, 0.5, 0.25)]
# THE AIR: boxer_mesh.air_mesh is a function of vz alone (the load at
# takeoff, full extension at the apex, the capped brace falling), so seven
# samples over its range -- vz = 0.16 down to -0.16 -- are the whole clip;
# the cart picks by its vz
seqs["air"] = [frozen(bm.air_mesh(0.16 - k * 0.16 / 3)) for k in range(7)]
# THE MOVEMENT LAYER (tear.py _action_move): the parkour sprint and the
# boxing step-drag, one stride each at 16 poses (the cart steps the phase by
# its speed); the flips -- tuck, backflip, and the cartwheel both sides share
# -- and the fencing slips, over their own frames at 60 Hz. (The flip's SPIN
# is the renderer's in the archive, and the cart's here: these are shapes.)
seqs["run"] = [frozen(bm.run_mesh(f / 16.0)) for f in range(16)]
# THE RUN WITH A RUNNER'S ARMS (TND-PORT P25; the player, on glass: "the
# arms dont swing like how a runner would swing there arms"). run_mesh pumps
# the arm nearly straight through 140 degrees, its elbow bent about the
# forearm's THIRD component -- which folds it ACROSS the body, so the hand
# passes over his head. Here the same stride (legs, trunk, bound: the
# archive's own _run_cycle) carries a sprinter's arms: the upper arm swung
# 28 degrees ahead and 50 behind, the elbow bent FORWARD (the forearm's
# second component) to about a right angle, closing as the hand comes up
# and opening as it goes back. A second clip, so the first stays the
# archive's own.
def _run2(t, fwd=28.0, back=50.0, elbow=98.0):
    pose, root = bm._run_cycle(t, bm._run_pose_dict())
    for side, m, ph in (("Right", 1.0, t % 1.0), ("Left", -1.0, (t + 0.5) % 1.0)):
        s = np.sin(2.0 * np.pi * ph)
        pose[side + "Arm"] = [0, m * (fwd if s > 0 else back) * s, m * 90.0]
        pose[side + "ForeArm"] = [0, m * (elbow + 18.0 * s), 0]
    return bm._pose_and_skin(pose, root, None)
seqs["run2"] = [frozen(_run2(f / 16.0)) for f in range(16)]
# THE RUN WITH THE GUN OUT, ONE HAND (TND-PORT P36; the player: "the gun
# being shot while running single hand"). Locked on the item he runs round
# it, and it is beside him: the same stride and the far arm's pump, and the
# NEAR arm straight out at it from the shoulder -- his right, his left, or
# (running at it) his right arm ahead -- the head turned to it.
def _run_gun(t, way):
    pose, root = bm._run_cycle(t, bm._run_pose_dict())
    for side, m, ph in (("Right", 1.0, t % 1.0), ("Left", -1.0, (t + 0.5) % 1.0)):
        s = np.sin(2.0 * np.pi * ph)
        pose[side + "Arm"] = [0, m * (28.0 if s > 0 else 50.0) * s, m * 90.0]
        pose[side + "ForeArm"] = [0, m * (98.0 + 18.0 * s), 0]
    side, m = ("Left", -1.0) if way == "l" else ("Right", 1.0)
    if way != "f":
        pose[side + "Arm"] = [0, 0, m * RG_DROP]
        pose[side + "ForeArm"] = [0, 0, 0]
        nk = list(pose.get("Neck", [0, 0, 0]))
        pose["Neck"] = [nk[0], nk[1] - m * RG_HEAD, nk[2]]
        return bm._pose_and_skin(pose, root, None)
    def repose(Vt, skel_, angles):                # (ahead: the arm REACHED there, level, from where
        a = _ranat.arm("rear")                    # the stride has put his shoulder)
        at = Vt[list(a.upper_arm)].mean(0) + np.array(RG_AHEAD)
        bm._reach_arm(Vt, a, _ranat.pose(angles), at, a.outward, 1.0)
    return bm._pose_and_skin(pose, root, None, repose)
_ranat = bm.anatomy(skel)
RG_DROP, RG_HEAD, RG_AHEAD = 6.0, 40.0, (0.50, -0.04, 0.10)
for _w in "rlf":
    seqs["run_gun_" + _w] = [frozen(_run_gun(f / 16.0, _w)) for f in range(16)]
# THE SLIDE (TND-PORT P27; the player chose it for Down in the run: "slide!!"
# -- and then: "make the slide go out a bit further, think soccer player
# trying to hit a ball"). A sliding tackle: the hips thrown well back and
# dropped until the lowest of him is on the ground, the lead leg straight out
# and the toe pointed at the ball, the rear leg folded under, one hand back
# on the ground behind him and the other arm out for balance. Four poses:
# two going down from the run's carriage, the slide, the slide.
def _slide_seq():
    a = bm._ARM_SOLUTION
    guard = {"LeftArm": [0, a[0], a[1]], "LeftForeArm": [0, a[2], a[3]],
             "RightArm": [0, a[4], a[5]], "RightForeArm": [0, a[6], a[7]]}
    slide = {
        "Hips": [-56, 0, 0], "Spine": [8, 0, 0], "Spine1": [10, 0, 0], "Neck": [16, 0, 0], "Head": [12, 0, 0],
        "LeftUpLeg": [-30, 0, 4], "LeftLeg": [2, 0, 0], "LeftFoot": [-34, 0, 0],
        "RightUpLeg": [-58, 0, -12], "RightLeg": [122, 0, 0], "RightFoot": [14, 0, 0],
        "RightArm": [0, -78, 90], "RightForeArm": [0, 18, 0],
        "LeftArm": [0, 14, -24], "LeftForeArm": [0, -34, 0]}
    start = dict(bm._run_pose_dict(), **guard)
    def at(t, drop):
        pose = {k: [(1 - t) * x + t * y for x, y in zip(start.get(k, [0, 0, 0]), slide.get(k, [0, 0, 0]))]
                for k in set(start) | set(slide)}
        return frozen(bm._pose_and_skin(pose, np.array([0.0, -drop * t, 0.0]), None))
    drop = 0.0
    for _ in range(8):
        drop += at(1.0, drop)[0][:, 2].min() - 0.03
    return [at(t, drop) for t in (0.35, 0.7, 1.0, 1.0)]
seqs["slide"] = _slide_seq()
for d in ("fwd", "back", "left", "right"):
    seqs["kite_" + d] = [frozen(bm.boxing_kite_mesh(f / 16.0, d)) for f in range(16)]
for name, kind, n in (("flip_fwd", "fwd", 20), ("flip_back", "back", 20),
                      ("flip_cart", "left", 24)):
    seqs[name] = [frozen(bm.flip_mesh(f / (n - 1), kind)) for f in range(n)]
for d in ("fwd", "back", "left", "right"):
    seqs["dodge_" + d] = [frozen(bm.dodge_mesh(f / 11.0, d)) for f in range(12)]
# THE STRIKES, AUTHORED (TND-PORT P29; the player, on glass: "the punching
# poses need substanitlal work. I should be able to anticipate where the jab
# will land ... all the punches should posed tactically"). The archive's jab
# travels 25-30 degrees off his facing line. These are KEYS over each
# strike's own frames: where the fist IS (two-bone IK puts it there exactly),
# how the trunk is turned and leaned, and where his weight is. Every one
# lands on his centre line (y = 0): what he faces is what he hits. P_name is
# the fist's path, for the cart's hit and its spark.
#
# THE BOXER'S FEET (P30; the player: "The boxing model needs better
# footwork"). One engine for the guard, the stance's steps and the strikes.
# A strike's feet are planted IN THE WORLD: the cart moves him by the blow's
# lunge (an impulse on the blow's own frame, then x0.82 a frame) and by the
# pad's step, so a planted foot goes back under him exactly as far as he has
# gone and the stepping foot lands where he will end ("_n"). DELAY, LUNGE,
# FRICTION and LUNGE_KNOB are the cart's own numbers (games/tnd/gen_tnd.py:
# LUNGE_AT, p_moves, the lunge knob). And the boxer's STRAFE JUMP (P31),
# four ways, seven poses by his rise ("sj_*").
extra = {}
G = bm._guard_pose_dict()
_g = frozen(bm._pose_and_skin(G, np.zeros(3), None))[0]
FOOT0 = {w: _g[anat.leg(w).foot].mean(0) for w in ("lead", "rear")}
# THE STANCE. The archive's guard stands 0.57 long and 0.20 wide with the
# rear leg straight out behind him: a lunge. A boxer's is shorter, wider,
# and sat down into the knees.
STANCE = dict(lead=(-0.02, 0.03, 0.0), rear=(0.17, -0.07, -0.05), sit=(0.03, 0.0, -0.025))
FOOT = {w: FOOT0[w] + np.asarray(STANCE[w]) for w in ("lead", "rear")}
SIT = np.asarray(STANCE["sit"])
FRICTION, LUNGE_KNOB = 0.82, 0.9
def sm(u): return u * u * (3 - 2 * u)
REST = dict(twist=0.0, lean=0.0, shift=(0.0, 0.0, 0.0), fist=None, s=0.0, lead_foot=(0.0, 0.0, 0.0),
            rear_foot=(0.0, 0.0, 0.0), other=None, so=0.0, head=0.0, roll=0.0)
def interp(keys, f):
    ks = sorted(keys, key=lambda k: k[0])
    if f <= ks[0][0]: return dict(ks[0][1])
    for (f0, a), (f1, b) in zip(ks, ks[1:]):
        if f0 <= f <= f1:
            u = sm((f - f0) / (f1 - f0)) if f1 > f0 else 1.0
            return {k: np.asarray(a[k], float) * (1 - u) + np.asarray(b[k], float) * u for k in a}
    return dict(ks[-1][1])
def frame(k, arm=None, pole=None):
    pose = dict(G)
    tw, ln = float(k["twist"]), float(k["lean"])
    pose["Hips"] = [G["Hips"][0], G["Hips"][1] + 0.35 * tw, G["Hips"][2]]
    rl = float(k.get("roll", 0.0))
    pose["Spine"] = [G["Spine"][0] + 0.6 * ln, G["Spine"][1] + 0.40 * tw, G["Spine"][2] + 0.6 * rl]
    pose["Spine1"] = [G["Spine1"][0] + 0.4 * ln, G["Spine1"][1] + 0.25 * tw, G["Spine1"][2] + 0.4 * rl]
    pose["Neck"] = [G["Neck"][0] + float(k["head"]), G["Neck"][1] - 0.55 * tw, G["Neck"][2]]
    sh = SIT + np.asarray(k["shift"], float)
    plant = [(w, tuple(FOOT[w] + np.asarray(k[w + "_foot"], float) - sh), 1.0) for w in ("lead", "rear")]
    def repose(Vt, skel_, angles):
        body = anat.pose(angles)
        if arm and float(k["s"]) > 0:
            a = anat.arm(arm)
            bm._reach_arm(Vt, a, body, np.asarray(k["fist"], float) - sh, a.outward if pole is None else np.asarray(pole, float), float(k["s"]))
        if arm and k.get("other") is not None and float(k["so"]) > 0:
            o = anat.arm("rear" if arm == "lead" else "lead")
            bm._reach_arm(Vt, o, body, np.asarray(k["other"], float) - sh, o.outward, float(k["so"]))
    faces, cols = bm._pose_and_skin(pose, np.zeros(3), plant, repose)
    return frozen((np.asarray(faces) + sh, cols))
_n = frame(dict(REST))[0]
FIST = {w: _n[anat.arm(w).knuckles].mean(0) for w in ("lead", "rear")}
# ---- the guard: ready, not frozen
def guard(n=60):
    out = []
    for f in range(n):
        t = 2 * np.pi * f / n
        k = dict(REST, shift=(0.018 * np.sin(t), 0.0, 0.012 * np.cos(2 * t) - 0.012), twist=2.5 * np.sin(t),
                 lean=1.5 * np.cos(2 * t), head=-1.0 * np.cos(2 * t))
        out.append(frame(k))
    return out
# ---- the stance's step: a boxer's bounce, the near foot down first, never crossing
HOP = {"fwd": (1, 0), "back": (-1, 0), "left": (0, 1), "right": (0, -1)}
def hop(direction, n=16, reach=0.13, lift=0.05):
    u = np.array(HOP[direction], float)
    first = "lead" if (u[0] > 0 or u[1] > 0) else "rear"
    out = []
    for f in range(n):
        t = f / n
        k = dict(REST)
        for w in ("lead", "rear"):
            tt = (t - (0.0 if w == first else 0.12)) % 1.0
            if tt < 0.30:   o, z = reach * (1 - 2 * tt / 0.30), 0.0             # down: back under him
            else:
                v = (tt - 0.30) / 0.70
                o, z = reach * (2 * sm(v) - 1), lift * np.sin(np.pi * v)       # up: forward again
            k[w + "_foot"] = (u[0] * o, u[1] * o, z)
        c = np.cos(2 * np.pi * (t - 0.2))
        k["shift"] = (0.012 * u[0], 0.012 * u[1], -0.022 * c - 0.004)          # he sinks on the plant, rises in the air
        k["lean"] = 2.5 * u[0] + 1.5 * c
        out.append(frame(k))
    return out
# ---- the boxer's strafe jump: seven poses by his rise (0: off the ground, fast; 6: coming down)
def strafe_jump(direction, n=7):
    u = np.array(HOP[direction], float)
    lead_side = "lead" if (u[0] > 0 or u[1] > 0) else "rear"     # the foot on the side he goes
    out = []
    for i in range(n):
        v = i / (n - 1)
        tuck = np.sin(np.pi * v)
        k = dict(REST)
        for w in ("lead", "rear"):
            if w == lead_side:   o, z = 0.04 + 0.24 * v, 0.06 + 0.16 * tuck          # it reaches for the landing
            else:                o, z = -0.22 * (1 - v) + 0.04 * v, 0.10 + 0.14 * tuck  # it pushed off, and trails
            k[w + "_foot"] = (u[0] * o, u[1] * o, z)
        k["shift"] = (0.03 * u[0], 0.03 * u[1], 0.02 * tuck)
        k["lean"] = 7 * u[0] * (1 - v) + 3 * tuck
        k["roll"] = 9 * u[1] * (1 - 1.4 * v)
        out.append(frame(k))
    return out
# ---- the strikes
DELAY = {"jab": 1, "lead_hook": 6, "rear_uppercut": 8, "special": 13}          # the frame the cart gives the lunge
LUNGE = {"jab": 0.078, "lead_hook": 0.125, "rear_uppercut": 0.085, "special": 0.23}
STEP_I = 0.075                                                                  # the pad's step, as an impulse
FEET = {"jab": ((0, 4), (3, 9)), "lead_hook": ((5, 10), (9, 16)),
        "rear_uppercut": ((7, 12), (11, 18)), "special": ((12, 18), (17, 27))}  # (lift, land): first foot, second
WAYS = {"n": (1, 0, 0)}        # (lunge?, step fwd, step left): P30 baked a strike five ways, the pad
                                # its step; P31 turns his body to the blow instead, and one way is all
REACH = 0.34
def travel(move, way):
    lg, sf, sl = WAYS[way]
    return np.array([lg * LUNGE[move] * LUNGE_KNOB + sf * STEP_I, sl * STEP_I, 0.0]) / (1 - FRICTION)
def gone(move, way, f):
    d = DELAY[move]
    return travel(move, way) * (1 - FRICTION ** (f - d + 1)) if f >= d else np.zeros(3)
def feet_of(move, way, f):
    T = travel(move, way)
    first = "lead" if (abs(T[0]) >= abs(T[1]) and T[0] >= 0) or (abs(T[1]) > abs(T[0]) and T[1] > 0) else "rear"
    out = {}
    for w in ("lead", "rear"):
        a, b = FEET[move][0 if w == first else 1]
        if f <= a:   o, z = -gone(move, way, f), 0.0
        elif f >= b: o, z = T - gone(move, way, f), 0.0
        else:
            v = (f - a) / (b - a)
            o0, o1 = -gone(move, way, a), T - gone(move, way, b)
            o, z = o0 * (1 - sm(v)) + o1 * sm(v), (0.06 if w == first else 0.035) * np.sin(np.pi * v)
        r = np.linalg.norm(o)
        if r > REACH: o = o * REACH / r                                        # past his reach: it drags
        out[w] = np.array([o[0], o[1], z])
    return out
def strike(move, way, sp):
    keys = [(f, dict(REST, **v)) for f, v in sp["keys"]]
    arm = sp["arm"]; last = FIST[arm]
    for f, v in keys:
        if v["fist"] is None: v["fist"] = last
        last = v["fist"]
        if v["other"] is None: v["other"] = FIST["rear" if arm == "lead" else "lead"]
    Vs, Ss = [], []
    for f in range(sp["n"]):
        k = interp(keys, f)
        ft = feet_of(move, way, f)
        k["lead_foot"], k["rear_foot"] = ft["lead"], ft["rear"]
        spread = np.linalg.norm((ft["lead"] - ft["rear"])[:2])
        k["shift"] = np.asarray(k["shift"], float) + np.array([0, 0, -0.22 * max(0.0, spread - 0.12)])   # a long stance sits lower
        V, C = frame(k, arm, sp.get("pole"))
        Vs.append(V); Ss.append(C)
    Vs = np.array(Vs)
    return Vs, np.array(Ss), np.array([v[anat.arm(arm).knuckles].mean(0) for v in Vs])
STRIKE_KEYS = {
 "jab": {
  "n": 16,
  "arm": "lead",
  "land": 4,
  "keys": [
   [
    0,
    {}
   ],
   [
    1,
    {
     "twist": -5,
     "lean": 2,
     "fist": [
      0.4,
      0.03,
      1.18
     ],
     "s": 0.5
    }
   ],
   [
    4,
    {
     "twist": -24,
     "lean": 7,
     "shift": [
      0.07,
      0,
      0.0
     ],
     "fist": [
      0.7,
      0.0,
      1.22
     ],
     "s": 1.0,
     "head": 3
    }
   ],
   [
    6,
    {
     "twist": -24,
     "lean": 7,
     "shift": [
      0.07,
      0,
      0.0
     ],
     "fist": [
      0.7,
      0.0,
      1.22
     ],
     "s": 1.0,
     "head": 3
    }
   ],
   [
    9,
    {
     "twist": -7,
     "lean": 3,
     "shift": [
      0.04,
      0,
      0
     ],
     "fist": [
      0.44,
      0.03,
      1.18
     ],
     "s": 0.6
    }
   ],
   [
    12,
    {
     "s": 0.0
    }
   ],
   [
    15,
    {}
   ]
  ]
 },
 "lead_hook": {
  "n": 34,
  "arm": "lead",
  "land": 11,
  "keys": [
   [
    0,
    {}
   ],
   [
    5,
    {
     "twist": 22,
     "lean": 2,
     "shift": [
      0.0,
      0.03,
      -0.03
     ],
     "fist": [
      0.2,
      0.36,
      1.22
     ],
     "s": 1.0,
     "head": 2
    }
   ],
   [
    9,
    {
     "twist": 10,
     "lean": 3,
     "shift": [
      0.01,
      0.02,
      -0.03
     ],
     "fist": [
      0.36,
      0.32,
      1.25
     ],
     "s": 1.0
    }
   ],
   [
    11,
    {
     "twist": -30,
     "lean": 5,
     "shift": [
      0.03,
      -0.02,
      -0.02
     ],
     "fist": [
      0.44,
      0.0,
      1.25
     ],
     "s": 1.0
    }
   ],
   [
    14,
    {
     "twist": -44,
     "lean": 5,
     "shift": [
      0.03,
      -0.03,
      -0.02
     ],
     "fist": [
      0.34,
      -0.18,
      1.25
     ],
     "s": 1.0
    }
   ],
   [
    22,
    {
     "twist": -12,
     "lean": 2,
     "shift": [
      0.01,
      -0.01,
      0
     ],
     "fist": [
      0.34,
      0.02,
      1.16
     ],
     "s": 0.5
    }
   ],
   [
    30,
    {
     "s": 0.0
    }
   ],
   [
    33,
    {}
   ]
  ]
 },
 "rear_uppercut": {
  "n": 39,
  "arm": "rear",
  "land": 13,
  "pole": [
   0.0,
   -0.5,
   -1.0
  ],
  "keys": [
   [
    0,
    {}
   ],
   [
    6,
    {
     "twist": -16,
     "lean": 8,
     "shift": [
      -0.02,
      -0.03,
      -0.11
     ],
     "fist": [
      0.14,
      -0.18,
      0.86
     ],
     "s": 1.0
    }
   ],
   [
    10,
    {
     "twist": -6,
     "lean": 6,
     "shift": [
      0.0,
      -0.01,
      -0.1
     ],
     "fist": [
      0.26,
      -0.08,
      0.96
     ],
     "s": 1.0
    }
   ],
   [
    13,
    {
     "twist": 26,
     "lean": 1,
     "shift": [
      0.03,
      0.0,
      0.02
     ],
     "fist": [
      0.4,
      0.0,
      1.34
     ],
     "s": 1.0,
     "head": -4
    }
   ],
   [
    16,
    {
     "twist": 32,
     "lean": 0,
     "shift": [
      0.03,
      0.0,
      0.04
     ],
     "fist": [
      0.36,
      0.0,
      1.5
     ],
     "s": 1.0,
     "head": -4
    }
   ],
   [
    26,
    {
     "twist": 8,
     "lean": 2,
     "shift": [
      0.01,
      0,
      0
     ],
     "fist": [
      0.26,
      -0.1,
      1.2
     ],
     "s": 0.5
    }
   ],
   [
    35,
    {
     "s": 0.0
    }
   ],
   [
    38,
    {}
   ]
  ]
 },
 "special": {
  "n": 56,
  "arm": "rear",
  "land": 20,
  "pole": [
   0.0,
   -1.0,
   0.4
  ],
  "keys": [
   [
    0,
    {}
   ],
   [
    8,
    {
     "twist": -38,
     "lean": -4,
     "shift": [
      -0.08,
      -0.04,
      -0.03
     ],
     "fist": [
      -0.18,
      -0.4,
      1.32
     ],
     "s": 1.0,
     "other": [
      0.44,
      0.06,
      1.2
     ],
     "so": 0.8
    }
   ],
   [
    14,
    {
     "twist": -46,
     "lean": -5,
     "shift": [
      -0.1,
      -0.05,
      -0.04
     ],
     "fist": [
      -0.24,
      -0.42,
      1.36
     ],
     "s": 1.0,
     "other": [
      0.48,
      0.04,
      1.2
     ],
     "so": 1.0
    }
   ],
   [
    20,
    {
     "twist": 38,
     "lean": 16,
     "shift": [
      0.15,
      0.02,
      -0.02
     ],
     "fist": [
      0.72,
      0.0,
      1.24
     ],
     "s": 1.0,
     "other": [
      0.22,
      0.16,
      1.12
     ],
     "so": 0.7,
     "head": 6
    }
   ],
   [
    25,
    {
     "twist": 52,
     "lean": 22,
     "shift": [
      0.15,
      0.04,
      -0.07
     ],
     "fist": [
      0.5,
      0.28,
      0.98
     ],
     "s": 1.0,
     "other": [
      0.22,
      0.16,
      1.12
     ],
     "so": 0.5,
     "head": 6
    }
   ],
   [
    38,
    {
     "twist": 16,
     "lean": 8,
     "shift": [
      0.06,
      0.02,
      -0.03
     ],
     "fist": [
      0.32,
      -0.02,
      1.12
     ],
     "s": 0.6
    }
   ],
   [
    50,
    {
     "s": 0.0
    }
   ],
   [
    55,
    {}
   ]
  ]
 }
}
seqs["guard2"] = guard()
for _d in HOP:
    seqs["hop_" + _d] = hop(_d)
    seqs["sj_" + _d] = strafe_jump(_d)            # (P31: the boxer's strafe jump)
for _m, _sp in STRIKE_KEYS.items():
    for _w in WAYS:
        _Vs, _Ss, _fist = strike(_m, _w, _sp)
        seqs[_m + "_" + _w] = [(v, c) for v, c in zip(_Vs, _Ss)]
        extra["P_" + _m + "_" + _w] = _fist
# the swings, at the game's own timing: the clip stretched over the move's
# startup + active + recovery, as tear.py draws it (t = frame / (total-1))
for mv in ("jab", "cross", "lead_hook", "rear_hook", "special",
           "lead_uppercut", "rear_uppercut", "gun", "gun_charged"):
    n = TOTAL[mv]
    seqs[mv] = [frozen(bm.move_mesh(mv, f / (n - 1))) for f in range(n)]
out = {"F": F, "C": C}
for k, frames in seqs.items():
    out["V_" + k] = np.stack([v for v, _ in frames])
    out["S_" + k] = np.stack([c for _, c in frames])
out.update(extra)                                 # (the authored strikes' fist paths)
np.savez_compressed(sys.argv[1], **out)
print({k: v.shape for k, v in out.items()})
'''

# ---- the demons: three builds of one rigid rig, and their clips ----------
# The archive's demons are NOT skinned: rig.fighter is 17 rigid joints,
# each carrying its own baked-lit triangles. So the bake is two things:
#   per build   each joint's parent, offset and local triangles (the
#               build scales them: brute, lean, heavy)
#   per frame   each joint's CHARACTER-LOCAL rotation, which depends only
#               on the pose, never on the build -- so ONE clip table
#               serves all three, and the cart redoes the cheap part (the
#               offsets through the parents) at run time.
# The clips are the archive's own calls at the archive's own timing.
DEMON_CHILD = r'''
import sys, math, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import rig, combat
from zeta.virtual import tear
import inspect
src = inspect.getsource(tear.Tear._spawn_wave)
# the three builds, exactly as the wave spawns them
builds = (
    rig.Build(stature=1.35, reach=0.95, bulk=1.40, stance=1.25,
              body=(36, 28, 26), trim=(150, 38, 22), skin=(92, 60, 54), species="demon"),
    rig.Build(stature=1.30, reach=1.30, bulk=0.85, stance=0.85,
              body=(30, 26, 36), trim=(130, 26, 32), skin=(80, 68, 76), species="demon"),
    rig.Build(stature=0.95, reach=0.80, bulk=1.40, stance=1.40,
              body=(42, 32, 20), trim=(168, 70, 26), skin=(96, 66, 50), species="demon"),
)
for b in builds:          # the copy above must still BE the wave's builds
    assert f"stature={b.stature:.2f}" in src, "the archive's builds moved"
sks = [rig.fighter(b) for b in builds]
names = list(sks[0].order)
out = {"names": np.array(names)}
for i, sk in enumerate(sks):
    out[f"b{i}_parent"] = np.array([names.index(sk.joints[n].parent)
                                    if sk.joints[n].parent else -1 for n in names])
    out[f"b{i}_offset"] = np.array([sk.joints[n].offset for n in names])
    for k, n in enumerate(names):
        tr = sk.joints[n].tris
        out[f"b{i}_j{k}_tris"] = np.array([[a, b_, c] for a, b_, c, _ in tr]).reshape(-1, 3, 3)
        out[f"b{i}_j{k}_cols"] = np.array([col for *_, col in tr]).reshape(-1, 3)
    # THE HORNS, AS THE FIRST LOD. The archive's are 2 x 5 overlapping
    # boxes, 120 of the head's 152 triangles. The head's geometry ENDS with
    # them (head = node + taper + horns), so they are cut off the tail --
    # checked against the archive's own horn function -- and rebuilt as a
    # curved two-segment spike per side along the SAME curl, lit by the
    # archive's own shade().
    s_ = builds[i].stature
    raw = rig._demon_horns(s_, (20, 17, 19))
    hk = names.index("head")
    full = sk.joints["head"].tris
    assert np.allclose([t[:3] for t in full[-len(raw):]], [t[:3] for t in raw])
    out[f"b{i}_j{hk}_tris"] = out[f"b{i}_j{hk}_tris"][:-len(raw)]
    out[f"b{i}_j{hk}_cols"] = out[f"b{i}_j{hk}_cols"][:-len(raw)]
    spikes = []
    for sgn in (1.0, -1.0):
        x, y, z = -0.02 * s_, sgn * 0.050 * s_, 0.104 * s_
        dx, dy, dz = -0.020 * s_, sgn * 0.010 * s_, 0.050 * s_
        pts = [(x, y, z)]
        for k in range(5):                  # the archive's curl, verbatim
            x, y, z = x + dx, y + dy, z + dz
            pts.append((x, y, z))
            dz *= 0.66; dx *= 1.50; dy *= 1.35
        ring = []
        for c, wc in ((pts[0], 0.036 * s_), (pts[2], 0.036 * s_ * 0.5)):
            ring.append([(c[0] + wc * math.cos(a), c[1] + wc * math.sin(a), c[2])
                         for a in (0.0, 2.094, 4.189)])
        tip = pts[5]
        HORN = (20, 17, 19)
        for k in range(3):
            a0, a1 = ring[0][k], ring[0][(k + 1) % 3]
            b0, b1 = ring[1][k], ring[1][(k + 1) % 3]
            spikes += [(a0, a1, b1, HORN), (a0, b1, b0, HORN), (b0, b1, tip, HORN)]
    sh = rig.shade(spikes)
    out[f"b{i}_spike_tris"] = np.array([[a, b_, c] for a, b_, c, _ in sh])
    out[f"b{i}_spike_cols"] = np.array([col for *_, col in sh])
# the clips (60 Hz unless noted)
TAU = 2 * math.pi
def idle(f):
    # rig.guard_idle runs three incommensurate periods (34, 68, 103
    # frames) so it never visibly loops; a cart needs a loop. Same terms,
    # periods rounded to 32 / 64 / 64, so 64 frames close it.
    base = rig.GUARD
    out = {k: rig._angles(base, k) for k in base}
    bounce, rock = math.sin(TAU * f / 32), math.sin(TAU * f / 64)
    roll = math.sin(TAU * f / 64 + 1.1)
    A = rig._add
    A(out, "knee_l", (0.13 * (bounce * 0.5 + 0.5), 0, 0))
    A(out, "knee_r", (0.13 * (0.5 - bounce * 0.5), 0, 0))
    A(out, "hip_l", (-0.07 * bounce, 0, 0)); A(out, "hip_r", (0.07 * bounce, 0, 0))
    A(out, "pelvis", (0, 0.10 * rock, 0))
    A(out, "spine", (-0.035 * bounce, 0.05 * rock, 0))
    A(out, "chest", (-0.03 * bounce, 0.07 * roll, 0))
    A(out, "shoulder_l", (-0.075 * bounce, 0.055 * roll, 0))
    A(out, "shoulder_r", (-0.065 * math.sin(TAU * f / 32 + 0.9), -0.05 * roll, 0))
    A(out, "elbow_l", (0.055 * bounce, 0, 0))
    A(out, "elbow_r", (0.05 * math.sin(TAU * f / 32 + 0.6), 0, 0))
    A(out, "head", (0.03 * bounce, 0.045 * rock, 0))
    return out
clips = {
    "idle": [idle(2 * f) for f in range(32)],                 # 30 Hz
    "walk": [rig.locomotion(TAU * f / 16, 0.20, top_speed=0.20) for f in range(16)],
    "cross": [combat.CROSS.pose_at(f) for f in range(combat.CROSS.total)],
    "hook": [combat.LEAD_HOOK.pose_at(f) for f in range(combat.LEAD_HOOK.total)],
    "hurt": [rig.HURT],
    "dead": [rig.blend(rig.HURT, rig.DOWN, (k := min(1.0, f / 26.0)) * (2 - k))
             for f in range(0, 27, 2)],                       # 30 Hz
}
for c, poses in clips.items():
    R = np.zeros((len(poses), len(names), 3, 3))
    T = np.zeros((3, len(poses), len(names), 3))
    for f, pose in enumerate(poses):
        for i, sk in enumerate(sks):
            xf = sk.transforms(pose)
            for k, n in enumerate(names):
                if i == 0:
                    R[f, k] = xf[n][0]
                T[i, f, k] = xf[n][1]
    out["R_" + c], out["T_" + c] = R, T
out["moves"] = np.array([[combat.CROSS.startup, combat.CROSS.active, combat.CROSS.recovery,
                          combat.CROSS.damage],
                         [combat.LEAD_HOOK.startup, combat.LEAD_HOOK.active,
                          combat.LEAD_HOOK.recovery, combat.LEAD_HOOK.damage]])

# ---- THE KEYS: what the fight hit-tests (tear.py _resolve_hits) ----------
# A move lands when the attacker's posed FIST, during its active frames,
# comes within the move's reach of the target's CHIN or GUT -- keypoints
# of the primitive rig, which the archive hit-tests on whatever is drawn.
# Fists are baked for every active frame (character-local); chins and guts
# at GUARD (a reach of 1.4-1.55 dwarfs how far they move).
def move_row(m):
    return [m.startup, m.active, m.recovery, m.damage, m.reach, m.hitstop,
            m.knock, m.lunge, m.lift, m.style]
def fists(sk, m):
    return np.array([sk.point(m.limb, m.pose_at(f))
                     for f in range(m.startup, m.startup + m.active)])
player = rig.fighter(rig.Build(body=(38, 52, 96), trim=(255, 214, 92),
                               skin=(226, 178, 140)))   # tear.py's player
PM = (combat.JAB, combat.CROSS, combat.LEAD_HOOK, combat.REAR_HOOK,
      combat.SPECIAL, combat.LEAD_UPPERCUT, combat.REAR_UPPERCUT,
      combat.GUN, combat.GUN_CHARGED)
out["p_moves"] = np.array([move_row(m) for m in PM], float)
for m in PM:
    out["p_fist_" + m.name] = fists(player, m)
out["p_chin"] = np.array(player.point("chin", rig.GUARD))
out["p_gut"] = np.array(player.point("body", rig.GUARD))
DM = (combat.CROSS, combat.LEAD_HOOK)
out["d_moves"] = np.array([move_row(m) for m in DM], float)
for i, sk in enumerate(sks):
    out[f"b{i}_chin"] = np.array(sk.point("chin", rig.GUARD))
    out[f"b{i}_gut"] = np.array(sk.point("body", rig.GUARD))
    for m in DM:
        out[f"b{i}_fist_{m.name}"] = fists(sk, m)
np.savez_compressed(sys.argv[1], **out)
print(names, {c: len(v) for c, v in clips.items()})
'''

OUT.parent.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
r = subprocess.run([sys.executable, "-c", CHILD, str(OUT)], cwd=ARCHIVE,
                   env=env, capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr[-2000:])
print(r.stdout.strip())
print(f"wrote {OUT}")
r = subprocess.run([sys.executable, "-c", DEMON_CHILD, str(DEMONS)], cwd=ARCHIVE,
                   env=env, capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr[-3000:])
print(r.stdout.strip())
print(f"wrote {DEMONS}")
