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
# ASCENSION S1 (docs/SD-LIBRARY.md; the player: "go ahead, and improve the quality if you can too"): THE RECORD'S SECOND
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
# (the whole bodies come LAST: no half of them is ever set against another pose's, so the table of waists stops
# before them -- a word a pose, and there are 560 of them)
SEQS += ("gb_run", "gb_leap", "gb_leap_l", "gb_land")      # P91: one body with the gun
SEQS += ("ga_gun", "ga_gun_charged")                       # P93: the standing gun, aimed
SEQS += ("gs_stomp", "gs_stomp_r")                     # P98: the jab's and the cross's frames, on a body that is down
SEQS += ("sg_fwd", "sg_back", "sg_left", "sg_right")   # S3: the boxer's steps with the gun, one body
SEQS += ("gl_run",)                                    # R2: the run's one body with the gun, leant down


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
assert 1 + 2 * (_rank + _rects("X") + 2 * _digit + _rects("TND")) <= DL_LEASE, "the HUD"
assert 2 * _rects("RETRY") <= DL_LEASE, "RETRY"
assert 1 + 2 * (_rects("FLOOR") + 2 * _digit) <= DL_LEASE, "the palace's FLOOR"
assert 2 * (_rects("BEST") + _rank) <= DL_LEASE, "the title's BEST"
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
# (C1: the palace has no flight -- P101 -- and L1 proved neither of its pages pages the intro in: its page is not carried)
assert NO_INTRO == (PALACE and os.environ.get("TND_KEEPDEAD") != "1")
INTRO_PROG = cart.cram(Table([0] * (1 if NO_INTRO else SMALL_PAGE)), "intro_prog")
PAUSE_PROG = cart.cram(Table([0] * (10240 if NO_INTRO else SMALL_PAGE)), "pause_prog")   # (C3: L1 cut it to under 7,000; W0: 8,238)
MAIN_PROG = cart.cram(Table([0] * PAGE), "main_prog")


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


def half_streams(V, S, h):
    """one half of one pose as the cart mesh's two per-pose streams:
    (vertex words, colour words)"""
    mask, vids, tri = h
    P = (np.round(to_zeta(V[vids]) * ONE).astype(np.int64) + (1 << CM_SHIFT >> 1)) >> CM_SHIFT
    assert np.abs(P).max() < 32768, "a vertex does not fit 16 bits at CM_SHIFT"
    c = np.asarray(S[mask]).astype(np.int64) >> 3
    return _halves16(P.reshape(-1)), _halves16((c[:, 0] << 10) | (c[:, 1] << 5) | c[:, 2])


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
BANK = cart.cram(Table(bank), "poses")
_o = [int(BANK), int(BANK) + CM_LEN[0], int(BANK) + sum(CM_LEN[:2]), int(BANK) + sum(CM_LEN[:3])]
DESC = cart.data(Table([len(halves[0][1]) | len(halves[0][2]) << 16, _o[0], int(FSTR[0]), _o[1], CM_SHIFT,
                        len(halves[1][1]) | len(halves[1][2]) << 16, _o[2], int(FSTR[1]), _o[3], CM_SHIFT]),
                 "body_desc")
UPPER, LOWER = int(DESC), int(DESC) + spec.CMESH_WORDS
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
TIER_FILE = {"elite": "440", "common": "300", "horde": "190"}
CROWD = [(k_.split(":")[0], int(k_.split(":")[1])) for k_ in
         filter(None, os.environ.get("TND_CROWD", "").split(","))] if L3 else []
CROWD = [("elite", 1), ("common", 1), ("horde", 4)]
# P73: THE DOUBLE IS A BODY OF THE ELITE'S SIZE. It was his own body, whole -- 737 faces, as he is -- and a
# frame's cart meshes may have 2,048: he, the double, the elite and the common are 2,095 before a box or a
# horde, bodies are admitted in the order they are listed, and the double was LAST. So with company in the
# shot it drew nothing, and struck him: on his tape of P72 it landed 35 of 73 blows and never went down. Here
# it is the elite's mesh (369) with every clip of the kit in a bank of its own, dark.
CROWD = CROWD + [("double", 1)]
TIER_FILE["double"] = TIER_FILE["elite"]
# (a size's pace a frame, how near it comes, what it takes)
TIER_IS = {"elite": (0.045, 2.4, 8), "common": (0.040, 2.1, 5), "horde": (0.030, 1.8, 3), "double": (0.045, 2.4, 12)}
YARD_KIT = {"horde": ("guard2", "walk2", "special"),
            "common": ("guard2", "walk2", "special", "jab", "cross"),
            "elite": ("guard2", "walk2", "special", "jab", "cross", "lead_hook", "rear_hook", "lead_uppercut", "dodge_back"),
            "double": ("guard2", "walk2", "special", "jab", "cross", "lead_hook", "rear_hook", "lead_uppercut", "rear_uppercut",
                       "dodge_back")}
YARD_KIT = {k_: v_ + REACTS for k_, v_ in YARD_KIT.items()}       # (P73: and every size is struck, goes down, gets up)
TIER, ENEMY = {}, []
for name_, count_ in CROWD:
    if name_ == "rival" or name_ in TIER:
        continue
    t_ = np.load(ROOT / "build" / "tiers" / (f"clips_{TIER_FILE[name_]}.npz" if L4 else f"pose_{TIER_FILE[name_]}.npz"))
    tri_ = [(int(a), int(c), int(b)) if FLIP else (int(a), int(b), int(c)) for a, b, c in t_["F"]]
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
    ps_ = [half_streams(V_, S_, h_) for c_ in clips_ for V_, S_ in zip(t_["V_" + c_], t_["S_" + c_])]
    TIER[name_] = dict(nv=len(h_[1]), nf=len(tri_), faces=int(fs_), lv=len(ps_[0][0]), span=len(ps_[0][0]) + len(ps_[0][1]),
                       bank=int(cart.cram(Table([x for st in ps_ for part in st for x in part]), f"{name_}_poses")),
                       n=len(t_["V_" + clips_[0]]), walk=len(t_["V_" + clips_[0]]),
                       atk=sum(len(t_["V_" + c_]) for c_ in clips_[:2]), natk=len(t_["V_" + clips_[-1]]),
                       pace=int(TIER_IS[name_][0] * ONE), stand=TIER_IS[name_][1], hp=TIER_IS[name_][2])
    TIER[name_]["cb"] = {c_: sum(len(t_["V_" + c2_]) for c2_ in clips_[:i_]) for i_, c_ in enumerate(clips_)}
    if YARD and TIER_FILE[name_] != "190":
        # P78: FAR OFF, A BODY IS THE HORDE'S MESH IN ITS OWN CLIPS. Measured (experiments/streams): a body costs
        # the frame by its FACES -- about 73 clocks each, the same at twenty units as at two -- and the frame's
        # store of 2,048 faces is what keeps bodies out of the fight. So each larger size has a second bank: its
        # whole kit, pose for pose, on the 150-face body.
        f_ = dict(np.load(ROOT / "build" / "tiers" / "clips_190.npz"), **np.load(ROOT / "build" / "tiers" / "react_190.npz"))
        f_ = dict(f_, **np.load(ROOT / "build" / "tiers" / "falls_190.npz"))
        assert all(len(f_["V_" + c_]) == len(t_["V_" + c_]) for c_ in clips_)
        trf_ = [(int(a), int(c), int(b)) if FLIP else (int(a), int(b), int(c)) for a, b, c in f_["F"]]
        hf_ = (np.ones(len(trf_), bool), np.arange(int(f_["F"].max()) + 1), trf_)
        pf_ = [half_streams(V_, S_, hf_) for c_ in clips_ for V_, S_ in zip(f_["V_" + c_], f_["S_" + c_])]
        TIER[name_]["far"] = dict(
            nv=len(hf_[1]), nf=len(trf_), lv=len(pf_[0][0]), span=len(pf_[0][0]) + len(pf_[0][1]),
            faces=int(cart.cram(Table([a | b << 10 | c << 20 for a, b, c in trf_]), f"{name_}_far_faces")),
            bank=int(cart.cram(Table([x for st in pf_ for part in st for x in part]), f"{name_}_far_poses")))
_slot = 0
for name_, count_ in CROWD:
    for _ in range(0 if name_ == "rival" else count_):
        T_ = TIER[name_]
        e_ = dict(T=T_, phase=(_slot * 13) % T_["n"], k=_slot,
                  dx=int(((_slot % 4) - 1.5) * 1.5 * ONE), dz=-int((4.5 + 1.6 * (_slot // 4)) * ONE),
                  desc=int(cart.data(Table([T_["nv"] | T_["nf"] << 16, T_["bank"], T_["faces"],
                                            T_["bank"] + T_["lv"], CM_SHIFT]), f"enemy{_slot}")))
        if "far" in T_:
            F_ = T_["far"]
            e_["far"] = int(cart.data(Table([F_["nv"] | F_["nf"] << 16, F_["bank"], F_["faces"], F_["bank"] + F_["lv"], CM_SHIFT]),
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

# ---- THE STREET: Bancroft and Shattuck, from the archive's constants -----
# tear.py:5176-5420 builds the "+" from hand-placed constants; the ~11,000
# triangles it submitted were mostly subdivision to dodge a near-plane
# reject the Zeta's clipper does not have. Here the asphalt is TEN faces.
# Archive world is (x, y, z-up) like the boxer, mapped the same way.
A_R = 11.0                       # ARENA_R
EDGE = A_R + 0.5                 # the slab overshoots the square
LANE = A_R - 3.2                 # street half-width, 7.8
REACH = 48.0                     # each arm's length: the archive's 54, cut
                                 # where its own fog is already total (47)
ROAD_HALF = A_R + 0.25
SW_OUT = LANE + 1.1              # the sidewalk's outer edge
ASPHALT, SIDEWALK = (46, 45, 49), (92, 90, 94)
PAINT, LINE = (200, 195, 185), (196, 168, 70)
BCOL = ((28, 22, 26), (34, 26, 24), (24, 20, 22), (30, 24, 28))


def W(x, y, z):
    """archive world -> zeta world, the boxer's own mapping."""
    return np.array((-y, z, x), float)


def shade(col, n):
    """the archive's shade(strength=0.4), as a fixed light per face."""
    k = {(0, 0, 1): 1.15, (1, 0, 0): 1.0, (-1, 0, 0): 0.78,
         (0, 1, 0): 0.9, (0, -1, 0): 0.86}.get(tuple(n), 1.0)
    return tuple(min(255, int(c * k)) for c in col)


class Build:
    """A mesh under construction, vertices shared by position."""
    def __init__(self):
        self.v, self.idx, self.f = [], {}, []

    def vert(self, P):
        key = tuple(int(round(c * ONE)) for c in P)
        if key not in self.idx:
            self.idx[key] = len(self.v)
            self.v.append(key)
        return self.idx[key]

    def quad(self, corners, n, col, nu=1, nv=1):
        """corners in archive space, in order round the quad; n its
        outward normal. Front-facing on this machine is (b-a)x(c-a)
        toward the viewer -- derived from the P1 floor, which drew from
        above -- so the order is CHECKED against n, never assumed.
        nu, nv cut it into a grid (along c0->c1, c0->c3): see SPLIT."""
        C = [np.array(c, float) for c in corners]
        for i in range(nu):
            for j in range(nv):
                def at(u, v):
                    return (C[0] * (1 - u) * (1 - v) + C[1] * u * (1 - v)
                            + C[2] * u * v + C[3] * (1 - u) * v)
                u0, u1, v0, v1 = i / nu, (i + 1) / nu, j / nv, (j + 1) / nv
                self._quad1([at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)],
                            n, col)

    def _quad1(self, corners, n, col):
        P = [W(*c) for c in corners]
        ids = [self.vert(q) for q in P]
        a, b, c, d = ids
        if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), W(*n)) < 0:
            a, b, c, d = a, d, c, b
        rgb_ = rgb(shade(col, n))
        self.f += [(a, b, c, rgb_), (a, c, d, rgb_)]

    def box(self, x0, x1, y0, y1, z0, z1, col, top=True,
            sides=((1, 0), (-1, 0), (0, 1), (0, -1)), nx=1, ny=1):
        """only the faces in `sides` (outward normals in x/y) are built:
        a face nobody can see still costs its setup, and a face behind
        another still costs every pixel it covers. nx, ny: pieces along
        x and y, on every face that runs that way."""
        if top:
            self.quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
                      (0, 0, 1), col, nx, ny)
        if (1, 0) in sides:
            self.quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
                      (1, 0, 0), col, ny, 1)
        if (-1, 0) in sides:
            self.quad([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
                      (-1, 0, 0), col, 1, ny)
        if (0, 1) in sides:
            self.quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
                      (0, 1, 0), col, nx, 1)
        if (0, -1) in sides:
            self.quad([(x0, y0, z0), (x0, y0, z1), (x1, y0, z1), (x1, y0, z0)],
                      (0, -1, 0), col, 1, nx)

    def flat(self, x0, x1, y0, y1, z, col, nx=1, ny=1):
        self.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
                  (0, 0, 1), col, nx, ny)

    def mesh(self):
        assert len(self.v) <= spec.MESH_NV_MAX and len(self.f) <= spec.MESH_NF_MAX
        return Mesh([c for v in self.v for c in v], self.f)

    def meshes(self):
        """as many meshes as the object limits need, faces in order"""
        out, cur, vmap = [], [], {}
        for f in self.f + [None]:
            need = 0 if f is None else len({*f[:3]} - vmap.keys())
            if f is None or len(vmap) + need > spec.MESH_NV_MAX \
                    or len(cur) + 1 > spec.MESH_NF_MAX:
                if cur:
                    vs = sorted(vmap, key=vmap.get)
                    out.append(Mesh([c for v in vs for c in self.v[v]], cur))
                cur, vmap = [], {}
                if f is None:
                    break
            for v in f[:3]:
                vmap.setdefault(v, len(vmap))
            cur.append((vmap[f[0]], vmap[f[1]], vmap[f[2]], f[3]))
        return out


# ---- P3: THE DEMONS -- three builds of one rigid rig ------------------------
# The archive's demons are not skinned: rig.fighter is 17 rigid joints,
# and five of them (neck, both fists, both feet) never rotate against
# their parent -- MEASURED over every clip, max deviation 0.0 -- so they
# merge into it. Twelve parts, twelve objects a demon, each placed by its
# own angles word (yaw | pitch << 10 | roll << 20, spec.OL_STRIDE).
#
# WHAT IS BAKED AND WHAT IS NOT. A joint's character-local ROTATION
# depends only on the pose; its POSITION depends on the build too (the
# brute is 1.35 tall, the heavy 0.95). So the clip table holds one packed
# angles word per part per frame and serves all three builds, and the
# cart walks the offsets through the parents at run time -- three small
# rotations a part, the same chain the GPU itself runs. That is the
# difference between 1,392 words of clips and 4,176.
#
# LEFT IS RIGHT. A shoulder's mesh in its own frame is identical on both
# sides (checked: every vertex, every colour), so the two arms and the
# two legs draw from one mesh each: eight meshes a build, not twelve.
DEM = np.load(ROOT / "assets" / "tnd" / "demons.npz")
JN = list(DEM["names"])
PARTS = (  # part, joints merged into it (root first), parent part, mesh key
    ("pelvis", ("pelvis",), None, "pelvis"),
    ("spine", ("spine",), "pelvis", "spine"),
    ("chest", ("chest", "neck"), "spine", "chest"),
    ("head", ("head",), "chest", "head"),
    ("shoulder_l", ("shoulder_l",), "chest", "shoulder"),
    ("elbow_l", ("elbow_l", "fist_l"), "shoulder_l", "elbow"),
    ("shoulder_r", ("shoulder_r",), "chest", "shoulder"),
    ("elbow_r", ("elbow_r", "fist_r"), "shoulder_r", "elbow"),
    ("hip_l", ("hip_l",), "pelvis", "hip"),
    ("knee_l", ("knee_l", "foot_l"), "hip_l", "knee"),
    ("hip_r", ("hip_r",), "pelvis", "hip"),
    ("knee_r", ("knee_r", "foot_r"), "hip_r", "knee"),
)
PN = [pt[0] for pt in PARTS]
NPART = len(PARTS)
CLIPS = ("idle", "walk", "cross", "hook", "hurt", "dead")
MOVES = DEM["moves"]                       # cross, hook: startup active recovery dmg

# archive -> zeta for vectors and for rotations: M is a reflection, so a
# rotation conjugates (R' = M R M^T) and stays a rotation
MZ = np.array(((0, -1, 0), (0, 0, 1), (1, 0, 0)), float)


def euler(R):
    """R (zeta axes) = Yaw(y) Pitch(p) Roll(r), the GPU's model order, as
    10-bit units. At the pole pitch takes it all and roll is 0."""
    p = np.arcsin(np.clip(-R[1, 2], -1, 1))
    if abs(np.cos(p)) < 1e-6:
        r, y = 0.0, np.arctan2(R[2, 0], R[0, 0])
    else:
        r = np.arctan2(R[1, 0], R[1, 1])
        y = np.arctan2(-R[0, 2], R[2, 2])
    u = [int(round(a * 1024 / (2 * np.pi))) & 1023 for a in (y, p, r)]
    return u[0] | u[1] << 10 | u[2] << 20


def rot_units(w):
    """the packed word back to a matrix, for the bake's own check"""
    y, p, r = [((w >> s) & 1023) * 2 * np.pi / 1024 for s in (0, 10, 20)]
    cy, sy, cp, sp, cr, sr = np.cos(y), np.sin(y), np.cos(p), np.sin(p), \
        np.cos(r), np.sin(r)
    Ry = np.array(((cy, 0, -sy), (0, 1, 0), (sy, 0, cy)))
    Rp = np.array(((1, 0, 0), (0, cp, -sp), (0, sp, cp)))
    Rr = np.array(((cr, -sr, 0), (sr, cr, 0), (0, 0, 1)))
    return Ry @ Rp @ Rr


def shells(tris):
    """connected pieces of a triangle soup (by shared positions): each is
    one of the archive's convex solids"""
    key = lambda v: tuple(np.round(v, 6))                      # noqa: E731
    par = {}

    def find(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for t in tris:
        ks = [key(v) for v in t]
        for k in ks[1:]:
            par[find(ks[0])] = find(k)
    return [find(key(t[0])) for t in tris]


def part_mesh(tris, cols):
    """archive-local triangles -> a Zeta mesh, every face wound OUTWARD
    from its own solid's centre. The archive drew both sides, so its
    tapers are wound inward (chest 40% outward, neck 0%); this machine
    culls, so the bake decides, solid by solid."""
    Z = tris @ MZ.T
    sid = shells(tris)
    cen = {s: Z[[i for i, x in enumerate(sid) if x == s]].reshape(-1, 3).mean(0)
           for s in set(sid)}
    b = Build()
    for t, c, s in zip(Z, cols, sid):
        ids = [b.vert(v) for v in t]
        n = np.cross(t[1] - t[0], t[2] - t[0])
        if np.dot(n, t.mean(0) - cen[s]) < 0:
            ids = [ids[0], ids[2], ids[1]]
        b.f.append((*ids, rgb(c)))
    return b.mesh()


def joint_geom(i, j):
    k = JN.index(j)
    return DEM[f"b{i}_j{k}_tris"], DEM[f"b{i}_j{k}_cols"]


def offset(i, j):
    return DEM[f"b{i}_offset"][JN.index(j)]


DMESH, DJT = [], []                    # per build: mesh syms, joint table
for i in range(3):
    meshes = {}
    for name, joints, parent, mk in PARTS:
        if mk in meshes:
            continue
        T, C = [], []
        acc = np.zeros(3)
        for n, j in enumerate(joints):          # merged joints, rigid chain
            if n:
                acc = acc + offset(i, j)
            t, c = joint_geom(i, j)
            T.append(t + acc)
            C.append(c)
        if name == "head":
            T.append(DEM[f"b{i}_spike_tris"])
            C.append(DEM[f"b{i}_spike_cols"])
        meshes[mk] = cart.data(Mesh([0, 0, 0, ONE // 8, 0, 0, 0, ONE // 8, 0], [(0, 1, 2, 0)])
                               if BASE else            # (no demon stands in the base)
                               part_mesh(np.concatenate(T), np.concatenate(C)),
                               f"demon{i}_{mk}")
    DMESH.append(meshes)

PT = cart.var("dem_pt", 3 * NPART)     # FK scratch: char-local part origins
rows_all = []
for i in range(3):
    rows = []
    for name, joints, parent, mk in PARTS:
        o = offset(i, joints[0])
        if name == "head":                     # through the merged neck
            o = o + offset(i, "neck")
        par = PN.index(parent) if parent else -1
        oz = MZ @ o
        rows += [par, int(PT) + 3 * max(par, 0)] + \
            [int(round(v * ONE)) for v in oz] + [int(DMESH[i][mk])]
    DJT.append(cart.data(Table(rows), f"demon{i}_joints"))
    rows_all.append(rows)

# the clip table: one packed angles word per part per frame
clipw, CLIP0 = [], {}
for c in CLIPS:
    CLIP0[c] = len(clipw) // NPART
    R = DEM["R_" + c]
    for f in range(len(R)):
        for name, joints, *_ in PARTS:
            clipw.append(euler(MZ @ R[f, JN.index(joints[0])] @ MZ.T))
CLIPT = cart.data(Table(clipw[:1] if BASE else clipw), "demon_clips")   # (no demon moves in the base)
CLIPN = {c: len(DEM["R_" + c]) for c in CLIPS}

# THE BAKE CHECKS ITSELF: the run-time chain, done here in floats with the
# QUANTISED angles, must put every joint where the archive's own FK did.
_err = 0.0
for i in range(3):
    for c in CLIPS:
        T = DEM["T_" + c][i]
        for f in range(len(T)):
            P = []
            for k, (name, joints, parent, mk) in enumerate(PARTS):
                o = np.array(rows_all[i][6 * k + 2:6 * k + 5]) / ONE
                if parent is None:
                    P.append(o)
                else:
                    q = PN.index(parent)
                    P.append(P[q] + rot_units(clipw[(CLIP0[c] + f) * NPART + q]) @ o)
                _err = max(_err, np.abs(P[k] - MZ @ T[f, JN.index(joints[0])]).max())
assert _err < 0.01, f"demon FK drifts {_err:.4f} units from the archive"

# ---- P19: THE CITY (games/tnd/city.py; games/tnd/docs/TND-PORT.md P19) ---------------
# The crossroads is gone: the street is a CITY, Terminal Limit's generator
# ported -- a 16x16 tree of streets, districts in order toward the core, a
# plaza at each district's heart. No geometry streams. A node shows one of
# a few PIECES, each built once here and placed as an object at the node,
# turned a quarter turn at a time (yaw 768 is a clockwise quarter: N -> E).
#
# A PIECE is a 16 x 16 tile in nine cells -- the junction, four edges, four
# corners, cut at the facade line FAC either side of the centre. Each side
# of the node is CLOSED, an ARM (a street goes on) or OPEN (inside a plaza:
# the square goes on). The junction is street; an edge is street when its
# side is not closed; a corner only when both its sides are open. A wall
# stands wherever street meets block, facing the street, on a raised
# sidewalk. A wall is FRONTS -- cut where cells meet and mid-junction, each
# its own height, colour, shop and windows -- and a front at the tile's edge
# always stands H_EDGE, so a neighbour, whatever its piece, meets it flush.
import importlib.util as _ilu                                 # noqa: E402
_cs = _ilu.spec_from_file_location("tnd_city", Path(__file__).with_name("city.py"))
city = _ilu.module_from_spec(_cs)
sys.modules["tnd_city"] = city                # (its dataclass asks for itself)
_cs.loader.exec_module(city)
CITY_SEED = 666142
CITY = city.generate(16, CITY_SEED)
CS = CITY.size
WORLD = None
# P20: A TOWN, NOT A CANYON (the player, on glass: "still feels too
# spacious ... the streets need the sidewalks like in the original. it
# should feel more like a city, town ... a tighter experience, and feeling
# overwhelmed at times"). The tile halves to 16: a block a few seconds'
# walk, a plaza 25 across, the next corner always near. Urban design's
# measures of a street that holds you -- ENCLOSURE (walls as high as the
# street is wide, or higher), HUMAN SCALE (narrow fronts, a shop at the
# foot of each), TRANSPARENCY (lit windows), COMPLEXITY (no two fronts
# alike side by side) -- are what the pieces build now, on the crossroads'
# own raised sidewalks with their curbs.
TILE = 16.0                                  # = city.BLOCK's role, a power of two
TSH = 20                                     # a node is a shift: Q16 >> TSH
assert TILE * ONE == 1 << TSH
HT = TILE / 2
CITY_LANE = 3.4                              # the centreline to the curb
FAC = CITY_LANE + 1.3                        # the facade line: 9.4 wall to wall
CURB = 0.15                                  # the sidewalk stands this high
H_EDGE = 9.0                                 # every front at a tile's edge: so
                                             # neighbours always meet flush
H_IN = (6.5, 8.0, 11.5, 13.5)                # the fronts between
SHOP_H = 2.6                                 # a shop at the foot of every front
WROWS = ((3.7, 4.6), (6.5, 7.4))             # the floors' windows
# P20b: DARK, as the crossroads was (the player: "i still like the asthetic
# from the original, it should feel dark and demonic heavy fog") -- soot
# and old brick, and the only light is ember
TOWN = ((40, 26, 26), (48, 38, 36), (30, 26, 32), (54, 32, 26), (36, 30, 28))
SHOPS = ((176, 58, 26), (16, 14, 18), (44, 40, 40), (16, 14, 18), (40, 24, 20))   # ember, glass, shutter, glass, door
WIN_LIT, WIN_DARK = (196, 70, 30), (20, 18, 22)
PAL_NEON = PALACE and os.environ.get("TND_NEON", "0") == "1"   # (turned down: "i like the old red better")
PAL_FOG = 0x1A0A2A                            # (P120: ultraviolet, where it was the town's rust dusk)
if PAL_NEON:
    # P120: NEON GOTHIC (the player's direction, 2026-12-01, games/tnd/docs/TND-DIRECTION.md: "Blackened stone and polished
    # obsidian. Electrified crimson and magenta. Ultraviolet and deep violet illumination. Electric blue and cyan
    # machinery ... A crimson cathedral should feel fundamentally different from an ultraviolet industrial chamber").
    # The plaza is the first room given its own colours: the soot and old brick go black with violet in it, what
    # burned ember burns neon -- the shops magenta, the windows crimson, the lanterns cyan -- and the air it all
    # dissolves into is ultraviolet. Colours only: the same meshes, the same words. TND_NEON=0 is the palace before.
    TOWN = ((24, 18, 28), (30, 22, 34), (18, 15, 24), (34, 20, 30), (22, 18, 26))
    SHOPS = ((236, 34, 168), (16, 14, 18), (34, 30, 40), (16, 14, 18), (30, 18, 34))
    WIN_LIT, WIN_DARK = (255, 34, 74), (14, 12, 18)
CLOSED, ARMS, OPEN = 0, 1, 2
CSTEP = [CS, 1, -CS, -1]                     # N E S W, in node numbers


def node_sides(n):
    """(N, E, S, W) of node n: CLOSED, ARMS or OPEN"""
    x, y = CITY.xy(n)
    out = []
    for dx, dy, _ in city.DIRS:
        m = (x + dx) + (y + dy) * CS
        if not (0 <= x + dx < CS and 0 <= y + dy < CS) or m not in CITY.adj[n]:
            out.append(CLOSED)
        elif CITY.plaza[n] >= 0 and CITY.plaza[n] == CITY.plaza[m]:
            out.append(OPEN)
        else:
            out.append(ARMS)
    return tuple(out)


def canon(sides):
    """-> (the canonical sides, q): sides is canon turned q clockwise
    quarters, i.e. sides[(k + q) % 4] == canon[k]"""
    best = None
    for q in range(4):
        c = tuple(sides[(k + q) % 4] for k in range(4))
        if best is None or c < best[0]:
            best = (c, q)
    return best


def piece_build(sides):
    """the piece for canonical `sides`, in archive space round the node"""
    def walkable(cx, cy):
        if cx == 0 and cy == 0:
            return True
        if cy == 0:
            return sides[1 if cx > 0 else 3] != CLOSED
        if cx == 0:
            return sides[0 if cy > 0 else 2] != CLOSED
        return sides[0 if cy > 0 else 2] == OPEN and sides[1 if cx > 0 else 3] == OPEN
    span = {-1: (-HT, -FAC), 0: (-FAC, FAC), 1: (FAC, HT)}
    cells = [(cx, cy) for cx in (-1, 0, 1) for cy in (-1, 0, 1)]
    seed_ = sum(s_ * 3 ** k for k, s_ in enumerate(sides))
    # walls: (axis, at, lo, hi, normal sign); axis 0 = a wall of constant x
    # (normal along x), 1 = of constant y; the normal faces the street
    segs = {}
    for a in cells:
        if not walkable(*a):
            continue
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b_ = (a[0] + d[0], a[1] + d[1])
            if not (b_[0] in span and b_[1] in span) or walkable(*b_):
                continue
            if d[0]:
                key, (lo, hi) = (0, FAC * d[0], -d[0]), span[a[1]]
            else:
                key, (lo, hi) = (1, FAC * d[1], -d[1]), span[a[0]]
            segs.setdefault(key, []).append((lo, hi))
    walls = []
    for (axis, at, sgn), spans in sorted(segs.items()):
        spans.sort()
        cur = list(spans[0])
        for lo, hi in spans[1:] + [(None, None)]:
            if lo is not None and abs(lo - cur[1]) < 1e-6:
                cur[1] = hi
                continue
            walls.append((axis, at, cur[0], cur[1], sgn))
            if lo is not None:
                cur = [lo, hi]
    b = Build()

    def P(axis, at, u, z):
        return (at, u, z) if axis == 0 else (u, at, z)

    def nrm(axis, sgn):
        return (sgn, 0, 0) if axis == 0 else (0, sgn, 0)

    def pick(seq, *k):
        return seq[(seed_ * 7 + sum((i + 3) * int(round(v * 10)) for i, v in enumerate(k))) % len(seq)]
    walk_w = FAC - CITY_LANE
    for wi, (axis, at, lo, hi, sgn) in enumerate(walls):
        # THE FRONTS: cut where the cells meet; one at a tile's edge stands
        # H_EDGE, the rest vary. A front has its shop, and maybe a floor of
        # windows lit or dark (two, if it stands tall)
        cuts = sorted({lo, hi} | {c for c in (-FAC, FAC) if lo + 1e-6 < c < hi - 1e-6})
        fronts = []
        for u0, u1 in zip(cuts, cuts[1:]):
            edge = abs(u0 + HT) < 1e-6 or abs(u1 - HT) < 1e-6
            h = H_EDGE if edge else pick(H_IN, at, u0, sgn, wi)
            fronts.append((u0, u1, h, pick(TOWN, at, u0, sgn), pick(SHOPS, at, u1, sgn),
                           pick((WIN_LIT, None, WIN_LIT, None, None), u0, at, sgn, wi)))
        # (P22, the base: the first wall carries the lantern, and is cut
        # under it -- light is a thing the corners carry, so there must be
        # corners where the light is)
        ul = (lo + hi) / 2 if BASE and wi == 0 else None

        def ucut(u0, u1):
            return [u0, ul, u1] if ul is not None and u0 + 1e-6 < ul < u1 - 1e-6 else [u0, u1]
        for k, (u0, u1, h, col, shop, win) in enumerate(fronts):
            zs = [CURB, SHOP_H]
            if win is not None:
                zs += [z for r in WROWS[:1 if h < 11 else 2] for z in r]
            zs.append(h)
            for j, (z0, z1) in enumerate(zip(zs, zs[1:])):
                c = shop if j == 0 else (win if j % 2 == 0 else col)
                us = ucut(u0, u1)
                for ua, ub in zip(us, us[1:]):
                    b.quad([P(axis, at, ua, z0), P(axis, at, ub, z0),
                            P(axis, at, ub, z1), P(axis, at, ua, z1)], nrm(axis, sgn), c)
            # where the next front is lower, this one's side shows: a cap
            if k + 1 < len(fronts) and fronts[k + 1][2] != h:
                hn = fronts[k + 1][2]
                out = 1 if h > hn else -1
                n = (0, out, 0) if axis == 0 else (out, 0, 0)
                b.quad([P(axis, at, u1, min(h, hn)), P(axis, at - sgn * 3.0, u1, min(h, hn)),
                        P(axis, at - sgn * 3.0, u1, max(h, hn)), P(axis, at, u1, max(h, hn))],
                       n, col if h > hn else fronts[k + 1][3])
        # THE SIDEWALK at its foot, raised, with its curb to the road
        walk_at = at + sgn * walk_w              # (toward the street: the normal)
        scuts = sorted(set(cuts) | ({ul} if ul is not None else set()))
        if BASE and axis == 1:
            # (P24: at an inside corner two walls' sidewalks lay one on the
            # other. Unlit they were one colour and it did not show; lit,
            # each at its own level, they fought for every pixel -- and law
            # and silicon settled the fight differently. The wall across
            # gives the corner to the wall along.)
            s_lo = -CITY_LANE if abs(lo + FAC) < 1e-6 else lo
            s_hi = CITY_LANE if abs(hi - FAC) < 1e-6 else hi
            scuts = sorted({s_lo, s_hi} | {c for c in scuts if s_lo < c < s_hi})
        for u0, u1 in zip(scuts, scuts[1:]):       # (cut at its fronts: a long
            b.quad([P(axis, at, u0, CURB), P(axis, walk_at, u0, CURB),   # flat face's
                    P(axis, walk_at, u1, CURB), P(axis, at, u1, CURB)],  # depth over-
                   (0, 0, 1), SIDEWALK)                                    # reads, and
            b.quad([P(axis, walk_at, u0, 0.0), P(axis, walk_at, u1, 0.0),  # loses to the
                    P(axis, walk_at, u1, CURB), P(axis, walk_at, u0, CURB)],  # ground)
                   nrm(axis, sgn), CURB_C)
    # a jutting corner's pad joins its two sidewalks, curbed on both faces
    for cx, cy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        if walkable(cx, 0) and walkable(0, cy) and not walkable(cx, cy):
            x0, x1 = sorted((cx * CITY_LANE, cx * FAC))
            y0, y1 = sorted((cy * CITY_LANE, cy * FAC))
            b.flat(x0, x1, y0, y1, CURB, SIDEWALK)
            xl, yl = cx * CITY_LANE, cy * CITY_LANE
            b.quad([(xl, y0, 0), (xl, y1, 0), (xl, y1, CURB), (xl, y0, CURB)], (-cx, 0, 0), CURB_C)
            b.quad([(x0, yl, 0), (x1, yl, 0), (x1, yl, CURB), (x0, yl, CURB)], (0, -cy, 0), CURB_C)
    # A LANTERN on the first wall, at its middle, over the sidewalk: warm.
    # (A pool of light under it read as a patch of mud: a flat colour has
    # no falloff.)
    if walls:
        axis, at, lo, hi, sgn = walls[0]
        u = (lo + hi) / 2
        o0, o1 = at, at + sgn * 0.45

        def L3(o, uu, z):
            return P(axis, o, uu, z)
        for z0, z1, c in ((3.1, 3.5, LAMP_C),):
            b.quad([L3(o1, u - .22, z0), L3(o1, u + .22, z0), L3(o1, u + .22, z1),
                    L3(o1, u - .22, z1)], nrm(axis, sgn), c)
            b.quad([L3(o0, u - .22, z0), L3(o0, u + .22, z0), L3(o1, u + .22, z0),
                    L3(o1, u - .22, z0)], (0, 0, -1), c)
        b.lamp = np.array(L3(o1, u, 3.3), float)
        # (P22 tried the pool on the road again, as a lit fan: at a distance
        # it had its falloff at last, but the machine carries light across a
        # face in SCREEN space, and under the lens the fan was a flat pale
        # slab. The lantern lights its wall and the sidewalk under it.)
    return b


LIT_AMB0 = 13                    # P22: the level the town's own dark sits at (of 32)
LIT_GLOW, LIT_GLOW_R = 0.45, 1.6   # what a burning face throws on what is by it, and how far
LIT_LAMP, LIT_LAMP_R = 1.3, 2.4    # the lantern's, by the inverse square
LIT_WALK = 0.12                    # the sidewalks', everywhere the same


def _tri_dist(p_, tri):
    """the distance from p_ to a triangle, near enough: to its corners, the
    middles of its sides and its middle"""
    a_, b_, c_ = tri
    pts = (a_, b_, c_, (a_ + b_) / 2, (b_ + c_) / 2, (c_ + a_) / 2, (a_ + b_ + c_) / 3)
    return min(float(np.linalg.norm(p_ - q_)) for q_ in pts)


def piece_light(b):
    """P22, THE BASE IS LIT (spec.OBJ_LIT). The machine lights a vertex by
    its normal against ONE direction, and does not turn the normal with the
    object -- so with the light straight down, a vertex's 'normal' is simply
    HOW LIT IT IS, whatever way its piece is turned: (0, t * 127, 0) reads
    level = AMB + DIF * t. Baked here, a corner at a time:
      what BURNS (a lit shop, a lit floor, the lantern) has corners of its
        own, fully lit;
      every other corner takes the glow of the burning faces near it
        (falling off with distance), the lantern's light by the inverse
        square, and the street's own level, which lifts the foot of every
        wall a little -- so a shop's glow climbs the wall over it and lies
        on the sidewalk at its foot;
    Faces that do not burn are stored at their LIT colour (x 32 / AMB0), so
    in the town's dark they show as they did.
    -> the mesh, for the object list with OBJ_LIT"""
    _ns = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    burn = {rgb(shade(c_, n_)) for c_ in (SHOPS[0], WIN_LIT, LAMP_C) for n_ in _ns}
    # (P25: THE WALK IS ONE LEVEL EVERYWHERE. A level a face made each stretch
    # of sidewalk its own grey, and by a lit shop a pale one -- hard-edged
    # slabs along the bottom and sides of the screen wherever the walk ran
    # under the lens: the player's "visual graphics bugs on the edges of the
    # screen". The light is the walls'; the walk stays dark stone.)
    walk = {rgb(shade(c_, n_)) for c_ in (SIDEWALK, CURB_C) for n_ in _ns}
    V = [np.array(v_, float) / ONE for v_ in b.v]              # zeta; distances are the same
    lamp = getattr(b, "lamp", None)
    lampz = None if lamp is None else W(*lamp)
    fires = [[V[i] for i in fc[:3]] for fc in b.f if fc[3] in burn]
    t = []
    for i, p_ in enumerate(V):
        v_ = 0.10 * max(0.0, 1.0 - p_[1] / 5.0)
        if lampz is not None:
            v_ += LIT_LAMP / (1.0 + float(np.sum((p_ - lampz) ** 2)) / LIT_LAMP_R ** 2)
        if fires:
            dmin = min(_tri_dist(p_, tri) for tri in fires)
            v_ += LIT_GLOW / (1.0 + (dmin / LIT_GLOW_R) ** 2)
        t.append(min(0.85, v_))
    # ONE LEVEL A FACE (P24). The first lit base carried the light smoothly
    # across each face, corner to corner -- and where a face ran past the
    # lens and was cut by the near plane, it came out in patches of green
    # and pink. The machine steps a colour across a face from one corner in
    # 1/256ths of a level a pixel, each channel on its own; a cut face's
    # corner lies thousands of pixels off the screen, so each channel's
    # rounding had grown to whole levels by the time it reached the glass
    # (and law and silicon rounded apart: P22's open mismatch). A face whose
    # corners all carry ONE level has no step at all, and is exact. So each
    # face takes the mean of its corners' light, and corners are shared
    # only between faces at the same level.
    verts, key, tl, faces = [], {}, [], []
    gain = 32 / LIT_AMB0

    def vid(i, level):
        q = int(round(min(1.0, max(0.0, level)) * 127))
        if (i, q) not in key:
            key[i, q] = len(verts)
            verts.append(b.v[i])
            tl.append(q << 8)
        return key[i, q]
    fs = list(b.f)
    k = 0
    while k < len(fs):
        grp = [fs[k]]                          # a quad is two faces sharing a side
        if k + 1 < len(fs) and fs[k + 1][3] == fs[k][3] and len(set(fs[k][:3]) & set(fs[k + 1][:3])) == 2:
            grp.append(fs[k + 1])
        col = fs[k][3]
        if col in burn:
            level = 1.0
        elif col in walk:
            level = LIT_WALK
        else:
            cs = {i for fc in grp for i in fc[:3]}
            level = sum(t[i] for i in cs) / len(cs)
            ch = [min(255, int(((col >> sh) & 255) * gain)) for sh in (16, 8, 0)]
            col = ch[0] << 16 | ch[1] << 8 | ch[2]
        for a_, b_, c_, _ in grp:
            faces.append((vid(a_, level), vid(b_, level), vid(c_, level), col))
        k += len(grp)
    assert len(verts) <= spec.MESH_NV_MAX and len(faces) <= spec.MESH_NF_MAX, (len(verts), len(faces))
    return Mesh([c for v_ in verts for c in v_], faces, colors=tl)


CURB_C, LAMP_C = (104, 100, 100), (255, 128, 52)
if PAL_NEON:
    CURB_C, LAMP_C = (70, 60, 84), (40, 224, 255)
SIDEWALK, CURB_C = ((40, 34, 48), (70, 60, 84)) if PAL_NEON else ((80, 74, 76), (90, 84, 86))
# (P25: and dark glass is not a hole -- under the grade (16, 14, 18) was
# a black rectangle in the wall)
SHOPS = tuple((30, 27, 34) if c_ == (16, 14, 18) else c_ for c_ in SHOPS)
SIDES = [node_sides(n) for n in range(CS * CS)]
KINDS = sorted({canon(s)[0] for s in SIDES})
PIECE_M = []
# W1 (games/tnd/docs/TND-WORLD-STREAM.md; the player, 2026-12-03, of the town lit and unlit side by side: "unlit if fine"): THE
# PALACE'S TOWN IS DRAWN FROM THE FAR MEMORY (spec.OBJ_CART) -- seven meshes, 4,132 words of data memory that were
# there whether or not a piece was in sight, are seven descriptors of five. A cart mesh is not lit: each face is
# stored at the colour the light AT REST gives it (the law's own sum, spec.light_of; amb 13, dif 20 -- 97% of his
# frames), so a flash and the gutter's flicker no longer touch the town. And its corners are no longer split by
# their light: 466 vertices where the lit meshes had 770. TND_TOWNLIT=1: the lit meshes, as it was.
TOWN_CART = PALACE and os.environ.get("TND_TOWNLIT") != "1"
PIECE_FAR, PIECE_NV = {}, {}      # (a piece's descriptor: its plain form in data memory; its vertices and faces)
TOWN_NEAR = 24.0                 # (a piece whose middle is nearer the lens than this is listed before the rest)


def _town_cart(m_, name_, plain_=False):
    """a lit piece (piece_light's mesh) as a cart mesh at the resting light: its descriptor's place. plain_: as a
    mesh of data memory, flat, at the same colours"""
    rest_ = [0] * spec.DMEM_WORDS
    rest_[spec.LIGHT_DIR], rest_[spec.LIGHT_AMB], rest_[spec.LIGHT_DIF] = 0x007F00, LIT_AMB0, 33 - LIT_AMB0
    sh_, at_, vs_, fs_, cs_, pf_ = 5, {}, [], [], [], []
    _ns = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    lamp_ = {rgb(shade(LAMP_C, n_)) for n_ in _ns}
    for a_, b_, c_, col_ in m_.faces:
        # (the plain form: the fronts and their caps, as they are; not the walk, its curb, a corner's pad, the lantern)
        if plain_ and (col_ in lamp_ or max(m_.verts[3 * i_ + 1] for i_ in (a_, b_, c_)) <= int(round(CURB * ONE)) + 1):
            continue
        tri_ = []
        for i_ in (a_, b_, c_):
            v_ = tuple(int(x_) for x_ in m_.verts[3 * i_:3 * i_ + 3])
            if v_ not in at_:
                at_[v_] = len(vs_)
                vs_.append(v_)
            tri_.append(at_[v_])
        assert len({m_.colors[i_] for i_ in (a_, b_, c_)}) == 1, name_       # (one level a face: P24)
        lv_ = spec.light_of(m_.colors[a_], rest_)
        r8_, g8_, b8_ = (min(255, (((col_ >> s_) & 255) * lv_) >> 5) for s_ in (16, 8, 0))
        r_, g_, bl_ = r8_ >> 3, g8_ >> 3, b8_ >> 3
        fs_.append(tri_[0] | tri_[1] << 10 | tri_[2] << 20)
        cs_.append(r_ << 10 | g_ << 5 | bl_)
        tri_.append(r_ << 19 | g_ << 11 | bl_ << 3)              # (as the far memory's five bits come back)
        pf_.append(tuple(tri_))
    if plain_:
        return int(cart.data(Mesh([((c_ + (1 << sh_ >> 1)) >> sh_) << sh_ for v_ in vs_ for c_ in v_], pf_), name_))
    v16_ = [(c_ + (1 << sh_ >> 1)) >> sh_ for v_ in vs_ for c_ in v_]
    assert len(vs_) < 1024 and max(abs(c_) for c_ in v16_) < 32768, name_
    vw_ = _halves16(v16_)
    bank_ = int(cart.cram(Table(vw_ + _halves16(cs_)), name_ + "_far"))
    fa_ = int(cart.cram(Table(fs_), name_ + "_faces"))
    d_ = int(cart.data(Table([len(vs_) | len(fs_) << 16, bank_, fa_, bank_ + len(vw_), sh_]), name_))
    PIECE_NV[d_] = (len(vs_), len(fs_))
    return d_


# A2 (the player, of the alleys: "the alleys can be more narrow, or introduce a smaller alley like connecting between
# city rows"): AN ALLEY IS THE TOWN, NARROWER -- the same piece for its sides, its fronts drawn ALLEY_W wall to wall
# (the town's streets are 9.4), its walk a curb's width; where it meets a wider street, the step is a front (a cap).
ALLEY_W = float(os.environ.get("TND_ALLEY_W", "4.4"))
FAC_N, LANE_N = ALLEY_W / 2, ALLEY_W / 2 - 0.4


def piece_narrow(sides):
    """the piece for `sides` with its fronts ALLEY_W apart, and a front across each open side's end (FAC_N..FAC)"""
    global FAC, CITY_LANE
    keep_ = (FAC, CITY_LANE)
    FAC, CITY_LANE = FAC_N, LANE_N
    try:
        b_ = piece_build(sides)
    finally:
        FAC, CITY_LANE = keep_
    col_ = TOWN[sum(sides) % len(TOWN)]
    for k_, open_ in enumerate(sides):
        if open_ == CLOSED:
            continue
        for lo_, hi_ in ((FAC_N, FAC), (-FAC, -FAC_N)):
            if k_ in (1, 3):                               # (+x, -x: a cap of constant x, facing out)
                x_ = HT if k_ == 1 else -HT
                n_ = (1, 0, 0) if k_ == 1 else (-1, 0, 0)
                pts_ = [(x_, lo_, CURB), (x_, hi_, CURB), (x_, hi_, H_EDGE), (x_, lo_, H_EDGE)]
            else:                                          # (+y, -y)
                y_ = HT if k_ == 0 else -HT
                n_ = (0, 1, 0) if k_ == 0 else (0, -1, 0)
                pts_ = [(lo_, y_, CURB), (hi_, y_, CURB), (hi_, y_, H_EDGE), (lo_, y_, H_EDGE)]
            b_.quad(pts_, n_, col_)
    return b_


CITY_FACES = 0
# P77: THE YARD'S CART SHOWS THE CITY ONLY AT ITS TITLE, from the first plaza (world 0, 0: the corner its nodes
# share); in the hall he is off the map and nothing of it is listed. A piece is listed for his node, the nodes its
# streets reach, and the nodes theirs reach (CTILE, CRING): so the kinds that can ever be drawn are those within
# two streets of that plaza -- three are taken here, every gate open. The others are carried as nothing.
_title = {v for v in range(CS * CS) if CITY.plaza[v] == 0}
for _ in range(3):
    _title |= {n + CSTEP[k] for n in _title for k in range(4) if SIDES[n][k]}
YARD_KINDS = {canon(SIDES[n])[0] for n in _title}
for kd in KINDS:
    if LAYER == 13 and kd not in YARD_KINDS:
        PIECE_M.append(int(cart.data(Mesh([0.0, 0.0, 0.0], []), "piece_" + "".join(map(str, kd)))))
        continue
    _pb = piece_build(kd)
    CITY_FACES += len(_pb.f)
    if os.environ.get("TND_PIECES"):
        print("piece", kd, "v", len(_pb.v), "welded", len({tuple(v_) for v_ in _pb.v}), "lit", piece_light(_pb).nv if BASE else 0,
              "f", len(_pb.f), "words", 2 + 3 * len(_pb.v) + 2 * len(_pb.f))
    ms = _pb.meshes()
    assert len(ms) == 1, f"piece {kd} needs {len(ms)} meshes"
    if TOWN_CART:
        # (and each piece's PLAIN form, in data memory: its fronts and their caps, no walk, no lantern
        # -- what is drawn of a piece the frame's store has no room for)
        PIECE_M.append(_town_cart(piece_light(_pb), "piece_" + "".join(map(str, kd))))
        PIECE_FAR[PIECE_M[-1]] = _town_cart(piece_light(_pb), "piece_" + "".join(map(str, kd)) + "_plain", True)
        continue
    PIECE_M.append(int(cart.data(piece_light(_pb) if BASE else ms[0],
                                 "piece_" + "".join(map(str, kd)))))
# THE ORIGIN IS THE FIRST DISTRICT'S PLAZA: its centre (the corner its four
# nodes share) is world (0, 0), where the crossroads' square was -- so the
# fight begins in an open square half again as wide, the ring of three
# where it always stood.
PX0, PY0 = CITY.plazas[0]
assert CITY.district[PX0 + PY0 * CS] == 0
OXA = PX0 * TILE + HT                     # archive x of the origin, city-wise
OYA = PY0 * TILE + HT
# THE MAP, a word a node: its sides (2 bits each, N E S W from bit 0), the
# piece's yaw (bits 8-17), the piece (bits 18-22), its district (23-26)
# and the way to the core (bits 27-28: the side its next street toward the
# core leaves by -- the pointer's road)
_cd, _cp = city._bfs(CITY.adj, CITY.core)


def side_to(a, b):
    """the side of node a that node b lies through"""
    return CSTEP.index(b - a)


# ...and the way to its own district's plaza (bits 29-30): before the
# district's horde wakes, the pointer leads there
_pl_hop = [0] * (CS * CS)
for _d in range(CITY.districts()):
    _q = [v for v in range(CS * CS) if CITY.plaza[v] >= 0 and CITY.district[v] == _d]
    _seen = set(_q)
    for v in _q:
        for m_ in CITY.adj[v]:
            if m_ not in _seen and CITY.district[m_] == _d:
                _seen.add(m_)
                _pl_hop[m_] = side_to(m_, v)
                _q.append(m_)
CMAP_W = []
for n in range(CS * CS):
    kd, q = canon(SIDES[n])
    yaw = (1024 - 256 * q) & 1023
    w = sum(s << (2 * k) for k, s in enumerate(SIDES[n]))
    hop = side_to(n, _cp[n]) if _cp[n] >= 0 else 0
    CMAP_W.append(w | yaw << 8 | KINDS.index(kd) << 18 | CITY.district[n] << 23 | hop << 27
                  | _pl_hop[n] << 29)
# START: the dead end at one end of the longest street, facing out of it
_sx, _sy = CITY.xy(CITY.start)
START_X = int(round(-(_sy * TILE - OYA) * ONE))
START_Z = int(round((_sx * TILE - OXA) * ONE))
_sk = next(k for k in range(4) if SIDES[CITY.start][k])
_fdx, _fdy, _ = city.DIRS[_sk]
START_YAW = int(round(np.arctan2(_fdy, _fdx) * 1024 / (2 * np.pi))) & 1023   # forward (-sin, cos) = (-dy, dx)
# THE GATES: the streets on the route where one district gives on to the
# next. Shut, a gate is a street whose map bits read CLOSED: the piece still
# shows the street, but the arena stops him at it and the walk draws nothing
# past it -- the gate's own wall stands there instead. Clearing district
# k - 1 opens gate k (its bits OR'd back in).
GATES = sorted((k, e) for e, k in CITY.gates.items())
NDIST = CITY.districts()
GT_W = []
for k, (a, b) in GATES:
    sa, sb = side_to(a, b), side_to(b, a)
    if CITY.district[a] > CITY.district[b]:
        a, b, sa, sb = b, a, sb, sa
    CMAP_W[a] &= ~(3 << 2 * sa)
    CMAP_W[b] &= ~(3 << 2 * sb)
    (ia, ja), (ib, jb) = CITY.xy(a), CITY.xy(b)
    # (standing where the street stops: just past the near junction -- a
    # shut side ends the street at the junction, not at the tile's edge)
    gax = ia * TILE - OXA + (ib - ia) * (FAC + 0.3)
    gay = ja * TILE - OYA + (jb - ja) * (FAC + 0.3)
    GT_W += [a, 1 << 2 * sa, b, 1 << 2 * sb, int(round(-gay * ONE)), int(round(gax * ONE)),
             0 if ia == ib else 256]
XR = 0
GT_N = 7
CMAP = cart.data(Table(CMAP_W), "city_map")
# P42: THE LAB (the player: "an empty white room, with a green and white
# checker board, grey walls: tall, checker board white and grey. Then
# having one stationary clone of the player to fight. think about it as
# tuning the fighting in this cart. Able to load n number of tiered
# enemies. stationary for now. we want to work on how the weight works
# with how they will respond to hits ... make the room wide so at the
# wall we have platforming with some moving and some structures").
# The room is not the town's: a hall four tiles wide and two deep, north
# of it, its floor and walls drawn tile by tile and its bounds one test.
# u runs across it (east), v into it (north); he begins at its south.
HALL_X, HALL_Z = -(17 * TILE + HT - OYA), 8 * TILE - HT - OXA      # its middle, in zeta's x and z
HALL_U, HALL_V, HALL_H = 2 * TILE, TILE, 12.0                      # half its width, half its depth, its walls
# P102 (the player: "get the first plaza maybe slightly bigger"). THE PALACE IS THE TOWN'S FIRST PLAZA: its
# middle (world 0, 0: the corner its four nodes share) is the room's; the bound is the plaza's own four nodes,
# 32 by 32 -- the square, and its streets' mouths a few paces in before the haze closes them. Inside it the
# town's own fronts are its walls (the arena asks the city: below).
HALL_X, HALL_Z = 0.0, 0.0
HALL_U = HALL_V = HT * 2 + 6.0                                 # ("slightly bigger": six paces down each street)
LAB_EDGE = 0.6                                                     # how near a wall a body's middle comes
_GRN, _WHT, _GRY = (60, 190, 110), (232, 232, 226), (150, 150, 154)
# P101: THE PALACE IS THE TOWN'S COLOURS -- asphalt and its paler check underfoot, brick and its shadow for the
# walls and what stands in the room -- under the town's own dusk, DENSE (below). Not yet its first plaza: the
# same room, dressed.
_GRN, _WHT, _GRY = ((20, 17, 26), (34, 28, 40), (88, 26, 92)) if PAL_NEON else ((38, 34, 40), (58, 50, 54), (104, 38, 32))
BODY_W = round(float(np.ptp(to_zeta(d["V_idle"][0])[:, 0])), 2)   # his width: the unit a body's moves are counted in
# P48 (the player, 2026-11-23: "for the boxing I think we want an exact
# left right up down flip jump, not the double press one, this is to
# quick dodge maybe two units, the none boxing is a single unit dodge").
# A UNIT IS HIS OWN WIDTH (the reactor's check). The tank's dodge is ONE,
# in six frames; the boxer's A with a direction is a FLIP that way of
# TWO, at once, low and quick -- and each ends exactly there. The dodge
# knob is that unit's length (1.0: his width).

def lab_xz(u_, v_):
    return int(round((HALL_X - v_) * ONE)), int(round((HALL_Z + u_) * ONE))

def _lab_tile(west_, east_, south_):
    """a tile of the hall, about its middle: the floor's checks, the ceiling, and the walls it has"""
    b_ = Build()
    for i_ in range(4):
        for j_ in range(4):
            x0_, y0_ = -HT + 4 * i_, -HT + 4 * j_
            b_.quad([(x0_, y0_, 0.0), (x0_ + 4, y0_, 0.0), (x0_ + 4, y0_ + 4, 0.0), (x0_, y0_ + 4, 0.0)], (0, 0, 1),
                    _GRN if (i_ + j_) % 2 == 0 else _WHT)
    b_.quad([(-HT, -HT, HALL_H), (HT, -HT, HALL_H), (HT, HT, HALL_H), (-HT, HT, HALL_H)], (0, 0, -1), (10, 6, 10) if PALACE else _WHT)
    for on_, (ax_, at_, n_) in ((west_, (0, -HT, (1, 0, 0))), (east_, (0, HT, (-1, 0, 0))), (south_, (1, -HT, (0, 1, 0)))):
        if not on_:
            continue
        for i_ in range(4):
            for j_ in range(3):
                a0_, z0_ = -HT + 4 * i_, 4 * j_
                c_ = _WHT if (i_ + j_) % 2 == 0 else _GRY
                # (P101: the walls are the town's fronts -- shutters at the street, brick over them, the windows
                # dark but for the odd one still lit)
                lit_ = (i_ * 7 + j_ * 3 + west_ * 2 + east_ * 5 + south_) % 6 == 0
                c_ = ((44, 34, 38) if i_ % 2 else (36, 28, 32)) if j_ == 0 else \
                     ((168, 98, 44) if lit_ else (24, 16, 20)) if (i_ + j_) % 2 else (104, 38, 32) if j_ == 1 else (88, 30, 28)
                pts_ = [(at_, a0_, z0_), (at_, a0_ + 4, z0_), (at_, a0_ + 4, z0_ + 4), (at_, a0_, z0_ + 4)] if ax_ == 0 else \
                       [(a0_, at_, z0_), (a0_ + 4, at_, z0_), (a0_ + 4, at_, z0_ + 4), (a0_, at_, z0_ + 4)]
                b_.quad(pts_, n_, c_)
    assert len(b_.v) <= spec.MESH_NV_MAX and len(b_.f) <= spec.MESH_NF_MAX
    return int(cart.data(b_.mesh(), f"lab_tile{int(west_)}{int(east_)}{int(south_)}"))
_t_sw = _t_s = _t_se = None     #  894 words of data memory back)
# (the north row is the south row turned half round: the checks fall the same)
LAB_TILES = [(lab_xz(-24 + 16 * i_, -8), m_, 0) for i_, m_ in enumerate((_t_sw, _t_s, _t_s, _t_se))] + \
            [(lab_xz(-24 + 16 * i_, 8), m_, 512) for i_, m_ in enumerate((_t_se, _t_s, _t_s, _t_sw))]
# THE STRUCTURES along the north wall: (u0, u1, v0, v1, its top, how it moves)
PLATS = [(-32, -26, 10, 16, 0.8, None), (-26, -20, 10, 16, 1.6, None), (-20, -12, 10, 16, 2.4, None),
         (-12, 2, 13, 16, 2.4, None),                # a ledge along the wall
         (2, 6, 12, 15, 2.4, "u"),                   # it slides ten units east and back
         (20, 26, 10, 16, 4.0, "y"),                 # it rises from 0.4 to 4.0 and sinks
         (26, 32, 10, 16, 4.0, None)]                # ...to this one
PLATS = []                          # (the hall, whole; its structures are the park's rows, below)
# (P102: what is drawn is the town's own pieces, as its streets list them -- the plaza's four nodes and the
# twelve round them, each where the town has it, turned as the town turns it, lit as the town is lit)
LAB_TILES = []
if os.environ.get("TND_DUMP_TOWN"):              # (a map of the town about the plaza, for the desk)
    import json as _json
    _json.dump([dict(n=n_, cx=OYA - (n_ // CS) * TILE, cz=(n_ % CS) * TILE - OXA, sides=SIDES[n_], plaza=int(CITY.plaza[n_]))
                for n_ in range(CS * CS) if max(abs(OYA - (n_ // CS) * TILE), abs((n_ % CS) * TILE - OXA)) < 5 * TILE],
               open(os.environ["TND_DUMP_TOWN"], "w"))
# A1 (games/tnd/docs/TND-DIRECTION.md 13, the player: "in the alleys I could feel like how its narrower. could make it
# narrow alleys and the fog on the exits"; asked what first: "One alley area"): THE STREETS THAT LEAVE THE
# PLAZA, OPENED. The town's fronts were walls already (P102: the city's own test inside the bound); the
# bound cut each street five units past the plaza. Now the bound is the plaza's nodes and the nodes its
# streets reach, ALLEY_DEPTH of them out -- the square of each, kept LAB_EDGE in only where the street goes
# on into a node not opened (the fog is over it) -- and those nodes are drawn. TND_ALLEYS=0: as it was.
ALLEYS = os.environ.get("TND_ALLEYS") != "0"
ALLEY_DEPTH = 2
_nd = {(OYA - (n_ // CS) * TILE, (n_ % CS) * TILE - OXA): n_ for n_ in range(CS * CS)}
_step = ((-TILE, 0.0), (0.0, TILE), (TILE, 0.0), (0.0, -TILE))             # N, E, S, W in the world
_open = {k_: 0 for k_, n_ in _nd.items() if CITY.plaza[n_] >= 0 and max(abs(k_[0]), abs(k_[1])) < TILE}
_q = list(_open)
while _q and ALLEYS:
    k_ = _q.pop(0)
    for si_, (dx_, dz_) in enumerate(_step):
        nk_ = (k_[0] + dx_, k_[1] + dz_)
        if SIDES[_nd[k_]][si_] != CLOSED and nk_ in _nd and nk_ not in _open and _open[k_] < ALLEY_DEPTH:
            _open[nk_] = _open[k_] + 1
            _q.append(nk_)
ALLEY_NODES = sorted(_open)
# (and one node more is DRAWN past each opened street's end, not walked: the street goes on into the fog)
_seen = set(_open)
for k_ in ALLEY_NODES if ALLEYS else ():
    for si_, (dx_, dz_) in enumerate(_step):
        if SIDES[_nd[k_]][si_] != CLOSED and (k_[0] + dx_, k_[1] + dz_) in _nd:
            _seen.add((k_[0] + dx_, k_[1] + dz_))
ALLEY_NODES = sorted(ALLEY_NODES, key=lambda k_: (_open[k_] > 0, k_))     # (A2: the plaza's squares first)
ALLEY_NPL = sum(1 for k_ in ALLEY_NODES if _open[k_] == 0)
NARROW = ALLEYS and os.environ.get("TND_NARROW") != "0"
_narrow = ({k_ for k_ in _open if _open[k_] > 0} | (_seen - set(_open))) if NARROW else set()
_pn = {}

def _piece_n(kd_):
    if kd_ not in _pn:
        pb_ = piece_narrow(kd_)
        d_ = _town_cart(piece_light(pb_), "alley_" + "".join(map(str, kd_)))
        # (its plain form -- drawn only when the frame's store has no room, in the fog -- is the wide piece's:
        # data memory has no 200 words a kind to spare)
        PIECE_FAR[d_] = PIECE_FAR[PIECE_M[KINDS.index(kd_)]]
        _pn[kd_] = d_
    return _pn[kd_]
_rects = []
for (cx_, cz_) in ALLEY_NODES:
    m_ = [-0.0625 if (cx_ + dx_, cz_ + dz_) in _open else LAB_EDGE for dx_, dz_ in _step]   # (open: a sixteenth
    #  over the shared edge -- a point ON it, the start's own line between the plaza's nodes, was in neither)
    _rects += [int(round((cx_ - HT + m_[0]) * ONE)), int(round((cx_ + HT - m_[2]) * ONE)),
               int(round((cz_ - HT + m_[3]) * ONE)), int(round((cz_ + HT - m_[1]) * ONE))]
ALLEY_T = cart.data(Table([w_ & 0xFFFFFFFF for w_ in _rects]), "alley_bound") if ALLEYS else None
for n_ in range(CS * CS):
    nx_, ny_ = n_ % CS, n_ // CS
    cx_, cz_ = OYA - ny_ * TILE, nx_ * TILE - OXA
    if max(abs(cx_), abs(cz_)) < 2 * TILE or (cx_, cz_) in _seen:
        w_ = CMAP_W[n_]
        m_ = _piece_n(KINDS[(w_ >> 18) & 31]) if (cx_, cz_) in _narrow and TOWN_CART else PIECE_M[(w_ >> 18) & 31]
        LAB_TILES.append(((int(round(cx_ * ONE)), int(round(cz_ * ONE))), m_, (w_ >> 8) & 1023,
                          spec.OBJ_CULL | (spec.OBJ_CART if TOWN_CART else spec.OBJ_LIT)))
# (P103, the player: "the boxer backflip has a weird artifact lokks like black on the bottom border". The
# town's ground rides the lens and is cut for the town's own lens -- 2.15 up, looking 7 degrees down. The
# palace's lens is the lab's: in a flip it is five units up and looks down 35, and the glass's bottom
# corners fell past the ground's nearest edge onto nothing. So the plaza has a floor of its own, in the
# world, as the hall had: nine tiles of the town's asphalt, 48 by 48 about its middle.)
_fb = Build()
_PFC = (22, 19, 28) if PAL_NEON else ASPHALT            # (P120: polished obsidian, not asphalt)
for i_ in range(4):
    for j_ in range(4):
        x0_, y0_ = -HT + 4 * i_, -HT + 4 * j_
        _fb.quad([(x0_, y0_, 0.0), (x0_ + 4, y0_, 0.0), (x0_ + 4, y0_ + 4, 0.0), (x0_, y0_ + 4, 0.0)], (0, 0, 1),
                 shade(_PFC, (0, 0, 1)) if (i_ + j_) % 2 == 0 else tuple(int(c_ * 1.08) for c_ in shade(_PFC, (0, 0, 1))))
PAL_FM = int(cart.data(_fb.mesh(), "palace_floor_tile"))
PAL_FT = cart.data(Table([c_ for i_ in (-1, 0, 1) for j_ in (-1, 0, 1) for c_ in lab_xz(TILE * i_, TILE * j_)]), "palace_floor_at")
PLAT_SLIDE, PLAT_LOW, PLAT_STEP = 10.0, 0.25, 0.3
PLAT_M = []
for k_, (u0_, u1_, v0_, v1_, top_, how_) in enumerate(PLATS):
    b_ = Build()
    w_, d_ = (u1_ - u0_) / 2, (v1_ - v0_) / 2
    b_.box(-w_, w_, -d_, d_, 0.0, top_, _GRY)
    b_.f = [(a_, bb_, c_, rgb((236, 196, 64) if how_ else _GRN) if i_ < 2 else col_) for i_, (a_, bb_, c_, col_) in enumerate(b_.f)]
    PLAT_M.append(int(cart.data(b_.mesh(), f"lab_plat{k_}")))
# P58: THE COURSE IS A FIELD. The lab's seven structures are CODE: each is
# written into every test that asks about the room (what holds him up,
# what puts him out, the arc's probe and its support, the lens, the
# arena, the drawing) -- seven times seven places, and the arc pays for
# every one of them at every step. The census (experiments/isa/) found
# the program page the binding store; so the lab can hold about as many
# structures as it has. Here the course is a FUNCTION of a station's
# number -- which movement mode it tests, how tight -- unfolded as he
# runs east into a ring of PARK_K rows in data memory, and of those only
# the PARK_NS nearest are asked about. The code is the same size for a
# course of ten stations or ten thousand; a frame's work is bounded by
# the window, not the course. (docs/ZETA-N-HYPOTHESIS.md: the window law,
# in the cart.)
#
# A STATION tests one mode. Its boxes are a template; their gaps (and a
# FLIP UP's height) are the mode's own reach, measured on this lab at P57
# with the knobs settled, times TAU -- 0.70 for the ten that teach, then
# rising to 0.94. Its first box (the ENTRY) is 0.8 high, a tap jump from
# the floor; its LAST is where it is cleared. Touch the floor between
# them and the streak is gone.
PARK_RUN, PARK_TAP, PARK_LONG, PARK_FLIP = 0.161, 3.71, 5.96, 7.7   # a frame; a tap; the long; a tap and its flip
# (measured by experiments/park/reach.py on the P58 jump: the tap 3.71 far and 1.28 up, with its flip at 8
# frames 7.69 and 3.07, the long jump 5.96 and 0.53)
PARK_TAU = (0.70, 0.78, 0.86, 0.94)
PARK_K, PARK_RW, PARK_NS, PARK_SW = 56, 16, 8, 10                   # rows, their words; slots, theirs
PARK_AHEAD, PARK_NEAR, PARK_GAP0 = 36.0, 12.0, 3.0
PARK_INVALID = 0x7FFFFFFF
STILL, SLIDES, RISES, ORB = 0, 1, 2, 3
ENTRY, LAST = 1, 2
# THREE LANES down the corridor, each its own course (the middle one teaches first): where each runs across the
# hall, and whether it is mirrored (the north lane's chimneys and ledges open toward the middle)
PARK_LANES = ((0.0, False), (12.0, True), (-12.0, False))
PARK_NEARX = 7.0                                    # (the window: a row this near him across the lanes, too)
_G, _R, _Y, _K = (60, 190, 110), (214, 58, 54), (236, 196, 64), (40, 40, 44)

def _bx(gap=0.0, gt=0.0, ln=3.0, v0=-2.0, v1=2.0, top=0.8, tt=0.0, motion=STILL, role=0, adv=True, amp=0.0):
    return dict(gap=gap, gt=gt, ln=ln, v0=v0, v1=v1, top=top, tt=tt, motion=motion, role=role, adv=adv, amp=amp)

def _orb(gap=0.0, gt=0.0, base=0.8, up=1.1, tt=0.0, dv=0.0):
    """an ORB: gold, turning, nothing to stand on -- taken by touching it. Placed from the last box's start by
            its own gap (so -half a gap's reach is over that gap), at a height above `base` a jump's top reaches"""
    return _bx(gap=gap, gt=gt, ln=0.4, v0=dv - 0.2, v1=dv + 0.2, top=base + up, tt=tt, motion=ORB, adv=False)

def _entry(ln=3.0):
    return _bx(gap=PARK_GAP0, ln=ln, role=ENTRY)
# (name, its colour, its boxes) -- the mode's colour on every top it has
_HT, _HL, _HF = -PARK_TAP / 2, -PARK_LONG / 2, -PARK_FLIP / 2      # (an orb over the middle of a gap)
PARK_STATIONS = [
    ("TAP", _G, [_entry(), _bx(gt=PARK_TAP, ln=2.0), _bx(gt=PARK_TAP, ln=2.0), _orb(-0.2, _HT),
                 _bx(gt=PARK_TAP, ln=3.0, role=LAST), _orb(-0.2, _HT)]),
    ("STEPS", _G, [_entry(), _bx(gt=1.2, top=1.9), _bx(gt=1.2, top=3.0, ln=4.0, role=LAST), _orb(2.0, base=3.0, up=1.2)]),
    ("LONG", _R, [_entry(ln=8.0), _bx(gt=PARK_LONG, ln=4.0, role=LAST), _orb(-0.2, _HL, up=0.6)]),
    ("FLIP", _R, [_entry(ln=4.0), _bx(gt=PARK_FLIP, ln=4.0, role=LAST), _orb(-0.2, _HF, up=2.6)]),
    ("FLIP UP", _R, [_entry(ln=4.0), _bx(gap=1.5, top=0.8, tt=3.0, ln=8.0, role=LAST), _orb(5.0, base=0.8, up=1.2, tt=3.0)]),
    # (a pad's pitch is a tap's rhythm: land, half a unit to press, gone -- small, and a little either side)
    ("PADS", _G, [_entry(), _bx(gt=PARK_TAP, ln=1.6, v0=-0.9, v1=0.3), _bx(gt=PARK_TAP, ln=1.6, v0=-0.3, v1=0.9),
                  _bx(gt=PARK_TAP, ln=1.6, v0=-0.9, v1=0.3), _orb(-0.2, _HT, dv=0.0),
                  _bx(gt=PARK_TAP, ln=1.6, v0=-0.3, v1=0.9, role=LAST), _orb(-0.2, _HT, dv=0.0)]),
    ("SLIDE", _Y, [_entry(), _bx(ln=3.0, motion=SLIDES, amp=8.0), _bx(gap=8.0, role=LAST), _orb(-4.2, up=1.3)]),
    ("LIFT", _Y, [_entry(), _bx(ln=4.0, top=PLAT_LOW, motion=RISES, amp=4.0 - PLAT_LOW), _bx(ln=4.0, top=4.0, role=LAST),
                  _orb(2.0, base=4.0, up=1.0)]),
    ("DROP", _R, [_entry(), _bx(top=1.6), _bx(top=2.4), _bx(gt=1.1 * PARK_FLIP, ln=5.0, top=0.4, role=LAST),
                  _orb(-0.2, -0.55 * PARK_FLIP, base=2.4, up=1.0)]),
    # (one tall wall on his right as he comes off the entry; across the lane from it, a ledge no flip reaches:
    # the kick off the wall throws him 7.2 across, rising as the flip does)
    # (A CHIMNEY: two tall walls 2.6 apart from beside the entry's end, and its far end capped by a ledge higher
    # than any flip -- climbed by kicking from wall to wall, each kick a flip's rise, six an air in the park)
    ("WALL", _K, [_bx(gap=PARK_GAP0, ln=4.0, v0=-0.6, v1=2.0, role=ENTRY), _bx(gap=-2.5, ln=13.0, v0=-1.2, v1=-0.6, top=7.5),
                  _bx(ln=13.0, v0=2.0, v1=2.6, top=7.5, adv=False),
                  _bx(gap=7.5, ln=5.5, v0=-0.6, v1=2.0, top=4.4, tt=0.2, adv=False, role=LAST),
                  _orb(4.5, base=0.0, up=3.6, dv=0.7)]),
    # THE COMBINATIONS: the modes run together
    ("HIGH", _G, [_entry(), _bx(top=1.9), _bx(top=3.0), _bx(gt=PARK_TAP, ln=2.0, top=3.0), _orb(-0.2, _HT, base=3.0),
                  _bx(gt=PARK_TAP, ln=2.0, top=3.0), _orb(-0.2, _HT, base=3.0), _bx(gt=PARK_TAP, ln=3.0, top=3.0, role=LAST)]),
    ("CHAIN", _R, [_entry(), _bx(gt=PARK_TAP, ln=2.5), _bx(gt=PARK_FLIP, ln=3.0), _orb(-0.2, _HF, up=2.6),
                   _bx(gt=PARK_TAP, ln=3.0, role=LAST)]),
    ("RIDES", _Y, [_entry(), _bx(ln=3.0, motion=SLIDES, amp=8.0),
                   _bx(gap=8.0, ln=4.0, top=PLAT_LOW, motion=RISES, amp=4.0 - PLAT_LOW), _bx(ln=4.0, top=4.0, role=LAST),
                   _orb(2.0, base=4.0, up=1.0)]),
    ("TOWER", _R, [_entry(ln=4.0), _bx(gap=1.5, top=0.8, tt=2.6, ln=8.0), _bx(gap=1.5, top=0.8, tt=5.2, ln=8.0, role=LAST),
                   _orb(5.0, base=0.8, up=1.2, tt=5.2)]),
]
# P70: THE YARD (the player, 2026-11-24: "design a new lab room, something that would be a good playground
# for the full moveset" -- and, of the design: "looks fine get to work"). The lab's hall, 64 by 32, and in
# it the park's ROWS -- not unfolded as he runs but written once, a table: the room is data. First cut:
#   THE RING   its middle, flat, four posts at its corners; the double and the elite stand in it
#   THE TRACK  a lane round the walls, the run's stations laid along it: taps, steps, a flip down, a slider
#              (south, going east); pads (east, north); a chimney, a deck, a lift, a ledge, a flip down
#              (north, going west); steps and a tower (west, south) -- and round again
#   THE RANGE  a lane north of the ring: a firing pad at its west, bodies down it at 5, 8, 10, 11.5 and 12.6 (a round flies 13)
# Its kinds are its colours: green a plain jump, red a power move, yellow a mover, black a wall, blue a mark.
_B = (60, 110, 214)
PARK_STATIONS = [("JUMP", _G, []), ("POWER", _R, []), ("MOVER", _Y, []), ("WALL", _K, []), ("MARK", _B, [])]
YG, YR, YY, YK, YB = range(5)
_S0, _S1, _N0, _N1, _E0, _E1, _W0, _W1 = -15.0, -11.0, 11.0, 15.0, 27.0, 31.0, -31.0, -27.0
_TG, _FG, _SG = 0.70 * PARK_TAP, 0.70 * PARK_FLIP, 0.70 * 1.2            # (the park's first tightness)

def _yb(u0, u1, v0, v1, top, kind=YG, motion=STILL, amp=0.0, ph=0):
    return dict(u0=u0, u1=u1, v0=v0, v1=v1, top=top, kind=kind, motion=motion, amp=amp, ph=ph)

def _yo(u, v, h):
    return dict(u0=u - 0.2, u1=u + 0.2, v0=v - 0.2, v1=v + 0.2, top=h, kind=YG, motion=ORB, amp=0.0, ph=0)
YARD_BOXES = [_yb(su_ * 6.5 - 0.3, su_ * 6.5 + 0.3, sv_ * 5.5 - 0.3, sv_ * 5.5 + 0.3, 1.3, YK)      # the ring's posts
              for su_ in (-1, 1) for sv_ in (-1, 1)]
YARD_BOXES += [_yb(-24.0, -22.0, 7.5, 9.5, 0.06, YB)]                                              # the firing pad
# the south side, going east: the corner, three taps, two steps up, the flip down, the slider, the corner
_u = -26.0
YARD_BOXES += [_yb(-31.0, _u, _S0, _S1, 0.8)]
for ln_ in (2.0, 2.0, 3.0):
    YARD_BOXES += [_yb(_u + _TG, _u + _TG + ln_, _S0, _S1, 0.8), _yo(_u + _TG / 2, -13.0, 1.9)]
    _u += _TG + ln_
for ln_, top_ in ((3.0, 1.9), (4.0, 3.0)):
    YARD_BOXES += [_yb(_u + _SG, _u + _SG + ln_, _S0, _S1, top_)]
    _u += _SG + ln_
YARD_BOXES += [_yo(_u + 0.55 * _FG, -13.0, 3.6), _yb(_u + 1.1 * _FG, _u + 1.1 * _FG + 5.0, _S0, _S1, 0.4, YR)]
_u += 1.1 * _FG + 5.0
YARD_BOXES += [_yb(_u + 2.0, _u + 5.0, _S0, _S1, 0.8), _yb(_u + 5.0, _u + 8.0, _S0, _S1, 0.8, YY, SLIDES, 8.0),
               _yo(_u + 12.0, -13.0, 2.1), _yb(_u + 16.0, 31.0, _S0, _S1, 0.8)]
assert _u + 16.0 < 27.0, _u
# the east side, going north: four pads, a little either side, and the corner
_v = _S1
for k_ in range(4):
    o_ = 0.3 if k_ % 2 else -0.3
    YARD_BOXES += [_yb(28.4 + o_, 29.6 + o_, _v + _TG, _v + _TG + 1.6, 0.8)] + ([_yo(29.0, _v + _TG / 2, 1.9)] if k_ % 2 else [])
    _v += _TG + 1.6
assert _v + _TG < _N0, _v
YARD_BOXES += [_yb(26.0, 31.0, _v + _TG, _N1, 0.8)]
# the north side, going west: the chimney (two walls 2.6 apart, a cap between them no flip reaches), a low deck,
# the lift, its ledge, the flip down, the corner
YARD_BOXES += [_yb(14.0, 27.0, 11.4, 12.0, 7.5, YK), _yb(14.0, 27.0, 14.6, 15.2, 7.5, YK), _yb(14.0, 19.5, 12.0, 14.6, 4.54, YK),
               _yo(22.5, 13.3, 3.6), _yb(2.0, 10.0, _N0, _N1, 0.4, YR),
               _yb(-3.0, 1.0, _N0, _N1, PLAT_LOW, YY, RISES, 4.0 - PLAT_LOW, 256), _yb(-7.5, -3.5, _N0, _N1, 4.0),
               _yo(-5.5, 13.0, 5.0), _yb(-7.5 - 1.1 * _FG - 5.0, -7.5 - 1.1 * _FG, _N0, _N1, 0.4, YR)]
_u = -7.5 - 1.1 * _FG - 5.0
assert _u - _TG > -26.0, _u
YARD_BOXES += [_yb(-31.0, _u - _TG, _N0, _N1, 0.8)]
# the west side, going south: two steps up, the tower (a tap and the flip), and down to the first corner
YARD_BOXES += [_yb(_W0, _W1, _N0 - _SG - 3.0, _N0 - _SG, 1.9), _yb(_W0, _W1, _N0 - 2 * _SG - 7.0, _N0 - 2 * _SG - 3.0, 3.0),
               _yb(_W0, _W1, _N0 - 2 * _SG - 7.0 - 1.5 - 8.0, _N0 - 2 * _SG - 7.0 - 1.5, 3.0 + 0.70 * 3.0, YR),
               _yo(-29.0, _N0 - 2 * _SG - 7.0 - 5.5, 3.0 + 0.70 * 3.0 + 1.2)]
assert _N0 - 2 * _SG - 7.0 - 1.5 - 8.0 > _S1 + 1.0
assert len(YARD_BOXES) <= PARK_K, len(YARD_BOXES)
YARD_BOXES = [dict(YARD_BOXES[0], u0=90.0, u1=91.0, v0=90.0, v1=91.0)]     # one, far out of it, for the tables)
# P121: ROOM. ...and it kept the yard's 56 rows' words for that one: 896 of data memory, the most of any
# table in the palace. A ring of eight is the window's own size.
PARK_K = 8
PARK_TUTOR = tuple(range(14))                       # the middle lane's first fourteen: each kind once, in order
PARK_KINDS = len(PARK_STATIONS)
PARK_SHIFT = 8                                      # (a box's corner, 16 bits << 8: to 127 units)

def _q(v_):
    return int(round(v_ * ONE))

def _park_box_mesh(ln_, w_, h_):
    b_ = Build()
    b_.box(-ln_ / 2, ln_ / 2, -w_ / 2, w_ / 2, 0.0, h_, _GRY)
    return b_

# every box has one topology: the faces' stream is ONE; a box's corners and a mode's colours are chosen by offset
_ref = _park_box_mesh(1.0, 1.0, 1.0)
PARK_NV, PARK_NF = len(_ref.v), len(_ref.f)
PARK_FSRC = cart.cram(Table([a_ | b_ << 10 | c_ << 20 for a_, b_, c_, _ in _ref.f]), "park_faces")
_cols = []
for _nm, _top, _ in PARK_STATIONS:
    _c = [rgb((*_top,)) if i_ < 2 else col_ for i_, (_, _, _, col_) in enumerate(_ref.f)]
    _cols += _halves16([((c_ >> 19 & 31) << 10) | ((c_ >> 11 & 31) << 5) | (c_ >> 3 & 31) for c_ in _c])
PARK_CW = len(_cols) // PARK_KINDS
_cols += _halves16([((c_ >> 19 & 31) << 10) | ((c_ >> 11 & 31) << 5) | (c_ >> 3 & 31)
                    for c_ in [rgb((255, 214, 40))] * 2 + [rgb((214, 150, 20))] * (len(_ref.f) - 2)])
PARK_CSRC = cart.cram(Table(_cols), "park_colours")
_tpl, _verts, PARK_KSTART, PARK_KCNT = [], [], [], []
for _nm, _top, _boxes in PARK_STATIONS:
    PARK_KSTART.append(len(_tpl))
    PARK_KCNT.append(len(_boxes))
    for b_ in _boxes:
        shape_ = len(_verts) // 4
        for lv_ in range(4):
            tau_ = _q(PARK_TAU[lv_])
            lo_ = _q(b_["top"]) + ((_q(b_["tt"]) * tau_) >> 16)
            h_ = (lo_ + _q(b_["amp"])) if b_["motion"] == RISES else _q(0.4) if b_["motion"] == ORB else lo_
            m_ = _park_box_mesh(b_["ln"], b_["v1"] - b_["v0"], h_ / ONE)
            assert [f_[:3] for f_ in m_.f] == [f_[:3] for f_ in _ref.f], "a box of another topology"
            _verts.append(_halves16([(c_ + (1 << PARK_SHIFT >> 1)) >> PARK_SHIFT for v_ in m_.v for c_ in v_]))
        (x0_, _), (x1_, _) = lab_xz(0, b_["v1"]), lab_xz(0, b_["v0"])
        _tpl.append([_q(b_["gap"]), _q(b_["gt"]), _q(b_["ln"]), x0_, x1_, _q(b_["top"]), _q(b_["tt"]),
                     b_["motion"] | b_["role"] << 2 | int(b_["adv"]) << 8, _q(b_["amp"]), shape_])
for b_ in YARD_BOXES:                           # (a box its own corners: the room is one tightness)
    h_ = (b_["top"] + b_["amp"]) if b_["motion"] == RISES else 0.4 if b_["motion"] == ORB else b_["top"]
    m_ = _park_box_mesh(b_["u1"] - b_["u0"], b_["v1"] - b_["v0"], h_)
    assert [f_[:3] for f_ in m_.f] == [f_[:3] for f_ in _ref.f], "a box of another topology"
    _verts.append(_halves16([(c_ + (1 << PARK_SHIFT >> 1)) >> PARK_SHIFT for v_ in m_.v for c_ in v_]))
PARK_VW = len(_verts[0])
assert all(len(v_) == PARK_VW for v_ in _verts)
PARK_VSRC = cart.cram(Table([w_ for v_ in _verts for w_ in v_]), "park_corners")
# THE RING: a row a box -- its bounds in the room (x0 x1 z0 z1, z as generated), its low top and how far it
# moves, what it is (motion | role << 2 | station's mode << 4 | station << 8), its phase, its cart mesh's five
# words, and this frame's slide, top and the slide's step (for him, riding it)
R_X0, R_X1, R_Z0, R_Z1, R_LO, R_AMP, R_INFO, R_PH, R_DESC, R_DZ, R_TOP, R_DD = 0, 1, 2, 3, 4, 5, 6, 7, 8, 13, 14, 15
_rows0 = [0] * (PARK_K * PARK_RW)
for r_ in range(PARK_K):
    _rows0[r_ * PARK_RW + R_Z0] = PARK_INVALID
for r_, b_ in enumerate(YARD_BOXES):            # (the room: a row a box, written once)
    w_ = [0] * PARK_RW
    (w_[R_X0], _), (w_[R_X1], _) = lab_xz(0, b_["v1"]), lab_xz(0, b_["v0"])
    (_, w_[R_Z0]), (_, w_[R_Z1]) = lab_xz(b_["u0"], 0), lab_xz(b_["u1"], 0)
    w_[R_LO] = w_[R_TOP] = _q(b_["top"])
    w_[R_AMP], w_[R_PH] = _q(b_["amp"]), b_["ph"]
    w_[R_INFO] = b_["motion"] | b_["kind"] << 4
    w_[R_DESC:R_DESC + 5] = [PARK_NV | PARK_NF << 16, int(PARK_VSRC) + PARK_VW * r_, int(PARK_FSRC),
                             int(PARK_CSRC) + PARK_CW * (PARK_KINDS if b_["motion"] == ORB else b_["kind"]), PARK_SHIFT]
    _rows0[r_ * PARK_RW:(r_ + 1) * PARK_RW] = w_
PARK_ROWS = cart.data(Table(_rows0), "park_rows")
# THE WINDOW: the nearest rows' bounds, as the tests read them -- raw, then out by a body's reach (0.35), the top,
# the row; an empty slot's x0 and X0 are past everything, so its first test fails
S_X0, S_X1, S_Z0, S_Z1, S_XX0, S_XX1, S_ZZ0, S_ZZ1, S_TOP, S_ID = range(PARK_SW)
PARK_SLOTS = cart.data(Table([PARK_INVALID if f_ in (S_X0, S_XX0) else 0 for _ in range(PARK_NS) for f_ in range(PARK_SW)]),
                       "park_slots")

def SLC(s_, f_):
    return int(PARK_SLOTS) + s_ * PARK_SW + f_
(PARK_GZ, PARK_GN, PARK_HEAD, PARK_RA, PARK_RI, PARK_SN, PARK_SB, PARK_BI, PARK_BC, PARK_KIND, PARK_LVL, PARK_TAUV,
 PARK_PZ0, PARK_T0, PARK_CUR, PARK_DONE) = (cart.var("park_" + k_) for k_ in (
    "gen_z", "gen_n", "head", "ra", "ri", "sn", "sb", "bi", "bc", "kind", "lvl", "tau", "prev_z0", "t0", "cur", "done"))
PARK_ST, PARK_ROLE = cart.var("park_st"), cart.var("park_role")
PARK_GZL = cart.data(Table([0] * len(PARK_LANES)), "park_lane_z")
PARK_GNL = cart.data(Table([0] * len(PARK_LANES)), "park_lane_n")
PARK_LANE, PARK_LXV, PARK_LMV, PARK_LCV, PARK_M, PARK_ORBS = (cart.var("park_" + k_) for k_ in (
    "lane", "lane_x", "lane_m", "lane_c", "motion", "orbs"))

def _absl(g_):
    """( v -- |v| )"""
    a_ = g_.label("pkabs")
    g_.emit("dup").push(0).emit("lt", f"jz {a_}").push(0).emit("swap", "sub")
    g_.mark(a_)

def _rf(g_, f_):
    """( -- v ) this row's field"""
    g_.load(PARK_RA).push(f_).emit("add", "loadi")

def _wf(g_, f_):
    """( v -- ) into this row's field"""
    g_.load(PARK_RA).push(f_).emit("add", "storei")

def park_unfold(g_):
    """THE COURSE, A STATION A FRAME: while the next station starts within PARK_AHEAD of him, it is
            unfolded into the ring -- its mode the tutor's for the first ten, then a hash of its number; its
            tightness rising every eight; each box's gap its base plus TAU times the mode's reach"""
    return
    u_ = g_.label("pkgen")
    for l_, (lv_, mir_) in enumerate(PARK_LANES):             # (the first lane whose course is too short ahead)
        g_.load(int(PARK_GZL) + l_).load(PZ).push32(_q(PARK_AHEAD)).emit("add", "lt", f"jz {u_}_n{l_}")
        g_.set(PARK_LANE, l_).push32(_q(lv_)).store(PARK_LXV).set(PARK_LMV, int(mir_))
        g_.push32(lab_xz(0, 0)[0] * 2 - _q(lv_)).store(PARK_LCV)
        g_.load(int(PARK_GZL) + l_).store(PARK_GZ).load(int(PARK_GNL) + l_).store(PARK_GN).emit(f"jmp {u_}_go")
        g_.mark(f"{u_}_n{l_}")
    g_.emit(f"jmp {u_}")
    g_.mark(f"{u_}_go")
    g_.load(PARK_LANE).emit(f"jz {u_}_l0")
    g_.load(PARK_GN).emit("shr 3").push(1).emit("add", f"jmp {u_}_lv")              # (the side lanes: harder at once)
    g_.mark(f"{u_}_l0")
    g_.load(PARK_GN).push(len(PARK_TUTOR)).emit("lt", f"jz {u_}_h")
    g_.push(int(PARK_TUT)).load(PARK_GN).emit("add", "loadi").store(PARK_KIND).set(PARK_LVL, 0).emit(f"jmp {u_}_k")
    g_.mark(f"{u_}_h")
    g_.load(PARK_GN).push(len(PARK_TUTOR)).emit("sub", "shr 3").push(1).emit("add")
    g_.mark(f"{u_}_lv")
    g_.emit("dup").push(3).emit("swap", "lt", f"jz {u_}_m3", "drop").push(3)       # (min 3)
    g_.mark(f"{u_}_m3")
    g_.store(PARK_LVL)
    g_.load(PARK_GN).emit("shl 2").load(PARK_LANE).emit("or").push32(0x9E3779B1).emit("mul", "dup", "shr 15", "xor", "shr 4")
    g_.push(0xFFFF).emit("and").push(PARK_KINDS).emit("mul", "shr 16").store(PARK_KIND)
    g_.mark(f"{u_}_k")
    g_.push(int(PARK_TAU_T)).load(PARK_LVL).emit("add", "loadi").store(PARK_TAUV)
    g_.push(int(PARK_KS)).load(PARK_KIND).emit("add", "loadi").store(PARK_BI)
    g_.push(int(PARK_KC)).load(PARK_KIND).emit("add", "loadi").store(PARK_BC)

    def tf_(k_):
        g_.load(PARK_BI).push(k_).emit("add", "loadi")
    g_.mark(f"{u_}_b")                                         # a box: the ring's next row
    g_.load(PARK_HEAD).push(PARK_RW).emit("mul").push(int(PARK_ROWS)).emit("add").store(PARK_RA)
    g_.addi(PARK_HEAD, 1)
    g_.load(PARK_HEAD).push(PARK_K).emit("eq", f"jz {u_}_hk")
    g_.set(PARK_HEAD, 0)
    g_.mark(f"{u_}_hk")
    tf_(1)
    g_.load(PARK_TAUV).emit("mulq")
    tf_(0)
    g_.emit("add").store(PARK_T0)                              # its gap
    tf_(7)
    g_.push(256).emit("and", f"jz {u_}_same")                  # (beside the last: the same stretch)
    g_.load(PARK_GZ).load(PARK_T0).emit("add").store(PARK_PZ0)
    g_.load(PARK_PZ0)
    tf_(2)
    g_.emit("add").store(PARK_GZ)
    g_.load(PARK_PZ0).emit(f"jmp {u_}_z")
    g_.mark(f"{u_}_same")                                      # (beside: from the last's start, by its own gap)
    g_.load(PARK_PZ0).load(PARK_T0).emit("add")
    g_.mark(f"{u_}_z")
    g_.emit("dup")
    _wf(g_, R_Z0)
    tf_(2)
    g_.emit("add")
    _wf(g_, R_Z1)
    g_.load(PARK_LMV).emit(f"jz {u_}_nm")                     # (the lane: moved across; the north one mirrored)
    g_.load(PARK_LCV)
    tf_(4)
    g_.emit("sub")
    _wf(g_, R_X0)
    g_.load(PARK_LCV)
    tf_(3)
    g_.emit("sub")
    _wf(g_, R_X1)
    g_.emit(f"jmp {u_}_xd")
    g_.mark(f"{u_}_nm")
    tf_(3)
    g_.load(PARK_LXV).emit("sub")
    _wf(g_, R_X0)
    tf_(4)
    g_.load(PARK_LXV).emit("sub")
    _wf(g_, R_X1)
    g_.mark(f"{u_}_xd")
    tf_(6)
    g_.load(PARK_TAUV).emit("mulq")
    tf_(5)
    g_.emit("add", "dup")
    _wf(g_, R_LO)
    _wf(g_, R_TOP)
    tf_(8)
    _wf(g_, R_AMP)
    tf_(7)
    g_.push(15).emit("and").load(PARK_KIND).emit("shl 4", "or")
    g_.load(PARK_GN).emit("shl 2").load(PARK_LANE).emit("or", "shl 8", "or")      # (a station: its number, its lane)
    _wf(g_, R_INFO)
    g_.load(PARK_GN).emit("shl 2").load(PARK_LANE).emit("or").push(97).emit("mul")
    tf_(7)
    g_.push(3).emit("and").push(RISES).emit("eq").push(256).emit("mul", "add")    # (a lift half a turn from its
    g_.push(511).emit("and")                                                       # slider: down as it arrives)
    _wf(g_, R_PH)
    g_.push32(PARK_NV | PARK_NF << 16)
    _wf(g_, R_DESC)
    tf_(9)
    g_.push(4).emit("mul").load(PARK_LVL).emit("add").push(PARK_VW).emit("mul").push32(int(PARK_VSRC)).emit("add")
    _wf(g_, R_DESC + 1)
    g_.push32(int(PARK_FSRC))
    _wf(g_, R_DESC + 2)
    tf_(7)
    g_.push(3).emit("and").push(ORB).emit("eq", f"jz {u_}_kc")
    g_.push(PARK_KINDS).emit(f"jmp {u_}_cc")                   # (an orb: gold)
    g_.mark(f"{u_}_kc")
    g_.load(PARK_KIND)
    g_.mark(f"{u_}_cc")
    g_.push(PARK_CW).emit("mul").push32(int(PARK_CSRC)).emit("add")
    _wf(g_, R_DESC + 3)
    g_.push(PARK_SHIFT)
    _wf(g_, R_DESC + 4)
    for k_ in (R_DZ, R_DD):
        g_.push(0)
        _wf(g_, k_)
    g_.load(PARK_BI).push(PARK_TPLW).emit("add").store(PARK_BI)
    g_.load(PARK_BC).push(1).emit("sub", "dup").store(PARK_BC).emit(f"jz {u_}_e", f"jmp {u_}_b")
    g_.mark(f"{u_}_e")
    g_.addi(PARK_GN, 1)
    g_.load(PARK_GZ).push(int(PARK_GZL)).load(PARK_LANE).emit("add", "storei")     # (back to its lane)
    g_.load(PARK_GN).push(int(PARK_GNL)).load(PARK_LANE).emit("add", "storei")
    g_.mark(u_)

def park_ring(g_):
    """THE RING MOVES and THE WINDOW IS CHOSEN: every row's slide or rise by the lab's clock (the lab's
            own wave: 48 frames still at each end of 256 one way), and the first PARK_NS rows within PARK_NEAR
            of him copied, bounds as the tests read them, into the window"""
    wv_ = g_.label("pkwave")
    g_.emit(f"jmp {wv_}_over")
    g_.mark(wv_)                                               # ( t -- 0..1 in Q16 )
    g_.push(511).emit("and", "dup").push(256).emit("lt", f"jz {wv_}_t", f"jmp {wv_}_u")
    g_.mark(f"{wv_}_t")
    g_.push(511).emit("swap", "sub")
    g_.mark(f"{wv_}_u")
    g_.push(48).emit("sub", "dup").push(0).emit("lt", f"jz {wv_}_a")
    g_.emit("drop").push(0)
    g_.mark(f"{wv_}_a")
    g_.emit("dup").push(160).emit("lt", f"jz {wv_}_b", f"jmp {wv_}_c")
    g_.mark(f"{wv_}_b")
    g_.emit("drop").push(160)
    g_.mark(f"{wv_}_c")
    g_.push(26214).emit("mul", "shr 6", "ret")
    g_.mark(f"{wv_}_over")
    for s_ in range(PARK_NS):
        g_.push32(PARK_INVALID).store(SLC(s_, S_X0)).push32(PARK_INVALID).store(SLC(s_, S_XX0))
    g_.set(PARK_SN, 0).push32(int(PARK_ROWS)).store(PARK_RA).set(PARK_RI, 0)
    lp_ = g_.label("pkring")
    g_.mark(lp_)
    _rf(g_, R_Z0)
    g_.push32(PARK_INVALID).emit("eq", f"jz {lp_}_v", f"jmp {lp_}_nx")
    g_.mark(f"{lp_}_v")
    _rf(g_, R_INFO)
    g_.push(3).emit("and", "dup", f"jz {lp_}_st")
    g_.emit("dup").push(ORB).emit("eq", f"jz {lp_}_no")
    g_.emit("drop")                                            # AN ORB: within reach of his body, taken
    _rf(g_, R_Z0)
    _rf(g_, R_Z1)
    g_.emit("add", "shr 1").load(PZ).emit("sub")
    _absl(g_)
    g_.push(_q(0.7)).emit("lt", f"jz {lp_}_nx")
    _rf(g_, R_X0)
    _rf(g_, R_X1)
    g_.emit("add", "shr 1").load(PX).emit("sub")
    _absl(g_)
    g_.push(_q(0.7)).emit("lt", f"jz {lp_}_nx")
    _rf(g_, R_TOP)
    g_.load(F["py"]).load(PGH).emit("add", "sub").store(PARK_T0)          # (its height over his feet)
    g_.push(_q(-0.4)).load(PARK_T0).emit("lt", f"jz {lp_}_nx")
    g_.load(PARK_T0).push(_q(2.0)).emit("lt", f"jz {lp_}_nx")
    g_.push32(PARK_INVALID)
    _wf(g_, R_Z0)
    g_.addi(PARK_ORBS, 1).set(SG_T["st"], 0)                   # (the step's thud: it is his)
    g_.emit(f"jmp {lp_}_nx")
    g_.mark(f"{lp_}_no")
    g_.push(SLIDES).emit("eq", f"jz {lp_}_lift")
    g_.load(LABT)
    _rf(g_, R_PH)
    g_.emit("add", f"call {wv_}")
    _rf(g_, R_AMP)
    g_.emit("mulq", "dup")                                     # (its slide now; the step from the last)
    _rf(g_, R_DZ)
    g_.emit("sub")
    _wf(g_, R_DD)
    _wf(g_, R_DZ)
    g_.emit(f"jmp {lp_}_sel")
    g_.mark(f"{lp_}_lift")
    g_.load(LABT)
    _rf(g_, R_PH)
    g_.emit("add", f"call {wv_}")
    _rf(g_, R_AMP)
    g_.emit("mulq")
    _rf(g_, R_LO)
    g_.emit("add")
    _wf(g_, R_TOP)
    g_.emit(f"jmp {lp_}_sel")
    g_.mark(f"{lp_}_st")
    g_.emit("drop")
    g_.mark(f"{lp_}_sel")
    _rf(g_, R_Z0)
    _rf(g_, R_DZ)
    g_.emit("add").store(PARK_T0)
    g_.load(PARK_T0).load(PZ).push32(_q(PARK_NEAR)).emit("add", "lt", f"jz {lp_}_nx")
    g_.load(PZ).push32(_q(PARK_NEAR)).emit("sub")
    _rf(g_, R_Z1)
    _rf(g_, R_DZ)
    g_.emit("add", "lt", f"jz {lp_}_nx")
    g_.load(PX).push32(_q(PARK_NEARX)).emit("sub")
    _rf(g_, R_X1)
    g_.emit("lt", f"jz {lp_}_nx")
    _rf(g_, R_X0)
    g_.load(PX).push32(_q(PARK_NEARX)).emit("add", "lt", f"jz {lp_}_nx")
    g_.load(PARK_SN).push(PARK_NS).emit("lt", f"jz {lp_}_nx")
    g_.load(PARK_SN).push(PARK_SW).emit("mul").push(int(PARK_SLOTS)).emit("add").store(PARK_SB)

    def sf_(k_):
        g_.load(PARK_SB).push(k_).emit("add", "storei")
    m_ = _q(0.35)
    _rf(g_, R_X0)
    g_.emit("dup")
    sf_(S_X0)
    g_.push(m_).emit("sub")
    sf_(S_XX0)
    _rf(g_, R_X1)
    g_.emit("dup")
    sf_(S_X1)
    g_.push(m_).emit("add")
    sf_(S_XX1)
    g_.load(PARK_T0).emit("dup")
    sf_(S_Z0)
    g_.push(m_).emit("sub")
    sf_(S_ZZ0)
    _rf(g_, R_Z1)
    _rf(g_, R_DZ)
    g_.emit("add", "dup")
    sf_(S_Z1)
    g_.push(m_).emit("add")
    sf_(S_ZZ1)
    _rf(g_, R_TOP)
    sf_(S_TOP)
    g_.load(PARK_RI)
    sf_(S_ID)
    g_.addi(PARK_SN, 1)
    g_.mark(f"{lp_}_nx")
    g_.load(PARK_RA).push(PARK_RW).emit("add").store(PARK_RA)
    g_.addi(PARK_RI, 1)
    g_.load(PARK_RI).push(PARK_K).emit("lt", f"jz {lp_}_e", f"jmp {lp_}")
    g_.mark(f"{lp_}_e")

def park_draw(g_):
    """the corridor's tiles where the lens is (snapped to the checks), and every row the lens can see, each
            a cart mesh: its corners and its mode's colours chosen by two offsets in its own descriptor"""
    g_.load(spec.CAM_Z).push32(_q(HALL_Z)).emit("sub", "shr 20", "shl 20").push32(_q(HALL_Z) + _q(8.0)).emit("add").store(PARK_T0)
    for k_ in (() if YARD else range(-2, 4)):                  # (the yard is the hall: its tiles are the lab's)
        for rx_, yaw_ in ((lab_xz(0, -8.0)[0], 0), (lab_xz(0, 8.0)[0], 512)):
            lt_ = g_.label("pktile")
            g_.push32(rx_).store(VIS["cx"]).load(PARK_T0).push32(_q(16.0 * k_)).emit("add").store(VIS["cz"])
            g_.push(int(round((PIECE_CY - 2.15) * ONE))).store(VIS["cy"]).push(int(round(PIECE_R * ONE))).store(VIS["r"])
            g_.emit(f"call {L_VIS}", f"jz {lt_}")
            g_.object(NOBJ, PARK_TILE, lambda h, v_=rx_: h.push32(v_), 0,
                      lambda h, k2_=k_: h.load(PARK_T0).push32(_q(16.0 * k2_)).emit("add"), yaw_, spec.OBJ_CULL)
            g_.mark(lt_)
    for k_ in (() if YARD else (-2.5, 3.5)):
        for v_ in (-8.0, 8.0):
            g_.object(NOBJ, PARK_CAP, lambda h, x_=lab_xz(0, v_)[0]: h.push32(x_), 0,
                      lambda h, k2_=k_: h.load(PARK_T0).push32(_q(16.0 * k2_)).emit("add"), 0, 0)
    g_.push32(int(PARK_ROWS)).store(PARK_RA).set(PARK_RI, 0)
    dl_ = g_.label("pkdraw")
    g_.mark(dl_)
    _rf(g_, R_Z0)
    g_.push32(PARK_INVALID).emit("eq", f"jz {dl_}_v", f"jmp {dl_}_nx")
    g_.mark(f"{dl_}_v")
    g_.load(NOBJ).push(OL_CAP - 4).emit("lt", f"jz {dl_}_nx")       # (room left in the object list)
    _rf(g_, R_Z0)
    _rf(g_, R_Z1)
    g_.emit("add", "shr 1").load(spec.CAM_Z).emit("sub")
    _absl(g_)
    g_.push32(_q(40.0)).emit("lt", f"jz {dl_}_nx")               # (past the haze: nothing to see)
    _rf(g_, R_X0)
    _rf(g_, R_X1)
    g_.emit("add", "shr 1").store(VIS["cx"])
    _rf(g_, R_Z0)
    _rf(g_, R_Z1)
    g_.emit("add", "shr 1")
    _rf(g_, R_DZ)
    g_.emit("add", "dup").store(VIS["cz"]).store(PARK_T0)
    _rf(g_, R_TOP)
    g_.emit("shr 1").push(int(2.15 * ONE)).emit("sub").store(VIS["cy"])
    _rf(g_, R_Z1)
    _rf(g_, R_Z0)
    g_.emit("sub")
    _rf(g_, R_X1)
    _rf(g_, R_X0)
    g_.emit("sub", "add", "shr 1").push32(_q(2.0)).emit("add").store(VIS["r"])
    g_.emit(f"call {L_VIS}", f"jz {dl_}_nx")

    def x_(h):
        _rf(h, R_X0)
        _rf(h, R_X1)
        h.emit("add", "shr 1")

    def y_(h):                                                 # (a lift's mesh is its whole height, sunk)
        _rf(h, R_TOP)
        _rf(h, R_LO)
        h.emit("sub")
        _rf(h, R_INFO)
        h.push(3).emit("and").push(RISES).emit("eq")
        _rf(h, R_AMP)
        h.emit("mul", "sub")
        _rf(h, R_INFO)                                         # (an orb: at its height)
        h.push(3).emit("and").push(ORB).emit("eq")
        _rf(h, R_LO)
        h.emit("mul", "add")

    def ang_(h):                                               # (an orb turns)
        _rf(h, R_INFO)
        h.push(3).emit("and").push(ORB).emit("eq").load(LABT).push(12).emit("mul").push(1023).emit("and", "mul")
    g_.object(NOBJ, lambda h: h.load(PARK_RA).push(R_DESC).emit("add"), x_, y_, lambda h: h.load(PARK_T0),
              ang_, spec.OBJ_CART | spec.OBJ_CULL)
    g_.addi(YCF, PARK_NF)
    g_.mark(f"{dl_}_nx")
    g_.load(PARK_RA).push(PARK_RW).emit("add").store(PARK_RA)
    g_.addi(PARK_RI, 1)
    g_.load(PARK_RI).push(PARK_K).emit("lt", f"jz {dl_}_e", f"jmp {dl_}")
    g_.mark(f"{dl_}_e")

def park_streak(g_):
    """THE STREAK: standing on a station's entry begins it; standing on its last box, not having touched the
            floor since, clears it (once); the floor in between ends the streak"""
    st_ = g_.label("pkstreak")
    g_.load(F["py"]).emit(f"jz {st_}_g", f"jmp {st_}")
    g_.mark(f"{st_}_g")
    g_.push(0).load(PSI).emit("lt")                            # (0 < PSI + 1: on a row)
    g_.load(PSI).push(0).emit("eq", "or", f"jz {st_}_fl")
    g_.push(int(PARK_ROWS) + R_INFO).load(PSI).push(PARK_RW).emit("mul", "add", "loadi").emit("dup", "shr 8").store(PARK_ST)
    g_.emit("shr 2").push(3).emit("and").store(PARK_ROLE)
    g_.load(PARK_ROLE).push(ENTRY).emit("and", f"jz {st_}_ne")
    g_.load(PARK_ST).load(PARK_DONE).emit("eq", f"jz {st_}_go", f"jmp {st_}_ne")
    g_.mark(f"{st_}_go")
    g_.load(PARK_ST).store(PARK_CUR).set(CRS, 1)
    g_.mark(f"{st_}_ne")
    g_.load(PARK_ROLE).push(LAST).emit("and", f"jz {st_}")
    g_.load(CRS).push(1).emit("eq", f"jz {st_}")
    g_.load(PARK_ST).load(PARK_CUR).emit("eq", f"jz {st_}")
    g_.set(CRS, 2).addi(CRST, 1).load(PARK_ST).store(PARK_DONE)
    g_.load(CRSB).load(CRST).emit("lt", f"jz {st_}")
    g_.load(CRST).store(CRSB).emit(f"jmp {st_}")
    g_.mark(f"{st_}_fl")                                       # the floor: a station begun is lost
    g_.load(CRS).push(1).emit("eq", f"jz {st_}")
    g_.set(CRS, 0).set(CRST, 0)
    g_.mark(st_)

def park_streak_draw(g_):
    """top middle: the streak (white while a station is under way, gold when one is cleared); under it, B and
            the best"""
    def dg_(cell_, at_, n_):
        g_.load(cell_).store(TX["j"])
        for i_ in range(n_ - 1, -1, -1):
            g_.load(TX["j"]).push(205).emit("mul", "shr 11", "dup").store(TX["r"])
            g_.push(10).emit("mul").load(TX["j"]).emit("swap", "sub").push(FONT_CH.index("0")).emit("add").store(at_ + i_)
            g_.load(TX["r"]).store(TX["j"])
    cd_ = g_.label("pkdraw_s")
    g_.load(PARK_ORBS).emit(f"jz {cd_}")                       # (the orbs taken, gold, under it)
    dg_(PARK_ORBS, int(STR_PO) + 2, 3)
    for k_, v_ in (("str", int(STR_PO)), ("x", 140), ("y", 52), ("sc", 2), ("rgb", 0xFFD628)):
        g_.set(TX[k_], v_)
    g_.emit(f"call {L_TEXT}")
    g_.mark(cd_)
LAB_START = lab_xz(0, -11)
# WHO STANDS THERE (the knob): slots 0 the elite, 1 the common, 2-5 the horde, 6 the clone
LAB_WHO = (0b1000000, 0b1000001, 0b1000110, 0b0000001, 0b0001111, 0b0111111)
LAB_MARK = [lab_xz(u_, 2.0) for u_ in (-4, 4, -8, 8, -12, 12, 0)]
LAB_YAW, LAB_FACE = 256, 768                                       # he begins facing north; they, south
# he begins south of the ring, facing north into it. WHO STANDS (the knob): everyone -- the elite and the double
# in the ring, the common and the horde down the range; then the ring alone, the range alone, the double alone
LAB_START = lab_xz(0.0, -8.5)
# P71: ...and whether they FIGHT (bit 7): everyone, fighting; the ring's two, fighting; the range, standing (to be
# shot at); everyone, standing; the double alone, fighting; all but the double, fighting
LAB_WHO = (0b11111111, 0b11000001, 0b00111110, 0b01111111, 0b11000000, 0b10111111)
# (THE RANGE: a round flies 13 units, tapped or charged -- so they stand 5, 8, 10, 11.5 and 12.6 from the pad, the
# last at the end of its reach; and each on a bearing of its own from it -- -14.6, +7.8, -4.0, +4.0 and 0 degrees
# -- so the near ones do not stand in front of the far)
LAB_MARK = [lab_xz(3.5, -1.0), lab_xz(-18.0, 7.2), lab_xz(-15.0, 9.6), lab_xz(-13.0, 7.8), lab_xz(-11.5, 9.3), lab_xz(-10.4, 8.5),
            lab_xz(0.0, 2.5)]
# (P100: the palace's marks: an arc before him, eight units from the room's middle -- he begins 8.5 south of it)
LAB_MARK = [lab_xz(8.0 * float(np.cos(np.radians(a_))), 8.0 * float(np.sin(np.radians(a_)))) for a_ in (90, 20, 55, 125, 160, 37, 143)]
PAL_MID, PAL_CLEAR = lab_xz(0.0, 0.0), 6.0
WHO_T = cart.data(Table(LAB_WHO), "lab_who_is")
# WHAT A BLOW DOES, a move a row (the jab, the cross, the hooks, the haymaker, the two uppercuts, a round, a charged one):
# how fast it sends a body of the clone's weight (a frame), and how fast it throws one up
# (P43: the cross is the string's FOURTH, the right jab: it sends the body two and a half units -- out of a fifth's reach)
KNOCK_T = cart.data(Table([int(v_ * ONE) for v_ in (0.04, 0.30, 0.11, 0.11, 0.26, 0.05, 0.05, 0.04, 0.12, 0.01, 0.05)]), "lab_knock_by_move")   # (...then the pass's stun, and its tackle)
LIFT_T = cart.data(Table([int(v_ * ONE) for v_ in (0, 0, 0, 0, 0.04, 0.17, 0.20, 0, 0, 0, 0)]), "lab_lift_by_move")
INVM_T = cart.data(Table([int(v_ * ONE) for v_ in (1.0, 1.25, 1.6, 1.6, 1.6, 1.6, 1.0)]), "lab_invmass")   # one over each one's own weight
_wk = ("weight", int(0.9 * ONE), int(0.1 * ONE), int(0.4 * ONE), 3 * ONE)     # (the knob, as KNOBS_LAB has it)
INVW_LO = (_wk[3] - _wk[1]) // _wk[2]                              # the weight knob's lowest notch
INVW_T = cart.data(Table([int(ONE * ONE / (_wk[1] + n_ * _wk[2])) for n_ in range(INVW_LO, (_wk[4] - _wk[1]) // _wk[2] + 1)]),
                   "lab_invweight")
KGLYPH = cart.data(Table([FONT_CH.index(c_) for c_ in "0123456789ABCDE" + ("FL" if PALACE else "")]), "knob_glyphs")
LIFT_MAX = int(0.24 * ONE)                     # the fastest a body rises: 2.4 units up at the lab's gravity
HM_STUN, HM_TACKLE = 9, 10                     # KNOCK_T's rows for the pass's blows
CQ_REACH = int(2.6 * ONE)                      # a round fired at a body nearer than this is a CLOSE-QUARTERS shot
# P46: WHERE IT LANDS (the player, 2026-11-23: "use the zeta see where the
# hits and shots land. make the damagae and reaction to the hit be based
# on where it lands ... a gun in hand with the aim at an angle when
# lookuing up and down. The goal is to make it easier to land the shot
# where it needs to either punch or gunshot"). A body is three parts by
# the height a blow or a round meets it at, above its own feet: the HEAD
# (0), the BODY (1), the LEGS (2). The spot he chooses under the lock is
# a height ON the target; his upper half BENDS AT THE WAIST to it, so
# the gun's line and his fist go there for real.
ZONE_HEAD, ZONE_LEGS, ZONE_TOP = int(1.18 * ONE), int(0.70 * ONE), int(1.55 * ONE)
WAIST = ONE                                    # where his two halves meet (CUT)
# the waist's bend for a BLOW at each spot (1024 a turn): high, a touch back; mid, the clip as it was drawn (a jab is at
# the head, the cross at the body); low, thirty degrees down -- a jab lands on the body
AIM_FIST_T = cart.data(Table([-16 & 0xFFFFFFFF, 0, 84]), "lab_aim_fist")
# (the head and the body send it as the move does -- what he tuned stands: four jabs land, the cross puts it out of
# a fifth's reach -- and the legs hardly at all)
ZKNOCK_T = cart.data(Table([int(v_ * ONE) for v_ in (1.0, 1.0, 0.3)]), "lab_zone_knock")   # how a zone sends it...
ZLIFT_T = cart.data(Table([ONE, ONE, 0]), "lab_zone_lift")                                 # ...throws it up...
ZLEAN_T = cart.data(Table([45, 0, 0]), "lab_zone_lean")                                    # ...and snaps it back
TRIP = 50                                      # frames a body taken off its legs lies
GUN_KICK = 6                                   # frames the gun rides up after a round
# HIS HAND, a pose of the gun's two clips: the twelve vertices that are farthest forward when the gun is up
assert base["gun_charged"] == base["gun"] + NPOSE["gun"]
_hid = np.argsort(to_zeta(d["V_gun"][4])[:, 2])[-12:]
if "HAND_R" in d.files:                        # (B2: the new body names its gun hand: the piece is in THAT fist)
    _hid = np.asarray(d["HAND_R"])
_hand = [to_zeta(V_)[_hid].mean(0) for V_ in list(d["V_gun"]) + list(d["V_gun_charged"])]
HAND_GUNS = len(_hand)
# P91: in the one-body poses the hold is taken at places before HIM, so his hand is in one place for each
# height of the draw (to a hundredth; three at the lock-out, over the stride): four entries more. And each of
# the gun's own eighteen frames is the height its hand is nearest.
GB_FAM = (("run", "gb_run"), ("acro_leap", "gb_leap"), ("acro_leap_l", "gb_leap_l"), ("acro_land", "gb_land"))
GB_N = len(d["RAISE"])
_gh = [np.mean([to_zeta(V_)[_hid].mean(0) for _, gb_ in GB_FAM
                for V_ in d["V_" + gb_][s_ * (len(d["V_" + gb_]) // GB_N):(s_ + 1) * (len(d["V_" + gb_]) // GB_N)]], axis=0) for s_ in range(GB_N)]
_hand += _gh
# the gun's own eighteen frames as heights of the draw: the draw's first four low (the clip's are still
# leaving the guard), HELD READY at the second (frame 4, where the button holds it: his hand at 1.09),
# LOCKED OUT through the shot (5 to 10), then down through the third to the ready again -- not to the
# holster and back up, as the clip's own tail goes
# (state 0 is the hold HALF-TAKEN: the frame the gun comes to hand -- and, below, the two it goes from it)
GB_STATE = [0, 1, 1, 1, 2, 4, 4, 4, 4, 4, 4, 3, 3, 2, 2, 2, 2, 2]
assert len(GB_STATE) == len(d["V_gun"]) and max(GB_STATE) < GB_N
# S4: the strafe's one body at the same five heights (games/tnd/tools/tnd_strafebody.py) -- his hand at each, over the
# boxer's steps: five entries more, so the gun is drawn in it (S3's had none: "the gun is not there")
SG_N = len(d["V_sg_fwd"]) // 16                                  # (heights 1..4: M2 dropped the half-taken)
SG_HAND0 = len(_hand)
_hand += [np.mean([to_zeta(V_)[_hid].mean(0) for k_ in ("fwd", "back", "left", "right")
                   for V_ in d["V_sg_" + k_][s_ * 16:(s_ + 1) * 16]], axis=0) for s_ in range(SG_N)]
if "HAND_R" in d.files:                        # (B2: ...its grip down through the fist: the piece's own origin is the grip's top)
    _hand = [np.asarray(h_, float) + np.array((0.0, 0.05, 0.0)) for h_ in _hand]
HAND_T = cart.data(Table([int(round(float(c_) * ONE)) for h_ in _hand for c_ in h_]), "lab_hand")
HAND_N, HAND_UP, HAND_OUT = len(_hand), int(round(float(_hand[4][1]) * ONE)), int(0.36 * ONE)
if os.environ.get("TND_BODY"):
    # (the player, 2026-12-06: "the gun is missing when hold aiming": the held ready's hand is 0.357 ahead on the
    #  slimmer body -- it was 0.37 -- and the piece is drawn only past HAND_OUT, 0.36. A margin, not a coincidence.)
    HAND_OUT = int(0.30 * ONE)
# P117 (the player: "fix the laser on the boxer side jump gun shoot"): HIS HAND THROUGH A FLIP. In a flip his
# hand is not "out" (P90), and the laser began at the standing gun's place -- half a unit ahead of his feet
# at his hand's standing height -- while his body was upside down beside it. The same twelve vertices, a
# word a pose of the three flips (right, up, ahead of his feet; 1/128 of a unit, ten bits each).
_fseq = ("flip_fwd", "flip_back", "flip_cart")
assert base["flip_back"] == base["flip_fwd"] + NPOSE["flip_fwd"] and base["flip_cart"] == base["flip_back"] + NPOSE["flip_back"]
_fh = [to_zeta(V_)[_hid].mean(0) for s_ in _fseq for V_ in d["V_" + CLIP_OF.get(s_, s_)]]
assert max(abs(float(c_)) for h_ in _fh for c_ in h_) < 3.9
FLIPHAND_N = len(_fh)
FLIPHAND_T = cart.data(Table([sum((int(round(float(c_) * 128)) & 1023) << (10 * k_) for k_, c_ in enumerate(h_)) for h_ in _fh]), "palace_flip_hand")
YFH = cart.var("palace_flip_hand_on")
_gb = Build()                                  # the gun: a slide and a grip (archive axes: x ahead, y left, z up), about his hand
if os.environ.get("TND_BODY"):
    # B2 (the player, 2026-12-06: "more like a real gun look too"; the premise: "its just his fists and a glock"): A
    # SERVICE PISTOL'S SHAPE -- a square slide over a lighter frame, the grip raked back in two steps to its magazine's
    # foot, a trigger guard, a notch at the back and the red blade at the front. A little smaller than the old block.
    _SL, _FR = (40, 42, 50), (24, 24, 28)
    _gb.box(-0.050, 0.170, -0.016, 0.016, 0.020, 0.058, _SL)                      # the slide
    _gb.box(-0.036, 0.158, -0.014, 0.014, 0.000, 0.020, _FR, top=False)           # the frame under it, its dust cover
    _gb.box(-0.052, 0.006, -0.015, 0.015, -0.062, 0.000, _FR, top=False)          # the grip, raked back...
    _gb.box(-0.070, -0.012, -0.015, 0.015, -0.124, -0.062, _FR, top=False)        # ...to the magazine's foot
    _gb.box(0.006, 0.070, -0.008, 0.008, -0.046, -0.036, _FR)                     # the trigger guard's bow
    _gb.box(0.060, 0.070, -0.008, 0.008, -0.036, 0.000, _FR, top=False)           # ...and its front
    _gb.box(-0.046, -0.034, -0.014, 0.014, 0.058, 0.067, (14, 14, 16))            # the rear sight
    _gb.box(0.150, 0.160, -0.005, 0.005, 0.058, 0.068, (255, 60, 40))             # its front sight
else:
    _gb.box(-0.05, 0.24, -0.024, 0.024, 0.0, 0.06, (46, 50, 60))
    _gb.box(-0.06, 0.005, -0.02, 0.02, -0.14, 0.0, (22, 22, 26), top=False)
    _gb.box(0.20, 0.235, -0.008, 0.008, 0.06, 0.075, (255, 60, 40))               # its front sight
GUN_M = int(cart.data(_gb.mesh(), "lab_gun"))
_lb = Build()                                  # where he will land: a small lozenge lying on the floor
# (P53, the player: "make those dots for jumping yellow" -- the gun's are red, the jump's yellow)
_lb.quad([(-0.17, 0.0, 0.03), (0.0, -0.17, 0.03), (0.17, 0.0, 0.03), (0.0, 0.17, 0.03)], (0, 0, 1), (255, 214, 30))
LAND_M = int(cart.data(_lb.mesh(), "lab_land"))
ZONE_MESH = (lambda: cart.data(Table([HOT_M, SPARK_M, DOT_M]), "lab_zone_mesh"))       # (made once those exist)
GATE_T = cart.data(Table(GT_W or [0]), "gates")
_gb = Build()                      # the gate: a wall of bars across the street,
for i in range(7):                 # red and black, seen from both sides
    x0, x1 = -FAC + 2 * FAC * i / 7, -FAC + 2 * FAC * (i + 1) / 7
    col = (190, 28, 24) if i % 2 == 0 else (14, 10, 12)
    _gb.quad([(x0, 0, 0.0), (x1, 0, 0.0), (x1, 0, 11), (x0, 0, 11)], (0, 1, 0), col)
                                   # (one side: the gate is drawn unculled)
GATE_M = int(cart.data(_gb.mesh(), "gate"))
# P21: A KEY A DISTRICT, in the middle of its plaza -- found, picked up
# with the jab, and carried to the district's gate, which the jab then
# unlocks. (In the layers above, something will be holding it.)
KEYPOS = cart.data(Table([c for (kx_, ky_) in CITY.plazas[:NDIST] for c in (
    int(round(-(ky_ * TILE + HT - OYA) * ONE)), int(round((kx_ * TILE + HT - OXA) * ONE)))]),
    "keypos")
_kb = Build()
_kv = [np.array(v_) for v_ in ((0.26, 0, 0), (-0.26, 0, 0), (0, 0, 0.26), (0, 0, -0.26),
                               (0, 0.42, 0), (0, -0.42, 0))]      # (zeta: y up)
for a_, b_, c_ in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
    t_ = [_kv[a_], _kv[b_], _kv[c_]]
    ids = [_kb.vert(v_) for v_ in t_]
    n_ = np.cross(t_[1] - t_[0], t_[2] - t_[0])
    if np.dot(n_, sum(t_)) < 0:
        ids = [ids[0], ids[2], ids[1]]
    k_ = 0.62 + 0.38 * (len(_kb.f) % 4) / 3
    _kb.f.append((*ids, rgb((int(240 * k_), int(196 * k_), int(60 * k_)))))
KEY_M = int(cart.data(_kb.mesh(), "key"))
# THE DISTRICTS' DUSK -- the opus, toward the core: black, white, yellow,
# red (nigredo, albedo, citrinitas, rubedo). The fog takes the colour of
# the district he stands in.
_opus = [(0x4C, 0x1C, 0x2A), (0x6A, 0x24, 0x20), (0x76, 0x2E, 0x14), (0x8E, 0x16, 0x0C)]
# (P20b: the opus kept, sunk into the crossroads' blood -- 0x6A2420 is the
# second -- a haze a little LIGHTER than the soot walls, so it reads as
# fog the street dissolves into, not as the dark)
# (black is a bruise, not black: a black dusk sank every wall into the
# sky -- measured on the first city frames, against the old 0x6A2420)


def _dusk(d):
    t = d / max(1, NDIST - 1) * (len(_opus) - 1)
    k = min(int(t), len(_opus) - 2)
    f = t - k
    c = [round(a + (b - a) * f) for a, b in zip(_opus[k], _opus[k + 1])]
    return c[0] << 16 | c[1] << 8 | c[2]


DUSK = cart.data(Table([_dusk(d) for d in range(15)] + [0x141A18 if L7 else _dusk(15)]), "dusk")   # (15: the bunker's rooms)
_aw = []                           # the pointer's eight ways, then none: a
for k in range(8):                 # triangle a way, at the top of the screen
    th = k * np.pi / 4             # (0 ahead, clockwise; screen y is down)
    ux, uy = np.sin(th), -np.cos(th)
    cx_, cy_ = 160, 40
    pts = [(cx_ + 10 * ux, cy_ + 10 * uy), (cx_ - 5 * ux + 6 * uy, cy_ - 5 * uy - 6 * ux),
           (cx_ - 5 * ux - 6 * uy, cy_ - 5 * uy + 6 * ux)]
    _aw += [int(round(c)) for pt in pts for c in pt] + [0xE8C040]
_aw += [0] * spec.DL_STRIDE
ARROWS = cart.data(Table(_aw), "arrows")
CT_MAX = 12                     # pieces a frame, at most
TOWN_FOG_END = 17.5 + 0.25      # (W0: the depth the palace's fog is whole at -- FOG_NEAR 1.5 + 16 << FOG_SHIFT 9 -- and a hair)
FOG_FROM, FOG_FULL = 2.0, 34.0   # P20b: a HEAVY haze, from his heels to two nodes on
PIECE_CY, PIECE_R = 6.5, 13.5   # a piece's bounding sphere: centre height, radius
PIECE_T = cart.data(Table(PIECE_M), "pieces")

CT = {k: cart.var("ct_" + k) for k in ("n", "x", "z", "w", "c", "k", "n1", "w1", "bk")}
CTLIST = cart.var("ct_list", CT_MAX)


def city_node(g, xcell, zcell):
    """( -- ) CT n, CT w for the zeta point (xcell, zcell): -1 off the map"""
    if YARD and xcell == PX and zcell == PZ:
        # P77: THE HALL IS OFF THE MAP (asserted where the yard is laid out): for him, in the game, the answer is
        # always -1 -- and forge.reach, seeing the constant, drops every "on the map" the yard carried
        for g_ in (g.progs if hasattr(g, "progs") else (g,)):
            if g_ is P_GAME:
                g_.set(CT["n"], -1)
            else:
                _city_node(g_, xcell, zcell)
        return
    _city_node(g, xcell, zcell)


def _city_node(g, xcell, zcell):
    off = g.label("cnoff")
    g.load(zcell).push32(int((OXA + HT) * ONE)).emit("add")        # u = ax
    g.emit("dup").push(0).emit("lt", f"jz {off}_a", "drop", f"jmp {off}")
    g.mark(f"{off}_a")
    g.emit("dup").push32(int(CS * TILE * ONE)).emit("lt", f"jz {off}_b")
    g.emit(f"shr {TSH}")
    g.push32(int((OYA + HT) * ONE)).load(xcell).emit("sub")         # v = ay
    g.emit("dup").push(0).emit("lt", f"jz {off}_c", "drop", "drop", f"jmp {off}")
    g.mark(f"{off}_c")
    g.emit("dup").push32(int((CS + XR) * TILE * ONE)).emit("lt", f"jz {off}_d")     # (P40: and the rooms' rows)
    g.emit(f"shr {TSH}", "shl 4", "add", "dup").store(CT["n"])
    g.push(int(CMAP)).emit("add", "loadi").store(CT["w"])
    g.emit(f"jmp {off}_e")
    g.mark(f"{off}_d")
    g.emit("drop")
    g.mark(f"{off}_b")
    g.emit("drop")
    g.mark(off)
    g.set(CT["n"], -1)
    g.mark(f"{off}_e")




# 0.2 BELOW the street: everything that stands on the ground (paint at
# 0.04, curbs, feet) must read nearer than the ground at the same pixel,
# and a long face's interpolated depth over-reads -- so the ground is
# lowered until it always loses, at a cost of under a sixteenth of fog.
GROUND_Y = -0.6                  # (P20b: was -0.2; the near rings read true depth now)
G_NEAR = 4.0


def ground_mesh():
    """THE GROUND RIDES THE CAMERA. Measured on silicon, the ten asphalt
    faces walked 110k-189k pixels a frame -- the rasteriser walks every
    pixel of a triangle's bounding box, and a near-clipped quad fans into
    triangles each boxing most of the lower screen. But the camera's
    height, pitch and roll never change, so the visible ground is always
    the same trapezoid IN CAMERA SPACE, and this mesh is placed at the
    camera with the camera's yaw every frame:
      NEAR  one triangle, apex behind the bottom of the screen, base 15
            units out. Its screen-clipped box is wholly covered, so it
            walks 1x its pixels, not 2-4x. Depth is interpolated
            linearly in screen space, which over-reads a ground plane's
            depth -- so it can never hide what stands on it -- and the
            fog starts at 15, so nothing in it is fogged either way.
      FAR   four rings, 15 to 60, vertices at true depth so the fog
            ramp reads right (the error inside a ring is under half a
            sixteenth).
    Model space is camera space: x right, z forward, y = 0 the ground."""
    pit = 20 * 2 * np.pi / 1024
    vz = lambda z: 2.15 * np.sin(pit) + z * np.cos(pit)          # noqa: E731
    half = lambda z: spec.W / 2 / spec.FOCAL * vz(z) * 1.3       # noqa: E731
    V, F = [], []
    col = rgb(shade(ASPHALT, (0, 0, 1)))

    def v(x, z):
        V.append((x, GROUND_Y, z))
        return len(V) - 1

    def tri(a, b, c):
        P = [np.array(V[i]) for i in (a, b, c)]
        if np.cross(P[1] - P[0], P[2] - P[0])[1] < 0:     # face UP
            b, c = c, b
        F.append((a, b, c, col))
    apex = v(0.0, 1.0)
    # the sides must clear the bottom screen corners (2.93 out, 1.98 wide)
    # (P20b: the haze starts at 2 now, so the near triangle stops at 4 and
    # rings carry the fog's true depth from there -- one triangle to 15 drew
    # a step in the fog where it met the rings)
    w4 = (G_NEAR - 1.0) * 3.0 / (2.93 - 1.0)
    l4, r4 = v(-w4, G_NEAR), v(w4, G_NEAR)
    tri(apex, l4, r4)
    rings = (G_NEAR, 7.0, 11.0, 15.0, 20.0, 27.0, 36.0, 60.0)   # past the fog (34)
    prev = (l4, r4)
    for z in rings[1:]:
        cur = (v(-half(z), z), v(half(z), z))
        tri(prev[0], prev[1], cur[1])
        tri(prev[0], cur[1], cur[0])
        prev = cur
    g_ = 32 / LIT_AMB0
    lc = rgb(tuple(min(255, int(c_ * g_)) for c_ in shade(ASPHALT, (0, 0, 1))))
    return Mesh([int(round(c * ONE)) for p_ in V for c in p_],
                [(a_, b_, c_, lc) for a_, b_, c_, _ in F], colors=[0] * len(V))
    return Mesh([int(round(c * ONE)) for p_ in V for c in p_], F)


GROUND_M = int(cart.data(ground_mesh(), "ground"))
# P21b: THE SKY IS THE HAZE (the player: "the skybox the black rn to be
# the deepest color of the fog"). The frame clears to CLEAR_RGB, a
# constant of the machine; but a face past the fog's far end IS the fog's
# colour, whatever the district's. So the sky is one triangle riding the
# camera like the ground, 60 out: wide enough that the screen's clip of
# it is wholly covered (its box walks 1x), and behind everything.
SKY_M = int(cart.data(Mesh([int(round(c * ONE)) for v_ in (
    (-120.0, -2.0, 60.0), (120.0, -2.0, 60.0), (0.0, 60.0, 60.0)) for c in v_],
    [(0, 2, 1, 0)]), "sky"))
# P21b: HIS SHADOW (OBJ_BLEND's first use here): a dark blot under him,
# half through, so his weight sits on the street -- and one under the key
_sv = [(0.0, 0.01, 0.0)] + [(0.36 * np.cos(a_), 0.01, 0.27 * np.sin(a_))
                            for a_ in np.arange(8) * np.pi / 4]
SHADOW_M = int(cart.data(Mesh([int(round(c * ONE)) for v_ in _sv for c in v_],
                              [(0, 1 + (k + 1) % 8, 1 + k, 6 << spec.BLEND_A_SHIFT)
                               for k in range(8)]), "shadow"))

# THE AWARE MARKER (tear.py _AWARE): a small gold tetrahedron over every
# demon that has you inside its frontal cone and so can swing -- the ones
# without one are facing the wrong way, the gaps to move through.


def tetra_mesh(size, col):
    V = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], float) * size
    F_ = []
    for a, b, c in ((0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)):
        P = V[[a, b, c]]
        n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.dot(n, P.mean(0)) < 0:
            b, c = c, b
        n = n / np.linalg.norm(n)
        k = 0.7 + 0.3 * max(0.0, n[1])                    # lit from above
        F_.append((a, b, c, rgb(tuple(min(255, int(ch * k)) for ch in col))))
    return Mesh([int(round(c * ONE)) for v in V for c in v], F_)


AWARE_M = int(cart.data(tetra_mesh(0.10, (255, 210, 80)), "aware"))
# P15: THE SPARK (tear.py 3218, the impact burst). Where a fist lands, for
# six frames: a white-hot tetrahedron drawn twice, tumbling against itself
# -- the archive's burst grows through twelve sizes, and an object on this
# machine cannot be scaled, so this one turns instead. Its cells: where,
# and how many frames are left.
# (P29: in shadow boxing the spark marks WHERE THE FIST LANDED -- a point, so small)
SPARK_M = int(cart.data(tetra_mesh(0.09 if L2 else 0.20, (255, 244, 214) if not GRIT_ON else (70, 4, 7)), "spark_m"))
SPARK_FOR = 6
SPK = cart.var("spark", 4)
# P34: THE GUN'S LINE, SEEN. The sight is a row of red beads from him to
# where the shot will land -- as many beads as rounds in the gun -- and a
# red point ON that place (white-hot when the shot is charged). The
# bullet is a streak a unit and a half long, lying along its way.
GUN_RANGE = 13.0                # (the archive's reach for a shot)
BULLET_V = int(2.0 * ONE)       # a frame of the fight: a street crossed in five
RELOAD = 24                     # frames the empty gun takes to be full again
GUN_Y = int(0.95 * ONE)         # the gun's height (his hand's, in the clip)...
GUN_F, GUN_R = int(0.5 * ONE), int(0.14 * ONE)   # ...and its place: ahead of him, to his right
AIM_LINGER = 24                 # frames the aim's lens stays after the shot (to see it land)
KEY_R = int(0.45 * ONE)         # the key, as a thing a shot can meet
SHOT_W = int((FAC - 0.05) * ONE)   # a shot stops at the wall's face
DRAW_MAX = 9                    # (the charged shot's start: it is let go a frame before)
BEAD_M = int(cart.data(tetra_mesh(0.05, (255, 48, 36)), "bead_m"))
DOT_M = int(cart.data(tetra_mesh(0.16, (255, 48, 36)), "dot_m"))
HOT_M = int(cart.data(tetra_mesh(0.22 if not GRIT_ON else 0.13, (255, 244, 214) if not GRIT_ON else (92, 6, 9)), "hot_m"))   # (and where a bullet lands)
ZMESH_T = ZONE_MESH()                    # the burst by zone: white-hot the head, the spark the body, red the legs
FLASH_M = int(cart.data(tetra_mesh(0.085 if not GRIT_ON else 0.066, (255, 226, 140) if not GRIT_ON else (255, 214, 168)), "lab_flash"))     # the flash at the gun's mouth
WDOT_M = int(cart.data(tetra_mesh(0.07, (255, 214, 30)), "lab_wall_dot"))   # P53: where he will meet a wall
# P47 ("the line of sight marker and target are too imprecise, smaller would be better"): the lab's own beads
# and point, about half the size; and where a round lands, a red burst ("a red hit like the punches")
SBEAD_M = int(cart.data(tetra_mesh(0.026, (255, 48, 36)), "lab_bead"))
SDOT_M = int(cart.data(tetra_mesh(0.06, (255, 48, 36)), "lab_dot"))
SHOT_M = int(cart.data(tetra_mesh(0.075, (255, 244, 214)), "lab_dot_hot"))
RHIT_M = int(cart.data(tetra_mesh(0.12, (255, 36, 28) if not GRIT_ON else (84, 4, 7)), "lab_round_hit"))
GORE_M = int(cart.data(tetra_mesh(0.48, (176, 6, 10) if not GRIT_ON else (104, 4, 7)), "palace_gore"))
FRAG_M = int(cart.data(tetra_mesh(0.17, (150, 8, 12) if not GRIT_ON else (82, 4, 7)), "palace_chunk"))     # (V2: a body's ruptured piece)
# P47 (the player: "are we able to do a laser sight? like a line to the target?"): THE LASER. The machine draws
# no lines and scales no mesh, so the line is LAID from pieces -- eight units, four, two ... an eighth -- each
# two thin blades crossed along its length, the longest that still fits put down first.
LASER_W = 0.016 if not GRIT_ON else 0.011
LASER = []
for len_ in (8.0, 4.0, 2.0, 1.0, 0.5, 0.25, 0.125) + ((0.0625, 0.03125) if PIN_ON else ()):
    b_ = Build()
    b_.quad([(0.0, -LASER_W, 0.0), (len_, -LASER_W, 0.0), (len_, LASER_W, 0.0), (0.0, LASER_W, 0.0)], (0, 0, 1), (255, 28, 22))
    b_.quad([(0.0, 0.0, -LASER_W), (len_, 0.0, -LASER_W), (len_, 0.0, LASER_W), (0.0, 0.0, LASER_W)], (0, 1, 0), (255, 28, 22))
    LASER.append((int(len_ * ONE), int(cart.data(b_.mesh(), f"lab_laser{len(LASER)}"))))
SPKM = cart.data(Table([SPARK_M]), "spark_mesh")   # which spark: a fist's point, a bullet's burst
BK = {k: i for i, k in enumerate(("ex", "ez", "dx", "dz", "rem", "y", "yaw", "hit"))}
_bl, _br = 0.75, 0.035
_bv = [(0, 0, 2 * _bl), (0, 0, 0), (_br, 0, 0.4), (-0.5 * _br, 0.87 * _br, 0.4), (-0.5 * _br, -0.87 * _br, 0.4)]
BULLET_M = int(cart.data(Mesh([int(round(c * ONE)) for v in _bv for c in v],
                              [(e, a, b, rgb((255, 236 - 40 * (k % 2), 150)))
                               for e in (0, 1) for k, (a, b) in enumerate(((2, 3), (3, 4), (4, 2)))]),
                         "bullet_m"))
INVN = cart.data(Table([int(round(ONE / (n + 1))) for n in range(13)]), "inv_n")
AWARE_LIFT = int(1.62 * ONE)

# ---- P6: THE TITLE -- the archive's own start screen, baked -----------------
# games/tnd/tools/tnd_title.py renders it with the archive itself at the panel's
# 320x288 (TEAR / NOT / DEMON in its gothic hand, the demonic Ns, the
# gash, the inverted cross, PRESS START; the menu cut to START, the one
# thing the port does). Here it is a BACKDROP PLATE: on the title the
# frame clears to it, nothing else is drawn, and the music keeps the
# archive's intro lock. ~136k clocks to read, on a screen with no fight.
_title = np.load(ROOT / "assets" / "tnd" / "title.npz")["img"].astype(np.int64)
if os.environ.get("TND_LAYER") == "15":
    # P101: THE PALACE'S START (the player: "no cutsceen just a more simple stylisized sexy start menu"). No flight, no
    # gothic sheet: the dark, the town's dusk rising out of the floor, TND large in bone with the N in blood, a blood
    # rule, and PRESS START. In the game's own blocky hand (forge.glyph_rects), so it is of a piece with the HUD.
    def _palace_title():
        H_, W_ = _title.shape[:2]
        img = np.zeros((H_, W_, 3), np.int64)
        yy = np.arange(H_)[:, None]
        t_ = np.clip((yy - 110) / (H_ - 110), 0, 1) ** 1.6                     # the dusk, rising from the floor
        for c_, (lo_, hi_) in enumerate(((6, 106), (4, 36), (8, 32))):
            img[:, :, c_] = (lo_ + (hi_ - lo_) * t_).astype(np.int64)

        def words(text_, x0_, y0_, sc_, cols_, gap_=1):
            x_ = x0_
            for i_, ch_ in enumerate(text_):
                if ch_ != " ":
                    for rx_, ry_, rw_, rh_ in glyph_rects(ch_):
                        img[y0_ + ry_ * sc_:y0_ + (ry_ + rh_) * sc_, x_ + rx_ * sc_:x_ + (rx_ + rw_) * sc_] = cols_[i_ % len(cols_)]
                x_ += (3 + gap_) * sc_
        BONE_, BLOOD_, ASH_ = (216, 207, 193), (214, 58, 54), (120, 112, 104)
        sc_ = 18
        w_ = 3 * 3 * sc_ + 2 * sc_
        words("TND", (W_ - w_) // 2, 38, sc_, (BONE_, BLOOD_, BONE_))
        img[38 + 5 * sc_ + 14:38 + 5 * sc_ + 16, 60:W_ - 60] = BLOOD_                       # the rule
        words("TEAR NOT DEMON", (W_ - 14 * 8 + 2) // 2, 38 + 5 * sc_ + 26, 2, (ASH_,))
        words("PRESS START", (W_ - 11 * 12 + 3) // 2, 192, 3, (BONE_,))
        return img
    _title = _palace_title()
# ASCENSION P1: IN THE PALACE THE TITLE'S PLATE IS NOT CARRIED (92,160 words of the far memory). Its start is the menu
# over his film (M3), and what the menu takes now BEGINS THE RUN -- the title stood between for a frame or two, or for
# five seconds if the press was a tap, asking for a second one. Down, A is the run again; the pause's LEAVE is the film.
NO_TITLE = (os.environ.get("TND_LAYER") == "15" and (ROOT / "assets" / "tnd" / "title_film.npz").is_file()
            and os.environ.get("TND_FILM", "1") != "0" and os.environ.get("TND_HUDPLATES", "1") != "0"
            and os.environ.get("TND_KEEPDEAD") != "1")
TITLE = (cart.cram(Table([0]), "title") if NO_TITLE else
         cart.cram(Plate([int(r >> 3) << 10 | int(g >> 3) << 5 | int(b >> 3)
                          for r, g, b in _title.reshape(-1, 3)],
                         [spec.ZFAR] * spec.BG_WORDS), "title"))
MODE = cart.data(Table([0]), "mode")             # 0 the title, 1 the fight
TT = cart.data(Table([1500]), "title_t")   # boots at ATTRACT: the intro first

# ---- P4: THE KEYS -- what the fight hit-tests (games/tnd/tools/tnd_extract.py) -----
# Archive axes (x fwd, y left, z up) to the cart's, Q16.16.
def zq(v):
    return [int(round(c * ONE)) for c in MZ @ np.asarray(v, float)]


PMN = ("jab", "cross", "lead_hook", "rear_hook", "special", "lead_uppercut",
       "rear_uppercut", "gun", "gun_charged")
DMN = ("cross", "lead_hook")
# a move row: startup, end of active, total, damage, head damage (x1.35),
# reach^2, hitstop, knock, lunge, its first pose in the bank, its fists
MROW = ("start", "endact", "total", "dmg", "dmgh", "reach2", "stop",
        "knock", "lunge", "pose", "lift", "air", "cancels", "style", "fist")
GRAV = 0.014                    # tear.py: the aerial system's own gravity
JUGGLE_PEAK = 2.0               # P18: a launched body's feet top out at a flip's peak
GRAVQ = int(round(GRAV * ONE))
AIR_FLOAT = int(round(0.12 * ONE))   # tear.py AIR_HIT_FLOAT
AIR_HANG = 26                        # tear.py AIR_HIT_HANG
MR = {k: i for i, k in enumerate(MROW)}


def move_rows(rows, fists, pose_of=None, cancels=None):
    out, fist_words, at = [], [], []
    for k, r in enumerate(rows):
        su, ac, rc, dmg, reach, stop, knock, lunge, lift, style = r
        at.append(len(fist_words))
        fist_words += [w for f in fists[k] for w in zq(f)]
        # a LAUNCHER keeps its target helpless the whole arc: up and down
        # is 2 lift / g frames, and a beat (tear.py _resolve_hits)
        # P18: THE JUGGLE'S HEIGHT is his jump's. The archive's 0.45 threw a
        # body seven units up, three times higher than any jump; a launcher
        # now peaks at JUGGLE_PEAK, where a flip (2.0) meets it chest-high
        if lift:
            lift = (2 * GRAV * JUGGLE_PEAK) ** 0.5
        air = int(2 * lift / GRAV) + 6 if lift else 0
        out.append([int(su), int(su + ac), int(su + ac + rc), int(dmg),
                    int(dmg * 1.35), int(round(reach ** 2 * ONE)), int(stop),
                    int(round(knock * ONE)), int(round(lunge * ONE)),
                    pose_of(k) if pose_of else 0, int(round(lift * ONE)), air,
                    cancels[k] if cancels else 0, int(style), 0])
    return out, fist_words, at


# THE CANCEL LATTICE (combat.py): in its RECOVERY, a move may be cut by a
# buffered move it lists -- a light punch by anything, a hook only by the
# launchers and the special, a launcher only by the special, the special
# by nothing. A bit per move id.
def _bits(*names):
    return sum(1 << PMN.index(n) for n in names)


# (combat.py's sets: the plain shot is in every one, the charged shot in
# none -- it is too slow to cancel into -- and it cancels only to the special)
_LIGHT = _bits(*(n for n in PMN if n != "gun_charged"))
_HOOK = _bits("lead_uppercut", "rear_uppercut", "gun", "special")
_UPPER = _bits("gun", "special")
CANCELS = {"jab": _LIGHT, "cross": _LIGHT, "lead_hook": _HOOK, "rear_hook": _HOOK,
           "special": 0, "lead_uppercut": _UPPER, "rear_uppercut": _UPPER,
           "gun": _LIGHT, "gun_charged": _bits("special")}
CANCELS = dict(CANCELS, lead_hook=0, rear_hook=0, lead_uppercut=0, rear_uppercut=0)   # is thrown, and ends


def _fist_path(k, n):
    """the fist's place on each active frame: the authored clip's own, where
    the layers play one (so the hit IS where the drawn fist is)"""
    if n in CLIP_OF and "P_" + CLIP_OF[n] in d.files:
        su, ac = int(DEM["p_moves"][k][0]), int(DEM["p_moves"][k][1])
        return d["P_" + CLIP_OF[n]][su:su + ac]
    return DEM["p_fist_" + n]


_pm, _pf, _pat = move_rows(DEM["p_moves"], [_fist_path(k, n) for k, n in enumerate(PMN)],
                           lambda k: base[PMN[k]], [CANCELS[n] for n in PMN])
BIT = cart.data(Table([1 << i for i in range(len(PMN))]), "bits", borrow="auto")
PFIST = cart.data(Table(_pf), "p_fists", borrow="auto")
for k, row in enumerate(_pm):
    row[MR["fist"]] = int(PFIST) + _pat[k]
PMT = cart.data(Table([w for r in _pm for w in r]), "p_moves", borrow="auto")
PKEY = cart.data(Table(zq(DEM["p_chin"]) + zq(DEM["p_gut"])), "p_keys", borrow="auto")
DKEY, DMT = [], []              # per build: its keypoints, its move rows
for i in range(3):
    rows, fw, at = move_rows(DEM["d_moves"], [DEM[f"b{i}_fist_{n}"] for n in DMN])
    DKEY.append(cart.data(Table(zq(DEM[f"b{i}_chin"]) + zq(DEM[f"b{i}_gut"]) + fw),
                          f"demon{i}_keys", borrow="auto"))
    for k, row in enumerate(rows):         # the builds differ only in reach
        row[MR["fist"]] = int(DKEY[i]) + 6 + at[k]   # of arm: their fists
    DMT.append(cart.data(Table([w for r in rows for w in r]), f"demon{i}_moves", borrow="auto"))
NMR = len(MROW)

# ---- the wave: three demons round the crossing, facing in (tear.py) -----
# A slot is a demon's whole state; the mind runs on a COPY of it (CUR), so
# its code exists once, not three times (IMEM is 4,096 words).
#   st  0 free (stand / walk / turn), 1 swinging, 2 hit (hitstun),
#       3 falling, 4 gone
DF = {f: k for k, f in enumerate(
    ("x", "z", "h8", "hp", "st", "mf", "mv", "ai", "wf", "mov", "alt", "cf",
     "hs", "stop", "vx", "vz", "con", "dt", "jt", "kp", "mt", "ox", "oz",
     "py", "vy", "aw"))}
NF = len(DF)
DMASS = [0.85 + 0.55 * b for b in (1.40, 0.85, 1.40)]   # tear.py: e.mass
DHP = 70
slots = []
for i in range(3):
    a = i * 2 * np.pi / 3 + 0.6                          # tear.py _spawn_wave
    ax, ay = np.cos(a) * 7.8, np.sin(a) * 7.8
    v = dict.fromkeys(DF, 0)
    v.update(x=int(round(-ay * ONE)), z=int(round(ax * ONE)),
             h8=(int(round((a + np.pi) * 1024 / (2 * np.pi))) & 1023) << 8,
             hp=DHP, wf=21 * i, cf=int(CLIPT) + CLIP0["idle"] * NPART,
             jt=int(DJT[i]), kp=int(DKEY[i]), mt=int(DMT[i]))
    slots += [v[f] for f in DF]
DS = cart.data(Table(slots), "demons")
RING = [(slots[d * NF + DF["x"]], slots[d * NF + DF["z"]]) for d in range(3)]
# A NEW WAVE IS THIS, FETCHED (P15). The image was 78 words of DMEM read
# only when a wave stands up -- so it lives in the segment now, and the
# mover brings it: the one frame's request that would have carried his
# pose carries the wave instead (he holds a pose a frame, as every clip
# already does at 30 Hz). The 78 words went to the sounds below.
SPAWN = cart.cram(Table(slots), "spawn")
CUR = cart.var("cur", NF)                        # the demon being thought
SPN = cart.var("spn")                            # P19: demons sent, to place
WOKE = cart.var("woke")                          # P19: the district's horde is up
LEASH_FOG = int(FOG_FULL * ONE)                  # beyond this on an axis: unseen
# ---- P20b: THE SWARM (the player: "the hordes should be overwhelming") ------
# Three demons are all the object list holds (a demon is twelve objects of
# 64). The horde around them is LESSER: one object each, a hunched charred
# thing lurching out of the haze, as many as N_IMP, that rushes him, rings
# him and claws -- and falls to any blow (a fist cleaves through all it
# meets; a shot drops every one on its line). The fog hides how little
# they are: the PS1's own trick. They come while a district is awake, more
# the deeper the district, and drop where they stand when it is cleared.
N_IMP = 0 if BASE else 8                     # (the base has no swarm, and needs its room)
IMP_F = {k: i for i, k in enumerate(("x", "z", "ox", "oz", "st", "t", "yaw"))}
IMPS = cart.var("imps", max(1, N_IMP) * len(IMP_F))   # st 0 none, 1 up, 2 falling
IACT = cart.var("imp_act")                           # his blow is live this frame
IMP_BASE = cart.data(Table([8 if SWARM_TEST else 4]), "imp_base")   # the first district's
                                                     # swarm (one more a district)
IMP_SPD = int(0.072 * ONE)                           # a lurch: faster than his walk
IMP_NEAR2 = int(0.95 ** 2 * ONE)                     # close enough: it stops
IMP_CLAW2 = int(1.35 ** 2 * ONE)                     # in reach of its claws
IMP_REACH2 = int(1.15 ** 2 * ONE)                    # in reach of his fist
IMP_DMG, IMP_CD = 4, 46                              # a claw, and its wait
IMP_FALL = 26                                        # frames it takes to go down
IMP_RING = 1.1                                       # they ring him, not stack
IMP_SPREAD = [int(round(a * 1024 / 360)) & 1023 for a in (-16, 16, -48, 48, -80, 80, -112, 112)]
IMP_STYLE = 3                                        # a lesser kill's style
IMP_LENS2 = int(2.5 ** 2 * ONE)                      # not drawn this near the lens
IMP_SCALE = 0.75                                     # three quarters of his height
IMP_HOME2 = int(10.0 ** 2 * ONE)                     # nearer than this, it goes for him


def imp(i, k):
    return int(IMPS) + i * len(IMP_F) + IMP_F[k]


def imp_mesh():
    """a lesser demon, hunched, horned, long-armed: archive space, facing +x"""
    b = Build()
    b.flat(0, 0.1, 0, 0.1, 0, (0, 0, 0))
    return b.mesh()
    BODY, LIMB, HORN, EYE = (54, 18, 16), (34, 12, 12), (120, 96, 78), (255, 92, 30)

    def beam(p0, p1, r0, r1, col):            # four sides between two squares
        p0, p1 = np.array(p0, float), np.array(p1, float)
        d = p1 - p0
        u = np.cross(d, (0, 0, 1.0)) if abs(d[2]) < 0.9 * np.linalg.norm(d) else np.array((0, 1.0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(u, d)
        w /= np.linalg.norm(w)
        ring = lambda c, r: [c + r * (a * u + bb * w) for a, bb in ((1, 1), (-1, 1), (-1, -1), (1, -1))]   # noqa: E731
        A, B = ring(p0, r0), ring(p1, r1)
        for k in range(4):
            q = [A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]]
            n = (q[0] + q[1] + q[2] + q[3]) / 4 - (p0 + p1) / 2
            b.quad(q, tuple(n), col)
    for sy in (-1, 1):
        beam((0.0, sy * 0.18, 0.0), (0.02, sy * 0.17, 0.62), 0.07, 0.10, LIMB)       # legs
        beam((0.30, sy * 0.40, 1.18), (0.72, sy * 0.46, 0.32), 0.08, 0.05, LIMB)     # arms
    # the torso, leaning in: a waist under broad shoulders thrown forward
    lo = [(-0.18, -0.26, 0.60), (0.18, -0.26, 0.60), (0.18, 0.26, 0.60), (-0.18, 0.26, 0.60)]
    hi = [(0.06, -0.40, 1.24), (0.46, -0.40, 1.24), (0.46, 0.40, 1.24), (0.06, 0.40, 1.24)]
    for k in range(4):
        q = [lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]]
        c = np.mean(np.array(q), 0) - np.array((0.13, 0, 0.92))
        b.quad(q, tuple(c), BODY)
    b.quad(hi, (0, 0, 1), BODY)
    b.box(0.36, 0.66, -0.15, 0.15, 1.14, 1.44, BODY,
          sides=((1, 0), (-1, 0), (0, 1), (0, -1)))                                # the head
    for sy in (-1, 1):                                                              # its eyes
        y0, y1 = sorted((sy * 0.04, sy * 0.11))
        b.quad([(0.67, y0, 1.30), (0.67, y1, 1.30), (0.67, y1, 1.37), (0.67, y0, 1.37)],
               (1, 0, 0), EYE)
        for n in ((1, 0, 0), (-1, 0, 0)):                                          # horns,
            b.quad([(0.50, sy * 0.08, 1.44), (0.58, sy * 0.14, 1.44),               # both
                    (0.30, sy * 0.34, 1.86), (0.30, sy * 0.33, 1.86)], n, HORN)      # faces
    b.v = [tuple(int(round(c * IMP_SCALE)) for c in v) for v in b.v]   # LESSER: smaller
    return b.mesh()


IMP_M = int(cart.data(imp_mesh(), "imp"))


def dslot(d, f):
    return int(DS) + d * NF + DF[f]




def cur(f):
    return int(CUR) + DF[f]


# THE QUARTER WAVE. A 1,024-word sine table for a function with two
# symmetries was the cheapest DMEM in the cart to give back: 257 words
# and a subroutine (sin_of) that folds the angle. It bought the demons.
QSIN = cart.data(Table([int(round(np.sin(i * 2 * np.pi / 1024) * ONE))
                        for i in range(257)]), "qsin")

PX, PZ, YAW = cart.var("px"), cart.var("pz"), cart.var("yaw")
ANIM, AF, POSE = cart.var("anim"), cart.var("af"), cart.var("pose")
CY = cart.var("cam_yaw")       # the camera's yaw, easing after his
IDLE = cart.var("idle_f")       # idle's own frame, WRAPPED -- never a
                                # modulo off REG_FRAME, whose cost would
                                # grow every frame for as long as you play
PV = cart.var("prevpad")
# THE STRIKE FACING (tear.py _aim_at_dpad): the body faces HEAD, which is
# the steering YAW except while a strike runs -- at its launch HEAD snaps
# to the D-pad's direction off the steering (forward ahead, left to the
# left, back spins and strikes behind, the diagonals between), the camera
# never sees it, and it reverts when the strike is done. Indexed by the
# pad's four direction bits (up 1, down 2, left 4, right 8).
HEAD = cart.var("head")


def _octant(bits):
    f = (1 if bits & 1 else 0) - (1 if bits & 2 else 0)
    t = (1 if bits & 4 else 0) - (1 if bits & 8 else 0)
    if not (f or t):
        return 0
    # a left turn RAISES yaw (forward is (-sin, cos); the archive's heading
    # maps to it one to one, and its left turn raises the heading). Until
    # 2026-11-20 both this and the tank turn had it backwards -- caught on
    # glass by the player, not by any gate.
    return int(round(np.arctan2(t, f) * 1024 / (2 * np.pi))) & 1023


OCTANT = cart.data(Table([_octant(b) for b in range(16)]), "octants", borrow="auto")
NOBJ = cart.var("nobj")

cart.boot(spec.CAM_Y, int(2.15 * ONE))           # the archive's follow height
cart.boot(spec.CAM_PITCH, 20)                    # ~0.12 rad DOWN: positive pitches down (the first cut had the sign backwards and put the horizon below centre)
cart.boot(spec.FOG_RGB, PAL_FOG if PALACE and PAL_NEON else 0x6A2420)   # the dusk the street dissolves into
cart.boot(spec.FOG_NEAR, int((1.5 if PALACE else FOG_FROM) * 512))   # P20b: the haze is HEAVY:
cart.boot(spec.FOG_SHIFT, 9 if PALACE else 10)                   # from 2, full at 2 + 32 = 34 (the
                                                # crossroads' was 15 to 47)

p = cart.program()
P_GAME = p
L_SINE, L_ROT, L_FK = p.label("sine"), p.label("rot"), p.label("fk")
L_RSQRT = p.label("rsqrt")
L_TELE = p.label("tele")
L_VIS = p.label("vis")
L_ARENA = p.label("arena")
L_COPY, L_WPT, L_D2, L_DMIND = (p.label(k) for k in ("copy", "wpt", "d2", "dmind"))
L_TEXT = p.label("text")
W = {k: cart.var("w_" + k) for k in ("k", "bx", "bz", "c", "s", "x", "y", "z", "oy",
                                     "qx", "qy", "qz", "dc", "dg", "d2", "head",
                                     "dmg", "stop")}
# THE STREET IS THE ARENA (tear.py _in_arena, the movement clamp): the
# crossing square inside 10.6, and the two streets 7.1 either side of
# their centreline out to 40. A step that ends anywhere else keeps only
# what stays on -- for him and for the demons alike.
AR = {k: cart.var("ar_" + k) for k in ("x", "z", "ox", "oz", "u", "v")}
AR_W = int((CITY_LANE - 0.7) * ONE)    # how near a wall a body's centre comes
if PALACE and NARROW:
    # (A2: in an alley the width asked -- a body's, the lens's, a shot's: ar_w as its caller set it -- less what the
    # fronts came in by)
    assert BASE, "the palace's street test takes its width from ar_w"
    AW_IN = int(round((FAC - FAC_N) * ONE))
    AWE = cart.var("alley_half")
# P23 (the player: "can we step onto the side walk?"): in the base the
# street is his from wall to wall -- a body's centre comes 0.6 from a
# wall, over the curb and onto the sidewalk, and his feet step up it.
# The arena's width is a CELL here, because the lens asks the same
# question with a wider street (it may come 0.15 from a wall).
AR_W = int((FAC - 0.6) * ONE)
LENS_W = int((FAC - 0.15) * ONE)
AWC = cart.data(Table([AR_W]), "ar_w")
GYC = cart.var("curb_y")                 # how far up the curb his feet are
LDX, LDZ = cart.var("lens_dx"), cart.var("lens_dz")   # the lens's eased move off a wall


L_KIA = p.label("kia")
KP = {k: cart.var("kp_" + k) for k in ("p", "o", "x", "y")}  # where x (z next),
                                                     # where ox; (the arena's sides)


def keep_in_arena(xc, zc, ox, oz):
    """a step that leaves the street keeps whichever axis of it stays on
    -- the archive's own SLIDE (tear.py, the open-world clamp: the whole
    step, else x alone, else z alone, else none), so a wall is a wall you
    can run along rather than glue. (One subroutine through two pointers:
    every pair here sits x then z, ox then oz.)"""
    assert int(zc) == int(xc) + 1 and int(oz) == int(ox) + 1
    if LAB and int(xc) == int(PX):               # (P42: it is HE who asks -- a structure he is above is no wall)
        p.set(ARP, 1)
    p.push(int(xc)).store(KP["p"]).push(int(ox)).store(KP["o"])
    p.emit(f"call {L_KIA}")
    if LAB and int(xc) == int(PX):
        p.set(ARP, 0)


def _kia_sub():
    def get(ptr, k):
        p.load(KP[ptr])
        if k:
            p.push(k).emit("add")
        p.emit("loadi")

    def put_from(src, k):                              # *(p + k) = *(o + k)
        get("o", k)
        p.load(KP["p"])
        if k:
            p.push(k).emit("add")
        p.emit("storei")
    ok = p.label("kia")
    p.mark(L_KIA)
    get("p", 0); p.store(AR["x"]); get("p", 1); p.store(AR["z"])
    p.emit(f"call {L_ARENA}", f"jz {ok}_x", "ret")
    p.mark(f"{ok}_x")                                # x alone
    get("p", 0); p.store(AR["x"]); get("o", 1); p.store(AR["z"])
    p.emit(f"call {L_ARENA}", f"jz {ok}_z")
    put_from("o", 1); p.emit("ret")
    p.mark(f"{ok}_z")                                # z alone
    get("o", 0); p.store(AR["x"]); get("p", 1); p.store(AR["z"])
    p.emit(f"call {L_ARENA}", f"jz {ok}_n")
    put_from("o", 0); p.emit("ret")
    p.mark(f"{ok}_n")                                # neither
    put_from("o", 0); put_from("o", 1); p.emit("ret")
WALK = int(0.032 * ONE)                          # the archive's walk pace
CAMD = 3                                         # camera distance, units
L = {k: p.label(k) for k in ("free", "noa", "jab", "walk", "idle",
                             "anim", "pj", "pi", "pd", "iw")}


def sin_of(q, plus=0, cell=None):
    """push sin(angle + plus) in Q16.16, through the quarter wave"""
    q.load(YAW if cell is None else cell)
    if plus:
        q.push(plus).emit("add")
    q.emit(f"call {L_SINE}")


# ---- THE BLOW, HEARD (sfx.meat_impact, on this machine's voices) -------------
# The archive builds an impact in four layers; three carry here, on three
# voices TND leaves free:
#   SLAP   noise stepping at a bright 12 kHz for the first 4 ms -- the
#          contact the ear places the blow by -- then, at sample 192
#          exactly (the EVENT LIST: sub-frame and bit-exact), the MEAT:
#          noise at a wet mid step, fast-decaying
#   THUMP  the triangle, its pitch FALLING as it fades (112 -> 74 Hz on a
#          head, 95 -> 58 on the body: heavy, not merely loud)
#   RING   the archive's metal partial as a thin pulse, a clang that dies
#          into the flesh within four frames
# A head shot is brighter and shorter (150 ms), the body darker and longer
# (190 ms): the same event at two weights.
def hz(f):
    return int(round(f * (1 << 24) / spec.SND_HZ))


SFX_N = 12                                       # frames: 190 ms, rounded up
SFX_SLAP = spec.SND_HZ * 4 // 1000               # sample 192
# The curves are a linear pitch fall and linear fades, so they are COMPUTED
# a frame at a time from six words a weight (a 144-word table, before
# DMEM ran out): ring inc, thump inc and its fall a frame, the thump's
# fade a frame (x256), the meat's inc, the thump's length.
SFXP = []
for head in (0, 1):
    n = 9 if head else 12
    f0, f1 = (112, 74) if head else (95, 58)
    meat, ring = (5200, 1900) if head else (3000, 1350)
    SFXP += [hz(ring), hz(f0), (hz(f1) - hz(f0)) // (n - 1), 15 * 256 // (n - 1),
             hz(meat), n]
SFX = cart.data(Table(SFXP), "sfx_blow", borrow="auto")
SFX_V = cart.data(Table(([3, 2, 1, 0] if SOUND_ON else [10, 6, 3, 1]) + [   # the ring's fade (X3: a third as loud: meat, not metal)
                         15, 13, 9, 5, 15, 12, 7, 3]), "sfx_vol", borrow="auto")   # the noise, body / head
SFX_MEAT = cart.data(Table([hz(3000), hz(5200)]), "sfx_meat", borrow="auto")
SFX_T = cart.data(Table([SFX_N]), "sfx_t")     # boots past its end: quiet
SFX_H, SFX_R = cart.var("sfx_h"), cart.var("sfx_r")


def sound_blow(head_cell):
    """start the blow from the top; head_cell holds 1 for a head shot"""
    p.set(SFX_T, 0)
    p.load(head_cell).store(SFX_H)



# ---- P5: STYLE (combat.Style) -- variety pays, repetition does not -----------
# A landed blow pays its move's style x the VARIETY of it (1, 0.6, 0.4, 0.25
# as it recurs in the last five) x the combo (+5% a hit, to twenty). A
# blow taken keeps 45% and breaks the combo; standing about bleeds it.
# Ranks D C B A S SS SSS at 0 60 150 300 520 800 1200. Points are kept
# x16 (the archive's 0.6-a-frame bleed is 9.6 of them); no divider, so the
# combo's /400 is a multiply by its reciprocal.
RANKS = ("D", "C", "B", "A", "S", "SS", "SSS")
RANK_AT = (0, 60, 150, 300, 520, 800, 1200)
# P108: THE PALACE'S RANKS COME SOONER. His six minutes of P107 reached floor 16 and the meter 482 at the most --
# A, never S -- so the record's surge, chorus and climax were never heard. Each threshold is three fifths of the
# game's (a reading: the palace pays only the way, never the volume, and a floor's bodies are few).
RANK_AT = (0, 36, 90, 180, 312, 480, 720)
RANK_RGB = (0x96919A, 0xAA8C78, 0x8C96AA, 0x96AA82, 0xC8A05A, 0xCD6E3C, 0xB92828)
SY = {k: cart.var("s_" + k) for k in ("pts", "combo", "idle", "rp", "rank",
                                       "best", "cnt", "src", "dst", "dx", "n",
                                       "g", "rgb")}
S_REC = cart.data(Table([255] * 5), "s_recent")
S_SHOWN = cart.data(Table([255]), "s_shown")             # 255: draw afresh
S_AT = cart.data(Table([a * 16 for a in RANK_AT] + [1 << 30]), "s_rank_at", borrow="auto")
S_MULT = cart.data(Table([20, 12, 8, 5]), "s_mult", borrow="auto")      # x/20
BAR_W = 100
S_FAC = cart.data(Table([int(BAR_W * ONE / ((RANK_AT[r + 1] - RANK_AT[r]) * 16))
                         for r in range(6)] + [0]), "s_bar", borrow="auto")
S_RGB = cart.data(Table(list(RANK_RGB)), "s_rgb", borrow="auto")
# THE TEXT ENGINE. Baked text is finished display-list triangles -- seven
# words a triangle, ~57 a glyph: the five rank letters and RETRY were 552
# words of a DMEM that had none left. A glyph here is its rectangles
# PACKED -- x, y (2 and 3 bits), width, height (2 and 3), ten bits a
# rectangle, three a word, every glyph of this font in six or fewer --
# and one routine (L_TEXT) turns a string of them into triangles when the
# HUD changes. Two words a glyph; a string is its length and its glyphs.
# (The width is stored as itself, 1..3, so an all-zero rectangle is none.)
# (FONT_CH and the font's words: placed with the cart, P8 -- the intro
# swaps in its own font at the same address)


def glyphs(text):
    return [len(text)] + [FONT_CH.index(c) for c in text]


STR_RANK = [cart.data(Table(glyphs(r)), "str_" + r, borrow="auto") for r in RANKS]
STR_RETRY = cart.data(Table(glyphs("RETRY")), "str_retry", borrow="auto")
STR_PIP = cart.data(Table(glyphs("-")), "str_pip")              # P126: a stance's pip
# the wordmark, top left under the gauge: T and D in bone, the N in blood
# (the archive draws its N demonic -- horned, ember-tipped -- in blood)
WORDMARK = [(cart.data(Table(glyphs(c)), "str_wm_" + c, borrow="auto"), x, col)
            for c, x, col in (("T", 9, 0xD8CFC1), ("N", 17, 0xD63A36), ("D", 25, 0xD8CFC1))]
S_STRS = cart.data(Table([int(x) for x in STR_RANK]), "str_ranks", borrow="auto")
# P113: THE PALACE'S START SCREEN (the player: "cool footage from this as the thing that plays behind the title screen"
# -- "then make the new start screen"). A stretch of HIS play, cut from a tape by games/tnd/tools/tnd_title_film.py into
# assets/tnd/title_film.npz (his, untracked; without it the start is P101's plate). From the first frame the game is
# THAT STRETCH, played by the game's own code: the fight's state as it stood (CRAM, laid over this build's own boot
# image by NAME, so new cells and moved ones do not matter) is moved in over two frames, and then every frame his pad
# is the one he pressed. Over it TND, large, the N in blood, a blood rule, START; Start or A puts the boot image back
# and the title takes the press -- a run from the first floor. At its end the stretch begins again.
FILMF = ROOT / "assets" / "tnd" / "title_film.npz"
FILM = PALACE and FILMF.is_file() and os.environ.get("TND_FILM", "1") != "0"
HUDPL = False                                                 # (P127: the HUD in plates -- the film's boot carries it)
BEST = False
# (the body rows, the glass's detail, and VI-1's switches: read before the film's keeping, which keeps the glass too)
BODY_ROWS = PALACE and os.environ.get("TND_ROWS") != "0"      # (proved on his tapes, 2026-12-04: TND_ROWS=0 the copies)
PERC_ON = PALACE and BODY_ROWS and os.environ.get("TND_PERC") != "0"        # (V1: the glass's detail -- see the object list)
GLASS_ON = PERC_ON and os.environ.get("TND_GLASS") != "0"
GLASS_MIN, GLASS_SEEN_PACE, GLASS_UNSEEN_PACE = 16, 0.5, 1.75
# VI-2 (the player approved "being watched": they answer where he looks): A BODY'S PLACE ON THE GLASS, from the box the
# glass gives every listed thing (PERC_BASE: no window needed) -- 0 unseen, 1 seen, 2 seen at the glass's edge (its
# box touches the side), 3 seen in the middle of his view (its box's middle within WATCH_HALF twos of the glass's).
# Waiting its turn: in the middle it HOLDS, squared to him; at the edge it LURKS (still); seen elsewhere it eases;
# unseen it hurries. TND_WATCH=0: VI-1's.
WATCH_ON = GLASS_ON and os.environ.get("TND_WATCH") != "0"
WATCH_HALF, WATCH_EDGE_PACE = 20, 1.25
# VI-4 (proposed, mine -- "dread while he looks, violence when he turns", TND-DIRECTION 14; the player: "do all this"):
# THE PACK BREATHES. Each frame a body waiting its turn is held by his look (in the middle of his view, or lurking at
# its edge) the pack's PRESSURE rises; full (SURGE_AT), it SURGES for SURGE_T frames -- the waiting come at twice
# their pace whether he looks or not, and a side is taken on any frame, not on a body's own of eight -- and a boom
# says so. The unseen still never strike. TND_SURGE=0: VI-2's.
SURGE_ON = WATCH_ON and os.environ.get("TND_SURGE") != "0"
SURGE_AT, SURGE_T, SURGE_PACE = 300, 90, 2.0
# F1 (TND-ASCENSION 6.3, "a floor should test a distinct skill rather than simply increase the damage required"; the
# player: "do all this"): THE JUDGMENT -- every JUDGE_EVERY-th floor of the palace (not the Crucible's) he and the
# Tyrant stand alone. TND_JUDGE=0: as before.
JUDGE_ON = PALACE and os.environ.get("TND_JUDGE") != "0"
# G1 (the player, 2026-12-07, of what was left: "these too" -- enemies in his own pose grammar, games/tnd/docs/TND-STYLE.md 5:
# "wind-up is the pickup ... contact is the downbeat ... enemies get the same grammar so their tells read as
# pickups"): A BODY'S TELL HAS A POSE, AND ITS BLOW A HELD CONTACT. Telling, a body goes into its move's own wind-up
# (two thirds of the way to the blow's first live frame, a pose two frames) and leans back from him; the blow starts
# from there and it comes forward; at the blow's last live frame the pose HOLDS for EPOSE_HOLD frames more, and its
# recovery is shown at twice the pace until it has caught up. Only what is drawn: every frame of the fight -- when a
# blow can land, when it ends, what a counter takes -- is as it was. TND_EPOSE=0: as before.
EPOSE = PALACE and os.environ.get("TND_EPOSE") != "0"
EPOSE_HOLD, EPOSE_LEAN = 4, int(os.environ.get("TND_EPOSE_LEAN", "30"))
JUDGE_EVERY = 5
# C1 (the player, 2026-12-06: "all the cinematics need a good calibration ... it should feel seemless when transitioning
# to pose, think about it as a matrix and the states of actions could be dpad input, shoulders pressed, and the action as
# that drives the camera placement, we smooth all those"): THE SEAMLESS LENS. Every stage above it is the matrix -- the
# state (style, shoulders, the pad, the action, slowed time) says where the lens wants to be -- and its place (as an
# offset from him), its yaw and its pitch then come there through ONE spring, critically damped at SEAM_W a frame: no
# state change can step the glass, nor start or stop it moving with a jolt. A cut only where he himself is moved (a
# door, a retry: past SEAM_CUT in a frame). TND_SEAM=0: as before.
SEAM_ON = PALACE and os.environ.get("TND_SEAM") != "0"
SEAM_W, SEAM_CUT, SEAM_W_LOCK = 0.3, 2.0, 0.6
# G2, G3 (the player, 2026-12-06): DOWN, HE IS STILL -- the pad does not move him off the floor -- and UP, he has the
# hold knob's frames and UP_SPARE more untouchable, to reach slowed time. TND_DOWN=0: as before.
DOWN_STILL = PALACE and os.environ.get("TND_DOWN") != "0"
UP_SPARE = 10
# T2 (the player, 2026-12-06): IMPACT IN REAL TIME -- the hitstop counts down on every frame of glass, slowed or not.
# TND_TIMPACT=0: as before (on the fight's frames only).
TIME_IMPACT = PALACE and os.environ.get("TND_TIMPACT") != "0"
# T3 (the player: "running is the fastest game play"; of the layering, the time-image: his body's own duration): HIS
# TIME. Slowed, the world runs one frame in three -- and his RUN ran with it: on his tape of 2026-12-06 the slowed run
# went 0.007 of a unit a frame against 0.107 in real time. Now a held frame moves him too, while he runs (the run's
# style, its stride, on his feet or in its leap; not reeling): his place by his speed and the run's pace, his stride's
# clock with it -- he runs at his own pace through a world slowed round him. Its blows, its rounds, its turns keep
# the world's time. TND_HISTIME=0: as before.
HIS_TIME = PALACE and os.environ.get("TND_HISTIME") != "0"
# (the player, later that day: "you can drop the speed slightly in the running slow mo": a held frame moves him HIS_PACE of
#  a frame's run -- 0.8: slowed, he covers 87% of his real-time ground, where it was all of it. TND_HISPACE=1: as before)
HIS_PACE = int(float(os.environ.get("TND_HISPACE", "0.8")) * ONE)
# E1 (the player, 2026-12-06: "some of the things that's difficult is judging if two meshes make contact ... a semi thin
# black outline on characters"; "it just needs easier read on space and position of the characters"): EVERY BODY IS
# OUTLINED, his own too, one pixel of black where it meets the room or another body. The machine's outline has one colour
# a frame, so the coloured outlines (a tell's neon, a sting's silver, the lock's red, an execution's white) give way to
# black; the tell and the sting keep their casts. TND_EDGE=0: as before.
EDGE_ON = PALACE and os.environ.get("TND_EDGE") != "0"
EDGE_BLACK, EDGE_RED = 0x000000, 16
# E4 (the player, 2026-12-06: "the color outlines are not per enemy, its all synced and with the player too. it needs to be
# fixed"): THE COLOUR IS ON THE BODY IT IS ABOUT. The machine's outline is one colour a frame, so a frame whose outline
# is a colour outlines ONLY the bodies that colour speaks of -- the one telling (yellow), the one stung (silver), the
# one executed (white), the one he has just chosen (red) -- and no other, nor him; every other frame, all of them, black.
# The class is the frame before's (the bodies are listed before the colour is known), and the colour is stored a frame
# late with it, so the two never disagree. (Black on the rest AT THE SAME TIME is the machine's to give: an outline
# colour per body -- not built.) TND_EDGE1=0: as before, the whole screen's.
# E5 (the player, of E4: "do the hardware change its an important effect"): THE MACHINE GIVES EACH BODY ITS OWN OUTLINE
# COLOUR (build 110, spec.EDGE_PAL: the angles word's top two bits choose one of four). Every body is outlined in every
# frame -- black -- and the one that tells is yellow, the one stung silver, the one executed white, the one he has just
# chosen red, AT THE SAME TIME as the others' black. On a core before 110 the choice is not read and every line is
# black: so this is built only when asked (TND_EDGEPAL=1), until the core on the card is 110.
EDGE_PALM = EDGE_ON and os.environ.get("TND_EDGEPAL") == "1"
c555 = lambda rgb_: ((rgb_ >> 19) & 31) << 10 | ((rgb_ >> 11) & 31) << 5 | ((rgb_ >> 3) & 31)
if EDGE_PALM:
    EDP, EDL, EDS = cart.var("edge_red_t"), cart.var("edge_was_locked"), cart.var("edge_was_chosen")
    EDGE_SCR = cart.var("edge_whole_screen_colour")           # (what E3 would have made the whole screen's: kept, unread)
EDGE_ONE = EDGE_ON and os.environ.get("TND_EDGE1") != "0" and not EDGE_PALM
if EDGE_ONE:
    ECLS, ECOLN = cart.var("edge_class"), cart.var("edge_rgb_next")
# E2 (the player: "if moving makes contact that would be cool" -- asked, "something between" bodies that are solid and a
# touch that is shown): BODIES MEET HIM. A standing body within the shove's 0.9 of him, at his height (not a flip over
# its head), is eased apart from him -- the body three parts, he one, a sixteenth of the line between them a frame, so
# he leans through a crowd rather than passing through it or being walled -- and the first frame they touch is heard, a
# soft thud. Not while he is down, nor in a frozen frame. TND_TOUCH=0: as before.
TOUCH_ON = PALACE and os.environ.get("TND_TOUCH") != "0"
if FILM:
    _film = np.load(FILMF, allow_pickle=True)

    def _above(name_, words_):
        """a resource in the gap above the loader's mirror -- which the film's state does NOT cover"""
        reg_ = cart._spill[0]
        assert reg_[0] + len(words_) <= reg_[1], "the gap above the mirror is full"
        from zeta.forge import Sym as _Sym
        t_ = Table(words_)
        sym_ = _Sym(reg_[0], name_, len(words_))
        reg_[0] += len(words_)
        cart._data.append((sym_, t_))
        return sym_
    FILM_LO = cart._lo                                        # the state moved: [FILM_LO, the mirror)
    FILM_HI = OL_AT if OL_AT != spec.OL_BASE else spec.LOADER_SIG2     # (L2: the long list is not the film's to move)
    FILM_N = FILM_HI - FILM_LO
    assert 2 * spec.DMA_MAX < FILM_N <= 3 * spec.DMA_MAX
    print(f"film: the state it moves is [{FILM_LO}, {FILM_HI}), {FILM_N} words")
    _FILM_T, _BOOT_T = Table([0] * FILM_N), Table([0] * FILM_N)
    FILM_IMG, BOOT_IMG = cart.cram(_FILM_T, "title_film_img"), cart.cram(_BOOT_T, "title_boot_img")
    _film_runs = [int(w) for w in _film["runs"]]
    # (B1: on the new body his recorded stretch plays as he played it for about 150 frames, then by a hair otherwise --
    #  his pads on fists that are elsewhere. It is left whole: his first run on the cart records a new one, B4.)
    FRUNS = _above("film_runs", _film_runs)
    FILM_FRAMES = int(sum(int(w) >> 16 for w in _film_runs))
    # FLM: 0 off; 1, 2 the stretch's state moving in; 3 playing; 4, 5 the boot image moving in. FIMG the image moving;
    # FT frames played; FP the run being read, FR its frames left, FPD its pad; FRP the REAL pad last frame; FOFS what
    # the minds take off the frame counter, so that they see the tape's frames (0 in play)
    FLM = _above("film_state", [1])
    FIMG = _above("film_img", [int(FILM_IMG)])
    FT, FP, FR, FPD, FRP, FOFS = (_above("film_" + k_, [0]) for k_ in ("t", "p", "r", "pad", "real", "fofs"))
    # (the player, 2026-12-04: "the transition to the game start menu can be made more smooth too" -- after the
    # machine's name the glass stood the clear's dark blue for 84 frames and the title was there whole in one. Now it
    # is BLACK while the plates and the stretch are brought in, and the title COMES UP out of it over BOOT_FADE frames)
    BOOT_FADE = 40
    # THE BEST RUN'S FILM (the player, 2026-12-04: "if the start menu flim playing was from the current best record"
    # -- asked which stretch: "most style gained"). A FLOOR is taken at its start (the state the title's film moves,
    # into the far memory, the world held four frames in the floor's white light), his pads kept as runs while he
    # plays it; of a run's finished floors the one that PAID the most is kept; and when the run goes past the record
    # that floor is the title's film -- brought back from the far memory and played by this code, as the cut film is.
    # Three places in the far memory: the title's, the run's best so far, the floor being played.
    # (games/tnd/measure/floor_again.py: a floor so taken plays again the same, 12 of 12.) TND_BEST=0: without.
    BEST = PALACE and os.environ.get("TND_BEST") != "0"
    BF_FAR, BF_RUNS_AT, BF_RUNS, BF_FRAMES = 0x200000, 0x3000, 512, 1800
    if BEST:
        # (above the mirror: what the title's film is, kept across every image moved in)
        BHAVE, BSLOT, BLEN, BPLAY, FLEN = (_above("best_" + k_, [0]) for k_ in ("have", "slot", "frames", "playing", "film_len"))
        # (in the state: a run's own -- the taking's step, the place being played into, the run's best place (+1) and
        # what it paid, its runs owed to the far memory; the frame the minds see at a floor's start and the lens's
        # words; the keeping of his pads)
        BSN, BCUR, BBST, BGAIN, BBLEN, BPEND, BSNF, BREC, BRN, BRF, BFR, BGA, BRP, BLF, BPD = (
            cart.var("best_" + k_) for k_ in ("step", "cur", "run_best", "run_paid", "run_frames", "owed", "minds_frame", "keeping",
                                              "runs_n", "run_len", "kept_frames", "paid", "run_pad", "last_frame", "pad"))
        BLOW, BRUN = cart.var("best_lens", 14), cart.var("best_runs", BF_RUNS)      # (words 2..15: the lens's, and what lies by them)
        # (VI-1: WHAT THE GLASS SHOWED IS KEPT LIKE HIS PADS -- the seven bodies' seen bits, a byte a frame, four a word,
        # right after the runs so the far memory takes both in one move and the card's runs block holds both. Under the
        # title the glass shows the title's words over the floor; the film is played by what HIS glass showed)
        BGL_N = (BF_FRAMES + 3) // 4
        BGL = cart.var("best_glass", BGL_N) if GLASS_ON else None
        BF_RUNS_GL = BF_RUNS + (BGL_N if GLASS_ON else 0)
        assert BF_RUNS_GL <= 1024
        if GLASS_ON:
            assert int(BGL) == int(BRUN) + BF_RUNS, "the glass's bits must follow the runs: one move takes both"
            # (VI-2: kept as RUNS, as his pads are -- frames << 16 | the seven bodies' places, two bits each; a floor is
            # kept as far as either store goes)
            BGLB, BGLN, BGLP, BGLR = (cart.var("best_glass_" + k_) for k_ in ("b", "n", "p", "r"))
        # B2: THE CARD KEEPS IT (carts/probes/gen_cardsave.py on his card, 2026-12-04: sixteen blocks written and read
        # back, "green"). Slot 6's file, 16,384 words: a head (the magic, the version, THIS CART'S STAMP, the film's
        # frames) written LAST and unwritten FIRST, so a film half written is no film; then twelve blocks of 1,024 --
        # the state's eleven and the runs. Written after the run that passed the record, a block as the card and the
        # far memory's mover are free (the music waits); read at the boot, after the plates, before the title.
        # A film is only its own cart's: the stamp is this build's source and switches.
        import zlib as _zlib
        BF_SLOT, BF_MAGIC, BF_VER, BF_BLOCKS = 6, 0x544E4446, 1, 12
        BF_STAMP = _zlib.crc32(Path(__file__).read_bytes() + (Path(__file__).parent / "hud_plates.py").read_bytes()
                               + repr(sorted((k_, v_) for k_, v_ in os.environ.items() if k_.startswith("TND_") and k_ != "TND_OUT")).encode()) | 1
        BST, BCAN = cart.var("best_stage", 1024), cart.var("best_staged")
        cart.data(Table([BF_STAMP]), "best_stamp")          # (B4: for the desk -- which cart a card's film is: games/tnd/tools/tnd_film_migrate.py)
        BWS, BWJ, BRD, BRJ = _above("best_write", [0]), _above("best_write_j", [0]), _above("best_read", [1]), _above("best_read_j", [0])

        def _best_far(g_, j_cell, tag_):
            """( -- ) FAR_ADDR: block j of the title's place -- the state's eleven thousands, then (11) its runs"""
            g_.load(BSLOT).emit("shl 14").push32(BF_FAR).emit("add")
            g_.load(j_cell).push(11).emit("lt", f"jz {tag_}_r")
            g_.load(j_cell).emit("shl 10", f"jmp {tag_}_s")
            g_.mark(f"{tag_}_r")
            g_.push(BF_RUNS_AT)
            g_.mark(f"{tag_}_s")
            g_.emit("add").store(spec.FAR_ADDR)

        def _best_sd(g_, j_cell, way_):
            """( -- ) the card asked for block j of the file (the head is its first thousand)"""
            g_.set(spec.SD_SLOT, BF_SLOT).load(j_cell).push(1).emit("add", "shl 10").store(spec.SD_OFF)
            g_.set(spec.SD_DST, int(BST)).set(spec.SD_LEN, 1024).set(spec.SD_GO, way_)
        L_BFLUSH = "best_flush"
        BHF = cart.var("best_held")                # (a frame the world was held: the music's frame, and nothing of the pad's)
    BFD, BFO = _above("boot_fade", [0]), _above("boot_faded", [0])
    # D1 (TND-DIRECTION 13, the player: "black is passing loading zones or into menus"): INTO A MENU AND OUT, BLACK.
    # The pause opens on PZ_BLACK frames of the glass black -- its words and all -- and the menu comes out of it; and
    # the street comes back held black, then up out of it over the frames after (OUT_BLACK).
    PZT, BKO = _above("menu_dark_t", [0]), _above("menu_dark_out", [0])
    PZ_BLACK, OUT_BLACK = 8, 14
    # THE CUT FILM IS PLAYED BY THE RULES IT WAS CUT UNDER (the stops uncapped, no severity, the bodies' old ways, the
    # floor's old end, nothing of K3): film_cut says it is the one playing. The best run's film is played by the
    # rules it was played under -- today's: found when its bodies walked otherwise from its first frame.
    OLDF = _above("film_cut", [0])
    # (the same day, shown it: "only fade in on first and also the logo and menu shows after its faded in" -- the
    # stretch beginning again is not faded; TND, its rule and the menu are laid when the fade is done)
    _CO3 = spec.CO_BASE + 1 + 3 * spec.CO_STRIDE
    # P127: THE HUD IN PLATES (the player: "Why cant we have nice font with the plates?"; the lettering: "Something
    # resmebling resudent evil") -- games/tnd/hud_plates.py draws them; they are in the cart, and at boot they are moved
    # into the far memory a mover's run a frame (HLD runs left), through the film's own state region, before the film
    # moves its state in over it
    HUDPL = os.environ.get("TND_HUDPLATES", "1") != "0"
    if HUDPL:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import hud_plates as _hp
        _hw, HP_LAY = _hp.images()
        HP_RUNS = -(-len(_hw) // spec.DMA_MAX)
        HP_CRAM = cart.cram(Table([int(w_) for w_ in _hw] + [0] * (HP_RUNS * spec.DMA_MAX - len(_hw))), "palace_hud_img")
        HP_FAR = 0x100000                                    # (the far memory's: nothing else of the palace's is there)
        HLD = _above("hud_runs", [HP_RUNS])
        # P128: THE COMBO STRING (the player: "it would be cool if we cluld see the combo string" -- in words, his
        # pick): a line for every way he lands -- its word and his stance's mark, in blood if it paid, in ash if it was
        # spent, white-hot from the floor's critical stance -- the last FEED_SHOW of them. Its lines are in the cart;
        # when one lands it is queued (CSQ, CSH queued), and the HUD moves one a frame into a ring of COL_N lines in the
        # far memory -- twice, at k and k + COL_N, so that any run of them in a row is one run of words a plate can read
        # (CSW written, CSS which copy is next; CSR where this combo's string began). The line is moved through the
        # display list's leased tail (its free words: nothing else is there)
        _cw, HP_CW, HP_CH = _hp.cells()
        HP_CWH = HP_CW * HP_CH
        HP_CELLS = cart.cram(Table([int(w_) for w_ in _cw]), "palace_hud_cells")
        HP_COL = HP_FAR + HP_RUNS * spec.DMA_MAX
        CSBUF = cart.tail_top(Table([0] * HP_CWH), "hud_cell_buf")
        CSQ = cart.data(Table([0] * _hp.COL_N), "hud_cell_q")
        CSH, CSW, CSS, CSR = (cart.var("hud_cs_" + k_) for k_ in ("h", "w", "s", "r"))
        # ASCENSION C2: THE INPUT COLUMN (the Crucible's; hud_plates.inputs) -- a ring of its own after the
        # feed's, moved the same way when the feed has nothing to move; on the plate the heart monitor left (H1)
        _iw, HP_IW, HP_IH = _hp.inputs()
        HP_IWH = HP_IW * HP_IH
        assert HP_IWH <= HP_CWH
        HP_INC = cart.cram(Table([int(w_) for w_ in _iw]), "palace_input_cells")
        HP_ICOL = HP_COL + 2 * _hp.COL_N * HP_CWH
        HP_SCOL = HP_ICOL + 16 * HP_IWH                           # (C3: the setup's values, seven cells)
        assert _hp.SV_W * _hp.SV_H <= HP_CWH
        ICQ = cart.data(Table([0] * 8), "hud_in_q")
        ICH, ICW, ICS, ICI, ICT = (cart.var("hud_in_" + k_) for k_ in ("h", "w", "s", "i", "t"))
        HLV, RSH, RLAST, CPN, CLAST = (cart.var("hud_" + k_) for k_ in ("fill", "shake", "rank_was", "punch", "combo_was"))
        print("hud plates:", len(_hw), "words,", HP_RUNS, "runs at boot;", len(_cw), "words of the string's cells")
    STR_START = cart.data(Table(glyphs("START")), "str_start", borrow="auto")


def frame_of(g):
    """( -- frame ): the frame counter as the minds read it -- in the palace's start screen, the tape's (P113)"""
    g.load(spec.REG_FRAME)
    if FILM:
        g.load(FOFS).emit("sub")
    return g
# P56: THE COURSE'S CLOCK (his tapes: the north wall's structures run as a route again and again, the climb
# from the first step timed by him in his head -- 1.9 s to the ledge at best, 3.8 to the slider, 9.4 to the
# lift, the 4.0 platform never reached in one go). Seconds and their tenths; under them his best.
STR_CS = cart.data(Table(glyphs("00")), "str_course_s", borrow="auto")
STR_CT = cart.data(Table(glyphs("0")), "str_course_t", borrow="auto")
STR_CB = cart.data(Table(glyphs("B000")), "str_course_best", borrow="auto")
STR_PO = cart.data(Table(glyphs("X000")), "str_park_orbs")
CRS, CRS0, CRST, CRSB, CRSS = (cart.var("course_" + k) for k in ("state", "start", "shown", "best", "secs"))
S_LEN = cart.data(Table([len(r) for r in RANKS]), "rank_len", borrow="auto")
GW = 4 * 3                                     # a glyph and its gap, x3
# ---- P14: THE CARD -- what survives the power ---------------------------------
# Two words in slot 2: the best rank ever reached (0 none yet, 1..7 for
# D..SSS) and the runs that ended. Read once, a second after the machine
# starts; a rank passed or a run ended is OWED to the card and goes out
# when the card is free (one transfer in flight is the law's own rule).
# (Placed at the TOP of the display list's tail -- Cart.tail_top -- so
# these eight words move nothing else in a DMEM that is exactly full.)
CARDV = cart.tail_top(Table([0, 0]), "save")
CARDF = cart.tail_top(Table([0]), "save_f")    # bit 0: the read is asked;
                                               # bit 1: CARDV is owed to the card
SAVE_SLOT = 2
cart.sd(SAVE_SLOT, Table([0, 0]), "save_img")
# ASCENSION M1 (games/tnd/docs/TND-ASCENSION.md 10.1; the player chose "Frontend & menus"): THE PALACE'S RECORD, its own
# slot on the card (4: card4.bin -- card.bin is every cart's, and the full game's two words stay as they are).
# Versioned and checked: 0 'TNDP', 1 the version, 2 the best floor, 3 the best rank (0..6), 4 the runs ended,
# 5 the best combo, 6 the longest run (frames), 7 the sum of 0..6. Read once at boot; owed at every run's end.
PSAVE_SLOT, PREC_MAGIC, PREC_VER = 4, 0x544E4450, 1
cart.sd(PSAVE_SLOT, Table([0] * 8), "palace_save_img")
# (M3: the record and the menu's state ABOVE THE MIRROR -- the title film lays his recorded state, and then the
#  game's boot state, over everything under it, at every loop of the film and at the start)
def _kept(name_, n_):
    return _above(name_, [0] * n_) if FILM else cart.data(Table([0] * n_), name_)
PRC = _kept("palace_record", 8)
PRF = _kept("palace_record_f", 1)                  # bit 0 asked; bit 1 landed (checked); bit 2 owed
MSEL, MREC = _kept("menu_sel", 1), _kept("menu_records", 1)   # (M3: the line chosen; the records shown)
MRST = _kept("menu_reset_ask", 1)                  # (M4: the page that asks before the record is unmade)
RESET_ON = os.environ.get("TND_RESET") != "0"
MGO = _kept("menu_go", 1)                          # (P1: the menu took it: the run begins, no second press)
TEXOK = _kept("seal_page_loaded", 1)               # (S1: 0 not yet, 1 this frame, 2 loaded)
PZF = cart.var("paused")                           # (P1: this frame is the pause's)
# ASCENSION C1 (games/tnd/docs/TND-ASCENSION.md 7.3, THE CRUCIBLE -- its first form): a floor of his choosing, again and
# again, and he cannot die there. YCRU: this run is the Crucible's; CRUF: its floor (Left and Right on the menu's
# line, 1..99). Above the mirror, as the menu's own cells are: the start lays the boot image under them.
YCRU, CRUF = _kept("crucible", 1), (_above("crucible_floor", [1]) if FILM else cart.data(Table([1]), "crucible_floor"))
CRUT = cart.var("crucible_was")                    # (the floor before this light: 0 at a run's first)
# ASCENSION C3: THE CRUCIBLE'S SETUP (the player: "the crucible should have a way of selecting which enemies, their
# behavior and show what key presses you made, look at how DMC5 does it"). On the menu, A on the Crucible's line
# opens it: FLOOR; PAWNS 0..4, COMMON, ELITE, TYRANT (who stands -- the palace's own seven); THEY fight or stand;
# THEIR LIFE mortal or endless; INPUTS shown or not. Up and Down a line, Left and Right its value, A or Start
# begins, B goes back. SETV: the lines' values (0 unused: the floor is CRUF); MSET the page open; SROW his line;
# SDIRTY the lines whose value cell is not yet laid in the column. What a RUN reads is taken at its start and is
# nothing under his title film: CMASK who may stand (a bit a body), CSTE they stand, CENE endless, CINE inputs.
SETV = _above("setup_values", [0, 2, 0, 0, 0, 0, 0, 1]) if FILM else cart.data(Table([0, 2, 0, 0, 0, 0, 0, 1]), "setup_values")
MSET, SROW = _kept("setup_open", 1), _kept("setup_row", 1)
SDIRTY = _above("setup_dirty", [0xFE]) if FILM else cart.data(Table([0xFE]), "setup_dirty")
CMASK, CSTE, CENE, CINE = (_kept("crucible_" + k_, 1) for k_ in ("who", "stand", "endless", "inputs"))
SETB = _above("setup_base", [0, 0, 5, 5, 5, 7, 9, 5]) if FILM else cart.data(Table([0, 0, 5, 5, 5, 7, 9, 5]), "setup_base")
SETM = _above("setup_max", [99, 4, 1, 1, 1, 1, 1, 1]) if FILM else cart.data(Table([99, 4, 1, 1, 1, 1, 1, 1]), "setup_max")
BIT_T = _above("setup_bits", [1 << k_ for k_ in range(8)]) if FILM else cart.data(Table([1 << k_ for k_ in range(8)]), "setup_bits")
PWM = _above("setup_pawns", [0, 4, 12, 28, 60]) if FILM else cart.data(Table([0, 4, 12, 28, 60]), "setup_pawns")   # (bodies 2..5)
YRT, YMCB = cart.var("run_frames"), cart.var("run_best_combo")
YSF = cart.var("run_stance_frames", 3)
PNEW = cart.var("run_new_best")                    # (this run went past the record's floor)
STR_BEST = cart.data(Table(glyphs("BEST")), "str_best", borrow="auto")
BEST_X, BEST_Y = 124, 246                      # over the prompt (to calibrate)
STR_COMBO = cart.data(Table([3, FONT_CH.index("X"), 0, 0]), "str_combo")  # X + 2 digits
FK = {k: cart.var("fk_" + k) for k in
      ("x", "z", "yaw", "jt", "cf", "j", "rp", "pp", "a", "ra",
       "vx", "vy", "vz", "q", "t", "s", "c", "flags", "y", "aw")}
# THE TEXT ENGINE SHARES THE SKELETON'S SCRATCH: its sixteen cells live only
# while the HUD (after the objects) or the intro (before them) is writing
# words, and FK's only while the demons are being posed -- two phases a frame
# never overlaps -- so they are the same sixteen words (P10's movement state
# is what that bought). TX[k] is an alias, not an allocation.
from zeta.forge import Sym                                   # noqa: E402
_tx_keys = ("str", "x", "y", "sc", "rgb", "n", "gp", "w", "k", "r", "x0", "y0",
            "x1", "y1", "dl", "j")
TX = {k: Sym(int(list(FK.values())[i]), "tx_" + k, 1) for i, k in enumerate(_tx_keys)}
# ...and COPY's three parameters take FK's last cells, which the text engine
# leaves alone: COPY runs in the retry, the wave and the minds -- all before
# the objects are posed (P12's camera state is what that bought)
CP = {k: Sym(int(list(FK.values())[16 + i]), "cp_" + k, 1)
      for i, k in enumerate(("src", "dst", "n"))}
TRI_CELLS = cart.data(Table([int(TX[c]) for c in (     # the forge's two triangles
    "x0", "y0", "x1", "y0", "x0", "y1", "rgb", "x1", "y0", "x1", "y1", "x0", "y1",
    "rgb")]), "tri_cells")

# ---- P5: THE MUSIC -- Fable's synth theme, its stems gated by rank -------------
# sfx._synth_battle_stems, on this machine's voices: 148 BPM, a two-bar
# loop, eight layers -- drums, bass, the palm-muted chug, the half-time
# breakdown, and the phrygian lead hook revealing itself by rank (a
# fragment, the hook, the harmony a third up; the octave shred is rank
# eight, which no fight reaches -- as in the archive). Stem k sounds from
# rank k up, all riding one eased intensity (70 + 34 a rank, falling to
# nothing when he is down). The free voices, not the blow's:
#   ch1   the kick: a pulse dropping in pitch, a fast fade
#   ch3   the snare and the china: noise (a blow's slap takes it back)
#   ch5   the bass, ch6 the chug, ch7 the breakdown, ch8-10 the leads --
#         wave voices on two pages: a square, and a POWER CHORD (root,
#         fifth and octave summed and hard-clipped, as _power_chug does,
#         two root cycles a page so it plays at half the root)
# A step sequencer at the sixteenth, on the archive's own sample grid
# (step j at j * BEAT//4): a sixteenth is 4,864 samples and a frame 800,
# so at most one step falls in a frame, and its notes start on their exact
# sample through the event list.
BEAT = spec.SND_HZ * 60 // 148
SIX = BEAT // 4
LOOP = BEAT * 4 * 2                                   # 155,672 samples
A2 = 110.0


def semi_hz(s):
    return A2 * 2 ** (s / 12)


def page(samples):
    w = []
    for i in range(0, 256, 4):
        w.append(sum((samples[i + k] & 0xFF) << (8 * k) for k in range(4)))
    return w


_sq_page = [100 if i < 128 else -100 for i in range(256)]
_chug = []
for i in range(256):                    # 2 root cycles, 3 fifths, 4 octaves
    ph = i / 256
    sq = lambda c: 1 if (ph * c) % 1 < 0.5 else -1   # noqa: E731
    _chug.append(max(-14, min(14, (sq(2) * 5 + sq(3) * 4 + sq(4) * 3) * 4)) * 8)
# S3 (build 109, the card's wait the cart's to name): THE RECORD IN AS MANY PAGES AS ITS BAKE HAS. Two: the cart's page
# on five voices, the card's one on two, half a sample behind; five frames a read at the law's old wait. THREE: the
# cart's on three voices and the card's two on a pair each, a third and two thirds of a sample behind; three frames a
# read, asked to land in TWO frames -- 128 words a frame of the card.
HQ_NP = int(np.load(ROOT / "assets" / "tnd" / "song_hq.npz")["pages"]) if HQ else 0
# FOUR (S4; the player, of three on glass: "the music still sounds like theres static on the pockets speakers"): with
# three pages the walk cannot say a frame whole (its matrix is 766 of 800: a ceiling of 29 dB, however the values are
# chosen); with four it can, and what is left is the byte's rounding -- 43 dB over the record. The cart's page on two
# voices; the card's three on two, two and one, a quarter, a half and three quarters of a sample behind.
HQ_MAIN = {0: (), 2: (4, 5, 6, 7, 8), 3: (4, 5, 6), 4: (4, 5)}[HQ_NP]
HQ_HELP = {0: (), 2: (((9, 10), 0x8000),), 3: (((7, 8), round(65536 / 3)), ((9, 10), round(2 * 65536 / 3))),
           4: (((6, 7), 0x4000), ((8, 9), 0x8000), ((10,), 0xC000))}[HQ_NP]                              # (voices, held back)
HQ_FW = spec.WAV_WORDS * max(HQ_NP - 1, 1)             # the card's words a frame
HQ_BF, HQ_WAIT = {0: (5, 0), 2: (5, 0), 3: (3, 2), 4: (3, 2)}[HQ_NP]   # frames a block; the wait it asks (0: the law's four)
HQ_LAND = (HQ_WAIT or spec.SD_LATENCY) + 1             # frames from asking to the first it can be heard in
_noise, _lf, _acc = [], 0xACE1, 0          # a deterministic grain, softened
for i in range(256):
    _lf = (_lf >> 1) ^ (0xB400 if _lf & 1 else 0)
    _acc = (_acc * 3 + ((_lf & 0xFF) - 128)) // 4      # one-pole low-pass
    _noise.append(max(-110, min(110, _acc * 2)))
# (the song build's page 1 is the RECORD's: the mover lands a page of it
# there every frame -- P7 -- and nothing else walked the chug)
_bank = (page(_sq_page) + ([0] * spec.WAV_WORDS if SONG else page(_chug))
         + page(_noise) + ([0] * (spec.WAV_WORDS * (HQ_NP - 1)) if HQ else []))                       # (S1: page 3 on, the card's)
if HQ_NP >= 4:
    # (S4: six pages are 384 words the pool has not got -- and exactly the SHORT object list's words past its count,
    #  nothing's since the palace took the long list, L2. The count before them stays nothing: what the machine reads
    #  when no long list is named.)
    from zeta.forge import Sym as _SymW
    assert OL_AT != spec.OL_BASE and len(_bank) <= spec.OL_MAX * spec.OL_STRIDE
    WAVES = _SymW(spec.OL_BASE + 1, "wave_pages", len(_bank))
    cart._data.append((WAVES, Table(_bank)))
else:
    WAVES = cart.data(Table(_bank), "wave_pages")
PG_CARD = 3
cart.boot(spec.WAV_SRC, int(WAVES))
PG_SQ, PG_CHUG, PG_NOISE = 0, 1, 2

# the stems: (name, voice, page or None, base volume, fade a frame x16)
STEMS = (("drums", None, None, 0, 0),
         ("bass", 5, PG_SQ, 11, 18),
         ("chug", 6, PG_CHUG, 10, 26),
         ("breakdown", 7, PG_CHUG, 12, 9),
         ("lead_tease", 8, PG_SQ, 9, 0),
         ("lead", 9, PG_SQ, 11, 0),
         ("harmony", 10, PG_SQ, 9, 0))
NSTEM = len(STEMS)
HOLD, REST = 0, 1                                      # else 2 + note index
notes = []                                             # inc values, by index


def note(hz_):
    v = hz(hz_)
    if v not in notes:
        notes.append(v)
    return 2 + notes.index(v)


def lead_steps(events):
    out, at = [HOLD] * 32, 0
    for semi, beats in events:
        n = int(beats * 4)
        if at < 32:
            out[at] = REST if semi is None else note(semi_hz(semi))
        at += n
    return out


HOOK = [(0, .5), (3, .5), (5, .5), (3, .5), (0, 1), (1, .5), (0, .5),
        (7, .5), (5, .5), (3, .5), (1, .5), (0, 1.5), (None, .5)]
TIER_B = [(0, .5), (3, .5), (5, .5), (3, .5), (0, 1), (1, .5), (0, .5), (0, 4)]
HARMONY = [(3, .5), (7, .5), (8, .5), (7, .5), (3, 1), (5, .5), (3, .5),
           (10, .5), (8, .5), (7, .5), (5, .5), (None, 2)]
pat = {}
# drums: bit 0 kick, bit 1 snare, bit 2 china (sfx._stem_drums)
kpat = [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1,
        1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1]
pat["drums"] = [kpat[j] | (2 if j % 8 == 4 else 0) | (4 if j % 16 == 0 else 0)
                for j in range(32)]
line = (55, 55, 82, 55, 73, 73, 98, 73)               # the root-fifth riff
pat["bass"] = [note(line[(j // 2) % 8]) if j % 2 == 0 else HOLD for j in range(32)]
cpat = [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 1] * 2
roots = [55, 55, 55, 55, 82, 82, 82, 82, 73, 73, 73, 73, 98, 98, 98, 55] * 2
pat["chug"] = [note(roots[j] / 2) if cpat[j] else HOLD for j in range(32)]
bk = {0: 55, 3: 55, 6: 55, 8: 82, 12: 73, 14: 73}      # half-time, by step
pat["breakdown"] = [note(bk[j % 16] / 2) if j % 16 in bk else HOLD for j in range(32)]
pat["lead_tease"] = lead_steps(TIER_B)
pat["lead"] = lead_steps(HOOK)
pat["harmony"] = lead_steps(HARMONY)
assert len(notes) <= 254
if not SONG:                  # (the song build plays the record instead: P7)
    MPAT = cart.data(Table([sum(pat[st[0]][j * 4 + k] << (8 * k) for k in range(4))
                            for st in STEMS for j in range(8)]), "music_steps")
    MNOTE = cart.data(Table(notes), "music_notes")
MU = {k: cart.var("mu_" + k) for k in ("t", "step", "inten", "o", "code", "s",
                                        "kick", "drum", "dfade")}
if not SONG:
    MENV = cart.var("mu_env", NSTEM)                   # each stem's level x16
KICK_HI, KICK_DROP = hz(135), (hz(135) - hz(30)) // 4

# ---- P4: THE FIGHT ----------------------------------------------------------
# tear.py, in integers. A move LANDS when the attacker's posed fist, in its
# active frames, comes within the move's reach of the target's chin or gut
# (nearest decides: a head shot pays x1.35 and freezes 3 frames longer).
# Then both fighters freeze (HITSTOP -- "the single biggest feel
# contributor"), the target is stunned 12 + that many frames and knocked
# along the blow, the camera shakes. One hit per swing. 140 for him, 70 a
# demon; a demon that falls lies down and is gone, and when all three are,
# a new wave stands round the crossing.
#
# THE STRING (combat.resolve): every tap of A alternates the hands -- jab,
# cross, jab -- and every third tap of a string (taps within 22 frames)
# cashes out as a hook off the next hand. A tap during a swing is BUFFERED
# for 10 frames and thrown the moment the swing ends. A tap is read on
# RELEASE, as the archive reads it -- see THE GRAMMAR below.
# the small sounds' time cells (99: quiet), declared here because the fight
# rings them long before the sounds themselves are placed (P15's landing)
SG_T = {k: cart.data(Table([99]), "sg_" + k) for k in ("wt", "st", "gt", "nt")}
LAND_SHAKE = 5                  # P15: frames of shake a touchdown is worth
LAND_FOR = 8                    # ...and of squash: four poses, two frames each
LANDT = cart.var("land_t")      # the squash's frames left
# THE LEAN (tear.py 660, LEAN_VEL_GAIN / LEAN_LAT_GAIN). He leans into his
# run -- 0.11 rad at full speed, the archive's own figure, 18 of this
# machine's 1,024 -- and banks into a turn. The archive bends the spine;
# this machine places a whole object, so both halves tip together from
# the feet, where the mesh's origin already is.
LEAN_PITCH = int(round(0.85 * 1024 / (2 * np.pi)))   # units per (unit a frame)
LEAN_BANK = 14                  # the turn's bank at rest, eased an eighth a frame
LEANR = cart.var("lean_r")
CLEAR2 = int(0.65 ** 2 * ONE)   # tear.py JUMP_CLEARANCE: a flip clears a head
BARGE_KEEP = int(0.15 * ONE)    # tear.py _collide: 85% of the run is lost
F = {k: cart.var("f_" + k) for k in
     ("hs", "stop", "vx", "vz", "con", "ltap", "c3", "alt", "buf", "bmv",
      "mv", "dead", "shake", "act", "fx", "fy", "fz", "pc", "ps", "fight",
      "wave", "tilt", "py", "pvy", "acmb", "uwin", "foe",
      "sty", "chain", "cgr", "latch", "slow", "aim", "skip", "spd", "evf", "evt",
      "evk", "evx", "evz", "flipu", "ph", "kdir",
      "tgt", "plc", "aimh", "sec", "lrp", "brg", "dmi")}
# (P18: slow, aim, skip, aimh and sec were the quick turn's qtw, qtc and
# qts and METEOR's met and metd -- the same cells, so nothing else moves)
# ASCENSION A4: CONSTANT CELLS. A cell that is the same in every frame of this build READS as its constant, so
# forge.reach can see every test of it and drop what the test never reaches; its stores stay (they store that
# constant). Each is proved, not observed (games/tnd/docs/TND-PORT.md, A4):
#   f_tgt  the archive lock's demon (+1): 0. It is only ever its demon's index + 1 from L_NEAR, and the archive's
#          three are gone (st 4) every frame of the palace -- so -1 + 1 -- or stored 0, or itself.
#   f_acmb the air combo's frames: 0. Begun only by the jump-cancel when L_FOE finds a body aloft (none: the same
#          three); every other write is 0, a count down from a nonzero, or a top-up of a nonzero.
# Both boot 0, and the title's film (his recorded state) leaves them at their boot values.
from zeta.forge import Program as _Prog
CONST_CELLS = {int(F["tgt"]): 0, int(F["acmb"]): 0}
_load0 = _Prog.load

def _load_const(self, a):
    if int(a) in CONST_CELLS:
        return self.push(CONST_CELLS[int(a)])
    return _load0(self, a)
_Prog.load = _load_const
AIM = F["aim"]
TOKC = F["alt"]                 # (P18: f_alt, the old string's hand -- unused since
                                # the rhythm -- counts the attack tokens held)
RES, LVL, CLR = SY["n"], SY["dx"], SY["dst"]   # the horde: reserve, district, the
                                # clear's beat (three style scratch cells, unused)
# ---- P10: THE MOVEMENT LAYER (tear.py _action_move, _parkour, _boxing) ------
# L held is DEVIL TRIGGER. From the tank: UP enters PARKOUR -- a run whose
# speed ramps logistically to 0.13 a frame, turning at a fixed rate (so
# faster is WIDER: momentum), velocity gripping toward the facing and
# scrubbed when they fight; DOWN in the run is a QUICK TURN, and UP within
# 22 frames carries the speed into the new heading (else it settles into
# boxing). DOWN from the tank enters BOXING -- four-way steps on the cross
# latched at entry, heavy, mass in every step. Releasing L returns to the
# tank. A CHAIN counts clean transitions (re-entering within 26 frames
# while still moving), and the run pays STYLE every frame he threads fast
# (>= 0.11) within 3.2 of a demon: 0.85 x closeness x speed x (1 + 0.12 a
# link, to 8) -- the archive's way to SSS that is not a punch. In the air
# a second A is a FLIP: forward from the run, or any of four ways from the
# boxing stance (the cartwheel to the sides), spun by the renderer as the
# archive spins it. (f_sty 0 tank, 1 parkour, 2 boxing; the targeted modes
# -- prowler, fencing, meteor, the dodges -- come with the lock.)
PACE = 0.6
# P16: THE RUN GETS THERE. The ramp is not the logistic alone: the speed is
# scrubbed toward the velocity each frame (below), which follows it at the
# grip's 0.34, and together seed 0.35 / growth 0.09 took 79 frames to nine
# tenths of top. On the tape the median run was 17 frames long and not one
# frame of 874 was run at nine tenths. Seed 0.55 / growth 0.30 gets there
# in about 19. The top, the grip and the scrub are unchanged.
PK_TOP, PK_SEED = int(0.13 * ONE), int(0.13 * 0.55 * ONE)
PK_GROWTH, PK_FR, PK_GRIP = int(0.30 * ONE), int(0.84 * ONE), int(0.34 * ONE)
PK_INVTOP = int(ONE / 0.13 * ONE) >> 16                 # (1 / top, Q16)
PK_TURN = int(round(0.085 * PACE * 1024 / (2 * np.pi)))  # yaw units a frame
CHAIN_GRACE, CHAIN_SPEED2 = 26, int(0.10 * 0.10 * ONE)
QT_WINDOW, QT_COOL = 22, 30
# ---- P18: THE FOUR MODES (games/tnd/docs/TND-PORT.md P18) ------------------------------
# The base is the TANK -- unit-like, exact: Left/Right turn, Up/Down walk.
# Every attack goes the way the pad points, relative to his facing, and
# snaps there, so you know where it lands. A is the DODGE, that way too.
#   R      TARGETING: the nearest demon locked, he plants and faces it;
#          Left/Right change targets, Up/Down step the shot high/mid/low;
#          an attack HELD slows the world to a third (FOCUS) until let go
#   L      THE BOXER: square steps on the cross he held; A jumps, and with
#          a direction it is a directional jump and flip
#   L + R  THE RUN: he runs the way the pad points round the target, the
#          camera anchored on it; the gun shoots it
SQ_TARGET = 3                   # f_sty: 0 tank, 1 run, 2 boxer, 3 targeting
HORDE0, HSTEP, CLEAR_FOR = 30, 15, 150   # THE HORDE: the first district's reserve,
                                # each next one's more, and the beat between them
SLOW_EVERY = 3                  # FOCUS: the world moves one frame in three
FOCUS_HOLD = 3                  # ...once an attack is held past a tap (CHORD_SLOP)
SLOW_LAUNCH = 40                # a launcher that lands: 40 of the fight's frames
                                # (two seconds of glass, its hitstop and rise), and
                                # the gun tracks the body in the air
RUN_TURN = 48                   # the run's turn toward the pad: 17 degrees a frame
RUN_DT = 20                     # P20: R's second press within this many frames
FREE_TURN = 12                  # P20: the free run turns as the tank does
RUN_STAND = int(0.02 * ONE)     # P24: under this speed, in the run, he stands
WJ_KICK = int(0.30 * ONE)       # P25: the wall jump's push off the wall, a frame: across a
                                # street (8.1 wall to wall, for him) before he is down, so
                                # the next wall is his -- in the run and the boxer alike
WJ_COYOTE, WJ_MAX = (12 if PARK else 8), (2 if LAYER == 13 else 6 if PARK else 2)   # (P58: six in the park, for its chimneys; P62: 12)
# ...the frames a touch still counts, and how many an air
WJ_FRAMES = 24                  # ...and how long it throws him (a flip's length the spin knows)
# P27: THE SLIDE (the player, asked what Down should do in the run: "slide!!").
SLIDE_MIN = int(0.09 * ONE)     # he must be running this fast to go down into one
SLIDE_MAX, SLIDE_LEAST = 44, 16   # frames: the longest (Down held), and the least once begun
LOCKJAB_REACH, LOCKJAB_MAX, LOCKJAB_STEP = int(0.95 * ONE), int(6.0 * ONE), int(1.5 * ONE)   # (K6: an arm's reach; the farthest a
#  locked jab glides from; the most it glides in a fight frame)
SLIDE_BOOST, SLIDE_KEEP = int(1.30 * ONE), int(0.975 * ONE)   # it starts faster than he ran -- a
                                # lunge at the ball -- and scrubs: 5.4 units held, from a full run
                                # ("make the slide go out a bit further"; it was 1.12 and 3.9)
SLIDE_UP = 6                    # frames to come back up out of it
RDT, FRUN = cart.data(Table([255]), "r_dt"), cart.var("f_frun")   # (long ago)
GUN_CONE = 46                   # the free shot's line: 16 degrees either side
GUN_AIM2 = int(13.0 ** 2 * ONE)
CLOSE_CALL = 30                 # style, a fist dodged through
STEADY, PAUSE = 14, 55          # the rhythm, from the end of the last blow of the
                                # string: a tap during it or within 14 frames keeps
                                # time; 15..55 is a WAIT; longer, a new string
SEC_MAX = 2                     # shots inside a string before it is lost
BOX_RATE, BOX_FR = int(0.016 * PACE * ONE), int(0.865 * ONE)
FLIP_V = int(0.20 * ONE)
FLIPS = ((int(0.18 * ONE), 20), (int(0.14 * ONE), 20),
         (int(0.15 * ONE), 24), (int(0.15 * ONE), 24))   # fwd, back, left, right
PK_STYLE_SPEED, PK_NEAR = int(0.11 * ONE), 3.2


def held(bit):
    p.emit("load 1").push(bit).emit("and")


def aim_floor_y(g):
    """P124: push the height the run's downward line ends at -- the mark's (YAD 1, the air) or the floor's (YAD 2)"""
    g.load(YAD).push(1).emit("eq").load(LNDY).emit("mul").push(int(0.05 * ONE)).emit("add")


def park_turn(also_head):
    """P69 (the player: "make the running left right thurning while running smoother, use the laser in the gun for
    reference"): the park's run turned a notch (the runturn knob: 13, 4.6 degrees) on every frame the pad was held,
    all at once -- and SLOWED, on every third frame only, where the fight's time runs: his heading, the laser on it
    and the lens after it went round in 4.6-degree steps twenty times a second. Its turn is a RATE now, in 256ths of
    a notch: it comes to the knob's by half of what is left a frame and goes by three quarters when the pad is let
    go; and it is paid EVERY frame -- slowed, the slow knob's share of it, the fraction carried."""
    tl = p.label("pkturn")
    if also_head:                              # (a held frame: his body comes to his heading a frame behind it, as
        p.load(YAW).store(HEAD)                # the fight's own frames have it)
    p.set(W["dg"], 0)
    held(spec.PAD_LEFT)
    p.emit(f"jz {tl}_r")
    knob(p, "runturn").emit("shl 8").store(W["dg"]).emit(f"jmp {tl}_t")
    p.mark(f"{tl}_r")
    held(spec.PAD_RIGHT)
    p.emit(f"jz {tl}_t")
    knob(p, "runturn").emit("shl 8", "neg").store(W["dg"])
    p.mark(f"{tl}_t")
    p.load(W["dg"]).emit(f"jz {tl}_rel")
    p.load(W["dg"]).load(PARK_TR).emit("sub", "dup", "abs").push(16).emit("lt", f"jz {tl}_big")
    p.emit("drop").load(W["dg"]).store(PARK_TR).emit(f"jmp {tl}_adv")
    p.mark(f"{tl}_big")
    p.emit("shr 1").load(PARK_TR).emit("add").store(PARK_TR).emit(f"jmp {tl}_adv")
    p.mark(f"{tl}_rel")
    p.load(PARK_TR).emit("dup", "abs").push(64).emit("lt", f"jz {tl}_dec")
    p.emit("drop").set(PARK_TR, 0).emit(f"jmp {tl}_adv")
    p.mark(f"{tl}_dec")
    p.emit("shr 2").store(PARK_TR)
    p.mark(f"{tl}_adv")
    p.load(PARK_TR)
    p.load(SLOWON).emit(f"jz {tl}_full")
    knob(p, "slow").emit("mini 7").push(int(PARK_RCP)).emit("add", "loadi", "mulq")
    p.mark(f"{tl}_full")
    p.load(PARK_TACC).emit("add", "dup").store(PARK_TACC).emit("shr 8").store(W["dg"])       # (whole notches, floored)
    p.load(PARK_TACC).load(W["dg"]).emit("shl 8", "sub").store(PARK_TACC)
    p.load(YAW).load(W["dg"]).emit("add").push(1023).emit("and").store(YAW)
    if also_head:
        p.load(YAW).store(F["cgr"])


def speed2():
    """push |v|^2 (Q16)"""
    p.load(F["vx"]).emit("dup", "mulq").load(F["vz"]).emit("dup", "mulq", "add")


# ---- P11: THE LOCK (tear.py _action_move's TARGET, _cycle_target, _meteor) --
# R held locks the nearest living demon (a red marker over it); a left/right
# flick in the tank moves the lock round him by bearing. Standing still
# locked for 6 frames PLANTS -- he squares up to it, and the gun then
# hitscans it at any range. Locked, the styles become their targeted
# selves: the run is the PROWLER (it turns three times as fast, for
# threading), the boxing stance is FENCING (its cross re-latched onto the
# target every frame, the steps quicker and crisper), and the two FLIP into
# each other live -- Down in the run, Up in the stance -- each flip paying
# style (9 x (1 + 0.1 a link)); Up with a direction from the stance is
# METEOR, running the circle round it (Up reels you in, the direction
# alone drifts you out). Jump with a direction in the stance is a DODGE.
# (f_tgt the slot or -1, f_plc the plant's count, f_met/f_metd the meteor
# and its turn, f_lrp last frame's left/right, f_brg a bearing, f_dmi the
# demon whose mind is running.)
PLANT_HOLD, SWITCH_STYLE = 6, 9.0
PK_TURN_FAST = int(round(0.24 * PACE * 1024 / (2 * np.pi)))
FENCE_RATE, FENCE_FR = int(0.044 * PACE * ONE), int(0.72 * ONE)
METEOR_IN, METEOR_OUT, METEOR_RMIN2 = int(0.055 * ONE), int(0.022 * ONE), int(1.6 * 1.6 * ONE)
DODGE_V, DODGE_F = int(0.15 * ONE), 12
L_BRG, L_NEAR = p.label("brg"), p.label("near")
VPS, VPC = cart.var("vis_ps"), cart.var("vis_pc")   # the camera's pitch, sin / cos
# ---- P12: THE CAMERA OPERATOR (tear.py _cam, _target_cam) -------------------
# The follow stays the base -- its yaw an eighth of the arc behind his,
# three back, at the archive's height. Over it, in the archive's priority:
#   JUGGLE   a body aloft (the lock's, or the one he follows up): the
#            over-the-shoulder shot pulled back and raised with its height,
#            gazing between his chin and its
#   AIM      planted on the lock: over the right shoulder at its chin
#   ALIGN    the haymaker connects: the same shot at who it hit, for the
#            hitstop and 16 frames -- the money shot
# blended in and out by a smoothstepped weight; then, on top, the CHARGE
# shot (R held while B charges: tight on the shoulder, eased in over the
# 26-frame charge) and the PUNCH overhead (the tank, a strike button held
# choosing its aim: back and up, looking down at the compass). Every shot
# is an eye and a point to look at, solved to yaw and pitch by bisection.
CAM_W = {k: cart.var("cam_" + k) for k in ("sp", "kind", "who", "hal", "halt", "ch",
                                           "chh", "pu", "sh", "cv")}
CAM_W["d"] = cart.data(Table([3 * ONE]), "cam_d3")     # the follow's distance, eased
if SONG:                     # P7's record state (here: the pause's QUIT resets it)
    SM = {k: cart.var("sm_" + k) for k in ("cur", "pos", "pend", "q", "acc", "bib", "phr",
                                            "bus", "t", "r", "last", "hs", "ref", "dwell",
                                            "ret", "j")}
# M5 (the player, 2026-12-06: "its time to revamp the feet floor thing, its just it constantly looks like a waddle and not
# at the right cycle speed ... kick boxing movement fused with dancing to metalcore. synced with the music"): HIS FEET
# KEEP THE RECORD'S TIME. The record is 122 beats a minute and every section begins on a bar: 118 frames a bar, 29.5 a
# beat. BEAT_F counts the frames of the bar that is playing (nothing at a section's seam), and the three things his
# feet do standing are read off it, not off their own clocks: the guard's groove is one bar (its four drops fall on
# the four beats); the tank's walk is a stride a beat (a step on the beat and one between); the boxer's steps are a
# cycle a beat. Not under his cut film; with the new body and the record only. TND_BEAT=0: as before.
BEAT_ON = SONG and PALACE and bool(os.environ.get("TND_BODY")) and os.environ.get("TND_BEAT") != "0"
BAR_FRAMES = 118
if BEAT_ON:
    BEAT_F = cart.var("beat_f")
def beat_pose(old_, poses_a_bar, mask=None):
    """( -- pose index ) by the bar's frame; or, under his cut film (and without the record), as it was: old_() pushes that"""
    if not BEAT_ON:
        old_(); return
    bp_ = p.label("beatpose")
    if FILM:
        p.load(OLDF).emit(f"jz {bp_}_b")
        old_(); p.emit(f"jmp {bp_}")
        p.mark(f"{bp_}_b")
    p.load(BEAT_F).push(-(-poses_a_bar * 65536 // BAR_FRAMES)).emit("mul", "shr 16")
    if mask is not None:
        p.push(mask).emit("and")
    p.mark(bp_)
# THE ACTION SHOT (tear.py _action_cam, _follow_cam, _prowl_cam): the tank's
# follow stays as it has played -- three back, square, pitched 20 -- while
# DEVIL TRIGGER's follow comes in to 2.6 and leans onto the right shoulder
# (RE5's over-the-shoulder), BOXING pulls out to 4.0 and FENCING to 5.4,
# both facing the cross (or the target). Distance and lean ease (0.07).
# The PROWLER blends to its own low, close panther's-eye shot toward the
# target -- lower and tighter with speed, boring in within 10 units -- in
# at 0.024 a frame and out at 0.028, or CUT straight to it if he already
# faces the target.
TANK_D, DT_D, BOX_D, FENCE_D = 3.0, 2.6, 4.0, 5.4
TGT_D, TGT_SH, FOCUS_D = 2.8, -0.55, 2.2          # P18: targeting, over the shoulder
BOXT_SH = -1.0                                    # (ASCENSION S2: the boxer's, wide of him)
AIM_AHEAD = 6.0                                   # (S4: with nobody chosen, the shooter's lens looks this far before him)
EX_D, EX_SH, EX_UP = 1.6, 0.8, 1.75               # (R2, X1: the execution's lens -- behind him, to his right, over his
                                                  #  feet: X1 "more cinematic over the shoulder", in from 2.4, 0.9, 2.1)
DT_SH, BOX_SH, DIST_EASE = -0.5, -0.12, 0.07
PROWL_D, PROWL_UP, PROWL_PITCH = 4.3, 2.5, 0.34
PROWL_SURGE, PROWL_CROUCH, PROWL_FLAT = 1.0, 0.45, 0.12
STALK_RANGE, STALK_PULL, STALK_DROP = 10.0, 1.9, 0.75
CARVE_IN, CARVE_OUT, SNAP_CONE = 0.024, 0.028, 0.6
L_GAZE, L_YAW = p.label("gaze"), p.label("yaw")
L_SHOT, L_BLEND = p.label("shot"), p.label("blend")
AIM_DIST, AIM_UP, AIM_SH = 2.1, 2.35, -0.48
JUG_FLOOR, JUG_BACK, JUG_RISE, JUG_LOOK = 0.6, 0.55, 0.38, 0.55
CHIN = 1.55                                  # his chin, theirs (near enough)
CH_DIST, CH_SH, CH_UP, CH_FULL, CH_EASE = 1.6, -0.72, 2.32, 26, 0.13
PU_DIST, PU_UP, PU_PITCH, PU_EASE = 3.6, 2.55, 0.20, 0.30
ALIGN_LINGER = 16


# ---- P9: THE AIR (tear.py _locomotion_tail, _air_follow, _resolve_hits) -----
# X jumps -- an instant edge, a light rise and a heavy fall to the same ~1.73
# unit peak. A REAR uppercut that lands opens a 40-frame window: jump inside
# it with a body aloft and he RISES WITH it, eased to just below it and 0.8
# units off, turned to face it, its fall held to a drift -- an air combo
# that every connecting air hit tops back up. The special, in the air, is
# the SPIKE: it slams the body down. (f_py his height, f_pvy his rise,
# f_acmb the follow's frames, f_uwin the window, f_foe who he follows.)
JUMP_V0 = int(round(0.186 * ONE))
JUMP_RISE, JUMP_FALL = int(round(0.010 * ONE)), int(round(0.024 * ONE))
QD_F = 6                                       # the tank's dodge: frames
AIR_SH = -0.9                                  # how far to his right the lens stands while he is in the air
# P50 (the player: "the running should also have an animation while you
# are falling. just make the whole running feel better like a true
# parkourist"): in the air the run is a LEAP (games/tnd/tools/tnd_acro.py: the
# drive, the stride, the gather -- seven shapes by how fast he rises or
# falls); he comes down ABSORBED, deep in the knees, rising into the
# stride over LAND_RF frames; and down from a flip with his speed, he
# ROLLS over the shoulder, ROLL_F frames, keeping it.
LEAP_TOP, LEAP_BOT = int(0.19 * ONE), int(-0.25 * ONE)   # the vertical speeds the leap's first and last shapes are at
LEAPK_D = int(round(12 * ONE / ((LEAP_TOP - LEAP_BOT) / ONE)))   # (P52: a fall or a flip: over that range)
LAND_RF, ROLL_F, ROLL_K = 8, 16, 8             # the absorb's frames; the roll's; its evade kind
ROLL_C = int(round(float(np.load(BODY_DIR / "acro.npz")["roll_centre"][0]) * ONE))   # its ball's middle
ROLL_SPD = int(0.05 * ONE)                     # he must be going at least this fast to roll
# P52 (the player: "the overal jump feels a bit cartoony in the distance
# covered, a held jump release should be that distance long jump,
# olympic style"). The run's jump went 5.0 units -- six and a half
# metres at his height -- with his feet 1.64 up, on every press. Now, in
# the run, A is read when it is LET GO:
#   a TAP is a running jump, heavy: 2.9 units, his feet 0.8 up (the
#     lab's first step), eighteen frames, the same pull up and down;
#   HELD past LJ_HOLD frames and let go, the LONG JUMP: about six units
#     at his full pace, low (his feet 0.55 up) and flat, thirty-seven
#     frames under a pull close to the world's (1.5 x g at his scale):
#     the hang, then the jackknife.
# How far either goes is how fast he is going. (The flip in the air,
# the boxer's and the tank's jumps keep their own.)
# (P55, the player: "the long jump should just be after holding the jump button": A held LJ_HOLD frames of glass
# in the run, and let go, whatever his pace; held longer, time slows as for any held button -- and while it is
# held the long jump's landing is SHOWN: "the location of the jump should be in slow motion")
LJ_HOLD = 12
FLIP_FALL = int(0.050 * ONE)                   # P55: a flip comes down this hard ("drop more immediately")
_JK = 12190                                    # the jump knob's own beginning (KNOBS_L1)
# P58 (the player, of the park: "his running jump felt a bit low before ... we want to be able to have strong
# platforming capability"): in the park the tap leaves faster -- its top about 1.3 where it was 0.8, about 3.8
# far at his pace where it was 3.1 -- under the same pull
TAP_G, TAP_V0 = int(0.0198 * ONE), (0.235 if PARK else 0.189)
PARK_COYOTE, PARK_BUFFER = 10, 10              # frames off an edge a jump still counts; an early A remembered (P62: 10, 10)
# P59 (the player, of the park: "maybe long jump should be down in running where you can see the dot extending to
# judge it correctly, and the jump be on press no release ... too slidy i should feel more snappy to the ground"):
# B held down in the run charges the long jump (MY READING of "down": held down -- the pad's Down steers), its launch from LJ_LO to LJ_HI of the long jump's own over LJ_MAX
# frames -- about 3 to 9 units at his pace -- its landing shown all the while; let go, he goes
PARK_LJ_LO, PARK_LJ_HI, PARK_LJ_MAX = 0.5, 1.5, 40
PARK_GRIP, PARK_COAST, PARK_ACC = int(0.70 * ONE), int(0.62 * ONE), int(0.60 * ONE)   # (were 0.34, 0.84, 0.30)
# R3 (the player, 2026-12-06: "the tank and boxer feel insanely good now, i feel the weight, the running still feels a
# bit arcady"; his tape of that day: standing to nine tenths of his top pace in 5 frames, top pace to standing in 6):
# THE RUN HAS WEIGHT. It is DRIVEN up to pace -- from a fifth of it, about a quarter of a second to nine tenths -- and
# BRAKED down from it over about ten frames. His turning is as it was. With the new body only (its stride is rebuilt
# on the ground it covers: build/him/kit/runcycle.py). TND_RUNW=0: as before.
RUNW = PALACE and bool(os.environ.get("TND_BODY")) and os.environ.get("TND_RUNW") != "0"
if RUNW:
    PARK_COAST0, PARK_ACC0 = PARK_COAST, PARK_ACC                # (his cut film is played by the run it was cut under)
    PARK_COAST, PARK_ACC = int(0.76 * ONE), int(0.30 * ONE)      # (measured in the game: 15 frames up to nine tenths, 10 down to standing)
PARK_FALL = int(0.0198 * 1.7 * ONE)            # the tap's pull coming down: 1.7 of its pull going up
PARK_KICK_INTO = int(2.5 * ONE)                # a kick off a wall only going into it: into x 2.5 > along (~22 deg)
PARK_SUPER_V, PARK_SUPER_SPD = int(0.20 * ONE), int(0.13 * 1.45 * ONE)   # the superman punch: a lunging leap
# (snappier is less time in the air; the obstacles stay as they are, so the reach comes back as pace: his top in
# the run a quarter more -- the tap 3.8 units again, coming down hard)
PARK_TOP = int(0.13 * 1.24 * ONE)
PARK_AIRBRAKE = int(0.88 * ONE)                # (the pad let go in the air: his pace a frame)
PARK_NUDGE = int(0.05 * ONE)                   # P61: the pad in the flip, aside, a frame (about 1.5 units held all the way)
# P62 (his tape of P61, twenty minutes: 62% of the run in slowed time; in real time 32 of 75 attempts cleared;
# 23 failures a little short of the box -- 0.4, at its face -- 15 past it, a flip carried over a short top, 14
# run off an edge unjumped, 7 under the chimney's cap; A never tapped, held a median 17 frames; standing still
# on a box 58% of the real time -- "it should still be human playable not in slow mo"):
PARK_CATCH = int(0.7 * ONE) + 1                # THE LEDGE CAUGHT: in the run's air, this far under a top is on it
PARK_FLIP_HALF, PARK_FLIP_LOW = int(0.13 * 1.24 * 0.5 * ONE), int(0.13 * 1.24 * 0.15 * ONE)   # the flip's pace by the pad
PARK_KICKV = int(0.24 * ONE)                   # a wall kick's rise (the flip's is 0.20)
PARK_UPKICK = int(0.16 * ONE)                  # P65: the kick straight up a face: 1.3 units
PARK_CATCH_V = int(0.05 * ONE)                 # P66: the ledge is caught only by a jump rising slower than this
# P68: the dive's rise; the frames it is a blow. P69 (the player: "tackl should be higher like hitting the ceneter
# of mass of he clone"): 0.15 -- 0.4 up, twelve frames -- and its poses fly half a unit over that (the bake): his
# body crosses at a standing body's middle, and his shoulder strikes there
PARK_DIVE_V, PARK_DIVE_N = int(0.15 * ONE), 16
PARK_DIVE_K = int(round(12 * ONE / 0.275))            # (its thirteen poses over its rise and fall: 0.15 to -0.125)
PARK_DIVE_REACH, PARK_DIVE_HIGH = int(0.7 * ONE), int(0.95 * ONE)   # (his shoulder: ahead of him; and where on a body it lands)
PARK_SLIDE_N = 18                              # P75: the frames the slide is a blow
PARK_ROLL_BRAKE = int(0.80 * ONE)              # P63: Down held in the roll: its pace a frame
PARK_INVTOP = int(ONE / (0.13 * 1.24) * ONE) >> 16
LONG_G, LONG_V0 = int(0.0032 * ONE), 0.0595
TAP_K, LONG_K = int(TAP_V0 * ONE / (_JK / ONE)), int(LONG_V0 * ONE / (_JK / ONE))   # x the jump knob
def _leapk(v0_):                               # the leap's shapes over the flight: twelve over 2 v0 of vertical speed
    return int(round(12 * ONE / (2 * v0_)))
# P51 (the player: "the boxing jump flips should be calibrated by being
# able to jump over the clone in all four directions"): the boxer's flip
# goes OVER a body -- from a jab's reach on this side of it to a jab's
# reach on the other: FOUR of his widths, its tuck clear of a head 1.41
# up as it passes over (its rise 0.17: 1.4 at the top).
QF_V0 = int(0.17 * ONE)                        # the boxer's flip: its rise
QF_W = 4                                       # ...and how far, in his widths x the dodge knob

def _air_frames(v0_):
    """frames his arc is integrated before he is down again (the aloft code's own steps)"""
    y_, v_, n_ = 1, v0_, 0
    while True:
        v_ -= JUMP_RISE if v_ > 0 else JUMP_FALL
        y_ += v_
        n_ += 1
        if y_ <= 0:
            return n_
QF_T = _air_frames(QF_V0)
UWIN_F, ACMB_F, ACMB_REFRESH = 40, 110, 48
# ASCENSION K1 (games/tnd/docs/TND-PORT.md): the palace's air. kin_rise his rise at Y's press; kin_hang the frames he and the
# body he threw up are HELD at their height (his hook's own recovery: he cannot act sooner), kin_who that body.
# (2026-12-04, the player, having had it explained -- a jump with no direction held, then Y in its rise: "just turn
# off the arial things, i dont want them anymore". OFF. TND_KIN_AIR=1 builds it. What he kept: the sweep (K2), the
# bodies' flight and what they meet (K3), and the boxer's fists off the floor named KICK -- KIN_WORDS.)
KIN_AIR = PALACE and os.environ.get("TND_KIN_AIR") == "1"
KIN_WORDS = PALACE and os.environ.get("TND_KIN_WORDS") != "0"
KIN_HANG, KIN_DRIFT = 30, int(round(0.02 * ONE))
# ASCENSION K2 (the player, of Y pressed in the boxer's flip -- the flip's kick with the haymaker's worth: "can be
# tuned more towards a area of control move, its very strong and throws the enemies around if not utterly killing
# them in gorey detail"): THE SWEEP. It takes what a jab takes; it reaches 1.6 where the kick reaches 1.25; and what
# it meets is sent STRAIGHT OUT FROM HIM, as hard as it was. TND_KIN_SWEEP=0: as it was.
KIN_SWEEP = PALACE and os.environ.get("TND_KIN_SWEEP") != "0"
# ASCENSION K3 (the player: "the idea of kinetic fighting we were trying to do has more to do with enemies flying from
# the force of the hits and making contact with other enemies and walls, impact and momenentum is key"; his tape
# 20261204-154648: 93 bodies sent at 0.15 a frame or more went a median of 2.1 units, 41 met another body, none a wall):
#   A BODY SENT HARD KEEPS ITS SPEED LONGER (FLY_KEEP a frame while it is over FLY_V; then the slide's own 0.88);
#   WHAT IT MEETS IS HURT BY HOW FAST IT CAME: a wall 1, 2 or 3 off it, and it comes BACK off the wall with FLY_BOUNCE
#     of its speed; another body 1, 2 or 3 off the one met, 1 off itself when it came hard, half its speed to each --
#     and the one met may meet a third at once;
#   and each is his: a way of its own (the wall's, the body's), paid, CRASH in the feed. TND_KIN_FLY=0: as it was.
KIN_FLY = PALACE and os.environ.get("TND_KIN_FLY") != "0"
FLY_V, FLY_KEEP, FLY_BOUNCE = int(0.10 * ONE), int(0.95 * ONE), int(0.45 * ONE)
FLY_WALL, FLY_BODY, FLY_WORTH = (int(0.12 * ONE), int(0.25 * ONE)), (int(0.25 * ONE), int(0.50 * ONE)), 20
if KIN_FLY:
    KFK, KFS, KFX, KF_YAB, KF_YK, KF_YBR, KF_YBJ = (cart.var("kin_fly_" + n_) for n_ in ("keep", "speed", "more", "yab", "yk", "ybr", "ybj"))
    KFW = cart.var("kin_fly_walled", 7)          # (the frame before which a wall does not strike a body again: a third of a second)
    # (THE TITLE'S FILM IS HIS STRETCH AS HE PLAYED IT, by this code: under it the bodies fly, bounce and meet as
    # they did when it was cut -- kin_fly_on is nothing there, and each rule below reads it)
    KFON, KFKEEP, KFB, KFC = (cart.var("kin_fly_" + n_) for n_ in ("on", "keeps", "bounce", "again"))
SWEEP_REACH, SWEEP_DMG = int((1.6 - 0.75) * ONE), 1
if KIN_SWEEP:
    KSX, KSZ, KSB, KSP = (cart.var("kin_" + n_) for n_ in ("keep_qx", "keep_qz", "keep_brg", "sweep_pose"))
if KIN_AIR:
    KRV, KYD, KHG, KHK = (cart.var("kin_" + n_) for n_ in ("rise", "y_down", "hang", "who"))
FOLLOW_GAP, FOLLOW_RANGE = int(round(0.12 * ONE)), 0.80
FOLLOW_EASE = int(round(0.34 * ONE))
SLOWFALL = int(round(0.03 * ONE))
SLAM = int(round(0.62 * ONE))
L_FOE = p.label("foe")
L_STEER, L_LINE = p.label("steer"), p.label("line")
L_RAY, L_LAND, L_FIRE = p.label("ray"), p.label("land"), p.label("fire")
L_RING = p.label("ring")
PHP = cart.data(Table([140]), "p_hp")
FRIC = int(round(0.82 * ONE))                   # tear.py: body friction
# ---- P21: THE BASE LAYER'S KNOBS. The feel of the tank is tuned ON GLASS: in
# a layer-0 build, SELECT held makes the d-pad a tuner (Left/Right pick a
# knob, Up/Down turn it a notch) and the screen shows the knob and its notch
# (50 is where it started). The tape carries every press home, so the replay
# reads the values chosen -- no card trip a guess. (name, start, a notch)
# THE STARTS ARE THE PLAYER'S (in a base build: BASE_SET), from his sessions
# on glass on 2026-11-21 ("this feels the best so far"; then "this looks
# good, i think i crounch could be more subtle"). The first base's notches
# were left at walk +17, ramp +17, turn +2, quick turn +9, the lens 5 nearer
# and 5 lower, the wall's slide all the way off; the second kept the heavy
# grade and went looking for a shorter pick-up. The game above the base
# keeps its own until the layer is merged.
BASE_SET = dict(walk=int(0.032 * ONE) + 17 * int(0.002 * ONE),      # 0.066: twice the archive's
                ramp=int(0.22 * ONE) + 17 * int(0.03 * ONE),        # 0.73: all but at once
                turn=14, qturn=80,                                  # half round in 7 frames
                camd=int(3.0 * ONE) - 5 * int(0.2 * ONE),           # 2.0 behind
                camh=int(2.15 * ONE) - 5 * int(0.1 * ONE),          # 1.65 up
                pick=8, grade=2) if BASE else {}
# (name, start, a notch, least, most). THE LIMITS ARE THE GAME'S SAFETY: on
# the second base tape the pick-up's knob was turned to -10 frames, and the
# pick-up it began counted down from -10 for ever -- he stood bowed for the
# last seventeen seconds. No knob can now reach a value the game cannot play.
KNOBS = (("walk", WALK, int(0.002 * ONE), int(0.01 * ONE), int(0.12 * ONE)),            # 0 his pace
         # 1 HIS LEGS: poses of the stride a unit of ground. Planted, the
         # long stride wants 20 (a pose every 0.05) -- five steps a second
         # at his pace; at 13.3 it is 3.3 steps a second, and his feet give
         # up a third of the ground. (Weight, once this knob, is settled.)
         ("legs", int(ONE / 0.075), int(0.67 * ONE), int(ONE / 0.14), int(ONE / 0.04)),
         ("turn", 12, 1, 2, 40),                                    # 2 the tank's turn, a frame
         ("qturn", 44, 4, 8, 256),                                  # 3 the quick turn's, a frame
         ("camd", int(3.0 * ONE), int(0.2 * ONE), ONE, 6 * ONE),    # 4 the follow's distance
         ("camh", int(2.15 * ONE), int(0.1 * ONE), int(0.8 * ONE), 4 * ONE),   # 5 ...and its height
         ("light", LIT_AMB0, 1, 4, 24),                            # 6 the town's own dark (of 32)
         ("pick", 18, 2, 0, 60),                                    # 7 frames a pick-up holds him
         ("grade", 1, 1, 0, 2),                                     # 8 the glass's curve: 0 off, 2 heavy
         ("bow", 40, 8, 0, 128))                                    # 9 how far he bows to pick up
KNOBS = tuple((k, BASE_SET.get(k, v), st_, lo_, hi_) for k, v, st_, lo_, hi_ in KNOBS)
# LAYER 1'S PAGE: the left shoulder. (The base's knobs are settled in a
# layer-1 build -- they read as the constants the player left them at.)
# (The values are the PLAYER'S, read off his tapes of the layer on glass,
# 2026-11-21 -- twenty minutes, then ten more turning them again: the run
# 1.24x (0.16 a frame), turning 13 a frame, gripping at 0.90 -- almost no
# drift, where the archive's run had 0.34 -- its lens 3.4 behind and
# trailing by 0.07; the boxer's lens 2.8 and its step half again the
# archive's; the jump the archive's own; the two clicks 44 frames apart.)
KNOBS_L1 = (("run", 81262, int(0.08 * ONE), int(0.5 * ONE), int(2.5 * ONE)),     # 0 the run's pace (x 0.13)
            ("runacc", 21626, int(0.03 * ONE), int(0.03 * ONE), int(0.9 * ONE)),   # 1 how fast it builds
            ("runturn", 13, 1, 3, 24),                             # 2 its turn, a frame (the tank's is 14)
            ("grip", 58976, int(0.04 * ONE), int(0.06 * ONE), ONE),   # 3 how soon he goes where he faces
            ("runcam", 222822, int(0.2 * ONE), ONE, 8 * ONE),      # 4 the run's lens, behind
            ("trail", 4588, int(0.01 * ONE), int(0.02 * ONE), int(0.25 * ONE)),   # 5 how soon it comes round
            ("boxcam", 183500, int(0.2 * ONE), ONE, 6 * ONE),      # 6 the boxer's lens, behind
            ("boxstep", 989, 60, 200, 2000),                       # 7 the boxer's step
            ("jump", 12190, int(0.01 * ONE), int(0.08 * ONE), int(0.4 * ONE)),   # 8 the jump
            ("dclick", 44, 2, 6, 60))                              # 9 frames between the two clicks
# LAYER 2'S PAGE: the strikes.
KNOBS_L2 = (("pivot", 176, 16, 128, 512),      # 0 his body's turn into a blow's way, a frame (512: at once)
            ("lunge", 58983, int(0.1 * ONE), 0, 3 * ONE),   # 1 how far a strike carries him (x its own; the player's)
            ("keep", 40, 4, 8, 160),           # 2 frames after a blow the string still stands
            ("hold", 14, 2, 6, 40),            # 3 frames a button is down before time slows
            ("slow", 3, 1, 2, 6),              # 4 ...to one frame in this many
            ("sjump", int(round(3.0 / 22 * ONE)), int(0.01 * ONE), int(0.05 * ONE), int(0.4 * ONE)),   # 5 the boxer's strafe jump, a frame (x 22: 3.0 units)
            ("fcam", int(1.3 * ONE), int(0.1 * ONE), int(0.6 * ONE), 4 * ONE),   # 6 time slowed: the lens, this far back
            ("wander", int(0.08 * ONE), int(0.01 * ONE), int(0.01 * ONE), ONE),  # 7 the boxer's lens: its share of the way, a frame
            ("dodge", int(0.20 * ONE), int(0.01 * ONE), int(0.08 * ONE), int(0.4 * ONE)),   # 8 the dodge, a frame (x 12: 2.4 units)
            ("mag", 6, 1, 0, 12))              # 9 rounds in the gun (0: it never runs dry)
SETTLED = {k_[0]: k_[1] for k_ in KNOBS + KNOBS_L1 + KNOBS_L2}
SETTLED["ramp"] = BASE_SET.get("ramp", int(0.22 * ONE))      # (weight: left at 0.73)
# THE LAB'S PAGE (P42): who stands there, how heavy they are and what a blow
# does to one -- and seven of the strikes' and the jump, to turn beside them.
KNOBS_LAB = (("who", 0, 1, 0, 5),                               # 0 who stands there (see LAB_WHO)
             # (weight and knock begin where HE left them on his first tape of the lab, 0.9 and 0.9. The lift he had at
             # 1.0 for 22 minutes and OFF for the last ten -- chained launchers were stacking a body six units up --
             # so the lift begins at 1.0 again and the RISE is capped instead: see LIFT_MAX)
             ("weight", int(0.9 * ONE), int(0.1 * ONE), int(0.4 * ONE), 3 * ONE),   # 1 how heavy they all are (x their own; INVW_T is cut to it)
             ("knock", int(0.9 * ONE), int(0.1 * ONE), 0, 3 * ONE),        # 2 how far a blow sends one (x the move's)
             ("lift", ONE, int(0.1 * ONE), 0, 3 * ONE),         # 3 how high a launcher throws one
             ("stun", ONE, int(0.1 * ONE), 0, 3 * ONE),         # 4 how long a blow holds one (x the move's)
             ("hstop", ONE, int(0.1 * ONE), 0, 3 * ONE),        # 5 the hitstop (x the move's)
             ("slide", int(0.88 * ONE), int(0.01 * ONE), int(0.6 * ONE), int(0.99 * ONE)),   # 6 what a sliding body keeps of its speed, a frame
             ("egrav", int(0.012 * ONE), int(0.001 * ONE), int(0.004 * ONE), int(0.03 * ONE)),   # 7 how one falls
             ) + tuple(k_ for k_ in KNOBS_L2 if k_[0] in ("lunge", "keep", "hold", "slow", "dodge", "pivot")) \
              + tuple(k_ for k_ in KNOBS_L1 if k_[0] == "jump")
assert len(KNOBS_LAB) == 15
SETTLED.update({k_[0]: k_[1] for k_ in KNOBS_LAB})
KNOBS_LAB = tuple(("dodge", ONE, ONE // 4, ONE // 4, 4 * ONE) if k_[0] == "dodge" else k_ for k_ in KNOBS_LAB)
# (P45, the reactor: nobody else is there, so the first knob is the DOUBLE'S: 1 it does what he does, 0 it stands as the lab's did)
KNOBS_REACTOR = (("mirror", 1, 1, 0, 1),) + KNOBS_LAB[1:]
SETTLED["mirror"] = 1
KNOBS = KNOBS_REACTOR if REACTOR else KNOBS_LAB
# ASCENSION K1 (games/tnd/docs/TND-KINETIC.md 5, "kinetic continuity": "changing from Run to Boxer preserves a portion of
# forward momentum ... Transitioning into Tank could convert that momentum into a deliberate planted position").
# HOW MUCH is his: two knobs on his tuner, at values that play exactly as before -- he turns them on the glass.
#   F carry  of the ground he covered the frame before, the share the boxer's step begins with (0: none, as
#            before -- the step began from nothing, and the tank's 3.96 a second fell to 0.91 on the boxer's
#            first frame, measured on his tape 20261202-155838)
#   L plant  what his body keeps of its speed a frame in the tank WHILE THE RUN'S IS STILL DYING AWAY (the tank's
#            friction, 0.82, as before; lower plants him sooner). Only then: the tank's own lunges and knockback
#            keep the tank's 0.82, which his lunge knob was tuned against.
_fric = int(round(0.82 * ONE))
# (S2: they begin where HE left them on his tape 20261202-164515 -- the carry all the way, 1.0 (ten notches), the
#  plant five notches down, 0.62 -- the tuner forgets at power-off, so he asked that they start there)
KNOBS = KNOBS_LAB + (("carry", 10 * int(0.1 * ONE), int(0.1 * ONE), 0, ONE),
                     ("plant", _fric - 5 * int(0.04 * ONE), int(0.04 * ONE), _fric - 8 * int(0.04 * ONE),
                      _fric + 3 * int(0.04 * ONE)))
SETTLED.update({k_[0]: k_[1] for k_ in KNOBS})
KN = cart.data(Table([k_[1] for k_ in KNOBS]), "knobs")
KNOTCH = cart.var("knob_n", len(KNOBS))
KSEL, KPV, KTUNE = (cart.var(k) for k in ("knob_sel", "knob_pv", "knob_on"))
WSPD, QT, KEY, PICK, KNEAR, KX, KZ, WACC, LFLASH = (cart.var(k) for k in (
    "walk_v", "qturn_left", "key_held", "pick_t", "ctx_near", "ctx_x", "ctx_z", "walk_acc",
    "light_flash"))


# P42: THE LAB's state. What he stands on (its height, which structure);
# is the arena being asked about HIM; the slider's place now and a frame
# ago, the lift's top, and their clock; the "who" knob as it last was;
# a blow's subject, move and way, and what it came to; scratch. And each
# body's own: its speed along the floor, its height and its rise, its lean.
(PGH, PSI, ARP, PLO4, PLOP, PLT5, LABT, WHOP, HK, HM, HDX, HDZ, IMPV, LS0, LS1, LS2, LNGX, JUGY) = (cart.var("lab_" + k) for k in (
    "gh", "si", "arp", "slide", "slide0", "lift", "t", "who", "hk", "hm", "hdx", "hdz", "imp", "s0", "s1", "s2", "lngx", "jugy"))
# P44: the pass's kind at the last launch (0 none, 1 the boxer's stun, 2 the run's tackle), and the special chosen under a held jab
PASSK, SELN = cart.var("lab_pass"), cart.var("lab_seln")
# P46: the waist's bend (now, where it is going, as drawn with the gun's kick), the spot's height on the target, the
# zone the last blow or round met, the upper half's pose, the gun's kick and flash, each round's slope; his hand in
# the world and whether the gun is in it; the upper half's shift for the bend; the sight's bead; and a division
WBEND, WBTO, WBD, TGTY, HITZ, UPOSE, GUNK, MUZT, HNDON, SGY, SGD = (cart.var("aim_" + k) for k in (
    "bend", "bend_to", "bend_d", "tgt_y", "zone", "upose", "kick", "flash", "hand_on", "bead_y", "bead_dy"))
BSL, HNDW, UXS, AT4 = cart.var("aim_slope", 2), cart.var("aim_hand", 3), cart.var("aim_shift", 3), cart.var("aim_t", 4)
DVR, DVD, DVQ, DVI, DVN = (cart.var("div_" + k) for k in ("r", "d", "q", "neg", "n"))
L_QDIV = p.label("qdiv")
# P48: where he will come down (and whether he is on his way there); how far the lens looks down for it
LNDX, LNDZ, LNDON, AIRP = (cart.var("land_" + k) for k in ("x", "z", "on", "look"))
RLND, RFLIP, RCEN = cart.var("run_land"), cart.var("run_flipped"), cart.var("spin_centre")   # P50
RPH, CAMP = cart.var("run_last_step"), cart.var("cam_pitch_base")   # P51: the stride's pose as he left the floor; the lens's pitch
# P52: the pull up and down; the rise he left with and the leap's scale over it; the long jump; A held in the run
GRISE, GFALL, JV0, LEAPK, LJMP, CHG, CHGN = (cart.var("jmp_" + k) for k in ("rise", "fall", "v0", "leapk", "long", "charge", "held"))
PARK_CYT, PARK_JBT = cart.var("park_coyote"), cart.var("park_buffer")
PARK_DN, PARK_LJC, PARK_SLQ, PARK_SPQ = (cart.var("park_" + k_) for k_ in ("down", "lj_charge", "slide_q", "super_q"))
PARK_RH = cart.var("park_r")               # P60: R held (in the run, P61: slowed time, and only that)
PARK_LWAX, PARK_APX = cart.var("park_wall_axis"), cart.var("park_apex")
PARK_STEPV = cart.var("park_step")         # P62: how far under a top his feet may be and still be put on it
PARK_FLP = cart.var("park_flipping")       # P62: a run's flip is in the air (not a wall kick's throw)
# P64: THE RUN'S LENS, STEADY (below): its eased height, the height he last stood at, how far it is drawn in
PARK_CAMY, PARK_CG0, PARK_DRW, PARK_CT = (cart.var("park_" + k_) for k_ in ("cam_y", "cam_ground", "cam_draw", "cam_t"))
PARK_CAMQ, PARK_YS = cart.var("park_cam_asks"), cart.var("park_cam_yaw")
# P95: THE LENS DOES NOT GO INTO HIM (below, at the draw-in): under LENS_RT of the way's 128 it goes UP instead,
# by (LENS_RT^2 - draw^2) x LENS_RK -- a unit and a half over his head when it is drawn all the way in
LENS_R, LENS_DOWN = 1.4, 71
YLKY, YLFT = cart.var("yard_look_yaw"), cart.var("yard_lens_lift")
YFK, YFKA = cart.var("yard_flip_kick"), cart.var("yard_flip_kicking")   # P96: the frames a flip's kick is live
FLIPKICK_N, FLIPKICK_REACH = 8, int(0.5 * ONE)

def lens_lift(xc_, zc_):
    """push how far UP a lens at (xc_, zc_) goes: nothing a unit and four tenths from him or more; nearer,
            R - h^2 / R -- so it is never under about a unit and a fifth from his head, and R over it at his own place"""
    ll_ = p.label("lenslift")
    for c_, me_ in ((xc_, PX), (zc_, PZ)):
        p.load(c_).load(me_).emit("sub", "dup", "mulq")
    p.emit("add", "dup").push(int(LENS_R * LENS_R * ONE)).emit("lt", f"jz {ll_}_far")
    p.push(int(ONE / LENS_R)).emit("mulq").push(int(LENS_R * ONE)).emit("swap", "sub", f"jmp {ll_}")
    p.mark(f"{ll_}_far")
    p.emit("drop").push(0)
    p.mark(ll_)
PARK_VKD = cart.var("park_upkick_done")    # P65: the straight-up kick, once an air
PARK_VOFF, PARK_HPV, PARK_PYP = (cart.var("park_" + k_) for k_ in ("draw_dy", "room_y_was", "py_was"))   # P67
PARK_RJS, PARK_DV = cart.var("park_dive_sound"), cart.var("park_diving")
PARK_TR, PARK_TACC, PARK_TOK = (cart.var("park_turn_" + k_) for k_ in ("rate", "carry", "ok"))   # P69
PARK_RCP = cart.data(Table([ONE // max(1, k_) for k_ in range(8)]), "park_rcp")                   # (1/n: the slow knob's share)

def park_flip_pad(g_, tag_):
    """THE FLIP BY THE PAD (P62): how far it carries IS the pad -- Up his full pace, nothing half of it, Down
            a seventh, whatever pace he left the ground with (the same from a stand), eased a third of the way a
            frame; Left and Right move him aside, PARK_NUDGE a frame. It does not turn him."""
    g_.load(PARK_FLP).emit(f"jz {tag_}_kp")
    g_.push(PARK_FLIP_HALF).emit(f"jmp {tag_}_hf")
    g_.mark(f"{tag_}_kp")
    g_.load(F["spd"])
    g_.mark(f"{tag_}_hf")
    g_.emit("load 1").push(spec.PAD_UP).emit("and", f"jz {tag_}_nu")
    g_.emit("drop").push(PARK_TOP)
    g_.mark(f"{tag_}_nu")
    g_.emit("load 1").push(spec.PAD_DOWN).emit("and", f"jz {tag_}_nd")
    g_.emit("drop").push(PARK_FLIP_LOW)
    g_.mark(f"{tag_}_nd")
    g_.load(F["spd"]).emit("sub").push(int(0.34 * ONE)).emit("mulq").load(F["spd"]).emit("add").store(F["spd"])
    for bit_, plus_, sg_ in ((spec.PAD_LEFT, 256, 1), (spec.PAD_RIGHT, 256, -1)):
        nb_ = g_.label("pknb")
        g_.emit("load 1").push(bit_).emit("and", f"jz {nb_}")
        sin_of(g_, plus_)                                  # forward is (-sin, cos)
        g_.push(PARK_NUDGE).emit("mulq")
        g_.load(PX).emit(*(("swap", "sub") if sg_ > 0 else ("add",))).store(PX)
        sin_of(g_, plus_ + 256)
        g_.push(PARK_NUDGE).emit("mulq")
        g_.load(PZ).emit("add" if sg_ > 0 else "swap", *(() if sg_ > 0 else ("sub",))).store(PZ)
        g_.mark(nb_)

def park_ljv(g_):
    """( -- v0 ) the long jump's launch for the charge so far"""
    knob(g_, "jump").push(LONG_K).emit("mulq")
    g_.load(PARK_LJC).push(int((PARK_LJ_HI - PARK_LJ_LO) * ONE / PARK_LJ_MAX)).emit("mul")
    g_.push32(int(PARK_LJ_LO * ONE)).emit("add", "mulq")
# P53: the long jump armed from a stand; the stance a frame ago; the arc's walk through the room (where, how high,
# how fast it falls, the frames, the step at each pace, which way is blocked); where it lands and how high; the wall
LJARM, PSTY = cart.var("jmp_from_stand"), cart.var("sty_was")
(PRX, PRZ, PRY, PRYN, PRVY, PRN, PRF1, PRBX, PRBZ, PRKIND, PNX, PNZ, PTX, PTZ, PTY, PSZ) = (cart.var("arc_" + k) for k in (
    "x", "z", "y", "yn", "vy", "n", "f1", "bx", "bz", "kind", "nx", "nz", "tx", "tz", "ty", "slider_z"))
PRD = cart.var("arc_d", 4)                                # the step: x and z at his pace, x and z at the run's
LNDY, LWON, LWX, LWY, LWZ = (cart.var("land_" + k) for k in ("y", "wall", "wx", "wy", "wz"))
L_PROK = p.label("arcok")
PGR, PGF = cart.var("arc_rise"), cart.var("arc_fall")   # P55: the arc's own pull (a long jump's while it is held)
OUTD, OUTM, OUTI = cart.var("out_d", 4), cart.var("out_min"), cart.var("out_face")   # P55: how far to each face; the nearest
assert all(e_["k"] == i_ for i_, e_ in enumerate(ENEMY))
EVX, EVZ, EY, EVY, ETL = (cart.var("lab_" + k, len(ENEMY)) for k in ("evx", "evz", "ey", "evy", "tilt"))
# ---- P71: THE YARD'S FIGHT ------------------------------------------------------------------------------------
# The player, 2026-11-24: "i want a challenge, remember the enemies depending on which tier they are should be
# the difficulty, still meaty and modest health, the highest tier can essentially use my full kit. lower less
# of the kit". Each body, up and free: AWAKE (he came within seven and a half units, or struck it) it walks to its place at
# his side; in reach, its turn and two at most at once, it TELLS (it blinks, still closing) and throws a STRING
# -- its size's own, of its size's moves, each blow the move's own frames -- which lands if he is in the
# move's reach before it, on the ground, and not in a dodge's, a flip's or a roll's frames: the move's worth
# off his 140 by its size, and he reels. Struck, it loses its string. The sizes that have a dodge slip his
# swing as it starts, some of the time. The DOUBLE has the whole of it: every blow, and the dodge.
#   the horde    slow to it, a long tell: the haymaker
#   the common   jab, cross, the haymaker: strings of two and three
#   the elite    and the hooks and the uppercut; it dodges four swings in ten
#   the double   his kit; it dodges two in three; quick to tell, quick again
Y_FREE, Y_TELL, Y_BLOW, Y_DODGE = range(4)
YMOVE = {n_: i_ for i_, n_ in enumerate(PMN)}
Y_DODGE_MV = 9
YARD_TIERS = {  # pace a frame; the tell's frames; the wait after a string; dodges of 256; its blows' weight; strings
    "horde": (0.045, 40, 90, 0, 0.8, [["special"]] * 4),
    "common": (0.058, 26, 60, 0, 1.0, [["jab", "cross"], ["jab", "jab", "cross"], ["special"], ["cross"]]),
    "elite": (0.068, 18, 40, 100, 1.15, [["jab", "cross", "lead_hook"], ["jab", "jab", "rear_hook"], ["lead_uppercut", "cross"],
                                         ["lead_hook", "special"]]),
    "double": (0.076, 12, 26, 170, 1.25, [["jab", "cross", "lead_hook", "special"], ["jab", "jab", "cross", "rear_uppercut"],
                                         ["lead_hook", "rear_hook", "lead_uppercut"], ["cross", "lead_uppercut", "special"]])}
# (P72, the player, the fight on glass: "remove gun, from them" -- the double's fourth string was the gun's,
# drawn from four units to twelve; nobody shoots him now)
Y_AGGRO2, Y_LEASH2 = int(7.5 ** 2 * ONE), int(24.0 ** 2 * ONE)     # (7.5: from where he begins, nobody is awake)
Y_REACH2 = int(1.7 ** 2 * ONE)
Y_SIDE, Y_DODGE_F, Y_DODGE_V = 1.35, 12, int(0.11 * ONE)
Y_LENS2 = int(1.6 ** 2 * ONE)                      # P73: nearer the lens than this a body is not drawn -- and does not begin
# a move's reach (squared) and its worth off his 140: jab, cross, the hooks, the haymaker, the uppercuts, the round
_yr = {"jab": 1.6, "cross": 1.7, "lead_hook": 1.5, "rear_hook": 1.5, "special": 2.0, "lead_uppercut": 1.4, "rear_uppercut": 1.4,
       "gun": 13.0, "gun_charged": 13.0}
_yd = {"jab": 5, "cross": 8, "lead_hook": 12, "rear_hook": 12, "special": 26, "lead_uppercut": 14, "rear_uppercut": 14, "gun": 10,
       "gun_charged": 10}
YR2 = cart.data(Table([int(_yr[m_] ** 2 * ONE) for m_ in PMN]), "yard_reach2")
YDM = cart.data(Table([_yd[m_] for m_ in PMN]), "yard_worth")
Y_TIERS = list(YARD_TIERS)                     # (their order: the rows of what follows)
_scr = []
for t_ in Y_TIERS:                             # a string a word: its moves a nibble each, the low first; then 15s
    for st_ in YARD_TIERS[t_][5]:
        assert len(st_) <= 6
        _scr.append(sum(YMOVE[m_] << 4 * i_ for i_, m_ in enumerate(st_)) | (0xFFFFFFF >> 4 * len(st_) << 4 * len(st_)))
YSCR = cart.data(Table(_scr), "yard_strings")

def _ytier(e_):
    return next(n_ for n_, T_ in TIER.items() if T_ is e_["T"])

def _yclip(t_, m_):
    """where a move's clip begins in a size's bank (the double's is his own)"""
    m_ = "dodge_back" if m_ == "dodge" else m_
    return TIER[t_]["cb"].get(m_, 0)
_ycl = list(PMN) + ["dodge"] + list(REACTS) + list(FALLS)        # (a size's row: where each clip begins in its bank)
YCBW, Y_HI, Y_DN, Y_UP = len(_ycl), _ycl.index("hurt_hi"), _ycl.index("down"), _ycl.index("getup")
YCB = cart.data(Table([_yclip(t_, m_) for t_ in Y_TIERS for m_ in _ycl]), "yard_clip")
# P97: HOW IT WENT DOWN (0 thrown, as every fall was; 1 dropped; 2 folded; 3 cut down) and the frame of
# its fall that was the first; the columns of a size's row for each fall, for what it rises by (the two
# that end on its face rise off it), and for how it is struck (0 high, 1 low, 2 and 3 a hook's turn)
YFALL, YF0 = cart.var("yard_fall", len(ENEMY)), cart.var("yard_fall_from", len(ENEMY))
YFALLC = cart.data(Table([_ycl.index(c_) for c_ in ("down", "fall_drop", "fall_fold", "fall_cut")]), "yard_fall_clip")
YRISEC = cart.data(Table([_ycl.index(c_) for c_ in ("getup", "getup", "getup_prone", "getup_prone")]), "yard_rise_clip")
# (his lead hand is his left: its hook goes from his left to his right, and takes a head that faces him to
# ITS left -- hurt_hook_l; the rear hand's, the other way)
# (P98: 4 to 7, a round's: high or low, one side then the other)
YHURTC = cart.data(Table([_ycl.index(c_) for c_ in ("hurt_hi", "hurt_lo", "hurt_hook_l", "hurt_hook",
                                                    "shot_hi", "shot_hi_l", "shot_lo", "shot_lo_l")]), "yard_hurt_clip")
# P98: STRUCK WHERE IT LIES, it bucks -- six poses, by how it lies (on its back; on its face)
YJOLT = cart.var("yard_jolt", len(ENEMY))
YJOLTC = cart.data(Table([_ycl.index(c_) for c_ in ("jolt_back", "jolt_back", "jolt_prone", "jolt_prone")]), "yard_jolt_clip")
assert len(TIER["horde"]["cb"]) and all(len(np.load(ROOT / "build" / "tiers" / "falls_190.npz")["V_" + c_]) == 6 for c_ in ("jolt_back", "jolt_prone"))
YSHP = cart.var("yard_shot_side")
# P98: HIS HEEL (below): a jab or a cross thrown over a body that lies before him is the stomp
YGND, YGNQ, YSX, YSZ = cart.var("yard_stomp"), cart.var("yard_stomp_ask"), cart.var("yard_stomp_x"), cart.var("yard_stomp_z")
STOMP_AT, STOMP_R, STOMP_WORTH = int(0.55 * ONE), int(0.9 * ONE), 2
YSR = cart.var("yard_floor_worth")
L_FLOOR, L_YLIFE = p.label("yardfloor"), p.label("yardlife")
# P99 (the player: "it would be good to have a death animation and spawn the enemy at its origin, that way
# we can tell the difference of when they are down or out"). OUT is not DOWN (below, at L_YLIFE): a body
# with nothing left goes DARK where it falls, has one last spasm, lies OUT_FOR frames and is then AT ITS
# MARK again, whole; a body only off its feet keeps its colour and gets up where it lies, as it did.
YOUT = cart.var("yard_out", len(ENEMY))
# P109 (the player: "When enemies are telegraphing their attacks, there they should use the color yellow and
# blink the more quickly as they get close to hitting"; "The player should have some involnerability frames
# during the dodges and jumps"): YTEL a body's tell, lit this frame (its mind writes it; nonzero is lit);
# IFR his frames still untouchable, and the evade's frames and his height a frame ago (to see one begin)
YTEL = cart.var("yard_tell", len(ENEMY))
YSPX, YSPZ = cart.var("palace_at_x"), cart.var("palace_at_z")     # P110: where a body is stood up
YRQ = cart.var("palace_new")                                       # P114: new pieces still to stand
# P115: THE COUNTER'S SILVER STING -- a body's frames still stung, and the burst's own silver
YSTT = cart.var("yard_stung", len(ENEMY))
SILVER_M = int(cart.data(tetra_mesh(0.30, (236, 240, 250)), "silver_m"))
STING_F, STING_WORTH = 24, 40
YGL = cart.var("yard_glide")                                       # P116: this step is the Tyrant's glide
# P116 (the player: "some more zombie is than others, tyrant is the head, and theres underlings and under the
# pawns"): THE RANKS IN THEIR SKIN -- the pawns pallid, ash and green; the underlings a little of it; the
# Tyrant his shadow
PAWN_TINT = spec.OBJ_OTINT | 21 << 27 | 24 << 22 | 17 << 17
UNDER_TINT = spec.OBJ_OTINT | 27 << 27 | 27 << 22 | 23 << 17
# P109: a body TELLING is cast yellow while its tell is lit (blue cut away: OTINT darkens, so a cast, as the flash)
TELL_TINT = spec.OBJ_CULL | spec.OBJ_OTINT | (31 << 27) | (29 << 22) | (3 << 17)
# P115 (the player: "yellow must be brighter like neon"): a body telling is OUTLINED too -- the outline is a colour of
# its own (EDGE_RGB), not a darkening, and it is neon yellow while a tell is lit; a body COUNTERED is silver, outlined
TELL_WORD = TELL_TINT | spec.OBJ_CART | spec.OBJ_EDGE
STING_WORD = spec.OBJ_CULL | spec.OBJ_OTINT | (27 << 27) | (28 << 22) | (31 << 17) | spec.OBJ_CART | spec.OBJ_EDGE
NEON_RGB, SILVER_RGB = 0xF4FF1C, 0xE8F0FF
# P112: THE RHYTHM -- the fight's clock (frames the world moved), when the last jab or round landed, the
# gap before it, how many have landed in tempo, of which kind (1 a jab, 2 a round); this one's kind and
# gap; the factor a way is paid by
RHC, RHT, RHG, RHN, RHK, RHX, RHD, YRF = (cart.var("yard_rhythm_" + k_) for k_ in (
    "clock", "at", "gap", "n", "kind", "this", "this_gap", "factor"))
IFR, IFE, IFY = cart.var("p_iframes"), cart.var("p_iframe_evf"), cart.var("p_iframe_py")
I_FR = 14
# P100: THE FLOORS. Which floor; the white light's frames; who comes on a floor, in the order they are
# added (the four of the horde, the common, the elite, his double); and every array a body has, to be
# cleared when it is stood up
YFLR, YFL = cart.var("palace_floor"), cart.var("palace_light")
if JUDGE_ON:
    YJC = cart.var("palace_judge_n")                 # (F1: floors since the last judgment)
_pal = [e_["k"] for n_ in ("horde", "common", "elite", "double") for e_ in ENEMY if _ytier(e_) == n_]
YORD = cart.data(Table(_pal), "palace_order")
L_YSPAWN = p.label("palacespawn")
PAL_LIGHT = 100             # (P107: white 16 frames, fading 32, then FLOOR n alone 52)
# P101: THE FLOORS GET HARDER past the sixth (the player: "a combo of both" -- tougher and faster): each
# floor on, every size's row a sixteenth quicker and heavier-handed, its tell two frames shorter, its
# wait after a string six, its dodges more -- to a ceiling -- and every body a quarter of its whole
# tougher. A run begins from the rows as they were (YTP0). His best floor this session; the best rank
# of this run.
YBEST, YBRK = cart.var("palace_best"), cart.var("palace_best_rank")
STR_FLR = cart.data(Table([5] + [FONT_CH.index(c_) for c_ in "FLOOR"]), "str_floor")
STR_NUM = cart.data(Table([2, 0, 0]), "str_palace_num")
S_RGBD = cart.data(Table([0xB0A898, 0xB0A898, 0x30D060, 0x30D060, 0xF0D030, 0xE03030, 0xE03030]), "s_rgb_death")
YHPF = cart.data(Table([e_["T"]["hp"] for e_ in ENEMY]), "yard_whole")
OUT_TINT = spec.OBJ_OTINT | 9 << 27 | 6 << 22 | 6 << 17       # (OUT_FOR is DOWN_FOR less the 24 frames of a rising: below)
# P98: A BODY THROWN INTO ANOTHER (below): frames a body is not bowled again
YBMP = cart.var("yard_bowled", len(ENEMY))
YBJ, YBR = cart.var("yard_bowl_j"), cart.var("yard_bowl_rec")
BUMP_V, BUMP_R = int(0.02 * ONE), int(0.6 * ONE)        # (0.02 a frame: a sixth of a unit still to go; never a jab's)
L_BUMP = p.label("yardbowl")
# (a move that THROWS a body, whatever it met: the hooks, the haymaker, the uppercuts, the charged round)
YHEAVY = cart.data(Table([0 if m_ in ("jab", "cross", "gun") else 1 for m_ in PMN]), "yard_heavy")
L_YHV, L_SLAM = p.label("yardheavy"), p.label("yardslam")
YREC = cart.data(Table([int(e_["pos"]) for e_ in ENEMY]), "yard_record")     # (where each body's record is)
SLAM_V, SLAM_STUN = int(0.03 * ONE), 22       # (0.03 a frame: a quarter of a unit still to go)

L_YFK, L_YRKF = p.label("yardfallkind"), p.label("yardstruckkind")

def fall_kind(e_, heavy_ops):
    """a blow has landed on e_ (HITZ where): how it will go down if this, or what follows from it, puts
                it down -- thrown by a heavy blow; else dropped, folded, cut down by where it was met. A body
                already down lies as it fell, and bucks. (YK and YAB are left its.)"""
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB)
    heavy_ops()
    p.emit(f"call {L_YFK}")
# P73: WHAT A BLOW OF THEIRS DOES TO HIM, by the move: 1 struck high, 2 struck low, 3 taken off his feet
YPR = cart.data(Table([{"jab": 1, "cross": 1, "rear_hook": 1, "special": 3}.get(m_, 2) for m_ in PMN]), "yard_does")
YRK, YR0 = cart.var("yard_struck", len(ENEMY)), cart.var("yard_held", len(ENEMY))      # a body struck: high 0 / low 1; held how long
YSEEN, YCF = cart.var("yard_seen", len(ENEMY)), cart.var("yard_faces")                   # drawn this frame; the frame's cart faces so far
YPK, YPT, YCBP = cart.var("yard_his"), cart.var("yard_his_t"), cart.var("yard_row")
# P84: IN THE RUN'S AIR (his 47 minutes of P83: X pressed in the air or a flip 246 times and Y 92, and 251 of
# them began nothing; a round fired from the air took something off a body 12% of the time, from the ground 78%)
YLN, YDV, YBX, YAD, YADH = (cart.var("yard_" + k_) for k_ in ("lance", "air_dive", "burst", "aim_down", "aim_down_way"))
# P125: Down's frames held (the gun down's floor comes in), the reach a body down is met at; aiming in the
# run's air; his highest in this flight and the last flight's; the slide's dragging
YDH, YCQ, YAIR, YAPK, YLH, YDK, YDGM, YDD = (cart.var("yard_" + k_) for k_ in (
    "down_held", "cq_reach", "air_aim", "apex", "landed_from", "drag_k", "drag_m", "drag_d"))
GD_FAR, GD_NEAR, GD_N = int(6.0 * ONE), int(0.8 * ONE), 48
YDR = cart.var("yard_down_reach")       # (R1: how far down the floor the gun's line ends, this frame)
YEX = cart.var("yard_execution")        # (R2: ...and it is on a body that lies)
EXX, EXZ, EXW = cart.var("exec_x"), cart.var("exec_z"), cart.var("exec_lens")   # (R2: where it lies; the lens's share)
EXK = cart.var("exec_k")                # (X1: which body it is, for its outline)
GD_TAN2 = int(1.42 * ONE)               # (R1: tan^2 of 50 degrees -- the cone a body down is looked for in)
GD_STEP = (GD_FAR - GD_NEAR) // GD_N
DRAG_MIN, DRAG_D0, DRAG_DD, DRAG_PULL = int(0.08 * ONE), int(0.9 * ONE), int(0.3 * ONE), int(0.5 * ONE)
YSLW, DGO, DGN = cart.var("drag_walled"), cart.var("drag_old", 2), cart.var("drag_new", 2)   # (W1)
# K4: THE WALL GRIND (the player, of his floor-56 film -- one slide along the north wall, the body it carried
# slammed into the wall 26 times in four seconds: "a special zone near the invisible walls that seem
# genuiunely engaging to play in the narrower space"; asked, "Make it a real move"). IT WAS A NAME: the
# slow-time's own cell was ALSO called YSLW, written later, so W1's once-a-slide guard was cleared every
# frame by the slow-time code -- which in turn put his aim's spot back to the body's middle at every slam,
# and in slowed time held body 0 from the wall. The names are their own now (YSLO the slow time's), and the
# grind is ON PURPOSE: a body the wall stops while the slide drives it is slammed each frame the world runs
# -- the slam's own stop (seven frames) the rhythm -- and it is dragged on along the wall. TND_GRIND=0: once
# a slide, as W1 meant.
GRIND = os.environ.get("TND_GRIND") != "0"
WALL_SLIDE_V = int(0.10 * ONE)          # (W1: a slide this fast or more drives what it carries INTO a wall)
SLIDE_FALL = int(0.06 * ONE)            # P125: the slide's pace, more, a unit of the drop it came down from
AIR_AIM_F = 6                           # P125: the gun's frame he holds aiming in the air (locked out)
YSDN = cart.var("yard_slide_down")
YRYK, YRYR = cart.var("yard_ray_k"), cart.var("yard_ray_rec")      # P126: the round's loop over the bodies
# P126: THE STANCES' OWN METERS (tank -- targeting is the tank's --, run, boxer), what each reaches, how many
# are at SSS, the floor's critical stance (1..3)
MPT, MRK = cart.var("yard_stance_pts", 3), cart.var("yard_stance_rank", 3)
NSSS, CRITM, MRI, MRJ = cart.var("yard_sss"), cart.var("yard_crit"), cart.var("yard_mr_i"), cart.var("yard_mr_j")
M_CAP = int(1.5 * 720 * 16)             # a stance's meter fills to half again past SSS
M_BLEED = 2                             # ...and cools 2/16 of a point a frame, used or not (tuned on his P124
                                        # session: tank and run each at SSS a quarter of the fighting)
DMGX_T = cart.data(Table([4, 6, 8, 12]), "yard_sss_dmg")      # x/4: none, one, two, all three at SSS
L_DMGX = p.label("dmgx")
# ASCENSION V1/V2 (the player: "how about some hyperviolence?" -- he chose "Kills that rupture" and "Severity
# on every hit"): THE SEVERITY of a blow, 0 touch .. 5 catastrophe, from what it takes off (after his SSS
# stances), the rank he holds (D-C a step down, S-SS a step up, SSS two), the floor's critical stance and an
# execution; it ADDS to the world's stop and raises the lens's shake (never less than the move's own), and
# from 2 the burst is gore. A body a blow of 3 or more finishes RUPTURES: gone at once, and its pieces --
# 3, 5, 7 -- thrown on from him, bouncing, and lying dark where they come to rest till the floor's light.
YSEV = cart.var("yard_severity")
YSND = cart.var("yard_sev_sound")                # (B2: bit 0 the weight owed to the ear, bit 1 the tearing)
SEV_STOP = cart.data(Table([0, 0, 0, 1, 2, 3]), "sev_stop")         # (T1: was 0 0 1 2 3 5)
SEV_SHK = cart.data(Table([0, 0, 6, 10, 14, 20]), "sev_shake")
FR_N, FR_W = 8, 8                           # (the pieces: x y z vx vy vz spin live -- live 1 flying, 2 lying)
FRP_ = cart.var("chunks", FR_N * FR_W)
FRH, FRI, FRQ, FDX, FDZ = (cart.var("chunk_" + k_) for k_ in ("head", "i", "rec", "dx", "dz"))
FRS = cart.var("chunk_spread_at")               # (R1: not LS2 -- the wall's slam, the caller, holds its damage there)
_sp = [(0.00, 0.13, 0.00), (0.07, 0.10, 0.03), (-0.06, 0.15, 0.04), (0.04, 0.07, -0.06),
       (-0.08, 0.11, -0.02), (0.02, 0.17, 0.07), (-0.03, 0.09, -0.08), (0.08, 0.14, -0.04)]
FR_SP = cart.data(Table([int(c_ * ONE) for t_ in _sp for c_ in t_]), "chunk_spread")
L_RUPT = p.label("rupture")
# ASCENSION B1 (games/tnd/docs/TND-ASCENSION.md 3.5: "the arena should accumulate evidence of the fight"): THE FLOOR
# KEEPS THE BLOOD. A blow of 2 or more leaves a stain under the body it struck, a rupture three; ST_N of
# them, the oldest written over, lying till the floor's light as the pieces do. A stain is where (x, z);
# which way it lies is its place in the ring.
ST_N = 32
# (S3: above the mirror when the record's bank needs the pool's words -- the floor's start washes them, so
#  what the boot's image does not put back is put back anyway)
STN_ = _above("stains", [0] * (ST_N * 2)) if (FILM and HQ_NP == 3) else cart.var("stains", ST_N * 2)
STH, STB, STI, STQ = (cart.var("stain_" + k_) for k_ in ("head", "body", "i", "rec"))
_sr = (0.34, 0.20, 0.38, 0.16, 0.30, 0.22)
_sv = [(0.0, 0.025, 0.0)] + [(_sr[k_] * np.cos(k_ * np.pi / 3), 0.025, _sr[k_] * np.sin(k_ * np.pi / 3)) for k_ in range(6)]
STAIN_M = int(cart.data(Mesh([int(round(c_ * ONE)) for v_ in _sv for c_ in v_],
                             [(0, 1 + (k_ + 1) % 6, 1 + k_, rgb((46, 2, 6) if k_ % 2 else (36, 2, 5))) for k_ in range(6)]),
                        "palace_stain"))
L_STAIN = p.label("stain")
PIP_X = (279, 291, 303)
PIPX_T = cart.data(Table(list(PIP_X)), "yard_pip_x")
PIP_RGB = cart.data(Table([0x585050, 0x786860, 0x20B040, 0x40D060, 0xE6C010, 0xE04020, 0xFFFFFF] if not HUDPL else
                           [(r_ << 16) | (g_ << 8) | b_ for r_, g_, b_ in _hp.RANK_INK]), "yard_pip_rgb")   # (P128: the rank's own inks)             # P124: 2 while the slide strikes (a body down's state), else -1
YHS, HSPRING_N = cart.var("yard_spring_t"), 14
LANCE_V, DIVE_DN, SPRING_V = int(0.32 * ONE), int(0.20 * ONE), int(0.215 * ONE)
BURST_SPRING, BURST_SLAM, BURST_N = int((1.5 - 0.75) * ONE), int((2.2 - 0.75) * ONE), 6
JOIN_LEAN = int(os.environ.get("TND_JLEAN", "85"))            # of 256: how much of the legs' lean his chest takes
JOIN_SINK = int(float(os.environ.get("TND_JSINK", "0.05")) * ONE)
JOIN_FWD = int(float(os.environ.get("TND_JFWD", "0.03")) * ONE)
# P93: THE STANDING GUN, AIMED. YAJ: which of the six leans his whole body is baked at this frame (-3..3, 0 none);
# YAI: that lean in the bend's own measure; its sine and cosine; and where the lean hinges (the pelvis)
YAJ, YAI, YAS, YAC = (cart.var("yard_aimed" + k_) for k_ in ("", "_lean", "_sin", "_cos"))
GA_LEANS = [float(x_) for x_ in d["LEANS"]]
assert GA_LEANS == [-45.0, -30.0, -15.0, 15.0, 30.0, 45.0]
YAT = cart.data(Table([int(round(f_(np.radians(15.0 * i_)) * ONE)) for i_ in range(-3, 4) for f_ in (np.sin, np.cos)]), "yard_lean_of")
PV_AH, PV_UP = int(round(float(d["PELVIS"][0]) * ONE)), int(round(float(d["PELVIS"][2]) * ONE))
YGB, YGS, YGK, YGA = (cart.var("yard_one_body" + k_) for k_ in ("", "_draw", "_kick", "_away"))     # P91, P92
GB_ST = cart.data(Table(GB_STATE), "yard_draw_of")
assert not DEDUPE
YJ0, YJ1, YJU, YJF, YJP = (cart.var("yard_join" + k_) for k_ in ("0", "1", "_up", "_ahead", "_turn"))   # P85: the two waists; the chest's move
# P94: THE RANK, IN THE YARD (below, where it is paid)
YWAY, YSV, YLST, YLSL, YPV, YPS = (cart.var("yard_" + k_) for k_ in ("way", "way_worth", "way_stance", "lance_slide", "pay", "pay_stance"))
YSVT = cart.data(Table([22, 18, 34, 46, 40]), "yard_worth_of")     # the dive, the slide, the handspring, the slam, the lance
L_YPAY, L_YWF, L_YWR = p.label("yardpay"), p.label("yardwayfist"), p.label("yardwayround")
YCH, YPB = cart.var("yard_way_charged"), cart.var("yard_pay_blow")
# (on the glass, in the yard: the letter large at the top right, the meter toward the next under it, the combo
# under that -- one place to look, off his body; and in the opus's colours, which read on these walls: black,
# black, the green lion twice, yellow, red, red)
S_MULTY = cart.data(Table([20, 12, 4]), "s_mult_yard")
S_RGBY = cart.data(Table([0x202020, 0x202020, 0x20B040, 0x20B040, 0xE6C010, 0xC42020, 0xC42020]), "s_rgb_yard")
YCON = cart.var("yard_struck_by")                  # P83: the bodies this blow has struck, a bit each
YSLO = cart.var("yard_slow_was")                   # P82: time was slowed last frame
YFAR = cart.var("yard_far", len(ENEMY))            # P78: drawn as its far body (set where it is listed)
# (from HIM: past the first it goes far; inside the second, near again. Those at his sides, fighting him, are
# at 1.35 and whole; those that wait their turn in the arc, at 3, are far bodies -- and so more of them fit)
Y_FAR_OUT, Y_FAR_IN = 2.9, 2.6
L_YPOSE = p.label("yardpose")
Y_HS, Y_DOWN_HS, Y_STOP_MOST = 16, 60, 14          # he reels sixteen frames; down and up, sixty; the hitstop's most
# a size's row: its pace, its tell, its wait, its dodges of 256, its blows' weight, its strings, its faces
YTP_WORDS = [w_ for i_, t_ in enumerate(Y_TIERS) for w_ in (
    int(YARD_TIERS[t_][0] * ONE), YARD_TIERS[t_][1], YARD_TIERS[t_][2], YARD_TIERS[t_][3], int(YARD_TIERS[t_][4] * ONE),
    int(YSCR) + 4 * i_, TIER[t_]["nf"])]
YTP = cart.data(Table(YTP_WORDS), "yard_sizes")
YTP0 = cart.data(Table(YTP_WORDS), "palace_sizes0")       # (P101: the rows as they were, for each new run)
YTPW = 7
YMK = cart.data(Table([w_ for m_ in LAB_MARK for w_ in m_]), "yard_marks")
# (P73, his tape of P72: the double's place was DEAD AHEAD -- behind his own back from the lens, in his own skin.
# Nobody's place is on that line. P74: a body's bearing in the ARC it waits in, three units before him -- the
# double and the elite a fortieth of a turn either side of his line, then the common, then the horde, out to a
# sixth -- and its bearing out WIDE, behind the shot, when the frame's store has no room for it)
Y_ARC, Y_WIDE = 3.0, 4.5
YOF = cart.data(Table([v_ & 1023 for v_ in (-26, 77, -77, 128, -128, 179, 26) + (340, -340, 400, -400, 460, -460, 512)]), "yard_fan")
YACT, YTM, YSP, YCD, YAWK, YHIT = (cart.var("yard_" + k_, len(ENEMY)) for k_ in ("act", "t", "sp", "cd", "awake", "landed"))
YFIGHT, YSC, YSD, YRAD, YD2, YMV, YBR, YK, YAB, YTB, YST, YTT = (cart.var("yard_" + k_) for k_ in (
    "fight", "sides", "sides_was", "reach", "d2", "mv", "brg", "k", "body", "size", "state", "now"))
YENG = cart.var("yard_side", len(ENEMY))           # P74: engaged: which side it has (1, 2), or none
YFB, YSPD, YSPN = cart.var("yard_face_t"), cart.var("yard_spot_tap"), cart.var("yard_spot_n")
YHOT, YHC = cart.var("yard_hot"), cart.var("yard_hot_n")       # P75: anybody awake (last frame; this)
YZP, YDZ, YHB = (cart.var("yard_" + k_, len(ENEMY)) for k_ in ("zone_new", "dazed", "hobbled"))   # P76
YSTP, YMT, YMKD = (cart.var("yard_" + k_) for k_ in ("style_was", "mode_t", "mode_kind"))            # P76
YP = cart.var("yard_step", 4)
L_YAI = p.label("yardai")
L_HITR = p.label("hitr")


def _cut_at():
    """(P112) where each program the frame is being emitted into stands now -- to take back what follows"""
    return [len(g_._out) for g_ in getattr(p, "progs", None) or (p,)]


def _cut_off(at_):
    for g_, n_ in zip(getattr(p, "progs", None) or (p,), at_):
        del g_._out[n_:]


def item_exists(g):
    """( -- flag ) is there an item (the key, or its gate) for the jab, the
    lock, the shot: in the world, whenever a key or a door is left; under
    it, until the last district"""
    return g.push(0)                        # that was in the plaza" -- in the palace there is no item)
    return g.load(LVL).push(len(GATES)).emit("lt")


def manhattan(g, x_, z_, tag):
    """( -- |x - his| + |z - his| ): how far, by the streets' own axes --
    no squares, so the whole town is in range of the word"""
    for c_, cell_, k_ in ((x_, PX, "x"), (z_, PZ, "z")):
        g.push32(c_).load(cell_).emit("sub", "dup").push(0).emit("lt", f"jz {tag}{k_}")
        g.push(0).emit("swap", "sub")
        g.mark(f"{tag}{k_}")
    return g.emit("add")


# P25: THE WALL JUMP's memory -- which way a wall stopped him in the air,
# for how many frames more it still counts, and how many he has had
WALLT, WALLA, WSX, WSZ, WTX, WTZ, WJN = (cart.var(k) for k in (
    "wall_t", "wall_axes", "wall_sx", "wall_sz", "wall_tx", "wall_tz", "wall_n"))
SLT, SLV, SLF = cart.var("slide_t"), cart.var("slide_v"), cart.var("slide_f")
# P31: where a blow goes (his BODY turns there; his steering does not),
# whether he stands turned from his steering, and a place to keep it
PIVT, TURNED, YKEEP = cart.var("punch_to"), cart.var("turned"), cart.var("yaw_keep")
# ...the boxer's strafe jump (0, or 1..4 the way), the lens's wander (its
# place, and its share of the way a frame), and the slowed lens's focus
SJD = cart.var("sjump_dir")
BCX, BCZ, WR = cart.var("lens_x"), cart.var("lens_z"), cart.var("lens_share")
HX, HZ, FOCB = cart.var("focus_x"), cart.var("focus_z"), cart.var("focus_on")
# P33: time slowed (1) this frame; A's own hold (frames down) and its
# press, kept till a running frame reads it; a dodge to be stopped
SLOWON, AHOLD, APEND, EVW = (cart.var(k) for k in ("slow_on", "a_hold", "a_press", "dodge_end"))
# ...and the pad as the FIGHT last saw it (a running frame's): what a
# press is "fresh" against, in the fight's own time
PVF = cart.var("prevpad_f")
PVE = PVF if L2 else PV     # (the fight's edges: the run's click, the slide's Down)
# P34: THE GUN. How far it is drawn (frames B has been down, to its
# shot's first frame), the rounds gone from it and its reload's
# clock; the key, struck; the line a shot takes (RAY: its way, how
# far, what it meets and where); and the bullets in the air (where
# each will land, its way, how far it has left to go).
DRAW, SHOTS, RLD, KHIT, BNX = (cart.var(k) for k in (
    "gun_draw", "gun_shots", "gun_reload", "key_hit", "bul_next"))
RAY = {k: cart.var("ray_" + k) for k in ("dx", "dz", "len", "hit", "x", "z", "step", "ox", "oz")}
AIMT = cart.var("aim_linger")
# P35: he is AIMING (B held past the hold knob: his steering came
# round to his body, and the pad moves him), and how long the pad
# has turned him at it (the turn starts fine)
AIMED, ATURN = cart.var("aimed"), cart.var("aim_turn")
BUL = [{k: cart.var(f"bul{i}_{k}") for k in ("ex", "ez", "dx", "dz", "rem", "y", "yaw", "hit")}
       for i in range(2)]
assert int(BUL[1]["ex"]) == int(BUL[0]["ex"]) + 8 and int(BUL[0]["hit"]) == int(BUL[0]["ex"]) + 7
# P35: THE RIGHT SHOULDER. R down this frame (the pad's own word:
# the fight below never sees R), and locked on the item
RHELD, LOCK = cart.var("r_held"), cart.var("locked")
LOCK_RANGE, LOCK_TURN = 20.0, 48
# P36: the item's bearing, kept; frames the gun arm stays out after a
# shot in the run; the superman punch -- its pace through the air,
# and how near the item it stops
LBRG, RSHOT = cart.var("lock_brg"), cart.var("run_shot")
# ...and the circle he runs: the pad it began with, its radius squared
RPAD, RAD2 = cart.var("circle_pad"), cart.var("circle_r2")
CIRCLE_IN = 6                # units of heading turned in, when he is outside it
SUPER_V, SUPER_STOP, RUN_ARM = int(0.25 * ONE), int(1.2 * ONE), 14
# P37: THE TARGETS -- the enemies, then the item. Which is chosen (-1:
# none), the spot on it (0 high, 1 mid, 2 low), where it is, whether
# there is one; R as it was a frame ago; R held ALONE (he is planted);
# and, a target each: where, in reach?, how far (squared), its bearing.
NE = len(ENEMY)
TSEL, SPOT, TGTX, TGTZ, TOK, RPREV, PLANT = (cart.var(k) for k in (
    "t_sel", "t_spot", "t_x", "t_z", "t_ok", "r_prev", "planted"))
TPX, TPZ, TV, TD, TB = (cart.var(k, NE + 1) for k in ("t_px", "t_pz", "t_in", "t_d2", "t_brg"))
# (P46, the lab: the spot is a height ON a body -- its head, its chest, its knee -- above its own feet)
SPOTY = cart.data(Table([int(v_ * ONE) for v_ in ((1.30, 0.95, 0.40) if LAB else (1.60, 1.10, 0.50))]), "spot_y")
FDMG = cart.data(Table([1, 1, 2, 2, 4, 2, 2, 0, 0]), "fist_dmg")     # by move (PMN)
E_R, E_TURN, DOWN_FOR, E_LEGS = int(0.40 * ONE), 20, 150, 20
TGX, TGZ = (TGTX, TGTZ) if L4 else (KX, KZ)     # (the lock's target: layer 3 had only the item)
cart.boot(spec.LIGHT_DIR, 0x007F00)          # P22: straight down (see piece_light)
cart.boot(spec.LIGHT_AMB, LIT_AMB0)         # (the title's street, before the game
cart.boot(spec.LIGHT_DIF, 33 - LIT_AMB0)    # sets them a frame at a time)
KSTR1 = cart.data(Table([1, 0]), "str_k1")
KSTR2 = cart.data(Table([2, 0, 0]), "str_k2")


def _grade(gr, gg, gb, lift=0.0):
    """a 32-level curve a channel: out = 255 * t ** gamma (sunk when > 1)"""
    out = []
    for i in range(32):
        t = i / 31
        r, g_, b_ = (min(255, int(round(255 * (lift + (1 - lift) * t) ** k))) for k in (gr, gg, gb))
        out.append(r << 16 | g_ << 8 | b_)
    return out


GRADES = [cart.data(Table(_grade(*k)), f"grade{i}") for i, k in enumerate(
    ((1.0, 1.22, 1.16), (1.08, 1.5, 1.4)) + (((1.45, 2.2, 2.0),) if L2 else ()))]   # (the third: time, slowed)
# the outline: bone-white, on what the jab would take. (P47, the lab -- the player: "the outline and the diamond are
# too much ui, just a red outline would be good": red, and it is the whole of the lock's mark)
cart.boot(spec.EDGE_RGB, EDGE_BLACK if EDGE_PALM else 0xE01818 if LAB else 0xFFF4D8)
if EDGE_PALM:
    cart.boot(spec.EDGE_PAL, c555(NEON_RGB) | c555(0xE01818) << 16)


# P30: each blow's own lunge frame (its drive, not its wind-up)
LUNGE_AT = {"jab": 1, "cross": 1, "lead_hook": 6, "rear_hook": 6, "special": 13,
            "lead_uppercut": 8, "rear_uppercut": 8}
LDT = cart.data(Table([LUNGE_AT.get(n_, 0) for n_ in PMN]), "lunge_at")
TURN_LOCK = 10              # frames after a string's blow the pad still does not turn or walk him
FOCUS_REACH, FOCUS_SH = 0.7, -0.6             # the slowed lens: a blow's reach; over his right shoulder
FOCUS_DROP = 0.30                             # ...and down toward the fist's height
SJB = cart.data(Table([base["sj_" + k_] for k_ in SJ_WAYS] + ([base["sj_fwd"]] if L3 else [])),
                "sjump_poses")          # (the fifth: P36's leap, if its blow ends in the air)
SJ_TURN = cart.data(Table([0, 0, 512, 256, 768]), "sjump_turn")   # (by sjump_dir: in, out, left, right)
SJ_RISE = 0.72              # its rise, x the jump's: lower, and longer


# ASCENSION R1 (II, "data-driven"; the room for what comes next): A BODY AS A ROW. Each body's cells are a record of
# thirteen words (REC_OFF); code written once for the seven, a body at a time through a pointer to its record, does
# what seven copies of it did. ER_K the body, ER_R its record.
REC_OFF = {"pos": 0, "old": 2, "yaw": 4, "st": 5, "hp": 6, "stun": 7, "fl": 8, "ph": 9, "clk": 10, "walk": 11, "t": 12}
# VI-1 (the player, of enemies that know what he sees: "i agree if the fast sensor only paint"; "a comment on dread for
# the behavior, i like all youve talked about so far" -- TND-DIRECTION 14): SEEN IS WHAT THE GLASS SHOWED. A body was
# "seen" when it was listed (in the lens, in the store); now when the last paint showed GLASS_MIN of its pixels -- a
# wall or another body before it hides it. Only a body seen so tells and lands: THE UNSEEN NEVER STRIKE (a side
# is taken as before: those waiting stand behind the two who fight, hidden by them -- measured, gated they never came). And a body waiting its turn moves by it: unseen it hurries to its place, seen it eases (turn away and they
# are nearer; look and they slow). Not under the cut film (the rules it was cut under). TND_GLASS=0: as before.
if PERC_ON:
    PIDX = cart.var("perc_idx", len(ENEMY))      # (each body's place in the last list painted, +1; 0 not listed)
    # (THE GLASS'S ANSWERS ARE KEPT IN THE STATE. They lie outside it -- a paint writes them -- and the title's paint
    # is not the floor's: a film started with the title's answers, and went its own way from its first frame. So what
    # the play reads of them is kept here, each frame (perc_*, glass_seen); a floor TAKEN marks it stale (glass_stale)
    # before it is copied, and the frame after -- in the run and in the film alike -- keeps what is kept instead of
    # reading the paint. glass_old: a film carried from a cart before VI-1 (games/tnd/tools/tnd_film_migrate.py) -- its rules)
    YGS, GSTALE, GLOLD = cart.var("glass_seen", len(ENEMY)), cart.var("glass_stale"), cart.var("glass_old")
    YGV = cart.var("glass_view", len(ENEMY))     # (VI-2: 0..3, as above; kept like glass_seen)
    if SURGE_ON:
        PRS, SRG, SRGS = cart.var("pack_pressure"), cart.var("pack_surge"), cart.var("pack_surge_sound")
if BODY_ROWS:
    ER_K, ER_R = cart.var("row_k"), cart.var("row_rec")


def r_at(g, f, extra=0):
    """( -- addr ) of field f (+extra) of the body ER_R points at"""
    o = REC_OFF[f] + extra
    g.load(ER_R)
    if o:
        g.push(o).emit("add")
    return g


def r_ld(g, f, extra=0):
    return r_at(g, f, extra).emit("loadi")


def r_st(g, f, extra=0):
    """( v -- )"""
    return r_at(g, f, extra).emit("storei")


def r_set(g, f, v, extra=0):
    g.push(v) if -(1 << 23) <= v < (1 << 23) else g.push32(v)
    return r_st(g, f, extra)


def a_at(g, arr):
    """( -- addr ) of the body's own word of a per-body array"""
    return g.push(int(arr)).load(ER_K).emit("add")


def enemy_hurt_row(g):
    """enemy_hurt, for the body ER_K / ER_R"""
    eh = g.label("ehurtr")
    g.emit(f"call {L_DMGX}")
    g.load(ER_R).store(STB).emit(f"call {L_STAIN}")
    r_ld(g, "hp").load(W["dmg"]).emit("sub", "dup")
    r_st(g, "hp")
    g.load(CENE).emit(f"jz {eh}_m")
    g.emit("drop")
    r_set(g, "hp", 99).emit(f"jmp {eh}")
    g.mark(f"{eh}_m")
    g.push(1).emit("lt", f"jz {eh}")
    r_set(g, "st", 2)
    r_set(g, "t", 0)
    g.load(ER_R).store(YAB).load(ER_K).store(YK).emit(f"call {L_RUPT}")
    g.mark(eh)
    g.load(W["stop"])
    r_st(g, "stun")
    r_set(g, "fl", 8)
    r_set(g, "walk", 0)


def enemy_hurt(g, e):
    """w_dmg off what enemy e can take, and w_stop frames it is held: it
    flashes; with nothing left it goes down"""
    eh = g.label("ehurt")
    g.emit(f"call {L_DMGX}")
    g.push(int(e["pos"])).store(STB).emit(f"call {L_STAIN}")        # (B1: the floor under it keeps the blow)
    g.load(e["hp"]).load(W["dmg"]).emit("sub", "dup").store(e["hp"])
    g.load(CENE).emit(f"jz {eh}_m")
    g.emit("drop").set(e["hp"], 99).emit(f"jmp {eh}")
    g.mark(f"{eh}_m")
    g.push(1).emit("lt", f"jz {eh}")
    g.set(e["st"], 2).set(e["t"], 0)
    g.push(int(e["pos"])).store(YAB).set(YK, e["k"]).emit(f"call {L_RUPT}")
    g.mark(eh)
    g.load(W["stop"]).store(e["stun"]).set(e["fl"], 8).set(e["walk"], 0)


def steer_head(g, to_cell):
    """turn his BODY (HEAD) toward to_cell by the pivot knob, the short way;
    his steering (YAW) is put back as it was"""
    g.load(to_cell).store(W["head"])
    g.load(YAW).store(YKEEP).load(HEAD).store(YAW)
    knob(g, "pivot").store(W["dg"]).emit(f"call {L_STEER}")
    g.load(YAW).store(HEAD).load(YKEEP).store(YAW)


def knob(g, name):
    """push the knob: its cell where this build's tuner turns it, else the
    value it is settled at"""
    names = [k_[0] for k_ in KNOBS]
    if BASE and name in names:
        return g.load(int(KN) + names.index(name))
    return g.push32(SETTLED[name])


J = int(0.05 * ONE)                             # the shake, lateral
BUFFER, STRING = 10, 22


def fresh(bit):
    """push 1 when `bit` went down this frame"""
    p.emit("load 1").push(bit).emit("and").push(0).emit("eq")   # up now?
    p.load(PV).push(bit).emit("and", "or").push(0).emit("eq")   # ...or down before


def row(table_cell_or_sym, mv_cell, field, const_table=True):
    """push field of move row [mv]: table base (a constant symbol, or a
    cell holding one) + NMR * mv + field, loaded"""
    if const_table:
        p.push(int(table_cell_or_sym))
    else:
        p.load(table_cell_or_sym)
    p.load(mv_cell).push(NMR).emit("mul", "add").push(MR[field]).emit("add", "loadi")


# THE BUTTONS, as the player asked for them on glass (2026-11-20): X the
# string, Y the haymaker, A the jump, B the gun -- the launchers keep their
# physical pairs, A+X (carve+jump) and Y+B (shoot+special)
BTN = (("carve", spec.PAD_X), ("special", spec.PAD_Y),
       ("jump", spec.PAD_A), ("shoot", spec.PAD_B))
GT = {b: cart.var("g_t_" + b) for b, _ in BTN}       # frames held, 0 = up
GC = {b: cart.var("g_c_" + b) for b, _ in BTN}       # read as a chord
L_MUSIC = p.label("music")
tl = p.label("title")
# P14: THE CARD'S FRAME, in the title and the fight alike. The read waits
# for frame 60 -- gen_save.py's first version read at frame 1 and got zero
# every time, the card not yet answering -- and is asked exactly once.
cd = p.label("card")
p.load(spec.SD_GO).emit(f"jz {cd}_free", f"jmp {cd}")        # one in flight
p.mark(f"{cd}_free")
p.load(CARDF).push(1).emit("and", f"jz {cd}_ask")
p.load(CARDF).push(3).emit("eq", f"jz {cd}")                   # asked, and owed
p.set(CARDF, 1).push(spec.SD_SAVE).emit(f"jmp {cd}_go")
p.mark(f"{cd}_ask")
p.push(59).load(spec.REG_FRAME).emit("lt", f"jz {cd}")
p.load(CARDF).push(1).emit("or").store(CARDF)
p.push(spec.SD_READ)
p.mark(f"{cd}_go")                                           # (the direction rides the stack)
p.set(spec.SD_SLOT, SAVE_SLOT).set(spec.SD_OFF, 0)
p.set(spec.SD_DST, int(CARDV)).set(spec.SD_LEN, 2)
p.store(spec.SD_GO)
p.mark(cd)
pc_ = p.label("palcard")
p.load(spec.SD_GO).emit(f"jz {pc_}_free", f"jmp {pc_}")                   # (one in flight: the full game's first)
p.mark(f"{pc_}_free")
p.load(PRF).push(1).emit("and", f"jz {pc_}_ask")
p.load(PRF).push(2).emit("and", f"jz {pc_}_land")
p.load(PRF).push(4).emit("and", f"jz {pc_}")
# owed: summed, and saved
p.push(0)
for i_ in range(7):
    p.load(int(PRC) + i_).emit("add")
p.store(int(PRC) + 7)
p.load(PRF).push(4).emit("sub").store(PRF)
p.push(spec.SD_SAVE).emit(f"jmp {pc_}_go")
p.mark(f"{pc_}_ask")
p.push(63).load(spec.REG_FRAME).emit("lt", f"jz {pc_}")                   # (after the card's own read at 60)
p.load(CARDF).push(1).emit("and", f"jz {pc_}")
p.load(PRF).push(1).emit("or").store(PRF)
p.push(spec.SD_READ)
p.mark(f"{pc_}_go")
p.set(spec.SD_SLOT, PSAVE_SLOT).set(spec.SD_OFF, 0)
p.set(spec.SD_DST, int(PRC)).set(spec.SD_LEN, 8)
p.store(spec.SD_GO).emit(f"jmp {pc_}")
# landed: a record only if it says so -- the magic, the version, the sum; else a fresh one
p.mark(f"{pc_}_land")
p.load(PRF).push(2).emit("or").store(PRF)
p.load(int(PRC)).push32(PREC_MAGIC).emit("eq").load(int(PRC) + 1).push(PREC_VER).emit("eq", "and")
p.push(0)
for i_ in range(7):
    p.load(int(PRC) + i_).emit("add")
p.load(int(PRC) + 7).emit("eq", "and", f"jz {pc_}_fresh", f"jmp {pc_}")
p.mark(f"{pc_}_fresh")
for i_ in range(8):
    p.set(int(PRC) + i_, 0)
p.push32(PREC_MAGIC).store(int(PRC)).set(int(PRC) + 1, PREC_VER)
p.mark(pc_)
if FILM:
    L_HALT = p.label("halt")
    fh_ = p.label("film")
    SA_ = spec.PAD_START | spec.PAD_A
    if HUDPL:                                                                   # (P127: the HUD's plates go out first)
        hl_ = p.label("hudload")
        p.load(HLD).emit(f"jz {hl_}")
        p.addi(HLD, -1)
        for k_ in range(3):                                # (nothing of the game's is laid yet: three entries hidden, the fourth black)
            p.set(spec.CO_BASE + 1 + k_ * spec.CO_STRIDE + 2, 0)
        p.set(spec.CO_BASE, 4).rect(3, 0, 0, spec.W - 1, spec.H - 1, 0x000000, 16)
        p.load(HLD).push(spec.DMA_MAX).emit("mul").push32(int(HP_CRAM)).emit("add").store(spec.DMA_SRC)
        p.set(spec.DMA_DST, FILM_LO).set(spec.DMA_LEN, spec.DMA_MAX).set(spec.DMA_GO, 1)
        p.load(HLD).push(spec.DMA_MAX).emit("mul").push32(HP_FAR).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, FILM_LO).set(spec.FAR_LEN, spec.DMA_MAX).set(spec.FAR_GO, spec.FAR_STORE)
        p.emit(f"jmp {L_HALT}")
        p.mark(hl_)
    if BEST:
        # B2: THE CARD'S FILM, read before the title (best_read: 1 its head asked, 2 its head judged, 3 a block
        # asked of the card, 4 that block put in the far memory; nothing: done). The glass is black as it was.
        br_ = p.label("bestread")
        p.load(BRD).emit(f"jz {br_}")
        p.load(spec.SD_GO).load(spec.FAR_GO).emit("or", f"jz {br_}_free", f"jmp {L_HALT}")
        p.mark(f"{br_}_free")
        p.load(BRD).push(1).emit("eq", f"jz {br_}_2")
        p.push(69).load(spec.REG_FRAME).emit("lt", f"jz {L_HALT}")               # (after the card's own read at 60, and the record's)
        p.set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, 0).set(spec.SD_DST, int(BST)).set(spec.SD_LEN, 16).set(spec.SD_GO, spec.SD_READ)
        p.set(BRD, 2).emit(f"jmp {L_HALT}")
        p.mark(f"{br_}_2")
        p.load(BRD).push(2).emit("eq", f"jz {br_}_3")
        p.load(int(BST)).push32(BF_MAGIC).emit("eq").load(int(BST) + 1).push(BF_VER).emit("eq", "and")
        p.load(int(BST) + 2).push32(BF_STAMP).emit("eq", "and")
        p.push(59).load(int(BST) + 3).emit("lt", "and").load(int(BST) + 3).push(BF_FRAMES + 1).emit("lt", "and", f"jz {br_}_no")
        p.load(int(BST) + 3).store(BLEN).set(BSLOT, 0).set(BRJ, 0).set(BRD, 3).emit(f"jmp {L_HALT}")
        p.mark(f"{br_}_no")
        p.set(BRD, 0).emit(f"jmp {br_}")
        p.mark(f"{br_}_3")
        p.load(BRD).push(3).emit("eq", f"jz {br_}_4")
        p.load(BRJ).push(BF_BLOCKS).emit("lt", f"jz {br_}_done")
        _best_sd(p, BRJ, spec.SD_READ)
        p.set(BRD, 4).emit(f"jmp {L_HALT}")
        p.mark(f"{br_}_done")
        # (B3, the player: "the signils on the ground are corrputed now random noise as pixels" -- the seal's page is
        # loaded from the first state that stands (S1), and with the card's film that state is HIS FLOOR'S, where
        # those 680 words are the music's buffer. So the page's own words are brought from the boot's image and
        # loaded here, a frame standing for the paint, before the film is)
        p.push(7777002).store(spec.DMA_SRC).push(7777001).store(spec.DMA_DST).set(spec.DMA_LEN, spec.TEX_WORDS).set(spec.DMA_GO, 1)
        p.set(BHAVE, 1).set(BRD, 5).emit(f"jmp {L_HALT}")
        p.mark(f"{br_}_4")
        p.load(BRD).push(4).emit("eq", f"jz {br_}_5")
        _best_far(p, BRJ, f"{br_}_f")
        p.set(spec.FAR_DMEM, int(BST)).set(spec.FAR_LEN, 1024).set(spec.FAR_GO, spec.FAR_STORE)
        p.addi(BRJ, 1).set(BRD, 3).emit(f"jmp {L_HALT}")
        p.mark(f"{br_}_5")
        p.load(BRD).push(5).emit("eq", f"jz {br_}_6")
        p.set(BRD, 6).emit(f"jmp {L_HALT}")              # (its words are in: this frame's paint loads the page)
        p.mark(f"{br_}_6")
        p.set(spec.TEX_SRC, 0).set(TEXOK, 2).set(BRD, 0)
        p.mark(br_)
    p.load(FLM).emit(f"jz {fh_}")
    p.load(FLM).push(3).emit("eq", f"jz {fh_}_mv")
    if PALACE and HUDPL:
        # ASCENSION M3: THE MENU, over his film -- Up and Down choose (THE PALACE, RECORDS), A or Start takes it: the
        # palace is the run, as Start was; the records are shown over the film until A, B or Start
        mn_ = p.label("menu")
        p.emit("load 1").load(FRP).push(-1).emit("xor", "and").store(LS2)       # (fresh: down now, not before)
        p.emit("load 1").store(FRP)
        for c_ in (YCRU, CSTE, CENE, CINE):                                        # (C3: under his film, the palace's own)
            p.set(c_, 0)
        if RESET_ON:
            # M4: THE RECORD, UNMADE -- the page asks; A alone answers yes (the best floor, rank, combo, longest run and
            # the runs ended are nothing again, and that is owed to the card; the records are shown, empty); B or Start
            # goes back. His film stays until a run of his replaces it (B4: any run does, with no record to pass).
            p.load(MRST).emit(f"jz {mn_}_nr")
            p.load(LS2).push(spec.PAD_B | spec.PAD_START).emit("and", f"jz {mn_}_ra")
            p.set(MRST, 0).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_ra")
            p.load(LS2).push(spec.PAD_A).emit("and", f"jz {mn_}")
            for i_ in range(2, 7):
                p.set(int(PRC) + i_, 0)
            p.load(PRF).push(4).emit("or").store(PRF)
            p.set(MRST, 0).set(MREC, 1).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_nr")
        p.load(MREC).emit(f"jz {mn_}_m")
        p.load(LS2).push(SA_ | spec.PAD_B).emit("and", f"jz {mn_}")
        p.set(MREC, 0).emit(f"jmp {mn_}")
        p.mark(f"{mn_}_m")
        # C3: THE SETUP, open
        p.load(MSET).emit(f"jz {mn_}_ms")
        p.load(LS2).push(spec.PAD_B).emit("and", f"jz {mn_}_sb")
        p.set(MSET, 0).emit(f"jmp {mn_}")
        p.mark(f"{mn_}_sb")
        for b_, d_ in ((spec.PAD_DOWN, 1), (spec.PAD_UP, 7)):                     # (eight lines, round)
            p.load(LS2).push(b_).emit("and", f"jz {mn_}_r{d_}")
            p.load(SROW).push(d_).emit("add").push(7).emit("and").store(SROW)
            p.mark(f"{mn_}_r{d_}")
        for b_, d_ in ((spec.PAD_RIGHT, 1), (spec.PAD_LEFT, -1)):
            p.load(LS2).push(b_).emit("and", f"jz {mn_}_v{b_}")
            p.load(SROW).emit(f"jz {mn_}_fl{b_}")
            p.push(int(SETV)).load(SROW).emit("add", "loadi").push(d_).emit("add", "maxi 0")
            p.push(int(SETM)).load(SROW).emit("add", "loadi").emit("swap", "lt", f"jz {mn_}_vk{b_}")   # (max < v: the max)
            p.push(int(SETM)).load(SROW).emit("add", "loadi").emit(f"jmp {mn_}_vs{b_}")
            p.mark(f"{mn_}_vk{b_}")
            p.push(int(SETV)).load(SROW).emit("add", "loadi").push(d_).emit("add", "maxi 0")
            p.mark(f"{mn_}_vs{b_}")
            p.push(int(SETV)).load(SROW).emit("add", "storei")
            p.push(int(BIT_T)).load(SROW).emit("add", "loadi").load(SDIRTY).emit("or").store(SDIRTY).emit(f"jmp {mn_}_v{b_}")
            p.mark(f"{mn_}_fl{b_}")
            p.load(CRUF).push(d_).emit("add", "maxi 1", "mini 99").store(CRUF)
            p.mark(f"{mn_}_v{b_}")
        p.load(LS2).push(SA_).emit("and", f"jz {mn_}")
        # (begun: who may stand -- nobody chosen is one pawn; how they are; the Crucible's run)
        p.push(int(PWM)).load(int(SETV) + 1).emit("add", "loadi")
        p.load(int(SETV) + 2).emit("shl 1", "or").load(int(SETV) + 3).emit("or").load(int(SETV) + 4).emit("shl 6", "or")
        p.emit("dup", f"jz {mn_}_wz", f"jmp {mn_}_wn")
        p.mark(f"{mn_}_wz")
        p.emit("drop").push(4)
        p.mark(f"{mn_}_wn")
        p.store(CMASK)
        p.load(int(SETV) + 5).store(CSTE).load(int(SETV) + 6).store(CENE).load(int(SETV) + 7).store(CINE)
        p.set(YCRU, 1).set(MSET, 0).set(MSEL, 0).set(MGO, 1).emit(f"jmp {fh_}_go")
        p.mark(f"{mn_}_ms")
        _nl = len(_hp.MENU_ITEMS)
        for b_, d_ in ((spec.PAD_DOWN, 1), (spec.PAD_UP, _nl - 1)):             # (the lines, round)
            p.load(LS2).push(b_).emit("and", f"jz {mn_}_t{d_}")
            p.load(MSEL).push(d_).emit("add", "dup").push(_nl).emit("lt", f"jz {mn_}_w{d_}", f"jmp {mn_}_s{d_}")
            p.mark(f"{mn_}_w{d_}")
            p.push(_nl).emit("sub")
            p.mark(f"{mn_}_s{d_}")
            p.store(MSEL)
            p.mark(f"{mn_}_t{d_}")
        p.load(LS2).push(SA_).emit("and", f"jz {mn_}")
        if RESET_ON:
            p.load(MSEL).push(3).emit("eq", f"jz {mn_}_n3")
            p.set(MRST, 1).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_n3")
        p.load(MSEL).push(2).emit("eq", f"jz {mn_}_go")
        p.set(MREC, 1).emit(f"jmp {mn_}")
        p.mark(f"{mn_}_go")
        p.load(MSEL).emit(f"jz {mn_}_pal")                                        # (C3: the Crucible's line opens its setup)
        p.set(MSET, 1).set(SROW, 0).emit(f"jmp {mn_}")
        p.mark(f"{mn_}_pal")
        p.set(MGO, 1).emit(f"jmp {fh_}_go")
        p.mark(mn_)
        # C3: THE VALUES' COLUMN: a line whose value has changed has its cell moved out (the cart's sheet -> the far
        # memory, as the feed's lines are), one a frame, when the movers are free -- so the column is laid before he
        # ever opens the page, and a changed line is a frame behind his thumb at most
        sc_ = p.label("setupcol")
        p.load(SDIRTY).emit(f"jz {sc_}")
        p.load(spec.DMA_GO).load(spec.FAR_GO).emit("or", f"jz {sc_}_g", f"jmp {sc_}")
        p.mark(f"{sc_}_g")
        p.set(W["k"], 1)
        p.mark(f"{sc_}_l")
        p.push(int(BIT_T)).load(W["k"]).emit("add", "loadi").load(SDIRTY).emit("and", f"jz {sc_}_n")
        p.push(int(BIT_T)).load(W["k"]).emit("add", "loadi").load(SDIRTY).emit("xor").store(SDIRTY)
        p.push(int(SETB)).load(W["k"]).emit("add", "loadi").push(int(SETV)).load(W["k"]).emit("add", "loadi", "add")
        p.push(_hp.SV_W * _hp.SV_H).emit("mul").push32(int(HP_CRAM) + HP_LAY["sv0"][0]).emit("add").store(spec.DMA_SRC)
        p.set(spec.DMA_DST, int(CSBUF)).set(spec.DMA_LEN, _hp.SV_W * _hp.SV_H).set(spec.DMA_GO, 1)
        p.load(W["k"]).push(1).emit("sub").push(_hp.SV_W * _hp.SV_H).emit("mul").push32(HP_SCOL).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, int(CSBUF)).set(spec.FAR_LEN, _hp.SV_W * _hp.SV_H).set(spec.FAR_GO, spec.FAR_STORE)
        p.emit(f"jmp {sc_}")
        p.mark(f"{sc_}_n")
        p.addi(W["k"], 1).load(W["k"]).push(8).emit("lt", f"jz {sc_}", f"jmp {sc_}_l")
        p.mark(sc_)
    else:
        p.emit("load 1").push(SA_).emit("and").push(0).emit("eq")                  # a FRESH Start or A (his, real)
        p.load(FRP).push(SA_).emit("and").push(0).emit("eq", "push 1", "xor", "or")
        p.emit("load 1").store(FRP)
        p.emit(f"jz {fh_}_go")
    p.load(FR).emit(f"jz {fh_}_r", f"jmp {fh_}_p")                              # his pad, from the runs
    p.mark(f"{fh_}_r")
    p.load(FP).emit("loadi", "dup").push(0xFFFF).emit("and").store(FPD).emit("shr 16").store(FR).addi(FP, 1)
    p.mark(f"{fh_}_p")
    p.addi(FR, -1).load(FPD).store(spec.REG_PAD)
    if BEST and GLASS_ON:                              # (VI-1/2: the best film -- what HIS glass showed, from its runs)
        p.load(BPLAY).load(GLOLD).emit("push 1", "xor", "and", f"jz {fh_}_gn")
        p.load(BGLR).emit(f"jz {fh_}_gl", f"jmp {fh_}_gk")
        p.mark(f"{fh_}_gl")
        p.load(BGLP).emit("loadi", "dup").push(0xFFFF).emit("and").store(BGLB).emit("shr 16").store(BGLR).addi(BGLP, 1)
        p.mark(f"{fh_}_gk")
        p.addi(BGLR, -1)
        for k_ in range(len(ENEMY)):
            (p.load(BGLB).emit(f"shr {2 * k_}") if k_ else p.load(BGLB)).push(3).emit("and", "dup").store(int(YGV) + k_)
            p.push(0).emit("swap", "lt").store(int(YGS) + k_)
        p.mark(f"{fh_}_gn")
    if BEST:
        p.addi(FT, 1).load(FT).load(FLEN).emit("eq", f"jz {fh_}")
    else:
        p.addi(FT, 1).load(FT).push(FILM_FRAMES).emit("eq", f"jz {fh_}")
    p.set(FLM, 1).push(int(FILM_IMG)).store(FIMG).emit(f"jmp {fh_}")           # (its end: from the top, next frame)
    p.mark(f"{fh_}_go")
    p.set(FLM, 4).push(int(BOOT_IMG)).store(FIMG)
    p.mark(f"{fh_}_mv")                                                         # MOVING an image in: nothing else
    if BEST:
        bq_ = p.label("bestfilm")
        p.load(FLM).push(1).emit("eq").load(FIMG).push(int(FILM_IMG)).emit("eq", "and").load(BHAVE).emit("and", f"jz {bq_}_no")
        p.set(FLM, 6)
        p.mark(f"{bq_}_no")
        p.push(5).load(FLM).emit("lt", f"jz {bq_}")                             # (5 < it: the far memory's film)
        p.load(spec.FAR_GO).emit(f"jz {bq_}_free", f"jmp {L_HALT}")
        p.mark(f"{bq_}_free")
        p.load(BSLOT).emit("shl 14").push32(BF_FAR).emit("add").store(spec.FAR_ADDR)
        p.load(FLM).push(9).emit("eq", f"jz {bq_}_part")
        # (9: every part is in. Its runs, the lens's words, the frame the minds see -- and it plays)
        p.load(spec.FAR_ADDR).push(BF_RUNS_AT).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, int(BRUN)).set(spec.FAR_LEN, BF_RUNS_GL).set(spec.FAR_GO, spec.FAR_FETCH)
        for i_ in range(14):
            p.load(int(BLOW) + i_).store(2 + i_)
        p.set(FLM, 3).set(FT, 0).set(FR, 0).push(int(BRUN)).store(FP).set(BPLAY, 1).load(BLEN).store(FLEN).set(OLDF, 0)
        if GLASS_ON:
            p.push(int(BGL)).store(BGLP).set(BGLR, 0)
        p.load(spec.REG_FRAME).push(1).emit("add").load(BSNF).emit("sub").store(FOFS).emit(f"jmp {L_HALT}")
        p.mark(f"{bq_}_part")
        p.load(FLM).push(6).emit("sub").push(spec.DMA_MAX).emit("mul", "dup").load(spec.FAR_ADDR).emit("add").store(spec.FAR_ADDR)
        p.push(FILM_LO).emit("add").store(spec.FAR_DMEM)
        p.set(spec.FAR_LEN, spec.DMA_MAX)
        p.load(FLM).push(8).emit("eq", f"jz {bq_}_len")
        p.set(spec.FAR_LEN, FILM_N - 2 * spec.DMA_MAX)
        p.mark(f"{bq_}_len")
        p.set(spec.FAR_GO, spec.FAR_FETCH).addi(FLM, 1).emit(f"jmp {L_HALT}")
        p.mark(bq_)
    p.load(FLM).push(1).emit("eq").load(FLM).push(4).emit("eq", "or", f"jz {fh_}_m2")
    for k_, (s_, d_, n_, g_) in enumerate(((spec.DMA_SRC, spec.DMA_DST, spec.DMA_LEN, spec.DMA_GO),
                                           (spec.DMA2_SRC, spec.DMA2_DST, spec.DMA2_LEN, spec.DMA2_GO))):
        p.load(FIMG)
        if k_:
            p.push(spec.DMA_MAX).emit("add")
        p.store(s_).set(d_, FILM_LO + k_ * spec.DMA_MAX).set(n_, spec.DMA_MAX).set(g_, 1)
    p.addi(FLM, 1).emit(f"jmp {L_HALT}")
    p.mark(f"{fh_}_m2")
    p.load(FIMG).push(2 * spec.DMA_MAX).emit("add").store(spec.DMA_SRC)
    p.set(spec.DMA_DST, FILM_LO + 2 * spec.DMA_MAX).set(spec.DMA_LEN, FILM_N - 2 * spec.DMA_MAX).set(spec.DMA_GO, 1)
    p.set(FOFS, HP_RUNS if HUDPL else 0).set(FLM, 0).set(OLDF, 0)   # (P128: the frames the HUD took to load are not the game's)
    p.load(FIMG).push(int(FILM_IMG)).emit("eq", f"jz {L_HALT}")                 # (the boot image: the title is next)
    p.set(FLM, 3).set(FT, 0).set(FR, 0).push(int(FRUNS)).store(FP).set(OLDF, 1)
    if BEST:
        p.set(BPLAY, 0).set(FLEN, FILM_FRAMES)
    p.load(BFO).emit(f"jz {fh_}_bf", f"jmp {fh_}_bn")
    p.mark(f"{fh_}_bf")
    p.set(BFD, BOOT_FADE).set(BFO, 1)
    p.mark(f"{fh_}_bn")
    p.load(spec.REG_FRAME).push(1 - int(_film["frame0"])).emit("add").store(FOFS).emit(f"jmp {L_HALT}")
    p.mark(fh_)
    if BEST:
        bt_ = p.label("besttake")
        _BHOLD = L_HALT if os.environ.get("TND_BEST_HOLD") == "halt" else L_MUSIC
        p.load(FLM).emit(f"jz {bt_}_play", f"jmp {bt_}")                        # (in play only: not under any film)
        p.mark(f"{bt_}_play")
        p.load(BSN).emit(f"jz {bt_}_rec")
        # (B3, the player: "on the level transition the music gives a zzzzz sound" -- the frames held went straight to
        # the halt and the voices walked the same page four times. They go by the music's frame now.)
        # THE TAKING: four frames the world is held (the floor's white light is on the glass). First what the minds
        # will see next and the lens's words, and the last floor's runs if it is the run's best; then the state, a
        # part a frame. The frames held are not the game's: the minds' count is put back by each (film_fofs).
        p.addi(FOFS, 1).set(BHF, 1)
        p.load(spec.FAR_GO).emit(f"jz {bt_}_free", f"jmp {_BHOLD}")
        p.mark(f"{bt_}_free")
        p.load(BSN).push(4).emit("eq", f"jz {bt_}_part")
        p.load(BSNF).emit(f"jz {bt_}_sf", f"jmp {bt_}_sg")                       # (once: a frame waited for the mover is not the first)
        p.mark(f"{bt_}_sf")
        p.load(spec.REG_FRAME).load(FOFS).emit("sub", "push 1", "add").store(BSNF)
        p.mark(f"{bt_}_sg")
        for i_ in range(14):
            p.load(2 + i_).store(int(BLOW) + i_)
        if PERC_ON:                                    # (VI-1: before any part is copied -- the held frames do not reach the
            p.set(GSTALE, 1)                           # glass's reading, so the frame after, here and in the film, keeps it)
        p.set(BSN, 3)
        p.load(BPEND).emit(f"jz {_BHOLD}")
        p.set(BPEND, 0)
        p.load(BBST).push(1).emit("sub", "shl 14").push32(BF_FAR + BF_RUNS_AT).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, int(BRUN)).set(spec.FAR_LEN, BF_RUNS_GL).set(spec.FAR_GO, spec.FAR_STORE).emit(f"jmp {_BHOLD}")
        p.mark(f"{bt_}_part")
        p.push(3).load(BSN).emit("sub").push(spec.DMA_MAX).emit("mul", "dup")
        p.load(BCUR).emit("shl 14").push32(BF_FAR).emit("add", "add").store(spec.FAR_ADDR)
        p.push(FILM_LO).emit("add").store(spec.FAR_DMEM)
        p.set(spec.FAR_LEN, spec.DMA_MAX)
        p.load(BSN).push(1).emit("eq", f"jz {bt_}_len")
        p.set(spec.FAR_LEN, FILM_N - 2 * spec.DMA_MAX)
        p.set(BREC, 1).set(BRN, 0).set(BRF, 0).set(BFR, 0).set(BGA, 0).push(-1).store(BRP)   # (and from the next frame his pads are kept)
        if GLASS_ON:
            p.set(BGLN, 0)
        p.load(spec.REG_FRAME).store(BLF)
        p.mark(f"{bt_}_len")
        p.addi(BSN, -1).set(spec.FAR_GO, spec.FAR_STORE).emit(f"jmp {_BHOLD}")
        # HIS PADS, a run a word (frames << 16 | pad; Start left out: under a film it is his way out). A frame the
        # game did not have (the pause) and the floor is not kept; full, it is kept as far as it got.
        p.mark(f"{bt_}_rec")
        p.load(BREC).push(1).emit("eq", f"jz {bt_}")
        p.load(spec.REG_FRAME).load(BLF).push(1).emit("add", "eq", f"jz {bt_}_gap")
        p.load(spec.REG_FRAME).store(BLF)
        p.load(spec.REG_PAD).push(0xFFFF ^ spec.PAD_START).emit("and").store(BPD)
        p.load(BPD).load(BRP).emit("eq", f"jz {bt_}_new")
        p.addi(BRF, 1).emit(f"jmp {bt_}_cnt")
        p.mark(f"{bt_}_new")
        p.emit(f"call {L_BFLUSH}")
        p.load(BPD).store(BRP).set(BRF, 1)
        p.mark(f"{bt_}_cnt")
        if GLASS_ON:                                   # (VI-2: this frame's places on the glass, as runs)
            p.push(0)
            for k_ in range(len(ENEMY)):
                p.load(int(YGV) + k_).push(1 << (2 * k_)).emit("mul", "or")
            p.store(BGLB)
            p.load(BGLN).emit(f"jz {bt_}_gw")
            p.load(BGLN).push(int(BGL) - 1).emit("add", "loadi").push(0xFFFF).emit("and").load(BGLB).emit("eq", f"jz {bt_}_gw")
            p.load(BGLN).push(int(BGL) - 1).emit("add", "dup", "loadi").push32(1 << 16).emit("add", "swap", "storei", f"jmp {bt_}_gd")
            p.mark(f"{bt_}_gw")
            p.load(BGLB).push32(1 << 16).emit("or").push(int(BGL)).load(BGLN).emit("add", "storei")
            p.addi(BGLN, 1)
            p.mark(f"{bt_}_gd")
        p.addi(BFR, 1)
        p.push(BF_RUNS - 4).load(BRN).emit("lt").push(BF_FRAMES - 1).load(BFR).emit("lt", "or")
        if GLASS_ON:
            p.push(BGL_N - 2).load(BGLN).emit("lt", "or")
        p.emit(f"jz {bt_}")
        p.emit(f"call {L_BFLUSH}")
        p.set(BREC, 2).set(BRF, 0).emit(f"jmp {bt_}")
        p.mark(f"{bt_}_gap")
        p.set(BREC, 0)
        p.mark(bt_)
        # B2: THE CARD IS OWED THE TITLE'S FILM (best_write: 1 its head unwritten; 2 a block brought from the far
        # memory; 3 that block saved; then its head). best_staged is the state's own: a new run's image moved in
        # while a block stood in the stage, and it is nothing -- the block is brought again.
        bw_ = p.label("bestwrite")
        p.load(BWS).emit(f"jz {bw_}")
        p.load(FLM).load(BSN).emit("or", f"jz {bw_}_p", f"jmp {bw_}")
        p.mark(f"{bw_}_p")
        p.load(spec.SD_GO).load(spec.FAR_GO).emit("or", f"jz {bw_}_free", f"jmp {bw_}")
        p.mark(f"{bw_}_free")
        p.load(BWS).push(1).emit("eq", f"jz {bw_}_2")
        p.set(int(BST), 0).set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, 0).set(spec.SD_DST, int(BST)).set(spec.SD_LEN, 16).set(spec.SD_GO, spec.SD_SAVE)
        p.set(BWS, 2).set(BWJ, 0).emit(f"jmp {bw_}")
        p.mark(f"{bw_}_2")
        p.load(BWS).push(2).emit("eq", f"jz {bw_}_3")
        p.load(BWJ).push(BF_BLOCKS).emit("lt", f"jz {bw_}_head")
        _best_far(p, BWJ, f"{bw_}_f")
        p.set(spec.FAR_DMEM, int(BST)).set(spec.FAR_LEN, 1024).set(spec.FAR_GO, spec.FAR_FETCH)
        p.set(BCAN, 1).set(BWS, 3).emit(f"jmp {bw_}")
        p.mark(f"{bw_}_head")
        p.push32(BF_MAGIC).store(int(BST)).set(int(BST) + 1, BF_VER).push32(BF_STAMP).store(int(BST) + 2).load(BLEN).store(int(BST) + 3)
        p.set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, 0).set(spec.SD_DST, int(BST)).set(spec.SD_LEN, 16).set(spec.SD_GO, spec.SD_SAVE)
        p.set(BWS, 0).emit(f"jmp {bw_}")
        p.mark(f"{bw_}_3")
        p.set(BWS, 2)
        p.load(BCAN).emit(f"jz {bw_}")                                           # (the stage was lost: again)
        p.set(BCAN, 0)
        _best_sd(p, BWJ, spec.SD_SAVE)
        p.addi(BWJ, 1)
        p.mark(bw_)
p.set(PZF, 0)                                 # (P1: the game's own frame, not the pause's)
if HQ:
    # S1: THE SEAL'S PAGE IS LOADED ONCE. It was copied into the GPU's page before every paint from 680 words of
    # DMEM that held nothing else; a page stays loaded when TEX_SRC is nothing (spec), so it is loaded on the first
    # frame the game's own state stands (here: no image is moving), and those 680 words are then the card's buffer.
    tx_ = p.label("sealonce")
    p.load(TEXOK).push(1).emit("lt", f"jz {tx_}_1")                # (this frame's paint loads it: TEX_SRC is as it booted)
    p.set(TEXOK, 1).emit(f"jmp {tx_}")
    p.mark(f"{tx_}_1")
    p.set(spec.TEX_SRC, 0).set(TEXOK, 2)
    p.mark(tx_)
p.load(int(MODE)).emit(f"jz {tl}", f"jmp {tl}_fight")
p.mark(tl)
p.set(PX, 0).set(PZ, 0)          # (P19: on the title he stands where the intro films)
p.push(0 if NO_TITLE else int(TITLE)).store(spec.BG_SRC)
ol_none(p).set(spec.DL_BASE, 0)
# P14: BEST and the rank, once the card has one to show (a word outside
# 1..7 is not a rank: a card this cart never wrote says nothing)
tb = p.label("tbest")
_cut = _cut_at()                                # (P103: the card's best is the full game's rank: not the palace's;
p.load(CARDV).emit(f"jz {tb}")                    #  P112: in the palace not emitted at all -- IMEM)
p.push(7).load(CARDV).emit("lt", f"jz {tb}_ok", f"jmp {tb}")
p.mark(f"{tb}_ok")
p.set(TX["n"], 0)
for k, v in (("str", int(STR_BEST)), ("x", BEST_X), ("y", BEST_Y), ("sc", 2),
             ("rgb", 0xD8CFC1)):
    p.set(TX[k], v)
p.emit(f"call {L_TEXT}")
p.push(int(S_RGB) - 1).load(CARDV).emit("add", "loadi").store(TX["rgb"])
p.push(int(S_STRS) - 1).load(CARDV).emit("add", "loadi").store(TX["str"])
p.set(TX["x"], BEST_X + 5 * 8).set(TX["y"], BEST_Y).set(TX["sc"], 2)
p.emit(f"call {L_TEXT}")
p.load(TX["n"]).store(spec.DL_BASE)
_cut_off(_cut)
p.mark(tb)
# PRESS START breathes as the archive's does (bright, then dim, on a
# 60-frame beat): one compositor rectangle dims it on the off beat
p.addi(TT, 1)
if FILM:                                          # (P113: five seconds on the title and the stretch plays again)
    p.push(299).load(TT).emit("lt", f"jz {tl}_nf")
    p.set(FLM, 1).push(int(FILM_IMG)).store(FIMG)
    p.mark(f"{tl}_nf")
p.set(spec.CO_BASE, 1)
# (P103, the player: "title screen has a blinking bar at the bottom" -- the dimmer was the archive's prompt's place;
# the palace's PRESS START is higher, and its dimmer is laid over it, in the dark it stands on)
p.rect(0, *((95, 192, 223, 206) if PALACE else (115, 265, 204, 276)), 0x260F10 if PALACE else 0x16141C,   # the prompt, exactly
       lambda q: q.load(TT).emit("shr 5").push(1).emit("and").push(9).emit("mul"))
# a FRESH press of Start or A (up now? or down last frame? -- neither)
p.emit("load 1").push(spec.PAD_START | spec.PAD_A).emit("and").push(0).emit("eq")
p.load(PV).push(spec.PAD_START | spec.PAD_A).emit("and", "or").push(0).emit("eq")
if NO_TITLE:                                      # (P1: ...or the menu's own taking)
    p.load(MGO).emit("or")
gi = p.label("gointro")
p.emit(f"jz {gi}")
if NO_TITLE:
    p.set(MGO, 0)
p.set(int(MODE), 1).set(spec.BG_SRC, 0).set(spec.CO_BASE, 0)
p.set(RES, HORDE0).set(LVL, 0).set(CLR, 0)          # P18: the first district
# P19: THE STORY STARTS AT THE START -- the dead end at one end of the
# city's longest street, facing out, the street empty. The first district's
# horde is in its plaza, asleep until he walks in.
p.set(PX, START_X).set(PZ, START_Z).set(YAW, START_YAW).set(CY, START_YAW)
p.set(WOKE, 0)
for d in range(3):
    p.set(dslot(d, "st"), 4)
for i in range(N_IMP):
    p.set(imp(i, "st"), 0)
for c_ in (KEY, PICK, QT, WSPD, KNEAR, TURNED, SJD, FOCB, SLOWON, AHOLD, APEND, EVW):
    p.set(c_, 0)
for c_ in (DRAW, SHOTS, RLD, KHIT, AIMT, AIMED, ATURN, BUL[0]["rem"], BUL[1]["rem"]) + ((LOCK, RSHOT) if L3 else ()):
    p.set(c_, 0)
p.set(TSEL, -1).set(SPOT, 1).set(TOK, 0).set(RPREV, 0).set(PLANT, 0)
for e_ in ENEMY:
    p.set(int(e_["pos"]), START_X + e_["dx"]).set(int(e_["pos"]) + 1, START_Z + e_["dz"])
    p.set(e_["yaw"], 0).set(e_["st"], 1).set(e_["hp"], e_["T"]["hp"])
    for k_ in ("stun", "fl", "ph", "walk", "t"):
        p.set(e_[k_], 0)
    p.set(e_["clk"], e_["phase"])
# P42: he begins at the hall's south, facing its middle; nobody is
# placed yet (the "who" knob's first reading does that)
p.push32(LAB_START[0]).store(PX).push32(LAB_START[1]).store(PZ)
p.set(YAW, LAB_YAW).set(CY, LAB_YAW).set(HEAD, LAB_YAW).set(WHOP, -1)
p.set(GRISE, JUMP_RISE).set(GFALL, JUMP_FALL).set(JV0, LEAP_TOP).set(LJMP, 0).set(CHG, 0).push32(LEAPK_D).store(LEAPK)
for c_ in (PGH, ARP, PLO4, PLOP, LABT, JUGY, PASSK, SELN, WBEND, WBTO, WBD, GUNK, MUZT, HNDON, LNDON, LWON, LNDY, LJARM, PSTY, AIRP, RLND, RFLIP, int(BSL), int(BSL) + 1,
           ) + ((CRS, CRST, CRSB) if (PLATS or PARK) else ()) + (
           int(UXS), int(UXS) + 1, int(UXS) + 2) + ((MIRY, int(RXV), int(RXV) + 1) if REACTOR else ()):
    p.set(c_, 0)
p.set(LNGX, ONE).set(HITZ, 1)
p.set(PSI, -1).set(PLT5, int(PLAT_LOW * ONE))
for r_ in (() if YARD else range(PARK_K)):               # (the yard's rows are the cart's own data)
    p.push32(PARK_INVALID).store(int(PARK_ROWS) + r_ * PARK_RW + R_Z0)
for s_ in range(PARK_NS):
    p.push32(PARK_INVALID).store(SLC(s_, S_X0)).push32(PARK_INVALID).store(SLC(s_, S_XX0))
for l_ in range(len(PARK_LANES)):
    p.push32(lab_xz(-26.0 + 4.0 * l_, 0)[1]).store(int(PARK_GZL) + l_).set(int(PARK_GNL) + l_, 0)
for c_ in (PARK_GN, PARK_HEAD, PARK_ORBS):
    p.set(c_, 0)
p.set(PARK_CUR, -1).set(PARK_DONE, -1).set(PARK_DRW, 128).set(PARK_CG0, 0).set(PARK_YS, LAB_YAW)
knob(p.push(0), "camh").emit("add").store(PARK_CAMY)
p.set(WR, ONE)
if SWARM_TEST:                                  # (the meter's hook: the fight in the
    p.set(PX, int(3 * ONE)).set(PZ, int(3 * ONE))               # first plaza, the
p.set(GT["jump"], 100).set(GC["jump"], 1)        # whole swarm up)     # the A that left the title is spent
p.set(spec.DL_BASE, 0).set(int(S_SHOWN), 255)  # P14: the title's words go,
                                               # and the HUD draws afresh
p.emit(f"jmp {L_MUSIC}")
# THE INTRO (P8): on the title's first frame, and after ATTRACT idle frames,
# page it in -- with its font, strings and first row over the borrowed end
p.mark(gi)
p.emit(f"jmp {L_MUSIC}")
_cut = _cut_at()
p.push(ATTRACT - 1).load(TT).emit("lt", f"jz {L_MUSIC}")   # TT >= ATTRACT
p.set(TT, 0)
p.set(spec.DMA_SRC, int(END_INTRO)).set(spec.DMA_DST, END_LO)
p.set(spec.DMA_LEN, B_END).set(spec.DMA_GO, 1)
p.set(spec.OVL_SRC, int(INTRO_PROG)).set(spec.OVL_DST, 0)
page_len(p, "INTRO")
p.set(spec.OVL_GO, 1)
p.set(spec.BG_SRC, 0).set(spec.CO_BASE, 1)
p.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x000000, 16)
p.emit(f"jmp {L_MUSIC}")
_cut_off(_cut)
p.mark(f"{tl}_fight")
tn = p.label("tune")
p.set(KTUNE, 0)
p.emit("load 1").load(KPV).push(-1).emit("xor", "and").store(W["qy"])   # pressed now
p.emit("load 1").store(KPV)
held(spec.PAD_SELECT)
p.emit(f"jz {tn}")
p.set(KTUNE, 1)
for bit, dv in ((spec.PAD_RIGHT, 1), (spec.PAD_LEFT, len(KNOBS) - 1)):
    ns = p.label("ksel")
    p.load(W["qy"]).push(bit).emit("and", f"jz {ns}")
    p.load(KSEL).push(dv).emit("add", "dup").push(len(KNOBS)).emit("lt", f"jz {ns}_w")
    p.emit(f"jmp {ns}_s")
    p.mark(f"{ns}_w")
    p.push(len(KNOBS)).emit("sub")
    p.mark(f"{ns}_s")
    p.store(KSEL)
    p.mark(ns)
for k, (_, _, step, lo_, hi_) in enumerate(KNOBS):
    nk = p.label("knob")
    p.load(KSEL).push(k).emit("eq", f"jz {nk}")
    p.load(W["qy"]).push(spec.PAD_UP).emit("and", f"jz {nk}_d")
    p.load(int(KN) + k).push32(step).emit("add").push32(hi_ + 1).emit("lt", f"jz {nk}_d")
    p.addi(int(KN) + k, step).addi(int(KNOTCH) + k, 1)
    p.mark(f"{nk}_d")
    p.load(W["qy"]).push(spec.PAD_DOWN).emit("and", f"jz {nk}")
    p.push32(lo_ - 1).load(int(KN) + k).push32(step).emit("sub", "lt", f"jz {nk}")
    p.addi(int(KN) + k, -step).addi(int(KNOTCH) + k, -1)
    p.mark(nk)
p.push(0).store(spec.REG_PAD)                 # (the game sees nothing meanwhile)
p.mark(tn)
# P21b: THE GLASS'S CURVE (spec.GRADE_SRC, free at the scanout): the
# shadows sunk, the reds kept -- off, or one of two weights
gr_ = p.label("grade")
p.push(0)
knob(p, "grade").push(1).emit("lt", f"jz {gr_}_1", f"jmp {gr_}")     # < 1: off
p.mark(f"{gr_}_1")
p.emit("drop").push(int(GRADES[0]))
knob(p, "grade").push(2).emit("lt", f"jz {gr_}_2", f"jmp {gr_}")
p.mark(f"{gr_}_2")
p.emit("drop").push(int(GRADES[1]))
p.mark(gr_)
p.emit("drop").push(0)                    # but time slowed still sinks the glass)
p.load(SLOWON).emit(f"jz {gr_}_s")
p.emit("drop").push(int(GRADES[2]))
p.mark(f"{gr_}_s")
p.store(spec.GRADE_SRC)
# no shoulders in the base; and a pick-up holds him, crouched, till it is done
p.emit("load 1").push(spec.PAD_R).emit("and").store(PARK_RH if PARK else RHELD)
rr_ = p.label("pkr")                  # right instead of target is the running slow motion": in the run R
p.load(PARK_RH).store(RHELD)          # is slowed time and never the target; out of it, the lab's R)
p.load(FRUN).emit(f"jz {rr_}")
p.set(RHELD, 0)
p.mark(rr_)
p.emit("load 1").push(0xFFFF & ~((0 if L1 else spec.PAD_L) | spec.PAD_R | spec.PAD_SELECT))
p.emit("and").store(spec.REG_PAD)
# P37: R HELD ALONE CHOOSES (the player: "r shoulder alone held does
# selection of target and hit spot with dpad. same in slow motion" --
# and "not move when held during slow motion"). Read every frame of
# glass, so a press in slowed time is a press. R down: the NEAREST
# target in reach is taken (and again whenever the one he had is gone);
# then, with L up, Left and Right step to the next target round him
# that way, and Up and Down step the spot -- high, mid, low -- which
# STAYS where it is put. And with R alone the pad is only that: he
# does not walk or turn, whatever time is doing.
sel = p.label("select")
p.load(RHELD).push(0).emit("eq", "push 1", "xor")
p.emit("load 1").push(spec.PAD_L).emit("and").push(0).emit("eq", "and").store(PLANT)
p.load(RHELD).emit(f"jz {sel}_off")
for t_ in range(NE + 1):                  # each target: where, and in reach?
    tv = p.label("tv")
    p.set(int(TV) + t_, 0)
    if t_ < NE:
        e_ = ENEMY[t_]
        # P99: R TAKES, AND KEEPS, A BODY THAT IS DOWN AND NOT OUT. It took only one that stood, so the
        # body he had chosen was let go as it fell -- and what he does to one that lies (his heel, the gun
        # down into it) is for the one he has chosen. One that is OUT is let go, as it was.
        p.load(e_["st"]).emit(f"jz {tv}")
        p.push(0).load(e_["hp"]).emit("lt", f"jz {tv}")
        # P74 (his tape of P73: locked on one of the horde, it was NOT DRAWN three frames in four -- 35
        # seconds squared up to a body he could not see, a drawn one within six units most of that): R
        # takes, and steps to, only a body the frame drew
        p.load(int(YSEEN) + t_).emit(f"jz {tv}")
        xc_, zc_ = int(e_["pos"]), int(e_["pos"]) + 1
    else:
        item_exists(p).emit(f"jz {tv}")
        xc_, zc_ = int(KX), int(KZ)
    p.load(xc_).store(int(TPX) + t_).load(zc_).store(int(TPZ) + t_)
    p.load(xc_).load(PX).emit("sub").store(W["qx"]).load(zc_).load(PZ).emit("sub").store(W["qz"])
    for q_ in (W["qx"], W["qz"]):
        p.load(q_).emit("dup").push(0).emit("lt", f"jz {tv}_p{int(q_)}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{tv}_p{int(q_)}")
        p.push32(int(LOCK_RANGE * ONE)).emit("lt", f"jz {tv}")
    p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").store(int(TD) + t_)
    p.set(int(TV) + t_, 1)
    p.mark(tv)
# the one he has: still there? (and R only just down takes the nearest anew)
p.push(-1).load(TSEL).emit("lt", f"jz {sel}_near")
p.push(int(TV)).load(TSEL).emit("add", "loadi", f"jz {sel}_near")
p.load(RPREV).emit(f"jz {sel}_near")
p.emit("load 1").push(spec.PAD_L).emit("and", f"jz {sel}_pad", f"jmp {sel}_set")
p.mark(f"{sel}_pad")
# P74 (the player: "the up down targeting leaks into the other moves, it shouldnt"; his tape: of 22 times
# the spot stepped, 17 were Up or Down held for something else, a face button inside ten frames).
# P76 (the player: "tank targeting gives the head shot body shot leg shot choice. thats important" -- and
# his tapes: on P73, where it stepped on the press, he chose 25 times with no button near and it answered
# 17; on P74, where I made it a tap let go inside fourteen frames, he chose 9 times, HELD each three
# quarters of a second, and it answered NONE; P75 then made those holds a walk). THE SPOT STEPS ON THE
# PRESS, as he made it (P37) -- unless a face button is down or was inside ten frames (that Up or Down
# is the move's); and if a button comes inside ten frames with it still held, the step is taken back.
# P79 (the player, of P78: "I liked the walking back and forward when gun aiming in tank instead of planted.
# also the I try to select the target spot with up down but nothing happens then it gets locked in low. I
# should be able to see the laser move to the target"; his two minutes: 46 presses of Up or Down with R
# held, the spot answered 3 -- 27 of them had the GUN's button down or inside twelve frames, which P76
# counted as "a move's"; and in the tank his presses fall in two heaps, 8 to 22 frames and 29 to 159).
# Both, then (MY READING): Up or Down HELD walks him, as P75 had it; Up or Down TAPPED -- let go inside
# 22 frames -- steps the spot as it is let go, and the gun's laser goes there. The gun's button does not
# stand in the way; a fist's or the dodge's does (inside ten frames before, or while it is down).
# P80 (the player, of P79: "ohhhh now I remember yes it needs to be planted because that mode is essentially
# the smart targeting system. picking which enemy and which location to hit" -- and "should be immediate
# because the player will do quick choices"): R HELD ALONE IS THE TARGETING. He is planted; Left and Right
# pick the enemy; Up and Down pick the spot ON THE PRESS. With any button down it is not the targeting:
# the pad is that button's (and a fist's or the dodge's button inside six frames of a step, the pad still
# held, takes the step back: the two were one press).
# P81 (the player: "the up and down is only if the gun is pulled out in slow mo, and slowmo it should be
# planted too"; P37, his: "same in slow motion"): the GUN'S button is not "another move" -- with it held,
# in its slowed time, the pad is still the targeting's: the spot steps, the laser goes there, he stands.
st_ = p.label("spotstep")
p.emit("load 1").push(spec.PAD_A | spec.PAD_X | spec.PAD_Y).emit("and", f"jz {st_}_nf")
p.load(YSPD).emit(f"jz {st_}")
p.emit("load 1").push(spec.PAD_UP | spec.PAD_DOWN).emit("and", f"jz {st_}_k")
p.load(YSPN).store(SPOT)
p.mark(f"{st_}_k")
p.set(YSPD, 0).emit(f"jmp {st_}")
p.mark(f"{st_}_nf")
p.load(YSPD).emit(f"jz {st_}_new")
p.addi(YSPD, -1)
p.mark(f"{st_}_new")
fresh(spec.PAD_DOWN)
fresh(spec.PAD_UP)
p.emit("sub", "dup", f"jz {st_}_no")                           # ( +1 down, -1 up )
p.load(SPOT).store(YSPN)
p.load(SPOT).emit("add", "maxi 0", "mini 2").store(SPOT).set(YSPD, 6).emit(f"jmp {st_}")
p.mark(f"{st_}_no")
p.emit("drop")
p.mark(st_)
for bit_, d_ in (() if YARD else ((spec.PAD_UP, -1), (spec.PAD_DOWN, 1))):      # the spot: it steps, and stays
    sp_ = p.label("spot")
    fresh(bit_)
    p.emit(f"jz {sp_}")
    p.load(SPOT).push(d_).emit("add", "dup").push(0).emit("lt", f"jz {sp_}_a")
    p.emit("drop").push(0)
    p.mark(f"{sp_}_a")
    p.emit("dup").push(2).emit("swap", "lt", f"jz {sp_}_b")
    p.emit("drop").push(2)
    p.mark(f"{sp_}_b")
    p.store(SPOT)
    p.mark(sp_)
fresh(spec.PAD_LEFT)
fresh(spec.PAD_RIGHT)
p.emit("or", f"jz {sel}_set")
for t_ in range(NE + 1):                  # the next one round him: bearings first
    tb = p.label("tb")
    p.load(int(TV) + t_).emit(f"jz {tb}")
    p.load(int(TPX) + t_).load(PX).emit("sub").store(W["qx"])
    p.load(int(TPZ) + t_).load(PZ).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).store(int(TB) + t_)
    p.mark(tb)
# (ORDERED BY BEARING, THEN BY NUMBER: they come at him in a file, so
# two on one bearing is the common case -- and on bearing alone the
# second of a pair could never be reached. Left is the next key up,
# Right the same round backwards.)
p.push(int(TB)).load(TSEL).emit("add", "loadi").store(W["dg"])       # his own
# (P75, his tape of P74: 6 of 11 steps went to the side he pressed -- round the ring the next one LEFT of the
# leftmost is the rightmost. In the yard a step takes the next one on THAT side, half a turn at most; none: it stays)
p.push(4096 if YARD else 9000).store(W["dc"]).load(TSEL).store(W["k"])
fresh(spec.PAD_LEFT)
p.store(W["d2"])                          # (1: leftward -- a raised bearing)
for t_ in range(NE + 1):
    tc = p.label("tc")
    p.load(int(TV) + t_).emit(f"jz {tc}")
    p.load(TSEL).push(t_).emit("eq", f"jz {tc}_o", f"jmp {tc}")
    p.mark(f"{tc}_o")
    p.load(int(TB) + t_).load(W["dg"]).emit("sub")
    p.load(W["d2"]).emit(f"jz {tc}_r")
    p.push(1023).emit("and").push(8).emit("mul").push(t_).emit("add").load(TSEL).emit("sub")
    p.emit(f"jmp {tc}_w")
    p.mark(f"{tc}_r")
    p.push(0).emit("swap", "sub").push(1023).emit("and").push(8).emit("mul")
    p.load(TSEL).emit("add").push(t_).emit("sub")
    p.mark(f"{tc}_w")
    p.push(8191).emit("and")
    p.emit("dup").load(W["dc"]).emit("lt", f"jz {tc}_n")
    p.store(W["dc"]).set(W["k"], t_).emit(f"jmp {tc}")
    p.mark(f"{tc}_n")
    p.emit("drop")
    p.mark(tc)
p.load(W["k"]).store(TSEL)
p.emit(f"jmp {sel}_set")
p.mark(f"{sel}_near")                     # the nearest in reach, or none
p.set(TSEL, -1).push32(0x7FFFFFFF).store(W["dc"])
for t_ in range(NE + 1):
    tn_ = p.label("tn")
    p.load(int(TV) + t_).emit(f"jz {tn_}")
    p.load(int(TD) + t_).load(W["dc"]).emit("lt", f"jz {tn_}")
    p.load(int(TD) + t_).store(W["dc"]).set(TSEL, t_)
    p.mark(tn_)
p.mark(f"{sel}_set")
p.set(TOK, 0)
p.push(-1).load(TSEL).emit("lt", f"jz {sel}")
p.push(int(TPX)).load(TSEL).emit("add", "loadi").store(TGTX)
p.push(int(TPZ)).load(TSEL).emit("add", "loadi").store(TGTZ)
p.set(TOK, 1).emit(f"jmp {sel}")
p.mark(f"{sel}_off")
p.set(YSPD, 0)
p.set(TOK, 0)
p.mark(sel)
p.load(RHELD).store(RPREV)
# P33: ONE PRESS OF A IS ONE PRESS, WHATEVER TIME IS DOING. The jump
# read "A's first frame down" off a count the freeze holds at zero
# (so a press in a hitstop waits for the world): in slowed time that
# made every running frame of a held A its first -- one press was a
# jump AND a flip (a strafe jump went 4.1 units, not 3.1). The press
# is latched here, every frame of glass, and read once.
ah_ = p.label("ahold")
p.emit("load 1").push(spec.PAD_A).emit("and", f"jz {ah_}_u")
p.load(AHOLD).emit(f"jz {ah_}_e", f"jmp {ah_}_h")
p.mark(f"{ah_}_e")
p.set(APEND, 1)
p.mark(f"{ah_}_h")
p.addi(AHOLD, 1).emit(f"jmp {ah_}")
p.mark(f"{ah_}_u")
p.set(AHOLD, 0)
p.mark(ah_)
# P33: ANY OF THE FOUR HELD SLOWS TIME (the player: "what if gun and
# jump/evade also have the slow down"): a strike, the gun as it is
# held to its shot, a jump or a dodge ridden through.
knob(p, "hold").load(GT["carve"]).emit("lt")
knob(p, "hold").load(GT["special"]).emit("lt", "or")
knob(p, "hold").load(GT["shoot"]).emit("lt", "or")
knob(p, "hold").load(AHOLD).emit("lt", "or").store(SLOWON)
sw_ = p.label("pkslow")
p.load(FRUN).emit(f"jz {sw_}")
p.load(PARK_RH).store(SLOWON)
p.mark(sw_)
# P82 (the player: "it should always return to the neutral position after slow mo is exited, i think that
# would also solve the problem of the players torso being locked into the angle after your end firing"):
# the frame slowed time ends, the spot is the body's again -- and his waist, bent to the spot, comes up
sx_ = p.label("slowout")
p.load(SLOWON).emit(f"jz {sx_}_off")
p.set(YSLO, 1).emit(f"jmp {sx_}")
p.mark(f"{sx_}_off")
p.load(YSLO).emit(f"jz {sx_}")
p.set(YSLO, 0).set(SPOT, 1)
p.mark(sx_)
pk = p.label("pick")                          # (he bows to it -- the fold the
p.push(0).load(PICK).emit("lt", f"jz {pk}_up")   # body already has, part way -- and
p.addi(PICK, -1).set(LANDT, LAND_FOR // 2 + 1)   # comes back up; only ABOVE zero)
p.push(0).store(spec.REG_PAD)
knob(p, "bow").load(F["tilt"]).emit("sub", "shr 2").load(F["tilt"]).emit("add").store(F["tilt"])
p.emit(f"jmp {pk}")
p.mark(f"{pk}_up")
p.load(F["tilt"]).emit("dup").push(3).emit("add", "shr 2", "sub").store(F["tilt"])
p.mark(pk)
# P19: A DEMON SENT IS PLACED IN THE CITY. The mover lands a fresh demon at
# its place on the ring round the origin, a frame after it is asked for
# (SPN marks which); here it is moved to where he is. In a plaza, the same
# ring round the plaza's own centre -- at the first plaza that is nothing
# at all, the fight as it always was. In a street, down one of his node's
# streets (each demon tries its own first), two nodes on: coming in.
sp_ = p.label("spn")
_yc = len(P_GAME._out)
p.load(SPN).emit(f"jz {sp_}", )
city_node(p, PX, PZ)
p.load(CT["n"]).push(0).emit("lt", f"jz {sp_}_on")
p.set(SPN, 0).emit(f"jmp {sp_}")
p.mark(f"{sp_}_on")
p.load(CT["n"]).emit("shr 4", f"shl {TSH}").push32(int(OYA * ONE)).emit("swap", "sub")
p.store(CT["x"])                                   # the node's centre, zeta
p.load(CT["n"]).push(CS - 1).emit("and", f"shl {TSH}").push32(int(OXA * ONE))
p.emit("sub").store(CT["z"])
for d in range(3):
    sd = p.label("spd")
    p.load(SPN).push(1 << d).emit("and", f"jz {sd}")
    p.load(CT["w"]).push(0xAA).emit("and", f"jz {sd}_st")          # a plaza?
    # the plaza's centre: the corner its open sides share (E: +x, N: +y)
    # (its ring place a constant: a demon placed again was anywhere)
    p.load(CT["w"]).push(8).emit("and", f"jz {sd}_w")
    p.load(CT["z"]).push32(int(HT * ONE)).emit("add").emit(f"jmp {sd}_e")
    p.mark(f"{sd}_w")
    p.load(CT["z"]).push32(int(HT * ONE)).emit("sub")
    p.mark(f"{sd}_e")
    p.push32(RING[d][1]).emit("add").store(dslot(d, "z"))
    p.load(CT["w"]).push(2).emit("and", f"jz {sd}_s")
    p.load(CT["x"]).push32(int(HT * ONE)).emit("sub").emit(f"jmp {sd}_n")
    p.mark(f"{sd}_s")
    p.load(CT["x"]).push32(int(HT * ONE)).emit("add")
    p.mark(f"{sd}_n")
    p.push32(RING[d][0]).emit("add").store(dslot(d, "x"))
    p.emit(f"jmp {sd}_o")
    p.mark(f"{sd}_st")
    for t in range(4):
        # P20: TWO STREETS ON -- the tile is 16 now, so a demon comes from
        # the node past the next: on down the same street if it goes on,
        # else round its corner; at a dead end, the dead end
        k = (d + t) % 4
        dx, dy, _ = city.DIRS[k]
        p.load(CT["w"]).emit(f"shr {2 * k}").push(3).emit("and", f"jz {sd}_t{t}")
        p.load(CT["x"]).push32(int(-dy * TILE * ONE)).emit("add").store(dslot(d, "x"))
        p.load(CT["z"]).push32(int(dx * TILE * ONE)).emit("add").store(dslot(d, "z"))
        p.load(CT["n"]).push(CSTEP[k] + int(CMAP)).emit("add", "loadi").store(W["qy"])
        for j in (k, (k + 1) % 4, (k + 3) % 4):
            jx, jy, _ = city.DIRS[j]
            far = (12.0 if j == k else 8.0) + 1.0 * d
            nj = p.label("spj")
            p.load(W["qy"]).emit(f"shr {2 * j}").push(3).emit("and", f"jz {nj}")
            p.load(dslot(d, "x")).push32(int(-jy * far * ONE)).emit("add").store(dslot(d, "x"))
            p.load(dslot(d, "z")).push32(int(jx * far * ONE)).emit("add").store(dslot(d, "z"))
            p.emit(f"jmp {sd}_o")
            p.mark(nj)
        p.emit(f"jmp {sd}_o")
        p.mark(f"{sd}_t{t}")
    p.mark(f"{sd}_o")
    p.load(dslot(d, "x")).store(dslot(d, "ox"))
    p.load(dslot(d, "z")).store(dslot(d, "oz"))
    p.mark(sd)
p.set(SPN, 0)
p.mark(sp_)
del P_GAME._out[_yc:]                        # assembled): it is 0, and this is never entered
du_ = p.label("dusk")                            # P19: his district's dusk
city_node(p, PX, PZ)
p.load(CT["n"]).push(0).emit("lt", f"jz {du_}_on", f"jmp {du_}")
p.mark(f"{du_}_on")
p.load(CT["w"]).emit("shr 23").push(15).emit("and").push(int(DUSK)).emit("add", "loadi")
p.store(spec.FOG_RGB)
p.mark(du_)
du_ = p.label("labfog")
p.push32((PAL_FOG if PAL_NEON else 0x6A2420) if PALACE else 0xE6E6E2).store(spec.FOG_RGB)      # (P101: the palace's is the town's dusk)
# P22: THE LIGHT, each frame. The town's own dark is the light knob's
# level, a notch darker a district toward the core (to 3 of 32); what
# burns stays at full (DIF takes up what AMB gives away). The lanterns
# GUTTER: now and then, for two frames, a little less. And a FLASH --
# the gate unlocked, the key taken -- lifts the dark and lets it fall.
lt_ = p.label("light")
knob(p, "light").load(CT["w"]).emit("shr 23").push(15).emit("and", "sub")
p.emit("dup").push(3).emit("lt", f"jz {lt_}_a")
p.emit("drop").push(3)
p.mark(f"{lt_}_a")
p.load(LFLASH).emit("add", "dup").push(32).emit("swap", "lt", f"jz {lt_}_b")   # 32 < it
p.emit("drop").push(32)
p.mark(f"{lt_}_b")
p.emit("dup").store(spec.LIGHT_AMB)
p.push(33).emit("swap", "sub")                                # what is left, to the top
p.load(spec.REG_FRAME).emit("shr 1").push32(2654435761).emit("mul", "shr 24")
p.push(63).emit("and").push(2).emit("lt", f"jz {lt_}_g")      # the gutter
p.push(3).emit("sub")
p.mark(f"{lt_}_g")
p.store(spec.LIGHT_DIF)
p.load(LFLASH).emit(f"jz {lt_}")
p.addi(LFLASH, -1)
p.mark(lt_)
# THE AMBUSH: a district's horde wakes when he walks into its plaza
p.load(CT["w"]).push(0xAA).emit("and", f"jz {du_}")
p.load(CT["w"]).emit("shr 23").push(15).emit("and").load(LVL).emit("eq", f"jz {du_}")
p.mark(du_)
# THE JAB'S CONTEXT: the district's key within reach and ahead of him
# (1), or -- the key held -- its gate (2). The jab is then that, and
# only then: he is never turned or drawn to it.
kn = p.label("ctx")
p.set(KNEAR, 0)
p.load(LVL).push(len(GATES)).emit("lt", f"jz {kn}")          # (the last district: none)
p.load(KEY).emit(f"jz {kn}_k")
p.load(LVL).push(GT_N).emit("mul").push(int(GATE_T) + 4).emit("add", "dup", "loadi").store(KX)
p.push(1).emit("add", "loadi").store(KZ)
p.push32(int(3.9 ** 2 * ONE)).store(W["d2"]).emit(f"jmp {kn}_t")
p.mark(f"{kn}_k")
p.push(int(KEYPOS)).load(LVL).push(2).emit("mul", "add", "dup", "loadi").store(KX)
p.push(1).emit("add", "loadi").store(KZ)
p.push32(int(1.4 ** 2 * ONE)).store(W["d2"])
p.mark(f"{kn}_t")
p.load(KX).load(PX).emit("sub").store(W["qx"]).load(KZ).load(PZ).emit("sub").store(W["qz"])
# (NEAR ON EACH AXIS FIRST: a square of more than 181 units overflows the
# word and reads as a small one -- across town from the key, the jab
# would have picked it up. Found by a test that happened to stand there.)
for q_ in (W["qx"], W["qz"]):
    p.load(q_).emit("dup").push(0).emit("lt", f"jz {kn}_p{int(q_)}")
    p.push(0).emit("swap", "sub")
    p.mark(f"{kn}_p{int(q_)}")
    p.push32(8 * ONE).emit("lt", f"jz {kn}")
p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add")
p.load(W["d2"]).emit("lt", f"jz {kn}")                       # in reach
sin_of(p, 256)
p.load(W["qz"]).emit("mulq")
sin_of(p)
p.load(W["qx"]).emit("mulq", "sub")                          # fwd . to it
p.push(0).emit("swap", "lt", f"jz {kn}")                     # ahead
p.load(KEY).push(1).emit("add").store(KNEAR)
p.mark(kn)
# P13: a FRESH Start in the fight pages in the pause (its words over the end)
pa_ = p.label("pause")
held(spec.PAD_START)
p.emit(f"jz {pa_}")
p.load(PV).push(spec.PAD_START).emit("and", f"jz {pa_}_g", f"jmp {pa_}")
p.mark(f"{pa_}_g")
p.load(F["dead"]).emit(f"jz {pa_}_go", f"jmp {pa_}")
p.mark(f"{pa_}_go")
if FILM:
    p.set(PZT, 0)                                # (D1: the menu opens in the dark)
p.set(spec.DMA_SRC, int(END_PAUSE)).set(spec.DMA_DST, END_LO)
p.set(spec.DMA_LEN, B_END).set(spec.DMA_GO, 1)
p.set(spec.OVL_SRC, int(PAUSE_PROG)).set(spec.OVL_DST, 0)
page_len(p, "PAUSE")
p.set(spec.OVL_GO, 1)
p.mark(pa_)
PRVX, PRVZ = cart.var("ar_px"), cart.var("ar_pz")
p.load(AR["ox"]).store(PRVX).load(AR["oz"]).store(PRVZ)
p.load(PX).store(AR["ox"]).load(PZ).store(AR["oz"])     # where he stood
L = {k: p.label(k) for k in ("dead", "frozen", "free", "walk", "idle",
                             "motion", "anim", "pi", "pj", "pd", "iw",
                             "notap", "brk", "hook", "tapd", "nobuf", "busy",
                             "hurt", "launch", "turnd", "pm", "ph")}
# P18: FOCUS. Targeting, an attack held past a tap slows the world to a
# third until it is let go; a launcher that lands does it for a second.
# The slow is a FREEZE two frames in three -- his and theirs, the hitstop's
# own path -- so everything keeps its rhythm in the fight's time, and the
# buttons are read through it. f_skip is the phase: 0 runs, 1 and 2 hold.
fc = p.label("focus")
GEST = p.label("gest")                           # (the grammar, below)
p.load(F["slow"]).emit(f"jz {fc}_n", f"jmp {fc}_s")   # (counted in the fight's
p.mark(f"{fc}_n")                                     # time: on running frames)
# P30: A BUTTON HELD SLOWS TIME (the player: "each button can get held
# keeping the string, slowing time and releasing ... the slow motion
# gives time to think"). Past the hold knob's frames the fight -- his own
# blow too -- runs one frame in the slow knob's; let go, and it runs.
p.load(SLOWON).emit(f"jz {fc}_o")
p.mark(f"{fc}_s")
p.load(F["skip"]).push(1).emit("add", "dup")
(knob(p, "slow") if L2 else p.push(SLOW_EVERY)).emit("lt", f"jz {fc}_w")
p.store(F["skip"]).emit(f"jmp {fc}")
p.mark(f"{fc}_w")
p.emit("drop")
p.load(F["slow"]).emit(f"jz {fc}_o")
p.addi(F["slow"], -1)
p.mark(f"{fc}_o")
p.set(F["skip"], 0)
p.mark(fc)
p.load(F["dead"]).emit(f"jz {L['dead']}_no", f"jmp {L['dead']}")
p.mark(f"{L['dead']}_no")
p.load(F["skip"]).emit(f"jz {fc}_r")             # a held frame: listen, and hold
# P67 (the player: "the gun in slowmo only does 3 shot bursts"; his tape of P66: slowed, six rounds went in
# fifty frames and then 23 presses met an empty gun -- its 24 frames of reload were the fight's, 84 on the clock):
# the park's cylinder turns by the clock; slowed, it is full again in the same 0.4 seconds
prl = p.label("pkreload")
p.load(RLD).emit(f"jz {prl}")
p.addi(RLD, -1)
p.load(RLD).emit(f"jz {prl}_d", f"jmp {prl}")
p.mark(f"{prl}_d")
p.set(SHOTS, 0)
p.mark(prl)
# P69: ...and a held frame turns him too, if the run steered him on the fight's last frame
pht = p.label("pkheldturn")
p.load(PARK_TOK).load(F["sty"]).push(1).emit("eq", "and", f"jz {pht}")
park_turn(True)
p.mark(pht)
if HIS_TIME:
    # T3: HIS TIME (above, at HIS_TIME) -- a held frame, and he is running
    ht_ = p.label("histime")
    if FILM: # (not under his title film: the stretch plays as he played it)
        p.load(OLDF).emit(f"jz {ht_}_nf", f"jmp {ht_}")
        p.mark(f"{ht_}_nf")
    p.load(SLOWON).emit(f"jz {ht_}")
    p.load(F["sty"]).push(1).emit("eq", f"jz {ht_}")
    p.load(ANIM).push(5).emit("eq", f"jz {ht_}")
    p.load(F["hs"]).emit(f"jz {ht_}_go", f"jmp {ht_}")
    p.mark(f"{ht_}_go")
    for pos_, vel_ in ((PX, F["vx"]), (PZ, F["vz"])):
        p.load(pos_).load(vel_)
        knob(p, "run")
        p.emit("mulq").push(HIS_PACE).emit("mulq", "add").store(pos_)
    keep_in_arena(PX, PZ, AR["ox"], AR["oz"])
    p.load(F["spd"]).push(int(RUN_STRIDE * ONE)).emit("mulq").push(HIS_PACE).emit("mulq").load(F["ph"]).emit("add").store(F["ph"])
    p.mark(ht_)
if TIME_IMPACT:
    # T2 (the player: "the running gun should be faster in slow mo, i think the impact is slowing things down"; then
    # "how are these systems layered?"): IMPACT IS COUNTED IN THE GLASS'S TIME. The hitstop counted down only on the
    # fight's frames, so slowed (one in three) a ten-frame stop held the world thirty -- half a second for every round
    # that landed in a slowed run. A held frame now counts the stop down too.
    ti_ = p.label("timpact")
    if FILM:
        p.load(OLDF).emit(f"jz {ti_}_nf", f"jmp {ti_}")
        p.mark(f"{ti_}_nf")
    p.load(F["stop"]).emit(f"jz {ti_}")
    p.addi(F["stop"], -1)
    p.mark(ti_)
p.emit(f"call {GEST}")
p.set(GT["jump"], 0).emit(f"jmp {L['frozen']}")
p.mark(f"{fc}_r")
p.set(PARK_TOK, 0)
# P16: THE FREEZE STILL LISTENS. A landed blow stops the world for its
# hitstop, and until now it stopped the buttons too: on the first tape of
# real play (games/tnd/docs/TND-PORT.md, P16) a third of every press began inside a
# freeze -- 39 of 116 on the haymaker's own button -- and was simply lost.
# The grammar below is a subroutine now, run in the freeze as well: a press
# in the stop is buffered and thrown the moment the body is free (the
# buffer does not age while frozen). The jump is the one press that is not
# buffered -- it fires on its first held frame -- so its count is held at
# zero through the freeze and that frame comes when the world moves again.
# T1 (the player: "the freezing is starting to impact gameplay throughout not just from this, can you tune it down
# just a bit?"): THE WORLD'S STOP IS NEVER MORE THAN STOP_MOST frames -- its stops stack (a move's own, the last
# blow's six, the critical stance's six, the severity's); on his Z1 tape 13.7% of the fight was stopped, 1 stop in 4
# past ten frames, the longest 43. Not under his title film (the stretch plays as he played it)
STOP_MOST = 10
tc_ = p.label("stopcap")
if FILM:
    p.load(OLDF).emit(f"jz {tc_}_c", f"jmp {tc_}")
    p.mark(f"{tc_}_c")
p.load(F["stop"]).emit(f"mini {STOP_MOST}").store(F["stop"])
p.mark(tc_)
p.load(F["stop"]).emit(f"jz {L['frozen']}_no")
p.addi(F["stop"], -1).emit(f"call {GEST}")
p.set(GT["jump"], 0).emit(f"jmp {L['frozen']}")
p.mark(f"{L['frozen']}_no")
# P109: HIS UNTOUCHABLE FRAMES -- I_FR of them from the frame an evade begins (its frames rose) or he leaves the
# ground (his height was nothing a frame ago), on the world's clock (P112: here, where every frame the world moves comes -- a blow
# jumped round where it was)
if_ = p.label("iframes")
p.load(IFR).emit(f"jz {if_}_z")
p.addi(IFR, -1)
p.mark(f"{if_}_z")
p.load(IFE).load(F["evf"]).emit("lt", f"jz {if_}_e")          # (what it was < what it is)
p.set(IFR, I_FR)
p.mark(f"{if_}_e")
p.load(IFY).emit(f"jz {if_}_y", f"jmp {if_}_n")
p.mark(f"{if_}_y")
p.load(F["py"]).emit(f"jz {if_}_n")
p.set(IFR, I_FR)
p.mark(f"{if_}_n")
p.load(F["evf"]).store(IFE).load(F["py"]).store(IFY)
# P112: the fight's clock; and A JAB WHOSE LIVE FRAMES ARE OVER WITH NOTHING STRUCK ends the rhythm
p.addi(RHC, 1)
p.load(ANIM).push(2).emit("eq", f"jz {if_}_j")
p.load(F["mv"]).emit(f"jz {if_}_jj", f"jmp {if_}_j")
p.mark(f"{if_}_jj")
p.load(YCON).emit(f"jz {if_}_jm", f"jmp {if_}_j")
p.mark(f"{if_}_jm")
p.load(AF)
row(PMT, F["mv"], "endact")
p.push(2).emit("add", "eq", f"jz {if_}_j")
p.set(RHN, 0)
p.mark(f"{if_}_j")
# P34: THE GUN IS DRAWN WHILE B IS DOWN (the player: "next we work on the
# gunplay, make it feel more tactical too"). The shot is B's release, as
# ever -- but the five frames a shot took to come up after it are now
# spent while the button is held: a frame of draw for each frame down,
# and the shot starts that far in. Held five frames, it fires the frame
# after he lets go. (Let go, the gun comes down as it came up.)
gd_ = p.label("gundraw")
held(spec.PAD_B)
p.emit(f"jz {gd_}_u")
p.load(DRAW).push(DRAW_MAX).emit("lt", f"jz {gd_}")
p.addi(DRAW, 1).emit(f"jmp {gd_}")
p.mark(f"{gd_}_u")
p.load(DRAW).emit(f"jz {gd_}")
p.addi(DRAW, -1)
p.mark(gd_)
# P35: AIMING (the player, of P34 on glass: "just needs some fixing on
# the movement when in slow motion gun drawn"). On the tape he held B for
# up to eighteen seconds and tapped Left and Right to bring the sight
# round -- and each tap threw his body a quarter turn to that side of his
# steering (the pad was still the shot's way) while his steering crept a
# notch a frame under it. Now: B held PAST the hold knob, he is aiming.
# His steering comes round to where his body points (the boxer's cross
# too) -- once -- and from then the pad moves him as it does with no
# button down: Left and Right TURN him (finely: below), Up and Down walk
# him, and the shot goes where he faces. A direction with a FRESH B is
# still a shot that way.
# (the aim is taken up below, once this frame's buttons are read)
# P35: THE LOCK (the player: "do the targeting now too. right shoulder,
# use the item as the target" -- and, of P18, his own: "R = targeting:
# planted"). R held, the district's item in reach of it (the key; the
# key held, its gate), he squares up to it: his steering -- in the
# boxer, his cross -- comes round to its bearing and stays on it, his
# body with it. He is planted (the tank neither walks nor turns; the
# dodges and the boxer's steps are his, round it), and a blow or a
# shot goes AT it, whatever the pad says. Not in the run.
# P36: IN THE RUN TOO -- there the lock does not turn him (the run
# steers ROUND it, below); and his superman punch stops at the item.
lk3 = p.label("lock3")
p.load(RSHOT).emit(f"jz {lk3}_rs")
p.addi(RSHOT, -1)
p.mark(f"{lk3}_rs")
p.load(PARK_SPQ).emit(f"jz {lk3}_rj")
p.addi(PARK_SPQ, -1)
p.mark(f"{lk3}_rj")
p.set(LOCK, 0)
p.load(RHELD).emit(f"jz {lk3}_np")
p.emit("load 1").push(15).emit("and", f"jz {lk3}_np", f"jmp {lk3}_pd")
p.mark(f"{lk3}_np")                       # (no R, or no pad: the next circle is a new one)
p.set(RPAD, 0)
p.mark(f"{lk3}_pd")
p.load(RHELD).emit(f"jz {lk3}")
p.load(TOK).emit(f"jz {lk3}")
p.load(TGX).load(PX).emit("sub").store(W["qx"]).load(TGZ).load(PZ).emit("sub").store(W["qz"])
for q_ in (W["qx"], W["qz"]):
    p.load(q_).emit("dup").push(0).emit("lt", f"jz {lk3}_p{int(q_)}")
    p.push(0).emit("swap", "sub")
    p.mark(f"{lk3}_p{int(q_)}")
    p.push32(int(LOCK_RANGE * ONE)).emit("lt", f"jz {lk3}")
p.emit(f"call {L_YAW}")
p.load(F["brg"]).store(LBRG).set(LOCK, 1)
p.load(F["sty"]).push(1).emit("eq", f"jz {lk3}_sq", f"jmp {lk3}")
p.mark(f"{lk3}_sq")
p.set(TURNED, 0)
p.load(F["sty"]).push(2).emit("eq", f"jz {lk3}_t")
p.load(F["latch"]).store(YAW)
p.mark(f"{lk3}_t")
p.load(F["brg"]).store(W["head"]).push(LOCK_TURN).store(W["dg"]).emit(f"call {L_STEER}")
p.load(YAW).store(F["latch"])
p.mark(lk3)
# P42: THE LAB'S BODIES STAND -- "stationary for now" -- and what
# they do is ANSWER A BLOW: each has a speed along the floor and a
# rise, which a blow gives it by the move, the knobs and its weight
# (L_HITR), and which the floor's grip and its own fall take back; a
# wall stops it; held, it does not turn; else it turns to face him.
# Down, it lies DOWN_FOR frames and gets up where it lies. And WHO
# stands there is the knob's: turned, they are put back on their marks.

def yard_ai_emit():
    """P71: one body's part in the fight (see the tables) -- awake or not; free, telling, in a blow, dodging.
            ONE routine: YK is which body, YAB its record, YTB its size's row. (Written out a body each it was 2,900
            words and the cart 1,433 over its page: the bodies are rows, and so is this.)"""
    ya = L_YAI

    def ef(o_):
        p.load(YAB)
        if o_:
            p.push(o_).emit("add")
        p.emit("loadi")

    def es(o_):                                            # ( v -- )
        p.load(YAB)
        if o_:
            p.push(o_).emit("add")
        p.emit("storei")

    def af(a_):
        p.push(int(a_)).load(YK).emit("add", "loadi")

    def as_(a_):                                           # ( v -- )
        p.push(int(a_)).load(YK).emit("add", "storei")

    def aset(a_, v_):
        p.push(v_)
        as_(a_)

    def seen():                                            # ( -- 1|0) VI-1: body YK, seen by the glass
        if not GLASS_ON:
            af(YSEEN)
            return
        lb_ = p.label("glass")
        p.load(GLOLD)
        if FILM:
            p.load(OLDF).emit("or")
        p.emit(f"jz {lb_}_g")
        af(YSEEN)
        p.emit(f"jmp {lb_}")
        p.mark(f"{lb_}_g")
        af(YGS)
        p.mark(lb_)

    def tp(i_):
        p.load(YTB)
        if i_:
            p.push(i_).emit("add")
        p.emit("loadi")

    def step_and_keep():                                   # (YP: where it would be, where it was) -> its record
        keep_in_arena(YP, int(YP) + 1, int(YP) + 2, int(YP) + 3)
        for o_ in range(4):
            p.load(int(YP) + o_)
            es(o_)
    F_YAW, F_ST, F_STUN, F_FL, F_PH, F_WALK = 4, 5, 7, 8, 9, 11
    p.emit(f"jmp {ya}_over")
    p.mark(ya)
    aset(YTEL, 0)                                      # (P109: unlit, unless it is telling this frame)
    af(YSTT)                                           # (P115: stung, it is silver while the sting lasts)
    p.emit(f"jz {ya}_ns0")
    af(YSTT)
    p.push(1).emit("sub")
    as_(YSTT)
    p.push32(STING_WORD)
    as_(YTEL)
    p.mark(f"{ya}_ns0")
    # down, held, or in the air: out of it (and struck, awake)
    ef(F_ST)
    p.push(1).emit("eq", f"jz {ya}_off")
    ef(F_STUN)
    p.emit(f"jz {ya}_ns")
    aset(YAWK, 1)
    # P115 (the player: "The goal is to be able to resond to their attack with a quicker response, it
    # cancels out, leaving a silver sting"; asked, a blow that lands while they tell or wind up): STRUCK
    # WHILE IT TELLS, OR IN ITS BLOW'S WIND-UP (before the blow is live, and not after it has landed), IT IS
    # COUNTERED -- the string is lost as ever, and the sting: silver on the body and a silver burst on it,
    # the ring, and the meter paid for the counter as a way of its own.
    af(YACT)
    p.push(Y_TELL).emit("eq", f"jz {ya}_kc1", f"jmp {ya}_kct")
    p.mark(f"{ya}_kc1")
    af(YACT)
    p.push(Y_BLOW).emit("eq", f"jz {ya}_kcn")
    af(YHIT)
    p.emit(f"jz {ya}_kc2", f"jmp {ya}_kcn")
    p.mark(f"{ya}_kc2")
    af(YTM)
    p.push(int(PMT) + MR["start"])
    af(YSP)
    p.push(15).emit("and").push(NMR).emit("mul", "add", "loadi", "lt", f"jz {ya}_kcn")
    p.mark(f"{ya}_kct")
    aset(YSTT, STING_F)
    ef(0)
    p.store(int(SPK))
    af(EY)
    p.push(int(1.2 * ONE)).emit("add").store(int(SPK) + 1)
    ef(1)
    p.store(int(SPK) + 2)
    p.set(int(SPK) + 3, SPARK_FOR * 3).set(SPKM, SILVER_M).emit(f"call {L_RING}")
    p.push(0x200F).store(YWAY).set(YSV, STING_WORTH).emit(f"call {L_YPAY}")
    p.mark(f"{ya}_kcn")
    # P76 (the player: "tank targeting gives the head shot body shot leg shot choice. thats important. those
    # should have specfic effects on the enemy"): WHERE IT WAS STRUCK STAYS WITH IT. (A fist or a round already
    # takes more off the head and holds the legs longer.)
    #   the HEAD   DAZED three seconds and more: it slips nothing, its tell is twice as long, and it sways
    #   the BODY   WINDED: its next string is a second and a half off, and it has lost its side
    #   the LEGS   HOBBLED four seconds: half its pace -- and struck in the legs again meanwhile, it is DOWN
    af(YZP)
    p.emit(f"jz {ya}_off")
    aset(YZP, 0)
    p.load(HITZ).emit(f"jz {ya}_zh")
    p.load(HITZ).push(1).emit("eq", f"jz {ya}_zl")
    aset(YCD, 100)
    p.emit(f"jmp {ya}_off")
    p.mark(f"{ya}_zh")
    aset(YDZ, 200)
    p.emit(f"jmp {ya}_off")
    p.mark(f"{ya}_zl")
    af(YHB)
    p.emit(f"jz {ya}_zl1")
    p.push(2)
    es(F_ST)
    p.push(0)
    es(12)
    aset(YHB, 0)
    p.emit(f"jmp {ya}_off")
    p.mark(f"{ya}_zl1")
    aset(YHB, 260)
    p.emit(f"jmp {ya}_off")
    p.mark(f"{ya}_ns")
    af(EY)
    p.emit(f"jz {ya}_on")
    p.mark(f"{ya}_off")
    aset(YACT, Y_FREE)
    aset(YTM, 0)
    aset(YENG, 0)
    p.push(0)
    es(F_WALK)
    p.emit("ret")
    p.mark(f"{ya}_on")
    p.push(0)
    es(F_WALK)
    p.load(PX)
    ef(0)
    p.emit("sub").store(W["qx"]).load(PZ)
    ef(1)
    p.emit("sub").store(W["qz"])
    p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").store(YD2)
    p.load(YFIGHT).load(F["dead"]).push(0).emit("eq", "and", f"jz {ya}_sleep")
    p.load(YD2).push32(Y_AGGRO2).emit("lt", f"jz {ya}_a0")
    aset(YAWK, 1)
    p.mark(f"{ya}_a0")
    # P75 (his tape of P74: eleven minutes in the ring with the two of it -- the range's five, twelve units
    # off, slept through it and landed nothing): A FIGHT CALLS THE OTHERS. With anybody awake, he wakes what
    # is within sixteen units.
    p.load(YHOT).emit(f"jz {ya}_a1")
    p.load(YD2).push32(int(16.0 ** 2 * ONE)).emit("lt", f"jz {ya}_a1")
    aset(YAWK, 1)
    p.mark(f"{ya}_a1")
    p.push32(Y_LEASH2).load(YD2).emit("lt", f"jz {ya}_aw")
    p.mark(f"{ya}_sleep")
    aset(YAWK, 0)
    p.mark(f"{ya}_aw")
    for n_, arr_ in enumerate((YCD, YDZ, YHB)):
        af(arr_)
        p.emit(f"jz {ya}_c{n_}")
        af(arr_)
        p.push(1).emit("sub")
        as_(arr_)
        p.mark(f"{ya}_c{n_}")
    af(YDZ)                                                # (dazed, it sways: its lean thrown back every half second)
    p.push(31).emit("and").push(16).emit("eq", f"jz {ya}_sw")
    p.push(40).push(int(ETL)).load(YK).emit("add", "storei")
    p.mark(f"{ya}_sw")
    af(YENG)
    p.load(YSC).emit("or").store(YSC)
    af(YAWK)
    p.load(YHC).emit("or").store(YHC)
    af(YACT)
    p.store(YST)
    p.load(YST).emit(f"jz {ya}_free")
    p.load(YST).push(Y_TELL).emit("eq", f"jz {ya}_n1", f"jmp {ya}_tell")
    p.mark(f"{ya}_n1")
    p.load(YST).push(Y_BLOW).emit("eq", f"jz {ya}_dodge", f"jmp {ya}_blow")
    # FREE
    p.mark(f"{ya}_free")
    af(YAWK)
    p.load(CSTE).push(1).emit("xor", "and")
    p.emit(f"jz {ya}_home")
    # P74 (his tape of P73, ten minutes: the four of the horde landed 7 of 149 blows -- their places were at his
    # sides and behind, out of the shot, where a body neither is drawn nor begins -- and the double 94): THE
    # FIGHT HAS TURNS. Two SIDES before him (a tenth of a turn either way, in reach); a body ENGAGES -- takes a
    # side -- on its own frame of an eight-frame round, if it is ready, drawn, and a side is free; engaged, it
    # closes, tells and throws its string, and the string done (or it struck, or two and a half seconds without
    # a blow begun) it gives the side up. The others WAIT in an arc before him, three units out -- as many as
    # the frame's store can draw; past that, out wide, behind the shot, until there is room.
    af(YENG)
    p.emit(f"jz {ya}_try")
    af(YTM)
    p.push(1).emit("add", "dup")
    as_(YTM)
    p.push(150).emit("lt", f"jz {ya}_quit")
    seen()
    p.emit(f"jz {ya}_nodo")
    p.load(YD2).push32(Y_REACH2).emit("lt", f"jz {ya}_nodo")
    p.emit(f"call {L_YAW}")                                # (...and it has come round to its side: a sixteenth
    p.load(F["brg"]).push(512).emit("add").load(HEAD).emit("sub").push(512).emit("add").push(1023).emit("and")   # of a turn off his line)
    p.push(512).emit("sub", "abs").push(63).emit("swap", "lt", f"jz {ya}_nodo")
    frame_of(p).push(13).emit("mul").load(YK).push(5).emit("mul", "add", "shr 2").push(3).emit("and")
    tp(5)
    p.emit("add", "loadi")
    as_(YSP)
    aset(YACT, Y_TELL)
    aset(YTM, 0)
    p.emit("ret")
    p.mark(f"{ya}_quit")
    aset(YENG, 0)
    aset(YTM, 0)
    aset(YCD, 30)
    p.emit(f"jmp {ya}_nodo")
    p.mark(f"{ya}_try")
    af(YCD)
    p.emit(f"jz {ya}_rdy", f"jmp {ya}_nodo")
    p.mark(f"{ya}_rdy")
    af(YSEEN)                                              # (VI-1: a side is TAKEN as before -- the waiting stand
    p.emit(f"jz {ya}_nodo")                                # behind the two who fight, hidden by them; they step up)
    if SURGE_ON:                                           # (VI-4: in a surge, any frame)
        p.load(SRG).emit(f"jz {ya}_rnd", f"jmp {ya}_mine")
        p.mark(f"{ya}_rnd")
    frame_of(p).emit("shr 2").load(YK).emit("add").push(7).emit("and", f"jz {ya}_mine", f"jmp {ya}_nodo")
    p.mark(f"{ya}_mine")
    p.load(YSD).load(YSC).emit("or").store(YST)
    p.push(1).load(YST).push(1).emit("and", f"jz {ya}_side")                    # (side 1 free; else side 2, if it is)
    p.emit("drop").load(YST).push(2).emit("and", f"jz {ya}_s2", f"jmp {ya}_nodo")
    p.mark(f"{ya}_s2")
    p.push(2)
    p.mark(f"{ya}_side")
    p.emit("dup")
    as_(YENG)
    p.load(YSC).emit("or").store(YSC)
    aset(YTM, 0)
    p.mark(f"{ya}_nodo")
    tp(3)                                                  # (his swing's second frame, in reach of it: slipped)
    p.emit(f"jz {ya}_close")
    af(YDZ)                                                # (dazed, it slips nothing)
    p.emit(f"jz {ya}_nd", f"jmp {ya}_close")
    p.mark(f"{ya}_nd")
    p.load(ANIM).push(2).emit("eq").load(AF).push(2).emit("eq", "and", f"jz {ya}_close")
    p.load(YD2).push32(int(2.4 ** 2 * ONE)).emit("lt", f"jz {ya}_close")
    frame_of(p).push(29).emit("mul").load(YK).push(11).emit("mul", "add", "shr 1").push(255).emit("and")
    tp(3)
    p.emit("lt", f"jz {ya}_close")
    aset(YACT, Y_DODGE)
    aset(YTM, 0)
    p.emit("ret")
    # ITS PLACE, about the way he faces (the lens is behind him): engaged, its side, in reach; waiting, its own
    # bearing in the arc; no room in the frame's store for it, out wide
    p.mark(f"{ya}_close")
    af(YENG)
    p.emit("dup", f"jz {ya}_wait")
    p.push(200).emit("mul").push(300).emit("sub", "neg").push(int(Y_SIDE * ONE)).store(YRAD).emit(f"jmp {ya}_at")   # (1: +100, 2: -100)
    p.mark(f"{ya}_wait")
    p.emit("drop")
    af(YSEEN)
    p.load(YCF).push(TIER["horde"]["nf"])              # (P78: where it would wait, it is a far body)
    p.emit("add").push(spec.CM_FMAX - PLAYER_NF - 24 + 1).emit("lt", "or", f"jz {ya}_wide")
    p.push(int(YOF)).load(YK).emit("add", "loadi").push(int(Y_ARC * ONE)).store(YRAD).emit(f"jmp {ya}_at")
    p.mark(f"{ya}_wide")
    p.push(int(YOF) + len(ENEMY)).load(YK).emit("add", "loadi").push(int(Y_WIDE * ONE)).store(YRAD)
    p.mark(f"{ya}_at")
    p.load(HEAD).emit("add").store(YBR)
    sin_of(p, cell=YBR)
    p.load(YRAD).emit("mulq").load(PX).emit("swap", "sub")
    ef(0)
    p.emit("sub").store(W["qx"])
    sin_of(p, 256, cell=YBR)
    p.load(YRAD).emit("mulq").load(PZ).emit("add")
    ef(1)
    p.emit("sub").store(W["qz"]).emit(f"jmp {ya}_walk")
    p.mark(f"{ya}_home")                                   # asleep: back to its mark
    aset(YENG, 0)
    p.push(int(YMK)).load(YK).emit("shl 1", "add", "dup", "loadi")
    ef(0)
    p.emit("sub").store(W["qx"]).push(1).emit("add", "loadi")
    ef(1)
    p.emit("sub").store(W["qz"])
    p.mark(f"{ya}_walk")
    p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add")
    p.push(int(0.3 ** 2 * ONE)).emit("swap", "lt", f"jz {ya}_ret")              # (0.09 < how far: not there yet)
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).store(YBR)
    for o_ in (0, 1):
        ef(o_)
        p.store(int(YP) + 2 + o_)
    tp(0)
    af(YHB)                                                # (hobbled: half its pace)
    p.emit(f"jz {ya}_p1")
    p.emit("shr 1")
    p.mark(f"{ya}_p1")
    p.store(YRAD)
    # P116 (the player: "DMC3 chessboard. we have all the peices. but here we have ways of movement"; asked,
    # each rank moves its own way -- the ways mine to propose, his to judge): THE TYRANT GLIDES -- no stride,
    # in his guard, and twice the pace more than four units off; THE UNDERLINGS (the elite, the common) come
    # like KNIGHTS -- three units off and more, half a second across his line at half as much again, half a
    # second at him; THE PAWNS LURCH -- a step and a drag, faster and slower by turns. (Not while the start
    # screen plays his stretch: it is played by the rules it was played under.)
    p.load(OLDF).emit(f"jz {ya}_gk", f"jmp {ya}_gs") if FILM else p.emit(f"jmp {ya}_gk")
    p.mark(f"{ya}_gk")
    p.load(YK).push(ENEMY[-1]["k"]).emit("eq", f"jz {ya}_gu")
    p.push32(int(16 * ONE)).load(YD2).emit("lt", f"jz {ya}_gt")
    p.load(YRAD).emit("shl 1").store(YRAD)
    p.mark(f"{ya}_gt")
    p.set(YGL, 1).emit(f"jmp {ya}_gs")
    p.mark(f"{ya}_gu")
    p.load(YK).push(2).emit("lt", f"jz {ya}_gp")
    p.push32(int(9 * ONE)).load(YD2).emit("lt", f"jz {ya}_gs")
    frame_of(p).emit("shr 5").load(YK).emit("add").push(1).emit("and", f"jz {ya}_gs")
    frame_of(p).emit("shr 6").push(1).emit("and").push(512).emit("mul").push(256).emit("sub")   # (+256 or -256)
    p.load(YBR).emit("add").push(1023).emit("and").store(YBR)
    p.load(YRAD).emit("dup", "shr 1", "add").store(YRAD).emit(f"jmp {ya}_gs")
    p.mark(f"{ya}_gp")
    frame_of(p).load(YK).push(7).emit("mul", "add").push(31).emit("and").push(12).emit("lt", f"jz {ya}_gd")
    p.load(YRAD).emit("dup", "shr 1", "add").store(YRAD).emit(f"jmp {ya}_gs")   # (the step: half as much again)
    p.mark(f"{ya}_gd")
    p.load(YRAD).push(int(0.6 * ONE)).emit("mulq").store(YRAD)                 # (the drag)
    p.mark(f"{ya}_gs")
    if GLASS_ON:                                           # (VI-1: waiting, awake -- unseen it hurries, seen it eases)
        p.load(GLOLD)
        if FILM:
            p.load(OLDF).emit("or")
        p.emit(f"jz {ya}_vg", f"jmp {ya}_vn")
        p.mark(f"{ya}_vg")
        af(YENG)
        p.emit(f"jz {ya}_vw", f"jmp {ya}_vn")
        p.mark(f"{ya}_vw")
        af(YAWK)
        p.emit(f"jz {ya}_vn")
        if SURGE_ON:                                       # (VI-4: in a surge they come; held, the pressure rises)
            p.load(SRG).emit(f"jz {ya}_ps")
            p.load(YRAD).push(int(SURGE_PACE * ONE)).emit("mulq").store(YRAD).emit(f"jmp {ya}_vn")
            p.mark(f"{ya}_ps")
            af(YGV)
            p.push(1).emit("swap", "lt", f"jz {ya}_pn")    # (1 < its place: at the edge or in the middle)
            p.addi(PRS, 1)
            p.mark(f"{ya}_pn")
        if WATCH_ON:                                       # (VI-2: where on his glass)
            af(YGV)
            p.push(3).emit("eq", f"jz {ya}_v2")
            p.set(YRAD, 0).emit(f"jmp {ya}_vn")            # (in the middle of his view: it holds)
            p.mark(f"{ya}_v2")
            af(YGV)
            p.push(2).emit("eq", f"jz {ya}_v1")
            # (at the edge it LURKS: still, half in his sight. First built slipping sideways out of the glass:
            # measured, the slipped ones lost their turn to engage and hurried back in -- tells 42 -> 26)
            p.set(YRAD, 0).emit(f"jmp {ya}_vn")
            p.mark(f"{ya}_v1")
        seen()
        p.emit(f"jz {ya}_vu")
        p.load(YRAD).push(int(GLASS_SEEN_PACE * ONE)).emit("mulq").store(YRAD).emit(f"jmp {ya}_vn")
        p.mark(f"{ya}_vu")
        p.load(YRAD).push(int(GLASS_UNSEEN_PACE * ONE)).emit("mulq").store(YRAD)
        p.mark(f"{ya}_vn")
    sin_of(p, cell=YBR)
    p.load(YRAD).emit("mulq")
    ef(0)
    p.emit("swap", "sub").store(YP)
    sin_of(p, 256, cell=YBR)
    p.load(YRAD).emit("mulq")
    ef(1)
    p.emit("add").store(int(YP) + 1)
    step_and_keep()
    p.load(YGL).emit(f"jz {ya}_gw")
    p.set(YGL, 0).emit("ret")
    p.mark(f"{ya}_gw")
    ef(F_PH)
    p.load(YRAD).push(E_LEGS).emit("mul", "add")
    es(F_PH)
    p.push(1)
    es(F_WALK)
    p.mark(f"{ya}_ret")
    p.emit("ret")
    # TELLING: it blinks, and closes; then the string
    p.mark(f"{ya}_tell")
    af(YTM)
    p.push(1).emit("add", "dup").store(YTT)
    as_(YTM)
    p.load(YTT)
    tp(1)
    af(YDZ)                                                # (dazed, its tell is twice as long)
    p.emit(f"jz {ya}_t1")
    p.emit("shl 1")
    p.mark(f"{ya}_t1")
    # P109: THE TELL IS YELLOW, AND QUICKENS. r, its frames still to go: lit while r's bit is -- eight on,
    # eight off while 16 or more are left, four and four from 8, two and two at the last (bit 8, 4, 2)
    p.emit("over", "over", "swap", "sub", "dup").push(7).emit("swap", "lt", "shl 1").push(2).emit("add")
    p.emit("over").push(15).emit("swap", "lt", "shl 2", "add", "and", f"jz {ya}_tu")
    p.push32(TELL_WORD)                                # (P115: lit, the word its flags take)
    as_(YTEL)
    p.mark(f"{ya}_tu")
    p.emit("lt", f"jz {ya}_go", f"jmp {ya}_close")
    p.mark(f"{ya}_go")
    aset(YACT, Y_BLOW)
    aset(YTM, 0)
    aset(YHIT, 0)
    p.emit("ret")
    # A BLOW of its string
    p.mark(f"{ya}_blow")
    af(YTM)
    p.push(1).emit("add", "dup").store(YTT)
    as_(YTM)
    af(YSP)
    p.push(15).emit("and").store(YMV)
    af(YHIT)
    p.emit(f"jz {ya}_h0", f"jmp {ya}_adv")
    p.mark(f"{ya}_h0")
    p.load(YTT)
    row(PMT, YMV, "start")
    p.emit("lt", f"jz {ya}_h1", f"jmp {ya}_adv")
    p.mark(f"{ya}_h1")
    p.load(YTT)
    row(PMT, YMV, "endact")
    p.emit("lt", f"jz {ya}_adv")
    p.load(YD2).push(int(YR2)).load(YMV).emit("add", "loadi", "lt", f"jz {ya}_adv")
    p.emit(f"call {L_YAW}")
    p.load(F["brg"])
    ef(F_YAW)
    p.emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub", "abs")
    p.push(128).emit("lt", f"jz {ya}_adv")                 # (he is before it, an eighth of a turn either side)
    # P109: IN HIS UNTOUCHABLE FRAMES (a dodge's, a flip's, a roll's, or a jump's first) THE BLOW IS SLIPPED
    # -- and spent: it does not land on him as they end
    p.load(F["dead"]).emit(f"jz {ya}_ok", f"jmp {ya}_adv")
    p.mark(f"{ya}_ok")
    p.load(F["evf"]).load(IFR).emit("or", f"jz {ya}_hh")
    aset(YHIT, 1)
    p.emit(f"jmp {ya}_adv")
    p.mark(f"{ya}_hh")
    p.push(int(0.9 * ONE)).load(F["py"]).emit("lt", f"jz {ya}_dn3", f"jmp {ya}_adv")
    p.mark(f"{ya}_dn3")
    p.load(YPK).push(3).emit("eq", f"jz {ya}_see", f"jmp {ya}_adv")               # (down, and getting up: not struck)
    p.mark(f"{ya}_see")
    seen()                                                 # (nor by what the frame did not draw -- VI-1: show)
    p.emit(f"jz {ya}_adv")
    p.mark(f"{ya}_land")
    aset(YHIT, 1)
    p.push(int(YDM)).load(YMV).emit("add", "loadi")
    tp(4)
    p.emit("mulq").store(W["dmg"])
    p.load(PHP).load(W["dmg"]).emit("sub").store(PHP)
    # (P94: and it costs him the meter, as a demon's does: 45% kept, the combo and the last five gone)
    p.load(SY["pts"]).push(int(round(0.45 * ONE))).emit("mulq").store(SY["pts"])
    for i_ in range(3):                                    # (P126: each stance keeps 70%)
        p.load(int(MPT) + i_).push(int(0.7 * ONE)).emit("mulq").store(int(MPT) + i_)
    p.set(SY["combo"], 0).set(YLST, 0)
    for i_ in range(5):
        p.set(int(S_REC) + i_, 255)
    # P73 ("we have to make things feel epic and like damage is being done ... give weight to the hits and
    # reactions"): A BLOW OF THEIRS HAS THE MOVE'S WEIGHT ON HIM. The world stops for the move's own hitstop
    # (fourteen frames at most) and the lens shakes by it; he is SENT the way it faces by the move's own knock
    # (a jab an eighth of a unit, the haymaker a unit and a half); the burst and the blow's sound at his chest;
    # and by the move he is struck HIGH (the chin taken back), struck LOW (folded over it) -- sixteen frames
    # that are not his -- or TAKEN OFF HIS FEET: the haymaker puts him on his back, and he is a second getting
    # up (nothing lands on him meanwhile). An uppercut lifts him.
    p.push(int(YPR)).load(YMV).emit("add", "loadi").store(YPK).set(YPT, 0)
    row(PMT, YMV, "stop")
    p.emit(f"mini {Y_STOP_MOST}", "dup").store(F["stop"]).store(F["shake"])
    p.push(Y_HS).load(YPK).push(3).emit("eq", f"jz {ya}_hs")
    p.emit("drop").push(Y_DOWN_HS)
    p.mark(f"{ya}_hs")
    p.store(F["hs"])
    ef(F_YAW)
    p.store(YBR)
    sin_of(p, cell=YBR)
    row(PMT, YMV, "knock")
    p.emit("mulq").load(F["vx"]).emit("swap", "sub").store(F["vx"])
    sin_of(p, 256, cell=YBR)
    row(PMT, YMV, "knock")
    p.emit("mulq").load(F["vz"]).emit("add").store(F["vz"])
    p.push(4).load(YMV).emit("lt", f"jz {ya}_nl")                                 # (4 < the move: an uppercut)
    p.load(F["py"]).emit(f"jz {ya}_lf", f"jmp {ya}_nl")
    p.mark(f"{ya}_lf")
    p.set(F["py"], 1).set(F["pvy"], int(0.09 * ONE))
    p.mark(f"{ya}_nl")
    p.load(PX).store(int(SPK)).load(F["py"]).push(int(1.15 * ONE)).emit("add").store(int(SPK) + 1).load(PZ).store(int(SPK) + 2)
    p.set(int(SPK) + 3, SPARK_FOR).set(SPKM, HOT_M)
    p.set(SFX_T, 0).load(YPK).push(1).emit("eq").store(SFX_H)
    p.set(ANIM, 3).set(F["buf"], 0)
    p.push(0).load(PHP).emit("lt", f"jz {ya}_dn", f"jmp {ya}_adv")
    p.mark(f"{ya}_dn")
    p.set(F["dead"], 1).set(ANIM, 4).set(F["hs"], 0).set(YPK, 0)
    p.mark(f"{ya}_adv")
    p.load(YTT)
    row(PMT, YMV, "total")
    p.emit("lt", f"jz {ya}_nxt", "ret")
    p.mark(f"{ya}_nxt")
    af(YSP)
    p.emit("shr 4", "dup")
    as_(YSP)
    p.push(15).emit("and").push(15).emit("eq", f"jz {ya}_more")                 # (the string's end: its side is given up)
    aset(YACT, Y_FREE)
    aset(YENG, 0)
    aset(YTM, 0)
    tp(2)
    as_(YCD)
    p.emit("ret")
    p.mark(f"{ya}_more")
    aset(YTM, 0)
    aset(YHIT, 0)
    p.emit("ret")
    # A DODGE: away from him
    p.mark(f"{ya}_dodge")
    af(YTM)
    p.push(1).emit("add", "dup").store(YTT)
    as_(YTM)
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).store(YBR)
    for o_ in (0, 1):
        ef(o_)
        p.store(int(YP) + 2 + o_)
    sin_of(p, cell=YBR)
    p.push(Y_DODGE_V).emit("mulq")
    ef(0)
    p.emit("add").store(YP)
    sin_of(p, 256, cell=YBR)
    p.push(Y_DODGE_V).emit("mulq")
    ef(1)
    p.emit("swap", "sub").store(int(YP) + 1)
    step_and_keep()
    p.load(YTT).push(Y_DODGE_F).emit("lt", f"jz {ya}_de", "ret")
    p.mark(f"{ya}_de")
    aset(YACT, Y_FREE)
    aset(YTM, 0)
    aset(YCD, 14)
    p.emit("ret")
    p.mark(f"{ya}_over")

def yard_ai(e_):
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB).push(int(YTP) + YTPW * Y_TIERS.index(_ytier(e_))).store(YTB)
    p.emit(f"call {L_YAI}")

def yard_pose_emit():
    """P73: ( -- pose | -1 ) what the fight has a body doing, as a pose of its own bank (YK which body, YAB its
            record, YCBP its size's row of clips): DOWN (the fall, a pose a frame; lying; then up, a pose two frames,
            over its last 24), STRUCK (out to the clip's worst in three frames and held there while it is held; back
            over the last four), in a BLOW (the move's clip, by the blow's frame), SLIPPING; else -1: its guard, its walk"""
    yp = L_YPOSE

    def cb(i_):
        p.load(YCBP)
        if i_:
            p.push(i_).emit("add")
        p.emit("loadi")
    p.emit(f"jmp {yp}_over")
    p.mark(yp)
    p.load(YAB).push(5).emit("add", "loadi").push(2).emit("eq", f"jz {yp}_up")
    p.load(YAB).push(12).emit("add", "loadi").store(YTT)                           # (how long it has been down)
    def cbk(cols_, of_):
        """push where the clip named by this body's `of_` begins in its size's bank"""
        p.load(YCBP).push(int(cols_)).push(int(of_)).load(YK).emit("add", "loadi", "add", "loadi", "add", "loadi")
    p.load(YTT).push(DOWN_FOR - 24).emit("lt", f"jz {yp}_get")
    # P98: struck where it lies (its fall done), six poses of what that does to it
    p.push(int(YJOLT)).load(YK).emit("add", "loadi", f"jz {yp}_nj")
    p.push(int(YJOLT)).load(YK).emit("add", "loadi").push(1).emit("sub").push(int(YJOLT)).load(YK).emit("add", "storei")
    p.load(YTT).push(int(YF0)).load(YK).emit("add", "loadi", "sub").push(NPOSE["down"]).emit("lt", f"jz {yp}_dj", f"jmp {yp}_nj")
    p.mark(f"{yp}_dj")
    p.push(5).push(int(YJOLT)).load(YK).emit("add", "loadi", "sub")
    cbk(YJOLTC, YFALL)
    p.emit("add", "ret")
    p.mark(f"{yp}_nj")
    p.load(YTT).push(int(YF0)).load(YK).emit("add", "loadi", "sub", "maxi 0", f"mini {NPOSE['down'] - 1}")
    cbk(YFALLC, YFALL)
    p.emit("add", "ret")
    p.mark(f"{yp}_get")
    p.load(YTT).push(DOWN_FOR - 24).emit("sub", "shr 1", f"mini {NPOSE['getup'] - 1}")
    cbk(YRISEC, YFALL)
    p.emit("add", "ret")
    p.mark(f"{yp}_up")
    p.load(YAB).push(7).emit("add", "loadi", "dup").store(YTT).emit(f"jz {yp}_free")      # (held)
    p.push(4).load(YTT).emit("lt", f"jz {yp}_out")                                 # (4 < what is left: going out, held)
    p.push(int(YR0)).load(YK).emit("add", "loadi").load(YTT).emit("sub", "maxi 0", "mini 3", f"jmp {yp}_k")
    p.mark(f"{yp}_out")
    p.push(8).load(YTT).emit("sub")
    p.mark(f"{yp}_k")
    cbk(YHURTC, YRK)
    p.emit("add", "ret")
    p.mark(f"{yp}_free")
    p.push(int(YACT)).load(YK).emit("add", "loadi").store(YTT)
    p.load(YTT).push(Y_BLOW).emit("eq", f"jz {yp}_nb")
    if EPOSE:
        # G1: the blow's pose -- from its wind-up, held at its contact, its recovery caught up
        EPM, EPT, EPK, EPU = (cart.var("epose_" + k_) for k_ in ("mv", "t", "peak", "u"))
        EPW = cart.data(Table([int(r_[MR["start"]]) * 2 // 3 for r_ in _pm]), "epose_wind", borrow="auto")
        p.push(int(YSP)).load(YK).emit("add", "loadi").push(15).emit("and").store(EPM)
        p.push(int(YTM)).load(YK).emit("add", "loadi").store(EPT)
        p.load(EPT)
        row(PMT, EPM, "start")
        p.emit("lt", f"jz {yp}_ea")
        p.load(EPT).push(int(EPW)).load(EPM).emit("add", "loadi", "lt", f"jz {yp}_ek")   # (before its wind-up's pose: that)
        p.push(int(EPW)).load(EPM).emit("add", "loadi").store(EPT)
        p.emit(f"jmp {yp}_ek")
        p.mark(f"{yp}_ea")
        row(PMT, EPM, "endact")
        p.push(1).emit("sub").store(EPK)                                             # (its last live frame)
        p.load(EPT).load(EPK).emit("sub").push(1 + EPOSE_HOLD).emit("sub", "shl 1", "maxi 0").load(EPK).emit("add").store(EPU)
        p.load(EPU).load(EPT).emit("lt", f"jz {yp}_ek")
        p.load(EPU).store(EPT)
        p.mark(f"{yp}_ek")
        p.load(YCBP).load(EPM).emit("add", "loadi").load(EPT).emit("add", "ret")
    else:
        p.load(YCBP).push(int(YSP)).load(YK).emit("add", "loadi").push(15).emit("and", "add", "loadi")
        p.push(int(YTM)).load(YK).emit("add", "loadi", "add", "ret")
    p.mark(f"{yp}_nb")
    if EPOSE:
        # G1: the tell's pose -- into the wind-up of the move it is about to throw, a pose two frames
        p.load(YTT).push(Y_TELL).emit("eq", f"jz {yp}_nt")
        p.push(int(YSP)).load(YK).emit("add", "loadi").push(15).emit("and").store(EPM)
        p.push(int(YTM)).load(YK).emit("add", "loadi", "shr 1").store(EPT)
        p.push(int(EPW)).load(EPM).emit("add", "loadi").load(EPT).emit("lt", f"jz {yp}_tk")
        p.push(int(EPW)).load(EPM).emit("add", "loadi").store(EPT)
        p.mark(f"{yp}_tk")
        p.load(YCBP).load(EPM).emit("add", "loadi").load(EPT).emit("add", "ret")
        p.mark(f"{yp}_nt")
    p.load(YTT).push(Y_DODGE).emit("eq", f"jz {yp}_no")
    cb(Y_DODGE_MV)
    p.push(int(YTM)).load(YK).emit("add", "loadi", "add", "ret")
    p.mark(f"{yp}_no")
    p.push(-1).emit("ret")
    p.mark(f"{yp}_over")

def yard_pose(e_):
    """( its guard's or its walk's pose -- its pose )"""
    yq = p.label("ypq")
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB).push(int(YCB) + YCBW * Y_TIERS.index(_ytier(e_))).store(YCBP)
    p.emit(f"call {L_YPOSE}", "dup").push(0).emit("lt", f"jz {yq}")                # (it < 0: as it was)
    p.emit("drop", f"jmp {yq}_d")
    p.mark(yq)
    p.emit("swap", "drop")
    p.mark(f"{yq}_d")
assert NPOSE["hurt_hi"] == NPOSE["hurt_lo"] == 8 and base["hurt_lo"] == base["hurt_hi"] + 8
yard_ai_emit()
yard_pose_emit()
# P94 (the player: "the goal lf the game is to keep a high combat rank, and like DMC you have to be stylish
# and not stick with one way of dealing with enemies. think like in bJJ you are thinking ok, from here what
# is my next move" -- and of his three styles: "they are supposed to feel like they can be interchangable
# in importance"). THE GAME HAS THAT METER (P5: combat.Style -- a landed blow pays its move's style x the
# VARIETY of it, 1, 0.6, 0.4, 0.25 as it recurs in the last five, x the combo; a blow taken keeps 45%; it
# cools when nothing lands; D to SSS) AND IN THE YARD NOTHING PAID IT: on his tapes it never moved.
# Here it is paid, and what recurs is not the MOVE but the WAY:
#   a fist's      its style (tank, boxer), the part it met (head, body, legs), the move
#   the run's     the dive, the slide, the handspring, the slam, the lance -- each its own
#   the gun's     its style, the part, charged or not, fired from the air or not
# -- so the same hook is three ways by where it lands and two by where he stands, and a magazine into one
# body's middle is one. And THE LINK: a blow from another STYLE than the last paid one's pays half as much
# again -- "from here, what is my next move".
def yard_pay_emit(g_):
    yp = "ypay_rt"
    g_.emit(f"jmp {yp}_over")                  # (a routine: the frame goes round it)
    g_.mark(L_YPAY)
    g_.set(SY["cnt"], 0)
    for i_ in range(5):
        g_.load(int(S_REC) + i_).load(YWAY).emit("eq").load(SY["cnt"]).emit("add").store(SY["cnt"])
    # THE SAME WAY AGAIN PAYS LESS, AND THEN NOTHING: 1, 0.6, 0.2 -- and a way already three times in his
    # last five pays nothing and holds nothing up: no points, no combo, and the meter goes on cooling as if
    # nothing had landed (it is remembered, so it stays spent until he has done other things). The
    # archive's floor was a quarter, with the combo a half: MEASURED on his 47 minutes of P83, one way --
    # 116 rounds of the run's into a body's middle, of 131 blows -- took that meter to SSS.
    g_.set(YRF, 0)
    g_.load(SY["cnt"]).push(3).emit("lt", f"jz {yp}_r0")
    g_.push(int(S_MULTY)).load(SY["cnt"]).emit("add", "loadi").store(YRF)           # (20, 12, 4 of 20)
    g_.mark(f"{yp}_r0")
    # P112 (the player: "jab spams and gun spams should be valued based on dealing out damage at a rhythm
    # without missing or not landing a hit" -- and, asked what a rhythm is: his own steady tempo). A JAB
    # (any stance, any part) or A ROUND (any stance, charged or not) that lands in TEMPO -- the same kind as
    # the last, its gap from the last within a fifth and four frames of the gap before (the world's frames:
    # a hitstop is not his), and inside a second and a half -- adds one to the run; else a run begins. One
    # that misses (below) ends it. Paid 4 of 20 for each in the run, to 24 at the sixth: the spent rule's
    # pay, or the run's, whichever is more.
    g_.load(YWAY).push(0x1000).emit("and", f"jz {yp}_rj")
    g_.push(2).emit(f"jmp {yp}_rk")
    g_.mark(f"{yp}_rj")
    g_.load(YWAY).push(15).emit("and", f"jz {yp}_rjj", f"jmp {yp}_rd")
    g_.mark(f"{yp}_rjj")
    g_.push(1)
    g_.mark(f"{yp}_rk")
    g_.store(RHX)
    g_.load(RHC).load(RHT).emit("sub").store(RHD)
    g_.load(RHX).load(RHK).emit("eq", f"jz {yp}_rn")
    g_.load(RHN).emit(f"jz {yp}_rn")
    g_.push(90).load(RHD).emit("lt", f"jz {yp}_r1", f"jmp {yp}_rn")              # (90 < the gap: too long)
    g_.mark(f"{yp}_r1")
    g_.load(RHN).push(1).emit("eq", f"jz {yp}_rt", f"jmp {yp}_rm")               # (the second sets the tempo)
    g_.mark(f"{yp}_rt")
    g_.load(RHD).load(RHG).emit("sub", "abs").load(RHG).push(int(ONE // 5)).emit("mulq").push(4).emit("add")
    g_.emit("swap", "lt", f"jz {yp}_rm", f"jmp {yp}_rn")                         # (out of tempo: a fifth and 4 < it)
    g_.mark(f"{yp}_rm")
    g_.addi(RHN, 1).emit(f"jmp {yp}_rs")
    g_.mark(f"{yp}_rn")
    g_.set(RHN, 1)
    g_.mark(f"{yp}_rs")
    g_.load(RHX).store(RHK).load(RHD).store(RHG).load(RHC).store(RHT)
    g_.load(RHN).emit("mini 6", "shl 2", "dup").load(YRF).emit("lt", f"jz {yp}_ru")
    g_.emit("drop", f"jmp {yp}_rd")
    g_.mark(f"{yp}_ru")
    g_.store(YRF)
    g_.mark(f"{yp}_rd")
    g_.load(YRF).emit(f"jz {yp}_spent")
    g_.load(YRF)
    g_.load(YSV).emit("mul")
    g_.load(SY["combo"]).emit("mini 20").push(20).emit("add", "mul").push(int(round(ONE / 25))).emit("mulq")   # (x16/400)
    g_.store(YPV)
    # (the style a way is of: tank, run, boxer -- and TARGETING is the tank's own: R held is no change of style)
    g_.load(YWAY).emit("shr 8").push(3).emit("and", "dup").push(SQ_TARGET).emit("eq").push(SQ_TARGET).emit("mul", "sub")
    g_.push(1).emit("add").store(YPS)
    g_.load(YPS).load(YLST).emit("eq", f"jz {yp}_lk", f"jmp {yp}_add")
    g_.mark(f"{yp}_lk")
    g_.load(YLST).emit(f"jz {yp}_set")                                             # (the first: nothing to link from)
    g_.load(YPV).emit("dup", "shr 1", "add").store(YPV)
    g_.mark(f"{yp}_set")
    g_.load(YPS).store(YLST)
    g_.mark(f"{yp}_add")
    g_.load(SY["pts"]).load(YPV).emit("add").store(SY["pts"])
    if BEST:                                   # (what this floor has paid: the film is the floor that paid most)
        g_.load(BGA).load(YPV).emit("add").store(BGA)
    g_.push(int(MPT) - 1).load(YPS).emit("add", "dup", "loadi").load(YPV).emit("add", f"mini {M_CAP}", "swap", "storei")
    g_.addi(SY["combo"], 1).set(SY["idle"], 0)
    g_.emit(f"jmp {yp}_rec")
    g_.mark(f"{yp}_spent")
    g_.set(YPV, 0)
    g_.mark(f"{yp}_rec")
    if HUDPL:                                  # (P128: the way's line, queued for the feed: its kind, his stance,
        #                                         its ink -- 0 paid, 1 spent, 2 from the critical stance)
        g_.load(YWAY).emit("shr 8").push(3).emit("and", "dup").push(SQ_TARGET).emit("eq").push(SQ_TARGET).emit("mul", "sub").store(YRF)
        g_.load(YPV).emit(f"jz {yp}_cs")
        g_.load(YRF).push(1).emit("add").load(CRITM).emit("eq").push(2).emit("mul", f"jmp {yp}_ci")
        g_.mark(f"{yp}_cs")
        g_.push(1)
        g_.mark(f"{yp}_ci")
        g_.push(3).emit("mul").load(YRF).emit("add").push(_hp.CELL_N).emit("mul")
        g_.load(YWAY).emit("dup").push(0x1000).emit("and", f"jz {yp}_cf")
        g_.push(3).emit("and").push(16).emit("add", f"jmp {yp}_ck")                   # (a round: 16 + its kind)
        g_.mark(f"{yp}_cf")
        if KIN_WORDS:                          # (K1: the boxer's fist in the air is a KICK)
            g_.emit("dup").push(0x4000).emit("and", f"jz {yp}_cg")
            g_.emit("drop").push(20).emit(f"jmp {yp}_ck")
            g_.mark(f"{yp}_cg")
        if KIN_FLY:                            # (K3: a body met by a wall or by another: CRASH)
            g_.emit("dup").push(0x8000).emit("and", f"jz {yp}_ch")
            g_.emit("drop").push(21).emit(f"jmp {yp}_ck")
            g_.mark(f"{yp}_ch")
        g_.push(15).emit("and")
        g_.mark(f"{yp}_ck")
        g_.emit("add").push(int(CSQ)).load(CSH).push(_hp.COL_N - 1).emit("and", "add", "storei")
        g_.addi(CSH, 1)
    g_.load(YWAY).push(int(S_REC)).load(SY["rp"]).emit("add", "storei")
    g_.addi(SY["rp"], 1)
    g_.load(SY["rp"]).push(5).emit("eq", f"jz {yp}_r")
    g_.set(SY["rp"], 0)
    g_.mark(f"{yp}_r")
    g_.emit("ret")
    # THE WAY OF A FIST, or of the run's body, on a body (HITZ: the part it met): then paid
    # -- ONE BLOW, ONE WAY: a blow that strikes three bodies (P83) is paid for each as it was for the first,
    # and remembered once (it is one move he made, not three)
    g_.mark(L_YWF)
    g_.load(YCON).emit("dup").push(1).emit("sub", "and", f"jz {yp}_w1")
    g_.load(YPB).emit(f"jz {yp}_w0")                                              # (a spent way's: nothing)
    g_.load(SY["pts"]).load(YPB).emit("add").store(SY["pts"])
    g_.push(int(MPT) - 1).load(YLST).emit("add", "dup", "loadi").load(YPB).emit("add", f"mini {M_CAP}", "swap", "storei")
    g_.addi(SY["combo"], 1).set(SY["idle"], 0)
    g_.mark(f"{yp}_w0")
    g_.emit("ret")
    g_.mark(f"{yp}_w1")
    g_.load(PARK_SPQ).emit(f"jz {yp}_wf")
    g_.load(YBX).emit(f"jz {yp}_wb")
    g_.load(YBX).push(BURST_SLAM).emit("eq").push(11).emit("add", f"jmp {yp}_wk")          # (11 the handspring, 12 the slam)
    g_.mark(f"{yp}_wb")
    g_.load(ANIM).push(7).emit("eq", f"jz {yp}_wd")
    g_.load(YLSL).emit("mini 1").push(3).emit("mul").push(10).emit("add", f"jmp {yp}_wk")   # (10 the slide, 13 the lance's)
    g_.mark(f"{yp}_wd")
    g_.push(9)                                                                             # (the dive)
    g_.mark(f"{yp}_wk")
    g_.emit("dup").push(9).emit("sub").push(int(YSVT)).emit("add", "loadi").store(YSV)
    g_.push(0x100).emit("or").store(YWAY).emit(f"jmp {yp}_wt")
    g_.mark(f"{yp}_wf")
    g_.load(F["sty"]).emit("shl 8").load(HITZ).emit("shl 4", "or").load(F["mv"]).emit("or")
    if KIN_WORDS:                              # (K1: ...a way of its own, as a round from the air is)
        g_.load(F["sty"]).push(2).emit("eq").push(0).load(F["py"]).emit("lt", "and", f"jz {yp}_wa")
        g_.push(0x4000).emit("or")
        g_.mark(f"{yp}_wa")
    g_.store(YWAY)
    g_.push(int(PMT)).load(F["mv"]).push(NMR).emit("mul", "add").push(MR["style"]).emit("add", "loadi").store(YSV)
    g_.mark(f"{yp}_wt")
    g_.emit(f"call {L_YPAY}")
    g_.load(YPV).store(YPB)
    g_.emit("ret")
    # THE WAY OF A ROUND on a body: his style, the part, charged or not (YCH), from the air or not; 12, charged 40
    g_.mark(L_YWR)
    g_.load(F["sty"]).emit("shl 8").load(HITZ).emit("shl 4", "or").load(YCH).emit("or")
    g_.load(F["py"]).emit(f"jz {yp}_wg")
    g_.push(2).emit("or")
    g_.mark(f"{yp}_wg")
    g_.push(0x1000).emit("or").store(YWAY)
    g_.load(YCH).push(28).emit("mul").push(12).emit("add").store(YSV)
    g_.emit(f"jmp {L_YPAY}")
    # P126 (the player: "as you get more SSS then there more damage output, and each level has a critical
    # mode that if used will land vicious damage"): ( -- ) w_dmg, what a blow of his takes off a body, x1,
    # x1.5, x2, x3 for none, one, two, all three of his stances at SSS (rounded up); and from the floor's
    # critical stance x2.5 more -- the world held six frames longer for it, the lens thrown
    g_.mark(L_DMGX)
    if KIN_SWEEP:
        g_.load(YFKA).load(F["mv"]).push(PMN.index("special")).emit("eq", "and", f"jz {yp}_ksw")
        g_.set(W["dmg"], SWEEP_DMG)
        g_.mark(f"{yp}_ksw")
    g_.push(int(DMGX_T)).load(NSSS).emit("add", "loadi").load(W["dmg"]).emit("mul").push(3).emit("add", "shr 2").store(W["dmg"])
    # (V1: what it takes off -- 2, 4, 7, 12 each a step -- an execution two more, his rank's step)
    g_.push(0)
    for t_ in (1, 3, 6, 11):
        g_.push(t_).load(W["dmg"]).emit("lt", "add")
    g_.load(YEX).push(2).emit("mul", "add").load(SY["rank"]).emit("shr 1", "add").push(1).emit("sub").store(YSEV)
    g_.load(F["sty"]).emit("dup").push(SQ_TARGET).emit("eq").push(SQ_TARGET).emit("mul", "sub").push(1).emit("add")
    g_.load(CRITM).emit("eq", f"jz {yp}_nc")
    g_.load(W["dmg"]).push(5).emit("mul").push(1).emit("add", "shr 1").store(W["dmg"])
    g_.load(F["stop"]).push(6).emit("add").store(F["stop"]).set(F["shake"], 16).set(SPKM, GORE_M)
    g_.addi(YSEV, 1)
    g_.mark(f"{yp}_nc")
    g_.load(YSEV).emit("maxi 0", "mini 5").store(YSEV)
    if FILM:                                   # (under his title film: none -- the stretch plays as he played it)
        g_.load(OLDF).emit(f"jz {yp}_sf")
        g_.set(YSEV, 0)
        g_.mark(f"{yp}_sf")
    g_.push(int(SEV_STOP)).load(YSEV).emit("add", "loadi").load(F["stop"]).emit("add").store(F["stop"])
    g_.push(int(SEV_SHK)).load(YSEV).emit("add", "loadi").emit("dup").load(F["shake"]).emit("swap", "lt", f"jz {yp}_sk")   # (shake < its)
    g_.store(F["shake"]).emit(f"jmp {yp}_sg")
    g_.mark(f"{yp}_sk")
    g_.emit("drop")
    g_.mark(f"{yp}_sg")
    g_.push(1).load(YSEV).emit("lt", f"jz {yp}_sx")
    g_.set(SPKM, GORE_M)
    g_.mark(f"{yp}_sx")
    g_.push(2).load(YSEV).emit("lt", f"jz {yp}_sn")                    # (B2: a 3 or more is HEARD to weigh)
    g_.load(YSND).push(1).emit("or").store(YSND)
    g_.mark(f"{yp}_sn")
    g_.emit("ret")
    # V2: ( -- ) THE RUPTURE: the body YAB (YK which), if a blow of 3 or more has just finished it
    g_.mark(L_RUPT)
    g_.load(YAB).push(6).emit("add", "loadi").push(1).emit("lt", f"jz {yp}_rx")
    g_.push(2).load(YSEV).emit("lt", f"jz {yp}_rx")
    g_.load(YAB).push(5).emit("add", "loadi", f"jz {yp}_rx")
    g_.push(0).load(YAB).push(5).emit("add", "storei")                   # (gone, as P100's out is at its end)
    g_.push(0).push(int(YOUT)).load(YK).emit("add", "storei")
    for c_, pc_, dc_ in ((0, PX, FDX), (1, PZ, FDZ)):                    # (thrown on from him: an eighth of the
        g_.load(YAB).push(c_).emit("add", "loadi").load(pc_).emit("sub")  #  way between, no more than 0.22)
        g_.push(int(0.125 * ONE)).emit("mulq", f"maxi {-int(0.22 * ONE)}", f"mini {int(0.22 * ONE)}").store(dc_)
    g_.load(YAB).store(STB)                                               # (the wall's blow comes here too)
    g_.emit(f"call {L_STAIN}_w", f"call {L_STAIN}_w")                     # (B1: and two more stains of it)
    g_.load(YSND).push(2).emit("or").store(YSND)                          # (B2: and it is heard to tear)
    g_.load(YSEV).emit("shl 1").push(3).emit("sub").store(FRI)            # (3, 5, 7)
    g_.mark(f"{yp}_rl")
    g_.load(FRH).push(FR_W).emit("mul").push(int(FRP_)).emit("add").store(FRQ)
    g_.load(FRH).push(1).emit("add").push(FR_N - 1).emit("and").store(FRH)
    g_.load(FRI).load(spec.REG_FRAME).emit("add").push(FR_N - 1).emit("and").push(3).emit("mul").push(int(FR_SP)).emit("add").store(FRS)
    g_.load(YAB).emit("loadi").load(FRQ).emit("storei")
    g_.push(int(0.9 * ONE)).load(FRQ).push(1).emit("add", "storei")
    g_.load(YAB).push(1).emit("add", "loadi").load(FRQ).push(2).emit("add", "storei")
    for k_, d_ in ((0, FDX), (1, None), (2, FDZ)):
        g_.load(FRS).push(k_).emit("add", "loadi")
        if d_ is not None:
            g_.load(d_).emit("add")
        g_.load(FRQ).push(3 + k_).emit("add", "storei")
    g_.load(FRI).push(137).emit("mul").load(FRQ).push(6).emit("add", "storei")
    g_.push(1).load(FRQ).push(7).emit("add", "storei")
    g_.addi(FRI, -1).load(FRI).emit(f"jz {yp}_rx", f"jmp {yp}_rl")
    g_.mark(f"{yp}_rx")
    g_.emit("ret")
    # B1: ( -- ) A STAIN under the body at STB, if the blow just dealt was a 2 or more
    g_.mark(L_STAIN)
    g_.push(1).load(YSEV).emit("lt", f"jz {yp}_tx")
    g_.emit(f"call {L_STAIN}_w")
    g_.mark(f"{yp}_tx")
    g_.emit("ret")
    g_.mark(f"{L_STAIN}_w")                                               # (one, a little off where he stood)
    g_.load(STH).emit("shl 1").push(int(STN_)).emit("add").store(STQ)
    for k_, (a_, b_) in enumerate(((53, 37), (29, 11))):
        g_.load(STH).push(a_).emit("mul").load(spec.REG_FRAME).push(b_).emit("mul", "add").push(63).emit("and")
        g_.push(32).emit("sub").push(ONE // 110).emit("mul")
        g_.load(STB).push(k_).emit("add", "loadi", "add").load(STQ).push(k_).emit("add", "storei")
    g_.load(STH).push(1).emit("add").push(ST_N - 1).emit("and").store(STH)
    g_.emit("ret")
    g_.mark(f"{yp}_over")
yard_pay_emit(p)
ys_ = "yslam_rt"
p.emit(f"jmp {ys_}_over")
# ( -- 1 if his blow THROWS: a body blow of the run's that is not its slide, a flip's kick, a heavy move )
# P97: HOW THE BODY YK IS STRUCK BY A FIST: high (0), low (1) -- or A HOOK TURNS IT, the head and shoulders
# hard away from the hand that threw it (2 the lead's, 3 the rear's: the move's own number; not the run's
# body blows nor a flip's kick, which borrow a move's worth)
p.mark(L_YRKF)
p.load(PARK_SPQ).load(YFKA).emit("or", f"jz {ys_}_kf", f"jmp {ys_}_kz")
p.mark(f"{ys_}_kf")
p.load(F["mv"]).push(PMN.index("lead_hook")).emit("eq").load(F["mv"]).push(PMN.index("rear_hook")).emit("eq", "or", f"jz {ys_}_kz")
p.load(F["mv"]).emit(f"jmp {ys_}_ks")
p.mark(f"{ys_}_kz")
p.load(HITZ).push(0).emit("eq", "push 1", "xor")
p.mark(f"{ys_}_ks")
p.push(int(YRK)).load(YK).emit("add", "storei", "ret")
# P99: OUT, OR DOWN (YAB the record of a body that is down, YK which; each frame of the fight). With
# something left it is only down: nothing here. With nothing left it is OUT: dark from this frame (and, if
# it was finished where it already lay, the world stops for it as for any last blow and it lies the count
# from now); its fall done, one last spasm; and after OUT_FOR frames it is at its mark, standing, whole.
OUT_FOR = DOWN_FOR - 24
p.mark(L_YLIFE)
p.load(YAB).push(6).emit("add", "loadi").push(1).emit("lt", f"jz {ys_}_lr")
p.push(int(YOUT)).load(YK).emit("add", "loadi", f"jz {ys_}_lo", f"jmp {ys_}_ld")
p.mark(f"{ys_}_lo")
p.push32(OUT_TINT).push(int(YOUT)).load(YK).emit("add", "storei")
p.push(NPOSE["down"] + 2).load(YAB).push(12).emit("add", "loadi", "lt", f"jz {ys_}_ld")       # (it lay already)
p.push(0).load(YAB).push(12).emit("add", "storei")
p.push(-NPOSE["down"]).push(int(YF0)).load(YK).emit("add", "storei")
p.addi(F["stop"], 6).set(F["shake"], 12)
p.mark(f"{ys_}_ld")
p.load(YAB).push(12).emit("add", "loadi").store(YBR)
p.load(YBR).push(NPOSE["down"] + 2).emit("eq", f"jz {ys_}_ls")
p.load(YBR).push(int(YF0)).load(YK).emit("add", "loadi", "sub").push(NPOSE["down"] + 2).emit("eq", f"jz {ys_}_ls")
p.push(6).push(int(YJOLT)).load(YK).emit("add", "storei")
p.mark(f"{ys_}_ls")
p.load(YBR).push(OUT_FOR).emit("lt", f"jz {ys_}_lw", "ret")
p.mark(f"{ys_}_lw")
p.push(0).load(YAB).push(5).emit("add", "storei")
p.push(0).push(int(YOUT)).load(YK).emit("add", "storei", "ret")
for o_ in (0, 2):                                          # (its place, and where it was: its mark)
    p.push(int(YMK)).load(YK).emit("shl 1", "add", "loadi").load(YAB).push(o_).emit("add", "storei")
    p.push(int(YMK) + 1).load(YK).emit("shl 1", "add", "loadi").load(YAB).push(o_ + 1).emit("add", "storei")
p.push(1).load(YAB).push(5).emit("add", "storei")
p.push(int(YHPF)).load(YK).emit("add", "loadi").load(YAB).push(6).emit("add", "storei")
for o_ in (7, 12):
    p.push(0).load(YAB).push(o_).emit("add", "storei")
for a_ in (YOUT, YFALL, YJOLT, EVX, EVZ):
    p.push(0).push(int(a_)).load(YK).emit("add", "storei")
p.mark(f"{ys_}_lr")
p.emit("ret")
p.mark(L_YHV)
p.load(PARK_SPQ).push(0).emit("eq", "push 1", "xor").load(ANIM).push(7).emit("eq", "push 1", "xor", "and")
p.load(YFKA).emit("or").push(int(YHEAVY)).load(F["mv"]).emit("add", "loadi", "or", "ret")
# P97: THE WALL HITS IT. A body sent along the floor that a wall stops (YAB its record, YK which) at more
# than SLAM_V a frame (a quarter of a unit still to go: a hook from under a unit, never a jab) is STRUCK by it: one off what it can take, its chin taken back and held there, the
# world stopped three frames and the lens shaken, the blow's own sound. If that is the last of it, it
# folds off the wall onto its face.
p.mark(L_SLAM)                                         # ( its speed that way -- )
p.emit("abs")
if KIN_FLY:
    p.emit("dup").store(KFS)
p.push(SLAM_V).emit("lt", f"jz {ys_}_go", "ret")
p.mark(f"{ys_}_go")
if KIN_FLY:                                # (K3: by how fast it came -- one more off it at each of two speeds; and it is his)
    p.set(KFX, 0)
    p.load(KFON).emit(f"jz {ys_}_wf")
    frame_of(p).push(int(KFW)).load(YK).emit("add", "loadi", "lt", f"jz {ys_}_wg", "ret")   # (a corner, or held to the wall: once)
    p.mark(f"{ys_}_wg")
    frame_of(p).push(20).emit("add").push(int(KFW)).load(YK).emit("add", "storei")
    p.push(FLY_WALL[0]).load(KFS).emit("lt").push(FLY_WALL[1]).load(KFS).emit("lt", "add").store(KFX)
    p.mark(f"{ys_}_wf")
    p.load(YAB).push(6).emit("add", "loadi").push(1).emit("sub").load(KFX).emit("sub").load(YAB).push(6).emit("add", "storei")
    p.push(8).load(YAB).push(8).emit("add", "storei")
    p.load(KFX).emit("shl 2").push(10).emit("add").store(F["shake"])
    p.load(KFX).emit("shl 1").push(3).emit("add").load(F["stop"]).emit("over", "over", "lt", f"jz {ys_}_wm", "swap")
    p.mark(f"{ys_}_wm")
    p.emit("drop").store(F["stop"])
    p.load(KFON).emit(f"jz {ys_}_wp")
    p.load(F["sty"]).emit("shl 8").push(0x8000).emit("or").store(YWAY).set(YSV, FLY_WORTH)
    p.load(YAB).store(KF_YAB).load(YK).store(KF_YK).load(YBR).store(KF_YBR).load(YBJ).store(KF_YBJ)
    p.emit(f"call {L_YPAY}")
    p.load(KF_YAB).store(YAB).load(KF_YK).store(YK).load(KF_YBR).store(YBR).load(KF_YBJ).store(YBJ)
    p.mark(f"{ys_}_wp")
else:
    p.load(YAB).push(6).emit("add", "loadi").push(1).emit("sub").load(YAB).push(6).emit("add", "storei")
    p.push(8).load(YAB).push(8).emit("add", "storei")
    p.set(F["shake"], 10)
    p.load(F["stop"]).emit("maxi 3").store(F["stop"])
p.set(SFX_T, 0).set(SFX_H, 1)
p.load(YAB).push(5).emit("add", "loadi").push(2).emit("eq", f"jz {ys_}_up", "ret")     # (down already: it lies as it fell)
p.mark(f"{ys_}_up")
p.push(SLAM_STUN).load(YAB).push(7).emit("add", "storei")
p.push(0).push(int(YRK)).load(YK).emit("add", "storei")
p.push(SLAM_STUN).push(int(YR0)).load(YK).emit("add", "storei")
p.load(YAB).push(6).emit("add", "loadi").push(1).emit("lt", f"jz {ys_}_r")
p.push(2).load(YAB).push(5).emit("add", "storei")
p.push(0).load(YAB).push(12).emit("add", "storei")
p.push(2).push(int(YFALL)).load(YK).emit("add", "storei")
p.push(0).push(int(YF0)).load(YK).emit("add", "storei")
p.mark(f"{ys_}_r")
p.emit("ret")
# P98: A BODY THROWN INTO ANOTHER TAKES IT OFF ITS FEET. One sent along the floor at BUMP_V a frame or
# more (YAB its record, YK which) that comes within six tenths of a unit, each way, of one that is
# STANDING: the standing one takes one, half the thrown one's speed -- and its legs are gone from under
# it (cut down: it gets up as a tripped body does, with what it has left; with nothing left it is down
# for the count). Once a throw a body, and not again for half a second.
p.mark(L_BUMP)
p.push(int(EVX)).load(YK).emit("add", "loadi", "abs").push(int(EVZ)).load(YK).emit("add", "loadi", "abs", "add")
if KIN_FLY:
    p.emit("dup").store(KFS)
p.push(BUMP_V).emit("lt", f"jz {ys_}_bf", "ret")
p.mark(f"{ys_}_bf")
frame_of(p).push(int(YBMP)).load(YK).emit("add", "loadi", "lt", f"jz {ys_}_bg", "ret")   # (frame < its count)
p.mark(f"{ys_}_bg")
p.set(YBJ, 0)
p.mark(f"{ys_}_bl")
p.load(YBJ).load(YK).emit("eq", f"jz {ys_}_bo", f"jmp {ys_}_bn")
p.mark(f"{ys_}_bo")
p.push(int(YREC)).load(YBJ).emit("add", "loadi").store(YBR)
p.load(YBR).push(5).emit("add", "loadi").push(1).emit("eq", f"jz {ys_}_bn")
frame_of(p).push(int(YBMP)).load(YBJ).emit("add", "loadi", "lt", f"jz {ys_}_bc", f"jmp {ys_}_bn")
p.mark(f"{ys_}_bc")
p.load(YBR).emit("loadi").load(YAB).emit("loadi", "sub", "abs").push(BUMP_R).emit("lt", f"jz {ys_}_bn")
p.load(YBR).push(1).emit("add", "loadi").load(YAB).push(1).emit("add", "loadi", "sub", "abs").push(BUMP_R).emit("lt", f"jz {ys_}_bn")
for arr_ in (EVX, EVZ):                                # (half its speed to the one it met; half kept)
    p.push(int(arr_)).load(YK).emit("add", "loadi").push(ONE >> 1).emit("mulq", "dup")
    p.push(int(arr_)).load(YK).emit("add", "storei")
    p.push(int(arr_)).load(YBJ).emit("add", "loadi", "add").push(int(arr_)).load(YBJ).emit("add", "storei")
if KIN_FLY:                                # (K3: by how fast it came; and the one that came hard takes one itself, not its last)
    p.push(FLY_BODY[0]).load(KFS).emit("lt").push(FLY_BODY[1]).load(KFS).emit("lt", "add").load(KFON).emit("mul").store(KFX)
    p.load(KFX).emit(f"jz {ys_}_bh")
    p.load(YAB).push(6).emit("add", "loadi").push(1).emit("sub", "maxi 1").load(YAB).push(6).emit("add", "storei")
    p.push(8).load(YAB).push(8).emit("add", "storei")
    p.mark(f"{ys_}_bh")
    p.load(YBR).push(6).emit("add", "loadi").push(1).emit("sub").load(KFX).emit("sub", "dup").load(YBR).push(6).emit("add", "storei")
else:
    p.load(YBR).push(6).emit("add", "loadi").push(1).emit("sub", "dup").load(YBR).push(6).emit("add", "storei")
p.push(8).load(YBR).push(8).emit("add", "storei")
p.push(2).load(YBR).push(5).emit("add", "storei")                                 # down
p.push(3).push(int(YFALL)).load(YBJ).emit("add", "storei")                        # ...its legs taken
p.push(1).emit("lt", f"jz {ys_}_bt")                                              # (nothing left: the whole count)
p.push(0).load(YBR).push(12).emit("add", "storei")
p.push(0).push(int(YF0)).load(YBJ).emit("add", "storei")
p.emit(f"jmp {ys_}_bd")
p.mark(f"{ys_}_bt")
p.push(DOWN_FOR - TRIP).load(YBR).push(12).emit("add", "storei")
p.push(DOWN_FOR - TRIP).push(int(YF0)).load(YBJ).emit("add", "storei")
p.mark(f"{ys_}_bd")
for i_ in (YBJ, YK):                                   # (K3: the one met may meet a third at once)
    frame_of(p)
    (p.load(KFC) if KIN_FLY and i_ is YBJ else p.push(30)).emit("add").push(int(YBMP)).load(i_).emit("add", "storei")
if KIN_FLY:
    for c_, k_, t_ in ((F["stop"], 2, "bs"), (F["shake"], 7, "bk")):
        p.load(KFX).emit("shl 1" if t_ == "bs" else "shl 2").push(k_).emit("add").load(c_).emit("over", "over", "lt", f"jz {ys_}_{t_}", "swap")
        p.mark(f"{ys_}_{t_}")
        p.emit("drop").store(c_)
    p.set(SFX_T, 0).load(KFX).emit("mini 1").store(SFX_H)
    p.load(KFON).emit(f"jz {ys_}_bp")
    p.load(F["sty"]).emit("shl 8").push(0x8001).emit("or").store(YWAY).set(YSV, FLY_WORTH)
    p.load(YAB).store(KF_YAB).load(YK).store(KF_YK)
    p.emit(f"call {L_YPAY}")
    p.load(KF_YAB).store(YAB).load(KF_YK).store(YK)
    p.mark(f"{ys_}_bp")
    p.emit("ret")
p.load(F["stop"]).emit("maxi 2").store(F["stop"])
p.load(F["shake"]).emit("maxi 7").store(F["shake"])
p.set(SFX_T, 0).set(SFX_H, 0)
p.emit("ret")
p.mark(f"{ys_}_bn")
p.addi(YBJ, 1).load(YBJ).push(len(ENEMY)).emit("lt", f"jz {ys_}_bx", f"jmp {ys_}_bl")
p.mark(f"{ys_}_bx")
p.emit("ret")
p.mark(f"{ys_}_over")

wh = p.label("who")
_wh0 = len(p._out)
(p.push(0) if REACTOR else knob(p, "who")).emit("dup").load(WHOP).emit("eq", f"jz {wh}_set", "drop", f"jmp {wh}")
p.mark(f"{wh}_set")
p.emit("dup").store(WHOP).push(int(WHO_T)).emit("add", "loadi").store(LS0)
for e_ in ENEMY:
    k_ = e_["k"]
    p.load(LS0).emit(f"shr {k_}").push(1).emit("and").store(e_["st"])
    for c_, v_ in zip((int(e_["pos"]), int(e_["pos"]) + 1, int(e_["old"]), int(e_["old"]) + 1), LAB_MARK[k_] * 2):
        p.push32(v_).store(c_)
    p.set(e_["yaw"], LAB_FACE).set(e_["hp"], e_["T"]["hp"]).set(e_["stun"], 0).set(e_["t"], 0)
    for a_ in (EVX, EVZ, EY, EVY, ETL) + ((YACT, YTM, YCD, YAWK, YHIT, YDZ, YHB) if YARD else ()):
        p.set(int(a_) + k_, 0)
p.load(LS0).emit("shr 7").push(1).emit("and").store(YFIGHT)
p.mark(wh)
# P100: THE FLOORS (the player: "when last enemy dies the floor resets, a blinding white light, and more
# enemies are added"). Nobody is placed by a knob here. When no body is left -- at the start, and when the
# last one that was OUT has gone -- it is the next floor: the white light, and the floor's bodies stood at
# their marks, whole: two on the first, one more each floor, to all seven.
del p._out[_wh0:]
pf_ = p.label("floor")
YARRS = cart.data(Table([int(a_) for a_ in (EVX, EVZ, EY, EVY, ETL, YACT, YTM, YCD, YAWK, YHIT, YDZ, YHB, YOUT, YFALL, YJOLT)]), "palace_arrays")
# P114 (the player: "DMC3 chessboard ... Killing the tyrant ends the round, but the enemies that weren't
# killed remain"; asked, "Tyrant every round"): THE TYRANT -- his double, the shadow man -- IS IN EVERY ROUND,
# AND ONLY HIS GOING ENDS IT. Who else is left stays where they are, as they are; the next floor's new
# pieces take the free places.
p.load(YCRU).emit(f"jz {pf_}_nc")                                # (C1: in the Crucible he cannot die)
p.set(PHP, 140)
p.mark(f"{pf_}_nc")
p.load(YFLR).emit(f"jz {pf_}_go")                                # (the start: the first floor)
if FILM:                                                         # (the start screen: P100's rule, as he played it)
    p.load(OLDF).emit(f"jz {pf_}_ty")
    p.set(YBJ, 0)
    p.mark(f"{pf_}_q")
    p.push(int(YREC)).load(YBJ).emit("add", "loadi").push(5).emit("add", "loadi", f"jz {pf_}_n", f"jmp {pf_}")
    p.mark(f"{pf_}_n")
    p.addi(YBJ, 1).load(YBJ).push(len(ENEMY)).emit("lt", f"jz {pf_}_go", f"jmp {pf_}_q")
    p.mark(f"{pf_}_ty")
p.load(YCRU).emit(f"jz {pf_}_tyr")                               # (C3: the Crucible's floor ends when ALL
for e_ in ENEMY:                                                 #  he chose are gone: there may be no Tyrant)
    p.load(e_["st"]).emit(f"jz {pf_}_g{e_['k']}", f"jmp {pf_}")
    p.mark(f"{pf_}_g{e_['k']}")
p.emit(f"jmp {pf_}_go")
p.mark(f"{pf_}_tyr")
p.load(ENEMY[-1]["st"]).emit(f"jz {pf_}_go", f"jmp {pf_}")       # (the Tyrant is still on the board)
p.mark(f"{pf_}_go")
p.load(YFLR).store(CRUT)                                         # (C1: the floor it was: 0, a run's first)
if BEST:
    # THE BEST RUN'S FILM: a floor is over. If it was kept and paid more than any of this run's, it is the
    # run's best (its runs go to the far memory with the next taking); and the floor beginning is taken
    # into a place that is neither the title's nor that one.
    bh_ = p.label("bestfloor")
    p.load(FLM).load(YCRU).emit("or", f"jz {bh_}_p", f"jmp {bh_}")
    p.mark(f"{bh_}_p")
    p.load(BREC).emit(f"jz {bh_}_n")
    p.load(BREC).push(1).emit("eq", f"jz {bh_}_f")
    p.emit(f"call {L_BFLUSH}")
    p.mark(f"{bh_}_f")
    p.load(BGAIN).load(BGA).emit("lt").push(59).load(BFR).emit("lt", "and", f"jz {bh_}_n")
    p.load(BGA).store(BGAIN).load(BCUR).push(1).emit("add").store(BBST).set(BPEND, 1).load(BFR).store(BBLEN)
    p.mark(f"{bh_}_n")
    p.set(BREC, 0).set(BSNF, 0)
    for s_ in range(3):
        p.set(BCUR, s_)
        p.load(BHAVE).load(BSLOT).push(s_).emit("eq", "and").load(BBST).push(s_ + 1).emit("eq", "or", f"jz {bh_}_c")
    p.mark(f"{bh_}_c")
    p.set(BSN, 4)
    p.mark(bh_)
p.addi(YFLR, 1).set(YFL, PAL_LIGHT).set(YFIGHT, 1)
for i_ in range(FR_N):                                           # (V2: the light washes the pieces away)
    p.set(int(FRP_) + i_ * FR_W + 7, 0)
sl_ = p.label("stainwash")                                       # (B1: and the stains)
p.set(STI, 0)
p.mark(sl_)
p.push(0).load(STI).emit("shl 1").push(int(STN_)).emit("add", "storei")
p.addi(STI, 1).load(STI).push(ST_N).emit("lt", f"jz {sl_}_e", f"jmp {sl_}")
p.mark(f"{sl_}_e")
# (P126: the floor's critical stance: tank, run, boxer in turn, the first floor the tank's)
p.addi(CRITM, 1).load(CRITM).push(4).emit("eq", f"jz {pf_}_cm")
p.set(CRITM, 1)
p.mark(f"{pf_}_cm")
# (P107: the floor cleared, he gets a quarter of himself back -- the light is a breath)
p.load(PHP).push(35).emit("add").push(140).emit("swap", "lt", f"jz {pf_}_hk")         # (140 < hp + 35)
p.set(PHP, 140).emit(f"jmp {pf_}_hd")
p.mark(f"{pf_}_hk")
p.load(PHP).push(35).emit("add").store(PHP)
p.mark(f"{pf_}_hd")
p.load(CRUT).emit(f"jz {pf_}_r1", f"jmp {pf_}_nr")               # (a run's first: the rows as they were)
p.mark(f"{pf_}_r1")
p.push(int(YTP0)).store(CP["src"]).push(int(YTP)).store(CP["dst"]).push(len(YTP_WORDS)).store(CP["n"])
p.emit(f"call {L_COPY}").set(YBRK, 0).set(CRITM, 1)
p.set(YRT, 0).set(YMCB, 0).set(int(YSF), 0).set(int(YSF) + 1, 0).set(int(YSF) + 2, 0)   # (M1: the run's counts)
for i_ in range(3):                                              # (P126: a run's stances start cold)
    p.set(int(MPT) + i_, 0)
p.load(YAW).store(CY)                                            # (P123, the player: "the player starts with the
                                                                 #  camera facing his face": behind him)
for e_ in ENEMY:                                                 # (...and an empty board: P114)
    p.set(e_["st"], 0)
p.mark(f"{pf_}_nr")
# C1: THE CRUCIBLE'S FLOOR. The palace hardens its bodies a step a floor (below), so a floor is what the
# floors before it made it: a run of the Crucible's CLIMBS to his floor at its start -- every step taken,
# no body stood -- and after that the floor is his again at every light, and nothing hardens further. Its
# floors are not the record's.
p.load(YCRU).emit(f"jz {pf_}_pal")
p.load(CRUT).emit(f"jz {pf_}_cl")
p.load(CRUF).store(YFLR).emit(f"jmp {pf_}_nh")
p.mark(f"{pf_}_cl")
p.load(YFLR).load(CRUF).emit("lt", f"jz {pf_}_nh")
p.addi(YFLR, 1)
p.push(3).load(YFLR).emit("lt", f"jz {pf_}_cl")
p.emit(f"call {pf_}_hard", f"jmp {pf_}_cl")
p.mark(f"{pf_}_pal")
p.load(YBEST).load(YFLR).emit("lt", f"jz {pf_}_nb")
p.load(YFLR).store(YBEST)
p.mark(f"{pf_}_nb")
p.push(3).load(YFLR).emit("lt", f"jz {pf_}_nh")                  # (P108: past the THIRD: harder -- on his
                                                                 # P107 tape the first ten floors cost him 47 of 140)
p.emit(f"call {pf_}_hard", f"jmp {pf_}_nh")
p.mark(f"{pf_}_hard")
p.push(int(YTP)).store(YBR)
p.mark(f"{pf_}_h")
for o_, ops_ in ((0, ("dup", "shr 4", "add")), (4, ("dup", "shr 4", "add"))):
    p.load(YBR).push(o_).emit("add", "loadi").emit(*ops_)
    cap_ = int((0.12 if o_ == 0 else 2.2) * ONE)
    p.emit("dup").push32(cap_).emit("lt", f"jz {pf_}_c{o_}", f"jmp {pf_}_k{o_}")
    p.mark(f"{pf_}_c{o_}")
    p.emit("drop").push32(cap_)
    p.mark(f"{pf_}_k{o_}")
    p.load(YBR).push(o_).emit("add", "storei")
for o_, ops_ in ((1, ("push 2", "sub", "maxi 6")), (2, ("push 6", "sub", "maxi 10")), (3, ("push 16", "add", "mini 200"))):
    p.load(YBR).push(o_).emit("add", "loadi").emit(*ops_).load(YBR).push(o_).emit("add", "storei")
p.addi(YBR, YTPW).load(YBR).push(int(YTP) + len(YTP_WORDS)).emit("lt", f"jz {pf_}_hx", f"jmp {pf_}_h")
p.mark(f"{pf_}_hx")
p.emit("ret")
p.mark(f"{pf_}_nh")
# (P114: in the order the pieces come, one standing is passed over; the Tyrant is stood again; of the rest,
#  as many as the floor's number, to six -- the places the left-over hold are not anybody's new)
# (P126, the player: "The game can progress a bit more evenly in difficulty": one more body every SECOND
#  floor, to six -- on his P124 session floor 7, the first with all of them, cost him 262 of his health)
p.set(YBJ, 0).load(YFLR).push(1).emit("add", "shr 1", "mini 6").store(YRQ)
if JUDGE_ON:                                                     # (F1: every fifth floor, the Tyrant alone)
    jd_ = p.label("judge")
    p.load(YCRU).emit(f"jz {jd_}_p", f"jmp {jd_}")
    p.mark(f"{jd_}_p")
    p.load(YFLR).push(1).emit("eq", f"jz {jd_}_c")
    p.set(YJC, 0)
    p.mark(f"{jd_}_c")
    p.addi(YJC, 1).load(YJC).push(JUDGE_EVERY).emit("eq", f"jz {jd_}")
    p.set(YJC, 0).set(YRQ, 0)
    p.mark(jd_)
p.mark(f"{pf_}_s")
p.push(int(YORD)).load(YBJ).emit("add", "loadi", "dup").store(YK).push(int(YREC)).emit("add", "loadi").store(YAB)
p.load(YAB).push(5).emit("add", "loadi", f"jz {pf_}_fr", f"jmp {pf_}_nx")
p.mark(f"{pf_}_fr")
p.load(YCRU).emit(f"jz {pf_}_pw")                                # (C3: in the Crucible, whom he chose -- all)
p.push(int(BIT_T)).load(YK).emit("add", "loadi").load(CMASK).emit("and", f"jz {pf_}_nx", f"jmp {pf_}_st")
p.mark(f"{pf_}_pw")
p.load(YK).push(ENEMY[-1]["k"]).emit("eq", f"jz {pf_}_qq", f"jmp {pf_}_st")
p.mark(f"{pf_}_qq")
p.load(YRQ).emit(f"jz {pf_}_nx")
p.addi(YRQ, -1)
p.mark(f"{pf_}_st")
# (its place and where it was: its mark; standing; facing south; whole; not held; every array of its cleared)
# P110 (the player: "enemies should not spawn right next to you"): a mark within PAL_CLEAR of him stands
# its body at the mark's other side of the room's middle instead -- the arc's radius is eight, so that is
# sixteen from the mark and at least ten from him
p.push(int(YMK)).load(YK).emit("shl 1", "add", "loadi").store(YSPX)
p.push(int(YMK) + 1).load(YK).emit("shl 1", "add", "loadi").store(YSPZ)
p.load(YSPX).load(PX).emit("sub", "dup", "mulq").load(YSPZ).load(PZ).emit("sub", "dup", "mulq", "add")
p.push32(int(PAL_CLEAR ** 2 * ONE)).emit("lt", f"jz {pf_}_far")
for c_, m_ in ((YSPX, PAL_MID[0]), (YSPZ, PAL_MID[1])):
    p.push32(2 * m_).load(c_).emit("sub").store(c_)
p.mark(f"{pf_}_far")
for o_ in (0, 2):
    p.load(YSPX).load(YAB).push(o_).emit("add", "storei")
    p.load(YSPZ).load(YAB).push(o_ + 1).emit("add", "storei")
for o_, v_ in ((4, LAB_FACE), (5, 1), (7, 0), (12, 0)):
    p.push(v_).load(YAB).push(o_).emit("add", "storei")
p.push(int(YHPF)).load(YK).emit("add", "loadi").load(YFLR).push(3).emit("sub", "maxi 0")   # (whole, and a quarter
p.push(int(YHPF)).load(YK).emit("add", "loadi", "mul", "shr 2", "add")                        # more a floor past six)
p.load(YAB).push(6).emit("add", "storei")
p.set(YBR, 0)
p.mark(f"{pf_}_a")
p.push(0).push(int(YARRS)).load(YBR).emit("add", "loadi").load(YK).emit("add", "storei")
p.addi(YBR, 1).load(YBR).push(15).emit("lt", f"jz {pf_}_ad", f"jmp {pf_}_a")
p.mark(f"{pf_}_ad")
p.push(1).push(int(YAWK)).load(YK).emit("add", "storei")         # (awake: it comes for him from its mark)
p.mark(f"{pf_}_nx")
p.addi(YBJ, 1)
p.load(YBJ).push(len(ENEMY)).emit("lt", f"jz {pf_}", f"jmp {pf_}_s")
p.mark(pf_)
p.set(YSC, 0).set(YHC, 0)
if KIN_FLY:                                # (K3: in play; under the title's film, as it was)
    kf_ = p.label("kinflyon")
    p.set(KFON, 1).set(KFKEEP, FLY_KEEP).set(KFB, FLY_BOUNCE).set(KFC, 4)
    if FILM:
        p.load(OLDF).emit(f"jz {kf_}")
        p.set(KFON, 0).set(KFB, 0).set(KFC, 30)
        knob(p, "slide").store(KFKEEP)
    p.mark(kf_)
if BODY_ROWS:
    # (R1: a body's own frame -- along the floor, up and down, its lean, down or held or turning to him, and its
    # part in the fight -- seven copies of 184 words and a call, now one loop; what differs by its size is
    # three tables)
    assert YARD and STYLE and not REACTOR
    ROW_N2 = cart.data(Table([2 * e_["T"]["n"] for e_ in ENEMY]), "row_clk_wrap")
    ROW_HP = cart.data(Table([e_["T"]["hp"] for e_ in ENEMY]), "row_full_hp")
    ROW_TB = cart.data(Table([int(YTP) + YTPW * Y_TIERS.index(_ytier(e_)) for e_ in ENEMY]), "row_size_row")
    ea = p.label("labenemyr")

    def ald(arr):
        a_at(p, arr).emit("loadi")
        return p

    def ast(arr):                                              # ( v -- )
        a_at(p, arr).emit("storei")
        return p
    p.set(ER_K, 0)
    p.mark(f"{ea}_l")
    p.push(int(YREC)).load(ER_K).emit("add", "loadi").store(ER_R)
    r_ld(p, "st").emit(f"jz {ea}_ai")
    r_ld(p, "clk").push(1).emit("add", "dup")
    r_st(p, "clk")
    p.push(int(ROW_N2)).load(ER_K).emit("add", "loadi", "lt", f"jz {ea}_cw", f"jmp {ea}_c")
    p.mark(f"{ea}_cw")
    r_set(p, "clk", 0)
    p.mark(f"{ea}_c")
    ald(EVX)
    ald(EVZ).emit("or", f"jz {ea}_still")
    p.load(ER_K).store(YK).load(ER_R).store(YAB)
    if KIN_FLY:
        p.load(KFKEEP).store(KFK)
        ald(EVX).emit("abs")
        ald(EVZ).emit("abs", "add").push(FLY_V).emit("lt", f"jz {ea}_fk")
        knob(p, "slide").store(KFK)
        p.mark(f"{ea}_fk")
    for o_ in (0, 1):
        r_ld(p, "pos", o_)
        r_st(p, "old", o_)
    for o_, arr in ((0, EVX), (1, EVZ)):
        r_ld(p, "pos", o_)
        ald(arr).emit("add")
        r_st(p, "pos", o_)
    p.load(ER_R).store(KP["p"])
    r_at(p, "old").store(KP["o"]).emit(f"call {L_KIA}")
    for o_, arr in ((0, EVX), (1, EVZ)):
        r_ld(p, "pos", o_)
        r_ld(p, "old", o_).emit("eq", f"jz {ea}_m{o_}")
        ald(arr).emit(f"call {L_SLAM}")
        if KIN_FLY:
            p.push(0)
            ald(arr).load(KFB).emit("mulq", "sub")
            ast(arr)
        else:
            p.push(0)
            ast(arr)
        p.mark(f"{ea}_m{o_}")
        ald(arr)
        (p.load(KFK) if KIN_FLY else knob(p, "slide")).emit("mulq", "dup")
        ast(arr)
        p.emit("dup").push(0).emit("lt", f"jz {ea}_p{o_}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{ea}_p{o_}")
        p.push(48).emit("lt", f"jz {ea}_k{o_}")
        p.push(0)
        ast(arr)
        p.mark(f"{ea}_k{o_}")
    p.emit(f"call {L_BUMP}")
    p.mark(f"{ea}_still")
    ald(EY)
    ald(EVY).emit("or", f"jz {ea}_gr")
    ald(EVY)
    knob(p, "egrav").emit("sub")
    ast(EVY)
    ald(EY)
    ald(EVY).emit("add", "dup")
    ast(EY)
    p.push(1).emit("lt", f"jz {ea}_gr")
    p.push(0)
    ast(EY)
    p.push(0)
    ast(EVY)
    p.mark(f"{ea}_gr")
    if KIN_AIR:
        p.load(KHG).emit(f"jz {ea}_kd")
        p.load(KHK).load(ER_K).emit("eq", f"jz {ea}_kd")
        ald(EVY).push(-KIN_DRIFT).emit("lt", f"jz {ea}_kd")
        p.push(-KIN_DRIFT)
        ast(EVY)
        p.mark(f"{ea}_kd")
    ald(ETL).emit(f"jz {ea}_nt")
    ald(ETL)
    ald(ETL).emit("shr 3").push(1).emit("add", "sub", "dup").push(0).emit("lt", f"jz {ea}_tp")
    p.emit("drop").push(0)
    p.mark(f"{ea}_tp")
    ast(ETL)
    p.mark(f"{ea}_nt")
    r_ld(p, "st").push(2).emit("eq", f"jz {ea}_up")
    r_ld(p, "t").push(1).emit("add")
    r_st(p, "t")
    p.load(ER_K).store(YK).load(ER_R).store(YAB).emit(f"call {L_YLIFE}")
    p.push(DOWN_FOR)
    r_ld(p, "t").emit("lt", f"jz {ea}_ai")
    r_set(p, "st", 1)
    r_set(p, "stun", 0)
    r_ld(p, "hp").push(1).emit("lt", f"jz {ea}_ai")
    p.push(int(ROW_HP)).load(ER_K).emit("add", "loadi")
    r_st(p, "hp").emit(f"jmp {ea}_ai")
    p.mark(f"{ea}_up")
    r_ld(p, "stun").emit(f"jz {ea}_free")
    r_ld(p, "stun").push(1).emit("sub")
    r_st(p, "stun").emit(f"jmp {ea}_ai")
    p.mark(f"{ea}_free")
    p.load(PX)
    r_ld(p, "pos").emit("sub").store(W["qx"]).load(PZ)
    r_ld(p, "pos", 1).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    p.load(F["brg"])
    r_ld(p, "yaw").emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    p.emit("dup").push(E_TURN).emit("swap", "lt", f"jz {ea}_t1")
    p.emit("drop").push(E_TURN)
    p.mark(f"{ea}_t1")
    p.emit("dup").push(-E_TURN).emit("lt", f"jz {ea}_t2")
    p.emit("drop").push(-E_TURN)
    p.mark(f"{ea}_t2")
    r_ld(p, "yaw").emit("add").push(1023).emit("and")
    r_st(p, "yaw")
    p.mark(f"{ea}_ai")
    p.load(ER_K).store(YK).load(ER_R).store(YAB).push(int(ROW_TB)).load(ER_K).emit("add", "loadi").store(YTB)
    p.emit(f"call {L_YAI}")
    p.addi(ER_K, 1).load(ER_K).push(len(ENEMY)).emit("lt", f"jz {ea}_e", f"jmp {ea}_l")
    p.mark(f"{ea}_e")
for e_ in ([] if BODY_ROWS else ENEMY):
    ea = p.label("labenemy")
    k_ = e_["k"]
    ex_, ez_, vx_, vz_, ey_, vy_, tl_ = (int(e_["pos"]), int(e_["pos"]) + 1, int(EVX) + k_, int(EVZ) + k_, int(EY) + k_,
                                         int(EVY) + k_, int(ETL) + k_)
    p.load(e_["st"]).emit(f"jz {ea}")
    p.addi(e_["clk"], 1).load(e_["clk"]).push(2 * e_["T"]["n"]).emit("lt", f"jz {ea}_cw", f"jmp {ea}_c")
    p.mark(f"{ea}_cw")
    p.set(e_["clk"], 0)
    p.mark(f"{ea}_c")
    # along the floor
    p.load(vx_).load(vz_).emit("or", f"jz {ea}_still")
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB)
    if KIN_FLY:                                                       # (K3: sent hard, it keeps more of its speed)
        p.load(KFKEEP).store(KFK)
        p.load(vx_).emit("abs").load(vz_).emit("abs", "add").push(FLY_V).emit("lt", f"jz {ea}_fk")
        knob(p, "slide").store(KFK)
        p.mark(f"{ea}_fk")
    p.load(ex_).store(int(e_["old"])).load(ez_).store(int(e_["old"]) + 1)
    p.load(ex_).load(vx_).emit("add").store(ex_).load(ez_).load(vz_).emit("add").store(ez_)
    keep_in_arena(e_["pos"], int(e_["pos"]) + 1, e_["old"], int(e_["old"]) + 1)
    for c_, o_, v_ in ((ex_, int(e_["old"]), vx_), (ez_, int(e_["old"]) + 1, vz_)):
        p.load(c_).load(o_).emit("eq", f"jz {ea}_m{v_}")              # (a wall has that way: it stops)
        p.load(v_).emit(f"call {L_SLAM}")
        if KIN_FLY:                                                   # (K3: ...and it comes back off it)
            p.push(0).load(v_).load(KFB).emit("mulq", "sub").store(v_)
        else:
            p.set(v_, 0)
        p.mark(f"{ea}_m{v_}")
        p.load(v_)
        (p.load(KFK) if KIN_FLY else knob(p, "slide")).emit("mulq", "dup").store(v_)
        p.emit("dup").push(0).emit("lt", f"jz {ea}_p{v_}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{ea}_p{v_}")
        p.push(48).emit("lt", f"jz {ea}_k{v_}")                        # (all but stopped: stopped)
        p.set(v_, 0)
        p.mark(f"{ea}_k{v_}")
    p.emit(f"call {L_BUMP}")
    p.mark(f"{ea}_still")
    # up and down
    p.load(ey_).load(vy_).emit("or", f"jz {ea}_gr")
    p.load(vy_)
    knob(p, "egrav").emit("sub").store(vy_)
    p.load(ey_).load(vy_).emit("add", "dup").store(ey_)
    p.push(1).emit("lt", f"jz {ea}_gr")
    p.set(ey_, 0).set(vy_, 0)
    p.mark(f"{ea}_gr")
    if KIN_AIR:                            # (K1: while he hangs, the body he threw up only drifts down)
        p.load(KHG).emit(f"jz {ea}_kd")
        p.load(KHK).push(k_).emit("eq", f"jz {ea}_kd")
        p.load(vy_).push(-KIN_DRIFT).emit("lt", f"jz {ea}_kd")
        p.set(vy_, -KIN_DRIFT)
        p.mark(f"{ea}_kd")
    # its lean comes back
    p.load(tl_).emit(f"jz {ea}_nt")
    p.load(tl_).load(tl_).emit("shr 3").push(1).emit("add", "sub", "dup").push(0).emit("lt", f"jz {ea}_tp")
    p.emit("drop").push(0)
    p.mark(f"{ea}_tp")
    p.store(tl_)
    p.mark(f"{ea}_nt")
    # down; held; or turning to face him
    p.load(e_["st"]).push(2).emit("eq", f"jz {ea}_up")
    p.addi(e_["t"], 1)
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB).emit(f"call {L_YLIFE}")
    p.push(DOWN_FOR).load(e_["t"]).emit("lt", f"jz {ea}")
    p.set(e_["st"], 1).set(e_["stun"], 0)                          # (P46: tripped, it gets up with what it had)
    p.load(e_["hp"]).push(1).emit("lt", f"jz {ea}")
    p.set(e_["hp"], e_["T"]["hp"]).emit(f"jmp {ea}")
    p.mark(f"{ea}_up")
    p.load(e_["stun"]).emit(f"jz {ea}_free")
    p.addi(e_["stun"], -1).emit(f"jmp {ea}")
    p.mark(f"{ea}_free")
    p.load(PX).load(ex_).emit("sub").store(W["qx"]).load(PZ).load(ez_).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).load(e_["yaw"]).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    p.emit("dup").push(E_TURN).emit("swap", "lt", f"jz {ea}_t1")
    p.emit("drop").push(E_TURN)
    p.mark(f"{ea}_t1")
    p.emit("dup").push(-E_TURN).emit("lt", f"jz {ea}_t2")
    p.emit("drop").push(-E_TURN)
    p.mark(f"{ea}_t2")
    p.load(e_["yaw"]).emit("add").push(1023).emit("and").store(e_["yaw"])
    p.mark(ea)
    yard_ai(e_)
p.load(YSC).store(YSD).load(YHC).store(YHOT)
# THE CYLINDER: the mag knob's rounds. The last one gone, it is RELOAD
# frames before the gun is full again -- or a terminator thrown fills it
# at once (the launch): the fists load the gun.
rl_ = p.label("reload")
p.load(RLD).emit(f"jz {rl_}")
p.addi(RLD, -1)
p.load(RLD).emit(f"jz {rl_}_d", f"jmp {rl_}")
p.mark(f"{rl_}_d")
p.set(SHOTS, 0)
p.mark(rl_)
# THE BULLETS FLY in the fight's time (slowed, they are seen to), and
# land where the sight said they would
for k_, B_ in enumerate(BUL):
    nb = p.label("bul")
    p.load(B_["rem"]).emit(f"jz {nb}")
    p.load(B_["rem"]).push32(BULLET_V).emit("sub", "dup").push(1).emit("lt", f"jz {nb}_f")
    p.emit("drop").set(B_["rem"], 0)
    p.set(W["k"], k_).emit(f"call {L_LAND}", f"jmp {nb}")
    p.mark(f"{nb}_f")
    p.store(B_["rem"])
    p.mark(nb)

# ---- THE GRAMMAR (combat.Grammar, combat.resolve) ----------------------------
# Four actions on the face buttons: A carve (the string), B special, X jump,
# Y shoot. A CHORD is two buttons down within 3 frames of each other, read
# once, and neither then taps. A TAP of carve or special fires on release
# or at the fourth frame held, whichever comes first, if no chord took it.
# (The archive reads a tap as a release within 9 frames -- a keyboard's
# tap. On the Pocket a thumb holds a button longer than that, and every
# press read as a HOLD, which carve and special have no use for: on glass
# the string and the haymaker did nothing at all. Waiting out the chord
# window is all a tap needs to wait for.)
#   carve tap      the string (every tap swaps hands; the third a hook)   X
#   special tap    the haymaker                                           Y
#   carve+jump     the rear uppercut, a launcher                        A+X
#   shoot+special  the lead uppercut, a launcher                        Y+B
#   shoot          the GUN on release -- the CHARGED shot if held 26 frames
#                  (holding is the charge, so the shot cannot fire early)
#   jump+shoot     the gun
# (jump alone comes with the air layer.)
GTAP = {b: cart.var("g_tap_" + b) for b in ("carve", "special")}
# P18: THE RHYTHM's strings -- state: ((steady move, next), (wait move, next))
CMB = {1: ((1, 2), (2, 4)),                      # jab, then: cross / (wait) lead hook
       2: ((2, 3), (3, 0)),                      # jab cross, then: lead hook / (wait) rear hook
       3: ((6, 0), (6, 0)),                      # ...the rear uppercut, the launcher
       4: ((6, 0), (6, 0))}                      # (state 0, or a new string: the jab)
TAP_MAX, CHORD_SLOP = 9, 3
CHARGE = 26                     # combat.resolve: a shot held this long is charged
MOVE = {n: i for i, n in enumerate(PMN)}


def choose(mv_const=None, mv_cell_ops=None):
    """the move is decided at the input and BUFFERED (tear.py f.press)"""
    if mv_const is not None:
        p.push(mv_const)
    else:
        p.emit(*mv_cell_ops)
    p.store(F["bmv"])
    p.set(F["buf"], BUFFER)


p.addi(F["ltap"], 1)
lt_ = p.label("ltap")                             # P18: the rhythm counts from the END
p.load(ANIM).push(2).emit("eq", f"jz {lt_}")      # of the string's last blow: while
p.load(F["mv"]).push(MOVE["special"]).emit("eq", f"jz {lt_}_s", f"jmp {lt_}")   # one is
p.mark(f"{lt_}_s")                                # thrown (not the special, not a shot)
p.load(F["mv"]).push(MOVE["gun"]).emit("lt", f"jz {lt_}")   # the clock stands at zero
p.set(F["ltap"], 0)
p.mark(lt_)
# P30: THE STRING STANDS while a blow is out, while a button is held, and
# for the keep knob's frames after -- no beat to hit: mashed or slow, the
# count is the count.
# P32: ...and TIME SLOWED, THE PAD MOVES HIM. The string's lock (no walk,
# no turn, for 10 frames after its blow) was held on for as long as a
# button was: on the tape he held Up in the tank for 41 seconds of
# slowed time and stood still. Slowed, the clock is held just past the
# lock -- the count kept, his legs his own.
kp_ = p.label("keep")
p.load(SLOWON).emit(f"jz {kp_}_n")
p.set(F["ltap"], TURN_LOCK + 1)
p.mark(f"{kp_}_n")
knob(p, "keep").load(F["ltap"]).emit("lt", f"jz {kp_}")
p.set(F["c3"], 0)
p.mark(kp_)
p.load(F["buf"]).emit(f"jz {L['nobuf']}")
p.addi(F["buf"], -1)
p.load(F["buf"]).emit(f"jz {L['nobuf']}_x", f"jmp {L['nobuf']}")   # P18: a blow that
p.mark(f"{L['nobuf']}_x")                         # expired unthrown takes the string
p.set(F["c3"], 0)                                 # with it (or it would be skipped)
p.mark(L["nobuf"])
p.emit(f"call {GEST}", f"jmp {GEST}_end")
p.mark(GEST)
for b, bit in BTN:
    up, done = p.label("g_up"), p.label("g_d")
    if b in GTAP:
        p.set(GTAP[b], 0)
    p.emit("load 1").push(bit).emit("and", f"jz {up}")
    p.addi(GT[b], 1)
    if b in GTAP:          # held past the chord window, unchorded: it fires
        hd = p.label("g_hd")
        p.load(GC[b]).emit(f"jz {hd}_c", f"jmp {done}")
        p.mark(f"{hd}_c")
        p.load(F["sty"]).push(SQ_TARGET).emit("eq", f"jz {hd}_t", f"jmp {done}")
        p.mark(f"{hd}_t")                                  # (P18: targeting holds it --
        p.load(GT[b]).push(1 if L2 else CHORD_SLOP + 1).emit("eq", f"jz {done}")   # FOCUS -- and it
        p.set(GTAP[b], 1).set(GC[b], 1)                    # fires on release) (spent)
    p.emit(f"jmp {done}")
    p.mark(up)
    p.load(GT[b]).emit(f"jz {done}")                       # was it down?
    if b in GTAP:                     # released before that, unchorded: it fires
        nt = p.label("g_nt")
        p.load(GC[b]).emit(f"jz {nt}_c", f"jmp {nt}")
        p.mark(f"{nt}_c")
        p.set(GTAP[b], 1)
        p.mark(nt)
    if b == "shoot":                  # THE GUN, on release, unchorded: the
        ns = p.label("g_ns")          # charged shot past CHARGE frames held
        p.load(GC[b]).emit(f"jz {ns}_c", f"jmp {ns}")
        p.mark(f"{ns}_c")
        p.load(RLD).emit(f"jz {ns}_m", f"jmp {ns}")
        p.mark(f"{ns}_m")
        p.push(CHARGE - 1).load(GT[b]).emit("lt", f"jz {ns}_p")
        choose(MOVE["gun_charged"])
        p.addi(F["sec"], 1).emit(f"jmp {ns}")        # (P18: a shot in the string)
        p.mark(f"{ns}_p")
        choose(MOVE["gun"])
        p.addi(F["sec"], 1)
        p.mark(ns)
    p.set(GT[b], 0).set(GC[b], 0)
    p.mark(done)


def chord(a, b, move):
    """both fresh (down 1..3 frames), neither yet read as a chord"""
    no = p.label("g_ch")
    for x in (a, b):
        p.load(GC[x]).emit(f"jz {no}_{x}", f"jmp {no}")
        p.mark(f"{no}_{x}")
        p.load(GT[x]).emit(f"jz {no}")
        p.push(CHORD_SLOP + 1).load(GT[x]).emit("swap", "lt", f"jz {no}")
    p.set(GC[a], 1).set(GC[b], 1)
    choose(MOVE[move])
    p.mark(no)


# (P18: no chords -- the launchers come from the rhythm, and A is the dodge)
# P59 (the player: "the slide can be the special button, superman punch on jab during running too"): in the run,
# Y asks for the slide and X for the superman punch -- not the string's blows
rq_ = p.label("pkreq")
p.load(F["sty"]).push(1).emit("eq", f"jz {rq_}")
p.load(GTAP["special"]).emit(f"jz {rq_}_x")
p.set(GTAP["special"], 0).set(PARK_SLQ, 1)
# P84 (the player: "the lance is a land because it wants to get to land quick thats why its more associated
# with a slide"): Y IN THE AIR IS THE LANCE -- his body straight, feet first, DOWN, at once; and as it meets
# the ground it is the slide, through everything in its way. (Y waits for the ground: it was spent in the air.)
p.load(F["py"]).emit(f"jz {rq_}_x")
p.set(YLN, 1).set(YDV, 0)
p.push(-LANCE_V).load(F["pvy"]).emit("lt", f"jz {rq_}_x")
p.push(-LANCE_V).store(F["pvy"])
p.mark(f"{rq_}_x")
# P68 (the player: "the jab should be switched for a dive tackle roll"): X ON THE RUN IS THE DIVE. From the ground
# he throws himself flat along his line -- a quarter of a unit up, nine frames, a burst of pace -- and what stands
# in his way is TACKLED (below: his shoulder is a blow through those frames and the roll's first); he comes down
# into the roll (the flip's own, the speed kept, Down its brake) and up out of it running. The flip is spent in
# it; on the ground only. (P59's leap threw the jab; P66 to P67 it was the jab's arm over the stride.)
p.load(GTAP["carve"]).emit(f"jz {rq_}")
p.set(GTAP["carve"], 0)
# P84 (the player: "we can make it do a prowler like dive with a that acts differently depending if it
# grounded, jump or flip ... The area of effect can be a hand spring on first jump"): X IN THE AIR IS THE DIVE
# DOWN, onto where he lands, and what stands within its reach there is struck and down. From his FIRST JUMP it
# is a HANDSPRING: his hands take the ground (a unit and a half round them) and throw him up again, the flip
# still his. From a FLIP it is the SLAM: wider (2.2), and he comes down into the roll.
p.load(F["py"]).emit(f"jz {rq_}_gy")
p.load(YDV).load(YLN).emit("or", f"jz {rq_}_ad", f"jmp {rq_}")
p.mark(f"{rq_}_ad")
p.load(F["flipu"]).push(1).emit("add").store(YDV)                # (1 the handspring, 2 the slam)
p.set(LJMP, 1).set(PARK_DV, 1).set(PARK_RJS, 1)
p.push(-DIVE_DN).load(F["pvy"]).emit("lt", f"jz {rq_}")
p.push(-DIVE_DN).store(F["pvy"]).emit(f"jmp {rq_}")
p.mark(f"{rq_}_gy")
p.load(F["py"]).load(F["evf"]).emit("or", f"jz {rq_}_g", f"jmp {rq_}")
p.mark(f"{rq_}_g")
p.set(F["py"], 1).set(F["pvy"], PARK_DIVE_V).set(JV0, PARK_DIVE_V).set(F["spd"], PARK_SUPER_SPD).set(F["flipu"], 1)
p.set(GRISE, TAP_G).set(GFALL, TAP_G).set(LJMP, 1).push32(PARK_DIVE_K).store(LEAPK)
p.set(PARK_SPQ, PARK_DIVE_N).set(PARK_RJS, 1).set(F["con"], 0).set(PARK_DV, 1)
p.set(YCON, 0)
p.mark(rq_)
# the special: its own tap
sp = p.label("g_sp")
p.load(GTAP["special"]).emit(f"jz {sp}")          # (P30, layer 2: Y is the string's
# P44 (the player: "that jab can be held, and essentially you can
# select the next major special you want" -- MY READING of it, to be
# judged on glass): while X is DOWN a press of Y throws nothing; it
# STEPS THE CHOICE -- once the lead hook, twice the rear uppercut,
# three times the haymaker -- with a blink of the light each; and the
# choice is thrown when X is let go.
p.load(GT["carve"]).emit(f"jz {sp}_n")
p.load(SELN).push(3).emit("lt", f"jz {sp}_f")
p.addi(SELN, 1)
p.mark(f"{sp}_f")
p.set(LFLASH, 4).emit(f"jmp {sp}")
p.mark(f"{sp}_n")
choose(MOVE["special"])                           # TERMINATOR -- which, the launch says)
p.mark(sp)
p.load(SELN).emit(f"jz {sp}_r")
p.load(GT["carve"]).emit(f"jz {sp}_go", f"jmp {sp}_r")
p.mark(f"{sp}_go")
p.load(SELN).store(F["c3"]).set(SELN, 0)
choose(MOVE["special"])
p.mark(f"{sp}_r")
# the carve string
p.load(GTAP["carve"]).emit(f"jz {L['notap']}")
cx_ = p.label("ctxdo")
p.load(KNEAR).emit(f"jz {cx_}")
p.load(ANIM).push(2).emit("eq", f"jz {cx_}_a", f"jmp {cx_}")   # (mid-swing: a jab)
p.mark(f"{cx_}_a")
# (P38, his first tape of the world: he came to gate 5 with its key in
# the middle of a string -- fourteen jabs in ten seconds at a gate that
# stood outlined, every one "mid-swing: a jab", and it opened only when
# he stopped. In the world the jab that reaches a key or an open-able
# door is that, string or no string.)
p.load(KNEAR).push(1).emit("eq", f"jz {cx_}_g")
p.set(KEY, 1).set(LFLASH, 6).emit(f"jmp {cx_}_do")             # the key: his
p.mark(f"{cx_}_g")                                             # the gate: open
p.set(KEY, 0).addi(LVL, 1).set(LFLASH, 20)
for half in (0, 2):
    p.load(LVL).push(GT_N).emit("mul").push(int(GATE_T) - GT_N + half).emit("add")
    p.emit("dup", "loadi").push(int(CMAP)).emit("add", "dup", "loadi")
    p.emit("swap").store(CT["k"])
    p.emit("swap").push(1).emit("add", "loadi", "or")
    p.load(CT["k"]).emit("storei")
p.mark(f"{cx_}_do")
knob(p, "pick").store(PICK)
p.set(KNEAR, 0).set(WSPD, 0)
p.emit(f"jmp {L['notap']}")
p.mark(cx_)
# P18: THE RHYTHM. The gap since the string's last blow ENDED says which
# string this is: a tap during it or within STEADY keeps time; to PAUSE it
# is a WAIT; past that a new string. (A tap while the string's next blow
# still waits in the buffer is that same beat, not another: mashing does not
# skip ahead to the finisher.) (2 x state + wait) indexes CMB, each word a move and the next
# state (move | state << 4):
#   X X X X        jab, cross, lead hook, rear uppercut (the launcher)
#   X - X X        jab, (wait) lead hook, rear uppercut
#   X X - X        jab, cross, (wait) rear hook
# Shots may fill a wait; more than SEC_MAX of them and the string is lost.
# P30: THE COUNT (the player: "the number of times we press the jab it
# builds to a special terminator ... A player could in theory just button
# mash fast, and still get combos to work, not working off a specific time
# signature"). X is a jab, every time, the press's own frame; the launch
# counts it. No rhythm is read.
choose(MOVE["jab"])
p.mark(L["notap"])
p.emit("ret")
p.mark(f"{GEST}_end")
# P35: AIMING begins the frame B's hold passes the knob -- read here,
# after the buttons, so it is the SAME frame the tank is first let turn
# (a frame later, that first turn was a whole notch).
am_ = p.label("aim")
knob(p, "hold").load(GT["shoot"]).emit("lt", f"jz {am_}_n")
p.load(AIMED).emit(f"jz {am_}_e", f"jmp {am_}")
p.mark(f"{am_}_e")
p.load(F["sty"]).push(1).emit("eq", f"jz {am_}_s", f"jmp {am_}")
p.mark(f"{am_}_s")
p.load(HEAD).emit("dup").store(YAW).store(F["latch"])
p.set(TURNED, 0).set(AIMED, 1).set(ATURN, 0).emit(f"jmp {am_}")
p.mark(f"{am_}_n")                                     # (B up and no shot waiting: it is over)
p.load(GT["shoot"]).load(F["buf"]).emit("or", f"jz {am_}_c", f"jmp {am_}")
p.mark(f"{am_}_c")
p.set(AIMED, 0)
p.mark(am_)
# P53: INTO THE RUN WITH A DOWN, STANDING: the long jump is armed
ia_ = p.label("intorun")
p.load(F["sty"]).push(1).emit("eq").load(PSTY).push(1).emit("eq", "push 1", "xor", "and", f"jz {ia_}")
p.load(AHOLD).emit(f"jz {ia_}")
p.load(F["py"]).emit(f"jz {ia_}_g", f"jmp {ia_}")
p.mark(f"{ia_}_g")
p.push(int(0.03 * ONE)).load(F["spd"]).emit("lt", f"jz {ia_}_s", f"jmp {ia_}")
p.mark(f"{ia_}_s")
p.set(CHG, 1).set(CHGN, 0).set(LJARM, 1)
p.mark(ia_)
p.load(F["sty"]).store(PSTY)
# P52: THE RUN'S JUMP, ON ITS RELEASE: a tap the running jump, held the long jump
ch_ = p.label("charge")
# P58: STRONG PLATFORMING. Off an edge (not jumped), for PARK_COYOTE frames a jump is still a jump from the
# ground -- the run jumps on A's release, and a press begun on the edge used to be lost as he ran off it.
# And an A pressed in the air with the flip spent is remembered PARK_BUFFER frames: he lands, and it is a
# press then (still held, it charges; let go already, he jumps at once).
cy_ = p.label("coyote")
p.load(F["py"]).emit(f"jz {cy_}_g")
p.load(PARK_CYT).emit(f"jz {cy_}_b")
p.addi(PARK_CYT, -1).emit(f"jmp {cy_}_b")
p.mark(f"{cy_}_g")
p.set(PARK_CYT, PARK_COYOTE).set(PARK_FLP, 0).set(PARK_VKD, 0)
p.load(PARK_JBT).emit(f"jz {cy_}_b")
p.load(F["sty"]).push(1).emit("eq", f"jz {cy_}_b")
p.set(CHG, 1).set(CHGN, 0).set(PARK_JBT, 0)
p.mark(f"{cy_}_b")
p.load(PARK_JBT).emit(f"jz {cy_}")
p.addi(PARK_JBT, -1)
p.mark(cy_)
p.load(CHG).emit(f"jz {ch_}")
p.load(F["py"]).load(F["sty"]).push(1).emit("eq").push(1).emit("xor", "or", f"jz {ch_}_g")
p.load(F["sty"]).push(1).emit("eq", f"jz {ch_}_x")
p.load(PARK_CYT).emit(f"jz {ch_}_x", f"jmp {ch_}_g")
p.mark(f"{ch_}_x")
p.set(CHG, 0).emit(f"jmp {ch_}")                              # (off an edge, or out of the run: no jump)
p.mark(f"{ch_}_g")
p.set(CHGN, 0).emit(f"jmp {ch_}_go")
p.load(AHOLD).emit(f"jz {ch_}_go")
p.load(AHOLD).store(CHGN).emit(f"jmp {ch_}")                  # (glass frames: held long, time slows, as for any button)
p.mark(f"{ch_}_go")
p.set(PARK_CYT, 0)                                        # (a jump spends the edge's grace)
p.load(F["py"]).emit(f"jz {ch_}_up")                      # (from the air, within it: up from where he is)
p.set(CHG, 0)
p.emit(f"jmp {ch_}_lt")
p.mark(f"{ch_}_up")
p.set(CHG, 0).set(F["py"], 1)
p.mark(f"{ch_}_lt")
# P53 (the player: "the long jump would be if jump is held and the
# player enters parkour from stationary"): it is the long jump when A
# went down with him standing in the run -- or he went into the run
# with A down -- and he has the pace of a run-up when he lets go
p.push(LJ_HOLD - 1).load(CHGN).emit("lt", f"jz {ch_}_tap")          # (P55: held, the long jump)
knob(p, "jump").push(LONG_K).emit("mulq", "dup").store(F["pvy"]).store(JV0)
p.set(GRISE, LONG_G).set(GFALL, LONG_G).set(LJMP, 1).push32(_leapk(LONG_V0)).store(LEAPK).emit(f"jmp {ch_}")
p.mark(f"{ch_}_tap")
knob(p, "jump").push(TAP_K).emit("mulq", "dup").store(F["pvy"]).store(JV0)
p.set(GRISE, TAP_G).set(GFALL, PARK_FALL if PARK else TAP_G).set(LJMP, 0).push32(_leapk(TAP_V0)).store(LEAPK)
p.mark(ch_)
# P59: THE LONG JUMP ON DOWN. In the run, on the ground, Down held charges it (the landing shown, further each
# frame); let go, he goes -- low and flat, the long jump's own pull
# THE JUMP: X's press, at once -- unless A is down (carve+jump launches)
jp = p.label("jump")
p.load(APEND).emit(f"jz {jp}")                # (P33: the press, latched: read once)
p.set(APEND, 0)
if DOWN_STILL:
    # G2 (the player: "when the player is grounded make sure it cannot move or drift based on controls"): ON HIS BACK
    # AND GETTING UP A PRESS OF A IS SPENT -- no jump, no flip, no dodge out of the floor; the blow's own slide is all
    if FILM:
        p.load(OLDF).emit(f"jz {jp}_nf", f"jmp {jp}_ok")
        p.mark(f"{jp}_nf")
    p.load(F["hs"]).emit(f"jz {jp}_ok")
    p.load(YPK).push(3).emit("eq", f"jz {jp}_ok", f"jmp {jp}")
    p.mark(f"{jp}_ok")
p.load(F["py"]).load(F["acmb"]).emit("or", f"jz {jp}_g", f"jmp {jp}_fl")   # aloft: flip?
p.mark(f"{jp}_cy")
p.mark(f"{jp}_g")
p.load(F["sty"]).push(1).emit("eq", f"jz {jp}_nc")
p.set(CHG, 1).set(CHGN, 0)
p.push(int(0.03 * ONE)).load(F["spd"]).emit("lt", "push 1", "xor").store(LJARM)   # (P53: from a stand, the long jump)
p.load(F["evk"]).push(ROLL_K).emit("eq", f"jz {jp}")          # (out of a roll: the roll is over now)
p.load(F["evf"]).emit(f"jz {jp}")
p.set(F["evf"], 0).set(F["evk"], 0).emit(f"jmp {jp}")
p.mark(f"{jp}_nc")
p.load(F["evk"]).push(ROLL_K).emit("eq", f"jz {jp}_nr")      # (not "and" with evf: that is a bit, not a truth)
p.load(F["evf"]).emit(f"jz {jp}_nr")
p.set(F["evf"], 0).set(F["evk"], 0)
p.mark(f"{jp}_nr")
dg_ = p.label("dodge")                           # P18: THE DODGE is A in the tank
p.load(F["sty"]).push(SQ_TARGET).emit("eq")      # and in targeting -- the way the
p.load(F["sty"]).push(0).emit("eq", "or", f"jz {dg_}")   # pad points, or back
p.load(F["uwin"]).emit(f"jz {dg_}_u")            # (a launcher's window: A follows
p.emit(f"call {L_FOE}")                          # the body up instead)
p.load(F["foe"]).push(0).emit("lt", f"jz {dg_}")
p.mark(f"{dg_}_u")
p.load(F["evf"]).emit(f"jz {dg_}_a", f"jmp {jp}")
p.mark(f"{dg_}_a")
dcn = p.label("dcan")                            # it CANCELS a swing's recovery
p.load(ANIM).push(2).emit("eq", f"jz {dcn}")     # (not its windup or live frames:
p.load(AF)                                       # a blow thrown is thrown)
row(PMT, F["mv"], "endact")
p.emit("lt", f"jz {dcn}_r", f"jmp {jp}")
p.mark(f"{dcn}_r")
p.set(ANIM, 0)
p.mark(dcn)
# P75 (the player: "down a in the tank should be back dodge, just a in tank is quick turn"): A ALONE is the quick
# turn; with Down it is the dodge back, as with any way held it is the dodge that way. (Locked, his facing is the
# lock's: there A alone is still the dodge back.)
p.emit("load 1").push(15).emit("and").load(LOCK).emit("or", f"jz {dg_}_q", f"jmp {dg_}_nq")
p.mark(f"{dg_}_q")
p.set(QT, 512).set(WSPD, 0).emit(f"jmp {jp}")
p.mark(f"{dg_}_nq")
p.set(F["evk"], 5).push(512).store(W["qx"])      # none held: back
held(15)
p.emit(f"jz {dg_}_go")
p.push(int(OCTANT)).emit("load 1").push(15).emit("and", "add", "loadi").store(W["qx"])
for bit, k in ((spec.PAD_UP, 4), (spec.PAD_DOWN, 5), (spec.PAD_LEFT, 6), (spec.PAD_RIGHT, 7)):
    nb = p.label("dd")                           # (its shape: the last axis read)
    held(bit)
    p.emit(f"jz {nb}")
    p.set(F["evk"], k)
    p.mark(nb)
p.mark(f"{dg_}_go")
_dodge_f = QD_F if LAB else DODGE_F


def _dodge_pace():
    return knob(p, "dodge").push(int(round(BODY_W * ONE / QD_F))).emit("mulq")
    return knob(p, "dodge") if BASE else p.push(DODGE_V)
p.set(F["evt"], _dodge_f).set(F["evf"], _dodge_f)
p.load(YAW).load(W["qx"]).emit("add").push(1023).emit("and").store(W["qx"])
sin_of(p, cell=W["qx"])
_dodge_pace().emit("mulq").push(0).emit("swap", "sub", "dup").store(F["evx"]).store(F["vx"])
sin_of(p, 256, cell=W["qx"])
_dodge_pace().emit("mulq", "dup").store(F["evz"]).store(F["vz"])
p.set(EVW, 1)                                 # (P33: a dodge, to be stopped at its end)
p.emit(f"jmp {jp}")
p.mark(dg_)
p.load(F["uwin"]).emit(f"jz {jp}_p")
p.emit(f"call {L_FOE}")                          # the jump-cancel: a body aloft?
p.emit(f"jmp {jp}_p")                         #  is aloft -- so the cancel is never begun)
p.mark(f"{jp}_c")
p.set(F["acmb"], ACMB_F).set(F["pvy"], 0).set(F["uwin"], 0).set(F["py"], 1)
p.set(ANIM, 0)                                   # P18: the follow CANCELS the launcher's
                                                 # recovery -- a juggle at jump height is
                                                 # over before the uppercut's 22 frames are
p.emit(f"jmp {jp}")
p.mark(f"{jp}_p")
p.load(ANIM).push(2).emit("eq", f"jz {jp}_j", f"jmp {jp}")   # not mid-swing
p.mark(f"{jp}_j")
knob(p, "jump").store(F["pvy"])               # A is the jump, in the boxer too; the
p.set(F["py"], 1)                             # flip is the second press, in the air
# P31: THE BOXER'S STRAFE JUMP (the player: "For the boxer, the jumps
# should be like a strafe jump in the four directions"; on the tape all
# 21 of his jumps in the stance had the pad held). With the pad, the
# jump THROWS him that way on his cross -- lower than the jump, at the
# sjump knob's pace, faster than his step -- still facing as he was.
sj_ = p.label("sjump")
p.load(F["sty"]).push(2).emit("eq", f"jz {jp}")
p.set(SJD, 0)
for bit_, k_ in ((spec.PAD_UP, 1), (spec.PAD_DOWN, 2), (spec.PAD_LEFT, 3), (spec.PAD_RIGHT, 4)):
    nb_ = p.label("sjd")
    held(bit_)
    p.emit(f"jz {nb_}")
    p.set(SJD, k_)
    p.mark(nb_)
p.load(SJD).emit(f"jz {jp}")
# P48: THE BOXER'S FLIP: one press, the way the pad points on his
# cross -- the flip's own tuck or cartwheel, low (its rise a third
# of a unit), over in a quarter of a second, and down exactly two of
# his widths from where he left the floor (the strafe jump's rule:
# thrown, nothing takes from it, and it lands stopped). No second.
p.set(F["pvy"], QF_V0)
p.push(int(SJ_TURN)).load(SJD).emit("add", "loadi").load(F["latch"]).emit("add").store(W["qx"])
knob(p, "dodge").push(int(round(QF_W * BODY_W * ONE / QF_T))).emit("mulq").store(W["qy"])
sin_of(p, cell=W["qx"])
p.load(W["qy"]).emit("mulq").push(0).emit("swap", "sub", "dup").store(F["evx"]).store(F["vx"])
sin_of(p, 256, cell=W["qx"])
p.load(W["qy"]).emit("mulq", "dup").store(F["evz"]).store(F["vz"])
p.load(SJD).push(1).emit("sub").store(F["evk"]).set(F["evt"], QF_T).set(F["evf"], QF_T).set(F["flipu"], 1)
p.emit(f"jmp {jp}")
p.set(F["pvy"], JUMP_V0).set(F["py"], 1)
p.load(F["sty"]).push(2).emit("eq", f"jz {jp}")   # P18: THE BOXER -- a direction with
p.emit(f"jmp {jp}_f2g")                           # the jump flips that way at once.
                                                  # (The run jumps; its flip is the
                                                  # second press -- below.)
# P10: THE FLIP -- a second A in the air, once a jump: forward from the run,
# any of four ways from the boxing stance (the archive's one-axis rule)
p.mark(f"{jp}_fl")
p.load(F["acmb"]).emit(f"jz {jp}_c1", f"jmp {jp}_c2")
p.mark(f"{jp}_c1")
p.load(F["sty"]).push(1).emit("eq", f"jz {jp}_c2")
p.load(PARK_CYT).emit(f"jz {jp}_c2", f"jmp {jp}_cy")
p.mark(f"{jp}_c2")
# P25: THE WALL JUMP (the player: "would be cool if we could do a wall
# jump"). A in the air with a wall just touched: he kicks off it -- thrown
# straight back from the wall at WJ_KICK, keeping what he had along it,
# turned to face the way he is thrown (his heading mirrored in the
# wall), up again with the flip's rise and its tuck. Twice an air, so a
# narrow street is two walls to climb between, and no more.
wj_ = p.label("walljump")
p.load(WALLT).emit(f"jz {wj_}")
p.load(WJN).push(WJ_MAX).emit("lt", f"jz {wj_}")
# P87 (the player: "the wall jump needs fixing, any of the directions of wall, jump onto wall is verticle with
# a second clickable being the returned back flip. flip onto wall is return flip"): ANY wall he has touched,
# whichever way it faces and however he came at it. Come to it from a JUMP (the flip still his), A is the kick
# STRAIGHT UP it -- and the wall is his for forty frames more, where A again is the RETURN FLIP: thrown back
# off it, his heading mirrored in it, the flip's rise and tuck. Come to it from a FLIP, A is the return flip
# at once. Two an air, as P86; the return flip is his flip, spent.
wv_ = p.label("wallup")
p.load(WJN).load(F["flipu"]).emit("or", f"jz {wv_}", f"jmp {wv_}_r")
p.mark(wv_)
p.addi(WJN, 1).set(WALLT, 40).set(F["pvy"], PARK_UPKICK).set(PARK_VKD, 1).set(YDV, 0).set(YLN, 0)
p.emit(f"jmp {jp}")
p.mark(f"{wv_}_r")
p.addi(WJN, 1).set(WALLT, 0)
# P86 (the player: "The walls should be treated like floors, two jumps at max then gravity changes back to the
# floor. think of those as mirrors"): a wall is a floor stood on end -- a jump from it and a flip from it, two,
# mirrored; then the walls give nothing, and he comes down to the floor. The dive and the lance are his again.
p.set(YDV, 0).set(YLN, 0)
p.set(PARK_FLP, 0)                                                # (a kick's throw is its own)
p.load(F["vx"]).store(F["evx"]).load(F["vz"]).store(F["evz"])
p.load(WALLA).push(1).emit("and", f"jz {wj_}_z")
p.push(0).load(WSX).push(WJ_KICK).emit("mul", "sub").store(F["evx"])
p.push(0).load(YAW).emit("sub").push(1023).emit("and").store(YAW)
p.mark(f"{wj_}_z")
p.load(WALLA).push(2).emit("and", f"jz {wj_}_g")
p.push(0).load(WSZ).push(WJ_KICK).emit("mul", "sub").store(F["evz"])
p.push(512).load(YAW).emit("sub").push(1023).emit("and").store(YAW)
p.mark(f"{wj_}_g")
p.load(F["evx"]).store(F["vx"]).load(F["evz"]).store(F["vz"])
p.load(YAW).emit("dup").store(F["latch"]).store(F["cgr"])
p.set(F["evk"], 0).set(F["evt"], WJ_FRAMES).set(F["evf"], WJ_FRAMES)   # (the throw lasts
p.set(F["pvy"], PARK_KICKV if PARK else FLIP_V).set(F["flipu"], 1)    # the long flip's 24
p.emit(f"jmp {jp}")                                                   # frames: 7.2 across)
p.mark(wj_)
p.load(F["flipu"]).emit(f"jz {jp}_nb")
p.set(PARK_JBT, PARK_BUFFER)
p.mark(f"{jp}_nb")
p.load(F["acmb"]).load(F["evf"]).emit("or").load(F["flipu"]).emit("or", f"jz {jp}_f1", f"jmp {jp}")
p.mark(f"{jp}_f1")
p.load(ANIM).push(2).emit("eq", f"jz {jp}_f2", f"jmp {jp}")
p.mark(f"{jp}_f2")
# P18: THE DOUBLE JUMP ("think Crash Bandicoot"): the second press in the
# air flips the way the pad points -- or, with no direction, straight up
# again, keeping the way he was going.
held(15)
p.emit(f"jz {jp}_dj", f"jmp {jp}_dir")
p.mark(f"{jp}_f2g")                               # (the boxer, on the ground: no
held(15)                                          # direction is the plain jump)
p.emit(f"jz {jp}")
p.mark(f"{jp}_dir")
# P18: ANY DIRECTION -- "the platformer feel: leap over crowds and land
# where I want". The pad's eight ways (OCTANT), from the boxer's cross, or
# in the run from the target -- Up flips OVER it. The shape is the last axis
# held (a tuck forward, back, a cartwheel either side).
fl_dir = W["qz"]
p.load(YAW).store(W["oy"])
p.load(F["sty"]).push(1).emit("eq", f"jz {jp}_fr")
p.load(F["tgt"]).emit(f"jz {jp}_fr")              # (P20: the free run, his own way)
p.load(F["tgt"]).push(1).emit("sub").store(F["brg"]).emit(f"call {L_BRG}")
p.load(F["brg"]).store(W["oy"])
p.mark(f"{jp}_fr")
p.set(fl_dir, 0)
for bit, k in ((spec.PAD_DOWN, 1), (spec.PAD_LEFT, 2), (spec.PAD_RIGHT, 3)):
    nb = p.label("fd")
    held(bit)
    p.emit(f"jz {nb}")
    p.set(fl_dir, k)
    p.mark(nb)
p.mark(f"{jp}_go")
p.load(fl_dir).store(F["evk"])
for k, (spd_, n) in enumerate(FLIPS):                # the flip's speed and length
    nk = p.label("fk")
    p.load(fl_dir).push(k).emit("eq", f"jz {nk}")
    p.push(spd_).store(W["qy"]).set(F["evt"], n).set(F["evf"], n)
    p.mark(nk)
# its direction: the frame (the cross, or the target) turned by the pad
p.push(int(OCTANT)).emit("load 1").push(15).emit("and", "add", "loadi")
p.load(W["oy"]).emit("add").push(1023).emit("and").store(W["qx"])
sin_of(p, cell=W["qx"])
p.load(W["qy"]).emit("mulq").push(0).emit("swap", "sub", "dup").store(F["evx"]).store(F["vx"])
sin_of(p, 256, cell=W["qx"])
p.load(W["qy"]).emit("mulq", "dup").store(F["evz"]).store(F["vz"])
p.emit(f"jmp {jp}_up")
p.mark(f"{jp}_dj")                                # straight up again, as he was going
p.set(F["evk"], 0).set(F["evt"], FLIPS[0][1]).set(F["evf"], FLIPS[0][1])
p.load(F["vx"]).store(F["evx"]).load(F["vz"]).store(F["evz"])
p.mark(f"{jp}_up")
p.load(F["sty"]).push(1).emit("eq").store(PARK_FLP)
# P55, the player: "the second flip jump ... should drop more immediately for targeted landing": it rises as
# it did, and comes down near twice as hard)
p.set(GRISE, JUMP_RISE).set(GFALL, FLIP_FALL).set(JV0, LEAP_TOP).set(LJMP, 0).push32(LEAPK_D).store(LEAPK)
p.set(EVW, 0)
p.set(F["pvy"], FLIP_V).set(F["flipu"], 1)
p.mark(jp)

# ---- stunned: no will of his own, only the blow's momentum ------------------
p.load(F["hs"]).emit(f"jz {L['hurt']}_no")
p.addi(F["hs"], -1).set(ANIM, 3).set(F["buf"], 0)
p.addi(YPT, 1)
if DOWN_STILL:
    # G3 (the player: "there should be invulnerability enough to at minimum hit a slow mo"): UP OFF THE FLOOR HE IS
    # UNTOUCHABLE for the hold knob's frames and UP_SPARE more -- long enough to hold a button into slowed time before
    # anything can land (they count on the world's clock, as a dodge's do)
    gu_ = p.label("getupif")
    if FILM:
        p.load(OLDF).emit(f"jz {gu_}_nf", f"jmp {gu_}")
        p.mark(f"{gu_}_nf")
    p.load(F["hs"]).emit(f"jz {gu_}_z", f"jmp {gu_}")
    p.mark(f"{gu_}_z")
    # G4 (the player, of his death on floor 14 -- reeling, then struck dead the frame the reel ended: "yeah that was
    # one"): AND FREE OF ANY REEL, high or low, the same -- the first frame his own is never the frame he is struck
    p.load(YPK).emit(f"jz {gu_}")
    knob(p, "hold").push(UP_SPARE).emit("add").store(IFR)
    p.mark(gu_)
p.emit(f"jmp {L['motion']}")
p.mark(f"{L['hurt']}_no")

# ---- tank turn -- frozen while a strike button is held: the D-pad is then
# choosing where the strike goes, and must not spin the frame it is
# measured from (tear.py _tank, `charging`)
# ---- P10: the style, from the shoulder ------------------------------------
mvl = p.label("mvl")
cmt = W["dc"]                                    # committed: a swing before its
p.set(cmt, 0)                                    # recovery (stun never gets here)
p.load(ANIM).push(2).emit("eq", f"jz {mvl}_c")
p.load(AF)
row(PMT, F["mv"], "endact")
p.emit("lt", f"jz {mvl}_c")
p.set(cmt, 1)
p.mark(f"{mvl}_c")
# ---- P20: THE FREE RUN (the player, 2026-11-21: "left shoulder held and
# double clicking right shoulder to hold does the fast running without a
# target"). With L held, a second press of R within RUN_DT frames of the
# first is the run with no lock -- held as long as both are. Steered as the
# tank steers (Left/Right turn, Up drives), at the run's speed.
fr_ = p.label("frun")
# P24: THE RUN IS L, TWICE (the player: "single click hold is boxing ...
# doubble click hold is running parkour"). L going down within the
# dclick knob's frames of its last going down is the run, for as long as
# it is held; any other press of L is the boxer.
p.load(RDT).push(255).emit("lt", f"jz {fr_}_s")
p.addi(RDT, 1)                               # frames since L last went down
p.mark(f"{fr_}_s")
held(spec.PAD_L)
p.emit(f"jz {fr_}_no")
p.load(PVE).push(spec.PAD_L).emit("and", f"jz {fr_}_dn", f"jmp {fr_}")   # still held
p.mark(f"{fr_}_dn")
p.load(RDT)
knob(p, "dclick").emit("lt", f"jz {fr_}_1")
p.set(FRUN, 1)
p.mark(f"{fr_}_1")
p.set(RDT, 0).emit(f"jmp {fr_}")
p.mark(f"{fr_}_no")
p.set(FRUN, 0)
p.mark(fr_)
# ---- P11: THE LOCK, held on R (f_tgt = its slot + 1; 0 is none) -----------
lk = p.label("lock")
held(spec.PAD_R)
p.emit(f"jz {lk}_off")
p.load(FRUN).emit(f"jz {lk}_on", f"jmp {lk}_off")   # P20: the free run locks nothing
p.mark(f"{lk}_on")
p.load(F["tgt"]).emit(f"jz {lk}_new")
p.push(int(DS) + DF["st"] - NF).load(F["tgt"]).push(NF).emit("mul", "add")
p.emit("loadi").push(3).emit("lt", f"jz {lk}_new", f"jmp {lk}_cy")   # still standing
p.mark(f"{lk}_new")                              # none, or it fell: the nearest
p.emit(f"call {L_NEAR}")
p.load(F["foe"]).push(1).emit("add").store(F["tgt"]).emit(f"jmp {lk}_cy")
p.mark(f"{lk}_off")
p.set(F["tgt"], 0)
p.mark(f"{lk}_cy")
# a left/right FLICK (its edge) in the tank moves the lock by bearing: right
# to the next bearing up, left to the next down (tear.py's sort, its order)
held(spec.PAD_UP | spec.PAD_DOWN | spec.PAD_LEFT | spec.PAD_RIGHT)
p.emit("dup").load(F["lrp"]).push(-1).emit("xor", "and").store(W["qy"])   # the edges
p.store(F["lrp"])
p.load(F["tgt"]).emit(f"jz {lk}_pl")
p.load(F["sty"]).push(SQ_TARGET).emit("eq", f"jz {lk}_pl")   # (P18: targeting's)
p.load(W["qy"]).push(spec.PAD_LEFT | spec.PAD_RIGHT).emit("and", f"jz {lk}_pl")
p.load(F["tgt"]).push(1).emit("sub").store(F["brg"]).emit(f"call {L_BRG}")
p.load(F["brg"]).store(W["head"])                # its bearing
p.push(1024).store(W["dmg"])                     # the best gap so far
p.load(F["tgt"]).store(W["stop"])                # ...and who
for d in range(0 if PALACE else 3):   # (ASCENSION A4: in the palace the archive's three are gone, st 4, every frame -- the body is nothing)
    nx = p.label("cy")
    p.load(F["tgt"]).push(d + 1).emit("eq", f"jz {nx}_a", f"jmp {nx}")
    p.mark(f"{nx}_a")
    p.load(dslot(d, "st")).push(3).emit("lt", f"jz {nx}")
    p.set(F["brg"], d).emit(f"call {L_BRG}")
    p.load(W["qy"]).push(spec.PAD_RIGHT).emit("and", f"jz {nx}_l")
    p.load(F["brg"]).load(W["head"]).emit("sub", f"jmp {nx}_g")
    p.mark(f"{nx}_l")
    p.load(W["head"]).load(F["brg"]).emit("sub")
    p.mark(f"{nx}_g")
    p.push(1023).emit("and", "dup").load(W["dmg"]).emit("lt", f"jz {nx}_f")
    p.store(W["dmg"]).set(W["stop"], d + 1).emit(f"jmp {nx}")
    p.mark(f"{nx}_f")
    p.emit("drop")
    p.mark(nx)
p.load(W["stop"]).store(F["tgt"])
# P18: TARGETING IS PLANTED -- squared up to it every frame (and so the
# operator's AIM shot, which waits for the plant, frames it)
p.mark(f"{lk}_pl")
p.set(F["plc"], 0)
p.load(F["tgt"]).emit(f"jz {lk}_e")              # (R let go this frame: he keeps the
                                                 # target's bearing -- the plant read
                                                 # "slot -1" and spun him, on glass)
p.load(F["sty"]).push(SQ_TARGET).emit("eq", f"jz {lk}_e")
p.set(F["plc"], PLANT_HOLD)
p.load(F["tgt"]).push(1).emit("sub").store(F["brg"]).emit(f"call {L_BRG}")
p.load(F["brg"]).store(YAW)
# ...and Up/Down step the shot: 0 high (the head), 1 mid, 2 low (the legs)
for bit, dv in ((spec.PAD_UP, -1), (spec.PAD_DOWN, 1)):
    nb = p.label("ah")
    p.load(W["qy"]).push(bit).emit("and", f"jz {nb}")
    p.load(F["aimh"]).push(dv).emit("add", "dup").push(0).emit("lt", f"jz {nb}_lo")
    p.emit("drop", f"jmp {nb}")
    p.mark(f"{nb}_lo")
    p.emit("dup").push(3).emit("lt", f"jz {nb}_hi")
    p.store(F["aimh"]).emit(f"jmp {nb}")
    p.mark(f"{nb}_hi")
    p.emit("drop")
    p.mark(nb)
p.mark(f"{lk}_e")

# P18: THE STANCE IS THE SHOULDERS. Neither: the tank. R: targeting. L:
# the boxer. Both: the run. A committed swing keeps the stance it began in.
stn = p.label("stance")
p.load(cmt).emit(f"jz {stn}_c", f"jmp {stn}")
p.mark(f"{stn}_c")
p.push(1).load(FRUN).emit(f"jz {stn}_f", f"jmp {stn}_l")   # P20: the free run
p.mark(f"{stn}_f")
p.emit("drop")
p.push(0).load(F["tgt"]).emit(f"jz {stn}_t")
p.emit("drop").push(SQ_TARGET)
p.mark(f"{stn}_t")
held(spec.PAD_L)
p.emit(f"jz {stn}_l")
p.emit("dup").push(SQ_TARGET).emit("eq", f"jz {stn}_b")
p.emit("drop").push(1).emit(f"jmp {stn}_l")      # L and R: the run
p.mark(f"{stn}_b")
p.emit("drop").push(2)                           # L alone: the boxer
p.mark(f"{stn}_l")
p.emit("dup").load(F["sty"]).emit("eq", f"jz {stn}_ch")
p.emit("drop", f"jmp {stn}")
p.mark(f"{stn}_ch")                              # a new stance
p.load(F["sty"]).push(1).emit("and", f"jz {stn}_nr")    # P18: out of a locked one
p.emit("dup").push(1).emit("and", f"jz {stn}_r", f"jmp {stn}_nr")   # (1, 3) into a free
p.mark(f"{stn}_r")                               # one (0, 2): he faces where the
p.load(F["cgr"]).store(YAW)                      # target was -- the boxer's cross too
p.mark(f"{stn}_nr")
p.emit("dup").store(F["sty"])
p.emit("dup").push(2).emit("eq", f"jz {stn}_nb")
p.load(YAW).store(F["latch"])                    # the boxer: this cross, held
knob(p, "carry").emit(f"jz {stn}_nc")        # (none at 0: the step as it was)
for v_, a_, b_ in ((F["vx"], AR["ox"], PRVX), (F["vz"], AR["oz"], PRVZ)):
    p.load(a_).load(b_).emit("sub")
    knob(p, "carry").emit("mulq").store(v_)
p.mark(f"{stn}_nc")
p.mark(f"{stn}_nb")
p.push(SQ_TARGET).emit("eq", f"jz {stn}")
p.set(F["aimh"], 1)                              # targeting opens on the body
p.mark(stn)

tk = p.label("turn")
p.push(0).load(QT).emit("lt", f"jz {tk}_nq")   # round, a knob's worth a frame, and
p.load(QT)                                     # nothing else turns him meanwhile
knob(p, "qturn")
p.emit("over", "over", "lt", f"jz {tk}_q1")
p.emit("drop", f"jmp {tk}_q2")
p.mark(f"{tk}_q1")
p.emit("swap", "drop")
p.mark(f"{tk}_q2")
p.emit("dup").load(YAW).emit("add").push(1023).emit("and").store(YAW)
p.load(QT).emit("swap", "sub").store(QT)
p.emit(f"jmp {tk}")
p.mark(f"{tk}_nq")
p.load(F["sty"]).emit(f"jz {tk}_t", f"jmp {tk}")   # (the styles steer themselves)
p.mark(f"{tk}_t")
p.load(LOCK)                                   # P37: and with R held alone, target or none)
p.load(PLANT).emit("or")
p.emit(f"jz {tk}_lk", f"jmp {tk}")
p.mark(f"{tk}_lk")
p.load(ANIM).push(2).emit("eq", f"jz {tk}_sw", f"jmp {tk}")   # P30: nor between a
p.mark(f"{tk}_sw")                             # string's blows -- the pad was their step)
p.load(F["c3"]).emit(f"jz {tk}_sl")
p.push(TURN_LOCK).load(F["ltap"]).emit("lt", f"jz {tk}")
p.mark(f"{tk}_sl")
# P32: the tank does not turn with a face button down -- the pad is then
# a blow's way -- but TIME SLOWED the button is the hold, and he steers.
# P33: exactly: a button FRESHLY down (not yet past the hold knob) still
# makes the pad its blow's way, in slowed time as in running time -- or
# Left + A, slowed, dodged AND turned him. Only a button held past the
# knob lets him steer.
# P34: ...nor with a blow waiting to be thrown. The gun fires as B comes
# UP, and on that frame the button was no longer down: with Left still
# held the tank turned a notch before the shot left -- five degrees off
# the line the sight had just shown.
p.load(F["buf"]).emit(f"jz {tk}_nb", f"jmp {tk}")
p.mark(f"{tk}_nb")
p.push(0)
for cell_ in (GT["carve"], GT["special"], GT["shoot"], AHOLD):
    p.push(0).load(cell_).emit("lt")                          # down...
    knob(p, "hold").load(cell_).emit("lt").push(1).emit("xor", "and", "or")   # ...and not past the hold
p.emit(f"jz {tk}_go", f"jmp {tk}")
p.emit("load 1").push(spec.PAD_A | spec.PAD_B | spec.PAD_X | spec.PAD_Y)
p.emit("and", f"jz {tk}_go", f"jmp {tk}")
p.mark(f"{tk}_go")
# P35: AIMING, THE TURN STARTS FINE. The tank's notch (14: five degrees)
# is half a unit of wall at six units -- a key is 0.9 across. Aiming, a
# turn's first frame is 1, its second 2, and so on up to the tank's own:
# a tap is a degree or two, a hold sweeps as fast as ever.
at_ = p.label("aimturn")
knob(p, "turn").store(W["dg"])
p.load(AIMED).emit(f"jz {at_}")
held(spec.PAD_LEFT | spec.PAD_RIGHT)
p.emit(f"jz {at_}_z")
p.addi(ATURN, 1)
p.load(ATURN).load(W["dg"]).emit("lt", f"jz {at_}")
p.load(ATURN).store(W["dg"]).emit(f"jmp {at_}")
p.mark(f"{at_}_z")
p.set(ATURN, 0)
p.mark(at_)
p.if_pad(spec.PAD_LEFT, lambda q: q.load(YAW).load(W["dg"]).emit("add").store(YAW))
p.if_pad(spec.PAD_RIGHT, lambda q: q.load(YAW).load(W["dg"]).emit("sub").store(YAW))
p.load(YAW).push(1023).emit("and").store(YAW)
p.mark(tk)

def box_step(tag):
    """the boxer's four steps on the latched cross, a frame: his step's velocity eased by its friction and driven by
    the pad, the step's way (kdir), and the stride's clock -- here, and (ASCENSION S1) under a plain shot's frames"""
    (knob(p.push(BOX_FR).store(W["qx"]), "boxstep") if L1
     else p.push(BOX_FR).store(W["qx"]).push(BOX_RATE)).store(W["qz"])
    for vel, plus, neg in ((F["vx"], 0, True), (F["vz"], 256, False)):
        p.load(vel).load(W["qx"]).emit("mulq").store(vel)
        # + (forward * (up - down) + left * (left - right)) * rate; left = fwd(+256)
        for bit, off, sgn in ((spec.PAD_UP, 0, 1), (spec.PAD_DOWN, 0, -1),
                              (spec.PAD_LEFT, 256, 1), (spec.PAD_RIGHT, 256, -1)):
            nb = p.label("bx")
            held(bit)
            p.emit(f"jz {nb}")
            sin_of(p, plus + off, cell=F["latch"])
            p.load(W["qz"]).emit("mulq")
            if neg != (sgn < 0):
                p.push(0).emit("swap", "sub")
            p.load(vel).emit("add").store(vel)
            p.mark(nb)
    for bit, k in ((spec.PAD_UP, 0), (spec.PAD_DOWN, 1), (spec.PAD_LEFT, 2), (spec.PAD_RIGHT, 3)):
        nb = p.label("kd")
        held(bit)
        p.emit(f"jz {nb}")
        p.set(F["kdir"], k)
        p.mark(nb)
    # the step-drag's clock: |vx| + |vz| at ~0.07 a frame is a stride in ~30
    p.load(F["vx"]).emit("dup").push(0).emit("lt", f"jz {tag}_ax")
    p.push(0).emit("swap", "sub")
    p.mark(f"{tag}_ax")
    p.load(F["vz"]).emit("dup").push(0).emit("lt", f"jz {tag}_az")
    p.push(0).emit("swap", "sub")
    p.mark(f"{tag}_az")
    p.emit("add").push(int(7.5 * ONE)).emit("mulq")
    p.load(F["ph"]).emit("add").store(F["ph"])



# ---- a swing owns the body until its frames are done --------------------------
# ASCENSION S1 (the player, 2026-12-02: "the boxer shooting stops him in place on each shot, i think i can be more
# fun if he can continue to move and shoot to the sides like a shooting strafe"): A PLAIN SHOT IN THE BOXER, ON
# THE GROUND, DOES NOT OWN HIS LEGS. Its frames (16 of them) were a swing's: no step, the swing's friction -- three
# shots took his sidestep from 6.4 a second to under 1. Now the pad steps him through them on the latched cross,
# the shot goes where he faces, and his legs step under the gun (S_POSE: the shot's own frame for his upper half).
# The CHARGED shot stays planted (TND-KINETIC II 4: "a planted shot matters because movement has been sacrificed
# for precision") -- his to change.
SSTR, SGS = cart.var("strafe"), cart.var("strafe_draw")
p.set(SSTR, 0)
p.load(ANIM).push(2).emit("eq", f"jz {L['free']}")
p.addi(AF, 1)
# P98 (the player: "do all the nexxt candidates" -- of them, "a ground strike on X"). A JAB OR A CROSS THROWN
# OVER A BODY THAT LIES BEFORE HIM IS THE STOMP: on the swing's first frame, if a body that is down is within
# nine tenths of a unit of the place a heel would land (STOMP_AT ahead of him, the way the blow goes), the
# blow is the heel -- the knee snatched up, driven down on the move's own first live frame. No step in; it
# does not look for a body, it is thrown where he throws it.
gs_ = p.label("stompq")
p.load(YGNQ).emit(f"jz {gs_}")
p.set(YGNQ, 0)
p.load(F["mv"]).push(MOVE["cross"] + 1).emit("lt").load(F["py"]).push(0).emit("eq", "and", f"jz {gs_}")
sin_of(p, cell=PIVT)
p.push(STOMP_AT).emit("mulq").load(PX).emit("swap", "sub").store(YSX)
sin_of(p, 256, cell=PIVT)
p.push(STOMP_AT).emit("mulq").load(PZ).emit("add").store(YSZ)
# P99 (the player: "the down stomp and ground gun execution should be only on targetted enemies"): ...the body he
# has CHOSEN (R), and it down.
p.load(LOCK).emit(f"jz {gs_}")
p.push(-1).load(TSEL).emit("lt").load(TSEL).push(NE).emit("lt", "and", f"jz {gs_}")
p.push(int(YREC)).load(TSEL).emit("add", "loadi").store(YBR)
p.load(YBR).push(5).emit("add", "loadi").push(2).emit("eq", f"jz {gs_}")
p.load(YBR).emit("loadi").load(YSX).emit("sub", "abs").push(STOMP_R).emit("lt", f"jz {gs_}")
p.load(YBR).push(1).emit("add", "loadi").load(YSZ).emit("sub", "abs").push(STOMP_R).emit("lt", f"jz {gs_}")
p.set(YGND, 1)
p.mark(gs_)
# P31: HIS BODY COMES ROUND TO THE BLOW, the clock running (the pivot
# knob a frame: a side in two, behind in three -- there before a jab is
# out). His steering does not turn, nor the lens.
# P30: THE BLOW'S DRIVE. Its lunge comes on its own frame -- with the
# drive, not the wind-up (the haymaker winds back where he stands, then
# goes) -- along the blow's way. One impulse; the clip's feet are
# planted to it.
lg_ = p.label("lunge")
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {lg_}_f")
# P34: THE SHOT IS A BULLET. On the shot's first frame a round leaves the
# gun along his body's way, from where he stands: RAY says where that
# line meets a wall (or the key), and the bullet flies there at BULLET_V
# a frame of the fight. Out of rounds, the hammer falls on nothing.
p.load(AF)
row(PMT, F["mv"], "start")
p.emit("eq", f"jz {lg_}")
# S5 (the player: "the targetting shooting in boxer still does not align the shot when the shots are made very
# fast"): IN THE BOXER THE ROUND GOES ALONG HIS FACING (his cross: locked, kept on the body within a degree).
# It went along his BODY's heading, which nothing turned through a shot's frames: strafing round a body, a
# shot every five frames left it 27 to 34 degrees behind (a shot every twenty, 5 to 11)
p.load(HEAD).load(F["sty"]).push(2).emit("eq", f"jz {lg_}_fh")
p.emit("drop").load(YAW)
p.mark(f"{lg_}_fh")
p.store(W["head"]).emit(f"call {L_FIRE}", f"jmp {lg_}")
p.mark(f"{lg_}_f")
steer_head(p, PIVT)
# (K6 turned off by the player, 2026-12-05: "also revert the slowdown jab thing, i dont like t". TND_LOCKJAB=1 keeps it)
if PALACE and os.environ.get("TND_LOCKJAB") == "1":
    # K6 (the player: "the tank target jab in slow mo should be like the gun for targeting"; asked how: "you know
    # what i want" -- MY READING, to be judged on glass: as a locked round lands on the chosen body from anywhere,
    # the jab REACHES it. His 20 minutes of 20261205-003142, locked in the tank: 326 rounds from a median 4.4 units
    # and 6 jabs, the 3 thrown from past an arm's reach landing nothing). In the tank, R's lock on a body and time
    # slowed: through a jab's frames before it lands he GLIDES along its way to an arm's reach of the body, at most
    # LOCKJAB_STEP a fight frame, from no further than LOCKJAB_MAX; the walls his walls. TND_LOCKJAB=0.
    kj_ = p.label("lockjab")
    KJR, KJF, KJD = cart.var("lockjab_rec"), cart.var("lockjab_frames"), cart.var("lockjab_d")
    p.load(F["sty"]).emit(f"jz {kj_}_t", f"jmp {kj_}")
    p.mark(f"{kj_}_t")
    p.load(LOCK).load(SLOWON).emit("and").load(F["mv"]).push(MOVE["jab"]).emit("eq", "and", f"jz {kj_}")
    p.load(TSEL).emit("dup").push(0).emit("lt", "push 1", "xor", "swap").push(len(ENEMY)).emit("lt", "and", f"jz {kj_}")
    p.push(int(YREC)).load(TSEL).emit("add", "loadi").store(KJR)
    p.load(KJR).push(5).emit("add", "loadi").push(1).emit("eq", f"jz {kj_}")            # (it stands)
    p.load(AF)
    row(PMT, F["mv"], "start")
    p.emit("dup").store(KJF).emit("lt", f"jz {kj_}")                                   # (before it lands)
    # how far along his way the body is: (it - him) . forward
    p.load(KJR).emit("loadi").load(PX).emit("sub").store(W["qx"])
    p.load(KJR).push(1).emit("add", "loadi").load(PZ).emit("sub").store(W["qz"])
    sin_of(p, cell=PIVT)
    p.push(0).emit("swap", "sub").load(W["qx"]).emit("mulq")
    sin_of(p, 256, cell=PIVT)
    p.load(W["qz"]).emit("mulq", "add").push(LOCKJAB_REACH).emit("sub").store(KJD)
    p.push(0).load(KJD).emit("lt", f"jz {kj_}")                                        # (out of reach: 0 < what is left)
    p.load(KJD).push(LOCKJAB_MAX).emit("lt", f"jz {kj_}")                              # (not too far)
    p.load(KJD).emit(f"mini {LOCKJAB_STEP}").store(KJD)                                # (a fight frame's glide, at most)
    p.load(PX).store(AR["ox"]).load(PZ).store(AR["oz"])
    sin_of(p, cell=PIVT)
    p.load(KJD).emit("mulq").load(PX).emit("swap", "sub").store(PX)
    sin_of(p, 256, cell=PIVT)
    p.load(KJD).emit("mulq").load(PZ).emit("add").store(PZ)
    keep_in_arena(PX, PZ, AR["ox"], AR["oz"])
    p.mark(kj_)
p.load(SJD).emit(f"jz {lg_}_sj", f"jmp {lg_}")
p.mark(f"{lg_}_sj")
p.load(AF).push(int(LDT)).load(F["mv"]).emit("add", "loadi", "eq", f"jz {lg_}")
p.load(YGND).emit(f"jz {lg_}_gs", f"jmp {lg_}")
p.mark(f"{lg_}_gs")
row(PMT, F["mv"], "lunge")
knob(p, "lunge").emit("mulq")
p.load(LNGX).emit("mulq")
p.emit("dup").store(W["dmg"])
sin_of(p, cell=PIVT)
p.emit("mulq").load(F["vx"]).emit("swap", "sub").store(F["vx"])   # fwd x = -sin
sin_of(p, 256, cell=PIVT)
p.load(W["dmg"]).emit("mulq").load(F["vz"]).emit("add").store(F["vz"])
p.mark(lg_)
sf_ = p.label("strafe")
p.load(F["sty"]).push(2).emit("eq").load(F["mv"]).push(MOVE["gun"]).emit("eq", "and")
p.load(F["py"]).push(0).emit("eq", "and").load(F["evf"]).push(0).emit("eq", "and", f"jz {sf_}")
box_step(sf_)
p.set(SSTR, 1).load(YAW).store(HEAD)         # (S5: and his body, the gun with it, turned to his facing)
p.mark(sf_)
p.load(AF)
row(PMT, F["mv"], "total")
p.emit("lt", f"jz {L['free']}_end")
# in its recovery, a buffered move this one lists cuts it short
p.load(F["buf"]).emit(f"jz {L['motion']}")
p.load(AF)
row(PMT, F["mv"], "endact")
p.emit("lt", f"jz {L['free']}_cx", f"jmp {L['motion']}")
p.mark(f"{L['free']}_cx")
row(PMT, F["mv"], "cancels")
p.push(int(BIT)).load(F["bmv"]).emit("add", "loadi", "and", f"jz {L['motion']}")
p.emit(f"jmp {L['free']}")                      # cancel: launch it now
p.mark(f"{L['free']}_end")
p.set(ANIM, 0)
p.mark(L["free"])
p.load(F["buf"]).emit(f"jz {L['walk']}_q")
# P96 (the player: "doing multple jab, special and gun inputs during a boxer flip jump. when i do it it lags and
# moves the player like a hovering attack ... maybe we can make it less floaty and make it some sort of kick
# attacks. for the gun multiple shots just lags the filp"). OBSERVED on his tape: a swing owns the body, and the
# flip's clock is the free body's -- so a blow or a shot begun in a flip STOPPED THE FLIP WHERE IT WAS: he fell
# to the floor in the pose of that frame and stayed in it for as long as he kept striking (127 frames, once),
# each jab's lunge sliding him along -- 21 units across the room, upside down.
# NOW A FLIP IS NEVER TAKEN FROM HIM. In the boxer's flip a SHOT leaves at once, the way his body faces, and the
# flip goes on; a FIST is the flip's own KICK: no swing, no lunge -- for eight frames his turning body strikes
# every body within a unit and a quarter of him, once each, with the worth of the move he pressed.
fq_ = p.label("flipblow")
p.load(F["evf"]).emit(f"jz {fq_}")
p.load(F["sty"]).push(2).emit("eq", f"jz {fq_}")
p.load(F["bmv"]).store(F["mv"]).set(F["buf"], 0)
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {fq_}_k")
p.load(HEAD).store(W["head"])
# P118 (the player: "the gun laser points in the direction but the model and gun shot is not in that
# direction"; asked which, "the second": the round goes somewhere other than where the laser ends). A flip's
# shot left the way his BODY faced (P96) while the laser (P90) went the way TO what he had chosen, or the
# pad's. The round goes the laser's way: the same rule, in the same order.
fw_ = p.label("flipshotway")
p.load(AIMED).load(LOCK).emit("or", f"jz {fw_}_p")
p.load(LOCK).emit(f"jz {fw_}")
p.load(LBRG).store(W["head"]).emit(f"jmp {fw_}")
p.mark(f"{fw_}_p")
p.load(YAW).store(W["head"])              # (P123: untargeted, forward)
p.mark(fw_)
p.emit(f"call {L_FIRE}", f"jmp {L['walk']}_q")
p.mark(f"{fq_}_k")
p.load(YFK).emit(f"jz {fq_}_new", f"jmp {L['walk']}_q")        # (one kick at a time: a press inside one is spent)
p.mark(f"{fq_}_new")
p.set(YFK, FLIPKICK_N).set(F["con"], 0).set(YCON, 0)
# P118 (the player: "a boxer flip into hit still leads to floaty continual flights"). OBSERVED, his session on
# the new core (35 boxer flights with a kick): 13 were second jumps -- the flip begun in the air climbs again,
# to 3.4 units where a flip from the floor makes 1.4 -- the flip's twenty frames were over at the top, the
# kick's hitstop held him there, and he fell the 3.4 with no flip left, up to 36 frames (slowed, with the
# fist held). Shown three ways to end it, he said "all the above": THE KICK IS A DIVE. The climb stops where
# the fist was pressed, and he comes straight down to the floor over the flip's own frames left.
dv_ = p.label("flipdive")
p.load(F["py"]).emit(f"jz {dv_}")
# (P123, the player: "the boxing quick feels like it snaps instead of complettling the flip": cutting the
#  flip's frames jumped its pose. Now the drop is timed to them -- straight down at his height over the
#  frames the flip has left -- so the flip is whole and ends as he lands.)
p.load(F["evf"]).emit(f"jz {dv_}")
p.load(F["py"]).store(DVR).load(F["evf"]).emit("shl 16").store(DVD).emit(f"call {L_QDIV}")
p.push(0).load(DVQ).emit("sub").store(F["pvy"]).set(GFALL, 0)
p.mark(dv_)
p.emit(f"jmp {L['walk']}_q")
p.mark(fq_)
# P36: IN THE LOCKED RUN (the player: "the gun being shot while running
# single hand. and then trying to weave and land a super man punch").
# A SHOT does not stop him: the round leaves at once, AT the item, the
# run going on under it with the near arm out (the pose, below). A FIST
# is the superman punch: he leaves the ground at the item -- the jump's
# own rise, SUPER_V a frame, nothing steering it -- the haymaker wound
# up through the air to land as he comes down; he stops short of the
# item and no nearer. Thrown from too far, it falls short: the range is
# his to find.
# P66 (the player: "the gun shot in running should not stop the running"): the park's run has no lock (R is
# its slowed time), so its shot was the standing one -- the whole body in the gun's clip, sliding along. It is
# the locked run's: the round leaves at once, the way he faces, and the run goes on under the gun's arm.
prs = p.label("pkrunshot")
p.load(F["sty"]).push(1).emit("eq", f"jz {prs}")
p.push(MOVE["gun"] - 1).load(F["bmv"]).emit("lt", f"jz {prs}")
p.load(F["bmv"]).store(F["mv"]).set(F["buf"], 0).set(RSHOT, RUN_ARM)
p.load(HEAD).store(W["head"]).emit(f"call {L_FIRE}", f"jmp {L['walk']}_q")
p.mark(prs)
# LAUNCH: the buffered move, and its lunge as ONE impulse (tear.py _launch)
la_ = p.label("rhylaunch")
p.load(ANIM).push(2).emit("eq", f"jz {la_}")
p.load(F["mv"]).emit(f"jz {la_}_j", f"jmp {la_}")
p.mark(f"{la_}_j")
p.load(YCON).emit(f"jz {la_}_m", f"jmp {la_}")
p.mark(f"{la_}_m")
p.set(RHN, 0)
p.mark(la_)
p.load(F["bmv"]).store(F["mv"])
p.set(ANIM, 2).set(AF, 0).set(F["con"], 0).set(F["buf"], 0)
# ASCENSION G1 (the player: "on certain transitions, the player pose locks and it lets me continuously hit while
# the player starts skating around seemy controllably. its a glitch"): A BLOW BEGUN ON THE GROUND ENDS THE ROLL OR
# DODGE IT CUTS INTO. The evade's count (f_evf) runs down only outside a swing: a jab thrown on a roll's last frame
# left it at 1, and every jab after kept it there -- the roll's last pose held, and the evade's no-friction carried
# him at his roll's pace (his tape 20261202-202505: 14 seconds of it, 14 blows landed). In the air the count is the
# flip's arc, and a swing there keeps it.
ge_ = p.label("groundevade")
p.load(F["py"]).emit(f"jz {ge_}_g", f"jmp {ge_}")
p.mark(f"{ge_}_g")
p.set(F["evf"], 0)
p.mark(ge_)
p.set(YCON, 0)
# P99 (the player, P98 on glass: "visual bug on the gun firing"; his tape: his pose in a shot 1,479 to 1,484 of a
# bank of 1,397). Whether a blow is the stomp was asked on the swing's FIRST frame, by its count -- and a shot
# from a gun already up begins some frames in: it was never asked, the last stomp's answer stood, and the gun's
# frames were looked up as a stomp's. It is asked once a blow, whatever frame that is.
p.set(YGND, 0).set(YGNQ, 1)
p.set(LNGX, ONE).set(PASSK, 0)
# P30: THE COUNT BUILDS TO THE TERMINATOR. A jab thrown is one more; Y
# ends the string with what the count has earned -- none or one: the
# lead hook; two: the rear uppercut; three or more: the haymaker.
ct_ = p.label("count")
p.load(F["mv"]).push(MOVE["jab"]).emit("eq", f"jz {ct_}_y")
# P43 (the player, of the lab): "jabs can follow for at least 4
# hits. the fifth should miss and the forth is a right jab." The
# count runs to five; the fourth X is the RIGHT jab (the cross),
# which sends the body out of a fifth's reach.
p.load(F["c3"]).push(5).emit("lt", f"jz {ct_}")
p.addi(F["c3"], 1)
p.load(F["c3"]).push(4).emit("eq", f"jz {ct_}")
p.set(F["mv"], MOVE["cross"]).emit(f"jmp {ct_}")
p.mark(f"{ct_}_y")
p.load(F["mv"]).push(MOVE["special"]).emit("eq", f"jz {ct_}")
# P44: THE PASS (the player: "you can hot pass to the command button
# ... when running that could be a tackle taken down and close
# quarters shot. for boxer its a stun and close quarter shot ...
# Then I assume you could do that move in fast mode if the transfer
# is within range" -- MY READING). Y thrown with the GUN UP (B down,
# or let go within the nine frames it takes to come down -- which
# is the transfer's range, in running time too): in the BOXER it is
# the STUN, a lead hook that holds a body four times as long and
# hardly moves it; in the locked RUN the leap at the target is not
# a leap but a TACKLE along the floor that puts the body down.
# Standing, it is the heavy blow it was.
p.load(DRAW).emit(f"jz {ct_}_np")
p.load(F["sty"]).push(2).emit("eq", f"jz {ct_}_nb")
p.set(PASSK, 1).set(F["mv"], MOVE["lead_hook"]).set(F["c3"], 0).emit(f"jmp {ct_}")
p.mark(f"{ct_}_nb")
p.load(SJD).emit(f"jz {ct_}_np")
p.set(PASSK, 2).set(F["py"], 0).set(F["pvy"], 0)
p.mark(f"{ct_}_np")
# P43: "the forth can be strung to a new combo, if special is hit
# after it's a jab": past the third, Y is a jab -- the first of a
# new string
p.push(3).load(F["c3"]).emit("lt", f"jz {ct_}_n")
p.set(F["mv"], MOVE["jab"]).set(F["c3"], 1)
p.push32(int(3.6 * ONE)).store(LNGX).emit(f"jmp {ct_}")   # (it STEPS IN: the body is two units off)
p.mark(f"{ct_}_n")
p.load(F["c3"]).push(2).emit("lt", f"jz {ct_}_2")
p.set(F["mv"], MOVE["lead_hook"]).emit(f"jmp {ct_}_z")
p.mark(f"{ct_}_2")
p.load(F["c3"]).push(2).emit("eq", f"jz {ct_}_z")
p.set(F["mv"], MOVE["rear_uppercut"])
p.mark(f"{ct_}_z")
p.set(F["c3"], 0)
p.set(SHOTS, 0).set(RLD, 0)                   # (P34: a terminator loads the gun)
p.mark(ct_)
gp_ = p.label("gunpre")                       # P34: a shot starts as far in as the
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {gp_}")   # gun is drawn (to the
row(PMT, F["mv"], "start")                    # frame before it fires)
p.push(1).emit("sub").load(DRAW).emit("over", "over", "swap", "lt", f"jz {gp_}_m", "swap")
p.mark(f"{gp_}_m")
p.emit("drop").store(AF)
p.mark(gp_)
gf = p.label("gunface")
# P18: WHERE THE ATTACK GOES -- the way the pad points from his facing,
# snapped there, all three attacks alike (the gun too: "never the pad" is
# gone); locked, at the target. The gun finds whom its exact line meets
# (L_LINE), and in a launcher's slow motion it tracks the body in the air.
# The shot does not move him: no lunge, only the recoil's shake.
p.set(AIM, 0)
p.load(F["tgt"]).emit(f"jz {gf}_p")
p.load(F["tgt"]).emit("dup").store(AIM).push(1).emit("sub").store(F["brg"])
p.emit(f"call {L_BRG}")
p.load(F["brg"]).store(HEAD).emit(f"jmp {gf}_g")
p.mark(f"{gf}_p")
# P31: THE BLOW GOES THE WAY THE PAD POINTS, AND HIS BODY TURNS TO THROW
# IT (the player, of P30: "The directional punches are to turn player as
# if he was making a punch in that direction" -- "The whole body should
# be turned, the tank and boxer camera does not move. movement returns
# the direction to where it was before the directional hits"). The way
# is the pad's, from his STEERING -- which no blow changes, so the pad
# means the same thing blow after blow -- and with no pad it is the way
# his body already faces. (The gun still snaps: not this layer's.)
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {gf}_pf", f"jmp {gf}_ps")
p.mark(f"{gf}_pf")
p.load(HEAD).store(PIVT)
p.load(LOCK).emit(f"jz {gf}_pl", f"jmp {L['motion']}")
p.mark(f"{gf}_pl")
held(15)
p.emit(f"jz {L['motion']}")
p.push(int(OCTANT)).emit("load 1").push(15).emit("and", "add", "loadi")
p.load(YAW).emit("add").push(1023).emit("and").store(PIVT)
p.set(TURNED, 1)
p.emit(f"jmp {L['motion']}")
# P32: A SHOT IS A BLOW TOO. The gun still snaps to the pad's way the
# frame it fires (a shot goes exactly where it is pointed) -- but, as a
# fist does, with no pad it goes where his body faces, and he STAYS as
# the shot left him till he moves: on the tape 144 of his 203 shots
# were fired in slowed time, in volleys, and between each two his body
# snapped back to his steering.
p.mark(f"{gf}_ps")
p.set(TURNED, 1)
p.load(AIMED)                                 # (P35: aimed -- or locked -- the shot goes
p.load(LOCK).emit("or")
p.emit(f"jz {gf}_pa")
p.set(AIMED, 0).emit(f"jmp {gf}_g")
p.mark(f"{gf}_pa")
p.load(F["sty"]).push(2).emit("eq", f"jz {gf}_pb")   # gun firing. that way strafe gunning is a
# (P123, the player: "the boxing non targeted gun should alrays be forward, directions are for strafing, the
#  laser points to the direction": forward is his steering, not where a blow last turned his body)
p.load(YAW).store(HEAD).emit(f"jmp {gf}_g")
p.mark(f"{gf}_pb")                        # thing": the boxer's round goes where he faces; the pad is his feet)
held(15)
p.emit(f"jz {gf}_g")
p.push(int(OCTANT)).emit("load 1").push(15).emit("and", "add", "loadi")
p.load(YAW).emit("add").push(1023).emit("and").store(HEAD)
p.mark(f"{gf}_g")
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {gf}_m")
p.load(F["slow"]).emit(f"jz {gf}_l")              # the slow motion: track it
p.emit(f"call {L_FOE}")
p.load(F["foe"]).emit("dup").push(0).emit("lt", f"jz {gf}_t")
p.emit("drop", f"jmp {gf}_l")
p.mark(f"{gf}_t")
p.emit("dup").push(1).emit("add").store(AIM).store(F["brg"])
p.emit(f"call {L_BRG}")
p.load(F["brg"]).store(HEAD).emit(f"jmp {gf}_k0")
p.mark(f"{gf}_l")
p.load(AIM).emit(f"jz {gf}_ln", f"jmp {gf}_k0")   # locked: its target
p.mark(f"{gf}_ln")
p.load(HEAD).store(W["head"]).emit(f"call {L_LINE}")
p.mark(f"{gf}_k0")
p.push(3).load(F["mv"]).push(MOVE["gun"]).emit("sub").push(4).emit("mul", "add")
p.load(F["shake"]).emit("over", "over", "lt", f"jz {gf}_k")   # the recoil kick:
p.emit("swap")                                # 3 frames, the charged one 7
p.mark(f"{gf}_k")
p.emit("drop").store(F["shake"])
p.emit(f"jmp {L['motion']}")
p.mark(f"{gf}_m")                               # a fist: its lunge, along HEAD
row(PMT, F["mv"], "lunge")                      # (targeting's haymaker crosses the
hy_ = p.label("hylunge")                        # gap to the target it is sure to
p.load(F["mv"]).push(MOVE["special"]).emit("eq", f"jz {hy_}")   # hit: x2.5, five units)
p.load(F["sty"]).push(SQ_TARGET).emit("eq", f"jz {hy_}")
p.push(int(2.5 * ONE)).emit("mulq")
p.mark(hy_)
p.emit("dup").store(W["dmg"])
sin_of(p, cell=HEAD)
p.emit("mulq").load(F["vx"]).emit("swap", "sub").store(F["vx"])   # fwd x = -sin
sin_of(p, 256, cell=HEAD)
p.load(W["dmg"]).emit("mulq").load(F["vz"]).emit("add").store(F["vz"])
p.emit(f"jmp {L['motion']}")
p.mark(f"{L['walk']}_q")
# P31: A BLOW TURNED HIM, AND HE STANDS AS IT LEFT HIM till he moves:
# the pad (walking, turning, the boxer's steps) brings his body back
# round to his steering at the pivot knob's turn; the run, a dodge or a
# flip, at once. (Held still by a string's lock, the pad is not movement.)
tn_ = p.label("turned")
# P34: B DOWN, HIS BODY COMES ROUND TO THE SHOT'S WAY as it does to a
# blow's -- the pad's, from his steering; no pad, where it faces -- so
# the gun is seen to point where the sight does before he lets go.
dr_ = p.label("drawturn")
held(spec.PAD_B)
p.emit(f"jz {dr_}")
p.load(AIMED)                             # (P35: aiming or locked, his body is his steering's)
p.load(LOCK).emit("or")
p.emit(f"jz {dr_}_a", f"jmp {dr_}")
p.mark(f"{dr_}_a")
rx_ = p.label("execturn")
p.load(YEX).load(F["sty"]).push(1).emit("eq", "and").load(F["evf"]).push(0).emit("eq", "and", f"jz {rx_}")
steer_head(p, YADH)
p.emit(f"jmp {tn_}")
p.mark(rx_)
p.load(F["sty"]).push(1).emit("eq").load(F["evf"]).emit("or", f"jz {dr_}_t", f"jmp {dr_}")
p.mark(f"{dr_}_t")
p.load(HEAD).store(PIVT)
p.load(F["sty"]).push(2).emit("eq", f"jz {dr_}_x")
p.load(YAW).store(PIVT).emit(f"jmp {dr_}_n")
p.mark(f"{dr_}_x")
held(15)
p.emit(f"jz {dr_}_n")
p.push(int(OCTANT)).emit("load 1").push(15).emit("and", "add", "loadi")
p.load(YAW).emit("add").push(1023).emit("and").store(PIVT)
p.mark(f"{dr_}_n")
p.set(TURNED, 1)
steer_head(p, PIVT)
p.emit(f"jmp {tn_}")
p.mark(dr_)
p.load(TURNED).emit(f"jz {tn_}_p")
p.load(F["sty"]).push(1).emit("eq").load(F["evf"]).emit("or", f"jz {tn_}_m")
p.set(TURNED, 0).emit(f"jmp {tn_}_p")
p.mark(f"{tn_}_m")
held(15)
p.emit(f"jz {tn_}")
p.load(F["c3"]).emit(f"jz {tn_}_go")
p.push(TURN_LOCK).load(F["ltap"]).emit("lt", f"jz {tn_}")
p.mark(f"{tn_}_go")
steer_head(p, YAW)
p.load(HEAD).load(YAW).emit("eq", f"jz {tn_}")
p.set(TURNED, 0).emit(f"jmp {tn_}")
p.mark(f"{tn_}_p")
p.load(YAW).store(HEAD)                   # no strike: he faces his steering
p.mark(tn_)
# P10: a flip owns the frame; else the style's own step
ev = p.label("evade")
p.load(F["evf"]).emit(f"jz {ev}_n")
p.addi(F["evf"], -1)
re_ = p.label("rollend")
p.load(F["evf"]).emit(f"jz {re_}_z", f"jmp {re_}")
p.mark(f"{re_}_z")
p.load(F["evk"]).push(ROLL_K).emit("eq", f"jz {re_}")
p.set(F["ph"], 0)
p.mark(re_)
# P63 (the player: "i also think holding down depad from coming of the roll should slow it down may help"): the
# roll out of a flip keeps the pace he landed with -- sixteen frames, three units at his pace, off the end of a
# short top. With Down held, each frame of the roll takes a fifth of it: about a unit, and he comes out slow.
rb_ = p.label("pkrollbrake")
p.load(F["evk"]).push(ROLL_K).emit("eq", f"jz {rb_}")
p.emit("load 1").push(spec.PAD_DOWN).emit("and", f"jz {rb_}")
for c_ in (F["evx"], F["evz"], F["spd"]):
    p.load(c_).push(PARK_ROLL_BRAKE).emit("mulq").store(c_)
p.mark(rb_)
pf_ = p.label("pkflipthrow")
p.load(PARK_FLP).emit(f"jz {pf_}")
p.load(F["py"]).emit(f"jz {pf_}")
park_flip_pad(p, pf_)
sin_of(p)
p.load(F["spd"]).emit("mulq").push(0).emit("swap", "sub").store(F["evx"])
sin_of(p, 256)
p.load(F["spd"]).emit("mulq").store(F["evz"])
p.mark(pf_)
p.load(F["evx"]).store(F["vx"]).load(F["evz"]).store(F["vz"])
p.set(ANIM, 0).emit(f"jmp {L['motion']}")
p.mark(f"{ev}_n")
# P33: THE DODGE ENDS WHERE IT ENDS (the player: "work on the dodges it
# feels to slippy. for all movement I should be able to have accurate
# prediction of where I'll land or be"). It went 1.65 in its own twelve
# frames and then SLID 0.83 more over twenty-two, on the body's friction.
# Now its twelve frames are the whole of it -- the dodge knob's pace a
# frame, 2.4 units -- and he is stopped: the same place, every time.
de_ = p.label("dodgeend")
p.load(EVW).emit(f"jz {de_}")
p.set(EVW, 0)
p.load(F["py"]).emit(f"jz {de_}_g", f"jmp {de_}")       # (thrown into the air: the air's)
p.mark(f"{de_}_g")
p.set(F["vx"], 0).set(F["vz"], 0)
p.mark(de_)
p.load(F["sty"]).push(1).emit("eq", f"jz {ev}_b")
# PARKOUR: the quick turn, the logistic ramp, the fixed turn, grip and scrub
# P18: THE RUN goes the way the pad points round the target -- Up at it,
# Down away, Left and Right round it -- turning there at RUN_TURN a frame
# P20: THE FREE RUN (no target) steers as the tank does: Left/Right turn
# him at FREE_TURN, Up drives; nothing held, he coasts
# P36: LOCKED, THE RUN GOES ROUND THE ITEM (the player: "the running and
# aiming should feel you are running on the tangent of the circle"): the
# pad's way is from the item's bearing -- Left and Right ALONG the circle
# round it, Up at it, Down away, the corners spiralling in and out --
# P18's own run round a target.
p.load(LOCK).emit(f"jz {ev}_nl")
p.load(LBRG).store(F["brg"]).emit(f"jmp {ev}_lb")
p.mark(f"{ev}_nl")
p.load(F["tgt"]).emit(f"jz {ev}_fr", f"jmp {ev}_lk")
p.mark(f"{ev}_fr")
# P27: THE SLIDE. Down, in the run, at speed and on the ground: he goes
# down feet first and slides the way he was heading -- a little faster
# than he ran, scrubbing off -- for as long as Down is held, SLIDE_LEAST
# frames at least and SLIDE_MAX at most; he does not steer it. He comes
# up into the run (or to a stand) at the speed the slide has left him.
# A wall stops it, as it stops him.
sd_ = p.label("slide")
p.load(SLT).emit(f"jz {sd_}_no")
if PALACE and os.environ.get("TND_CARRY") != "0":
    # K5 (his tape 20261205-003142: of 49 slides, 9 ground on a wall -- 257 slams -- and 11 that carried a body
    # missed, seven with no wall near and four stopping within three units of one, most with two to four times
    # the pace a slam needs left: Y let go, the slide cut to its last six frames, or its 44 run out. Asked how it
    # should reach further: "Carrying keeps it going"). WHILE THE SLIDE CARRIES A BODY -- something struck in it,
    # and the pace to drive it (DRAG_MIN) -- its clock does not run and Y let go does not end it: it goes on until
    # the pace it scrubs off is too little to carry. Anything else that ends a slide still does. TND_CARRY=0: as it was.
    p.load(YCON).emit(f"jz {sd_}_tk")
    p.push(DRAG_MIN).load(SLV).emit("lt", f"jz {sd_}_tk")
    p.addi(SLF, 1).emit(f"jmp {sd_}_on")
    p.mark(f"{sd_}_tk")
p.addi(SLT, -1).addi(SLF, 1)                                   # sliding
held(spec.PAD_Y if PARK else spec.PAD_DOWN)
p.emit(f"jz {sd_}_rel", f"jmp {sd_}_on")
p.mark(f"{sd_}_rel")                                           # Down let go: up, once
p.push(SLIDE_LEAST).load(SLF).emit("lt", f"jz {sd_}_on")       # the least is done
p.push(SLIDE_UP).load(SLT).emit("lt", f"jz {sd_}_on")          # (SLIDE_UP < left: cut to it)
p.set(SLT, SLIDE_UP)
p.mark(f"{sd_}_on")
p.load(SLV).push(SLIDE_KEEP).emit("mulq", "dup").store(SLV).store(F["spd"])
sin_of(p)
p.load(SLV).emit("mulq").push(0).emit("swap", "sub").store(F["vx"])
sin_of(p, 256)
p.load(SLV).emit("mulq").store(F["vz"])
p.set(ANIM, 7).emit(f"jmp {L['motion']}")
p.mark(f"{sd_}_no")
p.load(PARK_SLQ).emit(f"jz {sd_}")
p.load(YLN).emit(f"jz {sd_}_q")
p.load(F["py"]).emit(f"jz {sd_}_q", f"jmp {sd_}")
p.mark(f"{sd_}_q")
p.load(YLN).emit(f"jz {sd_}_q2")
p.set(YLN, 0).push(SLIDE_MIN + 1).load(F["spd"]).emit("lt", f"jz {sd_}_q2")   # (and it has the slide's least pace)
p.push(SLIDE_MIN + 1).store(F["spd"])
p.mark(f"{sd_}_q2")
p.set(PARK_SLQ, 0)
if PARK and RUNW:
    # R3: THE SLIDE IS NOT WEAKER FOR THE RUN'S WEIGHT. The run comes up to pace over a quarter of a second now; a
    # slide asked two frames into it goes down at his top pace, as one did when the run was instant
    # (the slide tests' ten-frame run-up no longer slammed a body on the wall). Not under his cut film.
    rs_ = p.label("slidefull")
    if FILM:
        p.load(OLDF).emit(f"jz {rs_}_nf", f"jmp {rs_}")
        p.mark(f"{rs_}_nf")
    p.push(int(0.045 * ONE)).load(F["spd"]).emit("lt", f"jz {rs_}")
    p.load(F["spd"]).push(PARK_TOP).emit("lt", f"jz {rs_}")
    p.set(F["spd"], PARK_TOP)
    p.mark(rs_)
p.push(SLIDE_MIN).load(F["spd"]).emit("lt", f"jz {sd_}")
p.load(F["py"]).emit(f"jz {sd_}_g", f"jmp {sd_}")
p.mark(f"{sd_}_g")
p.set(SLT, SLIDE_MAX).set(SLF, 0)
p.set(PARK_SPQ, PARK_SLIDE_N).set(F["con"], 0)
p.set(YCON, 0)
p.load(F["spd"]).push(SLIDE_BOOST).emit("mulq").store(SLV)
# P125 (the player: "the slide is almost there, depending on the jump state it should gove even more
# momentum"): a slide the lance came down into starts at least at his top pace's slide (the lance spends his
# pace on the way down: a low one slid slower than one from the ground), and faster by the drop it came down,
# SLIDE_FALL a unit
sb_ = p.label("slidefall")
p.load(YLSL).emit(f"jz {sb_}")
p.load(YLH).push(SLIDE_FALL).emit("mulq").load(SLV).emit(f"maxi {PARK_TOP * SLIDE_BOOST // ONE}", "add").store(SLV)
p.mark(sb_)
p.emit(f"jmp {sd_}_on")
p.mark(sd_)
# P61 ("The dpad on the filp jump should control the landing location a bit in all 4 directions"): in the flip
# the pad does not turn him -- it moves him: Up on, Down back, Left and Right aside, PARK_NUDGE a frame (about a
# unit over the flip); the heading and the pace stand
fn_ = p.label("pkflipnudge")
p.load(F["py"]).emit(f"jz {fn_}")
p.load(PARK_FLP)
p.load(YAIR).emit("or")
p.emit(f"jz {fn_}")
park_flip_pad(p, fn_)
p.emit(f"jmp {ev}_tr")                                     # (his pace is set: on to the way he goes)
p.mark(fn_)
park_turn(False)
p.set(PARK_TOK, 1)
p.load(YAW).push(1023).emit("and", "dup").store(YAW)
p.store(F["cgr"])                                # (out of it, he keeps this way)
held(spec.PAD_UP)
p.emit(f"jmp {ev}_nd")
p.mark(f"{ev}_lk")
p.load(F["tgt"]).push(1).emit("sub").store(F["brg"]).emit(f"call {L_BRG}")
p.mark(f"{ev}_lb")
p.emit("load 1").push(15).emit("and", "dup", f"jz {ev}_nd")
p.push(int(OCTANT)).emit("add", "loadi").load(F["brg"]).emit("add")
# P44 (the player: "the running needs to be stearing down the sights of
# the gun and of at the taret if targeting is active" -- MY READING):
# locked, with B HELD past the hold (the aim), whatever way the pad
# points he runs straight AT the target, down the gun's own line. A
# tapped B is still the one-handed shot off the circle.
knob(p, "hold").load(GT["shoot"]).emit("lt", f"jz {ev}_sg")      # (the hold knob's frames < B's)
p.emit("drop").load(F["brg"])
p.mark(f"{ev}_sg")
p.push(1023).emit("and").store(W["head"])
# P36: ...AND STAYS ON ITS CIRCLE. A step along the tangent ends a little
# OUTSIDE the circle it began on: left alone he spiralled out an eighth
# of a unit a second. The radius he had when this pad went down is kept,
# and outside it his heading is turned CIRCLE_IN toward the item: he
# holds the circle to a hundredth.
rc_ = p.label("circle")
p.load(LOCK).emit(f"jz {rc_}")
p.load(TGX).load(PX).emit("sub", "dup", "mulq").load(TGZ).load(PZ).emit("sub", "dup", "mulq", "add")
p.store(W["d2"])
p.emit("load 1").push(15).emit("and", "dup").load(RPAD).emit("eq", f"jz {rc_}_n")
p.emit("drop", f"jmp {rc_}_h")
p.mark(f"{rc_}_n")
p.store(RPAD).load(W["d2"]).store(RAD2).emit(f"jmp {rc_}")
p.mark(f"{rc_}_h")
p.load(RAD2).load(W["d2"]).emit("lt", f"jz {rc_}")
p.if_pad(spec.PAD_LEFT, lambda q: q.addi(W["head"], -CIRCLE_IN))
p.if_pad(spec.PAD_RIGHT, lambda q: q.addi(W["head"], CIRCLE_IN))
p.mark(rc_)
p.push(RUN_TURN).store(W["dg"]).emit(f"call {L_STEER}")
p.push(1)
p.mark(f"{ev}_nd")
p.emit(f"jz {ev}_co")
RUN_SEED = int(0.13 * 0.28 * ONE) if (PARK and RUNW) else PK_SEED      # (R3: the first frame's pace: a fifth of his top)
def _runw(new_, old_):
    """( -- v ) the weighted run's number; the old one while his cut film plays"""
    if PARK and RUNW and FILM and new_ != old_:
        p.load(OLDF).push(old_ - new_).emit("mul").push(new_).emit("add")
    else:
        p.push(new_)
if PARK and RUNW:
    RSD = cart.var("run_seed_now")
    _runw(RUN_SEED, PK_SEED); p.store(RSD)
    p.load(F["spd"]).load(RSD).emit("lt", f"jz {ev}_sd")
    p.load(RSD).store(F["spd"])
else:                                              # (as it was: every other layer's cart is word for word what it was)
    p.load(F["spd"]).push(PK_SEED).emit("lt", f"jz {ev}_sd")
    p.set(F["spd"], PK_SEED)
p.mark(f"{ev}_sd")
p.load(F["spd"]).emit("dup", "dup", "mulq").push(PARK_INVTOP if PARK else PK_INVTOP).emit("mulq", "sub")  # s(1-s/top)
(_runw(PARK_ACC, PARK_ACC0) if (PARK and RUNW) else p.push(PARK_ACC) if PARK else knob(p, "runacc") if L1 else p.push(PK_GROWTH))
p.emit("mulq").load(F["spd"]).emit("add").store(F["spd"])
p.push(PARK_TOP if PARK else PK_TOP).load(F["spd"]).emit("lt", f"jz {ev}_tp")
p.set(F["spd"], PARK_TOP if PARK else PK_TOP)
p.mark(f"{ev}_tp")
p.emit(f"jmp {ev}_tr")
p.mark(f"{ev}_co")
# P33: IN THE AIR THE RUN KEEPS ITS SPEED. Letting go of Up mid-jump
# coasted him down as it does on the ground: a jump went 4.8 units with
# Up held and 1.6 without. The air takes nothing: the jump is the jump.
# P59 ("it should just feel a bit more like controlled parkour"): in the park the air brakes when the pad is
# let go -- held, the jump keeps its pace; let go, he sticks the landing short
p.load(F["py"]).emit(f"jz {ev}_cg")
p.load(F["spd"]).push(PARK_AIRBRAKE).emit("mulq").store(F["spd"]).emit(f"jmp {ev}_tr")
p.mark(f"{ev}_cg")
p.load(F["spd"])
_runw(PARK_COAST, PARK_COAST0) if (PARK and RUNW) else p.push(PARK_COAST if PARK else PK_FR)
p.emit("mulq").store(F["spd"])     # coasting
p.mark(f"{ev}_tr")
# (P18: METEOR and the prowler's turn are the run's steer, above)
for vel, plus, neg in ((F["vx"], 0, True), (F["vz"], 256, False)):
    sin_of(p, plus)
    p.load(F["spd"]).emit("mulq")
    if neg:
        p.push(0).emit("swap", "sub")             # want = forward * speed
    (p.load(vel).emit("sub").push(PARK_GRIP) if PARK else knob(p.load(vel).emit("sub"), "grip") if L1
     else p.load(vel).emit("sub").push(PK_GRIP)).emit("mulq").load(vel).emit("add").store(vel)
# the scrub (align ~ (v . forward) / speed): speed = 0.3 speed + 0.7 (v . fwd)
sin_of(p)
p.load(F["vx"]).emit("mulq").push(0).emit("swap", "sub")
sin_of(p, 256)
p.load(F["vz"]).emit("mulq", "add", "dup").push(0).emit("lt", f"jz {ev}_al")
p.emit("drop").push(0)
p.mark(f"{ev}_al")
p.push(int(0.7 * ONE)).emit("mulq")
p.load(F["spd"]).push(int(0.3 * ONE)).emit("mulq", "add").store(F["spd"])
p.mark(f"{ev}_ph")
p.load(F["spd"]).push(int(RUN_STRIDE * ONE)).emit("mulq").load(F["ph"]).emit("add").store(F["ph"])   # (a 4-unit stride)
# (the player: "when stationary the player should be in the standing
# position" -- the run held but nothing driven, his speed run down:
# he STANDS, as the tank stands, till the pad drives him again)
p.load(F["spd"]).push(RUN_STAND).emit("lt", f"jz {ev}_rn")
p.set(ANIM, 0).emit(f"jmp {L['motion']}")
p.mark(f"{ev}_rn")
p.set(ANIM, 5).emit(f"jmp {L['motion']}")
# BOXING: the four steps on the latched cross, and he faces it
p.mark(f"{ev}_b")
p.load(F["sty"]).push(2).emit("eq", f"jz {ev}_tank")
# (P18: FENCING, the locked boxer, is gone -- locked is targeting or the run)
p.load(F["latch"]).store(YAW)                 # (P31: his body, as a blow left it)
bt_ = p.label("boxturned")
p.load(TURNED).emit(f"jz {bt_}_p", f"jmp {bt_}")
p.mark(f"{bt_}_p")
p.load(YAW).store(HEAD)
p.mark(bt_)
# P31: THE STRAFE JUMP's flight (below, at the jump): thrown, he keeps
# what the jump gave him -- no step, no drag -- till he lands; and
# (P33) lands THERE: stopped, 3.0 units from where he left the ground.
sjf = p.label("sjfly")
p.load(SJD).emit(f"jz {sjf}")
p.load(F["py"]).emit(f"jz {sjf}")
p.set(ANIM, 0).emit(f"jmp {L['motion']}")
p.mark(sjf)
box_step(ev)
held(spec.PAD_UP | spec.PAD_DOWN | spec.PAD_LEFT | spec.PAD_RIGHT)
p.emit(f"jz {ev}_bi")
p.set(ANIM, 6).emit(f"jmp {L['motion']}")
p.mark(f"{ev}_bi")
p.set(ANIM, 0).emit(f"jmp {L['motion']}")
p.mark(f"{ev}_tank")
p.load(F["sty"]).push(SQ_TARGET).emit("eq", f"jz {ev}_tk")    # P18: TARGETING is
p.set(ANIM, 0).emit(f"jmp {L['motion']}")                      # planted: no step
p.mark(f"{ev}_tk")
p.load(F["py"]).load(F["acmb"]).emit("or", f"jz {L['walk']}_gr")   # aloft: no
p.emit(f"jmp {L['idle']}")                    # stride (the air owns him)
p.mark(f"{L['walk']}_gr")
wb = p.label("wback")
# P21: THE WALK HAS WEIGHT. His pace is a speed that eases to what the pad
# asks (the ramp knob a frame): he leans into a step and settles out of
# it. The heading is still the tank's, exact.
p.load(F["spd"]).push(int(0.8 * ONE)).emit("mulq").store(F["spd"])   # lean it gives him, die away)
p.push(0)
# (P75 read his holding Up and Down with R held as wanting to walk, and let him. P76: they were his CHOOSING THE
# SPOT, which P74 had stopped answering: he is planted, as he made it.)
# P79 (the player: "I liked the walking back and forward when gun aiming in tank instead of planted"): in the yard,
# locked, Up and Down held walk him, as P75 had it.
# P80 ("it needs to be planted because that mode is essentially the smart targeting system"): planted, as he made
# it (P37). P81 ("slowmo it should be planted too"): and with the gun out, in its slowed time, the same -- P80's
# walk with the gun's button held was my reading, and is withdrawn.
p.load(LOCK)
p.load(PLANT).emit("or")
p.emit(f"jz {wb}_lk", f"jmp {wb}_e")
p.mark(f"{wb}_lk")
p.load(F["c3"]).emit(f"jz {wb}_sl")
p.push(TURN_LOCK).load(F["ltap"]).emit("lt", f"jz {wb}_e")
p.mark(f"{wb}_sl")
p.load(QT).emit(f"jz {wb}_t", f"jmp {wb}_e")          # (mid quick turn: he stands)
p.mark(f"{wb}_t")
p.emit("load 1", f"push {spec.PAD_UP}", "and", f"jz {wb}_d")
p.emit("drop")
knob(p, "walk")
p.mark(f"{wb}_d")
p.emit("load 1", f"push {spec.PAD_DOWN}", "and", f"jz {wb}_e")
p.emit("drop").push(0)
knob(p, "walk").emit("sub")
p.mark(f"{wb}_e")
p.load(WSPD).emit("sub")
knob(p, "ramp").emit("mulq").load(WSPD).emit("add").store(WSPD)
sin_of(p)
p.load(WSPD).emit("mulq").load(PX).emit("swap", "sub").store(PX)
sin_of(p, 256)
p.load(WSPD).emit("mulq").load(PZ).emit("add").store(PZ)
# (THE STRIDE GOES BY THE GROUND, not by the frame: the legs knob's
# poses a unit he covers. P21 kept his feet planted exactly -- and at
# the pace the player then chose, the short stride ran at 7.5 steps a
# second; P26 gives a longer stride and fewer poses than planting asks.)
p.load(WSPD).emit("dup").push(0).emit("lt", f"jz {wb}_ab")
p.push(0).emit("swap", "sub")
p.mark(f"{wb}_ab")
knob(p, "legs").emit("mulq").load(WACC).emit("add", "dup")
p.push(0xFFFF).emit("and").store(WACC)
p.emit("shr 16").store(W["dg"])                                    # poses, this frame
p.push(int(0.004 * ONE)).load(WSPD).emit("lt", f"jz {wb}_b")       # forward
p.set(ANIM, 1).load(AF).load(W["dg"]).emit("add").store(AF).emit(f"jmp {L['motion']}")
p.mark(f"{wb}_b")
p.load(WSPD).push(-int(0.004 * ONE)).emit("lt", f"jz {wb}_s")      # back
p.set(ANIM, 1).load(AF).load(W["dg"]).emit("sub").store(AF).emit(f"jmp {L['motion']}")
p.mark(f"{wb}_s")
p.emit("load 1").push(spec.PAD_UP | spec.PAD_DOWN).emit("and", f"jz {wb}_z")
p.emit(f"jmp {L['idle']}")
p.mark(f"{wb}_z")
p.set(WSPD, 0).emit(f"jmp {L['idle']}")
p.emit("load 1", f"push {spec.PAD_UP}", "and", f"jz {wb}")
p.set(ANIM, 1)
p.addi(AF, 1)
sin_of(p)                                     # forward is model +z: (-sin, cos)
p.push(WALK).emit("mulq").load(PX).emit("swap", "sub").store(PX)
sin_of(p, 256)
p.push(WALK).emit("mulq").load(PZ).emit("add").store(PZ)
p.emit(f"jmp {L['motion']}")
# BACK: the tank's other half, at the same pace (tear.py _tank: fwd = +-1),
# the walk played backwards
p.mark(wb)
p.emit("load 1", f"push {spec.PAD_DOWN}", "and", f"jz {L['idle']}")
p.set(ANIM, 1)
p.addi(AF, -1)
sin_of(p)
p.push(WALK).emit("mulq").load(PX).emit("add").store(PX)
sin_of(p, 256)
p.push(WALK).emit("mulq").load(PZ).emit("swap", "sub").store(PZ)
p.emit(f"jmp {L['motion']}")
p.mark(L["idle"])
p.set(ANIM, 0)

# ---- momentum: knockback and lunge, scrubbed by friction ----------------------
p.mark(L["motion"])
ws_ = p.label("wspent")
p.push(1).load(ANIM).emit("lt").load(F["evf"]).emit("or", f"jz {ws_}")
p.set(WSPD, 0)
p.mark(ws_)
# (P10: a style owns its velocity -- no friction while it steps or a flip
# carries him, 0.90 while a swing or a blow commits him; the tank's 0.82)
fr_ = p.label("fric")
p.push(FRIC).store(W["dg"])
p.load(F["sty"]).push(2).emit("eq").load(ANIM).push(2).emit("eq", "and")   # too -- is a strafe: the step has
p.load(F["mv"]).push(MOVE["gun"]).emit("eq", "and").load(F["py"]).push(0).emit("eq", "and")   # its own friction)
p.load(F["evf"]).push(0).emit("eq", "and", f"jz {fr_}_ns")
p.set(SSTR, 1).push(ONE).store(W["dg"]).emit(f"jmp {fr_}")
p.mark(f"{fr_}_ns")
p.load(F["spd"]).emit(f"jz {fr_}_np")
knob(p, "plant").store(W["dg"])
p.mark(f"{fr_}_np")
p.load(F["sty"]).load(F["evf"]).emit("or", f"jz {fr_}")
p.push(int(0.90 * ONE)).store(W["dg"])
p.load(ANIM).push(5).emit("lt", f"jz {fr_}_f")        # 5 run, 6 step: free
p.load(F["evf"]).emit(f"jz {fr_}")
p.mark(f"{fr_}_f")
p.push(ONE).store(W["dg"])
p.mark(fr_)
sjq = p.label("sjfree")
p.load(SJD).emit(f"jz {sjq}")
p.push(ONE).store(W["dg"])
p.mark(sjq)
rp_ = p.label("runpace")                      # step he takes in the run, not the speed
p.push32(ONE)                                 # its own rules are written in
p.load(F["sty"]).push(1).emit("eq", f"jz {rp_}")
p.load(SJD).emit(f"jz {rp_}_sp", f"jmp {rp_}")   # far with L let go in the air as held)
p.mark(f"{rp_}_sp")
p.load(WJN).emit(f"jz {rp_}_k")               # (but a wall jump's throw is its OWN
p.load(F["evf"]).emit(f"jz {rp_}_k", f"jmp {rp_}")   # pace, whatever the run's knob:
p.mark(f"{rp_}_k")                            # it must cross the street)
p.emit("drop")
knob(p, "run")
p.mark(rp_)
p.store(W["stop"])
for pos, vel in ((PX, F["vx"]), (PZ, F["vz"])):
    p.load(pos).load(vel).load(W["stop"]).emit("mulq", "add").store(pos)
    p.load(vel).load(W["dg"]).emit("mulq").store(vel)
if KIN_AIR:
    # (K1: his rise at the frame Y goes down -- nothing if he is on the floor or falling)
    kr_ = p.label("kinrise")
    p.load(spec.REG_PAD).push(spec.PAD_Y).emit("and", f"jz {kr_}_up")
    p.load(KYD).emit(f"jz {kr_}_edge", f"jmp {kr_}")
    p.mark(f"{kr_}_edge")
    p.set(KYD, 1).set(KRV, 0)
    p.push(0).load(F["py"]).emit("lt", f"jz {kr_}")
    p.push(0).load(F["pvy"]).emit("lt", f"jz {kr_}")
    p.load(F["pvy"]).store(KRV).emit(f"jmp {kr_}")
    p.mark(f"{kr_}_up")
    p.set(KYD, 0)
    p.mark(kr_)
# ---- P9: aloft -- the follow owns him, or his own arc ------------------------
av = p.label("air")
p.load(F["uwin"]).emit(f"jz {av}_w")
p.addi(F["uwin"], -1)
p.mark(f"{av}_w")
p.load(F["acmb"]).emit(f"jz {av}_arc")
p.addi(F["acmb"], -1)
p.emit(f"call {L_FOE}")
p.load(F["foe"]).push(0).emit("lt", f"jz {av}_f")
p.mark(f"{av}_lapse")                            # no body aloft, or time: drop
p.set(F["acmb"], 0).emit(f"jmp {av}_arc")
p.mark(f"{av}_f")
p.load(F["acmb"]).emit(f"jz {av}_lapse")
# the body he follows: its slot through f_foe (x, z, py, vy, stop)
def foe(f):
    p.push(int(DS) + DF[f]).load(F["foe"]).push(NF).emit("mul", "add")
foe("py"); p.emit("loadi").push(FOLLOW_GAP).emit("sub", "dup").push(0).emit("lt", f"jz {av}_g0")
p.emit("drop").push(0)
p.mark(f"{av}_g0")
p.load(F["py"]).emit("sub").push(FOLLOW_EASE).emit("mulq").load(F["py"]).emit("add")
p.store(F["py"])
p.set(F["pvy"], 0).set(F["vx"], 0).set(F["vz"], 0)
# turn to face it: the sign of forward x (it - him), a quick fixed step
foe("x"); p.emit("loadi").load(PX).emit("sub").store(W["qx"])
foe("z"); p.emit("loadi").load(PZ).emit("sub").store(W["qz"])
sin_of(p)
p.push(0).emit("swap", "sub").load(W["qz"]).emit("mulq")         # f.x * d.z
sin_of(p, 256)
p.load(W["qx"]).emit("mulq", "sub").store(W["qy"])               # - f.z * d.x
for sign, cmp in ((24, ("push 3277", f"load {int(W['qy'])}")), (-24, (f"load {int(W['qy'])}", "push -3277"))):
    tl_ = p.label("ft")
    p.emit(*cmp).emit("lt", f"jz {tl_}")
    p.addi(YAW, sign)
    p.mark(tl_)
p.load(YAW).push(1023).emit("and").store(YAW)
# hold 0.8 off it along his forward: there = it - forward * 0.8
for pos, fld, plus, sgn in ((PX, "x", 0, 1), (PZ, "z", 256, -1)):
    foe(fld); p.emit("loadi")
    sin_of(p, plus)
    p.push(int(round(FOLLOW_RANGE * ONE))).emit("mulq")
    p.emit("add" if sgn > 0 else "sub")
    p.load(pos).emit("sub").push(FOLLOW_EASE).emit("mulq").load(pos).emit("add").store(pos)
# hang it: while it is not frozen in a blow, it falls no faster than a drift
foe("stop"); p.emit("loadi", f"jz {av}_h")
p.emit(f"jmp {av}_e")
p.mark(f"{av}_h")
foe("vy"); p.emit("loadi").push(-SLOWFALL).emit("lt", f"jz {av}_e")
p.push(-SLOWFALL)
foe("vy"); p.emit("storei")
p.emit(f"jmp {av}_e")
# his own arc: a light rise, a heavy fall, down to the street
p.mark(f"{av}_arc")
# P42: THE STRUCTURES. The slider and the lift move by the lab's own
# clock (the fight's: slowed time slows them). What he stands on is the
# highest top under him that is no more than a step above his feet: his
# height (f_py) is counted from IT, so everything that asks "is he on
# the ground" still asks the same thing. Stepping onto another, his
# height in the room is kept (and a step up is taken); off an edge, he
# is in the air; on the same one, he rides it -- up with the lift,
# along with the slider.
pl = p.label("plats")
p.addi(LABT, 1)
sc_ = p.label("pkstep")                      # (P62: a step on the ground; a catch in the run's air)
p.set(PARK_STEPV, int(PLAT_STEP * ONE) + 1)
p.load(F["sty"]).push(1).emit("eq", f"jz {sc_}")
p.load(F["py"]).emit(f"jz {sc_}")
# P66 (the player: "the jump looks like the player snaps to the highest part of the arc to quick"; his tape
# of P65: 18 of 135 jumps were lifted 0.6 in one frame, three frames off the ground, still rising -- the catch
# taking a jump begun near a face, and the jump then going on from the top, 0.4 the higher): the catch is for
# a jump that has stopped rising. (Rising, not the ground's step either: that lifted him 0.2 the same way.
# A top is under him when his feet are over it.)
p.set(PARK_STEPV, 1)
p.load(F["pvy"]).push(PARK_CATCH_V).emit("lt", f"jz {sc_}")
p.set(PARK_STEPV, PARK_CATCH)
p.mark(sc_)
park_unfold(p)
park_ring(p)
# (each waits at its ends: of the 256 frames one way, the first and the
# last 48 are stood still -- a lift can be stepped onto, and off)
for off_, dst_, k_, base_ in (() if PARK else ((0, PLO4, int(PLAT_SLIDE * ONE / 160), 0), (128, PLT5, int((4.0 - PLAT_LOW) * ONE / 160), int(PLAT_LOW * ONE)))):
    if dst_ is PLO4:
        p.load(PLO4).store(PLOP)
    p.load(LABT).push(off_).emit("add").push(511).emit("and", "dup").push(256).emit("lt", f"jz {pl}_t{off_}")
    p.emit(f"jmp {pl}_u{off_}")
    p.mark(f"{pl}_t{off_}")
    p.push(511).emit("swap", "sub")
    p.mark(f"{pl}_u{off_}")
    p.push(48).emit("sub", "dup").push(0).emit("lt", f"jz {pl}_a{off_}")
    p.emit("drop").push(0)
    p.mark(f"{pl}_a{off_}")
    p.emit("dup").push(160).emit("lt", f"jz {pl}_b{off_}", f"jmp {pl}_c{off_}")
    p.mark(f"{pl}_b{off_}")
    p.emit("drop").push(160)
    p.mark(f"{pl}_c{off_}")
    p.push(k_).emit("mul").push(base_).emit("add").store(dst_)
p.load(F["py"]).load(PGH).emit("add").store(LS0)                   # his feet, in the room
p.set(LS1, 0).set(LS2, -1)
for k_, (u0_, u1_, v0_, v1_, top_, how_) in enumerate(PLATS):
    (bx0_, bz0_), (bx1_, bz1_) = lab_xz(u0_, v1_), lab_xz(u1_, v0_)
    p.push32(bx0_).load(PX).emit("lt").load(PX).push32(bx1_).emit("lt", "and")
    if how_ == "u":
        p.push32(bz0_).load(PZ).load(PLO4).emit("sub", "lt", "and").load(PZ).load(PLO4).emit("sub").push32(bz1_).emit("lt", "and")
    else:
        p.push32(bz0_).load(PZ).emit("lt", "and").load(PZ).push32(bz1_).emit("lt", "and")
    p.emit(f"jz {pl}_n{k_}")
    (p.load(PLT5) if how_ == "y" else p.push32(int(top_ * ONE))).store(W["dmg"])
    p.load(W["dmg"]).push(int(PLAT_STEP * ONE) + 1).emit("sub").load(LS0).emit("lt")      # within a step of his feet
    p.load(PSI).push(k_).emit("eq", "or")                                                 # (or it is the one he rides)
    p.load(LS1).load(W["dmg"]).emit("lt", "and", f"jz {pl}_n{k_}")
    p.load(W["dmg"]).store(LS1).set(LS2, k_)
    p.mark(f"{pl}_n{k_}")
for s_ in range(PARK_NS):                                      # (the same, over the window)
    n_ = p.label("pkhold")
    p.load(SLC(s_, S_X0)).load(PX).emit("lt", f"jz {n_}").load(PX).load(SLC(s_, S_X1)).emit("lt", f"jz {n_}")
    p.load(SLC(s_, S_Z0)).load(PZ).emit("lt", f"jz {n_}").load(PZ).load(SLC(s_, S_Z1)).emit("lt", f"jz {n_}")
    p.load(SLC(s_, S_TOP)).store(W["dmg"])
    p.load(W["dmg"]).load(PARK_STEPV).emit("sub").load(LS0).emit("lt")
    p.load(PSI).load(SLC(s_, S_ID)).emit("eq", "or")
    p.load(LS1).load(W["dmg"]).emit("lt", "and", f"jz {n_}")
    p.load(W["dmg"]).store(LS1).load(SLC(s_, S_ID)).store(LS2)
    p.mark(n_)
p.load(LS2).load(PSI).emit("eq", f"jz {pl}_new")
p.load(LS1).store(PGH)                                             # the same one: he rides it
p.load(F["py"]).emit(f"jz {pl}_rd", f"jmp {pl}")
p.mark(f"{pl}_rd")
p.load(PSI).push(0).emit("lt", f"jz {pl}_rr", f"jmp {pl}")      # (the floor: nothing to ride)
p.mark(f"{pl}_rr")
p.push(int(PARK_ROWS) + R_DD).load(PSI).push(PARK_RW).emit("mul", "add", "loadi").load(PZ).emit("add").store(PZ)
p.emit(f"jmp {pl}")
p.mark(f"{pl}_new")
p.load(LS0).load(LS1).emit("sub").store(F["py"]).load(LS1).store(PGH).load(LS2).store(PSI)
p.push(0).load(F["py"]).emit("lt", f"jz {pl}_dn", f"jmp {pl}")
p.mark(f"{pl}_dn")                                                 # (a step up, or onto it: he stands)
p.set(F["py"], 0)
p.push(0).load(F["pvy"]).emit("lt", f"jz {pl}_z", f"jmp {pl}")
p.mark(f"{pl}_z")
p.set(F["pvy"], 0)
p.mark(pl)
p.load(F["py"]).load(F["pvy"]).emit("or", f"jz {av}_e")
p.push(0).load(F["pvy"]).emit("lt", f"jz {av}_fall")
# P61 ("the first jump should be modulated a bit with how long the jump button is held but not to much"): the
# run's first jump rises under 0.92 of its pull while A is held, 1.45 once let go -- a tap tops out about 0.9
# up, held all the way about 1.4. (Not the flip: "the second jump is not".)
vh_ = p.label("pkhold")
p.load(GRISE)
p.load(F["sty"]).push(1).emit("eq", f"jz {vh_}")
p.load(F["flipu"]).emit(f"jz {vh_}_t", f"jmp {vh_}")
p.mark(f"{vh_}_t")
p.emit("load 1").push(spec.PAD_A).emit("and", f"jz {vh_}_r")
p.emit(f"jmp {vh_}")                                  # (P62: held, its own pull -- 1.28 up, 3.8 far: he always holds)
p.mark(f"{vh_}_r")
p.push(int(1.45 * ONE)).emit("mulq")
p.mark(vh_)
p.store(W["k"])
p.load(F["pvy"]).emit(*((f"load {int(W['k'])}",) if PARK else (f"load {int(GRISE)}",) if LAB else (f"push {JUMP_RISE}",))).emit("sub").store(F["pvy"]).emit(f"jmp {av}_int")
p.mark(f"{av}_fall")
if KIN_AIR:                                        # (K1: at the top with the body he threw up, he hangs)
    kh_ = p.label("kinhang")
    p.load(KHG).emit(f"jz {kh_}")
    p.addi(KHG, -1).set(F["pvy"], 0).set(F["vx"], 0).set(F["vz"], 0)
    # (...and once it has stopped rising he comes level with it, a fifth of the way a frame: his rounds fly level,
    # and from his own height they passed over its head)
    p.push(int(EVY)).load(KHK).emit("add", "loadi").push(1).emit("lt", f"jz {av}_e")
    p.push(int(EY)).load(KHK).emit("add", "loadi").load(F["py"]).emit("sub").push(int(0.2 * ONE)).emit("mulq")
    p.load(F["py"]).emit("add", "maxi 1").store(F["py"]).emit(f"jmp {av}_e")
    p.mark(kh_)
p.load(F["pvy"]).emit(*((f"load {int(GFALL)}",) if LAB else (f"push {JUMP_FALL}",))).emit("sub").store(F["pvy"])
p.mark(f"{av}_int")
p.load(F["py"]).load(F["pvy"]).emit("add").store(F["py"])
p.push(0).load(F["py"]).emit("lt", f"jz {av}_land", f"jmp {av}_e")
p.mark(f"{av}_land")
p.load(F["flipu"]).store(RFLIP)                       # (P50: was it a flip he came down from?)
_lr = p.label("lanceland")
p.load(YLN).emit(f"jz {_lr}")
p.set(RFLIP, 0).set(F["evf"], 0).set(F["evt"], 0)   # (...and the flip he threw it from is over)
p.set(YLSL, 30)                                 # (P94: the slide that follows is the lance's)
p.mark(_lr)
p.set(GRISE, JUMP_RISE).set(GFALL, JUMP_FALL).set(JV0, LEAP_TOP).set(LJMP, 0).push32(LEAPK_D).store(LEAPK)
p.set(F["py"], 0).set(F["pvy"], 0).set(F["flipu"], 0)   # (a landing re-arms the flip)
p.load(YAPK).store(YLH).set(YAPK, 0)
# P50: IN THE RUN, A LANDING IS TAKEN: from a flip, going, a ROLL over
# the shoulder that keeps the speed he has; else ABSORBED in the knees.
rl = p.label("runland")
p.load(F["sty"]).push(1).emit("eq", f"jz {rl}")
p.load(RFLIP).emit(f"jz {rl}_ab")
p.push(ROLL_SPD).load(F["spd"]).emit("lt", f"jz {rl}_ab")
p.set(F["evk"], ROLL_K).set(F["evt"], ROLL_F).set(F["evf"], ROLL_F)
# P68: out of the DIVE the roll is taken up a quarter of the way round -- he comes down flat, head first,
# and that is where the roll's turn is a quarter in: its absorb (upright, in the knees) is not his
p.load(PARK_DV).emit(f"jz {rl}_dv")
p.set(F["evf"], ROLL_F - ROLL_F // 4)
p.mark(f"{rl}_dv")
p.load(F["vx"]).store(F["evx"]).load(F["vz"]).store(F["evz"]).set(RLND, 0).emit(f"jmp {rl}")
p.mark(f"{rl}_ab")
p.set(RLND, LAND_RF)
p.mark(rl)
p.set(PARK_DV, 0)
ld_ = p.label("airdive")
p.load(YDV).emit(f"jz {ld_}")
p.set(PARK_SPQ, BURST_N).set(F["con"], 0).set(YCON, 0).set(PARK_RJS, 1)
p.load(YDV).push(1).emit("eq", f"jz {ld_}_slam")
p.set(YBX, BURST_SPRING).set(YHS, HSPRING_N)       # the handspring: up again, the flip still his
p.set(F["py"], 1).set(F["pvy"], SPRING_V).set(JV0, SPRING_V).set(RLND, 0).set(F["evf"], 0).set(F["evt"], 0)
p.set(GRISE, TAP_G).set(GFALL, PARK_FALL)
p.set(YDV, 0).emit(f"jmp {ld_}")
p.mark(f"{ld_}_slam")
p.set(YBX, BURST_SLAM).set(YDV, 0)
p.mark(ld_)
p.set(WJN, 0).set(WALLT, 0)                           # (...and the wall jumps)
sjl = p.label("sjland")                               # (P33: the strafe jump lands,
p.load(SJD).emit(f"jz {sjl}")                         # and stays where it landed)
p.set(SJD, 0).set(F["vx"], 0).set(F["vz"], 0)
p.mark(sjl)
# P15: THE LANDING, FELT (tear.py 2757: "a dead touchdown reads as cartoony
# no matter how the arc above it is shaped"). The frame shakes and the
# ground answers -- the step's own thud, since a sound of its own is 24
# words of a DMEM with 6. (The archive scales both by the fall's speed and
# dips the camera; one strength here.)
ld_ = p.label("land")
p.load(F["sty"]).push(1).emit("eq", f"jz {ld_}_sh", f"jmp {ld_}")    # one every second, five frames side to side)
p.mark(f"{ld_}_sh")
p.load(F["shake"]).push(LAND_SHAKE).emit("lt", f"jz {ld_}")
p.set(F["shake"], LAND_SHAKE)
p.mark(ld_)
p.set(SG_T["st"], 0).set(LANDT, LAND_FOR + 1)       # (the clock ticks before it is read)
p.mark(f"{av}_e")
if LAB and PLATS:
    # P55 (the player: "the platforms have some geometry issues, clipping
    # and collision"; his tape: 943 frames INSIDE the slider, up to 1.37
    # deep -- it slid into him and nothing put him out -- and the others
    # 0.3 deep at their edges): a structure is a box he is never in. Found
    # inside one -- his middle within its side's reach and his feet under
    # its top by more than a step -- he is put out by the nearest face.
    for k_, (u0_, u1_, v0_, v1_, top_, how_) in enumerate(PLATS):
        (bx0_, bz0_), (bx1_, bz1_) = lab_xz(u0_ - 0.35, v1_ + 0.35), lab_xz(u1_ + 0.35, v0_ - 0.35)
        dp_ = p.label("outof")
        p.push32(bx0_).load(PX).emit("lt").load(PX).push32(bx1_).emit("lt", "and")
        if how_ == "u":
            p.load(PZ).load(PLO4).emit("sub").store(PSZ)
        zc_ = PSZ if how_ == "u" else PZ
        p.push32(bz0_).load(zc_).emit("lt", "and").load(zc_).push32(bz1_).emit("lt", "and", f"jz {dp_}")
        (p.load(PLT5) if how_ == "y" else p.push32(int(top_ * ONE)))
        p.push(int(PLAT_STEP * ONE) + 1).emit("sub").load(F["py"]).load(PGH).emit("add", "lt", f"jz {dp_}_in", f"jmp {dp_}")
        p.mark(f"{dp_}_in")
        # (the nearest face whose way out is clear -- the steps stand side by side, and the nearest face of one is
        # inside the next: tried by the arc's own test of a place, his feet where they are)
        for i_, ops_ in enumerate(((PX, bx0_, False), (PX, bx1_, True), (zc_, bz0_, False), (zc_, bz1_, True))):
            c_, b_, far_ = ops_
            (p.push32(b_).load(c_) if far_ else p.load(c_).push32(b_)).emit("sub").store(int(OUTD) + i_)
        p.push32(0x7FFFFF).store(OUTM).set(OUTI, -1)
        for i_, (cell_, sign_) in enumerate(((PX, -1), (PX, 1), (PZ, -1), (PZ, 1))):
            nm_ = p.label("exit")
            p.load(int(OUTD) + i_).load(OUTM).emit("lt", f"jz {nm_}")
            p.load(PX).store(PTX).load(PZ).store(PTZ).load(F["py"]).load(PGH).emit("add").store(PTY)
            dst_ = PTX if cell_ is PX else PTZ
            p.load(cell_).load(int(OUTD) + i_).push(64).emit("add", "add" if sign_ > 0 else "sub").store(dst_)
            p.emit(f"call {L_PROK}", f"jz {nm_}")
            p.load(int(OUTD) + i_).store(OUTM).set(OUTI, i_)
            p.mark(nm_)
        for i_, (cell_, sign_) in enumerate(((PX, -1), (PX, 1), (PZ, -1), (PZ, 1))):
            fc_ = p.label("face")
            p.load(OUTI).push(i_).emit("eq", f"jz {fc_}")
            p.load(cell_).load(OUTM).push(64).emit("add", "add" if sign_ > 0 else "sub").store(cell_)
            p.mark(fc_)
        p.mark(dp_)
# (P58: the same, over the park's window -- and on the ground only: in the air the arena already refuses a step
# into a structure, and refused there it is a WALL TOUCHED, which a kick needs; put out first, it never was)
po_ = p.label("pkouts")
p.load(F["py"]).emit(f"jz {po_}_g", f"jmp {po_}")
p.mark(f"{po_}_g")
# ASCENSION A2 (IMEM): the slots' eight copies of this are ONE, walked by a pointer -- each bound copied to a
# cell of its own the moment it is first asked for, so the tests give up where they gave up, in the order
# they did, and what follows reads the cells. (1,208 words were this; the walk is ~190.)
PKSP, PKB = cart.var("pk_slot"), cart.var("pk_bound", 5)
p.push(int(PARK_SLOTS)).store(PKSP)
p.mark(f"{po_}_w")

def _bound(k_, f_):
    p.load(PKSP).push(f_).emit("add", "loadi", "dup").store(int(PKB) + k_)
for s_ in range(1 if PALACE else PARK_NS):
    dp_ = p.label("pkout")
    X0_, X1_, Z0_, Z1_ = (int(PKB) + k_ for k_ in range(4))
    _bound(0, S_XX0)
    p.load(PX).emit("lt", f"jz {dp_}").load(PX)
    _bound(1, S_XX1)
    p.emit("lt", f"jz {dp_}")
    _bound(2, S_ZZ0)
    p.load(PZ).emit("lt", f"jz {dp_}").load(PZ)
    _bound(3, S_ZZ1)
    p.emit("lt", f"jz {dp_}")
    p.load(PKSP).push(S_TOP).emit("add", "loadi")
    p.load(PARK_STEPV).emit("sub").load(F["py"]).load(PGH).emit("add", "lt", f"jz {dp_}_in", f"jmp {dp_}")
    p.mark(f"{dp_}_in")
    for i_, (c_, b_, far_) in enumerate(((PX, X0_, False), (PX, X1_, True), (PZ, Z0_, False), (PZ, Z1_, True))):
        (p.load(b_).load(c_) if far_ else p.load(c_).load(b_)).emit("sub").store(int(OUTD) + i_)
    p.push32(0x7FFFFF).store(OUTM).set(OUTI, -1)
    for i_, (cell_, sign_) in enumerate(((PX, -1), (PX, 1), (PZ, -1), (PZ, 1))):
        nm_ = p.label("pkexit")
        p.load(int(OUTD) + i_).load(OUTM).emit("lt", f"jz {nm_}")
        p.load(PX).store(PTX).load(PZ).store(PTZ).load(F["py"]).load(PGH).emit("add").store(PTY)
        dst_ = PTX if cell_ is PX else PTZ
        p.load(cell_).load(int(OUTD) + i_).push(64).emit("add", "add" if sign_ > 0 else "sub").store(dst_)
        p.emit(f"call {L_PROK}", f"jz {nm_}")
        p.load(int(OUTD) + i_).store(OUTM).set(OUTI, i_)
        p.mark(nm_)
    for i_, (cell_, sign_) in enumerate(((PX, -1), (PX, 1), (PZ, -1), (PZ, 1))):
        fc_ = p.label("pkface")
        p.load(OUTI).push(i_).emit("eq", f"jz {fc_}")
        p.load(cell_).load(OUTM).push(64).emit("add", "add" if sign_ > 0 else "sub").store(cell_)
        p.mark(fc_)
    p.mark(dp_)
p.load(PKSP).push(PARK_SW).emit("add", "dup").store(PKSP)
p.push(int(PARK_SLOTS) + PARK_NS * PARK_SW).emit("lt", f"jz {po_}", f"jmp {po_}_w")
p.mark(po_)
# P48 ("The running should feel very good at figuring out where your
# jump and double jump (flip) should land"): WHERE HE WILL COME DOWN. In
# the air on his own arc, the arc is run on to the floor -- the same
# steps, counted -- and he is that many frames further on at the pace
# he has. (The air takes nothing from a jump, so it is exact for the
# run's jump and flip and for the boxer's; a wall is not looked for.)
# P53 (his tape of the lab: 151 jumps, 87 of them onto the structures
# along the north wall, 55 walls touched -- and the mark floating in the
# air, on a step's side, under a structure): THE ARC IS WALKED THROUGH
# THE ROOM, a frame at a time, as he will go: a structure's side or the
# hall's wall stops him the way the arena does (the axis it blocks, the
# other kept), and there is the WALL'S DOT, where he will meet it; a
# structure's top under him as he comes down is where he lands, at its
# height; else the floor.
_sx0, _sz0 = lab_xz(-HALL_U + LAB_EDGE, HALL_V - LAB_EDGE)
_sx1, _sz1 = lab_xz(HALL_U - LAB_EDGE, -HALL_V + LAB_EDGE)
p.emit(f"jmp {L_PROK}_over")
p.mark(L_PROK)                                           # ( -- 1 if he may be at PTX, PTZ with his feet at PTY)
pk = L_PROK
p.push32(_sx0).load(PTX).emit("lt").load(PTX).push32(_sx1).emit("lt", "and")
p.push32(_sz0).load(PTZ).emit("lt", "and").load(PTZ).push32(_sz1).emit("lt", "and", f"jz {pk}_hall")
# (P57: each test gives up at its first failed bound -- along the north
# wall's line first, which every structure shares, so a place out in the
# hall is done with in one test; his heaviest frame spent 40,000 of its
# 54,898 instructions walking the arc, a structure's four bounds every
# step, three times a step along a wall)
if PLATS:
    _wx0, _wx1 = lab_xz(0, max(v1_ for _, _, _, v1_, _, _ in PLATS) + 0.35)[0], lab_xz(0, min(v0_ for _, _, v0_, _, _, _ in PLATS) - 0.35)[0]
    p.push32(_wx0).load(PTX).emit("lt", f"jz {pk}_open").load(PTX).push32(_wx1).emit("lt", f"jz {pk}_open")
for k_, (u0_, u1_, v0_, v1_, top_, how_) in enumerate(PLATS):
    (bx0_, bz0_), (bx1_, bz1_) = lab_xz(u0_ - 0.35, v1_ + 0.35), lab_xz(u1_ + 0.35, v0_ - 0.35)
    if how_ == "u":
        p.load(PTZ).load(PLO4).emit("sub").store(PSZ)
    zc_ = PSZ if how_ == "u" else PTZ
    p.push32(bz0_).load(zc_).emit("lt", f"jz {pk}_n{k_}").load(zc_).push32(bz1_).emit("lt", f"jz {pk}_n{k_}")
    p.push32(bx0_).load(PTX).emit("lt", f"jz {pk}_n{k_}").load(PTX).push32(bx1_).emit("lt", f"jz {pk}_n{k_}")
    (p.load(PLT5) if how_ == "y" else p.push32(int(top_ * ONE)))
    p.push(int(PLAT_STEP * ONE) + 1).emit("sub").load(PTY).emit("lt", f"jz {pk}_side")
    p.mark(f"{pk}_n{k_}")
for s_ in range(PARK_NS):
    n_ = f"{pk}_s{s_}"
    p.load(SLC(s_, S_XX0)).load(PTX).emit("lt", f"jz {n_}").load(PTX).load(SLC(s_, S_XX1)).emit("lt", f"jz {n_}")
    p.load(SLC(s_, S_ZZ0)).load(PTZ).emit("lt", f"jz {n_}").load(PTZ).load(SLC(s_, S_ZZ1)).emit("lt", f"jz {n_}")
    p.load(SLC(s_, S_TOP)).load(PARK_STEPV).emit("sub").load(PTY).emit("lt", f"jz {pk}_side")
    p.mark(n_)
p.mark(f"{pk}_open")
p.push(1).emit("ret")
p.mark(f"{pk}_hall")
p.set(PRKIND, 1).push(0).emit("ret")
p.mark(f"{pk}_side")
p.set(PRKIND, 2).push(0).emit("ret")
p.mark(f"{L_PROK}_over")

lp = p.label("landing")
p.set(LNDON, 0).set(LWON, 0)
p.load(GRISE).store(PGR).load(GFALL).store(PGF)
p.load(F["py"]).emit(f"jz {lp}_pv")
p.load(F["acmb"]).emit(f"jz {lp}_o", f"jmp {lp}")
# P55: ON THE FLOOR, A HELD FOR THE LONG JUMP: where it will land if he lets go now
p.mark(f"{lp}_pv")
p.load(PARK_LJC).emit(f"jz {lp}")
p.load(F["sty"]).push(1).emit("eq", f"jz {lp}")
p.set(PGR, LONG_G).set(PGF, LONG_G)
p.mark(f"{lp}_o")
# the step a frame: at the pace he has, and (a flip in the RUN) at the run's own once the flip is over
for k2_, vel_ in ((0, F["vx"]), (1, F["vz"])):
    p.load(vel_).load(W["stop"]).emit("mulq").store(int(PRD) + k2_)
for k2_, plus_, neg_ in ((2, 0, True), (3, 256, False)):
    sin_of(p, plus_)
    p.load(F["spd"]).emit("mulq")
    if neg_:
        p.push(0).emit("swap", "sub")
    p.load(W["stop"]).emit("mulq").store(int(PRD) + k2_)
p.push(10000).store(PRF1)                                # (out of the run: the pace he has, all the way)
p.load(F["sty"]).push(1).emit("eq", f"jz {lp}_f1")
p.load(F["evf"]).store(PRF1)                             # (in it: a flip's frames at the flip's pace, then the run's own)
p.mark(f"{lp}_f1")
p.load(PX).store(PRX).load(PZ).store(PRZ).load(F["py"]).load(PGH).emit("add").store(PRY)
p.load(F["pvy"]).store(PRVY).set(PRN, 0).set(PRBX, 0).set(PRBZ, 0)
p.load(PRY).store(PARK_APX)
pv_ = p.label("preview")
p.load(F["py"]).emit(f"jz {pv_}", f"jmp {pv_}_e")
p.mark(pv_)                                              # (the preview: the long jump's rise, from his feet)
park_ljv(p)
p.store(PRVY)
p.mark(f"{pv_}_e")
p.mark(f"{lp}_l")
p.addi(PRN, 1)
for k2_, pos_, nxt_, blk_ in ((0, PRX, PNX, PRBX), (1, PRZ, PNZ, PRBZ)):
    sel_ = p.label("arcd")
    p.push(int(PRD) + k2_)
    p.load(PRF1).load(PRN).emit("lt", f"jz {sel_}")
    p.push(2).emit("add")
    p.mark(sel_)
    p.emit("loadi").load(pos_).emit("add").store(nxt_)     # (P54: every frame the whole step is tried again, as the arena does)
# the step, as the arena would take it
p.load(PNX).store(PTX).load(PNZ).store(PTZ).load(PRY).store(PTY).emit(f"call {L_PROK}", f"jz {lp}_w")
p.emit(f"jmp {lp}_mv")
p.mark(f"{lp}_w")
p.load(LWON).emit(f"jz {lp}_w1", f"jmp {lp}_w2")
p.mark(f"{lp}_w1")                                       # (the first wall he meets: its dot)
p.set(LWON, 1).load(PRY).push(int(0.9 * ONE)).emit("add").store(LWY)
for k2_, pos_, nxt_, dst_ in ((0, PRX, PNX, LWX), (1, PRZ, PNZ, LWZ)):
    ws_ = p.label("wsign")
    p.load(pos_).store(dst_)
    p.load(nxt_).load(pos_).emit("eq", f"jz {ws_}_m", f"jmp {ws_}")
    p.mark(f"{ws_}_m")
    p.set(PARK_LWAX, k2_)                     # (P61: which way the wall faces, for its mark)
    p.load(PRKIND).push(1).emit("eq", f"jz {ws_}_p")
    p.push32(int(LAB_EDGE * ONE)).emit(f"jmp {ws_}_q")
    p.mark(f"{ws_}_p")
    p.push32(int(0.35 * ONE))
    p.mark(f"{ws_}_q")
    p.load(pos_).load(nxt_).emit("lt", f"jz {ws_}_n")
    p.load(dst_).emit("add").store(dst_).emit(f"jmp {ws_}")
    p.mark(f"{ws_}_n")
    p.load(dst_).emit("swap", "sub").store(dst_)
    p.mark(ws_)
p.mark(f"{lp}_w2")
p.load(PNX).store(PTX).load(PRZ).store(PTZ).emit(f"call {L_PROK}", f"jz {lp}_wz")
p.load(PRZ).store(PNZ).emit(f"jmp {lp}_mv")                      # (x alone: z is blocked, this frame)
p.mark(f"{lp}_wz")
p.load(PRX).store(PTX).load(PNZ).store(PTZ).emit(f"call {L_PROK}", f"jz {lp}_wb")
p.load(PRX).store(PNX).emit(f"jmp {lp}_mv")                      # (z alone: x is blocked, this frame)
p.mark(f"{lp}_wb")
p.load(PRX).store(PNX).load(PRZ).store(PNZ)
p.mark(f"{lp}_mv")
p.load(PNX).store(PRX).load(PNZ).store(PRZ)
# (P54, his tape: 16 of 36 plain jumps had the mark off by more than a
# third of a unit -- climbing the steps. The game's own rule, followed:
# what holds him up is the highest top under him no more than a step
# above his feet, else the floor; feet below it are STEPPED UP onto it
# at once, rising or not -- coming down, that is the landing -- and the
# arc goes on from there; he lands when he comes down to it.)
p.set(LNDY, 0)
nw_ = p.label("arcwall")
if PLATS:
    _tx0, _tx1 = lab_xz(0, max(v1_ for _, _, _, v1_, _, _ in PLATS))[0], lab_xz(0, min(v0_ for _, _, v0_, _, _, _ in PLATS))[0]
    p.push32(_tx0).load(PRX).emit("lt", f"jz {nw_}").load(PRX).push32(_tx1).emit("lt", f"jz {nw_}")
for k_, (u0_, u1_, v0_, v1_, top_, how_) in enumerate(PLATS):
    (bx0_, bz0_), (bx1_, bz1_) = lab_xz(u0_, v1_), lab_xz(u1_, v0_)
    nt_ = p.label("arctop")
    if how_ == "u":
        p.load(PRZ).load(PLO4).emit("sub").store(PSZ)
    zc_ = PSZ if how_ == "u" else PRZ
    p.push32(bz0_).load(zc_).emit("lt", f"jz {nt_}").load(zc_).push32(bz1_).emit("lt", f"jz {nt_}")
    p.push32(bx0_).load(PRX).emit("lt", f"jz {nt_}").load(PRX).push32(bx1_).emit("lt", f"jz {nt_}")
    (p.load(PLT5) if how_ == "y" else p.push32(int(top_ * ONE))).store(PTY)
    p.load(PTY).push(int(PLAT_STEP * ONE) + 1).emit("sub").load(PRY).emit("lt")          # (within a step of his feet)
    p.load(LNDY).load(PTY).emit("lt", "and", f"jz {nt_}")
    p.load(PTY).store(LNDY)
    p.mark(nt_)
for s_ in range(PARK_NS):
    nt_ = p.label("pktop")
    p.load(SLC(s_, S_X0)).load(PRX).emit("lt", f"jz {nt_}").load(PRX).load(SLC(s_, S_X1)).emit("lt", f"jz {nt_}")
    p.load(SLC(s_, S_Z0)).load(PRZ).emit("lt", f"jz {nt_}").load(PRZ).load(SLC(s_, S_Z1)).emit("lt", f"jz {nt_}")
    p.load(SLC(s_, S_TOP)).store(PTY)
    p.load(PTY).load(PARK_STEPV).emit("sub").load(PRY).emit("lt")
    p.load(LNDY).load(PTY).emit("lt", "and", f"jz {nt_}")
    p.load(PTY).store(LNDY)
    p.mark(nt_)
p.mark(nw_)
p.load(PRY).load(LNDY).emit("lt", f"jz {lp}_ns")                    # (his feet under it: stepped up)
p.load(LNDY).store(PRY)
p.push(0).load(PRVY).emit("lt", f"jz {lp}_d")                       # (coming down: there he is)
p.mark(f"{lp}_ns")
p.push(0).load(PRVY).emit("lt", f"jz {lp}_f2")
p.load(PRVY).load(PGR).emit("sub").store(PRVY).emit(f"jmp {lp}_i2")
p.mark(f"{lp}_f2")
p.load(PRVY).load(PGF).emit("sub").store(PRVY)
p.mark(f"{lp}_i2")
p.load(PRY).load(PRVY).emit("add").store(PRY)
ax_ = p.label("pkapex")
p.load(PARK_APX).load(PRY).emit("lt", f"jz {ax_}")
p.load(PRY).store(PARK_APX)
p.mark(ax_)
p.load(LNDY).load(PRY).emit("lt", f"jz {lp}_d")                     # (down to it)
p.load(PRN).push(120).emit("lt", f"jz {lp}_d", f"jmp {lp}_l")
p.mark(f"{lp}_d")
p.load(PRX).store(LNDX).load(PRZ).store(LNDZ)
p.set(LNDON, 1)
# (P55: ONE marker -- "either it lands on a wall or floor": a wall met first is where the marker is)
p.load(LWON).emit(f"jz {lp}")
p.load(LWX).store(LNDX).load(LWZ).store(LNDZ).load(LWY).store(LNDY)
p.mark(lp)
# ---- P10: THREADING pays (tear.py _parkour_style) ---------------------------
th = p.label("thread")
p.load(F["sty"]).push(1).emit("eq", f"jz {th}")
p.load(ANIM).push(2).emit("eq", f"jz {th}_a", f"jmp {th}")
p.mark(f"{th}_a")
p.push(PK_STYLE_SPEED - 1).load(F["spd"]).emit("lt", f"jz {th}")   # running, not jogging
p.push32(int(PK_NEAR * PK_NEAR * ONE)).store(W["d2"])
for d in range(0 if PALACE else 3):                               # the nearest live demon, squared
    nx = p.label("th_n")
    p.load(dslot(d, "st")).push(3).emit("lt", f"jz {nx}")
    p.load(dslot(d, "x")).load(PX).emit("sub", "dup", "mulq")
    p.load(dslot(d, "z")).load(PZ).emit("sub", "dup", "mulq", "add", "dup")
    p.load(W["d2"]).emit("lt", f"jz {nx}_f")
    p.store(W["d2"]).emit(f"jmp {nx}")
    p.mark(f"{nx}_f")
    p.emit("drop")
    p.mark(nx)
p.push32(int(PK_NEAR * PK_NEAR * ONE)).load(W["d2"]).emit("eq", f"jz {th}_n", f"jmp {th}")
p.mark(f"{th}_n")
# near = d2 * r, r = 1/sqrt(d2) by Newton (no divide on this machine):
# r <- r (1.5 - 0.5 d2 r^2), from 1/3.2, which converges for all d2 < 3.2^2
p.push(int(ONE / PK_NEAR)).store(W["qx"])
for _ in range(5):
    p.load(W["qx"]).emit("dup", "mulq").load(W["d2"]).emit("mulq", "shr 1")
    p.push(int(1.5 * ONE)).emit("swap", "sub").load(W["qx"]).emit("mulq").store(W["qx"])
p.load(W["d2"]).load(W["qx"]).emit("mulq")                 # near
p.push(int(ONE / PK_NEAR)).emit("mulq").push(ONE).emit("swap", "sub")   # close = 1 - near/3.2
p.load(F["spd"]).push(PK_INVTOP).emit("mulq", "dup").push(ONE).emit("swap", "lt", f"jz {th}_f")
p.emit("drop").push(ONE)                                    # fast = min(1, spd/top)
p.mark(f"{th}_f")
p.emit("mulq")
p.load(F["chain"]).emit("dup").push(8).emit("lt", f"jz {th}_c8", f"jmp {th}_c")
p.mark(f"{th}_c8")
p.emit("drop").push(8)
p.mark(f"{th}_c")
p.push(int(0.12 * ONE)).emit("mul").push(ONE).emit("add", "mulq")    # x(1 + 0.12 chain)
p.push(int(0.85 * 16 * ONE)).emit("mulq")                 # x0.85, in the meter's 16ths
p.emit("shr 16").load(SY["pts"]).emit("add").store(SY["pts"])
p.set(SY["idle"], 0)                                       # threading is fighting
p.mark(th)

# ---- pose index: base[anim] + frame within the sequence -----------------------
# 0 idle, 1 walk, 2 a swing, 3 stunned (the archive holds the idle mesh:
# it has no hurt clip), 4 down (idle, tipped over -- see the objects)
# P10: a flip's shape by its progress; the run and the step-drag by their
# gait clocks (the step-drag by its last direction)
sq_ = p.label("squash")                      # P15: the squash's clock, every frame
p.load(LANDT).emit(f"jz {sq_}")
p.addi(LANDT, -1)
p.mark(sq_)
# P73: STRUCK, HE SHOWS IT: high or low, a pose two frames; off his feet, the fall a pose a frame, a third of a
# second on his back, and up a pose two frames -- his own will back when it is done
yr = p.label("yhis")
p.load(YPK).emit(f"jz {yr}")
p.load(F["dead"]).emit(f"jz {yr}_a", f"jmp {yr}_c")
p.mark(f"{yr}_a")
p.load(F["hs"]).emit(f"jz {yr}_c")
p.load(YPK).push(3).emit("eq", f"jz {yr}_r")
p.load(YPT).push(36).emit("lt", f"jz {yr}_g")
p.load(YPT).emit(f"mini {NPOSE['down'] - 1}").push(base["down"]).emit("add", f"jmp {yr}_p")
p.mark(f"{yr}_g")
p.load(YPT).push(36).emit("sub", "shr 1", f"mini {NPOSE['getup'] - 1}").push(base["getup"]).emit("add", f"jmp {yr}_p")
p.mark(f"{yr}_r")
p.load(YPT).emit("shr 1", "mini 7").load(YPK).push(1).emit("sub").push(8).emit("mul", "add").push(base["hurt_hi"]).emit("add")
p.mark(f"{yr}_p")
p.store(POSE).emit(f"jmp {L['pd']}")
p.mark(f"{yr}_c")
p.set(YPK, 0)
p.mark(yr)
# P76 (the player: "it should just be smoother and cool between modes of play"): INTO THE RUN AND OUT OF IT his body
# changed in one frame -- standing, then mid-stride; mid-stride, then standing. Into it he DROPS AND DRIVES (the
# landing's crouch rising into the stride's first pose, five frames); out of it at pace he BRAKES (the stride
# sinking into that crouch and up, eight). On the ground and his own; a blow, a flip or the air has him first.
# P86 (the player: "the running jump dive pose is a hand spring then jump if strung together like id to do front
# hand springing"): off his hands he comes OVER -- the forward flip's second half, hands down to feet under him
# -- and X again in that air is the next one: dive, hands, over, dive
hs_ = p.label("springpose")
p.load(YHS).emit(f"jz {hs_}")
p.addi(YHS, -1)
p.load(F["py"]).emit(f"jz {hs_}_end")
p.load(YDV).emit(f"jz {hs_}_go", f"jmp {hs_}_end")
p.mark(f"{hs_}_go")
# (P92: its own poses -- off his hands, inverted, the legs over, the feet under him -- a pose a frame)
p.push(base["mv_spring"] + HSPRING_N - 1).load(YHS).emit("sub")
p.store(POSE).emit(f"jmp {L['pd']}")
p.mark(f"{hs_}_end")
p.set(YHS, 0)
p.mark(hs_)
if KIN_SWEEP:                                    # K2: the sweep -- out of the tuck his legs are thrown out, till he lands
    sw_ = p.label("sweeppose")
    p.load(KSP).emit(f"jz {sw_}")
    p.load(F["py"]).emit(f"jz {sw_}_end")
    p.load(KSP).push(1).emit("sub", f"mini {NPOSE['mv_sweep'] - 1}").push(base["mv_sweep"]).emit("add").store(POSE)
    p.load(KSP).emit("mini 8").push(1).emit("add").store(KSP)
    p.emit(f"jmp {L['pd']}")
    p.mark(f"{sw_}_end")
    p.set(KSP, 0)
    p.mark(sw_)
ln_ = p.label("lancepose")                       # P84: the lance; P92: its own body -- a straight line, feet first
p.load(YLN).emit(f"jz {ln_}")
p.load(F["py"]).emit(f"jz {ln_}")
p.load(YLN).push(1).emit("sub", f"mini {NPOSE['mv_lance'] - 1}").push(base["mv_lance"]).emit("add").store(POSE)
p.load(YLN).emit("mini 8").push(1).emit("add").store(YLN)
p.emit(f"jmp {L['pd']}")
p.mark(ln_)
ym = p.label("ymode")
# (P92, his tape: P76 began these as the STYLE changed -- and he changes it standing: the drive was played on the
# spot, and the stride then began from his guard in a frame, six times in seven minutes. They begin as the
# STRIDE does, and as it ends.)
p.load(ANIM).load(YSTP).emit("eq", f"jz {ym}_ch", f"jmp {ym}_t")
p.mark(f"{ym}_ch")
p.load(ANIM).push(5).emit("eq", f"jz {ym}_out")
p.load(YSTP).push(2).emit("lt", f"jz {ym}_set")                     # (from standing or walking)
p.load(F["py"]).emit(f"jz {ym}_go", f"jmp {ym}_set")
p.mark(f"{ym}_go")
p.set(YMT, NPOSE["mv_start"]).set(YMKD, 0).emit(f"jmp {ym}_set")
p.mark(f"{ym}_out")
p.load(YSTP).push(5).emit("eq", f"jz {ym}_set")
p.load(ANIM).push(2).emit("lt", f"jz {ym}_set")                     # (to standing or walking)
p.push(int(0.05 * ONE)).load(F["spd"]).emit("lt", f"jz {ym}_set")
p.set(YMT, NPOSE["mv_stop"]).set(YMKD, 1)
# (the stop that begins on the leg he is on: the stride's second half has its own)
p.load(POSE).push(base["run"] + NPOSE["run"] // 4).emit("sub", "dup").push(0).emit("lt", f"jz {ym}_ph", "drop", f"jmp {ym}_set")
p.mark(f"{ym}_ph")
p.push(NPOSE["run"] // 2).emit("lt", f"jz {ym}_set")
p.set(YMKD, 2)
p.mark(f"{ym}_set")
p.load(ANIM).store(YSTP)
p.mark(f"{ym}_t")
p.load(YMT).emit(f"jz {ym}")
p.addi(YMT, -1)
p.load(F["py"]).load(F["hs"]).emit("or").load(F["evf"]).emit("or", f"jz {ym}_g", f"jmp {ym}")
p.mark(f"{ym}_g")
p.load(ANIM).push(2).emit("eq", f"jz {ym}_ok", f"jmp {ym}")
p.mark(f"{ym}_ok")
# P92: THEIR OWN POSES (games/tnd/tools/tnd_moves.py). Into the run: from his guard the weight dropped forward and driven,
# six, to the stride's first. Out of it: the lead foot planted, sat back against his pace, up into the guard,
# eight. (P76 played the landing's crouch for both: standing, then squatting, in a frame.)
p.load(YMKD).emit(f"jz {ym}_in")
p.push(NPOSE["mv_stop"] - 1).load(YMT).emit("sub")
p.load(YMKD).push(2).emit("eq", f"jz {ym}_o1")
p.push(base["mv_stop_l"]).emit(f"jmp {ym}_p")
p.mark(f"{ym}_o1")
p.push(base["mv_stop"]).emit(f"jmp {ym}_p")
p.mark(f"{ym}_in")
p.set(F["ph"], 0)                                                  # (...and the stride, when it comes, is at its first)
p.push(NPOSE["mv_start"] - 1).load(YMT).emit("sub").push(base["mv_start"])
p.mark(f"{ym}_p")
p.emit("add").store(POSE).emit(f"jmp {L['pd']}")
p.mark(ym)
# P125: HIS HIGHEST in this flight (a landing keeps it: the slide after a lance is worth the drop)
ax_ = p.label("apex")
p.load(YAPK).load(F["py"]).emit("lt", f"jz {ax_}")
p.load(F["py"]).store(YAPK)
p.mark(ax_)
# P125 (the player: "the height and player velocity translates to how far and sticky the emenmies are to you,
# think like dragging mutiple downed enemies, like surfing and they clump"): WHAT THE SLIDE STRIKES, IT CARRIES.
# Every body this slide has struck (YCON) is drawn half the way a frame to a place before his feet -- the first
# DRAG_D0 ahead, each next DRAG_DD beyond it, a clump -- and given his pace, for as long as the slide has more
# than DRAG_MIN of it: let go, they slide on from there.
dg_ = p.label("drag")
p.load(ANIM).push(7).emit("eq", f"jz {dg_}_ns")
p.emit(f"jmp {dg_}_s")
p.mark(f"{dg_}_ns")
if not GRIND:
    p.set(YSLW, 0)
p.emit(f"jmp {dg_}")
p.mark(f"{dg_}_s")
p.load(ANIM).push(7).emit("eq", f"jz {dg_}")
p.load(YCON).emit(f"jz {dg_}")
p.push(DRAG_MIN).load(SLV).emit("lt", f"jz {dg_}")
p.set(YDK, 0).set(YDGM, 1).push(DRAG_D0).store(YDD)
p.mark(f"{dg_}_l")
p.load(YCON).load(YDGM).emit("and", f"jz {dg_}_n")
if PALACE and not GRIND:                      # (W1: one the wall has stopped stays at the wall)
    p.load(YSLW).load(YDGM).emit("and", f"jz {dg_}_dw")
    p.emit(f"jmp {dg_}_n")
    p.mark(f"{dg_}_dw")
p.push(int(YREC)).load(YDK).emit("add", "loadi").store(YBR)
p.load(YBR).emit("loadi").store(DGO).load(YBR).push(1).emit("add", "loadi").store(int(DGO) + 1)
for o_, me_, tr_, sg_ in ((0, PX, "ps", "sub"), (1, PZ, "pc", "add")):
    p.load(me_).load(F[tr_]).load(YDD).emit("mulq", sg_)
    p.load(YBR).emit(*(("loadi",) if o_ == 0 else ("push 1", "add", "loadi")), "sub")
    p.push(DRAG_PULL).emit("mulq")
    p.load(YBR).emit(*(("loadi",) if o_ == 0 else ("push 1", "add", "loadi")), "add")
    p.emit("dup").store(int(DGN) + o_)
    p.load(YBR).emit(*(("storei",) if o_ == 0 else ("push 1", "add", "storei")))
# ASCENSION W1 (the player: "make sure the enemies do not glitch behind the wall"): THE DRAG KEEPS TO THE ARENA.
# It put what the slide carries at a place before his feet directly -- a slide along a wall put them through
# it, and there they stayed. Now the arena's own clamp (the step that leaves the street keeps the axis that
# stays on), as every body's own step has.
p.load(YBR).store(KP["p"]).push(int(DGO)).store(KP["o"]).emit(f"call {L_KIA}")
# ...and ("the slide is fun, and should be ranked high when it causes massive damage against a wall"): A BODY THE
# WALL STOPS WHILE THE SLIDE DRIVES IT -- the slide at WALL_SLIDE_V or more -- IS SLAMMED: 2 off it and a point
# more for each 0.06 of the slide's pace (a top-pace slide 5, one off a long drop 8), the wall's own blow on it
# (L_SLAM: its chin taken back, held; folded off the wall if that was all of it), the world held, the lens
# thrown, the gore; it stays at the wall; and it is PAID AS THE SLAM (its own way, not the slide's: no spent
# rule between them), 60 and 10 a point it took. Once a slide a body.
wl_ = p.label("dragwall")
p.load(YBR).emit("loadi").load(DGN).emit("eq").load(YBR).push(1).emit("add", "loadi").load(int(DGN) + 1).emit("eq", "and")
p.emit(f"jz {wl_}_hit", f"jmp {wl_}")
p.mark(f"{wl_}_hit")
p.push(WALL_SLIDE_V - 1).load(SLV).emit("lt", f"jz {wl_}")
if not GRIND:
    p.load(YSLW).load(YDGM).emit("or").store(YSLW)
p.load(YDK).store(YK).load(YBR).store(YAB)
p.load(SLV).push(17).emit("mul", "shr 16").push(1).emit("add").store(LS2)          # (dmg - 1: the slam takes the 1)
p.load(YAB).push(6).emit("add", "loadi").load(LS2).emit("sub", "maxi 1").load(YAB).push(6).emit("add", "storei")
p.push(SLAM_V + 1).emit(f"call {L_SLAM}")
p.set(YSEV, 4).emit(f"call {L_RUPT}")                    # (V2: the wall's blow is a 4: what it finishes ruptures)
p.load(F["stop"]).emit("maxi 7").store(F["stop"]).set(F["shake"], 16)
p.load(YAB).emit("loadi").store(int(SPK)).load(YAB).push(1).emit("add", "loadi").store(int(SPK) + 2)
p.set(int(SPK) + 1, int(0.6 * ONE)).set(int(SPK) + 3, SPARK_FOR * 2).set(SPKM, GORE_M)
for arr_ in (EVX, EVZ):
    p.push(0).push(int(arr_)).load(YDK).emit("add", "storei")
p.load(LS2).push(10).emit("mul").push(70).emit("add").store(YSV)
p.set(YWAY, 0x10C).emit(f"call {L_YPAY}")
p.emit(f"jmp {dg_}_n")
p.mark(wl_)
for arr_, v_ in ((EVX, F["vx"]), (EVZ, F["vz"])):
    p.load(v_).push(int(arr_)).load(YDK).emit("add", "storei")
p.load(YDD).push(DRAG_DD).emit("add").store(YDD)
p.mark(f"{dg_}_n")
p.load(YDGM).emit("shl 1").store(YDGM)
p.addi(YDK, 1)
p.load(YDK).push(NE).emit("lt", f"jz {dg_}", f"jmp {dg_}_l")
p.mark(dg_)
# P125 (the player: "it should be able being able to use the directional depad to manevors the target yellow mark
# and the body lands on it the sighted target, the arm and gun can be the pointer too, i think the lazer goes
# everywhere cause its following the rolled up body, this should look like a stylish shot mid air like matrix"):
# IN THE RUN'S AIR, THE GUN HELD, HE AIMS. Not the flip's tumble: the gun's own pose, locked out, leant at the
# hips toward the yellow mark (below, the bend) and turned to face it -- the laser leaves a hand that holds still.
# (The flip goes on under it; let go of the gun, he is in it where it has got to.)
aq_ = p.label("airaim")
p.set(YAIR, 0)
p.load(F["sty"]).push(1).emit("eq", f"jz {aq_}")
p.load(F["py"]).emit(f"jz {aq_}")
p.load(GT["shoot"]).emit(f"jz {aq_}")
p.load(LNDON).emit(f"jz {aq_}")
p.set(YAIR, 1)
p.load(YAD).push(1).emit("eq", f"jz {aq_}_h")
p.load(YADH).store(HEAD)
p.mark(f"{aq_}_h")
p.push(base["gun"] + AIR_AIM_F).store(POSE).emit(f"jmp {L['pd']}")
p.mark(aq_)
fp = p.label("flippose")
p.load(F["evf"]).emit(f"jz {fp}")
p.load(F["evt"]).load(F["evf"]).emit("sub")
_EV_SEQS = ("flip_fwd", "flip_back", "flip_cart", "flip_cart", "dodge_fwd", "dodge_back", "dodge_left", "dodge_right")
# P49: THE WHOLE CLIP, WHATEVER ITS FRAMES. A flip or a dodge played its
# clip a pose a frame: the boxer's quick flip (ten frames) and the
# tank's dodge (six) showed the first half of theirs and were cut off
# mid-shape. Now the pose is the clip's own at the same fraction.
EV_LENS = sorted({QD_F, QF_T, WJ_FRAMES, ROLL_F} | {n_ for _, n_ in FLIPS})
_EV_SEQS = _EV_SEQS + ("acro_roll",)          # (P50: evade kind 8, the roll)
assert _EV_SEQS[ROLL_K] == "acro_roll"
p.push(ONE).emit("mul").store(LS0)                       # (progress, in frames x ONE)
for n_ in EV_LENS:
    nk = p.label("fpn")
    p.load(F["evt"]).push(n_).emit("eq", f"jz {nk}")
    p.load(LS0).push(int(round(ONE / n_))).emit("mulq").store(LS0)
    p.mark(nk)
for k, seq in enumerate(_EV_SEQS):
    nk = p.label("fp")
    p.load(F["evk"]).push(k).emit("eq", f"jz {nk}")
    p.load(LS0).push(NPOSE[seq]).emit("mul", "shr 16")
    p.emit("dup").push(NPOSE[seq] - 1).emit("swap", "lt", f"jz {nk}_c")
    p.emit("drop").push(NPOSE[seq] - 1)
    p.mark(f"{nk}_c")
    p.push(base[seq]).emit("add").store(POSE).emit(f"jmp {L['pd']}")
    p.mark(nk)
p.mark(fp)
gp_ = p.label("gaitpose")
sp7 = p.label("slidepose")
p.load(ANIM).push(7).emit("eq", f"jz {sp7}")
p.load(SLF).emit("shr 1")                                       # going down: a pose two frames
p.load(SLT).push(SLIDE_UP).emit("lt", f"jz {sp7}_d")            # ...or coming up, by what is left
p.emit("drop").load(SLT).emit("shr 1")
p.mark(f"{sp7}_d")
p.emit("dup").push(3).emit("swap", "lt", f"jz {sp7}_c")         # 3 < it: the slide itself
p.emit("drop").push(3)
p.mark(f"{sp7}_c")
p.push(base["slide"]).emit("add").store(POSE).emit(f"jmp {L['pd']}")
p.mark(sp7)
p.load(ANIM).push(5).emit("eq", f"jz {gp_}_k")
# P50: THE RUN, IN THE AIR, LEAPS -- its shape by how fast he rises or
# falls -- and COMING DOWN, it is absorbed before the stride takes up
lpo = p.label("leap")
p.load(F["py"]).emit(f"jz {lpo}_g")
p.load(F["acmb"]).emit(f"jz {lpo}_a", f"jmp {lpo}_g")
p.mark(f"{lpo}_a")
_ln = NPOSE["acro_leap"] - 1
assert NPOSE["acro_long"] == NPOSE["acro_leap"] == 13
p.load(JV0).load(F["pvy"]).emit("sub").load(LEAPK).emit("mulq", "shr 16")
p.emit("dup").push(0).emit("lt", f"jz {lpo}_lo")
p.emit("drop").push(0)
p.mark(f"{lpo}_lo")
p.emit("dup").push(_ln).emit("swap", "lt", f"jz {lpo}_hi")
p.emit("drop").push(_ln)
p.mark(f"{lpo}_hi")
# (P51: the leg that drives is the one that was swinging: off the right
# foot -- the stride's middle half, its stance -- the LEFT knee comes up)
p.push(base["acro_leap"]).load(RPH).push(4).emit("sub").push(8).emit("lt", f"jz {lpo}_r")
p.emit("drop").push(base["acro_leap_l"])
p.mark(f"{lpo}_r")
p.load(LJMP).emit(f"jz {lpo}_nl")                                          # (P52: the long jump's hang and jackknife)
p.emit("drop").push(base["acro_long"])
p.mark(f"{lpo}_nl")
p.emit("add").store(POSE).set(RLND, 0).emit(f"jmp {L['pd']}")
p.mark(f"{lpo}_g")
p.load(RLND).emit(f"jz {lpo}")
p.addi(RLND, -1)
p.load(RLND).emit(f"jz {lpo}_end")
p.push(LAND_RF - 1).load(RLND).emit("sub").push(base["acro_land"]).emit("add").store(POSE).emit(f"jmp {L['pd']}")
p.mark(f"{lpo}_end")                                       # (P51: the landing ends in the stride's first pose:
p.set(F["ph"], 0)                                          # the stride takes up from it)
p.mark(lpo)
p.load(F["ph"]).emit("shr 16").push(15).emit("and").store(RPH)
p.load(F["ph"]).emit("shr 16").push(15).emit("and").push(base["run"])
p.emit("add")
p.store(POSE).emit(f"jmp {L['pd']}")
p.mark(f"{gp_}_k")
p.load(ANIM).push(6).emit("eq", f"jz {gp_}")
beat_pose(lambda: p.load(F["ph"]).emit("shr 16").push(15).emit("and"), 64, 15)             # (M5: a cycle a beat)
for k, seq in enumerate(("kite_fwd", "kite_back", "kite_left", "kite_right")):
    nk = p.label("kp")
    p.load(F["kdir"]).push(k).emit("eq", f"jz {nk}")
    p.push(base[seq]).emit("add").store(POSE).emit(f"jmp {L['pd']}")
    p.mark(nk)
p.emit("drop")
p.mark(gp_)
ap = p.label("airpose")                      # ALOFT and not swinging: the
p.load(ANIM).push(2).emit("eq", f"jz {ap}_n", f"jmp {ap}")   # air pose by
p.mark(f"{ap}_n")                            # his rise (7 samples, 0.16..-0.16)
p.load(F["py"]).load(F["acmb"]).emit("or", f"jz {ap}")
p.push(int(round(0.16 * ONE)) + int(round(0.16 / 6 * ONE))).load(F["pvy"]).emit("sub")
p.push(int(round(3 / 0.16 * ONE))).emit("mulq", "shr 16", "dup").push(0).emit("lt", f"jz {ap}_lo")
p.emit("drop").push(0)
p.mark(f"{ap}_lo")
p.emit("dup").push(6).emit("swap", "lt", f"jz {ap}_hi")
p.emit("drop").push(6)
p.mark(f"{ap}_hi")
apj = p.label("sjpose")
p.load(SJD).emit(f"jz {apj}")
p.push(int(SJB) - 1).load(SJD).emit("add", "loadi", "add").store(POSE).emit(f"jmp {L['pd']}")
p.mark(apj)
p.push(base["air"]).emit("add").store(POSE).emit(f"jmp {L['pd']}")
p.mark(ap)
p.load(ANIM).push(2).emit("eq", f"jz {L['pm']}")
assert NPOSE["gs_stomp"] == NPOSE["jab"] and NPOSE["gs_stomp_r"] == NPOSE["cross"]
sp_ = p.label("stomppose")
p.load(YGND).emit(f"jz {sp_}")
p.load(F["mv"]).push(base["gs_stomp_r"] - base["gs_stomp"]).emit("mul").push(base["gs_stomp"]).emit("add")
p.load(AF).emit("add").store(POSE).emit(f"jmp {L['pd']}")
p.mark(sp_)
row(PMT, F["mv"], "pose")
p.load(AF).emit("add").store(POSE).emit(f"jmp {L['pd']}")
p.mark(L["pm"])
# P15: THE TOUCHDOWN'S KNEES. Standing or walking out of a landing he
# takes it in the legs -- the archive's own absorb, four poses, two frames
# each; anything he DOES (a swing, a flip, the air) is posed above and wins.
p.load(LANDT).emit(f"jz {sq_}_n")
p.push(LAND_FOR).load(LANDT).emit("sub", "shr 1").push(base["land"]).emit("add")
p.store(POSE).emit(f"jmp {L['pd']}")
p.mark(f"{sq_}_n")
p.load(ANIM).push(1).emit("eq", f"jz {L['pi']}")
beat_pose(lambda: p.load(AF).push(NPOSE["walk"] - 1).emit("and"), 4 * NPOSE["walk"], NPOSE["walk"] - 1)   # (M5: a stride a beat)
p.push(base["walk"]).emit("add")  # 60 Hz: PLANTED
p.store(POSE).emit(f"jmp {L['pd']}")
p.mark(L["pi"])
dp_ = p.label("drawpose")                # it is drawn (the shot's own first poses)
p.load(DRAW).emit(f"jz {dp_}")
p.load(DRAW).emit("dup").push(4).emit("swap", "lt", f"jz {dp_}_c")
p.emit("drop").push(4)
p.mark(f"{dp_}_c")
p.push(base["gun"]).emit("add").store(POSE).emit(f"jmp {L['pd']}")
p.mark(dp_)
p.addi(IDLE, 1)                              # (the idle at 30 Hz: a pose
p.load(IDLE).push(2 * NPOSE["idle"]).emit("lt", f"jz {L['iw']}")   # held two)
beat_pose(lambda: p.load(IDLE).emit("shr 1"), NPOSE["idle"])                            # (M5: the groove is one bar)
if BEAT_ON:                                  # (...its last pose and no further: the rounding up is a bar's 118th)
    p.emit("dup").push(NPOSE["idle"] - 1).emit("swap", "lt", f"jz {L['iw']}_c")
    p.emit("drop").push(NPOSE["idle"] - 1)
    p.mark(f"{L['iw']}_c")
p.push(base["idle"]).emit("add").store(POSE)
p.emit(f"jmp {L['pd']}")
p.mark(L["iw"])
p.set(IDLE, 0).set(POSE, base["idle"])
p.mark(L["pd"])
sp_ = p.label("strafepose")
p.load(SSTR).emit(f"jz {sp_}")
# (S3: the ONE BODY baked for it -- the step's legs, bone for bone, with both hands on the gun, locked out: S1 set
#  the shot's own frame on the step's hips, two halves of two poses, and he saw "extra elbows")
# (S4: at the height of the draw the shot's frame is at -- the gun's own clip's rise, hold and fall, as P91's)
p.push(int(GB_ST)).load(AF).emit("mini 17", "add", "loadi").push(GB_N - SG_N).emit("sub", "maxi 0").emit("dup").store(SGS).push(16).emit("mul")
p.load(F["ph"]).emit("shr 16").push(15).emit("and", "add")
for k, seq in enumerate(("sg_fwd", "sg_back", "sg_left", "sg_right")):
    nk = p.label("skp")
    p.load(F["kdir"]).push(k).emit("eq", f"jz {nk}")
    p.push(base[seq]).emit("add").store(POSE).emit(f"jmp {sp_}")
    p.mark(nk)
p.emit("drop")
p.mark(sp_)
p.emit(f"jmp {L['frozen']}")

# ---- down: he tips over backwards, and after the beat, A is a new run --------
DEATH_BEAT = 46                                     # tear.py
p.mark(L["dead"])
p.addi(F["dead"], 1)
# M1: THE RUN'S END, on its first frame down: the record takes what this run did, and it is owed to the card
re_ = p.label("runend")
p.load(F["dead"]).push(2).emit("eq", f"jz {re_}")                       # (the blow set 1; its first pass here, 2)
p.load(YFLR).emit(f"jz {re_}")                                         # (a run that never began: nothing)
p.set(PNEW, 0)
p.load(int(PRC) + 2).load(YFLR).emit("lt", f"jz {re_}_f")
p.load(YFLR).store(int(PRC) + 2).set(PNEW, 1)
p.mark(f"{re_}_f")
if BEST:
    # (B4, the player: "the starting film shows the very old film instead of the recording on first boot with no
    # record set during a run" -- a film is its own cart's, and only a record wrote one: after an update the title
    # had his old film's place empty until he passed a record set carts ago. Now a run that passes the record, OR
    # ends while the title has no film of THIS cart, gives the title its best floor: "the last strong memory")
    p.load(BBST).emit(f"jz {re_}_b")
    p.load(PNEW).load(BHAVE).emit("push 1", "xor", "or", f"jz {re_}_b")
    p.set(BHAVE, 1).load(BBST).push(1).emit("sub").store(BSLOT).load(BBLEN).store(BLEN)
    p.set(BWS, 1)                                  # (B2: and it is owed to the card)
    p.mark(f"{re_}_b")
for o_, c_ in ((3, YBRK), (5, YMCB), (6, YRT)):
    p.load(int(PRC) + o_).load(c_).emit("lt", f"jz {re_}_{o_}")
    p.load(c_).store(int(PRC) + o_)
    p.mark(f"{re_}_{o_}")
p.addi(int(PRC) + 4, 1)
p.load(PRF).push(4).emit("or").store(PRF)
p.mark(re_)
p.load(F["dead"]).push(42).emit("lt", f"jz {L['dead']}_t")
p.load(F["dead"]).push(6).emit("mul").store(F["tilt"])    # to ~89 degrees
p.mark(f"{L['dead']}_t")
p.push(DEATH_BEAT).load(F["dead"]).emit("lt")
fresh(spec.PAD_A)
p.emit("and", f"jz {L['frozen']}")
# RETRY: a fresh run -- full health, the start, a new wave (tear.py _retry)
RETRY_CELLS = ((PX, START_X), (PZ, START_Z), (YAW, START_YAW), (CY, START_YAW),
             (WOKE, 0), (ANIM, 0), (AF, 0),
             (PHP, 140), (F["dead"], 0), (F["tilt"], 0), (F["hs"], 0),
             (F["stop"], 0), (F["vx"], 0), (F["vz"], 0), (F["buf"], 0),
             (F["c3"], 0), (F["fight"], 0), (F["wave"], 0), (SFX_T, SFX_N),
             (F["py"], 0), (F["pvy"], 0), (F["acmb"], 0), (F["uwin"], 0),
             (F["sty"], 0), (F["chain"], 0), (F["cgr"], 0), (F["slow"], 0), (F["skip"], 0),
             (F["spd"], 0), (F["evf"], 0), (F["flipu"], 0), (F["tgt"], 0),
             (F["plc"], 0), (F["sec"], 0),
             (SY["n"], HORDE0), (SY["dx"], 0), (SY["dst"], 0),      # (the horde, anew)
             (SY["pts"], 0), (SY["combo"], 0), (SY["idle"], 0), (int(S_SHOWN), 255),
             *((int(S_REC) + i, 255) for i in range(5)),
             *((imp(i, "st"), 0) for i in range(N_IMP)))       # (P20b: no swarm)
for c, v in RETRY_CELLS:
    p.set(c, v)
p.set(WHOP, -1)
p.set(YFLR, 0)
p.push32(LAB_START[0]).store(PX).push32(LAB_START[1]).store(PZ).set(YAW, LAB_YAW).set(CY, LAB_YAW).set(HEAD, LAB_YAW)
for k in range(0 if L8 else len(GATES)):        # (P19: and every gate shut again)
    for half in (0, 2):
        a_, bit_ = GT_W[k * GT_N + half], GT_W[k * GT_N + half + 1]
        p.load(int(CMAP) + a_).push32(~bit_ & 0xFFFFFFFF).emit("and").store(int(CMAP) + a_)
# (the wave: the three are marked gone, and the fight's own respawn -- below,
# this same frame -- fetches the new one, as the pause's QUIT always did)
for d in range(3):
    p.set(dslot(d, "st"), 4)
p.set(F["wave"], -1)
p.load(PX).store(AR["ox"]).load(PZ).store(AR["oz"])
p.load(PX).store(PRVX).load(PZ).store(PRVZ)

p.mark(L["frozen"])
# ---- one mover request: the whole posed body ----------------------------------
tp = p.label("tacklepose")
p.load(PASSK).push(2).emit("eq").load(ANIM).push(2).emit("eq", "and", f"jz {tp}")
p.load(AF).emit("shr 2", "dup").push(NPOSE["slide"] - 1).emit("swap", "lt", f"jz {tp}_c")
p.emit("drop").push(NPOSE["slide"] - 1)
p.mark(f"{tp}_c")
p.push(base["slide"]).emit("add").store(POSE)
p.mark(tp)
p.load(POSE).store(UPOSE)
p.load(POSE)
p.push(SPAN).emit("mul").push(int(BANK)).emit("add")
for cell_, step_ in ((UPPER + 1, CM_LEN[0]), (UPPER + 3, CM_LEN[1]), (LOWER + 1, CM_LEN[2]), (LOWER + 3, 0)):
    p.emit("dup").store(cell_)
    if step_:
        p.push(step_).emit("add")
p.emit("drop")
# P43 (the player, of the lab): "The gun needs to be always held in
# ready position if the gun button is held." His body is two halves
# with a pose each: while the gun is up (B down, or just let go) and
# he is not throwing a blow, reeling, down or in a flip, his UPPER
# half is the gun's own ready pose -- over whatever his legs are
# doing: standing, walking, the boxer's steps, the run, the air.
# (The locked run has its own one-handed poses and keeps them.)
gr = p.label("gunready")
p.load(LJMP).emit(f"jz {gr}_dv", f"jmp {gr}")
p.mark(f"{gr}_dv")
p.load(DRAW).emit(f"jz {gr}")
p.load(YAIR).emit(f"jz {gr}_ya", f"jmp {gr}")
p.mark(f"{gr}_ya")
p.load(ANIM).push(2).emit("lt").load(ANIM).push(5).emit("eq", "or", f"jz {gr}")
p.load(F["evf"]).emit(f"jz {gr}_e", f"jmp {gr}")
p.mark(f"{gr}_e")
p.load(ANIM).push(5).emit("eq").load(LOCK).emit("and", f"jz {gr}_g", f"jmp {gr}")
p.mark(f"{gr}_g")
p.load(DRAW).emit("dup").push(4).emit("swap", "lt", f"jz {gr}_c")
p.emit("drop").push(4)
p.mark(f"{gr}_c")
p.push(base["gun"]).emit("add").store(LS0)
p.load(LS0).store(UPOSE)
p.load(LS0)
p.push(SPAN).emit("mul").push(int(BANK)).emit("add", "dup").store(UPPER + 1).push(CM_LEN[0]).emit("add").store(UPPER + 3)
p.mark(gr)
# P66: ON THE RUN his upper half is the gun's, fired (B) -- over the stride, the leap or the landing,
# whichever his legs are in
ru = p.label("pkupper")
p.load(LJMP).emit(f"jz {ru}_dv", f"jmp {ru}")
p.mark(f"{ru}_dv")
p.load(F["sty"]).push(1).emit("eq").load(ANIM).push(5).emit("eq", "and", f"jz {ru}")
p.load(YAIR).emit(f"jz {ru}_ya", f"jmp {ru}")
p.mark(f"{ru}_ya")
p.load(F["evf"]).emit(f"jz {ru}_e", f"jmp {ru}")
p.mark(f"{ru}_e")
p.load(RSHOT).emit(f"jz {ru}")
p.push(base["gun"] + 5 + RUN_ARM).load(RSHOT).emit("sub", f"mini {base['gun'] + NPOSE['gun'] - 1}").store(LS0)
p.load(LS0).store(UPOSE)
p.load(LS0)
p.push(SPAN).emit("mul").push(int(BANK)).emit("add", "dup").store(UPPER + 1).push(CM_LEN[0]).emit("add").store(UPPER + 3)
p.mark(ru)
# P91 (the player: "make sure it all looks like a single mesh ... the running legs should be the same, and the
# gun holding from when strationary torso"): where his upper half has just been made the gun's over the
# stride, a leap or the landing, he is instead the ONE BODY baked for it (games/tnd/tools/tnd_gunbody.py): the same
# legs, bone for bone, and the two-handed hold at the height of the draw that gun frame is. Both halves, one
# pose: there is no join. (Over any other legs -- standing, the boxer's steps, a dive -- two halves, joined.)
ob = p.label("onebody")
p.load(YGB).store(LS1)                                         # (one body last frame?)
p.set(YGB, 0)
p.load(UPOSE).load(POSE).emit("eq", f"jz {ob}_d", f"jmp {ob}_aw")
p.mark(f"{ob}_d")
p.load(UPOSE).push(base["gun"]).emit("sub").store(LS0)
p.push(-1).load(LS0).emit("lt").load(LS0).push(NPOSE["gun"]).emit("lt", "and", f"jz {ob}")
p.push(int(GB_ST)).load(LS0).emit("add", "loadi").store(YGS)
p.set(YGA, 2).emit(f"jmp {ob}_fam")
# (P92, his tape: the gun gone, the hold became the stride's pumping arms in ONE frame, twelve times in seven
# minutes. Two frames of the hold half-taken between them.)
p.mark(f"{ob}_aw")
p.load(YGA).emit(f"jz {ob}")
p.load(LS1).emit(f"jz {ob}_gone")
p.addi(YGA, -1).set(YGS, 0).emit(f"jmp {ob}_fam")
p.mark(f"{ob}_gone")
p.set(YGA, 0).emit(f"jmp {ob}")
p.mark(f"{ob}_fam")
for k_, (legs_, gb_) in enumerate(GB_FAM):
    n_ = NPOSE[legs_]
    assert NPOSE[gb_] == GB_N * n_, (gb_, NPOSE[gb_], n_)
    p.load(POSE).push(base[legs_]).emit("sub", "dup").push(0).emit("lt", f"jz {ob}_a{k_}", "drop", f"jmp {ob}_n{k_}")
    p.mark(f"{ob}_a{k_}")
    p.emit("dup").push(n_).emit("lt", f"jz {ob}_b{k_}")
    # (the pose of BOTH halves this frame is kept in UPOSE; POSE stays the legs' own, so a frame of slowed
    # time that does not pose him again still finds the legs it knows)
    p.load(YGS).push(n_).emit("mul", "add").push(base[gb_]).emit("add").store(UPOSE)
    p.emit(f"jmp {ob}_set")
    p.mark(f"{ob}_b{k_}")
    p.emit("drop")
    p.mark(f"{ob}_n{k_}")
p.emit(f"jmp {ob}")
p.mark(f"{ob}_set")
p.set(YGB, 1)
p.load(UPOSE).push(SPAN).emit("mul").push(int(BANK)).emit("add")
for cell_, step_ in ((UPPER + 1, CM_LEN[0]), (UPPER + 3, CM_LEN[1]), (LOWER + 1, CM_LEN[2]), (LOWER + 3, 0)):
    p.emit("dup").store(cell_)
    if step_:
        p.push(step_).emit("add")
p.emit("drop")
p.mark(ob)
# P93 (the same asking: "make sure it all looks like a single mesh"): the gun's own clip is a whole body, and
# to put the round on a head or a leg his upper half was TURNED AT THE WAIST -- on a fifth of the tank's frames
# by over ten degrees, by fifty at the most: the one place a whole pose still broke in two. A man aiming up or
# down hinges at his hips: each frame of the gun's clips is in the cart six times more, leant there 15, 30 and
# 45 degrees up and down (games/tnd/tools/tnd_gunbody.py), and he is the one nearest his bend. What is left over -- seven
# and a half degrees at the most -- is still turned at the waist, as all of it was.
aa = p.label("aimed")
p.set(YAJ, 0).set(YAI, 0)
# R2: THE RUN'S ONE BODY, LEANT -- over the stride, the gun at its ready, nearly out or locked out: the lean
# nearest his bend (15, 30, 45 down), as P93's rule has it for the standing gun
p.load(YGB).emit(f"jz {aa}_g")
p.load(UPOSE).push(base["gb_run"]).emit("sub", "dup").store(LS1)
p.push(0).emit("lt", "push 1", "xor").load(LS1).push(GB_N * 16).emit("lt", "and", f"jz {aa}")   # (gb_run)
p.push(1).load(YGS).emit("lt", f"jz {aa}")                                                      # (ready or up)
p.load(WBEND).push(3).emit("mul").push(64).emit("add", "shr 7", "maxi 0", "mini 3").emit("dup").store(YAJ)
p.emit(f"jz {aa}")
p.load(LS1).push(15).emit("and")                                                                 # (its frame)
p.load(YAJ).push(1).emit("sub").push(16).emit("mul", "add")                                      # (locked out, leant)
p.push(base["gl_run"]).emit("add").store(UPOSE)
p.load(YAJ).push(683).emit("mul", "shr 4").store(YAI)
p.load(UPOSE).push(SPAN).emit("mul").push(int(BANK)).emit("add")
for cell_, step_ in ((UPPER + 1, CM_LEN[0]), (UPPER + 3, CM_LEN[1]), (LOWER + 1, CM_LEN[2]), (LOWER + 3, 0)):
    p.emit("dup").store(cell_)
    if step_:
        p.push(step_).emit("add")
p.emit("drop", f"jmp {aa}")
p.mark(f"{aa}_g")
p.load(UPOSE).load(POSE).emit("eq", f"jz {aa}")                     # (a whole pose)
p.load(WBEND).push(3).emit("mul").push(64).emit("add", "shr 7", "maxi -3", "mini 3").store(LS0)
p.load(LS0).emit(f"jz {aa}")
p.push(0).load(LS0).emit("lt", f"jz {aa}_neg")                      # (0 < it: down)
p.load(LS0).push(2).emit("add", f"jmp {aa}_j")
p.mark(f"{aa}_neg")
p.load(LS0).push(3).emit("add")
p.mark(f"{aa}_j")
p.store(LS1)                                                       # (which of the six)
for k_, (clip_, ga_) in enumerate((("gun", "ga_gun"), ("gun_charged", "ga_gun_charged"))):
    n_ = NPOSE[clip_]
    assert NPOSE[ga_] == 6 * n_, (ga_, NPOSE[ga_])
    p.load(POSE).push(base[clip_]).emit("sub", "dup").push(0).emit("lt", f"jz {aa}_in{k_}", "drop", f"jmp {aa}_nx{k_}")
    p.mark(f"{aa}_in{k_}")
    p.emit("dup").push(n_).emit("lt", f"jz {aa}_no{k_}")
    p.load(LS1).push(n_).emit("mul", "add").push(base[ga_]).emit("add").store(UPOSE)
    p.emit(f"jmp {aa}_set")
    p.mark(f"{aa}_no{k_}")
    p.emit("drop")
    p.mark(f"{aa}_nx{k_}")
p.emit(f"jmp {aa}")
p.mark(f"{aa}_set")
p.load(LS0).store(YAJ)
p.load(LS0).push(683).emit("mul", "shr 4").store(YAI)               # (fifteen degrees: 42.67 of 1,024)
p.load(UPOSE).push(SPAN).emit("mul").push(int(BANK)).emit("add")
for cell_, step_ in ((UPPER + 1, CM_LEN[0]), (UPPER + 3, CM_LEN[1]), (LOWER + 1, CM_LEN[2]), (LOWER + 3, 0)):
    p.emit("dup").store(cell_)
    if step_:
        p.push(step_).emit("add")
p.emit("drop")
p.mark(aa)
rv_ = p.label("rival")
p.addi(RIV_T, 1).load(RIV_T).push(2 * NPOSE["idle"]).emit("lt", f"jz {rv_}_w", f"jmp {rv_}")
p.mark(f"{rv_}_w")
p.set(RIV_T, 0)
p.mark(rv_)
for e_ in ENEMY:                         # each of the crowd: its own place in its size's idle
    en_ = p.label("enemy")
    if e_.get("rival"):                  # (P42: the clone: the player's own idle, through the rival's descriptors)
        p.load(e_["clk"]).emit("shr 1").push(base["idle"]).emit("add")
        yp_ = p.label("ydouble")
        p.load(e_["walk"]).emit(f"jz {yp_}_w")
        p.emit("drop").load(e_["ph"]).emit("shr 16").push(31).emit("and").push(base["walk"]).emit("add")
        p.mark(f"{yp_}_w")
        yard_pose(e_)
        p.push(SPAN).emit("mul").push(int(BANK)).emit("add")
        for cell_, step_ in ((int(RDESC) + 1, CM_LEN[0]), (int(RDESC) + 3, CM_LEN[1]),
                             (int(RDESC) + 6, CM_LEN[2]), (int(RDESC) + 8, 0)):
            p.emit("dup").store(cell_)
            if step_:
                p.push(step_).emit("add")
        p.emit("drop")
        continue
    p.load(e_["clk"]).emit("shr 1")
    p.load(e_["walk"]).emit(f"jz {en_}")
    p.emit("drop").load(e_["ph"]).emit("shr 16").push(31).emit("and").push(e_["T"]["walk"]).emit("add")
    p.mark(en_)
    en_ = p.label("ypose")
    yard_pose(e_)
    p.mark(en_)
    if YARD and "far" in e_:                 # (P78: far off, the same pose of the far bank)
        F_ = e_["T"]["far"]
        p.load(int(YFAR) + e_["k"]).emit(f"jz {en_}_nr")
        if PERC_ON:
            # (V1, the player of the first cart: "there are some cruption with the poses, seemed to resolve over
            # time" -- a body listed far by distance and drawn whole by his silhouette was drawn in its whole mesh's
            # LAST near pose: only the far mesh's was written. Far, both are written now)
            p.emit("dup")
        p.push(F_["span"]).emit("mul").push(F_["bank"]).emit("add")
        p.emit("dup").store(e_["far"] + 1).push(F_["lv"]).emit("add").store(e_["far"] + 3)
        if not PERC_ON:
            p.emit(f"jmp {en_}_fr")
        p.mark(f"{en_}_nr")
    p.push(e_["T"]["span"]).emit("mul").push(e_["T"]["bank"]).emit("add")
    p.emit("dup").store(e_["desc"] + 1).push(e_["T"]["lv"]).emit("add").store(e_["desc"] + 3)
    if YARD and "far" in e_:
        p.mark(f"{en_}_fr")

p.load(PX).store(WTX).load(PZ).store(WTZ)     # (where the step would have put him)
keep_in_arena(PX, PZ, AR["ox"], AR["oz"])
# P25: THE WALL, REMEMBERED. In the air, a step the street refused is a
# wall touched: which axis (or both), and which way he was going on it --
# good for WJ_COYOTE frames.
wd_ = p.label("walltouch")
p.load(WALLT).emit(f"jz {wd_}_n")
p.addi(WALLT, -1)
p.mark(f"{wd_}_n")
p.load(F["py"]).emit(f"jz {wd_}")
p.load(PX).load(WTX).emit("eq").push(1).emit("xor")
p.load(PZ).load(WTZ).emit("eq").push(1).emit("xor").push(2).emit("mul", "or", "dup", f"jz {wd_}_d")
p.store(WALLA).set(WALLT, WJ_COYOTE)
for t_, o_, s_ in ((WTX, AR["ox"], WSX), (WTZ, AR["oz"], WSZ)):
    p.push(0).load(t_).load(o_).emit("sub", "lt")           # going up the axis
    p.load(t_).load(o_).emit("sub").push(0).emit("lt", "sub").store(s_)   # ...or down: +1, -1
p.emit(f"jmp {wd_}")
p.mark(f"{wd_}_d")
p.emit("drop")
p.mark(wd_)
# (P21 gave the base a softened slide along walls, on a knob; the player
# turned it all the way off on glass -- "a wall is a wall" -- and P22 took
# it out. The archive's slide, above, is the base's.)

# P23: IS HE ON THE SIDEWALK? Where he stands in his tile (u east, v
# north of its middle), a sidewalk lies wherever a wall stands beside
# him: past the curb line on an axis with no street on that side there,
# or on the pad of a jutting corner. His feet ease up the curb's height.
sw_ = p.label("swalk")
p.push(0).store(W["dmg"])                                   # the height wanted
city_node(p, PX, PZ)
p.load(CT["n"]).push(0).emit("lt", f"jz {sw_}_on", f"jmp {sw_}_e")
p.mark(f"{sw_}_on")
p.load(PZ).push32(int((OXA + HT) * ONE)).emit("add")
p.push32((1 << TSH) - 1).emit("and").push32(1 << (TSH - 1)).emit("sub").store(AR["u"])
p.push32(int((OYA + HT) * ONE)).load(PX).emit("sub")
p.push32((1 << TSH) - 1).emit("and").push32(1 << (TSH - 1)).emit("sub").store(AR["v"])
for cell, hi_side, lo_side, out in ((AR["u"], 1, 3, "x"), (AR["v"], 0, 2, "y")):
    nb = p.label("sws")                    # this axis's side there, and |coordinate|
    p.load(CT["w"]).emit(f"shr {2 * hi_side}").push(3).emit("and").store(KP[out])
    p.push(0).load(cell).emit("lt", f"jz {nb}_n", f"jmp {nb}")
    p.mark(f"{nb}_n")
    p.load(CT["w"]).emit(f"shr {2 * lo_side}").push(3).emit("and").store(KP[out])
    p.push(0).load(cell).emit("sub").store(cell)
    p.mark(nb)
LANE_Q, FAC_Q = int(CITY_LANE * ONE), int(FAC * ONE)
# both sides open (a plaza's inside): no block at that corner
p.load(KP["x"]).push(2).emit("eq").load(KP["y"]).push(2).emit("eq", "and").store(W["dg"])
for a_, b_, sa in ((AR["u"], AR["v"], KP["x"]), (AR["v"], AR["u"], KP["y"])):
    nb = p.label("swa")
    p.push(LANE_Q).load(a_).emit("lt", f"jz {nb}")          # past the curb line on a
    p.load(b_).push(FAC_Q).emit("lt", f"jz {nb}_c")         # beside the junction:
    p.load(sa).emit(f"jz {sw_}_up", f"jmp {nb}")            # a closed side is a wall
    p.mark(f"{nb}_c")                                       # beside an arm: its corner
    p.load(W["dg"]).emit(f"jz {sw_}_up")                    # block's wall
    p.mark(nb)
p.push(LANE_Q).load(AR["u"]).emit("lt").push(LANE_Q).load(AR["v"]).emit("lt", "and")
p.emit(f"jz {sw_}_e")                                       # a jutting corner's pad
p.load(W["dg"]).emit(f"jz {sw_}_up", f"jmp {sw_}_e")
p.mark(f"{sw_}_up")
p.push(int(CURB * ONE)).store(W["dmg"])
p.mark(f"{sw_}_e")
p.load(PGH).store(W["dmg"])
# P67 (the player: "the snapping still happens when in platforms especially high ones"): he is drawn at his
# height over what he stands on PLUS this -- and this came to what he stands on by a quarter a frame (it is
# the kerb's ease). In the air, his feet crossing a box's edge, what is under him changes at once and his
# height over it with it -- so he was drawn the box's height too low that frame, and too high leaving it:
# 0.5 down and 0.6 up on a box of 0.8, more on a higher. In the park it IS what he stands on; what is eased
# is a lift he is given (the ledge caught, a step), below, where he is drawn.
p.load(W["dmg"]).store(GYC)

# his trig, for his keys and his fist: the BODY's facing
sin_of(p, 256, cell=HEAD)
p.store(F["pc"])
sin_of(p, cell=HEAD)
p.store(F["ps"])
# P46: THE AIM. The spot's height on what he has chosen (an enemy's feet
# may be off the floor); the BEND of his waist to it -- with the gun up,
# the slope from his hand to the spot; with his fists, the spot's own
# bend -- eased a quarter of the way a frame; the gun's kick over it.
ab = p.label("aim")
p.push(int(SPOTY)).load(SPOT).emit("add", "loadi").store(TGTY)
p.push(-1).load(TSEL).emit("lt").load(TSEL).push(NE).emit("lt", "and", f"jz {ab}_ne")
p.push(int(EY)).load(TSEL).emit("add", "loadi").load(TGTY).emit("add").store(TGTY)
# P98: WHAT HE HAS CHOSEN LIES ON THE FLOOR, AND THE GUN GOES DOWN TO IT. The spots are a standing body's --
# a head 1.6 up -- and with it down the sight, the round and his waist all went to the air over it. The spot
# is the body, a hand's width off the floor: he hinges at the hips over it and fires down into it.
p.push(int(YREC)).load(TSEL).emit("add", "loadi").push(5).emit("add", "loadi").push(2).emit("eq", f"jz {ab}_ne")
p.push(int(EY)).load(TSEL).emit("add", "loadi").push(int(0.22 * ONE)).emit("add").store(TGTY)
p.mark(f"{ab}_ne")
p.set(WBTO, 0)
# P125: aiming in the air, his hips bend to the yellow mark (the slope from his hand to it; 60 degrees at most)
wa_ = p.label("airbend")
p.load(YAIR).emit(f"jz {wa_}")
p.load(LNDY).load(F["py"]).emit("sub").push(HAND_UP).emit("sub").store(DVR)
for c_, me_, o_ in ((LNDX, PX, LS0), (LNDZ, PZ, LS1)):
    p.load(c_).load(me_).emit("sub", "abs").store(o_)
p.load(LS0).load(LS1).emit("lt", f"jz {wa_}_o")
p.load(LS0).load(LS1).store(LS0).store(LS1)
p.mark(f"{wa_}_o")
p.load(LS1).push(int(0.41 * ONE)).emit("mulq").load(LS0).emit("add", "maxi 49152").store(DVD).emit(f"call {L_QDIV}")
p.push(0).load(DVQ).push(163).emit("mul", "shr 16", "sub", "mini 170", "maxi -170").store(WBTO).emit(f"jmp {ab}_t")
p.mark(wa_)
# ASCENSION R2 (the player: "The down when running should alight the player gun laser and camera, like a
# cinematic execution. then smoothly go back"): THE GUN DOWN ON A BODY THAT LIES, the gun up in the run -- his
# hips bend down to it (the slope from his hand to the floor where it lies), the bend's own ease bringing him in
# and, let go, back. The leant bodies (games/tnd/tools/tnd_runlean.py) take it at the hips; P93's rule turns only the rest.
ex_ = p.label("execbend")
p.load(YEX).load(DRAW).emit("and", f"jz {ex_}")                              # (the gun up: P93's leans
                                                                             #  standing, R2's running)
p.push(int(0.15 * ONE)).load(F["py"]).emit("sub").push(HAND_UP).emit("sub").store(DVR)
p.load(YDR).emit("maxi 49152").store(DVD).emit(f"call {L_QDIV}")
p.push(0).load(DVQ).push(163).emit("mul", "shr 16", "sub", "mini 128", "maxi 0").store(WBTO).emit(f"jmp {ab}_t")
p.mark(ex_)
p.load(LOCK).emit(f"jz {ab}_t")
p.load(DRAW).emit(f"jz {ab}_f")
p.load(TGTY).load(F["py"]).emit("sub").push(HAND_UP).emit("sub").store(DVR)
for c_, me_, o_ in ((TGTX, PX, LS0), (TGTZ, PZ, LS1)):                # how far: the longer side and 0.41 of the shorter
    p.load(c_).load(me_).emit("sub", "dup").push(0).emit("lt", f"jz {ab}_p{int(o_)}")
    p.push(0).emit("swap", "sub")
    p.mark(f"{ab}_p{int(o_)}")
    p.store(o_)
p.load(LS0).load(LS1).emit("lt", f"jz {ab}_o")
p.load(LS0).load(LS1).store(LS0).store(LS1)
p.mark(f"{ab}_o")
p.load(LS1).push(int(0.41 * ONE)).emit("mulq").load(LS0).emit("add").push(GUN_F).emit("sub")
p.emit("dup").push(int(0.75 * ONE)).emit("lt", f"jz {ab}_d")
p.emit("drop").push(int(0.75 * ONE))
p.mark(f"{ab}_d")
p.store(DVD).emit(f"call {L_QDIV}")
p.push(0).load(DVQ).push(163).emit("mul", "shr 16", "sub")            # (up is a bend BACK: negative)
p.emit("dup").push(170).emit("swap", "lt", f"jz {ab}_c1")
p.emit("drop").push(170)
p.mark(f"{ab}_c1")
p.emit("dup").push(-170).emit("lt", f"jz {ab}_c2")
p.emit("drop").push(-170)
p.mark(f"{ab}_c2")
p.store(WBTO).emit(f"jmp {ab}_t")
p.mark(f"{ab}_f")
p.push(int(AIM_FIST_T)).load(SPOT).emit("add", "loadi").store(WBTO)
p.mark(f"{ab}_t")
p.load(WBTO).load(WBEND).emit("sub", "dup").push(0).emit("swap", "lt", f"jz {ab}_e")
p.push(3).emit("add")
p.mark(f"{ab}_e")
p.emit("shr 2").load(WBEND).emit("add").store(WBEND)
p.load(GUNK).emit(f"jz {ab}_k")
p.addi(GUNK, -1)
p.mark(f"{ab}_k")
p.load(WBEND).load(GUNK).push(6).emit("mul", "sub").store(WBD)
# P91: one body does not break at the waist for a round's kick: there the kick is the GUN'S, in his hands
kk = p.label("kick")
p.set(YGK, 0)
p.load(YGB).emit(f"jz {kk}")
p.load(GUNK).push(6).emit("mul").store(YGK)
p.load(WBEND).store(WBD)
p.mark(kk)
ar = p.label("aimleft")                                  # P93: baked leant, only what is left is turned at the waist
p.load(YAJ).emit(f"jz {ar}")
p.load(WBD).load(YAI).emit("sub").store(WBD)
p.mark(ar)
# P85, P86: THE TWO WAISTS -- the legs' and the chest's own: how far up, how far ahead, how turned
jn = p.label("join")
p.set(YJU, 0).set(YJF, 0).set(YJP, 0)
p.load(YGB).load(YAJ).emit("or", f"jz {jn}_2", f"jmp {jn}")   # (P91, P93: one body: nothing to join)
p.mark(f"{jn}_2")
p.load(POSE).load(UPOSE).emit("eq", f"jz {jn}_d", f"jmp {jn}")
p.mark(f"{jn}_d")
# ASCENSION J1: THE TABLE HAS A ROW FOR THE POSES IT WAS BAKED FROM AND NO MORE, and a pose past its end
# read what lay after it in memory -- a join made of a mesh's words, a few frames at a time, and another
# as soon as anything in memory moved (found by the two-carts instrument on his 15-minute tape, frame
# 19,722: the hand's place parted for 44 frames). Past the table there is nothing to join.
p.push(JOIN_N - 1).load(POSE).emit("lt").push(JOIN_N - 1).load(UPOSE).emit("lt", "or", f"jz {jn}_in", f"jmp {jn}")
p.mark(f"{jn}_in")
p.load(POSE).push(int(JOIN_T)).emit("add", "loadi").store(YJ0)
p.load(UPOSE).push(int(JOIN_T)).emit("add", "loadi").store(YJ1)
for sh_, out_ in ((0, YJU), (8, YJF), (16, None)):       # ( legs' - chest's ), a signed byte each
    for c_ in (YJ0, YJ1):
        p.load(c_)
        if sh_:
            p.emit(f"shr {sh_}")
        p.push(255).emit("and").push(128).emit("xor").push(128).emit("sub")
    p.emit("sub")
    if out_ is None:
        # (a third of it: the gun's own pose leans back a twentieth of a turn and a stride leans forward a
        # twelfth -- the whole difference would put the gun on the floor)
        p.push(JOIN_LEAN).emit("mul", "shr 8").store(YJP)
        p.load(WBD).load(YJP).emit("add").store(WBD)
    else:
        p.push(ONE // JOIN_Q).emit("mul").store(out_)
if JOIN_SINK:                                            # (P90: sunk a little into the legs' own waist)
    p.load(YJU).push(JOIN_SINK).emit("sub").store(YJU)
if JOIN_FWD:
    p.load(YJF).push(JOIN_FWD).emit("add").store(YJF)
p.mark(jn)
# ASCENSION F1 (the player: "on the boxer jumping shooting there is still some model glitches when fliping and
# shooting"): IN A FLIP HIS UPPER HALF IS NOT TURNED AT THE WAIST. The aim's bend (and a round's kick) turned it
# about a standing man's waist, a unit over his feet -- in a tucked flip his waist is nowhere near there, and
# his chest flew off his legs (his tape 20261202-191428: the flips' poses 481-506 with a round out). Aloft in a
# flip: no bend, and the bend's own ease begins again from nothing after it (no snap at the landing).
fb_ = p.label("flipbend")
p.load(F["py"]).emit(f"jz {fb_}")
p.load(F["evf"]).emit(f"jz {fb_}")
p.set(WBD, 0).set(WBEND, 0)
p.mark(fb_)
sin_of(p, cell=WBD)
p.store(int(AT4))                                                     # its sine...
sin_of(p, 256, cell=WBD)
p.store(int(AT4) + 1)                                                 # ...and cosine
# the upper half turns about his waist, not his feet: it is moved back by what the turn would carry the waist forward
p.load(int(AT4)).push(WAIST).emit("mulq").store(LS0)
p.load(F["ps"]).load(LS0).emit("mulq").store(int(UXS))
p.push(WAIST).load(int(AT4) + 1).push(WAIST).emit("mulq", "sub").store(int(UXS) + 1)
p.push(0).load(F["pc"]).load(LS0).emit("mulq", "sub").store(int(UXS) + 2)
# P85: ...and to the waist of the legs it is over (above)
p.load(int(UXS) + 1).load(YJU).emit("add").store(int(UXS) + 1)
p.load(int(UXS)).load(F["ps"]).load(YJF).emit("mulq", "sub").store(int(UXS))
p.load(int(UXS) + 2).load(F["pc"]).load(YJF).emit("mulq", "add").store(int(UXS) + 2)
# HIS HAND, when his upper half is in the gun's clips and his arm is out: bent with him, in the world
p.set(HNDON, 0)
p.load(UPOSE).push(base["gun"]).emit("sub").store(LS0)
ah_ = p.label("aimedhand")                               # (P93: baked leant, the gun's frame is POSE's)
p.load(YAJ).emit(f"jz {ah_}")
p.load(POSE).push(base["gun"]).emit("sub").store(LS0)
p.mark(ah_)
# (P91: or the one body's, by its draw -- its four entries stand after the gun's own, and ONLY the one body
# reads them: the stride's first poses are numbered just past the gun's clips)
p.load(YGB).emit(f"jz {ab}_ob")
p.load(YAJ).emit(f"jz {ab}_nl")
p.push(HAND_GUNS + GB_N - 1).store(LS0).emit(f"jmp {ab}_ok")
p.mark(f"{ab}_nl")
p.load(YGS).push(HAND_GUNS).emit("add").store(LS0).emit(f"jmp {ab}_ok")
p.mark(f"{ab}_ob")
p.load(SSTR).emit(f"jz {ab}_ns")
p.load(SGS).push(SG_HAND0).emit("add").store(LS0).emit(f"jmp {ab}_ok")
p.mark(f"{ab}_ns")
p.push(-1).load(LS0).emit("lt").load(LS0).push(HAND_GUNS).emit("lt", "and", f"jz {ab}_h")
p.mark(f"{ab}_ok")
p.load(LS0).push(3).emit("mul").push(int(HAND_T)).emit("add").store(LS0)
p.push(HAND_OUT).load(LS0).push(2).emit("add", "loadi", "lt", f"jz {ab}_h")
p.set(HNDON, 1)
p.load(LS0).push(1).emit("add", "loadi").push(WAIST).emit("sub").store(LS1)       # how far above his waist
p.load(LS0).push(2).emit("add", "loadi").store(LS2)                               # how far ahead
# P93: baked leant, his hand has gone with his body about his PELVIS by that lean; what is left of the bend
# then turns it about his waist, as before
hp_ = p.label("handlean")
p.load(YAJ).emit(f"jz {hp_}")
p.push(int(YAT) + 6).load(YAJ).emit("shl 1", "add", "dup", "loadi").store(YAS).push(1).emit("add", "loadi").store(YAC)
p.load(LS1).push(WAIST - PV_UP).emit("add").store(YJ0)                         # (above the pelvis)
p.load(LS2).push(-PV_AH).emit("add").store(YJ1)                                # (ahead of it)
p.load(YJ1).load(YAC).emit("mulq").load(YJ0).load(YAS).emit("mulq", "add").push(PV_AH).emit("add").store(LS2)
p.load(YJ0).load(YAC).emit("mulq").load(YJ1).load(YAS).emit("mulq", "sub").push(PV_UP - WAIST).emit("add").store(LS1)
p.mark(hp_)
p.load(LS2).load(int(AT4) + 1).emit("mulq").load(LS1).load(int(AT4)).emit("mulq", "add").store(int(AT4) + 2)
p.load(LS1).load(int(AT4) + 1).emit("mulq").load(LS2).load(int(AT4)).emit("mulq", "sub").push(WAIST).emit("add")
# P86: ...and LEANT with him. His whole body leans into his pace, about his feet (P15) -- eight degrees at the
# run's -- and his hand was reckoned upright: the gun rode a fifteenth of a unit over his fists and as far
# behind them. (A small angle: turned by its own measure.)
p.store(YJ0)
p.load(F["spd"]).push(LEAN_PITCH).emit("mul", "shr 16").push(int(round(2 * np.pi / 1024 * ONE))).emit("mul").store(YJ1)
p.load(int(AT4) + 2).load(YJ0).load(YJ1).emit("mulq", "add")
p.load(YJ0).load(int(AT4) + 2).load(YJ1).emit("mulq", "sub")
p.emit("swap").store(int(AT4) + 2)
p.load(F["py"]).emit("add").load(GYC).emit("add").store(int(HNDW) + 1)
p.load(int(HNDW) + 1).load(YJU).emit("add").store(int(HNDW) + 1)
p.load(int(AT4) + 2).load(YJF).emit("add").store(int(AT4) + 2)
p.load(LS0).emit("loadi").store(LS1)                                              # how far to his right
p.load(LS1).load(F["pc"]).emit("mulq").load(int(AT4) + 2).load(F["ps"]).emit("mulq", "sub").load(PX).emit("add").store(int(HNDW))
p.load(LS1).load(F["ps"]).emit("mulq").load(int(AT4) + 2).load(F["pc"]).emit("mulq", "add").load(PZ).emit("add").store(int(HNDW) + 2)
p.mark(f"{ab}_h")
# HIS FIST, if a swing is in its active frames and has not yet landed
p.set(F["act"], 0)
nf_ = p.label("nofist")
# P68: THE DIVE IS A BLOW (the player, of the jab it replaces: "it should hit"). Through its frames his shoulder
# is a fist as a swing's is -- a reach ahead of him, low -- and what follows is the swing's own: the key rung, a
# body struck (the hook's worth off it, held, sent, the hitstop and the shake), the spark where it landed -- and
# the body is DOWN (below). Once a dive.
rj = p.label("pkdive")
p.load(PARK_SPQ).emit(f"jz {rj}_bx", f"jmp {rj}_bk")
p.mark(f"{rj}_bx")
p.set(YBX, 0)
p.mark(f"{rj}_bk")
p.load(YLSL).emit(f"jz {rj}_ls")
p.addi(YLSL, -1)
p.mark(f"{rj}_ls")
p.load(F["sty"]).push(1).emit("eq", f"jz {rj}")
p.load(ANIM).push(2).emit("eq", f"jz {rj}_a", f"jmp {rj}")
p.mark(f"{rj}_a")
p.load(PARK_SPQ).emit(f"jz {rj}")
p.set(F["mv"], MOVE["lead_hook"])
row(PMT, F["mv"], "start")
p.push(PARK_DIVE_N - 1).load(PARK_SPQ).emit("sub", "add").store(AF)     # (the swing's own frame: its first is the spark's)
# P83 (the player: "make the slide hurt all the contacts. I think that would be a cool added layer throughout, the
# attacks have an area of effect"): A BLOW STRIKES EVERY BODY IT MEETS, each once -- the slide and the dive through
# all their frames, a fist through its swing. (It was the first body, and the blow was spent.)
p.load(PX).push(PARK_DIVE_REACH).load(F["ps"]).emit("mulq", "sub").store(F["fx"])
p.load(PZ).push(PARK_DIVE_REACH).load(F["pc"]).emit("mulq", "add").store(F["fz"])
p.set(F["fy"], PARK_DIVE_HIGH)                                        # (P69: a standing body's middle, whatever his own height)
bx_ = p.label("burstat")                                          # (P84: a burst is round HIM)
p.load(YBX).emit(f"jz {bx_}")
p.load(PX).store(F["fx"]).load(PZ).store(F["fz"])
p.mark(bx_)
# P75 (the player: "slide wilhile running should do damage"): THE SLIDE IS A BLOW TOO, through its frames --
# his feet, low: it takes a body's LEGS (the hook's worth, held twice as long), and what it takes is down
sl_ = p.label("slidelow")
p.load(ANIM).push(7).emit("eq", f"jz {sl_}")
p.set(F["fy"], int(0.3 * ONE))
p.mark(sl_)
p.emit(f"jmp {nf_}_land")
p.mark(rj)
fk_ = p.label("flipkick")
p.set(YFKA, 0)
p.load(YFK).emit(f"jz {fk_}")
p.addi(YFK, -1).set(YFKA, 1)
p.set(YBX, FLIPKICK_REACH)
if KIN_SWEEP:
    p.load(F["mv"]).push(MOVE["special"]).emit("eq", f"jz {fk_}_sw")
    p.set(YBX, SWEEP_REACH)
    p.load(KSP).emit(f"jz {fk_}_sp", f"jmp {fk_}_sw")
    p.mark(f"{fk_}_sp")
    p.set(KSP, 1)                             # (his legs go out, and stay out till he is down)
    p.mark(f"{fk_}_sw")
row(PMT, F["mv"], "start")
p.push(FLIPKICK_N - 1).load(YFK).emit("sub", "add").store(AF)
p.load(PX).store(F["fx"]).load(PZ).store(F["fz"])
p.load(F["py"]).push(int(0.9 * ONE)).emit("add").store(F["fy"])
p.emit(f"jmp {nf_}_land")
p.mark(fk_)
p.load(ANIM).push(2).emit("eq", f"jz {nf_}")
p.load(AF)
row(PMT, F["mv"], "start")
p.emit("lt", f"jz {nf_}_s", f"jmp {nf_}")        # before the active frames
p.mark(f"{nf_}_s")
p.load(AF)
row(PMT, F["mv"], "endact")
p.emit("lt", f"jz {nf_}")                        # after them
row(PMT, F["mv"], "fist")
p.load(AF)
row(PMT, F["mv"], "start")
p.emit("sub").push(3).emit("mul", "add").store(W["k"])
for a, b in (("bx", PX), ("bz", PZ), ("c", F["pc"]), ("s", F["ps"])):
    p.load(b).store(W[a])
p.load(F["py"]).store(W["oy"])                  # aloft: his fist is up there
p.emit(f"call {L_WPT}")
for a, b in (("x", "fx"), ("y", "fy"), ("z", "fz")):
    p.load(W[a]).store(F[b])
fb = p.label("fistbend")                      # (P46: the clip's fist, turned about his waist with his upper half)
p.load(WBD).emit(f"jz {fb}")
p.load(W["k"]).push(1).emit("add", "loadi").push(WAIST).emit("sub").store(LS1)
p.load(W["k"]).push(2).emit("add", "loadi").store(LS2)
p.load(LS2).load(int(AT4) + 1).emit("mulq").load(LS1).load(int(AT4)).emit("mulq", "add").load(LS2).emit("sub").store(LS0)
p.load(LS1).load(int(AT4) + 1).emit("mulq").load(LS2).load(int(AT4)).emit("mulq", "sub").load(LS1).emit("sub")
p.load(F["fy"]).emit("add").store(F["fy"])
p.load(F["fx"]).load(F["ps"]).load(LS0).emit("mulq", "sub").store(F["fx"])
p.load(F["fz"]).load(F["pc"]).load(LS0).emit("mulq", "add").store(F["fz"])
p.mark(fb)
hl_ = p.label("heel")
p.load(YGND).emit(f"jz {hl_}")
p.load(PX).push(STOMP_AT).load(F["ps"]).emit("mulq", "sub").store(F["fx"])
p.load(PZ).push(STOMP_AT).load(F["pc"]).emit("mulq", "add").store(F["fz"])
p.load(F["py"]).push(int(0.2 * ONE)).emit("add").store(F["fy"])
p.mark(hl_)
p.mark(f"{nf_}_land")
p.set(F["act"], 1)
# P37: A FIST LANDS ON AN ENEMY: its fist within three quarters of a unit
# of one that is up, each way -- once a blow. The blow's own hitstop and
# shake; what the move is worth off it (a jab 1, a hook or an uppercut 2,
# the haymaker 4); it is held, flashes, and is driven a third of a unit
# the way the blow went (a wall a wall).
fe_ = p.label("fistenemy")
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {fe_}_f", f"jmp {fe_}")
p.mark(f"{fe_}_f")
# P124 (the player: "the slide ... should be able to hurt already grounded enemies"; "like slide any that get
# hit"): THE SLIDE MEETS WHAT LIES ON THE FLOOR TOO -- any body down in its way, chosen or not, is struck where
# it lies as his heel strikes it (YSDN 2 while sliding: the state a body down has; else -1, no body's)
p.load(ANIM).push(7).emit("eq").load(PARK_SPQ).push(0).emit("eq", "push 1", "xor", "and")
p.push(3).emit("mul").push(1).emit("sub").store(YSDN)
if BODY_ROWS:
    assert all(int(e_["st"]) == int(e_["pos"]) + REC_OFF["st"] and int(e_["t"]) == int(e_["pos"]) + REC_OFF["t"]
               and int(e_["stun"]) == int(e_["pos"]) + REC_OFF["stun"] and e_["k"] == i_ for i_, e_ in enumerate(ENEMY))
    assert YARD and STYLE and LAB and not REACTOR
    # (R1: his fist meeting a body -- seven copies of 203 words, now one loop)
    fn_ = p.label("fer")
    p.set(ER_K, 0)
    p.mark(f"{fn_}_l")
    p.push(int(YREC)).load(ER_K).emit("add", "loadi").store(ER_R)
    p.load(YCON).push(int(BIT_T)).load(ER_K).emit("add", "loadi", "and", f"jz {fn_}_c", f"jmp {fn_}")
    p.mark(f"{fn_}_c")
    r_ld(p, "st").push(1).load(YGND).emit("add", "eq")
    r_ld(p, "st").load(YSDN).emit("eq", "or", f"jz {fn_}")
    for o_, f_ in ((0, "fx"), (1, "fz")):
        r_ld(p, "pos", o_).load(F[f_]).emit("sub", "dup").push(0).emit("lt", f"jz {fn_}_a{f_}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{fn_}_a{f_}")
        p.push(int(0.75 * ONE)).load(YBX).emit("add", "lt", f"jz {fn_}")
    p.set(F["con"], 1)
    p.load(YCON).push(int(BIT_T)).load(ER_K).emit("add", "loadi", "or").store(YCON)
    r_ld(p, "st").push(2).emit("eq", f"jz {fn_}_ng")
    p.load(ER_K).store(YK).load(ER_R).store(YAB).push(STOMP_WORTH).emit(f"call {L_FLOOR}", f"jmp {fn_}")
    p.mark(f"{fn_}_ng")
    p.push(int(FDMG)).load(F["mv"]).emit("add", "loadi").store(W["dmg"])
    row(PMT, F["mv"], "stop")
    knob(p, "hstop").emit("mul", "shr 16")
    p.emit("dup").push(12).emit("add").store(W["stop"])
    p.load(YCON).push(int(BIT_T)).load(ER_K).emit("add", "loadi", "xor", f"jz {fn_}_s1")
    p.emit("drop", f"jmp {fn_}_s2")
    p.mark(f"{fn_}_s1")
    p.emit("dup").store(F["stop"]).store(F["shake"])
    p.load(YFKA).emit(f"jz {fn_}_s2")
    p.load(F["stop"]).emit("mini 3").store(F["stop"])
    p.mark(f"{fn_}_s2")
    p.load(W["stop"])
    knob(p, "stun").emit("mul", "shr 16").store(W["stop"])
    p.load(PASSK).push(1).emit("eq", f"jz {fn_}_ns")
    p.load(W["stop"]).push(4).emit("mul").store(W["stop"])
    p.mark(f"{fn_}_ns")
    p.set(HITZ, 1)
    p.load(F["fy"])
    a_at(p, EY).emit("loadi", "sub").store(LS2)
    p.load(LS2).push(ZONE_HEAD).emit("lt", f"jz {fn_}_zh")
    p.load(LS2).push(ZONE_LEGS).emit("lt", f"jz {fn_}_zz")
    p.set(HITZ, 2).load(W["stop"]).push(2).emit("mul").store(W["stop"])
    p.push(0)
    a_at(p, EVY).emit("storei", f"jmp {fn_}_zz")
    p.mark(f"{fn_}_zh")
    p.set(HITZ, 0).load(W["dmg"]).emit("dup", "shr 1", "add").store(W["dmg"])
    p.load(W["stop"]).push(3).emit("mul", "shr 1").store(W["stop"])
    p.mark(f"{fn_}_zz")
    for k2_, c2_ in enumerate(("fx", "fy", "fz")):
        p.load(F[c2_]).store(int(SPK) + k2_)
    p.set(int(SPK) + 3, SPARK_FOR)
    p.push(int(ZMESH_T)).load(HITZ).emit("add", "loadi").store(SPKM)
    p.load(ER_K).store(YK).load(ER_R).store(YAB).emit(f"call {L_YHV}", f"call {L_YFK}")      # (fall_kind)
    enemy_hurt_row(p)
    p.emit(f"call {L_YRKF}")
    r_ld(p, "stun")
    a_at(p, YR0).emit("storei")
    p.push(1)
    a_at(p, YZP).emit("storei")
    p.push(0)
    r_ld(p, "hp").emit("lt", f"jz {fn_}_kd", f"jmp {fn_}_nk")
    p.mark(f"{fn_}_kd")
    p.addi(F["stop"], 6).set(F["shake"], 12)
    p.mark(f"{fn_}_nk")
    p.emit(f"call {L_YWF}")
    p.load(PARK_SPQ).emit(f"jz {fn_}_tk")
    r_set(p, "st", 2)
    r_set(p, "t", 0)
    p.mark(f"{fn_}_tk")
    p.load(ER_K).store(HK).load(F["mv"]).store(HM)
    p.load(PASSK).emit(f"jz {fn_}_np")
    p.load(PASSK).push(HM_STUN - 1).emit("add").store(HM)
    p.load(PASSK).push(2).emit("eq", f"jz {fn_}_np")
    r_set(p, "st", 2)
    r_set(p, "t", 0)
    p.set(F["vx"], 0).set(F["vz"], 0)
    p.mark(f"{fn_}_np")
    sin_of(p, cell=HEAD)
    p.push(0).emit("swap", "sub").store(HDX)
    sin_of(p, 256, cell=HEAD)
    p.store(HDZ).emit(f"call {L_HITR}")
    p.mark(fn_)
    p.addi(ER_K, 1).load(ER_K).push(len(ENEMY)).emit("lt", f"jz {fn_}_e", f"jmp {fn_}_l")
    p.mark(f"{fn_}_e")
for e_ in ([] if BODY_ROWS else ENEMY):
    fn_ = p.label("fe")
    ex_, ez_ = int(e_["pos"]), int(e_["pos"]) + 1
    p.load(YCON).push(1 << e_["k"]).emit("and", f"jz {fn_}_c", f"jmp {fn_}")
    p.mark(f"{fn_}_c")
    p.load(e_["st"]).push(1).load(YGND).emit("add", "eq")
    p.load(e_["st"]).load(YSDN).emit("eq", "or")
    p.emit(f"jz {fn_}")
    for c_, f_ in ((ex_, "fx"), (ez_, "fz")):
        p.load(c_).load(F[f_]).emit("sub", "dup").push(0).emit("lt", f"jz {fn_}_a{f_}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{fn_}_a{f_}")
        p.push(int(0.75 * ONE)).load(YBX).emit("add", "lt", f"jz {fn_}")
    p.set(F["con"], 1)
    p.load(YCON).push(1 << e_["k"]).emit("or").store(YCON)
    p.load(e_["st"]).push(2).emit("eq", f"jz {fn_}_ng")
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB).push(STOMP_WORTH).emit(f"call {L_FLOOR}", f"jmp {fn_}")
    p.mark(f"{fn_}_ng")
    p.push(int(FDMG)).load(F["mv"]).emit("add", "loadi").store(W["dmg"])
    row(PMT, F["mv"], "stop")
    knob(p, "hstop").emit("mul", "shr 16")
    # (P84: the world stops for a blow's FIRST body; the others it meets are struck without stopping it again
    # -- three under a handspring held him in the air for most of a second)
    p.emit("dup").push(12).emit("add").store(W["stop"])
    p.load(YCON).push(1 << e_["k"]).emit("xor", f"jz {fn_}_s1")
    p.emit("drop", f"jmp {fn_}_s2")
    p.mark(f"{fn_}_s1")
    p.emit("dup").store(F["stop"]).store(F["shake"])
    p.load(YFKA).emit(f"jz {fn_}_s2")                        # (P96: a flip's kick stops the world three frames at
    p.load(F["stop"]).emit("mini 3").store(F["stop"])        # most: its hitstop was hanging him in the air)
    p.mark(f"{fn_}_s2")
    # P42: held by the move's own frames, by the knob; and SENT the
    # way his body faced, by the move, the knobs and its weight
    p.load(W["stop"])
    knob(p, "stun").emit("mul", "shr 16").store(W["stop"])
    p.load(PASSK).push(1).emit("eq", f"jz {fn_}_ns")       # (P44: the stun holds it four times as long)
    p.load(W["stop"]).push(4).emit("mul").store(W["stop"])
    p.mark(f"{fn_}_ns")
    # P46: WHERE HIS FIST MEETS IT, above its own feet. The HEAD: half
    # as much again off it (a jab's one is one; a hook's two, three;
    # the haymaker's four, six), held half as long again, snapped
    # back. The BODY: as the move was made. The LEGS (a body in the
    # air, mostly): held twice as long, and its rise is over.
    p.set(HITZ, 1)
    p.load(F["fy"]).load(int(EY) + e_["k"]).emit("sub").store(LS2)
    p.load(LS2).push(ZONE_HEAD).emit("lt", f"jz {fn_}_zh")
    p.load(LS2).push(ZONE_LEGS).emit("lt", f"jz {fn_}_zz")
    p.set(HITZ, 2).load(W["stop"]).push(2).emit("mul").store(W["stop"])
    p.set(int(EVY) + e_["k"], 0).emit(f"jmp {fn_}_zz")
    p.mark(f"{fn_}_zh")
    p.set(HITZ, 0).load(W["dmg"]).emit("dup", "shr 1", "add").store(W["dmg"])
    p.load(W["stop"]).push(3).emit("mul", "shr 1").store(W["stop"])
    p.mark(f"{fn_}_zz")
    for k2_, c2_ in enumerate(("fx", "fy", "fz")):         # (the burst is where it landed, and says which)
        p.load(F[c2_]).store(int(SPK) + k2_)
    p.set(int(SPK) + 3, SPARK_FOR)
    p.push(int(ZMESH_T)).load(HITZ).emit("add", "loadi").store(SPKM)
    fall_kind(e_, lambda: p.emit(f"call {L_YHV}"))
    enemy_hurt(p, e_)
    # P73: STRUCK, IT SHOWS IT -- high (his fist met its head) or low, in its own bank's clip, for as long
    # as it is held; and the blow that takes the last of it stops the world six frames more
    p.emit(f"call {L_YRKF}")
    p.load(e_["stun"]).store(int(YR0) + e_["k"]).set(int(YZP) + e_["k"], 1)
    p.push(0).load(e_["hp"]).emit("lt", f"jz {fn_}_kd", f"jmp {fn_}_nk")
    p.mark(f"{fn_}_kd")
    p.addi(F["stop"], 6).set(F["shake"], 12)
    p.mark(f"{fn_}_nk")
    p.emit(f"call {L_YWF}")                       # P94: ...and it pays the meter, by its WAY
    p.load(PARK_SPQ).emit(f"jz {fn_}_tk")
    p.set(e_["st"], 2).set(e_["t"], 0)
    p.mark(f"{fn_}_tk")
    p.set(HK, e_["k"]).load(F["mv"]).store(HM)
    p.load(PASSK).emit(f"jz {fn_}_np")
    p.load(PASSK).push(HM_STUN - 1).emit("add").store(HM)  # (...and its own small send)
    p.load(PASSK).push(2).emit("eq", f"jz {fn_}_np")
    p.set(e_["st"], 2).set(e_["t"], 0).set(F["vx"], 0).set(F["vz"], 0)     # the tackle: it is DOWN, and he stops
    p.mark(f"{fn_}_np")
    sin_of(p, cell=HEAD)
    p.push(0).emit("swap", "sub").store(HDX)
    sin_of(p, 256, cell=HEAD)
    p.store(HDZ).emit(f"call {L_HITR}")
    p.mark(fn_)
p.mark(fe_)
# P29: WHERE IT LANDED. Shadow boxing hits the air; the spark is at his
# fist the first frame the blow is out -- exactly where it would have
# landed.
sk2 = p.label("airspark")
p.load(AF)
p.load(F["con"]).emit("add")              # first frame had its burst, its shake and the critical stance's gore
                                              # put back to a fist's spark here, every stomp. con is 0 from the
                                              # blow's start until it lands, so AF + con is the start only unlanded)
row(PMT, F["mv"], "start")
p.emit("eq", f"jz {sk2}")
for k_, c_ in enumerate(("fx", "fy", "fz")):
    p.load(F[c_]).store(int(SPK) + k_)
p.set(int(SPK) + 3, SPARK_FOR).set(SPKM, SPARK_M)
# (P34: a shot's kick is its own. This line gave the plain shot a shake
# of -1, which the lens then counted DOWN from: after every plain shot
# the lens trembled a twentieth of a unit a frame until his next blow.)
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {sk2}_f", f"jmp {sk2}")
p.mark(f"{sk2}_f")
row(PMT, F["mv"], "stop")                     # (P30: and a terminator's weight shakes
p.push(5).emit("sub", "shr 2").store(F["shake"])   # the lens: 2, 2, the haymaker 5)
p.mark(sk2)
p.mark(nf_)
p.load(F["act"]).store(IACT)                    # P20b: the swarm reads it after

# ---- the camera: the archive's spring follow, in integers -------------------
# CY eases an eighth of the shortest arc toward his yaw each frame. An
# arithmetic >> 3 rounds toward minus infinity, so a small NEGATIVE gap
# would keep closing while a small positive one stalled at 0 -- the camera
# parked up to 2.8 degrees off on one side only. Inside 8 units it snaps.
snap_l = p.label("snap")
CAM_TURN = 36                   # units of 1024 a frame: 12.7 degrees
THREAT_KEEP = 90                # P18: a threat is kept within 32 degrees of the line
DREST = 54                      # a demon's wait, squared up, before it swings (P16)
# P20b: RELENTLESS, DEEPER IN (the player chose "the three attack together,
# wait less, replace each other at once"). The first district keeps the
# fight every mechanic was tuned on; from the second all three may attack
# at once, and each district starts the wait REL_STEP frames in (to
# REL_MAX: the 30-frame tell is never cut)
REL_STEP, REL_MAX = 5, 20
TOKENS = 2                      # demons that may be told or swinging at once (P20b:
                                # all three past the first district, still on screen)
# (HORDE0, HSTEP, CLEAR_FOR: with P18's first constants, the retry reads them)
ONSCREEN_TAN2 = int(0.30 * ONE)  # on screen: within ~29 degrees of the lens's line
T = cart.var("cam_d")
# P12: the follow's yaw is his -- or, boxing, the latched cross; or, locked,
# the bearing to the target (tear.py _action_cam's base_yaw)
by_ = p.label("byaw")
p.load(YAW).store(W["oy"])
p.load(F["sty"]).push(2).emit("eq", f"jz {by_}_t")
p.load(F["latch"]).store(W["oy"])
p.mark(f"{by_}_t")
p.load(F["tgt"]).emit(f"jz {by_}")
p.load(F["tgt"]).push(1).emit("sub").store(F["brg"]).emit(f"call {L_BRG}")
p.load(F["brg"]).emit("dup").store(W["oy"]).store(F["cgr"])   # (f_cgr: its last bearing)
p.mark(by_)
lb_ = p.label("locklens")                    # in the run he crosses the shot, the item
p.load(LOCK).emit(f"jz {lb_}")               # beyond him
p.load(LBRG).store(W["oy"])
p.mark(lb_)
# P34: THE AIM. B held past the hold knob -- time slowed for the shot --
# the lens comes round behind his BODY and looks down the sight: a shot
# aimed to the side or behind is a shot he can see land. (A tap leaves
# the lens where it is.) Let go, it comes back to his steering.
# ...once the shot has landed (AIM_LINGER frames).
al_ = p.label("aimlens")
knob(p, "hold").load(GT["shoot"]).emit("lt", f"jz {al_}_n")
p.set(AIMT, AIM_LINGER + 1)
p.mark(f"{al_}_n")
p.load(AIMT).emit(f"jz {al_}")
p.addi(AIMT, -1)
p.load(HEAD).store(W["oy"])
p.mark(al_)
# P51 (the player: "the camera when jumping should be like the inner
# tangent of the curve, so the point of view is going into where
# you'll land to help with precision"): IN THE RUN'S AIR the lens's line
# comes round to the way from him to where he will come down -- steering
# in the air, it follows him into the turn -- and, below, it stands on
# the INSIDE of that turn and pitches down to the spot.
ay_ = p.label("airyaw")
p.set(LS2, 0)
p.load(LNDON).emit(f"jz {ay_}")
p.load(LOCK).emit(f"jz {ay_}_u", f"jmp {ay_}")
p.mark(f"{ay_}_u")
p.load(F["sty"]).push(1).emit("eq", f"jz {ay_}")
p.load(LNDX).load(PX).emit("sub").store(W["qx"]).load(LNDZ).load(PZ).emit("sub").store(W["qz"])
p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").push(int(0.25 * ONE)).emit("lt", f"jz {ay_}_f", f"jmp {ay_}")
p.mark(f"{ay_}_f")                                       # (nearer than half a unit: no line to speak of)
p.load(F["brg"]).store(LS1).emit(f"call {L_YAW}")
p.load(F["brg"]).emit("dup").store(W["oy"])
p.load(YAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub").store(LS2)   # (+: to his left)
p.load(LS1).store(F["brg"])
p.mark(ay_)
# P18: THE THREAT IS IN THE FRAME. On glass: "getting hit from behind is
# annoying -- if I'm about to be attacked the camera pans just enough to
# have the enemy in view." The most urgent demon -- swinging, or in the
# last 30 frames of its wait (the amber tell) -- is kept within THREAT_KEEP
# of the camera's line: the line turns toward it just that far, and no
# farther (CAM_TURN still caps the turn). The target, framed already, is
# left to targeting.
th_ = p.label("threat")
p.push(DREST - 30).store(W["dc"]).push(-1).store(W["k"])
for d in range(0 if PALACE else 3):   # (ASCENSION A4: in the palace the archive's three are gone, st 4, every frame -- the body is nothing)
    nx = p.label("th_n")
    p.load(dslot(d, "st")).push(2).emit("lt", f"jz {nx}")          # free or swinging
    p.load(dslot(d, "ai")).load(dslot(d, "st")).push(DREST).emit("mul", "add", "dup")
    p.load(W["dc"]).emit("swap", "lt", f"jz {nx}_f")               # more urgent
    p.store(W["dc"]).set(W["k"], d).emit(f"jmp {nx}")
    p.mark(f"{nx}_f")
    p.emit("drop")
    p.mark(nx)
p.load(W["k"]).push(0).emit("lt", f"jz {th_}_y", f"jmp {th_}")
p.mark(f"{th_}_y")
p.load(W["k"]).push(1).emit("add").load(F["tgt"]).emit("eq", f"jz {th_}_b", f"jmp {th_}")
p.mark(f"{th_}_b")
p.load(W["k"]).store(F["brg"]).emit(f"call {L_BRG}")
p.load(F["brg"]).load(W["oy"]).emit("sub").push(512).emit("add")
p.push(1023).emit("and").push(512).emit("sub")                     # its gap from the line
p.emit("dup").push(THREAT_KEEP).emit("swap", "lt", f"jz {th_}_l")  # KEEP < gap: turn left
p.emit("drop").load(F["brg"]).push(THREAT_KEEP).emit("sub", f"jmp {th_}_s")
p.mark(f"{th_}_l")
p.push(-THREAT_KEEP).emit("lt", f"jz {th_}")                       # gap < -KEEP: right
p.load(F["brg"]).push(THREAT_KEEP).emit("add")
p.mark(f"{th_}_s")
p.push(1023).emit("and").store(W["oy"])
p.mark(th_)
p.load(YAW).store(W["oy"])
p.load(W["oy"]).load(CY).emit("sub").push(512).emit("add")
p.push(1023).emit("and").push(512).emit("sub").store(T)   # d in -512..511
# P24: IN THE RUN THE LENS TRAILS -- it comes round to his heading by
# the trail knob's share of the gap a frame (an eighth, elsewhere), and
# by a unit at least, so it arrives without a snap
tr_ = p.label("trail")
p.load(F["sty"]).push(1).emit("eq", f"jz {tr_}")
p.load(T)
# (P64: behind him -- a quarter of the gap a frame and 24 of the turn's 1,024 at most; and through a wall
# kick's throw it holds: the kick mirrors his heading, and the lens went round after it at 50 a frame)
yk_ = p.label("pkyaw")
p.emit("shr 2")
p.emit("dup").push(24).emit("lt", f"jz {yk_}_hi", f"jmp {yk_}_1")
p.mark(f"{yk_}_hi")
p.emit("drop").push(24)
p.mark(f"{yk_}_1")
p.push(-24).emit("over", "lt", f"jz {yk_}_lo", f"jmp {yk_}_2")
p.mark(f"{yk_}_lo")
p.emit("drop").push(-24)
p.mark(f"{yk_}_2")
p.load(WJN).emit(f"jz {yk_}")
p.load(F["py"]).emit(f"jz {yk_}")
p.emit("drop").push(0).emit(f"jmp {tr_}_a")
p.mark(yk_)
p.emit("dup", f"jz {tr_}_s")
p.emit(f"jmp {tr_}_a")
p.mark(f"{tr_}_s")
p.emit("drop").push(0).load(T).emit("lt").load(T).push(0).emit("lt", "sub")   # its sign
p.mark(f"{tr_}_a")
p.load(CY).emit("add").push(1023).emit("and").store(CY)
p.emit(f"jmp {snap_l}_d")
p.mark(tr_)
p.load(T).emit("shr 3", "dup", f"jz {snap_l}")
# P16: ...and no faster than CAM_TURN a frame. An eighth of a half turn is
# 22 degrees in one frame, and a new lock asks for exactly that: the tape
# has a swing past 3 degrees a frame every 3.5 seconds.
for lim, cmp_ in ((CAM_TURN, ("dup", f"push {CAM_TURN}", "lt")),
                  (-CAM_TURN, (f"push {-CAM_TURN}", "over", "lt"))):
    ok_ = p.label("camcap")
    p.emit(*cmp_, f"jz {ok_}_c", f"jmp {ok_}")
    p.mark(f"{ok_}_c")
    p.emit("drop").push(lim)
    p.mark(ok_)
p.load(CY).emit("add").push(1023).emit("and").store(CY)
p.emit(f"jmp {snap_l}_d")
p.mark(snap_l)
p.emit("drop").load(W["oy"]).store(CY)                      # within 8: snap
p.mark(f"{snap_l}_d")
# ...and stands its eased distance behind him along ITS yaw, leaning by
# its eased shoulder (P12: the mode's -- the tank 3 and square, as before)
CWd = CAM_W
md_ = p.label("camd")
# P18: ONE SHOT A MODE. The tank 3.0 back and square; the boxer 4.0 on its
# cross; the run 5.4, wide, on the target; targeting 2.8 over the right
# shoulder at the target -- and in its FOCUS, in to 2.2. The distance and
# the lean ease between them (DIST_EASE), the yaw at most CAM_TURN.
knob(p, "camd").store(W["dmg"]).push(0).store(W["stop"])
for sty_, d_, sh_ in ((2, BOX_D, BOX_SH), (1, FENCE_D, BOX_SH), (SQ_TARGET, TGT_D, TGT_SH)):
    nm = p.label("cm")
    p.load(F["sty"]).push(sty_).emit("eq", f"jz {nm}")
    if L1 and sty_ in (1, 2):                    # (P24: the boxer's and the run's, knobs; square)
        knob(p, "boxcam" if sty_ == 2 else "runcam").store(W["dmg"]).push(0).store(W["stop"])
    else:
        p.push(int(d_ * ONE)).store(W["dmg"]).push(int(sh_ * ONE)).store(W["stop"])
    p.mark(nm)
p.load(F["sty"]).push(SQ_TARGET).emit("eq")      # FOCUS: targeting, an attack held --
p.push(FOCUS_HOLD).load(GT["carve"]).emit("lt")
p.push(FOCUS_HOLD).load(GT["special"]).emit("lt", "or", "and")
p.load(F["slow"]).emit("or", f"jz {md_}_e")       # -- or a launcher's slow motion
p.push(int(FOCUS_D * ONE)).store(W["dmg"])
p.mark(f"{md_}_e")
lc_ = p.label("lockcam")                     # behind, over his right shoulder, the
p.load(LOCK).emit(f"jz {lc_}")               # item ahead of him in the shot
p.load(F["sty"]).push(1).emit("eq", f"jz {lc_}_t", f"jmp {lc_}")   # (the run: its own lens)
p.mark(f"{lc_}_t")
p.push(int(TGT_D * ONE)).store(W["dmg"]).push(int(TGT_SH * ONE)).store(W["stop"])
p.mark(lc_)
# S2 (the player: "the camera makes it a bit difficult to strafe firing, line of sight is important"; asked,
# "over the shoulder"): IN THE BOXER the targeting lens stands a whole unit to his right, not 0.55. At 0.55
# and 2.8 behind, a body five units off sat 4 degrees from the lens's line and his own shoulders spanned
# about 11 +/- 5 -- the body at the edge of him, or behind him (his tape 20261202-171046). At 1.0: 13 degrees
# clear. Distance and height as they were; the tank's targeting lens as it was.
# S4 (the player, of S3: "the targetting one still does not align the player shooting arm with the target and
# the camera. the boxing strafe camera needs to be useful for shooting targets strafing at this close of camera
# distance"): THE SHOOTER'S LENS -- in the boxer with the gun up (B down), strafing a shot, locked or circling:
# a unit to his right, and (below) TURNED TO LOOK AT HIS AIM: the chosen body, or a point AIM_AHEAD before him.
# Its line through the screen's middle is then the line his rounds go down, his body beside it, not on it.
# S5 (the player: "the non targetted camera gunning is the right placement but should be smooth when exiting into
# the boxers non target camera"): ITS WEIGHT, SHW, eases -- in over 8 frames, out over 32 -- and everything the
# shooter's lens does is by it: how far to his right, how much it looks at his aim, how close it keeps (below:
# the boxer's wandering lens is held no looser than it). Out of the boxer it is nothing at once.
SHC, SHW = cart.var("shooter_lens"), cart.var("shooter_lens_w")
sc_ = p.label("shooterlens")
p.set(SHC, 0)
p.load(F["sty"]).push(2).emit("eq", f"jz {sc_}_x")
p.load(LOCK).load(SSTR).emit("or").load(DRAW).emit("or", f"jz {sc_}_d")
p.set(SHC, 1).load(SHW).push(ONE // 8).emit("add", f"mini {ONE}").store(SHW).emit(f"jmp {sc_}_s")
p.mark(f"{sc_}_d")
p.load(SHW).push(ONE // 32).emit("sub", "maxi 0").store(SHW).emit(f"jmp {sc_}_s")
p.mark(f"{sc_}_x")
p.set(SHW, 0).emit(f"jmp {sc_}")
p.mark(f"{sc_}_s")
p.load(SHW).emit(f"jz {sc_}")
p.push(int(BOXT_SH * ONE)).load(SHW).emit("mulq").store(W["stop"])
p.mark(sc_)
# P48: IN THE AIR THE LENS STEPS TO HIS RIGHT -- the floor he is coming
# down on is straight ahead of him, and from square behind his own
# body stands on it. (Not locked: that lens is over his shoulder already.)
as_ = p.label("airshoulder")
p.load(LNDON).emit(f"jz {as_}")
p.load(LOCK).emit(f"jz {as_}_u", f"jmp {as_}")
p.mark(f"{as_}_u")
p.push(int(AIR_SH * ONE)).store(W["stop"])
p.push(16).load(LS2).emit("lt", f"jz {as_}")            # (P51: the turn is to his left: the lens on his left)
p.push(int(-AIR_SH * ONE)).store(W["stop"])
p.mark(as_)
# P31: TIME SLOWED, THE LENS GOES TO WHERE THE BLOW LANDS (the player:
# "the slow motions need cameras focused on the hit location"): in to
# the fcam knob's distance, over his right shoulder -- and, below, it
# LOOKS at the place a blow's reach ahead of his body.
fo_ = p.label("focuscam")
p.load(SLOWON).emit("dup").store(W["k"])
p.emit(f"jz {fo_}")
knob(p, "fcam").store(W["dmg"]).push(int(FOCUS_SH * ONE)).store(W["stop"])
p.mark(fo_)
p.push(0).load(W["k"]).emit(f"jz {fo_}_w")
p.emit("drop").push(ONE)
p.mark(f"{fo_}_w")
p.load(FOCB).emit("sub", "shr 2").load(FOCB).emit("add").store(FOCB)
for cell, want in ((CWd["d"], W["dmg"]), (CWd["sh"], W["stop"])):
    p.load(want).load(cell).emit("sub").push(int(DIST_EASE * ONE)).emit("mulq")
    p.load(cell).emit("add").store(cell)
for reg, me, plus, fsgn in ((spec.CAM_X, PX, 0, 1), (spec.CAM_Z, PZ, 256, -1)):
    sin_of(p, plus, cell=CY)
    p.load(CWd["d"]).emit("mulq")
    if fsgn < 0:
        p.push(0).emit("swap", "sub")
    p.load(me).emit("add")
    sin_of(p, plus + 256, cell=CY)                 # left = forward(yaw + 256)
    p.load(CWd["sh"]).emit("mulq")
    if fsgn > 0:
        p.push(0).emit("swap", "sub")
    p.emit("add").store(reg)
p.load(CY).store(spec.CAM_YAW)
knob(p.load(F["py"]), "camh").emit("add")                     # (P9: up with him)
p.load(GYC).emit("add")
# P64 (the player: "improving the cameras for running and slow mo running, it still feels to jaring. maybe making
# the running not move with the arc, since thats more with slow mo since its over the shoulder"; his tape of P63:
# in real time the lens's height moved more than a quarter unit in a frame 505 times in 9,571 -- 102 at a takeoff,
# 61 at a landing, up to 2.47 units -- its distance stepped 0.43 at a time 233 times, its yaw 50 a frame after a
# wall kick). THE RUN'S LENS IS STEADY. Time running, its height is the height he last STOOD at: it does not go
# with the jump (it follows him down if he falls below that, and up by six tenths of what a flip takes him past
# 1.6 over it). Time slowed, it is over his shoulder and goes with the arc, as it did. Either way it is EASED --
# a quarter of the way a frame, 0.20 a frame at most running, 0.30 slowed -- so nothing snaps: not a takeoff, not
# a landing, not a ledge caught, not the switch between the two.
ot_ = p.label("pkcamy")
p.load(F["sty"]).push(1).emit("eq", f"jz {ot_}_lab")
p.emit("drop")
p.load(F["py"]).load(PGH).emit("add").store(PARK_T0)                    # his feet, in the room
p.load(F["py"]).emit(f"jz {ot_}_g")
p.load(PARK_CG0).store(PARK_CT)                                           # in the air: where he stood...
p.load(LNDON).emit(f"jz {ot_}_nl")                                        # ...or WHERE HE WILL STAND: the walked
p.load(LWON).emit(f"jz {ot_}_ld", f"jmp {ot_}_nl")                        # arc's landing height (not a wall's
p.mark(f"{ot_}_ld")                                                       # mark) -- the lens is level with the
p.load(LNDY).store(PARK_CT).emit(f"jmp {ot_}_fr")                         # top he comes to as he comes to it
p.mark(f"{ot_}_nl")
p.load(PARK_T0).load(PARK_CT).emit("lt", f"jz {ot_}_fr")                  # (no landing known, fallen below it: with him)
p.load(PARK_T0).store(PARK_CT)
p.mark(f"{ot_}_fr")
# (...and he stays in the glass: a flip takes him two and three units up, off its top -- past 0.9 over where the
# lens is level with (0.9), it goes up by nine tenths of the rest)
p.load(PARK_CT).push(int(0.9 * ONE)).emit("add").load(PARK_T0).emit("lt", f"jz {ot_}_t")
p.load(PARK_T0).load(PARK_CT).emit("sub").push(int(0.9 * ONE)).emit("sub").push(int(0.9 * ONE)).emit("mulq")
p.load(PARK_CT).emit("add").store(PARK_CT).emit(f"jmp {ot_}_t")
p.mark(f"{ot_}_g")
p.load(PGH).emit("dup").store(PARK_CG0).store(PARK_CT)
p.mark(f"{ot_}_t")
p.push(int(0.20 * ONE)).store(W["dmg"])
p.load(SLOWON).emit(f"jz {ot_}_rt")
p.load(PARK_T0).store(PARK_CT).push(int(0.30 * ONE)).store(W["dmg"])      # slowed: with the arc
p.mark(f"{ot_}_rt")
knob(p.load(PARK_CT), "camh").emit("add").load(PARK_CAMY).emit("sub", "shr 2")       # a quarter of the way
p.emit("dup").load(W["dmg"]).emit("lt", f"jz {ot_}_hi", f"jmp {ot_}_c1")
p.mark(f"{ot_}_hi")
p.emit("drop").load(W["dmg"])
p.mark(f"{ot_}_c1")
p.push(0).load(W["dmg"]).emit("sub", "over", "lt", f"jz {ot_}_lo", f"jmp {ot_}_c2")   # (-cap < d)
p.mark(f"{ot_}_lo")
p.emit("drop").push(0).load(W["dmg"]).emit("sub")
p.mark(f"{ot_}_c2")
p.load(PARK_CAMY).emit("add", "dup").store(PARK_CAMY).emit(f"jmp {ot_}")
p.mark(f"{ot_}_lab")
p.emit("dup").store(PARK_CAMY)                                            # (out of the run: the lab's, kept for the join)
p.mark(ot_)
p.store(spec.CAM_Y)
# P31: THE BOXER'S LENS WANDERS (the player: "in the boxer the camera is
# locked on the player but can wander in position"). Its place comes
# after him by the wander knob's share of the way a frame -- it trails
# his steps -- and from wherever it is it looks AT him (below). Out of
# the stance the share climbs back to all of it: the follow, as it was.
wn_ = p.label("wander")
p.load(F["sty"]).push(2).emit("eq", f"jz {wn_}_o")
knob(p, "wander").load(WR).emit("sub", "shr 2").load(WR).emit("add").store(WR)
p.load(WR).load(SHW).emit("over", "over", "lt", f"jz {wn_}_k")
p.emit("swap")
p.mark(f"{wn_}_k")
p.emit("drop").store(WR)
p.emit(f"jmp {wn_}")
p.mark(f"{wn_}_o")
p.load(WR).push(ONE >> 4).emit("add", "dup").push(ONE).emit("lt", f"jz {wn_}_c")
p.store(WR).emit(f"jmp {wn_}")
p.mark(f"{wn_}_c")
p.emit("drop").set(WR, ONE)
p.mark(wn_)
for have, reg in ((BCX, spec.CAM_X), (BCZ, spec.CAM_Z)):
    p.load(reg).load(have).emit("sub").load(WR).emit("mulq").load(have).emit("add", "dup").store(have)
    p.store(reg)

# ---- P12: THE OPERATOR -- the special shots over the follow -----------------
CW = CAM_W
# P56 (the player: "look at the top of platforms graphics are clipped";
# his tape of P55: the lens 0.1 to 0.4 over a structure's top in 232
# frames -- P53 lifted a lens found inside a structure just over its
# top, and the top was cut at the glass). THE LENS IS DRAWN IN: from
# his head toward where it would be, in eighths, it stops at the last
# place clear of every structure -- a quarter of a unit off its sides
# and 0.7 over its top.
cm_ = p.label("lensray")
p.load(spec.CAM_X).load(PX).emit("sub").store(int(OUTD))
p.load(spec.CAM_Z).load(PZ).emit("sub").store(int(OUTD) + 1)
p.load(F["py"]).load(PGH).emit("add").push(int(1.3 * ONE)).emit("add").store(int(OUTD) + 3)   # his head
p.load(spec.CAM_Y).load(int(OUTD) + 3).emit("sub").store(int(OUTD) + 2)
p.set(OUTI, 1)
p.mark(f"{cm_}_l")
for k2_, (base_, d_) in enumerate(((PX, 0), (None, 2), (PZ, 1))):
    p.load(int(OUTD) + d_).load(OUTI).emit("mul", "shr 3")
    p.load(base_ if base_ is not None else int(OUTD) + 3).emit("add").store((PTX, PTY, PTZ)[k2_])
# P95 (the player, of the lens on his real sessions: "this is a bug with the camera going into the player as
# he gets close to walls"). THE DRAW-IN ENDED IN HIS HEAD. It comes in along the line from his head to where
# the lens would be and stops at the last eighth clear of every structure; with his back to a structure's
# side none is clear, and it was put "over his own head" -- four tenths over the point the line starts from,
# which is inside his skull: the glass was the inside of his own head, or one face of the wall behind him.
# On his tapes: within 0.3 of him 5 times in 7.1 minutes (P89), 15 times in 12.7 (P84), for up to 144 frames.
# And a STEP behind him did it too: the first eighth is 0.1 over his head-point, under a 0.8 step's clearance,
# and the search stopped there though the lens's own place was clear.
# NOW, NEARER THAN A UNIT AND FOUR TENTHS TO HIM, IT GOES UP INSTEAD OF IN: the lens keeps over a unit from
# his head all the way, ends a unit and four tenths OVER him, and looks DOWN at him (below, at the pitch).
# (By its distance, not its share of the way: the run's lens is 1.4 behind him to begin with.)
# The eighths are tried where the lens will then be, so what it can see over, it is not drawn in for.
lens_lift(PTX, PTZ)
p.load(PTY).emit("add").store(PTY)
for k_, (u0_, u1_, v0_, v1_, top_, how_) in enumerate(PLATS):
    (bx0_, bz0_), (bx1_, bz1_) = lab_xz(u0_ - 0.25, v1_ + 0.25), lab_xz(u1_ + 0.25, v0_ - 0.25)
    nb_ = p.label("lensbox")
    p.push32(bx0_).load(PTX).emit("lt").load(PTX).push32(bx1_).emit("lt", "and")
    if how_ == "u":
        p.load(PTZ).load(PLO4).emit("sub").store(PSZ)
    zc_ = PSZ if how_ == "u" else PTZ
    p.push32(bz0_).load(zc_).emit("lt", "and").load(zc_).push32(bz1_).emit("lt", "and", f"jz {nb_}")
    (p.load(PLT5) if how_ == "y" else p.push32(int(top_ * ONE))).push(int(0.7 * ONE)).emit("add")
    p.load(PTY).emit("lt", f"jz {cm_}_hit")
    p.mark(nb_)
for s_ in range(PARK_NS):
    nb_ = p.label("pklens")
    p.load(SLC(s_, S_XX0)).load(PTX).emit("lt", f"jz {nb_}").load(PTX).load(SLC(s_, S_XX1)).emit("lt", f"jz {nb_}")
    p.load(SLC(s_, S_ZZ0)).load(PTZ).emit("lt", f"jz {nb_}").load(PTZ).load(SLC(s_, S_ZZ1)).emit("lt", f"jz {nb_}")
    p.load(SLC(s_, S_TOP)).push(int(0.7 * ONE)).emit("add").load(PTY).emit("lt", f"jz {cm_}_hit")
    p.mark(nb_)
p.load(OUTI).push(8).emit("lt", f"jz {cm_}{'_clr' if PARK else ''}", f"jmp {cm_}_n")
p.mark(f"{cm_}_n")
p.addi(OUTI, 1).emit(f"jmp {cm_}_l")
# P64: THE DRAW-IN, EASED. It stopped at the last clear EIGHTH of the way, so near a structure the lens
# stepped 0.43 at a time. The clear eighths are now a goal: it comes IN quickly (a top must
# not cut the glass for long: five eighths of an eighth a frame) and goes back OUT at a quarter of one.
p.mark(f"{cm_}_clr")
p.set(OUTI, 9)
p.mark(f"{cm_}_hit")
p.load(OUTI).push(1).emit("sub", "shl 4").store(PARK_CT)               # (the goal, in sixteenths of an eighth)
p.load(PARK_CT).load(PARK_DRW).emit("lt", f"jz {cm_}_out")
p.load(PARK_DRW).push(10).emit("sub", "dup").load(PARK_CT).emit("lt", f"jz {cm_}_set")   # in: five eighths of one
p.emit("drop").load(PARK_CT).emit(f"jmp {cm_}_set")
p.mark(f"{cm_}_out")
p.load(PARK_DRW).push(4).emit("add", "dup").load(PARK_CT).emit("swap", "lt", f"jz {cm_}_set")   # out: a quarter
p.emit("drop").load(PARK_CT)
p.mark(f"{cm_}_set")
p.store(PARK_DRW)
p.load(PARK_DRW).emit(f"jz {cm_}_over")
p.load(int(OUTD)).load(PARK_DRW).emit("mul", "shr 7").load(PX).emit("add").store(spec.CAM_X)
p.load(int(OUTD) + 1).load(PARK_DRW).emit("mul", "shr 7").load(PZ).emit("add").store(spec.CAM_Z)
p.load(int(OUTD) + 2).load(PARK_DRW).emit("mul", "shr 7").load(int(OUTD) + 3).emit("add")
lens_lift(spec.CAM_X, spec.CAM_Z)
p.emit("dup").store(YLFT).emit("add")
p.store(spec.CAM_Y)
p.emit(f"jmp {cm_}")
p.mark(f"{cm_}_over")
p.load(PX).store(spec.CAM_X).load(PZ).store(spec.CAM_Z)
p.set(YLFT, int(LENS_R * ONE))
p.load(int(OUTD) + 3).push(int((LENS_R if YARD else 0.4) * ONE)).emit("add").store(spec.CAM_Y).emit(f"jmp {cm_}")
p.mark(f"{cm_}_dead")
p.load(OUTI).push(1).emit("eq", f"jz {cm_}_m")             # to a structure's side -- over his own head)
p.load(PX).store(spec.CAM_X).load(PZ).store(spec.CAM_Z)
p.load(int(OUTD) + 3).push(int(0.4 * ONE)).emit("add").store(spec.CAM_Y).emit(f"jmp {cm_}")
p.mark(f"{cm_}_m")
p.addi(OUTI, -1)
p.load(int(OUTD)).load(OUTI).emit("mul", "shr 3").load(PX).emit("add").store(spec.CAM_X)
p.load(int(OUTD) + 1).load(OUTI).emit("mul", "shr 3").load(PZ).emit("add").store(spec.CAM_Z)
p.load(int(OUTD) + 2).load(OUTI).emit("mul", "shr 3").load(int(OUTD) + 3).emit("add").store(spec.CAM_Y)
p.mark(cm_)
p.load(CAM_W["sh"]).push(10).emit("mul", "shr 16").push(20).emit("add")
# P43 (the player: "With the camera tracking the juggled enemy"): the
# lens looks UP with the highest body off the floor -- about thirty of
# the turn's 1,024 a unit of its height, ninety at most, eased a quarter
# of the way a frame -- and comes back down with it.
jc = p.label("juggle")
p.set(LS0, 0)
for e_ in ENEMY:
    p.load(e_["st"]).emit(f"jz {jc}_n{e_['k']}")
    p.load(LS0).load(int(EY) + e_["k"]).emit("lt", f"jz {jc}_n{e_['k']}")
    p.load(int(EY) + e_["k"]).store(LS0)
    p.mark(f"{jc}_n{e_['k']}")
p.load(LS0).push(30).emit("mul", "shr 16", "dup").push(90).emit("lt", f"jz {jc}_c")
p.emit(f"jmp {jc}_k")
p.mark(f"{jc}_c")
p.emit("drop").push(90)
p.mark(f"{jc}_k")
p.load(JUGY).emit("sub", "dup").push(0).emit("lt", f"jz {jc}_p")
p.emit(f"jmp {jc}_q")
p.mark(f"{jc}_p")
p.push(3).emit("add")
p.mark(f"{jc}_q")
p.emit("shr 2").load(JUGY).emit("add").store(JUGY)
p.load(JUGY).emit("sub")
p.load(WBEND).push(21846).emit("mul", "shr 16", "add")                            # (P46: a third of his waist's bend)
# P48 ("maybe having the camera also cover the ground to see where you
# are going to land"): the lens goes up with him, so it looks DOWN by
# sixteen of the turn's 1,024 a unit of his height, sixty at most,
# eased a quarter of the way a frame -- the floor he is coming to
# stays in the glass. Not while he is locked: that lens has its work.
# P51: ...and DOWN AT THE SPOT: the pitch whose line from the lens
# meets the floor where he will come down (its slope's angle, s / (1 +
# 0.28 s^2), less the pitch it has without this), up to 150 of 1,024
al = p.label("airlook")
p.emit("dup").store(CAMP)
p.push(0)
p.load(LNDON).emit(f"jz {al}")
p.load(LOCK).emit(f"jz {al}_u", f"jmp {al}")
p.mark(f"{al}_u")
p.emit("drop")

def _angle_to(tx_, tz_, ty_ops):
    """push the pitch (1,024 a turn, + down) whose line from the lens meets the point (tx_, ty, tz_)"""
    for c_, me_, o_ in ((tx_, spec.CAM_X, W["qx"]), (tz_, spec.CAM_Z, W["qz"])):
        ab_ = p.label("abs")
        p.load(c_).load(me_).emit("sub", "dup").push(0).emit("lt", f"jz {ab_}")
        p.push(0).emit("swap", "sub")
        p.mark(ab_)
        p.store(o_)
    sw_ = p.label("longer")
    p.load(W["qx"]).load(W["qz"]).emit("lt", f"jz {sw_}")
    p.load(W["qx"]).load(W["qz"]).store(W["qx"]).store(W["qz"])
    p.mark(sw_)                                            # (qx the longer side)
    p.load(W["qz"]).push(int(0.41 * ONE)).emit("mulq").load(W["qx"]).emit("add")
    mn_ = p.label("near")
    p.emit("dup").push(int(0.75 * ONE)).emit("lt", f"jz {mn_}")
    p.emit("drop").push(int(0.75 * ONE))
    p.mark(mn_)
    p.store(DVD).load(spec.CAM_Y).emit(*ty_ops).emit("sub").store(DVR).emit(f"call {L_QDIV}")
    p.load(DVQ).store(DVR).load(DVQ).emit("dup", "mulq").push(int(0.28 * ONE)).emit("mulq").push(ONE).emit("add").store(DVD)
    p.emit(f"call {L_QDIV}")
    p.load(DVQ).push(163).emit("mul", "shr 16")
# (P53: halfway between the spot and his chest -- a flip high toward a
# structure took him off the top of the glass while it looked at the floor)
_angle_to(LNDX, LNDZ, (f"load {int(LNDY)}",))
_angle_to(PX, PZ, (f"load {int(F['py'])}", f"load {int(PGH)}", "add", f"push {int(0.9 * ONE)}", "add"))
p.emit("add", "shr 1").load(CAMP).emit("sub")
oa_ = p.label("pkouta")
p.load(SLOWON).emit(f"jz {oa_}_r", f"jmp {oa_}")
p.mark(f"{oa_}_r")
p.load(F["sty"]).push(1).emit("eq", f"jz {oa_}")
p.emit("drop").push(0)
p.mark(oa_)
p.emit("dup").push(0).emit("lt", f"jz {al}_lo")
p.emit("drop").push(0)
p.mark(f"{al}_lo")
p.emit("dup").push(150).emit("swap", "lt", f"jz {al}")
p.emit("drop").push(150)
p.mark(al)
p.load(AIRP).emit("sub", "dup").push(0).emit("swap", "lt", f"jz {al}_p")
p.push(3).emit("add")
p.mark(f"{al}_p")
p.emit("shr 2")
ap_ = p.label("pkairp")
p.emit("dup").push(6).emit("lt", f"jz {ap_}_hi", f"jmp {ap_}_1")
p.mark(f"{ap_}_hi")
p.emit("drop").push(6)
p.mark(f"{ap_}_1")
p.push(-6).emit("over", "lt", f"jz {ap_}_lo", f"jmp {ap_}")
p.mark(f"{ap_}_lo")
p.emit("drop").push(-6)
p.mark(ap_)
p.load(AIRP).emit("add").store(AIRP)
p.load(AIRP).emit("add").push(1023).emit("and")
p.store(spec.CAM_PITCH)
# P95: UP THERE IT LOOKS DOWN AT HIM. From where the lens now is, the pitch whose line meets his chest (GAZE's,
# exact: it is 90 degrees when the lens is over him), less 25 degrees -- he is kept low in the glass, as the
# follow keeps him, and what is before him is seen; and never less than the pitch the lens had.
lp_ = p.label("lensdown")
p.load(YLFT).emit(f"jz {lp_}")
p.load(spec.CAM_X).store(W["x"]).load(spec.CAM_Y).store(W["y"]).load(spec.CAM_Z).store(W["z"])
p.load(PX).store(W["bx"]).load(PZ).store(W["bz"])
p.load(F["py"]).load(PGH).emit("add").push(int(0.9 * ONE)).emit("add").store(W["c"])
p.load(F["brg"])                                           # (GAZE's yaw is not wanted: his bearing cell is kept)
p.emit(f"call {L_GAZE}")
p.store(F["brg"])
for c_ in (W["dg"], spec.CAM_PITCH):                       # (both as -512..511)
    p.load(c_).push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
p.emit("swap").push(LENS_DOWN).emit("sub")                 # ( had, wanted )
p.emit("over", "over", "lt", f"jz {lp_}_k")                # had < wanted: the wanted
p.emit("swap")
p.mark(f"{lp_}_k")
p.emit("drop").push(1023).emit("and").store(spec.CAM_PITCH)
p.mark(lp_)


def shot(face_cell, dist_ops, up_ops, sh):
    """eye = him - forward(face) * dist + left(face) * sh, up at py + up:
    into w_x, w_y, w_z (dist and up are op tuples leaving Q16) -- through
    L_SHOT (face w_oy, dist w_head, up w_dmg, lean w_d2): IMEM is full"""
    p.emit(*dist_ops).store(W["head"])
    p.emit(*up_ops).store(W["dmg"])
    p.push(int(sh * ONE)).store(W["d2"])
    if face_cell != W["oy"]:
        p.load(face_cell).store(W["oy"])
    p.emit(f"call {L_SHOT}")


def blend(wcell):
    """the camera registers toward (w_x, w_y, w_z, f_brg yaw, w_dg pitch) by
    smoothstep(weight) -- through L_BLEND (the weight in w_k)"""
    p.load(wcell).store(W["k"]).emit(f"call {L_BLEND}")


def slot_of(cell):
    """push the address base of demon slot [cell] (a slot index)"""
    p.push(int(DS)).load(cell).push(NF).emit("mul", "add")


# THE PROWLER'S SHOT: locked in the run, blended (or cut) to it
pw_ = p.label("prowlcam")
p.push(0).store(W["head"])
p.load(F["sty"]).push(1).emit("eq", f"jz {pw_}_w")
p.load(F["tgt"]).emit(f"jz {pw_}_w")
p.push(ONE).store(W["head"])
p.mark(f"{pw_}_w")
p.load(W["head"]).emit(f"jz {pw_}_out")
p.push(int(0.05 * ONE)).load(CAM_W["cv"]).emit("lt", f"jz {pw_}_cut", f"jmp {pw_}_in")
p.mark(f"{pw_}_cut")                              # facing it already: a cut
p.load(F["tgt"]).push(1).emit("sub").store(F["brg"]).emit(f"call {L_BRG}")
p.load(YAW).load(F["brg"]).emit("sub").push(512).emit("add").push(1023).emit("and")
p.push(512).emit("sub", "dup").push(0).emit("lt", f"jz {pw_}_ab")
p.push(0).emit("swap", "sub")
p.mark(f"{pw_}_ab")
p.push(int(SNAP_CONE * 1024 / (2 * np.pi))).emit("lt", f"jz {pw_}_in")
p.set(CAM_W["cv"], ONE)
p.mark(f"{pw_}_in")
p.load(CAM_W["cv"]).push(int(CARVE_IN * ONE)).emit("add", "dup").push(ONE).emit("swap", "lt", f"jz {pw_}_i1")
p.emit("drop").push(ONE)
p.mark(f"{pw_}_i1")
p.store(CAM_W["cv"]).emit(f"jmp {pw_}_s")
p.mark(f"{pw_}_out")
p.load(CAM_W["cv"]).push(int(CARVE_OUT * ONE)).emit("sub", "dup").push(0).emit("lt", f"jz {pw_}_o1")
p.emit("drop").push(0)
p.mark(f"{pw_}_o1")
p.store(CAM_W["cv"])
p.mark(f"{pw_}_s")
p.load(CAM_W["cv"]).emit(f"jz {pw_}_x")
p.load(F["tgt"]).emit(f"jz {pw_}_x")
p.load(F["tgt"]).push(1).emit("sub").store(F["brg"]).emit(f"call {L_BRG}")
p.load(F["brg"]).store(W["oy"])                   # (dx, dz in w_qx, w_qz)
p.load(F["spd"]).push(PK_INVTOP).emit("mulq", "dup").push(ONE).emit("swap", "lt", f"jz {pw_}_f")
p.emit("drop").push(ONE)
p.mark(f"{pw_}_f")
p.store(W["c"])                                   # fast, 0..1
# the range, for the bore-in: 1/sqrt by Newton, as GAZE does (and with it)
p.emit(f"call {L_RSQRT}")
p.load(W["d2"]).load(W["s"]).emit("mulq")         # range
p.push(int(ONE / STALK_RANGE)).emit("mulq").push(ONE).emit("swap", "sub", "dup").push(0)
p.emit("lt", f"jz {pw_}_cl")                       # close = 1 - range/10, >= 0
p.emit("drop").push(0)
p.mark(f"{pw_}_cl")
p.store(W["stop"])
# eye: back (4.3 - fast - 1.9 close) along the bearing, up (2.5 - .45 fast
# - .75 close), pitched (0.34 - 0.12 fast) rad down, looking along it
shot(W["oy"], (f"push {int(PROWL_D * ONE)}", f"load {int(W['c'])}", f"push {int(PROWL_SURGE * ONE)}",
               "mulq", "sub", f"load {int(W['stop'])}", f"push {int(STALK_PULL * ONE)}", "mulq", "sub"),
     (f"push {int(PROWL_UP * ONE)}", f"load {int(W['c'])}", f"push {int(PROWL_CROUCH * ONE)}",
      "mulq", "sub", f"load {int(W['stop'])}", f"push {int(STALK_DROP * ONE)}", "mulq", "sub"), 0.0)
p.load(W["oy"]).store(F["brg"])
p.push(int(PROWL_PITCH * 1024 / (2 * np.pi))).load(W["c"])
p.push(int(PROWL_FLAT * 1024 / (2 * np.pi) * ONE)).emit("mulq", "shr 16", "sub").store(W["dg"])
blend(CAM_W["cv"])
p.mark(f"{pw_}_x")


op = p.label("op")
# which special shot wants the frame (the archive's priority)
p.set(W["head"], 0)                               # (kind)
p.load(CW["hal"]).emit(f"jz {op}_h")
p.addi(CW["hal"], -1)
p.mark(f"{op}_h")
p.load(F["tgt"]).emit(f"jz {op}_j2")              # JUGGLE: the lock aloft...
p.load(F["tgt"]).push(1).emit("sub").store(W["dmg"])
slot_of(W["dmg"]); p.push(DF["py"]).emit("add", "loadi")
p.push(int(JUG_FLOOR * ONE)).emit("swap", "lt", f"jz {op}_j2")
p.set(W["head"], 1).emit(f"jmp {op}_k")
p.mark(f"{op}_j2")
p.load(F["acmb"]).emit(f"jz {op}_a")              # ...or the body he follows up
p.load(F["foe"]).push(0).emit("lt", f"jz {op}_j3", f"jmp {op}_a")
p.mark(f"{op}_j3")
p.load(F["foe"]).store(W["dmg"])
slot_of(W["dmg"]); p.push(DF["py"]).emit("add", "loadi")
p.push(int(JUG_FLOOR * ONE)).emit("swap", "lt", f"jz {op}_a")
p.set(W["head"], 1).emit(f"jmp {op}_k")
p.mark(f"{op}_a")
p.load(F["tgt"]).emit(f"jz {op}_al")              # AIM: planted on the lock
p.load(F["plc"]).push(PLANT_HOLD).emit("eq", f"jz {op}_al")
p.load(F["tgt"]).push(1).emit("sub").store(W["dmg"])
p.set(W["head"], 2).emit(f"jmp {op}_k")
p.mark(f"{op}_al")
p.load(CW["hal"]).emit(f"jz {op}_k")              # ALIGN: the haymaker's money shot
p.load(CW["halt"]).store(W["dmg"])
p.set(W["head"], 2)
p.mark(f"{op}_k")
p.load(W["head"]).emit(f"jz {op}_out")
p.load(W["head"]).store(CW["kind"]).load(W["dmg"]).store(CW["who"])
p.load(CW["sp"]).push(int(0.2 * ONE)).emit("add", "dup").push(ONE).emit("swap", "lt", f"jz {op}_in")
p.emit("drop").push(ONE)
p.mark(f"{op}_in")
p.store(CW["sp"]).emit(f"jmp {op}_s")
p.mark(f"{op}_out")
p.load(CW["sp"]).push(int(0.12 * ONE)).emit("sub", "dup").push(0).emit("lt", f"jz {op}_o")
p.emit("drop").push(0)
p.mark(f"{op}_o")
p.store(CW["sp"])
p.mark(f"{op}_s")
p.load(CW["sp"]).emit(f"jz {op}_ch")
p.load(CW["kind"]).emit(f"jz {op}_ch")
# the shot: face the body, back off and rise with its height (juggle), look
# between his chin and its (juggle) or at its (aim)
p.load(CW["who"]).store(F["brg"]).emit(f"call {L_BRG}")
p.load(F["brg"]).store(W["oy"])                   # (the face, kept)
p.push(0).store(W["stop"])                        # lift above the floor
p.load(CW["kind"]).push(1).emit("eq", f"jz {op}_lf")
slot_of(CW["who"]); p.push(DF["py"]).emit("add", "loadi")
p.push(int(JUG_FLOOR * ONE)).emit("sub", "dup").push(0).emit("lt", f"jz {op}_l0")
p.emit("drop").push(0)
p.mark(f"{op}_l0")
p.store(W["stop"])
p.mark(f"{op}_lf")
shot(W["oy"], (f"load {int(W['stop'])}", f"push {int(JUG_BACK * ONE)}", "mulq",
               f"push {int(AIM_DIST * ONE)}", "add"),
     (f"load {int(W['stop'])}", f"push {int(JUG_RISE * ONE)}", "mulq",
      f"push {int(AIM_UP * ONE)}", "add"), AIM_SH)
# the subject: its chin, or (juggle) 0.55 of the way there from his
for out, f_, me in ((W["bx"], "x", PX), (W["bz"], "z", PZ)):
    slot_of(CW["who"]); p.push(DF[f_]).emit("add", "loadi").store(out)
slot_of(CW["who"]); p.push(DF["py"]).emit("add", "loadi").push(int(CHIN * ONE)).emit("add")
p.store(W["c"])
p.load(CW["kind"]).push(1).emit("eq", f"jz {op}_g")
for out, me in ((W["bx"], PX), (W["bz"], PZ), (W["c"], None)):
    p.load(out)
    if me is None:
        p.load(F["py"]).push(int(CHIN * ONE)).emit("add")
    else:
        p.load(me)
    p.emit("dup").store(W["s"]).emit("sub").push(int(JUG_LOOK * ONE)).emit("mulq")
    p.load(W["s"]).emit("add").store(out)
p.mark(f"{op}_g")
p.emit(f"call {L_GAZE}")
blend(CW["sp"])
# THE CHARGE: R held while B charges -- in tight on the shoulder
p.mark(f"{op}_ch")
held(spec.PAD_R)
p.emit(f"jz {op}_c0")
held(spec.PAD_B)
p.emit(f"jz {op}_c0")
p.addi(CW["chh"], 1).emit(f"jmp {op}_c1")
p.mark(f"{op}_c0")
p.set(CW["chh"], 0)
p.mark(f"{op}_c1")
p.load(CW["chh"]).push(int(ONE / CH_FULL)).emit("mul", "dup").push(ONE).emit("swap", "lt", f"jz {op}_c2")
p.emit("drop").push(ONE)
p.mark(f"{op}_c2")
p.load(CW["ch"]).emit("sub").push(int(CH_EASE * ONE)).emit("mulq").load(CW["ch"]).emit("add")
p.store(CW["ch"])
p.push(64).load(CW["ch"]).emit("lt", f"jz {op}_pu")      # (a weight worth drawing)
p.load(YAW).store(W["oy"])
p.load(F["tgt"]).emit(f"jz {op}_cy")
p.load(F["tgt"]).push(1).emit("sub").store(F["brg"]).emit(f"call {L_BRG}")
p.load(F["brg"]).store(W["oy"])
p.mark(f"{op}_cy")
shot(W["oy"], (f"push {int(CH_DIST * ONE)}",), (f"push {int(CH_UP * ONE)}",), CH_SH)
p.load(W["oy"]).store(F["brg"]).push(23).store(W["dg"])   # (no lock: a slight dip)
p.load(F["tgt"]).emit(f"jz {op}_cb")
p.load(F["tgt"]).push(1).emit("sub").store(W["dmg"])
for out, f_ in ((W["bx"], "x"), (W["bz"], "z")):
    slot_of(W["dmg"]); p.push(DF[f_]).emit("add", "loadi").store(out)
slot_of(W["dmg"]); p.push(DF["py"]).emit("add", "loadi").push(int(CHIN * ONE)).emit("add")
p.store(W["c"])
p.emit(f"call {L_GAZE}")
p.mark(f"{op}_cb")
blend(CW["ch"])
# THE PUNCH OVERHEAD: the tank, a strike button held choosing its aim
p.mark(f"{op}_pu")
p.push(0).store(W["head"])
# P32: NOT IN LAYER 2. This shot (the archive's: the tank, a strike
# button held, the lens goes 3.6 up and back to choose an aim) took the
# frame whenever he stood in the tank with X or Y held -- which is
# layer 2's slowed time: on the tape 10,776 frames of it, the lens far
# overhead instead of at the blow. The slowed lens is this layer's.
p.emit(f"jmp {op}_p3")
p.load(F["sty"]).emit(f"jz {op}_p1", f"jmp {op}_p3")
p.mark(f"{op}_p1")
p.load(ANIM).push(2).emit("eq", f"jz {op}_p2", f"jmp {op}_p3")
p.mark(f"{op}_p2")
p.load(F["plc"]).push(PLANT_HOLD).emit("eq", f"jz {op}_p4", f"jmp {op}_p3")
p.mark(f"{op}_p4")
held(spec.PAD_X | spec.PAD_Y | spec.PAD_B)
p.emit(f"jz {op}_p3")
p.push(ONE).store(W["head"])
p.mark(f"{op}_p3")
p.load(W["head"]).load(CW["pu"]).emit("sub").push(int(PU_EASE * ONE)).emit("mulq")
p.load(CW["pu"]).emit("add").store(CW["pu"])
p.push(64).load(CW["pu"]).emit("lt", f"jz {op}_e")
shot(YAW, (f"push {int(PU_DIST * ONE)}",), (f"push {int(PU_UP * ONE)}",), 0.0)
p.load(YAW).store(F["brg"])
p.push(int(round(PU_PITCH * 1024 / (2 * np.pi)))).store(W["dg"])
blend(CW["pu"])
p.mark(f"{op}_e")
# P18: THE LENS STAYS IN THE STREET. On glass the camera "goes wonky,
# targeting down street alleys": over the shoulder, beside a wall, the lens
# stood inside the building. Whatever shot placed it, a lens off the street
# (the arena's own test) is pulled halfway to him, and again if need be.
# (halfway, once, for a soft pull; then the bodies' own slide, from him --
# whichever axis stays in the street -- so the lens is never left outside)
cmc = p.label("lens")
# P64: IN THE PARK THE LENS'S OWN WALLS ARE THE CORRIDOR'S. This asks the arena whether the lens's place is "on the
# street", shoves it aside if not and turns it to look at him -- and the park's arena counts a box's footprint a
# wall at any height: over a box the lens was shoved and re-aimed (a jump of 28 in its yaw at a flip, on his
# tape). The boxes are the draw-in's, above; here the arena is asked about the walls alone.
p.set(PARK_CAMQ, 1)
# P21: THE FOLLOW KEEPS ITS DISTANCE (the player: "make sure the camera
# stays the same distance to the player when a wall is up close behind").
# The tank's lens is straight behind him, so a wall it backs into faces
# away from it and is not drawn: it may stand in the building.
# P23: on the sidewalk he walks 0.6 from a wall, and a lens BESIDE a
# wall -- not behind one -- stood in the building looking along it, and
# that side of the street was gone. So a lens off the street (it may
# come 0.15 from a wall) is brought back to the wall's face, straight
# across (found by halving between where it is and where he is) --
# unless that leaves it under three quarters of its distance: then the
# wall is behind him, out of the shot, and the lens stays in it. The
# move is EASED (a quarter a frame), and from wherever it ends the lens
# looks AT him, so he keeps the middle of the shot.
p.set(AWC, LENS_W)
p.set(W["qx"], 0).set(W["qz"], 0)                       # the move wanted
p.load(spec.CAM_X).store(AR["x"]).load(spec.CAM_Z).store(AR["z"])
p.emit(f"call {L_ARENA}", f"jz {cmc}_b", f"jmp {cmc}_r")
p.mark(f"{cmc}_b")
for ax, (cam_a, me_a, cam_o, tgt) in enumerate(((spec.CAM_Z, PZ, spec.CAM_X, W["qz"]),
                                                (spec.CAM_X, PX, spec.CAM_Z, W["qx"]))):
    nx = p.label("lensax")

    def probe(val_ops, ax=ax, cam_o=cam_o):              # ( -- inside? ) this axis at val
        if ax == 0:
            p.load(cam_o).store(AR["x"])
            val_ops()
            p.store(AR["z"])
        else:
            val_ops()
            p.store(AR["x"])
            p.load(cam_o).store(AR["z"])
        p.emit(f"call {L_ARENA}")
    probe(lambda me_a=me_a: p.load(me_a))                # his own place on this axis:
    p.emit(f"jz {nx}")                                   # on the street? (else not this axis)
    p.load(me_a).store(W["bx"]).load(cam_a).store(W["bz"])   # in, out
    for _ in range(5):
        hb = p.label("lensh")
        probe(lambda: p.load(W["bx"]).load(W["bz"]).emit("add", "shr 1"))
        p.emit(f"jz {hb}_o")
        p.load(W["bx"]).load(W["bz"]).emit("add", "shr 1").store(W["bx"]).emit(f"jmp {hb}")
        p.mark(f"{hb}_o")
        p.load(W["bx"]).load(W["bz"]).emit("add", "shr 1").store(W["bz"])
        p.mark(hb)
    # far enough still?  (his distance on the other axis is unchanged)
    p.load(W["bx"]).load(me_a).emit("sub", "dup", "mulq")
    p.load(cam_o).load(PX if ax == 0 else PZ).emit("sub", "dup", "mulq", "add")
    knob(p, "camd").push(int(0.75 * ONE)).emit("mulq", "dup", "mulq")
    p.emit("swap", "lt", f"jz {cmc}_r")                  # (3/4 d)^2 < it: take it
    p.load(W["bx"]).load(cam_a).emit("sub").store(tgt)
    p.emit(f"jmp {cmc}_r")
    p.mark(nx)
p.mark(f"{cmc}_r")
p.set(AWC, AR_W)
for want, have, reg in ((W["qx"], LDX, spec.CAM_X), (W["qz"], LDZ, spec.CAM_Z)):
    p.load(want).load(have).emit("sub", "shr 2").load(have).emit("add", "dup").store(have)
    p.load(reg).emit("add").store(reg)
lk_ = p.label("lenslook")
for have in (LDX, LDZ):                                  # (moved at all? by 1/256)
    p.load(have).emit("dup", "mulq")
p.emit("add").push(1).emit("swap", "lt", f"jz {lk_}")
p.load(PX).load(spec.CAM_X).emit("sub").store(W["qx"])
p.load(PZ).load(spec.CAM_Z).emit("sub").store(W["qz"])
p.emit(f"call {L_YAW}")
p.load(F["brg"]).store(spec.CAM_YAW)
p.mark(lk_)
p.emit(f"jmp {cmc}")
p.load(spec.CAM_X).store(AR["x"]).load(spec.CAM_Z).store(AR["z"])
p.emit(f"call {L_ARENA}", f"jz {cmc}_o", f"jmp {cmc}")
p.mark(f"{cmc}_o")
for reg, me, w in ((spec.CAM_X, PX, W["bx"]), (spec.CAM_Z, PZ, W["bz"])):
    p.load(reg).load(me).emit("add", "shr 1").store(w)
keep_in_arena(W["bx"], W["bz"], PX, PZ)
p.load(W["bx"]).store(spec.CAM_X).load(W["bz"]).store(spec.CAM_Z)
p.mark(cmc)
p.set(PARK_CAMQ, 0)
lk2 = p.label("look")
p.load(WR).push(ONE).emit("lt", f"jz {lk2}")             # (wandering: at him)
p.load(PX).load(spec.CAM_X).emit("sub").store(W["qx"])
p.load(PZ).load(spec.CAM_Z).emit("sub").store(W["qz"])
# P95: ...but not from over him. Within half a unit of his own place there is no way "at him" to turn to (it
# came out 513 of the turn's 1,024 whatever he faced: the room swung round as the lens arrived). The lens
# keeps the way it last looked at him.
p.load(W["qx"]).emit("abs").load(W["qz"]).emit("abs", "add").push(int(0.5 * ONE)).emit("lt", f"jz {lk2}_at")
p.load(YLKY).store(spec.CAM_YAW).emit(f"jmp {lk2}")
p.mark(f"{lk2}_at")
p.emit(f"call {L_YAW}")
p.load(F["brg"]).store(spec.CAM_YAW)
p.load(F["brg"]).store(YLKY)
p.mark(lk2)
# S4: THE SHOOTER'S LENS LOOKS AT HIS AIM -- the bearing from the lens to the chosen body (locked or circling) or to
# AIM_AHEAD before him, by as much of it as the shoulder has eased out (0 square behind him, all of it at a unit),
# from wherever the lens looked: so it comes and goes with the shoulder, never a cut. LAST, after the boxer's
# wandering lens has looked at HIM (which, first, it did over this -- and held him in the glass's middle). (L_YAW's scratch is kept and given back.)
al_ = p.label("aimlens")
p.load(SHW).emit(f"jz {al_}")
_keep = (F["brg"], W["x"], W["z"], W["qx"], W["qz"], W["bx"], W["bz"])
_kept = [cart.var(f"lens_keep{i_}") for i_ in range(len(_keep))]
for a_, b_ in zip(_keep, _kept):
    p.load(a_).store(b_)
p.load(LOCK).emit(f"jz {al_}_ahead")
p.load(TGX).store(W["x"]).load(TGZ).store(W["z"]).emit(f"jmp {al_}_at")
p.mark(f"{al_}_ahead")
sin_of(p, cell=YAW)
p.push(int(AIM_AHEAD * ONE)).emit("mulq").load(PX).emit("swap", "sub").store(W["x"])      # fwd x = -sin
sin_of(p, 256, cell=YAW)
p.push(int(AIM_AHEAD * ONE)).emit("mulq").load(PZ).emit("add").store(W["z"])
p.mark(f"{al_}_at")
p.load(W["x"]).load(spec.CAM_X).emit("sub").store(W["qx"])
p.load(W["z"]).load(spec.CAM_Z).emit("sub").store(W["qz"])
p.emit(f"call {L_YAW}")
p.load(F["brg"]).load(spec.CAM_YAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
p.load(SHW).emit("mul", "shr 16")                                            # the turn, x the lens's weight
p.load(spec.CAM_YAW).emit("add").push(1023).emit("and").store(spec.CAM_YAW)
for a_, b_ in zip(_keep, _kept):
    p.load(b_).store(a_)
p.mark(al_)
# the blow's place: a reach ahead of his body, eased (it is where he
# will hit before he has turned to it)
for have, me, plus, neg in ((HX, PX, 0, True), (HZ, PZ, 256, False)):
    sin_of(p, plus, cell=HEAD)
    p.push(int(FOCUS_REACH * ONE)).emit("mulq")
    if neg:
        p.push(0).emit("swap", "sub")
    p.load(me).emit("add").load(have).emit("sub", "shr 2").load(have).emit("add").store(have)
p.push(64).load(FOCB).emit("lt", f"jz {lk2}_f")
p.load(HX).load(spec.CAM_X).emit("sub").store(W["qx"])
p.load(HZ).load(spec.CAM_Z).emit("sub").store(W["qz"])
p.emit(f"call {L_YAW}")
p.load(F["brg"]).load(spec.CAM_YAW).emit("sub").push(512).emit("add")
p.push(1023).emit("and").push(512).emit("sub")           # the gap, -512..511
p.load(FOCB).emit("mul", "shr 16")
p.load(spec.CAM_YAW).emit("add").push(1023).emit("and").store(spec.CAM_YAW)
p.load(spec.CAM_Y).load(FOCB).push(int(FOCUS_DROP * ONE)).emit("mulq", "sub").store(spec.CAM_Y)
p.mark(f"{lk2}_f")
# P64: IN THE RUN THE LENS TURNS 20 OF THE TURN'S 1,024 A FRAME AT MOST, whatever asked it to (slowed, the focus
# lens over his shoulder looks at a point a reach ahead of him, and from that close a small shift of its place
# swung it 64 to 88 in a frame, 44 times on his tape)
ys_ = p.label("pkyaws")
p.load(F["sty"]).push(1).emit("eq", f"jz {ys_}_n")
p.load(spec.CAM_YAW).load(PARK_YS).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
# P69: SLOWED, IT COMES BY A QUARTER OF THE GAP (toward nothing: a gap under 4 is left). The point the focus lens
# looks at moves only on the fight's frames, one in three, and the lens's place every frame: running straight
# its yaw went +4, -2, -2 of the turn's 1,024, twenty times a second -- and the laser, steady in the world, shook
# on the glass with it.
p.load(SLOWON).emit(f"jz {ys_}_rt")
p.emit("dup", "abs", "shr 2", "swap").push(0).emit("lt", f"jz {ys_}_rt")
p.emit("neg")
p.mark(f"{ys_}_rt")
p.emit("dup").push(20).emit("lt", f"jz {ys_}_hi", f"jmp {ys_}_1")
p.mark(f"{ys_}_hi")
p.emit("drop").push(20)
p.mark(f"{ys_}_1")
p.push(-20).emit("over", "lt", f"jz {ys_}_lo", f"jmp {ys_}_2")
p.mark(f"{ys_}_lo")
p.emit("drop").push(-20)
p.mark(f"{ys_}_2")
p.load(PARK_YS).emit("add").push(1023).emit("and", "dup").store(PARK_YS).store(spec.CAM_YAW)
p.emit(f"jmp {ys_}")
p.mark(f"{ys_}_n")
p.load(spec.CAM_YAW).store(PARK_YS)
p.mark(ys_)
if SEAM_ON:
    # C1: THE SEAMLESS LENS (above, at SEAM_ON). Everything before this is where the lens WANTS to be this frame; here
    # its offset from him (x, height over his own, z) and its yaw and pitch come there through one critically damped
    # spring -- v += K (want - have) - C v, have += v -- so a change of state (a shoulder, the pad, an action, slowed
    # time) eases in and out with no step and no jolt. Drawn IN (a wall, a structure) it goes in at once: it is never
    # behind what it was drawn in front of. The shake is laid over it after.
    SM_LIVE, SM_PX, SM_PZ = cart.var("seam_live"), cart.var("seam_px"), cart.var("seam_pz")
    SM_O = [cart.var(f"seam_o{i_}") for i_ in range(3)]
    SM_V = [cart.var(f"seam_v{i_}") for i_ in range(3)]
    SM_A = [cart.var(f"seam_a{i_}") for i_ in range(2)]          # yaw, pitch, x 65,536 (mod 1,024 x 65,536)
    SM_AV = [cart.var(f"seam_av{i_}") for i_ in range(2)]
    SM_T = [cart.var(f"seam_t{i_}") for i_ in range(3)]          # (this frame's wanted offset)
    SK_, SC_ = int(SEAM_W * SEAM_W * ONE), int(2 * SEAM_W * ONE)
    AMOD, AHALF = (1 << 26) - 1, 1 << 25
    sm_ = p.label("seam")
    if FILM:                                             # (not under his title film: the glass is an input to the fight)
        p.load(OLDF).emit(f"jz {sm_}_nf")
        p.set(SM_LIVE, 0).emit(f"jmp {sm_}_off")
        p.mark(f"{sm_}_nf")
    p.load(spec.CAM_X).load(PX).emit("sub").store(SM_T[0])
    p.load(spec.CAM_Y).load(F["py"]).emit("sub").store(SM_T[1])
    p.load(spec.CAM_Z).load(PZ).emit("sub").store(SM_T[2])
    # a cut: the first frame, or he was moved past SEAM_CUT in one
    p.load(SM_LIVE).emit(f"jz {sm_}_cut")
    p.load(PX).load(SM_PX).emit("sub", "abs").load(PZ).load(SM_PZ).emit("sub", "abs", "add")
    p.push(int(SEAM_CUT * ONE)).emit("swap", "lt", f"jz {sm_}_run")
    p.mark(f"{sm_}_cut")
    for i_ in range(3):
        p.load(SM_T[i_]).store(SM_O[i_]).set(SM_V[i_], 0)
    for i_, reg_ in enumerate((spec.CAM_YAW, spec.CAM_PITCH)):
        p.load(reg_).emit("shl 16").store(SM_A[i_]).set(SM_AV[i_], 0)
    p.set(SM_LIVE, 1).emit(f"jmp {sm_}_out")
    p.mark(f"{sm_}_run")

    # (C1, measured 2026-12-06: THE GLASS IS AN INPUT TO THE FIGHT, and a lens that trails changes what they see. Locked,
    #  planted, the body he had chosen sat at the glass's EDGE half the time -- where a body lurks -- and its side was
    #  never taken. So LOCKED the spring is stiff (SEAM_W_LOCK: there in four frames): the framing is the lock's own.)
    SMK, SMC = cart.var("seam_k"), cart.var("seam_c")
    p.push(SK_).store(SMK).push(SC_).store(SMC)
    p.load(LOCK).emit(f"jz {sm_}_soft")
    p.push(int(SEAM_W_LOCK * SEAM_W_LOCK * ONE)).store(SMK).push(int(2 * SEAM_W_LOCK * ONE)).store(SMC)
    p.mark(f"{sm_}_soft")

    def _spring(have, vel, err):
        err()                                                      # ( want - have )
        p.load(SMK).emit("mulq").load(vel).load(SMC).emit("mulq", "sub")
        p.load(vel).emit("add", "dup").store(vel)
        p.load(have).emit("add")

    for i_ in range(3):
        _spring(SM_O[i_], SM_V[i_], lambda i_=i_: p.load(SM_T[i_]).load(SM_O[i_]).emit("sub"))
        p.store(SM_O[i_])
    # drawn in: never farther out (along the floor) than it is wanted
    p.load(SM_T[0]).emit("dup", "mulq").load(SM_T[2]).emit("dup", "mulq", "add")
    p.load(SM_O[0]).emit("dup", "mulq").load(SM_O[2]).emit("dup", "mulq", "add", "lt", f"jz {sm_}_in")
    for i_ in (0, 2):
        p.load(SM_T[i_]).store(SM_O[i_]).set(SM_V[i_], 0)
    p.mark(f"{sm_}_in")
    for i_, reg_ in enumerate((spec.CAM_YAW, spec.CAM_PITCH)):
        _spring(SM_A[i_], SM_AV[i_], lambda i_=i_, reg_=reg_: (
            p.load(reg_).emit("shl 16").load(SM_A[i_]).emit("sub").push32(AHALF).emit("add").push32(AMOD).emit("and")
            .push32(AHALF).emit("sub")))
        p.push32(AMOD).emit("and").store(SM_A[i_])
    p.mark(f"{sm_}_out")
    p.load(PX).store(SM_PX).load(PZ).store(SM_PZ)
    p.load(SM_O[0]).load(PX).emit("add").store(spec.CAM_X)
    p.load(SM_O[1]).load(F["py"]).emit("add").store(spec.CAM_Y)
    p.load(SM_O[2]).load(PZ).emit("add").store(spec.CAM_Z)
    for i_, reg_ in enumerate((spec.CAM_YAW, spec.CAM_PITCH)):
        p.load(SM_A[i_]).push32(1 << 15).emit("add", "shr 16").push(1023).emit("and").store(reg_)
    p.mark(f"{sm_}_off")
# THE SHAKE: a landed blow jolts the lens side to side for its hitstop
sk = p.label("shake")
p.load(F["shake"]).emit(f"jz {sk}")
p.addi(F["shake"], -1)
p.load(F["shake"]).push(1).emit("and", f"jz {sk}_l")
p.load(spec.CAM_X).push(J).emit("add").store(spec.CAM_X).emit(f"jmp {sk}")
p.mark(f"{sk}_l")
p.load(spec.CAM_X).push(J).emit("sub").store(spec.CAM_X)
p.mark(sk)
if PALACE and os.environ.get("TND_THERE", "1") == "1":
    # THE LENS, NEARER (the player, 2026-12-01, of the THERE cart: "work on the lense"). Every mode's shot as it is --
    # its way, its lean, its tilt -- from seven tenths as far: the lens is brought in along its own line to his
    # chest, so he stands where he stood in the glass and is half again as large, and the lens is lower by the same
    # share. One number (THERE_IN); the modes' own distances are not touched.
    THERE_IN = int(0.70 * ONE)
    # (the player, of the first: "maybe a bit close for flips. i should be able to know extactly where im landing
    # even off the wall". OFF THE FLOOR THE LENS GOES BACK OUT to the mode's own shot -- the one that was made to
    # show where he comes down (P48, P64) -- by an eighth of the way a frame, and comes in again when he stands.)
    THK = cart.var("there_in")
    tk_ = p.label("therein")
    p.load(THK).emit(f"jz {tk_}_0", f"jmp {tk_}_1")
    p.mark(f"{tk_}_0")
    p.set(THK, THERE_IN)
    p.mark(f"{tk_}_1")
    p.push(THERE_IN).store(LS1)
    p.load(F["py"]).load(F["evf"]).emit("or", f"jz {tk_}")
    p.push(ONE).store(LS1)
    p.mark(tk_)
    p.load(LS1).load(THK).emit("sub", "shr 3").load(THK).emit("add").store(THK)
    for cam_, me_ in ((spec.CAM_X, PX), (spec.CAM_Z, PZ)):
        p.load(cam_).load(me_).emit("sub").load(THK).emit("mulq").load(me_).emit("add").store(cam_)
    p.load(F["py"]).load(GYC).emit("add").push(int(1.45 * ONE)).emit("add").store(LS0)
    p.load(spec.CAM_Y).load(LS0).emit("sub").load(THK).emit("mulq").load(LS0).emit("add").store(spec.CAM_Y)
if PALACE and os.environ.get("TND_FCAM") == "1":
    # AN EXPERIMENT, its own cart (TND_FCAM=1; the palace without it is the same bytes). The player, of the plate wall's
    # cameras (2026-12-01): "i dont like where the cameras are placed it should be cinemeatic and not be to hard to
    # work the base controls in thise views. I think it makes sense to have the cameras not just on the exits". Asked:
    # where -- "only around a fight"; how -- "low and behind you"; may it turn -- "turn now, plates later".
    # THE FIGHT'S CAMERA. Open ground is the follow lens, as it was. When he LOCKS, or a body that is up comes
    # within FC_IN of him, the lens goes over sixteen frames to a place that then STAYS: FC_D behind him on the line
    # from the body to him, FC_SH to his right, at his chest's height -- so the body is before him in the glass and
    # forward on the pad is still away from the lens. From there it only TURNS, to the middle of the two of them.
    # If he goes more than FC_FAR from it, comes within FC_NEAR, or gets round behind it, it takes a new place the
    # same way and goes there by an eighth a frame.
    # No body within FC_OUT for a second, and not locked: the follow lens comes back.
    FC_IN, FC_OUT, FC_FAR, FC_NEAR, FC_D, FC_SH, FC_UP, FC_TIP = 3.2, 5.0, 5.2, 1.7, 2.9, 0.9, 1.5, 8
    FCB, FTX, FTZ, FSX, FSZ, FYAW, FOUT, FND, FNX, FNZ = (cart.var("fcam_" + k_) for k_ in ("blend", "to_x", "to_z", "x", "z", "yaw", "out", "d2", "foe_x", "foe_z"))
    fc = p.label("fcam")
    p.push32(int(900 * ONE)).store(FND)
    for e_ in ENEMY:                                                       # the nearest body that is up
        fn_ = p.label("fcfoe")
        p.load(e_["st"]).push(1).emit("eq", f"jz {fn_}")
        p.load(int(e_["pos"])).load(PX).emit("sub", "dup", "mulq").load(int(e_["pos"]) + 1).load(PZ).emit("sub", "dup", "mulq", "add").store(W["k"])
        p.load(W["k"]).load(FND).emit("lt", f"jz {fn_}")
        p.load(W["k"]).store(FND).load(int(e_["pos"])).store(FNX).load(int(e_["pos"]) + 1).store(FNZ)
        p.mark(fn_)
    p.load(FND).push32(int(899 * ONE)).emit("lt", f"jz {fc}_off")          # (nobody up: the follow lens)
    p.load(FND).push32(int(FC_IN ** 2 * ONE)).emit("lt").load(LOCK).emit("or", f"jz {fc}_hold")
    p.set(FOUT, 0).emit(f"jmp {fc}_on")
    p.mark(f"{fc}_hold")                                                   # (not in reach now: it holds a second, within FC_OUT)
    p.load(FCB).emit(f"jz {fc}_off")
    p.load(FND).push32(int(FC_OUT ** 2 * ONE)).emit("lt", f"jz {fc}_off")
    p.load(FOUT).push(1).emit("add", "mini 255").store(FOUT)
    p.load(FOUT).push(60).emit("lt", f"jz {fc}_off")
    p.mark(f"{fc}_on")
    # its place: a new one when it comes up, or when he has gone too far from the one it has
    p.load(FCB).emit(f"jz {fc}_place")
    p.load(FTX).load(PX).emit("sub", "dup", "mulq").load(FTZ).load(PZ).emit("sub", "dup", "mulq", "add").store(W["k"])
    p.push32(int(FC_FAR ** 2 * ONE)).load(W["k"]).emit("lt")                     # too far from it...
    p.load(W["k"]).push32(int(FC_NEAR ** 2 * ONE)).emit("lt", "or")               # ...or come right up to it...
    # ...or gone round it: he is no longer before the lens (his place along the lens's own way, under half a unit)
    sin_of(p, cell=FYAW)
    p.push(0).emit("swap", "sub").load(PX).load(FSX).emit("sub", "mulq")
    sin_of(p, 256, cell=FYAW)
    p.load(PZ).load(FSZ).emit("sub", "mulq", "add").push(ONE // 2).emit("lt", "or", f"jz {fc}_kept")
    p.mark(f"{fc}_place")
    p.load(FNX).load(PX).emit("sub").store(W["qx"]).load(FNZ).load(PZ).emit("sub").store(W["qz"])
    p.load(F["brg"]).store(LS1).emit(f"call {L_YAW}")
    p.load(F["brg"]).store(W["c"]).load(LS1).store(F["brg"])
    sin_of(p, cell=W["c"])
    p.store(LS0)
    sin_of(p, 256, cell=W["c"])
    p.store(LS2)                                                           # (LS0 sin, LS2 cos of the way from him to the body)
    p.load(LS0).push(int(FC_D * ONE)).emit("mulq").load(LS2).push(int(FC_SH * ONE)).emit("mulq", "add").load(PX).emit("add").store(FTX)
    p.load(LS0).push(int(FC_SH * ONE)).emit("mulq").load(LS2).push(int(FC_D * ONE)).emit("mulq", "sub").load(PZ).emit("add").store(FTZ)
    p.load(FCB).emit(f"jz {fc}_snap", f"jmp {fc}_kept")
    p.mark(f"{fc}_snap")
    p.load(FTX).store(FSX).load(FTZ).store(FSZ)
    p.mark(f"{fc}_kept")
    p.load(FTX).load(FSX).emit("sub", "shr 3").load(FSX).emit("add").store(FSX)
    p.load(FTZ).load(FSZ).emit("sub", "shr 3").load(FSZ).emit("add").store(FSZ)
    # it turns to the middle of the two of them
    p.load(PX).load(FNX).emit("add", "shr 1").load(FSX).emit("sub").store(W["qx"])
    p.load(PZ).load(FNZ).emit("add", "shr 1").load(FSZ).emit("sub").store(W["qz"])
    p.load(F["brg"]).store(LS1).emit(f"call {L_YAW}")
    p.load(F["brg"]).store(W["c"]).load(LS1).store(F["brg"])
    p.load(FCB).emit(f"jz {fc}_ysnap")
    p.load(W["c"]).load(FYAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub", "shr 3")
    p.load(FYAW).emit("add").push(1023).emit("and").store(FYAW).emit(f"jmp {fc}_up")
    p.mark(f"{fc}_ysnap")
    p.load(W["c"]).store(FYAW)
    p.mark(f"{fc}_up")
    p.load(FCB).push(2).emit("add", "mini 32").store(FCB).emit(f"jmp {fc}_go")
    p.mark(f"{fc}_off")
    p.load(FCB).push(2).emit("sub", "maxi 0").store(FCB)
    p.mark(f"{fc}_go")
    p.load(FCB).emit(f"jz {fc}")
    for cam_, to_ in ((spec.CAM_X, FSX), (spec.CAM_Z, FSZ)):
        p.load(to_).load(cam_).emit("sub").load(FCB).emit("mul", "shr 5").load(cam_).emit("add").store(cam_)
    p.load(F["py"]).emit("shr 1").load(GYC).emit("add").push(int(FC_UP * ONE)).emit("add").load(spec.CAM_Y).emit("sub").load(FCB).emit("mul", "shr 5").load(spec.CAM_Y).emit("add").store(spec.CAM_Y)
    p.load(FYAW).load(spec.CAM_YAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    p.load(FCB).emit("mul", "shr 5").load(spec.CAM_YAW).emit("add").push(1023).emit("and").store(spec.CAM_YAW)
    p.push(FC_TIP).load(spec.CAM_PITCH).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    p.load(FCB).emit("mul", "shr 5").load(spec.CAM_PITCH).emit("add").push(1023).emit("and").store(spec.CAM_PITCH)
    p.mark(fc)
if PALACE and os.environ.get("TND_CCTV") == "1":
    # AN EXPERIMENT, its own cart (TND_CCTV=1; the palace without it is the same bytes). The player, 2026-12-01: "we
    # have the 3D be in open ground, but as players get close to the wall then its smoothly switches to them fighting
    # on a plate. Think surveillance cameras." THE CAMERA ON THE WALL, live (no plate yet: experiments/plates): within
    # CC_NEAR of a wall the lens leaves him over sixteen frames for a place that does not move -- CC_BACK from that
    # wall, CC_UP high, turned to him, tipped down; along the wall it stands on a grid of eight units, and goes from one
    # stand to the next by an eighth a frame. Past the wall's reach it comes back the same way. Only the lens: his
    # steering is his own.
    CC_NEAR, CC_BACK, CC_UP, CC_TIP = 3.0, 7.5, 3.6, 50
    # TND_PLATE: "bake" -- the plate wall's cameras, the room still listed (tools read it and draw the plates);
    # "use" -- the plates in the cart (TND_PLATES, an .npz of five), up when a camera is locked, the room not listed
    CC_PLATE = os.environ.get("TND_PLATE", "")
    PL_BACK, PL_UP, PL_TIP = 10.0, 4.4, 104
    if CC_PLATE:
        YPL, YPW, YPI = cart.var("plate_on"), cart.var("plate_wall"), cart.var("plate_i")
        # where each of the five cameras stands (x, z): found by experiments/plates/stands.py -- the plaza is not
        # an empty box, and a stand by rule can be inside a house
        _st = [tuple(float(v_) for v_ in q_.split(",")) for q_ in os.environ["TND_STANDS"].split(";")] if os.environ.get("TND_STANDS") \
            else [(x_, HALL_Z + HALL_U - PL_BACK) for x_ in (-16.0, -8.0, 0.0, 8.0, 16.0)]
        assert len(_st) == 5
        PL_STAND = cart.data(Table([int(round(c_ * ONE)) & 0xFFFFFFFF for q_ in _st for c_ in q_]), "plate_stands")
    if CC_PLATE == "use":
        _pl = np.load(os.environ["TND_PLATES"])["plates"]
        assert _pl.shape == (5, spec.BG_WORDS)
        PLATE_T = cart.cram(Table([int(w_) for w_ in _pl.reshape(-1)]), "palace_plates")
    CCB, CCU, CCV, CSX, CSZ, CSYAW = (cart.var("cctv_" + k_) for k_ in ("blend", "u", "v", "x", "z", "yaw"))
    print("cctv: the hall's half", HALL_U, "near past", HALL_U - CC_NEAR)
    cc = p.label("cctv")
    p.load(PZ).push32(int(HALL_Z * ONE)).emit("sub").store(CCU)
    p.push32(int(HALL_X * ONE)).load(PX).emit("sub").store(CCV)
    p.load(CCU).emit("abs").store(W["k"]).load(CCV).emit("abs").store(W["d2"])
    p.push32(int((HALL_U - CC_NEAR) * ONE)).load(W["k"]).emit("lt")
    p.push32(int((HALL_U - CC_NEAR) * ONE)).load(W["d2"]).emit("lt", "or", f"jz {cc}_far")
    # near a wall: where its camera stands (W bx, bz) and which way it looks (W c)
    p.load(W["d2"]).load(W["k"]).emit("lt", f"jz {cc}_v")                 # |v| < |u|: the wall is along u
    p.load(PX).push(4 * ONE).emit("add", "shr 19", "shl 19").store(W["bx"])
    p.push(0).load(CCU).emit("lt", f"jz {cc}_un")                          # u > 0
    p.push32(int((HALL_Z + HALL_U - CC_BACK) * ONE)).store(W["bz"]).set(W["c"], 0).emit(f"jmp {cc}_t")
    p.mark(f"{cc}_un")
    p.push32(int((HALL_Z - HALL_U + CC_BACK) * ONE)).store(W["bz"]).set(W["c"], 512).emit(f"jmp {cc}_t")
    p.mark(f"{cc}_v")
    p.load(PZ).push(4 * ONE).emit("add", "shr 19", "shl 19").store(W["bz"])
    p.push(0).load(CCV).emit("lt", f"jz {cc}_vn")                          # v > 0: x is less
    p.push32(int((HALL_X - HALL_U + CC_BACK) * ONE)).store(W["bx"]).set(W["c"], 256).emit(f"jmp {cc}_t")
    p.mark(f"{cc}_vn")
    p.push32(int((HALL_X + HALL_U - CC_BACK) * ONE)).store(W["bx"]).set(W["c"], 768)
    p.mark(f"{cc}_t")
    if CC_PLATE:
        # THE PLATE'S WALL (the +u one): its cameras do not pan -- a plate is one place and one way. Five stands,
        # eight units apart, PL_BACK from the wall and PL_UP high, square to it. (W k: 1 on this wall.)
        pw_ = p.label("platewall")
        p.set(YPW, 0)
        p.load(W["c"]).emit(f"jz {pw_}_u", f"jmp {pw_}_pan")                 # (facing +z: the wall at u > 0)
        p.mark(f"{pw_}_u")
        p.load(W["bx"]).emit(f"mini {16 * ONE}", f"maxi {-16 * ONE}", "shr 19").push(2).emit("add").store(YPI)
        p.load(YPI).emit("shl 1").push(int(PL_STAND)).emit("add").store(LS0)
        p.load(LS0).emit("loadi").store(W["bx"]).load(LS0).push(1).emit("add", "loadi").store(W["bz"])    # (the stand, from its table)
        p.set(YPW, 1).emit(f"jmp {pw_}")
        p.mark(f"{pw_}_pan")
    # (it PANS: from its stand it looks at him, not square at the wall)
    p.load(PX).load(W["bx"]).emit("sub").store(W["qx"]).load(PZ).load(W["bz"]).emit("sub").store(W["qz"])
    p.load(F["brg"]).store(LS1).emit(f"call {L_YAW}")
    p.load(F["brg"]).store(W["c"]).load(LS1).store(F["brg"])
    if CC_PLATE:
        p.mark(pw_)
    p.load(CCB).emit(f"jz {cc}_snap")                                      # (already up: go to the stand by an eighth)
    p.load(W["bx"]).load(CSX).emit("sub", "shr 3").load(CSX).emit("add").store(CSX)
    p.load(W["bz"]).load(CSZ).emit("sub", "shr 3").load(CSZ).emit("add").store(CSZ)
    p.load(W["c"]).load(CSYAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub", "shr 3")
    p.load(CSYAW).emit("add").push(1023).emit("and").store(CSYAW).emit(f"jmp {cc}_up")
    p.mark(f"{cc}_snap")
    p.load(W["bx"]).store(CSX).load(W["bz"]).store(CSZ).load(W["c"]).store(CSYAW)
    p.mark(f"{cc}_up")
    p.load(CCB).push(2).emit("add", "mini 32").store(CCB).emit(f"jmp {cc}_go")
    p.mark(f"{cc}_far")
    p.load(CCB).push(2).emit("sub", "maxi 0").store(CCB)
    p.mark(f"{cc}_go")
    if CC_PLATE:
        p.set(YPL, 0)
        if CC_PLATE == "use":
            p.set(spec.BG_SRC, 0)
    p.load(CCB).emit(f"jz {cc}")
    for cam_, to_ in ((spec.CAM_X, CSX), (spec.CAM_Z, CSZ)):
        p.load(to_).load(cam_).emit("sub").load(CCB).emit("mul", "shr 5").load(cam_).emit("add").store(cam_)
    p.push(int(CC_UP * ONE)).store(LS0).push(CC_TIP).store(LS2)
    if CC_PLATE:                                                           # (the plate wall's cameras hang higher, look steeper)
        ph_ = p.label("plateup")
        p.load(YPW).emit(f"jz {ph_}")
        p.push(int(PL_UP * ONE)).store(LS0).push(PL_TIP).store(LS2)
        p.mark(ph_)
    p.load(GYC).load(LS0).emit("add").load(spec.CAM_Y).emit("sub").load(CCB).emit("mul", "shr 5").load(spec.CAM_Y).emit("add").store(spec.CAM_Y)
    p.load(CSYAW).load(spec.CAM_YAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    p.load(CCB).emit("mul", "shr 5").load(spec.CAM_YAW).emit("add").push(1023).emit("and").store(spec.CAM_YAW)
    p.load(LS2).load(spec.CAM_PITCH).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    p.load(CCB).emit("mul", "shr 5").load(spec.CAM_PITCH).emit("add").push(1023).emit("and").store(spec.CAM_PITCH)
    if CC_PLATE:
        # LOCKED: the lens all the way over and within a hair of its stand -- then it IS the stand, to the bit (the
        # plate was drawn from exactly there), and the plate goes up in place of the room.
        lk_ = p.label("platelock")
        p.load(YPW).emit(f"jz {lk_}")
        p.load(CCB).push(32).emit("eq", f"jz {lk_}")
        p.load(CSX).load(W["bx"]).emit("sub", "abs").push(64).emit("swap", "lt", f"jz {lk_}_c", f"jmp {lk_}")   # (not yet there)
        p.mark(f"{lk_}_c")
        p.load(CSZ).load(W["bz"]).emit("sub", "abs").push(64).emit("swap", "lt", f"jz {lk_}_d", f"jmp {lk_}")
        p.mark(f"{lk_}_d")
        p.load(W["bx"]).emit("dup").store(CSX).store(spec.CAM_X).load(W["bz"]).emit("dup").store(CSZ).store(spec.CAM_Z)
        p.push(int(PL_UP * ONE)).store(spec.CAM_Y).set(spec.CAM_YAW, 0).set(CSYAW, 0).set(spec.CAM_PITCH, PL_TIP).set(YPL, 1)
        if CC_PLATE == "use":
            p.load(YPI).push(spec.BG_WORDS).emit("mul").push32(int(PLATE_T)).emit("add").store(spec.BG_SRC)
        p.mark(lk_)
    p.mark(cc)
# ASCENSION R2: THE EXECUTION'S LENS. The gun down on a body that lies, in the run, the gun up: the lens comes behind
# him on the line to it, over his right shoulder and above, LOOKING DOWN AT IT -- his body, his gun, its laser and
# the body that lies in one shot -- by a share that comes in over 8 frames and goes over 32 (CCTV's own blend, by
# 32nds), so it arrives and leaves without a cut.
xl_ = p.label("execlens")
# (S1, the player: "the camera needs to be smoothed a bit on that execution shot its to snappy at times" -- on his
#  tape 20261202-211059 it turned up to 72 degrees in a frame, the body and his aim the same: what it wanted was
#  reckoned afresh each frame and taken whole. Now what it wants is a STAND of its own (ESX, ESZ, ESY, ESA, ESP),
#  begun where the lens already is, eased an eighth of the way a frame and turned 10/1024 a frame at most; and
#  the share comes in over 16 frames, not 8)
ESX, ESZ, ESY, ESA, ESP = (cart.var("exec_stand_" + k_) for k_ in ("x", "z", "y", "yaw", "pitch"))
p.load(YEX).load(DRAW).emit("and").load(F["sty"]).push(1).emit("eq", "and", f"jz {xl_}_o")
p.load(EXW).emit(f"jz {xl_}_b", f"jmp {xl_}_i")
p.mark(f"{xl_}_b")                                                        # (begun: from where the lens is)
for c_, r_ in ((ESX, spec.CAM_X), (ESZ, spec.CAM_Z), (ESY, spec.CAM_Y), (ESA, spec.CAM_YAW), (ESP, spec.CAM_PITCH)):
    p.load(r_).store(c_)
p.mark(f"{xl_}_i")
p.load(EXW).push(2).emit("add", "mini 32").store(EXW).emit(f"jmp {xl_}_g")
p.mark(f"{xl_}_o")
p.load(EXW).push(1).emit("sub", "maxi 0").store(EXW)
p.mark(f"{xl_}_g")
p.load(EXW).emit(f"jz {xl_}")
_xk = (F["brg"], W["x"], W["z"], W["qx"], W["qz"], W["bx"], W["bz"])
_xs = [cart.var(f"exec_keep{i_}") for i_ in range(len(_xk))]
for a_, b_ in zip(_xk, _xs):
    p.load(a_).store(b_)
# where the lens wants to stand: EX_D behind him on the way to it, EX_SH to his right, EX_UP over his feet
sin_of(p, cell=YADH)
p.push(int(EX_D * ONE)).emit("mulq").load(PX).emit("add")
sin_of(p, 256, cell=YADH)
p.push(int(EX_SH * ONE)).emit("mulq", "add").store(W["bx"])
sin_of(p, 256, cell=YADH)
p.push(int(EX_D * ONE)).emit("mulq").load(PZ).emit("swap", "sub")
sin_of(p, 512, cell=YADH)
p.push(int(EX_SH * ONE)).emit("mulq", "sub").store(W["bz"])
# ...looking at it: the way, and how far down
p.load(EXX).load(W["bx"]).emit("sub").store(W["qx"]).load(EXZ).load(W["bz"]).emit("sub").store(W["qz"])
for q_ in (W["qx"], W["qz"]):
    p.load(q_).emit("abs")
p.emit("over", "over", "lt", f"jz {xl_}_m")
p.emit("swap")
p.mark(f"{xl_}_m")
p.push(int(0.375 * ONE)).emit("mulq", "add", "maxi 49152").store(DVD)
p.push(int((EX_UP - 0.3) * ONE)).store(DVR).emit(f"call {L_QDIV}")
p.load(DVQ).push(163).emit("mul", "shr 16", "mini 200").store(W["z"])              # the pitch, down
p.emit(f"call {L_YAW}")                                                            # the yaw: f_brg
# its stand, eased toward what it wants: place and height an eighth a frame; yaw and pitch an eighth, 10 at most
for st_, to_ in ((ESX, W["bx"]), (ESZ, W["bz"])):
    p.load(to_).load(st_).emit("sub", "shr 3").load(st_).emit("add").store(st_)
p.load(F["py"]).load(PGH).emit("add").push(int(EX_UP * ONE)).emit("add").load(ESY).emit("sub", "shr 3").load(ESY).emit("add").store(ESY)
for st_, to_ in ((ESA, F["brg"]), (ESP, W["z"])):
    p.load(to_).load(st_).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    p.emit("shr 3", "mini 10", "maxi -10").load(st_).emit("add").push(1023).emit("and").store(st_)
# the blend, by EXW/32: place, height, yaw, pitch -- toward the stand
for cam_, to_ in ((spec.CAM_X, ESX), (spec.CAM_Z, ESZ), (spec.CAM_Y, ESY)):
    p.load(to_).load(cam_).emit("sub").load(EXW).emit("mul", "shr 5").load(cam_).emit("add").store(cam_)
for cam_, to_ in ((spec.CAM_YAW, ESA), (spec.CAM_PITCH, ESP)):
    p.load(to_).load(cam_).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    p.load(EXW).emit("mul", "shr 5").load(cam_).emit("add").push(1023).emit("and").store(cam_)
for a_, b_ in zip(_xk, _xs):
    p.load(b_).store(a_)
p.mark(xl_)
sin_of(p, cell=spec.CAM_PITCH)                    # P12: the cull's pitch
p.store(VPS)
sin_of(p, 256, cell=spec.CAM_PITCH)
p.store(VPC)

# ---- P3: the demons' minds -- slow to walk, slow to turn, slow to commit ----
# tear.py:3235-3290, in integers. They turn toward you at a BOUNDED rate
# (0.034 rad a frame: a full turn takes three seconds, so a flank is
# real), walk along their OWN facing rather than at you (a slow turner
# drifts wide -- the gap you move through), and swing only from inside a
# 0.46 rad cone, every 74 frames, cross and lead hook alternating. Angles
# without atan2: the side you are on is the sign of facing x offset, and
# the cone is cross^2 < tan^2(0.46) dot^2, dot > 0.
DTURN = int(round(0.034 * 1024 / (2 * np.pi) * 256))  # heading is yaw << 8
DWALK = int(0.028 * ONE)       # P16: was 0.020. Still slower than his 0.032, so
                               # distance is still his to make -- but a ring
                               # 7.8 out is under four seconds away, not five
DREACH2 = int(1.5 ** 2 * ONE)  # closer than 1.5 they stop and square up
DCONE = int(np.tan(0.46) ** 2 * ONE)
CONE_OUT = int(np.tan(0.60) ** 2 * ONE)            # tear.py ENEMY_CONE_EXIT
# (DREST = 54, defined with P18's constants: the camera reads it first)
                               # P16: was 74. Squared up and in reach, it
                               # swings in under a second; the last 24 frames
                               # of the wait are TOLD (L_TELE, amber)
DTEMP = {k: cart.var("dt_" + k) for k in
         ("ty", "fx", "fz", "dx", "dz", "cr", "dot", "s", "c")}


# ---- P18: ATTACK TOKENS -- "keep the enemies on screen the ones about to
# attack". A demon's wait may cross into its tell (its last 30 frames, the
# amber) only holding one of TOKENS, and only ON SCREEN; held, it waits at
# the threshold, squared up, until both are true. TOKC counts the tokens
# held now: every demon swinging or already told.
p.set(TOKC, 0)
for d in range(0 if PALACE else 3):   # (ASCENSION A4: in the palace the archive's three are gone, st 4, every frame -- the body is nothing)
    nx = p.label("tok")
    p.load(dslot(d, "st")).push(1).emit("eq")
    p.load(dslot(d, "st")).emit(f"jz {nx}_w")
    p.emit(f"jmp {nx}_c")
    p.mark(f"{nx}_w")
    p.push(DREST - 31).load(dslot(d, "ai")).emit("lt", "or")
    p.mark(f"{nx}_c")
    p.load(TOKC).emit("add").store(TOKC)
# ---- the wave: each demon's mind, on a copy of its slot ----------------------
for d in range(3):
    p.push(int(DS) + d * NF).store(CP["src"]).push(int(CUR)).store(CP["dst"])
    p.push(NF).store(CP["n"]).emit(f"call {L_COPY}")
    p.set(F["dmi"], d + 1)                       # (P11: the aim gun asks who)
    p.emit(f"call {L_DMIND}")
    p.push(int(CUR)).store(CP["src"]).push(int(DS) + d * NF).store(CP["dst"])
    p.push(NF).store(CP["n"]).emit(f"call {L_COPY}")
# P19: THE LEASH. A demon slides along a wall toward him, which takes it
# round one corner and no further: lost in the streets it would stand at
# a wall for ever. One that is neither in his node nor a node his streets
# reach, and is not on screen, is placed again where a fresh one would be
# (SPN), keeping everything but where it stands. Behind the walls, a demon
# is wherever the fight needs it.
city_node(p, PX, PZ)
p.load(CT["n"]).store(CT["n1"]).load(CT["w"]).store(CT["w1"])
_yc = len(P_GAME._out)
for d in range(3):
    ls = p.label("leash")
    p.load(CT["n1"]).push(0).emit("lt", f"jz {ls}_p", f"jmp {ls}")     # he is off the map
    p.mark(f"{ls}_p")
    p.load(dslot(d, "st")).push(4).emit("eq", f"jz {ls}_a", f"jmp {ls}")   # gone
    p.mark(f"{ls}_a")
    city_node(p, dslot(d, "x"), dslot(d, "z"))
    p.load(CT["n"]).load(CT["n1"]).emit("sub", "dup").store(CT["k"])
    p.emit(f"jz {ls}")                                                 # his node
    for k_, df in enumerate((CS + 1, CS - 1, -CS + 1, -CS - 1)):   # (a plaza's
        p.load(CT["k"]).push(df).emit("eq", f"jz {ls}_q{k_}")      # far corner:
        p.load(CT["w"]).push(0xAA).emit("and", f"jz {ls}_q{k_}")   # both
        p.load(CT["w1"]).push(0xAA).emit("and", f"jz {ls}_q{k_}")  # in it)
        p.emit(f"jmp {ls}")
        p.mark(f"{ls}_q{k_}")
    for k in range(4):
        p.load(CT["k"]).push(CSTEP[k]).emit("eq", f"jz {ls}_k{k}")
        p.load(CT["w1"]).emit(f"shr {2 * k}").push(3).emit("and", f"jz {ls}_k{k}")
        p.emit(f"jmp {ls}")                                            # a street away
        p.mark(f"{ls}_k{k}")
    for cell, cam in (("x", spec.CAM_X), ("z", spec.CAM_Z)):      # in the fog:
        p.load(dslot(d, cell)).load(cam).emit("sub", "dup")       # unseen (and
        p.push(0).emit("lt", f"jz {ls}_{cell}p")                  # before the
        p.push(0).emit("swap", "sub")                             # squares can
        p.mark(f"{ls}_{cell}p")                                   # overflow)
        p.push(LEASH_FOG).emit("swap", "lt", f"jz {ls}_{cell}n", f"jmp {ls}_off")
        p.mark(f"{ls}_{cell}n")
    sin_of(p, cell=CY)                                    # on screen? (the
    p.load(dslot(d, "x")).load(spec.CAM_X).emit("sub", "mulq")   # tokens' test:
    p.push(0).emit("swap", "sub")                         # dot > 0, cross^2 <
    sin_of(p, 256, cell=CY)                               # tan^2 dot^2)
    p.load(dslot(d, "z")).load(spec.CAM_Z).emit("sub", "mulq", "add").emit("dup").store(W["dc"])
    p.push(0).emit("swap", "lt", f"jz {ls}_off")
    sin_of(p, 256, cell=CY)
    p.load(dslot(d, "x")).load(spec.CAM_X).emit("sub", "mulq")
    sin_of(p, cell=CY)
    p.load(dslot(d, "z")).load(spec.CAM_Z).emit("sub", "mulq", "add", "dup", "mulq")
    p.load(W["dc"]).emit("dup", "mulq").push(ONSCREEN_TAN2).emit("mulq", "lt", f"jz {ls}_off")
    p.emit(f"jmp {ls}")
    p.mark(f"{ls}_off")
    p.load(SPN).push(1 << d).emit("or").store(SPN)
    p.mark(ls)
del P_GAME._out[_yc:]
# ---- P20b: THE SWARM, each frame (its constants with the demons' slots) -----
L_ISP = [p.label(f"isp{k}") for k in range(4)]   # place one two streets on
ICX, ICZ, IWK, IKILL = (cart.var(k) for k in ("imp_cx", "imp_cz", "imp_wake", "imp_kill"))
ims = p.label("imps")
p.set(IKILL, 0).set(IWK, 0)
p.load(CT["n1"]).push(0).emit("lt", f"jz {ims}_on", f"jmp {ims}_end")   # (off the map)
p.mark(f"{ims}_on")
p.load(CT["n1"]).emit("shr 4", f"shl {TSH}").push32(int(OYA * ONE)).emit("swap", "sub").store(ICX)
p.load(CT["n1"]).push(CS - 1).emit("and", f"shl {TSH}").push32(int(OXA * ONE))
p.emit("sub").store(ICZ)
p.load(WOKE).emit(f"jz {ims}_w")                       # awake, and his district
p.load(CT["w1"]).emit("shr 23").push(15).emit("and").load(LVL).emit("eq").store(IWK)
p.mark(f"{ims}_w")
for i in range(N_IMP):
    e = p.label("imp")
    p.load(imp(i, "st")).emit(f"jz {e}_none")
    p.load(imp(i, "st")).push(2).emit("eq", f"jz {e}_up")
    # FALLING: down, then gone
    p.addi(imp(i, "t"), 1)
    p.load(imp(i, "t")).push(IMP_FALL).emit("lt", f"jz {e}_gone", f"jmp {e}")
    p.mark(f"{e}_gone")
    p.set(imp(i, "st"), 0).emit(f"jmp {e}")
    # NONE: one comes out of the haze -- while the district is awake and his,
    # four at first and one more a district, one every eight frames
    p.mark(f"{e}_none")
    p.load(IWK).emit(f"jz {e}")
    p.push(i).load(LVL).load(IMP_BASE).emit("add", "lt", f"jz {e}")
    p.load(spec.REG_FRAME).push(7).emit("and").push(i).emit("eq", f"jz {e}")
    p.emit(f"call {L_ISP[i % 4]}")
    for c, w in (("x", "bx"), ("ox", "bx"), ("z", "bz"), ("oz", "bz")):
        p.load(W[w]).store(imp(i, c))
    p.set(imp(i, "st"), 1).set(imp(i, "t"), IMP_CD // 2 + 3 * i).emit(f"jmp {e}")
    # UP
    p.mark(f"{e}_up")
    p.load(IWK).emit(f"jz {e}_drop")                  # the district fell: so do they
    # struck? any live blow: a fist through it, or a shot down its line
    p.load(IACT).emit(f"jz {e}_nh")
    p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {e}_fist")
    sin_of(p, cell=HEAD)
    p.store(W["s"])
    sin_of(p, 256, cell=HEAD)
    p.store(W["c"])                                   # fwd = (-s, c)
    p.load(imp(i, "x")).load(PX).emit("sub").store(W["qx"])
    p.load(imp(i, "z")).load(PZ).emit("sub").store(W["qz"])
    p.load(W["qz"]).load(W["c"]).emit("mulq").load(W["qx"]).load(W["s"]).emit("mulq", "sub")
    p.emit("dup").push(0).emit("swap", "lt", f"jz {e}_gn")            # ahead: 0 < along
    p.push32(int(13 * ONE)).emit("lt", f"jz {e}_nh")                  # ...< 13
    p.load(W["qx"]).load(W["c"]).emit("mulq").load(W["qz"]).load(W["s"]).emit("mulq", "add")
    p.emit("dup", "mulq").push(int(0.7 ** 2 * ONE)).emit("lt", f"jz {e}_nh", f"jmp {e}_kill")
    p.mark(f"{e}_gn")
    p.emit("drop", f"jmp {e}_nh")
    p.mark(f"{e}_fist")
    for a, c in ((F["fx"], imp(i, "x")), (F["fz"], imp(i, "z"))):
        p.load(a).load(c).emit("sub", "dup", "mulq")
    p.load(F["fy"]).push(int(0.9 * IMP_SCALE * ONE)).emit("sub", "dup", "mulq", "add", "add")
    p.push(IMP_REACH2).emit("lt", f"jz {e}_nh")
    p.mark(f"{e}_kill")                               # it falls: style, a spark
    p.load(SY["pts"]).push(IMP_STYLE * 16).emit("add").store(SY["pts"])
    p.set(SY["idle"], 0).set(IKILL, 1)
    p.load(imp(i, "x")).store(int(SPK)).push(int(0.8 * ONE)).store(int(SPK) + 1)
    p.load(imp(i, "z")).store(int(SPK) + 2).set(int(SPK) + 3, SPARK_FOR)
    p.mark(f"{e}_drop")
    p.set(imp(i, "st"), 2).set(imp(i, "t"), 0).emit(f"jmp {e}")
    p.mark(f"{e}_nh")
    # too far (lost in the streets, or left behind): gone, to come again
    for a, c in ((PX, imp(i, "x")), (PZ, imp(i, "z"))):
        p.load(a).load(c).emit("sub", "dup").push(0).emit("lt", f"jz {e}_a{a}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{e}_a{a}")
        p.push32(int((FOG_FULL + 4) * ONE)).emit("swap", "lt", f"jz {e}_n{a}")
        p.set(imp(i, "st"), 0).emit(f"jmp {e}")
        p.mark(f"{e}_n{a}")
    p.load(PX).load(imp(i, "x")).emit("sub", "dup", "mulq")
    p.load(PZ).load(imp(i, "z")).emit("sub", "dup", "mulq", "add").store(W["d2"])
    # it turns, every fourth frame: far off, to the middle of his junction
    # (so it comes down the streets, not into their walls); near, to its
    # place in the ring round him
    p.load(spec.REG_FRAME).push(3).emit("and").push(i & 3).emit("eq", f"jz {e}_ft")
    p.load(W["d2"]).push(IMP_HOME2).emit("lt", f"jz {e}_far")
    # (the ring is the CAMERA's: its places spread across the front and the
    # sides of the shot, never between the lens and him -- a crowd in view)
    sin_of(p, IMP_SPREAD[i], cell=CY)
    p.push(int(IMP_RING * ONE)).emit("mulq").load(PX).emit("swap", "sub").store(W["qx"])
    sin_of(p, IMP_SPREAD[i] + 256, cell=CY)
    p.push(int(IMP_RING * ONE)).emit("mulq").load(PZ).emit("add").store(W["qz"])
    p.emit(f"jmp {e}_aim")
    p.mark(f"{e}_far")
    p.load(ICX).store(W["qx"]).load(ICZ).store(W["qz"])
    p.mark(f"{e}_aim")
    p.load(W["qx"]).load(imp(i, "x")).emit("sub").store(W["qx"])
    p.load(W["qz"]).load(imp(i, "z")).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).store(imp(i, "yaw"))
    p.mark(f"{e}_ft")
    # its claws
    p.load(imp(i, "t")).emit(f"jz {e}_c")
    p.addi(imp(i, "t"), -1).emit(f"jmp {e}_mv")
    p.mark(f"{e}_c")
    p.load(W["d2"]).push(IMP_CLAW2).emit("lt", f"jz {e}_mv")
    p.set(imp(i, "t"), IMP_CD + 5 * i)
    p.load(F["evf"]).load(F["dead"]).emit("or", f"jz {e}_hy", f"jmp {e}_mv")   # (a dodge:
    p.mark(f"{e}_hy")                                                          # untouched)
    p.push(int(0.3 * ONE)).load(F["py"]).emit("lt", f"jz {e}_hit", f"jmp {e}_mv")
    p.mark(f"{e}_hit")
    p.load(PHP).push(IMP_DMG).emit("sub").store(PHP)
    p.load(F["shake"]).push(3).emit("lt", f"jz {e}_sk")
    p.set(F["shake"], 3)
    p.mark(f"{e}_sk")
    p.push(0).load(PHP).emit("lt", f"jz {e}_dn", f"jmp {e}_mv")
    p.mark(f"{e}_dn")                                 # he is down (C's own end)
    p.set(F["dead"], 1).set(ANIM, 4).set(F["hs"], 0)
    p.addi(int(CARDV) + 1, 1)
    p.load(CARDF).push(2).emit("or").store(CARDF)
    p.load(SY["pts"]).emit("shr 4").load(SY["best"]).emit("lt", f"jz {e}_bb", f"jmp {e}_mv")
    p.mark(f"{e}_bb")
    p.load(SY["pts"]).emit("shr 4").store(SY["best"])
    # and it lurches on, unless it is on him; the street slides it
    p.mark(f"{e}_mv")
    p.load(W["d2"]).push(IMP_NEAR2).emit("lt", f"jz {e}_go", f"jmp {e}")
    p.mark(f"{e}_go")
    p.load(imp(i, "x")).store(imp(i, "ox")).load(imp(i, "z")).store(imp(i, "oz"))
    sin_of(p, cell=imp(i, "yaw"))
    p.push(IMP_SPD).emit("mulq").load(imp(i, "x")).emit("swap", "sub").store(imp(i, "x"))
    sin_of(p, 256, cell=imp(i, "yaw"))
    p.push(IMP_SPD).emit("mulq").load(imp(i, "z")).emit("add").store(imp(i, "z"))
    keep_in_arena(imp(i, "x"), imp(i, "z"), imp(i, "ox"), imp(i, "oz"))
    p.mark(e)
p.load(IKILL).push(1).emit("eq", f"jz {ims}_end")   # one blow's sound for all it felled
p.set(W["head"], 0)
sound_blow(W["head"])
p.mark(f"{ims}_end")
# P16: THE FIGHT DOES NOT STOP. The wave came back only when all three
# were gone, so every wave ended on the same two seconds of nothing -- 18%
# of the tape's fight had no demon alive, and every rank the player lost
# was lost to idle decay in that wait. A demon that is gone is replaced
# at once, alone, at its own place on the ring (one slot a frame: the
# mover carries one request; the lowest gone slot first). All three gone
# together -- the retry, the quit -- still come back together, in the one
# request, as they always did. f_wave counts arrivals: a ring, or a demon.
# P18: THE HORDE (frontier 19's first use of the room). A district holds
# RES demons beyond the three on the street; each one that falls is
# replaced from it until it is empty. The last of a district falls in slow
# motion; CLEAR_FOR frames later the next district comes, HSTEP bigger.
# "Fight through hundreds": three are real at any moment.
def here(away):
    """-> away unless he stands in the district being fought (LVL): a
    horde comes only where it lives"""
    h_ = p.label("here")
    p.load(WOKE).emit(f"jz {away}")                  # (asleep in its plaza)
    city_node(p, PX, PZ)
    p.load(CT["n"]).push(0).emit("lt", f"jz {h_}", f"jmp {away}")
    p.mark(h_)
    p.load(CT["w"]).emit("shr 23").push(15).emit("and").load(LVL).emit("eq")
    p.emit(f"jz {away}")


nw = p.label("nowave")
lv_ = p.label("last")
p.load(RES).emit(f"jz {lv_}_z", f"jmp {lv_}")          # the district's last:
p.mark(f"{lv_}_z")
p.load(CLR).emit(f"jz {lv_}_c", f"jmp {lv_}")
p.mark(f"{lv_}_c")
for d in range(3):
    p.load(dslot(d, "st")).push(3).emit("lt")
p.emit("or", "or", f"jz {lv_}_s", f"jmp {lv_}")
p.mark(f"{lv_}_s")
p.set(F["slow"], SLOW_LAUNCH).set(CLR, 1)              # ...falls in slow motion
p.mark(lv_)
p.load(spec.OVL_GO).emit(f"jz {nw}_go", f"jmp {nw}")   # (not on a frame that pages a scene
p.mark(f"{nw}_go")                                      # in: its handshake has the mover)
for d in range(3):
    p.load(dslot(d, "st")).push(4).emit("eq")
p.emit("and", "and", f"jz {nw}_one")
p.load(RES).emit(f"jz {nw}_clr", f"jmp {nw}_ring")     # all gone, none left: CLEARED
p.mark(f"{nw}_clr")
p.addi(CLR, 1)
p.push(CLEAR_FOR).load(CLR).emit("lt", f"jz {nw}")     # (the beat, then the next)
p.addi(LVL, 1).set(CLR, 0).set(WOKE, 0)
p.load(LVL).push(HSTEP).emit("mul").push(HORDE0).emit("add").store(RES)
# P19: THE GATE OPENS -- gate LVL, into the district now owed -- and the
# next horde waits for him there
p.load(LVL).push(NDIST).emit("lt", f"jz {nw}")
for half in (0, 2):
    p.load(LVL).push(GT_N).emit("mul").push(int(GATE_T) - GT_N + half).emit("add")
    p.emit("dup", "loadi").push(int(CMAP)).emit("add", "dup", "loadi")   # [e, a, w]
    p.emit("swap").store(CT["k"])                                        # [e, w]
    p.emit("swap").push(1).emit("add", "loadi", "or")                    # [w | bit]
    p.load(CT["k"]).emit("storei")
p.emit(f"jmp {nw}")
p.mark(f"{nw}_ring")
here(f"{nw}")
p.load(RES).push(3).emit("sub", "dup").push(0).emit("lt", f"jz {nw}_rp")
p.emit("drop").push(0)
p.mark(f"{nw}_rp")
p.store(RES)
p.set(spec.DMA_SRC, int(SPAWN)).set(spec.DMA_DST, int(DS)).set(spec.DMA_LEN, 3 * NF)
p.set(SPN, 7)                                          # (placed next frame)
p.emit(f"jmp {nw}_all")
p.mark(f"{nw}_one")
p.load(RES).emit(f"jz {nw}")                           # the reserve is spent
here(f"{nw}")
for d in range(3):
    p.load(dslot(d, "st")).push(4).emit("eq", f"jz {nw}_{d}")
    p.set(spec.DMA_SRC, int(SPAWN) + d * NF).set(spec.DMA_DST, int(DS) + d * NF)
    p.load(SPN).push(1 << d).emit("or").store(SPN)
    p.emit(f"jmp {nw}_send")
    p.mark(f"{nw}_{d}")
p.emit(f"jmp {nw}")
p.mark(f"{nw}_send")
p.addi(RES, -1)                                        # (one from the reserve)
p.set(spec.DMA_LEN, NF)
p.mark(f"{nw}_all")
p.set(spec.DMA_GO, 1)
p.addi(F["wave"], 1)
p.mark(nw)


# ---- the shove: bodies do not pass through bodies -------------------------
# tear.py weights it by mass (0.85 + 0.55 bulk); he is 1. Inside 0.9
# units apart each pair is pushed apart along the line between them, an
# eighth of that line a frame, shared by mass.
SHOVE2 = int(0.9 ** 2 * ONE)
SH = {k: cart.var("sh_" + k) for k in ("dx", "dz")}


L_SHV = p.label("shv")
SV = {k: cart.var("sv_" + k) for k in ("a", "b", "wa", "wb")}


def shove(ax, az, bx, bz, ma, mb):
    """(through pointers: a's x then z, b's x then z)"""
    assert int(az) == int(ax) + 1 and int(bz) == int(bx) + 1
    p.push(int(ax)).store(SV["a"]).push(int(bx)).store(SV["b"])
    p.push(int(round(ONE / 8 * mb / (ma + mb)))).store(SV["wa"])  # the lighter
    p.push(int(round(ONE / 8 * ma / (ma + mb)))).store(SV["wb"])  # moves more
    p.emit(f"call {L_SHV}")


def _shv_sub():
    def at(ptr, k):
        p.load(SV[ptr])
        if k:
            p.push(k).emit("add")
    sk = p.label("shv")
    p.mark(L_SHV)
    for k, d in ((0, "dx"), (1, "dz")):
        at("b", k); p.emit("loadi"); at("a", k); p.emit("loadi", "sub"); p.store(SH[d])
    p.load(SH["dx"]).load(SH["dx"]).emit("mulq")
    p.load(SH["dz"]).load(SH["dz"]).emit("mulq", "add")
    p.push(SHOVE2).emit("lt", f"jz {sk}")
    for ptr, w, sgn in (("a", "wa", "sub"), ("b", "wb", "add")):
        for k, d in ((0, "dx"), (1, "dz")):
            at(ptr, k); p.emit("loadi").load(SH[d]).load(SV[w]).emit("mulq", sgn)
            at(ptr, k); p.emit("storei")
    p.push(1).emit("ret")           # P15: ...and says so (1: they touched)
    p.mark(sk)
    p.push(0).emit("ret")


def if_standing(ds, body):
    """body() only while every demon in ds is up (st < 3): the fallen and
    the gone neither shove nor are shoved"""
    skip = p.label("up")
    for d in ds:
        p.load(dslot(d, "st")).push(3).emit("lt", f"jz {skip}")
    body()
    p.mark(skip)


def barge(i):
    """Him against demon i. P15, both from tear.py _collide:
    CLEARED OVER, NOT BLOCKED BY -- more than 0.65 apart in height (a
    flip's peak, a launched body) and there is no push at all, which is
    what lets a flip clear a head; and YOU STOP AGAINST A BODY -- a touch
    costs 85% of the run, so nobody slides along a demon at speed. (The
    run only: a strike's lunge is an impulse that has to arrive.)"""
    over = p.label("over")
    p.load(F["py"]).load(dslot(i, "py")).emit("sub", "dup", "mulq")
    p.push(CLEAR2).emit("lt", f"jz {over}")
    shove(dslot(i, "x"), dslot(i, "z"), PX, PZ, DMASS[i], 1.0)
    p.emit(f"jz {over}")
    p.load(F["spd"]).push(BARGE_KEEP).emit("mulq").store(F["spd"])
    p.mark(over)


for i in range(3):
    for j in range(i + 1, 3):
        if_standing((i, j), lambda i=i, j=j: (shove(
            dslot(i, "x"), dslot(i, "z"), dslot(j, "x"), dslot(j, "z"),
            DMASS[i], DMASS[j]), p.emit("drop")))
    if_standing((i,), lambda i=i: barge(i))
# (THE CAMERA HAS NO BODY, measured: shoving demons out of a 1.5 circle
# round the lens pushed them sideways INTO the shot, and the tour route
# went from 1 frame over the ceiling to 20.)
for i in range(3):
    keep_in_arena(dslot(i, "x"), dslot(i, "z"), dslot(i, "ox"), dslot(i, "oz"))
if TOUCH_ON:
    # E2: BODIES MEET HIM (above, at TOUCH_ON)
    assert int(PZ) == int(PX) + 1 and REC_OFF["pos"] == 0
    TCH_WAS, TCH_NOW, TCH_SND = cart.var("touch_was"), cart.var("touch_now"), cart.var("touch_sound")
    tc_ = p.label("touch")
    p.set(TCH_NOW, 0)
    if FILM:
        p.load(OLDF).emit(f"jz {tc_}_nf", f"jmp {tc_}_end")
        p.mark(f"{tc_}_nf")
    p.load(F["skip"]).load(F["stop"]).emit("or", f"jz {tc_}_go", f"jmp {tc_}_end")
    p.mark(f"{tc_}_go")
    p.load(F["hs"]).emit(f"jz {tc_}_up")
    p.load(YPK).push(3).emit("eq", f"jz {tc_}_up", f"jmp {tc_}_end")
    p.mark(f"{tc_}_up")
    p.set(ER_K, 0)
    p.mark(f"{tc_}_l")
    p.push(int(YREC)).load(ER_K).emit("add", "loadi").store(ER_R)
    r_ld(p, "st").push(1).emit("eq", f"jz {tc_}_n")
    p.push(int(EY)).load(ER_K).emit("add", "loadi").load(F["py"]).emit("sub", "dup", "mulq")
    p.push(CLEAR2).emit("lt", f"jz {tc_}_n")
    p.load(ER_R).store(SV["a"]).push(int(PX)).store(SV["b"])
    p.push(int(ONE * 3 / 64)).store(SV["wa"]).push(int(ONE / 64)).store(SV["wb"])
    p.emit(f"call {L_SHV}", f"jz {tc_}_n")
    p.load(TCH_NOW).push(int(BIT_T)).load(ER_K).emit("add", "loadi", "or").store(TCH_NOW)
    p.mark(f"{tc_}_n")
    p.addi(ER_K, 1).load(ER_K).push(len(ENEMY)).emit("lt", f"jz {tc_}_end", f"jmp {tc_}_l")
    p.mark(f"{tc_}_end")
    p.load(TCH_WAS).push(-1).emit("xor").load(TCH_NOW).emit("and", f"jz {tc_}_q")     # (a touch begun this frame)
    p.set(TCH_SND, 1)
    p.mark(f"{tc_}_q")
    p.load(TCH_NOW).store(TCH_WAS)
keep_in_arena(PX, PZ, AR["ox"], AR["oz"])          # a shove cannot either

# THE FLASH (tear.py t.flash): the struck body goes blood-red for the
# blow's first frames. OBJ_OTINT can only darken, so it is red at full and
# green and blue cut to a third -- a cast, not a strobe.
FLASH = spec.OBJ_CULL | spec.OBJ_OTINT | (31 << 27) | (10 << 22) | (10 << 17)
if GRIT_ON:                                    # (X2: the struck body's cast, darker: dried blood, not a light)
    FLASH = spec.OBJ_CULL | spec.OBJ_OTINT | (24 << 27) | (6 << 22) | (6 << 17)
FLASH_FOR = 8                  # while more than this much stun is left
# P15: THE TELEGRAPH (tear.py 4503, _WINDUP / _DANGER). The marker over a
# demon's head says what its body is about to do: AMBER through a swing's
# startup, RED while the fist is live -- the same marker the gold AWARE and
# the red lock already use, tinted, so it costs no mesh and no object.
# (OTINT can only darken: gold x (31, 19, 9) is the amber.)
AMBER = spec.OBJ_CULL | spec.OBJ_OTINT | (31 << 27) | (19 << 22) | (9 << 17)
LENS2 = int(1.3 ** 2 * ONE)


# ---- P8: THE ATTRACT INTRO -- a second program, paged in ------------------------
# tear.py _intro / _intro_cam: a scripted flight over the FROZEN arena --
# low across the crosswalk, up past the demons, a crane for the skyline,
# then down behind the fighter as the title slams in -- under two beats of
# text and the slam: THE EVE OF THE APOCALYPSE (the place line is cut: the
# subtext stands alone), TEAR THROUGH THE NIGHT, then TEAR / NOT DEMON with
# its cold and warm ghosts and a white flash. Letterbox bars slide in, the
# frame fades up from black, a faint veil breathes over it.
#
# WHY A SECOND PROGRAM: the game's IMEM is full. The overlay mover (spec.OVL_*)
# swaps scenes at a frame boundary, so the intro is its own 4,096 words:
# its frame code, then -- emitted into BOTH programs by one generator, so
# they cannot drift -- the street, the fighter, the demons, the music and
# the sounds. The arena is frozen because nothing here runs their minds.
#
# THE INTRO IS DATA. Everything that changes per frame -- the camera
# (smoothstepped between the archive's keys, its handheld sway, the gaze
# solved for this machine's yaw and pitch), every string's colour (its
# fade baked in: the display list has no alpha, so a fade is a colour
# walked down to black over the dark street), the veil, fade and flash,
# the bars -- is one ROW, baked here and fetched a frame ahead by the
# first mover into the borrowed end. The archive's drop shadows are not
# drawn: they would double every string's triangles.
#
# THE HANDSHAKE. The title, on its first frame (its timer boots at the
# attract threshold) and after 25 idle seconds, pages the intro in and
# lands the intro's font, strings and first row over the borrowed end. The
# intro ends at INTRO_LEN or on a fresh Start in two frames: the mover puts
# back the borrowed front, then the end -- with the camera cells the game
# never rewrites -- and the overlay pages the game back in. Its title then
# sees the Start that skipped as held, not fresh.
from zeta.forge import Program                               # noqa: E402
p_main = p
q = Program(cart)                    # the intro (cart.program() is the game)
q.label = p_main.label               # ONE label space: shared code is in both


class Tee:
    """The forge's Program, twice: everything emitted lands in both."""

    def __init__(self, *progs):
        self.progs = progs

    def label(self, base):
        return self.progs[0].label(base)

    def __getattr__(self, name):
        fns = [getattr(g, name) for g in self.progs]

        def both(*a, **k):
            for f in fns:
                f(*a, **k)
            return self
        return both


DMA1 = (spec.DMA_SRC, spec.DMA_DST, spec.DMA_LEN, spec.DMA_GO)
OVL = (spec.OVL_SRC, spec.OVL_DST, spec.OVL_LEN, spec.OVL_GO)
# exit, the second frame: the end back, the camera the game never rewrites,
# and the game itself
ix = q.label("ix")
q.load(I_X).emit(f"jz {ix}")
black(q)
mover(q, DMA1, int(END_MAIN), END_LO, B_END)
q.set(spec.OVL_SRC, int(MAIN_PROG)).set(spec.OVL_DST, 0)
page_len(q, "MAIN")
q.set(spec.OVL_GO, 1)
q.set(spec.CAM_Y, int(2.15 * ONE)).set(spec.CAM_PITCH, 20).set(spec.CAM_ROLL, 0)
q.load(YAW).store(CY)
q.emit(f"jmp {L_MUSIC}")
q.mark(ix)
# the flight's end, or a fresh Start: the first exit frame puts the front back
ie = q.label("ie")
q.load(I_T).push(INTRO_LEN).emit("lt")
q.emit("load 1").push(spec.PAD_START).emit("and").push(0).emit("eq")
q.load(PV).push(spec.PAD_START).emit("and", "or")             # not a fresh Start
q.emit("and", f"jz {ie}_x", f"jmp {ie}")
q.mark(f"{ie}_x")
q.set(I_X, 1)
black(q)
mover(q, DMA1, int(FRONT_MAIN), FRONT_LO, B_FRONT)
q.emit(f"jmp {L_MUSIC}")
q.mark(ie)
# the frame: the row the mover brought last frame
for k, c in enumerate((spec.CAM_X, spec.CAM_Y, spec.CAM_Z, spec.CAM_YAW, spec.CAM_PITCH)):
    q.load(ir(k)).store(c)
q.set(spec.CAM_ROLL, 0).set(spec.BG_SRC, 0)
q.load(ir(3)).store(CY)                                   # (the cull reads it)
q.load(ir(5)).store(VPS).load(ir(6)).store(VPC)
q.load(I_T).push(INTRO_RW).emit("mul").push(int(ROWS) + INTRO_RW).emit("add")
q.store(spec.DMA_SRC)                                     # ...and the next row
q.set(spec.DMA_DST, I_ROW).set(spec.DMA_LEN, INTRO_RW).set(spec.DMA_GO, 1)
# the words: (string, x, y, scale, colour field) -- a colour of 0 is unshown
_w = lambda text, sc: len(text) * 4 * sc                  # noqa: E731
_ty = int(spec.H * 0.32)
_gx = (spec.W - _w("TEAR", 8)) // 2
for si, x, y, sc, fk in ((0, (spec.W - _w(INTRO_BEAT1, 2)) // 2, int(spec.H * 0.40) + 24, 2, 6),
                         (1, (spec.W - _w(INTRO_BEAT2, 3)) // 2, int(spec.H * 0.44), 3, 7),
                         (2, _gx - 1, _ty, 8, 8), (2, _gx + 1, _ty, 8, 9),
                         (2, _gx, _ty, 8, 10),
                         (3, (spec.W - _w("NOT DEMON", 4)) // 2, _ty + 8 * 5 + 8, 4, 11)):
    if si == 0:
        q.set(TX["n"], 0)
    sk = q.label("iw")
    q.load(ir(fk + 1)).emit(f"jz {sk}")
    q.set(TX["str"], I_STR[si]).set(TX["x"], x).set(TX["y"], y).set(TX["sc"], sc)
    q.load(ir(fk + 1)).store(TX["rgb"]).emit(f"call {L_TEXT}")
    q.mark(sk)
q.load(TX["n"]).store(spec.DL_BASE)
# the compositor: the full frame (veil, fade or flash), then the two bars
_b = spec.CO_BASE + 1
q.set(spec.CO_BASE, 3)
q.set(_b, (spec.W - 1) << 10).set(_b + 1, (spec.H - 1) << 10).load(ir(13)).store(_b + 2)
q.set(_b + 3, (spec.W - 1) << 10)
q.load(ir(14)).push(1).emit("sub").push(1023).emit("and", "shl 10").store(_b + 4)
q.load(ir(15)).store(_b + 5)
q.set(_b + 6, (spec.W - 1) << 10)
q.push(spec.H).load(ir(14)).emit("sub").push((spec.H - 1) << 10).emit("or").store(_b + 7)
q.load(ir(15)).store(_b + 8)
q.addi(I_T, 1)
# ---- P13: THE PAUSE -- a third program (tear.py _update_pause) ------------
# Start in the fight pages it in; the street stands frozen under a dim and
# two words, RESUME and QUIT, the chosen one in bone. Up and Down choose; A
# confirms, and Start always resumes. Resuming puts the end back and pages
# the game in with every face button SPENT, so the press that resumed is
# not also a jump or a punch; QUIT is the retry's reset and the title.
# The music plays on through it (the shared frame, as the intro's).
pz = Program(cart)
pz.label = p_main.label
pc_ = pz.label("pz")
PZ_NEW = PALACE and HUDPL                                    # (P1: the pause in the HUD's lettering, three lines)
PZ_BOX = (54, 84, 265, 198)                                  # (its box on the glass: what the dim leaves clear)
for b, bit in ((spec.PAD_UP, 0), (spec.PAD_DOWN, 1)):        # Up / Down: choose
    nb = pz.label("pu")
    pz.emit("load 1").push(b).emit("and", f"jz {nb}")
    pz.load(PV).push(b).emit("and", f"jz {nb}_g", f"jmp {nb}")
    pz.mark(f"{nb}_g")
    if PZ_NEW:
        pz.load(P_CUR).push(2 * bit - 1).emit("add", "maxi 0", "mini 2").store(P_CUR)
    else:
        pz.set(P_CUR, bit)
    pz.mark(nb)
pz.set(W["head"], -1)                                         # (the choice, if any)
pz.emit("load 1").push(spec.PAD_START).emit("and", f"jz {pc_}_a")
pz.load(PV).push(spec.PAD_START).emit("and", f"jz {pc_}_s", f"jmp {pc_}_a")
pz.mark(f"{pc_}_s")
pz.set(W["head"], 0).emit(f"jmp {pc_}_go")                    # Start: resume
pz.mark(f"{pc_}_a")
pz.emit("load 1").push(spec.PAD_A).emit("and", f"jz {pc_}_dr")
pz.load(PV).push(spec.PAD_A).emit("and", f"jz {pc_}_af", f"jmp {pc_}_dr")
pz.mark(f"{pc_}_af")
pz.load(P_CUR).store(W["head"])
pz.mark(f"{pc_}_go")
pz.load(W["head"]).emit(f"jz {pc_}_res")
if PZ_NEW:
    # P1: RETRY -- the run from its first floor, as A does when he is down (the floor's own start does the rest: the
    # rows, the counts, an empty board; in the Crucible, his floor again)
    pz.load(W["head"]).push(1).emit("eq", f"jz {pc_}_qt")
    for c, v in RETRY_CELLS:
        pz.set(c, v)
    pz.set(WHOP, -1).set(YFLR, 0)
    pz.push32(LAB_START[0]).store(PX).push32(LAB_START[1]).store(PZ).set(YAW, LAB_YAW).set(CY, LAB_YAW).set(HEAD, LAB_YAW)
    pz.emit(f"jmp {pc_}_res")
    pz.mark(f"{pc_}_qt")
# QUIT: the retry's reset, the wave back, the title (its attract clock fresh)
for c, v in RETRY_CELLS:
    pz.set(c, v)
# (the three are marked gone, and the fight's own wave respawn fetches the
# new ones on its first frame -- the retry does the same)
for d in range(3):
    pz.set(dslot(d, "st"), 4)
pz.set(F["wave"], -1)
pz.set(int(MODE), 0).set(TT, 0)
if FILM:                                         # (P123, the player: "the quit does not take the game to the same start
    pz.set(FLM, 1).push(int(FILM_IMG)).store(FIMG)   #  menu. its th old one": the stretch of his play, as at the boot)
if SONG:
    for c in ("cur", "pos", "pend", "acc", "bib", "phr", "ref", "ret", "j", "last"):
        pz.set(SM[c], 0)                         # the record back to its intro lock
pz.mark(f"{pc_}_res")
if FILM:
    pz.set(BKO, OUT_BLACK)                       # (D1: the street comes back out of black)
for b, _ in BTN:                                 # resuming: every button spent
    pz.set(GT[b], 100).set(GC[b], 1)
pz.set(spec.DMA_SRC, int(END_MAIN)).set(spec.DMA_DST, END_LO)
pz.set(spec.DMA_LEN, B_END).set(spec.DMA_GO, 1)
pz.set(spec.OVL_SRC, int(MAIN_PROG)).set(spec.OVL_DST, 0)
page_len(pz, "MAIN")
pz.set(spec.OVL_GO, 1)
pz.set(spec.DL_BASE, 0).emit(f"jmp {L_MUSIC}")
pz.mark(f"{pc_}_dr")
if FILM:
    dk1_ = pz.label("menudark")
    pz.load(PZT).push(PZ_BLACK).emit("lt", f"jz {dk1_}")
    pz.addi(PZT, 1)
    pz.set(spec.CO_BASE, 1).rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x000000, 16)   # (its keys work in the dark: a thumb that
    if PZ_NEW:                                                                     #  knows the menu is not kept waiting)
        pz.set(PZF, 1)
    pz.set(spec.PLATE_BASE, 0).set(spec.DL_BASE, 0).emit(f"jmp {L_MUSIC}")
    pz.mark(dk1_)
# the dim and the two words
if PZ_NEW:
    # P1: the dim is four rectangles ABOUT the pause's box (the compositor lies over the plates: one over all would
    # dim the lettering too); the lettering is the HUD's plates' (the shared frame lays them: PZF)
    pz.set(PZF, 1).set(spec.CO_BASE, 4)
    _bx0, _by0, _bx1, _by1 = PZ_BOX
    for k_, (x0_, y0_, x1_, y1_) in enumerate(((0, 0, spec.W - 1, _by0 - 1), (0, _by1 + 1, spec.W - 1, spec.H - 1),
                                               (0, _by0, _bx0 - 1, _by1), (_bx1 + 1, _by0, spec.W - 1, _by1))):
        pz.rect(k_, x0_, y0_, x1_, y1_, 0x050408, 11)
    # THE PAUSE'S PLATES (laid here: the pause's frame does not come to the HUD's own) -- PAUSED and its three lines,
    # the chosen one lit; under them the run so far in the judgment's words, FLOOR and COMBO
    _PB, _PL = spec.PLATE_BASE, HP_LAY
    PZ_XY = (PZ_BOX[1] + 6 << 16) | ((spec.W - _hp.PZ_W) // 2)
    PZ_LAB_XY = (PZ_BOX[1] + 82 << 16) | ((spec.W - _hp.JD_W) // 2)
    pz.set(_PB, 4)
    pz.load(P_CUR).push(_PL["pause1"][0] - _PL["pause0"][0]).emit("mul").push32(HP_FAR + _PL["pause0"][0]).emit("add").store(_PB + 1)
    pz.push32(PZ_XY).store(_PB + 2).push((_hp.PZ_H << 16) | _hp.PZ_W).store(_PB + 3).set(_PB + 4, 0)
    pz.push32(HP_FAR + _PL["jd_labels0"][0]).store(_PB + 5)
    pz.push32(PZ_LAB_XY).store(_PB + 6).push((_hp.JD_H << 16) | _hp.JD_W).store(_PB + 7).set(_PB + 8, 0)
    for o_, c_, dx_ in ((9, YFLR, 57), (13, YMCB, 167)):
        pz.load(c_).emit("mini 99").push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _PL["jnum0"][0]).emit("add").store(_PB + o_)
        pz.push32(PZ_LAB_XY + dx_).store(_PB + o_ + 1).push((_hp.JN_H << 16) | _hp.JN_W).store(_PB + o_ + 2).set(_PB + o_ + 3, 0)
else:
    pz.set(spec.CO_BASE, 1)
    pz.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x050408, 9)
pz.set(TX["n"], 0)
for k, word in enumerate(() if PZ_NEW else PAUSE_STRS):
    sc = 3
    x = (spec.W - len(word) * 4 * sc) // 2
    pz.set(TX["str"], P_STR[k]).set(TX["x"], x).set(TX["y"], 120 + 30 * k).set(TX["sc"], sc)
    cs = pz.label("pc")
    pz.push32(0x948E84).store(TX["rgb"])
    pz.load(P_CUR).push(k).emit("eq", f"jz {cs}")
    pz.push32(0xD8CFC1).store(TX["rgb"])
    pz.mark(cs)
    pz.emit(f"call {L_TEXT}")
pz.load(TX["n"]).store(spec.DL_BASE)
yard_pay_emit(q)
yard_pay_emit(pz)
p = Tee(p_main, q, pz)               # ...and from here, the shared frame

# ---- WHAT THE CAMERA CANNOT SEE IS NOT SENT -----------------------------------
# The sequencer transforms every vertex of every listed object, and its
# frame-wide vertex cache holds 2,048 (zseq.v): past that, an object is
# re-transformed in EVERY band. The street, the player and three demons
# came to 2,080-2,140 -- so the last demon's parts ran nine times. Now
# each street sector and each demon carries a bounding sphere, and an
# object wholly behind the camera or outside a side plane of the view is
# never listed. The test is in view space, through the camera's own yaw
# and its FIXED pitch, so it is exact for a sphere; the side planes are
# taken at 40 degrees where the screen's edge is 32, for margin.
# (VIS shares the demon minds' scratch: the minds have run before the
# objects are listed, and nothing else touches either -- 8 words for P12)
VIS = {k: Sym(int(list(DTEMP.values())[i]), "vis_" + k, 1)
       for i, k in enumerate(("cx", "cy", "cz", "r", "rx", "rz", "xc", "zc"))}
PCOS, PSIN = (int(round(f(20 * 2 * np.pi / 1024) * ONE)) for f in (np.cos, np.sin))
SCOS, SSIN = int(round(np.cos(np.radians(40)) * ONE)), int(round(np.sin(np.radians(40)) * ONE))
sin_of(p, 256, cell=spec.CAM_YAW)                    # (P12: the camera's own yaw)
p.store(VIS["rx"])                                    # right = (cos, sin)
sin_of(p, cell=spec.CAM_YAW)
p.store(VIS["rz"])

# ---- the object list --------------------------------------------------------
p.set(NOBJ, 0)
if PERC_ON:
    # V1 (ASCENSION 5.3; the player: "things near the player sillouette should the highest resolution, i guess the zeta
    # pixel perception can cone in handy there"): THE GLASS SAYS WHERE HIS EYES ARE. The GPU keeps, for each object of
    # the last frame's list, its box on the glass and how many of its pixels fell in a window the cart names (spec,
    # WHERE ON THE GLASS). The window is HIS BOX grown by PERC_GROW (in the glass's twos); a body with a pixel in it is
    # drawn whole, whatever its distance -- the far mesh is for what the glass shows away from him. His box unseen (or
    # before the first frame): the whole glass. TND_PERC=0: by distance only, as it was.
    PERC_GROW = 16
    PME, PNEAR = cart.var("perc_me"), cart.var("perc_near", len(ENEMY))
    PT0, PT1, PT2 = cart.var("perc_win"), cart.var("perc_box"), cart.var("perc_x")      # (its own: LS* are others')
    pc_ = p.label("perc")
    if SURGE_ON:                                                      # (VI-4: the surge's clock; full, it surges)
        p.load(SRG).emit(f"jz {pc_}_sq")
        p.addi(SRG, -1).emit(f"jmp {pc_}_sd")
        p.mark(f"{pc_}_sq")
        p.push(SURGE_AT - 1).load(PRS).emit("lt", f"jz {pc_}_sd")
        p.set(SRG, SURGE_T).set(PRS, 0).set(SRGS, 1)
        p.mark(f"{pc_}_sd")
    p.load(GSTALE).emit(f"jz {pc_}_fresh")                          # (a floor was taken: what is kept, not the paint)
    p.set(GSTALE, 0).emit(f"jmp {pc_}_w")
    p.mark(f"{pc_}_fresh")
    if GLASS_ON:                                                      # (VI-1/2: who the last paint showed, and where, kept)
        for k_ in range(len(ENEMY)):
            g_ = f"{pc_}_g{k_}"
            p.push(0).store(int(YGS) + k_).push(0).store(int(YGV) + k_)
            p.load(int(PIDX) + k_).emit("dup", f"jz {g_}")
            p.push(1).emit("sub", "dup").push(spec.OL_MAX).emit("lt", f"jz {g_}x")
            p.push(spec.VIS_BASE).emit("add", f"jmp {g_}r")
            p.mark(f"{g_}x")
            p.push(spec.VISX_BASE - spec.OL_MAX).emit("add")
            p.mark(f"{g_}r")
            p.emit("loadi").push(GLASS_MIN - 1).emit("swap", "lt", "dup").store(int(YGS) + k_).emit("dup").store(int(YGV) + k_)
            if WATCH_ON:
                p.emit(f"jz {g_}w")
                p.load(int(PIDX) + k_).emit("shl 1").push(spec.PERC_BASE - 2).emit("add", "loadi").store(PT2)   # (its box)
                p.load(PT2).push(255).emit("and", f"jz {g_}e")                                   # (min x 0: the left edge)
                p.load(PT2).emit("shr 8").push(255).emit("and").push(158).emit("swap", "lt", f"jz {g_}c")   # (max x 159)
                p.mark(f"{g_}e")
                p.push(2).store(int(YGV) + k_).emit(f"jmp {g_}w")
                p.mark(f"{g_}c")
                p.load(PT2).push(255).emit("and").load(PT2).emit("shr 8").push(255).emit("and", "add")   # (min + max: twice its middle)
                p.push(160).emit("sub", "abs").push(2 * WATCH_HALF).emit("lt", f"jz {g_}w")
                p.push(3).store(int(YGV) + k_)
                p.mark(f"{g_}w")
            else:
                p.emit("drop")
            p.push(0)
            p.mark(g_)
            p.emit("drop")
    p.push32(160 << 8 | 144 << 24).store(PT0)                       # (the whole glass, in twos)
    p.load(PME).emit(f"jz {pc_}_w")
    p.load(PME).emit("shl 1").push(spec.PERC_BASE - 2).emit("add", "loadi").store(PT1)
    p.load(PT1).push(255).emit("and").load(PT1).emit("shr 8").push(255).emit("and", "swap", "lt", f"jz {pc_}_seen")   # (max x < min x: unseen)
    p.emit(f"jmp {pc_}_w")
    p.mark(f"{pc_}_seen")
    for sh_, hi_ in ((0, 160), (16, 144)):                            # (x, then y: min less the margin, max more it)
        (p.load(PT1).emit(f"shr {sh_}") if sh_ else p.load(PT1)).push(255).emit("and").push(PERC_GROW).emit("sub", "maxi 0")
        p.load(PT1).emit(f"shr {sh_ + 8}").push(255).emit("and").push(PERC_GROW + 1).emit("add", f"mini {hi_}", "shl 8", "or")
        if sh_:
            p.emit("shl 16").load(PT2).emit("or")
        else:
            p.store(PT2)
    p.store(PT0)
    for k_ in range(len(ENEMY)):                                      # (who had a pixel in last frame's window)
        p.push(0).store(int(PNEAR) + k_)
        p.load(int(PIDX) + k_).emit(f"jz {pc_}_n{k_}")
        p.load(int(PIDX) + k_).emit("shl 1").push(spec.PERC_BASE - 1).emit("add", "loadi").push(0).emit("swap", "lt").store(int(PNEAR) + k_)
        p.mark(f"{pc_}_n{k_}")
    p.mark(f"{pc_}_w")
    p.load(PT0).store(spec.FOV_WIN)
_PLATE_USE = PALACE and os.environ.get("TND_CCTV") == "1" and os.environ.get("TND_PLATE") == "use"
if _PLATE_USE:
    _tp = p.label("underplate")                  # (the plate IS the room: nothing of it is listed)
    p.load(YPL).emit(f"jz {_tp}_live", f"jmp {_tp}")
    p.mark(f"{_tp}_live")
p.set(YCF, 0)
pf_ = p.label("pfloor")
p.push(int(PAL_FT)).store(YBJ)
p.mark(pf_)
p.load(YBJ).emit("loadi").store(VIS["cx"]).load(YBJ).push(1).emit("add", "loadi").store(VIS["cz"])
p.push(int(round((PIECE_CY - 2.15) * ONE))).store(VIS["cy"]).push(int(round(PIECE_R * ONE))).store(VIS["r"])
p.emit(f"call {L_VIS}", f"jz {pf_}_n")
p.object(NOBJ, PAL_FM, (f"load {int(VIS['cx'])}",), 0, (f"load {int(VIS['cz'])}",), 0, spec.OBJ_CULL)
p.mark(f"{pf_}_n")
p.load(YBJ).push(2).emit("add", "dup").store(YBJ).push(int(PAL_FT) + 18).emit("lt", f"jz {pf_}_e", f"jmp {pf_}")
p.mark(f"{pf_}_e")
TOWN_FOG = PALACE and os.environ.get("TND_KEEPDEAD") != "1"
if TOWN_FOG:
    # ASCENSION W0 (games/tnd/docs/TND-WORLD-STREAM.md): A PIECE WHOLLY PAST THE FOG IS NOT LISTED. The palace's fog is
    # whole at a depth of 17.5 (FOG_NEAR 1.5, FOG_SHIFT 9: sixteen steps of one unit). Measured on his tape
    # (20261203-222138, 75 frames, each listed piece taken off in turn and the frame painted again): of 646 pieces
    # listed 152 changed the picture -- 37,060 of 47,316 faces listed for nothing. A piece is a block: 16 by 16
    # about its middle, 13 high. Its NEAREST point's depth is its middle's (L_VIS leaves it, pitched, in
    # vis_zc) less what the block's half reaches toward the lens: 8 (|fx| + |fz|) by the pitch's cosine, and 6.5
    # by its sine -- worked once a frame (TWF). Past the fog's end, every pixel of it would be the fog's colour.
    TWF = cart.var("town_far")
    for c_ in (VIS["rx"], VIS["rz"]):
        ab_ = p.label("twabs")
        p.load(c_).emit("dup").push(0).emit("lt", f"jz {ab_}")
        p.push(0).emit("swap", "sub")
        p.mark(ab_)
    p.emit("add").push(int(HT * ONE)).emit("mulq").load(VPC).emit("mulq")
    ab_ = p.label("twabs")
    p.load(VPS).emit("dup").push(0).emit("lt", f"jz {ab_}")
    p.push(0).emit("swap", "sub")
    p.mark(ab_)
    p.push(int(PIECE_CY * ONE)).emit("mulq", "add").push(int(TOWN_FOG_END * ONE)).emit("add").store(TWF)
TOWN_AT = []
if TOWN_CART:
    TWN, TWR = cart.var("town_near"), cart.var("town_rest")
    p.set(TWN, 0).set(TWR, 0)
for (tx_, tz_), m_, yaw_, *fl_ in LAB_TILES:     # P42: the hall, a tile at a time, where it can be seen
    lt_ = p.label("labtile")
    p.push32(tx_).store(VIS["cx"]).push32(tz_).store(VIS["cz"])
    p.push(int(round((PIECE_CY - 2.15) * ONE))).store(VIS["cy"]).push(int(round(PIECE_R * ONE))).store(VIS["r"])
    p.emit(f"call {L_VIS}", f"jz {lt_}")
    if TOWN_FOG:
        p.load(VIS["zc"]).load(TWF).emit("lt", f"jz {lt_}")          # (its nearest point is this side of the fog's end)
    if TOWN_CART:
        # (W1: the frame's store of cart meshes is 2,048 vertices, admitted in the list's order, and one that does
        # not fit draws nothing. So the town is listed AFTER every body -- here it is only marked, a bit a piece
        # -- and its near pieces before its far: on 20261204-072201 bodies and town pass the store in 146 of
        # 39,627 frames, and what is not drawn then is a piece whose middle is 24 units or more into the fog)
        _tb = 1 << len(TOWN_AT)
        TOWN_AT.append((tx_, tz_, m_, yaw_, fl_[0]))
        p.load(VIS["zc"]).push(int(TOWN_NEAR * ONE)).emit("lt", f"jz {lt_}_far")
        p.load(TWN).push32(_tb).emit("or").store(TWN).emit(f"jmp {lt_}")
        p.mark(f"{lt_}_far")
        p.load(TWR).push32(_tb).emit("or").store(TWR)
        p.mark(lt_)
        continue
    p.object(NOBJ, m_, lambda h, v_=tx_: h.push32(v_), 0, lambda h, v_=tz_: h.push32(v_), yaw_, fl_[0] if fl_ else spec.OBJ_CULL)
    p.mark(lt_)
park_draw(p)
for k_, (u0_, u1_, v0_, v1_, top_, how_) in enumerate(PLATS):
    cx_, cz_ = lab_xz((u0_ + u1_) / 2, (v0_ + v1_) / 2)
    p.object(NOBJ, PLAT_M[k_], lambda h, v_=cx_: h.push32(v_),
             (lambda h: h.load(PLT5).push(int(4.0 * ONE)).emit("sub")) if how_ == "y" else 0,
             (lambda h, v_=cz_: h.push32(v_).load(PLO4).emit("add")) if how_ == "u" else (lambda h, v_=cz_: h.push32(v_)),
             0, spec.OBJ_CULL)
# (P42: the lab has its own floor, and a ceiling. P103: the palace has both -- the town's ground to the haze, and its
# own floor under a lens that looks down)
p.object(NOBJ, GROUND_M, (f"load {spec.CAM_X}",), 0, (f"load {spec.CAM_Z}",),
         (f"load {spec.CAM_YAW}",), spec.OBJ_CULL | (spec.OBJ_LIT if BASE else 0))
p.object(NOBJ, SKY_M, (f"load {spec.CAM_X}",), 0, (f"load {spec.CAM_Z}",),
         (f"load {spec.CAM_YAW}",), spec.OBJ_CULL)
def if_visible(cx, cy, cz, r, body):
    """body() only when the sphere can be on screen. cx/cz may be cells
    (tuples of ops) or constants; cy and r are constants."""
    skip = p.label("unseen")
    for cell, v in (("cx", cx), ("cz", cz)):
        p.emit(*v) if isinstance(v, tuple) else p.push(int(round(v * ONE)))
        p.store(VIS[cell])
    p.push(int(round(r * ONE))).store(VIS["r"])
    p.push(int(round((cy - 2.15) * ONE))).store(VIS["cy"])
    p.emit(f"call {L_VIS}", f"jz {skip}")
    body()
    p.mark(skip)


# THE CITY'S PIECES NEAR HIM (P19): the node he stands on, the nodes its
# streets reach, and the nodes theirs reach -- two streets out is 48 units
# or more, where the fog is already total -- each culled against the view
# and listed once (a plaza's square reaches a node by two ways). The walls
# hide the rest, so the rest is not drawn.
L_CTILE, L_CRING = p_main.label("ctile_sub"), p_main.label("cring_sub")


def city_subs():
  for g in (p_main, q, pz):
    # CTILE: list node CT n's piece, if not listed yet and in view
    ex = g.label("ctile")
    g.mark(L_CTILE)
    g.load(CT["c"]).push(CT_MAX).emit("lt", f"jz {ex}")            # (the cap)
    g.set(CT["k"], 0)
    g.mark(f"{ex}_s")
    g.load(CT["k"]).load(CT["c"]).emit("lt", f"jz {ex}_new")
    g.load(CT["k"]).push(int(CTLIST)).emit("add", "loadi").load(CT["n"]).emit("eq")
    g.emit(f"jz {ex}_nx", f"jmp {ex}")
    g.mark(f"{ex}_nx")
    g.addi(CT["k"], 1).emit(f"jmp {ex}_s")
    g.mark(f"{ex}_new")
    g.load(CT["n"]).load(CT["c"]).push(int(CTLIST)).emit("add", "storei")
    g.addi(CT["c"], 1)
    g.push32(int(OYA * ONE)).load(CT["n"]).emit("shr 4", f"shl {TSH}", "sub").store(CT["x"])
    g.load(CT["n"]).push(CS - 1).emit("and", f"shl {TSH}").push32(int(OXA * ONE))
    g.emit("sub").store(CT["z"])
    g.load(CT["x"]).store(VIS["cx"]).load(CT["z"]).store(VIS["cz"])
    g.push(int(round((PIECE_CY - 2.15) * ONE))).store(VIS["cy"])
    g.push(int(round(PIECE_R * ONE))).store(VIS["r"])
    g.emit(f"call {L_VIS}", f"jz {ex}")
    g.load(CT["n"]).push(int(CMAP)).emit("add", "loadi").store(CT["w"])
    g.object(NOBJ,
             lambda h: h.load(CT["w"]).emit("shr 18").push(31).emit("and")
             .push(int(PIECE_T)).emit("add", "loadi"),
             (f"load {int(CT['x'])}",), 0, (f"load {int(CT['z'])}",),
             lambda h: h.load(CT["w"]).emit("shr 8").push(1023).emit("and"),
             (lambda h: h.load(CT["w"]).emit("shr 18").push(31).emit("and").push(int(PFLAG_T)).emit("add", "loadi"))
             if L7 else spec.OBJ_CULL | (spec.OBJ_LIT if BASE else 0))
    g.mark(ex)
    g.emit("ret")
    # CRING: the nodes CT n1's streets reach, but back the way it came (bk)
    g.mark(L_CRING)
    for d in range(4):
        sk = g.label("cring")
        g.load(CT["bk"]).push(d).emit("eq", f"jz {sk}_go", f"jmp {sk}")
        g.mark(f"{sk}_go")
        g.load(CT["w1"]).emit(f"shr {2 * d}").push(3).emit("and", f"jz {sk}")
        g.load(CT["n1"]).push(CSTEP[d]).emit("add").store(CT["n"])
        g.emit(f"call {L_CTILE}")
        g.mark(sk)
    g.emit("ret")

p.set(CT["c"], 0)
cw_ = p.label("cwalk")
for g in (p_main, q, pz):
    city_node(g, PX, PZ)
p.load(CT["n"]).push(0).emit("lt", f"jz {cw_}_in", f"jmp {cw_}")
p.mark(f"{cw_}_in")
p.load(CT["n"]).store(CT["n1"]).load(CT["w"]).store(CT["w1"])
p.emit(f"call {L_CTILE}")
for d in range(4):
    sk = p.label("cw1")
    p.load(CT["w1"]).emit(f"shr {2 * d}").push(3).emit("and", f"jz {sk}")
    p.load(CT["n1"]).push(CSTEP[d]).emit("add").store(CT["n"])
    p.emit(f"call {L_CTILE}")
    p.load(CT["n"]).store(CT["n1"])
    p.load(CT["n"]).push(int(CMAP)).emit("add", "loadi").store(CT["w1"])
    p.set(CT["bk"], (d + 2) % 4)
    p.emit(f"call {L_CRING}")
    p.load(CT["n1"]).push(CSTEP[d]).emit("sub").store(CT["n1"])      # (back)
    p.load(CT["n1"]).push(int(CMAP)).emit("add", "loadi").store(CT["w1"])
    p.mark(sk)
p.mark(cw_)
if _PLATE_USE:
    p.mark(_tp)
# the next gate shut, if it can be seen (gate LVL + 1: the way out of the
# district being fought; every gate before it is open, every one after it
# behind it)
gd_ = p.label("gate")
p.load(LVL).push(NDIST - 1).emit("lt", f"jz {gd_}")
p.load(LVL).push(GT_N).emit("mul").push(int(GATE_T)).emit("add").store(CT["k"])
p.load(CT["k"]).push(4).emit("add", "loadi").store(VIS["cx"])
p.load(CT["k"]).push(5).emit("add", "loadi").store(VIS["cz"])
p.push(int(round((7 - 2.15) * ONE))).store(VIS["cy"]).push(int(12 * ONE)).store(VIS["r"])
p.emit(f"call {L_VIS}", f"jz {gd_}")
p.object(NOBJ, GATE_M,
         lambda h: h.load(CT["k"]).push(4).emit("add", "loadi"), 0,
         lambda h: h.load(CT["k"]).push(5).emit("add", "loadi"),
         lambda h: h.load(CT["k"]).push(6).emit("add", "loadi"),
         (lambda h: h.load(KNEAR).push(2).emit("eq").push(spec.OBJ_EDGE).emit("mul"))
         if BASE else 0)                                              # (both sides; P21b:
                                                                          # outlined when the
                                                                          # jab would unlock it)
p.mark(gd_)
def flash_flags(hs, out):
    """out = FLASH while the blow is fresh -- the STRUCK body only: hitstop
    freezes the attacker too, but only the target carries a stun (12 +
    stop, counted down once the freeze is over)"""
    fl = p.label("flash")
    p.push(spec.OBJ_CULL).store(out)
    p.push(FLASH_FOR).load(hs).emit("lt", f"jz {fl}")
    p.push32(FLASH).store(out)
    p.mark(fl)


PFLAGS = cart.var("p_flags")
flash_flags(F["hs"], PFLAGS)
# P10: THE FLIP'S SPIN (the archive's renderer, evade_tilt): a full turn,
# smoothstepped over the flip -- pitched for the tuck (forward) and the
# backflip, rolled for the cartwheels -- about his MIDDLE, 0.9 up, so the
# object is moved by the difference between that point and its rotation.
# W cells, free at draw time: qx pitch, qy roll, x / y / z the shift.
sp_ = p.label("spin")
for c in ("qx", "qy", "x", "y", "z"):
    p.set(W[c], 0)
p.load(F["evf"]).emit(f"jz {sp_}")
p.load(F["evt"]).load(F["evf"]).emit("sub").push(ONE).emit("mul")       # prog * t
p.store(W["k"])
# (P49: in the lab, the quick flip's length too -- without it the boxer's
# flip did not turn at all: its progress, unscaled, made whole turns)
for n in sorted({n for _, n in FLIPS} | ({QF_T, WJ_FRAMES, ROLL_F} if LAB else set())):   # (no divide: one
    nk = p.label("sn")                                           # reciprocal per length)
    p.load(F["evt"]).push(n).emit("eq", f"jz {nk}")
    p.load(W["k"]).push(int(round(ONE / n))).emit("mulq").store(W["k"])
    p.mark(nk)
p.load(W["k"]).emit("dup", "mulq").push(3 * ONE).load(W["k"]).emit("dup", "add", "sub", "mulq")   # smoothstep
p.push(1024).emit("mul", "shr 16").push(1023).emit("and").store(W["dg"])   # the angle
CENTER = int(0.9 * ONE)
_SPINS = ((W["qx"], 1), (W["qx"], -1), (W["qy"], 1), (W["qy"], -1))
_SPINS += ((None, 0),) * (ROLL_K - 4) + ((W["qx"], 1),)       # (P50: the roll turns forward)
for k, (cell, sign) in enumerate(_SPINS):
    if cell is None:
        continue
    nk = p.label("sk")
    p.load(F["evk"]).push(k).emit("eq", f"jz {nk}")
    p.load(W["dg"]) if sign > 0 else p.push(1024).load(W["dg"]).emit("sub")
    p.push(1023).emit("and").store(cell)
    p.mark(nk)
# the pivot: pitch a -> shift (sinH c sin a, c (1 - cos a), -cosH c sin a);
#            roll r  -> shift (cosH c sin r, c (1 - cos r), sinH c sin r)
rc = p.label("rollc")
p.set(RCEN, CENTER)
p.load(F["evk"]).push(ROLL_K).emit("eq", f"jz {rc}")
p.load(F["evf"]).emit(f"jz {rc}")
p.set(RCEN, ROLL_C)
p.mark(rc)


def _centre():
    return p.load(RCEN) if LAB else p.push(CENTER)
for cell, isroll in ((W["qx"], False), (W["qy"], True)):
    sin_of(p, cell=cell)
    _centre().emit("mulq").store(W["s"])                         # c sin
    sin_of(p, 256, cell=cell)
    _centre().emit("mulq")
    _centre().emit("swap", "sub")                                # c (1 - cos)
    p.load(W["y"]).emit("add").store(W["y"])
    for out, plus, sgn in (((W["x"], 0, 1), (W["z"], 256, -1)) if not isroll
                           else ((W["x"], 256, 1), (W["z"], 0, 1))):
        sin_of(p, plus, cell=HEAD)
        p.load(W["s"]).emit("mulq")
        if sgn < 0:
            p.push(0).emit("swap", "sub")
        p.load(out).emit("add").store(out)
p.mark(sp_)
# P15: the bank eases toward the turn he is steering (left is positive: the
# roll that tips his crown to his own left), and only while he runs
lb_ = p.label("bank")
p.push(0)
p.load(F["spd"]).emit(f"jz {lb_}")
held(spec.PAD_LEFT)
p.emit(f"jz {lb_}_r", "drop").push(LEAN_BANK).emit(f"jmp {lb_}")
p.mark(f"{lb_}_r")
held(spec.PAD_RIGHT)
p.emit(f"jz {lb_}", "drop").push(-LEAN_BANK)
p.mark(lb_)
p.load(LEANR).emit("sub", "dup").push(0).emit("swap", "lt", f"jz {lb_}_p")   # (toward it by an
p.push(7).emit("add")                                # eighth, rounded away from zero: it arrives)
p.mark(f"{lb_}_p")
p.emit("shr 3").load(LEANR).emit("add").store(LEANR)
# P67: A LIFT GIVEN HIM IS CLIMBED. The ledge caught puts his feet on a top up to 0.7 over them in one frame (and
# a step 0.3): his height in the room is taken a frame to a frame, and a rise no jump gives -- more than 0.25, or
# any at all on the frame he lands -- is owed to where he is drawn and paid back a third a frame (slowed, a
# seventh): he comes up onto it in eight frames.
vo = p.label("pkvoff")
p.load(F["py"]).load(GYC).emit("add").store(LS0)
p.load(LS0).load(PARK_HPV).emit("sub").store(W["dmg"])
p.push(int(0.25 * ONE)).load(W["dmg"]).emit("lt", f"jz {vo}_b", f"jmp {vo}_hit")
p.mark(f"{vo}_b")
p.push(int(0.03 * ONE)).load(W["dmg"]).emit("lt", f"jz {vo}_no")
p.load(F["py"]).emit(f"jz {vo}_g", f"jmp {vo}_no")
p.mark(f"{vo}_g")
p.load(PARK_PYP).emit(f"jz {vo}_no")
p.mark(f"{vo}_hit")
p.load(PARK_VOFF).load(W["dmg"]).emit("sub", "dup").push(-ONE).emit("lt", f"jz {vo}_c")   # (it < -1: no more than a unit)
p.emit("drop").push(-ONE)
p.mark(f"{vo}_c")
p.store(PARK_VOFF)
p.load(LS0).store(PARK_HPV).load(F["py"]).store(PARK_PYP).emit(f"jmp {vo}_z")   # (the frame it is given: drawn where he was)
p.mark(f"{vo}_no")
p.load(LS0).store(PARK_HPV).load(F["py"]).store(PARK_PYP)
p.load(PARK_VOFF).emit(f"jz {vo}_z")
p.load(SLOWON).emit(f"jz {vo}_real")                   # (a third of what is left, no more than 0.15 a frame;
p.load(PARK_VOFF).push(int(0.14 * ONE)).emit("mulq", "dup").push(-int(0.05 * ONE)).emit("lt", f"jz {vo}_go")   # slowed, a seventh and 0.05)
p.emit("drop").push(-int(0.05 * ONE)).emit(f"jmp {vo}_go")
p.mark(f"{vo}_real")
p.load(PARK_VOFF).push(int(0.33 * ONE)).emit("mulq", "dup").push(-int(0.15 * ONE)).emit("lt", f"jz {vo}_go")
p.emit("drop").push(-int(0.15 * ONE))
p.mark(f"{vo}_go")
p.load(PARK_VOFF).emit("swap", "sub").store(PARK_VOFF)
p.push(-int(0.03 * ONE)).load(PARK_VOFF).emit("lt", f"jz {vo}_z")
p.set(PARK_VOFF, 0)
p.mark(f"{vo}_z")
for m in ((UPPER, LOWER) if "player" not in OMIT else ()):
    # down, he folds FORWARD over his feet, away from the lens -- the
    # archive's collapse folds over the guard, and backwards took him out
    # of the bottom of the shot
    _up = (lambda k_: (f"load {int(UXS) + k_}", "add")) if LAB and m == UPPER else (lambda k_: ())   # (P46: bent at the waist)
    if PERC_ON and m == UPPER:                    # (V1: his place in this frame's list, for the glass's answer next frame)
        p.load(NOBJ).push(1).emit("add").store(PME)
    p.object(NOBJ, m, (f"load {int(PX)}", f"load {int(W['x'])}", "add") + _up(0),
             (f"load {int(F['py'])}", f"load {int(W['y'])}", "add")
             + ((f"load {int(GYC)}", "add") if BASE else ()) + ((f"load {int(PARK_VOFF)}", "add") if PARK else ()) + _up(1),
             (f"load {int(PZ)}", f"load {int(W['z'])}", "add") + _up(2),
             (f"load {int(HEAD)}", f"load {int(F['tilt'])}", f"load {int(W['qx'])}", "add")
             + ((f"load {int(WBD)}", "add") if LAB and m == UPPER else ()) + (
              f"load {int(F['spd'])}", f"push {LEAN_PITCH}", "mul", "shr 16", "add",   # P15: the lean
              "push 1023", "and", "shl 10", "or",
              f"load {int(W['qy'])}", f"load {int(LEANR)}", "add", "push 1023", "and",
              "shl 20", "or"),
             (f"load {int(PFLAGS)}",) + ((f"push {spec.OBJ_CART}", "or") if CARTMESH else ())
             + ((f"load {int(ECLS)}", "push 0", "eq", f"push {spec.OBJ_EDGE}", "mul", "or") if EDGE_ONE
                else (f"push {spec.OBJ_EDGE}", "or") if EDGE_ON else ()))
if LAB and "player" not in OMIT:
    lm2 = p.label("landmark")                     # (P48: where he will come down)
    p.load(LNDON).emit(f"jz {lm2}")
    p.load(LWON).emit(f"jz {lm2}_f")              # (P55: one -- on the wall he will meet, or on the floor)
    # P61 ("the marker should also just be a plain circle on the wall like how its on the floor"): the floor's
    # mark, stood up on the wall -- pitched a quarter turn, and turned to face along the axis the wall stops
    p.object(NOBJ, LAND_M, (f"load {int(LWX)}",), (f"load {int(LWY)}",), (f"load {int(LWZ)}",),
             (f"load {int(PARK_LWAX)}", "push 1", "xor", "push 256", "mul", "push 256", "shl 10", "or"), 0)
    p.emit(f"jmp {lm2}")
    p.mark(f"{lm2}_f")
    p.object(NOBJ, LAND_M, (f"load {int(LNDX)}",), (f"load {int(LNDY)}",), (f"load {int(LNDZ)}",), 0, spec.OBJ_CULL)
    p.mark(lm2)
    # P46: THE GUN IN HIS HAND, lying along his aim; and for three frames after a round, the flash at its mouth
    go = p.label("gun")
    p.load(HNDON).emit(f"jz {go}")
    # (P86: the gun lies along his AIM -- his chest's lean over his legs is not his aim)
    p.object(NOBJ, GUN_M, (f"load {int(HNDW)}",), (f"load {int(HNDW) + 1}",), (f"load {int(HNDW) + 2}",),
             (f"load {int(HEAD)}", f"load {int(WBD)}") + ((f"load {int(YJP)}", "sub", f"load {int(YGK)}", "sub", f"load {int(YAI)}", "add") if YARD else ()) + ("push 1023", "and", "shl 10", "or"), spec.OBJ_CULL)
    p.load(MUZT).emit(f"jz {go}")
    p.addi(MUZT, -1)
    p.object(NOBJ, FLASH_M, (f"load {int(HNDW)}", f"load {int(F['ps'])}", f"push {int(0.30 * ONE)}", "mulq", "sub"),
             (f"load {int(HNDW) + 1}", f"push {int(0.04 * ONE)}", "add"),
             (f"load {int(HNDW) + 2}", f"load {int(F['pc'])}", f"push {int(0.30 * ONE)}", "mulq", "add"),
             (f"load {spec.REG_FRAME}", "push 211", "mul", "push 1023", "and", "dup", "shl 10", "or"), 0)
    p.mark(go)
# P42: THE LAB'S BODIES: at their own height, leaning back from the last
# blow; the clone through its two descriptors.
# P73: IN THE YARD the frame's cart meshes are COUNTED as they are listed (the rows above, his own 737, then these)
# and a body is listed only where the lens can have it and the store has room for it -- the double first, then the
# others in their order. What is listed is SEEN; what is not neither begins a string nor lands one.
if BODY_ROWS:
    # (R1: the bodies listed -- seven copies of 88 words and their angles' and flags' own, now one loop over a row
    # a body: its mesh, its far mesh (or nothing), their faces, its tint; in the order the double first)
    assert YARD and PALACE
    ER_I, ER_D = cart.var("row_i"), cart.var("row_draw")
    _ord = [e_["k"] for e_ in sorted(ENEMY, key=lambda e2_: e2_["k"] != len(ENEMY) - 1)]
    _tint = [spec.OBJ_CART | spec.OBJ_CULL | ((spec.OBJ_OTINT | 13 << 27 | 13 << 22 | 17 << 17) if e_["k"] == len(ENEMY) - 1 else
                                             PAWN_TINT if e_["k"] >= 2 else UNDER_TINT) for e_ in ENEMY]
    ROW_DRAW = cart.data(Table([w_ for e_ in ENEMY for w_ in (e_["desc"], e_.get("far", 0), e_["T"]["nf"],
                                                              e_["T"]["far"]["nf"] if "far" in e_ else 0, _tint[e_["k"]])]), "row_draw_rows")
    ROW_ORD = cart.data(Table(_ord), "row_draw_order")
    _CF = spec.CM_FMAX - PLAYER_NF - 24 + 1
    de_ = p.label("dlabr")

    def dld(h, o_):
        h.load(ER_D)
        if o_:
            h.push(o_).emit("add")
        return h.emit("loadi")
    _X = (f"load {int(ER_R)}", "loadi")
    _Z = (f"load {int(ER_R)}", "push 1", "add", "loadi")
    _Y = (f"push {int(EY)}", f"load {int(ER_K)}", "add", "loadi")
    _M = (f"load {int(ER_D)}", "loadi")
    _MF = (f"load {int(ER_D)}", "push 1", "add", "loadi")

    def ang_r(h):
        r_ld(h, "yaw")
        h.push(int(ETL)).load(ER_K).emit("add", "loadi")
        if EPOSE:                                      # (G1: telling, it leans back from him; in the blow, forward again)
            el_ = h.label("elean")
            h.push(int(YACT)).load(ER_K).emit("add", "loadi", "dup").push(Y_TELL).emit("eq", f"jz {el_}_b")
            h.emit("drop").push(int(YTM)).load(ER_K).emit("add", "loadi").push(3).emit("mul", f"mini {abs(EPOSE_LEAN)}", f"jmp {el_}")
            h.mark(f"{el_}_b")
            h.push(Y_BLOW).emit("eq", f"jz {el_}_0")
            h.push(abs(EPOSE_LEAN)).push(int(YTM)).load(ER_K).emit("add", "loadi").push(8).emit("mul", "sub", "maxi 0", f"jmp {el_}")
            h.mark(f"{el_}_0")
            h.push(0)
            h.mark(el_)
            h.emit("add" if EPOSE_LEAN >= 0 else "sub")
        h.push(1023).emit("swap", "sub").push(1023).emit("and", "shl 10", "or")
        if EDGE_PALM:                                  # (E5: which outline colour is this body's, this frame)
            ep_ = h.label("edgesel")
            h.push(int(YSTT)).load(ER_K).emit("add", "loadi", f"jz {ep_}_t")
            h.push(3).emit(f"jmp {ep_}")                                  # stung: silver
            h.mark(f"{ep_}_t")
            h.push(int(YTEL)).load(ER_K).emit("add", "loadi", f"jz {ep_}_x")
            h.push(1).emit(f"jmp {ep_}")                                  # telling: yellow
            h.mark(f"{ep_}_x")
            h.load(YEX).load(EXK).load(ER_K).emit("eq", "and", f"jz {ep_}_r")
            h.push(3).emit(f"jmp {ep_}")                                  # executed: white
            h.mark(f"{ep_}_r")
            # (the player, 2026-12-07, on the Pocket: "the targeting highlight red does not stay": the body he has
            #  chosen is red for as long as he holds the choice, not EDGE_RED frames of it. TND_EDGESTAY=0: as before)
            if os.environ.get("TND_EDGESTAY") != "0":
                h.load(LOCK).load(TSEL).load(ER_K).emit("eq", "and")
            else:
                h.push(0).load(EDP).emit("lt").load(LOCK).emit("and").load(TSEL).load(ER_K).emit("eq", "and")
            h.push(2).emit("mul")                                         # chosen: red; else the black
            h.mark(ep_)
            h.emit(f"shl {spec.EDGE_SEL_SHIFT}", "or")

    def flags_r(h):
        tf = h.label("eflr")
        dld(h, 4)
        h.load(ER_K).push(len(ENEMY) - 1).emit("eq", f"jz {tf}_oc", f"jmp {tf}_o1")
        h.mark(f"{tf}_oc")
        h.push(int(YOUT)).load(ER_K).emit("add", "loadi", "dup", f"jz {tf}_o0")
        h.push32(spec.OBJ_CART | spec.OBJ_CULL).emit("or", "swap", "drop", f"jmp {tf}_o1")
        h.mark(f"{tf}_o0")
        h.emit("drop")
        h.mark(f"{tf}_o1")
        h.push(int(YTEL)).load(ER_K).emit("add", "loadi", "dup", f"jz {tf}_y0")
        h.emit("swap", "drop", f"jmp {tf}_y")
        h.mark(f"{tf}_y0")
        h.emit("drop")
        h.mark(f"{tf}_y")
        r_ld(h, "fl").emit(f"jz {tf}")
        h.emit("drop").push32(FLASH | spec.OBJ_CART)
        h.mark(tf)
        h.load(LOCK).load(TSEL).load(ER_K).emit("eq", "and")
        if EDGE_ONE: h.load(ECLS).push(4).emit("eq", "and")               # (E4: the chosen one's, in the red frames)
        h.emit(f"jz {tf}_e")
        h.push(spec.OBJ_EDGE).emit("or")
        h.mark(f"{tf}_e")
        h.load(YEX).load(EXK).load(ER_K).emit("eq", "and")
        if EDGE_ONE: h.load(ECLS).push(3).emit("eq", "and")               # (E4: the executed one's, in the white)
        h.emit(f"jz {tf}_x")
        h.push(spec.OBJ_EDGE).emit("or")
        h.mark(f"{tf}_x")
        if EDGE_ONE:                                       # (E4: every body outlined -- in a black frame)
            h.load(ECLS).push(0).emit("eq").push(spec.OBJ_EDGE).emit("mul", "or")
        elif EDGE_ON:                                      # (E1: every body outlined)
            h.push(spec.OBJ_EDGE).emit("or")

    def seen_one():
        p.push(1).push(int(YSEEN)).load(ER_K).emit("add", "storei")

    def listed_r():
        dld(p, 1).emit(f"jz {de_}_nf", f"jmp {de_}_hf")
        p.mark(f"{de_}_nf")
        if PERC_ON:
            p.load(NOBJ).push(1).emit("add").push(int(PIDX)).load(ER_K).emit("add", "storei")
        p.object(NOBJ, _M, _X, _Y, _Z, ang_r, flags_r)
        p.load(YCF)
        dld(p, 2).emit("add").store(YCF)
        seen_one()
        p.emit(f"jmp {de_}_n")
        p.mark(f"{de_}_hf")
        seen_one()
        p.push(int(YFAR)).load(ER_K).emit("add", "loadi", f"jz {de_}_ln")
        if PERC_ON:
            p.load(NOBJ).push(1).emit("add").push(int(PIDX)).load(ER_K).emit("add", "storei")
        p.object(NOBJ, _MF, _X, _Y, _Z, ang_r, flags_r)
        p.load(YCF)
        dld(p, 3).emit("add").store(YCF)
        p.push(int(Y_FAR_IN ** 2 * ONE)).load(YD2).emit("lt", f"jz {de_}_l0", f"jmp {de_}_n")
        p.mark(f"{de_}_l0")
        p.push(0).push(int(YFAR)).load(ER_K).emit("add", "storei", f"jmp {de_}_n")
        p.mark(f"{de_}_ln")
        if PERC_ON:
            p.load(NOBJ).push(1).emit("add").push(int(PIDX)).load(ER_K).emit("add", "storei")
        p.object(NOBJ, _M, _X, _Y, _Z, ang_r, flags_r)
        p.load(YCF)
        dld(p, 2).emit("add").store(YCF)
        p.push(int(Y_FAR_OUT ** 2 * ONE)).load(YD2).emit("lt", f"jz {de_}_n")
        p.push(1).push(int(YFAR)).load(ER_K).emit("add", "storei")
    p.set(ER_I, 0)
    p.mark(f"{de_}_l")
    p.push(int(ROW_ORD)).load(ER_I).emit("add", "loadi").store(ER_K)
    p.push(int(YREC)).load(ER_K).emit("add", "loadi").store(ER_R)
    p.push(int(ROW_DRAW)).load(ER_K).push(5).emit("mul", "add").store(ER_D)
    p.push(0).push(int(YSEEN)).load(ER_K).emit("add", "storei")
    if PERC_ON:                                # (V1: not listed, no answer)
        p.push(0).push(int(PIDX)).load(ER_K).emit("add", "storei")
    r_ld(p, "st").emit(f"jz {de_}_n")
    r_ld(p, "fl").emit(f"jz {de_}_f")
    r_ld(p, "fl").push(1).emit("sub")
    r_st(p, "fl")
    p.mark(f"{de_}_f")
    for o_, cam_ in ((0, spec.CAM_X), (1, spec.CAM_Z)):
        r_ld(p, "pos", o_).load(cam_).emit("sub", "dup", "mulq")
    p.emit("add").push(int(1.3 ** 2 * ONE)).emit("swap", "lt", f"jz {de_}_n")
    dld(p, 1).emit(f"jz {de_}_c1")
    for o_, cam_ in ((0, PX), (1, PZ)):
        r_ld(p, "pos", o_).load(cam_).emit("sub", "dup", "mulq")
    p.emit("add").store(YD2)
    p.push(int(YFAR)).load(ER_K).emit("add", "loadi", f"jz {de_}_c1")
    p.load(YCF).push(_CF)
    dld(p, 3).emit("sub", "lt", f"jz {de_}_n", f"jmp {de_}_v")
    p.mark(f"{de_}_c1")
    p.load(YCF).push(_CF)
    dld(p, 2).emit("sub", "lt", f"jz {de_}_n")
    p.mark(f"{de_}_v")
    if_visible(_X, 1.0, _Z, 1.3, listed_r)
    p.mark(f"{de_}_n")
    p.addi(ER_I, 1).load(ER_I).push(len(ENEMY)).emit("lt", f"jz {de_}_e", f"jmp {de_}_l")
    p.mark(f"{de_}_e")
    if PERC_ON:
        # (V1: AFTER the bodies are listed, by the rules as they were -- what is seen, the faces counted, near or
        # far -- a body listed far that the glass showed by his silhouette has its whole mesh put in its place, while
        # the frame's store has room for the difference. Nothing of the game's reads it: only what is drawn changes,
        # and what the store gives the bodies the town's pieces do without -- they fall to their plain forms)
        pu_ = p.label("percup")
        _OL1 = getattr(cart, "ol_base", spec.OL_BASE) + 1
        PSV, PSF, PSA = cart.var("perc_verts"), cart.var("perc_faces"), cart.var("perc_at")
        p.set(PSV, 0).set(PSF, 0).set(ER_I, 0)
        p.mark(f"{pu_}_c")                               # (the store so far, as the machine will fill it)
        p.load(ER_I).load(NOBJ).emit("lt", f"jz {pu_}_cd")
        p.load(ER_I).push(spec.OL_STRIDE).emit("mul").push(_OL1).emit("add").store(PSA)
        p.load(PSA).push(5).emit("add", "loadi").push(spec.OBJ_CART).emit("and", f"jz {pu_}_cn")
        p.load(PSA).emit("loadi", "loadi").store(PT1)
        p.load(PSV).load(PT1).push(0xFFFF).emit("and", "add").push(spec.CM_VMAX + 1).emit("lt", f"jz {pu_}_cn")
        p.load(PSF).load(PT1).emit("shr 16", "add").push(spec.CM_FMAX + 1).emit("lt", f"jz {pu_}_cn")
        p.load(PSV).load(PT1).push(0xFFFF).emit("and", "add").store(PSV)
        p.load(PSF).load(PT1).emit("shr 16", "add").store(PSF)
        p.mark(f"{pu_}_cn")
        p.addi(ER_I, 1).emit(f"jmp {pu_}_c")
        p.mark(f"{pu_}_cd")
        p.set(ER_K, 0)
        p.mark(f"{pu_}_l")
        p.push(int(PNEAR)).load(ER_K).emit("add", "loadi", f"jz {pu_}_n")
        p.push(int(PIDX)).load(ER_K).emit("add", "loadi", "dup", f"jz {pu_}_nd")
        p.push(1).emit("sub").push(spec.OL_STRIDE).emit("mul").push(_OL1).emit("add").store(PSA)
        p.push(int(ROW_DRAW)).load(ER_K).push(5).emit("mul", "add").store(ER_D)
        p.load(PSA).emit("loadi")
        dld(p, 1).emit("eq", f"jz {pu_}_n")                       # (it went far)
        dld(p, 0).emit("loadi").store(PT1)                        # (near: nv | nf << 16)
        dld(p, 1).emit("loadi").store(PT2)                        # (far)
        p.load(PSV).load(PT1).push(0xFFFF).emit("and", "add").load(PT2).push(0xFFFF).emit("and", "sub").push(spec.CM_VMAX + 1).emit("lt", f"jz {pu_}_n")
        p.load(PSF).load(PT1).emit("shr 16", "add").load(PT2).emit("shr 16", "sub").push(spec.CM_FMAX + 1).emit("lt", f"jz {pu_}_n")
        p.load(PSV).load(PT1).push(0xFFFF).emit("and", "add").load(PT2).push(0xFFFF).emit("and", "sub").store(PSV)
        p.load(PSF).load(PT1).emit("shr 16", "add").load(PT2).emit("shr 16", "sub").store(PSF)
        dld(p, 0)
        p.load(PSA).emit("storei")
        p.emit(f"jmp {pu_}_n")
        p.mark(f"{pu_}_nd")
        p.emit("drop")
        p.mark(f"{pu_}_n")
        p.addi(ER_K, 1).load(ER_K).push(len(ENEMY)).emit("lt", f"jz {pu_}_e", f"jmp {pu_}_l")
        p.mark(f"{pu_}_e")
for e_ in ([] if BODY_ROWS else (sorted(ENEMY, key=lambda e2_: e2_["k"] != len(ENEMY) - 1) if YARD else ENEMY)):
    de_ = p.label("dlab")
    k_ = e_["k"]
    p.set(int(YSEEN) + k_, 0)
    p.load(e_["st"]).emit(f"jz {de_}")
    p.load(e_["fl"]).emit(f"jz {de_}_f")
    p.addi(e_["fl"], -1)
    p.mark(f"{de_}_f")
    for c_, cam_ in ((int(e_["pos"]), spec.CAM_X), (int(e_["pos"]) + 1, spec.CAM_Z)):
        p.load(c_).load(cam_).emit("sub", "dup", "mulq")
    p.emit("add").push(int(1.3 ** 2 * ONE)).emit("swap", "lt", f"jz {de_}")
    if YARD and "far" in e_:
        # P78: how far from him: past Y_FAR_OUT it is listed as its far body from the NEXT frame (its pose is
        # already written for this one), and near again inside Y_FAR_IN
        for c_, cam_ in ((int(e_["pos"]), PX), (int(e_["pos"]) + 1, PZ)):
            p.load(c_).load(cam_).emit("sub", "dup", "mulq")
        p.emit("add").store(YD2)
        p.load(int(YFAR) + k_).emit(f"jz {de_}_n")
        p.load(YCF).push(spec.CM_FMAX - PLAYER_NF - 24 - e_["T"]["far"]["nf"] + 1).emit("lt", f"jz {de_}")
        p.emit(f"jmp {de_}_r")
        p.mark(f"{de_}_n")
        p.load(YCF).push(spec.CM_FMAX - PLAYER_NF - 24 - e_["T"]["nf"] + 1).emit("lt", f"jz {de_}")
        p.mark(f"{de_}_r")
    else:
        p.load(YCF).push(spec.CM_FMAX - PLAYER_NF - 24 - e_["T"]["nf"] + 1).emit("lt", f"jz {de_}")

    def ang(h, e_=e_, k_=k_):
        ta = h.label("etip")
        h.load(e_["yaw"])
        h.load(int(ETL) + k_)
        h.mark(ta)
        h.push(1023).emit("swap", "sub").push(1023).emit("and", "shl 10", "or")       # (back, away from his face)

    def flags(h, e_=e_):
        tf = h.label("efl")
        # (P73: THE DOUBLE IS HIS SHADOW -- his body, dark: in his own skin, before him, it could not be told from him)
        h.push32(spec.OBJ_CART | spec.OBJ_CULL | ((spec.OBJ_OTINT | 13 << 27 | 13 << 22 | 17 << 17) if YARD and e_["k"] == len(ENEMY) - 1 else
                                                  PAWN_TINT if PALACE and e_["k"] >= 2 else UNDER_TINT if PALACE else 0))
        if PALACE and e_["k"] != len(ENEMY) - 1:             # (P116: OUT, its own dark -- in place of its rank's)
            h.load(int(YOUT) + e_["k"]).emit("dup", f"jz {tf}_o0")
            h.push32(spec.OBJ_CART | spec.OBJ_CULL).emit("or", "swap", "drop", f"jmp {tf}_o1")
            h.mark(f"{tf}_o0")
            h.emit("drop")
            h.mark(f"{tf}_o1")
        elif STYLE and e_["k"] != len(ENEMY) - 1:            # (P99: OUT, it is dark -- the double is dark already)
            h.load(int(YOUT) + e_["k"]).emit("or")
        h.load(int(YTEL) + e_["k"]).emit("dup", f"jz {tf}_y0")   # (P109/P115: telling or stung: its word;
        h.emit("swap", "drop", f"jmp {tf}_y")                      #  a blow's flash over it)
        h.mark(f"{tf}_y0")
        h.emit("drop")
        h.mark(f"{tf}_y")
        h.load(e_["fl"]).emit(f"jz {tf}")
        h.emit("drop").push32(FLASH | spec.OBJ_CART)
        h.mark(tf)
        h.load(LOCK).load(TSEL).push(e_["k"]).emit("eq", "and")
        if EDGE_ONE: h.load(ECLS).push(4).emit("eq", "and")
        h.emit(f"jz {tf}_e")
        h.push(spec.OBJ_EDGE).emit("or")
        h.mark(f"{tf}_e")
        h.load(YEX).load(EXK).push(e_["k"]).emit("eq", "and")
        if EDGE_ONE: h.load(ECLS).push(3).emit("eq", "and")
        h.emit(f"jz {tf}_x")
        h.push(spec.OBJ_EDGE).emit("or")
        h.mark(f"{tf}_x")
        if EDGE_ONE:
            h.load(ECLS).push(0).emit("eq").push(spec.OBJ_EDGE).emit("mul", "or")
        elif EDGE_ON:                                  # (E1: every body outlined)
            h.push(spec.OBJ_EDGE).emit("or")
    def listed(e_=e_, k_=k_, ang=ang, flags=flags, de_=de_):
        if "far" not in e_:
            p.object(NOBJ, e_["desc"], (f"load {int(e_['pos'])}",), (f"load {int(EY) + k_}",), (f"load {int(e_['pos']) + 1}",), ang, flags)
            p.addi(YCF, e_["T"]["nf"]).set(int(YSEEN) + k_, 1)
            return
        p.set(int(YSEEN) + k_, 1)
        p.load(int(YFAR) + k_).emit(f"jz {de_}_ln")
        p.object(NOBJ, e_["far"], (f"load {int(e_['pos'])}",), (f"load {int(EY) + k_}",), (f"load {int(e_['pos']) + 1}",), ang, flags)
        p.addi(YCF, e_["T"]["far"]["nf"])
        p.push(int(Y_FAR_IN ** 2 * ONE)).load(YD2).emit("lt", f"jz {de_}_l0", f"jmp {de_}")       # (still past the inner line)
        p.mark(f"{de_}_l0")
        p.set(int(YFAR) + k_, 0).emit(f"jmp {de_}")
        p.mark(f"{de_}_ln")
        p.object(NOBJ, e_["desc"], (f"load {int(e_['pos'])}",), (f"load {int(EY) + k_}",), (f"load {int(e_['pos']) + 1}",), ang, flags)
        p.addi(YCF, e_["T"]["nf"])
        p.push(int(Y_FAR_OUT ** 2 * ONE)).load(YD2).emit("lt", f"jz {de_}")
        p.set(int(YFAR) + k_, 1)
    if_visible((f"load {int(e_['pos'])}",), 1.0, (f"load {int(e_['pos']) + 1}",), 1.3, listed)
    for m_ in (() if YARD else (e_["desc"], e_["desc"] + spec.CMESH_WORDS) if e_.get("rival") else (e_["desc"],)):
        p.object(NOBJ, m_, (f"load {int(e_['pos'])}",), (f"load {int(EY) + k_}",), (f"load {int(e_['pos']) + 1}",), ang, flags)
    p.mark(de_)
for d in range(3 if "demons" not in OMIT else 0):     # the demons, last
    for f, c in (("x", "x"), ("z", "z"), ("cf", "cf")):
        p.load(dslot(d, f)).store(FK[c])
    p.load(dslot(d, "h8")).emit("shr 8").store(FK["yaw"])
    p.load(dslot(d, "jt")).store(FK["jt"])
    p.load(dslot(d, "py")).store(FK["y"])
    p.load(dslot(d, "aw")).store(FK["aw"])
    tm_ = p.label("tmark")                       # P11: the lock's marker, red
    p.load(F["tgt"]).push(d + 1).emit("eq", f"jz {tm_}")
    p.set(FK["aw"], 2)
    p.mark(tm_)
    p.set(W["k"], dslot(d, "x")).emit(f"call {L_TELE}")   # P15: its swing, told
    flash_flags(dslot(d, "hs"), FK["flags"])
    gone = p.label("gone")
    p.emit(f"jmp {gone}")                    #  never reached; reach drops it, and what only it called)
    p.mark(f"{gone}_n")
    # AGAINST THE LENS, NOT DRAWN. A demon within 1.3 of the camera is a
    # wall of near-clipped faces, and the clipper is the sequencer's most
    # expensive path: the tour route's worst frame (one demon 0.95 from
    # the lens) cost 722,865 clocks -- over the frame. It still fights.
    for c, cam in (("x", spec.CAM_X), ("z", spec.CAM_Z)):
        p.load(dslot(d, c)).load(cam).emit("sub", "dup", "mulq")
    p.emit("add").push(LENS2).emit("swap", "lt", f"jz {gone}")   # 1.3^2 < d^2: draw
    def draw_demon(d=d):
        p.emit(f"call {L_FK}")
        for k in range(STRESS):                  # C1: the clones, beside it
            if k % 3 != d:
                continue
            side = (1 + k // 3) * (1 if (k // 3) % 2 == 0 else -1)
            p.load(dslot(d, "x")).push(int(side * 1.4 * ONE)).emit("add").store(FK["x"])
            p.load(dslot(d, "z")).push(int(0.9 * (1 + k // 3) * ONE)).emit("add").store(FK["z"])
            p.set(FK["aw"], 0)                   # (no marker: one more object)
            p.emit(f"call {L_FK}")
    if_visible((f"load {dslot(d, 'x')}",), 1.0, (f"load {dslot(d, 'z')}",), 1.6,
               draw_demon)
    p.mark(gone)
# P20b: THE SWARM -- each up or falling, if there is room in the list and
# it can be seen: lurching (a lean, a sway, a bob), or going down and under
for i in range(N_IMP):
    e = p.label("dimp")
    p.load(imp(i, "st")).emit(f"jz {e}")
    p.load(NOBJ).push(OL_CAP - 2).emit("lt", f"jz {e}")   # (the spark's room)
    for c, cam in (("x", spec.CAM_X), ("z", spec.CAM_Z)):
        p.load(imp(i, c)).load(cam).emit("sub", "dup", "mulq")
    p.emit("add").push(IMP_LENS2).emit("swap", "lt", f"jz {e}")   # (nearer: it would
                                                                   # blot out the fight)

    def body(i=i):
        def y_ops(h):
            fa = h.label("iy")
            h.load(imp(i, "st")).push(2).emit("eq", f"jz {fa}_b")
            h.load(imp(i, "t")).push(-int(0.035 * ONE)).emit("mul", f"jmp {fa}")
            h.mark(f"{fa}_b")
            h.load(spec.REG_FRAME).push(5).emit("mul").push(23 * i).emit("add")
            h.push(31).emit("and").push(int(0.005 * ONE)).emit("mul")
            h.mark(fa)

        def ang_ops(h):
            fa = h.label("ia")
            h.load(imp(i, "st")).push(2).emit("eq", f"jz {fa}_b")
            h.load(imp(i, "t")).push(10).emit("mul").push(40).emit("add", f"jmp {fa}")
            h.mark(f"{fa}_b")
            h.push(40)                                         # the lean
            h.mark(fa)
            h.emit("shl 10").load(imp(i, "yaw")).emit("or")
            h.load(spec.REG_FRAME).push(6).emit("mul").push(41 * i).emit("add")
            h.push(63).emit("and").push(32).emit("sub").push(1023).emit("and")
            h.emit("shl 20", "or")                             # the sway
        p.object(NOBJ, IMP_M, (f"load {imp(i, 'x')}",), y_ops, (f"load {imp(i, 'z')}",),
                 ang_ops, spec.OBJ_CULL)
    if_visible((f"load {imp(i, 'x')}",), 0.7, (f"load {imp(i, 'z')}",), 1.0, body)
    p.mark(e)
if PALACE and TOWN_CART:
    # (W1: the town, after every body and BEFORE whatever is blended -- a shadow blends with what is already painted
    # under it, and listed before the walk it lay on nothing. FIRST THE STORE IS COUNTED as the machine will fill it
    # (spec.OBJ_CART: in the list's order, a mesh that would pass either bound taking nothing); then the near pieces
    # and then the rest, each from the far memory while there is room for it and in its plain form when there is not)
    TWV, TWC, TWI, TWP, TWD = (cart.var("town_" + n_) for n_ in ("verts", "faces", "i", "at", "head"))
    tc_ = p.label("towncount")
    p.set(TWV, 0).set(TWC, 0).set(TWI, 0)
    p.mark(tc_)
    p.load(TWI).load(NOBJ).emit("lt", f"jz {tc_}_e")
    p.load(TWI).push(spec.OL_STRIDE).emit("mul").push(getattr(cart, "ol_base", spec.OL_BASE) + 1).emit("add").store(TWP)
    p.load(TWP).push(5).emit("add", "loadi").push(spec.OBJ_CART).emit("and", f"jz {tc_}_n")
    p.load(TWP).emit("loadi", "loadi").store(TWD)
    p.load(TWV).load(TWD).push(0xFFFF).emit("and", "add").push(spec.CM_VMAX + 1).emit("lt", f"jz {tc_}_n")
    p.load(TWC).load(TWD).emit("shr 16", "add").push(spec.CM_FMAX + 1).emit("lt", f"jz {tc_}_n")
    p.load(TWV).load(TWD).push(0xFFFF).emit("and", "add").store(TWV)
    p.load(TWC).load(TWD).emit("shr 16", "add").store(TWC)
    p.mark(f"{tc_}_n")
    p.addi(TWI, 1).emit(f"jmp {tc_}")
    p.mark(f"{tc_}_e")
    # (a row a piece -- where, its mesh, its plain form, its turn -- and one loop over them for each of the two marks:
    # written out a piece at a time it was 1,800 words of program, and the card's cart did not fit)
    TOWN_T = cart.data(Table([w_ & 0xFFFFFFFF for tx_, tz_, m_, yaw_, fl_ in TOWN_AT for w_ in (tx_, tz_, m_, PIECE_FAR[m_], yaw_)]), "town_rows")
    assert all(fl_ == spec.OBJ_CULL | spec.OBJ_CART for *_, fl_ in TOWN_AT)
    _row = lambda k_: (f"load {int(TWP)}", f"push {k_}", "add", "loadi")
    for c_ in (TWN, TWR):
        tw_ = p.label("town")
        p.push(int(TOWN_T)).store(TWP).set(TWI, 0)
        p.mark(tw_)
        p.load(c_).push(1).emit("and", f"jz {tw_}_n")
        p.emit(*_row(2)).emit("loadi").store(TWD)
        p.load(TWV).load(TWD).push(0xFFFF).emit("and", "add").push(spec.CM_VMAX + 1).emit("lt", f"jz {tw_}_p")
        p.load(TWC).load(TWD).emit("shr 16", "add").push(spec.CM_FMAX + 1).emit("lt", f"jz {tw_}_p")
        p.load(TWV).load(TWD).push(0xFFFF).emit("and", "add").store(TWV)
        p.load(TWC).load(TWD).emit("shr 16", "add").store(TWC)
        p.object(NOBJ, _row(2), _row(0), 0, _row(1), _row(4), spec.OBJ_CULL | spec.OBJ_CART)
        p.emit(f"jmp {tw_}_n")
        p.mark(f"{tw_}_p")
        p.object(NOBJ, _row(3), _row(0), 0, _row(1), _row(4), spec.OBJ_CULL)
        p.mark(f"{tw_}_n")
        p.load(c_).emit("shr 1").store(c_)
        p.load(TWP).push(5).emit("add").store(TWP)
        p.addi(TWI, 1).load(TWI).push(len(TOWN_AT)).emit("lt", f"jz {tw_}_e", f"jmp {tw_}")
        p.mark(f"{tw_}_e")
kd_ = p.label("dkey")
KDX, KDZ = (KYX, KYZ) if L5 else (KX, KZ)
_cut = _cut_at()                           # (P102: no key in the palace's plaza; P112: not emitted)
p.load(KEY).emit(f"jz {kd_}_s", f"jmp {kd_}")
p.mark(f"{kd_}_s")
p.load(LVL).push(len(GATES)).emit("lt", f"jz {kd_}")
p.object(NOBJ, KEY_M, (f"load {int(KDX)}",),
         (f"load {spec.REG_FRAME}", "push 3", "mul", "push 63", "and", "push 400", "mul",
          f"push {int(0.85 * ONE)}", "add")                  # (it rises and drops)
         + ((f"load {int(KHIT)}", "push 1100", "mul", "add") if L2 else ()),   # (P34: struck, it leaps)
         (f"load {int(KDZ)}",),
         (f"load {spec.REG_FRAME}", "push 5", "mul", f"load {int(KNEAR)}", "push 4", "mul",
          "push 1", "add", "mul", "push 1023", "and"),       # (in reach: it spins fast,
         (f"load {int(KNEAR)}", "push 1", "eq")
         + ((f"load {int(KHIT)}", "push 0", "eq", "push 1", "xor", "or") if L2 else ())
         + ((f"load {int(LOCK)}",) + ((f"load {int(TSEL)}", f"push {NE}", "eq", "and") if L4 else ())
            + ((f"load {int(KEY)}", "push 0", "eq", "and") if L5 else ()) + ("or",)
            if L3 else ())
         + (f"push {spec.OBJ_EDGE}", "mul",                                       # outlined)
          f"push {spec.OBJ_CULL}", "or"))
p.object(NOBJ, SHADOW_M, (f"load {int(KDX)}",), 0, (f"load {int(KDZ)}",), 0, spec.OBJ_BLEND)
_cut_off(_cut)
p.mark(kd_)
p.object(NOBJ, SHADOW_M, (f"load {int(PX)}",), (f"load {int(GYC)}",), (f"load {int(PZ)}",),
         (f"load {int(HEAD)}",), spec.OBJ_BLEND)
if PALACE and os.environ.get("TND_THERE", "1") == "1":
    # P119: THE PALACE'S OWN since he played it against the cameras and said "the there one feels the best lets go
    # with that" (it was an experiment, its own cart; TND_THERE=0 is the palace before it). The player, 2026-12-01:
    # "improve immersion, need to feel like I'm there". Two things the room lacked, both blended, listed after
    # everything solid:
    #   EVERY BODY HAS ITS WEIGHT: his shadow's blot under each enemy the frame drew (only he had one);
    #   THE AIR HAS SOMETHING IN IT: twelve motes of ember light, ADDED to what is behind them (spec.BLEND_ADD:
    #   its first use here), each on its own slow way up through a box of eight units that goes where he goes --
    #   so they slide past the lens as he moves, nearer ones faster: the room's depth, seen.
    _there = _cut_at()                           # (the game's own program only: the start screen and the pause go without)
    if BODY_ROWS:                                # (R1: a blot under each body listed -- one loop)
        sh_ = p.label("eshadowr")
        p.set(ER_K, 0)
        p.mark(f"{sh_}_l")
        p.push(int(YSEEN)).load(ER_K).emit("add", "loadi", f"jz {sh_}_n")
        p.push(int(YREC)).load(ER_K).emit("add", "loadi").store(ER_R)
        p.object(NOBJ, SHADOW_M, (f"load {int(ER_R)}", "loadi"), (f"load {int(GYC)}",), (f"load {int(ER_R)}", "push 1", "add", "loadi"),
                 0, spec.OBJ_BLEND)
        p.mark(f"{sh_}_n")
        p.addi(ER_K, 1).load(ER_K).push(len(ENEMY)).emit("lt", f"jz {sh_}_e", f"jmp {sh_}_l")
        p.mark(f"{sh_}_e")
    for e_ in ([] if BODY_ROWS else ENEMY):
        sh_ = p.label("eshadow")
        p.load(int(YSEEN) + e_["k"]).emit(f"jz {sh_}")
        p.object(NOBJ, SHADOW_M, (f"load {int(e_['pos'])}",), (f"load {int(GYC)}",), (f"load {int(e_['pos']) + 1}",), 0, spec.OBJ_BLEND)
        p.mark(sh_)
    if os.environ.get("TND_DEMON") == "1":
        # AN EXPERIMENT (TND_DEMON=1), toward "the game should feel more tactical mature and demonic" (the
        # player, 2026-12-01): EVERY BODY THAT IS UP HAS EYES THAT BURN -- two slits of added red on its face,
        # turned with its own facing, so a body is read through the fog by where it is LOOKING: which of them
        # have turned to him. (From behind its own head hides them.)
        _ec = (255 << 16 | 40 << 8 | 20) | (16 << spec.BLEND_A_SHIFT) | (spec.BLEND_ADD << spec.BLEND_MODE_SHIFT)
        _ev, _ef = [], []
        for sx_ in (-0.062, 0.062):
            n0_ = len(_ev)
            _ev += [(sx_ - 0.034, 1.585, 0.125), (sx_ + 0.034, 1.585, 0.125), (sx_ + 0.034, 1.615, 0.125), (sx_ - 0.034, 1.615, 0.125)]
            _ef += [(n0_, n0_ + 1, n0_ + 2, _ec), (n0_, n0_ + 2, n0_ + 3, _ec)]
        EYES_M = int(cart.data(Mesh([int(round(c * ONE)) for v_ in _ev for c in v_], _ef), "palace_eyes"))
        # (one loop over a table of the bodies' cells: seven unrolled did not fit the program)
        EYE_T = cart.data(Table([c_ for e_ in ENEMY for c_ in (int(e_["st"]), int(e_["pos"]), int(EY) + e_["k"], int(e_["yaw"]))]), "palace_eye_cells")
        EI = cart.var("palace_eye_i")
        _ew = lambda k_: (f"load {int(EI)}", f"push {int(EYE_T) + k_}", "add", "loadi")
        ey_ = p.label("eyes")
        p.set(EI, 0)
        p.mark(ey_)
        p.emit(*_ew(0)).emit("loadi").push(1).emit("eq", f"jz {ey_}_n")
        p.object(NOBJ, EYES_M, _ew(1) + ("loadi",), _ew(2) + ("loadi",), _ew(1) + ("push 1", "add", "loadi"), _ew(3) + ("loadi",), spec.OBJ_BLEND)
        p.mark(f"{ey_}_n")
        p.addi(EI, 4).load(EI).push(4 * len(ENEMY)).emit("eq", f"jz {ey_}")
    _ms = 0.02
    _mc = ((210 << 16 | 80 << 8 | 255) if PAL_NEON else (255 << 16 | 150 << 8 | 70)) | (10 << spec.BLEND_A_SHIFT) | (spec.BLEND_ADD << spec.BLEND_MODE_SHIFT)
    MOTE_M = int(cart.data(Mesh([int(round(c * ONE)) for v_ in ((-_ms, -_ms, 0.0), (_ms, -_ms, 0.0), (_ms, _ms, 0.0), (-_ms, _ms, 0.0)) for c in v_],
                                [(0, 1, 2, _mc), (0, 2, 3, _mc)]), "palace_mote"))
    _rng = np.random.default_rng(118)
    _mt = []
    for i_ in range(12):                         # a mote: where it starts in the box, and its way a frame
        _mt += [int(v_) for v_ in _rng.integers(0, 1 << 19, 3)] + [int(_rng.integers(-90, 90)), int(_rng.integers(120, 420)), int(_rng.integers(-90, 90))]
    MOTE_T, MI = cart.data(Table([v_ & 0xFFFFFFFF for v_ in _mt]), "palace_motes"), cart.var("palace_mote_i")
    _mw = lambda k_: (f"load {int(MI)}", f"push {int(MOTE_T) + k_}", "add", "loadi")
    _box = lambda k_, me_: ((f"load {spec.REG_FRAME}",) + _mw(3 + k_) + ("mul",) + _mw(k_) + ("add", f"load {int(me_)}", "sub", f"push {(1 << 19) - 1}", "and",
                            f"push {1 << 18}", "sub", f"load {int(me_)}", "add"))
    ml_ = p.label("motes")
    p.set(MI, 0)
    p.mark(ml_)
    p.object(NOBJ, MOTE_M, _box(0, PX),
             (f"load {spec.REG_FRAME}",) + _mw(4) + ("mul",) + _mw(1) + ("add", f"push {(1 << 18) - 1}", "and", f"push {int(0.15 * ONE)}", "add"),
             _box(2, PZ), (f"load {spec.CAM_YAW}",), spec.OBJ_BLEND)
    p.addi(MI, 6).load(MI).push(72).emit("eq", f"jz {ml_}")
    if os.environ.get("TND_SIGIL", "1") == "1":
        # P122: THE SEAL (the player's direction, section 5: "luminous inscriptions and technological sigils ...
        # religious iconography whose original meaning has been forgotten"; of the colours, "i like the old red
        # better"). An octagon of crimson script set in the plaza's floor about its middle, turning once in
        # seventeen seconds: one texture page (four glyphs, made here: each mirrored down its middle, as a seal's
        # letters are), eight quads, two glyphs to a quad -- ADDED to the floor, so it burns and does not cover.
        # The first texture the palace has used, and the crown at anchors (spec.TEX_ANCHOR) its first use on glass.
        _sg = np.random.default_rng(122)
        _pg = np.zeros((32, 32), np.int64)
        for q_ in range(4):
            oy_, ox_ = 16 * (q_ // 2), 16 * (q_ % 2)
            _pg[oy_ + 1, ox_:ox_ + 16] = _pg[oy_ + 14, ox_:ox_ + 16] = 2          # the band's rules, above and below
            for _ in range(5):                                                   # strokes, half a glyph, mirrored
                x_, y_ = int(_sg.integers(2, 8)), int(_sg.integers(3, 12))
                dx_, dy_ = [(1, 0), (0, 1), (1, 1), (1, -1)][int(_sg.integers(0, 4))]
                for t_ in range(int(_sg.integers(3, 7))):
                    xx_, yy_ = x_ + dx_ * t_, y_ + dy_ * t_
                    if 1 <= xx_ <= 7 and 3 <= yy_ <= 12:
                        _pg[oy_ + yy_, ox_ + xx_] = _pg[oy_ + yy_, ox_ + 15 - xx_] = 3
        _pal = {0: 0, 2: (14 << 10) | (1 << 5) | 2, 3: (31 << 10) | (4 << 5) | 5}
        _lv = [np.vectorize(_pal.get)(_pg)]
        for _ in range(3):                                                       # the smaller levels: the brighter of four
            a_ = _lv[-1]; _lv.append(np.maximum.reduce([a_[0::2, 0::2], a_[1::2, 0::2], a_[0::2, 1::2], a_[1::2, 1::2]]))
        _tx = [int(v_) for l_ in _lv for v_ in l_.reshape(-1)]
        assert len(_tx) == 2 * spec.TEX_WORDS
        SIGIL_PG = cart.data(Table([_tx[2 * i_] | _tx[2 * i_ + 1] << 16 for i_ in range(spec.TEX_WORDS)]), "palace_seal_page")
        if BEST:                               # (B3: the boot's reader was written before the page had a place)
            _n = 0
            for i_, ln_ in enumerate(p_main._out):
                if ln_.strip() in ("push 7777001", "push 7777002"):
                    v_ = int(SIGIL_PG) if ln_.strip().endswith("1") else int(BOOT_IMG) + int(SIGIL_PG) - FILM_LO
                    assert v_ < (1 << 23)
                    p_main._out[i_] = ln_.replace(ln_.strip(), f"push {v_}")
                    _n += 1
            assert _n == 2, _n
        cart.boot(spec.TEX_SRC, int(SIGIL_PG))          # (into page 0, before every paint: nothing else in the palace has one)
        cart.boot(spec.TEX_ANCHOR, 1)
        _sv, _su, _sf = [], [], []
        _sc = (16 << spec.BLEND_A_SHIFT) | (spec.BLEND_ADD << spec.BLEND_MODE_SHIFT)
        R0_, R1_ = 4.9, 6.5
        SEAL_ARC, SEAL_RAD = (int(v_) for v_ in os.environ.get("TND_SEALCUT", "4,1").split(","))
        SEAL_LIFT = float(os.environ.get("TND_SEALLIFT", "0.03"))
        for k_ in range(8):
            a0_, a1_ = 2 * np.pi * k_ / 8, 2 * np.pi * (k_ + 1) / 8
            v0_ = 0 if k_ % 2 == 0 else 16
            n0_ = len(_sv)
            # (P124, the player: "the missing sigil peice is on on certain tiles". MEASURED on his 8.7 minutes: the
            #  floor hid 45% of its pixels. A pixel's depth is the vertex's own, laid flat across the triangle, and
            #  that errs FARTHER the larger the triangle -- the seal's long pieces erred more than the floor's
            #  squares under them and lost to them, square by square. Cut smaller than the floor's, it errs less.)
            for i_ in range(SEAL_ARC):
                for j_ in range(SEAL_RAD):
                    n0_ = len(_sv)
                    for ti_, tj_ in ((i_, j_), (i_ + 1, j_), (i_ + 1, j_ + 1), (i_, j_ + 1)):
                        a_ = a0_ + (a1_ - a0_) * ti_ / SEAL_ARC
                        r_ = R0_ + (R1_ - R0_) * tj_ / SEAL_RAD
                        _sv.append((r_ * np.cos(a_), SEAL_LIFT, r_ * np.sin(a_)))
                        _su.append(int(round(31 * ti_ / SEAL_ARC)) | (v0_ + int(round(15 * (1 - tj_ / SEAL_RAD)))) << 8)
                    _sf += [(n0_, n0_ + 1, n0_ + 2, _sc), (n0_, n0_ + 2, n0_ + 3, _sc)]
        SEAL_M = int(cart.data(Mesh([int(round(c_ * ONE)) for v_ in _sv for c_ in v_], _sf, uvs=_su), "palace_seal"))
        _scx, _scz = lab_xz(0.0, 0.0)
        p.object(NOBJ, SEAL_M, lambda h: h.push32(_scx), 0, lambda h: h.push32(_scz),    # (P124: on the floor, not
                 # at the height of what HE stands on -- a crate lifted the whole seal with him)
                 (f"load {spec.REG_FRAME}", "push 1023", "and"), spec.OBJ_TEX | spec.OBJ_LODSPAN | spec.OBJ_BLEND)
    for g_, n_ in list(zip(getattr(p, "progs", None) or (p,), _there))[1:]:
        del g_._out[n_:]
# P34: THE SIGHT (the player, of the movement: "I should be able to have
# accurate prediction of where I'll land or be" -- and the gun "more
# tactical too"). B down, the line the shot WILL take is drawn: its way
# the pad's from his steering (no pad: his body's) -- what the launch
# does -- and its end where RAY says that line meets the town. A bead
# for each round in the gun, spaced evenly along it, and a point on the
# place it lands: red, and white-hot once the shot is charged.
sg_ = p.label("sight")
p.load(KHIT).emit(f"jz {sg_}_k")
p.addi(KHIT, -1)
p.mark(f"{sg_}_k")
# P84 (the player: "i think down in running should for shooting from high up, i was finding this thing where
# jumping and firing could be linked to where you'll be landing. that way you can jump and hit some one from
# above"; his tape: a round from the air took something off a body 12% of the time, from the ground 78% -- it
# left level, over their heads): IN THE RUN'S AIR, DOWN HELD, THE GUN IS ON WHERE HE WILL LAND -- the laser
# goes down to it, and the round with it, to a standing body's middle there
ad_ = p.label("aimdown")
p.set(YAD, 0)
p.load(F["sty"]).push(1).emit("eq", f"jz {ad_}_z" if PALACE else f"jz {ad_}")
# P124 (the player: "being able to point down when run gunning to hurt grounded enemies, like slide any
# that get hit"): ON THE GROUND, DOWN HELD, THE GUN POINTS DOWN -- its line ends on the floor ahead (YAD
# 2), and what lies on it there is struck, chosen or not.
# P125 (the player: "the gun down should be like a hold key where the longer you hold it the closer it
# gets the to players feet. this way the game you have to hold it to commit to something local"): the
# floor it ends on comes in from GD_FAR to GD_NEAR over GD_N frames of Down held (YDH)
p.load(F["py"]).emit(f"jz {ad_}_gd")
p.set(YDH, 0).set(YEX, 0).emit(f"jmp {ad_}_air")
p.mark(f"{ad_}_gd")
p.emit("load 1").push(spec.PAD_DOWN).emit("and", f"jz {ad_}_z")
p.load(YAW).store(YADH).set(YAD, 2).set(YEX, 0)
# (R1, the player: "no slow hold" -- P125's hold, the floor coming in over 48 frames, is gone: with nobody
#  down in his sight the line ends a close shot's reach ahead at once, as P124 had it)
p.push32(CQ_REACH).store(YDR)
# ASCENSION R1 (the player: "maybe for the down held it can just target the first enemy on the ground nearest
# on line of sight"): THE GUN DOWN FINDS THE NEAREST BODY THAT LIES -- down, not out, drawn last frame (in
# his sight), within 50 degrees of the way he runs and GD_FAR of him -- and its line ends on it, the round
# with it. None: CQ_REACH ahead.
gt_ = p.label("downtgt")
p.push32(int(GD_FAR / ONE * GD_FAR)).store(W["d2"]).set(W["k"], -1)
sin_of(p, cell=YAW)
p.emit("dup").push(0).emit("swap", "sub").store(W["bx"])                        # fx = -sin
sin_of(p, 256, cell=YAW)
p.store(W["bz"]).emit("drop")                                                    # fz = cos
for e_ in ENEMY:
    n_ = f"{gt_}_{e_['k']}"
    p.load(e_["st"]).push(2).emit("eq", f"jz {n_}")                             # down
    p.push(0).load(e_["hp"]).emit("lt", f"jz {n_}")                             # ...not out
    p.load(int(YSEEN) + e_["k"]).emit(f"jz {n_}")                               # ...in his sight
    p.load(int(e_["pos"])).load(PX).emit("sub").store(W["x"])
    p.load(int(e_["pos"]) + 1).load(PZ).emit("sub").store(W["z"])
    p.load(W["x"]).load(W["bx"]).emit("mulq").load(W["z"]).load(W["bz"]).emit("mulq", "add", "dup").store(W["dc"])
    p.push(0).emit("swap", "lt", f"jz {n_}")                                    # ahead
    p.load(W["x"]).load(W["bz"]).emit("mulq").load(W["z"]).load(W["bx"]).emit("mulq", "sub", "dup", "mulq")
    p.load(W["dc"]).emit("dup", "mulq").push32(GD_TAN2).emit("mulq", "lt", f"jz {n_}")   # in the cone
    p.load(W["x"]).emit("dup", "mulq").load(W["z"]).emit("dup", "mulq", "add", "dup")
    p.load(W["d2"]).emit("lt", f"jz {n_}_f")                                    # the nearest so far
    p.store(W["d2"]).set(W["k"], e_["k"])
    p.load(int(e_["pos"])).store(EXX).load(int(e_["pos"]) + 1).store(EXZ)
    p.load(W["x"]).store(W["qx"]).load(W["z"]).store(W["qz"]).emit(f"jmp {n_}")
    p.mark(f"{n_}_f")
    p.emit("drop")
    p.mark(n_)
p.load(W["k"]).push(0).emit("lt", f"jz {gt_}_on")
# (X1, the player: "on the down running gun, it should only do the target execution shot": nobody lying in
#  his sight, the gun is not down -- level, as without Down)
p.set(YAD, 0).emit(f"jmp {ad_}")
p.mark(f"{gt_}_on")
p.set(YEX, 1).load(W["k"]).store(EXK)
p.load(F["brg"]).store(LS1).emit(f"call {L_YAW}")
p.load(F["brg"]).store(YADH).load(LS1).store(F["brg"])                      # its way
for q_ in (W["qx"], W["qz"]):                                                # its distance, nearly:
    p.load(q_).emit("abs")                                                   # max + 3/8 min
p.emit("over", "over", "lt", f"jz {gt_}_m")
p.emit("swap")
p.mark(f"{gt_}_m")
p.push(int(0.375 * ONE)).emit("mulq", "add").store(YDR)
p.emit(f"jmp {ad_}")
p.mark(f"{ad_}_z")
p.set(YDH, 0).set(YEX, 0).emit(f"jmp {ad_}")
p.mark(f"{ad_}_air")
p.load(F["py"]).emit(f"jz {ad_}")
if KIN_AIR:                                # (K1: hung with the body he threw up, his round is LEVEL, for it)
    p.load(KHG).emit(f"jz {ad_}_kh", f"jmp {ad_}")
    p.mark(f"{ad_}_kh")
p.load(LNDON).emit(f"jz {ad_}")
# (P90, the player: "on running the jump flip shooting lazer should be on the jump landing" -- P84 asked
# Down for it, and in his next thirteen minutes 7 of 47 rounds from the air had it: no Down)
p.load(LNDX).load(PX).emit("sub").store(W["qx"]).load(LNDZ).load(PZ).emit("sub").store(W["qz"])
p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").push(int(0.25 * ONE)).emit("lt", f"jz {ad_}_f", f"jmp {ad_}")
p.mark(f"{ad_}_f")
p.load(F["brg"]).store(LS1).emit(f"call {L_YAW}")
p.load(F["brg"]).store(YADH).load(LS1).store(F["brg"])
p.set(YAD, 1)
p.mark(ad_)
p.load(F["py"]).push(GUN_Y).emit("add").store(W["oy"])
p.load(LOCK).emit(f"jz {sg_}_y")
p.push(int(SPOTY)).load(SPOT).emit("add", "loadi").store(W["oy"])
p.mark(f"{sg_}_y")
p.load(F["py"]).push(HAND_UP).emit("add").store(SGY)
p.load(HNDON).emit(f"jz {sg_}_hy")
p.load(int(HNDW) + 1).store(SGY)
p.mark(f"{sg_}_hy")
p.load(SGY).store(W["oy"])
p.load(LOCK).emit(f"jz {sg_}_ly")
p.load(TGTY).store(W["oy"])
p.mark(f"{sg_}_ly")
p.load(YAD).emit(f"jz {sg_}_ad")
aim_floor_y(p)                    #  the yellow target": it ends ON the mark -- or, Down, on the floor)
p.store(W["oy"])
p.mark(f"{sg_}_ad")
p.load(GT["shoot"]).emit(f"jz {sg_}")
# P90 (the player: "flip shooting making sure to follow the target with laser"): in a flip his upper half is
# the flip's and his hand is not "out" -- and the laser went off for the whole of it. With the gun's button
# held it stays, from his hand's height
p.load(HNDON).load(F["evf"]).emit("or", f"jz {sg_}")
#                                               (P35, the player: "the targeting should
p.load(GC["shoot"]).load(RLD).emit("or", f"jz {sg_}_c", f"jmp {sg_}")   # really only show in slow motion")
p.mark(f"{sg_}_c")
p.load(HEAD).store(W["head"])
p.load(AIMED)
p.load(LOCK).emit("or")
p.emit(f"jz {sg_}_a")
p.load(LOCK).emit(f"jz {sg_}_h")
p.load(LBRG).store(W["head"])
p.emit(f"jmp {sg_}_h")
p.mark(f"{sg_}_a")
# P83 (the player: "making aure the laser is fixed when slow mo shooting in running"; scripted: Left held in
# the run, the laser stood an eighth of a turn off his heading the whole turn -- the pad's way, which in the
# tank is where the gun snaps): in the run the pad STEERS him; the laser is his heading's, and so is the round
p.load(F["sty"]).push(2).emit("eq", f"jz {sg_}_bx")
p.load(YAW).store(W["head"]).emit(f"jmp {sg_}_h")
p.mark(f"{sg_}_bx")
p.load(F["sty"]).push(1).emit("eq", f"jz {sg_}_ar")
p.load(YAD).emit(f"jz {sg_}_h")
p.load(YADH).store(W["head"]).emit(f"jmp {sg_}_h")              # (P84: Down held in the air: the way to where he lands)
p.mark(f"{sg_}_ar")
held(15)
p.emit(f"jz {sg_}_h")
p.push(int(OCTANT)).emit("load 1").push(15).emit("and", "add", "loadi")
p.load(YAW).emit("add").push(1023).emit("and").store(W["head"])
p.mark(f"{sg_}_h")
p.emit(f"call {L_RAY}")
# P117: in a flip the laser is DRAWN from his hand, to where the round's own ray ends. The round is not
# touched: its ray is kept on the stack and put back when the laser is listed.
fh = p.label("fliphand")
p.set(YFH, 0)
if PIN_ON:
    # L1: THE LASER, PINPOINT (above, at PIN_ON) -- his hand out: from the muzzle, to the spot he has chosen (or,
    # nothing chosen, to where the round's own ray ends). The round's ray is kept and put back, as a flip's is.
    p.load(HNDON).emit(f"jz {fh}_t")
    if FILM:                                           # (not under his title film: the list is as it was)
        p.load(OLDF).emit(f"jz {fh}_pin", f"jmp {fh}")
        p.mark(f"{fh}_pin")
    p.set(YFH, 1)
    for c_ in (RAY["ox"], RAY["oz"], RAY["dx"], RAY["dz"], RAY["len"], W["head"]):
        p.load(c_)
    p.load(RAY["ox"]).load(RAY["dx"]).load(RAY["len"]).emit("mulq", "add").store(W["bx"])
    p.load(RAY["oz"]).load(RAY["dz"]).load(RAY["len"]).emit("mulq", "add").store(W["bz"])
    p.load(LOCK).emit(f"jz {fh}_nl")
    p.push(-1).load(TSEL).emit("lt").load(TSEL).push(NE).emit("lt", "and", f"jz {fh}_nl")
    p.load(TGTX).store(W["bx"]).load(TGTZ).store(W["bz"])                 # (the body he has chosen: its own middle)
    # ...AND ITS LEAN (the player, of the laser on the enemy: "need to be more towards center"): a body is drawn
    # TILTED by its own lean (lab_tilt: struck, reeling, squared up), so its chest and head stand off the upright
    # line over its feet -- by the spot's height times the lean's sine, the way it faces. The laser ends there.
    LZ_T, LZ_Y, LZ_O = cart.var("laser_lean"), cart.var("laser_lean_yaw"), cart.var("laser_lean_off")
    p.push(int(ETL)).load(TSEL).emit("add", "loadi").store(LZ_T)
    p.push(int(YREC)).load(TSEL).emit("add", "loadi").push(REC_OFF["yaw"]).emit("add", "loadi").store(LZ_Y)
    sin_of(p, cell=LZ_T)
    p.push(int(SPOTY)).load(SPOT).emit("add", "loadi").emit("mulq").push(LASER_LEAN_SIGN).emit("mul").store(LZ_O)
    sin_of(p, cell=LZ_Y)
    p.load(LZ_O).emit("mulq").load(W["bx"]).emit("swap", "sub").store(W["bx"])          # (ahead = (-sin, cos))
    sin_of(p, 256, cell=LZ_Y)
    p.load(LZ_O).emit("mulq").load(W["bz"]).emit("add").store(W["bz"])
    # ...AND THE SIDE OF IT THAT FACES THE LENS. A line to a body's middle is seen only as far as its skin, and
    # from over his shoulder that is the side nearer the gun: the laser stopped at the body's edge. It ends
    # instead on the skin the LENS sees the middle through -- the body's own half-width (the spot's: a head, a
    # chest, a thigh) from its middle toward the lens -- so on the glass it lies on the middle.
    LZ_R = cart.data(Table([int(v_ * ONE) for v_ in (0.085, 0.125, 0.075)]), "laser_half_width")
    # (and its height on the body: the head's own middle, the CHEST for the body -- the round's own spot is the
    #  belt -- and the thigh)
    LZ_DY = cart.data(Table([int(v_ * ONE) for v_ in (-0.03, 0.11, 0.08)]), "laser_spot_dy")
    p.load(W["oy"]).push(int(LZ_DY)).load(SPOT).emit("add", "loadi", "add").store(W["oy"])
    LZ_B = cart.var("laser_keep_brg")
    p.load(F["brg"]).store(LZ_B)
    p.load(spec.CAM_X).load(W["bx"]).emit("sub").store(W["qx"]).load(spec.CAM_Z).load(W["bz"]).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).store(LZ_Y).load(LZ_B).store(F["brg"])
    p.push(int(LZ_R)).load(SPOT).emit("add", "loadi").store(LZ_O)
    sin_of(p, cell=LZ_Y)
    p.load(LZ_O).emit("mulq").load(W["bx"]).emit("swap", "sub").store(W["bx"])
    sin_of(p, 256, cell=LZ_Y)
    p.load(LZ_O).emit("mulq").load(W["bz"]).emit("add").store(W["bz"])
    p.mark(f"{fh}_nl")
    p.load(int(HNDW)).load(F["ps"]).push(int(MUZZLE_F * ONE)).emit("mulq", "sub").store(RAY["ox"])   # ahead = (-sin, cos)
    p.load(int(HNDW) + 2).load(F["pc"]).push(int(MUZZLE_F * ONE)).emit("mulq", "add").store(RAY["oz"])
    p.load(int(HNDW) + 1).push(int(MUZZLE_UP * ONE)).emit("add").store(SGY)
    p.emit(f"jmp {fh}_rc")
else:
    p.load(HNDON).emit(f"jz {fh}_t", f"jmp {fh}")
p.mark(f"{fh}_t")
p.load(F["evf"]).emit(f"jz {fh}")
p.load(POSE).push(base["flip_fwd"]).emit("sub").store(LS0)
p.push(-1).load(LS0).emit("lt").load(LS0).push(FLIPHAND_N).emit("lt", "and", f"jz {fh}")
p.push(int(FLIPHAND_T)).load(LS0).emit("add", "loadi").store(LS0)
p.set(YFH, 1)
for c_ in (RAY["ox"], RAY["oz"], RAY["dx"], RAY["dz"], RAY["len"], W["head"]):
    p.load(c_)                                                  # (the round's ray: back below)
# where the ray ends
p.load(RAY["ox"]).load(RAY["dx"]).load(RAY["len"]).emit("mulq", "add").store(W["bx"])
p.load(RAY["oz"]).load(RAY["dz"]).load(RAY["len"]).emit("mulq", "add").store(W["bz"])
# his hand: right and ahead turned by his heading, up from his feet
p.load(LS0).emit("shl 22", "shr 22", "shl 9").store(LS1)
p.load(LS0).emit("shl 2", "shr 22", "shl 9").store(LS2)
p.load(LS0).emit("shl 12", "shr 22", "shl 9").load(F["py"]).emit("add").load(GYC).emit("add").store(SGY)
p.load(LS1).load(F["pc"]).emit("mulq").load(LS2).load(F["ps"]).emit("mulq", "sub").load(PX).emit("add").store(RAY["ox"])
p.load(LS1).load(F["ps"]).emit("mulq").load(LS2).load(F["pc"]).emit("mulq", "add").load(PZ).emit("add").store(RAY["oz"])
p.mark(f"{fh}_rc")
p.load(W["bx"]).load(RAY["ox"]).emit("sub").store(W["qx"]).load(W["bz"]).load(RAY["oz"]).emit("sub").store(W["qz"])
p.load(F["brg"]).store(LS1).emit(f"call {L_YAW}")
p.load(F["brg"]).store(W["head"]).load(LS1).store(F["brg"])
sin_of(p, cell=W["head"])
p.push(0).emit("swap", "sub").store(RAY["dx"])
sin_of(p, 256, cell=W["head"])
p.store(RAY["dz"])
p.load(W["qx"]).load(RAY["dx"]).emit("mulq").load(W["qz"]).load(RAY["dz"]).emit("mulq", "add").store(RAY["len"])
p.mark(fh)
# THE LASER: from his hand to where the round will land. Its slope
# is rise over run; its pitch the angle of that (s / (1 + 0.28 s^2),
# good to a third of a degree); each piece is put where the line is.
p.push(int(0.75 * ONE)).load(RAY["len"]).emit("lt", f"jz {sg_}_lr" if PALACE else f"jz {sg_}_d")
p.load(W["oy"]).load(SGY).emit("sub").store(DVR).load(RAY["len"]).store(DVD).emit(f"call {L_QDIV}")
p.load(DVQ).store(SGD)
p.load(SGD).store(DVR)
p.load(SGD).emit("dup", "mulq").push(int(0.28 * ONE)).emit("mulq").push(ONE).emit("add").store(DVD).emit(f"call {L_QDIV}")
p.push(0).load(DVQ).push(163).emit("mul", "shr 16", "sub").push(1023).emit("and").store(LS0)
sin_of(p, 256, cell=LS0)
p.store(LS1)
p.load(RAY["len"]).store(W["d2"]).set(LS2, 0)
# (P124: the seven pieces from a table, in one loop -- the program had no room for the run's gun down. The
#  pieces halve, 8 units to an eighth: the piece's run is the last one's over two)
LZT, LZI, LZK = cart.data(Table([m_ for _, m_ in LASER]), "palace_laser_t"), cart.var("palace_laser_i"), cart.var("palace_laser_k")
lz = p.label("laserloop")
p.push(int(LZT)).store(LZI)
p.push32(LASER[0][0]).load(LS1).emit("mulq").store(LZK)
p.mark(lz)
p.load(W["d2"]).load(LZK).emit("lt", f"jz {lz}_go", f"jmp {lz}_nx")
p.mark(f"{lz}_go")
p.object(NOBJ, (f"load {int(LZI)}", "loadi"), (f"load {int(RAY['ox'])}", f"load {int(RAY['dx'])}", f"load {int(LS2)}", "mulq", "add"),
         (f"load {int(SGY)}", f"load {int(SGD)}", f"load {int(LS2)}", "mulq", "add"),
         (f"load {int(RAY['oz'])}", f"load {int(RAY['dz'])}", f"load {int(LS2)}", "mulq", "add"),
         (f"load {int(W['head'])}", f"load {int(LS0)}", "shl 10", "or"), 0)
p.load(LS2).load(LZK).emit("add").store(LS2).load(W["d2"]).load(LZK).emit("sub").store(W["d2"])
p.mark(f"{lz}_nx")
p.load(LZK).emit("shr 1").store(LZK)
p.load(LZI).push(1).emit("add", "dup").store(LZI).push(int(LZT) + len(LASER)).emit("lt", f"jz {lz}_e", f"jmp {lz}")
p.mark(f"{lz}_e")
for len_, mesh_ in (() if PALACE else LASER):
    lz = p.label("laser")
    p.push32(len_).load(LS1).emit("mulq").store(W["k"])
    p.load(W["d2"]).load(W["k"]).emit("lt", f"jz {lz}_go", f"jmp {lz}")
    p.mark(f"{lz}_go")
    p.object(NOBJ, mesh_, (f"load {int(RAY['ox'])}", f"load {int(RAY['dx'])}", f"load {int(LS2)}", "mulq", "add"),
             (f"load {int(SGY)}", f"load {int(SGD)}", f"load {int(LS2)}", "mulq", "add"),
             (f"load {int(RAY['oz'])}", f"load {int(RAY['dz'])}", f"load {int(LS2)}", "mulq", "add"),
             (f"load {int(W['head'])}", f"load {int(LS0)}", "shl 10", "or"), 0)
    p.load(LS2).load(W["k"]).emit("add").store(LS2).load(W["d2"]).load(W["k"]).emit("sub").store(W["d2"])
    p.mark(lz)
p.mark(f"{sg_}_lr")
p.load(YFH).emit(f"jz {sg_}_d")
for c_ in (W["head"], RAY["len"], RAY["dz"], RAY["dx"], RAY["oz"], RAY["ox"]):
    p.store(c_)
p.emit(f"jmp {sg_}_d")
p.push(6)
knob(p, "mag")
p.emit(f"jz {sg_}_n", "drop")
knob(p, "mag")
p.load(SHOTS).emit("sub")
p.mark(f"{sg_}_n")
p.store(W["k"])
p.push(0).load(W["k"]).emit("lt", f"jz {sg_}_d")
p.push(int(INVN)).load(W["k"]).emit("add", "loadi").load(RAY["len"]).emit("mulq").store(W["d2"])
p.push(int(INVN)).load(W["k"]).emit("add", "loadi").load(W["oy"]).load(SGY).emit("sub", "mulq").store(SGD)
for me, d_, at, st_ in ((RAY["ox"], "dx", "bx", "qx"), (RAY["oz"], "dz", "bz", "qz")):
    p.load(RAY[d_]).load(W["d2"]).emit("mulq").store(W[st_]).load(me).store(W[at])
p.mark(f"{sg_}_l")
for at, st_ in (("bx", "qx"), ("bz", "qz")):
    p.load(W[at]).load(W[st_]).emit("add").store(W[at])
p.load(SGY).load(SGD).emit("add").store(SGY)
p.object(NOBJ, SBEAD_M if LAB else BEAD_M, (f"load {int(W['bx'])}",), (f"load {int(SGY if LAB else W['oy'])}",),
         (f"load {int(W['bz'])}",), (f"load {spec.REG_FRAME}", "push 37", "mul", "push 1023", "and"), 0)
p.addi(W["k"], -1).load(W["k"]).emit(f"jz {sg_}_d", f"jmp {sg_}_l")
p.mark(f"{sg_}_d")
p.load(RAY["hit"]).emit(f"jz {sg_}")
p.emit(f"jmp {sg_}")                      # the target, that is only on hit": the laser is the whole sight)

def dot_mesh(h):
    dm = h.label("dotm")
    h.push(SDOT_M if LAB else DOT_M).push(CHARGE - 1).load(GT["shoot"]).emit("lt", f"jz {dm}")
    h.emit("drop").push(SHOT_M if LAB else HOT_M)
    h.mark(dm)
p.object(NOBJ, dot_mesh, (f"load {int(RAY['x'])}",), (f"load {int(W['oy'])}",),
         (f"load {int(RAY['z'])}",),
         (f"load {spec.REG_FRAME}", "push 29", "mul", "push 1023", "and", "dup", "shl 10", "or"), 0)
p.mark(sg_)
lm_ = p.label("lockmark")
p.load(LOCK).emit(f"jz {lm_}")
def mark_x(h):
    sin_of(h, cell=LBRG)
    h.push(int(0.45 * ONE)).emit("mulq").load(TGTX).emit("add")

def mark_z(h):
    sin_of(h, 256, cell=LBRG)
    h.push(int(0.45 * ONE)).emit("mulq").load(TGTZ).emit("swap", "sub")
p.mark(lm_)
for i_, B_ in enumerate(BUL):               # the bullets: each a streak along its way
    nb = p.label("dbul")
    p.load(B_["rem"]).emit(f"jz {nb}")
    p.object(NOBJ, BULLET_M,
             (f"load {int(B_['ex'])}", f"load {int(B_['dx'])}", f"load {int(B_['rem'])}", "mulq", "sub"),
             (f"load {int(B_['y'])}",)
             + ((f"load {int(BSL) + i_}", f"load {int(B_['rem'])}", "mulq", "sub") if LAB else ()),   # (P46: up or down its slope)
             (f"load {int(B_['ez'])}", f"load {int(B_['dz'])}", f"load {int(B_['rem'])}", "mulq", "sub"),
             (f"load {int(B_['yaw'])}",)
             + (("push 0", f"load {int(BSL) + i_}", "push 163", "mul", "shr 16", "sub", "push 1023", "and", "shl 10", "or")
                if LAB else ()), 0)
    p.mark(nb)
# V2: THE PIECES -- flying (live 1): on by their pace, falling, a bounce off the floor that takes most of it, turning;
# still in the air while the world is stopped; lying (live 2) once a bounce leaves them almost nothing. Drawn while
# the list has room (the spark's two kept)
sd_ = p.label("stains")                    # (B1: the stains, flat on the floor, each turned by its place in the ring)
p.set(STI, 0)
p.mark(f"{sd_}_l")
p.load(STI).emit("shl 1").push(int(STN_)).emit("add").store(STQ)
p.load(STQ).emit("loadi", f"jz {sd_}_n")
p.load(NOBJ).push(OL_CAP - 12).emit("lt", f"jz {sd_}_n")                  # (the pieces' and the spark's room kept)
p.object(NOBJ, STAIN_M, (f"load {int(STQ)}", "loadi"), 0, (f"load {int(STQ)}", "push 1", "add", "loadi"),
         (f"load {int(STI)}", "push 137", "mul", "push 1023", "and"), 0)
p.mark(f"{sd_}_n")
p.addi(STI, 1).load(STI).push(ST_N).emit("lt", f"jz {sd_}_e", f"jmp {sd_}_l")
p.mark(f"{sd_}_e")
fp_ = p.label("chunks")
p.set(FRI, 0)
p.mark(f"{fp_}_l")
p.load(FRI).push(FR_W).emit("mul").push(int(FRP_)).emit("add").store(FRQ)
p.load(FRQ).push(7).emit("add", "loadi", f"jz {fp_}_n")
p.load(FRQ).push(7).emit("add", "loadi").push(1).emit("eq", f"jz {fp_}_d")
p.load(F["stop"]).emit(f"jz {fp_}_m", f"jmp {fp_}_d")
p.mark(f"{fp_}_m")
for k_ in range(3):
    p.load(FRQ).push(k_).emit("add", "loadi").load(FRQ).push(3 + k_).emit("add", "loadi").emit("add")
    p.load(FRQ).push(k_).emit("add", "storei")
p.load(FRQ).push(4).emit("add", "loadi").push(int(0.011 * ONE)).emit("sub").load(FRQ).push(4).emit("add", "storei")
p.load(FRQ).push(6).emit("add", "loadi").push(41).emit("add").load(FRQ).push(6).emit("add", "storei")
p.load(FRQ).push(1).emit("add", "loadi").push(int(0.06 * ONE)).emit("lt", f"jz {fp_}_d")      # (at the floor)
p.push(int(0.06 * ONE)).load(FRQ).push(1).emit("add", "storei")
p.load(FRQ).push(4).emit("add", "loadi").push(-int(0.3 * ONE)).emit("mulq").load(FRQ).push(4).emit("add", "storei")
for k_ in (3, 5):
    p.load(FRQ).push(k_).emit("add", "loadi").push(int(0.45 * ONE)).emit("mulq").load(FRQ).push(k_).emit("add", "storei")
p.load(FRQ).push(4).emit("add", "loadi").push(int(0.03 * ONE)).emit("lt", f"jz {fp_}_d")     # (nothing left: it lies)
p.push(2).load(FRQ).push(7).emit("add", "storei")
p.mark(f"{fp_}_d")
p.load(NOBJ).push(OL_CAP - 3).emit("lt", f"jz {fp_}_n")
p.object(NOBJ, FRAG_M, (f"load {int(FRQ)}", "loadi"), (f"load {int(FRQ)}", "push 1", "add", "loadi"),
         (f"load {int(FRQ)}", "push 2", "add", "loadi"),
         (f"load {int(FRQ)}", "push 6", "add", "loadi", "dup", "push 1023", "and", "swap", "push 3", "mul",
          "push 1023", "and", "shl 10", "or"), spec.OBJ_CULL)
p.mark(f"{fp_}_n")
p.addi(FRI, 1).load(FRI).push(FR_N).emit("lt", f"jz {fp_}_e", f"jmp {fp_}_l")
p.mark(f"{fp_}_e")
# P15: the spark, last in the list, while its frames last
sk_ = p.label("spark")
p.load(int(SPK) + 3).emit(f"jz {sk_}")
p.addi(int(SPK) + 3, -1)
for turn in (0, 1):
    p.object(NOBJ, (f"load {int(SPKM)}",) if L2 else SPARK_M, (f"load {int(SPK)}",), (f"load {int(SPK) + 1}",),
             (f"load {int(SPK) + 2}",),
             (f"load {int(SPK) + 3}", f"push {150 + 21 * turn}", "mul",
              f"push {turn * 300}", "add", "push 1023", "and",
              f"load {int(SPK) + 3}", f"push {97 + 60 * turn}", "mul", "push 1023", "and",
              "shl 10", "or"),
             0)
p.mark(sk_)
ol_count(p)

p = p_main                           # (the intro has no style, no HUD)
# ---- the style meter's frame: bleed, rank, best ------------------------------
_sm0 = [len(g_._out) for g_ in (p_main, q, pz)]
sb = p.label("sbleed")
p.load(YFL).emit(f"jz {sb}_lt", f"jmp {sb}")
p.mark(f"{sb}_lt")
p.load(F["dead"]).emit(f"jz {sb}_a", f"jmp {sb}")
p.mark(f"{sb}_a")
p.load(F["skip"]).emit(f"jz {sb}_k", f"jmp {sb}")    # (not while FOCUS holds the world)
p.mark(f"{sb}_k")
for i_ in range(3):
    p.load(int(MPT) + i_).push(M_BLEED).emit("sub", "maxi 0").store(int(MPT) + i_)
p.addi(SY["idle"], 1)
# THE METER COOLS, IT DOES NOT DROP (P17, kept): 0.25 a frame after a
# second idle, 0.75 after two -- it bled 0.6 after 45 frames and 2.2 after
# 90, and the second tape spent three minutes at D
p.push(120).load(SY["idle"]).emit("lt", f"jz {sb}_45")
p.load(SY["pts"]).push(12).emit("sub").store(SY["pts"])      # 0.75 a frame
p.set(SY["combo"], 0).emit(f"jmp {sb}_c")
p.mark(f"{sb}_45")
p.push(60).load(SY["idle"]).emit("lt", f"jz {sb}")
p.load(SY["pts"]).push(4).emit("sub").store(SY["pts"])       # 0.25 a frame
p.mark(f"{sb}_c")
p.load(SY["pts"]).push(0).emit("lt", f"jz {sb}")
p.set(SY["pts"], 0)
p.mark(sb)
# the rank: how many thresholds past the first the points have reached
rk = p.label("rank")
p.set(SY["rank"], 0).push(int(S_AT) + 1).store(SY["src"])
p.mark(rk)
p.load(SY["src"]).emit("loadi").load(SY["pts"]).emit("swap", "lt", f"jz {rk}_e")
p.emit(f"jmp {rk}_e2")
p.mark(f"{rk}_e")
p.addi(SY["rank"], 1).addi(SY["src"], 1)
p.load(SY["rank"]).push(6).emit("lt", f"jz {rk}_e2", f"jmp {rk}")
p.mark(f"{rk}_e2")
# P126: each stance's rank by its own meter, and how many are at SSS
mr_ = p.label("stancerank")
p.set(NSSS, 0).set(MRI, 0)
p.mark(mr_)
p.set(MRJ, 0)
p.mark(f"{mr_}_j")
p.push(int(S_AT) + 1).load(MRJ).emit("add", "loadi").push(int(MPT)).load(MRI).emit("add", "loadi", "swap", "lt", f"jz {mr_}_up")
p.emit(f"jmp {mr_}_d")                                     # (below the next threshold: this is its rank)
p.mark(f"{mr_}_up")
p.addi(MRJ, 1).load(MRJ).push(6).emit("lt", f"jz {mr_}_d", f"jmp {mr_}_j")
p.mark(f"{mr_}_d")
p.load(MRJ).push(int(MRK)).load(MRI).emit("add", "storei")
p.load(MRJ).push(6).emit("eq").load(NSSS).emit("add").store(NSSS)
p.addi(MRI, 1).load(MRI).push(3).emit("lt", f"jz {mr_}_e", f"jmp {mr_}")
p.mark(f"{mr_}_e")
p.load(YBRK).load(SY["rank"]).emit("lt", f"jz {rk}_nbr")
p.load(SY["rank"]).store(YBRK)
p.mark(f"{rk}_nbr")
# M1: the run's frames, its best combo, its frames in each stance -- while it goes
rc_ = p.label("runcount")
p.load(F["dead"]).emit(f"jz {rc_}_a", f"jmp {rc_}")
p.mark(f"{rc_}_a")
p.load(YFLR).emit(f"jz {rc_}")
p.addi(YRT, 1)
p.load(YMCB).load(SY["combo"]).emit("lt", f"jz {rc_}_c")
p.load(SY["combo"]).store(YMCB)
p.mark(f"{rc_}_c")
p.load(F["sty"]).push(3).emit("lt", f"jz {rc_}")
p.push(int(YSF)).load(F["sty"]).emit("add", "dup", "loadi").push(1).emit("add", "swap", "storei")
p.mark(rc_)
# P14: a rank past the card's best is the new best, the moment it is reached
# (a run quit at SSS still reached SSS), and it is owed to the card
lm = p.label("svmax")
p.load(F["fight"]).emit(f"jz {lm}")
p.load(CARDV).load(SY["rank"]).push(1).emit("add", "lt", f"jz {lm}")   # best < rank + 1
p.load(SY["rank"]).push(1).emit("add").store(CARDV)
p.load(CARDF).push(2).emit("or").store(CARDF)
p.mark(lm)


# ---- the HUD's words: the rank, the combo, or RETRY -------------------------------
# Rebuilt only when what it says changes (a key of what is shown):
#   down, past the beat   RETRY                          (key 1)
#   fighting              the rank, top right, in its colour; X and the
#                         combo over the meter once it passes one -- key
#                         (rank + 1) << 8 | combo, so its fields cannot touch
#   the opening           nothing                        (key 0)
if LAB and PLATS:
    # P56: THE COURSE: off the first step the clock runs (in time as he
    # lives it: slowed time costs); standing on the 4.0 platform it stops
    # and his best is kept; on the floor the run is void.
    cl_ = p.label("course")
    p.load(F["py"]).emit(f"jz {cl_}_g", f"jmp {cl_}_t")
    p.mark(f"{cl_}_g")
    p.load(PSI).emit("dup").push(0).emit("eq", f"jz {cl_}_n0")
    p.emit("drop").set(CRS, 1).load(spec.REG_FRAME).store(CRS0).emit(f"jmp {cl_}_t")     # (on the first step: from here)
    p.mark(f"{cl_}_n0")
    p.emit("dup").push(-1).emit("eq", f"jz {cl_}_nf")
    p.emit("drop").load(CRS).push(1).emit("eq", f"jz {cl_}_t")
    p.set(CRS, 0).set(CRST, 0).emit(f"jmp {cl_}_t")                                       # (the floor: void)
    p.mark(f"{cl_}_nf")
    p.push(len(PLATS) - 1).emit("eq", f"jz {cl_}_t")
    p.load(CRS).push(1).emit("eq", f"jz {cl_}_t")
    p.set(CRS, 2)                                                                        # (the top: done)
    p.load(CRSB).emit(f"jz {cl_}_nb")
    p.load(CRST).load(CRSB).emit("lt", f"jz {cl_}_t")
    p.mark(f"{cl_}_nb")
    p.load(CRST).store(CRSB)
    p.mark(f"{cl_}_t")
    p.load(CRS).push(1).emit("eq", f"jz {cl_}")
    p.load(spec.REG_FRAME).load(CRS0).emit("sub").push(10923).emit("mul", "shr 16")     # (tenths: frames / 6)
    p.emit("dup").push(999).emit("lt", f"jz {cl_}_cap")
    p.store(CRST).emit(f"jmp {cl_}")
    p.mark(f"{cl_}_cap")
    p.emit("drop").set(CRST, 999)
    p.mark(cl_)
hk = p.label("hudk")
if FILM:
    # P113: over his stretch, the start's words: TND large (T and D bone, the N blood), START under it
    p.load(FLM).push(3).emit("eq", f"jz {hk}_fm")
    p.set(TX["n"], 0)
    p.load(BFD).emit(f"jz {hk}_lg", f"jmp {hk}_fs")                              # (not till the fade is done)
    p.mark(f"{hk}_lg")
    _fw = [(WORDMARK[0][0], 94, 52, 12, 0xD8CFC1), (WORDMARK[1][0], 142, 52, 12, 0xD63A36),
           (WORDMARK[2][0], 190, 52, 12, 0xD8CFC1), (STR_START, 131, 200, 3, 0xD8CFC1)]
    if PALACE and HUDPL:                                                        # (M3: the menu says it -- no START)
        _fw = _fw[:3]
    for k_, (str_, x_, y_, sc_, rgb_) in enumerate(_fw):
        if k_ == 3:                                                             # (START on the beat: 32 lit, 32 not)
            p.load(FT).push(32).emit("and", f"jz {hk}_fl", f"jmp {hk}_fs")
            p.mark(f"{hk}_fl")
        for kk_, v_ in (("str", int(str_)), ("x", x_), ("y", y_), ("sc", sc_)):
            p.set(TX[kk_], v_)
        p.push32(rgb_).store(TX["rgb"]).emit(f"call {L_TEXT}")
    p.mark(f"{hk}_fs")
    p.load(TX["n"]).store(spec.DL_BASE)
    p.push(255).push(int(S_SHOWN)).emit("storei", f"jmp {hk}")                  # (the HUD draws afresh after)
    p.mark(f"{hk}_fm")
p.set(SY["g"], 0)                                     # (the key, building)
p.push(DEATH_BEAT - 1).load(F["dead"]).emit("lt", f"jz {hk}_f")
p.set(SY["g"], 1).emit(f"jmp {hk}_c")
p.mark(f"{hk}_f")
# (P107: a new floor says so -- FLOOR and its number, as death does, from the light until it has gone)
p.load(YFL).emit(f"jz {hk}_nf")
p.set(SY["g"], 1).emit(f"jmp {hk}_c")
p.mark(f"{hk}_nf")
p.load(SY["rank"]).push(1).emit("add").push(1 << 8).emit("mul").store(SY["g"])  # (rank+1)<<8
p.load(SY["combo"]).push(1).emit("swap", "lt", f"jz {hk}_c")     # 1 < combo
p.load(SY["combo"]).emit("dup").push(99).emit("lt", f"jz {hk}_99", f"jmp {hk}_k")
p.mark(f"{hk}_99")
p.emit("drop").push(99)
p.mark(f"{hk}_k")
p.load(SY["g"]).emit("add").store(SY["g"])
p.mark(f"{hk}_c")
p.load(int(MRK) + 1).push(7).emit("mul").load(int(MRK) + 2).push(49).emit("mul", "add").load(int(MRK)).emit("add")
p.load(CRITM).push(343).emit("mul", "add", "shl 11").load(SY["g"]).emit("add").store(SY["g"])
p.load(KTUNE).emit(f"jz {hk}_nt")
p.push(255).push(int(S_SHOWN)).emit("storei")        # (the HUD draws afresh after)
p.set(TX["n"], 1)
p.push(int(KGLYPH)).load(KSEL).emit("add", "loadi").store(int(KSTR1) + 1)
for k, v in (("str", int(KSTR1)), ("x", 20), ("y", 196), ("sc", 4), ("rgb", 0xE8C040)):
    p.set(TX[k], v)
p.emit(f"call {L_TEXT}")
p.push(int(KNOTCH)).load(KSEL).emit("add", "loadi").push(50).emit("add", "dup")
p.push(205).emit("mul", "shr 11", "dup").store(TX["j"])              # tens
p.push(10).emit("mul", "sub").push(FONT_CH.index("0")).emit("add").store(int(KSTR2) + 2)
p.load(TX["j"]).push(FONT_CH.index("0")).emit("add").store(int(KSTR2) + 1)
for k, v in (("str", int(KSTR2)), ("x", 52), ("y", 196), ("sc", 4), ("rgb", 0xD8CFC1)):
    p.set(TX[k], v)
p.emit(f"call {L_TEXT}")
p.load(TX["n"]).store(spec.DL_BASE)
p.emit(f"jmp {hk}")
p.mark(f"{hk}_nt")
p.load(SY["g"]).push(int(S_SHOWN)).emit("loadi", "eq", f"jz {hk}_draw", f"jmp {hk}")
p.mark(f"{hk}_draw")
p.load(SY["g"]).push(int(S_SHOWN)).emit("storei")
p.load(SY["g"]).push(0x7FF).emit("and").store(SY["g"])
p.set(TX["n"], 1)                  # (P19: triangle 0 is the pointer's)
p.load(SY["g"]).push(1).emit("eq", f"jz {hk}_fight")
if PALACE and HUDPL:                              # (M2: the judgment's plates say it)
    p.emit(f"jmp {hk}_out")
else:
    # P101: THE SCORE, ON DEATH: FLOOR and the floor he reached -- the number in the colour of the best rank of the
    # run (the HUD's words have 78 triangles: FLOOR and two digits are 56 of them; nothing more fits)
    D0_ = FONT_CH.index("0")
    p.load(YFLR).push(205).emit("mul", "shr 11", "dup").store(TX["j"])
    p.push(10).emit("mul").load(YFLR).emit("swap", "sub").push(D0_).emit("add").store(TX["r"])
    nb_ = p.label("num")
    p.set(int(STR_NUM), 2).load(TX["j"]).push(D0_).emit("add").store(int(STR_NUM) + 1).load(TX["r"]).store(int(STR_NUM) + 2)
    p.load(TX["j"]).emit(f"jz {nb_}_1", f"jmp {nb_}")
    p.mark(f"{nb_}_1")
    p.set(int(STR_NUM), 1).load(TX["r"]).store(int(STR_NUM) + 1)
    p.mark(nb_)
    for k, v in (("str", int(STR_FLR)), ("x", 50), ("y", 100), ("sc", 5), ("rgb", 0xE8D8C0)):
        p.set(TX[k], v)
    p.emit(f"call {L_TEXT}")
    p.push(int(S_RGBD)).load(YBRK).emit("add", "loadi").store(TX["rgb"])
    for k, v in (("str", int(STR_NUM)), ("x", 50 + 6 * 20), ("y", 100), ("sc", 5)):
        p.set(TX[k], v)
    p.emit(f"call {L_TEXT}", f"jmp {hk}_out")
for k, v in (("str", int(STR_RETRY)), ("x", 141), ("y", 80), ("sc", 2), ("rgb", 0xE8D8C0)):
    p.set(TX[k], v)
p.emit(f"call {L_TEXT}", f"jmp {hk}_out")
p.mark(f"{hk}_fight")
p.load(SY["g"]).emit(f"jz {hk}_out")
if not HUDPL:                                         # (P127: the rank is a plate)
    p.push(int(S_RGBY if PALACE else S_RGB)).load(SY["rank"]).emit("add", "loadi").store(TX["rgb"])
    # the rank's string: a small table of their addresses
    p.push(int(S_STRS)).load(SY["rank"]).emit("add", "loadi").store(TX["str"])
    p.push(312).push(16).push(int(S_LEN)).load(SY["rank"]).emit("add", "loadi", "mul", "sub")
    p.store(TX["x"])
    p.set(TX["y"], 8).set(TX["sc"], 4)
    p.emit(f"call {L_TEXT}")
# P126: THE STANCES, under the rank: a dash for each -- tank, run, boxer -- in the colour of its own rank (SSS
# white-hot), and a short neon-yellow dash over the floor's critical one
for i_ in range(3):
    p.push(int(PIP_RGB)).load(int(MRK) + i_).emit("add", "loadi").store(TX["rgb"])
    for k_, v_ in (("str", int(STR_PIP)), ("x", PIP_X[i_]), ("y", 30 if HUDPL else 30), ("sc", 3)):
        p.set(TX[k_], v_)
    p.emit(f"call {L_TEXT}")
p.push(int(PIPX_T) - 1).load(CRITM).emit("add", "loadi").store(TX["x"])
p.load(TX["x"]).push(2).emit("add").store(TX["x"])
for k_, v_ in (("str", int(STR_PIP)), ("y", 35 if HUDPL else 26), ("sc", 2), ("rgb", 0xFFF6E2 if HUDPL else 0xF0F020)):
    p.set(TX[k_], v_)
p.emit(f"call {L_TEXT}")
for sym_, x_, col_ in ([] if PALACE else WORDMARK):   # (P94: not in the palace: the words are rebuilt at every paid blow)
    for k, v in (("str", int(sym_)), ("x", x_), ("y", 18), ("sc", 2), ("rgb", col_)):
        p.set(TX[k], v)
    p.emit(f"call {L_TEXT}")
if not HUDPL:                                         # (P128: the count is a plate)
    p.load(SY["g"]).push(255).emit("and", f"jz {hk}_out")       # the combo
    # X and the combo, as the archive writes it (X5, X12): the digits are
    # glyphs from index 10 of the font; no leading zero
    D0 = FONT_CH.index("0")
    cz = p.label("cz")
    p.load(SY["g"]).push(255).emit("and", "dup").push(205).emit("mul", "shr 11")  # /10
    p.emit("dup").store(TX["j"])                               # tens
    p.push(10).emit("mul", "sub").push(D0).emit("add").store(TX["r"])   # units glyph
    p.set(int(STR_COMBO), 3)
    p.load(TX["j"]).push(D0).emit("add").store(int(STR_COMBO) + 2)
    p.load(TX["r"]).store(int(STR_COMBO) + 3)
    p.load(TX["j"]).emit(f"jz {cz}_one", f"jmp {cz}")
    p.mark(f"{cz}_one")
    p.set(int(STR_COMBO), 2)
    p.load(TX["r"]).store(int(STR_COMBO) + 2)
    p.mark(cz)
    p.push(int(STR_COMBO)).store(TX["str"])
    p.push(312).load(int(STR_COMBO)).push(8).emit("mul", "sub").store(TX["x"])
    p.set(TX["y"], 62 if HUDPL else 56).set(TX["sc"], 2).set(TX["rgb"], 0xE8D8C0)
    p.emit(f"call {L_TEXT}")
p.mark(f"{hk}_out")
if LAB and PLATS:
    # P56: the course's clock, top middle: seconds, their tenth, and his best under them
    def _digits(cell_, at_, n_):
        """( -- ) cell_ (0..999) as n_ glyphs (its last n_ digits) at at_ .. at_ + n_ - 1"""
        p.load(cell_).store(TX["j"])
        for i_ in range(n_ - 1, -1, -1):
            p.load(TX["j"]).push(205).emit("mul", "shr 11", "dup").store(TX["r"])
            p.push(10).emit("mul").load(TX["j"]).emit("swap", "sub").push(FONT_CH.index("0")).emit("add").store(at_ + i_)
            p.load(TX["r"]).store(TX["j"])
park_streak_draw(p)
if LAB and PLATS:
    cd_ = p.label("clockdraw")
    p.load(CRS).emit(f"jz {cd_}_b")
    p.load(CRST).push(205).emit("mul", "shr 11").store(CRSS)
    _digits(CRSS, int(STR_CS) + 1, 2)
    _digits(CRST, int(STR_CT) + 1, 1)
    for k_, v_ in (("str", int(STR_CS)), ("x", 136), ("y", 26), ("sc", 4)):
        p.set(TX[k_], v_)
    p.push32(0xF2E6B0).load(CRS).push(2).emit("eq", f"jz {cd_}_c")
    p.emit("drop").push32(0xFFD21E)                      # (done: gold)
    p.mark(f"{cd_}_c")
    p.store(TX["rgb"]).emit(f"call {L_TEXT}")
    for k_, v_ in (("str", int(STR_CT)), ("x", 176), ("y", 36), ("sc", 2)):
        p.set(TX[k_], v_)
    p.emit(f"call {L_TEXT}")
    p.mark(f"{cd_}_b")
    p.load(CRSB).emit(f"jz {cd_}")
    _digits(CRSB, int(STR_CB) + 2, 3)
    for k_, v_ in (("str", int(STR_CB)), ("x", 140), ("y", 52), ("sc", 2), ("rgb", 0xB8B0A0)):
        p.set(TX[k_], v_)
    p.emit(f"call {L_TEXT}")
    p.mark(cd_)
p.load(TX["n"]).store(spec.DL_BASE)
p.mark(hk)
# P19: THE POINTER. Away from the district being fought -- a district
# cleared behind him, its gate open -- a gold arrow at the top of the
# screen points down the next street toward the core (the map's bits
# 27-28), turned into the camera's view: one of eight ways, by comparison
# (the machine has no divide). Triangle 0 of the display list, every frame;
# the HUD's words start at 1.
pt_ = p.label("ptr")
p.set(CT["k"], 8)                                        # 8: hidden
p.load(F["dead"]).emit(f"jz {pt_}_up", f"jmp {pt_}_w")     # (not while he is down)
p.mark(f"{pt_}_up")
city_node(p, PX, PZ)
p.load(CT["n"]).push(0).emit("lt", f"jz {pt_}_on", f"jmp {pt_}_w")
p.mark(f"{pt_}_on")
p.set(CT["c"], 27)                                       # the road: to the core,
p.load(CT["w"]).emit("shr 23").push(15).emit("and").load(LVL).emit("eq")
p.emit(f"jz {pt_}_away")
p.load(KEY).emit(f"jz {pt_}_nk", f"jmp {pt_}_away")  # gate; else to the plaza it
p.mark(f"{pt_}_nk")                                  # lies in (there: no arrow)
p.load(CT["w"]).push(0xAA).emit("and", f"jz {pt_}_asl", f"jmp {pt_}_w")
p.mark(f"{pt_}_asl")
p.set(CT["c"], 29)                                       # ...or, asleep, its plaza
p.mark(f"{pt_}_away")
p.load(CT["n"]).emit("shr 4", f"shl {TSH}").push32(int(OYA * ONE)).emit("swap", "sub")
p.load(PX).emit("sub").store(CT["x"])                    # node centre - him
p.load(CT["n"]).push(CS - 1).emit("and", f"shl {TSH}").push32(int(OXA * ONE))
p.emit("sub").load(PZ).emit("sub").store(CT["z"])
for k in range(4):                                       # ...+ the next street
    dx, dy, _ = city.DIRS[k]
    p.load(CT["w"]).emit("shr 27").load(CT["c"]).push(29).emit("eq", f"jz {pt_}_s{k}")
    p.emit("shr 2")                                      # (bits 29-30: the plaza's way.
                                                         # Until P21b this tested for 27,
                                                         # and the two ways were swapped)
    p.mark(f"{pt_}_s{k}")
    p.push(3).emit("and").push(k).emit("eq", f"jz {pt_}_h{k}")
    if dy:
        p.load(CT["x"]).push32(-dy * int(TILE * ONE)).emit("add").store(CT["x"])
    if dx:
        p.load(CT["z"]).push32(dx * int(TILE * ONE)).emit("add").store(CT["z"])
    p.mark(f"{pt_}_h{k}")
p.load(CT["x"]).load(VIS["rx"]).emit("mulq")             # right
p.load(CT["z"]).load(VIS["rz"]).emit("mulq", "add").store(CT["n1"])
p.load(CT["z"]).load(VIS["rx"]).emit("mulq")             # forward
p.load(CT["x"]).load(VIS["rz"]).emit("mulq", "sub").store(CT["w1"])
for c_, a_ in ((CT["n1"], CT["x"]), (CT["w1"], CT["z"])):   # |right|, |forward|
    ab = p.label("pabs")
    p.load(c_).emit("dup").push(0).emit("lt", f"jz {ab}")
    p.push(0).emit("swap", "sub")
    p.mark(ab)
    p.store(a_)
TAN67 = int(round(2.4142 * ONE))
p.load(CT["z"]).push(TAN67).emit("mulq").load(CT["x"]).emit("lt", f"jz {pt_}_nh")
p.push(0).load(CT["n1"]).emit("lt").push(-4).emit("mul").push(6).emit("add")  # 2 or 6
p.store(CT["k"]).emit(f"jmp {pt_}_w")
p.mark(f"{pt_}_nh")
p.load(CT["x"]).push(TAN67).emit("mulq").load(CT["z"]).emit("lt", f"jz {pt_}_dg")
p.push(0).load(CT["w1"]).emit("lt").push(-4).emit("mul").push(4).emit("add")  # 0 or 4
p.store(CT["k"]).emit(f"jmp {pt_}_w")
p.mark(f"{pt_}_dg")                                       # a diagonal
p.push(0).load(CT["n1"]).emit("lt", f"jz {pt_}_dl")
p.push(0).load(CT["w1"]).emit("lt").push(2).emit("mul").push(3).emit("swap", "sub")   # 3 or 1
p.store(CT["k"]).emit(f"jmp {pt_}_w")
p.mark(f"{pt_}_dl")
p.push(0).load(CT["w1"]).emit("lt").push(2).emit("mul").push(5).emit("add")   # 7 or 5
p.store(CT["k"])
p.mark(f"{pt_}_w")
p.load(CT["k"]).push(spec.DL_STRIDE).emit("mul").push(int(ARROWS)).emit("add").store(CP["src"])
p.push(spec.DL_BASE + 1).store(CP["dst"]).push(spec.DL_STRIDE).store(CP["n"])
p.emit(f"call {L_COPY}")
p.load(spec.DL_BASE).emit(f"jz {pt_}_n1", f"jmp {pt_}")
p.mark(f"{pt_}_n1")
p.set(spec.DL_BASE, 1)
p.mark(pt_)

if HUDPL:
    # P127: THE PLATES, each frame. P128 (the player: "slieaker and less obstructive ... the font was more like the
    # sigils style ... the combo string"; then "make it look sexy, its hoenstly ugly"): one lettering, cut by a leaned
    # broad nib, set smooth in its own dark; one red, bone, and white-hot only for the critical and SSS. Top right the
    # rank -- its letter filling toward the next, its name (his pick, set II) under it -- stamped down and shaken when
    # it rises; under it the combo's count, punched at every blow; under that the feed. Top left, under his health, the
    # heart monitor's trace -- only once he is hurt (its strip's window slid by his condition's pace: the plate reads a
    # window of a wider image, so it scrolls for nothing)
    _L = HP_LAY
    _bw, _bh = _L["rank0_0"][1], _L["rank0_0"][2]
    _nw, _nh = _L["count0"][1], _L["count0"][2]
    HP_X = spec.W - 3
    RANK_XY, COUNT_XY, FEED_XY = (2 << 16) | (HP_X - _bw), (44 << 16) | (HP_X - _nw), (57 << 16) | (HP_X - HP_CW)
    # (M2: the judgment's places -- the rank block in the middle, its labels under it, each number after its word)
    JD_AFTER = 30
    _jx = (spec.W - _hp.JD_W) // 2
    JD_RANK_XY, JD_LAB_XY = (96 << 16) | ((spec.W - _bw) // 2), (134 << 16) | _jx
    JD_FLR_XY, JD_CMB_XY = (134 << 16) | (_jx + 57), (134 << 16) | (_jx + 167)
    MENU_XY = (206 << 16) | ((spec.W - _hp.MN_W) // 2)              # (M3: the menu, low on the film)
    SETUP_XY = (150 << 16) | ((spec.W - (_hp.SL_W + 4 + _hp.SV_W)) // 2)   # (C3: the setup, where the records are shown)
    # (the records under the film's TND, where the menu is: the rank block, RECORDS and its labels under it)
    REC_RANK_XY, REC_LAB_XY = (146 << 16) | ((spec.W - _bw) // 2), (182 << 16) | _jx
    REC_FLR_XY, REC_CMB_XY = (195 << 16) | (_jx + 57), (195 << 16) | (_jx + 167)
    PB = spec.PLATE_BASE
    for k_, v_ in ((2, 0), (3, 0), (4, 0), (7, (_bh << 16) | _bw), (8, 0), (11, (_nh << 16) | _nw), (12, 0),
                   (14, FEED_XY), (16, 0)):                 # (H1: the first plate, the heart monitor's, is nothing)
        cart.boot(PB + k_, v_)                         # (what never changes is laid once, at boot)
    hp_ = p.label("hudplates")
    # THE FEED: a combo begun again begins it again; a queued line is moved out, one copy a frame
    p.load(SY["combo"]).emit(f"jz {hp_}_c0")
    p.load(CSW).load(CSH).emit("eq", f"jz {hp_}_cw", f"jmp {hp_}_cn")
    p.mark(f"{hp_}_c0")
    p.load(CSH).emit("dup").store(CSR).store(CSW).set(CSS, 0).emit(f"jmp {hp_}_cn")
    p.mark(f"{hp_}_cw")
    p.load(spec.DMA_GO).load(spec.FAR_GO).emit("or", f"jz {hp_}_cm", f"jmp {hp_}_cn")   # (the movers are another's)
    p.mark(f"{hp_}_cm")
    p.push(int(CSQ)).load(CSW).push(_hp.COL_N - 1).emit("and", "add", "loadi").push(HP_CWH).emit("mul")
    p.push32(int(HP_CELLS)).emit("add").store(spec.DMA_SRC)
    p.set(spec.DMA_DST, int(CSBUF)).set(spec.DMA_LEN, HP_CWH).set(spec.DMA_GO, 1)
    p.load(CSW).push(_hp.COL_N - 1).emit("and").load(CSS).push(_hp.COL_N).emit("mul", "add").push(HP_CWH).emit("mul")
    p.push32(HP_COL).emit("add").store(spec.FAR_ADDR)
    p.set(spec.FAR_DMEM, int(CSBUF)).set(spec.FAR_LEN, HP_CWH).set(spec.FAR_GO, spec.FAR_STORE)
    p.load(CSS).push(1).emit("xor", "dup").store(CSS).emit(f"jz {hp_}_cx", f"jmp {hp_}_cn")
    p.mark(f"{hp_}_cx")
    p.addi(CSW, 1)
    p.mark(f"{hp_}_cn")
    # C2: THE CRUCIBLE'S INPUTS. Each button newly down this frame is a line queued, in the pad's order; a queued
    # line is moved out when the movers are free (the feed's first), twice as the feed's are; eight are kept
    ic_ = p.label("inputs")
    p.load(CINE).emit(f"jz {ic_}")
    p.load(FLM).emit(f"jz {ic_}_on", f"jmp {ic_}")
    p.mark(f"{ic_}_on")
    p.emit("load 1").load(PV).push(-1).emit("xor", "and").push(0xFFF).emit("and").store(ICT)
    p.set(ICI, 0)
    p.mark(f"{ic_}_l")
    p.load(ICT).emit(f"jz {ic_}_q")
    p.load(ICT).push(1).emit("and", f"jz {ic_}_n")
    p.load(ICI).push(int(ICQ)).load(ICH).push(7).emit("and", "add", "storei")
    p.addi(ICH, 1)
    p.mark(f"{ic_}_n")
    p.load(ICT).emit("shr 1").store(ICT).addi(ICI, 1).emit(f"jmp {ic_}_l")
    p.mark(f"{ic_}_q")
    p.load(ICW).load(ICH).push(8).emit("sub", "lt", f"jz {ic_}_k")           # (ICW < ICH - 8: more than the ring holds)
    p.load(ICH).push(8).emit("sub").store(ICW).set(ICS, 0)
    p.mark(f"{ic_}_k")
    p.load(ICW).load(ICH).emit("eq", f"jz {ic_}_m", f"jmp {ic_}")
    p.mark(f"{ic_}_m")
    p.load(spec.DMA_GO).load(spec.FAR_GO).emit("or", f"jz {ic_}_g", f"jmp {ic_}")
    p.mark(f"{ic_}_g")
    p.push(int(ICQ)).load(ICW).push(7).emit("and", "add", "loadi").push(HP_IWH).emit("mul")
    p.push32(int(HP_INC)).emit("add").store(spec.DMA_SRC)
    p.set(spec.DMA_DST, int(CSBUF)).set(spec.DMA_LEN, HP_IWH).set(spec.DMA_GO, 1)
    p.load(ICW).push(7).emit("and").load(ICS).push(8).emit("mul", "add").push(HP_IWH).emit("mul")
    p.push32(HP_ICOL).emit("add").store(spec.FAR_ADDR)
    p.set(spec.FAR_DMEM, int(CSBUF)).set(spec.FAR_LEN, HP_IWH).set(spec.FAR_GO, spec.FAR_STORE)
    p.load(ICS).push(1).emit("xor", "dup").store(ICS).emit(f"jz {ic_}_x", f"jmp {ic_}")
    p.mark(f"{ic_}_x")
    p.addi(ICW, 1)
    p.mark(ic_)
    # THE STAMP: a rank risen shakes its letter sixteen frames; THE PUNCH: a count changed, six
    p.load(RLAST).load(SY["rank"]).emit("dup").store(RLAST).emit("lt", f"jz {hp_}_r0")
    p.set(RSH, 16)
    p.mark(f"{hp_}_r0")
    p.load(SY["combo"]).emit("dup").load(CLAST).emit("eq", f"jz {hp_}_p1")
    p.emit("drop", f"jmp {hp_}_p0")
    p.mark(f"{hp_}_p1")
    p.store(CLAST).set(CPN, 6)
    p.mark(f"{hp_}_p0")
    p.set(PB, 0)
    p.load(FLM).load(F["dead"]).emit("or", f"jz {hp_}_on", f"jmp {hp_}_dd")    # (down, or under the start's film: none)
    # ASCENSION M2: THE JUDGMENT -- down (not under the film), past the fall's first half second: the run's best rank
    # (its block, whole), FLOOR and COMBO with the run's numbers, NEW BEST when it went past the record (M1)
    p.mark(f"{hp_}_dd")
    p.load(FLM).emit(f"jz {hp_}_jd")
    # M3: under his film, playing: the menu -- or the records (M1's): the best rank's block, RECORDS, the best floor and
    # the best combo
    p.load(FLM).push(3).emit("eq", f"jz {hp_}")
    p.load(BFD).emit(f"jz {hp_}_fd", f"jmp {hp_}")                               # (the menu, when the title has come up)
    p.mark(f"{hp_}_fd")
    if RESET_ON:
        p.load(MRST).emit(f"jz {hp_}_nq")
        p.set(PB, 1)
        p.push32(HP_FAR + _L["reset_ask"][0]).store(PB + 1)
        p.push32(REC_LAB_XY).store(PB + 2).push((_hp.RC_H << 16) | _hp.RC_W).store(PB + 3).set(PB + 4, 0)
        p.emit(f"jmp {hp_}")
        p.mark(f"{hp_}_nq")
    p.load(MREC).emit(f"jz {hp_}_mn")
    p.set(PB, 4)
    p.load(int(PRC) + 3).emit("mini 6").push(_hp.FILL_N).emit("mul").push(_hp.FILL_N - 1).emit("add").push(_bw * _bh).emit("mul")
    p.push32(HP_FAR + _L["rank0_0"][0]).emit("add").store(PB + 1)
    p.push32(REC_RANK_XY).store(PB + 2).push((_bh << 16) | _bw).store(PB + 3).set(PB + 4, 0)
    p.push32(HP_FAR + _L["rec_labels"][0]).store(PB + 5)
    p.push32(REC_LAB_XY).store(PB + 6).push((_hp.RC_H << 16) | _hp.RC_W).store(PB + 7).set(PB + 8, 0)
    for o_, c_, xy_ in ((9, int(PRC) + 2, REC_FLR_XY), (13, int(PRC) + 5, REC_CMB_XY)):
        p.load(c_).emit("mini 99").push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _L["jnum0"][0]).emit("add").store(PB + o_)
        p.push32(xy_).store(PB + o_ + 1).push((_hp.JN_H << 16) | _hp.JN_W).store(PB + o_ + 2).set(PB + o_ + 3, 0)
    p.emit(f"jmp {hp_}")
    p.mark(f"{hp_}_mn")
    p.set(PB, 1)
    p.load(MSEL).push(_L["menu1"][0] - _L["menu0"][0]).emit("mul").push32(HP_FAR + _L["menu0"][0]).emit("add").store(PB + 1)
    p.push32(MENU_XY).store(PB + 2).push((_hp.MN_H << 16) | _hp.MN_W).store(PB + 3).set(PB + 4, 0)
    p.load(MSET).emit(f"jz {hp_}")
    # C3: the setup's page -- its lines' names, the values' column after them, the floor's number on the first line,
    # the mark before his line
    p.set(PB, 4)
    p.push32(HP_FAR + _L["setup_labels"][0]).store(PB + 1)
    p.push32(SETUP_XY).store(PB + 2).push((_hp.SL_H << 16) | _hp.SL_W).store(PB + 3).set(PB + 4, 0)
    p.push32(HP_SCOL).store(PB + 5)
    p.push32(SETUP_XY + (_hp.SL_ROW << 16) + _hp.SL_W + 4).store(PB + 6)
    p.push(((_hp.SL_H - _hp.SL_ROW) << 16) | _hp.SV_W).store(PB + 7).set(PB + 8, 0)
    p.push32(HP_FAR + _L["setup_mark"][0]).store(PB + 9)
    p.load(SROW).push(_hp.SL_ROW).emit("mul", "shl 16").push32(SETUP_XY - _hp.SM_W - 1).emit("add").store(PB + 10)
    p.push((_hp.SM_H << 16) | _hp.SM_W).store(PB + 11).set(PB + 12, 0)
    p.load(CRUF).push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _L["jnum0"][0]).emit("add").store(PB + 13)
    p.push32(SETUP_XY + _hp.SL_W + 4 - 24).store(PB + 14).push((_hp.JN_H << 16) | _hp.JN_W).store(PB + 15).set(PB + 16, 0)
    p.emit(f"jmp {hp_}")
    p.mark(f"{hp_}_jd")
    p.push(JD_AFTER).load(F["dead"]).emit("lt", f"jz {hp_}")
    p.set(PB, 4)
    p.load(YBRK).push(_hp.FILL_N).emit("mul").push(_hp.FILL_N - 1).emit("add").push(_bw * _bh).emit("mul")
    p.push32(HP_FAR + _L["rank0_0"][0]).emit("add").store(PB + 1)
    p.push32(JD_RANK_XY).store(PB + 2).push((_bh << 16) | _bw).store(PB + 3).set(PB + 4, 0)
    p.load(PNEW).push(_L["jd_labels1"][0] - _L["jd_labels0"][0]).emit("mul").push32(HP_FAR + _L["jd_labels0"][0]).emit("add").store(PB + 5)
    p.push32(JD_LAB_XY).store(PB + 6).push((_hp.JD_H << 16) | _hp.JD_W).store(PB + 7).set(PB + 8, 0)
    for o_, c_, xy_ in ((9, YFLR, JD_FLR_XY), (13, YMCB, JD_CMB_XY)):
        p.load(c_).emit("mini 99").push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _L["jnum0"][0]).emit("add").store(PB + o_)
        p.push32(xy_).store(PB + o_ + 1).push((_hp.JN_H << 16) | _hp.JN_W).store(PB + o_ + 2).set(PB + o_ + 3, 0)
    p.emit(f"jmp {hp_}")
    p.mark(f"{hp_}_on")
    for k_, v_ in ((2, 0), (3, 0), (4, 0), (7, (_bh << 16) | _bw), (8, 0), (11, (_nh << 16) | _nw), (12, 0),
                   (14, FEED_XY), (16, 0)):                # (M2: the judgment lays its own: these laid again, alive)
        p.push32(v_).store(PB + k_)
    p.set(PB, 4)
    p.load(SY["rank"]).push(_hp.FILL_N).emit("mul").load(HLV).emit("add").push(_bw * _bh).emit("mul")
    p.push32(HP_FAR + _L["rank0_0"][0]).emit("add").store(PB + 5)
    p.load(RSH).emit("dup", "shr 2", "dup").push(RANK_XY >> 16).emit("add", "shl 16").emit("swap")
    p.load(RSH).push(2).emit("and").push(1).emit("sub", "mul").emit("add").push(RANK_XY & 0xFFFF).emit("add").store(PB + 6)
    p.emit(f"jz {hp_}_r1")
    p.addi(RSH, -1)
    p.mark(f"{hp_}_r1")
    p.load(SY["combo"]).emit("mini 99").push(_nw * _nh).emit("mul").push32(HP_FAR + _L["count0"][0]).emit("add").store(PB + 9)
    p.push32(COUNT_XY).load(CPN).emit("dup", f"jz {hp_}_q", "shr 1", "sub")
    p.addi(CPN, -1).push(0)
    p.mark(f"{hp_}_q")
    p.emit("drop").store(PB + 10)
    p.load(CSW).load(CSR).emit("sub", f"mini {_hp.FEED_SHOW}", "dup").push(HP_CH).emit("mul", "shl 16").push(HP_CW).emit("or").store(PB + 15)
    p.load(CSW).emit("swap", "sub").push(_hp.COL_N - 1).emit("and").push(HP_CWH).emit("mul").push32(HP_COL).emit("add").store(PB + 13)
    p.load(CINE).emit(f"jz {hp_}")
    p.load(ICW).emit(f"mini {_hp.IN_SHOW}", "dup").push(HP_IH).emit("mul", "shl 16").push(HP_IW).emit("or").store(PB + 3)
    p.load(ICW).emit("swap", "sub").push(7).emit("and").push(HP_IWH).emit("mul").push32(HP_ICOL).emit("add").store(PB + 1)
    p.push32((24 << 16) | 8).store(PB + 2)
    p.mark(hp_)
# ---- THE GAUGE (P6 dresses it): his health, on the compositor's free
# rectangles, from the first blow either way -- an untouched opening is
# the street and nothing else. And going down, the frame darkens -- to
# 7/16, so the prompt (in the framebuffer, under the compositor) reads.
HB = spec.CO_BASE + 1
hud = p.label("hud")
p.set(spec.CO_BASE, 4)
p.push(0).store(HB + 2).push(0).store(HB + 5).push(0).store(HB + 8).push(0).store(HB + 11)
# P107 (the player: "fix the health bar"). It was shown only once the full game's fight had begun -- which the
# palace never sets: he had no gauge at all, and the thin red line under where it would be was the full game's
# horde count, which never moved. Here it is always on, and reads on the dusk: a dark well, his health in bone
# across it -- in blood under forty, beating -- and the gauge is the full width of the well at full health.
p.rect(0, 7, 7, 114, 12 if HUDPL else 16, 0x0C0608, 14)       # (P128: a thinner well, the trace under it)
p.push(10).load(PHP).emit("maxi 0").push(190).emit("mul", "shr 8").push(10).emit("add")
p.emit("shl 10", "or").store(HB + 3)           # x1 = 10 + hp * 103/140
p.set(HB + 4, (9 | (10 << 10)) if HUDPL else (10 | (13 << 10)))
if HUDPL:
    # ASCENSION H1 (the player: "drop the heart rate monitor, the health bar is enough. the health bar could just
    # be animated to be more urgent looking"): THE BAR CARRIES HIS CONDITION. Bone and still over 84 of 140; ember
    # under, and beating -- lub-dub, a beat every 64 frames; blood at 40 and under, beating twice as fast, the bar
    # swelling a pixel each way on the beat and the well under it flushing red. And A BLOW LEAVES ITS MARK: what it
    # took stays lit, hot, for 12 frames, then drains back to him a point a frame (the compositor's third
    # rectangle -- the hit flash's, which takes it back through his hitstop: the mark shows as the flash goes).
    HGH, HGT = cart.var("hud_ghost"), cart.var("hud_ghost_t")
    HB_INK = cart.data(Table([0xE8D8C0, 0xF0A62C, 0xF8242C]), "hud_bar_ink")       # (hud_plates' BONE, EMBER, OLD_RED)
    p.push(0).load(PHP).emit("lt", f"jz {hud}_gh")
    p.push(2).push(84).load(PHP).emit("lt", "sub").push(40).load(PHP).emit("lt", "sub").store(W["k"])   # 0, 1, 2
    # the beat: lub on frames 0-3 of the period, dub on 7-10; 64 frames a beat in caution, 32 in danger
    p.load(spec.REG_FRAME).push(63).load(W["k"]).push(2).emit("eq").push(32).emit("mul", "sub", "and").store(W["d2"])
    p.load(W["d2"]).push(4).emit("lt").load(W["d2"]).push(11).emit("lt", "add").load(W["d2"]).push(7).emit("lt", "sub")
    p.load(W["k"]).push(0).emit("eq", "push 1", "xor", "and").store(W["d2"])      # (1 on a beat; never when FINE)
    p.push(int(HB_INK)).load(W["k"]).emit("add", "loadi")
    p.push(11).load(W["d2"]).push(5).emit("mul", "add").load(W["k"]).push(0).emit("eq").push(5).emit("mul", "add")
    p.emit("mini 16", "shl 24", "or").store(HB + 5)                                 # (still bone: whole)
    p.load(W["k"]).push(2).emit("eq").load(W["d2"]).emit("and", f"jz {hud}_gh")     # danger, on the beat:
    p.set(HB + 4, 8 | (11 << 10))                                                   # the bar swells,
    p.push32(14 << 24 | 0x3A0A10).store(HB + 2)                                     # the well flushes
    p.mark(f"{hud}_gh")
    # the mark of a blow: the ghost of what he had, held, then drained
    p.load(PHP).emit("maxi 0").load(HGH).emit("lt", f"jz {hud}_gu")
    p.load(HGT).emit(f"jz {hud}_gd")
    p.addi(HGT, -1).emit(f"jmp {hud}_gs")
    p.mark(f"{hud}_gd")
    p.addi(HGH, -1).emit(f"jmp {hud}_gs")
    p.mark(f"{hud}_gu")
    p.load(PHP).emit("maxi 0").store(HGH).set(HGT, 12).emit(f"jmp {hud}")      # (up to him: nothing to show)
    p.mark(f"{hud}_gs")
    p.load(HGH).push(190).emit("mul", "shr 8").push(10).emit("add", "shl 10")
    p.load(PHP).emit("maxi 0").push(190).emit("mul", "shr 8").push(10).emit("add", "or").store(HB + 6)
    p.set(HB + 7, 9 | (10 << 10)).push32(16 << 24 | 0xFF7048).store(HB + 8)
    p.emit(f"jmp {hud}")
p.push(0).load(PHP).emit("lt", f"jz {hud}")
p.push32(16 << 24 | 0xE8D8C0).load(PHP).push(40).emit("lt", f"jz {hud}_c")
p.emit("drop").load(spec.REG_FRAME).emit("shr 3").push(1).emit("and").push(5).emit("mul").push(11).emit("add", "shl 24")
p.push32(0xE03030).emit("or")
p.mark(f"{hud}_c")
p.store(HB + 5)
p.mark(hud)
# the meter toward the next rank, in the rank's colour (bottom right)
mh = p.label("meter")
p.push(BAR_W).load(SY["rank"]).push(6).emit("eq", f"jz {mh}_p", f"jmp {mh}_w")
p.mark(f"{mh}_p")
p.emit("drop")
p.load(SY["pts"]).push(int(S_AT)).load(SY["rank"]).emit("add", "loadi", "sub")
p.push(int(S_FAC)).load(SY["rank"]).emit("add", "loadi", "mulq")
p.mark(f"{mh}_w")
if HUDPL:                                             # (P128: the letter itself fills toward the next rank)
    p.push(13).emit("mul", "shr 8", f"mini {_hp.FILL_N - 1}").store(HLV).emit(f"jmp {mh}")
p.push(212).emit("add", "shl 10").push(212).emit("or").store(HB + 9)
p.set(HB + 10, 44 | (49 << 10))
p.push(14).emit("shl 24").push(int(S_RGBY if PALACE else S_RGB)).load(SY["rank"]).emit("add", "loadi", "or")
p.store(HB + 11)
p.mark(mh)
# P100: THE WHITE LIGHT: the whole glass, white, from all of it to nothing over PAL_LIGHT frames
wl_ = p.label("whitelight")
p.load(YFL).emit(f"jz {wl_}")
p.addi(YFL, -1)
p.set(HB + 9, 0 | (spec.W - 1) << 10).set(HB + 10, 0 | (spec.H - 1) << 10)
p.load(YFL).push(PAL_LIGHT - 48).emit("sub", "maxi 0", "shr 1", "mini 16", "shl 24").push32(0xFFFFFF).emit("or").store(HB + 11)
p.mark(wl_)
dk = p.label("dark")
p.load(F["dead"]).emit(f"jz {dk}")
p.set(HB + 6, 0 | (319 << 10)).set(HB + 7, 0 | (287 << 10))
p.load(F["dead"]).emit("shr 2").push(7).emit("over", "over", "lt", f"jz {dk}_m")
p.emit("drop", f"jmp {dk}_k")
p.mark(f"{dk}_m")
p.emit("swap", "drop")
p.mark(f"{dk}_k")
p.emit("shl 24").push32(0x000000).emit("or").store(HB + 8)
p.mark(dk)
# P18: THE HORDE'S BAR, top left under the gauge: two pixels a demon left
# in the district (to 150). On the darken rectangle -- alive and unstruck
# it is free; the fall and the hit flash, below, take it back.
hbr = p.label("hbar")
_cut = _cut_at()                                # (P107: the palace has no horde to count; P112: not emitted)
p.load(F["dead"]).emit(f"jz {hbr}_a", f"jmp {hbr}")
p.mark(f"{hbr}_a")
p.load(RES).emit("dup").push(150).emit("lt", f"jz {hbr}_c", f"jmp {hbr}_k")
p.mark(f"{hbr}_c")
p.emit("drop").push(150)
p.mark(f"{hbr}_k")
p.emit("dup", "add").push(8).emit("add", "shl 10").push(8).emit("or").store(HB + 6)
p.set(HB + 7, 15 | (16 << 10))
p.push(12).load(RES).emit(f"jz {hbr}_0", f"jmp {hbr}_1")
p.mark(f"{hbr}_0")
p.emit("drop").push(0)
p.mark(f"{hbr}_1")
p.emit("shl 24").push32(0xB01818).emit("or").store(HB + 8)
_cut_off(_cut)
p.mark(hbr)
# P13: THE HIT FLASH (tear.py self.flash): struck, the frame washes red
# through his hitstop -- on the darken rectangle, which only the fallen use
fl_ = p.label("hflash")
p.load(F["dead"]).emit(f"jz {fl_}_a", f"jmp {fl_}")
p.mark(f"{fl_}_a")
p.load(F["hs"]).push(12).emit("sub", "dup").push(1).emit("lt", f"jz {fl_}_p")
p.emit("drop", f"jmp {fl_}")
p.mark(f"{fl_}_p")
p.emit("dup").push(6).emit("swap", "lt", f"jz {fl_}_c")
p.emit("drop").push(6)
p.mark(f"{fl_}_c")
p.set(HB + 6, 0 | (319 << 10)).set(HB + 7, 0 | (287 << 10))
p.emit("shl 24").push32(0xC01010).emit("or").store(HB + 8)
p.mark(fl_)
# P115: THE OUTLINE'S COLOUR, each frame: silver while a counter stings, neon yellow while a tell is lit, else red
eg_ = p.label("edgecol")
_ecls = (lambda n_: p.set(ECLS, n_)) if EDGE_ONE else (lambda n_: None)
if EDGE_ONE:
    p.load(ECOLN).store(spec.EDGE_RGB)             # (E4: the frame before's colour, with the frame before's class)
p.push(0)
for k_ in range(len(ENEMY)):
    p.load(int(YSTT) + k_).emit("or")
p.emit(f"jz {eg_}_t")
_ecls(1)
p.push32(SILVER_RGB).emit(f"jmp {eg_}")
p.mark(f"{eg_}_t")
p.push(0)
for k_ in range(len(ENEMY)):
    p.load(int(YTEL) + k_).emit("or")
p.emit(f"jz {eg_}_r")
_ecls(2)
p.push32(NEON_RGB).emit(f"jmp {eg_}")
p.mark(f"{eg_}_r")
p.load(YEX).emit(f"jz {eg_}_x")                    # (X1: executing, the outline is white-hot -- after a sting, a tell)
_ecls(3)
p.push32(0xFFF6E2).emit(f"jmp {eg_}")
p.mark(f"{eg_}_x")
if EDGE_ON and L3:
    # E3 (the player: "is there a way to switch the color of the outline so it goes black yellow white and red as we
    # had before"; asked how: the whole screen's outline switches now, each body its own colour later, in the
    # machine): THE OUTLINE'S COLOUR TELLS THE FIGHT -- black; yellow while a tell is lit; white on a sting or an
    # execution; and RED for EDGE_RED frames as he locks on, or steps his choice to another body.
    if not EDGE_PALM:
        EDP, EDL, EDS = cart.var("edge_red_t"), cart.var("edge_was_locked"), cart.var("edge_was_chosen")
    p.load(LOCK).emit(f"jz {eg_}_ul")
    p.load(EDL).emit(f"jz {eg_}_new")                                  # (locked this frame, not the last)
    p.load(TSEL).load(EDS).emit("eq", f"jz {eg_}_new", f"jmp {eg_}_ul")  # (or another body chosen)
    p.mark(f"{eg_}_new")
    p.set(EDP, EDGE_RED)
    p.mark(f"{eg_}_ul")
    p.load(LOCK).store(EDL).load(TSEL).store(EDS)
    p.load(EDP).emit(f"jz {eg_}_blk")
    p.addi(EDP, -1)
    _ecls(4)
    p.push32(0xE01818).emit(f"jmp {eg_}")
    p.mark(f"{eg_}_blk")
_ecls(0)
p.push32(EDGE_BLACK if EDGE_ON else 0xE01818)      # (E1: every body's outline is black -- and, one colour a frame, ALL of
p.mark(eg_)                                        #  them silver while a counter stings, neon while a tell is lit)
p.store(ECOLN if EDGE_ONE else EDGE_SCR if EDGE_PALM else spec.EDGE_RGB)
if EDGE_PALM:
    # E5: the fourth colour is silver while a counter stings, an execution's white otherwise (the other three are
    # set once, at boot: black, the tell's yellow, the choice's red)
    ep3 = p.label("edgepal3")
    p.push(0)
    for k_ in range(len(ENEMY)):
        p.load(int(YSTT) + k_).emit("or")
    p.emit(f"jz {ep3}_w")
    p.push(c555(SILVER_RGB)).emit(f"jmp {ep3}")
    p.mark(f"{ep3}_w")
    p.push(c555(0xFFF6E2))
    p.mark(ep3)
    p.store(spec.EDGE_PAL + 1)
if FILM:
    # D1: back from a menu -- black, then up out of it (the last entry: over everything the frame has laid)
    bo_ = p.label("outdark")
    p.load(BKO).emit(f"jz {bo_}")
    p.addi(BKO, -1)
    p.set(HB + 9, 0 | (spec.W - 1) << 10).set(HB + 10, 0 | (spec.H - 1) << 10)
    p.load(BKO).push(1).emit("add", "shl 1", "mini 16", "shl 24").store(HB + 11)
    p.mark(bo_)
if FILM:
    # P113: the blood rule under TND, in place of his gauge; the meter's bar off -- the floor's white light kept
    fo_ = p.label("filmco")
    p.load(FLM).push(3).emit("eq", f"jz {fo_}")
    p.rect(0, 96, 124, 225, 125, 0xD63A36, 16)
    p.load(BFD).emit(f"jz {fo_}_r")
    p.set(spec.CO_BASE + 1 + 2, 0)
    p.mark(f"{fo_}_r")
    p.set(spec.CO_BASE + 1 + spec.CO_STRIDE + 2, 0)
    p.load(YFL).emit(f"jz {fo_}_w", f"jmp {fo_}")
    p.mark(f"{fo_}_w")
    p.set(spec.CO_BASE + 1 + 3 * spec.CO_STRIDE + 2, 0)
    p.load(BFD).emit(f"jz {fo_}")                      # (the title comes up out of black)

    def _boot_alpha(h):                                # (sixteenths, by comparison: this ISA has no divide)
        h.push(0)
        for k_ in range(16):
            h.push(k_ * BOOT_FADE // 16).load(BFD).emit("lt", "add")
    p.rect(3, 0, 0, spec.W - 1, spec.H - 1, 0x000000, _boot_alpha)
    p.addi(BFD, -1)
    p.mark(fo_)
# ---- the music's frame (stems as one loop over a table: IMEM is 4,096) ----------
p = Tee(p_main, q, pz)               # the music and the sounds: in all three
p.mark(L_MUSIC)
EVN = cart.var("ev_n")
EV_BASE = spec.AU_EV_BASE + 1
EVW, EVV = cart.var("ev_w"), cart.var("ev_v")
L_EV = p.label("ev")
if HQ:
    # S1: THE CARD'S VOICES (9, 10) are held back half a sample at a frame's first tick by their register and let go
    # at its second -- these two events, the list's first every frame (the list is read in ascending offset); when
    # the card's page is not there the register is the law's own and these change nothing
    # (S4: THE WALK THAT ENDS A FRAME WHERE IT BEGAN -- games/tnd/tools/tnd_song_hq.walk_law: 2^24 a frame to the unit, not the
    #  law's one short, so no voice creeps against the ticks its pages were solved for)
    HQ_IA = (1 << 24) // spec.SAMPLES_PER_FRAME
    HQ_IB, HQ_SPLIT = HQ_IA + 1, spec.SAMPLES_PER_FRAME - ((1 << 24) - spec.SAMPLES_PER_FRAME * HQ_IA)
    assert HQ_SPLIT * HQ_IA + (spec.SAMPLES_PER_FRAME - HQ_SPLIT) * HQ_IB == 1 << 24 and SFX_SLAP < HQ_SPLIT
    HQ_CH = tuple(c_ for v_, _ in HQ_HELP for c_ in v_)
    for k_, ch_ in enumerate(HQ_CH):
        p.set(EV_BASE + 2 * k_, (ch_ << spec.AU_EV_CH_SHIFT) | 1).set(EV_BASE + 2 * k_ + 1, HQ_IA)
    p.set(EVN, len(HQ_CH))
else:
    p.set(EVN, 0)


def ev_at(o_cell, ch_bits, value_ops):
    """append an event at sample o_cell: ch_bits = ch << 10 | ctrl << 14"""
    p.load(o_cell).push(ch_bits).emit("or").store(EVW)
    p.emit(*value_ops).store(EVV)
    p.emit(f"call {L_EV}")


INC, CTL = 0, 1 << 14
if not SONG:
    # the voiced stems, one row each: ctrl register, event channel bits,
    # page bits, base volume, fade a frame (x16), its rank
    _vs = [(s, st) for s, st in enumerate(STEMS) if st[1] is not None]
    MSTEM = cart.data(Table([w for s, (n, v, pg, bv, fd) in _vs for w in (
        spec.AU_BASE + 2 * v + 1, v << 10, pg << 8, bv, fd, s)]), "music_stems")
    MS = {k: cart.var("ms_" + k) for k in ("r", "n", "env")}
    mi = p.label("mint")
    p.push(70).load(SY["rank"]).push(34).emit("mul", "add").store(MU["s"])
    p.load(F["dead"]).emit(f"jz {mi}_a")
    p.set(MU["s"], 0)
    p.mark(f"{mi}_a")
    p.load(MU["inten"]).load(MU["s"]).emit("lt", f"jz {mi}_dn")
    p.load(MU["inten"]).push(10).emit("add").store(MU["inten"])
    p.load(MU["s"]).load(MU["inten"]).emit("lt", f"jz {mi}", f"jmp {mi}_cl")
    p.mark(f"{mi}_dn")
    p.load(MU["inten"]).push(3).emit("sub").store(MU["inten"])
    p.load(MU["inten"]).load(MU["s"]).emit("lt", f"jz {mi}")
    p.mark(f"{mi}_cl")
    p.load(MU["s"]).store(MU["inten"])
    p.mark(mi)


    def field(k):
        p.load(MS["r"]).push(k).emit("add", "loadi")


    def env_addr():
        field(5)
        p.push(int(MENV)).emit("add")


    # ---- the frame's fades: every voiced stem, one loop -------------------------------
    fl = p.label("fl")
    p.push(int(MSTEM)).store(MS["r"]).push(len(_vs)).store(MS["n"])
    p.mark(fl)
    env_addr()
    p.emit("loadi")
    field(4)
    p.emit("sub", "dup").push(0).emit("lt", f"jz {fl}_c")
    p.emit("drop").push(0)
    p.mark(f"{fl}_c")
    p.store(MS["env"])
    field(5)
    p.push(1).emit("sub").load(SY["rank"]).emit("lt", f"jz {fl}_g", f"jmp {fl}_k")
    p.mark(f"{fl}_g")
    p.set(MS["env"], 0)                               # silent below its rank
    p.mark(f"{fl}_k")
    p.load(MS["env"])
    env_addr()
    p.emit("storei")
    p.load(MS["env"]).emit("shr 4").load(MU["inten"]).emit("mul", "shr 8")
    field(2)
    p.emit("or")
    field(0)
    p.emit("storei")
    p.addi(MS["r"], 6).addi(MS["n"], -1)
    p.load(MS["n"]).emit(f"jz {fl}_e", f"jmp {fl}")
    p.mark(f"{fl}_e")
    # the kick: four frames of falling pitch and fading level
    kk = p.label("kick")
    p.load(MU["kick"]).push(4).emit("lt", f"jz {kk}_off")
    p.push(KICK_HI).load(MU["kick"]).push(KICK_DROP).emit("mul", "sub")
    p.store(spec.AU_BASE + 2)
    p.push(15).load(MU["kick"]).push(4).emit("mul", "sub").load(MU["inten"]).emit("mul", "shr 8")
    p.push(2 << 4).emit("or").store(spec.AU_BASE + 3)
    p.addi(MU["kick"], 1).emit(f"jmp {kk}")
    p.mark(f"{kk}_off")
    p.set(spec.AU_BASE + 3, 0)
    p.mark(kk)
    dn = p.label("drumn")
    p.load(MU["drum"]).load(MU["dfade"]).emit("sub", "dup").push(0).emit("lt", f"jz {dn}")
    p.emit("drop").push(0)
    p.mark(dn)
    p.store(MU["drum"])
    p.load(MU["drum"]).emit("shr 4").load(MU["inten"]).emit("mul", "shr 8")
    p.store(spec.AU_BASE + 7)

    # ---- a step, if one falls in this frame --------------------------------------------
    st_ = p.label("step")
    p.push(LOOP).load(MU["step"]).push(32).emit("eq", f"jz {st_}_g", f"jmp {st_}_n")
    p.mark(f"{st_}_g")
    p.emit("drop").load(MU["step"]).push(SIX).emit("mul")
    p.mark(f"{st_}_n")
    p.load(MU["t"]).emit("sub").store(MU["o"])
    p.load(MU["o"]).push(spec.SAMPLES_PER_FRAME).emit("lt", f"jz {st_}")
    p.load(MU["step"]).push(31).emit("and").store(MU["step"])     # 32 -> 0
    L_BYTE = p.label("byte")
    # the drums (stem 0): bit 0 kick, bit 1 snare, bit 2 china
    p.push(int(MPAT)).emit(f"call {L_BYTE}")
    nk = p.label("nk")
    p.load(MU["code"]).push(1).emit("and", f"jz {nk}")
    p.set(MU["kick"], 0)
    ev_at(MU["o"], (1 << 10) | INC, (f"push {KICK_HI}",))
    ev_at(MU["o"], (1 << 10) | CTL, (f"load {int(MU['inten'])}", "push 15", "mul",
                                     "shr 8", f"push {2 << 4}", "or"))
    p.mark(nk)
    nd = p.label("nd")
    p.load(MU["code"]).push(6).emit("and", f"jz {nd}")
    p.push(15 * 16).store(MU["drum"]).set(MU["dfade"], 34).push(hz(9000)).store(MU["s"])
    p.load(MU["code"]).push(4).emit("and", f"jz {nd}_s")
    p.set(MU["dfade"], 11).push(hz(6000)).store(MU["s"])           # the china
    p.mark(f"{nd}_s")
    ev_at(MU["o"], (3 << 10) | INC, (f"load {int(MU['s'])}",))
    ev_at(MU["o"], (3 << 10) | CTL, (f"load {int(MU['inten'])}", "push 15", "mul", "shr 8"))
    p.mark(nd)
    # the voiced stems: one loop
    sl = p.label("sl")
    p.push(int(MSTEM)).store(MS["r"]).push(len(_vs)).store(MS["n"])
    p.mark(sl)
    field(5)
    p.push(1).emit("sub").load(SY["rank"]).emit("lt", f"jz {sl}_nx")   # below its rank
    field(5)
    p.push(8).emit("mul").push(int(MPAT)).emit("add", f"call {L_BYTE}")
    p.load(MU["code"]).emit(f"jz {sl}_nx")           # HOLD
    p.load(MU["code"]).push(REST).emit("eq", f"jz {sl}_note")
    p.push(0)
    env_addr()
    p.emit("storei")
    field(1)
    p.load(MU["o"]).emit("or").push(CTL).emit("or").store(EVW)
    field(2)
    p.store(EVV).emit(f"call {L_EV}", f"jmp {sl}_nx")
    p.mark(f"{sl}_note")
    field(3)
    p.push(16).emit("mul")
    env_addr()
    p.emit("storei")
    field(1)
    p.load(MU["o"]).emit("or").store(EVW)
    p.push(int(MNOTE) - 2).load(MU["code"]).emit("add", "loadi").store(EVV)
    p.emit(f"call {L_EV}")
    field(1)
    p.load(MU["o"]).emit("or").push(CTL).emit("or").store(EVW)
    field(3)
    p.load(MU["inten"]).emit("mul", "shr 8")
    field(2)
    p.emit("or").store(EVV).emit(f"call {L_EV}")
    p.mark(f"{sl}_nx")
    p.addi(MS["r"], 6).addi(MS["n"], -1)
    p.load(MS["n"]).emit(f"jz {sl}_e", f"jmp {sl}")
    p.mark(f"{sl}_e")
    p.addi(MU["step"], 1)
    p.mark(st_)
    p.load(MU["t"]).push(spec.SAMPLES_PER_FRAME).emit("add").store(MU["t"])
    lp = p.label("loop")
    p.load(MU["t"]).push(LOOP).emit("lt", f"jz {lp}_w", f"jmp {lp}")
    p.mark(f"{lp}_w")
    p.load(MU["t"]).push(LOOP).emit("sub").store(MU["t"])
    p.mark(lp)

# ---- P7: THE RECORD (the song build) -- "Set It Off" through its STRUCTURE ----
# song_structure.py on this machine: the record is cut into the archive's
# sections (games/tnd/tools/tnd_song.py) and the music WALKS them, one at a time,
# toward the climax -- rank is only the CAP on how far it may go, so even a
# fast climb hears the whole arc. A fall from S or above drops it into the
# BREAKDOWN, a refrain that holds until a rank is won back; tumbling all the
# way to D lands on the MOBIUS REPRISE, the record's end run into its start.
# A forward step waits for the current section's phrase (its own bar count),
# a setback cuts on the next beat, the reprise on the bar -- the archive's
# grids, counted in stream samples (a beat is 7,554 of them at 15,360 Hz).
# The archive crossfades its cuts over 280 ms; one stream cannot, so every
# cut lands on the grid instead, where the record itself is cutting.
# The page: the SECOND mover request (spec.DMA2_*, build 104) brings this
# frame's 256 samples into the wave bank's page 1 -- the pose has the first.
else:
    sd = np.load(ROOT / "assets" / "tnd" / "song.npz")
    _order = [str(x) for x in sd["order"]]
    if HQ:
        _hq = np.load(ROOT / "assets" / "tnd" / "song_hq.npz")
        assert int(_hq["pages"]) == HQ_NP and [str(x) for x in _hq["order"]] == _order
        assert [int(x) for x in _hq["frames"]] == [int(x) for x in sd["frames"]], "the two bakes are not one cut"
        assert [int(x) for x in _hq["gain"]] == [len(v_) * SONG_VOL * 8 for v_ in (HQ_MAIN,) + tuple(v_ for v_, _ in HQ_HELP)]
        assert [int(x) for x in _hq["delay"]][1:] == [d_ for _, d_ in HQ_HELP]
        # (S2: a quiet section's bake is its louder one -- but the intro's plain bake stays where it is, for the
        #  reprise runs through it; its quiet one follows the rest)
        _hq_q = lambda n_: n_ + "q" if (n_ + "q_0") in _hq.files else n_
        sd = {**{k_: sd[k_] for k_ in ("order", "frames", "bars")},
              **{n_: _hq[(n_ if n_ == "intro" else _hq_q(n_)) + "_0"].reshape(-1) for n_ in _order},
              "introq": _hq[_hq_q("intro") + "_0"].reshape(-1)}
        _order = _order + ["introq"]
    _words, _at = [], {}
    for n in _order:
        _at[n] = len(_words)
        b8 = sd[n].astype(np.int64) & 0xFF
        _words += [int(b8[i] | b8[i + 1] << 8 | b8[i + 2] << 16 | b8[i + 3] << 24)
                   for i in range(0, len(b8), 4)]
    SONGC = cart.cram(Table(_words), "song")
    _fr = dict(zip(_order, (int(x) for x in sd["frames"])))
    if HQ:
        _fr["introq"] = _fr["intro"]
    PHRASE = {"intro": 4, "lift": 4, "drive": 4, "chorus": 6, "verse": 12, "surge": 6}
    SECS = ("intro", "lift", "drive", "chorus", "verse", "surge", "climax",  # the ladder
            "breakdown", "reprise")                                          # 7, 8
    _rows = []
    for n in SECS:
        st0, nf = (_at["tail"], _fr["tail"] + _fr["intro"]) if n == "reprise" \
            else (_at["introq"], _fr["intro"]) if (HQ and n == "intro") else (_at[n], _fr[n])
        _rows += [int(SONGC) + st0, nf, PHRASE.get(n, 4)]
    SECT = cart.data(Table(_rows), "song_sections")
    if HQ:
        # THE CARD'S FILE (slot 7, tnd-music.bin; deferload): a 64-word head ('ZMUS', 1, frames, pages), then each
        # section of the ladder in its order -- its frames' second pages, and after them ITS OWN FIRST FOUR AGAIN, so
        # that a block read across a section's loop is whole. song_file_at: where each begins.
        MUS_SLOT, MUS_HEAD, MUS_BLOCK, MUS_PAD, MUS_MAGIC = 7, 64, HQ_BF * HQ_FW, HQ_BF - 1, 0x5A4D5553
        # (its two halves: the seal's 680 words hold both of a two-page record's; a three-page record's second is the
        #  SHORT object list's words past its count -- nothing's since the palace took the long list, L2, and the
        #  count before them stays nothing, which is what the machine reads when no long list is named)
        MUS_ONE = False
        if 2 * MUS_BLOCK <= spec.TEX_WORDS:
            MUS_HALF = (int(SIGIL_PG), int(SIGIL_PG) + MUS_BLOCK)
        elif HQ_NP == 3:
            assert MUS_BLOCK <= spec.TEX_WORDS and MUS_BLOCK <= spec.OL_MAX * spec.OL_STRIDE and OL_AT != spec.OL_BASE
            MUS_HALF = (int(SIGIL_PG), spec.OL_BASE + 1)
        else:
            # (S4: ONE BUFFER. A block is asked for the frame after the last one landed and lands HQ_WAIT frames on,
            #  at the frame's end -- by when the block before it, HQ_BF frames, has been played to its last: so it may
            #  land where that one lies. Two tags still, turn about, the other's put out as each lands.)
            assert MUS_BLOCK <= spec.TEX_WORDS and HQ_BF == HQ_WAIT + 1
            MUS_HALF, MUS_ONE = (int(SIGIL_PG), int(SIGIL_PG)), True
        assert "SIGIL_PG" in globals() and HUDPL, "S1's buffer is the seal's page"

        def _pack8(a_):
            b_ = a_.reshape(-1).astype(np.int64) & 0xFF
            return [int(b_[i_] | b_[i_ + 1] << 8 | b_[i_ + 2] << 16 | b_[i_ + 3] << 24) for i_ in range(0, len(b_), 4)]
        _mf, _fat = [MUS_MAGIC, 1, sum(int(x) for x in _hq["frames"]), HQ_NP] + [0] * (MUS_HEAD - 4), []

        def _card_pages(n_):
            """a section's frames as the card holds them: its second page, its third, ... a frame after a frame"""
            a_ = np.stack([_hq[f"{n_}_{k_}"] for k_ in range(1, HQ_NP)], 1)          # (frames, pages - 1, 256)
            return _pack8(a_)
        for n in SECS:
            w_ = (_card_pages("tail") + _card_pages("intro")) if n == "reprise" else _card_pages(_hq_q(n))
            _fat.append(len(_mf))
            _mf += w_ + w_[:MUS_PAD * HQ_FW]
        MUS_FILE = Path(OUT).parent / "tnd-music.bin"
        np.array(_mf, dtype="<u4").tofile(MUS_FILE)
        cart.sd(MUS_SLOT, Table(_mf[:spec.SD_SIM_SLOT_WORDS]), "music")      # (the modelled card's slot: its first words)
        FSTART = cart.data(Table(_fat), "song_file_at")
        # S2: A SECTION'S LEVEL, in forty-ninths: seven voices x its level of seven at full bus (a quiet section is
        # baked that much louder). The voices' levels are dealt from this ONE number, so a fade is forty-nine steps
        # and not seven (each was a seventh of the record's loudness at a frame's edge).
        _lv = dict(zip([str(x) for x in _hq["order"]], (int(x) for x in _hq["levels49"])))
        ZSLV = cart.data(Table([_lv["tail"] if n_ == "reprise" else int(_hq["introq_level49"]) if n_ == "intro" else _lv[n_]
                                for n_ in SECS]), "song_levels")
        ZSNEG = -(1 << 30)
        ZSH = [cart.data(Table([ZSNEG, ZSNEG, 0]), f"music_half{k_}") for k_ in (0, 1)]    # a half: its tag, its tag across the loop, where it splits
        ZSX, ZSPT, ZSPA, ZSPS, ZSNX, ZSLH, ZSOK, ZSON, ZSRC, ZSS0, ZSE, ZSP = (cart.var("music_" + k_) for k_ in (
            "x", "pend_tag", "pend_alt", "pend_split", "next", "last_half", "ok", "on", "src", "sec0", "sec_end", "p"))
        ZSPH = cart.data(Table([-1]), "music_pend")           # (the half a block is out for; -1 none)
        ZSW = cart.var("music_whole")                         # (the section's level at this bus, before it is dealt)
        # (S4: where the walk changes its increment. The voices stand at nothing when the game is launched (AU_RESET);
        #  their FIRST frame is walked by the law -- one unit short of a page, zeta/bakepcm -- which leaves them one
        #  unit before the page's start; every frame after is walked 2^24 to the unit and leaves them there. Above
        #  the mirror: the phases are the machine's and no image puts them back.)
        ZSPL = _above("music_split", [HQ_SPLIT + 1])
    SBEAT = round(bakepcm.PCM_HZ * 60 / 122)               # 7,554 samples
    pg = p.label("prog")
    _lad0 = [len(g_._out) for g_ in p.progs]
    # the journey has come as far as the section playing (if on the ladder)
    p.load(SM["cur"]).push(7).emit("lt", f"jz {pg}_j")
    p.load(SM["cur"]).store(SM["j"])
    p.mark(f"{pg}_j")
    # a SETBACK from S or above: a rank lost, or a knockdown (hitstun rising
    # through 24), while alive
    p.load(F["dead"]).emit(f"jz {pg}_al", f"jmp {pg}_held")
    p.mark(f"{pg}_al")
    p.push(3).load(SM["last"]).emit("lt", f"jz {pg}_held")          # last >= 4
    p.load(SY["rank"]).load(SM["last"]).emit("lt")                   # dropped
    p.load(SM["hs"]).push(24).emit("lt")
    p.load(F["hs"]).push(24).emit("lt").push(0).emit("eq", "and", "or")   # knocked
    p.emit(f"jz {pg}_held")
    p.set(SM["ref"], 1).set(SM["dwell"], 0).emit(f"jmp {pg}_rk")
    p.mark(f"{pg}_held")
    p.load(SM["ref"]).emit(f"jz {pg}_rk")
    p.addi(SM["dwell"], 1)
    p.load(SY["rank"]).emit(f"jz {pg}_bot")
    p.load(SM["last"]).load(SY["rank"]).emit("lt", f"jz {pg}_rk")    # won one back
    p.push(44).load(SM["dwell"]).emit("lt", f"jz {pg}_rk")           # ...after 45
    p.set(SM["ref"], 0).emit(f"jmp {pg}_rk")
    p.mark(f"{pg}_bot")                                              # all the way
    p.set(SM["ref"], 0).set(SM["ret"], 1).set(SM["j"], 0)            # down: reprise
    p.mark(f"{pg}_rk")
    p.load(SY["rank"]).emit(f"jz {pg}_r0")
    p.set(SM["ret"], 0)
    p.mark(f"{pg}_r0")
    # the target, and the grid its cut waits for (0 beat, 1 bar, 2 phrase)
    p.load(SM["ref"]).emit(f"jz {pg}_t1")
    p.set(SM["t"], 7).set(SM["q"], 0).emit(f"jmp {pg}_go")
    p.mark(f"{pg}_t1")
    p.set(SM["q"], 2)
    p.load(SY["rank"]).emit(f"jz {pg}_d", f"jmp {pg}_t2")
    p.mark(f"{pg}_d")
    p.load(SM["ret"]).emit(f"jz {pg}_t2")
    p.set(SM["t"], 8).set(SM["q"], 1).emit(f"jmp {pg}_go")
    p.mark(f"{pg}_t2")
    p.load(SM["j"]).store(SM["t"])
    p.load(SM["cur"]).push(7).emit("lt", f"jz {pg}_go")
    p.load(SM["j"]).load(SY["rank"]).emit("lt", f"jz {pg}_go")
    p.addi(SM["t"], 1)                                   # one step further
    p.mark(f"{pg}_go")
    # P60 (the player: "there's a beap whine i hear through out"): the record's INTRO carries a steady 2 kHz line
    # (it is in the original, not the bake), and the song climbs its ladder with a fight's rank -- the park has
    # none, so it looped the intro for ever. Here the ladder is the STREAK: from the lift, a section higher every
    # two stations cleared in a row, down again with it; cut on the bar
    p.load(CRST).emit("shr 1").push(1).emit("add", "dup").push(6).emit("swap", "lt", f"jz {pg}_k6", "drop").push(6)
    p.mark(f"{pg}_k6")
    p.store(SM["t"]).set(SM["q"], 2)
    # P104 (the player: "music does not change with rank fix, each rank should have its own unique more intense
    # part of the song, smooth tranistions up and down ranks"). The song climbed with the PARK's streak (P60),
    # which the palace never has: it played the lift for ever. Here EACH RANK IS ITS OWN SECTION, quietest to
    # most intense by the record's own loudness (rms of the bake: lift 18, breakdown 28, drive 41, verse 41,
    # surge 45, chorus 46, and the climax, its 35 seconds the record's height): D the lift, C the breakdown, B the
    # drive, A the verse, S the surge, SS the chorus, SSS the climax. A change, up or down, is cut on the next
    # bar -- the record's own grid -- and the music dips under it and swells back after (the bus, below).
    for g_, n_ in zip(p.progs, _lad0):
        del g_._out[n_:]
    # (P105, the player: "no d should be the intro, c is fine, b is d, and then go up": D the intro, C the breakdown,
    # B the lift, then up -- A the drive, S the surge, SS the chorus, SSS the climax; the verse, as loud as the
    # drive, is left out)
    # (P106, the player: "make A the verse" -- the drive is the one left out now)
    RSEC = cart.data(Table([SECS.index(n_) for n_ in ("intro", "breakdown", "lift", "verse", "surge", "chorus", "climax")]),
                     "palace_rank_sections")
    p.push(int(RSEC)).load(SY["rank"]).emit("add", "loadi").store(SM["t"]).set(SM["q"], 1)
    p.load(SY["rank"]).store(SM["last"]).load(F["hs"]).store(SM["hs"])
    p.load(SM["t"]).store(SM["pend"])                    # (pend == cur: none)
    # the cut, if one is pending and its grid line falls in this frame
    p.load(SM["pend"]).load(SM["cur"]).emit("eq", f"jz {pg}_p", f"jmp {pg}_play")
    p.mark(f"{pg}_p")
    p.push(SBEAT - 1 - spec.WAV_W).load(SM["acc"]).emit("lt", f"jz {pg}_play")  # a beat
    p.load(SM["q"]).emit(f"jz {pg}_cut")
    p.load(SM["bib"]).push(3).emit("eq", f"jz {pg}_play")                       # a bar
    p.load(SM["q"]).push(1).emit("eq", f"jz {pg}_ph", f"jmp {pg}_cut")
    p.mark(f"{pg}_ph")
    p.push(int(SECT) + 2).load(SM["cur"]).push(3).emit("mul", "add", "loadi")   # a phrase
    p.push(1).emit("sub").load(SM["phr"]).emit("eq", f"jz {pg}_play")
    p.mark(f"{pg}_cut")
    for c in ("pos", "acc", "bib", "phr"):
        p.set(SM[c], 0)
    p.load(SM["pend"]).store(SM["cur"])
    # this frame's page: the second request
    p.mark(f"{pg}_play")
    p.push(int(SECT)).load(SM["cur"]).push(3).emit("mul", "add").store(SM["r"])
    p.load(SM["r"]).emit("loadi").load(SM["pos"]).push(spec.WAV_WORDS).emit("mul", "add")
    p.store(spec.DMA2_SRC)
    p.set(spec.DMA2_DST, int(WAVES) + spec.WAV_WORDS).set(spec.DMA2_LEN, spec.WAV_WORDS)
    p.set(spec.DMA2_GO, 1)
    if HQ:
        # S1: THE SECOND PAGE. Where this frame is in the card's file (ZSX), its section's bounds there (ZSS0, ZSE).
        # (1) a block that has landed is its half's: its tag. (2) if a half holds this frame, its 64 words are copied
        # to the bank's page 3 and the card's voices walk it (ZSON). (3) when the card is free -- and the palace's own
        # record is not owed to it -- the next block is asked for: five frames, the chain's next if that is still five
        # to twelve frames ahead in this section, else six frames ahead of now; across the section's end it runs into
        # the pad and the chain goes on from the section's start.
        hq_ = p.label("hq")
        W64 = HQ_FW                                                             # (the card's words a frame)
        p.push(int(FSTART)).load(SM["cur"]).emit("add", "loadi").store(ZSS0)
        p.load(ZSS0).load(SM["r"]).push(1).emit("add", "loadi").push(W64).emit("mul", "add").store(ZSE)
        p.load(ZSS0).load(SM["pos"]).push(W64).emit("mul", "add").store(ZSX)
        # (1)
        p.push(-1).load(ZSPH).emit("lt", f"jz {hq_}_pl")                      # (-1 < pend: one is out)
        p.load(spec.SD_GO).emit(f"jz {hq_}_ld", f"jmp {hq_}_pl")
        p.mark(f"{hq_}_ld")
        p.load(ZSOK).emit(f"jz {hq_}_hd")
        for k_ in (0, 1):
            p.load(ZSPH).push(k_).emit("eq", f"jz {hq_}_l{k_}")
            p.load(ZSPT).store(int(ZSH[k_])).load(ZSPA).store(int(ZSH[k_]) + 1).load(ZSPS).store(int(ZSH[k_]) + 2)
            if MUS_ONE:                                                      # (what the other tag named is written over)
                p.push32(ZSNEG).store(int(ZSH[1 - k_])).push32(ZSNEG).store(int(ZSH[1 - k_]) + 1)
            p.mark(f"{hq_}_l{k_}")
        p.set(ZSPH, -1).emit(f"jmp {hq_}_pl")
        p.mark(f"{hq_}_hd")                                                  # (the file's head: is it the record's?)
        p.load(int(SIGIL_PG)).push32(MUS_MAGIC).emit("eq").load(int(SIGIL_PG) + 3).push(HQ_NP).emit("eq", "and", f"jz {hq_}_bad")
        p.set(ZSOK, 1).set(ZSPH, -1).emit(f"jmp {hq_}_pl")
        p.mark(f"{hq_}_bad")
        p.set(ZSOK, 2).set(ZSPH, -1)
        # (2)
        p.mark(f"{hq_}_pl")
        p.set(ZSON, 0)
        for k_ in (0, 1):
            b_ = MUS_HALF[k_]
            p.load(ZSX).load(int(ZSH[k_])).emit("sub").store(ZSP)                   # in the half, straight
            p.push(-1).load(ZSP).emit("lt").load(ZSP).load(int(ZSH[k_]) + 2).emit("lt", "and", f"jz {hq_}_a{k_}")
            p.load(ZSP).push(b_).emit("add").store(ZSRC).set(ZSON, 1).emit(f"jmp {hq_}_n{k_}")
            p.mark(f"{hq_}_a{k_}")
            p.load(ZSX).load(int(ZSH[k_]) + 1).emit("sub").store(ZSP)               # ...or across the loop
            p.load(int(ZSH[k_]) + 2).push(1).emit("sub").load(ZSP).emit("lt").load(ZSP).push(MUS_BLOCK).emit("lt", "and", f"jz {hq_}_n{k_}")
            p.load(ZSP).push(b_).emit("add").store(ZSRC).set(ZSON, 1)
            p.mark(f"{hq_}_n{k_}")
        p.load(ZSON).emit(f"jz {hq_}_is")
        for i_ in range(W64):
            p.load(ZSRC).push(i_).emit("add", "loadi").store(int(WAVES) + PG_CARD * spec.WAV_WORDS + i_)
        # (3)
        p.mark(f"{hq_}_is")
        p.push(-1).load(ZSPH).emit("lt", f"jz {hq_}_fr", f"jmp {hq_}")
        p.mark(f"{hq_}_fr")
        p.load(spec.SD_GO).emit(f"jz {hq_}_f2", f"jmp {hq_}")
        p.mark(f"{hq_}_f2")
        p.load(PRF).push(4).emit("and", f"jz {hq_}_f3", f"jmp {hq_}")            # (the record is owed: it goes first)
        p.mark(f"{hq_}_f3")
        if BEST:                                                                  # (B2: and the title's film)
            p.load(BWS).emit(f"jz {hq_}_bw", f"jmp {hq_}")
            p.mark(f"{hq_}_bw")
        p.push(180).load(spec.REG_FRAME).emit("lt", f"jz {hq_}")                 # (not in the card's first seconds)
        p.load(ZSOK).push(2).emit("eq", f"jz {hq_}_f4", f"jmp {hq_}")             # (no record on the card: the cart's alone)
        p.mark(f"{hq_}_f4")
        p.set(spec.SD_SLOT, MUS_SLOT)
        p.load(ZSOK).emit(f"jz {hq_}_rh")
        # the chain's next, if it is this section's and five to twelve frames ahead (around the loop)
        p.load(ZSNX).load(ZSX).emit("sub").store(ZSP)
        p.load(ZSP).push(0).emit("lt", f"jz {hq_}_c1")
        p.load(ZSP).load(ZSE).load(ZSS0).emit("sub", "add").store(ZSP)
        p.mark(f"{hq_}_c1")
        p.load(ZSS0).push(1).emit("sub").load(ZSNX).emit("lt").load(ZSNX).load(ZSE).emit("lt", "and")
        p.push(HQ_LAND * W64 - 1).load(ZSP).emit("lt", "and").load(ZSP).push((HQ_LAND + 7) * W64 + 1).emit("lt", "and", f"jz {hq_}_rs")
        p.load(ZSNX).store(ZSP).emit(f"jmp {hq_}_go")
        p.mark(f"{hq_}_rs")                                                      # (anew: six frames ahead of now)
        # (two buffers: a frame to spare. ONE: none -- a block that came a frame early would lie over the last frame
        #  of the one before it; it must be heard from the very frame it can be)
        p.load(ZSX).push((HQ_LAND + (0 if MUS_ONE else 1)) * W64).emit("add").store(ZSP)
        p.load(ZSP).load(ZSE).emit("lt", f"jz {hq_}_rw", f"jmp {hq_}_go")
        p.mark(f"{hq_}_rw")
        p.load(ZSP).load(ZSE).emit("sub").load(ZSS0).emit("add").store(ZSP)
        p.mark(f"{hq_}_go")
        p.load(ZSLH).push(1).emit("xor").store(ZSLH)
        p.load(ZSP).store(ZSPT).store(spec.SD_OFF) if False else p.load(ZSP).emit("dup").store(ZSPT).store(spec.SD_OFF)
        p.load(ZSP).load(ZSE).load(ZSS0).emit("sub", "sub").store(ZSPA)              # its tag across the loop
        p.load(ZSE).load(ZSP).emit("sub").store(ZSPS)                               # ...which begins where the section ends
        p.load(ZSP).push(MUS_BLOCK).emit("add").store(ZSNX)
        p.load(ZSPS).push(MUS_BLOCK).emit("lt", f"jz {hq_}_ns")                   # (it crosses: the chain goes on from the start)
        p.load(ZSS0).push(MUS_BLOCK).load(ZSPS).emit("sub", "add").store(ZSNX).emit(f"jmp {hq_}_nt")
        p.mark(f"{hq_}_ns")
        p.set(ZSPS, MUS_BLOCK)
        p.mark(f"{hq_}_nt")
        for k_ in (0, 1):
            p.load(ZSLH).push(k_).emit("eq", f"jz {hq_}_h{k_}")
            if not MUS_ONE:                                                      # (one buffer: what lies there plays on)
                p.push32(ZSNEG).store(int(ZSH[k_])).push32(ZSNEG).store(int(ZSH[k_]) + 1)
            p.set(spec.SD_DST, MUS_HALF[k_])
            p.mark(f"{hq_}_h{k_}")
        p.set(spec.SD_LEN, MUS_BLOCK).set(spec.SD_GO, spec.sd_go(spec.SD_READ, HQ_WAIT)).load(ZSLH).store(ZSPH).emit(f"jmp {hq_}")
        p.mark(f"{hq_}_rh")                                                      # (first: the file's head)
        p.set(spec.SD_OFF, 0).set(spec.SD_DST, int(SIGIL_PG)).set(spec.SD_LEN, 4).set(spec.SD_GO, spec.SD_READ).set(ZSPH, 0)
        p.mark(hq_)
    p.addi(SM["pos"], 1)
    p.load(SM["r"]).push(1).emit("add", "loadi").load(SM["pos"]).emit("eq", f"jz {pg}_w")
    p.set(SM["pos"], 0)                                  # the seam (folded)
    p.mark(f"{pg}_w")
    if BEAT_ON:                                          # (M5: the bar's frame)
        p.addi(BEAT_F, 1)
        p.load(SM["pos"]).emit(f"jz {pg}_bz")
        p.push(BAR_FRAMES - 1).load(BEAT_F).emit("lt", f"jz {pg}_bk")
        p.mark(f"{pg}_bz")
        p.set(BEAT_F, 0)
        p.mark(f"{pg}_bk")
    p.load(SM["acc"]).push(spec.WAV_W).emit("add").store(SM["acc"])
    p.push(SBEAT - 1).load(SM["acc"]).emit("lt", f"jz {pg}_c")
    p.load(SM["acc"]).push(SBEAT).emit("sub").store(SM["acc"])
    p.addi(SM["bib"], 1)
    p.load(SM["bib"]).push(4).emit("eq", f"jz {pg}_c")
    p.set(SM["bib"], 0).addi(SM["phr"], 1)
    p.load(SM["r"]).push(2).emit("add", "loadi").load(SM["phr"]).emit("eq", f"jz {pg}_c")
    p.set(SM["phr"], 0)
    p.mark(f"{pg}_c")
    # the bus: up 6 a frame toward 176, down 4 -- and to nothing when he is down
    p.push(176).load(F["dead"]).emit(f"jz {pg}_wa")
    p.emit("drop").push(0)
    p.mark(f"{pg}_wa")
    # (P104: under a change of section it dips to 96, and comes back up after the cut; and while a blow's sound
    # plays -- the player: "make sure the combat noises are no being drowned out" -- it sits at 112 at the most)
    p.load(SM["pend"]).load(SM["cur"]).emit("eq", f"jz {pg}_dip")
    p.load(SFX_T).push(SFX_N).emit("lt", f"jz {pg}_wa2")
    p.emit("mini 112", f"jmp {pg}_wa2")
    p.mark(f"{pg}_dip")
    p.emit("mini 96")
    p.mark(f"{pg}_wa2")
    p.store(SM["t"])
    p.load(SM["bus"]).load(SM["t"]).emit("lt", f"jz {pg}_dn")
    p.addi(SM["bus"], 6)
    p.load(SM["t"]).load(SM["bus"]).emit("lt", f"jz {pg}_bs", f"jmp {pg}_cl")
    p.mark(f"{pg}_dn")
    p.addi(SM["bus"], -4)
    p.load(SM["bus"]).load(SM["t"]).emit("lt", f"jz {pg}_bs")
    p.mark(f"{pg}_cl")
    p.load(SM["t"]).store(SM["bus"])
    p.mark(f"{pg}_bs")
    p.load(SM["bus"]).store(MU["inten"])                 # (the stinger rides it)

if FILM:
    # (B3, the player: "can we make the title screen film not have the sound effects just the mussic?")
    fm_ = p.label("filmquiet")
    p.load(FLM).emit(f"jz {fm_}")
    p.set(SFX_T, SFX_N)
    p.mark(fm_)
sx = p.label("sfx")
p.load(SFX_T).push(SFX_N).emit("lt", f"jz {sx}_q")
p.load(SFX_H).push(6).emit("mul").push(int(SFX)).emit("add").store(SFX_R)
fv = p.label("fv")
p.load(SFX_R).emit("loadi").store(spec.AU_BASE + 0)                  # ring inc
p.load(SFX_T).push(4).emit("lt", f"jz {fv}_r0")
p.push(int(SFX_V)).load(SFX_T).emit("add", "loadi", f"jmp {fv}_r")
p.mark(f"{fv}_r0")
p.push(0)
p.mark(f"{fv}_r")
p.store(spec.AU_BASE + 1)
p.load(SFX_R).push(1).emit("add", "loadi")                          # thump falls
p.load(SFX_R).push(2).emit("add", "loadi").load(SFX_T).emit("mul", "add")
p.store(spec.AU_BASE + 4)
p.push(15 * 256).load(SFX_R).push(3).emit("add", "loadi").load(SFX_T)
p.emit("mul", "sub", "shr 8", "dup").push(0).emit("lt", f"jz {fv}_t")   # ...and fades
p.emit("drop").push(0)
p.mark(f"{fv}_t")
p.load(SFX_T).load(SFX_R).push(5).emit("add", "loadi").emit("lt", f"jz {fv}_t0")
p.emit(f"jmp {fv}_t1")
p.mark(f"{fv}_t0")
p.emit("drop").push(0)
p.mark(f"{fv}_t1")
p.store(spec.AU_BASE + 5)
p.load(SFX_R).push(4).emit("add", "loadi").store(spec.AU_BASE + 6)   # the meat
p.load(SFX_T).emit(f"jz {fv}_s", f"jmp {fv}_m")
p.mark(f"{fv}_s")
p.push(hz(12000)).store(spec.AU_BASE + 6)                            # (the slap)
p.mark(f"{fv}_m")
p.load(SFX_T).push(4).emit("lt", f"jz {fv}_n0")
p.push(int(SFX_V) + 4).load(SFX_H).push(4).emit("mul", "add").load(SFX_T)
p.emit("add", "loadi", f"jmp {fv}_n")
p.mark(f"{fv}_n0")
p.push(0)
p.mark(f"{fv}_n")
p.store(spec.AU_BASE + 7)
p.load(SFX_T).emit(f"jz {sx}_ev", f"jmp {sx}_n")
p.mark(f"{sx}_ev")                               # first frame: slap -> meat
SLAP_AT = cart.var("sfx_slap_at")
p.set(SLAP_AT, SFX_SLAP)
ev_at(SLAP_AT, (3 << 10) | INC, (f"push {int(SFX_MEAT)}", f"load {int(SFX_H)}", "add", "loadi"))
p.mark(f"{sx}_n")
p.addi(SFX_T, 1)
p.emit(f"jmp {sx}")
p.mark(f"{sx}_q")
for reg in (1, 5):                               # quiet (ch3 is the drums')
    p.set(spec.AU_BASE + reg, 0)
p.mark(sx)
# ---- THE SMALL SOUNDS (sfx.py): the whiff, the step, the stinger ----------------
# WHIFF  a swing whose active window closes on nothing: air only -- a noise
#        swell with no transient and no low end, so it can never be taken
#        for a blow ("how a player learns their own range")
# STEP   a low noise thud every half stride (the page stepped slowly)
# STING  a rank climbed: a square arpeggio with a fifth's shimmer over it,
#        higher and longer the higher the rank (_STINGER_ROOT, 3 + r/2 notes)
# On voices nothing else uses: ch11 the whiff, ch12 the step, ch13-14 the
# stinger. The whiff and the step play per-frame (inc, vol) tables through
# one subroutine; the stinger computes its notes, three frames each.
def seq(incs, vols):
    return [w for i, v in zip(incs, vols) for w in (i, v)]


_wv = (4, 8, 10, 9, 7, 5, 4, 2, 1)                  # the swell, then the air
_sv = (10, 8, 6, 4, 3, 2, 1, 1, 0)
SND_WHIFF = cart.data(Table(seq([hz(70 - 3 * k) for k in range(9)], _wv)), "snd_whiff")
SND_STEP = cart.data(Table(seq([hz(9)] * 9, _sv)), "snd_step")
# GUN the crack (sfx.gun_crack): a bright noise burst dropping fast, on ch15
if SOUND_ON:
    # X3: THE SHOT -- a crack (two frames of the brightest noise, at full level), then the report falling away under it;
    # and, on the step's voice, the low body of it (SND_REPORT), which hangs a moment after the crack is gone
    SND_GUN = cart.data(Table(seq([hz(f_) for f_ in (980, 520, 170, 104, 78, 62, 52, 45, 40)],
                                  (15, 15, 12, 9, 7, 5, 3, 2, 1))), "snd_gun")
    SND_REPORT = cart.data(Table(seq([hz(f_) for f_ in (26, 22, 19, 17, 15, 13, 12, 11, 10)],
                                     (14, 14, 12, 10, 8, 6, 4, 3, 1))), "snd_report")
else:
    SND_GUN = cart.data(Table(seq([hz(260 - 26 * k) for k in range(9)],
                                  (15, 13, 10, 7, 5, 3, 2, 1, 0))), "snd_gun")
# P15: THE SWING, HEARD (tear.py 1188: sfx.swing_whoosh on every punch's
# launch, sfx.special_boom on the haymaker's). Two more tables and no more
# voices: the whoosh plays through the whiff's descriptor and the boom
# through the step's, each trigger naming its table as it rings.
#   WHOOSH  air moved fast: noise climbing as the arm comes round, gone in
#           nine frames -- brighter and shorter than the whiff, which is
#           the sound of that air finding nothing
#   BOOM    the haymaker's wind-up let go: low noise, loud, falling
SND_WHOOSH = cart.data(Table(seq([hz(46 + 9 * k) for k in range(9)],
                                 (3, 6, 9, 9, 7, 5, 3, 2, 0))), "snd_whoosh", borrow="auto")
SND_BOOM = cart.data(Table(seq([hz(16 - k) for k in range(9)],
                               (15, 15, 13, 11, 9, 7, 5, 3, 0))), "snd_boom", borrow="auto")
if TOUCH_ON:                                        # (E2: a body met -- a soft thud, below the step's pitch, quieter)
    SND_BUMP = cart.data(Table(seq([hz(7)] * 9, (8, 7, 5, 3, 2, 1, 1, 0, 0))), "snd_bump")
SG = {k: cart.var("sg_" + k) for k in ("gr", "last", "d", "t", "n")}
SG.update(SG_T)                                     # (their time cells: declared with F)
# a player's descriptor: its time cell, its table, its length, its voice
PLAYD = {name: cart.data(Table([int(SG[tc]), int(tab), 9, spec.AU_BASE + 2 * ch,
                                PG_NOISE << 8]), "play_" + name)
         for name, tc, tab, ch in (("whiff", "wt", SND_WHIFF, 11),
                                   ("step", "st", SND_STEP, 12),
                                   ("gun", "nt", SND_GUN, 15))}
# (X3: a rank climbed is two low notes falling, an octave under the old roots -- it was a rising major arpeggio)
STING = cart.data(Table([hz(root * (0.5 if SOUND_ON else 1.0) * 2 ** (semi / 12)) for root in
                         (196, 220, 262, 330, 392, 494, 587)
                         for semi in ((0, -5, 0, -5, -12) if SOUND_ON else (0, 4, 7, 12, 16))]), "snd_sting", borrow="auto")
L_PLAY = p.label("play")
sw = p.label("smalls")
# triggers: the whiff on a swing's last active frame with nothing struck
# (a punch's: a shot that misses is not air), the crack on a shot's launch
p.load(ANIM).push(2).emit("eq", f"jz {sw}_w")
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {sw}_w0")
p.load(AF).emit(f"jz {sw}_wg", f"jmp {sw}_w")
p.mark(f"{sw}_wg")
p.emit(f"jmp {sw}_w")
p.mark(f"{sw}_w0")
p.load(F["con"]).emit(f"jz {sw}_w1", f"jmp {sw}_w")
p.mark(f"{sw}_w1")
p.load(AF).push(1).emit("add")
row(PMT, F["mv"], "endact")
p.emit("eq", f"jz {sw}_w")
p.set(int(PLAYD["whiff"]) + 1, int(SND_WHIFF)).set(SG["wt"], 0)
p.mark(f"{sw}_w")
# P15: a punch's launch -- the haymaker's boom, or the whoosh
p.load(ANIM).push(2).emit("eq", f"jz {sw}_l")
p.load(AF).emit(f"jz {sw}_l0", f"jmp {sw}_l")
p.mark(f"{sw}_l0")
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {sw}_lp", f"jmp {sw}_l")   # (a shot: the crack)
p.mark(f"{sw}_lp")
p.load(F["mv"]).push(MOVE["special"]).emit("eq", f"jz {sw}_lw")
p.set(int(PLAYD["step"]) + 1, int(SND_BOOM)).set(SG["st"], 0).emit(f"jmp {sw}_l")
p.mark(f"{sw}_lw")
p.set(int(PLAYD["whiff"]) + 1, int(SND_WHOOSH)).set(SG["wt"], 0)
p.mark(f"{sw}_l")
if SURGE_ON:                                          # (VI-4: the surge is heard -- the haymaker's boom)
    p.load(SRGS).emit(f"jz {sw}_sg")
    p.set(SRGS, 0).set(int(PLAYD["step"]) + 1, int(SND_BOOM)).set(SG["st"], 0)
    p.mark(f"{sw}_sg")
if TOUCH_ON:                                          # (E2: a body met is heard)
    p.load(TCH_SND).emit(f"jz {sw}_tc")
    p.set(TCH_SND, 0).set(int(PLAYD["step"]) + 1, int(SND_BUMP)).set(SG["st"], 0)
    p.mark(f"{sw}_tc")
p.load(PARK_RJS).emit(f"jz {sw}_rj")
p.set(PARK_RJS, 0).set(int(PLAYD["whiff"]) + 1, int(SND_WHOOSH)).set(SG["wt"], 0)
p.mark(f"{sw}_rj")
p.load(ANIM).push(1).emit("eq", f"jz {sw}_s")         # a step each half stride
p.load(AF).push(15).emit("and", f"jz {sw}_s1", f"jmp {sw}_s")
p.mark(f"{sw}_s1")
p.set(int(PLAYD["step"]) + 1, int(SND_STEP)).set(SG["st"], 0)
p.mark(f"{sw}_s")
# P15: the touchdown rang the step's clock from the air's own code, long
# before the sounds were placed: name its table here, on the same frame
p.load(LANDT).push(LAND_FOR).emit("eq", f"jz {sw}_t")
p.set(int(PLAYD["step"]) + 1, int(SND_STEP))
p.mark(f"{sw}_t")
# P15: THE RUN'S FEET (tear.py 2678: footsteps in every gait). A footfall
# is the stride's clock crossing a half -- its pose index reaching 0 or 8
# this frame and not the last
rs_ = p.label("runstep")
p.load(F["spd"]).emit(f"jz {rs_}")
p.load(F["py"]).emit(f"jz {rs_}_g", f"jmp {rs_}")
p.mark(f"{rs_}_g")
p.load(F["ph"]).emit("shr 19")                                        # half strides so far
p.load(F["ph"]).load(F["spd"]).push(int(RUN_STRIDE * ONE)).emit("mulq", "sub", "shr 19")   # ...and a frame ago
p.emit("eq", f"jz {rs_}_s", f"jmp {rs_}")
p.mark(f"{rs_}_s")
p.set(int(PLAYD["step"]) + 1, int(SND_STEP)).set(SG["st"], 0)
p.mark(rs_)
p.load(SG["last"]).load(SY["rank"]).emit("lt", f"jz {sw}_g")   # a rank climbed
p.set(SG["gt"], 0).load(SY["rank"]).store(SG["gr"])
p.mark(f"{sw}_g")
p.load(SY["rank"]).store(SG["last"])
# ASCENSION B2 (games/tnd/docs/TND-ASCENSION.md 9.1: "a high-severity strike would have a sharp transient, a lower-frequency
# impact, a textured destruction sound"): THE BLOW'S OWN SOUND IS THE TRANSIENT, as it was; a blow of 3 or more
# adds THE WEIGHT under it (the haymaker's boom, on the step's voice), and a rupture THE TEARING (noise falling
# from bright to nothing over nine frames, on the whiff's). No new voice.
SND_TEAR = cart.data(Table(seq([hz(210 - 20 * k) for k in range(9)], (15, 14, 12, 11, 9, 7, 5, 3, 0))), "snd_tear", borrow="auto")
sv_ = p.label("sevsound")
p.load(YSND).push(1).emit("and", f"jz {sv_}_t")
p.set(int(PLAYD["step"]) + 1, int(SND_BOOM)).set(SG["st"], 0)
p.mark(f"{sv_}_t")
p.load(YSND).push(2).emit("and", f"jz {sv_}")
p.set(int(PLAYD["whiff"]) + 1, int(SND_TEAR)).set(SG["wt"], 0)
p.mark(sv_)
p.set(YSND, 0)
if FILM:
    fm_ = p.label("filmquiet")
    p.load(FLM).emit(f"jz {fm_}")
    p.set(SG["wt"], 9).set(SG["st"], 9).set(SG["nt"], 9).set(SG["gt"], 99)
    p.mark(fm_)
for name in ("whiff", "step", "gun"):
    p.push(int(PLAYD[name])).store(SG["d"]).emit(f"call {L_PLAY}")
# the stinger: note k = t / 3 of (3 + rank/2), a fifth above at half level
sg = p.label("sting")
p.load(SG["gr"]).emit("shr 1").push(3).emit("add").store(SG["n"])     # notes
p.load(SG["gt"]).load(SG["n"]).push(3).emit("mul", "lt", f"jz {sg}_q")
p.load(SG["gt"]).push(86).emit("mul", "shr 8").store(SG["t"])       # t / 3
p.push(int(STING)).load(SG["gr"]).push(5).emit("mul", "add").load(SG["t"]).emit("add", "loadi")
p.emit("dup").store(spec.AU_BASE + 26)
p.push(3).emit("mul", "shr 1").store(spec.AU_BASE + 28)              # the fifth
p.push(11).load(SG["gt"]).load(SG["t"]).push(3).emit("mul", "sub").push(3).emit("mul", "sub")
p.load(MU["inten"]).push(128).emit("add", "mul", "shr 8")   # (rides the music, louder)
p.emit("dup").push(PG_SQ << 8).emit("or").store(spec.AU_BASE + 27)
p.emit("shr 1").push(PG_SQ << 8).emit("or").store(spec.AU_BASE + 29)
p.addi(SG["gt"], 1).emit(f"jmp {sg}")
p.mark(f"{sg}_q")
p.set(spec.AU_BASE + 27, 0).set(spec.AU_BASE + 29, 0)
p.mark(sg)
if SONG:
    # THE RECORD'S VOICES, ch4-10 in unison on page 1: one voice is quiet by
    # construction (the mix has sixteen channels of headroom), so the
    # channel count is the volume control (carts/witness/gen_stream.py). Each walks
    # the page exactly once a frame by two increments split at one sample
    # (bakepcm.inc_law) -- an event per voice, and LAST in the list, since
    # the list is read in ascending offset and the slap's comes earlier.
    _ia, _ib, _split = bakepcm.inc_law()
    assert SFX_SLAP < _split
    if not HQ:
        vv = p.label("songv")
        p.load(SM["bus"]).push(SONG_VOL).emit("mul", "shr 8").push(1 << 8).emit("or")
        p.store(SM["t"]).set(SM["r"], SONG_CH[0])
        p.mark(vv)
        p.push(_ia).load(SM["r"]).emit("dup", "add").push(spec.AU_BASE).emit("add", "storei")
        p.load(SM["t"]).load(SM["r"]).emit("dup", "add").push(spec.AU_BASE + 1).emit("add", "storei")
        p.load(SM["r"]).emit(f"shl {spec.AU_EV_CH_SHIFT}").push(_split).emit("or").store(EVW)
        p.push(_ib).store(EVV).emit(f"call {L_EV}")
        p.addi(SM["r"], 1)
        p.load(SM["r"]).push(SONG_CH[-1] + 1).emit("lt", f"jz {vv}_e", f"jmp {vv}")
        p.mark(f"{vv}_e")
    else:
        # S1, S2: THE RECORD'S VOICES. The section's level at this bus (ZSP, of 49) is dealt among them: with the
        # card's page here, two sevenths to its two voices (9, 10: page 3, held back half a sample -- the register
        # the law's less the half, the list's first events letting them go at the second tick, the half given back
        # at the frame's last) and the rest to the cart's five; without it, all of it to the seven on the cart's page.
        hv_ = p.label("hqv")
        p.load(SM["bus"]).push(int(ZSLV)).load(SM["cur"]).emit("add", "loadi", "mul").push(373).emit("mul", "shr 16").store(ZSP)

        def _voices(chs_, lvl_cell_, recip_, page_, held_):
            p.load(lvl_cell_).push(recip_).emit("mul", "shr 16").store(SM["t"])                  # each one's share
            p.load(lvl_cell_).load(SM["t"]).push(len(chs_)).emit("mul", "sub").store(SM["r"])    # ...and how many get one more
            for i_, ch_ in enumerate(chs_):
                p.set(spec.AU_BASE + 2 * ch_, HQ_IA - held_)
                p.push(i_).load(SM["r"]).emit("lt").load(SM["t"]).emit("add").push(page_ << 8).emit("or").store(spec.AU_BASE + 2 * ch_ + 1)
                p.load(ZSPL).push(ch_ << spec.AU_EV_CH_SHIFT).emit("or").store(EVW).set(EVV, HQ_IB).emit(f"call {L_EV}")
        p.load(ZSON).emit(f"jz {hv_}_off")
        _recip = {1: 65536, 2: 32768, 3: 21846, 5: 13108, 7: 9363}
        p.load(ZSP).store(ZSW)                                                                 # (the whole, kept)
        for k_, (v_, d_) in enumerate(HQ_HELP):                                                # a seventh a voice, rounded
            p.load(ZSW).push(len(v_) * 9363).emit("mul").push(32768).emit("add", "shr 16").store(ZSRC)
            p.load(ZSP).load(ZSRC).emit("sub").store(ZSP)                                      # ...and the rest the cart's
            _voices(v_, ZSRC, _recip[len(v_)], PG_CARD + k_, d_)
        _voices(HQ_MAIN, ZSP, _recip[len(HQ_MAIN)], 1, 0)
        for v_, d_ in HQ_HELP:                                                                 # (the last tick: ascending offsets)
            for ch_ in v_:
                p.set(EVW, (ch_ << spec.AU_EV_CH_SHIFT) | (spec.SAMPLES_PER_FRAME - 1)).set(EVV, HQ_IB + d_).emit(f"call {L_EV}")
        p.emit(f"jmp {hv_}")
        p.mark(f"{hv_}_off")
        _voices(tuple(SONG_CH), ZSP, 9363, 1, 0)
        p.mark(hv_)
        p.set(ZSPL, HQ_SPLIT)                                # (every frame after the first: the walk that ends where it began)
p.load(EVN).store(spec.AU_EV_BASE)

if BEST:
    # (B3: a frame the world was held for the taking keeps the pad's "before" as it was -- kept, a press made in the
    # hold was never fresh to the game: a slide's click was lost in the tests' own first frames)
    bhe_ = p.label("bestheld")
    p.load(BHF).emit(f"jz {bhe_}_n")
    p.set(BHF, 0).emit(f"jmp {bhe_}")
    p.mark(f"{bhe_}_n")
p.emit("load 1").store(PV)
# P33: THE FIGHT'S OWN "BEFORE". A press is fresh against the pad of the
# frame before -- but that was kept every frame of glass, the held ones
# too, so in slowed time two presses in three were never fresh to the
# fight: the run's double click and the slide's Down were lost. The
# fight keeps its own, from its own frames. (And the click's clock, a
# thumb's, counts the held frames as well.)
pvf = p.label("prevf")
p.load(F["skip"]).emit(f"jz {pvf}_r")
p.load(RDT).push(255).emit("lt", f"jz {pvf}")
p.addi(RDT, 1).emit(f"jmp {pvf}")
p.mark(f"{pvf}_r")
p.emit("load 1").store(PVF)
p.mark(pvf)
if BEST:
    p.mark(bhe_)

# ---- subroutines (after the halt) -------------------------------------------
if FILM:
    p.mark(L_HALT)
p.emit("halt")
if BEST:                                           # ( -- ) the run he has been holding, written: frames << 16 | pad
    p.mark(L_BFLUSH)
    p.load(BRF).emit(f"jz {L_BFLUSH}_e")
    p.load(BRF).emit("shl 16").load(BRP).push(0xFFFF).emit("and", "or").push(int(BRUN)).load(BRN).emit("add", "storei")
    p.addi(BRN, 1)
    p.mark(f"{L_BFLUSH}_e")
    p.emit("ret")

# VIS: ( -- seen? ). The sphere (vis_cx, vis_cy relative to the eye,
# vis_cz, vis_r) into view space: yaw by the camera's right/forward,
# then its fixed pitch (vy' = vy cos + vz sin, vz' = -vy sin + vz cos).
# Unseen if wholly behind the eye or wholly outside a side plane.
for g, intro_vis in ((p_main, False), (q, True), (pz, True)):   # (the intro: its real pitch and height)
    no_l, yes_l = g.label("vno"), g.label("vyes")
    g.mark(L_VIS)
    g.load(VIS["cx"]).load(spec.CAM_X).emit("sub").store(VIS["cx"])
    g.load(VIS["cz"]).load(spec.CAM_Z).emit("sub").store(VIS["cz"])
    g.load(VIS["cx"]).load(VIS["rx"]).emit("mulq")          # xc = d . right
    g.load(VIS["cz"]).load(VIS["rz"]).emit("mulq", "add").store(VIS["xc"])
    g.load(VIS["cz"]).load(VIS["rx"]).emit("mulq")          # zc = d . forward
    g.load(VIS["cx"]).load(VIS["rz"]).emit("mulq", "sub").store(VIS["zc"])
    # vy = (cy - 2.15) + 2.15 - CAM_Y, at the camera's own pitch (P12: the
    # game's camera pitches now too; the intro writes its row's)
    g.push(0).load(VIS["cy"]).push(int(2.15 * ONE)).emit("add").load(spec.CAM_Y)
    g.emit("sub", "sub").load(VPS).emit("mulq")
    g.load(VIS["zc"]).load(VPC).emit("mulq", "add").store(VIS["zc"])
    g.load(VIS["zc"]).load(VIS["r"]).emit("add").push(0)
    g.emit("lt", f"jz {no_l}_b")                             # zc + r < 0: behind
    g.emit(f"jmp {no_l}")
    g.mark(f"{no_l}_b")
    g.load(VIS["xc"]).emit("dup").push(0).emit("lt", f"jz {yes_l}_a")
    g.push(0).emit("swap", "sub")                            # |xc|
    g.mark(f"{yes_l}_a")
    g.push(SCOS).emit("mulq")
    g.load(VIS["zc"]).push(SSIN).emit("mulq", "sub")         # |xc| cos - zc sin
    g.load(VIS["r"]).emit("swap", "lt", f"jz {yes_l}")       # r < that: outside
    g.mark(no_l)
    g.push(0).emit("ret")
    g.mark(yes_l)
    g.push(1).emit("ret")
city_subs()


# ARENA: ( -- inside? ) for (ar_x, ar_z), the archive's '+'.
p.mark(L_ARENA)
# P42: THE LAB'S ARENA is the hall -- LAB_EDGE from its walls -- less its
# structures, each a wall to anything on the floor; and to HIM (ARP) a
# wall only while its top is more than a step above his feet.
la = p.label("labarena")
if PALACE and ALLEYS:                        # (A1: the plaza and its streets' nodes, each a square)
    ALR = cart.var("alley_r")
    if NARROW:                               # (A2: the street's half-width as the city's test asks it, square by square)
        p.load(AWC).store(AWE)
    p.push(int(ALLEY_T)).store(ALR)
    p.mark(f"{la}_al")
    p.load(ALR).emit("loadi").load(AR["x"]).emit("lt").load(AR["x"]).load(ALR).push(1).emit("add", "loadi", "lt", "and")
    p.load(ALR).push(2).emit("add", "loadi").load(AR["z"]).emit("lt", "and")
    p.load(AR["z"]).load(ALR).push(3).emit("add", "loadi", "lt", "and", f"jz {la}_an", f"jmp {la}_in")
    p.mark(f"{la}_an")
    p.load(ALR).push(4).emit("add", "dup").store(ALR).push(int(ALLEY_T) + 4 * len(ALLEY_NODES)).emit("lt", f"jz {la}_out", f"jmp {la}_al")
    p.mark(f"{la}_in")
    if NARROW:                               # (past the plaza's squares: an alley's)
        p.load(ALR).push(int(ALLEY_T) + 4 * ALLEY_NPL - 1).emit("swap", "lt", f"jz {la}_wn")
        p.load(AWC).push(AW_IN).emit("sub").store(AWE)
        p.mark(f"{la}_wn")
else:
    _x0, _z0 = lab_xz(-HALL_U + LAB_EDGE, HALL_V - LAB_EDGE)
    _x1, _z1 = lab_xz(HALL_U - LAB_EDGE, -HALL_V + LAB_EDGE)
    p.push32(_x0).load(AR["x"]).emit("lt").load(AR["x"]).push32(_x1).emit("lt", "and")
    p.push32(_z0).load(AR["z"]).emit("lt", "and").load(AR["z"]).push32(_z1).emit("lt", "and", f"jz {la}_out")
for k_, (u0_, u1_, v0_, v1_, top_, how_) in enumerate(PLATS):
    (bx0_, bz0_), (bx1_, bz1_) = lab_xz(u0_ - 0.35, v1_ + 0.35), lab_xz(u1_ + 0.35, v0_ - 0.35)
    p.push32(bx0_).load(AR["x"]).emit("lt").load(AR["x"]).push32(bx1_).emit("lt", "and")
    if how_ == "u":
        p.load(AR["z"]).load(PLO4).emit("sub").store(LS2)
    zc_ = LS2 if how_ == "u" else AR["z"]
    p.push32(bz0_).load(zc_).emit("lt", "and").load(zc_).push32(bz1_).emit("lt", "and", f"jz {la}_n{k_}")
    p.load(ARP).emit(f"jz {la}_out")
    (p.load(PLT5) if how_ == "y" else p.push32(int(top_ * ONE)))
    p.push(int(PLAT_STEP * ONE) + 1).emit("sub").load(F["py"]).load(PGH).emit("add", "lt", f"jz {la}_out")
    p.mark(f"{la}_n{k_}")
p.load(PARK_CAMQ).emit(f"jz {la}_bx")      # (P64: the lens asks about the walls only)
p.emit(f"jmp {la}_city") if PALACE else p.push(1).emit("ret")
p.mark(f"{la}_bx")
for s_ in range(PARK_NS):
    n_ = f"{la}_s{s_}"
    p.load(SLC(s_, S_XX0)).load(AR["x"]).emit("lt", f"jz {n_}").load(AR["x"]).load(SLC(s_, S_XX1)).emit("lt", f"jz {n_}")
    p.load(SLC(s_, S_ZZ0)).load(AR["z"]).emit("lt", f"jz {n_}").load(AR["z"]).load(SLC(s_, S_ZZ1)).emit("lt", f"jz {n_}")
    p.load(ARP).emit(f"jz {la}_out")
    p.load(SLC(s_, S_TOP)).load(PARK_STEPV).emit("sub").load(F["py"]).load(PGH).emit("add", "lt", f"jz {la}_out")
    p.mark(n_)
p.emit(f"jmp {la}_city") if PALACE else p.push(1).emit("ret")
p.mark(f"{la}_out")
p.push(0).emit("ret")
p.mark(f"{la}_city")
# P19: THE CITY IS THE ARENA. The point's node and its place in the tile:
# inside the junction (|u|, |v| < AR_W) is street; past it on one axis,
# street if that side is not closed; past it on both (a corner), street
# only if both sides open into a plaza. The crossroads' own test, from a
# map -- the same AR_W from every wall.
city_node(p, AR["x"], AR["z"])
ai_ = p.label("ain")
p.load(CT["n"]).push(0).emit("lt", f"jz {ai_}_on")
p.push(0).emit("ret")
p.mark(f"{ai_}_on")
for cell, coord in ((AR["u"], "x"), (AR["v"], "y")):
    # the coordinate in the tile, -16..16: archive x is zeta z; y is -x
    if coord == "x":
        p.load(AR["z"]).push32(int((OXA + HT) * ONE)).emit("add")
    else:
        p.push32(int((OYA + HT) * ONE)).load(AR["x"]).emit("sub")
    p.push32((1 << TSH) - 1).emit("and").push32(1 << (TSH - 1)).emit("sub").store(cell)
for cell, hi_side, lo_side, out in ((AR["u"], 1, 3, "x"), (AR["v"], 0, 2, "y")):
    t_ = p.label("aside")
    p.push(9).store(KP[out])                       # 9: inside on this axis
    (p.load(AWE) if PALACE and NARROW else p.load(AWC) if BASE else p.push(AR_W)).load(cell).emit("lt", f"jz {t_}_lo")
    p.load(CT["w"]).emit(f"shr {2 * hi_side}").push(3).emit("and").store(KP[out])
    p.mark(f"{t_}_lo")
    (p.load(cell).push(0).load(AWE).emit("sub") if PALACE and NARROW else p.load(cell).push(0).load(AWC).emit("sub") if BASE
     else p.load(cell).push(-AR_W)).emit("lt", f"jz {t_}")
    p.load(CT["w"]).emit(f"shr {2 * lo_side}").push(3).emit("and").store(KP[out])
    p.mark(t_)
p.load(KP["x"]).push(9).emit("eq", f"jz {ai_}_x")
p.push(0).load(KP["y"]).emit("lt", "ret")          # inside on x: y's side open?
p.mark(f"{ai_}_x")
p.load(KP["y"]).push(9).emit("eq", f"jz {ai_}_c")
p.push(0).load(KP["x"]).emit("lt", "ret")
p.mark(f"{ai_}_c")
p.load(KP["x"]).load(KP["y"]).emit("add").push(4).emit("eq", "ret")   # a corner

# COPY: n words from src to dst
cl = p.label("copy_l")
p.mark(L_COPY)
p.mark(cl)
p.load(CP["n"]).emit(f"jz {cl}_e")
p.load(CP["src"]).emit("loadi").load(CP["dst"]).emit("storei")
p.addi(CP["src"], 1).addi(CP["dst"], 1).addi(CP["n"], -1)
p.emit(f"jmp {cl}")
p.mark(f"{cl}_e")
p.emit("ret")

# WPT: the keypoint at w_k (character-local, 3 words) placed in the world
# by (w_bx, w_bz) and the yaw whose cos/sin are (w_c, w_s) -- the GPU's
# own model->world turn, so a key and the drawn body agree.
p.mark(L_WPT)
p.load(W["k"]).emit("loadi").store(W["x"])        # lx
p.load(W["k"]).push(1).emit("add", "loadi").load(W["oy"]).emit("add").store(W["y"])
p.load(W["k"]).push(2).emit("add", "loadi").store(W["z"])   # lz
p.load(W["x"]).load(W["c"]).emit("mulq").load(W["z"]).load(W["s"]).emit("mulq", "sub")
p.load(W["x"]).load(W["s"]).emit("mulq").load(W["z"]).load(W["c"]).emit("mulq", "add")
p.load(W["bz"]).emit("add").store(W["z"])
p.load(W["bx"]).emit("add").store(W["x"])
p.emit("ret")

# D2: ( -- |w - q|^2 )
p.mark(L_D2)
for a, b in (("x", "qx"), ("y", "qy"), ("z", "qz")):
    p.load(W[a]).load(W[b]).emit("sub", "dup", "mulq")
p.emit("add", "add", "ret")


def key_d2(kp_ops, bx, bz, c, s):
    """push |key - q|^2 for the key at kp (ops leaving its address)"""
    p.emit(*kp_ops).store(W["k"])
    for a, b in (("bx", bx), ("bz", bz), ("c", c), ("s", s)):
        p.load(b).store(W[a])
    p.emit(f"call {L_WPT}", f"call {L_D2}")


def nearest(kp_ops, bx, bz, c, s):
    """chin and gut against q: leaves HEAD (1/0) in w_head and the nearer
    distance^2 in w_d2"""
    key_d2(kp_ops, bx, bz, c, s)
    p.store(W["dc"])
    key_d2(kp_ops + ("push 3", "add"), bx, bz, c, s)
    p.store(W["dg"])
    p.load(W["dc"]).load(W["dg"]).emit("lt").store(W["head"])
    hd = p.label("hd")
    p.load(W["dg"]).store(W["d2"])
    p.load(W["head"]).emit(f"jz {hd}")
    p.load(W["dc"]).store(W["d2"])
    p.mark(hd)


def landed(table, mv, table_is_cell):
    """after nearest(): w_dmg and w_stop for the move, head or not"""
    for k, c in enumerate(("qx", "qy", "qz")):      # P15: the spark, at the fist
        p.load(W[c]).store(int(SPK) + k)
    p.set(int(SPK) + 3, SPARK_FOR)
    hd = p.label("hdmg")
    row(table, mv, "dmg", const_table=not table_is_cell)
    p.store(W["dmg"])
    row(table, mv, "stop", const_table=not table_is_cell)
    p.store(W["stop"])
    p.load(W["head"]).emit(f"jz {hd}")
    row(table, mv, "dmgh", const_table=not table_is_cell)
    p.store(W["dmg"])
    p.addi(W["stop"], 3)
    p.mark(hd)


_dm0 = [len(g_._out) for g_ in (p_main, q, pz)]
# DMIND: one demon, on CUR. Three things, in tear.py's order of effect:
#   A  his swing against me   B  my body: frozen, falling, stunned or
#   free (the turret mind)    C  my swing against him
X, Z, H8 = cur("x"), cur("z"), cur("h8")
ST, MF, MV, AI = (cur(f) for f in ("st", "mf", "mv", "ai"))
WF, MOV, ALT, CF = (cur(f) for f in ("wf", "mov", "alt", "cf"))
t = DTEMP
lab = {k: p.label("dm" + k) for k in
       ("gone", "noA", "missA", "B", "frz", "fall", "fallc", "stun", "mind",
        "noturn", "neg", "turned", "free", "near", "nocone", "clip", "walkc",
        "movec", "idlec", "pose", "cx", "over", "noC", "ret", "deadA")}
p.mark(L_DMIND)
p.load(ST).push(4).emit("eq", f"jz {lab['gone']}")
p.emit("ret")
p.mark(lab["gone"])
p.load(X).store(cur("ox")).load(Z).store(cur("oz"))
p.load(H8).emit("shr 8").store(t["ty"])
sin_of(p, cell=t["ty"])
p.store(t["s"])
sin_of(p, 256, cell=t["ty"])
p.store(t["c"])

# ---- A: his fist, against my chin and gut -------------------------------------
p.load(F["act"]).emit(f"jz {lab['noA']}")
p.load(ST).push(3).emit("lt", f"jz {lab['noA']}")    # the fallen are past it
for a, b in (("qx", "fx"), ("qy", "fy"), ("qz", "fz")):
    p.load(F[b]).store(W[a])
p.load(cur("py")).store(W["oy"])                 # struck where it is: aloft
nearest((f"load {cur('kp')}",), X, Z, t["c"], t["s"])
ag_ = p.label("aimgun")                          # P18: THE GUN lands on the
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt")                # demon its line met --
p.load(F["mv"]).push(MOVE["special"]).emit("eq")                # and in targeting the
p.load(F["sty"]).push(SQ_TARGET).emit("eq", "and", "or", f"jz {ag_}")   # haymaker too
                                                                # ("it needs to hit the
                                                                # target every time")
p.load(AIM).load(F["dmi"]).emit("eq", f"jz {lab['noA']}")        # (or its target),
p.load(F["sty"]).push(SQ_TARGET).emit("eq", f"jz {ag_}_hit")     # at any range, and
p.load(F["aimh"]).push(0).emit("eq").store(W["head"])           # no other -- and in
p.emit(f"jmp {ag_}_hit")                                          # targeting, HIGH is
p.mark(ag_)                                                       # the head
p.load(W["d2"])
row(PMT, F["mv"], "reach2")
p.emit("lt", f"jz {lab['noA']}")
p.mark(f"{ag_}_hit")
landed(PMT, F["mv"], False)
# P18: THE SPARK WHERE IT HIT. It stood at his fist's point -- for the gun
# that is his hand, a street away from the demon it hit. A shot's spark is
# ON the demon at the height it struck (head 1.7, body 1.15, targeting's low
# shot the legs at 0.55); a fist's is the contact, the struck height pulled
# four tenths of the way from the demon toward his fist.
spk = p.label("spk")
p.push(int(1.15 * ONE)).load(W["head"]).push(int(0.55 * ONE)).emit("mul", "add")
p.load(cur("py")).emit("add").store(W["oy"])               # the struck height
p.push(MOVE["gun"] - 1).load(F["mv"]).emit("lt", f"jz {spk}_f")
p.load(F["sty"]).push(SQ_TARGET).emit("eq", f"jz {spk}_g")
p.load(F["aimh"]).push(2).emit("eq", f"jz {spk}_g")
p.push(int(0.55 * ONE)).load(cur("py")).emit("add").store(W["oy"])
p.mark(f"{spk}_g")                              # (on its FRONT, 0.45 out along its
p.load(cur("h8")).emit("shr 8").store(W["dc"])  # facing -- at its centre the spark
sin_of(p, cell=W["dc"])                          # was inside the body, and hidden)
p.push(int(0.45 * ONE)).emit("mulq").load(cur("x")).emit("swap", "sub").store(int(SPK))
p.load(W["oy"]).store(int(SPK) + 1)
sin_of(p, 256, cell=W["dc"])
p.push(int(0.45 * ONE)).emit("mulq").load(cur("z")).emit("add").store(int(SPK) + 2)
p.emit(f"jmp {spk}")
p.mark(f"{spk}_f")
for k, (a, qc) in enumerate(((cur("x"), "qx"), (W["oy"], "qy"), (cur("z"), "qz"))):
    p.load(W[qc]).load(a).emit("sub").push(int(0.4 * ONE)).emit("mulq").load(a).emit("add")
    p.store(int(SPK) + k)
p.mark(spk)
p.load(cur("hp")).load(W["dmg"]).emit("sub").store(cur("hp"))
p.load(W["stop"]).emit("dup", "dup").store(cur("stop")).store(F["stop"])
p.store(F["shake"])
# P16: THE GUN IS A CHIP, NOT A LEASH. Every blow stunned for its stop + 12
# and broke a swing, the plain shot included -- and locked, the shot lands
# at any range, eighteen frames apart. On the tape no demon ever swung: the
# longest any stood ready was 20 of the 74 frames a swing needs. So the
# plain shot on a body with its feet down takes its damage, its flinch
# (the four frames of stop) and its style, and nothing else: it walks on
# through the fire and its swing still comes. A body ALOFT is juggled by
# shots as before, and the charged shot still stops anything.
gch = p.label("gunchip")
p.load(F["mv"]).push(MOVE["gun"]).emit("eq", f"jz {gch}_s")
p.load(cur("py")).emit(f"jz {gch}_g", f"jmp {gch}_s")
p.mark(f"{gch}_g")                              # P18: ...unless targeting aimed it LOW:
p.load(F["sty"]).push(SQ_TARGET).emit("eq", f"jz {gch}")   # the legs -- it staggers,
p.load(F["aimh"]).push(2).emit("eq", f"jz {gch}")          # and its approach stops
p.set(cur("vx"), 0).set(cur("vz"), 0).set(AI, 0)
p.mark(f"{gch}_s")
p.load(W["stop"]).push(12).emit("add").store(cur("hs"))
p.set(ST, 2).set(MF, 0)                         # a hit stops a swing
p.mark(gch)
p.set(F["con"], 1).set(F["act"], 0).set(F["fight"], 1)
sound_blow(W["head"])
# STYLE: the blow pays its move's style x its variety x the combo
p.set(SY["cnt"], 0)
for i in range(5):
    p.load(int(S_REC) + i).load(F["mv"]).emit("eq").load(SY["cnt"]).emit("add").store(SY["cnt"])
cm = p.label("cmul")
p.load(SY["cnt"]).push(3).emit("lt", f"jz {cm}_3")
p.push(int(S_MULT)).load(SY["cnt"]).emit("add", "loadi", f"jmp {cm}")
p.mark(f"{cm}_3")
p.push(int(S_MULT) + 3).emit("loadi")
p.mark(cm)
row(PMT, F["mv"], "style")
p.emit("mul")
p.load(SY["combo"]).emit("dup").push(20).emit("lt", f"jz {cm}_c20", f"jmp {cm}_c")
p.mark(f"{cm}_c20")
p.emit("drop").push(20)
p.mark(f"{cm}_c")
p.push(20).emit("add", "mul").push(int(round(ONE / 25))).emit("mulq")   # x16/400
p.load(SY["pts"]).emit("add").store(SY["pts"])
p.addi(SY["combo"], 1).set(SY["idle"], 0)
p.load(F["mv"]).push(int(S_REC)).load(SY["rp"]).emit("add", "storei")
p.addi(SY["rp"], 1)
p.load(SY["rp"]).push(5).emit("eq", f"jz {cm}_r")
p.set(SY["rp"], 0)
p.mark(f"{cm}_r")
# THE LAUNCHER sends it up, helpless the whole arc; any OTHER blow on a
# body already aloft floors its rise to a nudge and refreshes its stun
# (tear.py AIR_HIT_FLOAT / AIR_HIT_HANG) -- so a string keeps it there
lw, la = p.label("lift"), p.label("airh")
row(PMT, F["mv"], "lift")
p.emit("dup", f"jz {lw}_no")
p.store(cur("vy"))
p.set(F["slow"], SLOW_LAUNCH)                   # P18: a launcher lands: slow motion
row(PMT, F["mv"], "air")
p.store(cur("hs")).emit(f"jmp {lw}")
p.mark(f"{lw}_no")
p.emit("drop")
p.load(cur("py")).emit(f"jz {lw}")
# P9: the SPECIAL on a body aloft, from the air, is the SPIKE (tear.py)
sk_ = p.label("spike")
p.load(F["mv"]).push(MOVE["special"]).emit("eq", f"jz {sk_}_n")
p.load(F["acmb"]).load(F["py"]).emit("or", f"jz {lw}")          # (from the street:
p.set(cur("vy"), -SLAM)                                          # no air rule at all)
p.load(cur("hs")).push(40).emit("lt", f"jz {sk_}_h")
p.set(cur("hs"), 40)
p.mark(f"{sk_}_h")
p.set(F["acmb"], 0)
p.push(-int(round(0.12 * ONE))).load(F["pvy"]).emit("lt", f"jz {sk_}_v")   # he follows
p.set(F["pvy"], -int(round(0.12 * ONE)))                         # it down a touch
p.mark(f"{sk_}_v")
p.load(F["shake"]).push(14).emit("lt", f"jz {lw}")
p.set(F["shake"], 14).emit(f"jmp {lw}")
p.mark(f"{sk_}_n")
p.load(cur("vy")).push(AIR_FLOAT).emit("lt", f"jz {la}")
p.set(cur("vy"), AIR_FLOAT)
p.mark(la)
p.load(F["acmb"]).emit(f"jz {la}_r")                             # P9: his follow,
p.load(F["acmb"]).push(ACMB_REFRESH).emit("lt", f"jz {la}_r")    # topped back up
p.set(F["acmb"], ACMB_REFRESH)
p.mark(f"{la}_r")
p.load(cur("hs")).push(AIR_HANG).emit("lt", f"jz {lw}")
p.set(cur("hs"), AIR_HANG)
p.mark(lw)
ha_ = p.label("halign")                          # P12: the haymaker's money shot
p.load(F["mv"]).push(MOVE["special"]).emit("eq", f"jz {ha_}")
p.load(W["stop"]).push(ALIGN_LINGER).emit("add").store(CAM_W["hal"])
p.load(F["dmi"]).push(1).emit("sub").store(CAM_W["halt"])
p.mark(ha_)
uw = p.label("uwin")                             # P9: the REAR launcher opens the
p.load(F["mv"]).push(MOVE["rear_uppercut"]).emit("eq", f"jz {uw}")   # jump-cancel
p.set(F["uwin"], UWIN_F)
p.mark(uw)
for vel, trig, neg in ((cur("vx"), F["ps"], True), (cur("vz"), F["pc"], False)):
    p.load(trig)
    row(PMT, F["mv"], "knock")
    p.emit("mulq").load(vel).emit("swap", "sub" if neg else "add").store(vel)
p.push(0).load(cur("hp")).emit("lt", f"jz {lab['deadA']}")
p.emit(f"jmp {lab['noA']}")
p.mark(lab["deadA"])
p.set(ST, 3).set(cur("dt"), 0).set(cur("hs"), 0)  # down
p.mark(lab["noA"])

# ---- B: my body -------------------------------------------------------------------
fz_ = p.label("fskip")
p.load(F["skip"]).emit(f"jz {fz_}", "ret")      # P18: FOCUS holds them too
p.mark(fz_)
p.load(cur("stop")).emit(f"jz {lab['frz']}")
p.addi(cur("stop"), -1).emit("ret")             # frozen in the blow
p.mark(lab["frz"])
for pos, vel in ((X, cur("vx")), (Z, cur("vz"))):
    p.load(pos).load(vel).emit("add").store(pos)
    p.load(vel).push(FRIC).emit("mulq").store(vel)
# ALOFT: the arc under the aerial gravity, down to the street (tear.py
# _enemy_vertical)
gr = p.label("grav")
p.load(cur("py")).load(cur("vy")).emit("or", f"jz {gr}")
p.load(cur("vy")).push(GRAVQ).emit("sub").store(cur("vy"))
p.load(cur("py")).load(cur("vy")).emit("add").store(cur("py"))
p.push(0).load(cur("py")).emit("lt", f"jz {gr}_floor", f"jmp {gr}")
p.mark(f"{gr}_floor")
p.set(cur("py"), 0).set(cur("vy"), 0)
p.mark(gr)
p.load(ST).push(3).emit("eq", f"jz {lab['fall']}")
# FALLING: the archive's collapse (HURT -> DOWN, 26 frames, baked at 30 Hz),
# then down a beat and gone
p.addi(cur("dt"), 1)
p.load(cur("dt")).push(26 + 90).emit("lt", f"jz {lab['fallc']}")
p.load(cur("dt")).emit("shr 1", "dup").push(CLIPN["dead"] - 1)
p.emit("lt", f"jz {lab['fallc']}_m", f"jmp {lab['fallc']}_k")
p.mark(f"{lab['fallc']}_m")
p.emit("drop").push(CLIPN["dead"] - 1)                 # lies there
p.mark(f"{lab['fallc']}_k")
p.push(CLIP0["dead"]).emit("add").push(NPART).emit("mul")
p.push(int(CLIPT)).emit("add").store(CF)
p.emit("ret")
p.mark(lab["fallc"])
p.set(ST, 4).emit("ret")
p.mark(lab["fall"])
p.load(cur("hs")).emit(f"jz {lab['stun']}")
p.addi(cur("hs"), -1)
p.push(CLIP0["hurt"] * NPART + int(CLIPT)).store(CF)
p.load(cur("hs")).emit(f"jz {lab['stun']}_e", "ret")
p.mark(f"{lab['stun']}_e")
p.set(ST, 0).emit("ret")
p.mark(lab["stun"])
# ---- the turret mind (tear.py 3268): slow to walk, turn, commit ----------
p.push(0).load(t["s"]).emit("sub").store(t["fx"])    # forward = (-sin, cos)
p.load(t["c"]).store(t["fz"])
p.load(PX).load(X).emit("sub").store(t["dx"])
p.load(PZ).load(Z).emit("sub").store(t["dz"])
p.load(t["fx"]).load(t["dz"]).emit("mulq")
p.load(t["fz"]).load(t["dx"]).emit("mulq", "sub").store(t["cr"])
p.load(t["fx"]).load(t["dx"]).emit("mulq")
p.load(t["fz"]).load(t["dz"]).emit("mulq", "add").store(t["dot"])
# AWARE: he is inside the frontal cone -- entered at 0.46 rad, left only
# past 0.60, so circling right at its edge does not chatter the marker
p.push(0).load(t["dot"]).emit("lt")
p.load(t["cr"]).load(t["cr"]).emit("mulq")
p.load(t["dot"]).load(t["dot"]).emit("mulq")
p.load(cur("aw")).push(CONE_OUT - DCONE).emit("mul").push(DCONE).emit("add", "mulq")
p.emit("lt", "and").store(cur("aw"))
# turn -- unless already on him (cross^2 < dot^2 / 256, dot > 0)
p.push(0).load(t["dot"]).emit("lt")
p.load(t["cr"]).load(t["cr"]).emit("mulq")
p.load(t["dot"]).load(t["dot"]).emit("mulq", "shr 8", "lt", "and")
p.emit(f"jz {lab['noturn']}", f"jmp {lab['turned']}")
p.mark(lab["noturn"])
p.load(t["cr"]).push(0).emit("lt", f"jz {lab['neg']}")
p.load(H8).push(DTURN).emit("sub").store(H8)
p.emit(f"jmp {lab['turned']}")
p.mark(lab["neg"])
p.load(H8).push(DTURN).emit("add").store(H8)
p.mark(lab["turned"])
p.load(H8).push((1024 << 8) - 1).emit("and").store(H8)
# a swing in progress owns the body until its frames are done
p.load(ST).emit(f"jz {lab['free']}")
p.addi(MF, 1)
p.load(MF)
row(cur("mt"), MV, "total", const_table=False)
p.emit("lt", f"jz {lab['over']}")
p.emit(f"jmp {lab['clip']}")
p.mark(lab["over"])
p.set(ST, 0)                    # done: stands (or walks) this same frame
p.mark(lab["free"])
p.set(MOV, 0)
p.load(t["dx"]).load(t["dx"]).emit("mulq")
p.load(t["dz"]).load(t["dz"]).emit("mulq", "add")
p.push(DREACH2).emit("swap", "lt", f"jz {lab['near']}")
p.load(t["fx"]).push(DWALK).emit("mulq").load(X).emit("add").store(X)
p.load(t["fz"]).push(DWALK).emit("mulq").load(Z).emit("add").store(Z)
p.set(MOV, 1)                    # P16: ...and its wait is KEPT while it steps.
# (It was zeroed here. A fighter who keeps moving -- every blow of his
# lunges him forward -- made the ring step after him each time, and each
# step started the wait again: scripted, two demons stood beside a string
# for 760 frames and never swung. Off its nose still clears it, below.)
p.emit(f"jmp {lab['clip']}")
p.mark(lab["near"])
p.load(F["dead"]).emit(f"jz {lab['nocone']}_l")      # nobody hits a corpse
p.emit(f"jmp {lab['nocone']}")
p.mark(f"{lab['nocone']}_l")
p.push(0).load(t["dot"]).emit("lt")              # in front...
p.load(t["cr"]).load(t["cr"]).emit("mulq")
p.load(t["dot"]).load(t["dot"]).emit("mulq").push(DCONE).emit("mulq")
p.emit("lt", "and", f"jz {lab['nocone']}")      # ...and inside the cone
p.addi(AI, 1)
tk_ = p.label("token")                           # P18: into the tell only with a
p.load(AI).push(DREST - 30).emit("eq", f"jz {tk_}")   # token, and on screen
p.load(TOKC).push(TOKENS).push(0).load(LVL).emit("lt", "add", "lt", f"jz {tk_}_h")   # (the camera's line, from
sin_of(p, cell=CY)                               # its lens: dot > 0 and
p.load(X).load(spec.CAM_X).emit("sub", "mulq").push(0).emit("swap", "sub")   # cross^2
sin_of(p, 256, cell=CY)                          # < tan^2 dot^2)
p.load(Z).load(spec.CAM_Z).emit("sub", "mulq", "add").emit("dup").store(W["dc"])   # dot
p.push(0).emit("swap", "lt", f"jz {tk_}_h")
sin_of(p, 256, cell=CY)
p.load(X).load(spec.CAM_X).emit("sub", "mulq")
sin_of(p, cell=CY)
p.load(Z).load(spec.CAM_Z).emit("sub", "mulq", "add", "dup", "mulq")          # cross^2
p.load(W["dc"]).emit("dup", "mulq").push(ONSCREEN_TAN2).emit("mulq", "lt", f"jz {tk_}_h")
p.addi(TOKC, 1).emit(f"jmp {tk_}")               # a token, taken
p.mark(f"{tk_}_h")
p.set(AI, DREST - 31)                            # held at the threshold
p.mark(tk_)
p.load(AI).push(DREST).emit("eq", f"jz {lab['clip']}")
hs0 = p.label("relw")                             # P20b: deeper, the next wait starts in
p.load(LVL).push(REL_STEP).emit("mul", "dup").push(REL_MAX).emit("lt", f"jz {hs0}")
p.emit("drop").push(REL_MAX)
p.mark(hs0)
p.store(AI)
p.set(ST, 1).set(MF, 0).set(cur("con"), 0)
p.set(SG["wt"], 0)                              # P13: its lunge, heard (the whoosh)
p.load(ALT).store(MV)
p.load(ALT).push(1).emit("xor").store(ALT)
for vel, trig in ((cur("vx"), t["fx"]), (cur("vz"), t["fz"])):   # the lunge
    p.load(trig)
    row(cur("mt"), MV, "lunge", const_table=False)
    p.emit("mulq").load(vel).emit("add").store(vel)
p.emit(f"jmp {lab['clip']}")
p.mark(lab["nocone"])
p.set(AI, 0)                                     # off its nose: no swing
# ---- which frame of which clip ------------------------------------------------
p.mark(lab["clip"])
p.load(WF).push(1).emit("add").push(63).emit("and").store(WF)
p.load(ST).emit(f"jz {lab['walkc']}")
p.load(MV).emit(f"jz {lab['movec']}")
p.load(MF).push(CLIP0["hook"]).emit("add", f"jmp {lab['pose']}")
p.mark(lab["movec"])
p.load(MF).push(CLIP0["cross"]).emit("add", f"jmp {lab['pose']}")
p.mark(lab["walkc"])
p.load(MOV).emit(f"jz {lab['idlec']}")
p.load(WF).emit("shr 2").push(15).emit("and").push(CLIP0["walk"])
p.emit("add", f"jmp {lab['pose']}")
p.mark(lab["idlec"])
p.load(WF).emit("shr 1").push(31).emit("and").push(CLIP0["idle"]).emit("add")
p.mark(lab["pose"])
p.push(NPART).emit("mul").push(int(CLIPT)).emit("add").store(CF)

# ---- C: my fist, against his chin and gut ------------------------------------------
p.load(ST).push(1).emit("eq", f"jz {lab['noC']}")
p.load(cur("con")).emit(f"jz {lab['noC']}_c", f"jmp {lab['noC']}")
p.mark(f"{lab['noC']}_c")
p.load(F["dead"]).emit(f"jz {lab['noC']}_d", f"jmp {lab['noC']}")
p.mark(f"{lab['noC']}_d")
p.load(MF)
row(cur("mt"), MV, "start", const_table=False)
p.emit("lt", f"jz {lab['noC']}_s", f"jmp {lab['noC']}")
p.mark(f"{lab['noC']}_s")
p.load(MF)
row(cur("mt"), MV, "endact", const_table=False)
p.emit("lt", f"jz {lab['noC']}")
# my fist in the world -> q
row(cur("mt"), MV, "fist", const_table=False)
p.load(MF)
row(cur("mt"), MV, "start", const_table=False)
p.emit("sub").push(3).emit("mul", "add").store(W["k"])
for a, b in (("bx", X), ("bz", Z), ("c", t["c"]), ("s", t["s"])):
    p.load(b).store(W[a])
p.set(W["oy"], 0)
p.emit(f"call {L_WPT}")
for a, b in (("qx", "x"), ("qy", "y"), ("qz", "z")):
    p.load(W[b]).store(W[a])
nearest((f"push {int(PKEY)}",), PX, PZ, F["pc"], F["ps"])
p.load(W["d2"])
row(cur("mt"), MV, "reach2", const_table=False)
p.emit("lt", f"jz {lab['noC']}")
p.load(F["hs"]).emit(f"jz {lab['noC']}_h", f"jmp {lab['noC']}")   # NOT WHILE HE REELS
p.mark(f"{lab['noC']}_h")                         # (7 of 39 blows on the second tape)
p.push(int(0.3 * ONE)).load(F["py"]).emit("lt", f"jz {lab['noC']}_y", f"jmp {lab['noC']}")
p.mark(f"{lab['noC']}_y")                         # ...nor aloft, past 0.3 (his keys are on
                                                  # the ground; and a leap over a crowd
                                                  # must not be swatted from it)
cc_ = p.label("close")                            # A DODGE IS UNTOUCHABLE: the fist
p.load(F["evf"]).emit(f"jz {cc_}")                # goes through him, spent, and a
p.set(cur("con"), 1)                              # close call pays
p.load(SY["pts"]).push(CLOSE_CALL * 16).emit("add").store(SY["pts"])
p.set(SY["idle"], 0).emit(f"jmp {lab['noC']}")
p.mark(cc_)
landed(cur("mt"), MV, True)
p.load(PHP).load(W["dmg"]).emit("sub").store(PHP)
p.load(W["stop"]).emit("dup", "dup").store(cur("stop")).store(F["stop"])
p.store(F["shake"])
p.load(W["stop"]).push(12).emit("add").store(F["hs"])
p.set(cur("con"), 1).set(F["fight"], 1)
sound_blow(W["head"])
p.load(SY["pts"]).push(int(round(0.45 * ONE))).emit("mulq").store(SY["pts"])
p.set(SY["combo"], 0)
for i in range(5):
    p.set(int(S_REC) + i, 255)
p.set(ANIM, 3).set(F["buf"], 0)                   # his swing is broken
for vel, trig, neg in ((F["vx"], t["s"], True), (F["vz"], t["c"], False)):
    p.load(trig)
    row(cur("mt"), MV, "knock", const_table=False)
    p.emit("mulq").load(vel).emit("swap", "sub" if neg else "add").store(vel)
p.push(0).load(PHP).emit("lt", f"jz {lab['noC']}_k")
p.emit(f"jmp {lab['noC']}")
p.mark(f"{lab['noC']}_k")
p.set(F["dead"], 1).set(ANIM, 4).set(F["hs"], 0)  # he is down
p.addi(int(CARDV) + 1, 1)                            # P14: a run ended, and the
p.load(CARDF).push(2).emit("or").store(CARDF)         # card is owed the count
bst = p.label("best")
p.load(SY["pts"]).emit("shr 4").load(SY["best"]).emit("lt", f"jz {bst}", f"jmp {bst}_k")
p.mark(bst)
p.load(SY["pts"]).emit("shr 4").store(SY["best"])        # tear.py: the best run
p.mark(f"{bst}_k")
p.mark(lab["noC"])
p.emit("ret")

# EV: append (ev_w, ev_v) to the frame's event list
p.mark(L_EV)
p.load(EVW).push(EV_BASE).load(EVN).push(2).emit("mul", "add", "storei")
p.load(EVV).push(EV_BASE + 1).load(EVN).push(2).emit("mul", "add", "storei")
p.addi(EVN, 1).emit("ret")
# (P101: THE PALACE DOES NOT CARRY THE FULL GAME'S DEMON MINDS -- DMIND and every routine of theirs to here: the
# yard's bodies have their own (yard_ai), and nothing in the palace runs these -- proven by replaying sessions
# on the palace with and without them, its memory the same every frame. Their labels stay, each a `ret`.)
# ASCENSION E1: ...AND L_EV WAS AMONG THEM. The cut took everything from the minds to here and left each label a
# `ret` -- and the routine that appends an event to the frame's audio list stood in that stretch. From P101 on, in
# the palace, EVERY SOUND EVENT WAS A CALL TO NOTHING: the record's voices never got the second increment that
# lets a page be walked exactly once a frame (zeta/bakepcm: without it the walk wraps a little further into the
# frame every frame -- "a discontinuity once per frame, at 60 Hz"), and the blow's slap never got its instant.
# The proof P101 rested on was the palace's MEMORY the same every frame; the list is written only by this
# routine, so its absence was the same in both. Found 2026-12-03 holding the mixer's samples against the bake's
# own model (0 of 600 frames equal; the voices' phases 105,248 from where the law leaves them). Kept now.
for g_, n_ in zip((p_main, q, pz), _dm0):
    _labs = [ln_ for ln_ in g_._out[n_:] if ln_.endswith(":") and (os.environ.get("TND_KEEPDEAD") == "1" or ln_ != f"{L_EV}:")]
    del g_._out[n_:]
    g_._out.extend(_labs + ["ret"])
if os.environ.get("TND_KEEPDEAD") != "1":
    p.mark(L_EV)
    p.load(EVW).push(EV_BASE).load(EVN).push(2).emit("mul", "add", "storei")
    p.load(EVV).push(EV_BASE + 1).load(EVN).push(2).emit("mul", "add", "storei")
    p.addi(EVN, 1).emit("ret")
# BYTE: ( stem's pattern base -- ) mu_code = that stem's byte at mu_step
if not SONG:
    bl = p.label("bl")
    p.mark(L_BYTE)
    p.load(MU["step"]).emit("shr 2", "add", "loadi")
    p.load(MU["step"]).push(3).emit("and").store(MU["s"])
    p.mark(bl)
    p.load(MU["s"]).emit(f"jz {bl}_e")
    p.emit("shr 8").addi(MU["s"], -1).emit(f"jmp {bl}")
    p.mark(f"{bl}_e")
    p.push(255).emit("and").store(MU["code"]).emit("ret")

# TEXT: the string at tx_str (length, then glyphs) at (tx_x, tx_y), x tx_sc,
# in tx_rgb, appended to the display list (tx_n triangles so far) -- each
# glyph's packed rectangles as the forge's Text draws them: two triangles
# a rectangle, the advance four pixels a scale.
tl_, ts_, tw_ = p.label("tl"), p.label("ts"), p.label("tw")
p.mark(L_TEXT)
p.load(TX["str"]).emit("loadi").store(TX["k"])
p.mark(tl_)                                       # each glyph
p.load(TX["k"]).emit(f"jz {tl_}_e")
p.addi(TX["str"], 1)
p.load(TX["str"]).emit("loadi").push(2).emit("mul").push(int(FONT)).emit("add")
p.store(TX["gp"])                                 # its two packed words
p.set(TX["r"], 6)                                 # six rectangle slots
p.mark(ts_)
p.load(TX["r"]).push(3).emit("eq").load(TX["r"]).push(6).emit("eq", "or", f"jz {ts_}_s")
p.load(TX["gp"]).emit("loadi").store(TX["w"]).addi(TX["gp"], 1)   # the next word
p.mark(f"{ts_}_s")
nr = p.label("nr")
p.load(TX["w"]).push(3 << 5).emit("and", f"jz {nr}")          # no width: none
p.load(TX["w"]).push(3).emit("and").load(TX["sc"]).emit("mul")
p.load(TX["x"]).emit("add").store(TX["x0"])
p.load(TX["w"]).emit("shr 2").push(7).emit("and").load(TX["sc"]).emit("mul")
p.load(TX["y"]).emit("add").store(TX["y0"])
p.load(TX["w"]).emit("shr 5").push(3).emit("and").load(TX["sc"]).emit("mul")
p.load(TX["x0"]).emit("add").store(TX["x1"])
p.load(TX["w"]).emit("shr 7").push(7).emit("and").push(1).emit("add")
p.load(TX["sc"]).emit("mul").load(TX["y0"]).emit("add").store(TX["y1"])
# two triangles, fourteen words: which cell each is comes from a table
p.push(spec.DL_BASE + 1).load(TX["n"]).push(spec.DL_STRIDE).emit("mul", "add")
p.store(TX["dl"])
for j_, c_ in enumerate(("x0", "y0", "x1", "y0", "x0", "y1", "rgb", "x1", "y0", "x1", "y1", "x0", "y1", "rgb")):
    p.load(TX[c_]).load(TX["dl"])
    if j_:
        p.push(j_).emit("add")
    p.emit("storei")
p.addi(TX["n"], 2)
p.mark(nr)
p.load(TX["w"]).emit("shr 10").store(TX["w"])
p.addi(TX["r"], -1)
p.load(TX["r"]).emit(f"jz {ts_}_e", f"jmp {ts_}")
p.mark(f"{ts_}_e")
p.load(TX["x"]).load(TX["sc"]).push(4).emit("mul", "add").store(TX["x"])
p.addi(TX["k"], -1).emit(f"jmp {tl_}")
p.mark(f"{tl_}_e")
p.emit("ret")

_kia_sub()
_shv_sub()

# BRG: f_brg = the bearing (yaw) from him to the demon in slot f_brg, by
# bisection on the cross product's sign -- there is no atan2 (or divide) on
# this machine. Leaves dx, dz in w_qx, w_qz (METEOR wants the range).
bg_ = p.label("bg")
p.mark(L_BRG)
for c, f, me in (("qx", "x", PX), ("qz", "z", PZ)):
    p.push(int(DS) + DF[f]).load(F["brg"]).push(NF).emit("mul", "add", "loadi")
    p.load(me).emit("sub").store(W[c])
p.mark(L_YAW)                                    # (YAW: from w_qx, w_qz as they are)
p.set(F["brg"], 0)
p.push(0).load(W["qz"]).emit("lt", f"jz {bg_}_0")      # behind: start half round
p.set(F["brg"], 512)
p.mark(f"{bg_}_0")
p.push(256)                                      # (the step rides the stack)
p.mark(f"{bg_}_t")
sin_of(p, cell=F["brg"])                         # cross = (-sin) dz - cos dx
p.load(W["qz"]).emit("mulq").push(0).emit("swap", "sub")
sin_of(p, 256, cell=F["brg"])
p.load(W["qx"]).emit("mulq", "sub")
p.push(0).emit("swap", "lt", f"jz {bg_}_d")      # it lies to the left: up
p.emit("dup").load(F["brg"]).emit("add", f"jmp {bg_}_s")
p.mark(f"{bg_}_d")
p.load(F["brg"]).emit("over", "sub")
p.mark(f"{bg_}_s")
p.store(F["brg"])
p.emit("shr 1", "dup", f"jz {bg_}_x", f"jmp {bg_}_t")
p.mark(f"{bg_}_x")
p.emit("drop")
p.load(F["brg"]).push(1023).emit("and").store(F["brg"])
p.emit("ret")

# GAZE: from the eye (w_x, w_y, w_z) at the point (w_bx, w_c, w_bz): its yaw
# into f_brg, its pitch (down positive) into w_dg -- the yaw by YAW's
# bisection, the range by Newton (1/sqrt, no divide), the pitch by another
# bisection on the sign of (-dy cos p - h sin p)
gz_ = p.label("gz")
p.mark(L_GAZE)
p.load(W["bx"]).load(W["x"]).emit("sub").store(W["qx"])
p.load(W["bz"]).load(W["z"]).emit("sub").store(W["qz"])
p.emit(f"call {L_YAW}")
p.emit(f"call {L_RSQRT}")
p.load(W["d2"]).load(W["s"]).emit("mulq").store(W["s"])   # h
p.load(W["c"]).load(W["y"]).emit("sub").store(W["d2"])     # dy
p.set(W["dg"], 0)
# (THE STEP RIDES THE STACK: this search was eight copies of its body, and
# YAW's nine of its own -- 380 words of a program with 41 left. One body
# each now, halving the step it carries until it is spent.)
p.push(128)
p.mark(f"{gz_}_t")
sin_of(p, 256, cell=W["dg"])
p.load(W["d2"]).emit("mulq").push(0).emit("swap", "sub")   # -dy cos p
sin_of(p, cell=W["dg"])
p.load(W["s"]).emit("mulq", "sub")                         # - h sin p
p.push(0).emit("swap", "lt", f"jz {gz_}_d")
p.emit("dup").load(W["dg"]).emit("add", f"jmp {gz_}_s")
p.mark(f"{gz_}_d")
p.load(W["dg"]).emit("over", "sub")
p.mark(f"{gz_}_s")
p.push(1023).emit("and").store(W["dg"])
p.emit("shr 1", "dup", f"jz {gz_}_x", f"jmp {gz_}_t")
p.mark(f"{gz_}_x")
p.emit("drop", "ret")

# ISP: (P20b) where a lesser demon comes from -- two streets on from his
# node, trying side s first: on down the street if it goes on, else round
# its corner -> (w_bx, w_bz)
for s0 in range(0 if PALACE and not N_IMP else 4):         # (P114: nothing calls them with no swarm: IMEM)
    p.mark(L_ISP[s0])
    for t_ in range(4):
        k = (s0 + t_) % 4
        dx, dy, _ = city.DIRS[k]
        nt = p.label("ispt")
        p.load(CT["w1"]).emit(f"shr {2 * k}").push(3).emit("and", f"jz {nt}")
        p.load(ICX).push32(int(-dy * TILE * ONE)).emit("add").store(W["bx"])
        p.load(ICZ).push32(int(dx * TILE * ONE)).emit("add").store(W["bz"])
        p.load(CT["n1"]).push(CSTEP[k] + int(CMAP)).emit("add", "loadi").store(W["qy"])
        for j in (k, (k + 1) % 4, (k + 3) % 4):
            jx, jy, _ = city.DIRS[j]
            far = 9.0 if j == k else 7.0             # (20-25 off: deep in the haze)
            nj = p.label("ispj")
            p.load(W["qy"]).emit(f"shr {2 * j}").push(3).emit("and", f"jz {nj}")
            p.load(W["bx"]).push32(int(-jy * far * ONE)).emit("add").store(W["bx"])
            p.load(W["bz"]).push32(int(jx * far * ONE)).emit("add").store(W["bz"])
            p.emit("ret")
            p.mark(nj)
        p.emit("ret")
        p.mark(nt)
    p.load(ICX).store(W["bx"]).load(ICZ).store(W["bz"]).emit("ret")

# RSQRT: w_s = 1/sqrt(w_qx^2 + w_qz^2) by Newton, the square left in w_d2 --
# no divide on this machine. r0 = 0.08 converges for ranges under ~21.
# GAZE and the prowl's bore-in each carried the nine steps unrolled.
p.mark(L_RSQRT)
p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").store(W["d2"])
p.push(int(0.08 * ONE)).store(W["s"])
p.push(9)
p.mark(f"{gz_}_n")
p.load(W["s"]).emit("dup", "mulq").load(W["d2"]).emit("mulq", "shr 1")
p.push(int(1.5 * ONE)).emit("swap", "sub").load(W["s"]).emit("mulq").store(W["s"])
p.push(1).emit("sub", "dup", f"jz {gz_}_nx", f"jmp {gz_}_n")
p.mark(f"{gz_}_nx")
p.emit("drop", "ret")

# SHOT: the eye him - forward(w_oy) * w_head + left(w_oy) * w_d2, at py +
# w_dmg, into w_x, w_y, w_z (P12's shots share it: IMEM is full)
p.mark(L_SHOT)
for out, me, plus, fsgn in ((W["x"], PX, 0, 1), (W["z"], PZ, 256, -1)):
    sin_of(p, plus, cell=W["oy"])
    p.load(W["head"]).emit("mulq")
    if fsgn < 0:
        p.push(0).emit("swap", "sub")
    p.load(me).emit("add")
    sin_of(p, plus + 256, cell=W["oy"])              # left = forward(face + 256)
    p.load(W["d2"]).emit("mulq")
    if fsgn > 0:
        p.push(0).emit("swap", "sub")
    p.emit("add").store(out)
p.load(F["py"]).load(W["dmg"]).emit("add").store(W["y"])
p.emit("ret")

# BLEND: the camera registers toward (w_x, w_y, w_z, f_brg, w_dg) by
# smoothstep(w_k) -- position straight, the angles the short way round
p.mark(L_BLEND)
p.load(W["k"]).emit("dup", "mulq").push(3 * ONE).load(W["k"]).emit("dup", "add", "sub", "mulq")
p.store(W["k"])
for reg, src in ((spec.CAM_X, W["x"]), (spec.CAM_Y, W["y"]), (spec.CAM_Z, W["z"])):
    p.load(src).load(reg).emit("sub").load(W["k"]).emit("mulq").load(reg).emit("add").store(reg)
for reg, src in ((spec.CAM_YAW, F["brg"]), (spec.CAM_PITCH, W["dg"])):
    p.load(src).load(reg).emit("sub").push(512).emit("add").push(1023)
    p.emit("and").push(512).emit("sub").load(W["k"]).emit("mulq").load(reg)
    p.emit("add").push(1023).emit("and").store(reg)
p.emit("ret")

# NEAR: f_foe = the nearest live demon, or -1 (tear.py _nearest_enemy)
p.mark(L_NEAR)
p.set(F["foe"], -1).push32(1 << 30).store(W["d2"])
for d in range(0 if PALACE else 3):   # (ASCENSION A4: in the palace the archive's three are gone, st 4, every frame -- the body is nothing)
    nx = p.label("ne")
    p.load(dslot(d, "st")).push(3).emit("lt", f"jz {nx}")
    p.load(dslot(d, "x")).load(PX).emit("sub", "dup", "mulq")
    p.load(dslot(d, "z")).load(PZ).emit("sub", "dup", "mulq", "add", "dup")
    p.load(W["d2"]).emit("lt", f"jz {nx}_f")
    p.store(W["d2"]).set(F["foe"], d).emit(f"jmp {nx}")
    p.mark(f"{nx}_f")
    p.emit("drop")
    p.mark(nx)
p.emit("ret")

# FOE: f_foe = the nearest live demon ALOFT (tear.py _airborne_foe), or -1
fo = p.label("fo")
p.mark(L_FOE)
p.set(F["foe"], -1).push32(1 << 30).store(W["d2"])
for d in range(0 if PALACE else 3):   # (ASCENSION A4: in the palace the archive's three are gone, st 4, every frame -- the body is nothing)
    nx = p.label("fo_n")
    p.load(dslot(d, "st")).push(3).emit("lt", f"jz {nx}")         # alive
    p.load(dslot(d, "py")).load(dslot(d, "vy")).emit("or", f"jz {nx}")   # aloft (or
                                                                 # launched, in its hitstop)
    p.load(dslot(d, "x")).load(PX).emit("sub", "dup", "mulq")
    p.load(dslot(d, "z")).load(PZ).emit("sub", "dup", "mulq", "add", "dup")
    p.load(W["d2"]).emit("lt", f"jz {nx}_f")
    p.store(W["d2"]).set(F["foe"], d).emit(f"jmp {nx}")
    p.mark(f"{nx}_f")
    p.emit("drop")
    p.mark(nx)
p.emit("ret")

# P18: STEER -- turn his yaw toward w_head by at most w_dg, the short way
hi_, lo_ = p.label("sth"), p.label("stl")
p.mark(L_STEER)
p.load(W["head"]).load(YAW).emit("sub").push(512).emit("add")
p.push(1023).emit("and").push(512).emit("sub")           # gap, -512..511
p.emit("dup").load(W["dg"]).emit("swap", "lt", f"jz {hi_}")   # dg < gap: dg
p.emit("drop").load(W["dg"])
p.mark(hi_)
p.emit("dup").push(0).load(W["dg"]).emit("sub", "lt", f"jz {lo_}")   # gap < -dg: -dg
p.emit("drop").push(0).load(W["dg"]).emit("sub")
p.mark(lo_)
p.load(YAW).emit("add").push(1023).emit("and").store(YAW)
p.emit("ret")

# P34: RAY -- the line a shot takes from where he stands, along w_head:
# ray_len how far it goes (GUN_RANGE at most), ray_hit what stops it (0
# nothing, 1 a wall, 2 the key), (ray_x, ray_z) where. The town's own
# test of the street (L_ARENA, at the wall's face), a unit at a time and
# then halved back to an eighth -- the SAME line for the sight and for
# the bullet, so what is shown is what is hit. Nothing is aimed for him.
ry = p.label("ray")
p.mark(L_RAY)
sin_of(p, cell=W["head"])
p.push(0).emit("swap", "sub").store(RAY["dx"])           # forward x = -sin
sin_of(p, 256, cell=W["head"])
p.store(RAY["dz"])
# (from the gun: half a unit ahead of him and a seventh to his right --
# he comes no nearer a wall than that, so it is always in the street)
for o_, me, a_, b_, sg in (("ox", PX, "dx", "dz", "add"), ("oz", PZ, "dz", "dx", "sub")):
    p.load(RAY[a_]).push(GUN_F).emit("mulq").load(RAY[b_]).push(GUN_R).emit("mulq", sg)
    p.load(me).emit("add").store(RAY[o_])
p.load(HNDON).emit(f"jz {ry}_hand")
p.load(int(HNDW)).store(RAY["ox"]).load(int(HNDW) + 2).store(RAY["oz"])
p.mark(f"{ry}_hand")
p.set(AWC, SHOT_W).set(RAY["len"], 0).set(RAY["hit"], 0).set(RAY["step"], ONE)
p.mark(f"{ry}_l")
p.load(RAY["len"]).load(RAY["step"]).emit("add").store(RAY["len"])
p.push32(int(GUN_RANGE * ONE)).load(RAY["len"]).emit("lt", f"jz {ry}_t")
p.push32(int(GUN_RANGE * ONE)).store(RAY["len"]).emit(f"jmp {ry}_d")
p.mark(f"{ry}_t")
for c_, me, d_ in ((AR["x"], RAY["ox"], "dx"), (AR["z"], RAY["oz"], "dz")):
    p.load(RAY[d_]).load(RAY["len"]).emit("mulq").load(me).emit("add").store(c_)
p.emit(f"call {L_ARENA}", f"jz {ry}_o", f"jmp {ry}_l")
p.mark(f"{ry}_o")                                        # off the street: back, and halve
p.load(RAY["len"]).load(RAY["step"]).emit("sub").store(RAY["len"])
p.load(RAY["step"]).emit("shr 1").store(RAY["step"]).set(RAY["hit"], 1)
p.push(ONE >> 4).load(RAY["step"]).emit("lt", f"jz {ry}_d", f"jmp {ry}_l")
p.mark(f"{ry}_d")
# THE KEY (the player: "we can use the item as a target"): lying in its
# plaza, on the line and nearer than the wall, it is what the shot meets
_cut = _cut_at()                                       # (P112: the palace has no key: not emitted)
p.load(KEY).emit(f"jz {ry}_k", f"jmp {ry}_e")
p.mark(f"{ry}_k")
item_exists(p).emit(f"jz {ry}_e")
p.push(int(0.9 * ONE)).load(F["py"]).emit("lt", f"jz {ry}_g", f"jmp {ry}_e")   # (fired from the air: over it)
p.mark(f"{ry}_g")
p.load(KX).load(RAY["ox"]).emit("sub").store(W["qx"]).load(KZ).load(RAY["oz"]).emit("sub").store(W["qz"])
p.load(W["qx"]).load(RAY["dx"]).emit("mulq").load(W["qz"]).load(RAY["dz"]).emit("mulq", "add")
p.store(W["d2"])                                         # how far along the line
p.push(0).load(W["d2"]).emit("lt", f"jz {ry}_e")
p.load(W["d2"]).load(RAY["len"]).emit("lt", f"jz {ry}_e")
p.load(W["qx"]).load(RAY["dz"]).emit("mulq").load(W["qz"]).load(RAY["dx"]).emit("mulq", "sub")
p.emit("dup").push(KEY_R).emit("lt", f"jz {ry}_x")       # ...and how far off it
p.push(-KEY_R).emit("swap", "lt", f"jz {ry}_e")
p.load(W["d2"]).store(RAY["len"]).set(RAY["hit"], 2)
p.emit(f"jmp {ry}_e")
p.mark(f"{ry}_x")
p.emit("drop")
_cut_off(_cut)
p.mark(f"{ry}_e")
# P124: THE RUN'S DOWNWARD LINE STOPS WHERE IT MEETS THE FLOOR -- the yellow mark (YAD 1) or a close shot's
# reach ahead (YAD 2). A body's width past it is tried for bodies (one standing on the mark is on the line);
# the line is put back to the floor below if none is.
# (P125: the floor's reach is the hold's -- GD_FAR less GD_STEP a frame of Down held; and a body DOWN is met
#  anywhere short of where the line ends, as one standing is: YCQ, CQ_REACH when the gun is level)
cp_ = p.label("raycap")
# ASCENSION D1 (the player: "if the enemy laying on the ground they should not get hurt by bullets unless its
# the downward shot like excution or tank targeting"): a LEVEL round meets nothing that lies -- P44's close
# reach (2.6) is kept only for the body he has chosen and holds (R: the tank's targeting, P99); the downward
# shots (the execution, the air's on its mark) set it below, to where their line meets the floor
p.push(0).load(LOCK).push(CQ_REACH).emit("mul", "add").store(YCQ)
p.load(YAD).emit(f"jz {cp_}")
p.load(YDR)                                    # (R1: the hold's reach, or the body's)
p.load(YAD).push(1).emit("eq", f"jz {cp_}_d")
p.emit("drop")
p.load(LNDX).load(RAY["ox"]).emit("sub").load(RAY["dx"]).emit("mulq")
p.load(LNDZ).load(RAY["oz"]).emit("sub").load(RAY["dz"]).emit("mulq", "add")
p.mark(f"{cp_}_d")
p.push(E_R).emit("add", "dup", "dup").store(YCQ).load(RAY["len"]).emit("lt", f"jz {cp_}_k")
p.store(RAY["len"]).set(RAY["hit"], -2).emit(f"jmp {cp_}")
p.mark(f"{cp_}_k")
p.emit("drop")
p.mark(cp_)
# P37: ...or AN ENEMY that is up: on the line, within its body's
# width of it, and nearer than whatever the line met before (3 + its
# number). The same test the key has; nothing is aimed for him.
# P47 (his tape of the reactor: 59 rounds fired locked on his
# double in its corner, and ONE reached it -- the line left the
# floor a hair before the body's middle, so the wall had it): a
# body standing against a wall is in FRONT of the wall. The line
# that met a wall is let run a fifth of a unit on while the
# bodies are tried, and put back if none is there.
rw = p.label("raywall")
p.load(RAY["hit"]).push(1).emit("eq", f"jz {rw}")
p.load(RAY["len"]).push(int(0.2 * ONE)).emit("add").store(RAY["len"]).set(RAY["hit"], -1)
p.mark(rw)
# (P126: the seven bodies by one loop over their records -- the same tests, in the same order; the program
#  needed the room)
rl_ = p.label("raybodies")
assert all(int(e_["st"]) == int(e_["pos"]) + 5 and e_["k"] == i_ for i_, e_ in enumerate(ENEMY))
p.set(YRYK, 0)
p.mark(rl_)
p.push(int(YREC)).load(YRYK).emit("add", "loadi").store(YRYR)
p.load(YRYR).push(5).emit("add", "loadi", f"jz {rl_}_n")
p.load(YRYR).emit("loadi").load(RAY["ox"]).emit("sub").store(W["qx"])
p.load(YRYR).push(1).emit("add", "loadi").load(RAY["oz"]).emit("sub").store(W["qz"])
p.load(W["qx"]).load(RAY["dx"]).emit("mulq").load(W["qz"]).load(RAY["dz"]).emit("mulq", "add").store(W["d2"])
p.push(0).load(W["d2"]).emit("lt", f"jz {rl_}_n")
p.load(W["d2"]).load(RAY["len"]).emit("lt", f"jz {rl_}_n")
p.load(YRYR).push(5).emit("add", "loadi").push(2).emit("eq", f"jz {rl_}_up")
p.load(W["d2"]).load(YCQ).emit("lt", f"jz {rl_}_n")
p.mark(f"{rl_}_up")
p.load(W["qx"]).load(RAY["dz"]).emit("mulq").load(W["qz"]).load(RAY["dx"]).emit("mulq", "sub")
p.emit("dup").push(E_R).emit("lt", f"jz {rl_}_x")
p.push(-E_R).emit("swap", "lt", f"jz {rl_}_n")
p.load(W["d2"]).store(RAY["len"]).load(YRYK).push(3).emit("add").store(RAY["hit"])
p.emit(f"jmp {rl_}_n")
p.mark(f"{rl_}_x")
p.emit("drop")
p.mark(f"{rl_}_n")
p.addi(YRYK, 1).load(YRYK).push(len(ENEMY)).emit("lt", f"jz {rl_}_e", f"jmp {rl_}")
p.mark(f"{rl_}_e")
for e_ in (() if PALACE else ENEMY):
    rn = p.label("rayenemy")
    p.load(e_["st"]).emit(f"jz {rn}")
    p.load(int(e_["pos"])).load(RAY["ox"]).emit("sub").store(W["qx"])
    p.load(int(e_["pos"]) + 1).load(RAY["oz"]).emit("sub").store(W["qz"])
    p.load(W["qx"]).load(RAY["dx"]).emit("mulq").load(W["qz"]).load(RAY["dz"]).emit("mulq", "add")
    p.store(W["d2"])
    p.push(0).load(W["d2"]).emit("lt", f"jz {rn}")
    p.load(W["d2"]).load(RAY["len"]).emit("lt", f"jz {rn}")
    p.load(e_["st"]).push(2).emit("eq", f"jz {rn}_up")
    (p.load(W["d2"]).load(YCQ) if PALACE else p.load(W["d2"]).push(CQ_REACH)).emit("lt", f"jz {rn}")
    p.mark(f"{rn}_up")
    p.load(W["qx"]).load(RAY["dz"]).emit("mulq").load(W["qz"]).load(RAY["dx"]).emit("mulq", "sub")
    p.emit("dup").push(E_R).emit("lt", f"jz {rn}_x")
    p.push(-E_R).emit("swap", "lt", f"jz {rn}")
    p.load(W["d2"]).store(RAY["len"]).set(RAY["hit"], 3 + e_["k"])
    p.emit(f"jmp {rn}")
    p.mark(f"{rn}_x")
    p.emit("drop")
    p.mark(rn)
rw2 = p.label("raywall")
p.load(RAY["hit"]).push(-1).emit("eq", f"jz {rw2}")
p.load(RAY["len"]).push(int(0.2 * ONE)).emit("sub").store(RAY["len"]).set(RAY["hit"], 1)
p.mark(rw2)
cq_ = p.label("raycap")
p.load(RAY["hit"]).push(-2).emit("eq", f"jz {cq_}")
p.load(RAY["len"]).push(E_R).emit("sub").store(RAY["len"]).set(RAY["hit"], 1)
p.mark(cq_)
# P47 ("a targeted gun shot should always land"): locked on a
# body, IT is what the line meets -- whatever else stands on it
rl = p.label("raylock")
p.load(LOCK).emit(f"jz {rl}")
p.push(-1).load(TSEL).emit("lt").load(TSEL).push(NE).emit("lt", "and", f"jz {rl}")
p.load(TGTX).load(RAY["ox"]).emit("sub").load(RAY["dx"]).emit("mulq")
p.load(TGTZ).load(RAY["oz"]).emit("sub").load(RAY["dz"]).emit("mulq", "add").store(W["d2"])
p.push(0).load(W["d2"]).emit("lt", f"jz {rl}")
p.load(W["d2"]).store(RAY["len"]).load(TSEL).push(3).emit("add").store(RAY["hit"])
p.mark(rl)
for c_, me, d_ in ((RAY["x"], RAY["ox"], "dx"), (RAY["z"], RAY["oz"], "dz")):
    p.load(RAY[d_]).load(RAY["len"]).emit("mulq").load(me).emit("add").store(c_)
p.set(AWC, AR_W)
p.emit("ret")

p.mark(L_RING)
p.set(SG["gt"], 0).set(SG["gr"], 3).emit("ret")

# FIRE -- a round leaves the gun along w_head (the shot's frame; or, P36,
# in the locked run, the release itself)
fr_ = p.label("fire")
p.mark(L_FIRE)
knob(p, "mag")
p.emit(f"jz {fr_}_s")                                  # (0: it never runs dry)
p.load(SHOTS)
knob(p, "mag")
p.emit("lt", f"jz {fr_}")
p.addi(SHOTS, 1).load(SHOTS)
knob(p, "mag")
p.emit("lt", f"jz {fr_}_e", f"jmp {fr_}_s")
p.mark(f"{fr_}_e")
p.set(RLD, RELOAD)                                     # the last round: it reloads
p.mark(f"{fr_}_s")
p.load(YAD).emit(f"jz {fr_}_ad")
p.load(YADH).store(W["head"])
p.mark(f"{fr_}_ad")
p.emit(f"call {L_RAY}")
# P37: locked, the round goes at the SPOT (its height and what it
# does to who it strikes); else the gun's own height, and mid
fy_ = p.label("firey")
# P46: the round leaves HIS HAND; locked, it flies to the spot's
# height on the target along the line between them -- and what
# it does there is where it lands, not what was chosen
p.load(F["py"]).push(HAND_UP).emit("add").store(LS0)
p.load(HNDON).emit(f"jz {fy_}_g")
p.load(int(HNDW) + 1).store(LS0)
p.mark(f"{fy_}_g")
p.load(LS0).store(W["bx"]).set(W["bz"], 3).set(DVQ, 0)
p.load(YAD).emit(f"jz {fy_}_nad")
aim_floor_y(p)
p.emit("dup").store(W["bx"]).load(LS0).emit("sub").store(DVR)
p.set(W["bz"], 1).emit(f"jmp {fy_}_dv")
p.mark(f"{fy_}_nad")
p.load(LOCK).emit(f"jz {fy_}")
p.load(TGTY).store(W["bx"]).load(SPOT).store(W["bz"])
p.load(TGTY).load(LS0).emit("sub").store(DVR)
p.mark(f"{fy_}_dv")
p.load(RAY["len"]).emit("dup").push(int(0.75 * ONE)).emit("lt", f"jz {fy_}_d")
p.emit("drop").push(int(0.75 * ONE))
p.mark(f"{fy_}_d")
p.store(DVD).emit(f"call {L_QDIV}")
p.mark(fy_)
p.set(GUNK, GUN_KICK).set(MUZT, 3)
p.push(1).load(BNX).emit("sub", "dup").store(BNX)      # the other slot
p.load(DVQ).push(int(BSL)).load(BNX).emit("add", "storei")
p.push(len(BK)).emit("mul").push(int(BUL[0]["ex"])).emit("add").store(W["k"])
for name, ops in (("ex", (f"load {int(RAY['x'])}",)), ("ez", (f"load {int(RAY['z'])}",)),
                  ("dx", (f"load {int(RAY['dx'])}",)), ("dz", (f"load {int(RAY['dz'])}",)),
                  ("rem", (f"load {int(RAY['len'])}", "push 2", "add")),
                  ("y", (f"load {int(W['bx'])}",) if L4 else (f"load {int(F['py'])}", f"push {GUN_Y}", "add")),
                  ("yaw", (f"load {int(W['head'])}",)),
                  # (the hit's word. Layer 4: what it meets, 0..15 | charged << 4 | spot << 5)
                  ("hit", (f"load {int(F['mv'])}", f"push {MOVE['gun']}", "sub", "push 16", "mul",
                           f"load {int(RAY['hit'])}", "add", f"load {int(W['bz'])}", "push 32", "mul", "add")
                   # (P44, the lab: | 256 for a round whose line met its mark nearer than CQ_REACH)
                   + ((f"load {int(RAY['len'])}", f"push {CQ_REACH}", "lt", "push 256", "mul", "add") if LAB else ())
                   if L4 else
                   (f"load {int(F['mv'])}", f"push {MOVE['gun']}", "sub", "push 4", "mul",
                    f"load {int(RAY['hit'])}", "add"))):
    p.emit(*ops).load(W["k"]).push(BK[name]).emit("add", "storei")
if SOUND_ON:                                           # (X3: ...and the report's low body under it)
    p.set(int(PLAYD["step"]) + 1, int(SND_REPORT)).set(SG_T["st"], 0)
p.set(SG_T["nt"], 0)                                   # the crack, and the kick:
p.push(3).load(F["mv"]).push(MOVE["gun"]).emit("sub").push(4).emit("mul", "add").store(F["shake"])
p.mark(fr_)                                            # 3 frames, the charged one 7
p.emit("ret")

# P34: LAND -- bullet w_k has come to the end of its line. A wall or the
# key: the burst there, and the thud; the charged shot shakes the lens;
# the key rings and leaps. (Out of range it is simply gone.)
ld = p.label("landed")
p.mark(L_LAND)
p.load(W["k"]).push(len(BK)).emit("mul").push(int(BUL[0]["ex"])).emit("add").store(W["k"])

def bf(name):
    p.load(W["k"]).push(BK[name]).emit("add", "loadi")
bf("hit")
p.push(15).emit("and").push(3).emit("lt", f"jz {ld}_rb")
p.set(RHN, 0)
p.mark(f"{ld}_rb")
bf("hit")
p.push(15).emit("and", f"jz {ld}")
for k_, name in enumerate(("ex", "y", "ez")):
    bf(name)
    p.store(int(SPK) + k_)
p.set(int(SPK) + 3, SPARK_FOR).set(SPKM, HOT_M)
p.set(int(PLAYD["step"]) + 1, int(SND_STEP)).set(SG["st"], 0)
bf("hit")
p.push(16 if L4 else 4).emit("and", f"jz {ld}_c")
p.set(F["shake"], 4)
p.mark(f"{ld}_c")
bf("hit")
p.push(15 if L4 else 3).emit("and").push(2).emit("eq", f"jz {ld}_k")
p.set(KHIT, 40).set(SG["gt"], 0).set(SG["gr"], 3)
p.emit(f"jmp {ld}")
p.mark(f"{ld}_k")
# P37: AN ENEMY, STRUCK. A round is 1 off it, the charged one 3;
# HIGH it is doubled; LOW it is held three times as long (it does
# not come on); and it flashes.
bf("hit")
p.emit("shr 4").push(1).emit("and").push(2).emit("mul").push(1).emit("add").store(W["dmg"])
p.push(12).store(W["stop"])
# P44: THE CLOSE-QUARTERS SHOT: three times the round, and it
# holds the body twenty-four frames more
bf("hit")
p.push(256).emit("and", f"jz {ld}_ncq")
p.load(W["dmg"]).push(3).emit("mul").store(W["dmg"]).addi(W["stop"], 24)
p.mark(f"{ld}_ncq")
if BODY_ROWS:
    # (R1: the round met ONE body -- its number in the round's word less 3 -- so the seven copies of 193 words
    # are one, through that body's record)
    le = p.label("lander")
    bf("hit")
    p.push(15).emit("and").push(3).emit("sub", "dup").store(ER_K)
    p.push(0).emit("lt", "push 1", "xor").load(ER_K).push(len(ENEMY)).emit("lt", "and", f"jz {le}")
    p.push(int(YREC)).load(ER_K).emit("add", "loadi").store(ER_R)
    p.set(HITZ, 1).set(SPKM, RHIT_M)
    r_ld(p, "st").push(2).emit("eq", f"jz {le}_zu", f"jmp {le}_zz")
    p.mark(f"{le}_zu")
    bf("hit")
    p.emit("shr 5").push(3).emit("and", "dup").store(HITZ).push(3).emit("eq", f"jz {le}_zl")
    p.set(HITZ, 1)
    bf("y")
    a_at(p, EY).emit("loadi", "sub").store(LS2)
    p.load(LS2).push(ZONE_TOP).emit("lt").push(-1).load(LS2).emit("lt", "and", f"jz {ld}")
    p.load(LS2).push(ZONE_HEAD).emit("lt", f"jz {le}_zh")
    p.load(LS2).push(ZONE_LEGS).emit("lt", f"jz {le}_ze")
    p.set(HITZ, 2).emit(f"jmp {le}_ze")
    p.mark(f"{le}_zh")
    p.set(HITZ, 0).emit(f"jmp {le}_ze")
    p.mark(f"{le}_zl")
    p.push(int(SPOTY)).load(HITZ).emit("add", "loadi")
    a_at(p, EY).emit("loadi", "add").store(int(SPK) + 1)
    p.mark(f"{le}_ze")
    p.load(HITZ).emit(f"jz {le}_eh")
    p.load(HITZ).push(2).emit("eq", f"jz {le}_zz")
    p.load(W["stop"]).push(3).emit("mul").store(W["stop"]).emit(f"jmp {le}_zz")
    p.mark(f"{le}_eh")
    p.load(W["dmg"]).push(2).emit("mul").store(W["dmg"]).addi(W["stop"], 12)
    p.mark(f"{le}_zz")
    p.push(1)
    a_at(p, YZP).emit("storei")
    bf("hit")
    p.emit("shr 4").push(1).emit("and").store(YCH)
    p.emit(f"call {L_YWR}")
    r_ld(p, "st").push(2).emit("eq").store(LS0)
    r_ld(p, "t").store(LS1)
    p.load(ER_K).store(YK).load(ER_R).store(YAB)                       # (fall_kind: the charged round's heavy)
    bf("hit")
    p.emit("shr 4").push(1).emit("and", f"call {L_YFK}")
    p.load(HITZ).push(0).emit("eq", "push 1", "xor", "shl 1").load(YSHP).emit("add").push(4).emit("add")
    a_at(p, YRK).emit("storei")
    p.load(YSHP).push(1).emit("xor").store(YSHP)
    enemy_hurt_row(p)
    r_ld(p, "stun")
    a_at(p, YR0).emit("storei")
    p.load(LS0).emit(f"jz {le}_wu")
    p.load(LS1)
    r_st(p, "t")
    p.mark(f"{le}_wu")
    p.load(HITZ).push(2).emit("eq")
    r_ld(p, "st").push(1).emit("eq", "and", f"jz {le}_nt")
    bf("hit")
    p.push(256 + 16).emit("and", f"jz {le}_nt")
    r_set(p, "st", 2)
    r_set(p, "t", DOWN_FOR - TRIP)
    p.push(3)
    a_at(p, YFALL).emit("storei")
    p.push(DOWN_FOR - TRIP)
    a_at(p, YF0).emit("storei")
    p.mark(f"{le}_nt")
    p.load(ER_K).store(HK)
    bf("hit")
    p.emit("shr 4").push(1).emit("and").push(MOVE["gun"]).emit("add").store(HM)
    bf("hit")
    p.push(256).emit("and", f"jz {le}_ncq")
    p.set(HM, MOVE["gun_charged"])
    p.mark(f"{le}_ncq")
    bf("dx")
    p.store(HDX)
    bf("dz")
    p.store(HDZ).emit(f"call {L_HITR}")
    p.emit(f"jmp {ld}")
    p.mark(le)
for e_ in ([] if BODY_ROWS else ENEMY):
    le = p.label("lande")
    bf("hit")
    p.push(15).emit("and").push(3 + e_["k"]).emit("eq", f"jz {le}")
    # P46: WHERE THE ROUND MEETS IT, above its own feet: over its
    # head or under its feet it meets nothing; the HEAD doubles
    # the round and holds it twelve frames more; the LEGS hold it
    # three times as long -- and a charged or a close round there
    # takes them from under it. (Down, it is all body.)
    # (P47: a round fired LOCKED lands -- on the part he chose,
    # wherever the body has got to since; its burst is there, red)
    p.set(HITZ, 1).set(SPKM, RHIT_M)
    p.load(e_["st"]).push(2).emit("eq", f"jz {le}_zu", f"jmp {le}_zz")
    p.mark(f"{le}_zu")
    bf("hit")
    p.emit("shr 5").push(3).emit("and", "dup").store(HITZ).push(3).emit("eq", f"jz {le}_zl")
    p.set(HITZ, 1)
    bf("y")
    p.load(int(EY) + e_["k"]).emit("sub").store(LS2)
    p.load(LS2).push(ZONE_TOP).emit("lt").push(-1).load(LS2).emit("lt", "and", f"jz {ld}")
    p.load(LS2).push(ZONE_HEAD).emit("lt", f"jz {le}_zh")
    p.load(LS2).push(ZONE_LEGS).emit("lt", f"jz {le}_ze")
    p.set(HITZ, 2).emit(f"jmp {le}_ze")
    p.mark(f"{le}_zh")
    p.set(HITZ, 0).emit(f"jmp {le}_ze")
    p.mark(f"{le}_zl")
    p.push(int(SPOTY)).load(HITZ).emit("add", "loadi").load(int(EY) + e_["k"]).emit("add").store(int(SPK) + 1)
    p.mark(f"{le}_ze")
    p.load(HITZ).emit(f"jz {le}_eh")
    p.load(HITZ).push(2).emit("eq", f"jz {le}_zz")
    p.load(W["stop"]).push(3).emit("mul").store(W["stop"]).emit(f"jmp {le}_zz")
    p.mark(f"{le}_eh")
    p.load(W["dmg"]).push(2).emit("mul").store(W["dmg"]).addi(W["stop"], 12)
    p.mark(f"{le}_zz")
    p.set(int(YZP) + e_["k"], 1)
    bf("hit")                                     # P94: ...and it pays the meter, by its WAY
    p.emit("shr 4").push(1).emit("and").store(YCH)
    p.emit(f"call {L_YWR}")
    # (P44: a round into a body already DOWN does not stand it up to fall again)
    p.load(e_["st"]).push(2).emit("eq").store(LS0).load(e_["t"]).store(LS1)
    # P97: a round's own: thrown by a charged one; else dropped, folded, cut down by where it went in --
    # and the flinch is where it went in too (it was the last fist's)
    def _charged():
        bf("hit")
        p.emit("shr 4").push(1).emit("and")
    fall_kind(e_, _charged)
    # (P98: a ROUND's jolt is its own -- 4 to 7: high or low, one side and then the other)
    p.load(HITZ).push(0).emit("eq", "push 1", "xor", "shl 1").load(YSHP).emit("add").push(4).emit("add").store(int(YRK) + e_["k"])
    p.load(YSHP).push(1).emit("xor").store(YSHP)
    enemy_hurt(p, e_)
    p.load(e_["stun"]).store(int(YR0) + e_["k"])
    p.load(LS0).emit(f"jz {le}_wu")
    p.load(LS1).store(e_["t"])
    p.mark(f"{le}_wu")
    p.load(HITZ).push(2).emit("eq").load(e_["st"]).push(1).emit("eq", "and", f"jz {le}_nt")
    bf("hit")
    p.push(256 + 16).emit("and", f"jz {le}_nt")
    p.set(e_["st"], 2).set(e_["t"], DOWN_FOR - TRIP)
    p.set(int(YFALL) + e_["k"], 3).set(int(YF0) + e_["k"], DOWN_FOR - TRIP)
    p.mark(f"{le}_nt")
    p.set(HK, e_["k"])
    bf("hit")
    p.emit("shr 4").push(1).emit("and").push(MOVE["gun"]).emit("add").store(HM)
    bf("hit")
    p.push(256).emit("and", f"jz {le}_ncq")
    p.set(HM, MOVE["gun_charged"])
    p.mark(f"{le}_ncq")
    bf("dx")
    p.store(HDX)
    bf("dz")
    p.store(HDZ).emit(f"call {L_HITR}")
    p.emit(f"jmp {ld}")
    p.mark(le)
p.mark(ld)
p.emit("ret")
# P42: WHAT A BLOW DOES TO A BODY (HK it, HM the move, HDX/HDZ its
# way): the move's speed, by the knock knob, over the body's own
# weight and the weight knob's -- added to its speed along the
# floor; a launcher's rise the same way, by the lift knob; and it
# leans back by how hard it was sent.
p.emit(f"jmp {L_HITR}_over")
# ( worth -- ) P98: STRUCK ON THE FLOOR (YAB the body's record, YK which) -- his heel, or a round fired
# down into it: that much off it; it bucks where it lies; the world stopped five frames, the lens shaken,
# the blow's sound, the burst on it. A body that was only off its feet and is finished by it lies the
# whole count again, and the world stops for that as for any last blow.
p.mark(L_FLOOR)
p.store(YSR)

def _floor_fx():
    p.set(F["stop"], 5).set(F["shake"], 9).set(SFX_T, 0).set(SFX_H, 0)
    p.load(YAB).emit("loadi").store(int(SPK)).load(YAB).push(1).emit("add", "loadi").store(int(SPK) + 2)
    p.set(int(SPK) + 1, int(0.25 * ONE)).set(int(SPK) + 3, SPARK_FOR)
    p.push(int(ZMESH_T) + 1).emit("loadi").store(SPKM)
_floor_fx()                                    #  shake and spark FIRST, so the critical stance's +6 frames,
p.load(YSR).store(W["dmg"]).emit(f"call {L_DMGX}").load(W["dmg"]).store(YSR)   # shake 16 and gore land
p.set(YWAY, 0x10E).set(YSV, 30).emit(f"call {L_YPAY}")
p.load(YAB).push(6).emit("add", "loadi").load(YSR).emit("sub").load(YAB).push(6).emit("add", "storei")
p.push(8).load(YAB).push(8).emit("add", "storei")
p.push(6).push(int(YJOLT)).load(YK).emit("add", "storei")
p.emit("ret")
# ( heavy -- ) P97, P98: how the body YK (its record YAB) will go down; or, down already, that it bucks
p.mark(L_YFK)
p.load(YAB).push(5).emit("add", "loadi").push(2).emit("eq", f"jz {L_YFK}_up")
p.emit("drop").push(6).push(int(YJOLT)).load(YK).emit("add", "storei", "ret")
p.mark(f"{L_YFK}_up")
p.emit(f"jz {L_YFK}_l")
p.push(0).emit(f"jmp {L_YFK}_s")
p.mark(f"{L_YFK}_l")
p.load(HITZ).push(1).emit("add")
p.mark(f"{L_YFK}_s")
p.push(int(YFALL)).load(YK).emit("add", "storei")
p.push(0).push(int(YF0)).load(YK).emit("add", "storei", "ret")
p.mark(L_HITR)
if KIN_SWEEP:                             # (K2: the sweep sends a body straight out from him -- its bearing from where he is)
    ks_ = p.label("kinsweep")
    p.load(YFKA).load(HM).push(MOVE["special"]).emit("eq", "and", f"jz {ks_}")
    p.load(W["qx"]).store(KSX).load(W["qz"]).store(KSZ).load(F["brg"]).store(KSB)
    p.push(int(YREC)).load(HK).emit("add", "loadi").store(LS1)
    p.load(LS1).emit("loadi").load(PX).emit("sub").store(W["qx"])
    p.load(LS1).push(1).emit("add", "loadi").load(PZ).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    sin_of(p, cell=F["brg"])
    p.push(0).emit("swap", "sub").store(HDX)
    sin_of(p, 256, cell=F["brg"])
    p.store(HDZ)
    p.load(KSX).store(W["qx"]).load(KSZ).store(W["qz"]).load(KSB).store(F["brg"])
    p.mark(ks_)
if KIN_AIR:
    KIN_RISE, KIN_BASE, KIN_FALL, KIN_SPIKE, KIN_POP = 0.5, 0.04, 1.5, 0.08, 0.10
    KLF, KJP, KJN, KUP, KJG = cart.var("kin_lift"), cart.var("kin_at"), cart.var("kin_n"), cart.var("kin_up"), cart.var("kin_juggle", len(ENEMY))
_wn = int(KNOTCH) + [k_[0] for k_ in KNOBS].index("weight")

def _over_weight():
    p.push(int(INVM_T)).load(HK).emit("add", "loadi", "mulq")
    p.push(int(INVW_T) - INVW_LO).load(_wn).emit("add", "loadi", "mulq")
p.push(int(KNOCK_T)).load(HM).emit("add", "loadi")
knob(p, "knock").emit("mulq")
_over_weight()
p.push(int(ZKNOCK_T)).load(HITZ).emit("add", "loadi", "mulq")      # (P46: the body is sent; the head less; the legs hardly)
p.store(IMPV)
# P97: A BODY DROPPED, FOLDED OR CUT DOWN GOES DOWN WHERE IT STOOD -- a quarter of the blow's send. (It
# slid a unit and a half along the floor on its knees. What is THROWN is sent as it was.)
sf_ = p.label("softsend")
p.push(int(YREC)).load(HK).emit("add", "loadi").push(5).emit("add", "loadi").push(2).emit("eq")
p.push(int(YFALL)).load(HK).emit("add", "loadi").push(0).emit("eq", "push 1", "xor", "and", f"jz {sf_}")
p.load(IMPV).emit("shr 2").store(IMPV)
p.mark(sf_)
if KIN_AIR:                               # (K1: a hook thrown in his rise sends it UP: a quarter of its send along the floor)
    p.load(HM).push(MOVE["lead_hook"]).emit("eq").load(KRV).push(0).emit("eq", "push 1", "xor", "and", f"jz {L_HITR}_ku")
    p.load(IMPV).emit("shr 2").store(IMPV)
    p.set(F["vx"], 0).set(F["vz"], 0)        # (and his own lunge ends at the blow: it carried him through the body)
    p.mark(f"{L_HITR}_ku")
    p.load(KHG).push(0).emit("eq", "push 1", "xor").load(KHK).load(HK).emit("eq", "and", f"jz {L_HITR}_kw")   # (...nor a blow on the body hung with him)
    p.set(IMPV, 0)
    p.mark(f"{L_HITR}_kw")
    # (...and a jab or a cross on a body aloft: it has nothing to be sent from)
    p.push(MOVE["cross"]).load(HM).emit("lt", "push 1", "xor")
    p.push(0).push(int(EY)).load(HK).emit("add", "loadi", "lt", "and", f"jz {L_HITR}_kv")
    p.load(IMPV).emit("shr 2").store(IMPV)
    p.mark(f"{L_HITR}_kv")
for arr_, d_ in ((EVX, HDX), (EVZ, HDZ)):
    p.push(int(arr_)).load(HK).emit("add").store(LS1)
    p.load(d_).load(IMPV).emit("mulq").load(LS1).emit("loadi", "add").load(LS1).emit("storei")
p.push(int(LIFT_T)).load(HM).emit("add", "loadi")
knob(p, "lift").emit("mulq")
_over_weight()
p.push(int(ZLIFT_T)).load(HITZ).emit("add", "loadi", "mulq")
if KIN_AIR:
    # ASCENSION K1 (4.3; the player, 2026-12-04, of his own tapes -- 56 of 82 lead hooks thrown while he
    # RISES, the launcher once in 26 minutes, no body ever off the ground: "Rising hook launches"). WHAT HE IS
    # DOING IN THE AIR IS WHAT THE BLOW DOES TO THE BODY:
    #   a lead hook landed while he rises THROWS IT UP with his own rise (and a little: KIN_BASE), over its weight;
    #   a jab or a cross landed while he falls, on a body aloft, DRIVES IT DOWN by his fall;
    #   a round on a body aloft, or a blow not driven down, HOLDS IT UP (its fall stopped, a little rise).
    # And each throw or hold is half the one before until the body has stood on the floor again (a count a body).
    kl = p.label("kin")
    p.store(KLF)
    p.push(int(KJG)).load(HK).emit("add").store(KJP)
    p.push(0).push(int(EY)).load(HK).emit("add", "loadi", "lt", "dup").store(KUP).emit(f"jz {kl}_g", f"jmp {kl}_a")
    p.mark(f"{kl}_g")
    p.push(0).load(KJP).emit("storei")                                          # (it stands: the count begins again)
    p.mark(f"{kl}_a")

    def _halved(tag_):                                                           # ( v -- v >> its count ), and the count one more
        p.load(KJP).emit("loadi").store(KJN)
        p.mark(f"{kl}_{tag_}h")
        p.load(KJN).emit(f"jz {kl}_{tag_}c")
        p.emit("shr 1").addi(KJN, -1).emit(f"jmp {kl}_{tag_}h")
        p.mark(f"{kl}_{tag_}c")
        p.load(KJP).emit("loadi").push(1).emit("add", "mini 6").load(KJP).emit("storei")
    # (the hook: by his rise WHEN HE THREW IT -- kin_rise, kept at Y's press. At its landing he is ten frames
    # on and nearly at his height: by his rise then, only a hook thrown in a jump's first five frames threw)
    p.load(HM).push(MOVE["lead_hook"]).emit("eq", f"jz {kl}_air")
    p.load(KRV).emit(f"jz {kl}_e")
    p.load(KRV).push(int(KIN_RISE * ONE)).emit("mulq").push(int(KIN_BASE * ONE)).emit("add")
    _over_weight()
    _halved("r")
    p.load(KLF).emit("add").store(KLF).set(KRV, 0)
    p.set(KHG, KIN_HANG).load(HK).store(KHK).emit(f"jmp {kl}_e")
    p.mark(f"{kl}_air")
    p.load(KUP).emit(f"jz {kl}_e")                                             # (the rest is for a body aloft)
    p.load(HM).push(MOVE["gun"]).emit("eq").load(HM).push(MOVE["gun_charged"]).emit("eq", "or", f"jz {kl}_fist", f"jmp {kl}_pop")
    p.mark(f"{kl}_fist")
    p.push(MOVE["cross"]).load(HM).emit("lt", f"jz {kl}_j1", f"jmp {kl}_e")    # (the jab, the cross)
    p.mark(f"{kl}_j1")
    p.push(0).load(F["py"]).emit("lt", f"jz {kl}_pop")                         # (he is off the floor...
    p.load(F["pvy"]).push(0).emit("lt", f"jz {kl}_pop")                        # ...and falling: he drives it down)
    p.load(F["pvy"]).push(int(KIN_FALL * ONE)).emit("mulq").push(int(KIN_SPIKE * ONE)).emit("sub")
    p.load(KLF).emit("add").store(KLF).emit(f"jmp {kl}_e")
    p.mark(f"{kl}_pop")                                                         # (a round, or a blow not driven: it is
    p.push(int(KIN_POP * ONE))                                                  #  held up -- half as long each time)
    _halved("p")
    p.load(KHG).emit(f"jz {kl}_nh")                                            # (and hung, the hang with it: 16, 8, 4 frames more)
    p.load(KHK).load(HK).emit("eq", f"jz {kl}_nh")
    p.push(32).load(KJP).emit("loadi").store(KJN)
    p.mark(f"{kl}_th")
    p.load(KJN).emit(f"jz {kl}_tc")
    p.emit("shr 1").addi(KJN, -1).emit(f"jmp {kl}_th")
    p.mark(f"{kl}_tc")
    p.load(KHG).emit("add", f"mini {KIN_HANG + 10}").store(KHG)
    p.mark(f"{kl}_nh")
    p.push(int(EVY)).load(HK).emit("add", "loadi", "sub", "dup").push(0).emit("swap", "lt", f"jz {kl}_pn")   # (0 < what it lacks)
    p.load(KLF).emit("add").store(KLF).emit(f"jmp {kl}_e")
    p.mark(f"{kl}_pn")
    p.emit("drop")
    p.mark(f"{kl}_e")
    p.load(KLF)
p.push(int(EVY)).load(HK).emit("add").store(LS1)
p.load(LS1).emit("loadi", "add", "dup").push(LIFT_MAX).emit("lt", f"jz {L_HITR}_lc")     # (a rise is a rise: blows
p.emit(f"jmp {L_HITR}_ls")                                                              # stacked do not stack it)
p.mark(f"{L_HITR}_lc")
p.emit("drop").push(LIFT_MAX)
p.mark(f"{L_HITR}_ls")
p.load(LS1).emit("storei")
p.push(int(ETL)).load(HK).emit("add").store(LS1)
p.load(IMPV).push(600).emit("mul", "shr 16").push(int(ZLEAN_T)).load(HITZ).emit("add", "loadi", "add")   # (the head snaps back)
p.load(LS1).emit("loadi", "add", "dup").push(150).emit("lt", f"jz {L_HITR}_c")
p.emit(f"jmp {L_HITR}_s")
p.mark(f"{L_HITR}_c")
p.emit("drop").push(150)
p.mark(f"{L_HITR}_s")
p.load(LS1).emit("storei", "ret")
# P46: QDIV -- DVR over DVD (above zero) -> DVQ, Q16.16 and signed, for
# quotients under four: the machine has no divide, and a slope is one
p.mark(L_QDIV)
p.set(DVI, 0)
p.load(DVR).push(0).emit("lt", f"jz {L_QDIV}_p")
p.set(DVI, 1).push(0).load(DVR).emit("sub").store(DVR)
p.mark(f"{L_QDIV}_p")
p.load(DVD).emit("shl 1").store(DVD).set(DVQ, 0).set(DVN, 18)
p.mark(f"{L_QDIV}_l")
p.load(DVQ).emit("shl 1").store(DVQ)
p.load(DVR).load(DVD).emit("lt", f"jz {L_QDIV}_s", f"jmp {L_QDIV}_n")
p.mark(f"{L_QDIV}_s")
p.load(DVR).load(DVD).emit("sub").store(DVR).addi(DVQ, 1)
p.mark(f"{L_QDIV}_n")
p.load(DVR).emit("shl 1").store(DVR)
p.addi(DVN, -1).load(DVN).emit(f"jz {L_QDIV}_d", f"jmp {L_QDIV}_l")
p.mark(f"{L_QDIV}_d")
p.load(DVI).emit(f"jz {L_QDIV}_r")
p.push(0).load(DVQ).emit("sub").store(DVQ)
p.mark(f"{L_QDIV}_r")
p.emit("ret")
p.mark(f"{L_HITR}_over")

# P18: LINE -- the free shot's demon: the live one nearest the line w_head,
# within GUN_CONE of it and 13 units -> f_aim (its slot + 1, or 0). A shot
# goes exactly where the pad points; this only says whom that line meets.
p.mark(L_LINE)
p.push(GUN_CONE + 1).store(W["dc"]).set(AIM, 0)
p.load(W["head"]).store(W["oy"])
for d in range(0 if PALACE else 3):   # (ASCENSION A4: in the palace the archive's three are gone, st 4, every frame -- the body is nothing)
    nx = p.label("ln_n")
    p.load(dslot(d, "st")).push(3).emit("lt", f"jz {nx}")
    p.load(dslot(d, "x")).load(PX).emit("sub", "dup", "mulq")
    p.load(dslot(d, "z")).load(PZ).emit("sub", "dup", "mulq", "add")
    p.push32(GUN_AIM2).emit("lt", f"jz {nx}")
    p.set(F["brg"], d).emit(f"call {L_BRG}")
    p.load(F["brg"]).load(W["oy"]).emit("sub").push(512).emit("add")
    p.push(1023).emit("and").push(512).emit("sub")
    p.emit("dup").push(0).emit("lt", f"jz {nx}_p")      # |gap|
    p.push(0).emit("swap", "sub")
    p.mark(f"{nx}_p")
    p.emit("dup").load(W["dc"]).emit("lt", f"jz {nx}_f")
    p.store(W["dc"]).set(AIM, d + 1).emit(f"jmp {nx}")
    p.mark(f"{nx}_f")
    p.emit("drop")
    p.mark(nx)
p.emit("ret")

# PLAY: the descriptor at sg_d -- [time cell, table, length, voice inc
# register, page bits]: the table's (inc, vol) for this frame, or silence
pl = p.label("pl")
p.mark(L_PLAY)
def dfield(k):
    p.load(SG["d"])
    if k:
        p.push(k).emit("add")
    p.emit("loadi")
dfield(0); p.emit("loadi").store(SG["t"])
p.load(SG["t"]); dfield(2); p.emit("lt", f"jz {pl}_q")
dfield(1); p.load(SG["t"]).push(2).emit("mul", "add", "dup", "loadi")
dfield(3); p.emit("storei")                                 # inc
p.push(1).emit("add", "loadi"); dfield(4); p.emit("or")
dfield(3); p.push(1).emit("add", "storei")                  # ctrl: page | vol
p.load(SG["t"]).push(1).emit("add"); dfield(0); p.emit("storei")
p.emit("ret")
p.mark(f"{pl}_q")
dfield(4); dfield(3); p.push(1).emit("add", "storei")       # silent
p.emit("ret")

# SINE: ( a -- sin a ), Q16.16, from the quarter wave. sin(a) for a in
# 256..511 is sin(512 - a); the lower half-turn negates the upper.
qs = {k: cart.var("qs_" + k) for k in ("a", "i")}
pos_l = p.label("qpos")
p.mark(L_SINE)
p.push(1023).emit("and", "dup").store(qs["a"])
p.push(255).emit("and").store(qs["i"])
p.load(qs["a"]).push(256).emit("and", f"jz {L_SINE}_q")
p.push(256).load(qs["i"]).emit("sub").store(qs["i"])
p.mark(f"{L_SINE}_q")
p.push(int(QSIN)).load(qs["i"]).emit("add", "loadi")
p.load(qs["a"]).push(512).emit("and", f"jz {pos_l}")
p.push(0).emit("swap", "sub")
p.mark(pos_l)
p.emit("ret")

def rot2(u, v, ang):
    """(u, v) <- rotated by the angle in cell `ang`: the GPU's own _rotv"""
    p.load(ang).emit(f"call {L_SINE}").store(FK["s"])
    p.load(ang).push(256).emit("add", f"call {L_SINE}").store(FK["c"])
    p.load(u).load(FK["c"]).emit("mulq").load(v).load(FK["s"]).emit("mulq", "sub")
    p.load(u).load(FK["s"]).emit("mulq").load(v).load(FK["c"]).emit("mulq", "add")
    p.store(v).store(u)


# ROT: (vx, vy, vz) <- R(ra) v, ra a packed angles word: roll (x,y), then
# pitch (y,z), then yaw (x,z) -- exactly the order the GPU poses a model in
p.mark(L_ROT)
for shift, (u, v) in ((20, ("vx", "vy")), (10, ("vy", "vz")), (0, ("vx", "vz"))):
    p.load(FK["ra"])
    if shift:
        p.emit(f"shr {shift}")
    p.push(1023).emit("and").store(FK["t"])
    rot2(FK[u], FK[v], FK["t"])
p.emit("ret")

# FK: one demon's twelve parts into the object list. Args: fk_x, fk_z,
# fk_yaw (its heading), fk_jt (its build's joint table), fk_cf (this
# frame's row of the clip table). Each part: its origin is its parent's
# plus the parent's rotation of its offset (char-local, kept in dem_pt),
# then the whole demon turns by its heading -- which, yaw being the
# GPU's LAST rotation, is also just an add to every part's yaw.
# TELE: the demon whose slot starts at w_k is swinging (st 1)? Then its
# marker tells it -- fk_aw 3 through the startup, 5 while the fist is live;
# in the recovery, whatever it was. (w_k and w_s: free once he is drawn.)
tl_ = p.label("tele")
p.mark(L_TELE)
# P16: ...and BEFORE it starts. A cross is five frames from its first to
# its fist -- nobody dodges on that. The demon's wait is the tell: its last
# 24 frames squared up and in reach show amber, and then the swing's own
# frames go amber and red as before.
p.push(DREST - 25).load(W["k"]).push(DF["ai"]).emit("add", "loadi", "lt", f"jz {tl_}_w")
p.set(FK["aw"], 3)
p.mark(f"{tl_}_w")
p.load(W["k"]).push(DF["st"]).emit("add", "loadi").push(1).emit("eq", f"jz {tl_}")
p.load(W["k"]).push(DF["mt"]).emit("add", "loadi")
p.load(W["k"]).push(DF["mv"]).emit("add", "loadi").push(NMR).emit("mul", "add").store(W["s"])
p.load(W["k"]).push(DF["mf"]).emit("add", "loadi").store(W["k"])     # its frame
p.load(W["k"]).load(W["s"]).push(MR["endact"]).emit("add", "loadi", "lt", f"jz {tl_}")
p.set(FK["aw"], 5)
p.load(W["k"]).load(W["s"]).push(MR["start"]).emit("add", "loadi", "lt", f"jz {tl_}")
p.set(FK["aw"], 3)
p.mark(tl_)
p.emit("ret")

top = p.label("fk_top")
place = p.label("fk_place")
p.mark(L_FK)
p.set(FK["j"], 0)
p.load(FK["jt"]).store(FK["rp"])
p.push(int(PT)).store(FK["pp"])
p.mark(top)
p.load(FK["cf"]).load(FK["j"]).emit("add", "loadi").store(FK["a"])
for k, c in ((2, "vx"), (3, "vy"), (4, "vz")):
    p.load(FK["rp"]).push(k).emit("add", "loadi").store(FK[c])
p.load(FK["rp"]).emit("loadi").push(0).emit("lt", f"jz {place}_par")
p.emit(f"jmp {place}")                                   # the root: no parent
p.mark(f"{place}_par")
p.load(FK["cf"]).load(FK["rp"]).emit("loadi", "add", "loadi").store(FK["ra"])
p.emit(f"call {L_ROT}")
p.load(FK["rp"]).push(1).emit("add", "loadi").store(FK["q"])
for k, c in enumerate(("vx", "vy", "vz")):
    p.load(FK[c]).load(FK["q"])
    if k:
        p.push(k).emit("add")
    p.emit("loadi", "add").store(FK[c])
p.mark(place)
for k, c in enumerate(("vx", "vy", "vz")):
    p.load(FK[c]).load(FK["pp"])
    if k:
        p.push(k).emit("add")
    p.emit("storei")
rot2(FK["vx"], FK["vz"], FK["yaw"])
p.object(NOBJ, (f"load {int(FK['rp'])}", "push 5", "add", "loadi"),
         (f"load {int(FK['vx'])}", f"load {int(FK['x'])}", "add"),
         (f"load {int(FK['vy'])}", f"load {int(FK['y'])}", "add"),
         (f"load {int(FK['vz'])}", f"load {int(FK['z'])}", "add"),
         (f"load {int(FK['a'])}", "push -1024", "and",
          f"load {int(FK['a'])}", f"load {int(FK['yaw'])}", "add",
          "push 1023", "and", "or"),
         (f"load {int(FK['flags'])}",))
p.addi(FK["rp"], 6)
p.addi(FK["pp"], 3)
p.addi(FK["j"], 1)
p.load(FK["j"]).push(NPART).emit("lt", f"jz {top}_end", f"jmp {top}")
p.mark(f"{top}_end")
p.load(FK["aw"]).emit(f"jz {top}_na")                 # the aware marker
p.object(NOBJ, AWARE_M, (f"load {int(FK['x'])}",),
         (f"load {int(FK['y'])}", f"push {AWARE_LIFT}", "add"),
         (f"load {int(FK['z'])}",), 0, spec.OBJ_CULL)     # (the lock's: tinted below)
p.load(FK["aw"]).push(1).emit("eq", f"jz {top}_tn", f"jmp {top}_na")   # 1: gold, as cast
p.mark(f"{top}_tn")
p.push32(FLASH)                                            # the lock, or DANGER: red
p.load(FK["aw"]).push(3).emit("eq", f"jz {top}_ts")
p.emit("drop").push32(AMBER)                               # the windup: amber
p.mark(f"{top}_ts")
p.load(int(NOBJ)).push(1).emit("sub").push(spec.OL_STRIDE).emit("mul")
p.push(OL_AT + 1 + 5).emit("add", "storei")
p.mark(f"{top}_na")
p.emit("ret")


# ---- P8's images, now that everything is placed ------------------------------
# (ISA generation 2, experiments/isa/: the lab and the reactor are built for
# the second instruction set -- their idioms its instructions. TND_ISA=1
# builds them for the first; every other layer is the first set's, as it was.)
ISA = int(os.environ.get("TND_ISA", "2" if LAB else "1"))


def _imem(g, lens=None):
    import tempfile
    from zeta import asm
    from zeta.forge import isa2
    head = [f".const PAGE_{k} {v}" for k, v in (lens or {}).items()]
    body = isa2(g.lines()) if ISA >= 2 else g.lines()
    # (P92: a label marked twice is taken without a word, and a jump to it goes to one of them: mine did, into the
    # middle of another block with nothing on the stack. Never again, in any program of any layer.)
    _seen, _twice = set(), set()
    for ln_ in body:
        if ln_.endswith(":"):
            (_twice if ln_ in _seen else _seen).add(ln_)
    assert not _twice, f"labels marked twice: {sorted(_twice)[:6]}"
    if YARD and g is p_main:                     # P77: the yard does not carry what it cannot reach
        from zeta.forge import reach
        body = reach(body)
        # what the cuts above rest on: the hall, walls and all, is off the city's map; and nothing left stores SPN
        for u_ in (() if PALACE else np.arange(-34.0, 34.01, 0.5)):
            for v_ in np.arange(-18.0, 18.01, 0.5):
                x_, z_ = lab_xz(u_, v_)
                a_, b_ = int((z_ + OXA + HT) * ONE), int((OYA + HT - x_) * ONE)
                assert not (0 <= a_ < int(CS * TILE * ONE) and 0 <= b_ < int((CS + XR) * TILE * ONE)), (u_, v_)
        assert f"store {int(SPN)}" not in body and f"store {int(CT['n1'])}" in body
    if PALACE and g is pz and os.environ.get("TND_KEEPDEAD") != "1":
        # L1: the pause's page, cut to what is reached too -- it carried the archive's three demons' draw and their
        # skeleton behind the same "gone?" test A4 made a jump of in the palace
        from zeta.forge import reach
        body = reach(body)
    with tempfile.NamedTemporaryFile("w", suffix=".zol", delete=False) as f:
        f.write("\n".join(head + body) + "\n")
    words = asm.assemble(f.name)["imem"]
    os.unlink(f.name)
    g._paged_body = body                         # (ASCENSION A3: what the page holds, for the boot to be the same)
    assert len(words) <= PAGE, f"a program of {len(words)} words"
    return words


_lens = {"MAIN": PAGE, "INTRO": PAGE, "PAUSE": PAGE} if LAB else None
_main_w, _intro_w, _pause_w = _imem(p_main, _lens), _imem(q, _lens), _imem(pz, _lens)
if PALACE and os.environ.get("TND_KEEPDEAD") != "1":
    # L1: no program of the palace names the word the dead names share (so none of them is read or written)
    import re as _re0
    _nothing = int(PALACE_NOTHING[0])
    for _g0 in (p_main, pz):                 # (not the intro's: the palace has no flight -- P101 -- and each of these
        _sw0 = [_g0._paged_body[_i0 - 1] for _i0, _ln0 in enumerate(_g0._paged_body)   # pages in only the other)
                if _ln0 == f"store {spec.OVL_SRC}"]
        assert _sw0 == [f"push {int(MAIN_PROG if _g0 is pz else PAUSE_PROG)}"], _sw0
        for _i0, _ln0 in enumerate(_g0._paged_body):
            assert _nothing not in map(int, _re0.findall(r"\d+", _ln0.split(";")[0])), \
                f"palace_nothing is named: {_g0._paged_body[max(0, _i0 - 12):_i0 + 6]}"
    assert PALACE_DEAD - set(PALACE_GONE) <= {"music_notes"}, sorted(PALACE_DEAD - set(PALACE_GONE))   # (the record's build has no notes)
    print(f"L1: {len(PALACE_GONE)} names the palace cannot read, {sum(PALACE_GONE.values())} words, not placed")
_lens = {"MAIN": len(_main_w), "INTRO": len(_intro_w), "PAUSE": len(_pause_w)}
_again = _imem(p_main, _lens), _imem(q, _lens), _imem(pz, _lens)
assert [len(w) for w in _again] == [len(_main_w), len(_intro_w), len(_pause_w)]
_main_w, _intro_w, _pause_w = _again
if os.environ.get("TND_LIST"):          # (a debugging aid: each program's ZOL)
    for nm, g in (("main", p_main), ("intro", q), ("pause", pz)):
        (OUT.parent / f"tnd-{nm}.lst").write_text("\n".join(g.lines()) + "\n")
cart_tables = {**({} if NO_INTRO else {int(INTRO_PROG): _intro_w}), int(MAIN_PROG): _main_w, int(PAUSE_PROG): _pause_w,
               int(END_MAIN): cart.borrowed("end")[1],
               int(FRONT_MAIN): cart.borrowed("front")[1]}
for sym, res in cart._cram:
    if int(sym) in cart_tables:
        w = cart_tables[int(sym)]
        assert len(w) <= len(res._w), f"{sym.name}: {len(w)} words in an image of {len(res._w)}"
        res._w[:len(w)] = [spec.s32(int(v)) & spec.WORD_MASK for v in w]
for k, v in (("INTRO_PROG", INTRO_PROG), ("MAIN_PROG", MAIN_PROG), ("INTRO_LEN", INTRO_LEN),
             ("PAUSE_PROG", PAUSE_PROG), *((("P_CUR", P_CUR),) if PALACE else ()),
             ("BORROW_FRONT", FRONT_LO), ("BORROW_FRONT_N", B_FRONT),
             ("BORROW_END", END_LO), ("BORROW_END_N", B_END),
             ("POSE_WALK", base["walk"]), ("POSE_LAND", base["land"]),
             ("DREST", DREST), ("PK_TOP", PK_TOP), ("CAM_TURN", CAM_TURN),
             ("PAGE", PAGE), ("DL_LEASE", DL_LEASE), ("CITY_OXA", OXA), ("CITY_OYA", OYA), ("AR_W", AR_W),
             ("CITY_TILE", int(TILE))):
    cart.const(k, int(v))                       # (for the gates: games/tnd/tests/test_tnd.py)
for k, v in (_lens or {}).items():               # (P57: the lab's page swaps, by length)
    cart.const(f"PAGE_{k}", int(v))
if FILM:
    # P113: THE TWO IMAGES of [FILM_LO, the mirror): this build's boot (the title's clock at nothing, so the press
    # that ended the stretch is the title's), and his stretch's state -- every symbol of his build's laid over it by
    # name, as much of it as this build's has room for
    _img = [0] * FILM_N
    _mine = {}
    for sym_, res_ in cart._data:
        a_ = int(sym_)
        if FILM_LO <= a_ < FILM_HI:
            w_ = res_.words()
            _img[a_ - FILM_LO:a_ - FILM_LO + len(w_)] = w_
            _mine.setdefault(sym_.name, (a_, len(w_)))
    _boot = list(_img)
    _boot[int(TT) - FILM_LO] = 0
    _off, _val, _bt = _film["offsets"], _film["values"], _film["boot"]
    for i_, n_ in enumerate(_film["names"]):                          # (only what play changed: a word at its boot
        if str(n_) in _mine:                                           #  value may be an address in HIS build's layout)
            a_, ln_ = _mine[str(n_)]
            for j_ in range(min(ln_, int(_off[i_ + 1] - _off[i_]))):
                if _val[_off[i_] + j_] != _bt[_off[i_] + j_]:
                    _img[a_ - FILM_LO + j_] = int(_val[_off[i_] + j_])
    _FILM_T._w, _BOOT_T._w = _img[:FILM_N], _boot[:FILM_N]
# ASCENSION A3: THE BOOT IS THE PAGE. The cart's own program -- what runs from power-on until the first page swap,
# which in the palace is most of a session (the pause is the only swap) -- was the main program's RAW text,
# neither fused (isa2) nor cut to what is reached (reach): 31,535 words against the page's 27,599, and it was the
# raw one that IMEM's 32,768 bounded ("cart is 32,769 words"). The page is the same program by construction --
# every session that pauses already runs it after the first pause -- so the cart boots it. (games/tnd/docs/TND-ASCENSION.md
# 2.1: "replace the unpruned main executable as the initial boot image".)
p_main._out = list(p_main._paged_body)
out = cart.write(OUT)
print(cart.report())
print(f"programs: the game {len(_main_w)} words, the intro {len(_intro_w)}, "
      f"the pause {len(_pause_w)}")
print(f"city: {CS}x{CS}, {len(KINDS)} pieces, {CITY_FACES} faces, "
      f"{len(PIECE_M)} meshes")
print(f"poses: {len(bank) // SPAN} x {SPAN} words = {len(bank)} words "
      f"of CRAM; bases {base}")
