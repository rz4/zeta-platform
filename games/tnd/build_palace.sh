#!/bin/bash
# THE PALACE, as it is on the card: TND_LAYER=15 on his new body, with the record.
#   games/tnd/build_palace.sh [out.zol]            the cart for build 109 (outline colours cart-side)
#   TND_EDGEPAL=1 games/tnd/build_palace.sh [out]  ...for build 110 and on (a colour per body, in the machine)
#   TND_TRY="TND_RUNCARRY=1" games/tnd/build_palace.sh build/dev/x.zol   a CANDIDATE: the switches named, and no others
#   TND_TRY=none games/tnd/build_palace.sh [out]   the palace before the definitive loop (no switches, his first body)
# With no TND_TRY it is THE DEFINITIVE PALACE (2026-12-10): games/tnd/definitive.txt's switches on build/him/body-k.
# Every other TND_* switch is cleared first, so what is built does not depend on the shell it is built from.
set -e
cd "$(dirname "$0")/../.."
OUT="${1:-build/dev/tnd-definitive.zol}"
PAL="${TND_EDGEPAL:-}"
if [ -z "${TND_TRY+x}" ]; then
    TRY="$(grep -v '^#' games/tnd/definitive.txt | tr '\n' ' ')"; BODY="${TND_BODY:-$PWD/build/him/body-k}"
elif [ "$TND_TRY" = "none" ]; then
    TRY=""; BODY="${TND_BODY:-$PWD/build/him/body}"
else
    TRY="$TND_TRY"; BODY="${TND_BODY:-$PWD/build/him/body}"
fi
for v in $(env | sed -n 's/^\(TND_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
[ -d "$BODY" ] || { echo "his body is not baked at $BODY (games/tnd/body/make.sh)"; exit 1; }
mkdir -p "$(dirname "$OUT")"
[ -n "$PAL" ] && export TND_EDGEPAL="$PAL"
for kv in $TRY; do case "$kv" in TND_*=*) export "$kv";; *) echo "TND_TRY takes TND_NAME=value: $kv"; exit 1;; esac; done
TND_SONG=1 TND_BODY="$BODY" TND_LAYER=15 TND_OUT="$OUT" python3 games/tnd/gen_tnd.py
echo "the palace: $OUT"
