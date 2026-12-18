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
        if HUDCARD:                      # (HUDCARD: the HUD's runs past the split, after the record, at HUD_CARD_OFF)
            assert len(_mf) <= HUD_CARD_OFF, (len(_mf), HUD_CARD_OFF)
            _mf += [0] * (HUD_CARD_OFF - len(_mf))
            for k_ in range(HUD_NB):
                b_ = [w_ & 0xFFFFFFFF for w_ in HUD_TAIL[k_ * HUD_BP:(k_ + 1) * HUD_BP]]
                b_ += [0] * (HUD_BP - len(b_))
                _mf += b_ + [(sum(b_) + k_ + 1) & 0xFFFFFFFF]     # (its words' sum and its own number: the block BEFORE it, whole
                #                                                    and stale in the card's buffer, is not it; nor are zeros)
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
SG = {k: KC_SGR if CHAINSTING and k == "gr" else cart.var("sg_" + k) for k in ("gr", "last", "d", "t", "n")}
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
p.load(SG["gr"]).emit("shr 1").push(3).emit("add")
if CHAINSTING:                                      # (K26: a row holds 5 -- at SSS it read STING[35], past the table)
    p.emit("mini 5")
p.store(SG["n"])     # notes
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
        if SETTINGS:                                                                       # (SETTINGS: MUSIC, eighths)
            p.load(ZSP).load(SETW).push(15).emit("and", "mul", "shr 3").store(ZSP)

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

