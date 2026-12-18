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


ROOM2 = PALACE and os.environ.get("TND_ROOM2") == "1"
# STICKTURN (the player, 2026-12-14, docked: "the tank and eunning turning speed is to fast for analogue stick play";
# asked, "Proportional"): build 123 puts the stick's sideways depth in the pad word's top bits -- bit 15 while the stick
# holds left or right, 14:12 how far out (0..7). The run's turn and the tank's are then as far as it is pushed: the
# step times ((depth + 1) / 8) squared -- under half a push, gentle; a full push, as ever. The d-pad's: as ever (bit
# 15 clear). TND_STICKTURN=1.
STICKTURN = PALACE and os.environ.get("TND_STICKTURN") == "1"


def stick_scale(g_):
    """( step -- step' ): the turn's step as deep as the stick is pushed (STICKTURN; the d-pad's untouched)"""
    if not STICKTURN:
        return
    t_ = g_.label("stickturn")
    g_.emit("load 1").push(0x8000).emit("and", f"jz {t_}")
    g_.emit("load 1", "shr 12").push(7).emit("and").push(1).emit("add", "dup", "mul", "mul", "shr 6")
    g_.mark(t_)
_PT = {}
def park_turn(also_head, _pt_body=False):
    """P69 (the player: "make the running left right thurning while running smoother, use the laser in the gun for
    reference"): the park's run turned a notch (the runturn knob: 13, 4.6 degrees) on every frame the pad was held,
    all at once -- and SLOWED, on every third frame only, where the fight's time runs: his heading, the laser on it
    and the lens after it went round in 4.6-degree steps twenty times a second. Its turn is a RATE now, in 256ths of
    a notch: it comes to the knob's by half of what is left a frame and goes by three quarters when the pad is let
    go; and it is paid EVERY frame -- slowed, the slow knob's share of it, the fraction carried."""
    if ROOM2 and not _pt_body:
        # ROOM2 (polish, 2026-12-09): THE TURN IS ONE ROUTINE. It was written out at each of its five places, the same
        # but for the body brought to the heading before and after; now each place calls it. Same stores, same order.
        if also_head:
            p.load(YAW).store(HEAD)
        if "L" not in _PT:
            _PT["L"] = p.label("pkturnsub")
            p.emit(f"jmp {_PT['L']}_over")
            p.mark(_PT["L"])
            park_turn(False, _pt_body=True)
            p.emit("ret")
            p.mark(f"{_PT['L']}_over")
        p.emit(f"call {_PT['L']}")
        if also_head:
            p.load(YAW).store(F["cgr"])
        return
    tl = p.label("pkturn")
    if also_head:                              # (a held frame: his body comes to his heading a frame behind it, as
        p.load(YAW).store(HEAD)                # the fight's own frames have it)
    p.set(W["dg"], 0)
    held(spec.PAD_LEFT)
    p.emit(f"jz {tl}_r")
    knob(p, "runturn").emit("shl 8")
    stick_scale(p)
    p.store(W["dg"]).emit(f"jmp {tl}_t")
    p.mark(f"{tl}_r")
    held(spec.PAD_RIGHT)
    p.emit(f"jz {tl}_t")
    knob(p, "runturn").emit("shl 8")
    stick_scale(p)
    p.emit("neg").store(W["dg"])
    p.mark(f"{tl}_t")
    if WALLJ:                                  # (K19: in the run's air, a flip or a wall jump's throw turns sharper)
        if FILM:
            p.load(OLDF).emit(f"jz {tl}_sf", f"jmp {tl}_sx")
            p.mark(f"{tl}_sf")
        p.load(F["py"]).emit(f"jz {tl}_sx")
        p.load(F["flipu"]).emit(f"jz {tl}_sx")
        p.load(F["sty"]).push(1).emit("eq", f"jz {tl}_sx")
        p.load(W["dg"]).push(FLIP_TURN_K).emit("mulq").store(W["dg"])
        p.mark(f"{tl}_sx")
    if ROLLFLOW:                               # (K26: in the run's landing roll, ROLL_TURN_K of the rate -- its
        p.set(RF_IN, 0)                        # tick's own turn (RF_ON), or a held frame of it)
        p.load(RF_ON).emit(f"jz {tl}_rh", f"jmp {tl}_rk")
        p.mark(f"{tl}_rh")
        if FILM:
            p.load(OLDF).emit(f"jz {tl}_rf", f"jmp {tl}_rx")
            p.mark(f"{tl}_rf")
        p.load(F["py"]).emit(f"jz {tl}_rg", f"jmp {tl}_rx")
        p.mark(f"{tl}_rg")
        p.load(F["evf"]).emit(f"jz {tl}_rx")
        p.load(F["evk"]).push(ROLL_K).emit("eq", f"jz {tl}_rx")
        p.load(F["sty"]).push(1).emit("eq", f"jz {tl}_rx")
        p.mark(f"{tl}_rk")
        p.set(RF_IN, 1)
        p.load(W["dg"]).push(ROLL_TURN_K).emit("mulq").store(W["dg"])
        p.mark(f"{tl}_rx")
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
    if HISTURN:                                # (K11: in the run, slowed, his turn is at his pace)
        if ROLLFLOW:                           # (K26: ...but the roll goes in the world's time: so does its turn)
            p.load(RF_IN).emit(f"jz {tl}_ri", f"jmp {tl}_world")
            p.mark(f"{tl}_ri")
        if FILM:
            p.load(OLDF).emit(f"jz {tl}_nf", f"jmp {tl}_world")
            p.mark(f"{tl}_nf")
        p.load(F["sty"]).push(1).emit("eq", f"jz {tl}_world")
        if TURNPACE:                           # (K16: the world's share standing, his pace's at his top)
            knob(p, "slow").emit("mini 7").push(int(PARK_RCP)).emit("add", "loadi").store(TP_S)
            p.load(F["spd"]).emit("abs").push(PARK_INVTOP).emit("mulq", "shr 4", "maxi 0", "mini 4096", "shl 4").store(TP_F)
            p.push(HIS_PACE).load(TP_S).emit("sub").load(TP_F).emit("mulq").load(TP_S).emit("add")
            p.emit("mulq", f"jmp {tl}_full")
        else:
            p.push(HIS_PACE).emit("mulq", f"jmp {tl}_full")
        p.mark(f"{tl}_world")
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
BEATSTEP_GROUND = BEAT_ON and os.environ.get("TND_BEATSTEP") == "0"     # (the boxer's steps off the beat, on the ground; default: on the beat)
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
# TUNEPAUSE (the player, of moving the SELECT tuner out of the fight's page: "that's ok, a dev option to enable the the
# tuning menu ingame through the pause menu? that way we can actually label the knobs so we know whats being tuned"):
# THE KNOBS TUNED BY NAME, FROM THE PAUSE. The palace reads its knobs' cells (BASE holds there -- an earlier note of mine
# said it did not and that the SELECT tuner turned nothing: WRONG, measured since: 40 reads of the knobs in the fight's
# page). Under this the SELECT tuner and its readout are not in the fight's page, and the pause page tunes the knobs by
# name (SETTINGS' dev option TUNER). TND_KEEPSELECT=1 keeps the SELECT tuner too (a proof's twin). TND_TUNEPAUSE=1.
TUNEPAUSE = PALACE and os.environ.get("TND_TUNEPAUSE") == "1"
KNOB_READ = set()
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
# ARCSPREAD (the inspection, 2026-12-16, docs/research/ZETA-N-INSPECTION.md: his worst Forge frames, 63,733 of 65,536
# instructions, walked the landing arc 120 steps a frame, an obstacle test of eight slots twice a step -- ~7,900
# instructions; the player: "start those now"): the arc's walk at most ARC_STEPS a frame; one not done goes on the next
# frame from where it stopped, and the mark is laid when it is done. An arc that lands inside ARC_STEPS is as it was.
ARCSPREAD = os.environ.get("TND_ARCSPREAD") == "1"
ARC_STEPS = 32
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
    if FLIPCTL:                                            # (K18: the sides turn him, below; they do not nudge --
        if not FILM:                                       #  but under his title film, as it was)
            return
        g_.load(OLDF).emit(f"jz {tag_}_kn")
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
    if FLIPCTL and FILM:
        g_.mark(f"{tag_}_kn")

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
