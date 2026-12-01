# Zeta-1: one store, one loader, one field -- a design

**Status: a design. Nothing in it is built, crossed or fitted.** Written 2026-11-27 at the developer's
request ("design the new architecture based on all this discussion"), from one day's measurements of his
41-minute palace session. The evidence is `experiments/density/README.md`; the list of single proposals is
`experiments/density/PROPOSALS.md` (ids A1..H5 are used below); the standing against the PlayStation and
the N64 is `experiments/density/COMPARISON.md`. In the terms of `docs/ZETA-N-HYPOTHESIS.md` this is a
proposed A(n+1) on the same H.

Every number is marked **[m]** measured on the simulated silicon or the law, **[c]** counted from the fit
report or the source, or **[s]** supposed. By this repository's own ledger, logic guesses have been wrong by
five and ten times: no ALM figure here is a price, and each stage ends at a four-corner fit or it has not
happened.

## 1. What it is for

| front | Zeta-0 today | Zeta-1 | by stage |
|---|---|---|---|
| the busiest frame of his session | 97.4% of the frame [m]; the gate is 90% | about 80% with the same picture [m, two changes together] | 0 |
| triangles a frame | 2,048 of cart meshes, DMEM meshes beside them; 731-1,173 reach the glass [m] | 4,096, then about 6,000, of any mesh [c] | 1, 4 |
| bodies | flat, one colour a face, light baked a pose | a colour, a texel or a light level a corner if the cart sends one [s] | 1 |
| the program | 65,536 instructions a frame; six clocks each in the palace [m] | 262,144 a frame [s]; nearer one clock each as the fetch is cured [m in part] | 0, 2 |
| a textured pixel | 6 or 11 clocks [m]; the palace textured is +88-103 points [c] | 1 clock and 15 a row; the palace textured is +7.5-8.2 points [c, mock] | 3 |
| a texture | 32x32, stretched once over a face | repeated; chosen each frame from 64 MB [s] | 3, 4 |
| images in the scene | one plate, full screen, at the clear | plates and cards placed anywhere, depth-tested, a clear colour [s] | 4 |
| data | 64 KB | windows onto megabytes [s] | 4 |

What it does not try for: a filtered texel, a faster clock (the worst setup slack is +0.706 ns), a second
processor, anything whose result depends on timing.

## 2. What was found (the design's premises)

1. **The chip is full by count and not by use** [c]. 299 of 308 block RAMs are held but 34% of their bits are
   padding; 53 blocks are texture pages TND never reads; sixteen wave tables hold four blocks' worth; the
   64 MB SDRAM is tied off.
2. **Faces and vertices bind the palace, not pixels** [m]. In a dense frame the walker idles a third of the
   picture waiting on the sequencer. A vertex is about 50 clocks; a mesh past the cache's 2,048 vertices is
   transformed again in every band it touches.
3. **The vertex cache's RAM is already 4,096 deep as placed** [c]; using it took the busiest frame's picture
   from 82.9% to 70.0% with the glass identical to the bit [m, a scratch copy of the silicon].
4. **The program's time is its own fetch** [m]. An instruction is one clock; the palace's program is six,
   because a 1,024-word cache meets a frame that walks 6,700 words: 2,400 misses at 43 clocks.
5. **A textured pixel is a divide**, paid even when the pixel is hidden [c]; exact u, v every sixteenth pixel
   with straight steps between moves 0-6% of textured pixels by a texel and costs a fifth [m mock, c beats].
6. **A plate is 2.7 clocks a pixel from the PSRAM** [m]: plates spare the store, not the clock, until their
   words come from somewhere faster.
7. **Almost every proposal rides on a unit that exists** [c]: the mover's burst engine (which already loads
   the cart's meshes), the backdrop's pump into the commit pipeline, the instruction cache's shape, DMEM's
   second port. One new engine is needed in all of it: a controller for the SDRAM.
8. **Setting a face up once would save little** [m]: a face is set up 1.24-1.39 times. Not in this design.

## 3. Principles

