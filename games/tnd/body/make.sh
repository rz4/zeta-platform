#!/bin/sh
# bake every clip on the designed body with the corrected poses, make them flow, and strip them for the cart
set -e
B=$(cd "$(dirname "$0")" && pwd); R=$(cd "$B/../../.." && pwd); H=$R/build/him; W=${W:-$H/work}
cd $R
KIT=$B/kit TIER=$H/out/him_d7.npz python3 $B/bake/run.py new $H/bake/children $W/new ${TND_ARCHIVE:-$R/../archive/TND} | grep -v " ok " || true
python3 $B/kit/smooth.py $W/new $W/final 373 0.0 $H/out/him_d7.npz > $W/smooth.log
python3 $B/kit/strip.py $W/final $H/body $H/out/him_d7.npz
