#!/usr/bin/env python3
# THE CARD'S FILM, CARRIED TO A NEW CART (TND-PORT B4). The player: "the first boot should use what ever is on the card
# a recording already". A film (the best run's best floor, slot 6's file) is the state the title's film moves -- data
# memory [16, 11123) at a floor's start -- and his pads; it is stamped with the cart that took it, and another cart
# lays its memory out otherwise, so a new cart would play it as nothing. This carries it, ON THE DESK:
#
#   the new cart's own state at its built-in film's start is the ground; every name the two carts share (the same size)
#   is the film's value, at that name's place in the new cart; a word that holds a place inside a named thing in both
#   carts' states is moved with that thing; only the new cart's new names keep its own;
#   then BOTH are played -- the old film on the old cart, the carried one on the new -- and every frame his place and
#   every body's are compared. Only if the whole film plays the same is the carried file written, stamped as the new
#   cart's -- or, where the new cart's rules take the floor elsewhere (a wall now grinds, a slide now carries), the film
#   is CUT eight frames before the first frame his place or a body's parts by 1/20 unit or a body's state differs;
#   shorter than two seconds, nothing is written.
#
#   python3 games/tnd/tools/tnd_film_migrate.py OLD_FILM.zol OLD_GAME.zol NEW_FILM.zol NEW_GAME.zol CARD_FILM.bin OUT.bin MUSIC.bin
import bisect
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from zeta import cabinet, gpu, measure, spec  # noqa: E402

LO, HI = 16, 11123
HEAD, BLOCK = 1024, 1024
MAGIC = 0x544E4446


def boot_words(film_zol, game_zol, music):
    """the cart's own state as its built-in film starts (a floor's start, by that cart's own code), [LO, HI)"""
    n = measure.names(game_zol)
    c = cabinet.load_cart(film_zol)
    c["sd"][7] = list(music)
    c["sd"][6] = [0] * 16                          # (no card film: its own)
    m = cabinet.VirtualMachine(c)
    keep, gpu.SENSE_ONLY = gpu.SENSE_ONLY, True       # (the glass's answers: the palace's play reads them -- VI-1)
    try:
        for _ in range(900):
            m.frame(0)
            if m.vm.dmem[n["film_state"][0]] == 3:
                break
        return list(m.vm.dmem[LO:HI])
    finally:
        gpu.SENSE_ONLY = keep


def play(film_zol, game_zol, film, music, frames):
    """the title's film from the card: his place and the bodies' each frame (no painting)"""
    n = measure.names(game_zol)
    c = cabinet.load_cart(film_zol)
    c["sd"][7] = list(music)
    c["sd"][6] = list(film)
    m = cabinet.VirtualMachine(c)
    d = m.vm.dmem
    keep, gpu.SENSE_ONLY = gpu.SENSE_ONLY, True       # (the glass's answers: the palace's play reads them -- VI-1)
    try:
        for _ in range(900):
            m.frame(0)
            if d[n["film_state"][0]] == 3:
                break
        if not d[n["best_playing"][0]]:
            return None
        out = []
        for _ in range(frames):
            m.frame(0)
            out.append(tuple(d[n[k][0]] for k in ("px", "pz")) +
                       tuple(d[n[f"e{k}_pos"][0] + o] for k in range(7) for o in (0, 1, 5)))
        return out
    finally:
        gpu.SENSE_ONLY = keep