- **By flow, not by feature.** Zeta-0 has an estate for textures, one for cart meshes, one for vertices, a
  time for the program and a time for the picture. A cart that leaves an estate empty cannot lend it. Zeta-1
  has one store that every mesh enters, one loader that fills it, one way a pixel is committed, and outer
  memories that are only ever read as streams.
- **Reclaim before legislating.** Stage 0 changes no cart's meaning and pays for what follows.
- **The law stays sayable.** Nothing is shared by contention. What a cart may choose (running beside the
  picture; anchors; repeat) it chooses by a cell or a flag it sets, so every existing cart means what it meant.
- **Logic is the scarce thing** (286 ALMs free). A stage frees logic before it spends any, or it does not fit.
- **Streams, not lookups, from outside the chip.** No pixel waits on an outer memory, so a frame's time stays
  a property of its content and not of a cache's luck. (The one cache that remains is the program's.)

## 4. The machine

### 4.1 The frame

Zeta-0, one after another:

    | program | movers, mesh load | band 0: clear + EVERY vertex + faces | bands 1..8: faces again + walk | sound, answers |
      ~15 pts                       <------------------- the picture, ~70 pts in a dense frame ----------------->

Zeta-1, for a cart that asks to run BESIDE:

    | movers | GEOMETRY PASS: every mesh streamed, transformed, binned (reads DMEM and the cart) |
             | bands 0..8 walk from the store only ------------------------------------------>  |
                                       | program for the next frame, on DMEM's own port ------> |
    answers (PICK, VIS) are written back at the next frame's start

- The **geometry pass** is band 0's work of today, made the only time the picture reads DMEM or the cart:
  the lists, the registers the paint uses, and every mesh. After it the picture needs nothing but its store.
- The **program** starts when the geometry pass ends and has the rest of the frame. It cannot tell when it
  started: nothing it can read moves while it runs. Its answers from the picture (PICK, VIS) are one frame
  older than today's -- the price of running beside, and why it is the cart's choice.
- A cart that does not ask runs exactly as today: program, then picture.

### 4.2 The store

One store for a frame's geometry; a mesh is admitted in list order while the totals fit, as cart meshes are
today (`spec.CM_VMAX`, `CM_FMAX`), and one that does not fit draws nothing.

| part | holds | size | block RAM | today |
|---|---|---|---:|---|
| the vertex cache | a transformed corner: w, sx, sy, z, light level (72 bits) | 4,088 + 8 for the clipper | 36 (as placed) [c] | 2,048 + 256 scratch, the same 36 |
| the attribute RAM | what a corner carries: a colour, or u, v, or nothing (24 bits) | 4,096 | 10 [c] | (the store's model-space vertices, 10 -- no longer kept) |
| the face RAM | three corners (25 bits) | 4,096, later 8,192 | 10, later 20 [c] | 2,048: 5 |
| the colour RAM | a face's colour, already lit (15 bits) | 4,096, later 8,192 | 6, later 12 [c] | 2,048: 3 |
| the face bin | a face's screen rows (18 bits) | 4,096, later 8,192 | 9, later 18 [c] | 4,096: 9 |

- **Vertices are transformed as they stream in** and only the result is kept. That is what the larger cache
  buys: with room for every vertex of the frame there is no overflow path, no second transform, and no need
  for the model-space copy. Its ten blocks become the attribute RAM.
- **DMEM meshes enter the same store** through the same loader (their source is DMEM's second port, not the
  PSRAM). So the limit is the frame's, not the cart meshes' alone. The largest frame any cart in the tree
  lists today is 2,304 vertices and 2,982 faces [m]: all fit. The display list's triangles enter as the
  store's first object.
- **A cart mesh may carry a fourth stream**: a word a corner. With the object's flags it is a colour
  (gouraud), a texel coordinate (textured) or a normal. Bodies stop being flat by law.
- **Light is applied at the load**: a face's or a corner's normal against LIGHT_DIR becomes a level there (the
  multipliers the town's light already uses), so the store keeps colours and levels, never normals. A body's
  light can then stay with the world as the body turns, for a stream the cart already bakes.
- The vertices bind before the faces: 4,088 corners are about 6,000 faces of TND's bodies.

### 4.3 The loader

One engine, the mover's (it already bursts the cart's meshes into their store). Its sources become three --
the PSRAM's cart segment, DMEM, and (stage 4) the SDRAM -- and its sinks the store, DMEM, the texture pages and
the program memory. The cart mesh's loader, the two movers, the overlay, the page load and the wave bank's
load are the same shape today and are written as one.

### 4.4 A pixel

The commit pipeline is unchanged: depth test, fog, tint, blend, identity, the framebuffer's FIFO. It keeps its
two front-ends and each gains a little:

- **The edge walker** (faces). Textured faces under a new object flag take THE CROWN AT ANCHORS: the divide
  exactly as today at a row's first pixel and every sixteenth after, straight steps between, an anchor past
  the edge kept unclamped; the level is the span's. A second flag makes u, v REPEAT (the texel is the low
  five bits of a wider coordinate). A hidden textured pixel leaves at the depth test, a beat in, not six.
