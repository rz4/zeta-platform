# Zeta documentation

## Start here

- **[../README.md](../README.md)** -- what Zeta is, in a page, with pictures.

- **[GETTING-STARTED.md](GETTING-STARTED.md)** -- install, your first cart in assembly, generating carts from Python
  with the forge, and the ladder from your desk to the Pocket (build, run, budget, cross, deploy).
- **[MACHINE.md](MACHINE.md)** -- the machine on one page: its numbers, how a frame runs, the memory map, the
  instruction set, and the three machines that run a cart.

## References in the code

The code is the reference; these docstrings are written to be read:

| | |
|---|---|
| `zeta/spec.py` | the law: every register, limit and rule, with the reasoning beside each number |
| `zeta/asm.py` | the assembly language (`.zol`) |
| `zeta/forge.py` | generating carts from Python: data, meshes, textures, sounds, programs |
| `zeta/cli.py` | the `zeta-cli` commands (`./zeta-cli --help`) |
| `zeta/suite.py` | every claim the machine makes, and the witness cart that proves it |

## Research: how the machine grows

Zeta is also an experiment: how much one fixed piece of hardware can be made to do.

- [research/ZETA-N-HYPOTHESIS.md](research/ZETA-N-HYPOTHESIS.md) -- the hypothesis, and what is established against
  what is hoped
- [research/ZETA0-FRONTIER.md](research/ZETA0-FRONTIER.md) -- the generations: what each added, measured, and what did
  not fit
- [research/PLATFORM.md](research/PLATFORM.md) -- the platform's direction
- [research/EXPERIENCE-IMPRINTING.md](research/EXPERIENCE-IMPRINTING.md) -- the player's loop: play, record, read
  the tape, change the game
- [research/SD-LIBRARY.md](research/SD-LIBRARY.md) -- the SD card as a library of content
- [research/ZETA-N-BODIES.md](research/ZETA-N-BODIES.md) -- the bodies' budget: what a crowd costs, and the generations it asked for
- [research/ZETA-N-INSPECTION.md](research/ZETA-N-INSPECTION.md) -- an inspection of the flagship against the machine's limits

## History

Plans and assessments kept as they were written:
[history/FOUNDING.md](history/FOUNDING.md), [history/SLICE.md](history/SLICE.md),
[history/FLAGSHIP.md](history/FLAGSHIP.md).

## The flagship game

Start at [games/tnd/README.md](../games/tnd/README.md): what the game is, how to build it, its switches and its folder.
Its design documents live with it, in [games/tnd/docs/](../games/tnd/docs/):
[TND-PORT.md](../games/tnd/docs/TND-PORT.md) (the port, generation by generation),
[TND-WORLD.md](../games/tnd/docs/TND-WORLD.md), [TND-WORLD-STREAM.md](../games/tnd/docs/TND-WORLD-STREAM.md),
[TND-ASCENSION.md](../games/tnd/docs/TND-ASCENSION.md), [TND-AFTER-ASCENSION.md](../games/tnd/docs/TND-AFTER-ASCENSION.md),
[TND-KINETIC.md](../games/tnd/docs/TND-KINETIC.md), [TND-DIRECTION.md](../games/tnd/docs/TND-DIRECTION.md).
