# ---- one mover request: the whole posed body ----------------------------------
tp = p.label("tacklepose")
p.load(PASSK).push(2).emit("eq").load(ANIM).push(2).emit("eq", "and", f"jz {tp}")
p.load(AF).emit("shr 2", "dup").push(NPOSE["slide"] - 1).emit("swap", "lt", f"jz {tp}_c")
p.emit("drop").push(NPOSE["slide"] - 1)
p.mark(f"{tp}_c")
p.push(base["slide"]).emit("add").store(POSE)
p.mark(tp)
if TANKHOLD:                                       # (TANKHOLD: the tank's lock-out drawn at the ready)
    th_ = p.label("tankhold")
    p.load(OLDF).emit(f"jz {th_}_nf", f"jmp {th_}")
    p.mark(f"{th_}_nf")
    p.load(F["sty"]).push(1).emit("eq", f"jz {th_}_t", f"jmp {th_}")   # (the tank and the boxer: the player, "same thing for
    p.mark(f"{th_}_t")                                                  #  tank charged shot and the boxer shot and charged shot")
    # (the plain clip's lock-out, frames 5-12 -- his hand 1.33-1.35 -- at its ready frame 4, 1.17; the charged clip's,
    #  frames 8-22 -- 1.21-1.35 -- at its frame 7, 1.13)
    for k_, (from_, to_, at_) in enumerate(((5, 12, 4), (NPOSE["gun"] + 8, NPOSE["gun"] + 22, NPOSE["gun"] + 7))):
        p.load(POSE).push(base["gun"] + from_ - 1).emit("sub", "dup").push(0).emit("swap", "lt").emit("swap").push(to_ - from_ + 2).emit("lt", "and", f"jz {th_}_{k_}")
        p.push(base["gun"] + at_).store(POSE)
        p.mark(f"{th_}_{k_}")
    p.mark(th_)
if DEATHANIM:
    dp_ = p.label("deathpose")
    p.load(F["dead"]).emit(f"jz {dp_}")
    p.load(OLDF).emit(f"jz {dp_}_go", f"jmp {dp_}")
    p.mark(f"{dp_}_go")
    p.load(F["dead"]).push(DEATH_STAG).emit("lt", f"jz {dp_}_f")
    p.load(F["dead"]).push(205).emit("mul", "shr 11", "mini 3").push(base["hurt_hi"]).emit("add").store(POSE).emit(f"jmp {dp_}")
    p.mark(f"{dp_}_f")
    p.load(F["dead"]).push(DEATH_STAG).emit("sub", "shr 3", f"mini {len(DEATH_FOLD) - 1}").push(base["collapse"]).emit("add").store(POSE)
    p.mark(dp_)
