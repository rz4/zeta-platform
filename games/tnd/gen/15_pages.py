# ---- P8's images, now that everything is placed ------------------------------
# (ISA generation 2, experiments/isa/: the lab and the reactor are built for
# the second instruction set -- their idioms its instructions. TND_ISA=1
# builds them for the first; every other layer is the first set's, as it was.)
ISA = int(os.environ.get("TND_ISA", "2" if LAB else "1"))


# PAGELAYOUT (performance, 2026-12-18): the city's live page is past the 32 frames of the program's cache (VPM: page v in
# frame v mod 32), so its last pages and its first take turns at the same frames -- measured on his tape on city56, 7.1
# faults a frame, ~12,000 clocks each. The page's blocks that a profile of his play never ran are laid AFTER the rest,
# each block that fell into a moved neighbour given its jump: what runs is the same code, and what runs every frame is
# in 32 pages. The profile only places code (a block it calls cold that runs costs a fault, never a different game).
# TND_PAGELAYOUT=<file of cold labels> (swarm/perf/prof.py writes it).
PAGELAYOUT = os.environ.get("TND_PAGELAYOUT", "")


def _page_layout(body, path_):
    cold_ = set(Path(path_).read_text().split())
    segs_, cur_ = [], []
    for ln_ in body:                                     # (a block: its labels, then its instructions to the next label)
        if ln_.endswith(":") and cur_ and not cur_[-1].endswith(":"):
            segs_.append(cur_)
            cur_ = []
        cur_.append(ln_)
    segs_.append(cur_)
    labs_ = lambda sg_: [l_[:-1] for l_ in sg_ if l_.endswith(":")]
    is_cold = lambda i_: i_ > 0 and labs_(segs_[i_]) and all(l_ in cold_ for l_ in labs_(segs_[i_]))
    order_ = [i_ for i_ in range(len(segs_)) if not is_cold(i_)] + [i_ for i_ in range(len(segs_)) if is_cold(i_)]
    out_ = []
    for k_, i_ in enumerate(order_):
        sg_ = list(segs_[i_])
        last_ = next((l_ for l_ in reversed(sg_) if not l_.endswith(":")), "")
        falls_ = last_.split()[0] not in ("jmp", "ret", "halt") if last_ else True
        if falls_ and i_ + 1 < len(segs_) and (k_ + 1 >= len(order_) or order_[k_ + 1] != i_ + 1):
            sg_.append(f"jmp {labs_(segs_[i_ + 1])[0]}")
        out_ += sg_
    nh_ = sum(sum(1 for l_ in segs_[i_] if not l_.endswith(":")) for i_ in order_ if not is_cold(i_))
    print(f"pagelayout: {sum(1 for i_ in order_ if is_cold(i_))} cold blocks of {len(segs_)} laid last; the rest {nh_} words")
    return out_


def _imem(g, lens=None, consts=None, keep=True):
    import tempfile
    from zeta import asm
    from zeta.forge import isa2, isa3
    head = [f".const PAGE_{k} {v}" for k, v in (lens or {}).items()]
    body = isa2(g.lines()) if ISA >= 2 else g.lines()
    # (P92: a label marked twice is taken without a word, and a jump to it goes to one of them: mine did, into the
    # middle of another block with nothing on the stack. Never again, in any program of any layer.)
    _seen, _twice = set(), set()
    for ln_ in body:
        if ln_.endswith(":"):
            (_twice if ln_ in _seen else _seen).add(ln_)
    assert not _twice, f"labels marked twice: {sorted(_twice)[:6]}"
    if YARD and g is p_main:                     # P77: the yard does not carry what it cannot reach
        from zeta.forge import reach
        body = reach(body, consts)
        # what the cuts above rest on: the hall, walls and all, is off the city's map; and nothing left stores SPN
        for u_ in (() if PALACE else np.arange(-34.0, 34.01, 0.5)):
            for v_ in np.arange(-18.0, 18.01, 0.5):
                x_, z_ = lab_xz(u_, v_)
                a_, b_ = int((z_ + OXA + HT) * ONE), int((OYA + HT - x_) * ONE)
                assert not (0 <= a_ < int(CS * TILE * ONE) and 0 <= b_ < int((CS + XR) * TILE * ONE)), (u_, v_)
        assert f"store {int(SPN)}" not in body and f"store {int(CT['n1'])}" in body
    if PALACE and g is pz and os.environ.get("TND_KEEPDEAD") != "1":
        # L1: the pause's page, cut to what is reached too -- it carried the archive's three demons' draw and their
        # skeleton behind the same "gone?" test A4 made a jump of in the palace
        from zeta.forge import reach
        body = reach(body)
    if keep:
        g._named_body = body                     # (what the page NAMES, an instruction a line: the L1 checks read this)
    if VPM:                                      # (before the third set: its seti would hide the stores)
        # (VPM: a page swap is the image's place into VPM_BASE -- the same frame's own words, the next frame's program;
        #  the overlay refused under it -- only the boot's first frame runs IMEM, and its overlay is the name's page,
        #  the same words; its GO still the frame's mark that a page is coming)
        _vb = []
        for ln_ in body:
            if ln_ == f"store {spec.OVL_SRC}":
                _vb += ["dup", f"store {spec.VPM_BASE}", ln_]
            else:
                _vb.append(ln_)
        body = _vb
    if ISA >= 3:                                 # (build 118's three: addk, seti, jnz -- the same stores in the same order.
        body = isa3(body)                        #  AFTER the cuts: reach() walks the first two sets' idioms and no others)
    if not keep and VPM and consts is FIGHT_CONSTS and PAGELAYOUT:
        body = _page_layout(body, PAGELAYOUT)
    if not keep and os.environ.get("ZETA_CITYDUMP"):   # (a measuring aid: the city's page, an instruction a line)
        Path(os.environ["ZETA_CITYDUMP"]).write_text("\n".join(body) + "\n")
    with tempfile.NamedTemporaryFile("w", suffix=".zol", delete=False) as f:
        f.write("\n".join(head + body) + "\n")
    _big = (VPM_FIGHT if consts is FIGHT_CONSTS else VPM_CITY) if VPM and g is p_main and not keep else None   # (the live page,
    words = asm.assemble(f.name, _big)["imem"]                                                             #  and the title's, may pass IMEM's size)
    os.unlink(f.name)
    if keep:
        g._paged_body = body                     # (ASCENSION A3: what the page holds, for the boot to be the same)
    else:
        g._city_body = body
    if keep and g is pz and os.environ.get("ZETA_PAUSEDUMP"):
        Path(os.environ["ZETA_PAUSEDUMP"]).write_text("\n".join(body) + "\n")
    if keep and g is p_main and os.environ.get("ZETA_MAINDUMP"):
        Path(os.environ["ZETA_MAINDUMP"]).write_text("\n".join(body) + "\n")
    assert len(words) <= (_big or PAGE), f"a program of {len(words)} words"
    return words


