# Board and compiler work queue

## Run paired trials

Use identical tools and seeds 3, 7, 11, 19, 23, 29, 41. Keep the same clock constraints, loader and workload inputs. Log the control on the same machine. Never substitute the old 6/7 F37 fit rate for the actual F38 reference. Start with restart and no F39 switches. Separately compare meter plus restart against restart to detect recorder interference.

1. Test CMEM and TMEM packing separately. Report the post-fit per-array M10K count, ALMs, LABs, DSPs, RAM modes, clock enables and worst endpoints. Verify blend read-before-write, depth, outline, final colour flush, palette and texture edges. Do not buy RAM by losing timing closure. Pair the two only if measured headroom warrants it.
2. Test the read enable with a load-heavy game, a static screen and the synthetic fuel loop. Log switching activity and wall power at identical brightness and sound settings. A clock-enable on port A does not power down DMEM or its second port. Use early returns on evidence of a feedback mux or reduced setup margin.
3. Test unmodified code layout and a rebuilt static cart separately. First replay complete scenes from equal initial state. Include large city streams, the long 21139 window, fast camera turns, transparency, object overflow, tape, maximum sound events, overlays, cold boot and state restore. Use the original Python machine as the behavior reference. Compare every RGB frame, audio sample, instruction count and logical state. Report saturation and dropped records. Resolve the known tape start alignment issue before comparing physical runs.
4. Check input timing independently. Record the controller transition and first changed pixel at a fixed screen row with a high-speed camera or logic analyzer. Pair trials by scan phase, comparing median and p99. A frame counter alone cannot measure button-to-photon latency.

## Automated triage

Run `python3 gate.py reference candidate`. Each directory must contain these three files. Example headers are under templates. Enter true only for checks that ran and passed. The gate rejects incomplete or mismatched frames and censored measurements. It does not run Quartus or certify releases.

* fits.csv has one row per seed. Use status routed with the minimum setup and hold over all four corners, or no_fit for a failed fit. A pass requires setup ≥ 0 ns and hold ≥ +0.050 ns. Supply identical sets of at least seven distinct seeds.
* frames.csv contains matched workload, frame, clocks and saturation. Use a separate workload name per window or scenario. Convert tape pad indices to aligned frame IDs only after checking the seals and reference interval. Never mix RTL and board evidence in one comparison.
* checks.json records the evidence basis. Protocol and inputs must identify the same test conditions, including clock, pads and initial state. For rebuilt carts compare the same logical session. Report cart identity changes separately.

The conservative speed policy requires no new missed frame, no worse per-workload peak, p99, mean or miss count, no loss of timing passes, all listed checks, and some speed or fit improvement. It returns 0 for eligibility for board review and 1 for hold. A purely area or energy win with identical speed and seed count will deliberately stay on hold for a separate resource review. Inspect actual timing margin and resource deltas even for an eligible result.

## Work still worth doing

**Instruction latency.** There are 112,357 LOADs, 22,937 LOADIs, 2,766 SINQs, 8,451 STOREIs and 16,496 two-pop branches in these ten traces. Those states suggest 16,301 extra steps per frame on average before overlap. That is an upper bound on potential cycles, not additive to the fetch saving. Test one data pre-read for a proven next direct LOAD. Track intervening stores, page faults, taken branches and exceptions. Keep each instruction's fuel, PC, seal and trap boundary. The included read enable does not accelerate a load.

**Temporal reuse.** scene_probe.py runs through check.sh. It measures consecutive-frame multiset intersections keyed by band plus all 554 queue bits, or band plus slot and the 72-bit projected vertex record. The paired simulator separately verifies exact in-order records. On a stationary view, first test a host shadow cache of projected vertices. Include mesh version, all camera and transform inputs, clip state, lighting and instance offsets in the key. Invalidate on a page replacement, reset, save restore, program lease write or slot reuse. Replay full output and all pick, outline and visibility side effects. A repeated packet does not imply an unchanged framebuffer. The RTL has no new temporal cache. The companion driver supports small reset-start .zol witnesses, one player and up to 100 frames. Use the repository harness for stateful TND sessions.

**Asset and memory traffic.** Measure useful bytes per SDRAM row activation, refresh waits, CRAM stall cycles and repeated texture uploads by scene. Pack frequently co-accessed pages together while holding painter order, deadlines and texture meaning fixed. Avoid automatic fast texture flags. F38's anchored witness changed 3,021 pixels compared with the per-pixel mode. Record colour, depth, IDs and adjacent-row needs before testing a row handoff.

**Sound and persistence.** Retain opt-in hard stereo separately from optimization builds. Verify the 48 kHz output and legacy bytes with simultaneous recording, including long frames. Echo would compete with the upper FAR window. Leave it disabled. Before implementing sleep, round-trip an image at a frame boundary and compare the next 100 frames with uninterrupted play, including audio phases, tape, in-flight card data, FAR and paging state.

**Next automation.** Feed gate.py paired trials from a clean implementation runner. Vary one switch at a time before combinations. Keep a Pareto table of measured late frames, peak, power, latency, free LABs and RAM blocks. Retain failed traces as counterexamples. The two conflicting jump loops in this archive are the starting regression corpus.
