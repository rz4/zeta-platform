# After Ascension: one home for TND, a game in modules, and what the SDK should take

**Status:** a plan, not started. To be done after `games/tnd/docs/TND-ASCENSION.md`'s work, by the player's word
(2026-12-03: "write this as something to do after ascension").

**His questions:** "making sure all the TND code assets and tools are in the same subproject directory"; "is there a
better way to modularize the game?"; "are there anything that can be generalized or abstracted that would make other
games with the SDK easier to build?"

## 1. Where TND is now (observed, 2026-12-03, `exp/ascension` at a3466f4)

| What | Where |
|---|---|
| The generator | `games/tnd/gen_tnd.py`, one file of 17,619 lines; with it `hud_plates.py`, `city.py`, `world.py`, `observe.py`, the axes |
| Asset tools | `games/tnd/tools/tnd_*.py`, 13 scripts (2,753 lines) |
| Tests | `games/tnd/tests/test_tnd*.py`, 17 files (10,112 lines) |
| Design and history | `games/tnd/docs/TND-PORT.md`, `-ASCENSION`, `-KINETIC`, `-DIRECTION`, `-WORLD`; `games/tnd/IMPRINTS.md` |
| Experiments, rejections | `games/tnd/experiments/` |
| Baked assets | `assets/tnd/` (23 MB; not in git) |
| The instruments | a session's scratch folder: `same3.py`/`same4.py` (two carts on one tape, every named cell every frame), `reads.py` (which DMEM words a session reads), `deadref.py`, `freeze.py`, `same_layers.sh`. **Not in the repository; a reboot can take them.** |

## 2. One directory

```
games/tnd/
  src/          the generator, in modules (section 3)
  tools/        the asset bakers; the massacre
  measure/      the instruments, brought in from scratch
  tests/
  docs/         PORT, ASCENSION, KINETIC, DIRECTION, WORLD, IMPRINTS, this
  experiments/
  assets/       not in git, but here
```

- The proof of the move: every layer, the full cart and the card's cart byte-identical before and after
  (`same_layers.sh`, itself moved in first).
- What must follow the files: `ROOT`-relative paths in the generator and the tools; `tests/` discovery; CLAUDE.md's
  and README's pointers; `zeta/carts.py`'s lookup of `games/tnd/tnd.zol`; the CI workflows' paths.
- `games/tnd/tools/tnd_extract.py` moves but is still never re-run.

## 3. The game in modules

Two things make the generator hard to work in.

- **One flat scope.** Declarations, tables and emitted code of every system are interleaved; a name used twice is
  silently the later one (it has happened more than once).
- **Nine games at once.** 533 branches on `PALACE / YARD / LAB / PARK / BASE / STYLE / ...`, because every layer must
  keep building byte-identical. That rule is why each palace change is paid for with a layer check, and why the
  palace carried code and data it could never reach (A2, A4, L1 each cut some by hand).

Proposed:

1. **The judged layers become their carts.** Layers 0-14 are finished and were judged on the Pocket. Keep each one's
   final `.zol` (and its hash) as the record, with the commit that builds it; the palace's generator then drops every
   branch that is not the palace's. **This changes a standing contract (CLAUDE.md: "a change for one layer leaves
   every other layer and the full cart byte-identical") and is his to decide.** Until he does, the modules below are
   cut inside the existing rule.
2. **A module a system**, each declaring its own cells, its tables and its part of the frame: the player; the
   bodies; the fight and the style; the violence (severity, pieces, stains); the lens; the HUD; the menu and the
   records; the sound; the card; the title film. A module's cells are named in its own namespace.
3. **Moves as rows** (ASCENSION 2.2): a move is its frames, what it takes, what it cancels into, its sound and its
   effect -- a table read by one routine, measured against the emitted code it replaces before it replaces it.

The proof at each step is the one in use now: the cart before and after on his tapes, every named cell every frame.

## 4. What the SDK should take from TND

Each of these exists only inside the generator today; another game would write it again.

| Piece | What it is in TND | For another game |
|---|---|---|
| Pages | game, intro, pause as programs swapped through `OVL_*`; reach-cut; the boot is the page (A3) | modes as programs, with one swap protocol |
| Memory regions | what a reset restores, what it must not (`_above`, `_kept`), the film's moved state, the list's place | named pools; L2's two faults came from placing these by hand |
| The dead-name check | L1: a name no reached instruction holds is not placed, and the build proves it | any cart near its DMEM |
| Plates' lettering | `hud_plates.py`: the HUD, the numbers, the feed of lines | a HUD without triangles |
| Menu | M3: lines, a choice, a records page | every game's front |
| Save record | M1: versioned, summed, its own slot, owed and paid when the card is free | every game's card |
| Sound | per-frame (inc, vol) tables through one player; the streamed record | effects and music |
| Poses | baked poses in the far memory, moved a pose a frame; the one-body bakes | any animated body |
| Rings | the pieces, the stains: fixed pools, oldest written over, washed on an event | particles, marks |
| The film | a stretch of recorded play behind a title, played by the game's own code | an attract mode that is the game |
| The object list | the long list, the tests of room, what is drawn last | any busy scene |
| The instruments | two carts on one tape; reads; the freeze meter; ZETA MASSACRE | any cart: they read names, not TND |
| The test bot | plays a cart, reads named cells, sets them | any game's tests |

## 5. Order

1. Move everything under `games/tnd/`; bring the instruments in. Byte-identical builds are the proof.
2. The instruments and the bot into the SDK (`zeta/`), with a cart that is not TND as their test.
3. His decision on the judged layers. If yes: the palace's generator alone, then the modules.
4. The kits (plates, menu, record, sound, rings) drawn out as a SECOND MODE needs them -- the Crucible is the first
   user that is not the palace, and whether it can be built from them is the test of whether they are kits.
