"""THE DESIGNED BODY AND THE CORRECTED POSES, put in the archive pose generator's place for a bake (the archive's files
are not changed: this runs in the baking child, before the tool's own program)."""
import sys, json, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
import audit2, poses2

def install(tier, layer=True):
    skel, M = audit2.load(tier)                       # (the body swapped in, a marker on every joint)
    t = np.load(tier); nf, NH = len(t["F"]), int(t["NH"])
    hc = np.asarray(skel["C"][nf - NH:nf]).copy()     # (the old head: the generator's own hair, made dark brown)
    skel["C"][:nf] = t["C"]; hairy = np.abs(hc.astype(int) - np.array((196, 148, 110))).sum(1) > 30; hc[hairy] = (62, 40, 24); skel["C"][nf - NH:nf] = hc
    nbody = len(t["V"]); mk = np.arange(len(skel["V"])) >= nbody
    # the markers ride every bake: a face of no size each, so a tool that reads the vertices back off the faces keeps them
    mi = np.where(mk)[0]
    skel["F"] = np.vstack([skel["F"], np.stack([mi, mi, mi], 1)]); skel["C"] = np.vstack([skel["C"], np.tile(np.array((196, 148, 110), skel["C"].dtype), (len(mi), 1))])
    names = [str(n).replace("mixamorig:", "") for n in skel["names"]]; joints = list(skel["joints"])
    def wt(name):
        k = joints.index(names.index(name)); return (skel["W"] * (skel["J"] == k)).sum(1)
    A = bm.Anatomy
    f0, l0 = A._flesh, A._leg_flesh
    def _flesh(self, side):
        upper_arm, forearm, hand, knuckles = f0(self, side)
        fist = (wt(side + "Hand") > 0.9) & ~mk      # (the designed arm ends in its own fist: no knuckles are added)
        return upper_arm, forearm, hand | fist, fist
    def _leg_flesh(self, side):
        thigh, shin_foot, foot = l0(self, side)
        return thigh, shin_foot, foot & ~mk          # (a limb's end is its own flesh's middle, not the markers')
    A._flesh, A._leg_flesh = _flesh, _leg_flesh
    bm._ANATOMY.clear(); bm._SKEL = skel
    if layer:
        hip_draw()
        stance(skel)
        lead_uppercut(skel)
        hook_in_time(skel)
        ends_to_guard(skel)
        poses2.install(skel, M)
        bm._pose_and_skin(bm._guard_pose_dict(), np.zeros(3), None)      # (the guard, kept: a mirrored clip's ends ease to it)
    info = {"markers": {k: int(v) for k, v in M.items()}, "n_body": int(nbody), "n_faces": int(nf), "n_head_faces": NH}
    bm._NEWBODY = info
    import pathlib; pathlib.Path(__file__).with_name('markers.json').write_text(json.dumps(info))
    return skel, M

def ends_to_guard(skel):
    """EVERY STRIKE BEGINS AND ENDS IN THE GUARD: the four authored clips start a sixth of his height away from it (their
    own first pose), so a punch thrown from standing snapped. Their joint angles are eased from the guard's over the
    first eighth and back to it over the last tenth; nothing between is touched."""
    moves = bm._load_moves()
    g = bm._pose_dict_to_angles(skel, bm._guard_pose_dict())
    sm = lambda u: (lambda u: u * u * (3 - 2 * u))(float(np.clip(u, 0, 1)))
    for name, (ts, angles, roots) in list(moves.items()):
        ang = np.array(angles, float); rt = np.array(roots, float)
        for i, tt in enumerate(ts):
            w = min(sm(tt / 0.125), sm((1.0 - tt) / 0.10))
            if w >= 1.0: continue
            d = (ang[i] - g + 180.0) % 360.0 - 180.0
            ang[i] = g + d * w; rt[i] = rt[i] * w
        moves[name] = (ts, ang, rt)


