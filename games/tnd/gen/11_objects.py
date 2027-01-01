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
    if GLASS_ON and ROOM4:                                            # (ROOM4: ( t -- ), the same stores in the same order)
        R4G = f"{pc_}_r4g"
        p.emit(f"jmp {R4G}_over")
        p.mark(R4G)
        for a_ in (YGS, YGV):
            p.push(0).emit("over").push(int(a_)).emit("add", "storei")
        p.emit("dup").push(int(PIDX)).emit("add", "loadi", "dup", f"jz {R4G}_z")       # ( t i )
        p.push(1).emit("sub", "dup").push(spec.OL_MAX).emit("lt", f"jz {R4G}_x")
        p.push(spec.VIS_BASE).emit("add", f"jmp {R4G}_r")
        p.mark(f"{R4G}_x")
        p.push(spec.VISX_BASE - spec.OL_MAX).emit("add")
        p.mark(f"{R4G}_r")
        p.emit("loadi").push(GLASS_MIN - 1).emit("swap", "lt")                         # ( t s )
        p.emit("swap")                                                                   # ( s t )
        for a_ in (YGS, YGV):
            p.emit("over", "over").push(int(a_)).emit("add", "storei")
        p.emit("swap")                                                                   # ( t s )
        if WATCH_ON:
            p.emit(f"jz {R4G}_w")
            p.emit("dup").push(int(PIDX)).emit("add", "loadi", "shl 1").push(spec.PERC_BASE - 2).emit("add", "loadi").store(PT2)
            p.load(PT2).push(255).emit("and", f"jz {R4G}_e")
            p.load(PT2).emit("shr 8").push(255).emit("and").push(158).emit("swap", "lt", f"jz {R4G}_c")
            p.mark(f"{R4G}_e")
            p.push(2).emit("over").push(int(YGV)).emit("add", "storei", f"jmp {R4G}_w")
            p.mark(f"{R4G}_c")
            p.load(PT2).push(255).emit("and").load(PT2).emit("shr 8").push(255).emit("and", "add")
            p.push(160).emit("sub", "abs").push(2 * WATCH_HALF).emit("lt", f"jz {R4G}_w")
            p.push(3).emit("over").push(int(YGV)).emit("add", "storei")
            p.mark(f"{R4G}_w")
            p.emit("drop", "ret")
        else:
            p.emit("drop", "drop", "ret")
        p.mark(f"{R4G}_z")
        p.emit("drop", "drop", "ret")
        p.mark(f"{R4G}_over")
        for k_ in range(len(ENEMY)):
            p.push(k_).emit(f"call {R4G}")
    if GLASS_ON and not ROOM4:                                        # (VI-1/2: who the last paint showed, and where, kept)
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
    if ROOM4:                                                         # (ROOM4: ( t -- ), as each body's piece did)
        R4N = f"{pc_}_r4n"
        p.emit(f"jmp {R4N}_over")
        p.mark(R4N)
        p.push(0).emit("over").push(int(PNEAR)).emit("add", "storei")
        p.emit("dup").push(int(PIDX)).emit("add", "loadi", f"jz {R4N}_x")
        p.emit("dup").push(int(PIDX)).emit("add", "loadi", "shl 1").push(spec.PERC_BASE - 1).emit("add", "loadi").push(0).emit("swap", "lt")
        p.emit("over").push(int(PNEAR)).emit("add", "storei")
        p.mark(f"{R4N}_x")
        p.emit("drop", "ret")
        p.mark(f"{R4N}_over")
    for k_ in range(len(ENEMY)):                                      # (who had a pixel in last frame's window)
        if ROOM4:
            p.push(k_).emit(f"call {R4N}")
            continue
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
if ROOMLIGHT:
    rl_ = p.label("roomlight")
    p.load(OLDF).emit(f"jz {rl_}_live")
    if os.environ.get("TND_REPLAY") == "1" and os.environ.get("TND_LADDER") == "1":
        p.load(MRPL).emit(f"jz {rl_}_dim")
        p.set(RLW, 0).emit(f"jmp {rl_}")                                 # (REPLAY: the record at its own light)
        p.mark(f"{rl_}_dim")
    if os.environ.get("TND_HUDSTYLE") == "1":                            # (HUDSTYLE: his film a memory, dimmer behind the mark)
        p.set(RLG, 14).emit(f"jmp {rl_}_w")
    else:
        p.set(RLW, 0).emit(f"jmp {rl_}")                                 # (his film: as it was)
    p.mark(f"{rl_}_live")
    p.load(MUZT).emit(f"jz {rl_}_d")
    p.set(RLG, 31).emit(f"jmp {rl_}_w")                                  # (the shot: lit whole)
    p.mark(f"{rl_}_d")
    # (and back, a level a frame, to where the room stands: RL_DIM -- in slowed time RL_SLOW more, his word on the
    #  Pocket: "on the slow mo can we make it just slighlty less dark")
    if SETTINGS:                                                         # (SETTINGS: ROOM LIGHT and SLOW LIGHT)
        p.load(SLOWON).push(0).emit("eq", "push 1", "xor").load(SETW).emit("shr 7").push(30).emit("and", "mul")
        p.load(SETW).emit("shr 3").push(30).emit("and").push(12).emit("add", "add")
    else:
        p.load(SLOWON).push(0).emit("eq", "push 1", "xor").push(RL_SLOW).emit("mul").push(RL_DIM).emit("add")
    p.load(RLG).emit("sub", "maxi -1", "mini 1").load(RLG).emit("add").store(RLG)
    p.mark(f"{rl_}_w")
    if DEATHANIM:
        # DEATHANIM: he is down -- the room floods crimson (green and blue gone in a dozen frames) and its red drains to
        # dark by DEATH_LEN. RLB is the green and blue's level (the red's is RLG); alive they are one.
        rd_ = f"{rl_}_dead"
        p.load(RLG).store(RLB)
        p.load(F["dead"]).emit(f"jz {rd_}")
        p.push(30).load(F["dead"]).emit("shr 2", "sub", "maxi 3").store(RLG)
        p.load(RLG).load(F["dead"]).emit("mini 14", "shl 1", "sub", "maxi 1").store(RLB)
        p.mark(rd_)
        p.load(RLB).push32((1 << 22) | (1 << 17)).emit("mul").load(RLG).emit("shl 27", "or").push(spec.OBJ_OTINT).emit("or").store(RLW)
    else:
        p.load(RLG).push32((1 << 27) | (1 << 22) | (1 << 17)).emit("mul").push(spec.OBJ_OTINT).emit("or").store(RLW)
    _fog = PAL_FOG if PAL_NEON else 0x6A2420                             # (the fog by the same level: ch * (g + 1) / 32)
    p.push(0)
    for sh_ in (16, 8, 0):
        p.load(RLG if (sh_ == 16 or not DEATHANIM) else RLB).push(1).emit("add")
        if ARENAS:                                                      # (ARENAS: the arena's own dusk)
            p.load(AR_FOG)
            if sh_:
                p.emit(f"shr {sh_}")
            p.push(255).emit("and", "mul", "shr 5")
        else:
            p.push((_fog >> sh_) & 255).emit("mul", "shr 5")
        if sh_:
            p.emit(f"shl {sh_}")
        p.emit("or")
    if os.environ.get("TND_SKYCLEAR") == "1":
        # SKYCLEAR (the player, of the tutorial's window on build 116: "theres black corners on the top of the window, i
        # think i saw them too when doing uppercuts in gameplay"): the sky is ONE TRIANGLE (P21b), apex up, and past its
        # sloping sides the frame is the clear's constant, near black -- seen when the lens tips up, and at once in a
        # half-size view, which shows twice as far each way. The clear is laid in the fog's own colour (spec.CLEAR_SET;
        # | 1: zero would mean the constant). No face, no depth, no owner changes: the glass the enemies read is the same.
        if MAT:
            # (THE ROOM'S MATERIAL: the clear has no owner, so no material -- and a sky the curve does not reach
            #  stands lighter than the fogged town against it, a horizon again. The clear is laid in the fog's colour
            #  AS THE CURVE LEAVES IT: each channel's level looked up in material 1's row, here, once a frame.)
            p.emit("dup").store(MAT_CS).push(0)
            for sh_, f_ in ((16, 10), (8, 5), (0, 0)):
                p.load(MAT_CS).emit(f"shr {sh_ + 3}", "push 31", "and").push(int(MAT_T)).emit("add", "loadi")
                p.emit(f"shr {f_}", "push 31", "and", f"shl {sh_ + 3}", "or")
            p.push(1).emit("or")
        else:
            p.emit("dup").push(1).emit("or")
        if os.environ.get("TND_MENUCLEAN") == "1":
            # MENUCLEAN (the player, 2026-12-11, of flip6: "the shading from the fog, slowmow and all that bleed into the
            # menus"). The pause's page is laid over the clear, and the clear was the fog's colour AS THE ROOM'S LIGHT
            # HAD IT when he paused -- a flash, a death, a dim -- so the page's ground was whatever the fight left. In
            # the pause it is one colour: the fog's at the room's resting light (through the room's curve, if it has one).
            _pc = [((_fog >> sh_) & 255) * (RL_DIM + 1) // 32 for sh_ in (16, 8, 0)]
            if MAT:
                _pc = [(_lv(c_ >> 3, k_) >> 3) << 3 for k_, c_ in enumerate(_pc)]
            p.load(PZF).emit(f"jz {rl_}_pc").emit("drop").push32(_pc[0] << 16 | _pc[1] << 8 | _pc[2] | 1)
            if STREETMAP:                    # (the city's pause is its map: on black -- the pause's own colour dulled every region)
                p.load(CITYF).emit(f"jz {rl_}_pc").emit("drop").push(1)
            p.mark(f"{rl_}_pc")
        if os.environ.get("TND_GROUND") == "1" and os.environ.get("TND_SKY", "1") != "0":
            # (his "stronger red square on the bottom corners": a floor face with a corner so near the lens that it
            #  falls past the guard band is not drawn -- the machine's rule -- and behind it is the clear, which SKYCLEAR
            #  made the fog's. The sky's corners want the fog's colour only when the lens tips up or the picture is a
            #  view; while the lens looks ten or more DOWN and there is no view the clear is the constant it was, near
            #  black, the floor's own dark.)
            p.load(spec.CAM_PITCH).push(10).emit("sub").push(1023).emit("and").push(502).emit("lt")
            # (...and not in the pause, whose page is laid over the clear -- this code is the pause's program's too)
            p.load(spec.CAM_ORTHO).push(0).emit("eq", "and").load(PZF).push(0).emit("eq", "and", "push 1", "xor", "mul")
        p.store(spec.CLEAR_SET)
    if DITHER:                              # (THE FOG, DITHERED: a bit over the colour)
        p.push32(spec.FOG_DITHER).emit("or")
        if DITHER_FLIP:                     # (build 121: the pattern turned over on odd frames -- his "checkboarding")
            p.load(spec.REG_FRAME).push(1).emit("and", "shl 25", "or")
    p.store(spec.FOG_RGB)
    p.mark(rl_)
_RLM = (1 << spec.OBJ_MAT_SHIFT) if MAT else 0          # (THE ROOM'S MATERIAL: what the room's light tints names it)
_RLF = (lambda fl_: (f"load {RLW}", f"push {fl_ | _RLM}", "or")) if ROOMLIGHT else (lambda fl_: fl_ | _RLM)
_SMK = p.label("sectormap") if (PAUSEFIX and CITYBOX) else None
if _SMK:                                         # (PAUSEFIX: the pause's page lists no world, perceives nothing, eases nothing:
    #  the sector map's frame goes to the frame's end, its list untouched; any other to the black page's emptying.
    #  The audit (swarm/audit/pausediff.py, his tape 20261215-220749): behind the menu the bodies' seen and the
    #  glass's answers changed in 34-40 of his 52 pauses -- the first frames back fought by them -- and the lean eased)
    if SECTORMAP:                                # (the map's lens at any depth: its zoom)
        pz.load(spec.CAM_ORTHO).emit(f"jz {_SMK}_bk")
    else:
        pz.load(spec.CAM_ORTHO).push32(CZ_MAPZO).emit("eq", f"jz {_SMK}_bk")
    if PERC_ON:
        pz.set(GSTALE, 1)                        # (the map's frame paints no world: the glass's answers kept, as the black page's)
    pz.emit(f"jmp {_SMK}")
p.set(YCF, 0)
pf_ = p.label("pfloor")
p.push(int(PAL_FT)).store(YBJ)
p.mark(pf_)
p.load(YBJ).emit("loadi").store(VIS["cx"]).load(YBJ).push(1).emit("add", "loadi").store(VIS["cz"])
p.push(int(round((PIECE_CY - 2.15) * ONE))).store(VIS["cy"]).push(int(round(PIECE_R * ONE))).store(VIS["r"])
p.emit(f"call {L_VIS}", f"jz {pf_}_n")
# TND_FLOORFIX (2027-01-01): THE PLAZA'S FLOOR STOOD WHERE THE LENS WAS NOT. L_VIS leaves vis_cx, vis_cz as the sphere's
# place LESS THE LENS'S (its first two stores), and the tile was listed at those cells after the call: each tile drawn at
# its place minus the lens's, so the floor slid away under a lens off the plaza's middle and its edge crossed the glass's
# foot -- the hole the clear showed through (his "black on the bottom border", P103; his "stronger red square on the
# bottom corners", 2026-12-11; the sky experiment's red foot). Read on the law's machine, his Forge at frame 1700: lens
# at x 13.43, the seven tiles listed at -29.43, -13.43, 2.57. "1": a tile is listed at its own place, from its table.
if os.environ.get("TND_FLOORFIX") == "1":
    p.object(NOBJ, PAL_FM, (f"load {int(YBJ)}", "loadi"), 0, (f"load {int(YBJ)}", "push 1", "add", "loadi"), 0, _RLF(spec.OBJ_CULL))
else:
    p.object(NOBJ, PAL_FM, (f"load {int(VIS['cx'])}",), 0, (f"load {int(VIS['cz'])}",), 0, _RLF(spec.OBJ_CULL))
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
# ROOM1 (polish, 2026-12-09: the game's program was 65 words short of the polish items): THE TOWN'S PIECES BY ONE
# ROUTINE. Each piece was its own 30-odd words, the same but for its place and its bit; now each is its three numbers
# and a call, and the routine does what each did, in the same order of what it leaves in memory. TND_ROOM1=1.
ROOM1 = PALACE and os.environ.get("TND_ROOM1") == "1" and TOWN_CART and TOWN_FOG
if ROOM1:
    L_TSUB = p.label("townsub")
    p.emit(f"jmp {L_TSUB}_over")
    p.mark(L_TSUB)                                           # ( bit tz tx -- ): stored in the order each piece stored them
    p.store(VIS["cx"]).store(VIS["cz"])                      # (the seal folds every store, in order)
    p.push(int(round((PIECE_CY - 2.15) * ONE))).store(VIS["cy"]).push(int(round(PIECE_R * ONE))).store(VIS["r"])
    p.emit(f"call {L_VIS}", f"jz {L_TSUB}_no")
    p.load(VIS["zc"]).load(TWF).emit("lt", f"jz {L_TSUB}_no")
    p.load(VIS["zc"]).push(int(TOWN_NEAR * ONE)).emit("lt", f"jz {L_TSUB}_far")
    p.load(TWN).emit("or").store(TWN).emit("ret")
    p.mark(f"{L_TSUB}_far")
    p.load(TWR).emit("or").store(TWR).emit("ret")
    p.mark(f"{L_TSUB}_no")
    p.emit("drop", "ret")
    p.mark(f"{L_TSUB}_over")
if ARENAS:                                       # (ARENAS: where each tile stands is the block's row, not the program's)
    ta_ = p.label("artile")
    assert ROOM1
    TWV, TWC, TWI, TWP, TWD = (cart.var("town_" + n_) for n_ in ("verts", "faces", "i", "at", "head"))
    if CITYSEAM:
        # (THE CITY, SEAMLESS: the twelve rows about him, made again when he is nearer another corner of the nodes; and
        #  whether another plaza is a node nearer than the block's -- the game's own frame only: the pause stands still)
        g_ = p_main
        sm_ = g_.label("cityseam")
        if CITYPAGE:                             # (the city's page only: the Forge's runs no city)
            g_.load(PAGEC).emit(f"jz {sm_}_x")
        g_.load(CITYF).emit(f"jz {sm_}_x")
        g_.push(CY_BASE - 1).load(AR_IDX).emit("lt", f"jz {sm_}_x")
        if CITYBOX:                                  # (CITYBOX: and no more than its last -- the film's state lies here at boot)
            g_.load(AR_IDX).push(CY_BASE + len(CITY2.anchors)).emit("lt", f"jz {sm_}_x")
        # (the fog: the block's coming leaves it; each channel a step a frame toward the plaza's -- four seconds at most)
        if CITYBOX:
            g_.load(CZ_OWN).emit("shr 24", "push 7", "and")
        else:
            g_.load(AR_IDX).push(CZ_PT - CY_BASE).emit("add", "loadi", "shr 8")
        if CITYBOX:                              # (CITYBOX: the plaza's district's air, chosen in the program)
            for i_, a_ in enumerate(CZ_AIR):
                g_.emit("dup").push(i_).emit("eq", f"jz {sm_}_air{i_}")
                g_.emit("drop").push32(a_).emit(f"jmp {sm_}_aird")
                g_.mark(f"{sm_}_air{i_}")
            g_.emit("drop").push32(CZ_AIR[0])
            g_.mark(f"{sm_}_aird")
        g_.store(CZ_T)
        g_.push(0)
        for sh_ in (16, 8, 0):
            fq_ = g_.label("fogstep")
            sx_ = (f"shr {sh_}",) if sh_ else ()
            g_.load(CZ_T).emit(*sx_, "push 255", "and").store(CZ_P)                       # (the plaza's)
            g_.load(AR_FOG).emit(*sx_, "push 255", "and")                                   # (the glass's)
            g_.emit("dup").load(CZ_P).emit("lt", f"jz {fq_}_u")
            g_.push(1).emit("add", f"jmp {fq_}")
            g_.mark(f"{fq_}_u")
            g_.emit("dup").load(CZ_P).emit("swap", "lt", f"jz {fq_}")
            g_.push(1).emit("sub")
            g_.mark(fq_)
            if sh_:
                g_.emit(f"shl {sh_}")
            g_.emit("or")
        g_.store(AR_FOG)
        if CITYLOOK:
            g_.load(CZ_CD).emit(f"jz {sm_}_cd")
            g_.addi(CZ_CD, -1)
            g_.mark(f"{sm_}_cd")
        # (THE GOAL, every frame: he stands in the city's far end -- the run is over: dark, and the judgment)
        (g_.load(CZ_OWN) if CITYBOX else g_.load(AR_IDX).push(CZ_PT - CY_BASE).emit("add", "loadi")).store(CZ_T)
        g_.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_T).push(CZ_PLM).emit("and", "add")
        g_.push(PX0 + CZ_GOAL[0] // 2).emit("eq")
        g_.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_T).emit(f"shr {CZ_PLS}", f"push {CZ_PLM}", "and", "add")
        g_.push(PY0 + CZ_GOAL[1] // 2).emit("eq", "and").load(F["dead"]).emit("push 0", "eq", "and")
        if CITYPAGE:
            g_.load(OLDF).emit("push 0", "eq", "and")                                              # (not the title's walker)
        g_.emit(f"jz {sm_}_ng")
        g_.set(F["dead"], (DEATH_LEN if DEATHANIM else 30) - 2)
        g_.mark(f"{sm_}_ng")
        if CITYLOOK:
            # CITYDRIFT (the player: "make the default film at start be the camera walk through of the city"; asked,
            # "Until something is recorded"): THE TITLE'S WALKER. On the city's page, the title's own stretch playing (no
            # record of his to show), he is not drawn and nobody stands: he is the lens's dolly. He walks the street's
            # middle at 0.07 a frame; at a node's middle the frame's hash picks on -- straight one time in two, else a
            # side first -- never back but at a dead end. The lens follows as it follows him.
            dv_ = g_.label("drift")
            g_.set(CZ_DRV, 0)
            g_.load(OLDF).emit(f"jz {dv_}")
            g_.load(FLM).push(3).emit("eq", f"jz {dv_}")
            g_.set(CZ_DRV, 1)
            for e_ in ENEMY:
                g_.set(e_["st"], 0)
            g_.set(F["vx"], 0).set(F["vz"], 0).set(F["py"], 0).set(F["pvy"], 0)
            g_.set(FPD, 0).set(FR, 0x7FFF).set(FT, 0).set(YFL, 0)   # (the stretch beneath: no pad, no next run, no end)
            _ctr = {PZ: lambda: g_.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}", f"shl {TSH}").push32(int(OXA * ONE)).emit("sub"),
                    PX: lambda: g_.push32(int(OYA * ONE)).push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}", f"shl {TSH}", "sub")}
            SPD_ = int(0.07 * ONE)
            for d_, (c_, sg_) in enumerate(((PX, -1), (PZ, 1), (PX, 1), (PZ, -1))):
                o_ = PZ if c_ is PX else PX
                g_.load(CZ_DR).push(d_).emit("eq", f"jz {dv_}_n{d_}")
                _ctr[o_](); g_.store(o_)                                                            # (the street's middle)
                _ctr[c_](); g_.store(CZ_T)
                (g_.load(c_).load(CZ_T) if sg_ > 0 else g_.load(CZ_T).load(c_)).emit("sub").store(CZ_C)   # (q: behind the middle < 0)
                g_.push(-SPD_ - 1).load(CZ_C).emit("lt").load(CZ_C).push(0).emit("lt", "and", f"jz {dv_}_m{d_}")
                g_.load(CZ_T).store(c_).emit(f"jmp {dv_}_at")                                      # (at the middle: on)
                g_.mark(f"{dv_}_m{d_}")
                g_.load(c_).push(sg_ * SPD_).emit("add").store(c_).emit(f"jmp {dv_}_y")
                g_.mark(f"{dv_}_n{d_}")
            g_.emit(f"jmp {dv_}_y")
            g_.mark(f"{dv_}_at")
            g_.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").store(CZ_TX)
            g_.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}", "shl 4").load(CZ_TX).emit("add")
            g_.push(int(CMAP)).emit("add", "loadi").store(CZ_DB)                                    # (the node's word)
            # (the order of the ways tried, two bits each, by the frame's hash: on, a side, the other, back)
            g_.load(spec.REG_FRAME).push32(0x9E3779B1).emit("mul", "shr 30").push(3).emit("and").store(CZ_I)
            g_.push(0b10110100)
            for r_, pat_ in ((1, 0b10011100), (2, 0b10110001), (3, 0b10010011)):
                g_.load(CZ_I).push(r_).emit("eq", f"jz {dv_}_p{r_}")
                g_.emit("drop").push(pat_)
                g_.mark(f"{dv_}_p{r_}")
            g_.store(CZ_P).set(CZ_A, 0)
            g_.mark(f"{dv_}_try")
            g_.load(CZ_DR).load(CZ_P).push(3).emit("and", "add").push(3).emit("and").store(CZ_I)   # (the way to try)
            g_.load(CZ_DB).store(CZ_KB).load(CZ_I).store(CZ_T)
            g_.mark(f"{dv_}_sh")
            g_.load(CZ_T).emit(f"jz {dv_}_sd")
            g_.load(CZ_KB).emit("shr 2").store(CZ_KB).addi(CZ_T, -1).emit(f"jmp {dv_}_sh")
            g_.mark(f"{dv_}_sd")
            g_.load(CZ_KB).push(3).emit("and", f"jz {dv_}_no")
            g_.load(CZ_I).store(CZ_DR).emit(f"jmp {dv_}_y")
            g_.mark(f"{dv_}_no")
            g_.load(CZ_P).emit("shr 2").store(CZ_P).addi(CZ_A, 1)
            g_.load(CZ_A).push(4).emit("lt", f"jz {dv_}_y", f"jmp {dv_}_try")
            g_.mark(f"{dv_}_y")
            g_.push(1).load(CZ_DR).emit("sub").push(3).emit("and", "shl 8").emit("dup").store(YAW).store(HEAD)   # (his way: the lens's)
            g_.mark(dv_)
        g_.load(PZ).push32(int((OXA + TILE) * ONE)).emit("add", f"shr {TSH}").store(CZ_A)      # (the corner he is nearest)
        g_.push32(int((OYA + TILE) * ONE)).load(PX).emit("sub", f"shr {TSH}").store(CZ_C)
        g_.load(CZ_A).load(CZ_C).emit("shl 8", "or", "dup").load(CZ_ANC).emit("eq", f"jz {sm_}_new")
        g_.emit("drop", f"jmp {sm_}_x")
        g_.mark(f"{sm_}_new")
        g_.store(CZ_ANC).set(CZ_I, 0).push(AR_TOWN).store(CZ_P)
        g_.mark(f"{sm_}_r")
        g_.load(CZ_I).emit("dup", "shr 1", "xor").push(5).emit("and", f"jz {sm_}_nx")              # (a corner of the 4 x 4: none)
        g_.load(CZ_I).push(3).emit("and").load(CZ_A).emit("add").push(2).emit("sub").store(CZ_TX)
        g_.load(CZ_I).emit("shr 2").load(CZ_C).emit("add").push(2).emit("sub").store(CZ_TY)
        g_.load(CZ_TX).load(CZ_TY).emit("or").push32(0xFFFFFFF0).emit("and", f"jz {sm_}_on")
        g_.mark(f"{sm_}_off")
        g_.push32(_FARROW[0]).load(CZ_P).emit("storei")                                       # (off the map: never in sight)
        g_.push32(_FARROW[1]).load(CZ_P).push(1).emit("add", "storei", f"jmp {sm_}_adv")
        g_.mark(f"{sm_}_on")
        if CITYBOX:                              # (CITYBOX: past the city's edge the window's words have no sides)
            g_.load(CZ_TY).emit("shl 4").load(CZ_TX).emit("add").push(int(CMAP)).emit("add", "loadi").push(255).emit("and", f"jz {sm_}_off")
        g_.push32(int(OYA * ONE)).load(CZ_TY).emit(f"shl {TSH}", "sub").load(CZ_P).emit("storei")
        g_.load(CZ_TX).emit(f"shl {TSH}").push32(int(OXA * ONE)).emit("sub").load(CZ_P).push(1).emit("add", "storei")
        g_.load(CZ_TY).emit("shl 4").load(CZ_TX).emit("add").push(int(CMAP)).emit("add", "loadi").store(CZ_T)
        if CITYLOOK:
            g_.load(CZ_T).store(CZ_DB)                                                      # (the node's word, kept)
        g_.load(CZ_T).emit("shr 8").push(YAWM if CITYBOX else 1023).emit("and").load(CZ_P).push(4).emit("add", "storei")
        g_.load(CZ_T).emit("shr 18").push(31).emit("and").push(CZ_KTW).emit("add", "loadi").store(CZ_T)
        g_.load(CZ_T).push(0x3FFF).emit("and").load(CZ_P).push(2).emit("add", "storei")
        g_.load(CZ_T).emit("shr 14").push(0x3FFF).emit("and")
        if CITYLOOK:                                     # (CITYLOOK: and its district, and whether it rises a storey --
            g_.load(CZ_DB).emit("shr 23").push(7 if CITYBOX else 15).emit("and", "shl 16", "or")       #  the node's own word's: the same
            for sh_ in (2, 9, 18, 23):                                                   #  from any plaza's frame)
                g_.load(CZ_DB).emit(f"shr {sh_}")
            g_.emit("xor", "xor", "xor").push(1).emit("and", "shl 20", "or")
        g_.load(CZ_P).push(3).emit("add", "storei")
        g_.mark(f"{sm_}_adv")
        g_.load(CZ_P).push(5).emit("add").store(CZ_P)
        g_.mark(f"{sm_}_nx")
        g_.addi(CZ_I, 1).load(CZ_I).push(16).emit("lt", f"jz {sm_}_k0", f"jmp {sm_}_r")
        g_.mark(f"{sm_}_k0")
        # (his node, the city's own: twice it, against twice each plaza's middle -- the sum of the two ways)
        g_.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").store(CZ_TX)
        g_.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").store(CZ_TY)
        (g_.load(CZ_OWN) if CITYBOX else g_.load(AR_IDX).push(CZ_PT - CY_BASE).emit("add", "loadi")).store(CZ_T)
        g_.load(CZ_TX).load(CZ_T).push(CZ_PLM).emit("and", "add").push(PX0).emit("sub", "shl 1").store(CZ_TX)
        g_.load(CZ_TY).load(CZ_T).emit(f"shr {CZ_PLS}", f"push {CZ_PLM}", "and", "add").push(PY0).emit("sub", "shl 1").store(CZ_TY)
        g_.push32(0x7FFFFFFF).store(CZ_DB).set(CZ_I, 0)
        if CITYBOX:
            g_.set(CZ_SB, 0).push(CZ_PT).store(CZ_WP)
        g_.mark(f"{sm_}_k")
        if CITYBOX:                                      # (three places a word: a new word every third)
            g_.load(CZ_SB).emit(f"jz {sm_}_ld")
            g_.load(CZ_WD).emit("shr 10").store(CZ_WD).emit(f"jmp {sm_}_dc")
            g_.mark(f"{sm_}_ld")
            g_.load(CZ_WP).emit("loadi").store(CZ_WD).addi(CZ_WP, 1)
            g_.mark(f"{sm_}_dc")
            g_.addi(CZ_SB, 1).load(CZ_SB).push(3).emit("eq", f"jz {sm_}_s3")
            g_.set(CZ_SB, 0)
            g_.mark(f"{sm_}_s3")
            g_.load(CZ_WD).emit("dup", "push 31", "and", "shl 1", "swap", "shr 5", "push 31", "and", "shl 7", "or").store(CZ_P)
        else:
            g_.push(CZ_PT).load(CZ_I).emit("add", "loadi").store(CZ_P)
        g_.load(CZ_TX).load(CZ_P).push(CZ_PLM).emit("and", "shl 1", "sub").push(1).emit("sub", "abs")
        g_.load(CZ_TY).load(CZ_P).emit(f"shr {CZ_PLS}", f"push {CZ_PLM}", "and", "shl 1", "sub").push(1).emit("sub", "abs", "add")
        for c_, sh_ in ((CZ_TX, (f"push {CZ_PLM}", "and")), (CZ_TY, (f"shr {CZ_PLS}", f"push {CZ_PLM}", "and"))):              # (its turned map holds him, a node in?)
            g_.load(c_).load(CZ_P).emit(*sh_, "shl 1", "sub", "dup").push(2 * (1 - PX0) - 1).emit("swap", "lt", "swap")
            g_.push(2 * (CS - 2 - PX0) + 1).emit("lt", "and")
        g_.emit("and", f"jz {sm_}_fa", f"jmp {sm_}_ok")
        g_.mark(f"{sm_}_fa")
        g_.emit("drop").push32(0x3FFFFFFF)                                                   # (not: never its block)
        g_.mark(f"{sm_}_ok")
        g_.load(CZ_I).push(CY_BASE).emit("add").load(AR_IDX).emit("eq", f"jz {sm_}_nc")
        g_.emit("dup").store(CZ_T)                                                             # (the block's own plaza)
        g_.mark(f"{sm_}_nc")
        g_.emit("dup").load(CZ_DB).emit("lt", f"jz {sm_}_nb")
        g_.store(CZ_DB).load(CZ_I).store(CZ_KB)
        if CITYBOX:
            g_.load(CZ_P).store(CZ_BW)                   # (CITYBOX: the best one's word, for the turn)
        g_.emit(f"jmp {sm_}_kn")
        g_.mark(f"{sm_}_nb")
        g_.emit("drop")
        g_.mark(f"{sm_}_kn")
        g_.addi(CZ_I, 1).load(CZ_I).push(len(_CZP)).emit("lt", f"jz {sm_}_ke", f"jmp {sm_}_k")
        g_.mark(f"{sm_}_ke")
        g_.load(CZ_DB).push(1).emit("add").load(CZ_T).emit("lt", f"jz {sm_}_x")              # (nearer at all: its block -- a
        #  way between two as short as three nodes turned only once he stood in the next plaza, and its floor came in)
        g_.load(CZ_KB).push(1).emit("add").store(CZ_RB)
        g_.mark(f"{sm_}_x")
        if CITYLOOK:
            # PATROL (the player, 2026-12-14: "allow enemies to wander the streets"; asked, "Patrols": a few bodies walk the
            # streets near you and attack when they see you). On the city's page, the courtyards' fights none, nobody
            # standing, the streets' wait over, and he in a street (no side of his node opens into a plaza): the street
            # he faces, if it goes on two nodes, sends three -- stood at the far node's middle, one behind another, facing
            # him, awake. Then the streets wait fifteen seconds.
            pq_ = g_.label("patrol")
            g_.load(PAGEC).emit(f"jz {pq_}")
            if NOFOES:
                g_.emit(f"jmp {pq_}")
            g_.load(OLDF).emit(f"jz {pq_}_t", f"jmp {pq_}")                                         # (not under the title)
            g_.mark(f"{pq_}_t")
            g_.push(CY_BASE - 1).load(AR_IDX).emit("lt", f"jz {pq_}")
            if CITYBOX:                                  # (CITYBOX: and no more than its last -- the film's state lies here at boot)
                g_.load(AR_IDX).push(CY_BASE + len(CITY2.anchors)).emit("lt", f"jz {pq_}")
            if not FOGSWARM:
                g_.load(CZ_CD).emit(f"jz {pq_}_c", f"jmp {pq_}")
                g_.mark(f"{pq_}_c")
            g_.load(CZ_FON).emit(f"jz {pq_}_f", f"jmp {pq_}")
            g_.mark(f"{pq_}_f")
            if GANG6_TRUE:                       # (one loop: the fog's, and whether any stands -- CZ_SB)
                assert CITYBOX and all(int(e_["st"]) == int(e_["pos"]) + 5 for e_ in ENEMY)
                g_.set(CZ_SB, 0).set(CZ_C, 0)
                g_.mark(f"{pq_}_gl")
                g_.push(int(YREC)).load(CZ_C).emit("add", "loadi").store(CZ_WP)
                for o_, me_ in ((0, PX), (1, PZ)):
                    g_.load(CZ_WP)
                    if o_:
                        g_.push(o_).emit("add")
                    g_.emit("loadi").load(me_).emit("sub", "abs").push32(int(48.0 * ONE)).emit("lt", f"jz {pq_}_gg")
                g_.emit(f"jmp {pq_}_gk")
                g_.mark(f"{pq_}_gg")
                g_.push(0).load(CZ_WP).push(5).emit("add", "storei")
                g_.mark(f"{pq_}_gk")
                if FOGSWARM:                     # (FOGSWARM: OUT in the streets FOGSWARM_OUT frames, it begins to sink at once)
                    g_.push(int(YOUT)).load(CZ_C).emit("add", "loadi", f"jz {pq_}_gw")
                    g_.load(CZ_WP).push(12).emit("add", "loadi").store(CZ_T)
                    g_.load(CZ_T).push(FOGSWARM_OUT).emit("lt", f"jz {pq_}_gx", f"jmp {pq_}_gw")
                    g_.mark(f"{pq_}_gx")
                    g_.load(CZ_T).push(OUT_FOR - SINK_T).emit("lt", f"jz {pq_}_gw")
                    g_.push(OUT_FOR - SINK_T).load(CZ_WP).push(12).emit("add", "storei")
                    g_.mark(f"{pq_}_gw")
                g_.load(CZ_WP).push(5).emit("add", "loadi", f"jz {pq_}_gn")
                g_.set(CZ_SB, 1)
                g_.mark(f"{pq_}_gn")
                g_.addi(CZ_C, 1).load(CZ_C).push(len(ENEMY)).emit("lt", f"jz {pq_}_ge", f"jmp {pq_}_gl")
                g_.mark(f"{pq_}_ge")
                if FOGSWARM:                     # (FOGSWARM: the loop every street frame -- the dead give way while the streets wait)
                    g_.load(CZ_CD).emit(f"jz {pq_}_c", f"jmp {pq_}")
                    g_.mark(f"{pq_}_c")
            for e_ in ([] if GANG6_TRUE else ENEMY):   # (no courtyard's fight: a body three nodes off is gone, into the fog --
                fo_ = f"{pq_}_g{e_['k']}"        #  none is left behind out where the streets lose it)
                for o_, me_ in ((0, PX), (1, PZ)):
                    g_.load(int(e_["pos"]) + o_).load(me_).emit("sub", "abs").push32(int(48.0 * ONE)).emit("lt", f"jz {fo_}")
                g_.emit(f"jmp {fo_}_k")
                g_.mark(fo_)
                g_.set(e_["st"], 0)
                g_.mark(f"{fo_}_k")
            if CITYBOX:
                # GANGS (the player, of city18: "7 visible at time but the streets containing alot more"): the streets
                # send a GANG -- three at first, as before; then, while any of it stands and some are left (CZ_DR, the
                # title's walker's cell: the title has none), one more each 45 frames into a body that is gone, from
                # behind him or round a side first; spent, the streets wait fifteen seconds
                assert all(e_["k"] == i_ for i_, e_ in enumerate(ENEMY))
                if not GANG6_TRUE:
                    g_.set(CZ_SB, 0)
                for e_ in ([] if GANG6_TRUE else ENEMY):
                    g_.load(e_["st"]).emit(f"jz {pq_}_e{e_['k']}")
                    g_.set(CZ_SB, 1)
                    g_.mark(f"{pq_}_e{e_['k']}")
                g_.load(CZ_SB).emit(f"jz {pq_}_new")
                g_.load(CZ_DR).emit(f"jz {pq_}", f"jmp {pq_}_srch")
                g_.mark(f"{pq_}_new")                    # (none stands: the gang's rest come three at a time; spent, a
                g_.load(CZ_DR).emit(f"jz {pq_}_ng", f"jmp {pq_}_srch")   #  new gang, its size the anchor's)
                g_.mark(f"{pq_}_ng")
                g_.load(CZ_OWN).emit("shr 16").push(255).emit("and").store(CZ_DR)
                g_.mark(f"{pq_}_srch")
            else:
                for e_ in ENEMY:
                    g_.load(e_["st"]).emit(f"jz {pq_}_e{e_['k']}", f"jmp {pq_}")
                    g_.mark(f"{pq_}_e{e_['k']}")
            g_.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").store(CZ_TX)          # (his node)
            g_.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").store(CZ_TY)
            g_.load(CZ_TY).emit("shl 4").load(CZ_TX).emit("add").push(int(CMAP)).emit("add", "loadi").store(CZ_DB)
            g_.load(CZ_DB).push(0xAA).emit("and", f"jz {pq_}_s", f"jmp {pq_}")                         # (a plaza's: none)
            g_.mark(f"{pq_}_s")
            # (two nodes off along the streets: first the way he faces, then round; a node's next not back the way it came)
            def _side_d(g2_, cell_):             # ( -- dx dy ) of side cell_: N +y, E +x, S -y, W -x
                g2_.load(cell_).push(1).emit("eq").load(cell_).push(3).emit("eq", "sub")
                g2_.load(cell_).push(0).emit("eq").load(cell_).push(2).emit("eq", "sub")

            def _open(g2_, wcell_, scell_, no_):  # (side scell_ of the word in wcell_ shut: to no_)
                g2_.load(wcell_).store(CZ_KB).load(scell_).store(CZ_T)
                g2_.mark(f"{no_}_sh")
                g2_.load(CZ_T).emit(f"jz {no_}_sd")
                g2_.load(CZ_KB).emit("shr 2").store(CZ_KB).addi(CZ_T, -1).emit(f"jmp {no_}_sh")
                g2_.mark(f"{no_}_sd")
                g2_.load(CZ_KB).push(3).emit("and", f"jz {no_}")
            g_.load(YAW).push(128).emit("add", "shr 8").push(3).emit("and").push(5).emit("swap", "sub").push(3).emit("and").store(CZ_I)
            if CITYBOX and not HUNT:                     # (a gang's next: behind him first -- HUNT: ahead, as the first)
                g_.load(CZ_SB).emit(f"jz {pq_}_fw")
                g_.load(CZ_I).push(2).emit("add").push(3).emit("and").store(CZ_I)
                g_.mark(f"{pq_}_fw")
            g_.set(CZ_C, 0)                                                                        # (sides tried)
            g_.mark(f"{pq_}_s1")
            _open(g_, CZ_DB, CZ_I, f"{pq_}_n1")
            _side_d(g_, CZ_I)
            g_.load(CZ_TY).emit("add").store(CZ_A).load(CZ_TX).emit("add").store(CZ_P)            # (the next node)
            g_.load(CZ_P).load(CZ_A).emit("or").push32(0xFFFFFFF0).emit("and", f"jz {pq_}_m1", f"jmp {pq_}_n1")
            g_.mark(f"{pq_}_m1")
            if FOGSWARM:                                 # (FOGSWARM: one node off -- where the fog is all but whole)
                g_.load(CZ_P).store(CZ_TX).load(CZ_A).store(CZ_TY)
                _side_d(g_, CZ_I)
                g_.push(int(round(-1.6 * ONE))).emit("mul").store(CZ_P)
                g_.push(int(round(1.6 * ONE))).emit("mul").store(CZ_A)
                g_.emit(f"jmp {pq_}_go")
            g_.load(CZ_A).emit("shl 4").load(CZ_P).emit("add").push(int(CMAP)).emit("add", "loadi").store(CZ_W1)
            g_.load(CZ_I).push(1).emit("add").push(3).emit("and").store(CZ_ST)                    # (its sides, from the next round)
            g_.set(CZ_SN, 0)
            g_.mark(f"{pq_}_s2")
            g_.load(CZ_ST).load(CZ_I).push(2).emit("add").push(3).emit("and").emit("eq", f"jz {pq_}_o2", f"jmp {pq_}_n2")
            g_.mark(f"{pq_}_o2")
            _open(g_, CZ_W1, CZ_ST, f"{pq_}_n2")
            _side_d(g_, CZ_ST)
            g_.load(CZ_A).emit("add").store(CZ_NY).load(CZ_P).emit("add").store(CZ_NX)
            g_.load(CZ_NX).load(CZ_NY).emit("or").push32(0xFFFFFFF0).emit("and", f"jz {pq_}_m2", f"jmp {pq_}_n2")
            g_.mark(f"{pq_}_m2")
            g_.load(CZ_NX).store(CZ_TX).load(CZ_NY).store(CZ_TY)                                   # (there)
            _side_d(g_, CZ_ST)                                                                     # (one behind another, on
            g_.push(int(round(-1.6 * ONE))).emit("mul").store(CZ_P)                                #  along its way)
            g_.push(int(round(1.6 * ONE))).emit("mul").store(CZ_A)
            g_.emit(f"jmp {pq_}_go")
            g_.mark(f"{pq_}_n2")
            g_.load(CZ_ST).push(1).emit("add").push(3).emit("and").store(CZ_ST)
            g_.addi(CZ_SN, 1).load(CZ_SN).push(4).emit("lt", f"jz {pq_}_n1", f"jmp {pq_}_s2")
            g_.mark(f"{pq_}_n1")
            g_.load(CZ_I).push(1).emit("add").push(3).emit("and").store(CZ_I)
            g_.addi(CZ_C, 1).load(CZ_C).push(4).emit("lt", f"jz {pq_}", f"jmp {pq_}_s1")
            g_.mark(f"{pq_}_go")
            g_.push32(int(OYA * ONE)).load(CZ_TY).emit(f"shl {TSH}", "sub").store(CZ_TY)               # (the far node's middle)
            g_.load(CZ_TX).emit(f"shl {TSH}").push32(int(OXA * ONE)).emit("sub").store(CZ_TX)
            if CITYBOX:                                  # (the gang's next: into the first body that is gone)
                g_.load(CZ_SB).emit(f"jz {pq_}_first")
                # (the player, of city21: "in the streets can we just have pawns and can we have just alot more": a
                #  gang is pawns only -- the four of the horde's bodies; the next into a pawn that is gone)
                _PAWNK = [e_["k"] for e_ in ENEMY if _ytier(e_) == "horde"]
                assert _PAWNK == list(range(_PAWNK[0], _PAWNK[0] + len(_PAWNK)))
                g_.set(CZ_WD, 0 if GANG6 else _PAWNK[0])
                g_.mark(f"{pq_}_fs")
                g_.push(int(YREC)).load(CZ_WD).emit("add", "loadi").store(CZ_WP)
                g_.load(CZ_WP).push(5).emit("add", "loadi", f"jz {pq_}_one")
                g_.addi(CZ_WD, 1).load(CZ_WD).push(_PAWNK[-1] + 1).emit("lt", f"jz {pq_}", f"jmp {pq_}_fs")
                g_.mark(f"{pq_}_one")
                for o_ in (0, 2):
                    g_.load(CZ_TY).load(CZ_WP).push(o_).emit("add", "storei")
                    g_.load(CZ_TX).load(CZ_WP).push(o_ + 1).emit("add", "storei")
                g_.load(YAW).push(512).emit("add").push(1023).emit("and").load(CZ_WP).push(4).emit("add", "storei")
                g_.push(1).load(CZ_WP).push(5).emit("add", "storei")
                for o_ in (7, 12):
                    g_.push(0).load(CZ_WP).push(o_).emit("add", "storei")
                g_.push(int(YHPF)).load(CZ_WD).emit("add", "loadi")
                if GANGHP != 2:
                    g_.push(GANGHP).emit("mul", "shr 1")
                g_.load(CZ_WP).push(6).emit("add", "storei")
                g_.set(CZ_C, 0)
                g_.mark(f"{pq_}_oa")
                g_.push(0).push(int(YARRS)).load(CZ_C).emit("add", "loadi").load(CZ_WD).emit("add", "storei")
                g_.addi(CZ_C, 1).load(CZ_C).push(15).emit("lt", f"jz {pq_}_od", f"jmp {pq_}_oa")
                g_.mark(f"{pq_}_od")
                g_.push(1).push(int(YAWK)).load(CZ_WD).emit("add", "storei")
                if GANG6:                                # (its far form from its first frame: a pawn's body)
                    g_.push(1).push(int(YFAR)).load(CZ_WD).emit("add", "storei")
                if DEVIL:
                    g_.push(0).push(int(DVL)).load(CZ_WD).emit("add", "storei")
                g_.addi(CZ_DR, -1).emit(f"jmp {pq_}_cd")
                g_.mark(f"{pq_}_first")
            _FIRST = [e_ for e_ in ENEMY if _ytier(e_) == "horde"][:3] if CITYBOX else ENEMY[:3]   # (CITYBOX: pawns, three at first)
            if GANG6_TRUE:                               # (GANG6=2: the elite's and the common's slots are the pawn's)
                for t_, v_ in _G6_SWAP:
                    g_.set(t_, v_[1])
            for i_, e_ in enumerate(_FIRST):
                r_ = int(e_["pos"])
                for o_ in (0, 2):
                    g_.load(CZ_TY).load(CZ_P).push(i_).emit("mul", "add").push(r_ + o_).emit("storei")
                    g_.load(CZ_TX).load(CZ_A).push(i_).emit("mul", "add").push(r_ + o_ + 1).emit("storei")
                g_.load(YAW).push(512).emit("add").push(1023).emit("and").store(r_ + 4)
                g_.set(r_ + 5, 1).set(r_ + 7, 0).set(r_ + 12, 0).set(r_ + 6, e_["T"]["hp"] * GANGHP // 2)
                g_.set(CZ_C, 0)
                g_.mark(f"{pq_}_a{i_}")
                g_.push(0).push(int(YARRS)).load(CZ_C).emit("add", "loadi").push(e_["k"]).emit("add", "storei")
                g_.addi(CZ_C, 1).load(CZ_C).push(15).emit("lt", f"jz {pq_}_d{i_}", f"jmp {pq_}_a{i_}")
                g_.mark(f"{pq_}_d{i_}")
                g_.set(int(YAWK) + e_["k"], 1)
                if DEVIL:
                    g_.set(DVL + e_["k"], 0)
            if CITYBOX:                                  # (three of it come; the rest wait their turns)
                g_.load(CZ_DR).push(len(_FIRST)).emit("sub", "maxi 0").store(CZ_DR)
                g_.mark(f"{pq_}_cd")
                g_.set(YFIGHT, 1).set(CZ_CD, 1 if FOGSWARM else 30)
                g_.load(CZ_DR).emit(f"jz {pq_}_sp", f"jmp {pq_}")
                g_.mark(f"{pq_}_sp")
            g_.set(YFIGHT, 1).set(CZ_CD, 900)
            g_.mark(pq_)
    p.push(AR_TOWN).store(TWP).set(TWI, 1)
    p.mark(ta_)
    p.load(TWI).load(TWP).push(1).emit("add", "loadi").load(TWP).emit("loadi", f"call {L_TSUB}")
    p.load(TWI).emit("shl 1").store(TWI)
    p.load(TWP).push(5).emit("add", "dup").store(TWP).push(AR_TOWN + 5 * len(LAB_TILES))
    if CITYSEAM:                                 # (the city's: twelve rows; its last eight are its table and its cells)
        p.load(CITYF).push(5 * (len(LAB_TILES) - CZ_ROWS)).emit("mul", "sub")
    p.emit("lt", f"jz {ta_}_e", f"jmp {ta_}")
    p.mark(f"{ta_}_e")
for (tx_, tz_), m_, yaw_, *fl_ in LAB_TILES:     # P42: the hall, a tile at a time, where it can be seen
    if ARENAS:
        TOWN_AT.append((tx_, tz_, m_, yaw_, fl_[0]))
        continue
    if ROOM1:
        p.push32(1 << len(TOWN_AT)).push32(tz_).push32(tx_).emit(f"call {L_TSUB}")
        TOWN_AT.append((tx_, tz_, m_, yaw_, fl_[0]))
        continue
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
_GND_IN = PALACE and os.environ.get("TND_GROUND") == "1"
if _GND_IN:
    # (THE GROUND DRAWN AGAIN costs the frame what it walks whether or not the plaza's own floor hides it: measured
    #  on the simulated silicon, the seven-body fight 86.8% of the frame without it and 94.3% with. So it is listed
    #  only when he stands within GND_EDGE units of the plaza floor's edge or past it -- the alleys, and where the
    #  glass's lower corners can fall off the floor. In the plaza's middle the frame is what it was.)
    GND_EDGE = 10.0
    _gx, _gz = lab_xz(0.0, 0.0)
    _gh = 1.5 * TILE - GND_EDGE
    gn_ = p.label("ground")
    for c_, m_ in ((PX, _gx), (PZ, _gz)):
        p.load(c_).push32(int(round((m_ - _gh) * ONE)) if isinstance(m_, float) else m_ - int(round(_gh * ONE))).emit("lt", f"jz {gn_}_{'ab'[c_ == PZ]}", f"jmp {gn_}_d")
        p.mark(f"{gn_}_{'ab'[c_ == PZ]}")
        p.load(c_).push32(int(round((m_ + _gh) * ONE)) if isinstance(m_, float) else m_ + int(round(_gh * ONE))).emit("lt", f"jz {gn_}_d")
    p.emit(f"jmp {gn_}_n")
    p.mark(f"{gn_}_d")
p.object(NOBJ, GROUND_M, (f"load {spec.CAM_X}",), 0, (f"load {spec.CAM_Z}",),       # (ROOMLIGHT: the ground too -- on the
         (f"load {spec.CAM_YAW}",),                                                  #  Pocket it stood unshaded at the glass's
         _RLF(spec.OBJ_CULL) if ROOMLIGHT else spec.OBJ_CULL | (spec.OBJ_LIT if BASE else 0))   # foot, by him)
if _GND_IN:
    p.mark(f"{gn_}_n")
# TND_SKY (an experiment in the frame's cost, 2027-01-01): "0" the sky's triangle is not listed -- the clear, which SKYCLEAR
# lays in the fog's colour, is the sky (and stays that colour whatever the lens's pitch, so TND_GROUND's dark foot is given up).
_SKYX = os.environ.get("TND_SKY", "1")
def _sky_obj():
    p.object(NOBJ, SKY_M, (f"load {spec.CAM_X}",), 0, (f"load {spec.CAM_Z}",),
             (f"load {spec.CAM_YAW}",), spec.OBJ_CULL | _RLM)        # (the sky is the room's: its material too)
if _SKYX == "1":
    _sky_obj()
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
             lambda h: h.load(CT["w"]).emit("shr 8").push(YAWM if CITYLOCKS else 1023).emit("and"),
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
if CITYLOOK:                                     # (CITYDRIFT: the title's walker is the lens's, not a body: not drawn)
    hb_ = p.label("hidehim")
    p.load(PAGEC).emit(f"jz {hb_}_d")
    p.load(CZ_DRV).emit(f"jz {hb_}_d", f"jmp {hb_}_x")
    p.mark(f"{hb_}_d")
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
             (f"load {int(PFLAGS)}",) + ((f"push {1 << 10 if PARTS else spec.OBJ_CART}", "or") if CARTMESH else ())   # (TND_PARTS: a FIGURE, flags bit 10 -- the same record, his parts out of the far memory)
             + ((f"load {int(ECLS)}", "push 0", "eq", f"push {spec.OBJ_EDGE}", "mul", "or") if EDGE_ONE
                else (f"push {spec.OBJ_EDGE}", "or") if EDGE_ON else ()))
