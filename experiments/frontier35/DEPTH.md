# Should Zeta skip eight pixels?

Defer hardware until the TND trace shows a worthwhile opportunity. The strongest result came from a deliberate stack of overlapping quads. CourtFast exposes a much smaller opportunity on the expensive anchored path. TND was unavailable locally. No speedup was measured.

## Repeat on a disposable F34 worktree

    export PYTHONPATH="$PWD"
    python "$K/probe.py"
    python -c 'from zeta import silicon; silicon.build()'
    python "$K/suite34.py" /tmp/p35 witness/lodspan witness/anchored examples/hall
    python "$K/capture.py" /tmp/p35
    python "$K/study.py" /tmp/p35/*.trace

The probe changes zgpu.v for simulation only. Keep it out of synthesis. Use separate files for each replay window and capture complete frames from stderr with ZETA_CLK=1. The analyzer expects nine band starts per frame. Run the slowest TND frames first, retaining the same preceding state. For long traces, stream or rotate at frame boundaries. Compare per-frame results with walk and queue stalls. Only walker work on the critical path buys frame time.

| Scene | Frames | Samples | Repeated addresses | Equal Z | Hidden | Hidden groups of 8 | Eligible groups, 5 bits (shift 8) | Of these, anchored |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Hall | 6 | 13,652 | 0 | 0 | 0 | 0 | 0 | 0 |
| lodspan | 1 | 43,090 | 210 | 210 | 0 | 0 | 0 | 0 |
| anchored | 1 | 89,052 | 16,677 | 5 | 12,446 | 965 | 704 | 704 |
| CourtFast | 8 | 316,065 | 138,266 | 2,593 | 54,920 | 2,994 | 1,094 | 63 |
| layers | 1 | 168,960 | 99,840 | 69,120 | 30,720 | 3,696 | 3,526 | 3,526 |

P35 observes accepted walker samples at the S1 compare, excluding plates, clear, stalls and guard pixels. W35 observes actual depth writes including plates, excluding clear and blend. Again means any earlier walker sample at the address this band. A tie passes. The layers cart draws the same plane twice and then a smaller, farther plane, exercising both outcomes. Its texture page is uninitialized by the cart and it is a timing fixture only.

In CourtFast, 2,284 of 122,974 anchored samples failed depth. Only 504 anchored samples fell into eligible groups. At the report's TND average of 1.54 clocks per anchored sample that is roughly 776 gross clocks across the entire test if each of those samples cost the average and skipping were free. This illustration excludes other modes. Non-anchored texture already has an early exit. Do not multiply all hidden samples by 1.54.

## A conservative summary

Use 40 blocks per row times 32 rows. A complete run of eight consecutive actual Z writes to aligned increasing addresses establishes an upper bound on the largest stored depth. Invalidate on any partial overwrite. Reset on clear. Never accept a blended sample as a depth write. Compare the minimum incoming depth against that bound using the same nondecreasing quantizer on both. Strictly greater implies every new Z exceeds its corresponding old Z. Equality must draw. Capping at 31 is safe. The top code can double as invalid because no code can exceed it.

study.csv records aligned runs within one triangle, hidden runs, and oracle8 where minimum incoming exceeds maximum observed old depth. hit0 uses a full precision write summary, hit6 uses ten high bits, hit8 uses min(31,z>>8), hit11 five high bits and hit64 clamps (z-1024)>>6 to 0..31. fast counts the anchored subset of each. All hits require a preceding contiguous pixel, a certificate at least 24 clocks old at first compare and no intervening change through the block. The age filter is a modeling choice. Each candidate is checked against all eight actual comparisons. These are opportunities using hindsight about coverage and incoming depths. The model does not prove a hardware schedule.

## What hardware would still owe

- A 1,280 × 5 table targets one 2,048 × 5 M10K. Ten bits targets two. Estimate 40–90 ALMs, 4–9 LABs and 35–80 registers for run tracking, quantization, addressing, validity and collision suppression. No DSP expected. Initialize invalid during each band's existing clear. Invalidate on the first write, publish on the eighth. Suppress hits for same-address RAM collisions, pending writes and stale prefetched entries. The trace age counter is unnecessary if those hazards are covered.
- Start only in established W_DRAW. Prove all eight covered with consistent edge signs, no signed wrap, and the next pixel covered and in bounds. Use the lesser endpoint of the signed 46-bit depth accumulator after proving no wrap through the jump, then apply the existing saturation and shift. Otherwise walk normally. No shortcuts through seeks, span starts, dirty LOD, row transitions, degenerate triangles or anchor boundaries.
- Move three 64-bit edges, depth, three 46-bit attributes and X exactly eight scalar steps. Under AM_RUN also advance UV accumulators, clips and phase exactly. Restrict the first trial to runs strictly inside a 16-sample anchor interval. Existing cbig moves 16 pixels and cannot substitute for eight. Preserve all stalls, fog, picking, VIS and memory ordering. A hidden sample cannot justify dropping state needed by the next visible sample.
- Rough extra cost for a one-cycle jump with dedicated arithmetic is 200–500 ALMs, 20–50 LABs, 0–150 registers and zero DSP beyond the table logic. This is an order-of-magnitude estimate from 376 bits of edge and plane updates plus selection and checks. A shared multi-cycle jump may be smaller and consume the savings. Neither estimate is fitted. With 13–21 LABs free, defer that cost. Before RTL, count runs that survive anchor phase, endpoint and hazard checks in the real game.
