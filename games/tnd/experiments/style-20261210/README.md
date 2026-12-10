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
