# TND -- BODIES, POSES, KITS AND TRANSFORMATIONS (research, 2026-12-12)

**Said** (the player, 2026-12-12, as he went to play `grown2s`): "while i play do some research on building better
meshes and poses. I think we want the demons to to have transformations and different kits than the player."
Earlier the same day: "can you improve the enemy designs?", "less ploygonal??", "the game still needs to be
hyperviolent". And 2026-12-11 (kinds.py's head): "this way we dont have to just have the enemies we have now built
around reusing the players mesh poses and kit".

Nothing here is in a cart. OBSERVED is what I ran or read today; SUPPOSED is mine; the choices at the end are his.

---

## 1. What an enemy is made of today (READ)

- **A body file**: `build/tiers/{clips,react,falls}_<name>.npz` -- one face list, and for every clip every frame's
  vertices and face colours. The three sizes (190, 300, 440) are HIS body decimated and baked through HIS clips by the
  archive's baker. Every enemy move is one of his moves by name: reach and worth are looked up by his move's name
  (`yard_reach2`, `yard_worth`, over `PMN`).
- **A kit** is a list of his clips (`kinds.py`): the pawn 3, the common 5, the elite 9, the double 10 -- then the same
  18 reaction and fall clips for every size (hurt, down, get-up, three falls, shot, stomp, jolt).
- **In the cart** a pose is two streams: vertices (1.5 words each) and one colour a face (half a word each). A clip
  plays a pose a frame (sixty a second); reactions already play a pose two frames.

## 2. The walls (OBSERVED today unless marked)

