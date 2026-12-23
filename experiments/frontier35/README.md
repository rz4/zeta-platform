# Zeta Frontier 35

Claude, start with exp/f34 and its four cuts enabled. Keep the passing F34 bitstream. This package contains one candidate RTL patch, an independent depth study and an offline page selector. No new cart ABI or bitstream. The queue change saves zero clocks by design. The other two experiments make no changes to the silicon.

## Run the queue trial first

Use a fresh worktree, the usual SDK dependencies and the same compiler settings throughout. K points at this extracted directory. The commands below assume bash at the repository root.

    K=/absolute/path/to/Frontier35
    export PYTHONPATH="$PWD"
    git hash-object silicon/zeta_top.v silicon/zgpu.v experiments/frontier32/pack32.py
    git apply --check "$K/queue.patch"
    bash "$K/check.sh" "$K" /tmp/f35-before
    git apply "$K/queue.patch"
    bash "$K/check.sh" "$K" /tmp/f35-after
    diff -u /tmp/f35-{before,after}/frames
    diff -u /tmp/f35-{before,after}/cold
    diff -u /tmp/f35-{before,after}/texture
    python "$K/elaborate.py"
    python "$K/test_cells.py"

Expected input Git blobs, in order

    a8fd6be8e4841d69e660ea9f3b81ec8b505505fb
    f1f325c5daeaacd98fc07d2862f92d7a7abb13aa
    f702a2a873c649af210dc0a06e05e8afaabec19e

The patch stores tcyr XOR tcxr and tzx XOR tzy in the original queue positions. The partner stays intact in that same entry. On read, (a XOR b) XOR b = a for every binary bit pattern. No control, addresses, width, latency or constraints change. This gives the fitter a real two-input function on each targeted write data bit. It may introduce a new read-side setup path, move a hold problem to the partner, or be optimized away. Inspect fitted paths in both directions.

choose.py sets the complete enabled set on the patched source. Use one command per variant.

    python "$K/choose.py" default
    python "$K/choose.py" CYR
    python "$K/choose.py" ZX
    python "$K/choose.py" CYR ZX CYG CYB
    python "$K/choose.py" CYR ZX X1 X2
    python "$K/choose.py" all
    python "$K/choose.py" none

CYG and CYB pair with their X slopes. X1 and X2 pair with their Y coordinates. All six are individually selectable. None is a functional control. Use the unmodified tree for placement comparisons. Restore default before the first fit.

| Enable | XOR functions, both directions | Estimated ALMs / LABs added |
|---|---:|---:|
| Each 26-bit slope | 52 | 26–52 / 3–6 |
| Each 36-bit coordinate | 72 | 36–72 / 4–8 |
| Default CYR ZX | 104 | 52–104 / 6–11 |
| All six | 352 | 176–352 / 18–36 |

Rough standalone packing estimates at one to two XORs per ALM, ten ALMs per LAB. Additional registers, M10Ks and DSPs requested are zero. Actual net area may fall outside these ranges. F34 left 13–21 LABs on passing seeds. Use the wide variant only for diagnosis.

Fit default on 11 and 41 first, then 3, 7, 19, 23, 29. Report all seven with setup and hold minima at all four corners, LABs, ALMs, M10K, DSP and worst paths including bit numbers. Preserve setup >= 0 and hold >= +0.050 ns everywhere. If placement gets worse, try the two single fields before expanding. If a new path appears, target only its field. Keep F34 unless the complete comparison improves. Seven passes would cover this seed set only. Run full gates, TND replay, 200 views, texture, crowd, mixed pages and request fuzzers before promotion. No CPU overlap or clear changes.

## Evidence here

Git apply reproduced the tested top file. Local Verilator 5.054 with SDK sources, Python 3.12 and the included observe.vlt appended to the simulator build only. No Quartus or physical Pocket testing. The local simulator was assembled from the SDK source subset with the F34 changes. Repeat on your complete checkout. The scripts in check.sh were exercised individually. The first four CourtFast frames include boot.

- b35 is F34, f35 is default, wide is all six, m and meter35 use the instrumented F34. Logs contain frame clocks plus SHA-256 over framebuffer bytes concatenated with audio bytes.
- Default matched F34 on 11 Hall and witness frames, eight CourtFast frames and one layers frame. All six matched on the 11 Hall and witness frames. The probe matched the baseline on its 17 frames.
- Texture seeds 1–2, six frames each, matched Python video and sound on all three queue builds. Clock digests matched. Default also passed 12 crowd scenes against Python. This is a smoke test.
- DEPTH.md explains the counter experiment. CELLS.md explains the static packer and its integration limits. CourtFast.zbin is the prior control cartridge.
