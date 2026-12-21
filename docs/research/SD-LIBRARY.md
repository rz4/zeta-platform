# The card as a library

**Status:** begun 2026-12-03. The player: "we essentially [have] unlimited space of the SD card since its 500 gbs,
could we use that more effectively?" -- and of doing it: "yes this is very important".

## What stands between a game and the card (observed in the law and the core, 2026-12-03)

| | Today | Where it is said |
|---|---|---|
| The cart at boot | 4,063,248 words (15.5 MiB), whole, into one memory | `spec.CRAM_WORDS`; TND's film cart has 69,787 free |
| The far memory | 16,777,216 words (64 MiB), zeros at boot, the cart's to fill | `spec.FAR_WORDS`; TND uses its plates' sheet and three rings |
| The card, while playing | 1,024 words a request, landed 4 frames later, one in flight: a read every 5 frames, 12,288 words (49 kB) a second ON PAPER | `spec.SD_MAX`, `spec.SD_LATENCY`; `carts/probes/cardrate.zol` on the law |
| A file's size | any: the offset is 30 bits of words | `pocket/card_apf.v` |
| The chip | 96% of its logic, 304 of 308 memory blocks | build 108's fit |

The latency is LEGISLATED so that both machines agree and a tape replays: the silicon waits if the card is quicker.
What the card does when it is slower than the law's wait has not been measured under load.

## The order

1. **MEASURE** (`carts/probes/gen_cardrate.py`; slots 5 `stream.bin`, deferload, and 6 `cardrate.bin`). Back-to-back
   reads through a 16 MiB file of a known pattern: the card's own measured latency (least, most, mean, a histogram),
   sampled words checked, the results saved to the card by the probe. On his Pocket: choose CARD RATE in the core's
   file browser, leave it a minute, green is good. Read with `python3 carts/probes/gen_cardrate.py --read FILE`.
   - If the worst latency is well under 4 frames every time: the pipe can be legislated wider (a shorter wait, or a
     larger request -- the request's staging buffer is 1,024 words of block memory, the chip's scarce thing).
   - If it ever reaches 4: streaming as legislated is not safe, and the law's wait is the first thing to settle.
2. **THE MUSIC FROM THE CARD.** The record is 541,248 words of the cart (13%) for 2 m 21 s, read 64 words a frame;
   the pipe gives 205 a frame on paper. A soundtrack; a track an arena or a rank; the cart's room back.
3. **CONTENT INTO THE FAR MEMORY, a floor at a time.** About 48 MiB of it is nobody's. Arenas, bodies, poses (47% of
   the cart today) that do not have to fit the boot.
4. **TAPES WITHOUT AN END, and the Theater.** The recorder flushed to the card in pieces -- without disturbing the
   game's own requests (the tape's law: it never touches the game's card).
5. Small and free: profiles, each run's record, the reciprocal Palace's summaries. Modes as carts of their own.
6. A study, not a step: a bulk path that fills the far memory from the card at the boot's speed (logic to find first).

Each step: the law first (the modelled card), then the cross, then glass; a tape must still replay.

## MEASURED, 2026-12-03 (his Pocket, build 108; build/tapes/20261203-140232.cardrate.bin)

CARD RATE ran 119 seconds: 1,408 reads of 1,024 words back to back through the 16 MiB file (5.5 MiB read, offsets to
1.4 M words). Of 45,056 sampled words none was wrong. THE CARD'S OWN MEASURED LATENCY: 1 frame 1,407 times, 2 frames
once; never more. The law waits 4. The rate was the law's: 12,107 words (48.4 kB) a second.
- So the card is about four times quicker than it is legislated to be, and the pipe is the law's wait and the
  1,024-word staging buffer, not the card. A wait of 2 would be a read every 3 frames (20,480 words, 82 kB a second);
  of 3 with a frame to spare, every 4 (15,360).
- What this does not say: two minutes, one card, one file, reads only; the measure is in whole frames. A longer run,
  saves between reads, and a file far larger than 16 MiB before the law's wait is changed -- and changing it is a new
  build number, since a tape depends on it.
- The core's file list with slots 5 and 6 (deferload) booted and ran: observed (TND's tape of the same visit is build
  108's, 4 m 29 s).

## BUILD 109: the wait is the cart's to name (2026-12-03)