if CITYLOOK:
    p.mark(f"{hb_}_x")
if LAB and "player" not in OMIT:
    lm2 = p.label("landmark")                     # (P48: where he will come down)
    p.load(LNDON).emit(f"jz {lm2}_pm" if PATHMARK else f"jz {lm2}")
    p.load(LWON).emit(f"jz {lm2}_f")              # (P55: one -- on the wall he will meet, or on the floor)
    # P61 ("the marker should also just be a plain circle on the wall like how its on the floor"): the floor's
    # mark, stood up on the wall -- pitched a quarter turn, and turned to face along the axis the wall stops
    p.object(NOBJ, LAND_M, (f"load {int(LWX)}",), (f"load {int(LWY)}",), (f"load {int(LWZ)}",),
             (f"load {int(PARK_LWAX)}", "push 1", "xor", "push 256", "mul", "push 256", "shl 10", "or"), 0)
    p.emit(f"jmp {lm2}")
    p.mark(f"{lm2}_f")
    p.object(NOBJ, LAND_M, (f"load {int(LNDX)}",), (f"load {int(LNDY)}",), (f"load {int(LNDZ)}",), 0, spec.OBJ_CULL)
    if PATHMARK:                                  # (K13: no air, the way he is going; the one mark either way)
        p.emit(f"jmp {lm2}")
        p.mark(f"{lm2}_pm")
        p.load(PM_ON).emit(f"jz {lm2}")
        p.object(NOBJ, LAND_M, (f"load {int(PM_X)}",), (f"load {int(PM_Y)}",), (f"load {int(PM_Z)}",), 0, spec.OBJ_CULL)
    p.mark(lm2)
    # P46: THE GUN IN HIS HAND, lying along his aim; and for three frames after a round, the flash at its mouth
    go = p.label("gun")
    p.load(HNDON).emit(f"jz {go}")
    # (P86: the gun lies along his AIM -- his chest's lean over his legs is not his aim)
    if ARMWHOLE:                                  # (ARMWHOLE: yaw his and the arm's way; pitch the bend; rolled on its side)
        GYW, GPT = cart.var("gun_yaw"), cart.var("gun_pitch")
        p.load(HEAD).load(AG_OFF).emit("add").store(GYW)
        p.load(WBD)
        if YARD:
            p.load(YJP).emit("sub").load(YGK).emit("sub").load(YAI).emit("add")
        p.store(GPT)
        if HIPFIRE:                               # (HIPFIRE: at the hip, level, at what he has locked)
            gh_ = p.label("gunhip")
            p.load(PH_HIP).emit(f"jz {gh_}")
            p.set(GPT, 0)
            p.load(LOCK).emit(f"jz {gh_}")
            p.load(LBRG).store(GYW)
            p.mark(gh_)
        p.object(NOBJ, GUN_M, (f"load {int(HNDW)}",), (f"load {int(HNDW) + 1}",), (f"load {int(HNDW) + 2}",),
                 (f"load {int(GYW)}", "push 1023", "and", f"load {int(GPT)}")
                 + ("push 1023", "and", "shl 10", "or", f"load {int(AG_ON)}", "push 0", "eq", "push 1", "xor",
                    f"push {ARM_ROLL}", "mul", f"load {int(AG_ON)}", "push 2", "eq", "push -2", "mul", "push 1", "add", "mul",
                    "push 1023", "and", "shl 20", "or"), spec.OBJ_CULL)        # (the left arm's gun rolled the other way)
    else:
     p.object(NOBJ, GUN_M, (f"load {int(HNDW)}",), (f"load {int(HNDW) + 1}",), (f"load {int(HNDW) + 2}",),
             (f"load {int(HEAD)}", f"load {int(WBD)}") + ((f"load {int(YJP)}", "sub", f"load {int(YGK)}", "sub", f"load {int(YAI)}", "add") if YARD else ())
             + ((f"load {int(AG_OFF)}", "add") if ARMGUN else ()) + ("push 1023", "and", "shl 10", "or"), spec.OBJ_CULL)
    p.load(MUZT).emit(f"jz {go}")
    p.addi(MUZT, -1)
    _fs, _fc = (AG_S, AG_C) if ARMGUN else (F['ps'], F['pc'])
    p.object(NOBJ, FLASH_M, (f"load {int(HNDW)}", f"load {int(_fs)}", f"push {int(0.30 * ONE)}", "mulq", "sub"),
             (f"load {int(HNDW) + 1}", f"push {int(0.04 * ONE)}", "add"),
             (f"load {int(HNDW) + 2}", f"load {int(_fc)}", f"push {int(0.30 * ONE)}", "mulq", "add"),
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
    if CHESS:                                  # (TND_CHESS: a kind's record is a FIGURE and never a cart mesh, whatever its tell or its flash says)
        _chk = [e_["T"]["faces"] == 0 for e_ in ENEMY]
        _tint = [spec.OBJ_FIGURE if c_ else t_ for c_, t_ in zip(_chk, _tint)]
        assert _chk == [True] * (len(ENEMY) - 1) + [False], "the kinds are every row but the double's (the data memory has no room for a table of which)"
    ROW_DRAW = cart.data(Table([w_ for e_ in ENEMY for w_ in (e_["desc"], e_.get("far", 0), e_["T"]["nf"],
                                                              e_["T"]["far"]["nf"] if "far" in e_ else 0, _tint[e_["k"]])]), "row_draw_rows")
    ROW_ORD = cart.data(Table(_ord), "row_draw_order")
    if TYRANT:                                 # (K6: his skin by his phase; none, the anchor: his shadow)
        _jm = (2 << spec.OBJ_MAT_SHIFT) if J_ON else 0          # (J, THE GLASS: the room's curve on the Tyrant's body)
        _jl = (lambda c_: min(31, int(round(c_ * 1.9)))) if J2 else (lambda c_: c_)      # (J2: his skins lifted: two greys to part)
        _jt0 = (spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT | 25 << 27 | 25 << 22 | 31 << 17) if J2 else _tint[-1]
        TYTINT = cart.data(Table([_jt0 | _jm] + [spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT | _jl(r_) << 27 | _jl(g_) << 22 | _jl(b_) << 17 | _jm
                                                     for _o, _i, _l, (r_, g_, b_) in TY_PHASE]), "tyrant_skin")
    _CF = spec.CM_FMAX - PLAYER_NF - 24 + 1
    de_ = p.label("dlabr")

    def dld(h, o_):
        h.load(ER_D)
        if o_:
            h.push(o_).emit("add")
        return h.emit("loadi")
    _X = (f"load {int(ER_R)}", "loadi")
    _Z = (f"load {int(ER_R)}", "push 1", "add", "loadi")
    if WORLDSMOOTH:                            # (WORLDSMOOTH: on along its way on a held frame -- set in listed_r)
        _X = _X + (f"load {int(WS_X)}", "add")
        _Z = _Z + (f"load {int(WS_Z)}", "add")
    _Y = (f"push {int(EY)}", f"load {int(ER_K)}", "add", "loadi")
    if SINK:                                   # (K26: OUT, its last SINK_T frames drawn SINKO lower -- set in listed_r)
        _Y = _Y + (f"load {int(SINKO)}", "sub")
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

    if CHESS:                                  # ( flags -- flags ) a kind's record says FIGURE and nothing else (its parts carry their own words)
        L_CHF = p.label("chessfig")
        p.emit(f"jmp {L_CHF}_over")
        p.mark(L_CHF)
        p.load(ER_K).push(len(ENEMY) - 1).emit("lt", f"jz {L_CHF}_d")
        if os.environ.get("TND_CHESS_LOOK") == "0":   # (before LAW58: a figure's own word reached no part)
            p.emit("drop").push(spec.OBJ_FIGURE)
        else:                                  # (LAW58, spec.figure_look: its tell, its flash, its outline and its material are read into its parts)
            p.push32(~spec.OBJ_CART & 0xFFFFFFFF).emit("and").push(spec.OBJ_FIGURE).emit("or")
        p.mark(f"{L_CHF}_d")
        p.emit("ret")
        p.mark(f"{L_CHF}_over")

    def flags_r(h):
        tf = h.label("eflr")
        dld(h, 4)
        if DEVIL:                              # (THE DEVIL: sealed, it is drawn through material 3)
            h.push(DEVIL_AT - 1).push(DVL).load(ER_K).emit("add", "loadi", "lt").push(3 << spec.OBJ_MAT_SHIFT).emit("mul", "or")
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
        if SLOWFX:
            h.push(int(SLOWFX_FL)).load(ER_K).emit("add", "loadi", f"jz {tf}")
        else:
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
        if CHESS:
            h.emit(f"call {L_CHF}")

    def seen_one():
        p.push(1).push(int(YSEEN)).load(ER_K).emit("add", "storei")

    def listed_r():
        if WORLDSMOOTH:                        # (WS = (pos - old) x skip x 1/slow, 0 on the fight's own frames)
            ws_ = p.label("worldsmooth")
            p.set(WS_X, 0).set(WS_Z, 0)
            p.load(F["skip"]).emit(f"jz {ws_}")
            for o_, c_ in ((0, WS_X), (1, WS_Z)):
                r_ld(p, "pos", o_); r_ld(p, "old", o_); p.emit("sub").load(F["skip"]).emit("mul")
                knob(p, "slow").emit("mini 7").push(int(PARK_RCP)).emit("add", "loadi", "mulq").store(c_)
            p.mark(ws_)
        if SINK:                               # (K26: SINKO = OUT ? clamp(t - (OUT_FOR - SINK_T), 0, SINK_T) * SINK_V : 0)
            sk_ = p.label("sink")
            p.push(int(YOUT)).load(ER_K).emit("add", "loadi", f"jz {sk_}_0")
            r_ld(p, "t").push(OUT_FOR - SINK_T).emit("sub", "maxi 0", f"mini {SINK_T}").push(SINK_V).emit("mul", f"jmp {sk_}")
            p.mark(f"{sk_}_0")
            p.push(0)
            p.mark(sk_)
            p.store(SINKO)
        if not CHESS_LEAN:
            dld(p, 1).emit(f"jz {de_}_nf", f"jmp {de_}_hf")
        p.mark(f"{de_}_nf")
        if PERC_ON:
            p.load(NOBJ).push(1).emit("add").push(int(PIDX)).load(ER_K).emit("add", "storei")
        p.object(NOBJ, _M, _X, _Y, _Z, ang_r, flags_r)
        p.load(YCF)
        dld(p, 2).emit("add").store(YCF)
        seen_one()
        p.emit(f"jmp {de_}_n")
        if CHESS_LEAN:
            return
        p.mark(f"{de_}_hf")
        seen_one()
        p.push(int(YFAR)).load(ER_K).emit("add", "loadi", f"jz {de_}_ln")
        if PERC_ON:
            p.load(NOBJ).push(1).emit("add").push(int(PIDX)).load(ER_K).emit("add", "storei")
        p.object(NOBJ, _MF, _X, _Y, _Z, ang_r, flags_r)
        p.load(YCF)
        dld(p, 3).emit("add").store(YCF)
        if GANG6:                                  # (GANG6: the elite's and the common's, in the streets: pawns however near)
            p.load(PAGEC).emit(f"jz {de_}_g6")
            p.load(CZ_FON).emit(f"jz {de_}_g6s", f"jmp {de_}_g6")
            p.mark(f"{de_}_g6s")
            p.load(ER_K).push(2).emit(f"jnlt {de_}_g6", f"jmp {de_}_n")
            p.mark(f"{de_}_g6")
        far_line(Y_FAR_IN, TY_FAR_IN)
        p.load(YD2).emit("lt", f"jz {de_}_l0", f"jmp {de_}_n")
        p.mark(f"{de_}_l0")
        p.push(0).push(int(YFAR)).load(ER_K).emit("add", "storei", f"jmp {de_}_n")
        p.mark(f"{de_}_ln")
        if PERC_ON:
            p.load(NOBJ).push(1).emit("add").push(int(PIDX)).load(ER_K).emit("add", "storei")
        p.object(NOBJ, _M, _X, _Y, _Z, ang_r, flags_r)
        p.load(YCF)
        dld(p, 2).emit("add").store(YCF)
        far_line(Y_FAR_OUT, TY_FAR_OUT)
        p.load(YD2).emit("lt", f"jz {de_}_n")
        p.push(1).push(int(YFAR)).load(ER_K).emit("add", "storei")

    def far_line(d_, ty_):
        # ( -- d^2 ) the near/far line; K27: the Tyrant's own, wider (as the body ER_K, by arithmetic: no labels)
        p.push(int(d_ ** 2 * ONE))
        if LODHOLD:
            p.load(ER_K).push(ENEMY[-1]["k"]).emit("eq")
            p.push(int(ty_ ** 2 * ONE) - int(d_ ** 2 * ONE)).emit("mul", "add")
    p.set(ER_I, 0)
    p.mark(f"{de_}_l")
    p.push(int(ROW_ORD)).load(ER_I).emit("add", "loadi").store(ER_K)
    p.push(int(YREC)).load(ER_K).emit("add", "loadi").store(ER_R)
    p.push(int(ROW_DRAW)).load(ER_K).push(5).emit("mul", "add").store(ER_D)
    if TYRANT:
        p.load(ER_K).push(ENEMY[-1]["k"]).emit("eq", f"jz {de_}_ty")
        p.push(int(TYTINT)).load(TYPH).emit("add", "loadi").load(ER_D).push(4).emit("add", "storei")
        p.mark(f"{de_}_ty")
    p.push(0).push(int(YSEEN)).load(ER_K).emit("add", "storei")
    if PERC_ON:                                # (V1: not listed, no answer)
        p.push(0).push(int(PIDX)).load(ER_K).emit("add", "storei")
    if SLOWFX:                                 # (K26: the drawn flash -- loaded when fl was written, counted in fight time;
        slfx_ = p.label("slowfx")              #  every body, standing or gone, so a flash runs out and is not carried on)
        r_ld(p, "fl").push(int(SLOWFX_FLP)).load(ER_K).emit("add", "loadi", "sub", f"jz {slfx_}_k")
        r_ld(p, "fl").push(int(SLOWFX_FL)).load(ER_K).emit("add", "storei")
        p.mark(f"{slfx_}_k")
        p.push(int(SLOWFX_FL)).load(ER_K).emit("add", "dup", "loadi").load(F["skip"]).push(0).emit(
            "eq", "sub", "maxi 0", "swap", "storei")
    r_ld(p, "st").emit(f"jz {de_}_n")
    r_ld(p, "fl").emit(f"jz {de_}_f")
    r_ld(p, "fl").push(1).emit("sub")
    r_st(p, "fl")
    p.mark(f"{de_}_f")
    if SLOWFX:
        r_ld(p, "fl").push(int(SLOWFX_FLP)).load(ER_K).emit("add", "storei")
    for o_, cam_ in ((0, spec.CAM_X), (1, spec.CAM_Z)):
        r_ld(p, "pos", o_).load(cam_).emit("sub", "dup", "mulq")
    p.emit("add").push(int(1.3 ** 2 * ONE)).emit("swap", "lt", f"jz {de_}_n")
    if not CHESS_LEAN:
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
    if PERC_ON and not CHESS_LEAN:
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
        if LODHOLD:
            # (K27: LODH = his silhouette touched it last frame ? LODH_N : LODH - 1, not below 0, by the drawn frame
            # -- (LODH-1 | 0 or LODH_N) then mini LODH_N, PNEAR being 0 or 1; while it is not 0, the upgrade's way,
            # behind the same vertex and face checks)
            p.push(int(LODH)).load(ER_K).emit("add", "loadi").push(1).emit("sub", "maxi 0")
            p.push(int(PNEAR)).load(ER_K).emit("add", "loadi").push(LODH_N).emit("mul", "or", f"mini {LODH_N}", "dup")
            p.push(int(LODH)).load(ER_K).emit("add", "storei", f"jz {pu_}_n")
        else:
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
    if not ARENAS:                                       # (ARENAS: declared before the tiles' loop, which walks them)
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
    TOWN_T = AR_TOWN if ARENAS else cart.data(Table([w_ & 0xFFFFFFFF for tx_, tz_, m_, yaw_, fl_ in TOWN_AT for w_ in (tx_, tz_, m_, PIECE_FAR[m_], yaw_)]), "town_rows")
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
        if CITYLOOK:
            # (CITYLOOK: on the city's page each node in its district's light, a table of the block's; the plain form's
            #  word is its row's low half; a node that rises, its plain fronts again a storey up. The Forge's page knows
            #  city_page is 0: none of it is there)
            def _czf(fl_, t_):
                return (f"load {PAGEC}", f"jz {t_}_r", *_row(3), "shr 16", "push 15", "and", f"push {CZ_TINT}", "add", "loadi",
                        f"jmp {t_}_d", f"{t_}_r:", *(_RLF(0)[:1] if ROOMLIGHT else ("push 0",)), f"{t_}_d:", f"push {fl_ | _RLM}", "or")
            _pl3 = (*_row(3), "push 65535", "and")
            p.object(NOBJ, _row(2), _row(0), 0, _row(1), _row(4), _czf(spec.OBJ_CULL | spec.OBJ_CART, f"{tw_}_fc"))
            p.emit(f"jmp {tw_}_s")
            p.mark(f"{tw_}_p")
            p.object(NOBJ, _pl3, _row(0), 0, _row(1), _row(4), _czf(spec.OBJ_CULL, f"{tw_}_fp"))
            p.mark(f"{tw_}_s")
            p.load(PAGEC).emit(f"jz {tw_}_n")
            p.emit(*_row(3)).emit("shr 20").push(1).emit("and", f"jz {tw_}_n")
            p.object(NOBJ, _pl3, _row(0), int(H_EDGE * ONE), _row(1), _row(4), _czf(spec.OBJ_CULL, f"{tw_}_fs"))
        else:
            p.object(NOBJ, _row(2), _row(0), 0, _row(1), _row(4), _RLF(spec.OBJ_CULL | spec.OBJ_CART))
            p.emit(f"jmp {tw_}_n")
            p.mark(f"{tw_}_p")
            p.object(NOBJ, _row(3), _row(0), 0, _row(1), _row(4), _RLF(spec.OBJ_CULL))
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
if CITYLOOK:
    hs_ = p.label("hideshadow")
    p.load(PAGEC).emit(f"jz {hs_}_d")
    p.load(CZ_DRV).emit(f"jz {hs_}_d", f"jmp {hs_}")
    p.mark(f"{hs_}_d")
p.object(NOBJ, SHADOW_M, (f"load {int(PX)}",), (f"load {int(GYC)}",), (f"load {int(PZ)}",),
         (f"load {int(HEAD)}",), spec.OBJ_BLEND)
if CITYLOOK:
    p.mark(hs_)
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
        if CITYBOX:                      # (CITYBOX: on the city's page, a seal on each courtyard the block names)
            se_ = p.label("seals")
            p.load(PAGEC).emit(f"jz {se_}_f")
            p.load(CZ_SEALS).store(CZ_I)
            p.mark(f"{se_}_l")
            p.load(CZ_I).push(255).emit("and", f"jz {se_}")
            p.object(NOBJ, SEAL_M, lambda h: h.push32(int((OYA - HT) * ONE)).load(CZ_I).emit("shr 4").push(15).emit("and", f"shl {TSH}", "sub"), 0,
                     lambda h: h.load(CZ_I).push(15).emit("and", f"shl {TSH}").push32(int((HT - OXA) * ONE)).emit("add"),
                     (f"load {spec.REG_FRAME}", "push 1023", "and"), spec.OBJ_TEX | spec.OBJ_LODSPAN | spec.OBJ_BLEND)
            p.load(CZ_I).emit("shr 8").push32(0xFFFFFF).emit("and").store(CZ_I).emit(f"jmp {se_}_l")   # (shr keeps the sign)
            p.mark(f"{se_}_f")
        p.object(NOBJ, SEAL_M, lambda h: h.push32(_scx), 0, lambda h: h.push32(_scz),    # (P124: on the floor, not
                 # at the height of what HE stands on -- a crate lifted the whole seal with him)
                 (f"load {spec.REG_FRAME}", "push 1023", "and"), spec.OBJ_TEX | spec.OBJ_LODSPAN | spec.OBJ_BLEND)
        if CITYBOX:
            p.mark(se_)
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
if AIRSHOT:
    # (AIRSHOT: B tapped late in the flight -- the round leaves on its release, after he is down -- still goes down to
    #  the mark: for AIRSHOT_LATCH frames of glass after the landing, B still held, the aim stays the air's)
    xl_ = p.label("airshotlatch")
    if FILM:
        p.load(OLDF).emit(f"jz {xl_}_nf", f"jmp {xl_}")
        p.mark(f"{xl_}_nf")
    p.load(AX_AL).emit(f"jz {xl_}")
    p.addi(AX_AL, -1)
    held(spec.PAD_B)
    p.emit(f"jz {xl_}", f"jmp {ad_}_as")
    p.mark(xl_)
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
if ROOM5:
    assert REC_OFF["pos"] == 0 and REC_OFF["st"] == 5 and REC_OFF["hp"] == 6 and all(e_["k"] == i_ for i_, e_ in enumerate(ENEMY))
    R5 = f"{gt_}_r5"
    p.emit(f"jmp {R5}_over")
    p.mark(R5)                                                                   # ( t -- )
    p.emit("dup").push(int(YREC)).emit("add", "loadi")                           # ( t r )
    p.emit("dup").push(5).emit("add", "loadi").push(2).emit("eq", f"jz {R5}_x")
    p.push(0).emit("over").push(6).emit("add", "loadi", "lt", f"jz {R5}_x")
    p.emit("over").push(int(YSEEN)).emit("add", "loadi", f"jz {R5}_x")
    p.emit("dup", "loadi").load(PX).emit("sub").store(W["x"])
    p.emit("dup").push(1).emit("add", "loadi").load(PZ).emit("sub").store(W["z"])
    p.load(W["x"]).load(W["bx"]).emit("mulq").load(W["z"]).load(W["bz"]).emit("mulq", "add", "dup").store(W["dc"])
    p.push(0).emit("swap", "lt", f"jz {R5}_x")
    p.load(W["x"]).load(W["bz"]).emit("mulq").load(W["z"]).load(W["bx"]).emit("mulq", "sub", "dup", "mulq")
    p.load(W["dc"]).emit("dup", "mulq").push32(GD_TAN2).emit("mulq", "lt", f"jz {R5}_x")
    p.load(W["x"]).emit("dup", "mulq").load(W["z"]).emit("dup", "mulq", "add", "dup")
    p.load(W["d2"]).emit("lt", f"jz {R5}_f")                                    # ( t r d )
    p.store(W["d2"])
    p.emit("over").store(W["k"])
    p.emit("dup", "loadi").store(EXX)
    p.emit("dup").push(1).emit("add", "loadi").store(EXZ)
    p.load(W["x"]).store(W["qx"]).load(W["z"]).store(W["qz"]).emit(f"jmp {R5}_x")
    p.mark(f"{R5}_f")
    p.emit("drop")
    p.mark(f"{R5}_x")
    p.emit("drop", "drop", "ret")
    p.mark(f"{R5}_over")
for e_ in ENEMY:
    n_ = f"{gt_}_{e_['k']}"
    if ROOM5:
        p.push(e_["k"]).emit(f"call {R5}")
        continue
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
if AIRSHOT:
    # AIRSHOT (his rounds from the run's air: 0 of 9 landed, the mark 0.74 to 4.38 from the nearest body; the player,
    # shown it is an aim assist: "i like them all"): THE ROUND FROM THE AIR GOES TO WHAT STANDS AT THE MARK -- the
    # nearest body standing within AIRSHOT_R of it, if one does: its line, its laser and where it ends are that
    # body's (L_RAY ends the downward line at AX_MX, AX_MZ). None: the mark, as P90 had it. And it goes down however
    # near the mark has come (P90 left a round level within half a unit of it: a late tap went over their heads).
    p.load(LNDX).store(AX_MX).load(LNDZ).store(AX_MZ).set(AX_ST, -1)
    if FILM:
        p.load(OLDF).emit(f"jz {ad_}_an", f"jmp {ad_}_old")
        p.mark(f"{ad_}_an")
    p.set(AX_AL, AIRSHOT_LATCH)
    p.mark(f"{ad_}_as")
    p.load(LNDX).store(AX_MX).load(LNDZ).store(AX_MZ)
    p.push32(AIRSHOT_R2).store(AX_ND).emit(f"call {L_NEARMARK}")
    p.load(AX_NT).store(AX_ST)
    p.push(-1).load(AX_NT).emit("lt", f"jz {ad_}_nb")
    p.load(AX_NX).store(AX_MX).load(AX_NZ).store(AX_MZ)
    p.mark(f"{ad_}_nb")
    p.load(AX_MX).load(PX).emit("sub").store(W["qx"]).load(AX_MZ).load(PZ).emit("sub").store(W["qz"])
    p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").push(int(0.01 * ONE)).emit("lt", f"jz {ad_}_f", f"jmp {ad_}")
    p.mark(f"{ad_}_old")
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
if LASERSTILL:                                    # (LASERSTILL: no laser in the air or on the move)
    p.load(F["py"]).emit(f"jz {sg_}_st", f"jmp {sg_}")
    p.mark(f"{sg_}_st")
    p.load(F["spd"]).emit("abs").push(RUN_STAND).emit("lt", f"jz {sg_}")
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
    p.load(int(HNDW)).load(AG_S if ARMGUN else F["ps"]).push(int(MUZZLE_F * ONE)).emit("mulq", "sub").store(RAY["ox"])   # ahead = (-sin, cos)
    p.load(int(HNDW) + 2).load(AG_C if ARMGUN else F["pc"]).push(int(MUZZLE_F * ONE)).emit("mulq", "add").store(RAY["oz"])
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
if MAPMODE:
    # THE MARK'S BEARING: a node marked on the map, in the city's live play -- found every eighth frame (the bisection)
    # and kept in the mark's bits 13 up; the bearing's scratch put back as it was. (It drew a line on the ground first,
    # his "Ground line"; of that on the Pocket: "i dont like the way marker line, i think the old city had a better
    # waypoint as an arrow over the player, use that" -- P19's pointer, below, where the display list is closed.)
    def _cs_build():
        """CSTATE: games/tnd/c/citystate.c, its cells the title film's freed words past the city's own (FS_LO+65 on)"""
        global CS_MOD
        if CS_MOD is not None:
            return
        from zeta import zcc
        pool_ = [FS_LO + 65]

        def alloc_(name_, n_=1):
            a_ = pool_[0]
            pool_[0] += n_
            assert pool_[0] <= FS_LO + FS_N, f"citystate.c: the freed words are spent at {name_}"
            return a_
        defs_ = dict(NKEYS=len(LK_KEYS), NSAVES=len(SV_NODES), PX0=PX0, PY0=PY0, OXA=int(OXA), OYA=int(OYA),
                     NEAR=int(40 * ONE), BOB=int(0.3 * ONE) // 256, BOB0=int(0.5 * ONE), LDW=LDW, SVD=SVD, OL_CAP=OL_CAP,
                     OBJFLAGS=spec.OBJ_CART | spec.OBJ_EDGE, CS_MAGIC=spec.s32(CS_MAGIC), CS_VER=CS_VER,
                     CS_VFAR=CS_VFAR, CS_VMAGIC=spec.s32(CS_VMAGIC))
        lists_ = {"KEY_NODES": [n_ for n_, _ in LK_KEYS], "KEY_KINDS": [k_ for _, k_ in LK_KEYS],
                  "KEY_BITS": [1 << (8 + q_) for q_ in range(len(LK_KEYS))],
                  "KEY_COUNTS": [1 << (2 * k_) for _, k_ in LK_KEYS], "SAVE_NODES": list(SV_NODES)}
        src_ = "".join(f"#define {k_} {', '.join(map(str, v_))}\n" for k_, v_ in lists_.items())
        src_ += (HERE / "c" / "citystate.c").read_text()
        CS_MOD = zcc.Module(src_, prefix="cs", defines=defs_, alloc=alloc_,
                            externs={"KEYS": KEYS, "SVF": SVF, "REC": REC, "PX": int(PX), "PZ": int(PZ), "CZ_OWN": CZ_OWN,
                                     "FRAME": spec.REG_FRAME, "NOBJ": int(NOBJ)},
                            objects=(NOBJ, lambda g_, n_, f_: g_.object(n_, *f_)))
        print(f"citystate.c: {len(CS_MOD.fns)} functions, cells to {pool_[0] - FS_LO} of the freed words")

    def _fields_draw(p, fl_):
        # THE FORCE FIELDS, DRAWN: the crossings of the 5x5 nodes about him (his node kept in CZ_DR, for the walls' test),
        # each a field of bars; it sinks into the street as he comes within 22 units -- open -- and rises as he goes; the
        # bars climb, a light running up them. Six at most, and only with room in the list.
        assert not os.environ.get("TND_CITYDRIFT")
        FI_, FU_, FV_, FX_, FZ_ = W["bx"], W["bz"], W["qy"], W["qx"], W["qz"]
        # (on the city's live page: the compass's own test has passed)
        city_node(p, PRVX, PRVZ)                         # (where he stood: city_node answers -1 for PX itself -- P77's hall)
        FLD_N = globals()["FLD_N"] or CZ_DR              # (FARSTATE: its own word; else the gang's count, as it was)
        p.load(CT["n"]).store(FLD_N)
        if CSTATE:
            _cs_build()
        if CITYLOCKS:                                    # (the locked seal's and the keys' descriptors: once, by their first word)
            p.load(LDW).push32(LK_W[0]).emit("sub", f"jz {fl_}_kd")
            for i_, w_ in enumerate(LK_W + KY_W):
                p.push32(w_).store(LDW + i_)
            if CSTATE:                                   # (and the C module's tables, the same once)
                CS_MOD.init(p)
            p.mark(f"{fl_}_kd")
        p.load(FIELD_DW).push32(FIELD_W[0]).emit("sub", f"jz {fl_}_dd")       # (its descriptor, only when it is not there -- the
        p.load(spec.DMA_GO).emit(f"jz {fl_}_dm", f"jmp {fl_}_dd")             #  mover is the way's and the HUD's every other frame)
        p.mark(f"{fl_}_dm")
        p.push32(FIELD_CR).store(spec.DMA_SRC).set(spec.DMA_DST, FIELD_DW).set(spec.DMA_LEN, 5).set(spec.DMA_GO, 1)
        p.mark(f"{fl_}_dd")
        p.set(FI_, 0)
        p.mark(f"{fl_}_l")
        # (FI: two a node, the north crossing and the east; the node -2..2 each way of his)
        p.load(FI_).emit("shr 1").push(205).emit("mul", "shr 10").store(FV_)          # (FI // 2 // 5, for FI < 50)
        p.load(FI_).emit("shr 1").load(FV_).push(5).emit("mul", "sub").push(-2).emit("add").load(FLD_N).push(15).emit("and", "add").store(FU_)
        p.load(FV_).push(-2).emit("add").load(FLD_N).emit("shr 4", "add").store(FV_)
        p.load(FU_).load(FV_).emit("or").push(-16).emit("and", f"jz {fl_}_in", f"jmp {fl_}_nx")   # (0..15 both: the window)
        p.mark(f"{fl_}_in")
        p.push(int(CMAP)).load(FV_).emit("shl 4").load(FU_).emit("add", "add", "loadi").store(W["c"])
        p.load(FI_).push(1).emit("and").store(W["s"])                              # (the side: 0 north, 1 east)
        p.load(W["c"]).emit("shr 8").load(W["s"]).emit(f"jz {fl_}_b8")
        p.emit("shr 1")
        p.mark(f"{fl_}_b8")
        p.push(1).emit("and", f"jz {fl_}_nx")
        p.load(NOBJ).push(OL_CAP - 12).emit("lt", f"jz {fl_}")
        # (its place: the node's middle, and half a node toward the side -- east: z; north: x)
        assert TILE == 16 and HT == 8 and OXA == int(OXA) and OYA == int(OYA)
        p.load(FU_).emit("shl 4").load(W["s"]).emit("shl 3", "add").push(int(-OXA)).emit("add", "shl 16").store(FZ_)
        p.load(W["s"]).emit("shl 3").push(int(OYA - 8)).emit("add").load(FV_).emit("shl 4", "sub", "shl 16").store(FX_)
        # (sunk by his nearness: 22 units off it stands, 12 it is gone; and the light's climb)
        p.load(PX).load(FX_).emit("sub", "abs").load(PZ).load(FZ_).emit("sub", "abs", "add").push32(int(FIELD_SINK * ONE)).emit("sub", "mini 0")
        p.emit("dup", "shr 1", "add").store(W["y"])         # (minus the sink: half again as fast as he comes -- gone 7 units nearer)
        if CITYLOCKS:
            # (LOCKED -- its combo in the node's bits 10-15, and he short of it: the bone seal, standing, and above it the
            #  keys it asks for -- a kind a group, red, green, yellow, a crystal for each)
            p.push(FIELD_DW).store(FV_)
            p.load(W["c"]).emit("shr 10").push(63).emit("and").store(CZ_DRV)
            p.load(CZ_DRV).emit(f"jz {fl_}_op")
            _keys_short(p, CZ_DRV)
            p.emit(f"jz {fl_}_op")
            p.push(LDW).store(FV_).set(W["y"], 0)
            for k_ in range(3):
                for j_ in range(3):
                    pp_ = f"{fl_}_p{k_}{j_}"
                    p.push(j_).load(CZ_DRV).emit(*((f"shr {2 * k_}",) if k_ else ())).push(3).emit("and", "lt", f"jz {pp_}")
                    p.load(NOBJ).push(OL_CAP - 12).emit("lt", f"jz {pp_}")
                    d_ = int(((k_ - 1) * 2.4 + (j_ - 1) * 0.7) * ONE)
                    p.object(NOBJ, LDW + 5 + 5 * k_,
                             lambda g_, d_=d_: g_.load(FX_).load(W["s"]).push32(d_).emit("mul", "add"),
                             lambda g_: g_.push32(int(6.1 * ONE)),      # (under the lintel, over the script)
                             lambda g_, d_=d_: g_.load(FZ_).push(1).load(W["s"]).emit("sub").push32(d_).emit("mul", "add"),
                             lambda g_: g_.load(spec.REG_FRAME).emit("shl 3").push(1023).emit("and").push32(1 << 30).emit("or"),
                             lambda g_: g_.push32(spec.OBJ_CART | spec.OBJ_EDGE))
                    p.mark(pp_)
            p.mark(f"{fl_}_op")
        p.object(NOBJ,
                 (lambda g_: g_.load(FV_)) if CITYLOCKS else FIELD_DW,
                 lambda g_: g_.load(FX_),
                 lambda g_: g_.load(W["y"]),
                 lambda g_: g_.load(FZ_),
                 lambda g_: g_.load(W["s"]).emit("shl 8").push32(2 << 30).emit("or"),          # (outlined in colour 2: the Palace's crimson)
                 lambda g_: g_.push32(spec.OBJ_CART | spec.OBJ_EDGE))
        p.mark(f"{fl_}_nx")
        p.addi(FI_, 1).load(FI_).push(50).emit("lt", f"jz {fl_}", f"jmp {fl_}_l")
        p.mark(fl_)
        if CITYLOCKS:
            # (THE KEYS: his node, the city's own; one he stands on is his -- its bit, and its kind's count; the rest within
            #  forty units are drawn, turning and bobbing, outlined in the tell's yellow)
            p.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_OWN).emit("shr 6").push(63).emit("and", "add").push(-PY0).emit("add", "maxi 0", "mini 63", "shl 6")
            p.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_OWN).push(63).emit("and", "add").push(-PX0).emit("add", "maxi 0", "mini 63", "add")
            p.store(W["c"])
            if CSTATE:                                   # (CSTATE: the keys in C -- games/tnd/c/citystate.c)
                CS_MOD.call(p, "keys_frame", lambda g_: g_.load(W["c"]))
            else:
                for q_, (kn_, kk_) in enumerate(LK_KEYS):
                    kq_ = f"{fl_}_k{q_}"
                    p.load(KEYS).emit(f"shr {8 + q_}").push(1).emit("and", f"jz {kq_}_h", f"jmp {kq_}")     # (taken)
                    p.mark(f"{kq_}_h")
                    p.load(W["c"]).push(kn_).emit("eq", f"jz {kq_}_d")
                    p.load(KEYS).push32((1 << (8 + q_)) + (1 << (2 * kk_))).emit("add").store(KEYS).emit(f"jmp {kq_}")
                    p.mark(f"{kq_}_d")
                    kx_, ky_ = kn_ % 64, kn_ // 64
                    p.push(kx_ + PX0).load(CZ_OWN).push(63).emit("and", "sub", "shl 4").push(int(-OXA)).emit("add", "shl 16").store(FZ_)
                    p.push(int(OYA) - 16 * (ky_ + PY0)).load(CZ_OWN).emit("shr 6").push(63).emit("and", "shl 4", "add", "shl 16").store(FX_)
                    p.load(PX).load(FX_).emit("sub", "abs").load(PZ).load(FZ_).emit("sub", "abs", "add").push32(int(40 * ONE)).emit("lt", f"jz {kq_}")
                    p.load(NOBJ).push(OL_CAP - 12).emit("lt", f"jz {kq_}")
                    p.object(NOBJ, LDW + 20 + 5 * kk_,
                             lambda g_: g_.load(FX_),
                             lambda g_, q_=q_: g_.load(spec.REG_FRAME).push(37 * q_).emit("add", "shl 3").push(1023).emit("and").push(511).emit("sub", "abs").push32(int(0.3 * ONE) // 256).emit("mul").push32(int(0.5 * ONE)).emit("add"),
                             lambda g_: g_.load(FZ_),
                             lambda g_, q_=q_: g_.load(spec.REG_FRAME).push(97 * q_).emit("add", "shl 2").push(1023).emit("and").push32(1 << 30).emit("or"),
                             lambda g_: g_.push32(spec.OBJ_CART | spec.OBJ_EDGE))
                    p.mark(kq_)
            if CITYSAVE:
                # (THE SAVE POINTS: drawn within forty units; the one he stands on, if he was not on it, saves -- and its
                #  slab is green while he stays. Walked off, it may save again)
                p.load(SVD).push32(SV_W[0]).emit("sub", f"jz {fl_}_sd")
                for i_, w_ in enumerate(SV_W):
                    p.push32(w_).store(SVD + i_)
                p.mark(f"{fl_}_sd")
                if CSTATE:                               # (CSTATE: the save points in C)
                    CS_MOD.call(p, "saves_frame", lambda g_: g_.load(W["c"]))
                else:
                    for q_, n_ in enumerate(SV_NODES):         # (off the one he stood on: free to save there again)
                        p.load(SVF).push(15).emit("and").push(q_ + 1).emit("eq").load(W["c"]).push(n_).emit("eq", "push 1", "xor", "and", f"jz {fl_}_so{q_}")
                        p.load(SVF).push32(~15 & 0xFFFFFFFF).emit("and").store(SVF)
                        p.mark(f"{fl_}_so{q_}")
                    for q_, n_ in enumerate(SV_NODES):
                        sq_ = f"{fl_}_sv{q_}"
                        p.load(W["c"]).push(n_).emit("eq", f"jz {sq_}_d")
                        p.load(SVF).push(15).emit("and").push(q_ + 1).emit("eq", f"jz {sq_}_s", f"jmp {sq_}_d")
                        p.mark(f"{sq_}_s")
                        _rec_build(p, f"{sq_}_r", q_)
                        p.load(SVF).push32(~15 & 0xFFFFFFFF).emit("and").push(q_ + 1).emit("or").store(SVF)
                        p.mark(f"{sq_}_d")
                        kx_, ky_ = n_ % 64, n_ // 64
                        p.push(kx_ + PX0).load(CZ_OWN).push(63).emit("and", "sub", "shl 4").push(int(-OXA)).emit("add", "shl 16").store(FZ_)
                        p.push(int(OYA) - 16 * (ky_ + PY0)).load(CZ_OWN).emit("shr 6").push(63).emit("and", "shl 4", "add", "shl 16").store(FX_)
                        p.load(PX).load(FX_).emit("sub", "abs").load(PZ).load(FZ_).emit("sub", "abs", "add").push32(int(40 * ONE)).emit("lt", f"jz {sq_}")
                        p.load(NOBJ).push(OL_CAP - 12).emit("lt", f"jz {sq_}")
                        p.object(NOBJ,
                                 lambda g_, q_=q_: g_.load(SVF).push(15).emit("and").push(q_ + 1).emit("eq").push(5).emit("mul").push(SVD).emit("add"),
                                 lambda g_: g_.load(FX_),
                                 lambda g_: g_.push(0),
                                 lambda g_: g_.load(FZ_),
                                 lambda g_: g_.push32(1 << 30),
                                 lambda g_: g_.push32(spec.OBJ_CART | spec.OBJ_EDGE))
                        p.mark(sq_)
    _g, cl_ = p_main, p_main.label("compass")
    if SECTORMAP:
        # (THE WAY, EXACT: the mark's number in the streets' walk is brought once (the mark's bits 13 up, bit 25 when it is
        #  in); his node's two words of the way each frame the mover is free; then which way out of his node the mark
        #  lies -- into the branch that holds its number, or back toward the start -- into the cursor's cell, idle in
        #  play: 0 east, 1 north, 2 west, 3 south; 4 none (no mark, or he stands on it). Three cells of the street
        #  gang's old search hold what the mover brings.)
        RT_A, RT_B, RT_T = CZ_W1, CZ_ST, CZ_SN
        assert FOGSWARM and RT_B == RT_A + 1     # (the old search that used these cells is not walked under FOGSWARM)
        # (the way is kept in the mark's own word, bits 27..29: 0 none; 1 east, 2 north, 3 west, 4 south -- the cursor's
        #  cell is the pause's, kept across it. The mover is asked one frame in eight: the others who wait on it are not starved.)
        _g.load(PAGEC).push(2 if FIGHTPAGE else 1).emit("eq", f"jz {cl_}_all" if FIELDS else f"jz {cl_}")
        if FIELDS:
            _fields_draw(_g, _g.label("fields"))
            if CSTATE:                                   # (its functions' bodies, jumped over)
                cso_ = _g.label("csover")
                _g.emit(f"jmp {cso_}")
                CS_MOD.emit(_g)
                _g.mark(cso_)
                print(f"citystate.c: {CS_MOD.words_emitted} words of program")
        _g.load(CZ_NX).push(4096).emit("and", f"jz {cl_}")
        _g.load(CZ_NX).emit("shr 26").push(1).emit("and", f"jz {cl_}_np")          # (its number asked: in)
        _g.load(CZ_NX).emit("shr 25").push(1).emit("and", f"jz {cl_}_tin", f"jmp {cl_}_np")
        _g.mark(f"{cl_}_tin")
        _g.load(spec.DMA_GO).emit(f"jz {cl_}_tin2", f"jmp {cl_}")                  # (still waiting on the mover)
        _g.mark(f"{cl_}_tin2")
        _g.load(CZ_NX).push32(~(4095 << 13) & 0xFFFFFFFF).emit("and").load(RT_T).push(4095).emit("and", "shl 13", "or")
        _g.push32(1 << 25).emit("or").store(CZ_NX)
        _g.mark(f"{cl_}_np")
        _g.load(spec.REG_FRAME).push(7).emit("and", f"jz {cl_}_ph", f"jmp {cl_}_calc")
        _g.mark(f"{cl_}_ph")
        _g.load(spec.DMA_GO).emit(f"jz {cl_}_free", f"jmp {cl_}_calc")
        _g.mark(f"{cl_}_free")
        _g.load(CZ_NX).emit("shr 25").push(1).emit("and", f"jz {cl_}_askt")
        # (his node, the city's own: the block's place and his in it)
        _g.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_OWN).push(63).emit("and", "add").push(-PX0).emit("add", "maxi 0", "mini 63")
        _g.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_OWN).emit("shr 6").push(63).emit("and", "add").push(-PY0).emit("add", "maxi 0", "mini 63")
        _g.emit("shl 6", "add", "shl 1").push32(SM_ROUTE).emit("add").store(spec.DMA_SRC)
        _g.set(spec.DMA_DST, RT_A).set(spec.DMA_LEN, 2).set(spec.DMA_GO, 1).emit(f"jmp {cl_}")
        _g.mark(f"{cl_}_askt")
        _g.load(CZ_NX).emit("shr 26").push(1).emit("and", f"jz {cl_}_askt2", f"jmp {cl_}")
        _g.mark(f"{cl_}_askt2")
        _g.load(CZ_NX).push(4095).emit("and", "shl 1").push32(SM_ROUTE).emit("add").store(spec.DMA_SRC)
        _g.set(spec.DMA_DST, RT_T).set(spec.DMA_LEN, 1).set(spec.DMA_GO, 1)
        _g.load(CZ_NX).push32(1 << 26).emit("or").store(CZ_NX).emit(f"jmp {cl_}")
        _g.mark(f"{cl_}_calc")
        _g.load(CZ_NX).emit("shr 25").push(1).emit("and", f"jz {cl_}")
        _g.load(RT_A).load(RT_B).emit("or", f"jz {cl_}")                           # (his node's words not in yet)
        # ( t - pre(u) ): under nothing, or past its branch: back, by the parent's way; nothing: he is on it
        _g.load(CZ_NX).emit("shr 13").push(4095).emit("and").store(W["dc"])
        _g.load(W["dc"]).load(RT_A).push(4095).emit("and", "sub").store(W["dg"])
        _g.load(W["dg"]).emit(f"jz {cl_}_here")
        _g.load(W["dg"]).push(0).emit("lt").load(RT_A).emit("shr 12").push(4095).emit("and").load(W["dg"]).emit("lt", "or", f"jz {cl_}_down")
        _g.load(RT_A).emit("shr 24").push(3).emit("and", "push 1", "add").store(W["dg"]).emit(f"jmp {cl_}_put")
        _g.mark(f"{cl_}_here")
        _g.set(W["dg"], 0).emit(f"jmp {cl_}_put")
        _g.mark(f"{cl_}_down")                           # (in his branch: the first of its branches whose next begins past the mark)
        _g.load(RT_B).emit("shr 28").push(3).emit("and")                                         # (the third's way, unless...)
        _g.load(RT_A).emit("shr 26").push(3).emit("and").push(2).emit("eq")
        _g.load(W["dc"]).load(RT_B).emit("shr 12").push(4095).emit("and", "lt", "or", f"jz {cl_}_k2")
        _g.emit("drop").load(RT_B).emit("shr 26").push(3).emit("and")
        _g.mark(f"{cl_}_k2")
        _g.load(RT_A).emit("shr 26").push(3).emit("and").push(1).emit("eq")
        _g.load(W["dc"]).load(RT_B).push(4095).emit("and", "lt", "or", f"jz {cl_}_k1")
        _g.emit("drop").load(RT_B).emit("shr 24").push(3).emit("and")
        _g.mark(f"{cl_}_k1")
        _g.push(1).emit("add").store(W["dg"])
        _g.mark(f"{cl_}_put")
        _g.load(CZ_NX).push32(~(7 << 27) & 0xFFFFFFFF).emit("and").load(W["dg"]).emit("shl 27", "or").store(CZ_NX)
        _g.mark(cl_)
        if STREETMAP:
            # (WHERE HE HAS BEEN, BY SECTOR: every eighth frame his node's word of the sectors' table is asked into the
            #  mark's cell of the way (free but for the frame the mark's number is asked in, the round's first); two
            #  frames on, if it came -- a node's word has bit 13 and nothing above -- SM_VMAGIC is put at his sector's
            #  word of the far memory: a word, no reading back. Not cleared: been-in lasts until the power is cut.)
            if not FIELDS:                       # (FIELDS: the compass's own test took the page)
                _g.load(PAGEC).push(2 if FIGHTPAGE else 1).emit("eq", f"jz {cl_}_nv")
            _g.load(spec.REG_FRAME).push(7).emit("and").store(W["dg"])
            _g.load(W["dg"]).push(3).emit("eq", f"jz {cl_}_v5")
            _g.load(spec.DMA_GO).emit(f"jz {cl_}_va", f"jmp {cl_}_nv")
            _g.mark(f"{cl_}_va")
            _g.set(RT_T, 0)                          # (the mark's number, asked on the round's first frame, was read on its second)
            _g.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_OWN).emit("shr 6").push(63).emit("and", "add").push(-PY0).emit("add", "maxi 0", "mini 63", "shl 6")
            _g.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_OWN).push(63).emit("and", "add").push(-PX0).emit("add", "maxi 0", "mini 63", "add")
            _g.push32(SM_NODES).emit("add").store(spec.DMA_SRC)
            _g.set(spec.DMA_DST, RT_T).set(spec.DMA_LEN, 1).set(spec.DMA_GO, 1).emit(f"jmp {cl_}_nv")
            _g.mark(f"{cl_}_v5")
            _g.load(W["dg"]).push(5).emit("eq", f"jz {cl_}_nv")
            _g.load(RT_T).emit("shr 13").push(1).emit("eq", f"jz {cl_}_nv")
            _g.load(spec.FAR_GO).emit(f"jz {cl_}_vf", f"jmp {cl_}_nv")
            _g.mark(f"{cl_}_vf")
            _g.load(RT_T).push(511).emit("and").push32(0xF00000).emit("add").store(spec.FAR_ADDR)
            _g.push32(0x5A17ED01).store(RT_T)
            _g.set(spec.FAR_DMEM, RT_T).set(spec.FAR_LEN, 1).set(spec.FAR_GO, spec.FAR_STORE)
            _g.mark(f"{cl_}_nv")
            if FIELDS:
                _g.mark(f"{cl_}_all")
    else:
        if FIGHTPAGE:
            _g.load(PAGEC).push(2).emit("eq", f"jz {cl_}")
        else:
            _g.load(PAGEC).emit(f"jz {cl_}")
        _g.load(CZ_NX).emit(f"jz {cl_}")
        _g.load(NOBJ).push(OL_CAP - 14).emit("lt", f"jz {cl_}")
        _g.load(spec.REG_FRAME).push(7).emit("and", f"jz {cl_}_b", f"jmp {cl_}_d")
        _g.mark(f"{cl_}_b")
        _g.load(F["brg"]).load(W["qx"]).load(W["qz"])
        _g.push32(int((OYA - HT) * ONE)).load(CZ_NX).emit("shr 6").push(63).emit("and").load(CZ_OWN).emit("shr 6").push(63).emit("and", "sub")
        _g.push(PY0).emit("add", f"shl {TSH}", "sub").load(PX).emit("sub").store(W["qx"])
        _g.load(CZ_NX).push(63).emit("and").load(CZ_OWN).push(63).emit("and", "sub").push(PX0).emit("add", f"shl {TSH}")
        _g.push32(int((HT - OXA) * ONE)).emit("add").load(PZ).emit("sub").store(W["qz"])
        _g.emit(f"call {L_YAW}")
        _g.load(CZ_NX).push32(~(1023 << 13) & 0xFFFFFFFF).emit("and").load(F["brg"]).push(1023).emit("and", "shl 13", "or").store(CZ_NX)
        _g.store(W["qz"]).store(W["qx"]).store(F["brg"])
        _g.mark(f"{cl_}_d")
        _g.mark(cl_)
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
if DISMEMBER:                                  # (DISMEMBER: a part at rest lies flat -- its turn's low ten bits 768 + 341 a
    p.load(FRQ).push(6).emit("add", "loadi", "dup", "shr 24").push(341).emit("mul").push(768).emit("add")   # part: pitch
    p.push(1023).emit("and", "swap").push(-1024).emit("and", "or")                                   # 256 / 255 / 254, each
    p.load(FRQ).push(6).emit("add", "storei")                                                         # its own way round)
