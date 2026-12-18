# A Zeta-n inspection: TEAR NOT DEMON's city, 2026-12-16

The player: "Can you run zeta hypothesis? do some deep inspection". `docs/research/ZETA-N-HYPOTHESIS.md`'s loop on the game
as it stands (city29: the definitive palace, the box city, TND_GANG6=2 PAUSEFIX YGSFIX LASTFIND CITYTWIGS=2 FOGSWARM),
core 0.123.0. Every number has its provenance; what is supposed is marked so. The stream table the hypothesis
document proposed (rate rows and area rows, never added together) is the first section.

## The ledger

**Area** (stores; each a capacity, what is used, what is left):

| store | capacity | used | left | provenance |
|---|---|---|---|---|
| ALMs | 18,480 | 18,037 | 443 | fit, core 123 (seed 19, `build/core-123`) |
| M10K | 308 | 305 | 3 | the same fit |
| DSP | 66 | 65 | 1 | the same fit |
| pins | 224 | 224 | 0 | the same fit |
| data memory | 16,384 | 11,107 placed + the regions | **0** | the build's own line (`tnd: ... 0 free`) |
| borrowed (constants) | front 910, end 134 | 910, 121 | 0, 13 | the build |
| cartridge memory | 4,063,248 | 4,052,978 | **10,270** | `ZETA_CRAMLOG`, city24's switches (city29's placements differ by its narrow pieces) |
| the Forge's program page | 32,768 | 32,354 | 414 | the build (city29) |
| the city's program page | 32,768 | 32,644 | 124 | the build (city29) |
| the pause's page | 16,384 reserved | 10,388 | 5,996 | the build |
| a city block's window | 444 | 444 | 0 | `ZETA_WINDOW` (the alleys' 48 words now the narrow kinds') |
| enemy slots | 7 | 7 | 0 | the cart |

**Cartridge memory, by use** (observed, the CRAM log): his poses 1,758,856; the enemies' poses 1,265,445; the song
586,560; **the HUD 282,879**; program pages 85,698; film and boot images 22,214; the city's blocks 18,184; the
tutorial's scripts 10,582; other 22,560.

**Rate** (a frame's work against its deadline; never added to the area rows):

| stream | ceiling | measured | provenance |
|---|---|---|---|
| frame clocks, a street, nobody | 864,000 | 44.8-47.2% | simulated silicon, CI run 49927443930 (city29) |
| frame clocks, seven pawns at 6 | 864,000 | 53.7-56.0% | the same run |
| a pawn, standing | -- | ~10k clocks, ~2,450 instructions | the same run (E1 rows) |
| instructions, his worst Forge frame | 65,536 | **63,733 (97%)** | law, his tape 20261216-000440 on city24, frame 46,582 |
| instructions, his 9-minute session's worst | 65,536 | 59,870 (91%) | law, tape 20261216-144700 on city25 |
| instructions, the Forge, median | 65,536 | 36,880 | law, 1,699 frames of floors 11-12 |
| a pause frame (map), courtyard | 65,536 | 31,202 | law (was 41,153 before PAUSEFIX) |

## What is wasted, broken or near its wall

1. **The instruction ceiling is the nearest wall in play** (observed). 30 of 1,699 frames on his Forge floors 11-12
   were over 58,000; the worst 63,733, 1,803 from the end. A frame that runs out stops where it is. By routine, the
   worst frames' average (law, `swarm/audit/worst.py`, the Forge's page listing):

   | routine | instructions | what |
   |---|---|---|
   | `labarena` | 7,607 | the room's wall test, called for every point asked of it |
   | `sine` | 6,219 | the quarter-wave routine `sinq` replaces |
   | `arcok` | 3,937 | the jump's arc walked through the room each frame for the landing mark, a wall test a step |
   | `copy` | 2,792 | a word a step, ~9 instructions a word |
   | `bg` | 2,657 | the bearing's bisection |
   | `yardai` | 2,424 | the brain |

   Supposed: `sinq` (build 124: witnessed, crossed, fitted, not on the card) takes ~5,500 off these frames; the arc
   walked at a rate, or only when the jump's inputs change, takes most of `arcok` and much of `labarena`.

