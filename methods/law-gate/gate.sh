#!/usr/bin/env bash
# THE LAW GATE. One command that says whether a chip source is the machine the law describes.
#   bash methods/law-gate/gate.sh [PATCH ...]        run from the root of a clean checkout of this branch
#   QUICK=1 ...    the paged witness and three others only          FRAMES=N  cross frames a cart (default: the claim's own)
# It refuses to run if the law's own files are changed (set LAW=1 for a kit that PROPOSES a law change: then it also
# requires the witness step to hold with the new text). Exit 0 only if every step passes. Its output is the kit's evidence.
set -uo pipefail
cd "$(git rev-parse --show-toplevel)"
LAWFILES="zeta/spec.py zeta/gpu.py zeta/vm.py zeta/clip.py"
fail=0; say() { printf '%s\n' "$*"; }
say "law gate | base $(git rev-parse --short HEAD) | $(date -u +%Y-%m-%dT%H:%MZ)"
for p in "$@"; do git apply --check "$p" && git apply "$p" && say "applied $(basename "$p")" || { say "PATCH DOES NOT APPLY: $p"; exit 2; }; done
if [ -z "${LAW:-}" ] && ! git diff --quiet HEAD -- $LAWFILES; then say "REFUSED: the law's files differ from the base (LAW=1 if this kit proposes a law change)"; git diff --stat HEAD -- $LAWFILES; exit 2; fi
say "switches: $(grep -v '^#' silicon/switches.txt | tr '\n' ' ')"
say "zseq.v $(sha256sum silicon/zseq.v | cut -c1-16)  spec.py $(sha256sum zeta/spec.py | cut -c1-16)  gpu.py $(sha256sum zeta/gpu.py | cut -c1-16)"

say "-- 1. the law's own tests (no chip)"
python3 -m pytest -q tests/test_pages.py tests/test_figures.py tests/test_cart_mesh.py tests/test_plates.py 2>&1 | tail -1 | sed 's/^/   /'; [ "${PIPESTATUS[0]}" = 0 ] || fail=1

CARTS="paged figrule figlook plainpage cube nearclip gourclip litclip bigclip placed cartmesh view material crowd"; [ -n "${QUICK:-}" ] && CARTS="paged figrule figlook plainpage nearclip cartmesh"
say "-- 2. the witnesses, on the law (each must do what it claims, and fail with its rule switched off)"
python3 - $CARTS <<'P' || fail=1
import sys
from zeta import suite, asm
bad = 0
for name in sys.argv[1:]:
    c = next((c for c in suite.CLAIMS if c.cart == name), None)
    if c is None: print('   %-10s NO CLAIM' % name); bad = 1; continue
    ok = c.witness(suite.Observed(asm.assemble(suite._cart_path(c.cart)), frames=c.frames, pad=c.pad, start=c.start, pads=c.pads))
    print('   %-10s %s' % (name, 'holds' if ok else 'FAILS: ' + c.why)); bad |= not ok
sys.exit(bad)
P
say "-- 3. the cross: the law and the chip, every frame, framebuffer and sound"
for c in $CARTS; do
  f=${FRAMES:-$(python3 -c "from zeta import suite; print(next(c.frames for c in suite.CLAIMS if c.cart=='$c'))")}
  r=$(python3 -m zeta.cli cross "$c" -f "$f" 2>&1 | grep -E "CROSS (PASS|FAIL)" | tail -1); printf '   %-10s %s\n' "$c" "${r:-DID NOT RUN}"
  case "$r" in *"CROSS PASS"*) ;; *) fail=1;; esac
done
[ $fail = 0 ] && say "LAW GATE: PASS" || say "LAW GATE: FAIL"
exit $fail
