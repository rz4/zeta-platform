"""THE KINDS, AND THE POOL THEY SPEND (games/tnd/docs/TND-LADDER.md, "THE FORGE'S TWO AXES, AND THE POOL")

The player, 2026-12-11: "the enemies computational resources, ie the available rendering and behavior throughput
should come from a common pool. in essence the perfect rival uses all the resources to be the only enemy for the
player, from there the pool can be fractalized to give larger sets of enemies"; and, the same day: "lets generalize
our approach so that we can introduce more enemy kinds and behaviors over time, with the same idea that the set
will spend a collective budget, the rival is essentially a single enemy using the full budget. this way we dont
have to just have the enemies we have now built around reusing the players mesh poses and kit".

So an enemy is a KIND: a record of data, and nothing in it says "his body, smaller". A fight is a ROSTER: kinds
and how many. A place has a POOL: what is left of the machine when the arena and he are drawn. A roster SPENDS the
pool, and one that spends more than there is is refused where the cart is built, not found on glass.

    python3 games/tnd/kinds.py            the kinds, what each costs, and the rosters against the pool

WHAT IS MEASURED AND WHAT IS NOT. The price of a body (Kind.points) is the line through three measured bodies
(games/tnd/measure/pool_placed.py, cru1 on the simulated silicon, 2026-12-11: 150 faces 3.9 points of the frame at
two units, 252 faces 4.6, 369 faces 5.4): 2.87 points for being a body and 0.685 a hundred faces. Past 369 faces,
and for a body not man-sized on the glass, it is an extrapolation: meter the kind (pool_placed.py) and write its
own number in `points_measured`. A body's thinking was 2,525 to 2,676 instructions whatever its size.

WHAT THE CART READS TODAY. gen_tnd.py takes its sizes from here (file, kit, pace, tell, wait, dodge, weight,
strings, health): the four below are the cart's four, word for word. `law`, `parts`, `scale` and a move's own
`reach` / `worth` are the record's shape for what is not built yet; nothing reads them.
"""
from __future__ import annotations

from dataclasses import dataclass, field

GATE = 90.0                      # points of the frame a scene may spend (TND-INCARNATION's resource gate)
BODY_POINTS, FACE_POINTS = 2.87, 0.685 / 100      # measured: a body for being one; a face
BODY_INSTR = 2_650               # measured: a body's thinking, instructions a frame (the most seen, rounded up)
FUEL = 65_536                    # spec.FUEL
CM_FACES, CM_VERTS = 4_096, 2_048     # spec.CM_FMAX, spec.CM_VMAX: cart meshes a frame


@dataclass(frozen=True)
class Move:
    """one thing a kind can do to him. `clip` is a clip in the kind's own body file; reach and worth are the
    move's own (today the cart has one table of them for his moves' names: yard_reach2, yard_worth)"""
    clip: str
    reach: float = 0.0           # units; 0: the cart's table for this clip's name
    worth: int = 0               # off his 140; 0: the cart's table
    weight: int = 1              # of the pack's attention while it is thrown (Dawe's attack weight)


@dataclass(frozen=True)
class Law:
    """how a kind MOVES when it is not striking -- its piece's rule. Proposed; the cart has one law for all."""
    ring: float = 1.35           # how near it stands to strike
    wait_ring: float = 3.0       # where it waits its turn
    bearing: str = "side"        # where about him it wants to be: side | front | blind | any
    approach: str = "walk"       # walk | leap | charge


@dataclass(frozen=True)
class Kind:
    name: str
    body: str                    # the body file's stem: build/tiers/clips_<body>.npz and its react_, falls_
    faces: int
    verts: int
    pose_words: int              # words of the cart a pose of this body is
    health: int
    walk_pace: float             # (TIER_IS: its pace a frame in the old scenes, how near it comes)
    stand: float
    pace: float                  # (YARD_TIERS: in the fight) a frame
    tell: int                    # frames it shows a string coming
    wait: int                    # frames between strings
    dodge: int                   # swings of 256 it slips
    blow: float                  # its blows' weight
    strings: tuple               # of tuples of clip names
    clips: tuple                 # its bank: the clips the cart carries for it, in the bank's order
    moves: tuple = ()            # Move records, where a move is the kind's own and not his by name
    law: Law = field(default_factory=Law)
    scale: float = 1.0           # its height on the glass against a man's (prices its pixels; nothing reads it)
    parts: tuple = ()            # (kind name, x, y, z): other bodies bound to this one in one figure
    grid_weight: int = 0         # of the pack's places about him; 0: by its points
    points_measured: float = 0.0     # its own metered price at two units, where it has one

    @property
    def points(self) -> float:
        """points of the frame, standing two units before him"""
        if self.points_measured:
            return self.points_measured
        return BODY_POINTS + FACE_POINTS * self.faces * self.scale ** 2

    @property
    def measured(self) -> bool:
        return bool(self.points_measured) or (self.faces <= 369 and self.scale == 1.0)


