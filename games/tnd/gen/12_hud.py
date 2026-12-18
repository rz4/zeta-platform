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
        if _hp.HUDSTYLE:                                                        # (HUDSTYLE: his mark is a plate: no drawn TND)
            _fw = []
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
if not TUNEPAUSE or os.environ.get("TND_KEEPSELECT") == "1":                                   # (TUNEPAUSE: the old tuner's readout -- the pause page names them)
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
    for k_, v_ in (("str", int(STR_PIP)), ("x", PIP_X[i_]), ("y", 49 if os.environ.get("TND_HUDSTYLE") == "1" else 30), ("sc", 3)):
        p.set(TX[k_], v_)
    p.emit(f"call {L_TEXT}")
p.push(int(PIPX_T) - 1).load(CRITM).emit("add", "loadi").store(TX["x"])
p.load(TX["x"]).push(2).emit("add").store(TX["x"])
for k_, v_ in (("str", int(STR_PIP)), ("y", (54 if os.environ.get("TND_HUDSTYLE") == "1" else 35) if HUDPL else 26), ("sc", 2), ("rgb", 0xFFF6E2 if HUDPL else 0xF0F020)):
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
if MAPMODE:
    # THE WAYPOINT (the player, of city32: "an arrow over the player", the old city's): P19's gold triangle at the top
    # of the glass, one of its eight ways -- the mark's bearing against the lens's, clockwise from ahead -- one more
    # triangle of the display list while the lease has room.
    # (after P19's own pointer, which the palace still runs and which writes nothing here now; triangle 0 is the pointer's: each frame its way, or -- no mark, or not the live play -- the table's
    #  ninth, nothing; the count at least one. Nothing else of the palace's play is in the display list.)
    _g, ar_ = p_main, p_main.label("waypoint")
    _g.push(8)
    _g.load(PAGEC).push(2 if FIGHTPAGE else 1).emit("eq", f"jz {ar_}")
    _g.load(CZ_NX).push(4096).emit("and", f"jz {ar_}")
    if SECTORMAP:                                # (the way out of his node, against the lens: the bearing routine's own
        #  sense -- east 0, north (his x falling) 256, west 512, south 768 -- as the old arrow's bearing was)
        _g.load(CZ_NX).emit("shr 27").push(7).emit("and", f"jz {ar_}")
        _g.emit("drop")
        _g.load(CY).load(CZ_NX).emit("shr 27").push(7).emit("and").push(-1).emit("add", "shl 8", "sub").push(64).emit("add").push(1023).emit("and", "shr 7")
    else:
        _g.emit("drop")
        _g.load(CY).load(CZ_NX).emit("shr 13").push(1023).emit("and", "sub").push(64).emit("add").push(1023).emit("and", "shr 7")
    _g.mark(ar_)
    _g.push(spec.DL_STRIDE).emit("mul").push(int(ARROWS)).emit("add")                       # ( its triangle's words )
    for i_ in range(spec.DL_STRIDE):
        _g.emit("dup")
        if i_:
            _g.push(i_).emit("add")
        _g.emit("loadi").store(spec.DL_BASE + 1 + i_)
    _g.emit("drop")
    _g.load(spec.DL_BASE).emit("maxi 1").store(spec.DL_BASE)

