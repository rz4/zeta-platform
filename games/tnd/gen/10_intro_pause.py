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
if PALACE and os.environ.get("TND_MENUCLEAN") == "1":
    # (MENUCLEAN: and nothing of the fight's glass is on the pause's -- time slowed left its curve on the glass (the
    #  game's program sets GRADE_SRC, the pause's did not clear it), and the room's material its own)
    pz.set(spec.GRADE_SRC, 0).set(spec.MAT_SRC, 0)
PZ_NEW = PALACE and HUDPL                                    # (P1: the pause in the HUD's lettering, three lines)
PZ_BOX = (54, 84, 265, 198)                                  # (its box on the glass: what the dim leaves clear)
if TUNEPAUSE:
    # TUNEPAUSE: THE TUNE PAGE, open (KTUNE) -- Up and Down a knob, Left and Right its step (to its own limits), B back to
    # the pause's lines. The pause's own keys are not read meanwhile.
    assert set(k_ for k_, _, _ in _hp.TUNE_KNOBS) <= set(k_[0] for k_ in KNOBS)
    _kn = [k_[0] for k_ in KNOBS]
    tu_ = f"{pc_}_tune"
    pz.load(KTUNE).emit(f"jz {tu_}_off")

    def _fresh_pz(b_):                                        # ( -- 1 if b_ is down now and was not )
        pz.emit("load 1").push(b_).emit("and").push(0).emit("eq").load(PV).push(b_).emit("and", "or").push(0).emit("eq")
    _fresh_pz(spec.PAD_B)
    pz.emit(f"jz {tu_}_nb")
    pz.set(KTUNE, 0).emit(f"jmp {pc_}_tdraw")
    pz.mark(f"{tu_}_nb")
    for b_, d_ in ((spec.PAD_DOWN, 1), (spec.PAD_UP, -1)):
        _fresh_pz(b_)
        pz.emit(f"jz {tu_}_r{b_}")
        pz.load(KSEL).push(d_).emit("add", "maxi 0", f"mini {len(_hp.TUNE_KNOBS) - 1}").store(KSEL)
        pz.mark(f"{tu_}_r{b_}")
    for b_, sg_ in ((spec.PAD_RIGHT, 1), (spec.PAD_LEFT, -1)):
        _fresh_pz(b_)
        pz.emit(f"jz {tu_}_v{b_}")
        for i_, (nm_, _, _) in enumerate(_hp.TUNE_KNOBS):
            k_ = _kn.index(nm_); _, _, st_, lo_, hi_ = KNOBS[k_]
            pz.load(KSEL).push(i_).emit("eq", f"jz {tu_}_k{b_}{i_}")
            pz.load(int(KN) + k_).push32(st_).emit("add" if sg_ > 0 else "sub")
            if sg_ > 0:
                pz.emit("dup").push32(hi_ + 1).emit("lt", f"jz {tu_}_x{b_}{i_}")
            else:
                pz.push32(lo_ - 1).emit("over", "lt", f"jz {tu_}_x{b_}{i_}")
            pz.store(int(KN) + k_).addi(int(KNOTCH) + k_, sg_).emit(f"jmp {pc_}_tdraw")
            pz.mark(f"{tu_}_x{b_}{i_}")
            pz.emit("drop", f"jmp {pc_}_tdraw")
            pz.mark(f"{tu_}_k{b_}{i_}")
        pz.mark(f"{tu_}_v{b_}")
    pz.emit(f"jmp {pc_}_tdraw")
    pz.mark(f"{tu_}_off")
if SECTORMAP:
    # THE MAP, AS PRIME'S (the player, of city34: "move towards the prime. the selectable for targeting is at the sector
    # level. rotate on the shoulders. x y are zoom in and out, if zooms out enough, it consolidates to a region map, the
    # full map"; "the zoom out should still show the lowest level but the selection is at a higher level"). The view
    # cell: bit 2 the map's cursor on, 8 the options open, 9-10 the bar's place, 11-20 the lens's turn, 21-23 the zoom
    # (0 his streets; 1-3 his region, a node a tile; 4-5 the city), 24 set once. The cursor is a RECORD's number -- a
    # sector's, or far out a region's -- its eight words brought when it moves; the mark is the sector's middle node
    # with its number above the bearing.
    assert CITYBOX and PZ_NEW
    CZ_MVE, CZ_TGT, CZ_CUR = CMAP + _cz_own + 5, CZ_NX, CZ_NY
    SM_ZL, SM_ZC = 26, 89                                          # (the zoom's lines: nearer, his streets; farther, the city)
    # (STREETMAP's zoom: 0 his sector and the sectors a door from it; 1..23 the streets, a window about the cursor;
    #  24..41 the regions' outlines, the whole city: 22 to 35.6 units of depth)
    SM_ZR, SM_ZMAX = 24, 41
    # (STREETMAP, one view -- the player, of city45: "i like the middle view the best with the grid, lets just be able to
    #  zoom in that all the way in till the player current sector takes up most of the screen. drop the other two, and
    #  when we zoom out the grid stays but the sectors just become the shading of the region, make sure its smooth with
    #  all the movements". The lens's depth is a cell, not a step: X multiplies it by 33/32 a frame, Y divides; what is
    #  shown eases to it -- and the lens's turn and place to theirs. Cells of the list's tail, the pause's own.)
    SM_ZT, SM_ZS, SM_YS = SM_HD, SM_HD + 1, SM_HD + 2            # (the depth asked; the depth shown; the turn shown, 64ths)
    SM_XS, SM_ZZ = SM_REC, SM_REC + 1                             # (the lens's place shown)
    SM_DMIN, SM_DMAX, SM_DOPEN = 98304, 2359296, 196608           # (1.5 to 36 units; each pause opens at 3)
    SM_VMAGIC, SM_VFAR = 0x5A17ED01, 0xF00000                      # (a chunk he has stood in: this word at its place in the far memory)
    sx_ = pz.label("smapin")

    def _fr(b_):                                                  # ( -- 1 if b_ is down now and was not )
        pz.emit("load 1").push(b_).emit("and").push(0).emit("eq").load(PV).push(b_).emit("and", "or").push(0).emit("eq")

    def _fget(sh_, mask_):
        return pz.load(CZ_MVE).emit(f"shr {sh_}").push(mask_).emit("and")

    def _fset(sh_, mask_):                                        # ( v -- )
        pz.push(mask_).emit("and", f"shl {sh_}").load(CZ_MVE).push32(~(mask_ << sh_) & 0xFFFFFFFF).emit("and", "or").store(CZ_MVE)

    def _rec_ok(no_):                                             # (the record brought is the cursor's, or to no_)
        pz.load(SM_REC + 7).emit("shr 9").push(511).emit("and").load(CZ_CUR).emit("eq", f"jz {no_}")

    def _back(head_, cell_=False):                                # (to the game, or the retry, or the leaving)
        # (...and the next pause opens IN the map -- the player: "it should feel very smooth to just like move into the map
        #  and then just like navigate it and pick a place real quickly": the cursor on, and put on him anew)
        if STREETMAP and EDGE_PALM:                               # (the outlines' first two colours back: the map lent them --
            pz.push32(c555(NEON_RGB) | c555(0xE01818) << 16).store(spec.EDGE_PAL)   #  the tell's yellow, the choice's red)
        if STREETMAP:                                             # ("it should start on the lowest": the zoom let go too)
            pz.load(CZ_MVE).push32(~(31 << 3 | 256 | 3 << 9 | 127 << 25) & 0xFFFFFFFF).emit("and").push32(4 | 1 << 25).emit("or").store(CZ_MVE)
            pz.set(CZ_CUR, 0).set(SM_LK, 0).set(SM_LK + 1, 0)
        else:
            pz.load(CZ_MVE).push32(~(31 << 3 | 256 | 3 << 9) & 0xFFFFFFFF).emit("and").push(4).emit("or").store(CZ_MVE).set(CZ_CUR, 511).set(SM_LK, 0)
        (pz.load(head_) if cell_ else pz.push(head_)).store(W["head"]).emit(f"jmp {pc_}_go")

    _hn = [0]

    def _on_him():                                                # the cursor on his sector -- or, far out, his region
        if STREETMAP:                                             # (the streets: the map's middle on him, when next drawn)
            pz.set(CZ_CUR, 0)
            return
        _hn[0] += 1
        lab_ = f"{sx_}_hr{_hn[0]}"
        pz.load(SM_LK).push(511).emit("and")
        _fget(25, 127); pz.push(SM_ZC).emit("lt", f"jz {lab_}")
        pz.emit(f"jmp {lab_}_e")
        pz.mark(lab_)
        pz.emit("drop").load(SM_LK).emit("shr 9").push(15).emit("and").push(SM_NS).emit("add")
        pz.mark(f"{lab_}_e")
        pz.store(CZ_CUR)
    def _put_him(snap_):                                          # (the cursor on his node, the lens's turn his, the depth the opening's)
        pz.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_OWN).push(63).emit("and", "add").push(-PX0).emit("add", "maxi 0", "mini 63")
        pz.emit("shl 6").push(32).emit("add")
        pz.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_OWN).emit("shr 6").push(63).emit("and", "add").push(-PY0).emit("add", "maxi 0", "mini 63")
        pz.emit("shl 6").push(32).emit("add", "shl 12", "or").push32(1 << 24).emit("or").store(CZ_CUR)
        pz.load(CZ_MVE).push32(~(1023 << 11 | 31 << 3) & 0xFFFFFFFF).emit("and").load(CY).push(128).emit("add").push(768).emit("and", "shl 11", "or")
        if snap_:
            pz.push(8 << 3).emit("or")                            # (the draw's: put the shown at the asked, the depth a little out)
        pz.store(CZ_MVE)
        pz.push32(SM_DOPEN).store(SM_ZT)
    pz.load(CITYF).emit(f"jz {sx_}")
    pz.set(W["head"], -1)
    pz.load(CZ_MVE).emit("shr 24").push(1).emit("and", f"jz {sx_}_init", f"jmp {sx_}_ok")
    pz.mark(f"{sx_}_init")
    pz.push32(1 << 24 | 128 << 11 | (1 if STREETMAP else 44) << 25 | 4).store(CZ_MVE).set(CZ_CUR, 0 if STREETMAP else 511)
    if STREETMAP:
        pz.set(SM_LK, 0).set(SM_LK + 1, 0)
    pz.mark(f"{sx_}_ok")
    for b_, d_ in ((spec.PAD_L, 8), (spec.PAD_R, 1016)):           # the shoulders turn the lens
        if STREETMAP:
            # (A QUARTER TURN A PRESS, eased -- the player, of city47: "its too laggy with the rotate and pan and zoom. we
            #  need to run at a good stable framerate". Measured on the simulated silicon, his frame at 1.5 units: 1.67M
            #  clocks, 193% of the frame, and 1.47M of it the grid alone -- a line a pixel wide and the glass long, laid
            #  ACROSS the glass, is walked as if it were the box it lies in. Laid along the glass's rows and columns it
            #  costs its pixels. So the map rests square to the glass, a quarter turn at a time.)
            _fr(b_); pz.emit(f"jz {sx_}_r{b_}")
            _fget(11, 1023); pz.push(256 if d_ == 8 else 768).emit("add"); _fset(11, 1023)
            pz.mark(f"{sx_}_r{b_}")
            continue
        pz.emit("load 1").push(b_).emit("and", f"jz {sx_}_r{b_}")
        _fget(11, 1023); pz.push(d_).emit("add"); _fset(11, 1023)
        pz.mark(f"{sx_}_r{b_}")
    for b_, d_ in ((spec.PAD_X, 1), (spec.PAD_Y, -1)):             # (the player: "a smooth zooming out, like holding the XY buttons.
        zt_ = f"{sx_}_z{b_}"                                       #  Make X zoom out and Y zoom in": a step a frame while held, 0..127;
        pz.emit("load 1").push(b_).emit("and", f"jz {zt_}")        #  across the city's line the cursor changes its kind)
        if STREETMAP:                                              # (the depth asked, a thirty-second a frame)
            pz.load(SM_ZT).emit("dup", "shr 5", "add" if d_ > 0 else "sub").store(SM_ZT)
            if d_ > 0:
                pz.load(SM_ZT).push32(SM_DMAX).emit("lt", f"jz {zt_}_c")
            else:
                pz.push32(SM_DMIN).load(SM_ZT).emit("lt", f"jz {zt_}_c")
            pz.emit(f"jmp {zt_}")
            pz.mark(f"{zt_}_c")
            pz.push32(SM_DMAX if d_ > 0 else SM_DMIN).store(SM_ZT)
            pz.mark(zt_)
            continue
        _fget(25, 127); pz.push(d_).emit("add", "maxi 0", "mini 127").store(W["c"])
        _fget(25, 127); pz.push(SM_ZC).emit("lt").load(W["c"]).push(SM_ZC).emit("lt", "eq", f"jz {zt_}_x", f"jmp {zt_}_s")
        pz.mark(f"{zt_}_x")                                        # (crossed: a region's record for a sector's, or its middle sector's)
        _rec_ok(f"{zt_}_him")
        if d_ > 0:
            pz.load(SM_REC + 5).emit("shr 12").push(15).emit("and").push(SM_NS).emit("add").store(CZ_CUR)
        else:
            pz.load(SM_REC + 5).emit("shr 16").push(511).emit("and").store(CZ_CUR)
        pz.load(W["c"]); _fset(25, 127)
        pz.emit(f"jmp {zt_}")
        pz.mark(f"{zt_}_him")
        pz.load(W["c"]); _fset(25, 127)
        _on_him()
        pz.emit(f"jmp {zt_}")
        pz.mark(f"{zt_}_s")
        _fget(25, 127); pz.push(SM_ZL - 1).emit("swap", "lt").load(W["c"]).push(SM_ZL).emit("lt", "and", f"jz {zt_}_s2")
        pz.load(SM_LK).push(1 << 13).emit("and", f"jz {zt_}_s2")
        pz.load(SM_LK).push(511).emit("and").store(CZ_CUR)         # (into his streets: the cursor on his own sector)
        pz.mark(f"{zt_}_s2")
        pz.load(W["c"]); _fset(25, 127)
        pz.mark(zt_)
    _fr(spec.PAD_START); pz.emit(f"jz {sx_}_ns")
    _back(0)
    pz.mark(f"{sx_}_ns")
    if MAPPEACE:                                                   # (W dc: a standing body the glass showed -- no map)
        pz.set(W["dc"], 0)
        for k_ in range(len(ENEMY)):
            pz.load(int(ENEMY[k_]["st"])).push(1).emit("eq").load(int(YGS) + k_).emit("push 0", "eq", "push 1", "xor", "and")
            pz.load(W["dc"]).emit("or").store(W["dc"])
        pz.load(W["dc"]).emit(f"jz {sx_}_pc")
        pz.load(CZ_MVE).push32(~4 & 0xFFFFFFFF).emit("and").store(CZ_MVE)
        pz.mark(f"{sx_}_pc")
    _fr(spec.PAD_SELECT); pz.emit(f"jz {sx_}_nsel")                # SELECT: the map's own button
    if STREETMAP:                                                  # (STREETMAP: back on HIM -- the cursor, the lens's turn, the opening's
        pz.load(CZ_MVE).push(4).emit("or").store(CZ_MVE)            #  depth -- from wherever the pad took the map; eased, not cut)
        _put_him(False)
        pz.emit(f"jmp {pc_}_dr")
    if MAPPEACE:
        pz.load(W["dc"]).emit(f"jz {sx_}_sok", f"jmp {pc_}_dr")
        pz.mark(f"{sx_}_sok")
    pz.load(CZ_MVE).push(4).emit("and", f"jz {sx_}_in")
    pz.load(CZ_MVE).push32(~4 & 0xFFFFFFFF).emit("and").store(CZ_MVE).emit(f"jmp {pc_}_dr")
    pz.mark(f"{sx_}_nsel")
    pz.load(CZ_MVE).push(4).emit("and", f"jz {sx_}_bar", f"jmp {sx_}_foc")
    pz.mark(f"{sx_}_in")                                           # (into the map: the cursor on him)
    pz.load(CZ_MVE).push(4).emit("or").store(CZ_MVE)
    _on_him()
    pz.emit(f"jmp {pc_}_dr")
    pz.mark(f"{sx_}_bar")                                          # THE BAR
    pz.load(CZ_MVE).push(256).emit("and", f"jz {sx_}_top")
    _fr(spec.PAD_LEFT); _fr(spec.PAD_RIGHT); pz.emit("or", f"jz {sx_}_o1")
    pz.push(3).load(P_CUR).emit("sub", "maxi 1", "mini 2").store(P_CUR)
    pz.mark(f"{sx_}_o1")
    _fr(spec.PAD_B); pz.emit(f"jz {sx_}_o2")
    pz.load(CZ_MVE).push32(~256 & 0xFFFFFFFF).emit("and").store(CZ_MVE)
    pz.mark(f"{sx_}_o2")
    _fr(spec.PAD_A); pz.emit(f"jz {pc_}_dr")
    _back(P_CUR, True)
    pz.mark(f"{sx_}_top")
    _fr(spec.PAD_RIGHT); pz.emit(f"jz {sx_}_t1")
    _fget(9, 3); pz.push(1).emit("add", "mini 2"); _fset(9, 3)
    pz.mark(f"{sx_}_t1")
    _fr(spec.PAD_LEFT); pz.emit(f"jz {sx_}_t2")
    _fget(9, 3); pz.push(1).emit("sub", "maxi 0"); _fset(9, 3)
    pz.mark(f"{sx_}_t2")
    _fr(spec.PAD_B); pz.emit(f"jz {sx_}_t3")
    _back(0)
    pz.mark(f"{sx_}_t3")
    _fr(spec.PAD_A); pz.emit(f"jz {pc_}_dr")
    if MAPPEACE:                                                   # (MAP, with a body on the glass: nothing)
        _fget(9, 3); pz.emit(f"jz {sx_}_pm", f"jmp {sx_}_pn")
        pz.mark(f"{sx_}_pm")
        pz.load(W["dc"]).emit(f"jz {sx_}_in", f"jmp {pc_}_dr")
        pz.mark(f"{sx_}_pn")
    _fget(9, 3); pz.emit(f"jz {sx_}_in")
    _fget(9, 3); pz.push(1).emit("eq", f"jz {sx_}_ex")
    pz.load(CZ_MVE).push(256).emit("or").store(CZ_MVE).set(P_CUR, 1).emit(f"jmp {pc_}_dr")
    pz.mark(f"{sx_}_ex")
    _back(0)
    pz.mark(f"{sx_}_foc")                                          # THE CURSOR
    _fr(spec.PAD_B); pz.emit(f"jz {sx_}_nb")
    pz.load(CZ_MVE).push32(~4 & 0xFFFFFFFF).emit("and").store(CZ_MVE).emit(f"jmp {pc_}_dr")
    pz.mark(f"{sx_}_nb")
    if STREETMAP:
        # (THE PAD MOVES THE MAP: the cursor is the glass's middle. CZ_CUR: its place, x in bits 0..9 and y in 10..19, in
        #  sixteenths of a node; bit 20: put on him this pause. Three sixteenths a frame held, by the lens's quarter.
        #  A: the mark on the NODE under it, or off it.)
        pz.load(CZ_CUR).emit("shr 24").push(1).emit("and", f"jz {sx_}_sput", f"jmp {sx_}_smv")
        pz.mark(f"{sx_}_sput")
        # (opened as he was LOOKING: the map's lens at the game's own turn, so ahead on the glass is ahead in the street;
        #  and from a little way out)
        _put_him(True)
        pz.emit(f"jmp {pc_}_dr")
        pz.mark(f"{sx_}_smv")
        # (the pad by the lens's own turn -- its sine and cosine, the last frame's: ahead on the glass is (cos, sin) in
        #  nodes east and north, right of it (sin, -cos); twelve sixty-fourths of a node a frame)
        for b_, (ex_, ey_) in ((spec.PAD_UP, ((3, 1), (2, 1))), (spec.PAD_DOWN, ((3, -1), (2, -1))),
                               (spec.PAD_RIGHT, ((2, 1), (3, -1))), (spec.PAD_LEFT, ((2, -1), (3, 1)))):
            pz.emit("load 1").push(b_).emit("and", f"jz {sx_}_m{b_}")
            for sh_, (cell_, sg_) in ((0, ex_), (12, ey_)):
                pz.load(CZ_CUR).emit(f"shr {sh_}").push(4095).emit("and").load(SM_PV + cell_).load(SM_ZS).emit("mulq").push(4 * sg_).emit("mulq", "add")   # (four depths a frame: the same pace on the glass)
                pz.emit("maxi 0", "mini 4095").store(W["s"])
                pz.load(CZ_CUR).push32(~(4095 << sh_) & 0xFFFFFFFF).emit("and").load(W["s"]).emit(f"shl {sh_}", "or").store(CZ_CUR)
            pz.mark(f"{sx_}_m{b_}")
        _fr(spec.PAD_A); pz.emit(f"jz {pc_}_dr")
        pz.load(CZ_CUR).emit("shr 18").push(63).emit("and", "shl 6").load(CZ_CUR).emit("shr 6").push(63).emit("and", "or").store(W["c"])
        pz.load(CZ_TGT).push(4095).emit("and").load(W["c"]).emit("eq")
        pz.load(CZ_TGT).push(4096).emit("and", "push 0", "eq", "push 1", "xor", "and", f"jz {sx_}_smk")
        pz.set(CZ_TGT, 0).emit(f"jmp {pc_}_dr")
        pz.mark(f"{sx_}_smk")
        pz.load(W["c"]).push(4096).emit("or").store(CZ_TGT).emit(f"jmp {pc_}_dr")
    pz.load(CZ_CUR).push(511).emit("eq", f"jz {sx_}_cur")          # (the pause just opened: his node's word, four frames, then on him)
    pz.load(SM_LK).push(1 << 13).emit("and", f"jz {pc_}_dr")       # (his node's word not in yet)
    _fget(3, 31); pz.push(4).emit("lt", f"jz {sx_}_onh")
    _fget(3, 31); pz.push(1).emit("add"); _fset(3, 31)
    pz.emit(f"jmp {pc_}_dr")
    pz.mark(f"{sx_}_onh")
    _on_him()
    pz.emit(f"jmp {pc_}_dr")
    pz.mark(f"{sx_}_cur")
    _rec_ok(f"{pc_}_dr")                                           # (its record not in yet: the pad waits a frame or three)
    pz.load(CZ_CUR).load(SM_LK).push(511).emit("and", "eq", f"jz {sx_}_nhd")   # (his own sector's: its doors kept)
    pz.load(SM_REC + 8).store(SM_HD).load(SM_REC + 9).store(SM_HD + 1)
    pz.mark(f"{sx_}_nhd")
    for b_, k0_ in ((spec.PAD_RIGHT, 0), (spec.PAD_UP, 1), (spec.PAD_LEFT, 2), (spec.PAD_DOWN, 3)):
        _fr(b_); pz.emit(f"jz {sx_}_d{b_}")
        _fget(19, 3); pz.push(k0_).emit("add").push(3).emit("and").store(W["c"])     # (the way on the glass, by the lens's quarter)
        # (NEAREST IN -- the player, of city38: "In the lowest view, I should be able to select an adjacent sector and I
        #  would have to move into that sector to see the next ones that are connected": the cursor goes only to a sector
        #  a door from HIS, by the way its door lies; a way with none, or the one it is on: back on his own)
        _fget(25, 127); pz.push(SM_ZL).emit("lt", f"jz {sx_}_f{b_}")
        pz.load(SM_HD + 1).emit("shr 9").push(1).emit("and", f"jz {pc_}_dr")
        pz.load(SM_HD + 1).push(511).emit("and")
        for k_ in range(3):
            pz.load(W["c"]).push(k_).emit("eq", f"jz {sx_}_h{b_}k{k_}")
            pz.emit("drop").load(SM_HD).emit(f"shr {9 * k_}").push(511).emit("and")
            pz.mark(f"{sx_}_h{b_}k{k_}")
        pz.store(W["c"])
        pz.load(W["c"]).push(511).emit("eq").load(W["c"]).load(CZ_CUR).emit("eq", "or", f"jz {sx_}_g{b_}")
        pz.load(SM_LK).push(511).emit("and").store(W["c"])
        pz.mark(f"{sx_}_g{b_}")
        pz.load(W["c"]).store(CZ_CUR).emit(f"jmp {pc_}_dr")
        pz.mark(f"{sx_}_f{b_}")
        pz.load(SM_REC + 7).push(511).emit("and")                                    # (south, unless...)
        for k_ in range(3):
            pz.load(W["c"]).push(k_).emit("eq", f"jz {sx_}_d{b_}k{k_}")
            pz.emit("drop").load(SM_REC + 6).emit(f"shr {9 * k_}").push(511).emit("and")
            pz.mark(f"{sx_}_d{b_}k{k_}")
        pz.store(CZ_CUR).emit(f"jmp {pc_}_dr")
        pz.mark(f"{sx_}_d{b_}")
    _fr(spec.PAD_A); pz.emit(f"jz {pc_}_dr")                       # A: the mark on this sector (a region's: its middle one), or off it
    pz.load(CZ_TGT).push(4095).emit("and").load(SM_REC + 5).push(4095).emit("and", "eq")
    pz.load(CZ_TGT).push(4096).emit("and", "push 0", "eq", "push 1", "xor", "and", f"jz {sx_}_mk")
    pz.set(CZ_TGT, 0).emit(f"jmp {pc_}_dr")
    pz.mark(f"{sx_}_mk")
    pz.load(SM_REC + 5).push(4095).emit("and").push(4096).emit("or").store(CZ_TGT)   # (its number in the walk: the play brings it)
    pz.emit(f"jmp {pc_}_dr")
    pz.mark(sx_)
