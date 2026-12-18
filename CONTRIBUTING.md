# Contributing to Zeta

Thank you for looking. Zeta has one rule that everything else follows from: **the law is the machine.**
`zeta/spec.py`, `zeta/vm.py`, `zeta/gpu.py` and `zeta/audio.py` say what every cart means, and everything else -- the
silicon, the Pocket's core -- is bit-equal to them or wrong.

## Writing carts and games

Anything goes, and a cart you write is yours (`LICENSING.md`). Start with `docs/GETTING-STARTED.md`; before you
share a cart, `./zeta-cli budget CART` (does every frame fit?) and, if you have Verilator, `./zeta-cli cross CART`.

## Changing the SDK's tools

`python -m pytest -q tests/` must stay green (a few tests need Verilator or local media and skip without them).
`tests/test_regen.py` holds every generator to the cart it committed: regenerate the cart in the same change.

## Changing the machine

A change to what a cart can observe is a new generation, and is accepted when it is:

1. **in the law** -- `zeta/spec.py` says what it is and why, beside the number, and an older cart means the same;
2. **witnessed** -- a cart in `carts/witness/` that fails with the feature switched off, and a claim in
   `zeta/suite.py` that says what it proves (`./zeta-cli suite --witness-only`);
3. **crossed** -- the silicon in `silicon/` does the same, bit for bit (`./zeta-cli suite`, the CI's `cross` gate);
4. **fitted** -- the Pocket's Cyclone V holds it with timing met at four corners (`gh workflow run fit.yml --ref
   BRANCH`), and the build number (`LOADER_BUILD`) moves.

A generation that did not fit is written down too (`docs/research/ZETA0-FRONTIER.md`): what it cost is the useful part.
How the work is done here -- measure first, one factor at a time, the instrument suspected after two failed fixes --
is in `methods/README.md`.

## Releasing a core

A fitted generation is released by tagging it `v0.BUILD.N` (BUILD is `spec.LOADER_BUILD`). The tag runs the fit
(`.github/workflows/fit.yml`), and a passing fit attaches the card's zip to a **draft** release, with
`docs/releases/vTAG.md` as its notes if that file exists. A person reads the draft and publishes it.

Carts say which core they need: `./zeta-cli needs CART` reads it off the instructions a cart uses (and a generator's
`.const ZETA_NEEDS`), and staging a card refuses a cart its core is too old for.

## Pull requests

Small and single-purpose. Say what you measured and how, separately from what you suppose.
