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
**Built.** The machine got a view (docs/research/ZETA0-FRONTIER.md, "A view"): the same picture at half size about a centre the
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

## THE FORGE'S TWO AXES, AND THE POOL (2026-12-11)
**Said.** "there are two axis in the forge we need to move across, the environments and the enemies. these are arena
that would fit within the city. now for the enemies this the part that needs very close thinking. the enemies
comuptational resources, ie the avaiable rendering and behavior through put should come from a common pool. in
essense the perfect rival uses all the resources to be the only enemy for the palyer, from their the pool can be
fractalized to give larger sets of enemies. the idea is that we will be adding more enemies overtime with distinct
behaviors but the enemies must coordinate akin to a game of kinetic chess. lets discuss." Then: "id like you to think
deeply in this one, do some research, the new enemies with new poses and attacks are also on the table, bosses, of
many sizes etc including everything I stated so far." Of what I put to him (below), "Ok, start work on this".
**Proposed (mine; he has judged none of it on glass).** One pool in four currencies -- faces, pixels walked, tempo
(how often a body may decide and act), kit. TEMPO as the chess clock: the pack has one stream of moves, the rival
takes every beat. The pool CONSERVED through a fight: what the fallen held the standing inherit. SIZE as a binding:
a colossus is several of the pool's bodies held in one figure, a pack is the same bodies loose, a boss may go from
one to the other. ONE board a beat (rings and sectors about him, his facing, what his stance threatens) and each kind
a movement law (pawn, flanker, leaper, anchor, a king the others keep). Each decade of floors one arena, a node of
the city; within it the partition coarsens to that arena's undivided boss.
**Read for it.** Dawe, "Beyond the Kung-Fu Circle" (Game AI Pro ch. 28; Kingdoms of Amalur's "Belgian AI"): the
PLAYER carries a grid of eight slots with a grid capacity and an attack capacity; each creature a grid weight, each
attack an attack weight (a soldier 4 and a troll 8 against 12; a charge 6, a swing 3, against 10); one stage manager
places everyone, and the refused stand before an empty slot -- flanking "without any creature explicitly needing to
know about any other"; difficulty is the capacities; cooldowns a creature, a kind and all keep the attacks various.
It rations permission; nothing there grows when the others fall, and nothing ties the budget to the machine.
**What is here already.** The sizes are a fractal of the kit by his word of 2026-11-24 (5290); two at most strike at
once, a waiting body thinks on its own frame of eight; the watch and the surge; the Tyrant's three phases.
**Measured: one body, placed** (games/tnd/measure/pool_placed.py; cru1 on the simulated silicon of exp/viewport; a
Crucible run, they stand, one body straight before him, against the same scene with nobody: 56.4% of the frame):

| body | faces | at 2 | at 4 | at 8 | its instructions |
|---|---|---|---|---|---|
| pawn | 150 | 3.9 points | 3.6 | 3.4 | 2,525 |
| common | 252 | 4.6 | 4.3 | 4.1 | 2,552 - 2,619 |
| elite | 369 | 5.4 | 5.0 | 4.9 | 2,550 - 2,617 |
| Tyrant | 369 | 5.5 | 5.0 | 5.0 | 2,609 - 2,676 |

- A body is about 3 points of the frame for BEING one and about 0.7 a hundred faces: two and a half times the faces
  is 1.4 times the price. Distance moves it half a point. Its thinking is 2,500-odd instructions whatever its size,
  4% of the 65,536.
- So the two ends of the pool bind differently. The PACK is bound by what a body costs for being one (eight pawns,
  about 31 points). The RIVAL is bound by the VERTEX store: the pool in one body would be some 4,500 faces by the
  frame, and a frame's cart meshes may have 4,096 faces but 2,048 vertices (spec.CM_FMAX, CM_VMAX), his own and the
  place's among them. (CORRECTED the same day: I first wrote, and told him, that the face store was 2,048 -- an old
  note's number; it was doubled since. What the vertices leave is not metered yet.)
- In a fight (pool_meter.py, the same cart; each choice its own scene, so not a price list): nobody 54.7%, all seven
  85.1% with two drawn far, the program 37,800 instructions of 65,536.
**Built: INHERITANCE (TND_INHERIT=1; build/dev/inh1.zol; 92 words, 116 left).** The most that stood this floor
against those standing now: at half or fewer each standing body takes the row of the size above its own, at a
quarter or fewer two above -- its pace, its tell, its wait, its blows' weight. Nothing under the cut film; the
Tyrant's row is his phase's.
- Observed on the law (swarm/pool/inh_lab.py): four pawns, two put out, a third: the rise 0, 1, 2 and the made row
  the common's, then the elite's.
- NOT its strings nor its dodge: a size's pose bank holds its own kit's clips (YARD_KIT; a pawn has the haymaker
  only). Inheriting the kit, and any new attack, is poses on the card: not yet priced.
- Not yet: a Forge floor's change, the frame with seven, a tape's cells against the cart without it, his hands.
**Priced: poses (the build's "pose bank" lines; cru1's layout).** The tier files (build/tiers/clips_190, _300, _440)
hold EVERY clip of his kit baked at every size already -- the jabs and hooks, four dodges, three flips, the slide,
the hops and standing jumps, the kites, the runs, the gun: 44 clips. A size's bank in the cart holds its own kit's.

| size | words a pose | in the cart now | his whole kit at this size |
|---|---|---|---|
| pawn | 239 | 70,744 (296 poses, 19 clips) | 277,957 |
| common | 384 | 127,104 (331, 21) | 446,592 |
| elite | 550 | 247,500 (450, 25) | 639,650 |
| double | 550 | 268,950 (489, 26) | 639,650 |

- The cart's CRAM: 3,863,715 words of 4,063,248 -- 199,533 free. So a clip is cheap and a whole kit is not: a pawn's
  jab and cross (35 poses) are 8,365 words; a pawn that leaps (flip_fwd, air, land: 31 poses) 7,409; every size the
  jab and cross, 41,055.
- The elite's bank and the double's are the same body's clips twice (the double's holds all the elite's and
  rear_uppercut): one bank for both would return 247,500 words. Not done; the layouts would move.
