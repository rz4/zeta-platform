#!/bin/bash
# THE PALACE, as it is on the card: TND_LAYER=15 on his new body, with the record.
#   games/tnd/build_palace.sh [out.zol]            the cart for build 109 (outline colours cart-side)
#   TND_EDGEPAL=1 games/tnd/build_palace.sh [out]  ...for build 110 and on (a colour per body, in the machine)
# Every other TND_* switch is cleared first, so what is built does not depend on the shell it is built from.
set -e
cd "$(dirname "$0")/../.."
OUT="${1:-build/layer15-retina/tnd-time.zol}"
BODY="${TND_BODY:-$PWD/build/him/body}"
PAL="${TND_EDGEPAL:-}"
for v in $(env | sed -n 's/^\(TND_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
[ -d "$BODY" ] || { echo "his body is not baked at $BODY (games/tnd/body/make.sh)"; exit 1; }
mkdir -p "$(dirname "$OUT")"
[ -n "$PAL" ] && export TND_EDGEPAL="$PAL"
TND_SONG=1 TND_BODY="$BODY" TND_LAYER=15 TND_OUT="$OUT" python3 games/tnd/gen_tnd.py
echo "the palace: $OUT"
