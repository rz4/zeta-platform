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
if RELOADBUF:
    # K26: the shot pressed into the reload leaves on the first fight frame the cylinder is full (as GEST's release)
    rb_ = p.label("reloadbuf")
    p.load(RB_PEND).emit(f"jz {rb_}")
    if FILM:
        p.load(OLDF).emit(f"jz {rb_}_nf")
        p.set(RB_PEND, 0).emit(f"jmp {rb_}")
        p.mark(f"{rb_}_nf")
    p.load(F["sty"]).push(1).emit("eq", f"jz {rb_}_x")
    p.load(RLD).emit(f"jz {rb_}_r", f"jmp {rb_}")
    p.mark(f"{rb_}_r")
    p.load(F["buf"]).emit(f"jz {rb_}_go", f"jmp {rb_}")
    p.mark(f"{rb_}_go")
    choose(MOVE["gun"])
    p.addi(F["sec"], 1)
    p.mark(f"{rb_}_x")
    p.set(RB_PEND, 0)
    p.mark(rb_)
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
        if RELOADBUF:                 # (K26: in the run, a release into the reload is kept for when it is full)
            p.load(RLD).emit(f"jz {ns}_m")
            if FILM:
                p.load(OLDF).emit(f"jz {ns}_rf", f"jmp {ns}")
                p.mark(f"{ns}_rf")
            p.load(F["sty"]).push(1).emit("eq", f"jz {ns}")
            p.set(RB_PEND, 1).emit(f"jmp {ns}")
        else:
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
if ORIENT:
    p.emit(f"call {L_ORIENT}")                     # (K22: the dive goes at a body)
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
if WALLJ:                                         # (K19: from the first jump too, the wall jump at once)
    if FILM:
        p.load(OLDF).emit(f"jz {wv_}_r")
    else:
        p.emit(f"jmp {wv_}_r")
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
if RUNBOX:
    p.set(RB_T, 0)                                # (K1: struck, the run is not carried past it)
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
if RUNCARRY:
    RUNCARRY_D = cart.var("runcarry_d")
    # K1b (TND-INCARNATION, the first carry; his tape of 2026-12-07: 44 times he went from a walk into the run, and
    # the ground he covered fell from 4.6 units a second to 1.7 before it rose -- the walk never was a velocity, so
    # the run began from none). The ground he covered in the frame before is the run's first velocity, as the
    # boxer's carry has it (P-carry, above the stance's change): over the run's own stretch (its 1.24), so the
    # ground is the same; the run's grip and scrub take it from there. TND_RUNCARRY=1; unset, as it was.
    for v_, a_, b_ in ((F["vx"], AR["ox"], PRVX), (F["vz"], AR["oz"], PRVZ)):
        p.load(a_).load(b_).emit("sub").push(RUNCARRY_K).emit("mulq").store(v_)
    # ...and the run's own pace is no less than what of it goes his way (v . forward, as the scrub reads it): the grip
    # pulls him to forward x pace, and from the seed it pulled the carried walk back down (4.2 of 6.6, measured)
    sin_of(p)
    p.load(F["vx"]).emit("mulq").push(0).emit("swap", "sub")
    sin_of(p, 256)
    p.load(F["vz"]).emit("mulq", "add").store(RUNCARRY_D)
    if RUNFRESH:
        # K1 (TND-INCARNATION): the run's pace (f_spd) is written by nothing at a change of stance, so run -> boxer ->
        # run would come back at the old pace. The entry sets the pace to what of the carried ground goes his way,
        # lower as well as higher (never below nothing). MEASURED (tnd-incarnation-0007): the tank frames between (L up,
        # 0.8 a frame each) already spend it -- with a thumb's releases nothing changes; not on the kinetic cart.
        # TND_RUNFRESH=1 (with TND_RUNCARRY=1); unset, as it was.
        p.load(RUNCARRY_D).emit("maxi 0").store(F["spd"])
    else:
        p.load(F["spd"]).load(RUNCARRY_D).emit("lt", f"jz {fr_}_rc")
        p.load(RUNCARRY_D).store(F["spd"])
        p.mark(f"{fr_}_rc")
