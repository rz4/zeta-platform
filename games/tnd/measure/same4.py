"""two palace carts on one tape: every named cell every frame (zeta/measure.py's `same`, with the palace's own
holds: while the title film's state or the boot's plates are being moved a run of words a frame, a cell the layout
shifted across a run's edge lands a frame apart -- not compared then).
python3 games/tnd/measure/same4.py A.zol B.zol TAPE.ztp [skip,prefixes] [frames]      SAME_LAG=n: B's boot is longer
The same thing: zeta same A.zol B.zol TAPE.ztp --hold film_state=1,2,4,5 --hold "hud_runs>0" --card CARD.bin"""
import os, sys; sys.path.insert(0, ".")
from pathlib import Path
from zeta import deploy, measure
ZA, ZB, TP = sys.argv[1:4]
r = measure.same(ZA, ZB, TP, skip=[x for x in (sys.argv[4].split(",") if len(sys.argv) > 4 else ()) if x],
                 frames=int(sys.argv[5]) if len(sys.argv) > 5 else None, lag=int(os.environ.get("SAME_LAG", "0")),
                 holds=["film_state=1,2,4,5", "hud_runs>0"], max_words=4,
                 sd_a=deploy.card_images(Path("build/tapes/20261121-172911.card.bin")), sd_b=deploy.card_images(Path("build/tapes/20261121-172911.card.bin")))
print(f"{r['frames']:,} frames; {r['cells']} cells; pointer cells (moved with the layout): {r['pointers']}")
print(f"REALLY DIFFERENT: {len(r['different'])}", sorted(r["different"].items(), key=lambda kv: kv[1][0])[:60])
