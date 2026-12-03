# The instruments (brought in from a session's scratch, 2026-12-03; docs/TND-AFTER-ASCENSION.md)

As they were used, not yet tidied: some hold a scratch path or expect to be run from the repository's root with
`PYTHONPATH=$PWD`.

- `same4.py A.zol B.zol TAPE.ztp` -- two carts on one tape, every named cell every frame (not while state is moved);
  what differs only by the layout's shift is told apart. `same3.py`: the one before it.
- `reads.py CART.zol TAPE.ztp OUT.npy AFTER` -- which DMEM words a session ever reads (CPU and GPU).
- `deadref.py`, `dnames.py` -- names no palace program holds; a build's names and addresses.
- `freeze.py CART.zol SYMS.zol TAPE.ztp` -- how much of a fight the world's stop held, and each stop's length.
- `same_layers.sh` -- every layer and the full cart against their kept bytes.
