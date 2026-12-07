"""THE POSES, CORRECTED (a layer over the archive's pose generator; the archive itself is not touched).
Stage 1: the guard's hands, the jab, the cross. The joints are read off markers that ride the bones, so every
correction starts from where the generator really left the body."""
import sys, numpy as np
sys.path.insert(0, "src")
from zeta.virtual import boxer_mesh as bm
import audit2

CTX = {}
ON = {"v": True}

def install(skel, M):
    anat = bm.anatomy(skel)
    nv = anat._node_of_vert
    B = lambda *n: np.isin(nv, [anat.bone(x) for x in n])
    names = anat._names
    arm_all = {s: np.array([names[i].replace("mixamorig:", "").startswith(s) and any(k in names[i] for k in ("Shoulder", "Arm", "Hand")) for i in nv]) for s in ("Left", "Right")}
    head = B("Neck", "Head", "HeadTop_End") | np.array(["Eye" in names[i] for i in nv])
    tw = np.zeros(len(nv)); tw[B("Spine")] = 0.35; tw[B("Spine1")] = 0.7; tw[B("Spine2")] = 1.0; tw[head] = 1.0
    for s in ("Left", "Right"): tw[arm_all[s]] = 1.0
    _names = [str(n).replace("mixamorig:", "") for n in skel["names"]]; _joints = list(skel["joints"])
    def wt_(name):
        k = _joints.index(_names.index(name)); return (np.asarray(skel["W"]) * (np.asarray(skel["J"]) == k)).sum(1)
    P0, _ = audit2.posed(skel, M, lambda: bm._pose_and_skin(bm._guard_pose_dict(), np.zeros(3), None))
    CHIN_Z = float(P0["chin"][2])

    def rotz(Vt, mask_w, pivot, deg):
        for w in np.unique(mask_w[mask_w > 0]):
            m = mask_w == w; th = np.radians(deg * w); c, s = np.cos(th), np.sin(th)
            R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
            Vt[m] = pivot + (Vt[m] - pivot) @ R.T

    def reach(Vt, side, target, pole, most=0.985):
        a = anat.arm(side)
        S_, E_, Wr = Vt[M[side + "shoulder"]].copy(), Vt[M[side + "elbow"]].copy(), Vt[M[side + "wrist"]].copy()
        u, f = np.linalg.norm(E_ - S_), np.linalg.norm(Wr - E_)
        to = target - S_; d = np.linalg.norm(to)
        if d > most * (u + f): target = S_ + to / d * most * (u + f)            # (never locked out: about 170 degrees)
        nE, nW = bm._two_bone_ik(S_, E_, Wr, target, pole)
        seg0, seg1 = a.upper_arm, a.forearm | a.hand
        Vt[seg0] = bm._swing(Vt[seg0], S_, E_, S_, nE)
        Vt[seg1] = bm._swing(Vt[seg1], E_, Wr, nE, nW)

    def sstep(u): u = float(np.clip(u, 0, 1)); return u * u * (3 - 2 * u)

    def guard_tgt(Vt, side):
        chin = Vt[M["chin"]]
        if side == "Left":  return chin + np.array((0.20, 0.07, -0.02)), np.array((0.15, 0.30, -1.0))     # the lead hand: out before the cheek
        return chin + np.array((0.075, -0.085, -0.035)), np.array((0.10, -0.25, -1.0))                     # the rear hand: on the jaw

    legm = {}
    for s in ("Left", "Right"):
        foot = B(s + "Foot", s + "ToeBase", s + "Toe_End"); thigh = B(s + "UpLeg"); shin = B(s + "Leg")
        legm[s] = (thigh, shin, foot)
    legs_all = np.zeros(len(nv), bool)
    for s in legm: legs_all |= legm[s][0] | legm[s][1] | legm[s][2]
    upper = ~legs_all

    # WHAT EACH STRIKE'S BODY DOES UNDER THE ARM (degrees and units of his own size; his height is about 1.35):
    #   hips    the pelvis's turn (+ takes his left side back: the rear hip through), begun before the shoulders'
    #   trunk   the waist-to-shoulders' turn over the hips'
    #   pel     the pelvis's move: forward (weight to the lead leg), sideways, down
    #   dip     a drop and rise before the drive (the uppercut's load)
    #   pivot   a foot turned on its ball, heel out, and lifted: (side, degrees, lift)
    #   step    the lead foot's small step in with the jab
    KIN = {
        "jab":           dict(hips=-8.0, trunk=-20.0, pel=(0.050, 0.0, 0.0), step=0.030, pivot=("Right", 4.0, 0.030)),
        "cross":         dict(hips=16.0, trunk=8.0, pel=(0.090, -0.090, -0.012), pivot=("Right", 10.0, 0.060)),
        "lead_hook":     dict(hips=-16.0, trunk=-14.0, pel=(-0.015, 0.0, -0.010), pivot=("Left", -28.0, 0.020)),
        "rear_hook":     dict(hips=8.0, trunk=0.0, pel=(0.060, -0.070, -0.010), pivot=("Right", 6.0, 0.050)),
        "rear_uppercut": dict(hips=12.0, trunk=0.0, pel=(0.020, 0.0, 0.012), dip=0.050, pivot=("Right", 18.0, 0.020)),
        "lead_uppercut": dict(hips=-10.0, trunk=-8.0, pel=(0.010, 0.0, 0.012), dip=0.050, pivot=("Left", -14.0, 0.015)),
    }

    def body_drive(Vt, name, t, s_arm):
        """the pelvis turns and moves; the feet stay planted (or pivot); the legs are solved between them"""
        k = KIN[name]
        s_h = sstep((t - 0.02) / 0.18) if t < 0.62 else s_arm                   # the hips go first
        s_t = sstep((t - 0.06) / 0.20) if t < 0.62 else s_arm                   # then the shoulders
        dipw = 0.0
        if "dip" in k:
            dipw = sstep(t / 0.20) if t < 0.20 else 1.0 - sstep((t - 0.20) / 0.16)
            s_h = sstep((t - 0.18) / 0.20) if t < 0.62 else s_arm               # (an uppercut drives out of its dip)
            s_t = s_h
        J = {s: (Vt[M[s + "hip"]].copy(), Vt[M[s + "knee"]].copy(), Vt[M[s + "ankle"]].copy(), Vt[M[s + "toe"]].copy()) for s in ("Left", "Right")}
        pel = Vt[M["pelvis"]].copy()
        th = np.radians(k["hips"] * s_h); c, sn = np.cos(th), np.sin(th)
        R = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1.0]])
        move = np.array(k["pel"]) * s_h + np.array((0.0, 0.0, -k.get("dip", 0.0) * dipw))
        xf = lambda P: pel + (P - pel) @ R.T + move
        Vt[upper] = xf(Vt[upper])
        for s in ("Left", "Right"):
            H0, K0, A0, T0 = J[s]
            thigh, shin, foot = legm[s]
            H1 = xf(H0)
            # the foot: where it was; or turned on its ball and lifted; or stepped
            Rf, lift, stp = np.eye(3), np.zeros(3), np.zeros(3)
            if "pivot" in k and k["pivot"][0] == s:
                ph = np.radians(k["pivot"][1] * s_h); cf, sf = np.cos(ph), np.sin(ph)
                Rf = np.array([[cf, -sf, 0], [sf, cf, 0], [0, 0, 1.0]])
            if "step" in k and s == "Left":
                stp = np.array((k["step"] * s_arm, 0.0, 0.0))
            footx = lambda P: T0 + (P - T0) @ Rf.T + stp
            A1 = footx(A0)
            if "pivot" in k and k["pivot"][0] == s:                             # the heel rises about the ball: the ankle with it
                A1 = A1 + np.array((0.0, 0.0, k["pivot"][2] * s_h))
            pole = K0 - (H0 + A0) / 2
            nK, nA = bm._two_bone_ik(H1, H1 + (K0 - H0), H1 + (A0 - H0), A1, pole)       # (the leg's own lengths: its joints carried with the hip)
            Vt[thigh] = bm._swing(Vt[thigh], H0, K0, H1, nK)
            Vt[shin] = bm._swing(Vt[shin], K0, A0, nK, nA)
            fv = footx(Vt[foot]); heel = Vt[M[s + "heel"]].copy()
            if "pivot" in k and k["pivot"][0] == s:                             # the foot tips onto its ball
                d = fv - footx(T0); L = np.linalg.norm((footx(heel) - footx(T0))[:2]) + 1e-9
                fv[:, 2] += k["pivot"][2] * s_h * np.clip(np.linalg.norm(d[:, :2], axis=1) / L, 0, 1.3)
            Vt[foot] = fv + (nA - A1)
        return s_t

    def sink(Vt, move):
        """the whole body above the legs moves by the given offset; the feet stay where they are and the legs are solved between"""
        J = {s: (Vt[M[s + "hip"]].copy(), Vt[M[s + "knee"]].copy(), Vt[M[s + "ankle"]].copy()) for s in ("Left", "Right")}
        Vt[upper] += move
        for s in ("Left", "Right"):
            H0, K0, A0 = J[s]; thigh, shin, foot = legm[s]
            nK, nA = bm._two_bone_ik(H0 + move, K0 + move, A0 + move, A0, K0 - (H0 + A0) / 2)       # (the leg's own lengths)
            Vt[thigh] = bm._swing(Vt[thigh], H0, K0, H0 + move, nK)
            Vt[shin] = bm._swing(Vt[shin], K0, A0, nK, nA)
            Vt[foot] += nA - A0

    # A SLIP IS IN THE LEGS: the dodges folded him at the waist over straight knees. The pelvis goes with the head -- down
    # for the duck, back onto the rear leg for the pull, to the side for a slip -- and the knees take it.
    DODGE = {"fwd": (0.02, 0.0, -0.09), "back": (-0.055, 0.0, -0.04), "left": (0.0, -0.06, -0.045), "right": (0.0, 0.06, -0.045)}      # (each with the way its head already goes)

    # THE SHOULDER STAYS WRAPPED ROUND ITS JOINT (the player: "make sure the shoulders look good when shooting"). The
    # generator swings the whole upper arm as one stiff piece, so with the arms brought forward the deltoid left the
    # shoulder line and the sleeve pinched. The arm's first three rings are set between where the CHEST would carry
    # them and where the ARM swung them: the cap mostly the chest's, the deltoid's peak mostly the arm's.
    bindV = np.asarray(skel["V"], float)
    def chest_frame(L, R_, Cc):
        o = (L + R_) / 2; x = L - R_; sc = np.linalg.norm(x); x = x / sc
        y = Cc - o; y = y - x * (y @ x); y = y / (np.linalg.norm(y) + 1e-9); z = np.cross(x, y)
        return o, np.stack([x, y, z], 1), sc
    o0, B0, s0 = chest_frame(bindV[M["Leftsh_trunk"]], bindV[M["Rightsh_trunk"]], bindV[M["chest"]])
    SHO = []; SHJ = {}
    nbody_ = min(M.values())
    for s in ("Left", "Right"):
        wa, wsh = wt_(s + "Arm"), wt_(s + "Shoulder")
        cap = np.where((wsh > 0.3) & (wa > 0.5) & (np.arange(len(wa)) < nbody_))[0]
        r2 = np.where((wsh > 0.1) & (wsh < 0.3) & (wa > 0.7) & (np.arange(len(wa)) < nbody_))[0]
        if len(cap) and len(r2):
            r3 = np.arange(r2.max() + 1, r2.max() + 1 + len(r2))
            for idx, alpha in ((cap, 0.25), (r2, 0.55), (r3, 0.88)):
                SHO.append((idx, alpha, (bindV[idx] - o0) @ B0 / s0, s))
            SHJ[s] = (bindV[M[s + "shoulder"]] - o0) @ B0 / s0
    def _rot_pow(R, alpha):
        """the rotation R, taken a share alpha of its angle about its own axis"""
        c = np.clip((np.trace(R) - 1) / 2, -1, 1); ang = np.arccos(c)
        if ang < 1e-6: return np.eye(3)
        ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(ang) + 1e-12)
        ax /= np.linalg.norm(ax) + 1e-12; th = ang * alpha
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * (K @ K)

    def shoulders(Vt):
        """each ring TURNED a share of the way from the chest's carriage to the arm's, about the shoulder joint -- turned,
        not slid: a ring set halfway between two far-apart places collapses (the sleeve pinched shut on the arm that
        reaches across to the gun)"""
        if not SHO: return
        o, Bm, sc = chest_frame(Vt[M["Leftsh_trunk"]], Vt[M["Rightsh_trunk"]], Vt[M["chest"]])
        for idx, alpha, loc, side in SHO:
            pa = o + (loc * sc) @ Bm.T                       # where the chest alone would carry the ring
            ps = Vt[idx]                                     # where the arm swung it
            Sa = o + (SHJ[side] * sc) @ Bm.T; Ss = Vt[M[side + "shoulder"]]
            A, Bq = pa - Sa, ps - Ss
            H_ = A.T @ Bq; U, _, Vh = np.linalg.svd(H_); d_ = np.sign(np.linalg.det(Vh.T @ U.T))
            R = Vh.T @ np.diag([1, 1, d_]) @ U.T             # the turn that takes the chest's ring onto the arm's
            Vt[idx] = (Sa + (Ss - Sa) * alpha) + A @ _rot_pow(R, alpha).T

    def ends_w(t):                                       # 1 at a clip's two ends, 0 through its middle
        return 1.0 - min(sstep(t / 0.125), sstep((1.0 - t) / 0.10))

    def to_guard(Vt, w):
        """both hands eased toward the guard's, by w (from wherever the clip has them)"""
        for side in ("Left", "Right"):
            g, gp = guard_tgt(Vt, side)
            S_, E_, Wr = Vt[M[side + "shoulder"]], Vt[M[side + "elbow"]], Vt[M[side + "wrist"]]
            cp = E_ - (S_ + Wr) / 2
            reach(Vt, side, Wr + (g - Wr) * w, cp / (np.linalg.norm(cp) + 1e-9) * (1 - w) + gp / np.linalg.norm(gp) * w, most=1.0)

    AIM_TURN = -24.0
    GUARD_V = {}
    def fix(Vt):
        if not ON["v"] or not CTX: return
        kind, t = CTX.get("kind"), CTX.get("t", 0.0)
        if kind == "guard":
            w = CTX.get("w", 1.0)
            if CTX.get("dodge"):
                dn, dw = CTX["dodge"]; sink(Vt, np.array(DODGE[dn]) * dw)
            if w > 0.01: to_guard(Vt, w)
            if w >= 1.0 and CTX.get("plain") and "V" not in GUARD_V: GUARD_V["V"] = Vt.copy()
            return
        name = CTX.get("name")
        if kind == "move" and CTX.get("aim"):             # THE AIM: both shoulders roll forward and up behind the piece
            w_, r_ = bm._draw_phase(t)
            # (the player, 2026-12-06: "the left shoulder looks dislocated when shooting". The support arm was dragged
            #  across a square chest and its whole shoulder slid 4 cm forward off the trunk to get there. A shooter BLADES:
            #  the trunk turns its left side toward the piece, so the left arm reaches without leaving its socket; the
            #  head stays on the sights; both hands are put back where the draw had them.)
            a_ = w_ * r_
            if a_ > 0.01:
                Wl, Wr_ = Vt[M["Leftwrist"]].copy(), Vt[M["Rightwrist"]].copy()
                pel_ = Vt[M["pelvis"]].copy()
                rotz(Vt, tw * upper, pel_, AIM_TURN * a_)
                rotz(Vt, head.astype(float), Vt[head].mean(0), -0.9 * AIM_TURN * a_)
                for side, roll in (("Left", (0.012, 0.0, 0.010)), ("Right", (0.020, 0.0, 0.012))):
                    Vt[arm_all[side]] += np.array(roll) * a_
                reach(Vt, "Left", Wl, np.array((0.05, 0.45, -1.0)), most=0.97)
                reach(Vt, "Right", Wr_, np.array((0.05, -0.35, -1.0)), most=0.985)
        if kind == "move" and name not in KIN:            # (the haymaker, the body shots: their two ends come to the guard)
            w = ends_w(t)
            if w > 0.01: to_guard(Vt, w)
            return
        if kind in ("jab", "cross"): name = kind
        k = KIN[name]
        upper_cut = "uppercut" in name
        if kind in ("jab", "cross"):
            s_arm = bm._ext_ramp(t, retract="snap" if kind == "jab" else "quick")
        else:
            s_arm = bm._ext_ramp(t, retract="quick")
        s_t = body_drive(Vt, name, t, s_arm)
        pel = Vt[M["pelvis"]].copy()
        turn = k["trunk"] * s_t
        if turn:
            rotz(Vt, tw * upper, pel, turn)
        hturn = turn + k["hips"] * (s_t if not upper_cut else s_t)
        neck = Vt[head].mean(0)
        rotz(Vt, head.astype(float), neck, -0.8 * hturn)                          # his eyes stay on the target
        side = "Left" if name in ("jab", "lead_hook", "lead_uppercut") else "Right"
        other = "Right" if side == "Left" else "Left"
        if kind in ("jab", "cross"):
            Vt[arm_all[side]] += np.array((0.02, 0.0, 0.035)) * s_arm             # the shoulder rolls up to the jaw
            g, gp = guard_tgt(Vt, side)
            st = np.array((0.95, 0.0, CHIN_Z + 0.01))                             # straight down the centre line, chin high
            sp = np.array((0.0, 0.55 if side == "Left" else -0.55, -1.0))        # the elbow under and a little out: it turns over at the end
            reach(Vt, side, g + (st - g) * s_arm, gp + (sp - gp) * s_arm, most=0.985 if s_arm > 0.5 else 1.0)
        elif upper_cut:
            # THE UPPERCUT'S ARM: the hand drops close to the body as he dips, then drives UP the centre line to the chin,
            # the elbow under it and bent near square all the way (it was thrown past his own head, the arm opening)
            g, gp = guard_tgt(Vt, side)
            sgn = 1.0 if side == "Left" else -1.0
            sh = Vt[M[side + "shoulder"]]
            load = sh + np.array((0.13, -0.03 * sgn, -0.27))
            hit = np.array((Vt[M["chin"]][0] + 0.17, 0.02 * sgn, CHIN_Z + 0.03))
            a_ = sstep((t - 0.06) / 0.16); b_ = sstep((t - 0.24) / 0.16)
            back = 1.0 if t < 0.56 else 1.0 - sstep((t - 0.56) / 0.32)
            tgt = g + (load - g) * a_; tgt = tgt + (hit - tgt) * b_; tgt = g + (tgt - g) * back
            pole = np.array((-0.25, 0.30 * sgn, -1.0))
            reach(Vt, side, tgt, gp + (pole - gp) * max(a_, 0.0) * back, most=1.0)
        else:                                              # the hooks: the generator's own arm; its ends to the guard
            w = ends_w(t)
            if w > 0.01:
                g, gp = guard_tgt(Vt, side); S_, E_, Wr = Vt[M[side + "shoulder"]], Vt[M[side + "elbow"]], Vt[M[side + "wrist"]]
                cp = E_ - (S_ + Wr) / 2
                reach(Vt, side, Wr + (g - Wr) * w, cp / (np.linalg.norm(cp) + 1e-9) * (1 - w) + gp / np.linalg.norm(gp) * w, most=1.0)
        # the other hand: home on the jaw through every strike
        g, gp = guard_tgt(Vt, other)
        if other == "Left":
            chin = Vt[M["chin"]]; home = chin + np.array((0.07, 0.08, -0.03)); g = g + (home - g) * s_arm
        reach(Vt, other, g, gp, most=1.0)

    rp, pm, ps = bm._reproportion, bm.pose_mesh, bm._pose_and_skin
    def reproportion(Vt, sk_):
        fix(Vt); shoulders(Vt); rp(Vt, sk_)
    def pose_mesh(move_name, t, shape="auto", chained=False, lean=None):
        CTX.clear()
        if isinstance(shape, tuple) and len(shape) >= 2 and shape[1] == "straight":
            CTX.update(kind="jab" if shape[0] == "lead" else "cross", t=float(t))
        elif isinstance(shape, tuple) and len(shape) >= 2 and shape[1] in ("hook", "uppercut", "haymaker", "body_lead", "body_rear", "aim"):
            nm = ("lead" if shape[0] == "lead" else "rear") + "_" + shape[1] if shape[1] in ("hook", "uppercut") else None
            CTX.update(kind="move", t=float(t), mirror=("mirror" in shape), name=nm, aim=(shape[1] == "aim"))
        try: return pm(move_name, t, shape=shape, chained=chained, lean=lean)
        finally: CTX.clear()
    GA = bm._guard_pose_dict()
    def pose_and_skin(pose_dict, root_offset, plant=None, repose=None):
        CTX.clear()
        if repose is None:                                   # how near the guard's own arms this pose's are: wholly, partly, not
            c = max(float(np.abs(np.asarray(pose_dict.get(k, (0, 0, 0)), float) - np.asarray(GA[k], float)).max()) for k in ("LeftArm", "RightArm", "LeftForeArm", "RightForeArm"))
            w = sstep((25.0 - c) / 15.0)
            if w > 0 or DG: CTX.update(kind="guard", w=w, plain=(c == 0 and plant is None and not DG))
            if DG: CTX.update(dodge=tuple(DG))
        try: return ps(pose_dict, root_offset, plant, repose)
        finally: CTX.clear()
    DG = []
    dm = bm.dodge_mesh
    def dodge_mesh(t, direction="left"):
        r_ = 0.28; w = sstep(t / r_) if t < r_ else sstep((1.0 - t) / r_) if t > 1.0 - r_ else 1.0
        DG[:] = [direction, w]
        try: return dm(t, direction)
        finally: DG[:] = []
    bm.dodge_mesh = dodge_mesh
    bm._reproportion, bm.pose_mesh, bm._pose_and_skin = reproportion, pose_mesh, pose_and_skin
    audit2_posed = audit2.posed
    def posed(skel_, M_, fn):                    # (the audit's tap must sit after the fix)
        got = {}
        def tap(Vt, sk_):
            fix(Vt); shoulders(Vt); rp(Vt, sk_); got["V"] = Vt.copy()
        bm._reproportion = tap
        try: fn()
        finally: bm._reproportion = reproportion
        Vt = got["V"]; return {k: Vt[i] for k, i in M_.items()}, Vt
    audit2.posed = posed

if __name__ == "__main__":
    tier = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "ref" else None
    skel, M = audit2.load(tier)
    install(skel, M)
    audit2.report(skel, M, "corrected: guard, jab, cross")
