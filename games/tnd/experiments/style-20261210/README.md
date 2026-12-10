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

## The pause and the judgment as pages (2026-12-10)
**Said** (at a plug; hudstyle.zol went on the card as it was, by his answer "put was ready on the card and then start
work on pause and judgment"): "i wanted the pause menu and judgment like to have on your proposed. not just changes to
the already score and oause menus".
**Built.** Both are pages ON BLACK: in their frames nothing of the world is listed (ol_none after the list is counted;
what the glass kept of the bodies is kept through a pause, GSTALE), and the death's dim is off once the judgment is up.
- The pause: his mark small (112 x 70) at the top left, PAUSED over the broken rule, FLOOR and COMBO as a table's rows
  with their numbers at the rows' ends; RESUME / RETRY / LEAVE as slim blocks on the right, the chosen one's variant.
- The judgment: THE PALACE / JUDGMENT over the rule; the rank's block under it; NEW BEST with the star beside it when
  the run passed the record; FLOOR and COMBO as rows.
- FILL_N 4 (was 5) for the CRAM: 7,408 words left. 32,358 program words. hudstyle2.zol.
- A fault of mine found on the reference machine: the pause's art did not draw -- its size word (134 rows << 16) went
  through `push`, whose immediate is 24 bits signed. push32.
**Observed** (pages_pic.py): the pause, RETRY chosen, the fight resumed; the judgment, and the run begun again by A.
**NOT built, of the sheet:** on the pause, RANK (four plates: art, blocks, two numbers); on the judgment, TIME,
EXECUTIONS and the STANCE split (the game does not keep them, and there is no plate for their numbers), and the
AGAIN / RETURN blocks (the judgment has no menu of its own: A begins again, as before).
- hudstyle2.zol on his 30-minute tape 20261210-125229: 109,892 frames, no trap. hudstyle.zol (on the card) on 20261210-114334: 20,890 frames, no trap.

## After the pages on the Pocket (2026-12-10, tape 20261210-142514, 4 m 21 s on hudstyle2.zol)
**Said.** "few quick things, the red line right under TND on the start menu looks like its incomplete and some times
flickers. the pause in gameplay flickers the gameplay right as its going to black, on the slow mo can we make it just
slighlty less dark. and we need a proper death animation."
- The line. Observed in the plate: the mark's blade below the long rule was only its dark edge -- his file fades it
  out and the 43% cut dropped the red. Kept down to 14% below the rule. The flicker: SUPPOSED the 18 pixels where the
  mark's plate ran under the blocks' plate (the reference machine shows no flicker); the mark's plate is cut to end
  where theirs begins. For him to see.
- The pause's flicker. The reference machine, frame by frame, shows none; SUPPOSED on the Pocket the picture is a
  frame behind the compositor, so the page's first frame showed the last listed fight uncovered. Nothing is listed
  from the dark's first frame now, and the judgment's list is emptied a frame before its dim lifts. For him to see.
- Slowed time: it has no dark of its own; what he saw is the room's standing level (20 of 31). In slowed time the
  room stands at 24 (TND_RL_SLOW 4), eased a level a frame.
- hudstyle3.zol, 32,369 program words, on the card as TND KINETIC. Not replayed on a long tape yet.
- The death animation: asked of him what it should be.