- **The pump** (plates). Today it fills the whole glass at the clear, no test. It gains a window (x, y, w, h),
  the depth test the commit already has, one colour that is clear, and a whole-number step for size; and its
  words may come from the SDRAM, a word a clock. A card with one depth is then 16 bits and one clock a pixel.
  Plates and cards are entries in the same queue the triangles wait in, in list order.
- **The clear** takes a colour from a cell, so a fogged scene needs no sky triangle.
- Two looks wait on the developer's eye and are not assumed: an ordered pattern over the fog's dropped bits
  (C1), and an object tint that can brighten (C2).

### 4.5 The memories outside the chip

| memory | size | holds | read as |
|---|---|---|---|
| PSRAM pair | 16 MB each | the two framebuffers; the cart's segment (meshes, pose banks, plates, song) | bursts (as today) |
| SRAM | 256 KB | the program, behind its cache | lines of four words (as today; faster if the Pocket allows, H2) |
| SDRAM | 64 MB, **unused today** | stage 4: the IMAGE FIELD -- texture pages by the thousand, plates, cards, far data | bursts only: page loads, the pump, the mover |

Texture pages stay on the chip at 32x32 and one clock a pixel. What changes is where they come from: a slot is
a WINDOW onto the image field, re-aimed by the cart at the frame's start (a page is 1,360 texels: a burst).
A frame's resident pages are a choice made sixty times a second out of 64 MB, where the N64 had 4 KB and
swapped tiles by hand. With pages that cheap to change, fewer need to live on the chip: 20 become 12, and
the blocks go to the store.

### 4.6 The processor

- The instruction cache grows from 1,024 words to 4,096 (stage 0), then 8,192 when blocks allow.
- The SRAM's read is tried faster on the Pocket (H2): a miss at about 10 clocks, not 43.
- FUEL becomes 262,144 for a cart running beside the picture. The machine itself does not change: it is
  already one clock an instruction.
- Far data: the mover takes the SDRAM as a source and a sink, so a cart keeps megabytes and holds a window
  of them in DMEM -- the window law, and the place his scale order's top scale was missing.

### 4.7 The sound

One voice's datapath, visited sixteen times a sample (a sample is 1,080 clocks), with the voices' state and
all sixteen wave tables in one RAM. The same samples to the bit. It gives back 12 blocks and, it is hoped,
logic -- the logic the SDRAM's controller will ask for.

## 5. What changes in the law