_KIT = ("guard2", "walk2", "special")
_JC = _KIT + ("jab", "cross")
_EL = _JC + ("lead_hook", "rear_hook", "lead_uppercut", "dodge_back")
KINDS = {k.name: k for k in (
    Kind("horde", "190", 150, 109, 239, health=3, walk_pace=0.030, stand=1.8,
         pace=0.045, tell=40, wait=90, dodge=0, blow=0.8, strings=(("special",),) * 4, clips=_KIT,
         points_measured=3.9),
    Kind("common", "300", 252, 172, 384, health=5, walk_pace=0.040, stand=2.1,
         pace=0.058, tell=26, wait=60, dodge=0, blow=1.0,
         strings=(("jab", "cross"), ("jab", "jab", "cross"), ("special",), ("cross",)), clips=_JC,
         points_measured=4.6),
    Kind("elite", "440", 369, 243, 550, health=8, walk_pace=0.045, stand=2.4,
         pace=0.068, tell=18, wait=40, dodge=100, blow=1.15,
         strings=(("jab", "cross", "lead_hook"), ("jab", "jab", "rear_hook"), ("lead_uppercut", "cross"),
                  ("lead_hook", "special")), clips=_EL, points_measured=5.4),
    Kind("double", "440", 369, 243, 550, health=12, walk_pace=0.045, stand=2.4,
         pace=0.076, tell=12, wait=26, dodge=170, blow=1.25,
         strings=(("jab", "cross", "lead_hook", "special"), ("jab", "jab", "cross", "rear_uppercut"),
                  ("lead_hook", "rear_hook", "lead_uppercut"), ("cross", "lead_uppercut", "special")),
         clips=_JC + ("lead_hook", "rear_hook", "lead_uppercut", "rear_uppercut", "dodge_back"),
         points_measured=5.5),
)}
ORDER = ("horde", "common", "elite", "double")      # the cart's rows, in their order (Y_TIERS)

# GROWN (the player, 2026-12-11: "make new enemy types, these turn into more demonic growing from the meshes we have,
# more detailed just make it close to the tear not demon lore" -- and then his canon, games/tnd/docs/
# TND-TREE-OF-BLOOD.md, which threw out the first four I grew: "The Devil is not defined by horns"; "Demons should
# express their functional condition rather than resemble interchangeable fantasy creatures. A demon may look
# compressed, rigid, divided, corrupted or trapped within repetition"; the Jester "should not be reduced to a comic
# figure, an evil clown"). The four rows' BODIES, grown from the three sizes' own files by swarm/demons/grow.py
# (vertices moved, a few faces added, the same in every pose): each row keeps its kit and its fight.
#   the pawn    a HUSK     Nigredo, the black leaf -- "a body is a husk of life": gaunt, hunched, blackened, the skull ashen
#   the common  the SEALED "compressed, rigid" (the atom SEL): a white shell hardened over the dark, a blank plate for a face
#   the elite   the THORN  the rose tree (KNO): divided down its middle, white and red, thorns up its back and round its brow
#   the double  J          the Fool's zero: not yet determined -- lozenges in two near greys; the cart's material decides
# NOT GROWN: a Devil ("accumulated pressure and restraint rather than mere size or ugliness"; the golden tear). No row is his.
# gen_tnd.py reads this with TND_GROWN=1; unset, the bodies are the three sizes as they were.
GROWN = {"horde": "husk", "common": "sealed", "elite": "thorn", "double": "jester"}
# THE SECOND GROWTH (the player, 2026-12-12: "can you improve the enemy designs?"; swarm/demons/grow.py, husk2 sealed2
# thorn2): the same three conditions said by the outline first. TND_GROWN=2; J's body is as it was.
GROWN2 = {"horde": "husk2", "common": "sealed2", "elite": "thorn2", "double": "jester"}
# ...and FAR OFF (gen_tnd.py P78: past 2.9 units the larger rows are drawn on the pawn's 150 faces) each row is ITSELF,
# grown on the pawn's mesh, where the first growth made every far body the husk.
GROWN2_FAR = {"common": "sealed2f", "elite": "thorn2f", "double": "jesterf"}
GROWN_NAME = {"horde": "husk", "common": "the sealed", "elite": "the thorn", "double": "J"}
GROWN_FACES = {"husk": (150, 109), "sealed": (256, 174), "thorn": (385, 251), "jester": (371, 244)}     # (faces, vertices)
# ...and how each FIGHTS, grown (mine, for his hands to judge; the rows above are the cart's as he has played them and
# are not touched). What a body is should be what it does (TND-DIRECTION 3: "A demon's appearance should communicate
# something about its capabilities and history"):
#   husk    degraded: quicker to swing and to come again, and it has less in it (pace .045 -> .050, tell 40 -> 34, wait 90 -> 76)
#   sealed  rigid: slower, a long tell, slips nothing, heavier, harder to put down (pace .058 -> .050, tell 26 -> 32, wait 60 -> 66,
#           blows 1.0 -> 1.25, health 5 -> 7)
#   thorn   divided and quick: a short tell, slips more, lighter (pace .068 -> .072, tell 18 -> 15, wait 40 -> 36, slips 100 -> 130,
#           blows 1.15 -> 1.05)
#   J       as the double: his fight is the Tyrant's phases and his own row (games/tnd/docs/TND-J.md)
GROWN_FIGHT = {"horde": dict(pace=0.050, tell=34, wait=76),
               "common": dict(pace=0.050, tell=32, wait=66, blow=1.25, health=7),
               "elite": dict(pace=0.072, tell=15, wait=36, dodge=130, blow=1.05)}