if MAPMODE and not SECTORMAP:
    assert CITYBOX and PZ_NEW
    CZ_MVE, CZ_TGT, CZ_CUR = CMAP + _cz_own + 5, CZ_NX, CZ_NY      # (the view and the mode; the mark: 4096 | y << 6 | x; the cursor)
    mm_ = pz.label("mapmode")

    def _fr(b_):                                                  # ( -- 1 if b_ is down now and was not )
        pz.emit("load 1").push(b_).emit("and").push(0).emit("eq").load(PV).push(b_).emit("and", "or").push(0).emit("eq")
    pz.load(CITYF).emit(f"jz {mm_}")
    _fr(spec.PAD_L); _fr(spec.PAD_R); pz.emit("or", f"jz {mm_}_nz")           # L or R: the next view (in the map: region, whole)
    pz.load(CZ_MVE).push(3).emit("and").push(1).emit("add", "dup").push(3).emit("eq", f"jz {mm_}_z3")
    pz.emit("drop").load(CZ_MVE).emit("shr 2").push(1).emit("and")                                 # (past the whole: his sector, or in the map the region)
    pz.mark(f"{mm_}_z3")
    pz.load(CZ_MVE).push(4).emit("and", "or").store(CZ_MVE)
    pz.mark(f"{mm_}_nz")
    _fr(spec.PAD_SELECT); pz.emit(f"jz {mm_}_ns")
    pz.load(CZ_MVE).push(4).emit("and", f"jz {mm_}_in")
    pz.load(CZ_MVE).push(3).emit("and").store(CZ_MVE).emit(f"jmp {mm_}_ns")    # (out of the map)
    pz.mark(f"{mm_}_in")                                                       # (into it: the cursor on his node; at least the region)
    pz.load(CZ_MVE).push(3).emit("and", "maxi 1").push(4).emit("or").store(CZ_MVE)
    pz.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_OWN).push(63).emit("and", "add").push(-PX0).emit("add", "maxi 0", "mini 63")
    pz.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_OWN).emit("shr 6").push(63).emit("and", "add").push(-PY0).emit("add", "maxi 0", "mini 63")
    pz.emit("shl 6", "or").store(CZ_CUR)
    pz.mark(f"{mm_}_ns")
    if SECTORMAP:
        # THE BAR (the player, of city32: "remove the score since this is city and place the options at the top, it should
        # be map options and exit, exit is resume. options lets you retry or leave"): Left and Right along it, A takes --
        # MAP the map's cursor (as SELECT), OPTIONS its two (Left/Right, A; B back), EXIT the game; B the game too.
        # Its place in the view cell's bits 9 and 10, the options open bit 8; any way back to the game clears them.
        def _resume(head_, cell_=False):                         # (head_ a number, or -- cell_ -- the cell that holds it)
            pz.load(CZ_MVE).push(3).emit("and").store(CZ_MVE)
            (pz.load(head_) if cell_ else pz.push(head_)).store(W["head"]).emit(f"jmp {pc_}_go")
        _bi = lambda: pz.load(CZ_MVE).emit("shr 9").push(3).emit("and")
        def _bi_set():                                             # ( v -- )
            pz.emit("shl 9").load(CZ_MVE).push32(~(3 << 9) & 0xFFFFFFFF).emit("and", "or").store(CZ_MVE)
        pz.set(W["head"], -1)
        pz.load(CZ_MVE).push(4).emit("and", f"jz {mm_}_bar", f"jmp {mm_}_foc")
        pz.mark(f"{mm_}_bar")
        _fr(spec.PAD_START); pz.emit(f"jz {mm_}_b1")
        _resume(0)
        pz.mark(f"{mm_}_b1")
        pz.load(CZ_MVE).push(256).emit("and", f"jz {mm_}_top")
        _fr(spec.PAD_LEFT); _fr(spec.PAD_RIGHT); pz.emit("or", f"jz {mm_}_o1")
        pz.push(3).load(P_CUR).emit("sub", "maxi 1", "mini 2").store(P_CUR)
        pz.mark(f"{mm_}_o1")
        _fr(spec.PAD_B); pz.emit(f"jz {mm_}_o2")
        pz.load(CZ_MVE).push32(~256 & 0xFFFFFFFF).emit("and").store(CZ_MVE)
        pz.mark(f"{mm_}_o2")
        _fr(spec.PAD_A); pz.emit(f"jz {pc_}_dr")
        _resume(P_CUR, True)
        pz.mark(f"{mm_}_top")
        _fr(spec.PAD_RIGHT); pz.emit(f"jz {mm_}_t1")
        _bi(); pz.push(1).emit("add", "mini 2"); _bi_set()
        pz.mark(f"{mm_}_t1")
        _fr(spec.PAD_LEFT); pz.emit(f"jz {mm_}_t2")
        _bi(); pz.push(1).emit("sub", "maxi 0"); _bi_set()
        pz.mark(f"{mm_}_t2")
        _fr(spec.PAD_B); pz.emit(f"jz {mm_}_t3")
        _resume(0)
        pz.mark(f"{mm_}_t3")
        _fr(spec.PAD_A); pz.emit(f"jz {pc_}_dr")
        _bi(); pz.emit(f"jz {mm_}_in")                             # (MAP: into the map, as SELECT)
        _bi(); pz.push(1).emit("eq", f"jz {mm_}_bx")
        pz.load(CZ_MVE).push(256).emit("or").store(CZ_MVE).set(P_CUR, 1).emit(f"jmp {pc_}_dr")
        pz.mark(f"{mm_}_bx")
        _resume(0)
        pz.mark(f"{mm_}_foc")
    else:
        pz.load(CZ_MVE).push(4).emit("and", f"jz {mm_}")
    _fr(spec.PAD_B); pz.emit(f"jz {mm_}_nb")
    if SECTORMAP:
        pz.load(CZ_MVE).push(3).emit("and").store(CZ_MVE).emit(f"jmp {pc_}_dr")
    else:
        pz.load(CZ_MVE).push(3).emit("and").store(CZ_MVE).emit(f"jmp {mm_}")
    pz.mark(f"{mm_}_nb")
    # the cursor: a node on the press, and every eighth frame while held
    # (its timer in the view cell's bits 3 up: 14 frames after a press, then a node every 4)
    _DIRS = spec.PAD_RIGHT | spec.PAD_LEFT | spec.PAD_UP | spec.PAD_DOWN
    pz.emit("load 1").push(_DIRS).emit("and").load(PV).push(_DIRS).emit("and", "push -1", "xor", "and", f"jz {mm_}_th")
    pz.load(CZ_MVE).push(7).emit("and").push(14 << 3).emit("or").store(CZ_MVE).emit(f"jmp {mm_}_tx")   # (a press: the timer set)
    pz.mark(f"{mm_}_th")
    pz.load(CZ_MVE).emit("shr 3", f"jz {mm_}_tx")
    pz.load(CZ_MVE).push(8).emit("sub").store(CZ_MVE)
    pz.mark(f"{mm_}_tx")
    for b_, dx_, dy_ in ((spec.PAD_RIGHT, 1, 0), (spec.PAD_LEFT, -1, 0), (spec.PAD_UP, 0, 1), (spec.PAD_DOWN, 0, -1)):
        _fr(b_)
        pz.emit("load 1").push(b_).emit("and", "push 0", "eq", "push 1", "xor").load(CZ_MVE).emit("shr 3", "push 0", "eq", "and", "or", f"jz {mm_}_c{b_}")
        if dx_:
            pz.load(CZ_CUR).push(63).emit("and").push(dx_).emit("add", "maxi 0", "mini 63").load(CZ_CUR).push(63 << 6).emit("and", "or").store(CZ_CUR)
        else:
            pz.load(CZ_CUR).emit("shr 6").push(dy_).emit("add", "maxi 0", "mini 63", "shl 6").load(CZ_CUR).push(63).emit("and", "or").store(CZ_CUR)
        pz.mark(f"{mm_}_c{b_}")
    pz.emit("load 1").push(_DIRS).emit("and", f"jz {mm_}_tr")                  # (held and the timer out: every fourth frame)
    pz.load(CZ_MVE).emit("shr 3", f"jz {mm_}_t4", f"jmp {mm_}_tr")
    pz.mark(f"{mm_}_t4")
    pz.load(CZ_MVE).push(7).emit("and").push(4 << 3).emit("or").store(CZ_MVE)
    pz.mark(f"{mm_}_tr")
    _fr(spec.PAD_A); pz.emit(f"jz {mm_}_na")                                   # A: the mark here, or none
    pz.load(CZ_TGT).push(8191).emit("and").load(CZ_CUR).push(4096).emit("or", "eq", f"jz {mm_}_set")
    pz.set(CZ_TGT, 0).emit(f"jmp {mm_}_na")
    pz.mark(f"{mm_}_set")
    pz.load(CZ_CUR).push(4096).emit("or").store(CZ_TGT)
    pz.mark(f"{mm_}_na")
    pz.set(W["head"], -1)                                                      # (the menu's keys are the map's: Start alone resumes)
    _fr(spec.PAD_START); pz.emit(f"jz {pc_}_dr")
    if SECTORMAP:
        pz.load(CZ_MVE).push(3).emit("and").store(CZ_MVE)
    pz.set(W["head"], 0).emit(f"jmp {pc_}_go")
    pz.mark(mm_)