_lens = {"MAIN": PAGE, "INTRO": PAGE, "PAUSE": PAGE, "CITY": PAGE, **({"FIGHT": PAGE} if FIGHTPAGE else {})} if LAB else None
if CITYPAGE:
    # (the city's page: what a city run never sees. And the top of each frame: the page that is not this run's pages
    #  the other in, and the frame is over. The city's page reads its cells by loadi there -- the cut cannot know them)
    _cp_lines = [f"load {PAGEC}", "jz citypage_f",
                 f"push {int(CITYF)}", "loadi", "push 0", "eq", f"push {int(YCRU)}", "loadi", "or",
                 f"push {int(MSET)}", "loadi", "or", "jz citypage_x",
                 "push 0", f"store {PAGEC}", f"push {int(MAIN_PROG)}", f"store {spec.OVL_SRC}", "push 0", f"store {spec.OVL_DST}",
                 "push PAGE_MAIN", f"store {spec.OVL_LEN}", "push 1", f"store {spec.OVL_GO}", "halt",
                 "citypage_f:",
                 f"load {int(CITYF)}", "jz citypage_x", f"load {int(YCRU)}", "jz citypage_f2", "jmp citypage_x",
                 "citypage_f2:", f"load {int(MSET)}", "jz citypage_go", "jmp citypage_x",
                 "citypage_go:",
                 "push 1", f"store {PAGEC}", f"push {int(CITY_PROG)}", f"store {spec.OVL_SRC}", "push 0", f"store {spec.OVL_DST}",
                 "push PAGE_CITY", f"store {spec.OVL_LEN}", "push 1", f"store {spec.OVL_GO}", "halt",
                 "citypage_x:"]
    if FIGHTPAGE:
        # (FIGHTPAGE: three ways. On a city page: the city left, the Forge's; else a film on, page 1; off, page 2. From the
        #  Forge's: into the city, by the film the same. Every cell by loadi -- each page knows its own)
        _ov = lambda prog_, n_, pc_: ["push " + str(pc_), f"store {PAGEC}", f"push {int(prog_)}", f"store {spec.OVL_SRC}",
                                      "push 0", f"store {spec.OVL_DST}", f"push PAGE_{n_}", f"store {spec.OVL_LEN}",
                                      "push 1", f"store {spec.OVL_GO}", "halt"]
        _cp_lines = [f"load {PAGEC}", "jz citypage_f",
                     f"push {int(CITYF)}", "loadi", "push 0", "eq", f"push {int(YCRU)}", "loadi", "or",
                     f"push {int(MSET)}", "loadi", "or", "jz citypage_s"] + _ov(MAIN_PROG, "MAIN", 0) + [
                     "citypage_s:", f"push {int(OLDF)}", "loadi", "jz citypage_w2",
                     f"push {PAGEC}", "loadi", "push 1", "eq", "jz citypage_go1", "jmp citypage_x",
                     "citypage_w2:", f"push {PAGEC}", "loadi", "push 2", "eq", "jz citypage_go2", "jmp citypage_x",
                     "citypage_f:",
                     *((f"load {int(HLD)}", "jz citypage_fh", "jmp citypage_x", "citypage_fh:") if HUDCARD else ()),   # (HUDCARD:
                     #  the boot's loader is the Forge's page's own -- the city's pages carry none of the card's part -- so
                     #  the city's page waits for the HUD)
                     f"load {int(CITYF)}", "jz citypage_x", f"load {int(YCRU)}", "jz citypage_f2", "jmp citypage_x",
                     "citypage_f2:", f"load {int(MSET)}", "jz citypage_go", "jmp citypage_x",
                     "citypage_go:", f"push {int(OLDF)}", "loadi", "jz citypage_go2",
                     "citypage_go1:"] + _ov(CITY_PROG, "CITY", 1) + ["citypage_go2:"] + (
                         ["push 600", f"store {CZ_CD}"] if FOGSWARM else []) + _ov(FIGHT_PROG, "FIGHT", 2) + [   # (waking: ten seconds before the streets send)
                     "citypage_x:"]
    _zi = p_main._out.index("zname_no:") + 1 if "zname_no:" in p_main._out else 0
    p_main._out[_zi:_zi] = _cp_lines
    # (CITYDRIFT, the player: "make the default film at start be the camera walk through of the city and make the city
    #  give replay of the highest rank moment like in the forg" -- the title on the city's page: its films the city's,
    #  played by the city's own code. The city's page keeps the title, its films and its menu; what it does not keep is
    #  a page of the menu's -- the Crucible's, the settings', the tutorial's -- nor the Crucible: for those, the Forge's)
    CITY_CONSTS = {PAGEC: 1, int(CITYF): 1, int(YCRU): 0, int(MSET): 0}
    FIGHT_CONSTS = {PAGEC: 2, int(CITYF): 1, int(YCRU): 0, int(MSET): 0, int(OLDF): 0, **({int(globals()[n_]): 0 for n_ in os.environ.get("ZETA_TRYC", "").split(",") if n_}), **({int(globals()[n_]): 1 for n_ in os.environ.get("ZETA_TRY1", "").split(",") if n_})} if FIGHTPAGE else None
    MAIN_CONSTS = {PAGEC: 0}