p.mark(f"{fr_}_1")
p.set(RDT, 0).emit(f"jmp {fr_}")
p.mark(f"{fr_}_no")
p.set(FRUN, 0)
p.mark(fr_)
if RUNBOX:
    # K1 (TND-INCARNATION; his tape of 2026-12-07 on the kinetic cart, 20261207-194518): from the run into the boxer
    # there is always a tank frame between (L let go, then pressed), and the boxer's carry (P-carry, at the stance's
    # change below) reads the ground of the frame before it -- the tank's, which has already slowed him (12.6, 9.7,
    # 7.6, 6.2 units a second over the first tank frames after a run at 12). Kept here: the ground of the run's last
    # frame (RB_T is RUNBOX_N the frame after one), and how many frames since, counting down; a frame in the air, an
    # evade's frames or a swing clear it -- a dodge or a flip's landing stops him dead, on purpose, and nothing is
    # carried through it. TND_RUNBOX=1; unset, as it was.
    rb_ = p.label("runbox")
    p.load(RB_T).push(RUNBOX_N).emit("eq", f"jz {rb_}_k")
    p.load(AR["ox"]).load(PRVX).emit("sub").store(RB_X)
    p.load(AR["oz"]).load(PRVZ).emit("sub").store(RB_Z)
    p.mark(f"{rb_}_k")
    p.load(RB_T).emit(f"jz {rb_}_z")
    p.addi(RB_T, -1)
    p.mark(f"{rb_}_z")
    p.load(F["evf"]).load(F["py"]).emit("or", f"jz {rb_}_e")
    p.set(RB_T, 0)
    p.mark(f"{rb_}_e")
    p.load(ANIM).push(2).emit("eq", f"jz {rb_}_s")
    p.set(RB_T, 0)
    p.mark(f"{rb_}_s")
    p.load(FRUN).emit(f"jz {rb_}")
    p.set(RB_T, RUNBOX_N)
    p.mark(rb_)
    if RUNOUT:
        ro_ = p.label("runout")
        p.load(RO_T).emit(f"jz {ro_}_z")
        p.addi(RO_T, -1)
        p.mark(f"{ro_}_z")
        p.load(F["evf"]).load(F["py"]).emit("or", f"jz {ro_}_e")
        p.set(RO_T, 0)                             # (a dodge or a flip: nothing carried through it)
        p.mark(f"{ro_}_e")
        p.load(FRUN).emit(f"jz {ro_}")
        p.set(RO_T, RUNBOX_N)
        p.mark(ro_)
    if FILM:                                       # (not under his title film: it plays by the rules it was cut under)
        p.load(OLDF).emit(f"jz {rb_}_f")
        p.set(RB_T, 0)
        if RUNOUT:
            p.set(RO_T, 0)
        p.mark(f"{rb_}_f")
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
if RELOADBUF:
    p.set(RB_PEND, 0)                            # (K26: a new stance forgets a shot pressed into the reload)
