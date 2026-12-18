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
# HARDER (the player, 2026-12-12: "we can make the game harder, in think its just making scaling with the ranking system
# so we dont reach SSS as quicky, and the movement of enemies to be a a bit more diverse"). THREE THINGS, MINE, for his
# judgement -- his words can be read as the meter's scale or as the fight scaling with the rank, so both:
#   THE TOP IS DEARER    D, C, B where they were; A at 200, S at 390, SS at 640, SSS at 1,000 (it was 720)
#   THEY ANSWER HIS RANK a body's tell and its wait between strings are a sixteenth shorter for each rank he holds
#                        (at SSS five eighths of what they are at D)
#   EACH KIND WAITS ITS OWN WAY   (below, "HARDER: THE WAYS THEY WAIT")
# Not under his title film. TND_HARDER=1.
HARDER = os.environ.get("TND_HARDER") in ("1", "2") and os.environ.get("TND_LAYER") == "15"
# HARDER 2 -- A BLOW TAKEN COSTS MORE THE HIGHER HE STANDS. Observed (swarm/bodies/sss.py, meter_open.npz: his 17.5
# minutes of play on flip7): he earns some 900 to 1,300 points a minute in a stance against 450 of cooling, so the
# thresholds alone only moved SSS from 0.8 minutes to 1.3 and he held it 63% of the play. A stance struck kept 70% of
# its meter at any rank; now 70% to A, 65% at S, 60% at SS, 55% at SSS (the same play, modelled: SSS first at 2.4
# minutes, held a tenth of it, SS seven tenths). Mine, for his judgement. TND_HARDER=2.
HARDER_KEEP = os.environ.get("TND_HARDER") == "2" and HARDER
if HARDER:
    RANK_AT = (0, 36, 90, 200, 390, 640, 1000)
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
FARSTATE = False                     # (TND_FARSTATE: set below, with the title film)
FLD_N = None
TITLEBLANK = False
TITLEMOVE = False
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
RUNCARRY = PALACE and os.environ.get("TND_RUNCARRY") == "1"     # (K1b: the walk carried into the run; default off)
RUNCARRY_K = int(ONE / 1.24)
WALKBLOW = PALACE and os.environ.get("TND_WALKBLOW") == "1"     # (K1: the walk carried into a tank blow; default off)
WALKBLOW_K = int(float(os.environ.get("TND_WALKBLOW_K", "1.0")) * ONE)
SEAM_IN = PALACE and os.environ.get("TND_SEAM_IN") == "1"        # (LENS: drawn in, only along its line unless a structure drew it; default off)
STEPRATE = float(os.environ.get("TND_STEPRATE", "0")) if PALACE else 0     # (the boxer's step: poses a unit of ground; unset, 7.5 on |vx|+|vz|)
if STEPRATE:
    STEP_A, STEP_B, STEP_M = cart.var("step_a"), cart.var("step_b"), cart.var("step_m")
RECOVER = PALACE and os.environ.get("TND_RECOVER") == "1"       # (K2: a fist's recovery is the pad's to choose; default off)
RECOVER_FT = int(float(os.environ.get("TND_RECOVER_FT", "0.97")) * ONE)   # (the pad kept the blow's way: his friction, a frame)
RECOVER_PL = int(float(os.environ.get("TND_RECOVER_PL", "0.55")) * ONE)   # (the pad against it)
RECOVER_ARC = 144                                              # (how near the blow's way, or its opposite: 50 degrees either side)
KIN_DRIVE = PALACE and os.environ.get("TND_DRIVE") == "1"        # (K3: his approach in the body's send; default off)
KIN_DRIVE_K = int(float(os.environ.get("TND_DRIVE_K", "1.0")) * ONE)
KIN_DRIVE_CAP = int(float(os.environ.get("TND_DRIVE_CAP", "0.5")) * ONE)   # (the most it adds: this share of the blow's own send)
KICKSEND = PALACE and os.environ.get("TND_KICKSEND") == "1"      # (K3: the flip's kick sends the way the flip goes; default off)
KICKSEND_LIFT = int(0.02 * ONE)                                # (the back flip's kick: this much more lift, over the body's weight; 0.12 threw them 2.3 units up)
PUSHIN = PALACE and os.environ.get("TND_PUSHIN") == "1"          # (LENS L4: a contact pushes the lens in, not sideways; default off)
PUSHIN_A, PUSHIN_N = int(0.10 * ONE), 8                        # (the most it is pushed; the frames it is let go over)
if PUSHIN:
    PI_D = [cart.var("pushin_x"), cart.var("pushin_z")]
SHOVEWALL = PALACE and os.environ.get("TND_SHOVEWALL") == "1"    # (the shove keeps the body it moves inside the walls; default off)
REDSTAY = PALACE and os.environ.get("TND_REDSTAY") == "1"        # (the chosen body red while he holds it, one colour a frame; default off)
DRAGGONE = PALACE and os.environ.get("TND_DRAGGONE") == "1"      # (the slide lets go of a body that is gone; default off)
TGTLAND = PALACE and os.environ.get("TND_TGTLAND") == "1"        # (a targeted blow lands on its target within reach; default off)
TGT_REACH2, TGT_NEAR = int(2.0 ** 2 * ONE), int(2.5 * ONE)     # (centre to centre, his to the target's; how near a body undrawn is his to take)
SPOTGUN = PALACE and os.environ.get("TND_SPOTGUN") == "1"        # (targeting's Up/Down steps the spot only with the gun held; default off)
# THE RUN'S AIR (games/tnd/experiments/run-air-20261208.md; the player, of its four proposals: "i like them all what
# about the camera? most air play does happen with slow mo since its too fast when not"). Five switches, default off,
# none of them under his title film (OLDF):
#   LANCESTAKE: the lance strikes what is under him as it lands -- a burst round him like the handspring's, +-1.0, its
#     BURST_N frames -- then slides as it did (6 of 20 lances landed on his tapes; over a body Y struck 0 of 5, X 5 of 5;
#     P84: "jump and hit some one from above")
#   AIRSIDE: in the run's air Left or Right alone keeps his pace; only no pad, or Down, brakes (P59's "let go") -- a side
#     alone fell into the brake: 0.62 aside where Up+side went 1.80, and 15-16% of his flight frames were side alone
#   AIRSHOT: a round from the run's air meets the nearest STANDING body within AIRSHOT_R of the yellow mark when none is
#     on the mark itself, and one tapped late in the flight still goes down to the mark (0 of 9 rounds from the air
#     landed; his marks lay 0.74-4.38 from a body). An aim assist: he approved it as one (2026-12-08, above)
#   MARKTRUE: the mark's walked arc brakes as he will (the pad not driving) and rises under A let go's pull, so it is
#     where he lands with his thumbs as they are (it was 2.4 off with the pad let go, 1.2 with A tapped)
#   AIRCAM: slowed, in the run's air, the focus lens (P31: in close, over his shoulder) looks at the mark -- or between
#     the mark and a body standing within AIRCAM_R of it -- not at a blow's reach ahead; the springs it has ease it
#   AIRHANG (offered: "hang time at the top of a jump, a softer arc near the peak, so the air is playable in normal time
#     too"; the player: "hang time too"): near the top of the run's jump (|vy| under HANG_V) the pull is HANG_K of
#     itself, so he hangs there; rising and falling elsewhere as they were. The walked arc (the mark) hangs with him.
LANCESTAKE = PALACE and os.environ.get("TND_LANCESTAKE") == "1"
AIRSIDE = PALACE and os.environ.get("TND_AIRSIDE") == "1"
AIRSHOT = PALACE and os.environ.get("TND_AIRSHOT") == "1"
MARKTRUE = PALACE and os.environ.get("TND_MARKTRUE") == "1"
AIRCAM = PALACE and os.environ.get("TND_AIRCAM") == "1"
AIRHANG = PALACE and os.environ.get("TND_AIRHANG") == "1"
HANG_V, HANG_K = int(0.06 * ONE), int(0.35 * ONE)              # (AIRHANG: the band round the top; the pull's share in it)
LANCE_BURST = int((1.0 - 0.75) * ONE)                           # (the burst's box: a body's 0.75 + this, each way)
AIRSHOT_R2, AIRCAM_R2 = int(1.25 ** 2 * ONE), int(1.5 ** 2 * ONE)
AIRSHOT_LATCH = 6                                              # (frames of glass after he lands, B still held, it stays down)
MARK_BRAKE = int(0.908 * ONE)                                  # (his pace a frame with the air brake on, measured: 0.88 is the steer's)
if LANCESTAKE:
    AX_LSK = cart.var("air_lance_stake")
if MARKTRUE:
    AX_MKB, AX_MKS = cart.var("air_mark_brake"), cart.var("air_mark_brake_walk")
    AX_HPC = cart.var("air_mark_his_pace")
if AIRSHOT or AIRCAM:
    AX_NK, AX_NR, AX_ND, AX_NT, AX_NX, AX_NZ, AX_NQ = (cart.var("air_near_" + k_) for k_ in ("k", "rec", "d2", "who", "x", "z", "q"))
    L_NEARMARK = p.label("nearmark")
if AIRSHOT:
    AX_ST, AX_MX, AX_MZ, AX_AL = (cart.var("air_shot_" + k_) for k_ in ("who", "x", "z", "latch"))
if AIRCAM:
    AX_CX, AX_CZ, AX_CON = (cart.var("air_cam_" + k_) for k_ in ("x", "z", "on"))
