# density -- what binds the palace's scene, and what would give room (2026-11-27)

The player asked what could improve the machine, "density of scenes, or graphics improvements", and proposed
plates "flexibly placed so we can have things rendered as static images during game play if they are not
active". Nothing in the machine or the game was changed. Everything is from his 41-minute session
(`build/tapes/20261126-024254.ztp` on its own build, P113) unless it says otherwise.

    python3 experiments/density/meter.py SCRATCH       # windows of the session on the silicon's meter; dense frames taken apart
    python3 experiments/density/waste.py SCRATCH F..   # a frame with the suspected waste out, one piece at a time
    python3 experiments/density/fogclear.py SCRATCH F..  # the clear in the fog's colour: what can go, and the cost then
    python3 experiments/density/fogcull.py F..         # the law only: the same with the sky's triangle kept
    python3 experiments/density/skyplate.py CART OUT   # the law only: a baked sky as the plate, slid by the lens
    python3 experiments/density/fillmodes.py SCRATCH   # what a pixel costs flat, lit, gouraud, textured (the silicon's meter)
    python3 experiments/density/lodflat.py SCRATCH F..   # the town's lit faces drawn flat (LOD_FLAT 1): same picture? what time?
    python3 experiments/density/states.py SCRATCH F..    # the law's DMEM at frames of the session, for the mocks below
    python3 experiments/density/dither.py SCRATCH F..    # mock: an ordered pattern over the bits the fog's blend throws away
    python3 experiments/density/smooth.py SCRATCH F..    # mock: the town's light corner to corner, at CFP 8 and CFP 16
    python3 experiments/density/texmock.py SCRATCH F..   # mock: the town textured, a page repeated over the world
    python3 experiments/density/bands.py SCRATCH F..     # the law only: how many bands a face is set up in
    python3 experiments/density/seqcost.py SCRATCH       # what the sequencer charges a vertex, a culled face, a face set up
    python3 experiments/density/vcache.py ...            # the same frames on a silicon whose vertex cache is 3,832 (a scratch copy)
    python3 experiments/density/texspan.py SCRATCH       # mock: the crown at anchors (u, v exact every 16th pixel), picture and beats
    python3 experiments/density/texcost.py SCRATCH F..   # the palace's town textured: beats today and anchored, hidden pixels counted
    python3 experiments/density/fuel.py SCRATCH N        # instructions the program runs each frame of his session
    python3 experiments/density/vmcost.py SCRATCH        # what an instruction costs on the silicon (small loops)
    python3 experiments/density/services.py SCRATCH F..  # the program's share of a frame: the VM, or what it asks for?
    python3 experiments/density/icache.py SCRATCH F..    # the instruction cache's misses at several sizes (the law's fetches)
    python3 experiments/density/variant.py ROOT SCRATCH TAG F..   # frames with their program on a silicon built from a scratch tree

(`meter.py` wants `SCRATCH/tape024254.npz`, every small symbol each frame of the session; the scripts take
frames of the tape.)

## Observed

**The store.** A frame's cart meshes may have 2,048 faces; he is 737 and 24 are kept back, so the board has
1,287. All seven at their own bodies are 1,590. P78's rule draws a larger body as the horde's 150 faces past
2.9 units: of the frames each was drawn, the elite was its far body 77%, the common 73%, the Tyrant 76%.
The store was half used at the median (600 of 1,287).

**Who is busy.** Of 497,161 drawn body-frames: up and busy (engaged, telling, striking, struck) 28%; up and
waiting 32% (half of it standing still); down 40% (lying still twenty frames or more: 30%). A busy larger
body was its full body 31% of the time. Replayed under other rules (the bodies stood where they stood, so
these are estimates): only busy bodies full and every other the 150 body -- the same 600 faces at the median;
busy first then nearest, within the store -- a busy body full 93%, median 819 faces.

**The frame, on the silicon's meter** (14 windows of 30 frames; 6 chosen where all seven are drawn):

| | median | 90th | peak |
|---|---:|---:|---:|
| 8 windows at random in play | 79.5% | 93.6% | 98.1% |
| 6 windows, all seven drawn | 92.6% | 98.1% | 101.3% |

The gate's ceiling is 90%. The palace had not been metered before.

**A dense frame taken apart** (frame 16,212; the picture alone is 70.4%, the program 15.1% more):

