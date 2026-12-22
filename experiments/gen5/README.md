# Ten thousand faces (experimental, 2026-12-22)

The player's target: 10,000 visible faces a frame, 320 x 288, 60 frames a second. The limit is the device's ALMs.
This branch: the strict walker (exp/seek-strict) and, of the Frontier-23 kit's changes, the-first-eight (zseq.v, zeta_top.v).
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

## The fits (2026-12-22)

| build | ALMs of 18,480 | worst setup, ns | |
|---|---:|---:|---|
| main | 17,879 | +0.703 | |
| strict | 17,863 | +0.017 | passes |
| one leap of 16 (exp/seek) | 17,928 | +0.854 | passes |
| strict + the first eight (this branch, before) | 18,038 | -1.311 | fits, too slow |
| strict + all the front end (exp/gen5) | 19,326 | -- | does not fit |

The slow path was the walk's: v -> crow, a vertex difference taken in the walk's own clock. This branch now holds the
differences in registers while the box is set up (the vertices stand still), and takes the one-leap walker.

The steps in registers whole: REFUSED, 18,515 ALMs of 18,480 (run 51187607461). Only their six signs are held now.

The one-leap walker with the first eight and the six signs: REFUSED, 18,456 ALMs, 1,861 LABs of 1,848 (run 51192068218). Back to the strict walker, which fitted with the first eight (18,038) and failed only on the path the signs now cut.
