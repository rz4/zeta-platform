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
    if CITYSEAM:                             # (THE CITY, SEAMLESS: for him and the lens, the map is the bound -- below)
        p.load(CITYF).emit(f"jz {la}_sq")
        p.load(ARP).load(PARK_CAMQ).emit("or")
        if CITYLOOK:                         # (PATROL: on the city's page a body's bound is the city's too)
            p.load(PAGEC).emit("or")
        p.emit(f"jz {la}_sq")
        p.push(CY_BASE - 1).load(AR_IDX).emit("lt", f"jz {la}_sq", f"jmp {la}_sm")
        p.mark(f"{la}_sq")
    p.push(int(ALLEY_T)).store(ALR)
    p.mark(f"{la}_al")
    p.load(ALR).emit("loadi").load(AR["x"]).emit("lt").load(AR["x"]).load(ALR).push(1).emit("add", "loadi", "lt", "and")
    p.load(ALR).push(2).emit("add", "loadi").load(AR["z"]).emit("lt", "and")
    p.load(AR["z"]).load(ALR).push(3).emit("add", "loadi", "lt", "and", f"jz {la}_an", f"jmp {la}_in")
    p.mark(f"{la}_an")
    p.load(ALR).push(4).emit("add", "dup").store(ALR).push(int(ALLEY_T) + 4 * len(ALLEY_NODES)).emit("lt", f"jz {la}_out", f"jmp {la}_al")
    p.mark(f"{la}_in")
    if NARROW:                               # (past the plaza's squares: an alley's)
        if CZ_WIDE:                          # (the city's streets: wide, for the bodies too)
            p.load(CITYF).emit(f"jz {la}_nw", f"jmp {la}_wn")
            p.mark(f"{la}_nw")
        p.load(ALR).push(int(ALLEY_T) + 4 * ALLEY_NPL - 1).emit("swap", "lt", f"jz {la}_wn")
        p.load(AWC).push(AW_IN).emit("sub").store(AWE)
        p.mark(f"{la}_wn")
    if CITYSEAM:
        p.mark(f"{la}_sm")
    if CZ_WIDE and MOUTH_T is not None:      # (no narrow mouths in the city's wide streets)
        p.load(CITYF).emit(f"jz {la}_mo", f"jmp {la}_mx")
        p.mark(f"{la}_mo")
    if MOUTH_T is not None:
        p.load(PARK_CAMQ).emit(f"jz {la}_mq", f"jmp {la}_mx")       # (the lens: as it was)
        p.mark(f"{la}_mq")
        for i_ in range(len(_mouth)):
            m0_ = int(MOUTH_T) + 4 * i_
            p.load(m0_).load(AR["x"]).emit("lt").load(AR["x"]).load(m0_ + 1).emit("lt", "and")
            p.load(m0_ + 2).load(AR["z"]).emit("lt", "and").load(AR["z"]).load(m0_ + 3).emit("lt", "and", f"jz {la}_m{i_}")
            p.emit(f"jmp {la}_out")
            p.mark(f"{la}_m{i_}")
        p.mark(f"{la}_mx")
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
if CITYSEAM:                                       # (THE CITY, SEAMLESS: him and the lens -- an alley's piece, an alley's width)
    p.load(CITYF).emit(f"jz {ai_}_sw")
    p.load(ARP).load(PARK_CAMQ).emit("or")
    if CZ_TWIGS:                                   # (CITYTWIGS: on the city's page the bodies' walls are the narrow piece's too)
        p.load(PAGEC).emit("or")
    p.emit(f"jz {ai_}_sw")
    p.push(CY_BASE - 1).load(AR_IDX).emit("lt", f"jz {ai_}_sw")
    p.load(CT["w"]).emit("shr 18").push(31).emit("and").push(CZ_KTW).emit("add", "loadi", "shr 28", f"jz {ai_}_sw")
    p.load(AWC).push(AW_IN).emit("sub").store(AWE)
    p.mark(f"{ai_}_sw")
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
if FIELDS:
    # (A CLOSED FIELD STOPS A BODY: a point within a unit of a crossing's line, on either side, is not street unless
    #  he stands in one of the two nodes it parts -- then it is open, for him and for them: the horde that pressed on
    #  it while he was away comes through with him. Not the lens.)
    fw_ = p.label("fieldwall")
    assert TILE == 16 and HT == 8 and OXA == int(OXA) and OYA == int(OYA)
    p.load(PAGEC).push(2 if FIGHTPAGE else 1).emit("eq", f"jz {fw_}")
    for cell_, step_, bit_, edge_ in ((AR["u"], 1, 9, "u"), (AR["v"], CS, 8, "v")):
        # (the band is the lower node's last unit before the crossing: a body cannot enter it from either side, so
        #  it cannot cross -- and the node's own word says whether its side is a crossing)
        t_ = f"{fw_}_{edge_}"
        p.push32(int((HT - 1.0) * ONE)).load(cell_).emit("lt", f"jz {t_}")    # (within a unit of the hi side)
        p.load(CT["w"]).emit(f"shr {bit_}").push(1).emit("and", f"jz {t_}")
        if CITYLOCKS:                              # (LOCKED, and he short of its combo: shut, however near he stands)
            p.load(CT["w"]).emit("shr 10").push(63).emit("and").store(CZ_DRV)
            p.load(CZ_DRV).emit(f"jz {t_}_ul")
            _keys_short(p, CZ_DRV)
            p.emit(f"jz {t_}_ul", f"jmp {t_}_shut")
            p.mark(f"{t_}_ul")
        # (open while HE is within FIELD_OPEN of its middle -- the player, of city52: "the gate should open and close
        #  when im really close"; it was the two nodes it parts, sixteen units and more)
        p.load(CT["n"]).push(15).emit("and", "shl 4").push(int((HT if edge_ == "u" else 0) - OXA)).emit("add", "shl 16")
        p.load(PZ).emit("sub", "abs").store(CZ_DRV)
        p.push(int(OYA - (HT if edge_ == "v" else 0))).load(CT["n"]).emit("shr 4", "shl 4", "sub", "shl 16")
        p.load(PX).emit("sub", "abs").load(CZ_DRV).emit("add").push32(int(FIELD_OPEN * ONE)).emit("lt", f"jz {t_}_shut", f"jmp {t_}")
        p.mark(f"{t_}_shut")
        p.push(0).emit("ret")
        p.mark(t_)
    p.mark(fw_)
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
if SOLID:
    for r_ in L_SOL:
        _sol_sub(r_)