if AIRHANG:
    AX_HG, AX_HP = cart.var("air_hang_on"), cart.var("air_hang_pull")


def flip_firm(g_, cell_):
    """K18: ( -- ) the pull in cell_ is FLIP_PULL_K of itself in a run's flip (not under his title film)"""
    ff_ = g_.label("flipfirm")
    if FILM:
        g_.load(OLDF).emit(f"jz {ff_}_nf", f"jmp {ff_}")
        g_.mark(f"{ff_}_nf")
    g_.load(F["flipu"]).emit(f"jz {ff_}")
    g_.load(F["sty"]).push(1).emit("eq", f"jz {ff_}")
    g_.load(cell_).push(FLIP_PULL_K).emit("mulq").store(cell_)
    g_.mark(ff_)


def hang_pull(g_, vy_, cell_):
    """AIRHANG: ( -- ) the pull in cell_ is HANG_K of itself while AX_HG and |vy_| < HANG_V"""
    hz_ = g_.label("hang")
    g_.load(AX_HG).emit(f"jz {hz_}")
    if FLIPCTL:                                            # (K18: a run's flip does not hang)
        if FILM:
            g_.load(OLDF).emit(f"jz {hz_}_of", f"jmp {hz_}_nf")
            g_.mark(f"{hz_}_of")
        g_.load(F["flipu"]).emit(f"jz {hz_}_nf")
        g_.load(F["sty"]).push(1).emit("eq", f"jz {hz_}_nf", f"jmp {hz_}")
        g_.mark(f"{hz_}_nf")
    g_.load(vy_).emit("abs").push(HANG_V).emit("lt", f"jz {hz_}")
    g_.load(cell_).push(HANG_K).emit("mulq").store(cell_)
    g_.mark(hz_)
RUNBOX = PALACE and os.environ.get("TND_RUNBOX") == "1"          # (K1: the run's own pace carried into the boxer; default off)
RUNBOX_N = 12                                                  # (the frames after the run it still counts, fading)
RUNFRESH = RUNCARRY and os.environ.get("TND_RUNFRESH") == "1"  # (K1: the run's entry sets its pace, lower too; default off)
if RUNBOX:
    RB_X, RB_Z, RB_T = cart.var("runbox_x"), cart.var("runbox_z"), cart.var("runbox_t")
# K7 (his tape of 2026-12-08, 20261208-233628, build 114: leaving the run his ground fell from ~9.6 units a second to
# under 1 within five frames, nearly every time, and 13 of 32 exits went straight into a swing -- he leaves the run to
# strike, and the strike begins from nothing; asked, "ok"). THE RUN CARRIED OUT INTO A FIST: within RUNBOX_N frames of
# the run, the first fist swing begun in the tank takes the run's last ground (RB_X/RB_Z), fading as the frames go by,
# once, into his velocity; the tank's friction spends it. A frame in the air or an evade clears it (as RUNBOX's).
# Needs TND_RUNBOX=1 (the run's last ground). TND_RUNOUT=1; unset, as it was.
RUNOUT = RUNBOX and os.environ.get("TND_RUNOUT") == "1"
if RUNOUT:
    RO_T = cart.var("runout_t")
# K8 (the player, 2026-12-09, after Metroid: Other M for the run: "try making the running slowmo button also do a
# targeting but just the camera"): THE RUN'S EYE. R held in the run (its slowed time) chooses a body as R alone does
# out of it -- the nearest standing one the frame drew, within RUNEYE_R of him -- and keeps it till it is out or R is
# let go; the slowed lens (P31, over his shoulder) LOOKS AT IT, through its own springs (the point eased a quarter a
# fight frame, P64's turn cap). The lens only: his heading, his steering, his shots, the run are as they were (no aim
# assist). It wins over AIRCAM's mark while it has a body. Not locked, not under his title film. TND_RUNEYE=1.
RUNEYE = PALACE and os.environ.get("TND_RUNEYE") == "1"
RUNEYE_R2 = int(12.0 ** 2 * ONE)
# K9 (the player, 2026-12-09, of K8: "think we are on the right track. try to make it so a single right target shoulder
# press picks the target and works like the regular targetting with highlights. on double click of right shoulder
# during running its a no target slow mo"; asked, the d-pad "Steer; R picks nearest", and the run's shots "Yes, shots go
# to the target"). THE RUN'S TARGETING. In the run R pressed once and held is the targeting as R alone is out of it --
# the nearest body taken as R goes down (TSEL), its highlight, the lock (LOCK: the gun's line to it) -- and still the
# run's slowed time; the slowed lens looks at it (K8's eye, on the lock's body). R going down again within the dclick
# knob's frames of its last going down (the run's own double click, L's) is the slowed time alone, no target. HIS
# STEERING IS HIS: the locked run's circle (P36: the pad round the target; P44: B held runs at it) is not taken up --
# the free run's steering, as it is. Not under his title film. TND_RUNTGT=1 (supersedes TND_RUNEYE's own choosing).
RUNTGT = PALACE and os.environ.get("TND_RUNTGT") == "1"
RUNEYES = RUNEYE or RUNTGT
if RUNEYES:
    RE_T, RE_K, RE_R, RE_D, RE_X, RE_Z, RE_ON = (cart.var("runeye_" + k_) for k_ in ("who", "k", "rec", "d2", "x", "z", "on"))
    RE_HX, RE_HZ, RE_AX, RE_AZ, RE_N, RE_PR = (cart.var("runeye_" + k_) for k_ in ("hx", "hz", "ax", "az", "n", "prowl"))
# K10 (the player, of K9: "the targeted slow mo may need a further out cinematic camera for this"): THE PROWLER'S LENS.
# Locked in the run's slowed time, the slowed lens stands PROWL_D back and PROWL_SH to his right (P31's is the fcam
# knob's 1.3, in close), at his height (not dropped to the fist's), and looks at the middle of him and the body: the
# hunter and the hunted in one frame. Eased in and out by the lens's own springs. Needs TND_RUNTGT=1. TND_PROWLCAM=1.
PROWLCAM = RUNTGT and os.environ.get("TND_PROWLCAM") == "1"
PROWL_D, PROWL_SH = 5.0, -1.0
# K14 (the player, of K10-K13: "the camera is a bit to snappy needs to be smooth or dampened. also when the player is very
# far from the enemy the player is occluded"): the prowler's lens looks at the middle of him and the body only while
# that is within PROWL_REACH of him; further, at the point PROWL_REACH toward it (so he stays in the glass and the body
# lies along the same line). And K12's lead and stand-back follow his turn DAMPED: the lead itself eases a
# 1/RUNLEAD_EASE of the way a frame (it was his turn's rate, eased a quarter). With TND_PROWLCAM / TND_RUNLEAD.
PROWL_REACH, RUNLEAD_EASE = 1.5, 64
RUNLEAD_JUMP = 48                                  # (K19: his yaw a frame past this is a mirror, not a turn)
# K15 (K14 measured in the lab: locked on a body 16 off to his side, the lens behind his heading held him 18 degrees off
# its line and the body 77 -- out of the glass; the edge is 32): THE LOCK-ON LENS. Locked in the run's slowed time the
# lens's line is the bearing from him to the body (LBRG) -- it stands behind him on the line through him to it, he in
# front, it beyond -- coming round at most PROWL_TURN of the turn's 1,024 a frame (P64's 24 elsewhere). His steering is
# his own, as it was (the pad is not the lens's). With TND_PROWLCAM.
PROWL_TURN = 10
# K12, K13 (the player, 2026-12-09, of K11: "this is the right direction, lets improve this figure 8 thing in all modes
# it the controls and camera needs to be improved to help with is. improving visibility of the player, target, and
# trajectory"; the lens shows 32 degrees either side of its line, and a body circled 2.5 off his side from the run's
# lens 3.4 behind him stands 36 degrees off it -- just out of the glass).
# K12 THE LENS LEADS INTO THE TURN: in the run its line comes round to his heading AND RUNLEAD_K frames of his turn
# beyond it (his yaw's change a frame, eased a quarter a frame; RUNLEAD_MAX at most) -- and, slowed, the point the close
# lens looks at with it -- and it stands back RUNLEAD_BACK_MAX at most as the turn tightens (not locked: K10's lens is
# out already). He stays in the glass's middle; the inside of the curve, the body he goes round, comes into it. In the
# lab (Up+Left held at pace) the circle's centre stood 73 degrees off the lens's line running and 86 slowed; now 25
# and 34 (the glass's edge is 32). TND_RUNLEAD=1.
# K13 THE WAY HE IS GOING, ON THE FLOOR: in the run, on his feet and moving, the yellow mark (the air's, which it gives
# way to) lies where he will be PATH_T frames on -- his ground a frame and his turn a frame, both eased, walked forward
# in PATH_N steps -- the arc's end, slowed or not. TND_PATHMARK=1.
RUNLEAD = PALACE and os.environ.get("TND_RUNLEAD") == "1"
PATHMARK = PALACE and os.environ.get("TND_PATHMARK") == "1"
RUNLEAD_K, RUNLEAD_MAX, PATH_N, PATH_STEP = 16, 220, 8, 3
RUNLEAD_BACK, RUNLEAD_BACK_MAX = 40, 3.0          # (K12: ONE x this per 256th of a yaw unit a frame; at a full turn ~1.5)
if RUNLEAD or PATHMARK:
    RL_PY, RL_W, RL_PX, RL_PZ, RL_DX, RL_DZ, RL_HD, RL_L = (cart.var("runlead_" + k_) for k_ in ("prev_yaw", "rate", "prev_x", "prev_z", "dx", "dz", "head", "lead"))
