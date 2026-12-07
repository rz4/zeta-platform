#!/usr/bin/env python3
# THE BOXER'S STEPS WITH THE GUN, ONE BODY (TND-PORT ASCENSION S3). The player, of S1's strafing shot: "it feels good
# but the pose has some extra elbows that stay from the model, i assume its from parting the bottom from the top of
# the model". It was: the shot's standing chest set on the step's hips, two halves of two poses -- the join P91 baked
# away for the run (games/tnd/tools/tnd_gunbody.py). And his rule: "the orginal mesh of the player must stay intact".
#
# So the strafe is baked here as what it is: ONE skinned body on the archive's own rig.
#   the legs   the boxer's own steps, bone for bone: games/tnd/tools/tnd_extract.py's hop() -- its feet, its sit, its lean --
#              read from that file's text (THE EXTRACTOR IS NOT RUN: its own outputs are not touched)
#   the arms   the two-handed hold of games/tnd/tools/tnd_gunbody.py at ITS FIVE HEIGHTS OF THE DRAW (half-taken, low ready,
#              coming up, nearly out, locked out) -- S4: he missed the shot's own rise and fall ("i dont like losing the
#              recoil"); the cart plays the heights by the shot's frame, as P91's one body does (GB_STATE)
#
# Written to its own file, assets/tnd/strafebody.npz (sg_fwd, sg_back, sg_left, sg_right: 4 heights x 16 poses each,
# the height the slower index); nothing else is touched.
#
#   python3 games/tnd/tools/tnd_strafebody.py [path/to/archive/TND]

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "archive" / "TND")
OUT = ROOT / "assets" / "tnd" / "strafebody.npz"
BOXER = ROOT / "assets" / "tnd" / "boxer.npz"

_EX = (ROOT / "games" / "tnd" / "tools" / "tnd_extract.py").read_text().split("CHILD = r'''", 1)[1].split("\n'''", 1)[0]
_HEAD = _EX.split('seqs["idle"]', 1)[0]                       # imports, the skeleton, frozen()
_ANAT = "anat = bm.anatomy(skel)\n"
_FEET = "extra = {}" + _EX.split("extra = {}", 1)[1].split("# ---- the boxer's strafe jump", 1)[0]   # G .. hop()
for need in ("def frozen", "def frame(", "def hop(", "FOOT0 ="):
    assert need in _HEAD + _FEET, need

MORE = r'''
cfg = bm._SHAPE_CFG["aim"]
DOWN = np.array((0.0, 0.0, -1.0))
OUT_AT = {"gun_aim": np.asarray((0.46, -0.03, 1.20)), "sup_aim": np.asarray((0.40, 0.04, 1.165))}   # (tnd_gunbody.py's)

RAISE = ((0.0, 1.0), (0.45, 1.0), (0.85, 1.0), (1.0, 1.0))   # (tnd_gunbody.py's heights 1-4: a strafing shot's frames 2-17
                                                              #  never reach height 0, the hold half-taken -- and the card's
                                                              #  CRAM had no room for it, M2)

def held(rw):
    """both hands on the piece at raise r of the draw, w of the hold (tnd_gunbody.py's hold)"""
    r, w = rw
    def repose(Vt, skel_, angles):
        body = anat.pose(angles)
        for rk, ak, who in (("gun_ready", "gun_aim", "rear"), ("sup_ready", "sup_aim", "lead")):
            arm = anat.arm(who)
            bm._reach_arm(Vt, arm, body, cfg[rk] + (OUT_AT[ak] - cfg[rk]) * r, arm.outward * 0.35 + DOWN, w)
    return repose

def frame_gun(k, rw):
    """frame() as the extractor has it -- the same pose, the same planted feet -- with the hold for its arms"""
    pose = dict(G)
    tw, ln = float(k["twist"]), float(k["lean"])
    pose["Hips"] = [G["Hips"][0], G["Hips"][1] + 0.35 * tw, G["Hips"][2]]
    rl = float(k.get("roll", 0.0))
    pose["Spine"] = [G["Spine"][0] + 0.6 * ln, G["Spine"][1] + 0.40 * tw, G["Spine"][2] + 0.6 * rl]
    pose["Spine1"] = [G["Spine1"][0] + 0.4 * ln, G["Spine1"][1] + 0.25 * tw, G["Spine1"][2] + 0.4 * rl]
    pose["Neck"] = [G["Neck"][0] + float(k["head"]), G["Neck"][1] - 0.55 * tw, G["Neck"][2]]
    sh = SIT + np.asarray(k["shift"], float)
    plant = [(w, tuple(FOOT[w] + np.asarray(k[w + "_foot"], float) - sh), 1.0) for w in ("lead", "rear")]
    faces, cols = bm._pose_and_skin(pose, np.zeros(3), plant, held(rw))
    return frozen((np.asarray(faces) + sh, cols))

def hop_gun(direction, rw, n=16, reach=0.13, lift=0.05):
    """hop() to the letter -- the same k each frame -- through frame_gun, at one height of the draw"""
    u = np.array(HOP[direction], float)
    first = "lead" if (u[0] > 0 or u[1] > 0) else "rear"
    out = []
    for f in range(n):
        t = f / n
        k = dict(REST)
        for w in ("lead", "rear"):
            tt = (t - (0.0 if w == first else 0.12)) % 1.0
            if tt < 0.30:   o, z = reach * (1 - 2 * tt / 0.30), 0.0
            else:
                v = (tt - 0.30) / 0.70
                o, z = reach * (2 * sm(v) - 1), lift * np.sin(np.pi * v)
            k[w + "_foot"] = (u[0] * o, u[1] * o, z)
        c = np.cos(2 * np.pi * (t - 0.2))
        k["shift"] = (0.012 * u[0], 0.012 * u[1], -0.022 * c - 0.004)
        k["lean"] = 2.5 * u[0] + 1.5 * c
        out.append(frame_gun(k, rw))
    return out

sg = {}
legs = np.asarray(anat.leg("lead").shin_foot | anat.leg("rear").shin_foot)
ref = np.load(sys.argv[2])
for d in HOP:
    fr = [x for rw in RAISE for x in hop_gun(d, rw)]
    V, S = (np.stack(x) for x in zip(*fr))
    sg["V_sg_" + d], sg["S_sg_" + d] = V, S
    if "V_hop_" + d in ref.files:
        print("sg_" + d, V.shape, "shins and feet off the step's own (hop_%s) by at most %.5f" % (d, np.abs(V.reshape(len(RAISE), 16, -1, 3)[:, :, legs] - ref["V_hop_" + d][None][:, :, legs]).max()))
    else:
        print("sg_" + d, V.shape, "(no hop_%s in the reference to check the legs against)" % d)
np.savez_compressed(sys.argv[1], **sg)
print({k: v.shape for k, v in sg.items()})
'''

OUT.parent.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
r = subprocess.run([sys.executable, "-c", _HEAD + _ANAT + _FEET + MORE, str(OUT), str(BOXER)], cwd=ARCHIVE, env=env,
                   capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr[-3000:])
print("\n".join(ln for ln in r.stdout.strip().split("\n") if ln.startswith(("sg_", "{"))))
print(f"wrote {OUT}")
