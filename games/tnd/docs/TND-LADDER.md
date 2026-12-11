# TEAR NOT DEMON: the ladder (2026-12-10)

**Said** (the player, after the logo's lettering, the pages and the death): "I think what we have to do is think about
building TND the full game in layers. These layers are essentially how the game start menu options will be. At the
bottom, we have settings. Records are part of the palace. So its settings, above that is the tutorial DMC 5 style where
the player gets a list of moves, a description on what it is and how it works, and a small window of it used in
realtime. After that is the crucible (training) which is essentially a blank room with the player and his choice of
selected enemies and behaviors. After that is the palace -> which I think we should rename to the forge, here is where
we try out different experiments in arena combat, as the levels move up in the forge, the arena changes (every 10 levels
or so), we change the enemies etc. Then after the forge, is the real game, where we have a full world using the map
generation scheme I was developing for Terminal Limit. The records can be played back and looked at a sub menu of the
forge (palace option) and all menus follow the same theme as pause and judgment, easy to navigate."

Of the world: "one continuous city, inthink we still need to explore how we wnat the city to work, but we can get there
later we still have to work up the ladder". Asked the names: "THE CITY on top". The Forge's own menu: ENTER, RECORDS,
REPLAY, RESET RECORD, and "the records page is the judgement".

## The rungs, bottom to top

| Rung | What he said it is | What exists (2026-12-10) |
|---|---|---|
| SETTINGS | the bottom | nothing; shut on the menu |
| TUTORIAL | a list of moves, what each is and how it works, a small window of it in real time | nothing; shut |
| THE CRUCIBLE | a blank room, his choice of enemies and behaviours | built (ASCENSION C1-C3): its setup page, its input column |
| THE FORGE | the palace renamed: experiments in arena combat; the arena and the enemies change every ten levels or so; its records, played back, in its own menu | the palace as it is (one arena, the floors); RECORDS and RESET RECORD in its menu; REPLAY shut |
| THE CITY | the real game: one continuous city, Terminal Limit's map generation | the generator ported (games/tnd/city.py) and a world over it prototyped (world.py, TND-WORLD.md); the palace's plaza is one node of it; shut |

## Built: TND_LADDER=1 (default off; with TND_HUDSTYLE)
- The title is the ladder: five slim blocks, the shut ones ash; it opens on THE FORGE. Up and Down stop at the ends;
  A on a shut line does nothing.
- THE FORGE opens its own menu (ENTER, RECORDS, REPLAY shut, RESET RECORD); B goes back up.
- RECORDS is the judgment's page: on black, THE FORGE / RECORDS over the rule, the best rank's block, FLOOR and COMBO
  as rows. The judgment's header reads THE FORGE / JUDGMENT.
- Paid for with FILL_N 3 (the rank letter fills in three steps). ladder1.zol = definitive + ROOMLIGHT + HUDSTYLE +
  DEATHANIM + LADDER: 32,631 program words (137 left), CRAM 5,684 left, above the mirror 3.
- Observed on the reference machine (experiments/style-20261210/ladder_pic.py): every screen above; A, A from the
  title begins a run on floor 1.

## What stands in the way of the next rungs (observed)
- The game's program page is full (137 words) and the title's menu lives IN it (the film behind it is the game
  playing). SETTINGS and the TUTORIAL need a page of their own, as the pause has.
- The CRAM is full (5,684 words): every plate added since the logo was paid for by a cut (the feed's stance mark, the
  fill's steps 6 -> 3). Room has to be made before more art.
- REPLAY: one film is kept (the best floor). Playing it back as a record is the title's film, asked for.

## Room (2026-12-10, after "ok keep working")
- **The second instruction set was already in use** (the fused instructions are in every palace cart): no free win.
- **ROOM4** (TND_ROOM4=1): the glass's two per-body passes -- what the last paint showed of each body, and which bodies
  his silhouette touched -- were written out seven times each; now each is a routine taking the body's index on the
  stack, storing what each body's piece stored in the same order. 383 words back in each of the three programs (the
  code is in the frame they share). Proof: games/tnd/measure/lockstep.py -- two carts from the same source (one stamp),
  one tape, the seal (every store folded) compared every frame.
- **HUDPACK** (TND_HUDPACK=1): the plates in the CRAM as runs (a word with its top bit set: a count and the word
  repeated; else the word itself), each run of 4,096 led by the length of the next; at the boot the game's program
  lays them out again, HALF a run a frame (a whole one ran out of fuel: observed, 336,428 words wrong), and moves them
  to the far memory as before. 499,712 words kept as 63,006. Observed: the far memory after the boot equal to the plain
  cart's, all 499,712 words; at least 22,666 instructions spare in a boot frame. The price: the boot's loading 245
  frames, not 122 (about 2 seconds longer). The Crucible's value cells, read from the CRAM, keep a plain copy.
- With them the rank letter's fill is back to six steps.
- ladder2.zol (definitive + ROOMLIGHT + HUDSTYLE + DEATHANIM + LADDER + ROOM4 + HUDPACK): the game 32,335 words
  (433 left), the CRAM 421,118 words left. The menus and the fight drawn on the reference machine.
- The tests' way into the game (tests/test_tnd_style.py) presses Start a second time under the ladder (THE FORGE's
  menu, then ENTER).