if CITYSEAM:
    # THE CITY, SEAMLESS: THE TURN. Another plaza a node nearer than the block's, and both movers free: before the HUD's own moves
    # (that take the mover every frame they can; all the frame painted, it painted in the old frame) everything with a place in the world is moved by the way from the
    # old plaza to the new, and the new one's block comes in -- the same city under him. A fight that was on is not his
    # (its floor given back); nobody of that courtyard is left, nor a piece or a stain of it.
    # (what has a place in the world past this frame: him, where he stood and before it, the lens's eased place and its
    #  last look at him -- a jump in that is a cut to it. Not the lens's registers: this frame's picture is still theirs)
    #  And what is kept of the world about him: the blow's eased place (the lens looks to it), where he will land and the
    #  wall he met, the arc's, an execution's place and a stomp's.
    CITYSEAM_X = [PX, AR["ox"], PRVX, BCX, HX, LNDX, LWX, PRX, EXX, YSX] + ([SM_PX] if SEAM_ON else [])
    CITYSEAM_Z = [PZ, AR["oz"], PRVZ, BCZ, HZ, LNDZ, LWZ, PRZ, EXZ, YSZ] + ([SM_PZ] if SEAM_ON else [])
    if CITYSAVE:
        # (CONTINUE: on the city's first frame with its block in, he is stood at the save point -- every place that moves
        #  with him put there, in this block's terms -- and the turn to that point's block is asked: the turn below
        #  moves it all into the new block's terms, as it moves him at every block he walks into)
        ct_ = p_main.label("continue")
        g_ = p_main
        if CITYPAGE:
            g_.load(PAGEC).emit(f"jz {ct_}")
        g_.load(CITYF).emit(f"jz {ct_}")
        g_.push(CY_BASE - 1).load(AR_IDX).emit("lt", f"jz {ct_}")
        g_.load(AR_IDX).push(CY_BASE + len(CITY2.anchors)).emit("lt", f"jz {ct_}")
        _magic_ok(g_, ct_)
        g_.load(SVF).push(1 << 12).emit("and", f"jz {ct_}_nn")             # (NEW GAME: every sector not been in)
        _visited_put(g_, f"{ct_}_vn", False)
        g_.load(SVF).push(1 << 12).emit("sub").store(SVF).emit(f"jmp {ct_}")
        g_.mark(f"{ct_}_nn")
        g_.load(SVF).emit("shr 8").push(15).emit("and", f"jz {ct_}")
        g_.load(CZ_RB).load(spec.DMA_GO).emit("or", f"jz {ct_}_go", f"jmp {ct_}")
        g_.mark(f"{ct_}_go")
        _visited_put(g_, f"{ct_}_vr", True)                                  # (CONTINUE: where he had been)
        for q_, n_ in enumerate(SV_NODES):
            gx_, gy_ = n_ % _S2, n_ // _S2
            bi_ = min((i_ for i_, (ax_, ay_) in enumerate(CITY2.anchors)
                       if 1 - PX0 <= gx_ - ax_ <= CS - 2 - PX0 and 1 - PY0 <= gy_ - ay_ <= CS - 2 - PY0),
                      key=lambda i_: abs(gx_ - CITY2.anchors[i_][0] + PX0 - 7.5) + abs(gy_ - CITY2.anchors[i_][1] + PY0 - 7.5))
            g_.load(SVF).emit("shr 8").push(15).emit("and").push(q_ + 1).emit("eq", f"jz {ct_}_n{q_}")
            g_.push(int(OYA) - 16 * (gy_ + PY0)).load(CZ_OWN).emit("shr 6").push(63).emit("and", "shl 4", "add", "shl 16")
            for c_ in CITYSEAM_X:
                g_.emit("dup").store(c_)
            g_.emit("drop")
            g_.push((gx_ + PX0) * 16 - int(OXA)).load(CZ_OWN).push(63).emit("and", "shl 4", "sub", "shl 16")
            for c_ in CITYSEAM_Z:
                g_.emit("dup").store(c_)
            g_.emit("drop")
            g_.set(CZ_RB, bi_ + 1).push32(CZ_PW[bi_]).store(CZ_BW).emit(f"jmp {ct_}_d")
            g_.mark(f"{ct_}_n{q_}")
        g_.mark(f"{ct_}_d")
        g_.load(SVF).push32(~(15 << 8) & 0xFFFFFFFF).emit("and").store(SVF)
        g_.mark(ct_)
    rb_ = p_main.label("cityturn")
    g_ = p_main
    if CITYPAGE:
        g_.load(PAGEC).emit(f"jz {rb_}")
    g_.load(CITYF).emit(f"jz {rb_}")
    g_.push(CY_BASE - 1).load(AR_IDX).emit("lt", f"jz {rb_}")
    if CITYBOX:                                  # (CITYBOX: and no more than its last -- the film's state lies here at boot)
        g_.load(AR_IDX).push(CY_BASE + len(CITY2.anchors)).emit("lt", f"jz {rb_}")
    g_.load(CZ_RB).emit(f"jz {rb_}")
    if CITYBOX:                                  # (CITYBOX: not while he fights in a courtyard and stays about it -- a
        g_.load(CZ_FON).emit(f"jz {rb_}_fo")     #  courtyard between two anchors would turn the block under the fight)
        g_.load(PX).load(CZ_FX).emit("sub", "abs").load(PZ).load(CZ_FZ).emit("sub", "abs", "add")
        g_.push32(int(2.5 * TILE * ONE)).emit("lt", f"jz {rb_}_fo", f"jmp {rb_}")
        g_.mark(f"{rb_}_fo")
    g_.load(spec.DMA_GO).emit(f"jz {rb_}_go", f"jmp {rb_}")
    g_.mark(f"{rb_}_go")
    (g_.load(CZ_OWN) if CITYBOX else g_.load(AR_IDX).push(CZ_PT - CY_BASE).emit("add", "loadi")).store(CZ_T)   # (the old plaza's place)
    (g_.load(CZ_BW) if CITYBOX else g_.load(CZ_RB).push(CZ_PT - 1).emit("add", "loadi")).store(CZ_P)            # (the new's)
    g_.load(CZ_P).emit(f"shr {CZ_PLS}", f"push {CZ_PLM}", "and").load(CZ_T).emit(f"shr {CZ_PLS}", f"push {CZ_PLM}", "and", "sub", f"shl {TSH}").store(CZ_TY)
    g_.load(CZ_P).push(CZ_PLM).emit("and").load(CZ_T).push(CZ_PLM).emit("and", "sub", f"shl {TSH}").store(CZ_TX)
    for c_ in CITYSEAM_X:
        g_.load(c_).load(CZ_TY).emit("add").store(c_)
    for c_ in CITYSEAM_Z:
        g_.load(c_).load(CZ_TX).emit("sub").store(c_)
    g_.load(CZ_FON).emit(f"jz {rb_}_nf")
    g_.set(CZ_FON, 0).addi(YFLR, -1)
    if CITYLOOK:                                 # (PATROL: a courtyard's fight walked from -- nobody of it is left; but the
        for e_ in ENEMY:                         #  streets' bodies are moved with him, as everything with a place is)
            g_.set(e_["st"], 0)
        g_.emit(f"jmp {rb_}_ke")
    g_.mark(f"{rb_}_nf")
    if CITYLOOK and FOGSWARM:                    # (FOGSWARM: one loop over the records, where it was seven copies)
        g_.set(CZ_C, 0)
        g_.mark(f"{rb_}_bl")
        g_.push(int(YREC)).load(CZ_C).emit("add", "loadi").store(CZ_WP)
        for o_ in (0, 2):
            for q_, (c_, op_) in enumerate(((CZ_TY, "add"), (CZ_TX, "sub"))):
                g_.load(CZ_WP)
                if o_ + q_:
                    g_.push(o_ + q_).emit("add")
                g_.emit("dup", "loadi").load(c_).emit(op_, "swap", "storei")
        g_.addi(CZ_C, 1).load(CZ_C).push(len(ENEMY)).emit("lt", f"jz {rb_}_ke", f"jmp {rb_}_bl")
        g_.mark(f"{rb_}_ke")
    elif CITYLOOK:
        for e_ in ENEMY:
            for o_ in (0, 2):
                g_.load(int(e_["pos"]) + o_).load(CZ_TY).emit("add").store(int(e_["pos"]) + o_)
                g_.load(int(e_["pos"]) + o_ + 1).load(CZ_TX).emit("sub").store(int(e_["pos"]) + o_ + 1)
        g_.mark(f"{rb_}_ke")
    else:
        for e_ in ENEMY:
            g_.set(e_["st"], 0)
    for i_ in range(FR_N):
        g_.set(int(FRP_) + i_ * FR_W + 7, 0)
    g_.set(STI, 0)
    g_.mark(f"{rb_}_st")
    g_.push(0).load(STI).emit("shl 1").push(int(STN_)).emit("add", "storei")
    g_.addi(STI, 1).load(STI).push(ST_N).emit("lt", f"jz {rb_}_se", f"jmp {rb_}_st")
    g_.mark(f"{rb_}_se")
    g_.load(CZ_RB).push(CY_BASE - 1).emit("add").push(AR_LEN).emit("mul").push32(int(CY_CRAM) - CY_BASE * AR_LEN).emit("add")
    _sm_load(g_)
    g_.set(CZ_RB, 0).push(-1).store(CZ_ANC)
    g_.mark(rb_)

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
    if _hp.HUDSTYLE:                           # (HUDSTYLE: the sheet's places -- the block from 5, the count at 63, the feed 91)
        RANK_XY, COUNT_XY, FEED_XY = (5 << 16) | (HP_X - _bw), (63 << 16) | (HP_X - _nw), (91 << 16) | (HP_X - HP_CW)
    # (M2: the judgment's places -- the rank block in the middle, its labels under it, each number after its word)
    JD_AFTER = DEATH_LEN if DEATHANIM else 30
    _jx = (spec.W - _hp.JD_W) // 2
    JD_RANK_XY, JD_LAB_XY = ((96 - (_bh - 31)) << 16) | ((spec.W - _bw) // 2), (134 << 16) | _jx
    JD_FLR_XY, JD_CMB_XY = (134 << 16) | (_jx + 57), (134 << 16) | (_jx + 167)
    MENU_XY = (206 << 16) | ((spec.W - _hp.MN_W) // 2)              # (M3: the menu, low on the film)
    SETUP_XY = (150 << 16) | ((spec.W - (_hp.SL_W + 4 + _hp.SV_W)) // 2)   # (C3: the setup, where the records are shown)
    # (the records under the film's TND, where the menu is: the rank block, RECORDS and its labels under it)
    REC_RANK_XY, REC_LAB_XY = ((146 - (_bh - 31)) << 16) | ((spec.W - _bw) // 2), (182 << 16) | _jx
    REC_FLR_XY, REC_CMB_XY = (195 << 16) | (_jx + 57), (195 << 16) | (_jx + 167)
    PB = spec.PLATE_BASE
    for k_, v_ in ((2, 0), (3, 0), (4, 0), (7, (_bh << 16) | _bw), (8, 0), (11, (_nh << 16) | _nw), (12, 0),
                   (14, FEED_XY), (16, 0)):                 # (H1: the first plate, the heart monitor's, is nothing)
        cart.boot(PB + k_, v_)                         # (what never changes is laid once, at boot)
    # TITLEMOVE (the player, 2026-12-14: "making the start menu more graphically dynamic" -- of the ways put to him,
    # "Animate the logo/menu"). The title's four plates moved, nothing new drawn: the blocks come in from the right edge
    # as the title comes up (a quarter second, slowing); the chosen block glides to its line (half the way a frame);
    # and the mark TEARS -- cut across at a row the frame picks, its halves pulled apart and closing -- as the title
    # comes up, at every change of line, and for a moment every four seconds. A tear takes BEST's plate for its lower
    # half. Its four cells in the display list's tail (the state above the mirror is full; the film's state does not
    # reach there, so the title's clock is not put back by the film's loop). TND_TITLEMOVE=1.
    TITLEMOVE = FILM and _hp.HUDSTYLE and os.environ.get("TND_TITLEMOVE") == "1"
    if TITLEMOVE:
        from zeta.forge import Sym as _Sym
        _tr = cart._spill[1]                              # (the display list's tail, past the lease: as _above takes its gap)
        assert _tr[0] + 4 <= _tr[1], "the display list's tail is full"
        _tmv = _Sym(_tr[0], "title_move", 4)
        _tr[0] += 4
        cart._data.append((_tmv, Table([0] * 4)))
        TMV, TSY, TTR, TPM = (int(_tmv) + k_ for k_ in range(4))
        assert int(_tmv) >= FILM_HI and int(_tmv) + 4 <= spec.DL_BASE + 1 + spec.DL_MAX * spec.DL_STRIDE, int(_tmv)
        print(f"titlemove: its cells at {int(_tmv)}")
        TM_IN = 16                                        # (frames the blocks take to come in)

        def _title_move(p, hp_, _L, _lgx, _lgy, _mbx):
            t_ = p.label("titlemove")
            LW_, LH_ = _L["logo"][1], _L["logo"][2]
            p.load(TMV).push(1).emit("add", "mini 1023").store(TMV)
            # the blocks in: off = (TM_IN - t)^2 * k >> 8, k so that the first frame is the blocks' width, off the glass
            k_ = -(-(_hp.MB_W + 2) * 256 // (TM_IN * TM_IN))
            p.push(TM_IN).load(TMV).emit(f"mini {TM_IN}", "sub", "dup", "mul").push(k_).emit("mul", "shr 8")
            p.emit("dup").load(PB + 6).emit("add").store(PB + 6)
            # the chosen block: its line's y, glided
            p.load(PB + 10).emit("shr 16")                                   # ( off target )
            p.load(TMV).push(1).emit("eq", f"jz {t_}_g")
            p.emit("dup").store(TSY)
            p.mark(f"{t_}_g")
            p.load(TSY).emit("lt", f"jz {t_}_dn")                           # (the block below its line: up)
            p.load(PB + 10).emit("shr 16").load(TSY).emit("add", "shr 1").store(TSY).emit(f"jmp {t_}_gy")
            p.mark(f"{t_}_dn")                                                # (above it, or on it: down)
            p.load(PB + 10).emit("shr 16").load(TSY).emit("add").push(1).emit("add", "shr 1").store(TSY)
            p.mark(f"{t_}_gy")
            p.load(TSY).emit("shl 16").push(_mbx).emit("add", "add").store(PB + 10)   # (and the blocks' offset, still on the stack)
            # the tear: as the title comes up, at a change of line, and every 256 frames
            p.load(MSEL)
            if LADDER:
                p.load(MSUB).emit("shl 4", "or")
            p.emit("dup").load(TPM).emit("eq", f"jz {t_}_ch")
            p.emit("drop").emit(f"jmp {t_}_nc")
            p.mark(f"{t_}_ch")
            p.store(TPM).set(TTR, 10)
            p.mark(f"{t_}_nc")
            p.load(TMV).push(1).emit("eq", f"jz {t_}_n1")
            p.set(TTR, 14)
            p.mark(f"{t_}_n1")
            p.load(TMV).push(255).emit("and").push(128).emit("eq", f"jz {t_}_n2")
            p.set(TTR, 6)
            p.mark(f"{t_}_n2")
            p.load(TTR).emit(f"jz {t_}")
            p.addi(TTR, -1)
            # the frame's cut: a row of the mark, 8 from either edge; the pull, the tear's frames left, a side each
            p.load(spec.REG_FRAME).push32(0x9E3779B1).emit("mul", "shr 16").store(PB + 16)                    # (h, parked)
            p.load(PB + 16).push(127).emit("and", f"mini {LH_ - 9}", "maxi 8")           # ( c )
            p.emit("dup", "shl 16").push(LW_).emit("or").store(PB + 3)                    # (the top half: c rows)
            p.emit("dup").push(LW_).emit("mul").push32(HP_FAR + _L["logo"][0]).emit("add").store(PB + 13)
            p.emit("dup").push(LH_).emit("swap", "sub", "shl 16").push(LW_).emit("or").store(PB + 15)
            p.load(PB + 16).emit("shr 8").push(7).emit("and").push(1).emit("add").load(TTR).push(1).emit("add", "mul", "shr 2")  # ( c m )
            p.load(PB + 16).emit("shr 11").push(1).emit("and", f"jz {t_}_s0")
            p.push(0).emit("swap", "sub")                                                  # (the other side)
            p.mark(f"{t_}_s0")
            p.emit("dup").push(_lgx).emit("add").push(0xFFFF).emit("and").push32(_lgy << 16).emit("or").store(PB + 2)
            p.push(_lgx).emit("swap", "sub").push(0xFFFF).emit("and").emit("swap").push(_lgy).emit("add", "shl 16", "or").store(PB + 14)
            p.set(PB + 16, 0)
            p.mark(t_)

    hp_ = p.label("hudplates")
    if BIGNUM:
        L_BNJ = p.label("bignum_j")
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
    if BIGNUM:
        # TND_BIGNUM: a run of the big numbers out to the far memory when nothing above took a mover this frame
        bn_ = p.label("bignum_load")
        p.load(BNL).emit(f"jz {bn_}")
        p.load(spec.DMA_GO).load(spec.FAR_GO).emit("or", f"jz {bn_}_g", f"jmp {bn_}")
        p.mark(f"{bn_}_g")
        p.addi(BNL, -1)
        p.load(BNL).push(HP_CWH).emit("mul", "dup").push32(int(BN_CRAM)).emit("add").store(spec.DMA_SRC)
        p.push32(BN_FAR).emit("add").store(spec.FAR_ADDR)
        p.set(spec.DMA_DST, int(CSBUF)).set(spec.DMA_LEN, HP_CWH).set(spec.DMA_GO, 1)
        p.set(spec.FAR_DMEM, int(CSBUF)).set(spec.FAR_LEN, HP_CWH).set(spec.FAR_GO, spec.FAR_STORE)
        p.mark(bn_)
    if PHAND:
        # PHAND: the hands of the pose drawn and the next, moved in after the program halts (next frame's to read),
        # when nothing above took the mover
        ph_ = p.label("posehand")
        p.load(spec.DMA_GO).emit(f"jz {ph_}_g", f"jmp {ph_}")
        p.mark(f"{ph_}_g")
        p.load(UPOSE).emit("dup").store(PH_P)
        if PH_K == 2:
            p.emit("shl 1")
        p.push32(int(PHT)).emit("add").store(spec.DMA_SRC)
        p.set(spec.DMA_DST, int(PH_W)).set(spec.DMA_LEN, 2 * PH_K).set(spec.DMA_GO, 1)
        p.mark(ph_)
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
    if REPLAY:                                                                  # (REPLAY: the fight's HUD over his film)
        p.load(MRPL).emit(f"jz {hp_}_nr")
        p.load(F["dead"]).emit(f"jz {hp_}_on")
        p.mark(f"{hp_}_nr")
    p.load(FLM).load(F["dead"]).emit("or", f"jz {hp_}_on", f"jmp {hp_}_dd")    # (down, or under the start's film: none)
    # ASCENSION M2: THE JUDGMENT -- down (not under the film), past the fall's first half second: the run's best rank
    # (its block, whole), FLOOR and COMBO with the run's numbers, NEW BEST when it went past the record (M1)
    p.mark(f"{hp_}_dd")
    p.load(FLM).emit(f"jz {hp_}_jd")
    # M3: under his film, playing: the menu -- or the records (M1's): the best rank's block, RECORDS, the best floor and
    # the best combo
    if TITLEMOVE:
        p.load(FLM).push(3).emit("eq", f"jz {hp_}_tz")
        p.load(BFD).emit(f"jz {hp_}_fd")
        p.mark(f"{hp_}_tz")
        p.set(TMV, 0).emit(f"jmp {hp_}")                                         # (TITLEMOVE: no title up, its clock at 0)
    else:
        p.load(FLM).push(3).emit("eq", f"jz {hp_}")
        p.load(BFD).emit(f"jz {hp_}_fd", f"jmp {hp_}")                           # (the menu, when the title has come up)
    p.mark(f"{hp_}_fd")
    if RESET_ON:
        p.load(MRST).emit(f"jz {hp_}_nq")
        p.set(PB, 1)
        p.push32(HP_FAR + _L["reset_ask"][0]).store(PB + 1)
        if LADDER:                                                  # (LADDER: a page on black, as the records')
            p.push32((_hp.JA_AT[1] << 16) | _hp.JA_AT[0]).store(PB + 2).push((_hp.JA_H << 16) | _hp.JA_W).store(PB + 3).set(PB + 4, 0)
        else:
            p.push32(REC_LAB_XY).store(PB + 2).push((_hp.RC_H << 16) | _hp.RC_W).store(PB + 3).set(PB + 4, 0)
        p.emit(f"jmp {hp_}")
        p.mark(f"{hp_}_nq")
    p.load(MREC).emit(f"jz {hp_}_mn")
    p.set(PB, 4)
    p.load(int(PRC) + 3).emit("mini 6").push(_hp.FILL_N).emit("mul").push(_hp.FILL_N - 1).emit("add").push(_bw * _bh).emit("mul")
    p.push32(HP_FAR + _L["rank0_0"][0]).emit("add").store(PB + 1)
    p.push32(REC_RANK_XY).store(PB + 2).push((_bh << 16) | _bw).store(PB + 3).set(PB + 4, 0)
    if LADDER:                                              # (LADDER: "the records page is the judgement" -- its art, its places)
        p.push32(HP_FAR + _L["rec_art"][0]).store(PB + 5)
        p.push32((_hp.JA_AT[1] << 16) | _hp.JA_AT[0]).store(PB + 6).push((_hp.JA_H << 16) | _hp.JA_W).store(PB + 7).set(PB + 8, 0)
        REC_RANK_XY = ((_hp.JA_AT[1] + 22) << 16) | _hp.JA_AT[0]
        REC_FLR_XY, REC_CMB_XY = ((((_hp.JA_AT[1] + r_ - 3) << 16) | (_hp.JA_AT[0] + _hp.JA_NUM_X - _hp.JN_W)) for r_, _ in _hp.JA_ROWS)
        p.push32(REC_RANK_XY).store(PB + 2)
    else:
        p.push32(HP_FAR + _L["rec_labels"][0]).store(PB + 5)
        p.push32(REC_LAB_XY).store(PB + 6).push((_hp.RC_H << 16) | _hp.RC_W).store(PB + 7).set(PB + 8, 0)
    for o_, c_, xy_ in ((9, int(PRC) + 2, REC_FLR_XY), (13, int(PRC) + 5, REC_CMB_XY)):
        if BIGNUM:
            p.load(c_).emit(f"call {L_BNJ}").store(PB + o_)          # (TND_BIGNUM: past 99 its own plate)
        else:
            p.load(c_).emit("mini 99").push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _L["jnum0"][0]).emit("add").store(PB + o_)
        p.push32(xy_).store(PB + o_ + 1).push((_hp.JN_H << 16) | _hp.JN_W).store(PB + o_ + 2).set(PB + o_ + 3, 0)
    p.emit(f"jmp {hp_}")
    p.mark(f"{hp_}_mn")
    if _hp.HUDSTYLE:
        # HUDSTYLE (his "menu b"): his mark on the left; every option's block down the right; the chosen one's laid over it
        _lgx, _lgy = _L["logo_at"]
        _mbx = spec.W - _hp.MB_W
        p.set(PB, 3)
        p.push32(HP_FAR + _L["logo"][0]).store(PB + 1)
        p.push32((_lgy << 16) | _lgx).store(PB + 2).push((_L["logo"][2] << 16) | _L["logo"][1]).store(PB + 3).set(PB + 4, 0)
        p.push32(HP_FAR + _L["menu_all"][0]).store(PB + 5)
        p.push32((_hp.MB_Y << 16) | _mbx).store(PB + 6).push((_L["menu_all"][2] << 16) | _hp.MB_W).store(PB + 7).set(PB + 8, 0)
        p.load(MSEL).push(_L["msel1"][0] - _L["msel0"][0]).emit("mul").push32(HP_FAR + _L["msel0"][0]).emit("add").store(PB + 9)
        if LADDER:                                                            # (the Forge's own: its blocks, its chosen one)
            p.load(MSUB).emit(f"jz {hp_}_lm")
            if CITYSAVE:                                                      # (the city's own: CONTINUE, NEW GAME)
                p.load(MSUB).push(2).emit("eq", f"jz {hp_}_lf")
                p.push32(HP_FAR + _L["city_all"][0]).store(PB + 5).push((_L["city_all"][2] << 16) | _hp.MB_W).store(PB + 7)
                p.load(PB + 9).push32(_L["csel0"][0] - _L["msel0"][0]).emit("add").store(PB + 9).emit(f"jmp {hp_}_lm")
                p.mark(f"{hp_}_lf")
            p.push32(HP_FAR + _L["forge_all"][0]).store(PB + 5).push((_L["forge_all"][2] << 16) | _hp.MB_W).store(PB + 7)
            p.load(PB + 9).push32(_L["fsel0"][0] - _L["msel0"][0]).emit("add").store(PB + 9)
            p.mark(f"{hp_}_lm")
        p.load(MSEL).push(_hp.MB_PITCH).emit("mul").push(_hp.MB_Y).emit("add", "shl 16").push(_mbx).emit("or").store(PB + 10)
        p.push((_hp.MB_H << 16) | _hp.MS_W).store(PB + 11).set(PB + 12, 0)
        p.set(PB, 4)                                                          # (and at its foot BEST, the best rank's letters)
        p.load(int(PRC) + 3).emit("mini 6").push(_L["best1"][0] - _L["best0"][0]).emit("mul").push32(HP_FAR + _L["best0"][0]).emit("add").store(PB + 13)
        p.push32((248 << 16) | 8).store(PB + 14).push((_hp.BEST_H << 16) | _hp.BEST_W).store(PB + 15).set(PB + 16, 0)
        if TITLEMOVE:
            _title_move(p, hp_, _L, _lgx, _lgy, _mbx)
    else:
        p.set(PB, 1)
        p.load(MSEL).push(_L["menu1"][0] - _L["menu0"][0]).emit("mul").push32(HP_FAR + _L["menu0"][0]).emit("add").store(PB + 1)
        p.push32(MENU_XY).store(PB + 2).push((_hp.MN_H << 16) | _hp.MN_W).store(PB + 3).set(PB + 4, 0)
    p.load(MSET).emit(f"jz {hp_}")
    if SETTINGS:                                                          # (SETTINGS: its page and his star at the line)
        p.push(1).load(MSET).emit("lt", f"jz {hp_}_cr")
        p.set(PB, 2)
        p.load(MSET).push(2).emit("eq", f"jz {hp_}_dv")
        p.push32(HP_FAR + _L["st_page"][0]).emit(f"jmp {hp_}_sp")
        p.mark(f"{hp_}_dv")
        p.push32(HP_FAR + _L["dv_page"][0])
        p.mark(f"{hp_}_sp")
        p.store(PB + 1)
        p.push32((_hp.ST_AT[1] << 16) | _hp.ST_AT[0]).store(PB + 2).push32((_hp.ST_H << 16) | _hp.ST_W).store(PB + 3).set(PB + 4, 0)
        p.push32(HP_FAR + _L["st_mark"][0]).store(PB + 5)
        p.load(SROW).push(_hp.ST_PITCH).emit("mul").push(_hp.ST_ROW0 - 1).emit("add", "shl 16").push(_hp.ST_AT[0]).emit("or").store(PB + 6)
        p.push((9 << 16) | 9).store(PB + 7).set(PB + 8, 0)
        p.emit(f"jmp {hp_}")
        p.mark(f"{hp_}_cr")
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
    if _hp.HUDSTYLE:                                        # (HUDSTYLE: the judgment a page -- the art, the rank under its rule,
        _jax, _jay = _hp.JA_AT                              #  the rows' numbers)
        JD_RANK_XY, JD_LAB_XY = ((_jay + 22) << 16) | _jax, (_jay << 16) | _jax
        JD_FLR_XY, JD_CMB_XY = ((((_jay + r_ - 3) << 16) | (_jax + _hp.JA_NUM_X - _hp.JN_W)) for r_, _ in _hp.JA_ROWS)
        _jlw, _jlh = _hp.JA_W, _hp.JA_H
    else:
        _jlw, _jlh = _hp.JD_W, _hp.JD_H
    p.set(PB, 4)
    p.load(YBRK).push(_hp.FILL_N).emit("mul").push(_hp.FILL_N - 1).emit("add").push(_bw * _bh).emit("mul")
    p.push32(HP_FAR + _L["rank0_0"][0]).emit("add").store(PB + 1)
    p.push32(JD_RANK_XY).store(PB + 2).push((_bh << 16) | _bw).store(PB + 3).set(PB + 4, 0)
    p.load(PNEW).push(_L["jd_labels1"][0] - _L["jd_labels0"][0]).emit("mul").push32(HP_FAR + _L["jd_labels0"][0]).emit("add").store(PB + 5)
    p.push32(JD_LAB_XY).store(PB + 6).push((_jlh << 16) | _jlw).store(PB + 7).set(PB + 8, 0)
    for o_, c_, xy_ in ((9, YFLR, JD_FLR_XY), (13, YMCB, JD_CMB_XY)):
        if BIGNUM:
            p.load(c_).emit(f"call {L_BNJ}").store(PB + o_)          # (TND_BIGNUM: past 99 its own plate)
        else:
            p.load(c_).emit("mini 99").push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _L["jnum0"][0]).emit("add").store(PB + o_)
        p.push32(xy_).store(PB + o_ + 1).push((_hp.JN_H << 16) | _hp.JN_W).store(PB + o_ + 2).set(PB + o_ + 3, 0)
    p.emit(f"jmp {hp_}")
    if BIGNUM:
        p.mark(L_BNJ)                                       # (TND_BIGNUM: the records' and the judgment's, one body)
        _bn_jaddr(p, HP_FAR + _L["jnum0"][0], ret_=True)
    p.mark(f"{hp_}_on")
    if CRUVIEW:
        # (CRUVIEW: the page -- its frame (black, the lines' names, a window), the values' column, the mark at his line,
        #  the floor's number)
        _cx, _cy = _hp.CS_AT
        p.load(MSET).push(1).emit("eq", f"jz {hp_}_ncv")
        p.set(PB, 4)
        p.push32(_far("cru_frame")).store(PB + 1).set(PB + 2, 0).push32((288 << 16) | 320).store(PB + 3).set(PB + 4, 0)
        p.push32(HP_SCOL).store(PB + 5).push32(((_cy + _hp.SL_ROW) << 16) | (_cx + _hp.SL_W + 4)).store(PB + 6)
        p.push(((_hp.SL_H - _hp.SL_ROW) << 16) | _hp.SV_W).store(PB + 7).set(PB + 8, 0)
        p.push32(HP_FAR + _L["setup_mark"][0]).store(PB + 9)
        p.load(SROW).push(_hp.SL_ROW).emit("mul", "shl 16").push32((_cy << 16) | (_cx - _hp.SM_W - 1)).emit("add").store(PB + 10)
        p.push((_hp.SM_H << 16) | _hp.SM_W).store(PB + 11).set(PB + 12, 0)
        p.load(CRUF).push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _L["jnum0"][0]).emit("add").store(PB + 13)
        p.push32((_cy << 16) | (_cx + _hp.SL_W + 4 - 24)).store(PB + 14).push((_hp.JN_H << 16) | _hp.JN_W).store(PB + 15).set(PB + 16, 0)
        p.emit(f"jmp {hp_}")
        p.mark(f"{hp_}_ncv")
    if TUTORIAL and not TUT_OFF:                                            # (TUTORIAL: its frame, his star at the move, the move's lines)
        p.load(MSET).push(4).emit("eq", f"jz {hp_}_nt")
        p.set(PB, 4)
        # (the panel: the groups', or the open group's; the star at his line; the foot; the playing move's lines)
        _psz = _L["tutp1"][0] - _L["tutp0"][0]
        p.load(SROW).push(0x100).emit("and", "shr 8").load(SROW).emit("shr 4").push(15).emit("and").push(1).emit("add", "mul")
        p.push(_psz).emit("mul").push32(_far("tutp0")).emit("add").store(PB + 1)
        p.set(PB + 2, 0).push32((_hp.TP_H << 16) | _hp.TP_W).store(PB + 3).set(PB + 4, 0)
        p.push32(_far("tut_bottom")).store(PB + 13).push32(_hp.TP_H << 16).store(PB + 14)
        p.push32(((288 - _hp.TP_H) << 16) | 320).store(PB + 15).set(PB + 16, 0)
        p.push32(HP_FAR + _L["st_mark"][0]).store(PB + 5)
        p.load(SROW).push(0x100).emit("and", f"jz {hp_}_tg")
        p.load(SROW).push(15).emit("and", f"jmp {hp_}_tr")
        p.mark(f"{hp_}_tg")
        p.load(SROW).emit("shr 4").push(15).emit("and")
        p.mark(f"{hp_}_tr")
        p.push(_hp.TL_PITCH).emit("mul").push(_hp.TL_ROW0 - 1).emit("add", "shl 16").push(8).emit("or").store(PB + 6)
        p.push((9 << 16) | 9).store(PB + 7).set(PB + 8, 0)
        p.load(KTUNE).emit("shr 24").push(63).emit("and").push(_hp.TDS_W * _hp.TDS_H).emit("mul").push32(_far("tutd0")).emit("add").store(PB + 9)
        p.push32((_hp.TDS_AT[1] << 16) | _hp.TDS_AT[0]).store(PB + 10).push((_hp.TDS_H << 16) | _hp.TDS_W).store(PB + 11).set(PB + 12, 0)
        for o_ in range(1, 5):                                  # (the foot third, the lines last: over it)
            p.load(PB + 8 + o_).load(PB + 12 + o_).store(PB + 8 + o_).store(PB + 12 + o_)
        p.emit(f"jmp {hp_}")
        p.mark(f"{hp_}_nt")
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
    if _hp.HUDSTYLE:
        # HUDSTYLE: past 99 the count is two plates -- the count of its tens a digit further left, and its last digit
        # where the last digit stands (the first plate: the Crucible's input column has it when it is shown, and then
        # the count stops at 99)
        c2_ = p.label("count2")
        p.push(99).load(SY["combo"]).emit("lt", f"jz {c2_}")
        p.load(CINE).emit(f"jz {c2_}_go", f"jmp {c2_}")
        p.mark(f"{c2_}_go")
        p.load(SY["combo"]).emit("mini 299").push(205).emit("mul", "shr 11", "dup")           # ( t t ): t = n / 10
        p.push(_nw * _nh).emit("mul").push32(HP_FAR + _L["count0"][0]).emit("add").store(PB + 9)
        p.push(10).emit("mul").load(SY["combo"]).emit("mini 299", "swap", "sub")               # ( u )
        p.push(_hp.UNIT_W * _nh).emit("mul").push32(HP_FAR + _L["unit0"][0]).emit("add").store(PB + 1)
        p.load(PB + 10).push(_nw - _hp.UNIT_W).emit("add").store(PB + 2)
        p.load(PB + 10).push(_hp.DIGIT_W + _hp.DIGIT_GAP).emit("sub").store(PB + 10)
        p.push((_nh << 16) | _hp.UNIT_W).store(PB + 3)
        p.mark(c2_)
    elif BIGNUM:
        _bn_count(p, SY["combo"], PB + 9)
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
    p.push(round(13 * _hp.FILL_N / 6)).emit("mul", "shr 8", f"mini {_hp.FILL_N - 1}").store(HLV).emit(f"jmp {mh}")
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
if PALACE and HUDPL and _hp.HUDSTYLE:                  # (HUDSTYLE: the judgment's page is black of itself: no dim over its plates)
    if DEATHANIM:                                      # (DEATHANIM: no dim at all -- the room's light darkens his death)
        p.load(FLM).push(0).emit("eq", f"jz {dk}")
    else:
        p.push(30).load(F["dead"]).emit("lt").load(FLM).push(0).emit("eq", "and", f"jz {dk}")
    p.push(0).store(HB + 8)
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
    if REDSTAY:                                # (the player, 2026-12-08: "it stays on while holding a target" -- on a
        #  core without a colour per body: the red frames go on while he holds the choice; the tell, the sting and
        #  the execution still come first, and the others' black waits till he lets go)
        p.load(LOCK).emit(f"jz {eg_}_rs")
        p.set(EDP, EDGE_RED)
        p.mark(f"{eg_}_rs")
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
    if os.environ.get("TND_HUDSTYLE") == "1":                # (HUDSTYLE: his mark has its own rule -- the old one, under the
        p.set(spec.CO_BASE + 1 + 2, 0)                       #  drawn TND that is gone, lay across the middle of the film, in
    else:                                                    #  REPLAY, and into a run till his first blow: "the play shows a
        p.rect(0, 96, 124, 225, 125, 0xD63A36, 16)           #  red bar in the middle screen fix that")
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
    if BEST and TITLEBLANK:                  # TITLEBLANK: the cut stretch plays unseen -- no world, no backdrop, a black clear
        tb_ = p.label("titleblank")
        if CITYLOOK:
            p.load(PAGEC).emit(f"jz {tb_}_f", f"jmp {tb_}")
            p.mark(f"{tb_}_f")
        p.load(FLM).push(3).emit("eq").load(OLDF).emit("and", f"jz {tb_}")
        ol_none(p).set(spec.DL_BASE, 0).set(spec.BG_SRC, 0).set(spec.CLEAR_SET, 1)      # (the world is the object list's)
        p.mark(tb_)
if CRUVIEW:
    cc_ = p.label("cruco")                                # (CRUVIEW: nothing of the fight's over its page)
    p.load(MSET).push(1).emit("eq").load(FLM).push(0).emit("eq", "and", f"jz {cc_}")
    for k_ in range(4):
        p.set(spec.CO_BASE + 1 + k_ * spec.CO_STRIDE + 2, 0)
    p.set(spec.DL_BASE, 0)
    p.mark(cc_)
if TUTORIAL and not TUT_OFF:
    tc_ = p.label("tutco")                                # (TUTORIAL: nothing of the compositor over its frame)
    p.load(MSET).push(4).emit("eq").load(FLM).push(0).emit("eq", "and", f"jz {tc_}")
    if _hp.TW_VIEW:
        # (the window is the play's glass at half size: above it and right of it the page's black, and its two edges
        #  the plates do not reach, by the compositor -- no plate words. Put out again at B, below.)
        _ink = (_hp._hs.INK[0] << 16) | (_hp._hs.INK[1] << 8) | _hp._hs.INK[2]
        _ash = (_hp._hs.ASH[0] << 16) | (_hp._hs.ASH[1] << 8) | _hp._hs.ASH[2]
        p.set(spec.CO_BASE, 4)
        p.rect(0, _hp.TW_X0, 0, spec.W - 1, _hp.TW_Y0 - 1, _ink, 16)
        p.rect(1, _hp.TW_X1 + 1, _hp.TW_Y0 - 1, spec.W - 1, _hp.TW_Y1, _ink, 16)
        p.rect(2, _hp.TW_X0, _hp.TW_Y0 - 1, _hp.TW_X1 + 1, _hp.TW_Y0 - 1, _ash, 16)
        p.rect(3, _hp.TW_X1 + 1, _hp.TW_Y0 - 1, _hp.TW_X1 + 1, _hp.TW_Y1 + 1, _ash, 16)
        p.set(spec.DL_BASE, 0)        # ("make sure no ui is shown for the example": the stance's pips and every word of the fight's)
    else:
        for k_ in range(4):
            p.set(spec.CO_BASE + 1 + k_ * spec.CO_STRIDE + 2, 0)
    p.mark(tc_)
if SETTINGS:
    # SETTINGS: the tracks filled to the values (the compositor's four entries: the settings' page has nothing else of them)
    sf_ = p.label("settingsfill")
    p.push(1).load(MSET).emit("lt").load(FLM).emit("and", f"jz {sf_}")
    p.set(spec.CO_BASE, 4)
    _HB = spec.CO_BASE + 1
    for r_ in range(3):
        _y = _hp.ST_ROW0 + r_ * _hp.ST_PITCH
        p.load(MSET).push(3).emit("eq").load(SETW).emit(f"shr {12 + r_}")
        p.push(1).emit("and", "mul")                                           # (the dev page: its bits)
        p.load(MSET).push(2).emit("eq").load(SETW)
        if r_:
            p.emit(f"shr {4 * r_}")
        p.push(15).emit("and", "mul", "add")                                   # ( v )
        p.emit("dup").push(12).emit("mul").push(_hp.ST_TRK - 3 + 1).emit("add", "shl 10").push(_hp.ST_TRK + 1).emit("or").store(_HB + 3 * r_)
        p.push(_y | ((_y + 6) << 10)).store(_HB + 3 * r_ + 1)
        if r_ == 2 and len(_hp.DV_LINES) < 3:                                  # (the dev page's third line: TUNER)
            p.load(MSET).push(2).emit("eq", "mul")
        p.emit("mini 1", "shl 28").push32(0xFF352D).emit("or").store(_HB + 3 * r_ + 2)
    p.set(_HB + 11, 0)
    p.mark(sf_)
