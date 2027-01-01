# gen_tnd.py -- TEAR NOT DEMON on the Zeta. games/tnd/docs/TND-PORT.md.
#   P1 the fighter (below), P2 the street, P3 the demons -- and the frame
#   budget work that let all three fit (games/tnd/docs/TND-PORT.md, "the frame,
#   measured"; games/tnd/tools/tnd_meter.py).
#
# The July game's boxer (737 faces, 459 vertices, 67-joint skinning, float
# IK) played back BAKED: games/tnd/tools/tnd_extract.py freezes the archive's own
# animation; this quantises it to Q16.16 and lays it out so ONE mover
# request a frame repaints the whole body.
#
# TWO OBJECTS, ONE CUT. A Zeta object holds 256 vertices and 512 faces;
# the boxer needs two. Exactly one horizontal cut satisfies both limits,
# at hip height (archive z = 1.009): upper 378 faces / 253 vertices,
# lower 359 / 244. Seam vertices are DUPLICATED, and both halves bake
# from the same posed positions, so the waist cannot tear.
#
# ONE DMA, THE WHOLE SPAN. The two meshes sit back to back in DMEM, and
# the mover moves one contiguous block a frame, so each pose in the bank
# is the span from the upper vertices to the end of the lower faces --
# 2,967 words, inside DMA_MAX. Face colours ride inside the span, which
# means every pose carries THE ARCHIVE'S OWN PER-FACE SHADING for that
# frame: TND's light, played back rather than approximated.
#
# AXES. The archive is right-handed z-up, forward +x (the guard fists sit
# ahead of the torso along x). Zeta's view space is x-right, y-up,
# z-forward: left-handed. Mapping left->left keeps the lead hand on the
# correct side, at the price of mirroring winding -- hence FLIP below,
# set by looking at the first render rather than by assuming.

import sys
from pathlib import Path

import math
import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import carts as _carts                         # noqa: E402
_carts.on_path()                 # sibling generators, wherever they live

from zeta import bakepcm, spec                               # noqa: E402
from zeta.forge import ONE, Cart, Mesh, Plate, Table, Text                # noqa: E402

HERE = Path(__file__).parent
# THE BUDGET HOOK: TND_OMIT=buildings,paint,... drops street parts and
# TND_OUT sends the variant elsewhere -- for decomposing the frame cost
# one part at a time (the street measured 94.8% before any demon).
import os                                                    # noqa: E402
# THE PALACE ALONE (2026-12-07, the player: "where we are at right now is the most definitive version of TND"; "retire
# old layers"). Layers 0-14 and the whole game (the default, "9") were built by this file until the tag
# tnd-palace-2026-12-07; their last carts and hashes are in games/tnd/LAYERS.md. What follows still NAMES the layers
# the palace stands on (BASE, L1-L4, LAB, PARK, YARD, STYLE: all true), and builds only it.
os.environ.setdefault("TND_LAYER", "15")
if os.environ["TND_LAYER"] != "15":
    raise SystemExit("gen_tnd.py builds the palace only (TND_LAYER=15); layers 0-14 are retired: games/tnd/LAYERS.md")
OMIT = set(filter(None, os.environ.get("TND_OMIT", "").split(",")))
# THE SONG BUILD: TND_SONG=1 plays the archive's RECORDED theme through
# its song structure instead of the synth theme (P7 below). The record is
# third-party, so this build is LOCAL: it bakes from the gitignored
# assets/tnd/song.npz (games/tnd/tools/tnd_song.py) and writes to the gitignored
# build/song/, and the column there (gen_shelf, gen_face with the same
# flag) is what the card carries. The committed carts stay synth.
SONG = os.environ.get("TND_SONG") == "1"
# ASCENSION S1 (docs/research/SD-LIBRARY.md; the player: "go ahead, and improve the quality if you can too"): THE RECORD'S SECOND
# PAGE, FROM THE CARD. games/tnd/tools/tnd_song_hq.py bakes the record as two pages a frame, the second's voices half a sample
# behind the first's; the first is the cart's (the mover's, as ever), the second is streamed from the card.
HQ = (SONG and os.environ.get("TND_LAYER") == "15" and os.environ.get("TND_HQ", "1") != "0"
      and os.environ.get("TND_KEEPDEAD") != "1"
      and (Path(__file__).resolve().parents[2] / "assets" / "tnd" / "song_hq.npz").is_file())
# THE STRESS HOOK (frontier C1): TND_STRESS=n draws n extra demons -- each
# a RENDER-ONLY clone of demon 0, 1, 2, 0, ... in its pose, standing a
# stride beside it. It measures what the machine does when TND's own
# combat scene grows: the object list holds 64 and the frame's vertex
# cache 2,048, and the fight already lists 50 and projects 2,049. A local
# build like TND_OMIT's, never a committed cart.
STRESS = int(os.environ.get("TND_STRESS", "0"))
# THE SWARM HOOK (P20b): TND_SWARM=1 starts the fight in the first plaza with
# the whole swarm (district 4's eight) -- for metering. Local, never committed.
SWARM_TEST = os.environ.get("TND_SWARM") == "1"
# THE LAYERS (P21): TND_LAYER=n builds the game up to layer n, to be judged
# alone on glass. Layer 0 is the BASE -- the city and the player: the tank on
# the d-pad, the dodges, the jab and its context (pick up, unlock), a key and
# a gate a district; no shoulders, no enemies. A local build (build/layerN/),
# never a committed cart; what is settled there is merged into the game.
#   TND_LAYER=1   + THE LEFT SHOULDER (P24, the player's): L held is BOXING --
#                 the lens backs off and he squares up; L clicked twice and
#                 held is the RUN -- the fastest, with momentum, the lens
#                 trailing; A jumps in either, and A again flips.
#   TND_LAYER=2   + SHADOW BOXING (P31, the player's): a blow goes the way
#                 the pad points and his WHOLE BODY turns to throw it --
#                 his steering and the lens do not; moving brings him
#                 back. X is a jab and counts, Y ends the string with what
#                 the count earned (hook, uppercut, haymaker); a button
#                 held slows time, keeps the string, and the lens goes to
#                 where the blow lands.
LAYER = int(os.environ["TND_LAYER"])
# TND_LAYER=14  THE YARD, STYLED (P97, the player: the yard is "the complete base kit ... what we can do from here is
#               first a layer of polish, the controls feel good no changing that, just making the action more stylized
#               to feel tactical, mature, and hyperviolent ... hyperviolent is not just gore, its about making the
#               fighting correagraphy be hyperviolent"). It is the yard, and everything said of layer 13 is said of
#               it; what is its own is under STYLE. Layer 13 is built as it was.
# TND_LAYER=15  THE PALACE (P100, the player: "lets start making a game out of all these components ... a small area
#               like the couryard of the old tnd map with all the athetics kf the city, no cutsceen just a more simple
#               stylisized sexy start menu, the game can have the rank and music progression a score upon death, im
#               thinkig bloody palace kind of like dmc" -- "first plaza of the ported city, dense fog. when last enemy
#               dies the floor resets, a blinding white light, and more enemies are added"). Layer 14, and under
#               PALACE what is its own. Its first step is the FLOORS; the plaza, the rank, the score and the menu follow.
PALACE = LAYER == 15
# L1 (the player, 2026-12-06: "making sure the laser targeting is pinpoint, the laser when targetting is right on the head
# and the bode and legs"): THE LASER, PINPOINT. It began beside the gun (half a unit ahead of his feet and 0.14 to his
# right, wherever his hand was) and stopped up to an eighth of a unit short of what it pointed at (its pieces halve to
# an eighth). Now, his hand out: it LEAVES THE MUZZLE (his hand's own place, the barrel's length on, the bore's height),
# goes straight TO THE SPOT he has chosen on the body he has chosen, and its pieces halve on to a thirty-second.
# The round's own ray is not touched. TND_PIN=0: as before.
PIN_ON = PALACE and os.environ.get("TND_PIN") != "0"
MUZZLE_F, MUZZLE_UP = 0.17, 0.04
LASER_LEAN_SIGN = int(os.environ.get("TND_LEAN_SIGN", "-1"))      # (which way a positive lean tips the body: found on the glass)
# X2 (the player: "the effects should be polished up too to be more griity and dark"): THE EFFECTS, DARK. A fist's and a
# round's landing were cream-white and bright red bursts; they are blood now, near black. The struck body's cast is
# darker, the muzzle's flash smaller, the laser thinner. TND_GRIT=0: as before.
GRIT_ON = PALACE and os.environ.get("TND_GRIT") != "0"
# X3 (the player: "make the sounds less arcady as well"): THE SOUNDS. The shot was a bright noise sliding down in pitch
# (a ray gun's); it is a crack, then a low report that hangs. A rank climbed rang a rising major arpeggio (a prize);
# it is two low notes. A blow's metal ring is a third as loud under its meat. TND_SOUND=0: as before.
SOUND_ON = PALACE and os.environ.get("TND_SOUND") != "0"
STYLE = LAYER in (14, 15)
LAYER_DIR = LAYER
if STYLE:
    LAYER = 13
# (9 is NOT a layer: it is the default, the whole game. The lab is 10.)
BASE = LAYER in (0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13)  # the base's own rules (the layers stand on them)
L1 = LAYER in (1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13)  # the left shoulder
L2 = LAYER in (2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13)  # shadow boxing, and the gun
L3 = LAYER in (3, 4, 5, 6, 7, 8, 10, 11, 12, 13)  # the right shoulder: targeting (P35)
L4 = LAYER in (4, 5, 6, 7, 8, 10, 11, 12, 13)  # the enemies (P37): bodies from the cart (frontier 20's core)
LAB = LAYER in (10, 11, 12, 13)      # THE LAB (P42): a white room to tune the fight in -- layer 4, no town
PARK = LAYER in (12, 13)         # THE PARK (P58): the lab's moves, on a course that is a field, not a list
YARD = LAYER == 13               # THE YARD (P70): the park's moves and rows in the lab's hall -- a room for the whole moveset
RUN_STRIDE = 3.2 if PARK else 4  # the run's cycle a unit of ground: four units a cycle; P65, the park: five (his pace
#                                  is a quarter more there, and the legs turned over six times a second)
REACTOR = LAYER == 11            # THE REACTOR (P45): the lab drawn in to one small room, its checks his own width,
                                 # and in its corner his double, doing what he does
L5 = LAYER in (5, 6, 7, 8)       # the world (P38, games/tnd/docs/TND-WORLD.md): a key a gate, bolts, bunkers
L6 = LAYER in (6, 7, 8)          # the bunker's map and his waymarks (P39, TND-WORLD step 3)
L7 = LAYER in (7, 8)             # the bunker is a door and rooms: the prep table, the ring, the range (P40)
L8 = LAYER == 8                  # the world persists (P41): a clock, packs on patrol that strike, health, medicine, an end
SONG_CH = range(4, 11)          # the record's voices (the synth theme's, freed)
SONG_VOL = 11 if os.environ.get("TND_LAYER") == "15" else 15   # each voice's level at full bus (x bus / 256); P104: the palace's lower
OUT = Path(os.environ.get("TND_OUT", ROOT / "build" / f"layer{LAYER_DIR}" / "tnd.zol"
                          if "TND_LAYER" in os.environ else
                          ROOT / "build" / "song" / "tnd.zol" if SONG else HERE / "tnd.zol"))