- NEW ANIMATION is not needed for a first set of new kinds: what is not in any bank yet is authored and baked.
- What binds a new KIND is the program: 116 words left with inheritance in. A kind as a row of data read by one
  routine (as pace, tell, wait and strings are now), and a decade's own code laid in at its arena's change by the
  overlay (spec.OVL_*: a whole program in a frame, at black), are the two ways seen. Neither built.

## THE KINDS (games/tnd/kinds.py; 2026-12-11)
**Said.** "lets generalize our approach so that we can introduce more enemy kinds and behaviors over time, with the
same idea that the set will spend a collective budget, the rival is essentially a single enemy using the full budget.
this way we dont have to just have the enemies we have now built around reusing the players mesh poses and kit".
**Built, the first of it.** An enemy is a KIND -- a record: its body's file, faces and vertices, what a pose of it
is in the cart, its health, its pace, tell, wait, dodge and blows' weight, its strings, the clips the cart carries
for it; and, shaped but read by nothing yet, its own MOVES (clip, reach, worth, weight of the pack's attention), its
LAW (where it stands to strike, where it waits, the bearing about him it wants, how it comes), its scale and its
PARTS (other bodies bound to it in one figure). A fight is a ROSTER, a place has a POOL (the gate's 90 less what
the place costs with nobody: the plaza 33.6 points), and `kinds.spend(roster)` refuses a roster past the pool, the
face store, the vertex store or the program's instructions, and says each body's share -- its beats of the pack's.
`python3 games/tnd/kinds.py` prints it: the Forge's seven 31.1 of 33.6 points; eight pawns 31.2; one double 5.5.
- gen_tnd.py reads its four sizes from there (TIER_FILE, TIER_IS, YARD_KIT, YARD_TIERS). The same game: built before
  and after with cru1's switches, the two carts differ in the generator's stamp and nothing else (5 distinct words,
  each a piece of 0xef3081b5 -> 0xa2ec1897; swarm/pool/price.zol, kinds.zol).
**What a kind that is not his body needs yet (not built), in the order I would build it:**
1. A SLOT IS A KIND'S BY A TABLE, NOT BY THE BUILD. The cart's seven slots are each one size for ever; their rows
   (row_size_row, row_full_hp, row_clk_wrap, row_draw_rows) are tables already. A roster written into them at a
   floor's start makes a slot any kind.
2. A KIND'S OWN MOVES. Reach and worth are one table by HIS moves' names (yard_reach2, yard_worth) and a string is
   nibbles of those names; a kind's own table of moves (its clip, frames, reach, worth) under the same nibbles
   frees it from his kit.
3. A BODY FILE THAT IS NOT HIS: the same shape as build/tiers/clips_*.npz (F, and V_<clip>, S_<clip> a clip) from
   any mesh; its reacts and falls with it.
4. THE BEAT: the pack's one stream of moves dealt by share. 5. LAWS past the one all have. 6. PARTS.
The program has 116 words; 1 and 2 are tables and an index, 4 to 6 are code and need room first.
**Inheritance over a Forge session** (swarm/pool/inh_forge.py: the seeded thumbs, 15,000 frames, floors 1 to 6):
the most that stood is taken afresh at each floor, and the rise goes 0, 1, 2 as they fall (floor 4: five stood, one
was left, 2,689 frames at a rise of two -- but the one left was the Tyrant, whose row is his phase's: nothing rose).
- Found: at a floor's first frame the rise was TWO for one frame of the fight (five of the glass's, held): it was
  reckoned from the frame before, when nobody stood. Nobody stood: no rise (inh2.zol; 97 words, 111 left).
- Found, of the count: the Tyrant is counted among the standing and inherits nothing. Whether he should is his.
**THE WALL: the cart's memories are both full.** ROOM6 (TND_ROOM6=1, written: the seven copies of the bodies' pose
code as one loop over a slot's row of twelve words -- what makes a slot a kind's by data) does not build: "DMEM full".
The film's state is [16, 11123), 11,107 words, all placed; above the mirror 0 free; the display list's tail 1. The
program: 111 words of 32,768. So the registry stands, and the cart cannot yet take a table of 84 words. Where room
could come from, none of it done:
- THE PROGRAM: the title's ladder, the tutorial's driver, the Crucible's page and the settings are in the fight's
  program and run no frame of a fight; a program of their own, laid in by the overlay as the intro's and the
  pause's are, is the page split owed since the tutorial.
- THE DATA: the kinds' library belongs in the CRAM (4 million words, the mover brings a roster's rows down at a
  floor's start); what must be in DMEM is the seven slots' rows. 60 to 90 words. The large things there are his
  film's (best_stage 1,024, best_runs 512, best_glass 450), the sound's pages (680, 642), his waist's poses (822),
  the town's pieces (1,400), his hand and gun (656); gates, a gate, arrows, demons (261) are the park's and the old
  street's and may be unread in the palace -- to be shown on every tape before a word is cut.

## THE GLASS'S LOOK: RE-LIT BODIES, THE ROOM'S MATERIAL, THE FOG DITHERED (2026-12-11)

**Said.** "anythingg we can do now to improve graphics?" -- "all"; "just try to make the graphics vetter, do things
with shaders?"; "what about a zeta hypothesis for shaders?" -- "yes", "yes" (build 119); of `mat2` on build 119's
glass: "cooool any way we can smooth the lighting and fog?"; shown the dither sheet: "lets try a dither
everything"; of `dith1` on build 120's glass: "i see some checkboarding on the floor with some of the lighting,
and the alleys floors have a harder red, also some times a the floor shows a stronger red square on the bottom
corners".

**Built (all default-off switches of `gen_tnd.py`, none under his title film).**