def main():
    old_film, old_game, new_film, new_game, card, out, music_p = sys.argv[1:8]
    music = np.fromfile(music_p, dtype="<u4").astype(int)
    film = [int(w) for w in np.fromfile(card, dtype="<u4")]
    no, nn = measure.names(old_game), measure.names(new_game)
    new_stamp = cabinet.VirtualMachine(cabinet.load_cart(new_game)).vm.dmem[nn["best_stamp"][0]]   # (the game's own image)
    assert film[0] == MAGIC, "no film on the card"
    frames = film[3]
    print(f"the card's film: {frames} frames, stamped {film[2]:#x}; the new cart's stamp {new_stamp:#x}")
    if film[2] == new_stamp:
        print("already the new cart's: nothing to carry")
        return 0
    state = film[HEAD:HEAD + (HI - LO)]
    ob, nb = boot_words(old_film, old_game, music), boot_words(new_film, new_game, music)
    spans = sorted((a, a + w, nn[k][0] - a) for k, (a, w) in no.items() if k in nn and nn[k][1] == w and LO <= a < HI)
    starts = [x[0] for x in spans]

    def moved(v):                                  # (a place inside a named thing of the old cart, in the new)
        i = bisect.bisect_right(starts, v) - 1
        return v + spans[i][2] if i >= 0 and v < spans[i][1] else None
    carried = list(nb)
    names_kept = 0
    for k, (a, w) in no.items():
        if not (LO <= a < HI) or k not in nn or nn[k][1] != w or not (LO <= nn[k][0] < HI):
            continue
        olds = state[a - LO:a - LO + w]
        names_kept += 1                            # (every shared name is the film's; only new names are the new cart's)
        for o, v in enumerate(olds):
            bv = ob[a - LO + o]
            # (a place in both carts' grounds -- and one that MOVED: a speed of 8,058 that falls in a thing the layout
            # left where it was is a number, not a place; taken for one it started his films too fast)
            ptr = bv != 0 and moved(bv) is not None and moved(bv) != bv and moved(bv) == nb[nn[k][0] - LO + o]
            mv = moved(v) if ptr and LO <= v < HI else None
            carried[nn[k][0] - LO + o] = mv if mv is not None else v
    if "glass_old" in nn and "glass_old" not in no:
        # (VI-1: a film from a cart before "seen is what the glass showed" is played by the rule it was played under --
        # a body seen when listed -- and its runs block carries no glass bits)
        carried[nn["glass_old"][0] - LO] = 1
        print("  taken before VI-1: played by its rule (glass_old)")
    new_file = list(film)
    new_file[HEAD:HEAD + (HI - LO)] = carried
    new_file[2] = new_stamp
    print(f"carried {names_kept} names of state")
    a = play(old_film, old_game, film, music, frames - 2)
    b = play(new_film, new_game, new_file, music, frames - 2)
    if a is None or b is None:
        print("a film did not play:", a is None, b is None)
        return 1
    def sgn(v):
        return v - (1 << 32) if v >= 1 << 31 else v
    dz = [max(abs(sgn(x[j]) - sgn(y[j])) for j in (0, 1)) / 65536 for x, y in zip(a, b)]
    db = [max(abs(sgn(x[2 + 3 * i + o]) - sgn(y[2 + 3 * i + o])) for i in range(7) for o in (0, 1)) / 65536 for x, y in zip(a, b)]
    st = sum(any(x[4 + 3 * i] != y[4 + 3 * i] for i in range(7)) for x, y in zip(a, b))
    print(f"  his place apart: most {max(dz):.3f} units (at {dz.index(max(dz))}), at the end {dz[-1]:.3f}; bodies apart: most "
          f"{max(db):.3f}; frames a body's state differs: {st}")
    apart = next((i for i in range(len(dz)) if dz[i] > 0.05 or db[i] > 0.05 or any(a[i][4 + 3 * k] != b[i][4 + 3 * k] for k in range(7))), None)
    print(f"  apart from frame {apart}")
    for q in (60, 300, 600, 900, 1200, 1500, len(dz) - 1):
        print(f"    frame {q}: him {dz[q]:.3f}, bodies {db[q]:.3f}")
    if "--why" in sys.argv:
        for i in (0, 1, 2, 30, 300):
            print(i, "old", a[i][:5], "new", b[i][:5])
        open(out + ".try", "wb").write(b"".join(int(w & 0xFFFFFFFF).to_bytes(4, "little") for w in new_file))
    for sh in range(-3, 4):                        # (the two carts may start the film a frame apart)
        x, y = (a[sh:], b) if sh >= 0 else (a, b[-sh:])
        print(f"  shifted {sh:+d}: {sum(u == v for u, v in zip(x, y))} of {min(len(x), len(y))} frames the same; first otherwise",
              next((i for i, (u, v) in enumerate(zip(x, y)) if u != v), None))
    same = sum(x[:2] == y[:2] and all(x[2 + 3 * i:5 + 3 * i] == y[2 + 3 * i:5 + 3 * i] for i in range(7)) for x, y in zip(a, b))
    first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
    print(f"played on both: {same} of {len(a)} frames the same" + ("" if first is None else f"; first otherwise at {first}"))
    if apart is not None:
        # (the new cart's rules take that stretch elsewhere from here: the film is cut before it, so the title shows only
        # what he did. Too short a film to be worth a title: nothing written)
        cut = apart - 8
        if cut < 120:
            print("NOT WRITTEN: the carried film parts from his within", apart, "frames")
            return 1
        new_file[3] = cut
        print(f"  CUT to {cut} frames ({cut / 60:.1f} s): his own play to there, by the new cart's rules")
    Path(out).write_bytes(b"".join(int(w & 0xFFFFFFFF).to_bytes(4, "little") for w in new_file))
    print("written", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
