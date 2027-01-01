# ---- P71: THE YARD'S FIGHT ------------------------------------------------------------------------------------
# The player, 2026-11-24: "i want a challenge, remember the enemies depending on which tier they are should be
# the difficulty, still meaty and modest health, the highest tier can essentially use my full kit. lower less
# of the kit". Each body, up and free: AWAKE (he came within seven and a half units, or struck it) it walks to its place at
# his side; in reach, its turn and two at most at once, it TELLS (it blinks, still closing) and throws a STRING
# -- its size's own, of its size's moves, each blow the move's own frames -- which lands if he is in the
# move's reach before it, on the ground, and not in a dodge's, a flip's or a roll's frames: the move's worth
# off his 140 by its size, and he reels. Struck, it loses its string. The sizes that have a dodge slip his
# swing as it starts, some of the time. The DOUBLE has the whole of it: every blow, and the dodge.
#   the horde    slow to it, a long tell: the haymaker
#   the common   jab, cross, the haymaker: strings of two and three
#   the elite    and the hooks and the uppercut; it dodges four swings in ten
#   the double   his kit; it dodges two in three; quick to tell, quick again
Y_FREE, Y_TELL, Y_BLOW, Y_DODGE = range(4)
YMOVE = {n_: i_ for i_, n_ in enumerate(PMN)}
Y_DODGE_MV = 9
# pace a frame; the tell's frames; the wait after a string; dodges of 256; its blows' weight; strings (kinds.py)
YARD_TIERS = {n_: (k_.pace, k_.tell, k_.wait, k_.dodge, k_.blow, [list(st_) for st_ in k_.strings])
              for n_, k_ in ((n2_, _kinds.KINDS[n2_]) for n2_ in _kinds.ORDER)}
# (P72, the player, the fight on glass: "remove gun, from them" -- the double's fourth string was the gun's,
# drawn from four units to twelve; nobody shoots him now)
Y_AGGRO2, Y_LEASH2 = int(7.5 ** 2 * ONE), int(24.0 ** 2 * ONE)     # (7.5: from where he begins, nobody is awake)
Y_REACH2 = int(1.7 ** 2 * ONE)
Y_SIDE, Y_DODGE_F, Y_DODGE_V = 1.35, 12, int(0.11 * ONE)
Y_LENS2 = int(1.6 ** 2 * ONE)                      # P73: nearer the lens than this a body is not drawn -- and does not begin
# a move's reach (squared) and its worth off his 140: jab, cross, the hooks, the haymaker, the uppercuts, the round
_yr = {"jab": 1.6, "cross": 1.7, "lead_hook": 1.5, "rear_hook": 1.5, "special": 2.0, "lead_uppercut": 1.4, "rear_uppercut": 1.4,
       "gun": 13.0, "gun_charged": 13.0}
_yd = {"jab": 5, "cross": 8, "lead_hook": 12, "rear_hook": 12, "special": 26, "lead_uppercut": 14, "rear_uppercut": 14, "gun": 10,
       "gun_charged": 10}
YR2 = cart.data(Table([int(_yr[m_] ** 2 * ONE) for m_ in PMN]), "yard_reach2")
YDM = cart.data(Table([_yd[m_] for m_ in PMN]), "yard_worth")
# FIT (the player, 2026-12-12, of the built demons' four faults -- reach, reactions, hit zones, the rank's pace -- "can you
# work on those four points next"). A BODY'S OWN MEASURES, taken from its body file where the cart is built:
#   REACH   a move lands as far as the body reaches in its clip (the furthest it is before itself, and 0.95 for the one it
#           strikes: his jab is 0.65 before him and lands at 1.6), not less than his move's of that name, 3.2 at the most
#   HEIGHT  its stance's height against a man's: where his fist or his round met it is judged on a man's scale (a
#           crawler's skull is its head, not its legs), and the spots he aims at stand at its own heights
# A row a body, one for the Devil's form, one for the title's film (his own numbers: it is played as it was played).
# TND_FIT=1.
FIT = PALACE and os.environ.get("TND_FIT") == "1"
if FIT:
    _fit_files = [TIER_FILE[next(n_ for n_, T_ in TIER.items() if T_ is e_["T"])] for e_ in ENEMY]
    _fit_kc = next((e_["k"] for e_ in ENEMY if "form" in e_["T"]), None)
    _fit_files.append(os.environ.get("TND_FORM_COMMON") if _fit_kc is not None else _fit_files[0])
    _man_h = float(np.load(ROOT / "build" / "tiers" / "clips_300.npz")["V_guard2"][0][:, 2].max())
    _fit_rf, _fit_zn, _fit_zs = [], [], []
    for f_ in _fit_files:
        z_ = np.load(ROOT / "build" / "tiers" / f"clips_{f_}.npz")
        rs_ = [max(_yr[m_], min(3.2, float(np.asarray(z_["V_" + m_])[:, :, 0].max()) + 0.95)) / _yr[m_]
               for m_ in PMN if ("V_" + m_) in z_.files and not m_.startswith("gun")]
        rf_ = float(np.mean(rs_)) if rs_ else 1.0                        # (its moves' reach against his, taken together)
        h_ = float(np.asarray(z_["V_guard2"][0])[:, 2].max()) / _man_h
        rf_, h_ = (1.0 if abs(rf_ - 1) < 0.03 else rf_), (1.0 if abs(h_ - 1) < 0.05 else h_)
        _fit_rf.append(int(rf_ ** 2 * ONE)); _fit_zn.append(int(ONE / h_)); _fit_zs.append(int(h_ * ONE))
        print(f"fit: {f_}: its reach {rf_:.2f} of his move's, its height {h_:.2f} of a man's")
    # (the data memory has not a word free: the three are ROUTINES -- a row in, its number out -- in the program)
    _fit_tabs = {"reach": _fit_rf, "zn": _fit_zn, "zs": _fit_zs}

    def fit_val(g_, n_):
        """( row -- its number ), written out where it is asked (the pause's and the title's programs have not the fight's routines)"""
        lb_ = g_.label("fit" + n_)
        for r_, v_ in enumerate(_fit_tabs[n_]):
            if v_ != ONE:
                g_.emit("dup").push(r_).emit("eq", f"jz {lb_}_{r_}", "drop").push32(v_).emit(f"jmp {lb_}").mark(f"{lb_}_{r_}")
        g_.emit("drop").push32(ONE).mark(lb_)
        return g_

    FIT_P = int(_above("fit_pose", [0]))

    def fit_row(g_, k_):
        """( -- row ) the body's row of the FIT tables: k_ a cell or a number"""
        g_.push(k_) if type(k_) is int else g_.load(k_)
        if _fit_kc is not None and DEVIL:
            g_.emit("dup").push(_fit_kc).emit("eq").push(DEVIL_AT - 1).load(DVL + _fit_kc).emit("lt", "and").push(len(ENEMY) - _fit_kc).emit("mul", "add")
        if FILM:
            g_.load(OLDF).emit("push 0", "eq", "mul").load(OLDF).emit("push 0", "eq", "push 1", "xor").push(len(ENEMY) + 1).emit("mul", "add")
        return g_
Y_TIERS = list(YARD_TIERS)                     # (their order: the rows of what follows)
_scr = []
for t_ in Y_TIERS:                             # a string a word: its moves a nibble each, the low first; then 15s
    for st_ in YARD_TIERS[t_][5]:
        assert len(st_) <= 6
        _scr.append(sum(YMOVE[m_] << 4 * i_ for i_, m_ in enumerate(st_)) | (0xFFFFFFF >> 4 * len(st_) << 4 * len(st_)))
YSCR = cart.data(Table(_scr), "yard_strings")

def _ytier(e_):
    return next(n_ for n_, T_ in TIER.items() if T_ is e_["T"])

def _yclip(t_, m_):
    """where a move's clip begins in a size's bank (the double's is his own)"""
    m_ = "dodge_back" if m_ == "dodge" else m_
    return TIER[t_]["cb"].get(m_, 0)
_ycl = list(PMN) + ["dodge"] + list(REACTS) + list(FALLS)        # (a size's row: where each clip begins in its bank)
YCBW, Y_HI, Y_DN, Y_UP = len(_ycl), _ycl.index("hurt_hi"), _ycl.index("down"), _ycl.index("getup")
YCB = cart.data(Table([_yclip(t_, m_) for t_ in Y_TIERS for m_ in _ycl]), "yard_clip")
# P97: HOW IT WENT DOWN (0 thrown, as every fall was; 1 dropped; 2 folded; 3 cut down) and the frame of
# its fall that was the first; the columns of a size's row for each fall, for what it rises by (the two
# that end on its face rise off it), and for how it is struck (0 high, 1 low, 2 and 3 a hook's turn)
YFALL, YF0 = cart.var("yard_fall", len(ENEMY)), cart.var("yard_fall_from", len(ENEMY))
YFALLC = cart.data(Table([_ycl.index(c_) for c_ in ("down", "fall_drop", "fall_fold", "fall_cut")]), "yard_fall_clip")
YRISEC = cart.data(Table([_ycl.index(c_) for c_ in ("getup", "getup", "getup_prone", "getup_prone")]), "yard_rise_clip")
# (his lead hand is his left: its hook goes from his left to his right, and takes a head that faces him to
# ITS left -- hurt_hook_l; the rear hand's, the other way)
# (P98: 4 to 7, a round's: high or low, one side then the other)
YHURTC = cart.data(Table([_ycl.index(c_) for c_ in ("hurt_hi", "hurt_lo", "hurt_hook_l", "hurt_hook",
                                                    "shot_hi", "shot_hi_l", "shot_lo", "shot_lo_l")]), "yard_hurt_clip")
# P98: STRUCK WHERE IT LIES, it bucks -- six poses, by how it lies (on its back; on its face)
YJOLT = cart.var("yard_jolt", len(ENEMY))
YJOLTC = cart.data(Table([_ycl.index(c_) for c_ in ("jolt_back", "jolt_back", "jolt_prone", "jolt_prone")]), "yard_jolt_clip")
assert len(TIER["horde"]["cb"]) and all(len(np.load(ROOT / "build" / "tiers" / f"falls_{FAR_FILE}.npz")["V_" + c_]) == 6 for c_ in ("jolt_back", "jolt_prone"))
YSHP = cart.var("yard_shot_side")
# P98: HIS HEEL (below): a jab or a cross thrown over a body that lies before him is the stomp
YGND, YGNQ, YSX, YSZ = cart.var("yard_stomp"), cart.var("yard_stomp_ask"), cart.var("yard_stomp_x"), cart.var("yard_stomp_z")
STOMP_AT, STOMP_R, STOMP_WORTH = int(0.55 * ONE), int(0.9 * ONE), 2
YSR = cart.var("yard_floor_worth")
L_FLOOR, L_YLIFE = p.label("yardfloor"), p.label("yardlife")
# P99 (the player: "it would be good to have a death animation and spawn the enemy at its origin, that way
# we can tell the difference of when they are down or out"). OUT is not DOWN (below, at L_YLIFE): a body
# with nothing left goes DARK where it falls, has one last spasm, lies OUT_FOR frames and is then AT ITS
# MARK again, whole; a body only off its feet keeps its colour and gets up where it lies, as it did.
YOUT = cart.var("yard_out", len(ENEMY))
# P109 (the player: "When enemies are telegraphing their attacks, there they should use the color yellow and
# blink the more quickly as they get close to hitting"; "The player should have some involnerability frames
# during the dodges and jumps"): YTEL a body's tell, lit this frame (its mind writes it; nonzero is lit);
# IFR his frames still untouchable, and the evade's frames and his height a frame ago (to see one begin)
YTEL = cart.var("yard_tell", len(ENEMY))
YSPX, YSPZ = cart.var("palace_at_x"), cart.var("palace_at_z")     # P110: where a body is stood up
YRQ = cart.var("palace_new")                                       # P114: new pieces still to stand
# P115: THE COUNTER'S SILVER STING -- a body's frames still stung, and the burst's own silver
YSTT = cart.var("yard_stung", len(ENEMY))
SILVER_M = int(cart.data(tetra_mesh(0.30, (236, 240, 250)), "silver_m"))
STING_F, STING_WORTH = 24, 40
YGL = cart.var("yard_glide")                                       # P116: this step is the Tyrant's glide
# P116 (the player: "some more zombie is than others, tyrant is the head, and theres underlings and under the
# pawns"): THE RANKS IN THEIR SKIN -- the pawns pallid, ash and green; the underlings a little of it; the
# Tyrant his shadow
PAWN_TINT = spec.OBJ_OTINT | 21 << 27 | 24 << 22 | 17 << 17
UNDER_TINT = spec.OBJ_OTINT | 27 << 27 | 27 << 22 | 23 << 17
# P109: a body TELLING is cast yellow while its tell is lit (blue cut away: OTINT darkens, so a cast, as the flash)
TELL_TINT = spec.OBJ_CULL | spec.OBJ_OTINT | (31 << 27) | (29 << 22) | (3 << 17)
# P115 (the player: "yellow must be brighter like neon"): a body telling is OUTLINED too -- the outline is a colour of
# its own (EDGE_RGB), not a darkening, and it is neon yellow while a tell is lit; a body COUNTERED is silver, outlined
TELL_WORD = TELL_TINT | spec.OBJ_CART | spec.OBJ_EDGE
STING_WORD = spec.OBJ_CULL | spec.OBJ_OTINT | (27 << 27) | (28 << 22) | (31 << 17) | spec.OBJ_CART | spec.OBJ_EDGE
NEON_RGB, SILVER_RGB = 0xF4FF1C, 0xE8F0FF
# P112: THE RHYTHM -- the fight's clock (frames the world moved), when the last jab or round landed, the
# gap before it, how many have landed in tempo, of which kind (1 a jab, 2 a round); this one's kind and
# gap; the factor a way is paid by
RHC, RHT, RHG, RHN, RHK, RHX, RHD, YRF = (cart.var("yard_rhythm_" + k_) for k_ in (
    "clock", "at", "gap", "n", "kind", "this", "this_gap", "factor"))
IFR, IFE, IFY = cart.var("p_iframes"), cart.var("p_iframe_evf"), cart.var("p_iframe_py")
I_FR = 14
# DISMEMBER (the player, 2026-12-10, after GORE2: "dismemberment and sprays"): A RUPTURE THROWS THE BODY ITSELF. The
# horde's body (build/tiers/clips_190, its guard's first pose) is seventeen shells; they are cut into seven parts --
# head, right arm, left leg, left arm, right leg, chest, pelvis -- each a cart mesh of its own (CRAM), its torn end's
# two faces blood. The 3 / 5 / 7 pieces of a rupture are the parts in that order (which part rides the piece's turn
# word, bits 24 up); one at rest lies flat. Drawn in the pawns' skin. TND_DISMEMBER=1.
# SPRAY (the same): THE GORE BURST IS A SPRAY. The big flat red tetrahedron a blow of 2 or more drew where it landed is
# four baked stages of a dozen drops thrown on the way he faces, rising and falling, each stage two frames of the
# spark's count (in the fight's time under SLOWFX), drawn twice a little apart. TND_SPRAY=1.
# Both drawn only: but the bodies' minds read the glass (night-20261210.md) -- what they show moves when they come.
DISMEMBER = PALACE and os.environ.get("TND_DISMEMBER") == "1"
SPRAY = PALACE and os.environ.get("TND_SPRAY") == "1"
_above_or_data = (lambda n_, w_: _above(n_, w_)) if (FILM and HQ_NP == 3) else (lambda n_, w_: cart.data(Table(w_), n_))


def _cm_desc(name_, V_, F_, cols_):
    """a cart mesh of its own: zeta coordinates, faces, a colour a face -> its descriptor's five words (streams in CRAM)"""
    P_ = (np.round(np.asarray(V_) * ONE).astype(np.int64) + (1 << CM_SHIFT >> 1)) >> CM_SHIFT
    assert np.abs(P_).max() < 32768, name_
    c_ = np.asarray(cols_).astype(np.int64) >> 3
    vs_ = cart.cram(Table(_halves16(P_.reshape(-1))), name_ + "_v")
    fs_ = cart.cram(Table([a | b << 10 | c << 20 for a, b, c in F_]), name_ + "_f")
    cs_ = cart.cram(Table(_halves16((c_[:, 0] << 10) | (c_[:, 1] << 5) | c_[:, 2])), name_ + "_c")
    return [len(V_) | len(F_) << 16, int(vs_), int(fs_), int(cs_), CM_SHIFT]


# ROOMLIGHT (the player, 2026-12-10, of the proposals after the gore: "do the light table in gameplay". The machine's
# light table lights only lit meshes and lit plates; the palace's bodies and town are cart meshes, drawn flat. What a
# cart mesh takes is its OBJECT'S TINT, one word. A first cart darkened the room by his rank, lit it on every blow and
# flooded it crimson on a rupture; on the Pocket: "i like it but just when the gun fires. also could you smooth or
# blend the light effects with the fog and all that"; asked which stays: "Gun flash only, nothing else"): THE GUN
# LIGHTS THE ROOM. The room stands at RL_DIM of 31 the whole fight; a shot (the muzzle's own frames) lights it whole,
# and it falls back a level a frame. One light word a frame on every piece of the town and the plaza's floor, and
# THE FOG'S COLOUR BY THE SAME LEVEL -- the haze, the far walls and the sky (which is the fog's) move with the floor.
# The bodies and the seal keep their own light. Not under his title film. TND_ROOMLIGHT=1.
ROOMLIGHT = PALACE and os.environ.get("TND_ROOMLIGHT") == "1"
RL_DIM = int(os.environ.get("TND_RL_DIM", "20"))
RL_SLOW = int(os.environ.get("TND_RL_SLOW", "4"))
if ROOMLIGHT:
    RLG, RLW = (int(_above_or_data("roomlight_" + k_, [v_])) for k_, v_ in (("g", RL_DIM), ("w", 0)))
    if os.environ.get("TND_MAT", ""):
        MAT_CS = int(_above_or_data("mat_clear", [0]))      # (THE ROOM'S MATERIAL: the fog's colour while the clear's is made)
    RLB = int(_above_or_data("roomlight_b", [RL_DIM]))
if DISMEMBER:
    _pt = np.load(ROOT / "build" / "tiers" / f"clips_{FAR_FILE}.npz")
    _pV, _pS, _pF = np.asarray(_pt["V_guard2"][0], float), np.asarray(_pt["S_guard2"][0]), np.asarray(_pt["F"])
    _par = list(range(len(_pV)))

    def _pfind(a_):
        while _par[a_] != a_:
            _par[a_] = _par[_par[a_]]
            a_ = _par[a_]
        return a_
    for f_ in _pF:
        for i_ in f_[1:]:
            _par[_pfind(int(i_))] = _pfind(int(f_[0]))
    _proot = np.array([_pfind(i_) for i_ in range(len(_pV))])
    _shells = sorted(set(_proot.tolist()))
    # (GROWN: which part a shell is, is said by where it lies in the pawn's own standing body -- the husk is that
    #  body moved, its shells the same seventeen -- and the part is cut from the body the cart draws)
    _pV0 = (np.asarray(_pt["V_ref"][0], float) if "V_ref" in _pt.files      # (a built body says where its parts are in a man's stance)
            else np.asarray(np.load(ROOT / "build" / "tiers" / "clips_190.npz")["V_guard2"][0], float) if GROWN else _pV)
    assert len(_pV0) == len(_pV)
    _sc = {s_: _pV0[_proot == s_].mean(0) for s_ in _shells}            # (archive: x ahead, y left, z up)
    _top = max(_shells, key=lambda s_: _sc[s_][2])

    def _part_of(s_):
        x_, y_, z_ = _sc[s_]
        if s_ == _top:
            return 0
        if z_ < 0.65:
            return 2 if y_ > 0 else 4
        if z_ < 0.9:
            return 6
        if abs(y_) > 0.13:
            return 3 if y_ > 0 else 1
        return 5
    _pp = {s_: _part_of(s_) for s_ in _shells}
    if "V_ref" in _pt.files:                     # (a built body: its shells are its parts', however many pieces each)
        assert sorted(set(_pp.values())) == list(range(7)), _pp
    else:
        assert sorted(list(_pp.values()).count(k_) for k_ in range(7)) == [1, 2, 2, 3, 3, 3, 3], _pp
    _chest = _pV[np.isin(_proot, [s_ for s_ in _shells if _pp[s_] == 5])].mean(0)
    _head = _pV[np.isin(_proot, [s_ for s_ in _shells if _pp[s_] == 0])].mean(0)
    PART_WORDS = []
    for k_ in range(7):
        vm_ = np.isin(_proot, [s_ for s_ in _shells if _pp[s_] == k_])
        vid_ = np.nonzero(vm_)[0]
        remap_ = {int(v_): i_ for i_, v_ in enumerate(vid_)}
        fk_ = [f_ for f_ in range(len(_pF)) if vm_[_pF[f_][0]]]
        V_ = to_zeta(_pV[vid_]); V_ = V_ - V_.mean(0)
        tri_ = [tuple(remap_[int(i_)] for i_ in _pF[f_]) for f_ in fk_]
        tri_ = [(a, c, b) if FLIP else (a, b, c) for a, b, c in tri_]
        cols_ = [tuple(int(ch) for ch in _pS[f_]) for f_ in fk_]
        at_ = _head if k_ == 5 else _chest                               # (the torn end: toward the chest; the chest's, the neck)
        near_ = np.argsort([np.linalg.norm(_pV[_pF[f_]].mean(0) - at_) for f_ in fk_])[:2]
        for n_ in near_:
            cols_[n_] = (150, 10, 16)
        PART_WORDS += _cm_desc(f"part{k_}", V_, tri_, cols_)
    PART_D = int(_above_or_data("part_desc", PART_WORDS))
if SPRAY:
    _rs = np.random.default_rng(1210)
    _drops = [(np.deg2rad(_rs.uniform(-38, 38)), np.deg2rad(_rs.uniform(-5, 45)), _rs.uniform(0.9, 1.9)) for _ in range(12)]
    SPRAY_WORDS = []
    for st_, (t_, ln_, col_) in enumerate(((0.16, 0.20, (214, 16, 26)), (0.38, 0.15, (196, 12, 22)),
                                            (0.64, 0.10, (170, 10, 18)), (0.92, 0.07, (140, 8, 14)))):
        V_, F_, C_ = [], [], []
        for az_, el_, sp_ in _drops:
            v_ = sp_ * np.array([np.sin(az_) * np.cos(el_), np.sin(el_), np.cos(az_) * np.cos(el_)])
            v_ = v_ - np.array([0.0, 1.6 * t_, 0.0])                    # (its way at t: falling)
            p_ = sp_ * t_ * np.array([np.sin(az_) * np.cos(el_), np.sin(el_), np.cos(az_) * np.cos(el_)]) \
                - np.array([0.0, 0.8 * t_ * t_, 0.0])
            d_ = v_ / np.linalg.norm(v_)
            s1_ = np.cross(d_, [0.0, 1.0, 0.0]); s1_ = s1_ / (np.linalg.norm(s1_) + 1e-9)
            s2_ = np.cross(d_, s1_)
            w_ = 0.022
            b_ = len(V_)
            V_ += [p_ + d_ * ln_ * 0.5, p_ - d_ * ln_ * 0.5 + s1_ * w_, p_ - d_ * ln_ * 0.5 - s1_ * w_ * 0.5 + s2_ * w_,
                   p_ - d_ * ln_ * 0.5 - s1_ * w_ * 0.5 - s2_ * w_]
            Q_ = np.array(V_[b_:])
            for a, b, c in ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)):
                n_ = np.cross(Q_[b] - Q_[a], Q_[c] - Q_[a])
                if np.dot(n_, Q_[[a, b, c]].mean(0) - Q_.mean(0)) < 0:
                    b, c = c, b
                F_.append((b_ + a, b_ + b, b_ + c)); C_.append(col_)
        SPRAY_WORDS += _cm_desc(f"spray{st_}", np.array(V_), F_, C_)
    SPRAY_D = int(_above_or_data("spray_desc", SPRAY_WORDS))
# P100: THE FLOORS. Which floor; the white light's frames; who comes on a floor, in the order they are
# added (the four of the horde, the common, the elite, his double); and every array a body has, to be
# cleared when it is stood up
YFLR, YFL = cart.var("palace_floor"), cart.var("palace_light")
if JUDGE_ON:
    YJC = cart.var("palace_judge_n")                 # (F1: floors since the last judgment)
_pal = [e_["k"] for n_ in ("horde", "common", "elite", "double") for e_ in ENEMY if _ytier(e_) == n_]
YORD = cart.data(Table(_pal), "palace_order")
L_YSPAWN = p.label("palacespawn")
PAL_LIGHT = 100             # (P107: white 16 frames, fading 32, then FLOOR n alone 52)
# P101: THE FLOORS GET HARDER past the sixth (the player: "a combo of both" -- tougher and faster): each
# floor on, every size's row a sixteenth quicker and heavier-handed, its tell two frames shorter, its
# wait after a string six, its dodges more -- to a ceiling -- and every body a quarter of its whole
# tougher. A run begins from the rows as they were (YTP0). His best floor this session; the best rank
# of this run.
YBEST, YBRK = cart.var("palace_best"), cart.var("palace_best_rank")
STR_FLR = cart.data(Table([5] + [FONT_CH.index(c_) for c_ in "FLOOR"]), "str_floor")
STR_NUM = cart.data(Table([2, 0, 0]), "str_palace_num")
S_RGBD = cart.data(Table([0xB0A898, 0xB0A898, 0x30D060, 0x30D060, 0xF0D030, 0xE03030, 0xE03030]), "s_rgb_death")
YHPF = cart.data(Table([e_["chp"] for e_ in ENEMY]), "yard_whole")
OUT_TINT = spec.OBJ_OTINT | 9 << 27 | 6 << 22 | 6 << 17       # (OUT_FOR is DOWN_FOR less the 24 frames of a rising: below)
# P98: A BODY THROWN INTO ANOTHER (below): frames a body is not bowled again
YBMP = cart.var("yard_bowled", len(ENEMY))
YBJ, YBR = cart.var("yard_bowl_j"), cart.var("yard_bowl_rec")
YBOWL = YBR                                      # (YBRFIX: kept -- the yard's own names YBR its bearing's scratch, below)
BUMP_V, BUMP_R = int(0.02 * ONE), int(0.6 * ONE)        # (0.02 a frame: a sixth of a unit still to go; never a jab's)
L_BUMP = p.label("yardbowl")
# (a move that THROWS a body, whatever it met: the hooks, the haymaker, the uppercuts, the charged round)
YHEAVY = cart.data(Table([0 if m_ in ("jab", "cross", "gun") else 1 for m_ in PMN]), "yard_heavy")
L_YHV, L_SLAM = p.label("yardheavy"), p.label("yardslam")
YREC = cart.data(Table([int(e_["pos"]) for e_ in ENEMY]), "yard_record")     # (where each body's record is)
SLAM_V, SLAM_STUN = int(0.03 * ONE), 22       # (0.03 a frame: a quarter of a unit still to go)

L_YFK, L_YRKF = p.label("yardfallkind"), p.label("yardstruckkind")

def fall_kind(e_, heavy_ops):
    """a blow has landed on e_ (HITZ where): how it will go down if this, or what follows from it, puts
                it down -- thrown by a heavy blow; else dropped, folded, cut down by where it was met. A body
                already down lies as it fell, and bucks. (YK and YAB are left its.)"""
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB)
    heavy_ops()
    p.emit(f"call {L_YFK}")
# P73: WHAT A BLOW OF THEIRS DOES TO HIM, by the move: 1 struck high, 2 struck low, 3 taken off his feet
YPR = cart.data(Table([{"jab": 1, "cross": 1, "rear_hook": 1, "special": 3}.get(m_, 2) for m_ in PMN]), "yard_does")
YRK, YR0 = cart.var("yard_struck", len(ENEMY)), cart.var("yard_held", len(ENEMY))      # a body struck: high 0 / low 1; held how long
YSEEN, YCF = cart.var("yard_seen", len(ENEMY)), cart.var("yard_faces")                   # drawn this frame; the frame's cart faces so far
YPK, YPT, YCBP = cart.var("yard_his"), cart.var("yard_his_t"), cart.var("yard_row")
# P84: IN THE RUN'S AIR (his 47 minutes of P83: X pressed in the air or a flip 246 times and Y 92, and 251 of
# them began nothing; a round fired from the air took something off a body 12% of the time, from the ground 78%)
YLN, YDV, YBX, YAD, YADH = (cart.var("yard_" + k_) for k_ in ("lance", "air_dive", "burst", "aim_down", "aim_down_way"))
# P125: Down's frames held (the gun down's floor comes in), the reach a body down is met at; aiming in the
# run's air; his highest in this flight and the last flight's; the slide's dragging
YDH, YCQ, YAIR, YAPK, YLH, YDK, YDGM, YDD = (cart.var("yard_" + k_) for k_ in (
    "down_held", "cq_reach", "air_aim", "apex", "landed_from", "drag_k", "drag_m", "drag_d"))
GD_FAR, GD_NEAR, GD_N = int(6.0 * ONE), int(0.8 * ONE), 48
YDR = cart.var("yard_down_reach")       # (R1: how far down the floor the gun's line ends, this frame)
YEX = cart.var("yard_execution")        # (R2: ...and it is on a body that lies)
EXX, EXZ, EXW = cart.var("exec_x"), cart.var("exec_z"), cart.var("exec_lens")   # (R2: where it lies; the lens's share)
EXK = cart.var("exec_k")                # (X1: which body it is, for its outline)
GD_TAN2 = int(1.42 * ONE)               # (R1: tan^2 of 50 degrees -- the cone a body down is looked for in)
GD_STEP = (GD_FAR - GD_NEAR) // GD_N
DRAG_MIN, DRAG_D0, DRAG_DD, DRAG_PULL = int(0.08 * ONE), int(0.9 * ONE), int(0.3 * ONE), int(0.5 * ONE)
YSLW, DGO, DGN = cart.var("drag_walled"), cart.var("drag_old", 2), cart.var("drag_new", 2)   # (W1)
# K4: THE WALL GRIND (the player, of his floor-56 film -- one slide along the north wall, the body it carried
# slammed into the wall 26 times in four seconds: "a special zone near the invisible walls that seem
# genuiunely engaging to play in the narrower space"; asked, "Make it a real move"). IT WAS A NAME: the
# slow-time's own cell was ALSO called YSLW, written later, so W1's once-a-slide guard was cleared every
# frame by the slow-time code -- which in turn put his aim's spot back to the body's middle at every slam,
# and in slowed time held body 0 from the wall. The names are their own now (YSLO the slow time's), and the
# grind is ON PURPOSE: a body the wall stops while the slide drives it is slammed each frame the world runs
# -- the slam's own stop (seven frames) the rhythm -- and it is dragged on along the wall. TND_GRIND=0: once
# a slide, as W1 meant.
GRIND = os.environ.get("TND_GRIND") != "0"
WALL_SLIDE_V = int(0.10 * ONE)          # (W1: a slide this fast or more drives what it carries INTO a wall)
SLIDE_FALL = int(0.06 * ONE)            # P125: the slide's pace, more, a unit of the drop it came down from
AIR_AIM_F = 6                           # P125: the gun's frame he holds aiming in the air (locked out)
YSDN = cart.var("yard_slide_down")
YRYK, YRYR = cart.var("yard_ray_k"), cart.var("yard_ray_rec")      # P126: the round's loop over the bodies
# P126: THE STANCES' OWN METERS (tank -- targeting is the tank's --, run, boxer), what each reaches, how many
# are at SSS, the floor's critical stance (1..3)
MPT, MRK = cart.var("yard_stance_pts", 3), cart.var("yard_stance_rank", 3)
NSSS, CRITM, MRI, MRJ = cart.var("yard_sss"), cart.var("yard_crit"), cart.var("yard_mr_i"), cart.var("yard_mr_j")
M_CAP = int(1.5 * RANK_AT[-1] * 16)             # a stance's meter fills to half again past SSS
M_BLEED = 2                             # ...and cools 2/16 of a point a frame, used or not (tuned on his P124
                                        # session: tank and run each at SSS a quarter of the fighting)
DMGX_T = cart.data(Table([4, 6, 8, 12]), "yard_sss_dmg")      # x/4: none, one, two, all three at SSS
L_DMGX = p.label("dmgx")
# ASCENSION V1/V2 (the player: "how about some hyperviolence?" -- he chose "Kills that rupture" and "Severity
# on every hit"): THE SEVERITY of a blow, 0 touch .. 5 catastrophe, from what it takes off (after his SSS
# stances), the rank he holds (D-C a step down, S-SS a step up, SSS two), the floor's critical stance and an
# execution; it ADDS to the world's stop and raises the lens's shake (never less than the move's own), and
# from 2 the burst is gore. A body a blow of 3 or more finishes RUPTURES: gone at once, and its pieces --
# 3, 5, 7 -- thrown on from him, bouncing, and lying dark where they come to rest till the floor's light.
YSEV = cart.var("yard_severity")
YSND = cart.var("yard_sev_sound")                # (B2: bit 0 the weight owed to the ear, bit 1 the tearing)
SEV_STOP = cart.data(Table([0, 0, 0, 1, 2, 3]), "sev_stop")         # (T1: was 0 0 1 2 3 5)
SEV_SHK = cart.data(Table([0, 0, 6, 10, 14, 20]), "sev_shake")
FR_N, FR_W = 8, 8                           # (the pieces: x y z vx vy vz spin live -- live 1 flying, 2 lying)
FRP_ = cart.var("chunks", FR_N * FR_W)
FRH, FRI, FRQ, FDX, FDZ = (cart.var("chunk_" + k_) for k_ in ("head", "i", "rec", "dx", "dz"))
FRS = cart.var("chunk_spread_at")               # (R1: not LS2 -- the wall's slam, the caller, holds its damage there)
_sp = [(0.00, 0.13, 0.00), (0.07, 0.10, 0.03), (-0.06, 0.15, 0.04), (0.04, 0.07, -0.06),
       (-0.08, 0.11, -0.02), (0.02, 0.17, 0.07), (-0.03, 0.09, -0.08), (0.08, 0.14, -0.04)]
FR_SP = cart.data(Table([int(c_ * ONE) for t_ in _sp for c_ in t_]), "chunk_spread")
L_RUPT = p.label("rupture")
# ASCENSION B1 (games/tnd/docs/TND-ASCENSION.md 3.5: "the arena should accumulate evidence of the fight"): THE FLOOR
# KEEPS THE BLOOD. A blow of 2 or more leaves a stain under the body it struck, a rupture three; ST_N of
# them, the oldest written over, lying till the floor's light as the pieces do. A stain is where (x, z);
# which way it lies is its place in the ring.
ST_N = 32
# (S3: above the mirror when the record's bank needs the pool's words -- the floor's start washes them, so
#  what the boot's image does not put back is put back anyway)
STN_ = _above("stains", [0] * (ST_N * 2)) if (FILM and HQ_NP == 3) else cart.var("stains", ST_N * 2)
STH, STB, STI, STQ = (cart.var("stain_" + k_) for k_ in ("head", "body", "i", "rec"))
_sr = (0.34, 0.20, 0.38, 0.16, 0.30, 0.22)
_sv = [(0.0, 0.025, 0.0)] + [(_sr[k_] * np.cos(k_ * np.pi / 3), 0.025, _sr[k_] * np.sin(k_ * np.pi / 3)) for k_ in range(6)]
STAIN_M = int(cart.data(Mesh([int(round(c_ * ONE)) for v_ in _sv for c_ in v_],
                             [(0, 1 + (k_ + 1) % 6, 1 + k_, rgb(((96, 6, 12) if k_ % 2 else (78, 4, 10)) if GORE2 else
                                                                 ((46, 2, 6) if k_ % 2 else (36, 2, 5)))) for k_ in range(6)]),
                        "palace_stain"))
L_STAIN = p.label("stain")
PIP_X = (279, 291, 303)
PIPX_T = cart.data(Table(list(PIP_X)), "yard_pip_x")
PIP_RGB = cart.data(Table([0x585050, 0x786860, 0x20B040, 0x40D060, 0xE6C010, 0xE04020, 0xFFFFFF] if not HUDPL else
                           [(r_ << 16) | (g_ << 8) | b_ for r_, g_, b_ in _hp.RANK_INK]), "yard_pip_rgb")   # (P128: the rank's own inks)             # P124: 2 while the slide strikes (a body down's state), else -1
YHS, HSPRING_N = cart.var("yard_spring_t"), 14
LANCE_V, DIVE_DN, SPRING_V = int(0.32 * ONE), int(0.20 * ONE), int(0.215 * ONE)
BURST_SPRING, BURST_SLAM, BURST_N = int((1.5 - 0.75) * ONE), int((2.2 - 0.75) * ONE), 6
JOIN_LEAN = int(os.environ.get("TND_JLEAN", "85"))            # of 256: how much of the legs' lean his chest takes
JOIN_SINK = int(float(os.environ.get("TND_JSINK", "0.05")) * ONE)
JOIN_FWD = int(float(os.environ.get("TND_JFWD", "0.03")) * ONE)
# P93: THE STANDING GUN, AIMED. YAJ: which of the six leans his whole body is baked at this frame (-3..3, 0 none);
# YAI: that lean in the bend's own measure; its sine and cosine; and where the lean hinges (the pelvis)
YAJ, YAI, YAS, YAC = (cart.var("yard_aimed" + k_) for k_ in ("", "_lean", "_sin", "_cos"))
GA_LEANS = [float(x_) for x_ in d["LEANS"]]
assert GA_LEANS == [-45.0, -30.0, -15.0, 15.0, 30.0, 45.0]
YAT = cart.data(Table([int(round(f_(np.radians(15.0 * i_)) * ONE)) for i_ in range(-3, 4) for f_ in (np.sin, np.cos)]), "yard_lean_of")
PV_AH, PV_UP = int(round(float(d["PELVIS"][0]) * ONE)), int(round(float(d["PELVIS"][2]) * ONE))
YGB, YGS, YGK, YGA = (cart.var("yard_one_body" + k_) for k_ in ("", "_draw", "_kick", "_away"))     # P91, P92
YGS_BODY = YGS                                   # (YGSFIX: kept -- PERC_ON names glass_seen YGS too, below)
GB_ST = cart.data(Table(GB_STATE), "yard_draw_of")
assert not DEDUPE
YJ0, YJ1, YJU, YJF, YJP = (cart.var("yard_join" + k_) for k_ in ("0", "1", "_up", "_ahead", "_turn"))   # P85: the two waists; the chest's move
# P94: THE RANK, IN THE YARD (below, where it is paid)
YWAY, YSV, YLST, YLSL, YPV, YPS = (cart.var("yard_" + k_) for k_ in ("way", "way_worth", "way_stance", "lance_slide", "pay", "pay_stance"))
YSVT = cart.data(Table([22, 18, 34, 46, 40]), "yard_worth_of")     # the dive, the slide, the handspring, the slam, the lance
L_YPAY, L_YWF, L_YWR = p.label("yardpay"), p.label("yardwayfist"), p.label("yardwayround")
YCH, YPB = cart.var("yard_way_charged"), cart.var("yard_pay_blow")
# (on the glass, in the yard: the letter large at the top right, the meter toward the next under it, the combo
# under that -- one place to look, off his body; and in the opus's colours, which read on these walls: black,
# black, the green lion twice, yellow, red, red)
S_MULTY = cart.data(Table([20, 12, 4]), "s_mult_yard")
S_RGBY = cart.data(Table([0x202020, 0x202020, 0x20B040, 0x20B040, 0xE6C010, 0xC42020, 0xC42020]), "s_rgb_yard")
YCON = cart.var("yard_struck_by")                  # P83: the bodies this blow has struck, a bit each
YSLO = cart.var("yard_slow_was")                   # P82: time was slowed last frame
YFAR = cart.var("yard_far", len(ENEMY))            # P78: drawn as its far body (set where it is listed)
# (from HIM: past the first it goes far; inside the second, near again. Those at his sides, fighting him, are
# at 1.35 and whole; those that wait their turn in the arc, at 3, are far bodies -- and so more of them fit)
Y_FAR_OUT, Y_FAR_IN = 2.9, 2.6
# FLOW: THE FAR LINE, PAST WHERE THEY WAIT. Observed on his tape of turn2 (flow_read.py): the sealed changed between its
# body and its far body 164 times in 6.7 minutes in sight, the thorn 172 in 6.2, J 389 in 14.2 -- HARDER's rings
# (2.3, 3.0, 3.4, 3.6) stand them on the line (2.6 in, 2.9 out). TND_FARLINE=out,in moves it; unset, as it was.
if os.environ.get("TND_FARLINE"):
    Y_FAR_OUT, Y_FAR_IN = (float(x_) for x_ in os.environ["TND_FARLINE"].split(","))
    assert Y_FAR_IN < Y_FAR_OUT
L_YPOSE = p.label("yardpose")
Y_HS, Y_DOWN_HS, Y_STOP_MOST = 16, 60, 14          # he reels sixteen frames; down and up, sixty; the hitstop's most
# a size's row: its pace, its tell, its wait, its dodges of 256, its blows' weight, its strings, its faces
YTP_WORDS = [w_ for i_, t_ in enumerate(Y_TIERS) for w_ in (
    int(YARD_TIERS[t_][0] * ONE), YARD_TIERS[t_][1], YARD_TIERS[t_][2], YARD_TIERS[t_][3], int(YARD_TIERS[t_][4] * ONE),
    int(YSCR) + 4 * i_, TIER[t_]["nf"])]
YTP = cart.data(Table(YTP_WORDS), "yard_sizes")
YTP0 = cart.data(Table(YTP_WORDS), "palace_sizes0")       # (P101: the rows as they were, for each new run)
YTPW = 7
# K6 (TND-INCARNATION 8, "Tyrant: several physical disciplines ... failure mode to avoid: inflated health with no new
# physical problem"; the player, 2026-12-07: "Phases on his health", and of the design, "sounds good"). THE TYRANT
# FIGHTS IN PHASES ON HIS HEALTH -- three thirds of it, each a different body to fight:
#   1 THE ANCHOR         (the first third gone or less)  heavy and slow: half his pace, a tell of 28 frames for 12, a
#                        second between strings, slips nothing, his blows a quarter heavier, the hooks and the haymaker;
#                        a blow sends him a third as far, and what takes another body off its feet does not take him
#   2 THE PURSUER        (the middle third)  half as fast again, half the wait, slips one swing in three, strings that
#                        lead with the jab; sent as he always was
#   3 THE COUNTERFIGHTER (the last third)  slips nearly nine swings in ten, a tell four frames shorter, short strings;
#                        sent a third further again -- into the walls
# His whole is DOUBLED (24 for 12), and no blow of a fist or a round takes him across two of its marks: struck as the
# anchor he is left the pursuer's last point at least; as the pursuer, one point (the counterfighter is always met).
# Each phase has its skin (his shadow; a cold violet; red) and the change is a long flash and a stagger. His row is
# MADE each frame from the double's own (so the floors harden it, and a run begins it again, as they do his).
# Not under the cut film, nor for a Tyrant stood by a cart without this. TND_TYRANT=1; unset, as it was.
TYRANT = PALACE and os.environ.get("TND_TYRANT") == "1"
# THE POOL, ITS FIRST PIECE (the player, 2026-12-11: "the enemies computational resources, ie the available rendering and
# behavior throughput should come from a common pool ... the perfect rival uses all the resources to be the only enemy
# for the player, from there the pool can be fractalized to give larger sets of enemies"; mine, of it: the pool is
# CONSERVED through a fight -- what the fallen held, the standing inherit). INHERITANCE: the most that stood this
# floor against those standing now; at half or fewer each standing body takes the row of the size above its own, at a
# quarter or fewer the row two above (the double's is the top) -- its PACE, its TELL, its WAIT and its blows' WEIGHT.
# Not its strings nor its dodge (a size's bank holds the poses of its own kit: 772), nor its faces. The Tyrant's row
# is his phase's, as it was. Nothing under the cut film. TND_INHERIT=1; unset, as it was.
INHERIT = PALACE and BODY_ROWS and os.environ.get("TND_INHERIT") == "1"
if INHERIT:
    INH_N, INH_N0, INH_P, INH_S = (cart.var("inherit_" + k_) for k_ in ("up", "most", "rise", "from"))
    INH_ROW = cart.var("inherit_row", YTPW)
# J (games/tnd/docs/TND-LADDER.md, "J"; the player, 2026-12-11: "Jester exists already in the latent space of the whole
# system", and, of whether J may betray the seed: "Yes, i consent"; of what he would least like done back to him:
# "commitment i suppose"; then "Get J working throught the stack for the next plug"). THE TYRANT'S STRINGS ARE MADE
# FROM HIS OWN HANDS. What crosses is a SEED, not his tape ("repetition is not resurrection"):
#   THE SEED   for each of his seven fists' moves, how many of it he throws in a row (a mean of sixteenths, a quarter
#              the newest run) and what he went to next -- taken from his own swings as he fights (anim 2 begun, f_mv);
#              sixteen words above the mirror, so no film's state moves them
#   THE CARD   the seed is written at his death into the film's file (slot 6, words 32..47: the head uses 0..15, the
#              blocks begin at 1,024), and read at the boot when the film's read is done; a sum, or it is no seed
#   THE ROW    at a floor's start, if there is a seed, four strings are composed IN THE FILM'S STATE (so a floor
#              filmed plays again by the strings it was fought with): the jab's, the cross's and the lead hook's are
#              his run of that move and then what he goes to; the FOURTH is the betrayal -- the rear hook's run cut
#              in half and ended with the haymaker (or the rear uppercut, if the haymaker is what he does)
#   THE SEAM   the frame he changes move straight from another (within a second) the Tyrant's wait is over
#   THE GLASS  the Tyrant names material 2, which is the room's own curve: the one body the room lights
# Not built: J moving while time is slowed (he consented; the fight's skip is one jump over every body).
# Needs TND_TYRANT, TND_BEST, TND_MAT; not under the cut film. TND_J=1.
# J, THE SECOND (his notes of the same night, games/tnd/docs/TND-J.md, and his canon, TND-TREE-OF-BLOOD.md XVI: "J
# must be permitted to reflect, oppose, complement, diverge, align and refrain"; "His Seed is ancestry, not
# obedience"; "J's differences must emerge through permitted transformations, present conditions and inherited
# experience rather than arbitrary exceptions"). TND_J=2 -- the first's fixed fourth string and its strike at his
# change of move are NOT in it. What is:
#   THE ROW     at a floor's start the seed's fourteen (a run and a next for each move) are laid IN THE FILM'S STATE
#               (j_row): what J chooses by all floor is then the floor's own, and a floor filmed plays again the same
#   SHOWN       a bit a move, in the film's state, set when Z begins it; nothing at a floor's start
#   THE CHOICE  when the Tyrant would take a string, he MAKES one. Its move is Z's own of this moment (REFLECTION) on
#               the even choices; on the odd, the lowest move Z has NOT shown this floor (COMPLEMENT -- and where Z
#               never threw it in his life, DIVERGENCE). Its length is Z's run of that move. It ends on what Z goes
#               to from that move -- unless Z has shown that this floor: then on the lowest he has not
#   RESTRAINT   alone with Z (nobody else stands), J takes no side while Z has begun no swing for two seconds. Z may
#               attack; the tick he does, so may J. Nothing ends the floor but Z's choice
#   THE GLASS   material 2 is J's and MOVES with the pool's rise: the room's curve while the room is full (one body,
#               sunk in it); plain at half; at a quarter the curve that parts his two greys -- the lozenges
# It needs TND_INHERIT (the standing count and the rise) and TND_GROWN (the body of two greys).
J_LEVEL = int(os.environ.get("TND_J", "0") or 0) if PALACE else 0
J_ON, J2 = J_LEVEL >= 1, J_LEVEL >= 2
if J2:
    assert INHERIT and GROWN
    JROW = int(cart.var("j_row", 15))                      # (0: there is a seed; 1..7 a run each; 8..14 a next each)
    JMASK = int(cart.var("j_shown"))
    JBIT = int(cart.data(Table([1 << k_ for k_ in range(8)]), "j_bits", borrow="auto"))
    JK = int(_above("j_k", [0]))
    JRISE = int(_above("j_rise_was", [9]))
# THE GARDEN DEALS THE RUN (the player, 2026-12-12, handing over his garden.py: "use this for something";
# games/tnd/garden/deal.py says what and why). At his death, and at the boot when a seed is read, the seed's
# fourteen words are his Garden's INSCRIPTION: their nibbles summed, the deck of seventy-eight walked by that sum's
# digits, ten cards seated -- garden.py's walk_trace, done here a card a frame with no deck but the ten drawn. A
# card's seal (garden_card_seals: his card_seal of each) is the seat's atom; a floor takes the next seat, round
# again after ten, INTO THE FILM'S STATE at its start (garden_seat), and it leans J for that floor:
#   1 LIF, 8 IMG  he opens only with Z's own move      2 KNO, 7 DAE  only with what Z has not shown
#   5 WND, 9 TER  his string always ends where Z has not been      6 ATN  he takes no side unless Z has swung
#   4 SEL  his body stays the room's      3 BLD  as he is      (0 SPR: no card's seal; not dealt)
# games/tnd/garden/deal.py proves the cart's ten are garden.py's. TND_GARDEN=1, with TND_J=2.
GARDEN = J2 and os.environ.get("TND_GARDEN") == "1"
if GARDEN:
    sys.path.insert(0, str(Path(__file__).resolve().parent / "garden"))
    import deal as _deal                                                         # noqa: E402
    GSEAL_T = int(cart.data(Table(list(_deal.CARD_SEALS)), "garden_card_seals", borrow="auto"))
    GNOW = int(cart.var("garden_seat"))
    GSEATS, GDR, GDIG = int(_above("garden_seats", [0] * 10)), int(_above("garden_drawn", [0] * 10)), int(_above("garden_digits", [0] * 4))
    GST, GDT, GPOS, GI, GND, GDI, GDC, GCNT, GJ, GV = (int(_above("garden_" + k_, [0])) for k_ in (
        "state", "total", "pos", "i", "digits_n", "digit_i", "card", "count", "j", "v"))

    def _gin(g_, *atoms_):
        """( -- 1|0 ) this floor's seat is one of these atoms"""
        for i_, a_ in enumerate(atoms_):
            g_.load(GNOW).push(a_).emit("eq")
            if i_:
                g_.emit("or")
# THE DEVIL (his canon, TND-TREE-OF-BLOOD: "The Devil is not defined by horns, appearance, species or simple moral
# wickedness. The Devil is the creature that has become sealed against grief"; a Devil "should communicate accumulated
# pressure and restraint rather than mere size or ugliness"; his tears are golden. And his rule of the floors, P114:
# "Killing the tyrant ends the round, but the enemies that weren't killed remain"). MINE, for his judgement: no body is
# made a Devil; a body BECOMES one. A body Z leaves on its feet as a round ends (DEVIL_AT of them; one) seals: the
# floor's whole is put onto what it has, and again each round it is left after (what was not faced, accumulated), and
# the glass draws it through material 3, Citrinitas -- its lights gold, its darks as they were. (devil1, at two rounds
# and twice the whole: none sealed in 30,000 frames of a tape's pads.) Nothing else of its fight changes. Put down, it is stood again as it was grown.
# Needs TND_MAT=room (core 0.119.0) and the body rows. TND_DEVIL=1; unset, nothing.
DEVIL = PALACE and BODY_ROWS and os.environ.get("TND_DEVIL") in ("1", "2", "3")
if DEVIL:
    assert os.environ.get("TND_MAT") == "room" and TYRANT
    DEVIL_AT = int(os.environ.get("TND_DEVIL_AT", 1))
    # THE DEVIL CRIES (the canon: "He is not incapable of pain. He is incapable of releasing it"; "When that seal
    # finally opens, the Devil cries"; "Blood atones. Tears irrigate"; "The Witness completes the event"; "The story
    # does not require suffering to be inflicted in order to produce transformation. Its concern is what becomes
    # possible when already-existing suffering is finally acknowledged and released"; "Do not treat endless violence
    # as the solution to the condition that produced violence"; "Disagreement has ceased to require destruction").
    # MINE: a sealed body is opened by being WITNESSED, not struck. DEVIL_WIT ticks in which it has a side before
    # him, within DEVIL_NEAR -- it fights him the while ("The Witness does not stand outside history in perfect
    # innocence") -- and he begins no swing of his fists and does not strike it (either, and the count is nothing
    # again): the seal opens. (devil3 counted any body near him as he stood: three cried together, untouched.) What it held
    # irrigates Z (DEVIL_GIFT of his health a round it was left, to his whole); it is drawn as it was grown, goes to
    # its mark and takes no side again this run; the rounds pass it over and its place is nobody's new. Struck down
    # instead, it gives nothing. devil_left: the rounds in its low byte, the witness's ticks above; -1, it has cried.
    # Needs TND_J=2 (the ticks since his swing are J's). TND_DEVIL=3.
    # ...AND, the player the same hour, of that: "the game still needs to be hyperviolent". So the witness's way is
    # the third level and not the cart's; THE SECOND IS THE TEAR AT THE KILL: a sealed body BROKEN -- its health gone
    # under his blows, more of them for all it held -- cries as it goes down: what it held irrigates Z (the same
    # gift), the floor keeps three stains of it, and the frame stops and shakes as for the heaviest blow. ("Violence
    # leaves residue. The room remembers"; "Their resources may be released.") TND_DEVIL=2.
    DEVIL_TEAR = os.environ.get("TND_DEVIL") in ("2", "3")
    DEVIL_CRY = os.environ.get("TND_DEVIL") == "3"
    DEVIL_WIT, DEVIL_GIFT, DEVIL_NEAR = (int(os.environ.get("TND_DEVIL_" + k_, v_)) for k_, v_ in (("WIT", 150), ("GIFT", 20), ("NEAR", 3)))
    DVL = int(cart.var("devil_left", len(ENEMY)))
# THE PASSAGE (2026-12-13; mine, for his judgement): the round a body seals it is drawn BECOMING the Devil -- the
# form file's clip "turn", a pose a frame of the fight -- where it was one frame the sealed and the next the Devil.
# The poses left ride above the rounds in devil_left (the witness's ticks' place: not with TND_DEVIL=3). It fights
# on beneath the drawing. TND_TURN=1, and a form file that holds the clip.
DEVIL_TURN = max([T_["form"].get("turn", 0) for T_ in TIER.values() if "form" in T_] or [0]) if DEVIL and not DEVIL_CRY else 0
if J_ON:
    assert TYRANT and BEST and FILM and os.environ.get("TND_MAT") == "room"
    J_MAGIC, J_OFF, J_NEED = 0x4A5A0001, 32, 6
    JSEED = int(_above("j_seed", [0] * 16))
    JDIRTY, JRUNS, JRD, JI, JA, JW, JM, JS2, JCUR, JN, JT, JPA, JPF, JSEAM = (
        int(_above("j_" + k_, [v_])) for k_, v_ in (("dirty", 0), ("runs", 0), ("read", 1), ("i", 0), ("a", 0), ("w", 0), ("m", 0),
                                                    ("s", 0), ("cur", 0), ("n", 0), ("t", 0), ("pa", 0), ("pf", 0), ("seam", 0)))
    JPK = int(cart.var("j_seen"))                                            # (in the film's state: see THE ROW)
    JSCR = int(cart.var("j_strings", 4)) if not J2 else JROW                 # (the first's four strings; the second's row)

    def _j_sum(g_):
        """( -- sum ) the seed's fourteen words and the magic"""
        g_.set(JI, 1).set(JA, J_MAGIC & 0xFFFFFF)
        lb_ = g_.label("jsum")
        g_.mark(lb_)
        g_.load(JA).push(JSEED).load(JI).emit("add", "loadi", "add").store(JA)
        g_.addi(JI, 1).load(JI).push(15).emit("lt", f"jz {lb_}_e", f"jmp {lb_}").mark(f"{lb_}_e")
        g_.load(JA)
if TYRANT:
    assert BODY_ROWS and Y_TIERS.index("double") == 3 and ENEMY[-1]["k"] == 6
    TYPH, TYT, TYFL = cart.var("tyrant_phase"), cart.var("tyrant_third"), cart.var("tyrant_least")
    TYROW = cart.var("tyrant_row", YTPW)
    _tys = [[["lead_hook", "special"], ["rear_hook", "lead_hook"], ["special"], ["lead_hook", "rear_hook", "special"]],
            [["jab", "jab", "cross"], ["jab", "cross", "lead_hook"], ["jab", "jab", "jab", "cross"],
             ["jab", "cross", "jab", "cross", "rear_uppercut"]],
            [["cross", "lead_hook"], ["jab", "rear_uppercut"], ["lead_uppercut", "cross"], ["jab", "cross", "special"]]]
    TYSCR = cart.data(Table([sum(YMOVE[m_] << 4 * i_ for i_, m_ in enumerate(st_)) | (0xFFFFFFF >> 4 * len(st_) << 4 * len(st_))
                             for ph_ in _tys for st_ in ph_]), "tyrant_strings")
    # a phase: what is done to each word of the double's row (pace, tell, wait, dodges, weight); one over his weight;
    # the least a blow leaves him (None: a third and one; of the last, nothing held back); its skin, 5:5:5
    TY_PHASE = (((("shr 1",), ("shl 1", "push 4", "add"), ("push 34", "add"), ("drop", "push 0"),
                  ("dup", "shr 2", "add")), 0.35, None, (13, 13, 17)),
                ((("dup", "shr 1", "add"), (), ("shr 1",), ("shr 1",), ()), 1.0, 1, (15, 12, 31)),
                (((), ("push 4", "sub", "maxi 6"), (), ("push 50", "add", "mini 230"), ()), 1.3, -30000, (31, 8, 7)))
    TY_FLASH, TY_STAGGER = 24, 24

    def _anchored(g, k_cell, to_):
        """the body in k_cell is the Tyrant, the anchor: jump to to_ (what takes a body off its feet does not take him)"""
        an_ = g.label("anchored")
        g.load(k_cell).push(ENEMY[-1]["k"]).emit("eq").load(TYPH).push(1).emit("eq", "and", f"jz {an_}", f"jmp {to_}")
        g.mark(an_)
YMK = cart.data(Table([w_ for m_ in LAB_MARK for w_ in m_]), "yard_marks")
# (P73, his tape of P72: the double's place was DEAD AHEAD -- behind his own back from the lens, in his own skin.
# Nobody's place is on that line. P74: a body's bearing in the ARC it waits in, three units before him -- the
# double and the elite a fortieth of a turn either side of his line, then the common, then the horde, out to a
# sixth -- and its bearing out WIDE, behind the shot, when the frame's store has no room for it)
Y_ARC, Y_WIDE = 3.0, 4.5
YOF = cart.data(Table([v_ & 1023 for v_ in (-26, 77, -77, 128, -128, 179, 26) + (340, -340, 400, -400, 460, -460, 512)]), "yard_fan")
YACT, YTM, YSP, YCD, YAWK, YHIT = (cart.var("yard_" + k_, len(ENEMY)) for k_ in ("act", "t", "sp", "cd", "awake", "landed"))
YFIGHT, YSC, YSD, YRAD, YD2, YMV, YBR, YK, YAB, YTB, YST, YTT = (cart.var("yard_" + k_) for k_ in (
    "fight", "sides", "sides_was", "reach", "d2", "mv", "brg", "k", "body", "size", "state", "now"))
YENG = cart.var("yard_side", len(ENEMY))           # P74: engaged: which side it has (1, 2), or none
YFB, YSPD, YSPN = cart.var("yard_face_t"), cart.var("yard_spot_tap"), cart.var("yard_spot_n")
YHOT, YHC = cart.var("yard_hot"), cart.var("yard_hot_n")       # P75: anybody awake (last frame; this)
YZP, YDZ, YHB = (cart.var("yard_" + k_, len(ENEMY)) for k_ in ("zone_new", "dazed", "hobbled"))   # P76
YSTP, YMT, YMKD = (cart.var("yard_" + k_) for k_ in ("style_was", "mode_t", "mode_kind"))            # P76
YP = cart.var("yard_step", 4)
L_YAI = p.label("yardai")
L_HITR = p.label("hitr")


def _cut_at():
    """(P112) where each program the frame is being emitted into stands now -- to take back what follows"""
    return [len(g_._out) for g_ in getattr(p, "progs", None) or (p,)]


def _cut_off(at_):
    for g_, n_ in zip(getattr(p, "progs", None) or (p,), at_):
        del g_._out[n_:]


def item_exists(g):
    """( -- flag ) is there an item (the key, or its gate) for the jab, the
    lock, the shot: in the world, whenever a key or a door is left; under
    it, until the last district"""
    return g.push(0)                        # that was in the plaza" -- in the palace there is no item)
    return g.load(LVL).push(len(GATES)).emit("lt")


def manhattan(g, x_, z_, tag):
    """( -- |x - his| + |z - his| ): how far, by the streets' own axes --
    no squares, so the whole town is in range of the word"""
    for c_, cell_, k_ in ((x_, PX, "x"), (z_, PZ, "z")):
        g.push32(c_).load(cell_).emit("sub", "dup").push(0).emit("lt", f"jz {tag}{k_}")
        g.push(0).emit("swap", "sub")
        g.mark(f"{tag}{k_}")
    return g.emit("add")


# P25: THE WALL JUMP's memory -- which way a wall stopped him in the air,
# for how many frames more it still counts, and how many he has had
WALLT, WALLA, WSX, WSZ, WTX, WTZ, WJN = (cart.var(k) for k in (
    "wall_t", "wall_axes", "wall_sx", "wall_sz", "wall_tx", "wall_tz", "wall_n"))
SLT, SLV, SLF = cart.var("slide_t"), cart.var("slide_v"), cart.var("slide_f")
# P31: where a blow goes (his BODY turns there; his steering does not),
# whether he stands turned from his steering, and a place to keep it
PIVT, TURNED, YKEEP = cart.var("punch_to"), cart.var("turned"), cart.var("yaw_keep")
# ...the boxer's strafe jump (0, or 1..4 the way), the lens's wander (its
# place, and its share of the way a frame), and the slowed lens's focus
SJD = cart.var("sjump_dir")
BCX, BCZ, WR = cart.var("lens_x"), cart.var("lens_z"), cart.var("lens_share")
HX, HZ, FOCB = cart.var("focus_x"), cart.var("focus_z"), cart.var("focus_on")
# P33: time slowed (1) this frame; A's own hold (frames down) and its
# press, kept till a running frame reads it; a dodge to be stopped
SLOWON, AHOLD, APEND, EVW = (cart.var(k) for k in ("slow_on", "a_hold", "a_press", "dodge_end"))
# ...and the pad as the FIGHT last saw it (a running frame's): what a
# press is "fresh" against, in the fight's own time
PVF = cart.var("prevpad_f")
PVE = PVF if L2 else PV     # (the fight's edges: the run's click, the slide's Down)
# P34: THE GUN. How far it is drawn (frames B has been down, to its
# shot's first frame), the rounds gone from it and its reload's
# clock; the key, struck; the line a shot takes (RAY: its way, how
# far, what it meets and where); and the bullets in the air (where
# each will land, its way, how far it has left to go).
DRAW, SHOTS, RLD, KHIT, BNX = (cart.var(k) for k in (
    "gun_draw", "gun_shots", "gun_reload", "key_hit", "bul_next"))
RAY = {k: cart.var("ray_" + k) for k in ("dx", "dz", "len", "hit", "x", "z", "step", "ox", "oz")}
AIMT = cart.var("aim_linger")
# P35: he is AIMING (B held past the hold knob: his steering came
# round to his body, and the pad moves him), and how long the pad
# has turned him at it (the turn starts fine)
AIMED, ATURN = cart.var("aimed"), cart.var("aim_turn")
BUL = [{k: cart.var(f"bul{i}_{k}") for k in ("ex", "ez", "dx", "dz", "rem", "y", "yaw", "hit")}
       for i in range(2)]
assert int(BUL[1]["ex"]) == int(BUL[0]["ex"]) + 8 and int(BUL[0]["hit"]) == int(BUL[0]["ex"]) + 7
# P35: THE RIGHT SHOULDER. R down this frame (the pad's own word:
# the fight below never sees R), and locked on the item
RHELD, LOCK = cart.var("r_held"), cart.var("locked")
LOCK_RANGE, LOCK_TURN = 20.0, 48
# P36: the item's bearing, kept; frames the gun arm stays out after a
# shot in the run; the superman punch -- its pace through the air,
# and how near the item it stops
LBRG, RSHOT = cart.var("lock_brg"), cart.var("run_shot")
# ...and the circle he runs: the pad it began with, its radius squared
RPAD, RAD2 = cart.var("circle_pad"), cart.var("circle_r2")
CIRCLE_IN = 6                # units of heading turned in, when he is outside it
SUPER_V, SUPER_STOP, RUN_ARM = int(0.25 * ONE), int(1.2 * ONE), 14
# P37: THE TARGETS -- the enemies, then the item. Which is chosen (-1:
# none), the spot on it (0 high, 1 mid, 2 low), where it is, whether
# there is one; R as it was a frame ago; R held ALONE (he is planted);
# and, a target each: where, in reach?, how far (squared), its bearing.
NE = len(ENEMY)
TSEL, SPOT, TGTX, TGTZ, TOK, RPREV, PLANT = (cart.var(k) for k in (
    "t_sel", "t_spot", "t_x", "t_z", "t_ok", "r_prev", "planted"))
TPX, TPZ, TV, TD, TB = (cart.var(k, NE + 1) for k in ("t_px", "t_pz", "t_in", "t_d2", "t_brg"))
# (P46, the lab: the spot is a height ON a body -- its head, its chest, its knee -- above its own feet)
SPOTY = cart.data(Table([int(v_ * ONE) for v_ in ((1.30, 0.95, 0.40) if LAB else (1.60, 1.10, 0.50))]), "spot_y")
FDMG = cart.data(Table([1, 1, 2, 2, 4, 2, 2, 0, 0]), "fist_dmg")     # by move (PMN)
E_R, E_TURN, DOWN_FOR, E_LEGS = int(0.40 * ONE), 20, 150, 20
TGX, TGZ = (TGTX, TGTZ) if L4 else (KX, KZ)     # (the lock's target: layer 3 had only the item)
cart.boot(spec.LIGHT_DIR, 0x007F00)          # P22: straight down (see piece_light)
cart.boot(spec.LIGHT_AMB, LIT_AMB0)         # (the title's street, before the game
cart.boot(spec.LIGHT_DIF, 33 - LIT_AMB0)    # sets them a frame at a time)
KSTR1 = cart.data(Table([1, 0]), "str_k1")
KSTR2 = cart.data(Table([2, 0, 0]), "str_k2")


def _grade(gr, gg, gb, lift=0.0):
    """a 32-level curve a channel: out = 255 * t ** gamma (sunk when > 1)"""
    out = []
    for i in range(32):
        t = i / 31
        r, g_, b_ = (min(255, int(round(255 * (lift + (1 - lift) * t) ** k))) for k in (gr, gg, gb))
        out.append(r << 16 | g_ << 8 | b_)
    return out


GRADES = [cart.data(Table(_grade(*k)), f"grade{i}") for i, k in enumerate(
    ((1.0, 1.22, 1.16), (1.08, 1.5, 1.4)) + (((1.45, 2.2, 2.0),) if L2 else ()))]   # (the third: time, slowed)
# THE LOOK (2026-12-11; the player, of the graphics: "just try to make the graphics better, do things with shaders?").
# The machine has no shader a cart can write; what it has for every pixel, free, is the glass's curve (GRADE_SRC) --
# and the fight has shown the glass UNGRADED since the grades were put out (below: only time, slowed, sinks it).
# A curve for the fight's own frames, of four tried on real frames (swarm/gfx/grade_mock.png):
#   cold      the blacks sunk by an S, the shadows a little blue, the reds kept -- mine, of the four
#   contrast  the S alone      ember  the S, warm      lifted  the blacks raised, a print's
# Thirty-two words. Time slowed keeps its own. Not under his title film. TND_LOOK=cold|contrast|ember|lifted.
LOOK = os.environ.get("TND_LOOK", "") if PALACE else ""
assert LOOK in ("", "cold", "contrast", "ember", "lifted"), LOOK
if LOOK:
    _ls = lambda t_: t_ * t_ * (3 - 2 * t_)
    _lf = {"contrast": lambda t_, c_: 0.25 * t_ + 0.75 * _ls(t_),
           "cold": lambda t_, c_: (0.25 * t_ + 0.75 * _ls(t_)) * (1, 0.96, 0.92)[c_] + (0.0, 0.015, 0.05)[c_] * (1 - t_) ** 2,
           "ember": lambda t_, c_: (0.2 * t_ + 0.8 * _ls(t_)) ** (0.85, 1.0, 1.2)[c_] * (1.08, 0.97, 0.9)[c_],
           "lifted": lambda t_, c_: 0.06 + 0.94 * (0.4 * t_ + 0.6 * _ls(t_)) ** 0.9}[LOOK]
    _lv = lambda i_, c_: max(0, min(255, int(round(255 * _lf(i_ / 31, c_)))))
    if os.environ.get("TND_MAT", "") == "":      # (as a MATERIAL, below, the glass's table is not carried)
        LOOK_T = cart.data(Table([_lv(i_, 0) << 16 | _lv(i_, 1) << 8 | _lv(i_, 2) for i_ in range(32)]), "look_curve")
# THE ROOM'S MATERIAL (spec.MAT_SRC, build 119; the player, 2026-12-11, of materials at the flush: "yes"). THE LOOK
# as a curve on the glass took his own body down with the room (look1: "his own, old-lit, body very dark"). As a
# MATERIAL it is the room's alone: every object the room's light tints (_RLF: the floor, the town) names material 1,
# and the bodies, his and theirs, name none and leave the band as they were drawn. Materials 2 and 3 are the identity
# (nothing names them yet). Needs core 0.119.0: on an older core the pointer is a cell nobody reads and the bits
# are the page's of an untextured object -- nothing. Not under his title film. TND_MAT=room, with TND_LOOK=<curve>.
# THE FOG, DITHERED (spec.FOG_DITHER, build 120; the player, 2026-12-11, of mat2 on build 119's glass: "any way we can
# smooth the lighting and fog?" and, shown the sheet, "lets try a dither everything"). The room's light already writes
# the fog's colour every frame (ROOMLIGHT); the bit goes over it there, and not under his title film (that path
# leaves the fog as it was). On a core before 120 the bit is over the colour's 24 and nobody reads it. TND_DITHER=1.
DITHER = PALACE and os.environ.get("TND_DITHER") in ("1", "flip")
DITHER_FLIP = PALACE and os.environ.get("TND_DITHER") == "flip"     # (spec.FOG_DITHER_INV, build 121)
MAT = os.environ.get("TND_MAT", "") if PALACE else ""
assert MAT in ("", "room"), MAT
if MAT:
    assert LOOK, "TND_MAT=room takes its curve from TND_LOOK"
    _m5 = lambda i_, c_: _lv(i_, c_) >> 3
    MAT_T = cart.data(Table([_m5(i_, 0) << 10 | _m5(i_, 1) << 5 | _m5(i_, 2) for i_ in range(32)]
                            + ([_m5(i_, 0) << 10 | _m5(i_, 1) << 5 | _m5(i_, 2) for i_ in range(32)]
                               if J_ON else [i_ << 10 | i_ << 5 | i_ for i_ in range(32)])
                            + ([min(31, int(round(i_ * 1.15 + 2))) << 10 | int(round(i_ * 0.86)) << 5 | int(round(i_ * 0.22))
                                for i_ in range(32)] if os.environ.get("TND_DEVIL") in ("1", "2", "3")       # (THE DEVIL: Citrinitas)
                               else [i_ << 10 | i_ << 5 | i_ for i_ in range(32)])), "mat_curves", borrow="auto")
    if J2:
        # (J, THE GLASS: material 2 at a rise of nothing, one, two -- the room's; plain; the curve that PARTS his two
        #  greys about J_PART, so the lozenges are there only when the pool has come to him)
        J_PART = int(os.environ.get("TND_J_PART", 13))
        _jp = lambda i_: max(0, min(31, int(round(2 + 27 * (lambda t_: t_ * t_ * (3 - 2 * t_))(max(0.0, min(1.0, (i_ - (J_PART - 2.5)) / 5.0)))))))
        J_CURVES = cart.data(Table([_m5(i_, 0) << 10 | _m5(i_, 1) << 5 | _m5(i_, 2) for i_ in range(32)]
                                   + [i_ << 10 | i_ << 5 | i_ for i_ in range(32)]
                                   + [_jp(i_) << 10 | _jp(i_) << 5 | _jp(i_) for i_ in range(32)]), "j_curves", borrow="auto")
# the outline: bone-white, on what the jab would take. (P47, the lab -- the player: "the outline and the diamond are
# too much ui, just a red outline would be good": red, and it is the whole of the lock's mark)
cart.boot(spec.EDGE_RGB, EDGE_BLACK if EDGE_PALM else 0xE01818 if LAB else 0xFFF4D8)
if EDGE_PALM:
    cart.boot(spec.EDGE_PAL, c555(NEON_RGB) | c555(0xE01818) << 16)


# P30: each blow's own lunge frame (its drive, not its wind-up)
LUNGE_AT = {"jab": 1, "cross": 1, "lead_hook": 6, "rear_hook": 6, "special": 13,
            "lead_uppercut": 8, "rear_uppercut": 8}
LDT = cart.data(Table([LUNGE_AT.get(n_, 0) for n_ in PMN]), "lunge_at")
TURN_LOCK = 10              # frames after a string's blow the pad still does not turn or walk him
FOCUS_REACH, FOCUS_SH = 0.7, -0.6             # the slowed lens: a blow's reach; over his right shoulder
FOCUS_DROP = 0.30                             # ...and down toward the fist's height
SJB = cart.data(Table([base["sj_" + k_] for k_ in SJ_WAYS] + ([base["sj_fwd"]] if L3 else [])),
                "sjump_poses")          # (the fifth: P36's leap, if its blow ends in the air)
SJ_TURN = cart.data(Table([0, 0, 512, 256, 768]), "sjump_turn")   # (by sjump_dir: in, out, left, right)
SJ_RISE = 0.72              # its rise, x the jump's: lower, and longer


# ASCENSION R1 (II, "data-driven"; the room for what comes next): A BODY AS A ROW. Each body's cells are a record of
# thirteen words (REC_OFF); code written once for the seven, a body at a time through a pointer to its record, does
# what seven copies of it did. ER_K the body, ER_R its record.
REC_OFF = {"pos": 0, "old": 2, "yaw": 4, "st": 5, "hp": 6, "stun": 7, "fl": 8, "ph": 9, "clk": 10, "walk": 11, "t": 12}
# VI-1 (the player, of enemies that know what he sees: "i agree if the fast sensor only paint"; "a comment on dread for
# the behavior, i like all youve talked about so far" -- TND-DIRECTION 14): SEEN IS WHAT THE GLASS SHOWED. A body was
# "seen" when it was listed (in the lens, in the store); now when the last paint showed GLASS_MIN of its pixels -- a
# wall or another body before it hides it. Only a body seen so tells and lands: THE UNSEEN NEVER STRIKE (a side
# is taken as before: those waiting stand behind the two who fight, hidden by them -- measured, gated they never came). And a body waiting its turn moves by it: unseen it hurries to its place, seen it eases (turn away and they
# are nearer; look and they slow). Not under the cut film (the rules it was cut under). TND_GLASS=0: as before.
if PERC_ON:
    PIDX = cart.var("perc_idx", len(ENEMY))      # (each body's place in the last list painted, +1; 0 not listed)
    # (THE GLASS'S ANSWERS ARE KEPT IN THE STATE. They lie outside it -- a paint writes them -- and the title's paint
    # is not the floor's: a film started with the title's answers, and went its own way from its first frame. So what
    # the play reads of them is kept here, each frame (perc_*, glass_seen); a floor TAKEN marks it stale (glass_stale)
    # before it is copied, and the frame after -- in the run and in the film alike -- keeps what is kept instead of
    # reading the paint. glass_old: a film carried from a cart before VI-1 (games/tnd/tools/tnd_film_migrate.py) -- its rules)
    YGS, GSTALE, GLOLD = cart.var("glass_seen", len(ENEMY)), cart.var("glass_stale"), cart.var("glass_old")
    YGV = cart.var("glass_view", len(ENEMY))     # (VI-2: 0..3, as above; kept like glass_seen)
    if SURGE_ON:
        PRS, SRG, SRGS = cart.var("pack_pressure"), cart.var("pack_surge"), cart.var("pack_surge_sound")
if BODY_ROWS:
    ER_K, ER_R = cart.var("row_k"), cart.var("row_rec")


def r_at(g, f, extra=0):
    """( -- addr ) of field f (+extra) of the body ER_R points at"""
    o = REC_OFF[f] + extra
    g.load(ER_R)
    if o:
        g.push(o).emit("add")
    return g


def r_ld(g, f, extra=0):
    return r_at(g, f, extra).emit("loadi")


def r_st(g, f, extra=0):
    """( v -- )"""
    return r_at(g, f, extra).emit("storei")


def r_set(g, f, v, extra=0):
    g.push(v) if -(1 << 23) <= v < (1 << 23) else g.push32(v)
    return r_st(g, f, extra)


def a_at(g, arr):
    """( -- addr ) of the body's own word of a per-body array"""
    return g.push(int(arr)).load(ER_K).emit("add")


def enemy_hurt_row(g):
    """enemy_hurt, for the body ER_K / ER_R"""
    eh = g.label("ehurtr")
    g.emit(f"call {L_DMGX}")
    g.load(ER_R).store(STB).emit(f"call {L_STAIN}")
    r_ld(g, "hp").load(W["dmg"]).emit("sub")
    if TYRANT:                                 # (K6: a blow leaves the Tyrant his phase's least: never two marks at once)
        g.load(ER_K).push(ENEMY[-1]["k"]).emit("eq").load(TYPH).emit("mul", f"jz {eh}_ty")
        g.emit("dup").load(TYFL).emit("lt", f"jz {eh}_ty")
        g.emit("drop").load(TYFL)
        g.mark(f"{eh}_ty")
    g.emit("dup")
    r_st(g, "hp")
    g.load(CENE).emit(f"jz {eh}_m")
    g.emit("drop")
    r_set(g, "hp", 99).emit(f"jmp {eh}")
    g.mark(f"{eh}_m")
    g.push(1).emit("lt", f"jz {eh}")
    r_set(g, "st", 2)
    r_set(g, "t", 0)
    g.load(ER_R).store(YAB).load(ER_K).store(YK).emit(f"call {L_RUPT}")
    g.mark(eh)
    g.load(W["stop"])
    r_st(g, "stun")
    r_set(g, "fl", 8)
    r_set(g, "walk", 0)


def enemy_hurt(g, e):
    """w_dmg off what enemy e can take, and w_stop frames it is held: it
    flashes; with nothing left it goes down"""
    eh = g.label("ehurt")
    g.emit(f"call {L_DMGX}")
    g.push(int(e["pos"])).store(STB).emit(f"call {L_STAIN}")        # (B1: the floor under it keeps the blow)
    g.load(e["hp"]).load(W["dmg"]).emit("sub", "dup").store(e["hp"])
    g.load(CENE).emit(f"jz {eh}_m")
    g.emit("drop").set(e["hp"], 99).emit(f"jmp {eh}")
    g.mark(f"{eh}_m")
    g.push(1).emit("lt", f"jz {eh}")
    g.set(e["st"], 2).set(e["t"], 0)
    g.push(int(e["pos"])).store(YAB).set(YK, e["k"]).emit(f"call {L_RUPT}")
    g.mark(eh)
    g.load(W["stop"]).store(e["stun"]).set(e["fl"], 8).set(e["walk"], 0)


def steer_head(g, to_cell):
    """turn his BODY (HEAD) toward to_cell by the pivot knob, the short way;
    his steering (YAW) is put back as it was"""
    g.load(to_cell).store(W["head"])
    g.load(YAW).store(YKEEP).load(HEAD).store(YAW)
    knob(g, "pivot").store(W["dg"]).emit(f"call {L_STEER}")
    g.load(YAW).store(HEAD).load(YKEEP).store(YAW)


def knob(g, name):
    """push the knob: its cell where this build's tuner turns it, else the
    value it is settled at"""
    names = [k_[0] for k_ in KNOBS]
    if (BASE or TUNEPAUSE) and name in names:
        if TUNEPAUSE:
            KNOB_READ.add(name)
        return g.load(int(KN) + names.index(name))
    return g.push32(SETTLED[name])


J = int(0.05 * ONE)                             # the shake, lateral
BUFFER, STRING = 10, 22


def fresh(bit):
    """push 1 when `bit` went down this frame"""
    p.emit("load 1").push(bit).emit("and").push(0).emit("eq")   # up now?
    p.load(PV).push(bit).emit("and", "or").push(0).emit("eq")   # ...or down before


def row(table_cell_or_sym, mv_cell, field, const_table=True):
    """push field of move row [mv]: table base (a constant symbol, or a
    cell holding one) + NMR * mv + field, loaded"""
    if const_table:
        p.push(int(table_cell_or_sym))
    else:
        p.load(table_cell_or_sym)
    p.load(mv_cell).push(NMR).emit("mul", "add").push(MR[field]).emit("add", "loadi")


# THE BUTTONS, as the player asked for them on glass (2026-11-20): X the
# string, Y the haymaker, A the jump, B the gun -- the launchers keep their
# physical pairs, A+X (carve+jump) and Y+B (shoot+special)
BTN = (("carve", spec.PAD_X), ("special", spec.PAD_Y),
       ("jump", spec.PAD_A), ("shoot", spec.PAD_B))
GT = {b: cart.var("g_t_" + b) for b, _ in BTN}       # frames held, 0 = up
GC = {b: cart.var("g_c_" + b) for b, _ in BTN}       # read as a chord
L_MUSIC = p.label("music")
tl = p.label("title")
# P14: THE CARD'S FRAME, in the title and the fight alike. The read waits
# for frame 60 -- gen_save.py's first version read at frame 1 and got zero
# every time, the card not yet answering -- and is asked exactly once.
cd = p.label("card")
p.load(spec.SD_GO).emit(f"jz {cd}_free", f"jmp {cd}")        # one in flight
p.mark(f"{cd}_free")
p.load(CARDF).push(1).emit("and", f"jz {cd}_ask")
p.load(CARDF).push(3).emit("eq", f"jz {cd}")                   # asked, and owed
p.set(CARDF, 1).push(spec.SD_SAVE).emit(f"jmp {cd}_go")
p.mark(f"{cd}_ask")
p.push(59).load(spec.REG_FRAME).emit("lt", f"jz {cd}")
p.load(CARDF).push(1).emit("or").store(CARDF)
p.push(spec.SD_READ)
p.mark(f"{cd}_go")                                           # (the direction rides the stack)
p.set(spec.SD_SLOT, SAVE_SLOT).set(spec.SD_OFF, 0)
p.set(spec.SD_DST, int(CARDV)).set(spec.SD_LEN, 2)
p.store(spec.SD_GO)
p.mark(cd)
pc_ = p.label("palcard")
p.load(spec.SD_GO).emit(f"jz {pc_}_free", f"jmp {pc_}")                   # (one in flight: the full game's first)
p.mark(f"{pc_}_free")
p.load(PRF).push(1).emit("and", f"jz {pc_}_ask")
p.load(PRF).push(2).emit("and", f"jz {pc_}_land")
p.load(PRF).push(4).emit("and", f"jz {pc_}")
# owed: summed, and saved
p.push(0)
for i_ in range(7):
    p.load(int(PRC) + i_).emit("add")
p.store(int(PRC) + 7)
p.load(PRF).push(4).emit("sub").store(PRF)
p.push(spec.SD_SAVE).emit(f"jmp {pc_}_go")
p.mark(f"{pc_}_ask")
p.push(63).load(spec.REG_FRAME).emit("lt", f"jz {pc_}")                   # (after the card's own read at 60)
p.load(CARDF).push(1).emit("and", f"jz {pc_}")
p.load(PRF).push(1).emit("or").store(PRF)
p.push(spec.SD_READ)
p.mark(f"{pc_}_go")
p.set(spec.SD_SLOT, PSAVE_SLOT).set(spec.SD_OFF, 0)
p.set(spec.SD_DST, int(PRC)).set(spec.SD_LEN, 8)
p.store(spec.SD_GO).emit(f"jmp {pc_}")
# landed: a record only if it says so -- the magic, the version, the sum; else a fresh one
p.mark(f"{pc_}_land")
p.load(PRF).push(2).emit("or").store(PRF)
p.load(int(PRC)).push32(PREC_MAGIC).emit("eq").load(int(PRC) + 1).push(PREC_VER).emit("eq", "and")
p.push(0)
for i_ in range(7):
    p.load(int(PRC) + i_).emit("add")
p.load(int(PRC) + 7).emit("eq", "and", f"jz {pc_}_fresh", f"jmp {pc_}")
p.mark(f"{pc_}_fresh")
for i_ in range(8):
    p.set(int(PRC) + i_, 0)
p.push32(PREC_MAGIC).store(int(PRC)).set(int(PRC) + 1, PREC_VER)
p.mark(pc_)
if CITYSAVE:
    # (CITYSAVE: THE CITY'S SAVE on the card -- slot 6, the film's file, words 64..79. Asked once, past frame 700 (the
    #  title's runs out, the HUD in); checked a dozen frames on; written when a save point owes it)
    cs_ = p.label("citycard")
    _magic_ok(p, cs_)
    p.load(spec.SD_GO).emit(f"jz {cs_}_free", f"jmp {cs_}")
    p.mark(f"{cs_}_free")
    if CITYPAGE:                                                                    # (owed only on the city's pages)
        p.load(PAGEC).emit(f"jz {cs_}_nw")
    p.load(SVF).push(16).emit("and", f"jz {cs_}_nw")
    p.load(SVF).push(16).emit("sub").push(64).emit("or").store(SVF)                 # (written: not owed, and held)
    p.set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, CS_OFF).set(spec.SD_DST, REC).set(spec.SD_LEN, 16)
    p.set(spec.SD_GO, spec.sd_go(spec.SD_SAVE, 15)).emit(f"jmp {cs_}")
    p.mark(f"{cs_}_nw")
    p.load(SVF).push(32).emit("and", f"jz {cs_}_ask")
    p.load(SVF).push(128).emit("and", f"jz {cs_}_chk", f"jmp {cs_}")
    p.mark(f"{cs_}_chk")
    p.load(spec.REG_FRAME).load(SVF).emit("shr 16", "sub").push(0xFFFF).emit("and").push(12).emit("lt", f"jz {cs_}_val", f"jmp {cs_}")
    p.mark(f"{cs_}_val")
    p.load(SVF).push(128).emit("or").store(SVF)
    p.load(REC).push32(CS_MAGIC).emit("eq").load(REC + 1).push(CS_VER).emit("eq", "and")
    p.load(REC + 2).push(len(SV_NODES)).emit("lt", "and", f"jz {cs_}")             # (the sum is written; the Forge's page has no room to add it)
    p.load(SVF).push(64).emit("or").store(SVF).emit(f"jmp {cs_}")                 # (a save: THE CITY opens its own)
    p.mark(f"{cs_}_ask")
    p.push(700).load(spec.REG_FRAME).emit("lt", f"jz {cs_}")
    p.load(spec.REG_FRAME).emit("shl 16").load(SVF).emit("or").push(32).emit("or").store(SVF)
    p.set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, CS_OFF).set(spec.SD_DST, REC).set(spec.SD_LEN, 16)
    p.set(spec.SD_GO, spec.sd_go(spec.SD_READ, 2))
    p.mark(cs_)
def _hud_card_read(g_):
    """( -- ) HUDCARD: block HUD_K of the card's part into HUD_BUF, landing the frame after"""
    g_.set(spec.SD_SLOT, MUS_SLOT_HUD).load(HUD_K).push(spec.SD_MAX).emit("mul").push32(HUD_CARD_OFF).emit("add").store(spec.SD_OFF)
    # (a wait of TWO, as the record's own reads: on the Pocket city31 to city36 asked a wait of one, the card's measured
    #  latency -- but that is when the card is READY, in whole frames, and the landing at that frame's end came first: what
    #  landed was the buffer's last block, whole. The law's card is never late, so the law never showed it.)
    g_.set(spec.SD_DST, HUD_BUF).set(spec.SD_LEN, spec.SD_MAX).set(spec.SD_GO, spec.sd_go(spec.SD_READ, 2))
    g_.addi(HUD_K, 1).set(HUD_LAND, 1)


def _hud_step(p, L_HALT, paint=True):
    """one frame of the HUD's plates going out to the far memory (P127/HUDPACK): the boot's, and (ZNLOAD) the
    machine's name's page, which runs the same frames while its film plays"""
    hl_ = p.label("hudload")
    p.load(HLD).emit(f"jz {hl_}")
    if HUDCARD:
        # (HUDCARD: the card's part to the stage, a block a request, from frame 64 while the card is idle; a frame that
        #  sends a block to the far memory takes the far mover, so the run waits a frame -- HLD is not counted. The name's
        #  page asks for none in its last twelve frames: its cells, the block's among them, are put back at the handoff,
        #  and the game's page goes on from the count)
        ck_ = p.label("hudcard")
        if paint and CITYPAGE:                   # (the boot is the Forge's page's: the city's pages know theirs and carry none of it)
            p.load(PAGEC).emit(f"jz {ck_}_pg", f"jmp {ck_}_skip")
            p.mark(f"{ck_}_pg")
        p.load(HUD_K).push(HUD_NB + 1).emit("lt", f"jz {ck_}")
        p.push(63).load(spec.REG_FRAME).emit("lt", f"jz {ck_}")
        p.load(spec.SD_GO).emit(f"jz {ck_}_i", f"jmp {ck_}")
        p.mark(f"{ck_}_i")
        p.load(HUD_LAND).emit(f"jz {ck_}_r")
        # (the block landed: its words summed against its last -- on the Pocket a card can be a frame late, and what its
        #  buffer held then is what lands; wrong, the same block is asked again)
        _si, _sv = FILM_LO + 2 * spec.DMA_MAX, FILM_LO + 2 * spec.DMA_MAX + 3
        p.set(_si, HUD_BUF).set(_sv, 0)
        p.mark(f"{ck_}_sum")
        p.load(_sv).load(_si).emit("loadi", "add").store(_sv)
        p.addi(_si, 1).load(_si).push(HUD_BUF + HUD_BP).emit("lt", f"jz {ck_}_sd", f"jmp {ck_}_sum")
        p.mark(f"{ck_}_sd")
        p.load(_sv).load(HUD_K).emit("add").load(HUD_BUF + HUD_BP).emit("eq", f"jz {ck_}_bad", f"jmp {ck_}_good")
        p.mark(f"{ck_}_bad")
        p.addi(HUD_K, -1).set(HUD_LAND, 0).emit(f"jmp {ck_}_r")
        p.mark(f"{ck_}_good")
        p.load(HUD_K).push(1).emit("sub").push(HUD_BP).emit("mul").push32(HUD_STAGE).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, HUD_BUF).set(spec.FAR_LEN, HUD_BP).set(spec.FAR_GO, spec.FAR_STORE).set(HUD_LAND, 0)
        p.load(HUD_K).push(HUD_NB).emit("lt", f"jz {ck_}_d")
        if not paint:
            p.load(spec.REG_FRAME).push(TL - 12).emit("lt", f"jz {ck_}_hold")
        _hud_card_read(p)
        if not paint:
            p.mark(f"{ck_}_hold")
        p.emit(f"jmp {L_HALT}")
        p.mark(f"{ck_}_d")
        p.set(HUD_K, HUD_NB + 1).emit(f"jmp {L_HALT}")
        p.mark(f"{ck_}_r")
        p.load(HUD_K).push(HUD_NB).emit("lt", f"jz {ck_}")
        if not paint:
            p.load(spec.REG_FRAME).push(TL - 12).emit("lt", f"jz {ck_}")
        _hud_card_read(p)
        p.mark(ck_)
        # (...and a run is not asked of the stage before the stage has it: the next one's words -- from the last run's
        #  end, the length the run before brought -- against the blocks sent on)
        # (THE STAGE IS READ A WINDOW AT A TIME: the far mover takes one request a frame, and the frame that lays a run out
        #  sends it to the far memory -- a run asked of the stage in that frame replaced the store (cities 31 to 34 lost
        #  every staged run so). So the buffer holds 4,096 words of the stage from HUD_WB, the runs in it are laid out one
        #  a frame with no asking, and when the next is not wholly in it a frame of its own (HUD_PEND) brings the window
        #  from that run on -- once the stage has it)
        gd_ = p.label("hudstaged")
        _in, _sp = FILM_LO + spec.DMA_MAX, FILM_LO + 2 * spec.DMA_MAX + 4
        p.load(HUD_PEND).emit(f"jz {gd_}")
        p.load(HUD_K).push(HUD_NB).emit("lt", f"jz {gd_}_all")
        p.load(HUD_K).push(2).emit("sub", "maxi 0").push(HUD_BP).emit("mul")
        p.load(_sp).push32(int(HP_CRAM) + HUD_SPLIT).emit("sub").push(spec.DMA_MAX).emit("add", "lt", f"jz {gd_}_ask", f"jmp {L_HALT}")
        p.mark(f"{gd_}_all")
        p.load(HUD_LAND).emit(f"jz {gd_}_ask", f"jmp {L_HALT}")                          # (the last block not sent on yet)
        p.mark(f"{gd_}_ask")
        p.load(_sp).push32(HUD_STAGE - int(HP_CRAM) - HUD_SPLIT).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, _in).set(spec.FAR_LEN, spec.DMA_MAX).set(spec.FAR_GO, spec.FAR_FETCH)
        p.load(_sp).store(HUD_WB).set(HUD_RP, _in)
        p.load(_sp).load(HUD_NL).emit("add").store(_sp).set(HUD_PEND, 0).emit(f"jmp {L_HALT}")
        p.mark(gd_)
        if paint and CITYPAGE:
            p.mark(f"{ck_}_skip")
    p.addi(HLD, -1)
    if paint:
        for k_ in range(3):                            # (nothing of the game's is laid yet: three entries hidden, the fourth black)
            p.set(spec.CO_BASE + 1 + k_ * spec.CO_STRIDE + 2, 0)
        p.set(spec.CO_BASE, 4).rect(3, 0, 0, spec.W - 1, spec.H - 1, 0x000000, 16)
    if HUDPACK:
        # (HUDPACK: OUT the run laid out, IN the packed run the mover brought; their state past both, in the film's
        #  state region -- the boot image lays all of it again after. A WHOLE run a frame, a repeat laid four words at
        #  a time (half a run a frame, one word at a time, made the boot's loading twice as long: 7 s with the
        #  tutorial's plates))
        OUT_, IN_ = FILM_LO, FILM_LO + spec.DMA_MAX
        SI_, SO_, SN_, SV_, SP_ = (FILM_LO + 2 * spec.DMA_MAX + k_ for k_ in range(5))
        assert SP_ < FILM_LO + FILM_N
        p.load(HLD).push(HP_RUNS).emit("eq", f"jz {hl_}_x")
        p.push32(int(HP_CRAM)).store(spec.DMA_SRC).set(spec.DMA_DST, IN_).set(spec.DMA_LEN, HP_L0).set(spec.DMA_GO, 1)
        p.push32(int(HP_CRAM) + HP_L0).store(SP_).emit(f"jmp {L_HALT}")
        p.mark(f"{hl_}_x")
        if HUDCARD:
            p.load(HUD_RP).push(1).emit("add").store(SI_).set(SO_, OUT_)     # (HUDCARD: the run where it lies in the buffer)
        else:
            p.set(SI_, IN_ + 1).set(SO_, OUT_)
        p.mark(f"{hl_}_l")
        p.load(SO_).push(OUT_ + spec.DMA_MAX).emit("lt", f"jz {hl_}_d")
        p.load(SI_).emit("loadi")
        p.addi(SI_, 1)
        p.emit("dup").push(0).emit("lt", f"jz {hl_}_lit")
        p.emit("dup", "shr 16").push(0x7FFF).emit("and").store(SN_).push(0xFFFF).emit("and").store(SV_)
        p.mark(f"{hl_}_q")                                                      # (four at a time while four are left)
        p.push(3).load(SN_).emit("lt", f"jz {hl_}_r")
        p.load(SV_).load(SO_).emit("storei")
        for k_ in (1, 2, 3):
            p.load(SV_).load(SO_).push(k_).emit("add", "storei")
        p.load(SO_).push(4).emit("add").store(SO_).load(SN_).push(4).emit("sub").store(SN_).emit(f"jmp {hl_}_q")
        p.mark(f"{hl_}_r")                                                      # (the last of it, one at a time)
        p.load(SN_).emit(f"jz {hl_}_l")
        p.load(SV_).load(SO_).emit("storei")
        p.addi(SO_, 1).addi(SN_, -1).emit(f"jmp {hl_}_r")
        p.mark(f"{hl_}_lit")
        p.load(SO_).emit("storei")
        p.addi(SO_, 1).emit(f"jmp {hl_}_l")
        p.mark(f"{hl_}_d")                                                      # (the run out)
        p.push(HP_RUNS - 1).load(HLD).emit("sub")
        if HP_MAIN != HP_RUNS:                                                  # (the tutorial's runs: to their own region)
            p.emit("dup").push(HP_MAIN).emit("lt").push(1).emit("xor").push32(TP_FAR - HP_FAR - HP_MAIN * spec.DMA_MAX).emit("mul", "swap")
            p.push(spec.DMA_MAX).emit("mul", "add").push32(HP_FAR).emit("add").store(spec.FAR_ADDR)
        else:
            p.push(spec.DMA_MAX).emit("mul").push32(HP_FAR).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, OUT_).set(spec.FAR_LEN, spec.DMA_MAX).set(spec.FAR_GO, spec.FAR_STORE)
        if HUDCARD:                                                             # (past the split: from the stage's window)
            hs_ = p.label("hudstage")
            p.load(HUD_RP).emit("loadi", "dup").store(HUD_NL).emit(f"jz {L_HALT}")          # (the next run's length; none: the last)
            p.load(SP_).push32(int(HP_CRAM) + HUD_SPLIT).emit("lt", f"jz {hs_}")
            p.load(SP_).store(spec.DMA_SRC).set(spec.DMA_DST, IN_).load(HUD_NL).store(spec.DMA_LEN).set(spec.DMA_GO, 1)
            p.set(HUD_RP, IN_)
            p.load(SP_).load(HUD_NL).emit("add").store(SP_).emit(f"jmp {L_HALT}")
            p.mark(hs_)
            # (wholly in the window: 0 <= SP - WB and SP - WB + its length <= 4,096 -- then it is there already)
            p.load(HUD_WB).emit(f"jz {hs_}_ask")
            p.load(SP_).load(HUD_WB).emit("sub").load(HUD_NL).emit("add").push(spec.DMA_MAX + 1).emit("lt", f"jz {hs_}_ask")
            p.load(SP_).load(HUD_WB).emit("sub").push(IN_).emit("add").store(HUD_RP)
            p.load(SP_).load(HUD_NL).emit("add").store(SP_).emit(f"jmp {L_HALT}")
            p.mark(f"{hs_}_ask")
            p.set(HUD_PEND, 1).emit(f"jmp {L_HALT}")                            # (asked next frame, above)
        else:
            p.load(IN_).emit(f"jz {L_HALT}")
            p.load(SP_).store(spec.DMA_SRC).set(spec.DMA_DST, IN_).load(IN_).store(spec.DMA_LEN).set(spec.DMA_GO, 1)
        p.load(SP_).load(IN_).emit("add").store(SP_).emit(f"jmp {L_HALT}")
    else:
        p.load(HLD).push(spec.DMA_MAX).emit("mul").push32(int(HP_CRAM)).emit("add").store(spec.DMA_SRC)
        p.set(spec.DMA_DST, FILM_LO).set(spec.DMA_LEN, spec.DMA_MAX).set(spec.DMA_GO, 1)
        p.load(HLD).push(spec.DMA_MAX).emit("mul").push32(HP_FAR).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, FILM_LO).set(spec.FAR_LEN, spec.DMA_MAX).set(spec.FAR_GO, spec.FAR_STORE)
        p.emit(f"jmp {L_HALT}")
    p.mark(hl_)


if FILM:
    L_HALT = p.label("halt")
    fh_ = p.label("film")
    SA_ = spec.PAD_START | spec.PAD_A
    if HUDPL:                                                                   # (P127: the HUD's plates go out first)
        _hud_step(p, L_HALT)
    if BEST:
        # B2: THE CARD'S FILM, read before the title (best_read: 1 its head asked, 2 its head judged, 3 a block
        # asked of the card, 4 that block put in the far memory; nothing: done). The glass is black as it was.
        br_ = p.label("bestread")
        p.load(BRD).emit(f"jz {br_}")
        p.load(spec.SD_GO).load(spec.FAR_GO).emit("or", f"jz {br_}_free", f"jmp {L_HALT}")
        p.mark(f"{br_}_free")
        p.load(BRD).push(1).emit("eq", f"jz {br_}_2")
        p.push(69).load(spec.REG_FRAME).emit("lt", f"jz {L_HALT}")               # (after the card's own read at 60, and the record's)
        p.set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, 0).set(spec.SD_DST, int(BST)).set(spec.SD_LEN, 16).set(spec.SD_GO, spec.SD_READ)
        p.set(BRD, 2).emit(f"jmp {L_HALT}")
        p.mark(f"{br_}_2")
        p.load(BRD).push(2).emit("eq", f"jz {br_}_3")
        p.load(int(BST)).push32(BF_MAGIC).emit("eq").load(int(BST) + 1).push(BF_VER).emit("eq", "and")
        p.load(int(BST) + 2).push32(BF_STAMP).emit("eq", "and")
        p.push(59).load(int(BST) + 3).emit("lt", "and").load(int(BST) + 3).push(BF_FRAMES + 1).emit("lt", "and", f"jz {br_}_no")
        if FILMSAFE:
            p.load(int(BST) + 4).store(BRX).set(BRK, 0)
        p.load(int(BST) + 3).store(BLEN).set(BSLOT, 0).set(BRJ, 0).set(BRD, 3).emit(f"jmp {L_HALT}")
        p.mark(f"{br_}_no")
        p.set(BRD, 0).emit(f"jmp {br_}")
        p.mark(f"{br_}_3")
        p.load(BRD).push(3).emit("eq", f"jz {br_}_4")
        p.load(BRJ).push(BF_BLOCKS).emit("lt", f"jz {br_}_done")
        _best_sd(p, BRJ, spec.SD_READ)
        p.set(BRD, 4).emit(f"jmp {L_HALT}")
        p.mark(f"{br_}_done")
        if FILMSAFE:                                   # (what the card gave back is what was written, or it is no film)
            p.load(BRK).load(BRX).emit("eq", f"jz {br_}_no")
        # (B3, the player: "the signils on the ground are corrputed now random noise as pixels" -- the seal's page is
        # loaded from the first state that stands (S1), and with the card's film that state is HIS FLOOR'S, where
        # those 680 words are the music's buffer. So the page's own words are brought from the boot's image and
        # loaded here, a frame standing for the paint, before the film is)
        p.push(7777002).store(spec.DMA_SRC).push(7777001).store(spec.DMA_DST).set(spec.DMA_LEN, spec.TEX_WORDS).set(spec.DMA_GO, 1)
        p.set(BHAVE, 0 if TITLEBLANK else 1).set(BRD, 5).emit(f"jmp {L_HALT}")      # (TITLEBLANK: read, not shown)
        p.mark(f"{br_}_4")
        p.load(BRD).push(4).emit("eq", f"jz {br_}_5")
        if FILMSAFE:
            _best_sum(p, BRK, f"{br_}_k")
        _best_far(p, BRJ, f"{br_}_f")
        p.set(spec.FAR_DMEM, int(BST)).set(spec.FAR_LEN, 1024).set(spec.FAR_GO, spec.FAR_STORE)
        p.addi(BRJ, 1).set(BRD, 3).emit(f"jmp {L_HALT}")
        p.mark(f"{br_}_5")
        p.load(BRD).push(5).emit("eq", f"jz {br_}_6")
        p.set(BRD, 6).emit(f"jmp {L_HALT}")              # (its words are in: this frame's paint loads the page)
        p.mark(f"{br_}_6")
        p.set(spec.TEX_SRC, 0).set(TEXOK, 2).set(BRD, 0)
        p.mark(br_)
        if J_ON:                                   # (J: THE SEED, read when the film's read is done and the card is free)
            jr_ = p.label("jread")
            p.load(JRD).emit(f"jz {jr_}")
            p.load(BRD).load(spec.SD_GO).load(spec.FAR_GO).emit("or", "or", f"jz {jr_}_f", f"jmp {jr_}")
            p.mark(f"{jr_}_f")
            p.load(JRD).push(1).emit("eq", f"jz {jr_}_2")
            p.set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, J_OFF).set(spec.SD_DST, JSEED).set(spec.SD_LEN, 16).set(spec.SD_GO, spec.SD_READ)
            p.set(JRD, 2).emit(f"jmp {jr_}")
            p.mark(f"{jr_}_2")
            p.set(JRD, 0)
            p.load(JSEED).push32(J_MAGIC).emit("eq")
            _j_sum(p)
            p.load(JSEED + 15).emit("eq", "and", f"jz {jr_}_no")
            if GARDEN:
                p.set(GST, 1)                      # (THE GARDEN: a seed read is dealt)
            p.emit(f"jmp {jr_}")
            p.mark(f"{jr_}_no")                    # (not a seed: nothing)
            p.set(JI, 0).mark(f"{jr_}_z")
            p.push(0).push(JSEED).load(JI).emit("add", "storei")
            p.addi(JI, 1).load(JI).push(16).emit("lt", f"jz {jr_}", f"jmp {jr_}_z")
            p.mark(jr_)
        if J_ON and GARDEN:
            gd = p.label("garden")
            p.load(GST).emit(f"jz {gd}")
            p.load(GST).push(1).emit("eq", f"jz {gd}_d")
            p.set(GDT, 0).set(GI, 0)                              # (the inscription's total: the payload's nibbles)
            p.mark(f"{gd}_w")
            p.push(JSEED + 1).load(GI).emit("add", "loadi").store(GV).set(GJ, 0)
            p.mark(f"{gd}_n")
            p.load(GDT).load(GV).push(15).emit("and", "add").store(GDT)
            p.load(GV).emit("shr 4").store(GV)
            p.addi(GJ, 1).load(GJ).push(8).emit("lt", f"jz {gd}_ne", f"jmp {gd}_n")
            p.mark(f"{gd}_ne")
            p.addi(GI, 1).load(GI).push(14).emit("lt", f"jz {gd}_we", f"jmp {gd}_w")
            p.mark(f"{gd}_we")
            p.load(GDT).store(GV).set(GND, 0)                     # (its decimal digits, the first first)
            for dv_, dn_ in ((1000, "k"), (100, "h"), (10, "t")):     # (labels by letter: the L1 check reads a label's digits too)
                p.set(GDC, 0)
                p.mark(f"{gd}_s{dn_}")
                # (a thousand is written 125 << 3: the palace's L1 check reads every number in a line as an address,
                #  and one of the three is the word the dead names share)
                _dv = (lambda: p.push(dv_ >> 3).emit("shl 3")) if dv_ == 1000 else (lambda: p.push(dv_))
                p.load(GV)
                _dv()
                p.emit("lt", f"jz {gd}_t{dn_}", f"jmp {gd}_u{dn_}")
                p.mark(f"{gd}_t{dn_}")
                p.load(GV)
                _dv()
                p.emit("sub").store(GV).addi(GDC, 1).emit(f"jmp {gd}_s{dn_}")
                p.mark(f"{gd}_u{dn_}")
                p.load(GDC).load(GND).emit("or", f"jz {gd}_z{dn_}")
                p.load(GDC).push(GDIG).load(GND).emit("add", "storei").addi(GND, 1)
                p.mark(f"{gd}_z{dn_}")
            p.load(GV).push(GDIG).load(GND).emit("add", "storei").addi(GND, 1)
            p.load(GDT).store(GPOS)                               # (where the walk enters: the total, of 78)
            p.mark(f"{gd}_m")
            p.load(GPOS).push(78).emit("lt", f"jz {gd}_m1", f"jmp {gd}_m2")
            p.mark(f"{gd}_m1")
            p.load(GPOS).push(78).emit("sub").store(GPOS).emit(f"jmp {gd}_m")
            p.mark(f"{gd}_m2")
            p.set(GI, 0).set(GDI, 0).set(GST, 2).emit(f"jmp {gd}")
            p.mark(f"{gd}_d")
            p.load(GST).push(2).emit("eq", f"jz {gd}")
            p.set(GDC, 0).set(GCNT, 0)                            # (the card at GPOS of those not yet drawn)
            p.mark(f"{gd}_c")
            p.set(GJ, 0)
            p.mark(f"{gd}_j")
            p.load(GJ).load(GI).emit("lt", f"jz {gd}_free")
            p.push(GDR).load(GJ).emit("add", "loadi").load(GDC).emit("eq", f"jz {gd}_jn")
            p.addi(GDC, 1).emit(f"jmp {gd}_c")
            p.mark(f"{gd}_jn")
            p.addi(GJ, 1).emit(f"jmp {gd}_j")
            p.mark(f"{gd}_free")
            p.load(GCNT).load(GPOS).emit("eq", f"jz {gd}_nx", f"jmp {gd}_got")
            p.mark(f"{gd}_nx")
            p.addi(GCNT, 1).addi(GDC, 1).emit(f"jmp {gd}_c")
            p.mark(f"{gd}_got")
            p.load(GDC).push(GDR).load(GI).emit("add", "storei")
            p.push(GSEAL_T).load(GDC).emit("add", "loadi").push(GSEATS).load(GI).emit("add", "storei")
            p.addi(GI, 1)
            p.load(GI).push(10).emit("lt", f"jz {gd}_done")
            p.load(GPOS).push(GDIG).load(GDI).emit("add", "loadi", "add").store(GPOS)
            p.addi(GDI, 1).load(GDI).load(GND).emit("lt", f"jz {gd}_dz", f"jmp {gd}_dk")
            p.mark(f"{gd}_dz")
            p.set(GDI, 0)
            p.mark(f"{gd}_dk")
            p.push(78).load(GI).emit("sub").store(GV)
            p.mark(f"{gd}_r")
            p.load(GPOS).load(GV).emit("lt", f"jz {gd}_r1", f"jmp {gd}")
            p.mark(f"{gd}_r1")
            p.load(GPOS).load(GV).emit("sub").store(GPOS).emit(f"jmp {gd}_r")
            p.mark(f"{gd}_done")
            p.set(GST, 3)
            p.mark(gd)
    p.load(FLM).emit(f"jz {fh_}")
    p.load(FLM).push(3).emit("eq", f"jz {fh_}_mv")
    if PALACE and HUDPL:
        # ASCENSION M3: THE MENU, over his film -- Up and Down choose (THE PALACE, RECORDS), A or Start takes it: the
        # palace is the run, as Start was; the records are shown over the film until A, B or Start
        mn_ = p.label("menu")
        p.emit("load 1").load(FRP).push(-1).emit("xor", "and").store(LS2)       # (fresh: down now, not before)
        p.emit("load 1").store(FRP)
        for c_ in (YCRU, CSTE, CENE, CINE):                                        # (C3: under his film, the palace's own)
            p.set(c_, 0)
        if RESET_ON:
            # M4: THE RECORD, UNMADE -- the page asks; A alone answers yes (the best floor, rank, combo, longest run and
            # the runs ended are nothing again, and that is owed to the card; the records are shown, empty); B or Start
            # goes back. His film stays until a run of his replaces it (B4: any run does, with no record to pass).
            p.load(MRST).emit(f"jz {mn_}_nr")
            p.load(LS2).push(spec.PAD_B | spec.PAD_START).emit("and", f"jz {mn_}_ra")
            p.set(MRST, 0).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_ra")
            p.load(LS2).push(spec.PAD_A).emit("and", f"jz {mn_}")
            for i_ in range(2, 7):
                p.set(int(PRC) + i_, 0)
            p.load(PRF).push(4).emit("or").store(PRF)
            p.set(MRST, 0).set(MREC, 1).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_nr")
        p.load(MREC).emit(f"jz {mn_}_m")
        p.load(LS2).push(SA_ | spec.PAD_B).emit("and", f"jz {mn_}")
        p.set(MREC, 0).emit(f"jmp {mn_}")
        p.mark(f"{mn_}_m")
        if SETTINGS:
            # SETTINGS: its two pages (MSET 2, 3) -- Up and Down a line; Left and Right its value (0-8; a dev option
            # 0-1); A on DEV OPTIONS the dev page, on a dev option its flip; B back (the dev page to the settings')
            sg_ = f"{mn_}_st"
            p.push(1).load(MSET).emit("lt", f"jz {sg_}_no")
            p.load(LS2).push(spec.PAD_B).emit("and", f"jz {sg_}_nb")
            p.load(MSET).push(3).emit("eq", f"jz {sg_}_b2")
            p.set(MSET, 2).set(SROW, 3).emit(f"jmp {mn_}")
            p.mark(f"{sg_}_b2")
            p.set(MSET, 0).emit(f"jmp {mn_}")
            p.mark(f"{sg_}_nb")
            for b_, d_ in ((spec.PAD_DOWN, 1), (spec.PAD_UP, -1)):
                p.load(LS2).push(b_).emit("and", f"jz {sg_}_r{b_}")
                p.load(SROW).push(d_).emit("add", "maxi 0").load(MSET).push(3).emit("eq", f"jz {sg_}_m{b_}")
                p.emit(f"mini {len(_hp.DV_LINES) - 1}", f"jmp {sg_}_k{b_}")      # (the dev page: its lines)
                p.mark(f"{sg_}_m{b_}")
                p.emit("mini 3")                                                  # (the settings': four)
                p.mark(f"{sg_}_k{b_}")
                p.store(SROW)
                p.mark(f"{sg_}_r{b_}")
            p.load(MSET).push(3).emit("eq", f"jz {sg_}_s")
            p.load(LS2).push(SA_ | spec.PAD_LEFT | spec.PAD_RIGHT).emit("and", f"jz {mn_}")      # (dev: any of them flips it)
            p.push(1 << 12).load(SROW).emit(f"jz {sg_}_d0")                     # (the line's bit: 12, 13, 14)
            p.emit("dup", "add")
            p.load(SROW).push(2).emit("eq", f"jz {sg_}_d0")
            p.emit("dup", "add")
            p.mark(f"{sg_}_d0")
            p.load(SETW).emit("xor").store(SETW).emit(f"jmp {mn_}")
            p.mark(f"{sg_}_s")
            p.load(SROW).push(3).emit("eq", f"jz {sg_}_v")
            p.load(LS2).push(SA_).emit("and", f"jz {mn_}")
            p.set(MSET, 3).set(SROW, 0).emit(f"jmp {mn_}")
            p.mark(f"{sg_}_v")
            # (Left and Right as one step, -1 / +1: the line's nibble by its constant shift -- three cases, not six)
            p.load(LS2).push(spec.PAD_RIGHT).emit("and").push(0).emit("eq", "push 1", "xor")
            p.load(LS2).push(spec.PAD_LEFT).emit("and").push(0).emit("eq", "push 1", "xor", "sub", "dup", f"jz {sg_}_x")   # ( d )
            for r_ in range(3):                                                                         # ( d )
                p.load(SROW).push(r_).emit("eq", f"jz {sg_}_n{r_}")
                p.load(SETW).emit(f"shr {4 * r_}").push(15).emit("and", "swap", "over", "add", "maxi 0", "mini 8")   # ( v v' )
                p.emit("swap", "sub", f"shl {4 * r_}").load(SETW).emit("add").store(SETW).emit(f"jmp {mn_}")
                p.mark(f"{sg_}_n{r_}")
            p.mark(f"{sg_}_x")
            p.emit("drop")
            p.emit(f"jmp {mn_}")
            p.mark(f"{sg_}_no")
        def _setup_open(mn_):                              # (CRUVIEW: the page is read in its preview, not under the film)
            # C3: THE SETUP, open
            p.load(MSET).emit(f"jz {mn_}_ms")
            p.load(LS2).push(spec.PAD_B).emit("and", f"jz {mn_}_sb")
            p.set(MSET, 0).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_sb")
            for b_, d_ in ((spec.PAD_DOWN, 1), (spec.PAD_UP, 7)):                     # (eight lines, round)
                p.load(LS2).push(b_).emit("and", f"jz {mn_}_r{d_}")
                p.load(SROW).push(d_).emit("add").push(7).emit("and").store(SROW)
                p.mark(f"{mn_}_r{d_}")
            for b_, d_ in ((spec.PAD_RIGHT, 1), (spec.PAD_LEFT, -1)):
                p.load(LS2).push(b_).emit("and", f"jz {mn_}_v{b_}")
                p.load(SROW).emit(f"jz {mn_}_fl{b_}")
                p.push(int(SETV)).load(SROW).emit("add", "loadi").push(d_).emit("add", "maxi 0")
                p.push(int(SETM)).load(SROW).emit("add", "loadi").emit("swap", "lt", f"jz {mn_}_vk{b_}")   # (max < v: the max)
                p.push(int(SETM)).load(SROW).emit("add", "loadi").emit(f"jmp {mn_}_vs{b_}")
                p.mark(f"{mn_}_vk{b_}")
                p.push(int(SETV)).load(SROW).emit("add", "loadi").push(d_).emit("add", "maxi 0")
                p.mark(f"{mn_}_vs{b_}")
                p.push(int(SETV)).load(SROW).emit("add", "storei")
                p.push(int(BIT_T)).load(SROW).emit("add", "loadi").load(SDIRTY).emit("or").store(SDIRTY).emit(f"jmp {mn_}_v{b_}")
                p.mark(f"{mn_}_fl{b_}")
                p.load(CRUF).push(d_).emit("add", "maxi 1", "mini 99").store(CRUF)
                p.mark(f"{mn_}_v{b_}")
            p.load(LS2).push(SA_).emit("and", f"jz {mn_}")
            # (begun: who may stand -- nobody chosen is one pawn; how they are; the Crucible's run)
            p.push(int(PWM)).load(int(SETV) + 1).emit("add", "loadi")
            p.load(int(SETV) + 2).emit("shl 1", "or").load(int(SETV) + 3).emit("or").load(int(SETV) + 4).emit("shl 6", "or")
            p.emit("dup", f"jz {mn_}_wz", f"jmp {mn_}_wn")
            p.mark(f"{mn_}_wz")
            p.emit("drop").push(4)
            p.mark(f"{mn_}_wn")
            p.store(CMASK)
            p.load(int(SETV) + 5).store(CSTE).load(int(SETV) + 6).store(CENE).load(int(SETV) + 7).store(CINE)
            if NOBLEED:
                p.emit("load 1").store(SPENT)
            p.set(YCRU, 1).set(MSET, 0).set(MSEL, 2 if LADDER else 0).set(MGO, 1).emit(f"jmp {fh_}_go")
            p.mark(f"{mn_}_ms")
        if not CRUVIEW:
            _setup_open(mn_)
        if LADDER:
            # LADDER: the title is the ladder -- THE CITY (shut), THE FORGE, THE CRUCIBLE, TUTORIAL (shut), SETTINGS
            # (shut); the Forge opens its own -- ENTER, RECORDS, REPLAY (shut), RESET RECORD; B goes back up. Up and
            # Down stop at the ends. A on a shut line does nothing.
            for b_, d_ in ((spec.PAD_DOWN, 1), (spec.PAD_UP, -1)):
                p.load(LS2).push(b_).emit("and", f"jz {mn_}_t{b_}")
                p.load(MSEL).push(d_).emit("add", "maxi 0", f"mini {len(_hp.MAIN_ITEMS) - 1}")
                p.load(MSUB).emit(f"jz {mn_}_k{b_}")
                if CITYSAVE:                                       # (the city's own: two lines)
                    p.load(MSUB).push(2).emit("eq", f"jz {mn_}_cf{b_}")
                    p.emit(f"mini {len(_hp.CITY_ITEMS) - 1}", f"jmp {mn_}_k{b_}")
                    p.mark(f"{mn_}_cf{b_}")
                p.emit(f"mini {len(_hp.FORGE_ITEMS) - 1}")
                p.mark(f"{mn_}_k{b_}")
                p.store(MSEL)
                p.mark(f"{mn_}_t{b_}")
            if REPLAY:
                p.load(MRPL).emit(f"jz {mn_}_np")
                p.load(LS2).push(SA_ | spec.PAD_B).emit("and", f"jz {mn_}")
                p.set(MRPL, 0).emit(f"jmp {mn_}")
                p.mark(f"{mn_}_np")
            if CITYSAVE:
                # (THE CITY's own: B back up; A on CONTINUE -- his keys, the sectors he had been in, and the save point to
                #  stand at; on NEW GAME -- none, and the start)
                p.load(MSUB).push(2).emit("eq", f"jz {mn_}_ncs")
                p.load(LS2).push(spec.PAD_B).emit("and", f"jz {mn_}_cb")
                p.set(MSUB, 0).set(MSEL, 0).emit(f"jmp {mn_}")
                p.mark(f"{mn_}_cb")
                p.load(LS2).push(SA_).emit("and", f"jz {mn_}")
                p.load(MSEL).emit(f"jz {mn_}_cc", f"jmp {mn_}_cty")
                p.mark(f"{mn_}_cc")
                p.load(SVF).push32(~(31 << 8) & 0xFFFFFFFF).emit("and").load(REC + 2).push(1).emit("add", "shl 8", "or").store(SVF)
                p.emit(f"jmp {mn_}_cty")                          # (the run's start, as THE CITY's: CONTINUE's bits set)
                p.mark(f"{mn_}_ncs")
            p.load(MSUB).emit(f"jz {mn_}_top")
            p.load(LS2).push(spec.PAD_B).emit("and", f"jz {mn_}_fa")
            p.set(MSUB, 0).set(MSEL, 1).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_fa")
            p.load(LS2).push(SA_).emit("and", f"jz {mn_}")
            p.load(MSEL).emit(f"jz {mn_}_enter")
            p.load(MSEL).push(1).emit("eq", f"jz {mn_}_f2")
            p.set(MREC, 1).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_f2")
            if REPLAY:                                             # (REPLAY: his film from its top, as its end does)
                p.load(MSEL).push(2).emit("eq", f"jz {mn_}_f3")
                p.set(MRPL, 1).set(FLM, 1).push(int(FILM_IMG)).store(FIMG).emit(f"jmp {mn_}")
                p.mark(f"{mn_}_f3")
            p.load(MSEL).push(3).emit("eq", f"jz {mn_}")
            p.set(MRST, 1).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_enter")
            if SETTINGS:                                           # (INPUTS: the Crucible's column in the Forge's run)
                p.load(SETW).emit("shr 12").push(1).emit("and").store(CINE)
            if NOBLEED:
                p.emit("load 1").store(SPENT)
            p.set(MSUB, 0).set(MGO, 1).emit(f"jmp {fh_}_go")
            p.mark(f"{mn_}_top")
            p.load(LS2).push(SA_).emit("and", f"jz {mn_}")
            if CITYRUN:                                            # (THE CITY: his run through the courtyards, at once)
                p.load(MSEL).emit(f"jz {mn_}_cty", f"jmp {mn_}_ncty")
                p.mark(f"{mn_}_cty")
                if SETTINGS:
                    p.load(SETW).emit("shr 12").push(1).emit("and").store(CINE)
                if NOBLEED:
                    p.emit("load 1").store(SPENT)
                if CITYSAVE:                                       # (CONTINUE: its keys, and on; a save held, and not yet in the city's own: open it)
                    p.load(SVF).push(15 << 8).emit("and", f"jz {mn_}_ck")
                    p.load(REC + 3).store(KEYS).emit(f"jmp {mn_}_cgo")
                    p.mark(f"{mn_}_ck")
                    p.load(MSUB).emit(f"jz {mn_}_c0", f"jmp {mn_}_cn")
                    p.mark(f"{mn_}_c0")
                    p.load(SVF).push(64).emit("and", f"jz {mn_}_cn")
                    p.set(MSUB, 2).set(MSEL, 0).emit(f"jmp {mn_}")
                    p.mark(f"{mn_}_cn")
                    p.load(SVF).push32(~(31 << 8) & 0xFFFFFFFF).emit("and").push(1 << 12).emit("or").store(SVF)   # (NEW GAME: nowhere been -- the city's page clears them)
                if CITYLOCKS:
                    p.set(KEYS, 0)                                 # (CITYLOCKS: a run begins with no keys)
                if CITYSAVE:
                    p.mark(f"{mn_}_cgo")
                p.set(CITYF, 1).set(MSUB, 0).set(MSEL, 0).set(MGO, 1).emit(f"jmp {fh_}_go")
                p.mark(f"{mn_}_ncty")
                if CITYPAGE:                                       # (on the city's page: the mode off, and the frame over --
                    p.load(PAGEC).emit(f"jz {mn_}_pf")             #  its code knows the city on; the Forge's page takes the
                    p.set(CITYF, 0).set(FRP, 0).emit("halt")       #  choice, the press made fresh again for it)
                    p.mark(f"{mn_}_pf")
                p.set(CITYF, 0)                                    # (anything else chosen: not the city)
            p.load(MSEL).push(1).emit("eq", f"jz {mn_}_c")
            p.set(MSUB, 1).set(MSEL, 0).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_c")
            p.load(MSEL).push(2).emit("eq", f"jz {mn_}_cs")
            if CRUVIEW:                                            # (CRUVIEW: its setup over a run of its own)
                _cru_cells(p, f"{mn_}_cv")
                if NOBLEED:
                    p.emit("load 1").store(SPENT)
                p.set(YCRU, 1).set(MSET, 1).set(SROW, 0).set(MGO, 1).emit(f"jmp {fh_}_go")
            else:
                p.set(MSET, 1).set(SROW, 0).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_cs")
            if TUTORIAL:
                p.load(MSEL).push(3).emit("eq", f"jz {mn_}_tn")
                p.set(CMASK, sum(1 << k_ for k_ in (_tu.PAWN, _tu.COMMON, _tu.ELITE, _tu.TYRANT))).set(CSTE, 1).set(CENE, 1).set(CINE, 0).set(CRUF, 1)
                if NOBLEED:
                    p.emit("load 1").store(SPENT)
                p.set(YCRU, 1).set(MSET, 4).set(SROW, 0).set(KPV, 0).set(MGO, 1).emit(f"jmp {fh_}_go")
                p.mark(f"{mn_}_tn")
            if SETTINGS:
                p.load(MSEL).push(4).emit("eq", f"jz {mn_}")
                p.set(MSET, 2).set(SROW, 0).emit(f"jmp {mn_}")
            else:
                p.emit(f"jmp {mn_}")
        _nl = len(_hp.MENU_ITEMS)
        for b_, d_ in (() if LADDER else ((spec.PAD_DOWN, 1), (spec.PAD_UP, _nl - 1))):             # (the lines, round)
            p.load(LS2).push(b_).emit("and", f"jz {mn_}_t{d_}")
            p.load(MSEL).push(d_).emit("add", "dup").push(_nl).emit("lt", f"jz {mn_}_w{d_}", f"jmp {mn_}_s{d_}")
            p.mark(f"{mn_}_w{d_}")
            p.push(_nl).emit("sub")
            p.mark(f"{mn_}_s{d_}")
            p.store(MSEL)
            p.mark(f"{mn_}_t{d_}")
        if not LADDER:
            p.load(LS2).push(SA_).emit("and", f"jz {mn_}")
            if RESET_ON:
                p.load(MSEL).push(3).emit("eq", f"jz {mn_}_n3")
                p.set(MRST, 1).emit(f"jmp {mn_}")
                p.mark(f"{mn_}_n3")
            p.load(MSEL).push(2).emit("eq", f"jz {mn_}_go")
            p.set(MREC, 1).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_go")
            p.load(MSEL).emit(f"jz {mn_}_pal")                                        # (C3: the Crucible's line opens its setup)
            p.set(MSET, 1).set(SROW, 0).emit(f"jmp {mn_}")
            p.mark(f"{mn_}_pal")
            p.set(MGO, 1).emit(f"jmp {fh_}_go")
        p.mark(mn_)
        # C3: THE VALUES' COLUMN: a line whose value has changed has its cell moved out (the cart's sheet -> the far
        # memory, as the feed's lines are), one a frame, when the movers are free -- so the column is laid before he
        # ever opens the page, and a changed line is a frame behind his thumb at most
        def _setup_col():                                  # (CRUVIEW: the same mover in the preview)
            sc_ = p.label("setupcol")
            p.load(SDIRTY).emit(f"jz {sc_}")
            p.load(spec.DMA_GO).load(spec.FAR_GO).emit("or", f"jz {sc_}_g", f"jmp {sc_}")
            p.mark(f"{sc_}_g")
            p.set(W["k"], 1)
            p.mark(f"{sc_}_l")
            p.push(int(BIT_T)).load(W["k"]).emit("add", "loadi").load(SDIRTY).emit("and", f"jz {sc_}_n")
            p.push(int(BIT_T)).load(W["k"]).emit("add", "loadi").load(SDIRTY).emit("xor").store(SDIRTY)
            p.push(int(SETB)).load(W["k"]).emit("add", "loadi").push(int(SETV)).load(W["k"]).emit("add", "loadi", "add")
            p.push(_hp.SV_W * _hp.SV_H).emit("mul").push32(HP_SVC + HP_LAY["sv0"][0]).emit("add").store(spec.DMA_SRC)
            p.set(spec.DMA_DST, int(CSBUF)).set(spec.DMA_LEN, _hp.SV_W * _hp.SV_H).set(spec.DMA_GO, 1)
            p.load(W["k"]).push(1).emit("sub").push(_hp.SV_W * _hp.SV_H).emit("mul").push32(HP_SCOL).emit("add").store(spec.FAR_ADDR)
            p.set(spec.FAR_DMEM, int(CSBUF)).set(spec.FAR_LEN, _hp.SV_W * _hp.SV_H).set(spec.FAR_GO, spec.FAR_STORE)
            p.emit(f"jmp {sc_}")
            p.mark(f"{sc_}_n")
            p.addi(W["k"], 1).load(W["k"]).push(8).emit("lt", f"jz {sc_}", f"jmp {sc_}_l")
            p.mark(sc_)
        _setup_col()
    else:
        p.emit("load 1").push(SA_).emit("and").push(0).emit("eq")                  # a FRESH Start or A (his, real)
        p.load(FRP).push(SA_).emit("and").push(0).emit("eq", "push 1", "xor", "or")
        p.emit("load 1").store(FRP)
        p.emit(f"jz {fh_}_go")
    p.load(FR).emit(f"jz {fh_}_r", f"jmp {fh_}_p")                              # his pad, from the runs
    p.mark(f"{fh_}_r")
    if FARSTATE:                                                                # (the title's runs: far; the best film's: here)
        p.load(FP).emit("dup").push(spec.DMEM_WORDS).emit("lt", f"jz {fh_}_rf", "loadi", f"jmp {fh_}_rw")
        p.mark(f"{fh_}_rf")
        p.emit("ldf")
        p.mark(f"{fh_}_rw")
        p.emit("dup").push(0xFFFF).emit("and").store(FPD).emit("shr 16").store(FR).addi(FP, 1)
    else:
        p.load(FP).emit("loadi", "dup").push(0xFFFF).emit("and").store(FPD).emit("shr 16").store(FR).addi(FP, 1)
    p.mark(f"{fh_}_p")
    p.addi(FR, -1).load(FPD).store(spec.REG_PAD)
    if BEST and GLASS_ON:                              # (VI-1/2: the best film -- what HIS glass showed, from its runs)
        p.load(BPLAY).load(GLOLD).emit("push 1", "xor", "and", f"jz {fh_}_gn")
        p.load(BGLR).emit(f"jz {fh_}_gl", f"jmp {fh_}_gk")
        p.mark(f"{fh_}_gl")
        p.load(BGLP).emit("loadi", "dup").push(0xFFFF).emit("and").store(BGLB).emit("shr 16").store(BGLR).addi(BGLP, 1)
        p.mark(f"{fh_}_gk")
        p.addi(BGLR, -1)
        for k_ in range(len(ENEMY)):
            (p.load(BGLB).emit(f"shr {2 * k_}") if k_ else p.load(BGLB)).push(3).emit("and", "dup").store(int(YGV) + k_)
            p.push(0).emit("swap", "lt").store(int(YGS) + k_)
        p.mark(f"{fh_}_gn")
    if BEST:
        p.addi(FT, 1).load(FT).load(FLEN).emit("eq", f"jz {fh_}")
    else:
        p.addi(FT, 1).load(FT).push(FILM_FRAMES).emit("eq", f"jz {fh_}")
    if REPLAY:
        p.set(MRPL, 0)                                                          # (REPLAY: and the record is over)
    p.set(FLM, 1).push(int(FILM_IMG)).store(FIMG).emit(f"jmp {fh_}")           # (its end: from the top, next frame)
    p.mark(f"{fh_}_go")
    p.set(FLM, 4).push(int(BOOT_IMG)).store(FIMG)
    p.mark(f"{fh_}_mv")                                                         # MOVING an image in: nothing else
    if BEST:
        bq_ = p.label("bestfilm")
        p.load(FLM).push(1).emit("eq").load(FIMG).push(int(FILM_IMG)).emit("eq", "and").load(BHAVE).emit("and", f"jz {bq_}_no")
        p.set(FLM, 6)
        p.mark(f"{bq_}_no")
        p.push(5).load(FLM).emit("lt", f"jz {bq_}")                             # (5 < it: the far memory's film)
        p.load(spec.FAR_GO).emit(f"jz {bq_}_free", f"jmp {L_HALT}")
        p.mark(f"{bq_}_free")
        p.load(BSLOT).emit("shl 14").push32(BF_FAR).emit("add").store(spec.FAR_ADDR)
        p.load(FLM).push(9).emit("eq", f"jz {bq_}_part")
        # (9: every part is in. Its runs, the lens's words, the frame the minds see -- and it plays)
        p.load(spec.FAR_ADDR).push(BF_RUNS_AT).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, int(BRUN)).set(spec.FAR_LEN, BF_RUNS_GL).set(spec.FAR_GO, spec.FAR_FETCH)
        for i_ in range(14):
            p.load(int(BLOW) + i_).store(2 + i_)
        p.set(FLM, 3).set(FT, 0).set(FR, 0).push(int(BRUN)).store(FP).set(BPLAY, 1).load(BLEN).store(FLEN).set(OLDF, 0)
        if GLASS_ON:
            p.push(int(BGL)).store(BGLP).set(BGLR, 0)
        p.load(spec.REG_FRAME).push(1).emit("add").load(BSNF).emit("sub").store(FOFS).emit(f"jmp {L_HALT}")
        p.mark(f"{bq_}_part")
        p.load(FLM).push(6).emit("sub").push(spec.DMA_MAX).emit("mul", "dup").load(spec.FAR_ADDR).emit("add").store(spec.FAR_ADDR)
        p.push(FILM_LO).emit("add").store(spec.FAR_DMEM)
        p.set(spec.FAR_LEN, spec.DMA_MAX)
        p.load(FLM).push(8).emit("eq", f"jz {bq_}_len")
        p.set(spec.FAR_LEN, FILM_N - 2 * spec.DMA_MAX)
        p.mark(f"{bq_}_len")
        p.set(spec.FAR_GO, spec.FAR_FETCH).addi(FLM, 1).emit(f"jmp {L_HALT}")
        p.mark(bq_)
    p.load(FLM).push(1).emit("eq").load(FLM).push(4).emit("eq", "or", f"jz {fh_}_m2")
    for k_, (s_, d_, n_, g_) in enumerate(((spec.DMA_SRC, spec.DMA_DST, spec.DMA_LEN, spec.DMA_GO),
                                           (spec.DMA2_SRC, spec.DMA2_DST, spec.DMA2_LEN, spec.DMA2_GO))):
        p.load(FIMG)
        if k_:
            p.push(spec.DMA_MAX).emit("add")
        p.store(s_).set(d_, FILM_LO + k_ * spec.DMA_MAX).set(n_, spec.DMA_MAX).set(g_, 1)
    p.addi(FLM, 1).emit(f"jmp {L_HALT}")
    p.mark(f"{fh_}_m2")
    p.load(FIMG).push(2 * spec.DMA_MAX).emit("add").store(spec.DMA_SRC)
    p.set(spec.DMA_DST, FILM_LO + 2 * spec.DMA_MAX).set(spec.DMA_LEN, FILM_N - 2 * spec.DMA_MAX).set(spec.DMA_GO, 1)
    p.set(FOFS, HP_RUNS if HUDPL else 0).set(FLM, 0).set(OLDF, 0)   # (P128: the frames the HUD took to load are not the game's)
    if RELOADBUF:
        p.set(RB_PEND, 0)                         # (K26: a run, or the title's film, starts with no shot pressed into a reload)
    p.load(FIMG).push(int(FILM_IMG)).emit("eq", f"jz {L_HALT}")                 # (the boot image: the title is next)
    if FARSTATE:
        _film_far_copy(p, f"{fh_}_f")
        p.set(FLM, 3).set(FT, 0).set(FR, 0).push32(FS_FAR + 1).store(FP).set(OLDF, 1)
    else:
        p.set(FLM, 3).set(FT, 0).set(FR, 0).push(int(FRUNS)).store(FP).set(OLDF, 1)
    if BEST:
        p.set(BPLAY, 0).set(FLEN, FILM_FRAMES)
    p.load(BFO).emit(f"jz {fh_}_bf", f"jmp {fh_}_bn")
    p.mark(f"{fh_}_bf")
    p.set(BFD, BOOT_FADE).set(BFO, 1)
    p.mark(f"{fh_}_bn")
    p.load(spec.REG_FRAME).push(1 - int(_film["frame0"])).emit("add").store(FOFS).emit(f"jmp {L_HALT}")
    p.mark(fh_)
    if NOBLEED:                                                                 # (NOBLEED: in play, the spent pad off)
        nb_ = p.label("nobleed")
        p.load(FLM).emit(f"jz {nb_}_go", f"jmp {nb_}")
        p.mark(f"{nb_}_go")
        p.load(SPENT).emit(f"jz {nb_}")
        p.emit("load 1").load(SPENT).emit("and")                               # (still held of it)
        if PAUSEFIX:
            p.push(SPENT_KEYS).emit("and")                                     # (PAUSEFIX: its buttons -- never a way to go)
        p.store(SPENT)
        p.load(SPENT).push(-1).emit("xor").emit("load 1").emit("and").store(spec.REG_PAD)
        p.mark(nb_)
    if TUTORIAL and not TUT_OFF:
        tg_ = p.label("tutorial")
        p.load(FLM).emit(f"jz {tg_}_go", f"jmp {tg_}")
        p.mark(f"{tg_}_go")
        p.load(MSET).push(4).emit("eq", f"jz {tg_}")
        p.emit("load 1").load(KSEL).push(-1).emit("xor", "and")                  # ( fresh ): his pad, for the page
        p.emit("load 1").store(KSEL)
        p.emit("dup").push(spec.PAD_B).emit("and", f"jz {tg_}_nb")
        p.load(SROW).push(0x100).emit("and", f"jz {tg_}_x")
        p.load(SROW).push(0xF0).emit("and").store(SROW).set(KPV, 0).emit(f"jmp {tg_}_nb")    # (B in a group: its list shut)
        p.mark(f"{tg_}_x")
        p.emit("drop").set(MSET, 0).set(YCRU, 0).set(FLM, 1).push(int(FILM_IMG)).store(FIMG)   # (B: the title again)
        for k_ in range(4):                                                                    # (...and the window's rectangles out)
            p.set(spec.CO_BASE + 1 + k_ * spec.CO_STRIDE + 2, 0)
        p.push(0).store(spec.REG_PAD).emit(f"jmp {tg_}")
        p.mark(f"{tg_}_nb")
        p.emit("dup").push(spec.PAD_A).emit("and", f"jz {tg_}_na")                              # (A: the group opened)
        p.load(SROW).push(0x100).emit("and", f"jz {tg_}_ao", f"jmp {tg_}_na")
        p.mark(f"{tg_}_ao")
        p.load(SROW).push(0x100).emit("or").store(SROW).set(KPV, 0)
        p.mark(f"{tg_}_na")
        p.emit("dup").push(spec.PAD_DOWN).emit("and", f"jz {tg_}_nd")                           # (Down: unless the last)
        p.load(SROW).push(0x100).emit("and", f"jz {tg_}_dg")
        p.load(KTUNE).push(_tu.LASTROW).emit("and", f"jz {tg_}_dr", f"jmp {tg_}_nd")
        p.mark(f"{tg_}_dr")
        p.addi(SROW, 1).set(KPV, 0).emit(f"jmp {tg_}_nd")
        p.mark(f"{tg_}_dg")
        p.load(KTUNE).push(_tu.LASTGRP).emit("and", f"jz {tg_}_dd", f"jmp {tg_}_nd")
        p.mark(f"{tg_}_dd")
        p.addi(SROW, 16).set(KPV, 0)
        p.mark(f"{tg_}_nd")
        p.push(spec.PAD_UP).emit("and", f"jz {tg_}_nu")                                         # (Up: unless the first)
        p.load(SROW).push(0x100).emit("and", f"jz {tg_}_ug")
        p.load(SROW).push(15).emit("and", f"jz {tg_}_nu")
        p.addi(SROW, -1).set(KPV, 0).emit(f"jmp {tg_}_nu")
        p.mark(f"{tg_}_ug")
        p.load(SROW).push(0xF0).emit("and", f"jz {tg_}_nu")
        p.addi(SROW, -16).set(KPV, 0)
        p.mark(f"{tg_}_nu")
        # ( -- w ): the script's word that came (none yet at the move's first frame)
        p.load(KTUNE).load(KPV).emit(f"jz {tg_}_w0", f"jmp {tg_}_w")
        p.mark(f"{tg_}_w0")
        p.emit("drop").push(0)
        p.mark(f"{tg_}_w")
        p.load(KPV).push(1).emit("eq", f"jz {tg_}_np")
        # (the move's first word: he before the circle's middle, facing it; the move's body AT the middle, its mark
        #  there too -- a body that stands walks back to its mark -- up or lying; the other three off the board)
        _K = lambda: p.load(KTUNE).emit("shr 19").push(7).emit("and")
        _R = lambda o_: _K().push(int(YREC)).emit("add", "loadi").push(o_).emit("add")
        p.emit("dup", "shr 30").push(3).emit("and").push32(int(2.5 * ONE)).emit("mul").push32(int(PAL_MID[0]) + int(1.3 * ONE)).emit("add").store(PX)
        p.push32(int(PAL_MID[1])).store(PZ).set(YAW, 256).set(CY, 256).set(HEAD, 256).set(F["vx"], 0).set(F["vz"], 0)
        # (what a loop left of him that the next would begin with: a slide still owed -- the lance's ran at the next
        #  loop's first step of the run, and the lance then landed on alternate loops; found by the loops' cells)
        p.set(SLT, 0).set(SLV, 0).set(SLF, 0).set(YMKD, 0).set(YMT, 0).set(RLND, 0)
        for k_ in (_tu.PAWN, _tu.COMMON, _tu.ELITE, _tu.TYRANT):
            p.set([e_ for e_ in ENEMY if e_["k"] == k_][0]["st"], 0)
        for o_ in (0, 1):
            p.push32(int(PAL_MID[o_]))
            _K().emit("shl 1").push(int(YMK) + o_).emit("add", "storei")
            for r_ in (REC_OFF["pos"], REC_OFF["old"]):
                p.push32(int(PAL_MID[o_]))
                _R(r_ + o_).emit("storei")
        p.emit("dup", "shr 23").push(1).emit("and").push(1).emit("add")
        if NOFOES:
            p.emit("drop").push(0)
        _R(REC_OFF["st"]).emit("storei")
        for a_ in (EVX, EVZ, EY, EVY, YACT):                                                    # (...at rest: not flung, not held, free)
            p.push(0)
            _K().push(int(a_)).emit("add", "storei")
        for r_ in ("stun", "t"):                                                                # (...and if it lies, from now)
            p.push(0)
            _R(REC_OFF[r_]).emit("storei")
        p.mark(f"{tg_}_np")
        p.emit("dup", "shr 22").push(1).emit("and").push(1).emit("xor").store(CSTE)            # (it stands, or it fights)
        p.emit("dup").push(1023).emit("and").store(spec.REG_PAD)
        p.push(_tu.END).emit("and", f"jz {tg_}_on")
        p.set(KPV, 0).emit(f"jmp {tg_}_rq")
        p.mark(f"{tg_}_on")
        p.addi(KPV, 1)
        p.mark(f"{tg_}_rq")                                                                     # (the next word asked for)
        p.load(SROW).push(15).emit("and")                                                       # (its move's number: the row,
        for g_ in range(len(TUT_SIZES) - 1):                                                    #  and each group before it)
            p.push(g_).load(SROW).emit("shr 4").push(15).emit("and", "lt").push(TUT_SIZES[g_]).emit("mul", "add")
        p.push(TUT_W).emit("mul").load(KPV).push(1).emit("sub", "maxi 0", "add")
        p.push32(int(TUT_CRAM)).emit("add").store(spec.DMA_SRC).set(spec.DMA_DST, int(KTUNE)).set(spec.DMA_LEN, 1).set(spec.DMA_GO, 1)
        p.mark(tg_)
    if CRUVIEW:
        cv_ = p.label("cruview")
        p.load(FLM).emit(f"jz {cv_}_go", f"jmp {cv_}_x")
        p.mark(f"{cv_}_go")
        p.load(MSET).push(1).emit("eq", f"jz {cv_}_x")
        p.emit("load 1").load(FRP).push(-1).emit("xor", "and").store(LS2)         # (fresh: his pad, for the page)
        p.emit("load 1").store(FRP)
        _setup_open(cv_)                                                          # (A: the run begun as chosen, from here --
        p.mark(cv_)                                                               #  its own press spent, as the title's is)
        p.push(0).store(spec.REG_PAD)                                             # (the fight reads none)
        p.load(MSET).emit(f"jz {cv_}_b", f"jmp {cv_}_on")
        p.mark(f"{cv_}_b")                                                        # (B: the title again)
        p.set(YCRU, 0).set(FLM, 1).push(int(FILM_IMG)).store(FIMG).emit(f"jmp {cv_}_x")
        p.mark(f"{cv_}_on")
        _cru_cells(p, f"{cv_}_c")                                                 # (the lines, as they stand now)
        # (each body: chosen and not on the board -- stood at its mark; not chosen -- off it)
        p.set(W["k"], 0)
        p.mark(f"{cv_}_l")
        _rec = lambda o_: p.push(int(YREC)).load(W["k"]).emit("add", "loadi").push(o_).emit("add")
        p.push(int(BIT_T)).load(W["k"]).emit("add", "loadi").load(CMASK).emit("and", f"jz {cv_}_off")
        _rec(REC_OFF["st"]).emit("loadi", f"jz {cv_}_put", f"jmp {cv_}_n")
        p.mark(f"{cv_}_put")
        for o_ in (0, 1):
            for r_ in (REC_OFF["pos"], REC_OFF["old"]):
                p.push(int(YMK) + o_).load(W["k"]).emit("shl 1", "add", "loadi")
                _rec(r_ + o_).emit("storei")
        for r_, v_ in (("st", 0 if NOFOES else 1), ("hp", 99), ("yaw", LAB_FACE), ("stun", 0), ("t", 0)):
            p.push(v_)
            _rec(REC_OFF[r_]).emit("storei")
        p.emit(f"jmp {cv_}_n")
        p.mark(f"{cv_}_off")
        p.push(0)
        _rec(REC_OFF["st"]).emit("storei")
        p.mark(f"{cv_}_n")
        p.addi(W["k"], 1).load(W["k"]).push(len(ENEMY)).emit("lt", f"jz {cv_}_col", f"jmp {cv_}_l")
        p.mark(f"{cv_}_col")
        _setup_col()                                                              # (a changed line's value, to its plate)
        p.mark(f"{cv_}_x")
    if BEST:
        bt_ = p.label("besttake")
        _BHOLD = L_HALT if os.environ.get("TND_BEST_HOLD") == "halt" else L_MUSIC
        p.load(FLM).emit(f"jz {bt_}_play", f"jmp {bt_}")                        # (in play only: not under any film)
        p.mark(f"{bt_}_play")
        p.load(BSN).emit(f"jz {bt_}_rec")
        # (B3, the player: "on the level transition the music gives a zzzzz sound" -- the frames held went straight to
        # the halt and the voices walked the same page four times. They go by the music's frame now.)
        # THE TAKING: four frames the world is held (the floor's white light is on the glass). First what the minds
        # will see next and the lens's words, and the last floor's runs if it is the run's best; then the state, a
        # part a frame. The frames held are not the game's: the minds' count is put back by each (film_fofs).
        p.addi(FOFS, 1).set(BHF, 1)
        p.load(spec.FAR_GO).emit(f"jz {bt_}_free", f"jmp {_BHOLD}")
        p.mark(f"{bt_}_free")
        p.load(BSN).push(4).emit("eq", f"jz {bt_}_part")
        p.load(BSNF).emit(f"jz {bt_}_sf", f"jmp {bt_}_sg")                       # (once: a frame waited for the mover is not the first)
        p.mark(f"{bt_}_sf")
        p.load(spec.REG_FRAME).load(FOFS).emit("sub", "push 1", "add").store(BSNF)
        p.mark(f"{bt_}_sg")
        for i_ in range(14):
            p.load(2 + i_).store(int(BLOW) + i_)
        if PERC_ON:                                    # (VI-1: before any part is copied -- the held frames do not reach the
            p.set(GSTALE, 1)                           # glass's reading, so the frame after, here and in the film, keeps it)
        p.set(BSN, 3)
        p.load(BPEND).emit(f"jz {_BHOLD}")
        p.set(BPEND, 0)
        p.load(BBST).push(1).emit("sub", "shl 14").push32(BF_FAR + BF_RUNS_AT).emit("add").store(spec.FAR_ADDR)
        p.set(spec.FAR_DMEM, int(BRUN)).set(spec.FAR_LEN, BF_RUNS_GL).set(spec.FAR_GO, spec.FAR_STORE).emit(f"jmp {_BHOLD}")
        p.mark(f"{bt_}_part")
        p.push(3).load(BSN).emit("sub").push(spec.DMA_MAX).emit("mul", "dup")
        p.load(BCUR).emit("shl 14").push32(BF_FAR).emit("add", "add").store(spec.FAR_ADDR)
        p.push(FILM_LO).emit("add").store(spec.FAR_DMEM)
        p.set(spec.FAR_LEN, spec.DMA_MAX)
        p.load(BSN).push(1).emit("eq", f"jz {bt_}_len")
        p.set(spec.FAR_LEN, FILM_N - 2 * spec.DMA_MAX)
        p.set(BREC, 1).set(BRN, 0).set(BRF, 0).set(BFR, 0).set(BGA, 0).push(-1).store(BRP)   # (and from the next frame his pads are kept)
        if GLASS_ON:
            p.set(BGLN, 0)
        p.load(spec.REG_FRAME).store(BLF)
        p.mark(f"{bt_}_len")
        p.addi(BSN, -1).set(spec.FAR_GO, spec.FAR_STORE).emit(f"jmp {_BHOLD}")
        # HIS PADS, a run a word (frames << 16 | pad; Start left out: under a film it is his way out). A frame the
        # game did not have (the pause) and the floor is not kept; full, it is kept as far as it got.
        p.mark(f"{bt_}_rec")
        p.load(BREC).push(1).emit("eq", f"jz {bt_}")
        p.load(spec.REG_FRAME).load(BLF).push(1).emit("add", "eq", f"jz {bt_}_gap")
        p.load(spec.REG_FRAME).store(BLF)
        p.load(spec.REG_PAD).push(0xFFFF ^ spec.PAD_START).emit("and").store(BPD)
        p.load(BPD).load(BRP).emit("eq", f"jz {bt_}_new")
        p.addi(BRF, 1).emit(f"jmp {bt_}_cnt")
        p.mark(f"{bt_}_new")
        p.emit(f"call {L_BFLUSH}")
        p.load(BPD).store(BRP).set(BRF, 1)
        p.mark(f"{bt_}_cnt")
        if GLASS_ON:                                   # (VI-2: this frame's places on the glass, as runs)
            p.push(0)
            for k_ in range(len(ENEMY)):
                p.load(int(YGV) + k_).push(1 << (2 * k_)).emit("mul", "or")
            p.store(BGLB)
            p.load(BGLN).emit(f"jz {bt_}_gw")
            p.load(BGLN).push(int(BGL) - 1).emit("add", "loadi").push(0xFFFF).emit("and").load(BGLB).emit("eq", f"jz {bt_}_gw")
            p.load(BGLN).push(int(BGL) - 1).emit("add", "dup", "loadi").push32(1 << 16).emit("add", "swap", "storei", f"jmp {bt_}_gd")
            p.mark(f"{bt_}_gw")
            p.load(BGLB).push32(1 << 16).emit("or").push(int(BGL)).load(BGLN).emit("add", "storei")
            p.addi(BGLN, 1)
            p.mark(f"{bt_}_gd")
        p.addi(BFR, 1)
        p.push(BF_RUNS - 4).load(BRN).emit("lt").push(BF_FRAMES - 1).load(BFR).emit("lt", "or")
        if GLASS_ON:
            p.push(BGL_N - 2).load(BGLN).emit("lt", "or")
        p.emit(f"jz {bt_}")
        p.emit(f"call {L_BFLUSH}")
        p.set(BREC, 2).set(BRF, 0).emit(f"jmp {bt_}")
        p.mark(f"{bt_}_gap")
        p.set(BREC, 0)
        p.mark(bt_)
        # B2: THE CARD IS OWED THE TITLE'S FILM (best_write: 1 its head unwritten; 2 a block brought from the far
        # memory; 3 that block saved; then its head). best_staged is the state's own: a new run's image moved in
        # while a block stood in the stage, and it is nothing -- the block is brought again.
        bw_ = p.label("bestwrite")
        p.load(BWS).emit(f"jz {bw_}")
        p.load(FLM).load(BSN).emit("or", f"jz {bw_}_p", f"jmp {bw_}")
        p.mark(f"{bw_}_p")
        p.load(spec.SD_GO).load(spec.FAR_GO).emit("or", f"jz {bw_}_free", f"jmp {bw_}")
        p.mark(f"{bw_}_free")
        _SAVE = spec.sd_go(spec.SD_SAVE, 15) if FILMSAFE else spec.SD_SAVE
        if FILMSAFE:                                   # (the card's own time: nothing of the film's is asked for FILM_GAP frames)
            p.load(BWG).emit(f"jz {bw_}_g")
            p.addi(BWG, -1).emit(f"jmp {bw_}")
            p.mark(f"{bw_}_g")
        p.load(BWS).push(1).emit("eq", f"jz {bw_}_2")
        if FILMSAFE:
            p.set(BWK, 0).set(BWG, FILM_GAP)
        p.set(int(BST), 0).set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, 0).set(spec.SD_DST, int(BST)).set(spec.SD_LEN, 16).set(spec.SD_GO, _SAVE)
        p.set(BWS, 2).set(BWJ, 0).emit(f"jmp {bw_}")
        p.mark(f"{bw_}_2")
        p.load(BWS).push(2).emit("eq", f"jz {bw_}_3")
        p.load(BWJ).push(BF_BLOCKS).emit("lt", f"jz {bw_}_head")
        _best_far(p, BWJ, f"{bw_}_f")
        p.set(spec.FAR_DMEM, int(BST)).set(spec.FAR_LEN, 1024).set(spec.FAR_GO, spec.FAR_FETCH)
        p.set(BCAN, 1).set(BWS, 3).emit(f"jmp {bw_}")
        p.mark(f"{bw_}_head")
        p.push32(BF_MAGIC).store(int(BST)).set(int(BST) + 1, BF_VER).push32(BF_STAMP).store(int(BST) + 2).load(BLEN).store(int(BST) + 3)
        if FILMSAFE:
            p.load(BWK).store(int(BST) + 4)
        p.set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, 0).set(spec.SD_DST, int(BST)).set(spec.SD_LEN, 16).set(spec.SD_GO, _SAVE)
        p.set(BWS, 0).emit(f"jmp {bw_}")
        p.mark(f"{bw_}_3")
        p.set(BWS, 2)
        p.load(BCAN).emit(f"jz {bw_}")                                           # (the stage was lost: again)
        p.set(BCAN, 0)
        if FILMSAFE:
            _best_sum(p, BWK, f"{bw_}_k")
            p.set(BWG, FILM_GAP)
        _best_sd(p, BWJ, _SAVE)
        p.addi(BWJ, 1)
        p.mark(bw_)
        if J_ON:                                   # (J: THE SEED, kept at his death -- once, when the card and the film are free)
            jw_ = p.label("jwrite")
            p.load(JDIRTY).load(F["dead"]).emit("push 0", "eq", "push 1", "xor", "and", f"jz {jw_}")
            p.load(JSEED).push32(J_MAGIC).emit("eq", f"jz {jw_}")
            p.load(BWS).load(FLM).load(spec.SD_GO).load(spec.FAR_GO).emit("or", "or", "or", f"jz {jw_}_f", f"jmp {jw_}")
            p.mark(f"{jw_}_f")
            _j_sum(p)
            p.store(JSEED + 15)
            p.set(spec.SD_SLOT, BF_SLOT).set(spec.SD_OFF, J_OFF).set(spec.SD_DST, JSEED).set(spec.SD_LEN, 16)
            p.set(spec.SD_GO, spec.sd_go(spec.SD_SAVE, 15)).set(JDIRTY, 0)
            if GARDEN:
                p.set(GST, 1)                      # (THE GARDEN: the seed kept at his death is dealt for the next run)
            if FILMSAFE:
                p.set(BWG, FILM_GAP)
            p.mark(jw_)
p.set(PZF, 0)                                 # (P1: the game's own frame, not the pause's)
if HQ:
    # S1: THE SEAL'S PAGE IS LOADED ONCE. It was copied into the GPU's page before every paint from 680 words of
    # DMEM that held nothing else; a page stays loaded when TEX_SRC is nothing (spec), so it is loaded on the first
    # frame the game's own state stands (here: no image is moving), and those 680 words are then the card's buffer.
    tx_ = p.label("sealonce")
    p.load(TEXOK).push(1).emit("lt", f"jz {tx_}_1")                # (this frame's paint loads it: TEX_SRC is as it booted)
    p.set(TEXOK, 1).emit(f"jmp {tx_}")
    p.mark(f"{tx_}_1")
    p.set(spec.TEX_SRC, 0).set(TEXOK, 2)
    p.mark(tx_)
p.load(int(MODE)).emit(f"jz {tl}", f"jmp {tl}_fight")
p.mark(tl)
p.set(PX, 0).set(PZ, 0)          # (P19: on the title he stands where the intro films)
p.push(0 if NO_TITLE else int(TITLE)).store(spec.BG_SRC)
ol_none(p).set(spec.DL_BASE, 0)
# P14: BEST and the rank, once the card has one to show (a word outside
# 1..7 is not a rank: a card this cart never wrote says nothing)
tb = p.label("tbest")
_cut = _cut_at()                                # (P103: the card's best is the full game's rank: not the palace's;
p.load(CARDV).emit(f"jz {tb}")                    #  P112: in the palace not emitted at all -- IMEM)
p.push(7).load(CARDV).emit("lt", f"jz {tb}_ok", f"jmp {tb}")
p.mark(f"{tb}_ok")
p.set(TX["n"], 0)
for k, v in (("str", int(STR_BEST)), ("x", BEST_X), ("y", BEST_Y), ("sc", 2),
             ("rgb", 0xD8CFC1)):
    p.set(TX[k], v)
p.emit(f"call {L_TEXT}")
p.push(int(S_RGB) - 1).load(CARDV).emit("add", "loadi").store(TX["rgb"])
p.push(int(S_STRS) - 1).load(CARDV).emit("add", "loadi").store(TX["str"])
p.set(TX["x"], BEST_X + 5 * 8).set(TX["y"], BEST_Y).set(TX["sc"], 2)
p.emit(f"call {L_TEXT}")
p.load(TX["n"]).store(spec.DL_BASE)
_cut_off(_cut)
p.mark(tb)
# PRESS START breathes as the archive's does (bright, then dim, on a
# 60-frame beat): one compositor rectangle dims it on the off beat
p.addi(TT, 1)
if FILM:                                          # (P113: five seconds on the title and the stretch plays again)
    p.push(299).load(TT).emit("lt", f"jz {tl}_nf")
    p.set(FLM, 1).push(int(FILM_IMG)).store(FIMG)
    p.mark(f"{tl}_nf")
p.set(spec.CO_BASE, 1)
# (P103, the player: "title screen has a blinking bar at the bottom" -- the dimmer was the archive's prompt's place;
# the palace's PRESS START is higher, and its dimmer is laid over it, in the dark it stands on)
p.rect(0, *((95, 192, 223, 206) if PALACE else (115, 265, 204, 276)), 0x260F10 if PALACE else 0x16141C,   # the prompt, exactly
       lambda q: q.load(TT).emit("shr 5").push(1).emit("and").push(9).emit("mul"))
# a FRESH press of Start or A (up now? or down last frame? -- neither)
p.emit("load 1").push(spec.PAD_START | spec.PAD_A).emit("and").push(0).emit("eq")
p.load(PV).push(spec.PAD_START | spec.PAD_A).emit("and", "or").push(0).emit("eq")
if NO_TITLE:                                      # (P1: ...or the menu's own taking)
    p.load(MGO).emit("or")
gi = p.label("gointro")
p.emit(f"jz {gi}")
if NO_TITLE:
    p.set(MGO, 0)
p.set(int(MODE), 1).set(spec.BG_SRC, 0).set(spec.CO_BASE, 0)
p.set(RES, HORDE0).set(LVL, 0).set(CLR, 0)          # P18: the first district
# P19: THE STORY STARTS AT THE START -- the dead end at one end of the
# city's longest street, facing out, the street empty. The first district's
# horde is in its plaza, asleep until he walks in.
p.set(PX, START_X).set(PZ, START_Z).set(YAW, START_YAW).set(CY, START_YAW)
p.set(WOKE, 0)
for d in range(3):
    p.set(dslot(d, "st"), 4)
for i in range(N_IMP):
    p.set(imp(i, "st"), 0)
for c_ in (KEY, PICK, QT, WSPD, KNEAR, TURNED, SJD, FOCB, SLOWON, AHOLD, APEND, EVW):
    p.set(c_, 0)
for c_ in (DRAW, SHOTS, RLD, KHIT, AIMT, AIMED, ATURN, BUL[0]["rem"], BUL[1]["rem"]) + ((LOCK, RSHOT) if L3 else ()):
    p.set(c_, 0)
p.set(TSEL, -1).set(SPOT, 1).set(TOK, 0).set(RPREV, 0).set(PLANT, 0)
for e_ in ENEMY:
    p.set(int(e_["pos"]), START_X + e_["dx"]).set(int(e_["pos"]) + 1, START_Z + e_["dz"])
    p.set(e_["yaw"], 0).set(e_["st"], 0 if NOFOES else 1).set(e_["hp"], e_["chp"])
    for k_ in ("stun", "fl", "ph", "walk", "t"):
        p.set(e_[k_], 0)
    p.set(e_["clk"], e_["phase"])
# P42: he begins at the hall's south, facing its middle; nobody is
# placed yet (the "who" knob's first reading does that)
p.push32(LAB_START[0]).store(PX).push32(LAB_START[1]).store(PZ)
p.set(YAW, LAB_YAW).set(CY, LAB_YAW).set(HEAD, LAB_YAW).set(WHOP, -1)
p.set(GRISE, JUMP_RISE).set(GFALL, JUMP_FALL).set(JV0, LEAP_TOP).set(LJMP, 0).set(CHG, 0).push32(LEAPK_D).store(LEAPK)
for c_ in (PGH, ARP, PLO4, PLOP, LABT, JUGY, PASSK, SELN, WBEND, WBTO, WBD, GUNK, MUZT, HNDON, LNDON, LWON, LNDY, LJARM, PSTY, AIRP, RLND, RFLIP, int(BSL), int(BSL) + 1,
           ) + ((CRS, CRST, CRSB) if (PLATS or PARK) else ()) + (
           int(UXS), int(UXS) + 1, int(UXS) + 2) + ((MIRY, int(RXV), int(RXV) + 1) if REACTOR else ()):
    p.set(c_, 0)
p.set(LNGX, ONE).set(HITZ, 1)
p.set(PSI, -1).set(PLT5, int(PLAT_LOW * ONE))
for r_ in (() if YARD else range(PARK_K)):               # (the yard's rows are the cart's own data)
    p.push32(PARK_INVALID).store(int(PARK_ROWS) + r_ * PARK_RW + R_Z0)
for s_ in range(PARK_NS):
    p.push32(PARK_INVALID).store(SLC(s_, S_X0)).push32(PARK_INVALID).store(SLC(s_, S_XX0))
for l_ in range(len(PARK_LANES)):
    p.push32(lab_xz(-26.0 + 4.0 * l_, 0)[1]).store(int(PARK_GZL) + l_).set(int(PARK_GNL) + l_, 0)
for c_ in (PARK_GN, PARK_HEAD, PARK_ORBS):
    p.set(c_, 0)
p.set(PARK_CUR, -1).set(PARK_DONE, -1).set(PARK_DRW, 128).set(PARK_CG0, 0).set(PARK_YS, LAB_YAW)
knob(p.push(0), "camh").emit("add").store(PARK_CAMY)
p.set(WR, ONE)
if SWARM_TEST:                                  # (the meter's hook: the fight in the
    p.set(PX, int(3 * ONE)).set(PZ, int(3 * ONE))               # first plaza, the
p.set(GT["jump"], 100).set(GC["jump"], 1)        # whole swarm up)     # the A that left the title is spent
p.set(spec.DL_BASE, 0).set(int(S_SHOWN), 255)  # P14: the title's words go,
                                               # and the HUD draws afresh
p.emit(f"jmp {L_MUSIC}")
# THE INTRO (P8): on the title's first frame, and after ATTRACT idle frames,
# page it in -- with its font, strings and first row over the borrowed end
p.mark(gi)
p.emit(f"jmp {L_MUSIC}")
_cut = _cut_at()
p.push(ATTRACT - 1).load(TT).emit("lt", f"jz {L_MUSIC}")   # TT >= ATTRACT
p.set(TT, 0)
p.set(spec.DMA_SRC, int(END_INTRO)).set(spec.DMA_DST, END_LO)
p.set(spec.DMA_LEN, B_END).set(spec.DMA_GO, 1)
p.set(spec.OVL_SRC, int(INTRO_PROG)).set(spec.OVL_DST, 0)
page_len(p, "INTRO")
p.set(spec.OVL_GO, 1)
p.set(spec.BG_SRC, 0).set(spec.CO_BASE, 1)
p.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x000000, 16)
p.emit(f"jmp {L_MUSIC}")
_cut_off(_cut)
p.mark(f"{tl}_fight")
if not TUNEPAUSE or os.environ.get("TND_KEEPSELECT") == "1":                             # (TUNEPAUSE: not in the fight's page -- the pause page tunes them, by name)
    tn = p.label("tune")
    p.set(KTUNE, 0)
    p.emit("load 1").load(KPV).push(-1).emit("xor", "and").store(W["qy"])   # pressed now
    p.emit("load 1").store(KPV)
    held(spec.PAD_SELECT)
    p.emit(f"jz {tn}")
    p.set(KTUNE, 1)
    for bit, dv in ((spec.PAD_RIGHT, 1), (spec.PAD_LEFT, len(KNOBS) - 1)):
        ns = p.label("ksel")
        p.load(W["qy"]).push(bit).emit("and", f"jz {ns}")
        p.load(KSEL).push(dv).emit("add", "dup").push(len(KNOBS)).emit("lt", f"jz {ns}_w")
        p.emit(f"jmp {ns}_s")
        p.mark(f"{ns}_w")
        p.push(len(KNOBS)).emit("sub")
        p.mark(f"{ns}_s")
        p.store(KSEL)
        p.mark(ns)
    for k, (_, _, step, lo_, hi_) in enumerate(KNOBS):
        nk = p.label("knob")
        p.load(KSEL).push(k).emit("eq", f"jz {nk}")
        p.load(W["qy"]).push(spec.PAD_UP).emit("and", f"jz {nk}_d")
        p.load(int(KN) + k).push32(step).emit("add").push32(hi_ + 1).emit("lt", f"jz {nk}_d")
        p.addi(int(KN) + k, step).addi(int(KNOTCH) + k, 1)
        p.mark(f"{nk}_d")
        p.load(W["qy"]).push(spec.PAD_DOWN).emit("and", f"jz {nk}")
        p.push32(lo_ - 1).load(int(KN) + k).push32(step).emit("sub", "lt", f"jz {nk}")
        p.addi(int(KN) + k, -step).addi(int(KNOTCH) + k, -1)
        p.mark(nk)
    p.push(0).store(spec.REG_PAD)                 # (the game sees nothing meanwhile)
    p.mark(tn)

# P21b: THE GLASS'S CURVE (spec.GRADE_SRC, free at the scanout): the
# shadows sunk, the reds kept -- off, or one of two weights
gr_ = p.label("grade")
p.push(0)
knob(p, "grade").push(1).emit("lt", f"jz {gr_}_1", f"jmp {gr_}")     # < 1: off
p.mark(f"{gr_}_1")
p.emit("drop").push(int(GRADES[0]))
knob(p, "grade").push(2).emit("lt", f"jz {gr_}_2", f"jmp {gr_}")
p.mark(f"{gr_}_2")
p.emit("drop").push(int(GRADES[1]))
p.mark(gr_)
p.emit("drop").push(0)                    # but time slowed still sinks the glass)
if MAT:                                   # (THE ROOM'S MATERIAL: the curve is the room's, not the glass's)
    p.push(int(MAT_T))
    if FILM:
        p.load(OLDF).emit("push 0", "eq", "mul")
    p.store(spec.MAT_SRC)
elif LOOK:                                # (THE LOOK: the fight's own curve)
    p.emit("drop").push(int(LOOK_T))
    if FILM:
        p.load(OLDF).emit(f"jz {gr_}_lk")
        p.emit("drop").push(0)
        p.mark(f"{gr_}_lk")
p.load(SLOWON).emit(f"jz {gr_}_s")
p.emit("drop").push(int(GRADES[2]))
p.mark(f"{gr_}_s")
p.store(spec.GRADE_SRC)
# no shoulders in the base; and a pick-up holds him, crouched, till it is done
p.emit("load 1").push(spec.PAD_R).emit("and").store(PARK_RH if PARK else RHELD)
if RUNTGT:
    # K9: R's double click -- R going down within the dclick knob's frames of its last going down (every frame of glass)
    rt_ = p.label("runtgt")
    p.load(RT_DT).push(255).emit("lt", f"jz {rt_}_s")
    p.addi(RT_DT, 1)
    p.mark(f"{rt_}_s")
    p.load(PARK_RH).emit(f"jz {rt_}")
    p.load(RT_PR).emit(f"jz {rt_}_dn", f"jmp {rt_}")      # (still held)
    p.mark(f"{rt_}_dn")
    p.set(RT_DBL, 0)
    if RUNASTANK:                                  # (RUNASTANK: no double click, but under his title film)
        p.load(OLDF).emit(f"jz {rt_}_1")
    p.load(RT_DT)
    knob(p, "dclick").emit("lt", f"jz {rt_}_1")
    p.set(RT_DBL, 1)
    p.mark(f"{rt_}_1")
    p.set(RT_DT, 0)
    p.mark(rt_)
    p.load(PARK_RH).store(RT_PR)
rr_ = p.label("pkr")                  # right instead of target is the running slow motion": in the run R
p.load(PARK_RH).store(RHELD)          # is slowed time and never the target; out of it, the lab's R)
p.load(FRUN).emit(f"jz {rr_}")
if RUNTGT:                            # (K9: in the run R once is the target too; twice, slowed time alone)
    if FILM:
        p.load(OLDF).emit(f"jz {rr_}_nf", f"jmp {rr_}_clr")
        p.mark(f"{rr_}_nf")
    p.load(RT_DBL).emit(f"jz {rr_}")
    p.mark(f"{rr_}_clr")
p.set(RHELD, 0)
p.mark(rr_)
p.emit("load 1").push(0xFFFF & ~((0 if L1 else spec.PAD_L) | spec.PAD_R | spec.PAD_SELECT))
p.emit("and").store(spec.REG_PAD)
# P37: R HELD ALONE CHOOSES (the player: "r shoulder alone held does
# selection of target and hit spot with dpad. same in slow motion" --
# and "not move when held during slow motion"). Read every frame of
# glass, so a press in slowed time is a press. R down: the NEAREST
# target in reach is taken (and again whenever the one he had is gone);
# then, with L up, Left and Right step to the next target round him
# that way, and Up and Down step the spot -- high, mid, low -- which
# STAYS where it is put. And with R alone the pad is only that: he
# does not walk or turn, whatever time is doing.
sel = p.label("select")
p.load(RHELD).push(0).emit("eq", "push 1", "xor")
p.emit("load 1").push(spec.PAD_L).emit("and").push(0).emit("eq", "and").store(PLANT)
p.load(RHELD).emit(f"jz {sel}_off")
if ROOM3:
    assert TGTLAND and RUNTGT and REC_OFF["st"] == 5 and REC_OFF["hp"] == 6
    L_TVS = p.label("tvsub")
    p.emit(f"jmp {L_TVS}_over")
    p.mark(L_TVS)                                       # ( t -- )
    def _rec(o_):                                       # ( t -- t v ): the body's record word o_
        p.emit("dup").push(int(YREC)).emit("add", "loadi")
        if o_:
            p.push(o_).emit("add")
        p.emit("loadi")
    p.push(0).emit("over").push(int(TV)).emit("add", "storei")
    _rec(5); p.emit(f"jz {L_TVS}_x")
    _rec(6); p.push(0).emit("swap", "lt", f"jz {L_TVS}_x")
    p.load(FRUN).emit(f"jz {L_TVS}_rk")
    p.load(TSEL).emit("over", "eq", f"jz {L_TVS}_rk", f"jmp {L_TVS}_sn")
    p.mark(f"{L_TVS}_rk")
    if LASTFIND:                                        # (LASTFIND: the last two are his to take, unseen and anywhere)
        p.load(W["c"]).push(3).emit("lt", f"jz {L_TVS}_lf", f"jmp {L_TVS}_sn")
        p.mark(f"{L_TVS}_lf")
    p.emit("dup").push(int(YSEEN)).emit("add", "loadi", f"jz {L_TVS}_ns", f"jmp {L_TVS}_sn")
    p.mark(f"{L_TVS}_ns")
    for o_, c_ in ((0, PX), (1, PZ)):
        _rec(o_); p.load(c_).emit("sub", "abs").push(TGT_NEAR).emit("lt", f"jz {L_TVS}_x")
    p.mark(f"{L_TVS}_sn")
    _rec(0); p.emit("over").push(int(TPX)).emit("add", "storei")
    _rec(1); p.emit("over").push(int(TPZ)).emit("add", "storei")
    _rec(0); p.load(PX).emit("sub").store(W["qx"])
    _rec(1); p.load(PZ).emit("sub").store(W["qz"])
    for q_ in (W["qx"], W["qz"]):
        p.load(q_).emit("dup").push(0).emit("lt", f"jz {L_TVS}_p{int(q_)}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{L_TVS}_p{int(q_)}")
        if LASTFIND:
            p.load(W["dc"]).emit("lt", f"jz {L_TVS}_x")
        else:
            p.push32(int(LOCK_RANGE * ONE)).emit("lt", f"jz {L_TVS}_x")
    p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").emit("over").push(int(TD)).emit("add", "storei")
    p.push(1).emit("over").push(int(TV)).emit("add", "storei")
    p.mark(f"{L_TVS}_x")
    p.emit("drop", "ret")
    p.mark(f"{L_TVS}_over")
if LASTFIND:
    # LASTFIND (the player, 2026-12-16, "yes" -- of his floor 17: ten minutes with the elite and the double asleep at their
    # marks 38-44 units off, never seen, and nothing to say where): with two or fewer standing, R takes them unseen
    # and at any distance -- he turns to the one he has; Left and Right step between them. W c: how many stand;
    # W dc: the reach on each axis (LOCK_RANGE, or the whole floor)
    lf_ = p.label("lastfind")
    p.set(W["c"], 0).set(W["k"], 0)
    p.mark(f"{lf_}_l")
    p.push(int(YREC)).load(W["k"]).emit("add", "loadi").push(5).emit("add", "loadi").push(1).emit("eq")
    p.load(W["c"]).emit("add").store(W["c"])
    p.addi(W["k"], 1).load(W["k"]).push(NE).emit("lt", f"jz {lf_}_e", f"jmp {lf_}_l")
    p.mark(f"{lf_}_e")
    p.push32(int(LOCK_RANGE * ONE)).store(W["dc"])
    p.load(W["c"]).push(3).emit("lt", f"jz {lf_}")
    p.push((1 << 23) - 1).store(W["dc"])        # (128 units: the floor, any floor -- one word)
    p.mark(lf_)
for t_ in range(NE + 1):                  # each target: where, and in reach?
    if ROOM3 and t_ < NE:
        p.push(t_).emit(f"call {L_TVS}")
        continue
    tv = p.label("tv")
    p.set(int(TV) + t_, 0)
    if t_ < NE:
        e_ = ENEMY[t_]
        # P99: R TAKES, AND KEEPS, A BODY THAT IS DOWN AND NOT OUT. It took only one that stood, so the
        # body he had chosen was let go as it fell -- and what he does to one that lies (his heel, the gun
        # down into it) is for the one he has chosen. One that is OUT is let go, as it was.
        p.load(e_["st"]).emit(f"jz {tv}")
        p.push(0).load(e_["hp"]).emit("lt", f"jz {tv}")
        # P74 (his tape of P73: locked on one of the horde, it was NOT DRAWN three frames in four -- 35
        # seconds squared up to a body he could not see, a drawn one within six units most of that): R
        # takes, and steps to, only a body the frame drew
        if TGTLAND:
            # (the player, 2026-12-08: "a targeted punch in tank should always land if in enough distance" -- a body
            #  close behind him is nearer the lens than Y_LENS2 and not drawn, so R could not take it: one within
            #  TGT_NEAR of him on both axes is his to take, drawn or not)
            if RUNTGT:                    # (K9: the run's lock is kept, drawn or not, while it is in reach and not out)
                p.load(FRUN).emit(f"jz {tv}_rk")
                p.load(TSEL).push(t_).emit("eq", f"jz {tv}_rk", f"jmp {tv}_sn")
                p.mark(f"{tv}_rk")
            p.load(int(YSEEN) + t_).emit(f"jz {tv}_ns", f"jmp {tv}_sn")
            p.mark(f"{tv}_ns")
            for o_, c_ in ((0, PX), (1, PZ)):
                p.load(int(e_["pos"]) + o_).load(c_).emit("sub", "abs").push(TGT_NEAR).emit("lt", f"jz {tv}")
            p.mark(f"{tv}_sn")
        else:
            if RUNTGT:                    # (K9: as above)
                p.load(FRUN).emit(f"jz {tv}_rk")
                p.load(TSEL).push(t_).emit("eq", f"jz {tv}_rk", f"jmp {tv}_sn")
                p.mark(f"{tv}_rk")
            p.load(int(YSEEN) + t_).emit(f"jz {tv}")
            if RUNTGT:
                p.mark(f"{tv}_sn")
        xc_, zc_ = int(e_["pos"]), int(e_["pos"]) + 1
    else:
        item_exists(p).emit(f"jz {tv}")
        xc_, zc_ = int(KX), int(KZ)
    p.load(xc_).store(int(TPX) + t_).load(zc_).store(int(TPZ) + t_)
    p.load(xc_).load(PX).emit("sub").store(W["qx"]).load(zc_).load(PZ).emit("sub").store(W["qz"])
    for q_ in (W["qx"], W["qz"]):
        p.load(q_).emit("dup").push(0).emit("lt", f"jz {tv}_p{int(q_)}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{tv}_p{int(q_)}")
        p.push32(int(LOCK_RANGE * ONE)).emit("lt", f"jz {tv}")
    p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").store(int(TD) + t_)
    p.set(int(TV) + t_, 1)
    p.mark(tv)
# the one he has: still there? (and R only just down takes the nearest anew)
p.push(-1).load(TSEL).emit("lt", f"jz {sel}_near")
p.push(int(TV)).load(TSEL).emit("add", "loadi", f"jz {sel}_near")
p.load(RPREV).emit(f"jz {sel}_near")
p.emit("load 1").push(spec.PAD_L).emit("and", f"jz {sel}_pad", f"jmp {sel}_set")
p.mark(f"{sel}_pad")
# P74 (the player: "the up down targeting leaks into the other moves, it shouldnt"; his tape: of 22 times
# the spot stepped, 17 were Up or Down held for something else, a face button inside ten frames).
# P76 (the player: "tank targeting gives the head shot body shot leg shot choice. thats important" -- and
# his tapes: on P73, where it stepped on the press, he chose 25 times with no button near and it answered
# 17; on P74, where I made it a tap let go inside fourteen frames, he chose 9 times, HELD each three
# quarters of a second, and it answered NONE; P75 then made those holds a walk). THE SPOT STEPS ON THE
# PRESS, as he made it (P37) -- unless a face button is down or was inside ten frames (that Up or Down
# is the move's); and if a button comes inside ten frames with it still held, the step is taken back.
# P79 (the player, of P78: "I liked the walking back and forward when gun aiming in tank instead of planted.
# also the I try to select the target spot with up down but nothing happens then it gets locked in low. I
# should be able to see the laser move to the target"; his two minutes: 46 presses of Up or Down with R
# held, the spot answered 3 -- 27 of them had the GUN's button down or inside twelve frames, which P76
# counted as "a move's"; and in the tank his presses fall in two heaps, 8 to 22 frames and 29 to 159).
# Both, then (MY READING): Up or Down HELD walks him, as P75 had it; Up or Down TAPPED -- let go inside
# 22 frames -- steps the spot as it is let go, and the gun's laser goes there. The gun's button does not
# stand in the way; a fist's or the dodge's does (inside ten frames before, or while it is down).
# P80 (the player, of P79: "ohhhh now I remember yes it needs to be planted because that mode is essentially
# the smart targeting system. picking which enemy and which location to hit" -- and "should be immediate
# because the player will do quick choices"): R HELD ALONE IS THE TARGETING. He is planted; Left and Right
# pick the enemy; Up and Down pick the spot ON THE PRESS. With any button down it is not the targeting:
# the pad is that button's (and a fist's or the dodge's button inside six frames of a step, the pad still
# held, takes the step back: the two were one press).
# P81 (the player: "the up and down is only if the gun is pulled out in slow mo, and slowmo it should be
# planted too"; P37, his: "same in slow motion"): the GUN'S button is not "another move" -- with it held,
# in its slowed time, the pad is still the targeting's: the spot steps, the laser goes there, he stands.
st_ = p.label("spotstep")
p.emit("load 1").push(spec.PAD_A | spec.PAD_X | spec.PAD_Y).emit("and", f"jz {st_}_nf")
p.load(YSPD).emit(f"jz {st_}")
p.emit("load 1").push(spec.PAD_UP | spec.PAD_DOWN).emit("and", f"jz {st_}_k")
p.load(YSPN).store(SPOT)
p.mark(f"{st_}_k")
p.set(YSPD, 0).emit(f"jmp {st_}")
p.mark(f"{st_}_nf")
p.load(YSPD).emit(f"jz {st_}_new")
p.addi(YSPD, -1)
p.mark(f"{st_}_new")
if SPOTGUN:
    # (the player, 2026-12-08: "the up down aiming from tank should only be from holding the gun" -- P81's own
    #  words, "the up and down is only if the gun is pulled out": the spot steps only with B held)
    p.emit("load 1").push(spec.PAD_B).emit("and", f"jz {st_}")
fresh(spec.PAD_DOWN)
fresh(spec.PAD_UP)
p.emit("sub", "dup", f"jz {st_}_no")                           # ( +1 down, -1 up )
p.load(SPOT).store(YSPN)
p.load(SPOT).emit("add", "maxi 0", "mini 2").store(SPOT).set(YSPD, 6).emit(f"jmp {st_}")
p.mark(f"{st_}_no")
p.emit("drop")
p.mark(st_)
for bit_, d_ in (() if YARD else ((spec.PAD_UP, -1), (spec.PAD_DOWN, 1))):      # the spot: it steps, and stays
    sp_ = p.label("spot")
    fresh(bit_)
    p.emit(f"jz {sp_}")
    p.load(SPOT).push(d_).emit("add", "dup").push(0).emit("lt", f"jz {sp_}_a")
    p.emit("drop").push(0)
    p.mark(f"{sp_}_a")
    p.emit("dup").push(2).emit("swap", "lt", f"jz {sp_}_b")
    p.emit("drop").push(2)
    p.mark(f"{sp_}_b")
    p.store(SPOT)
    p.mark(sp_)
fresh(spec.PAD_LEFT)
fresh(spec.PAD_RIGHT)
p.emit("or", f"jz {sel}_set")
for t_ in range(NE + 1):                  # the next one round him: bearings first
    tb = p.label("tb")
    p.load(int(TV) + t_).emit(f"jz {tb}")
    p.load(int(TPX) + t_).load(PX).emit("sub").store(W["qx"])
    p.load(int(TPZ) + t_).load(PZ).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).store(int(TB) + t_)
    p.mark(tb)
# (ORDERED BY BEARING, THEN BY NUMBER: they come at him in a file, so
# two on one bearing is the common case -- and on bearing alone the
# second of a pair could never be reached. Left is the next key up,
# Right the same round backwards.)
p.push(int(TB)).load(TSEL).emit("add", "loadi").store(W["dg"])       # his own
# (P75, his tape of P74: 6 of 11 steps went to the side he pressed -- round the ring the next one LEFT of the
# leftmost is the rightmost. In the yard a step takes the next one on THAT side, half a turn at most; none: it stays)
p.push(4096 if YARD else 9000).store(W["dc"]).load(TSEL).store(W["k"])
fresh(spec.PAD_LEFT)
p.store(W["d2"])                          # (1: leftward -- a raised bearing)
if ROOM3:
    L_TCS = p.label("tcsub")
    p.emit(f"jmp {L_TCS}_over")
    p.mark(L_TCS)                                       # ( t -- )
    p.emit("dup").push(int(TV)).emit("add", "loadi", f"jz {L_TCS}_x")
    p.load(TSEL).emit("over", "eq", f"jz {L_TCS}_o", f"jmp {L_TCS}_x")
    p.mark(f"{L_TCS}_o")
    p.emit("dup").push(int(TB)).emit("add", "loadi").load(W["dg"]).emit("sub")
    p.load(W["d2"]).emit(f"jz {L_TCS}_r")
    p.push(1023).emit("and").push(8).emit("mul", "over", "add").load(TSEL).emit("sub")
    p.emit(f"jmp {L_TCS}_w")
    p.mark(f"{L_TCS}_r")
    p.push(0).emit("swap", "sub").push(1023).emit("and").push(8).emit("mul")
    p.load(TSEL).emit("add", "over", "sub")
    p.mark(f"{L_TCS}_w")
    p.push(8191).emit("and")
    p.emit("dup").load(W["dc"]).emit("lt", f"jz {L_TCS}_n")
    p.store(W["dc"]).emit("dup").store(W["k"]).emit(f"jmp {L_TCS}_x")
    p.mark(f"{L_TCS}_n")
    p.emit("drop")
    p.mark(f"{L_TCS}_x")
    p.emit("drop", "ret")
    p.mark(f"{L_TCS}_over")
for t_ in range(NE + 1):
    if ROOM3:
        p.push(t_).emit(f"call {L_TCS}")
        continue
    tc = p.label("tc")
    p.load(int(TV) + t_).emit(f"jz {tc}")
    p.load(TSEL).push(t_).emit("eq", f"jz {tc}_o", f"jmp {tc}")
    p.mark(f"{tc}_o")
    p.load(int(TB) + t_).load(W["dg"]).emit("sub")
    p.load(W["d2"]).emit(f"jz {tc}_r")
    p.push(1023).emit("and").push(8).emit("mul").push(t_).emit("add").load(TSEL).emit("sub")
    p.emit(f"jmp {tc}_w")
    p.mark(f"{tc}_r")
    p.push(0).emit("swap", "sub").push(1023).emit("and").push(8).emit("mul")
    p.load(TSEL).emit("add").push(t_).emit("sub")
    p.mark(f"{tc}_w")
    p.push(8191).emit("and")
    p.emit("dup").load(W["dc"]).emit("lt", f"jz {tc}_n")
    p.store(W["dc"]).set(W["k"], t_).emit(f"jmp {tc}")
    p.mark(f"{tc}_n")
    p.emit("drop")
    p.mark(tc)
p.load(W["k"]).store(TSEL)
p.emit(f"jmp {sel}_set")
p.mark(f"{sel}_near")                     # the nearest in reach, or none
p.set(TSEL, -1).push32(0x7FFFFFFF).store(W["dc"])
for t_ in range(NE + 1):
    tn_ = p.label("tn")
    p.load(int(TV) + t_).emit(f"jz {tn_}")
    p.load(int(TD) + t_).load(W["dc"]).emit("lt", f"jz {tn_}")
    p.load(int(TD) + t_).store(W["dc"]).set(TSEL, t_)
    p.mark(tn_)
p.mark(f"{sel}_set")
p.set(TOK, 0)
p.push(-1).load(TSEL).emit("lt", f"jz {sel}")
p.push(int(TPX)).load(TSEL).emit("add", "loadi").store(TGTX)
p.push(int(TPZ)).load(TSEL).emit("add", "loadi").store(TGTZ)
if LASTFIND:
    # (LASTFIND, the player: "yes swing lens" -- R holding one the glass does not show (not a pixel of it: behind a wall
    #  is not shown): his steering turns to it, at most 16 a frame, and the lens eases after it as it always does)
    sw_ = p.label("lastswing")
    p.load(W["c"]).push(3).emit("lt", f"jz {sw_}")       # (the last two only: W c, how many stand, from the count above)
    p.push(int(YGS)).load(TSEL).emit("add", "loadi", f"jz {sw_}_go", f"jmp {sw_}")   # (YGS here is glass_seen: on the glass)
    p.mark(f"{sw_}_go")
    p.load(TGTX).load(PX).emit("sub").store(W["qx"]).load(TGTZ).load(PZ).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).load(YAW).emit("sub").push(512).emit("add").push(1023).emit("and").push(-512).emit("add")
    p.emit("maxi -16", "mini 16").load(YAW).emit("add").push(1023).emit("and").store(YAW)
    p.mark(sw_)
p.set(TOK, 1).emit(f"jmp {sel}")
p.mark(f"{sel}_off")
p.set(YSPD, 0)
p.set(TOK, 0)
p.mark(sel)
p.load(RHELD).store(RPREV)
# P33: ONE PRESS OF A IS ONE PRESS, WHATEVER TIME IS DOING. The jump
# read "A's first frame down" off a count the freeze holds at zero
# (so a press in a hitstop waits for the world): in slowed time that
# made every running frame of a held A its first -- one press was a
# jump AND a flip (a strafe jump went 4.1 units, not 3.1). The press
# is latched here, every frame of glass, and read once.
ah_ = p.label("ahold")
p.emit("load 1").push(spec.PAD_A).emit("and", f"jz {ah_}_u")
p.load(AHOLD).emit(f"jz {ah_}_e", f"jmp {ah_}_h")
p.mark(f"{ah_}_e")
p.set(APEND, 1)
p.mark(f"{ah_}_h")
p.addi(AHOLD, 1).emit(f"jmp {ah_}")
p.mark(f"{ah_}_u")
p.set(AHOLD, 0)
p.mark(ah_)
# P33: ANY OF THE FOUR HELD SLOWS TIME (the player: "what if gun and
# jump/evade also have the slow down"): a strike, the gun as it is
# held to its shot, a jump or a dodge ridden through.
knob(p, "hold").load(GT["carve"]).emit("lt")
knob(p, "hold").load(GT["special"]).emit("lt", "or")
knob(p, "hold").load(GT["shoot"]).emit("lt", "or")
knob(p, "hold").load(AHOLD).emit("lt", "or").store(SLOWON)
sw_ = p.label("pkslow")
p.load(FRUN).emit(f"jz {sw_}")
if RUNASTANK:                                      # (RUNASTANK: in the run too, the four held slow time; R does not)
    p.load(OLDF).emit(f"jz {sw_}")
p.load(PARK_RH).store(SLOWON)
p.mark(sw_)
# P82 (the player: "it should always return to the neutral position after slow mo is exited, i think that
# would also solve the problem of the players torso being locked into the angle after your end firing"):
# the frame slowed time ends, the spot is the body's again -- and his waist, bent to the spot, comes up
sx_ = p.label("slowout")
p.load(SLOWON).emit(f"jz {sx_}_off")
p.set(YSLO, 1).emit(f"jmp {sx_}")
p.mark(f"{sx_}_off")
p.load(YSLO).emit(f"jz {sx_}")
p.set(YSLO, 0).set(SPOT, 1)
p.mark(sx_)
pk = p.label("pick")                          # (he bows to it -- the fold the
p.push(0).load(PICK).emit("lt", f"jz {pk}_up")   # body already has, part way -- and
p.addi(PICK, -1).set(LANDT, LAND_FOR // 2 + 1)   # comes back up; only ABOVE zero)
p.push(0).store(spec.REG_PAD)
knob(p, "bow").load(F["tilt"]).emit("sub", "shr 2").load(F["tilt"]).emit("add").store(F["tilt"])
p.emit(f"jmp {pk}")
p.mark(f"{pk}_up")
p.load(F["tilt"]).emit("dup").push(3).emit("add", "shr 2", "sub").store(F["tilt"])
p.mark(pk)
# P19: A DEMON SENT IS PLACED IN THE CITY. The mover lands a fresh demon at
# its place on the ring round the origin, a frame after it is asked for
# (SPN marks which); here it is moved to where he is. In a plaza, the same
# ring round the plaza's own centre -- at the first plaza that is nothing
# at all, the fight as it always was. In a street, down one of his node's
# streets (each demon tries its own first), two nodes on: coming in.
sp_ = p.label("spn")
_yc = len(P_GAME._out)
p.load(SPN).emit(f"jz {sp_}", )
city_node(p, PX, PZ)
p.load(CT["n"]).push(0).emit("lt", f"jz {sp_}_on")
p.set(SPN, 0).emit(f"jmp {sp_}")
p.mark(f"{sp_}_on")
p.load(CT["n"]).emit("shr 4", f"shl {TSH}").push32(int(OYA * ONE)).emit("swap", "sub")
p.store(CT["x"])                                   # the node's centre, zeta
p.load(CT["n"]).push(CS - 1).emit("and", f"shl {TSH}").push32(int(OXA * ONE))
p.emit("sub").store(CT["z"])
for d in range(3):
    sd = p.label("spd")
    p.load(SPN).push(1 << d).emit("and", f"jz {sd}")
    p.load(CT["w"]).push(0xAA).emit("and", f"jz {sd}_st")          # a plaza?
    # the plaza's centre: the corner its open sides share (E: +x, N: +y)
    # (its ring place a constant: a demon placed again was anywhere)
    p.load(CT["w"]).push(8).emit("and", f"jz {sd}_w")
    p.load(CT["z"]).push32(int(HT * ONE)).emit("add").emit(f"jmp {sd}_e")
    p.mark(f"{sd}_w")
    p.load(CT["z"]).push32(int(HT * ONE)).emit("sub")
    p.mark(f"{sd}_e")
    p.push32(RING[d][1]).emit("add").store(dslot(d, "z"))
    p.load(CT["w"]).push(2).emit("and", f"jz {sd}_s")
    p.load(CT["x"]).push32(int(HT * ONE)).emit("sub").emit(f"jmp {sd}_n")
    p.mark(f"{sd}_s")
    p.load(CT["x"]).push32(int(HT * ONE)).emit("add")
    p.mark(f"{sd}_n")
    p.push32(RING[d][0]).emit("add").store(dslot(d, "x"))
    p.emit(f"jmp {sd}_o")
    p.mark(f"{sd}_st")
    for t in range(4):
        # P20: TWO STREETS ON -- the tile is 16 now, so a demon comes from
        # the node past the next: on down the same street if it goes on,
        # else round its corner; at a dead end, the dead end
        k = (d + t) % 4
        dx, dy, _ = city.DIRS[k]
        p.load(CT["w"]).emit(f"shr {2 * k}").push(3).emit("and", f"jz {sd}_t{t}")
        p.load(CT["x"]).push32(int(-dy * TILE * ONE)).emit("add").store(dslot(d, "x"))
        p.load(CT["z"]).push32(int(dx * TILE * ONE)).emit("add").store(dslot(d, "z"))
        p.load(CT["n"]).push(CSTEP[k] + int(CMAP)).emit("add", "loadi").store(W["qy"])
        for j in (k, (k + 1) % 4, (k + 3) % 4):
            jx, jy, _ = city.DIRS[j]
            far = (12.0 if j == k else 8.0) + 1.0 * d
            nj = p.label("spj")
            p.load(W["qy"]).emit(f"shr {2 * j}").push(3).emit("and", f"jz {nj}")
            p.load(dslot(d, "x")).push32(int(-jy * far * ONE)).emit("add").store(dslot(d, "x"))
            p.load(dslot(d, "z")).push32(int(jx * far * ONE)).emit("add").store(dslot(d, "z"))
            p.emit(f"jmp {sd}_o")
            p.mark(nj)
        p.emit(f"jmp {sd}_o")
        p.mark(f"{sd}_t{t}")
    p.mark(f"{sd}_o")
    p.load(dslot(d, "x")).store(dslot(d, "ox"))
    p.load(dslot(d, "z")).store(dslot(d, "oz"))
    p.mark(sd)
p.set(SPN, 0)
p.mark(sp_)
del P_GAME._out[_yc:]                        # assembled): it is 0, and this is never entered
du_ = p.label("dusk")                            # P19: his district's dusk
city_node(p, PX, PZ)
p.load(CT["n"]).push(0).emit("lt", f"jz {du_}_on", f"jmp {du_}")
p.mark(f"{du_}_on")
p.load(CT["w"]).emit("shr 23").push(15).emit("and").push(int(DUSK)).emit("add", "loadi")
p.store(spec.FOG_RGB)
p.mark(du_)
du_ = p.label("labfog")
p.push32((PAL_FOG if PAL_NEON else 0x6A2420) if PALACE else 0xE6E6E2).store(spec.FOG_RGB)      # (P101: the palace's is the town's dusk)
if ARENAS:                                       # (ARENAS: the floor's arena -- its decade's, round the order -- asked of the
    ar_ = p.label("arenaask")                    #  mover when the block holds another and the mover is nobody's)
    if CITYRUN:                                  # (THE CITY: a courtyard a floor, to the last -- its blocks numbered from 8)
        p.load(CITYF).emit(f"jz {ar_}_fg")
        if CITYSEAM:                             # (seamless: the first courtyard's; then the nearest plaza's, by the rebase)
            p.push(CY_BASE - 1).load(AR_IDX).emit("lt", f"jz {ar_}_c0", f"jmp {ar_}")
            p.mark(f"{ar_}_c0")
            p.push(CY_BASE + CZ_SK).emit(f"jmp {ar_}_w")
        else:
            p.load(YFLR).push(1).emit("sub", "maxi 0", f"mini {CY_N - 1}").push(CY_BASE).emit("add", f"jmp {ar_}_w")
        p.mark(f"{ar_}_fg")
    p.load(YFLR).push(1).emit("sub", "maxi 0").push(6554).emit("mulq")
    p.emit("dup").push(65536 // AR_N + 1).emit("mulq").push(AR_N).emit("mul", "sub")
    p.mark(f"{ar_}_w")
    if FILM:                                     # (the cut stretch: played where it was played)
        if CITYPAGE:                             # (CITYDRIFT: not on the city's page -- its title is the city's)
            p.load(PAGEC).emit(f"jz {ar_}_oz", f"jmp {ar_}_on")
            p.mark(f"{ar_}_oz")
        p.load(OLDF).emit("push 0", "eq", "mul")
        if CITYPAGE:
            p.mark(f"{ar_}_on")
    p.emit("dup").load(AR_IDX).emit("eq", f"jz {ar_}_ask", "drop", f"jmp {ar_}")
    p.mark(f"{ar_}_ask")
    p.load(spec.DMA_GO).load(spec.FAR_GO).emit("or", f"jz {ar_}_go", "drop", f"jmp {ar_}")
    p.mark(f"{ar_}_go")
    if CITYRUN:                                  # (a city block: from the city's run of them)
        p.emit("dup").push(CY_BASE - 1).emit("swap", "lt", f"jz {ar_}_fs")
        p.push(CY_BASE).emit("sub").push(AR_LEN).emit("mul").push32(int(CY_CRAM)).emit("add")
        if CITYSEAM:
            _sm_load(p)
            # (the run's first block: he wakes at the city's start, facing out of it; the run's cells new)
            p.push32(CZ_START[0]).emit("dup").store(PX).store(AR["ox"]).push32(CZ_START[1]).emit("dup").store(PZ).store(AR["oz"])
            p.set(YAW, CZ_SYAW).set(CY, CZ_SYAW).set(HEAD, CZ_SYAW).set(F["vx"], 0).set(F["vz"], 0)
            p.set(CZ_FON, 0).set(CZ_CLR, 0).set(CZ_RB, 0).push(-1).store(CZ_ANC)
            if CITYBOX:
                p.set(CZ_CLR2, 0)
            if CITYLOOK:
                p.set(CZ_DR, _sk_)
            for e_ in ENEMY:                             # (nobody: the title's bodies stood across his first street)
                p.set(e_["st"], 0)
            p.emit(f"jmp {ar_}")
        else:
            p.emit(f"jmp {ar_}_s")
        p.mark(f"{ar_}_fs")
    p.push(AR_LEN).emit("mul").push32(int(AR_CRAM)).emit("add")
    p.mark(f"{ar_}_s")
    p.store(spec.DMA_SRC)
    p.push(int(AR_BLK)).store(spec.DMA_DST).push(AR_LEN).store(spec.DMA_LEN).set(spec.DMA_GO, 1)
    p.mark(ar_)
# P22: THE LIGHT, each frame. The town's own dark is the light knob's
# level, a notch darker a district toward the core (to 3 of 32); what
# burns stays at full (DIF takes up what AMB gives away). The lanterns
# GUTTER: now and then, for two frames, a little less. And a FLASH --
# the gate unlocked, the key taken -- lifts the dark and lets it fall.
lt_ = p.label("light")
knob(p, "light").load(CT["w"]).emit("shr 23").push(15).emit("and", "sub")
p.emit("dup").push(3).emit("lt", f"jz {lt_}_a")
p.emit("drop").push(3)
p.mark(f"{lt_}_a")
p.load(LFLASH).emit("add", "dup").push(32).emit("swap", "lt", f"jz {lt_}_b")   # 32 < it
p.emit("drop").push(32)
p.mark(f"{lt_}_b")
p.emit("dup").store(spec.LIGHT_AMB)
p.push(33).emit("swap", "sub")                                # what is left, to the top
p.load(spec.REG_FRAME).emit("shr 1").push32(2654435761).emit("mul", "shr 24")
p.push(63).emit("and").push(2).emit("lt", f"jz {lt_}_g")      # the gutter
p.push(3).emit("sub")
p.mark(f"{lt_}_g")
p.store(spec.LIGHT_DIF)
p.load(LFLASH).emit(f"jz {lt_}")
p.addi(LFLASH, -1)
p.mark(lt_)
# THE AMBUSH: a district's horde wakes when he walks into its plaza
p.load(CT["w"]).push(0xAA).emit("and", f"jz {du_}")
p.load(CT["w"]).emit("shr 23").push(15).emit("and").load(LVL).emit("eq", f"jz {du_}")
p.mark(du_)
# THE JAB'S CONTEXT: the district's key within reach and ahead of him
# (1), or -- the key held -- its gate (2). The jab is then that, and
# only then: he is never turned or drawn to it.
kn = p.label("ctx")
p.set(KNEAR, 0)
p.load(LVL).push(len(GATES)).emit("lt", f"jz {kn}")          # (the last district: none)
p.load(KEY).emit(f"jz {kn}_k")
p.load(LVL).push(GT_N).emit("mul").push(int(GATE_T) + 4).emit("add", "dup", "loadi").store(KX)
p.push(1).emit("add", "loadi").store(KZ)
p.push32(int(3.9 ** 2 * ONE)).store(W["d2"]).emit(f"jmp {kn}_t")
p.mark(f"{kn}_k")
p.push(int(KEYPOS)).load(LVL).push(2).emit("mul", "add", "dup", "loadi").store(KX)
p.push(1).emit("add", "loadi").store(KZ)
p.push32(int(1.4 ** 2 * ONE)).store(W["d2"])
p.mark(f"{kn}_t")
p.load(KX).load(PX).emit("sub").store(W["qx"]).load(KZ).load(PZ).emit("sub").store(W["qz"])
# (NEAR ON EACH AXIS FIRST: a square of more than 181 units overflows the
# word and reads as a small one -- across town from the key, the jab
# would have picked it up. Found by a test that happened to stand there.)
for q_ in (W["qx"], W["qz"]):
    p.load(q_).emit("dup").push(0).emit("lt", f"jz {kn}_p{int(q_)}")
    p.push(0).emit("swap", "sub")
    p.mark(f"{kn}_p{int(q_)}")
    p.push32(8 * ONE).emit("lt", f"jz {kn}")
p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add")
p.load(W["d2"]).emit("lt", f"jz {kn}")                       # in reach
sin_of(p, 256)
p.load(W["qz"]).emit("mulq")
sin_of(p)
p.load(W["qx"]).emit("mulq", "sub")                          # fwd . to it
p.push(0).emit("swap", "lt", f"jz {kn}")                     # ahead
p.load(KEY).push(1).emit("add").store(KNEAR)
p.mark(kn)
# P13: a FRESH Start in the fight pages in the pause (its words over the end)
pa_ = p.label("pause")
held(spec.PAD_START)
p.emit(f"jz {pa_}")
p.load(PV).push(spec.PAD_START).emit("and", f"jz {pa_}_g", f"jmp {pa_}")
p.mark(f"{pa_}_g")
p.load(F["dead"]).emit(f"jz {pa_}_go", f"jmp {pa_}")
p.mark(f"{pa_}_go")
if FILM:
    p.set(PZT, 0)                                # (D1: the menu opens in the dark)
p.set(spec.DMA_SRC, int(END_PAUSE)).set(spec.DMA_DST, END_LO)
p.set(spec.DMA_LEN, B_END).set(spec.DMA_GO, 1)
p.set(spec.OVL_SRC, int(PAUSE_PROG)).set(spec.OVL_DST, 0)
page_len(p, "PAUSE")
p.set(spec.OVL_GO, 1)
p.mark(pa_)
PRVX, PRVZ = cart.var("ar_px"), cart.var("ar_pz")
p.load(AR["ox"]).store(PRVX).load(AR["oz"]).store(PRVZ)
p.load(PX).store(AR["ox"]).load(PZ).store(AR["oz"])     # where he stood
L = {k: p.label(k) for k in ("dead", "frozen", "free", "walk", "idle",
                             "motion", "anim", "pi", "pj", "pd", "iw",
                             "notap", "brk", "hook", "tapd", "nobuf", "busy",
                             "hurt", "launch", "turnd", "pm", "ph")}
# P18: FOCUS. Targeting, an attack held past a tap slows the world to a
# third until it is let go; a launcher that lands does it for a second.
# The slow is a FREEZE two frames in three -- his and theirs, the hitstop's
# own path -- so everything keeps its rhythm in the fight's time, and the
# buttons are read through it. f_skip is the phase: 0 runs, 1 and 2 hold.
fc = p.label("focus")
GEST = p.label("gest")                           # (the grammar, below)
p.load(F["slow"]).emit(f"jz {fc}_n", f"jmp {fc}_s")   # (counted in the fight's
p.mark(f"{fc}_n")                                     # time: on running frames)
# P30: A BUTTON HELD SLOWS TIME (the player: "each button can get held
# keeping the string, slowing time and releasing ... the slow motion
# gives time to think"). Past the hold knob's frames the fight -- his own
# blow too -- runs one frame in the slow knob's; let go, and it runs.
p.load(SLOWON).emit(f"jz {fc}_o")
p.mark(f"{fc}_s")
p.load(F["skip"]).push(1).emit("add", "dup")
(knob(p, "slow") if L2 else p.push(SLOW_EVERY)).emit("lt", f"jz {fc}_w")
p.store(F["skip"]).emit(f"jmp {fc}")
p.mark(f"{fc}_w")
p.emit("drop")
p.load(F["slow"]).emit(f"jz {fc}_o")
p.addi(F["slow"], -1)
p.mark(f"{fc}_o")
p.set(F["skip"], 0)
p.mark(fc)
p.load(F["dead"]).emit(f"jz {L['dead']}_no", f"jmp {L['dead']}")
p.mark(f"{L['dead']}_no")
p.load(F["skip"]).emit(f"jz {fc}_r")             # a held frame: listen, and hold
# P67 (the player: "the gun in slowmo only does 3 shot bursts"; his tape of P66: slowed, six rounds went in
# fifty frames and then 23 presses met an empty gun -- its 24 frames of reload were the fight's, 84 on the clock):
# the park's cylinder turns by the clock; slowed, it is full again in the same 0.4 seconds
prl = p.label("pkreload")
p.load(RLD).emit(f"jz {prl}")
p.addi(RLD, -1)
p.load(RLD).emit(f"jz {prl}_d", f"jmp {prl}")
p.mark(f"{prl}_d")
p.set(SHOTS, 0)
p.mark(prl)
# P69: ...and a held frame turns him too, if the run steered him on the fight's last frame
pht = p.label("pkheldturn")
p.load(PARK_TOK).load(F["sty"]).push(1).emit("eq", "and", f"jz {pht}")
park_turn(True)
p.mark(pht)
if HIS_TIME:
    # T3: HIS TIME (above, at HIS_TIME) -- a held frame, and he is running
    ht_ = p.label("histime")
    if FILM: # (not under his title film: the stretch plays as he played it)
        p.load(OLDF).emit(f"jz {ht_}_nf", f"jmp {ht_}")
        p.mark(f"{ht_}_nf")
    p.load(SLOWON).emit(f"jz {ht_}")
    p.load(F["sty"]).push(1).emit("eq", f"jz {ht_}")
    p.load(ANIM).push(5).emit("eq", f"jz {ht_}")
    p.load(F["hs"]).emit(f"jz {ht_}_go", f"jmp {ht_}")
    p.mark(f"{ht_}_go")
    for pos_, vel_ in ((PX, F["vx"]), (PZ, F["vz"])):
        p.load(pos_).load(vel_)
        knob(p, "run")
        p.emit("mulq").push(HIS_PACE).emit("mulq", "add").store(pos_)
    keep_in_arena(PX, PZ, AR["ox"], AR["oz"])
    p.load(F["spd"]).push(int(RUN_STRIDE * ONE)).emit("mulq").push(HIS_PACE).emit("mulq").load(F["ph"]).emit("add").store(F["ph"])
    p.mark(ht_)
if HELDPOSE:
    # TND_HELDPOSE (above, at HELDPOSE): the stride's frame by his own clock on a held frame
    assert NPOSE["run"] == 16
    hp_ = p.label("heldpose")
    if FILM:
        p.load(OLDF).emit(f"jz {hp_}_nf", f"jmp {hp_}")
        p.mark(f"{hp_}_nf")
    p.load(SLOWON).emit(f"jz {hp_}")
    p.load(F["sty"]).push(1).emit("eq").load(ANIM).push(5).emit("eq", "and")            # in the stride, on his feet...
    p.load(F["py"])
    for c_ in (F["evf"], F["hs"], YMT, RLND, YAIR):                                    # ...no move, no stop, no landing
        p.load(c_).emit("or")
    p.push(0).emit("eq", "and")
    p.push(base["run"] - 1).load(POSE).emit("lt", "and").load(POSE).push(base["run"] + 16).emit("lt", "and", f"jz {hp_}")
    p.load(F["ph"]).emit("shr 16").push(15).emit("and", "dup").store(RPH)              # (RPH as the pose block: no base)
    p.push(base["run"]).emit("add").store(POSE)
    p.mark(hp_)
if TIME_IMPACT:
    # T2 (the player: "the running gun should be faster in slow mo, i think the impact is slowing things down"; then
    # "how are these systems layered?"): IMPACT IS COUNTED IN THE GLASS'S TIME. The hitstop counted down only on the
    # fight's frames, so slowed (one in three) a ten-frame stop held the world thirty -- half a second for every round
    # that landed in a slowed run. A held frame now counts the stop down too.
    ti_ = p.label("timpact")
    if FILM:
        p.load(OLDF).emit(f"jz {ti_}_nf", f"jmp {ti_}")
        p.mark(f"{ti_}_nf")
    p.load(F["stop"]).emit(f"jz {ti_}")
    p.addi(F["stop"], -1)
    p.mark(ti_)
p.emit(f"call {GEST}")
p.set(GT["jump"], 0).emit(f"jmp {L['frozen']}")
p.mark(f"{fc}_r")
p.set(PARK_TOK, 0)
# P16: THE FREEZE STILL LISTENS. A landed blow stops the world for its
# hitstop, and until now it stopped the buttons too: on the first tape of
# real play (games/tnd/docs/TND-PORT.md, P16) a third of every press began inside a
# freeze -- 39 of 116 on the haymaker's own button -- and was simply lost.
# The grammar below is a subroutine now, run in the freeze as well: a press
# in the stop is buffered and thrown the moment the body is free (the
# buffer does not age while frozen). The jump is the one press that is not
# buffered -- it fires on its first held frame -- so its count is held at
# zero through the freeze and that frame comes when the world moves again.
# T1 (the player: "the freezing is starting to impact gameplay throughout not just from this, can you tune it down
# just a bit?"): THE WORLD'S STOP IS NEVER MORE THAN STOP_MOST frames -- its stops stack (a move's own, the last
# blow's six, the critical stance's six, the severity's); on his Z1 tape 13.7% of the fight was stopped, 1 stop in 4
# past ten frames, the longest 43. Not under his title film (the stretch plays as he played it)
STOP_MOST = 10
tc_ = p.label("stopcap")
if FILM:
    p.load(OLDF).emit(f"jz {tc_}_c", f"jmp {tc_}")
    p.mark(f"{tc_}_c")
p.load(F["stop"]).emit(f"mini {STOP_MOST}").store(F["stop"])
p.mark(tc_)
p.load(F["stop"]).emit(f"jz {L['frozen']}_no")
p.addi(F["stop"], -1).emit(f"call {GEST}")
p.set(GT["jump"], 0).emit(f"jmp {L['frozen']}")
p.mark(f"{L['frozen']}_no")
# P109: HIS UNTOUCHABLE FRAMES -- I_FR of them from the frame an evade begins (its frames rose) or he leaves the
# ground (his height was nothing a frame ago), on the world's clock (P112: here, where every frame the world moves comes -- a blow
# jumped round where it was)
if_ = p.label("iframes")
p.load(IFR).emit(f"jz {if_}_z")
p.addi(IFR, -1)
p.mark(f"{if_}_z")
p.load(IFE).load(F["evf"]).emit("lt", f"jz {if_}_e")          # (what it was < what it is)
p.set(IFR, I_FR)
p.mark(f"{if_}_e")
p.load(IFY).emit(f"jz {if_}_y", f"jmp {if_}_n")
p.mark(f"{if_}_y")
p.load(F["py"]).emit(f"jz {if_}_n")
p.set(IFR, I_FR)
p.mark(f"{if_}_n")
p.load(F["evf"]).store(IFE).load(F["py"]).store(IFY)
# P112: the fight's clock; and A JAB WHOSE LIVE FRAMES ARE OVER WITH NOTHING STRUCK ends the rhythm
p.addi(RHC, 1)
p.load(ANIM).push(2).emit("eq", f"jz {if_}_j")
p.load(F["mv"]).emit(f"jz {if_}_jj", f"jmp {if_}_j")
p.mark(f"{if_}_jj")
p.load(YCON).emit(f"jz {if_}_jm", f"jmp {if_}_j")
p.mark(f"{if_}_jm")
p.load(AF)
row(PMT, F["mv"], "endact")
p.push(2).emit("add", "eq", f"jz {if_}_j")
p.set(RHN, 0)
p.mark(f"{if_}_j")
# P34: THE GUN IS DRAWN WHILE B IS DOWN (the player: "next we work on the
# gunplay, make it feel more tactical too"). The shot is B's release, as
# ever -- but the five frames a shot took to come up after it are now
# spent while the button is held: a frame of draw for each frame down,
# and the shot starts that far in. Held five frames, it fires the frame
# after he lets go. (Let go, the gun comes down as it came up.)
gd_ = p.label("gundraw")
held(spec.PAD_B)
p.emit(f"jz {gd_}_u")
p.load(DRAW).push(DRAW_MAX).emit("lt", f"jz {gd_}")
p.addi(DRAW, 1).emit(f"jmp {gd_}")
p.mark(f"{gd_}_u")
p.load(DRAW).emit(f"jz {gd_}")
p.addi(DRAW, -1)
p.mark(gd_)
# P35: AIMING (the player, of P34 on glass: "just needs some fixing on
# the movement when in slow motion gun drawn"). On the tape he held B for
# up to eighteen seconds and tapped Left and Right to bring the sight
# round -- and each tap threw his body a quarter turn to that side of his
# steering (the pad was still the shot's way) while his steering crept a
# notch a frame under it. Now: B held PAST the hold knob, he is aiming.
# His steering comes round to where his body points (the boxer's cross
# too) -- once -- and from then the pad moves him as it does with no
# button down: Left and Right TURN him (finely: below), Up and Down walk
# him, and the shot goes where he faces. A direction with a FRESH B is
# still a shot that way.
# (the aim is taken up below, once this frame's buttons are read)
# P35: THE LOCK (the player: "do the targeting now too. right shoulder,
# use the item as the target" -- and, of P18, his own: "R = targeting:
# planted"). R held, the district's item in reach of it (the key; the
# key held, its gate), he squares up to it: his steering -- in the
# boxer, his cross -- comes round to its bearing and stays on it, his
# body with it. He is planted (the tank neither walks nor turns; the
# dodges and the boxer's steps are his, round it), and a blow or a
# shot goes AT it, whatever the pad says. Not in the run.
# P36: IN THE RUN TOO -- there the lock does not turn him (the run
# steers ROUND it, below); and his superman punch stops at the item.
lk3 = p.label("lock3")
p.load(RSHOT).emit(f"jz {lk3}_rs")
p.addi(RSHOT, -1)
p.mark(f"{lk3}_rs")
p.load(PARK_SPQ).emit(f"jz {lk3}_rj")
p.addi(PARK_SPQ, -1)
p.mark(f"{lk3}_rj")
if LANCESTAKE:                                     # (LANCESTAKE: the lance's burst counts the fight's frames, as this does)
    p.load(AX_LSK).emit(f"jz {lk3}_lk")
    p.addi(AX_LSK, -1).load(AX_LSK).emit(f"jz {lk3}_l0", f"jmp {lk3}_lk")
    p.mark(f"{lk3}_l0")
    p.set(YBX, 0)                                  # (its frames done: the slide's reach ahead again)
    p.mark(f"{lk3}_lk")
p.set(LOCK, 0)
p.load(RHELD).emit(f"jz {lk3}_np")
p.emit("load 1").push(15).emit("and", f"jz {lk3}_np", f"jmp {lk3}_pd")
p.mark(f"{lk3}_np")                       # (no R, or no pad: the next circle is a new one)
p.set(RPAD, 0)
p.mark(f"{lk3}_pd")
p.load(RHELD).emit(f"jz {lk3}")
p.load(TOK).emit(f"jz {lk3}")
p.load(TGX).load(PX).emit("sub").store(W["qx"]).load(TGZ).load(PZ).emit("sub").store(W["qz"])
for q_ in (W["qx"], W["qz"]):
    p.load(q_).emit("dup").push(0).emit("lt", f"jz {lk3}_p{int(q_)}")
    p.push(0).emit("swap", "sub")
    p.mark(f"{lk3}_p{int(q_)}")
    p.push32(int(LOCK_RANGE * ONE)).emit("lt", f"jz {lk3}")
p.emit(f"call {L_YAW}")
p.load(F["brg"]).store(LBRG).set(LOCK, 1)
p.load(F["sty"]).push(1).emit("eq", f"jz {lk3}_sq", f"jmp {lk3}")
p.mark(f"{lk3}_sq")
p.set(TURNED, 0)
p.load(F["sty"]).push(2).emit("eq", f"jz {lk3}_t")
p.load(F["latch"]).store(YAW)
p.mark(f"{lk3}_t")
p.load(F["brg"]).store(W["head"]).push(LOCK_TURN).store(W["dg"]).emit(f"call {L_STEER}")
p.load(YAW).store(F["latch"])
p.mark(lk3)
# P42: THE LAB'S BODIES STAND -- "stationary for now" -- and what
# they do is ANSWER A BLOW: each has a speed along the floor and a
# rise, which a blow gives it by the move, the knobs and its weight
# (L_HITR), and which the floor's grip and its own fall take back; a
# wall stops it; held, it does not turn; else it turns to face him.
# Down, it lies DOWN_FOR frames and gets up where it lies. And WHO
# stands there is the knob's: turned, they are put back on their marks.

CHESS_MIND = CHESS and os.environ.get("TND_CHESS_MIND") == "1"
if CHESS_MIND:
    assert CHESS_LEAN and PERC_ON and GLASS_ON
    CHS, CHO = cart.var("chess_line"), cart.var("chess_on")
    CH_MOVE = os.environ.get("TND_CH_MOVE", "1" if CHESS_SET else "0") == "1"
    CH_TOL = int(os.environ.get("TND_CH_TOL", 40))             # (how far off its line is on it: of 1,024 a turn)
    CH_STRIKE = float(os.environ.get("TND_CH_STRIKE", 1.35))   # (where it strikes from: the old side's distance)
    CH_HOLD = float(os.environ.get("TND_CH_HOLD", 3.4))        # (where the thorn holds off)
    CH_CLEAR = int(os.environ.get("TND_CH_CLEAR", 220000000))    # (the thorn's pixels x depth squared, depth in 64ths: clear at and over this.
    #  In a six-kind fight it read 2.6e8 to 2.9e8 at its most and 1.9e8 at the median -- tndforge/out/mind4: four fifths of whole)


def yard_ai_emit():
    """P71: one body's part in the fight (see the tables) -- awake or not; free, telling, in a blow, dodging.
            ONE routine: YK is which body, YAB its record, YTB its size's row. (Written out a body each it was 2,900
            words and the cart 1,433 over its page: the bodies are rows, and so is this.)"""
    ya = L_YAI

    def ef(o_):
        p.load(YAB)
        if o_:
            p.push(o_).emit("add")
        p.emit("loadi")

    def es(o_):                                            # ( v -- )
        p.load(YAB)
        if o_:
            p.push(o_).emit("add")
        p.emit("storei")

    def af(a_):
        p.push(int(a_)).load(YK).emit("add", "loadi")

    def as_(a_):                                           # ( v -- )
        p.push(int(a_)).load(YK).emit("add", "storei")

    def aset(a_, v_):
        p.push(v_)
        as_(a_)

    def seen():                                            # ( -- 1|0) VI-1: body YK, seen by the glass
        if not GLASS_ON:
            af(YSEEN)
            return
        lb_ = p.label("glass")
        p.load(GLOLD)
        if FILM:
            p.load(OLDF).emit("or")
        p.emit(f"jz {lb_}_g")
        af(YSEEN)
        p.emit(f"jmp {lb_}")
        p.mark(f"{lb_}_g")
        af(YGS)
        p.mark(lb_)

    def tp(i_):
        p.load(YTB)
        if i_:
            p.push(i_).emit("add")
        p.emit("loadi")

    def _by_rank():                                        # ( frames -- frames ) HARDER: a sixteenth less a rank he holds
        if not HARDER:
            return
        p.push(16).load(SY["rank"])
        if FILM:
            p.load(OLDF).emit("push 0", "eq", "mul")
        p.emit("sub", "mul", "shr 4")

    def step_and_keep():                                   # (YP: where it would be, where it was) -> its record
        keep_in_arena(YP, int(YP) + 1, int(YP) + 2, int(YP) + 3)
        for o_ in range(4):
            p.load(int(YP) + o_)
            es(o_)
    F_YAW, F_ST, F_STUN, F_FL, F_PH, F_WALK = 4, 5, 7, 8, 9, 11
    p.emit(f"jmp {ya}_over")
    p.mark(ya)
    if DEVIL and DEVIL_TEAR:                           # THE TEAR AT THE KILL: sealed, and nothing left in it
        dk_ = p.label("deviltear")
        p.push(DEVIL_AT - 1).push(DVL).load(YK).emit("add", "loadi", "lt")
        ef(6)
        p.push(1).emit("lt", "and", f"jz {dk_}")
        p.push(DVL).load(YK).emit("add", "loadi").push(255).emit("and").push(DEVIL_GIFT).emit("mul").load(PHP).emit("add", "mini 140").store(PHP)
        p.push(0).push(DVL).load(YK).emit("add", "storei")
        p.load(YAB).store(STB).emit(f"call {L_STAIN}_w", f"call {L_STAIN}_w", f"call {L_STAIN}_w")
        p.load(F["stop"]).emit("maxi 8").store(F["stop"]).set(F["shake"], 16)
        p.mark(dk_)
    if DEVIL_TURN:                                     # THE PASSAGE: a pose a frame of the fight, while any is left
        dt_ = p.label("devilturn")
        p.push(DVL).load(YK).emit("add", "loadi", "shr 8", f"jz {dt_}")
        p.push(DVL).load(YK).emit("add", "loadi").push(256).emit("sub").push(DVL).load(YK).emit("add", "storei")
        p.mark(dt_)
    aset(YTEL, 0)                                      # (P109: unlit, unless it is telling this frame)
    af(YSTT)                                           # (P115: stung, it is silver while the sting lasts)
    p.emit(f"jz {ya}_ns0")
    af(YSTT)
    p.push(1).emit("sub")
    as_(YSTT)
    p.push32(STING_WORD)
    as_(YTEL)
    p.mark(f"{ya}_ns0")
    # down, held, or in the air: out of it (and struck, awake)
    ef(F_ST)
    p.push(1).emit("eq", f"jz {ya}_off")
    ef(F_STUN)
    p.emit(f"jz {ya}_ns")
    aset(YAWK, 1)
    # P115 (the player: "The goal is to be able to resond to their attack with a quicker response, it
    # cancels out, leaving a silver sting"; asked, a blow that lands while they tell or wind up): STRUCK
    # WHILE IT TELLS, OR IN ITS BLOW'S WIND-UP (before the blow is live, and not after it has landed), IT IS
    # COUNTERED -- the string is lost as ever, and the sting: silver on the body and a silver burst on it,
    # the ring, and the meter paid for the counter as a way of its own.
    af(YACT)
    p.push(Y_TELL).emit("eq", f"jz {ya}_kc1", f"jmp {ya}_kct")
    p.mark(f"{ya}_kc1")
    af(YACT)
    p.push(Y_BLOW).emit("eq", f"jz {ya}_kcn")
    af(YHIT)
    p.emit(f"jz {ya}_kc2", f"jmp {ya}_kcn")
    p.mark(f"{ya}_kc2")
    af(YTM)
    p.push(int(PMT) + MR["start"])
    af(YSP)
    p.push(15).emit("and").push(NMR).emit("mul", "add", "loadi", "lt", f"jz {ya}_kcn")
    p.mark(f"{ya}_kct")
    aset(YSTT, STING_F)
    ef(0)
    p.store(int(SPK))
    af(EY)
    p.push(int(1.2 * ONE)).emit("add").store(int(SPK) + 1)
    ef(1)
    p.store(int(SPK) + 2)
    p.set(int(SPK) + 3, SPARK_FOR * 3).set(SPKM, SILVER_M).emit(f"call {L_RING}")
    p.push(0x200F).store(YWAY).set(YSV, STING_WORTH).emit(f"call {L_YPAY}")
    p.mark(f"{ya}_kcn")
    # P76 (the player: "tank targeting gives the head shot body shot leg shot choice. thats important. those
    # should have specfic effects on the enemy"): WHERE IT WAS STRUCK STAYS WITH IT. (A fist or a round already
    # takes more off the head and holds the legs longer.)
    #   the HEAD   DAZED three seconds and more: it slips nothing, its tell is twice as long, and it sways
    #   the BODY   WINDED: its next string is a second and a half off, and it has lost its side
    #   the LEGS   HOBBLED four seconds: half its pace -- and struck in the legs again meanwhile, it is DOWN
    af(YZP)
    p.emit(f"jz {ya}_off")
    aset(YZP, 0)
    p.load(HITZ).emit(f"jz {ya}_zh")
    p.load(HITZ).push(1).emit("eq", f"jz {ya}_zl")
    aset(YCD, 100)
    p.emit(f"jmp {ya}_off")
    p.mark(f"{ya}_zh")
    aset(YDZ, 200)
    p.emit(f"jmp {ya}_off")
    p.mark(f"{ya}_zl")
    af(YHB)
    p.emit(f"jz {ya}_zl1")
    if TYRANT:                                             # (K6: the anchor's legs are not taken from under him)
        _anchored(p, YK, f"{ya}_zl1")
    p.push(2)
    es(F_ST)
    p.push(0)
    es(12)
    aset(YHB, 0)
    p.emit(f"jmp {ya}_off")
    p.mark(f"{ya}_zl1")
    aset(YHB, 260)
    p.emit(f"jmp {ya}_off")
    p.mark(f"{ya}_ns")
    af(EY)
    p.emit(f"jz {ya}_on")
    p.mark(f"{ya}_off")
    aset(YACT, Y_FREE)
    aset(YTM, 0)
    aset(YENG, 0)
    p.push(0)
    es(F_WALK)
    p.emit("ret")
    p.mark(f"{ya}_on")
    p.push(0)
    es(F_WALK)
    p.load(PX)
    ef(0)
    p.emit("sub").store(W["qx"]).load(PZ)
    ef(1)
    p.emit("sub").store(W["qz"])
    p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add").store(YD2)
    if DEVIL and DEVIL_CRY:
        dv_ = p.label("devilcry")
        assert J2, "TND_DEVIL=2 reads J's ticks since Z's swing"
        p.push(DVL).load(YK).emit("add", "loadi").push(0).emit("lt", f"jz {dv_}_a", f"jmp {ya}_sleep")     # (cried: to its mark)
        p.mark(f"{dv_}_a")
        p.push(DEVIL_AT - 1).push(DVL).load(YK).emit("add", "loadi").push(255).emit("and", "lt", f"jz {dv_}")
        af(YJOLT)                                  # (struck, or a swing of his begun within the second: it is all to do again)
        p.emit("push 0", "eq").push(59).load(JPK).emit("shr 12").push(255).emit("and", "lt", "and")
        p.load(YFIGHT).emit("and").load(F["dead"]).emit("push 0", "eq", "and")
        if FILM:
            p.load(OLDF).emit("push 0", "eq", "and")
        p.emit(f"jz {dv_}_r")
        af(YENG)                                   # (counted while it has a side before him, in reach: it fights him the while)
        p.emit("push 0", "eq", "push 1", "xor").load(YD2).push32(int(DEVIL_NEAR ** 2 * ONE)).emit("lt", "and", f"jz {dv_}")
        p.push(DVL).load(YK).emit("add", "loadi").push(256).emit("add", "dup").push(DVL).load(YK).emit("add", "storei")
        p.emit("shr 8").push(DEVIL_WIT).emit("lt", f"jz {dv_}_t", f"jmp {dv_}")
        p.mark(f"{dv_}_t")                         # THE TEAR: what it held, to him; and it is as it was grown
        p.push(DVL).load(YK).emit("add", "loadi").push(255).emit("and").push(DEVIL_GIFT).emit("mul").load(PHP).emit("add", "mini 140").store(PHP)
        p.push(-1).push(DVL).load(YK).emit("add", "storei")
        aset(YACT, Y_FREE)
        aset(YENG, 0)
        ef(0)
        p.store(int(SPK))
        ef(1)
        p.store(int(SPK) + 2).set(int(SPK) + 1, int(1.5 * ONE)).set(int(SPK) + 3, SPARK_FOR)
        p.emit(f"jmp {ya}_sleep")
        p.mark(f"{dv_}_r")
        p.push(DVL).load(YK).emit("add", "loadi").push(255).emit("and").push(DVL).load(YK).emit("add", "storei")
        p.mark(dv_)
    p.load(YFIGHT).load(F["dead"]).push(0).emit("eq", "and", f"jz {ya}_sleep")
    p.load(YD2).push32(Y_AGGRO2).emit("lt", f"jz {ya}_a0")
    aset(YAWK, 1)
    p.mark(f"{ya}_a0")
    # P75 (his tape of P74: eleven minutes in the ring with the two of it -- the range's five, twelve units
    # off, slept through it and landed nothing): A FIGHT CALLS THE OTHERS. With anybody awake, he wakes what
    # is within sixteen units.
    p.load(YHOT).emit(f"jz {ya}_a1")
    p.load(YD2).push32(int(16.0 ** 2 * ONE)).emit("lt", f"jz {ya}_a1")
    aset(YAWK, 1)
    p.mark(f"{ya}_a1")
    p.push32(Y_LEASH2).load(YD2).emit("lt", f"jz {ya}_aw")
    p.mark(f"{ya}_sleep")
    aset(YAWK, 0)
    p.mark(f"{ya}_aw")
    for n_, arr_ in enumerate((YCD, YDZ, YHB)):
        af(arr_)
        p.emit(f"jz {ya}_c{n_}")
        af(arr_)
        p.push(1).emit("sub")
        as_(arr_)
        p.mark(f"{ya}_c{n_}")
    af(YDZ)                                                # (dazed, it sways: its lean thrown back every half second)
    p.push(31).emit("and").push(16).emit("eq", f"jz {ya}_sw")
    p.push(40).push(int(ETL)).load(YK).emit("add", "storei")
    p.mark(f"{ya}_sw")
    af(YENG)
    p.load(YSC).emit("or").store(YSC)
    af(YAWK)
    p.load(YHC).emit("or").store(YHC)
    af(YACT)
    p.store(YST)
    p.load(YST).emit(f"jz {ya}_free")
    p.load(YST).push(Y_TELL).emit("eq", f"jz {ya}_n1", f"jmp {ya}_tell")
    p.mark(f"{ya}_n1")
    p.load(YST).push(Y_BLOW).emit("eq", f"jz {ya}_dodge", f"jmp {ya}_blow")
    # FREE
    p.mark(f"{ya}_free")
    af(YAWK)
    p.load(CSTE).push(1).emit("xor", "and")
    p.emit(f"jz {ya}_home")
    # P74 (his tape of P73, ten minutes: the four of the horde landed 7 of 149 blows -- their places were at his
    # sides and behind, out of the shot, where a body neither is drawn nor begins -- and the double 94): THE
    # FIGHT HAS TURNS. Two SIDES before him (a tenth of a turn either way, in reach); a body ENGAGES -- takes a
    # side -- on its own frame of an eight-frame round, if it is ready, drawn, and a side is free; engaged, it
    # closes, tells and throws its string, and the string done (or it struck, or two and a half seconds without
    # a blow begun) it gives the side up. The others WAIT in an arc before him, three units out -- as many as
    # the frame's store can draw; past that, out wide, behind the shot, until there is room.
    if CHESS_MIND:
        # TND_CHESS_MIND (the player, 2026-12-30: "placement in the world but minds relative to the player"; asked what a
        # piece's lines are measured against: "whats on the screen perception engine"). THE BOARD IS THE GLASS. A kind has
        # no side and waits in no arc. Its LINES are the camera's: T, where it stands about him as the picture lies (0 beyond
        # him up the glass, 512 between him and the lens, 256 either side). The husk and the thorn keep his DIAGONALS (an
        # eighth of a turn off those four), the sealed his FILE (beyond him or before him). A kind goes to the nearest place
        # on its line, in reach; there, SEEN by the last paint, it tells. The thorn holds off, CH_HOLD out on its diagonal,
        # until the paint shows it CLEAR (CH_CLEAR of what it shows alone: nobody stands before it on the glass); then it
        # comes down the line. Turn the lens and every line turns with it. (The double: as it was, below.)
        p.load(YK).push(len(ENEMY) - 1).emit("lt", f"jz {ya}_chd")
        p.emit(f"call {ya}_chl", f"jmp {ya}_chg")
        p.mark(f"{ya}_chl")                                # ( -- ) its line: YBR and YRAD its place, CHO on it and seen (the thorn: and clear)
        p.emit(f"call {L_YAW}")
        p.load(F["brg"]).push(512).emit("add").load(spec.CAM_YAW).emit("sub").push(1023).emit("and").store(YST)
        # (its place is BEYOND him, where the lens has it: the diagonal on its own side of his file, 128 or 896; the sealed, 0.
        #  The first cut let a kind take the nearest of all four diagonals: the two between him and the lens are out of the
        #  picture, and a body there was seen 4 to 14 frames in a hundred and never told -- tndforge/out/mind3b)
        p.push(511).load(YST).emit("lt").push(768).emit("mul").push(128).emit("add")
        p.load(YK).push(1).emit("eq", "push 0", "eq", "mul")
        if CHESS_SET:
            # (the rest of the set, the horde's bodies 3, 4, 5 -- TND_CHESS_SET:
            #  THE STILT keeps the KNIGHT's lines: between his file and his diagonal, 75 of 1,024 off the file, its own side;
            #  THE WHITE QUEEN any of his three lines beyond him: his file if she is within a sixteenth of a turn of it, else
            #    the diagonal on her side;
            #  THE RED KING no line: where it stands about him is its place, and it comes on only while the paint does NOT show it
            #    -- watched, it stands (below, at its walk). To hunt it, keep it in the picture.)
            p.load(YK).push(3).emit("eq", f"jz {ya}_chq")
            p.emit("dup").push(511).emit("swap", "lt", "shl 1").push(1).emit("sub").push(53).emit("mul", "add")
            p.mark(f"{ya}_chq")
            p.load(YK).push(4).emit("eq", f"jz {ya}_chk")
            p.load(YST).push(512).emit("add").push(1023).emit("and").push(512).emit("sub", "abs").push(64).emit("lt", f"jz {ya}_chk")
            p.emit("drop").push(0)
            p.mark(f"{ya}_chk")
            p.load(YK).push(5).emit("eq", f"jz {ya}_chs")
            p.emit("drop").load(YST)
            p.mark(f"{ya}_chs")
        p.emit("dup").store(CHS)
        p.load(spec.CAM_YAW).emit("add").store(YBR)
        p.load(YST).load(CHS).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub", "abs").push(CH_TOL).emit("lt")
        seen()
        p.emit("and")                                      # (on its line, and seen)
        if CH_MOVE:
            # THE MOVE (TND_CH_MOVE). The whole set at striking distance round a low lens cost 864k to 1.09M clocks of the
            # frame's 864k (tndforge/out/chess6) and was six bodies telling at once. So the kinds take the move in turn:
            # every 256 frames it passes to the next of four pairs (a body's number and the fight's clock, two bits each:
            # thorn and Queen, sealed and King, the husk, the stilt). With the move a kind comes to its place and may tell;
            # without it, it holds off on its line, CH_HOLD out.
            frame_of(p).emit("shr 8").load(YK).emit("xor").push(3).emit("and", "push 0", "eq", "dup").store(CHS)
            p.emit("and")
        p.store(CHO)
        p.push(int(CH_STRIKE * ONE))
        if CH_MOVE:
            p.load(CHS).push(0).emit("eq").load(YK).push(0).emit("eq", "push 0", "eq", "and").push(int((CH_HOLD - CH_STRIKE) * ONE)).emit("mul", "add")
        p.load(YK).emit(f"jz {ya}_chth", f"jmp {ya}_chr")
        p.mark(f"{ya}_chth")                               # the thorn: CLEAR = its pixels x its depth squared, against what it shows alone
        p.push(int(PIDX)).load(YK).emit("add", "loadi", "dup", f"jz {ya}_chc")
        p.emit("dup").push(spec.OL_MAX).emit("swap", "lt").push(spec.VISX_BASE - spec.OL_MAX - spec.VIS_BASE).emit("mul", "add").push(spec.VIS_BASE - 1).emit("add", "loadi")
        ef(0)
        p.load(spec.CAM_X).emit("sub")
        sin_of(p, cell=spec.CAM_YAW)
        p.emit("mulq", "neg")
        ef(1)
        p.load(spec.CAM_Z).emit("sub")
        sin_of(p, 256, cell=spec.CAM_YAW)
        p.emit("mulq", "add", "maxi 0", "shr 10", "dup", "mul", "mul")
        p.push32(CH_CLEAR).emit("swap", "lt", "push 0", "eq")
        p.mark(f"{ya}_chc")                                # ( strike clear )
        p.load(CHO).emit("and", "dup").store(CHO)
        p.push(0).emit("eq").push(int((CH_HOLD - CH_STRIKE) * ONE)).emit("mul", "add")
        p.mark(f"{ya}_chr")
        p.store(YRAD)
        p.emit("ret")
        p.mark(f"{ya}_chg")
        p.load(CHO).load(YD2).push32(Y_REACH2).emit("lt", "and")
        af(YCD)
        p.push(0).emit("eq", "and")
        frame_of(p).emit("shr 2").load(YK).emit("add").push(7).emit("and", "push 0", "eq", "and", f"jz {ya}_nodo", f"jmp {ya}_cht")
        p.mark(f"{ya}_chd")
    af(YENG)
    p.emit(f"jz {ya}_try")
    af(YTM)
    p.push(1).emit("add", "dup")
    as_(YTM)
    p.push(150).emit("lt", f"jz {ya}_quit")
    seen()
    p.emit(f"jz {ya}_nodo")
    p.load(YD2).push32(Y_REACH2).emit("lt", f"jz {ya}_nodo")
    if TYRANT:      # (K6: THE ANCHOR NEEDS NO SIDE. At half the double's pace he circled to his side no faster than the
        # player's planted turn follows him -- in test_a_blow_in_their_tell_counters_with_a_silver_sting, R held, he
        # stood 1.15 units off, 5 of 1024 off the player's line, for 1,800 frames and never told. He comes on from where
        # he is: in reach and seen, he tells, dead ahead or not. The pursuer and the counterfighter are as the double.)
        p.load(YK).push(ENEMY[-1]["k"]).emit("eq").load(TYPH).push(1).emit("eq", "and", f"jz {ya}_tyw", f"jmp {ya}_tys")
        p.mark(f"{ya}_tyw")
    p.emit(f"call {L_YAW}")                                # (...and it has come round to its side: a sixteenth
    p.load(F["brg"]).push(512).emit("add").load(HEAD).emit("sub").push(512).emit("add").push(1023).emit("and")   # of a turn off his line)
    p.push(512).emit("sub", "abs").push(63).emit("swap", "lt", f"jz {ya}_nodo")
    if TYRANT:
        p.mark(f"{ya}_tys")
    if CHESS_MIND:
        p.mark(f"{ya}_cht")
    frame_of(p).push(13).emit("mul").load(YK).push(5).emit("mul", "add")
    if TYRANT:      # (K6: the Tyrant's cadence fell in step with the frame and the pursuer threw one string, 7 of 7 --
        # for him only, where the player stands stirs it: a sixteenth of a unit is a new choice)
        p.load(YK).push(ENEMY[-1]["k"]).emit("eq").load(PX).emit("shr 12", "mul", "add")
    p.emit("shr 2").push(3).emit("and")
    if J2:
        # J, THE CHOICE: the Tyrant with a row MAKES his string (the note above J_LEVEL).
        p.load(YK).push(ENEMY[-1]["k"]).emit("eq").load(JROW).emit("and", f"jz {ya}_jn")
        p.store(JI)                                            # (which choice this is: its low bit says mirror or complement)
        p.set(JK, 0).mark(f"{ya}_jl")                          # (JK: the lowest move not shown this floor; 7: none)
        p.load(JMASK).push(JBIT).load(JK).emit("add", "loadi", "and", f"jz {ya}_jf")
        p.addi(JK, 1).load(JK).push(7).emit("lt", f"jz {ya}_jf", f"jmp {ya}_jl")
        p.mark(f"{ya}_jf")
        p.load(JPK).emit("shr 25").push(15).emit("and", "mini 6").store(JM)      # (REFLECTION: his move of this moment)
        p.load(JI).push(1).emit("and")
        if GARDEN:                                 # (KNO, DAE: only what he has not shown; LIF, IMG: only his own)
            _gin(p, 2, 7)
            p.emit("or")
            _gin(p, 1, 8)
            p.emit("push 1", "xor", "and")
        p.load(JK).push(7).emit("lt", "and", f"jz {ya}_jm")
        p.load(JK).store(JM)                                   # (COMPLEMENT: what he has not shown)
        p.mark(f"{ya}_jm")
        p.push(JROW + 1).load(JM).emit("add", "loadi").store(JA)
        p.push(JROW + 8).load(JM).emit("add", "loadi").store(JS2)
        p.load(JMASK).push(JBIT).load(JS2).emit("add", "loadi", "and", "push 0", "eq", "push 1", "xor")
        if GARDEN:                                 # (WND, TER: always)
            _gin(p, 5, 9)
            p.emit("or")
        p.load(JK).push(7).emit("lt", "and", f"jz {ya}_je")
        p.load(JK).store(JS2)                                  # (it ends where he has not been this floor)
        p.mark(f"{ya}_je")
        p.push32(0xFFFFFFF).store(JW)
        p.load(JS2).load(JM).emit("eq", f"jz {ya}_js", f"jmp {ya}_jr")
        p.mark(f"{ya}_js")
        p.load(JW).emit("shl 4").load(JS2).emit("or").push32(0xFFFFFFF).emit("and").store(JW)
        p.mark(f"{ya}_jr")
        p.load(JW).emit("shl 4").load(JM).emit("or").push32(0xFFFFFFF).emit("and").store(JW)
        p.addi(JA, -1).load(JA).push(1).emit("lt", f"jz {ya}_jr")
        p.load(JW).emit(f"jmp {ya}_jd")
        p.mark(f"{ya}_jn")
    tp(5)
    p.emit("add", "loadi")
    if J2:
        p.mark(f"{ya}_jd")
    as_(YSP)
    aset(YACT, Y_TELL)
    aset(YTM, 0)
    p.emit("ret")
    p.mark(f"{ya}_quit")
    aset(YENG, 0)
    aset(YTM, 0)
    aset(YCD, 30)
    p.emit(f"jmp {ya}_nodo")
    p.mark(f"{ya}_try")
    af(YCD)
    p.emit(f"jz {ya}_rdy", f"jmp {ya}_nodo")
    p.mark(f"{ya}_rdy")
    if J2:
        # J, RESTRAINT: with a row, alone with him, and no swing of his begun for two seconds: no side is taken.
        p.load(YK).push(ENEMY[-1]["k"]).emit("eq").load(JROW).emit("and")
        p.load(INH_N).push(2).emit("lt")
        if GARDEN:                                 # (ATN: whoever else stands)
            _gin(p, 6)
            p.emit("or")
        p.emit("and").push(119).load(JPK).emit("shr 12").push(255).emit("and", "lt", "and")
        p.emit(f"jz {ya}_jgo", f"jmp {ya}_nodo")
        p.mark(f"{ya}_jgo")
    af(YSEEN)                                              # (VI-1: a side is TAKEN as before -- the waiting stand
    p.emit(f"jz {ya}_nodo")                                # behind the two who fight, hidden by them; they step up)
    if SURGE_ON:                                           # (VI-4: in a surge, any frame)
        p.load(SRG).emit(f"jz {ya}_rnd", f"jmp {ya}_mine")
        p.mark(f"{ya}_rnd")
    frame_of(p).emit("shr 2").load(YK).emit("add").push(7).emit("and", f"jz {ya}_mine", f"jmp {ya}_nodo")
    p.mark(f"{ya}_mine")
    p.load(YSD).load(YSC).emit("or").store(YST)
    p.push(1).load(YST).push(1).emit("and", f"jz {ya}_side")                    # (side 1 free; else side 2, if it is)
    p.emit("drop").load(YST).push(2).emit("and", f"jz {ya}_s2", f"jmp {ya}_nodo")
    p.mark(f"{ya}_s2")
    p.push(2)
    p.mark(f"{ya}_side")
    p.emit("dup")
    as_(YENG)
    p.load(YSC).emit("or").store(YSC)
    aset(YTM, 0)
    p.mark(f"{ya}_nodo")
    tp(3)                                                  # (his swing's second frame, in reach of it: slipped)
    p.emit(f"jz {ya}_close")
    af(YDZ)                                                # (dazed, it slips nothing)
    p.emit(f"jz {ya}_nd", f"jmp {ya}_close")
    p.mark(f"{ya}_nd")
    p.load(ANIM).push(2).emit("eq").load(AF).push(2).emit("eq", "and", f"jz {ya}_close")
    p.load(YD2).push32(int(2.4 ** 2 * ONE)).emit("lt", f"jz {ya}_close")
    frame_of(p).push(29).emit("mul").load(YK).push(11).emit("mul", "add", "shr 1").push(255).emit("and")
    tp(3)
    p.emit("lt", f"jz {ya}_close")
    aset(YACT, Y_DODGE)
    aset(YTM, 0)
    p.emit("ret")
    # ITS PLACE, about the way he faces (the lens is behind him): engaged, its side, in reach; waiting, its own
    # bearing in the arc; no room in the frame's store for it, out wide
    p.mark(f"{ya}_close")
    if CHESS_MIND:                                         # (a kind: to its place on its line -- YBR and YRAD are set)
        p.load(YK).push(len(ENEMY) - 1).emit("lt", f"jz {ya}_chw")
        p.emit(f"call {ya}_chl")
        if CHESS_SET:                                      # (the King, seen: it stands)
            p.load(YK).push(5).emit("eq")
            seen()
            p.emit("and", f"jz {ya}_at2")
            p.set(W["qx"], 0).set(W["qz"], 0).emit(f"jmp {ya}_walk")
        else:
            p.emit(f"jmp {ya}_at2")
        p.mark(f"{ya}_chw")
    af(YENG)
    p.emit("dup", f"jz {ya}_wait")
    p.push(200).emit("mul").push(300).emit("sub", "neg").push(int(Y_SIDE * ONE)).store(YRAD).emit(f"jmp {ya}_at")   # (1: +100, 2: -100)
    p.mark(f"{ya}_wait")
    p.emit("drop")
    af(YSEEN)
    p.load(YCF).push(TIER["horde"]["nf"])              # (P78: where it would wait, it is a far body)
    p.emit("add").push(spec.CM_FMAX - PLAYER_NF - 24 + 1).emit("lt", "or", f"jz {ya}_wide")
    if HARDER:
        # HARDER: THE WAYS THEY WAIT. The arc was one ring three units out, each body still at its bearing. Now a row
        # has its own ring and its own way along it (a triangle of the fight's frames about its bearing):
        #   the common (the sealed)  LOOMS: 2.3 out, still            the elite (the thorn)  PACES: 3.4 out, a tenth of a
        #   turn either way, four seconds across and back             the pawns (the husks)  SCUTTLE: 3.6 out, a
        #   twentieth of a turn either way, a second and a half       the double (J)  as he was
        _hw = {"horde": (3.6, 45, 90), "common": (2.3, 0, 0), "elite": (3.4, 110, 34), "double": (Y_ARC, 0, 0)}
        HW_T = cart.data(Table([w_ for e_ in ENEMY for w_ in (int(_hw[_ytier(e_)][0] * ONE), _hw[_ytier(e_)][1], _hw[_ytier(e_)][2])]), "harder_ways", borrow="auto")
        p.push(int(YOF)).load(YK).emit("add", "loadi")
        frame_of(p).push(int(HW_T) + 2).load(YK).push(3).emit("mul", "add", "loadi", "mul", "shr 4").load(YK).push(97).emit("mul", "add")
        p.push(511).emit("and").push(256).emit("sub", "abs").push(128).emit("sub")
        p.push(int(HW_T) + 1).load(YK).push(3).emit("mul", "add", "loadi", "mul", "shr 7")
        if FILM:
            p.load(OLDF).emit("push 0", "eq", "mul")
        p.emit("add").push(1023).emit("and")
        p.push(int(HW_T)).load(YK).push(3).emit("mul", "add", "loadi").store(YRAD).emit(f"jmp {ya}_at")
    else:
        p.push(int(YOF)).load(YK).emit("add", "loadi").push(int(Y_ARC * ONE)).store(YRAD).emit(f"jmp {ya}_at")
    p.mark(f"{ya}_wide")
    p.push(int(YOF) + len(ENEMY)).load(YK).emit("add", "loadi").push(int(Y_WIDE * ONE)).store(YRAD)
    p.mark(f"{ya}_at")
    p.load(HEAD).emit("add").store(YBR)
    if CHESS_MIND:
        p.mark(f"{ya}_at2")
    sin_of(p, cell=YBR)
    p.load(YRAD).emit("mulq").load(PX).emit("swap", "sub")
    ef(0)
    p.emit("sub").store(W["qx"])
    sin_of(p, 256, cell=YBR)
    p.load(YRAD).emit("mulq").load(PZ).emit("add")
    ef(1)
    p.emit("sub").store(W["qz"]).emit(f"jmp {ya}_walk")
    p.mark(f"{ya}_home")                                   # asleep: back to its mark
    aset(YENG, 0)
    p.push(int(YMK)).load(YK).emit("shl 1", "add", "dup", "loadi")
    ef(0)
    p.emit("sub").store(W["qx"]).push(1).emit("add", "loadi")
    ef(1)
    p.emit("sub").store(W["qz"])
    p.mark(f"{ya}_walk")
    p.load(W["qx"]).emit("dup", "mulq").load(W["qz"]).emit("dup", "mulq", "add")
    p.push(int(0.3 ** 2 * ONE)).emit("swap", "lt", f"jz {ya}_ret" if not EASE else f"jz {ya}_near")   # (0.09 < how far: not there yet)
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).store(YBR)
    for o_ in (0, 1):
        ef(o_)
        p.store(int(YP) + 2 + o_)
    tp(0)
    af(YHB)                                                # (hobbled: half its pace)
    p.emit(f"jz {ya}_p1")
    p.emit("shr 1")
    p.mark(f"{ya}_p1")
    p.store(YRAD)
    # P116 (the player: "DMC3 chessboard. we have all the peices. but here we have ways of movement"; asked,
    # each rank moves its own way -- the ways mine to propose, his to judge): THE TYRANT GLIDES -- no stride,
    # in his guard, and twice the pace more than four units off; THE UNDERLINGS (the elite, the common) come
    # like KNIGHTS -- three units off and more, half a second across his line at half as much again, half a
    # second at him; THE PAWNS LURCH -- a step and a drag, faster and slower by turns. (Not while the start
    # screen plays his stretch: it is played by the rules it was played under.)
    p.load(OLDF).emit(f"jz {ya}_gk", f"jmp {ya}_gs") if FILM else p.emit(f"jmp {ya}_gk")
    p.mark(f"{ya}_gk")
    p.load(YK).push(ENEMY[-1]["k"]).emit("eq", f"jz {ya}_gu")
    p.push32(int(16 * ONE)).load(YD2).emit("lt", f"jz {ya}_gt")
    p.load(YRAD).emit("shl 1").store(YRAD)
    p.mark(f"{ya}_gt")
    p.set(YGL, 1).emit(f"jmp {ya}_gs")
    p.mark(f"{ya}_gu")
    p.load(YK).push(2).emit("lt", f"jz {ya}_gp")
    p.push32(int(9 * ONE)).load(YD2).emit("lt", f"jz {ya}_gs")
    frame_of(p).emit("shr 5").load(YK).emit("add").push(1).emit("and", f"jz {ya}_gs")
    frame_of(p).emit("shr 6").push(1).emit("and").push(512).emit("mul").push(256).emit("sub")   # (+256 or -256)
    p.load(YBR).emit("add").push(1023).emit("and").store(YBR)
    p.load(YRAD).emit("dup", "shr 1", "add").store(YRAD).emit(f"jmp {ya}_gs")
    p.mark(f"{ya}_gp")
    frame_of(p).load(YK).push(7).emit("mul", "add").push(31).emit("and").push(12).emit("lt", f"jz {ya}_gd")
    p.load(YRAD).emit("dup", "shr 1", "add").store(YRAD).emit(f"jmp {ya}_gs")   # (the step: half as much again)
    p.mark(f"{ya}_gd")
    p.load(YRAD).push(int(0.6 * ONE)).emit("mulq").store(YRAD)                 # (the drag)
    p.mark(f"{ya}_gs")
    if GLASS_ON:                                           # (VI-1: waiting, awake -- unseen it hurries, seen it eases)
        p.load(GLOLD)
        if FILM:
            p.load(OLDF).emit("or")
        p.emit(f"jz {ya}_vg", f"jmp {ya}_vn")
        p.mark(f"{ya}_vg")
        af(YENG)
        p.emit(f"jz {ya}_vw", f"jmp {ya}_vn")
        p.mark(f"{ya}_vw")
        af(YAWK)
        p.emit(f"jz {ya}_vn")
        if SURGE_ON:                                       # (VI-4: in a surge they come; held, the pressure rises)
            p.load(SRG).emit(f"jz {ya}_ps")
            p.load(YRAD).push(int(SURGE_PACE * ONE)).emit("mulq").store(YRAD).emit(f"jmp {ya}_vn")
            p.mark(f"{ya}_ps")
            af(YGV)
            p.push(1).emit("swap", "lt", f"jz {ya}_pn")    # (1 < its place: at the edge or in the middle)
            p.addi(PRS, 1)
            p.mark(f"{ya}_pn")
        if WATCH_ON:                                       # (VI-2: where on his glass)
            if HARDER:                                     # (HARDER: a kind that paces or scuttles does not hold still in his sight)
                p.push(int(HW_T) + 1).load(YK).push(3).emit("mul", "add", "loadi")
                if FILM:
                    p.load(OLDF).emit("push 0", "eq", "mul")
                p.emit(f"jz {ya}_hw0", f"jmp {ya}_v1")
                p.mark(f"{ya}_hw0")
            af(YGV)
            p.push(3).emit("eq", f"jz {ya}_v2")
            p.set(YRAD, 0).emit(f"jmp {ya}_vn")            # (in the middle of his view: it holds)
            p.mark(f"{ya}_v2")
            af(YGV)
            p.push(2).emit("eq", f"jz {ya}_v1")
            # (at the edge it LURKS: still, half in his sight. First built slipping sideways out of the glass:
            # measured, the slipped ones lost their turn to engage and hurried back in -- tells 42 -> 26)
            p.set(YRAD, 0).emit(f"jmp {ya}_vn")
            p.mark(f"{ya}_v1")
        seen()
        p.emit(f"jz {ya}_vu")
        p.load(YRAD).push(int(GLASS_SEEN_PACE * ONE)).emit("mulq").store(YRAD).emit(f"jmp {ya}_vn")
        p.mark(f"{ya}_vu")
        p.load(YRAD).push(int(GLASS_UNSEEN_PACE * ONE)).emit("mulq").store(YRAD)
        p.mark(f"{ya}_vn")
    sin_of(p, cell=YBR)
    p.load(YRAD).emit("mulq")
    ef(0)
    p.emit("swap", "sub").store(YP)
    sin_of(p, 256, cell=YBR)
    p.load(YRAD).emit("mulq")
    ef(1)
    p.emit("add").store(int(YP) + 1)
    if EASE:
        if FILM:
            p.load(OLDF).emit(f"jz {ya}_ez", f"jmp {ya}_eo")
        p.emit(f"jmp {ya}_ez")
        # (there: what it wants is to stand; its speed runs down)
        p.mark(f"{ya}_near")
        if FILM:
            p.load(OLDF).emit(f"jz {ya}_nr", f"jmp {ya}_ret")
            p.mark(f"{ya}_nr")
        for o_ in (0, 1):
            ef(o_)
            p.emit("dup").store(int(YP) + o_).store(int(YP) + 2 + o_)
        ef(F_YAW)
        p.store(YBR)
        p.mark(f"{ya}_ez")
        _ec = int(0.3 * ONE)                               # (the last step, at most this a frame: a stale one is no speed)
        for o_ in (0, 1):
            ef(o_)
            ef(2 + o_)
            p.emit("sub", f"mini {_ec}", "neg", f"mini {_ec}", "neg", "dup")
            p.load(int(YP) + o_).load(int(YP) + 2 + o_).emit("sub", "swap", "sub").push(int(EASE_K * ONE)).emit("mulq", "add")
            p.load(int(YP) + 2 + o_).emit("add").store(int(YP) + o_)
        step_and_keep()
        p.load(YGL).emit(f"jz {ya}_eg")
        p.set(YGL, 0).emit("ret")
        p.mark(f"{ya}_eg")
        ef(0)                                              # its stride by the step it took
        ef(2)
        p.emit("sub", "abs")
        ef(1)
        ef(3)
        p.emit("sub", "abs", "add").push(int(0.8 * ONE)).emit("mulq").push(E_LEGS).emit("mul", "dup")
        p.push(ONE // 4).emit("swap", "lt", f"jz {ya}_es")                       # (a quarter-pose a frame and more: walking)
        ef(F_PH)
        p.emit("add")
        es(F_PH)
        p.emit(f"jmp {ya}_ef")
        p.mark(f"{ya}_es")
        p.emit("drop")                                     # (slower: to the next foot down, and there it stands)
        ef(F_PH)
        p.emit("shr 16").push(8).emit("add").push(15).emit("and", f"jz {ya}_ret")
        ef(F_PH)
        p.push(ONE // 2).emit("add")
        es(F_PH)
        p.mark(f"{ya}_ef")
        p.push(1)
        es(F_WALK)
        p.push32(int(EASE_FAR ** 2 * ONE)).load(YD2).emit("lt", f"jz {ya}_ret")  # (far from him: it faces its way)
        p.load(YBR)
        ef(F_YAW)
        p.emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub", "shr 2", f"mini {E_TURN}", "neg", f"mini {E_TURN}", "neg")
        ef(F_YAW)
        p.emit("add").push(1023).emit("and")
        es(F_YAW)
        p.push(2)
        es(F_WALK)
        p.emit("ret")
        p.mark(f"{ya}_eo")
    step_and_keep()
    p.load(YGL).emit(f"jz {ya}_gw")
    p.set(YGL, 0).emit("ret")
    p.mark(f"{ya}_gw")
    ef(F_PH)
    p.load(YRAD).push(E_LEGS).emit("mul", "add")
    es(F_PH)
    p.push(1)
    es(F_WALK)
    p.mark(f"{ya}_ret")
    p.emit("ret")
    # TELLING: it blinks, and closes; then the string
    p.mark(f"{ya}_tell")
    af(YTM)
    p.push(1).emit("add", "dup").store(YTT)
    as_(YTM)
    p.load(YTT)
    tp(1)
    _by_rank()
    af(YDZ)                                                # (dazed, its tell is twice as long)
    p.emit(f"jz {ya}_t1")
    p.emit("shl 1")
    p.mark(f"{ya}_t1")
    # P109: THE TELL IS YELLOW, AND QUICKENS. r, its frames still to go: lit while r's bit is -- eight on,
    # eight off while 16 or more are left, four and four from 8, two and two at the last (bit 8, 4, 2)
    p.emit("over", "over", "swap", "sub", "dup").push(7).emit("swap", "lt", "shl 1").push(2).emit("add")
    p.emit("over").push(15).emit("swap", "lt", "shl 2", "add", "and", f"jz {ya}_tu")
    p.push32(TELL_WORD)                                # (P115: lit, the word its flags take)
    as_(YTEL)
    p.mark(f"{ya}_tu")
    p.emit("lt", f"jz {ya}_go", f"jmp {ya}_close")
    p.mark(f"{ya}_go")
    aset(YACT, Y_BLOW)
    aset(YTM, 0)
    aset(YHIT, 0)
    p.emit("ret")
    # A BLOW of its string
    p.mark(f"{ya}_blow")
    af(YTM)
    p.push(1).emit("add", "dup").store(YTT)
    as_(YTM)
    af(YSP)
    p.push(15).emit("and").store(YMV)
    af(YHIT)
    p.emit(f"jz {ya}_h0", f"jmp {ya}_adv")
    p.mark(f"{ya}_h0")
    p.load(YTT)
    row(PMT, YMV, "start")
    p.emit("lt", f"jz {ya}_h1", f"jmp {ya}_adv")
    p.mark(f"{ya}_h1")
    p.load(YTT)
    row(PMT, YMV, "endact")
    p.emit("lt", f"jz {ya}_adv")
    if FIT:
        p.load(YD2).push(int(YR2)).load(YMV).emit("add", "loadi")
        fit_val(fit_row(p, YK), "reach").emit("mulq", "lt", f"jz {ya}_adv")
    else:
        p.load(YD2).push(int(YR2)).load(YMV).emit("add", "loadi", "lt", f"jz {ya}_adv")
    p.emit(f"call {L_YAW}")
    p.load(F["brg"])
    ef(F_YAW)
    p.emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub", "abs")
    p.push(128).emit("lt", f"jz {ya}_adv")                 # (he is before it, an eighth of a turn either side)
    # P109: IN HIS UNTOUCHABLE FRAMES (a dodge's, a flip's, a roll's, or a jump's first) THE BLOW IS SLIPPED
    # -- and spent: it does not land on him as they end
    p.load(F["dead"]).emit(f"jz {ya}_ok", f"jmp {ya}_adv")
    p.mark(f"{ya}_ok")
    p.load(F["evf"]).load(IFR).emit("or", f"jz {ya}_hh")
    aset(YHIT, 1)
    p.emit(f"jmp {ya}_adv")
    p.mark(f"{ya}_hh")
    p.push(int(0.9 * ONE)).load(F["py"]).emit("lt", f"jz {ya}_dn3", f"jmp {ya}_adv")
    p.mark(f"{ya}_dn3")
    p.load(YPK).push(3).emit("eq", f"jz {ya}_see", f"jmp {ya}_adv")               # (down, and getting up: not struck)
    p.mark(f"{ya}_see")
    seen()                                                 # (nor by what the frame did not draw -- VI-1: show)
    p.emit(f"jz {ya}_adv")
    p.mark(f"{ya}_land")
    aset(YHIT, 1)
    p.push(int(YDM)).load(YMV).emit("add", "loadi")
    tp(4)
    p.emit("mulq").store(W["dmg"])
    if SETTINGS:                                           # (SETTINGS: NO DAMAGE, the dev's -- the blow lands, takes nothing)
        p.load(SETW).emit("shr 13").push(1).emit("and").push(0).emit("eq").load(W["dmg"]).emit("mul").store(W["dmg"])
    p.load(PHP).load(W["dmg"]).emit("sub").store(PHP)
    # (P94: and it costs him the meter, as a demon's does: 45% kept, the combo and the last five gone)
    p.load(SY["pts"]).push(int(round(0.45 * ONE))).emit("mulq").store(SY["pts"])
    for i_ in range(3):                                    # (P126: each stance keeps 70%)
        if HARDER_KEEP:
            p.load(int(MPT) + i_).push(int(0.7 * ONE)).load(int(MRK) + i_).push(3).emit("sub", "maxi 0").push(int(0.05 * ONE)).emit("mul", "sub", "mulq").store(int(MPT) + i_)
            continue
        p.load(int(MPT) + i_).push(int(0.7 * ONE)).emit("mulq").store(int(MPT) + i_)
    p.set(SY["combo"], 0).set(YLST, 0)
    for i_ in range(5):
        p.set(int(S_REC) + i_, 255)
    if HITSTAMP and HUDPL:                                 # (HITSTAMP: his rank's letter shakes at the loss)
        hx_ = p.label("hitstamp")
        p.load(OLDF).emit(f"jz {hx_}_nf", f"jmp {hx_}")
        p.mark(f"{hx_}_nf")
        p.set(RSH, 16)
        p.mark(hx_)
    # P73 ("we have to make things feel epic and like damage is being done ... give weight to the hits and
    # reactions"): A BLOW OF THEIRS HAS THE MOVE'S WEIGHT ON HIM. The world stops for the move's own hitstop
    # (fourteen frames at most) and the lens shakes by it; he is SENT the way it faces by the move's own knock
    # (a jab an eighth of a unit, the haymaker a unit and a half); the burst and the blow's sound at his chest;
    # and by the move he is struck HIGH (the chin taken back), struck LOW (folded over it) -- sixteen frames
    # that are not his -- or TAKEN OFF HIS FEET: the haymaker puts him on his back, and he is a second getting
    # up (nothing lands on him meanwhile). An uppercut lifts him.
    p.push(int(YPR)).load(YMV).emit("add", "loadi").store(YPK).set(YPT, 0)
    row(PMT, YMV, "stop")
    p.emit(f"mini {Y_STOP_MOST}", "dup").store(F["stop"]).store(F["shake"])
    p.push(Y_HS).load(YPK).push(3).emit("eq", f"jz {ya}_hs")
    p.emit("drop").push(Y_DOWN_HS)
    p.mark(f"{ya}_hs")
    p.store(F["hs"])
    ef(F_YAW)
    p.store(YBR)
    sin_of(p, cell=YBR)
    row(PMT, YMV, "knock")
    p.emit("mulq").load(F["vx"]).emit("swap", "sub").store(F["vx"])
    sin_of(p, 256, cell=YBR)
    row(PMT, YMV, "knock")
    p.emit("mulq").load(F["vz"]).emit("add").store(F["vz"])
    p.push(4).load(YMV).emit("lt", f"jz {ya}_nl")                                 # (4 < the move: an uppercut)
    p.load(F["py"]).emit(f"jz {ya}_lf", f"jmp {ya}_nl")
    p.mark(f"{ya}_lf")
    p.set(F["py"], 1).set(F["pvy"], int(0.09 * ONE))
    p.mark(f"{ya}_nl")
    p.load(PX).store(int(SPK)).load(F["py"]).push(int(1.15 * ONE)).emit("add").store(int(SPK) + 1).load(PZ).store(int(SPK) + 2)
    p.set(int(SPK) + 3, SPARK_FOR).set(SPKM, HOT_M)
    p.set(SFX_T, 0).load(YPK).push(1).emit("eq").store(SFX_H)
    p.set(ANIM, 3).set(F["buf"], 0)
    p.push(0).load(PHP).emit("lt", f"jz {ya}_dn", f"jmp {ya}_adv")
    p.mark(f"{ya}_dn")
    p.set(F["dead"], 1).set(ANIM, 4).set(F["hs"], 0).set(YPK, 0)
    p.mark(f"{ya}_adv")
    p.load(YTT)
    row(PMT, YMV, "total")
    p.emit("lt", f"jz {ya}_nxt", "ret")
    p.mark(f"{ya}_nxt")
    af(YSP)
    p.emit("shr 4", "dup")
    as_(YSP)
    p.push(15).emit("and").push(15).emit("eq", f"jz {ya}_more")                 # (the string's end: its side is given up)
    aset(YACT, Y_FREE)
    aset(YENG, 0)
    aset(YTM, 0)
    tp(2)
    _by_rank()
    as_(YCD)
    p.emit("ret")
    p.mark(f"{ya}_more")
    aset(YTM, 0)
    aset(YHIT, 0)
    p.emit("ret")
    # A DODGE: away from him
    p.mark(f"{ya}_dodge")
    af(YTM)
    p.push(1).emit("add", "dup").store(YTT)
    as_(YTM)
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).store(YBR)
    for o_ in (0, 1):
        ef(o_)
        p.store(int(YP) + 2 + o_)
    sin_of(p, cell=YBR)
    p.push(Y_DODGE_V).emit("mulq")
    ef(0)
    p.emit("add").store(YP)
    sin_of(p, 256, cell=YBR)
    p.push(Y_DODGE_V).emit("mulq")
    ef(1)
    p.emit("swap", "sub").store(int(YP) + 1)
    step_and_keep()
    p.load(YTT).push(Y_DODGE_F).emit("lt", f"jz {ya}_de", "ret")
    p.mark(f"{ya}_de")
    aset(YACT, Y_FREE)
    aset(YTM, 0)
    aset(YCD, 14)
    p.emit("ret")
    p.mark(f"{ya}_over")

def yard_ai(e_):
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB).push(int(YTP) + YTPW * Y_TIERS.index(_ytier(e_))).store(YTB)
    p.emit(f"call {L_YAI}")

FLOWK = int(_above("flow_tell_pose", [0] * 6)) if PALACE and EPOSE and os.environ.get("TND_FLOW") == "1" else None      # (TND_FLOW=1; the last six cells above the mirror)


def yard_pose_emit():
    """P73: ( -- pose | -1 ) what the fight has a body doing, as a pose of its own bank (YK which body, YAB its
            record, YCBP its size's row of clips): DOWN (the fall, a pose a frame; lying; then up, a pose two frames,
            over its last 24), STRUCK (out to the clip's worst in three frames and held there while it is held; back
            over the last four), in a BLOW (the move's clip, by the blow's frame), SLIPPING; else -1: its guard, its walk"""
    yp = L_YPOSE

    def cb(i_):
        p.load(YCBP)
        if i_:
            p.push(i_).emit("add")
        p.emit("loadi")
    p.emit(f"jmp {yp}_over")
    p.mark(yp)
    p.load(YAB).push(5).emit("add", "loadi").push(2).emit("eq", f"jz {yp}_up")
    p.load(YAB).push(12).emit("add", "loadi").store(YTT)                           # (how long it has been down)
    def cbk(cols_, of_):
        """push where the clip named by this body's `of_` begins in its size's bank"""
        p.load(YCBP).push(int(cols_)).push(int(of_)).load(YK).emit("add", "loadi", "add", "loadi", "add", "loadi")
    p.load(YTT).push(DOWN_FOR - 24).emit("lt", f"jz {yp}_get")
    # P98: struck where it lies (its fall done), six poses of what that does to it
    p.push(int(YJOLT)).load(YK).emit("add", "loadi", f"jz {yp}_nj")
    p.push(int(YJOLT)).load(YK).emit("add", "loadi").push(1).emit("sub").push(int(YJOLT)).load(YK).emit("add", "storei")
    p.load(YTT).push(int(YF0)).load(YK).emit("add", "loadi", "sub").push(NPOSE["down"]).emit("lt", f"jz {yp}_dj", f"jmp {yp}_nj")
    p.mark(f"{yp}_dj")
    p.push(5).push(int(YJOLT)).load(YK).emit("add", "loadi", "sub")
    cbk(YJOLTC, YFALL)
    p.emit("add", "ret")
    p.mark(f"{yp}_nj")
    p.load(YTT).push(int(YF0)).load(YK).emit("add", "loadi", "sub", "maxi 0", f"mini {NPOSE['down'] - 1}")
    cbk(YFALLC, YFALL)
    p.emit("add", "ret")
    p.mark(f"{yp}_get")
    p.load(YTT).push(DOWN_FOR - 24).emit("sub", "shr 1", f"mini {NPOSE['getup'] - 1}")
    cbk(YRISEC, YFALL)
    p.emit("add", "ret")
    p.mark(f"{yp}_up")
    p.load(YAB).push(7).emit("add", "loadi", "dup").store(YTT).emit(f"jz {yp}_free")      # (held)
    p.push(4).load(YTT).emit("lt", f"jz {yp}_out")                                 # (4 < what is left: going out, held)
    p.push(int(YR0)).load(YK).emit("add", "loadi").load(YTT).emit("sub", "maxi 0", "mini 3", f"jmp {yp}_k")
    p.mark(f"{yp}_out")
    p.push(8).load(YTT).emit("sub")
    p.mark(f"{yp}_k")
    cbk(YHURTC, YRK)
    p.emit("add", "ret")
    p.mark(f"{yp}_free")
    p.push(int(YACT)).load(YK).emit("add", "loadi").store(YTT)
    p.load(YTT).push(Y_BLOW).emit("eq", f"jz {yp}_nb")
    if EPOSE:
        # G1: the blow's pose -- from its wind-up, held at its contact, its recovery caught up
        EPM, EPT, EPK, EPU = (cart.var("epose_" + k_) for k_ in ("mv", "t", "peak", "u"))
        EPW = cart.data(Table([int(r_[MR["start"]]) * 2 // 3 for r_ in _pm]), "epose_wind", borrow="auto")
        p.push(int(YSP)).load(YK).emit("add", "loadi").push(15).emit("and").store(EPM)
        p.push(int(YTM)).load(YK).emit("add", "loadi").store(EPT)
        p.load(EPT)
        row(PMT, EPM, "start")
        p.emit("lt", f"jz {yp}_ea")
        if FLOWK is not None:
            # FLOW (the player, 2026-12-13: "work on fluidity of everything"). Observed on his tape of turn2
            # (swarm/bodies/flow_read.py): a tell cut short left the body at its clip's first poses and the blow began
            # at the wind-up's -- the husks went from pose 1 to pose 13 in a frame 51 times in 15 minutes, half their
            # height. THE BLOW COMES UP FROM WHERE THE TELL LEFT IT, two poses a frame, to the wind-up's pose, and
            # is held there as it was. (The demons: not J, the seventh. Not under the title's film.)
            p.load(YK).push(6).emit("lt")
            if FILM:
                p.load(OLDF).emit("push 0", "eq", "and")
            p.emit(f"jz {yp}_fo")
            p.push(FLOWK).load(YK).emit("add", "loadi").load(EPT).emit("shl 1", "add").store(EPK)      # (two poses a frame: three was a fifth of a husk's height a frame, measured)
            p.push(int(EPW)).load(EPM).emit("add", "loadi").load(EPK).emit("lt", f"jz {yp}_fa")
            p.push(int(EPW)).load(EPM).emit("add", "loadi").store(EPK)
            p.mark(f"{yp}_fa")
            p.load(EPT).load(EPK).emit("lt", f"jz {yp}_ek")
            p.load(EPK).store(EPT)
            p.emit(f"jmp {yp}_ek")
            p.mark(f"{yp}_fo")
        p.load(EPT).push(int(EPW)).load(EPM).emit("add", "loadi", "lt", f"jz {yp}_ek")   # (before its wind-up's pose: that)
        p.push(int(EPW)).load(EPM).emit("add", "loadi").store(EPT)
        p.emit(f"jmp {yp}_ek")
        p.mark(f"{yp}_ea")
        if FLOWK is not None:                                  # (its wind-up done: the next of its string begins from nothing)
            p.load(YK).push(6).emit("lt", f"jz {yp}_fz")
            p.push(0).push(FLOWK).load(YK).emit("add", "storei")
            p.mark(f"{yp}_fz")
        row(PMT, EPM, "endact")
        p.push(1).emit("sub").store(EPK)                                             # (its last live frame)
        p.load(EPT).load(EPK).emit("sub").push(1 + EPOSE_HOLD).emit("sub", "shl 1", "maxi 0").load(EPK).emit("add").store(EPU)
        p.load(EPU).load(EPT).emit("lt", f"jz {yp}_ek")
        p.load(EPU).store(EPT)
        p.mark(f"{yp}_ek")
        p.load(YCBP).load(EPM).emit("add", "loadi").load(EPT).emit("add", "ret")
    else:
        p.load(YCBP).push(int(YSP)).load(YK).emit("add", "loadi").push(15).emit("and", "add", "loadi")
        p.push(int(YTM)).load(YK).emit("add", "loadi", "add", "ret")
    p.mark(f"{yp}_nb")
    if EPOSE:
        # G1: the tell's pose -- into the wind-up of the move it is about to throw, a pose two frames
        p.load(YTT).push(Y_TELL).emit("eq", f"jz {yp}_nt")
        p.push(int(YSP)).load(YK).emit("add", "loadi").push(15).emit("and").store(EPM)
        p.push(int(YTM)).load(YK).emit("add", "loadi", "shr 1").store(EPT)
        p.push(int(EPW)).load(EPM).emit("add", "loadi").load(EPT).emit("lt", f"jz {yp}_tk")
        p.push(int(EPW)).load(EPM).emit("add", "loadi").store(EPT)
        p.mark(f"{yp}_tk")
        if FLOWK is not None:                                  # (where its tell has it: the blow begins from there)
            p.load(YK).push(6).emit("lt", f"jz {yp}_ft")
            p.load(EPT).push(FLOWK).load(YK).emit("add", "storei")
            p.mark(f"{yp}_ft")
        p.load(YCBP).load(EPM).emit("add", "loadi").load(EPT).emit("add", "ret")
        p.mark(f"{yp}_nt")
    p.load(YTT).push(Y_DODGE).emit("eq", f"jz {yp}_no")
    cb(Y_DODGE_MV)
    p.push(int(YTM)).load(YK).emit("add", "loadi", "add", "ret")
    p.mark(f"{yp}_no")
    p.push(-1).emit("ret")
    p.mark(f"{yp}_over")

def _form_off(e_, B_):
    """( pose -- [how far its bank is from the first form's] pose ): THE DEVIL's form, for a pose of the kit while it is sealed"""
    if "form" not in B_ or not DEVIL:
        return
    if FIT:
        # FIT: THE DEVIL DOES NOT FLINCH (the canon: "Every injury is retained"; "He is not incapable of pain. He is
        # incapable of releasing it"; and the fault: its reactions were the sealed's, a man standing up in its place).
        # Struck -- the hurts and the shots, not the falls -- it is drawn in its stance; put down, it falls as the
        # sealed it was.
        cb_ = e_["T"]["cb"]; a0_, a1_ = cb_["hurt_hi"], cb_["down"]; b0_, b1_ = cb_["hurt_hook"], cb_["jolt_back"]
        assert a0_ < a1_ and b0_ < b1_
        p.store(FIT_P)
        p.push(a0_ - 1).load(FIT_P).emit("lt").load(FIT_P).push(a1_).emit("lt", "and")
        p.push(b0_ - 1).load(FIT_P).emit("lt").load(FIT_P).push(b1_).emit("lt", "and", "or")
        p.push(DEVIL_AT - 1).load(DVL + e_["k"]).emit("lt", "and", "push 0", "eq").load(FIT_P).emit("mul")
    ft_ = p.label("formturn")
    if DEVIL_TURN and B_["form"].get("turn"):      # (THE PASSAGE: whatever it does, it is drawn becoming)
        p.load(DVL + e_["k"]).emit("shr 8", f"jz {ft_}")
        p.emit("drop").push(B_["form"]["bank"] - B_["bank"])
        p.push(B_["form"]["n"] + B_["form"]["turn"]).load(DVL + e_["k"]).emit("shr 8", f"mini {B_['form']['turn']}", "sub", f"jmp {ft_}_e")   # (a shorter passage waits on its first pose)
        p.mark(ft_)
    p.emit("dup").push(B_["form"]["n"]).emit("lt").push(DEVIL_AT - 1).load(DVL + e_["k"]).emit("lt", "and")
    p.push(B_["form"]["bank"] - B_["bank"]).emit("mul", "swap")
    p.mark(f"{ft_}_e")


def yard_pose(e_):
    """( its guard's or its walk's pose -- its pose )"""
    yq = p.label("ypq")
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB).push(int(YCB) + YCBW * Y_TIERS.index(_ytier(e_))).store(YCBP)
    p.emit(f"call {L_YPOSE}", "dup").push(0).emit("lt", f"jz {yq}")                # (it < 0: as it was)
    p.emit("drop", f"jmp {yq}_d")
    p.mark(yq)
    p.emit("swap", "drop")
    p.mark(f"{yq}_d")
assert NPOSE["hurt_hi"] == NPOSE["hurt_lo"] == 8 and base["hurt_lo"] == base["hurt_hi"] + 8
yard_ai_emit()
yard_pose_emit()
# P94 (the player: "the goal lf the game is to keep a high combat rank, and like DMC you have to be stylish
# and not stick with one way of dealing with enemies. think like in bJJ you are thinking ok, from here what
# is my next move" -- and of his three styles: "they are supposed to feel like they can be interchangable
# in importance"). THE GAME HAS THAT METER (P5: combat.Style -- a landed blow pays its move's style x the
# VARIETY of it, 1, 0.6, 0.4, 0.25 as it recurs in the last five, x the combo; a blow taken keeps 45%; it
# cools when nothing lands; D to SSS) AND IN THE YARD NOTHING PAID IT: on his tapes it never moved.
# Here it is paid, and what recurs is not the MOVE but the WAY:
#   a fist's      its style (tank, boxer), the part it met (head, body, legs), the move
#   the run's     the dive, the slide, the handspring, the slam, the lance -- each its own
#   the gun's     its style, the part, charged or not, fired from the air or not
# -- so the same hook is three ways by where it lands and two by where he stands, and a magazine into one
# body's middle is one. And THE LINK: a blow from another STYLE than the last paid one's pays half as much
# again -- "from here, what is my next move".
def yard_pay_emit(g_):
    yp = "ypay_rt"
    g_.emit(f"jmp {yp}_over")                  # (a routine: the frame goes round it)
    g_.mark(L_YPAY)
    g_.set(SY["cnt"], 0)
    for i_ in range(5):
        g_.load(int(S_REC) + i_).load(YWAY).emit("eq").load(SY["cnt"]).emit("add").store(SY["cnt"])
    # THE SAME WAY AGAIN PAYS LESS, AND THEN NOTHING: 1, 0.6, 0.2 -- and a way already three times in his
    # last five pays nothing and holds nothing up: no points, no combo, and the meter goes on cooling as if
    # nothing had landed (it is remembered, so it stays spent until he has done other things). The
    # archive's floor was a quarter, with the combo a half: MEASURED on his 47 minutes of P83, one way --
    # 116 rounds of the run's into a body's middle, of 131 blows -- took that meter to SSS.
    g_.set(YRF, 0)
    g_.load(SY["cnt"]).push(3).emit("lt", f"jz {yp}_r0")
    g_.push(int(S_MULTY)).load(SY["cnt"]).emit("add", "loadi").store(YRF)           # (20, 12, 4 of 20)
    g_.mark(f"{yp}_r0")
    # P112 (the player: "jab spams and gun spams should be valued based on dealing out damage at a rhythm
    # without missing or not landing a hit" -- and, asked what a rhythm is: his own steady tempo). A JAB
    # (any stance, any part) or A ROUND (any stance, charged or not) that lands in TEMPO -- the same kind as
    # the last, its gap from the last within a fifth and four frames of the gap before (the world's frames:
    # a hitstop is not his), and inside a second and a half -- adds one to the run; else a run begins. One
    # that misses (below) ends it. Paid 4 of 20 for each in the run, to 24 at the sixth: the spent rule's
    # pay, or the run's, whichever is more.
    g_.load(YWAY).push(0x1000).emit("and", f"jz {yp}_rj")
    g_.push(2).emit(f"jmp {yp}_rk")
    g_.mark(f"{yp}_rj")
    g_.load(YWAY).push(15).emit("and", f"jz {yp}_rjj", f"jmp {yp}_rd")
    g_.mark(f"{yp}_rjj")
    g_.push(1)
    g_.mark(f"{yp}_rk")
    g_.store(RHX)
    g_.load(RHC).load(RHT).emit("sub").store(RHD)
    g_.load(RHX).load(RHK).emit("eq", f"jz {yp}_rn")
    g_.load(RHN).emit(f"jz {yp}_rn")
    g_.push(90).load(RHD).emit("lt", f"jz {yp}_r1", f"jmp {yp}_rn")              # (90 < the gap: too long)
    g_.mark(f"{yp}_r1")
    g_.load(RHN).push(1).emit("eq", f"jz {yp}_rt", f"jmp {yp}_rm")               # (the second sets the tempo)
    g_.mark(f"{yp}_rt")
    g_.load(RHD).load(RHG).emit("sub", "abs").load(RHG).push(int(ONE // 5)).emit("mulq").push(4).emit("add")
    g_.emit("swap", "lt", f"jz {yp}_rm", f"jmp {yp}_rn")                         # (out of tempo: a fifth and 4 < it)
    g_.mark(f"{yp}_rm")
    g_.addi(RHN, 1).emit(f"jmp {yp}_rs")
    g_.mark(f"{yp}_rn")
    g_.set(RHN, 1)
    g_.mark(f"{yp}_rs")
    g_.load(RHX).store(RHK).load(RHD).store(RHG).load(RHC).store(RHT)
    g_.load(RHN).emit("mini 6", "shl 2", "dup").load(YRF).emit("lt", f"jz {yp}_ru")
    g_.emit("drop", f"jmp {yp}_rd")
    g_.mark(f"{yp}_ru")
    g_.store(YRF)
    g_.mark(f"{yp}_rd")
    g_.load(YRF).emit(f"jz {yp}_spent")
    g_.load(YRF)
    g_.load(YSV).emit("mul")
    g_.load(SY["combo"]).emit("mini 20").push(20).emit("add", "mul").push(int(round(ONE / 25))).emit("mulq")   # (x16/400)
    g_.store(YPV)
    # (the style a way is of: tank, run, boxer -- and TARGETING is the tank's own: R held is no change of style)
    g_.load(YWAY).emit("shr 8").push(3).emit("and", "dup").push(SQ_TARGET).emit("eq").push(SQ_TARGET).emit("mul", "sub")
    g_.push(1).emit("add").store(YPS)
    g_.load(YPS).load(YLST).emit("eq", f"jz {yp}_lk", f"jmp {yp}_add")
    g_.mark(f"{yp}_lk")
    g_.load(YLST).emit(f"jz {yp}_set")                                             # (the first: nothing to link from)
    g_.load(YPV).emit("dup", "shr 1", "add").store(YPV)
    g_.mark(f"{yp}_set")
    g_.load(YPS).store(YLST)
    g_.mark(f"{yp}_add")
    g_.load(SY["pts"]).load(YPV).emit("add").store(SY["pts"])
    if BEST:                                   # (what this floor has paid: the film is the floor that paid most)
        g_.load(BGA).load(YPV).emit("add").store(BGA)
    g_.push(int(MPT) - 1).load(YPS).emit("add", "dup", "loadi").load(YPV).emit("add", f"mini {M_CAP}", "swap", "storei")
    g_.addi(SY["combo"], 1).set(SY["idle"], 0)
    g_.emit(f"jmp {yp}_rec")
    g_.mark(f"{yp}_spent")
    g_.set(YPV, 0)
    g_.mark(f"{yp}_rec")
    if HUDPL:                                  # (P128: the way's line, queued for the feed: its kind, his stance,
        #                                         its ink -- 0 paid, 1 spent, 2 from the critical stance)
        g_.load(YWAY).emit("shr 8").push(3).emit("and", "dup").push(SQ_TARGET).emit("eq").push(SQ_TARGET).emit("mul", "sub").store(YRF)
        g_.load(YPV).emit(f"jz {yp}_cs")
        g_.load(YRF).push(1).emit("add").load(CRITM).emit("eq").push(2).emit("mul", f"jmp {yp}_ci")
        g_.mark(f"{yp}_cs")
        g_.push(1)
        g_.mark(f"{yp}_ci")
        if _hp.HUDSTYLE:                       # (HUDSTYLE: the line has no stance's mark: ink * CELL_N + kind)
            g_.push(_hp.CELL_N).emit("mul")
        else:
            g_.push(3).emit("mul").load(YRF).emit("add").push(_hp.CELL_N).emit("mul")
        g_.load(YWAY).emit("dup").push(0x1000).emit("and", f"jz {yp}_cf")
        g_.push(3).emit("and").push(16).emit("add", f"jmp {yp}_ck")                   # (a round: 16 + its kind)
        g_.mark(f"{yp}_cf")
        if KIN_WORDS:                          # (K1: the boxer's fist in the air is a KICK)
            g_.emit("dup").push(0x4000).emit("and", f"jz {yp}_cg")
            g_.emit("drop").push(20).emit(f"jmp {yp}_ck")
            g_.mark(f"{yp}_cg")
        if KIN_FLY:                            # (K3: a body met by a wall or by another: CRASH)
            g_.emit("dup").push(0x8000).emit("and", f"jz {yp}_ch")
            g_.emit("drop").push(21).emit(f"jmp {yp}_ck")
            g_.mark(f"{yp}_ch")
        g_.push(15).emit("and")
        g_.mark(f"{yp}_ck")
        g_.emit("add").push(int(CSQ)).load(CSH).push(_hp.COL_N - 1).emit("and", "add", "storei")
        g_.addi(CSH, 1)
    g_.load(YWAY).push(int(S_REC)).load(SY["rp"]).emit("add", "storei")
    g_.addi(SY["rp"], 1)
    g_.load(SY["rp"]).push(5).emit("eq", f"jz {yp}_r")
    g_.set(SY["rp"], 0)
    g_.mark(f"{yp}_r")
    g_.emit("ret")
    # THE WAY OF A FIST, or of the run's body, on a body (HITZ: the part it met): then paid
    # -- ONE BLOW, ONE WAY: a blow that strikes three bodies (P83) is paid for each as it was for the first,
    # and remembered once (it is one move he made, not three)
    g_.mark(L_YWF)
    g_.load(YCON).emit("dup").push(1).emit("sub", "and", f"jz {yp}_w1")
    g_.load(YPB).emit(f"jz {yp}_w0")                                              # (a spent way's: nothing)
    g_.load(SY["pts"]).load(YPB).emit("add").store(SY["pts"])
    g_.push(int(MPT) - 1).load(YLST).emit("add", "dup", "loadi").load(YPB).emit("add", f"mini {M_CAP}", "swap", "storei")
    g_.addi(SY["combo"], 1).set(SY["idle"], 0)
    g_.mark(f"{yp}_w0")
    g_.emit("ret")
    g_.mark(f"{yp}_w1")
    g_.load(PARK_SPQ).emit(f"jz {yp}_wf")
    g_.load(YBX).emit(f"jz {yp}_wb")
    g_.load(YBX).push(BURST_SLAM).emit("eq").push(11).emit("add", f"jmp {yp}_wk")          # (11 the handspring, 12 the slam)
    g_.mark(f"{yp}_wb")
    g_.load(ANIM).push(7).emit("eq", f"jz {yp}_wd")
    g_.load(YLSL).emit("mini 1").push(3).emit("mul").push(10).emit("add", f"jmp {yp}_wk")   # (10 the slide, 13 the lance's)
    g_.mark(f"{yp}_wd")
    g_.push(9)                                                                             # (the dive)
    g_.mark(f"{yp}_wk")
    g_.emit("dup").push(9).emit("sub").push(int(YSVT)).emit("add", "loadi").store(YSV)
    g_.push(0x100).emit("or").store(YWAY).emit(f"jmp {yp}_wt")
    g_.mark(f"{yp}_wf")
    g_.load(F["sty"]).emit("shl 8").load(HITZ).emit("shl 4", "or").load(F["mv"]).emit("or")
    if KIN_WORDS:                              # (K1: ...a way of its own, as a round from the air is)
        g_.load(F["sty"]).push(2).emit("eq").push(0).load(F["py"]).emit("lt", "and", f"jz {yp}_wa")
        g_.push(0x4000).emit("or")
        g_.mark(f"{yp}_wa")
    g_.store(YWAY)
    g_.push(int(PMT)).load(F["mv"]).push(NMR).emit("mul", "add").push(MR["style"]).emit("add", "loadi").store(YSV)
    g_.mark(f"{yp}_wt")
    g_.emit(f"call {L_YPAY}")
    g_.load(YPV).store(YPB)
    g_.emit("ret")
    # THE WAY OF A ROUND on a body: his style, the part, charged or not (YCH), from the air or not; 12, charged 40
    g_.mark(L_YWR)
    g_.load(F["sty"]).emit("shl 8").load(HITZ).emit("shl 4", "or").load(YCH).emit("or")
    g_.load(F["py"]).emit(f"jz {yp}_wg")
    g_.push(2).emit("or")
    g_.mark(f"{yp}_wg")
    g_.push(0x1000).emit("or").store(YWAY)
    g_.load(YCH).push(28).emit("mul").push(12).emit("add").store(YSV)
    g_.emit(f"jmp {L_YPAY}")
    # P126 (the player: "as you get more SSS then there more damage output, and each level has a critical
    # mode that if used will land vicious damage"): ( -- ) w_dmg, what a blow of his takes off a body, x1,
    # x1.5, x2, x3 for none, one, two, all three of his stances at SSS (rounded up); and from the floor's
    # critical stance x2.5 more -- the world held six frames longer for it, the lens thrown
    g_.mark(L_DMGX)
    if KIN_SWEEP:
        g_.load(YFKA).load(F["mv"]).push(PMN.index("special")).emit("eq", "and", f"jz {yp}_ksw")
        g_.set(W["dmg"], SWEEP_DMG)
        g_.mark(f"{yp}_ksw")
    g_.push(int(DMGX_T)).load(NSSS).emit("add", "loadi").load(W["dmg"]).emit("mul").push(3).emit("add", "shr 2").store(W["dmg"])
    # (V1: what it takes off -- 2, 4, 7, 12 each a step -- an execution two more, his rank's step)
    g_.push(0)
    for t_ in (1, 3, 6, 11):
        g_.push(t_).load(W["dmg"]).emit("lt", "add")
    g_.load(YEX).push(2).emit("mul", "add").load(SY["rank"]).emit("shr 1", "add").push(1).emit("sub").store(YSEV)
    g_.load(F["sty"]).emit("dup").push(SQ_TARGET).emit("eq").push(SQ_TARGET).emit("mul", "sub").push(1).emit("add")
    g_.load(CRITM).emit("eq", f"jz {yp}_nc")
    g_.load(W["dmg"]).push(5).emit("mul").push(1).emit("add", "shr 1").store(W["dmg"])
    g_.load(F["stop"]).push(6).emit("add").store(F["stop"]).set(F["shake"], 16).set(SPKM, GORE_M)
    g_.addi(YSEV, 1)
    g_.mark(f"{yp}_nc")
    g_.load(YSEV).emit("maxi 0", "mini 5").store(YSEV)
    if FILM:                                   # (under his title film: none -- the stretch plays as he played it)
        g_.load(OLDF).emit(f"jz {yp}_sf")
        g_.set(YSEV, 0)
        g_.mark(f"{yp}_sf")
    g_.push(int(SEV_STOP)).load(YSEV).emit("add", "loadi").load(F["stop"]).emit("add").store(F["stop"])
    g_.push(int(SEV_SHK)).load(YSEV).emit("add", "loadi").emit("dup").load(F["shake"]).emit("swap", "lt", f"jz {yp}_sk")   # (shake < its)
    g_.store(F["shake"]).emit(f"jmp {yp}_sg")
    g_.mark(f"{yp}_sk")
    g_.emit("drop")
    g_.mark(f"{yp}_sg")
    g_.push(1).load(YSEV).emit("lt", f"jz {yp}_sx")
    g_.set(SPKM, GORE_M)
    g_.mark(f"{yp}_sx")
    g_.push(2).load(YSEV).emit("lt", f"jz {yp}_sn")                    # (B2: a 3 or more is HEARD to weigh)
    g_.load(YSND).push(1).emit("or").store(YSND)
    g_.mark(f"{yp}_sn")
    g_.emit("ret")
    # V2: ( -- ) THE RUPTURE: the body YAB (YK which), if a blow of 3 or more has just finished it
    g_.mark(L_RUPT)
    g_.load(YAB).push(6).emit("add", "loadi").push(1).emit("lt", f"jz {yp}_rx")
    g_.push(2).load(YSEV).emit("lt", f"jz {yp}_rx")
    g_.load(YAB).push(5).emit("add", "loadi", f"jz {yp}_rx")
    g_.push(0).load(YAB).push(5).emit("add", "storei")                   # (gone, as P100's out is at its end)
    if CHAINSTING and g_ is p:                                            # (K26: a kill, if it was not OUT already;
        g_.emit(f"call {L_KC}_r")                                         #  the game's program only -- the routine is its)
    g_.push(0).push(int(YOUT)).load(YK).emit("add", "storei")
    for c_, pc_, dc_ in ((0, PX, FDX), (1, PZ, FDZ)):                    # (thrown on from him: an eighth of the
        g_.load(YAB).push(c_).emit("add", "loadi").load(pc_).emit("sub")  #  way between, no more than 0.22)
        g_.push(int(0.125 * ONE)).emit("mulq", f"maxi {-int(0.22 * ONE)}", f"mini {int(0.22 * ONE)}").store(dc_)
    g_.load(YAB).store(STB)                                               # (the wall's blow comes here too)
    g_.emit(f"call {L_STAIN}_w", f"call {L_STAIN}_w")                     # (B1: and two more stains of it)
    if GORE2_THROW:                                                       # (GORE2: those two thrown on, 6 and 10 of
        g2_ = p.label("gore2")                                            #  the pieces' own step: past the body)
        if FILM:
            g_.load(OLDF).push(0).emit("eq", f"jz {g2_}")
        for j_, m_ in ((1, 6), (2, 10)):
            g_.load(STH).push(j_).emit("sub").push(ST_N - 1).emit("and", "shl 1").push(int(STN_)).emit("add").store(STQ)
            for k_, d_ in ((0, FDX), (1, FDZ)):
                g_.load(STQ).push(k_).emit("add", "loadi").load(d_).push(m_).emit("mul", "add")
                g_.load(STQ).push(k_).emit("add", "storei")
        g_.mark(g2_)
    g_.load(YSND).push(2).emit("or").store(YSND)                          # (B2: and it is heard to tear)
    g_.load(YSEV).emit("shl 1").push(3).emit("sub").store(FRI)            # (3, 5, 7)
    g_.mark(f"{yp}_rl")
    g_.load(FRH).push(FR_W).emit("mul").push(int(FRP_)).emit("add").store(FRQ)
    g_.load(FRH).push(1).emit("add").push(FR_N - 1).emit("and").store(FRH)
    g_.load(FRI).load(spec.REG_FRAME).emit("add").push(FR_N - 1).emit("and").push(3).emit("mul").push(int(FR_SP)).emit("add").store(FRS)
    g_.load(YAB).emit("loadi").load(FRQ).emit("storei")
    g_.push(int(0.9 * ONE)).load(FRQ).push(1).emit("add", "storei")
    g_.load(YAB).push(1).emit("add", "loadi").load(FRQ).push(2).emit("add", "storei")
    for k_, d_ in ((0, FDX), (1, None), (2, FDZ)):
        g_.load(FRS).push(k_).emit("add", "loadi")
        if d_ is not None:
            g_.load(d_).emit("add")
        g_.load(FRQ).push(3 + k_).emit("add", "storei")
    g_.load(FRI).push(137).emit("mul")
    if DISMEMBER:                                                         # (DISMEMBER: which part, bits 24 up: the
        g_.load(FRI).push(1).emit("sub", "shl 24", "add")                #  3/5/7 pieces are parts 0-2 / 0-4 / 0-6)
    g_.load(FRQ).push(6).emit("add", "storei")
    g_.push(1).load(FRQ).push(7).emit("add", "storei")
    g_.addi(FRI, -1).load(FRI).emit(f"jz {yp}_rx", f"jmp {yp}_rl")
    g_.mark(f"{yp}_rx")
    g_.emit("ret")
    # B1: ( -- ) A STAIN under the body at STB, if the blow just dealt was a 2 or more
    g_.mark(L_STAIN)
    g_.push(1).load(YSEV).emit("lt", f"jz {yp}_tx")
    g_.emit(f"call {L_STAIN}_w")
    g_.mark(f"{yp}_tx")
    g_.emit("ret")
    g_.mark(f"{L_STAIN}_w")                                               # (one, a little off where he stood)
    g_.load(STH).emit("shl 1").push(int(STN_)).emit("add").store(STQ)
    for k_, (a_, b_) in enumerate(((53, 37), (29, 11))):
        g_.load(STH).push(a_).emit("mul").load(spec.REG_FRAME).push(b_).emit("mul", "add").push(63).emit("and")
        g_.push(32).emit("sub").push(ONE // 110).emit("mul")
        g_.load(STB).push(k_).emit("add", "loadi", "add").load(STQ).push(k_).emit("add", "storei")
    g_.load(STH).push(1).emit("add").push(ST_N - 1).emit("and").store(STH)
    g_.emit("ret")
    g_.mark(f"{yp}_over")
yard_pay_emit(p)
ys_ = "yslam_rt"
p.emit(f"jmp {ys_}_over")
# ( -- 1 if his blow THROWS: a body blow of the run's that is not its slide, a flip's kick, a heavy move )
# P97: HOW THE BODY YK IS STRUCK BY A FIST: high (0), low (1) -- or A HOOK TURNS IT, the head and shoulders
# hard away from the hand that threw it (2 the lead's, 3 the rear's: the move's own number; not the run's
# body blows nor a flip's kick, which borrow a move's worth)
p.mark(L_YRKF)
p.load(PARK_SPQ).load(YFKA).emit("or", f"jz {ys_}_kf", f"jmp {ys_}_kz")
p.mark(f"{ys_}_kf")
p.load(F["mv"]).push(PMN.index("lead_hook")).emit("eq").load(F["mv"]).push(PMN.index("rear_hook")).emit("eq", "or", f"jz {ys_}_kz")
p.load(F["mv"]).emit(f"jmp {ys_}_ks")
p.mark(f"{ys_}_kz")
p.load(HITZ).push(0).emit("eq", "push 1", "xor")
p.mark(f"{ys_}_ks")
p.push(int(YRK)).load(YK).emit("add", "storei", "ret")
# P99: OUT, OR DOWN (YAB the record of a body that is down, YK which; each frame of the fight). With
# something left it is only down: nothing here. With nothing left it is OUT: dark from this frame (and, if
# it was finished where it already lay, the world stops for it as for any last blow and it lies the count
# from now); its fall done, one last spasm; and after OUT_FOR frames it is at its mark, standing, whole.
OUT_FOR = DOWN_FOR - 24
if CHAINSTING:
    # K26: ( -- ) A KILL ON THE CHAIN (_r: if YK's body was not OUT already). Its own cells only: the yard's scratch is live
    p.mark(f"{L_KC}_r")
    p.push(int(YOUT)).load(YK).emit("add", "loadi", f"jz {L_KC}", "ret")
    p.mark(L_KC)
    if FILM:
        p.load(OLDF).load(FLM).emit("or", f"jz {L_KC}_g", "ret")
        p.mark(f"{L_KC}_g")
    frame_of(p).emit("dup").load(KC_AT).emit("sub", "dup").push(KC_WIN + 1).emit("lt")   # (0 <= frame - last <= KC_WIN)
    p.emit("swap").push(-1).emit("swap", "lt", "and")
    p.load(KC_N).emit("mul").push(1).emit("add").store(KC_N).store(KC_AT)
    p.push(1).load(KC_N).emit("lt", f"jz {L_KC}_x")
    p.load(KC_N).push(2).emit("sub", "mini 5").store(KC_SGR).set(SG_T["gt"], 0)
    if HUDPL:
        p.set(RSH, 12)
    p.mark(f"{L_KC}_x")
    p.emit("ret")
p.mark(L_YLIFE)
p.load(YAB).push(6).emit("add", "loadi").push(1).emit("lt", f"jz {ys_}_lr")
p.push(int(YOUT)).load(YK).emit("add", "loadi", f"jz {ys_}_lo", f"jmp {ys_}_ld")
p.mark(f"{ys_}_lo")
p.push32(OUT_TINT).push(int(YOUT)).load(YK).emit("add", "storei")
if CHAINSTING:                                             # (K26: its first frame OUT is a kill)
    p.emit(f"call {L_KC}")
p.push(NPOSE["down"] + 2).load(YAB).push(12).emit("add", "loadi", "lt", f"jz {ys_}_ld")       # (it lay already)
p.push(0).load(YAB).push(12).emit("add", "storei")
p.push(-NPOSE["down"]).push(int(YF0)).load(YK).emit("add", "storei")
p.addi(F["stop"], 6).set(F["shake"], 12)
p.mark(f"{ys_}_ld")
p.load(YAB).push(12).emit("add", "loadi").store(YBR)
p.load(YBR).push(NPOSE["down"] + 2).emit("eq", f"jz {ys_}_ls")
p.load(YBR).push(int(YF0)).load(YK).emit("add", "loadi", "sub").push(NPOSE["down"] + 2).emit("eq", f"jz {ys_}_ls")
p.push(6).push(int(YJOLT)).load(YK).emit("add", "storei")
p.mark(f"{ys_}_ls")
p.load(YBR).push(OUT_FOR).emit("lt", f"jz {ys_}_lw", "ret")
p.mark(f"{ys_}_lw")
p.push(0).load(YAB).push(5).emit("add", "storei")
p.push(0).push(int(YOUT)).load(YK).emit("add", "storei", "ret")
for o_ in (0, 2):                                          # (its place, and where it was: its mark)
    p.push(int(YMK)).load(YK).emit("shl 1", "add", "loadi").load(YAB).push(o_).emit("add", "storei")
    p.push(int(YMK) + 1).load(YK).emit("shl 1", "add", "loadi").load(YAB).push(o_ + 1).emit("add", "storei")
p.push(1).load(YAB).push(5).emit("add", "storei")
p.push(int(YHPF)).load(YK).emit("add", "loadi").load(YAB).push(6).emit("add", "storei")
for o_ in (7, 12):
    p.push(0).load(YAB).push(o_).emit("add", "storei")
for a_ in (YOUT, YFALL, YJOLT, EVX, EVZ):
    p.push(0).push(int(a_)).load(YK).emit("add", "storei")
p.mark(f"{ys_}_lr")
p.emit("ret")
p.mark(L_YHV)
p.load(PARK_SPQ).push(0).emit("eq", "push 1", "xor").load(ANIM).push(7).emit("eq", "push 1", "xor", "and")
p.load(YFKA).emit("or").push(int(YHEAVY)).load(F["mv"]).emit("add", "loadi", "or", "ret")
# P97: THE WALL HITS IT. A body sent along the floor that a wall stops (YAB its record, YK which) at more
# than SLAM_V a frame (a quarter of a unit still to go: a hook from under a unit, never a jab) is STRUCK by it: one off what it can take, its chin taken back and held there, the
# world stopped three frames and the lens shaken, the blow's own sound. If that is the last of it, it
# folds off the wall onto its face.
p.mark(L_SLAM)                                         # ( its speed that way -- )
p.emit("abs")
if KIN_FLY:
    p.emit("dup").store(KFS)
p.push(SLAM_V).emit("lt", f"jz {ys_}_go", "ret")
p.mark(f"{ys_}_go")
if KIN_FLY:                                # (K3: by how fast it came -- one more off it at each of two speeds; and it is his)
    p.set(KFX, 0)
    p.load(KFON).emit(f"jz {ys_}_wf")
    frame_of(p).push(int(KFW)).load(YK).emit("add", "loadi", "lt", f"jz {ys_}_wg", "ret")   # (a corner, or held to the wall: once)
    p.mark(f"{ys_}_wg")
    frame_of(p).push(20).emit("add").push(int(KFW)).load(YK).emit("add", "storei")
    p.push(FLY_WALL[0]).load(KFS).emit("lt").push(FLY_WALL[1]).load(KFS).emit("lt", "add").store(KFX)
    p.mark(f"{ys_}_wf")
    p.load(YAB).push(6).emit("add", "loadi").push(1).emit("sub").load(KFX).emit("sub").load(YAB).push(6).emit("add", "storei")
    p.push(8).load(YAB).push(8).emit("add", "storei")
    p.load(KFX).emit("shl 2").push(10).emit("add").store(F["shake"])
    p.load(KFX).emit("shl 1").push(3).emit("add").load(F["stop"]).emit("over", "over", "lt", f"jz {ys_}_wm", "swap")
    p.mark(f"{ys_}_wm")
    p.emit("drop").store(F["stop"])
    p.load(KFON).emit(f"jz {ys_}_wp")
    p.load(F["sty"]).emit("shl 8").push(0x8000).emit("or").store(YWAY).set(YSV, FLY_WORTH)
    p.load(YAB).store(KF_YAB).load(YK).store(KF_YK).load(YBR).store(KF_YBR).load(YBJ).store(KF_YBJ)
    p.emit(f"call {L_YPAY}")
    p.load(KF_YAB).store(YAB).load(KF_YK).store(YK).load(KF_YBR).store(YBR).load(KF_YBJ).store(YBJ)
    p.mark(f"{ys_}_wp")
else:
    p.load(YAB).push(6).emit("add", "loadi").push(1).emit("sub").load(YAB).push(6).emit("add", "storei")
    p.push(8).load(YAB).push(8).emit("add", "storei")
    p.set(F["shake"], 10)
    p.load(F["stop"]).emit("maxi 3").store(F["stop"])
p.set(SFX_T, 0).set(SFX_H, 1)
p.load(YAB).push(5).emit("add", "loadi").push(2).emit("eq", f"jz {ys_}_up", "ret")     # (down already: it lies as it fell)
p.mark(f"{ys_}_up")
p.push(SLAM_STUN).load(YAB).push(7).emit("add", "storei")
p.push(0).push(int(YRK)).load(YK).emit("add", "storei")
p.push(SLAM_STUN).push(int(YR0)).load(YK).emit("add", "storei")
p.load(YAB).push(6).emit("add", "loadi").push(1).emit("lt", f"jz {ys_}_r")
p.push(2).load(YAB).push(5).emit("add", "storei")
p.push(0).load(YAB).push(12).emit("add", "storei")
p.push(2).push(int(YFALL)).load(YK).emit("add", "storei")
p.push(0).push(int(YF0)).load(YK).emit("add", "storei")
p.mark(f"{ys_}_r")
p.emit("ret")
# P98: A BODY THROWN INTO ANOTHER TAKES IT OFF ITS FEET. One sent along the floor at BUMP_V a frame or
# more (YAB its record, YK which) that comes within six tenths of a unit, each way, of one that is
# STANDING: the standing one takes one, half the thrown one's speed -- and its legs are gone from under
# it (cut down: it gets up as a tripped body does, with what it has left; with nothing left it is down
# for the count). Once a throw a body, and not again for half a second.
p.mark(L_BUMP)
p.push(int(EVX)).load(YK).emit("add", "loadi", "abs").push(int(EVZ)).load(YK).emit("add", "loadi", "abs", "add")
if KIN_FLY:
    p.emit("dup").store(KFS)
p.push(BUMP_V).emit("lt", f"jz {ys_}_bf", "ret")
p.mark(f"{ys_}_bf")
frame_of(p).push(int(YBMP)).load(YK).emit("add", "loadi", "lt", f"jz {ys_}_bg", "ret")   # (frame < its count)
p.mark(f"{ys_}_bg")
# YBRFIX (the inspection, 2026-12-16, docs/research/ZETA-N-INSPECTION.md; the player: "start those now"): P98's bowling meant its
# own yard_bowl_rec, and the yard's names took YBR again for its bearing's scratch -- harmless while nothing ran
# between its store and its use, a trap for the next edit. TND_YBRFIX=1: its own cell (allocated, unused till now).
YBRFIX = os.environ.get("TND_YBRFIX") == "1"
_YBW = YBOWL if YBRFIX else YBR
p.set(YBJ, 0)
p.mark(f"{ys_}_bl")
p.load(YBJ).load(YK).emit("eq", f"jz {ys_}_bo", f"jmp {ys_}_bn")
p.mark(f"{ys_}_bo")
p.push(int(YREC)).load(YBJ).emit("add", "loadi").store(_YBW)
p.load(_YBW).push(5).emit("add", "loadi").push(1).emit("eq", f"jz {ys_}_bn")
frame_of(p).push(int(YBMP)).load(YBJ).emit("add", "loadi", "lt", f"jz {ys_}_bc", f"jmp {ys_}_bn")
p.mark(f"{ys_}_bc")
p.load(_YBW).emit("loadi").load(YAB).emit("loadi", "sub", "abs").push(BUMP_R).emit("lt", f"jz {ys_}_bn")
p.load(_YBW).push(1).emit("add", "loadi").load(YAB).push(1).emit("add", "loadi", "sub", "abs").push(BUMP_R).emit("lt", f"jz {ys_}_bn")
for arr_ in (EVX, EVZ):                                # (half its speed to the one it met; half kept)
    p.push(int(arr_)).load(YK).emit("add", "loadi").push(ONE >> 1).emit("mulq", "dup")
    p.push(int(arr_)).load(YK).emit("add", "storei")
    p.push(int(arr_)).load(YBJ).emit("add", "loadi", "add").push(int(arr_)).load(YBJ).emit("add", "storei")
if KIN_FLY:                                # (K3: by how fast it came; and the one that came hard takes one itself, not its last)
    p.push(FLY_BODY[0]).load(KFS).emit("lt").push(FLY_BODY[1]).load(KFS).emit("lt", "add").load(KFON).emit("mul").store(KFX)
    p.load(KFX).emit(f"jz {ys_}_bh")
    p.load(YAB).push(6).emit("add", "loadi").push(1).emit("sub", "maxi 1").load(YAB).push(6).emit("add", "storei")
    p.push(8).load(YAB).push(8).emit("add", "storei")
    p.mark(f"{ys_}_bh")
    p.load(_YBW).push(6).emit("add", "loadi").push(1).emit("sub").load(KFX).emit("sub", "dup").load(_YBW).push(6).emit("add", "storei")
else:
    p.load(_YBW).push(6).emit("add", "loadi").push(1).emit("sub", "dup").load(_YBW).push(6).emit("add", "storei")
p.push(8).load(_YBW).push(8).emit("add", "storei")
if TYRANT:                                 # (K6: a body thrown into the anchor costs him the one, and he stands -- unless it was his last)
    p.load(YBJ).push(ENEMY[-1]["k"]).emit("eq").load(TYPH).push(1).emit("eq", "and", f"jz {ys_}_ta")
    p.emit("dup").push(1).emit("lt", f"jz {ys_}_tb", f"jmp {ys_}_ta")
    p.mark(f"{ys_}_tb")
    p.emit("drop", f"jmp {ys_}_bd")
    p.mark(f"{ys_}_ta")
p.push(2).load(_YBW).push(5).emit("add", "storei")                                 # down
p.push(3).push(int(YFALL)).load(YBJ).emit("add", "storei")                        # ...its legs taken
p.push(1).emit("lt", f"jz {ys_}_bt")                                              # (nothing left: the whole count)
p.push(0).load(_YBW).push(12).emit("add", "storei")
p.push(0).push(int(YF0)).load(YBJ).emit("add", "storei")
p.emit(f"jmp {ys_}_bd")
p.mark(f"{ys_}_bt")
p.push(DOWN_FOR - TRIP).load(_YBW).push(12).emit("add", "storei")
p.push(DOWN_FOR - TRIP).push(int(YF0)).load(YBJ).emit("add", "storei")
p.mark(f"{ys_}_bd")
for i_ in (YBJ, YK):                                   # (K3: the one met may meet a third at once)
    frame_of(p)
    (p.load(KFC) if KIN_FLY and i_ is YBJ else p.push(30)).emit("add").push(int(YBMP)).load(i_).emit("add", "storei")
if KIN_FLY:
    for c_, k_, t_ in ((F["stop"], 2, "bs"), (F["shake"], 7, "bk")):
        p.load(KFX).emit("shl 1" if t_ == "bs" else "shl 2").push(k_).emit("add").load(c_).emit("over", "over", "lt", f"jz {ys_}_{t_}", "swap")
        p.mark(f"{ys_}_{t_}")
        p.emit("drop").store(c_)
    p.set(SFX_T, 0).load(KFX).emit("mini 1").store(SFX_H)
    p.load(KFON).emit(f"jz {ys_}_bp")
    p.load(F["sty"]).emit("shl 8").push(0x8001).emit("or").store(YWAY).set(YSV, FLY_WORTH)
    p.load(YAB).store(KF_YAB).load(YK).store(KF_YK)
    p.emit(f"call {L_YPAY}")
    p.load(KF_YAB).store(YAB).load(KF_YK).store(YK)
    p.mark(f"{ys_}_bp")
    p.emit("ret")
p.load(F["stop"]).emit("maxi 2").store(F["stop"])
p.load(F["shake"]).emit("maxi 7").store(F["shake"])
p.set(SFX_T, 0).set(SFX_H, 0)
p.emit("ret")
p.mark(f"{ys_}_bn")
p.addi(YBJ, 1).load(YBJ).push(len(ENEMY)).emit("lt", f"jz {ys_}_bx", f"jmp {ys_}_bl")
p.mark(f"{ys_}_bx")
p.emit("ret")
p.mark(f"{ys_}_over")

wh = p.label("who")
_wh0 = len(p._out)
(p.push(0) if REACTOR else knob(p, "who")).emit("dup").load(WHOP).emit("eq", f"jz {wh}_set", "drop", f"jmp {wh}")
p.mark(f"{wh}_set")
p.emit("dup").store(WHOP).push(int(WHO_T)).emit("add", "loadi").store(LS0)
for e_ in ENEMY:
    k_ = e_["k"]
    p.load(LS0).emit(f"shr {k_}").push(1).emit("and").store(e_["st"])
    for c_, v_ in zip((int(e_["pos"]), int(e_["pos"]) + 1, int(e_["old"]), int(e_["old"]) + 1), LAB_MARK[k_] * 2):
        p.push32(v_).store(c_)
    p.set(e_["yaw"], LAB_FACE).set(e_["hp"], e_["chp"]).set(e_["stun"], 0).set(e_["t"], 0)
    for a_ in (EVX, EVZ, EY, EVY, ETL) + ((YACT, YTM, YCD, YAWK, YHIT, YDZ, YHB) if YARD else ()):
        p.set(int(a_) + k_, 0)
p.load(LS0).emit("shr 7").push(1).emit("and").store(YFIGHT)
p.mark(wh)
# P100: THE FLOORS (the player: "when last enemy dies the floor resets, a blinding white light, and more
# enemies are added"). Nobody is placed by a knob here. When no body is left -- at the start, and when the
# last one that was OUT has gone -- it is the next floor: the white light, and the floor's bodies stood at
# their marks, whole: two on the first, one more each floor, to all seven.
del p._out[_wh0:]
pf_ = p.label("floor")
YARRS = cart.data(Table([int(a_) for a_ in (EVX, EVZ, EY, EVY, ETL, YACT, YTM, YCD, YAWK, YHIT, YDZ, YHB, YOUT, YFALL, YJOLT)]), "palace_arrays")
if CITYLOOK:                                     # (CITYDRIFT: the title's walker has no floors -- nobody, and no light)
    p.load(PAGEC).emit(f"jz {pf_}_dz")
    p.load(CZ_DRV).emit(f"jz {pf_}_dz", f"jmp {pf_}")
    p.mark(f"{pf_}_dz")
# P114 (the player: "DMC3 chessboard ... Killing the tyrant ends the round, but the enemies that weren't
# killed remain"; asked, "Tyrant every round"): THE TYRANT -- his double, the shadow man -- IS IN EVERY ROUND,
# AND ONLY HIS GOING ENDS IT. Who else is left stays where they are, as they are; the next floor's new
# pieces take the free places.
p.load(YCRU).emit(f"jz {pf_}_nc")                                # (C1: in the Crucible he cannot die)
p.set(PHP, 140)
p.mark(f"{pf_}_nc")
p.load(YFLR).emit(f"jz {pf_}_go")                                # (the start: the first floor)
if NOFOES:
    p.emit(f"jmp {pf_}")                                         # (nobody: nothing to clear, no floor turns)
if FILM:                                                         # (the start screen: P100's rule, as he played it)
    p.load(OLDF).emit(f"jz {pf_}_ty")
    p.set(YBJ, 0)
    p.mark(f"{pf_}_q")
    p.push(int(YREC)).load(YBJ).emit("add", "loadi").push(5).emit("add", "loadi", f"jz {pf_}_n", f"jmp {pf_}")
    p.mark(f"{pf_}_n")
    p.addi(YBJ, 1).load(YBJ).push(len(ENEMY)).emit("lt", f"jz {pf_}_go", f"jmp {pf_}_q")
    p.mark(f"{pf_}_ty")
lb_go_ = f"{pf_}_lbg" if LASTBLOW else f"{pf_}_go"              # (feel-1: the floor's end waits for the beat)
p.load(YCRU).emit(f"jz {pf_}_tyr")                               # (C3: the Crucible's floor ends when ALL
for e_ in ENEMY:                                                 #  he chose are gone: there may be no Tyrant)
    p.load(e_["st"]).emit(f"jz {pf_}_g{e_['k']}", f"jmp {pf_}")
    p.mark(f"{pf_}_g{e_['k']}")
p.emit(f"jmp {lb_go_}")
p.mark(f"{pf_}_tyr")
if LASTBLOW:                                                     # (feel-1: gone is in pieces, or OUT where he lies)
    p.load(ENEMY[-1]["st"]).emit(f"jz {pf_}_lbg")
    p.load(int(YOUT) + ENEMY[-1]["k"]).emit(f"jz {pf_}")
    # THE BEAT: its first frame slows the world and pushes the lens in; it counts down the fight's frames; at its end
    # the Tyrant still lying is finished (as L_YLIFE's count's end: st 0, OUT 0), and the floor is over
    p.mark(f"{pf_}_lbg")
    p.load(LB_T).emit(f"jz {pf_}_lbs")
    p.load(LB_T).push(1).emit("sub", "dup").store(LB_T).emit(f"jz {pf_}_lbx", f"jmp {pf_}")
    p.mark(f"{pf_}_lbs")
    p.set(LB_T, LB_N)
    p.load(F["slow"]).emit("maxi 15").store(F["slow"])
    p.load(F["shake"]).emit("maxi 16").store(F["shake"])
    p.emit(f"jmp {pf_}")
    p.mark(f"{pf_}_lbx")
    p.set(ENEMY[-1]["st"], 0).set(int(YOUT) + ENEMY[-1]["k"], 0)
else:
    p.load(ENEMY[-1]["st"]).emit(f"jz {pf_}_go", f"jmp {pf_}")   # (the Tyrant is still on the board)
p.mark(f"{pf_}_go")
if CITYRUN:
    # THE CITY RUN: the courtyard cleared, the next is down a street -- the floor does not turn until he is deep in one,
    # CITY_EXIT out from the plaza's middle either way (the fog over its end); then black, and he comes in to the next by
    # the street the city's way enters it. Out of the last, the run is over: dark, and the judgment.
    cx_ = p.label("cityexit")
    p.load(CITYF).emit(f"jz {cx_}_ok")
    if not CITYSEAM:                             # (seamless: the run's first fight too is a courtyard's, when he is in one)
        p.load(YFLR).emit(f"jz {cx_}_ok")
    if FILM:
        p.load(OLDF).emit(f"jz {cx_}_f", f"jmp {cx_}_ok")
        p.mark(f"{cx_}_f")
    if CITYSEAM:
        # (seamless: the fight that was on is over -- its courtyard cleared, and the far end's ends the run; the floor
        #  turns again only in a courtyard not cleared, him in its plaza, CITY_IN of its middle)
        p.push(CY_BASE - 1).load(AR_IDX).emit("lt", f"jz {cx_}_w")
        if CITYBOX:
            # CITYBOX (the player, of city17: "make courtyards more prevalent and have them look organically placed"): A
            # COURTYARD IS WHERE HE STANDS, not the block's middle. The map's word of his node names it (bits 26-31, its
            # number from 1); its cleared bit is one of 64 in two words. The fight that was on (CZ_FON: its number) is
            # over -- its bit set. One not cleared he stands in begins, its middle kept (its four nodes' shared corner:
            # the side his node opens to the square is the way to it) for the floor's bodies to stand about.
            def _czbit(cell_, tag_):             # ( -- bit ) CZ_KB: its word's address; courtyard number in cell_
                p.load(cell_).push(33).emit("lt", f"jz {tag_}_hi")
                p.load(cell_).push(1).emit("sub").store(CZ_C).push(CZ_CLR).store(CZ_KB).emit(f"jmp {tag_}_go")
                p.mark(f"{tag_}_hi")
                p.load(cell_).push(33).emit("sub").store(CZ_C).push(CZ_CLR2).store(CZ_KB)
                p.mark(f"{tag_}_go")
                p.push(1)
                p.mark(f"{tag_}_b")
                p.load(CZ_C).emit(f"jz {tag_}_e", "shl 1")
                p.addi(CZ_C, -1).emit(f"jmp {tag_}_b")
                p.mark(f"{tag_}_e")
            p.load(CZ_FON).emit(f"jz {cx_}_nf")
            _czbit(CZ_FON, f"{cx_}_cb")
            p.load(CZ_KB).emit("loadi", "or").load(CZ_KB).emit("storei")
            p.set(CZ_FON, 0)
            p.mark(f"{cx_}_nf")
            p.load(PZ).push32(int((OXA + HT) * ONE)).emit("add", f"shr {TSH}").store(CZ_TX)          # (his node)
            p.push32(int((OYA + HT) * ONE)).load(PX).emit("sub", f"shr {TSH}").store(CZ_TY)
            p.load(CZ_TY).emit("shl 4").load(CZ_TX).emit("add").push(int(CMAP)).emit("add", "loadi").store(CZ_DB)
            p.load(CZ_DB).emit("shr 26", "push 63", "and").store(CZ_FID).load(CZ_FID).emit(f"jz {cx_}_w")   # (no courtyard; shr keeps the sign)
            _czbit(CZ_FID, f"{cx_}_ub")
            p.load(CZ_KB).emit("loadi", "and", f"jz {cx_}_un", f"jmp {cx_}_w")
            p.mark(f"{cx_}_un")
            # (its middle: east of his node's if his east side opens into it, else west; north likewise)
            p.load(CZ_TX).emit(f"shl {TSH}").push32(int(OXA * ONE)).emit("sub")
            p.push32(int(HT * ONE)).load(CZ_DB).emit("shr 2").push(3).emit("and").push(2).emit("eq", f"jz {cx_}_mw")
            p.emit("add", f"jmp {cx_}_mz")
            p.mark(f"{cx_}_mw")
            p.emit("sub")
            p.mark(f"{cx_}_mz")
            p.store(CZ_FZ)
            p.push32(int(OYA * ONE)).load(CZ_TY).emit(f"shl {TSH}", "sub")
            p.push32(int(HT * ONE)).load(CZ_DB).push(3).emit("and").push(2).emit("eq", f"jz {cx_}_ms")
            p.emit("sub", f"jmp {cx_}_mx")
            p.mark(f"{cx_}_ms")
            p.emit("add")
            p.mark(f"{cx_}_mx")
            p.store(CZ_FX).emit(f"jmp {cx_}_ok")
        else:
            p.load(CZ_FON).emit(f"jz {cx_}_nf")
            p.set(CZ_FON, 0)
            if True:
                p.load(CZ_CLR).push(int(BIT) - CY_BASE).load(AR_IDX).emit("add", "loadi", "or").store(CZ_CLR)
            p.mark(f"{cx_}_nf")
            if True:
                p.load(CZ_CLR).push(int(BIT) - CY_BASE).load(AR_IDX).emit("add", "loadi", "and", f"jz {cx_}_un", f"jmp {cx_}_w")
            p.mark(f"{cx_}_un")
            p.load(PX).emit("abs").push32(int(CITY_IN * ONE)).emit("lt").load(PZ).emit("abs").push32(int(CITY_IN * ONE))
            p.emit("lt", "and", f"jz {cx_}_w", f"jmp {cx_}_ok")
    else:
        p.load(PX).emit("abs").load(PZ).emit("abs")
        p.emit("over", "over", "lt", f"jz {cx_}_m", "swap")
        p.mark(f"{cx_}_m")
        p.emit("drop").push32(int(CITY_EXIT * ONE)).emit("swap", "lt", f"jz {cx_}_w")      # (CITY_EXIT < the farther: out)
        p.load(YFLR).push(CY_N).emit("lt", f"jz {cx_}_end", f"jmp {cx_}_ok")
    p.mark(f"{cx_}_end")
    p.load(F["dead"]).emit(f"jz {cx_}_d", f"jmp {pf_}")
    p.mark(f"{cx_}_d")
    p.set(F["dead"], (DEATH_LEN if DEATHANIM else 30) - 2).emit(f"jmp {pf_}")       # (the far end: dark, the judgment)
    p.mark(f"{cx_}_w")
    if LASTBLOW:                                 # (waiting: the beat is spent, not begun again)
        p.set(LB_T, 1)
    p.emit(f"jmp {pf_}")
    p.mark(f"{cx_}_ok")
p.load(YFLR).store(CRUT)                                         # (C1: the floor it was: 0, a run's first)
if BEST:
    # THE BEST RUN'S FILM: a floor is over. If it was kept and paid more than any of this run's, it is the
    # run's best (its runs go to the far memory with the next taking); and the floor beginning is taken
    # into a place that is neither the title's nor that one.
    bh_ = p.label("bestfloor")
    p.load(FLM).load(YCRU).emit("or", f"jz {bh_}_p", f"jmp {bh_}")
    p.mark(f"{bh_}_p")
    p.load(BREC).emit(f"jz {bh_}_n")
    p.load(BREC).push(1).emit("eq", f"jz {bh_}_f")
    p.emit(f"call {L_BFLUSH}")
    p.mark(f"{bh_}_f")
    p.load(BGAIN).load(BGA).emit("lt").push(59).load(BFR).emit("lt", "and", f"jz {bh_}_n")
    p.load(BGA).store(BGAIN).load(BCUR).push(1).emit("add").store(BBST).set(BPEND, 1).load(BFR).store(BBLEN)
    p.mark(f"{bh_}_n")
    p.set(BREC, 0).set(BSNF, 0)
    for s_ in range(3):
        p.set(BCUR, s_)
        p.load(BHAVE).load(BSLOT).push(s_).emit("eq", "and").load(BBST).push(s_ + 1).emit("eq", "or", f"jz {bh_}_c")
    p.mark(f"{bh_}_c")
    p.set(BSN, 4)
    p.mark(bh_)
_G6_AT = len(p._out) if GANG6_TRUE else None   # (GANG6=2: a floor begins with the slots as built -- its lines below, at
p.addi(YFLR, 1).set(YFL, PAL_LIGHT).set(YFIGHT, 1)   #  ROW_TB's making)
if ARENAS:                                       # (ARENAS: a decade's first floor is another plaza -- he wakes at its start)
    an_ = p.label("arenanew")
    if FILM:
        p.load(OLDF).emit(f"jz {an_}_f", f"jmp {an_}")
        p.mark(f"{an_}_f")
    if CITYRUN:                                  # (THE CITY: every floor past the first is the next courtyard -- he
        p.load(CITYF).emit(f"jz {an_}_fg")       #  comes in by its street; nobody is left)
        if CITYSEAM:                             # (seamless: he is in it already -- the fight is on; at the run's first, its cells)
            if CITYBOX:                          # (CITYBOX: the courtyard's floor is its danger's -- some places are harder:
                p.load(CZ_FID).push(1).emit("sub", "dup", "shr 3").push(CZ_DGT).emit("add", "loadi", "swap")   #  1 + this
                p.push(7).emit("and").store(CZ_C)                                                          #  a step of it)
                p.mark(f"{an_}_dg")
                p.load(CZ_C).emit(f"jz {an_}_dge", "shr 4")
                p.addi(CZ_C, -1).emit(f"jmp {an_}_dg")
                p.mark(f"{an_}_dge")
                p.push(15).emit("and").push(_czstep).emit("mul").push(1).emit("add").store(YFLR)
                p.load(CZ_FID).store(CZ_FON).set(YFL, 0).emit(f"jmp {an_}")    # (the fight on: its courtyard's number)
            else:
                p.set(CZ_FON, 1).set(YFL, 0).emit(f"jmp {an_}")                 # (no white light: one city)
        p.load(YFLR).push(1).emit("eq", f"jz {an_}_c", f"jmp {an_}")
        p.mark(f"{an_}_c")
        p.load(CMAP + 2).store(PX).load(CMAP + 3).store(PZ).load(CMAP + 4).emit("dup").store(YAW).emit("dup").store(CY).store(HEAD)
        for e_ in ENEMY:
            p.set(e_["st"], 0)
        if FILM:                                 # (out of black: the loading zone's -- and, the player: "keep the blackout but
            p.set(BKO, CITY_BLINK)               #  make it seem almost subliminal": three frames whole black, six to clear;
        p.set(YFL, 0)                            #  the courtyard's tables are read two frames on. No white light: the cut is it)
        p.load(PX).store(AR["ox"]).load(PZ).store(AR["oz"]).set(F["vx"], 0).set(F["vz"], 0)
        p.emit(f"jmp {an_}")
        p.mark(f"{an_}_fg")
    p.load(YFLR).push(1).emit("sub", "dup").push(6554).emit("mulq").push(10).emit("mul", "sub").push(0).emit("eq")
    p.load(YFLR).push(1).emit("eq", "push 0", "eq", "and", f"jz {an_}")
    p.push32(LAB_START[0]).store(PX).push32(LAB_START[1]).store(PZ).set(YAW, LAB_YAW).set(CY, LAB_YAW).set(HEAD, LAB_YAW)
    p.load(PX).store(AR["ox"]).load(PZ).store(AR["oz"]).set(F["vx"], 0).set(F["vz"], 0)
    p.mark(an_)
for i_ in range(FR_N):                                           # (V2: the light washes the pieces away)
    p.set(int(FRP_) + i_ * FR_W + 7, 0)
sl_ = p.label("stainwash")                                       # (B1: and the stains)
p.set(STI, 0)
p.mark(sl_)
p.push(0).load(STI).emit("shl 1").push(int(STN_)).emit("add", "storei")
p.addi(STI, 1).load(STI).push(ST_N).emit("lt", f"jz {sl_}_e", f"jmp {sl_}")
p.mark(f"{sl_}_e")
# (P126: the floor's critical stance: tank, run, boxer in turn, the first floor the tank's)
p.addi(CRITM, 1).load(CRITM).push(4).emit("eq", f"jz {pf_}_cm")
p.set(CRITM, 1)
p.mark(f"{pf_}_cm")
# (P107: the floor cleared, he gets a quarter of himself back -- the light is a breath)
p.load(PHP).push(35).emit("add").push(140).emit("swap", "lt", f"jz {pf_}_hk")         # (140 < hp + 35)
p.set(PHP, 140).emit(f"jmp {pf_}_hd")
p.mark(f"{pf_}_hk")
p.load(PHP).push(35).emit("add").store(PHP)
p.mark(f"{pf_}_hd")
p.load(CRUT).emit(f"jz {pf_}_r1", f"jmp {pf_}_nr")               # (a run's first: the rows as they were)
p.mark(f"{pf_}_r1")
p.push(int(YTP0)).store(CP["src"]).push(int(YTP)).store(CP["dst"]).push(len(YTP_WORDS)).store(CP["n"])
p.emit(f"call {L_COPY}").set(YBRK, 0).set(CRITM, 1)
p.set(YRT, 0).set(YMCB, 0).set(int(YSF), 0).set(int(YSF) + 1, 0).set(int(YSF) + 2, 0)   # (M1: the run's counts)
for i_ in range(3):                                              # (P126: a run's stances start cold)
    p.set(int(MPT) + i_, 0)
p.load(YAW).store(CY)                                            # (P123, the player: "the player starts with the
                                                                 #  camera facing his face": behind him)
for e_ in ENEMY:                                                 # (...and an empty board: P114)
    p.set(e_["st"], 0)
p.mark(f"{pf_}_nr")
# C1: THE CRUCIBLE'S FLOOR. The palace hardens its bodies a step a floor (below), so a floor is what the
# floors before it made it: a run of the Crucible's CLIMBS to his floor at its start -- every step taken,
# no body stood -- and after that the floor is his again at every light, and nothing hardens further. Its
# floors are not the record's.
p.load(YCRU).emit(f"jz {pf_}_pal")
p.load(CRUT).emit(f"jz {pf_}_cl")
p.load(CRUF).store(YFLR).emit(f"jmp {pf_}_nh")
p.mark(f"{pf_}_cl")
p.load(YFLR).load(CRUF).emit("lt", f"jz {pf_}_nh")
p.addi(YFLR, 1)
p.push(3).load(YFLR).emit("lt", f"jz {pf_}_cl")
p.emit(f"call {pf_}_hard", f"jmp {pf_}_cl")
p.mark(f"{pf_}_pal")
p.load(YBEST).load(YFLR).emit("lt", f"jz {pf_}_nb")
p.load(YFLR).store(YBEST)
p.mark(f"{pf_}_nb")
p.push(3).load(YFLR).emit("lt", f"jz {pf_}_nh")                  # (P108: past the THIRD: harder -- on his
                                                                 # P107 tape the first ten floors cost him 47 of 140)
p.emit(f"call {pf_}_hard", f"jmp {pf_}_nh")
p.mark(f"{pf_}_hard")
p.push(int(YTP)).store(YBR)
p.mark(f"{pf_}_h")
for o_, ops_ in ((0, ("dup", "shr 4", "add")), (4, ("dup", "shr 4", "add"))):
    p.load(YBR).push(o_).emit("add", "loadi").emit(*ops_)
    cap_ = int((0.12 if o_ == 0 else 2.2) * ONE)
    p.emit("dup").push32(cap_).emit("lt", f"jz {pf_}_c{o_}", f"jmp {pf_}_k{o_}")
    p.mark(f"{pf_}_c{o_}")
    p.emit("drop").push32(cap_)
    p.mark(f"{pf_}_k{o_}")
    p.load(YBR).push(o_).emit("add", "storei")
for o_, ops_ in ((1, ("push 2", "sub", "maxi 6")), (2, ("push 6", "sub", "maxi 10")), (3, ("push 16", "add", "mini 200"))):
    p.load(YBR).push(o_).emit("add", "loadi").emit(*ops_).load(YBR).push(o_).emit("add", "storei")
p.addi(YBR, YTPW).load(YBR).push(int(YTP) + len(YTP_WORDS)).emit("lt", f"jz {pf_}_hx", f"jmp {pf_}_h")
p.mark(f"{pf_}_hx")
p.emit("ret")
p.mark(f"{pf_}_nh")
if NOFOES:
    p.emit(f"jmp {pf_}")                                         # (nobody is stood)
# (P114: in the order the pieces come, one standing is passed over; the Tyrant is stood again; of the rest,
#  as many as the floor's number, to six -- the places the left-over hold are not anybody's new)
# (P126, the player: "The game can progress a bit more evenly in difficulty": one more body every SECOND
#  floor, to six -- on his P124 session floor 7, the first with all of them, cost him 262 of his health)
p.set(YBJ, 0).load(YFLR).push(1).emit("add", "shr 1", "mini 6").store(YRQ)
if CITYRUN:                                                      # (THE CITY: a random set -- three to six beside the Tyrant)
    rq_ = p.label("cityrq")
    p.load(CITYF).emit(f"jz {rq_}")
    p.load(spec.REG_FRAME).push32(0x9E3779B1).emit("mul", "shr 16").push(3).emit("and").push(3).emit("add").store(YRQ)
    p.mark(rq_)
if JUDGE_ON:                                                     # (F1: every fifth floor, the Tyrant alone)
    jd_ = p.label("judge")
    p.load(YCRU).emit(f"jz {jd_}_p", f"jmp {jd_}")
    p.mark(f"{jd_}_p")
    if CITYRUN:                                                  # (not in the city: every courtyard its random set)
        p.load(CITYF).emit(f"jz {jd_}_k", f"jmp {jd_}")
        p.mark(f"{jd_}_k")
    p.load(YFLR).push(1).emit("eq", f"jz {jd_}_c")
    p.set(YJC, 0)
    p.mark(f"{jd_}_c")
    p.addi(YJC, 1).load(YJC).push(JUDGE_EVERY).emit("eq", f"jz {jd_}")
    p.set(YJC, 0).set(YRQ, 0)
    p.mark(jd_)
p.mark(f"{pf_}_s")
p.push(int(YORD)).load(YBJ).emit("add", "loadi", "dup").store(YK).push(int(YREC)).emit("add", "loadi").store(YAB)
if DEVIL:
    # THE DEVIL: a body left standing as a round ends is counted; at DEVIL_AT it seals -- whole, twice over
    p.load(YAB).push(5).emit("add", "loadi", f"jz {pf_}_fr")
    p.load(YK).push(ENEMY[-1]["k"]).emit("eq", f"jz {pf_}_dv", f"jmp {pf_}_nx")
    p.mark(f"{pf_}_dv")
    p.load(YAB).push(5).emit("add", "loadi").push(1).emit("eq", f"jz {pf_}_nx")       # (on its feet: one lying is not counted)
    p.push(0).load(YAB).push(6).emit("add", "loadi", "lt", f"jz {pf_}_nx")
    p.push(DVL).load(YK).emit("add", "loadi").push(0).emit("lt", f"jz {pf_}_dc", f"jmp {pf_}_nx")     # (it has cried: passed over)
    p.mark(f"{pf_}_dc")
    p.push(DVL).load(YK).emit("add", "loadi").push(255).emit("and").push(1).emit("add")
    if DEVIL_TURN:                             # (THE PASSAGE: the round it seals, its poses to come ride above the count)
        p.emit("dup").push(DEVIL_AT).emit("eq").push(DEVIL_TURN << 8).emit("mul", "add")
    p.emit("dup").push(DVL).load(YK).emit("add", "storei")
    p.push(DEVIL_AT).emit("lt", f"jz {pf_}_dw", f"jmp {pf_}_nx")
    p.mark(f"{pf_}_dw")                        # (sealed, and each round after: this floor's whole again, onto what it has)
    p.push(int(YHPF)).load(YK).emit("add", "loadi").load(YFLR).push(3).emit("sub", "maxi 0")
    p.push(int(YHPF)).load(YK).emit("add", "loadi", "mul", "shr 2", "add")
    p.load(YAB).push(6).emit("add", "loadi", "add").load(YAB).push(6).emit("add", "storei")
    p.emit(f"jmp {pf_}_nx")
else:
    p.load(YAB).push(5).emit("add", "loadi", f"jz {pf_}_fr", f"jmp {pf_}_nx")
p.mark(f"{pf_}_fr")
p.load(YCRU).emit(f"jz {pf_}_pw")                                # (C3: in the Crucible, whom he chose -- all)
p.push(int(BIT_T)).load(YK).emit("add", "loadi").load(CMASK).emit("and", f"jz {pf_}_nx", f"jmp {pf_}_st")
p.mark(f"{pf_}_pw")
p.load(YK).push(ENEMY[-1]["k"]).emit("eq", f"jz {pf_}_qq", f"jmp {pf_}_st")
p.mark(f"{pf_}_qq")
p.load(YRQ).emit(f"jz {pf_}_nx")
if CITYRUN:                                                      # (...and which: three in four a body, the frame's hash and its slot)
    p.load(CITYF).emit(f"jz {pf_}_ck")
    p.load(spec.REG_FRAME).load(YK).push(7919).emit("mul", "add").push32(0x85EBCA6B).emit("mul", "shr 20").push(3).emit("and", f"jz {pf_}_nx")
    p.mark(f"{pf_}_ck")
p.addi(YRQ, -1)
p.mark(f"{pf_}_st")
if DEVIL:
    p.push(0).push(DVL).load(YK).emit("add", "storei")           # (stood anew: as it was grown)
# (its place and where it was: its mark; standing; facing south; whole; not held; every array of its cleared)
# P110 (the player: "enemies should not spawn right next to you"): a mark within PAL_CLEAR of him stands
# its body at the mark's other side of the room's middle instead -- the arc's radius is eight, so that is
# sixteen from the mark and at least ten from him
p.push(int(YMK)).load(YK).emit("shl 1", "add", "loadi").store(YSPX)
p.push(int(YMK) + 1).load(YK).emit("shl 1", "add", "loadi").store(YSPZ)
if CITYBOX:                                      # (CITYBOX: about the courtyard he fights in, not the block's middle)
    p.load(PAGEC).emit(f"jz {pf_}_cbo")
    p.load(YSPX).load(CZ_FX).emit("add").store(YSPX).load(YSPZ).load(CZ_FZ).emit("add").store(YSPZ)
    p.mark(f"{pf_}_cbo")
p.load(YSPX).load(PX).emit("sub", "dup", "mulq").load(YSPZ).load(PZ).emit("sub", "dup", "mulq", "add")
p.push32(int(PAL_CLEAR ** 2 * ONE)).emit("lt", f"jz {pf_}_far")
for c_, m_ in ((YSPX, PAL_MID[0]), (YSPZ, PAL_MID[1])):
    p.push32(2 * m_).load(c_).emit("sub").store(c_)
if CITYBOX:
    p.load(PAGEC).emit(f"jz {pf_}_cbr")
    p.load(YSPX).load(CZ_FX).emit("shl 1", "add").store(YSPX).load(YSPZ).load(CZ_FZ).emit("shl 1", "add").store(YSPZ)
    p.mark(f"{pf_}_cbr")
p.mark(f"{pf_}_far")
for o_ in (0, 2):
    p.load(YSPX).load(YAB).push(o_).emit("add", "storei")
    p.load(YSPZ).load(YAB).push(o_ + 1).emit("add", "storei")
for o_, v_ in ((4, LAB_FACE), (5, 1), (7, 0), (12, 0)):
    p.push(v_).load(YAB).push(o_).emit("add", "storei")
p.push(int(YHPF)).load(YK).emit("add", "loadi").load(YFLR).push(3).emit("sub", "maxi 0")   # (whole, and a quarter
p.push(int(YHPF)).load(YK).emit("add", "loadi", "mul", "shr 2", "add")                        # more a floor past six)
if TYRANT:                                 # (K6: the Tyrant's whole is doubled, and its third kept: his marks)
    p.load(YK).push(ENEMY[-1]["k"]).emit("eq", f"jz {pf_}_ty1")
    p.set(TYPH, 0).set(TYT, 0)
    if FILM:
        p.load(OLDF).emit(f"jz {pf_}_ty0", f"jmp {pf_}_ty1")
        p.mark(f"{pf_}_ty0")
    p.emit("shl 1", "dup").push(ONE // 3 + 1).emit("mulq").store(TYT)
    if J2:
        # J, THE SECOND: THE ROW, laid from the seed (a run one to five, two where he has thrown none; a next, or
        # the move after it of the first four). No seed: word 0 nothing, and he is the Tyrant he was.
        jc_ = p.label("jrow")
        p.set(JROW, 0).set(JPK, 0).set(JMASK, 0)
        if GARDEN:                                 # (THE GARDEN: this floor's seat, if the run has been dealt)
            p.set(GNOW, 0)
            p.load(GST).push(3).emit("eq", f"jz {jc_}_gx")
            p.load(YFLR).push(1).emit("sub", "maxi 0").store(GV)
            p.mark(f"{jc_}_gm")
            p.load(GV).push(10).emit("lt", f"jz {jc_}_gs", f"jmp {jc_}_gt")
            p.mark(f"{jc_}_gs")
            p.load(GV).push(10).emit("sub").store(GV).emit(f"jmp {jc_}_gm")
            p.mark(f"{jc_}_gt")
            p.push(GSEATS).load(GV).emit("add", "loadi").store(GNOW)
            p.mark(f"{jc_}_gx")
        p.load(JSEED).push32(J_MAGIC).emit("eq", f"jz {jc_}")
        p.set(JROW, 1)
        for i_ in range(7):
            p.load(JSEED + 1 + i_).emit(f"jz {jc_}_d{i_}")
            p.load(JSEED + 1 + i_).push(8).emit("add", "shr 4", "maxi 1", "mini 5").store(JROW + 1 + i_)
            p.load(JSEED + 8 + i_).emit("mini 6").store(JROW + 8 + i_).emit(f"jmp {jc_}_g{i_}")
            p.mark(f"{jc_}_d{i_}")
            p.set(JROW + 1 + i_, 2).set(JROW + 8 + i_, (i_ + 1) & 3)
            p.mark(f"{jc_}_g{i_}")
        p.mark(jc_)
    elif J_ON:
        # J: THE ROW. No seed: no strings (word 0 nothing), and he is the Tyrant he was.
        jc_ = p.label("jrow")
        p.set(JSCR, 0).set(JPK, 0)
        p.load(JSEED).push32(J_MAGIC).emit("eq", f"jz {jc_}")
        for i_ in range(4):
            # (n: his run of move i, a sixteenth's mean rounded, one to five -- two where he has thrown none;
            #  s: what he went to, or the next move round)
            p.load(JSEED + 1 + i_).emit(f"jz {jc_}_d{i_}")
            p.load(JSEED + 1 + i_).push(8).emit("add", "shr 4", "maxi 1", "mini 5").store(JA)
            p.load(JSEED + 8 + i_).emit("mini 6").store(JS2).emit(f"jmp {jc_}_g{i_}")
            p.mark(f"{jc_}_d{i_}")
            p.set(JA, 2).set(JS2, (i_ + 1) & 3)
            p.mark(f"{jc_}_g{i_}")
            if i_ == 3:                            # (THE BETRAYAL: half the run, and the blow he does not end on)
                p.load(JA).push(1).emit("add", "shr 1").store(JA)
                p.load(JS2).push(YMOVE["special"]).emit("eq", f"jz {jc_}_b")
                p.set(JS2, YMOVE["rear_uppercut"]).emit(f"jmp {jc_}_b2")
                p.mark(f"{jc_}_b")
                p.set(JS2, YMOVE["special"])
                p.mark(f"{jc_}_b2")
            p.push32(0xFFFFFFF).store(JW)
            p.load(JS2).push(i_).emit("eq", f"jz {jc_}_s{i_}", f"jmp {jc_}_r{i_}")
            p.mark(f"{jc_}_s{i_}")
            p.load(JW).emit("shl 4").load(JS2).emit("or").push32(0xFFFFFFF).emit("and").store(JW)
            p.mark(f"{jc_}_r{i_}")
            p.load(JW).emit("shl 4").push(i_).emit("or").push32(0xFFFFFFF).emit("and").store(JW)
            p.addi(JA, -1).load(JA).emit(f"jz {jc_}_e{i_}", f"jmp {jc_}_r{i_}")
            p.mark(f"{jc_}_e{i_}")
            p.load(JW).store(JSCR + i_)
        p.mark(jc_)
    p.mark(f"{pf_}_ty1")
p.load(YAB).push(6).emit("add", "storei")
p.set(YBR, 0)
p.mark(f"{pf_}_a")
p.push(0).push(int(YARRS)).load(YBR).emit("add", "loadi").load(YK).emit("add", "storei")
p.addi(YBR, 1).load(YBR).push(15).emit("lt", f"jz {pf_}_ad", f"jmp {pf_}_a")
p.mark(f"{pf_}_ad")
p.push(1).push(int(YAWK)).load(YK).emit("add", "storei")         # (awake: it comes for him from its mark)
p.mark(f"{pf_}_nx")
p.addi(YBJ, 1)
p.load(YBJ).push(len(ENEMY)).emit("lt", f"jz {pf_}", f"jmp {pf_}_s")
p.mark(pf_)
p.set(YSC, 0).set(YHC, 0)
if KIN_FLY:                                # (K3: in play; under the title's film, as it was)
    kf_ = p.label("kinflyon")
    p.set(KFON, 1).set(KFKEEP, FLY_KEEP).set(KFB, FLY_BOUNCE).set(KFC, 4)
    if FILM:
        p.load(OLDF).emit(f"jz {kf_}")
        p.set(KFON, 0).set(KFB, 0).set(KFC, 30)
        knob(p, "slide").store(KFKEEP)
    p.mark(kf_)
if BODY_ROWS:
    # (R1: a body's own frame -- along the floor, up and down, its lean, down or held or turning to him, and its
    # part in the fight -- seven copies of 184 words and a call, now one loop; what differs by its size is
    # three tables)
    assert YARD and STYLE and not REACTOR
    ROW_N2 = cart.data(Table([2 * e_["T"]["n"] for e_ in ENEMY]), "row_clk_wrap")
    ROW_HP = cart.data(Table([e_["chp"] for e_ in ENEMY]), "row_full_hp")
    ROW_TB = cart.data(Table([int(YTP) + YTPW * Y_TIERS.index(_ytier(e_)) for e_ in ENEMY]), "row_size_row")
    if GANG6_TRUE:
        # (GANG6=2: the cells of the elite's and the common's slots that make them a size -- each as built, and as the
        #  pawn's; the first is one that differs, the test of whether they are swapped)
        _pk_ = [e_["k"] for e_ in ENEMY if _ytier(e_) == "horde"][0]
        _inv_ = (1.0, 1.25, 1.6, 1.6, 1.6, 1.6, 1.0)
        _G6_SWAP = [(int(t_) + k_, (vf_(k_), vf_(_pk_))) for k_ in (0, 1) for t_, vf_ in (
            (ROW_TB, lambda i_: int(YTP) + YTPW * Y_TIERS.index(_ytier(ENEMY[i_]))),
            (ROW_HP, lambda i_: ENEMY[i_]["chp"]), (YHPF, lambda i_: ENEMY[i_]["chp"]),
            (INVM_T, lambda i_: int(_inv_[i_] * ONE)))]
        assert _G6_SWAP[0][1][0] != _G6_SWAP[0][1][1]
        _l6_ = "gang6back"
        p._out[_G6_AT:_G6_AT] = ([f"load {_G6_SWAP[0][0]}", f"push {_G6_SWAP[0][1][1]}", f"jne {_l6_}"] +
                                 [ln_ for t_, v_ in _G6_SWAP for ln_ in (f"push {v_[0]}", f"store {t_}")] + [f"{_l6_}:"])
    ea = p.label("labenemyr")

    def ald(arr):
        a_at(p, arr).emit("loadi")
        return p

    def ast(arr):                                              # ( v -- )
        a_at(p, arr).emit("storei")
        return p
    if J_ON:
        # J: THE SEED AND THE SEAM. j_seen (in the film's state) is what was seen of him last tick: his frame of the
        # swing, anim, ticks since a swing, how many of this move, which move.
        jt_ = p.label("jtick")
        if FILM:
            p.load(OLDF).emit(f"jz {jt_}_on", f"jmp {jt_}_x")
            p.mark(f"{jt_}_on")
        p.load(JPK).push(255).emit("and").store(JPF).load(JPK).emit("shr 8").push(15).emit("and").store(JPA)
        p.load(JPK).emit("shr 12").push(255).emit("and").store(JT).load(JPK).emit("shr 20").push(31).emit("and").store(JN)
        p.load(JPK).emit("shr 25").push(15).emit("and").store(JCUR)
        p.set(JSEAM, 0)
        p.load(JT).emit("push 1", "add", "mini 255").store(JT)
        p.load(ANIM).push(2).emit("eq")
        p.load(JPA).push(2).emit("eq", "push 1", "xor").load(AF).push(255).emit("and").load(JPF).emit("lt", "or", "and")
        p.load(F["mv"]).push(7).emit("lt", "and")
        p.load(ANIM).push(15).emit("and").store(JPA).load(AF).push(255).emit("and").store(JPF)
        p.emit(f"jz {jt_}_p")                                  # (no swing of his fists begun)
        if J2:                                                 # (SHOWN: this move, this floor)
            p.load(JMASK).push(JBIT).load(F["mv"]).emit("add", "loadi", "or").store(JMASK)
        p.load(F["mv"]).load(JCUR).emit("eq").load(JT).push(60).emit("lt", "and").load(JN).emit("push 0", "eq", "push 1", "xor", "and")
        p.emit(f"jz {jt_}_new")
        p.load(JN).emit("push 1", "add", "mini 31").store(JN).emit(f"jmp {jt_}_t")
        p.mark(f"{jt_}_new")
        p.load(JN).emit(f"jz {jt_}_1st")
        p.load(JT).push(60).emit("lt").store(JSEAM)            # (THE SEAM: he went straight from one move to another)
        p.load(FLM).emit(f"jz {jt_}_k", f"jmp {jt_}_1st")      # (a film playing: nothing of the seed is touched)
        p.mark(f"{jt_}_k")
        p.push(JSEED + 1).load(JCUR).emit("add").store(JI)
        p.load(JI).emit("loadi", f"jz {jt_}_i0")
        p.load(JI).emit("loadi", "dup", "shr 2", "sub").load(JN).emit("mini 12", "shl 2", "add").load(JI).emit("storei", f"jmp {jt_}_i1")
        p.mark(f"{jt_}_i0")
        p.load(JN).emit("mini 12", "shl 4").load(JI).emit("storei")
        p.mark(f"{jt_}_i1")
        p.load(JSEAM).emit(f"jz {jt_}_ns")
        p.load(F["mv"]).push(JSEED + 8).load(JCUR).emit("add", "storei")
        p.mark(f"{jt_}_ns")
        p.set(JDIRTY, 1).load(JRUNS).emit("push 1", "add", "mini 255").store(JRUNS)
        p.load(JRUNS).push(J_NEED).emit("lt", f"jz {jt_}_m", f"jmp {jt_}_1st")
        p.mark(f"{jt_}_m")
        p.push32(J_MAGIC).store(JSEED)                         # (enough of him seen: it is a seed)
        p.mark(f"{jt_}_1st")
        p.load(F["mv"]).store(JCUR).set(JN, 1)
        p.mark(f"{jt_}_t")
        p.set(JT, 0)
        p.mark(f"{jt_}_p")
        p.load(JPF).load(JPA).emit("shl 8", "or").load(JT).emit("shl 12", "or").load(JN).emit("shl 20", "or")
        p.load(JCUR).emit("shl 25", "or").store(JPK)
        if not J2:
            p.load(JSEAM).load(JSCR).emit("push 0", "eq", "push 1", "xor", "and", f"jz {jt_}_x")
            p.set(int(YCD) + ENEMY[-1]["k"], 0)                # (...and the Tyrant's wait is over)
        p.mark(f"{jt_}_x")
        if J2:
            # THE GLASS: material 2 by the pool's rise (the table's second row rewritten when the rise changes)
            jg_ = p.label("jglass")
            _jrise = (lambda: (p.load(INH_P), _gin(p, 4), p.emit("push 1", "xor", "mul"))) if GARDEN else (lambda: p.load(INH_P))
            _jrise()                               # (SEL: sealed -- the room's, whatever the pool has come to)
            p.load(JRISE).emit("eq", f"jz {jg_}_c", f"jmp {jg_}")
            p.mark(f"{jg_}_c")
            _jrise()
            p.store(JRISE).set(JI, 0)
            p.mark(f"{jg_}_l")
            p.push(int(J_CURVES)).load(JRISE).emit("mini 2", "shl 5", "add").load(JI).emit("add", "loadi")
            p.push(int(MAT_T) + 32).load(JI).emit("add", "storei")
            p.addi(JI, 1).load(JI).push(32).emit("lt", f"jz {jg_}", f"jmp {jg_}_l")
            p.mark(jg_)
    if INHERIT:                                                # (the pool: last frame's count, to this frame's rise)
        p.load(INH_N).emit(f"jz {ea}_i0")
        p.load(INH_N0).load(INH_N).emit("lt", f"jz {ea}_i1")
        p.load(INH_N).store(INH_N0).emit(f"jmp {ea}_i1")
        p.mark(f"{ea}_i0")
        p.set(INH_N0, 0)
        p.mark(f"{ea}_i1")
        p.load(INH_N).emit("shl 1").load(INH_N0).push(1).emit("add", "lt")
        p.load(INH_N).emit("shl 2").load(INH_N0).push(1).emit("add", "lt", "add")
        p.load(INH_N).emit(f"jz {ea}_i3", f"jmp {ea}_i4")      # (nobody stood last frame: a floor's first -- no rise)
        p.mark(f"{ea}_i3")
        p.emit("drop").push(0)
        p.mark(f"{ea}_i4")
        if FILM:
            p.load(OLDF).emit(f"jz {ea}_i2")
            p.emit("drop").push(0)
            p.mark(f"{ea}_i2")
        p.store(INH_P).set(INH_N, 0)
    p.set(ER_K, 0)
    p.mark(f"{ea}_l")
    p.push(int(YREC)).load(ER_K).emit("add", "loadi").store(ER_R)
    r_ld(p, "st").emit(f"jz {ea}_ai")
    r_ld(p, "clk").push(1).emit("add", "dup")
    r_st(p, "clk")
    p.push(int(ROW_N2)).load(ER_K).emit("add", "loadi", "lt", f"jz {ea}_cw", f"jmp {ea}_c")
    p.mark(f"{ea}_cw")
    r_set(p, "clk", 0)
    p.mark(f"{ea}_c")
    ald(EVX)
    ald(EVZ).emit("or", f"jz {ea}_still")
    p.load(ER_K).store(YK).load(ER_R).store(YAB)
    if KIN_FLY:
        p.load(KFKEEP).store(KFK)
        ald(EVX).emit("abs")
        ald(EVZ).emit("abs", "add").push(FLY_V).emit("lt", f"jz {ea}_fk")
        knob(p, "slide").store(KFK)
        p.mark(f"{ea}_fk")
    for o_ in (0, 1):
        r_ld(p, "pos", o_)
        r_st(p, "old", o_)
    for o_, arr in ((0, EVX), (1, EVZ)):
        r_ld(p, "pos", o_)
        ald(arr).emit("add")
        r_st(p, "pos", o_)
    p.load(ER_R).store(KP["p"])
    r_at(p, "old").store(KP["o"]).emit(f"call {L_KIA}")
    for o_, arr in ((0, EVX), (1, EVZ)):
        r_ld(p, "pos", o_)
        r_ld(p, "old", o_).emit("eq", f"jz {ea}_m{o_}")
        ald(arr).emit(f"call {L_SLAM}")
        if KIN_FLY:
            p.push(0)
            ald(arr).load(KFB).emit("mulq", "sub")
            ast(arr)
        else:
            p.push(0)
            ast(arr)
        p.mark(f"{ea}_m{o_}")
        ald(arr)
        (p.load(KFK) if KIN_FLY else knob(p, "slide")).emit("mulq", "dup")
        ast(arr)
        p.emit("dup").push(0).emit("lt", f"jz {ea}_p{o_}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{ea}_p{o_}")
        p.push(48).emit("lt", f"jz {ea}_k{o_}")
        p.push(0)
        ast(arr)
        p.mark(f"{ea}_k{o_}")
    p.emit(f"call {L_BUMP}")
    p.mark(f"{ea}_still")
    ald(EY)
    ald(EVY).emit("or", f"jz {ea}_gr")
    ald(EVY)
    knob(p, "egrav").emit("sub")
    ast(EVY)
    ald(EY)
    ald(EVY).emit("add", "dup")
    ast(EY)
    p.push(1).emit("lt", f"jz {ea}_gr")
    p.push(0)
    ast(EY)
    p.push(0)
    ast(EVY)
    p.mark(f"{ea}_gr")
    if KIN_AIR:
        p.load(KHG).emit(f"jz {ea}_kd")
        p.load(KHK).load(ER_K).emit("eq", f"jz {ea}_kd")
        ald(EVY).push(-KIN_DRIFT).emit("lt", f"jz {ea}_kd")
        p.push(-KIN_DRIFT)
        ast(EVY)
        p.mark(f"{ea}_kd")
    ald(ETL).emit(f"jz {ea}_nt")
    ald(ETL)
    ald(ETL).emit("shr 3").push(1).emit("add", "sub", "dup").push(0).emit("lt", f"jz {ea}_tp")
    p.emit("drop").push(0)
    p.mark(f"{ea}_tp")
    ast(ETL)
    p.mark(f"{ea}_nt")
    r_ld(p, "st").push(2).emit("eq", f"jz {ea}_up")
    r_ld(p, "t").push(1).emit("add")
    r_st(p, "t")
    p.load(ER_K).store(YK).load(ER_R).store(YAB).emit(f"call {L_YLIFE}")
    p.push(DOWN_FOR)
    r_ld(p, "t").emit("lt", f"jz {ea}_ai")
    r_set(p, "st", 1)
    r_set(p, "stun", 0)
    r_ld(p, "hp").push(1).emit("lt", f"jz {ea}_ai")
    p.push(int(ROW_HP)).load(ER_K).emit("add", "loadi")
    r_st(p, "hp").emit(f"jmp {ea}_ai")
    p.mark(f"{ea}_up")
    r_ld(p, "stun").emit(f"jz {ea}_free")
    r_ld(p, "stun").push(1).emit("sub")
    r_st(p, "stun").emit(f"jmp {ea}_ai")
    p.mark(f"{ea}_free")
    p.load(PX)
    r_ld(p, "pos").emit("sub").store(W["qx"]).load(PZ)
    r_ld(p, "pos", 1).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    p.load(F["brg"])
    r_ld(p, "yaw").emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    p.emit("dup").push(E_TURN).emit("swap", "lt", f"jz {ea}_t1")
    p.emit("drop").push(E_TURN)
    p.mark(f"{ea}_t1")
    p.emit("dup").push(-E_TURN).emit("lt", f"jz {ea}_t2")
    p.emit("drop").push(-E_TURN)
    p.mark(f"{ea}_t2")
    r_ld(p, "yaw").emit("add").push(1023).emit("and")
    r_st(p, "yaw")
    p.mark(f"{ea}_ai")
    p.load(ER_K).store(YK).load(ER_R).store(YAB).push(int(ROW_TB)).load(ER_K).emit("add", "loadi").store(YTB)
    if INHERIT:
        r_ld(p, "st").emit(f"jz {ea}_ih")
        r_ld(p, "hp").push(1).emit("lt", f"jz {ea}_ic", f"jmp {ea}_ih")
        p.mark(f"{ea}_ic")
        p.addi(INH_N, 1)
        p.load(INH_P).emit(f"jz {ea}_ih")
        _top = int(YTP) + 3 * YTPW
        p.load(YTB).load(INH_P).push(YTPW).emit("mul", "add", f"mini {_top}").store(INH_S)
        for o_ in range(YTPW):
            (p.load(INH_S) if o_ in (0, 1, 2, 4) else p.load(YTB)).push(o_).emit("add", "loadi").store(int(INH_ROW) + o_)
        p.push(int(INH_ROW)).store(YTB)
        p.mark(f"{ea}_ih")
    if TYRANT:
        # K6: THE TYRANT'S PHASE, each frame, from what he has left against the third of his whole (tyrant_third: kept
        # when he was stood; nothing under the cut film, or stood by a cart without this -- then he is as he was).
        # 3 less one for each mark he is still above. A phase BEGUN (not his standing up): the long flash, and standing
        # he staggers. Then the phase's row, made from the double's own; his weight; the least a blow leaves him.
        ty_ = p.label("tyrant")
        _tyw = int(INVM_T) + ENEMY[-1]["k"]
        p.load(ER_K).push(ENEMY[-1]["k"]).emit("eq", f"jz {ty_}")
        p.load(TYT).push(0).emit("eq")
        if FILM:
            p.load(OLDF).emit("or")
        p.emit(f"jz {ty_}_on")
        p.set(TYPH, 0).set(_tyw, ONE).emit(f"jmp {ty_}")
        p.mark(f"{ty_}_on")
        p.push(3).load(TYT)
        r_ld(p, "hp").emit("lt", "sub").load(TYT).emit("shl 1")
        r_ld(p, "hp").emit("lt", "sub")
        p.emit("dup").load(TYPH).emit("eq", f"jz {ty_}_c", f"jmp {ty_}_s")
        p.mark(f"{ty_}_c")
        p.load(TYPH).emit(f"jz {ty_}_f")
        r_set(p, "fl", TY_FLASH)
        r_ld(p, "st").push(1).emit("eq", f"jz {ty_}_f")
        r_ld(p, "stun").emit(f"maxi {TY_STAGGER}", "dup")
        r_st(p, "stun")
        a_at(p, YR0).emit("storei")
        p.load(F["shake"]).emit("maxi 12").store(F["shake"])
        p.mark(f"{ty_}_f")
        p.emit("dup").store(TYPH)
        p.mark(f"{ty_}_s")
        for typ_, (tyops_, inv_, least_, _rgb) in enumerate(TY_PHASE):
            if typ_ < 2:
                p.emit("dup").push(typ_ + 1).emit("eq", f"jz {ty_}_p{typ_}")
            p.emit("drop")
            for tyo_, op_ in enumerate(tyops_):
                p.load(int(YTP) + 3 * YTPW + tyo_).emit(*op_).store(int(TYROW) + tyo_)
            p.set(int(TYROW) + 5, int(TYSCR) + 4 * typ_).set(_tyw, int(inv_ * ONE))
            if least_ is None:
                p.load(TYT).push(1).emit("add").store(TYFL)
            else:
                p.set(TYFL, least_)
            if typ_ < 2:
                p.emit(f"jmp {ty_}_e")
                p.mark(f"{ty_}_p{typ_}")
        p.mark(f"{ty_}_e")
        if J_ON and not J2:                        # (J: with a seed composed, the row's strings are his)
            p.load(JSCR).emit(f"jz {ty_}_j")
            p.set(int(TYROW) + 5, JSCR)
            p.mark(f"{ty_}_j")
        p.load(int(YTP) + 3 * YTPW + 6).store(int(TYROW) + 6).push(int(TYROW)).store(YTB)
        if INHERIT:
            # (the player, 2026-12-11, asked whether the Tyrant should inherit: "inheritance". His row is the top one
            #  already, so what he takes is the pack's BEATS -- mine, of his word: at a rise of one his wait between
            #  strings is three quarters, at two a half)
            p.load(INH_P).emit(f"jz {ty_}_ih")
            p.load(int(TYROW) + 2).load(INH_P).push(1).emit("eq", f"jz {ty_}_i2")
            p.emit("dup", "shr 2", "sub", f"jmp {ty_}_is")
            p.mark(f"{ty_}_i2")
            p.emit("shr 1")
            p.mark(f"{ty_}_is")
            p.store(int(TYROW) + 2)
            p.mark(f"{ty_}_ih")
        p.mark(ty_)
    p.emit(f"call {L_YAI}")
    p.addi(ER_K, 1).load(ER_K).push(len(ENEMY)).emit("lt", f"jz {ea}_e", f"jmp {ea}_l")
    p.mark(f"{ea}_e")
for e_ in ([] if BODY_ROWS else ENEMY):
    ea = p.label("labenemy")
    k_ = e_["k"]
    ex_, ez_, vx_, vz_, ey_, vy_, tl_ = (int(e_["pos"]), int(e_["pos"]) + 1, int(EVX) + k_, int(EVZ) + k_, int(EY) + k_,
                                         int(EVY) + k_, int(ETL) + k_)
    p.load(e_["st"]).emit(f"jz {ea}")
    p.addi(e_["clk"], 1).load(e_["clk"]).push(2 * e_["T"]["n"]).emit("lt", f"jz {ea}_cw", f"jmp {ea}_c")
    p.mark(f"{ea}_cw")
    p.set(e_["clk"], 0)
    p.mark(f"{ea}_c")
    # along the floor
    p.load(vx_).load(vz_).emit("or", f"jz {ea}_still")
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB)
    if KIN_FLY:                                                       # (K3: sent hard, it keeps more of its speed)
        p.load(KFKEEP).store(KFK)
        p.load(vx_).emit("abs").load(vz_).emit("abs", "add").push(FLY_V).emit("lt", f"jz {ea}_fk")
        knob(p, "slide").store(KFK)
        p.mark(f"{ea}_fk")
    p.load(ex_).store(int(e_["old"])).load(ez_).store(int(e_["old"]) + 1)
    p.load(ex_).load(vx_).emit("add").store(ex_).load(ez_).load(vz_).emit("add").store(ez_)
    keep_in_arena(e_["pos"], int(e_["pos"]) + 1, e_["old"], int(e_["old"]) + 1)
    for c_, o_, v_ in ((ex_, int(e_["old"]), vx_), (ez_, int(e_["old"]) + 1, vz_)):
        p.load(c_).load(o_).emit("eq", f"jz {ea}_m{v_}")              # (a wall has that way: it stops)
        p.load(v_).emit(f"call {L_SLAM}")
        if KIN_FLY:                                                   # (K3: ...and it comes back off it)
            p.push(0).load(v_).load(KFB).emit("mulq", "sub").store(v_)
        else:
            p.set(v_, 0)
        p.mark(f"{ea}_m{v_}")
        p.load(v_)
        (p.load(KFK) if KIN_FLY else knob(p, "slide")).emit("mulq", "dup").store(v_)
        p.emit("dup").push(0).emit("lt", f"jz {ea}_p{v_}")
        p.push(0).emit("swap", "sub")
        p.mark(f"{ea}_p{v_}")
        p.push(48).emit("lt", f"jz {ea}_k{v_}")                        # (all but stopped: stopped)
        p.set(v_, 0)
        p.mark(f"{ea}_k{v_}")
    p.emit(f"call {L_BUMP}")
    p.mark(f"{ea}_still")
    # up and down
    p.load(ey_).load(vy_).emit("or", f"jz {ea}_gr")
    p.load(vy_)
    knob(p, "egrav").emit("sub").store(vy_)
    p.load(ey_).load(vy_).emit("add", "dup").store(ey_)
    p.push(1).emit("lt", f"jz {ea}_gr")
    p.set(ey_, 0).set(vy_, 0)
    p.mark(f"{ea}_gr")
    if KIN_AIR:                            # (K1: while he hangs, the body he threw up only drifts down)
        p.load(KHG).emit(f"jz {ea}_kd")
        p.load(KHK).push(k_).emit("eq", f"jz {ea}_kd")
        p.load(vy_).push(-KIN_DRIFT).emit("lt", f"jz {ea}_kd")
        p.set(vy_, -KIN_DRIFT)
        p.mark(f"{ea}_kd")
    # its lean comes back
    p.load(tl_).emit(f"jz {ea}_nt")
    p.load(tl_).load(tl_).emit("shr 3").push(1).emit("add", "sub", "dup").push(0).emit("lt", f"jz {ea}_tp")
    p.emit("drop").push(0)
    p.mark(f"{ea}_tp")
    p.store(tl_)
    p.mark(f"{ea}_nt")
    # down; held; or turning to face him
    p.load(e_["st"]).push(2).emit("eq", f"jz {ea}_up")
    p.addi(e_["t"], 1)
    p.set(YK, e_["k"]).push(int(e_["pos"])).store(YAB).emit(f"call {L_YLIFE}")
    p.push(DOWN_FOR).load(e_["t"]).emit("lt", f"jz {ea}")
    p.set(e_["st"], 1).set(e_["stun"], 0)                          # (P46: tripped, it gets up with what it had)
    p.load(e_["hp"]).push(1).emit("lt", f"jz {ea}")
    p.set(e_["hp"], e_["chp"]).emit(f"jmp {ea}")
    p.mark(f"{ea}_up")
    p.load(e_["stun"]).emit(f"jz {ea}_free")
    p.addi(e_["stun"], -1).emit(f"jmp {ea}")
    p.mark(f"{ea}_free")
    if EASE:                                                       # (EASE: walking far from him, it faces its way)
        p.load(e_["walk"]).push(2).emit("eq")
        if FILM:
            p.load(OLDF).emit("push 0", "eq", "and")
        p.emit(f"jz {ea}_ew", f"jmp {ea}")
        p.mark(f"{ea}_ew")
    p.load(PX).load(ex_).emit("sub").store(W["qx"]).load(PZ).load(ez_).emit("sub").store(W["qz"])
    p.emit(f"call {L_YAW}")
    p.load(F["brg"]).load(e_["yaw"]).emit("sub").push(512).emit("add").push(1023).emit("and").push(512).emit("sub")
    if EASE:                                                       # (...and every turn eases in)
        p.emit("dup", "shr 2")
        if FILM:
            p.load(OLDF).emit(f"jz {ea}_eq", "drop", f"jmp {ea}_eo")
            p.mark(f"{ea}_eq")
        p.emit("swap", "drop")
        p.mark(f"{ea}_eo")
    p.emit("dup").push(E_TURN).emit("swap", "lt", f"jz {ea}_t1")
    p.emit("drop").push(E_TURN)
    p.mark(f"{ea}_t1")
    p.emit("dup").push(-E_TURN).emit("lt", f"jz {ea}_t2")
    p.emit("drop").push(-E_TURN)
    p.mark(f"{ea}_t2")
    p.load(e_["yaw"]).emit("add").push(1023).emit("and").store(e_["yaw"])
    p.mark(ea)
    yard_ai(e_)
p.load(YSC).store(YSD).load(YHC).store(YHOT)
# THE CYLINDER: the mag knob's rounds. The last one gone, it is RELOAD
# frames before the gun is full again -- or a terminator thrown fills it
# at once (the launch): the fists load the gun.
rl_ = p.label("reload")
p.load(RLD).emit(f"jz {rl_}")
p.addi(RLD, -1)
p.load(RLD).emit(f"jz {rl_}_d", f"jmp {rl_}")
p.mark(f"{rl_}_d")
p.set(SHOTS, 0)
p.mark(rl_)
# THE BULLETS FLY in the fight's time (slowed, they are seen to), and
# land where the sight said they would
for k_, B_ in enumerate(BUL):
    nb = p.label("bul")
    p.load(B_["rem"]).emit(f"jz {nb}")
    p.load(B_["rem"]).push32(BULLET_V).emit("sub", "dup").push(1).emit("lt", f"jz {nb}_f")
    p.emit("drop").set(B_["rem"], 0)
    p.set(W["k"], k_).emit(f"call {L_LAND}", f"jmp {nb}")
    p.mark(f"{nb}_f")
    p.store(B_["rem"])
    p.mark(nb)

