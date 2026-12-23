# Ten thousand faces (experimental, 2026-12-22)

The player's target: 10,000 visible faces a frame, 320 x 288, 60 frames a second. The limit is the device's ALMs.
This branch: the strict walker (exp/seek-strict) and, of the Frontier-23 kit's changes, all-the-front-end (zseq.v, zeta_top.v).
The kit's own walker is left out: it does not fit (18,828 of 18,480 ALMs, run 51173118529).

OBSERVED, on the simulated silicon, `carts/probes/dense40.zol` (10,240 faces, each with a pixel of its own; one opaque
layer, small motion, eight meshes repeated, the processor all but idle), four frames equal to the law:

| build | clocks of 864,000 |
|---|---:|
| main | 1,501,541 |
| strict + the first eight | 1,199,042 |
| strict + all the front end | 844,300 |
| the whole kit | 832,681 |

It is a synthetic peak: no game's program, no overlap, repeated meshes. NOT DONE: the fit; the Pocket; a real scene.

## Trimmed (2026-12-22)

All the front end on strict was REFUSED by the fitter: 19,326 ALMs of 18,480 (run 51181786598). Each later change was then
switched off alone, and the clocks counted (dense40 / mix36 / relief36 / hall, of 844,300 / 807,885 / 910,265 / 247,436):

| change | what its loss costs |
|---|---|
| 11 a mesh in one band goes straight to it | +71,683 / +65,535 / +65,535 / 0 |
| 18 slope divides skip 20 or 8 leading zeros | +37,110 / +24,614 / +51 / 0 |
| 20 ...16 or 4 | +18,429 / +7,534 / +25 / 0 |
| 14 a flat attribute has no slope | +5,249 / +4,622 / 0 / 0 |
| 12 depths of 1..16 divide by a shift | +61 / +46 / +5,017 / 0 |
| 13 flat depth | 0 / 0 / 0 / 0 |
| 16 copies of the first mesh | 0 / 0 / 0 / 0 |

This branch now: the one-leap walker, its steps from registers, and the front end less 12, 13 and 16. dense40 (10,240
faces): 844,361 clocks, equal to the law; 70 of 70 carts equal. dense41 (10,496) misses the frame: 868,837.

Trimmed, with the steps in registers whole: REFUSED, 18,829 ALMs (run 51190256008); the same with only the first eight was 18,515, so 11, 14, 17, 18, 20-22 cost 314 together. Now with only the six signs held.

The one-leap walker with the first eight and the six signs: REFUSED, 18,456 ALMs, 1,861 LABs of 1,848 (run 51192068218). Back to the strict walker, which fitted with the first eight (18,038) and failed only on the path the signs now cut.

## The least that draws ten thousand (branch exp/gen5-min)

The first eight changes switched off alone, too. Clocks lost on dense40 / a TND window's mean (..10,499) / Hall:
3 (longer backdrop bursts) 0 / 0 / 14,350; 4 (display list outside the band) 0 / 256 / 0; 5 (read ahead) 17,138 / 3,880 / 0;
6 (identity turns) 47,764 / 2,214 / 0; 7 (zero slope) 155 / 9 / 0; 8 (no 1/w without a texture) 16,521 / 7,386 / 0;
9 (between samples) 0 / 403 / 0; 10 (twelve bits at once) 4,872 / 106 / 0. (2, the bin's misses in a pipe, has no switch.)
So 3, 4, 7, 9 and 10 are left out here: dense40 849,391 clocks, equal to the law, 70 of 70 carts equal. Not fitted yet.

The lean build on the strict walker: REFUSED by nine LABs (1,857 of 1,848; 18,394 ALMs; run 51196956713). This branch adds exp/perc-y (the boxes of PERC with two comparators fewer, exact by the flush's order; fitted alone in run 50925526499).

## The two that passed, and the card's own build under them (2026-12-22)

| build | ALMs | worst setup | worst hold | dense40 |
|---|---:|---:|---:|---:|
| strict + the first eight, signs held (exp/gen5-ten 4fad580) | 18,204 | +0.419 | +0.121 | 1,199,042 |
| the least (exp/gen5-min 4177694) | 18,238 | +0.086 | +0.119 | 849,391 |
| the least and PERC's comparators (exp/gen5-min 7540a69) | 18,252 | +0.127 | +0.111 | 849,391 |

Branch exp/gen5-127: the last of these merged onto exp/bandpack-127, what the player's card runs (the lease, the sized
multiplies, the band without its gutter), numbered 128. 71 of 71 carts equal the law; dense40 849,391. Not fitted yet.

## Build 128's first fit, and logic traded for what 127 left idle

REFUSED by ten LABs (1,858 of 1,848; seed 3, run 51208574104) and seventeen (seed 23, 51208578304), with 22 DSP blocks and
13 M10Ks unused. So: the plane products, the texture corners and the x322s take a DSP block each again (127 had them in
turns, by muxes), and the triangle queue's low bits lie in M10Ks (`TQ_BLOCKS` of 40 bits; it was 28 MLABs). 72 of 72
carts equal, dense40 849,391 as before.

## The second fits, and an old bug a sculpture found (2026-12-22)

Queue with 8 blocks (exp/gen5-127 c11e1f9): 18,010 ALMs, fits, misses 0C setup by 0.402 (v -> eacc). With 12
(exp/gen5-127b 5a8aee5): PASSES, 17,963 ALMs, setup +0.734, hold +0.060 (run 51214420778).

THEN, a scene of thirteen thousand faces (a museum scan) parted from the law, on this build and not on main. The cause
is main's and every build's since the bin: whether an object's faces fit the bin was asked by the count of the object
before it. The one-band shortcut only changed which objects ask. Fixed at S_VW; `carts/witness/binlast.zol` (14,851 pixels
wrong on main and on 127) and `tools/crowd_fuzz.py` (6 of 60 random crowds wrong before the fix; 0 of 440 after).

## On the Pocket (2026-12-22)

71c280d: fit run 51227791567 PASS, 18,021 ALMs, setup +0.266, hold +0.122; every gate green (51227793413). On the player's
Pocket as a third core, his word: "everything looks good". From the tapes it recorded: ten-thousand-faces, 7 of 7 seals
equal the law; the sculpture, 1 of 1 -- both with the tape's first frame left out, an offset not yet explained. A seal
covers the PROGRAM, not the picture. The sculpture's tape summed its cart wrong: its mesh lay across LOADER_SIG2, where the loader signs
its work, so four faces of the repeated figure were not its own. deploy.write_zbin refuses such a cart now.
