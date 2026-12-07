"""THE RUN, REBUILT ON THE GROUND IT COVERS (the player, 2026-12-06: "the running still feels a bit arcady"; the tank and
the boxer he feels "the weight" of). Measured on the baked stride: no flight (a foot always down, both for six poses of
sixteen); the planted foot went 0.64 of a unit back under him while the cart moved him 5 units a cycle -- it skated;
and he was LOWEST in a split lunge, highest over the standing leg. Here the legs are solved again, pose by pose:

  the planted foot goes back under him at exactly the ground's pace (5 units a cycle: 0.3125 a pose), three poses a
    step -- so it does not slide;
  between steps both feet are off the floor (five poses of eight: a sprint's bound);
  the pelvis is LOWEST over the planted foot (the leg takes his weight) and rises through the flight;
  the swinging leg folds heel-to-seat, drives the knee through, reaches, and comes back to the floor under him.

His trunk, lean and arms are the clip's own. Works on the baked vertices: the joints are the markers'."""
import json, pathlib, numpy as np

CYCLE_UNITS = 5.0                      # the cart's ground a cycle: 16 poses / RUN_STRIDE (3.2 poses a unit)
STANCE = 3                             # poses a foot is down, of the step's eight
BALL_MID = 0.02                        # where the planted foot's BALL is at the stance's middle (ahead of the hips)
BALL_F, ANKLE_UP = 0.13, 0.085         # the ball ahead of the ankle; the ankle over the sole (the shoe's own)
PELVIS_LOW, PELVIS_RISE = 0.825, 0.070 # (thigh and shin are 0.366 each; the hip is 0.054 under the pelvis: a knee at about 143 degrees over the foot)
#        share of the swing, the ankle ahead of the hips, the ankle's height, the foot's pitch (+ heel up)
SWING = [(0.16, -0.50, 0.40, 75.0), (0.36, -0.22, 0.52, 58.0), (0.56, 0.12, 0.46, 10.0), (0.76, 0.32, 0.31, -10.0), (0.92, 0.26, 0.17, -4.0)]

def _rot_between(a, b):
    a = a / (np.linalg.norm(a) + 1e-12); b = b / (np.linalg.norm(b) + 1e-12)
    v = np.cross(a, b); c = float(a @ b); s = np.linalg.norm(v)
    if s < 1e-9: return np.eye(3) if c > 0 else -np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * ((1 - c) / (s * s))

def _swing(P, j0, d0, j1, d1):
    return j1 + (P - j0) @ _rot_between(d0 - j0, d1 - j1).T

def _ik(root, up, fo, target, pole):
    """a two-bone limb of lengths up and fo from root to target, its middle joint folded toward pole"""
    to = target - root; d = float(np.clip(np.linalg.norm(to), abs(up - fo) + 1e-4, (up + fo) * 0.995))
    ax = to / (np.linalg.norm(to) + 1e-12); along = (d * d + up * up - fo * fo) / (2 * d); h = np.sqrt(max(0.0, up * up - along * along))
    pp = pole - ax * float(pole @ ax); pp /= np.linalg.norm(pp) + 1e-12
    return root + along * ax + h * pp, root + d * ax