p.load(F["sty"]).push(1).emit("and", f"jz {stn}_nr")    # P18: out of a locked one
p.emit("dup").push(1).emit("and", f"jz {stn}_r", f"jmp {stn}_nr")   # (1, 3) into a free
p.mark(f"{stn}_r")                               # one (0, 2): he faces where the
p.load(F["cgr"]).store(YAW)                      # target was -- the boxer's cross too
p.mark(f"{stn}_nr")
p.emit("dup").store(F["sty"])
p.emit("dup").push(2).emit("eq", f"jz {stn}_nb")
p.load(YAW).store(F["latch"])                    # the boxer: this cross, held
knob(p, "carry").emit(f"jz {stn}_nc")        # (none at 0: the step as it was)
for v_, a_, b_, r_ in ((F["vx"], AR["ox"], PRVX, RB_X if RUNBOX else None), (F["vz"], AR["oz"], PRVZ, RB_Z if RUNBOX else None)):
    p.load(a_).load(b_).emit("sub")
    if RUNBOX:
        # K1 (above, at the run): within RUNBOX_N frames of the run the ground carried is the run's last, fading back
        # to the frame before's as the frames since go by: g + (run - g) x frames-left / N (nothing at 0: as it was)
        p.emit("dup").load(r_).emit("swap", "sub")
        p.load(RB_T).push(ONE // RUNBOX_N).emit("mul", "mulq", "add")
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
knob(p, "turn")
stick_scale(p)
p.store(W["dg"])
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
    if STEPRATE:
        # (the player, 2026-12-07, of the boxer's steps by the ground: "the walk cycle is too fast, especially when
        # walking diagnols" -- the pace was |vx| + |vz|, half as much again across the room's corners as along its
        # walls, at 7.5 poses a unit.) HIS PACE IS HIS SPEED WHICHEVER WAY (the greater + 3/8 the lesser: within a
        # fifteenth), at TND_STEPRATE poses a unit; the clip's stride is baked to match (kit: SH_GROUND = 16 / it).
        p.store(STEP_B).store(STEP_A)
        p.load(STEP_A).load(STEP_B).emit("lt", f"jz {tag}_sr")
        p.load(STEP_A).store(STEP_M).emit(f"jmp {tag}_sm")
        p.mark(f"{tag}_sr")
        p.load(STEP_B).store(STEP_M)
        p.mark(f"{tag}_sm")
        p.load(STEP_A).load(STEP_B).emit("add").load(STEP_M).push(int(0.625 * ONE)).emit("mulq", "sub")
        p.push(int(STEPRATE * ONE)).emit("mulq")
    else:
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
p.load(HEAD).store(W["head"])
if ARMGUN:                                         # (K24: locked, the round goes down the arm's line: at the body)
    if FILM:
        p.load(OLDF).emit(f"jz {prs}_af", f"jmp {prs}_ah")
        p.mark(f"{prs}_af")
    p.load(LOCK).emit(f"jz {prs}_ah")
    p.load(LBRG).store(W["head"])
    p.mark(f"{prs}_ah")
p.emit(f"call {L_FIRE}", f"jmp {L['walk']}_q")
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
if RELOADBUF:
    p.set(RB_PEND, 0)                         # (K26: and forgets a shot pressed into the reload)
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
if ROLLFLOW:                                        # (K26: the landing roll steers; its way turns with him)
    rf_ = p.label("rollflow")
    if FILM:
        p.load(OLDF).emit(f"jz {rf_}_nf", f"jmp {rf_}")
        p.mark(f"{rf_}_nf")
    p.load(F["evk"]).push(ROLL_K).emit("eq", f"jz {rf_}")
    p.load(F["sty"]).push(1).emit("eq", f"jz {rf_}")
    p.load(F["py"]).emit(f"jz {rf_}_go", f"jmp {rf_}")
    p.mark(f"{rf_}_go")
    p.set(RF_ON, 1)
    park_turn(False)
    p.set(RF_ON, 0)
    p.set(PARK_TOK, 1)
    p.load(YAW).push(1023).emit("and", "dup").store(YAW)
    p.store(F["cgr"])
    p.load(YAW).load(RF_Y0).emit("sub").push(1023).emit("and", "dup").store(RF_D)   # (since its way was last set:
    p.load(YAW).store(RF_Y0)                                                         # held frames' turns too)
    p.emit(f"jz {rf_}")                            # (no turn: the roll's way untouched)
    sin_of(p, 256, cell=RF_D); p.store(RF_C)
    sin_of(p, 0, cell=RF_D); p.store(RF_S)
    p.load(F["evx"]).load(RF_C).emit("mulq").load(F["evz"]).load(RF_S).emit("mulq", "sub").store(RF_X)
    p.load(F["evz"]).load(RF_C).emit("mulq").load(F["evx"]).load(RF_S).emit("mulq", "add").store(F["evz"])
    p.load(RF_X).store(F["evx"])
    p.mark(rf_)
pf_ = p.label("pkflipthrow")
p.load(PARK_FLP).emit(f"jz {pf_}_wt" if WALLJ else f"jz {pf_}")
p.load(F["py"]).emit(f"jz {pf_}")
park_flip_pad(p, pf_)
if FLIPCTL:                                        # (K18/K19: the sides turn him in the flip itself, sharper)
    if FILM:
        p.load(OLDF).emit(f"jz {pf_}_ft", f"jmp {pf_}_fv")
        p.mark(f"{pf_}_ft")
    park_turn(False)
    p.set(PARK_TOK, 1)
    p.load(YAW).push(1023).emit("and", "dup").store(YAW)
    p.store(F["cgr"])
    p.mark(f"{pf_}_fv")
sin_of(p)
p.load(F["spd"]).emit("mulq").push(0).emit("swap", "sub").store(F["evx"])
sin_of(p, 256)
p.load(F["spd"]).emit("mulq").store(F["evz"])
if WALLJ:                                          # (K19: a wall jump's throw turns as the flip does; its way with him)
    p.emit(f"jmp {pf_}")
    p.mark(f"{pf_}_wt")
    if FILM:
        p.load(OLDF).emit(f"jz {pf_}_wn", f"jmp {pf_}")
        p.mark(f"{pf_}_wn")
    p.load(F["py"]).emit(f"jz {pf_}")
    p.load(F["flipu"]).emit(f"jz {pf_}")
    p.load(F["sty"]).push(1).emit("eq", f"jz {pf_}")
    p.load(YAW).store(WT_Y0)
    park_turn(False)
    p.set(PARK_TOK, 1)
    p.load(YAW).push(1023).emit("and", "dup").store(YAW)
    p.store(F["cgr"])
    p.load(YAW).load(WT_Y0).emit("sub").push(1023).emit("and").store(WT_D)
    sin_of(p, 256, cell=WT_D); p.store(WT_C)
    sin_of(p, 0, cell=WT_D); p.store(WT_S)
    p.load(F["evx"]).load(WT_C).emit("mulq").load(F["evz"]).load(WT_S).emit("mulq", "sub").store(WT_X)
    p.load(F["evz"]).load(WT_C).emit("mulq").load(F["evx"]).load(WT_S).emit("mulq", "add").store(F["evz"])
    p.load(WT_X).store(F["evx"])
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
if MARKTRUE:
    p.set(AX_MKB, 0)                                 # (MARKTRUE: set below, the frame the air brake is on)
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
if not RUNTGT:                                   # (K9: locked in the run, his steering is still the free run's)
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
if SLIDEAIR:                                       # (K21: off the floor, it is over)
    if FILM:
        p.load(OLDF).emit(f"jz {sd_}_af", f"jmp {sd_}_ag")
        p.mark(f"{sd_}_af")
    p.load(F["py"]).emit(f"jz {sd_}_ag")
    p.set(SLT, 0).set(SLF, 0).emit(f"jmp {sd_}_no")
    p.mark(f"{sd_}_ag")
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
if ORIENT:
    p.emit(f"call {L_ORIENT}")                     # (K22: the slide goes at a body)
p.set(SLT, SLIDE_MAX).set(SLF, 0)
p.set(PARK_SPQ, PARK_SLIDE_N).set(F["con"], 0)
if LANCESTAKE:                                     # (the lance's burst: what it struck is not struck again, but carried)
    p.load(AX_LSK).emit(f"jz {sd_}_yc", f"jmp {sd_}_ky")
    p.mark(f"{sd_}_yc")
p.set(YCON, 0)
if LANCESTAKE:
    p.mark(f"{sd_}_ky")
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
if FLIPCTL:                                                # (K18: in the flip the sides turn him, as in the jump)
    if FILM:
        p.load(OLDF).emit(f"jz {fn_}_fc", f"jmp {ev}_tr")
        p.mark(f"{fn_}_fc")
    park_turn(False)
    p.set(PARK_TOK, 1)
    p.load(YAW).push(1023).emit("and", "dup").store(YAW)
    p.store(F["cgr"])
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
if AIRSIDE:
    p.mark(f"{ev}_dr")                               # (AIRSIDE: a side alone in the air comes in here)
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
if AIRSIDE:
    # AIRSIDE (the player: "i like them all"): Left or Right held without Up -- and without Down -- DRIVES in the air,
    # as Up+side does; only nothing held, or Down, is P59's "let go" and brakes. (The turn is the steer's, above.)
    xs_ = p.label("airside")
    if FILM:
        p.load(OLDF).emit(f"jz {xs_}_nf", f"jmp {xs_}")
        p.mark(f"{xs_}_nf")
    held(spec.PAD_LEFT | spec.PAD_RIGHT)
    p.emit(f"jz {xs_}")
    held(spec.PAD_DOWN)
    p.emit(f"jz {ev}_dr")
    p.mark(xs_)
if MARKTRUE:
    p.set(AX_MKB, 1)                                 # (the walked arc brakes with him)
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
if WALKBLOW:
    # K1 (TND-INCARNATION; his tape of 2026-12-07: 93 times he threw a blow in the tank while moving, and his ground
    # fell from 4.5 units a second to 0.45 -- the walk is not a velocity, and a swing drops it). The walk he had when
    # a FIST starts (not the gun: its aim is its own) goes into his velocity once, along his steering, and the tank's
    # friction spends it: a step into the blow. The blow's own lunge is added as it was. TND_WALKBLOW=1; unset, as it was.
    p.load(ANIM).push(2).emit("eq").load(F["sty"]).push(0).emit("eq", "and")
    p.load(F["mv"]).push(MOVE["gun"]).emit("lt", "and", f"jz {ws_}_k")
    sin_of(p)
    p.load(WSPD).emit("mulq").push(WALKBLOW_K).emit("mulq").load(F["vx"]).emit("swap", "sub").store(F["vx"])
    sin_of(p, 256)
    p.load(WSPD).emit("mulq").push(WALKBLOW_K).emit("mulq").load(F["vz"]).emit("add").store(F["vz"])
    p.mark(f"{ws_}_k")
if RUNOUT:
    # K7 (above): the first fist swing in the tank within RUNBOX_N frames of the run takes the run's last ground,
    # fading: v += run x frames-left / N, once (RO_T spent)
    rq_ = p.label("runoutq")
    p.load(RO_T).emit(f"jz {rq_}")
    p.load(ANIM).push(2).emit("eq").load(F["sty"]).push(0).emit("eq", "and")
    p.load(F["mv"]).push(MOVE["gun"]).emit("lt", "and", f"jz {rq_}")
    for v_, r_ in ((F["vx"], RB_X), (F["vz"], RB_Z)):
        p.load(r_).load(RO_T).push(ONE // RUNBOX_N).emit("mul", "mulq").load(v_).emit("add").store(v_)
    p.set(RO_T, 0)
    p.mark(rq_)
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
if RECOVER:
    # K2 (TND-INCARNATION 4: "Recovery is where the player directs what remains of the previous action ... Use movement
    # intent during an existing recovery to select physically feasible outcomes, only where it does not conflict with
    # an established input"). OBSERVED in this code: through a swing's frames the pad does nothing to his feet -- the
    # tank's walk is dropped and it does not turn, the boxer's step is not run -- it is read only when the NEXT blow
    # starts (its way) and when the swing is over (the walk, the turn, the step). So in a FIST's recovery (its live
    # frames over, the swing not), on the ground, in the tank or the boxer, R not held: the pad held THE BLOW'S WAY
    # (within RECOVER_ARC of punch_to, read from his steering as the blow's own way was) is the FOLLOW-THROUGH -- what
    # he still has of the lunge and the step is kept (TND_RECOVER_FT a frame); held AGAINST it, the PLANT -- he stops
    # where he is (TND_RECOVER_PL); no pad or across it, the swing's friction as it was. Not the gun, not the stomp.
    # The cell `recover` says which this frame: 0 as it was, 1 followed, 2 planted. TND_RECOVER=1; unset, as it was.
    RCVD = cart.var("recover")
    rc_ = p.label("recover")
    p.set(RCVD, 0)
    p.load(ANIM).push(2).emit("eq", f"jz {rc_}")                # (six instructions on a frame that is not a swing's)
    held(15)
    p.emit(f"jz {rc_}")
    p.load(F["mv"]).push(MOVE["gun"]).emit("lt")
    p.load(F["sty"]).push(1).emit("and").load(F["py"]).emit("or").load(F["evf"]).emit("or")
    p.load(LOCK).emit("or").load(PLANT).emit("or").load(YGND).emit("or").push(0).emit("eq", "and", f"jz {rc_}")
    p.load(AF)
    row(PMT, F["mv"], "endact")
    p.emit("lt", f"jz {rc_}_r", f"jmp {rc_}")
    p.mark(f"{rc_}_r")
    p.push(int(OCTANT)).emit("load 1").push(15).emit("and", "add", "loadi")
    p.load(YAW).emit("add").load(PIVT).emit("sub").push(RECOVER_ARC).emit("add").push(1023).emit("and")
    p.emit("dup").push(2 * RECOVER_ARC + 1).emit("lt", f"jz {rc_}_a")
    p.emit("drop").set(RCVD, 1).push(RECOVER_FT).store(W["dg"]).emit(f"jmp {rc_}")
    p.mark(f"{rc_}_a")
    p.push(512).emit("add").push(1023).emit("and").push(2 * RECOVER_ARC + 1).emit("lt", f"jz {rc_}")
    p.set(RCVD, 2).push(RECOVER_PL).store(W["dg"])
    p.mark(rc_)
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
if AIRHANG:
    # AIRHANG (above): the run's own jump, flip and handspring -- not the dives, the lance, the long jump -- hang at the top
    hg_ = p.label("airhang")
    p.set(AX_HG, 0)
    if FILM:
        p.load(OLDF).emit(f"jz {hg_}_nf", f"jmp {hg_}")
        p.mark(f"{hg_}_nf")
    p.load(F["sty"]).push(1).emit("eq", f"jz {hg_}")
    p.load(LJMP).load(YLN).emit("or").load(YDV).emit("or", f"jz {hg_}_on", f"jmp {hg_}")
    p.mark(f"{hg_}_on")
    p.set(AX_HG, 1)
    p.mark(hg_)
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
if FLIPCTL:
    flip_firm(p, W["k"])
if AIRHANG:
    hang_pull(p, F["pvy"], W["k"])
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
if AIRHANG:
    p.load(GFALL).store(AX_HP)
    if FLIPCTL:
        flip_firm(p, AX_HP)
    hang_pull(p, F["pvy"], AX_HP)
    p.load(F["pvy"]).load(AX_HP).emit("sub").store(F["pvy"])
else:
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
if LANCESTAKE:
    # LANCESTAKE (P84, the player: "go down like the body is a a lance of longinus"; "jump and hit some one from above"):
    # AS IT MEETS THE GROUND THE LANCE IS A BURST round him, as the handspring's is -- a body's 0.75 and LANCE_BURST each
    # way, BURST_N frames -- so what stands under him or beside him is struck; the slide then goes on as it did, and
    # what the burst struck is carried in it (its contacts are kept)
    ls_ = p.label("lancestake")
    if FILM:
        p.load(OLDF).emit(f"jz {ls_}_nf", f"jmp {ls_}")
        p.mark(f"{ls_}_nf")
    p.set(AX_LSK, BURST_N).set(YBX, LANCE_BURST).set(PARK_SPQ, BURST_N).set(F["con"], 0).set(YCON, 0)
    p.mark(ls_)
p.mark(_lr)
p.set(GRISE, JUMP_RISE).set(GFALL, JUMP_FALL).set(JV0, LEAP_TOP).set(LJMP, 0).push32(LEAPK_D).store(LEAPK)
p.set(F["py"], 0).set(F["pvy"], 0).set(F["flipu"], 0)   # (a landing re-arms the flip)
if AIRHANG:
    p.set(AX_HG, 0)
p.load(YAPK).store(YLH).set(YAPK, 0)
# P50: IN THE RUN, A LANDING IS TAKEN: from a flip, going, a ROLL over
# the shoulder that keeps the speed he has; else ABSORBED in the knees.
rl = p.label("runland")
p.load(F["sty"]).push(1).emit("eq", f"jz {rl}")
p.load(RFLIP).emit(f"jz {rl}_ab")
p.push(ROLL_SPD).load(F["spd"]).emit("lt", f"jz {rl}_ab")
p.set(F["evk"], ROLL_K).set(F["evt"], ROLL_F).set(F["evf"], ROLL_F)
if ROLLFLOW:                                          # (K26: the heading the roll's way is taken at)
    p.load(YAW).store(RF_Y0)
# P68: out of the DIVE the roll is taken up a quarter of the way round -- he comes down flat, head first,
# and that is where the roll's turn is a quarter in: its absorb (upright, in the knees) is not his
p.load(PARK_DV).emit(f"jz {rl}_dv")
p.set(F["evf"], ROLL_F - ROLL_F // 4)
p.mark(f"{rl}_dv")
p.load(F["vx"]).store(F["evx"]).load(F["vz"]).store(F["evz"]).set(RLND, 0).emit(f"jmp {rl}")
p.mark(f"{rl}_ab")
p.set(RLND, LAND_RF)
if APEXLAND:                                          # (APEXLAND: a hop dips, a drop sinks and holds)
    ax_ = p.label("apexland")
    p.set(LNDH, 0)
    p.load(OLDF).emit(f"jz {ax_}_nf", f"jmp {ax_}")
    p.mark(f"{ax_}_nf")
    p.load(YLH).push(int(APEX_HOP * ONE)).emit("lt", f"jz {ax_}_d")
    p.set(RLND, 4).emit(f"jmp {ax_}")
    p.mark(f"{ax_}_d")
    p.load(YLH).push(int(APEX_DROP * ONE)).emit("sub").push(3).emit("mul", "shr 16", "maxi 0", f"mini {APEX_HOLD}").store(LNDH)
    p.mark(ax_)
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
if FLIPCTL:                                        # (K18: the mark walks the flip's firmer pull)
    flip_firm(p, PGR)
    flip_firm(p, PGF)
if MARKTRUE:
    p.set(AX_MKS, 0)
p.load(F["py"]).emit(f"jz {lp}_pv")
p.load(F["acmb"]).emit(f"jz {lp}_{'mt' if MARKTRUE else 'o'}", f"jmp {lp}")
if MARKTRUE:
    # MARKTRUE (the player: "i like them all"): THE MARK IS WHERE HIS THUMBS AS THEY ARE PUT HIM. In the run's air the
    # walk brakes as the steer does when the pad does not drive (the steer said so this frame: AX_MKB) -- his pace
    # MARK_BRAKE a step -- and, rising from his first jump with A up, it rises under P61's let-go pull (1.45). The flip's
    # and the aimed fall's pad (P62, P125) are not walked: a new choice, the mark moves with it.
    mt_ = p.label("marktrue")
    p.mark(f"{lp}_mt")
    if FILM:
        p.load(OLDF).emit(f"jz {mt_}_nf", f"jmp {lp}_o")
        p.mark(f"{mt_}_nf")
    p.load(F["sty"]).push(1).emit("eq", f"jz {lp}_o")
    p.load(AX_MKB).store(AX_MKS)
    p.load(F["flipu"]).emit(f"jz {mt_}_t", f"jmp {lp}_o")
    p.mark(f"{mt_}_t")
    held(spec.PAD_A)
    p.emit(f"jz {mt_}_r", f"jmp {lp}_o")
    p.mark(f"{mt_}_r")
    p.load(GRISE).push(int(1.45 * ONE)).emit("mulq").store(PGR).emit(f"jmp {lp}_o")
# P55: ON THE FLOOR, A HELD FOR THE LONG JUMP: where it will land if he lets go now
p.mark(f"{lp}_pv")
p.load(PARK_LJC).emit(f"jz {lp}")
p.load(F["sty"]).push(1).emit("eq", f"jz {lp}")
p.set(PGR, LONG_G).set(PGF, LONG_G)
p.mark(f"{lp}_o")
if ARCSPREAD:                                            # (ARCSPREAD: a walk begun and not done goes on where it stopped)
    p.load(PRN).emit(f"jz {lp}_fresh", f"jmp {lp}_go")
    p.mark(f"{lp}_fresh")
# the step a frame: at the pace he has, and (a flip in the RUN) at the run's own once the flip is over
for k2_, vel_ in ((0, F["vx"]), (1, F["vz"])):
    p.load(vel_).load(W["stop"]).emit("mulq").store(int(PRD) + k2_)
for k2_, plus_, neg_ in ((2, 0, True), (3, 256, False)):
    sin_of(p, plus_)
    p.load(F["spd"]).emit("mulq")
    if neg_:
        p.push(0).emit("swap", "sub")
    p.load(W["stop"]).emit("mulq").store(int(PRD) + k2_)
if MARKTRUE and HIS_TIME:
    # (MARKTRUE: SLOWED, HE GOES FURTHER A FIGHT'S FRAME THAN THE WALK'S STEP -- T3's held frames move him HIS_PACE of
    #  one each, slow-1 of them a fight frame: the step is that much longer, as histime's own rule has it. Measured on
    #  the slowed jump with Up held: the mark 3.6 short at take-off)
    mh_ = p.label("markhis")
    p.load(F["py"]).emit(f"jz {mh_}")
    if FILM:
        p.load(OLDF).emit(f"jz {mh_}_nf", f"jmp {mh_}")
        p.mark(f"{mh_}_nf")
    p.load(SLOWON).emit(f"jz {mh_}")
    p.load(F["sty"]).push(1).emit("eq", f"jz {mh_}")
    p.load(ANIM).push(5).emit("eq", f"jz {mh_}")
    knob(p, "slow").push(1).emit("sub").push(HIS_PACE).emit("mul").push(ONE).emit("add").store(AX_HPC)
    for k2_ in range(4):
        p.load(int(PRD) + k2_).load(AX_HPC).emit("mulq").store(int(PRD) + k2_)
    p.mark(mh_)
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
if ARCSPREAD:                                            # (its steps a frame: ARC_STEPS, then the frame goes on)
    p.load(PRN).push(ARC_STEPS - 1).emit("and", f"jz {lp}")
    p.mark(f"{lp}_go")                                   # (where a walk stopped goes on: this step not yet taken)
if MARKTRUE:
    mb_ = p.label("markbrake")
    p.load(AX_MKS).emit(f"jz {mb_}")
    for k2_ in (2, 3):
        p.load(int(PRD) + k2_).push(MARK_BRAKE).emit("mulq").store(int(PRD) + k2_)
    p.mark(mb_)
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
if AIRHANG:                                        # (AIRHANG: the walked arc hangs at its top as he will)
    p.push(0).load(PRVY).emit("lt", f"jz {lp}_f2")
    p.load(PGR).emit(f"jmp {lp}_g2")
    p.mark(f"{lp}_f2")
    p.load(PGF)
    p.mark(f"{lp}_g2")
    p.store(AX_HP)
    hang_pull(p, PRVY, AX_HP)
    p.load(PRVY).load(AX_HP).emit("sub").store(PRVY)
else:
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
if ARCSPREAD:
    p.set(PRN, 0)                                        # (done: the next frame's walk begins anew)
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
    p.load(KSP).push(1).emit("sub", f"mini {NPOSE['mv_sweep'] - 1}").push(base["mv_sweep"]).emit("add")
    if KICKDIR:                                  # (the flip's way: 0 forward, 1 back, 2 left, 3 right -- four poses each, one after another)
        assert all(NPOSE[k_] == 4 and base[k_] == base["mv_sweep"] + 4 * i_
                   for i_, k_ in enumerate(("mv_sweep", "mv_flashk_back", "mv_dropk_left", "mv_dropk_right")))
        p.load(F["evk"]).emit("mini 3", "shl 2", "add")
    p.store(POSE)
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
if DRAGGONE:                                  # (K4's search: a body the slide finished at the wall was still carried,
    #  and slammed every 24 frames -- the world stopped 7 -- for as long as L was held: one gone is let go)
    p.load(YBR).push(REC_OFF["st"]).emit("add", "loadi", f"jz {dg_}_n")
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
if HIPFIRE:                                       # (HIPFIRE: under his title film as it was; else his air pose plays on)
    p.load(OLDF).emit(f"jz {aq_}")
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
if APEXLAND:                                          # (APEXLAND: the deepest pose -- acro_land 2 -- held LNDH frames)
    p.load(RLND).push(LAND_RF - 1 - 2).emit("eq").push(0).load(LNDH).emit("lt", "and", f"jz {lpo}_dc")
    p.addi(LNDH, -1).emit(f"jmp {lpo}_ps")
    p.mark(f"{lpo}_dc")
p.addi(RLND, -1)
p.load(RLND).emit(f"jz {lpo}_end")
if APEXLAND:
    p.mark(f"{lpo}_ps")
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
if BEATSTEP_GROUND:
    # (the player, 2026-12-07, of the boxer's steps once they were real steps: "do you think the foot snapping is
    # interfering with the strafe?" -- M5 plays the cycle once a beat whatever his pace, so a planted foot agrees
    # with the ground only at his full step; and the cycle is wherever the bar is when he starts.) THE BOXER'S STEPS
    # BY THE GROUND HE COVERS, as before M5; his walk and his guard keep the record's time. TND_BEATSTEP=0.
    p.load(F["ph"]).emit("shr 16").push(15).emit("and")
else:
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
p.push(int(GB_ST)).load(AF).emit("mini 17", "add", "loadi").push(GB_N - SG_N).emit("sub", "maxi 0")
if TANKHOLD:                                       # (TANKHOLD: the boxer's shot two heights below the lock-out -- his
    sh_ = p.label("strafehold")                    #  hand 1.08, not 1.24 and the kick over it: level with the tank's)
    p.load(OLDF).emit(f"jz {sh_}_c", f"jmp {sh_}")
    p.mark(f"{sh_}_c")
    p.emit(f"mini {SG_N - 3}")
    p.mark(sh_)
p.emit("dup").store(SGS).push(16).emit("mul")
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
if RELOADBUF:
    p.set(RB_PEND, 0)                               # (K26: down, a shot pressed into the reload is forgotten)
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
    if not TITLEBLANK:
        p.load(PNEW).load(BHAVE).emit("push 1", "xor", "or", f"jz {re_}_b")
    p.set(BHAVE, 1).load(BBST).push(1).emit("sub").store(BSLOT).load(BBLEN).store(BLEN)
    if TITLEBLANK:                                 # (TITLEBLANK: every run's best floor is the title's; the card only a record's)
        p.load(PNEW).emit(f"jz {re_}_b")
    p.set(BWS, 1)                                  # (B2: and it is owed to the card)
    p.mark(f"{re_}_b")
for o_, c_ in ((3, YBRK), (5, YMCB), (6, YRT)):
    p.load(int(PRC) + o_).load(c_).emit("lt", f"jz {re_}_{o_}")
    p.load(c_).store(int(PRC) + o_)
    p.mark(f"{re_}_{o_}")
p.addi(int(PRC) + 4, 1)
p.load(PRF).push(4).emit("or").store(PRF)
p.mark(re_)
if DEATHANIM:
    da_ = p.label("deathanim")
    p.load(OLDF).emit(f"jz {da_}_go")
    p.load(F["dead"]).push(42).emit("lt", f"jz {da_}")                 # (his film: the plank, as it was recorded)
    p.load(F["dead"]).push(6).emit("mul").store(F["tilt"]).emit(f"jmp {da_}")
    p.mark(f"{da_}_go")
    for e_ in ENEMY:                                   # (the bodies let go and stand in their guard, breathing)
        p.set(int(YACT) + e_["k"], Y_FREE).set(e_["walk"], 0)
        p.load(e_["clk"]).push(1).emit("add", "dup").push(2 * e_["T"]["n"]).emit("lt", f"jz {da_}_w{e_['k']}", f"jmp {da_}_c{e_['k']}")
        p.mark(f"{da_}_w{e_['k']}")
        p.emit("drop").push(0)
        p.mark(f"{da_}_c{e_['k']}")
        p.store(e_["clk"])
    p.mark(da_)
else:
    p.load(F["dead"]).push(42).emit("lt", f"jz {L['dead']}_t")
    p.load(F["dead"]).push(6).emit("mul").store(F["tilt"])    # to ~89 degrees
    p.mark(f"{L['dead']}_t")
p.push(DEATH_LEN + 16 if DEATHANIM else DEATH_BEAT).load(F["dead"]).emit("lt")
fresh(spec.PAD_A)
p.emit("and", f"jz {L['frozen']}")
if NOBLEED:
    p.emit("load 1").store(SPENT)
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
if LASTBLOW:                                     # (feel-1: a beat he died in, or left by the pause, is over)
    RETRY_CELLS += ((LB_T, 0),)
for c, v in RETRY_CELLS:
    p.set(c, v)
p.set(WHOP, -1)
p.set(YFLR, 0)
p.push32(LAB_START[0]).store(PX).push32(LAB_START[1]).store(PZ).set(YAW, LAB_YAW).set(CY, LAB_YAW).set(HEAD, LAB_YAW)
if CITYSEAM:                                     # (the player, of city9: "when I reach the end the city starts back at a
    rt_ = p.label("cityretry")                   #  random arena" -- the retry stood him in the block he was in. Now its
    p.load(CITYF).emit(f"jz {rt_}")              #  first block is asked again: the city's start, the run's cells new)
    p.set(AR_IDX, 0)
    if CITYSAVE:                                 # (CITYSAVE: "when you die you go to the start menu" -- as the pause's QUIT)
        if CITYPAGE:
            p.load(PAGEC).emit(f"jz {rt_}")
        p.set(int(MODE), 0).set(TT, 0).set(CITYF, 0)      # (the city left: the next frame's page is the Forge's, its title)
        if FILM:
            p.set(FLM, 1).push(int(FILM_IMG)).store(FIMG)
        if SONG:
            for c in ("cur", "pos", "pend", "acc", "bib", "phr", "ref", "ret", "j", "last"):
                p.set(SM[c], 0)
    p.mark(rt_)
for k in range(0 if L8 or ARENAS else len(GATES)):    # (P19: and every gate shut again; not in an arena's turned map -- its gates are its own)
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

L_BRDESC = p.label("brdesc") if BRIDGE else None


def desc4():
    """the pose on the stack drawn by both halves: its four offsets in the bank (K26: one routine, for the room)"""
    if BRIDGE:
        p.emit(f"call {L_BRDESC}")
        return
    p.push(SPAN).emit("mul").push(int(BANK)).emit("add")
    for cell_, step_ in ((UPPER + 1, CM_LEN[0]), (UPPER + 3, CM_LEN[1]), (LOWER + 1, CM_LEN[2]), (LOWER + 3, 0)):
        p.emit("dup").store(cell_)
        if step_:
            p.push(step_).emit("add")
    p.emit("drop")


p.mark(L["frozen"])