| | of the frame |
|---|---:|
| the town (14 pieces, 860 faces) | 41.5% |
| the clear | 11.3% (13.5% with nothing else) |
| the sky's one triangle | 3.7% |
| objects listed that showed no pixel (9: 676 faces, 722 vertices) | 10.8% |
| bodies listed before the town (the vertex cache's order) | no gain (+0.6%) |
| the sky's triangle replaced by a full-screen plate | +11.4%: the plate's clear is 245,182 clocks against 97,689 |

A plate is about 2.7 clocks a pixel at 51.84 MHz (the note of 136,000 was the 43.2 MHz core's).

**The clear in the fog's colour** (emulated in the law by a plate of that colour; costed without the plate).
Objects taken away one at a time while the picture stays the same TO THE PIXEL:

| frame | objects that can go | their faces / vertices | the picture alone | then |
|---|---:|---:|---:|---:|
| 16,212 (dense) | 13 of 27 | 949 / 1,119 | 70.4% | 49.2% |
| 18,015 (random) | 9 of 22 | 432 / 648 | 57.4% | 37.7% |
| 41,413 (dense) | 15 of 34 | 756 / 1,025 | 82.9% | 45.7% |

With the sky's triangle KEPT (the cart as it is, no change to the machine) the same town pieces can go: 10 of
14 at 16,212, 8 of 13 at 18,015. Some stand past the fog's full distance (17.5 units); the others showed no
pixel (behind the lens inside their culling sphere, or behind a nearer front).

**A sky plate** slides with the lens in the law as it stands (BG_SRC = base + rows x 320 + columns; one turn
of the lens is five plates wide). In the plaza it shows only above the roofs: every pixel of a plaza frame is
covered by geometry.

## Supposed, not established

- A rule the cart can evaluate (past the fog's full distance; showed nothing last frame, by VIS, re-tried
  every few frames) would get most of what the per-frame oracle above gets. Not built, not measured.
- A clear-colour register would remove the sky's triangle (3.7%). Logic not fitted.
- The face store doubled (fmem and cmem to 4,096: 8 M10K of the 9 free) would hold all seven at their own
  bodies, or his own body for the Tyrant. Not fitted; the frame's time must be found first.
- Placed plates (a rectangle of colour and depth, tested against the scene): by the plate's measured pace
  about a horde body's own time and a third of an elite's; they spare the store, not the clock.

# textures and light (2026-11-27, the same day; he asked: "look at textures and lighting next")

The working list of what could be changed, machine and game, is `PROPOSALS.md` beside this file.
Nothing in the machine, the law or the game was changed; the mocks run COPIES of the law's fill.

## Observed

**What a pixel costs** (`fillmodes.py`: one mesh alone on the glass, against the same frame with nothing listed;
clocks over the pixels the law says it showed; 51.84 MHz core, simulated):

| | a 256 px square, 2 faces | the same as 450 faces | a floor running away |
|---|---:|---:|---:|
| flat | 0.97 | 1.46 | 0.96 |
| flat and fogged, or object-tinted, or blended | 0.97 | 1.46 | 0.96 |
| lit (a level a face, or a level a corner), gouraud | 0.97 | 1.47 | 0.96 |
| textured, a level a pixel | 11.01 | 11.66 | 10.96 |
| textured, a level a span (OBJ_LODSPAN) | 6.03 | 7.13 | 5.99 |
| ...and tinted by the face (OBJ_TINT) | 6.03 | 7.13 | 5.99 |

Light across a face, fog, tint and blending cost NO time over a flat face (the sequencer's extra setup hides
behind the walk: +0.6% at 450 faces). A textured pixel is 6 to 11 flat ones. A whole glass textured at a level
a span is 64% of a frame; at a level a pixel it does not fit (117%).

**LOD_FLAT 1** (every lit face drawn flat at corner A's colour; the town's faces are one level each, P24): the
picture is the same to the pixel on three frames, and the frame is 0.2 to 0.9 points shorter
(16,212: 70.4 -> 70.1%; 18,015: 57.4 -> 57.2%; 41,413: 82.9 -> 82.0%). Free, and small.

**Where the dense frame's time is** (the same meter's stages, frame 16,212): the walk 268,914 clocks, the
walker idle 213,729, the clear 97,666. The walker waits on the sequencer for a third of the picture: the
palace's frame is bound by faces and vertices, not by pixels. (41,413: walk 280,686, idle 310,056.)

**What the law gives textures today** (read in `zeta/spec.py`, `zeta/gpu.py`, `silicon/zgpu.v`):
- twenty pages of 32x32 with three smaller levels, point-sampled, perspective-correct;
- u and v are 0..31 and CLAMP (they ride the colour channels, whose clamp is the texel clamp): a page cannot
  repeat across a face, so a brick wall is one quad a tile;
- no texel is transparent (no cutout: no sprites, no decals but by blending a whole face);
- a textured corner carries its uv where a lit corner carries its normal: no light across a textured face, but
  a tint a face (free) or an object;
- only DMEM meshes (256 corners, 512 faces); a cart mesh -- every body in TND -- is flat, and reads no texture,
  gouraud or light bit;
- TND lists no textured object. The pages' memory is about 43 of the chip's 308 block RAMs by the spec's own
  arithmetic (20 x 1,360 texels of 15 bits; 640 to a block).

**What lights TND today**: the town's pieces are OBJ_LIT under one light straight down, ONE LEVEL A FACE (P24:
light corner to corner came out in green and pink patches where a face was cut near the lens -- the colour's
step is kept to 1/256 of a level a pixel, spec.CFP = 8, and a corner thousands of pixels off the glass rounds
to whole levels); the game moves LIGHT_AMB and LIGHT_DIF a frame at a time (the light knob, the flash).
Bodies are cart meshes: each pose carries the archive's own per-face shading, so a body's light turns with
the body; the object tint (OBJ_OTINT) can only darken, which the game's code notes three times where it
wanted a cast or a flash (FLASH, AMBER, TELL_TINT). The fog is blended in sixteenths and its four low bits
are dropped at the commit; the glass holds 5 bits a channel (a palace frame shows 75 to 100 colours).

