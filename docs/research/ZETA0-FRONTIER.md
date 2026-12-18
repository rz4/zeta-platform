# ZETA-0 GRAPHICS FRONTIER — phase A audit, B1, B2, B3

**The question.** Can Zeta draw about 2,000 *useful* triangles a frame in a
TND combat encounter at a locked 60 Hz, and keep its graphical and
deterministic guarantees?

**The answer so far.** Not yet, but the machine now holds about 1,400.
- **Build 105:** the worst TND frames were over budget (30 brawl frames and
  51 tour frames above the 648k ceiling).
- **With B1 + B2 + B3** (branch `frontier/stack`), the worst frame is
  **483k clocks on the brawl and 488k on the tour, 75% of the ceiling**.
  That is 27% and 29% below build 105.
- **It costs 543 ALMs** (16,390 → 16,933, 92%), four DSP blocks and no block
  RAM. Timing closes with +2.468 ns of slack.
- **What 2,000 would cost now.** A cost model fitted to the stack (§12) puts
  one drawn triangle at about 400 clocks at TND's mix.
  - The 43.2 MHz ceiling therefore holds about **1,400 drawn triangles**.
  - 2,000 would cost about 885k clocks.
  - At the 51.84 MHz clock (not closed) the ceiling would hold about 1,730.
- **The most drawn so far** is 1,229 triangles (tour frame 692): 464k on the
  stack.
- **These are extrapolations of a linear fit.** A metered 2,000-triangle
  scene (C1) is still the measurement that settles it.

Each item below is **accepted**, **rejected**, **deferred** or
**not yet measured**.

---

## 1. Audit: build 105, the machine as it ships

Source: CI fit run 44698703119 (main, the census commit). The fitter's
full report is now kept in the artifact.

| resource | used | of | |
|---|---:|---:|---|
| ALMs | 16,390 | 18,480 | 89% |
| registers | 19,728 | | |
| M10K blocks | 308 | 308 | **100%: block RAM is full** |
| DSP blocks | 56 | 66 | 85% |

**Setup slack, worst corner:**
- core clock (divclk): +2.586 ns;
- clk_74a: +5.883 ns;
- cram0: +7.114 ns;
- cram1: +9.112 ns.

The core runs at 43.2 MHz: 720,000 clocks a frame, with a ceiling of 90%,
which is 648,000. The DIV=6 clock (51.84 MHz) is still **not closed**; its
path from the vc port B to S_FN wants a register.

**Utilization by module** (ALMs needed, block-RAM blocks, DSP):

| module | ALMs | M10K | DSP | notes |
|---|---:|---:|---:|---|
| zseq (sequencer: transform, project, clip, setup) | 6,114 | 45 | 29 | the largest, 37% of the core |
| zgpu (rasterizer, tile memories, texture) | 3,333 | 113 | 21 | tile depth, colour and texels |
| zsnd (audio) | 2,600 | 16 | 0 | |
| zeta_top glue (movers, meter, bands, PCM) | 1,495 | — | — | |
| cram_fb + 2× cram_burst (PSRAM) | 876 | 8 | 0 | |
| zvm (CPU) | 839 | 97 | 3 | IMEM is 8,192 words |
| cart_loader, card_apf, zcard, glass shell | ~690 | 22 | 0 | |

**What this means for any candidate.**
- No candidate can buy block RAM. RAM blocks are 308 of 308.
- About 2,000 ALMs remain, and the fitter's comfort zone is smaller than that.
- So anything that stores state must count its bits, not estimate them. The
  cheapest win is one that removes *clocks*, not one that adds memory.

## 2. The geometry pipeline, stage by stage

The pipeline runs once per band. TILE_H is 32, so there are 9 bands of 32
rows.

1. **Display list and object fetch** (zseq S_DLN… and S_OLN… S_OT*). The
   sequencer walks the object list again for every band.
2. **Vertex** (S_VW…S_SY, S_R*, S_TW/S_TM). The transform runs through a
   2,048-vertex cache, then projection by the divider, then an int16 clamp.
3. **Face** (S_FW…S_FN). Fetch, cull and bin.
4. **Clip** (S_CL*). The near-plane polygon clipper.
5. **Gradient setup** (S_G*). The edge, depth and colour slopes.
6. **Handoff.** A one-deep triangle register, gated by tri_rdy. While the
   rasterizer is busy, the sequencer holds in S_FE (faces) or S_DLE
   (display list).
7. **Rasterizer** (zgpu S_WALK). One pixel a clock with flat shading. A
   texel ladder runs only for covered pixels.
8. **Write FIFO, then the band's colour to PSRAM** (cram_fb). Each band's
   flush rides the next band's clear.

## 3. The profile before B1

**The silicon meter** (games/tnd/tools/tnd_meter.py, song build), in clocks at each
route's worst frame:

| route (frame) | total | clr | walk | idle | stall | seq | blkd |
|---|---:|---:|---:|---:|---:|---:|---:|
| brawl (466) | **663,546** | 97,666 | 380,204 | 120,798 | 5,550 | 594,472 | 410,973 |
| tour (887) | **686,836** | 97,688 | 342,180 | 194,487 | 5,585 | 632,932 | 387,201 |

- clr, walk, idle and stall are the rasterizer's own states.
- seq means the sequencer is active.
- blkd means the sequencer holds a finished triangle that the rasterizer
  won't take yet.

Before B1, 30 of the brawl's 521 frames and 51 of the tour's 901 frames
were over the ceiling.

**The geometry census** (tools/geo_census.py, on the law), at brawl frame 466:
- 2,140 faces submitted, and 965 distinct triangles reached the rasterizer
  and covered pixels;
- 366,232 pixels walked, 162,834 covered.
- So the box walk landed on its triangle **0.44** of the time, and 0.44–0.52
  across the worst frames.

**Attribution of the walk** (tnd_meter walk, frame 466):

| object | walked pixels |
|---|---:|
| street | 151,534 |
| demon0 | 66,763 |
| ground | 65,280 |
| demon1 | 32,651 |
| demon2 | 29,017 |
| body | 14,699 |
| marker | 5,078 |
| display list | 1,210 |

**The verdict on the bottleneck.**

| suspect | finding | |
|---|---|---|
| **pixel fill** | 380k walk clocks, and the sequencer blocked 411k of the frame waiting on it | **dominant** |
| texture fetch | the ladder runs only for covered pixels | not a wall |
| external memory | stall is 5.5k clocks (<1%) | not a wall |
| transform, clip, setup | hidden behind the blocking | not a wall yet |

Within fill, more than half of the walk landed off the triangle.

## 4. B1: the span walk (accepted)

**Branch:** `frontier/span-walk`. Only one RTL file changes, silicon/zgpu.v.
The law, spec.py and the carts are untouched.

**The idea.** A triangle is convex, so each row's coverage is one interval.
For each row:

- **START.** Begin at the *anchor*, which is the previous row's first
  covered pixel (on the first row, the box corner).
- **SEEKL.** If the anchor is covered and its left neighbour is too, step
  left without drawing.
  - The left neighbour's coverage is read combinationally (e + edx), so the
    walk never steps out and back.
- **SEEKR or SEEKLU.** If the anchor is uncovered, the failing edges name
  the side to search:
  - an edge's function grows in the direction of its x step, and the sign
    of the area fixes the orientation;
  - if the failing edges disagree, or one of them cannot be fixed by any x
    step, the row is empty.
- **DRAW.** Draw left to right, and end the row at the first uncovered
  pixel (the early exit).
- **Degenerate triangles** (zero area) keep the box edge as their anchor.

**Why it is exact by construction.**
- Every pixel the walk visits is reached by the same accumulators stepped
  by the same adds. A left step is the inverse of a right step, and int64
  wraparound commutes.
- Each covered pixel commits exactly once, left to right, rows top to
  bottom. That is the order the law uses, and the order OBJ_LODSPAN's
  first-covered-pixel rule reads.
- Seeks run no texel ladder.

**Verification.**

| gate | result |
|---|---|
| cross, 12 frames, framebuffer and audio: glow, bunny, tex, lodspan, fabric, edged | **PASS** (all six) |
| routed cross: the whole brawl and tour routes on the TND song build (tools/route_cross.py) | **PASS**: 521 + 901 frames bit-equal, framebuffer and audio, every frame |
| CI gates on the branch (run 44700434813) | **PASS** |
| lint | 111 warnings, the baseline |

**Mutation witnesses.** Each mutation must make the cross fail.

| mutant | expected | result |
|---|---|---|
| M1: no left seek over uncovered pixels (the first cut) | fail | **FAIL on all four** (404 / 798 / 297 / 1,193 pixels) |
| M2: a one-pixel row starts the next row from the stale anchor | fail | **FAIL** on bunny (130) and lodspan (8, frame 7); glow and tex pass |
| M3: the left seek commits, drawing right to left | fail | **FAIL on all four** (37 / 81 / 130 / 15) |

**What M2 shows.** The one-pixel-row guard is witnessed, but only by the
carts that happen to produce one-pixel rows: bunny's slivers, and
lodspan's frame 7. A cart that drew no slivers would let a broken guard
through. The routed TND cross adds a fight's worth of slivers to the
evidence.

The first cut really was M1. Rows lying wholly left of the anchor, such as
a left-leaning sliver or the narrowing rows above a bottom vertex, were
lost, and the cross failed on all six carts until the direction-aware
seek went in.

**Measured** (silicon meter, the same routes and the same song build):

| | brawl before | brawl after | tour before | tour after |
|---|---:|---:|---:|---:|
| peak | 663,546 | **551,442** | 686,836 | **543,552** |
| median | 526,795 | **437,528** | 463,398 | **377,601** |
| frames over 90% | 30 | **0** | 51 | **0** |
| walk at the peak | 380,204 | 154,261 | 342,180 | 193,194 |
| blkd at the peak | 410,973 | 211,914 | 387,201 | 243,860 |

- The peak frames moved: brawl 466 → 226, tour stayed at 887.
- The worst frame is now 85% of the frame (77% of the 720k clocks at the
  brawl, 75% at the tour).

**Physical cost** (CI fit run 44700434784, on the branch):

| | build 105 | with B1 | change |
|---|---:|---:|---:|
| ALMs | 16,390 (89%) | 16,743 (91%) | **+353** |
| zgpu ALMs | 3,333 | 3,812 | +479 (the fitter re-packs the rest) |
| registers | 19,728 | 19,847 | +119 |
| M10K | 308 | 308 | 0 |
| DSP | 56 | 56 | 0 |
| core-clock setup slack, worst corner | +2.586 ns | +2.207 ns | still met |

Most of the cost is the left neighbour's three 64-bit edge sums, plus the
row-restart multiplexers. **The trade:** 2% of the ALMs bought 112k clocks
at the brawl's worst frame and 143k at the tour's.

## 5. The profile after B1: where the frame goes now

**The sequencer's state histogram.** The harness samples zseq's state every
clock, enabled by `ZETA_SEQHIST=1` in silicon/server.cpp. Nothing is added
to the bitstream.

| brawl frame | total | face-hold | dl-hold | clip | vertex | gradient | face | obj/fetch | idle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 226 | 551,442 | 212,864 | — | **117,130** | 76,925 | 33,250 | 31,825 | 25,824 | 53,605 |
| 400 | 491,664 | 163,176 | 98,133 | 5,078 | 61,690 | 46,620 | 37,297 | 23,127 | 53,248 |
| 466 | 514,470 | 164,934 | 98,632 | 7,017 | 61,854 | 45,815 | 38,093 | 23,183 | 69,127 |

**Reading it.**
- **The sequencer and the rasterizer seem to take turns.** At frame 226 the
  sequencer holds a finished face for 213k clocks, while the rasterizer
  sits in S_WAIT for 246k (the meter's "idle").
  - **This reading was wrong in an important way; §9 corrects it.** The
    holding and the starving happen in *different bands*, so a queue cannot
    trade one against the other.
- **Clipping is the new heavy stage when the camera is near the street.**
  At frame 226 it costs 117k clocks, against 5–7k at 400 and 466.
- **dl-hold (98k) is waiting on the band clear, and a probe shows it.** The
  number was close to the clear's 97.7k, but a number that fits is not
  evidence. So the harness now cross-tabulates each hold state against the
  rasterizer's state on the same clock:

| frame | hold | rasterizer clearing | rasterizer walking | rasterizer waiting |
|---|---|---:|---:|---:|
| 226 | face-hold (S_FE) | **94,468** | 117,409 | 987 |
| 466 | dl-hold (S_DLE) | **97,538** | 671 | 423 |
| 466 | face-hold (S_FE) | 0 | 163,591 | 1,343 |

  In every band the sequencer gets its first triangle ready, then sits out
  the whole clear. The clear can't be shortened cheaply (B4), but the
  sequencer could *work through it* if it had somewhere to put triangles.
  That is B2.
- **The active work per face is about 85 clocks.** At frame 466 the vertex,
  face, gradient, clip and fetch states total ~182k for 2,140 submitted
  faces.
- **Doubling the faces adds roughly 180k clocks of sequencer work.** Most of
  that is *not* hidden, so 2,000 useful triangles cannot be reached with B1
  alone. This is an estimate and must be measured (C1).

### Extrapolating: what 2,000 would cost after B1

The census ran on every frame of both routes (on the law). Each frame's
census counts were then regressed against that frame's metered silicon
clocks with B1 in place.
- **Fitted:** 1,420 frames (title frames under 50 triangles left out).
- **Model:** linear least squares.
- **Fit quality:** residual σ ≈ 19.8k clocks, worst residual 112k.

| term | clocks |
|---|---:|
| fixed: clear, bands, CPU, audio | 117,065 |
| per **submitted face** | **80.1** |
| per drawn triangle | 30.4 |
| per covered pixel | 1.1 |

At today's ratios (2.34 submitted faces per drawn triangle, a median of 172
covered pixels per triangle):

| drawn triangles | predicted clocks | vs the 648k ceiling |
|---:|---:|---|
| 965 (brawl peak) | 514,562 | fits |
| 1,229 (the most either route drew: tour 692) | metered 510,678 | fits |
| 1,500 | ~735,000 | **over** |
| 2,000 | ~941,000 | **over by ~45%** |

**What this says.**
- After B1 the face term dominates. Each submitted face costs ~80
  sequencer-coupled clocks, whether or not it is drawn, and every visible
  triangle costs 2.34 faces.
- **So 2,000 needs two things,** and B1 gives neither:
  1. the sequencer's cost per face must roughly halve, through overlap (B2)
     and cheaper per-band face work (B3);
  2. or fewer faces must be submitted per triangle drawn.
- **This is an extrapolation of a linear fit,** outside the range it was
  measured on. It says which term to attack. It does not certify a number:
  C1, a metered scene with 2,000 triangles, remains the measurement.

## 6. The ALM ledger after B1

- **Headroom left:** 1,737 ALMs (91% used).
  - B2 in MLAB (~280 ALMs plus control) would leave about 1,400.
  - Every further candidate has to be paid for in that same currency.
- **The closure-phase rule still holds:** ALMs are scarce, so a candidate
  wins by removing clocks per ALM, not by adding features.

## 7. The candidate matrix

Clock figures are at the route peaks unless stated otherwise.

| # | candidate | target | measured or expected gain | cost | disposition |
|---|---|---|---|---|---|
| B1 | **span walk**: anchor, seek, draw, early exit | fill | **measured:** −112k brawl peak, −143k tour peak | +353 ALMs, no RAM | **accepted** |
| B3 | **fast clipper multiply**: one inferred product, one beat | the geometry pass, on clip-heavy frames | **measured:** −42k (brawl 226), −28k (tour 887); small elsewhere | +4 DSP, **−47 ALMs**, −232 registers | **accepted** |
| — | radix-4 clipper divide | the same | **measured:** a further −20k (brawl 226), −13k (tour 887) | +1,019 ALMs fitted alone | **rejected**: the dear half of the first B3 (§10) |
| B2 | **triangle queue**, 32 deep in MLAB | the sequencer's holds inside band 0 | **measured:** −28k on the *average* frame, −30k at the peaks | +422 ALMs fitted alone (+237 in the stack), no M10K | **accepted** |
| — | early row exit only | fill | walk ×0.81 | small | **rejected**: B1 includes it |
| — | serpentine walk | fill | walk ×0.63 (crude model) | small | **rejected**: breaks OBJ_LODSPAN's left-to-right order, so it changes the law |
| — | deeper queue (64 to 2,048) | handoff | **measured:** 3k more at most | 280 ALMs per doubling | **rejected**: depth is not the limit (§9) |
| B6 | radix-16 projection divider (two radix-4 stages a beat) | the geometry pass: 55k of divides every frame | **measured:** −23k on every frame (brawl peak 483k → 460k) | **+986 ALMs: 17,919, 97%**; slack +1.960 ns | **rejected**: exact, but it does not fit this device (§13) |
| B4 | hide the band clear | 97.7k every frame, all of it rasterizer-bound | up to ~90k | per-pixel valid bits would need RAM, which is full | **deferred**: no RAM to pay for it |
| B5 | DIV=6 core clock (51.84 MHz) | everything | +20% clocks a frame | one register on the vc → S_FN path, plus timing closure at 93–94% ALMs | **deferred**: orthogonal, and harder now that the device is fuller |
| B7 | overlap the geometry pass with rasterizing (frame pipelining) | the structure itself (§9) | large: up to the whole geometry pass | a second vertex cache and bin store; RAM is full | **rejected for this device** unless RAM is freed |
| C1 | stress scene: TND with a fourth demon, metered | measurement | **done** (§14): the object list and the vertex cache bind before the clock does | a build flag, no silicon | **measured** |
| B8 | a longer object list (64 → ~100) and a larger vertex cache | the two limits C1 found | lets the scene grow past one more demon | a law change (OL_MAX), registers for the list, and M10K for the cache, which is full | **deferred**: needs RAM freed first |
| — | texture cache or wider texel fetch | texture | none at present | RAM | **rejected for now**: the texel ladder is not a wall |
| — | more PSRAM bandwidth | memory | none at present | | **rejected for now**: stall is under 1% |

### B2: counting the bits (written before it was built)

One triangle crossing the zseq → zgpu port is **546 bits**:

| field | bits |
|---|---:|
| tx/ty × 3 (36 each) | 216 |
| tc0 | 51 |
| colour slopes (6 × 26) | 156 |
| tz0 + tzx + tzy | 68 |
| tri_id | 16 |
| t_tex, tint (15+1), oid (8), otint, span, page (5), blend, alpha (5), add | 39 |

**Two ways to store it:**
- **As registers,** a 2-deep queue is 1,092 flip-flops: about 550 ALMs on a
  core at 89%. **Too dear.**
