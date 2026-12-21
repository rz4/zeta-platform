"""rooms.py -- LIMIT-HORROR's rooms: what they are made of, where their lamps hang, where their cameras stand.

The player, 2026-12-19: "make a new game, that uses parts of terminal limit and the city but its more like resident
evil" -- fixed cameras over PAINTED ROOMS, tank controls; the generated lock-and-key city, the map screen and TND's
fighter and enemies carried over; a working title only. This file is the rooms' geometry, in world units (y up, the
floor at y = 0): what the painter (paint.py) bakes into a backdrop -- colour and DEPTH -- and what the game collides
with. One description serves both, so a wall that is painted is a wall that stops him.

A room is axis-aligned: a floor rectangle, walls on its four sides, BOXES standing in it (pillars, crates, a desk),
DOORS set in its walls, LAMPS, and CAMERAS (each a place, a yaw and a pitch in the law's 1024ths of a turn, and the
floor region from which it is the shot: RE's cut when he crosses into another's).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Box:
    x0: float
    z0: float
    x1: float
    z1: float
    h: float
    mat: str = "stone"
    y0: float = 0.0
    kind: str = ""        # "" furniture (he collides with it); "struct": a gallery, a step, a railing, a ladder --
                          # painted and in the way of sight, but where he may stand is the room's walk code (vertical.py)


@dataclass
class Door:
    side: str            # "n" (z = z1), "s" (z = z0), "e" (x = x1), "w" (x = x0)
    at: float            # its centre along the wall
    to: str              # the room it opens into
    to_door: int         # which of that room's doors he comes out of
    w: float = 1.2
    h: float = 2.3
    lock: object = ""    # the key it asks for ("" open), or a sector lock's combo: (red, green, yellow) counts held
    shortcut: bool = False   # a sector shortcut (citysectors): a door the plan's tree does not have
    stair: str = ""      # "up" or "down": to the floor above or below (the fold); "" a door
    via: str = ""        # how, when stair is set: "stairs", "ladder" or "elevator"
    level: int = 0       # the level of its room it opens on (vertical.py): 0 the floor, 1 the first gallery...; in an
                         # elevator car, the floor the car must stand at for this door to open


@dataclass
class Lamp:
    x: float
    y: float
    z: float
    rgb: tuple = (1.0, 0.82, 0.55)
    power: float = 6.0
    key: bool = False     # the lamp whose shadow is baked into the shadow bit (PICK_SH)


@dataclass
class Camera:
    x: float
    y: float
    z: float
    yaw: int              # 1024ths of a turn; yaw faces (-sin, cos) in (x, z)
    pitch: int            # 1024ths; positive looks down
    zone: tuple           # (x0, z0, x1, z1): he stands here -> this is the shot
    level: int = 0        # ...on this level of the room


@dataclass
class Room:
    name: str
    x0: float
    z0: float
    x1: float
    z1: float
    h: float
    floor: str = "tile"
    wall: str = "paper"
    boxes: list = field(default_factory=list)
    doors: list = field(default_factory=list)
    lamps: list = field(default_factory=list)
    cams: list = field(default_factory=list)
    pawns: list = field(default_factory=list)    # (x, z, heading): TND's pawn, standing (what it does is his to say)
    ambient: tuple = (0.05, 0.06, 0.07)
    key: tuple = None     # (colour, x, z): a key lying here
    danger: int = 0
    level: int = 0        # its floor (the fold)
    wing: int = -1        # its sector (the sector house: a sector is a wing)
    theme: str = ""       # its wing's theme (citysectors.THEMES)
    # VERTICALITY (his, 2026-12-20: "staircases that can we walked up, or ladders or elevators but not just a
    # replacement of doors"; vertical.py builds these)
    levels: list = field(default_factory=lambda: [0.0])   # each level's floor height; a tall room has several
    decks: list = field(default_factory=list)     # (level, x0, z0, x1, z1): where a level above the floor is walked
    flights: list = field(default_factory=list)   # Flight: a staircase he walks up
    ladders: list = field(default_factory=list)   # Ladder: one he climbs
    holes: list = field(default_factory=list)     # Hole: a broken floor; he falls through to the room below
    ceil_holes: list = field(default_factory=list)  # (x0, z0, x1, z1): the hole above, seen from below
    lift: dict = None     # an elevator car: {"panel": (x, z), "floors": [labels]} (vertical.py)
    cells: list = field(default_factory=list)     # (floor, x, z) of the plan's cells this room is (the pause's map)


@dataclass
class Flight:
    x0: float
    z0: float
    x1: float
    z1: float
    axis: str             # "z+" climbs toward +z, "z-", "x+", "x-"
    lo: int               # the level at its foot
    hi: int               # the level at its head


@dataclass
class Ladder:
    cx: float             # where he hangs on it
    cz: float
    head: int             # facing it (the cart's heading: 0 looks toward +z)
    lo: int
    hi: int
    foot: tuple           # (x, z) he steps off to at the bottom, on level lo
    top: tuple            # (x, z) he steps off to at the top, on level hi


@dataclass
class Hole:
    x0: float
    z0: float
    x1: float
    z1: float
    to: str               # the room below
    tx: float             # where he lands in it
    tz: float


# ---- the first two rooms: a hall and an office, a door between them -----------------------------------------------
HALL = Room(
    "hall", -4.0, 0.0, 4.0, 10.0, 3.6, floor="tile", wall="paper",
    boxes=[Box(-1.9, 4.1, -1.3, 4.7, 3.6, "stone"),          # two pillars he walks behind
           Box(1.3, 6.3, 1.9, 6.9, 3.6, "stone"),
           Box(2.6, 1.0, 3.6, 1.6, 0.9, "wood")],              # a low cabinet by the near wall
    doors=[Door("n", -1.5, "office", 0)],
    lamps=[Lamp(0.0, 3.2, 5.2, power=9.0, key=True),
           Lamp(-3.4, 2.2, 9.3, rgb=(0.55, 0.7, 1.0), power=2.5)],
    cams=[Camera(3.5, 3.0, 0.4, 128, 72, (-4.0, 0.0, 4.0, 10.0))],
    pawns=[(-0.6, 7.6, 512)],                                 # past the pillars, under the lamp's edge, facing him
)

OFFICE = Room(
    "office", -3.0, 0.0, 3.0, 6.0, 3.0, floor="wood", wall="plaster",
    boxes=[Box(-0.9, 3.2, 1.1, 4.2, 0.8, "wood"),              # the desk
           Box(1.9, 5.2, 2.9, 5.9, 2.0, "metal")],             # a cabinet
    doors=[Door("s", -1.5, "hall", 0)],
    lamps=[Lamp(0.1, 1.6, 3.7, rgb=(1.0, 0.9, 0.6), power=3.0, key=True)],
    cams=[Camera(-2.7, 2.6, 5.6, 640, 80, (-3.0, 0.0, 3.0, 6.0))],
)

ROOMS = {r.name: r for r in (HALL, OFFICE)}
