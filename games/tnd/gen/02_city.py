# ---- P19: THE CITY (games/tnd/city.py; games/tnd/docs/TND-PORT.md P19) ---------------
# The crossroads is gone: the street is a CITY, Terminal Limit's generator
# ported -- a 16x16 tree of streets, districts in order toward the core, a
# plaza at each district's heart. No geometry streams. A node shows one of
# a few PIECES, each built once here and placed as an object at the node,
# turned a quarter turn at a time (yaw 768 is a clockwise quarter: N -> E).
#
# A PIECE is a 16 x 16 tile in nine cells -- the junction, four edges, four
# corners, cut at the facade line FAC either side of the centre. Each side
# of the node is CLOSED, an ARM (a street goes on) or OPEN (inside a plaza:
# the square goes on). The junction is street; an edge is street when its
# side is not closed; a corner only when both its sides are open. A wall
# stands wherever street meets block, facing the street, on a raised
# sidewalk. A wall is FRONTS -- cut where cells meet and mid-junction, each
# its own height, colour, shop and windows -- and a front at the tile's edge
# always stands H_EDGE, so a neighbour, whatever its piece, meets it flush.
import importlib.util as _ilu                                 # noqa: E402
_cs = _ilu.spec_from_file_location("tnd_city", Path(__file__).with_name("city.py"))
city = _ilu.module_from_spec(_cs)
sys.modules["tnd_city"] = city                # (its dataclass asks for itself)
_cs.loader.exec_module(city)
CITY_SEED = 666142
CITY = city.generate(16, CITY_SEED)
CS = CITY.size
WORLD = None
# P20: A TOWN, NOT A CANYON (the player, on glass: "still feels too
# spacious ... the streets need the sidewalks like in the original. it
# should feel more like a city, town ... a tighter experience, and feeling
# overwhelmed at times"). The tile halves to 16: a block a few seconds'
# walk, a plaza 25 across, the next corner always near. Urban design's
# measures of a street that holds you -- ENCLOSURE (walls as high as the
# street is wide, or higher), HUMAN SCALE (narrow fronts, a shop at the
# foot of each), TRANSPARENCY (lit windows), COMPLEXITY (no two fronts
# alike side by side) -- are what the pieces build now, on the crossroads'
# own raised sidewalks with their curbs.
TILE = 16.0                                  # = city.BLOCK's role, a power of two
TSH = 20                                     # a node is a shift: Q16 >> TSH
assert TILE * ONE == 1 << TSH
HT = TILE / 2
CITY_LANE = 3.4                              # the centreline to the curb
FAC = CITY_LANE + 1.3                        # the facade line: 9.4 wall to wall
CURB = 0.15                                  # the sidewalk stands this high
H_EDGE = 9.0                                 # every front at a tile's edge: so
                                             # neighbours always meet flush
H_IN = (6.5, 8.0, 11.5, 13.5)                # the fronts between
SHOP_H = 2.6                                 # a shop at the foot of every front
WROWS = ((3.7, 4.6), (6.5, 7.4))             # the floors' windows
# P20b: DARK, as the crossroads was (the player: "i still like the asthetic
# from the original, it should feel dark and demonic heavy fog") -- soot
# and old brick, and the only light is ember
TOWN = ((40, 26, 26), (48, 38, 36), (30, 26, 32), (54, 32, 26), (36, 30, 28))
SHOPS = ((176, 58, 26), (16, 14, 18), (44, 40, 40), (16, 14, 18), (40, 24, 20))   # ember, glass, shutter, glass, door
WIN_LIT, WIN_DARK = (196, 70, 30), (20, 18, 22)
PAL_NEON = PALACE and os.environ.get("TND_NEON", "0") == "1"   # (turned down: "i like the old red better")
PAL_FOG = 0x1A0A2A                            # (P120: ultraviolet, where it was the town's rust dusk)
if PAL_NEON:
    # P120: NEON GOTHIC (the player's direction, 2026-12-01, games/tnd/docs/TND-DIRECTION.md: "Blackened stone and polished
    # obsidian. Electrified crimson and magenta. Ultraviolet and deep violet illumination. Electric blue and cyan
    # machinery ... A crimson cathedral should feel fundamentally different from an ultraviolet industrial chamber").
    # The plaza is the first room given its own colours: the soot and old brick go black with violet in it, what
    # burned ember burns neon -- the shops magenta, the windows crimson, the lanterns cyan -- and the air it all
    # dissolves into is ultraviolet. Colours only: the same meshes, the same words. TND_NEON=0 is the palace before.
    TOWN = ((24, 18, 28), (30, 22, 34), (18, 15, 24), (34, 20, 30), (22, 18, 26))
    SHOPS = ((236, 34, 168), (16, 14, 18), (34, 30, 40), (16, 14, 18), (30, 18, 34))
    WIN_LIT, WIN_DARK = (255, 34, 74), (14, 12, 18)
CLOSED, ARMS, OPEN = 0, 1, 2
CSTEP = [CS, 1, -CS, -1]                     # N E S W, in node numbers


def node_sides(n):
    """(N, E, S, W) of node n: CLOSED, ARMS or OPEN"""
    x, y = CITY.xy(n)
    out = []
    for dx, dy, _ in city.DIRS:
        m = (x + dx) + (y + dy) * CS
        if not (0 <= x + dx < CS and 0 <= y + dy < CS) or m not in CITY.adj[n]:
            out.append(CLOSED)
        elif CITY.plaza[n] >= 0 and CITY.plaza[n] == CITY.plaza[m]:
            out.append(OPEN)
        else:
            out.append(ARMS)
    return tuple(out)


def canon(sides):
    """-> (the canonical sides, q): sides is canon turned q clockwise
    quarters, i.e. sides[(k + q) % 4] == canon[k]"""
    best = None
    for q in range(4):
        c = tuple(sides[(k + q) % 4] for k in range(4))
        if best is None or c < best[0]:
            best = (c, q)
    return best


def piece_build(sides):
    """the piece for canonical `sides`, in archive space round the node"""
    def walkable(cx, cy):
        if cx == 0 and cy == 0:
            return True
        if cy == 0:
            return sides[1 if cx > 0 else 3] != CLOSED
        if cx == 0:
            return sides[0 if cy > 0 else 2] != CLOSED
        return sides[0 if cy > 0 else 2] == OPEN and sides[1 if cx > 0 else 3] == OPEN
    span = {-1: (-HT, -FAC), 0: (-FAC, FAC), 1: (FAC, HT)}
    cells = [(cx, cy) for cx in (-1, 0, 1) for cy in (-1, 0, 1)]
    seed_ = sum(s_ * 3 ** k for k, s_ in enumerate(sides))
    # walls: (axis, at, lo, hi, normal sign); axis 0 = a wall of constant x
    # (normal along x), 1 = of constant y; the normal faces the street
    segs = {}
    for a in cells:
        if not walkable(*a):
            continue
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b_ = (a[0] + d[0], a[1] + d[1])
            if not (b_[0] in span and b_[1] in span) or walkable(*b_):
                continue
            if d[0]:
                key, (lo, hi) = (0, FAC * d[0], -d[0]), span[a[1]]
            else:
                key, (lo, hi) = (1, FAC * d[1], -d[1]), span[a[0]]
            segs.setdefault(key, []).append((lo, hi))
    walls = []
    for (axis, at, sgn), spans in sorted(segs.items()):
        spans.sort()
        cur = list(spans[0])
        for lo, hi in spans[1:] + [(None, None)]:
            if lo is not None and abs(lo - cur[1]) < 1e-6:
                cur[1] = hi
                continue
            walls.append((axis, at, cur[0], cur[1], sgn))
            if lo is not None:
                cur = [lo, hi]
    b = Build()

    def P(axis, at, u, z):
        return (at, u, z) if axis == 0 else (u, at, z)

    def nrm(axis, sgn):
        return (sgn, 0, 0) if axis == 0 else (0, sgn, 0)

    def pick(seq, *k):
        return seq[(seed_ * 7 + sum((i + 3) * int(round(v * 10)) for i, v in enumerate(k))) % len(seq)]
    walk_w = FAC - CITY_LANE
    for wi, (axis, at, lo, hi, sgn) in enumerate(walls):
        # THE FRONTS: cut where the cells meet; one at a tile's edge stands
        # H_EDGE, the rest vary. A front has its shop, and maybe a floor of
        # windows lit or dark (two, if it stands tall)
        cuts = sorted({lo, hi} | {c for c in (-FAC, FAC) if lo + 1e-6 < c < hi - 1e-6})
        fronts = []
        for u0, u1 in zip(cuts, cuts[1:]):
            edge = abs(u0 + HT) < 1e-6 or abs(u1 - HT) < 1e-6
            h = H_EDGE if edge else pick(H_IN, at, u0, sgn, wi)
            fronts.append((u0, u1, h, pick(TOWN, at, u0, sgn), pick(SHOPS, at, u1, sgn),
                           pick((WIN_LIT, None, WIN_LIT, None, None), u0, at, sgn, wi)))
        # (P22, the base: the first wall carries the lantern, and is cut
        # under it -- light is a thing the corners carry, so there must be
        # corners where the light is)
        ul = (lo + hi) / 2 if BASE and wi == 0 else None

        def ucut(u0, u1):
            return [u0, ul, u1] if ul is not None and u0 + 1e-6 < ul < u1 - 1e-6 else [u0, u1]
        for k, (u0, u1, h, col, shop, win) in enumerate(fronts):
            zs = [CURB, SHOP_H]
            if win is not None:
                zs += [z for r in WROWS[:1 if h < 11 else 2] for z in r]
            zs.append(h)
            for j, (z0, z1) in enumerate(zip(zs, zs[1:])):
                c = shop if j == 0 else (win if j % 2 == 0 else col)
                us = ucut(u0, u1)
                for ua, ub in zip(us, us[1:]):
                    b.quad([P(axis, at, ua, z0), P(axis, at, ub, z0),
                            P(axis, at, ub, z1), P(axis, at, ua, z1)], nrm(axis, sgn), c)
            # where the next front is lower, this one's side shows: a cap
            if k + 1 < len(fronts) and fronts[k + 1][2] != h:
                hn = fronts[k + 1][2]
                out = 1 if h > hn else -1
                n = (0, out, 0) if axis == 0 else (out, 0, 0)
                b.quad([P(axis, at, u1, min(h, hn)), P(axis, at - sgn * 3.0, u1, min(h, hn)),
                        P(axis, at - sgn * 3.0, u1, max(h, hn)), P(axis, at, u1, max(h, hn))],
                       n, col if h > hn else fronts[k + 1][3])
        # THE SIDEWALK at its foot, raised, with its curb to the road
        walk_at = at + sgn * walk_w              # (toward the street: the normal)
        scuts = sorted(set(cuts) | ({ul} if ul is not None else set()))
        if BASE and axis == 1:
            # (P24: at an inside corner two walls' sidewalks lay one on the
            # other. Unlit they were one colour and it did not show; lit,
            # each at its own level, they fought for every pixel -- and law
            # and silicon settled the fight differently. The wall across
            # gives the corner to the wall along.)
            s_lo = -CITY_LANE if abs(lo + FAC) < 1e-6 else lo
            s_hi = CITY_LANE if abs(hi - FAC) < 1e-6 else hi
            scuts = sorted({s_lo, s_hi} | {c for c in scuts if s_lo < c < s_hi})
        for u0, u1 in zip(scuts, scuts[1:]):       # (cut at its fronts: a long
            b.quad([P(axis, at, u0, CURB), P(axis, walk_at, u0, CURB),   # flat face's
                    P(axis, walk_at, u1, CURB), P(axis, at, u1, CURB)],  # depth over-
                   (0, 0, 1), SIDEWALK)                                    # reads, and
            b.quad([P(axis, walk_at, u0, 0.0), P(axis, walk_at, u1, 0.0),  # loses to the
                    P(axis, walk_at, u1, CURB), P(axis, walk_at, u0, CURB)],  # ground)
                   nrm(axis, sgn), CURB_C)
    # a jutting corner's pad joins its two sidewalks, curbed on both faces
    for cx, cy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        if walkable(cx, 0) and walkable(0, cy) and not walkable(cx, cy):
            x0, x1 = sorted((cx * CITY_LANE, cx * FAC))
            y0, y1 = sorted((cy * CITY_LANE, cy * FAC))
            b.flat(x0, x1, y0, y1, CURB, SIDEWALK)
            xl, yl = cx * CITY_LANE, cy * CITY_LANE
            b.quad([(xl, y0, 0), (xl, y1, 0), (xl, y1, CURB), (xl, y0, CURB)], (-cx, 0, 0), CURB_C)
            b.quad([(x0, yl, 0), (x1, yl, 0), (x1, yl, CURB), (x0, yl, CURB)], (0, -cy, 0), CURB_C)
    # A LANTERN on the first wall, at its middle, over the sidewalk: warm.
    # (A pool of light under it read as a patch of mud: a flat colour has
    # no falloff.)
    if walls:
        axis, at, lo, hi, sgn = walls[0]
        u = (lo + hi) / 2
        o0, o1 = at, at + sgn * 0.45

        def L3(o, uu, z):
            return P(axis, o, uu, z)
        for z0, z1, c in ((3.1, 3.5, LAMP_C),):
            b.quad([L3(o1, u - .22, z0), L3(o1, u + .22, z0), L3(o1, u + .22, z1),
                    L3(o1, u - .22, z1)], nrm(axis, sgn), c)
            b.quad([L3(o0, u - .22, z0), L3(o0, u + .22, z0), L3(o1, u + .22, z0),
                    L3(o1, u - .22, z0)], (0, 0, -1), c)
        b.lamp = np.array(L3(o1, u, 3.3), float)
        # (P22 tried the pool on the road again, as a lit fan: at a distance
        # it had its falloff at last, but the machine carries light across a
        # face in SCREEN space, and under the lens the fan was a flat pale
        # slab. The lantern lights its wall and the sidewalk under it.)
    return b


LIT_AMB0 = 13                    # P22: the level the town's own dark sits at (of 32)
LIT_GLOW, LIT_GLOW_R = 0.45, 1.6   # what a burning face throws on what is by it, and how far
LIT_LAMP, LIT_LAMP_R = 1.3, 2.4    # the lantern's, by the inverse square
LIT_WALK = 0.12                    # the sidewalks', everywhere the same


def _tri_dist(p_, tri):
    """the distance from p_ to a triangle, near enough: to its corners, the
    middles of its sides and its middle"""
    a_, b_, c_ = tri
    pts = (a_, b_, c_, (a_ + b_) / 2, (b_ + c_) / 2, (c_ + a_) / 2, (a_ + b_ + c_) / 3)
    return min(float(np.linalg.norm(p_ - q_)) for q_ in pts)


def piece_light(b):
    """P22, THE BASE IS LIT (spec.OBJ_LIT). The machine lights a vertex by
    its normal against ONE direction, and does not turn the normal with the
    object -- so with the light straight down, a vertex's 'normal' is simply
    HOW LIT IT IS, whatever way its piece is turned: (0, t * 127, 0) reads
    level = AMB + DIF * t. Baked here, a corner at a time:
      what BURNS (a lit shop, a lit floor, the lantern) has corners of its
        own, fully lit;
      every other corner takes the glow of the burning faces near it
        (falling off with distance), the lantern's light by the inverse
        square, and the street's own level, which lifts the foot of every
        wall a little -- so a shop's glow climbs the wall over it and lies
        on the sidewalk at its foot;
    Faces that do not burn are stored at their LIT colour (x 32 / AMB0), so
    in the town's dark they show as they did.
    -> the mesh, for the object list with OBJ_LIT"""
    _ns = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    burn = {rgb(shade(c_, n_)) for c_ in (SHOPS[0], WIN_LIT, LAMP_C) for n_ in _ns}
    # (P25: THE WALK IS ONE LEVEL EVERYWHERE. A level a face made each stretch
    # of sidewalk its own grey, and by a lit shop a pale one -- hard-edged
    # slabs along the bottom and sides of the screen wherever the walk ran
    # under the lens: the player's "visual graphics bugs on the edges of the
    # screen". The light is the walls'; the walk stays dark stone.)
    walk = {rgb(shade(c_, n_)) for c_ in (SIDEWALK, CURB_C) for n_ in _ns}
    V = [np.array(v_, float) / ONE for v_ in b.v]              # zeta; distances are the same
    lamp = getattr(b, "lamp", None)
    lampz = None if lamp is None else W(*lamp)
    fires = [[V[i] for i in fc[:3]] for fc in b.f if fc[3] in burn]
    t = []
    for i, p_ in enumerate(V):
        v_ = 0.10 * max(0.0, 1.0 - p_[1] / 5.0)
        if lampz is not None:
            v_ += LIT_LAMP / (1.0 + float(np.sum((p_ - lampz) ** 2)) / LIT_LAMP_R ** 2)
        if fires:
            dmin = min(_tri_dist(p_, tri) for tri in fires)
            v_ += LIT_GLOW / (1.0 + (dmin / LIT_GLOW_R) ** 2)
        t.append(min(0.85, v_))
    # ONE LEVEL A FACE (P24). The first lit base carried the light smoothly
    # across each face, corner to corner -- and where a face ran past the
    # lens and was cut by the near plane, it came out in patches of green
    # and pink. The machine steps a colour across a face from one corner in
    # 1/256ths of a level a pixel, each channel on its own; a cut face's
    # corner lies thousands of pixels off the screen, so each channel's
    # rounding had grown to whole levels by the time it reached the glass
    # (and law and silicon rounded apart: P22's open mismatch). A face whose
    # corners all carry ONE level has no step at all, and is exact. So each
    # face takes the mean of its corners' light, and corners are shared
    # only between faces at the same level.
    verts, key, tl, faces = [], {}, [], []
    gain = 32 / LIT_AMB0

    def vid(i, level):
        q = int(round(min(1.0, max(0.0, level)) * 127))
        if (i, q) not in key:
            key[i, q] = len(verts)
            verts.append(b.v[i])
            tl.append(q << 8)
        return key[i, q]
    fs = list(b.f)
    k = 0
    while k < len(fs):
        grp = [fs[k]]                          # a quad is two faces sharing a side
        if k + 1 < len(fs) and fs[k + 1][3] == fs[k][3] and len(set(fs[k][:3]) & set(fs[k + 1][:3])) == 2:
            grp.append(fs[k + 1])
        col = fs[k][3]
        if col in burn:
            level = 1.0
        elif col in walk:
            level = LIT_WALK
        else:
            cs = {i for fc in grp for i in fc[:3]}
            level = sum(t[i] for i in cs) / len(cs)
            ch = [min(255, int(((col >> sh) & 255) * gain)) for sh in (16, 8, 0)]
            col = ch[0] << 16 | ch[1] << 8 | ch[2]
        for a_, b_, c_, _ in grp:
            faces.append((vid(a_, level), vid(b_, level), vid(c_, level), col))
        k += len(grp)
    assert len(verts) <= spec.MESH_NV_MAX and len(faces) <= spec.MESH_NF_MAX, (len(verts), len(faces))
    return Mesh([c for v_ in verts for c in v_], faces, colors=tl)


CURB_C, LAMP_C = (104, 100, 100), (255, 128, 52)
if PAL_NEON:
    CURB_C, LAMP_C = (70, 60, 84), (40, 224, 255)
SIDEWALK, CURB_C = ((40, 34, 48), (70, 60, 84)) if PAL_NEON else ((80, 74, 76), (90, 84, 86))
# (P25: and dark glass is not a hole -- under the grade (16, 14, 18) was
# a black rectangle in the wall)
SHOPS = tuple((30, 27, 34) if c_ == (16, 14, 18) else c_ for c_ in SHOPS)
SIDES = [node_sides(n) for n in range(CS * CS)]
KINDS = sorted({canon(s)[0] for s in SIDES})
PIECE_M = []
# W1 (games/tnd/docs/TND-WORLD-STREAM.md; the player, 2026-12-03, of the town lit and unlit side by side: "unlit if fine"): THE
# PALACE'S TOWN IS DRAWN FROM THE FAR MEMORY (spec.OBJ_CART) -- seven meshes, 4,132 words of data memory that were
# there whether or not a piece was in sight, are seven descriptors of five. A cart mesh is not lit: each face is
# stored at the colour the light AT REST gives it (the law's own sum, spec.light_of; amb 13, dif 20 -- 97% of his
# frames), so a flash and the gutter's flicker no longer touch the town. And its corners are no longer split by
# their light: 466 vertices where the lit meshes had 770. TND_TOWNLIT=1: the lit meshes, as it was.
TOWN_CART = PALACE and os.environ.get("TND_TOWNLIT") != "1"
PIECE_FAR, PIECE_NV = {}, {}      # (a piece's descriptor: its plain form in data memory; its vertices and faces)
TOWN_NEAR = 24.0                 # (a piece whose middle is nearer the lens than this is listed before the rest)


def _town_cart(m_, name_, plain_=False, borrow_=None, words_=False):
    """a lit piece (piece_light's mesh) as a cart mesh at the resting light: its descriptor's place. plain_: as a
    mesh of data memory, flat, at the same colours"""
    rest_ = [0] * spec.DMEM_WORDS
    rest_[spec.LIGHT_DIR], rest_[spec.LIGHT_AMB], rest_[spec.LIGHT_DIF] = 0x007F00, LIT_AMB0, 33 - LIT_AMB0
    sh_, at_, vs_, fs_, cs_, pf_ = 5, {}, [], [], [], []
    _ns = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    lamp_ = {rgb(shade(LAMP_C, n_)) for n_ in _ns}
    for a_, b_, c_, col_ in m_.faces:
        # (the plain form: the fronts and their caps, as they are; not the walk, its curb, a corner's pad, the lantern)
        if plain_ and (col_ in lamp_ or max(m_.verts[3 * i_ + 1] for i_ in (a_, b_, c_)) <= int(round(CURB * ONE)) + 1):
            continue
        tri_ = []
        for i_ in (a_, b_, c_):
            v_ = tuple(int(x_) for x_ in m_.verts[3 * i_:3 * i_ + 3])
            if v_ not in at_:
                at_[v_] = len(vs_)
                vs_.append(v_)
            tri_.append(at_[v_])
        assert len({m_.colors[i_] for i_ in (a_, b_, c_)}) == 1, name_       # (one level a face: P24)
        lv_ = spec.light_of(m_.colors[a_], rest_)
        r8_, g8_, b8_ = (min(255, (((col_ >> s_) & 255) * lv_) >> 5) for s_ in (16, 8, 0))
        r_, g_, bl_ = r8_ >> 3, g8_ >> 3, b8_ >> 3
        fs_.append(tri_[0] | tri_[1] << 10 | tri_[2] << 20)
        cs_.append(r_ << 10 | g_ << 5 | bl_)
        tri_.append(r_ << 19 | g_ << 11 | bl_ << 3)              # (as the far memory's five bits come back)
        pf_.append(tuple(tri_))
    if plain_:
        return int(cart.data(Mesh([((c_ + (1 << sh_ >> 1)) >> sh_) << sh_ for v_ in vs_ for c_ in v_], pf_), name_))
    v16_ = [(c_ + (1 << sh_ >> 1)) >> sh_ for v_ in vs_ for c_ in v_]
    assert len(vs_) < 1024 and max(abs(c_) for c_ in v16_) < 32768, name_
    vw_ = _halves16(v16_)
    bank_ = int(cart.cram(Table(vw_ + _halves16(cs_)), name_ + "_far"))
    fa_ = int(cart.cram(Table(fs_), name_ + "_faces"))
    if words_:                                   # (its five words, for a table that is not data memory's own)
        return [len(vs_) | len(fs_) << 16, bank_, fa_, bank_ + len(vw_), sh_]
    d_ = int(cart.data(Table([len(vs_) | len(fs_) << 16, bank_, fa_, bank_ + len(vw_), sh_]), name_, borrow=borrow_))
    PIECE_NV[d_] = (len(vs_), len(fs_))
    return d_


# A2 (the player, of the alleys: "the alleys can be more narrow, or introduce a smaller alley like connecting between
# city rows"): AN ALLEY IS THE TOWN, NARROWER -- the same piece for its sides, its fronts drawn ALLEY_W wall to wall
# (the town's streets are 9.4), its walk a curb's width; where it meets a wider street, the step is a front (a cap).
ALLEY_W = float(os.environ.get("TND_ALLEY_W", "4.4"))
FAC_N, LANE_N = ALLEY_W / 2, ALLEY_W / 2 - 0.4


def piece_narrow(sides):
    """the piece for `sides` with its fronts ALLEY_W apart, and a front across each open side's end (FAC_N..FAC)"""
    global FAC, CITY_LANE
    keep_ = (FAC, CITY_LANE)
    FAC, CITY_LANE = FAC_N, LANE_N
    try:
        b_ = piece_build(sides)
    finally:
        FAC, CITY_LANE = keep_
    col_ = TOWN[sum(sides) % len(TOWN)]
    for k_, open_ in enumerate(sides):
        if open_ == CLOSED:
            continue
        for lo_, hi_ in ((FAC_N, FAC), (-FAC, -FAC_N)):
            if k_ in (1, 3):                               # (+x, -x: a cap of constant x, facing out)
                x_ = HT if k_ == 1 else -HT
                n_ = (1, 0, 0) if k_ == 1 else (-1, 0, 0)
                pts_ = [(x_, lo_, CURB), (x_, hi_, CURB), (x_, hi_, H_EDGE), (x_, lo_, H_EDGE)]
            else:                                          # (+y, -y)
                y_ = HT if k_ == 0 else -HT
                n_ = (0, 1, 0) if k_ == 0 else (0, -1, 0)
                pts_ = [(lo_, y_, CURB), (hi_, y_, CURB), (hi_, y_, H_EDGE), (lo_, y_, H_EDGE)]
            b_.quad(pts_, n_, col_)
    return b_


CITY_FACES = 0
# P77: THE YARD'S CART SHOWS THE CITY ONLY AT ITS TITLE, from the first plaza (world 0, 0: the corner its nodes
# share); in the hall he is off the map and nothing of it is listed. A piece is listed for his node, the nodes its
# streets reach, and the nodes theirs reach (CTILE, CRING): so the kinds that can ever be drawn are those within
# two streets of that plaza -- three are taken here, every gate open. The others are carried as nothing.
_title = {v for v in range(CS * CS) if CITY.plaza[v] == 0}
for _ in range(3):
    _title |= {n + CSTEP[k] for n in _title for k in range(4) if SIDES[n][k]}
YARD_KINDS = {canon(SIDES[n])[0] for n in _title}
# (CITYSEAM, the player of city9: "there are many places wherre the walls are missing rendering but the collision works"
#  -- the crossroads and the plaza's two-street corner were carried as nothing: no kind of the first plaza's. In the
#  whole city they stand at 7 and 12 nodes: built, as cart meshes, their plain forms the nearest kind's -- data memory
#  has none to spare -- and their descriptors where nothing's five words stood)
_CZ_ALL = os.environ.get("TND_CITYSEAM") == "1" and os.environ.get("TND_CITY") == "1"
for kd in KINDS:
    if LAYER == 13 and kd not in YARD_KINDS and not _CZ_ALL:
        PIECE_M.append(int(cart.data(Mesh([0.0, 0.0, 0.0], []), "piece_" + "".join(map(str, kd)))))
        continue
    _pb = piece_build(kd)
    CITY_FACES += len(_pb.f)
    if os.environ.get("TND_PIECES"):
        print("piece", kd, "v", len(_pb.v), "welded", len({tuple(v_) for v_ in _pb.v}), "lit", piece_light(_pb).nv if BASE else 0,
              "f", len(_pb.f), "words", 2 + 3 * len(_pb.v) + 2 * len(_pb.f))
    ms = _pb.meshes()
    assert len(ms) == 1, f"piece {kd} needs {len(ms)} meshes"
    if TOWN_CART:
        # (and each piece's PLAIN form, in data memory: its fronts and their caps, no walk, no lantern
        # -- what is drawn of a piece the frame's store has no room for)
        PIECE_M.append(_town_cart(piece_light(_pb), "piece_" + "".join(map(str, kd))))
        if LAYER == 13 and kd not in YARD_KINDS:                 # (_CZ_ALL: no plain form of its own -- the nearest's)
            continue
        PIECE_FAR[PIECE_M[-1]] = _town_cart(piece_light(_pb), "piece_" + "".join(map(str, kd)) + "_plain", True)
        continue
    PIECE_M.append(int(cart.data(piece_light(_pb) if BASE else ms[0],
                                 "piece_" + "".join(map(str, kd)))))
# CITYLOOK (the player, 2026-12-14: "spruce up the city, make it feel like a real city"; asked, "District looks, Taller,
# varied blocks, Lights and air, you can change the objects aready there, this is a futureistic space city in the TND lore.
# look at the lore as much as you can"). The lore (TND-DIRECTION 5, TND-TREE-OF-BLOOD's visual language): neon Gothic
# posthuman -- blackened stone and obsidian, bone, tarnished silver; neon a fundamental, not an accent; luminous
# inscriptions; monumental silhouettes; "different environments should possess distinct chromatic identities". THE
# CITY'S PIECES: the town's own, in a palette that takes a district's light -- obsidian and blackened stone, bone at the
# curb, every shopfront, lit window and lamp WHITE: the neon. Each node is drawn in its district's light (an object's
# tint, which only darkens: white becomes the district's neon, the stone its cast). Their descriptors are not data
# memory's: the city's blocks carry them, where its alleys' mouths were.
CITYLOOK = TOWN_CART and all(os.environ.get(k_) == "1" for k_ in ("TND_CITYPAGE", "TND_CITYSEAM", "TND_CITY"))
CZ_DESC = {}
# CITYTWIGS (the player, 2026-12-16: "the leafs become indoor rooms ... as you get to larger sectors then it expands to
# streets and court yards"; agreed, first: the streets narrow toward the dead ends): the city's tree peeled from its
# dead ends inward, a street node within N peels of one is drawn in its shape's NARROW form, its kind 16 on (the
# block's kind table moved into its alleys' words, unread on the city's page: the wide nine, the narrow at 16 on, their
# descriptors between); the trunk, the courtyards and their mouths wide. His walls the narrow piece's (as the Forge's
# alleys); the bodies' the street's. TND_CITYTWIGS=N; unset, as it was.
CZ_TWIGS = int(os.environ.get("TND_CITYTWIGS", "0"))
SECTORMAP = all(os.environ.get(k_) == "1" for k_ in ("TND_SECTORMAP", "TND_MAPMODE", "TND_FOGSWARM"))   # (below, at MAPMODE)
STREETMAP = SECTORMAP and os.environ.get("TND_STREETMAP") == "1"
FIELDS = STREETMAP and os.environ.get("TND_FIELDS") == "1"         # (the sectors' crossings closed by force fields)
# CITYLOCKS (the player's sector city, 2026-12-16: "certain passage ways are locked until you've gathered the needed keys
# for that sector", a lock "a combo of 3 kinds", keys "lying in sectors"): citysectors.cart_locks's locks on the fields --
# a locked field stays shut, to him and to them, until he holds its combo -- and its nine keys lying in the streets. The
# keys he holds are a word of the title film's freed data (FARSTATE: a 126 cart). TND_CITYLOCKS=1.
CITYLOCKS = FIELDS and os.environ.get("TND_CITYLOCKS") == "1"
assert not CITYLOCKS or os.environ.get("TND_FARSTATE") == "1", "CITYLOCKS keeps its keys in FARSTATE's words"
def _keys_short(g_, code_):
    """( -- short ): 1 if the keys he holds (KEYS, two bits a kind) fall short of the combo in code_, in any kind"""
    g_.push(0)
    for k_ in range(3):
        sh_ = (f"shr {2 * k_}",) if k_ else ()
        g_.load(KEYS).emit(*sh_).push(3).emit("and").load(code_).emit(*sh_).push(3).emit("and").emit("lt", "or")


