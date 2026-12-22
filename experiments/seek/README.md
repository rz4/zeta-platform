# The span walker, leaping (experimental, 2026-12-22)

`silicon/zgpu.v`: a seek that cannot reach coverage ends its row (strict), and an uncovered or left-going seek leaps
2 to 64 samples where a margin on the edge functions proves every sample passed over is the same (adaptive). It never
leaps while drawing. The law, the ABI and the paint order are untouched. Not merged; kept only if it fits.

OBSERVED, on the simulated silicon:

- seven probe carts (the wedge `carts/probes/seek16.zol`, its mirrors and windings, 256 of them `seekstress.zol`, a mix of
  zero-area, seam and very wide triangles) and twelve witness carts: every accepted depth and colour write the same, in
  the same order, as the walker before it; every sample leapt over re-tested, none of the other kind.
- a real TND session (20261218-232428), twelve windows of 100 frames (nine when this was first pushed, where it said eleven), each equal to the law at its end: 2-4.5% off a
  frame where geometry is drawn, nothing where it is not. Frame 636: 871,161 -> 855,131 clocks (under 864,000).
  Frames that page the program in stay far over (12,289: 1,045,832 -> 1,022,897).
- two lesser variants were measured beside it: strict (0.1-0.7%) and one leap of 16 (about 1.5-3%).

- at the session's worst stretch, frame 21,139 (1,034,045 clocks): strict 971,059, one leap 969,680, adaptive 966,173.

THE FIT. Adaptive (six sizes of leap): REFUSED -- 18,828 ALMs needed of 18,480 (run 51173118529; main needs
17,879). The lesser two are fitted next: `exp/seek` holds one leap of 16, `exp/seek-strict` the early end alone.

NOT DONE: the Pocket.