if PATHMARK:
    PM_X, PM_Z, PM_Y, PM_ON, PM_A, PM_C, PM_S, PM_I, PM_QX, PM_QZ, PM_T = (cart.var("pathmark_" + k_) for k_ in (
        "x", "z", "y", "on", "ang", "cos", "sin", "i", "qx", "qz", "t"))
if RUNTGT:
    RT_DT, RT_PR, RT_DBL = cart.data(Table([255]), "runtgt_dt"), cart.var("runtgt_prev"), cart.var("runtgt_double")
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
# K26 (the swarm's cameras-2; his tapes 20261209-153238 / -150330: the glass's yaw acceleration is 0.2 deg/f^2 the frame
# before a lock, 2.2-2.3 on the lock's first frame and 1.5-1.7 on its second, and lock edges are 71-77 of the 90-93 jolts
# over 3 deg/f^2): THE LOCK'S SPRING EASES IN. In the run the spring no longer jumps from SEAM_W to SEAM_W_LOCK in one
# frame: its w goes there over LR_IN frames once locked (and back over LR_OUT once not), k = w^2 and c = 2w, so it is
# critically damped on every frame of the way. At either end it is exactly the old spring; the boxer's and the tank's
# locks keep the old switch. TND_LOCKRAMP=1.
LOCKRAMP = SEAM_ON and os.environ.get("TND_LOCKRAMP") == "1"
LR_IN, LR_OUT = 6, 6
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
# TND_HELDPOSE (polish, poses-1; his tape 20261209-153238: of 9,511 slowed ground-stride frames that moved him, the
# pose changed on 31%, held three frames at a time while HIS TIME glides him at 60 Hz -- the legs stepped at 20 Hz):
# HIS STRIDE IN HIS TIME. A held frame that moved him by HIS TIME (his own pace, on his feet, in the stride, no move,
# no landing, no leap) takes the stride's frame from the stride's clock, as a fight frame does (POSE and RPH; the upper
# half is derived from POSE after frozen, as on any frame). Draw only. Not under his title film. TND_HELDPOSE=1.
HELDPOSE = PALACE and os.environ.get("TND_HELDPOSE") == "1"
# K11 (the player, 2026-12-09: "lets say there are two enemies. in running on no slowmo, targeted slowmo and free slowmo,
# I should have a fun an easy time running figure 8s around them and the going for one in specific"; measured in the lab
# on the prowler's cart: Up+Left held at pace circles 2.5 units across in real time and 6.6 in either slowed time -- T3
# gave his pace his own clock (HIS_PACE a held frame) while P69's turn kept the world's, a third a frame). HIS TURN IS
# HIS PACE'S: slowed, in the run, the turn is paid at HIS_PACE of its real-time rate every frame, as his ground is -- the
# same circle slowed as running. Not under his title film. TND_HISTURN=1.
HISTURN = HIS_TIME and os.environ.get("TND_HISTURN") == "1"
# K16 (the player, 2026-12-09, of K11: "since the turning speed was changed its harder to do free slowmo stationary
# shooting"): HIS TURN GOES WITH HIS PACE. Slowed in the run the turn is paid at the world's share (P69) standing, and
# at HIS_PACE (K11) at his top pace -- between, by his pace over his top: the figure 8 at speed, the fine aim standing.
# Needs TND_HISTURN=1. TND_TURNPACE=1.
TURNPACE = HISTURN and os.environ.get("TND_TURNPACE") == "1"
if TURNPACE:
    TP_S, TP_F = cart.var("turnpace_share"), cart.var("turnpace_frac")
# K17 (the player: "the camera on the free slowmo should back up the quicker you run, and return back so you can
# stationary shoot"): slowed in the run, not locked, the close lens (the fcam knob's 1.3) stands back FREECAM_D more at
# his top pace, by his pace over his top -- in close standing, for the stationary shot. Eased by the lens's springs.
# TND_FREECAM=1.
FREECAM = PALACE and PARK and os.environ.get("TND_FREECAM") == "1"
FREECAM_D = 2.5
# K18 (the player: "the flip needs more directional control like the single jump, also maybe a liitle less spacy
# feeling"): IN THE RUN'S FLIP LEFT AND RIGHT TURN HIM, as in the first jump (P69's turn, at its rate) -- where they
# nudged him aside, PARK_NUDGE a frame (P61); Up and Down still say how far it carries (P62). And it is FIRMER: it does
# not hang at its top (AIRHANG), and its pull is FLIP_PULL_K of the jump's, rising and falling; the mark walks the same.
# Measured in the lab (a jump, then a flip): 43 frames in the air -> 31 without the hang (FLIP_PULL_K 1.1: 28; 1.25: 25).
# TND_FLIPCTL=1.
FLIPCTL = PALACE and PARK and os.environ.get("TND_FLIPCTL") == "1"
FLIP_PULL_K = int(1.2 * ONE)              # (K20: 1.2 -- "just a bit less spacy" again; 1.1 measured 28 frames)
# K19 (the player, of K18: "just a bit less spacy and the flip should have sharper turnign than the single jump. on the
# wall jumps both single and flip should do a wall jump, the camera needs to be smoothed with the wall jump ... and the
# wall jump should have the same tiurning as the flip"):
#   - the flip's pull 1.1 (K18 had 1.0: 31 frames in the air; 1.1 measured 28);
#   - IN THE RUN'S AIR, A FLIP OR A WALL JUMP'S THROW (flipu) TURNS FLIP_TURN_K TIMES the first jump's rate (P69's);
#   - A WALL TOUCHED FROM THE FIRST JUMP IS THE WALL JUMP at once (the throw back off it, his heading mirrored, the
#     flip's rise), as from a flip -- P87's straight-up kick first is not taken;
#   - THE LENS THROUGH A WALL JUMP: it held its line in the throw's air (P64) and came round after at P64's 24 a frame
#     -- the heading mirrored, up to half a turn -- in a third of a second; now from the kick till WALLCAM_FOR frames
#     after he lands it comes round at most WALLCAM_TURN a frame, air and all, and K12's lead ignores the mirror.
# TND_WALLJ=1 (with TND_FLIPCTL=1 for the pull and the turn).
WALLJ = FLIPCTL and os.environ.get("TND_WALLJ") == "1"
FLIP_TURN_K, WALLCAM_TURN, WALLCAM_FOR = int(1.6 * ONE), 8, 40
# K21 (the player, 2026-12-09: "the slides seem to bug out and go on even after jumps and wall jumps"): A SLIDE ENDS
# WHEN HE LEAVES THE FLOOR. It ran on in the air (nothing ended it there), and while it carried a body (K5) its clock did
# not run: a jump, a wall kick and the landing after, and it was still a slide. Off the floor, it is over. TND_SLIDEAIR=1.
SLIDEAIR = PALACE and PARK and os.environ.get("TND_SLIDEAIR") == "1"
# K22 (the player: "would be nice if there was a bit of direction orienting when use a y and x actions so the player
# doesnt have to super precise" -- asked for: a turn toward a body, his own assist): IN THE RUN, THE DIVE (X on the
# floor) AND THE SLIDE (Y) GO AT A BODY: as one begins his heading is turned to the body he has locked (if within
# ORIENT_LOCK of his way and ORIENT_R of him) or else to the nearest standing body within ORIENT_R of him and
# ORIENT_CONE of his way -- none, his own way. TND_ORIENT=1.
ORIENT = PALACE and PARK and os.environ.get("TND_ORIENT") == "1"
ORIENT_R, ORIENT_CONE, ORIENT_LOCK = 5.0, 114, 256          # (units; of the turn's 1,024: 40 and 90 degrees)
if ORIENT:
    OR_K, OR_R, OR_D, OR_B, OR_HIT, OR_DX, OR_DZ = (cart.var("orient_" + k_) for k_ in (
        "k", "rec", "d2", "brg", "hit", "dx", "dz"))
    L_ORIENT = p.label("orient")
    OR_KEEP = None                                          # (set where W is known: L_YAW's scratch, kept and given back)
# K23 (the player, 2026-12-09: "now to fix the shooting, the gun and shot dont line up"): K9's locked run sends the round
# AT the body (LBRG) while his body -- and the gun in his hand, and its line -- faced his own way: a body off to his
# side took the round from a gun pointing ahead. NOW, IN THE RUN, LOCKED, FROM A SHOT FOR ITS ARM'S FRAMES (RSHOT), HIS
# BODY FACES THE BODY (HEAD = LBRG): gun, line and round one way; his feet and his way are his own. TND_GUNFACE=1.
GUNFACE = RUNTGT and os.environ.get("TND_GUNFACE") == "1"
# K24 (the player, of K23: "i think the shooting should have a new pose where the player has an arm that shoots at the
# direction of the target"): THE ONE-HAND RUN GUN (P36's own clips, baked on his body -- run_gun_r, run_gun_l,
# run_gun_f: the gun arm out to his right, to his left, ahead). In the run, locked, for a shot's arm frames: the way
# to the body off his own (LBRG - YAW) picks the arm -- within ARM_FRONT ahead, the front; else its side -- and his
# body turns only what is left, so that ARM points at the body (HEAD = LBRG - the arm's own way); his upper half is that
# clip at his stride's frame over the run's legs (two halves, as every other upper over the stride), and his hand, the
# gun in it, its flash, the line and where the round leaves are that arm's. Supersedes K23's whole-body turn.
# TND_ARMGUN=1 (with TND_RUNTGT=1).
ARMGUN = RUNTGT and ARMGUN_ON
ARM_FRONT = 128                                    # (of the turn's 1,024: 45 degrees either side)
if ARMGUN:
    AG_ON, AG_OFF, AG_S, AG_C, AG_K = (cart.var("armgun_" + k_) for k_ in ("on", "off", "sin", "cos", "frame"))