p.mark(f"{fp_}_d")
p.load(NOBJ).push(OL_CAP - 3).emit("lt", f"jz {fp_}_n")
p.object(NOBJ, (f"load {int(FRQ)}", "push 6", "add", "loadi", "shr 24", "push 5", "mul", f"push {PART_D}", "add")
         if DISMEMBER else FRAG_M,
         (f"load {int(FRQ)}", "loadi"), (f"load {int(FRQ)}", "push 1", "add", "loadi"),
         (f"load {int(FRQ)}", "push 2", "add", "loadi"),
         (f"load {int(FRQ)}", "push 6", "add", "loadi", "dup", "push 1023", "and", "swap", "push 3", "mul",
          "push 1023", "and", "shl 10", "or"),
         (lambda g_: g_.push32(spec.OBJ_CULL | spec.OBJ_CART | PAWN_TINT)) if DISMEMBER else spec.OBJ_CULL)
p.mark(f"{fp_}_n")
p.addi(FRI, 1).load(FRI).push(FR_N).emit("lt", f"jz {fp_}_e", f"jmp {fp_}_l")
p.mark(f"{fp_}_e")
# P15: the spark, last in the list, while its frames last
sk_ = p.label("spark")
if SLOWFX:                                     # (K26: the spark's frames count as before -- the push-in reads them --
    p.load(int(SPK) + 3).load(SLOWFX_SPKP).emit("eq", f"jz {sk_}_r", f"jmp {sk_}_k")   # and the drawn spark is loaded
    p.mark(f"{sk_}_r")                                                                 # when they were written,
    p.load(int(SPK) + 3).store(SLOWFX_SPK)                                             # counted in fight time)
    p.mark(f"{sk_}_k")
    p.load(int(SPK) + 3).emit(f"jz {sk_}_f")
    p.addi(int(SPK) + 3, -1)
    p.mark(f"{sk_}_f")
    p.load(int(SPK) + 3).store(SLOWFX_SPKP)
    p.load(SLOWFX_SPK).emit(f"jz {sk_}")
    p.load(F["skip"]).emit(f"jz {sk_}_c", f"jmp {sk_}_h")
    p.mark(f"{sk_}_c")
    p.addi(SLOWFX_SPK, -1)
    p.mark(f"{sk_}_h")