else:
    MAIN_CONSTS = None
_main_w, _intro_w, _pause_w = _imem(p_main, _lens, MAIN_CONSTS), _imem(q, _lens), _imem(pz, _lens)
if CITYPAGE:
    _city_w = _imem(p_main, _lens, CITY_CONSTS, keep=False)
    print(f"citypage: the Forge's page {len(_main_w)} words, the city's {len(_city_w)}")
    if FIGHTPAGE:
        _fight_w = _imem(p_main, _lens, FIGHT_CONSTS, keep=False)
        print(f"fightpage: the city's live play {len(_fight_w)} words")
    if os.environ.get("ZETA_PAGETRY"):                # (a measuring aid: other cuts of the same body)
        for nm_, cs_ in (("fight+nofilm", dict(FIGHT_CONSTS or {}, **{int(FLM): 0})),
                         ("city-fight", {PAGEC: 1, int(CITYF): 1, int(YCRU): 0, int(MSET): 0, int(OLDF): 0}),
                         ("city-fight-nofilm", {PAGEC: 1, int(CITYF): 1, int(YCRU): 0, int(MSET): 0, int(OLDF): 0, int(FLM): 0}),
                         ("city+title", {PAGEC: 1, int(CITYF): 1, int(YCRU): 0, int(MSET): 0}),
                         ("city+title+menus", {PAGEC: 1, int(CITYF): 1, int(YCRU): 0}),
                         ("forge-fight", {PAGEC: 0, int(CITYF): 0, int(YCRU): 0, int(MSET): 0, int(OLDF): 0, int(FLM): 0})):
            try:
                print(f"pagetry {nm_}: {len(_imem(p_main, _lens, cs_, keep=False))} words")
            except Exception as e_:
                print(f"pagetry {nm_}: over ({e_})")
if PALACE and os.environ.get("TND_KEEPDEAD") != "1":
    # L1: no program of the palace names the word the dead names share (so none of them is read or written)
    import re as _re0
    _nothing = int(PALACE_NOTHING[0])
    for _g0 in (p_main, pz):                 # (not the intro's: the palace has no flight -- P101 -- and each of these
        _sw0 = [_g0._named_body[_i0 - 1] for _i0, _ln0 in enumerate(_g0._named_body)   # pages in only the other)
                if _ln0 == f"store {spec.OVL_SRC}"]
        assert _sw0 == ([f"push {int(ZN_PROG)}"] if ZNAME and _g0 is p_main else []) \
            + ([f"push {int(FIGHT_PROG)}"] if FIGHTPAGE and _g0 is pz else []) \
            + ([f"push {int(CITY_PROG)}"] if CITYPAGE else []) \
            + ([f"push {int(FIGHT_PROG)}"] if FIGHTPAGE and _g0 is p_main else []) \
            + [f"push {int(MAIN_PROG if _g0 is pz else PAUSE_PROG)}"], _sw0
        for _i0, _ln0 in enumerate(_g0._named_body):
            assert _nothing not in map(int, _re0.findall(r"(?<![\w])\d+(?![\w])", _ln0.split(";")[0])), \
                f"palace_nothing ({_nothing}) is named: {_ln0!r} in {_g0._named_body[max(0, _i0 - 12):_i0 + 6]}"
    assert PALACE_DEAD - set(PALACE_GONE) <= {"music_notes"}, sorted(PALACE_DEAD - set(PALACE_GONE))   # (the record's build has no notes)
    print(f"L1: {len(PALACE_GONE)} names the palace cannot read, {sum(PALACE_GONE.values())} words, not placed")
_lens = {"MAIN": len(_main_w), "INTRO": len(_intro_w), "PAUSE": len(_pause_w), "CITY": len(_city_w) if CITYPAGE else 0,
         **({"FIGHT": len(_fight_w)} if FIGHTPAGE else {})}
_again = _imem(p_main, _lens, MAIN_CONSTS), _imem(q, _lens), _imem(pz, _lens)
assert [len(w) for w in _again] == [len(_main_w), len(_intro_w), len(_pause_w)]
_main_w, _intro_w, _pause_w = _again
if CITYPAGE:
    _c2 = _imem(p_main, _lens, CITY_CONSTS, keep=False)
    assert len(_c2) == len(_city_w)
    _city_w = _c2
    if FIGHTPAGE:
        _f2 = _imem(p_main, _lens, FIGHT_CONSTS, keep=False)
        assert len(_f2) == len(_fight_w)
        _fight_w = _f2
if os.environ.get("TND_LIST"):          # (a debugging aid: each program's ZOL)
    for nm, g in (("main", p_main), ("intro", q), ("pause", pz)):
        (OUT.parent / f"tnd-{nm}.lst").write_text("\n".join(g.lines()) + "\n")
cart_tables = {**({} if NO_INTRO else {int(INTRO_PROG): _intro_w}), int(MAIN_PROG): _main_w, int(PAUSE_PROG): _pause_w,
               **({int(CITY_PROG): _city_w} if CITYPAGE else {}),
               **({int(FIGHT_PROG): _fight_w} if FIGHTPAGE else {}),
               int(END_MAIN): cart.borrowed("end")[1],
               int(FRONT_MAIN): cart.borrowed("front")[1]}
# (the oldest core the cart runs on, when its pages in the cart need more than its IMEM shows -- zeta/needs.py reads
#  IMEM and this; staging a card refuses an older core in words)
from zeta import needs as _zneeds
_zn_all = max(_zneeds.of_words(w_)[0] for w_ in (_intro_w, _main_w, _pause_w) + ((_city_w,) if CITYPAGE else ())
              + ((_fight_w,) if FIGHTPAGE else ()))
if _zn_all > _zneeds.of_words(_main_w)[0]:
    cart.const("ZETA_NEEDS", _zn_all)
