# Zeta Frontier 39 | Balance across games

Open **REPORT.html** locally first. The focus is predictable frame cost, compatibility and physical headroom. This is an experiment kit for exp/f38. The normal memory mapping remains the recommendation. There is no Quartus build or bitstream in this archive.

## Decision

1. Preserve the corrected exp/f38 recorder. Use it in an instrumented build for board measurements. The original F38 kit could reject a new pad while an earlier clock write was pending. The branch now latches the finished time separately. The included test checks 48 pad/time pairs across six inter-frame gaps, including back-to-back events. The measurement build still spends tape capacity and contends for SRAM.
2. Evaluate the data-memory enable and memory packing independently. Give priority to an actual reduction in fitted blocks or measured power. Avoid spending timing margin on uniform cache rotation.
3. For static programs, try code placement before spending FPGA resources. Only move verified, relocatable code at build time. Keep old cartridges unchanged. Use the probes to decide which scenes merit additional geometry caching.
4. Test the fit winner against the full TND replay, including frame 21139, recording, upper FAR traffic, save/restore, and Pocket boot before promotion. No trace for 21139 was included. This kit makes no claim that it now meets budget.

## What ran

The control is exp/f38 with F38_RESTART explicitly enabled. The branch's switches.txt is otherwise empty. The candidate adds F39_SKEW and F39_DMEM_CE. The simulator probes are separate from synthesis.

* **41 full frame pairs, 20 cases.** Every raw RGB and mono output byte matched, along with frame-end trap flag, seal, DMEM checksum, three sampled words, retirement count, lease request count, captured queue submissions and non-VM vertex writes. Only the second VPM test frame improved, by 33 clocks. The other 40 were unchanged. This suite is small. It is not a Python law run, a complete state comparison, or TND gameplay.
* **382,629 TND instructions.** The harness checks each retired synthetic word against its PC. Rotating sets reduced fills from 24,014 to 22,942. The five later frames had 12,085 versus 11,521 fills. The mean saving was 1,686.2 clocks per trace frame, 1.72% of this fetch harness and about 0.20% of the 864,000-clock budget. This is incremental to F38 restart. Training and validation are adjacent windows in the same recording. Validate on unrelated games and sessions.
* **The counterexample matters.** Alternating PCs 0 and 1024 for 4,000 branches took 126,654 clocks with ordinary indexing and 4,048 rotated. Alternating 0 and 1120 reversed the result. A new mapping relocates conflicts. It cannot guarantee they disappear.
* **Compiler layout.** layout.py selects among up to 24 frequent transfer boundaries and 24 gap sizes on five frames. An estimated 192-word gap before PC 30156 saved 306.8 clocks per trace frame on the normal cache and the combined gap and skew saved 657.2. Padding and rotation interfere. The trace lacks the full image, so the gap is a simulation of relocated PCs only. Confirm real space, relocations and signatures before touching a TND build. demo.py separately ran two complete synthetic carts. Padding eight words dropped one from 238,082 to 128,889 clocks and left the other at 128,889 with matching output and 12,003 retirements each.
* **Activity.** The enable qualified 53,288 of 8,939,139 possible non-write port A reads during busy intervals. Most clocks in this suite are spent outside the VM. Quartus may already suppress activity or map this to a feedback mux. This says nothing quantitative about total power. Inspect the fitted RAM enable, toggle report, rail current and identical input-to-display latency.
* **Temporal reuse.** See results/hold-move.csv. Three consecutive stationary comparisons matched all eight Hall triangle payloads and all eight vertex writes. On movement none matched. Each of the next two anchored witness comparisons changed every submitted triangle. A scene-specific camera test is worthwhile. A global cache is unproven.
* **Additional tests.** Seven glass elaborations, a saturation and short-gap recorder test, selector unit tests, injected conflict traces and a software proof of set uniqueness within every tag. Physical timing, audio playback, hardware recording, complete law and cross gates are open.

## Patch and switches

In a clean checkout of exp/f38, set KIT to the absolute path of this folder.

```sh
git apply --check "$KIT/frontier39.patch"
git apply "$KIT/frontier39.patch"
# Undo the two RTL source edits after testing
git apply -R "$KIT/frontier39.patch"
```

Add a macro name on its own line in silicon/switches.txt. Remove the line to turn it off. The patch does not edit switches.txt. Keep the same F38 options on both sides of any comparison. Start with one new option at a time. The patch changes zvm.v and zgpu.v only. The base directory is a simulation subset of the repository. See BASE.txt for file hashes.

| Switch | Implementation and tradeoff | Estimated extra ALMs / LABs | M10K change target |
|---|---|---:|---:|
| F39_DMEM_CE | Qualifies VM read port A only on LOAD, LOADI or SINQ while executing. Writes and external port unchanged. Check RAM inference. | 2–15 / 1–3 | 0 |
| F39_PACK_CMEM | Ask Quartus to limit 10,240 × 15 colour RAM depth per slice to 2048. | 0–45 / 0–7 | up to −3 |
| F39_PACK_TMEM | Same request for the 27,200 × 15 texture store. Check the read mux path. | 0–110 / 0–16 | up to −11 |
| F39_SKEW | Rotate each 1,024-word region by −12 sets per region. Diagnostic only. | 10–35 / 1–5 | 0 |

No additional DSPs intended. These are rough placement allowances. The two RAM attributes were elaborated, not fitted. The 14-block combined target assumes actual 2048 × 5 slices, three per bank. A maximum-depth hint cannot enforce packing or promise a saving. Check the existing 53 and 18 block ledger against the control seed. Leave the band-clear algorithm alone until a second colour plane, depth and owner hazards, CRAM stalls and the final flush have all been accounted for.

## Run offline

After installing dependencies, the tests use only local files. Tested with Python 3.12, Linux, Git, Bash, make, C++20 and Verilator 5.054. The temporary instrumentation uses release-specific generated signal names.

```sh
sha256sum -c SHA256SUMS
python3 -m pip install numpy verilator==5.54.0
bash reproduce.sh
# Optional camera hold and movement test from reset
bash check.sh base/carts/examples/hall.zol --pads 0,0,0,0,1,9,1,0
```

Individual drivers are check.sh (full paired simulation), meter.sh (tape), lint.sh (elaboration) and trace.sh (instrumented instruction stream). To replay another resident-program trace, supply its absolute path and correct first frame number. Each frame starts with F and a clock value, followed by hexadecimal pc:opcode pairs starting at PC 0. The supplied clock is not used to estimate full frame time.

```sh
bash trace.sh /absolute/path/to/window.txt.gz 21100 > window.csv
python3 layout.py /absolute/path/to/window.txt.gz /tmp/layout39
python3 meter.py /absolute/path/to/full-slot.bin > tape-clocks.csv
```

trace.sh uses actual cache, refill and SDRAM logic with synthetic instruction data. Control flow is injected. It omits real ALU, data memory traffic, paging, drawing and between-frame waits. It cannot measure the power option. The rotated RTL always uses stride 116 modulo 128, even if a new trace selects another stride. layout.py never rewrites user cartridges. Its place() helper is restricted to closed, static IMEM with no overlays, self-inspection, implicit external targets or unrelocated metadata. Verify all targets and rebuild cart signatures on new images. Do not change existing tape identities.

See **NEXT.md** for the hardware decision procedure and the remaining experiments.
