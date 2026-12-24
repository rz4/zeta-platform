# Zeta Frontier 37 | Half-cycle RAM writes

**Decision for CI:** try the queue and object changes together first. Compare with exp/f36 on the same seeds. Keep F36 for hardware until timing, memory inference and correctness pass. This experiment targets fit reliability. It should save zero frame clocks.

## One reversible patch

From a clean rz4/zeta-platform exp/f36 checkout, set KIT to this extracted folder.

```sh
git apply --check "$KIT/hold.patch"
git apply "$KIT/hold.patch"
# After testing, to undo
git apply -R "$KIT/hold.patch"
```

Verified source blobs at preparation time

* silicon/zeta_top.v — b68b17ccdb37c3b3dc920e9d99878e97fa21e1cc
* silicon/zseq.v — 9778cb3efc0c7cf9cce504c4161b2544f09790db

The default patch advances both RAM writes by half a cycle. Define the indicated Verilog macros in the build to isolate each change. Leave Z32_STAGE and Z33_OLD_QUEUE unset. Reverse the patch for the exact F36 source control.

| Experiment | Macros |
|---|---|
| Both falling | none |
| Queue falling only | F37_RISE_OBJECT |
| Object falling only | F37_RISE_QUEUE |
| Both rising, split blocks | F37_RISE_QUEUE and F37_RISE_OBJECT |

## Why this may help

The F35 XOR changed selected data bits and short paths appeared on neighboring bits. F36 failures included ty2 and tcyb into tq_blk and oab_c into orec. Here every bit of both queue banks and the object record shares the changed capture edge, including address and write enable. The source registers launch on rising edges. At 51.84 MHz and 50% duty the nominal edge separation is 9.645 ns. A falling-edge write samples the stable interval before the original rising-edge commit. It trades half the setup interval for separation from the next launch. Actual slack depends on clock routing, duty, RAM implementation and control logic. No clock exceptions or timing constraints are added.

* Queue payload, write enable and address are present before the pointer advances. A pop uses the old read pointer. Empty blocks a pop and the ready rule reserves a slot for an in-flight write. The new head cannot be consumed early. Both halves move together.
* Object records publish during the first pass. The read register can now see new data on a publishing cycle where F36 could see old or unspecified data. Later passes consume the records. Check reset, aborted bands, streaming and repeated object indices in the full suite.
* Estimate assuming true two-port-clock inference for simple dual-port RAM: 0 extra data registers, 0 added M10Ks or DSPs, roughly 0–10 added ALMs (0–2 LABs) for control. This is a target, not a fit. Inverted clock routing, a different RAM mode or register spill could cost far more. Check mapping before running a seed sweep.

## Quartus handoff

1. Inspect map and clock reports on seed 7. Verify both queue banks and orec remain block RAM, with opposite write/read edges on the same clock. Check the real high and low waveform, write enables, addresses and data paths. Stop if RAM expands into logic or a relevant path is unconstrained.
2. Pair seeds 3, 7, 11, 19, 23, 29 and 41 on identical settings. Record worst setup and hold at all four corners, failing endpoints, ALMs, LABs, M10Ks and DSPs. Pass requires setup ≥ 0 ns and hold ≥ +0.050 ns everywhere. The CRAM pin setup failure on seed 41 is outside this change.
3. If failures migrate, run the two single-bank-group variants and both-rising control. Require evidence of improvement over F36's 3/7, then expand the paired sample. Keep a passing seed with margin. Never waive a violation.
4. Re-run the Python gates, fuzzing, recordings and eight TND windows with per-frame output and clocks. Include frame 21139. Check physical Pocket boot with clear enabled, SDRAM instruction stability, tape activity, input and audio. This kit does not address F36's 5,811-clock overrun.

## Local results

All 21 frame pairs across 11 cases matched on RGB, audio, measured state checks and frame clocks. All four isolated RAM configurations passed 200,000 cycles each, including 132,997 queue pops and 132,322 object reads per configuration.

## Local reproduction

The base directory is the simulation subset reconstructed from F36, including six source carts. Use the full repository for synthesis. Linux, Bash, Git, make, Python 3.12 and a C++20 compiler were used. The scripts modify temporary copies.

```sh
python3 -m pip install numpy verilator==5.54.0
sha256sum -c SHA256SUMS
bash ports.sh
bash check.sh
python3 fetch.py > /tmp/f37-replay.csv
diff -u fetch.csv /tmp/f37-replay.csv
```

* ports.sh extracts the patched RAM blocks, tests all four settings against independent queue and object models and compares each consumed word. It drives legal queue transactions and samples object records outside publishing passes. It does not simulate the full sequencer. See ports.log.
* check.sh builds complete F36 and default F37 simulators with identical F36 test probes for Verilator 5.054. The probes expose framebuffer idle, adjust a generated seal path and remove optional debug readers. compare.log records case, frames, RGB plus audio SHA-256, both clock arrays and the final trap flag, DMEM checksum, seal and three sample words. The tests compare raw output bytes and sampled state. They do not establish full reference equivalence.
* FETCH.md and fetch.csv compare instruction policies with a trace model. SOUND.md costs stereo and optional echo. Neither changes the RTL. No Quartus build, Pocket run or full TND replay is claimed.