| | Zeta-0 | Zeta-1 | which carts |
|---|---|---|---|
| vertex cache (not law: invisible) | 2,048 | 4,088 | all, unchanged in meaning |
| instruction cache (not law) | 1,024 words | 4,096, then 8,192 | all, unchanged |
| the store's limit | cart meshes: 2,048 vertices, 2,048 faces | every mesh: 4,088 vertices, 4,096 faces (later 8,192) | all. Every cart in the tree fits; `cartmesh.zol`, which witnesses the REFUSAL at 2,048, is re-cut |
| a cart mesh's streams | vertices, faces, colours | + a word a corner (optional) | carts that send one |
| CLEAR colour | the constant 0x101018 | a cell; zero means the constant | carts that set it |
| running beside | -- | a cell: the program beside the picture, FUEL 262,144, PICK and VIS a frame older | carts that set it |
| OBJ_ANCHOR (flag bit 15) | -- | the crown at anchors | objects that set it |
| OBJ_WRAP (flag bit 16) | -- | u, v repeat | objects that set it |
| the pump | BG_SRC: the whole glass, at the clear | + placed entries: window, depth, clear colour, step | carts that list them |
| page and mover sources | DMEM, the cart's segment | + the image field | carts that carry one |
| texture pages resident | 20 | 12 (stage 4) | `pagemax.zol` and `pages.zol` re-cut |

Flag bits 15 and 16 are the last two free in the object's flags word [c].
Every existing cart keeps its picture except the two witnesses named, whose subject is the limit itself.
His tapes replay on the builds they were played on, as now; a palace built to run beside is a new build.

## 6. The resources

**Block RAM** (308 on the chip) [c]:

| | today | after 0 | after 1 | after 4 |
|---|---:|---:|---:|---:|
| DMEM | 64 | 64 | 64 | 64 |
| the band's planes | 59 | 59 | 59 | 59 |
| texture pages | 53 | 53 | 53 | 32 (12 pages) |
| vertex cache | 36 | 36 | 36 | 36 |
| store: vertices / attributes | 10 | 10 | 10 | 10 |
| store: faces + colours | 8 | 8 | 16 | 32 |
| face bin | 9 | 9 | 9 | 18 |
| wave tables | 16 | 4 | 4 | 4 |
| instruction cache | 5 | 14 | 14 | 27 |
| loaders, card, framebuffer, small | 39 | 39 | 39 | 39 |
| **held / free** | 299 / 9 | 296 / 12 | 304 / 4 | 321: **13 over** |

The last column does not close as drawn, and that is left showing: stage 4 must give up something -- the
planes repacked to their bits (about 17 blocks, against slower reads), or the instruction cache left at 4,096
once the SRAM reads faster, or the faces at 6,144, which is where the vertices bind anyway. Which, the fits say.

**Logic** (18,194 of 18,480 ALMs; 286 free). Unpriced on purpose. What should GIVE logic: the sound in turn
(the sound is 1,551); the overflow path and the second mesh reader leaving the sequencer (it is 6,960); the
triangle queue moved from logic cells to block RAM (281 ALMs for about 14 blocks, if blocks can be found).
What will TAKE logic: the SDRAM's controller; the anchors' two steppers; the pump's window; the latch of the
registers the paint reads. Stage 0 and stage 1 each end with a fit that says what is left.

**DSP**: 60 of 66. The anchors and repeat want two multiplies widened by three bits [s]; nothing else asks.

## 7. The stages

Each is a generation of its own: built, witnessed (a cart that fails with it switched off, one through the
clipper where it draws), crossed bit-equal, fitted at four corners, then judged on the Pocket. Each can be the
last. Beside them, at any time, the cart's own work that needs no machine: A1 (do not list what the fog and
the walls hide: up to 17-33 points [m]), A2, B1.

**Stage 0 -- reclaim. No cart changes meaning.**
- The vertex cache to 4,088 (A4); the instruction cache to 4,096 (H1); the sound in turn (G0b); the early
  reject for hidden textured pixels (D2b); the SRAM's faster read tried on the Pocket (H2).
- Gate: the whole suite crosses unchanged; his palace tape replays to the same end state; the fit.
- Gives: the busiest sampled frame 97.4% -> about 83% (the two caches' gains added; measured together only
  with the larger instruction cache, at 80.3%) [m]. 12 blocks free.
- If the sound in turn does not give logic, stage 4 has no room for its controller: learn that here.

**Stage 1 -- one store.**
- Every mesh through the loader into the store; vertices transformed as they stream; attributes a corner;
  light at the load; the limit 4,088 / 4,096; the clear's colour a cell (A3).