**The mocks** (pictures in SCRATCH/light; frames 6,000, 16,212, 18,015, 23,000 of his session):
- `dither.py`: a 4x4 ordered pattern added before the fog's four bits go. 33,000 to 53,000 of 92,160 pixels
  change; the colours on the glass go 84 -> 139, 92 -> 160. The fog's bands become a grain. Unfogged pixels,
  the HUD and anything at the fog's full distance are untouched.
- `smooth.py`: the town's light corner to corner (levels recovered from the one-level faces). In the hall the
  difference from today is slight -- its walls are evenly lit and the fog is over them. At CFP 8 and CFP 16
  the two differ in whole panels' tone (the P24 fault, mild from these lenses).
- `texmock.py`: a brick page on what stands and a paving page on what lies, a unit a tile, repeated. The
  paving reads at once (the floor takes a grid; bodies stand ON something); the brick shows only on the near
  walls, the fog has the rest. Pixels of the glass it textures: 76 to 97% (the floor alone 35 to 45%).
  At the measured 6 clocks a pixel that is 49 to 62 points of the frame for all of it, 23 to 29 for the floor
  alone -- counting only the pixels that show; floor drawn and then covered by a body would be paid for as well.

## Supposed, not established

- An AFFINE sampler (no divide a pixel: the page read straight off the channels, as build 66 first had it)
  would be about 2 clocks a pixel: the crown's six beats are seed, Newton, scale, shift, sample, commit, and
  an affine pixel needs the last two. Not written, not fitted. Affine swims on big near faces.
- REPEAT (the texel taken as the low five bits of a wider u, v) needs the channels' clamp lifted for uv and
  three more bits through the crown's two scale multiplies. Not written, not fitted; six DSP blocks are free.
- The fog's pattern is three small adders at the commit. Not fitted; the worst setup slack is +0.706 ns.
- Light corner to corner without P24's patches wants the colour's step kept finer (CFP 12 or more): the
  accumulators are already 46 bits wide; what else would widen has not been traced. Not fitted. It
  changes every gouraud and lit picture by a level here and there: a new generation of the law.
- An object tint that can BRIGHTEN (a 1.4 fixed gain behind a new flag bit) is a shift and a clamp a channel.
  Not fitted.
- Light on the bodies that stays with the WORLD as a body turns: either colours baked for eight headings (the
  cart grows; nothing else) or a normal a face in the cart mesh's store and one multiply a face at the
  load (3 more block RAMs for 2,048 normals of 15 bits; 9 are free and the face store's doubling wants 8).

# the territory (2026-11-27; he asked what a substantial reorganization could reach)

Where the chip's resources stand, read from the last fit (`build/core-isa2/.../ap_core.fit.rpt`, 2026-11-23),
and three more measurements. The proposals are section G of `PROPOSALS.md`.

## Observed

**Logic** (18,194 of 18,480 ALMs): the sequencer 6,960 (38%), the rasteriser 3,889 (21%), zeta_top's own
1,841, the sound 1,551, the VM 1,128, the framebuffer's pair 896, the triangle queue 281 (546 bits x 32, kept
in logic cells), and about 1,650 between the mesh loader, the loaders, bridge, card, tape and glue.

**Block RAM** (299 of 308 blocks; but 2,076,208 of 3,153,920 bits: a third of the bits held are empty, lost
to the shapes the blocks were given):