def lead_uppercut(skel):
    """THE LEAD UPPERCUT, ON THE SKELETON. It was the rear uppercut with the whole MESH mirrored: the body stood southpaw
    at both ends, and a mirrored mesh read back off its faces had vertices in the wrong places. Here the rear uppercut's
    TRUNK AND ARMS are mirrored as joint angles (left for right; a turn about the upright and the forward axes
    reversed) over the guard's own hips and legs -- a left-hand uppercut out of his own stance."""
    moves = bm._load_moves()
    ts, ang, rt = moves["rear_uppercut"]
    names = [str(n).replace("mixamorig:", "") for n in skel["names"]]
    g = bm._pose_dict_to_angles(skel, bm._guard_pose_dict())
    out = np.tile(g, (len(ts), 1, 1)).astype(float)
    flip = np.array((1.0, -1.0, -1.0))
    for i, n in enumerate(names):
        if n in ("Hips",) or "Leg" in n or "Foot" in n or "Toe" in n: continue
        if n.startswith("Left"): src = "Right" + n[4:]
        elif n.startswith("Right"): src = "Left" + n[5:]
        else: src = n
        if src not in names: continue
        j = names.index(src)
        if src == n:                                   # the spine, neck and head: the clip's own turn off the guard, reversed
            out[:, i] = g[i] + (np.asarray(ang)[:, j] - np.asarray(ang)[0, j]) * flip
        else:
            out[:, i] = np.asarray(ang)[:, j] * flip
    moves["lead_uppercut_m"] = (ts, out, np.zeros_like(np.asarray(rt, float)))
    bm.MOVE_POSE["lead_uppercut"] = ("lead_uppercut_m", ("lead", "uppercut"))


# THE STANCE (measured at the joints, 2026-12-06): it stood 0.52 long and 0.18 wide with the pelvis 80% of the way to the
# lead foot and the rear foot off the floor. Searched for a boxer's: 0.42 long, 0.26 wide, the pelvis 58% forward, both
# feet down and the rear heel just light. The four authored clips' legs are moved by the same angles, so a strike stands
# as the guard does.
TUNED = {"LeftUpLeg": [-28, 12, 14], "RightUpLeg": [0, -12, -14], "LeftLeg": [30, 0, 0], "RightLeg": [26, 0, 0], "RightFoot": [-22, 0, 0]}
def stance(skel):
    g_old = bm._guard_pose_dict()
    tuned = dict(g_old); tuned.update({k: list(v) for k, v in TUNED.items()})
    bm._guard_pose_dict = lambda: {k: list(v) for k, v in tuned.items()}
    moves = bm._load_moves()
    names = [str(n).replace("mixamorig:", "") for n in skel["names"]]
    for name, (ts, angles, roots) in list(moves.items()):
        ang = np.array(angles, float)
        for b in TUNED:
            ang[:, names.index(b)] += np.asarray(tuned[b], float) - np.asarray(g_old[b], float)
        moves[name] = (ts, ang, roots)


def hook_in_time(skel):
    """THE LEAD HOOK'S BODY ARRIVES WITH ITS ARM. The clip turns him through the punch late -- its hips and shoulders are
    still wound back at 0.45 of the clip, where the arm lands, and come through by 0.70. The clip's own time is bent so
    its 0.70 falls at 0.46: the turn delivers the hook, and the recovery has the rest."""
    moves = bm._load_moves()
    ts, ang, rt = moves["lead_hook"]; ang, rt, ts = np.asarray(ang, float), np.asarray(rt, float), np.asarray(ts, float)
    def at(u):
        x = np.interp(u, ts, np.arange(len(ts))); i = int(np.floor(x)); j = min(i + 1, len(ts) - 1); f = x - i
        d = (ang[j] - ang[i] + 180.0) % 360.0 - 180.0
        return ang[i] + d * f, rt[i] + (rt[j] - rt[i]) * f
    out_a, out_r = [], []
    for tt in ts:
        u = tt * (0.70 / 0.46) if tt < 0.46 else 0.70 + (tt - 0.46) * (0.30 / 0.54)
        a_, r_ = at(u); out_a.append(a_); out_r.append(r_)
    moves["lead_hook"] = (ts, np.array(out_a), np.array(out_r))


def hip_draw():
    """THE DRAW IS FROM THE HIP (the player: "would be cool if the gun was on hip and reaches for it and returns it
    back"). The generator's draw began with both hands gathered low before him. Its start is now the holster on his right
    hip for the gun hand, and the chest for the other (where a shooter's support hand waits); its end is at EYE level
    (it was at the chin: he aimed from under his own sight line). Every clip that holds the gun at a height of the
    draw takes its hands from these, so the standing shot, the run's and the strafe's all draw and return the same way."""
    c = bm._SHAPE_CFG["aim"]
    c["gun_ready"] = np.asarray((0.045, -0.215, 0.885))
    c["sup_ready"] = np.asarray((0.170, 0.030, 1.050))
    # THE GRIP (the player: "hand placement on the gun should be realistic"): the gun hand high behind the piece, its arm
    # just short of straight; the support hand WRAPPED round the gun hand's fingers -- a little ahead, to its own side
    # and under it -- not trailing a hand's length behind (it was 8 cm back and 7 to the side: two fists apart)
    c["gun_aim"] = np.asarray((0.565, -0.030, 1.285))
    c["sup_aim"] = c["gun_aim"] + np.asarray((0.012, 0.042, -0.022))
