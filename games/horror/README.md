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

## Two hundred and one rooms, cached (2026-12-19)

His answer: "~200 rooms, cache (Recommended)". `house.py`: GRID 15, SEED 3 -- 201 rooms (eight plazas folded into
great halls), 540 angles: 40 in the CRAM, 500 on the card (`horror-rooms.bin`, 186 MB). The far memory holds 180
angles, so it is a CACHE now: a read claims a free slot, else the slot of the angle farthest (in doors) from him, if
it is farther than the one wanted. Rooms are read nearest first.

- **A bug found by the solve**: a room's record length is packed above bit 22 of its RMAP word; a great hall's is 645
  words, which sets the sign bit, and `>> 22` gave -379 -- the copy was refused and he stood in the new room with the
  old room's walls. No record of the 63-room house reached 512 words. Fixed with `& 1023` (`go_room`).
- **Observed** (law, unless said):
  - the stream: every stored chunk equal to the file; the cache settled (all 180 slots full) by frame 33,221.
  - the scripted solve, never pausing (the worst case): every lock refuses without its key; through to the far end,
    170 doors; 167 held their black for the stream, mean 92 frames, max 185. Worst frame 39,068 of 65,536
    instructions.
  - silicon, from a law snapshot of the settled cache: `CROSS PASS` 781 frames over three streamed shots, and 369
    frames through a door between two streamed rooms (r155 -> r142).
- **Not verified**: the card reads on silicon (the modelled card holds 4,096 words a slot); a 186 MB file on the
  Pocket's card.

## The fold: the plan made into floors (2026-12-20)

His idea: "use some of the hilbert curve tranform to make the map 3D from the 2d layout"; then "1 but a size that maps
NxN to MxMxM", 8 x 8 -> 4 x 4 x 4; then "stairs or ladders or elevators?" -- "Mix, by the room", "Fade, like a
door". Build it with `HORROR_ROOMS=fold` (-> `horror-fold.zol`, `build/horror/horror-fold-rooms.bin`); the default
build is still the 201-room house.

- `fold.py`: a cell of the 8 x 8 plan -> its index on a 2D Hilbert curve -> that index's cell on a 3D Hilbert curve
  (4 x 4 x 4, the third axis the floor). Both curves are checked before use (permutations; every step one cell).
- Consecutive cells are neighbours in both, so the curve joins the house: Terminal Limit's tree edges that are still
  neighbours after the fold are kept (a door on a floor, a link between floors); the cut ones are replaced by the
  curve's own steps, first come, to a spanning tree (no loops: every lock is needed). Seed 3: 52 plan edges kept,
  20 cut, 11 curve steps joined; 23 links between floors.
- Start and far end: the ends of the folded tree's longest path; danger, how far along it (0..11).
- **A link between floors** is a door in the game (the same fade, the same record), painted by what it is: from a
  small dead-end room a LADDER through a hatch; into the deep rooms (danger >= 8) an ELEVATOR; stairs otherwise.
  Seed 3: 10 stairs, 7 ladders, 6 elevators. Thresholds and the paint are MINE, placeholders.
- 64 rooms, 176 angles: 41 in the CRAM, 135 on the card (50 MB); the whole house fits the cache.
- **Observed** (law): the solve, never pausing -- every lock refuses without its key, through to the far end;
  128 doors, 125 held their black for the stream (mean 79 frames, max 185); worst frame 23,348 of 65,536
  instructions; nothing evicted.
- Not yet: a map screen that shows floors; silicon cross of the fold.

## Terminal Limit's cameras (2026-12-20)

His question: "have you used the same camera placement from terminal limit, they were trying to be more cinematic".
No -- the house used MY placement (a high corner or wall middle, the most of its stretch in view). Terminal Limit's
(`terminal-horizon/.archive/temp/game/scenario/generator/utils/cameras.py` and `game/cameras/utils.py`) is now
`house._tl_cameras`, a room for a cell: the camera stands at the back of its stretch and looks along the route toward
the way on; by a lock it is swapped and looks back at him; a dead end gets the overhead; height wall * PHI^5 +
v * wall * PHI^4, sideways h * cell * PHI^4, target on the floor shifted the other way (PHI = 23/13 - 1, a point of a
257 x 257 grid). MINE: a shot must still show 60% of its stretch or another grid point is drawn. Observed in the
previews (`swarm/horror/cams_mine_vs_tl.png`): mine stand at 2.65-2.85 m; TL's at 0.95-1.96 m, pillars in the
foreground.

