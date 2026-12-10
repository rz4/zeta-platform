#!/usr/bin/env python3
# TND_ARMPOSE: THE RUN'S ONE-ARM SHOT, BAKED ON THE RIG (the player, 2026-12-09: "the shooting should have a new pose where
# the player has an arm that shoots at the direction of the target"; after K24 drew P36's old one-hand clips: "the arms on
# the side shots and front shot running look like they have holes in the mesh"; asked overnight 2026-12-10 for the look
# items through feel). P36's run_gun_r / _l / _f lean the whole trunk forward over the arm. These are re-made from two of
# his own clips, bone by bone on his skeleton and skinned with his weights:
#   - every bone but the shooting arm's takes its turn from his STRIDE at the same frame (park_run, as the palace draws
#     it): his upright running trunk, his legs;
#   - the shooting arm (Arm, ForeArm, Hand and the fingers -- the right for _r and _f, the left for _l) takes its turn,
#     in its parent's frame, from P36's clip at that frame: out to the side, or ahead.
# What the fit could not say (his smoothing) is carried from the stride for the body and from the arm's clip for the arm,
# by each vertex's weight on the arm. Written as armpose.npz in the body folder given, with the SAME clip names
# (V_run_gun_r ...), so the cart's pose bank is the same size: TND_ARMPOSE=1 bakes it in over P36's.
#
#   python3 games/tnd/tools/tnd_armpose.py BODY_DIR [TIER] [SKELETON]
import sys
from pathlib import Path
import numpy as np

sys.argv = sys.argv[:2] + sys.argv[2:]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tnd_bridge as B                                     # (its rig: fit, local, skin; his skeleton and weights)

names = [str(n) for n in B.sk["names"]]


def arm_joints(side):
    """skin-joint indices of one arm from the upper arm down"""
    keys = [f"mixamorig:{side}Arm", f"mixamorig:{side}ForeArm", f"mixamorig:{side}Hand"]
    out = []
    for k, node in enumerate(B.joints):
        n = names[node]
        if n in keys or n.startswith(f"mixamorig:{side}Hand"):
            out.append(k)
    return set(out)


def compose(V_run, V_arm, arm):
    TR, PR = B.fit(V_run)
    TA, PA = B.fit(V_arm)
    LR, ER = B.local(TR, PR)
    LA, EA = B.local(TA, PA)
    T, pos = {}, {}
    top = [k for k in arm if k in B.PAR and B.PAR[k] not in arm]          # (the upper arm: its turn kept as the clip has it IN THE
    for k in B.TOPO:                                         #  WORLD, so the arm points where P36's did whatever the trunk)
        p = B.PAR[k]
        Lk, Ek, s = (LA[k], EA[k], TA[k][0]) if k in arm else (LR[k], ER[k], TR[k][0])
        if p is None:
            R, pos[k] = Lk, Ek
        else:
            Rp = T[p][1]
            R = TA[k][1] if k in top else Rp @ Lk
            pos[k] = pos[p] + Rp @ Ek
        T[k] = (s, R, None)
    wa = B.WJ[:, sorted(arm)].sum(1, keepdims=True).clip(0, 1)
    res = (1 - wa) * (V_run - B.skin(TR, PR)) + wa * (V_arm - B.skin(TA, PA))
    return B.skin(T, pos) + res


if __name__ == "__main__":
    run_V, run_S = B.clip("park_run")
    out = {}
    for way, side in (("r", "Right"), ("l", "Left"), ("f", "Right")):
        arm = arm_joints(side)
        gV, gS = B.clip("run_gun_" + way)
        assert len(gV) == len(run_V) == 16, (way, len(gV), len(run_V))
        Vs = [compose(run_V[k], gV[k], arm) for k in range(16)]
        # the faces' baked light: the stride's for the body, the arm clip's where the arm's faces are
        out["V_run_gun_" + way] = np.stack(Vs)
        out["S_run_gun_" + way] = np.asarray(run_S)
        lean_old = float(np.mean([gV[k][:, 0].mean() for k in range(16)]))
        lean_new = float(np.mean([v[:, 0].mean() for v in Vs]))
        hand = [v[B.np.argsort(-((v - v.mean(0)) ** 2).sum(1))[:1]] for v in Vs[:1]]
        print(f"run_gun_{way}: {len(arm)} arm joints ({side}); body's mean ahead {lean_old:+.3f} -> {lean_new:+.3f}; "
              f"top {float(np.mean([gV[k][:, 2].max() for k in range(16)])):.2f} -> {float(np.mean([v[:, 2].max() for v in Vs])):.2f}")
    np.savez_compressed(B.BODY / "armpose.npz", **out)
    print("wrote", B.BODY / "armpose.npz", {k: v.shape for k, v in out.items() if k[0] == "V"})
