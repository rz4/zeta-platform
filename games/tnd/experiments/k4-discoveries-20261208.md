# K4: an offline search for interactions nobody authored (2026-12-08)

TND-INCARNATION section 6 (K4, "Composition instead of a larger move list"). Desktop only. **No game change**:
nothing in `gen_tnd.py`, the build scripts, the tests or the tapes was touched, and no cart was rebuilt. Everything
below is a **candidate for the player to try**. None of it is part of the game unless he says so.

- Cart searched: `build/dev/kinetic-night.zol`, sha256 `958ea248e9901d81...` (a copy in scratch). Kinetic switches on:
  RUNCARRY, WALKBLOW, DRIVE K=2 CAP=1, KICKDIR, BEATSTEP=0 + STEPRATE=5, RECOVER, TYRANT, RUNBOX, SEAM_IN, KICKSEND,
  PUSHIN, with the body at `build/him/body-k`.
- Control cart for "does it need a kinetic switch": the card's cart `build/layer15-retina/tnd-time.zol`, sha256
  `b633d95c590a7cd3...` (every switch off). It also has the card's body, not body-k, so a difference between the two
  carts could come from a switch **or** from the body.
- Instruments (new, `games/tnd/measure/`): `k4_lab.py` (start states, the control vocabulary, one trial, events and
  features), `k4_search.py` (seeded enumeration plus a mutation pass), `k4_rank.py` (novelty x rarity, deduplicated
  by outcome, sorted into the six families), `k4_shrink.py` (cuts a candidate down to the fewest presses that still
  produce it), `k4_repro.py` (replays each candidate from perturbed starts).

## Method

**Start states** (`k4_lab.SCEN`). The palace's own game, the bodies stood with the yard's `_stand`, his place poked,
a prelude of pads played, then pickled. Every trial is an `os.fork` of that state. The machine is deterministic,
and a fork replayed twice gives the same frames.

