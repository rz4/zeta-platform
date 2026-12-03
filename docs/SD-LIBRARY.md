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