# CITYSAVE (the player, 2026-12-18: "resident evil style we need saves and when you die you go to the start menu"): a
# save point in a ROOM of each region (a pedestal, the tell's outline); stood on, the game is written to the card -- the
# save point, his keys, the sectors he has been in. Dying in the city goes to the start menu; THE CITY then opens its own,
# CONTINUE (from that save point) and NEW GAME. TND_CITYSAVE=1 (on CITYLOCKS: a 126 cart).
CITYSAVE = CITYLOCKS and os.environ.get("TND_CITYSAVE") == "1"
# CSTATE (the player, 2026-12-18: "have it in C, so it works towards implementing Zeta games in C"): the city's keys and
# save points from games/tnd/c/citystate.c, compiled by zeta/zcc.py -- the same game. TND_CSTATE=1 (on CITYSAVE).
CSTATE = CITYSAVE and os.environ.get("TND_CSTATE") == "1"
CS_MOD = None
CS_MAGIC, CS_VER, CS_OFF, CS_VMAGIC, CS_VFAR = 0x544E4453, 1, 64, 0x5A17ED01, 0xF00000   # (slot 6, the film's file: words 64..79)


YAWM = 768 if CITYLOCKS else 1020                                  # (a box node's turn: CITYLOCKS's combo is in bits 10-15)
FIELD_OPEN = float(os.environ.get("TND_FIELD_OPEN", "9"))         # (open to the bodies while he is this near its middle)
FIELD_SINK = float(os.environ.get("TND_FIELD_SINK", "12"))        # (it begins to sink this near, gone some 7 nearer)   # (the whole city at its streets, a window of it about the cursor)
CZ_DESCN = {}
if CITYLOOK:
    _cz_keep = (TOWN, SHOPS, WIN_LIT, WIN_DARK, CURB_C, LAMP_C, SIDEWALK)
    TOWN = ((44, 44, 50), (58, 58, 64), (36, 36, 42), (70, 70, 76), (50, 50, 56))          # (blackened stone, obsidian)
    SHOPS = ((250, 250, 250), (26, 26, 30), (60, 60, 66), (26, 26, 30), (46, 46, 50))      # (the sign: neon; glass; shutter)
    WIN_LIT, WIN_DARK = (236, 236, 236), (14, 14, 18)
    CURB_C, LAMP_C, SIDEWALK = (150, 146, 138), (255, 255, 255), (40, 40, 46)                # (bone at the curb; the lamp)
    try:
        for kd in KINDS:
            CZ_DESC[kd] = _town_cart(piece_light(piece_build(kd)), "city_" + "".join(map(str, kd)), words_=True)
        if CZ_TWIGS:                     # (CITYTWIGS: the street shapes' narrow forms, in the city's own colours)
            for kd in KINDS:
                if OPEN not in kd:
                    CZ_DESCN[kd] = _town_cart(piece_light(piece_narrow(kd)), "cityn_" + "".join(map(str, kd)), words_=True)
    finally:
        TOWN, SHOPS, WIN_LIT, WIN_DARK, CURB_C, LAMP_C, SIDEWALK = _cz_keep
    # (each district's light: R G B levels of 31 -- crimson, magenta, ultraviolet, cyan, acid green, bone, electric
    #  blue -- and its air, darker, for the fog)
    CZ_LIGHT = [(31, 7, 9), (31, 8, 26), (17, 9, 31), (7, 28, 31), (15, 31, 9), (31, 29, 23), (9, 17, 31)]
    CZ_AIR = [0x4A1016, 0x3E1036, 0x221446, 0x0C2C38, 0x16320E, 0x34302A, 0x0E1C46]
# THE ORIGIN IS THE FIRST DISTRICT'S PLAZA: its centre (the corner its four
# nodes share) is world (0, 0), where the crossroads' square was -- so the
# fight begins in an open square half again as wide, the ring of three
# where it always stood.
PX0, PY0 = CITY.plazas[0]
assert CITY.district[PX0 + PY0 * CS] == 0
OXA = PX0 * TILE + HT                     # archive x of the origin, city-wise
OYA = PY0 * TILE + HT
# THE MAP, a word a node: its sides (2 bits each, N E S W from bit 0), the
# piece's yaw (bits 8-17), the piece (bits 18-22), its district (23-26)
# and the way to the core (bits 27-28: the side its next street toward the
# core leaves by -- the pointer's road)
_cd, _cp = city._bfs(CITY.adj, CITY.core)


def side_to(a, b):
    """the side of node a that node b lies through"""
    return CSTEP.index(b - a)


# ...and the way to its own district's plaza (bits 29-30): before the
# district's horde wakes, the pointer leads there
_pl_hop = [0] * (CS * CS)
for _d in range(CITY.districts()):
    _q = [v for v in range(CS * CS) if CITY.plaza[v] >= 0 and CITY.district[v] == _d]
    _seen = set(_q)
    for v in _q:
        for m_ in CITY.adj[v]:
            if m_ not in _seen and CITY.district[m_] == _d:
                _seen.add(m_)
                _pl_hop[m_] = side_to(m_, v)
                _q.append(m_)
CMAP_W = []
for n in range(CS * CS):
    kd, q = canon(SIDES[n])
    yaw = (1024 - 256 * q) & 1023
    w = sum(s << (2 * k) for k, s in enumerate(SIDES[n]))
    hop = side_to(n, _cp[n]) if _cp[n] >= 0 else 0
    CMAP_W.append(w | yaw << 8 | KINDS.index(kd) << 18 | CITY.district[n] << 23 | hop << 27
                  | _pl_hop[n] << 29)