- **As MLAB** (LUTRAM built from ALMs, 32 × 20 bits each), 546 bits is 28
  columns, so one 32-deep queue is about 28 MLABs, roughly **280 ALMs, with
  no M10K at all**.
  - It needs `ramstyle = "MLAB"`.
  - The map report must confirm the queue landed in MLAB, per entity.

**Order is preserved, so the law is untouched.** The rasterizer sees the
same triangles in the same order. One thing changes in zeta_top: a band
ends only when the sequencer is done, the queue is empty, and the
rasterizer is ready.

## 8. Keeping a known-working Pocket build

- `main` is untouched: build 105, last fit 44698703119.
- build/pocket holds the verified column.
- Nothing merges until the user has seen it on glass and decides.

**The branches:**

| branch | contents | staged for glass |
|---|---|---|
| `frontier/span-walk` | B1 | build/frontier-b1 |
| `frontier/tri-queue` | B1 + B2 | build/frontier-b2 |
| `frontier/clip-fast` | B1 + B3, plus the bigclip cart | build/frontier-b3 |
| `frontier/stack` | B1 + B2 + B3 | build/frontier-stack |

## 9. B2: the triangle queue, and what it taught

**What it is.** A 32-deep, 546-bit queue in zeta_top between zseq and zgpu
(`frontier/tri-queue`).
- The rasterizer sees the same handshake as before (ready observed, go one
  clock later), now driven from the queue's head.
- The sequencer's ready is the queue's, with one slot kept in hand for the
  write in flight.
- A band ends when the rasterizer is idle *and* nothing is queued or in
  flight.
- The law is untouched: the same triangles in the same order.

**The prediction was wrong.** §5 bounded the gain at about 200k, by taking
min(sequencer hold, rasterizer idle) at frame 226. The measured gain at
that frame is 30k.

**Why: depth is not the limit.** Queue depth was swept in simulation, with
nothing else changed:

| depth | brawl 226 | brawl 466 |
|---:|---:|---:|
| 1 (B1, no queue) | 551,442 | 514,470 |
| 32 | 521,589 | 485,766 |
| 64 | 518,663 | 475,018 |
| 256 | 518,583 | 470,981 |
| 2,048 | 518,583 | 470,981 |

With an unlimited queue the sequencer is never blocked, and it finishes
the frame's work in 286k clocks. The frame is still 518k.

**The per-band profile shows the real structure.** The harness now reports
what each band waits on, and zseq's state histogram per band. Frame 226,
with the 32-deep queue:

| band | band clocks | sequencer busy | rasterizer walking | vertex | clip | face + gradient |
|---:|---:|---:|---:|---:|---:|---:|
| **0** | **231,648** | 231,647 | 10,192 | 76,925 | 117,130 | 17,928 |
| 1 | 29,155 | 12,942 | 18,160 | 0 | 0 | 1,988 |
| 2 | 27,638 | 13,057 | 16,636 | 0 | 0 | 1,988 |
| 3 | 28,453 | 23,218 | 17,412 | 0 | 0 | 2,733 |
| 4 | 38,180 | 37,095 | 26,852 | 0 | 0 | 9,173 |
| 5 | 32,979 | 32,727 | 20,201 | 0 | 0 | 12,155 |
| 6 | 31,933 | 31,932 | 18,937 | 0 | 0 | 11,422 |
| 7 | 24,967 | 24,574 | 13,865 | 0 | 0 | 4,544 |
| 8 | 34,515 | 22,812 | 12,006 | 0 | 0 | 3,144 |

- **Band 0 is the geometry pass for the whole frame.** Every vertex is
  transformed and every face clipped and binned there. The rasterizer has
  only band 0's own triangles to draw, so it waits.
