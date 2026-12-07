# The instruments (brought in from a session's scratch, 2026-12-03; games/tnd/docs/TND-AFTER-ASCENSION.md)

As they were used, not yet tidied: some hold a scratch path or expect to be run from the repository's root with
`PYTHONPATH=$PWD`.

- `same4.py A.zol B.zol TAPE.ztp` -- two carts on one tape, every named cell every frame (not while state is moved);
  what differs only by the layout's shift is told apart. `same3.py`: the one before it.
- `reads.py CART.zol TAPE.ztp OUT.npy AFTER` -- which DMEM words a session ever reads (CPU and GPU).
- `deadref.py`, `dnames.py` -- names no palace program holds; a build's names and addresses.
- `freeze.py CART.zol SYMS.zol TAPE.ztp` -- how much of a fight the world's stop held, and each stop's length.
- `same_palace.py REV [REF.zol]` -- does this generator still build the same palace as REV's? (The cart stamps its
  generator's bytes, so the stamp is taken from REV's.) Layers 0-14 are retired: `games/tnd/LAYERS.md`.

## In the SDK since 2026-12-04 (`zeta/measure.py`; `tests/test_measure.py` on a cart that is not TND)

- `zeta same A.zol B.zol TAPE.ztp [--hold name=1,2] [--hold "name>0"] [--lag N] [--card SAVE] [--pictures N]` --
  `same4.py` and `same_picture.py` for any forged cart. `same4.py` is now its caller with the palace's holds.
  A pointer is told apart by what it points INTO (an address inside a named thing, moved as that thing moved), not
  by the palace's "nothing under 4096 is an address".
- `zeta reads CART.zol TAPE.ztp [--after F]` -- `reads.py` with the names beside it: every name with a word the
  session never read. Candidates only (games/tnd/docs/TND-PORT.md, "L1 corrected").

Still here, and the palace's own: `town*.py` (W0, W1), `freeze.py`, `deadref.py`, `same_palace.py`, `same5.py`.