# CITYBOX (the player, 2026-12-15: "the map itself is a puzzle box, 1 seed is a possible game setup"; "some places
# have higher enemy difficulty"; hot places "risks you choose to take"; "64x64"; "lets just try this out"): THE CITY'S
# PAGE WALKS A BIGGER CITY. games/tnd/citybox.py: the same maze 64 x 64, its run START to the CORE, hotspots off the
# run opened into plazas with their danger, calm plazas wherever a node would have none near. The Forge keeps CITY
# (its arenas are CITY's plazas); the city's blocks are cut from CITY2, each a 16 x 16 window of it about its plaza --
# what is off the map is a word with no sides. Default off; needs the city's own page. TND_CITYBOX=1.
CITYBOX = all(os.environ.get(k_) == "1" for k_ in ("TND_CITYBOX", "TND_CITYPAGE", "TND_CITYSEAM", "TND_CITY", "TND_ARENAS"))
CITY2 = SIDES2 = CMAP2_W = None
if CITYBOX:
    import importlib.util as _ilu2                            # noqa: E402
    _cb = _ilu2.spec_from_file_location("tnd_citybox", Path(__file__).with_name("citybox.py"))
    citybox = _ilu2.module_from_spec(_cb)
    _cb.loader.exec_module(citybox)
    CITY2 = citybox.generate(int(os.environ.get("TND_CITYBOX_SIZE", 64)), int(os.environ.get("TND_CITYBOX_SEED", CITY_SEED)))
    _S2 = CITY2.size

    def _sides2(n):
        x, y = CITY2.xy(n)
        out = []
        for dx, dy, _ in city.DIRS:
            m = (x + dx) + (y + dy) * _S2
            if not (0 <= x + dx < _S2 and 0 <= y + dy < _S2) or m not in CITY2.adj[n]:
                out.append(CLOSED)
            elif CITY2.plaza[n] >= 0 and CITY2.plaza[n] == CITY2.plaza[m]:
                out.append(OPEN)
            else:
                out.append(ARMS)
        return tuple(out)
    SIDES2 = [_sides2(n) for n in range(_S2 * _S2)]
    CZ_SEC, CZ_DOORS = citybox.sectors(CITY2)
    print(f"citybox: {len(set(CZ_SEC))} sectors, {len(CZ_DOORS)} doors (Terminal Limit's cut)")
    assert {canon(s)[0] for s in SIDES2} <= set(KINDS), "the box city has a piece the town never built"
    CZ_TWIG = set()
    if CZ_TWIGS:                         # (CITYTWIGS: peeled from the dead ends inward; a street's node within N peels)
        _deg = {n: len(CITY2.adj[n]) for n in range(_S2 * _S2)}
        _st = lambda n: CITY2.plaza[n] < 0 and OPEN not in SIDES2[n] and _deg[n] > 0
        _ring = [n for n in range(_S2 * _S2) if _st(n) and _deg[n] == 1]
        _gone = set()
        for _r in range(CZ_TWIGS):
            CZ_TWIG |= set(_ring)
            _gone |= set(_ring)
            _nx = []
            for n in _ring:
                for m in CITY2.adj[n]:
                    if m not in _gone and _st(m):
                        _deg[m] -= 1
                        if _deg[m] == 1:
                            _nx.append(m)
            _ring = _nx
        print(f"citytwigs: {len(CZ_TWIG)} of {sum(1 for n in range(_S2 * _S2) if _st(n))} street nodes narrow ({CZ_TWIGS} peels from the dead ends)")
        if os.environ.get("TND_SECWIDTH") == "1":
            # SECWIDTH (the player, 2026-12-18: "make a whole sector width be the same, so wide for all cells in a sector or
            # narrow for all cells in a sector"): the sector's class decides -- an ALLEY or a ROOM narrow at every node, a
            # STREET wide at every node (a courtyard is a plaza, as it was). citysectors' sectors, the fields' and the map's.
            import citysectors as _wcs
            _wc = _wcs.build(CITY2.size, CITY2.seed)
            CZ_TWIG = {n for n in range(_S2 * _S2) if _st(n) and _wc["cls"][_wc["lab"][n]] in (_wcs.ALLEY, _wcs.ROOM)}
            print(f"secwidth: {len(CZ_TWIG)} street nodes narrow, by their sectors' class "
                  f"({sum(1 for c_ in _wc['cls'] if c_ in (_wcs.ALLEY, _wcs.ROOM))} narrow sectors of {_wc['S']})")
    CMAP2_W = []
    if FIELDS:
        # (THE FORCE FIELDS -- the player's epiphany of 2026-12-16: "a transparent force field that closed off behind
        #  you ... the enemies began to crowd onto the sector's portal". A field stands at every street that crosses
        #  from one SECTOR to another -- the map's sectors, its seams -- so the door bits, north and east, are those
        #  crossings: no reader of the old doors is left in the play, and the old map's search is not reached.)
        import citysectors as _fcs
        _fcity = _fcs.build(CITY2.size, CITY2.seed)
        _flab = _fcity["lab"]
        LK_CODE, LK_KEYS = [0] * (_S2 * _S2), []
        if CITYLOCKS:
            LK_CODE, LK_KEYS, _lkc = _fcs.cart_locks(_fcity)
            print(f"citylocks: {sum(1 for c_ in LK_CODE if c_)} locked crossing nodes, {len(LK_KEYS)} keys {LK_KEYS}")
        SV_NODES = []
        if CITYSAVE:
            # (a save point a region: in its ROOM nearest the region's middle, at one of the room's dead ends -- a safe
            #  room's typewriter, as Resident Evil's)
            _kn = {n_ for n_, _ in LK_KEYS}
            for r_ in range(_fcity["nreg"]):
                ss_ = [s_ for s_ in range(_fcity["S"]) if _fcity["region"][s_] == r_]
                ns_ = [u_ for s_ in ss_ for u_ in _fcity["nodes"][s_]]
                mx_, my_ = sum(u_ % _S2 for u_ in ns_) / len(ns_), sum(u_ // _S2 for u_ in ns_) / len(ns_)
                ctr_ = lambda s_: (sum(u_ % _S2 for u_ in _fcity["nodes"][s_]) / len(_fcity["nodes"][s_]) - mx_) ** 2 + \
                                  (sum(u_ // _S2 for u_ in _fcity["nodes"][s_]) / len(_fcity["nodes"][s_]) - my_) ** 2
                rm_ = min((s_ for s_ in ss_ if _fcity["cls"][s_] == _fcs.ROOM), key=ctr_)
                en_ = [u_ for u_ in _fcity["nodes"][rm_] if len(CITY2.adj[u_]) == 1 and u_ not in _kn] or \
                      [u_ for u_ in _fcity["nodes"][rm_] if u_ not in _kn]
                SV_NODES.append(min(en_))
            print(f"citysave: save points at {SV_NODES}")
        CZ_DOORS = {frozenset((u_, v_)) for u_ in range(_S2 * _S2) for v_ in CITY2.adj[u_] if _flab[u_] != _flab[v_]}
        print(f"fields: {len(CZ_DOORS)} crossings between sectors")
    for n in range(_S2 * _S2):
        kd, q = canon(SIDES2[n])
        CMAP2_W.append(sum(s << (2 * k) for k, s in enumerate(SIDES2[n])) | ((1024 - 256 * q) & 1023) << 8
                       | (KINDS.index(kd) + (16 if n in CZ_TWIG else 0)) << 18 | CITY2.district[n] << 23 | (CITY2.plaza[n] + 1) << 26
                       | int(frozenset((n, n + _S2)) in CZ_DOORS) << 8 | int(frozenset((n, n + 1)) in CZ_DOORS) << 9
                       | (LK_CODE[n] << 10 if FIELDS else 0))
    # (CITYBOX's MAP, the player of city16: "i cant read the map well"; RE's status screen as the model, and "more
    #  couryards but not make them look so obvious in the map". A byte a node -- north, east, its district, a plaza's --
    #  four a word: the name's page paints from it, at boot, two images in the far memory: the city at eight pixels a
    #  node (the pause shows a window of it about him) and at four (L/R: the whole)
    _czmb = []
    for n in range(_S2 * _S2):
        x_, y_ = CITY2.xy(n)
        nb_ = int(y_ + 1 < _S2 and n + _S2 in CITY2.adj[n]) | int(x_ + 1 < _S2 and n + 1 in CITY2.adj[n]) << 1
        _czmb.append(nb_ | CITY2.district[n] << 2 | int(CITY2.plaza[n] >= 0) << 5)
    CZ_MAPC = cart.cram(Table([sum(_czmb[4 * i_ + j_] << 8 * j_ for j_ in range(4)) for i_ in range(len(_czmb) // 4)]), "city_box_streets")
    CZ_MAPFAR, CZ_OVFAR = 0x800000, 0x840000          # (the two images: 512 x 512, 256 x 256 -- nothing else is there)
    CZ_MAPZO = int(36.0 * ONE)                         # (the sector map's camera: no perspective, this depth -- its mark)
    print(f"citybox: {_S2}x{_S2}, run {len(CITY2.route)} nodes, {len(CITY2.plazas)} plazas ({len(CITY2.hot)} hot), "
          f"their danger {sorted(__import__('collections').Counter(CITY2.plaza_danger).items())}")
# START: the dead end at one end of the longest street, facing out of it
_sx, _sy = CITY.xy(CITY.start)
START_X = int(round(-(_sy * TILE - OYA) * ONE))
START_Z = int(round((_sx * TILE - OXA) * ONE))
_sk = next(k for k in range(4) if SIDES[CITY.start][k])
_fdx, _fdy, _ = city.DIRS[_sk]
START_YAW = int(round(np.arctan2(_fdy, _fdx) * 1024 / (2 * np.pi))) & 1023   # forward (-sin, cos) = (-dy, dx)
# THE GATES: the streets on the route where one district gives on to the
# next. Shut, a gate is a street whose map bits read CLOSED: the piece still
# shows the street, but the arena stops him at it and the walk draws nothing
# past it -- the gate's own wall stands there instead. Clearing district
# k - 1 opens gate k (its bits OR'd back in).
GATES = sorted((k, e) for e, k in CITY.gates.items())
_CMAP_OPEN = list(CMAP_W)                 # (THE CITY RUN: the map with every gate open -- its courtyards are left by the black)
NDIST = CITY.districts()
GT_W = []
for k, (a, b) in GATES:
    sa, sb = side_to(a, b), side_to(b, a)
    if CITY.district[a] > CITY.district[b]:
        a, b, sa, sb = b, a, sb, sa
    CMAP_W[a] &= ~(3 << 2 * sa)
    CMAP_W[b] &= ~(3 << 2 * sb)
    (ia, ja), (ib, jb) = CITY.xy(a), CITY.xy(b)
    # (standing where the street stops: just past the near junction -- a
    # shut side ends the street at the junction, not at the tile's edge)
    gax = ia * TILE - OXA + (ib - ia) * (FAC + 0.3)
    gay = ja * TILE - OYA + (jb - ja) * (FAC + 0.3)
    GT_W += [a, 1 << 2 * sa, b, 1 << 2 * sb, int(round(-gay * ONE)), int(round(gax * ONE)),
             0 if ia == ib else 256]
XR = 0
GT_N = 7
# ARENAS (the player, 2026-12-13: "start work on different arenas, these are essentially different types of arenas
# that will be woven into the city. on the forge every 10 levels transitions to a new arena"): see THE FORGE'S
# ARENAS below the plaza's tiles. Under it the map, the bound, the mouths and the town's rows are one block, declared there.
ARENAS = PALACE and os.environ.get("TND_ARENAS") == "1"
# THE CITY RUN (TND_CITY=1, over ARENAS; the player, 2026-12-13: "build me the city. the point is just to get to the other
# end by fighting a random set of enemies at each courtyard before proceeding"): see THE CITY RUN at the floor's end.
CITYRUN = ARENAS and os.environ.get("TND_CITY") == "1"
# CITYSEAM (the player, 2026-12-14: "the city needs to be fixed, I should be able to traverse it with the map and go through
# all the alleys, right now its not seemless and things jump to random places or roads arent as the map suggests"; asked:
# "Open fights", streets "Empty for now"): see THE CITY, SEAMLESS, after the arenas' block. TND_CITYSEAM=1.
CITYSEAM = CITYRUN and os.environ.get("TND_CITYSEAM") == "1"
# (the player, 2026-12-14, of city10: "i think a while back we made the roads more narrow, can we make them not narrow
#  again?" -- THE CITY'S STREETS WIDE: every street its town piece, 9.4 wall to wall, his width the town's, no mouths
#  at the plazas. The Forge's alleys (A2, his) as they are. TND_CITYNARROW=1: the alleys as they were.)
CZ_WIDE = CITYSEAM and os.environ.get("TND_CITYNARROW") != "1"
CITY_EXIT = 27.0                      # (out of a courtyard: this far down a street, either way from the middle)
CITY_IN = 12.0                        # (CITYSEAM: in a courtyard -- inside its plaza, this near its middle either way)
CITY_BLINK = 10                       # (the cut's black: D1's count -- 16ths of black, (n + 1) * 2 at most 16)
CMAP = cart.data(Table(CMAP_W), "city_map") if not ARENAS else None
# P42: THE LAB (the player: "an empty white room, with a green and white
# checker board, grey walls: tall, checker board white and grey. Then
# having one stationary clone of the player to fight. think about it as
# tuning the fighting in this cart. Able to load n number of tiered
# enemies. stationary for now. we want to work on how the weight works
# with how they will respond to hits ... make the room wide so at the
# wall we have platforming with some moving and some structures").
# The room is not the town's: a hall four tiles wide and two deep, north
# of it, its floor and walls drawn tile by tile and its bounds one test.
# u runs across it (east), v into it (north); he begins at its south.
HALL_X, HALL_Z = -(17 * TILE + HT - OYA), 8 * TILE - HT - OXA      # its middle, in zeta's x and z
HALL_U, HALL_V, HALL_H = 2 * TILE, TILE, 12.0                      # half its width, half its depth, its walls
# P102 (the player: "get the first plaza maybe slightly bigger"). THE PALACE IS THE TOWN'S FIRST PLAZA: its
# middle (world 0, 0: the corner its four nodes share) is the room's; the bound is the plaza's own four nodes,
# 32 by 32 -- the square, and its streets' mouths a few paces in before the haze closes them. Inside it the
# town's own fronts are its walls (the arena asks the city: below).
HALL_X, HALL_Z = 0.0, 0.0
HALL_U = HALL_V = HT * 2 + 6.0                                 # ("slightly bigger": six paces down each street)
LAB_EDGE = 0.6                                                     # how near a wall a body's middle comes
_GRN, _WHT, _GRY = (60, 190, 110), (232, 232, 226), (150, 150, 154)
# P101: THE PALACE IS THE TOWN'S COLOURS -- asphalt and its paler check underfoot, brick and its shadow for the
# walls and what stands in the room -- under the town's own dusk, DENSE (below). Not yet its first plaza: the
# same room, dressed.
_GRN, _WHT, _GRY = ((20, 17, 26), (34, 28, 40), (88, 26, 92)) if PAL_NEON else ((38, 34, 40), (58, 50, 54), (104, 38, 32))
BODY_W = round(float(np.ptp(to_zeta(d["V_idle"][0])[:, 0])), 2)   # his width: the unit a body's moves are counted in
# P48 (the player, 2026-11-23: "for the boxing I think we want an exact
# left right up down flip jump, not the double press one, this is to
# quick dodge maybe two units, the none boxing is a single unit dodge").
# A UNIT IS HIS OWN WIDTH (the reactor's check). The tank's dodge is ONE,
# in six frames; the boxer's A with a direction is a FLIP that way of
# TWO, at once, low and quick -- and each ends exactly there. The dodge
# knob is that unit's length (1.0: his width).

def lab_xz(u_, v_):
    return int(round((HALL_X - v_) * ONE)), int(round((HALL_Z + u_) * ONE))

def _lab_tile(west_, east_, south_):
    """a tile of the hall, about its middle: the floor's checks, the ceiling, and the walls it has"""
    b_ = Build()
    for i_ in range(4):
        for j_ in range(4):
            x0_, y0_ = -HT + 4 * i_, -HT + 4 * j_
            b_.quad([(x0_, y0_, 0.0), (x0_ + 4, y0_, 0.0), (x0_ + 4, y0_ + 4, 0.0), (x0_, y0_ + 4, 0.0)], (0, 0, 1),
                    _GRN if (i_ + j_) % 2 == 0 else _WHT)
    b_.quad([(-HT, -HT, HALL_H), (HT, -HT, HALL_H), (HT, HT, HALL_H), (-HT, HT, HALL_H)], (0, 0, -1), (10, 6, 10) if PALACE else _WHT)
    for on_, (ax_, at_, n_) in ((west_, (0, -HT, (1, 0, 0))), (east_, (0, HT, (-1, 0, 0))), (south_, (1, -HT, (0, 1, 0)))):
        if not on_:
            continue
        for i_ in range(4):
            for j_ in range(3):
                a0_, z0_ = -HT + 4 * i_, 4 * j_
                c_ = _WHT if (i_ + j_) % 2 == 0 else _GRY
                # (P101: the walls are the town's fronts -- shutters at the street, brick over them, the windows
                # dark but for the odd one still lit)
                lit_ = (i_ * 7 + j_ * 3 + west_ * 2 + east_ * 5 + south_) % 6 == 0
                c_ = ((44, 34, 38) if i_ % 2 else (36, 28, 32)) if j_ == 0 else \
                     ((168, 98, 44) if lit_ else (24, 16, 20)) if (i_ + j_) % 2 else (104, 38, 32) if j_ == 1 else (88, 30, 28)
                pts_ = [(at_, a0_, z0_), (at_, a0_ + 4, z0_), (at_, a0_ + 4, z0_ + 4), (at_, a0_, z0_ + 4)] if ax_ == 0 else \
                       [(a0_, at_, z0_), (a0_ + 4, at_, z0_), (a0_ + 4, at_, z0_ + 4), (a0_, at_, z0_ + 4)]
                b_.quad(pts_, n_, c_)
    assert len(b_.v) <= spec.MESH_NV_MAX and len(b_.f) <= spec.MESH_NF_MAX
    return int(cart.data(b_.mesh(), f"lab_tile{int(west_)}{int(east_)}{int(south_)}"))
_t_sw = _t_s = _t_se = None     #  894 words of data memory back)
# (the north row is the south row turned half round: the checks fall the same)
LAB_TILES = [(lab_xz(-24 + 16 * i_, -8), m_, 0) for i_, m_ in enumerate((_t_sw, _t_s, _t_s, _t_se))] + \
            [(lab_xz(-24 + 16 * i_, 8), m_, 512) for i_, m_ in enumerate((_t_se, _t_s, _t_s, _t_sw))]
# THE STRUCTURES along the north wall: (u0, u1, v0, v1, its top, how it moves)
PLATS = [(-32, -26, 10, 16, 0.8, None), (-26, -20, 10, 16, 1.6, None), (-20, -12, 10, 16, 2.4, None),
         (-12, 2, 13, 16, 2.4, None),                # a ledge along the wall
         (2, 6, 12, 15, 2.4, "u"),                   # it slides ten units east and back
         (20, 26, 10, 16, 4.0, "y"),                 # it rises from 0.4 to 4.0 and sinks
         (26, 32, 10, 16, 4.0, None)]                # ...to this one
PLATS = []                          # (the hall, whole; its structures are the park's rows, below)
# (P102: what is drawn is the town's own pieces, as its streets list them -- the plaza's four nodes and the
# twelve round them, each where the town has it, turned as the town turns it, lit as the town is lit)
LAB_TILES = []
if os.environ.get("TND_DUMP_TOWN"):              # (a map of the town about the plaza, for the desk)
    import json as _json
    _json.dump([dict(n=n_, cx=OYA - (n_ // CS) * TILE, cz=(n_ % CS) * TILE - OXA, sides=SIDES[n_], plaza=int(CITY.plaza[n_]))
                for n_ in range(CS * CS) if max(abs(OYA - (n_ // CS) * TILE), abs((n_ % CS) * TILE - OXA)) < 5 * TILE],
               open(os.environ["TND_DUMP_TOWN"], "w"))
# A1 (games/tnd/docs/TND-DIRECTION.md 13, the player: "in the alleys I could feel like how its narrower. could make it
# narrow alleys and the fog on the exits"; asked what first: "One alley area"): THE STREETS THAT LEAVE THE
# PLAZA, OPENED. The town's fronts were walls already (P102: the city's own test inside the bound); the
# bound cut each street five units past the plaza. Now the bound is the plaza's nodes and the nodes its
# streets reach, ALLEY_DEPTH of them out -- the square of each, kept LAB_EDGE in only where the street goes
# on into a node not opened (the fog is over it) -- and those nodes are drawn. TND_ALLEYS=0: as it was.
ALLEYS = os.environ.get("TND_ALLEYS") != "0"
ALLEY_DEPTH = 2
_nd = {(OYA - (n_ // CS) * TILE, (n_ % CS) * TILE - OXA): n_ for n_ in range(CS * CS)}
_step = ((-TILE, 0.0), (0.0, TILE), (TILE, 0.0), (0.0, -TILE))             # N, E, S, W in the world
_open = {k_: 0 for k_, n_ in _nd.items() if CITY.plaza[n_] >= 0 and max(abs(k_[0]), abs(k_[1])) < TILE}
_q = list(_open)
while _q and ALLEYS:
    k_ = _q.pop(0)
    for si_, (dx_, dz_) in enumerate(_step):
        nk_ = (k_[0] + dx_, k_[1] + dz_)
        if SIDES[_nd[k_]][si_] != CLOSED and nk_ in _nd and nk_ not in _open and _open[k_] < ALLEY_DEPTH:
            _open[nk_] = _open[k_] + 1
            _q.append(nk_)
ALLEY_NODES = sorted(_open)
# (and one node more is DRAWN past each opened street's end, not walked: the street goes on into the fog)
_seen = set(_open)
for k_ in ALLEY_NODES if ALLEYS else ():
    for si_, (dx_, dz_) in enumerate(_step):
        if SIDES[_nd[k_]][si_] != CLOSED and (k_[0] + dx_, k_[1] + dz_) in _nd:
            _seen.add((k_[0] + dx_, k_[1] + dz_))
ALLEY_NODES = sorted(ALLEY_NODES, key=lambda k_: (_open[k_] > 0, k_))     # (A2: the plaza's squares first)
ALLEY_NPL = sum(1 for k_ in ALLEY_NODES if _open[k_] == 0)
NARROW = ALLEYS and os.environ.get("TND_NARROW") != "0"
_narrow = ({k_ for k_ in _open if _open[k_] > 0} | (_seen - set(_open))) if NARROW else set()
_pn = {}
_PN_BORROW = False                    # (ARENAS: a narrow kind only another plaza needs -- its five words borrowed)
_PLAIN_ALT = {(1, 1, 1, 1): (0, 1, 1, 1), (1, 1, 2, 2): (0, 1, 2, 2)}   # (kinds with no plain form: the nearest's)

def _piece_n(kd_):
    if kd_ not in _pn:
        pb_ = piece_narrow(kd_)
        d_ = _town_cart(piece_light(pb_), "alley_" + "".join(map(str, kd_)), borrow_="auto" if _PN_BORROW else None)
        # (its plain form -- drawn only when the frame's store has no room, in the fog -- is the wide piece's:
        # data memory has no 200 words a kind to spare)
        PIECE_FAR[d_] = PIECE_FAR.get(PIECE_M[KINDS.index(kd_)]) or PIECE_FAR[PIECE_M[KINDS.index(_PLAIN_ALT.get(kd_, kd_))]]
        _pn[kd_] = d_
    return _pn[kd_]
_rects = []
for (cx_, cz_) in ALLEY_NODES:
    m_ = [-0.0625 if (cx_ + dx_, cz_ + dz_) in _open else LAB_EDGE for dx_, dz_ in _step]   # (open: a sixteenth
    #  over the shared edge -- a point ON it, the start's own line between the plaza's nodes, was in neither)
    _rects += [int(round((cx_ - HT + m_[0]) * ONE)), int(round((cx_ + HT - m_[2]) * ONE)),
               int(round((cz_ - HT + m_[3]) * ONE)), int(round((cz_ + HT - m_[1]) * ONE))]
ALLEY_T = cart.data(Table([w_ & 0xFFFFFFFF for w_ in _rects]), "alley_bound") if ALLEYS and not ARENAS else None
# (the player, 2026-12-08: "looks at the walls that are at the entrances of the narrow streets" -- a plaza's square is
#  open on the side a street leaves it, to its edge and as wide as the plaza, but the narrow street's mouth is a wall
#  there from its own front out to the plaza's: a body came right up to it, half inside. MOUTH: two boxes a mouth, on
#  the plaza's side, LAB_EDGE deep, outside the narrow street's own width -- out, for a body and for him; not the lens)
MOUTH = PALACE and ALLEYS and NARROW and os.environ.get("TND_MOUTH") == "1"
_mouth = []
for (cx_, cz_) in (ALLEY_NODES if MOUTH else ()):
    if _open[(cx_, cz_)] != 0:
        continue
    for dx_, dz_ in _step:
        nb_ = (cx_ + dx_, cz_ + dz_)
        if nb_ not in _open or _open[nb_] == 0 or nb_ not in _narrow:
            continue
        w_ = FAC_N - LAB_EDGE
        if dx_:
            b_ = cx_ + HT * (1 if dx_ > 0 else -1)
            a0_, a1_ = (b_ - LAB_EDGE, b_ + 0.1) if dx_ > 0 else (b_ - 0.1, b_ + LAB_EDGE)
            for l0_, l1_ in ((cz_ - HT - 0.1, cz_ - w_), (cz_ + w_, cz_ + HT + 0.1)):
                _mouth.append((a0_, a1_, l0_, l1_))
        else:
            b_ = cz_ + HT * (1 if dz_ > 0 else -1)
            a0_, a1_ = (b_ - LAB_EDGE, b_ + 0.1) if dz_ > 0 else (b_ - 0.1, b_ + LAB_EDGE)
            for l0_, l1_ in ((cx_ - HT - 0.1, cx_ - w_), (cx_ + w_, cx_ + HT + 0.1)):
                _mouth.append((l0_, l1_, a0_, a1_))
MOUTH_T = cart.data(Table([int(round(v_ * ONE)) & 0xFFFFFFFF for b_ in _mouth for v_ in b_]), "alley_mouth") if _mouth and not ARENAS else None
if MOUTH:
    print(f"mouths: {len(_mouth) // 2} narrow streets' mouths on the plaza, {len(_mouth)} boxes")
for n_ in range(CS * CS):
    nx_, ny_ = n_ % CS, n_ // CS
    cx_, cz_ = OYA - ny_ * TILE, nx_ * TILE - OXA
    if max(abs(cx_), abs(cz_)) < 2 * TILE or (cx_, cz_) in _seen:
        w_ = CMAP_W[n_]
        m_ = _piece_n(KINDS[(w_ >> 18) & 31]) if (cx_, cz_) in _narrow and TOWN_CART else PIECE_M[(w_ >> 18) & 31]
        LAB_TILES.append(((int(round(cx_ * ONE)), int(round(cz_ * ONE))), m_, (w_ >> 8) & 1023,
                          spec.OBJ_CULL | (spec.OBJ_CART if TOWN_CART else spec.OBJ_LIT)))
# THE FORGE'S ARENAS (TND_ARENAS=1). Each decade of floors is fought on another district's plaza of the same city: floors
# 1-10 here, 11-20 on the next, and round again. The city does not move -- the plaza does: the map is turned under the
# origin (a node's word is the word of the node as far from THAT plaza as it is from this one) so every rule written
# about the origin (his start, the marks, the floor, the lens, the town's cut) holds as it is, and what changes is the
# block: the map, the bound, the mouths, the town's rows -- one run of data memory, a copy of each arena in the cart's
# CRAM, one move of the mover (spec.DMA_*) when the floor asks for another (a frame's check against the arena's own
# number, the map's word 1: nodes (0, 0) and (1, 0) are no arena's, asserted). Its fog's colour is the map's word 0.
# The plazas: the generator's (city.plazas), in TND_ARENA_ORDER; only those whose narrow streets the cart already has
# pieces for (no data memory for a new kind's).
if ARENAS:
    # (the player, of city1: "geometry needs fixing" -- invisible walls, holes. The plazas were turned under the FIRST
    #  plaza's node (7, 13), three rows from the grid's edge: past row 15 the map is nobody's, so in every other plaza the
    #  streets on that side -- straight before his start -- ran one block into a wall with nothing drawn past it; and a
    #  turned row met an unrelated one (swarm/arenas/edges.py: 3-5 open sides cut a plaza). Turned under the grid's
    #  MIDDLE (7, 7), none is. The world's frame is the same -- the origin is the plaza's middle -- only the node a place
    #  is read from moves, so the rules about the origin hold as they were.)
    PX0, PY0 = 7, 7
    OXA, OYA = PX0 * TILE + HT, PY0 * TILE + HT
    _nd = {(OYA - (n_ // CS) * TILE, (n_ % CS) * TILE - OXA): n_ for n_ in range(CS * CS)}
    _AR_ORDER = [int(x_) for x_ in os.environ.get("TND_ARENA_ORDER", "0,1,2,6,5").split(",")]       # (the Forge's decades)
    _CY_ORDER = list(range(len(CITY2.anchors if CITYBOX else CITY.plazas))) if CITYRUN else []                                       # (THE CITY's courtyards)
    _AR_FOG = {0: 0x6A2420, 1: 0x5A3A14, 2: 0x48183E, 6: 0x283444, 5: 0x1C3626, 3: 0x3C2818, 4: 0x22304A}   # (dusk, sodium,
    #  neon, steel, fluorescent; rust, night blue)
    assert _AR_ORDER[0] == 0 and ALLEYS and NARROW and TOWN_CART
    _NAL, _NT, _NM = len(ALLEY_NODES), len(LAB_TILES), len(_mouth)
    _FARROW = [int(1000 * ONE), int(1000 * ONE), LAB_TILES[0][1], PIECE_FAR[LAB_TILES[0][1]], 0]   # (a row never in sight)

    def _arena(k_, idx_, open_=False, box_=False):
        """plaza k_ turned under the origin -> (map words, bound rects, mouth boxes, town rows); idx_ its block's number
        (box_: CITYBOX -- plaza k_ of CITY2, its block the 16 x 16 window of it about the plaza; off the map, no sides)"""
        if box_:
            px_, py_ = CITY2.anchors[k_]                 # (an anchor: the window's middle, nothing in the streets)
            S2_ = CITY2.size
            src_ = []
            for n_ in range(CS * CS):
                x_, y_ = n_ % CS + px_ - PX0, n_ // CS + py_ - PY0
                src_.append(x_ + y_ * S2_ if 0 <= x_ < S2_ and 0 <= y_ < S2_ else -1)
            sd_ = [SIDES2[s_] if s_ >= 0 else (CLOSED,) * 4 for s_ in src_]
            mp_ = [CMAP2_W[s_] if s_ >= 0 else 0 for s_ in src_]
            pl_ = [CITY2.plaza[s_] if s_ >= 0 else -1 for s_ in src_]
        else:
            px_, py_ = CITY.plazas[k_]
            dx_, dy_ = px_ - PX0, py_ - PY0
            src_ = [((n_ % CS + dx_) % CS) + ((n_ // CS + dy_) % CS) * CS for n_ in range(CS * CS)]
            sd_ = [SIDES[s_] for s_ in src_]
            mp_ = [(_CMAP_OPEN if open_ else CMAP_W)[s_] for s_ in src_]
            pl_ = [CITY.plaza[s_] for s_ in src_]
        op_ = {q_: 0 for q_, n_ in _nd.items() if (box_ or pl_[n_] >= 0) and max(abs(q_[0]), abs(q_[1])) < TILE}
        assert len(op_) == 4, (k_, op_)
        qq_ = list(op_)
        while qq_:
            q_ = qq_.pop(0)
            for si_, (sx_, sz_) in enumerate(_step):
                nq_ = (q_[0] + sx_, q_[1] + sz_)
                if sd_[_nd[q_]][si_] != CLOSED and nq_ in _nd and nq_ not in op_ and op_[q_] < ALLEY_DEPTH:
                    op_[nq_] = op_[q_] + 1
                    qq_.append(nq_)
        nodes_ = sorted(op_, key=lambda q_: (op_[q_] > 0, q_))[:_NAL]
        op_ = {q_: op_[q_] for q_ in nodes_}
        se_ = set(op_)
        for q_ in nodes_:
            for si_, (sx_, sz_) in enumerate(_step):
                if sd_[_nd[q_]][si_] != CLOSED and (q_[0] + sx_, q_[1] + sz_) in _nd:
                    se_.add((q_[0] + sx_, q_[1] + sz_))
        na_ = {q_ for q_ in op_ if op_[q_] > 0} | (se_ - set(op_))
        rc_ = []
        for (cx_, cz_) in nodes_:
            m_ = [-0.0625 if (cx_ + sx_, cz_ + sz_) in op_ else LAB_EDGE for sx_, sz_ in _step]
            rc_ += [int(round((cx_ - HT + m_[0]) * ONE)), int(round((cx_ + HT - m_[2]) * ONE)),
                    int(round((cz_ - HT + m_[3]) * ONE)), int(round((cz_ + HT - m_[1]) * ONE))]
        rc_ += [0] * (4 * _NAL - len(rc_))                                 # (an empty square: nothing is inside it)
        mo_ = []
        for (cx_, cz_) in (nodes_ if MOUTH else ()):
            if op_[(cx_, cz_)] != 0:
                continue
            for sx_, sz_ in _step:
                nb_ = (cx_ + sx_, cz_ + sz_)
                if nb_ not in op_ or op_[nb_] == 0 or nb_ not in na_:
                    continue
                w_ = FAC_N - LAB_EDGE
                if sx_:
                    b_ = cx_ + HT * (1 if sx_ > 0 else -1)
                    a0_, a1_ = (b_ - LAB_EDGE, b_ + 0.1) if sx_ > 0 else (b_ - 0.1, b_ + LAB_EDGE)
                    mo_ += [(a0_, a1_, l0_, l1_) for l0_, l1_ in ((cz_ - HT - 0.1, cz_ - w_), (cz_ + w_, cz_ + HT + 0.1))]
                else:
                    b_ = cz_ + HT * (1 if sz_ > 0 else -1)
                    a0_, a1_ = (b_ - LAB_EDGE, b_ + 0.1) if sz_ > 0 else (b_ - 0.1, b_ + LAB_EDGE)
                    mo_ += [(l0_, l1_, a0_, a1_) for l0_, l1_ in ((cx_ - HT - 0.1, cx_ - w_), (cx_ + w_, cx_ + HT + 0.1))]
        if len(mo_) > _NM:                                                # (no slots for more: a street's mouth is open)
            print(f"arenas: plaza {k_} has {len(mo_) // 2} mouths, {_NM // 2} kept")
            mo_ = mo_[:_NM]
        mo_ += [(0.0, 0.0, 0.0, 0.0)] * (_NM - len(mo_))
        tl_ = []
        for n_ in range(CS * CS):
            cx_, cz_ = OYA - (n_ // CS) * TILE, (n_ % CS) * TILE - OXA
            if max(abs(cx_), abs(cz_)) < 2 * TILE or (cx_, cz_) in se_:
                w_ = mp_[n_]
                kd_ = KINDS[(w_ >> 18) & 15]
                m_ = _piece_n(kd_) if (cx_, cz_) in na_ and not box_ else PIECE_M[(w_ >> 18) & 15]
                if m_ not in PIECE_FAR:                            # (a kind the first plaza never shows has no plain form --
                    PIECE_FAR[m_] = PIECE_FAR[PIECE_M[KINDS.index(_PLAIN_ALT[kd_])]]   # no data memory for one: the nearest's)
                tl_.append((max(abs(cx_), abs(cz_)), [int(round(cx_ * ONE)), int(round(cz_ * ONE)), m_, PIECE_FAR[m_], (w_ >> 8) & (YAWM if box_ else 1023)]))
        tl_ = [r_ for _, r_ in sorted(tl_, key=lambda t_: t_[0])[:_NT]] if k_ or box_ else [r_ for _, r_ in tl_]
        tl_ += [_FARROW] * (_NT - len(tl_))
        for far_ in (0, 1):                                                # (the corner's two words are the arena's)
            fx_, fz_ = OYA - (far_ // CS) * TILE, (far_ % CS) * TILE - OXA
            assert max(abs(fx_), abs(fz_)) > 5 * TILE
        mp_ = list(mp_)
        mp_[0], mp_[1] = (_AR_FOG.get(k_, 0x221446) if box_ else _AR_FOG[k_]), idx_
        return mp_, rc_, [int(round(v_ * ONE)) for b_ in mo_ for v_ in b_], [w_ for r_ in tl_ for w_ in r_]

    _AR = [_arena(0, 0)]
    _PN_BORROW = True
    _AR += [_arena(k_, i_ + 1) for i_, k_ in enumerate(_AR_ORDER[1:])]
    CY_BASE = 8                                                        # (a city block's number: 8 + its courtyard)
    _ARC = [_arena(k_, CY_BASE + i_, True, CITYBOX) for i_, k_ in enumerate(_CY_ORDER)]
    if CITYRUN and not CITYBOX:
        # (THE CITY RUN: the next courtyard's way in, kept in this one's map -- words 2, 3, 4: where he comes in and his
        #  heading, in the next one's own frame -- the street the city's shortest way from this plaza to that one
        #  enters it by; the move that brings the next one lands after the frame that reads this)
        def _roll(k_, n_):
            px_, py_ = CITY.plazas[k_]
            nx_, ny_ = (n_ % CS - (px_ - PX0)) % CS, (n_ // CS - (py_ - PY0)) % CS
            return OYA - ny_ * TILE, nx_ * TILE - OXA
        for i_, k_ in enumerate(_CY_ORDER[:-1]):
            nk_ = _CY_ORDER[i_ + 1]
            src_ = {v_ for v_ in range(CS * CS) if CITY.plaza[v_] == k_}
            dst_ = {v_ for v_ in range(CS * CS) if CITY.plaza[v_] == nk_}
            prev_, q_ = {v_: None for v_ in src_}, list(src_)
            while q_:
                v_ = q_.pop(0)
                if v_ in dst_:
                    break
                for m_ in CITY.adj[v_]:
                    if m_ not in prev_:
                        prev_[m_] = v_
                        q_.append(m_)
            assert v_ in dst_
            e_ = prev_[v_]                                                 # (the street's node before the plaza)
            (ex_, ez_), (qx_, qz_) = _roll(nk_, e_), _roll(nk_, v_)
            assert any(r_[0] <= int(ex_ * ONE) <= r_[1] and r_[2] <= int(ez_ * ONE) <= r_[3]
                       for r_ in (_ARC[i_ + 1][1][4 * j_:4 * j_ + 4] for j_ in range(_NAL))), (nk_, "its way in is not opened")
            yw_ = int(round(np.arctan2(-(qx_ - ex_), qz_ - ez_) * 1024 / (2 * np.pi))) & 1023
            _ARC[i_][0][2:5] = [int(round(ex_ * ONE)), int(round(ez_ * ONE)), yw_]
            print(f"city: courtyard {i_} (plaza {k_}) -> {i_ + 1} (plaza {nk_}): {len(prev_)} nodes searched, in at ({ex_}, {ez_}) facing {yw_}")
        for far_ in range(2, 5):
            fx_, fz_ = OYA - (far_ // CS) * TILE, (far_ % CS) * TILE - OXA
            assert max(abs(fx_), abs(fz_)) > 5 * TILE
    if not (_AR[0][1] == _rects and _AR[0][3] == [w_ for (tx_, tz_), m_, yaw_, *_ in LAB_TILES for w_ in (tx_, tz_, m_, PIECE_FAR[m_], yaw_)]):
        print("arenas: the first plaza's tables differ from the palace's (turned under the middle)")
# (P103, the player: "the boxer backflip has a weird artifact lokks like black on the bottom border". The
# town's ground rides the lens and is cut for the town's own lens -- 2.15 up, looking 7 degrees down. The
# palace's lens is the lab's: in a flip it is five units up and looks down 35, and the glass's bottom
# corners fell past the ground's nearest edge onto nothing. So the plaza has a floor of its own, in the
# world, as the hall had: nine tiles of the town's asphalt, 48 by 48 about its middle.)
_fb = Build()
_PFC = (22, 19, 28) if PAL_NEON else ASPHALT            # (P120: polished obsidian, not asphalt)
for i_ in range(4):
    for j_ in range(4):
        x0_, y0_ = -HT + 4 * i_, -HT + 4 * j_
        _fb.quad([(x0_, y0_, 0.0), (x0_ + 4, y0_, 0.0), (x0_ + 4, y0_ + 4, 0.0), (x0_, y0_ + 4, 0.0)], (0, 0, 1),
                 shade(_PFC, (0, 0, 1)) if (i_ + j_) % 2 == 0 else tuple(int(c_ * 1.08) for c_ in shade(_PFC, (0, 0, 1))))
PAL_FM = int(cart.data(_fb.mesh(), "palace_floor_tile"))
PAL_FT = cart.data(Table([c_ for i_ in (-1, 0, 1) for j_ in (-1, 0, 1) for c_ in lab_xz(TILE * i_, TILE * j_)]), "palace_floor_at")
PLAT_SLIDE, PLAT_LOW, PLAT_STEP = 10.0, 0.25, 0.3
PLAT_M = []
for k_, (u0_, u1_, v0_, v1_, top_, how_) in enumerate(PLATS):
    b_ = Build()
    w_, d_ = (u1_ - u0_) / 2, (v1_ - v0_) / 2
    b_.box(-w_, w_, -d_, d_, 0.0, top_, _GRY)
    b_.f = [(a_, bb_, c_, rgb((236, 196, 64) if how_ else _GRN) if i_ < 2 else col_) for i_, (a_, bb_, c_, col_) in enumerate(b_.f)]
    PLAT_M.append(int(cart.data(b_.mesh(), f"lab_plat{k_}")))
# P58: THE COURSE IS A FIELD. The lab's seven structures are CODE: each is
# written into every test that asks about the room (what holds him up,
# what puts him out, the arc's probe and its support, the lens, the
# arena, the drawing) -- seven times seven places, and the arc pays for
# every one of them at every step. The census (experiments/isa/) found
# the program page the binding store; so the lab can hold about as many
# structures as it has. Here the course is a FUNCTION of a station's
# number -- which movement mode it tests, how tight -- unfolded as he
# runs east into a ring of PARK_K rows in data memory, and of those only
# the PARK_NS nearest are asked about. The code is the same size for a
# course of ten stations or ten thousand; a frame's work is bounded by
# the window, not the course. (docs/research/ZETA-N-HYPOTHESIS.md: the window law,
# in the cart.)
#
# A STATION tests one mode. Its boxes are a template; their gaps (and a
# FLIP UP's height) are the mode's own reach, measured on this lab at P57
# with the knobs settled, times TAU -- 0.70 for the ten that teach, then
# rising to 0.94. Its first box (the ENTRY) is 0.8 high, a tap jump from
# the floor; its LAST is where it is cleared. Touch the floor between
# them and the streak is gone.
PARK_RUN, PARK_TAP, PARK_LONG, PARK_FLIP = 0.161, 3.71, 5.96, 7.7   # a frame; a tap; the long; a tap and its flip
# (measured by experiments/park/reach.py on the P58 jump: the tap 3.71 far and 1.28 up, with its flip at 8
# frames 7.69 and 3.07, the long jump 5.96 and 0.53)
PARK_TAU = (0.70, 0.78, 0.86, 0.94)
PARK_K, PARK_RW, PARK_NS, PARK_SW = 56, 16, 8, 10                   # rows, their words; slots, theirs
PARK_AHEAD, PARK_NEAR, PARK_GAP0 = 36.0, 12.0, 3.0
if ARENAS:                                          # (ARENAS: the plaza's boxes are walls to a body wherever he is)
    PARK_NEAR = 40.0
PARK_INVALID = 0x7FFFFFFF
STILL, SLIDES, RISES, ORB = 0, 1, 2, 3
ENTRY, LAST = 1, 2
# THREE LANES down the corridor, each its own course (the middle one teaches first): where each runs across the
# hall, and whether it is mirrored (the north lane's chimneys and ledges open toward the middle)
PARK_LANES = ((0.0, False), (12.0, True), (-12.0, False))
PARK_NEARX = 7.0                                    # (the window: a row this near him across the lanes, too)
if ARENAS:
    PARK_NEARX = 40.0
_G, _R, _Y, _K = (60, 190, 110), (214, 58, 54), (236, 196, 64), (40, 40, 44)

def _bx(gap=0.0, gt=0.0, ln=3.0, v0=-2.0, v1=2.0, top=0.8, tt=0.0, motion=STILL, role=0, adv=True, amp=0.0):
    return dict(gap=gap, gt=gt, ln=ln, v0=v0, v1=v1, top=top, tt=tt, motion=motion, role=role, adv=adv, amp=amp)

def _orb(gap=0.0, gt=0.0, base=0.8, up=1.1, tt=0.0, dv=0.0):
    """an ORB: gold, turning, nothing to stand on -- taken by touching it. Placed from the last box's start by
            its own gap (so -half a gap's reach is over that gap), at a height above `base` a jump's top reaches"""
    return _bx(gap=gap, gt=gt, ln=0.4, v0=dv - 0.2, v1=dv + 0.2, top=base + up, tt=tt, motion=ORB, adv=False)

def _entry(ln=3.0):
    return _bx(gap=PARK_GAP0, ln=ln, role=ENTRY)
# (name, its colour, its boxes) -- the mode's colour on every top it has
_HT, _HL, _HF = -PARK_TAP / 2, -PARK_LONG / 2, -PARK_FLIP / 2      # (an orb over the middle of a gap)
PARK_STATIONS = [
    ("TAP", _G, [_entry(), _bx(gt=PARK_TAP, ln=2.0), _bx(gt=PARK_TAP, ln=2.0), _orb(-0.2, _HT),
                 _bx(gt=PARK_TAP, ln=3.0, role=LAST), _orb(-0.2, _HT)]),
    ("STEPS", _G, [_entry(), _bx(gt=1.2, top=1.9), _bx(gt=1.2, top=3.0, ln=4.0, role=LAST), _orb(2.0, base=3.0, up=1.2)]),
    ("LONG", _R, [_entry(ln=8.0), _bx(gt=PARK_LONG, ln=4.0, role=LAST), _orb(-0.2, _HL, up=0.6)]),
    ("FLIP", _R, [_entry(ln=4.0), _bx(gt=PARK_FLIP, ln=4.0, role=LAST), _orb(-0.2, _HF, up=2.6)]),
    ("FLIP UP", _R, [_entry(ln=4.0), _bx(gap=1.5, top=0.8, tt=3.0, ln=8.0, role=LAST), _orb(5.0, base=0.8, up=1.2, tt=3.0)]),
    # (a pad's pitch is a tap's rhythm: land, half a unit to press, gone -- small, and a little either side)
    ("PADS", _G, [_entry(), _bx(gt=PARK_TAP, ln=1.6, v0=-0.9, v1=0.3), _bx(gt=PARK_TAP, ln=1.6, v0=-0.3, v1=0.9),
                  _bx(gt=PARK_TAP, ln=1.6, v0=-0.9, v1=0.3), _orb(-0.2, _HT, dv=0.0),
                  _bx(gt=PARK_TAP, ln=1.6, v0=-0.3, v1=0.9, role=LAST), _orb(-0.2, _HT, dv=0.0)]),
    ("SLIDE", _Y, [_entry(), _bx(ln=3.0, motion=SLIDES, amp=8.0), _bx(gap=8.0, role=LAST), _orb(-4.2, up=1.3)]),
    ("LIFT", _Y, [_entry(), _bx(ln=4.0, top=PLAT_LOW, motion=RISES, amp=4.0 - PLAT_LOW), _bx(ln=4.0, top=4.0, role=LAST),
                  _orb(2.0, base=4.0, up=1.0)]),
    ("DROP", _R, [_entry(), _bx(top=1.6), _bx(top=2.4), _bx(gt=1.1 * PARK_FLIP, ln=5.0, top=0.4, role=LAST),
                  _orb(-0.2, -0.55 * PARK_FLIP, base=2.4, up=1.0)]),
    # (one tall wall on his right as he comes off the entry; across the lane from it, a ledge no flip reaches:
    # the kick off the wall throws him 7.2 across, rising as the flip does)
    # (A CHIMNEY: two tall walls 2.6 apart from beside the entry's end, and its far end capped by a ledge higher
    # than any flip -- climbed by kicking from wall to wall, each kick a flip's rise, six an air in the park)
    ("WALL", _K, [_bx(gap=PARK_GAP0, ln=4.0, v0=-0.6, v1=2.0, role=ENTRY), _bx(gap=-2.5, ln=13.0, v0=-1.2, v1=-0.6, top=7.5),
                  _bx(ln=13.0, v0=2.0, v1=2.6, top=7.5, adv=False),
                  _bx(gap=7.5, ln=5.5, v0=-0.6, v1=2.0, top=4.4, tt=0.2, adv=False, role=LAST),
                  _orb(4.5, base=0.0, up=3.6, dv=0.7)]),
    # THE COMBINATIONS: the modes run together
    ("HIGH", _G, [_entry(), _bx(top=1.9), _bx(top=3.0), _bx(gt=PARK_TAP, ln=2.0, top=3.0), _orb(-0.2, _HT, base=3.0),
                  _bx(gt=PARK_TAP, ln=2.0, top=3.0), _orb(-0.2, _HT, base=3.0), _bx(gt=PARK_TAP, ln=3.0, top=3.0, role=LAST)]),
    ("CHAIN", _R, [_entry(), _bx(gt=PARK_TAP, ln=2.5), _bx(gt=PARK_FLIP, ln=3.0), _orb(-0.2, _HF, up=2.6),
                   _bx(gt=PARK_TAP, ln=3.0, role=LAST)]),
    ("RIDES", _Y, [_entry(), _bx(ln=3.0, motion=SLIDES, amp=8.0),
                   _bx(gap=8.0, ln=4.0, top=PLAT_LOW, motion=RISES, amp=4.0 - PLAT_LOW), _bx(ln=4.0, top=4.0, role=LAST),
                   _orb(2.0, base=4.0, up=1.0)]),
    ("TOWER", _R, [_entry(ln=4.0), _bx(gap=1.5, top=0.8, tt=2.6, ln=8.0), _bx(gap=1.5, top=0.8, tt=5.2, ln=8.0, role=LAST),
                   _orb(5.0, base=0.8, up=1.2, tt=5.2)]),
]
# P70: THE YARD (the player, 2026-11-24: "design a new lab room, something that would be a good playground
# for the full moveset" -- and, of the design: "looks fine get to work"). The lab's hall, 64 by 32, and in
# it the park's ROWS -- not unfolded as he runs but written once, a table: the room is data. First cut:
#   THE RING   its middle, flat, four posts at its corners; the double and the elite stand in it
#   THE TRACK  a lane round the walls, the run's stations laid along it: taps, steps, a flip down, a slider
#              (south, going east); pads (east, north); a chimney, a deck, a lift, a ledge, a flip down
#              (north, going west); steps and a tower (west, south) -- and round again
#   THE RANGE  a lane north of the ring: a firing pad at its west, bodies down it at 5, 8, 10, 11.5 and 12.6 (a round flies 13)
# Its kinds are its colours: green a plain jump, red a power move, yellow a mover, black a wall, blue a mark.
_B = (60, 110, 214)
PARK_STATIONS = [("JUMP", _G, []), ("POWER", _R, []), ("MOVER", _Y, []), ("WALL", _K, []), ("MARK", _B, [])]
YG, YR, YY, YK, YB = range(5)
_S0, _S1, _N0, _N1, _E0, _E1, _W0, _W1 = -15.0, -11.0, 11.0, 15.0, 27.0, 31.0, -31.0, -27.0
_TG, _FG, _SG = 0.70 * PARK_TAP, 0.70 * PARK_FLIP, 0.70 * 1.2            # (the park's first tightness)

def _yb(u0, u1, v0, v1, top, kind=YG, motion=STILL, amp=0.0, ph=0):
    return dict(u0=u0, u1=u1, v0=v0, v1=v1, top=top, kind=kind, motion=motion, amp=amp, ph=ph)

def _yo(u, v, h):
    return dict(u0=u - 0.2, u1=u + 0.2, v0=v - 0.2, v1=v + 0.2, top=h, kind=YG, motion=ORB, amp=0.0, ph=0)
YARD_BOXES = [_yb(su_ * 6.5 - 0.3, su_ * 6.5 + 0.3, sv_ * 5.5 - 0.3, sv_ * 5.5 + 0.3, 1.3, YK)      # the ring's posts
              for su_ in (-1, 1) for sv_ in (-1, 1)]
YARD_BOXES += [_yb(-24.0, -22.0, 7.5, 9.5, 0.06, YB)]                                              # the firing pad
# the south side, going east: the corner, three taps, two steps up, the flip down, the slider, the corner
_u = -26.0
YARD_BOXES += [_yb(-31.0, _u, _S0, _S1, 0.8)]
for ln_ in (2.0, 2.0, 3.0):
    YARD_BOXES += [_yb(_u + _TG, _u + _TG + ln_, _S0, _S1, 0.8), _yo(_u + _TG / 2, -13.0, 1.9)]
    _u += _TG + ln_
for ln_, top_ in ((3.0, 1.9), (4.0, 3.0)):
    YARD_BOXES += [_yb(_u + _SG, _u + _SG + ln_, _S0, _S1, top_)]
    _u += _SG + ln_
YARD_BOXES += [_yo(_u + 0.55 * _FG, -13.0, 3.6), _yb(_u + 1.1 * _FG, _u + 1.1 * _FG + 5.0, _S0, _S1, 0.4, YR)]
_u += 1.1 * _FG + 5.0
YARD_BOXES += [_yb(_u + 2.0, _u + 5.0, _S0, _S1, 0.8), _yb(_u + 5.0, _u + 8.0, _S0, _S1, 0.8, YY, SLIDES, 8.0),
               _yo(_u + 12.0, -13.0, 2.1), _yb(_u + 16.0, 31.0, _S0, _S1, 0.8)]
assert _u + 16.0 < 27.0, _u
# the east side, going north: four pads, a little either side, and the corner
_v = _S1
for k_ in range(4):
    o_ = 0.3 if k_ % 2 else -0.3
    YARD_BOXES += [_yb(28.4 + o_, 29.6 + o_, _v + _TG, _v + _TG + 1.6, 0.8)] + ([_yo(29.0, _v + _TG / 2, 1.9)] if k_ % 2 else [])
    _v += _TG + 1.6
assert _v + _TG < _N0, _v
YARD_BOXES += [_yb(26.0, 31.0, _v + _TG, _N1, 0.8)]
# the north side, going west: the chimney (two walls 2.6 apart, a cap between them no flip reaches), a low deck,
# the lift, its ledge, the flip down, the corner
YARD_BOXES += [_yb(14.0, 27.0, 11.4, 12.0, 7.5, YK), _yb(14.0, 27.0, 14.6, 15.2, 7.5, YK), _yb(14.0, 19.5, 12.0, 14.6, 4.54, YK),
               _yo(22.5, 13.3, 3.6), _yb(2.0, 10.0, _N0, _N1, 0.4, YR),
               _yb(-3.0, 1.0, _N0, _N1, PLAT_LOW, YY, RISES, 4.0 - PLAT_LOW, 256), _yb(-7.5, -3.5, _N0, _N1, 4.0),
               _yo(-5.5, 13.0, 5.0), _yb(-7.5 - 1.1 * _FG - 5.0, -7.5 - 1.1 * _FG, _N0, _N1, 0.4, YR)]
_u = -7.5 - 1.1 * _FG - 5.0
assert _u - _TG > -26.0, _u
YARD_BOXES += [_yb(-31.0, _u - _TG, _N0, _N1, 0.8)]
# the west side, going south: two steps up, the tower (a tap and the flip), and down to the first corner
YARD_BOXES += [_yb(_W0, _W1, _N0 - _SG - 3.0, _N0 - _SG, 1.9), _yb(_W0, _W1, _N0 - 2 * _SG - 7.0, _N0 - 2 * _SG - 3.0, 3.0),
               _yb(_W0, _W1, _N0 - 2 * _SG - 7.0 - 1.5 - 8.0, _N0 - 2 * _SG - 7.0 - 1.5, 3.0 + 0.70 * 3.0, YR),
               _yo(-29.0, _N0 - 2 * _SG - 7.0 - 5.5, 3.0 + 0.70 * 3.0 + 1.2)]
assert _N0 - 2 * _SG - 7.0 - 1.5 - 8.0 > _S1 + 1.0
assert len(YARD_BOXES) <= PARK_K, len(YARD_BOXES)
YARD_BOXES = [dict(YARD_BOXES[0], u0=90.0, u1=91.0, v0=90.0, v1=91.0)]     # one, far out of it, for the tables)
# P121: ROOM. ...and it kept the yard's 56 rows' words for that one: 896 of data memory, the most of any
# table in the palace. A ring of eight is the window's own size.
PARK_K = 8
PARK_TUTOR = tuple(range(14))                       # the middle lane's first fourteen: each kind once, in order
PARK_KINDS = len(PARK_STATIONS)
PARK_SHIFT = 8                                      # (a box's corner, 16 bits << 8: to 127 units)

def _q(v_):
    return int(round(v_ * ONE))

def _park_box_mesh(ln_, w_, h_):
    b_ = Build()
    b_.box(-ln_ / 2, ln_ / 2, -w_ / 2, w_ / 2, 0.0, h_, _GRY)
    return b_

# every box has one topology: the faces' stream is ONE; a box's corners and a mode's colours are chosen by offset
_ref = _park_box_mesh(1.0, 1.0, 1.0)
PARK_NV, PARK_NF = len(_ref.v), len(_ref.f)
PARK_FSRC = cart.cram(Table([a_ | b_ << 10 | c_ << 20 for a_, b_, c_, _ in _ref.f]), "park_faces")
_cols = []
for _nm, _top, _ in PARK_STATIONS:
    _c = [rgb((*_top,)) if i_ < 2 else col_ for i_, (_, _, _, col_) in enumerate(_ref.f)]
    _cols += _halves16([((c_ >> 19 & 31) << 10) | ((c_ >> 11 & 31) << 5) | (c_ >> 3 & 31) for c_ in _c])
PARK_CW = len(_cols) // PARK_KINDS
_cols += _halves16([((c_ >> 19 & 31) << 10) | ((c_ >> 11 & 31) << 5) | (c_ >> 3 & 31)
                    for c_ in [rgb((255, 214, 40))] * 2 + [rgb((214, 150, 20))] * (len(_ref.f) - 2)])
# THE COURTYARDS (ARENAS; the player, 2026-12-13: "i was thinking of different cour yards in the city with obstacles like
# this but all still fitting a city theme"). Each arena's furniture in the plaza's own frame (u east, v north: he starts
# at (0, -8.5) facing north; the marks are an arc eight from the middle, north of it; the streets leave the plaza's
# sides at +-8). A thing is a park row: its BOX is what stops a body and what he stands on (a wall to him unless he is
# above its top less a step -- the park's rule), its MESH its own cart mesh (the row's five words). Eight at most
# (PARK_K), none within a body's reach of a mark or his start, none in a mouth. His reach: a tap 1.28 up, a flip 3.07.
if ARENAS:
    def _bxr(b_, r_, x0_, x1_, y0_, y1_, z0_, z1_, col_, top_=True):     # (r_: its length along v, not u)
        if r_:
            x0_, x1_, y0_, y1_ = y0_, y1_, x0_, x1_
        b_.box(x0_, x1_, y0_, y1_, z0_, z1_, col_, top=top_)

    _ASPH, _CONC, _DARK, _GLASS = (36, 34, 38), (138, 136, 128), (26, 26, 30), (34, 42, 54)

    def _fp(r_, w_, d_):                                                 # (its footprint: along u, along v)
        return (d_, w_) if r_ else (w_, d_)

    def _car(r_, paint_):
        b_ = Build()
        _bxr(b_, r_, -2.05, 2.05, -0.82, 0.82, 0.0, 0.3, _DARK, False)
        _bxr(b_, r_, -2.1, 2.1, -0.85, 0.85, 0.3, 0.85, paint_)
        _bxr(b_, r_, -1.05, 0.85, -0.74, 0.74, 0.85, 1.25, _GLASS)
        return (b_, *_fp(r_, 4.2, 1.7), 1.25)

    def _van(r_, paint_):
        b_ = Build()
        _bxr(b_, r_, -3.1, 3.1, -1.05, 1.05, 0.0, 0.35, _DARK, False)
        _bxr(b_, r_, -3.1, 1.5, -1.1, 1.1, 0.35, 2.6, paint_)
        _bxr(b_, r_, 1.5, 3.1, -1.05, 1.05, 0.35, 1.5, paint_)
        _bxr(b_, r_, 1.55, 2.6, -0.95, 0.95, 1.5, 2.0, _GLASS)
        return (b_, *_fp(r_, 6.2, 2.2), 2.6)

    def _dumpster():
        b_ = Build()
        b_.box(-1.0, 1.0, -0.65, 0.65, 0.1, 1.15, (36, 70, 50))
        b_.box(-1.05, 1.05, -0.7, 0.7, 1.15, 1.25, (24, 46, 34))
        return b_, 2.1, 1.4, 1.25

    def _container(r_, col_, high_=False):
        b_ = Build()
        _bxr(b_, r_, -3.05, 3.05, -1.2, 1.2, 0.0, 2.6, col_)
        _bxr(b_, r_, 2.95, 3.1, -1.1, 1.1, 0.1, 2.5, tuple(int(c_ * 0.7) for c_ in col_))      # (its doors)
        if high_:
            _bxr(b_, r_, -3.05, 3.05, -1.2, 1.2, 2.6, 5.2, high_)
        return (b_, *_fp(r_, 6.1, 2.4), 5.2 if high_ else 2.6)

    def _barrier(r_):
        b_ = Build()
        _bxr(b_, r_, -1.5, 1.5, -0.45, 0.45, 0.0, 0.25, _CONC)
        _bxr(b_, r_, -1.5, 1.5, -0.3, 0.3, 0.25, 0.85, _CONC)
        return (b_, *_fp(r_, 3.0, 0.9), 0.85)

    def _pallets():
        b_ = Build()
        b_.box(-0.8, 0.8, -0.8, 0.8, 0.0, 0.6, (118, 88, 54))
        b_.box(-0.7, 0.75, -0.75, 0.7, 0.6, 1.2, (104, 78, 48))
        return b_, 1.6, 1.6, 1.2

    def _stall(r_, cloth_):
        b_ = Build()
        _bxr(b_, r_, -1.2, 1.2, -0.7, 0.7, 0.0, 0.95, (82, 56, 38))
        for px_ in (-1.15, 1.05):
            _bxr(b_, r_, px_, px_ + 0.1, 0.55, 0.65, 0.95, 2.2, _DARK, False)
        _bxr(b_, r_, -1.4, 1.4, -0.9, 0.9, 2.2, 2.32, cloth_)
        return (b_, *_fp(r_, 2.4, 1.4), 0.95)

    def _tree():
        b_ = Build()
        b_.box(-0.8, 0.8, -0.8, 0.8, 0.0, 0.6, (112, 110, 102))
        b_.box(-0.12, 0.12, -0.12, 0.12, 0.6, 2.0, (60, 42, 30), top=False)
        b_.box(-0.95, 0.95, -0.95, 0.95, 2.0, 3.4, (40, 74, 44))
        return b_, 1.6, 1.6, 0.6

    def _lamp():
        b_ = Build()
        b_.box(-0.1, 0.1, -0.1, 0.1, 0.0, 4.5, (40, 40, 44), top=False)
        b_.box(-0.32, 0.32, -0.32, 0.32, 4.5, 4.75, (250, 214, 130))
        return b_, 0.5, 0.5, 4.75

    def _kiosk(r_, awn_):
        b_ = Build()
        _bxr(b_, r_, -1.0, 1.0, -0.9, 0.9, 0.0, 2.2, (58, 40, 32))
        _bxr(b_, r_, -1.2, 1.2, -1.15, 1.1, 2.2, 2.36, awn_)
        return (b_, *_fp(r_, 2.0, 1.8), 2.36)

    def _booth():
        b_ = Build()
        b_.box(-0.5, 0.5, -0.5, 0.5, 0.0, 2.3, (150, 34, 30))
        b_.box(-0.42, 0.42, -0.52, -0.5, 0.4, 2.0, _GLASS, top=False, sides=((0, -1),))
        return b_, 1.0, 1.0, 2.3

    def _fountain():
        b_ = Build()
        for x0_, x1_, y0_, y1_ in ((-2.0, 2.0, -2.0, -1.6), (-2.0, 2.0, 1.6, 2.0), (-2.0, -1.6, -1.6, 1.6), (1.6, 2.0, -1.6, 1.6)):
            b_.box(x0_, x1_, y0_, y1_, 0.0, 0.6, _CONC)
        b_.flat(-1.6, 1.6, -1.6, 1.6, 0.45, (30, 58, 70))
        b_.box(-0.3, 0.3, -0.3, 0.3, 0.45, 1.9, (124, 122, 116))
        return b_, 4.0, 4.0, 0.6

    _RED, _BLUE, _WHITE, _BLACK = (122, 32, 30), (44, 62, 92), (176, 174, 166), (30, 30, 34)
    _AR_BOX = {
        0: [],                                                                       # THE RING: the plaza, open, as it was
        1: [(-12.0, -9.0, _car(1, _RED)), (-12.0, -3.0, _car(1, _BLUE)), (-12.0, 9.0, _car(1, _WHITE)),      # THE LOT:
            (12.0, -9.0, _van(1, _WHITE)), (12.0, -1.5, _car(1, _BLACK)), (-3.0, -12.5, _barrier(0)),         # the parked,
            (3.5, -12.5, _barrier(0)), (0.0, 12.5, _lamp())],                                                 # a lamp
        2: [(-10.0, -5.0, _stall(1, (160, 40, 120))), (-10.0, 1.0, _stall(1, (40, 130, 150))),              # THE MARKET:
            (10.0, -5.0, _stall(1, (170, 150, 40))), (10.0, 1.0, _stall(1, (150, 50, 60))),                  # stalls, crates,
            (-5.0, -12.5, _pallets()), (4.5, -12.0, _pallets()), (11.5, 10.0, _van(1, (90, 30, 80))),         # the van, a tree
            (-11.0, 11.0, _tree())],
        6: [(-11.0, -6.0, _container(1, (130, 60, 36))), (11.0, -6.0, _container(1, (38, 70, 104), (150, 120, 40))),   # THE YARD:
            (-10.0, 10.0, _container(0, (50, 96, 60))), (-3.0, -12.5, _barrier(0)), (3.5, -12.5, _barrier(0)),          # the boxes,
            (13.0, 12.0, _pallets()), (13.0, 1.5, _dumpster()), (5.0, 12.5, _barrier(0))],                              # one stacked
        5: [(0.0, -13.0, _fountain()), (-11.0, -11.0, _tree()), (11.0, -11.0, _tree()), (-11.0, 11.0, _tree()),   # THE SQUARE:
            (11.0, 11.0, _tree()), (-12.5, 0.0, _lamp()), (12.5, 0.0, _lamp()), (0.0, 12.5, _kiosk(0, (40, 120, 70)))],
        3: [(-12.5, -12.0, _dumpster()), (-12.5, -14.2, _dumpster()), (12.0, -6.0, _van(1, (96, 92, 84))),          # THE DOCK:
            (-6.0, -12.5, _pallets()), (6.5, -12.0, _pallets()), (12.5, 10.0, _barrier(1)),                       # the bins,
            (-9.5, 11.5, _container(0, (110, 54, 40))), (5.0, 12.5, _booth())],                                   # the van
        4: [(0.0, 12.5, _kiosk(0, (150, 120, 40))), (-5.0, 12.5, _booth()), (-12.5, -5.0, _lamp()),               # THE STOP:
            (12.5, -5.0, _lamp()), (-12.0, 5.0, _car(1, (60, 80, 70))), (12.0, 5.0, _car(1, (110, 100, 90))),      # the kiosk,
            (-11.0, -11.0, _tree()), (11.0, -11.0, _tree())]}                                                      # the parked
    _AR_BOX = {k_: [(u_ - w_ / 2, u_ + w_ / 2, v_ - d_ / 2, v_ + d_ / 2, top_, b_) for u_, v_, (b_, w_, d_, top_) in l_]
               for k_, l_ in _AR_BOX.items()}               # (u0 u1 v0 v1 top, its mesh)
    _marks_uv = [(8.0 * float(np.cos(np.radians(a_))), 8.0 * float(np.sin(np.radians(a_)))) for a_ in (90, 20, 55, 125, 160, 37, 143)]
    _NBOXD = len(_AR_BOX)                          # (CITYBOX: its plazas take the seven courtyards' things in turn)
    _AR_KEEP = {}                                  # (CITYBOX: which of its design's things a plaza keeps)
    if CITYBOX:
        # (the box city's streets leave its plazas where the seven designs never had one: a thing standing in the lane
        #  from a plaza's node out to a street of it is taken away -- the player of city16 would have met a container)
        _LN = CITY_LANE + 0.8

        def _court_keep(c_):                     # (courtyard c_'s design, and which of its things stand clear)
            qx_, qy_ = CITY2.plazas[c_]
            lanes_ = []
            for i_ in (0, 1):
                for j_ in (0, 1):
                    uc_, vc_ = -8.0 + 16 * i_, -8.0 + 16 * j_
                    sd_ = SIDES2[(qx_ + i_) + (qy_ + j_) * CITY2.size]
                    for si_, (a0_, a1_, b0_, b1_) in enumerate(((uc_ - _LN, uc_ + _LN, vc_, 16.0), (uc_, 16.0, vc_ - _LN, vc_ + _LN),
                                                                 (uc_ - _LN, uc_ + _LN, -16.0, vc_), (-16.0, uc_, vc_ - _LN, vc_ + _LN))):
                        if sd_[si_] == ARMS:
                            lanes_.append((a0_, a1_, b0_, b1_))
            d_ = c_ % _NBOXD
            return d_, [i_ for i_, (u0_, u1_, v0_, v1_, _, _) in enumerate(_AR_BOX[d_])
                        if not any(u0_ < a1_ and a0_ < u1_ and v0_ < b1_ and b0_ < v1_ for a0_, a1_, b0_, b1_ in lanes_)]
        # (each block's rows: the things of the courtyards in its window, nearest first, three each at most, moved to
        #  where each stands from the anchor -- the window's middle -- to eight in all)
        for k_ in _CY_ORDER:
            ax_, ay_ = CITY2.anchors[k_]
            near_ = sorted((c_ for c_, (qx_, qy_) in enumerate(CITY2.plazas)
                            if 1 <= qx_ - ax_ + PX0 <= CS - 3 and 1 <= qy_ - ay_ + PY0 <= CS - 3),
                           key=lambda c_: abs(CITY2.plazas[c_][0] - ax_) + abs(CITY2.plazas[c_][1] - ay_))
            rows_, pairs_ = [], []
            for c_ in near_:
                d_, keep_ = _court_keep(c_)
                du_, dv_ = (CITY2.plazas[c_][0] - ax_) * TILE, (CITY2.plazas[c_][1] - ay_) * TILE
                for i_ in keep_[:3]:
                    if len(rows_) < PARK_K:
                        u0_, u1_, v0_, v1_, top_, b_ = _AR_BOX[d_][i_]
                        rows_.append((u0_ + du_, u1_ + du_, v0_ + dv_, v1_ + dv_, top_, b_))
                        pairs_.append((d_, i_))
            _AR_KEEP[k_] = pairs_
            _AR_BOX[("b", k_)] = rows_                                       # (its own key: the Forge's stay as they are)
        print("citybox: things a block", [len(_AR_KEEP[k_]) for k_ in _CY_ORDER])
    for k_ in sorted(set(_AR_ORDER) | set(_CY_ORDER)) if not CITYBOX else sorted(k_ for k_ in _AR_BOX if isinstance(k_, int)):
        assert len(_AR_BOX[k_]) <= 8                                       # (the palace's rows: PARK_K, below)
        for u0_, u1_, v0_, v1_, _, _ in _AR_BOX[k_]:
            for mu_, mv_ in _marks_uv + [(0.0, -8.5)]:                       # (a body's reach clear of every box)
                assert max(u0_ - mu_, mu_ - u1_, v0_ - mv_, mv_ - v1_) > 1.0, (k_, mu_, mv_)
            for su_, sv_ in ((-8.0, 16.0), (8.0, 16.0), (-8.0, -16.0), (8.0, -16.0), (16.0, -8.0), (16.0, 8.0), (-16.0, -8.0), (-16.0, 8.0)):
                assert max(u0_ - su_, su_ - u1_, v0_ - sv_, sv_ - v1_) > 2.6, (k_, u0_, v0_, "a mouth")
            assert max(abs(u0_), abs(u1_), abs(v0_), abs(v1_)) < 16.0 - LAB_EDGE, (k_, "past the plaza")

    def _thing_desc(b_, name_):                                          # (a thing's cart mesh: its five words)
        v16_ = [(c_ + (1 << PARK_SHIFT >> 1)) >> PARK_SHIFT for v_ in b_.v for c_ in v_]
        assert len(b_.v) < 1024 and max(abs(c_) for c_ in v16_) < 32768, name_
        vw_ = _halves16(v16_)
        # (the player, of city1: "obstacles look wrong" -- they were the only things in the courtyard at FULL light: the
        #  town's cart meshes are stored at the light AT REST (amb 13 + dif 20 of 32, _town_cart), the things were not, and
        #  stood out against it. Now nearer the rest: a face's level by its lean to the light from above)
        def _rest(c_, f_):
            a_, bb_, cc_ = (np.array(b_.v[i_], float) for i_ in f_[:3])
            n_ = np.cross(bb_ - a_, cc_ - a_)
            n_ = n_ / (np.linalg.norm(n_) or 1.0)
            lv_ = min(32, 20 + 12 * abs(float(n_[1])))     # (from above: a top whole, a side at 20 of 32 -- its shade() already
            #  darkens a side by its lean, so not the town's 13: that put a car's flank near black)
            return tuple(min(255, int(((c_ >> s_) & 255) * lv_ / 32)) for s_ in (16, 8, 0))
        cs_ = [((r_ >> 3) << 10) | ((g_ >> 3) << 5) | (bl_ >> 3) for r_, g_, bl_ in (_rest(f_[3], f_) for f_ in b_.f)]
        bank_ = int(cart.cram(Table(vw_ + _halves16(cs_)), name_ + "_v"))
        fa_ = int(cart.cram(Table([a_ | bb_ << 10 | c_ << 20 for a_, bb_, c_, _ in b_.f]), name_ + "_f"))
        return [len(b_.v) | len(b_.f) << 16, bank_, fa_, bank_ + len(vw_), PARK_SHIFT]
    _AR_DESC = {k_: [_thing_desc(t_[5], f"court{k_}_{i_}") for i_, t_ in enumerate(_AR_BOX[k_])] for k_ in sorted(set(_AR_ORDER) | set(_CY_ORDER)) if k_ < _NBOXD}
    _AR_DESC0 = dict(_AR_DESC)
    for k_ in _CY_ORDER:
        if k_ in _AR_KEEP:
            _AR_DESC[("b", k_)] = [_AR_DESC0[d_][i_] for d_, i_ in _AR_KEEP[k_]]
    if CITYBOX:
        # THE SECTOR MAP'S PIECES (Terminal Limit's MAP tab: a sector and the sectors a door from it, as blocks, shaded
        # by face -- its _shaded_box -- doors small cubes, him a blinking one). A node is a block a unit across, two
        # apart, with an arm to each street; a plaza's node fills its square. White: the object's tint makes it a
        # sector's light. Nine kinds as the town's (turned by the node's own yaw), a door, him -- 55 words of
        # descriptors, then the tints (a district's light near, dimmed a door away), for the pause to bring in.
        _mpw = (250, 250, 250)
        _mpd = []
        for kd_ in KINDS:
            b_ = Build()
            hz_ = 0.7
            if OPEN in kd_:
                b_.box(-1.0, 1.0, -1.0, 1.0, 0.0, hz_, _mpw)
            else:
                b_.box(-0.5, 0.5, -0.5, 0.5, 0.0, hz_, _mpw)
            for k_, sd_ in enumerate(kd_):
                if sd_ == ARMS:
                    x0_, x1_, y0_, y1_ = ((-0.5, 0.5, 0.5, 1.0), (0.5, 1.0, -0.5, 0.5), (-0.5, 0.5, -1.0, -0.5), (-1.0, -0.5, -0.5, 0.5))[k_]
                    b_.box(x0_, x1_, y0_, y1_, 0.0, hz_, _mpw)
            _mpd += _thing_desc(b_, "map_" + "".join(map(str, kd_)))
        for nm_, (hw_, hh_) in (("door", (0.22, 1.0)), ("him", (0.35, 1.6))):
            b_ = Build()
            b_.box(-hw_, hw_, -hw_, hw_, 0.0, hh_, _mpw)
            _mpd += _thing_desc(b_, "map_" + nm_)
        _t5 = lambda r_, g_, bl_: spec.OBJ_CART | spec.OBJ_CULL | spec.OBJ_OTINT | int(r_) << 27 | int(g_) << 22 | int(bl_) << 17
        # (THE MAP'S OWN PALETTE -- the player, of city44's regions in the districts' lights: "its a bit arcady". The
        #  streets keep their lights in play; on the map a region is a deep jewel tone, less bright and less pure, about
        #  the Palace's crimson: oxblood, wine, violet, deep teal, absinthe, bone, steel. Levels of 31.)
        SM_PAL = [(23, 4, 7), (19, 6, 13), (12, 9, 20), (5, 15, 16), (15, 17, 8), (25, 23, 19), (8, 13, 20)] if STREETMAP else CZ_LIGHT
        _mpt = [_t5(*l_) for l_ in SM_PAL] + [_t5(*(v_ * 0.45 for v_ in l_)) for l_ in SM_PAL]
        _mpt += [_t5(9, 18, 31), _t5(31, 6, 6)]                          # (a door: blue, as Terminal Limit's; him: red)
        CZ_MPD = cart.cram(Table(_mpd), "city_sector_map")
        CZ_MPT = _mpt                                                    # (the tints: in the pause's program)
        if SECTORMAP:
            import citysectors as _cs
            _sc = _cs.build(CITY2.size, CITY2.seed)
            assert _sc["C"].adj == CITY2.adj and _sc["C"].plaza == CITY2.plaza
            _S2n = CITY2.size
            SM_OLB = OL_AT + spec.OL_STRIDE * 40                         # (the pause's list: as the sector map's)
            SM_MK, SM_NE = 4, 18                                         # (four marks' entries -- him, the mark, the cursor, the chosen
            #                                                              sector's own mesh -- then a scene's eighteen at most)
            SM_SCB = SM_OLB + 1 + spec.OL_STRIDE * SM_MK                 # (a scene lands here: entries, four words, descriptors)
            SM_PRM = SM_SCB + spec.OL_STRIDE * SM_NE
            SM_DSC = SM_PRM + 4
            SM_W = spec.OL_STRIDE * SM_NE + 4 + 5 * (SM_NE + 1)
            SM_LK = OL_AT + 1 + spec.OL_STRIDE * 88                       # (his node's word of the table, brought alone -- with the
            #  two below past the street view's own entries (46 from the 40th), which wrote over them: city35 to 37 showed no
            #  streets at the nearest zoom)
            assert SM_SCB + SM_W <= SM_LK
            SM_REC, SM_RW = SM_LK + 2, 10                                 # (the cursor's sector: its record of ten -- the last two the
            #  sectors a DOOR from it, by the way: east, north, west | south, and bit 9 to say the words are in)
            SM_PV = SM_REC + SM_RW                                        # (the pause's own: the lens's aim x, z; sine, cosine; angle; scope)
            SM_HD = SM_PV + 8                                             # (HIS sector's two, kept while the cursor is off it)
            assert SM_HD + 2 <= OL_AT + 1 + spec.OL_STRIDE * 92          # (the street view's marks lie from the 92nd)
            _sm_frame = {}
            _pb = Build()
            if STREETMAP:
                # ("the cursor and player marker can be better": him and the mark a PIN -- a stem and a head; the cursor a
                #  FRAME about the node the mark would go on; far out, a tall post)
                # ("the marker should be discreet and stylish" -- the player, of city42's pins and frames. Flat marks,
                #  a few hundredths of a unit thick, laid on the streets: HIM a small arrowhead turned the way he faces;
                #  the MARK a small diamond; the CURSOR four corner ticks about the node the mark would go on. Far out,
                #  a slim post.)
                def _flat(b_, pts_, z_=0.03):
                    b_.quad([(x_, y_, z_) for x_, y_ in pts_], (0, 0, 1), _mpw)
                _flat(_pb, ((0.17, 0.0), (-0.11, 0.12), (-0.04, 0.0), (-0.04, 0.0)))      # (the arrowhead's two halves, toward +x: east,
                _flat(_pb, ((0.17, 0.0), (-0.04, 0.0), (-0.11, -0.12), (-0.11, -0.12)))   #  the turn's nought)
                _fb = Build()
                for sx_ in (-1, 1):
                    for sy_ in (-1, 1):
                        _fb.box(min(sx_ * 0.27, sx_ * 0.15), max(sx_ * 0.27, sx_ * 0.15), min(sy_ * 0.27, sy_ * 0.245), max(sy_ * 0.27, sy_ * 0.245), 0.0, 0.03, _mpw, sides=[])
                        _fb.box(min(sx_ * 0.27, sx_ * 0.245), max(sx_ * 0.27, sx_ * 0.245), min(sy_ * 0.245, sy_ * 0.15), max(sy_ * 0.245, sy_ * 0.15), 0.0, 0.03, _mpw, sides=[])
                _sm_frm = _thing_desc(_fb, "map_ticks")
                _db = Build()
                _flat(_db, ((0.12, 0.0), (0.0, 0.12), (-0.12, 0.0), (0.0, -0.12)))
                _sm_dia = _thing_desc(_db, "map_diamond")
                _bb = Build()
                _bb.box(-0.11, 0.11, -0.11, 0.11, 0.0, 1.1, _mpw)
                _sm_pin_big = _thing_desc(_bb, "map_post")
                if FIELDS:
                    # (A FIELD: bars of light across the street's opening, a gap between each -- the street seen through
                    #  it; this machine blends only meshes held in the data memory, and has none to spare, so the field's
                    #  transparency is its gaps. Two-sided (not culled). Across archive x, at archive y 0: across zeta z,
                    #  a plane facing x -- a north crossing as it stands, an east one turned a quarter. Wide (the street's
                    #  9.4) and narrow (4.4). Its descriptors written each frame at the long list's last two entries -- the
                    #  fields are listed only while the list is short of them; the pause's own words end before them.)
                    _fw = []
                    # (IN TND'S OWN LOOK -- the player, of city49: "improve them make them fit in TND". The Palace's seal
                    #  across the street: crimson pylons and a lintel, and between them rows of RUNES -- each row its own
                    #  broken script, as the courtyards' rings are written -- in the Palace's crimson, OUTLINED in the
                    #  bone the bodies are outlined in (OBJ_EDGE: no clocks, and no fog on the line), so through the
                    #  fog the seal still reads, a neon script hung in the street.)
                    import random as _frand
                    def _seal(crim_, deep_, name_):
                        _fr2 = _frand.Random(1313)          # (the same script in every seal's colours)
                        _G0 = -0.6                          # (GROUND_Y, defined below: the street's own height -- the seal stands on it)
                        half_ = FAC                         # (the street's width: in an alley its runes are in the walls)
                        fb_ = Build()
                        for k_ in range(5):                 # (five rows of script)
                            z0_ = 1.0 + 1.2 * k_
                            x_ = -half_ + 0.35
                            while x_ < half_ - 0.6:
                                w_ = _fr2.choice((0.5, 1.1, 1.6, 2.2))
                                x1_ = min(x_ + w_, half_ - 0.35)
                                th_ = _fr2.choice((0.22, 0.22, 0.4))
                                # (each rune leans back half its height: lit near whole, as the rings on the ground are)
                                fb_.quad([(x_, 0.0, _G0 + z0_), (x1_, 0.0, _G0 + z0_), (x1_, -th_, _G0 + z0_ + th_), (x_, -th_, _G0 + z0_ + th_)], (0, -1, 1), crim_)
                                x_ = x1_ + _fr2.choice((0.3, 0.45, 0.7))
                        for x_ in (-half_, half_):          # (the pylons, and the lintel over the script)
                            fb_.quad([(x_ - 0.2, 0.0, _G0), (x_ + 0.2, 0.0, _G0), (x_ + 0.2, 0.0, _G0 + 7.6), (x_ - 0.2, 0.0, _G0 + 7.6)], (0, 1, 0), deep_)
                        fb_.quad([(-half_, 0.0, _G0 + 7.2), (half_, 0.0, _G0 + 7.2), (half_, 0.0, _G0 + 7.6), (-half_, 0.0, _G0 + 7.6)], (0, 1, 0), deep_)
                        assert len(fb_.v) <= 120, len(fb_.v)
                        print(f"fields: the seal {len(fb_.v)} vertices, {len(fb_.f)} faces")
                        return _thing_desc(fb_, name_)
                    _CRIM, _DEEP = (255, 36, 58), (150, 14, 30)
                    _fw += _seal(_CRIM, _DEEP, "field0")
                    if CITYLOCKS:
                        # (A LOCKED SEAL: the same script in bone, on pylons of iron -- shut to him and to them until he
                        #  holds its combo; above the lintel, the keys it asks, a crystal each in its kind's colour)
                        LK_W = _seal((214, 204, 184), (58, 56, 64), "field_locked")
                        # (A KEY: a crystal -- an octahedron, half a unit tall -- in each kind's colour, his alchemical
                        #  three; it turns and bobs where it lies, and is taken by standing on its node)
                        KEY_RGB = [(255, 40, 52), (40, 230, 90), (255, 214, 40)]
                        KY_W = []
                        for kr_ in KEY_RGB:
                            kb_ = Build()
                            dk_ = tuple(int(c_ * 0.55) for c_ in kr_)
                            top_, bot_ = (0.0, 0.0, 0.42), (0.0, 0.0, -0.42)
                            rim_ = [(0.26, 0.0, 0.0), (0.0, 0.26, 0.0), (-0.26, 0.0, 0.0), (0.0, -0.26, 0.0)]
                            for q_ in range(4):
                                a_, b_ = rim_[q_], rim_[(q_ + 1) % 4]
                                for tp_, cc_ in ((top_, kr_), (bot_, dk_)):     # (a face: a quad with its tip twice, normal outward)
                                    kb_.quad([a_, b_, tp_, tp_], tuple((a_[i_] + b_[i_] + tp_[i_]) / 3 for i_ in range(3)), cc_)
                            KY_W += _thing_desc(kb_, f"key{len(KY_W) // 5}")
                        KY_W += [w_ if i_ % 5 != 4 else w_ + 1 for i_, w_ in enumerate(KY_W)]   # (lying in the street: twice the size)
                        SV_W = []
                        if CITYSAVE:
                            # (A SAVE POINT: a pedestal of bone, a slab leaning on it -- the typewriter's place; saved,
                            #  its slab the key's green while he stands there)
                            for top_ in ((196, 186, 166), (40, 230, 90)):
                                sb_ = Build()
                                sb_.box(-0.5, 0.5, -0.5, 0.5, -0.6, 0.5, (120, 112, 100))
                                sb_.quad([(-0.6, -0.45, 0.55), (0.6, -0.45, 0.55), (0.6, 0.3, 0.95), (-0.6, 0.3, 0.95)], (0, -0.5, 1), top_)
                                SV_W += _thing_desc(sb_, f"savepoint{len(SV_W) // 5}")
                    FIELD_W = _fw
                    FIELD_CR = int(cart.cram(Table(_fw), "field_descriptors"))
                    FIELD_DW = OL_AT + 1 + spec.OL_STRIDE * (OL_LONG - 2)
                    assert OL_LONG == 96 and OL_AT + 1 + spec.OL_STRIDE * 92 + 8 <= FIELD_DW
                # (THE FLOOR OF THE DARK, at every depth -- the player, of city45: "when we zoom out the grid stays": a crimson
                #  grid in bands of the lens's depth, its lines a pixel and a quarter at the band's middle. Near, a node a
                #  square (the minor lines, B, fade out across the third band); far, four nodes a square (a chunk), across
                #  the whole city. A band's extent is the glass's reach at its farthest and inside the guard at its nearest.)
                _GMAJ, _GMIN = (96, 12, 30), (54, 8, 18)
                #  The last two bands are the CITY's own square, not the cursor's: the grid ends where the city does,
                #  four nodes a square, then eight.)
                SM_GBANDS = [(1.5, 2.2, 5.0, True, 0.5), (2.2, 3.2, 6.5, True, 0.5), (3.2, 4.8, 8.0, True, 0.5),
                             (4.8, 9.0, 14.0, False, 2.0), (9.0, 18.0, 16.0, False, 2.0), (18.0, 36.0, 16.0, False, 4.0)]
                SM_GFIX = 4                                              # (the first band laid at the city's middle)
                _sm_gdesc = []
                for k2_, (lo_, hi_, ext_, near_, st_) in enumerate(SM_GBANDS):
                    hw_ = 0.5 * (1.25 if near_ else 1.7) * math.sqrt(lo_ * hi_) / 256
                    if k2_ < SM_GFIX:
                        assert ext_ >= 1.16 * hi_ + 2 and (ext_ + 2) * 256 / lo_ <= spec.GUARD
                    else:
                        assert (ext_ * 1.42 + 22.7) * 256 / lo_ <= spec.GUARD
                    ga_, gb2_ = Build(), Build()
                    n_ = int(round(ext_ / st_))
                    for k_ in range(-n_, n_ + 1):
                        c_ = k_ * st_
                        if near_:
                            tgt_, col_ = (ga_, _GMAJ) if k_ % 4 == 0 else (gb2_, _GMIN)
                            tgt_.quad([(c_ - hw_, -ext_, 0.0), (c_ + hw_, -ext_, 0.0), (c_ + hw_, ext_, 0.0), (c_ - hw_, ext_, 0.0)], (0, 0, 1), col_)
                            tgt_.quad([(-ext_, c_ - hw_, 0.001), (ext_, c_ - hw_, 0.001), (ext_, c_ + hw_, 0.001), (-ext_, c_ + hw_, 0.001)], (0, 0, 1), col_)
                        else:
                            ga_.quad([(c_ - hw_, -ext_, 0.0), (c_ + hw_, -ext_, 0.0), (c_ + hw_, ext_, 0.0), (c_ - hw_, ext_, 0.0)], (0, 0, 1), _GMAJ)
                            gb2_.quad([(-ext_, c_ - hw_, 0.001), (ext_, c_ - hw_, 0.001), (ext_, c_ + hw_, 0.001), (-ext_, c_ + hw_, 0.001)], (0, 0, 1), _GMAJ)
                    assert len(ga_.v) <= spec.MESH_NV_MAX and len(gb2_.v) <= spec.MESH_NV_MAX, (lo_, len(ga_.v), len(gb2_.v))
                    _sm_gdesc.append(_thing_desc(ga_, f"map_grid{lo_}a") + _thing_desc(gb2_, f"map_grid{lo_}b"))
                SM_GRIDV = max(_sm_gdesc[b_][0] & 0xFFFF for b_ in range(3)) + max(_sm_gdesc[b_][5] & 0xFFFF for b_ in range(3))
            else:
                _pb.box(-0.16, 0.16, -0.16, 0.16, 0.0, 1.0, _mpw)
            _sm_pin = _thing_desc(_pb, "map_pin")
            _hk = {_cs.COURT: 0.7, _cs.STREET: 0.45, _cs.ROOM: 0.45, _cs.ALLEY: 0.45}   # (one height -- "I'm not sure why the heights
            #  are different" -- but a courtyard's, a little proud: a landmark)

            _sm_city = []
            def _sm_scene(tiles, span, name_, gap_=0.16):
                """tiles: (x0, y0, size, height, shade, key, light) in nodes -> a scene's words. A tile's side is built where
                nothing stands beside it or what does is lower; objects are split by light, then by a mesh's 256 vertices."""
                # (ONE FRAME FOR EVERY SCENE -- the player, of city37: "as you zoom out, make sure that the maps are aligned
                #  correctly": the city's middle, half a unit a node; a region's scene and the city's lie where each other's do)
                cx2_, cy2_, sc_ = _S2n, _S2n, 0.5
                if STREETMAP and name_ != "mapcity":   # (the streets are the map: the regions' scenes and the sectors' meshes
                    _sm_frame[name_] = (cx2_, cy2_, sc_)   #  are not built -- the cartridge memory the chunks need; the city's is,
                    return [0] * SM_W                      #  for the farthest view: the regions' outlines)
                at_ = {(t_[0], t_[1]): t_ for t_ in tiles}
                for lod_ in (1, 2):            # (plates, every region alike; what the frame's store holds: every step down; then the outline's sides only;
                    objs_, cur_, light_ = [], None, None   #  then one height -- a region of nine hundred nodes is the last)
                    # (SPACED, NOT FLUSH -- the player, of city38: "maybe not having them flush with one another, but
                    #  actually spaced out. That would help kind of convey the routes": a tile's edge toward ANOTHER
                    #  sector (in the city's scene: another region) is drawn back gap_ of a node, and stands a side.
                    #  The tiles of one sector are then joined into rectangles -- a row's run, then rows of one span --
                    #  for the frame's store: a box a tile was 2,222 vertices for the first region.)
                    D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
                    rects_ = []                # [x0, x1, y0, y1, h, col, key, light, {side: (stands, gapped)}]
                    for t_ in sorted(tiles, key=lambda t_: (t_[6], t_[5], t_[1], t_[0])):
                        x_, y_, n_, h_, k_ = t_[0], t_[1], t_[2], (t_[3] if lod_ < 2 else 0.45), t_[4]
                        fl_ = {}
                        for d_ in D4:
                            o_ = at_.get((x_ + d_[0] * n_, y_ + d_[1] * n_))
                            edge_ = o_ is None or o_[5] != t_[5]
                            oh_ = None if o_ is None else (o_[3] if lod_ < 2 else 0.45)
                            # (detail 1: the tops alone, spaced -- plates; a courtyard keeps its sides)
                            fl_[d_] = ((edge_ and (lod_ == 0 or h_ > 0.5)) or (lod_ == 0 and oh_ is not None and oh_ < h_), edge_)
                        r_ = [x_, x_ + n_, y_, y_ + n_, h_, tuple(int(250 * k_) for _ in range(3)), t_[5], t_[6], fl_]
                        q_ = rects_[-1] if rects_ else None
                        if (q_ and q_[1] == r_[0] and q_[2:8] == r_[2:8] and not q_[8][(1, 0)][0] and not fl_[(-1, 0)][0]
                                and q_[8][(0, 1)] == fl_[(0, 1)] and q_[8][(0, -1)] == fl_[(0, -1)]):
                            q_[1] = r_[1]
                            q_[8] = dict(q_[8]); q_[8][(1, 0)] = fl_[(1, 0)]
                        else:
                            rects_.append(r_)
                    cols_ = []
                    for r_ in sorted(rects_, key=lambda r_: (r_[7], r_[6], r_[0], r_[1], r_[2])):
                        q_ = cols_[-1] if cols_ else None
                        if (q_ and q_[0:2] == r_[0:2] and q_[3] == r_[2] and q_[4:8] == r_[4:8] and not q_[8][(0, 1)][0] and not r_[8][(0, -1)][0]
                                and q_[8][(1, 0)] == r_[8][(1, 0)] and q_[8][(-1, 0)] == r_[8][(-1, 0)]):
                            q_[3] = r_[3]
                            q_[8] = dict(q_[8]); q_[8][(0, 1)] = r_[8][(0, 1)]
                        else:
                            cols_.append(list(r_))
                    for x0_, x1_, y0_, y1_, h_, c_, _k, l_, fl_ in cols_:
                        if cur_ is None or l_ != light_ or len(cur_.v) + 20 > spec.MESH_NV_MAX or len(cur_.f) + 12 > spec.MESH_NF_MAX:
                            cur_, light_ = Build(), l_
                            objs_.append((cur_, light_))
                        g_ = gap_ * tiles[0][2]
                        cur_.box((x0_ + g_ * fl_[(-1, 0)][1] - cx2_ / 2) * sc_, (x1_ - g_ * fl_[(1, 0)][1] - cx2_ / 2) * sc_,
                                 (y0_ + g_ * fl_[(0, -1)][1] - cy2_ / 2) * sc_, (y1_ - g_ * fl_[(0, 1)][1] - cy2_ / 2) * sc_,
                                 0.0, h_ * max(0.5, sc_), c_, sides=[d_ for d_ in D4 if fl_[d_][0]])
                    nv_, nf_ = sum(len(b_.v) for b_, _ in objs_), sum(len(b_.f) for b_, _ in objs_)
                    if len(objs_) <= SM_NE and nv_ + 60 <= spec.CM_VMAX and nf_ + 60 <= spec.CM_FMAX:
                        break
                else:
                    raise AssertionError((name_, len(objs_), nv_, nf_))
                ent_, dsc_ = [], []
                for i_, (b_, l_) in enumerate(objs_):
                    ent_ += [SM_DSC + 5 * i_, 0, 0, 0, 0, _t5(*SM_PAL[l_])]
                    dsc_ += _thing_desc(b_, f"{name_}_{i_}")
                ent_ += [0] * (spec.OL_STRIDE * SM_NE - len(ent_))
                dsc_ += [0] * (5 * SM_NE - len(dsc_)) + (_sm_pin_big if STREETMAP else _sm_pin)   # (the last: a mark's pin)
                w_ = ent_ + [len(objs_) | len(_sm_frame) << 8, cx2_, cy2_, int(sc_ * ONE / 2)] + dsc_   # (its count, and which scene)
                assert len(w_) == SM_W
                _sm_frame[name_] = (cx2_, cy2_, sc_)
                if name_ == "mapcity":
                    _sm_city[:] = [(dsc_[5 * i_:5 * i_ + 5], l_) for i_, (b_, l_) in enumerate(objs_)]
                print(f"sectormap: {name_}: {len(objs_)} objects, {nv_} vertices, {nf_} faces, {sc_:.2f} units a node, detail {lod_}")
                return w_
            _scn = []
            for r_ in range(_sc["nreg"]):                                # (a region: its sectors, a node a tile)
                _scn += _sm_scene([(u_ % _S2n, u_ // _S2n, 1, _hk[_sc["cls"][s_]], 0.72 + 0.14 * (s_ * 7 % 3), s_, _sc["theme"][s_])
                                   for s_ in range(_sc["S"]) if _sc["region"][s_] == r_ for u_ in _sc["nodes"][s_]], 27.0, f"mapr{r_}")
            _ct = []
            for cy_ in range(0, _S2n, 2):                                # (the city: two nodes by two, its region's and its tallest)
                for cx_ in range(0, _S2n, 2):
                    ss_ = [_sc["lab"][(cx_ + i_) + (cy_ + j_) * _S2n] for j_ in (0, 1) for i_ in (0, 1)]
                    s_ = max(ss_, key=lambda q_: (ss_.count(q_), _hk[_sc["cls"][q_]]))
                    court_ = any(_sc["cls"][q_] == _cs.COURT for q_ in ss_)
                    _ct.append((cx_, cy_, 2, 0.45, 1.0 if court_ else 0.8, _sc["region"][s_], _sc["theme"][s_]))
            _scn += _sm_scene(_ct, 27.0, "mapcity", 0.2)           # ("show the separation between the regions a little bit more clearly")
            SM_NREG = _sc["nreg"]
            SM_SCENES = int(cart.cram(Table([w_ & 0xFFFFFFFF for w_ in _scn]), "city_map_scenes"))
            SM_NODES = int(cart.cram(Table([_sc["lab"][u_] | _sc["region"][_sc["lab"][u_]] << 9 | 1 << 13 for u_ in range(_S2n * _S2n)]), "city_node_sector"))   # (bit 13: a word of the table)
            # THE WAY (the player, of city38's arrow: "it would be useful if it was like exact to which direction I have to move
            # from the current cell that I'm in ... right now it's just like a global compass"): two words a node of the
            # streets' own tree from the start -- its number in the walk and its branch's size, the way to its parent, and
            # where each of its branches begins and which way it leaves by. A node is in a branch if its number is; so
            # from any node the way to any other is one compare a branch, or the parent's.
            _rt_par, _rt_kids, _rtq = {CITY2.start: None}, {u_: [] for u_ in range(_S2n * _S2n)}, [CITY2.start]
            for u_ in _rtq:
                for v_ in CITY2.adj[u_]:
                    if v_ not in _rt_par:
                        _rt_par[v_] = u_
                        _rt_kids[u_].append(v_)
                        _rtq.append(v_)
            _rt_pre, _rt_size, _rtn, _rtstk = {}, {}, 0, [(CITY2.start, 0)]
            while _rtstk:
                u_, i_ = _rtstk.pop()
                if i_ == 0:
                    _rt_pre[u_] = _rtn
                    _rtn += 1
                if i_ < len(_rt_kids[u_]):
                    _rtstk.append((u_, i_ + 1))
                    _rtstk.append((_rt_kids[u_][i_], 0))
                else:
                    _rt_size[u_] = _rtn - _rt_pre[u_]
            _rtdir = lambda a_, b_: {1: 0, _S2n: 1, -1: 2, -_S2n: 3}[b_ - a_]      # (east, north, west, south)
            _rtw = []
            for u_ in range(_S2n * _S2n):
                if u_ not in _rt_pre:
                    _rtw += [0, 0]
                    continue
                ks_ = sorted(_rt_kids[u_], key=lambda v_: _rt_pre[v_])
                assert len(ks_) <= 3 and _rt_size[u_] <= 4096 and all(_rt_pre[v_] < 4096 for v_ in ks_)
                b_ = [_rt_pre[v_] for v_ in ks_[1:]] + [0, 0]
                d_ = [_rtdir(u_, v_) for v_ in ks_] + [0, 0, 0]
                _rtw += [_rt_pre[u_] | (_rt_size[u_] - 1) << 12 | (_rtdir(u_, _rt_par[u_]) if _rt_par[u_] is not None else 0) << 24 | len(ks_) << 26,
                         b_[0] | b_[1] << 12 | d_[0] << 24 | d_[1] << 26 | d_[2] << 28]
            def _rt_way(u_, t_):                    # (the cart's own reading of the two words, for the proof below)
                a_, b_, tp_ = _rtw[2 * u_], _rtw[2 * u_ + 1], _rtw[2 * t_] & 4095
                d_ = tp_ - (a_ & 4095)
                if d_ == 0:
                    return None
                if d_ < 0 or d_ > (a_ >> 12 & 4095):
                    return a_ >> 24 & 3
                r_ = b_ >> 28 & 3
                if (a_ >> 26 & 3) == 2 or tp_ < (b_ >> 12 & 4095):
                    r_ = b_ >> 26 & 3
                if (a_ >> 26 & 3) == 1 or tp_ < (b_ & 4095):
                    r_ = b_ >> 24 & 3
                return r_
            import random as _rtrand
            _rng = _rtrand.Random(7)
            _rt_all = sorted(_rt_pre)
            for _ in range(4000):                   # (proved: following the way from any node reaches any other, by the tree's own length)
                u_, t_ = _rng.choice(_rt_all), _rng.choice(_rt_all)
                au_, at2_ = [u_], [t_]
                while _rt_par[au_[-1]] is not None: au_.append(_rt_par[au_[-1]])
                while _rt_par[at2_[-1]] is not None: at2_.append(_rt_par[at2_[-1]])
                want_ = len(set(au_) ^ set(at2_))
                n_ = 0
                while u_ != t_:
                    u_ += (1, _S2n, -1, -_S2n)[_rt_way(u_, t_)]
                    n_ += 1
                    assert u_ in _rt_pre and n_ <= want_, (u_, t_, n_, want_)
                assert n_ == want_
            SM_ROUTE = int(cart.cram(Table(_rtw), "city_node_way"))
            if os.environ.get("ZETA_WAYDUMP"):      # (the instrument's truth: the walk's numbers and the streets' openings)
                import json as _rtjson
                with open(os.environ["ZETA_WAYDUMP"], "w") as f_:
                    _rtjson.dump(dict(n=_S2n, pre={str(u_): v_ for u_, v_ in _rt_pre.items()}, par={str(u_): v_ for u_, v_ in _rt_par.items()},
                                      adj={str(u_): sorted(CITY2.adj[u_]) for u_ in _rt_pre}, words=_rtw, lab=[int(v_) for v_ in _sc["lab"]]), f_)
            if STREETMAP:
                # THE STREETS, WHOLE (the player, of city39: "it should start on the lowest. is there a way we could show
                # the lowest for the full map, only loading whats on screen? this could be the new base ... dpad to move the
                # map and the cursor is at the center."), and PRECISE (of city42: "it has to be precise"):
                # - every SECTOR its streets' own mesh, whole, in the scenes' frame (half a unit a node, about the city's
                #   middle), at the game's widths: a street 9.4 of a node's sixteen wall to wall, a narrow one (CITYTWIGS)
                #   4.4, a courtyard's node whole -- five cells a node each way; a door between two sectors blue;
                # - a mesh has TWO colour tables over the one geometry: its region's colour (a sector's shade of three, a
                #   courtyard the brightest), and GREY -- for a sector he has not been in. Exact, each face its own word:
                #   no tint, no chunk of two regions;
                # - been in is a SECTOR's: the play puts a word at its place in the far memory (below, at the compass).
                # A sector past a mesh's 256 vertices is cut into parts. The pause finds the parts about the cursor from
                # each four-node chunk's list of the parts that touch it (eight at most, eight words a part).
                SM_CH, SM_CW, SM_PR = 4, 4, 7                            # (a chunk's side; the window's; the parts' reach about the cursor, nodes)
                _sm_base = lambda l_: tuple(0.86 * v_ * 8.2 + 0.14 * 255 for v_ in l_)
                _GW, _GN = (1 - 2 * FAC / TILE) / 2, (1 - ALLEY_W / TILE) / 2
                _latp = (0.0, _GW, _GN, 1 - _GN, 1 - _GW)
                _lat = lambda i_: i_ // 5 + _latp[i_ % 5]
                _opn = lambda u_, v_: v_ in CITY2.adj[u_]
                _lab, _fill = _sc["lab"], {}                             # (a cell: its colour, its grey, its sector)
                # (IN TND'S OWN LOOK -- the player, of city43: "keep polishing make it look like it fits in TND". His direction:
                #  "Neon is a fundamental component of the aesthetic, not an occasional accent"; the menus live in the
                #  character's dark; obsidian underfoot. So: where he has been, the district's light WHOLE -- no white in it,
                #  a sector's shade of three; where he has not, obsidian -- a dark, faintly violet grey; a courtyard a
                #  CHECKER, node by node (the opus's black and white: his save points to be) -- white-hot and the
                #  district's light, or two obsidians; a door blue, dimmed in the dark.)
                _DOOR = ((78, 138, 204), (30, 54, 98))
                for u_ in _rt_pre:
                    x_, y_ = u_ % _S2n, u_ // _S2n
                    s_ = _lab[u_]
                    l_ = SM_PAL[_sc["theme"][s_]]
                    court_ = _sc["cls"][s_] == _cs.COURT
                    k_ = 0.6 + 0.12 * (s_ * 7 % 3)
                    c_ = tuple(min(255, int(v_ * 8.2 * k_)) for v_ in l_)
                    g_ = tuple(int(v_ * (0.8 + 0.22 * (s_ * 7 % 3))) for v_ in (40, 37, 48))
                    if court_:
                        if (x_ + y_) & 1:
                            c_, g_ = (196, 186, 166), (98, 94, 110)      # (bone, in every region: the checker's white)
                        else:
                            c_, g_ = tuple(min(255, int(v_ * 8.2 * 0.6)) for v_ in l_), (58, 54, 68)
                    lo_, hi_ = (2, 2) if u_ in CZ_TWIG else (1, 3)
                    nb_ = {}
                    for dx_, dy_ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        v_ = u_ + dx_ + dy_ * _S2n
                        nb_[(dx_, dy_)] = v_ if 0 <= x_ + dx_ < _S2n and 0 <= y_ + dy_ < _S2n and _opn(u_, v_) else None
                    plaza_ = CITY2.plaza[u_] >= 0
                    for a_ in range(5):
                        for b2_ in range(5):
                            da_ = 0 if lo_ <= a_ <= hi_ else (1 if a_ > hi_ else -1)
                            db_ = 0 if lo_ <= b2_ <= hi_ else (1 if b2_ > hi_ else -1)
                            cg_ = (c_, g_)
                            if da_ and db_:
                                ok_ = plaza_ and nb_[(da_, 0)] is not None and nb_[(0, db_)] is not None    # (a courtyard's floor)
                            elif da_ or db_:
                                v_ = nb_[(da_, db_)]
                                ok_ = v_ is not None
                                if ok_ and _lab[v_] != s_:
                                    cg_ = _DOOR
                            else:
                                ok_ = True
                            if ok_:
                                _fill[(5 * x_ + a_, 5 * y_ + b2_)] = (cg_[0], cg_[1], s_)
                # (joined into rectangles: a row's run, then rows of one span -- or columns first, whichever is the fewer;
                #  never across two sectors, nor past six nodes)
                D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
                _NL, _CAP = 5 * _S2n, 30
                _plans = []
                for flip_ in (0, 1):
                    T_ = (lambda a_, b2_: (b2_, a_)) if flip_ else (lambda a_, b2_: (a_, b2_))
                    rects_ = []
                    for j_ in range(_NL):
                        for i_ in range(_NL):
                            if T_(i_, j_) not in _fill:
                                continue
                            r_ = [i_, i_ + 1, j_, j_ + 1, _fill[T_(i_, j_)]]
                            q_ = rects_[-1] if rects_ else None
                            if q_ and q_[1] == i_ and q_[2] == j_ and q_[4] == r_[4] and i_ - q_[0] < _CAP:
                                q_[1] = i_ + 1
                            else:
                                rects_.append(r_)
                    cols_ = []
                    for r_ in sorted(rects_, key=lambda r_: (r_[0], r_[1], r_[2])):
                        q_ = cols_[-1] if cols_ else None
                        if q_ and q_[0:2] == r_[0:2] and q_[3] == r_[2] and q_[4] == r_[4] and r_[2] - q_[2] < _CAP:
                            q_[3] = r_[3]
                        else:
                            cols_.append(list(r_))
                    if flip_:
                        cols_ = [[j0_, j1_, i0_, i1_, f_] for i0_, i1_, j0_, j1_, f_ in cols_]
                    _plans.append(cols_)
                _plan = min(_plans, key=len)
                _bys = {}
                for r_ in _plan:
                    _bys.setdefault(r_[4][2], []).append(r_)

                def _sm_mesh(rs_, which_):
                    b_ = Build()
                    for i0_, i1_, j0_, j1_, f_ in rs_:
                        b_.box((_lat(i0_) - _S2n / 2) * 0.5, (_lat(i1_) - _S2n / 2) * 0.5, (_lat(j0_) - _S2n / 2) * 0.5, (_lat(j1_) - _S2n / 2) * 0.5,
                               0.0, 0.03, f_[which_], sides=[])
                    return b_

                def _sm_cut(rs_):                        # a sector's rectangles into parts a mesh holds: halved along its longer side
                    b_ = _sm_mesh(rs_, 0)
                    if len(b_.v) <= 200 and len(b_.f) <= 400:
                        return [rs_]
                    xs_, ys_ = [r_[0] + r_[1] for r_ in rs_], [r_[2] + r_[3] for r_ in rs_]
                    ax_ = 0 if max(xs_) - min(xs_) >= max(ys_) - min(ys_) else 2
                    rs_ = sorted(rs_, key=lambda r_: r_[ax_] + r_[ax_ + 1])
                    return _sm_cut(rs_[:len(rs_) // 2]) + _sm_cut(rs_[len(rs_) // 2:])
                _parts = []                              # (sector, its rectangles)
                for s_ in sorted(_bys):
                    _parts += [(s_, rs_) for rs_ in _sm_cut(_bys[s_])]
                assert len(_parts) < 1023
                _prec, _pnv, _pbox = [], [], []
                _nc = _S2n // SM_CH
                _touch = {}
                for k_, (s_, rs_) in enumerate(_parts):
                    b_, bg_ = _sm_mesh(rs_, 0), _sm_mesh(rs_, 1)
                    assert len(b_.v) <= spec.MESH_NV_MAX and len(b_.f) <= spec.MESH_NF_MAX and len(bg_.f) == len(b_.f)
                    d_ = _thing_desc(b_, f"mapp{k_}")
                    # (its grey: a word a face as the colour's are -- the tops', whole light)
                    gt_ = int(cart.cram(Table(_halves16([((c_ >> 16 & 255) >> 3) << 10 | ((c_ >> 8 & 255) >> 3) << 5 | (c_ & 255) >> 3 for *_, c_ in bg_.f])), f"mapp{k_}_g"))
                    x0_, x1_ = min(r_[0] for r_ in rs_) // 5, (max(r_[1] for r_ in rs_) - 1) // 5
                    y0_, y1_ = min(r_[2] for r_ in rs_) // 5, (max(r_[3] for r_ in rs_) - 1) // 5
                    _prec.append(d_ + [gt_, s_ | (k_ + 1) << 9, x0_ | x1_ << 6 | y0_ << 12 | y1_ << 18])
                    _pnv.append(len(b_.v))
                    _pbox.append((x0_, x1_, y0_, y1_))
                    for r_ in rs_:
                        for cx_ in range(r_[0] // (5 * SM_CH), (r_[1] - 1) // (5 * SM_CH) + 1):
                            for cy_ in range(r_[2] // (5 * SM_CH), (r_[3] - 1) // (5 * SM_CH) + 1):
                                _touch.setdefault((cx_, cy_), set()).add(k_)
                SM_PK = max(len(v_) for v_ in _touch.values())           # (the most parts a chunk's list holds)
                _cl = []
                for cy_ in range(_nc):
                    for cx_ in range(_nc):
                        ks_ = sorted(_touch.get((cx_, cy_), ()))
                        for k_ in ks_:
                            _cl += _prec[k_]
                        _cl += [0] * (8 * (SM_PK - len(ks_)))
                SM_CLIST = int(cart.cram(Table([w_ & 0xFFFFFFFF for w_ in _cl]), "city_street_parts"))
                # (the most a frame is asked: the parts whose box comes within SM_PR nodes of a cursor's node)
                _worst = (0, 0)
                for cy_ in range(_S2n):
                    for cx_ in range(_S2n):
                        ks_ = [k_ for k_, (x0_, x1_, y0_, y1_) in enumerate(_pbox) if x0_ <= cx_ + SM_PR and x1_ >= cx_ - SM_PR and y0_ <= cy_ + SM_PR and y1_ >= cy_ - SM_PR]
                        _worst = max(_worst, (sum(_pnv[k_] for k_ in ks_), len(ks_)))
                _wn = max(len([1 for (x0_, x1_, y0_, y1_) in _pbox if x0_ <= cx_ + SM_PR and x1_ >= cx_ - SM_PR and y0_ <= cy_ + SM_PR and y1_ >= cy_ - SM_PR])
                          for cy_ in range(0, _S2n, 2) for cx_ in range(0, _S2n, 2))
                print(f"streetmap: {len(_parts)} parts of {len(_bys)} sectors, {sum(_pnv)} vertices, {len(_plan)} rectangles; a chunk's list {SM_PK}; "
                      f"about a cursor at most {_worst[0]} vertices ({_worst[1]} parts), {_wn} parts")
                SM_NSLOT = 36
            # THE SECTORS' RECORDS (the player, of city34: "the selectable for targeting is at the sector level"): eight words
            # a sector -- its own mesh's descriptor (its tiles in its region's frame, a little proud of the scene's: laid over
            # it when it is chosen), the node nearest its middle with its region and its number, and the sector the cursor
            # goes to each way (east, north, west; south): the nearest whose middle lies within the quarter turn that way
            _cen = []
            for s_ in range(_sc["S"]):
                xs_, ys_ = [u_ % _S2n for u_ in _sc["nodes"][s_]], [u_ // _S2n for u_ in _sc["nodes"][s_]]
                mx_, my_ = sum(xs_) / len(xs_), sum(ys_) / len(ys_)
                _cen.append((mx_, my_, min(_sc["nodes"][s_], key=lambda u_: (u_ % _S2n - mx_) ** 2 + (u_ // _S2n - my_) ** 2)))
            _rec, _sm_nodoor = [], [0]
            for s_ in range(_sc["S"]):
                cx2_, cy2_, sc_ = _sm_frame[f"mapr{_sc['region'][s_]}"]
                b_ = Build()
                ns_ = set(_sc["nodes"][s_])
                h_ = (_hk[_sc["cls"][s_]] + 0.12) * max(0.5, sc_)
                for u_ in _sc["nodes"][s_]:
                    x_, y_ = u_ % _S2n, u_ // _S2n
                    if len(b_.v) + 8 > spec.MESH_NV_MAX or len(b_.f) + 12 > spec.MESH_NF_MAX:
                        break                                             # (a sector past a mesh's size: as much of it as fits)
                    in_ = lambda dx_, dy_: 0 <= x_ + dx_ < _S2n and 0 <= y_ + dy_ < _S2n and (x_ + dx_) + (y_ + dy_) * _S2n in ns_
                    b_.box((x_ + 0.16 * (not in_(-1, 0)) - cx2_ / 2) * sc_, (x_ + 1 - 0.16 * (not in_(1, 0)) - cx2_ / 2) * sc_,
                           (y_ + 0.16 * (not in_(0, -1)) - cy2_ / 2) * sc_, (y_ + 1 - 0.16 * (not in_(0, 1)) - cy2_ / 2) * sc_, 0.0, h_,
                           (250, 250, 250), sides=[d_ for d_ in ((1, 0), (-1, 0), (0, 1), (0, -1)) if not in_(*d_)])
                nb_ = []
                for dx_, dy_ in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    best_ = min(((((_cen[t_][0] - _cen[s_][0]) ** 2 + (_cen[t_][1] - _cen[s_][1]) ** 2), t_) for t_ in range(_sc["S"]) if t_ != s_
                                 and (_cen[t_][0] - _cen[s_][0]) * dx_ + (_cen[t_][1] - _cen[s_][1]) * dy_ > 0
                                 and abs((_cen[t_][0] - _cen[s_][0]) * dy_ - (_cen[t_][1] - _cen[s_][1]) * dx_)
                                 <= (_cen[t_][0] - _cen[s_][0]) * dx_ + (_cen[t_][1] - _cen[s_][1]) * dy_), default=(0, s_))
                    nb_.append(best_[1])
                # (a door from it: each to the way its door lies from the sector's middle, nearest first; a fifth has none)
                dn_, cand_ = [511] * 4, []
                for (a_, b2_), (u_, v_) in list(_sc["doors"].items()) + list(_sc["shortcuts"].items()):
                    if s_ in (a_, b2_):
                        t_ = b2_ if a_ == s_ else a_
                        ex_, ey_ = (u_ % _S2n + v_ % _S2n) / 2 - _cen[s_][0], (u_ // _S2n + v_ // _S2n) / 2 - _cen[s_][1]
                        for k_, (dx_, dy_) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
                            cand_.append((-(ex_ * dx_ + ey_ * dy_) / (abs(ex_) + abs(ey_) + 1e-6), t_, k_))
                for _, t_, k_ in sorted(cand_):
                    if dn_[k_] == 511 and t_ not in dn_:
                        dn_[k_] = t_
                _sm_nodoor[0] += len({t_ for _, t_, _ in cand_}) - sum(1 for t_ in dn_ if t_ != 511)
                _rec += ([0] * 5 if STREETMAP else _thing_desc(b_, f"maps{s_}")) + [_cen[s_][2] | _sc["region"][s_] << 12 | s_ << 16, nb_[0] | nb_[1] << 9 | nb_[2] << 18, nb_[3] | s_ << 9,
                                                         dn_[0] | dn_[1] << 9 | dn_[2] << 18, dn_[3] | 1 << 9]
            # (...and a record a REGION after them -- the player, of the zoom: "the selection is at a higher level": far
            #  out the cursor goes region to region. The same eight words: no mesh; the node and the sector at its middle;
            #  its neighbours the regions' records)
            SM_NS = _sc["S"]
            _rc = []
            for r_ in range(_sc["nreg"]):
                ss_ = [s_ for s_ in range(SM_NS) if _sc["region"][s_] == r_]
                wt_ = sum(len(_sc["nodes"][s_]) for s_ in ss_)
                mx_ = sum(_cen[s_][0] * len(_sc["nodes"][s_]) for s_ in ss_) / wt_
                my_ = sum(_cen[s_][1] * len(_sc["nodes"][s_]) for s_ in ss_) / wt_
                _rc.append((mx_, my_, min(ss_, key=lambda s_: (_cen[s_][0] - mx_) ** 2 + (_cen[s_][1] - my_) ** 2)))
            for r_ in range(_sc["nreg"]):
                nb_ = []
                for dx_, dy_ in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    best_ = min(((((_rc[t_][0] - _rc[r_][0]) ** 2 + (_rc[t_][1] - _rc[r_][1]) ** 2), t_) for t_ in range(_sc["nreg"]) if t_ != r_
                                 and (_rc[t_][0] - _rc[r_][0]) * dx_ + (_rc[t_][1] - _rc[r_][1]) * dy_ > 0
                                 and abs((_rc[t_][0] - _rc[r_][0]) * dy_ - (_rc[t_][1] - _rc[r_][1]) * dx_)
                                 <= 1.5 * ((_rc[t_][0] - _rc[r_][0]) * dx_ + (_rc[t_][1] - _rc[r_][1]) * dy_)), default=(0, r_))
                    nb_.append(SM_NS + best_[1])
                _rec += [0, 0, 0, 0, 0, _cen[_rc[r_][2]][2] | r_ << 12 | _rc[r_][2] << 16, nb_[0] | nb_[1] << 9 | nb_[2] << 18, nb_[3] | (SM_NS + r_) << 9, 0, 0]
            print(f"sectormap: door neighbours past a sector's four ways: {_sm_nodoor[0]}")
            assert SM_NS + _sc["nreg"] < 512
            SM_SECT = int(cart.cram(Table([w_ & 0xFFFFFFFF for w_ in _rec]), "city_sector_records"))
            print(f"sectormap: {_sc['S']} sectors' records and meshes")
    print("courtyards: vertices", {k_: sum(len(t_[5].v) for t_ in _AR_BOX[k_]) for k_ in _AR_DESC},
          "faces", {k_: sum(len(t_[5].f) for t_ in _AR_BOX[k_]) for k_ in _AR_DESC})

PARK_CSRC = cart.cram(Table(_cols), "park_colours")
_tpl, _verts, PARK_KSTART, PARK_KCNT = [], [], [], []
for _nm, _top, _boxes in PARK_STATIONS:
    PARK_KSTART.append(len(_tpl))
    PARK_KCNT.append(len(_boxes))
    for b_ in _boxes:
        shape_ = len(_verts) // 4
        for lv_ in range(4):
            tau_ = _q(PARK_TAU[lv_])
            lo_ = _q(b_["top"]) + ((_q(b_["tt"]) * tau_) >> 16)
            h_ = (lo_ + _q(b_["amp"])) if b_["motion"] == RISES else _q(0.4) if b_["motion"] == ORB else lo_
            m_ = _park_box_mesh(b_["ln"], b_["v1"] - b_["v0"], h_ / ONE)
            assert [f_[:3] for f_ in m_.f] == [f_[:3] for f_ in _ref.f], "a box of another topology"
            _verts.append(_halves16([(c_ + (1 << PARK_SHIFT >> 1)) >> PARK_SHIFT for v_ in m_.v for c_ in v_]))
        (x0_, _), (x1_, _) = lab_xz(0, b_["v1"]), lab_xz(0, b_["v0"])
        _tpl.append([_q(b_["gap"]), _q(b_["gt"]), _q(b_["ln"]), x0_, x1_, _q(b_["top"]), _q(b_["tt"]),
                     b_["motion"] | b_["role"] << 2 | int(b_["adv"]) << 8, _q(b_["amp"]), shape_])
for b_ in YARD_BOXES:                           # (a box its own corners: the room is one tightness)
    h_ = (b_["top"] + b_["amp"]) if b_["motion"] == RISES else 0.4 if b_["motion"] == ORB else b_["top"]
    m_ = _park_box_mesh(b_["u1"] - b_["u0"], b_["v1"] - b_["v0"], h_)
    assert [f_[:3] for f_ in m_.f] == [f_[:3] for f_ in _ref.f], "a box of another topology"
    _verts.append(_halves16([(c_ + (1 << PARK_SHIFT >> 1)) >> PARK_SHIFT for v_ in m_.v for c_ in v_]))
PARK_VW = len(_verts[0])
assert all(len(v_) == PARK_VW for v_ in _verts)
PARK_VSRC = cart.cram(Table([w_ for v_ in _verts for w_ in v_]), "park_corners")
# THE RING: a row a box -- its bounds in the room (x0 x1 z0 z1, z as generated), its low top and how far it
# moves, what it is (motion | role << 2 | station's mode << 4 | station << 8), its phase, its cart mesh's five
# words, and this frame's slide, top and the slide's step (for him, riding it)
R_X0, R_X1, R_Z0, R_Z1, R_LO, R_AMP, R_INFO, R_PH, R_DESC, R_DZ, R_TOP, R_DD = 0, 1, 2, 3, 4, 5, 6, 7, 8, 13, 14, 15
_rows0 = [0] * (PARK_K * PARK_RW)
for r_ in range(PARK_K):
    _rows0[r_ * PARK_RW + R_Z0] = PARK_INVALID
for r_, b_ in enumerate(YARD_BOXES):            # (the room: a row a box, written once)
    w_ = [0] * PARK_RW
    (w_[R_X0], _), (w_[R_X1], _) = lab_xz(0, b_["v1"]), lab_xz(0, b_["v0"])
    (_, w_[R_Z0]), (_, w_[R_Z1]) = lab_xz(b_["u0"], 0), lab_xz(b_["u1"], 0)
    w_[R_LO] = w_[R_TOP] = _q(b_["top"])
    w_[R_AMP], w_[R_PH] = _q(b_["amp"]), b_["ph"]
    w_[R_INFO] = b_["motion"] | b_["kind"] << 4
    w_[R_DESC:R_DESC + 5] = [PARK_NV | PARK_NF << 16, int(PARK_VSRC) + PARK_VW * r_, int(PARK_FSRC),
                             int(PARK_CSRC) + PARK_CW * (PARK_KINDS if b_["motion"] == ORB else b_["kind"]), PARK_SHIFT]
    _rows0[r_ * PARK_RW:(r_ + 1) * PARK_RW] = w_
if ARENAS:                                       # THE ARENAS' BLOCK: the map, the bound, the mouths, the town, the boxes
    def _ar_rows(k_):
        rw_ = list(_rows0) if k_ == 0 else [0] * (PARK_K * PARK_RW)
        if k_ == 0:
            return rw_
        for r_ in range(PARK_K):
            rw_[r_ * PARK_RW + R_Z0] = PARK_INVALID
        for r_, (u0_, u1_, v0_, v1_, top_, _) in enumerate(_AR_BOX[k_]):
            w_ = [0] * PARK_RW
            (w_[R_X0], _), (w_[R_X1], _) = lab_xz(0, v1_), lab_xz(0, v0_)
            (_, w_[R_Z0]), (_, w_[R_Z1]) = lab_xz(u0_, 0), lab_xz(u1_, 0)
            w_[R_LO] = w_[R_TOP] = _q(top_)
            w_[R_INFO] = STILL | YK << 4
            w_[R_DESC:R_DESC + 5] = _AR_DESC[k_][r_]                     # (its own mesh)
            rw_[r_ * PARK_RW:(r_ + 1) * PARK_RW] = w_
        return rw_
    _AR_W = [[w_ & 0xFFFFFFFF for part_ in a_ for w_ in part_] + [w_ & 0xFFFFFFFF for w_ in _ar_rows(k_)] for a_, k_ in zip(_AR, _AR_ORDER)]
    _CY_W = [[w_ & 0xFFFFFFFF for part_ in a_ for w_ in part_] + [w_ & 0xFFFFFFFF for w_ in _ar_rows(("b", k_) if CITYBOX else k_)] for a_, k_ in zip(_ARC, _CY_ORDER)]
    AR_LEN = len(_AR_W[0])
    assert all(len(a_) == AR_LEN for a_ in _AR_W + _CY_W) and AR_LEN <= spec.DMA_MAX
    if CITYSEAM:
        # THE CITY, SEAMLESS. The courtyards were seven windows, each its plaza and the streets two nodes out, and any
        # street 27 out was a cut to the next one's way in: most of each way between them (3 to 11 nodes) was never
        # walked, and a street led wherever the run went next. Now the city is one place. Every rule is still written
        # about the origin (THE CITY IS TURNED, NOT LEFT), and the turning is made unseen: the block is the NEAREST
        # plaza's (nearer at all, to be changed), and when another is, at a frame's end, the next block comes in and
        # everything that has a place in the world is moved by the way from one plaza to the other -- the same city
        # under him either side of it. What is drawn is no longer the block's rows: twelve rows about him, the 4 x 4
        # nodes round the corner he is nearest less their corners, made from the map when he crosses half a node. HIS
        # bound (and the lens's) is the map itself -- the city's own test on every node, an alley's width where the
        # piece is an alley's; a body's is still its courtyard's squares. A courtyard's fight begins when he stands in
        # its plaza and it is not cleared; a fight he walks away from is not his (the floor given back, nobody left);
        # the far end cleared, the judgment. The town's last eight rows in the city's blocks: the kinds' pieces, the
        # plazas' places, and the run's cells (never moved by the block's coming: two moves, around them).
        CZ_ROWS = 12
        _smo = CS * CS + 4 * _NAL + 4 * _NM + 5 * CZ_ROWS                  # (the table's offset in a block)
        assert _smo + len(KINDS) + (0 if CITYBOX else len(CITY.plazas)) + 13 <= CS * CS + 4 * _NAL + 4 * _NM + 5 * _NT
        assert _CY_ORDER == list(range(len(CITY2.anchors if CITYBOX else CITY.plazas)))
        _smk = []
        for k_, kd_ in enumerate(KINDS):
            if 2 not in kd_ and kd_ in _pn and not CZ_WIDE:
                d_, nw_ = _pn[kd_], 1
            else:
                d_, nw_ = PIECE_M[k_], 0
            f_ = PIECE_FAR.get(d_) or PIECE_FAR[PIECE_M[KINDS.index(_PLAIN_ALT[kd_])]]
            assert d_ < 1 << 14 and f_ < 1 << 14
            _smk.append(d_ | f_ << 14 | nw_ << 28)
        CZ_NARROW = sum(1 << k_ for k_, w_ in enumerate(_smk) if w_ >> 28)
        # (the player, 2026-12-14, of city8: "can we make it so its seemeless no white falsh and it just feels like one
        #  continuous city? staring at the furthest point and the goal is to reach the furthest point"): THE RUN IS THE
        #  CITY'S LONGEST WAY -- he wakes at one end (the city's start, the dead end at one end of its longest street)
        #  and the run is over when he stands at the other (the node farthest from it by the streets).
        _CZC = CITY2 if CITYBOX else CITY          # (the city the page walks: CITYBOX's, or the Forge's own)
        def _cz_far(s_):
            dd_, q_ = {s_: 0}, [s_]
            while q_:
                v_ = q_.pop(0)
                for w_ in _CZC.adj[v_]:
                    if w_ not in dd_:
                        dd_[w_] = dd_[v_] + 1
                        q_.append(w_)
            return dd_
        _czd = _cz_far(_CZC.start)
        CZ_GOALN = max(_czd, key=_czd.get)
        CZ_LONG = _czd[CZ_GOALN]
        _sx_, _sy_ = _CZC.xy(_CZC.start)
        _CZP = CITY2.anchors if CITYBOX else CITY.plazas   # (the blocks' places: CITYBOX's anchors, or the plazas)
        CZ_SK = min((k_ for k_, (px_, py_) in enumerate(_CZP)
                     if 1 - PX0 <= _sx_ - px_ <= CS - 2 - PX0 and 1 - PY0 <= _sy_ - py_ <= CS - 2 - PY0),
                    key=lambda k_: abs(2 * _sx_ - 2 * _CZP[k_][0] - 1) + abs(2 * _sy_ - 2 * _CZP[k_][1] - 1))
        _pkx_, _pky_ = _CZP[CZ_SK]
        CZ_START = (int(round((OYA - (_sy_ - _pky_ + PY0) * TILE) * ONE)), int(round(((_sx_ - _pkx_ + PX0) * TILE - OXA) * ONE)))
        _sk_ = next(k_ for k_ in range(4) if (SIDES2 if CITYBOX else SIDES)[_CZC.start][k_])
        CZ_SYAW = int(round(np.arctan2(city.DIRS[_sk_][1], city.DIRS[_sk_][0]) * 1024 / (2 * np.pi))) & 1023
        CZ_GOAL = tuple(2 * c_ for c_ in _CZC.xy(CZ_GOALN))
        print(f"cityseam: the run from {_CZC.xy(_CZC.start)} (plaza {CZ_SK}'s block) to {_CZC.xy(CZ_GOALN)}, {CZ_LONG} nodes")
        if CITYBOX:                              # (CITYBOX: each plaza's air its district's; the places 8 bits a way, and
            _czd7 = [CITY2.district[px_ + py_ * CITY2.size] for px_, py_ in CITY2.anchors]        #  table in data memory,
            _czair = [CZ_AIR[d_] for d_ in _czd7]                                                  #  a word a plaza: x, y,
            _smp = []                                                                              #  its floor, district;
            _czstep = int(os.environ.get("TND_CITYBOX_STEP", 3))                                  #  bit 30 cleared. Its
            # (GANGS, the player of city18: "7 visible at time but the streets containing alot more": an anchor's word
            #  carries the size of a street gang about it -- 6 and three for each step of the mean danger there)
            _czgk = float(os.environ.get("TND_GANG_K", 7.0))          # (city21's "alot more": 18 and seven a step)
            _czgang = [min(250, int(18 + _czgk * round(np.mean([CITY2.danger[x_ + y_ * CITY2.size]
                                                        for y_ in range(max(0, ay_ - 6), min(64, ay_ + 8))
                                                        for x_ in range(max(0, ax_ - 6), min(64, ax_ + 8))]))))
                       for ax_, ay_ in CITY2.anchors]
            print("citybox: gangs", _czgang)
            CZ_PW = [px_ | py_ << 6 | dg_ << 16 | d_ << 24
                     for (px_, py_), dg_, d_ in zip(CITY2.anchors, _czgang, _czd7)]
            assert len(CITY2.anchors) <= 32                                                         #  NOT in data memory:
            #  each block carries its own plaza's word, CZ_OWN; the nearest is found by the program, a plaza at a time,
            #  and the best one's word kept, CZ_BW; cleared, CZ_CLR's bit)

        else:
            _czair = CZ_AIR if CITYLOOK else [_AR_FOG[k_] for k_ in range(len(CITY.plazas))]
            _smp = [px_ | py_ << 4 | _czair[k_] << 8 for k_, (px_, py_) in enumerate(CITY.plazas)]   # (its place; its fog)
        # (a plaza can be a node's block only if the node is in its turned map a node in from the edge -- so the node
        #  past him is always in it: the city's corner (0, 0) is not in its nearest plaza's at all. Every node has one)
        for v_ in range(_CZC.size ** 2):
            tx_, ty_ = _CZC.xy(v_)
            assert any(1 - PX0 <= tx_ - px_ <= CS - 2 - PX0 and 1 - PY0 <= ty_ - py_ <= CS - 2 - PY0
                       for px_, py_ in _CZP), v_
        for b_ in _CY_W:
            b_[_smo:_smo + len(_smk)] = _smk
            b_[_smo + len(_smk):_smo + len(_smk) + len(_smp)] = _smp
        if CITYLOOK:
            # (CITYLOOK: the city's pieces' descriptors -- eight where the alleys' mouths were (the wide city has none),
            #  the ninth after the frame's scratch -- and each district's light; and each block's air its district's)
            assert len(KINDS) == 9 and 4 * _NM >= 40
            _czm = CS * CS + 4 * _NAL
            _cz_dslot = [_czm + 5 * i_ for i_ in range(8)] + [_smo + len(_smk) + len(_smp) + 9]
            _cz_tint = _smo + len(_smk) + len(_smp) + 9 + 5
            assert _cz_tint + len(CZ_LIGHT) <= CS * CS + 4 * _NAL + 4 * _NM + 5 * _NT
            if CITYBOX:
                _cz_own = _cz_tint + len(CZ_LIGHT)
                assert _cz_own + 10 <= CS * CS + 4 * _NAL + 4 * _NM + 5 * _NT
                if os.environ.get("ZETA_WINDOW"):     # (a measuring aid: the block's window, its words used and left)
                    print(f"window: {CS * CS + 4 * _NAL + 4 * _NM + 5 * _NT} words (map {CS * CS}, alleys {4 * _NAL}, mouths {4 * _NM}, rows {5 * _NT}); "
                          f"used to {_cz_own + 10}; left {CS * CS + 4 * _NAL + 4 * _NM + 5 * _NT - _cz_own - 10}; rows used {5 * CZ_ROWS} at {CS * CS + 4 * _NAL + 4 * _NM}; "
                          f"kinds {len(KINDS)} table at {_smo}, mouths' slots used by the city's descriptors {_czm}..{_czm + 40}")
                for i_, b_ in enumerate(_CY_W):
                    b_[_cz_own] = CZ_PW[_CY_ORDER[i_]]
                    b_[_cz_own + 1:_cz_own + 9] = [0] * 8          # (the search's cells, the pause's view: near; the fight's)
                    # (THE SEALS, the player of city20: "the ring on the couryard is off" -- it stood at the block's middle,
                    #  an anchor now, nothing: the courtyards in this window nearest its middle, four at most, a byte
                    #  each -- the corner their nodes share, x then y in the window -- for a seal each)
                    ax_, ay_ = CITY2.anchors[_CY_ORDER[i_]]
                    cs_ = sorted(((abs(qx_ - ax_) + abs(qy_ - ay_), qx_ - ax_ + PX0, qy_ - ay_ + PY0) for qx_, qy_ in CITY2.plazas
                                  if 1 <= qx_ - ax_ + PX0 <= CS - 2 and 1 <= qy_ - ay_ + PY0 <= CS - 2))[:4]
                    b_[_cz_own + 9] = sum((wx_ | wy_ << 4) << 8 * j_ for j_, (_, wx_, wy_) in enumerate(cs_))
            for i_, b_ in enumerate(_CY_W):
                for k_, kd_ in enumerate(KINDS):
                    b_[_cz_dslot[k_]:_cz_dslot[k_] + 5] = CZ_DESC[kd_]
                b_[_cz_tint:_cz_tint + len(CZ_LIGHT)] = [r_ << 27 | g_ << 22 | bl_ << 17 | spec.OBJ_OTINT for r_, g_, bl_ in CZ_LIGHT]
                b_[0] = _czair[_CY_ORDER[i_]] if CITYBOX else CZ_AIR[_CY_ORDER[i_]]
    AR_BLK = cart.data(Table(_AR_W[0]), "arena_block")
    AR_CRAM = cart.cram(Table([w_ for a_ in _AR_W for w_ in a_]), "arena_blocks")
    if CITYSEAM and CITYLOOK:                    # (the kinds' table: the city's pieces, where its blocks carry them)
        for b_ in _CY_W:
            for k_ in range(len(KINDS)):
                b_[_smo + k_] = (int(AR_BLK) + _cz_dslot[k_]) | (b_[_smo + k_] & ~0x3FFF & 0xFFFFFFFF)
        if CZ_TWIGS:
            # (CITYTWIGS: the kinds' table again in the block's alleys' words -- the city's page never reads them as alleys
            #  (its bound is the map) -- the wide nine at +0, the narrow at +16 on (a shape with no narrow form: its wide
            #  word), and the narrow forms' descriptors in what is left: +9 and +25 on)
            assert CITYBOX and len(KINDS) == 9 and 4 * _NAL >= 48 and len(CZ_DESCN) <= 5
            _ta = CS * CS
            _ds = [_ta + 9] + [_ta + 25 + 5 * j_ for j_ in range(4)]
            for b_ in _CY_W:
                b_[_ta:_ta + 9] = b_[_smo:_smo + 9]
                b_[_ta + 9:_ta + 48] = [0] * 39
                j_ = 0
                for k_, kd_ in enumerate(KINDS):
                    if kd_ in CZ_DESCN:
                        b_[_ds[j_]:_ds[j_] + 5] = CZ_DESCN[kd_]
                        b_[_ta + 16 + k_] = (int(AR_BLK) + _ds[j_]) | (b_[_smo + k_] & (0x3FFF << 14)) | 1 << 28
                        j_ += 1
                    else:
                        b_[_ta + 16 + k_] = b_[_smo + k_]
    CY_CRAM = cart.cram(Table([w_ for a_ in _CY_W for w_ in a_]), "city_blocks") if CITYRUN else None
    CY_N = len(_CY_ORDER)
    # (THE CITY's mode, his choice on the ladder: a word at the display list's top -- no film's image lays it, so the
    #  title's film after a city run replays in the city's courtyards)
    CITYF = int(cart.tail_top(Table([1 if CITYSEAM and os.environ.get("TND_CITYPAGE") == "1" else 0]), "city_on")) if CITYRUN else None
    CMAP = int(AR_BLK)
    if CITYBOX:                                  # (CITYBOX: the block's own plaza's word, and the best one's)
        CZ_OWN, CZ_BW = CMAP + _cz_own, CMAP + _cz_own + 1
        CZ_WD, CZ_SB, CZ_WP = CMAP + _cz_own + 2, CMAP + _cz_own + 3, CMAP + _cz_own + 4   # (the search's: a word, its third, where)
        CZ_FID, CZ_FX, CZ_FZ = CMAP + _cz_own + 6, CMAP + _cz_own + 7, CMAP + _cz_own + 8  # (the courtyard he stands in; its middle)
        CZ_SEALS = CMAP + _cz_own + 9                                                         # (the window's courtyards: seals)
    ALLEY_T = CMAP + CS * CS

    def _sm_load(g_):
        """( src -- ) a city block in, all but its fog (CITYSEAM)"""
        g_.push(1).emit("add").store(spec.DMA_SRC).push(int(AR_BLK) + 1).store(spec.DMA_DST)
        g_.push(AR_LEN - 1).store(spec.DMA_LEN).set(spec.DMA_GO, 1)
    MOUTH_T = ALLEY_T + 4 * _NAL if _NM else None
    AR_TOWN = ALLEY_T + 4 * _NAL + 4 * _NM
    PARK_ROWS = AR_TOWN + 5 * _NT
    AR_FOG, AR_IDX, AR_N = CMAP, CMAP + 1, len(_AR_ORDER)
    if CITYSEAM:
        CZ_KT = AR_TOWN + 5 * CZ_ROWS
        CZ_KTW = CMAP + CS * CS if CZ_TWIGS else CZ_KT       # (CITYTWIGS: the kinds' table the readers read)
        assert CZ_KT == CMAP + _smo
        CZ_PT = CZ_KT + len(KINDS)
        _NPB = len(_smp)                         # (the plaza table's words in a block: none with CITYBOX's)
        # (the frame's own scratch, in the block's rows after the tables -- the block's coming writes over them, at a
        #  frame's end; the RUN'S cells past the frame -- the fight on, the courtyards cleared, his corner, the turn asked
        #  -- in the display list's tail: the music's frame takes the second mover every frame, so the block comes in by
        #  ONE move, all of it but its fog)
        (CZ_I, CZ_P, CZ_T, CZ_A, CZ_C, CZ_TX, CZ_TY, CZ_DB, CZ_KB) = range(CZ_PT + _NPB, CZ_PT + _NPB + 9)
        CZ_PLM, CZ_PLS = (63, 6) if CITYBOX else (15, 4)            # (a plaza's place: x, then y, this many bits each)
        assert CZ_KB < AR_TOWN + 5 * _NT
        from zeta.forge import Sym as _Sym
        _tr = cart._spill[1]
        assert _tr[0] + 4 <= _tr[1], "the display list's tail is full"
        _czr = _Sym(_tr[0], "city_run", 4)
        _tr[0] += 4
        cart._data.append((_czr, Table([0] * 4)))
        CZ_FON, CZ_CLR, CZ_ANC, CZ_RB = (int(_czr) + k_ for k_ in range(4))
        if CITYBOX:                              # (CITYBOX: the plazas' words, where the run's cells are)
            assert all(x_ % 2 == 0 and y_ % 2 == 0 for x_, y_ in CITY2.anchors)
            _czh = [x_ // 2 | (y_ // 2) << 5 for x_, y_ in CITY2.anchors]           # (three places a word: each half its
            _czpk = [sum(h_ << 10 * j_ for j_, h_ in enumerate(_czh[i_:i_ + 3])) for i_ in range(0, len(_czh), 3)]   # x, y)
            CZ_PT = int(cart.data(Table(_czpk), "city_box_plazas", borrow="auto"))   # (read-only: a borrowed constant)
            # (the courtyards' dangers, four bits each, eight a word -- read-only; and the second word of their cleared
            #  bits, the tail's last: 64 courtyards at most, numbered from 1 in the map's words)
            assert len(CITY2.plazas) <= 63
            _czdg = CITY2.plaza_danger + [0] * (-len(CITY2.plaza_danger) % 8)
            CZ_DGT = int(cart.data(Table([sum(_czdg[i_ + j_] << 4 * j_ for j_ in range(8)) for i_ in range(0, len(_czdg), 8)]),
                                   "city_box_danger", borrow="front"))
            assert _tr[0] + 1 <= _tr[1], "the display list's tail is full"
            _cl2 = _Sym(_tr[0], "city_cleared2", 1)
            _tr[0] += 1
            cart._data.append((_cl2, Table([0])))
            CZ_CLR2 = int(_cl2)
        if CITYPAGE:
            assert _tr[0] + 2 <= _tr[1], "the display list's tail is full"
            _pgc = _Sym(_tr[0], "city_page", 2)
            _tr[0] += 2
            cart._data.append((_pgc, Table([0, 0])))
            PAGEC = int(_pgc)
            CZ_CD = PAGEC + 1                            # (PATROL: frames until the streets may send another)
            assert _tr[0] + 7 <= _tr[1], "the display list's tail is full"
            _pts = _Sym(_tr[0], "patrol_scratch", 7)
            _tr[0] += 7
            cart._data.append((_pts, Table([0] * 7)))
            CZ_DR, CZ_DRV = int(_pts) + 5, int(_pts) + 6         # (CITYDRIFT: the walker's way, N E S W; and whether it walks)
            CZ_W1, CZ_ST, CZ_SN, CZ_NX, CZ_NY = (int(_pts) + k_ for k_ in range(5))
        print(f"cityseam: {len(KINDS)} kinds ({bin(CZ_NARROW)} alleys), the run's cells at {CZ_FON}")
        CZ_TINT = CMAP + _cz_tint if CITYLOOK else None
    print(f"arenas: {AR_N} plazas {_AR_ORDER}, a block of {AR_LEN} words; opened {[sum(1 for i_ in range(_NAL) if a_[1][4 * i_ + 1]) for a_ in _AR]}; boxes {[len(_AR_BOX[k_]) for k_ in _AR_ORDER]}")
else:
    PARK_ROWS = cart.data(Table(_rows0), "park_rows")
# THE WINDOW: the nearest rows' bounds, as the tests read them -- raw, then out by a body's reach (0.35), the top,
# the row; an empty slot's x0 and X0 are past everything, so its first test fails
S_X0, S_X1, S_Z0, S_Z1, S_XX0, S_XX1, S_ZZ0, S_ZZ1, S_TOP, S_ID = range(PARK_SW)
PARK_SLOTS = cart.data(Table([PARK_INVALID if f_ in (S_X0, S_XX0) else 0 for _ in range(PARK_NS) for f_ in range(PARK_SW)]),
                       "park_slots")

def SLC(s_, f_):
    return int(PARK_SLOTS) + s_ * PARK_SW + f_
(PARK_GZ, PARK_GN, PARK_HEAD, PARK_RA, PARK_RI, PARK_SN, PARK_SB, PARK_BI, PARK_BC, PARK_KIND, PARK_LVL, PARK_TAUV,
 PARK_PZ0, PARK_T0, PARK_CUR, PARK_DONE) = (cart.var("park_" + k_) for k_ in (
    "gen_z", "gen_n", "head", "ra", "ri", "sn", "sb", "bi", "bc", "kind", "lvl", "tau", "prev_z0", "t0", "cur", "done"))
PARK_ST, PARK_ROLE = cart.var("park_st"), cart.var("park_role")
PARK_GZL = cart.data(Table([0] * len(PARK_LANES)), "park_lane_z")
PARK_GNL = cart.data(Table([0] * len(PARK_LANES)), "park_lane_n")
PARK_LANE, PARK_LXV, PARK_LMV, PARK_LCV, PARK_M, PARK_ORBS = (cart.var("park_" + k_) for k_ in (
    "lane", "lane_x", "lane_m", "lane_c", "motion", "orbs"))

def _absl(g_):
    """( v -- |v| )"""
    a_ = g_.label("pkabs")
    g_.emit("dup").push(0).emit("lt", f"jz {a_}").push(0).emit("swap", "sub")
    g_.mark(a_)

def _rf(g_, f_):
    """( -- v ) this row's field"""
    g_.load(PARK_RA).push(f_).emit("add", "loadi")

def _wf(g_, f_):
    """( v -- ) into this row's field"""
    g_.load(PARK_RA).push(f_).emit("add", "storei")

def park_unfold(g_):
    """THE COURSE, A STATION A FRAME: while the next station starts within PARK_AHEAD of him, it is
            unfolded into the ring -- its mode the tutor's for the first ten, then a hash of its number; its
            tightness rising every eight; each box's gap its base plus TAU times the mode's reach"""
    return
    u_ = g_.label("pkgen")
    for l_, (lv_, mir_) in enumerate(PARK_LANES):             # (the first lane whose course is too short ahead)
        g_.load(int(PARK_GZL) + l_).load(PZ).push32(_q(PARK_AHEAD)).emit("add", "lt", f"jz {u_}_n{l_}")
        g_.set(PARK_LANE, l_).push32(_q(lv_)).store(PARK_LXV).set(PARK_LMV, int(mir_))
        g_.push32(lab_xz(0, 0)[0] * 2 - _q(lv_)).store(PARK_LCV)
        g_.load(int(PARK_GZL) + l_).store(PARK_GZ).load(int(PARK_GNL) + l_).store(PARK_GN).emit(f"jmp {u_}_go")
        g_.mark(f"{u_}_n{l_}")
    g_.emit(f"jmp {u_}")
    g_.mark(f"{u_}_go")
    g_.load(PARK_LANE).emit(f"jz {u_}_l0")
    g_.load(PARK_GN).emit("shr 3").push(1).emit("add", f"jmp {u_}_lv")              # (the side lanes: harder at once)
    g_.mark(f"{u_}_l0")
    g_.load(PARK_GN).push(len(PARK_TUTOR)).emit("lt", f"jz {u_}_h")
    g_.push(int(PARK_TUT)).load(PARK_GN).emit("add", "loadi").store(PARK_KIND).set(PARK_LVL, 0).emit(f"jmp {u_}_k")
    g_.mark(f"{u_}_h")
    g_.load(PARK_GN).push(len(PARK_TUTOR)).emit("sub", "shr 3").push(1).emit("add")
    g_.mark(f"{u_}_lv")
    g_.emit("dup").push(3).emit("swap", "lt", f"jz {u_}_m3", "drop").push(3)       # (min 3)
    g_.mark(f"{u_}_m3")
    g_.store(PARK_LVL)
    g_.load(PARK_GN).emit("shl 2").load(PARK_LANE).emit("or").push32(0x9E3779B1).emit("mul", "dup", "shr 15", "xor", "shr 4")
    g_.push(0xFFFF).emit("and").push(PARK_KINDS).emit("mul", "shr 16").store(PARK_KIND)
    g_.mark(f"{u_}_k")
    g_.push(int(PARK_TAU_T)).load(PARK_LVL).emit("add", "loadi").store(PARK_TAUV)
    g_.push(int(PARK_KS)).load(PARK_KIND).emit("add", "loadi").store(PARK_BI)
    g_.push(int(PARK_KC)).load(PARK_KIND).emit("add", "loadi").store(PARK_BC)

    def tf_(k_):
        g_.load(PARK_BI).push(k_).emit("add", "loadi")
    g_.mark(f"{u_}_b")                                         # a box: the ring's next row
    g_.load(PARK_HEAD).push(PARK_RW).emit("mul").push(int(PARK_ROWS)).emit("add").store(PARK_RA)
    g_.addi(PARK_HEAD, 1)
    g_.load(PARK_HEAD).push(PARK_K).emit("eq", f"jz {u_}_hk")
    g_.set(PARK_HEAD, 0)
    g_.mark(f"{u_}_hk")
    tf_(1)
    g_.load(PARK_TAUV).emit("mulq")
    tf_(0)
    g_.emit("add").store(PARK_T0)                              # its gap
    tf_(7)
    g_.push(256).emit("and", f"jz {u_}_same")                  # (beside the last: the same stretch)
    g_.load(PARK_GZ).load(PARK_T0).emit("add").store(PARK_PZ0)
    g_.load(PARK_PZ0)
    tf_(2)
    g_.emit("add").store(PARK_GZ)
    g_.load(PARK_PZ0).emit(f"jmp {u_}_z")
    g_.mark(f"{u_}_same")                                      # (beside: from the last's start, by its own gap)
    g_.load(PARK_PZ0).load(PARK_T0).emit("add")
    g_.mark(f"{u_}_z")
    g_.emit("dup")
    _wf(g_, R_Z0)
    tf_(2)
    g_.emit("add")
    _wf(g_, R_Z1)
    g_.load(PARK_LMV).emit(f"jz {u_}_nm")                     # (the lane: moved across; the north one mirrored)
    g_.load(PARK_LCV)
    tf_(4)
    g_.emit("sub")
    _wf(g_, R_X0)
    g_.load(PARK_LCV)
    tf_(3)
    g_.emit("sub")
    _wf(g_, R_X1)
    g_.emit(f"jmp {u_}_xd")
    g_.mark(f"{u_}_nm")
    tf_(3)
    g_.load(PARK_LXV).emit("sub")
    _wf(g_, R_X0)
    tf_(4)
    g_.load(PARK_LXV).emit("sub")
    _wf(g_, R_X1)
    g_.mark(f"{u_}_xd")
    tf_(6)
    g_.load(PARK_TAUV).emit("mulq")
    tf_(5)
    g_.emit("add", "dup")
    _wf(g_, R_LO)
    _wf(g_, R_TOP)
    tf_(8)
    _wf(g_, R_AMP)
    tf_(7)
    g_.push(15).emit("and").load(PARK_KIND).emit("shl 4", "or")
    g_.load(PARK_GN).emit("shl 2").load(PARK_LANE).emit("or", "shl 8", "or")      # (a station: its number, its lane)
    _wf(g_, R_INFO)
    g_.load(PARK_GN).emit("shl 2").load(PARK_LANE).emit("or").push(97).emit("mul")
    tf_(7)
    g_.push(3).emit("and").push(RISES).emit("eq").push(256).emit("mul", "add")    # (a lift half a turn from its
    g_.push(511).emit("and")                                                       # slider: down as it arrives)
    _wf(g_, R_PH)
    g_.push32(PARK_NV | PARK_NF << 16)
    _wf(g_, R_DESC)
    tf_(9)
    g_.push(4).emit("mul").load(PARK_LVL).emit("add").push(PARK_VW).emit("mul").push32(int(PARK_VSRC)).emit("add")
    _wf(g_, R_DESC + 1)
    g_.push32(int(PARK_FSRC))
    _wf(g_, R_DESC + 2)
    tf_(7)
    g_.push(3).emit("and").push(ORB).emit("eq", f"jz {u_}_kc")
    g_.push(PARK_KINDS).emit(f"jmp {u_}_cc")                   # (an orb: gold)
    g_.mark(f"{u_}_kc")
    g_.load(PARK_KIND)
    g_.mark(f"{u_}_cc")
    g_.push(PARK_CW).emit("mul").push32(int(PARK_CSRC)).emit("add")
    _wf(g_, R_DESC + 3)
    g_.push(PARK_SHIFT)
    _wf(g_, R_DESC + 4)
    for k_ in (R_DZ, R_DD):
        g_.push(0)
        _wf(g_, k_)
    g_.load(PARK_BI).push(PARK_TPLW).emit("add").store(PARK_BI)
    g_.load(PARK_BC).push(1).emit("sub", "dup").store(PARK_BC).emit(f"jz {u_}_e", f"jmp {u_}_b")
    g_.mark(f"{u_}_e")
    g_.addi(PARK_GN, 1)
    g_.load(PARK_GZ).push(int(PARK_GZL)).load(PARK_LANE).emit("add", "storei")     # (back to its lane)
    g_.load(PARK_GN).push(int(PARK_GNL)).load(PARK_LANE).emit("add", "storei")
    g_.mark(u_)

def park_ring(g_):
    """THE RING MOVES and THE WINDOW IS CHOSEN: every row's slide or rise by the lab's clock (the lab's
            own wave: 48 frames still at each end of 256 one way), and the first PARK_NS rows within PARK_NEAR
            of him copied, bounds as the tests read them, into the window"""
    wv_ = g_.label("pkwave")
    g_.emit(f"jmp {wv_}_over")
    g_.mark(wv_)                                               # ( t -- 0..1 in Q16 )
    g_.push(511).emit("and", "dup").push(256).emit("lt", f"jz {wv_}_t", f"jmp {wv_}_u")
    g_.mark(f"{wv_}_t")
    g_.push(511).emit("swap", "sub")
    g_.mark(f"{wv_}_u")
    g_.push(48).emit("sub", "dup").push(0).emit("lt", f"jz {wv_}_a")
    g_.emit("drop").push(0)
    g_.mark(f"{wv_}_a")
    g_.emit("dup").push(160).emit("lt", f"jz {wv_}_b", f"jmp {wv_}_c")
    g_.mark(f"{wv_}_b")
    g_.emit("drop").push(160)
    g_.mark(f"{wv_}_c")
    g_.push(26214).emit("mul", "shr 6", "ret")
    g_.mark(f"{wv_}_over")
    for s_ in range(PARK_NS):
        g_.push32(PARK_INVALID).store(SLC(s_, S_X0)).push32(PARK_INVALID).store(SLC(s_, S_XX0))
    g_.set(PARK_SN, 0).push32(int(PARK_ROWS)).store(PARK_RA).set(PARK_RI, 0)
    lp_ = g_.label("pkring")
    g_.mark(lp_)
    _rf(g_, R_Z0)
    g_.push32(PARK_INVALID).emit("eq", f"jz {lp_}_v", f"jmp {lp_}_nx")
    g_.mark(f"{lp_}_v")
    _rf(g_, R_INFO)
    g_.push(3).emit("and", "dup", f"jz {lp_}_st")
    g_.emit("dup").push(ORB).emit("eq", f"jz {lp_}_no")
    g_.emit("drop")                                            # AN ORB: within reach of his body, taken
    _rf(g_, R_Z0)
    _rf(g_, R_Z1)
    g_.emit("add", "shr 1").load(PZ).emit("sub")
    _absl(g_)
    g_.push(_q(0.7)).emit("lt", f"jz {lp_}_nx")
    _rf(g_, R_X0)
    _rf(g_, R_X1)
    g_.emit("add", "shr 1").load(PX).emit("sub")
    _absl(g_)
    g_.push(_q(0.7)).emit("lt", f"jz {lp_}_nx")
    _rf(g_, R_TOP)
    g_.load(F["py"]).load(PGH).emit("add", "sub").store(PARK_T0)          # (its height over his feet)
    g_.push(_q(-0.4)).load(PARK_T0).emit("lt", f"jz {lp_}_nx")
    g_.load(PARK_T0).push(_q(2.0)).emit("lt", f"jz {lp_}_nx")
    g_.push32(PARK_INVALID)
    _wf(g_, R_Z0)
    g_.addi(PARK_ORBS, 1).set(SG_T["st"], 0)                   # (the step's thud: it is his)
    g_.emit(f"jmp {lp_}_nx")
    g_.mark(f"{lp_}_no")
    g_.push(SLIDES).emit("eq", f"jz {lp_}_lift")
    g_.load(LABT)
    _rf(g_, R_PH)
    g_.emit("add", f"call {wv_}")
    _rf(g_, R_AMP)
    g_.emit("mulq", "dup")                                     # (its slide now; the step from the last)
    _rf(g_, R_DZ)
    g_.emit("sub")
    _wf(g_, R_DD)
    _wf(g_, R_DZ)
    g_.emit(f"jmp {lp_}_sel")
    g_.mark(f"{lp_}_lift")
    g_.load(LABT)
    _rf(g_, R_PH)
    g_.emit("add", f"call {wv_}")
    _rf(g_, R_AMP)
    g_.emit("mulq")
    _rf(g_, R_LO)
    g_.emit("add")
    _wf(g_, R_TOP)
    g_.emit(f"jmp {lp_}_sel")
    g_.mark(f"{lp_}_st")
    g_.emit("drop")
    g_.mark(f"{lp_}_sel")
    _rf(g_, R_Z0)
    _rf(g_, R_DZ)
    g_.emit("add").store(PARK_T0)
    g_.load(PARK_T0).load(PZ).push32(_q(PARK_NEAR)).emit("add", "lt", f"jz {lp_}_nx")
    g_.load(PZ).push32(_q(PARK_NEAR)).emit("sub")
    _rf(g_, R_Z1)
    _rf(g_, R_DZ)
    g_.emit("add", "lt", f"jz {lp_}_nx")
    g_.load(PX).push32(_q(PARK_NEARX)).emit("sub")
    _rf(g_, R_X1)
    g_.emit("lt", f"jz {lp_}_nx")
    _rf(g_, R_X0)
    g_.load(PX).push32(_q(PARK_NEARX)).emit("add", "lt", f"jz {lp_}_nx")
    g_.load(PARK_SN).push(PARK_NS).emit("lt", f"jz {lp_}_nx")
    g_.load(PARK_SN).push(PARK_SW).emit("mul").push(int(PARK_SLOTS)).emit("add").store(PARK_SB)

    def sf_(k_):
        g_.load(PARK_SB).push(k_).emit("add", "storei")
    m_ = _q(0.35)
    _rf(g_, R_X0)
    g_.emit("dup")
    sf_(S_X0)
    g_.push(m_).emit("sub")
    sf_(S_XX0)
    _rf(g_, R_X1)
    g_.emit("dup")
    sf_(S_X1)
    g_.push(m_).emit("add")
    sf_(S_XX1)
    g_.load(PARK_T0).emit("dup")
    sf_(S_Z0)
    g_.push(m_).emit("sub")
    sf_(S_ZZ0)
    _rf(g_, R_Z1)
    _rf(g_, R_DZ)
    g_.emit("add", "dup")
    sf_(S_Z1)
    g_.push(m_).emit("add")
    sf_(S_ZZ1)
    _rf(g_, R_TOP)
    sf_(S_TOP)
    g_.load(PARK_RI)
    sf_(S_ID)
    g_.addi(PARK_SN, 1)
    g_.mark(f"{lp_}_nx")
    g_.load(PARK_RA).push(PARK_RW).emit("add").store(PARK_RA)
    g_.addi(PARK_RI, 1)
    g_.load(PARK_RI).push(PARK_K).emit("lt", f"jz {lp_}_e", f"jmp {lp_}")
    g_.mark(f"{lp_}_e")

def park_draw(g_):
    """the corridor's tiles where the lens is (snapped to the checks), and every row the lens can see, each
            a cart mesh: its corners and its mode's colours chosen by two offsets in its own descriptor"""
    g_.load(spec.CAM_Z).push32(_q(HALL_Z)).emit("sub", "shr 20", "shl 20").push32(_q(HALL_Z) + _q(8.0)).emit("add").store(PARK_T0)
    for k_ in (() if YARD else range(-2, 4)):                  # (the yard is the hall: its tiles are the lab's)
        for rx_, yaw_ in ((lab_xz(0, -8.0)[0], 0), (lab_xz(0, 8.0)[0], 512)):
            lt_ = g_.label("pktile")
            g_.push32(rx_).store(VIS["cx"]).load(PARK_T0).push32(_q(16.0 * k_)).emit("add").store(VIS["cz"])
            g_.push(int(round((PIECE_CY - 2.15) * ONE))).store(VIS["cy"]).push(int(round(PIECE_R * ONE))).store(VIS["r"])
            g_.emit(f"call {L_VIS}", f"jz {lt_}")
            g_.object(NOBJ, PARK_TILE, lambda h, v_=rx_: h.push32(v_), 0,
                      lambda h, k2_=k_: h.load(PARK_T0).push32(_q(16.0 * k2_)).emit("add"), yaw_, spec.OBJ_CULL)
            g_.mark(lt_)
    for k_ in (() if YARD else (-2.5, 3.5)):
        for v_ in (-8.0, 8.0):
            g_.object(NOBJ, PARK_CAP, lambda h, x_=lab_xz(0, v_)[0]: h.push32(x_), 0,
                      lambda h, k2_=k_: h.load(PARK_T0).push32(_q(16.0 * k2_)).emit("add"), 0, 0)
    g_.push32(int(PARK_ROWS)).store(PARK_RA).set(PARK_RI, 0)
    dl_ = g_.label("pkdraw")
    g_.mark(dl_)
    _rf(g_, R_Z0)
    g_.push32(PARK_INVALID).emit("eq", f"jz {dl_}_v", f"jmp {dl_}_nx")
    g_.mark(f"{dl_}_v")
    g_.load(NOBJ).push(OL_CAP - 4).emit("lt", f"jz {dl_}_nx")       # (room left in the object list)
    _rf(g_, R_Z0)
    _rf(g_, R_Z1)
    g_.emit("add", "shr 1").load(spec.CAM_Z).emit("sub")
    _absl(g_)
    g_.push32(_q(40.0)).emit("lt", f"jz {dl_}_nx")               # (past the haze: nothing to see)
    _rf(g_, R_X0)
    _rf(g_, R_X1)
    g_.emit("add", "shr 1").store(VIS["cx"])
    _rf(g_, R_Z0)
    _rf(g_, R_Z1)
    g_.emit("add", "shr 1")
    _rf(g_, R_DZ)
    g_.emit("add", "dup").store(VIS["cz"]).store(PARK_T0)
    _rf(g_, R_TOP)
    g_.emit("shr 1").push(int(2.15 * ONE)).emit("sub").store(VIS["cy"])
    _rf(g_, R_Z1)
    _rf(g_, R_Z0)
    g_.emit("sub")
    _rf(g_, R_X1)
    _rf(g_, R_X0)
    g_.emit("sub", "add", "shr 1").push32(_q(2.0)).emit("add").store(VIS["r"])
    g_.emit(f"call {L_VIS}", f"jz {dl_}_nx")

    def x_(h):
        _rf(h, R_X0)
        _rf(h, R_X1)
        h.emit("add", "shr 1")

    def y_(h):                                                 # (a lift's mesh is its whole height, sunk)
        _rf(h, R_TOP)
        _rf(h, R_LO)
        h.emit("sub")
        _rf(h, R_INFO)
        h.push(3).emit("and").push(RISES).emit("eq")
        _rf(h, R_AMP)
        h.emit("mul", "sub")
        _rf(h, R_INFO)                                         # (an orb: at its height)
        h.push(3).emit("and").push(ORB).emit("eq")
        _rf(h, R_LO)
        h.emit("mul", "add")

    def ang_(h):                                               # (an orb turns)
        _rf(h, R_INFO)
        h.push(3).emit("and").push(ORB).emit("eq").load(LABT).push(12).emit("mul").push(1023).emit("and", "mul")
    g_.object(NOBJ, lambda h: h.load(PARK_RA).push(R_DESC).emit("add"), x_, y_, lambda h: h.load(PARK_T0),
              ang_, spec.OBJ_CART | spec.OBJ_CULL)
    if ARENAS:                                                 # (a courtyard's thing: its own faces)
        _rf(g_, R_DESC)
        g_.emit("shr 16").load(YCF).emit("add").store(YCF)
    else:
        g_.addi(YCF, PARK_NF)
    g_.mark(f"{dl_}_nx")
    g_.load(PARK_RA).push(PARK_RW).emit("add").store(PARK_RA)
    g_.addi(PARK_RI, 1)
    g_.load(PARK_RI).push(PARK_K).emit("lt", f"jz {dl_}_e", f"jmp {dl_}")
    g_.mark(f"{dl_}_e")

def park_streak(g_):
    """THE STREAK: standing on a station's entry begins it; standing on its last box, not having touched the
            floor since, clears it (once); the floor in between ends the streak"""
    st_ = g_.label("pkstreak")
    g_.load(F["py"]).emit(f"jz {st_}_g", f"jmp {st_}")
    g_.mark(f"{st_}_g")
    g_.push(0).load(PSI).emit("lt")                            # (0 < PSI + 1: on a row)
    g_.load(PSI).push(0).emit("eq", "or", f"jz {st_}_fl")
    g_.push(int(PARK_ROWS) + R_INFO).load(PSI).push(PARK_RW).emit("mul", "add", "loadi").emit("dup", "shr 8").store(PARK_ST)
    g_.emit("shr 2").push(3).emit("and").store(PARK_ROLE)
    g_.load(PARK_ROLE).push(ENTRY).emit("and", f"jz {st_}_ne")
    g_.load(PARK_ST).load(PARK_DONE).emit("eq", f"jz {st_}_go", f"jmp {st_}_ne")
    g_.mark(f"{st_}_go")
    g_.load(PARK_ST).store(PARK_CUR).set(CRS, 1)
    g_.mark(f"{st_}_ne")
    g_.load(PARK_ROLE).push(LAST).emit("and", f"jz {st_}")
    g_.load(CRS).push(1).emit("eq", f"jz {st_}")
    g_.load(PARK_ST).load(PARK_CUR).emit("eq", f"jz {st_}")
    g_.set(CRS, 2).addi(CRST, 1).load(PARK_ST).store(PARK_DONE)
    g_.load(CRSB).load(CRST).emit("lt", f"jz {st_}")
    g_.load(CRST).store(CRSB).emit(f"jmp {st_}")
    g_.mark(f"{st_}_fl")                                       # the floor: a station begun is lost
    g_.load(CRS).push(1).emit("eq", f"jz {st_}")
    g_.set(CRS, 0).set(CRST, 0)
    g_.mark(st_)

def park_streak_draw(g_):
    """top middle: the streak (white while a station is under way, gold when one is cleared); under it, B and
            the best"""
    def dg_(cell_, at_, n_):
        g_.load(cell_).store(TX["j"])
        for i_ in range(n_ - 1, -1, -1):
            g_.load(TX["j"]).push(205).emit("mul", "shr 11", "dup").store(TX["r"])
            g_.push(10).emit("mul").load(TX["j"]).emit("swap", "sub").push(FONT_CH.index("0")).emit("add").store(at_ + i_)
            g_.load(TX["r"]).store(TX["j"])
    cd_ = g_.label("pkdraw_s")
    g_.load(PARK_ORBS).emit(f"jz {cd_}")                       # (the orbs taken, gold, under it)
    dg_(PARK_ORBS, int(STR_PO) + 2, 3)
    for k_, v_ in (("str", int(STR_PO)), ("x", 140), ("y", 52), ("sc", 2), ("rgb", 0xFFD628)):
        g_.set(TX[k_], v_)
    g_.emit(f"call {L_TEXT}")
    g_.mark(cd_)
LAB_START = lab_xz(0, -11)
# WHO STANDS THERE (the knob): slots 0 the elite, 1 the common, 2-5 the horde, 6 the clone
LAB_WHO = (0b1000000, 0b1000001, 0b1000110, 0b0000001, 0b0001111, 0b0111111)
LAB_MARK = [lab_xz(u_, 2.0) for u_ in (-4, 4, -8, 8, -12, 12, 0)]
LAB_YAW, LAB_FACE = 256, 768                                       # he begins facing north; they, south
# he begins south of the ring, facing north into it. WHO STANDS (the knob): everyone -- the elite and the double
# in the ring, the common and the horde down the range; then the ring alone, the range alone, the double alone
LAB_START = lab_xz(0.0, -8.5)
# P71: ...and whether they FIGHT (bit 7): everyone, fighting; the ring's two, fighting; the range, standing (to be
# shot at); everyone, standing; the double alone, fighting; all but the double, fighting
LAB_WHO = (0b11111111, 0b11000001, 0b00111110, 0b01111111, 0b11000000, 0b10111111)
# (THE RANGE: a round flies 13 units, tapped or charged -- so they stand 5, 8, 10, 11.5 and 12.6 from the pad, the
# last at the end of its reach; and each on a bearing of its own from it -- -14.6, +7.8, -4.0, +4.0 and 0 degrees
# -- so the near ones do not stand in front of the far)
LAB_MARK = [lab_xz(3.5, -1.0), lab_xz(-18.0, 7.2), lab_xz(-15.0, 9.6), lab_xz(-13.0, 7.8), lab_xz(-11.5, 9.3), lab_xz(-10.4, 8.5),
            lab_xz(0.0, 2.5)]
# (P100: the palace's marks: an arc before him, eight units from the room's middle -- he begins 8.5 south of it)
LAB_MARK = [lab_xz(8.0 * float(np.cos(np.radians(a_))), 8.0 * float(np.sin(np.radians(a_)))) for a_ in (90, 20, 55, 125, 160, 37, 143)]
PAL_MID, PAL_CLEAR = lab_xz(0.0, 0.0), 6.0
WHO_T = cart.data(Table(LAB_WHO), "lab_who_is")
# WHAT A BLOW DOES, a move a row (the jab, the cross, the hooks, the haymaker, the two uppercuts, a round, a charged one):
# how fast it sends a body of the clone's weight (a frame), and how fast it throws one up
# (P43: the cross is the string's FOURTH, the right jab: it sends the body two and a half units -- out of a fifth's reach)
KNOCK_T = cart.data(Table([int(v_ * ONE) for v_ in (0.04, 0.30, 0.11, 0.11, 0.26, 0.05, 0.05, 0.04, 0.12, 0.01, 0.05)]), "lab_knock_by_move")   # (...then the pass's stun, and its tackle)
LIFT_T = cart.data(Table([int(v_ * ONE) for v_ in (0, 0, 0, 0, 0.04, 0.17, 0.20, 0, 0, 0, 0)]), "lab_lift_by_move")
INVM_T = cart.data(Table([int(v_ * ONE) for v_ in (1.0, 1.25, 1.6, 1.6, 1.6, 1.6, 1.0)]), "lab_invmass")   # one over each one's own weight
_wk = ("weight", int(0.9 * ONE), int(0.1 * ONE), int(0.4 * ONE), 3 * ONE)     # (the knob, as KNOBS_LAB has it)
INVW_LO = (_wk[3] - _wk[1]) // _wk[2]                              # the weight knob's lowest notch
INVW_T = cart.data(Table([int(ONE * ONE / (_wk[1] + n_ * _wk[2])) for n_ in range(INVW_LO, (_wk[4] - _wk[1]) // _wk[2] + 1)]),
                   "lab_invweight")
KGLYPH = cart.data(Table([FONT_CH.index(c_) for c_ in "0123456789ABCDE" + ("FL" if PALACE else "")]), "knob_glyphs")
LIFT_MAX = int(0.24 * ONE)                     # the fastest a body rises: 2.4 units up at the lab's gravity
HM_STUN, HM_TACKLE = 9, 10                     # KNOCK_T's rows for the pass's blows
CQ_REACH = int(2.6 * ONE)                      # a round fired at a body nearer than this is a CLOSE-QUARTERS shot
# P46: WHERE IT LANDS (the player, 2026-11-23: "use the zeta see where the
# hits and shots land. make the damagae and reaction to the hit be based
# on where it lands ... a gun in hand with the aim at an angle when
# lookuing up and down. The goal is to make it easier to land the shot
# where it needs to either punch or gunshot"). A body is three parts by
# the height a blow or a round meets it at, above its own feet: the HEAD
# (0), the BODY (1), the LEGS (2). The spot he chooses under the lock is
# a height ON the target; his upper half BENDS AT THE WAIST to it, so
# the gun's line and his fist go there for real.
ZONE_HEAD, ZONE_LEGS, ZONE_TOP = int(1.18 * ONE), int(0.70 * ONE), int(1.55 * ONE)
WAIST = ONE                                    # where his two halves meet (CUT)
# the waist's bend for a BLOW at each spot (1024 a turn): high, a touch back; mid, the clip as it was drawn (a jab is at
# the head, the cross at the body); low, thirty degrees down -- a jab lands on the body
AIM_FIST_T = cart.data(Table([-16 & 0xFFFFFFFF, 0, 84]), "lab_aim_fist")
# (the head and the body send it as the move does -- what he tuned stands: four jabs land, the cross puts it out of
# a fifth's reach -- and the legs hardly at all)
ZKNOCK_T = cart.data(Table([int(v_ * ONE) for v_ in (1.0, 1.0, 0.3)]), "lab_zone_knock")   # how a zone sends it...
ZLIFT_T = cart.data(Table([ONE, ONE, 0]), "lab_zone_lift")                                 # ...throws it up...
ZLEAN_T = cart.data(Table([45, 0, 0]), "lab_zone_lean")                                    # ...and snaps it back
TRIP = 50                                      # frames a body taken off its legs lies
GUN_KICK = 6                                   # frames the gun rides up after a round
# HIS HAND, a pose of the gun's two clips: the twelve vertices that are farthest forward when the gun is up
assert base["gun_charged"] == base["gun"] + NPOSE["gun"]
_hid = np.argsort(to_zeta(d["V_gun"][4])[:, 2])[-12:]
if "HAND_R" in d.files:                        # (B2: the new body names its gun hand: the piece is in THAT fist)
    _hid = np.asarray(d["HAND_R"])
_hand = [to_zeta(V_)[_hid].mean(0) for V_ in list(d["V_gun"]) + list(d["V_gun_charged"])]
HAND_GUNS = len(_hand)
# P91: in the one-body poses the hold is taken at places before HIM, so his hand is in one place for each
# height of the draw (to a hundredth; three at the lock-out, over the stride): four entries more. And each of
# the gun's own eighteen frames is the height its hand is nearest.
GB_FAM = (("run", "gb_run"), ("acro_leap", "gb_leap"), ("acro_leap_l", "gb_leap_l"), ("acro_land", "gb_land"))
GB_N = len(d["RAISE"])
_gh = [np.mean([to_zeta(V_)[_hid].mean(0) for _, gb_ in GB_FAM
                for V_ in d["V_" + gb_][s_ * (len(d["V_" + gb_]) // GB_N):(s_ + 1) * (len(d["V_" + gb_]) // GB_N)]], axis=0) for s_ in range(GB_N)]
_hand += _gh
# the gun's own eighteen frames as heights of the draw: the draw's first four low (the clip's are still
# leaving the guard), HELD READY at the second (frame 4, where the button holds it: his hand at 1.09),
# LOCKED OUT through the shot (5 to 10), then down through the third to the ready again -- not to the
# holster and back up, as the clip's own tail goes
# (state 0 is the hold HALF-TAKEN: the frame the gun comes to hand -- and, below, the two it goes from it)
GB_STATE = [0, 1, 1, 1, 2, 4, 4, 4, 4, 4, 4, 3, 3, 2, 2, 2, 2, 2]
assert len(GB_STATE) == len(d["V_gun"]) and max(GB_STATE) < GB_N
# S4: the strafe's one body at the same five heights (games/tnd/tools/tnd_strafebody.py) -- his hand at each, over the
# boxer's steps: five entries more, so the gun is drawn in it (S3's had none: "the gun is not there")
SG_N = len(d["V_sg_fwd"]) // 16                                  # (heights 1..4: M2 dropped the half-taken)
SG_HAND0 = len(_hand)
_hand += [np.mean([to_zeta(V_)[_hid].mean(0) for k_ in ("fwd", "back", "left", "right")
                   for V_ in d["V_sg_" + k_][s_ * 16:(s_ + 1) * 16]], axis=0) for s_ in range(SG_N)]
# K24 (TND_ARMGUN, below at ARMGUN): his hand in each of the one-hand run gun's poses (P36's clips, baked on his body:
# run_gun_r, _l, _f, sixteen each) -- right, up, ahead of his feet, as the others
ARMGUN_ON = PALACE and os.environ.get("TND_ARMGUN") == "1"
RG_WAYS = ("r", "l", "f")
if ARMGUN_ON:
    RG_HAND0 = len(_hand)
    _hand += [to_zeta(V_)[_hid].mean(0) for w_ in RG_WAYS for V_ in d["V_run_gun_" + w_]]
    assert all(len(d["V_run_gun_" + w_]) == 16 for w_ in RG_WAYS)
if "HAND_R" in d.files:                        # (B2: ...its grip down through the fist: the piece's own origin is the grip's top)
    _hand = [np.asarray(h_, float) + np.array((0.0, 0.05, 0.0)) for h_ in _hand]
HAND_T = cart.data(Table([int(round(float(c_) * ONE)) for h_ in _hand for c_ in h_]), "lab_hand")
HAND_N, HAND_UP, HAND_OUT = len(_hand), int(round(float(_hand[4][1]) * ONE)), int(0.36 * ONE)
# PHAND (polish, the player 2026-12-09: "fix the position of the gun while strafing in boxer, and the arms and gun look
# off in running targeting, also when firing and sliding or tackling"): HIS HAND IN EVERY POSE. The gun was held in a
# hand only for the gun's own clips and a few averaged poses (the strafe's hand was one mean over its four ways and its
# steps; the slide, the tackle and the dive had none, so the round left from a standing man's hand half a unit ahead).
# Now every pose of the bank has its hand -- the same twelve vertices -- one word a pose in the CRAM (right, up, ahead,
# ten bits each at 1/128), and each frame the word of the pose drawn and the next are moved in when the mover is free.
# With the gun out (drawn, or a round's flash), a pose with no hand of its own holds it in its own hand; the strafe's
# and the arm's are read from it too. Not under his title film. TND_PHAND=1.
PHAND = PALACE and os.environ.get("TND_PHAND") == "1"
# ARMWHOLE (polish, the player 2026-12-09: "the arms on the side shots and front shot running look like they have holes
# in the mesh. also the gun is oriented wrong the muzzle should face the target"; before: "when running gunning with
# the arm out the gun can be held side ways gansta style"): K24's arm is drawn WHOLE -- its clip was baked as a whole
# body, legs and all, and was laid over the stride's legs with the waist joined and bent between them (the holes). And
# the arm's turn went into the gun's PITCH (the angles word: yaw, pitch, roll): its muzzle stood a quarter turn off.
# Now: both halves the arm's own pose, no join, no bend; the gun turned by the arm's way and rolled a quarter turn,
# held on its side. Draw only. TND_ARMWHOLE=1 (with TND_ARMGUN).
ARMWHOLE = PALACE and os.environ.get("TND_ARMWHOLE") == "1" and os.environ.get("TND_ARMGUN") == "1"
ARM_ROLL = int(os.environ.get("TND_ARM_ROLL", "256"))
# LASERSTILL (polish, the player 2026-12-09: "the laser only really makes sense to be there in stationary shots"): the
# laser is drawn only when he stands -- on the ground and slower than the run's standing pace. The round's own line is
# traced at the shot as before. Draw only. TND_LASERSTILL=1.
LASERSTILL = PALACE and os.environ.get("TND_LASERSTILL") == "1"
# HIPFIRE (polish, the player 2026-12-09: "with jumping and flipping thinking of the gun shoot from the hip would make
# things cleaner, the flip poses wont have to change much at all"): IN THE AIR THE GUN IS AT HIS HIP. A shot in the air
# no longer puts him in the standing gun's pose (P125) nor the run's leap in the gun's arms (P66): the jump, the leap,
# the flip play as they are, and the gun is drawn at his right hip -- that pose's own hip, a second word a pose in
# PHAND's table -- level, at what he has locked, else his way. TND_HIPFIRE=1 (with TND_PHAND).
HIPFIRE = PHAND and os.environ.get("TND_HIPFIRE") == "1"
# RUNASTANK (the player, 2026-12-09: "what if we make the running have the same control for targeting and slow mo as the
# tank and boxer"; asked: held button like the tank, R held locks and he keeps running, the double click removed, a new
# switch): IN THE RUN, R TARGETS AND A HELD BUTTON SLOWS TIME. R held locks the nearest body (K9's lock, the d-pad still
# steering); slowed time is any of the four held past the hold knob, as in the tank and the boxer; R's double click is
# nothing. Not under his title film. TND_RUNASTANK=1 (with TND_RUNTGT).
RUNASTANK = PALACE and os.environ.get("TND_RUNASTANK") == "1" and os.environ.get("TND_RUNTGT") == "1"
# TANKHOLD (the player, 2026-12-09: "the shooting animation when running is better than when tank stationary, tank
# stationary raises the gun too much and looks akward"; the run's he likes, his tape 20261209-232348 frames 4121-4178:
# the hold at the chest; the tank's lock-out, frames 5-12 of the gun's clip, has his hand at 1.40 -- his head's height --
# where the ready frame 4 has it at 1.17): IN THE TANK THE SHOT IS HELD AT THE READY. The lock-out frames of the gun's
# two clips are drawn as their ready frame (the gun's kick still rides it up). Not under his title film. TND_TANKHOLD=1.
TANKHOLD = PALACE and os.environ.get("TND_TANKHOLD") == "1"
# ROOM3 (2026-12-10, room for the polish after the definitive loop): R'S CHOOSING BY TWO ROUTINES. Each body's reach
# test (the "tv" piece) and each body's step test (the "tc" piece) were written out once a body; now a body is its index
# and a call, its record found through YREC, and the routines store what each piece stored, in the same order (the seal
# folds every store). No cell of their own: the index rides the stack. TND_ROOM3=1.
ROOM3 = PALACE and os.environ.get("TND_ROOM3") == "1"
# ROOM4 (2026-12-10, room for the ladder: the game's page had 137 words): THE GLASS'S TWO PASSES BY ROUTINES. What the
# last paint showed of each body (seen, and where on the glass) and which bodies his silhouette touched were written out
# once a body, seven times each; now a body is its index on the stack and a call, and the routines store what each body's
# piece stored, in the same order (the seal folds every store). No cell of their own. TND_ROOM4=1.
ROOM4 = PALACE and os.environ.get("TND_ROOM4") == "1"
# ROOM5 (the same day, for SETTINGS: the page had 3 words): THE GUN DOWN'S SEARCH BY A ROUTINE. The nearest body that lies
# in his sight was a piece a body; now a body is its index and a call, its record through YREC, the same stores in the
# same order. TND_ROOM5=1.
ROOM5 = PALACE and os.environ.get("TND_ROOM5") == "1"
# APEXLAND (the swarm's poses-5, absorb part; the player 2026-12-10: "everything through feel"): A LANDING WEIGHS WHAT
# HE FELL. The run's absorb was the same eight poses whatever the fall (his tape 20261209-153238: apexes 0.40 / 1.31 /
# 2.46 / 4.57 at p10 / p50 / p90 / max). Under APEX_HOP a quick dip (four, from the absorb's middle); over APEX_DROP the
# deepest pose of it (acro_land 2) held a frame for every third of a unit past it, six at most. Pose only: his speed and
# every move are live, an action pose wins as before. Not under his title film. TND_APEXLAND=1.
APEXLAND = PALACE and os.environ.get("TND_APEXLAND") == "1"
APEX_HOP, APEX_DROP, APEX_HOLD = 0.6, 2.0, 6
# HITSTAMP (the player 2026-12-10: "everything through feel"; the swarm's critic: feedback when he is hit unmeasured):
# A BLOW ON HIM SHAKES HIS RANK. It takes 55% of his meter and the combo, and the HUD said nothing of it (the letter's
# shake was for a rank risen). Now the letter shakes as at a rise, sixteen frames. Draw only. TND_HITSTAMP=1.
HITSTAMP = PALACE and os.environ.get("TND_HITSTAMP") == "1"
# WORLDSMOOTH (the swarm's critic: "enemies stepping at 20 Hz in slowed time ... at his 3-4 unit range these are most of
# what a hit looks like"; the player 2026-12-10: "everything through feel"): IN SLOWED TIME THE BODIES MOVE EVERY FRAME
# ON THE GLASS. The fight moves them one frame in the slow knob's; on the frames it holds, each is drawn on along the
# way it went last (pos + (pos - old) x phase / slow), so a body flying from a blow glides rather than steps. Draw only:
# the fight's positions are not touched. TND_WORLDSMOOTH=1.
# SEAMACC (the player 2026-12-10, "everything through feel": the boxer's and the tank's lens, measured on his 28-minute
# tape 20261210-003303 -- 66-85 jolts over 1.5 deg/f^2 a minute in every stance, most at a lock's edge (570 boxer, 337
# run, 183 tank), the run 35 a minute over 3, run -> tank one in ten at 8.3): THE LENS'S SPRING DOES NOT KICK. The
# seamless lens's spring (C1) was critically damped, so a wanted angle that jumps gave the first frame a kick of K x
# the gap (at the lock's stiffness, 3.6 deg/f^2 for 10 degrees). Its change of speed is held to SEAM_ACC of the turn's
# 1,024 a frame per frame (yaw and pitch), so it comes round as fast in the end, and starts and stops without a jolt.
# Draw only (the lens). Not under his title film (the spring is not). TND_SEAMACC=1.
SEAMACC = PALACE and os.environ.get("TND_SEAMACC") == "1"
SEAM_ACC = int(os.environ.get("TND_SEAM_ACC", "4"))
WORLDSMOOTH = PALACE and os.environ.get("TND_WORLDSMOOTH") == "1"
if WORLDSMOOTH:
    WS_X, WS_Z = cart.var("world_smooth_x"), cart.var("world_smooth_z")
if APEXLAND:
    LNDH = cart.var("land_hold")
HIP_OUT = (0.07, 0.0, 0.12)                       # (beside the thigh and a little ahead: right, up, ahead)
_HIPF = HIPFIRE
if PHAND:
    if _HIPF:                                     # (HIPFIRE: his right hip, the twelve vertices about it at rest)
        _Z0 = to_zeta(d["V_idle"][0]); _h0 = _Z0[:, 1].min() + 0.52 * (_Z0[:, 1].max() - _Z0[:, 1].min())
        _hx = _Z0[np.abs(_Z0[:, 1] - _h0) < 0.06, 0].max()
        _hipid = np.argsort(np.linalg.norm(_Z0 - np.array([_hx, _h0, 0.0]), axis=1))[:12]
    _phw = []
    # (the player, 2026-12-09: "when running shooting with his left hand out the gun is in his right": the left arm's
    #  clip holds the gun in its LEFT hand -- the twelve vertices farthest to his left through that clip)
    import collections as _co
    _lc = _co.Counter()
    for V_ in d["V_run_gun_l"]:
        _lc.update(np.argsort(to_zeta(V_)[:, 0])[:12].tolist())
    _hidl = np.array([i_ for i_, _ in _lc.most_common(12)])
    for s_ in SEQS:
        _h_ids = _hidl if s_ == "run_gun_l" else _hid
        for V_ in d["V_" + CLIP_OF.get(s_, s_)]:
            h_ = to_zeta(V_)[_h_ids].mean(0) + (np.array((0.0, 0.05, 0.0)) if "HAND_R" in d.files else 0.0)
            q_ = [int(round(float(c_) * 128)) for c_ in h_]
            assert all(-512 <= c_ < 512 for c_ in q_), ("a hand out of reach", s_, h_)
            _phw.append(sum((c_ & 1023) << (10 * k_) for k_, c_ in enumerate(q_)))
            if _HIPF:
                h_ = to_zeta(V_)[_hipid].mean(0)
                q_ = [int(round(float(c_) * 128)) for c_ in h_]
                assert all(-512 <= c_ < 512 for c_ in q_), ("a hip out of reach", s_, h_)
                _phw.append(sum((c_ & 1023) << (10 * k_) for k_, c_ in enumerate(q_)))
    PH_K = 2 if _HIPF else 1                       # (words a pose: the hand, and the hip)
    assert len(_phw) == len(slot) * PH_K
    PHT = cart.cram(Table(_phw + _phw[-PH_K:]), "pose_hand")
    PH_W, PH_P, PH3, PH_F = cart.var("pose_hand_w", 2 * PH_K), cart.var("pose_hand_p"), cart.var("pose_hand_xyz", 3), cart.var("pose_hand_f")
    if _HIPF:
        PH_HIP = cart.var("pose_hand_hip")
if os.environ.get("TND_BODY"):
    # (the player, 2026-12-06: "the gun is missing when hold aiming": the held ready's hand is 0.357 ahead on the
    #  slimmer body -- it was 0.37 -- and the piece is drawn only past HAND_OUT, 0.36. A margin, not a coincidence.)
    HAND_OUT = int(0.30 * ONE)
# P117 (the player: "fix the laser on the boxer side jump gun shoot"): HIS HAND THROUGH A FLIP. In a flip his
# hand is not "out" (P90), and the laser began at the standing gun's place -- half a unit ahead of his feet
# at his hand's standing height -- while his body was upside down beside it. The same twelve vertices, a
# word a pose of the three flips (right, up, ahead of his feet; 1/128 of a unit, ten bits each).
_fseq = ("flip_fwd", "flip_back", "flip_cart")
assert base["flip_back"] == base["flip_fwd"] + NPOSE["flip_fwd"] and base["flip_cart"] == base["flip_back"] + NPOSE["flip_back"]
_fh = [to_zeta(V_)[_hid].mean(0) for s_ in _fseq for V_ in d["V_" + CLIP_OF.get(s_, s_)]]
assert max(abs(float(c_)) for h_ in _fh for c_ in h_) < 3.9
FLIPHAND_N = len(_fh)
FLIPHAND_T = cart.data(Table([sum((int(round(float(c_) * 128)) & 1023) << (10 * k_) for k_, c_ in enumerate(h_)) for h_ in _fh]), "palace_flip_hand")
YFH = cart.var("palace_flip_hand_on")
_gb = Build()                                  # the gun: a slide and a grip (archive axes: x ahead, y left, z up), about his hand
if os.environ.get("TND_BODY"):
    # B2 (the player, 2026-12-06: "more like a real gun look too"; the premise: "its just his fists and a glock"): A
    # SERVICE PISTOL'S SHAPE -- a square slide over a lighter frame, the grip raked back in two steps to its magazine's
    # foot, a trigger guard, a notch at the back and the red blade at the front. A little smaller than the old block.
    _SL, _FR = (40, 42, 50), (24, 24, 28)
    _gb.box(-0.050, 0.170, -0.016, 0.016, 0.020, 0.058, _SL)                      # the slide
    _gb.box(-0.036, 0.158, -0.014, 0.014, 0.000, 0.020, _FR, top=False)           # the frame under it, its dust cover
    _gb.box(-0.052, 0.006, -0.015, 0.015, -0.062, 0.000, _FR, top=False)          # the grip, raked back...
    _gb.box(-0.070, -0.012, -0.015, 0.015, -0.124, -0.062, _FR, top=False)        # ...to the magazine's foot
    _gb.box(0.006, 0.070, -0.008, 0.008, -0.046, -0.036, _FR)                     # the trigger guard's bow
    _gb.box(0.060, 0.070, -0.008, 0.008, -0.036, 0.000, _FR, top=False)           # ...and its front
    _gb.box(-0.046, -0.034, -0.014, 0.014, 0.058, 0.067, (14, 14, 16))            # the rear sight
    _gb.box(0.150, 0.160, -0.005, 0.005, 0.058, 0.068, (255, 60, 40))             # its front sight
else:
    _gb.box(-0.05, 0.24, -0.024, 0.024, 0.0, 0.06, (46, 50, 60))
    _gb.box(-0.06, 0.005, -0.02, 0.02, -0.14, 0.0, (22, 22, 26), top=False)
    _gb.box(0.20, 0.235, -0.008, 0.008, 0.06, 0.075, (255, 60, 40))               # its front sight
GUN_M = int(cart.data(_gb.mesh(), "lab_gun"))
_lb = Build()                                  # where he will land: a small lozenge lying on the floor
# (P53, the player: "make those dots for jumping yellow" -- the gun's are red, the jump's yellow)
_lb.quad([(-0.17, 0.0, 0.03), (0.0, -0.17, 0.03), (0.17, 0.0, 0.03), (0.0, 0.17, 0.03)], (0, 0, 1), (255, 214, 30))
LAND_M = int(cart.data(_lb.mesh(), "lab_land"))
ZONE_MESH = (lambda: cart.data(Table([HOT_M, SPARK_M, DOT_M]), "lab_zone_mesh"))       # (made once those exist)
GATE_T = cart.data(Table(GT_W or [0]), "gates")
_gb = Build()                      # the gate: a wall of bars across the street,
for i in range(7):                 # red and black, seen from both sides
    x0, x1 = -FAC + 2 * FAC * i / 7, -FAC + 2 * FAC * (i + 1) / 7
    col = (190, 28, 24) if i % 2 == 0 else (14, 10, 12)
    _gb.quad([(x0, 0, 0.0), (x1, 0, 0.0), (x1, 0, 11), (x0, 0, 11)], (0, 1, 0), col)
                                   # (one side: the gate is drawn unculled)
GATE_M = int(cart.data(_gb.mesh(), "gate"))
# P21: A KEY A DISTRICT, in the middle of its plaza -- found, picked up
# with the jab, and carried to the district's gate, which the jab then
# unlocks. (In the layers above, something will be holding it.)
KEYPOS = cart.data(Table([c for (kx_, ky_) in CITY.plazas[:NDIST] for c in (
    int(round(-(ky_ * TILE + HT - OYA) * ONE)), int(round((kx_ * TILE + HT - OXA) * ONE)))]),
    "keypos")
_kb = Build()
_kv = [np.array(v_) for v_ in ((0.26, 0, 0), (-0.26, 0, 0), (0, 0, 0.26), (0, 0, -0.26),
                               (0, 0.42, 0), (0, -0.42, 0))]      # (zeta: y up)
for a_, b_, c_ in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
    t_ = [_kv[a_], _kv[b_], _kv[c_]]
    ids = [_kb.vert(v_) for v_ in t_]
    n_ = np.cross(t_[1] - t_[0], t_[2] - t_[0])
    if np.dot(n_, sum(t_)) < 0:
        ids = [ids[0], ids[2], ids[1]]
    k_ = 0.62 + 0.38 * (len(_kb.f) % 4) / 3
    _kb.f.append((*ids, rgb((int(240 * k_), int(196 * k_), int(60 * k_)))))
KEY_M = int(cart.data(_kb.mesh(), "key"))
# THE DISTRICTS' DUSK -- the opus, toward the core: black, white, yellow,
# red (nigredo, albedo, citrinitas, rubedo). The fog takes the colour of
# the district he stands in.
_opus = [(0x4C, 0x1C, 0x2A), (0x6A, 0x24, 0x20), (0x76, 0x2E, 0x14), (0x8E, 0x16, 0x0C)]
# (P20b: the opus kept, sunk into the crossroads' blood -- 0x6A2420 is the
# second -- a haze a little LIGHTER than the soot walls, so it reads as
# fog the street dissolves into, not as the dark)
# (black is a bruise, not black: a black dusk sank every wall into the
# sky -- measured on the first city frames, against the old 0x6A2420)


def _dusk(d):
    t = d / max(1, NDIST - 1) * (len(_opus) - 1)
    k = min(int(t), len(_opus) - 2)
    f = t - k
    c = [round(a + (b - a) * f) for a, b in zip(_opus[k], _opus[k + 1])]
    return c[0] << 16 | c[1] << 8 | c[2]


DUSK = cart.data(Table([_dusk(d) for d in range(15)] + [0x141A18 if L7 else _dusk(15)]), "dusk")   # (15: the bunker's rooms)
_aw = []                           # the pointer's eight ways, then none: a
for k in range(8):                 # triangle a way, at the top of the screen
    th = k * np.pi / 4             # (0 ahead, clockwise; screen y is down)
    ux, uy = np.sin(th), -np.cos(th)
    cx_, cy_ = 160, 40
    pts = [(cx_ + 10 * ux, cy_ + 10 * uy), (cx_ - 5 * ux + 6 * uy, cy_ - 5 * uy - 6 * ux),
           (cx_ - 5 * ux - 6 * uy, cy_ - 5 * uy + 6 * ux)]
    _aw += [int(round(c)) for pt in pts for c in pt] + [0xE8C040]
_aw += [0] * spec.DL_STRIDE
ARROWS = cart.data(Table(_aw), "arrows")
CT_MAX = 12                     # pieces a frame, at most
TOWN_FOG_END = 17.5 + 0.25      # (W0: the depth the palace's fog is whole at -- FOG_NEAR 1.5 + 16 << FOG_SHIFT 9 -- and a hair)
FOG_FROM, FOG_FULL = 2.0, 34.0   # P20b: a HEAVY haze, from his heels to two nodes on
PIECE_CY, PIECE_R = 6.5, 13.5   # a piece's bounding sphere: centre height, radius
PIECE_T = cart.data(Table(PIECE_M), "pieces")

CT = {k: cart.var("ct_" + k) for k in ("n", "x", "z", "w", "c", "k", "n1", "w1", "bk")}
CTLIST = cart.var("ct_list", CT_MAX)


def city_node(g, xcell, zcell):
    """( -- ) CT n, CT w for the zeta point (xcell, zcell): -1 off the map"""
    if YARD and xcell == PX and zcell == PZ:
        # P77: THE HALL IS OFF THE MAP (asserted where the yard is laid out): for him, in the game, the answer is
        # always -1 -- and forge.reach, seeing the constant, drops every "on the map" the yard carried
        for g_ in (g.progs if hasattr(g, "progs") else (g,)):
            if g_ is P_GAME:
                g_.set(CT["n"], -1)
            else:
                _city_node(g_, xcell, zcell)
        return
    _city_node(g, xcell, zcell)


def _city_node(g, xcell, zcell):
    off = g.label("cnoff")
    g.load(zcell).push32(int((OXA + HT) * ONE)).emit("add")        # u = ax
    g.emit("dup").push(0).emit("lt", f"jz {off}_a", "drop", f"jmp {off}")
    g.mark(f"{off}_a")
    g.emit("dup").push32(int(CS * TILE * ONE)).emit("lt", f"jz {off}_b")
    g.emit(f"shr {TSH}")
    g.push32(int((OYA + HT) * ONE)).load(xcell).emit("sub")         # v = ay
    g.emit("dup").push(0).emit("lt", f"jz {off}_c", "drop", "drop", f"jmp {off}")
    g.mark(f"{off}_c")
    g.emit("dup").push32(int((CS + XR) * TILE * ONE)).emit("lt", f"jz {off}_d")     # (P40: and the rooms' rows)
    g.emit(f"shr {TSH}", "shl 4", "add", "dup").store(CT["n"])
    g.push(int(CMAP)).emit("add", "loadi").store(CT["w"])
    g.emit(f"jmp {off}_e")
    g.mark(f"{off}_d")
    g.emit("drop")
    g.mark(f"{off}_b")
    g.emit("drop")
    g.mark(off)
    g.set(CT["n"], -1)
    g.mark(f"{off}_e")




# 0.2 BELOW the street: everything that stands on the ground (paint at
# 0.04, curbs, feet) must read nearer than the ground at the same pixel,
# and a long face's interpolated depth over-reads -- so the ground is
# lowered until it always loses, at a cost of under a sixteenth of fog.
GROUND_Y = -0.6                  # (P20b: was -0.2; the near rings read true depth now)
assert not FIELDS or GROUND_Y == -0.6            # (the field's seal is baked standing on it)
G_NEAR = 4.0


def ground_mesh():
    """THE GROUND RIDES THE CAMERA. Measured on silicon, the ten asphalt
    faces walked 110k-189k pixels a frame -- the rasteriser walks every
    pixel of a triangle's bounding box, and a near-clipped quad fans into
    triangles each boxing most of the lower screen. But the camera's
    height, pitch and roll never change, so the visible ground is always
    the same trapezoid IN CAMERA SPACE, and this mesh is placed at the
    camera with the camera's yaw every frame:
      NEAR  one triangle, apex behind the bottom of the screen, base 15
            units out. Its screen-clipped box is wholly covered, so it
            walks 1x its pixels, not 2-4x. Depth is interpolated
            linearly in screen space, which over-reads a ground plane's
            depth -- so it can never hide what stands on it -- and the
            fog starts at 15, so nothing in it is fogged either way.
      FAR   four rings, 15 to 60, vertices at true depth so the fog
            ramp reads right (the error inside a ring is under half a
            sixteenth).
    Model space is camera space: x right, z forward, y = 0 the ground."""
    pit = 20 * 2 * np.pi / 1024
    vz = lambda z: 2.15 * np.sin(pit) + z * np.cos(pit)          # noqa: E731
    half = lambda z: spec.W / 2 / spec.FOCAL * vz(z) * 1.3       # noqa: E731
    V, F = [], []
    col = rgb(shade(ASPHALT, (0, 0, 1)))

    def v(x, z):
        V.append((x, GROUND_Y, z))
        return len(V) - 1

    def tri(a, b, c):
        P = [np.array(V[i]) for i in (a, b, c)]
        if np.cross(P[1] - P[0], P[2] - P[0])[1] < 0:     # face UP
            b, c = c, b
        F.append((a, b, c, col))
    apex = v(0.0, 1.0)
    # the sides must clear the bottom screen corners (2.93 out, 1.98 wide)
    # (P20b: the haze starts at 2 now, so the near triangle stops at 4 and
    # rings carry the fog's true depth from there -- one triangle to 15 drew
    # a step in the fog where it met the rings)
    w4 = (G_NEAR - 1.0) * 3.0 / (2.93 - 1.0)
    l4, r4 = v(-w4, G_NEAR), v(w4, G_NEAR)
    tri(apex, l4, r4)
    rings = (G_NEAR, 7.0, 11.0, 15.0, 20.0, 27.0, 36.0, 60.0)   # past the fog (34)
    prev = (l4, r4)
    for z in rings[1:]:
        cur = (v(-half(z), z), v(half(z), z))
        tri(prev[0], prev[1], cur[1])
        tri(prev[0], cur[1], cur[0])
        prev = cur
    g_ = 32 / LIT_AMB0
    lc = rgb(tuple(min(255, int(c_ * g_)) for c_ in shade(ASPHALT, (0, 0, 1))))
    if os.environ.get("TND_GROUND") == "1":
        # THE GROUND IS DRAWN AGAIN (2026-12-11; the player, of dith1: "the alleys floors have a harder red, also some
        # times a the floor shows a stronger red square on the bottom corners"). Under ROOMLIGHT the ground is listed
        # without OBJ_LIT (the room's tint lights it) but its mesh kept the LIT layout -- a block of vertex words the
        # machine then read as faces -- and it has drawn NOTHING since: on his tape it owns no pixel, and where no
        # floor piece lies (the alleys; the glass's lower corners, past a piece's edge) the frame is the clear's, which
        # SKYCLEAR laid in the fog's colour. Here it is the flat mesh the flags say it is.
        # (its colour the plaza's own floor's -- P120's obsidian -- so a piece's edge against it is not a line)
        gc = rgb(shade(_PFC, (0, 0, 1))) if PALACE else lc
        return Mesh([int(round(c * ONE)) for p_ in V for c in p_], [(a_, b_, c_, gc) for a_, b_, c_, _ in F])
    return Mesh([int(round(c * ONE)) for p_ in V for c in p_],
                [(a_, b_, c_, lc) for a_, b_, c_, _ in F], colors=[0] * len(V))
    return Mesh([int(round(c * ONE)) for p_ in V for c in p_], F)


GROUND_M = int(cart.data(ground_mesh(), "ground"))
# P21b: THE SKY IS THE HAZE (the player: "the skybox the black rn to be
# the deepest color of the fog"). The frame clears to CLEAR_RGB, a
# constant of the machine; but a face past the fog's far end IS the fog's
# colour, whatever the district's. So the sky is one triangle riding the
# camera like the ground, 60 out: wide enough that the screen's clip of
# it is wholly covered (its box walks 1x), and behind everything.
SKY_M = int(cart.data(Mesh([int(round(c * ONE)) for v_ in (
    (-120.0, -2.0, 60.0), (120.0, -2.0, 60.0), (0.0, 60.0, 60.0)) for c in v_],
    [(0, 2, 1, 0)]), "sky"))
# P21b: HIS SHADOW (OBJ_BLEND's first use here): a dark blot under him,
# half through, so his weight sits on the street -- and one under the key
_sv = [(0.0, 0.01, 0.0)] + [(0.36 * np.cos(a_), 0.01, 0.27 * np.sin(a_))
                            for a_ in np.arange(8) * np.pi / 4]
SHADOW_M = int(cart.data(Mesh([int(round(c * ONE)) for v_ in _sv for c in v_],
                              [(0, 1 + (k + 1) % 8, 1 + k, 6 << spec.BLEND_A_SHIFT)
                               for k in range(8)]), "shadow"))

# THE AWARE MARKER (tear.py _AWARE): a small gold tetrahedron over every
# demon that has you inside its frontal cone and so can swing -- the ones
# without one are facing the wrong way, the gaps to move through.


def tetra_mesh(size, col):
    V = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], float) * size
    F_ = []
    for a, b, c in ((0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)):
        P = V[[a, b, c]]
        n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.dot(n, P.mean(0)) < 0:
            b, c = c, b
        n = n / np.linalg.norm(n)
        k = 0.7 + 0.3 * max(0.0, n[1])                    # lit from above
        F_.append((a, b, c, rgb(tuple(min(255, int(ch * k)) for ch in col))))
    return Mesh([int(round(c * ONE)) for v in V for c in v], F_)


AWARE_M = int(cart.data(tetra_mesh(0.10, (255, 210, 80)), "aware"))
# P15: THE SPARK (tear.py 3218, the impact burst). Where a fist lands, for
# six frames: a white-hot tetrahedron drawn twice, tumbling against itself
# -- the archive's burst grows through twelve sizes, and an object on this
# machine cannot be scaled, so this one turns instead. Its cells: where,
# and how many frames are left.
# (P29: in shadow boxing the spark marks WHERE THE FIST LANDED -- a point, so small)
SPARK_M = int(cart.data(tetra_mesh(0.09 if L2 else 0.20, (255, 244, 214) if not GRIT_ON else (70, 4, 7)), "spark_m"))
SPARK_FOR = 6
SPK = cart.var("spark", 4)
# P34: THE GUN'S LINE, SEEN. The sight is a row of red beads from him to
# where the shot will land -- as many beads as rounds in the gun -- and a
# red point ON that place (white-hot when the shot is charged). The
# bullet is a streak a unit and a half long, lying along its way.
GUN_RANGE = 13.0                # (the archive's reach for a shot)
BULLET_V = int(2.0 * ONE)       # a frame of the fight: a street crossed in five
RELOAD = 24                     # frames the empty gun takes to be full again
GUN_Y = int(0.95 * ONE)         # the gun's height (his hand's, in the clip)...
GUN_F, GUN_R = int(0.5 * ONE), int(0.14 * ONE)   # ...and its place: ahead of him, to his right
AIM_LINGER = 24                 # frames the aim's lens stays after the shot (to see it land)
KEY_R = int(0.45 * ONE)         # the key, as a thing a shot can meet
SHOT_W = int((FAC - 0.05) * ONE)   # a shot stops at the wall's face
DRAW_MAX = 9                    # (the charged shot's start: it is let go a frame before)
BEAD_M = int(cart.data(tetra_mesh(0.05, (255, 48, 36)), "bead_m"))
DOT_M = int(cart.data(tetra_mesh(0.16, (255, 48, 36)), "dot_m"))
HOT_M = int(cart.data(tetra_mesh(0.22 if not GRIT_ON else 0.13, (255, 244, 214) if not GRIT_ON else (92, 6, 9)), "hot_m"))   # (and where a bullet lands)
ZMESH_T = ZONE_MESH()                    # the burst by zone: white-hot the head, the spark the body, red the legs
FLASH_M = int(cart.data(tetra_mesh(0.085 if not GRIT_ON else 0.066, (255, 226, 140) if not GRIT_ON else (255, 214, 168)), "lab_flash"))     # the flash at the gun's mouth
WDOT_M = int(cart.data(tetra_mesh(0.07, (255, 214, 30)), "lab_wall_dot"))   # P53: where he will meet a wall
# P47 ("the line of sight marker and target are too imprecise, smaller would be better"): the lab's own beads
# and point, about half the size; and where a round lands, a red burst ("a red hit like the punches")
SBEAD_M = int(cart.data(tetra_mesh(0.026, (255, 48, 36)), "lab_bead"))
SDOT_M = int(cart.data(tetra_mesh(0.06, (255, 48, 36)), "lab_dot"))
SHOT_M = int(cart.data(tetra_mesh(0.075, (255, 244, 214)), "lab_dot_hot"))
RHIT_M = int(cart.data(tetra_mesh(0.12, (255, 36, 28) if not GRIT_ON else (84, 4, 7)), "lab_round_hit"))
GORE_M = int(cart.data(tetra_mesh(0.48, (176, 6, 10) if not GRIT_ON else (104, 4, 7)), "palace_gore"))
# GORE2 (the player, 2026-12-10: "start gore", after the night's look at a rupture on the definitive: the pieces
# near-black (82, 4, 7) small pyramids lost on the floor and the red walls; the stains (46, 2, 6) under the body he
# stands behind, hidden by him): THE GORE READS. The piece is FLESH -- one face his skin, the cut wet
# crimson; the stain a lighter blood; a rupture's two stains thrown on the way its pieces fly (a trail to them). The same
# meshes' sizes (no CRAM). Not under his title film. TND_GORE2=1.
GORE2 = PALACE and os.environ.get("TND_GORE2") == "1"
GORE2_THROW = GORE2 and os.environ.get("TND_GORE2_THROW") != "0"      # (the stains thrown: TND_GORE2_THROW=0 keeps them where they fell)


def chunk_mesh(ext, skin, cut):
    V = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], float) * np.array(ext)
    F_ = []
    for i_, (a, b, c) in enumerate(((0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2))):
        P = V[[a, b, c]]
        n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.dot(n, P.mean(0)) < 0:
            b, c = c, b
            n = -n
        n = n / np.linalg.norm(n)
        k = 0.7 + 0.3 * max(0.0, n[1])
        F_.append((a, b, c, rgb(tuple(min(255, int(ch * k)) for ch in (skin if i_ == 0 else cut)))))
    return Mesh([int(round(c * ONE)) for v in V for c in v], F_)


if GORE2:
    # (the old piece's size: a longer one, 0.24 x 0.12 x 0.13, parted his tape 20261210-003303 at frame 8,542 -- the
    #  glass sees the bodies by their pixels, and a piece before one hides other pixels of it: its shape is the fight's)
    FRAG_M = int(cart.data(chunk_mesh((0.17, 0.17, 0.17), (170, 132, 108), (150, 10, 16)), "palace_chunk"))
else:
    FRAG_M = int(cart.data(tetra_mesh(0.17, (150, 8, 12) if not GRIT_ON else (82, 4, 7)), "palace_chunk"))     # (V2: a body's ruptured piece)
# P47 (the player: "are we able to do a laser sight? like a line to the target?"): THE LASER. The machine draws
# no lines and scales no mesh, so the line is LAID from pieces -- eight units, four, two ... an eighth -- each
# two thin blades crossed along its length, the longest that still fits put down first.
LASER_W = 0.016 if not GRIT_ON else 0.011
LASER = []
for len_ in (8.0, 4.0, 2.0, 1.0, 0.5, 0.25, 0.125) + ((0.0625, 0.03125) if PIN_ON else ()):
    b_ = Build()
    b_.quad([(0.0, -LASER_W, 0.0), (len_, -LASER_W, 0.0), (len_, LASER_W, 0.0), (0.0, LASER_W, 0.0)], (0, 0, 1), (255, 28, 22))
    b_.quad([(0.0, 0.0, -LASER_W), (len_, 0.0, -LASER_W), (len_, 0.0, LASER_W), (0.0, 0.0, LASER_W)], (0, 1, 0), (255, 28, 22))
    LASER.append((int(len_ * ONE), int(cart.data(b_.mesh(), f"lab_laser{len(LASER)}"))))
SPKM = cart.data(Table([SPARK_M]), "spark_mesh")   # which spark: a fist's point, a bullet's burst
BK = {k: i for i, k in enumerate(("ex", "ez", "dx", "dz", "rem", "y", "yaw", "hit"))}
_bl, _br = 0.75, 0.035
_bv = [(0, 0, 2 * _bl), (0, 0, 0), (_br, 0, 0.4), (-0.5 * _br, 0.87 * _br, 0.4), (-0.5 * _br, -0.87 * _br, 0.4)]
BULLET_M = int(cart.data(Mesh([int(round(c * ONE)) for v in _bv for c in v],
                              [(e, a, b, rgb((255, 236 - 40 * (k % 2), 150)))
                               for e in (0, 1) for k, (a, b) in enumerate(((2, 3), (3, 4), (4, 2)))]),
                         "bullet_m"))
INVN = cart.data(Table([int(round(ONE / (n + 1))) for n in range(13)]), "inv_n")
AWARE_LIFT = int(1.62 * ONE)