else:
    p.load(int(SPK) + 3).emit(f"jz {sk_}")
    p.addi(int(SPK) + 3, -1)
_SKC = int(SLOWFX_SPK) if SLOWFX else int(SPK) + 3
if SPRAY:                                      # (SPRAY: the gore burst a spray -- its stage by the frames left, two of
    p.load(SPKM).push(GORE_M).emit("eq", f"jz {sk_}_ns")                 #  each, thrown the way he faces, twice)
    for turn in (0, 1):
        p.object(NOBJ, (f"load {_SKC}", "shr 1", "mini 3", "push 3", "swap", "sub", "push 5", "mul", f"push {SPRAY_D}", "add"),
                 (f"load {int(SPK)}",), (f"load {int(SPK) + 1}",), (f"load {int(SPK) + 2}",),
                 (f"load {int(HEAD)}", f"push {(1024 - 44) if turn == 0 else 44}", "add", "push 1023", "and"),
                 lambda g_: g_.push32(spec.OBJ_CART))
    p.emit(f"jmp {sk_}")
    p.mark(f"{sk_}_ns")
for turn in (0, 1):
    p.object(NOBJ, (f"load {int(SPKM)}",) if L2 else SPARK_M, (f"load {int(SPK)}",), (f"load {int(SPK) + 1}",),
             (f"load {int(SPK) + 2}",),
             (f"load {_SKC}", f"push {150 + 21 * turn}", "mul",
              f"push {turn * 300}", "add", "push 1023", "and",
              f"load {_SKC}", f"push {97 + 60 * turn}", "mul", "push 1023", "and",
              "shl 10", "or"),
             0)