| | blocks held | blocks its bits would fill |
|---|---:|---:|
| DMEM | 64 | 52 |
| the texture pages (TND draws none) | 53 | 40 |
| the band's depth, colour and identity planes | 59 | 42 |
| the vertex cache (2,312 x 72; placed 4,096 deep) | 36 | 17 |
| the cart mesh's store | 18 | 18 |
| the sound's sixteen wave tables | 16 | 4 |
| the cart loader's FIFO | 12 | 12 |
| the face bin | 9 | 8 |
| the rest (card, framebuffer, VM's cache, bridge, small) | 32 | |

**DSP**: 60 of 66 (the sequencer 33, the rasteriser 21, the VM 3, 3 elsewhere).
**Outside the chip**: the SDRAM (64 MB) is tied off, unused (`core_top.v`; docs/PLATFORM.md says the same).
**Time**: a frame is the program, then the picture, one after the other (the program is 11-15 points in the
palace); in a dense frame the walker idles a third of the picture.

**How often a face is set up** (`bands.py`): 1.24 to 1.39 times (66-80% of faces lie in one band). Setting a
face up once and keeping it would save little.

**What the sequencer charges** (`seqcost.py`, whole-frame clocks): a vertex about 50 clocks (2,048 of them:
101,898), serial; a face culled or off the glass 8; a face set up about 40 a band; and a mesh PAST the cache's
2,048 vertices is transformed again in every band it touches (256 corners over the cache: +102,000 clocks).

**The vertex cache at 3,832** (`vcache.py`: a scratch copy of the silicon with three constants changed -- the
RAM is 4,096 deep as fitted, so it asks for no block; simulated, NOT fitted). The glass is the same to the
bit on all three frames:

| frame | vertices listed | today | cache 3,832 |
|---|---:|---:|---:|
| 16,212 | 2,558 | 70.4% | 66.4% |
| 18,015 | under 2,048 | 57.4% | 57.4% |
| 41,413 | (the busiest) | 82.9% | 70.0% |

# texture coverage and the processor (2026-11-27; he asked for both, and for a record against the PS1 and N64)

The record against the two consoles, with these results set out, is `COMPARISON.md` beside this file.

## Observed

- A textured pixel's six clocks are the per-pixel divide (zgpu's ladder: beats 0-4 and the commit), and a
  pixel the depth test rejects pays all six: `tdone` waits for beat 12 whenever the pixel is inside the edges.
- Beats counted over the law's fills (6 a pixel inside the edges + 5 a row) agree with the meter: 397,312
  against 395,089 measured (a 256 px square); 191,054 against 189,796 (the floor).
- The palace's town paints 1.6 to 1.9 screens of pixels a frame (147,613 to 173,219 inside its faces' edges,
  over 263 to 383 faces and about 4,300 to 4,700 rows of 35 pixels). Textured today: +88 to +103 points.
- THE CROWN AT ANCHORS (mock): exact u, v at a row's first pixel and every 16th after, straight steps between,
  an anchor past the face's edge kept unclamped. Pixels that take a neighbouring texel: 0% face-on, 0.04% on a
  floor, 3.7% on a wall seen along its length, 2.2 to 6.3% on the tumbling witness carts; at 8 a third of that,
  at 32 two to three times. By the beats (1 a pixel + 15 a row) the same content costs 2.7 to 5.6 times less,
  and the palace's whole town textured is +7.5 to +8.2 points.
- DMEM is already a true dual-port RAM: port A the VM's, port B the picture's reads (zvm.v). What keeps the
  program and the picture apart is the frame's order, not the memory.
- An instruction is ONE clock on the silicon (`vmcost.py`); the palace runs a median 21,757 a frame (peak
  42,928 of the 65,536 ceiling, over 45,000 frames); yet its program costs 14.5-14.9 points of the frame,
  six clocks an instruction. A stub asking for the same movers costs +252 clocks. The cost is the instruction
  cache: about 2,400 misses a frame (the frame walks 6,700 different words; the cache holds 1,024) at 43 clocks
  a miss (eight half-words from the SRAM at five clocks each).
- Scratch copies of the silicon, the real program running, the glass identical to the bit: the cache at 4,096
  words -2.4 to -3.2 points; at 8,192 -5.0 to -5.9; the vertex cache at 3,832 0 to -11.1; both together the
  busiest frame 97.4 -> 80.3% (`variant.py`; the table is in COMPARISON.md). Not fitted.

# reuse (2026-11-27; "in the reorganization can things be reused")

Read from the silicon; nothing run. The map is section I of `PROPOSALS.md`. What it rests on, with the files:
- the cart mesh's loader already bursts through the mover's engine (`zeta_top.v`, `dma_mesh`);
- the sequencer has one divider for projection, gradients and the clipper (`zseq.v`, the radix-4 loop);
- the crown's reciprocal ladder is its own multipliers, idle with no textured pixel in hand (`zgpu.v`, `tph`);
- DMEM is a true dual-port RAM (`zvm.v`); the vertex cache's RAM is placed two bits a block, 4,096 deep
  (the fit report's RAM summary: 2,312 x 72 in 36 M10K);
- the store keeps model-space vertices (zmesh `vmem`, 10 blocks) that the sequencer reads only to transform.