2. **Name collisions in the generator** (observed; `swarm/audit/collisions2.txt`, an AST audit of every name given a
   cell twice outside an if's two arms). Two are the bug the pause audit found: `YGS` (fixed, YGSFIX) and **`YBR`**:
   P98's bowling meant its own `yard_bowl_rec` and uses the yard's bearing scratch -- harmless today (no call between
   its store and its use), a trap for the next edit, and one data word allocated and never used. The rest are
   if-arms, sequential reuse (`EVW`), or constants overridden.

3. **Data a session never reads** (observed, one tape: `zeta.measure.reads`, his 27-minute session on city29):
   13,848 of 16,384 words read; named runs never read 768 words. The largest: the archive's three demons' moves and
   keys (171 words; the palace marks them gone every frame), `film_runs` 272 of 275 (the title's film reads them, and
   this session did not watch it), `p_moves` 64 of 135, `p_fists` 24 of 99, the old HUD's strings (~70). Candidates
   only -- `dead data needs every tape`: the long tapes compared before any is cut.

4. **The HUD's 282,879 words of cartridge memory are a boot-time source** (observed in the code: the packed runs are
   unpacked by the boot into the far memory, `HP_FAR`, and the plates read only the far memory). The card already
   carries the song's 1.7M words. Supposed: the HUD's source from the card at boot frees ~158k-283k words of
   cartridge memory -- ten times the fourth program page's need, and the leaf rooms' meshes with it -- at the price of
   a longer boot and a card file.

5. **What the pause leaked** (observed, fixed in PAUSEFIX; `swarm/audit/pausediff.py`): the bodies' seen and the glass's
   answers changed behind 34-40 of 52 pauses; the map's list was written over by the world in courtyards.

## The next generation, cheapest decisive first

1. **Build 124 to the card** (the law's candidate, done but for his yes): `sinq` and a `TND_SINQ=1` cart. Every
   frame's sine falls to an instruction; the Forge's worst frames lose ~5,500 of their 63,733. Needs his approval to
   replace the core.
2. **The landing arc at a rate** (cart): walked again only when his pace, height or stance changes, or every Nth
   frame. Measure: the worst Forge frames' `arcok` + `labarena`.
3. **The HUD's source to the card** (cart + the card's boot): ~158k+ words of cartridge memory. Unblocks the fourth
   program page (rooms at the leaves, a crowd tier) without moving the tutorial.
4. **Dead data, proven on every long tape** (cart): the demons' 171 words first. Data memory is the wall under the
   crowd tier (H2) and under any new per-body state (violence with memory, enemies that learn him).
5. **`YBR`'s own cell** (cart, a line): the trap removed.

## What would say no

- If `sinq` on the card does not move his worst frames (the sine of the worst frames is the bearing's and the lens's,
  not only the bodies'), (1) buys less than supposed: measured on his tapes before he plays it.
- If the card's read at boot is too slow for the HUD (it was loaded in ~7 s from cartridge memory already), (3) costs
  his time at every boot: measure the card's rate first (`spec.SD_LATENCY`, the slot's size).
- If any of (4)'s words is read on another tape, it stays.

## Done (2026-12-16, the player: "start those now", "do all this")

| step | switch | measured (law) |
|---|---|---|
| the landing arc 32 steps a frame | `TND_ARCSPREAD` | his floor 11, 1,000 frames: worst 60,802 -> 55,895; over 58,000: 16 -> 0; the mark the same in 974 |
| the bowling's own cell | `TND_YBRFIX` | the trap removed; one allocated word used as named |
| `sinq` (core 124) | `TND_SINQ` | city30 -> city30s, the same stretch: worst 55,895 -> **46,968**, median 36,673 -> 33,573; the mark the same in 1,000 of 1,000 (the same game) |
| the HUD's packed runs 268..347 from the card | `TND_HUDCARD` | 41,363 words of CRAM freed; the HUD in the far memory the same word for word (1,425,408 words); the boot 41 frames longer (HUD done at 474, was 433) |
| the fourth page: the city's live play | `TND_FIGHTPAGE` | 32,209 words (559 left); boot to page 2 at 283, the title's film to page 1 at 481; gangs, pause, courtyard as before |

So his worst Forge frame, 63,733 at the start of the day, is ~47,000 with all three on (72% of the ceiling).

**A caution about the instrument** (`swarm/audit/worst30.py`: a state captured on one cart run with another cart's
page): it is valid only between carts whose CRAM layout is the same -- the state's pointers into the cartridge memory
(pose banks, descriptors) are the old cart's. city31 (HUDCARD and FIGHTPAGE move the CRAM) read 6,000 instructions
heavier from city24's state for that reason alone: the game diverged, not the cost. Measured instead on city30 and
city30s, which share city24's layout.

**Next**: the data memory's dead words proven on the long tapes (the 70-minute session's read under way), then the
horizon crowd (H9 in `docs/research/ZETA-N-BODIES.md`): its due-wheel needs a few words of data memory that last across
frames, which is what the demons' 171 would give.