| scenario | what it is |
|---|---|
| `run_at` | running north at a horde body 9 units ahead (about 3.5 off it when the trial begins) |
| `wall` | standing in the tank 2 units from the north wall, a horde body between him and it |
| `air` | in the run, just jumped (the pogo test's own prelude), a body ahead of where he lands |
| `reel` | a body a pace before him, just struck by a boxer's Y stepping in |
| `tyrant` | the Tyrant **fighting**, 1.8 before him, nobody else |
| `lined` | two horde bodies on his line, 1.2 and 2.5 before him |

Bodies are put at 9 health (the Tyrant keeps his own). The others stand far off the board. Except in `tyrant`, they
stand (`crucible_stand` = 1). His health is set back to 140 every frame, and each blow he takes is counted.

**Vocabulary** (the player's, frozen; read from `gen_tnd.py` P18 onward and the existing fixtures): stance T (tank),
B (boxer, L held), R (run: L tapped 6, let go 4, then held), G (targeting, R alone), RG (the run with R too). Pad:
none, Up, Down, Left, Right, Up+Left, Up+Right. Button: none, A, X, Y, B. A segment holds the shoulder and the pad
throughout and presses the button **4, 6, 10, 16 or 30 frames, let go 4, 8 or 14**, 1, 3 or 6 times. Each sequence
has 3 to 6 segments and at most 170 frames, followed by 40 frames with the shoulder kept. Every press lasts 4 frames
or more and every release 4 or more; the most common press is 10.

**Search.** Trial i of scenario s is `numpy.random.default_rng([20261208, s, i])`. Pass 1 ran 1,000 trials per
scenario (6,000). Pass 2 made 300 per scenario as one-change mutations of the 25 best outcomes (1,800). Total:
**7,800 trials, about 1 h 40 min with 11 forks**. Each trial is scored on physical events, not damage: relays (a
low point he springs 0.3 or more back up from), frames aloft, body into body (`yard_bowled`), wall into body
(`kin_fly_walled`), recontact (a body struck again after it moved 2 units or more since its last contact), chain
length, momentum kept through 3 or more stance/action changes, and ground covered in slowed time while a body moves.
Blows taken count against a trial. The rank is that score times how rare the outcome was in its scenario, with only
the best trial of each outcome kept. The top 4-5 of each family, plus 6 picked for variety, were shrunk and then
replayed from **11 starts**: the original; the prelude 3 or 1 frame shorter or longer; the bodies moved a quarter of
a unit east, west, north or south; and two mixed (+2 frames with +0.15/-0.15, and -2 frames with -0.15/+0.15). A
perturbed run counts only if it reaches every key feature (half the original's count, at least 1).

**An error in my own instrument, found and fixed before these numbers.** Pass 1 counted a wall striking a body that
was already **gone** (state 0) as a contact. That is the anomaly at the end of this report. Four candidates that
first replayed 3-9 of 11 dropped to **0 of 11** once those were excluded (`air-914`, `air-m210`, `air-m244`,
`wall-m63`). All reproducibility figures below exclude them.

## The positive control: the pogo (observed)

- The search found it without being told: the `air` scenario, trial `air-717`, shrunk to **in the run, hold Left,
  mash X six times (each 6 frames down, 8 up)**. It made 6 springs, 85 frames aloft without a frame on the floor,
  and the whole sequence in the air. Replayed: **11 of 11** perturbed starts on the kinetic cart and **11 of 11** on
  the card cart. The search turned up 50 such air trials, with 100 or more frames aloft and X mashed.
- The test's own pads, X held 6 and let go 5 (`pogo-canon`): **11 of 11** on both carts, 203 of 203 frames aloft,
  17 springs. X at half that pace, 12/12 (`pogo-slow12`): **0 of 11** on both carts; he is down by frame 24. This is
  the line `test_the_pogo_holds_at_his_pace_and_not_slower` draws. The search's instrument agrees with the test.
- A variant that is probably already in his play: the same mash with **R held in the run** (`air-m242`, "L+R held,
  Up, mash X six times, 6 down / 8 up"). Observed: `slow_on` is set on every frame, yet the springs keep coming
  (5 springs, 116 frames aloft) and he covers 0.164 a frame against 0.176 without R. 11 of 11 on both carts.
  Supposed: R's slowed time holds the world back and not his spring, which would make it a time-composition pogo.
  I did not measure the world's clock here. P111 lists "its gun" among his pogo's ways, so he has likely done this.

## Finalists

Each finalist gives the start state, the inputs as he would do them, what was observed (frames, events), what I
suppose the mechanism is, its reproducibility, and whether it needs a kinetic switch. Frame numbers count from the
first press.

### 1. Point-blank billiards: a round sends the near body into the far one, and the next round catches it as it slides past (counter-trajectory)

- **Start**: two bodies on his line, 1.2 and 2.5 before him, in the tank.
- **Inputs**: tank, no direction. **Tap B three times: 4 frames down, 14 up.**
- **Observed** (`lined-m1`, kinetic cart): the first round strikes the near body at frame 7 (3 off) and it slides
  away at about 0.17 a frame. At frame 11 it meets the far body (`yard_bowled`), and the far body is down. The second
  round strikes the near body again at frame 26, by then past the far one. The third strikes it at frame 45, 3 units
  away. He never moves.
- **Supposed**: a point-blank round's knock (ASCENSION K3, "a body sent hard keeps its speed longer") is above P98's
  bowl speed, so the sent body bowls whatever is behind it (half its speed each). The gun's straight line keeps
  finding it as it slides. No rule joins round, bowl and follow-up; each is its own rule.
- **Reproducibility**: **11 of 11** kinetic, **11 of 11** card cart.
- **Kinetic switch**: none needed (identical events on the card cart).
- **Watch for**: whether it reads as the gun knocking the body back, which a plain round was not meant to do (P18:
  "it does not move him"; nothing says it does not move the body). Also whether two bodies in a line become a
  setup he looks for.

### 2. The gun pins a body to the wall (surface exchange)

- **Start**: tank, 2 units from the north wall, a body between (1.3 from him, about 2.7 from the wall).
- **Inputs**: **hold R (targeting) and tap B three times: 10 frames down, 14 up.**
- **Observed** (`wall-257`): the first round (frame 12) sends the body 2.5 units, onto the wall. The second
  (frame 37) strikes it and the wall slams it at frame 42 (world stopped 3 frames, `kin_fly_walled`). The third does
  the same at frames 61 and 64. He stands still throughout.
- **Supposed**: each round's small push into a body already on the wall is above the slam speed (P97: a quarter of a
  unit to go a frame), so every shot is two contacts: the round and the wall.
- **Reproducibility**: **10 of 11** on both carts. The failure: bodies moved a quarter of a unit north (closer to
  the wall), where the first round does not carry it into the slam window.
- **Kinetic switch**: none.
- **Watch for**: whether the wall should double a plain round (the K3 note says the wall hurts by how fast the body
  came; a pinned body arrives at almost no speed and is still slammed).

### 3. A slowed hook into the pair, then slides that plow both downed bodies together (counter-trajectory, momentum carried)

- **Start**: two bodies on his line, 1.2 and 2.5 before him, in the tank.
- **Inputs**: **tap L (6 frames), let go 4, then hold L and R**. With no direction, **hold Y 10 frames, let go 14**.
  Then **Up+Right, X 4 frames, let go 8**. Then **let go of R (L still held), hold Down, and press Y six times, 6
  down / 8 up**.
- **Observed** (`lined-m150`): the held Y lands in slowed time at frame 43, taking 8, and the near body goes down. At
  frame 63 it is bowled into the far body, and both are down. The slides then strike the near body (80) and the far
  one (91), bowl them together again (132) and strike both at once (152). The two downed bodies are carried along
  his line about 9 units. Chain: struck, bowled, struck, struck, bowled, struck, struck. No blows taken.
- **Supposed**: P83's slide "takes every body it meets" and W1's drag carries what it took. The second body is in
  the drag's path because the first contact put it there, so the slide keeps re-meeting both.
- **Reproducibility**: **11 of 11** on both carts.
- **Kinetic switch**: none.
- **Watch for**: the opening (the L+R held Y) is the shrink's choice, not necessarily the clearest way in. A plain
  Down+Y slide into the standing pair does not reproduce it: tried, "R,U,Y" and "R,-,Y" mashes give one bowl or none.

### 4. Slide in, hop, and land on the body the slide sent (aerial relay / arrest and release)

- **Start**: running north at a body about 4 units ahead.
- **Inputs**: in the run, **hold Down, Y 6 frames, let go 4** (the slide). Then **no direction, mash A six times
  (6 down, 4 up)**. Then **hold Left, X 10 frames, let go 4**.
- **Observed** (`run_at-916`): the slide strikes the body at frame 13 (down) and drags it on. He leaves the slide in
  the air (up to 2.5 high) while the body slides on ahead. He comes down on it at frame 72, 5 units on, and strikes
  it again; the next frames are a small spring (2 relays, 91 frames in one flight).
- **Supposed**: the slide's drag and his jump carry the same forward speed. Mashed A gives a jump out of the slide
  (the slide's own exit), and the landing, a dive or stomp, finds the body under him. It is a pogo-like relay
  started by a slide instead of a jump.
- **Reproducibility**: **9 of 11** on both carts. It fails with the prelude 3 frames longer, and with +2 frames
  plus +0.15/-0.15: the timing of the jump against the body's slide matters.
- **Kinetic switch**: none.
- **Watch for**: whether "chase what you sent" reads; the window is real but narrower than the pogo's.

### 5. Slides carry the Anchor across the room into the wall (surface exchange; reads against the Tyrant's phase)

- **Start**: the Tyrant fighting, 1.8 before him (phase 1, ANCHOR: "cannot be pushed").
- **Inputs**: **tap L (6 frames), let go 4, then hold L**, **Up, A 4 frames, let go 4** (he does not leave the floor;
  the shrink could not drop it without losing the outcome, so it is timing), then **Up, Y three times, 10 down / 14
  up**.
- **Observed** (`tyrant-460`, kinetic cart): `tyrant_phase` is 1 on every frame. The first slide strikes him at
  frame 18, and the slides carry him from v = 0.2 to the north wall at 12.1, **twelve units**. The wall slams him at
  frame 118 and the slide strikes him again at 126. No blow taken.
- **Supposed**: the Anchor's resistance applies to blows' sends (TYRANT, K6) and not to W1's slide drag, which moves
  whatever the slide carries.
- **Reproducibility**: **11 of 11** kinetic. Card cart 9 of 11, but there the Tyrant is not phased, so it is only a
  big body carried.
- **Kinetic switch**: the carry needs none. **That it is the Anchor being carried needs TYRANT.** A variant with
  Up+Left A mashed after it (`tyrant-m66`: struck, wall, struck, wall, struck) is 11 of 11 kinetic and **0 of 11**
  on the card cart.
- **Watch for**: this is the known wall grind (K4 "make it a real move"), started from the middle of the room. What
  is new is that it defeats the Anchor's one property. That is a question about the Tyrant, not a discovery to
  reward. Is it a way through the ANCHOR he would accept, or a hole?

### 6. The wall anvil: haymaker to the wall, walk up, and each jab is a wall slam (surface exchange; needs a kinetic switch)

- **Start**: tank, 2 units from the north wall, a body between.
- **Inputs**: tank, **hold Up, Y three times, 16 down / 8 up** (the first throws; held 16 the button also slows
  time), then **Up, X 16 frames, let go 4**, then **hold R: X 4 frames, let go 4**, and **R with Right, X 4 frames,
  let go 8**.
- **Observed** (`wall-584`): the first Y (frame 11) sends the body from 9.3 to 11.7, against the wall. He walks up
  behind it. The targeting jab at frame 96 strikes it, the wall slams it at frame 106, and the next jab strikes it at
  111. On the card cart the same pads give the jabs and **no wall slam**.
- **Supposed**: the slam needs the pinned body pushed above the slam speed. A jab never was ("a hook from under a
  unit, never a jab", P97). On the kinetic cart something gives the jab's push more, probably WALKBLOW (a blow from
  a walk is a step into it) and RECOVER (the pad held carries him on). Indicative only: on the older single-switch
  carts in `build/dev`, `walkblow.zol` and `recover-only.zol` give one slam and `recover.zol` two; `drive.zol` and
  `runcarry.zol` give none. Those carts are earlier builds with another body.
- **Reproducibility**: **11 of 11** kinetic, **0 of 11** card cart.
- **Kinetic switch**: yes; supposed WALKBLOW (with RECOVER).
- **Watch for**: a jab doubling on a wall is exactly what P97 ruled out. If he likes it, it is a consequence of
  WALKBLOW to record in that experiment. If not, it is a side effect to fix there.

## An anomaly the search found (observed; a defect, not a discovery)

**A wall keeps "slamming" a body that is gone.** In the run, a slide that drives a body into the wall and finishes
it there leaves the body in state 0 (gone), but `kin_fly_walled` keeps firing on it. Each time, the world stops 7
frames: the stop ran on 52 of the last 60 frames. He sits in the slide pose and rises slowly, 0.13 to 0.5 off the
floor. It goes on **for as long as L is held**: a slam every 24 frames up to frame 375, the end of the trial. Let
go of L and it stops. Reproduce in the `air` scenario: in the run, "Down, Y 6 / let go 4; Up+Left, Y 10 / let go
14; no direction, A three times 4 / 8; Up+Right, Y three times 10 / 4; Up+Left, X 30 / let go 8", then keep L held.
**The same on the card cart**, so it is not from a kinetic switch: it is in the palace as he plays it. It showed up
in **45 of 275** replay trials on each cart. Supposed: the grind's slam path (the K4 wall grind's
`kin_fly_walled` / slam routine) does not check the body's state before striking it. Nothing was changed. It
belongs with whoever next touches the grind.

## What the search did not find

- No juggle, meaning a body struck while off the floor, in 7,800 trials. Bodies rarely left the floor.
- In `tyrant`, a blow was taken in 367 of 1,300 trials, so the Tyrant punishes random play. Only `tyrant-460/m66`
  survived ranking.
- My "out of the run into the boxer" transition (L let go 4 frames, then L) never made a boxer while he was in the
  air. The stance stayed the run. On the ground it is RUNBOX's own fixture. In the air, it is not a way in.
- Body-into-body contacts came only from `lined` (598 of 1,300 trials); every other scenario had one body.

## Limits

- The start states are synthetic: bodies placed and put at 9 health, nobody fighting except the Tyrant. Every
  result is "in this state", and each finalist's start is stated above.
- The vocabulary is what the generator and fixtures show. I did not test Select, Start, or the menu, and did not
  try L+R as anything but "the run with R".
- "Needs a kinetic switch" was judged against the card cart, whose body also differs. The per-switch reading in
  finalist 6 comes from older carts and is supposed.
- Novelty is my scoring. The player decides whether any of these is fun, readable or worth keeping. **Observed**
  here means counts and frames in the simulator. Nothing was played on the Pocket.

## Reproduce

```
PYTHONPATH=. python3 games/tnd/measure/k4_lab.py build/dev/kinetic-night.zol lined "T,-,B,4,14,3"
PYTHONPATH=. python3 games/tnd/measure/k4_search.py CART OUT --n 1000 -j 11            # pass 1
PYTHONPATH=. python3 games/tnd/measure/k4_search.py CART OUT --mutate OUT/search.jsonl --top 25 --n 300 -j 11
PYTHONPATH=. python3 games/tnd/measure/k4_rank.py OUT --per 5 --write CANDS.json
PYTHONPATH=. python3 games/tnd/measure/k4_shrink.py CART CANDS.json SHRUNK.json -j 11
PYTHONPATH=. python3 games/tnd/measure/k4_repro.py CART SHRUNK.json OUT.jsonl -j 11
```

Sequence notation: `stance,pad,button,held,let-go,times` per segment (`k4_lab` docstring). The finalists' strings:
pogo `air "R,L,X,6,8,6"`; 1 `lined "T,-,B,4,14,3"`; 2 `wall "G,-,B,10,14,3"`; 3 `lined "RG,-,Y,10,14,1
RG,UR,X,4,8,1 R,D,Y,6,8,6"`; 4 `run_at "R,D,Y,6,4,1 R,-,A,6,4,6 R,L,X,10,4,1"`; 5 `tyrant "R,U,A,4,4,1
R,U,Y,10,14,3"`; 6 `wall "T,U,Y,16,8,3 T,U,X,16,4,1 G,-,X,4,4,1 G,R,X,4,8,1"`.
