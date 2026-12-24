# Zeta-0 qualification

Use independent clean worktrees from rz4/zeta-platform exp/f39. Run the existing repository builds and replay system on the same carts, boot state, tapes and tool versions. Save the commit, diff, seed, switches, Quartus reports, bitstream hash and cartridge hashes with each run. The bundled base is a simulation subset. The hardware tests need the full project and hardware.

1. Compare unchanged exp/f39 with restart. If restart passes, compare it with skip on identical inputs. Keep meter separate because recording changes SRAM traffic. Try cmem and tmem separately only if block pressure justifies another fit. Check actual M10K counts, logic, DSP and worst paths. Stereo requires independent routing and listening checks. These optional profiles all start from restart alone.
2. Use the original seven seeds, all four corners and the same constraints. Count a pass at minimum setup ≥ 0 ns and minimum hold ≥ 0.050 ns. Proposed threshold is six passes and no loss against the reference count. Prefer the simpler build on a tie.
3. Run law, cross, fuzz, overflow regression and legacy recordings. Compare all frame RGB and audio bytes, seals, retired instructions and DMEM. Check delayed gaze, object visibility, perception, save/restore and trap behavior. Investigate every mismatch. For TND replay the 100 frames ending at each of 699, 10499, 12299, 15899, 17999, 20799, 21199 and 21999. Restore the same state before each window. Collect elapsed clocks from frame start through completion in integrated RTL. Require all 800 within 864000. Use the same frame numbering as the F36 report.
4. Compare 21139 with 21140. Record triangles, clipping, pixels, texture stalls, framebuffer backpressure and transfer waits. The reported gap was 180314 clocks while the reference fetch runs differed by 403. The trace alone cannot assign that gap to a subsystem. Keep the last band drain intact. Visibility tallies still change on accepted flush writes in zgpu.v.
5. Cold boot the selected uninstrumented core on Pocket, play the tape, test simultaneous buttons, display latency, legacy sound, sleep, resume and dock. Repeat with the meter profile as a diagnostic. Run python3 meter.py dump.bin > pocket.csv on a complete metered tape. Pad indices are local. Align with a known input and state boundary. Reject saturated or incomplete readings.

## Evidence format

Run `python3 gate.py reference candidate` with two directories containing the following files. The tool checks submitted measurements and attestations. It cannot independently establish their provenance. Exit 0 means eligible for manual review. A hold or invalid evidence exits nonzero.

* fits.csv has header `seed,status,corners,setup_ns,hold_ns`. Use routed with four-corner minima or no_fit with blank metrics.
* frames.csv has header `workload,frame,clocks,saturated`. Use TND as the workload and 0 for uncensored rows. Additional workloads must match on both sides. The simulator smoke-test CSV has a separate format.
* checks.json uses the template below. Use identical protocol and inputs identifiers across builds. Set fields true only after verifying them. Both builds require the first nine booleans. The last eight cover candidate comparisons and physical acceptance.

```json
{
  "source":"rtl", "protocol":"", "inputs":"",
  "law":false, "cross":false, "recordings":false, "aligned":false,
  "same_instruction_counts":false, "no_input_delay":false,
  "cold_boot":false, "legacy_audio":false, "save_restore":false,
  "rgb":false, "audio":false, "seals":false, "dmem":false, "overflow":false,
  "pocket_boot":false, "pocket_replay":false, "sleep_dock":false
}
```

Keep worst, p99, mean and deadline misses from regressing per workload. A build must improve speed or fit. Once qualified, archive the winning configuration and test corpus. Use those exact binaries and inputs as the compiler baseline. First try layout of relocatable hot code. Train on separate windows from the final replay. Compiler transformations may change instruction counts and fuel usage. Check observable state, fuel limits, traps and frame boundaries before comparing speed.
