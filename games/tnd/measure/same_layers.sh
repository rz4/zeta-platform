#!/bin/bash
# the invariant: every layer but 15, and the full cart, byte-identical
cd /home/dingosquid42/Workspace/limit/zeta-r1
S=/tmp/claude-1000/-home-dingosquid42-Workspace-limit/b7c6274f-cd05-4052-8dbb-7d3f7dc49192/scratchpad
B=/home/dingosquid42/Workspace/limit/zeta-carry-20261126/baselines
E="env -u TND_AT -u TND_STANDS -u TND_NEON -u TND_SIGIL -u TND_SONG -u TND_CROWD -u TND_CARTMESH -u TND_HUDPLATES"
for L in 0 4 8 10 11 12; do $E TND_LAYER=$L TND_OUT=$S/r1/chk$L.zol python3 games/tnd/gen_tnd.py >/dev/null 2>&1; cmp -s $S/r1/chk$L.zol $B/id_now_$L.zol && echo "$L same" || echo "$L DIFFERS"; done
for L in 13 14; do $E TND_LAYER=$L TND_OUT=$S/r1/chk$L.zol python3 games/tnd/gen_tnd.py >/dev/null 2>&1; cmp -s $S/r1/chk$L.zol /home/dingosquid42/Workspace/limit/zeta-platform/build/tnd-baselines/l$L.zol && echo "$L same" || echo "$L DIFFERS"; done
$E TND_OUT=$S/r1/chkfull.zol python3 games/tnd/gen_tnd.py >/dev/null 2>&1; cmp -s $S/r1/chkfull.zol games/tnd/tnd.zol && echo "full same" || echo "full DIFFERS"
