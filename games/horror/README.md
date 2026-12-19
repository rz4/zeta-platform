# LIMIT-HORROR (working title)

A survival-horror game for the Zeta, beside TEAR NOT DEMON.

## His decisions (2026-12-19)

- "make a new game, that uses parts of terminal limit and the city but its more like resident evil"
- **Camera**: fixed cameras over **painted rooms** (pre-rendered backgrounds with depth).
- **Controls**: **tank controls**.
- **Carried over**: the **generated lock-and-key city** (Terminal Limit's generator, the box city's sectors, keys,
  locks and shortcuts), **the map screen**, **TND's fighter and enemies** as stand-ins.
- **Title and premise**: a working title only. The story is his; nothing is invented here.

## How it is made

| part | file | what |
|---|---|---|
| rooms | `rooms.py` | each room's floor, walls, boxes, doors, lamps and cameras, in world units: one description is both what is painted and what he collides with |
| painter | `paint.py` | the room drawn by the **law's own renderer** through the game's camera, so the depth of a painted wall is the depth a live face there would have, to the count; the colour then lit per pixel (lamps, box shadows, corners), graded and dithered to 5:5:5. The key lamp's shadow is the backdrop's shadow bit (`spec.BG_SHADOW`, readable with `PICK_SH`) |
| the game | `horror.c` | tank controls, collision, doors (a black cut while the room changes), his clips, the shot |
| the cart | `gen_horror.py` | paints every room into a backdrop in the CRAM (`spec.BG_SRC`: the frame clears to it, depth included), packs TND's body (build/him) as cart meshes cut at the hip, lays the tables, compiles the C |

    python3 games/horror/gen_horror.py      # -> games/horror/horror.zol (previews in build/horror/)
    ./zeta-cli run games/horror/horror.zol

## The first slice (2026-12-19)

Two rooms (a hall with two pillars, an office with a desk), one door, one camera each. He walks, turns, runs (B),
raises the gun (R); A at a door opens it.

- **Observed**: the law and the silicon agree bit for bit over a 737-frame route (out of the door, behind the
  pillar, a run, back to the door, the office, the gun): `CROSS PASS`. A frame costs 760 of 65,536 instructions.
  He passes behind the painted pillars per pixel.
- **Room in the machine**: a painted camera angle is 92,160 words of CRAM; the CRAM holds about 44 of them before
  any packing.

## Light on the bodies (2026-12-19)

His words: "keep the fighter for now and use him and the pawn, can the lightign work on the bodies?"

- The painter also bakes each room's **body light**: a 5:5:5 word every 0.25 units of floor (`paint.body_light`), from the
  same lamps, box shadows and grade as the painting. Each frame `horror.c` reads it where a body stands and eases that
  body's `OBJ_OTINT` a level a frame (a door snaps it). The pawn wears TND's `PAWN_TINT` times the light.
- Cart meshes are flat (spec: their lit bits are not read), so the light is one level a body, not shading across it.
- **The pawn** stands in the hall, idling, and blocks him.

## The shamble (2026-12-19)

His words: "shamble, its the traditional zombie".

- A pawn in his room turns toward him (ZTURN 3/1024 a frame, the short way) and, while he is ahead of it, shuffles
  forward at SHAMBLE 0.015 a frame -- half his walk -- on the walk clip at half rate. At arm's reach (NEAR 0.7) it
  stands. It slides along walls and boxes; it does not find its way round them. It stays in its room.
- **Observed**: from the hall's far side it reaches him at the door in about 200 frames; following him across the hall,
  it closes and stands at reach.
- Not decided (his): what it does at reach (a grab, a bite, damage), whether it follows through doors, what stops it.
- **Observed**: `CROSS PASS`, the same 737-frame route; 8,605 DMEM words free.

## The house (2026-12-19)

His words: "yes more cameras per rooms, and as many rooms as we can fit to push things".

