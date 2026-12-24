# Zeta Frontier 38

Try the recorder first. The single patch targets exp/f37 and keeps every feature off until defined. Two studies are in STUDIES.md. No echo, FAR resizing, renderer changes or falling-edge experiments are in the patch.

## Apply

From a clean exp/f37 checkout, set KIT to the absolute path of this extracted directory.

```sh
git apply --check "$KIT/frontier38.patch"
git apply "$KIT/frontier38.patch"
# To revert after testing
git apply -R "$KIT/frontier38.patch"
```

Use project-wide Verilog defines in the actual synthesis project, including the generated Pocket wrapper. For example, add `set_global_assignment -name VERILOG_MACRO "F38_METER=1"` to the active QSF. Remove a define to disable it. Defining a switch as zero still enables it. Regenerate deployed copies from the patched sources. Verify that the wrapper, tape and glass builds see matching defines.

| Switch | Change | Estimated extra ALMs | Extra LABs | Extra M10Ks / DSPs |
|---|---|---:|---:|---:|
| F38_METER | One exact 20-bit saturating time per completed recorded pad frame | 55–100 | 6–15 | 0 / 0 |
| F38_RESTART | Execute a committed prefix of an outstanding instruction line | 25–65 | 3–10 | 0 / 0 |
| F38_STEREO plus nonzero F38_ROUTES | Hard route the sixteen voices and serialize a coherent pair | 85–160 | 9–23 | 0 / 0 |

These are engineering estimates, including routing logic but excluding placement variance. No existing RAM or LAB is claimed back. The counter and footer reuse the recorder's write machine. Restart reuses the refill identity and data RAM. Stereo uses the existing voice walk, with two sums and a transfer register. The combined design may exceed the 13–21 spare LABs. Fit separately, then pair the meter with restart. Compare against seeds 3, 7, 11, 19, 23, 29, 41, all corners, setup ≥ 0 and hold ≥ +0.050 ns. Inspect the new fetch-to-stack logic, write boundary comparison, stereo CDC and RAM inference.

## 1. Clock recorder

The ZTP2 header sets bit 1 of the low flags half. Bit 0, the seal cadence, run encoding, input order and zero terminator retain their existing meanings. The official decoder reads the metered tape. Unmetered output matched the original Python encoder on the test sequence.

I_WF asserts pad_stb on the second clock of an accepted nontrapped frame. Start at two, count through I_FIN, and stop when the registered frame_done is observed. Saturate at 1,048,575. The highest value is a lower bound. No new sample is created for a trapped frame lacking a pad strobe. The meter counts simulation-style core work, not wall time between frames.

The 128 KiB tape is 65,536 little-endian halfwords. Half 65535 holds the committed sample count. Sample i occupies halves 65533−2i (low 16) and 65534−2i (0xc38 in bits 15:4 and the high four clock bits). The count commits last. Each frame costs four extra bytes and three writes, or 15 granted write beats plus arbitration. The pad stream grows upward. Recording stops before a run or its terminator could overlap timing storage. The test fit 32,760 repeated-pad frames, about 9.1 minutes at 60 Hz. Frequent changes shorten the recording. Use the ordinary build for longer sessions.

```sh
python3 meter.py /absolute/path/to/full-slot.bin > clocks.csv
```

The reader normalizes the known one-word card rotation and checks tags, bounds and the decoded pad count. A freeze can leave a final pad without a completed time. Indices are zero-based within the tape. The existing recording alignment question is unresolved. Allow the guest to finish writing before the next pad. The design has one outstanding measurement and no backlog FIFO. Extended denial can drop a pad in metered mode. Test this with the actual SRAM arbiter, recording and upper FAR traffic. No changes to game arbitration were made.

## 2. Early restart