OUT.parent.mkdir(parents=True, exist_ok=True)
# B1 (the player, 2026-12-06: a new body -- "an anatomical scientist designed" it, "a black tshirt", "golden ratio" -- and
# every clip baked on it with its poses corrected and made to flow, build/him/): TND_BODY names the folder that holds the
# nine clip files in place of assets/tnd's. Unset: his body and clips as they were.
BODY_DIR = Path(os.environ["TND_BODY"]) if os.environ.get("TND_BODY") else ROOT / "assets" / "tnd"
BAKE = BODY_DIR / "boxer.npz"
CUT = 1.009                     # the one hip-height cut that fits both
FLIP = True                     # winding, after the left-handed mirror

d = np.load(BAKE)
# P49: THE ACROBATICS (the player: "the legs on the side flip should be
# tucked too, work on the arcrobatics poses"): the lab's flips are the
# shapes games/tnd/tools/tnd_acro.py bakes on the archive's rig -- the tuck with
# its hands on its shins, the back tuck, and the side flip TUCKED where
# the archive's threw the legs wide. Their own file: every other layer
# is built from boxer.npz alone, as it was.
class _Bake:
    def __init__(self, *srcs):
        self._srcs, self.files = srcs, [k_ for s_ in srcs for k_ in s_.files]

    def __getitem__(self, k_):
        if LAYER in (12, 13) and k_[2:] in _PARK_CLIPS and k_[:2] in ("V_", "S_"):
            k_ = k_[:2] + _PARK_CLIPS[k_[2:]]
        return next(s_[k_] for s_ in self._srcs if k_ in s_.files)
# P65 (the player, of the park: "the player poses and animation so it doesnt feel as cartoony, it should blend
# well with the rest of the move set like the boxer and tank"): the park's run, leap, landing and roll are the
# same clips re-posed with the fighter's carriage (games/tnd/tools/tnd_acro.py, park_*) -- the trunk 30 degrees forward,
# not 56; the lab's are as they were
_PARK_CLIPS = {"acro_run": "park_run", "acro_leap": "park_leap", "acro_leap_l": "park_leap_l",
               "acro_land": "park_land", "acro_roll": "park_roll",
               "acro_long": "park_dive"}       # (P68: the long jump's clip, which the park does not have, is the DIVE)
d = _Bake(np.load(BODY_DIR / "acro.npz"), d)
d = _Bake(np.load(BODY_DIR / "react.npz"), d)
# P91: ONE BODY WITH THE GUN (games/tnd/tools/tnd_gunbody.py): the park's stride, leaps and landing with the two-handed
# hold on them, at four heights of the draw -- each one skinned body, baked on the archive's rig
d = _Bake(np.load(BODY_DIR / "gunbody.npz"), d)
# P92: THE YARD'S OWN MOVES, POSED (games/tnd/tools/tnd_moves.py): into the run, out of it, the handspring, the lance
d = _Bake(np.load(BODY_DIR / "moves.npz"), d)
d = _Bake(d, np.load(BODY_DIR / "falls.npz"))
d = _Bake(d, np.load(BODY_DIR / "strafebody.npz"))
d = _Bake(d, np.load(BODY_DIR / "runlean.npz"))   # (R2: the run's gun leant down)
if os.environ.get("TND_KIN_SWEEP") != "0":                       # (K2: the sweep's legs -- games/tnd/tools/tnd_kicks.py)
    d = _Bake(d, np.load(BODY_DIR / "kicks.npz"))
# K26 (the swarm's poses-2, from his tape 20261209-153238 read pose by drawn pose: the dive's end into the handspring
# popped 1.81 of his 1.39 height in one frame, 7.5 times a minute; the spring back into the dive 1.94; the stride into
# the left leap or the dive 0.75-1.5): TWO IN-BETWEENS, BAKED ON THE RIG (games/tnd/tools/tnd_bridge.py: his skeleton,
# his weights, every bone's turn slerped, its own file bridge.npz in the body folder -- his clips untouched), drawn for
# the first two frames of the clip he enters. Draw only: POSE and UPOSE are never written. TND_BRIDGE=1.
BRIDGE = PALACE and bool(os.environ.get("TND_BODY")) and os.environ.get("TND_BRIDGE") == "1"
# DEATHANIM (the player, 2026-12-10: "we need a proper death animation"; asked what: "Staged collapse", with "Slow time
# on the blow", "Camera pushes in low", "Room drains to red, then dark", "Enemies stop and stand". His death was his
# body tipped over like a plank -- F tilt 6 a frame to 89 degrees -- the bodies frozen mid-blow, the lens where it was,
# and the judgment half a second on): HE DIES. The blow staggers him, slow (his hurt_hi's first four poses, ten frames
# each); he folds over his knees and goes forward onto his face (fall_fold, six of its twelve poses -- on his rig
# already, in falls.npz, never drawn for him -- eight frames each); and lies. The bodies let go of what they were doing
# and stand in their guard, breathing. The lens comes low: to DEATH_D off him, down to 0.9, looking a little down at
# him. The room floods crimson and drains to dark (the room's light, with ROOMLIGHT). At DEATH_LEN the judgment's
# page. Not under his title film. TND_DEATHANIM=1.
DEATHANIM = PALACE and bool(os.environ.get("TND_BODY")) and os.environ.get("TND_DEATHANIM") == "1"
DEATH_LEN, DEATH_STAG, DEATH_FOLD, DEATH_D = 150, 40, (1, 2, 3, 5, 8, 11), 1.6
if DEATHANIM:
    class _Mem:
        def __init__(self, **kw):
            self._d, self.files = kw, list(kw)

        def __getitem__(self, k_):
            return self._d[k_]
    d = _Bake(d, _Mem(V_collapse=np.asarray(d["V_fall_fold"])[list(DEATH_FOLD)], S_collapse=np.asarray(d["S_fall_fold"])[list(DEATH_FOLD)]))
if BRIDGE:
    d = _Bake(d, np.load(BODY_DIR / "bridge.npz"))
# ARMPOSE (2026-12-10, the look items overnight): the run's one-arm shot re-made on his rig -- his stride's trunk and legs,
# the shooting arm's turn from P36's clip (games/tnd/tools/tnd_armpose.py: armpose.npz in the body folder, the same clip
# names, baked in over P36's). TND_ARMPOSE=1.
ARMPOSE = PALACE and bool(os.environ.get("TND_BODY")) and os.environ.get("TND_ARMPOSE") == "1"
if ARMPOSE:
    d = _Bake(np.load(BODY_DIR / "armpose.npz"), d)
F, C = d["F"], d["C"]
if os.environ.get("TND_LOOK") == "1":
    # L1, A MOCK-UP ONLY (the player, 2026-12-06, of his reference picture: "let me see how hed look"; "less polygknol
    # and boxy"): the present body RECOLOURED and RELIT per pose -- a black tank on his trunk, the hair a larger ragged
    # mass, every face one of TWO tones with a red rim from behind -- to be looked at, not kept: the hair's vertices
    # are moved here in the bake, his mesh and clips on disk are untouched. Off unless TND_LOOK=1.
    class _Look:
        SKIN, HAIR, TANK = (196, 148, 110), (84, 54, 30), (26, 26, 31)

        def __init__(self, src):
            self._src, self.files, self._memo = src, src.files, {}
            F_, C_ = np.asarray(src["F"]), np.asarray(src["C"]).astype(int)
            V0 = np.asarray(src["V_idle"][0], float)
            nv = len(V0)
            adj = [set() for _ in range(nv)]
            for a_, b_, c_ in F_:
                adj[a_] |= {b_, c_}; adj[b_] |= {a_, c_}; adj[c_] |= {a_, b_}

            def hops(seed):
                dist = np.full(nv, 99); dist[list(seed)] = 0; front = list(seed)
                while front:
                    nxt = []
                    for v_ in front:
                        for w_ in adj[v_]:
                            if dist[w_] == 99:
                                dist[w_] = dist[v_] + 1; nxt.append(w_)
                    front = nxt
                return dist
            is_ = lambda col: (C_ == col).all(1)
            self.hv = np.unique(F_[is_(self.HAIR)])
            fist = np.arange(423, nv)
            # (his body is separate shaped parts: the trunk is the two whose first vertices are 145 and 32)
            trunk = (hops({145}) < 99) | (hops({32}) < 99)
            tank = is_(self.SKIN) & trunk[F_].all(1)
            self.C = C_.copy()
            self.C[tank] = self.TANK
            self.C[is_(self.HAIR)] = (30, 20, 20)
            print('LOOK: tank faces', int(tank.sum()))
            self.kind = np.where(tank, 1, np.where(is_(self.HAIR), 2, np.where(is_(self.SKIN), 0, 3)))
            rs = np.random.RandomState(7)
            self.grow = 1.12 + 0.38 * rs.rand(len(self.hv))
            self.F = F_
            cen = V0.mean(0)
            self.fwd = np.sign(V0[fist][:, 0].mean() - cen[0]) or 1.0
            n0 = self._n(V0)
            out = np.sign((n0 * (V0[F_].mean(1) - cen)).sum())
            self.flip = 1.0 if out >= 0 else -1.0

        def _n(self, V):
            a_, b_, c_ = V[self.F[:, 0]], V[self.F[:, 1]], V[self.F[:, 2]]
            n_ = np.cross(b_ - a_, c_ - a_)
            return n_ / np.maximum(1e-9, np.linalg.norm(n_, axis=1))[:, None]

        def _v(self, V):
            V = np.array(V, float)
            c_ = V[self.hv].mean(0)
            V[self.hv] = c_ + (V[self.hv] - c_) * self.grow[:, None]
            return V

        def _s(self, V):
            n_ = self._n(V) * self.flip
            key = n_ @ np.array((0.25 * self.fwd, 0.35, 0.9))
            rim = n_ @ np.array((-0.25 * self.fwd, 0.93, 0.25))      # (from one side, a little behind and above)
            lit = key > 0.18
            col = self.C.astype(float)
            lo = np.array(((0.62, 0.52, 0.54), (0.6, 0.6, 0.66), (0.6, 0.55, 0.55), (0.6, 0.6, 0.66)))[self.kind]
            col = np.where(lit[:, None], col, col * lo)
            r_ = (rim > 0.6) & (self.kind == 2)
            col[r_] = col[r_] * 0.6 + np.array((130, 18, 28))
            r2 = (rim > 0.8) & (self.kind == 0)
            col[r2] = col[r2] * 0.85 + np.array((40, 4, 8))
            return np.clip(col, 0, 255).astype(np.uint8)

        def __getitem__(self, k_):
            if k_ in self._memo:
                return self._memo[k_]
            a_ = self._src[k_]
            if k_ == "C":
                a_ = self.C.astype(np.uint8)
            elif k_[:2] == "V_" and np.asarray(a_).ndim == 3 and a_.shape[1] > int(self.hv.max()):
                a_ = np.stack([self._v(v_) for v_ in a_])
            elif k_[:2] == "S_" and np.asarray(a_).ndim == 3 and a_.shape[1] == len(self.F):
                a_ = np.stack([self._s(v_) for v_ in self["V_" + k_[2:]]])
            self._memo[k_] = a_
            return a_
    d = _Look(d)
    F, C = d["F"], d["C"]