# K25 (his tape 20261209-153238 and the one before: of 22 A presses in the run's air within 0.6 of the room's wall, 21
# found no wall -- a wall is touched only when it has refused a step he took into it, so A as he came to it was a flip):
# THE WALL WITHIN REACH. In the run's air, nothing touched yet, a step of WALL_REACH the way he is going on an axis that
# the street (or a structure) would refuse is a wall touched -- as if he had run into it: its axis, his way on it, the
# coyote frames. TND_WALLREACH=1.
WALLREACH = PALACE and PARK and os.environ.get("TND_WALLREACH") == "1"
WALL_REACH, WALL_REACH_V = int(0.6 * ONE), int(0.01 * ONE)
if WALLREACH:
    WR_P, WR_O = cart.var("wallreach_p", 2), cart.var("wallreach_o", 2)
# feel-1 (the swarm's audit of his tapes: the floor ends on the Tyrant's going, and a rupture takes him at once -- the
# white light came a median 10 frames after the blow and washed his pieces away; a Tyrant that lies out left him 136-295
# frames in an emptied room): THE LAST BLOW. The Tyrant gone -- in pieces, or OUT where he lies -- the world slows
# (F[slow], the street's last body's own path) and the lens pushes in (F[shake], PUSHIN) for LB_N of the fight's
# frames (45 of the glass at one in three), and then the white light; a Tyrant still lying then is finished by hand
# (st 0, OUT 0, as his count's end does), so the floor stands him again and climbs once. The Crucible's floor ends as
# before (all he chose in pieces or counted out), after the same beat. Never under his title film. TND_LASTBLOW=1.
LASTBLOW = PALACE and os.environ.get("TND_LASTBLOW") == "1"
LB_N = 15                                          # (the fight's frames: 45 of the glass at F[slow]'s one in three)
if LASTBLOW:
    LB_T = cart.var("lastblow_t")                  # (0: no beat; else the fight frames it has left)
# K26 (the swarm's fluidity-3, his tapes t233628 / t150330 / t153238: 125 / 80 / 166 B presses in the run fell into the
# cylinder's 24-frame reload and were thrown away): A SHOT PRESSED INTO THE RELOAD IS KEPT. In the run, a release while
# the gun reloads sets one pending shot; the first fight frame the cylinder is full, still in the run, nothing else
# buffered, it is chosen as if pressed then. A stance change, a death or a terminator's reload forgets it. Not under
# his title film. TND_RELOADBUF=1.
RELOADBUF = PALACE and os.environ.get("TND_RELOADBUF") == "1"
# K26 (the swarm's feel-2: of 27 rank climbs on his t233628, 25 came in its first 5 minutes, and then the stinger and the
# rank's stamp say nothing for the rest of the run; 31% of his kills land within 90 frames of the one before): THE CHAIN
# IS HEARD. A kill -- a body ruptured that was not already OUT, or a body's first frame OUT -- within KC_WIN glass frames
# of the last is the chain's next: from its second, the rank's stinger plays the row min(n-2, 5) (higher each kill) and
# the rank's letter is stamped. A rank climbed on the same frame wins (it is heard after). The stinger's notes are capped
# at a row's 5 (at SSS it read one word past the table). Not under his title film. TND_CHAINSTING=1.
CHAINSTING = PALACE and os.environ.get("TND_CHAINSTING") == "1"
KC_WIN = 90
if CHAINSTING:
    KC_N, KC_AT = (cart.var("chainsting_" + k_) for k_ in ("n", "at"))
    KC_SGR = cart.var("sg_gr")                     # (the stinger's row, declared here so the fight can name it)
    L_KC = p.label("chainsting")
# K26 (the swarm's polish, fluidity-2a: "ROLLFLOW"): THE LANDING ROLL STEERS. Out of a flip or a dive in the run he
# lands into P50's roll -- sixteen frames that kept the way he came down with, the pad turning nothing: with Left or
# Right held (45-47% of his roll frames on tapes t150330/t153238) his heading went 1 a frame against 8.6 off the roll.
# Now the run's turn (P69's park_turn) is paid in the roll at ROLL_TURN_K of its rate, held frames too (PARK_TOK), and
# the roll's way (evx/evz) is turned by the yaw it produced -- its pace, and the Down brake (P63), as they were; no turn,
# the roll exactly as before. The roll does not dive out (ROLLDIVE: his call). Not under his title film. Built on
# ROOM2's one copy of the turn (no room for the roll's clause in each of six). TND_ROLLFLOW=1.
ROLLFLOW = PALACE and PARK and os.environ.get("TND_ROLLFLOW") == "1"
ROLL_TURN_K = int(0.75 * ONE)
if ROLLFLOW:
    assert os.environ.get("TND_ROOM2") == "1", "TND_ROLLFLOW is built on TND_ROOM2's one turn routine"
    RF_ON, RF_IN, RF_Y0, RF_D, RF_C, RF_S, RF_X = (cart.var("rollflow_" + k_) for k_ in (
        "on", "in", "y0", "d", "cos", "sin", "x"))
# K26 (the polish swarm, 2026-12-09, meshes-3): A FINISHED BODY LEAVES THE FLOOR. It lay OUT_FOR frames dark and then was
# gone in one frame (19 of 66 seen so on t153238, a median 273 pixels). Over the last SINK_T of those frames (its record's
# own t, fight time) it is DRAWN lower by SINK_V a frame, 0.65 in all, and the ground's depth takes it. Draw only: EY and
# the fight are untouched (SINKO its own cell, not YBR or LS*). TND_SINK=1.
SINK = PALACE and os.environ.get("TND_SINK") == "1"
SINK_T, SINK_V = 36, int(0.018 * ONE)
if SINK:
    assert BODY_ROWS, "TND_SINK draws in the rows path"
    SINKO = cart.var("sink_o")
# K27 (the polish swarm, meshes-5): THE NEAR MESH HELD. A body his silhouette touched (V1 PERC's PNEAR) keeps its whole
# mesh LODH_N drawn frames after the last touch (LODH, its own cells: YLH is the jump's apex), still behind the store's
# vertex and face checks; and the Tyrant's near/far lines are TY_FAR_OUT / TY_FAR_IN, wider than the others'. Draw
# only. TND_LODHOLD=1.
LODHOLD = PALACE and os.environ.get("TND_LODHOLD") == "1"
LODH_N, TY_FAR_OUT, TY_FAR_IN = 30, 3.6, 2.4
if LODHOLD:
    assert PERC_ON, "TND_LODHOLD holds V1 PERC's upgrade"
    LODH = cart.var("lod_hold", len(ENEMY))
# K26 (the swarm's audit of his tape 20261209-153238: 663 of 909 flashes came in slowed time, the flash lasting a median
# 7 drawn frames there as in running time while the stun it marks lasted 132): THE HIT'S MARK LASTS IN THE FIGHT'S TIME.
# A body's flash and the impact spark are drawn from their own counts (SLOWFX_FL, SLOWFX_SPK), loaded whenever the
# fight's own count (fl, the spark's frames) is written, and counted down only on frames the fight runs (f_skip 0):
# running, frame for frame as before; slowed, as many of the fight's frames as the blow's -- about three times the
# drawn frames at the slow knob's third. Draw-only: fl and the spark's frames count as before (signature.py's
# contact, the push-in's way). TND_SLOWFX=1.
SLOWFX = PALACE and os.environ.get("TND_SLOWFX") == "1"
if SLOWFX:
    assert BODY_ROWS, "TND_SLOWFX is built on the body rows (TND_ROWS=0 has no drawn flash of its own)"
    SLOWFX_FL, SLOWFX_FLP = cart.var("slowfx_fl", len(ENEMY)), cart.var("slowfx_flp", len(ENEMY))
    SLOWFX_SPK, SLOWFX_SPKP = cart.var("slowfx_spk"), cart.var("slowfx_spkp")