His pick (2026-12-20): **"TL's, no overhead"** -- Terminal Limit's placement is the default for both houses
(`HORROR_CAMS=mine` brings back the high corners); a dead end gets a low shot from its doorway, looking in, instead
of TL's overhead (`swarm/horror/deadend_doorway.png`).

## The start menu, and the boot film (2026-12-20)

His words: "we need a scary terminal limit start menu", then "and the zeta boot movie". Asked: "A room behind it",
"NEW GAME + CONTINUE", "Title only".

- `title.py`: Terminal Limit's start menu (terminal-horizon/.archive/temp/game/menus/start_menu, menus/config.py) --
  "TERMINAL LIMIT" in its Compacta and its red (255, 25, 55), its button boxes, its PSX postfx (dither, scanlines, a
  red-split aberration, vignette, desaturation, a tint) -- baked over a painted corridor, twice: the lamp on, the lamp
  off. The font is read from terminal-horizon's assets (TL_FONT), not kept here.
- `horror.c` `title_frame`: the lamp flickers by a seeded table (FLK, 256 frames); a pawn shambles down the corridor
  at the camera; close, it waits -- and the next time the lamp goes out, it is back at the far end. A or START: NEW
  GAME, into the start room out of the black. CONTINUE is painted grey (no saves yet). The card is read under the
  menu, the start room first. HORROR_TITLE=0 boots straight into the house.
- The film -- his correction: "no the short version of the zeta boot like in tnd": `zeta/deploy.with_film(...,
  short=True)` (FACE_SHORT: the white, ZETA, the fade to black), and `stage_menu(..., film="short")` to stage it.
  The whole film wanted 368,641 CRAM words below the game's (its sky plates); the short one has none, and the build
  holds back FILM_WORDS = 64,000 (HORROR_FILM=0 does not) -- the film also shelves the game's 32,768-word program in the
  CRAM; 16,000 failed once the pause took the slack, so the build now wraps the film itself and fails if it will not
  take the cart (build/horror/film/). The film's media is
  local, not in git (`assets/`, linked from zeta-platform).
- The corridor, its lamps, the flicker's rhythm and the pawn's walk are MINE, placeholders.
- **Observed** (law, the folded house): behind the short film, the menu up at frame 285 (4.75 s from power-on);
  without the film, the pawn from z 12.6 to 2.7, gone in the dark; 419 chunks read under the menu in 900 frames;
  worst frame 16,312 of 65,536 instructions; A -> the start room. `swarm/horror/title_law.png`, `film_law.png`.
  The solves with the menu and the film's reserve (NEW GAME pressed): the folded house 128 doors, worst frame
  23,710 instructions; the 201-room house 170 doors, worst 39,466.
- **Not verified**: silicon; the Pocket.

- **Worn** (his pick, 2026-12-20: "can you stylisze the start menu a bit more", from three mockups in
  swarm/horror/title-styles/styles.png): a smaller letter-spaced title low on the left, eaten by grime and scratches,
  a red glow; bare-text menu with a red cursor; a vignette and grain baked in. `TITLE_STYLE=tl` brings back the first
  menu. The zombie is drawn live, so it does not wear the vignette or grain.

## The pause: ITEMS and MAP (2026-12-20)

His words: "can we also have a inventory and map menu on pause like old resident evil, but the map can be a 3D layered
map bashed of what we atarted in TND". Asked: "One pause, two tabs", "Exploded stack, yours lit", "Visited + map
items", "RE grid + examine".

- START in play pauses (the game stands still; the card is read on). L / R: the tab. START or B: back.
- ITEMS (`pause.py`, `horror.c` `pause_frame`): eight slots; the handgun, then the keys he holds, turning (cart
  meshes in front of a fixed camera; the gun's mesh is a placeholder of three boxes). The d-pad moves a red cursor;
  the chosen one turns in the window, its name below -- a PLATE out of the far memory's last 20,476 words (the cache
  ends before them), put there from the CRAM in the first ten frames, before the card is read. A brings it close;
  B lets it go.