PLAYER_NF = len(F)               # (his own faces: of the 2,048 a frame's cart meshes may have)
SEQS = ("idle", "walk", "air", "jab", "cross", "lead_hook", "rear_hook", "special",
        "lead_uppercut", "rear_uppercut", "gun", "gun_charged",
        "run", "kite_fwd", "kite_back", "kite_left", "kite_right",
        "flip_fwd", "flip_back", "flip_cart",
        "dodge_fwd", "dodge_back", "dodge_left", "dodge_right",
        "land")                 # P15: the touchdown's squash
# P25: THE RUN'S ARMS (the player, on glass: "the arms dont swing like how a
# runner would swing there arms"). The archive's run pumps the arm nearly
# straight through 140 degrees with the elbow bent ACROSS the body -- the
# hand passes over his head. The layers play the same stride re-posed on
# the archive's own rig (games/tnd/tools/tnd_extract.py, "run2"): the elbow bent
# forward to a right angle, the upper arm swung 28 degrees ahead and 50
# behind, close in to his sides. (The game's cart keeps the archive's
# until the layers merge.)
# P26: THE WALK'S STRIDE (the player: "the base walking leg cycle looks
# comedically fast, should look more intimidating"). The layers play the
# walk re-solved at a longer stride (0.75 a step, "walk2"), and slower than
# the ground asks -- see the legs knob.
# P29: THE STRIKES, AUTHORED (games/tnd/tools/tnd_extract.py STRIKES): the jab, the
# lead hook, the rear uppercut and the haymaker, each landing on his centre
# line. Their fist paths (P_name) are the layers' hit points too.
# P30: THE BOXER'S FEET (the player: "The boxing model needs better
# footwork"). A boxer's stance -- shorter, wider, sat into the knees -- with
# a guard that is ready, not frozen ("guard2"); the stance's steps as a
# bounce, the near foot down first, never crossing ("hop_*"); and every
# strike's feet PLANTED IN THE WORLD through its lunge ("_n").
# P31: the boxer's STRAFE JUMP, four ways, seven poses by his rise ("sj_*").
STRIKES = ("jab", "lead_hook", "rear_uppercut", "special")
SJ_WAYS = ("fwd", "back", "left", "right")
CLIP_OF = dict({"run": "run2", "walk": "walk2", "idle": "guard2"},
               **{"kite_" + k_: "hop_" + k_ for k_ in ("fwd", "back", "left", "right")},
               **{k_: k_ + "_n" for k_ in STRIKES}) if BASE else {}
CLIP_OF.update(flip_fwd="acro_tuck", flip_back="acro_back", flip_cart="acro_side")
CLIP_OF.update(run="acro_run")                         # (P51: the traceur's stride)
SEQS += ("slide",)           # P27: the run's slide (the layers only; four poses)
SEQS += tuple("sj_" + k_ for k_ in SJ_WAYS)
SEQS += ("run_gun_r", "run_gun_l", "run_gun_f")   # P36: the run, the gun out in one hand
SEQS += ("acro_leap", "acro_leap_l", "acro_land", "acro_roll", "acro_long")   # P50: the run's air (P51: either leg), its landing, its roll; P52 the long jump
REACTS = ("hurt_hi", "hurt_lo", "down", "getup")
# P97: HOW A BODY TAKES IT (games/tnd/tools/tnd_falls.py): a hook's turn, either way; down by a light blow to the head, to the
# body, to the legs; and up off its face. The bodies' banks only: his own bank is as it was.
# P98: a round's own jolt, a side each, high and low; and what a body lying on its back or its face does, struck there.
FALLS = ("hurt_hook", "hurt_hook_l", "shot_hi", "shot_hi_l", "shot_lo", "shot_lo_l", "jolt_back", "jolt_prone",
         "fall_drop", "fall_fold", "fall_cut", "getup_prone") if STYLE else ()
SEQS += REACTS
SEQS += ("mv_start", "mv_stop", "mv_stop_l", "mv_spring", "mv_lance")   # P92
if PALACE and os.environ.get("TND_KIN_SWEEP") != "0":
    SEQS += ("mv_sweep",)                                               # K2: the sweep, his legs thrown out
    # (the player, 2026-12-07, of the flip's kick: "maybe changing the other directional kicks to different kicks ...
    # it just need to better communicate the direction of damage"): A KICK A FLIP. The back flip's is a flash kick, the
    # side flips' the drop kick turned to that side (games/tnd/body/kit/runcycle.py flipkick; a body baked with HIM_DROPKICK=flip has them).
    # The shape only: what the kick does to a body is as it was. TND_KICKDIR=1; unset, the one kick for every flip.
    KICKDIR = os.environ.get("TND_KICKDIR") == "1"
    if KICKDIR:
        SEQS += ("mv_flashk_back", "mv_dropk_left", "mv_dropk_right")   # (a side its own: a pike to the left is not one to the right)
# (the whole bodies come LAST: no half of them is ever set against another pose's, so the table of waists stops
# before them -- a word a pose, and there are 560 of them)
SEQS += ("gb_run", "gb_leap", "gb_leap_l", "gb_land")      # P91: one body with the gun
SEQS += ("ga_gun", "ga_gun_charged")                       # P93: the standing gun, aimed
SEQS += ("gs_stomp", "gs_stomp_r")                     # P98: the jab's and the cross's frames, on a body that is down
SEQS += ("sg_fwd", "sg_back", "sg_left", "sg_right")   # S3: the boxer's steps with the gun, one body
SEQS += ("gl_run",)                                    # R2: the run's one body with the gun, leant down
if BRIDGE:      # (K26: whole bodies only, so last -- past the waists' table, and nothing before them is renumbered)
    SEQS += ("br_ds", "br_sd", "br_rl", "br_rd")
if DEATHANIM:
    SEQS += ("collapse",)


def to_zeta(V):
    """archive (x fwd, y left, z up) -> zeta (x right, y up, z fwd)."""
    return np.stack((-V[:, 1], V[:, 2], V[:, 0]), axis=1)


def rgb(c):
    return (int(c[0]) << 16) | (int(c[1]) << 8) | int(c[2])


# ---- the cut, chosen on the bind-ish first idle frame -------------------
V0 = d["V_idle"][0]
upper = V0[F].mean(1)[:, 2] >= CUT
halves = []
for mask in (upper, ~upper):
    faces = F[mask]
    vids = np.unique(faces)                         # this half's vertices
    remap = {int(v): i for i, v in enumerate(vids)}
    tri = [(remap[int(a)], remap[int(b)], remap[int(c)]) for a, b, c in faces]
    tri = [(a, c, b) for a, b, c in tri]
    halves.append((mask, vids, tri))
assert all(len(v) <= spec.MESH_NV_MAX and len(t) <= spec.MESH_NF_MAX
           for _, v, t in halves)


def half_words(V, S, h):
    """One half as Mesh words for a pose: posed vertices, that frame's
    per-face shading."""
    mask, vids, tri = h
    P = np.round(to_zeta(V[vids]) * ONE).astype(np.int64).reshape(-1)
    cols = S[mask]
    faces = [(a, b, c, rgb(cols[k])) for k, (a, b, c) in enumerate(tri)]
    return Mesh(P.tolist(), faces).words()


def pose_span(V, S):
    """The DMA span for a pose: everything from the upper vertices to the
    end of the lower faces (both halves' words minus the upper header)."""
    return (half_words(V, S, halves[0])[2:] + half_words(V, S, halves[1]))


# THE HUD'S PROMISE: at most 78 display-list triangles, ever -- the rank
# (SSS: 30), the combo at its worst digits (X55: 30) and the wordmark
# (TND: 18) together, or RETRY (38) alone, or the title's BEST and a rank
# (P14: 64) -- so the list's other 1,246 words hold content. It was 80,
# on a count of 76 that was two short (X99 is 30, not 28): two triangles
# nobody drew, 14 words, which P14's save needed in a DMEM with none
# left. The promise is PROVED below from the font, not counted by hand.
DL_LEASE = 79                    # (P19: 78 for the HUD's words, + the pointer)
# (2026-12-11, for THE KINDS' rows: the lease was the HUD's WORDS, drawn as triangles. With the HUD, the title, the
#  judgment and the pause in plates -- HUDPL, HUDSTYLE, TUNEPAUSE -- what is still listed is the pointer and the
#  stances' four dashes, nine triangles: on his two hours of tut6 never more (swarm/pool/dl_max.log). TND_DLLEASE
#  names a smaller lease, and what it gives up is DMEM for the cart's tables; checked below, where the switches are
#  known, that only those nine can be asked for. Unset: 79.)
DL_LEASE = int(os.environ.get("TND_DLLEASE", DL_LEASE))

# ---- P8's sizes, which the cart needs before anything is placed -------------
# THE ATTRACT INTRO (P8, below) is a SECOND PROGRAM, paged in by the overlay
# mover, and its text needs more display list than the fight promises: the
# opening line alone is 146 triangles. So the cart holds back two BORROWED
# reserves of the leased tail (forge.Cart dl_borrow) and fills them with
# constants only the fight reads: the intro draws over the front, parks its
# own font, strings and per-frame row in the end, and its last two frames
# put both back from the cart with the mover.
from zeta.forge import glyph_rects                          # noqa: E402
INTRO_LEN = 415                  # tear.py INTRO_LEN: then the title
INTRO_BEAT1 = "THE EVE OF THE APOCALYPSE"
INTRO_BEAT2 = "TEAR THROUGH THE NIGHT"
INTRO_STRS = (INTRO_BEAT1, INTRO_BEAT2, "TEAR", "NOT DEMON")
INTRO_FONT_CH = "".join(sorted(set("".join(INTRO_STRS)) - {" "})) + " "


def _rects(text):
    return sum(len(glyph_rects(c)) for c in text)


INTRO_TRIS = 2 * max(_rects(INTRO_BEAT1), _rects(INTRO_BEAT2),
                     3 * _rects("TEAR") + _rects("NOT DEMON"))   # (+2 ghosts)
INTRO_RW = 16                    # a frame's row: camera, colours, rects
INTRO_CELLS = 4                  # ...and the intro's own cells after it
FONT_CH = "DCBASRETYXN0123456789" + ("FLO-" if os.environ.get("TND_LAYER") == "15" else "")   # (P101: the palace's FLOOR;
                                                                                                  #  P126: the stances' pips)