if os.environ.get("ZETA_CRAMLIST"):              # (a debugging aid: what fills the CRAM, by name, largest first)
    import collections as _col
    _cu = _col.Counter()
    for sym_, res_ in cart._cram:
        _cu[_re0.sub(r"\d+", "#", sym_.name) if "_re0" in globals() else sym_.name] += len(res_.words())
    for n_, w_ in _cu.most_common(40):
        print(f"cram: {w_:9d} {n_}")
for sym, res in cart._cram:
    if int(sym) in cart_tables:
        w = cart_tables[int(sym)]
        assert len(w) <= len(res._w), f"{sym.name}: {len(w)} words in an image of {len(res._w)}"
        res._w[:len(w)] = [spec.s32(int(v)) & spec.WORD_MASK for v in w]
for k, v in (("INTRO_PROG", INTRO_PROG), ("MAIN_PROG", MAIN_PROG), ("INTRO_LEN", INTRO_LEN),
             ("PAUSE_PROG", PAUSE_PROG), *((("P_CUR", P_CUR),) if PALACE else ()),
             ("BORROW_FRONT", FRONT_LO), ("BORROW_FRONT_N", B_FRONT),
             ("BORROW_END", END_LO), ("BORROW_END_N", B_END),
             ("POSE_WALK", base["walk"]), ("POSE_LAND", base["land"]),
             ("DREST", DREST), ("PK_TOP", PK_TOP), ("CAM_TURN", CAM_TURN),
             ("PAGE", PAGE), ("DL_LEASE", DL_LEASE), ("CITY_OXA", OXA), ("CITY_OYA", OYA), ("AR_W", AR_W),
             ("CITY_TILE", int(TILE))):
    cart.const(k, int(v))                       # (for the gates: games/tnd/tests/test_tnd.py)
if CITYLOCKS:                                    # (for the measures: swarm/citylocks)
    for k, v in (("CZ_OWN_AT", CZ_OWN), ("KEYS_AT", KEYS), ("LDW_AT", LDW), ("CITY_PX0", PX0), ("CITY_PY0", PY0)):
        cart.const(k, int(v))
if CITYSAVE:
    for k, v in (("SVF_AT", SVF), ("REC_AT", REC), *((f"SV_NODE_{i_}", n_) for i_, n_ in enumerate(SV_NODES))):
        cart.const(k, int(v))
for k, v in (_lens or {}).items():               # (P57: the lab's page swaps, by length)
    cart.const(f"PAGE_{k}", int(v))
if FILM:
    # P113: THE TWO IMAGES of [FILM_LO, the mirror): this build's boot (the title's clock at nothing, so the press
    # that ended the stretch is the title's), and his stretch's state -- every symbol of his build's laid over it by
    # name, as much of it as this build's has room for
    _img = [0] * FILM_N
    _mine = {}
    for sym_, res_ in cart._data:
        a_ = int(sym_)
        if FILM_LO <= a_ < FILM_HI:
            w_ = res_.words()
            _img[a_ - FILM_LO:a_ - FILM_LO + len(w_)] = w_
            _mine.setdefault(sym_.name, (a_, len(w_)))
    _boot = list(_img)
    _boot[int(TT) - FILM_LO] = 0
    _off, _val, _bt = _film["offsets"], _film["values"], _film["boot"]
    for i_, n_ in enumerate(_film["names"]):                          # (only what play changed: a word at its boot
        if NOFOES and __import__("re").fullmatch(r"e\d+_st", str(n_)): continue   # (nobody in his film either)
        if str(n_) in _mine:                                           #  value may be an address in HIS build's layout)
            a_, ln_ = _mine[str(n_)]
            for j_ in range(min(ln_, int(_off[i_ + 1] - _off[i_]))):
                if _val[_off[i_] + j_] != _bt[_off[i_] + j_]:
                    _img[a_ - FILM_LO + j_] = int(_val[_off[i_] + j_])
    _FILM_T._w, _BOOT_T._w = _img[:FILM_N], _boot[:FILM_N]