for b, bit in ((spec.PAD_UP, 0), (spec.PAD_DOWN, 1)):        # Up / Down: choose
    nb = pz.label("pu")
    pz.emit("load 1").push(b).emit("and", f"jz {nb}")
    pz.load(PV).push(b).emit("and", f"jz {nb}_g", f"jmp {nb}")
    pz.mark(f"{nb}_g")
    if PZ_NEW and TUNEPAUSE and SETTINGS:                    # (TUNEPAUSE: a fourth line, TUNE, with the dev's TUNER on)
        pz.load(P_CUR).push(2 * bit - 1).emit("add", "maxi 0").load(SETW).emit("shr 14").push(1).emit("and").push(2).emit("add")
        pz.emit("over", "over", "lt", f"jz {nb}_mx")                 # ( c max ): c < max -> c
        pz.emit("drop", f"jmp {nb}_st")
        pz.mark(f"{nb}_mx")
        pz.emit("swap", "drop")
        pz.mark(f"{nb}_st")
        pz.store(P_CUR)
    elif PZ_NEW:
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
if CITYBOX:                                       # (CITYBOX's sector map: the perspective camera and the fog back)
    pz.set(spec.CAM_ORTHO, 0).push32(int((1.5 if PALACE else FOG_FROM) * 512)).store(spec.FOG_NEAR)
pz.load(W["head"]).emit(f"jz {pc_}_res")
if TUNEPAUSE:                                                 # (TUNE: its page)
    pz.load(W["head"]).push(3).emit("eq", f"jz {pc_}_nt")
    pz.set(KTUNE, 1).set(KSEL, 0).emit(f"jmp {pc_}_tdraw")
    pz.mark(f"{pc_}_nt")
if PZ_NEW:
    # P1: RETRY -- the run from its first floor, as A does when he is down (the floor's own start does the rest: the
    # rows, the counts, an empty board; in the Crucible, his floor again)
    pz.load(W["head"]).push(1).emit("eq", f"jz {pc_}_qt")
    for c, v in RETRY_CELLS:
        pz.set(c, v)
    pz.set(WHOP, -1).set(YFLR, 0)
    pz.push32(LAB_START[0]).store(PX).push32(LAB_START[1]).store(PZ).set(YAW, LAB_YAW).set(CY, LAB_YAW).set(HEAD, LAB_YAW)
    if CITYSEAM:                                 # (the city's retry: from the city's start -- its first block asked again)
        pz.load(CITYF).emit(f"jz {pc_}_rc")
        pz.set(AR_IDX, 0)
        pz.mark(f"{pc_}_rc")
    pz.emit(f"jmp {pc_}_res")
    pz.mark(f"{pc_}_qt")
# QUIT: the retry's reset, the wave back, the title (its attract clock fresh)
if FILM and TITLEBLANK:                          # (TITLEBLANK: a run quit is a run played -- its best floor so far is the title's)
    qf_ = pz.label("quitfilm")
    pz.load(BBST).emit(f"jz {qf_}")
    pz.set(BHAVE, 1).load(BBST).push(1).emit("sub").store(BSLOT).load(BBLEN).store(BLEN)
    pz.mark(qf_)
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
    if NOBLEED:                                  # (NOBLEED: up -- what is still held is off the pad till let go; the old
        pz.set(GT[b], 0).set(GC[b], 0)           #  100 frames held slowed time for the first frame back, every resume)
    else:
        pz.set(GT[b], 100).set(GC[b], 1)
if NOBLEED:
    pz.emit("load 1").store(SPENT)
pz.set(spec.DMA_SRC, int(END_MAIN)).set(spec.DMA_DST, END_LO)
pz.set(spec.DMA_LEN, B_END).set(spec.DMA_GO, 1)
if CITYPAGE:                                     # (CITYPAGE: home to the page it came from)
    hm_ = pz.label("pausehome")
    pz.load(PAGEC).emit(f"jz {hm_}_m")
    if FIGHTPAGE:                                # (FIGHTPAGE: page 2 home to its own)
        pz.load(PAGEC).push(2).emit("eq", f"jz {hm_}_c")
        pz.push(int(FIGHT_PROG)).store(spec.OVL_SRC)
        page_len(pz, "FIGHT")
        pz.emit(f"jmp {hm_}")
        pz.mark(f"{hm_}_c")
    pz.push(int(CITY_PROG)).store(spec.OVL_SRC)
    page_len(pz, "CITY")
    pz.emit(f"jmp {hm_}")
    pz.mark(f"{hm_}_m")
pz.set(spec.OVL_SRC, int(MAIN_PROG))
page_len(pz, "MAIN")
if CITYPAGE:
    pz.mark(hm_)
pz.set(spec.OVL_DST, 0)
pz.set(spec.OVL_GO, 1)
pz.set(spec.DL_BASE, 0).emit(f"jmp {L_MUSIC}")
pz.mark(f"{pc_}_dr")
if FILM:
    dk1_ = pz.label("menudark")
    pz.load(PZT).push(PZ_BLACK).emit("lt", f"jz {dk1_}")
    pz.addi(PZT, 1)
    if PAUSEFIX and PERC_ON:
        pz.set(GSTALE, 1)                         # (PAUSEFIX: the dark paints no world -- the glass's answers kept through it)
    pz.set(spec.CO_BASE, 1).rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x000000, 16)   # (its keys work in the dark: a thumb that
    if PZ_NEW:                                                                     #  knows the menu is not kept waiting)
        pz.set(PZF, 1)
    if PALACE and HUDPL and _hp.HUDSTYLE:        # (on the Pocket the fight flickered as the pause went to black: the
        ol_none(pz)                              #  page's first frame showed the frame before's picture uncovered. Nothing
    pz.set(spec.PLATE_BASE, 0).set(spec.DL_BASE, 0).emit(f"jmp {L_MUSIC}")   # is listed from the dark's first frame)
    pz.mark(dk1_)