assert len(INTRO_FONT_CH) <= len(FONT_CH)
_digit = max(_rects(d) for d in "0123456789")
_rank = max(_rects(r) for r in ("D", "C", "B", "A", "S", "SS", "SSS"))
if DL_LEASE >= 79:
    assert 1 + 2 * (_rank + _rects("X") + 2 * _digit + _rects("TND")) <= DL_LEASE, "the HUD"
    assert 2 * _rects("RETRY") <= DL_LEASE, "RETRY"
    assert 1 + 2 * (_rects("FLOOR") + 2 * _digit) <= DL_LEASE, "the palace's FLOOR"
    assert 2 * (_rects("BEST") + _rank) <= DL_LEASE, "the title's BEST"
else:
    assert 1 + 2 * 4 * _rects("-") <= DL_LEASE, "the pointer and the stances' dashes"
B_FRONT = spec.DL_STRIDE * (INTRO_TRIS - DL_LEASE)
B_END = 2 * len(FONT_CH) + sum(len(t) + 1 for t in INTRO_STRS) + INTRO_RW + INTRO_CELLS
cart = Cart("tnd", dl_lease=DL_LEASE, dl_borrow=(B_FRONT, B_END))
OL_AT, OL_CAP = spec.OL_BASE, spec.OL_MAX


def ol_none(g):
    """the list emptied (and, on the long list, the machine pointed back at the short one)"""
    g.set(OL_AT, 0)
    if OL_AT != spec.OL_BASE:
        g.set(spec.OLX_PTR, 0)
    return g


def ol_count(g):
    """the frame's list is NOBJ objects (and, on the long list, here)"""
    g.load(NOBJ).store(OL_AT)
    if OL_AT != spec.OL_BASE:
        g.set(spec.OLX_PTR, OL_AT)
    return g
if PALACE and os.environ.get("TND_KEEPDEAD") != "1":
    # ASCENSION L2: THE PALACE ON THE LONG LIST (spec.OLX_PTR: the machine has held 511 objects since frontier
    # 53f8e75, and the game still listed 64 -- his busiest frame held 61, and what asks for room last, the ruptured
    # pieces, the spark, was not drawn). The list is the palace's own, OL_LONG objects, where the pointer says; every
    # test of the list's room reads its size.
    OL_LONG = int(os.environ.get("TND_OLN", "96"))
    # IT LIES AT THE POOL'S TOP, under the mirror, and the state the title film moves ends below it (FILM_HI): moved
    # over with the rest it was two frames of nothing at every loop of the film and at the start, where the short
    # list had kept the last picture (seen in the counts: 39, 39 -> 0, 0).
    from zeta.forge import Sym as _SymL
    cart._hi -= 1 + OL_LONG * spec.OL_STRIDE
    OL_AT = cart._hi
    cart._data.append((_SymL(OL_AT, "palace_objects", 1 + OL_LONG * spec.OL_STRIDE), Table([0] * (1 + OL_LONG * spec.OL_STRIDE))))
    OL_CAP = OL_LONG
    cart.ol_base = OL_AT
    # (THE POINTER IS SET WITH THE COUNT, every frame the list is written, and put back to nothing wherever the list
    #  is emptied: the boot's plates and the title film's state move THROUGH the pool this list lies in, and a list of
    #  their words was 511 objects of nothing for the 63 frames of the boot -- seen in the count, before any glass.
    #  With no pointer the machine reads the short list, which the palace leaves empty: black, as it was.)
    assert 0 < OL_AT <= spec.DMEM_WORDS - 1 - spec.OLX_MAX * spec.OL_STRIDE
if PALACE and os.environ.get("TND_KEEPDEAD") != "1":
    # ASCENSION L1 (games/tnd/docs/TND-ASCENSION.md I: "Content DMEM reserve ... at least 1,536 words"; it stood at 83). WHAT THE
    # PALACE CARRIES AND CANNOT READ is not placed: each name below is ONE shared word (palace_nothing), and the build
    # itself checks, after the pages are cut to what is reached, that no program of the palace names that word (the
    # assert by PALACE_NOTHING, at the pages). The reasons, read in the code:
    #   the archive's three demons' rig -- their joints, their eight parts' meshes, the skeleton's scratch: A4 proved
    #     them GONE in every frame of the palace, and reach drops their draw and the skeleton (L_FK), the only readers;
    #     the slots' table (demons) still holds the meshes' addresses, which nothing follows
    #   the rest -- named by no reached instruction and no table: the key, the lab's wall dot and bead, the dusk's
    #     grade, the old music's notes, the forge's two triangles
    PALACE_DEAD = ({f"demon{i_}_{k_}" for i_ in range(3) for k_ in
                    ("joints", "pelvis", "spine", "chest", "head", "shoulder", "elbow", "hip", "knee")}
                   | {"dem_pt", "key", "lab_wall_dot", "bead_m", "dusk", "music_notes", "tri_cells"})
    # (A CUT TAKEN BACK, and why: sjump_poses -- the standing jump's five poses -- was in this list. No instruction
    #  names it; it is read BY INDEX FROM THE TABLE BEFORE IT, which the check below cannot see, and his short tape
    #  never made that jump. His 15-minute tape did: the wrong pose for 348 frames, and from it a shot that landed
    #  elsewhere and a meter that parted. Found by the two-carts instrument before any glass. So: only what is one
    #  thing named whole -- a mesh, a rig -- is cut here; the old HUD's strings and colours, families a row might be
    #  indexed out of, stay.)
    _data_placed, PALACE_NOTHING, PALACE_GONE = cart.data, [], {}

    def _data_live(res, name=None, borrow=None):
        if name in PALACE_DEAD:
            from zeta.forge import Sym as _Sym0
            if not PALACE_NOTHING:
                PALACE_NOTHING.append(_data_placed(Table([0]), "palace_nothing"))
            PALACE_GONE[name] = len(res.words())
            return _Sym0(int(PALACE_NOTHING[0]), name, 1)
        return _data_placed(res, name, borrow=borrow)
    cart.data = _data_live


def font_words(chars):
    """A glyph is its rectangles PACKED -- see the HUD's words, P6."""
    out = []
    for c in chars:
        rs = glyph_rects(c)
        assert len(rs) <= 6, c
        packed = [x | y << 2 | w << 5 | (h - 1) << 7 for x, y, w, h in rs]   # w >= 1: 0 is none
        packed += [0] * (6 - len(packed))
        out += [packed[0] | packed[1] << 10 | packed[2] << 20,
                packed[3] | packed[4] << 10 | packed[5] << 20]
    return out


FONT = cart.data(Table(font_words(FONT_CH)), "font", borrow="end")

# ---- P8's data: the flight, the words, the images (its program is below) ----
INTRO_KEYS = ((0, 13.0, -11.0, 0.55, 1.0, -1.0, 1.2), (95, 9.0, -2.0, 1.05, 1.5, 0.5, 1.4),
              (150, 6.5, 6.5, 1.70, 0.0, 0.0, 1.4), (205, -2.0, 8.5, 2.40, 0.0, 0.0, 1.5),
              (255, -6.0, 10.5, 4.60, 0.0, 0.0, 1.0), (300, 0.5, 12.5, 7.00, 0.0, 0.0, 0.6),
              (345, 0.3, 7.0, 3.40, 0.0, 0.0, 1.6), (380, 0.2, 4.4, 2.30, 0.0, 0.0, 1.6))
BONE, ASH_DIM, BLOOD = (216, 207, 193), (140, 133, 124), (214, 58, 54)
GHOST_C, GHOST_W, FLASH_RGB = (90, 40, 200), (255, 140, 60), (236, 232, 240)
VEIL, BAR = (5, 4, 8), (4, 3, 6)
ATTRACT = 1500                       # tear.py ATTRACT_IDLE: the intro replays


def intro_row(t):
    """tear.py _intro_cam and _intro, frame t, as one row of words"""
    k = INTRO_KEYS
    if t <= k[0][0]:
        v = k[0][1:]
    elif t >= k[-1][0]:
        v = k[-1][1:]
    else:
        a, b = next((a, b) for a, b in zip(k, k[1:]) if a[0] <= t <= b[0])
        u = (t - a[0]) / (b[0] - a[0])
        u = u * u * (3 - 2 * u)
        v = [x + (y - x) * u for x, y in zip(a[1:], b[1:])]
    cx, cy, cz, lx, ly, lz = v
    cx += np.sin(t * 0.05) * 0.06                # the handheld breath
    cz += np.sin(t * 0.037 + 1.0) * 0.04
    cam, look = (-cy, cz, cx), (-ly, lz, lx)     # archive -> zeta axes
    dx, dy, dz = (b - a for a, b in zip(cam, look))
    turn = 1024 / (2 * np.pi)
    yaw = int(round(np.arctan2(-dx, dz) * turn)) & 1023
    pit = int(round(np.arctan2(-dy, np.hypot(dx, dz)) * turn)) & 1023
    q16 = [int(round(c * ONE)) for c in cam]

    def band(t0, t1, fade=16):
        return 0.0 if t < t0 or t >= t1 else max(0.0, min(1.0, (t - t0) / fade, (t1 - t) / fade))

    def col(c, a):
        return rgb([min(255, int(round(x * a))) for x in c]) if a > 0 else 0
    a1, a2 = band(26, 152), band(176, 292)
    tr = t - 305
    slam = min(1.0, tr / 5.0) if tr >= 0 else 0.0
    pulse = 0.9 + 0.1 * np.sin(t / 16.0)
    if t < 24:
        full = (0x000000, 1.0 - t / 24.0)
    elif 0 <= tr < 7:
        full = (rgb(FLASH_RGB), 0.7 * (1 - tr / 7.0))
    else:
        full = (rgb(VEIL), 0.12 + 0.05 * np.sin(t / 40.0))
    barh = int(40 * min(1.0, t / 14.0))
    return [*q16, yaw, pit,
            int(round(np.sin(pit / turn) * ONE)), int(round(np.cos(pit / turn) * ONE)),
            col(ASH_DIM, a1 * 0.9 * 0.95), col(BLOOD, a2 * 0.95),
            col(GHOST_C, 0.16 * slam), col(GHOST_W, 0.16 * slam),
            col(BONE, slam * pulse * 0.95), col(BLOOD, slam * 0.95),
            full[0] | int(round(16 * full[1])) << 24, barh,
            rgb(BAR) | (16 << 24 if barh else 0)]


