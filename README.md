# Zeta

**A game console defined by a readable law, running on the Analogue Pocket.**

![TEAR NOT DEMON on Zeta: a street of the city](docs/images/tnd-street.png)

Zeta is a clean-room console: a Python specification (`zeta/spec.py`) *is* the machine, and every implementation is
held to it bit for bit. The same cart runs

- in the **law**, a software machine on your desk (Python),
- in the **silicon**, the Verilog that becomes the console, simulated with Verilator, and
- on an **Analogue Pocket**, as an openFPGA core,

and the gates in this repository prove that all three show the same pixels and play the same samples, every frame.

Because the machine is exact, some things come for free: a replay is a few kilobytes of pad words, a speedrun can be
verified by checksum, netplay is pad words on a wire, and a bug report is a tape that reproduces it exactly.

## What it is like

- 320 × 288 at a locked 60 frames a second, 51.84 MHz, 864,000 clocks a frame
- a 32-bit stack CPU, up to 65,536 instructions a frame, programs up to a million words
- exact integer 3D: flat, Gouraud, textured and lit faces, fog, outlines, depth-composited backdrops
- 16 sample-exact voices at 48 kHz
- cart memory, a 16-million-word far memory, and the SD card for saves and streams

The full summary is [docs/MACHINE.md](docs/MACHINE.md); the authority is `zeta/spec.py`.

| | | |
|---|---|---|
| ![The title and its menu](docs/images/tnd-title.png) | ![A sealed crossing between two sectors of the city](docs/images/tnd-seal.png) | ![The pause's map: the city's regions](docs/images/tnd-map-regions.png) |
| the title | a sealed crossing between sectors | the pause's map |

These are frames of **TEAR NOT DEMON**, the flagship game, rendered by the law -- the same pixels the Pocket shows
(`docs/images/shots.py` makes them from a city cart).

## Quick start

You need Python 3.14 (the gates' version; see `infra/gates.Dockerfile`), and for the silicon check, Verilator 5.

```sh
git clone https://github.com/rz4/zeta-platform && cd zeta-platform
python3 -m venv .venv
.venv/bin/pip install "setuptools<81" pytest numpy pygame pillow pycparser
./zeta-cli run   carts/examples/bounce.zol            # play a cart in a window (arrow keys)
./zeta-cli dump  carts/examples/bounce.zol -f 120 -a 0,60,119   # headless: frames to PPM
./zeta-cli build carts/examples/bounce.zol            # assemble: .zol -> .zc
./zeta-cli cross carts/examples/bounce.zol -f 60      # the law against the silicon (needs Verilator)
./zeta-cli suite                                      # every claim, every witness cart
```

Then read **[docs/GETTING-STARTED.md](docs/GETTING-STARTED.md)**: your first cart in assembly, then generated from
Python with the forge, then the ladder from your desk to the Pocket.

## Writing a game

There are three ways in today:

- **Assembly** (`.zol`): one instruction a line, `zeta/asm.py`'s docstring is the reference. `carts/examples/` is a
  graded set of small working carts, up to three complete small games: `tear.zol` (a fighter), `hall.zol` (a lit
  room on a pre-rendered backdrop) and `vessel.zol` (a goal, a fail state, text over a backdrop).
- **Python generators** (`zeta/forge.py`): a program that writes the cart -- its meshes, tables and code -- the way
  every larger game here is made (`carts/examples/gen_*.py`, `games/tnd/gen/`).
- **C** (`zeta/zcc.py`): a subset of C compiled into the same programs -- functions, loops, arrays, the far memory and
  the object list as intrinsics. Young: `tests/test_zcc.py` shows what it compiles, and TEAR NOT DEMON's city keys and
  save points (`games/tnd/c/citystate.c`) are the first game code written in it.

## On the Pocket

`./zeta-cli deploy CART` runs the cross, the glass gate and a loader check, then packages an openFPGA core;
`./zeta-cli stage` lays out a card folder (the core, a file a game) and `./zeta-cli sd push` copies it to a mounted SD
card. The
fitted core comes from CI (`.github/workflows/fit.yml`: Quartus at four corners). See section 5 of
[docs/GETTING-STARTED.md](docs/GETTING-STARTED.md).

## The repository

| | |
|---|---|
| `zeta/` | the law (`spec.py`, `vm.py`, `gpu.py`, `audio.py`), the assembler, the forge, the CLI, the gates |
| `silicon/` | the Verilog of the console, and the C++ harness Verilator runs |
| `pocket/` | the openFPGA core's project for the Analogue Pocket |
| `carts/` | `examples/` to learn from; `witness/` -- a cart for every claim the suite makes; `probes/`; `system/` (the boot film and the shelf) |
| `games/tnd/` | TEAR NOT DEMON, the flagship: its generator in `gen/`, C in `c/`, its `docs/`, `tests/`, `tools/` |
| `tests/` | the law's tests, the cross, the regeneration gate |
| `docs/` | guides and the machine's reference; `research/` and `history/` -- see [docs/README.md](docs/README.md) |
| `experiments/`, `methods/` | recorded experiments and the discipline they follow |
| `infra/`, `.github/` | the gates' container and the CI: the law, the cross, the budget, the fit at four corners |

## Status

Zeta-0 runs on the Pocket today; build 126 is the newest fitted core. The machine is still growing a generation at a
time, and every generation keeps every older cart's meaning. Contributions that change the machine need a witness cart, a clean cross and a fit
(see `CLAUDE.md` and `methods/README.md` for how the work is done here).

## License

Apache-2.0, except `silicon/`, which is CERN-OHL-S-2.0 -- see `LICENSING.md` for the split and why, and
`TRADEMARKS.md` for what the name Zeta requires. **A cart you write with this SDK is yours, outright.**