p.load(POSE).store(UPOSE)
p.load(POSE)
desc4()
# P43 (the player, of the lab): "The gun needs to be always held in
# ready position if the gun button is held." His body is two halves
# with a pose each: while the gun is up (B down, or just let go) and
# he is not throwing a blow, reeling, down or in a flip, his UPPER
# half is the gun's own ready pose -- over whatever his legs are
# doing: standing, walking, the boxer's steps, the run, the air.
# (The locked run has its own one-handed poses and keeps them.)
gr = p.label("gunready")
if HIPFIRE:                                       # (HIPFIRE: aloft, not the gun's ready over his legs)
    p.load(OLDF).emit(f"jz {gr}_hf", f"jmp {gr}_hg")
    p.mark(f"{gr}_hf")
    p.load(F["py"]).emit(f"jz {gr}_hg", f"jmp {gr}")
    p.mark(f"{gr}_hg")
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
if ARMGUN:
    # K24 (above, at ARMGUN): which arm, his body's turn, and the arm's pose -- before his trig and his hand
    ag_ = p.label("armgun")
    p.set(AG_ON, 0).set(AG_OFF, 0)
    if FILM:
        p.load(OLDF).emit(f"jz {ag_}_nf", f"jmp {ag_}")
        p.mark(f"{ag_}_nf")
    assert base["run_gun_l"] == base["run_gun_r"] + 16 and base["run_gun_f"] == base["run_gun_r"] + 32
    p.load(F["sty"]).push(1).emit("eq", f"jz {ag_}")
    p.load(LOCK).emit(f"jz {ag_}")
    p.load(RSHOT).emit(f"jz {ag_}")
    p.load(LJMP).load(YAIR).emit("or").load(F["evf"]).emit("or", f"jz {ag_}_g", f"jmp {ag_}")   # (on his feet, as P66's)
    p.mark(f"{ag_}_g")
    p.load(ANIM).push(5).emit("eq", f"jz {ag_}")
    p.load(LBRG).load(YAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub").store(AG_K)  # (+: left)
    p.set(AG_ON, 3).set(AG_OFF, 0)                                                                                     # the front
    p.load(AG_K).emit("abs").push(ARM_FRONT).emit("lt", f"jz {ag_}_s", f"jmp {ag_}_t")
    p.mark(f"{ag_}_s")
    p.set(AG_ON, 2).set(AG_OFF, 256)                                                                                   # left
    p.push(0).load(AG_K).emit("lt", f"jz {ag_}_r", f"jmp {ag_}_t")
    p.mark(f"{ag_}_r")
    p.set(AG_ON, 1).push(-256).store(AG_OFF)                                                                           # right
    p.mark(f"{ag_}_t")
    p.load(LBRG).load(AG_OFF).emit("sub").push(1023).emit("and").store(HEAD)                                          # the arm on it
    # the stride's frame: the run's legs' own, else the first
    p.load(POSE).push(base["run"]).emit("sub", "dup").store(AG_K)
    p.push(0).emit("lt", "push 1", "xor").load(AG_K).push(16).emit("lt", "and", f"jz {ag_}_f0")
    p.emit(f"jmp {ag_}_fk")
    p.mark(f"{ag_}_f0")
    p.set(AG_K, 0)
    p.mark(f"{ag_}_fk")
    p.mark(ag_)
ru = p.label("pkupper")
if HIPFIRE:                                       # (HIPFIRE: aloft, his legs' pose whole; the gun at his hip)
    p.load(OLDF).emit(f"jz {ru}_hf", f"jmp {ru}_hg")
    p.mark(f"{ru}_hf")
    p.load(F["py"]).emit(f"jz {ru}_hg", f"jmp {ru}")
    p.mark(f"{ru}_hg")
p.load(LJMP).emit(f"jz {ru}_dv", f"jmp {ru}")
p.mark(f"{ru}_dv")
p.load(F["sty"]).push(1).emit("eq").load(ANIM).push(5).emit("eq", "and", f"jz {ru}")
p.load(YAIR).emit(f"jz {ru}_ya", f"jmp {ru}")
p.mark(f"{ru}_ya")
p.load(F["evf"]).emit(f"jz {ru}_e", f"jmp {ru}")
p.mark(f"{ru}_e")
p.load(RSHOT).emit(f"jz {ru}")
p.push(base["gun"] + 5 + RUN_ARM).load(RSHOT).emit("sub", f"mini {base['gun'] + NPOSE['gun'] - 1}").store(LS0)
if ARMGUN:                                         # (K24: the arm's own clip, at the stride's frame)
    p.load(AG_ON).emit(f"jz {ru}_ag")
    p.load(AG_ON).push(1).emit("sub").push(16).emit("mul").load(AG_K).emit("add").push(base["run_gun_r"]).emit("add").store(LS0)
    p.mark(f"{ru}_ag")
p.load(LS0).store(UPOSE)
p.load(LS0)
p.push(SPAN).emit("mul").push(int(BANK)).emit("add", "dup").store(UPPER + 1).push(CM_LEN[0]).emit("add").store(UPPER + 3)
if ARMWHOLE:                                       # (ARMWHOLE: the arm's clip is a whole body: its legs too)
    p.load(AG_ON).emit(f"jz {ru}")
    p.load(LS0)
    desc4()
p.mark(ru)
# P91 (the player: "make sure it all looks like a single mesh ... the running legs should be the same, and the
# gun holding from when strationary torso"): where his upper half has just been made the gun's over the
# stride, a leap or the landing, he is instead the ONE BODY baked for it (games/tnd/tools/tnd_gunbody.py): the same
# legs, bone for bone, and the two-handed hold at the height of the draw that gun frame is. Both halves, one
# pose: there is no join. (Over any other legs -- standing, the boxer's steps, a dive -- two halves, joined.)
ob = p.label("onebody")
p.load(YGB).store(LS1)                                         # (one body last frame?)
p.set(YGB, 0)
if HIPFIRE:                                       # (HIPFIRE: aloft, no one body's hold, nor its two frames after)
    p.load(OLDF).emit(f"jz {ob}_hf", f"jmp {ob}_hg")
    p.mark(f"{ob}_hf")
    p.load(F["py"]).emit(f"jz {ob}_hg")
    p.set(YGA, 0).emit(f"jmp {ob}")
    p.mark(f"{ob}_hg")
p.load(UPOSE).load(POSE).emit("eq", f"jz {ob}_d", f"jmp {ob}_aw")
p.mark(f"{ob}_d")
p.load(UPOSE).push(base["gun"]).emit("sub").store(LS0)
p.push(-1).load(LS0).emit("lt").load(LS0).push(NPOSE["gun"]).emit("lt", "and", f"jz {ob}")
# YGSFIX (the player, 2026-12-16: "yes" -- found by the pause's audit): P91/P92's draw state is yard_one_body_draw, as
# it was named; with PERC_ON the name YGS was taken again for glass_seen (V1), and from here the gun's hold wrote its
# draw state into the elite's seen and read back what the glass left there. TND_YGSFIX=1: its own cell; unset, as it was.
YGSFIX = os.environ.get("TND_YGSFIX") == "1"
_YGSD = YGS_BODY if YGSFIX else YGS
p.push(int(GB_ST)).load(LS0).emit("add", "loadi").store(_YGSD)
p.set(YGA, 2).emit(f"jmp {ob}_fam")
# (P92, his tape: the gun gone, the hold became the stride's pumping arms in ONE frame, twelve times in seven
# minutes. Two frames of the hold half-taken between them.)
p.mark(f"{ob}_aw")
p.load(YGA).emit(f"jz {ob}")
p.load(LS1).emit(f"jz {ob}_gone")
p.addi(YGA, -1).set(_YGSD, 0).emit(f"jmp {ob}_fam")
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
    p.load(_YGSD).push(n_).emit("mul", "add").push(base[gb_]).emit("add").store(UPOSE)
    p.emit(f"jmp {ob}_set")
    p.mark(f"{ob}_b{k_}")
    p.emit("drop")
    p.mark(f"{ob}_n{k_}")
p.emit(f"jmp {ob}")
p.mark(f"{ob}_set")
p.set(YGB, 1)
p.load(UPOSE)
desc4()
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
p.push(1).load(_YGSD).emit("lt", f"jz {aa}")                                                      # (ready or up)
p.load(WBEND).push(3).emit("mul").push(64).emit("add", "shr 7", "maxi 0", "mini 3").emit("dup").store(YAJ)
p.emit(f"jz {aa}")
p.load(LS1).push(15).emit("and")                                                                 # (its frame)
p.load(YAJ).push(1).emit("sub").push(16).emit("mul", "add")                                      # (locked out, leant)
p.push(base["gl_run"]).emit("add").store(UPOSE)
p.load(YAJ).push(683).emit("mul", "shr 4").store(YAI)
p.load(UPOSE)
desc4()
p.emit(f"jmp {aa}")
p.mark(f"{aa}_g")
p.load(UPOSE).load(POSE).emit("eq", f"jz {aa}")                     # (a whole pose)
p.load(WBEND).push(3).emit("mul").push(64).emit("add", "shr 7", "maxi -3", "mini 3").store(LS0)
if TANKHOLD:                                                       # (TANKHOLD: the tank's and the boxer's aimed shot does
    tl_ = p.label("tanklean")                                      #  not lean up: no lean, the gun's own clip, at the ready)
    p.load(OLDF).emit(f"jz {tl_}_nf", f"jmp {tl_}")
    p.mark(f"{tl_}_nf")
    p.load(F["sty"]).push(1).emit("eq", f"jz {tl_}_t", f"jmp {tl_}")
    p.mark(f"{tl_}_t")
    p.load(LS0).emit("maxi 0").store(LS0)
    p.mark(tl_)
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
p.load(UPOSE)
desc4()
p.mark(aa)
if BRIDGE:
    # K26: THE BRIDGE. Here every overlay has had its say: UPOSE == POSE means both halves are POSE's own, as the
    # frozen block wrote them. A pose he enters from one a bridge was baked for (the clip changed on a tick) arms
    # two frames of it; while armed, a whole body draws the bridge's pose instead (an overlay's frame cancels it).
    # Every frame, tick or held. POSE and UPOSE are only read.
    # (its three cells at the top of the display list's leased tail: placed there, they move no other cell -- a tape's
    #  film and saves meet the same addresses as on the cart without the switch)
    BRG_LAST, BRG_T, BRG_P = (cart.tail_top(Table([0]), "bridge_" + k_) for k_ in ("last", "t", "end"))
    assert NPOSE["br_ds"] == 2 and NPOSE["br_sd"] == 2 * NPOSE["mv_spring"]
    assert NPOSE["br_rl"] == NPOSE["br_rd"] == 2 * NPOSE["run"] == 32
    br_ = p.label("bridge")
    _brs = ((base["acro_long"] + 12, base["mv_spring"], NPOSE["mv_spring"], "br_sd"),   # (to, from, how many, bridges)
            (base["mv_spring"], base["acro_long"] + 12, 1, "br_ds"),
            (base["acro_leap_l"], base["run"], 16, "br_rl"),
            (base["acro_long"] + 1, base["run"], 16, "br_rd"))
    for k_, (to_, lo_, n_, br_s) in enumerate(_brs):
        p.mark(f"{br_}_e{k_}")
        p.load(POSE).push(to_).emit(f"jne {br_}_e{k_ + 1}" if k_ < 3 else f"jne {br_}_d")
        p.push(base[br_s] + 2).load(BRG_LAST).push(lo_).emit("sub").push(n_)
        if k_ < 3:
            p.emit(f"jmp {br_}_tl")
    p.mark(f"{br_}_tl")                                  # (bridges+2, from-lo, n): 0 <= from-lo < n?
    p.emit("over", "swap", f"jnlt {br_}_f")
    p.push(-1).emit("over", f"jnlt {br_}_f")
    p.emit("shl 1", "add").store(BRG_P).set(BRG_T, 2).emit(f"jmp {br_}_d")
    p.mark(f"{br_}_f")
    p.emit("drop", "drop")
    p.mark(f"{br_}_d")
    p.load(POSE).store(BRG_LAST)
    p.load(BRG_T).emit(f"jz {br_}")
    p.load(UPOSE).load(POSE).emit(f"jne {br_}_x")
    p.load(BRG_P).load(BRG_T).emit("sub")
    desc4()
    p.load(BRG_T).push(1).emit("sub").store(BRG_T).emit(f"jmp {br_}")
    p.mark(f"{br_}_x")
    p.set(BRG_T, 0)
    p.mark(br_)
rv_ = p.label("rival")
p.addi(RIV_T, 1).load(RIV_T).push(2 * NPOSE["idle"]).emit("lt", f"jz {rv_}_w", f"jmp {rv_}")
p.mark(f"{rv_}_w")
p.set(RIV_T, 0)
p.mark(rv_)
# ROOM6 (2026-12-11, for THE KINDS -- games/tnd/kinds.py): THE BODIES' POSES THROUGH ONE LOOP, a slot's row of a table
# (row_pose_rows: its record, its walk's first pose, its size's row of clips, its far mesh if it has one and that
# bank's span, start and split, its own bank's, its descriptor). It was seven copies with a size's numbers written
# into each: a slot WAS its size. Now what a slot is, is twelve words of data, and the program is shorter. The same
# poses to the same descriptors; two cells of its own (the slot, its row). TND_ROOM6=1; unset, the copies.
ROOM6 = PALACE and BODY_ROWS and os.environ.get("TND_ROOM6") == "1"
if DL_LEASE < 79:                # (the smaller lease: every word but the dashes is a plate's, or cut)
    assert PALACE and FILM and HUDPL and _hp.HUDSTYLE and TUNEPAUSE and not (LAB and PLATS), "TND_DLLEASE wants the plates' HUD"
if ROOM6:
    assert YARD and PERC_ON and not any(e_.get("rival") for e_ in ENEMY)
    P6W = 12
    P6K, P6R = cart.var("row_pose_k"), cart.var("row_pose_row")
    ROW_POSE = cart.data(Table([w_ for e_ in ENEMY for w_ in (
        int(e_["pos"]), e_["T"]["walk"], int(YCB) + YCBW * Y_TIERS.index(_ytier(e_)),
        *((1, e_["T"]["far"]["span"], e_["T"]["far"]["bank"], e_["T"]["far"]["lv"], e_["far"]) if "far" in e_ else (0, 0, 0, 0, 0)),
        e_["T"]["span"], e_["T"]["bank"], e_["T"]["lv"], e_["desc"])]), "row_pose_rows")
    assert all(int(e_[c_]) == int(e_["pos"]) + REC_OFF[c_] for e_ in ENEMY for c_ in ("ph", "clk", "walk"))
    _p6 = p.label("rowpose")

    def _r6(i_):
        p.load(P6R)
        if i_:
            p.push(i_).emit("add")
        return p.emit("loadi")
    p.set(P6K, 0)
    p.mark(f"{_p6}_l")
    p.push(int(ROW_POSE)).load(P6K).push(P6W).emit("mul", "add").store(P6R)
    _r6(0).push(REC_OFF["clk"]).emit("add", "loadi", "shr 1")
    _r6(0).push(REC_OFF["walk"]).emit("add", "loadi", f"jz {_p6}_g")
    p.emit("drop")
    _r6(0).push(REC_OFF["ph"]).emit("add", "loadi", "shr 16").push(31).emit("and")
    _r6(1).emit("add")
    p.mark(f"{_p6}_g")
    p.load(P6K).store(YK)
    _r6(0).store(YAB)
    _r6(2).store(YCBP)
    p.emit(f"call {L_YPOSE}", "dup").push(0).emit("lt", f"jz {_p6}_q")
    p.emit("drop", f"jmp {_p6}_d")
    p.mark(f"{_p6}_q")
    p.emit("swap", "drop")
    p.mark(f"{_p6}_d")
    _r6(3).emit(f"jz {_p6}_n")
    p.push(int(YFAR)).load(P6K).emit("add", "loadi", f"jz {_p6}_n")
    p.emit("dup")
    _r6(4).emit("mul")
    _r6(5).emit("add", "dup")
    _r6(7).push(1).emit("add", "storei")
    _r6(6).emit("add")
    _r6(7).push(3).emit("add", "storei")
    p.mark(f"{_p6}_n")
    _r6(8).emit("mul")
    _r6(9).emit("add", "dup")
    _r6(11).push(1).emit("add", "storei")
    _r6(10).emit("add")
    _r6(11).push(3).emit("add", "storei")
    p.addi(P6K, 1).load(P6K).push(len(ENEMY)).emit("lt", f"jz {_p6}_e", f"jmp {_p6}_l")
    p.mark(f"{_p6}_e")
for e_ in ([] if ROOM6 else ENEMY):      # each of the crowd: its own place in its size's idle
    en_ = p.label("enemy")
    assert not (PARTS and e_.get("rival")), "TND_PARTS carries no old bank for a rival"
    if e_.get("rival"):                  # (P42: the clone: the player's own idle, through the rival's descriptors)
        p.load(e_["clk"]).emit("shr 1").push(base["idle"]).emit("add")
        yp_ = p.label("ydouble")
        p.load(e_["walk"]).emit(f"jz {yp_}_w")
        p.emit("drop").load(e_["ph"]).emit("shr 16").push(31).emit("and").push(base["walk"]).emit("add")
        p.mark(f"{yp_}_w")
        yard_pose(e_)
        p.push(OSPAN).emit("mul").push(int(OBANK)).emit("add")
        for cell_, step_ in ((int(RDESC) + 1, OCM_LEN[0]), (int(RDESC) + 3, OCM_LEN[1]),
                             (int(RDESC) + 6, OCM_LEN[2]), (int(RDESC) + 8, 0)):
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
        _form_off(e_, F_)
        p.push(F_["span"]).emit("mul").push(F_["bank"]).emit("add")
        if "form" in F_ and DEVIL:
            p.emit("add")
        p.emit("dup").store(e_["far"] + 1).push(F_["lv"]).emit("add").store(e_["far"] + 3)
        if not PERC_ON:
            p.emit(f"jmp {en_}_fr")
        p.mark(f"{en_}_nr")
    _form_off(e_, e_["T"])
    p.push(e_["T"]["span"]).emit("mul").push(e_["T"]["bank"]).emit("add")
    if "form" in e_["T"] and DEVIL:
        p.emit("add")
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
if WALLREACH:                                      # (K25: nothing refused this step -- is a wall within reach?)
    wr_ = p.label("wallreach")
    if FILM:
        p.load(OLDF).emit(f"jz {wr_}_nf", f"jmp {wd_}")
        p.mark(f"{wr_}_nf")
    p.load(WALLT).emit(f"jz {wr_}_t", f"jmp {wd_}")
    p.mark(f"{wr_}_t")
    p.load(F["sty"]).push(1).emit("eq", f"jz {wd_}")
    p.set(WALLA, 0)
    for k_, (pos_, vel_, bit_, sg_) in enumerate(((PX, F["vx"], 1, WSX), (PZ, F["vz"], 2, WSZ))):
        ax_ = f"{wr_}_{k_}"
        for c_ in (WR_P, WR_O):
            p.load(PX).store(int(c_)).load(PZ).store(int(c_) + 1)
        p.load(vel_).emit("abs").push(WALL_REACH_V).emit("swap", "lt", f"jz {ax_}")    # (going that way at all)
        p.push(0).load(vel_).emit("lt", f"jz {ax_}_m")
        p.load(int(WR_P) + k_).push(WALL_REACH).emit("add").store(int(WR_P) + k_).set(sg_, 1).emit(f"jmp {ax_}_k")
        p.mark(f"{ax_}_m")
        p.load(int(WR_P) + k_).push(WALL_REACH).emit("sub").store(int(WR_P) + k_).push(-1).store(sg_)
        p.mark(f"{ax_}_k")
        p.push(int(WR_P) + k_).emit("loadi").store(W["k"])                           # (where the step asked)
        if LAB:
            p.set(ARP, 1)                          # (it is HE who asks: a structure he is above is no wall)
        keep_in_arena(WR_P, int(WR_P) + 1, WR_O, int(WR_O) + 1)
        if LAB:
            p.set(ARP, 0)
        p.load(int(WR_P) + k_).load(W["k"]).emit("eq", f"jz {ax_}_w", f"jmp {ax_}")  # (refused: a wall)
        p.mark(f"{ax_}_w")
        p.load(WALLA).push(bit_).emit("or").store(WALLA).set(WALLT, WJ_COYOTE)
        p.mark(ax_)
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
if ARMGUN:                                         # (K24: the arm's way -- his own when no arm is out)
    p.load(HEAD).load(AG_OFF).emit("add").push(1023).emit("and").store(AG_K)
    sin_of(p, 256, cell=AG_K); p.store(AG_C)
    sin_of(p, cell=AG_K); p.store(AG_S)
# P46: THE AIM. The spot's height on what he has chosen (an enemy's feet
# may be off the floor); the BEND of his waist to it -- with the gun up,
# the slope from his hand to the spot; with his fists, the spot's own
# bend -- eased a quarter of the way a frame; the gun's kick over it.
ab = p.label("aim")
p.push(int(SPOTY)).load(SPOT).emit("add", "loadi").store(TGTY)
p.push(-1).load(TSEL).emit("lt").load(TSEL).push(NE).emit("lt", "and", f"jz {ab}_ne")
if FIT:
    p.load(TGTY)
    fit_val(fit_row(p, TSEL), "zs").emit("mulq").store(TGTY)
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
if ARMWHOLE:                                             # (ARMWHOLE: the arm whole: nothing to join, nothing bent)
    p.load(AG_ON).emit(f"jz {jn}_aw")
    p.set(WBD, 0).emit(f"jmp {jn}")
    p.mark(f"{jn}_aw")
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
if PHAND:                                          # (PHAND: under his title film, as it was)
    p.load(OLDF).emit(f"jz {ab}_pf")
    p.set(LS1, 0).emit(f"jmp {ab}_pg")
    p.mark(f"{ab}_pf")
    p.set(LS1, 1)
    p.mark(f"{ab}_pg")
    if HIPFIRE:
        p.set(PH_HIP, 0)
        p.load(LS1).emit(f"jz {ab}_hn")
        p.load(F["py"]).emit(f"jz {ab}_hn")
        p.load(DRAW).load(MUZT).emit("or", f"jz {ab}_hn")
        p.set(PH_HIP, 1).set(PH_F, 0).emit(f"jmp {ab}_px")
        p.mark(f"{ab}_hn")
if ARMGUN:                                         # (K24: the arm's hand, out to his side or ahead)
    p.load(AG_ON).emit(f"jz {ab}_na")
    if PHAND:
        p.set(PH_F, 2).load(LS1).emit(f"jz {ab}_pz", f"jmp {ab}_px")      # (PHAND: the arm's own pose's hand)
        p.mark(f"{ab}_pz")
    p.load(POSE).push(base["run"]).emit("sub", "dup").push(0).emit("lt", "push 1", "xor", "swap").push(16).emit("lt", "and")
    p.load(POSE).push(base["run"]).emit("sub", "mul")                                       # (the stride's frame, else 0)
    p.load(AG_ON).push(1).emit("sub").push(16).emit("mul", "add").push(RG_HAND0).emit("add")
    p.push(3).emit("mul").push(int(HAND_T)).emit("add").store(LS0).emit(f"jmp {ab}_ag")
    p.mark(f"{ab}_na")
p.load(YGB).emit(f"jz {ab}_ob")
p.load(YAJ).emit(f"jz {ab}_nl")
p.push(HAND_GUNS + GB_N - 1).store(LS0).emit(f"jmp {ab}_ok")
p.mark(f"{ab}_nl")
p.load(_YGSD).push(HAND_GUNS).emit("add").store(LS0).emit(f"jmp {ab}_ok")
p.mark(f"{ab}_ob")
p.load(SSTR).emit(f"jz {ab}_ns")
if PHAND:                                          # (PHAND: the strafe's own step's hand, not their mean)
    p.set(PH_F, 1).load(LS1).emit(f"jz {ab}_sm", f"jmp {ab}_px")
    p.mark(f"{ab}_sm")
p.load(SGS).push(SG_HAND0).emit("add").store(LS0).emit(f"jmp {ab}_ok")
p.mark(f"{ab}_ns")
if PHAND:
    p.push(-1).load(LS0).emit("lt").load(LS0).push(HAND_GUNS).emit("lt", "and", f"jz {ab}_pn", f"jmp {ab}_ok")
    p.mark(f"{ab}_pn")                             # (no hand of its own: the gun out, its pose's own hand)
    p.load(LS1).emit(f"jz {ab}_h")
    p.load(DRAW).load(MUZT).emit("or", f"jz {ab}_h")
    p.set(PH_F, 0)
    p.mark(f"{ab}_px")
    # the word of UPOSE: moved in last frame for PH_P and PH_P + 1; if neither is it (the mover was busy), the
    # hand as it was before (the strafe's mean, the arm's table, or none)
    p.load(UPOSE).load(PH_P).emit("sub", "dup").push(-1).emit("swap", "lt").emit("swap").push(2).emit("lt", "and", f"jz {ab}_pb")
    p.load(UPOSE).load(PH_P).emit("sub")
    if PH_K == 2:
        p.emit("shl 1").load(PH_HIP).emit("add")
    p.push(int(PH_W)).emit("add", "loadi").store(LS2)
    for k_ in range(3):
        p.load(LS2)
        if k_:
            p.emit(f"shr {10 * k_}")
        p.push(1023).emit("and").push(512).emit("xor").push(512).emit("sub", "shl 9")
        p.store(int(PH3) + k_)
    if PH_K == 2:                                  # (the hip: the gun beside the thigh, a little ahead)
        for k_, o_ in enumerate(HIP_OUT):
            if o_:
                p.load(int(PH3) + k_).load(PH_HIP).push(int(o_ * ONE)).emit("mul", "add").store(int(PH3) + k_)
    p.push(int(PH3)).store(LS0).emit(f"jmp {ab}_in")
    p.mark(f"{ab}_pb")                             # (the old hands)
    p.load(PH_F).emit(f"jz {ab}_h")
    p.load(PH_F).push(1).emit("eq", f"jz {ab}_pz" if ARMGUN else f"jz {ab}_h")
    p.emit(f"jmp {ab}_sm")
else:
    p.push(-1).load(LS0).emit("lt").load(LS0).push(HAND_GUNS).emit("lt", "and", f"jz {ab}_h")
p.mark(f"{ab}_ok")
p.load(LS0).push(3).emit("mul").push(int(HAND_T)).emit("add").store(LS0)
p.push(HAND_OUT).load(LS0).push(2).emit("add", "loadi", "lt", f"jz {ab}_h")
if ARMGUN:
    p.mark(f"{ab}_ag")
if PHAND:
    p.mark(f"{ab}_in")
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
if TGTLAND:
    # (...and planted on his target -- R alone -- with it within TGT_REACH of him, the blow's point is ON it: a
    #  targeted blow lands, as the haymaker's and the gun's already did in targeting, "it needs to hit the target
    #  every time")
    tl_ = p.label("tgtland")
    p.load(PLANT).emit(f"jz {tl_}")
    p.push(-1).load(TSEL).emit("lt").load(TSEL).push(NE).emit("lt", "and", f"jz {tl_}")
    p.push(int(TD)).load(TSEL).emit("add", "loadi").push(TGT_REACH2).emit("lt", f"jz {tl_}")
    p.push(int(TPX)).load(TSEL).emit("add", "loadi").store(F["fx"])
    p.push(int(TPZ)).load(TSEL).emit("add", "loadi").store(F["fz"])
    p.mark(tl_)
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
    if FIT:
        p.load(LS2)
        fit_val(fit_row(p, ER_K), "zn").emit("mulq").store(LS2)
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
    if TYRANT:                                 # (K6: the run's body blows strike the anchor and he stands)
        _anchored(p, ER_K, f"{fn_}_tk")
    r_set(p, "st", 2)
    r_set(p, "t", 0)
    p.mark(f"{fn_}_tk")
    p.load(ER_K).store(HK).load(F["mv"]).store(HM)
    p.load(PASSK).emit(f"jz {fn_}_np")
    p.load(PASSK).push(HM_STUN - 1).emit("add").store(HM)
    p.load(PASSK).push(2).emit("eq", f"jz {fn_}_np")
    if TYRANT:                                 # (K6: nor the tackle -- he is stopped against him, as against any)
        _anchored(p, ER_K, f"{fn_}_ta")
    r_set(p, "st", 2)
    r_set(p, "t", 0)
    if TYRANT:
        p.mark(f"{fn_}_ta")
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
    if FIT:
        fit_val(p.load(LS2).push(e_["k"]), "zn").emit("mulq").store(LS2)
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

if RUNLEAD or PATHMARK:
    # K12, K13 (above, at RUNLEAD): his turn a frame and his ground a frame, as the glass sees them, eased a quarter a frame
    rl_ = p.label("runlead")
    p.load(YAW).load(RL_PY).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    if WALLJ:                                          # (K19: a step past any turn's -- a wall's mirror -- is not a turn)
        p.emit("dup", "abs").push(RUNLEAD_JUMP).emit("lt", f"jz {rl_}_j")
        p.emit("drop").push(0)
        p.mark(f"{rl_}_j")
    p.emit("shl 8").load(RL_W).emit("sub", "shr 2").load(RL_W).emit("add").store(RL_W)        # (256ths of a yaw unit)
    p.load(YAW).store(RL_PY)
    for prev_, now_, d_ in ((RL_PX, PX, RL_DX), (RL_PZ, PZ, RL_DZ)):
        p.load(now_).load(prev_).emit("sub").load(d_).emit("sub", "shr 2").load(d_).emit("add").store(d_)
        p.load(now_).store(prev_)
    p.load(F["sty"]).push(1).emit("eq", f"jz {rl_}_x")
    p.emit(f"jmp {rl_}_l")
    p.mark(f"{rl_}_x")
    p.set(RL_W, 0)                                     # (out of the run: nothing to lead)
    p.mark(f"{rl_}_l")
    if RUNLEAD:                                        # (K14: the lead, damped -- 256ths of a yaw unit)
        p.load(RL_W).push(RUNLEAD_K).emit("mul", "shr 8", f"maxi {-RUNLEAD_MAX}", f"mini {RUNLEAD_MAX}", "shl 8")
        p.load(RL_L).emit("sub")
        p.emit(f"shr {RUNLEAD_EASE.bit_length() - 1}")
        p.load(RL_L).emit("add").store(RL_L)
    p.mark(rl_)
if PATHMARK:
    pm_ = p.label("pathmark")
    p.set(PM_ON, 0)
    if FILM:
        p.load(OLDF).emit(f"jz {pm_}_nf", f"jmp {pm_}")
        p.mark(f"{pm_}_nf")
    p.load(F["sty"]).push(1).emit("eq", f"jz {pm_}")
    p.load(F["py"]).emit(f"jz {pm_}_g", f"jmp {pm_}")
    p.mark(f"{pm_}_g")
    p.load(RL_DX).emit("abs").load(RL_DZ).emit("abs").emit("add").push(int(0.03 * ONE)).emit("swap", "lt", f"jz {pm_}")   # (moving)
    p.load(RL_W).push(PATH_STEP).emit("mul", "shr 8").push(1023).emit("and").store(PM_A)   # a step's turn
    sin_of(p, 256, cell=PM_A); p.store(PM_C)
    sin_of(p, 0, cell=PM_A); p.store(PM_S)
    p.load(RL_DX).push(PATH_STEP).emit("mul").store(PM_QX).load(RL_DZ).push(PATH_STEP).emit("mul").store(PM_QZ)
    p.load(PX).store(PM_X).load(PZ).store(PM_Z).set(PM_I, PATH_N)
    p.mark(f"{pm_}_l")
    p.load(PM_QX).load(PM_C).emit("mulq").load(PM_QZ).load(PM_S).emit("mulq", "sub").store(PM_T)      # turned a step
    p.load(PM_QZ).load(PM_C).emit("mulq").load(PM_QX).load(PM_S).emit("mulq", "add").store(PM_QZ)
    p.load(PM_T).store(PM_QX)
    p.load(PM_X).load(PM_QX).emit("add").store(PM_X).load(PM_Z).load(PM_QZ).emit("add").store(PM_Z)
    p.addi(PM_I, -1).load(PM_I).emit(f"jz {pm_}_e", f"jmp {pm_}_l")
    p.mark(f"{pm_}_e")
    p.load(PGH).push(int(0.05 * ONE)).emit("add").store(PM_Y).set(PM_ON, 1)
    p.mark(pm_)
if GUNFACE and not ARMGUN:
    # K23 (above, at GUNFACE): every frame of glass, after the held frame's turn, before he is drawn
    gf2_ = p.label("gunface")
    if FILM:
        p.load(OLDF).emit(f"jz {gf2_}_nf", f"jmp {gf2_}")
        p.mark(f"{gf2_}_nf")
    p.load(F["sty"]).push(1).emit("eq", f"jz {gf2_}")
    p.load(LOCK).emit(f"jz {gf2_}")
    p.load(RSHOT).emit(f"jz {gf2_}")
    p.load(LBRG).push(1023).emit("and").store(HEAD)
    p.mark(gf2_)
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
# RUNASTANK (the player, 2026-12-09, on its first tape: "when targeting the camera has to be so i can see both the player
# and target"): R locks in the run without slowing time now, and the lenses that frame him and the body he locked were
# all asked "slowed?" (K10, K15, the run's eye). They are asked LENSLOW: slowed, or locked in the run.
_LS = SLOWON
if RUNASTANK:
    LENSLOW = cart.var("lens_slow")
    _LS = LENSLOW
    ls_ = p.label("lensslow")
    p.load(SLOWON).store(LENSLOW)
    p.load(OLDF).emit(f"jz {ls_}_nf", f"jmp {ls_}")
    p.mark(f"{ls_}_nf")
    p.load(F["sty"]).push(1).emit("eq").load(LOCK).emit("and").load(LENSLOW).emit("or").store(LENSLOW)
    p.mark(ls_)
if PROWLCAM:                                       # (K15: locked, slowed, in the run: the line to the body)
    p.set(RE_PR, 0)
    po_ = p.label("prowlyaw")
    p.load(_LS).emit(f"jz {po_}")
    p.load(LOCK).emit(f"jz {po_}")
    p.load(F["sty"]).push(1).emit("eq", f"jz {po_}")
    p.set(RE_PR, 1)
    p.mark(po_)
if RUNLEAD:                                        # (K12: in the run the line leads into his turn)
    rd_ = p.label("runleadyaw")
    p.load(F["sty"]).push(1).emit("eq", f"jz {rd_}")
    p.load(RL_L).emit("shr 8")
    p.load(YAW).emit("add").push(1023).emit("and").store(W["oy"])
    p.mark(rd_)
if PROWLCAM:
    p.load(RE_PR).emit(f"jz {po_}_o")
    p.load(LBRG).store(W["oy"])
    p.mark(f"{po_}_o")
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
if PROWLCAM:                                       # (K15: the lock-on lens comes round slower)
    p.load(RE_PR).emit(f"jz {yk_}_pr")
    p.emit(f"maxi {-PROWL_TURN}", f"mini {PROWL_TURN}")
    p.mark(f"{yk_}_pr")
p.load(WJN).emit(f"jz {yk_}")
p.load(F["py"]).emit(f"jz {yk_}")
if WALLJ:                                          # (K19: in the throw's air it comes round slowly, not held)
    if FILM:
        p.load(OLDF).emit(f"jz {yk_}_wl")
        p.emit("drop").push(0).emit(f"jmp {tr_}_a")
        p.mark(f"{yk_}_wl")
    p.emit(f"maxi {-WALLCAM_TURN}", f"mini {WALLCAM_TURN}", f"jmp {tr_}_a")
else:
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
p.load(_LS).emit("dup").store(W["k"])
p.emit(f"jz {fo_}")
knob(p, "fcam").store(W["dmg"]).push(int(FOCUS_SH * ONE)).store(W["stop"])
if PROWLCAM:                                       # (K10: locked in the run -- only K9 locks there -- it stands out)
    p.load(LOCK).emit(f"jz {fo_}")
    p.load(F["sty"]).push(1).emit("eq", f"jz {fo_}")
    p.push(int(PROWL_D * ONE)).store(W["dmg"]).push(int(PROWL_SH * ONE)).store(W["stop"])
p.mark(fo_)
if FREECAM:                                        # (K17: slowed, unlocked, in the run: back by his pace)
    fk_ = p.label("freecam")
    p.load(SLOWON).emit(f"jz {fk_}")
    p.load(F["sty"]).push(1).emit("eq", f"jz {fk_}")
    p.load(LOCK).emit(f"jz {fk_}_u", f"jmp {fk_}")
    p.mark(f"{fk_}_u")
    p.load(F["spd"]).emit("abs").push(PARK_INVTOP).emit("mulq", "shr 4", "maxi 0", "mini 4096", "shl 4")
    p.push(int(FREECAM_D * ONE)).emit("mulq").load(W["dmg"]).emit("add").store(W["dmg"])
    p.mark(fk_)
if RUNLEAD:                                        # (K12: and stands back as the turn tightens -- not locked: that lens is out)
    rb2_ = p.label("runleadback")
    p.load(F["sty"]).push(1).emit("eq", f"jz {rb2_}")
    p.load(LOCK).emit(f"jz {rb2_}_u", f"jmp {rb2_}")
    p.mark(f"{rb2_}_u")
    p.load(RL_L).emit("abs", "shr 4").push(RUNLEAD_BACK).emit("mul", "shr 4", f"mini {int(RUNLEAD_BACK_MAX * ONE) >> 4}", "shl 4")
    p.load(W["dmg"]).emit("add").store(W["dmg"])
    p.mark(rb2_)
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
if AIRCAM:
    # (AIRCAM: slowed in the run's air -- the focus lens's frame before -- the pitch is the one whose line meets the
    #  point it looks at, ON the floor, not halfway to his chest: it looks down at where he comes down. P51's cap and
    #  its easing, below, as they were)
    lc_ = p.label("aircampitch")
    p.load(AX_CON).emit(f"jz {lc_}_n")
    _angle_to(AX_CX, AX_CZ, (f"load {int(LNDY)}",))
    p.emit(f"jmp {lc_}")
    p.mark(f"{lc_}_n")
_angle_to(LNDX, LNDZ, (f"load {int(LNDY)}",))
_angle_to(PX, PZ, (f"load {int(F['py'])}", f"load {int(PGH)}", "add", f"push {int(0.9 * ONE)}", "add"))
p.emit("add", "shr 1")
if AIRCAM:
    p.mark(lc_)
p.load(CAMP).emit("sub")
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
if AIRCAM:
    # AIRCAM (the player, of the run's air: "what about the camera? most air play does happen with slow mo since its too
    # fast when not"): SLOWED, IN THE RUN'S AIR, THE FOCUS LENS LOOKS WHERE HE WILL COME DOWN -- at the yellow mark, or,
    # a body standing within AIRCAM_R of it, at the middle of the two -- not a blow's reach ahead at his chest. Its place
    # is P31's (in close, over his shoulder); the point it looks at eases a quarter of the way a frame as the blow's did,
    # and the lens's own springs (P64's turn, the seam) carry it: no cut. Not locked (that lens has its work); not under
    # his title film (the glass is an input to the fight).
    ac_ = p.label("aircam")
    p.set(AX_CON, 0)
    if FILM:
        p.load(OLDF).emit(f"jz {ac_}_nf", f"jmp {ac_}")
        p.mark(f"{ac_}_nf")
    p.load(SLOWON).emit(f"jz {ac_}")
    p.load(F["sty"]).push(1).emit("eq", f"jz {ac_}")
    p.load(F["py"]).emit(f"jz {ac_}")
    p.load(LNDON).emit(f"jz {ac_}")
    p.load(LOCK).emit(f"jz {ac_}_u", f"jmp {ac_}")
    p.mark(f"{ac_}_u")
    p.set(AX_CON, 1)
    p.load(LNDX).store(AX_CX).load(LNDZ).store(AX_CZ)
    p.push32(AIRCAM_R2).store(AX_ND).emit(f"call {L_NEARMARK}")
    p.push(-1).load(AX_NT).emit("lt", f"jz {ac_}")
    for c_, n_, m_ in ((AX_CX, AX_NX, LNDX), (AX_CZ, AX_NZ, LNDZ)):
        p.load(n_).load(m_).emit("sub").push(ONE // 2).emit("mulq").load(m_).emit("add").store(c_)
    p.mark(ac_)
if RUNEYES:
    # K8: the body the run's eye looks at (above, at RUNEYE); K9: the lock's, and no other
    re_ = p.label("runeye")
    p.set(RE_ON, 0)
    if FILM:
        p.load(OLDF).emit(f"jz {re_}_nf", f"jmp {re_}_off")
        p.mark(f"{re_}_nf")
    p.load(_LS).emit(f"jz {re_}_off")
    p.load(PARK_RH).emit(f"jz {re_}_off")
    p.load(F["sty"]).push(1).emit("eq", f"jz {re_}_off")
if RUNTGT:
    p.load(LOCK).emit(f"jz {re_}_off")
    p.set(RE_ON, 1).load(TGX).store(RE_X).load(TGZ).store(RE_Z)
    if PROWLCAM:                                   # (K10: the middle of him and it -- K14: at most PROWL_REACH from him)
        p.load(TGX).load(PX).emit("sub", "shr 1").store(RE_HX).load(TGZ).load(PZ).emit("sub", "shr 1").store(RE_HZ)
        p.load(RE_HX).emit("abs").store(RE_AX).load(RE_HZ).emit("abs").store(RE_AZ)
        pw_ = p.label("prowlreach")
        p.load(RE_AX).load(RE_AZ).emit("lt", f"jz {pw_}_xz")             # |hx| < |hz|: max hz, min hx
        p.load(RE_AX).push(int(0.41 * ONE)).emit("mulq").load(RE_AZ).emit("add", f"jmp {pw_}_n")
        p.mark(f"{pw_}_xz")
        p.load(RE_AZ).push(int(0.41 * ONE)).emit("mulq").load(RE_AX).emit("add")
        p.mark(f"{pw_}_n")
        p.emit("dup").store(RE_N).push32(int(PROWL_REACH * ONE)).emit("swap", "lt", f"jz {pw_}")   # (reach < |h|)
        p.push32(int(PROWL_REACH * ONE)).store(DVR).load(RE_N).store(DVD).emit(f"call {L_QDIV}")
        p.load(RE_HX).load(DVQ).emit("mulq").store(RE_HX).load(RE_HZ).load(DVQ).emit("mulq").store(RE_HZ)
        p.mark(pw_)
        p.load(PX).load(RE_HX).emit("add").store(RE_X).load(PZ).load(RE_HZ).emit("add").store(RE_Z)
    p.mark(f"{re_}_off")
    p.mark(re_)
elif RUNEYE:
    p.load(LOCK).emit(f"jz {re_}_u", f"jmp {re_}_off")
    p.mark(f"{re_}_u")
    p.load(RE_T).emit(f"jz {re_}_pick")                              # the one he has: not out?
    p.push(int(YREC) - 1).load(RE_T).emit("add", "loadi").store(RE_R)
    p.load(RE_R).push(REC_OFF["st"]).emit("add", "loadi", f"jz {re_}_lost")
    p.push(0).load(RE_R).push(REC_OFF["hp"]).emit("add", "loadi", "lt", f"jz {re_}_lost", f"jmp {re_}_have")
    p.mark(f"{re_}_lost")
    p.set(RE_T, 0)
    p.mark(f"{re_}_pick")                                            # the nearest drawn, standing, in reach
    p.push32(RUNEYE_R2).store(RE_D).set(RE_K, 0)
    p.mark(f"{re_}_l")
    p.push(int(YSEEN)).load(RE_K).emit("add", "loadi", f"jz {re_}_n")
    p.push(int(YREC)).load(RE_K).emit("add", "loadi").store(RE_R)
    p.load(RE_R).push(REC_OFF["st"]).emit("add", "loadi").push(1).emit("eq", f"jz {re_}_n")
    p.load(RE_R).emit("loadi").load(PX).emit("sub", "dup", "mulq")
    p.load(RE_R).push(1).emit("add", "loadi").load(PZ).emit("sub", "dup", "mulq", "add", "dup")
    p.load(RE_D).emit("lt", f"jz {re_}_nd")
    p.store(RE_D).load(RE_K).push(1).emit("add").store(RE_T).emit(f"jmp {re_}_n")
    p.mark(f"{re_}_nd")
    p.emit("drop")
    p.mark(f"{re_}_n")
    p.addi(RE_K, 1).load(RE_K).push(len(ENEMY)).emit("lt", f"jz {re_}_e", f"jmp {re_}_l")
    p.mark(f"{re_}_e")
    p.load(RE_T).emit(f"jz {re_}")
    p.mark(f"{re_}_have")
    p.set(RE_ON, 1)
    p.push(int(YREC) - 1).load(RE_T).emit("add", "loadi").store(RE_R)
    p.load(RE_R).emit("loadi").store(RE_X).load(RE_R).push(1).emit("add", "loadi").store(RE_Z)
    p.emit(f"jmp {re_}")
    p.mark(f"{re_}_off")
    p.set(RE_T, 0)
    p.mark(re_)
if RUNLEAD:                                        # (K12: slowed in the run, the place it looks at leads with it)
    p.load(HEAD).store(RL_HD)
    rh_ = p.label("runleadhead")
    p.load(F["sty"]).push(1).emit("eq", f"jz {rh_}")
    p.load(RL_L).emit("shr 8")
    p.load(HEAD).emit("add").push(1023).emit("and").store(RL_HD)
    p.mark(rh_)
# the blow's place: a reach ahead of his body, eased (it is where he
# will hit before he has turned to it)
for have, me, plus, neg in ((HX, PX, 0, True), (HZ, PZ, 256, False)):
    if AIRCAM or RUNEYES:
        hv_ = p.label("aircamat")
    if RUNEYES:
        p.load(RE_ON).emit(f"jz {hv_}_e")
        p.load(RE_X if have is HX else RE_Z).emit(f"jmp {hv_}")
        p.mark(f"{hv_}_e")
    if AIRCAM:
        p.load(AX_CON).emit(f"jz {hv_}_r")
        p.load(AX_CX if have is HX else AX_CZ).emit(f"jmp {hv_}")
        p.mark(f"{hv_}_r")
    sin_of(p, plus, cell=RL_HD if RUNLEAD else HEAD)
    p.push(int(FOCUS_REACH * ONE)).emit("mulq")
    if neg:
        p.push(0).emit("swap", "sub")
    p.load(me).emit("add")
    if AIRCAM or RUNEYES:
        p.mark(hv_)
    p.load(have).emit("sub", "shr 2").load(have).emit("add").store(have)
p.push(64).load(FOCB).emit("lt", f"jz {lk2}_f")
p.load(HX).load(spec.CAM_X).emit("sub").store(W["qx"])
p.load(HZ).load(spec.CAM_Z).emit("sub").store(W["qz"])
p.emit(f"call {L_YAW}")
p.load(F["brg"]).load(spec.CAM_YAW).emit("sub").push(512).emit("add")
p.push(1023).emit("and").push(512).emit("sub")           # the gap, -512..511
p.load(FOCB).emit("mul", "shr 16")
p.load(spec.CAM_YAW).emit("add").push(1023).emit("and").store(spec.CAM_YAW)
if AIRCAM:                                         # (AIRCAM: it stays at the air's height: it looks down at the mark)
    p.load(AX_CON).emit(f"jz {lk2}_dr", f"jmp {lk2}_f")
    p.mark(f"{lk2}_dr")
if PROWLCAM:                                       # (K10: and the prowler's lens at his)
    p.load(RE_ON).emit(f"jz {lk2}_pd", f"jmp {lk2}_f")
    p.mark(f"{lk2}_pd")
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
if WALLJ:                                          # (K19: from a wall kick till WALLCAM_FOR frames down, slowly)
    wl_ = p.label("walllens")
    p.load(WJN).emit(f"jz {wl_}_g")
    p.load(F["py"]).emit(f"jz {wl_}_g")
    p.set(WC_T, WALLCAM_FOR).emit(f"jmp {wl_}_c")
    p.mark(f"{wl_}_g")
    p.load(WC_T).emit(f"jz {wl_}")
    p.addi(WC_T, -1)
    p.mark(f"{wl_}_c")
    if FILM:
        p.load(OLDF).emit(f"jz {wl_}_nf", f"jmp {wl_}")
        p.mark(f"{wl_}_nf")
    p.emit(f"maxi {-WALLCAM_TURN}", f"mini {WALLCAM_TURN}")
    p.mark(wl_)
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
    if LOCKRAMP:
        SM_LW = cart.var("seam_lw")                      # K26: the lock spring's weight, 0..ONE (a cut: where it is)
        p.load(LOCK).emit("shl 16").store(SM_LW)
    p.set(SM_LIVE, 1).emit(f"jmp {sm_}_out")
    p.mark(f"{sm_}_run")

    # (C1, measured 2026-12-06: THE GLASS IS AN INPUT TO THE FIGHT, and a lens that trails changes what they see. Locked,
    #  planted, the body he had chosen sat at the glass's EDGE half the time -- where a body lurks -- and its side was
    #  never taken. So LOCKED the spring is stiff (SEAM_W_LOCK: there in four frames): the framing is the lock's own.)
    SMK, SMC = cart.var("seam_k"), cart.var("seam_c")
    p.push(SK_).store(SMK).push(SC_).store(SMC)
    if LOCKRAMP:
        # K26: in the run, the weight steps toward LOCK each frame (up in LR_IN frames, down in LR_OUT) and the spring's
        # w follows it; at 0 or ONE it is the old soft or stiff spring exactly. Out of the run: the old switch, and the
        # weight kept where LOCK is (so a change of style into the run starts from the spring it had).
        LR_UP, LR_DN = -(-ONE // LR_IN), -(-ONE // LR_OUT)
        lr_ = p.label("lockramp")
        p.load(F["sty"]).push(1).emit("eq", f"jz {lr_}_nr")
        p.load(LOCK).emit(f"jz {lr_}_dn")
        p.push(ONE - LR_UP).load(SM_LW).emit("lt", f"jz {lr_}_up")
        p.push(ONE).store(SM_LW).emit(f"jmp {lr_}_w")
        p.mark(f"{lr_}_up")
        p.load(SM_LW).push(LR_UP).emit("add").store(SM_LW).emit(f"jmp {lr_}_w")
        p.mark(f"{lr_}_dn")
        p.load(SM_LW).push(LR_DN).emit("lt", f"jz {lr_}_dd")
        p.set(SM_LW, 0).emit(f"jmp {lr_}_w")
        p.mark(f"{lr_}_dd")
        p.load(SM_LW).push(LR_DN).emit("sub").store(SM_LW)
        p.mark(f"{lr_}_w")
        p.load(SM_LW).emit(f"jz {sm_}_soft")                          # 0: the soft spring (as set)
        p.load(SM_LW).push(ONE).emit("eq", f"jz {lr_}_mid")
        p.emit(f"jmp {sm_}_stiff")                                    # ONE: the stiff one
        p.mark(f"{lr_}_mid")                                         # between: w = W0 + (W1 - W0) lw, k = w^2, c = 2w
        p.push(int((SEAM_W_LOCK - SEAM_W) * ONE)).load(SM_LW).emit("mulq").push(int(SEAM_W * ONE)).emit("add")
        p.emit("dup", "dup", "mulq").store(SMK).emit("shl 1").store(SMC).emit(f"jmp {sm_}_soft")
        p.mark(f"{lr_}_nr")
        p.load(LOCK).emit("shl 16").store(SM_LW)
    p.load(LOCK).emit(f"jz {sm_}_soft")
    if LOCKRAMP:
        p.mark(f"{sm_}_stiff")
    p.push(int(SEAM_W_LOCK * SEAM_W_LOCK * ONE)).store(SMK).push(int(2 * SEAM_W_LOCK * ONE)).store(SMC)
    p.mark(f"{sm_}_soft")

    def _spring(have, vel, err, acc=False):
        err()                                                      # ( want - have )
        p.load(SMK).emit("mulq").load(vel).load(SMC).emit("mulq", "sub")
        if acc:                                                    # (SEAMACC: the change of speed held, angles x 65,536)
            p.emit("shr 8", f"maxi {-(SEAM_ACC << 8)}", f"mini {SEAM_ACC << 8}", "shl 8")
        p.load(vel).emit("add", "dup").store(vel)
        p.load(have).emit("add")

    for i_ in range(3):
        _spring(SM_O[i_], SM_V[i_], lambda i_=i_: p.load(SM_T[i_]).load(SM_O[i_]).emit("sub"))
        p.store(SM_O[i_])
    # drawn in: never farther out (along the floor) than it is wanted
    p.load(SM_T[0]).emit("dup", "mulq").load(SM_T[2]).emit("dup", "mulq", "add")
    p.load(SM_O[0]).emit("dup", "mulq").load(SM_O[2]).emit("dup", "mulq", "add", "lt", f"jz {sm_}_in")
    if SEAM_IN:
        # LENS L0 (games/tnd/docs/TND-LENS.md; his kinetic session of 2026-12-07, 31 minutes): this snap fired 388
        # times, about 20 a minute -- in 26 of 66 run -> tank changes and 30 of 354 landings -- and 85% of them for a
        # wanted radius less than a tenth of a unit shorter, with no structure drawing the lens in. 93% of each jump
        # was the spring's SIDEWAYS lag thrown away: the whole picture moved up to 90 px in a frame, at exactly the
        # changes the carries say should read as one motion (replayed from frame 78,000 of that tape: 99.9 px at frame
        # 79,809). A first try (the snap only past a quarter-unit pull-in) put the snap off until it was larger: run ->
        # tank turning, 8.2 -> 20.7 px. NOW: when a structure drew the lens in this frame (park_cam_draw under 128) it
        # still goes in at once, whole; otherwise ONLY ITS PART ALONG THE LINE IT LOOKS DOWN comes in -- it is never
        # farther back along that line than wanted, and never moving farther back -- and its sideways lag is the
        # spring's to bring in, like any other change of shot. TND_SEAM_IN=1; unset, as it was.
        SI_U, SI_E = [LS0, LS1], FK["s"]                   # (scratch: each written before it is read, here and after)
        si_ = p.label("seamin")
        p.load(PARK_DRW).push(128).emit("lt", f"jz {si_}_r")
        p.emit(f"jmp {si_}")
        p.mark(f"{si_}_r")
        sin_of(p, cell=spec.CAM_YAW)                       # u = (sin, -cos) of the wanted yaw: from him back along
        p.store(SI_U[0])                                   # the line the lens looks down
        sin_of(p, 256, cell=spec.CAM_YAW)
        p.emit("neg").store(SI_U[1])
        for o_, w_ in ((SM_O, SM_T), (SM_V, None)):        # (have - want) . u: past where it is wanted along the line;
            for j_, i_ in enumerate((0, 2)):               # then v . u: going farther back along it
                p.load(o_[i_])
                if w_ is not None:
                    p.load(w_[i_]).emit("sub")
                p.load(SI_U[j_]).emit("mulq")
                if j_:
                    p.emit("add")
            p.emit("dup").store(SI_E).push(0).emit("swap", "lt", f"jz {si_}_n{len(w_ or ())}")
            for j_, i_ in enumerate((0, 2)):               # take that part away (only that part)
                p.load(o_[i_]).load(SI_E).load(SI_U[j_]).emit("mulq", "sub").store(o_[i_])
            p.mark(f"{si_}_n{len(w_ or ())}")
        p.emit(f"jmp {sm_}_in")
        p.mark(si_)
    for i_ in (0, 2):
        p.load(SM_T[i_]).store(SM_O[i_]).set(SM_V[i_], 0)
    p.mark(f"{sm_}_in")
    for i_, reg_ in enumerate((spec.CAM_YAW, spec.CAM_PITCH)):
        _spring(SM_A[i_], SM_AV[i_], lambda i_=i_, reg_=reg_: (
            p.load(reg_).emit("shl 16").load(SM_A[i_]).emit("sub").push32(AHALF).emit("add").push32(AMOD).emit("and")
            .push32(AHALF).emit("sub")), acc=SEAMACC)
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
if PUSHIN:
    # LENS L4 (games/tnd/docs/TND-LENS.md section 6; THE SET: "a push-in, not a sideways shake"). The shake below moves
    # the lens 0.05 along the WORLD's x, one way then the other, every frame of it: measured, the same jab is a
    # sideways shake of 8.9 px on the glass (87% of its steps reversing) facing +-z, and a mild in-and-out facing +-x.
    # NOW, when the shake has a contact -- the spark (SPK: where the last blow landed, his or theirs, live this frame
    # or earlier in this shake) -- the lens is pushed TOWARD that point along the floor, PUSHIN_A at most, held while
    # more than PUSHIN_N frames of the shake are left and let go evenly over the last PUSHIN_N; the same for every
    # facing, and one effect only (the shake is one counter, which every writer raises, not adds to). Its way is taken
    # while the spark is lit and kept to the shake's end. A shake with no spark (a landing, the gun's kick) is the old
    # one. TND_PUSHIN=1; unset, as it was.
    pi_ = p.label("pushin")
    p.load(F["shake"]).emit(f"jz {pi_}_0", f"jmp {pi_}_on")
    p.mark(f"{pi_}_0")
    p.set(PI_D[0], 0).set(PI_D[1], 0).emit(f"jmp {sk}")
    p.mark(f"{pi_}_on")
    if FILM:                                           # (not under his title film: the glass is an input to the fight)
        p.load(OLDF).emit(f"jz {pi_}_nf", f"jmp {pi_}_old")
        p.mark(f"{pi_}_nf")
    p.load(int(SPK) + 3).emit(f"jz {pi_}_k")
    p.load(int(SPK)).load(spec.CAM_X).emit("sub").store(W["qx"])
    p.load(int(SPK) + 2).load(spec.CAM_Z).emit("sub").store(W["qz"])
    p.load(F["brg"]).store(FK["c"]).emit(f"call {L_YAW}")
    sin_of(p, cell=F["brg"])
    p.emit("neg").store(PI_D[0])                       # (-sin, cos) of the way from the lens to the contact
    sin_of(p, 256, cell=F["brg"])
    p.store(PI_D[1])
    p.load(FK["c"]).store(F["brg"])
    p.mark(f"{pi_}_k")
    p.load(PI_D[0]).load(PI_D[1]).emit("or", f"jz {pi_}_old")
    p.addi(F["shake"], -1)
    for j_, reg_ in enumerate((spec.CAM_X, spec.CAM_Z)):
        p.load(F["shake"]).emit(f"mini {PUSHIN_N}").push(PUSHIN_A // PUSHIN_N).emit("mul").load(PI_D[j_]).emit("mulq")
        p.load(reg_).emit("add").store(reg_)
    p.emit(f"jmp {sk}")
    p.mark(f"{pi_}_old")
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
if TUTORIAL and not TUT_OFF:
    # TUTORIAL: its own lens, set -- side-on to him and the pawn, from where both are in the window (he and it begin at
    # 8.5 and 7.2 on the line, his blows carrying him toward -x)
    if CRUVIEW:
        # (CRUVIEW: the preview's lens -- raised over the circle behind him, looking down on its middle; the machine's
        #  view at half size about the page's window)
        cl_ = p.label("crulens")
        # (from up there the palace's haze hid the far side: half as heavy in the preview, and its own at any other time)
        p.load(MSET).push(1).emit("eq").load(FLM).push(0).emit("eq", "and", "dup").push(CRU_FOG - 9).emit("mul").push(9).emit("add").store(spec.FOG_SHIFT)
        p.emit(f"jz {cl_}")
        _cc = [float(v_) for v_ in os.environ.get("TND_CRUCAM", "12.5,6,0,256,70").split(",")]
        p.push32((int(PAL_MID[0]) + int(_cc[0] * ONE)) & 0xFFFFFFFF).store(spec.CAM_X).push32((int(PAL_MID[1]) + int(_cc[2] * ONE)) & 0xFFFFFFFF).store(spec.CAM_Z)
        p.push32(int(_cc[1] * ONE)).store(spec.CAM_Y).set(spec.CAM_YAW, int(_cc[3]) & 1023).set(spec.CAM_PITCH, int(_cc[4]) & 1023)
        p.push32(spec.view_word(_hp.CW_X0 + 80, _hp.CW_Y0 + 72, 1)).store(spec.CAM_ORTHO)
        p.mark(cl_)
    tl_ = p.label("tutlens")
    if os.environ.get("TND_TUTLENS") == "view":
        # (THE MACHINE'S VIEW, build 116 (FRONTIER 46): the play's own lens, untouched, its picture at half size about the
        #  window's middle. The word every frame: the view in the tutorial, nothing (the whole picture) anywhere else.
        #  On a core before 116 the word means nothing and the whole picture is drawn.)
        p.load(MSET).push(4).emit("eq").load(FLM).push(0).emit("eq", "and")
        p.push32(spec.view_word(_hp.TW_X0 + 80, _hp.TW_Y0 + 72, 1))            # (the glass's middle, at the window's)
        p.emit("mul")
        if CRUVIEW:                                                             # (...or the Crucible's preview, set above)
            p.load(MSET).push(1).emit("eq").load(FLM).push(0).emit("eq", "and").load(spec.CAM_ORTHO).emit("mul", "add")
        p.store(spec.CAM_ORTHO)
        p.emit(f"jmp {tl_}")
    p.load(MSET).push(4).emit("eq").load(FLM).push(0).emit("eq", "and", f"jz {tl_}")
    # (on the middle of him and the pawn -- his blows carry him -- off to the side, the pair in the window's middle)
    # (the player: "why not use the camera from actual gameplay?" ... "we can render into a smaller window?" -- the
    #  machine's projection has one centre and one focal length, so: THE GAMEPLAY LENS, PULLED BACK AND TURNED -- its
    #  place moved out from him along its own line by TUT_PULL (the picture about 1/TUT_PULL the size), its yaw turned
    #  by TUT_TURN so he stands in the window's middle, not the glass's. TRIED, TND_TUTLENS=pull: at twice the distance he
    #  is small and low and the pawn hides behind him -- the picture is not the play's picture made smaller. Left as a
    #  try; the answer is the machine's: a view of its own, exp/viewport.)
    if os.environ.get("TND_TUTLENS") != "pull":       # (the side-on lens, as on the card; "pull": the try below)
        _tc = [float(v_) for v_ in os.environ.get("TND_TUTCAM", "0.0,1.4,6.5,512,8").split(",")]
        p.load(PX).push32(int(_tc[0] * ONE) & 0xFFFFFFFF).emit("add").store(spec.CAM_X)
        p.load(PZ).push32(int(_tc[2] * ONE) & 0xFFFFFFFF).emit("add").store(spec.CAM_Z)
        p.push32(int(_tc[1] * ONE)).store(spec.CAM_Y).set(spec.CAM_YAW, int(_tc[3]) & 1023).set(spec.CAM_PITCH, int(_tc[4]))
    else:
        _pull = float(os.environ.get("TND_TUTPULL", "2.0")); _turn = int(os.environ.get("TND_TUTTURN", "36"))
        for cam_, at_ in ((spec.CAM_X, PX), (spec.CAM_Z, PZ)):
            p.load(cam_).load(at_).emit("sub").push(int(_pull * 256)).emit("mul", "shr 8").load(at_).emit("add").store(cam_)
        p.load(spec.CAM_Y).push(int(_pull * 256)).emit("mul", "shr 8").store(spec.CAM_Y)
        p.load(spec.CAM_YAW).push(_turn & 1023).emit("add").push(1023).emit("and").store(spec.CAM_YAW)
        p.load(spec.CAM_PITCH).push(int(os.environ.get("TND_TUTTILT", "24"))).emit("add").store(spec.CAM_PITCH)   # (he stood low: tipped down)
    p.mark(tl_)
if DEATHANIM:
    # DEATHANIM: the lens comes in low -- a stand of its own (the execution's cells: it is over), begun where the lens is
    dl_ = p.label("deathlens")
    p.load(F["dead"]).emit(f"jz {dl_}")
    p.load(OLDF).emit(f"jz {dl_}_go", f"jmp {dl_}")
    p.mark(f"{dl_}_go")
    p.load(F["dead"]).push(3).emit("lt", f"jz {dl_}_e")
    for c_, r_ in ((ESX, spec.CAM_X), (ESZ, spec.CAM_Z), (ESY, spec.CAM_Y), (ESP, spec.CAM_PITCH)):
        p.load(r_).store(c_)
    p.set(EXW, 0)
    p.mark(f"{dl_}_e")
    # (the first cut came in to 1.2 and tipped to 64 while still high: the top of his head for a second. It stands
    #  DEATH_D off him -- nearer, it backs away; further, it comes in -- sinks to 0.9, its tip 24 -- 40 put him small in the top of the glass)
    for st_, to_ in ((ESX, PX), (ESZ, PZ)):
        p.load(to_).load(st_).emit("sub", "dup", "mulq")
    p.emit("add").push(int(DEATH_D ** 2 * ONE)).emit("swap", "lt", f"jz {dl_}_back")
    for st_, to_ in ((ESX, PX), (ESZ, PZ)):
        p.load(to_).load(st_).emit("sub", "shr 6").load(st_).emit("add").store(st_)
    p.emit(f"jmp {dl_}_h")
    p.mark(f"{dl_}_back")
    for st_, to_ in ((ESX, PX), (ESZ, PZ)):
        p.load(st_).load(to_).emit("sub", "shr 5").load(st_).emit("add").store(st_)
    p.mark(f"{dl_}_h")
    p.push(int(0.9 * ONE)).load(ESY).emit("sub", "shr 4").load(ESY).emit("add").store(ESY)
    p.push(24).load(ESP).emit("sub", "maxi -1", "mini 1").load(ESP).emit("add").store(ESP)
    for cam_, st_ in ((spec.CAM_X, ESX), (spec.CAM_Z, ESZ), (spec.CAM_Y, ESY), (spec.CAM_PITCH, ESP)):
        p.load(st_).store(cam_)
    p.mark(dl_)
sin_of(p, cell=spec.CAM_PITCH)                    # P12: the cull's pitch
p.store(VPS)
sin_of(p, 256, cell=spec.CAM_PITCH)
p.store(VPC)