- A note: carts with the ladder or the longer boot cannot replay tapes recorded on earlier carts -- his presses land
  on other screens. The first session on such a cart is the next reference tape.

## REPLAY (TND_REPLAY=1)
His words: "The records can be played back and looked at a sub menu of the forge". The Forge's REPLAY takes his best
floor's film from its top and shows it as it was played: the fight's HUD over it, the room at its own light, no menu.
A, B or Start, or the film's end, and the Forge's menu is back. Observed (games/tnd/measure/replay_pic.py): REPLAY
chosen; the film from its top at SSS x5, then x30 400 frames on; B, and the Forge's menu. One cell above the mirror
(2 left). ladder3.zol: 32,365 program words.
- The reset page (LADDER): THE FORGE / RESET RECORD over the rule, what it does, A YES and B NO as blocks, on black.

## SETTINGS, the bottom rung (TND_SETTINGS=1)
**Said.** Offered music, room light and slow-time light: "yes for settings, but also it makes sense to have some dev
options there too for us as needed". (Of the tutorial: "everything from movement and attacks and enemies". Of the Forge's
arenas: "just this next" -- read as: settings first.)
**Built.** SETTINGS on the ladder opens its page, on black: MUSIC, ROOM LIGHT, SLOW LIGHT (eight cells each, filled to
the value by the compositor), DEV OPTIONS >. Up and Down a line, Left and Right its value; A on DEV OPTIONS opens
SETTINGS / DEV: INPUTS (the Crucible's input column in the Forge's runs), NO DAMAGE (a blow lands and takes nothing);
A, Left or Right flips one. B goes back.
- One word holds them (bits: MUSIC 0-3, ROOM 4-7, SLOW 8-11, INPUTS 12, NO DAMAGE 13), above the mirror (one cell
  left): the session's, not the card's -- the record's eight words are full, and a new record version would wipe his
  records. Defaults are the game as it was: MUSIC 8 of 8 (the song's level x 8/8), ROOM 4 (the room at 12 + 2 x 4 =
  20 of 31), SLOW 2 (2 x 2 = 4 more in slowed time).
- Observed (games/tnd/measure/settings_pic.py, the compositor drawn -- gpu.compose, which my renders had left out):
  the pages, MUSIC to 5, ROOM to 6, both dev options on, back, ENTER: the input column on and the room at 24.
**ROOM5** (TND_ROOM5=1), paid for it: the gun down's search for the nearest body that lies, a piece a body, now a
routine -- 383 words. Settings cost ~400.
**The ROOM4 proof, observed:** two carts from one source on his session in lockstep -- every store equal to frame 17,302,
where the record's write puts the cart's identity (the stamp, the program's length, a word of them) in three cells.
lockstep.py now re-joins there and stops on any other difference; ROOM4 + ROOM5 together are being run that way.
ladder4.zol (definitive + ROOMLIGHT + HUDSTYLE + DEATHANIM + LADDER + ROOM4 + ROOM5 + HUDPACK + REPLAY + SETTINGS):
32,351 program words (417 left).

## The tuner, by name, in the pause (TND_TUNEPAUSE=1)
**Said.** Asked to move the SELECT tuner out of the fight's page: "that's ok, a dev option to enable the the tuning menu
ingame through the pause menu? that way we can actually label the knobs so we know whats being tuned".
**Found -- and first told wrong.** I said the SELECT tuner turned nothing in the palace (knob() reads a knob's cell only
under BASE, and I took the palace to be outside it). WRONG: BASE holds in the palace build; the fight's page reads the
knobs' cells 40 times, and the SELECT tuner did tune them. Measured (a build-time print of the decision; the reads
counted in the page).
**Built.** Under TUNEPAUSE the SELECT tuner and its readout are not in the fight's page (650 words); SETTINGS / DEV has TUNER; with it on, the pause has a fourth line, TUNE, and its
page names the fifteen knobs the palace reads (knock, lift, stun, hitstop, slide, body fall, pivot, lunge, keep, hold,
slow time, dodge, jump, carry, plant), his star at one, its value in steps, and a line of what it does; Left and Right
turn it a step (to its own limits), B back to the pause. Observed (games/tnd/measure/tune_pic.py): TUNER on; TUNE; STUN
10 -> 12 steps (1.0 -> 1.2); back; resumed.
- A tuned knob is the session's (power-off forgets it), and a tape played with a tuned knob replays only with the same.
- tune1.zol: the game 31,619 words (1,149 left), the pause 9,624.