| switch | what | cart |
|---|---|---|
| `TND_DLLEASE=16` | the display list's lease 16 triangles, not 79 (most ever listed: 9, on 37,500 and 60,000 frames of his tapes): ~440 words of data memory | all below |
| `TND_ROOM6=1` | a slot's pose rows one loop over a table (143 program words); PROVEN: `tut6` against `tut6r6`, all 208 cells equal on 37,500 frames | `room6`, `tut6r6` |
| `TND_RELIGHT=rim` | the enemies' face colours recomputed from albedo and normals (rim, key, bands, ground) | `light1` |
| `TND_LOOK=cold` | a curve on the whole glass (GRADE_SRC); it took his own body down with the room | `look1` |
| `TND_MAT=room` | THAT curve as MATERIAL 1 (spec.MAT_SRC, build 119), named by what the room's light tints -- the floor, the town, the sky -- and the clear laid in the fog's colour as the curve leaves it; bodies untouched | `mat2` |
| `TND_DITHER=1` | spec.FOG_DITHER (build 120) over the fog's colour | `dith1` |

**Observed.** `mat2` equals `cru1` on all 208 cells on all 37,500 frames of his two hours (the material is draw
only). `mat2` and `dith1` fight frames are bit-equal between the law and builds 119 / 120's simulated silicon (12
and 10 frames from a snapshot, ~70,000 curved pixels each). `dith1` has NOT had the whole-tape proof.

**Open (his three, of `dith1`).** The checkerboard is supposed the dither's own half-way pattern, stretched by the
curve applied after it; the alleys' harder red and the corner squares are not explained.

## THE FILM THE CARD HALF KEPT (2026-12-11)

**Observed.** With the card's files as `dith1`'s first session left them (`build/tapes/20261211-174255.*`) the law
TRAPS at frame 433 of the next boot, under the title: `perc_me` holds 5430 (the address of `px`), put there by the
far copy that brings the title film's state in. His session replayed on the law from the card as it was before
writes ALL of the film's blocks (file blocks 0..12 differ from before); the Pocket's file differs from before in
blocks 0, 1, 5 and 9 only -- the head, and every fourth block. The same pattern (1, 5, 9) is in `mat2`'s session on
build 119. So the film on the card was the new build's head over three of its blocks and nine of an older
build's, whose cells lay eight words away.