if ORIENT:
    # ORIENT (K22, above): turn YAW (and HEAD, his kept way) to the locked body or the nearest standing one in the cone.
    # Its own cells; F["brg"], W["qx"], W["qz"] (L_YAW's) are kept and given back. Not under his title film.
    on_ = p.label("ornt")
    OR_KEEP = (F["brg"], W["qx"], W["qz"], W["bx"], W["bz"], W["d2"], W["s"], W["x"], W["z"])
    OR_KEPT = [cart.var(f"orient_keep{i_}") for i_ in range(len(OR_KEEP))]
    p.emit(f"jmp {on_}_over")
    p.mark(L_ORIENT)
    if FILM:
        p.load(OLDF).emit(f"jz {on_}_nf")
        p.emit("ret")
        p.mark(f"{on_}_nf")
    for a_, b_ in zip(OR_KEEP, OR_KEPT):
        p.load(a_).store(b_)
    p.set(OR_HIT, 0).push32(int(ORIENT_R ** 2 * ONE)).store(OR_D)
    p.load(LOCK).emit(f"jz {on_}_free")
    p.load(TGX).load(PX).emit("sub").store(W["qx"]).load(TGZ).load(PZ).emit("sub").store(W["qz"])
    p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").load(OR_D).emit("lt", f"jz {on_}_free")
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).load(YAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub", "abs")
    p.push(ORIENT_LOCK).emit("lt", f"jz {on_}_free")
    p.load(F["brg"]).store(OR_B).set(OR_HIT, 1).emit(f"jmp {on_}_set")
    p.mark(f"{on_}_free")
    p.set(OR_K, 0)
    p.mark(f"{on_}_l")
    p.push(int(YREC)).load(OR_K).emit("add", "loadi").store(OR_R)
    p.load(OR_R).push(REC_OFF["st"]).emit("add", "loadi").push(1).emit("eq", f"jz {on_}_n")
    p.load(OR_R).emit("loadi").load(PX).emit("sub").store(OR_DX)
    p.load(OR_R).push(1).emit("add", "loadi").load(PZ).emit("sub").store(OR_DZ)
    p.load(OR_DX).emit("dup", "mulq").load(OR_DZ).emit("dup", "mulq", "add").load(OR_D).emit("lt", f"jz {on_}_n")
    p.load(OR_DX).store(W["qx"]).load(OR_DZ).store(W["qz"]).emit(f"call {L_YAW}")
    p.load(F["brg"]).load(YAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub", "abs")
    p.push(ORIENT_CONE).emit("lt", f"jz {on_}_n")
    p.load(OR_DX).emit("dup", "mulq").load(OR_DZ).emit("dup", "mulq", "add").store(OR_D)
    p.load(F["brg"]).store(OR_B).set(OR_HIT, 1)
    p.mark(f"{on_}_n")
    p.addi(OR_K, 1).load(OR_K).push(len(ENEMY)).emit("lt", f"jz {on_}_set", f"jmp {on_}_l")
    p.mark(f"{on_}_set")
    p.load(OR_HIT).emit(f"jz {on_}_r")
    p.load(OR_B).push(1023).emit("and", "dup").store(YAW)
    p.emit("dup").store(HEAD).store(F["cgr"])
    p.mark(f"{on_}_r")
    for a_, b_ in zip(OR_KEEP, OR_KEPT):
        p.load(b_).store(a_)
    p.emit("ret")
    p.mark(f"{on_}_over")

if AIRSHOT or AIRCAM:
    # NEARMARK (AIRSHOT, AIRCAM): the nearest body STANDING (st 1) within sqrt(AX_ND) of the yellow mark (LNDX, LNDZ)
    # -> AX_NT its number (-1: none), AX_NX AX_NZ its place, AX_ND its distance squared. Its own cells only.
    nm_ = p.label("nmk")
    p.emit(f"jmp {nm_}_over")
    p.mark(L_NEARMARK)
    p.set(AX_NT, -1).set(AX_NK, 0)
    p.mark(f"{nm_}_l")
    p.push(int(YREC)).load(AX_NK).emit("add", "loadi").store(AX_NR)
    p.load(AX_NR).push(REC_OFF["st"]).emit("add", "loadi").push(1).emit("eq", f"jz {nm_}_n")
    p.load(AX_NR).emit("loadi").load(LNDX).emit("sub", "dup", "mulq")
    p.load(AX_NR).push(1).emit("add", "loadi").load(LNDZ).emit("sub", "dup", "mulq", "add", "dup").store(AX_NQ)
    p.load(AX_ND).emit("lt", f"jz {nm_}_n")
    p.load(AX_NQ).store(AX_ND).load(AX_NK).store(AX_NT)
    p.load(AX_NR).emit("loadi").store(AX_NX).load(AX_NR).push(1).emit("add", "loadi").store(AX_NZ)
    p.mark(f"{nm_}_n")
    p.addi(AX_NK, 1).load(AX_NK).push(len(ENEMY)).emit("lt", f"jz {nm_}_e", f"jmp {nm_}_l")
    p.mark(f"{nm_}_e")
    p.emit("ret")
    p.mark(f"{nm_}_over")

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
p.load(AX_MX if AIRSHOT else LNDX).load(RAY["ox"]).emit("sub").load(RAY["dx"]).emit("mulq")     # (AIRSHOT: the body at the mark)
p.load(AX_MZ if AIRSHOT else LNDZ).load(RAY["oz"]).emit("sub").load(RAY["dz"]).emit("mulq", "add")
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
if AIRSHOT:
    # (AIRSHOT: the body chosen at the mark is what the downward line meets if nothing else that stands is -- also when
    #  it is under him, behind where the round leaves his hand: from the top of a jump a body 0.74 short of the mark
    #  was passed over and missed)
    xr_ = p.label("airshotray")
    p.load(YAD).push(1).emit("eq", f"jz {xr_}")
    p.push(-1).load(AX_ST).emit("lt", f"jz {xr_}")
    p.load(RAY["hit"]).push(3).emit("lt", f"jz {xr_}")
    p.load(AX_MX).load(RAY["ox"]).emit("sub").load(RAY["dx"]).emit("mulq")
    p.load(AX_MZ).load(RAY["oz"]).emit("sub").load(RAY["dz"]).emit("mulq", "add", "maxi 0").store(RAY["len"])
    p.load(AX_ST).push(3).emit("add").store(RAY["hit"])
    p.mark(xr_)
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
    if FIT:
        p.load(LS2)
        fit_val(fit_row(p, ER_K), "zn").emit("mulq").store(LS2)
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
    if TYRANT:                                 # (K6: a round in the anchor's legs holds him, and he stands)
        _anchored(p, ER_K, f"{le}_nt")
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
    if KICKSEND:
        # K3 (the player, 2026-12-07, of the flip's kicks that TND_KICKDIR made four: they should "better communicate the
        # direction of damage"). THE KICK SENDS WHERE IT KICKS: not straight out from him but the way his flip throws
        # him (evx, evz, set when the flip began: forward, back, to either side on his cross) -- forward flip forward,
        # side flips to that side, the back flip back (and up: below, at the lift). The same damage, the same speed.
        # TND_KICKSEND=1; unset, as it was. (test_y_in_the_boxers_flip_is_the_sweep holds the send radial: with this on
        # its `out > 0.97` is expected to fail -- by design, not edited.)
        if FILM:                          # (not under his title film)
            p.load(OLDF).emit(f"jz {ks_}_nf", f"jmp {ks_}_r")
            p.mark(f"{ks_}_nf")
        p.load(F["evx"]).load(F["evz"]).emit("or", f"jz {ks_}_r")
        p.load(F["evx"]).store(W["qx"]).load(F["evz"]).store(W["qz"])
        p.mark(f"{ks_}_r")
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
if KIN_DRIVE:
    KDA = cart.var("kin_drive_a")

def _over_weight():
    p.push(int(INVM_T)).load(HK).emit("add", "loadi", "mulq")
    p.push(int(INVW_T) - INVW_LO).load(_wn).emit("add", "loadi", "mulq")
p.push(int(KNOCK_T)).load(HM).emit("add", "loadi")
knob(p, "knock").emit("mulq")
_over_weight()
p.push(int(ZKNOCK_T)).load(HITZ).emit("add", "loadi", "mulq")      # (P46: the body is sent; the head less; the legs hardly)
p.store(IMPV)
if KIN_DRIVE:
    # K3 (TND-INCARNATION 5, "permitted approach contribution"; his tape of 2026-12-07: 72 boxer blows thrown at 5.9
    # units a second, and the body was sent exactly as from a stand). HOW HE CAME IN IS IN THE SEND: what of his own
    # velocity goes the way the body is sent, LESS the blow's own lunge (so a blow from a stand is word for word what
    # it was), is added to the send -- and never more than half the blow's own (a jab stays a jab). Fists only: a
    # round's send is the round's. TND_DRIVE=1; unset, as it was.
    kd_ = p.label("kindrive")
    p.load(HM).push(MOVE["gun"]).emit("lt", f"jz {kd_}")
    p.load(F["vx"]).load(HDX).emit("mulq").load(F["vz"]).load(HDZ).emit("mulq", "add")
    row(PMT, HM, "lunge")
    knob(p, "lunge").emit("mulq", "sub").store(KDA)
    p.push(0).load(KDA).emit("lt", f"jz {kd_}")
    p.load(KDA).push(KIN_DRIVE_K).emit("mulq").store(KDA)
    p.load(IMPV).push(KIN_DRIVE_CAP).emit("mulq").load(KDA).emit("lt", f"jz {kd_}_c")
    p.load(IMPV).push(KIN_DRIVE_CAP).emit("mulq").store(KDA)
    p.mark(f"{kd_}_c")
    p.load(IMPV).load(KDA).emit("add").store(IMPV)
    p.mark(kd_)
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
if KICKSEND:                              # (K3, above at the sweep: the back flip's kick sends up as well as back)
    kl2_ = p.label("kicklift")
    p.load(YFKA).load(HM).push(MOVE["special"]).emit("eq", "and", f"jz {kl2_}")
    p.load(F["evk"]).push(1).emit("eq", f"jz {kl2_}")
    if FILM:
        p.load(OLDF).emit(f"jz {kl2_}_nf", f"jmp {kl2_}")
        p.mark(f"{kl2_}_nf")
    p.push(KICKSEND_LIFT)
    _over_weight()
    p.emit("add")
    p.mark(kl2_)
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
if BRIDGE:                       # (K26: the four offsets of the pose on the stack, for both halves)
    p.mark(L_BRDESC)
    p.push(SPAN).emit("mul").push(int(BANK)).emit("add")
    for cell_, step_ in ((UPPER + 1, CM_LEN[0]), (UPPER + 3, CM_LEN[1]), (LOWER + 1, CM_LEN[2]), (LOWER + 3, 0)):
        p.emit("dup").store(cell_)
        if step_:
            p.push(step_).emit("add")
    p.emit("drop", "ret")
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
if SINQ:
    p.emit(f"sinq {int(QSIN)}", "ret")
else:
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