if WALLJ:
    WC_T = cart.var("walljump_lens_t")
    WT_Y0, WT_D, WT_C, WT_S, WT_X = (cart.var("walljump_turn_" + k_) for k_ in ("y0", "d", "cos", "sin", "x"))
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
# SOLID (the player, 2026-12-13: "do you think we can have the bodies have collision between them with the player too so that
# we dont just walk through them?"). Observed on his tape of turn2: two standing bodies within 0.3 of each other 4.5% of the
# play, within 0.5 10.4% -- nothing kept them apart (the shove below is the old scene's three) -- and he leant through any
# body (the touch: a sixteenth of the line a frame). Now each pair of standing bodies within SOLID_BB is pushed apart by half
# of how far it is inside the other, a frame, shared; and HE STOPS AGAINST A BODY: within SOLID_PB he is put out to its edge
# (nine tenths of it him, a tenth the body). A flip over a head is as it was (the touch's height test); his blows reach 1.4
# and more. Not under his title film. ALTERS HIS MOTION: he no longer passes through a crowd. TND_SOLID=1.
SOLID = TOUCH_ON and os.environ.get("TND_SOLID") == "1"
SOLID_BB, SOLID_PB = (float(x_) for x_ in os.environ.get("TND_SOLID_R", "0.7,0.8").split(","))
# EASE (the player, 2026-12-13: "any way to make their movement look less arcady?"): the bodies' walk had no weight --
# a body's place was moved down a line at its pace, and the pace, the way and the stop were all changed in a frame.
# Under EASE a body KEEPS ITS SPEED: the step it takes is the last one (where it is less where it was, no new cell)
# moved EASE_K of the way to the step it wants, so it gathers, slows, and comes round in an arc; it STRIDES BY ITS
# SPEED and stops ON A FOOT (both down, the stride's 8th or 24th pose); far from him (EASE_FAR) it FACES WHERE IT
# GOES, near him it turns to him, and every turn eases in (a quarter of what is left, E_TURN at most). Not under the
# title's film: played by the rules it was played under.
EASE = os.environ.get("TND_EASE") == "1" and os.environ.get("TND_LAYER") == "15"
EASE_K, EASE_FAR = (float(x_) for x_ in os.environ.get("TND_EASE_K", "0.2,4.0").split(","))
BIGNUM = False                                     # (TND_BIGNUM: set with the HUD's plates, below)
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
    # FARSTATE (core 126, ldf/stf): the title film's runs are read from the far memory, a word at a time, so their
    # data words are free for the city's state once the title has first played. The first title copies them out
    # (stf, a word each) and leaves FS_MAGIC at FS_FAR; every later title finds it and copies nothing -- the far
    # memory outlives the film's images, as the words above the mirror do. TND_FARSTATE=1 (a 126 cart: traps on 125).
    FARSTATE = os.environ.get("TND_FARSTATE") == "1"
    FS_FAR, FS_MAGIC = 0xE00000, 0x5A465331                      # ('ZFS1')
    FS_LO, FS_N = int(FRUNS), len(_film_runs)                    # (the words the city's state may take: after the title)

    def _magic_ok(g_, no_):
        """( -- ) to no_ unless the title's runs are out (the city's words are the film's until then)"""
        g_.push32(FS_FAR).emit("ldf").push32(FS_MAGIC).emit("eq", f"jz {no_}")

    def _visited_put(g_, l_, from_rec_):
        """every sector's been-in word in the far memory: from REC's bits (CONTINUE), or none (NEW GAME). REC+14 (the
        spare) is the bit's mask as it walks: shifts are by an immediate only"""
        g_.set(SVK, 0).set(REC + 14, 1)
        g_.mark(f"{l_}l")
        if from_rec_:
            g_.load(SVK).emit("shr 5").push(REC + 4).emit("add", "loadi").load(REC + 14).emit("and").push(0).emit("eq", "push 1", "xor")
            g_.push32(CS_VMAGIC).emit("mul")
        else:
            g_.push(0)
        g_.load(SVK).push32(CS_VFAR).emit("add", "stf")
        _mask_step(g_, f"{l_}m")
        g_.load(SVK).push(320).emit("lt", f"jz {l_}e", f"jmp {l_}l")
        g_.mark(f"{l_}e")
        g_.set(REC + 14, 0)

    def _mask_step(g_, l_):
        """SVK += 1, and the mask in REC+14 with it: doubled, or 1 again at a word's start"""
        g_.addi(SVK, 1).load(REC + 14).emit("shl 1").store(REC + 14)
        g_.load(SVK).push(31).emit("and", f"jz {l_}w", f"jmp {l_}k")
        g_.mark(f"{l_}w")
        g_.set(REC + 14, 1)
        g_.mark(f"{l_}k")

    def _rec_build(g_, l_, q_):
        """REC from the game as it stands at save point q_ (its index): the sectors he has been in from the far memory"""
        g_.push32(CS_MAGIC).store(REC).set(REC + 1, CS_VER).set(REC + 2, q_).load(KEYS).store(REC + 3)
        for i_ in range(10):
            g_.set(REC + 4 + i_, 0)
        g_.set(SVK, 0).set(REC + 14, 1)
        g_.mark(f"{l_}l")
        g_.load(SVK).push32(CS_VFAR).emit("add", "ldf").push32(CS_VMAGIC).emit("eq").load(REC + 14).emit("mul")
        g_.load(SVK).emit("shr 5").push(REC + 4).emit("add", "loadi", "or")                  # ( bit|word )
        g_.load(SVK).emit("shr 5").push(REC + 4).emit("add", "storei")
        _mask_step(g_, f"{l_}m")
        g_.load(SVK).push(320).emit("lt", f"jz {l_}e", f"jmp {l_}l")
        g_.mark(f"{l_}e")
        g_.set(REC + 14, 0).push(0)
        for i_ in range(15):
            g_.load(REC + i_).emit("add")
        g_.store(REC + 15)
        g_.load(SVF).push(16).emit("or").store(SVF)                  # (owed to the card)

    def _film_far_copy(g_, l_):
        """the title's runs out to the far memory, once (FS_MAGIC says done): at the title film's first start, or at a city
        run's -- whichever comes first, so no word of them is the city's before it is copied. FT counts: neither place
        has a film running that needs it (the title's is starting; the city's run stops it)."""
        g_.push32(FS_FAR).emit("ldf").push32(FS_MAGIC).emit("eq", f"jz {l_}n", f"jmp {l_}c")
        g_.mark(f"{l_}n")
        g_.set(FT, 0)
        g_.mark(f"{l_}l")
        g_.load(FT).push(int(FRUNS)).emit("add", "loadi").load(FT).push32(FS_FAR + 1).emit("add", "stf")
        g_.addi(FT, 1).load(FT).push(FS_N).emit("lt", f"jz {l_}e", f"jmp {l_}l")
        g_.mark(f"{l_}e")
        g_.push32(FS_MAGIC).push32(FS_FAR).emit("stf")
        if CITYLOCKS:                                    # (and the city's words, from the film's to nothing)
            g_.set(FT, 0)
            g_.mark(f"{l_}z")
            g_.push(0).load(FT).push(int(FRUNS)).emit("add", "storei")
            g_.addi(FT, 1).load(FT).push(80).emit("lt", f"jz {l_}c", f"jmp {l_}z")
        g_.mark(f"{l_}c")
    if CITYLOCKS:
        assert FARSTATE
        # (KEYS: the keys he holds -- a count a kind in bits 0-5, two bits each; bits 8-16 which of the nine he has taken.
        #  LDW: the locked seal's descriptor, then the three keys'. Written on the city's page, before any is drawn.)
        KEYS, LDW = FS_LO, FS_LO + 1
        assert LDW + 35 <= FS_LO + FS_N
    # (the fields' own cell for his node: it was CZ_DR -- the street gang's count of bodies left, written over every frame
    #  since city49. FARSTATE has a word for it; without, as it was)
    FLD_N = FS_LO + 36 if FARSTATE else None
    if CITYSAVE:
        # (SVD the save point's two descriptors; SVF: bits 0-3 the save point he stands on (+1), 4 a save owed to the
        #  card, 5 the card's save asked, 6 a save is held, 7 the asked one checked, 8-11 CONTINUE's save point (+1),
        #  16-31 the frame it was asked; SVK a count; REC the record: magic, version, save point, keys, ten words of
        #  sectors been in, a spare, the sum)
        SVD, SVF, SVK, REC = FS_LO + 37, FS_LO + 47, FS_LO + 48, FS_LO + 49
        assert REC + 16 <= FS_LO + FS_N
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
    # TITLEBLANK (the player, 2026-12-13: "can you make the title flim blank, and only show after play?" -- asked which
    # film after play: "Last run's best floor"). The title is TND and START on black until he has played: the cut stretch
    # (assets/tnd/title_film.npz) still runs beneath, unseen and unheard, and a card's film is not shown at the boot. EVERY
    # run that kept a floor gives the title that floor -- not only a run past the record; the card is written only for a
    # run past the record, as it was (so a card's film is still his best record's, for the desk). REPLAY plays the title's.
    # TND_TITLEBLANK=1.
    TITLEBLANK = BEST and os.environ.get("TND_TITLEBLANK") == "1"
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
        BF_STAMP = _zlib.crc32(GEN_SOURCE + (Path(__file__).parent / "hud_plates.py").read_bytes()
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
        # FILMSAFE (2026-12-11; found on his card after dith1's first session: of the film's twelve blocks the Pocket had
        # written the first, the fifth and the ninth, and the head -- games/tnd/docs/TND-LADDER.md, "THE FILM THE CARD
        # HALF KEPT"). The law's card is done in SD_LATENCY frames whatever is asked; the Pocket's takes as long as it
        # takes, holds ONE request behind the one in flight, and a third is lost. A block was asked every six frames.
        # While every build's state lay in the same words nobody saw it; a build that moved its cells played a film
        # whose state was two builds', and trapped under the title. So: (1) a block is asked FILM_GAP frames after the
        # last, and its wait is the longest the law has (15); (2) the head carries the SUM of the twelve blocks as they
        # were sent, the reader sums what the card gives back, and a film that is not the film that was written is no
        # film -- the title's own plays. A head without the sum (every film before this) is refused the same way.
        FILMSAFE = os.environ.get("TND_FILMSAFE") == "1"
        FILM_GAP = 45
        if FILMSAFE:
            BWG, BWK, BRK, BRX, BKI = (_above("best_" + k_, [0]) for k_ in ("gap", "wsum", "rsum", "rwant", "sum_i"))

            def _best_sum(g_, acc_, tag_):
                """( -- ) acc_ = acc_ * 33 + w for the stage's 1,024 words, in order"""
                g_.set(BKI, 0).mark(tag_)
                g_.load(acc_).push(33).emit("mul").load(BKI).push(int(BST)).emit("add", "loadi", "add").store(acc_)
                g_.addi(BKI, 1).load(BKI).push(1024).emit("lt", f"jz {tag_}_e", f"jmp {tag_}").mark(f"{tag_}_e")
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
        if CITYRUN:
            # THE CITY'S MAP (the player, 2026-12-13: "some navigational tool in pause menu"; asked: the city map). The real
            # city, a node eight pixels: its streets (every gate open), the courtyards in their own light, the way between
            # them; in the pause, on the COMBO number's plate, with him and the next courtyard marked live (below).
            # (CITYBOX: the box city, two pixels a node -- the same 128 across; its plazas in their danger's heat)
            _CMC = CITY2 if CITYBOX else CITY
            _CMS = _CMC.size
            CMAP_PX = 2 if CITYBOX else 8
            _im = np.zeros((_CMS * CMAP_PX, _CMS * CMAP_PX, 4), np.uint8)
            def _cpx(n_):                                    # (a node's middle on the map: north up)
                return (n_ % _CMS) * CMAP_PX + CMAP_PX // 2, (_CMS - 1 - n_ // _CMS) * CMAP_PX + CMAP_PX // 2
            def _seg(a_, b_, col_, w_):
                (x0_, y0_), (x1_, y1_) = _cpx(a_), _cpx(b_)
                for t_ in np.linspace(0, 1, 2 * CMAP_PX + 1):
                    x_, y_ = int(round(x0_ + (x1_ - x0_) * t_)), int(round(y0_ + (y1_ - y0_) * t_))
                    _im[max(0, y_ - w_ // 2):y_ + (w_ + 1) // 2, max(0, x_ - w_ // 2):x_ + (w_ + 1) // 2] = (*col_, 255)
            for n_ in (() if CITYBOX else range(_CMS * _CMS)):   # (the streets -- CITYBOX: none; a maze two pixels a node
                for m_ in _CMC.adj[n_]:                      #  packs so badly the boot's loader near spent a frame on it)
                    if m_ > n_:
                        _seg(n_, m_, (58, 56, 64), 2 if not CITYBOX else 1)
            _CYL = {}
            for i_, k_ in enumerate(_CY_ORDER):              # (the courtyards: their four nodes in their light)
                if CITYBOX:
                    t_ = CITY2.plaza_danger[k_] / 11.0
                    col_ = (int(90 + 165 * t_), int(150 - 120 * t_), int(170 - 150 * t_))
                else:
                    fc_ = _AR_FOG[k_]
                    col_ = tuple(min(255, int(((fc_ >> sh_) & 255) * 2.4) + 30) for sh_ in (16, 8, 0))
                px_, py_ = _CMC.plazas[k_]
                h_ = CMAP_PX // 2
                for v_ in (px_ + py_ * _CMS, px_ + 1 + py_ * _CMS, px_ + (py_ + 1) * _CMS, px_ + 1 + (py_ + 1) * _CMS):
                    cx_, cy_ = _cpx(v_)
                    _im[cy_ - h_:cy_ + h_, cx_ - h_:cx_ + h_] = (*col_, 255)
                _CYL[i_] = (px_ * CMAP_PX + CMAP_PX, (_CMS - 1 - py_) * CMAP_PX)       # (its middle: the corner its nodes share)
            for i_, k_ in enumerate([] if CITYSEAM else _CY_ORDER[:-1]):   # (the way on: the city's shortest, as the run's way in)
                src_ = {v_ for v_ in range(CS * CS) if CITY.plaza[v_] == k_}
                dst_ = {v_ for v_ in range(CS * CS) if CITY.plaza[v_] == _CY_ORDER[i_ + 1]}
                prev_, q_ = {v_: None for v_ in src_}, list(src_)
                while q_:
                    v_ = q_.pop(0)
                    if v_ in dst_:
                        break
                    for m_ in CITY.adj[v_]:
                        if m_ not in prev_:
                            prev_[m_] = v_
                            q_.append(m_)
                while prev_[v_] is not None:
                    _seg(prev_[v_], v_, (200, 186, 160), 1)
                    v_ = prev_[v_]
            if CITYSEAM:                                    # (seamless: the run's way, the city's longest, faint; its ends)
                _pv_, _q_ = {_CMC.start: None}, [_CMC.start]
                while _q_:
                    v_ = _q_.pop(0)
                    for m_ in _CMC.adj[v_]:
                        if m_ not in _pv_:
                            _pv_[m_] = v_
                            _q_.append(m_)
                v_ = CZ_GOALN
                while _pv_[v_] is not None:
                    _seg(_pv_[v_], v_, (120, 112, 100), 1)
                    v_ = _pv_[v_]
                cx_, cy_ = _cpx(_CMC.start)
                _im[cy_ - 2:cy_ + 2, cx_ - 2:cx_ + 2] = (200, 186, 160, 255)
                CZ_GOALPX = _cpx(CZ_GOALN)
            _hp.EXTRA = [] if CITYBOX else [("city_map", _im)]   # (CITYBOX: painted at boot instead)
            CY_MAPAT = None if CITYBOX else cart.data(Table([x_ | y_ << 10 for x_, y_ in (_CYL[i_] for i_ in range(len(_CY_ORDER)))]), "city_map_at", borrow="auto")
        _hp.CITYBAR = SECTORMAP
        _hw, HP_LAY = _hp.images()
        HP_RUNS = -(-len(_hw) // spec.DMA_MAX)
        # HUDPACK (2026-12-10, room for the ladder's art: the CRAM had 5,684 words): THE PLATES PACKED. Their words are
        # mostly runs -- the clear, and an ink's few colours in thick strokes -- so each of the HP_RUNS runs of 4,096 is
        # kept as runs (a word with its top bit set: a count in 30..16 and the word repeated in 15..0; else the word
        # itself), each run of words led by the length of the next; at the boot the game's program lays each out again
        # into the film's state region and moves it to the far memory, a run a frame, as the plain words were moved.
        # The far memory holds what it held. The Crucible's value cells, read from the CRAM, keep a plain copy.
        # TND_HUDPACK=1.
        HUDPACK = os.environ.get("TND_HUDPACK") == "1"
        HUDCARD = HUDPACK and os.environ.get("TND_HUDCARD") == "1"
        if HUDCARD:
            assert ZNLOAD, "TND_HUDCARD reads the card under the name's film"
            HUD_BUF = ZN_LO + ZN_AT["hbuf"]
            HUD_K, HUD_LAND, HUD_PEND, HUD_RP, HUD_WB, HUD_NL = (cart._lo + 2 * spec.DMA_MAX + k_ for k_ in (5, 6, 7, 8, 9, 10))   # (beside the loader's five: the
            #  name's page and the game's both read the card -- 130 blocks outlast the name's film -- and its cells go back
            #  at the handoff, these do not)
            MUS_SLOT_HUD = 7
        HUDCARD_WORDS, HUD_CARD_OFF, HUD_STAGE = int(os.environ.get("TND_HUDCARD_WORDS", 41000)), 0x1C0000, 0xC00000
        _hpad = [int(w_) for w_ in _hw] + [0] * (HP_RUNS * spec.DMA_MAX - len(_hw))
        if os.environ.get("ZETA_HUDDUMP"):       # (a measuring aid: the HUD's words as the far memory must hold them)
            np.save(os.environ["ZETA_HUDDUMP"], np.array(_hpad, dtype=np.int64))
        if HUDPACK:
            _chunks = []
            for c_ in range(HP_RUNS):
                ch_, out_, i_ = _hpad[c_ * spec.DMA_MAX:(c_ + 1) * spec.DMA_MAX], [], 0
                while i_ < len(ch_):
                    j_ = i_
                    while j_ < len(ch_) and ch_[j_] == ch_[i_] and j_ - i_ < 32767:
                        j_ += 1
                    if j_ - i_ >= 2:
                        out_.append(0x80000000 | ((j_ - i_) << 16) | (ch_[i_] & 0xFFFF)); i_ = j_
                    else:
                        assert 0 <= ch_[i_] < 0x10000
                        out_.append(ch_[i_]); i_ += 1
                _chunks.append(out_)
            _packed = []
            for c_ in range(HP_RUNS):
                _packed += [1 + len(_chunks[c_ + 1]) if c_ + 1 < HP_RUNS else 0] + _chunks[c_]
            HP_L0 = 1 + len(_chunks[0])
            assert max(1 + len(c_) for c_ in _chunks) <= spec.DMA_MAX
            if HUDCARD:
                # HUDCARD (docs/research/ZETA-N-INSPECTION.md: the HUD's 282,879 words of CRAM are a source the boot unpacks into
                # the far memory; the player: "do all this"): the packed runs from HUDCARD_C on are not in the CRAM but on
                # the card -- in the music's file, at HUD_CARD_OFF past the record -- and the boot, while the card is
                # idle (frame 64 on), brings them a block of SD_MAX a request to the far memory's HUD_STAGE; the runs past
                # the split are fetched from there as the runs before it are moved from the CRAM.
                _starts, _at = [], 0
                for c_ in range(HP_RUNS):
                    _starts.append(_at); _at += 1 + len(_chunks[c_])
                HUDCARD_C = next(c_ for c_ in range(HP_RUNS - 1, 0, -1) if len(_packed) - _starts[c_] >= HUDCARD_WORDS)
                HUD_SPLIT = _starts[HUDCARD_C]
                HUD_TAIL = _packed[HUD_SPLIT:]
                HUD_BP = spec.SD_MAX - 1                               # (a block: 1,023 of its words and their sum -- a block the
                HUD_NB = -(-len(HUD_TAIL) // HUD_BP)                   #  card delivered late or wrong is asked again)
                HP_CRAM = cart.cram(Table(_packed[:HUD_SPLIT]), "palace_hud_packed")
                print(f"hudcard: runs {HUDCARD_C}..{HP_RUNS - 1} on the card: {len(HUD_TAIL)} words, {HUD_NB} reads; "
                      f"{HUD_SPLIT} words in the CRAM")
            else:
                HP_CRAM = cart.cram(Table(_packed), "palace_hud_packed")
            _sv0 = HP_LAY["sv0"][0]
            HP_SVC = int(cart.cram(Table(_hpad[_sv0:_sv0 + len(_hp.SETUP_VALUES) * _hp.SV_W * _hp.SV_H]), "palace_hud_sv")) - _sv0
            print(f"hud plates packed: {len(_hpad)} words as {len(_packed)}")
        else:
            HP_CRAM = cart.cram(Table(_hpad), "palace_hud_img")
            HP_SVC = int(HP_CRAM)
        HP_FAR = 0x100000                                    # (the far memory's: nothing else of the palace's is there)
        HLD = _above("hud_runs", [HP_RUNS + 1 if HUDPACK else HP_RUNS])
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
        # (TUTORIAL: its plates are the LAST runs, and are laid in a far region of their own, TP_FAR -- the first is
        #  full to the best film's. HP_MAIN: the runs before them.)
        HP_MAIN = HP_LAY["tut_split"][0] // spec.DMA_MAX if "tut_split" in HP_LAY else HP_RUNS
        TP_FAR = 0x400000
        assert HP_MAIN == HP_RUNS or HUDPACK

        def _far(name_):
            at_ = HP_LAY[name_][0]
            return HP_FAR + at_ if at_ < HP_MAIN * spec.DMA_MAX else TP_FAR + at_ - HP_MAIN * spec.DMA_MAX
        HP_COL = HP_FAR + HP_MAIN * spec.DMA_MAX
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
    # TND_BIGNUM (the swarm's loop-3): THE NUMBERS PAST 99 -- the judgment's, the pause's, the records' and the combo's
    # count, each value past 99 its own plate (the glass's four plates a screen are all taken): the judgment's numbers
    # to hud_plates.BN_JMAX, the count to BN_CMAX. They wait in the CRAM and go to the far memory after the boot, one of
    # the feed's cell runs a frame when both movers are free (BNL runs left, above the mirror so the title's state does
    # not put it back); until the last has gone, the numbers stop at 99 as they did. The boot is not a frame longer,
    # and no cell of the game's is read or written.
    BIGNUM = PALACE and HUDPL and os.environ.get("TND_BIGNUM") == "1"
    if BIGNUM:
        _bnw, BN_JAT, BN_CAT = _hp.bignums()
        BN_RUNS = -(-len(_bnw) // HP_CWH)
        BN_CRAM = cart.cram(Table([int(w_) for w_ in _bnw] + [0] * (BN_RUNS * HP_CWH - len(_bnw))), "palace_hud_bignum")
        BN_FAR = HP_SCOL + 8 * HP_CWH                            # (after the setup's seven value cells)
        assert BN_FAR + BN_RUNS * HP_CWH <= BF_FAR, f"the big numbers run into the best film's far memory by {BN_FAR + BN_RUNS * HP_CWH - BF_FAR}"
        BNL = _above("hud_bignum_left", [BN_RUNS])
        print(f"bignum: {len(_bnw)} words, {BN_RUNS} runs of {HP_CWH}, far [{BN_FAR:#x}, {BN_FAR + BN_RUNS * HP_CWH:#x})"
              f" under BF_FAR {BF_FAR:#x}")

        _BN_N = [0]                                          # (the pause's program and the frame's: labels apart)

        def _bn_jaddr(g_, jnum0_, ret_=False):
            """(v -- a) TND_BIGNUM: the far address of the judgment number's plate for v (JN_W x JN_H): 0..99's at
            jnum0_ as before, past 99 its own once the big numbers are all out. ret_: as a subroutine's body"""
            _BN_N[0] += 1
            t_ = g_.label(f"bignum{_BN_N[0]}_")
            sz_ = _hp.JN_W * _hp.JN_H
            g_.load(BNL).emit(f"jz {t_}_b")
            g_.mark(f"{t_}_s")
            g_.emit("mini 99").push(sz_).emit("mul").push32(jnum0_).emit("add", "ret" if ret_ else f"jmp {t_}")
            g_.mark(f"{t_}_b")
            g_.emit("dup").push(100).emit("lt", f"jz {t_}_l", f"jmp {t_}_s")
            g_.mark(f"{t_}_l")
            g_.emit(f"mini {_hp.BN_JMAX}").push(sz_).emit("mul").push32(BN_FAR + BN_JAT - _hp.BN_LO * sz_).emit("add")
            if ret_:
                g_.emit("ret")
            g_.mark(t_)

        def _bn_count(g_, cell_, at_):
            """( -- ) TND_BIGNUM: the combo count's plate laid at at_ (at_ + 1, + 2 its place and size) made the
            value's own when cell_ is past 99 and the big numbers are all out: BN_CW wide, its right edge where it was"""
            t_ = g_.label("bignum_count")
            sz_ = _hp.BN_CW * _hp.COUNT_H
            g_.load(BNL).emit(f"jz {t_}_up", f"jmp {t_}")
            g_.mark(f"{t_}_up")
            g_.push(99).load(cell_).emit("lt", f"jz {t_}")
            g_.load(cell_).emit(f"mini {_hp.BN_CMAX}").push(sz_).emit("mul")
            g_.push32(BN_FAR + BN_CAT - _hp.BN_LO * sz_).emit("add").store(at_)
            g_.load(at_ + 1).push(_hp.BN_CW - _hp.COUNT_W).emit("sub").store(at_ + 1)
            g_.push((_hp.COUNT_H << 16) | _hp.BN_CW).store(at_ + 2)
            g_.mark(t_)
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
LADDER = PALACE and os.environ.get("TND_LADDER") == "1" and os.environ.get("TND_HUDSTYLE") == "1"
if LADDER:
    MSUB = _kept("menu_forge", 1)                  # (LADDER: 1 in the Forge's own menu)
# REPLAY (the player: "The records can be played back and looked at a sub menu of the forge"): THE RECORD PLAYED BACK.
# The Forge's REPLAY takes his best floor's film from its top and shows it as it was played -- the fight's HUD over it,
# the room at its light, no menu; A, B or Start, or the film's end, and the Forge's menu is back. TND_REPLAY=1.
REPLAY = LADDER and os.environ.get("TND_REPLAY") == "1"
if REPLAY:
    MRPL = _kept("menu_replay", 1)
# SETTINGS (the player: "yes for settings, but also it makes sense to have some dev options there too for us as needed";
# offered: music, room light, slow-time light): THE BOTTOM RUNG. One word holds them all -- MUSIC 0-8 (bits 0-3; 8 the
# song as it was), ROOM LIGHT 0-8 (4-7; the room's standing light 12 + 2 x it, 4 as it was), SLOW LIGHT 0-8 (8-11;
# 2 x it more in slowed time, 2 as it was), and the dev options INPUTS (12: the Crucible's input column in the Forge's
# runs) and NO DAMAGE (13). Its pages are the setup's (MSET 2 settings, 3 dev). Kept above the mirror: the session's, not
# the card's (the record's eight words are full). TND_SETTINGS=1.
SETTINGS = LADDER and os.environ.get("TND_SETTINGS") == "1"
ST_DEF = 8 | (4 << 4) | (2 << 8)
if SETTINGS:
    SETW = int(_above("settings", [ST_DEF]))
# NOBLEED (the player: "also make sure that menu button inlut does not bleed into game play"): WHAT A MENU'S PRESS LEAVES
# DOWN IS SPENT. Measured first (games/tnd/measure/bleed.py, presses held 12 frames as a thumb holds them): no seam fired a
# move or a shot -- a fresh press needs the button up the frame before -- but a held button COUNTS as held: A held through
# RESUME or RETRY reached 11 of the 14 frames that slow time; a longer thumb would have slowed it. Now every menu's way
# into play (ENTER, the Crucible's start, the pause's RESUME and RETRY, A on the judgment) keeps the pad as it was then
# (SPENT), and in play each frame what is still held of it is taken off the pad the fight reads, till it is let go.
# TND_NOBLEED=1.
NOBLEED = LADDER and os.environ.get("TND_NOBLEED") == "1"
# PAUSEFIX (the player, of city24: "the map does not work sometimes when in court yards, and the controls lock me in
# place when exiting the menu. maybe audit to make sure effects and controls don't bleed between menus and modes"):
# (1) what a menu leaves SPENT is its BUTTONS only -- a direction (and the stick's depth above the pad's twelve bits)
# held through RESUME walks on, where it stood him still till let go (his tape 20261215-220749, frame 3147: Up held
# through the resume, ninety frames in place); (2) the pause's sector map is not written over: the pause's frame drew
# the world after the map into the same long list -- a courtyard's stains and bodies ran past its 40th object, where
# the map's list begins, and wrote its count 0 (frame 8290). The map's frames now skip the world, as they discard it.
PAUSEFIX = os.environ.get("TND_PAUSEFIX") == "1"
LASTFIND = os.environ.get("TND_LASTFIND") == "1"   # (below, at the targets: the last two his to take, anywhere)
# FOGSWARM (the player, 2026-12-16: "after you kill an enemy, then the next one spawns immediately in the shadows and starts
# walking towards you ... a big swarm or mass of enemies in just across the limit of what you can see"; asked, the dead
# "Give way fast"): in a street's gang the next comes the frame a slot is free (it was half a second), ONE node off
# (16 units: where the fog is all but whole -- it was two, 32), behind him first; and a body OUT in the streets gives its
# slot up FOGSWARM_OUT frames on (it lay 126). The room: the block's move of the bodies as one loop. TND_FOGSWARM=1.
FOGSWARM = os.environ.get("TND_FOGSWARM") == "1"
# MAPMODE (the player, 2026-12-16: "the pause should be better structured so that we can have a more interactive map.
# the player should be able to mark which sector is a target to set a in game compass ... navigation at the sector,
# region and full map"; of its keys, "look at how classic resident evil did it" -- there the map is a screen of its
# own, with its own button, and cancel leaves it; of the compass, "Ground line"). The first of it: in the city's
# pause, L or R turn the view about -- his sector, the region about him (eight pixels a node), the whole city; SELECT
# is the map's own button: in it the pad moves a cursor a node at a time, A marks the node under it (or unmarks),
# B or SELECT leave, Start resumes as ever. In play a marked node draws three dashes on the ground from his feet
# toward it. Its two cells are the street gang's old two-node search's, which FOGSWARM no longer reaches. TND_MAPMODE=1.
MAPMODE = FOGSWARM and os.environ.get("TND_MAPMODE") == "1"
# SECTORMAP (the player, of city32: "the map renders the map bellow ... lets try to render in isometric 3d like the local
# sector and when we go up in scope its less granualar"): the region and the city as blocks, as his sector is. The city
# as sectors (citysectors.py: classes, courtyards as sectors, regions by theme) is baked at the build into meshes of
# the cartridge memory -- a REGION its sectors, a node a tile, a sector's height its class's (a courtyard tallest, an
# alley lowest) and its shade its own; the CITY a tile for two nodes by two, a region an object in its light -- with a
# SCENE each (its objects, its middle and scale, its descriptors) the pause brings in one move. TND_SECTORMAP=1.
assert SECTORMAP == (MAPMODE and os.environ.get("TND_SECTORMAP") == "1")
FOGSWARM_OUT = 30
# GANGHP (the player, of city34: "give the enemies more health starting off ... the start is way too easy in terms of like
# how much damage output you have to do to pass through. It should feel like a survival endurance kind of thing"): a
# street's gang's bodies stand with their health times TND_GANGHP halves (5: two and a half times). Unset: 2, as built.
GANGHP = int(os.environ.get("TND_GANGHP", "2"))
# MAPPEACE (the player: "the navigation only works if there's no enemies on the screen ... you want to find a moment of
# peace to access it"): in the city's pause the map is shown, and its cursor taken, only if the glass showed no
# standing body when he paused; the bar's OPTIONS and EXIT as ever. TND_MAPPEACE=1.
MAPPEACE = os.environ.get("TND_MAPPEACE") == "1"
# HUNT (the player, 2026-12-18: "when i run through the maze i nearly dont confront any enemies"): measured on his tape
# 20261217-205346, moving, half the gang's bodies came behind him -- FOGSWARM's "behind him first" -- and a body behind a
# running man never reaches him. Every one of a gang now comes the way he faces, one node off in the fog, as the gang's
# first three always did: he runs into them. TND_HUNT=1.
HUNT = FOGSWARM and os.environ.get("TND_HUNT") == "1"
assert not FOGSWARM or os.environ.get("TND_GANG6") == "2", "TND_FOGSWARM is built on GANG6=2's street loop"
SPENT_KEYS = 0xFF0 if PAUSEFIX else -1     # (A B X Y L R Start Select: the twelve bits less the four directions)
# TUTORIAL (the ladder's second rung; the player chose SCRIPTED: the game does each move itself): A on TUTORIAL begins a
# Crucible run -- one pawn, standing, endless -- with MSET 4 (the setup's own cell, above the mirror: free in a run). In
# it his pad only reads the page (Up and Down a move, B back to the title); the fight reads the move's script, looped,
# he and the pawn put back where they began at each loop's start. The frame (a plate) is black but for its window onto
# the arena. Scripts are code (DMEM has no room for tables): a move is its (frames, pad) steps. TND_TUTORIAL=1.
TUTORIAL = LADDER and SETTINGS and os.environ.get("TND_TUTORIAL") == "1"
# THE FULL TUTORIAL (the player: "ok now the full tutorial, make the enemy a stationary enemy at the center of the ritual
# circle and make sure no ui is shown for the example. each needs to land the hit as described. theres a lot of tech so
# make sub menus as needed"): games/tnd/tutorial.py's groups and moves. A SCRIPT IS IN THE CRAM, a word a frame, brought by
# the mover into KTUNE; each word carries its move's facts beside the pad (tutorial.py), so the game keeps no table.
# SROW: bit 8 a group is open, bits 7..4 the group, bits 3..0 the move.
# (TND_TUTOFF=1: the proof's twin -- the same cart, its plates and tables and boot, without the tutorial's frame code;
#  the tutorial itself must not be opened in it)
TUT_OFF = os.environ.get("TND_TUTOFF") == "1"
# CRUVIEW (the player, 2026-12-10: "ok now the crucible menu, i was thinking we could do something similar with a window
# that shows the situation"; asked: a LIVE PREVIEW, from a RAISED OVERVIEW): THE CRUCIBLE on the ladder begins a Crucible
# run at once with its setup page open (MSET 1) -- his pad reads the page, the fight reads none; the bodies chosen
# stand at their marks as each line is changed (and come at him if THEY FIGHT); the page is a frame with a window, the
# machine's view at half size from a lens raised over the circle. A begins the run as chosen; B is the title.
# TND_CRUVIEW=1.
CRUVIEW = TUTORIAL and os.environ.get("TND_CRUVIEW") == "1" and os.environ.get("TND_CRUOFF") != "1"   # (CRUOFF: the proof's twin)
CRU_FOG = int(os.environ.get("TND_CRUFOG", "11"))


def _cru_cells(g_, tag_):
    """who may stand -- nobody chosen is one pawn; how they are (the setup's values into the Crucible's cells)"""
    g_.push(int(PWM)).load(int(SETV) + 1).emit("add", "loadi")
    g_.load(int(SETV) + 2).emit("shl 1", "or").load(int(SETV) + 3).emit("or").load(int(SETV) + 4).emit("shl 6", "or")
    g_.emit("dup", f"jz {tag_}_wz", f"jmp {tag_}_wn")
    g_.mark(f"{tag_}_wz")
    g_.emit("drop").push(4)
    g_.mark(f"{tag_}_wn")
    g_.store(CMASK)
    g_.load(int(SETV) + 5).store(CSTE).load(int(SETV) + 6).store(CENE).load(int(SETV) + 7).store(CINE)
if TUTORIAL:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import tutorial as _tu
    # TUTPACK (2026-12-14, room for THE CITY's page; the player: "Yes, tutorial to card" -- and it was not the card that
    # was needed: of the table's 65,536 words, 6,041 are its scripts, each in a slot of 512 for 37 moves of 128 places).
    # THE SCRIPTS PACKED: move d (its group's first move's number, and its row) at d * TUT_W, TUT_W the longest script's
    # words and one -- the same words, read the same frame; the group's first move's number by comparison (no table).
    _tw0 = _tu.words()[0]
    TUT_SIZES = [len(m_) for _, m_ in _tu.GROUPS]
    _tlen = [max([k_ + 1 for k_ in range(_tu.SLOT) if _tw0[(g_ * _tu.ROWS + r_) * _tu.SLOT + k_]] + [0])
             for g_, n_ in enumerate(TUT_SIZES) for r_ in range(n_)]
    TUT_W = max(_tlen) + 1
    _tpk = [w_ for g_, n_ in enumerate(TUT_SIZES) for r_ in range(n_)
            for w_ in _tw0[(g_ * _tu.ROWS + r_) * _tu.SLOT:(g_ * _tu.ROWS + r_) * _tu.SLOT + TUT_W]]
    TUT_CRAM = cart.cram(Table(_tpk), "tutorial_scripts")
    print(f"tutorial: {len(_tlen)} scripts packed at {TUT_W} words, {len(_tpk)} words (were {len(_tw0)})")
if NOBLEED:
    SPENT = int(_above("pad_spent", [0]))
    for sym_, t_ in cart._data:                    # (the title opens on THE FORGE: THE CITY, above it, is shut)
        if sym_ is MSEL:
            t_._w[0] = 1
TEXOK = _kept("seal_page_loaded", 1)               # (S1: 0 not yet, 1 this frame, 2 loaded)
if RELOADBUF:
    # (K26's one cell, at the top of the display list's tail (Cart.tail_top), where it moves nothing: the pool under the
    #  mirror is full -- a cell there moved every later one by a word and pushed the last, orient_keep1, out of the
    #  film's state -- and one above the mirror moved the menu's and the Crucible's cells. Outside the film's state, so
    #  every image laid in forgets it, below.)
    RB_PEND = cart.tail_top(Table([0]), "reloadbuf_pend")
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