- MAP (the folded house only -- the 201-room house is one floor): TND's sector map's way (blocks baked into cart
  meshes at the build). A room a block, the four floors stacked apart, seen from above a corner; a stair, ladder or
  elevator a column in its colour up to the next layer; a door a slab between blocks, a locked one its key's colour.
  A floor's row of four rooms is ONE mesh built sixteen ways (which of its rooms show): the cart picks the face and
  colour streams. A room shows once he has been in it, or when he holds its floor's MAP (one a floor, `house.py`:
  in a dead end of that floor where there is one, the paper-coloured item). UP / DOWN light a floor (his own at
  first); a red key-shape turns over his room.
- Layout, colours, sizes, the map's angle: MINE, placeholders.
- **Observed** (law, the folded house, `swarm/horror/hr_pause.py`, `pause_law.png`): the names up in 10 frames;
  ITEMS: the handgun and two keys in their slots, the cursor, the name plate, examine; MAP: 16 row objects, the lit
  floor stepped up; START back to play. Worst frame 15,667 of 65,536 instructions.
  The solves with it in: the folded house 128 doors, worst frame 23,725; the 201-room house 170 doors, worst
  39,481 (its DMEM: 2,613 words free -- the map's tables are carried even where there is no map).
- **Not verified**: silicon; the Pocket.

## Next (in his order where he gave one)

1. ~~The rooms from the generated city~~ (the house, above).
2. ~~Several cameras a room~~ (the house, above).
3. ~~The map screen (and the keys he holds on it)~~ (the pause, above).
4. TND's enemies, slow and persistent.
5. Items and keys picked up; a door that asks for one.

## The sector house, and full traversability (2026-12-20)

His words: "is the house room based on the sectors we have in TND?" -- "yes thats right and make sure the camera
positions allows for full traversability while keeping the cinematic angles". Asked: "Sector = wing", "Flat first".

- `house.generate_sectors()` (`HORROR_ROOMS=sectors` -> `horror-sectors.zol`, `build/horror/horror-sectors-rooms.bin`):
  `games/tnd/citysectors.py`'s city at 15 x 15, seed 1 -- 213 rooms (a node a room, a courtyard a great hall) in 21
  wings; a wing's theme picks its floor, wall and lamp (`THEME_LOOK`, MINE). Six locks between wings ask for a COMBO
  of key counts (one is the shortcut); nine keys, three of each kind, where citysectors put them. No map tab yet (it
  was per floor; a wing map is to come).
- The cart counts keys (`hc`: red | green << 2 | yellow << 4) and takes each key once (`got[]`); a door's lock is a
  combo (a kind's old lock is a combo of one), so the fold and the 201-room house play as before.
- Cameras (`HORROR_COVER`, default `grow`; `split` and `0` the earlier ways): Terminal Limit's shots -- along the
  route, its reverse shot, toward each door, near and far -- mark where they see him WHOLE (feet and head in the
  frame, chest not hidden), with the 0.3 m the cart holds a shot past its zone; zones are grown from the spot fewest
  shots see. Proved by `house.coverage()`: every spot (25 cm grid) in every zone seen by its shot, every spot in a zone.
  Pillars now stand against a wall and furniture leaves no gap he can only just squeeze into: a free pillar alone tripled
  the shots a room needed.
- Measured: the house staged before had 34% of spot checks where his shot did not show all of him.

## Verticality (2026-12-20/21)

His words: "staircases that can we walked up, or ladders or elevators but not just a replacement of doors. also we
could use the 2d to 3d fold somehow, any ideas?" -- shown stairwells from the fold's stacks, elevator rooms, ladders,
atriums, drops, floors with character and the sector house on floors: "do all these". `vertical.py`; `HORROR_VERT=0`
brings back the fold of doors painted as stairs.

- TALL ROOMS: two or more cells the fold stacks and joins by stairs or a ladder are one room, a cell a LEVEL (3.2 m
  apart): galleries round the walls (2 m) over an open void, railings, open staircases through the void (walked: his
  height is the stair's slope), ladders at the void's edge (A at the foot or head, UP / DOWN). Three or four stacked:
  an atrium. Doors open on their level; cameras belong to a level.
- THE WALK CODE (in the light map's low 17 bits): which levels a cell is, and whether it is on a staircase. He steps
  only onto his level, never more than 0.45 m up or down, never with a foot in the air beside a staircase; past half
  a stair's rise he is on its upper level (where he fits). vertical.py mirrors the cart exactly for the proofs.
- ELEVATOR CARS (4 m freight cars): cells joined by an elevator keep their rooms; a car serves them, a door into it on
  each floor. In it: A at the panel, UP / DOWN choose the floor, A rides (64 frames a floor), a counter B 1 2 3 over the
  doors; only the door of the floor it stands at opens.
- DROPS: three broken floors between stacked rooms not otherwise joined, one way down, never round a lock; he sinks
  through, then the black, and lands where the ceiling above is broken too.
- FLOORS WITH CHARACTER: basement stone and cold, ground tile and plaster, 2 tile and metal, top wood and paper; danger
  +3 in the basement, +1 on the ground floor.
- The pause's map draws each room's cells (a tall room's by level), elevator columns between a car's floors.
- Proved: house.coverage() 105,774 spots at 25 cm, 0 unseen (12.5 cm: 1 of 422,488 partly out of frame); 299 shots for
  52 rooms. Played with the pad (hr_vert.py): every lock refuses without its key, every tall room crossed between
  levels, all five cars ridden; drops (hr_drops.py) land where they should.
- Paintings are cached in build/horror/paintcache by what the room and camera are.
- THE SECTOR HOUSE ON FLOORS (`HORROR_SECTOR_FLOORS`, default on): a wing's floor by its theme (industrial and
  laboratory the basement; urban, civic, harbour the ground; arcade and medical above -- MINE). Where two wings meet
  across floors the lower room grows galleries and a staircase (a ladder from a dead end) up to the door into the
  upper wing; into the deep rooms an elevator car rides between them. Each room stays a room, so a sector's
  combination lock stays a door. Seed 1: 216 rooms on three floors (62 / 108 / 43), 4 tall rooms, 3 cars; coverage
  258,189 spots at 25 cm, 0 unseen; played by pad (hr_vert.py): all 216 rooms reached, nine keys counted, every tall
  room crossed between levels, every car ridden; worst frame 45,124.

## Tall rooms seen right: the ray-traced painter, the cut-away, the shaft shots (2026-12-21, switches, off)

He played the folded house from the library core and said "i think the folded had a corruption", then "the one
thing that does look cool is that it looks like we are in some sort of vertical corridor"; shown the choices, "do
both" (cut away what stands before the lens, and shots up and down the shaft).

- **Found:** the corruption was the PAINTER. `paint.law_pass` draws a backdrop through the machine's geometry pass in
  1 m tiles, and the machine drops a face with a corner nearer than ZNEAR whole. Tall-room shots stand near galleries
  and walls: against a ray trace of the same pieces, a median 10% of a tall-room picture was the wrong piece (worst
  71%); flat rooms 0% (`swarm/horror/shaft/raysurvey.py`).
- **HORROR_TRACE=1** (`raytrace.py`): rooms that are not flat are painted by ray, exactly; the depth kept is the
  machine's (512 a unit), agreeing with the law's to a median 3-8 counts where both see the same piece.
- **HORROR_CUTAWAY=1** (`vertical.cutaway`): per shot, struct within 2.5 m of the lens and 0.5 m nearer than the
  nearest of him is not drawn (still casts its shadow, still in his way); anything under a spot of the zone stays.
- **HORROR_SHAFT=1** (`house._shaft_shots`): on each ladder and each half of a staircase, the steepest shot from the
  void (up from the foot, down from the top) that the proof's own test passes over its zone; the cart's camera word
  bit 12 makes its zone win (`zone_camera`). Folded house: 17 of 27 kept (all 7 ladders, the 10 upper halves; no
  lower half has a shot that sees him whole), and the proof holds, 0 of 106,701 spots unseen.
- Off, each is the cart it was, word for word (the cart's code for SHAFT is stripped; the paint cache's keys are
  unchanged). The paint cache keys a traced or cut picture apart from the machine-painted one.
