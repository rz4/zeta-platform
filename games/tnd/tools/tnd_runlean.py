#!/usr/bin/env python3
# THE RUN'S GUN, LEANT DOWN (TND-PORT ASCENSION R2). The player: "The down when running should align the player gun
# laser and camera, like a cinematic execution. then smoothly go back". P125 had to leave it: "on the ground the one
# body (P91) cannot bend at the hips, so with the gun down his arm stays level while the laser goes to the floor".
#
# So it is baked, as P93 baked the standing gun's: the run's one body (games/tnd/tools/tnd_gunbody.py's gb_run -- the park's
# stride, the two-handed hold) LOCKED OUT (the arms on what he executes; the card's CRAM held no more), every part of
# him that is not a leg turned as one block about P93's own pelvis (gunbody.npz PELVIS) by 15, 30 and 45 degrees DOWN,
# and the faces shaded again where they now face (the archive's _shade). The legs are the stride's, untouched; his
# mesh is his.
#
# Written to its own file, assets/tnd/runlean.npz (gl_run: 3 leans x 16 frames, the lean the slower index); nothing
# else is touched.
#
#   python3 games/tnd/tools/tnd_runlean.py [path/to/archive/TND]

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "archive" / "TND")
OUT = ROOT / "assets" / "tnd" / "runlean.npz"
GUNBODY = ROOT / "assets" / "tnd" / "gunbody.npz"

CHILD = r'''
import sys, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
skel = bm._load_skeleton()
F = np.asarray(skel["F"], np.int64)
nv = int(F.max()) + 1
anat = bm.anatomy(skel)
LEGS = np.zeros(nv, bool)
for who in ("lead", "rear"):
    LEGS |= np.asarray(anat.leg(who).thigh) | np.asarray(anat.leg(who).shin_foot)
g = np.load(sys.argv[2])
piv = np.asarray(g["PELVIS"])
V = g["V_gb_run"].reshape(5, 16, nv, 3)
HEIGHTS, LEANS = (4,), (15.0, 30.0, 45.0)        # (the draw locked out -- for an execution the arms are out on it, and
                                                  #  the cart's room holds one height; degrees down, + as P93's)
out_V, out_S = [], []
for h in HEIGHTS:
    for deg in LEANS:
        th = np.radians(deg)
        c_, s_ = np.cos(th), np.sin(th)
        R = np.array([[c_, 0.0, s_], [0.0, 1.0, 0.0], [-s_, 0.0, c_]])     # (P93's aimed(): about the pelvis, + down)
        for f in range(16):
            Vf = V[h, f].copy()
            Vf[~LEGS] = piv + (Vf[~LEGS] - piv) @ R.T
            out_V.append(Vf)
            out_S.append(np.asarray(bm._shade(Vf[F], skel["C"])))
out_V, out_S = np.stack(out_V), np.stack(out_S)
legs_off = np.abs(out_V.reshape(len(HEIGHTS), 3, 16, nv, 3)[:, :, :, LEGS] - V[list(HEIGHTS)][:, None][:, :, :, LEGS]).max()
print("gl_run", out_V.shape, "| the legs off the stride's own by %.5f" % legs_off)
np.savez_compressed(sys.argv[1], V_gl_run=out_V, S_gl_run=out_S, HEIGHTS=np.array(HEIGHTS), LEANS=np.array(LEANS))
'''

OUT.parent.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
r = subprocess.run([sys.executable, "-c", CHILD, str(OUT), str(GUNBODY)], cwd=ARCHIVE, env=env, capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr[-3000:])
print("\n".join(ln for ln in r.stdout.strip().split("\n") if ln.startswith("gl_")))
print(f"wrote {OUT}")