F38_RESTART permits a read from the current fill only when that offset was committed before the RAM read edge. A same-index old tag is suppressed. The VM never replaces ic_line while ic_req is asserted. A branch to an unavailable word retries. FAR and lease operations wait through the final beat, and the top waits for the outstanding line before moving on after halt, trap or fuel exhaustion. The last-beat retry handles read/write ambiguity. Existing handoffs serialize overlays, page changes and painting. This is specific to F37's nonoverlapping clients. Do not enable independent writers during a fill.

The 19 complete simulator cases cover 29 frame pairs. All compared RGB and mono bytes, DMEM checksums, seals, trap flags and sampled words matched F37. The two fuel-loop frames fell from 402,909 and 399,844 clocks to 334,226 and 332,193. Some short frames cost more. See compare.log for both arrays. These are comparisons with F37 and targeted expected values, not the full Python law suite.

The supplied trace spans frames 21900–21909. The instrumented fetch run saved **16,540.7 clocks per frame** on average, ranging from 16,250 to 17,334. Every retired word was checked against synthetic data for its address. This is a fetch experiment. instrument.py substitutes recorded control flow and opcodes for ALU execution in a temporary VM. It preserves the actual cache, miss/retry path, SRAM migration, z36, zfar, SDRAM model and refresh. Loads, indirect stores and two-pop branches use an extra step. It omits real data requests, rendering, page swaps and intervening refresh gaps. Do not interpret its absolute clocks as complete frames.

```sh
bash trace.sh > repeat.csv
diff -u replay.csv repeat.csv
# For a trace starting at 21100, with each frame headed by F and a clock value
bash trace.sh /absolute/path/to/window.txt.gz 21100 > window.csv
```

The second argument is the actual first frame index. Within frames use whitespace-separated hexadecimal pc:opcode pairs. The test expects a resident 32K program and PC zero at each frame start. Measure frame 21139 in a complete replay before claiming it clears the 864,000-clock budget.

## 3. Opt-in hard stereo

F38_STEREO adds a parallel two-channel mixer. F38_ROUTES is a compile-time 32-bit mask. Bits 2v+1 through 2v for voice v select 00 both, 01 left, 10 right, 11 muted. Omission routes all voices to both. For a simple test use `F38_ROUTES=32'h00000009` to send voice 0 left and voice 1 right. The voices keep their event and volume controls. The mix shifts and saturates per channel. Mono output and the sensor stay on the original path.

The experimental cart convention is two initial DMEM words. Set word 14481 to `0x5a338000 | (old & 0xfff)` and word 14483 to `0x53542000 | (old & 0xfff)` before generating the cart signature. This keeps page selection and controls. Both markers must arrive through the slot loader. Ordinary, incomplete and baked loads default to mono. Check the old catalog for this exact marker pair before adoption. This is a proposed opt-in convention, not an assigned SDK format. Mono host output is unchanged. The new pair travels through the Pocket wrapper, which uses a delayed toggle and holds the right channel until its slot. Validate the bundled-data crossing and both channels on hardware.

## Reproduce

Use Linux, Python 3.12, Git, Bash, make and C++20. The baseline is a simulation subset with the touched sources checked against exp/f37. It is not the full Quartus project.

```sh
sha256sum -c SHA256SUMS
python3 -m pip install numpy verilator==5.54.0
bash units.sh
bash lint.sh
bash check.sh
bash trace.sh > repeat.csv
python3 packing.py
```

units.sh tests tape and audio independently, including an extracted I2S serializer. lint.sh elaborates eight glass configurations and checks core_top with missing external IP allowed. The inherited COMBDLY warning at core_top.v line 322 is recorded in lint.log. check.sh builds paired simulators and runs the texture comparison. probe.py adjusts generated internal signal names for Verilator 5.054, removes unused debug readers and adds state probes to both. All scripts work in temporary copies. Logs reflect separate test runs. Tests do not include physical timing, a Pocket, a full combined recording session, or end-to-end stereo playback. Run full law, cross, recordings, overlays, cold boot and hardware gates before promotion.