# (C3: nor, in the palace, the intro's rows: only the intro reads them)
NO_INTRO = os.environ.get("TND_LAYER") == "15" and os.environ.get("TND_KEEPDEAD") != "1"
ROWS = cart.cram(Table([0] if NO_INTRO else [w for t in range(INTRO_LEN + 2) for w in intro_row(t)]), "intro_rows")
assert all(len(intro_row(t)) == INTRO_RW for t in (0, 300))
END_LO, FRONT_LO = cart._borrow_lo["end"], cart._borrow_lo["front"]
_ig = [len(x) + 1 for x in INTRO_STRS]
I_STR = [END_LO + 2 * len(FONT_CH) + sum(_ig[:i]) for i in range(len(INTRO_STRS))]
I_ROW = END_LO + 2 * len(FONT_CH) + sum(_ig)
I_T, I_X = I_ROW + INTRO_RW, I_ROW + INTRO_RW + 1
_iend = font_words(INTRO_FONT_CH)
_iend += [0] * (2 * len(FONT_CH) - len(_iend))
for x in INTRO_STRS:
    _iend += [len(x)] + [INTRO_FONT_CH.index(c) for c in x]
_iend += intro_row(0) + [0] * INTRO_CELLS
assert len(_iend) == B_END
END_INTRO = cart.cram(Table(_iend), "intro_end")
# P13: THE PAUSE's end image -- its font (the glyphs of its two words) at
# FONT's address, the words, and its cursor cell -- the intro's handshake
PAUSE_STRS = ("RESUME", "QUIT")
PAUSE_FONT_CH = "".join(sorted(set("".join(PAUSE_STRS)))) + " "
_pend = font_words(PAUSE_FONT_CH)
_pend += [0] * (2 * len(FONT_CH) - len(_pend))
P_STR = []
for x in PAUSE_STRS:
    P_STR.append(END_LO + len(_pend))
    _pend += [len(x)] + [PAUSE_FONT_CH.index(c) for c in x]
P_CUR = END_LO + len(_pend)
_pend += [0]
_pend += [0] * (B_END - len(_pend))
END_PAUSE = cart.cram(Table(_pend), "pause_end")
# the images filled once everything is placed (the end of this file)
# A PROGRAM'S PAGE: the game, the intro and the pause each fit PAGE words,
# and an overlay copies exactly that much. (It was spec.OVL_MAX, which is
# the whole of IMEM.) 16,384 in the SRAM's IMEM (frontier 19): the game has
# twice the room it had, and a page-in copies 16K words -- a frame's work at
# the SRAM's pace, on the frames the intro or the pause come and go.
PAGE = 16384
PAGE = spec.IMEM_WORDS                    # the machine holds 32,768; a page-in is two frames' work)
# (the palace's intro and pause are ~10,000 words: their images hold 12,288, CHECKED where they are filled -- a page-in
#  still copies PAGE words, and what it copies past a program's end is never reached; the room is the boot film's, Z1)
SMALL_PAGE = 12288 if PALACE else PAGE
# VIRTUAL PROGRAM MEMORY (build 125, spec.VPM_BASE; docs/research/ZETA-N-BODIES.md H10) -- the player: "can we expand the
# program space". Every page is the cart's words from its image; a page swap is a store of the image's place into
# VPM_BASE (the next frame runs it), the SRAM its cache. The pages that are not the boot's may pass 32,768 words:
# the city's live play is given VPM_FIGHT.
VPM = os.environ.get("TND_VPM") == "1"
VPM_FIGHT = int(os.environ.get("TND_VPM_FIGHT", "49152")) if VPM else PAGE
VPM_CITY = PAGE + 2048 if VPM else PAGE          # (the title's page: its swaps' words, a little over)
# (C1: the palace has no flight -- P101 -- and L1 proved neither of its pages pages the intro in: its page is not carried)
assert NO_INTRO == (PALACE and os.environ.get("TND_KEEPDEAD") != "1")
INTRO_PROG = cart.cram(Table([0] * (1 if NO_INTRO else SMALL_PAGE)), "intro_prog")
PAUSE_PROG = cart.cram(Table([0] * ((16384 if os.environ.get("TND_TUNEPAUSE") == "1" else 10240) if NO_INTRO else SMALL_PAGE)),
                       "pause_prog")      # (TUNEPAUSE: the tune page in it -- the CRAM has room since HUDPACK)   # (C3: L1 cut it to under 7,000; W0: 8,238)
MAIN_PROG = cart.cram(Table([0] * PAGE), "main_prog")
# CITYPAGE (the player, 2026-12-14: "Yes, page it" -- room for the city, his "this is a paging problem ... paging can be
# very dynamic"): THE CITY HAS ITS OWN PAGE. The game's program is cut twice from the same body: once as it was (THE
# FORGE'S PAGE: the title, the menus, the Forge, the Crucible, the tutorial -- and the city's run up to its first frame),
# once knowing what a city run never sees (THE CITY'S PAGE: the city on, no film under the title, no menu open, no
# Crucible, no record played back). reach() drops what each cannot reach. A city run begun, the Forge's page pages the
# city's in at the top of a frame; the city's pages the Forge's back the frame it finds the title's film on or the city
# off; the pause goes home to the page it came from. Code for the city alone is behind the page's own cell (city_page),
# which the Forge's page knows is 0. TND_CITYPAGE=1.
CITYPAGE = PALACE and all(os.environ.get(k_) == "1" for k_ in ("TND_CITYPAGE", "TND_CITYSEAM", "TND_CITY", "TND_ARENAS"))
CITY_PROG = cart.cram(Table([0] * VPM_CITY), "city_prog") if CITYPAGE else None
# FIGHTPAGE (docs/research/ZETA-N-INSPECTION.md; the player: "do all this" -- the fourth page, for the rooms at the leaves and the
# crowd): THE CITY'S LIVE PLAY HAS ITS OWN PAGE. The same body cut a third time, knowing no film is playing (film_cut 0):
# city_page 2. The city's page (1) keeps the title and its films; at the top of a frame, a film on goes to 1, a film off
# to 2, the city left to the Forge's. Its room is the cartridge memory HUDCARD freed. TND_FIGHTPAGE=1.
FIGHTPAGE = CITYPAGE and os.environ.get("TND_FIGHTPAGE") == "1"
FIGHT_PROG = cart.cram(Table([0] * VPM_FIGHT), "fight_prog") if FIGHTPAGE else None
# GANG6 (the player, 2026-12-15, "a then b": six at once, the first step before true pawns): a street's gang fills the
# elite's and the common's slots too, and in the streets those two are DRAWN as pawns -- their far form, the pawn's
# body in their own clips -- however near; they fight as they are (harder pawns). The city's page only (city_page is
# known 0 on the Forge's, and the test goes with it). TND_GANG6=1; unset, the cart as it was.
GANG6 = CITYPAGE and os.environ.get("TND_GANG6") in ("1", "2")
# GANG6=2 ((b): "true pawns"): and in a street's gang those two FIGHT as pawns -- their entries in the per-slot tables
# (the fight's row, the whole and the full health, the weight) are the pawn's from the gang's first body until the
# next floor begins (a courtyard's, or a run's), which puts them back; harder_ways is borrowed (the pause puts it back
# from the cart), so they still wait as their own size. Room for it on the city's page: the streets' two per-body
# passes (the fog's and "any standing") as one loop over the records, where they were seven copies.
GANG6_TRUE = GANG6 and os.environ.get("TND_GANG6") == "2"


def page_len(g, which):
    """OVL_LEN for a page swap. P57 (the lab): the incoming program's own
    length, not the whole page -- the swap into the pause was the only frame
    of his 268-second session past the ceiling (847,024 clocks, 98%), most of
    it copying 32,768 words to bring in 10,400. The names are .consts the
    assembly fills (_imem); what the copy leaves past a program's end is
    never reached."""
    g.emit(f"push PAGE_{which}")
    g.store(spec.OVL_LEN)
END_MAIN = cart.cram(Table([0] * B_END), "main_end")
FRONT_MAIN = cart.cram(Table([0] * B_FRONT), "main_front")


def ir(k):
    return I_ROW + k


def mover(g, cells, src, dst, n):
    for c, v in zip(cells, (src, dst, n, 1)):
        g.set(c, v)


def black(g):
    ol_none(g).set(spec.DL_BASE, 0).set(spec.BG_SRC, 0)
    g.set(spec.CO_BASE, 1)
    g.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x000000, 16)



# ---- EXPERIMENT (exp/cart-mesh; TND_CARTMESH=1, the law only): the body is
# drawn FROM THE CART (spec.OBJ_CART). Each half is a five-word descriptor
# in DMEM; its faces are one stream in the cart, shared by every pose; a
# pose is its vertices (16 bits a coordinate, << CM_SHIFT) and its baked
# face colours (5:5:5), and choosing one is four offsets written -- no
# mover, and no body in DMEM.
CARTMESH = os.environ.get("TND_CARTMESH") == "1" or L4
CM_SHIFT = 2


def _halves16(h):
    h = [int(x) & 0xFFFF for x in h] + [0]
    return [h[i] | h[i + 1] << 16 for i in range(0, len(h) - 1, 2)]


def half_streams(V, S, h, sh=None):
    """one half of one pose as the cart mesh's two per-pose streams:
    (vertex words, colour words)"""
    mask, vids, tri = h
    sh = CM_SHIFT if sh is None else sh
    P = (np.round(to_zeta(V[vids]) * ONE).astype(np.int64) + (1 << sh >> 1)) >> sh
    assert np.abs(P).max() < 32768, "a vertex does not fit 16 bits at its shift"
    c = np.asarray(S[mask]).astype(np.int64) >> 3
    return _halves16(P.reshape(-1)), _halves16((c[:, 0] << 10) | (c[:, 1] << 5) | c[:, 2])


# (TND_PARTS, built here so the two descriptors below can say how many parts each half has: see after UPPER, LOWER)
PARTS = os.environ.get("TND_PARTS") == "1"
if PARTS:
    sys.path.insert(0, str(ROOT / "games" / "tnd"))
    import parts as _parts
    HIMPARTS = _parts.build(ROOT, d, SEQS, CLIP_OF, halves, to_zeta, int(os.environ.get("TND_PARTS_LEVEL", 1)))
# (TND_CHESS, experiment: the Forge's rows as the fairy-chess kinds, figures as he is -- games/tnd/chess.py; their image stands after his)
# TND_NOFOES (his 2027-01-01: "a version of TND without any enemies. that means none in the tutorials, the forge or the city"):
# nobody is ever stood -- the Forge's first floor begins and no floor turns after it, the lessons' body is not placed, the
# streets send no one, the title's film is his alone. Every routine of theirs is still in the cart, asleep.
NOFOES = os.environ.get("TND_NOFOES") == "1"
CHESS = PARTS and os.environ.get("TND_CHESS") == "1"
# (TND_CHESS_SET: the rest of the set. The Forge has three rows and seven bodies; the four of the horde are drawn as a husk, a
#  stilt, the White Queen and the Red King -- each a kind of its own out of the far memory, in the horde's clips -- with a
#  life of its own. My mapping of his ranks; the names and the creatures are his.)
CHESS_SET = CHESS and os.environ.get("TND_CHESS_SET") == "1"
CHESS_ALT = [None, ("hordeB", 4), ("hordeC", 8), ("hordeD", 7)]      # (which kind the horde's n-th body is, and its life)
CHESS_LEAN = CHESS and os.environ.get("TND_CHESS_LEAN") != "0"     # (a kind has no far body and takes nothing of the cart-mesh store: that code is not laid down)
if CHESS:
    import chess as _chess
    CHESSK = _chess.build(ROOT / "build" / "chess" / "kinds.npz", (HIMPARTS.pose + HIMPARTS.poses * HIMPARTS.stride + 1023) >> 10)