# ASCENSION A3: THE BOOT IS THE PAGE. The cart's own program -- what runs from power-on until the first page swap,
# which in the palace is most of a session (the pause is the only swap) -- was the main program's RAW text,
# neither fused (isa2) nor cut to what is reached (reach): 31,535 words against the page's 27,599, and it was the
# raw one that IMEM's 32,768 bounded ("cart is 32,769 words"). The page is the same program by construction --
# every session that pauses already runs it after the first pause -- so the cart boots it. (games/tnd/docs/TND-ASCENSION.md
# 2.1: "replace the unpruned main executable as the initial boot image".)
p_main._out = list(p_main._paged_body)
if ZNAME:
    # THE NAME'S PAGE: gen_face.py's own program from its clock on, FACE_SHORT's way through it -- the same arithmetic
    # in the same order, on the film's frame (REG_FRAME - 1: the game's first frame paged it in), its cells at ZN_LO
    _zb = dict(cart._boot)                                   # (the cart's boot image, where the name must put it back)
    for sym_, res_ in cart._data:
        a_ = int(sym_)
        for i_, v_ in enumerate(res_.words()):
            _zb.setdefault(a_ + i_, spec.s32(int(v_)) & spec.WORD_MASK)
    zbv = lambda a_: _zb.get(int(a_), 0)
    _ZN_KEEP_T._w = [zbv(ZN_LO + i_) for i_ in range(ZN_N)]
    _ZN_DLK_T._w = [zbv(spec.DL_BASE + i_) for i_ in range(ZN_DLN)]
    zn = Program(cart)
    Z = {k_: ZN_LO + v_ for k_, v_ in ZN_AT.items()}
    fr, tmp, tmp2, tw_c, rd_c, rf = (Z[k_] for k_ in ("fr", "tmp", "tmp2", "tw", "rd", "rf"))
    TL = ZF.T_LAUNCH - ZF.OFF                                # (the face's handoff frame, on the film's own count)
    zn.load(spec.REG_FRAME).push(1).emit("sub").store(rf)
    # the handoff, two frames, black: the pool's words back; then the display list's, the registers, and the game
    zn.push(TL - 1).load(rf).emit("lt", "jz zn_film")
    zn.set(spec.DL_BASE, 0).set(spec.OL_BASE, 0).set(spec.CO_BASE, 1)
    zn.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x000000, 16)
    for ch_ in range(4):
        zn.set(spec.AU_BASE + 2 * ch_ + 1, 0)
    zn.load(rf).push(TL).emit("eq", "jz zn_h2")
    zn.set(spec.DMA_SRC, int(ZN_DLK)).set(spec.DMA_DST, spec.DL_BASE).set(spec.DMA_LEN, ZN_DLN).set(spec.DMA_GO, 1)
    zn.emit("halt")
    zn.mark("zn_h2")
    zn.load(rf).push(TL + 1).emit("eq", "jz zn_h3")
    # (the pool's words LAST: this frame still writes the film's own cells before the mover runs)
    zn.set(spec.DMA_SRC, int(ZN_KEEP)).set(spec.DMA_DST, ZN_LO).set(spec.DMA_LEN, ZN_N).set(spec.DMA_GO, 1)
    ZN_REGS = sorted({spec.GRADE_SRC, spec.BG_SRC, spec.CAM_X, spec.CAM_Y, spec.CAM_Z, spec.CAM_YAW, spec.CAM_PITCH,
                      spec.CAM_ROLL, spec.FOG_RGB, spec.FOG_NEAR, spec.FOG_SHIFT, spec.OL_BASE, spec.OLX_PTR,
                      spec.WAV_SRC, *range(spec.OL_BASE + 1, spec.OL_BASE + 1 + spec.OL_STRIDE),
                      *range(spec.CO_BASE, spec.CO_BASE + 1 + spec.CO_STRIDE),
                      *range(spec.AU_BASE, spec.AU_BASE + 2 * spec.AU_CHANNELS)} - {spec.DL_BASE})
    for a_ in ZN_REGS:
        zn.push32(zbv(a_)).store(a_)
    zn.set(spec.AU_RESET, 1)                                 # (the game's synth starts cold, as the shelf's did)
    zn.set(spec.OVL_SRC, int(MAIN_PROG)).set(spec.OVL_DST, 0).set(spec.OVL_LEN, len(_main_w)).set(spec.OVL_GO, 1)
    zn.mark("zn_h3")
    zn.emit("halt")
    zn.mark("zn_film")
    zn.set(spec.CO_BASE, 0).set(spec.OLX_PTR, 0)             # (the face's boot: no compositor, the short list)

    def cap_hi(cell, x):
        q_ = zn.label("chi"); zn.push(x).load(cell).emit("lt", f"jz {q_}"); zn.push(x).store(cell); zn.mark(q_)

    def cap_lo(cell, x):
        q_ = zn.label("clo"); zn.load(cell).push(x).emit("lt", f"jz {q_}"); zn.push(x).store(cell); zn.mark(q_)

    def after(T, label):
        zn.push(T - 1).load(fr).emit("lt", f"jz {label}")

    def before(T, label):
        zn.load(fr).push(T).emit("lt", f"jz {label}")

    def seg(addr, T0, N):
        zn.load(fr).push(T0).emit("sub").store(tmp2)
        cap_lo(tmp2, 0)
        cap_hi(tmp2, N - 1)
        zn.load(tmp2).push(int(addr)).emit("add", "loadi")
    zn.load(rf).push(ZF.OFF).emit("add").store(fr)
    cap_hi(fr, ZF.T_END)
    # ---- the grade (gen_face.py's, SHORT) ----
    after(ZF.T_ZETA - 6, "zn_gs")
    zn.set(spec.GRADE_SRC, Z["thresh"])
    zn.emit("jmp zn_gd")
    zn.mark("zn_gs")
    zn.load(fr).push(8).emit("sub").store(tmp)
    cap_lo(tmp, 0)
    zn.load(tmp).push(5).emit("mul").emit("shr 4").store(tmp)
    cap_hi(tmp, 32)
    zn.push(16 + ZF.T_LAND).load(fr).emit("sub").push(2).emit("mul").store(tw_c)
    cap_lo(tw_c, 0)
    cap_hi(tw_c, 32)
    before(ZF.T_LAND, "zn_nospike")
    zn.push(0).store(tw_c)
    zn.mark("zn_nospike")
    zn.load(fr).push(ZF.T_FLASH + 8).emit("sub").store(tmp2)
    cap_lo(tmp2, 0)
    zn.load(tmp2).push(11).emit("mul").emit("shr 4").store(tmp2)
    cap_lo(tmp2, 0)
    cap_hi(tmp2, 32)
    zn.load(tw_c).load(tmp2).emit("lt", "jz zn_twmax")
    zn.load(tmp2).store(tw_c)
    zn.mark("zn_twmax")
    zn.push(0).store(rd_c)                                   # (no red: the wash is white from black)
    zn.load(rd_c).push(7).emit("mul").store(tmp2)
    cap_hi(tmp2, 224)
    zn.push(255).load(tmp2).emit("sub").store(rd_c)
    for i2, ident in enumerate((i_ << 3) | (i_ >> 2) for i_ in range(spec.GRADE_WORDS)):
        g_ = Z["grade"] + i2
        zn.load(tmp).push(ident).emit("mul").emit("shr 5").store(g_)
        zn.push(255).load(g_).emit("sub")
        zn.load(tw_c).emit("mul").emit("shr 5")
        zn.load(g_).emit("add").store(g_)
        zn.load(g_).load(rd_c).emit("mul").emit("shr 8").store(tmp2)
        zn.load(g_).emit("shl 16")
        zn.load(tmp2).emit("shl 8").emit("or")
        zn.load(tmp2).emit("or").store(g_)
    zn.set(spec.GRADE_SRC, Z["grade"])
    zn.mark("zn_gd")
    zn.push(TL - ZF.FADE_N - 1).load(rf).emit("lt", "jz zn_nofade")   # (the fade to black before the handoff)
    zn.load(rf).push(TL - ZF.FADE_N).emit("sub").store(tmp)
    zn.push(0)
    for k_ in range(1, 8):
        zn.push(k_ * ZF.FADE_N // 8 - 1).load(tmp).emit("lt").emit("add")
    zn.store(tmp2)
    zn.load(tmp2).push(32).emit("mul").push(Z["fade"]).emit("add").store(spec.GRADE_SRC)
    zn.mark("zn_nofade")
    zn.set(spec.BG_SRC, 0)
    # ---- the logo camera (gen_face's tables from T_WHITE on: nothing is drawn before the A) ----
    zn.set(spec.CAM_X, 0).set(spec.CAM_Y, int(1.10 * ONE)).set(spec.CAM_Z, int(-1.70 * ONE))
    zn.set(spec.CAM_YAW, 0).set(spec.CAM_PITCH, 0).set(spec.CAM_ROLL, 0)
    TR = spec.OL_BASE + 1
    zn.set(spec.OL_BASE, 1)
    for k_ in range(6):
        zn.set(TR + k_, spec.OBJ_CULL if k_ == 5 else 0)
    zn.set(spec.FOG_RGB, 0x02030A).set(spec.FOG_NEAR, 3100).set(spec.FOG_SHIFT, 6)
    # ---- ZETA ----
    zn.set(spec.DL_BASE, 0)
    after(ZF.T_ZETA, "zn_nozeta")
    zn.push(1)
    zn.push(ZF.T_ZETA + ZF.T_STEP - 1).load(fr).emit("lt").emit("add")
    zn.push(ZF.T_ZETA + 2 * ZF.T_STEP - 1).load(fr).emit("lt").emit("add")
    zn.store(tmp)
    zn.load(tmp).push(6).emit("mul").store(spec.DL_BASE)
    at_ = spec.DL_BASE + 1
    for gi, strokes in enumerate(ZF.GLYPHS):
        ox = 77 + gi * 46
        for corners in strokes:
            c_ = [(ox + x_ * 2, 128 + y_ * 2) for (x_, y_) in corners]
            for tri in ((c_[0], c_[1], c_[2]), (c_[0], c_[2], c_[3])):
                for k2, (vx, vy) in enumerate(tri):
                    zn.set(at_ + 2 * k2, vx)
                    zn.set(at_ + 2 * k2 + 1, vy)
                zn.set(at_ + 6, ZF.INK)
                at_ += spec.DL_STRIDE
    assert at_ == spec.DL_BASE + ZN_DLN
    zn.mark("zn_nozeta")
    after(ZF.T_ZETA + 3 * ZF.T_STEP, "zn_noatri")
    zn.set(TR, Z["atri"])
    zn.set(TR + 1, int(2.715 * ONE)).set(TR + 2, int(1.10 * ONE)).set(TR + 3, int(8.30 * ONE))
    zn.set(TR + 5, spec.OBJ_CULL)
    seg(Z["aspin"], ZF.T_ZETA + 3 * ZF.T_STEP, ZF.ASP_N)
    zn.store(TR + 4)
    zn.mark("zn_noatri")
    # ---- the score (gen_face's, every part its clock still reaches from OFF on) ----
    A_ = spec.AU_BASE
    hz = ZF.hz
    for ch_ in range(4):
        zn.set(A_ + 2 * ch_ + 1, 0)
    zn.set(spec.WAV_SRC, Z["bell"])
    for nm_, (t0_, t1_) in (("strike", (ZF.T_LAND, ZF.T_ZETA)),):
        after(t0_, f"zn_s_{nm_}"); before(t1_, f"zn_s_{nm_}")
        zn.set(A_ + 1, 0).set(A_ + 3, 0).set(A_ + 5, 0)
        zn.mark(f"zn_s_{nm_}")
    after(ZF.T_DISS, "zn_s_wire"); before(ZF.T_FLASH, "zn_s_wire")
    zn.push(hz(1296.0)).store(A_ + 2)
    zn.set(A_ + 3, (2 & 15) | (1 << 4))
    zn.load(fr).emit("shr 3").push(1).emit("and").push(2).emit("add").store(tmp)
    zn.load(tmp).store(A_ + 5)
    zn.push(hz(54.0)).store(A_ + 4)
    zn.mark("zn_s_wire")
    after(ZF.T_TURN, "zn_s_whip"); before(ZF.T_PAN + 20, "zn_s_whip")
    zn.set(A_ + 6, hz(400.0))
    zn.load(fr).push(ZF.T_TURN).emit("sub").emit("shr 1").store(tmp)
    cap_hi(tmp, 11)
    zn.load(tmp).store(A_ + 7)
    zn.mark("zn_s_whip")
    after(ZF.T_PAN + 20, "zn_s_hold"); before(ZF.T_FLASH, "zn_s_hold")
    for ch_ in range(4):
        zn.set(A_ + 2 * ch_ + 1, 0)
    zn.mark("zn_s_hold")
    after(ZF.T_FLASH + 30, "zn_s_gap"); before(ZF.T_ZETA, "zn_s_gap")
    for ch_ in range(4):
        zn.set(A_ + 2 * ch_ + 1, 0)
    zn.mark("zn_s_gap")
    for gi, f0 in enumerate(ZF.NOTES):
        after(ZF.T_ZETA + gi * ZF.T_STEP, f"zn_s_g{gi}")
        vol, duty, wave = ((5, 0, False), (4, 1, False), (4, 0, False), (7, 0, True))[gi]
        zn.push(hz(f0)).store(A_ + 2 * gi)
        zn.push(ZF.T_END).load(fr).emit("sub").emit("shr 3").store(tmp)
        cap_hi(tmp, vol)
        zn.load(tmp)
        extra = (duty << 4) | (spec.AU_WAVE if wave else 0)
        if extra:
            zn.push(extra).emit("or")
        zn.store(A_ + 2 * gi + 1)
        zn.mark(f"zn_s_g{gi}")
    if ZNLOAD:                                   # (the boot's loader, its frames under the film: the same words, no paint)
        assert HUDPL and HUDPACK and FILM_LO == cart._lo and ZN_LO > FILM_LO + 2 * spec.DMA_MAX + 4
        assert ZN_LO + ZN_N <= FILM_HI and not (int(HLD) >= ZN_LO and int(HLD) < ZN_LO + ZN_N)
        if HUDCARD:                              # (the card's three counts lie in the state's region and boot as the game's
            zn.load(rf).push(4).emit("lt", "jz zn_hk")   # own cells: nothing, in the film's first frames)
            zn.set(HUD_K, 0).set(HUD_LAND, 0).set(HUD_PEND, 0).set(HUD_RP, FILM_LO + spec.DMA_MAX).set(HUD_WB, 0)
            zn.mark("zn_hk")
        zn.emit("jmp zn_hud")
        zn.mark("zn_halt")
        zn.emit("halt")
        zn.mark("zn_hud")
        if CITYBOX:
            # CITYBOX'S MAP, PAINTED: a frame to bring the streets in, 64 to paint the city at eight pixels a node (a row
            # of nodes a frame, out to the far memory by the mover), 16 to paint it at four (four rows a frame); the
            # HUD's runs wait for it. A node: its street three pixels wide through its middle, an arm to each side it
            # opens to, the rest the block's dark; a plaza's whole square its street's ink -- an open place, not a mark.
            assert CITYBOX and CITYLOOK and CITY2.size == 64
            OUT_, IN_ = FILM_LO, FILM_LO + spec.DMA_MAX
            M_ = {k_: Z["mp"] + i_ for i_, k_ in enumerate(("mp", "my", "mx", "cw", "bw", "cp", "bp", "pe", "a", "b", "bb",
                                                             "sc", "vc", "vn", "vw", "ve", "vs", "j", "pl"))}
            LIT_, FLD_ = Z["mlit"], Z["mfld"]
            _pr = PARTS_RUNS if PARTS else 0     # (TND_PARTS: after the map, his parts and poses out to the far memory, a run a frame)
            zn.load(M_["mp"]).push(81 + _pr).emit("lt", "jz zn_mp_done")
            zn.load(M_["mp"]).emit("jz zn_mp_in")
            zn.load(M_["mp"]).push(65).emit("lt", "jz zn_mp_ov")

            def _row(tag_, px_, stride_, field_):
                """paint node row M_['my'] into OUT_ from M_['a']: px_ pixels a node"""
                zn.load(M_["my"]).emit("shl 4").push(IN_).emit("add", "dup").store(M_["cp"]).push(16).emit("sub").store(M_["bp"])
                zn.set(M_["pe"], 0).set(M_["mx"], 0)
                zn.mark(f"{tag_}_x")
                zn.load(M_["mx"]).push(3).emit("and", f"jz {tag_}_ld", f"jmp {tag_}_sh")
                zn.mark(f"{tag_}_ld")
                zn.load(M_["cp"]).emit("loadi").store(M_["cw"]).addi(M_["cp"], 1)
                zn.set(M_["bw"], 0).load(M_["my"]).emit(f"jz {tag_}_nb")
                zn.load(M_["bp"]).emit("loadi").store(M_["bw"])
                zn.mark(f"{tag_}_nb")
                zn.addi(M_["bp"], 1)
                zn.mark(f"{tag_}_sh")
                zn.load(M_["cw"]).push(255).emit("and").store(M_["b"]).load(M_["cw"]).emit("shr 8").store(M_["cw"])
                zn.load(M_["bw"]).push(255).emit("and").store(M_["bb"]).load(M_["bw"]).emit("shr 8").store(M_["bw"])
                zn.load(M_["b"]).emit("shr 2").push(7).emit("and").push(LIT_).emit("add", "loadi").store(M_["sc"])
                zn.load(M_["b"]).emit("shr 5").push(1).emit("and").store(M_["pl"])
                if field_:
                    zn.load(M_["b"]).emit("shr 2").push(7).emit("and").push(FLD_).emit("add", "loadi").store(M_["vc"])
                else:
                    zn.push(CZ_MBG).store(M_["vc"])
                for v_, src_ in (("vn", lambda: zn.load(M_["b"]).push(1).emit("and")),
                                 ("ve", lambda: zn.load(M_["b"]).emit("shr 1").push(1).emit("and")),
                                 ("vs", lambda: zn.load(M_["bb"]).push(1).emit("and")),
                                 ("vw", lambda: zn.load(M_["pe"]))):
                    src_()
                    zn.load(M_["pl"]).emit("or", f"jz {tag_}_{v_}0")
                    zn.load(M_["sc"]).store(M_[v_]).emit(f"jmp {tag_}_{v_}1")
                    zn.mark(f"{tag_}_{v_}0")
                    zn.load(M_["vc"]).store(M_[v_])
                    zn.mark(f"{tag_}_{v_}1")
                zn.load(M_["pl"]).emit(f"jz {tag_}_np")
                zn.load(M_["sc"]).store(M_["vc"])
                zn.mark(f"{tag_}_np")
                zn.load(M_["b"]).emit("shr 1").push(1).emit("and").store(M_["pe"])
                if px_ == 8:
                    lo_, mid_, hi_ = range(0, 3), range(3, 6), range(6, 8)
                else:
                    lo_, mid_, hi_ = range(0, 1), range(1, 3), range(3, 4)
                for r_ in range(px_):
                    for c_ in range(px_):
                        if r_ in lo_:
                            v_ = "vn" if c_ in mid_ else "vc"
                        elif r_ in mid_:
                            v_ = "vw" if c_ in lo_ else ("sc" if c_ in mid_ else "ve")
                        else:
                            v_ = "vs" if c_ in mid_ else "vc"
                        zn.load(M_[v_]).load(M_["a"])
                        if r_ * stride_ + c_:
                            zn.push(r_ * stride_ + c_).emit("add")
                        zn.emit("storei")
                zn.addi(M_["a"], px_).addi(M_["mx"], 1)
                zn.load(M_["mx"]).push(64).emit("lt", f"jz {tag_}_e", f"jmp {tag_}_x")
                zn.mark(f"{tag_}_e")
            # (the eight-pixel city: node row 63 - (mp - 1), at the image's row 8 (mp - 1))
            zn.push(64).load(M_["mp"]).emit("sub").store(M_["my"]).set(M_["a"], OUT_)
            _row("zn_mpa", 8, 512, False)
            zn.load(M_["mp"]).push(1).emit("sub", "shl 12").push32(CZ_MAPFAR).emit("add").store(spec.FAR_ADDR)
            zn.set(spec.FAR_DMEM, OUT_).set(spec.FAR_LEN, spec.DMA_MAX).set(spec.FAR_GO, spec.FAR_STORE)
            zn.addi(M_["mp"], 1).emit("jmp zn_halt")
            zn.mark("zn_mp_ov")
            if PARTS:
                zn.load(M_["mp"]).push(81).emit("lt", "jz zn_mp_pt")
            # (the four-pixel city: four node rows a frame, 63 - 4k - j, k = mp - 65)
            zn.set(M_["j"], 0)
            zn.mark("zn_mpo_j")
            zn.push(63 + 4 * 65).load(M_["mp"]).emit("shl 2").emit("sub").load(M_["j"]).emit("sub").store(M_["my"])
            zn.load(M_["j"]).emit("shl 10").push(OUT_).emit("add").store(M_["a"])
            _row("zn_mpo", 4, 256, True)
            zn.addi(M_["j"], 1).load(M_["j"]).push(4).emit("lt", "jz zn_mpo_end", "jmp zn_mpo_j")
            zn.mark("zn_mpo_end")
            zn.load(M_["mp"]).push(65).emit("sub", "shl 12").push32(CZ_OVFAR).emit("add").store(spec.FAR_ADDR)
            zn.set(spec.FAR_DMEM, OUT_).set(spec.FAR_LEN, spec.DMA_MAX).set(spec.FAR_GO, spec.FAR_STORE)
            zn.addi(M_["mp"], 1).emit("jmp zn_halt")
            if PARTS:
                zn.mark("zn_mp_pt")
                zn.load(M_["mp"]).push(81).emit("sub", "shl 12", "dup").push32(int(PARTS_CRAM)).emit("add").store(spec.DMA_SRC)
                zn.push32(HIMPARTS.far0).emit("add").store(spec.FAR_ADDR)
                zn.set(spec.DMA_DST, OUT_).set(spec.DMA_LEN, spec.DMA_MAX).set(spec.DMA_GO, 1)
                zn.set(spec.FAR_DMEM, OUT_).set(spec.FAR_LEN, spec.DMA_MAX).set(spec.FAR_GO, spec.FAR_STORE)
                zn.addi(M_["mp"], 1).emit("jmp zn_halt")
            zn.mark("zn_mp_in")                      # (the streets in, from the cart)
            zn.set(spec.DMA_SRC, int(CZ_MAPC)).set(spec.DMA_DST, IN_).set(spec.DMA_LEN, 1024).set(spec.DMA_GO, 1)
            zn.set(M_["mp"], 1).emit("jmp zn_halt")
            zn.mark("zn_mp_done")
        _hud_step(zn, "zn_halt", paint=False)
    zn.emit("halt")
    _znw = _imem(zn)
    assert len(_znw) <= ZN_PAGE, f"the name's page: {len(_znw)} words"
    _ZN_PROG_T._w = [spec.s32(int(v)) & spec.WORD_MASK for v in _znw] + [0] * (ZN_PAGE - len(_znw))
    print(f"zname: the name's page {len(_znw)} words; the film {TL} frames, the game from its {TL + 3}th")
if TUNEPAUSE:
    _kread = [k_[0] for k_ in KNOBS if f"load {int(KN) + [kk_[0] for kk_ in KNOBS].index(k_[0])}" in p_main._paged_body]
    print("knobs the palace reads:", _kread)
if os.environ.get("TND_DUMP_PAGE"):                 # (a look at where the pages' words go: the bodies, by line)
    with open(os.environ["TND_DUMP_PAGE"], "w") as f_:
        f_.write("\n".join(p_main._paged_body) + "\n")
    for g_, n_ in ((q, "intro"), (pz, "pause")):
        with open(os.environ["TND_DUMP_PAGE"] + "." + n_, "w") as f_:
            f_.write("\n".join(g_.lines()) + "\n")
if os.environ.get("ZETA_CRAMFREE"):            # (a measuring aid: the cart's memory left, and its biggest things)
    _used = 1 + sum(len(r_.words()) for _, r_ in cart._cram)
    print(f"cramfree: {spec.CRAM_WORDS - _used} words of {spec.CRAM_WORDS}; biggest",
          sorted(((len(r_.words()), str(n_)) for n_, r_ in cart._cram), reverse=True)[:12])
out = cart.write(OUT)
print(cart.report())
if os.environ.get("TND_POSEDUMP"):
    for n_, T_ in TIER.items():
        if "far" in T_ and n_ + "_far" in _PD:
            _PD[n_ + "_far"]["bank"] = T_["far"]["bank"]
            if "form" in T_["far"]:
                _PD[n_ + "_far_form"]["bank"] = T_["far"]["form"]["bank"]
    np.savez_compressed(os.environ["TND_POSEDUMP"], **{f"{n_}.{k_}": v_ for n_, d_ in _PD.items() for k_, v_ in d_.items()})
    print("pose dump:", os.environ["TND_POSEDUMP"], sorted(_PD))
if os.environ.get("TND_CRAMLIST") == "1":          # (where the pose memory goes: the largest things in it)
    _cl = sorted(((len(r_.words()), str(n_)) for n_, r_ in cart._cram), reverse=True)
    print("cram list:", sum(w_ for w_, _ in _cl), "words in", len(_cl), "things;", "; ".join(f"{n_} {w_}" for w_, n_ in _cl[:60]))
print(f"programs: the game {len(_main_w)} words, the intro {len(_intro_w)}, "
      f"the pause {len(_pause_w)}")
print(f"city: {CS}x{CS}, {len(KINDS)} pieces, {CITY_FACES} faces, "
      f"{len(PIECE_M)} meshes")
print(f"poses: {len(bank) // SPAN} x {SPAN} words = {len(bank)} words "
      f"of CRAM; bases {base}")
