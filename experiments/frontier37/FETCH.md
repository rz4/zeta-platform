# Instruction fetch study

**Build an in-order early restart prototype first.** Leave the SDRAM commands alone. Acknowledge the VM's requested offset when its data arrives, keep streaming the remainder and stall only on missing words or another memory dependency. The estimate is 17,908 clocks per heavy trace frame, about 0.35 ms. It does not establish whether frame 21139 meets budget. That frame is absent from this trace.

## Ten TND frames, 21900–21909

All numbers below are model results. Positive savings reduce wait. Figures rounded independently. Resource ranges are engineering allowances for incremental logic, assuming 10 ALMs per LAB and imperfect packing. All rows assume zero added DSPs. Tag placement could consume additional RAM or logic. No synthesis was run.

| Policy | Mean wait | Saved | ALMs | LABs | M10Ks |
|---|---:|---:|---:|---:|---:|
| F36, direct, 1024 words | 55,341 | 0 | 0 | 0 | 0 |
| Two ways, 1024 words total | 53,696 | 1,646 | 45–105 | 5–15 | 0 |
| Direct, 2048 words | 50,935 | 4,406 | 90–210 | 9–30 | 4 |
| Two ways, 2048 words total | 42,802 | 12,539 | 140–300 | 14–43 | 4 |
| Next line, free promotion | 46,306 | 9,036 | 80–180 | 8–26 | 0–1 |
| Next line, eight-clock promotion | 61,396 | −6,055 | 45–100 | 5–15 | 0–1 |
| Early restart, normal order | 37,434 | 17,908 | 35–95 | 4–14 | 0 |
| Requested offset first, two runs | 40,530 | 14,812 | 55–125 | 6–18 | 0 |
| Stop at requested word, extend on demand | 134,487 | −79,146 | 50–140 | 5–20 | 0–1 |
| Two ways, 1024 words plus restart | 36,340 | 19,001 | 80–200 | 8–29 | 0 |

## Reproduce and interpret

Run `python3 fetch.py > replay.csv` then `diff -u fetch.csv replay.csv` on Linux. The script reads 382,629 executed PCs and opcodes. It asserts F36's miss count for each frame. The included F36 study.csv supplies measured refill wait divided by misses for each frame. Consequently the baseline wait matches by construction. All alternatives use this same average, including its refresh and row effects. Changing traffic can change those effects. Each line contains eight words. Sets start cold, persist across frames and use LRU. One execution tick per instruction plus a second for LOAD, LOADI, SINQ, STOREI, JNLT and JNE. The model charges unfinished work at frame end.

* Two ways at constant capacity avoid few conflicts. Doubling capacity with two ways uses all four spare data blocks, before allowing for tag storage. A sequential way probe or extra hit cycle would consume the benefit quickly.
* Prefetch uses one pending transaction and a separate next-line slot on line entry. No chaining or cancellation. A wrong prediction blocks a demand until the port drains. Of 26,389 launches, 18,863 were used. Free promotion bounds this design optimistically. Break-even promotion costs about 4.8 clocks per useful line. A serial copy misses that target.
* A normal eight-word run yields one word every two clocks. The first arrives 14 clocks before the last. Restart charges later stalls for accesses to unarrived offsets and serializes subsequent misses. Suffix-first adds a second command for a skipped prefix, assuming nine clocks to its first return. Literal truncation pays startup repeatedly on sequential code.
* The estimates omit data-side contention, page changes, arbitration, additional lookup cycles and changes to execution timing around FAR operations. The model has no game-state oracle.

## Proposed implementation test

Keep the incoming line identity separate from the current VM PC. Invalidate its old tag at launch. Forward a matching return or read a committed offset, marking the whole line valid only on the last beat. In zvm the current valid read is suppressed during fills. Replace that global suppression with a same-index hazard check and define read-during-write bypass explicitly. Preserve fuel at retirement. A flushed fill must drain without revalidating a stale tag.

F36 assumes mutually exclusive memory clients. Before releasing the VM early, serialize new FAR reads, writes, page faults, overlays and handoff to painting until the outstanding fill drains. Hold requests until accepted. Exercise all eight branch targets, backward jumps, repeated fills of the same index, immediate FAR operations, overlay invalidation, halt, traps and fuel expiry. Compare instruction counts, recordings, RGB, samples and state with the reference. Drop the design if hit latency grows or the measured gain vanishes with arbitration.