- Gate: every cart's picture identical (but `cartmesh.zol`); new witnesses: a gouraud body, a lit body that
  turns under a fixed light, a frame at the limit and one over it.
- Gives: twice the faces; all seven of the palace's bodies at their own meshes, or his own 737 faces for the
  Tyrant; the sky triangle gone (3.7 points [m]); and the picture reading nothing after its geometry pass.
- Risk: merging the load with the transform is the largest edit to the sequencer since the clipper.

**Stage 2 -- beside.**
- The geometry pass latches what the paint reads; the program runs on DMEM's own port for the rest of the
  frame; answers are written back at the frame's start; FUEL 262,144 for carts that ask.
- Gate: a witness whose program writes every cell the picture reads, all frame long, and whose glass does
  not move; every cart that does not ask is unchanged to the bit.
- Gives: the program's share of the frame back (about 15 points today [m]; about 12 after stage 0's cache [m];
  about 5 if the SRAM also reads faster [s]) and four times the instructions.

**Stage 3 -- anchors and repeat.**
- OBJ_ANCHOR, OBJ_WRAP in the law and the silicon. The mock (`experiments/density/texspan.py`) is the law's
  first draft.
- Gate: witnesses for a floor, a wall along its length, a tumbling body, each crossed; the existing textured
  carts unchanged.
- Gives: a textured pixel at about a clock; the palace's whole town textured for +7.5-8.2 points [c]; a
  paved floor (the mock he was shown) for a few points.

**Stage 4 -- the outer field.**
- The SDRAM's controller, bursts only; the cart's image field loaded at boot; page slots as windows onto it;
  the pump's window, depth, clear colour and step; the mover's far source and sink; pages 20 -> 12.
- Gate: witnesses for a placed plate behind and in front of a body, a card with a clear colour through the
  clipper's edge of the glass, a page re-aimed every frame, a far window read back.
- Gives: placed plates and cards (his idea: things that are not active, drawn as images); textures chosen
  from megabytes; megabytes of state. Whether a still body as a card is worth its baking is a question for
  the game, not the machine.
- The largest stage, and the only one with a new engine. It can be left out and stages 0-3 stand.

## 8. Against the consoles, stage by stage

(The consoles' figures are cited in COMPARISON.md, not measured.)

- After 0: the same picture, held at 60 with room. Nothing new is possible; everything is possible more often.
- After 1: about the PlayStation's triangles a second (twice as often, with depth); characters shaded a corner.
- After 2: the processor's budget about half the PlayStation's cited rate in instructions (15.7 million a second
  against about 30), where it is an eighth today; a stack instruction does less than one of its.
- After 3: textures over the whole scene at a fill rate beside both consoles', with perspective.
- After 4: more image memory than both together; plates with depth, which neither had.
- Still behind after all of it: the N64's processor; filtered texels (a choice); resolution above 320x288.

## 9. What is his to decide

1. Whether stage 0 starts (it changes no cart's meaning; it is the only stage already measured).
2. Whether running beside may cost PICK and VIS a frame (stage 2).
3. The two looks: the fog's pattern, the brighter tint.
4. Whether TND wants textures at all (stage 3 is for games; the palace's fog hides most of it).
5. Whether the outer field is wanted (stage 4), and with it still bodies as images.
6. The limit's shape when stage 4 does not close: fewer faces, a smaller cache, or packed planes.

## 10. Looked at and left out

- Setting a face up once and keeping it: saves little (1.24-1.39 set-ups a face) [m].
- A texel cache read a pixel at a time from the SDRAM: it makes a frame's time depend on a cache's luck;
  windows re-aimed a frame at a time give the same reach without it.
- One pool divided between texels and faces by the cart (G1 as first proposed): with pages re-aimed from the
  image field the chip needs fewer of them, and the division is made once, here.
- A faster vertex by sharing the crown's reciprocal (G0d): possible, but sharing multipliers has cost logic
  on this chip; kept as an experiment for after stage 3, when the crown is idle most of the time.
- A sky plate in the palace; bodies before the town in the list; a body as a card from a 32x32 page.