def grown():
    """KINDS with the grown bodies' fights: what gen_tnd.py reads under TND_GROWN=1"""
    from dataclasses import replace
    return {n: replace(k, **GROWN_FIGHT.get(n, {})) for n, k in KINDS.items()}


@dataclass(frozen=True)
class Arena:
    """a place: what the frame costs there with him in it and nobody else"""
    name: str
    empty_points: float
    faces: int                   # cart faces listed with nobody (his own and the place's)
    verts: int
    measured: bool = True

    @property
    def pool(self) -> float:
        return GATE - self.empty_points


# (the plaza as the Crucible lights it: pool_placed.py's "nobody", 56.4%; its 1,102 faces are his 737 and the
#  place's; the vertices are NOT metered yet -- his body's and the place's, a supposition from the faces)
ARENAS = {"plaza": Arena("plaza", 56.4, 1_102, 800, measured=True)}


@dataclass(frozen=True)
class Spend:
    points: float
    pool: float
    faces: int
    verts: int
    instr: int
    bodies: int
    shares: dict                 # kind -> one body's share of what the roster spends: its tempo
    why: tuple                   # what it breaks; empty: it fits

    @property
    def fits(self) -> bool:
        return not self.why


def spend(roster, arena="plaza", program_base=19_500) -> Spend:
    """a roster -- ((kind, how many), ...) -- against a place's pool. A body's SHARE is its points of the
    roster's: with the pack's one stream of moves, how many of its beats are that body's."""
    a = ARENAS[arena]
    ks = [(KINDS[n], c) for n, c in roster]
    pts = sum(k.points * c for k, c in ks)
    faces = a.faces + sum(k.faces * c for k, c in ks)
    verts = a.verts + sum(k.verts * c for k, c in ks)
    n = sum(c for _, c in ks)
    instr = program_base + BODY_INSTR * n
    why = []
    if pts > a.pool + 1e-9:
        why.append(f"{pts:.1f} points of a pool of {a.pool:.1f}")
    if faces > CM_FACES:
        why.append(f"{faces} cart faces of {CM_FACES}")
    if verts > CM_VERTS:
        why.append(f"{verts} cart vertices of {CM_VERTS}")
    if instr > FUEL:
        why.append(f"{instr} instructions of {FUEL}")
    return Spend(pts, a.pool, faces, verts, instr, n, {k.name: k.points / pts for k, _ in ks} if pts else {}, tuple(why))


def rival_room(arena="plaza") -> dict:
    """what ONE body may be, there: the pool undivided"""
    a = ARENAS[arena]
    by_points = int((a.pool - BODY_POINTS) / FACE_POINTS)
    return dict(points=a.pool, faces_by_points=by_points, faces_by_store=CM_FACES - a.faces,
                verts_by_store=CM_VERTS - a.verts, instr=FUEL - 19_500)


# the cart's own crowd, and what the pool would hold otherwise (none of the others is built)
ROSTERS = {
    "the forge's seven": (("elite", 1), ("common", 1), ("horde", 4), ("double", 1)),
    "eight pawns": (("horde", 8),),
    "four commons": (("common", 4),),
    "two elites and two pawns": (("elite", 2), ("horde", 2)),
    "one double": (("double", 1),),
}

if __name__ == "__main__":
    print(f"{'kind':8s} {'faces':>5s} {'verts':>5s} {'points':>6s} {'bank':>8s}  kit")
    for n in ORDER:
        k = KINDS[n]
        print(f"{n:8s} {k.faces:5d} {k.verts:5d} {k.points:6.1f} {'' if k.measured else '(supposed)'}"
              f"{k.pose_words:6d}/pose  {len(k.clips)} clips, strings of {sorted({len(s) for s in k.strings})}")
    a = ARENAS["plaza"]
    print(f"\nthe plaza: {a.empty_points}% with nobody; the pool {a.pool:.1f} points to the gate of {GATE:.0f}")
    r = rival_room()
    print(f"ONE body there: {r['points']:.1f} points -- {r['faces_by_points']} faces by the frame, "
          f"{r['faces_by_store']} by the face store, {r['verts_by_store']} vertices by the vertex store")
    for name, ro in ROSTERS.items():
        s = spend(ro)
        print(f"\n{name}: {s.bodies} bodies, {s.points:.1f} of {s.pool:.1f} points, {s.faces} faces, {s.verts} vertices, "
              f"{s.instr} instructions -- {'FITS' if s.fits else 'REFUSED: ' + '; '.join(s.why)}")
        print("   a body's beats of the pack's:", ", ".join(f"{k} {v:.0%}" for k, v in s.shares.items()))