class Run:
    def __init__(self, tier_path, skel_path, markers_path):
        t = np.load(tier_path); sk = np.load(skel_path); info = json.loads(pathlib.Path(markers_path).read_text())
        self.M = info["markers"]; nb = info["n_body"]
        names = [str(n).replace("mixamorig:", "") for n in sk["names"]]; joints = list(sk["joints"])
        nvert = max(self.M.values()) + 1
        J = np.zeros((nvert, 4), int); W = np.zeros((nvert, 4)); J[:nb], W[:nb] = t["J"], t["W"]
        dom = np.array([names[joints[j]] for j in J[np.arange(nvert), W.argmax(1)]], dtype=object)
        for k, i in self.M.items():                      # (a marker rides the bone it was put on)
            side = "Left" if k.startswith("Left") else "Right" if k.startswith("Right") else ""
            part = k[len(side):]
            dom[i] = {"hip": side + "UpLeg", "knee": side + "Leg", "ankle": side + "Foot", "heel": side + "Foot", "toe": side + "Foot"}.get(part, "Hips" if part in ("pelvis",) else "Spine2")
        self.dom = dom; self.nb = nb
        self.leg = {}
        for s in ("Left", "Right"):
            self.leg[s] = (dom == s + "UpLeg", dom == s + "Leg", np.isin(dom, [s + "Foot", s + "ToeBase", s + "Toe_End"]))
        self.legs = np.zeros(nvert, bool)
        for s in self.leg: self.legs |= self.leg[s][0] | self.leg[s][1] | self.leg[s][2]

    @staticmethod
    def _stance(w):
        """planted: the BALL goes back at the ground's pace; the foot lands toe a little up, rolls flat, and leaves heel up
        about the ball -- so the ankle rises and the leg can stay on it as the hips go on"""
        half = STANCE / 2.0 / 16.0
        ball = BALL_MID - w * CYCLE_UNITS
        pitch = 42.0 * max(0.0, w / half) ** 1.5                 # (it lands flat, on the ball's side of the foot, as a sprinter's does)
        th = np.radians(pitch)
        return ball - BALL_F * np.cos(th) + ANKLE_UP * np.sin(th), BALL_F * np.sin(th) + ANKLE_UP * np.cos(th), pitch

    def foot_at(self, u):
        """a foot's ankle (ahead of the hips, over the floor) and pitch, at phase u of ITS cycle (0: the stance's middle)"""
        half = STANCE / 2.0 / 16.0
        w = (u + 0.5) % 1.0 - 0.5
        if abs(w) <= half + 1e-9:
            return self._stance(w)
        s = (w - half) / (1.0 - 2 * half) if w > 0 else (w + 1.0 - half) / (1.0 - 2 * half)
        k = np.array([(0.0,) + self._stance(half)] + SWING + [(1.0,) + self._stance(-half)])
        return float(np.interp(s, k[:, 0], k[:, 1])), float(np.interp(s, k[:, 0], k[:, 2])), float(np.interp(s, k[:, 0], k[:, 3]))

    def block(self, V):
        """one stride of sixteen poses, its legs solved again"""
        V = V.astype(float).copy(); M = self.M
        # each foot's own shape, from the pose of this stride where it stands flattest
        ref = {}
        for s in ("Left", "Right"):
            flat = int(np.argmin([abs(v[M[s + "heel"]][2] - v[M[s + "toe"]][2]) + 5 * min(v[M[s + "heel"]][2], v[M[s + "toe"]][2]) for v in V]))
            v = V[flat]; ank = v[M[s + "ankle"]].copy(); foot = self.leg[s][2]
            fwd = v[M[s + "toe"]] - v[M[s + "heel"]]; yaw = np.arctan2(fwd[1], fwd[0]); c, sn = np.cos(-yaw), np.sin(-yaw)
            Rz = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1.0]])
            ref[s] = ((v[foot] - ank) @ Rz.T, ank[2], ank[1] - v[M["pelvis"]][1])     # (its vertices about the ankle, squared to his heading; its standing height; its side)
        for i in range(len(V)):
            v = V[i]; ph = i / 16.0
            pel = v[M["pelvis"]].copy()
            zp = PELVIS_LOW + PELVIS_RISE * np.sin(np.pi * 2 * ph) ** 2
            dz = np.array((0.0, 0.0, zp - pel[2]))
            J = {s: (v[M[s + "hip"]].copy(), v[M[s + "knee"]].copy(), v[M[s + "ankle"]].copy()) for s in ("Left", "Right")}
            v[~self.legs] += dz
            for s, off in (("Left", 0.0), ("Right", 0.5)):
                thigh, shin, foot = self.leg[s]; H0, K0, A0 = J[s]; H1 = H0 + dz
                x, az, pitch = self.foot_at(ph - off)
                shape, stand_z, side = ref[s]
                A1 = np.array((pel[0] + x, pel[1] + side, az))
                nK, nA = _ik(H1, np.linalg.norm(K0 - H0), np.linalg.norm(A0 - K0), A1, np.array((1.0, 0.04 * (1 if s == "Left" else -1), 0.15)))
                v[thigh] = _swing(v[thigh], H0, K0, H1, nK)
                v[shin] = _swing(v[shin], K0, A0, nK, nA)
                th = np.radians(pitch); c, sn = np.cos(th), np.sin(th)
                Ry = np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]])                  # (+: the heel up, the toe down)
                v[foot] = nA + shape @ Ry.T
        return V


    # ---- THE PARKOUR RUN (the player, 2026-12-06, of the rebuilt stride above: "the lamest dorkiest ... it should feel like
    # he's a parkourist not a man with a broom up his butt"). The solved legs are dropped: the stride's own low, long legs
    # are kept as baked, and what was stiff -- the upright trunk, the arms held, the square shoulders -- is what moves:
    #   he LEANS into it from the hips, the head kept up to look where he goes;
    #   the shoulders turn against the hips, each step;
    #   the arms pump -- their own swing, made larger;
    #   and the split, where both legs are long, is carried off the floor (half of the old drop into it is taken out).
    # (the player, of the first: "a nerdy naruto run but his arms are dweebly close to his body ... think like american
    #  football and track and field": he stands TALLER in it, and the arms are a sprinter's, made here and not the clip's:
    #  the elbow near square, the hand driven from behind the hip up to the chin, each arm with the other side's leg,
    #  and the elbows held off the ribs)
    LEAN, HEAD_UP, TWIST, PUMP, BOB = 11.0, 6.0, 9.0, 1.0, 0.5
    ARM_BACK, ARM_FWD, ELBOW_BACK, ELBOW_FWD, ARM_OUT, HAND_IN = -62.0, 42.0, 118.0, 78.0, 0.20, 0.16

    def parkour(self, V, arms=True):
        V = V.astype(float).copy(); M = self.M; dom = self.dom; n = len(V)
        def has(*parts): return np.array([any(q in str(d) for q in parts) for d in dom])
        head = has("Head", "Neck"); legs = self.legs
        arm = {s: np.array([str(d).startswith(s) and any(q in str(d) for q in ("Arm", "Hand")) for d in dom]) for s in ("Left", "Right")}
        mk = np.zeros(len(dom), bool); mk[list(M.values())] = True
        upper = ~legs
        sr = np.sign(np.mean([v[M["Righthip"]][1] - v[M["pelvis"]][1] for v in V]))
        lead = np.array([v[M["Leftankle"]][0] - v[M["Rightankle"]][0] for v in V]); lead = lead / (np.abs(lead).max() + 1e-9)
        pz = np.array([v[M["pelvis"]][2] for v in V]); top = pz.max()
        def Ry(deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])     # (+: the top goes forward)
        def Rz(deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        # the arms' own swing, about each shoulder: the upper arm's pitch each pose, against its mean over the stride
        sh, pit = {}, {}
        for s in ("Left", "Right"):
            up = np.array([str(d) == s + "Arm" for d in dom]) & ~mk
            hi = [v[up][np.argsort(v[up][:, 2])[-max(3, up.sum() // 5):]].mean(0) for v in V]          # (the shoulder: the top of the upper arm)
            cen = [v[arm[s] & ~mk].mean(0) for v in V]
            sh[s] = hi; a = np.array([np.degrees(np.arctan2(c[0] - h[0], h[2] - c[2])) for c, h in zip(cen, hi)]); pit[s] = a - a.mean()
        for i in range(n):
            v = V[i]; pel = v[M["pelvis"]].copy()
            held = None if arms else {s: v[M[s + "wrist"]].copy() for s in ("Left", "Right")}     # (the gun's hold: its hands' places)
            if arms:
                for s in ("Left", "Right"):
                    a = float(np.sin(lead[i] * np.pi / 2)) * (1.0 if s == "Right" else -1.0)       # (+1: this arm is forward -- with the other leg)
                    side = sr if s == "Right" else -sr
                    S0, E0, W0 = v[M[s + "shoulder"]].copy(), v[M[s + "elbow"]].copy(), v[M[s + "wrist"]].copy()
                    k = (a + 1) / 2
                    phi = np.radians(self.ARM_BACK + (self.ARM_FWD - self.ARM_BACK) * k)
                    psi = phi + np.radians(180.0 - (self.ELBOW_BACK + (self.ELBOW_FWD - self.ELBOW_BACK) * k))
                    u = np.array((np.sin(phi), side * self.ARM_OUT, -np.cos(phi))); u /= np.linalg.norm(u)
                    f = np.array((np.sin(psi), -side * self.HAND_IN * k, -np.cos(psi))); f /= np.linalg.norm(f)
                    E1 = S0 + u * np.linalg.norm(E0 - S0); W1 = E1 + f * np.linalg.norm(W0 - E0)
                    upm = np.array([str(d) == s + "Arm" for d in dom]); lo = arm[s] & ~upm
                    v[upm] = _swing(v[upm], S0, E0, S0, E1)
                    v[lo] = _swing(v[lo], E0, W0, E1, W1)
            w = np.clip((v[:, 2] - pel[2] + 0.02) / 0.20, 0.0, 1.0); w = (w * w * (3 - 2 * w)) * upper
            tw = -sr * self.TWIST * lead[i]
            for k in np.where(w > 0)[0]:
                v[k] = pel + (v[k] - pel) @ (Ry(self.LEAN * w[k]) @ Rz(tw * w[k])).T
            if head.any():
                nk = v[head & ~mk]; piv = nk[np.argsort(nk[:, 2])[:max(3, len(nk) // 6)]].mean(0)
                v[head] = piv + (v[head] - piv) @ Ry(-self.HEAD_UP).T
            v[:, 2] += (top - pz[i]) * (1.0 - self.BOB)
            if held is not None:
                # (the player, 2026-12-06: "make sure the gun is not floating but in hand". The cart draws the piece at ONE
                #  place for each height of the draw; the lean and the shoulders' turn carried his hands off it -- up to
                #  9 cm round the stride. His hands are put back where the hold had them: the trunk leans, the arms give.)
                for s in ("Right", "Left"):
                    S0, E0, W0 = v[M[s + "shoulder"]].copy(), v[M[s + "elbow"]].copy(), v[M[s + "wrist"]].copy()
                    nE, nW = _ik(S0, np.linalg.norm(E0 - S0), np.linalg.norm(W0 - E0), held[s], E0 - (S0 + W0) / 2)
                    upm = np.array([str(d) == s + "Arm" for d in dom]); lo = arm[s] & ~upm
                    v[upm] = _swing(v[upm], S0, E0, S0, nE)
                    v[lo] = _swing(v[lo], E0, W0, nE, nW)
        return V


    # ---- THE IDLE HAS A BEAT (the player, 2026-12-06: "it just needs some sexiness when he moves maybe having an idle
    # animation where he looks cocky and following a beat ... dance fighting you would do at a metalcore concert").
    # The guard's loop (60 poses, shown two frames each: two seconds) is given FOUR beats: he drops into his knees on
    # each and comes up slower than he went down; his hips ride side to side over two beats, the shoulders turning the
    # other way; the head nods on the beat and is carried a little back and to one side -- the chin up. His feet do not
    # move: the legs are solved under the hips. Pose 0 is the guard as it was.
    BEATS, DROP, SWAY, SH_TURN, NOD, CHIN, TILT = 4, 0.045, 0.014, 8.0, 9.0, 5.0, 4.0

    def groove(self, V):
        V = V.astype(float).copy(); M = self.M; dom = self.dom; n = len(V)
        head = np.array([any(q in str(d) for q in ("Head", "Neck")) for d in dom]); upper = ~self.legs
        mk = np.zeros(len(dom), bool); mk[list(M.values())] = True
        def Ry(deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        def Rz(deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        def Rx(deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        for i in range(n):
            v = V[i]; u = (i * self.BEATS / n) % 1.0                    # this beat's own phase
            hit = np.sin(np.pi * min(u / 0.30, 1.0)) if u < 0.30 else 0.0
            down = (u / 0.22) ** 2 if u < 0.22 else (0.5 + 0.5 * np.cos(np.pi * (u - 0.22) / 0.78))   # down fast, up slow
            sw = np.sin(np.pi * 2 * i * (self.BEATS / 2) / n)           # the hips' ride: once in two beats
            J = {s: (v[M[s + "hip"]].copy(), v[M[s + "knee"]].copy(), v[M[s + "ankle"]].copy()) for s in ("Left", "Right")}
            pel = v[M["pelvis"]].copy()
            move = np.array((0.0, self.SWAY * sw, -self.DROP * down))
            v[upper] += move
            w = np.clip((v[:, 2] - (pel[2] + move[2]) + 0.02) / 0.30, 0.0, 1.0) * upper
            tw = -self.SH_TURN * sw; pv = pel + move
            for k in np.where(w > 0)[0]:
                v[k] = pv + (v[k] - pv) @ Rz(tw * w[k]).T
            nk = v[head & ~mk]; piv = nk[np.argsort(nk[:, 2])[:max(3, len(nk) // 6)]].mean(0)
            v[head] = piv + (v[head] - piv) @ (Ry(self.NOD * down - self.CHIN) @ Rx(self.TILT * sw)).T
            for s in ("Left", "Right"):
                thigh, shin, foot = self.leg[s]; H0, K0, A0 = J[s]; H1 = H0 + move
                pole = K0 - (H0 + A0) / 2
                nK, nA = _ik(H1, np.linalg.norm(K0 - H0), np.linalg.norm(A0 - K0), A0, pole)
                v[thigh] = _swing(v[thigh], H0, K0, H1, nK)
                v[shin] = _swing(v[shin], K0, A0, nK, nA)
                v[foot] += nA - A0
        return V

    # ---- THE FLIP'S KICK IS A DROP KICK (the player, 2026-12-06: "the boxing flip special kick needs to look like a drop
    # kick"). It sat him up in the air with his legs hung forty degrees below level. He is laid BACK about his hips --
    # the legs come up level and go out together, heels first, the trunk near flat behind them -- and his head is
    # brought up to look down his own legs at what he hits.
    LAY, BACK, LOOK, TOGETHER = (-10.0, -24.0, -30.0, -30.0), (-10.0, -30.0, -42.0, -42.0), 34.0, 0.55     # (the legs to level; the trunk laid back further, opening the hips)

    def dropkick(self, V):
        V = V.astype(float).copy(); M = self.M; dom = self.dom
        head = np.array([any(q in str(d) for q in ("Head", "Neck")) for d in dom])
        mk = np.zeros(len(dom), bool); mk[list(M.values())] = True
        def Ry(deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        for i in range(len(V)):
            v = V[i]; pel = v[M["pelvis"]].copy(); lay = self.LAY[min(i, len(self.LAY) - 1)]
            sh = abs(lay) / 30.0
            v[self.legs, 1] = pel[1] + (v[self.legs, 1] - pel[1]) * (1.0 - (1.0 - self.TOGETHER) * sh) + 0.0
            v[:] = pel + (v - pel) @ Ry(lay).T
            up = ~self.legs; v[up] = pel + (v[up] - pel) @ Ry(self.BACK[min(i, len(self.BACK) - 1)]).T
            nk = v[head & ~mk]; piv = nk[np.argsort((nk - pel) @ (v[M["chest"]] - pel))[:max(3, len(nk) // 6)]].mean(0)
            v[head] = piv + (v[head] - piv) @ Ry(self.LOOK * sh).T
            # (the player, of the first: "should look more natural": it was a plank with its arms hung under it. The arms
            #  are THROWN -- out wide and back, the elbows soft, as a body does to stay level in the air; and he is rolled
            #  a little onto his left hip, the right foot leading, as a drop kick is thrown)
            sr = np.sign(v[M["Righthip"]][1] - v[M["pelvis"]][1])
            for s, out_, back_, up_ in (("Left", 0.36, -0.20, 0.10), ("Right", 0.40, -0.10, 0.22)):
                side = sr if s == "Right" else -sr
                S0, E0, W0 = v[M[s + "shoulder"]].copy(), v[M[s + "elbow"]].copy(), v[M[s + "wrist"]].copy()
                tgt = W0 + (S0 + np.array((back_, side * out_, up_)) - W0) * sh
                nE, nW = _ik(S0, np.linalg.norm(E0 - S0), np.linalg.norm(W0 - E0), tgt, np.array((-0.3, side * 0.2, -1.0)))
                upm = np.array([str(d) == s + "Arm" for d in dom]); lo = np.array([str(d).startswith(s) and any(q in str(d) for q in ("ForeArm", "Hand")) for d in dom])
                v[upm] = _swing(v[upm], S0, E0, S0, nE)
                v[lo] = _swing(v[lo], E0, W0, nE, nW)
            th = np.radians(self.ROLL * sh * sr); c, s_ = np.cos(th), np.sin(th)
            Rx = np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]])
            v[:] = pel + (v - pel) @ Rx.T
            lead = self.leg["Right"][0] | self.leg["Right"][1] | self.leg["Right"][2]
            v[lead, 0] += 0.05 * sh; v[lead, 2] += 0.03 * sh           # (the right foot a little ahead and above the left)
        return V

    ROLL = 20.0

    # ---- THE BOXER'S STRAFE IS A SKIP (the player, 2026-12-06: "the boxing strafe should feel more like a cocky jumpy
    # skip instead of technical boxing"). The four hops kept their feet a finger off the floor under a tall, still guard.
    # Each of the cycle's two steps now LEAVES THE FLOOR -- the whole of him up, the knees tucking under him in the air
    # and giving as he lands; his shoulders dip and roll to the step, the head carried with them, chin up; and his hands
    # ride lower and looser than the guard's, bouncing against the hop.
    HOP, TUCK, GIVE, DIP, SKTW, HANDS, HAND_BOB = 0.110, 0.060, 0.030, 9.0, 8.0, 0.085, 0.040

    # ---- THE BOXER'S STRAFE IS A PROWL (the player, of the skip: "no i hate both, and research by looking up how dante
    # from DMC strafes with a target". What was found: locked on, Dante's movement is made in relation to the target and
    # "he will only walk" -- he does not hop; the quickness is in his rolls and jumps, which are other moves. He walks
    # round what he has chosen, facing it, unhurried.) So: NO HOP. The hops' own steps are kept, and over them he stands
    # TALLER (the knees less bent), his chest open and back a little, chin up; the lead hand hangs loose by his hip and
    # the rear rides low at his ribs; the shoulders roll, slow, once a cycle, to the step.
    TALL, OPEN, P_DIP, P_TW, LEAD_DOWN, REAR_DOWN = 0.035, -7.0, 5.0, 7.0, 0.36, 0.17

    def prowl(self, V):
        V = V.astype(float).copy(); M = self.M; dom = self.dom; n = len(V)
        head = np.array([any(q in str(d) for q in ("Head", "Neck")) for d in dom]); upper = ~self.legs
        mk = np.zeros(len(dom), bool); mk[list(M.values())] = True
        sr = np.sign(np.mean([v[M["Righthip"]][1] - v[M["pelvis"]][1] for v in V]))
        def R(axis, deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th)
            return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])}[axis]
        # the hops' own little bounce is taken out: his hips ride level, at their mean height
        pz = np.array([v[M["pelvis"]][2] for v in V]); level = pz.mean()
        for i in range(n):
            v = V[i]; step = np.sin(np.pi * 2 * i / n)
            J = {s: (v[M[s + "hip"]].copy(), v[M[s + "knee"]].copy(), v[M[s + "ankle"]].copy()) for s in ("Left", "Right")}
            pel = v[M["pelvis"]].copy()
            move = np.array((0.0, 0.0, (level - pel[2]) * 0.7 + self.TALL))
            v[upper] += move
            pv = pel + move
            w = np.clip((v[:, 2] - pv[2] + 0.02) / 0.30, 0.0, 1.0) * upper
            for k in np.where(w > 0)[0]:
                v[k] = pv + (v[k] - pv) @ (R("y", self.OPEN * w[k]) @ R("x", self.P_DIP * step * w[k] * sr) @ R("z", self.P_TW * step * w[k])).T
            nk = v[head & ~mk]; piv = nk[np.argsort(nk[:, 2])[:max(3, len(nk) // 6)]].mean(0)
            v[head] = piv + (v[head] - piv) @ (R("y", -self.OPEN - 4.0) @ R("x", -0.7 * self.P_DIP * step * sr)).T      # (level again, and a little up)
            for s, down, fwd_, out_ in (("Left", self.LEAD_DOWN, -0.10, 0.05), ("Right", self.REAR_DOWN, -0.02, 0.04)):
                S0, E0, W0 = v[M[s + "shoulder"]].copy(), v[M[s + "elbow"]].copy(), v[M[s + "wrist"]].copy()
                side = sr if s == "Right" else -sr
                tgt = W0 + np.array((fwd_, side * out_, -down + 0.015 * step * (1 if s == "Left" else -1)))
                nE, nW = _ik(S0, np.linalg.norm(E0 - S0), np.linalg.norm(W0 - E0), tgt, np.array((-0.6, side * 0.35, -0.6)))
                upm = np.array([str(d) == s + "Arm" for d in dom]); lo = np.array([str(d).startswith(s) and any(q in str(d) for q in ("ForeArm", "Hand")) for d in dom])
                v[upm] = _swing(v[upm], S0, E0, S0, nE)
                v[lo] = _swing(v[lo], E0, W0, nE, nW)
            for s in ("Left", "Right"):
                thigh, shin, foot = self.leg[s]; H0, K0, A0 = J[s]; H1 = H0 + move
                nK, nA = _ik(H1, np.linalg.norm(K0 - H0), np.linalg.norm(A0 - K0), A0, K0 - (H0 + A0) / 2)
                v[thigh] = _swing(v[thigh], H0, K0, H1, nK)
                v[shin] = _swing(v[shin], K0, A0, nK, nA)
                v[foot] += nA - A0
        return V

    def skip(self, V):
        V = V.astype(float).copy(); M = self.M; dom = self.dom; n = len(V)
        head = np.array([any(q in str(d) for q in ("Head", "Neck")) for d in dom]); upper = ~self.legs
        mk = np.zeros(len(dom), bool); mk[list(M.values())] = True
        sr = np.sign(np.mean([v[M["Righthip"]][1] - v[M["pelvis"]][1] for v in V]))
        def R(axis, deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th)
            return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])}[axis]
        for i in range(n):
            v = V[i]; u = (2.0 * i / n) % 1.0; step = np.sin(np.pi * 2 * i / n)          # two hops a cycle; the sway once
            air = np.sin(np.pi * u) ** 0.8                                             # up and down in each
            land = max(0.0, 1.0 - u / 0.18) + max(0.0, (u - 0.86) / 0.14)              # the knees give at each landing
            J = {s: (v[M[s + "hip"]].copy(), v[M[s + "knee"]].copy(), v[M[s + "ankle"]].copy()) for s in ("Left", "Right")}
            pel = v[M["pelvis"]].copy()
            move = np.array((0.0, 0.0, self.HOP * air - self.GIVE * min(land, 1.0)))
            v[upper] += move
            pv = pel + move
            w = np.clip((v[:, 2] - pv[2] + 0.02) / 0.30, 0.0, 1.0) * upper
            Rm = lambda k: R("x", self.DIP * step * w[k] * sr) @ R("z", self.SKTW * step * w[k])
            for k in np.where(w > 0)[0]:
                v[k] = pv + (v[k] - pv) @ Rm(k).T
            nk = v[head & ~mk]; piv = nk[np.argsort(nk[:, 2])[:max(3, len(nk) // 6)]].mean(0)
            v[head] = piv + (v[head] - piv) @ (R("y", -6.0) @ R("x", -0.6 * self.DIP * step * sr)).T
            for s in ("Left", "Right"):                                                # the hands: lower, looser, bouncing
                S0, E0, W0 = v[M[s + "shoulder"]].copy(), v[M[s + "elbow"]].copy(), v[M[s + "wrist"]].copy()
                side = sr if s == "Right" else -sr
                tgt = W0 + np.array((-0.02, side * 0.03, -self.HANDS - self.HAND_BOB * (air - 0.5)))
                nE, nW = _ik(S0, np.linalg.norm(E0 - S0), np.linalg.norm(W0 - E0), tgt, E0 - (S0 + W0) / 2 + np.array((0.0, side * 0.05, -0.05)))
                upm = np.array([str(d) == s + "Arm" for d in dom]); lo = np.array([str(d).startswith(s) and any(q in str(d) for q in ("ForeArm", "Hand")) for d in dom])
                v[upm] = _swing(v[upm], S0, E0, S0, nE)
                v[lo] = _swing(v[lo], E0, W0, nE, nW)
            for s in ("Left", "Right"):                                                # the feet leave the floor, the knees under him
                thigh, shin, foot = self.leg[s]; H0, K0, A0 = J[s]; H1 = H0 + move
                A1 = A0 + np.array((0.0, 0.0, max(0.0, self.HOP * air + self.TUCK * air - 0.0)))
                nK, nA = _ik(H1, np.linalg.norm(K0 - H0), np.linalg.norm(A0 - K0), A1, K0 - (H0 + A0) / 2)
                v[thigh] = _swing(v[thigh], H0, K0, H1, nK)
                v[shin] = _swing(v[shin], K0, A0, nK, nA)
                v[foot] += nA - A0
        return V



    # ---- THE FOOTWORK DANCES (the player, 2026-12-06: "maybe the boxing and tank foot work would look better if it had
    # that dance groove into it, a deadly dance"). The idle's groove, carried into his steps and timed BY them: as his
    # feet come apart he drops into his knees, and rises as they gather; his hips ride over to the stepping side and
    # the shoulders turn the other way; the head nods with the drop. The feet go where the steps put them.
    D_DROP, D_SWAY, D_TW, D_NOD, D_TILT = 0.050, 0.010, 9.0, 7.0, 3.0      # (the sway, a third of what it was: it read as a waddle)

    def dance(self, V, mode):
        V = V.astype(float).copy(); M = self.M; dom = self.dom; n = len(V)
        head = np.array([any(q in str(d) for q in ("Head", "Neck")) for d in dom]); upper = ~self.legs
        mk = np.zeros(len(dom), bool); mk[list(M.values())] = True
        def R(axis, deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th)
            return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])}[axis]
        d = np.array([v[M["Leftankle"]] - v[M["Rightankle"]] for v in V])
        if mode == "walk":                                     # the stride: which foot is ahead, and by how much
            sg = d[:, 0] - d[:, 0].mean(); sg = sg / (np.abs(sg).max() + 1e-9); a = np.abs(sg)
        else:                                                  # the side step: how far apart the feet are; the sway once a cycle
            sep = np.linalg.norm(d[:, :2], axis=1); a = (sep - sep.min()) / (np.ptp(sep) + 1e-9)
            sg = np.sin(np.pi * 2 * np.arange(n) / n)
        for i in range(n):
            v = V[i]
            J = {s: (v[M[s + "hip"]].copy(), v[M[s + "knee"]].copy(), v[M[s + "ankle"]].copy()) for s in ("Left", "Right")}
            pel = v[M["pelvis"]].copy()
            move = np.array((0.0, self.D_SWAY * sg[i], -self.D_DROP * a[i] ** 1.5))
            v[upper] += move; pv = pel + move
            w = np.clip((v[:, 2] - pv[2] + 0.02) / 0.30, 0.0, 1.0) * upper
            for k in np.where(w > 0)[0]:
                v[k] = pv + (v[k] - pv) @ R("z", -self.D_TW * sg[i] * w[k]).T
            nk = v[head & ~mk]; piv = nk[np.argsort(nk[:, 2])[:max(3, len(nk) // 6)]].mean(0)
            v[head] = piv + (v[head] - piv) @ (R("y", self.D_NOD * a[i]) @ R("x", self.D_TILT * sg[i])).T
            for s in ("Left", "Right"):
                thigh, shin, foot = self.leg[s]; H0, K0, A0 = J[s]; H1 = H0 + move
                nK, nA = _ik(H1, np.linalg.norm(K0 - H0), np.linalg.norm(A0 - K0), A0, K0 - (H0 + A0) / 2)
                v[thigh] = _swing(v[thigh], H0, K0, H1, nK)
                v[shin] = _swing(v[shin], K0, A0, nK, nA)
                v[foot] += nA - A0
        return V


    # ---- THE BOXER'S STEPS ARE A KICKBOXER'S BOUNCE (the player, 2026-12-06: "it constantly looks like a waddle and not at
    # the right cycle speed ... more nimbleness like a kick boxing movement fused with dancing to metalcore. synced with
    # the music"). The cart plays this cycle once a BEAT of the record now (M5), so: two light bounces a cycle, on the
    # balls of his feet -- the one ON the beat deeper, the one between it lighter -- the heels never quite down, the
    # feet nearly leaving the floor; the shoulders turning a little against the hips with each; the head nodding on the
    # beat; the guard UP (the rear hand at the jaw, the lead a little low and loose). No side-to-side ride of the hips.
    KB_ON, KB_OFF, KB_SINK, KB_HEEL, KB_TW, KB_NOD, KB_LEAD, KB_REAR = 0.042, 0.024, 0.018, 0.030, 6.0, 6.0, 0.085, 0.020

    def kbounce(self, V):
        V = V.astype(float).copy(); M = self.M; dom = self.dom; n = len(V)
        head = np.array([any(q in str(d) for q in ("Head", "Neck")) for d in dom]); upper = ~self.legs
        mk = np.zeros(len(dom), bool); mk[list(M.values())] = True
        sr = np.sign(np.mean([v[M["Righthip"]][1] - v[M["pelvis"]][1] for v in V]))
        def R(axis, deg):
            th = np.radians(deg); c, s = np.cos(th), np.sin(th)
            return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])}[axis]
        pz = np.array([v[M["pelvis"]][2] for v in V]); level = pz.mean()
        for i in range(n):
            v = V[i]; h = (2 * i) // n; u = (2.0 * i / n) % 1.0
            amp = self.KB_ON if h == 0 else self.KB_OFF
            air = np.sin(np.pi * u) ** 0.9                       # he lands at u = 0: pose 0 is ON the beat
            turn = np.sin(np.pi * 2 * i / n)
            J = {s: (v[M[s + "hip"]].copy(), v[M[s + "knee"]].copy(), v[M[s + "ankle"]].copy(), v[M[s + "toe"]].copy()) for s in ("Left", "Right")}
            pel = v[M["pelvis"]].copy()
            move = np.array((0.0, 0.0, (level - pel[2]) * 0.8 - self.KB_SINK + amp * air))
            v[upper] += move; pv = pel + move
            w = np.clip((v[:, 2] - pv[2] + 0.02) / 0.30, 0.0, 1.0) * upper
            for k in np.where(w > 0)[0]:
                v[k] = pv + (v[k] - pv) @ R("z", -self.KB_TW * turn * w[k]).T
            nk = v[head & ~mk]; piv = nk[np.argsort(nk[:, 2])[:max(3, len(nk) // 6)]].mean(0)
            v[head] = piv + (v[head] - piv) @ R("y", self.KB_NOD * (1.0 - air) * (1.0 if h == 0 else 0.4) - 3.0).T
            for s, down in (("Left", self.KB_LEAD), ("Right", self.KB_REAR)):
                S0, E0, W0 = v[M[s + "shoulder"]].copy(), v[M[s + "elbow"]].copy(), v[M[s + "wrist"]].copy()
                side = sr if s == "Right" else -sr
                tgt = W0 + np.array((0.0, side * 0.015, -down - 0.018 * air))
                nE, nW = _ik(S0, np.linalg.norm(E0 - S0), np.linalg.norm(W0 - E0), tgt, E0 - (S0 + W0) / 2)
                upm = np.array([str(d) == s + "Arm" for d in dom]); lo = np.array([str(d).startswith(s) and any(q in str(d) for q in ("ForeArm", "Hand")) for d in dom])
                v[upm] = _swing(v[upm], S0, E0, S0, nE)
                v[lo] = _swing(v[lo], E0, W0, nE, nW)
            for s in ("Left", "Right"):
                thigh, shin, foot = self.leg[s]; H0, K0, A0, T0 = J[s]; H1 = H0 + move
                lift = amp * air * 0.80                                              # the feet come up nearly with him
                th = np.radians(-np.degrees(np.arctan2(self.KB_HEEL, 0.20)))       # the heel up about the toe
                fwd = (T0 - A0) * np.array((1, 1, 0)); fwd /= np.linalg.norm(fwd) + 1e-9
                A1 = A0 + np.array((0.0, 0.0, lift + self.KB_HEEL))
                nK, nA = _ik(H1, np.linalg.norm(K0 - H0), np.linalg.norm(A0 - K0), A1, K0 - (H0 + A0) / 2)
                v[thigh] = _swing(v[thigh], H0, K0, H1, nK)
                v[shin] = _swing(v[shin], K0, A0, nK, nA)
                f = v[foot]; d = (f - T0) @ fwd                                       # (behind the toe: negative)
                f = f + np.array((0.0, 0.0, 1.0)) * (lift + self.KB_HEEL * np.clip(-d / 0.20, 0.0, 1.2))[:, None]
                v[foot] = f
        return V
