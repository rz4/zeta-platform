# Where to look after the meter

## Band clear and memory packing

Try repacking tmem and cmem before changing the renderer. Both are 15 bits wide, an exact multiple of three 5-bit slices. The packing target assumes Quartus can implement the required simultaneous read and write behavior using 2048 × 5 M10Ks. The reported occupancy comes from the owner's whole-machine ledger. Recheck it in the specific F37 seed before spending the difference.

| Array | Source dimensions | Reported blocks | Proposed shape | Target blocks | Potential recovery |
|---|---:|---:|---|---:|---:|
| Texture tmem | 27,200 × 15 | 53 | 14 banks × 3 slices | 42 | 11 |
| Colour cmem | 10,240 × 15 | 18 | 5 banks × 3 slices | 15 | 3 |

The arithmetic yields **14 candidate blocks**, enough to meet the requested 12 if the map holds. Four free plus fourteen recovered would leave three after a second 15-block colour plane. packing.py assigned every logical word to a bank and row, wrote three slices and read every word back in reverse. This tests address arithmetic only. No RAM inference, timing, overlap or frame gain was measured.

First try a depth constraint on one array at a time. If necessary split on the upper address bits, drive only the selected bank's write and delay the read-bank selector exactly as long as the synchronous data. Preserve the tmem page stride of 1360, including level changes and the last partial bank. Check cmem read-before-write behavior during flush, blending and backdrop. Report the actual depth, width and block count for each bank. Compare clock digests and rendered pixels.

The cost could be routing and logic. A fabric 14:1 selector across 15 bits can consume much of the die's spare area. Planning range for explicit selectors is 45–110 ALMs (5–16 LABs) for tmem and 15–45 ALMs (2–7 LABs) for cmem, potentially lower if hard muxes absorb selection. No DSPs. Reject the layout if a read stage must be added without retiming consumers, RAM use rises or the design fails fit. The vertex cache already uses about 30 blocks for a 28.8-block payload. Removing 12 there by packing alone is impossible. Shrinking it changes the 4,096-word lease and the clip scratch slots near 4088.

### Why the second colour plane alone cannot promise 98,000 clocks

The S_CLR pass reads the previous colour, depth and owner information while writing backdrop or clear values behind that read. zmem also serves raster depth tests. idmem and icmem feed outlines, materials and ownership. A second colour plane alone leaves hazards on those other planes. A second complete 45-bit band needs at least 45 blocks at ideal density. A second colour plane also needs clearing, and the last standalone flush remains.

First record per-cycle reads and writes to each plane in S_CLR, S_WALK, S_PUMP and S_FLUSH. Count the earliest safe reuse of each row, including outline neighbors, gaze depth, blits and stalled CRAM output. Prototype a row handoff that forbids drawing into an unretired row and falls back to F37 for backdrop-dependent bands. A triangle can reach the last row immediately, so measure stalls before allocating RAM. Treat 98,000 clocks as the cost under investigation. Do not count them as saved.

## Texture accuracy

texture.py modifies the existing anchored witness in temporary memory, keeping frame zero, camera and program length fixed. It disables anchors via the final comparison immediate and clears OBJ_LODSPAN on the seven object records for the per-pixel control. The span and anchor rows keep the original object flags. Each run uses the unchanged F37 Verilator simulator. The comparisons are bytewise over 320 × 288 RGB pixels. These are full frame clocks for one witness.

| Mode | Clocks | Pixels differing from per-pixel | Max absolute channel difference (0–255) |
|---|---:|---:|---:|
| Per-pixel | 936,129 | 0 | 0 |
| Span LOD | 626,820 | 608 | 149 |
| Span LOD plus anchors | 347,120 | 3,021 | 223 |

The fastest view saved 589,009 clocks and changed 3.28% of pixels. Anchors alone changed 2,637 pixels relative to span LOD. The span picks a mip level at the first covered pixel, so a boundary within the span can select different detail. The 16-pixel interpolation of signed perspective coordinates can cross a texel boundary even with a small coordinate error. The comparison measures differences, not a perception threshold or temporal shimmer. Keep this path cart-selected.

For an exact path, first test spans with constant positive denominator. Recover the initial quotients and remainders, advance each numerator by its fixed gradient, then correct a predicted quotient by checking the exact signed division inequalities. Match the RTL's rounding, clipping, wrap and overflow at every step. Fall back to the existing divide whenever the certificate fails. Require a separate proof of invariant LOD or keep the per-pixel LOD calculation. Log eligible coverage and correction frequency before implementing a fast path. For varying denominators, verify bounds on the actual selected texel and mip level, including endpoints outside the span. The measured witness gives no evidence that the default can approach 1.54 clocks per pixel unchanged. An exploratory two-axis verifier might need 2–4 DSPs and 80–180 ALMs (8–26 LABs). Do the software coverage study first.

## Remaining short paths

At 51.84 MHz the nominal setup interval for a rising launch to falling capture goes from 19.29 to 9.65 ns before skew, uncertainty and duty distortion. The F37 +0.070 and +0.071 ns figures are whole-design minima. They give no endpoint-specific budget for vc or tab. Request post-fit setup to every write-data, write-enable and address pin at all corners before moving either edge. A path with less than 9.65 ns of full-cycle slack is a poor candidate unless routing changes.

* vc has registered inputs but also serves the VM lease, same-address reads, clip scratch and projection. Check read-during-write consumers and the lease-valid pipeline before trying a falling write. Test this one first only if the reports justify it.
* tab includes mesh loader outputs and local allocation cursors. Verify that ld_obj, ld_o, ml_d4 and both tops describe the same record at the earlier edge. Avoid a blanket change for one old failing seed.

Each edge experiment targets 0–10 ALMs, 0–2 LABs and no additional RAM or DSP, conditional on block inference. Neither is enabled in this kit.