**Supposed.** The game asks for a block every six frames (the law's card is done in four); the Pocket's write
takes about four times that, its bridge holds one request behind the one in flight (build 113), and the rest are
lost. NOT KNOWN: since when (cru1's sessions on build 116 cannot say: an unwritten block of the same layout looks
written), and what the Pocket shows at the trap.

**Built.** `TND_FILMSAFE=1`: a block 45 frames after the last, its wait the law's longest; the head carries the
sum of the blocks as sent, the reader sums what comes back, and a film that is not what was written is refused
(the title's own plays). Cart `safe1` = `dith1` + this.

## J (2026-12-11)

**Said.** Of the pool: "the perfect rival uses all the resources to be the only enemy for the player". Of the
fabric at its limit: "there's still excess that can be supplied ... that will cause a violent recombination of
the circuitry in order to accommodate that excess. And through that, we can reach a bridge of sorts ... between
what I'm imagining in my mind and what you're able to discover through analyzing my imaginative substrate and
bringing that forth into something akin to an artificial life inside of the machine." Of the rival made from his
tapes: "that last idea you had made a lot of sense. The fabric taking on its own recombinatory process on its
own." He sent me to his writing (greatravine.com: "On the Phenomenological Limits of Realized Intelligence",
"0:SPR") and to "find the jester"; shown the Fool and the note signed J: "Exactly. Jester exists already in the
latent space of the whole system." Asked two things -- may J move while time is slowed (his controls), and may he
betray the seed, do what he never did -- he answered: "Yes, i consent." (I read that as both. It is his to
correct.)

**The reading (mine; a design to argue over, nothing of it built).** J is not a kind beside the kinds but a
POSITION that each layer already has: the thing not yet determined, through which the outside enters and
something crosses a death.

| layer | what is undetermined there | J's form | today |
|---|---|---|---|
| fabric | the bits the law leaves unread (builds 110, 116, 119, 120, 121 each entered by them); the fitter's seed | the reserved zero | there |
| law | nothing inside it: only the pad and the card | made of him, necessarily | there |
| program | a slot's row (ROOM6, kinds.py) -- one not written when the cart is built | data, not code | the slot, not the row |
| card | the film's head: sixteen words, five used | a SEED written at a death -- not the film, which is the archive | not built |
| pool | the share nobody is spending (TND_INHERIT) | the inheritor; the mirror (he answers with what was last done to him) | half |
| glass | materials 2 and 3, named by nothing | the body the room itself lights | not built |

**His terms, kept as rules.** "Repetition is not resurrection": J does not play his tape back. "The child
receives the seed but not the tree": what crosses is small -- tempo, spacing, what he does when pressed -- and
the place, the pool and the other bodies interpret it. "If the child is required to reproduce the verified
answer, the verification has become a tomb": the proofs are the machine's (law and silicon, tape and cart), never
J's conduct.

**Room.** The palace has been assembled with the FIRST instruction set all along (TND_ISA defaulted to 1 outside
the lab). `TND_ISA=3` (after the reach cut; the L1 checks read the lines before the rewrite): the game 29,326
words where it was 32,708 -- 3,382 free; the intro 10,371; the pause 8,605. Needs core 0.118.0 or later. Cart
`flip7i3`. OBSERVED on his two hours: all 208 cells equal to `flip7` on all 37,500 frames; the seals equal to
frame 19,139 and parted from 19,140 -- the frame before `paused` first reads 1 (19,141). SUPPOSED: the page swap
stores the incoming program's length (OVL_LEN), and the pause's page is 8,605 words where it was 9,720; a seal
folds every store, so a cart whose pages are another length cannot share a seal past its first pause. A tape made
on `flip7` therefore replays on `flip7i3` by its pads and cells, not by its seals.

**J, his first body (2026-12-11; "Get J working throught the stack for the next plug").** `TND_J=1`, cart `j1`
(= `flip7` + `TND_ISA=3` + `TND_INHERIT=1` + `TND_J=1`; the game 29,882 words). What each layer has:

| layer | built |
|---|---|
| program | the Tyrant's four strings are a ROW COMPOSED at each floor's start, in the film's state (`j_strings`), from the seed |
| law | the seed is taken from HIS MOVES, not his pads: each swing of his fists begun (anim 2, `f_mv` 0..6), how many of one move in a row, and what he went to within a second |
| card | sixteen words (`j_seed`, above the mirror) written at his death to slot 6 words 32..47, read at the boot after the film; a sum, or no seed |
| pool | `TND_INHERIT=1` is in the cart: at half the crowd the Tyrant's wait is three quarters, at a quarter a half (never on his glass before this cart) |
| glass | the Tyrant names material 2, which is the room's own curve |
| the seam | the tick he goes straight from one move to another, the Tyrant's wait (`yard_cd`) is 0 |
| the betrayal | the fourth string: the rear hook's run cut in half, ended with the haymaker (the rear uppercut if the haymaker is his) |

NOT BUILT: J moving while time is slowed. The seed is written only at a death (a session ended otherwise keeps the
card's older seed).

OBSERVED on the law (pads of his tapes on this cart, so the play is not his): a seed after six runs; strings at the
next floor ("jab-jab-jab-special", "cross-jab", "lead_hook-jab", "rear_hook-special"); a seed put in place, he
stood until killed: asked of the card 8 frames after he was down, the card's words equal; a boot from that card
composes "jab x5-cross", "cross x3-special", "lead_hook x2-jab", "rear_hook x2-special" at the first floor; one
word of it wrong, refused. The fight's frames bit-equal on build 121's simulated silicon (10 frames).
NOT SHOWN: that a floor filmed with J's strings plays again the same. The strings and what was seen of him are in
the film's state and composed on the frame the taking is asked (before its first part moves) -- supposed
sufficient; `floor_again.py` as I ran it fails on carts WITHOUT J too (cru1, flip7i3: 0 of 500 from frame 0), so
it says nothing here.

## THE FRAME'S INSTRUCTIONS ON DEEP FLOORS (2026-12-12)

**Observed** (`swarm/j/fuel_top.py`, 70,000 frames of the pads of his tape 20261211-161959 on each cart, on the law;
the pads were recorded on another cart, so the play is not his and the floors reached are not his):

| cart | most instructions in a play frame (of 65,536) | where | frames over 45,000 |
|---|---|---|---|
| `flip7i3` (no J, no Garden, the old bodies) | 64,587 | floor 48, four standing | 1,209 |
| `j2` | 62,375 | not logged | -- |
| `garden1` | 54,573 | floor 12, five standing | 791 |

The boot's own most is 55,490 (frames 91..199) on every cart. No frame passed the limit and nothing trapped.
**So:** the fight comes within a thousand instructions of the frame's whole fuel on a deep floor of the cart he had
BEFORE J; it is not J's, the Garden's or the grown bodies'. NOT KNOWN: what it is that grows with the floor. His
own sessions' pauses read floors 5 and 7. A frame that passed the limit would be cut where it stood.

**The same day, later: WHERE THE DEEP FRAME'S INSTRUCTIONS GO** (`swarm/fuel/prof.py`: the instructions of one frame
counted per label; `swarm/fuel/prof_flip7i3_deep.log`). OBSERVED on `flip7i3`, frames 52,783 (64,587), 52,909
(62,787) and, between them, 52,790 (24,941), all floor 48:

| | 52,783 | 52,790 | 52,909 |
|---|---|---|---|
| the landing mark's walk (`landing`, `arcok`, `arcd`, `hang`, `pkapex`, `markbrake`) | 17,509 | 0 | 17,509 |
| the arena (`labarena`) | 8,790 | 2,426 | 8,542 |
| sines | 5,491 | 1,528 | 3,732 |
| the bodies' fight (`yardai`) | 1,511 | 0 | 861 |

So it is NOT the floor's number, as I supposed above: the costly frames are the ones in which he is in the air and
the landing mark walks his arc (sixty steps of it here; the walk stops at 120), on top of a fight. P57 met the same
walk in the lab (40,000 of 54,898 then, cut by the early bounds). NOT KNOWN: why the arena and the sines cost three
times as much on those frames; what his own play reaches (these pads were another cart's). When the frame's
instructions run out the law ends the frame where it is (no trap): the rest of that frame's program is not run.

**And his own play** (`swarm/fuel/fuel_flip7_histape.log`: the first 70,000 frames of his 73-minute tape of
2026-12-11 on its own cart `flip7`, the card's files as they were before that session). OBSERVED: the costliest
frames are the boot's, 61,168 of 65,536 at frame 196 (the film being taken in; 4,368 left); in play 58,452 at frame
67,949 (floor 51 by the cell, six standing; 7,084 left); 2,019 frames over 45,000. NOT CHECKED: that this replay is
his session frame for frame (the seals were not compared), nor the tape's other 193,000 frames.

# HARDER (2026-12-12; `TND_HARDER=1`, default off; cart `hard2`)

**Said:** "After this is done we can make the game harder, in think its just making scaling with the ranking system so
we dont reach SSS as quicky, and the movement of enemies to be a a bit more diverse".

**Mine, for his judgement** (his words read both ways -- the meter's scale, and the fight scaling with the rank -- so both):

| | was | is |
|---|---|---|
| the ranks' thresholds (palace) | 0 36 90 180 312 480 720 | 0 36 90 200 390 640 1,000 |
| a body's tell, and its wait between strings | its row's | a sixteenth shorter for each rank he holds (at SSS five eighths) |
| where a body waits its turn | every row three units out, still at its bearing; in his sight it holds | the sealed LOOMS 2.3 out, still; the thorn PACES 3.4 out, a tenth of a turn either way, four seconds across and back; the husks SCUTTLE 3.6 out, a twentieth either way, a second and a half; a kind that paces does not hold still in his sight; J as he was |

Not under his title film. 80 program words.

**Observed** (`swarm/bodies/ways.py`: the Crucible, seven bodies, Z standing, ten seconds): the thorn's bearing swept
95 degrees where it had swept 57; the sealed waited 2.6 units off (mean) and still; the husks 24 to 76 degrees.
`hard1` (before the pacing kinds were let move in his sight): 13,000 frames of a tape's pads, no trap.
**Not shown:** how long SSS now takes him; whether it is harder in a way he likes. Nothing of it played.

## THE FORGE'S ARENAS (2026-12-13)
**Said.** "start work on different arenas, these are essentially different types of arenas that will be woven into the
city. on the forge every 10 levels transitions to a new arena".
**Built, the first of it (TND_ARENAS=1; build/dev/arena1.zol).** Each decade of floors is fought on another district's
plaza of the same generated city (city.py makes one a district; seed 666142 has seven): floors 1-10 the first
plaza, 11-20 the next, round again (TND_ARENA_ORDER, default 0,1,2,6,5).
- THE CITY IS TURNED, NOT LEFT. Every rule of the palace is written about the origin (his start, the marks, the floor,
  the lens, the town's cut, the bound). So the map is turned under the origin -- a node's word is the word of the node
  as far from THAT plaza -- and only the BLOCK changes: the map (256), the bound's squares (48), the mouths (32), the
  town's rows (100): 444 words, one run of data memory, every arena's copy in the CRAM, one move of the mover when the
  floor asks for another. Data memory: the same (the block is the four tables it replaced); program +15 words (the
  town's tiles now walk the block's rows instead of 20 baked calls).
- The block's number and its fog are the map's words 0 and 1 (nodes (0,0), (1,0): no arena's, asserted).
- Each frame: the floor's arena ((floor - 1) // 10, round the order) against the block's number; another, and the
  mover nobody's, it is asked for. The cut stretch of the title: the first, as it was played.
- A decade's first floor: he wakes at the plaza's start (as at a retry), in the floor's white light.
- Its look: the fog -- dusk 6A2420 (the first, as it was), verdigris 223E2A, sodium 5E4C16, ash 4E4C48, bruise
  34203C. Mine; his to judge. The district's own light (a notch darker toward the core) was already the map's.
- Plazas 3 and 4 are not in it: their narrow streets need piece kinds the cart has no narrow form of (data memory). The
  crossroads and the two-street plaza corner have no plain form (the fog's stand-in when the store is full): the
  nearest kind's is used.
**Observed.** On the law (swarm/arenas/arena_pic.py, his tape 20261213-183951, the floor set to each decade's first): the
block reads back 0..4 with each fog; pictures each way (swarm/arenas/arena1.png). Crossed EQUAL on silicon.
**The types (build/dev/arena2.zol).** The park's rows (the lab's boxes: a wall to a body, a top to him; the palace kept
eight rows and one dummy box far out) are the block's too -- 572 words; each arena its own eight, their corners and two
colours (a top, a stone) in the CRAM. The window takes every row (PARK_NEAR 40 under ARENAS: the boxes are walls to a
body wherever he is). Mine to propose, his to judge, after ASCENSION 6.4:

| decade | plaza | the arena | its boxes |
|---|---|---|---|
| 1 | 0 | THE RING (dusk) | none: the dance floor, as it was |
| 2 | 1 | THE CLOISTER (verdigris) | eight pillars on a grid, 1.6 square, alternately 6.0 (kicked off) and 2.4 (a flip's perch) |
| 3 | 2 | THE NAVE (sodium) | a colonnade of six (5.0) up the sides; two raised aisles in the south (1.1, a tap) |
| 4 | 6 | THE PIT (ash) | four corner terraces (1.1); four posts (2.4) |
| 5 | 5 | THE ALTAR (bruise) | four obelisks (7.5) in the corners; the altar north (1.1) and its step (0.5); two braziers |

Asserted at the build: every box a body's reach (1.0) clear of each mark and his start, and 2.6 clear of every mouth.
**Observed.** His tape 20261213-025515 replayed on arena1 against ease2: every body, every frame the same until frame
10,841, the first floor 11 -- the first ten floors are the game as it was. Pictures: swarm/arenas/arena2.png.
**Not yet.** Not played. The lens ignores boxes (it asks the walls only) and can stand in a pillar; a body has no way
round a box but the wall's slide. Not measured: the frame with boxes in a fight.
**Measured (arena2 against arena1, his tape 20261213-025515, the run that reached floor 13: floors 11-13 are the
Cloister on arena2, the open second plaza on arena1).** The costliest frame 61,517 (arena1 57,572); floor 11's mean
37,620 (36,019). Bodies striding into a wall: 13.4% of their striding frames (13.9% without the boxes). Crossed EQUAL
(the boot's six frames: the first arena only). Staged: arena2.
**The courtyards (build/dev/court1.zol; the player, the same day: "i was thinking of different cour yards in the city
with obstacles like this but all still fitting a city theme").** The abstract boxes (cloister, nave, pit, altar) are
gone. A thing is still a park row -- its BOX stops a body and is stood on -- but its row's five words are its OWN cart
mesh, built from boxes (games' Build): a car, a van, a dumpster, a container (one stacked two high), a jersey barrier,
pallets, a market stall under its awning, a tree in its planter, a lamp, a kiosk, a fountain. The city's lights for the
fogs. Mine to propose, his to judge:

| decade | plaza | the courtyard | its things |
|---|---|---|---|
| 1 | 0 | THE RING (dusk) | none, as it was |
| 2 | 1 | THE LOT (sodium 5A3A14) | four parked cars, a van, two barriers, a lamp |
| 3 | 2 | THE MARKET (neon 48183E) | four stalls, two stacks of pallets, a van, a tree |
| 4 | 6 | THE YARD (steel 283444) | three containers (one stacked, 5.2), three barriers, pallets, a dumpster |
| 5 | 5 | THE SQUARE (fluorescent 1C3626) | a fountain behind his start, four trees, two lamps, a kiosk |

Their vertices: 174, 214, 132, 180 a courtyard (the frame's store: 2,048 with his body, theirs and the town's). A drawn
thing counts its own faces toward the far bodies' choice (+4 words). Crossed EQUAL (the boot). Staged: court1. The
frame with them in a fight: measuring.
**Measured (court1, his tape 20261213-025515; floors 11-13 are THE LOT).** The costliest frame 59,689 (arena1, the
open second plaza: 57,572; arena2's pillars: 61,517); the mean on floors 11 and up 36,905 (32,972). Bodies striding
into a wall 13.1% of their striding there (11.2%). No frame over 62,000. Pushed to the card 2026-12-13 (tape
20261213-210503 kept beside it).

## THE CITY RUN (2026-12-13; TND_CITY=1 over TND_ARENAS=1; build/dev/city1.zol)
**Said.** "build me the city. the point is just to get to the other end by fighting a random set of enemies at each
courtyard before proceeding."
**Built.** The run is the city's seven districts' plazas in the route's order (district 0, the start's, to 6), a
courtyard a floor:
- A courtyard's fight: the Tyrant and a random set beside him -- three to six asked (the frame's hash), each of the
  six places taken three times in four (the frame's hash and its slot): 4-6 standing in the test. Not the judge's floor.
- Its end waits: the floor does not turn until he is CITY_EXIT (27) out from the plaza's middle down any street (the
  fog over it). Then he comes in out of black (D1's fade) by the street the city's shortest way from the last plaza
  enters this one, facing in; nobody is left from the last. The way in is kept in the last courtyard's map (words 2-4;
  the move that brings the next lands after the frame that reads it).
- Out of the seventh: dark, and the judgment (the death's count set to its end: no crimson). FLOOR is courtyards.
- The courtyards: 0 THE RING, 1 THE LOT, 2 THE MARKET, 3 THE DOCK (bins, a van, pallets, a container, a booth; rust
  3C2818), 4 THE STOP (a kiosk, a booth, lamps, two parked, two trees; night blue 22304A), 5 THE SQUARE, 6 THE YARD.
- The gates are open in its maps (its courtyards are left by the black, not by a gate), and the retry does not shut
  them: the street into the fourth was the district's gate, a wall 1.6 in from where he came.
- Plaza 4 has six narrow mouths and slots for five: one is open (a body can come half into it).
**Observed (swarm/arenas/city_test.py, the law; his tape to a fight, then each courtyard put down by hand and he set
29 down a street):** each floor waits while he is in the plaza; out, the floor turns, the block is the next, he
stands at its way in facing it, and Up 150 frames walks him 9.7 into the plaza in every one; after the seventh the
judgment (FLOOR 7). Pictures: swarm/arenas/city1.png. Crossed EQUAL (the boot). Program 31,652 (the gates' retry code
gone). Staged: city1.
**Not yet.** Played; the title still reads THE FORGE (this cart's Forge IS the city run; the ladder's THE CITY is shut);
nothing on the glass says the courtyard is done or which way is on (any street is).

## THE CITY ON THE LADDER; ITS GEOMETRY; ITS MAP (2026-12-13; build/dev/city4.zol)
**Said.** Of city1: "dude what the fuck. that was the bomb.." Then: "geometry needs fixing. make seemless? and some
navigational tool in pause menu"; asked: "keep the blackout but make it seem almost subliminal"; seen: invisible walls,
holes / missing pieces, obstacles look wrong; the tool: the city map. And: "ah but the forge needed to stay, this was in
the city tab on the start menue."
**Built.**
- THE CITY opens on the ladder (hud_plates MAIN_SHUT); A on it begins the city run at once. THE FORGE is as it was --
  its floors, its five arenas a decade. One cart, two sets of blocks: the Forge's (numbered 0-4, their gates as the
  palace had them) and the city's (8-14, every gate open, each with the next one's way in). The mode is a word at the
  display list's top (city_on): THE CITY sets it, any other line clears it; no film's image lays it, so the title's
  film after a city run replays in the city.
- THE GEOMETRY. Turned under the first plaza's node (7, 13) -- three rows from the grid's edge -- every other plaza had
  3-5 open sides cut by the edge or met by an unrelated row (swarm/arenas/edges.py): the streets straight before his
  start ran a block into a wall with nothing drawn past it. Every plaza is now turned under the grid's middle (7, 7):
  none is cut. (The first plaza's tables are the same either way.) The retry no longer shuts the palace's gates by
  node: in a turned map those nodes are others.
- THE CUT: three frames whole black and six clearing (D1's fade at 10), no white light -- the next courtyard's tables
  are read two frames after the floor turns, inside the black.
- THE THINGS: their faces had been stored at full light while the town's are at the light at rest; now a top whole and
  a side at 20 of 32 (mine; the player's "look wrong" was not said further).
- THE MAP (the pause, the city's mode): the real city, a node 8 pixels -- its streets, the courtyards in their light,
  the city's shortest way from each to the next -- on the COMBO number's plate (the pause has four), at (8, 150); him a
  red dot (his courtyard's middle and half a pixel a unit of his place in it) and the next courtyard a bone square
  blinking a 16th of a second; the compositor's two entries (the pause's page lays none). The map is a plate laid
  after the tutorial's, so in the tutorial's far region (_far).
**Observed (the law).** walkmap.py draws each courtyard's ground from the block by the arena's own test: the plazas,
the narrow streets (1.6 a side), the mouths, the things -- no square without its street. city_test.py: each of the
seven waits in the plaza, turns out a street, and the next is walked into (9.7 in 150 frames of Up); the judgment
after the seventh. menu_test.py from a cold boot: THE CITY -> city_on 1, block 8; THE FORGE / ENTER -> city_on 0,
block 0. pause_map.py: the map, his dot in courtyard 1 and offset in courtyard 4; the blink 16 on 16 off. Crossed
EQUAL (the boot). Program 31,746; the pause's 8,690. Staged: city4.
**Not yet.** Played. Nothing tells him a courtyard is cleared but the map; the judgment's head still reads THE FORGE.

## THE CITY, SEAMLESS (2026-12-14; TND_CITYSEAM=1; build/dev/city8.zol)
**Said.** "the city needs to be fixed, I should be able to traverse it with the map and go through all the alleys, right
now its not seemless and things jump to random places or roads arent as the map suggests. look into the building blocks
and how the new courtyard arenas work". Asked: courtyards "Open fights"; streets between "Empty for now".
**Found.** The city run was seven windows: each courtyard's block held its plaza and the streets two nodes out, and ANY
street 27 out cut to black and to the next courtyard's way in. The ways between courtyards are 3, 10, 9, 3, 11 and 9
nodes (city.py, seed 666142): most of each was never walked, and the street he left by did not matter.
**Built.** One city, still turned (every rule about the origin holds):
- THE BLOCK IS THE NEAREST PLAZA'S whose turned map holds his node a node in from its edge (the city's corner (0, 0) is in
  no nearest plaza's at all); when another is nearer, the TURN: before the HUD's moves (which take the mover every
  frame) everything with a place in the world is moved by the way between the two plazas -- him, where he stood and
  before, the lens's eased place and its last look at him, the blow's eased place, his landing and the wall he met, the
  arc, an execution's and a stomp's place -- and the new block comes in by two moves around the run's cells. Not the
  lens's registers (the frame's picture is still theirs: moving them painted a frame from inside a wall). The fog is not
  moved in: it comes to the plaza's a step a channel a frame.
- WHAT IS DRAWN: twelve rows about him -- the 4 x 4 nodes round the corner he is nearest, less their corners -- made from
  the map when that corner changes, each its kind's piece (an alley's where the cart has one: dead end, corner, straight,
  tee; the crossroads and the plazas wide). The town's last eight rows are the kinds' table, the plazas' places and fogs,
  and the run's cells (the fight on, the courtyards cleared, the corner, the turn asked).
- HIS BOUND (and the lens's) is the map: the city's own test on every node, an alley's width on an alley's piece. A
  body's is its courtyard's squares, as it was.
- THE FIGHTS: a courtyard's begins when he stands in its plaza (12 of its middle) and it is not cleared; its Tyrant gone,
  it is cleared; one he walks away from is not his (the floor given back, nobody left, no piece or stain). The far end's
  cleared: the judgment.
**Observed (the law; swarm/cityseam/walk.py, steering him down the city's own shortest ways, Up held).** All six ways,
courtyard 0 to the far end, 13,688 frames: never stopped. Eight turns; his node in the city the same either side of
each. The mean change of the picture frame to frame across each turn as on the frames about it (where it is larger the
walk was turning a corner at that frame: turns fall at a node's middle, as the walk's corners do). The far end's plaza
began its fight (six standing, floor 2); walked away, at the turn back: floor 1, nobody standing, not cleared. The
ladder: THE CITY block 8, THE FORGE block 0. Program 32,454 words (314 left).
**Not yet.** Played. The fight's frames with the rows made (about a thousand instructions on the frame his corner
changes) not measured on a fight. The pause map's "next" is still the run's order. The things of a plaza are only its
block's: a plaza's things come in at the turn (midway, in fog on the ways seen).
**His first walk (tape 20261214-153117, city8).** He left the first courtyard with its fight on; at the turn to the
second the floor given back was 1 -> 0, and floor 0 is the run's start: the next frame the floor turned there -- the white
light, and a fight laid in the next plaza while he was in the street. The pause's map put his dot by the floor's
courtyard, not the block he was in.
**Said.** "something went wrong when traversing, also can we make it so its seemeless no white falsh and it just feels like
one continuous city? staring at the furthest point and the goal is to reach the furthest point".
**Built (build/dev/city9.zol).** The run is the city's longest way: he wakes at the city's start (the dead end (6, 15)),
facing out, nobody in the street (the title's bodies stood across it); the run is over, the judgment, when he stands in
the node farthest from it by the streets, (4, 4), 69 nodes on. The floor turns only in a courtyard not cleared -- at the
run's first too -- with no white light. A fight walked away from gives its floor back and nothing else. The map: the
way, faint; the start marked; him by the block he is in; the goal blinking.
**Observed (the law; swarm/cityseam/walk_long.py, start to goal along the way, Up held).** 16,370 frames, never stopped;
the first courtyard's fight began as he stood in it (light 0 the whole run); eleven turns; at (4, 4) the judgment's
count began. Program 32,495 words.
**His run (tape 20261214-164305, city9, 7 m 22 s: the start to the goal, every courtyard's fight begun and walked away
from, three minutes in the pause's map).** Said: "there are many places wherre the walls are missing rendering but the
collision works, also all the custom obstacles per couryard are absent, and when I reach the end the city starts back at
a random arena".
**Found and mended (build/dev/city10.zol).**
- THE MISSING WALLS: the palace builds as layer 13 underneath, and that layer carries every piece kind no node within
  three streets of the first plaza uses as NOTHING (one vertex, no face) -- the crossroads (1111, 7 nodes) and the plaza's
  two-street corner (1122, 12). The city's own test stood him off their walls; nothing was drawn. It was so in the
  courtyards too (city1-city8: "invisible walls, holes"). Built now as cart meshes (the town's faces 514 -> 724), their
  plain forms the nearest kind's; their descriptors where nothing's five words stood.
- THE THINGS: the block came in by two moves, and the music's frame takes the second mover every frame -- so the block's
  second part, the courtyard's things, never came: every courtyard had the first plaza's rows (a box far out). Now the
  block is one move (all but its fog), and the run's four cells are in the display list's tail, not in the block.
- THE RETRY (A on the judgment, the pause's RETRY) stood him at the block's own start, in whatever block he was in. In the
  city it asks the first block again: the city's start, the run's cells new, nobody standing.
**Observed (the law).** Courtyard 1 (THE LOT) walked into: its eight things in the block and on the list. The judgment
in courtyard 1's block, A: block 0, at (6, 15), floor 0, nobody standing. His tape on city10: the courtyards with their
things. Program 32,478 words.
**Said (of city10).** "i think a while back we made the roads more narrow, can we make them not narrow again?"
**Built (build/dev/city11.zol; CZ_WIDE, TND_CITYNARROW=1 undoes it).** The city's streets are the town's again: every
street its town piece (9.4 wall to wall), his width and the bodies' the town's, no narrow mouths at the plazas. The
Forge's alleys (A2) as they were. **Observed (the law, swarm/cityseam/width.py):** turned across the start's street and
walked: city10 stopped 1.55 either side of its line, city11 4.07 and 3.85. Program 32,482 words.

## THE CITY: ITS OWN PAGE, ITS LOOK, ITS PATROLS (2026-12-14; build/dev/city12.zol)
**Said.** "can you spruce up the city, make it feel like a real city, and also allow enemies to wander the streets". Asked:
"District looks, Taller, varied blocks, Lights and air, you can change the objects aready there, this is a futureistic
space city in the TND lore. look at the lore as much as you can"; "Patrols"; "Yes, page it"; then "Yes, tutorial to card".
**Room.** The game's program had 286 words, data memory none, the CRAM 449 words. TUTPACK: the tutorial's 37 scripts
(6,041 words) sat in 128 slots of 512 -- packed at 286 words a script, 10,582 words, the same words read the same frame
(2,689 frames of the tutorial on both carts: the word read and his place the same every frame). So the card was not
needed for it: the CRAM had 55,403 words. CITYPAGE: the game's program is cut twice from one body -- forge.reach() given a
page's known cells (consts) -- the Forge's page (city_page 0) and the city's (city on, no title film, no menu, no
Crucible, no record played): 32,724 and 30,691 words. The Forge's page pages the city's in at the top of the first frame of
a city run; the city's pages the Forge's back the frame the title's film is on or the city off (its cells read by loadi,
which the cut cannot know); the pause goes home to the page it came from. Code for the city alone is behind city_page.
**Look (CITYLOOK).** The lore's: neon Gothic, distinct chromatic identities. The city's pieces are the town's, again, in a
palette that takes light -- blackened stone and obsidian, bone at the curb, every sign, lit window and lamp white (the
neon); each node drawn in its district's light (an object's tint): crimson, magenta, ultraviolet, cyan, acid green,
bone, electric blue, its air the same darker. Their descriptors ride in the city's blocks where the alleys' mouths were.
Half the nodes (by the node's own map word) rise a storey: the town's plain fronts again, nine up.
**Patrols (PATROL).** On the city's page, no courtyard's fight on, nobody standing, fifteen seconds since the last, he in
a street: three bodies stood at the node two off along the streets (the way he faces first, round, not back), one behind
another, facing him, awake. A body's bound on the city's page is the city's; the turn moves the streets' bodies with
him (a courtyard's fight walked from: its bodies gone).
**Observed (the law).** The Forge: his tape 20261213-025515, 8,000 frames to floor 6, him and every body the same on city11
and city12 every frame. The pages: a city run on the city's page; the pause and back to it; QUIT to the Forge's and the
title. A patrol at the start: three stood two nodes off; two came 21 units to 3 in six seconds; one in his street with him.
**Not yet.** Played. The frame's cost with the storeys and the tints not measured; the cyan, green, bone and blue
districts not pictured; a city floor is no title film (the Forge's page has not the city's new code).
**His run on city12 (tape 20261214-192750, 10 m 57 s).** Said: "game froze on me". **Found (the law):** at its last frame
the machine trapped -- a loadi 19,357 words below the memory, in SOLID's part-the-bodies routine: two of a patrol's bodies,
left far behind in the streets ~150 units apart, and the square of their way wrapped negative, so "inside" and its table
read below zero. (Nothing in a courtyard is that far apart.) **Mended (build/dev/city13.zol):** the shove and SOLID's
routine leave two bodies apart on either axis before the square (the same answer wherever the square did not wrap); and
with no courtyard's fight on, a body more than three nodes off goes into the fog -- none is left where the streets lose it
(and the streets send again, since nobody standing is what lets them). **Observed:** his whole tape on city13, 39,446
frames, no trap; the Forge's tape 20261213-025515, 8,000 frames, the same on city11 and city13. The Forge's page 32,752.

## THE TITLE WALKS THE CITY; THE CITY'S BEST ON THE TITLE (2026-12-14; build/dev/city14.zol)
**Said.** "make the default film at start be the camera walk through of the city and make the city give replay of the
highest rank moment like in the forg". Asked: the city's replay "On the title"; the walk "Until something is recorded".
**Built (CITYDRIFT).** The title is the city's page's: its cut is now the city on, no Crucible, no menu's page open
(32,310 words; the Forge's 32,106) -- so the title, its films and its menu run there, and a city floor taken as the run's
best is played on the title by the city's own code. The mode at power-on is the city. A menu line other than THE CITY,
on the city's page: the mode off, the last frame's pad forgotten, the frame over -- the Forge's page takes the choice
(the press fresh). With no record to show, the title's own stretch is silenced (no pad, no next run, no end, no floors,
no light, nobody) and he is the lens's dolly, not drawn: he walks the street's middle at 0.07 a frame and at each node's
middle the frame's hash picks on (straight one time in two, else a side first; back only at a dead end). The title's
blank (TITLEBLANK's black) is not the city's page's. The Forge's page no longer carries the city's builder or its turn.
**Observed (the law).** From power-on: the city's page, the walker through the start's streets to the first plaza,
the title over it (pictures: swarm/cityseam/drift.png); THE CITY from the title: a run at the start; THE FORGE: the
Forge's own menu, then ENTER: a run, floor 1, block 0; the pause and back on the city's page; QUIT: the city's title.
His Forge tape 20261213-025515 on city14 reaches floor 6 at 8,000 frames as on city11 (frame for frame it cannot be
the same: the title before it is the city's now).
**Not yet.** A city floor played on the title is not seen on the law (it needs a floor kept by a real fight). Backing
out of the Forge's menu leaves the title the Forge's (black) until THE CITY is chosen.