# ---- the body: two meshes, back to back, holding the first idle pose ----
FSTR = [cart.cram(Table([a | b << 10 | c << 20 for a, b, c in h[2]]), f"body_faces{k}")
        for k, h in enumerate(halves)]
_s0 = [half_streams(d["V_idle"][0], d["S_idle"][0], h) for h in halves]
CM_LEN = [len(x) for st in _s0 for x in st]          # vertices, colours; upper then lower
SPAN = sum(CM_LEN)

# ---- the pose bank: every frame of every sequence, one span each ---------
# (Build 105's second dies doubled the segment, so the song build no
# longer stores each distinct pose once through an index: the index's
# ~180 words of DMEM were worth more than the CRAM it saved. DEDUPE keeps
# the switch.)
DEDUPE = False
bank, base, slot, seen = [], {}, [], {}
for s in SEQS:
    base[s] = len(slot)
    for V, S in zip(d["V_" + CLIP_OF.get(s, s)], d["S_" + CLIP_OF.get(s, s)]):
        w = ([x for h in halves for st in half_streams(V, S, h) for x in st] if CARTMESH
             else pose_span(V, S))
        k = tuple(w) if DEDUPE else len(slot)
        if k not in seen:
            seen[k] = len(bank) // SPAN
            bank += w
        slot.append(seen[k])
if os.environ.get("TND_PARTS") == "1":                # (TND_PARTS: the old bank is not carried; nobody may draw from it)
    bank = bank[:SPAN]
BANK = cart.cram(Table(bank), "poses")
_o = [int(BANK), int(BANK) + CM_LEN[0], int(BANK) + sum(CM_LEN[:2]), int(BANK) + sum(CM_LEN[:3])]
DESC = cart.data(Table([HIMPARTS.n[0] if PARTS else len(halves[0][1]) | len(halves[0][2]) << 16, _o[0], int(FSTR[0]), _o[1], CM_SHIFT,
                        HIMPARTS.n[1] if PARTS else len(halves[1][1]) | len(halves[1][2]) << 16, _o[2], int(FSTR[1]), _o[3], CM_SHIFT]),
                 "body_desc")
