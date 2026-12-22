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
