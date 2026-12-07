# TEAR NOT DEMON: the retired layers

The player, 2026-12-07: "where we are at right now is the most definitive version of TND" -- and, asked what the
clean-up should do: "Retire old layers".

TND was built in layers (`TND_LAYER=n`), each judged on the Pocket, and for as long as that was so a change for one
layer had to leave every other layer and the whole game byte-identical. The game is now the PALACE (layer 15), and
`games/tnd/gen_tnd.py` builds only it: any other `TND_LAYER` is refused.

## What was kept

- **The generator that built every layer** is at the tag `tnd-palace-2026-12-07` (commit `27e346b`):
  `git show tnd-palace-2026-12-07:games/tnd/gen_tnd.py`. Their tests are there too (`tests/test_tnd_*.py`).
- **Their last carts**, built from it on 2026-12-07 with every `TND_*` switch but `TND_LAYER` unset. They are not in
  the repository (11-31 MB each); on the machine that made them they are `build/tnd-layers/lN.zol`. Anyone with
  `assets/tnd` and `build/tiers` can rebuild them from the tag and check them against these:

| layer | what it added | bytes | sha256 |
|---|---|---|---|
| 0 | the base: the tank's walk, the lens | 16,027,187 | `cdcadaf3c339e411057200f633125a88c27cf177918ad38e250ecf41bc2fcd3a` |
| 1 | the left shoulder (boxing, the run, jumps, flips) | 16,736,300 | `29fbdb4709eb443c4ff8a493ed7ffd1ecfe5e7222b9733f30b716725f2789c7a` |
| 2 | shadow boxing, and the gun | 16,769,094 | `e76bcb5d6f4c476e57f4d89899e08c02f0a1568aa8b2fe59ff4c2b51f4db1f5a` |
| 3 | the right shoulder: targeting | 17,993,807 | `d3e2aa7305466f5d6289c8af0223f11807a8aff60e09cf08d3c27aee1735cd29` |
| 4 | the enemies | 11,200,981 | `ba28f4e7c87eb6f75a42bbc240357a8c80e379994fa48963649242f34979ab7e` |
| 5 | the world: a key, a gate, bolts, bunkers | 11,242,944 | `f5257f644b9cfa5e8f579282ef6a46097b17a557927991b1c4c3d7dcd4b2883b` |
| 6 | the bunker's map and his waymarks | 11,324,083 | `0910da2b01ba90d5680befd9f7c1b29850e3162f4c00d3d982dd0cc777ba60ec` |
| 7 | the bunker as a door and rooms | 11,357,185 | `6a86f73476b38c9b4ededf51adb1ca42798486cd197e800ab404ad51aa22e6fa` |
| 8 | the world persists | 12,144,520 | `009a2d7efc5f1e3e20133733e5694b90a8005248606e669d479a727a1c63e6e6` |
| 9 | NOT a layer: the whole game, the old default (`games/tnd/tnd.zol`, still on the shelf) | 15,988,268 | `3e6bfd4c922001cdd111803f32cc723843cf941f7e6329bd5a1b7ddf2f8f942d` |
| 10 | the lab | 12,169,409 | `137d976fc4de48f3f3fc6fd2164d3ffae7c8a42799f8c6b72859b4445fd85068` |
| 11 | the reactor | 12,127,626 | `6f9da2e89c6ec3b82d494da6485fb6e3f6f3ad971e0d76e8fdb5a812e4e8f434` |
| 12 | the park | 12,262,865 | `de1facd89c6ddca1660aeff69f0c474179a36b144a852b4695435a565ff9434e` |
| 13 | the yard | 27,590,499 | `7370a20fc22c05746e9c1fed29489060d148cb204fd9a635790fa486c876bed7` |
| 14 | the yard, styled | 31,036,736 | `b3bdbcaa2911996c5977787ce2e35cb4dc61e5ecfc0a6fce2e35b90bd346fd2a` |

  Layers 0, 4, 8, 10, 11, 12, 13 and 14 were compared, byte for byte, with the baselines the invariant had been
  held to since 2026-11-26; layer 9 with `games/tnd/tnd.zol`.

## What reads them still

- `games/tnd/tnd.zol` (layer 9's cart) stays in the repository: the shelf carries it (`carts/system/gen_shelf.py`)
  and `games/tnd/tests/test_tnd.py` plays it. It is no longer regenerated (`tests/test_regen.py` skips it).
- `tests/test_experience.py` (the player's loop, on the lab) and `games/tnd/tests/test_tnd_yard.py` (the yard, whose
  room and helpers the palace's tests use) read `build/tnd-layers/l10.zol` and `l13.zol`, and are skipped where
  those are not kept. `experiments/park` and `experiments/yard` default to `l12.zol` and `l13.zol`.

## How the cut was proven

The palace's cart carries a stamp of its generator's bytes, so no edit can leave it identical. With the stamp taken
from the generator before the cut (`games/tnd/measure/same_palace.py`), the generator after it built, byte for byte:
the palace alone; the palace as it is on the card (the new body, the record); and the same for build 110
(`TND_EDGEPAL=1`). 20,472 lines became 17,761. What was cut were branches only another layer took; the names of
the layers the palace stands on (BASE, L1-L4, LAB, PARK, YARD, STYLE) are still in the source, all true.

Because the stamp is new, a card's best-run film from before the cut is not this cart's: the title shows no film
until a run passes the record again. The record itself (its own card slot) is kept.
