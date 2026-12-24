# Zeta Frontier 36 | Program fetch from SDRAM

Experimental patch for rz4/zeta-platform, exp/f34. The target is the time Tear Not Demon spends waiting for instructions. Keep exp/f34 as the shipping build pending the gates below.

## What the trace establishes

The supplied ten consecutive frames contain 382,629 instructions. For each miss on a simulated 1,024-word direct-mapped cache, the baseline charges 34 clocks per four-word line from the owner's brief. The candidate requests eight words from the actual patched controller in Verilator. The SDRAM model checks the bus protocol and the RTL schedules refresh. Tags start cold and persist across frames. The harness advances one clock per instruction plus the time to fetch and consume a missing line. It checks synthetic program data at every returned offset.

| Mean per trace frame | exp/f34 model | F36 refill simulation |
|---|---:|---:|
| Wait clocks | 139,559.8 | 55,341.4 |
| Difference | | 84,218.4 fewer (60.3%) |

The difference corresponds to 1.62 ms at 51.84 MHz. Individual differences span 83,200–87,859 clocks. See study.csv. The 100-frame mean in the brief covers a different sample. PC replay omits instruction-specific execution timing, concurrent data traffic, page writes, and the rest of the game. Only a full TND replay can establish net frame savings.

## Complete simulator results

All 21 frame pairs across 11 cases matched on the checks below. These are cumulative clocks for each case. A positive saving means F36 finished sooner.

| Cart or test | Frames | exp/f34 | F36 | Saved |
|---|---:|---:|---:|---:|
| far | 2 | 230,057 | 229,996 | +61 |
| edges | 2 | 229,819 | 229,771 | +48 |
| fuel | 2 | 1,576,202 | 802,753 | +773,449 |
| vpm | 2 | 257,035 | 243,186 | +13,849 |
| restore | 2 | 229,891 | 229,845 | +46 |
| examples/hall | 6 | 1,572,892 | 1,571,776 | +1,116 |
| witness/tex | 1 | 243,735 | 243,297 | +438 |
| witness/lodspan | 1 | 616,281 | 616,148 | +133 |
| witness/nearclip | 1 | 223,504 | 223,251 | +253 |
| witness/gourclip | 1 | 120,053 | 120,033 | +20 |
| witness/anchored | 1 | 347,317 | 347,120 | +197 |

The synthetic fuel loop repeatedly sweeps a program larger than the cache. Its first frame fell from 792,608 to 402,909 clocks. Hall has a small program and saved only 1,116 clocks across six frames. Some individual frames cost more, including +15 clocks on FAR frame two. The synthetic results should not be extrapolated to gameplay.

## Memory map and tradeoffs

* Boot writes still land in SRAM. Once core_en and SDRAM readiness permit it, z36 copies 32,768 words to physical SDRAM words 0xff8000–0xffffff and zeros the corresponding SRAM words. The isolated bench measured 732,451 clocks (14.13 ms) with the long SDRAM clear disabled. The core waits for migration.
* Logical FAR words in that window use lower SRAM. All addresses remain available. The upper half of SRAM stays with the recorder. A burst across the boundary switches backing store. The upper window has lower throughput and may wait for the recorder.
* Program edits invalidate the line cache. The VM retains 1,024 data words with 128 tags instead of 256. No new multiplier or RAM array is explicit. Physical packing, LABs, ALMs, DSPs and timing are unmeasured. There is no CRAM protocol, cart format or instruction-set edit.
* The simulator waits for migration and restores state into the new backing stores. The RAM placement comments in older sources describe exp/f34. Use this map for the patch.

## Run from this folder

The base folder contains the exp/f34 simulation subset and six example/witness carts, not the full synthesis project. The zeta_top.v source blob is a8fd6be8e4841d69e660ea9f3b81ec8b505505fb. The driver applies the patch to a temporary copy. It needs Linux, Bash, Git, make, a C++20 compiler, Python 3.12, NumPy and Verilator. Tested with the Python Verilator wheel.

```sh
python3 -m pip install numpy verilator==5.54.0
bash check.sh --trace   # memory checks and CSV reproduction only
bash check.sh           # also build and compare both complete simulators
```

probe.py instruments both simulator copies for Verilator 5.054, exposes the framebuffer idle wire, adjusts the generated seal path and omits optional histogram/debug readers. The probe is separate from the hardware patch. Generated internal names may differ with other Verilator releases. The full comparison checks every RGB and audio byte, trap status, DMEM checksum, seal and three sampled words. compare.log lists case, frame count, combined output SHA-256, old and new frame clocks and final probe values. Frame clocks exclude boot. The memory bench also checks program reads, zero initialization, aliasing, a 4,096-word crossing burst, delayed service under guest ownership and program edits.

## Try in a clean exp/f34 checkout

```sh
git apply --check /path/to/Frontier36/swap.patch
git apply /path/to/Frontier36/swap.patch
# Undo the experiment
git apply -R /path/to/Frontier36/swap.patch
```

Before promotion, compare against the Python reference on old carts and recordings, including instruction counts, state images, overlays, hot reload and recorder activity. Measure full TND frames 21900–21999, cold boots with hardware clear, VPM-heavy carts and upper-FAR streaming. Check the first start pulse and input latency on Pocket. Reject any state, sound, pixel or input mismatch. Fit with Quartus across seeds, requiring setup ≥ 0 ns and hold ≥ +0.050 ns at all four corners. No board test, fit, bitstream or full TND replay is included.
