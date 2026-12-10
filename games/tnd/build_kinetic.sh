#!/bin/bash
# THE KINETIC CART (TND-INCARNATION): the palace as it is on the card, with every kinetic candidate switched on.
# One cart, added to as candidates are made; each is its own switch (default off in the game) and its own record
# in games/tnd/experiments/tnd-incarnation-*.json. A candidate he turns down leaves this list (and REJECTED.md
# says why); one he keeps becomes the game's default and leaves it too.
#   games/tnd/build_kinetic.sh [out.zol]      default: build/dev/kinetic.zol
# (2026-12-10: the definitive list is games/tnd/definitive.txt; the kinetic cart is it and the candidates after it)
KINETIC="$(grep -v '^#' "$(dirname "$0")/definitive.txt" | tr '\n' ' ')
TND_ROOM3=1 TND_APEXLAND=1 TND_HITSTAMP=1 TND_WORLDSMOOTH=1 TND_ARMPOSE=1 TND_SEAMACC=1
"
cd "$(dirname "$0")/../.."
# ...and on the body with the polished clips (the boxer's shuffle, the flip's kicks: games/tnd/body, HIM_SHUFFLE=1
# HIM_DROPKICK=flip -> build/him/body-k), until he says they are his body's
export TND_BODY="${TND_BODY:-$PWD/build/him/body-k}"
TND_TRY="$(echo $KINETIC)" exec bash games/tnd/build_palace.sh "${1:-build/dev/kinetic.zol}"