- **As many as fit**: the CRAM holds 4,063,248 words; an angle is 92,160 and his body 122,662, so 42 angles fit. The
  house takes **40** (two kept back for the pawns' deaths and the like): `house.CAM_BUDGET`.
- **The rooms** (`house.py`): Terminal Limit's generator (`games/tnd/city.py`) on a 4 x 4 grid, seed 1 (a pure tree):
  sixteen rooms, the tree's edges their doors. A dead end is a small room, a straight a corridor, the rest halls; the
  look (floor, walls, lamp colour, how dim) follows the room's danger. Furniture is random but never in a doorway, and
  a flood fill proves every door, key and pawn of a room still joined.
- **Locks and keys**: three keys (red, green, yellow, citysectors' kinds) in dead ends hanging off the route; each key's
  lock is the route's door into the next key's stretch, the last the door into the far end. `solve()` proves it.
- **Cameras**: one a room, then the budget to the longest rooms (at most three), each a slab of the long axis; a camera
  is the best of the room's high corners and wall middles for its slab (the most of it seen, past the pillars). The
  game cuts when he leaves a zone by more than HYST (0.3).
- **Pawns**: seventeen, where danger is 3 or more, two where it is deep.
- **Observed**: on the law, a scripted solve (`swarm/horror/hr_house.py`): every lock refuses without its key, each key
  is taken, the far end is reached, every one of the 40 shots is shown. Build: 5,909 DMEM words free.
- **Not yet (his to say)**: what a locked door tells him (now: nothing happens), and how he sees what keys he holds
  (the map screen is the natural place).

## Sixty-three rooms, streamed (2026-12-19)

His words: "how about more rooms?"; then, asked how: "Stream from SD", "8x8, 64 rooms".

- **The house**: 9 x 9, seed 2 -- every 8 x 8 the generator makes has 4..7 plazas and so 52 rooms at most; a 9 x 9
  with six lands at **63**. A plaza (the generator's 2 x 2 of open nodes) is one **great hall**, 12-14 units across,
  its doors in the halves of the walls its nodes stand in. A plaza's loop must not walk round a lock: `generate()`
  asserts every lock is needed. 171 angles (a small room two, the rest three); 57 pawns.
- **Where the pictures are**: the CRAM keeps the **42** angles nearest the start (15 rooms) as backdrops. The other
  **129** are on the card -- `build/horror/horror-rooms.bin`, 48 MB, slot 5 (`stream.bin`: the core's "Stream" slot,
  deferload; TND uses 2, 4, 6, 7) -- and are read into the **far memory** while he plays, drawn from there as a plate
  the size of the glass (`spec.PLATE_BASE`; a far plate's bit 15 SET is a missing pixel, so a streamed angle has no
  shadow bit).
- **The stream** (`horror.c` `stream()`): one card read in flight, 1,024 words, so a chunk a second frame: 1,023 words
  of picture and a seeded checksum, stored only if it checks (a late card's buffer, or the zeros of its first second,
  are read again). 91 chunks an angle: **about 3 s an angle**. Read order: the shot he wants now, then his room's,
  then outward through the doors. A door's black HOLDS until the picture behind it is in; an in-room cut holds the
  old shot until the new one is.
- **Light maps** moved to the CRAM (`DMA2` into `lbuf` on each door).
- **Observed**:
  - law: the stream stores 269 chunks in the 540 frames after the card wakes, every word equal to the file; a streamed
    angle draws the painting to the pixel (99.24% equal; the rest his body). The whole house is in by frame 23,539
    (6.5 min of play, standing still).
  - law, the scripted solve through 60 doors at no pause at all (the worst case): every lock refuses, the keys are
    taken, the far end reached; 18 doors held their black, mean 52 frames, max 184. Worst frame 19,935 of 65,536
    instructions. (A first build ran OUT of instructions on a door: the room ordering was quadratic -- 63 rooms --
    and a door's frame never finished. Now linear.)
  - silicon from a law snapshot of the loaded house (the modelled card holds 4,096 words a slot, so the stream must be
    idle): `CROSS PASS`, 782 frames over a streamed room's three shots. **Not crossed on silicon**: the card reads
    themselves, and a door between streamed rooms.
  - silicon's clock meter in the busiest streamed shots (a plate the size of the glass, him, two pawns): worst
    **496,301 clocks, 57.4%** of the frame.
- **Before the Pocket**: `horror-rooms.bin` goes on the card as `stream.bin` (his approval: it replaces that slot's
  file).

## Next (in his order where he gave one)

1. ~~The rooms from the generated city~~ (the house, above).
2. ~~Several cameras a room~~ (the house, above).
3. The map screen (and the keys he holds on it).
4. TND's enemies, slow and persistent.
5. Items and keys picked up; a door that asks for one.
