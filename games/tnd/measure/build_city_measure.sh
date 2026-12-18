#!/bin/bash
# THE BOX CITY'S CART FOR MEASURING (docs/research/ZETA-N-BODIES.md): the switches of the card's city build (city22). The record
# is third-party and never leaves his desk: ci/tnd-assets/assets/tnd/song*.npz are SILENT copies -- its sections, frame
# counts and levels as they are, every sample zero -- so the cart is laid out as his (the synth's own tables would not
# fit), and no body's price depends on what plays. Builds where the assets are (build/him/body-k, build/tiers,
# assets/tnd), as CI lays them from ci/tnd-assets.        games/tnd/measure/build_city_measure.sh OUT.zol [TND_X=v ...]
set -e
cd "$(dirname "$0")/../../.."
OUT="${1:-build/dev/city-measure.zol}"
shift || true
EXTRA=("$@")                                                # (switches to try on top: set after the clearing)
for v in $(env | sed -n 's/^\(TND_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
for kv in $(grep -v '^#' games/tnd/definitive.txt) \
    TND_DLLEASE=16 TND_CRUVIEW=1 TND_TUTORIAL=1 TND_TUTLENS=view TND_EDGEPAL=1 TND_ROOMLIGHT=1 TND_HUDSTYLE=1 \
    TND_DEATHANIM=1 TND_LADDER=1 TND_ROOM4=1 TND_ROOM5=1 TND_HUDPACK=1 TND_REPLAY=1 TND_SETTINGS=1 TND_TUNEPAUSE=1 \
    TND_NOBLEED=1 TND_SKYCLEAR=1 TND_ISA=3 TND_J=2 TND_GARDEN=1 TND_DEVIL=2 TND_GROWN=2 TND_INHERIT=1 TND_RELIGHT=rim \
    TND_HARDER=2 TND_FIT=1 TND_FLOW=1 TND_SOLID=1 TND_TITLEBLANK=1 TND_EASE=1 TND_EASE_K=0.12,4.0 TND_ARENAS=1 \
    TND_CITY=1 TND_ZNAME=1 TND_ZNLOAD=1 TND_TITLEMOVE=1 TND_CITYSEAM=1 TND_CITYPAGE=1 TND_STICKTURN=1 TND_CITYBOX=1 \
    TND_CITYBOX_SIZE=64 TND_TURN=1 TND_SMOOTH=1.0 TND_LOOK=cold TND_MAT=room TND_DITHER=flip TND_MENUCLEAN=1 \
    TND_FILMSAFE=1 TND_GROUND=1 \
    TND_TUTSLOT=512 TND_ROW_HORDE=hollow1cf TND_FORM_HORDE=stilt1cf TND_ROW_COMMON=sealed4c TND_FAR_COMMON=sealed4cf \
    TND_FORM_COMMON=devil4c TND_FORMFAR_COMMON=devil4cf TND_ROW_ELITE=thorn4c TND_FAR_ELITE=thorn4cf \
    TND_FORM_ELITE=bloom4c TND_FORMFAR_ELITE=bloom4cf "${EXTRA[@]}"; do
    export "$kv"
done
mkdir -p "$(dirname "$OUT")"
TND_SONG=1 TND_BODY="$PWD/build/him/body-k" TND_LAYER=15 TND_OUT="$OUT" python3 games/tnd/gen_tnd.py
echo "the city, measured: $OUT"