# the dim and the two words
pz.mark(f"{pc_}_tdraw")
if PZ_NEW:
    # P1: the dim is four rectangles ABOUT the pause's box (the compositor lies over the plates: one over all would
    # dim the lettering too); the lettering is the HUD's plates' (the shared frame lays them: PZF)
    pz.set(PZF, 1).set(spec.CO_BASE, 0 if _hp.HUDSTYLE else 4)
    _bx0, _by0, _bx1, _by1 = PZ_BOX
    for k_, (x0_, y0_, x1_, y1_) in enumerate(((0, 0, spec.W - 1, _by0 - 1), (0, _by1 + 1, spec.W - 1, spec.H - 1),
                                               (0, _by0, _bx0 - 1, _by1), (_bx1 + 1, _by0, spec.W - 1, _by1))):
        if _hp.HUDSTYLE:                                   # (HUDSTYLE: the pause is a page on black: nothing dimmed, nothing listed)
            break
        pz.rect(k_, x0_, y0_, x1_, y1_, 0x050408, 11)
    # THE PAUSE'S PLATES (laid here: the pause's frame does not come to the HUD's own) -- PAUSED and its three lines,
    # the chosen one lit; under them the run so far in the judgment's words, FLOOR and COMBO
    _PB, _PL = spec.PLATE_BASE, HP_LAY
    PZ_XY = (PZ_BOX[1] + 6 << 16) | ((spec.W - _hp.PZ_W) // 2)
    PZ_LAB_XY = (PZ_BOX[1] + 82 << 16) | ((spec.W - _hp.JD_W) // 2)
    if TUNEPAUSE:
        # TUNEPAUSE: the tune page -- its names; his star at the knob; the knob's steps; what it does
        tp_ = f"{pc_}_tp"
        pz.load(KTUNE).emit(f"jz {tp_}_no")
        pz.set(_PB, 4)
        pz.push32(HP_FAR + _PL["tn_page"][0]).store(_PB + 1)
        pz.push32((_hp.TN_AT[1] << 16) | _hp.TN_AT[0]).store(_PB + 2).push32((_hp.TN_H << 16) | _hp.TN_W).store(_PB + 3).set(_PB + 4, 0)
        pz.push32(HP_FAR + _PL["st_mark"][0]).store(_PB + 5)
        pz.load(KSEL).push(_hp.TN_PITCH).emit("mul").push(_hp.TN_ROW0 - 1).emit("add", "shl 16").push(_hp.TN_AT[0]).emit("or").store(_PB + 6)
        pz.push((9 << 16) | 9).store(_PB + 7).set(_PB + 8, 0)
        # (the steps: the knob's value over its step, by subtraction -- this ISA has no divide)
        pz.push(0).store(W["k"])
        for i_, (nm_, _, _) in enumerate(_hp.TUNE_KNOBS):
            k_ = _kn.index(nm_); st_ = KNOBS[k_][2]
            pz.load(KSEL).push(i_).emit("eq", f"jz {tp_}_s{i_}")
            pz.load(int(KN) + k_).store(W["d2"])
            pz.mark(f"{tp_}_l{i_}")
            pz.load(W["d2"]).push32(st_ - 1).emit("swap", "lt", f"jz {tp_}_s{i_}")      # (st - 1 < v: one more step)
            pz.load(W["d2"]).push32(st_).emit("sub").store(W["d2"]).addi(W["k"], 1).emit(f"jmp {tp_}_l{i_}")
            pz.mark(f"{tp_}_s{i_}")
        if BIGNUM:
            pz.load(W["k"])
            _bn_jaddr(pz, HP_FAR + _PL["jnum0"][0])
            pz.store(_PB + 9)
        else:
            pz.load(W["k"]).emit("mini 99").push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _PL["jnum0"][0]).emit("add").store(_PB + 9)
        pz.load(KSEL).push(_hp.TN_PITCH).emit("mul").push(_hp.TN_ROW0 - 3).emit("add", "shl 16").push(_hp.TN_AT[0] + 150 + 50).emit("or").store(_PB + 10)
        pz.push((_hp.JN_H << 16) | _hp.JN_W).store(_PB + 11).set(_PB + 12, 0)
        pz.load(KSEL).push(_PL["tnd1"][0] - _PL["tnd0"][0]).emit("mul").push32(HP_FAR + _PL["tnd0"][0]).emit("add").store(_PB + 13)
        pz.push32((_hp.TD_AT[1] << 16) | _hp.TD_AT[0]).store(_PB + 14).push((_hp.TD_H << 16) | _hp.TD_W).store(_PB + 15).set(_PB + 16, 0)
        pz.emit(f"jmp {tp_}_done")
        pz.mark(f"{tp_}_no")
    if _hp.HUDSTYLE:
        # HUDSTYLE: the art (his mark, PAUSED, the rows' names); the blocks, the chosen one's variant; the two numbers
        _pax, _pay = _hp.PA_AT
        pz.set(_PB, 4)
        pz.push32(HP_FAR + _PL["pz_art"][0]).store(_PB + 1)
        pz.push32((_pay << 16) | _pax).store(_PB + 2).push32((_hp.PA_H << 16) | _hp.PA_W).store(_PB + 3).set(_PB + 4, 0)   # (push32: 134 rows sets bit 23)
        pz.load(P_CUR).push(_PL["pause1"][0] - _PL["pause0"][0]).emit("mul").push32(HP_FAR + _PL["pause0"][0]).emit("add").store(_PB + 5)
        _psat = (44, 150) if CITYBOX else _hp.PS_AT          # (CITYBOX: under the art -- the map is the right half)
        pz.push32((_psat[1] << 16) | _psat[0]).store(_PB + 6).push((_hp.PS_H << 16) | _hp.PS_W).store(_PB + 7).set(_PB + 8, 0)
        if TUNEPAUSE and SETTINGS:                         # (the dev's TUNER: the four lines' blocks)
            pz.load(SETW).emit("shr 14").push(1).emit("and", f"jz {pc_}_p3")
            pz.load(P_CUR).push(_PL["pauset1"][0] - _PL["pauset0"][0]).emit("mul").push32(HP_FAR + _PL["pauset0"][0]).emit("add").store(_PB + 5)
            pz.push((_PL["pauset0"][2] << 16) | _hp.PS_W).store(_PB + 7)
            pz.mark(f"{pc_}_p3")
        for o_, c_, (ry_, _) in ((9, YFLR, _hp.PA_ROWS[0]), (13, YMCB, _hp.PA_ROWS[1])):
            if BIGNUM:
                pz.load(c_)
                _bn_jaddr(pz, HP_FAR + _PL["jnum0"][0])
                pz.store(_PB + o_)
            else:
                pz.load(c_).emit("mini 99").push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _PL["jnum0"][0]).emit("add").store(_PB + o_)
            pz.push32(((_pay + ry_ - 3) << 16) | (_pax + _hp.PA_W - 6 - _hp.JN_W)).store(_PB + o_ + 1)
            pz.push((_hp.JN_H << 16) | _hp.JN_W).store(_PB + o_ + 2).set(_PB + o_ + 3, 0)
        if CITYRUN:
            # (THE CITY: the map on the fourth plate; him a dot where he stands -- his courtyard's middle and his place in it,
            #  half a pixel a unit -- and the next courtyard blinking. The compositor's entries: the pause lays none.)
            cm_ = f"{pc_}_cmap"
            if CITYBOX:
                # CITYBOX'S MAP (the player, of city16: "i cant read the map well"; RE's status screen): the right of the
                # pause a window of the city painted at eight pixels a node (the name's page painted it at boot), about
                # him; L or R, the whole at four. Him a red dot; the far end blinking white when it is in the window.
                MX_, MY_, MW_, MH_ = 148, 8, 164, 272
                OX_, OY_ = 32, 16
                CZ_MV = CMAP + _cz_own + 5                   # (the view: 0 near, 1 the whole -- the block's, the pause's)
                _gpx, _gpy = (CZ_GOAL[0] // 2) * 8 + 4, (63 - CZ_GOAL[1] // 2) * 8 + 4
                pz.load(CITYF).emit(f"jz {cm_}")
                if SECTORMAP:                                    # (the bar: the first plate; the old art's, its blocks and numbers none)
                    cb_ = f"{cm_}_cb"
                    pz.load(CZ_MV).emit("shr 9").push(3).emit("and")
                    pz.load(CZ_MV).push(256).emit("and", f"jz {cb_}")
                    pz.emit("drop").load(P_CUR).push(2).emit("add")
                    pz.mark(cb_)
                    pz.push(_PL["cbar1"][0] - _PL["cbar0"][0]).emit("mul").push32(HP_FAR + _PL["cbar0"][0]).emit("add").store(_PB + 1)
                    pz.push32((_hp.CB_AT[1] << 16) | _hp.CB_AT[0]).store(_PB + 2).push32((_hp.CB_H << 16) | _hp.CB_W).store(_PB + 3).set(_PB + 4, 0)
                    pz.set(_PB + 7, 0).set(_PB + 11, 0)
                for b_ in (() if MAPMODE else (spec.PAD_L, spec.PAD_R)):
                    pz.emit("load 1").push(b_).emit("and", f"jz {cm_}_t{b_}")
                    pz.load(PV).push(b_).emit("and", f"jz {cm_}_f{b_}", f"jmp {cm_}_t{b_}")
                    pz.mark(f"{cm_}_f{b_}")
                    pz.load(CZ_MV).push(1).emit("xor").store(CZ_MV)
                    pz.mark(f"{cm_}_t{b_}")
                # (his place on the eight-pixel city: x east, y south from its top)
                pz.load(PZ).push32(int(OXA * ONE)).emit("add", "shr 17").push(4 - 8 * PX0).emit("add")
                pz.load(CZ_OWN).push(63).emit("and", "shl 3", "add").store(W["qx"])
                pz.push(508 + 8 * PY0).push32(int(OYA * ONE)).load(PX).emit("sub", "shr 17", "sub")
                pz.load(CZ_OWN).emit("shr 6").push(63).emit("and", "shl 3", "sub").store(W["qz"])
                _co = spec.CO_BASE + 1

                def _dot(o_, xs_, ys_, r_, rgb_):    # ( -- ) a square of 2r_ + 1 at (xs_(), ys_())
                    xs_(); pz.emit("dup").push(r_).emit("sub", "swap").push(r_).emit("add", "shl 10", "or").store(_co + o_)
                    ys_(); pz.emit("dup").push(r_).emit("sub", "swap").push(r_).emit("add", "shl 10", "or").store(_co + o_ + 1)
                    pz.push32(rgb_).store(_co + o_ + 2)
                if SECTORMAP:
                    V_TX, V_TZ, V_S, V_C, V_ANG, V_SC, V_LX, V_LZ = (SM_PV + i_ for i_ in range(8))
                    _PHI, _DS, _LIFT = 2 * math.pi * 100 / 1024, 60.0, 24.0
                    sv_ = f"{cm_}_pv"
                    pz.load(CZ_MV).emit("shr 11").push(1023).emit("and").store(V_ANG)
                    sin_of(pz, 0, cell=V_ANG); pz.store(V_S)
                    sin_of(pz, 256, cell=V_ANG); pz.store(V_C)
                    pz.load(V_S).push32(int(_LIFT * math.cos(_PHI) * ONE)).emit("mulq").store(V_LX)      # (a mark's step toward the
                    pz.push(0).load(V_C).push32(int(_LIFT * math.cos(_PHI) * ONE)).emit("mulq", "sub").store(V_LZ)   #  lens: before every tile)
                    pz.set(V_TX, 0).set(V_TZ, 0)
                    if MAPPEACE:                                 # (a body on the glass when he paused: no map -- an empty list)
                        pz.set(W["dc"], 0)
                        for k_ in range(len(ENEMY)):
                            pz.load(int(ENEMY[k_]["st"])).push(1).emit("eq").load(int(YGS) + k_).emit("push 0", "eq", "push 1", "xor", "and")
                            pz.load(W["dc"]).emit("or").store(W["dc"])
                        pz.load(W["dc"]).emit(f"jz {cm_}_peace")
                        pz.set(SM_OLB, 0).set(spec.OLX_PTR, SM_OLB).emit(f"jmp {cm_}_sm_cam")
                        pz.mark(f"{cm_}_peace")
                    if STREETMAP:
                        st_ = f"{cm_}_stm"
                        _c16 = int(0.5 * ONE / 64)                   # (a sixty-fourth of a node, in the scenes' frame)
                        # (EASED: the depth, the turn and the place shown each go a part of the way to what is asked a frame --
                        #  an eighth, a quarter, a quarter; on the pause's first frame they are put there, the depth a quarter out)
                        pz.load(CZ_MV).emit("shr 3").push(31).emit("and").store(W["s"])
                        pz.load(W["s"]).emit(f"jz {st_}_ez")
                        pz.load(CZ_MV).push32(~(31 << 3) & 0xFFFFFFFF).emit("and").store(CZ_MV)
                        pz.load(SM_ZT).emit("dup", "shr 2", "add").store(SM_ZS)
                        pz.load(CZ_MV).emit("shr 11").push(1023).emit("and", "shl 6").store(SM_YS)
                        pz.emit(f"jmp {st_}_ezd")
                        pz.mark(f"{st_}_ez")
                        pz.load(SM_ZT).load(SM_ZS).emit("sub").store(W["c"])
                        pz.load(W["c"]).push(0).emit("lt", f"jz {st_}_zp")            # (an eighth of the way, rounded toward it)
                        pz.load(SM_ZS).push(0).load(W["c"]).emit("sub").push(3).emit("add", "shr 2", "sub").store(SM_ZS).emit(f"jmp {st_}_zd")
                        pz.mark(f"{st_}_zp")
                        pz.load(SM_ZS).load(W["c"]).push(3).emit("add", "shr 2", "add").store(SM_ZS)
                        pz.mark(f"{st_}_zd")
                        # (the turn: the shortest way round, a quarter a frame)
                        pz.load(CZ_MV).emit("shr 11").push(1023).emit("and", "shl 6").load(SM_YS).emit("sub").push32(512 << 6).emit("add").push32((1024 << 6) - 1).emit("and").push32(512 << 6).emit("sub").store(W["c"])
                        pz.load(W["c"]).push(0).emit("lt", f"jz {st_}_yp")
                        pz.load(SM_YS).push(0).load(W["c"]).emit("sub").push(3).emit("add", "shr 2", "sub").emit(f"jmp {st_}_yd")
                        pz.mark(f"{st_}_yp")
                        pz.load(SM_YS).load(W["c"]).push(3).emit("add", "shr 2", "add")
                        pz.mark(f"{st_}_yd")
                        pz.push32((1024 << 6) - 1).emit("and").store(SM_YS)
                        pz.mark(f"{st_}_ezd")
                        pz.load(SM_YS).emit("shr 6").store(V_ANG)
                        sin_of(pz, 0, cell=V_ANG); pz.store(V_S)
                        sin_of(pz, 256, cell=V_ANG); pz.store(V_C)
                        pz.load(V_S).push32(int(_LIFT * math.cos(_PHI) * ONE)).emit("mulq").store(V_LX)
                        pz.push(0).load(V_C).push32(int(_LIFT * math.cos(_PHI) * ONE)).emit("mulq", "sub").store(V_LZ)
                        # (the cursor's place, or -- not yet put -- his)
                        pz.load(CZ_CUR).emit("shr 24").push(1).emit("and", f"jz {st_}_him")
                        pz.load(CZ_CUR).push(4095).emit("and").store(W["x"]).load(CZ_CUR).emit("shr 12").push(4095).emit("and").store(W["y"])
                        pz.emit(f"jmp {st_}_at")
                        pz.mark(f"{st_}_him")
                        pz.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_OWN).push(63).emit("and", "add").push(-PX0).emit("add", "maxi 0", "mini 63")
                        pz.emit("shl 6").push(32).emit("add").store(W["x"])
                        pz.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_OWN).emit("shr 6").push(63).emit("and", "add").push(-PY0).emit("add", "maxi 0", "mini 63")
                        pz.emit("shl 6").push(32).emit("add").store(W["y"])
                        pz.mark(f"{st_}_at")
                        # (the lens's place: the cursor's, eased a quarter a frame -- or put there, on the first)
                        pz.push(_S2n * 32).load(W["y"]).emit("sub").push(_c16).emit("mul").store(V_TX)
                        pz.load(W["x"]).push(-_S2n * 32).emit("add").push(_c16).emit("mul").store(V_TZ)
                        pz.load(W["s"]).emit(f"jz {st_}_pe")
                        pz.load(V_TX).store(SM_XS).load(V_TZ).store(SM_ZZ).emit(f"jmp {st_}_ped")
                        pz.mark(f"{st_}_pe")
                        for sh_, tc_ in ((SM_XS, V_TX), (SM_ZZ, V_TZ)):
                            pz.load(tc_).load(sh_).emit("sub").store(W["c"])
                            pz.load(W["c"]).push(0).emit("lt", f"jz {st_}_p{sh_}")
                            pz.load(sh_).push(0).load(W["c"]).emit("sub", "shr 1", "sub").store(sh_).emit(f"jmp {st_}_q{sh_}")
                            pz.mark(f"{st_}_p{sh_}")
                            pz.load(sh_).load(W["c"]).emit("shr 1", "add").store(sh_)
                            pz.mark(f"{st_}_q{sh_}")
                        pz.mark(f"{st_}_ped")
                        pz.load(SM_XS).store(V_TX).load(SM_ZZ).store(V_TZ)
                        _tks = lambda r_, g_, b_: spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT | r_ << 27 | g_ << 22 | b_ << 17

                        def _spin(slot_, x16_, y16_, tint_, tag_, when_, desc_=SM_DSC + 5 * SM_NE, base_=SM_OLB, yaw_=None):   # a mark at a place in sixty-fourths, stepped toward the lens
                            e_ = base_ + 1 + spec.OL_STRIDE * slot_
                            pz.set(e_, desc_).push32(tint_).store(e_ + 5)
                            (pz.load(yaw_) if yaw_ is not None else pz.push(0)).store(e_ + 4)
                            pz.push32(-200 * ONE).store(e_ + 2)
                            when_()
                            pz.emit(f"jz {tag_}")
                            pz.push32(int(_LIFT * math.sin(_PHI) * ONE)).store(e_ + 2)
                            pz.push(_S2n * 32); y16_(); pz.emit("sub").push(_c16).emit("mul").load(V_LX).emit("add").store(e_ + 1)
                            x16_(); pz.push(-_S2n * 32).emit("add").push(_c16).emit("mul").load(V_LZ).emit("add").store(e_ + 3)
                            pz.mark(tag_)
                        _hx = lambda: (pz.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_OWN).push(63).emit("and", "add").push(-PX0)
                                       .emit("add", "maxi 0", "mini 63", "shl 6").push(32).emit("add"))
                        _hy = lambda: (pz.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_OWN).emit("shr 6").push(63).emit("and", "add").push(-PY0)
                                       .emit("add", "maxi 0", "mini 63", "shl 6").push(32).emit("add"))
                        _curon = lambda: pz.load(CZ_MV).emit("shr 2").push(1).emit("and").load(CZ_CUR).emit("shr 24").push(1).emit("and", "and")
                        _mkx = lambda: pz.load(CZ_TGT).push(63).emit("and", "shl 6").push(32).emit("add")
                        _mky = lambda: pz.load(CZ_TGT).emit("shr 6").push(63).emit("and", "shl 6").push(32).emit("add")
                        # ---- THE STREETS: the parts about the cursor, in the HUD's transit buffer (its moves wait the pause out).
                        #  [count][4 marks' entries][SM_NSLOT parts' entries] [their descriptors] [their numbers] [been-in bits]
                        #  [a chunk's list, landing] [the pin's and the frame's descriptors] [the round's cells]
                        # (the LIST itself where the pause's is -- a long list must lie low enough for 511 objects, and the
                        #  buffer is at the data memory's top; the rest in the buffer, the bits past the far memory's 313 words)
                        NM_, NSL_, L0_, FB_ = 5, SM_NSLOT, SM_OLB, int(CSBUF)
                        E_ = lambda i_: L0_ + 1 + spec.OL_STRIDE * i_
                        assert E_(NM_ + NSL_) <= SM_LK
                        D0_ = FB_
                        ID0_ = D0_ + 5 * NSL_
                        TMP_ = ID0_ + NSL_
                        SM_PND = TMP_ + 4 * 8 * SM_PK                # (a window's ROW of four chunks' lists lands at once)
                        SM_FRD = SM_PND + 5
                        SM_MKD = SM_FRD + 5
                        SM_GRD = SM_MKD + 5
                        SM_GRD2 = SM_GRD + 5
                        CYC_, VSUM_, STAMP_, NUSE_ = SM_GRD2 + 5, SM_GRD2 + 6, SM_GRD2 + 7, SM_GRD2 + 8
                        # (three sectors the outlines need: his, the mark's, the cursor's -- each its node's word of the
                        #  sectors' table, asked when its node changes; and the fade, and a part's been-in a moment)
                        HISW_, HISK_, MKW_, MKK_, CUW_, CUK_, FADE_, VIS1_ = (NUSE_ + 1 + i_ for i_ in range(8))
                        VB0_ = max(VIS1_ + 1, FB_ + SM_NS)
                        SM_RGD = VB0_ + (SM_NS + 31) // 32           # (the regions' shading: its objects' descriptors)
                        assert SM_RGD + 5 * len(_sm_city) <= FB_ + HP_CWH, (SM_RGD + 5 * len(_sm_city) - FB_, HP_CWH)
                        CAPV_ = spec.CM_VMAX - SM_GRIDV - 48         # (the near grid's, and the marks')
                        CI_, CK_, CR_, CS2_, CT_ = W["bx"], W["bz"], W["qy"], W["oy"], W["dg"]
                        pz.load(SM_LK).emit(f"jz {st_}_s0")
                        pz.load(SM_LK).push(1).emit("eq", f"jz {st_}_s2", f"jmp {st_}_s1")
                        # (0: where he has been -- a word a sector, out of the far memory, whole)
                        pz.mark(f"{st_}_s0")
                        pz.load(CSW).load(CSH).emit("eq", f"jz {st_}_none")      # (the HUD's feed has a line on its way through the buffer: it first --
                        #  nothing is queued while the game is paused, so the buffer is the map's from here)
                        pz.load(spec.FAR_GO).emit(f"jz {st_}_s0g", f"jmp {st_}_none")
                        pz.mark(f"{st_}_s0g")
                        pz.push32(SM_VFAR).store(spec.FAR_ADDR).set(spec.FAR_DMEM, FB_).set(spec.FAR_LEN, SM_NS).set(spec.FAR_GO, spec.FAR_FETCH)
                        pz.set(SM_LK, 1)
                        pz.mark(f"{st_}_none")
                        pz.emit(f"jmp {st_}_lay")
                        # (1: packed to a bit a sector; the list made: every entry its own descriptor's, nothing in it yet)
                        pz.mark(f"{st_}_s1")
                        pz.set(CI_, 0).set(CK_, 1).set(CR_, 0)
                        pz.mark(f"{st_}_pk")
                        pz.push(FB_).load(CI_).emit("add", "loadi").push32(SM_VMAGIC).emit("eq", f"jz {st_}_pk0")
                        pz.load(CR_).load(CK_).emit("or").store(CR_)
                        pz.mark(f"{st_}_pk0")
                        pz.load(CK_).emit("shl 1").store(CK_).addi(CI_, 1)
                        pz.load(CI_).push(31).emit("and", f"jz {st_}_pkw", f"jmp {st_}_pkn")
                        pz.mark(f"{st_}_pkw")
                        pz.load(CR_).load(CI_).emit("shr 5").push(VB0_ - 1).emit("add", "storei").set(CR_, 0).set(CK_, 1)
                        pz.mark(f"{st_}_pkn")
                        pz.load(CI_).push(SM_NS).emit("lt", f"jz {st_}_pke", f"jmp {st_}_pk")
                        pz.mark(f"{st_}_pke")
                        pz.load(CR_).store(VB0_ + SM_NS // 32)
                        for k_ in range(NSL_):
                            e_ = E_(NM_ + k_)
                            pz.set(e_, D0_ + 5 * k_).set(e_ + 1, 0).set(e_ + 2, 0).set(e_ + 3, 0).set(e_ + 4, 0).push32(spec.OBJ_CART | spec.OBJ_CULL).store(e_ + 5)
                        pz.set(CYC_, 0).set(VSUM_, 0).set(STAMP_, 1).set(NUSE_, 0).set(SM_LK, 2)
                        pz.set(HISK_, 0).set(HISW_, 511).set(MKW_, 511).set(CUW_, 511).push(-1).store(MKK_).push(-1).store(CUK_)
                        # (2: a chunk's list a frame -- the one that landed is read, the next asked)
                        pz.mark(f"{st_}_s2")
                        pz.load(CYC_).push(256).emit("and", f"jz {st_}_ask")
                        pz.set(CI_, 0)
                        pz.mark(f"{st_}_rl")                         # (a part of the list: CT_ its record)
                        pz.load(CI_).emit("shl 3").push(TMP_).emit("add").store(CT_)
                        pz.load(CT_).emit("loadi", f"jz {st_}_rnx")
                        # (its box within SM_PR nodes of the cursor's node)
                        pz.load(CT_).push(7).emit("add", "loadi").store(CS2_)
                        pz.load(W["x"]).emit("shr 6").store(CR_)
                        pz.load(CS2_).push(63).emit("and").load(CR_).push(SM_PR + 1).emit("add", "lt")                                # x0 < cx + R + 1
                        pz.load(CR_).push(-SM_PR - 1).emit("add").load(CS2_).emit("shr 6").push(63).emit("and", "lt", "and")          # cx - R - 1 < x1
                        pz.load(W["y"]).emit("shr 6").store(CR_)
                        pz.load(CS2_).emit("shr 12").push(63).emit("and").load(CR_).push(SM_PR + 1).emit("add", "lt", "and")
                        pz.load(CR_).push(-SM_PR - 1).emit("add").load(CS2_).emit("shr 18").push(63).emit("and", "lt", "and")
                        pz.emit(f"jz {st_}_rnx")
                        pz.load(CT_).push(6).emit("add", "loadi", "shr 9").store(CS2_)                      # (its number, from 1)
                        pz.set(CK_, 0)
                        pz.mark(f"{st_}_fd")                         # (in the list already: seen this round)
                        pz.load(CK_).load(NUSE_).emit("lt", f"jz {st_}_new")
                        pz.push(ID0_).load(CK_).emit("add", "loadi").push(511).emit("and").load(CS2_).emit("eq", f"jz {st_}_fdn")
                        pz.push(ID0_).load(CK_).emit("add", "loadi").push(1023).emit("and").load(STAMP_).emit("shl 10", "or").push(ID0_).load(CK_).emit("add", "storei").emit(f"jmp {st_}_rnx")
                        pz.mark(f"{st_}_fdn")
                        pz.addi(CK_, 1).emit(f"jmp {st_}_fd")
                        pz.mark(f"{st_}_new")                        # (not: at the list's end, if an entry and the frame's store have room)
                        pz.load(NUSE_).push(NSL_).emit("lt", f"jz {st_}_rnx")
                        pz.load(VSUM_).load(CT_).emit("loadi").push32(0xFFFF).emit("and", "add").store(CR_)
                        pz.load(CR_).push(CAPV_ + 1).emit("lt", f"jz {st_}_rnx")
                        pz.load(CR_).store(VSUM_)
                        pz.load(NUSE_).push(5).emit("mul").push(D0_).emit("add").store(CK_)
                        for i_ in (0, 1, 2, 4):
                            pz.load(CT_).push(i_).emit("add", "loadi").load(CK_).push(i_).emit("add", "storei")
                        # (its colours: his region's if he has been in its sector, else the grey)
                        pz.load(CT_).push(6).emit("add", "loadi").push(511).emit("and").store(CR_)
                        pz.push(VB0_).load(CR_).emit("shr 5", "add", "loadi")
                        pz.load(CR_).push(31).emit("and").store(CR_)
                        pz.mark(f"{st_}_vb")
                        pz.load(CR_).emit(f"jz {st_}_vbe", "shr 1")
                        pz.addi(CR_, -1).emit(f"jmp {st_}_vb")
                        pz.mark(f"{st_}_vbe")
                        pz.push(1).emit("and").store(VIS1_)
                        pz.load(VIS1_).emit(f"jz {st_}_grey")
                        pz.load(CT_).push(3).emit("add", "loadi").emit(f"jmp {st_}_col")
                        pz.mark(f"{st_}_grey")
                        pz.load(CT_).push(5).emit("add", "loadi")
                        pz.mark(f"{st_}_col")
                        pz.load(CK_).push(3).emit("add", "storei")
                        pz.load(CS2_).load(VIS1_).emit("shl 9", "or").load(STAMP_).emit("shl 10", "or").push(ID0_).load(NUSE_).emit("add", "storei")
                        pz.addi(NUSE_, 1)
                        pz.mark(f"{st_}_rnx")
                        pz.addi(CI_, 1).load(CI_).push(4 * SM_PK).emit("lt", f"jz {st_}_rend", f"jmp {st_}_rl")
                        pz.mark(f"{st_}_rend")
                        pz.load(CYC_).push(15).emit("and").push(1).emit("add").load(CYC_).push(512).emit("and", "or").store(CYC_)
                        pz.load(CYC_).push(15).emit("and").push(4).emit("lt", f"jz {st_}_swp", f"jmp {st_}_ask")
                        # (the round's end: a part not seen in it is let go -- the last of the list into its place)
                        pz.mark(f"{st_}_swp")
                        pz.load(NUSE_).store(CK_)
                        pz.mark(f"{st_}_sw")
                        pz.load(CK_).emit(f"jz {st_}_swe")
                        pz.addi(CK_, -1)
                        pz.push(ID0_).load(CK_).emit("add", "loadi", "shr 10").load(STAMP_).emit("eq", f"jz {st_}_drop", f"jmp {st_}_sw")
                        pz.mark(f"{st_}_drop")
                        pz.load(CK_).push(5).emit("mul").push(D0_).emit("add").store(CT_)
                        pz.load(VSUM_).load(CT_).emit("loadi").push32(0xFFFF).emit("and", "sub").store(VSUM_)
                        pz.addi(NUSE_, -1)
                        pz.load(NUSE_).push(5).emit("mul").push(D0_).emit("add").store(CR_)
                        for i_ in range(5):
                            pz.load(CR_).push(i_).emit("add", "loadi").load(CT_).push(i_).emit("add", "storei")
                        pz.push(ID0_).load(NUSE_).emit("add", "loadi").push(ID0_).load(CK_).emit("add", "storei")
                        pz.emit(f"jmp {st_}_sw")
                        pz.mark(f"{st_}_swe")
                        pz.push(3).load(STAMP_).emit("sub").store(STAMP_).set(CYC_, 512)     # (a round done: the outlines' look-ups may have the mover)
                        pz.mark(f"{st_}_ask")                        # (the next chunk's list, the middle ones first)
                        pz.load(CYC_).push(15 | 512).emit("and").store(CYC_)   # (not asked while the mover is another's: nothing read then)
                        pz.load(spec.DMA_GO).emit(f"jz {st_}_askg", f"jmp {st_}_asked")
                        pz.mark(f"{st_}_askg")
                        def _look(key_, cell_, dst_, tag_, flag_=None):   # (a node's sector, asked when its key changes)
                            key_(); pz.store(CR_)
                            pz.load(CR_).load(cell_).emit("eq", f"jz {tag_}", f"jmp {tag_}_s")
                            pz.mark(tag_)
                            pz.load(CR_).store(cell_)
                            if flag_ is not None:
                                pz.load(CR_).push(flag_).emit("and", f"jz {tag_}_no")
                            pz.load(CR_).push(4095).emit("and").push32(SM_NODES).emit("add").store(spec.DMA_SRC)
                            pz.set(spec.DMA_DST, dst_).set(spec.DMA_LEN, 1).set(spec.DMA_GO, 1).emit(f"jmp {st_}_asked")
                            if flag_ is not None:
                                pz.mark(f"{tag_}_no")
                                pz.set(dst_, 511)
                            pz.mark(f"{tag_}_s")
                        pz.load(CYC_).push(512).emit("and", f"jz {st_}_lk0")   # (the first round's rows before any look-up)
                        def _hkey():                     # (his node, with a bit over it: never the 0 the round starts with)
                            _hy(); pz.emit("shr 6", "shl 6"); _hx(); pz.emit("shr 6", "add"); pz.push(4096).emit("or")
                        _look(_hkey, HISK_, HISW_, f"{st_}_lh")
                        _look(lambda: pz.load(CZ_TGT).push(8191).emit("and"), MKK_, MKW_, f"{st_}_lm", 4096)
                        _look(lambda: pz.load(W["y"]).emit("shr 6", "shl 6").load(W["x"]).emit("shr 6", "add"), CUK_, CUW_, f"{st_}_lc")
                        pz.mark(f"{st_}_lk0")
                        pz.load(CYC_).push(256).emit("or").store(CYC_)
                        pz.load(W["x"]).emit("shr 6").push(2).emit("add", "shr 2").push(-2).emit("add", "maxi 0", f"mini {_S2n // SM_CH - SM_CW}").store(CR_)
                        pz.load(W["y"]).emit("shr 6").push(2).emit("add", "shr 2").push(-2).emit("add", "maxi 0", f"mini {_S2n // SM_CH - SM_CW}")
                        pz.load(CYC_).push(3).emit("and").store(CT_)        # (the rows 1, 2, 0, 3: the middle first)
                        pz.push(1)
                        for t_, f_ in ((1, 2), (2, 0), (3, 3)):
                            pz.load(CT_).push(t_).emit("eq", f"jz {st_}_o{t_}")
                            pz.emit("drop").push(f_)
                            pz.mark(f"{st_}_o{t_}")
                        pz.emit("add").store(CS2_)
                        pz.load(CS2_).push(_S2n // SM_CH).emit("mul").load(CR_).emit("add").push(8 * SM_PK).emit("mul").push32(SM_CLIST).emit("add").store(spec.DMA_SRC)
                        pz.set(spec.DMA_DST, TMP_).set(spec.DMA_LEN, 4 * 8 * SM_PK).set(spec.DMA_GO, 1)
                        pz.mark(f"{st_}_asked")
                        # ---- THE LAYOUT, a frame. By the depth shown (fixed, units): the streets whole to 4.4; dimming to
                        #  8 of 31 by 5.6, where the regions' shading takes their place, at 8 of 31, rising to whole by 8.
                        #  Both are never listed at once: the frame's store holds one. The grid's band and the marks' size
                        #  (an octave a size, so they keep theirs on the glass) by the same depth.
                        pz.mark(f"{st_}_lay")
                        ZS_ = SM_ZS

                        def _band(edges_, tag_):         # ( -- k ) the band the depth shown is in
                            pz.push(len(edges_))
                            for k_, e2_ in enumerate(reversed(edges_)):
                                pz.load(ZS_).push32(int(e2_ * ONE)).emit("lt", f"jz {tag_}{k_}")
                                pz.emit("drop").push(len(edges_) - 1 - k_)
                                pz.mark(f"{tag_}{k_}")

                        def _fade(lo_, hi_, f0_, f1_):   # ( -- f ) f0_ at lo_ to f1_ at hi_, held outside
                            pz.load(ZS_).push32(int(lo_ * ONE)).emit("sub", "maxi 0").store(W["c"])
                            pz.load(W["c"]).push32(int((hi_ - lo_) * ONE)).emit("lt", f"jz {st_}_fh{lo_}".replace(".", "_"))
                            pz.load(W["c"]).emit("shr 8").push(int(abs(f1_ - f0_) * 65536 / ((hi_ - lo_) * 256))).emit("mul", "shr 16")
                            pz.emit(f"jmp {st_}_fd{lo_}".replace(".", "_"))
                            pz.mark(f"{st_}_fh{lo_}".replace(".", "_"))
                            pz.push(abs(f1_ - f0_))
                            pz.mark(f"{st_}_fd{lo_}".replace(".", "_"))
                            if f1_ < f0_:
                                pz.push(f0_).emit("swap", "sub")
                            else:
                                pz.push(f0_).emit("add")
                        # (the marks' descriptors, their shift by the depth: an octave a step about 3 units)
                        _band((2.12, 4.24, 8.5, 17.0), f"{st_}_mb")
                        pz.push(PARK_SHIFT - 1).emit("add").store(W["s"])
                        for base_, d_ in ((SM_PND, _sm_pin), (SM_FRD, _sm_frm), (SM_MKD, _sm_dia)):
                            for i_, w_ in enumerate(d_[:4]):
                                pz.push32(w_).store(base_ + i_)
                            pz.load(W["s"]).store(base_ + 4)
                        # (the grid's band: its two meshes' descriptors)
                        _band([b_[0] for b_ in SM_GBANDS[1:]], f"{st_}_gb")
                        pz.store(W["s"])
                        for k_, gd_ in enumerate(_sm_gdesc):
                            pz.load(W["s"]).push(k_).emit("eq", f"jz {st_}_gn{k_}")
                            for i_, w_ in enumerate(gd_):
                                pz.push32(w_).store(SM_GRD + i_) if i_ < 5 else pz.push32(w_).store(SM_GRD2 + i_ - 5)
                            pz.mark(f"{st_}_gn{k_}")
                        # (the minor lines' light: whole to 3.2, none by 4.8)
                        _fade(3.2, 4.8, 31, 0)
                        pz.store(W["z"])

                        def _edges():                    # (the outlines' three colours, at the fade's light: they dim with the streets)
                            for w_, cols_ in ((spec.EDGE_PAL, ((20, 19, 16), (31, 31, 29))), (spec.EDGE_PAL + 1, ((12, 31, 16),))):
                                pz.push(0)
                                for q_, (r_, g_, b_) in enumerate(cols_):
                                    for v_, sh_ in ((r_, 10), (g_, 5), (b_, 0)):
                                        pz.push(v_).load(FADE_).emit("mul", "shr 5", f"shl {sh_ + 16 * q_}", "or")
                                pz.store(w_)

                        def _grid(at_):                  # two entries at at_, at the corner of the cursor's chunk -- or, far, the city's middle
                            for q_, (dd_, tl_) in enumerate(((SM_GRD, None), (SM_GRD2, W["z"]))):
                                e_ = E_(at_ + q_)
                                pz.set(e_, dd_).set(e_ + 2, 0).set(e_ + 4, 0).set(e_ + 1, 0).set(e_ + 3, 0)
                                pz.load(W["s"]).push(SM_GFIX).emit("lt", f"jz {st_}_gf{at_}{q_}")
                                pz.push(_S2n * 32).load(CZ_CUR).emit("shr 12").push(4095 & ~255).emit("and", "sub").push(_c16).emit("mul").store(e_ + 1)
                                pz.load(CZ_CUR).push(4095 & ~255).emit("and").push(-_S2n * 32).emit("add").push(_c16).emit("mul").store(e_ + 3)
                                pz.mark(f"{st_}_gf{at_}{q_}")
                                if True:                 # (the grid only while the map rests square: turning, its lines laid
                                    pz.load(SM_YS).push(64 * 2).emit("add").push((256 << 6) - 1).emit("and").push(64 * 4).emit("lt", f"jz {st_}_gh{at_}{q_}", f"jmp {st_}_gq{at_}{q_}")
                                    pz.mark(f"{st_}_gh{at_}{q_}")
                                    pz.push32(-200 * ONE).store(e_ + 2)
                                    pz.mark(f"{st_}_gq{at_}{q_}")
                                if tl_ is None:
                                    pz.push32(_tks(31, 31, 31))
                                else:            # (B: the minor lines near, the faded light; far, the cross lines, whole)
                                    pz.load(W["s"]).push(3).emit("lt", f"jz {st_}_gw{at_}")
                                    pz.load(tl_).emit("shl 27").load(tl_).emit("shl 22", "or").load(tl_).emit("shl 17", "or").push32(spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT).emit("or")
                                    pz.emit(f"jmp {st_}_gx{at_}")
                                    pz.mark(f"{st_}_gw{at_}")
                                    pz.push32(_tks(31, 31, 31))
                                    pz.mark(f"{st_}_gx{at_}")
                                pz.store(e_ + 5)

                        def _marks(at_):                 # the cursor's ticks, the mark's diamond, him -- an arrowhead by his own turn
                            _spin(at_, lambda: pz.load(CZ_CUR).push(4095 & ~63).emit("and").push(32).emit("add"),
                                  lambda: pz.load(CZ_CUR).emit("shr 12").push(4095 & ~63).emit("and").push(32).emit("add"),
                                  _tks(8, 31, 10), f"{st_}_k{at_}a", _curon, SM_FRD, L0_)
                            _spin(at_ + 1, _mkx, _mky, _tks(31, 26, 4), f"{st_}_k{at_}b", lambda: pz.load(CZ_TGT).push(4096).emit("and"), SM_MKD, L0_)
                            _spin(at_ + 2, _hx, _hy, _tks(31, 31, 31), f"{st_}_k{at_}c", lambda: pz.push(1), SM_PND, L0_, YAW)
                        pz.set(V_SC, 1)
                        pz.load(ZS_).push32(int(5.6 * ONE)).emit("lt", f"jz {st_}_far")
                        # (NEAR: the grid, the marks, the streets -- each part's entry its descriptor's, its light the dimming's)
                        _grid(0)
                        _marks(2)
                        _fade(4.4, 5.6, 31, 8)
                        pz.emit("dup").store(FADE_)
                        pz.emit("dup", "shl 27").emit("swap", "dup", "shl 22").emit("swap", "shl 17", "or", "or").push32(spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT).emit("or").store(W["z"])
                        _edges()
                        pz.set(CI_, 0)
                        pz.load(SM_LK).push(2).emit("lt", f"jz {st_}_ln")
                        pz.set(CI_, 0).emit(f"jmp {st_}_le")           # (the list not made yet: no streets)
                        pz.mark(f"{st_}_ln")
                        pz.load(NUSE_).store(CK_)
                        pz.mark(f"{st_}_ll")
                        pz.load(CI_).load(CK_).emit("lt", f"jz {st_}_le")
                        pz.load(CI_).push(spec.OL_STRIDE).emit("mul").push(E_(NM_)).emit("add").store(CT_)
                        pz.load(CI_).push(5).emit("mul").push(D0_).emit("add").load(CT_).emit("storei")
                        for o_ in (1, 2, 3):
                            pz.push(0).load(CT_).push(o_).emit("add", "storei")
                        # (ITS OUTLINE, free on this machine -- the identity plane's walk: the cursor's sector green, his
                        #  white-hot, a sector he has been in a fine bone line; one he has not, none)
                        pz.push(ID0_).load(CI_).emit("add", "loadi").store(CR_)
                        pz.load(CR_).push(511).emit("and").push(-1).emit("add").store(CS2_)
                        pz.push(3).load(CS2_).load(CUW_).push(511).emit("and", "eq", f"jz {st_}_e3", f"jmp {st_}_es")
                        pz.mark(f"{st_}_e3")
                        pz.emit("drop").push(2).load(CS2_).load(HISW_).push(511).emit("and", "eq", f"jz {st_}_e2", f"jmp {st_}_es")
                        pz.mark(f"{st_}_e2")
                        pz.emit("drop").load(CR_).emit("shr 9").push(1).emit("and")
                        pz.mark(f"{st_}_es")
                        pz.emit("dup", "shl 30").load(CT_).push(4).emit("add", "storei")
                        pz.emit(f"jz {st_}_en")
                        pz.load(W["z"]).push(spec.OBJ_EDGE).emit("or").emit(f"jmp {st_}_ew")
                        pz.mark(f"{st_}_en")
                        pz.load(W["z"])
                        pz.mark(f"{st_}_ew")
                        pz.load(CT_).push(5).emit("add", "storei")
                        pz.addi(CI_, 1).emit(f"jmp {st_}_ll")
                        pz.mark(f"{st_}_le")
                        pz.load(CI_).push(NM_).emit("add").store(L0_).set(spec.OLX_PTR, L0_).emit(f"jmp {cm_}_sm_cam")
                        # (FAR: the regions' shading under the grid, then the grid, the marks)
                        pz.mark(f"{st_}_far")
                        _fade(5.6, 8.0, 8, 31)
                        pz.emit("dup").store(FADE_)
                        pz.store(W["z"])
                        _edges()
                        for k_, (dd_, l_) in enumerate(_sm_city):
                            for i_, w_ in enumerate(dd_):
                                pz.push32(w_).store(SM_RGD + 5 * k_ + i_)
                            e_ = E_(k_)
                            pz.set(e_, SM_RGD + 5 * k_).set(e_ + 1, 0).set(e_ + 3, 0).push32(1 << 30).store(e_ + 4).push32(int(-0.3 * ONE)).store(e_ + 2)   # (its tops a twelfth under the grid: the grid's lines whole over it)
                            r_, g_, b_ = SM_PAL[l_]
                            pz.push(r_).load(W["z"]).emit("mul", "shr 5", "shl 27")
                            pz.push(g_).load(W["z"]).emit("mul", "shr 5", "shl 22", "or")
                            pz.push(b_).load(W["z"]).emit("mul", "shr 5", "shl 17", "or")
                            pz.push32(spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT).emit("or").store(e_ + 5)
                        NR_ = len(_sm_city)
                        _grid(NR_)
                        _marks(NR_ + 2)
                        pz.set(L0_, NR_ + 5).set(spec.OLX_PTR, L0_).emit(f"jmp {cm_}_sm_cam")
                    # (the scope: 2 the city, past its line; 0 his streets, nearer than theirs AND the cursor off or on his own sector
                    #  -- the streets are his block's map, about him; else 1, the region)
                    pz.load(CZ_MV).emit("shr 25").push(127).emit("and").store(W["c"])
                    pz.push(SM_ZC - 1).load(W["c"]).emit("lt", "push 1", "add").store(V_SC)
                    pz.load(W["c"]).push(SM_ZL).emit("lt", f"jz {cm_}_nst")
                    pz.load(SM_LK).push(1 << 13).emit("and", f"jz {cm_}_nst")      # (his node's word first: the region's frames bring it)
                    pz.load(CZ_CUR).push(511).emit("eq", f"jz {cm_}_st", f"jmp {cm_}_nst")
                    pz.mark(f"{cm_}_st")
                    pz.set(V_SC, 0).emit(f"jmp {cm_}_near")
                    pz.mark(f"{cm_}_nst")
                    GX_, GY_ = W["x"], W["y"]
                    pz.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_OWN).push(63).emit("and", "add").push(-PX0).emit("add", "maxi 0", "mini 63").store(GX_)
                    pz.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_OWN).emit("shr 6").push(63).emit("and", "add").push(-PY0).emit("add", "maxi 0", "mini 63").store(GY_)
                    # (the record's: W c 1 if the cursor's is in and the cursor on)
                    pz.load(SM_REC + 7).emit("shr 9").push(511).emit("and").load(CZ_CUR).emit("eq").load(CZ_MV).emit("shr 2").push(1).emit("and", "and").store(W["c"])
                    pz.load(spec.DMA_GO).emit(f"jz {sv_}_free", f"jmp {sv_}_m")
                    pz.mark(f"{sv_}_free")
                    pz.load(spec.REG_FRAME).push(3).emit("and").store(W["s"])
                    pz.load(W["s"]).emit(f"jz {sv_}_lk")
                    pz.load(W["s"]).push(2).emit("eq", f"jz {sv_}_scene")
                    pz.load(CZ_CUR).push(SM_RW).emit("mul").push32(SM_SECT).emit("add").store(spec.DMA_SRC)   # (2: the cursor's record)
                    pz.set(spec.DMA_DST, SM_REC).set(spec.DMA_LEN, SM_RW).set(spec.DMA_GO, 1).emit(f"jmp {sv_}_m")
                    pz.mark(f"{sv_}_lk")                                                                  # (0: his node's word)
                    pz.load(GY_).emit("shl 6").load(GX_).emit("add").push32(SM_NODES).emit("add").store(spec.DMA_SRC)
                    pz.set(spec.DMA_DST, SM_LK).set(spec.DMA_LEN, 1).set(spec.DMA_GO, 1).emit(f"jmp {sv_}_m")
                    pz.mark(f"{sv_}_scene")                                                               # (1, 3: the scene)
                    pz.push(SM_NREG).load(V_SC).push(2).emit("eq", f"jz {sv_}_reg", f"jmp {sv_}_id")
                    pz.mark(f"{sv_}_reg")                                # (his region's -- or, the cursor on, its)
                    pz.emit("drop").load(SM_LK).emit("shr 9").push(15).emit("and")
                    pz.load(W["c"]).emit(f"jz {sv_}_id")
                    pz.emit("drop").load(SM_REC + 5).emit("shr 12").push(15).emit("and")
                    pz.mark(f"{sv_}_id")
                    pz.emit(f"mini {SM_NREG}").push(SM_W).emit("mul").push32(SM_SCENES).emit("add").store(spec.DMA_SRC)
                    pz.set(spec.DMA_DST, SM_SCB).set(spec.DMA_LEN, SM_W).set(spec.DMA_GO, 1)
                    pz.mark(f"{sv_}_m")
                    _tk = lambda r_, g_, b_: spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT | r_ << 27 | g_ << 22 | b_ << 17

                    def _sxz(xn_, yn_):              # ( -- x z ) a node's place in the scene
                        pz.load(SM_PRM + 2); yn_(); pz.emit("shl 1", "sub").load(SM_PRM + 3).emit("mul")
                        xn_(); pz.emit("shl 1").load(SM_PRM + 1).emit("sub").load(SM_PRM + 3).emit("mul")

                    def _pillar(slot_, xn_, yn_, tint_, tag_, when_):    # an entry: a pillar at a node, stepped toward the lens; or hidden
                        e_ = SM_OLB + 1 + spec.OL_STRIDE * slot_
                        pz.set(e_, SM_DSC + 5 * SM_NE).set(e_ + 4, 0).push32(tint_).store(e_ + 5)
                        pz.push32(-200 * ONE).store(e_ + 2)
                        when_()
                        pz.emit(f"jz {tag_}")
                        pz.push32(int(_LIFT * math.sin(_PHI) * ONE)).store(e_ + 2)
                        _sxz(xn_, yn_)
                        pz.load(V_LZ).emit("add").store(e_ + 3).load(V_LX).emit("add").store(e_ + 1)
                        pz.mark(tag_)
                    _blink = lambda sh_: (lambda: pz.load(spec.REG_FRAME).emit(f"shr {sh_}").push(1).emit("and"))
                    _pillar(0, lambda: pz.load(GX_), lambda: pz.load(GY_), _tk(31, 31, 31), f"{sv_}_p0", _blink(3))
                    _pillar(1, lambda: pz.load(CZ_TGT).push(63).emit("and"), lambda: pz.load(CZ_TGT).emit("shr 6").push(63).emit("and"),
                            _tk(31, 27, 6), f"{sv_}_p1", lambda: pz.load(CZ_TGT).push(4096).emit("and"))
                    _pillar(2, lambda: pz.load(SM_REC + 5).push(63).emit("and"), lambda: pz.load(SM_REC + 5).emit("shr 6").push(63).emit("and"),
                            _tk(6, 31, 8), f"{sv_}_p2", lambda: pz.load(W["c"]).load(spec.REG_FRAME).emit("shr 2").push(1).emit("and", "and"))
                    # (the chosen sector's own mesh over the scene's, bright, in and out: his region's scene, a sector's record)
                    e_ = SM_OLB + 1 + spec.OL_STRIDE * 3
                    pz.set(e_, SM_REC).set(e_ + 1, 0).set(e_ + 3, 0).set(e_ + 4, 0).push32(_tk(31, 31, 31)).store(e_ + 5)
                    pz.push32(-200 * ONE).store(e_ + 2)
                    pz.load(W["c"]).load(V_SC).push(1).emit("eq", "and").load(CZ_CUR).push(SM_NS).emit("lt", "and")
                    pz.load(SM_PRM).emit("shr 8").load(SM_REC + 5).emit("shr 12").push(15).emit("and", "eq", "and")
                    pz.load(spec.REG_FRAME).emit("shr 3").push(1).emit("and", "and", f"jz {sv_}_nh")
                    pz.set(e_ + 2, 0)
                    pz.mark(f"{sv_}_nh")
                    # (the lens's aim: in his region the cursor's sector, or him; far out, the middle)
                    pz.load(W["c"]).emit(f"jz {sv_}_ah")
                    pz.load(SM_LK).push(511).emit("and").load(CZ_CUR).emit("eq", f"jz {sv_}_ac", f"jmp {sv_}_ah")   # (his own sector: him --
                    pz.mark(f"{sv_}_ac")                                                                           #  as his streets are)
                    _sxz(lambda: pz.load(SM_REC + 5).push(63).emit("and"), lambda: pz.load(SM_REC + 5).emit("shr 6").push(63).emit("and"))
                    pz.emit(f"jmp {sv_}_as")
                    pz.mark(f"{sv_}_ah")
                    _sxz(lambda: pz.load(GX_), lambda: pz.load(GY_))
                    pz.mark(f"{sv_}_as")
                    pz.store(V_TZ).store(V_TX)
                    pz.load(SM_PRM).push(255).emit("and", f"mini {SM_NE}").push(SM_MK).emit("add").store(SM_OLB)
                    pz.set(spec.OLX_PTR, SM_OLB).emit(f"jmp {cm_}_sm_cam")
                if MAPMODE and not SECTORMAP:
                    # (three views: 0 his sector, below; 1 the region -- a window of the eight-pixel city about the cursor,
                    #  or him; 2 the whole. The marks by the compositor: him, the far end, the cursor, the mark)
                    VX_, VY_, SX_, SY_ = W["x"], W["y"], W["s"], W["z"]
                    pz.load(CZ_MV).push(3).emit("and", f"jz {cm_}_near")
                    pz.set(spec.CAM_ORTHO, 0)
                    if not SECTORMAP:
                        pz.set(_PB + 3, 0)
                    pz.set(_PB + 7, 0).set(_PB + 11, 0)
                    for o_ in (0, 3, 6, 9):
                        pz.set(_co + o_ + 2, 0)

                    def _px(cell_, sh_):                 # ( -- x y ) a node cell's (y << 6 | x) middle on the eight-pixel city
                        pz.load(cell_).push(63).emit("and", "shl 3").push(4).emit("add")
                        pz.push(63).load(cell_).emit("shr 6").push(63).emit("and", "sub", "shl 3").push(4).emit("add")

                    def _mk(o_, xy_, r_, rgb_, sh_, tag_):   # a square at the eight-pixel place xy_() leaves, in this view, if in it
                        xy_()
                        pz.load(VY_).emit("sub", f"shr {sh_}").store(SY_).load(VX_).emit("sub", f"shr {sh_}").store(SX_)
                        pz.load(SX_).load(SY_).emit("or").push32(0xFFFFFF00).emit("and", f"jz {tag_}_in", f"jmp {tag_}")
                        pz.mark(f"{tag_}_in")
                        _dot(o_, lambda: pz.load(SX_).push(OX_).emit("add"), lambda: pz.load(SY_).push(OY_).emit("add"), r_, rgb_)
                        pz.mark(tag_)
                    if SECTORMAP:
                        # (SECTORMAP: the region and the city as blocks. A frame brings his node's word of the table (its
                        #  sector, its region), the next the scene -- his region's, or the city's -- to the list's fourth
                        #  entry on; the first three are the marks: him, the mark, the cursor -- pillars, by their nodes)
                        GX_, GY_ = W["x"], W["y"]
                        pz.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").load(CZ_OWN).push(63).emit("and", "add").push(-PX0).emit("add", "maxi 0", "mini 63").store(GX_)
                        pz.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").load(CZ_OWN).emit("shr 6").push(63).emit("and", "add").push(-PY0).emit("add", "maxi 0", "mini 63").store(GY_)
                        sv_ = f"{cm_}_sv"
                        pz.load(spec.DMA_GO).emit(f"jz {sv_}_free", f"jmp {sv_}_m")
                        pz.mark(f"{sv_}_free")
                        pz.load(spec.REG_FRAME).push(1).emit("and", f"jz {sv_}_scene")
                        pz.load(GY_).emit("shl 6").load(GX_).emit("add").push32(SM_NODES).emit("add").store(spec.DMA_SRC)
                        pz.set(spec.DMA_DST, SM_LK).set(spec.DMA_LEN, 1).set(spec.DMA_GO, 1).emit(f"jmp {sv_}_m")
                        pz.mark(f"{sv_}_scene")
                        pz.push(SM_NREG).load(CZ_MV).push(3).emit("and").push(2).emit("eq", f"jz {sv_}_reg", f"jmp {sv_}_id")
                        pz.mark(f"{sv_}_reg")
                        pz.emit("drop").load(SM_LK).emit("shr 9").push(15).emit("and", f"mini {SM_NREG - 1}")
                        pz.mark(f"{sv_}_id")
                        pz.push(SM_W).emit("mul").push32(SM_SCENES).emit("add").store(spec.DMA_SRC)
                        pz.set(spec.DMA_DST, SM_SCB).set(spec.DMA_LEN, SM_W).set(spec.DMA_GO, 1)
                        pz.mark(f"{sv_}_m")
                        _tk = lambda r_, g_, b_: spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT | r_ << 27 | g_ << 22 | b_ << 17

                        def _pillar(slot_, xn_, yn_, tint_, tag_, when_=None):   # an entry: a pillar at node (xn_(), yn_()), or hidden
                            e_ = SM_OLB + 1 + spec.OL_STRIDE * slot_
                            pz.set(e_, SM_DSC + 5 * SM_NE).set(e_ + 4, 0).push32(tint_).store(e_ + 5)
                            pz.push32(-200 * ONE).store(e_ + 2)
                            if when_ is not None:
                                when_()
                                pz.emit(f"jz {tag_}")
                            pz.set(e_ + 2, 0)
                            pz.load(SM_PRM + 2); yn_(); pz.emit("shl 1", "sub").load(SM_PRM + 3).emit("mul").store(e_ + 1)
                            xn_(); pz.emit("shl 1").load(SM_PRM + 1).emit("sub").load(SM_PRM + 3).emit("mul").store(e_ + 3)
                            pz.mark(tag_)
                        _blink = lambda sh_: (lambda: pz.load(spec.REG_FRAME).emit(f"shr {sh_}").push(1).emit("and"))
                        _pillar(0, lambda: pz.load(GX_), lambda: pz.load(GY_), _tk(31, 31, 31), f"{sv_}_p0", _blink(3))
                        _pillar(1, lambda: pz.load(CZ_TGT).push(63).emit("and"), lambda: pz.load(CZ_TGT).emit("shr 6").push(63).emit("and"),
                                _tk(31, 27, 6), f"{sv_}_p1", lambda: pz.load(CZ_TGT))
                        _pillar(2, lambda: pz.load(CZ_CUR).push(63).emit("and"), lambda: pz.load(CZ_CUR).emit("shr 6").push(63).emit("and"),
                                _tk(31, 31, 31), f"{sv_}_p2",
                                lambda: pz.load(CZ_MV).emit("shr 2").push(1).emit("and").load(spec.REG_FRAME).emit("shr 2").push(1).emit("and", "and"))
                        pz.load(SM_PRM).emit(f"mini {SM_NE}").push(SM_MK).emit("add").store(SM_OLB)
                        pz.set(spec.OLX_PTR, SM_OLB).emit(f"jmp {cm_}_sm_cam")
                    for z_, sh_ in (() if SECTORMAP else ((1, 0), (2, 1))):
                        vt_ = f"{cm_}_v{z_}"
                        pz.load(CZ_MV).push(3).emit("and").push(z_).emit("eq", f"jz {vt_}")
                        if z_ == 1:
                            # (the window's corner: 128 either side of the cursor's node, or of him, kept in the city)
                            pz.load(CZ_MV).push(4).emit("and", f"jz {vt_}_him")
                            _px(CZ_CUR, 0)
                            pz.emit(f"jmp {vt_}_f")
                            pz.mark(f"{vt_}_him")
                            pz.load(W["qx"]).load(W["qz"])
                            pz.mark(f"{vt_}_f")
                            pz.push(128).emit("sub", "maxi 0", "mini 256").store(VY_).push(128).emit("sub", "maxi 0", "mini 256").store(VX_)
                            pz.load(VY_).emit("shl 9").load(VX_).emit("add").push32(CZ_MAPFAR).emit("add").store(_PB + 13)
                            pz.push32((OY_ << 16) | OX_).store(_PB + 14).push32((256 << 16) | 256).store(_PB + 15).set(_PB + 16, 512)
                        else:
                            pz.set(VX_, 0).set(VY_, 0)
                            pz.push32(CZ_OVFAR).store(_PB + 13).push32((OY_ << 16) | OX_).store(_PB + 14)
                            pz.push32((256 << 16) | 256).store(_PB + 15).set(_PB + 16, 256)
                        _mk(0, lambda: pz.load(W["qx"]).load(W["qz"]), 2 + (1 - sh_), (15 << 24) | 0xF8242C, sh_, f"{vt_}_m0")
                        pz.load(spec.REG_FRAME).emit("shr 4").push(1).emit("and", f"jz {vt_}_ng")
                        _mk(3, lambda: pz.push(_gpx).push(_gpy), 2, (12 << 24) | 0xE8D8C0, sh_, f"{vt_}_m1")
                        pz.mark(f"{vt_}_ng")
                        pz.load(CZ_TGT).emit(f"jz {vt_}_nt")                     # (the mark: yellow)
                        _mk(6, lambda: _px(CZ_TGT, 0), 3 - sh_, (14 << 24) | 0xF0D030, sh_, f"{vt_}_m2")
                        pz.mark(f"{vt_}_nt")
                        pz.load(CZ_MV).push(4).emit("and", f"jz {vt_}_nc")         # (the cursor: white, blinking fast)
                        pz.load(spec.REG_FRAME).emit("shr 2").push(1).emit("and", f"jz {vt_}_nc")
                        _mk(9, lambda: _px(CZ_CUR, 0), 1, (16 << 24) | 0xFFFFFF, sh_, f"{vt_}_m3")
                        pz.mark(f"{vt_}_nc")
                        pz.set(spec.CO_BASE, 4).emit(f"jmp {cm_}")
                        pz.mark(vt_)
                pz.load(CZ_MV).emit(f"jz {cm_}_near")
                pz.set(spec.CAM_ORTHO, 0)
                # (the whole: its own place; the pause's art and lines not laid under it)
                pz.push32(CZ_OVFAR).store(_PB + 13).push32((OY_ << 16) | OX_).store(_PB + 14)
                pz.push32((256 << 16) | 256).store(_PB + 15).set(_PB + 16, 256)
                pz.set(_PB + 3, 0).set(_PB + 7, 0).set(_PB + 11, 0)
                _dot(0, lambda: pz.load(W["qx"]).emit("shr 1").push(OX_).emit("add"),
                     lambda: pz.load(W["qz"]).emit("shr 1").push(OY_).emit("add"), 2, (15 << 24) | 0xF8242C)
                pz.load(spec.REG_FRAME).emit("shr 4").push(1).emit("and", f"jz {cm_}_nn")
                _dot(3, lambda: pz.push(OX_ + _gpx // 2), lambda: pz.push(OY_ + _gpy // 2), 2, (12 << 24) | 0xE8D8C0)
                pz.set(spec.CO_BASE, 2).emit(f"jmp {cm_}")
                pz.mark(f"{cm_}_near")
                # THE SECTOR MAP (the player, of city19: "having the maps work like they do in the most developed non
                # zeta terminal limit"; asked, the map only, the city seamless). Terminal Limit's MAP tab: his sector
                # and the sectors a door from it, blocks seen from above at an angle, in no perspective (spec.CAM_ORTHO),
                # doors small blue cubes, him a blinking red one. Searched each frame from his node in the block's
                # window: the streets without a door first, then a door further. The game's own long list holds it --
                # the pause emptied it -- and its last sixteen objects' words hold the pieces, the tints, the marks.
                # (the list from the game's 40th object on: the pause's frame still lists the world's few -- 23 -- from
                #  its first, then lets them be; the pieces' descriptors where the town's rows are, rebuilt after; the
                #  marks after the list)
                assert OL_AT != spec.OL_BASE and OL_LONG >= 96
                OLB_ = OL_AT + spec.OL_STRIDE * 40
                MAXO_ = 46 if SECTORMAP else 50
                DESC_ = AR_TOWN
                assert len(_mpd) <= 5 * CZ_ROWS
                VIS_ = OL_AT + 1 + spec.OL_STRIDE * 92
                assert VIS_ + 8 <= OL_AT + 1 + spec.OL_STRIDE * OL_LONG
                CI_, CN_, CW_, CS_, CX_, CR_, CT_, CPH_, CD_, CA_, CB_ = (W[k_] for k_ in ("bx", "bz", "c", "s", "x", "y", "z", "oy", "qy", "dc", "dg"))
                TXH_, TYH_ = W["qx"], W["qz"]
                sm_ = f"{cm_}_sm"
                pz.load(spec.DMA_GO).emit(f"jz {sm_}_dma", f"jmp {sm_}_nd")              # (the pieces in, when the mover is free)
                pz.mark(f"{sm_}_dma")
                if SECTORMAP and not STREETMAP:          # (the cursor's record, a frame in two: the streets' cursor is a sector's)
                    pz.load(spec.REG_FRAME).push(1).emit("and", f"jz {sm_}_pcs")
                    pz.load(CZ_CUR).push(SM_RW).emit("mul").push32(SM_SECT).emit("add").store(spec.DMA_SRC)
                    pz.set(spec.DMA_DST, SM_REC).set(spec.DMA_LEN, SM_RW).set(spec.DMA_GO, 1).emit(f"jmp {sm_}_nd")
                    pz.mark(f"{sm_}_pcs")
                pz.set(spec.DMA_SRC, int(CZ_MPD)).set(spec.DMA_DST, DESC_).set(spec.DMA_LEN, len(_mpd)).set(spec.DMA_GO, 1)
                pz.push(-1).store(CZ_ANC)                # (the town's rows made again when the game comes back)
                pz.mark(f"{sm_}_nd")
                for i_ in range(8):
                    pz.set(VIS_ + i_, 0)
                pz.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").store(TXH_)
                pz.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").store(TYH_)

                def _bit(tag_):                  # ( -- bit ) of node CS_ in the marks; CT_ its word's address
                    pz.load(CS_).emit("shr 5").push(VIS_).emit("add").store(CT_)
                    pz.load(CS_).push(31).emit("and").store(CD_).push(1)
                    pz.mark(f"{tag_}_b")
                    pz.load(CD_).emit(f"jz {tag_}_e", "shl 1")
                    pz.addi(CD_, -1).emit(f"jmp {tag_}_b")
                    pz.mark(f"{tag_}_e")

                def _tint(idx_):                 # ( -- tint ) of index idx_() (district + 7 * ring): a chain
                    t_ = pz.label("mtint")
                    idx_(); pz.store(CD_)
                    for i_, w_ in enumerate(CZ_MPT[:14]):
                        pz.load(CD_).push(i_).emit("eq", f"jz {t_}_{i_}")
                        pz.push32(w_).emit(f"jmp {t_}")
                        pz.mark(f"{t_}_{i_}")
                    pz.push32(CZ_MPT[0])
                    pz.mark(t_)

                def _ent():                      # CA_ := the next object's address
                    pz.load(CN_).push(spec.OL_STRIDE).emit("mul").push(OLB_ + 1).emit("add").store(CA_)

                def _put(o_, emit_):
                    emit_(); pz.load(CA_).push(o_).emit("add", "storei")

                def _node(rcell_):               # an object for node CS_, its ring in rcell_
                    _ent()
                    pz.push(int(CMAP)).load(CS_).emit("add", "loadi").store(CT_)
                    _put(0, lambda: pz.load(CT_).emit("shr 18").push(15 if CZ_TWIGS else 31).emit("and").push(5).emit("mul").push(DESC_).emit("add"))
                    _put(1, lambda: pz.load(TYH_).load(CS_).emit("shr 4", "sub", "shl 17"))
                    _put(2, lambda: pz.load(rcell_).emit("shl 8").load(CS_).emit("or"))
                    _put(3, lambda: pz.load(CS_).push(15).emit("and").load(TXH_).emit("sub", "shl 17"))
                    _put(4, lambda: pz.load(CT_).emit("shr 8").push(YAWM).emit("and"))
                    _put(5, lambda: _tint(lambda: pz.load(CT_).emit("shr 23").push(7).emit("and").load(rcell_).push(7).emit("mul", "add")))
                    pz.addi(CN_, 1)

                def _mark(mesh_, tint_, xs_, zs_):   # a door or him: not a node (bit 9)
                    _ent()
                    _put(0, lambda: pz.push(DESC_ + 5 * mesh_))
                    _put(1, xs_)
                    _put(2, lambda: pz.push(512))
                    _put(3, zs_)
                    _put(4, lambda: pz.push(0))
                    _put(5, lambda: pz.push32(CZ_MPT[tint_]))
                    pz.addi(CN_, 1)
                pz.set(CN_, 0).load(TYH_).emit("shl 4").load(TXH_).emit("add").store(CS_)
                _bit(f"{sm_}_s0")
                pz.load(CT_).emit("loadi", "or").load(CT_).emit("storei")
                pz.set(CR_, 0)
                _node(CR_)
                pz.set(CPH_, 0)
                pz.mark(f"{sm_}_ph")
                pz.set(CI_, 0)
                pz.mark(f"{sm_}_it")
                pz.load(CI_).load(CN_).emit("lt", f"jz {sm_}_phe")
                pz.load(CI_).push(spec.OL_STRIDE).emit("mul").push(OLB_ + 3).emit("add", "loadi").store(CX_)
                pz.load(CX_).push(512).emit("and", f"jz {sm_}_nd0", f"jmp {sm_}_nx")
                pz.mark(f"{sm_}_nd0")
                pz.load(CX_).emit("shr 8").push(1).emit("and").store(CR_)
                pz.load(CX_).push(255).emit("and").store(CX_)
                pz.push(int(CMAP)).load(CX_).emit("add", "loadi").store(CW_)
                for d_, (step_, edge_, door_) in enumerate(((16, ("n",), 8), (1, ("e",), 9), (-16, ("s",), 8), (-1, ("w",), 9))):
                    sk_ = f"{sm_}_d{d_}"
                    pz.load(CW_).emit(f"shr {2 * d_}" if d_ else "dup").push(3).emit("and") if d_ else pz.load(CW_).push(3).emit("and")
                    pz.emit(f"jz {sk_}")
                    if d_ == 0:                  # (the window's edge: none past it)
                        pz.load(CX_).push(240).emit("lt", f"jz {sk_}")
                    elif d_ == 2:
                        pz.push(15).load(CX_).emit("lt", f"jz {sk_}")
                    elif d_ == 1:
                        pz.load(CX_).push(15).emit("and").push(15).emit("eq", f"jz {sk_}_ok", f"jmp {sk_}")
                        pz.mark(f"{sk_}_ok")
                    else:
                        pz.load(CX_).push(15).emit("and", f"jz {sk_}")
                    pz.load(CX_).push(step_).emit("add").store(CS_)
                    if d_ < 2:                   # (a door: north and east are this node's bits, south and west the next's)
                        pz.load(CW_).emit(f"shr {door_}").push(1).emit("and").store(CB_)
                    else:
                        pz.push(int(CMAP)).load(CS_).emit("add", "loadi", f"shr {door_}").push(1).emit("and").store(CB_)
                    pz.load(CR_).load(CB_).emit("add").store(CA_)
                    pz.load(CPH_).load(CA_).emit("lt", f"jz {sk_}_ph", f"jmp {sk_}")
                    pz.mark(f"{sk_}_ph")
                    _bit(f"{sk_}_v")
                    pz.load(CT_).emit("loadi", "and", f"jz {sk_}_new", f"jmp {sk_}")
                    pz.mark(f"{sk_}_new")
                    pz.load(CN_).push(MAXO_).emit("lt", f"jz {sk_}")
                    _bit(f"{sk_}_m")
                    pz.load(CT_).emit("loadi", "or").load(CT_).emit("storei")
                    pz.load(CR_).load(CB_).emit("add").store(CD_)
                    _node(CD_)
                    pz.load(CB_).emit(f"jz {sk_}")
                    # (the door between: a small cube half way)
                    _mark(9, 14, lambda: pz.load(TYH_).emit("shl 1").load(CX_).emit("shr 4", "sub").load(CS_).emit("shr 4", "sub", "shl 16"),
                          lambda: pz.load(CX_).push(15).emit("and").load(CS_).push(15).emit("and", "add").load(TXH_).emit("shl 1", "sub", "shl 16"))
                    pz.mark(sk_)
                pz.mark(f"{sm_}_nx")
                pz.addi(CI_, 1).emit(f"jmp {sm_}_it")
                pz.mark(f"{sm_}_phe")
                pz.load(CPH_).emit(f"jz {sm_}_p1", f"jmp {sm_}_done")
                pz.mark(f"{sm_}_p1")
                pz.set(CPH_, 1).emit(f"jmp {sm_}_ph")
                pz.mark(f"{sm_}_done")
                pz.load(spec.REG_FRAME).emit("shr 4").push(1).emit("and", f"jz {sm_}_nh")
                _mark(10, 15, lambda: pz.push(0), lambda: pz.push(0))
                pz.mark(f"{sm_}_nh")
                if SECTORMAP and not STREETMAP:          # (the cursor on a sector a door away: a green cube at its middle, blinking fast)
                    pz.load(CZ_MV).push(4).emit("and", f"jz {sm_}_npin")
                    pz.load(SM_REC + 7).emit("shr 9").push(511).emit("and").load(CZ_CUR).emit("eq", f"jz {sm_}_npin")
                    pz.load(CZ_CUR).load(SM_LK).push(511).emit("and", "eq", f"jz {sm_}_pin", f"jmp {sm_}_npin")
                    pz.mark(f"{sm_}_pin")
                    _ent()
                    _put(0, lambda: pz.push(DESC_ + 5 * 10))
                    _put(1, lambda: pz.load(TYH_).load(SM_REC + 5).emit("shr 6").push(63).emit("and").load(CZ_OWN).emit("shr 6").push(63).emit("and", "sub").push(PY0).emit("add", "sub", "shl 17"))
                    _put(2, lambda: pz.push(512))
                    _put(3, lambda: pz.load(SM_REC + 5).push(63).emit("and").load(CZ_OWN).push(63).emit("and", "sub").push(PX0).emit("add").load(TXH_).emit("sub", "shl 17"))
                    _put(4, lambda: pz.push(0))
                    _put(5, lambda: pz.push32(spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT | 6 << 27 | 31 << 22 | 8 << 17))
                    pz.load(CA_).push(1).emit("add", "loadi").store(V_TX)     # (and the lens on it)
                    pz.load(CA_).push(3).emit("add", "loadi").store(V_TZ)
                    pz.addi(CN_, 1)
                    pz.mark(f"{sm_}_npin")
                pz.load(CN_).store(OLB_).set(spec.OLX_PTR, OLB_)
                pz.mark(f"{cm_}_sm_cam")
                if SECTORMAP:
                    # (the lens, turned and drawn back by the pad: about its aim at sixty units, tipped 35 degrees; its
                    #  depth the zoom's)
                    pz.load(V_S).push32(int(_DS * math.cos(_PHI) * ONE)).emit("mulq").load(V_TX).emit("add").store(spec.CAM_X)
                    pz.load(V_TZ).load(V_C).push32(int(_DS * math.cos(_PHI) * ONE)).emit("mulq", "sub").store(spec.CAM_Z)
                    pz.push32(int((_DS * math.sin(_PHI) + 0.35) * ONE)).store(spec.CAM_Y)
                    pz.load(V_ANG).store(spec.CAM_YAW).set(spec.CAM_PITCH, 100).set(spec.CAM_ROLL, 0)
                    # (its depth: 3 units nearest to 50 farthest, by the zoom's square -- slow near, quick far; his streets,
                    #  drawn two units a node where the scenes are half a unit, four times it: the same size on the glass)
                    if STREETMAP:        # (the depth shown)
                        pz.load(SM_ZS)
                    else:
                        pz.load(CZ_MV).emit("shr 25").push(127).emit("and", "dup", "mul").push(int(47 * ONE / 16129)).emit("mul").push32(3 * ONE).emit("add")
                    pz.load(V_SC).emit(f"jz {cm_}_d4", f"jmp {cm_}_d1")
                    pz.mark(f"{cm_}_d4")
                    pz.emit("shl 2")
                    pz.mark(f"{cm_}_d1")
                    pz.store(spec.CAM_ORTHO)
                    pz.push32(int(200 * 512)).store(spec.FOG_NEAR)
                    pz.set(_PB + 15, 0)
                    pz.set(spec.CO_BASE, 0).emit(f"jmp {cm_}")
                # (the camera: no perspective, a quarter turn and a half from north, tipped 35 degrees; him a little
                #  right of the glass's middle, the art on the left)
                _yw, _pt, _zo, _ds = 128, 100, CZ_MAPZO / ONE, 60.0
                def _rot(x_, z_, a_):
                    t_ = 2 * math.pi * a_ / 1024
                    return x_ * math.cos(t_) - z_ * math.sin(t_), x_ * math.sin(t_) + z_ * math.cos(t_)
                def _inv(v_):                     # (a camera direction -> the world's: the pitch undone, then the yaw)
                    x_, y_, z_ = v_
                    y_, z_ = _rot(y_, z_, _pt)
                    x_, z_ = _rot(x_, z_, _yw)
                    return np.array((x_, y_, z_))
                _f, _r = _inv((0, 0, 1)), _inv((1, 0, 0))
                _sh = ((spec.W // 2 if SECTORMAP else 250) - spec.W // 2) * _zo / spec.FOCAL   # (SECTORMAP: the glass's middle)
                _cam = -_f * _ds - _r * _sh + np.array((0.0, 0.35, 0.0))
                pz.push32(int(_cam[0] * ONE)).store(spec.CAM_X).push32(int(_cam[1] * ONE)).store(spec.CAM_Y).push32(int(_cam[2] * ONE)).store(spec.CAM_Z)
                pz.set(spec.CAM_YAW, _yw).set(spec.CAM_PITCH, _pt).set(spec.CAM_ROLL, 0).push32(int(_zo * ONE)).store(spec.CAM_ORTHO)
                pz.push32(int(200 * 512)).store(spec.FOG_NEAR)
                pz.set(_PB + 15, 0)                       # (no flat map: the blocks are it)
                pz.set(spec.CO_BASE, 0).emit(f"jmp {cm_}")
                pz.mark(f"{cm_}_nn")
                pz.set(spec.CO_BASE, 1)
                pz.mark(cm_)
            else:
                cm_ = f"{pc_}_cmap"
                _mx, _my = 8, 150
                pz.load(CITYF).emit(f"jz {cm_}")
                pz.push32(_far("city_map")).store(_PB + 13)                 # (laid after the tutorial's: in its far region)
                pz.push32((_my << 16) | _mx).store(_PB + 14).push32((_PL["city_map"][2] << 16) | _PL["city_map"][1]).store(_PB + 15).set(_PB + 16, 0)
                _co = spec.CO_BASE + 1
                if CITYSEAM:                                   # (seamless: the block he is in)
                    if CITYBOX:                              # (CITYBOX: from its plaza's word -- x, y two pixels a node)
                        pz.load(CZ_OWN).emit("dup", "push 63", "and", "shl 1", "push 2", "add")
                        pz.emit("swap", "shr 6", "push 63", "and").push(CITY2.size - 1).emit("swap", "sub", "shl 1", "shl 10", "or").store(W["d2"])
                    else:
                        pz.load(AR_IDX).push(int(CY_MAPAT) - CY_BASE).emit("add", "loadi").store(W["d2"])
                else:
                    pz.load(YFLR).push(1).emit("sub", "maxi 0", f"mini {CY_N - 1}").push(int(CY_MAPAT)).emit("add", "loadi").store(W["d2"])
                for o_, sh_, base_, cell_ in ((0, 0, _mx, PZ), (1, 10, _my, PX)):
                    pz.load(W["d2"]).emit(f"shr {sh_}" if sh_ else "dup", "push 1023", "and") if sh_ else pz.load(W["d2"]).push(1023).emit("and")
                    pz.push(base_).emit("add").load(cell_).emit(f"shr {19 if CITYBOX else 17}", "add", "dup").push(1).emit("sub").emit("swap").push(1).emit("add", "shl 10", "or").store(_co + o_)
                pz.push32((15 << 24) | 0xF8242C).store(_co + 2)
                if CITYSEAM:                                   # (seamless: the goal, blinking)
                    pz.load(spec.REG_FRAME).emit("shr 4").push(1).emit("and", f"jz {cm_}_nn")
                    pz.push(CZ_GOALPX[0] | CZ_GOALPX[1] << 10).store(W["d2"])
                else:
                    pz.load(YFLR).push(CY_N).emit("lt").load(spec.REG_FRAME).emit("shr 4").push(1).emit("and", "and", f"jz {cm_}_nn")
                    pz.load(YFLR).push(int(CY_MAPAT)).emit("add", "loadi").store(W["d2"])      # (the next: its own word, YFLR's)
                for o_, sh_, base_ in ((0, 0, _mx), (1, 10, _my)):
                    (pz.load(W["d2"]).emit(f"shr {sh_}").push(1023).emit("and") if sh_ else pz.load(W["d2"]).push(1023).emit("and"))
                    pz.push(base_).emit("add", "dup").push(2).emit("sub").emit("swap").push(2).emit("add", "shl 10", "or").store(_co + 3 + o_)
                pz.push32((12 << 24) | 0xE8D8C0).store(_co + 5)
                pz.set(spec.CO_BASE, 2).emit(f"jmp {cm_}")
                pz.mark(f"{cm_}_nn")
                pz.set(spec.CO_BASE, 1)
                pz.mark(cm_)
    else:
        pz.set(_PB, 4)
        pz.load(P_CUR).push(_PL["pause1"][0] - _PL["pause0"][0]).emit("mul").push32(HP_FAR + _PL["pause0"][0]).emit("add").store(_PB + 1)
        pz.push32(PZ_XY).store(_PB + 2).push((_hp.PZ_H << 16) | _hp.PZ_W).store(_PB + 3).set(_PB + 4, 0)
        pz.push32(HP_FAR + _PL["jd_labels0"][0]).store(_PB + 5)
        pz.push32(PZ_LAB_XY).store(_PB + 6).push((_hp.JD_H << 16) | _hp.JD_W).store(_PB + 7).set(_PB + 8, 0)
        for o_, c_, dx_ in ((9, YFLR, 57), (13, YMCB, 167)):
            if BIGNUM:
                pz.load(c_)
                _bn_jaddr(pz, HP_FAR + _PL["jnum0"][0])
                pz.store(_PB + o_)
            else:
                pz.load(c_).emit("mini 99").push(_hp.JN_W * _hp.JN_H).emit("mul").push32(HP_FAR + _PL["jnum0"][0]).emit("add").store(_PB + o_)
            pz.push32(PZ_LAB_XY + dx_).store(_PB + o_ + 1).push((_hp.JN_H << 16) | _hp.JN_W).store(_PB + o_ + 2).set(_PB + o_ + 3, 0)
    if TUNEPAUSE:
        pz.mark(f"{tp_}_done")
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

