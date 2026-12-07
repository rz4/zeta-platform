#!/usr/bin/env python3
# THE BOXER'S KICKS IN A FLIP, POSED (TND-PORT K2). The player, of Y pressed in the boxer's flip (the flip's kick with
# the haymaker's worth -- the SWEEP): "i think we could do a very simple mesh pose change with that one where the
# player extends his legs". The flip's kick had no pose of its own: he struck with his body still tucked.
#
#   mv_sweep    THE SWEEP. Out of the tuck both legs are thrown out straight and a little apart, toes pointed, the
#               trunk opened from its curl, the arms out for the turn -- four poses: out of the tuck, and held.
#
# Baked on the archive's own rig from the same pose words games/tnd/tools/tnd_acro.py uses (his mesh is not touched: a pose is
# joint angles), to its own file, assets/tnd/kicks.npz -- so every other bake, and every layer built from them, stays
# exactly as it is. The flip turns him as it did: the pose is only his shape.
#
#   python3 games/tnd/tools/tnd_kicks.py [path/to/archive/TND]

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "archive" / "TND")
OUT = ROOT / "assets" / "tnd" / "kicks.npz"

_ACRO = (ROOT / "games" / "tnd" / "tools" / "tnd_acro.py").read_text().split("CHILD = r'''", 1)[1].split("\n'''", 1)[0]
_ACRO = _ACRO.rsplit("np.savez_compressed(sys.argv[1], **out)", 1)[0]

MORE = r'''
mv = {}
GUARD = bm._guard_pose_dict()

def keep(name, poses):
    fr = [frozen(bm._pose_and_skin(p_, np.zeros(3), None)) for p_ in poses]
    mv["V_" + name], mv["S_" + name] = (np.stack(x) for x in zip(*fr))

def whole(shape):
    return {k: list(shape.get(k, GUARD[k])) for k in GUARD}

TUCK = whole(SHAPES["acro_tuck"])
# (the thighs still up before him -- it is a kick, not a layout -- the knees locked, the feet pointed; a hand's
# breadth apart at the hips so the two legs read as two; the trunk a third of its curl; the arms wide and a little back)
SWEEP = whole(dict(SHAPES["acro_tuck"], **arms(-52, 28, -52, 28), **{
    "Hips": [0, -18, 0], "Spine": [16, -4, 0], "Spine1": [10, -2, 0], "Neck": [14, 8, 0], "Head": [10, 4, 0],
    "LeftUpLeg": [-84, 0, 13], "LeftLeg": [4, 0, 0], "LeftFoot": [46, 0, 0],
    "RightUpLeg": [-70, 0, -13], "RightLeg": [4, 0, 0], "RightFoot": [46, 0, 0]}))
HELD = whole(dict(SWEEP, **{"LeftUpLeg": [-80, 0, 15], "RightUpLeg": [-74, 0, -15]}))
keep("mv_sweep", [blend(TUCK, SWEEP, 0.55), SWEEP, HELD, HELD])

for k_, v_ in mv.items():
    if k_.startswith("V_"):
        print(k_[2:], v_.shape, "| up %.2f..%.2f | ahead %.2f..%.2f" % (v_[:, :, 2].min(), v_[:, :, 2].max(), v_[:, :, 0].min(), v_[:, :, 0].max()))
np.savez_compressed(sys.argv[1], **mv)
'''

OUT.parent.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
r = subprocess.run([sys.executable, "-c", _ACRO + MORE, str(OUT)], cwd=ARCHIVE, env=env, capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr[-3000:])
print("\n".join(ln for ln in r.stdout.strip().split("\n") if ln.startswith("mv_")))
print(f"wrote {OUT}")