| wall | number | what it stops |
|---|---|---|
| vertices in one object | 256 (`spec.MESH_NV_MAX`); faces 512 | the elite is 243-255 vertices: at the cap. A body past it draws nothing (found on `thorn2` at 257) |
| pose store (CRAM) | 4,063,248 words; `grown2s` leaves 29,788 | every new clip, body or form |
| data memory | 0 words free; 7 above the mirror | any new table (a kind's own moves, a second object a body) |
| program | 2,423 words free of 32,768 | any new behaviour |
| the frame | seven-body fight 85.4% | more faces near him: about 1,600 would fill it |
| instructions | worst play frame seen 58,452 of 65,536 (his tape), 64,587 (a wander) | more thinking a body |

**Where the pose store goes** (computed from the body files: words a pose x poses):

| bank | words a pose | poses | words |
|---|---|---|---|
| his own body | 968 | 1,817 | 1,758,856 |
| J (near) | 552 | 489 | 270,000 |
| thorn (near) | 580 | 450 | 261,000 |
| sealed (near) | 389 | 331 | 129,000 |
| husk | 239 | 296 | 70,700 |
| J, thorn, sealed FAR (the pawn's mesh in their clips) | 241-251 | 489, 450, 331 | 312,000 |
| **the enemies together** | | | **1,043,000** |

Of an elite's 450 poses, 302 are its kit (the idle alone 60, the haymaker 56, the walk 32) and 148 are reactions
and falls. Of a pawn's 296, only 148 are its kit.

## 3. What I proved today (OBSERVED; `swarm/bodies/`, `swarm/demons/`)

1. **Any skinned body can be put through any existing pose without the archive's tools.** `swarm/demons/skin.py`:
   the 298's vertices are `clips_300`'s own, so each pose gives every joint's move by least squares, and a finer body
   follows by its weights. The 673-face body in every clip, falls included: `swarm/demons/skin.png`.
2. **New poses can be AUTHORED.** The charkit's skeleton is in the tree
   (`zeta/games/tear_not_demon/body/charkit/assets/boxer_skeleton.npz`: 70 nodes with parents and rest transforms, 67
   joints, inverse bind matrices, the 673-face skinned mesh), and `boxer_mesh.py` states the conventions. `swarm/bodies/
   rig.py` is forward kinematics and skinning in sixty lines: a pose is a table of bone -> degrees. It reproduces the
   T-pose and his guard exactly as the game shows them (`swarm/bodies/try1.png`).
3. **A demon's own move, authored in an afternoon.** A prowl (deep crouch, arms hanging), an overhead wind-up, a
   two-fisted slam, and the eased clip between them: `swarm/bodies/kit_780.png`, rows 1 and 2; the same on the 172-vertex
   body that fits one object: `swarm/bodies/kit_298.png`.
4. **A transformation is bone scale.** The same skeleton with the arms 1.38 long, the hands 1.5, the chest 1.18, the
   head 0.8, eased over seven poses while the stance goes from his guard to the prowl: a boxer becomes a long-armed thing
   on its knuckles (`kit_780.png`, row 3). No new mesh: the same faces, so only vertex streams are new.
5. **Far off, a row can be itself** (in `grown2s`, on the card).
6. **What did not work**: splitting edges and rounding them (`refine.py`: twice the faces, the outline hardly changed);
   lighting a face by its corners (`TND_SMOOTH`: slight).

## 4. What others do (READ on the web today; forum and trade sources, not primary)

- PS1-era bodies were often SEGMENTED -- rigid pieces a bone, no skin weights -- (Metal Gear Solid, Resident Evil), or
  vertex-animated with every vertex stored a frame (Crash Bandicoot, Quake); budgets quoted are a few hundred triangles
  a character. The Zeta's cart mesh is the second kind: every vertex, every pose. That is why poses cost store and
  why ANY shape change is free at run time.
- Stored-vertex animation is made cheaper three ways: fewer frames (hold or skip), keyframe reduction by error, and
  quantization. The Zeta cannot interpolate between two stored poses, so only the first applies: a pose two frames.
- Action-game enemy design: next to the player's kit, the enemies define the combat; no attack without a warning the
  player can read; the silhouette and the anticipation frames carry it; a small set of kinds that complement each
  other reads better than many. (This is already the game's rule: the tell.)
- Procedural animation from few keyed poses (Wolfire, GDC 2014): pose-to-pose with curves. That is what item 3 does.

## 5. What follows (SUPPOSED: mine)

**"Less polygonal" is not more triangles; it is better triangles and better poses.** The three sizes are a man
decimated until he broke into shards; 243 vertices spent on shards read worse than 243 spent on purpose. With the
skeleton in hand a demon body can be BUILT for its vertex budget: start from the 673-face skinned body, change its
proportions by bone scale (which keeps it smooth), then decimate ONCE to 250 vertices with its weights (the charkit's
venv has the simplifier `tiers.py` used), and pose it with `rig.py`. A body that is one object and reads at sixty
pixels by its outline.

**A kit of its own is a few short clips.** A demon needs a stance, a walk, two or three attacks with long readable
tells, and the reactions. Authored kits are SMALLER than his: a 20-pose stance loop for his 60-pose idle, attacks of
24 to 36 poses with the tell built into the clip.

**Three kinds of transformation, by what they cost:**

| kind | what | cost |
|---|---|---|
| within a move | a limb grows through the blow: the thorn's arm 1.5 long at the strike and back | nothing: it is in the clip's own poses |
| a passage | a short clip from one form to the other (8-12 poses) | 5,000-7,000 words |
| a second form | the changed body's own stance, walk, attacks and reactions | a bank: 100,000-250,000 words |

**Where the store for a second form would come from** (each a job of its own; none measured in a cart):

| lever | saves about | price |
|---|---|---|
| J and the thorn share one vertex stream (the same body; the thorns are vertices J's faces do not name) | 170,000 | their proportions must be the same |
| authored kits in place of his (shorter loops) | 30-40% of each kit | the clips must be made |
| far bodies a pose two frames | 150,000 | far bodies move at thirty a second |
| one colour stream for two poses on enemies | 140,000 | the baked light steps at thirty a second |
| reactions shared between a kind's forms where the change is small | per form | a form's hurt is its first form's |

**The engine work a new kit needs** (READ; not built): a kind's moves in its own table (reach, worth, tell) in place
of `PMN`'s lookup by his move's name -- `kinds.Move` already has the fields and nothing reads them. It needs data
memory, which has none: something must be freed first.

## 6. A proposal by the canon (mine; for his judgement)

His words: demons "express their functional condition"; "compressed, rigid, divided, corrupted or trapped within
repetition"; a Devil "accumulated pressure and restraint"; the game "hyperviolent".

| kind | condition | its own kit | its transformation |
|---|---|---|---|
| husk | trapped within repetition | a lurching walk; ONE overhead flail it throws again and again, faster each time it is not answered | none: it is what is left |
| sealed | compressed, rigid | no jab: a shoulder charge from the waiting ring, a two-fisted slam, and it is not turned by a hook | SEALED -> DEVIL when left a round: the chest swells, the head sinks, the arms lengthen (a passage, then a second form); broken, the tear |
| thorn | divided | the white side quick and short, the red side long: a whip of an arm that grows through the blow | as the pool rises (fewer standing) its thorns lengthen: within its moves, no second form |
| J | undetermined | Z's own, re-made (as now) | his body is not changed; his material is |

**An order of work that keeps every step playable:**
1. A demon body built for 250 vertices from the skeleton, and ONE authored kit on it (the sealed: charge, slam, its
   own stance) baked into a body file -- no engine change if its clips take his moves' names. Judge it on the Pocket.
2. A kind's own move table (frees the names); needs data memory found first.
3. The passage and the second form for the sealed (the Devil), paid for by the J/thorn shared stream.
4. The thorn's growing arm; the husk's repetition.

## 7. His to decide

- Whether demons may leave the human proportions (the long-armed form), or stay men.
- Whether far bodies and baked light may run at thirty a second to pay for forms.
- Which kind first.

## Sources read

- https://polycount.com/discussion/182247/how-did-artists-rig-animate-ps1-era-characters
- https://psxsplash.github.io/docs/2.2/components/skinned-meshes
- https://dev.epicgames.com/documentation/en-us/unreal-engine/vertex-animation-tool-in-unreal-engine
- https://www.riotgames.com/en/news/compressing-skeletal-animation-data
- https://www.gamedeveloper.com/design/enemy-design-in-death-of-a-wish
- https://gamedeveloper.com/design/enemy-attacks-and-telegraphing
- https://gamedeveloper.com/design/why-one-developer-says-fighting-game-devs-need-to-think-about-silhouettes
- https://www.gamedeveloper.com/design/crafting-the-visuals-of-i-20xx-i-for-maximum-comprehensibility
- https://gdcvault.com/play/1020583 (Wolfire, "An Indie Approach to Procedural Animation"; the talk itself not watched)

---

# BUILT (the same day)

**Said**, to section 7's three questions: "leave , they can turn into any form of quadraped, try to keep everything 60
FPS, do all everything"; and, as it was built: "you can also make them scaled up to be a bit larger."

**Built** (`swarm/bodies/`: `rig.py`, `demon.py`, `mesh_near.npz`, `mesh_far.npz`; cart `built2`):

| | body | its own kit (under his clips' names and lengths, the strike on his strike's frame) | size |
|---|---|---|---|
| the SEALED (common) | broad, short in the leg, the head sunk; a white shell, a red crack, dark hands | a forearm SHOVE (jab), a shoulder RAM (cross), a two-fisted SLAM with a long wind-up (special); a heavy stance and a stomping walk | 1.18 |
| the THORN (elite) | tall, thin, long in the neck and forearm; halved white and red, crossed below the waist; eight thorns | a STAB and a LANCE (jab, cross), two WHIPS (the hooks), a RAKE from the floor (uppercut), a POUNCE from all fours (special), a spring back onto its haunches (dodge): the arm GROWS through each blow, to 1.8 its length, and is a man's again | 1.12 |
| the HUSK (pawn) | a crawler: long thin arms, short legs, a skull too large hung low; in seven parts' shells for the cart to cut | it crawls; its one move, twice in a row: it REARS to a man's height and throws both arms down | 1.12 |
| J | his body, as it was | Z's own, re-made, as it was | 1 |

- A body is the archive's 673-face skinned body cut by the charkit venv's simplifier to 218 vertices and 320 faces
  (near) and 117 and 146 (far, and the pawn), its weights kept; a FORM is bone scales; the paint is by the bone a face
  hangs on; thorns are points hung on one bone. The poses are keyed tables of bone -> degrees with curves between, a
  pose a frame (sixty a second). Reactions and falls are his, carried onto the form by the joints' solved moves.
- `gen_tnd.py`: `TND_ROW_<ROW>` / `TND_FAR_<ROW>` name a row's body file; a built pawn says where its parts are
  (`V_ref`); a row larger than two units of reach has its own shift in its descriptor.

**Observed.** In the game, near and far: `swarm/bodies/built1_game.png`, `built2_near_top.png`. The kits, frame by
frame: `swarm/bodies/{sealed4,thorn4,husk4}.png`. The seven-body fight 84.0% of the frame, worst 84.3% (85.4 / 85.7
with the second growth); six fight frames bit-equal on build 121's simulated silicon. The pose store: 3,905,794 of
4,063,248 words at size 1 (157,000 free, where the second growth left 30,000).

**Not shown / not right yet.**
- Nothing of it played. Whether a blow LOOKS as if it lands when the cart says it lands: the strike is on his clip's
  frame but the reach is his move's, not the whip's.
- Reactions are a man's on a demon's body: the husk, struck, stands up to stagger.
- "Any form of quadruped": the husk crawls and the thorn drops to all fours inside a move, but no kind yet CHANGES
  FORM AND STAYS CHANGED. That is a second bank a form and a cell that says which: the store now has room for one.
- The larger bodies are hit where a man is hit (the head shot's height is not moved).

## The Devil is a second form (the same day; cart `built3`, STAGED)

`TND_FORM_<ROW>` / `TND_FORMFAR_<ROW>`: a row's kit a second time in another body file's poses, the same faces, in a
bank beside the first; a body left standing as a round ended (`devil_left`, TND_DEVIL) is drawn from it for the
poses of its kit and from the first for its reactions. 22 program words; 111,000 of the store (22,766 left).

The sealed's is `devil4` (`demon.py devil`): down on all fours, the arms grown to forelegs, the chest swollen, 1.25
a man; it GORES (the jab's place), SWIPES with a foreleg (the cross's), REARS and crashes down (the special's). Gold,
as before. The change is at the round's white light: no passage is drawn. The thorn and the husk, left, are gold and
no more: the store has room for one second form.

**Observed.** `swarm/bodies/built3_devil.png` (as grown; left a round). The seven-body fight 83.6%, worst 83.9%;
six frames with every body's count put to one bit-equal on build 121's simulated silicon; 13,000 frames of a tape's
pads on the law, no trap (`built2`: two sealed; `built3`: see the log). **Not shown:** a blow of the Devil's landing;
its reactions (the sealed's, upright, in the Devil's place); any of it played.

## The four faults (the same day; `TND_FIT=1`; cart `fit2`)

**Said**, of the four I listed (reach, reactions, hit zones, the rank's pace): "can you work on those four points next".

| fault | what was done | where |
|---|---|---|
| REACH: a blow landed at his move's reach, not the body's | a body's reach is its clips' measured against his (the furthest it is before itself in a move's clip, and 0.95 for the one struck, over his move's reach; the mean of its moves): the thorn 1.19, the sealed 1.03, the Devil, the husk and J 1.00 | `gen_tnd.py` FIT, at the blow's landing |
| HIT ZONES: head, body and legs at a man's heights | where his fist or his round met a body is judged on a man's scale by the body's stance height (the thorn 1.27 of a man's, J 1.10, the Devil 1.16, the husk 0.67), and the spots he aims at stand at the body's own heights | FIT, at the fist, the round, the aim |
| REACTIONS: a man's, carried onto the demon | the HUSK has its own, authored: struck, it is thrown about on its four limbs (eight clips); down, flat on its belly, sprawled or on its side (four); up from there (two); struck on the floor, it bucks (four). THE DEVIL DOES NOT FLINCH: struck, it is drawn in its stance ("Every injury is retained"); put down, it falls as the sealed it was. The sealed and the thorn keep a man's: they are upright | `swarm/bodies/demon.py` husk; `gen_tnd.py` `_form_off` |
| THE RANK'S PACE: not measured | `swarm/bodies/sss.py`: his tape's meter judged at the old thresholds and the new | below |

The data memory has not one word free, so the reach and the heights are written into the program where they are
asked (389 program words; the game 30,734 of 32,768). One cell above the mirror (6 left).

**Observed** (`swarm/bodies/husk_reacts.png`, `fit2_checks.log`, `fit2_struck*.log`). `fit2`: the seven-body fight
83.4% of the frame, worst 84.1%; six frames bit-equal on the simulated silicon; 13,000 frames of a tape's pads on the
law, no trap, the costliest frame 55,490 instructions (no body sealed in them). With every body sealed at each floor
(`devil_struck.py`, 15,000 and 16,000 frames): no trap, the costliest frame 56,578 of 65,536; sealed bodies struck in
sight 40 times; the sealed, as the Devil, ten times (`fit2_struck_devil.png`).
**Not shown.** That the Devil holds its stance when struck: in those stills it is hunched or on its four limbs in
some and upright in others, and a still cannot say whether upright is its own rearing or a man's reaction. A blow at
the new reach landing or missing; a head shot on the husk or the thorn. None played.

### The rank's pace, measured (`sss.py`, `meter_20261211-224455.npz`; his tape of flip7, 70,000 frames, 17.5 minutes in play, to floor 52)

| judged at | D | C | B | A | S | SS | SSS | first at SSS |
|---|---|---|---|---|---|---|---|---|
| the thresholds he played (SSS 720) | 0.2% | 0.6% | 0.1% | 1.3% | 3.5% | 9.7% | 84.6% | 0.8 min |
| HARDER 1 (SSS 1,000) | 0.2% | 0.6% | 0.1% | 2.1% | 7.4% | 26.7% | 62.8% | 1.3 min |
| HARDER 2, modelled (below) | 0.2% | 0.6% | 0.1% | 4.8% | 15.3% | 69.0% | 9.8% | 2.4 min |

Observed: a stance earns 900 to 1,300 points a minute while its meter is under 1,000 (147 paid blows a minute over the
three) against 450 a minute of cooling; he was struck 28 times; the meter sat at its ceiling (1,080) 17% of the play.
So the thresholds alone do little. Modelled on the same gains and the same 28 blows (an attempt to lift the ceiling in
the replay changed nothing: `sss_open.py` patched two instructions and the meter still stopped at 1,080, so what he
earned at the ceiling is not in the trace, and the model is low near the top): cooling scaled by rank is a cliff (three
sixteenths a frame at S and he never sees SSS; at SSS only, he holds it 18%); what a blow costs is gentler.

**HARDER 2** (`TND_HARDER=2`, cart `fit3` = `fit2` and this; mine, for his judgement): a stance struck keeps 70% of
its meter to A, 65% at S, 60% at SS, 55% at SSS. Observed on `fit3` (`fit3_checks.log`, `keep_check.py`, 20,000 frames
of a tape's pads): no trap; six blows taken at S kept 0.65, three at SS kept 0.60, those below 0.70; six frames
bit-equal on the simulated silicon. The game 30,755 words. **Supposed, not shown:** the table's last row. It is the
old play judged by a new rule; under HARDER he is also pressed sooner at rank, so the real figure is his to find.

## The passage (2026-12-13; `TND_TURN=1`; cart `turn1` = `fit3` and this)

**Said:** "anything cool we can add before i get home?" Mine, for his judgement: the cart drew no change, one frame the
sealed and the next the Devil. Now the round a body seals it is drawn BECOMING it: 26 poses, one a frame of the
fight, authored on the rig (`swarm/bodies/demon.py`, `devil()`, the clip "turn"): the sealed in its own form and
stance is thrown open (the back arched, the arms clawed up, the chest swollen past what it will be), shudders, crashes
onto its hands as the arms grow, sinks, and rises into the Devil's stance. The poses stand after the kit's in the
form's bank, near and far; those left ride above the rounds in `devil_left` (so not with `TND_DEVIL=3`). It fights on
beneath the drawing: a blow of its could land while it is drawn turning. The game 30,797 words.

**Observed.** `swarm/bodies/devil_turn.png` (the clip, two sides); `swarm/bodies/turn1_quiet.png` (every frame of it in
the fight, the body sealed by hand in a quiet moment: 26 poses counted down, no trap). `turn1_checks.log`: six frames
bit-equal on the simulated silicon; 20,000 frames of a tape's pads on the law, no trap, the costliest frame 55,490;
two bodies sealed by the game itself at the round's end (frame 15,661), their poses counted to none, both later torn.
**Not shown.** The passage as the game begins it, in a picture (the round's white light may cover its first frames);
only the sealed has one. Not played.

## The passage, for the rest (2026-12-13; cart `turn2`)

**Said**, of the Devil's passage: "do the same for the rest".

**The store.** A second kit of the thorn's is 228,000 words of poses (302 near at 507, the same far); the husk's 43,000;
3,630 were free. The tutorial's table of scripts was 131,072 words for 6,041 used (a move's slot 1,024 frames; the
longest script is 284): `TND_TUTSLOT=512` halves the slot and gives back 65,536. Observed: `tut_lab.py` on `turn1` and
on `turn2`, 454 lines each, none differing. That buys the husk a second form and both their passages, not the thorn a
second kit. Pose memory now 4,062,631 of 4,063,248; the game 31,075 words.

| body | sealed, it | files |
|---|---|---|
| THE HUSK | is thrown flat, bucks, and its limbs shoot out under it and lift it (26 poses): THE STILT, the same faces and shells, the trunk carried high on limbs drawn to stilts, the skull hung beneath; it stalks, and its blow is the husk's twice-thrown one from its whole length, both forelimbs driven down like stakes. Its reactions are the husk's. | `stilt4f` (`demon.py stilt`), `TND_FORM_HORDE` |
| THE THORN | BLOOMS and is itself again, gold: down onto its four limbs, its arms lashed out to either side at their whips' length, then reared past its height with the neck drawn out and the arms flung up (24 poses). No second kit. | `bloom4`, `bloom4f` (a form file holding "turn" alone), `TND_FORM_ELITE`, `TND_FORMFAR_ELITE` |

A passage shorter than the longest waits on its first pose. **Observed.** `swarm/bodies/stilt_show.png`,
`stilt_close.png`, `bloom_show.png` (the clips); `turn2_quiet_0.png`, `turn2_quiet_2.png` (each in the fight, sealed by
hand: counted to none, no trap). `turn2_checks.log`: six frames bit-equal on the simulated silicon; 20,000 frames of a
tape's pads on the law, no trap, the costliest frame 55,490; two husks sealed by the game (frame 13,109) and torn.
**Not shown.** The stilt's blow landing; where his fists and rounds meet it (its zones and aim spots are the husk's, at
0.67 of a man, and it stands 1.14 against the husk's 0.92); a stilt cut to pieces. The thorn has no second form. Not played.

## The husks, larger (2026-12-13; cart `turn3` = `turn2` and this; ON THE CARD)

**Said**, after 15.5 minutes of `turn2` (tape 20261213-025515): "inwould make those midget enemies larger its kinda
hard to deal damage to them".

The husk and its stilt are built at 1.45 of the rig where they were 1.12 (`HUSK_SIZE=1.45 HUSK_N=5 demon.py husk`,
`... stilt`: `husk5f`, `stilt5f`; the 4s are kept): the husk stands 1.20 where it stood 0.92 (the sealed 1.43), the
stilt 1.48. `TND_FIT` reads its height from its clips: 0.87 of a man's, where 0.67. Nothing else is changed: its
health, its stand-off and its pace are the husk's.

**Observed.** `swarm/bodies/turn3_quiet_2.png`; `turn3_checks.log`: six frames bit-equal on the simulated silicon;
20,000 frames of a tape's pads on the law, no trap, the costliest frame 55,490; `swarm/gfx/fight_cost.py` gave 60.5% of the
frame -- and the same clock for clock on `flow3` and `flow4`, carts that differ: its moment is a quiet one that
none of those changes touch. NOT A MEASURE OF THE FIGHT; `swarm/bodies/tape_cost.py` is.
**Supposed, not shown:** that size is what made them hard to hit. Their being low under his fists, their reach and
their zones are other readings; his tape is not read.

## Fluidity (the night of 2026-12-13; `TND_FLOW=1`, `TND_FARLINE`, the "m" body files; carts `flow1` to `flow6`)

**Said:** "work on fluidity of everything over night". Read as: what is drawn, frame to frame. His own body, his
controls and his lens are his and are not touched; J (his double) is measured and left.

**The instruments** (`swarm/bodies/`). `flow_rec.py` plays a tape on a cart and keeps, a frame, each body's drawn pose
(its descriptor's stream address), near or far, its state; `flow_read.py` turns those into poses by the cart's pose
dump (`TND_POSEDUMP`) and counts SNAPS: a body in sight drawn in one frame and the next in poses whose vertices are, on
the mean, more than 8% of its standing height apart (leaving out a clip stepped one pose). `tape_cost.py`: the frame's
clocks on the simulated silicon at the tape's busy moments. For scale, measured on his own clips: the most HIS body
moves in a frame of any clip but the slide is 4 to 7% of his height.

**Observed, his 15.4 minutes of `turn2`** (tape 20261213-025515, replayed on `turn2`: to floor 24, no frame out of
instructions; `flow_turn2.npz`):

| what | measured | cause |
|---|---|---|
| the sealed struck, shot, down, up | 23 to 33% of its height in a frame, in and out, each time | its reactions were HIS POSES on its shape: it stood up into a man's guard to be hit |
| the thorn, the same | 11 to 19% | the same |
| a husk's blow | pose 1 to pose 13 in one frame, 51 times (26% of its height); 120 such in all | the cart: a tell cut short (they are 3 or 4 frames at his rank) and the blow begins at the wind-up's pose |
| a husk's blow, after it lands | poses 25 to 35 two a frame, 77 times, a fifth of its height a frame | the cart holds the contact four frames and catches the clip up; its second rearing was authored into those poses |
| a husk cut down, then up or struck | 15% and 32% | mine: the falls ended sprawled or on its side, what followed began flat |
| the slams (the Devil's, the husk's, the stilt's) | 35 to 58% of the height in the frame before contact | mine: a cubic into the blow over four frames |
| the Devil's and the stilt's passages | 44 and 55% in a frame; and the Devil 13.7% out of it, its place 0.2 units off its stance | mine: the same curve; a clip was centred on its own first frame |
| near body to far body and back | the sealed 164 times in 6.7 minutes in sight, the thorn 172 in 6.2, J 389 in 14.2 | HARDER's rings (2.3 to 3.6) stand them on the far line (2.6 in, 2.9 out) |

**Done.**
- `swarm/bodies/retarget.py`: HIS REACTIONS AS MOVES FROM A STANCE. Each bone's turn from his guard to the frame (his
  clips solved to bones, each bone's rotation in its parent's frame) and the hips' travel are done to the demon's own
  stance; as the body goes over (the hips 35 to 80 degrees from his guard, smoothed over seven frames) the stance is let
  go and it lies as he lies. Checked on his own frames: read to rotations and posed again, 2 to 4% of his height from
  the solve's fit. `FLOW=1 demon.py sealed|thorn` writes `sealed4m`, `thorn4m` (and far): every standing reaction
  begins and ends IN the stance (0.0%), every fall begins in it, every rise ends in it. No pose more, no memory.
- The husk's falls end where its rises and jolts begin (0.0%); the slams come down over seven frames on a square, the
  strike's pose on the strike's frame as it was (largest step: sealed 24 to 12%, Devil 35 to 20, husk 40 to 22, stilt
  56 to 30); the passages eased (39 to 31, 44 to 25) and ending where the form stands (0.0%); the husk's and stilt's
  second rearing after the caught-up poses. Files `devil4m`, `husk5m`, `stilt5m`.
- `TND_FLOW=1` (the cart; 50 words; the last six cells above the mirror; not under the title's film; not J): a blow
  comes up from where its tell left it, two poses a frame, to the wind-up's pose, and is held there as it was.
- `TND_FARLINE=4.1,3.8`: the far line past where they wait.

**Observed after** (the same tape's pads on each cart; the play is not the same play -- a cart that draws otherwise is
fought otherwise -- so these are rates, a body-minute in sight; `flow3_checks.log`, `flow5_checks.log`, `flow6_checks.log`):

| snaps over 8% a body-minute | `turn2` | `flow3` (files, tell at 3 a frame) | `flow6` (all, far line moved) |
|---|---|---|---|
| husk | 108.9 | 48.1 | 56.2 |
| sealed | 51.8 | 18.7 | 13.2 |
| thorn | 141.3 | 75.9 | 54.5 |
| J (untouched) | 32.6 | 26.5 | 23.6 |

A husk's blow jumping inside itself: 423 at 26% of its height on `turn2`, 75 at 10.9% on `flow6`. Near to far and back,
a minute in sight: the sealed 24 to 13, the thorn 28 to 14, J 27 to 20. What is left is mostly THE WALK stepped two to
five poses a frame (the stride is by the ground covered; the stilt's is 11.5% a step) and the stance to the walk and
back (9%): not touched. Their going over the floor (`flow_flow3.npz`): a frame's change of velocity at the 95th
centile is as large as a frame's step -- they start and stop in a frame; smoothing that wants two cells a body, and the
data memory and the cells above the mirror have none.

**THE FAR LINE IS NOT IN THE STAGED CART.** `tape_cost.py`, twelve busy moments of his tape: 54.9% of the frame's clocks
on the mean, 72.7% the worst, on `flow3`, and 54.8%, 72.7% with the line moved (`flow4`, `flow5`, `flow6`): the clocks
are there. The instructions are not: on the other tape (20,000 frames) the 99.9th centile frame went from 46,812 to
52,966 and the costliest from 55,490 to 60,201 of 65,536, and his deep floors have read 58,452 without it. A frame out
of instructions ends early, which is the worst snap there is. `TND_FARLINE` stays a switch.

**Staged: `flow7`** = `turn3`, the "m" files and `TND_FLOW=1`, the far line as it was. Six frames bit-equal on the
simulated silicon; 20,000 frames of a tape's pads, no trap, the costliest frame 55,490 (as before); the passage drawn
in the fight (`flow7_quiet_1.png`). The game 31,124 words; above the mirror 0 free; pose memory as `turn3`.
**Not shown.** Any of it to his eye: a snap counted is not a snap seen, and 8% is my line. The slams are slower into
the blow by three frames of rise (the strike's frame is where it was): whether they still read as blows is his. The
blow coming up from a short tell shows the reared pose some five frames later than it did. Not played.
**The instrument that failed.** `swarm/gfx/fight_cost.py` gave the same clocks, to the clock, for `turn3`, `flow3` and
`flow4`: its moment is a quiet one that none of this changes. Its 60.5% (above) is that moment's, not the fight's.

## One skin; the colours; the pawn again (2026-12-13; `CLEAN=1 demon.py`, the "c" files; cart `clean1`)

**Said:** "clean up the enemy models and colors"; and, as it was being done, "redo the pawns i dont like em".

**Observed, of the bodies as they were** (`swarm/bodies/look_a.png`, `look_b.png`): `mesh_near.npz` is 29 closed pieces,
eleven faces each on the mean (the archive's body is 41 lumps pushed through one another, and what was cut from it kept
them): its faces were spent inside itself and on the gaps between lumps. No open edge, no face wound wrong: lumps.

**ONE SKIN** (`swarm/bodies/remesh.py`, the charkit venv): the winding number of the archive's 1,113-face body on a grid
of 0.009 (inside any lump is inside), a little smoothed, its surface drawn a little under the half (thin parts thicker:
at the half the hands did not outlive the cutting) with the arms lowered 32 degrees (made at rest, arms out, a body with
its arms down had a web from arm to flank), cut to its faces by the venv's simplifier, each vertex given the nearest
archive vertices' weights and carried back to the rest through the inverse of its own blended joint matrix.
`mesh_near2` 193 vertices, 384 faces, one piece (it was 218 and 320 in 29); `mesh_far2` 98 and 192 (117 and 146);
`mesh_husk2` 90 and 176 (the pawn's, before its shells). A closed skin has half as many vertices as faces, so a pose
is no dearer: the sealed 482 words a pose (487), the thorn 504 (507), the pawn 276 (289), the far 243 and 248.

**THE COLOURS.** A face alone in its colour among its three neighbours takes theirs (twice over). The sealed: the bone's
white, its hands and shins a dark ash, and ONE wound down its breast (the seam was three faces of noise, and is gone).
The thorn as it was, halved. Pure black limbs were tried and are not there against the yard: nothing is black now but
the thorns.

**THE HOLLOW** (the pawn again; `demon.py hollow`, `hollow1cf`): UPRIGHT, a man's height (`TND_FIT` reads 1.00 of a
man's; the husk was 0.67, then 0.87), thin, bowed, the neck long and the head hung forward off it, a dark ash where
the face was; the arms too long, white from the elbow, the hands large. It shambles; its one move: both arms heaved up
over it and clubbed down (the strike on the special's frame). Struck, it is struck from its own stance (`retarget.py`:
the crawler's authored reactions are not needed). Sealed, it folds onto its hands, shudders, and its limbs go out under
it: the stilt (`stilt1cf`). In parts' shells, to be cut.

**Observed.** `swarm/bodies/clean_lineup.png` (the old above, the new under, the pawn's moves below);
`clean1_fight.png` (in the fight). `clean1_checks.log`: six frames bit-equal on the simulated silicon; 20,000 frames of
a tape's pads, no trap, the costliest frame 55,490 instructions; twelve busy moments of his tape 56.4% of the frame's
clocks on the mean, 72.7% the worst (`flow3`: 54.9%, 72.7%: sixty-four faces more a near body). Pose memory 4,046,584 of
4,063,248. Staged; NOT on the card.
**Not shown.** A hollow cut to pieces (the shells are made as the husk's were; no picture); the far bodies in the fight;
any of it played. The pawn is mine, guessed from "midget" and "i dont like em": upright and plain. If it is the wrong
pawn, what he does not like is the thing to ask.

## Solid bodies; the title blank till played (2026-12-13; `TND_SOLID=1`, `TND_TITLEBLANK=1`; cart `title2` = `clean1` and both)

**Said:** "do you think we can have the bodies have collision between them with the player too so that we dont just walk
through them?"; and "can you make the title flim blank, and only show after play?" -- asked which film after play:
"Last run's best floor".

**SOLID** (gen_tnd.py, at TOUCH_ON). Each pair of standing bodies within 0.7 is pushed apart by half of how far each is
inside the other, a frame, shared ((R - d) / d of the line between them: a table of sixteen by d^2/R^2, borrowed words;
there is no divider); HE STOPS AGAINST A BODY within 0.8 -- put out to its edge, nine tenths of it him, a tenth the
body. The touch's height test (a flip clears a head), its thud, and its not-while-down are as they were. Not under the
title's film. `TND_SOLID_R=bb,pb` sets the two. ALTERS HIS MOTION: he goes round a crowd, or over it.

Observed (`swarm/bodies/overlap.py`, his tape of turn2, 30,000 frames, 8.2 minutes in play each; the two carts' play
parts once bodies stop him, so these are shares of play, not the same moments):

| | `clean1` | `solid1` |
|---|---|---|
| two standing bodies within 0.3 | 7.1% | 0.0% |
| within 0.5 | 10.6% | 0.1% |
| within 0.7 | 14.4% | 3.3% |
| a standing body within 0.3 of him | 0.4% | 0.0% |
| within 0.5 of him | 1.1% | 0.1% |

Its cost (`swarm/fuel/prof.py` with `SUM`): 638 instructions in a frame with five bodies standing (ten pairs);
twenty-one pairs with all seven, so about 1,200 (supposed, by scaling). Six frames bit-equal on the simulated silicon.

**THE WORST FRAME, NOT NEW.** On the same tape `clean1` read 60,334 of 65,536 (frame 28,302, floor 11, all seven
standing): the arena walk 15,116 (the gun's ray 18 tests of the arena, the wall keeping 21) and the bearings 8,884 (18
bisections, 180 sines) -- the airborne-and-gun frame measured before at 58,452 on flip7, here with every body up. With
SOLID it would be about 61,500. Margin about 4,000.

**TITLEBLANK.** At the boot the title is TND and its menu on black: the cut stretch runs beneath, unseen (the object
list, the display list and the backdrop emptied, the clear black) and unheard (as it was, B3). A card's film is read
and not shown. EVERY RUN that kept a floor gives the title that floor -- at his death, and at the pause's QUIT (a run
quit is a run played); the card is written only for a run past the record, as before. REPLAY plays the title's.
Observed (`swarm/bodies/title_test.py`, `title2_test.png`): the boot's title black under the menu; a tape replayed to
floor 3 and ended there; the title then played its best floor (floor 2, 647 frames). Six frames bit-equal.
**Not shown.** The QUIT's hand-over (written, not run); a body shoved into a wall by another (the touch could do it
before, more gently); any of it played. Staged; not on the card.

## The walk's weight (EASE)

Asked (2026-12-13): "any way to make their movement look less arcady?" Read in the source: a body's place was moved down
a line at its pace, and its pace (seen 0.5, unseen 1.75, a surge 2, the pawns' lurch 1.5/0.6), its way (the knights' quarter
turn across his line) and its stop (watched: 0) all changed in one frame; it turned to him at 20/1024 a frame whatever way
it went; walking was a flag, so the stride began and ended anywhere.

`TND_EASE=1` (`TND_EASE_K=k,far`, default 0.2,4.0; off under the title's film): the step taken is the last one (its place
less where it was, clamped to 0.3 a frame -- no new cell) moved k of the way to the step wanted; it strides by the step
it took and, slower than a quarter-pose a frame, steps on to the stride's 8th or 24th pose (both feet down) and stands;
farther than `far` from him it faces its way (walk flag 2, the turn to him skipped), nearer it turns to him; every turn
is a quarter of what is left, 20 at most. +173 words of the game (31,654).

Observed, his tape 20261213-025515 replayed on each (motion_rec.py / motion_read.py; per standing body-second; each
cart's fight its own after the first divergence -- rates, not frames):

| | title2 (none) | ease1 (k 0.2) | ease2 (k 0.12) |
|---|---|---|---|
| step changed by 0.03+ in a frame | 4.18/s | 2.25/s | 1.73/s |
| by 0.015+ | 5.11/s | 4.92/s | 3.32/s |
| moving, turned 45 deg+ in a frame | 0.42/s | 0.10/s | 0.09/s |
| frames turning at the cap (20) | 1.72/s | 1.60/s | 1.18/s |
| stops not on a foot | 746 of 908 | 333 of 542 | 289 of 506 |
| striding 60 deg+ off its facing | 19.6% | 18.3% | 19.1% |
| moving with no stride | 32.1% | 31.8% | 33.7% |
| floors his inputs reached; health at the end | 12; 85 | 13; dead | 16; 91 |
| worst frame | 58,119 | 55,490 | 60,216 |

Not changed: the sideways stride is mostly the ring inside 4 units, where they face him by design; the unstrided moving is
knocks, dodges, lunges and the stunned (a third). Both crossed EQUAL on silicon. Staged: ease2. Supposed, not shown: heavier
bodies are easier to outrun and bait -- his inputs went further on both; ease2's 60,216 frame not profiled.
