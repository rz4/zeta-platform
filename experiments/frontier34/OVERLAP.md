# Can Zeta run the program beside the paint?

**Recommendation. Keep the serial schedule for now.** The two physical data ports permit concurrent work. Correctly preserving state is the difficult part. Measure the eight TND stretches before committing logic or changing input latency. This kit contains a simulation monitor, no overlap RTL.

## Port audit on exp/f33-fog

| Resource | Actual owner | Consequence |
|---|---|---|
| zvm.v DMEM A | Program loads, indexed reads, SINQ and stores | One read or write per cycle. Cross-port stores to live render data must be prevented before the edge. |
| zvm.v DMEM B | Boot, frame and controller injection, graphics reads, movers, feedback, audio | The GPU can read B while the VM uses A. External writes are currently suppressed whenever running is high. A stalled VM left in running state would lose feedback. |
| zimem.v | SRAM instruction line fills or guest access | A resident line miss need not touch CRAM. Check guest contention. Replaying the serial VM timings assumes unchanged instruction service. |
| zeta_top.v I_PF and I_DBURST | A VPM page miss brings 1,024 words from cartridge memory using the shared mover | Park on the miss before entering the page handler. A background DMA or framebuffer write can already own the bus. Avoid modeling a fixed cost per miss. |
| I_VW, zfar, lease port | FAR operations reuse the mover registers, graphics streams pages and texture bands | Park before issuing a FAR or lease operation, including loads. No cross-frame memory writes. |
| I_GK through I_GW | Sequencer rereads DMEM every band, optional per-band texture aims, backdrop and framebuffer traffic | Freezing only the first object list is insufficient. Protect mesh data, camera words, lighting and referenced tables too. |
| I_PW through I_FIN | Picking, VIS, gaze and perception, audio controls/events, wave reads, output cells and seal | A future store may change sound. A future load may see old feedback. Both directions need protection until publication. |

A second 16,384 × 32 DMEM would need at least 52 M10Ks by raw capacity alone (524,288 bits divided by 10,240 rounded up). Only four remain. A second 511-object list takes 3,067 words or 12,268 bytes in existing DMEM. Double buffering merely the list can work for a specific cart with room for two disjoint lists and stable dependencies. It cannot guarantee zero waits.

## What the trace measures

The monitor logs clocked top-level phases and actual VM requests. It conservatively collects every distinct address presented on port B during paint and the tail, including speculative and unused reads. Output uses only addresses and times. Each prediction compares an adjacent pair within a single contiguous recording. Pair cost is the prior paint and tail plus the following frame's pre-paint portion. CPU begins at I_VK and ends at its first I_DRD. The main paint window runs from the first I_GK until the first I_PW. The model leaves movers, prep and audio serial.

At the first barrier the VM parks until the prior frame has retired. Hidden clocks are the minimum of the VM interval, the prior paint interval and clocks before that barrier. Subtract those clocks from serial pair cost. The model charges no park/resume or input-forwarding overhead. It assumes the next pad is available, VM instruction service is unchanged, both clocks share a domain, and feedback can drain while the VM is parked. No VM instruction can be split in a real implementation. The arithmetic is an opportunity estimate. It does not verify simultaneous execution.

Three policies share the same first barriers on a VPM refill, FAR/lease request, access to an address written by prior retirement, or a store into prior reads.

- readonly also stops at the first VM store.
- private also stops outside a caller-selected half-open write interval. The observed access checks still apply. Choosing the interval after inspecting a trace biases the result.
- observed uses the actual future address set, an offline oracle. Idle DMEM addresses can make this pessimistic. Never build a controller that assumes it can know future reads.

## Actual program test

Hall from carts/examples/hall.zol, Git blob f6ed05e621ad9f0a2762cbd7f92eb4c625b46aaa. Six consecutive frames. The instrumented run matched every normal frame's clock count and video/audio digest. Five pairs produced these means.

| Policy | Serial | VM | Hidden | Projected |
|---|---:|---:|---:|---:|
| Stop at first store | 261,853.6 | 1,128.6 | 23.2 | 261,830.4 |
| Private words 240–263 | 261,853.6 | 1,128.6 | 1,074.6 | 260,779.0 |
| Observed address set | 261,853.6 | 1,128.6 | 1,074.6 | 260,779.0 |

Every private run stopped at word 14085, the first object pointer, 54 clocks before VM exit. Even perfect overlap of that last part buys very little here. Hall spends most of its time clearing the backdrop. TND may behave differently. The reported TND 563,247 → 363,929 estimate combines VM and non-VM clocks. The supplied report does not contain the instruction or address traces required to refine that projection. The reported worst serial pair needs at least 167,605 clocks hidden to meet 864,000. If the actual safe prefix at that pair is shorter, this schedule alone cannot close the gap.

## Run on TND

From an unmodified exp/f33-fog root, create a disposable copy outside the repository. Place the kit path in K. Ensure the compiler's working directory and PYTHONPATH point to the copy. If needed, use the SDK's existing Verilator configuration for the frame meter. trace34.py inserts a simulation-only monitor. Never synthesize or commit its output.

    tmp=$(mktemp -d)
    python3 "$K/trace34.py" "$tmp/sim"
    cd "$tmp/sim"
    export PYTHONPATH=.
    python3 "$K/replay34.py" /absolute/game.zc /absolute/segment.pads "$tmp/part.trace" /absolute/start.zss > "$tmp/digests"
    python3 "$K/overlap.py" "$tmp/part.trace" 240 264 > "$tmp/part.csv"

Replace 240 264 with TND's verified private interval. Without an interval, private behaves like readonly. Input pad files have one frame per line and one to four integer pad words. Use one invocation per stretch with its own initial state, exact cart and matching SD state. .zc can carry SD contents. Raw .zbin assumes no external SD. Omit the final state argument for cold boot. The existing TND harness can instead route simulator stderr to individual files with ZETA_CLK=1. Do not merge traces before analysis. Check clock and framebuffer/audio equality against the serial harness first. Aggregate CSV rows per policy across segments, with 792 adjacent pairs for 800 frames in eight runs. Report mean, p95, worst and misses, first blocking address, percent of VM clocks hidden, and latency.

## Smallest viable hardware experiment

Start with one opt-in, resident-IMEM cart. Keep the default path unchanged. Reserve a power-of-two private range in the cart layout and prove the renderer and postpass never read it. Restrict stores to that range and loads to immutable or private state. Disallow VPM, guest access, leases, FAR, card and overlay operations for the experiment. Use the existing stack machine. Forward the next frame number and pads separately. Hold the VM at an instruction boundary before the first unsafe request. A stall must freeze PC, instruction valid, stack RAM writes and forwarding, fuel, seal and outstanding responses as a unit. Preserve the previous seal before accepting new writes. Restore B's write permission during retirement and resume only after feedback. Check lossless reset, trap, pause and state save.

Rough additional cost for a restricted pilot is 30–70 ALMs for control and comparisons, 40–95 for input staging and forwarding, 30–80 for state/commit controls, or about 100–245 ALMs and 10–25 LABs before packing. No additional RAM assumed. This straddles the 23–27 unused LABs in successful fog-fixed fits. An unrestricted implementation has no supported fit estimate. If a full frame of input delay is unacceptable, keep this disabled regardless of clocks. A feedback read that waits for publication preserves original semantics. Deliberately returning stale feedback would need a separate cart contract.