UPPER, LOWER = int(DESC), int(DESC) + spec.CMESH_WORDS
# ---- EXPERIMENT TND_PARTS (chip switch F50_PARTS; games/tnd/parts.py): the player as rigid parts. The pose cells UPPER + 1 and
# LOWER + 1 keep their arithmetic (slot * SPAN + BANK, then + CM_LEN...) and now hold where each half's part records stand in the
# far memory. The old bank stays for the double, who is drawn from it (OSPAN, OBANK, OCM_LEN).
OSPAN, OBANK, OCM_LEN = SPAN, BANK, CM_LEN
if PARTS:
    assert HIMPARTS.poses == len(slot), (HIMPARTS.poses, len(slot))
    SPAN, BANK, CM_LEN = HIMPARTS.stride, HIMPARTS.pose, [0, 6 * HIMPARTS.n[0], 0, 0]
    if not CHESS:
        PARTS_RUNS = -(-len(HIMPARTS.image) // spec.DMA_MAX)
        PARTS_CRAM = cart.cram(Table(HIMPARTS.image + [0] * (PARTS_RUNS * spec.DMA_MAX - len(HIMPARTS.image))), "parts_far")
        print("parts:", len(HIMPARTS.image), "words to the far memory at", hex(HIMPARTS.far0), "in", PARTS_RUNS, "runs at boot")
        _fa = sorted(HIMPARTS.far)
        np.savez(os.environ.get("TND_OUT", "parts") + ".far.npz", addr=np.array(_fa, np.int64), size=np.array([len(HIMPARTS.far[a_]) for a_ in _fa], np.int64),
                 words=np.array([w_ for a_ in _fa for w_ in HIMPARTS.far[a_]], np.int64))
# THE RIVAL (the experiment's proof): a SECOND full fighter, drawn from
# the same bank through his own two descriptors and the same two face
# streams -- ten words of DMEM and four offsets a frame. He stands five
# units up the street from the start, facing down it, in the guard.
RIVAL = (L3 and not L4) or LAB
if RIVAL:
    RDESC = cart.data(Table([len(halves[0][1]) | len(halves[0][2]) << 16, _o[0], int(FSTR[0]), _o[1], CM_SHIFT,
                             len(halves[1][1]) | len(halves[1][2]) << 16, _o[2], int(FSTR[1]), _o[3], CM_SHIFT]),
                      "rival_desc")
RIV_T = cart.var("rival_t") if L3 else None
# THE SIZES BELOW HIM (build/tiers, cut from the archive's full-resolution
# body by its own pipeline, and posed by this game's own baker): each a
# single mesh, one face stream a size. TND_CROWD names who stands up the
# street in the experiment's scenes ("elite:1,common:2,horde:4"); layer 4
# has its own six, and they WALK (the guard, and the planted walk).
# (2026-12-11: THE KINDS -- games/tnd/kinds.py is where a size is said now: its body's file, its kit, its pace, its
#  fight; these tables are read from it, the same words)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kinds as _kinds                                                          # noqa: E402
if os.environ.get("TND_GROWN") in ("1", "2"):    # (GROWN: the rows' fights with their bodies -- kinds.py, GROWN_FIGHT)
    _kinds.KINDS = _kinds.grown()
TIER_FILE = {n_: _kinds.KINDS[n_].body for n_ in ("elite", "common", "horde")}
CROWD = [(k_.split(":")[0], int(k_.split(":")[1])) for k_ in
         filter(None, os.environ.get("TND_CROWD", "").split(","))] if L3 else []
CROWD = [("elite", 1), ("common", 1), ("horde", 4)]
# P73: THE DOUBLE IS A BODY OF THE ELITE'S SIZE. It was his own body, whole -- 737 faces, as he is -- and a
# frame's cart meshes may have 2,048: he, the double, the elite and the common are 2,095 before a box or a
# horde, bodies are admitted in the order they are listed, and the double was LAST. So with company in the
# shot it drew nothing, and struck him: on his tape of P72 it landed 35 of 73 blows and never went down. Here
# it is the elite's mesh (369) with every clip of the kit in a bank of its own, dark.
CROWD = CROWD + [("double", 1)]
TIER_FILE["double"] = _kinds.KINDS["double"].body
assert TIER_FILE["double"] == TIER_FILE["elite"]
# GROWN (games/tnd/kinds.py, "GROWN"): the four rows' bodies grown from these files -- a husk, a beast, a demon, J.
GROWN = os.environ.get("TND_GROWN") in ("1", "2")
if GROWN:
    TIER_FILE = {n_: {"1": _kinds.GROWN, "2": _kinds.GROWN2}[os.environ["TND_GROWN"]][n_] for n_ in TIER_FILE}
# BUILT BODIES (the player, 2026-12-12: "we want the demons to have transformations and different kits than the player";
# "they can turn into any form of quadraped ... do all everything"): a row's body file named outright -- one of
# swarm/bodies/demon.py's, a skinned body in a kit authored for it under his clips' names and lengths.
# TND_ROW_<ROW>=<file stem>, TND_FAR_<ROW>=<file stem>; unset, as it was.
for _r in list(TIER_FILE):
    if os.environ.get("TND_ROW_" + _r.upper()):
        TIER_FILE[_r] = os.environ["TND_ROW_" + _r.upper()]
FAR_FILE = TIER_FILE["horde"]                    # (a far body is the pawn's: the husk's, grown)
FAR_FILES = dict(_kinds.GROWN2_FAR) if os.environ.get("TND_GROWN") == "2" else {}      # (GROWN 2: far off, each row is itself)
for _r in ("common", "elite", "double"):
    if os.environ.get("TND_FAR_" + _r.upper()):
        FAR_FILES[_r] = os.environ["TND_FAR_" + _r.upper()]
# (a size's pace a frame, how near it comes, what it takes)
TIER_IS = {n_: (k_.walk_pace, k_.stand, k_.health) for n_, k_ in _kinds.KINDS.items()}
YARD_KIT = {n_: tuple(k_.clips) for n_, k_ in _kinds.KINDS.items()}
YARD_KIT = {k_: v_ + REACTS for k_, v_ in YARD_KIT.items()}       # (P73: and every size is struck, goes down, gets up)
# RELIGHT (2026-12-11; the player, shown a sheet of the elite's body under four lights -- swarm/gfx/shade_mock.png --
# and asked which: "all"). A pose's face colours are BAKED (the archive's baker: a soft light from above, the darkest
# face six tenths of the brightest); the machine draws a cart mesh flat and lights nothing. So the light is re-baked
# here, where the bodies' poses are read: a face's own colour is taken as the brightest it is in any pose of its
# file (an estimate of what the baker lit), and lit again by its normal in that pose --
#   rim     a key from above and before it, and a second light from behind (mine, of the four: it reads from every side)
#   key     the key alone, hard      bands   the key in three flat steps      ground   the key, darker toward the feet
# The light stands with the BODY, as the baker's did. The enemies' bodies only; his own poses are as they were. The
# same words of the cart, the same frame. TND_RELIGHT=rim|key|bands|ground; unset, the baker's.
RELIGHT = os.environ.get("TND_RELIGHT", "")
assert RELIGHT in ("", "rim", "key", "bands", "ground"), RELIGHT


SMOOTH = float(os.environ.get("TND_SMOOTH", 0))


def _relight(t_):
    if not RELIGHT:
        return t_
    F_ = np.asarray(t_["F"])
    _u = lambda v_: np.array(v_, float) / np.linalg.norm(v_)
    alb_ = np.max([np.asarray(t_[k_]).astype(float).max(axis=0) for k_ in t_ if k_.startswith("S_")], axis=0)
    out_ = dict(t_)
    for k_ in [k2_ for k2_ in t_ if k2_.startswith("S_")]:
        V_ = np.asarray(t_["V_" + k_[2:]], float)
        a_, b_, c_ = V_[:, F_[:, 0]], V_[:, F_[:, 1]], V_[:, F_[:, 2]]
        n_ = np.cross(b_ - a_, c_ - a_)
        if SMOOTH:
            # SMOOTH (the player, 2026-12-12, of the bodies: "less ploygonal??"): a face is lit by its corners' normals
            # (each the sum of the faces about it, by area) more than by its own, so the light turns over a limb in
            # steps a facet cannot see. The glass still draws flat faces; no face or clock more. TND_SMOOTH=<0..1>.
            vn_ = np.zeros(V_.shape)
            for j_ in range(3):
                for f_i in range(V_.shape[0]):
                    np.add.at(vn_[f_i], F_[:, j_], n_[f_i])
            vn_ /= np.linalg.norm(vn_, axis=2, keepdims=True) + 1e-9
            sm_ = vn_[:, F_[:, 0]] + vn_[:, F_[:, 1]] + vn_[:, F_[:, 2]]
            sm_ /= np.linalg.norm(sm_, axis=2, keepdims=True) + 1e-9
            n_ /= np.linalg.norm(n_, axis=2, keepdims=True) + 1e-9
            n_ = (1 - SMOOTH) * n_ + SMOOTH * sm_
        n_ /= np.linalg.norm(n_, axis=2, keepdims=True) + 1e-9
        d_ = np.clip(n_ @ _u((0.55, -0.45, 0.70)), 0, 1)
        if RELIGHT == "rim":
            l_ = 0.26 + 0.80 * d_ + 0.55 * np.clip(n_ @ _u((-0.5, 0.6, 0.2)), 0, 1) ** 2
        elif RELIGHT == "key":
            l_ = 0.30 + 0.85 * d_
        elif RELIGHT == "bands":
            l_ = np.where(d_ > 0.55, 1.10, np.where(d_ > 0.12, 0.66, 0.30))
        else:
            l_ = (0.30 + 0.85 * d_) * (0.55 + 0.45 * np.clip((a_ + b_ + c_)[..., 2] / 3 / 1.4, 0, 1))
        out_[k_] = np.clip(alb_[None] * l_[..., None], 0, 255).astype(np.asarray(t_[k_]).dtype)
    return out_


TIER, ENEMY = {}, []
_PD = {}
for name_, count_ in CROWD:
    if name_ == "rival" or name_ in TIER:
        continue
    t_ = np.load(ROOT / "build" / "tiers" / (f"clips_{TIER_FILE[name_]}.npz" if L4 else f"pose_{TIER_FILE[name_]}.npz"))
    tri_ = [(int(a), int(c), int(b)) if FLIP else (int(a), int(b), int(c)) for a, b, c in t_["F"]]
    # (a Zeta object holds 256 vertices and 512 faces; past either it draws NOTHING and still fights -- thorn2 at 257)
    assert int(t_["F"].max()) + 1 <= spec.MESH_NV_MAX and len(tri_) <= spec.MESH_NF_MAX, (name_, int(t_["F"].max()) + 1, len(tri_))
    h_ = (np.ones(len(tri_), bool), np.arange(int(t_["F"].max()) + 1), tri_)
    fs_ = cart.cram(Table([a | b << 10 | c << 20 for a, b, c in tri_]), f"{name_}_faces")
    clips_ = (("guard2", "walk2") + (("special",) if L8 else ())) if L4 else ("idle",)   # (P41: the haymaker is theirs)
    # P71 (the player: "the enemies depending on which tier they are should be the difficulty ... the highest
    # tier can essentially use my full kit. lower less of the kit"): a size's bank holds the clips of ITS kit
    clips_ = YARD_KIT[name_]
    t_ = dict(t_, **np.load(ROOT / "build" / "tiers" / f"react_{TIER_FILE[name_]}.npz"))
    # (after the kit: `natk` below is the last clip's length, and getup_prone is as long as getup)
    clips_ = clips_ + FALLS
    t_ = dict(t_, **np.load(ROOT / "build" / "tiers" / f"falls_{TIER_FILE[name_]}.npz"))
    assert len(t_["V_getup_prone"]) == len(t_["V_getup"])
    t_ = _relight(t_)
    # (A BODY LARGER THAN A MAN -- the player, 2026-12-12: "you can also make them scaled up to be a bit larger" -- reaches past
    #  the two units sixteen bits hold at CM_SHIFT: such a row's streams are at one shift more, said in its own descriptor)
    _shift_of = lambda t2_, cl_: CM_SHIFT + int(max(float(np.abs(to_zeta(np.asarray(V_))).max()) for c_ in cl_ for V_ in t2_["V_" + c_]) * ONE >= (32767 << CM_SHIFT))
    sh_ = _shift_of(t_, clips_)
    # A SECOND FORM (the player, 2026-12-12: "they can turn into any form of quadraped"): the same faces in another body
    # file's poses of the row's KIT (not its reactions: those are the first form's), in a bank of its own beside the
    # first; which a body is drawn from is the cart's to say (THE DEVIL: one left standing as a round ended).
    # TND_FORM_<ROW>=<file stem>, TND_FORMFAR_<ROW>=<file stem>.
    _fm = os.environ.get("TND_FORM_" + name_.upper())
    if _fm:
        tb_ = _relight(dict(np.load(ROOT / "build" / "tiers" / f"clips_{_fm}.npz")))
        assert np.array_equal(np.asarray(tb_["F"]), np.asarray(t_["F"])), "a form is the same faces"
        # (a form file may hold the passage alone: the body has no second kit, and is itself again after it)
        _fkit = tuple(_kinds.KINDS[name_].clips) if all("V_" + c_ in tb_ for c_ in _kinds.KINDS[name_].clips) else ()
        assert all(len(tb_["V_" + c_]) == len(t_["V_" + c_]) for c_ in _fkit)
        # THE PASSAGE (TND_TURN=1): the form's file may hold a clip "turn", the first form becoming it; its poses stand
        # after the kit's in the form's bank, and the cart draws them once, as the body seals.
        _fk = _fkit + (("turn",) if os.environ.get("TND_TURN") == "1" and "V_turn" in tb_ else ())
        sh_ = max(sh_, _shift_of(tb_, _fk))
    if CHESS and name_ in CHESSK.rows:               # (TND_CHESS: the row is a kind of parts; its banks are records in the far memory, clip for clip)
        _cr = CHESSK.rows[name_]
        assert all(_cr.frames(c_) == len(t_["V_" + c_]) for c_ in clips_), (name_, [(c_, _cr.frames(c_), len(t_["V_" + c_])) for c_ in clips_])
        _cb = CHESSK.bank(name_, clips_)
        TIER[name_] = dict(nv=_cr.n, nf=0, faces=0, lv=0, span=_cr.stride, bank=_cb, n=len(t_["V_" + clips_[0]]), walk=len(t_["V_" + clips_[0]]),
                           atk=sum(len(t_["V_" + c_]) for c_ in clips_[:2]), natk=len(t_["V_" + clips_[-1]]),
                           pace=int(TIER_IS[name_][0] * ONE), stand=TIER_IS[name_][1], hp=TIER_IS[name_][2], sh=sh_)
        if _fm:
            assert all(_cr.frames(c_, True) == len(tb_["V_" + c_]) for c_ in _fk), name_
            TIER[name_]["form"] = dict(n=len(_fkit and [f_ for c_ in _fkit for f_ in tb_["V_" + c_]]), turn=len(tb_["V_turn"]) if "turn" in _fk else 0, bank=CHESSK.bank(name_, _fk, True))
        TIER[name_]["cb"] = {c_: sum(len(t_["V_" + c2_]) for c2_ in clips_[:i_]) for i_, c_ in enumerate(clips_)}
        TIER[name_]["cclips"] = clips_
        if CHESS_SET and name_ == "horde":           # (the other kinds' banks stand in the image too: asked for before it is laid out)
            for _ca in CHESS_ALT[1:]:
                CHESSK.bank(_ca[0], clips_)
        if YARD and name_ != "horde" and not CHESS_LEAN:                # (far off it is itself: one bank, and the far descriptor says the same)
            TIER[name_]["far"] = dict({k_: v_ for k_, v_ in TIER[name_].items() if k_ in ("nv", "nf", "lv", "span", "faces", "bank", "sh")},
                                      **({"form": TIER[name_]["form"]} if _fm else {}))
        print(f"chess: {name_}: {_cr.n} parts, {_cr.faces} faces; {sum(len(t_['V_' + c_]) for c_ in clips_)} poses x {_cr.stride} words at far {_cb:#x}")
        continue
    ps_ = [half_streams(V_, S_, h_, sh_) for c_ in clips_ for V_, S_ in zip(t_["V_" + c_], t_["S_" + c_])]
    TIER[name_] = dict(nv=len(h_[1]), nf=len(tri_), faces=int(fs_), lv=len(ps_[0][0]), span=len(ps_[0][0]) + len(ps_[0][1]),
                       bank=int(cart.cram(Table([x for st in ps_ for part in st for x in part]), f"{name_}_poses")),
                       n=len(t_["V_" + clips_[0]]), walk=len(t_["V_" + clips_[0]]),
                       atk=sum(len(t_["V_" + c_]) for c_ in clips_[:2]), natk=len(t_["V_" + clips_[-1]]),
                       pace=int(TIER_IS[name_][0] * ONE), stand=TIER_IS[name_][1], hp=TIER_IS[name_][2], sh=sh_)
    if _fm:
        pb_ = [half_streams(V_, S_, h_, sh_) for c_ in _fk for V_, S_ in zip(tb_["V_" + c_], tb_["S_" + c_])]
        TIER[name_]["form"] = dict(n=len(pb_) - (len(tb_["V_turn"]) if "turn" in _fk else 0), turn=len(tb_["V_turn"]) if "turn" in _fk else 0, bank=int(cart.cram(Table([x for st in pb_ for part in st for x in part]), f"{name_}_form_poses")))
    TIER[name_]["cb"] = {c_: sum(len(t_["V_" + c2_]) for c2_ in clips_[:i_]) for i_, c_ in enumerate(clips_)}
    if os.environ.get("TND_POSEDUMP"):               # (for the measures: every pose of every bank, as it was before it was packed)
        _PD[name_] = dict(bank=TIER[name_]["bank"], span=TIER[name_]["span"], V=np.concatenate([np.asarray(t_["V_" + c_], np.float32) for c_ in clips_]),
                          clip=np.array([c_ for c_ in clips_ for _ in t_["V_" + c_]]), F=np.asarray(t_["F"]))
        if _fm:
            _PD[name_ + "_form"] = dict(bank=TIER[name_]["form"]["bank"], span=TIER[name_]["span"], V=np.concatenate([np.asarray(tb_["V_" + c_], np.float32) for c_ in _fk]),
                                        clip=np.array([c_ for c_ in _fk for _ in tb_["V_" + c_]]), F=np.asarray(t_["F"]))
    print(f"pose bank: {name_}: {TIER[name_]['span']} words a pose, {sum(len(t_['V_' + c_]) for c_ in clips_)} poses of {len(clips_)} clips, "
          f"{TIER[name_]['span'] * sum(len(t_['V_' + c_]) for c_ in clips_)} words; his whole kit in this size would be "
          f"{TIER[name_]['span'] * sum(len(t_[k_]) for k_ in t_ if k_.startswith('V_'))}")
    if YARD and name_ != "horde":
        # P78: FAR OFF, A BODY IS THE HORDE'S MESH IN ITS OWN CLIPS. Measured (experiments/streams): a body costs
        # the frame by its FACES -- about 73 clocks each, the same at twenty units as at two -- and the frame's
        # store of 2,048 faces is what keeps bodies out of the fight. So each larger size has a second bank: its
        # whole kit, pose for pose, on the 150-face body.
        _ff = FAR_FILES.get(name_, FAR_FILE)
        f_ = dict(np.load(ROOT / "build" / "tiers" / f"clips_{_ff}.npz"), **np.load(ROOT / "build" / "tiers" / f"react_{_ff}.npz"))
        f_ = _relight(dict(f_, **np.load(ROOT / "build" / "tiers" / f"falls_{_ff}.npz")))
        assert all(len(f_["V_" + c_]) == len(t_["V_" + c_]) for c_ in clips_)
        trf_ = [(int(a), int(c), int(b)) if FLIP else (int(a), int(b), int(c)) for a, b, c in f_["F"]]
        hf_ = (np.ones(len(trf_), bool), np.arange(int(f_["F"].max()) + 1), trf_)
        shf_ = _shift_of(f_, clips_)
        _fmf = os.environ.get("TND_FORMFAR_" + name_.upper())
        if _fmf:
            fb_ = _relight(dict(np.load(ROOT / "build" / "tiers" / f"clips_{_fmf}.npz")))
            assert np.array_equal(np.asarray(fb_["F"]), np.asarray(f_["F"]))
            _ffk = (tuple(_kinds.KINDS[name_].clips) if TIER[name_]["form"]["n"] else ()) + (("turn",) if TIER[name_]["form"]["turn"] else ())
            shf_ = max(shf_, _shift_of(fb_, _ffk))
        pf_ = [half_streams(V_, S_, hf_, shf_) for c_ in clips_ for V_, S_ in zip(f_["V_" + c_], f_["S_" + c_])]
        if os.environ.get("TND_POSEDUMP"):
            _PD[name_ + "_far"] = dict(bank=0, span=len(pf_[0][0]) + len(pf_[0][1]), V=np.concatenate([np.asarray(f_["V_" + c_], np.float32) for c_ in clips_]),
                                       clip=np.array([c_ for c_ in clips_ for _ in f_["V_" + c_]]), F=np.asarray(f_["F"]))
        TIER[name_]["far"] = dict(
            nv=len(hf_[1]), nf=len(trf_), lv=len(pf_[0][0]), span=len(pf_[0][0]) + len(pf_[0][1]),
            faces=int(cart.cram(Table([a | b << 10 | c << 20 for a, b, c in trf_]), f"{name_}_far_faces")),
            bank=int(cart.cram(Table([x for st in pf_ for part in st for x in part]), f"{name_}_far_poses")), sh=shf_)
        if _fmf:
            pfb_ = [half_streams(V_, S_, hf_, shf_) for c_ in _ffk for V_, S_ in zip(fb_["V_" + c_], fb_["S_" + c_])]
            assert not TIER[name_]["form"]["turn"] or len(fb_["V_turn"]) == TIER[name_]["form"]["turn"]
            if os.environ.get("TND_POSEDUMP"):
                _PD[name_ + "_far_form"] = dict(bank=0, span=len(pfb_[0][0]) + len(pfb_[0][1]), V=np.concatenate([np.asarray(fb_["V_" + c_], np.float32) for c_ in _ffk]),
                                                clip=np.array([c_ for c_ in _ffk for _ in fb_["V_" + c_]]), F=np.asarray(f_["F"]))
            TIER[name_]["far"]["form"] = dict(n=len(pfb_) - TIER[name_]["form"]["turn"], turn=TIER[name_]["form"]["turn"], bank=int(cart.cram(Table([x for st in pfb_ for part in st for x in part]), f"{name_}_far_form_poses")))
if CHESS:                                            # (his image and the kinds', one run of the far memory, loaded as his was)
    _ci = CHESSK.image(); _im = HIMPARTS.image + [0] * (CHESSK.far0 - HIMPARTS.far0 - len(HIMPARTS.image)) + _ci
    assert CHESSK.far0 + len(_ci) <= 0x100000, "the kinds' image runs into the HUD's far memory"
    PARTS_RUNS = -(-len(_im) // spec.DMA_MAX)
    PARTS_CRAM = cart.cram(Table(_im + [0] * (PARTS_RUNS * spec.DMA_MAX - len(_im))), "parts_far")
    print("parts and chess:", len(_im), "words to the far memory at", hex(HIMPARTS.far0), "in", PARTS_RUNS, "runs at boot;", CHESSK.pages, "pages of the kinds from", hex(CHESSK.far0))
    np.savez(os.environ.get("TND_OUT", "parts") + ".far.npz", addr=np.array([HIMPARTS.far0], np.int64), size=np.array([len(_im)], np.int64), words=np.array(_im, np.int64))
_slot = 0
for name_, count_ in CROWD:
    for _ in range(0 if name_ == "rival" else count_):
        T_ = TIER[name_]
        _cnv, _cspan, _cbank, _chp = T_["nv"], T_["span"], T_["bank"], T_["hp"]
        if CHESS_SET and name_ == "horde" and CHESS_ALT[_ % 4]:
            _ca, _chp = CHESS_ALT[_ % 4]; _car = CHESSK.rows[_ca]
            _cnv, _cspan, _cbank = _car.n, _car.stride, CHESSK.bank(_ca, T_["cclips"])
            print(f"chess set: body {_slot} is {_ca}: {_car.n} parts, {_car.faces} faces, life {_chp}, poses at far {_cbank:#x}")
        e_ = dict(T=T_, phase=(_slot * 13) % T_["n"], k=_slot, cspan=_cspan, cbank=_cbank, chp=_chp,
                  dx=int(((_slot % 4) - 1.5) * 1.5 * ONE), dz=-int((4.5 + 1.6 * (_slot // 4)) * ONE),
                  desc=int(cart.data(Table([_cnv | T_["nf"] << 16, _cbank, T_["faces"],
                                            _cbank + T_["lv"], T_["sh"]]), f"enemy{_slot}")))
        if "far" in T_:
            F_ = T_["far"]
            e_["far"] = int(cart.data(Table([F_["nv"] | F_["nf"] << 16, F_["bank"], F_["faces"], F_["bank"] + F_["lv"], F_["sh"]]),
                                      f"enemy{_slot}_far"))
        # where it is, where it was (the street's own slide wants both, x then z); its
        # heading; 0 gone / 1 up / 2 down; what it can still take; frames it is held by
        # a blow; frames it flashes; its stride's place; its guard's clock; walking?;
        # frames it has been down
        # (and ITS PLACE ROUND HIM: a sixth of the way round from the last one's, at its
        # size's stand-off -- so they ring him, each on a bearing of its own)
        _a = (_slot * 171 + 60) * 2 * np.pi / 1024
        e_.update(dx=int(((_slot % 3) - 1) * 1.7 * ONE), dz=-int((6.0 + 2.4 * (_slot // 3)) * ONE),
                  rx=int(-np.sin(_a) * T_["stand"] * ONE), rz=int(np.cos(_a) * T_["stand"] * ONE),
                  pos=cart.var(f"e{_slot}_pos", 2), old=cart.var(f"e{_slot}_old", 2),
                  **{k_: cart.var(f"e{_slot}_{k_}") for k_ in ("yaw", "st", "hp", "stun", "fl", "ph", "clk", "walk", "t")})
        ENEMY.append(e_)
        _slot += 1
RIVAL = RIVAL and (not CROWD or any(k_ == "rival" for k_, _ in CROWD))
NPOSE = {s: len(d["V_" + s]) for s in SEQS}
if os.environ.get("TND_DUMP_POSES"):         # (for the tools that read a session's poses: every pose, in the cart's order)
    np.savez_compressed(os.environ["TND_DUMP_POSES"], V=np.stack([to_zeta(V_) for s_ in SEQS for V_ in d["V_" + CLIP_OF.get(s_, s_)]]),
                        upper=halves[0][1], lower=halves[1][1], names=np.array(SEQS), base=np.array([base[s_] for s_ in SEQS]))
# P85 (the player: "the meshes and poses need work blending between peices where you do things like jump and
# act"): his body is two halves with a pose each, and the gun's upper half is a STANDING pose's -- over a stride,
# a crouch or a landing its waist is where a standing man's is, and the legs' is not: seen from the side his
# chest floats off his hips (a third of a unit over a landing's crouch). So every pose says where ITS waist is
# -- the middle of the ring of vertices the halves share: how high, how far ahead, in 48ths, a byte each -- and
# an upper half over other legs is moved to theirs.
_seam = np.intersect1d(halves[0][1], halves[1][1])
JOIN_SEQS = SEQS[:SEQS.index("gb_run")]
_jc = [to_zeta(V_)[_seam].mean(0) for s_ in JOIN_SEQS for V_ in d["V_" + s_]]
# P86 (the player: "the running gun waist needs fixing too"): ...and how its waist is TURNED -- the ring's pitch
# from the first idle pose's, fitted in the plane he leans in: a stride's hips tip forward under a chest that
# stood upright on them. A third byte, in 1,024ths of a turn.
# (the ring itself is no measure: the thighs pull it about, sixty degrees a stride. The LEAN is the pose's own
# chest's -- the line from its waist to its shoulders and head, the vertices that are highest standing)
_z0 = to_zeta(d["V_idle"][0])
_c0 = _z0[_seam].mean(0)
_uv = halves[0][1]
# (his chest and head, not his arms: the vertices nearest the spine's own line, above his chest's middle)
_hi = _uv[_z0[_uv, 1] > _c0[1] + 0.30]
_top = _hi[np.argsort(np.hypot(_z0[_hi, 0] - _c0[0], _z0[_hi, 2] - _c0[2]))[:max(12, len(_hi) // 3)]]

def _tip(V_):
    q_ = to_zeta(V_)
    v_ = q_[_top].mean(0) - q_[_seam].mean(0)
    return float(np.arctan2(v_[2], v_[1])) * 1024 / (2 * np.pi)
_t0 = _tip(d["V_idle"][0])
_jp = [_tip(V_) - _t0 for s_ in JOIN_SEQS for V_ in d["V_" + s_]]
JOIN_Q = 48
_jw = []
for c_, a_ in zip(_jc, _jp):
    y_, z_, a_ = int(round(float(c_[1]) * JOIN_Q)), int(round(float(c_[2]) * JOIN_Q)), int(round(max(-120.0, min(120.0, a_))))
    assert -128 <= y_ < 128 and -128 <= z_ < 128, (y_, z_)
    _jw.append((y_ & 255) | (z_ & 255) << 8 | (a_ & 255) << 16)
JOIN_T = cart.data(Table(_jw), "pose_waist")
JOIN_N = len(_jw)
if os.environ.get("TND_JOIN"):
    _A = np.array(_jc)
    print("waists: %d seam vertices, %d poses; up %.2f..%.2f, ahead %.2f..%.2f" % (len(_seam), len(_A), _A[:, 1].min(), _A[:, 1].max(), _A[:, 2].min(), _A[:, 2].max()))
    for p_ in (0, 340, 388, 391, 395, 399, 676, 685, 689, 692, 695, 724):
        print("   pose", p_, np.round(_A[p_], 3), "pitch %.0f" % _jp[p_])

