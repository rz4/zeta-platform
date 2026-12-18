# ---- P6: THE TITLE -- the archive's own start screen, baked -----------------
# games/tnd/tools/tnd_title.py renders it with the archive itself at the panel's
# 320x288 (TEAR / NOT / DEMON in its gothic hand, the demonic Ns, the
# gash, the inverted cross, PRESS START; the menu cut to START, the one
# thing the port does). Here it is a BACKDROP PLATE: on the title the
# frame clears to it, nothing else is drawn, and the music keeps the
# archive's intro lock. ~136k clocks to read, on a screen with no fight.
_title = np.load(ROOT / "assets" / "tnd" / "title.npz")["img"].astype(np.int64)
if os.environ.get("TND_LAYER") == "15":
    # P101: THE PALACE'S START (the player: "no cutsceen just a more simple stylisized sexy start menu"). No flight, no
    # gothic sheet: the dark, the town's dusk rising out of the floor, TND large in bone with the N in blood, a blood
    # rule, and PRESS START. In the game's own blocky hand (forge.glyph_rects), so it is of a piece with the HUD.
    def _palace_title():
        H_, W_ = _title.shape[:2]
        img = np.zeros((H_, W_, 3), np.int64)
        yy = np.arange(H_)[:, None]
        t_ = np.clip((yy - 110) / (H_ - 110), 0, 1) ** 1.6                     # the dusk, rising from the floor
        for c_, (lo_, hi_) in enumerate(((6, 106), (4, 36), (8, 32))):
            img[:, :, c_] = (lo_ + (hi_ - lo_) * t_).astype(np.int64)

        def words(text_, x0_, y0_, sc_, cols_, gap_=1):
            x_ = x0_
            for i_, ch_ in enumerate(text_):
                if ch_ != " ":
                    for rx_, ry_, rw_, rh_ in glyph_rects(ch_):
                        img[y0_ + ry_ * sc_:y0_ + (ry_ + rh_) * sc_, x_ + rx_ * sc_:x_ + (rx_ + rw_) * sc_] = cols_[i_ % len(cols_)]
                x_ += (3 + gap_) * sc_
        BONE_, BLOOD_, ASH_ = (216, 207, 193), (214, 58, 54), (120, 112, 104)
        sc_ = 18
        w_ = 3 * 3 * sc_ + 2 * sc_
        words("TND", (W_ - w_) // 2, 38, sc_, (BONE_, BLOOD_, BONE_))
        img[38 + 5 * sc_ + 14:38 + 5 * sc_ + 16, 60:W_ - 60] = BLOOD_                       # the rule
        words("TEAR NOT DEMON", (W_ - 14 * 8 + 2) // 2, 38 + 5 * sc_ + 26, 2, (ASH_,))
        words("PRESS START", (W_ - 11 * 12 + 3) // 2, 192, 3, (BONE_,))
        return img
    _title = _palace_title()
# ASCENSION P1: IN THE PALACE THE TITLE'S PLATE IS NOT CARRIED (92,160 words of the far memory). Its start is the menu
# over his film (M3), and what the menu takes now BEGINS THE RUN -- the title stood between for a frame or two, or for
# five seconds if the press was a tap, asking for a second one. Down, A is the run again; the pause's LEAVE is the film.
NO_TITLE = (os.environ.get("TND_LAYER") == "15" and (ROOT / "assets" / "tnd" / "title_film.npz").is_file()
            and os.environ.get("TND_FILM", "1") != "0" and os.environ.get("TND_HUDPLATES", "1") != "0"
            and os.environ.get("TND_KEEPDEAD") != "1")
TITLE = (cart.cram(Table([0]), "title") if NO_TITLE else
         cart.cram(Plate([int(r >> 3) << 10 | int(g >> 3) << 5 | int(b >> 3)
                          for r, g, b in _title.reshape(-1, 3)],
                         [spec.ZFAR] * spec.BG_WORDS), "title"))
MODE = cart.data(Table([0]), "mode")             # 0 the title, 1 the fight
TT = cart.data(Table([1500]), "title_t")   # boots at ATTRACT: the intro first

# ---- P4: THE KEYS -- what the fight hit-tests (games/tnd/tools/tnd_extract.py) -----
# Archive axes (x fwd, y left, z up) to the cart's, Q16.16.
def zq(v):
    return [int(round(c * ONE)) for c in MZ @ np.asarray(v, float)]


PMN = ("jab", "cross", "lead_hook", "rear_hook", "special", "lead_uppercut",
       "rear_uppercut", "gun", "gun_charged")
DMN = ("cross", "lead_hook")
# a move row: startup, end of active, total, damage, head damage (x1.35),
# reach^2, hitstop, knock, lunge, its first pose in the bank, its fists
MROW = ("start", "endact", "total", "dmg", "dmgh", "reach2", "stop",
        "knock", "lunge", "pose", "lift", "air", "cancels", "style", "fist")
GRAV = 0.014                    # tear.py: the aerial system's own gravity
JUGGLE_PEAK = 2.0               # P18: a launched body's feet top out at a flip's peak
GRAVQ = int(round(GRAV * ONE))
AIR_FLOAT = int(round(0.12 * ONE))   # tear.py AIR_HIT_FLOAT
AIR_HANG = 26                        # tear.py AIR_HIT_HANG
MR = {k: i for i, k in enumerate(MROW)}


def move_rows(rows, fists, pose_of=None, cancels=None):
    out, fist_words, at = [], [], []
    for k, r in enumerate(rows):
        su, ac, rc, dmg, reach, stop, knock, lunge, lift, style = r
        at.append(len(fist_words))
        fist_words += [w for f in fists[k] for w in zq(f)]
        # a LAUNCHER keeps its target helpless the whole arc: up and down
        # is 2 lift / g frames, and a beat (tear.py _resolve_hits)
        # P18: THE JUGGLE'S HEIGHT is his jump's. The archive's 0.45 threw a
        # body seven units up, three times higher than any jump; a launcher
        # now peaks at JUGGLE_PEAK, where a flip (2.0) meets it chest-high
        if lift:
            lift = (2 * GRAV * JUGGLE_PEAK) ** 0.5
        air = int(2 * lift / GRAV) + 6 if lift else 0
        out.append([int(su), int(su + ac), int(su + ac + rc), int(dmg),
                    int(dmg * 1.35), int(round(reach ** 2 * ONE)), int(stop),
                    int(round(knock * ONE)), int(round(lunge * ONE)),
                    pose_of(k) if pose_of else 0, int(round(lift * ONE)), air,
                    cancels[k] if cancels else 0, int(style), 0])
    return out, fist_words, at


# THE CANCEL LATTICE (combat.py): in its RECOVERY, a move may be cut by a
# buffered move it lists -- a light punch by anything, a hook only by the
# launchers and the special, a launcher only by the special, the special
# by nothing. A bit per move id.
def _bits(*names):
    return sum(1 << PMN.index(n) for n in names)


# (combat.py's sets: the plain shot is in every one, the charged shot in
# none -- it is too slow to cancel into -- and it cancels only to the special)
_LIGHT = _bits(*(n for n in PMN if n != "gun_charged"))
_HOOK = _bits("lead_uppercut", "rear_uppercut", "gun", "special")
_UPPER = _bits("gun", "special")
CANCELS = {"jab": _LIGHT, "cross": _LIGHT, "lead_hook": _HOOK, "rear_hook": _HOOK,
           "special": 0, "lead_uppercut": _UPPER, "rear_uppercut": _UPPER,
           "gun": _LIGHT, "gun_charged": _bits("special")}
CANCELS = dict(CANCELS, lead_hook=0, rear_hook=0, lead_uppercut=0, rear_uppercut=0)   # is thrown, and ends


def _fist_path(k, n):
    """the fist's place on each active frame: the authored clip's own, where
    the layers play one (so the hit IS where the drawn fist is)"""
    if n in CLIP_OF and "P_" + CLIP_OF[n] in d.files:
        su, ac = int(DEM["p_moves"][k][0]), int(DEM["p_moves"][k][1])
        return d["P_" + CLIP_OF[n]][su:su + ac]
    return DEM["p_fist_" + n]


_pm, _pf, _pat = move_rows(DEM["p_moves"], [_fist_path(k, n) for k, n in enumerate(PMN)],
                           lambda k: base[PMN[k]], [CANCELS[n] for n in PMN])
BIT = cart.data(Table([1 << i for i in range(len(PMN))]), "bits", borrow="auto")
PFIST = cart.data(Table(_pf), "p_fists", borrow="auto")
for k, row in enumerate(_pm):
    row[MR["fist"]] = int(PFIST) + _pat[k]
PMT = cart.data(Table([w for r in _pm for w in r]), "p_moves", borrow="auto")
PKEY = cart.data(Table(zq(DEM["p_chin"]) + zq(DEM["p_gut"])), "p_keys", borrow="auto")
DKEY, DMT = [], []              # per build: its keypoints, its move rows
for i in range(3):
    rows, fw, at = move_rows(DEM["d_moves"], [DEM[f"b{i}_fist_{n}"] for n in DMN])
    DKEY.append(cart.data(Table(zq(DEM[f"b{i}_chin"]) + zq(DEM[f"b{i}_gut"]) + fw),
                          f"demon{i}_keys", borrow="auto"))
    for k, row in enumerate(rows):         # the builds differ only in reach
        row[MR["fist"]] = int(DKEY[i]) + 6 + at[k]   # of arm: their fists
    DMT.append(cart.data(Table([w for r in rows for w in r]), f"demon{i}_moves", borrow="auto"))
NMR = len(MROW)

# ---- the wave: three demons round the crossing, facing in (tear.py) -----
# A slot is a demon's whole state; the mind runs on a COPY of it (CUR), so
# its code exists once, not three times (IMEM is 4,096 words).
#   st  0 free (stand / walk / turn), 1 swinging, 2 hit (hitstun),
#       3 falling, 4 gone
DF = {f: k for k, f in enumerate(
    ("x", "z", "h8", "hp", "st", "mf", "mv", "ai", "wf", "mov", "alt", "cf",
     "hs", "stop", "vx", "vz", "con", "dt", "jt", "kp", "mt", "ox", "oz",
     "py", "vy", "aw"))}
NF = len(DF)
DMASS = [0.85 + 0.55 * b for b in (1.40, 0.85, 1.40)]   # tear.py: e.mass
DHP = 70
slots = []
for i in range(3):
    a = i * 2 * np.pi / 3 + 0.6                          # tear.py _spawn_wave
    ax, ay = np.cos(a) * 7.8, np.sin(a) * 7.8
    v = dict.fromkeys(DF, 0)
    v.update(x=int(round(-ay * ONE)), z=int(round(ax * ONE)),
             h8=(int(round((a + np.pi) * 1024 / (2 * np.pi))) & 1023) << 8,
             hp=DHP, wf=21 * i, cf=int(CLIPT) + CLIP0["idle"] * NPART,
             jt=int(DJT[i]), kp=int(DKEY[i]), mt=int(DMT[i]))
    slots += [v[f] for f in DF]
DS = cart.data(Table(slots), "demons")
RING = [(slots[d * NF + DF["x"]], slots[d * NF + DF["z"]]) for d in range(3)]
# A NEW WAVE IS THIS, FETCHED (P15). The image was 78 words of DMEM read
# only when a wave stands up -- so it lives in the segment now, and the
# mover brings it: the one frame's request that would have carried his
# pose carries the wave instead (he holds a pose a frame, as every clip
# already does at 30 Hz). The 78 words went to the sounds below.
SPAWN = cart.cram(Table(slots), "spawn")
CUR = cart.var("cur", NF)                        # the demon being thought
SPN = cart.var("spn")                            # P19: demons sent, to place
WOKE = cart.var("woke")                          # P19: the district's horde is up
LEASH_FOG = int(FOG_FULL * ONE)                  # beyond this on an axis: unseen
# ---- P20b: THE SWARM (the player: "the hordes should be overwhelming") ------
# Three demons are all the object list holds (a demon is twelve objects of
# 64). The horde around them is LESSER: one object each, a hunched charred
# thing lurching out of the haze, as many as N_IMP, that rushes him, rings
# him and claws -- and falls to any blow (a fist cleaves through all it
# meets; a shot drops every one on its line). The fog hides how little
# they are: the PS1's own trick. They come while a district is awake, more
# the deeper the district, and drop where they stand when it is cleared.
N_IMP = 0 if BASE else 8                     # (the base has no swarm, and needs its room)
IMP_F = {k: i for i, k in enumerate(("x", "z", "ox", "oz", "st", "t", "yaw"))}
IMPS = cart.var("imps", max(1, N_IMP) * len(IMP_F))   # st 0 none, 1 up, 2 falling
IACT = cart.var("imp_act")                           # his blow is live this frame
IMP_BASE = cart.data(Table([8 if SWARM_TEST else 4]), "imp_base")   # the first district's
                                                     # swarm (one more a district)
IMP_SPD = int(0.072 * ONE)                           # a lurch: faster than his walk
IMP_NEAR2 = int(0.95 ** 2 * ONE)                     # close enough: it stops
IMP_CLAW2 = int(1.35 ** 2 * ONE)                     # in reach of its claws
IMP_REACH2 = int(1.15 ** 2 * ONE)                    # in reach of his fist
IMP_DMG, IMP_CD = 4, 46                              # a claw, and its wait
IMP_FALL = 26                                        # frames it takes to go down
IMP_RING = 1.1                                       # they ring him, not stack
IMP_SPREAD = [int(round(a * 1024 / 360)) & 1023 for a in (-16, 16, -48, 48, -80, 80, -112, 112)]
IMP_STYLE = 3                                        # a lesser kill's style
IMP_LENS2 = int(2.5 ** 2 * ONE)                      # not drawn this near the lens
IMP_SCALE = 0.75                                     # three quarters of his height
IMP_HOME2 = int(10.0 ** 2 * ONE)                     # nearer than this, it goes for him


def imp(i, k):
    return int(IMPS) + i * len(IMP_F) + IMP_F[k]


def imp_mesh():
    """a lesser demon, hunched, horned, long-armed: archive space, facing +x"""
    b = Build()
    b.flat(0, 0.1, 0, 0.1, 0, (0, 0, 0))
    return b.mesh()
    BODY, LIMB, HORN, EYE = (54, 18, 16), (34, 12, 12), (120, 96, 78), (255, 92, 30)

    def beam(p0, p1, r0, r1, col):            # four sides between two squares
        p0, p1 = np.array(p0, float), np.array(p1, float)
        d = p1 - p0
        u = np.cross(d, (0, 0, 1.0)) if abs(d[2]) < 0.9 * np.linalg.norm(d) else np.array((0, 1.0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(u, d)
        w /= np.linalg.norm(w)
        ring = lambda c, r: [c + r * (a * u + bb * w) for a, bb in ((1, 1), (-1, 1), (-1, -1), (1, -1))]   # noqa: E731
        A, B = ring(p0, r0), ring(p1, r1)
        for k in range(4):
            q = [A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]]
            n = (q[0] + q[1] + q[2] + q[3]) / 4 - (p0 + p1) / 2
            b.quad(q, tuple(n), col)
    for sy in (-1, 1):
        beam((0.0, sy * 0.18, 0.0), (0.02, sy * 0.17, 0.62), 0.07, 0.10, LIMB)       # legs
        beam((0.30, sy * 0.40, 1.18), (0.72, sy * 0.46, 0.32), 0.08, 0.05, LIMB)     # arms
    # the torso, leaning in: a waist under broad shoulders thrown forward
    lo = [(-0.18, -0.26, 0.60), (0.18, -0.26, 0.60), (0.18, 0.26, 0.60), (-0.18, 0.26, 0.60)]
    hi = [(0.06, -0.40, 1.24), (0.46, -0.40, 1.24), (0.46, 0.40, 1.24), (0.06, 0.40, 1.24)]
    for k in range(4):
        q = [lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]]
        c = np.mean(np.array(q), 0) - np.array((0.13, 0, 0.92))
        b.quad(q, tuple(c), BODY)
    b.quad(hi, (0, 0, 1), BODY)
    b.box(0.36, 0.66, -0.15, 0.15, 1.14, 1.44, BODY,
          sides=((1, 0), (-1, 0), (0, 1), (0, -1)))                                # the head
    for sy in (-1, 1):                                                              # its eyes
        y0, y1 = sorted((sy * 0.04, sy * 0.11))
        b.quad([(0.67, y0, 1.30), (0.67, y1, 1.30), (0.67, y1, 1.37), (0.67, y0, 1.37)],
               (1, 0, 0), EYE)
        for n in ((1, 0, 0), (-1, 0, 0)):                                          # horns,
            b.quad([(0.50, sy * 0.08, 1.44), (0.58, sy * 0.14, 1.44),               # both
                    (0.30, sy * 0.34, 1.86), (0.30, sy * 0.33, 1.86)], n, HORN)      # faces
    b.v = [tuple(int(round(c * IMP_SCALE)) for c in v) for v in b.v]   # LESSER: smaller
    return b.mesh()


IMP_M = int(cart.data(imp_mesh(), "imp"))


def dslot(d, f):
    return int(DS) + d * NF + DF[f]




def cur(f):
    return int(CUR) + DF[f]


# THE QUARTER WAVE. A 1,024-word sine table for a function with two
# symmetries was the cheapest DMEM in the cart to give back: 257 words
# and a subroutine (sin_of) that folds the angle. It bought the demons.
QSIN = cart.data(Table([int(round(np.sin(i * 2 * np.pi / 1024) * ONE))
                        for i in range(257)]), "qsin")

PX, PZ, YAW = cart.var("px"), cart.var("pz"), cart.var("yaw")
ANIM, AF, POSE = cart.var("anim"), cart.var("af"), cart.var("pose")
CY = cart.var("cam_yaw")       # the camera's yaw, easing after his
IDLE = cart.var("idle_f")       # idle's own frame, WRAPPED -- never a
                                # modulo off REG_FRAME, whose cost would
                                # grow every frame for as long as you play
PV = cart.var("prevpad")
# THE STRIKE FACING (tear.py _aim_at_dpad): the body faces HEAD, which is
# the steering YAW except while a strike runs -- at its launch HEAD snaps
# to the D-pad's direction off the steering (forward ahead, left to the
# left, back spins and strikes behind, the diagonals between), the camera
# never sees it, and it reverts when the strike is done. Indexed by the
# pad's four direction bits (up 1, down 2, left 4, right 8).
HEAD = cart.var("head")


def _octant(bits):
    f = (1 if bits & 1 else 0) - (1 if bits & 2 else 0)
    t = (1 if bits & 4 else 0) - (1 if bits & 8 else 0)
    if not (f or t):
        return 0
    # a left turn RAISES yaw (forward is (-sin, cos); the archive's heading
    # maps to it one to one, and its left turn raises the heading). Until
    # 2026-11-20 both this and the tank turn had it backwards -- caught on
    # glass by the player, not by any gate.
    return int(round(np.arctan2(t, f) * 1024 / (2 * np.pi))) & 1023


OCTANT = cart.data(Table([_octant(b) for b in range(16)]), "octants", borrow="auto")
NOBJ = cart.var("nobj")

cart.boot(spec.CAM_Y, int(2.15 * ONE))           # the archive's follow height
cart.boot(spec.CAM_PITCH, 20)                    # ~0.12 rad DOWN: positive pitches down (the first cut had the sign backwards and put the horizon below centre)
cart.boot(spec.FOG_RGB, PAL_FOG if PALACE and PAL_NEON else 0x6A2420)   # the dusk the street dissolves into
cart.boot(spec.FOG_NEAR, int((1.5 if PALACE else FOG_FROM) * 512))   # P20b: the haze is HEAVY:
cart.boot(spec.FOG_SHIFT, 9 if PALACE else 10)                   # from 2, full at 2 + 32 = 34 (the
                                                # crossroads' was 15 to 47)

# ZNAME (the player, 2026-12-14: "can you also add the zeta boot movie at the start" -- and, told the film would not
# take city4 the old way (the game shelved whole behind it: 49,152 words of CRAM, 3,763 free): "this is a paging
# problem, i think in layers. paging can be very dynamic"). THE MACHINE'S NAME AS A PAGE: Z1's short film
# (carts/system/gen_face.py, FACE_SHORT -- the white out of black, Z Xi T on their chord, the A turning, the fade to
# black) is a program of its own in the cart's CRAM. The game's first frame (REG_FRAME 0, and never again) pages it
# in, with its cells, over the bottom of the pool; it plays; it puts back the pool's words and the registers it
# touched as the cart booted them, and pages the game in -- which then runs its first frame as it always did. The
# game is never copied: its program comes back from MAIN_PROG, the pause's own way home. TND_ZNAME=1.
ZNAME = PALACE and os.environ.get("TND_ZNAME") == "1"
ZNLOAD = False
if ZNAME:
    os.environ["FACE_SHORT"] = "1"
    _zs = _ilu.spec_from_file_location("gen_face_zn", ROOT / "carts" / "system" / "gen_face.py")
    ZF = _ilu.module_from_spec(_zs)
    _zs.loader.exec_module(ZF)
    assert ZF.SHORT and ZF.OFF > 0
    ZN_LO = cart._lo                             # (the pool's bottom: the film's cells, put back from ZN_KEEP)
    # ZNLOAD (the player, 2026-12-14, of the 353 black frames after the name: "Load during film"): the name's page runs
    # the boot's own HUD loader (_hud_step) under its film, one run a frame as the game would; the game's first frame
    # finds the runs that are left. The loader's buffers are the bottom of the state region (OUT, IN, then five cells),
    # so the name's cells go above them. TND_ZNLOAD=1.
    ZNLOAD = os.environ.get("TND_ZNLOAD") == "1"
    if ZNLOAD:
        ZN_LO = cart._lo + 2 * spec.DMA_MAX + 16
    ZN_AT = {"fr": 0, "tmp": 1, "tmp2": 2, "tw": 3, "rd": 4, "rf": 5}
    _zimg = [0] * 8
    ZN_AT["grade"] = len(_zimg); _zimg += [0] * spec.GRADE_WORDS
    ZN_AT["thresh"] = len(_zimg); _zimg += [0x0A0A0C, 0x0A0A0C] + [0xFFFFFF] * 30
    ZN_AT["fade"] = len(_zimg)
    _zimg += [w for k_ in range(8) for w in [0x0A0A0C, 0x0A0A0C] + [((0xFF * (7 - k_) // 7) * 0x010101)] * 30]
    ZN_AT["bell"] = len(_zimg); _zimg += ZF.bell_page()
    ZN_AT["atri"] = len(_zimg); _zimg += ZF.a_tri().words()
    _asp = [int(2 * 1024 * (1 - (1 - i_ / (ZF.ASP_N - 1)) ** 2)) % 1024 for i_ in range(ZF.ASP_N)]
    _asp[-1] = 0
    ZN_AT["aspin"] = len(_zimg); _zimg += _asp
    if CITYBOX:                                  # (CITYBOX's map painter: its cells, and each district's two inks --
        _c5 = lambda r_, g_, b_: int(r_) << 10 | int(g_) << 5 | int(b_)          #  a street's, and its field's -- 5:5:5)
        ZN_AT["mp"] = len(_zimg); _zimg += [0] * 20
        ZN_AT["mlit"] = len(_zimg); _zimg += [_c5(*(v_ * 0.62 + 2 for v_ in l_)) for l_ in CZ_LIGHT]
        ZN_AT["mfld"] = len(_zimg); _zimg += [_c5(*(v_ * 0.16 + 1 for v_ in l_)) for l_ in CZ_LIGHT]
        CZ_MBG = _c5(2, 3, 6)                                                      # (a block: the dark between)
    if ZNLOAD and os.environ.get("TND_HUDCARD") == "1":   # (HUDCARD: the card's block lands here, and its two counts)
        ZN_AT["hbuf"] = len(_zimg); _zimg += [0] * spec.SD_MAX
        ZN_AT["hk"] = len(_zimg); ZN_AT["hland"] = len(_zimg) + 1; _zimg += [0, 0]
    ZN_N = len(_zimg)
    assert ZN_N <= spec.DMA_MAX
    ZN_DATA = cart.cram(Table([spec.s32(int(v)) & spec.WORD_MASK for v in _zimg]), "zname_data")
    _ZN_KEEP_T = Table([0] * ZN_N)
    ZN_KEEP = cart.cram(_ZN_KEEP_T, "zname_keep")         # (the pool's words as the cart boots them: the end)
    ZN_DLN = 1 + spec.DL_STRIDE * sum(2 * len(s_) for s_ in ZF.GLYPHS)
    _ZN_DLK_T = Table([0] * ZN_DLN)
    ZN_DLK = cart.cram(_ZN_DLK_T, "zname_dl_keep")     # (the display list's words the name drew over)
    ZN_PAGE = (1664 if ZNLOAD else 1536) + (1024 if CITYBOX else 0)   # (ZNLOAD: the loader's 126 words; CITYBOX: the painter)
    _ZN_PROG_T = Table([0] * ZN_PAGE)
    ZN_PROG = cart.cram(_ZN_PROG_T, "zname_prog")
    print(f"zname: {ZN_N} cells at {ZN_LO}, {ZN_DLN} display-list words, a page of {ZN_PAGE}")

p = cart.program()
if ZNAME:                                        # (the very first words of the game: its first frame pages the name in)
    p.load(spec.REG_FRAME).emit("jz zname_go", "jmp zname_no")
    p.mark("zname_go")
    p.set(spec.DMA_SRC, int(ZN_DATA)).set(spec.DMA_DST, ZN_LO).set(spec.DMA_LEN, ZN_N).set(spec.DMA_GO, 1)
    p.set(spec.OVL_SRC, int(ZN_PROG)).set(spec.OVL_DST, 0).set(spec.OVL_LEN, ZN_PAGE).set(spec.OVL_GO, 1)
    p.set(spec.CO_BASE, 1)
    p.rect(0, 0, 0, spec.W - 1, spec.H - 1, 0x000000, 16)
    p.emit("halt")
    p.mark("zname_no")
P_GAME = p
L_SINE, L_ROT, L_FK = p.label("sine"), p.label("rot"), p.label("fk")
L_RSQRT = p.label("rsqrt")
L_TELE = p.label("tele")
L_VIS = p.label("vis")
L_ARENA = p.label("arena")
L_COPY, L_WPT, L_D2, L_DMIND = (p.label(k) for k in ("copy", "wpt", "d2", "dmind"))
L_TEXT = p.label("text")
W = {k: cart.var("w_" + k) for k in ("k", "bx", "bz", "c", "s", "x", "y", "z", "oy",
                                     "qx", "qy", "qz", "dc", "dg", "d2", "head",
                                     "dmg", "stop")}
# THE STREET IS THE ARENA (tear.py _in_arena, the movement clamp): the
# crossing square inside 10.6, and the two streets 7.1 either side of
# their centreline out to 40. A step that ends anywhere else keeps only
# what stays on -- for him and for the demons alike.
AR = {k: cart.var("ar_" + k) for k in ("x", "z", "ox", "oz", "u", "v")}
AR_W = int((CITY_LANE - 0.7) * ONE)    # how near a wall a body's centre comes
if PALACE and NARROW:
    # (A2: in an alley the width asked -- a body's, the lens's, a shot's: ar_w as its caller set it -- less what the
    # fronts came in by)
    assert BASE, "the palace's street test takes its width from ar_w"
    AW_IN = int(round((FAC - FAC_N) * ONE))
    AWE = cart.var("alley_half")
# P23 (the player: "can we step onto the side walk?"): in the base the
# street is his from wall to wall -- a body's centre comes 0.6 from a
# wall, over the curb and onto the sidewalk, and his feet step up it.
# The arena's width is a CELL here, because the lens asks the same
# question with a wider street (it may come 0.15 from a wall).
AR_W = int((FAC - 0.6) * ONE)
LENS_W = int((FAC - 0.15) * ONE)
AWC = cart.data(Table([AR_W]), "ar_w")
GYC = cart.var("curb_y")                 # how far up the curb his feet are
LDX, LDZ = cart.var("lens_dx"), cart.var("lens_dz")   # the lens's eased move off a wall


L_KIA = p.label("kia")
KP = {k: cart.var("kp_" + k) for k in ("p", "o", "x", "y")}  # where x (z next),
                                                     # where ox; (the arena's sides)


def keep_in_arena(xc, zc, ox, oz):
    """a step that leaves the street keeps whichever axis of it stays on
    -- the archive's own SLIDE (tear.py, the open-world clamp: the whole
    step, else x alone, else z alone, else none), so a wall is a wall you
    can run along rather than glue. (One subroutine through two pointers:
    every pair here sits x then z, ox then oz.)"""
    assert int(zc) == int(xc) + 1 and int(oz) == int(ox) + 1
    if LAB and int(xc) == int(PX):               # (P42: it is HE who asks -- a structure he is above is no wall)
        p.set(ARP, 1)
    p.push(int(xc)).store(KP["p"]).push(int(ox)).store(KP["o"])
    p.emit(f"call {L_KIA}")
    if LAB and int(xc) == int(PX):
        p.set(ARP, 0)


def _kia_sub():
    def get(ptr, k):
        p.load(KP[ptr])
        if k:
            p.push(k).emit("add")
        p.emit("loadi")

    def put_from(src, k):                              # *(p + k) = *(o + k)
        get("o", k)
        p.load(KP["p"])
        if k:
            p.push(k).emit("add")
        p.emit("storei")
    ok = p.label("kia")
    p.mark(L_KIA)
    get("p", 0); p.store(AR["x"]); get("p", 1); p.store(AR["z"])
    p.emit(f"call {L_ARENA}", f"jz {ok}_x", "ret")
    p.mark(f"{ok}_x")                                # x alone
    get("p", 0); p.store(AR["x"]); get("o", 1); p.store(AR["z"])
    p.emit(f"call {L_ARENA}", f"jz {ok}_z")
    put_from("o", 1); p.emit("ret")
    p.mark(f"{ok}_z")                                # z alone
    get("o", 0); p.store(AR["x"]); get("p", 1); p.store(AR["z"])
    p.emit(f"call {L_ARENA}", f"jz {ok}_n")
    put_from("o", 0); p.emit("ret")
    p.mark(f"{ok}_n")                                # neither
    put_from("o", 0); put_from("o", 1); p.emit("ret")
WALK = int(0.032 * ONE)                          # the archive's walk pace
CAMD = 3                                         # camera distance, units
L = {k: p.label(k) for k in ("free", "noa", "jab", "walk", "idle",
                             "anim", "pj", "pi", "pd", "iw")}


# TND_SINQ (docs/research/ZETA-N-BODIES.md H8): the quarter-wave sine as build 124's one instruction, `sinq QSIN`, where the
# routine was called -- the same value to the bit, a word for a word; the routine's scratch (qs_a, qs_i) unwritten.
SINQ = os.environ.get("TND_SINQ", "0") == "1"


def sin_of(q, plus=0, cell=None):
    """push sin(angle + plus) in Q16.16, through the quarter wave"""
    q.load(YAW if cell is None else cell)
    if plus:
        q.push(plus).emit("add")
    q.emit(f"sinq {int(QSIN)}" if SINQ else f"call {L_SINE}")   # (TND_SINQ: build 124's instruction, the same value)


# ---- THE BLOW, HEARD (sfx.meat_impact, on this machine's voices) -------------
# The archive builds an impact in four layers; three carry here, on three
# voices TND leaves free:
#   SLAP   noise stepping at a bright 12 kHz for the first 4 ms -- the
#          contact the ear places the blow by -- then, at sample 192
#          exactly (the EVENT LIST: sub-frame and bit-exact), the MEAT:
#          noise at a wet mid step, fast-decaying
#   THUMP  the triangle, its pitch FALLING as it fades (112 -> 74 Hz on a
#          head, 95 -> 58 on the body: heavy, not merely loud)
#   RING   the archive's metal partial as a thin pulse, a clang that dies
#          into the flesh within four frames
# A head shot is brighter and shorter (150 ms), the body darker and longer
# (190 ms): the same event at two weights.
def hz(f):
    return int(round(f * (1 << 24) / spec.SND_HZ))


SFX_N = 12                                       # frames: 190 ms, rounded up
SFX_SLAP = spec.SND_HZ * 4 // 1000               # sample 192
# The curves are a linear pitch fall and linear fades, so they are COMPUTED
# a frame at a time from six words a weight (a 144-word table, before
# DMEM ran out): ring inc, thump inc and its fall a frame, the thump's
# fade a frame (x256), the meat's inc, the thump's length.
SFXP = []
for head in (0, 1):
    n = 9 if head else 12
    f0, f1 = (112, 74) if head else (95, 58)
    meat, ring = (5200, 1900) if head else (3000, 1350)
    SFXP += [hz(ring), hz(f0), (hz(f1) - hz(f0)) // (n - 1), 15 * 256 // (n - 1),
             hz(meat), n]
SFX = cart.data(Table(SFXP), "sfx_blow", borrow="auto")
SFX_V = cart.data(Table(([3, 2, 1, 0] if SOUND_ON else [10, 6, 3, 1]) + [   # the ring's fade (X3: a third as loud: meat, not metal)
                         15, 13, 9, 5, 15, 12, 7, 3]), "sfx_vol", borrow="auto")   # the noise, body / head
SFX_MEAT = cart.data(Table([hz(3000), hz(5200)]), "sfx_meat", borrow="auto")
SFX_T = cart.data(Table([SFX_N]), "sfx_t")     # boots past its end: quiet
SFX_H, SFX_R = cart.var("sfx_h"), cart.var("sfx_r")


def sound_blow(head_cell):
    """start the blow from the top; head_cell holds 1 for a head shot"""
    p.set(SFX_T, 0)
    p.load(head_cell).store(SFX_H)



