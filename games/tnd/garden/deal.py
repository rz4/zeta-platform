"""THE DEAL (the player, 2026-12-12, handing over his garden.py: "use this for something").

garden.py is his, untouched: "A deterministic Garden mechanic for the three trees ... The output is symbolic residue
only. No authorization is given. No execution signal is emitted." This file is mine and only CALLS it.

What it is used for: at Z's death the seed J inherits (games/tnd/docs/TND-J.md: sixteen words, fourteen of them his
hands') is the INSCRIPTION. The Garden walks it through the deck and seats ten cards; each card's seal is one of his
ten atoms; and the next run's floors take those seats in order -- one a floor, round again after ten -- as how J
meets Z there. The cart makes the same walk itself (gen_tnd.py, TND_GARDEN=1) and this file is the proof it is the
same: the seats of a seed here are the seats the cart lays.

    python3 games/tnd/garden/deal.py SEEDWORD ...        (sixteen words of a seed, or fourteen: its payload)
    python3 games/tnd/garden/deal.py --three A.npy B.npy C.npy     three lives' seeds as SEAL, STRAIN, TEAR: his spread

THE INSCRIPTION of a seed is its fourteen payload words written as eight hex digits each, upper case, in order. By
his AQ a digit counts its value and A..F count ten..fifteen, so the inscription's total is the sum of the payload's
nibbles -- which is what a machine with no letters can count.

WHAT A SEAT DOES TO J (mine; two things he already does, leant one way -- not six modes):
    LIF 1, IMG 8   "life sealed into image": he opens only with Z's own move of the moment (reflection)
    KNO 2, DAE 7   "knowledge hardening into devil": he opens only with what Z has not shown (opposition)
    WND 5, TER 9   the wound, the tear: his string always ends where Z has not been this floor (divergence)
    ATN 6          "blood answering the verdict without ending history": he takes no side unless Z has swung
                   within two seconds, whoever else stands (restraint)
    SEL 4          "sealed pressure": his body stays the room's, whatever the pool has come to (not yet determined)
    BLD 3          as he is
    SPR 0          no card's seal is 0 (his REACHABILITY note): only the Spirit clause puts it in a spread. Not dealt.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import garden                                                                    # noqa: E402

CARD_SEALS = [garden.card_seal(c) for c in garden.DECK]         # (what the cart carries: seventy-eight seals)


def inscription(seed) -> str:
    w = list(seed)[-15:-1] if len(seed) == 16 else list(seed)
    assert len(w) == 14, "a seed's payload is fourteen words"
    return "".join(f"{int(x) & 0xFFFFFFFF:08X}" for x in w)


def seats(seed):
    """[(seat, card, seal)] x 10, by his walk"""
    return [(r.seat, r.card, r.seal) for r in garden.walk_trace(inscription(seed))]


def walk_plain(seed):
    """the same ten seals by the arithmetic the cart does (no deck list: the k-th card not yet drawn)"""
    w = list(seed)[-15:-1] if len(seed) == 16 else list(seed)
    total = sum((int(x) >> 4 * k) & 15 for x in w for k in range(8))
    digits = [int(c) for c in str(total)]
    pos, drawn, out = total % 78, [], []
    for i in range(10):
        c, cnt = -1, -1
        while cnt < pos:
            c += 1
            if c not in drawn:
                cnt += 1
        drawn.append(c); out.append(CARD_SEALS[c])
        if i < 9:
            pos = (pos + digits[i % len(digits)]) % (78 - len(drawn))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--three":
        import numpy as np
        print(garden.spread_report([inscription(np.load(f).tolist()) for f in a[1:4]]))
    else:
        seed = [int(x, 0) for x in a]
        for seat, card, seal in seats(seed):
            print(f"{seat:12s} {garden.thoth_witness(card):26s} {seal}:{garden.SEAL_ATOMS[seal]}")
        assert walk_plain(seed) == [s for _, _, s in seats(seed)]