- **Bands 1–8 replay the bins.** The sequencer's own work is 2–12k a band,
  and the rasterizer is the limit (the clear's 10.8k, plus the walk).
- **So a frame is the sequencer's pass plus eight rasterizer-bound bands,**
  on top of the VM's 31–44k. The holding and the starving that §5 counted
  sit in different bands, which is why a queue cannot trade them.
- **The meter's "idle" misleads.** It is "rasterizer in S_WAIT", counted
  across the whole frame, the VM's run included. It does not mean a queue
  could have fed it.

**What B2 does buy.** It recovers the sequencer's holds inside band 0, and
its first-triangle wait for each clear. That is worth about 28k on the
average frame, not only at the peaks:

| route | mean, B1 | mean, B1+B2 | peak, B1 | peak, B1+B2 |
|---|---:|---:|---:|---:|
| brawl | 430,349 | 400,531 | 551,442 | 521,589 |
| tour | 416,340 | 388,736 | 543,552 | 516,473 |

**Verification.**
- Cross bit-equal on the six stress carts.
- Routed cross bit-equal on all 521 + 901 TND frames.
- CI gates green.
- Lint at the baseline.

**Physical cost** (fit 44730285068):

| | B1 | B1 + B2 | change |
|---|---:|---:|---:|
| ALMs | 16,743 (91%) | 17,165 (93%) | **+422** |
| ALMs used for memory | 190 | 470 | +280 |
| M10K | 308 | 308 | 0 |
| DSP | 56 | 56 | 0 |
| core-clock setup slack, worst corner | +2.207 ns | +2.506 ns | still met |

The queue landed in MLAB as written: memory ALMs rose by exactly 280.

**Mutation witnesses.**

| mutant | result |
|---|---|
| Q1: the band ends with triangles still queued | **FAIL on all four carts** |
| Q2: flags read live from zseq, not from the queue | **FAIL** on glow and tex; bunny and fabric pass |
| Q4: the queue never says full | **FAIL on all four** |
| Q5: the pop is not guarded against the go in flight | **FAIL on all four** |
| Q3: the pick id read live (cur_tri), not from the queue | survives the four carts; **FAIL on pickfloor (new)** |

**The gap Q3 found, and the cart that closed it.** Q3 survived pick,
watched, vessel and banked, and pick.zol re-aimed at a display-list
triangle.
- **Why it survived.** Those carts pick small triangles that the rasterizer
  takes the moment they are offered. An id read at that moment is the same
  whether it rode in the queue or was read off the sequencer's counter.
- **What waits is the floor.** It is the first mesh in the list, so every
  band offers its triangles while the rasterizer is still clearing.
- **`carts/witness/pickfloor.zol`** is pick.zol with the crosshair started on the
  floor at (160, 250). It crosses bit-equal, and Q3 fails it at frame 1 by
  420 pixels. It is a suite claim now, so it is a standing gate.

## 10. B3: the clipper's arithmetic

**What was there.** For each coordinate of each plane crossing, the clipper
computed va + (vb − va)·da / (da − db) one bit a clock: 33 beats of
shift-and-add, then 33 of restoring divide. It was written when the device
had no DSP block to spare; it now has ten.

**What it cost.** The band profile at brawl frame 226 (all of it in band 0):

| state | clocks |
|---|---:|
| S_CLM (multiply) | 43,164 |
| S_CLDV (divide) | 43,164 |
| the rest of the clipper | 30,802 |

That is 436 crossings × 3 coordinates × 66 beats = 86,328.

**The first cut** did both halves:
- **Multiply, two beats:** four hand-split partial products (27×27, 27×23,
  6×27, 6×23), registered, then summed modulo 2^82.
- **Divide, seventeen beats:** the same restoring quotient in radix 4:
  sixteen two-bit beats, then one radix-2 beat for the odd 33rd bit.

It was exact and it measured as predicted (47 beats saved per coordinate):

| frame | B1 | B1 + first-cut B3 | saved | predicted |
|---|---:|---:|---:|---:|
| brawl 226 | 551,442 | 489,996 | **61,446** | 61,476 |
| tour 887 | 543,552 | 502,371 | **41,181** | 41,172 |
| brawl 466 (little clipping) | 514,470 | 510,485 | 3,985 | — |

**But its fit came back at +829 ALMs,** four times the estimate. Two
experiment branches split the cost by building each half alone
(`exp/clip-m`, `exp/clip-d`; neither is for merging):

| variant | zseq ALUTs | ALMs | registers | DSP | slack |
|---|---:|---:|---:|---:|---:|
| B1 baseline | 9,403 | 16,743 | 19,813 | 56 | +2.207 ns |
| multiply alone, as one inferred product | **9,376** | **16,696** | **19,581** | 60 | +2.014 ns |
| radix-4 divide alone | 11,418 | 17,762 | 19,701 | 56 | +1.735 ns |
| both (the first cut) | 10,994 | 17,572 | 19,805 | 60 | +2.396 ns |

- **The multiply is free.** As a single inferred product it is *smaller*
  than the shift-and-add it replaces, and it is 32 of the 47 beats.
- **The radix-4 divide is the dear half:** about 1,000 ALMs for the
  remaining 15 beats.

**The final form** (`frontier/clip-fast`, silicon/zseq.v only): the multiply
in one beat, `cl_mac <= cl_mul * cl_dam`, taken modulo 2^82 exactly as the
82-bit accumulator took it. The divide stays serial.

| frame | B1 | B1 + final B3 (from the stack, §11) |
|---|---|---|
| brawl 226 | 551,442 | −42k of the first cut's −61k |
| tour 887 | 543,552 | −28k of the first cut's −41k |

**Verification of the final form.**
- Cross bit-equal on nearclip, bigclip, hall and tex (40 frames each).
- Routed cross bit-equal on all 521 + 901 TND frames (on the stack).
- Lint at the baseline.
- Fit 44747000736: 16,696 ALMs (90%), DSP 60, slack +2.014 ns.

**Mutation witnesses, and the hole they found in the suite.** The first
cut's mutants were where the hole showed:

| mutant (first cut) | nearclip | bigclip (new) |
|---|---|---|
| C1: a partial product one bit off | **FAIL** | |
| C2: the divide one beat short | **FAIL** | |
| C3: the digit never reaches 3 | **FAIL** | |
| C4: the top partial product (6×23) dropped | survives | **FAIL** (85,369 px) |
| C5: the high-multiplier partial (6×27) dropped | survives | **FAIL** (11,270 px) |
| C6: 3·den narrowed to 52 bits | survives | survives: **equivalent** (den ≤ 2^50) |

- **The suite never reached the top of the clipper's range.** nearclip's
  tiles are 2 units wide, so every crossing it makes is small arithmetic.
  The wide end of the old serial datapath was just as unwitnessed.
- **`carts/witness/bigclip.zol` closes that.** It is the same checker with tiles
  6,000 units wide, so adjacent vertices differ by more than 2^27 in view
  space, and the tiles cross all five planes at once. It is a suite claim
  now, so it is a standing gate.

The final form's own mutants are all killed:

| mutant (final form) | nearclip | bigclip |
|---|---|---|
| M1: the multiplier loses its high six bits | survives | **FAIL** (85,050 px) |
| M2: the distance loses its high 23 bits | **FAIL** | **FAIL** |
| M3: the product kept to 64 bits | survives | **FAIL** (81,635 px) |
| M4: the product kept to 72 bits | survives | **FAIL** (7 px, at frame 1) |

M4's margin is thin: products past 2^72 are rare even in bigclip.

## 11. The stack: B1 + B2 + B3

Branch `frontier/stack`, with B3 in its final form. Both routes cross
bit-equal on every frame.

| | build 105 | B1 | B1+B2 | **stack** | stack with the first-cut B3 |
|---|---:|---:|---:|---:|---:|
| brawl peak | 663,546 | 551,442 | 521,589 | **483,091** | 481,842 |
| brawl mean | — | 430,349 | 400,531 | **398,562** | 397,640 |
| tour peak | 686,836 | 543,552 | 516,473 | **488,429** | 482,273 |
| tour mean | — | 416,340 | 388,736 | **382,700** | 379,920 |
| frames over 480k (brawl / tour) | — | 144 / 286 | 10 / 48 | **1 / 37** | 1 / 22 |

- B2 and B3 are complementary: B3 lowers the clip-heavy frames, and B2
  lowers every frame.
- The stack's worst frame is 68% of the 720k frame and 75% of the ceiling.
- Giving up the radix-4 divide costs 1k at the brawl peak and 6k at the
  tour peak.

**Physical cost** (fit 44747007080):

| | build 105 | B1 | B1+B2 | B1+B3 | **stack** | first-cut stack |
|---|---:|---:|---:|---:|---:|---:|
| ALMs needed | 16,390 (89%) | 16,743 (91%) | 17,165 (93%) | 16,696 (90%) | **16,933 (92%)** | 17,286 (94%) |
| ALMs in final placement | 17,426 | 17,757 | 17,999 | 17,648 | **17,855** | 18,056 |
| combinational ALUTs | 26,336 | 26,575 | 26,886 | 26,549 | **26,397** | 27,139 |
| registers | 19,694 | 19,813 | 19,979 | 19,581 | **19,787** | 19,765 |
| DSP | 56 | 56 | 56 | 60 | **60** | 60 |
| M10K | 308 | 308 | 308 | 308 | **308** | 308 |
| core-clock setup slack, worst corner | +2.586 ns | +2.207 ns | +2.506 ns | +2.014 ns | **+2.468 ns** | +2.571 ns |

**Reading the table.**
- **The whole stack costs 543 ALMs** over build 105 and takes the worst
  frames from 664k / 687k to 483k / 488k.
- **Costs do not add cleanly.** B2 alone reads +422 ALMs over B1, but the
  stack is only +237 over B1+B3. The fitter packs differently as the
  design changes, so a fit says whether a configuration fits; it prices a
  single candidate only roughly.
- **The device is close to physically full.** Final placement uses 17,855
  of 18,480 ALMs. The 92% figure counts on about 900 ALMs the fitter
  estimates it could recover by packing more densely.

**Staged for glass** (each is build/pocket's cart with a different core):

| directory | core |
|---|---|
| build/pocket | build 105, the known-working one |
| build/frontier-b1 | B1 |
| build/frontier-b2 | B1 + B2 |
| build/frontier-b3 | B1 + B3 (final form) |
| build/frontier-stack | B1 + B2 + B3 (final form) |

## 12. The cost model on the stack

The same regression as §5 (1,420 frames, census against metered clocks),
on the final stack. Residual σ ≈ 13.9k, worst 78k.

| term | after B1 | on the stack |
|---|---:|---:|
| fixed | 117,065 | 97,175 |
| per submitted face | 80.1 | 70.0 |
| per drawn triangle | 30.4 | 43.6 |
| per covered pixel | 1.1 | 1.1 |

At TND's mix (2.34 faces and 172 covered pixels per drawn triangle), one
drawn triangle costs about **394 clocks**: 164 for its faces, 44 for
itself, 186 for its pixels.

| ceiling | clocks | drawn triangles it holds |
|---|---:|---:|
| 43.2 MHz, 90% | 648,000 | about 1,400 |
| 51.84 MHz, 90% (not closed) | 777,600 | about 1,730 |
| needed for 2,000 | about 885,000 | |

**What would close the gap to 2,000.**
- The clock alone is not enough: it reaches about 1,730.
- The remaining 14% has to come out of the per-triangle cost. The
  candidates are the projection divides (B6) and the clear (B4).
- The alternative is content that submits fewer faces per triangle drawn.
  Culling earlier would cut the 164-clock face share.
- All of this is extrapolation. C1 measures it.

## 13. B6: the radix-16 projection divider (rejected)

Every projected vertex pays three divides (w, x, y) of nine beats each on
one shared radix-4 divider: 55k clocks of the TND brawl's frame 226, in
band 0. A second radix-4 stage in the same beat makes it radix 16: five
beats a divide, and seven for the gradient ladder where it took thirteen.

- **Exact.** Crossed bit-equal on bunny, tex, nearclip, bigclip, lit and
  glow, and on the whole TND brawl route (521 frames).
- **Measured.** The brawl peak goes from 483,091 to 460,272, and the median
  from 405,868 to 382,519: about 23k on every frame.
- **Fitted** (run 44756570679, on top of the stack):

| | stack | stack + B6 |
|---|---:|---:|
| ALMs needed | 16,933 (92%) | **17,919 (97%)** |
| zseq combinational ALUTs | 9,205 | 11,143 |
| core-clock setup slack, worst corner | +2.468 ns | +1.960 ns |

- **Rejected.** 23k clocks is 5% of a frame. A thousand ALMs is more than
  everything else in the stack put together, and it takes the device to
  97%.
- **The estimate was wrong again, the same way.** I guessed about 100 ALMs
  for three more subtractors and a multiplexer; the clipper's radix-4
  divide was guessed at 200 and fitted at 1,019. Divider stages cost about
  a thousand ALMs each on this device, for reasons the reports kept so far
  do not show. The map report is the place to look before anyone tries a
  third.

The branch `exp/div16` holds it, for a device with room.

## 14. C1: the stress scene

**The method.** `TND_STRESS=n` is a local build flag (like `TND_OMIT`). It
lists n extra demons, each a render-only clone of a real one in its pose,
standing a stride beside it. No game state changes, so a route plays
identically and each frame compares one for one with the unstressed
build. The stressed brawl crosses bit-equal (300 frames).

**One extra demon** (measured on the stack, brawl route):

| | TND | TND + 1 demon | change |
|---|---:|---:|---:|
| objects listed (of 64) | 49–51 | **61–63** | +12 |
| faces submitted | 2,136 | 2,510 | +374 |
| vertices transformed (frame 359, of 2,048 cached) | 1,657 | 1,911 | +254 |
| drawn triangles (frame 359) | 933 | 1,128 | +195 |
| frame clocks, median over the route | — | — | **+32,254** |
| frame clocks, worst case | — | — | +44,755 (frame 359) |
| brawl peak | 483,091 | 513,075 | still under the 648k ceiling |

**What it shows.**
- **Geometry scales linearly, with no cliff.** One demon is about 32k
  clocks: 86 clocks per submitted face, 165 per drawn triangle. Demon
  triangles are small, so they cost less than the route average of 394.
- **On clocks alone there is room for about four more demons.** The
  ceiling has 135k of headroom at the stressed peak. That would put the
  fight near 1,900 drawn triangles.
- **Two structural limits bind first.**
  - **The object list holds 64.** The fight lists 49–51 and a demon is 12
    parts, so exactly one more fits. A second cannot be listed at all.
  - **The vertex cache holds 2,048.** The fight transforms 1,657 and a
    demon is 254, so the cache overflows midway through the second extra
    demon. Past that, an object is re-transformed in every band.
- **So the answer to the 2,000 question has changed shape.** After the
  stack, clocks are no longer what stops TND's combat scene from doubling.
  The object list and the vertex cache are. Both are memory, and block RAM
  is full (B8).

## 15. B5: the 51.84 MHz clock (fitted, and witnessed on the Pocket)

Branch `frontier/div6`. Six clocks a pixel where there were five: the
frame is 864,000 clocks where it was 720,000, and the 90% ceiling 777,600
where it was 648,000. Staged for glass in build/frontier-div6.

**The PLL.** The old notes said the faster clock "needs the second PLL",
and a first timing-only fit confirmed where that came from: with the core
moved to 51.84 MHz the fitter rejects the audio output's 12.282352 MHz as
illegal. One PLL does it at a different VCO, 51.84 × 23 = 1192.32 MHz:

| output | divider | frequency |
|---|---:|---|
| core | 23 | 51.84 MHz |
| dot clock | 138 | 8.64 MHz |
| audio | 97 | 12.291958 MHz: 0.033% from 12.288 (the 12.282352 it replaces is 0.046% off) |

**What followed the clock.**
- zeta_glass's DIV goes 5 → 6. Everything it times was already written in
  DIV: the dot strobe, the scanout's line bursts, and the audio strobe
  (180 × DIV = 1,080 clocks a sample).
- The budget gate's frame is 864,000 clocks.
- The PSRAM's latency is a clock count and needed no change. Its pins meet
  timing with about 5 ns to spare.

**Timing closure.** The CI's failing-fit testimony was changed to tally
every violated path by family (it printed three paths a corner). Each fit
then named the next layer:

| fit | worst setup slack | families it named | the fix |
|---|---:|---|---|
| 1 | −1.835 ns | the rasterizer's box test (218 paths) | the box extents take a register: one clock a triangle |
| | | the edge seed's multiply (574) | its operands take a register: no extra clocks |
| | | the scanout compositor's lerp (8) | the winning rectangle takes a register |
| 2 | −1.625 ns | the audio mixer's sixteen-way sum (800) | four partial sums registered; the sample lands a clock later |
| 3 | −0.595 ns | the vertex rotation (719) | the four products registered: six clocks a vertex |
| | | the blend into the tile's colour (37) | the colour to write takes a register |
| **4** | **+0.901 ns** | none | **every corner met** |

**The fit** (run 44783525113):

| | the stack at 43.2 MHz | B5 at 51.84 MHz |
|---|---:|---:|
| ALMs needed | 16,933 (92%) | 16,962 (92%) |
| DSP | 60 | 60 |
| setup slack, slow 85C / 0C | +2.468 ns worst | +0.901 / +0.954 ns |
| hold slack, worst (fast 0C) | — | +0.089 ns |

**Verification.**
- Every fix crossed bit-equal on the stress carts as it went in. The last
  set passes on glow, bunny, tex, lodspan, nearclip, bigclip, lit, fabric,
  vessel, banked and pickfloor.
- Audio: sample streams bit-equal on choir, voice, vessel, tnd, tex, pulse
  and band (40 frames each).
- The glass gate passes at six clocks a pixel (fade, tex, vessel).
- TND's brawl route crosses bit-equal, all 521 frames.

**What it buys TND** (brawl route, silicon meter):

| | the stack, 43.2 MHz | B5, 51.84 MHz |
|---|---:|---:|
| peak, clocks | 483,091 | 494,240 |
| the frame | 720,000 | 864,000 |
| peak as a share of the frame | 67% | **57%** |
| headroom under the 90% ceiling | 164,909 | **283,360** |

The pipeline registers cost about 11k clocks a frame. The clock gives
144k. By the stress scene's measure (§14, about 32k a demon) the headroom
is worth nearly four more demons than before, if the object list and the
vertex cache let them in.

**WITNESSED ON THE POCKET (2026-11-20).** The film, the shelf and TND ran
on the 51.84 MHz core with the save intact. The player's report: it
"plays a lot smoother", and the first SSS followed.
- The PSRAM pair holds at the faster clock, and the audio is right.
- **"Smoother" is a finding against the meter.** The brawl and tour routes
  showed no frame over the ceiling on the 43.2 MHz stack, so real play
  reaches heavier frames than either route does. The routes are scripted
  pads, and a player's fight is not. The meter is owed a route recorded
  from real play (the pad-log tape, `zeta sd witness --tape`), and until
  it has one, "no frames over the ceiling" describes the routes only.
- **(Later the same day: it got one, and this inference did not hold.
  See §18. Real play peaked 5% above the brawl route, nowhere near
  either clock's ceiling.)**

## 16. Past 51.84 MHz: where the clock stops today (measured, deferred)

Two timing-only fits of the unchanged RTL, to find the next wall
(`exp/div7-timing`, `exp/div8-timing`; nothing merged, nothing on glass).

| | clocks a pixel | frame, clocks | worst slow-corner setup | result |
|---|---:|---:|---:|---|
| 51.84 MHz (main) | 6 | 864,000 | +0.901 ns | closes |
| 60.48 MHz | 7 | 1,008,000 | −1.477 ns | fails |
| 69.12 MHz | 8 | 1,152,000 | −3.020 ns | fails |

Both fit in the same logic (16,977 and 16,974 ALMs, 92%), and the fast
corners pass with more than 2 ns to spare. The slow corners are the wall.

**What stands between here and 60.48 MHz** — three families:

| Worst | Paths | From → to | What it is |
|---:|---:|---|---|
| −1.477 ns | about 750 | program data memory → the sequencer's `nlev`, `fcached` | a block-RAM read used the same clock it arrives, through the level and fit logic |
| −1.134 ns | 32 | `cram0_dq`, `cram1_dq` pins → the burst reader's `r_data` | **the frame memory's own access time** |
| −1.088 ns | 16 | texture memory → `s2_col` | a block-RAM read into the texel's colour |

- The first and third are the kind §15 closed: register the read, pay a
  beat. The sequencer's is on the geometry pass, so the beat is paid per
  vertex and per object.
- **The second is not logic.** The PSRAM is constrained at 9.0 ns from
  its clock to valid data. At 60.48 MHz that leaves 7.5 ns of a 16.5 ns
  period for the board, the pin and the route. Closing it needs the
  capture moved (a phase-shifted clock, or a fast input register and a
  re-timed burst), and that is a change only glass can witness.

At 69.12 MHz the rasteriser's own arithmetic joins them (`gg_sel` → `gm`,
`cacc` → `rr0`, `eacc` → `px`), and the glass's line buffer. That is a
redesign of the pixel pipeline, not a round of registers.

**Disposition: deferred, not rejected.** 60.48 MHz is one round of
registers and one change to the frame memory's capture away, for a sixth
more clocks a frame. Nothing measured asks for them yet: TND's heaviest
scripted frame uses 58% of today's frame. The first tapes of real play
(§15's finding) decide whether this is worth its glass risk. 69.12 MHz
is rejected for this pipeline.

## 17. The device was fuller than its headline, and B9: the event list as memory

**The recorder's fit failed** (`platform/tape`, 01e4b1d): −0.184 ns in the
slow corners, six paths, all `cram0_dq` → `r_data`, the frame memory's
read capture. The recorder is 194 ALUTs and 191 registers. It should
have had room.

**It did not, and the headline hid it.** Quartus's "Logic utilization"
is not what is placed. It is *needed* = placed − recoverable by dense
packing + unavailable, and the middle term is a guess:

| Fit | placed (A) | recoverable (B) | headline |
|---|---:|---:|---:|
| main, 1cafa9c | 17,717 | 1,276 | 16,962 (92%) |
| + the recorder | 17,960 | 220 | 18,273 (99%) |

Placement grew by 243. The headline grew by 1,311: when the fitter had
to pack densely, most of the ALMs it had promised were not there (and
under timing pressure it duplicated logic: `zseq` went from 9,901 ALUTs
to 11,197 with its source unchanged). The device holds 18,480. Main was
96% placed while it read 92%.

**From here on a fit is quoted with both numbers.**

**A fix that did nothing.** `FAST_INPUT_REGISTER` on the 32 frame-memory
data pins, to take that path out of the fitter's hands. Quartus ignored
it (warning 176250) and the refit was identical to the picosecond; the
same on the 60.48 MHz experiment. The capture register sits inside
`cram_burst`'s state machine. Pinning it needs a dedicated register and
a re-timed burst: a glass change, not an assignment. Reverted.

**B9: the audio event list as two memories (fitted; not yet on glass).**
Looking for room in `zsnd` (2,400 ALMs, 3,669 registers) found that the
voices were not the cost. The event list, one array read at `1+2p` and
`2+2p` in the same clock, had never become a memory: the map report
lists `evm~N` as registers, with two wide multiplexers to read them. An
event's two words are read together and written apart, so each now has
its own MLAB (`evm0`, `evm1`).

| | main | B9 |
|---|---:|---:|
| `zsnd` registers | 3,669 | **1,133** |
| `zsnd` placed, ALMs | 2,827 | **1,592** |
| design placed (A) | 17,717 | **17,252** |
| headline | 16,962 | **16,318 (88%)** |
| worst slow-corner setup | +0.901 ns | +0.640 ns |

- No behaviour changes: lint at 111; choir, voice, band, pulse and
  vessel cross bit-equal for 40 frames, picture and sample stream (band,
  pulse and vessel drive events).
- `zseq` spread into the room (placed 6,627 → 7,156 with 680
  recoverable), so the design gave back 466 placed ALMs where `zsnd`
  alone gave 1,235.
- **WITNESSED ON THE POCKET (2026-11-20, build 106):** TND's sound is
  right, by ear, with the event list in its two memories. Build 106 is
  B9 plus the recorder: 17,212 ALMs placed (headline 16,968), worst
  slow-corner setup +0.795 ns.

**Still in block RAM for no reason:** the sixteen wave tables are 2,048
bits each and sit in sixteen M10K blocks (of 308, all used). One merged
table would need four. That is a serial mixer, and it is the next place
to look when block RAM is what is short.

## 18. The first tape of real play, costed (2026-11-20)

§15 ended on a debt: the meter had only scripted routes, the player had
felt 51.84 MHz "a lot smoother" where the routes showed no frame over the
ceiling at 43.2 MHz, and so "real play reaches heavier frames than either
route does". The recorder (build 106) paid the debt the same day. The
conclusion did not survive it.

**The session:** 3 m 33 s of TEAR NOT DEMON on the Pocket, launched from
the Pocket's menu, the film in front. 12,776 frames, 1,397 changes of the
pad. Replayed on the law from the save it started with, it leaves the
save the Pocket was left with and ends where the player quit, on the
title. (The save did not change in this session, so that gate was weak;
see PLATFORM.md.)

**Costed** on the RTL's own meter, every frame, in 54 parallel windows
each started from the law's state (`zeta profile`, 17 m 42 s; about two
hours serially):

| | scripted brawl | real play |
|---|---:|---:|
| frames | 521 | 12,776 |
| peak, clocks | 499,077 | **524,813** |
| peak, share of the frame | 58% | **61%** |
| median | 48% | 44% |
| frames over the 90% ceiling | 0 | **0** |
| frames over the frame | 0 | **0** |

- Real play's heaviest frame is 5% heavier than the script's. Its middle
  is lighter. 13 frames of 12,776 pass 500,000 clocks.
- The heaviest frames are geometry-bound, as brawl's are: in the fifty
  heaviest the rasteriser idles 165k clocks waiting on the sequencer and
  walks 170k.
- The film peaks at 48% of the frame.

**So the meter was right, and §15's inference was wrong.** No frame of
this session would have crossed the 43.2 MHz ceiling either (648,000;
none passes 525,000 here, and the counts at 43.2 MHz run about 11k
lower). The object list caps a fight at four demons, so the scripted
brawl was already near the worst a fight can be.

**"Smoother" is therefore unexplained.** It was a real report and it is
not dropped frames. What differed between the two cores on glass, besides
the clock's headroom, is everything §15 changed to close timing: the
dot-clock divider (five core clocks a pixel to six), the PLL plan, the
compositor's registered winner, and the audio's mix timing. None of
those is known to change pacing. The honest test is on hardware, varying
one thing: the 43.2 MHz core is kept (`build/pocket-stack-43.rbf_r`),
and the same cart can be played on both.

**What this session does not cover:** it is one session of three and a
half minutes. It is a floor on what play can cost, not a ceiling.

**The tape is not in the repo.** It was recorded on the song build,
whose theme is third-party and local; its cart sum names a file CI
cannot rebuild. The tape library that judges silicon changes must be
recorded on the committed cart.

## 19. Program memory in the SRAM, behind an instruction cache (planned, measured)

TND fills program memory: 8,151 of 8,192 words after P18. The player's
next asks (on-screen affordances, attack tokens, a crowd fought through as
a window over hundreds) do not fit, and "we've got to make deep games".
Block RAM is full (308 of 308 M10K), so IMEM cannot simply grow.

**Proposal:** the program lives in the Pocket's SRAM, the VM fetches through
a small instruction cache, and the 8,192-word IMEM in block RAM goes away.

**Measured first** (the law's own fetches, 2,400 frames of the player's
10m44s P18 session): a median of 24,316 instructions a frame, 45,118 at
the 99th percentile; 7,398 distinct words touched in all. A direct-mapped
cache simulated over those fetches, a word costing 6 clocks from the SRAM
(two halves, three clocks each, as the recorder runs it):

| cache | line | misses/frame (max) | stall, worst frame | of the frame |
|---:|---:|---:|---:|---:|
| 512 words | 4 | 1,371 | 35,646 | 4.1% |
| 1,024 words | 4 | 1,144 | 29,744 | 3.4% |
| 2,048 words | 4 | 971 | 25,246 | 2.9% |
| 4,096 words | 4 | 534 | 13,884 | 1.6% |

The heaviest real-play frame uses 61% of the frame (section 18). A
1,024-word cache costs at most 3.4% more and needs 4 M10K where IMEM holds
about 26: some 22 blocks come back for scene capacity.

**The shape:**
- `IMEM_WORDS` 8,192 to 32,768 (128 KiB of the SRAM's 256). The tape moves
  to the SRAM's top 64 KiB. PC and return addresses widen to 15 bits; the
  24-bit immediate already reaches.
- zvm fetches from a 1,024-word direct-mapped cache, 4-word lines; a miss
  stalls the VM while one line (eight 16-bit reads) is fetched.
- One SRAM controller in the console domain, arbitrating: a cache refill,
  then the loader's and the overlay mover's IMEM writes (which invalidate
  the cache), then the recorder.
- The law is unchanged in behaviour: a cache changes when an instruction
  arrives, never what it does. Machine 2 gets an SRAM model in the
  harness; the meter then counts the stalls.
- Costs to the format: the snapshot grows by 96 KiB of IMEM (157 to 255
  KiB, about 2.5 s at the Pocket's save rate); each cart file's IMEM
  section grows to the new size unless the file format learns to carry
  only the program's length.

**Gates, in order:** law and spec (every test, regen); machine 2 crossing
bit-equal with the cache in the loop; a CI fit; glass (boot, play, a tape
replayed exact, the recorder still writing).

**WITNESSED ON THE POCKET (2026-11-21, build 107).** Fitted with seed 3
(seed 7 missed the frame memory's pin path by 0.057 ns and a fast hold by
0.008; seeds 3 and 19 met every corner, 11 did not): 17,469 ALMs, 281 of
308 M10K -- IMEM gave back 27. On glass the player's verdict: "looks
good". The core booted from the Pocket's menu, the film played into TND,
the game ran with a main program of 8,181 words (past the old ceiling),
and the recorder -- now the SRAM's guest -- wrote a 4m29s tape, build 107,
carrying the staged cart's sum. On the desktop the cache cost TND's brawl
route 24k clocks at its peak (60% of the frame, from 57%), as the model
said.

## 20. Meshes drawn from the cart (experiment, the law only; exp/cart-mesh, 2026-11-22)

**What asked for it.** TND's enemies are to be the player's own body at
several sizes, the hardest of them a second full player. A full body is
2,969 words of a DMEM with about 11,700 to give, and its pose is 2,967
words of mover every frame it changes -- and layer 3 had 374 words free.
Every mesh is drawn from DMEM, so every posed body is COPIED there first.
But the pose bank already is the meshes, in a cart memory of four million
words that reaches the picture only through that copy.

**The amendment** (spec.OBJ_CART, flags bit 14). The object's mesh word is
the DMEM address of a five-word descriptor, and the mesh is read from the
cart's segment in three streams: vertices (16 bits a coordinate, shifted),
faces (one word each, shared by every pose and every body of the build),
colours (5:5:5, a half a face -- the baked shading, as it was). A pose is
two offsets written. Flat faces only; cull, outline and the object tint as
ever. In the house's terms it is the vertex walk given the window the
mover and the backdrop already have: a `cram_burst` front end, not an
engine.

**Proved in the law** (tests/test_cart_mesh.py): a mesh from the cart is
the same picture TO THE PIXEL as that mesh in DMEM -- five placements,
through the clipper, outlined, tinted; through the segment window; two
poses by offsets alone; and a descriptor or a stream outside its memory
draws nothing.

**TND on it** (TND_CARTMESH=1, layer 3, the law):

| | as it is | from the cart |
|---|---:|---:|
| DMEM free | 374 | 3,333 |
| a pose, words | 2,967 | 1,115 |
| the bank (663 poses), words of CRAM | 1,967,121 | 739,245 |
| mover requests a frame | 1 (2 with the song) | 0 |
| the picture, 461 frames of play | -- | a median of 3 pixels of 92,160 differ (worst 18): the vertices rounded to 16 bits |

And a SECOND full fighter (the rival: the same bank, his own two
descriptors and pose clock) costs eleven words of DMEM and four offsets a
frame: 3,322 free with both on the street.

**The program's page.** IMEM is 32,768 words; the cart's page was 16,384
by its own choice (a page-in is 16K words, a frame's work at the SRAM's
pace). The experiment's page is the whole of IMEM: the title, the fight,
the pause and back all run in the law. On the machine a page-in would be
about two frames, on the frames the pause comes and goes -- unmeasured.

**Not done: the silicon.** Nothing here is in zseq/zgpu. What it needs
there: the descriptor read, the three streams burst from the PSRAM before
the vertex walk (the mover moves up to 8,192 words in that gap today; two
full bodies are about 2,250), 16-bit sign-extend-and-shift on the way in,
and the face walk reading indices and colours from where the streams
landed. Its cost is unmeasured until it is fitted. With bodies out of
DMEM, the frame's 2,048-vertex store becomes the head-count's limit, and
DMEM (52 M10K) could give some of itself to it.

**How many fit** (2026-11-22). The sizes below the player, cut from the
archive's full-resolution body by its own pipeline (tear-charkit; the tier
files are local, build/tiers): the rival 459 vertices / 737 triangles (the
player's own), an elite 243 / 369, a common 172 / 252, the horde 109 / 150.

*On the silicon* (a cart that stands N of one size in ranks 3 to 11 units
before a lens like the game's, one more every four frames; static bodies
in DMEM standing in for the cart's, the same geometry):

| a body | inside the vertex store | past it |
|---|---:|---:|
| the rival (a second player, beside him) | about 6% of the frame | -- |
| an elite | 27,000 clocks, 2.9% | 69,000, 8% |
| a common | 18,000, 2.1% | 46,000, 5.3% |
| the horde | 11,500, 1.3% | 23,000, 2.7% |

About 75 clocks a triangle, near or far: setup, not fill. And the cliff is
the frame's 2,048-vertex store (zseq VB_CACHE): past it every further body
is re-transformed in each band and costs two to three times as much.

Layer 3's own frame is at most 12 objects of 64 and 1,012 vertices (median
766), peaking at 56% of the frame. So TODAY'S ceiling is about 1,000
vertices of enemies, any of: nine of the horde; six commons; four elites;
the rival and three commons; an elite, two commons and four of the horde
-- each about 68% of the frame by these costs. Three of those stand on the
street in the law (TND_CROWD, each body on its own clock in its own idle):
1,862 to 1,904 vertices a frame, 15 to 19 objects, 3,277 or more words of
DMEM still free.

With the store doubled (it is about 17 M10K; 27 are free -- unfitted), time
is the limit: to 90% of the frame, about twenty-six of the horde, or
sixteen commons, or the rival with two elites, four commons and ten of the
horde. Estimates from the per-body costs, not a metered scene; the cart's
streams' own fetch is not in them.

**The balance: the city as it is, items, and the UI** (2026-11-22; the
player: "I like the city how it is rn, but also more items, and room for
better ui and menu systems"). Metered on the silicon, layer 3, a walk
through the town (the lit city, the player, no enemies):

| | median | peak |
|---|---:|---:|
| the frame | 434,060 clocks (50%) | 532,879 (62%) |
| the clear | 97,674 (11.3%) | the same |
| the town in view | 225 vertices, 146 faces | 455 vertices, 302 faces |
| everything else from meshes (him, the ground, shadows, the key) | 541 vertices | 557 |
| display-list triangles | 1 | 1 (of 256) |

- **An item is all but free in time**: an eight-face thing, spinning, 594
  clocks (0.07% of a frame); forty of them 2.8%. What it spends is the
  vertex store (its vertices) and an object (of 64).
- **Text is the dear thing**: a display-list triangle is about 300 clocks
  whatever its size, a 3x5 character 6.8 of them -- 2,000 clocks, 0.23%
  of a frame. The list's 256 triangles are about 37 characters and 8% of
  a frame. A menu of two hundred characters does not exist in this
  primitive. What does: a full-screen plate from the cart (any picture,
  any amount of baked text, about 136,000 clocks against the clear's
  98,000), the compositor's four translucent rectangles at scanout (free),
  the list's 37 live characters over them, and a program page of its own
  (as the pause has).

The split this gives, keeping the city (per frame, at the WORST town frame):

| | the vertex store (2,048) | the frame |
|---|---:|---:|
| the city, the clear, the ground | 455 + ~90 | 56% |
| the player | 469 | 6% |
| items (a dozen or so) | 120 | 1.5% |
| the HUD in play (100 triangles: 15 characters and meters) | -- | 3.5% |
| the enemies | 916 | to 90%: 23% |

By vertices today: eight of the horde, or five commons, or the rival with
two commons and one of the horde -- about 78% of the frame at its peak.
With the store doubled the 23% is the limit: seventeen of the horde, or
eleven commons, or the rival with four commons and six of the horde.
(Sums of per-body costs, as before.)

The rest: DMEM keeps the city's 5,660 words and has about 3,300 free once
bodies are drawn from the cart (the HUD can have back the display list's
tail the game borrows for tables); the program's page is 32,768 against
the game's 16,300; the cart is about 2.7 M words of 4.06 M with the song
and is about 1.5 M with 16-bit poses -- room for the enemies' own pose
sets and for a plate (92,160 words) a menu screen.

**The silicon's shape for it** (planned 2026-11-22; none built). The
law's cart mesh is drawn from a STORE the silicon fills once a frame:

- *The store* (new block RAM, the law's CM_VMAX / CM_FMAX): vertices as
  the cart holds them, 1,536 x 3 x 16 bits; face indices 2,560 x 30;
  colours 2,560 x 15 -- about 20 M10K of the 27 free. Derived every frame
  from DMEM and the cart, so it is not machine state (spec.STATE is
  untouched; a resumed frame reloads it).
- *The loader* (zeta_top, at the movers' instant, after DMA, DMA2 and
  the overlay): walk the object list; for each OBJ_CART object read its
  five descriptor words, apply the law's refusals (the descriptor inside
  DMEM, nv / nf / shift, the three spans inside CRAM_WORDS through
  SEG_BASE, the store's running totals), give it a place in the store and
  burst its three streams there with the mover's own engine (a
  destination select beside dma_imem). Per object, kept for the frame:
  admitted?, nv, nf, shift, its vertex base and face base.
- *The sequencer* (zseq) reads a cart object's mesh through the port it
  has: one more bit beside rd_addr (and the object's index) says "this
  object's mesh, word k of [nv, nf, 3 words a vertex, 2 words a face]";
  an adapter serves it from the store -- a vertex half sign-extended and
  shifted, a face's index word, its colour widened to 24 bits -- in the
  same two states. In zseq: at S_OT1 an OBJ_CART object not admitted is
  skipped as an invalid mesh is; an admitted one takes mb_s = 0 and its
  gouraud / lit / texture / tint / blend bits are masked off. Nothing else
  in the walk, the bins, the vertex cache or the clipper changes.
- *Its time*: the streams for the balance above are about 5,000 words a
  frame beside the mover's 8,192 allowed today -- to be metered.
- *Proved by* the cross on a witness cart and on TND's cart-mesh build,
  then fitted (exp branch, CI). The larger vertex store is a second
  experiment, fitted alone.

**In the silicon** (2026-11-22; zmesh.v, the loader in zeta_top, rd_cart on
zseq -- as planned above). Proved on the simulation:

- `carts/witness/cartmesh.zol` (the lens turning; culled, outlined,
  object-tinted lumps; one through the near plane; two poses swapped by
  their offsets; a refused descriptor; a rank that overruns the store, and
  a small one after it; a DMEM mesh among them): 40 frames, law and
  silicon the same to the pixel.
- TND's cart-mesh build from a state by the key (the lock, shots, the
  boxer round it, aiming): 288 frames the same.
- bigclip, edged and cube: unchanged.

And the scenes METERED, not summed (the street from power-on, 111 frames;
the lit street's own open mismatch is the same 171 pixels a frame in every
one of these builds, the plain one included -- the cart's meshes add none):

| on the street | median | peak |
|---|---:|---:|
| layer 3 as it is (the body in DMEM, the mover) | 50% | 60% |
| the body from the cart, and the rival | 58% | 68% |
| ...the rival and three commons | 66% | 76% |
| ...an elite, two commons, four of the horde | 64% | 73% |
| ...nine of the horde | 63% | 72% |

(The sums above said +12% for each crowd; the meter says +12 to +16 over
the plain build, the streams' fetch and the loader's walk in it. A body
far out of view still costs its transform and its face walk: the game's
own view cull belongs on the enemies as it is on the town.)

**Fitted** (2026-11-22, four runs on CI; seed 3, the frontier's):

| run | what it said |
|---|---|
| 45058233664 | 99,937 ALMs, 541%: two of the store's memories were written from two statements in one block (a word's low half, then its high) and were built from registers -- 112,000 of them |
| 45063239914 | the logic is small (zmesh 242 ALUTs, 108 registers) but 320 M10K of 308: vertices as 4,610 halves and faces 2,562 deep do not pack |
| 45065195927 | placed -- 17,611 ALMs (95%), 299 M10K -- and a nanosecond over at both slow corners: the store's RAM -> its mux -> the lit normal's three multiplies -> `nlev` (a cart mesh is never lit; the path only existed) |
| 45067440312 | **PASS, every corner**: 17,761 ALMs placed of 18,480 (96%), 299 of 308 M10K |

| corner | setup | hold |
|---|---:|---:|
| slow 85C | +0.223 | +0.287 |
| slow 0C | +0.156 | +0.284 |
| fast 85C | +5.419 | +0.094 |
| fast 0C | +5.739 | +0.009 |

So drawing from the cart costs about 300 placed ALMs and 18 blocks over the
frontier's 17,469 and 281, and the margins are thin (the frontier's own
were +0.9 setup and +0.09 hold). The store is the block RAM's shape now --
2,048 vertices as 48-bit words, 2,048 faces -- and the law says the same
(spec.CM_VMAX, CM_FMAX). Nine blocks are left: the 2,048-vertex frame
store cannot be doubled beside this (it is about 17) without finding
blocks elsewhere. Not yet on glass.

## 21. The gaze, the long list, and where the logic was (retina/law, 2026-11-28)

Written from outside the discovery tree, on `exp/yard` at `1401a7a`. Every
figure is a CI run of `fit.yml` or a count on the law; nothing here has
been on the Pocket.

**What was asked for.** Two things the mocks in `experiments/` had argued
for: more than one watched pixel a frame (`experiments/loop`: eight a
frame account for 92.6% of what TND's tour showed, one for under half),
and a longer object list (TND lists 62 of 64 on a scripted walk).

**What was built.**

- **The gaze** (`spec.GAZE_BASE`). Up to eight pixels, in scan order; each
  answered with the identity plane's owner and the depth standing there
  when the frame is finished. The flush already walks the frame in screen
  order with the owner in hand, so it is a row counter, a pointer and one
  comparator -- not eight of the pick register's ears. The first entry out
  of order ends the list: that rule is the price of the one comparator.
- **The long list** (`spec.OLX_PTR`). One cell says where the object list
  is. If a list of 511 would fit there, it is read from there; otherwise
  the list is the one at `OL_BASE` and every cart means what it meant.
  Counts past the 64th object go to `VISX_BASE`. An owner is nine bits.
- **B6 again** (section 13): `exp/div16`'s change, unaltered.

**Witnessed and crossed.** `gaze.zol` and `crowd.zol` (520 objects listed,
511 drawn, the front row through the clipper), each spending its answers
on the picture. Eleven mutants of the silicon convicted between them;
three found holes in the carts first (no watched pixel in the last band;
no two owners differing only in the ninth bit touching; a front row that
crossed the near plane below the glass, where the clipper cut nothing
anyone could see). One mutant survives and is equivalent.

**Fitted** (four corners; ALMs needed of 18,480, M10K of 308, worst setup
and hold in ns):

| build | run | ALMs | M10K | setup | hold | |
|---|---|---:|---:|---:|---:|---|
| `exp/yard`, untouched | 46179672261 | 18,194 | 299 | +0.706 | +0.123 | pass |
| + the gaze | 46181451262 | 18,451 | -- | -- | -- | **no fit**: 1,858 LABs of 1,848 |
| + the gaze, its tables as MLABs | 46185319621 | 18,336 | 299 | -- | -- | **no fit**: cannot place |
| + the long list | 46185364784 | **15,865** | **308** | +0.230 | +0.107 | pass |
| + B6, seed 3 | 46189745199 | 16,040 | 308 | **-0.133** | +0.068 | fail |
| + B6, seed 19 | 46191606421 | 16,006 | 308 | +0.407 | +0.042 | pass |
| + B6, seed 11 | 46191610176 | 16,026 | 308 | +0.297 | +0.008 | pass |
| + B6, seed 7 | 46191608241 | 16,038 | 308 | +0.126 | **-0.004** | fail |
| + B6, five blocks back, seed 3 | 46191878393 | 16,326 | 303 | +0.302 | +0.019 | pass |

**What it found.**

- **The gaze did not fit, twice, and should not be read as cheap.** First
  its two tables were built from 328 flip-flops: a table read the clock it
  is asked needs `no_rw_check` to become an MLAB, as the cart-mesh table
  already had. With that mended it wanted 142 ALMs on a device with 286
  free and the fitter could not place it. It fits only beside the long
  list, which made the room.
- **2,329 ALMs were the sequencer's notes about objects.** Five small
  tables and two 64-bit registers, read the clock they were asked, had
  been built as flip-flops: zseq held 7,959 registers before and 5,356
  after. As one 55-bit record an object in block RAM, written once when
  the object ends, they are three blocks. The device went from 98% to 86%
  by a change made for another reason. Section 17's headline -- fuller
  than it looked -- had a second half: emptier than it looked, in logic.
- **B6 costs 175 ALMs here, not 986.** Section 13 rejected it at a
  thousand and asked what the reports did not show. On this sequencer it
  is 175. Why the old one paid five times that is still not known.
- **B6's failed fit was not B6.** At seed 3 the divider met timing and
  five paths from `cram0_dq` into `cram_burst` missed by 0.133 ns: the
  frame memory's pin path, which section 19 already found moves with the
  seed. Two seeds of four pass; the fifth build passes at seed 3 again.
  A fit can now be dispatched with a seed (`-f seed=N`).
- **Block RAM was spent on shape, not bits.** The fit now prints every
  memory and its blocks. The identity plane held fifteen blocks for ten
  blocks' worth (cut 4,096 deep and two wide, for a small multiplexer);
  `max_depth = 1024` makes it eleven. `wpg`, forty-eight bits, held a
  block; it is registers. Not taken: the sixteen wave tables, a block
  each for 2 Kbit -- `zsnd.v` asks for MLABs and does not get them, and
  getting them makes a read during a write undefined on the device while
  the mixer reads every clock. That needs a design, not an attribute.
- **The lint ratchet was passing on nothing.** It never wrote
  `silicon/gen/params.vh`; in a fresh checkout Verilator stopped at the
  include and reported no warnings. The true count on `exp/yard` is 116,
  not 111. It now generates the parameters and refuses a lint that errors.

**On the budget's frames** (`zeta budget`, clocks of 864,000): tnd 399,806
before B6 and 369,243 after; crowd 507,410 and 479,203.

**Not done, not known.**

- Nothing has run on the Pocket. `LOADER_BUILD` is not bumped.
- A cart mesh (`OBJ_CART`) past the 64th object is not witnessed; the
  cart-mesh table moved to block RAM with a late read and only
  `cartmesh.zol`, on the short list, crosses it.
- The setup margin is +0.302 where it was +0.706.
- Why the default seed fails with B6 alone and passes with five blocks
  moved is placement, and is not understood beyond that.
- Real play. Every frame count here is a script.

## 22. After the long list: the cache, a camera, the sound, and two old bugs (2026-11-29)

Continuing section 21 on `retina/law`. Every fit is a CI run; nothing has
been on the Pocket.

**Built, witnessed where the law changed, crossed.**

- **The vertex cache, 2,048 to 3,832.** The fitter places the cache 4,096
  deep whatever is declared; 2,312 words were used. No cart in the tree
  lists more than 2,048 vertices, so none moves. On thirty far floors
  (3,630 vertices, geometry-bound) the frame goes from 545,569 clocks to
  477,804: 63.1% to 55.3%.
- **The orthographic camera** (`spec.CAM_ORTHO`). One depth divides every
  vertex; a pixel stores its own. The clipper is not asked. Two loads of
  the divisor and a gate on `f_clip`. `ortho.zol`, 90 frames.
- **Sixteen wave tables in one memory**, read in turn: a round of
  seventeen clocks after anything that moves a voice's address or table.
  Sample-exact on eight audio carts.

**Two bugs that were on `exp/yard`** (each its own commit, each with a
cart that fails on `1401a7a` untouched):

- **The face bin wrapped at exactly 4,096 faces.** `fb_fits` read `<=`
  against a twelve-bit cursor. `binfull.zol`: 9,227 pixels.
- **A frame's first events were skipped**, as many as the frame before had
  on sample 0: the pointer was zeroed at `frame_go`, stepped by the OLD
  list's sample-0 events, and not zeroed when the new list was armed.
  `glide.zol`: 794 samples of 800. No earlier cart set a page voice's
  step by event. **Whether TND's song has been losing events to this is
  not looked at.**

**Fitted** (ALMs of 18,480, M10K of 308, worst setup and hold in ns):

| build | run | seed | ALMs | M10K | setup | hold | |
|---|---|---:|---:|---:|---:|---:|---|
| + the cache and the bin | 46199095827 | 3 | 16,059 | 303 | +0.021 | +0.045 | pass |
| + the orthographic camera | 46200966587 | 3 | 16,075 | 303 | +0.524 | **-0.017** | fail |
| + events and the sound | 46204609283 | 3 | 15,839 | 291 | +0.686 | **-0.011** | fail |
| the same | 46204611075 | 19 | 15,850 | **291** | +0.299 | +0.099 | **pass** |
| the same | 46204612753 | 11 | 15,853 | 291 | +0.537 | +0.044 | pass |

- **Twelve blocks back from the sound**, as counted: zsnd holds 4 where it
  held 16, and 300 fewer ALMs. Seventeen blocks are free.
- **The seed is 19 now.** Seed 3 has missed hold by a hundredth of a
  nanosecond on the last two builds and passed setup comfortably; 19 and
  11 pass both. Section 19 found the same two seeds good and bad the
  other way round on another path. The margins on this device are the
  placement's, and a build is not known to fit until its own run says so.

**Mutants that survive, and why.** Two of the sound's four: the amplitude
walk not waiting for the round, and `busy` not held through it. In the
cross the amplitude walk already holds the harness for as long as a round
takes, so neither can be told apart there.

**Not known.**

- The Pocket, for all of it. On glass a tick does not wait for `busy`: one
  that lands within seventeen clocks of a register load now mixes some
  voices' old samples where it mixed all new.
- `cartmesh.zol` runs at 202% of a frame on `exp/yard` and here, and the
  budget gate is not in CI.
- The stress carts that found the bin's bug are not in the tree: a crowd
  of 250 unit cubes is 389% of a frame, bound by fill.

## 23. The light table, where on the glass, the program's cache, and the far memory (2026-11-29)

Continuing section 22 on `retina/law`. Nothing has been on the Pocket.

**Built, witnessed, crossed.**

- **The light table** (`spec.LIGHT_TAB`). 256 levels the cart writes; a lit
  corner's normal, turned by its object's heading, is cut to eight bits
  and picks one. No table of the machine's own: one more DMEM read a lit
  corner. `lamp.zol`. Coarse (about a hundred of the 256 cells meet a unit
  sphere) and grey, and only the heading turns it.
- **Where on the glass** (`spec.PERC_BASE`). Beside each object's count,
  the box its shown pixels fill and how many lie in a window the cart
  names. The sensor again with a wider word. `where.zol`. Brightness and
  the neighbour are left out: no mock examined the first and the mock
  convicted the second.
- **The instruction cache, 1,024 words to 4,096.** One parameter. TND's
  scripted brawl on the silicon's meter: peak 458,383 to 443,607 clocks.
- **`cartcrowd.zol`**: cart meshes at places 70, 130, 257, 300 and 319 of a
  long list, the gap section 21 named. No silicon moved for it.
- **The far memory** (`spec.FAR_GO`). The Pocket's SDRAM, 2^24 words,
  fetched and stored a run at a time at the mover's instant.
  `silicon/zfar.v` and a protocol-checking model, `sdram_model.v`.
  `far.zol`. The top level's state register is seven bits.

**Fitted** (ALMs of 18,480, M10K of 308, DSP of 66, worst setup and hold):

| build | run | seed | ALMs | M10K | DSP | setup | hold | |
|---|---|---:|---:|---:|---:|---:|---:|---|
| + the light table | 46208419290 | 19 | 15,791 | 291 | 62 | +0.290 | +0.095 | pass |
| the same | 46208421135 | 11 | 15,794 | 291 | 62 | **-0.052** | +0.025 | fail |
| + the instruction cache | 46212005484 | 19 | 16,533 | 303 | 62 | +0.375 | +0.037 | pass |
| + where on the glass | 46214993267 | 19 | 16,633 | 306 | 62 | **-0.216** | +0.015 | fail |
| the same | 46214995402 | 3 | 16,644 | 306 | 62 | +0.293 | +0.087 | pass |
| + the far memory | 46217709125 | 19 | 17,209 | 306 | 62 | +0.456 | +0.114 | pass |
| the same | 46217707475 | 3 | 17,185 | 306 | 62 | +0.524 | +0.123 | pass |

- **Every failure in the table is one path**: `cram0_dq` into `cram_burst`'s
  `r_data`, the frame memory's data pins. It has now failed at seeds 3,
  7, 11 and 19 on one build or another and passed at each on another. The
  logic added is not what fails; the placement of that capture is.
  Fixing it at the pin would change a timing section 19 says was found on
  glass, so it is left, and a build is fitted at more than one seed.
- **The far memory cost about 550 ALMs** and no block RAM.
- **Two blocks are free.** The cache took sixteen and the boxes three.
- The last two runs are marked failed by CI and are not: the fit passed
  and the PACKAGING step refused, because `fit_ci.py` had learned of
  `zfar.v` and `deploy.py` had not, and the two disagreed about what the
  sources were. Mended here.

**Not known, and it matters more than before.**

- **The far memory on a Pocket.** Its controller drives a part nothing in
  this tree has ever driven, on a clock that is the console's inverted,
  sampling half a clock after the part's edge. Every figure is from a
  data sheet remembered, not read, and none is measured.
- **The far memory in a saved state: law and simulator only.** The image
  now ends in a FAR TAIL (`spec.FAR_STATE_MAGIC`): the 4,096-word pages
  a store has touched, whole, and nothing of the rest. A machine that
  never stored has the image it had. The Verilated core takes the tail
  into its chip model and continues bit-equal (`tests/test_resume.py`);
  blank the tail and it does not. What is NOT built is the bit a page
  the Pocket would need to know which pages to hand over -- 4,096 bits,
  one block of the two that are free -- because no save-state hand-over
  to the Pocket exists for any field yet.
- `LOADER_BUILD` still says 107, and the silicon is not build 107's.

## 24. Pages aimed out of the far memory (2026-11-29)

**Built, witnessed, crossed, fitted.** `spec.TEXF_BASE`: a
list of up to twenty AIMS, each a slot and a far address, read every
frame after `TEX_SRC`'s page and before the paint. Each copies a page's
680 words out of the far memory into its slot. The loader moved one page
a frame, out of DMEM; this moves twenty, out of memory the program
cannot see.

- `aimed.zol`: six pages sent far in six frames, then four cubes
  re-dressed every frame, with an aim off the far end (passed over), an
  aim at a slot that does not exist (page 0, and after another aim at
  page 0), and a count past the list (read as twenty).
- Five Verilog mutants, all caught by the cross: no clamp, no pass-over,
  the slot rule, the last word of a page, and a count of 25 read as none.
- **About 5,600 clocks a page** on the silicon's meter -- eight a word,
  where the part needs four. Nineteen pages in a frame cost 78,000
  clocks, 9% of the frame. The hand-over between the controller and the
  loader is a request and an answer a word; a run of words would halve
  it and is not built.
- In silicon it is eight states in `zeta_top.v` on the far mover's port
  and no memory.
- **Fitted at two seeds**, every corner met: seed 19, 17,235 ALMs (run
  46221483706); seed 3, 17,228 (run 46221485489). 306 of 308 blocks and
  62 of 66 DSP at both, as before: the aims cost about 30 ALMs.
- The packaging step is whole again: run 46219720744, the build before
  this one, is the first green run since `zfar.v` came in.

**Not this.** The design asked for slots re-aimed A BAND -- 180 pages a
frame. This is a frame's worth, 20. Loads between bands mean the paint
waits on the far memory, and that is a change to the paint.

## 25. The far memory read as a run (2026-11-29)

Section 24 measured a far page at 5,600 clocks, eight a word, where the
part needs two. `zfar.v` now takes a READ as a run: the two commands of
each word go out back to back while the run stays in one row, and the
halves come in two clocks behind. A write is still a word at a time.

- **A page aimed: about 1,400 clocks, from 5,600.** `aimed.zol`'s
  nineteen-page frame: 440,425 clocks to 360,994.
- `far.zol` and `aimed.zol` cross as before. A controller that ignores
  the end of a row fails both.
- Two mutants survived and both were right to: a precharge one clock
  sooner after a run (the part allows it; two are kept), and a run that
  never looks at the refresh timer (a row ends within three refresh
  periods and the debt is paid there -- so the look was taken out).
- The model now refuses a precharge the clock after a read, and a
  refresh with read data on its way.
- Not fitted yet at this writing; the next fit carries it.

## 26. A hidden textured pixel leaves early (2026-11-29)

Zeta-1's D2b, the last of stage 0 that needs no Pocket. No law moved.

- A textured pixel paid its whole ladder -- six beats in a span, thirteen
  otherwise -- and was then turned away at the depth test. The depth
  plane's word for the pixel is on `zq` from beat 1, so beat 1 registers
  the verdict and beat 2 sends the pixel to the commit as it is, where
  the same compare on the same two words refuses it. Three beats.
- **One pixel may not leave**: under `OBJ_LODSPAN` the row's first covered
  pixel gives the span its level, hidden or not (`gpu.py` says so). No
  cart hid one where it mattered. `behind.zol` does -- boxes before a
  rolled textured floor -- and the law now tallies such rows
  (`gpu.LAST["span_hidden_level"]`, up to 49 a frame there).
- Three Verilog mutants, all caught: equal depth refused, the verdict a
  beat early, the span's first pixel let go (caught only by `behind.zol`,
  and by one pixel at frame 33).
- **What it gives**: `behind.zol` 599,254 clocks to 561,684 at its worst
  frame, 7% over forty frames. `pages.zol` 2.4%. Carts with no textured
  overdraw are unchanged to the clock. TND is mostly untextured and was
  not measured.
- H2, the SRAM's faster read, is the Pocket's to try and is not touched.

## 27. The texture repeated (2026-11-29)

Half of Zeta-1's stage 3. `spec.OBJ_WRAP`, flags bit 16: a corner's u, v
are seven bits, and the texel is the low five of the coordinate a pixel
recovers. A face spans up to three whole repeats of its page.

- **The interpolators were not widened.** Zeta-1 priced repeat at "two
  multiplies widened by three bits"; the channel that carries u*w' is 17
  bits through the gradient ladder, the divider and the rasterizer, and
  widening it is all of those. Instead the nearest corner's w' is
  normalized to ten bits where it was twelve, so 127 * 1023 still fits.
  The price is two bits of w', and three repeats a face, not eight.
  The floor's courses meet across its quads on `paved.zol`; no exact
  reference could be made to measure the loss (a wider w' overflows the
  law's own clamps), so it is judged by eye and said so.
- In silicon: one function over the uv fields in `zseq.v` (the two
  multiplies, the clipper's operands and its writes), the shift, one bit
  down the triangle queue, and in `zgpu.v` a wider clip and the level's
  term at 43 bits for 41.
- `paved.zol`: a floor of 49 quads under OBJ_LODSPAN, a wall along its
  length per pixel, a tumbling box, the eye walking over the floor so
  repeating faces are cut. Crossed for 130 frames. Six Verilog mutants,
  all caught: the clipper's two ends, the shift, the clip, the level's
  width, a field left at five bits.
- **Anchors are not built.** They are a different picture, not a faster
  one, and their law's first draft (`experiments/density/texspan.py`) is
  not in this tree.
- Not fitted at this writing.

## 28. Pages joined (2026-11-29)

`spec.OBJ_JOIN`, flags bit 15. Section 27's seven-bit coordinate, its two
high bits choosing a neighbouring slot instead of coming round: slot =
page + (u >> 5) + 4 * (v >> 5). Sixteen slots read as one texture 128
texels square; four as a 64. A slot past the last is page 0.

- This was shelved as "the u, v pipeline is five bits and the flag bits
  are used up". Repeat widened the coordinate without widening the
  pipeline, and bit 15 was free -- Zeta-1 pencilled it for anchors,
  which are not built and would now want another.
- In silicon: one beat more a joined pixel (beat 5, which the ladder had
  left empty) to turn the object's page into this pixel's; a five-bit
  add, a compare, and the page-base function; one bit down the queue.
  The texture memory's address is one register where it was another.
- `mural.zol`: a 128-square picture cut into sixteen pages, sent far in
  sixteen frames, aimed into the slots in ONE (section 24's list), and
  worn by a swinging panel through the clipper, a tumbling box at 64, a
  panel whose slots run past the last, and a plain page after them all.
  Crossed for 90 frames. Six Verilog mutants, all caught: the
  past-the-last rule, the row's width, u and v exchanged, a join left
  narrow, a plain page keeping the last pixel's slot.
- The picture is whole across the seams at every level, because a level
  is cut inside its slot.
- Not fitted at this writing.

## 29. The aims, a band (2026-11-29)

Section 24 said what it was not: the design's slots re-aimed a band, 180
pages a frame. Section 25 made a page 1,400 clocks, and this is the rest.

`spec.TEXB_PTR` names a list in DMEM of up to 160 aims, read in order
between the bands of the picture: its first belong to band 1, a bit moves
on a band, another says a band is passed by. A band is painted from the
pages in the slots while it is painted. Band 0 is still `TEXF_BASE`'s.
Twenty slots, nine bands.

- **The law renders a row of pages a band** when a cart lists any
  (`cabinet._tex_bands`, and one index more in `gpu._fill`). The slots end
  the frame as the last band left them, which is what the state image
  already keeps.
- In silicon the band's aims go through section 24's states with a mode
  bit up, entered where the band counter moves on and left at the first
  aim that belongs to the band after. Six states to find the list, a
  cursor, and no memory.
- **A trapped frame now loads its pages** (`zeta_top.v` sent it straight to
  the paint). The law's cabinet always did; with aims a band the frame
  before no longer leaves the slots as a frame begins them.
- `strata.zol`: a wall on one slot, a different page every 32 rows; a
  box on another that changes page halfway down; a band passed by, two
  aims in a band, an aim off the far end, an aim for a band that is not
  there; and three frames in six that are a list whose first aim begins
  the next band, a count of 200 (150 aims in one band), and a pointer
  that does not fit. Crossed 60 frames. Seven Verilog mutants, all
  caught -- three only after the cart grew those three frames.
- **The witness was over a frame and is not now**: a glass-wide wall
  textured per pixel was 1,316,833 clocks. One level a row and a little
  over half the glass: 605,916, and 832,497 on the frame of 150 aims.
  A frame is 864,000.
- A face that crosses a band is cut by it. That is the cart's to arrange.
- Not fitted at this writing.

## 30. Plates, placed (2026-11-29)

`spec.PLATE_BASE`: up to four images a frame out of the far memory, each
of any size up to 1,023 square, put anywhere on the glass (off any edge),
a depth and a clear bit to every pixel, drawn after the clear and before
any face and TESTED against what stands there. Nobody's, unshadowed, not
fogged. A stride lets a plate be a window on a wider image.

- This is Zeta-1's pump given a window and the depth test, with the far
  memory as its source. It is the DEPTH PLATE of the design's three
  weights. The card (16 bits, one depth) is this with a wasteful word;
  the LIT plate (a normal a pixel, lit from a table) is not built.
- In silicon: a sixth state in `zgpu.v`, where the cursor is `zeta_top`'s
  and a word is a pixel sent to the commit as a face's is; in
  `zeta_top.v` eight states that read and judge the plates once a frame
  into a four-entry MLAB, and a small engine beside the paint that takes
  each plate as far down as the band goes -- rows asked of the far memory
  eight words at a time through a sixteen-word FIFO.
- **About 1.9 clocks a pixel** on the silicon's meter (`placed.zol`:
  12,500 plate pixels for 24,000 clocks). The whole glass would be a
  fifth of a frame.
- `placed.zol`: one 96 x 64 image sent far in two frames, then drawn
  sliding across the bands, off the top left, by a stride off the bottom
  right and 300 rows tall, standing where another passes, past the
  count, and too wide one frame in eight; an outlined box swimming
  through them in fog; the pick's answers made a place. Crossed 60
  frames. Twelve Verilog mutants: eleven caught (three only after the
  cart grew an outline, a too-wide plate and a too-tall one), and one
  was a check that needed no hardware -- a plate of no width or height
  has no column or row on the glass -- and was taken out.
- **Found on the way**: the plate counter was two bits and the count can
  be four; the first frame with plates never ended. The cross said so.
- **The suite was run twice beside other builds and both runs are void.**
  The simulator's build cache holds a few builds; mutant runs filled it
  and the suite's own was evicted under it (six jobs failed to BUILD,
  none to cross). A suite is run alone.
- Not fitted at this writing.

## 31. The glass gate had no far memory (2026-11-29)

The first suite run alone on section 30's head: 101 of 102, and
`placed.zol` failed GLASS by 10,573 pixels -- its plates scanned out as
black rectangles. `pocket/glass_sim.v` never had an SDRAM model: the
head's pins hung open and far memory read as zeros. The cross has had the
model since section 23; the glass gate scans the frame after the third
vsync, and no cart looked at far data that early until this one.

- `sdram_model.v` is on both glass harnesses now, and its violation line
  joins the CRAM's. `placed`, `far`, `aimed`, `strata` and `mural` pass
  GLASS.
- **Fits to here** (ALMs of 18,480; 306 of 308 blocks and 62 of 66 DSP
  throughout; every corner met unless said):

| build | seed 19 | seed 3 |
|---|---|---|
| + the far read as a run, the early reject | 17,262 | 17,265 |
| + the texture repeated | 17,339 | 17,362 |
| + pages joined | 17,343 | 17,341, **setup -0.039 at Slow 0C** |
| + the aims a band | 17,462 | 17,471 |
| + plates, placed | 17,927 | 17,939 |

- The one failure's path is not known: the testimony printed the wrong
  corner (mended since). The next build on the same seed met every corner.
- **About 550 ALMs are left.** The plates took 460.

## 32. The crown at anchors (2026-11-29)

The fill rate. A textured pixel pays a divide -- six beats under
OBJ_LODSPAN, thirteen without -- and that was the whole of it. With
`spec.TEX_ANCHOR` set, a span-level textured face that is not joined
takes the divide at the row's first pixel and every sixteenth after, the
last anchor standing past the row's end, signed and unclipped; between
two anchors the coordinate is a straight line, an add a pixel.

- Zeta-1 asked for this and named a mock for its law
  (`experiments/density/texspan.py`), which is not in this tree. This law
  is written from the paragraph, not the mock, and may not be his.
- It is a CELL, not a flag: the flags are spent (section 28 took the bit
  pencilled for it). Every span-level textured object takes it or none.
- **Measured before it was built**, in the law's tally: 2.6 to 4 times
  fewer ladder beats on four carts, and a picture 27 pixels of 59,668
  different on the paved floor, 2,164 of 71,777 on the rolled one.
- In silicon the ladder is untouched and nothing is muxed into it. For
  the anchor ahead the plane accumulators are themselves moved sixteen
  pixels on, the ladder runs as it always does, and they are moved back:
  two beats more an anchor, and no new path through the divide. Then a
  pixel is a beat.
- **On the silicon's meter**, the worst frame: `paved` 864,600 clocks to
  603,967 (100% of a frame to 70%), `strata` 836,907 to 609,273,
  `behind` 547,848 to 298,665 (63% to 35%). A third of a frame is the
  clear and the flush, which no pixel's cost touches.
- `anchored.zol`: behind.zol's rolled planes and boxes, a repeating
  ceiling, a plane the cell does not touch, and the cell off for a
  quarter of every 64 frames. Crossed 130 frames first time. Ten Verilog
  mutants, all caught.
- **`paved.zol` is 600 clocks over a frame** at its worst (864,600) as it
  stands, without the cell. It was never metered when it was written.
  Left as it is and said here.
- The cell stood first at 16273, which is where `placed.zol` writes its
  plate past the count; a test that no other cart sets the cell found
  it. 16277.
- Not fitted at this writing.

## 33. Light a pixel (2026-11-29)

`spec.PLATE_LIT`, bit 31 of a plate's stride word: two words a pixel. The
first is a plate's word; the low byte of the second picks one of the 256
levels of the light table (`spec.LIGHT_TAB`), the table a lit body's
corners already read. The colour is scaled by it. With no table the plate
is its own colour.

- This is the design's LIT PLATE, the third weight, and the row of the
  comparison it claimed as having no counterpart: a painted room relit by
  a table the program rewrites, with nothing re-drawn.
- **Nothing in `zgpu.v` moved.** `zeta_top.v`'s feeder pairs the words,
  reads the level from a 256-entry copy of the table (DMEM is the
  geometry's while the bands are painted), scales the three channels and
  hands over a pixel already lit. The copy is made once a frame, 64
  words, and only in a frame that lists a lit plate.
- **About four clocks a pixel**, the far memory's two words bounding it.
  The whole glass lit would be 43% of a frame.
- `relief.zol`: a 64 x 48 relief of domes, each pixel naming one of 256
  facings; the program turns the table a notch a frame, and a lamp goes
  round the domes. Four lit plates (sliding, off the top left, by a
  stride off the bottom right, standing), a clear hole, a box swimming
  through, and one frame in eight with no table. Crossed 40 frames first
  time; GLASS passes. Ten Verilog mutants, all caught.
- What the byte means is the cart's. Nothing here bakes a normal: a
  baker that writes plates with facings is his tool to make, and the
  light is one grey level a direction, as the bodies' is.
- Not fitted at this writing. Section 32's fits are still out.

## 34. The device is full (2026-11-29)

Sections 32 and 33 were written before their fits. The fits:

| build | seed 19 | seed 3 |
|---|---|---|
| + the crown at anchors | **18,574 ALMs: does not fit** | **18,543: does not fit** |
| + light a pixel | **18,565: does not fit** | -- |
| anchors with one adder a plane, + lit | **18,415: does not place** | **18,386: does not place** |
| + twelve small multiplies in the free DSPs | 18,230, 66/66 DSP, **setup -0.968** | 18,213, **setup -1.041** |
| the blend's three back in logic | 18,280, **every corner met, setup +0.064** | 18,308, **setup -0.690** |
| light a pixel WITHOUT anchors (`retina/lit-only`) | 17,835, every corner met | 17,853, every corner met |

- **Light a pixel is nearly free** (the plates' build was 17,927 to 17,939;
  with the lit plate's multiplies in a DSP it is less). It fits at both
  seeds with room.
- **Anchors cost about 470 ALMs**, three times what was estimated before
  building, and the device had 550. With them the build is 99% of the
  logic, all 66 DSPs and 306 of 308 blocks.
- **It fits at the committed seed and not at the other.** Seed 19 meets
  every corner by 64 picoseconds. Seed 3 misses on `zgpu v -> cacc`, by
  0.690 ns: the one adder a plane, whose SIGN is now chosen by which way
  the walk steps, and that is decided from the edge functions late in
  the clock. Two adders with the sum chosen (as before anchors) would
  mend the path and cost about 80 ALMs the device may not place.
- The all-DSP build's one failing family was the blend
  (`s2_col -> s3_c`); the fog's and the tint's multiplies in DSPs met
  timing, and stay there.
- **This is not a build to trust on glass as it stands**: one seed, 64 ps.
  Section 19's rule was two seeds. What gives is not decided here.
- Faces a frame (one store, 4,096 faces) is not started and cannot be on
  this build: it wants blocks and logic, and there are two blocks and
  200 ALMs.

## 35. Room (2026-11-29)

He said: make room, finish what is left, and drop the field.

- **The field is dropped.** It was a mock (`exp/field`) and a section of a
  design; nothing of it is in this tree, so nothing comes out. It is not
  to be built.
- **The instruction cache goes back to 1,024 words.** Section 23 took it
  to 4,096 for one parameter and recorded the gain, 3% of TND's busiest
  frame. It did not record the price, because the fit before it was not
  set beside the fit after: 15,791 ALMs to 16,533, and 291 blocks to 303.
  742 ALMs and 12 blocks. The valid bits are flops, cleared at once, and
  there were 1,024 of them. On a full device that was the dearest 3% on
  it, and it was mine.
- **The anchors' failing path is mended**: an add and a subtract a plane,
  their operand chosen from registers, the sum chosen late -- where
  section 34's one adder had its sign chosen late.
- The fit of both is asked for and is not in at this writing.

## 36. Four thousand cart faces (2026-11-29)

Faces a frame, without the rewrite. Zeta-1's one store is the largest
edit to the sequencer since the clipper. What it GIVES is "twice the
faces", and the thing that held cart meshes to 2,048 faces was two block
memories 2,048 deep. Section 35 gave back twelve blocks.

- `spec.CM_FMAX` is 4,096. `zmesh.v`'s face and colour memories are
  twice as deep (eight blocks) and the faces' base in the object table
  is twelve bits. The corners stay at 2,048: a closed mesh has about two
  faces a corner.
- **It found a bug that had always been there.** An object the sequencer
  passes over at `S_OT1` -- a cart mesh the loader refused, or a mesh
  address that is not one -- cleared its claim on the vertex cache and
  not on the face bins, so it moved the bin cursor on by a face count
  that was not its own. While the total stayed under 4,096 bins nothing
  showed. `cartfaces.zol` lists eight meshes of 500 faces, a ninth that
  does not fit, and a small one after: 4,000 + (500) + 30 went round the
  end of the bins and onto the first mesh's. Nineteen pixels. One line.
- `cartfaces.zol`: 4,030 cart faces a frame, 351,000 clocks (the faces
  are small on purpose). Crossed 30 frames; cartmesh, cartcrowd, crowd
  and binfull cross as before.
- **This is not the one store.** DMEM meshes still go their own way, a
  cart mesh still cannot carry a colour a corner, and the program still
  waits for the picture. Those are the rewrite.
- Not fitted at this writing.

## 37. One build, three seeds (2026-11-29)

Sections 32 to 36 each ended "not fitted". This is their fit.

**What is in it**: everything to section 36 -- the far memory read as a
run, the early reject, repeat, joined pages, the aims a frame and a band,
plates placed and lit, the crown at anchors, 4,096 cart faces -- with the
instruction cache at 1,024 words.

| seed | ALMs of 18,480 | M10K of 308 | DSP of 66 | worst setup | run |
|---:|---:|---:|---:|---:|---|
| 19 | 17,916 | 302 | 65 | +0.207 | 46294199725 |
| 3 | 17,907 | 302 | 65 | +0.572 | 46294202694 |
| 11 | 17,912 | 302 | 65 | +0.449 | 46294205785 |

The suite on the head before the last change of mapping: 54 subsystems,
108 gate runs, every cart witnessed against its own claim.

**How it was reached, and what each step taught.**

- **The dearest thing on the device was not looked for until the device
  was full.** The instruction cache at 4,096 words: 742 ALMs, 12 blocks,
  3%. It was found by reading two fits side by side that had been
  recorded in different sections.
- **A memory's depth is a price.** The face store at 4,096 deep took 21
  blocks, because an M10K that deep is two bits wide. Cut at 2,048 it
  takes 16. `max_depth` again (section 21 said so of another memory).
- **Small multiplies, three ways, on one path** (`tmem -> s2_col`, the
  texel through the tint and the fog):

| the tint's and the fog's | ALMs | seed 19 | seed 3 | seed 11 |
|---|---:|---:|---:|---:|
| both in DSPs, 307 blocks | 17,771 | +0.514 | **-0.036** | -- |
| both in logic, 307 blocks | 18,043 to 18,203 | +0.101 | **did not fit** | +0.205 |
| both in DSPs, 302 blocks | 17,620 | +0.830 | **-0.041** | **-0.021** |
| the tint in logic, the fog in a DSP | 17,754 | **-3.495** | **-3.139** | **-2.962** |
| both in logic, 302 blocks | 17,912 | +0.207 | +0.572 | +0.449 |

  One of each is the worst by three nanoseconds: it was tried as the
  compromise and is the opposite of one. Both in logic costs 290 ALMs
  over both in DSPs and is the only row with no failure in it -- once
  the blocks were not at 307.
- **Estimates this round**: anchors, 200 ALMs guessed and 470 fitted;
  the six multiplies back in logic, 120 guessed and 290 to 430 fitted.
  `methods/README.md` says fit before pricing. It was right both times.

**What is not in this build's evidence.** No Pocket. The suite ran on the
commit before the tint and the fog went back to logic; the mapping
changes no logic's meaning, and six carts crossed after it, but the whole
suite has not run on this exact commit.

## 38. Four pads (2026-11-29)

The core has been handed four controllers since its first build
(`cont1_key..cont4_key`) and read one. `REG_PAD2` was law-first: the
virtual machine latched it, TEAR NOT DEMON's second fighter used it, and
the silicon wrote nothing there -- `SiliconMachine.frame` refused a
second pad out loud rather than diverge.

**The law.** `REG_PAD3 = 16278`, `REG_PAD4 = 16279` (the cells beside
`REG_PAD2` are the card's diagnostics). All four are latched at the
frame's first instant; 0 is nobody, which is what an empty port reads.
A trapped frame latches none of them, as it latched none before.

**The silicon.** One 48-bit register beside `pad_l`, one state (`I_WPX`)
that stays three clocks and writes the three cells. The frame's program
starts three clocks later than it did. TEAR NOT DEMON and five witness
carts (placed, anchored, aimed, far, voice) crossed 60 frames each on
the new silicon, picture and sound, and the game again with all four
pads driven. The Pocket shell maps controllers two to four
exactly as it maps the first.

**The tape.** A tape is the pads, so it had to grow, and a session on
one pad should not pay for seats nobody took. `ZTP1`:

    more << 31 | frames << 16 | pad 1        a run, frames 1..32,767
    pad 3 << 16 | pad 2                      } only when `more`:
    pad 4                                    } someone else spoke

A run nobody joined is one word, as in `ZTP0`; with company it is three.
The recorder writes the zero that ends the tape first, then the two
words of the others, then the run's own word last -- so the tape is
still whole at every instant. `ZTP0` is read as it always was
(`tape.decode`, `tape.read` give the first pad's words from either
form; `decode4`, `read4` give four). The text tape takes one to four
words a line. `zeta replay`, the profiler and the session reader
(`zeta/experience.py`) drive all four from a tape; the session reader's
pad column is still the first pad's.

What the run's length gave up: a held pad splits every 32,767 frames
(nine minutes) where it split every 65,535.

**Witness.** `quartet.zol`: four cubes, each obeying one pad, the outer
two across the panel's edges. `zeta cross --pads 4` drives every pad to
its own rhythm (`cabinet.wiggle`); by default the cross still drives
only the first, because a second pad that speaks takes TEAR NOT DEMON's
red fighter from the machine for good, and that cart's cross should
keep meaning what it meant.

| broken on purpose | caught by |
|---|---|
| pads 3 and 4 in each other's cells | cross, frame 0 |
| the latch stops after pad 3 | cross, frame 1 |
| pad 2 a frame late | cross, frame 2 |
| the three writes never happen | cross, frame 0 |
| law: pad 3 not latched | the suite's claim (0 frames moved, 20 asked) |
| recorder: a change on pad 3 alone is not a new run | tape tests, after the session was given one |
| recorder: the held run's count forgets `more` | tape tests |
| recorder: the zero lands one word on, not three | tape tests, after they asked for the zero every frame |
| recorder: the next run starts one word on | tape tests |

Two of the recorder's four survived the first tests. The session had no
frame where only the third pad moved; and the decoder's own tolerance of
a tape cut inside a run read a dirty word as a clean end.

**Fitted**, four corners, two seeds (worst slack is setup, slow corner):

| seed | ALMs | M10K | DSP | worst slack | was (section 37) | run |
|---:|---:|---:|---:|---:|---:|---|
| 19 | 18,002 | 302 | 65 | +0.440 | 17,916 | 46315955132 |
| 3 | 18,173 | 302 | 65 | +0.551 | 17,907 | 46315958345 |

86 ALMs at one seed and 266 at the other, for three 16-bit latches, a
state and a wider recorder: guessed at 60. The second number is as much
the seed as the pads -- the same RTL differs by 171 between the two --
and 307 ALMs are left at the worse of them.

The suite on this commit, alone: 55 subsystems, 110 gate runs, every
cart witnessed against its own claim.

**What is not in this evidence.** No dock: four controllers have never
been plugged into this core, and what an empty port's `cont_key` holds
is taken from the framework's documentation, not seen. The glass
harnesses tie pads two to four to zero.

## 39. The seal (2026-11-30)

A tape and its cart reproduce a session exactly; nothing on the machine
said that they had. The seal is one word that does.

**The law.** Each frame the machine folds into one 32-bit word the five
words it latches (the frame's number and the four pads, as address and
value) and then every store its program makes, in order:

    seal <- ((seal rotated left 5) xor address) + value      mod 2^32

A trapped frame folds nothing. At the frame's very end -- after the
movers, the loads and the paint -- the machine writes the word to
`REG_SEAL` (16280). So a program reads the seal of the frame before; a
word anything else left in the cell is gone by the next frame; and a
state image needs nothing new, because at a frame's end the cell is the
seal (`restore` and the simulator's loader read it back from there).

**The tape.** `ZTP1`'s header word 3, reserved until now, is the seal as
the last recorded frame began. `zeta replay` reaches that frame and
compares: the same word, or `NOT THE SESSION`.

**The silicon.** One adder beside the program's memory port in `zvm`,
fed by a store or by the five latching writes; one write at `I_FIN`. The
recorder's strobe moved a clock earlier (`I_WF`), where the pads are
already latched and the frame has not yet been folded in.

**Witness.** `sealed.zol` draws the 32 bits of its seal as 32 cubes,
makes a plain store and a computed one each frame, stores a forgery into
the seal's own cell every frame, and one frame in eight aims the mover
at it. Crossed on four pads, through the video head.

| broken on purpose | caught |
|---|---|
| rotated by 4 | cross, frame 1 |
| indexed stores not folded | cross, frame 1 |
| pads 2 to 4 not folded | cross, frame 1 |
| the cell not written at the frame's end (the forgery stands) | cross, frame 1 |
| the address not folded | cross, frame 1 |
| the frame's number not folded | cross, frame 2 |
| law: the cell never written | the suite's claim |
| tape: one bit of any of the four pads, at one frame; another cart | `tape.sealed` (tests) |

**What it is not.** These are my choices, not the developer's, and each
is a place the design could go the other way:

- It convicts a replay; it does not name the frame. The tape holds one
  seal, the last. A seal a run would name the run, for a word a run.
- It seals what the program STORED. An answer the machine wrote back
  (VIS, PICK, the card's words) is sealed only through what the program
  did with it.
- It is a check, not a signature. The fold is an adder.
- It is the seal of the SESSION, from power-on. A game launched through
  the film and the shelf holds a different seal from the same game
  booted directly (`tests/test_shelf.py` found this: the one cell of the
  game's world the column changes). So a cart that reads its seal can
  tell how it was launched. The other way -- the seal begun again at a
  launch -- would make the column invisible and a tape's seal blind to
  everything before the launch.
- The paper design (`ZETA-RECIPROCAL-DESIGN.md`, 4.5) kept the tape in
  far memory the mover refuses to write. This one is in the recorder's
  SRAM, because a tape in the SDRAM has no way off the Pocket yet.

**It did not fit, and what made room.**

| build | seed 19 | seed 3 | M10K | runs |
|---|---:|---:|---:|---|
| four pads (section 38) | 18,002 | 18,173 | 302 | 46315955132, 46315958345 |
| + the seal | 18,331, +0.402 | **did not fit** (18,328 asked) | 302 | 46331890190, 46331892799 |
| + two memories into blocks | 17,984, +0.453 | 17,976, +0.830 | 304 | 46335553983, 46335556414 |

The seal was guessed at 150 ALMs and cost about 330 at the one seed that
placed it: 54 in `zvm`, 60 in the recorder, and the rest spread through
`zeta_top` in a way one fit does not explain. A third wrong estimate in
three sections, each low by half or more.

The room was not in the seal. Two memories were built out of logic cells
with memory blocks lying free: the light table's copy (256 x 6, eight
MLABs and a read mux) and the identity plane's delayed row (322 x 10 --
its own comment said "one MLAB"; it was eleven). Both already read a
clock late, so each became a block by changing a word. Together with a
second copy of the seal dropped from the recorder: 347 ALMs back at seed
19, for two blocks. The build with the seal is now smaller than the
build without it was.

Still in logic, and next if room is wanted again: the triangle queue
(32 x 550 bits, about 28 MLABs -- 14 blocks, which are not there), the
sound's two event memories and the far FIFO (64 deep each, about ten
MLABs between them, three blocks).

**What is not in this evidence.** No Pocket. The full suite ran alone on
the commit with the two memories moved: 56 subsystems, 112 gate runs,
every cart witnessed; TEAR NOT DEMON crossed 120 frames after it.

## 40. The clear's colour (2026-11-30)

The one piece of the Zeta-1 design's stage 1 that stands without the
store's rewrite (its A3). A frame with no backdrop plate cleared to a
constant, `0x101018`; a cart that wanted a sky drew a triangle over the
whole glass, every pixel tested and written twice.

**The law.** `CLEAR_SET` (16281): the colour the clear lays down,
0xRRGGBB. Zero is the constant, so every cart reads as it did. Black is
`0x000001`. Read with the other requests, after the program.

**The silicon.** One more cell in the request sweep, fifteen bits held,
and the pixel engine's clear takes them where it took the constant.

**Witness.** `sky.zol`: three turning cubes, one through the clipper,
in front of a colour that walks through all three channels, with zero,
black, and a word whose only set bits are its top byte each in turn.
Crossed 60 frames, through the video head.

| broken on purpose | caught |
|---|---|
| zero is black, not the constant | cross, frame 4 |
| the top byte counts as colour | cross, frame 12 |
| red and blue exchanged | cross, frame 0 |
| the cell never read | cross, frame 0 |
| law: the clear ignores the cell | the suite's claim |

**Fitted at one seed of two, and why the other missed.**

| seed | ALMs | worst setup | run |
|---:|---:|---:|---|
| 19 | 17,938 | +0.677 | 46352288230 |
| 3 | 17,911 | **-0.106** | 46352290987 |

Seed 3's miss is not the clear's. The path is `cram0_dq -> r_data`: the
framebuffer chip's data pins into the register that samples them, which
the fitter's retiming had moved away from the pins. Nothing in this
change is near it; the seed was. The register is now held in the I/O
cell (`dont_retime`, `FAST_INPUT_REGISTER`), and section 41's fits are
the test of that. The suite on this commit, alone: 57 subsystems, 114
gate runs.

**What it has not done.** The design measured the palace's sky triangle
at 3.7 points of a frame. That saving is the game's to take: no cart but
the witness sets the cell, and TEAR NOT DEMON is unchanged.

## 41. A seal a run (2026-11-30)

Section 39's tape held one seal, the last: a replay was convicted or
not, and nothing said where. The developer's loop is play, replay,
change the game -- and "the replay is good up to here" is the sentence
it needs. Asked for by the developer on 2026-11-30, who accepted the
price below.

**The tape.** `ZTP1`'s header word 3 is flags now; bit 0 says every run
ends in one more word, the seal as the run's LAST frame began. The
recorder rewrites it with the count each frame the run is held, and at a
new run writes the zero that ends the tape, the other pads' words, the
seal, and the run's own word last -- still whole at every instant.
`tape.sealed` walks the runs and returns the first that differs: "the
replay is the recorded session up to frame A and is another by frame B".
A tape made without seals (by hand, by a tool) sets no flag, costs what
it did, and proves nothing either way.

**The price.** A solo run is two words where it was one, and a run with
company four where it was three: the recorder's 64 KiB holds 8,190 solo
runs where it held 16,380.

**How fine it is.** As fine as the runs. A pad held still for nine
minutes is one run and one seal; a fight is a seal every few frames.

| broken on purpose (the recorder) | caught by the tape tests |
|---|---|
| a run with company keeps its seal one word on | 3 fail |
| a held run's seal is not refreshed | 1 fails |
| the flag is not set | 7 fail |
| the next run starts as if unsealed | 7 fail |
| the seal's two halves exchanged | 1 fails |

In the law: one bit of any of the four pads changed at frame 17 of a
40-frame session is placed between the last run that ended before it and
the first that ended after (`tests/test_tape.py`).

**Superseded in section 39:** "header word 3 is the seal". No Pocket ever
wrote that form.

**Fitted** (sections 40 and 41 together: the clear's colour, the capture
register held at its pins, a seal a run):

| seed | ALMs | M10K | worst setup | worst hold | run |
|---:|---:|---:|---:|---:|---|
| 19 | 17,955 | 304 | +0.176 | +0.292 | 46355875282 |
| 3 | 17,986 | 304 | +0.857 | +0.297 | 46355877531 |

Seed 3, which missed by 0.106 ns on the chip's data pins, has 0.857 ns
with the register held there. Seed 19 passes with less than it had
(+0.677 before): one fit each way is not a measurement of the change.

## 42. Three witnesses that could not run (2026-11-30)

`zeta budget` on every suite cart, worst frame against 90% of 864,000
clocks. Three were over and none was declared:

| cart | was | why | now |
|---|---:|---|---:|
| `cartmesh` | 203% | its near-plane pass reused a ninety-face lump half a unit across, 0.4 from the lens: the glass painted ninety times | 61% |
| `mural` | 124% | the joined mural, three units square at 6.5 | 82% |
| `paved` | 99% at rest, 117% as the eye advanced | the eye travelled ten units, through the boxes; a box filling the glass on the per-pixel path | 82% |

- `cartmesh` has a lump of fourteen faces for the near plane. Two
  guesses were wrong first (the rank of big lumps: their size, then
  their place) and the frame's cost did not move by a clock for either,
  which is what said to print the cost a frame and look.
- `mural` is 2.3 units square at 7.5.
- `paved` lists nearest first (a hidden textured pixel leaves early,
  section 26: seven points by order alone), its eye travels a quarter as
  far, its wall stands further off and is read a level a row, and its
  floor is six quads square.

Each still witnesses its claim (57 of 57), crosses, and passes the video
head. The whole gate passes now, every suite cart, none declared over.
It was not in CI, which is how three went over unseen; it is a job in
`gates.yml` from this commit. It reads ten frames a cart, which is how
`paved` looked like 99% and was 117% when its eye had moved: the three
above were measured over 120 to 140.

CI caught one thing these edits left behind: `gen_anchored.py` borrows
`paved`'s floor, so cutting that floor to six quads made the anchors'
generator stop reproducing its own cart (the regen job, run
46364896191). `anchored.zol` was never changed; its generator now asks
for seven by name. The budget job passed in CI on its first run.

## 43. One store, counted before it is cut (2026-11-30)

The developer asked for the Zeta-1 design's stage 1 to be started. The
contract says count bits first. Counted, it does not close on this
build, and the reasons are below so that the choice is made knowingly.

**What the picture reads from DMEM after its first band today** (from
`silicon/zseq.v`): for every face in every band, the face's index word
and its second word; for a gouraud or textured face, its three corners'
attribute words as well. Cart meshes read the same shapes from `zmesh`.
One store means all of that comes from memories of the machine's own.

**What those memories must hold, exactly** (from `zeta/gpu.py`):

| | bits | why not fewer |
|---|---:|---|
| a face's second word | 31 | a lit face's corners are its own 8:8:8 colour times each corner's level, so the colour cannot be lit once and stored at 15; blend takes 5 bits of sixteenths and 2 of mode |
| a corner's attribute | 24 | a gouraud corner is 8:8:8 through the clipper; uv is 14 |

**Blocks** (308 on the chip, 304 used):

| | today | one store |
|---|---:|---:|
| faces' index words, 4,096 x 25 | 10 | 10 |
| faces' second words, 4,096 deep | 6 (15 bits) | 14 (32 bits) |
| cart vertices in model space, 2,048 x 48 | 10 | 0, if vertices are transformed as the loader streams them |
| corners' attributes, 4,096 x 24 | 0 | 10 |
| | **26** | **34** |

Eight more, four free. The census (every suite cart and the palace,
maxima over their runs): the palace peaks at 1,710 vertices and 2,340
faces; only `binfull`, whose subject is the limit, passes 4,096 faces.
So the limit is not what stops it. The blocks are.

**Three ways it could close, none of them mine to pick:**

1. Texture pages 20 -> 12, as the design assumed (about 21 blocks).
   Changes what `pagemax` and `pages` mean, and any game using more than
   twelve.
2. Gouraud corners and lit faces at 5:5:5 (attributes 15 bits in 6
   blocks, second words 22 bits in 10: 26 in all, as today). Every gouraud and
   lit picture moves by rounding. No cart's picture stays bit-identical.
3. The cart loader's FIFO in the Pocket shell is 12 blocks (2,048 x 57).
   Halved it gives 6. Its depth was set against the bridge on a real
   Pocket; nothing here can say what is safe.

And in every case the model-space store goes only if the loader feeds
the transform directly, which is the largest edit to the sequencer since
the clipper, with the device at 97%.

**Not started.** What stage 1 would buy without stage 2 (the program
beside the picture) is corner attributes for cart meshes; the face limit
is already 4,096 for every mesh. Its larger purpose is stage 2, which
waits on a decision of its own: PICK and VIS a frame older.

## 44. An outline colour per object (2026-12-07)

**Why.** The outline was one colour a frame (`EDGE_RGB`). TEAR NOT DEMON
uses it as a signal -- a body that tells is yellow, one stung silver, one
executed white, the one just chosen red -- and with one colour every body
on the glass, and the player, changed together. The player: "the color
outlines are not per enemy, its all synced and with the player too"; a
cart-side stopgap (outline only the body the colour is about, for the
frames it is coloured) took the black line off everyone else; "do the
hardware change its an important effect".

**The law** (`spec.EDGE_PAL`, build 110). An outlined object chooses one
of four colours with the top two bits of its `angles` word, which neither
machine read. 0 is `EDGE_RGB` as ever; 1, 2, 3 are 5:5:5 in two new cells
(14081, 14082). An edge pixel takes THIS pixel's owner's colour if it
asked for a line; else the left neighbour's, if the edge is against it
and it asked; else the one above's. A cart that leaves the two bits
nothing is outlined exactly as before (`tape.SAME_LAW` takes 109).

The flags word had no bit left (tests/test_registry.py says so); the
angles word's two were the only unlegislated bits an object had.

**The silicon.** The choice rides the owner's word from the sequencer
through the triangle queue (552 bits an entry, was 550) and is kept
BESIDE the identity plane, not in it: `icmem`, 10,304 x 2 bits, stacked
4,096 deep. The delayed row is twelve bits wide in the block it had. The
flush picks among four 15-bit colours. The register sweep's last two
codes (62, 63) read the two cells; `dsel` is full.

**Counted in bits, not yet fitted:** 20,608 bits, three M10K as told --
of the four the device had free (304 of 308 at section 41). ALMs: two
12-bit registers widened, 46 flops of palette, a 4:1 mux fifteen wide on
the way to the framebuffer; a guess, and the last three guesses here ran
low by half. **The fit has not been run.**

**Fitted (2026-12-07, CI run 47815991049, commit 779c0c1, Quartus
25.1std, 5CEBA4F23C8):** every corner met. ALMs used in final placement
18,084 of 18,480 (98%). M10K 307 of 308: the new plane took three, as
counted. Worst setup slack +0.677, worst hold +0.122, on the core's
clock. One block and 396 ALMs are left.

**Witnessed.** `carts/witness/edgepal.zol`: four outlined cubes, one in
each colour, two overlapping, one across the glass's left edge (through
the clipper), the angles word rewritten every frame. The suite's claim
wants all four colours on the glass and no line in any other.

| broken on purpose | caught by |
|---|---|
| the flush draws `edge_rgb` for every edge (the machine before) | cross, frame 0: 493 pixels |
| the choice dropped in the model (`edge_cols` is one colour) | the suite's claim |
| the left neighbour's colour taken without "the edge is against it" | **NOT CAUGHT**: it differs only at column 0, where the register holds the row before's last pixel; no cart here puts an un-outlined pixel there under an outlined one |

**Crossed.** `edgepal` and `edged`, 12 frames each; the palace's film
cart using it (TND_EDGEPAL=1), 420 frames; the palace's film cart not
using it, 420 frames. The lint ratchet rose 116 -> 118, both the new
plane's indices (accounted in tests/test_lint.py).

`zeta suite --gate cross`, after the above was written: 58 subsystems,
58 gate runs, pass.

**Glass, 2026-12-07: NOT CLAIMED.** On the Pocket (this fit, the palace
with TND_EDGEPAL=1, one session of 52,008 frames) the player said: the
UI's textures went wrong partway through, and on leaving the game it
froze. Observed: the model replays that tape with a clean UI and no
fault; the card's music file again held 576 words of the film's head
(the card-write fault of 2026-12-06, not this change). Supposed, not
shown: the far memory misread on this fit -- the SDRAM pins' registers
are not in the I/O cells in either fit (fit report: Input Register no,
Output Register no), so their timing moves with every placement. The
card went back to build 109. Until a 110 fit runs a session clean on the
Pocket, this capability is witnessed, crossed and fitted, and not seen.

**Build 111: the far memory's registers at the pins.** `silicon/zfar.v`:
the address, bank, command, data-out and output-enable registers are
told to sit in the I/O cells, and the data bus is sampled every clock by
a register that does nothing else (in the I/O cell too), taken into
`rdata` a clock later -- a read word's ack is one clock later than it
was. No law changes. Crossed: the suite, 58 of 58; the palace's film
cart, 420 frames. Whether it cures what the player saw is glass's to say.

## 45. Three times the tape (2026-12-09)

**Observed.** His two sessions of 2026-12-08 (`build/tapes/20261208-225445.ztp`,
`20261208-233628.ztp`) both stopped at 16,381 runs -- ZTP1's 128 KiB full
-- at 33.4 and 26.9 minutes, and he played on past it. In those 32,762
runs: no frame with company; 93% of runs changed exactly one button of
pad 1 (15,349 and 15,268); 92-95% were 15 frames or shorter; none longer
than 2,047. Every run paid a 32-bit word and a 32-bit seal. He said yes
to a recorder that holds longer sessions.

**ZTP2** (`zeta/tape.py`, `pocket/zeta_tape.v`, build 115). The same
header under 'ZTP2' (word 3: SEALED | 8 << 16), then 16-bit halves --
the SRAM's own width. A run that flips one button of pad 1 from the last
run's, nobody else speaking, is ONE half: `1 | bit << 11 | frames`
(to 2,047). Any other run is `0 | more << 14 | frames` (to 16,383), pad 1,
and pads 2-4 when `more`. The form is chosen when the run begins; a run
held to its limit goes on as a new run. Runs 0, 8, 16, ... carry the seal
(two halves), rewritten each frame it is held. A zero half ends the tape.
Whole at every instant as before: the zero after, then the body, then
the run's first half last.

**Measured on his two tapes** (re-encoded; `encode` round-trips both,
seals included):

| encoding | halves for 225445 (33.4 min) | holds | 233628 (26.9 min) | holds |
|---|---:|---:|---:|---:|
| ZTP1, a seal a run | 65,524 | 33 min | 65,524 | 27 min |
| ZTP2, a seal a run | 50,176 | 44 min | 50,256 | 35 min |
| ZTP2, a seal every 4th | 25,606 | 86 min | 25,686 | 69 min |
| **ZTP2, a seal every 8th** | **21,510** | **102 min** | **21,590** | **82 min** |
| ZTP2, a seal every 16th | 19,462 | 113 min | 19,542 | 90 min |

Eight was chosen: about three times the play, and a parting still named
to within eight runs (under a second of his fighting). Going further buys
little; the seals were the bulk, the half-word runs the rest.

**Supposed, not shown.** That later sessions look like these two (one
pad, mostly single-button changes). A session of two-button chords costs
2 halves a run plus seals: 29,122 runs, 1.78x ZTP1, at worst for one
pad (`test_a_tape_of_whole_runs_fills_and_stops_whole`).

(The recorder's header comment cites "frontiers 41, 46" for this
section; it is 45. Left as fitted: the bitstream's source stamp is by
bytes.)

**Proof is coarser.** `head['seals']` keeps its shape, (frame, seal),
one an eighth run. `tape.sealed` and the seal walkers need no change.
ZTP0 and ZTP1 tapes still decode and replay; 114 joins `SAME_LAW`.
ZTP2's magic has its low bit clear already, so the glass's "low bit comes
back clear" (section 41's tapes) cannot touch it.

| broken on purpose | caught by the tape tests |
|---|---|
| silicon: the flipped bit's index, two bits exchanged | 1 fails |
| silicon: the seal on runs 1, 9, ... not 0, 8, ... | 1 fails |
| silicon: a new run's halves written in the wrong order | 1 fails |
| silicon: a held run's seal not refreshed | 1 fails |
| reference: the seal on the wrong runs | 1 fails (the halves pinned by hand) |
| reference: the bit field moved | 1 fails (the halves pinned by hand) |

**Crossed.** `zeta suite --gate cross`: 58 subsystems, 58 gate runs,
pass. Tape, seal, experience, deploy, measure, witness and resume tests:
86 passed.

**Fitted** (local, `infra/fit_ci.py carts/system/face.zol`): FIT PASS.
ALMs needed 18,030 / 18,480 (final placement 18,124); M10K 307 / 308.
The recorder fell from 248 ALMs (build 114's fit) to 204.5; the rest
moved with the placement (+104 ALMs device-wide). Worst setup / hold:
slow 85C +0.925 / +0.287, slow 0C +1.006 / +0.282, fast 85C +5.153 /
+0.130, fast 0C +5.476 / +0.116. Packaged in `build/fit-115`.
Not yet seen on glass.

## 46. A view: the picture, smaller, where the cart says (2026-12-10)

**Why.** TEAR NOT DEMON's tutorial shows a move in a window beside its
name. The player: "why not use the camera from actual gameplay?", then
"we can render into a smaller window?", then "run the zeta hypothesis".
The projection had one centre and one focal length, constants in both
machines; a cart could only move its camera, which is another picture
(tried in the game: at twice the distance he is small and low and the
body in front of him hides behind him).

**What was wasted.** `CAM_ORTHO`'s word reaches the vertex walk whole
(`d_ortho`, 32 flops since section 21's camera), and the law read a value
with its top bit set as "the perspective camera, as ever": 31 bits
carried every frame and meaning nothing.

**The law** (`spec.VIEW_TAG`, `spec.view`). In that word: bits 31:24 the
tag 0xD6, 23:22 zero, 21:20 a SHRINK s of 1..3, 19:10 and 9:0 a centre in
pixels. Then `sx = (cx << SUB) + tdiv(x * (FOCAL << SUB), z << s)` and y
alike. Anything else in the word is as it was: no cart in the tree means
something new.

- **The divisor is shifted, not the dividend**: the same quotient to the
  unit, and one shift of a number the divider already loads.
- **A shrink, never a move alone, because of the clipper.** Its five
  planes are constants with the screen's centre and the focal length in
  them (section 10; no multiplier is free). They pass
  `-(G+CX) <= x*F/z < G-CX`; at s >= 1 that is at most 17,656 subpixels,
  and any centre on a 1,023-pixel square adds at most 16,368: inside the
  rasteriser's 32,768 with the planes untouched. At s = 0 a moved centre
  would not be. So the planes do not move and a view is always smaller.
- Depth, w, the camera and the light are the whole picture's. The view
  does not cut to a window: the cart covers what it does not want seen.
  Not with the orthographic camera (that word is this word).

**The silicon.** `zeta_top.v` judges the word (an 8-bit compare, two
2-bit tests); `zseq.v` takes `dvs_xy` -- the divisor of the x and y
divides shifted by s -- at the two loads the orthographic depth already
muxed, and the centre in place of the two constants at `S_SX` / `S_SY`.
The crown's w divide keeps the vertex's own depth.

**Counted** (methods law 2): storage, ZERO bits -- no register, no
memory, no slot in the register sweep (full since section 44): the word
was already latched. Logic, AN ESTIMATE: a 34-bit four-way shift on the
divisor, two 10-bit two-way muxes on the centre, the compare -- of the
order of 100 ALMs; wide muxes are where these guesses run low, and the
device was at 97%. **Not fitted.** Timing: the shift sits before the
divider's `dvs` register, not in its loop.

**Witnessed.** `carts/witness/view.zol` (`gen_view.py`): the ortho
scene under the perspective camera, the shrink cycling 0 (none), 1, 2,
3, the centre walking, the traveller through the near plane and the
ground past the guard with a view on. Its claim: 65,486 pixels move when
the word is read as ever; all four shrinks seen; 11 triangles made by
the clipper under a view; 26 frames with none. **Its mutation
(`spec.VIEW_ON = False`) fails the witness.** 59 of 59 carts witness
their own claims.

**Crossed.** `view.zol`: 90 frames, law and simulated silicon bit-equal,
first time. Two silicon mutants (the shift left out; the centre's y left
out) both caught, at frame 21 -- the first with a view. `ortho.zol`
still bit-equal.

**Not done.** The four-corner fit (CI: needs the branch pushed). A core
for the Pocket (build 116: the card's 115 does not have it, and a cart
that asks for a view on 115 gets the whole picture). The whole suite's
cross on this tree is running at this writing.

**What became possible** (the loop's step 5): a move shown in its window
by the play's own lens; a second view of the same frame is NOT (one view
a frame); a map or a mirror would want the picture drawn twice, which is
a different generation.

**Build 116** (this tree, `exp/view-116`): build 115's source -- till now
uncommitted in the `zeta-114` worktree, builds 114 and 115 -- with the
view on it. The view was first written on a tree without builds 112-115
(`exp/viewport`); a fit of that would have been of a core the card does
not run. Here: `view.zol` crossed 90 frames bit-equal; tape, ortho and
map tests 38 passed; `tape.SAME_LAW` gains 115 (a cart that asks for no
view is 115's cart). The fit: CI, four corners, dispatched on this
branch.

**Fitted** (CI, `fit.yml` on `exp/view-116`, 68d18ce; four runs):

| seed | ALMs needed | result | worst setup (slow 85C) | worst hold (fast 0C) |
|---|---|---|---|---|
| 19 (the file's) | 17,944 | FAIL | -0.073 (`zgpu` `eacc` -> `ua_sel`, 2 paths) | met |
| 19 again | 17,944 | FAIL, the same | -0.073 | met |
| 3 | 17,952 | PASS | +0.948 | +0.120 |
| 5 | 17,937 | PASS | +0.813 | +0.075 |

The estimate was "of the order of 100 ALMs" on build 115's 18,030
needed: MEASURED, 78 FEWER with seed 3 (final placement 18,091 against
115's 18,124). The cost is inside the placement's noise; it was not a
price. The path that missed is the rasteriser's, not the view's -- but
the same source failed twice on seed 19, so a seed is part of this
build: **seed 3 is kept** (`ap_core.qsf`), all corners: slow 85C +0.948 /
+0.288, slow 0C +1.012 / +0.280, fast 85C +5.085 / +0.132, fast 0C
+5.385 / +0.120. M10K 307 / 308, DSP 65 / 66. Core 0.116.0 packaged in
`build/fit-116` (run 48675031491). Not yet seen on glass.

## 47. Bands, not rows; and two pointers judged whole (2026-12-11)

**Said.** The player brought a reading of the RTL made elsewhere (of
commit bbd28dd, build 111) and asked that it be looked at. Checked
against build 116's source and fit: its facts hold. He agreed to the
first and third of its findings as build 117.

**The face bin** (`zseq.v` `fbin`). An entry was a face's first and last
ROW, nine bits each, and one question is ever asked of it: does this
face reach this band. A band is `TH` = 32 rows, a power of two, so
`hi < tile_y0` is `hi / 32 < band` and `lo > tile_y1` is `lo / 32 >
band`, exactly. The entry holds the two BAND numbers, four bits each; a
face that reaches nothing (rejected, or lo > hi -- now tested at the
write) is the one pair no face has. 4,096 x 18 bits was NINE M10K in
116's fit (two bits a block at that depth); 4,096 x 8 is four. Nothing a
cart can see: the law has no bin. The reading said "even four blocks";
the fit's own ledger says five.

**Two pointers** (`zeta_top.v` `I_GRR2`, `I_WVR`). DMEM is 2^14 words
and both loaders judged a pointer by its low fourteen bits: `GRADE_SRC =
0x4000 + a` graded the glass from the table at a, and `WAV_SRC = 0x4000
+ a` loaded the page at a, where the law (`gpu.grade`, the cabinet's
wave bank) judges the whole word and takes neither. Both now refuse any
pointer with a bit above the fourteenth. No cart ever written does this;
the law says what happens anyway.

**Witness.** `carts/witness/stray.zol` (`gen_stray.py`): a scene whose
grading pointer is one whole memory past a real curve, and a voice whose
wave pointer goes one whole memory past a square's page after two
frames. Observed on build 116's simulated silicon: CROSS FAIL at frame 2
(800 samples) and GLASS FAIL (60,723 px). On this build's: both pass.
The suite's claim "stray" (the law takes neither); `tape.SAME_LAW` gains
116 and 117.

**Not done here.** The outline's palette plane (three blocks, the
owner's two bits copied a pixel: a lookup by owner would replace it, in
the flush's own pipeline) and a sense of ADJACENCY between two owners
(the flush already holds each pixel's owner, its left and the one
above). Other pointers cut to fourteen bits before use (`dma_dst`, the
far mover's `d_fm`, a mesh's pointer) have not been read against the law.

The whole suite on this build's simulated silicon, both gates: SUITE
PASS, 60 subsystems, 120 gate runs (every cart drawn through the narrow
bin, bit-equal to the law). The fit: CI, four corners, this branch.

**Fitted** (CI, `fit.yml` on `exp/bin-117`, d373136; three runs, all four corners met in each):

| seed | ALMs needed | worst setup (slow 0C / 85C) | worst hold (fast 0C) | M10K |
|---|---|---|---|---|
| 3 (116's) | 17,941 | +0.155 / +0.224 | +0.006 | 302 / 308 |
| 5 | 17,963 | +0.585 / +0.593 | +0.072 | 302 / 308 |
| 19 | 17,956 | +1.117 / +1.087 | +0.108 | 302 / 308 |

FIVE BLOCKS BACK (307 -> 302): the face bin is 4 M10K where it was 9, as the ledger said; no logic paid for it
(116 needed 17,952). Seed 3 met with six picoseconds of hold to spare, which is not a margin: **seed 19 is kept**
(`ap_core.qsf`) -- the seed that MISSED on build 116, the best here: slow 85C +1.087 / +0.291, slow 0C +1.117 /
+0.287, fast 85C +5.550 / +0.130, fast 0C +5.805 / +0.108. A seed belongs to a build, not to the design.
Core 0.117.0 packaged in `build/fit-117-s19` (run 48830414687). Not yet seen on glass.

## 48. Three more instructions: addk, seti, jnz (2026-12-11)

**Why.** TEAR NOT DEMON's game program is 32,657 of 32,768 words with the first of its pooled enemies in, and
its data memory is as full. The program cannot simply be given more: it lives in the low half of the Pocket's
SRAM and the tape is the other half. A 16-bit short form was counted and gains nothing (most immediates are
fourteen-bit addresses: 104% of the present size). What the program does spell out, counted in the cart
(cru1, 32,560 words, a jump's target never crossed):

| the idiom | times | as one instruction | words back |
|---|---|---|---|
| `push k` `add` | 1,668 | `addk k` | 1,668 |
| `push v` `store a`, v in 0..1,023 | 1,401 (of 1,916) | `seti` | 1,401 |
| `jz next` `jmp far` | at most 308 | `jnz far` | at most 308 |
| `push base` `add` `loadi` / `storei` | 591 / 379 | (an indexed load and store) | 970 more -- NOT TAKEN |

**The law** (`spec.OPS`): `addk` 0x08, tos + imm, wrapping. `seti` 0x09: DMEM[imm & 0x3FFF] = (imm >> 14) &
0x3FF -- a store, folded into the seal as one, the stack untouched; its address cannot be bad. `jnz` 0x36: jz
with the test turned over. One instruction is one of the frame's 65,536, as ever, so a program that fuses
spends fewer. `forge.isa3` rewrites a program's lines after `isa2`: the same words computed, the same stores in
the same order, so THE SAME SEAL (`tests/test_isa3.py`: twelve random programs, memory and seal equal, each
shorter). A cart that uses none of the three is the same cart: `tape.SAME_LAW` gains 118.

**The silicon** (`zvm.v`): `addk` is one line beside `ori`; `jnz` shares every wire of `jz`'s (`jc`,
`jc_cond`); `seti` rides DMEM's port A as a store does, its data the instruction's own ten bits. The indexed
load was left out for a reason seen before a gate was written: it would put an adder between the stack's top
and the data memory's address, the path a load's address already takes combinationally.

**Witness.** `carts/witness/isa3.zol` (27 checks: addk at the immediate's ends and the word's; seti's value,
the stack kept, the cell beside it; jnz both ways) -- green on the law; CROSS PASS on this build's simulated
silicon, and isa2's still. The suite's claim "isa3". The whole suite and the fit: CI, this branch.

**Not in this build, and why it was said to be.** The player was told 118 would also raise the sequencer's
vertex cache to 3,832 (a note of 2026-11-27: "simulated, not fitted"). It already is 3,832 in this source
(`zseq.v` `VB_CACHE`): fitted since. The note was old; nothing was there to do.

**Fitted** (CI, `fit.yml` on `exp/isa3-118`, 028c88e; three runs, all four corners met in each):

| seed | ALMs needed | worst setup | worst hold | M10K |
|---|---|---|---|---|
| 19 (117's) | 18,037 | +0.494 | +0.098 | 302 / 308 |
| 5 | 18,008 | +0.640 | +0.124 | 302 / 308 |
| 3 | 18,014 | +0.507 | +0.125 | 302 / 308 |

The three instructions cost some 50 to 80 ALMs on 117's 17,956 and no block. **Seed 5 is kept** (`ap_core.qsf`).
Core 0.118.0 packaged in `build/fit-118-s5` (run 48845838655). Not yet seen on glass; no cart uses the set yet.

## 49. A material at the flush (2026-12-11)

**Said.** The player, of the graphics: "do things with shaders?"; told what the machine gives a pixel for nothing,
"what about a zeta hypothesis for shaders?"; shown the reference machine's own painting of it
(`swarm/gfx/material1.png`: the room sunk and the bodies left; a flash on every body; a blow in white; a tell in
red; the far bodies as shapes), asked whether it should be a build: "yes".

**The observation.** Every pixel is walked once on its way out of its band -- 92,160 a frame, a clock each, 11%
of the frame -- with its colour and its OWNER in hand (the plane the outline and VIS are read from), and until the
outline nothing was decided there. A cart can light a body only by what is baked in its faces, and tint it only
darker.

**The law** (`spec.MAT_SRC`, 16282): an object that is not textured names a material, 1..3, in its flags' bits
9:8 (the page's bits); a material is a curve, 32 levels a channel, a word a level in 5:5:5; the table is three of
them, 96 words, read once a frame when DMEM is final. A pixel whose owner named one leaves the band through it,
each channel's level looked up on its own; the outline is drawn after and takes its pixels whole. Fog and light
are in the colour before; the glass's grade and the compositor after. No pointer, or one whose table would pass
DMEM, and no object has a material: every cart before this.

**The silicon.** The owner's word is fourteen bits from `zseq` to the plane (`icmem` four bits a pixel where it
was two: COUNTED, 41,216 bits, six blocks stacked 4,096 deep where there were three); the table is three memories
of 128 x 5 read where they stand at the flush (`mat_r`, `mat_g`, `mat_b`: MLAB), between the band's colour and
the outline's mux; its loader five states of the frame machine (`I_MTP`..`I_MTC`), the grade's shape, run after
the second sweep and before the cart meshes. (That was the FIRST form, and it did not fit: below.)

**Witness.** `carts/witness/material.zol`: a ground (material 1, sunk, cut by the lens), a cube flashed toward
white and OUTLINED (2), a cube aglow (3), a cube with none; the three curves change places every 32 frames by one
store. On the law 34,754 pixels are curved in a frame. CROSS PASS, 40 frames, on this build's simulated silicon;
edgepal, cartmesh and graded still cross; GLASS PASS. The suite's claim "material" (the picture moves when the
materials are switched off; all three named; one outlined; the clipper). `tape.SAME_LAW` gains 119.

**The fit: refused twice, then met (the generations that did not fit, written down).**

| round | what | result |
|---|---|---|
| 1 (`cd7272c`) | curves 128 x 5, the material in the address: twelve logic memories | REFUSED at placement on seeds 5, 3, 19: 18,810 / 18,811 / 18,848 ALMs of 18,480 (1,896 / 1,901 / 1,906 logic blocks of 1,848) |
| 2 (`e450475`) | curves 32 x 15 a channel (three logic memories), the loader level by level | NO FIT AT ALL: read straight from `cq`, synthesis took `cq` for the curves' address register and left the band's colour memory `cmem` "uninferred due to asynchronous read logic" (run 48864173832) |
| 2, twin (`exp/material-119-x0`) | 119 with NO lookup: the owner word, the plane, the loader | REFUSED: 1,852 logic blocks of 1,848. The device had no room for the widening alone |
| 3 (`bf42047`) | round 2, the curves read through a kept wire; and ROOM MADE: the VM's return stack, 240 registers and a sixteen-way choice ("uninferred, asynchronous read" in every map report since it was written), SAID to be one logic memory | seed 5 refused by ONE logic block (1,849 of 1,848); seeds 3 and 19 fit and meet every corner |

| seed | ALMs placed | ALMs needed | RAM blocks | memory ALMs | setup | hold |
|---|---|---|---|---|---|---|
| 3 | 18,174 | 18,283 | 305 / 308 | 590 | +0.632 | +0.041 |
| **19 (kept)** | 18,158 | 18,276 | 305 / 308 | 590 | **+0.767** | **+0.119** |

(Build 118, seed 5: 18,118 placed, 302 blocks, 550 memory ALMs, +0.640 / +0.124.) The plane's three blocks were
counted right; the memory ALMs are the 40 of four logic memories (three curves and the return stack). The curve
read costs the flush nothing at four corners. WHAT THIS SAYS OF THE DEVICE: it is full to the logic block -- one
seed in three is refused -- and the next thing added must bring its own room. Known room, unspent: the sine table
`zseq.sq` (257 x 16, still logic: "uninferred, asynchronous read").

## 50. The fog, dithered (2026-12-11)

**The player**, of the palace on build 119's glass: "any way we can smooth the lighting and fog?" -- and, shown
the three sums on the same scenes (cut; rounded by a 4 x 4 pattern; that and the thickness in 256ths), "lets try
a dither everything". The third was not distinguishable from the second on his scenes and is not built.

**The law** (`spec.FOG_DITHER`, bit 24 of `FOG_RGB`'s word): `out5 = (c5 * (16 - t) + f5 * t + B[y & 3][x & 3]) >> 4`,
`B` the ordered pattern `spec.FOG_BAYER`. Unfogged (t = 0) and wholly fogged (t = 16) pixels are what they were;
depth and owner are untouched, so nothing that reads the glass sees it. A cart that leaves the bit clear is
build 119's cart (`tape.SAME_LAW` gains 120).

**The silicon.** `c5 * 16` has four low bits of zero: the pattern is written into them (`zgpu` `fg_b`), and the
fog's three adders are the adders they were. Four registers carry the walk cursor's low bits beside `s1_a`.

**Witness.** `carts/witness/dither.zol`: a ground into the fog (cut by the lens), three turning cubes, the bit set
for 32 frames and clear for 32. 18,473 pixels move with the pattern on the law. CROSS PASS, 40 frames (both
sums); material still crosses. The suite's claim "dither".

**The fit.** One seed of three.

| seed | result | ALMs placed | RAM blocks | setup | hold |
|---|---|---|---|---|---|
| 19 | MISSED setup, slow corner: -0.358 on `zseq rd_addr -> zmesh vmem` (22 paths) | | | | |
| 3 | MISSED setup: -0.409 on `zgpu emsb -> ua_sel` (22), -0.208 on `zseq rd_addr -> zmesh vmem` | | | | |
| **5 (kept)** | meets every corner | 18,134 / 18,480 | 305 / 308 | **+0.247** | **+0.122** |

Neither missed path is the dither's (the fog's sum is where it was): they are the long paths every build since 116
has carried, placed worse on a device with nothing free. Build 119 was refused for logic on one seed of three;
this one misses timing on two. THE NEXT BUILD MAKES ROOM BEFORE IT ADDS ANYTHING (the sine table `zseq.sq`).

## 51. The dither's pattern, turned over (2026-12-11)

**The player**, of the palace dithered on build 120's glass: "i see some checkboarding on the floor with some of
the lighting". Half way between two levels the ordered pattern is a checkerboard, and it stood still.

**The law** (`spec.FOG_DITHER_INV`, bit 25 of `FOG_RGB`'s word): the pattern's complement, `15 - B`. The cart
sets it on alternate frames; the machine counts nothing (a picture stays its registers' alone). **The silicon:**
four exclusive-ors on the pattern's bits. **Witness:** `dither.zol` turns it over on odd frames while it dithers;
CROSS PASS, 40 frames; the claim "dither" now wants a turned frame too.

**The fit.** Two seeds of four. Seed 5 (the file's, kept): 18,145 / 18,480 ALMs placed, **+0.568 / +0.077**. Seed
19: +0.055 / +0.053. Seed 3 missed setup (-0.407 `cram1_dq -> cram_burst r_data`, -0.259 `zgpu v -> cacc`); seed 7
missed (-0.542 `zgpu v -> crow`). None is the dither's path. The device is as full as build 120 left it.

## 52. The stick, baked into the d-pad (2026-12-14)

**The player**, docked: "do analogue, and the d pad becomes a bake of the use" -- asked which of three readings, he
chose this one: the stick is read as d-pad presses; the game and its tapes stay as they are.

**The core** (`pocket/template/core/core_top.v`, `zstick_bake`, the first controller's): when the APF type field
(`contN_key[31:28]`) says 3 -- a docked controller with analog support -- the left stick's two axes become the
d-pad's four bits, OR'd with the d-pad's own. On at a half throw (0x40 out from 0x80), off only back inside a
quarter (0x20), so a stick resting near the line does not chatter into a string of presses. Any other type bakes
nothing: the Pocket's own buttons (1), a pad without sticks (2), the keyboard and mouse (4, 5), which pack other
data into `joy`. Registered in `clk_74a`, where the bridge writes `key` and `joy`, so the bits reach the machine as
the d-pad's always have.

**The law** does not move: the machine sees pad bits, and the recorder takes the pad word after the bake, so a tape
replays exactly; 121 is in `tape.SAME_LAW`. Supposed, not yet seen: centre 0x80 and up low (HID); Analogue's page
states neither. The first docked tape will show it -- a stick pushed up must read as `PAD_UP`.

**Simulated** (Verilator, the module alone): centre nothing; up on at 0x10, held at 0x50, off at 0x70; 0x50 from
rest stays off; a down-right diagonal sets both; types 1, 2 and 4 bake nothing whatever `joy` says.

**The fit that did not place** (seed 5, the first cut: a bake for each of the four controllers, eight 8-bit
comparisons each): 18,562 ALMs needed of 18,480 -- 1,871 LABs of 1,848. Cut to the first controller (the palace reads
no other) and to the top three bits of each axis: every threshold is a multiple of 0x20, so the same decisions, exact,
from a handful of LUTs. The same simulation passes.

**The fit** (the second cut). Two seeds. Seed 19: every corner met, worst setup **+0.052** (slow 0C), hold +0.120 --
kept, staged for the card as 0.122.0. Seed 5 (the file's): placed, missed setup (-0.201 slow 0C, -0.177 slow 85C).
The device is as full as build 121 left it; the margin is as thin as 121's seed 19 (+0.055).

## 53. The stick's depth in the pad word (2026-12-15)

The player, docked: "the tank and eunning turning speed is to fast for analogue stick play"; asked, proportional.
Build 123 puts the stick's sideways depth in player 1's pad word's top four bits (bit 15 while the stick holds
left or right, 14:12 how far out, 0..7); zero without a stick, so every older tape reads as before.
**The generation that did not fit.** The first cut (5b158d3): six seeds, 1,851-1,860 LABs of 1,848 (18,363-18,410
ALMs; build 122 was 17,961 and every LAB) -- the four bits, constant zero till then, brought back what synthesis had
cut. **The second cut (9159273):** the dock's pads 2-4 not wired (REG_PAD2..4 read 0; nothing here reads them).
Seed 19: 18,037 ALMs, every corner met, setup +0.385, hold +0.123 (staged); seed 5: +0.850 / +0.030; seed 11 missed.