The player, of S2 on glass: "its a bit better, but since it makes sense to widen anyway for other SD streaming lets
do that next". SD_GO = direction | wait << 4 (spec, THE WAIT IS THE CART'S TO NAME): 1..15 frames, 0 for SD_LATENCY
(4) -- so every cart before this is the cart it was. A card that has not finished by its wait has delivered what the
staging buffer held (zeta_top never waits on the card): the risk is the cart's, per request.
- carts/probes/cardrate.zol, version 2: waits of 4, 3, 2 and 1 in turn, 64 reads each, the blocks wrong counted
  against each wait (sdprobe.bin, slot 6, 64 words).
- Witnessed: the law's tests (a read lands when its own wait says: 0, 1, 2, 3, 4, 7); the cross of the probe, 1,500
  frames, all four waits on the silicon; of the save probe, 400; of TND's film cart with the record's page streamed,
  420; 165 tests; every TND layer and the full cart byte-identical. NOT YET: the fit, and glass.
- THE FIT (2026-12-03): both seeds pass -- runs 47220849202 (the file's seed: 18,002 ALMs, 97%; 304 of 308 memory
  blocks) and 47220854659 (seed 3: 17,987). Staged in build/tnd-cart-yard with the probe's second form and
  sdprobe.bin; the core it replaces kept in build/core-108-yard-saved. NOT YET: glass.

## BUILD 109 ON GLASS, AND THE WAITS MEASURED (2026-12-03; build/tapes/20261203-215937.sdprobe.bin)

The core booted; TND played on it (the palace's record: a twelfth run). CARD RATE ran 259 seconds, 4,352 reads of
1,024 words (17 MiB), the waits in turn:

| wait asked | reads | blocks wrong | measured latency, most |
|---:|---:|---:|---:|
| 4 | 1,088 | 0 | 2 |
| 3 | 1,088 | 0 | 1 |
| 2 | 1,088 | 0 | 1 |
| 1 | 1,088 | 17 | 1 |

- A WAIT OF TWO: none wrong in 1,088 (so, at 95%, fewer than 3 in a thousand; more sittings would say how many
  fewer). A wait of one: 1.6% wrong -- and the measured latency says 1 for them too: CARD_DIAG word 3 does NOT tell a
  block that missed. A cart that must not be wrong (the world's blocks) checks what it was given.
- The rate over the sitting, all waits mixed: 17,177 words (68.7 kB) a second.
- So the record's three pages go at a wait of two (TND S3, on his card the same visit), and the world's blocks will
  carry their own check.

## ONE FOLDER A GAME: the library core (2026-12-21, staged, not yet on glass)

The player, after the slot table was laid out for him: "is there a better way to organize things so that each game
only works off and runs what it needs? a better heirachry as well?" -- then "ok" to staging it.

**Observed (the core's own JSON):** the slot table is the CORE's, one for every game. Slot 5 is `stream.bin`
whoever boots, so two houses cannot both be on the card, and the last game played owns `tape.ztp`.

**Said by Analogue's docs (data-json, instance-json; 2023):** the first slot may be an INSTANCE (parameters bit 4
with bit 1, extension json); the browser then offers .json files, each naming the file behind each slot id.
`secondary` slots exist only when the instance names them. Bit 2 names a nonvolatile slot after the chosen file.
Bit 1 puts files in `Assets/<platform>/<Author.Core>/` and saves in `Saves/<platform>/<Author.Core>/`. 32 slots.

**Staged (`zeta/library.py`, `swarm/library/stage-probe`):** a SECOND core, `CleanRoom.ZetaLib`, beside Zeta's:
the same bitstream copied byte for byte, the same slot ids at the same addresses (so every cart runs unchanged),
an instance slot first (id 0, at 0x50000000, which nothing in the core decodes), every game file secondary, the
tape named by game (bits 1, 2, 5). Two instances: Terminal Limit on floors, and folded, each with its own
`stream.bin` in its own folder. `sdcard.push` now keeps any `.ztp`; `library.tapes_home` brings every file of the
core's Saves folder home under whatever name the OS gave it.

**Not known, for the first plug to observe:** what `data_path` resolves against (none is used; files are named
from the instance's folder, as the docs say); how the browser shows instances; that `cart_loader.v` takes the
cart arriving as a secondary slot; what the tape is named and that it is written.

**Inside a game's file:** `HORROR_STREAM_HEAD=1` opens Terminal Limit's stream with one block (magic, the build's
CRC, counts), read before any angle; a file that is not the cart's is never streamed from. Off in the probe, so
the probe varies one thing.
