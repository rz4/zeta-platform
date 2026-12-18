# The body budget: a Zeta-n hypothesis for enemies

Written 2026-12-15 from the player's request: "look across the full stack and see how we can increase enemies and
manage the enemy resource budget better", after "theres a resource envelope for enemies, it should be able to be used
with any sort of sets of enemies that fit the envelope". It follows `docs/research/ZETA-N-HYPOTHESIS.md`: what is measured,
what is supposed, and what would say no, kept apart. Nothing here is built.

## Said

- 2026-12-11: "the set will spend a collective budget, the rival is essentially a single enemy using the full budget".
- 2026-12-15: "7 visible at time but the streets containing alot more"; "in the streets can we just have pawns and
  can we have just alot more"; "a resource envelope ... used with any sort of sets of enemies that fit the envelope".

## What binds a body today (measured)

**The silicon is full** (core 0.123.0, seed 19, `build/core-123`): 18,037 of 18,480 ALMs, 305 of 308 M10K,
65 of 66 DSP blocks, 224 of 224 pins. Every machine change below is a trade, never an addition. Data memory is
on-chip (64 M10K, 16,384 words); the program lives in SRAM behind a cache.

**One body, standing, by the silicon's own stage counters** (`swarm/pool/placed1.json`, `games/tnd/measure/
pool_placed.py`, Crucible, simulated silicon; clocks added to the empty room's 487,080 of the frame's 864,000):

| body | faces | at 8 units: whole frame | sequencer | idle | pixels (walk) | program |
|---|---|---|---|---|---|---|
| pawn | 150 | +29,385 (3.4%) | +8,717 | +4,650 | +4,501 | 2,520 instructions |
| common | 252 | +35,771 (4.1%) | +13,676 | +8,368 | +5,531 | 2,614 |
| elite | 369 | +42,147 (4.9%) | +19,330 | +13,280 | +6,274 | 2,612 |

Read: the sequencer runs about 52-58 clocks a face and the idle (the stage waiting, which grows with the mesh)
another 31-36; pixels move with distance (a pawn at 2 units is 8,732, at 8 is 4,501). A body's thinking is ~2,500
instructions whatever its size -- about 3,300 clocks, a tenth of its price. **The body is priced by its faces.**

**The stores** (city22, `zeta/spec.py`, the build's logs):

| store | capacity | a body takes | free now |
|---|---|---|---|
| frame clocks | 864,000 | 29-42k standing (above) | busy palace frames already 93-101% (memory: palace frame budget) |
| VM instructions | 65,536 a frame (a law, ~14% of the frame if all burned) | ~2,500 | city's worst play frame 37-40k |
| data memory | 16,384 words | a 13-word record + ~40 one-word tables: ~55 | 0 (11,107 placed in the main region, the tail 0, borrowed 0/13) |
| program | 32,768 a page | slot-shaped code is small: the brain (`yardai`, 1,683 words) is ONE routine called per body | city page 25 words |
| cart-mesh store | 2,048 vertices, 4,096 faces a frame | a pose's mesh | shared with him and the town |
| object list | 96 (the game's long list; the law allows 511) | 1-3 | -- |
| cartridge memory | 4,063,248 words | a size's whole pose bank (pawn 81,696; elite 226,800; the double's 269,928 is the elite's body again) | 10,269 |

**The slot model.** Seven slots, each one size for ever at build time (elite, common, four pawns, the double). A
street gang of pawns can show four; a fight cannot choose its mix.

## What that says (supposed, from the measurements)

1. In the streets the frame binds first, and within the frame it is **faces through the sequencer**, not thinking.
   Twenty pawns at full mesh would be ~590k clocks -- the frame, before the town.
2. Data memory binds second: 55 words a body and none free.
3. The program is not the wall for more bodies: the per-body code is already one routine over a record.
4. The VM's ceiling is not the wall either: 2,500 instructions a body is 4% of it.

So "more enemies" is mostly "cheaper bodies to draw" and "smaller bodies to keep", and "any set in the envelope"
is mostly "a slot's size from a table and a ledger that spends the frame".

## The hypothesis

**Enemies are a window over a larger crowd.** As everywhere else in Zeta (`zeta-sdk/docs/WINDOW-LAW.md`, the sibling tree: a bounded window
over a deterministic space), the bodies the frame pays for in full are a few; the crowd behind them costs only what
it is: a record, a rate, a picture.

### H1. Bodies come in grades of cost, and the ledger spends them (cart)
- **The ledger**: a roster spends ONE envelope -- frame clocks by faces and distance (the table above), records,
  objects, vertices -- as `games/tnd/kinds.py`'s `spend()` already prices at build. At run time: a fight, a gang or a
  rival asks for bodies; the ledger says yes while the envelope holds. "A rival is one body with the whole budget"
  and "a street of pawns" are the same call with different kinds.
- **A slot's size from a table** (LADDER: "a slot is a kind's by a table, not by the build"; `TND_ROOM6`, built and
  proven identical on his tapes, is its first half). Test: a cart where a floor's roster sets the seven slots; the
  Forge's rosters reproduce today's game bit for bit.

### H2. A crowd body is a hot record; its cold state lives in far memory (cart, the mover)
- A full fighter's ~55 words split into **hot** (place, heading, pose and frame, state, health: ~6-8 words, read
  every frame by drawing and hits) and **cold** (its brain's timers and memories, ~45), the cold part in far memory
  (16 M words, almost all free) and brought in by the mover when the body thinks.
- A crowd body has only hot words and a law that is a field, not a brain: it walks the street's flow toward him
  (the city's streets already point), closes, strikes on a beat.
- Test: data memory per crowd body falls to ~8 words; 20 crowd bodies fit in what four fighters' tables take.

### H3. Thinking at a rate (cart, the VM)
- `exp/scale-order` measured staggered rates: 16x the movers for 1.46x the worst frame. A waiting body already thinks
  on its own frame of eight. A crowd body far from him thinks every 8-16 frames, staggered.
- Test: crowd thinking ~300 instructions a body a frame, measured by the worst frame, not the mean.

### H4. Faces by distance and role (cart)
- A body's price is its faces. Pawns have far forms (`FAR_FILE`); a crowd body beyond a few units is drawn by its far
  form only; the measurement says a 40-face body is roughly a quarter of a 150-face one's sequencer and idle.
- Test: price a far-form pawn with `pool_placed.py`; predicted ~9-11k clocks against 29k.

### H5. One pose, many bodies (the law: an amendment candidate)
- The idle term (31-36 clocks a face) is the stage waiting for a mesh's words. Bodies of a crowd share a few poses
  (a gang moves in step, offset by phase). **Instancing**: an object that names the same cart mesh as one already
  brought this frame reuses its words (no fetch, no new count in the store). Predicted: the idle term and the vertex
  store stop growing with the crowd; the sequencer and the pixels do not change.
- Cost: a tag compare in `zmesh` against the last few descriptors; the chip has ~440 ALMs. Needs a witness cart that
  fails with it off, `zeta cross`, and a fit.
- Prove first that the idle IS the fetch (the counters name the stage; they do not name why it waits).

### H6. Pictures for the farthest (the law: a candidate, dearer)
- A plate costs ~2.7 clocks a pixel (memory: palace frame budget). A far pawn 10 x 20 pixels is ~540 clocks as a
  picture against ~9k as a far mesh. A crowd at the end of the street as plates from a pose atlas in far memory.
- Blocks: `spec.PLATE_MAX` is 4. More plates is logic the chip does not have; it would be bought from something
  else. Proposed only after H2-H4 show the far crowd is what binds.

### H7. The sequencer's own cost (the machine, the frontier)
- 52-58 clocks a face is the frame's biggest per-body term and the town's too. Whether the per-face work can be
  reshaped (the vertex cache's hit rate, the setup's width) is a frontier question with its own profiling
  (`profile per band before modelling`), not this document's; it would lift every body and the city at once.

## E1, measured: the street's envelope (2026-12-15, CI runs 49666198200 and 49668153138)

`games/tnd/measure/street_envelope.py` on the box city's cart (city22's switches; `.github/workflows/bodies.yml`):
he stands in a straight street, bodies STOOD before him, simulated silicon by stage. Two streets, the city's edge
(node 63,59) and its middle (29,30); they agree within a percent.

| scene (the middle's street) | frame | over nobody | faces | instructions |
|---|---|---|---|---|
| nobody | 377,606 (43.7%) | -- | 1,132 | 19,010 |
| 1 pawn at 3 / 6 / 10 | 45.1 / 44.9 / 44.8% | +12,444 / +9,913 / +9,199 | +176 | +2,450 |
| 2 pawns at 6 | 46.0% | +20,144 | +352 | +4,928 |
| 4 pawns at 3 / 6 / 10 | 49.6 / 48.6 / 48.4% | +51,088 / +42,603 / +40,824 | +704 | +10,160 |
| all seven at 6 | 52.6% | +76,830 | +1,244 | +18,790 |

**What it changed.** A pawn of today's rows costs ~10k clocks (1.2% of the frame) and ~2,450 instructions (3.7% of the
VM's 65,536). The empty street leaves ~490k clocks and ~46.5k instructions. So in the streets **the instructions bind
first** (about 19 pawns thinking every frame), the clocks second (about 40-50), and data memory now (none free). The
supposition above that faces bind first held for the Crucible's older bodies (29k a pawn there), not for these.
Consequences: H3 (thinking at a rate) moves to the front; H2 (hot records) is still the data-memory wall; H5-H6 wait.
Not yet measured: bodies FIGHTING (strikes, hits, sparks, the gang's arrivals), which cost more than standing.

**Where a pawn's instructions go** (law, the middle's street, four pawns at 6 less nobody, 16 frames, by the city
page's labels; `swarm/tlimit/e1_prof.py`): +10,157 a frame --

| routine | instructions | a pawn | what it is |
|---|---|---|---|
| `sine` | 3,420 | ~855 | the quarter-wave sine, called |
| `yardai` | 1,636 | ~409 | the brain |
| `bg` | 1,601 | ~400 | BRG: the bearing to him, by bisection -- "there is no atan2 (or divide) on this machine": ~10 steps, two sines each |
| `dlabr`, `labenemyr` | 773 | ~193 | listing the body to draw |
| `perc`, `percup` | 544 | ~136 | what it perceives |
| the rest | ~2,180 | ~545 | shadow, collision, floor, vis, lean, ... |

**Half a body's instructions are finding an angle.** The brain is a sixth. So thinking at a rate (H3) touches less
than it seemed; the angle is the term.

### H8. An angle is one step (the law: a candidate; or the cart)
- **The law**: a VM instruction for the quarter-wave sine (the same table, the same answer to the bit) and, dearer,
  for the bearing (an octant and a small table -- the silicon's own `SIN_Q14` is the GPU's already). With the same
  values, every tape replays the same; a body's instructions fall by about half. Needs a witness, the cross, a fit
  (the chip has ~440 ALMs).
- **The cart, exact**: the bisection's sines inlined and its steps' constants folded -- the same values, fewer
  instructions; smaller gain, no machine change.
- **The cart, approximate**: an octant and a reciprocal table -- the cheapest, but a facing may differ by a unit in
  1,024 from today's: not bit-identical, so every tape's proof starts again.

## H8, built: `sinq` (build 124, 2026-12-15; zeta-platform `exp/sinq-124`)

**Observed.**
- The law (spec, vm), the VM's Verilog (a `loadi` whose address is the table plus the folded index, its word negated
  in the lower half-turn), `carts/witness/sinq.zol` (5,120 angles against the routine), `tests/test_sinq.py`: CI run
  49677805244 green -- the law's tests, the witness, `zeta cross sinq` and `zeta cross isa3` bit-exact.
- The game: `TND_SINQ=1` puts `sinq QSIN` where `sin_of` called the routine (a word for a word; the program 25 words
  shorter). His tape 20261215-165141 on the city cart with and without it: 13,295 frames, every named cell the same
  but the generator's stamp (`zeta same`, the routine's two scratch cells skipped).
- The street (law, the middle's street, the same scenes as E1):

| scene | instructions before | with `sinq` |
|---|---|---|
| nobody | 19,010 | 18,601 |
| a pawn | +2,450 | +1,550 |
| 4 pawns at 6 | +10,160 | +6,580 |
| all seven at 6 | +18,790 | +12,531 |

- What a pawn's ~1,640 are now (four pawns less nobody, by label): `yardai` 409, `bg` (the bisection's own body) 400,
  listing 193, perception 136, floor 51, the rest. The sine has left the profile: it is no longer a call.

**Supposed.** The VM's ceiling now admits about (65,536 - 18,600) / 1,550 = **30 pawns standing**; the clocks about
40-50 (E1: ~10k a pawn, faces, unchanged by `sinq` but for ~1k of the VM's own); data memory none. So the walls
in the street are, in order: **the slots (7, four of them pawns), data memory (0 free), then the clocks**. Bodies
FIGHTING are not yet measured.

- **The fit** (CI run 49673378905, four corners): 18,215 of 18,480 ALMs (+178 over core 123's 18,037), 305 of 308
  M10K, 65 of 66 DSP; every corner positive, the thinnest the slow corner at 85C, setup +0.049 ns.

**Not yet.** The card: core 124 and a `TND_SINQ=1` cart (a core-123 machine traps at the first `sinq`).

## Six pawns in a street (2026-12-15; the player: "yes see how many pawns you can fit in game", then "a then b")

**Observed.** What stops a seventh pawn is not the frame: it is the slots (seven, each a size at build), data memory
(0 free), and the **city's program page: 50 words free** (with `sinq`; 25 without). A city-only fight page (the same
body cut knowing no title film is playing, `ZETA_PAGETRY` city-fight) would leave 536 -- but a page is 32,768 words of
cartridge memory and 16,772 are spare (10,269 free and the pages' unused ends); the cart cannot write its cartridge
memory, so no page comes from far memory. His tape 20261215-165141 on the city page: 21,245 of 32,718 words ran in its
8,448 city frames; what did not is rare play (hangs, flips, deaths, the Tyrant, J), not dead.

- **(a) `TND_GANG6=1`, city23**: the gang fills slots 0-5; in the streets slots 0 and 1 (the elite's, the common's)
  keep their far form -- the pawn's body in their own clips -- however near. They fight as their size. 13 words on the
  city's page.
- **(b) `TND_GANG6=2`, city24**: and they fight as pawns: from a gang's first body until the next floor begins
  (a courtyard's, a run's) their cells of `row_size_row`, `row_full_hp`, `yard_whole`, `lab_invmass` are the pawn's
  (put back at the floor's start: one compare on the Forge's floors, no store). `harder_ways` is borrowed (the pause
  puts it back from the cart), so they still WAIT as their own size. Room: the streets' two per-body passes, seven
  copies each, as one loop over the records -- the city's page is 32,702 (66 free; city22's was 32,743).
- On the law (`swarm/citycov/gang6.py`, `fight_box2.py`): six stand at once, ~32-33k instructions a frame against
  ~28k with four; slots 0 and 1 with the pawn's row (8869), health 3, weight; courtyard 23's fight (floor 16) the same
  bodies in the same places as city21's, the elite and the common back (rows 8883, 8876; the elite's health 34).

**Supposed.** Beyond six in a street wants the crowd tier (H2), and that wants a page's room and data memory; the
fourth page wants ~16k words of cartridge memory found (the tutorial's scripts, 10,582, to the card, is the first).

## H9. Horizons: a crowd that is always coming (2026-12-16; the player, of a note on Timewave Zero and Zeta: "do all this")

**Said.** The note's synthesis: "computational work follows change rather than elapsed time" -- an entity kept as
E = (S0, t0, F, t_next), its state, its time, its law and the next instant it must be materialized; "zero unnecessary
computation"; tested on predictable systems, sparse events and dense combat, by exact agreement with a reference.
His own scale order (2026-11-23, S_k = 64^k, `exp/scale-order`) is the same ladder.

**What it fits (from the measures above and `docs/research/ZETA-N-INSPECTION.md`).** The full stores are data memory (0 free),
the frame's instructions (97% at his worst) and the program pages; the empty one is the far memory (16 M words). A
horizon record lives in the far memory and costs nothing until its frame. What it does not fit: measuring novelty
(N(t) = d(S_t, S_t-1) costs what it would save -- on this machine the law DECLARES the horizon); and dense combat
(seven bodies at him have the horizon "now": horizons raise the persistent count, not the frame's ceiling).

**The design (supposed; to be built and measured).**
- **A gang is a record** in the far memory, one a sector: its node, the node it heads for, its count, the frame it
  set out (t0), its law, and t_next -- the frame its path along the city's tree brings it to his fog line (a path on a
  tree is a function of time: no frame of its walk need be computed).
- **The due wheel**: each frame the mover brings in the wheel's slot for this frame (the records due now); a record
  whose t_next is past is materialized -- its bodies into the six slots, out of the fog -- or, if he has moved,
  its path and t_next recomputed from where it is (S0 at t0 by its law). Nothing else of the crowd is touched.
- **Exact by construction**: a record's place at frame t is F(S0, t - t0); the same record stepped a frame at a time
  must agree with it, cell for cell (`zeta same` against a stepped build).
- **The fog swarm becomes "they were always coming"**: a gang he fled keeps walking toward him and arrives when its
  horizon says, not when a slot frees.

**Measures.** Persistent bodies the city holds; the worst frame (the wheel's work a frame bounded); far-memory traffic
a frame; data memory (the wheel's cells: a handful); agreement with the stepped reference; on his hands, whether the
city feels peopled. **What would say no**: if materializing a gang costs a frame spike that breaks the ceiling, or if
the far memory's latency (a frame) makes arrivals visible as pops.

## The experiments, cheapest decisive first

1. **E1, the envelope in the street** (law + simulated silicon, no build change): the city with 0, 2, 4, 7 bodies
   standing and fighting at 2-12 units; the worst frame. Says how many full pawns a street affords today.
2. **E2, a far-form crowd pawn priced** (`pool_placed.py` with a far form): tests H4.
3. **E3, the crowd tier** (cart only, behind a switch): hot records, field law, staggered thinking, far forms;
   gangs from it. Tests H2-H4 together on his hands.
4. **E4, slots by table + the run-time ledger** (cart): tests H1; the Forge proven identical first.
5. **E5, instancing** (law amendment): only if E1-E3 show the idle term binding; witness, cross, fit.
6. **E6, plates for the far crowd**: only if E5 is not enough and logic can be bought.

## What would say no

- If E1 shows the street's frame already full with four pawns, the crowd must be pictures (H6) or not at all.
- If the idle term is not the fetch, H5 buys nothing.
- If a crowd body's field law feels like scenery to him -- the governing question is TND-KINETIC's ("a new way to
  express himself physically") -- the count is not worth having.
