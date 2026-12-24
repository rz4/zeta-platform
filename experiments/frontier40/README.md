# Zeta Frontier 40 · Silicon settlement

**Status — experimental release candidates for exp/f39.** Start with early restart alone. Keep the ordinary instruction cache mapping and stock memory packing. A second candidate shortens the visibility readback. Use QUALIFICATION.md before freezing a core. This archive contains source, tests and measurements. It does not include a Pocket bitstream.

## Local result

Verilator 5.054 passed 61 matched frames across 30 cases and three builds. Compared with restart alone, skip reduced the short-list walk from 520 to 73 beats on 53 frames. Full frame savings ranged from 434 to 466 clocks, averaging 446.32. All eight long-list frames retained 520 beats and identical timing. The saving is about 0.052% of the 60 Hz budget. Drop skip if it costs timing closure. Restart alone lost 1–9 clocks on 16 frames. Two synthetic fuel-limit frames dominate its average gains. Do not extrapolate those gains to TND.

The Hall example spent 245167–245201 clocks in clear with no simultaneous sequencer-block signal. This counter varies with workload and cannot be treated as recoverable time. Inspect backdrop feeding and stalls before revisiting it.

## Try it

Use Linux, Bash, Git, make, a C++20 compiler and Python 3.12. From this directory run the following in a virtual environment.

```sh
python3 -m pip install numpy verilator==5.54.0
python3 test_gate.py
python3 visibility_test.py
bash meter.sh
bash check.sh > local.csv
python3 summary.py local.csv
```

check.sh builds three temporary Verilator simulations from the included subset. Allow space for three builds. Set F40_JOBS=2 to reduce simultaneous simulation processes. The simulation probe never enters the hardware patch. The plain and restart controls compile with F40_VIS_SKIP disabled. Each test starts from the same inputs on all three machines.

## Stage a build

Use a dedicated clean worktree rooted at exp/f39. Replace the example checkout path. Without --apply the script checks the sources and prints the switches. It does not commit or push.

```sh
python3 stage.py /path/to/zeta-platform restart
python3 stage.py /path/to/zeta-platform restart --apply
```

Use another worktree for **skip**. It adds frontier40.patch to restart. Profiles **meter**, **stereo**, **cmem** and **tmem** each add one diagnostic option to restart. Review the diff and use the repository's normal simulation and Quartus workflows. To undo immediately in a dedicated worktree, restore only the changed switches file and, for skip, zeta_top.v. Preserve any subsequent edits first.

## What changed

At beat 64, the visibility controller writes object 63 from a registered read. With a short list, vis_wr then stays false until beat 512. The patch jumps directly to 512 on the next clock. Long lists still visit every entry. Gaze and perception retain their original order. No instruction, address, cartridge field or memory array was added. A new compare and counter selection still need timing analysis.

The GPU already reads the previous band's color during the next clear. The final flush updates sensors on accepted writes, including after stalls. Moving sensor reads ahead of that drain risks stale data. The probe measures clear cycles, their intersection with sequencer blocking, and final flush cycles. These intervals include useful work. Do not add them together as available savings.

## Evidence

* results/triples.csv contains matched frame costs. Positive gains mean fewer clocks. The output digest covers RGB and audio together. The harness checks byte equality directly, checks the seal, a 32-bit DMEM checksum and three cells, and compares triangle and vertex submissions, retirement and lease counts. It does not compare every internal register. Frame indices here are local to each test.
* results/meter.log covers back-to-back recording through 100-cycle gaps. results/gate.log covers synthetic decision tests.
* fetch/ contains the earlier 20-frame TND trace, paired fetch harness and estimates. The 856242-clock estimate for 21139 subtracts a fetch saving from the reported 869811. No visibility gain has been credited. An integrated replay is required.
* QUALIFICATION.md specifies the eight windows, board checks, timing criteria and compiler handoff. The gate uses supplied evidence. No release status is inferred from a smoke test.

## First compiler target

Run `python3 compiler_profile.py > sites.csv`. The adjacent instruction ranking uses the first ten frames. The next ten give counts for the same sites. Site counts overlap and must not be summed. A separate contiguous sequence check found **163 complete runs of decimal PCs 30265–30281 in every frame**, 55420 of 587194 recorded instructions (9.44%). This is an instruction share within one trace, not a predicted speedup.

The opcodes are LOAD JZ / LOAD LOADI LOAD STOREI / LOAD ADDK STORE / LOAD ADDK STORE / LOAD PUSH SUB STORE JMP. This looks like a counted copy loop. The trace omits operands. Map the PCs back to the exact linked image, inspect immediates and check aliasing between source, destination and loop state. Check whether PUSH SUB can use the existing ADDK with a representable negative immediate. A one-instruction reduction on every completed iteration would remove 163 dynamic instructions per sampled frame. Test stack limits, fuel exhaustion, branches and relocation before accepting it. Validate on fresh recordings beyond these twenty frames.
