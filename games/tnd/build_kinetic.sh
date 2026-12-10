#!/bin/bash
# THE KINETIC CART (TND-INCARNATION): the palace as it is on the card, with every kinetic candidate switched on.
# One cart, added to as candidates are made; each is its own switch (default off in the game) and its own record
# in games/tnd/experiments/tnd-incarnation-*.json. A candidate he turns down leaves this list (and REJECTED.md
# says why); one he keeps becomes the game's default and leaves it too.
#   games/tnd/build_kinetic.sh [out.zol]      default: build/dev/kinetic.zol
KINETIC="
TND_RUNCARRY=1
TND_WALKBLOW=1
TND_DRIVE=1 TND_DRIVE_K=2 TND_DRIVE_CAP=1
TND_KICKDIR=1
TND_BEATSTEP=0 TND_STEPRATE=5
TND_RECOVER=1
TND_TYRANT=1
TND_RUNBOX=1
TND_RUNOUT=1
TND_SEAM_IN=1
TND_KICKSEND=1
TND_PUSHIN=1
TND_SPOTGUN=1
TND_TGTLAND=1
TND_DRAGGONE=1
TND_REDSTAY=1
TND_MOUTH=1
TND_SHOVEWALL=1
TND_LANCESTAKE=1
TND_AIRSIDE=1
TND_AIRSHOT=1
TND_MARKTRUE=1
TND_AIRCAM=1
TND_AIRHANG=1
TND_RUNTGT=1
TND_PROWLCAM=1
TND_HISTURN=1
TND_RUNLEAD=1
TND_PATHMARK=1
TND_TURNPACE=1
TND_FREECAM=1
TND_FLIPCTL=1
TND_WALLJ=1
TND_SLIDEAIR=1
TND_ORIENT=1
TND_GUNFACE=1
TND_ARMGUN=1
TND_WALLREACH=1
TND_HELDPOSE=1
TND_ROOM1=1
TND_ROOM2=1
TND_SLOWFX=1
TND_LASTBLOW=1
TND_RELOADBUF=1
TND_CHAINSTING=1
TND_LOCKRAMP=1
TND_ROLLFLOW=1
TND_BIGNUM=1
TND_SINK=1
TND_BRIDGE=1
TND_PHAND=1
TND_ARMWHOLE=1
TND_LASERSTILL=1
TND_HIPFIRE=1
TND_RUNASTANK=1
TND_TANKHOLD=1
"
cd "$(dirname "$0")/../.."
# ...and on the body with the polished clips (the boxer's shuffle, the flip's kicks: games/tnd/body, HIM_SHUFFLE=1
# HIM_DROPKICK=flip -> build/him/body-k), until he says they are his body's
export TND_BODY="${TND_BODY:-$PWD/build/him/body-k}"
TND_TRY="$(echo $KINETIC)" exec bash games/tnd/build_palace.sh "${1:-build/dev/kinetic.zol}"
