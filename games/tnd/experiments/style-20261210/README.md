# The logo's lettering (2026-12-10)

**Said.** He sent his mark (320 x 200: T and D in bone, the N red in a reticle, TEAR NOT DEMON in thin wide capitals,
broken rules, a four-point star, a blade's line): "hey check this out"; "do you think you can use this as inporation on
how all our fonts and menus and huds should be?"; "make the style sheet and ill review, also for the dtart menu I was
thinking of slim blocks towards the right side to with each option". Of the sheets (two HUDs, two menus): "hud a, menu
b, yes [the rank names in the thin capitals] and make the rank letters more angular"; of the next: "a bit more angular
try to match the style of the logo as close as you can"; of the last (blade.py): "looks good".

**Built (mine, his to judge on the Pocket).** games/tnd/hud_style.py: the thin capitals (5 x 7) and the blade letters
(D C B A S, 0-9: polygons in a 24 x 30 box after his T, N, D). TND_HUDSTYLE=1 (default off) bakes the FIGHT'S plates
with them, in the boxes they had: the rank block 124 x 31 (letters 14 x 17, filling as before; the broken rule; the
name, track 1), the feed's lines 68 x 9, the combo's count 28 x 11 and 34 x 11 (digits 8 x 11).

**Observed.** The sheets drew the rank 27 tall and the count 21; the plates' boxes give 17 and 11 (CRAM: ~21k words
free; a taller block is +73k). The sheets' FLOOR and health rule at the top left are NOT built: the glass takes four
plates a frame and the fight uses all four. Not yet: the judgment, the pause, the menu (his "menu b" with the blocks),
the Crucible's lettering. hudstyle.zol = definitive + ROOMLIGHT + HUDSTYLE, 32,313 program words.

The sheets' scripts are here (they read frames from a session's scratch folder; sheet.py, chosen.py, blade.py).

## The rest (said: "get the rest done then ill plug")
Built under the same switch, TND_HUDSTYLE=1:
- THE TITLE, his "menu b": his mark a plate (games/tnd/art/tnd-logo.png at 0.65, what is more than 43% there, a dark
  pixel round it: 197 x 120) on the left over his film; the options' slim blocks down the right (one plate, 136 x 96,
  a dotted rule down their left); the chosen one's block (red, stepped out, the star) a plate of its own laid over
  its line. Three of the glass's four plates. The drawn TND is gone. CRAM: the four old menu images were 34,800
  words; the blocks' five are 21,200; the mark 23,640. All plates 336,744 words (were 326,688).
- The pause (PAUSED at twice the thin capitals, the broken rule, three blocks), the judgment's and the records'
  labels and numbers, RESET THE RECORD, the Crucible's setup and its input column: the thin capitals and blade digits,
  each in the box it had.
- Observed on the reference machine (title_pic.py, booted with his card's film): the title, Down twice, the records'
  page, the palace begun, the pause -- all drawn as meant. hudstyle.zol: 32,299 program words.
- Not built: the sheet's BEST line at the title's foot; the film dimmed behind the mark; FLOOR and health at the
  fight's top left (no plate free); the records' page has no mark over it (it uses all four plates).

## "it should match your propsal as close as possible" (he stopped the first bake's crash check to say it)
The first bake kept the old boxes (rank 17 tall, count 11). Reworked to the sheet's sizes:
- The rank block 136 x 46: blade letters 22 x 27, the broken rule, the name tracked 2. FILL_N 5 (was 6), for the CRAM.
- The count 47 x 23: blade digits 17 x 21, a thin red X. Past 99 it is TWO plates -- the count of its tens laid a
  digit further left, and its last digit's own plate (ten of them) -- on the glass's first plate, which only the
  Crucible's input column used; with that column shown the count stops at 99. The 200 big-count plates are not loaded.
- The feed's line 61 x 10 (610 words: the leased buffer is 612), a red point after the word, NO stance mark (the
  sheet has none): 66 cells where there were 198 -- 80,916 words back, which is what paid for the rest.
- Places: the block from y 5, the stance dashes at 49 / 54, the count at 63, the feed at 91.
- The title: BEST and the best rank's letters at its foot (the fourth plate); his film dimmer behind the mark (the
  room's light at 14 of 31 under the film, with ROOMLIGHT).
- Observed (reference machine): the title, the records, the pause, the fight at SSS x15 and at B x3, a count of 204
  and of 7 drawn as meant. 32,330 program words; CRAM 11,504 words free; the boot 121 runs (was 83: ~38 frames longer).
- STILL NOT the sheet: FLOOR and the health rule at the top left (his health is the compositor's bar there already,
  which the reference renderer here does not draw, so it was not restyled blind; FLOOR's number has no plate that is
  always free); the feed's older lines are not dimmer (its inks mean paid / spent / critical).
