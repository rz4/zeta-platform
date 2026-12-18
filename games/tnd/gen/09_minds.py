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
    if CITYLOOK:                         # (the player, of city12: "game froze on me" -- bodies far apart in the city's
        for d in ("dx", "dz"):           #  streets: the square of their way wrapped. Apart on either axis: untouched)
            p.load(SH[d]).emit("abs").push(int(0.9 * ONE)).emit("lt", f"jz {sk}")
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


if SOLID:
    # ( -- touched ): SV a, b (pointers: x then z), wa, wb. Inside R the two are moved apart along the line between them by the
    # part of it that is inside, times wa for a and wb for b ((R - d) / d of the line: a table of sixteen by d^2/R^2 -- there
    # is no divider); two on one spot are parted on x.
    _k = [min(3.0, 1.0 / np.sqrt((i_ + 0.5) / 16) - 1.0) for i_ in range(16)]
    SOL_K = cart.data(Table([int(k_ * ONE) for k_ in _k]), "solid_k", borrow="auto")
    L_SOL = {r_: p.label("sol") for r_ in (SOLID_BB, SOLID_PB)}


def _sol_sub(R_):
    sk = p.label("solx")
    def at(ptr, k):
        p.load(SV[ptr])
        if k:
            p.push(k).emit("add")
    p.mark(L_SOL[R_])
    for k, d in ((0, "dx"), (1, "dz")):
        at("b", k); p.emit("loadi"); at("a", k); p.emit("loadi", "sub"); p.store(SH[d])
    if CITYLOOK:                         # (as the shove: apart on either axis, untouched -- the square wrapped, and its
        for d in ("dx", "dz"):           #  table was read 19,357 words below the memory: the city12 freeze)
            p.load(SH[d]).emit("abs").push(int(R_ * ONE)).emit("lt", f"jz {sk}_far")
    p.load(SH["dx"]).load(SH["dx"]).emit("mulq").load(SH["dz"]).load(SH["dz"]).emit("mulq", "add")
    p.emit("dup").push(int(R_ * R_ * ONE)).emit("lt", f"jz {sk}")
    p.emit("dup").push(7).emit("lt", f"jz {sk}_ok")
    p.push(int(0.02 * ONE)).store(SH["dx"])
    p.mark(f"{sk}_ok")
    p.push(int(16 / (R_ * R_) * ONE)).emit("mulq", "shr 16", "mini 15").push(int(SOL_K)).emit("add", "loadi")
    p.emit("dup").load(SH["dx"]).emit("mulq").store(SH["dx"]).load(SH["dz"]).emit("mulq").store(SH["dz"])
    for ptr, w, sgn in (("a", "wa", "sub"), ("b", "wb", "add")):
        for k, d in ((0, "dx"), (1, "dz")):
            at(ptr, k); p.emit("loadi").load(SH[d]).load(SV[w]).emit("mulq", sgn)
            at(ptr, k); p.emit("storei")
    p.push(1).emit("ret")
    p.mark(sk)
    p.emit("drop").push(0).emit("ret")
    if CITYLOOK:
        p.mark(f"{sk}_far")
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
    if SHOVEWALL:
        TCH_OLD = cart.var("touch_old", 2)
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
    if SHOVEWALL:                         # (where the body stood before the shove: its wall keeps it)
        p.load(ER_R).emit("loadi").store(TCH_OLD).load(ER_R).push(1).emit("add", "loadi").store(int(TCH_OLD) + 1)
    p.load(ER_R).store(SV["a"]).push(int(PX)).store(SV["b"])
    if SOLID:                             # (SOLID: he is put out to its edge, nine tenths his, a tenth the body's)
        p.push(int(ONE / 10)).store(SV["wa"]).push(int(ONE * 9 / 10)).store(SV["wb"])
        p.emit(f"call {L_SOL[SOLID_PB]}", f"jz {tc_}_n")
    else:
        p.push(int(ONE * 3 / 64)).store(SV["wa"]).push(int(ONE / 64)).store(SV["wb"])
        p.emit(f"call {L_SHV}", f"jz {tc_}_n")
    if SHOVEWALL:
        # (the player, 2026-12-08: "still got the tyrant in the wall" -- "i punched him out". His tape 20261208-152941:
        #  the shove keeps HIM in the street (keep_in_arena below) but moved the body it met unchecked, 3/64 a frame;
        #  the anchor, standing his ground, was leant into the south wall a unit past where any body stops, 2,128
        #  frames. The body's own step is clamped as every body's is: the step that leaves the street keeps the axis
        #  that stays on.)
        p.load(ER_R).store(KP["p"]).push(int(TCH_OLD)).store(KP["o"]).emit(f"call {L_KIA}")
    p.load(TCH_NOW).push(int(BIT_T)).load(ER_K).emit("add", "loadi", "or").store(TCH_NOW)
    p.mark(f"{tc_}_n")
    p.addi(ER_K, 1).load(ER_K).push(len(ENEMY)).emit("lt", f"jz {tc_}_end", f"jmp {tc_}_l")
    p.mark(f"{tc_}_end")
    p.load(TCH_WAS).push(-1).emit("xor").load(TCH_NOW).emit("and", f"jz {tc_}_q")     # (a touch begun this frame)
    p.set(TCH_SND, 1)
    p.mark(f"{tc_}_q")
    p.load(TCH_NOW).store(TCH_WAS)
    if SOLID:                             # SOLID: the standing bodies, each pair (not in a frozen frame, nor the title's film)
        so_ = p.label("solid")
        if FILM:
            p.load(OLDF).emit(f"jz {so_}_nf", f"jmp {so_}_end")
            p.mark(f"{so_}_nf")
        p.load(F["skip"]).load(F["stop"]).emit("or", f"jz {so_}_go", f"jmp {so_}_end")
        p.mark(f"{so_}_go")
        p.push(int(ONE / 4)).store(SV["wa"]).push(int(ONE / 4)).store(SV["wb"])
        for i_, a_ in enumerate(ENEMY):
            for b_ in ENEMY[i_ + 1:]:
                pr_ = p.label("solp")
                p.load(a_["st"]).push(1).emit("eq").load(b_["st"]).push(1).emit("eq", "and", f"jz {pr_}")
                p.push(int(a_["pos"])).store(SV["a"]).push(int(b_["pos"])).store(SV["b"])
                p.emit(f"call {L_SOL[SOLID_BB]}", "drop")
                p.mark(pr_)
        p.mark(f"{so_}_end")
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


