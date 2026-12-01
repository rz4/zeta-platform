# Zeta and the palace: the working list of proposed changes

Started 2026-11-27 from the density study (`README.md` beside this file holds the measurements).
NOTHING HERE IS DECIDED OR BUILT. An entry moves only when the player says so; what he turns down is kept,
with his reason. Evidence is marked: **measured** (the silicon's meter or the law, on his session),
**mock** (a picture from a copy of the law), **supposed** (reasoned, not run).

Room on the chip as of the ISA-2 fit: 286 of 18,480 ALMs free, 9 of 308 block RAMs, 6 of 66 DSP blocks,
worst setup slack +0.706 ns. Every machine entry below is UNFITTED: by the repo's rule a capability is
claimed when it is witnessed, crossed and fitted at four corners, and not before.

## A. The frame's time (the palace's busy frames run 93-101% of the frame; the gate is 90%)

| id | change | kind | gives | evidence | status |
|---|---|---|---|---|---|
| A1 | Do not list town pieces the fog or nearer walls hide | game | up to 17-33 points of the frame; the picture identical | measured as an upper bound on 3 frames (removed knowing the picture); the rule the game can evaluate itself is not built | proposed |
| A2 | LOD_FLAT = 1: the town's lit faces drawn flat (they are one level a face already) | game, one cell | 0.2-0.9 points; the picture identical | measured on 3 frames | proposed |
| A4 | The vertex cache 2,048 -> 3,832 (the block RAM it stands in is already 4,096 deep) | machine, three constants; NOT law (no cart changes meaning) | 0 to 12.9 points (the busiest frame 82.9 -> 70.0%); the glass identical to the bit | measured on a scratch copy of the silicon, 3 frames; not fitted | proposed: the cheapest machine change on this list |
| A3 | A clear-colour cell, so the clear can be the fog's colour and the sky's triangle goes | machine, small; law | 3.7 points in every fogged scene | measured (the triangle's cost); logic supposed | proposed |

Note: in a dense frame the walker stands idle a third of the picture waiting on the sequencer. Faces and
vertices bind the palace, not pixels. A1 removes both (the pieces that can go carried 949 faces and 1,119
vertices in frame 16,212, where the frame's vertices were 2,558 against a cache of 2,048).

## B. Density (bodies on the board)

| id | change | kind | gives | evidence | status |
|---|---|---|---|---|---|
| B1 | The full body for whoever is fighting; the 150-face body for whoever waits or lies | game | a fighting elite, common or Tyrant at full detail ~93-100% of the time (today 31%), the same faces at the median | measured estimate (bodies replayed where they stood) | proposed; his eye judges it |
| B2 | The face store doubled (2,048 -> 4,096) | machine | all seven always at their own bodies, or his own 737 faces for the Tyrant, or about four more pawns | block RAM counted: 8 of the 9 free; logic and timing supposed | proposed; wants A1's time first |
| B3 | Block RAM found elsewhere: texture pages 20 -> 16 (about 9 blocks; TND uses no page), the wave tables | machine; law | room for B2 AND something else (C5) | counted from the spec's arithmetic; the wave tables' saving was noted, not traced | idea |

## C. Light and colour

| id | change | kind | gives | evidence | status |
|---|---|---|---|---|---|
| C1 | An ordered pattern over the bits the fog's blend drops | machine, small; law | the fog's bands become a fine grain; 84 -> 139 colours on the glass | mock (`dither.py`); logic supposed (three small adders) | proposed; it is a LOOK, his eye decides |
| C2 | An object tint that can brighten, not only darken | machine, small; law | a body lit by a muzzle flash, a lantern, the white light; a hit flash that is white; the tell cast without cutting blue | read in the game's code (three places work round it); not mocked; logic supposed | proposed |
| C3 | Bodies lit from the WORLD, not from themselves: colours baked for eight headings | game; the cart grows | a body's light side stays toward the light as it turns | supposed; cart growth not measured | idea; changes how every body looks |
| C4 | The colour's step kept finer (CFP 8 -> 12 or more), so light may run corner to corner | machine; a new generation of the law | smooth light on the town without P24's patches | mock (`smooth.py`): in the hall the gain is slight | proposed, low |
| C5 | A normal a face in the cart mesh's store; the machine lights bodies | machine | what C3 gives, and light that moves (a flash from one side) | supposed: 3 block RAMs, one multiply a face at the load | idea |

Known and free today: light across a face, fog, tint and blending cost no time over a flat face (measured).

## D. Textures

Today's law: 20 pages of 32x32, point-sampled, perspective-correct; u, v clamp (no repeat); no transparent
texel; DMEM meshes only (never a body); 6 clocks a pixel at a level a span, 11 at a level a pixel (measured).

| id | change | kind | gives | evidence | status |
|---|---|---|---|---|---|
| D1 | REPEAT: a page tiled across a face | machine; law | the precondition for any textured wall or floor | read in the law; logic supposed | proposed if D3 is wanted |
| D2a | THE CROWN AT ANCHORS: u, v recovered exactly every 16th pixel of a row, straight steps between (replaces the affine idea: it keeps perspective) | machine; law | a textured pixel at 1 clock + 15 a row, not 6: the palace's WHOLE town textured for +7.5-8.2 points (today +88-103) | mock and beat count (`texspan.py`, `texcost.py`; the count matches the meter to 1% for today's sampler); 0-6% of textured pixels take a neighbouring texel; NOT WRITTEN, logic and fit unknown | proposed: this is what would close the texture gap |
| D2b | An early depth reject for textured pixels (a hidden one pays six clocks today) | machine; NOT law | hidden textured pixels at 1-2 clocks; folded into D2a if that is built | read in zgpu.v; saving not measured | idea |
| D3 | The palace's floor paved (one page, repeated) | game, after D1 | bodies stand ON something; depth and speed read from the floor | mock (`texmock.py`). Cost: 23-29 points at today's 6 clocks counting only what shows; with D2a the whole town is +8 | proposed; needs D1, and D2a or A1's time |
| D4 | The walls in brick | game, after D1 | little in the palace: the fog has all but the near walls | mock; affordable only with D2a | low |
| D5 | A floor grid as thin flat faces (no texture) | game, today | some of D3's grounding at a flat pixel's price | not mocked; thin far lines will shimmer | idea |

## E. Plates

| id | change | kind | gives | evidence | status |
|---|---|---|---|---|---|
| E1 | Plates placed anywhere, depth-tested, for things that are not active (the player's idea) | machine; law | spares the face store, not the clock (about 2.7 clocks a pixel: a pawn-sized plate costs about a pawn's mesh) | measured (the plate's pace); the placed path does not exist | proposed: mock in the law before any silicon; a moving lens is the catch |

## F. Looked at and not recommended (kept, with the reason)

- A sky plate in the palace: +11.4 points, and in the plaza only slivers of it show.
- Bodies listed before the town (for the vertex cache): no gain (+0.6 points).
- A body as a textured card (needs a transparent texel): a 32x32 page over a body 115 pixels tall is coarse,
  and at 6 clocks a pixel it costs more time than the 150-face body it would replace.
- Textures at a level a pixel on anything large: a whole glass is 117% of a frame.

## G. A reorganization (he asked 2026-11-27: "a substantial zeta architecture reorganization, deterritorialization and reterritorialization, to push on the fronts that are not possible yet")

The finding it rests on (README, "the territory"): the chip is full by COUNT and not by USE. A third of the
block RAM's bits are padding; 53 blocks are texture pages TND never reads; the 64 MB SDRAM is switched off;
the sound spends logic to do sixteen voices in one clock when it has a thousand; program and picture take
turns. The machine is divided by FEATURE (a texture estate, a mesh estate, a vertex estate); a cart that does
not use an estate cannot give it to one it starves.

| id | change | kind | gives | evidence | status |
|---|---|---|---|---|---|
| G0a | RECLAIM, no law change: A4 (the vertex cache) | machine | up to 13 points | measured, unfitted | proposed |
| G0b | ...the wave tables in 4 blocks, not 16; the sound's voices taken in turn, not abreast | machine | 12 blocks; logic (the sound is 1,551 ALMs) | counted; the logic is supposed | idea |
| G0c | ...the RAM shapes: the planes, DMEM, the pages packed to their bits | machine | up to ~45 blocks more, against slower reads | counted; timing is the risk (slack +0.706 ns) | idea |
| G0d | ...a vertex in a few clocks, not 50: the projection's divide by a reciprocal and a correcting step, EXACT | machine | about 10 points in a dense frame (2,558 vertices) | supposed from the measured 50 clocks; DSP blocks are 60 of 66 | idea |
| G1 | ONE STORE, DIVIDED BY THE CART: pages, mesh store, vertex cache become one field; a cart's header says how much is texels, faces, corners, normals | machine; a new generation of the law | TND: about four times the faces, and a normal a face; a textured game: the pages | counted (588 kbit today in pages + mesh store); unwritten | proposed for discussion |
| G2 | IMAGES FROM THE BIG MEMORY: texels, plates and cards read from the SDRAM -- any size, repeating, one colour clear -- by one sampler | machine; law | tiling, cutout, sprites, placed plates (E1), textures without the 53 blocks. A card of one depth is 16 bits a pixel: a still body as an image could cost about a flat pixel each | supposed throughout: no SDRAM controller exists here; its logic must be found first (G0b) | proposed for discussion |
| G3 | PROGRAM AND PICTURE AT ONCE: the picture drawn from lists latched at the frame's start while the program writes the next | machine; law (timing of what the program may read) | the program's 11-15 points | measured (its cost); the latch is unwritten | idea |

What a reorganization must respect (his own rules): ALM is the scarce thing, so logic is freed before any is
added; the law stays expressible (a division fixed by the cart at load is; a pool fought over at run time is
not); every stage is witnessed, crossed and fitted at four corners, and every cart re-proved.

## H. The processor (he asked 2026-11-27; the measurements are in COMPARISON.md)

An instruction costs one clock; the palace's program costs six, because its instruction cache (1,024 words)
misses about 2,400 times a frame at 43 clocks a miss. The game uses a third of the law's 65,536 instructions.

| id | change | kind | gives | evidence | status |
|---|---|---|---|---|---|
| H1 | The instruction cache 1,024 -> 4,096 words | machine, one constant; NOT law | 2.4-3.2 points; the glass identical | measured on a scratch copy, 3 frames; needs the 9 free block RAMs (which B2 also wants); not fitted | proposed |
| H1b | ...or 8,192 words | machine; NOT law | 5.0-5.9 points | measured the same way; needs 22 blocks, so G0b first | proposed after G0b |
| H2 | The SRAM read at one clock a half-word, not five (a miss about 10 clocks, not 43) | machine; NOT law | about 9-10 points: the program ~5 points, not 15 | counted from the misses; whether the SRAM answers that fast is a question for the Pocket's glass | proposed: the largest gain here, the least certain |
| H3 | The program laid out so a frame's path is contiguous, or longer cache lines | game tool / machine | fewer misses | not measured | idea |
| H4 | FUEL raised (65,536 -> 131,072 or more) once the time exists | law, one number | twice the instructions for 7.6 points of the frame | counted (one clock an instruction); the game does not need it today | idea |
| H5 | A far data space in the SDRAM | machine; law | megabytes of state where there are 64 KB | supposed; no SDRAM controller exists here | idea |

(G3, the program beside the picture, is the step that would lift the ceiling about eight times; it wants G1.)

## I. Reuse across the reorganization (he asked 2026-11-27: "part of the zeta hypothesis. in the reorganization can things be reused")

Read from the silicon, not built. The question for each proposal: which unit that EXISTS would carry it, and
what is left that is new. The house rule (the window law): a new engine is a smell; a front-end swap or a second
instance is the style. The cost rule (the closure note): an idle unit given new work pays; one unit shared
between two meanings at once costs muxes, and logic is the scarce thing.

**What exists and is already shared** (precedents, in the tree):
- ONE burst engine moves the cart's words: the two movers, AND the cart mesh's loader (`dma_mesh`: "burst into
  zmesh's store by the mover's own engine"), with the backdrop's pump and the overlay beside it on the same
  PSRAM reader (`cram_burst`, two instances).
- ONE divider in the sequencer serves the projection, the gradients and the clipper's crossing.
- ONE set of three accumulators carries colour, light, and u, v, w (46 bits each).
- ONE commit pipeline takes the edge walker's pixels and the backdrop's ("the rasteriser's second front-end").
- The identity plane serves the outline, the pick and VIS.

**What each proposal would ride on:**

| proposal | rides on (exists) | new |
|---|---|---|
| A1 skip hidden town pieces | VIS (the pixel counts the scanout already returns), the cart's own culling code | nothing in the machine |
| A4 vertex cache 3,832 | the cache's RAM as placed (4,096 deep) | three constants |
| H1 instruction cache | the cache as written (one index width) | block RAM |
| B2 / G1 one store | the cart mesh's loader and store: a DMEM mesh becomes one more source for the same loader | the store's partition by the cart; wider cursors |
| E1 placed plates, G2 sprites | the backdrop's pump into the commit pipeline (which already tests depth for faces) | a rectangle's window on the pump; an entry kind in the triangle queue; one clear colour |
| D2a the crown at anchors | the crown's ladder unchanged, the three accumulators stepped sixteen pixels at a time | two small steppers for u, v between anchors; control |
| D2b early reject | the depth plane's read, a beat sooner | control |
| D1 repeat (on chip) | the accumulators (already 46 bits) | three more bits through two multiplies |
| G2 texels from the SDRAM | the instruction cache's SHAPE (lines refilled from an outer memory; "a cache changes when, never what"), a second instance | the SDRAM's controller -- the one new engine on this list |
| H5 far data | the mover, with the SDRAM as its source; or the same cache shape, a third instance | (the same controller) |
| G0d a vertex in a few clocks | the crown's reciprocal (seed ROM, Newton step), idle whenever no textured pixel is in hand -- all of TND; fifteen pixels in sixteen under D2a | a second Newton step and a correcting compare for exactness; the operands' muxes (history: sharing multipliers has cost logic here) |
| G0b sound in turn | ONE voice's datapath visited sixteen times a sample (there are 1,080 clocks a sample) | per-voice state moved into a RAM |
| G3 program beside the picture | DMEM's second port (it is a true dual-port RAM already) | nothing, once G1 has the picture reading only its store |
| C1 pattern on the fog | the fog's own sum before its shift | three small adders |
| C2 brighter tint | the tint's multiplier | a shift and a clamp |
| C5 light on bodies | the lit path's level multiply (three multipliers the town's light uses, idle for cart meshes) | a normal a face in the store |
| B1, C3 | the processor, which uses a third of its instructions | nothing in the machine |

**Chains: one change paying for the next.**
1. A4 makes the cache hold every vertex of the store (3,832 > 2,048). Then the store's own copy of the
   vertices (model space, 10 block RAMs) is needed only to transform them once: transform them AS THEY STREAM
   IN and that copy need not be kept. Ten blocks back -- H1 wants 9, B2 wants 8. (Supposed: the loader and the
   transform are two phases today; merging them is unwritten.)
2. G0b (the sound in turn) gives 12 blocks and logic; the logic is what the SDRAM's controller needs (G2, H5).
3. D2a leaves the crown idle most of the time; G0d would use it.
4. G1 (the store loaded at one instant) is what lets G3 (the program beside the picture) be said in the law.
5. One controller for the SDRAM serves three things: texels of any size that repeat (D1 falls out of the
   address), plates and sprites (E1), far data (H5).

**Counted**: across the 32 entries of sections A-H, the machine entries need ONE new engine (the SDRAM's
controller); the rest are constants, reshapes, a second source for an existing mover, a second instance of an
existing shape, or a few adders. Five are the cart's alone and could be done today (A1, A2, B1, C3, D5).

**A correction this turned up**: docs/ZETA-N-HYPOTHESIS.md lists as a limit met "doubling the frame's vertex
cache wants about 17 M10K ... it does not fit". The fit report has the cache at 36 blocks for 2,312 x 72 -- two
bits a block, the 4,096-deep shape -- so 4,096 entries stand in the same 36. That limit was priced by bits, not
by the shape the tool gave it. To be confirmed by a fit before the document is changed.

## J. The design (he asked 2026-11-27: "design the new architecture based on all this discussion")

`docs/ZETA-1-DESIGN.md`: the proposals above arranged as one machine in five stages (0 reclaim, 1 one store,
2 beside, 3 anchors and repeat, 4 the outer field), with the law's changes, the block RAM by stage, the gates,
and six decisions that are his. Where it departs from the entries above: G1's pool divided by the cart is
replaced by one geometry store plus texture pages re-aimed each frame from the SDRAM; G2's texel cache is left
out (no pixel waits on an outer memory); light on bodies is applied at the load, so no normals are stored (C5
costs no block RAM); the store's model-space vertices give their ten blocks to a per-corner attribute, which
is what lets a body be shaded or textured. Not built. Uncommitted.

## An order that would work (mine; his to change)

0. A4 and H1 as ONE machine experiment (four constants; the suite, the cross, the fit): neither changes what a cart means. Together with H1b's size they took the busiest frame from 97.4% to 80.3% in simulation.
1. A1 and A2 on an experiment branch: game only, proven by replaying his tape with the picture identical.
2. B1: game only; he judges it on the Pocket.
3. C1 and C2 together as one small machine experiment (law, witness carts, cross, the four-corner fit).
4. D1 + D2 + D3 only if the paved floor in the mock is wanted; it is the largest machine change here.