## No bleed from the menus into play (TND_NOBLEED=1)
**Said.** "also make sure that menu button inlut does not bleed into game play".
**Observed first** (games/tnd/measure/bleed.py; presses held as a thumb holds them; his jump, move, shots, slowed frames,
frames a button counted as held):
- No seam fired a move or a shot: a fresh press needs the button up the frame before, and the menus' button was down.
- But a held button COUNTS: held 30 frames through ENTER the A slowed time 9 frames; through RESUME or RETRY, 16; the
  Crucible's start, 13 -- the same as a real 30-frame hold in play (the control: 16).
- And every resume slowed time for its first frame back, whatever was pressed: the pause marked every button held 100
  frames ("spent"), and for a frame the fight read that as a long hold.
**Built.** Every menu's way into play (ENTER, the Crucible's start, the pause's RESUME and RETRY, A on the judgment)
keeps the pad as it was then; in play, each frame, what is still held of it is taken off the pad the fight reads, until
it is let go (pad_spent, the last cell above the mirror). The pause's resume sets the buttons up, not 100 frames held.
**After** (30-frame presses): 0 slowed frames and 0 frames held at every seam, the first frame back included; the
controls unchanged (a real A held 30 frames slows 16; X punches). ladder5.zol: the game 31,640 words.

## The red line (2026-12-10)
**Said.** "the play shows a red bar in the middle screen fix that".
**Observed** (games/tnd/measure/redbar.py, the compositor drawn): entry 0 a 2-pixel red rule across the middle
(96..225, 124..125) on the title, in REPLAY, and into a run until his first blow -- P113's blood rule under the drawn TND,
which HUDSTYLE removed while leaving the rule. Under HUDSTYLE it is not laid. Every entry invisible after it on every
screen but SETTINGS' own page. ladder6.zol.
**Chosen, for the tutorial:** scripted -- the game shows each move itself (asked: recorded clips or scripted presses).

