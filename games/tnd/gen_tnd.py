#!/usr/bin/env python3
# gen_tnd.py -- TEAR NOT DEMON on the Zeta (games/tnd/docs/TND-PORT.md): the generator, IN PARTS.
#
# The player, 2026-12-18: "i wonder if we could modularize the generator into seperate files". It was one file of
# 27,450 lines; it is games/tnd/gen/NN_*.py, run in order in ONE namespace -- this module's -- exactly as the one file
# ran: every name a part makes is every later part's, as it was. The parts' bytes, end to end, were that file byte for
# byte when they were cut (2026-12-18), and the cart they build was the same, word for word.
#
#   00 setup  01 the street, the demons  02 the city  03 the title, the keys, the swarm  04 style, the card, the music
#   05 the fight, modes, camera  06 the yard's fight  07 the grammar and the moves  08 the body, the lens, the operator
#   09 the minds  10 the intro and the pause  11 the object list  12 the HUD  13 the music's frame and the sfx
#   14 the subroutines  15 the pages and the cart
#
# A part is split further, or given a namespace of its own, only where a proof says the cart is the same.
# The best film's stamp is the parts' bytes (GEN_SOURCE); ZETA_STAMP_SRC=<file> takes it from a file instead -- the
# measuring aid that shows a cart from these parts is the cart from the one file.
import os
from pathlib import Path

GEN_PARTS = sorted((Path(__file__).resolve().parent / "gen").glob("[0-9][0-9]_*.py"))
GEN_SOURCE = (Path(os.environ["ZETA_STAMP_SRC"]).read_bytes() if os.environ.get("ZETA_STAMP_SRC")
              else b"".join(p_.read_bytes() for p_ in GEN_PARTS))
for _part in GEN_PARTS:
    exec(compile(_part.read_text(), str(_part), "exec"), globals())