p.mark(sk_)
if CITYBOX:                          # (CITYBOX's sector map: the pause listed it -- this frame's list is that, untouched)
    smk_ = _SMK or p.label("sectormap")
    p.load(spec.CAM_ORTHO).push32(CZ_MAPZO).emit("eq", f"jz {smk_}_n", f"jmp {smk_}")
    p.mark(f"{smk_}_n")
ol_count(p)
if PALACE and HUDPL and _hp.HUDSTYLE:
    # HUDSTYLE: THE PAUSE AND THE JUDGMENT ARE PAGES ON BLACK (his rule: black is a seam or a menu): nothing of the
    # world is listed in their frames. (What the glass kept of the bodies is kept through a pause: GSTALE.)
    bk_ = p.label("blackpage")
    p.load(PZF)
    if LADDER:
        p.load(MREC).emit("or")                             # (LADDER: the records' page is black, as the judgment's)
        if RESET_ON:
            p.load(MRST).emit("or")                         # (and the page that asks)
        if SETTINGS:
            p.push(1).load(MSET).emit("lt").load(MSET).push(4).emit("lt", "and", "or")   # (and the settings' pages: 2, 3 -- not the tutorial's run)
    p.emit(f"jz {bk_}_j")
    if _SMK:
        p.mark(f"{_SMK}_bk")                     # (PAUSEFIX: the pause's frames that are not the map's come here)
    p.set(GSTALE, 1)
    ol_none(p).emit(f"jmp {bk_}")
    p.mark(f"{bk_}_j")
    p.push((DEATH_LEN if DEATHANIM else 30) - 1).load(F["dead"]).emit("lt").load(FLM).push(0).emit("eq", "and", f"jz {bk_}")   # (a frame before the dim lifts)
    ol_none(p)
    p.mark(bk_)
if CITYBOX:
    p.mark(smk_)

p = p_main                           # (the intro has no style, no HUD)
