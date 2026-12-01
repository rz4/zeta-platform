# Zeta against the PlayStation and the Nintendo 64 (2026-11-27)

He asked how the reorganization (`PROPOSALS.md`, section G) would change Zeta's standing against the two
consoles whose cores share the Pocket, then: "keep a record of this and look into the texture coverage as
well as the processor. i think we are almost past the PS1 and N64".

Three kinds of number are kept apart here:
- **Zeta today** is measured in this study (`README.md`), on the simulated silicon and his 41-minute session.
- **Zeta after** is an estimate from those prices. Nothing in that column is built or fitted.
- **The consoles' figures are cited, not measured**, and their sources disagree; each has its source below.

## The table

| | PlayStation | Nintendo 64 | Zeta today | Zeta after (estimated) |
|---|---|---|---|---|
| Frame rate in 3D games | mostly 30, some 60 | mostly 20-30 | 60, every frame (the law) | the same |
| Triangles a second | 360,000 flat / 180,000 textured / 90,000 textured, lit and shaded (Sony's figures; shipped games less) | about 100,000 with its features on (commonly said; I found no source for it today) | 45,000-70,000 drawn (731-1,173 a frame, of up to 2,351 listed) | 2-3 times today's (G0, G1, G3) |
| Pixel fill, flat | about 67 million a second (2 a clock; a forum's figure) | -- | 51.8 million a second (1 a clock, measured) | the same |
| Pixel fill, textured | about 33 million a second (1 a clock) | 31-62 million on paper, 30-40 estimated in practice (a forum's figures) | 8.6 million (6 clocks) or 4.7 (11 clocks), measured | roughly 35-50 million with the anchored sampler (D2a: counted, not built) |
| A whole screen at its frame rate | 2.3 million pixels a second at 30 | 2.3 million at 30 | 5.5 million at 60 | the same |
| Depth | none: triangles sorted | a depth buffer | a depth buffer, a pixel | the same |
| Vertex precision | whole pixels | sub-pixel | 1/16 pixel | the same |
| Texture mapping | affine (it swims), no filter | perspective-correct, filtered | perspective-correct, point-sampled, smaller levels | the same, at anchors (D2a) |
| Texture memory | pages of 256x256 in 1 MB of video memory | a 4 KB cache: 32x32 at full colour | 20 pages of 32x32 on the chip; no repeat, no clear texel | any size, repeating, from 64 MB (G2) |
| Light on characters | a corner | a corner | baked a pose (a face) | a face, from the world (G1) |
| Fog | none | yes | a pixel, by depth | the same |
| Pre-rendered rooms with depth | no (masks) | no | yes (BG_SRC) | and placed anywhere (E1, G2) |
| Processor | R3000A, 33.87 MHz, about 30 MIPS | VR4300, 93.75 MHz, 125 Dhrystone MIPS | a stack machine at 51.84 MHz, 1-2 clocks an instruction, HELD BY LAW to 65,536 instructions a frame = 3.9 million a second | about 8 times the ceiling (G1 + G3); see below |
| Working memory | 2 MB | 4 MB (8 with the pak) | 64 KB of data (16,384 words), 128 KB of program | the 64 MB SDRAM is unused |
| Exactness | -- | -- | every session replays to the bit | the same |

## Where Zeta stands, in a sentence each

- **Ahead already**: 60 Hz held; a depth buffer and sub-pixel edges (the PlayStation has neither); sharp pixels and
  twice or three times the N64's usual frame rate; depth plates; outlines; grading; replays.
- **Behind today**: triangles a frame against a 30-frame PlayStation game; textures on everything; the processor's
  budget and memory; light on characters.
- **After the reorganization, by estimate**: level with the PlayStation in triangles a second while drawing twice
  as often and with depth; textures over the whole scene for a few points of the frame (below); the
  processor's budget within reach of the PlayStation's class; memory far past both for images.
- **His reading** ("almost past"): supported for the PICTURE'S STEADINESS today, and for density and texture
  coverage only after work that is so far counted and mocked, not built. Not supported for the processor today.

## Texture coverage, looked into

**Why a textured pixel costs six clocks** (read in `silicon/zgpu.v`, and the count matches the meter to 1%):
each pixel waits while a small machine recovers its true u, v by a divide -- seed, two Newton products,
scale, shift -- then commits. Every pixel inside a face's edges pays all of it, EVEN ONE THE DEPTH TEST THEN
THROWS AWAY (there is no early reject).

**What the whole palace would cost textured today** (`texcost.py`, the law's own fills with hidden pixels
counted as the silicon pays them): the town paints 1.6 to 1.9 screens' worth of pixels a frame, so textured
it is +88 to +103 points of the frame. Not possible.

**The crown at anchors** (`texspan.py`, a mock): recover u, v exactly as today at a row's first pixel and at
every 16th pixel after it; step straight between. The next anchor is recovered while the sixteen pixels before
it are being written, so a pixel costs one clock and a row fifteen beats.

| | pixels that take a neighbouring texel | cost today | anchored |
|---|---:|---:|---:|
| a square face-on, the whole page | 0% | 46.0% of a frame | 8.5% |
| a floor running from the lens | 0.04% | 22.1% | 4.0% |
| a wall seen along its length | 3.7% | 20.8% | 4.2% |
| tex.zol (the tumbling brick cube) | 2.2% | 6.5% | 1.7% |
| pages.zol | 4.9% | 19.0% | 5.1% |
| pagemax.zol | 6.3% | 11.4% | 4.3% |
| **the palace's whole town, textured** | (mock) | **+88 to +103 points** | **+7.5 to +8.2 points** |

Side by side the pictures are the same to my eye (SCRATCH/tex/*.png). The beat count for today's sampler
agrees with the silicon's meter on the two shapes I could check (397,312 counted against 395,089 measured;
191,054 against 189,796). The anchored sampler itself is NOT WRITTEN: its logic, its fit and its timing are
unknown, and it is a change to the law (a textured picture moves by a texel here and there).

So the "texture coverage" row can be closed: roughly 35-50 million textured pixels a second where the PlayStation
is cited at 33 and the N64 at 30-40 in practice -- with perspective and depth, at 60 Hz. It still needs REPEAT
(D1) to be of use on walls and floors, and textures on bodies need the store's corners to carry u, v (G1).

## The processor, looked into

**The machine under the law.** A Zeta instruction costs ONE clock on the silicon (`vmcost.py`: 50,001
instructions of a stack loop in 50,011 clocks; multiplies the same; a loop through DMEM 1.14). At 51.84 MHz
that is a processor of about 45-50 million instructions a second WHILE IT RUNS -- but the law gives it 65,536
instructions a frame (FUEL), 3.9 million a second, and it runs before the picture, not beside it.
A stack instruction does less than one of a register machine's (about half, by my judgment: not measured).

**What the palace uses** (`fuel.py`, the first 45,000 frames of his session): median 21,757 instructions a
frame, 99th percentile 37,426, peak 42,928 of 65,536. No frame reached the ceiling. The game is not short of
instructions.

**What the program costs, and why** (`services.py`, `icache.py`, `variant.py`): on the silicon the palace's
program is 14.5 to 14.9 points of the frame -- SIX clocks an instruction, not one. The movers, the card, the
wave bank it asks for cost nothing to speak of (a stub that asks for exactly the same: +252 clocks). The cost
is the PROGRAM'S FETCH: the program lives in the Pocket's SRAM behind a cache of 1,024 words; a frame of the
palace walks 6,700 different words of its 32,553, so the cache misses about 2,400 times a frame, and a miss
reads eight half-words from the SRAM at about five clocks each (43 clocks a miss). Four fifths of the
program's time is waiting on its own instructions.

**Tried on scratch copies of the silicon** (constants changed; the real program running; the glass identical
to the bit in every case; simulated, NOT fitted):

| frame (second of three) | today | cache 4,096 words | cache 8,192 | vertex cache 3,832 | both (8,192 + 3,832) |
|---|---:|---:|---:|---:|---:|
| 16,212 | 85.3% | 82.9% | 80.3% | 80.2% | 75.2% |
| 18,015 | 68.6% | 65.8% | 63.4% | 68.6% | 63.4% |
| 41,413 (the busiest) | 97.4% | 94.2% | 91.5% | 86.3% | 80.3% |

The cache at 4,096 words asks 9 more block RAMs (9 are free); at 8,192, 22 more (they would have to be
reclaimed: the wave tables hold 12 they do not fill). A FASTER READ of the SRAM would do more than either --
at one clock a half-word a miss would be about 10 clocks, and the program about 5 points, not 15 -- but
whether the SRAM answers that fast can only be found on the Pocket (docs/PLATFORM.md: "not yet measured").

**What would raise the ceiling itself.**
- With the fetch cured, an instruction is a clock: another 65,536 of them cost 7.6 points of the frame. The time
  A1, A4 and the fetch give back would buy FUEL twice or three times over, with no other change but the law's number.
- Beside the picture, not before it (G3): DMEM is already a true dual-port RAM, the VM's port and the picture's.
  What stands in the way is that the picture reads DMEM all through the paint (lists, meshes), so a program
  writing meanwhile would make the picture depend on timing -- which the law cannot say. If every mesh is taken
  into the store at the frame's start (G1), the picture reads nothing afterwards and the program may have the
  whole frame: about 500,000 instructions, eight times today's ceiling, 30 million a second.
- Memory: 64 KB of data against 2 MB and 4 MB. The 64 MB SDRAM is unused; a far data space there is unwritten.

**Against the consoles**: the PlayStation's processor is cited at about 30 MIPS, the N64's at 125 Dhrystone
MIPS. Zeta's is LEGISLATED at 3.9 million stack instructions a second and its game uses a third of that; the
silicon under the law runs at the PlayStation's clock-for-clock class, and G1 + G3 would let a cart use it.
The N64's processor stays well ahead in any case. Today, on the processor, Zeta is not near either.

## Sources for the consoles' figures (searched 2026-11-27; none measured here)

- PlayStation: 33.8688 MHz R3000A; 360,000 flat / 180,000 textured / 90,000 textured, lit and shaded polygons a
  second; 30 MIPS (another listing says 66 for the system); 1 MB of video memory --
  https://en.wikipedia.org/wiki/PlayStation_technical_specifications ; https://www.copetti.org/writings/consoles/playstation
  (a 1996 paper has Sony claiming 360,000 TEXTURED: https://www.cecs.uci.edu/~papers/mpr/MPR/ARTICLES/080902.pdf)
- PlayStation fill: 2 pixels a clock flat (about 67 million a second), 1 a clock textured or shaded (about 33
  million) -- forum posts, https://forum.beyond3d.com/threads/n64-fillrate-monster-of-the-previous-generation.1962 ;
  https://www.segaretro.org/Sega_Saturn/Hardware_comparison
- Nintendo 64: VR4300 at 93.75 MHz, 125 Dhrystone MIPS; the coprocessor at 62.5 MHz --
  https://www.copetti.org/writings/consoles/nintendo-64 ; https://www.nintendo64ever.com/Nintendo-64-Technical-Specifications.html
- Nintendo 64 texture memory: a 4 KB cache, 32x32 at most in one call at full colour --
  https://buu342.github.io/GML-N64TextureConverter/102_tmem.html ; https://hackaday.com/2023/09/19/implementing-megatextures-on-real-nintendo-64-hardware
- Nintendo 64 fill: 62.5 million pixels a second on paper filtered, half with smaller levels, 30-40 estimated in
  practice -- the same forum thread. Its triangles a second ("about 100,000") I did NOT find a source for.
- Frame rates "mostly 30" and "mostly 20-30" are common knowledge of the libraries, not a count.