## TUTORIAL, stage 1 (TND_TUTORIAL=1)
**Said.** Recorded or scripted: "I choose scripted"; of the draft list: "looks good"; the enemies' window: "attacking you".
**Built.** TUTORIAL on the ladder begins a Crucible run -- one pawn, standing, endless -- in which his pad reads only
the page (Up and Down a move, B back to the title) and the fight reads the move's script, looped; he and the pawn are put
back where they began at each loop. The frame is two plates, black but for a window on the arena (its left panel the
list and his star, its foot the move's name, buttons and what it does). Its lens is side-on, on him, 6.5 off, so he and
the pawn in front of him are both in the window. Stage 1: JAB STRING (X X X), TERMINATOR (X X Y), THE GUN (B held, let
go). Scripts are code: a move is its (frames, pad) steps (DMEM has no room for tables).
- Observed (games/tnd/measure/tut_pic.py and traces): the jab string's jab and cross; the terminator's jab, cross and
  rear uppercut (its Y first lay in the cross's hitstop on the pawn and did nothing; moved 8 frames later); the gun's
  charged shot; B back to the title.
- Found on the way: my SETTINGS black-page rule (MSET over 1) caught the tutorial's MSET 4 and emptied the arena; the
  lens first (fixed, then on the pair's middle) lost him -- a standing body walks back to its own mark.
- Plates: 888,509 words in the far memory (the frame in two pieces, the tune and settings pages cropped: the first try
  ran 25,328 words into the best film's). HUDPACK lays a WHOLE run a frame again, a repeat four words at a time: the
  boot's loading 218 frames (was 435 with half runs). Observed: the far memory's plates equal to the baker's, all
  888,509 words; at least 4,116 instructions spare in a boot frame (of 65,536: tight -- more plates will want a faster
  decoder).
- tut1.zol: the game 31,971 words (797 left).

## The tutorial's window, by the play's own lens (TND_TUTLENS=view; build 116)
**Said.** "why not use the camera from actual gameplay?" -- "we can render into a smaller window?" -- "run the zeta
hypothesis" -- (to the fit and the core) "yessss".
**Built.** The machine got a view (docs/ZETA0-FRONTIER.md, "A view"): the same picture at half size about a centre the
cart names. The tutorial asks for it about its window's middle and leaves the lens alone: what is in the window is what
play shows, smaller. Outside the tutorial the word is 0 (the whole picture).
- Observed (reference machine, build/dev/tut2.zol): the three moves in the window from behind his shoulder; the title
  whole again after B; the word 0xD611E8D9 in the tutorial, 0 before and after.
- The pawn stands in front of him and is mostly hidden by him, as an enemy he faces is in play.
- On a core before 116 the word means nothing: the whole picture, behind the page. tut2 wants build 116.
- Tried first and left as a switch (TND_TUTLENS=pull): the lens pulled back and turned -- not the play's picture.

## The black corners (TND_SKYCLEAR=1)
**Said** (the tutorial on build 116): "theres black corners on the top of the window, i think i saw them too when doing
uppercuts in gameplay".
**Observed.** Both are one thing, and the game's, not the new core's: the sky is one triangle with its apex up (P21b);
past its sloping sides the frame is the machine's clear, near black. A lens tipped up 70 in play: 15,544 near-black
pixels, two corners. The half-size view shows twice as far each way, so the tutorial has them always.
**Built.** The clear laid in the fog's own colour each frame (spec.CLEAR_SET, with the room light's level): the same
frame, 1,462 near-black pixels (his clothes), the corners the sky's colour to the bit. build/dev/tut3.zol.

## The window is the play's glass (with TND_TUTLENS=view)
**Said.** "can the windowed screen be the same screen ratio as gameplay?"
**Built.** The window is exactly the half-size picture: 160 x 144 at (124, 26), the glass's 10:9, and what is in it is
what play shows, edge to edge (before, it was 196 x 220 and showed the world past the play's frame). The page's black
above and right of it and its top and right edges are compositor rectangles (no plate words; put out again at B); the
foot plate reaches up to it, the move's words under it. build/dev/tut4.zol: plates 898,309 words, 220 runs at boot.

## THE FULL TUTORIAL (games/tnd/tutorial.py; build/dev/tut6.zol)
**Said.** "ok now the full tutorial, make the enemy a stationary enemy at the center of the ritual circle and make sure
no ui is shown for the example. each needs to land the hit as described. theres a lot of tech so make sub menus as
needed".
**Built.**
- SUB MENUS: the page opens on eight groups (STANCES, FISTS, TIME, GUN, TARGETING, MOVEMENT, AIR, ENEMIES); A opens a
  group's moves, B shuts it, B again is the title. 37 moves. On the groups' list the window plays the group's first.
- SCRIPTS ARE DATA: a move is its (frames, pad) steps in the CRAM, a word a frame brought by the mover; each word
  carries the move's facts beside the pad (its body, whether it fights or lies, where he begins, its lines, whether it
  is the last of its list), so the game holds no table and no new cell (tutorial.py's header has the bits).
- THE BODY AT THE CIRCLE'S MIDDLE: at each loop's start the move's body is stood (or laid) at the middle, its mark put
  there too (a body that stands walks back to its mark), at rest; the other kinds off the board; he before it, facing
  it. ENEMIES: the pawn, the common, the elite or the Tyrant there, fighting, he standing still.
- NO UI: the fight's display list is put out in the tutorial (the stance's pips stood on the window's edge); the
  health bar and the rank were already not laid. The gun's mark on the body, part of aiming, is still drawn.
**Observed** (games/tnd/measure/tut_lab.py, each move three loops over, hits read from the body's cells):
- 35 of 37 the same every loop, each landing what its lines say. BOXER lands one jab of two on its first loop after
  a change of move, two after; the COMMON lands one or two blows on him as its own clock has it.
- Found: the first uppercut never landed from where he began (a step in first: IN); the lying body got up at once
  (its down clock is put back now); a slide owed from one loop ran in the next and the lance landed on alternate
  loops (found by the loops' cells; SLT/SLV/SLF and the mode's cells cleared at a loop's start); the mover reads the
  machine's own CRAM, not the renderer's copy (the lab's pokes went nowhere for a round).
- The menus by the pad (swarm/style/tut_nav.py): bounds hold, A in a group does nothing, B B is the title; the marks
  are the boot's again there and in a Forge run after; no trap.
**Not in it.** The wall grind (wants a body at a wall), stepping between targets (one body).
**Costs.** The plates: 1,330,840 words, 325 runs: THE BOOT'S LOADING 326 FRAMES, 5.4 s (was 3.7). The game 32,188
words (580 left). The tutorial's plates are in a far region of their own (0x400000).
**Play outside it.** First tried on his tape, tut4 against tut6: VOID -- tut6's boot is a hundred frames longer, so
his presses fall elsewhere and the two part in the boot. Then a twin with the same boot (TND_TUTOFF=1: the plates and
tables, without the tutorial's frame code) and one seeded session of 20,000 frames in the Forge, thumbs' holds, all
three stances, pauses (games/tnd/measure/synthstep.py): all 208 named cells equal on every frame, floors 1 to 7
played. A generated session, not his play: a tape recorded on tut6 would prove it on that.

## THE CRUCIBLE'S PAGE, WITH A WINDOW (TND_CRUVIEW=1; build/dev/cru1.zol)
**Said.** "ok now the crucible menu, i was thinking we could do something similar with a window that shows the
situation." Asked what the window shows and from where: "Live preview" and "Raised overview".
**Built.** THE CRUCIBLE on the ladder begins a Crucible run at once with its setup page open over it (MSET 1): his
pad reads the page, the fight reads none. Each frame the lines' values are the Crucible's cells, and each body is
stood at its mark if it is chosen and off the board if it is not; THEY FIGHT and they come at him where he stands.
The page is one plate (black, the heading, the lines' names, the keys, CLEAR where the window is) under the values'
column, the mark and the floor's number; the window is the machine's view at half size from a lens raised behind him
(12.5 back, 6 up, tipped down 70), the haze half as heavy while it is open (from up there it hid the far side). A
begins the run as chosen (the boot image again, as it always did); B is the title. Nothing of the fight's HUD is laid.
The setup's own code is the same code, emitted here and not under the film (a Python function now).
- Observed (games/tnd/measure/cru_pic.py): pawns 2 -> 4, the common, the elite and the Tyrant each appear as its line
  is set; with FIGHT they reach him (his hp 140 -> 120); STAND and they go back; lines set off leave the board; A
  begins with those bodies; B and the title, and the page again.
- Found: A's own press began the run AND turned him round (the page's begin read the pad after I had put it out, so
  nothing was spent): the pad is put out after the page is read. The haze was left light in the run begun: it is set
  every frame now, its own value outside the preview.
- Costs: the page's plate, 92,160 words: the boot's loading 349 frames (5.8 s). The game 32,560 words (208 left).
- Play outside it: the twin with the same boot (TND_CRUOFF=1) and the seeded session of 20,000 frames in the Forge
  (synthstep.py): all 208 named cells equal on every frame, floors 1 to 6 played. A generated session, not his play.

## HIS TWO HOURS ON tut6, AND THE SEAL (build/tapes/20261210-234044.ztp; core 0.116.0; games/tnd/measure/seals.py)
455,680 frames, 579 seals; the session's saves at its start are the 20261210-213219 files.
- Observed: the first 207 seals hold on the reference machine -- his play to frame 36,808, the tutorial and the view
  in it. The seal at 219,076 does not. At 36,808 he paused and left it 288,489 frames (80 minutes); the last seal that
  held (88,012) and the first that did not are both inside that pause, floor 11 of the Forge, no page open, the view
  off, nothing pressed between them.
- Observed: the reference's seal takes none of the tape's later values at ANY frame to 332,000 (swarm/style/
  seal_find.log): not a frame out of step; something stored differed.
- Observed: judged an interval at a time (the tape's seal taken where the two differ): 577 of 579 intervals hold. The
  two that do not are 88,012..219,076 and 219,076..325,320, both wholly inside the pause. Every interval of his play
  after it holds, 370 of them: the game's state on the Pocket and on the reference was the same when he came back,
  and all the way to the end.
- Observed, in the source: the game STORES the card's sound words into the voices' page each frame (the music's frame,
  step 2), so the card's data is in the seal; the silicon lands a read at its legislated frame ready or not
  (zeta_top.v, I_CRD); the music asks a wait of two, measured clean over 1,088 reads (SD-LIBRARY, build 109) and
  nothing longer. The two broken intervals hold about 79,000 reads.
- Supposed, not shown: a block of the sound came late from the card at least once in each of the two intervals, and
  was heard as a few frames of the block before it. Which read, and what words, the tape does not say. A count of late
  reads kept by the machine (CARD_DIAG has the measured latency of the last request only) would say.
- The view's silicon is not in question on this tape: every interval with the view on holds.
