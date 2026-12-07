"""Does this generator still build the SAME palace?

    python3 games/tnd/measure/same_palace.py REV [REF.zol]

The cart carries a stamp of the generator's own bytes (its best run's film is only its own cart's), so any edit to
gen_tnd.py -- a comment -- changes the cart. To show a change of SOURCE is not a change of GAME: build the palace as
it is on the card (games/tnd/build_palace.sh's switches) from the generator as it is now, with the stamp taken from
the generator at REV (a git revision), and compare with REF -- a cart REV built with the same switches (default:
the card's cart, build/layer15-retina/tnd-time.zol). TND_EDGEPAL and TND_BODY are passed through.

"same" is byte for byte. Used first on 2026-12-07, when layers 0-14 were cut from the generator.
"""
import os
import runpy
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GEN = ROOT / "games" / "tnd" / "gen_tnd.py"


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    rev = sys.argv[1]
    ref = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "build" / "layer15-retina" / "tnd-time.zol"
    then = subprocess.run(["git", "show", f"{rev}:games/tnd/gen_tnd.py"], cwd=ROOT, check=True, capture_output=True).stdout
    now = GEN.read_bytes()
    pal = os.environ.get("TND_EDGEPAL")
    body = os.environ.get("TND_BODY", str(ROOT / "build" / "him" / "body"))
    for k in [k for k in os.environ if k.startswith("TND_")]:
        del os.environ[k]
    out = Path(tempfile.mkdtemp()) / "palace.zol"
    os.environ.update(TND_SONG="1", TND_BODY=body, TND_LAYER="15", TND_OUT=str(out))
    if pal:
        os.environ["TND_EDGEPAL"] = pal
    real, swapped = zlib.crc32, []

    def crc(b, *a):
        if b.startswith(now):
            b = then + b[len(now):]
            swapped.append(1)
        return real(b, *a)

    zlib.crc32 = crc
    os.chdir(ROOT)
    sys.argv = [str(GEN)]
    runpy.run_path(str(GEN), run_name="__main__")
    assert len(swapped) == 1, "the stamp was not taken once from the generator's bytes: read gen_tnd.py's BF_STAMP"
    same = out.read_bytes() == ref.read_bytes()
    print(f"{'same' if same else 'DIFFERS'}: the palace from this generator (stamped as {rev}'s) against {ref}")
    sys.exit(0 if same else 1)


if __name__ == "__main__":
    main()
