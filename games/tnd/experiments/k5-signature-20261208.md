# K5 fighting signature and kinetic usage, tape 20261208-092633 (WITHIN-PLAYER)

One player. Every figure is within-player. **Observed** = counted from the replay; **supposed** = my reading; **said** = his words (only what the experiment JSONs hold). Instruments: `games/tnd/measure/signature.py` (ledger, now with a move graph, `--step` rolling segments and the kinetic cells in its trace), `games/tnd/measure/k5_kinetic.py` (which candidate fired, what followed), `games/tnd/measure/k5_report.py` (the tables below). Traces: scratch `k5/K3.npz` (this tape), `A1/D1/E1.npz` (base carts, 2026-12-07 pass). K1 (20261207-194518 on 185904.kinetic) and K2 (20261207-230136 on 194529.kinetic) are in the section "Three kinetic carts".

## Provenance (observed)

- Cart `build/tapes/20261207-230146.kinetic.zol`, sum 0xe4469c0a = the tape's header sum. sha256 bcc3d442028d. Start: card4 `20261207-230144` (same bytes as `230136.card4`), film `20261207-230136.film.bin`, the clean `tnd-music.bin` (same bytes as `20261208-092633.tnd-music.bin`).
- **All 16,381 seals hold to frame 91,496, the tape's last.** The whole tape is proven. The save left differs only in word 4 (128 replayed against 133 on the card) and the checksum word. That fits a session that went on past the tape (supposed: five runs ended after the recorder filled).
- **TYRANT was NOT on this cart.** It has no `tyrant_phase`/`tyrant_third`/`tyrant_row` cell, which the switch always declares. The next cart, `20261208-092701.kinetic.zol`, has them. Record 0005 says "Not yet played". Cells confirm RUNCARRY (`runcarry_d`), STEPRATE (`step_m`), RECOVER (`recover`), DRIVE (`kin_drive_a`). KICKDIR and BEATSTEP=0 leave no named cell, so I took them from the brief and did not verify them.
- Other kinetic tapes whose sums match a kept cart: 20261207-194518 on 185904.kinetic (0xe0c36246) and 20261207-230136 on 194529.kinetic (0x027ffca7).

## Job 1: kinetic usage (observed, 76,870 active frames = 21.4 active min; "next 30" = the 30 frames after)

| candidate | fired | denominator | after it (pad read from the tape) |
|---|---|---|---|
| RUNCARRY | 22 run entries (1.0/min); 8 carried >1 u/s (median 3.7 u/s); 1 carried backward (-4.2, D held) | every run entry | 14/22 left the floor within 30 (A pressed first 6, X first 8: a dive or jump); 10/22 had a direct contact; never a swing |
| WALKBLOW | 99 (4.6/min), walk 3.96 u/s median | 1,027 tank fist swings (9.6%) | jab first 97; next press X 94/99 (`X X` 76); contact within 30 in 79/99; d-pad U / U+side throughout |
| DRIVE | 347 contact frames (16.3/min), added 0.04 u/frame median (p90 0.064) | 1,080 fist-contact frames (32%): boxer 265/438 (61%), run 38/46, tank 44/596 (7%) | next: jab 198, lead hook 50; strings `X X X` 108, `Y Y` 40 |
| RECOVER | 624 (follow 560, plant 64) | 1,687 fist swings outside the run (37%) | follow: d-pad U/U+side in 435/560. Plant: D held 47/64, then `A A` / `L A A`: evaded 35/64, airborne 31/64, tank>boxer 31/64, a contact only 5/64 |
| KICKDIR | 40 flip kicks (1.9/min): forward 15, left 13, back 6, right 6 | — | airborne 40/40, contact within 30 in 10/40. One "right" (frame 55,820) had f_evk = 5 (a tank dodge's code), drawn as the right drop kick through `mini 3` (supposed: a mislabelled pose) |
| STEPRATE (+BEATSTEP=0) | 29,101 boxer frames moving on the ground | 44,594 boxer frames (65%) / 76,870 active | presentation only |
| TYRANT phases | not on this cart | — | — |

**Floors, deaths, the Tyrant (observed).** 5 runs. Deaths at frames 15,781, 34,738, 47,102 and 66,691. Floors reached: 18, 23, 12, 26, then 36 when the tape ends (that run was still alive). The Tyrant (e6, on every floor; only his going ends a floor) went down 110 times (17/22/11/25/35). Judgment floors reached: 21 (every fifth floor). Rank mean per run 4.9 / 5.2 / 4.1 / 5.3 / 5.75; share of active frames at rank 6: 0.55 / 0.69 / 0.25 / 0.67 / 0.92. The best rank cell is 6.

**Chains, one candidate into another within 30 frames (observed):** DRIVE>RECOVER 70; RECOVER>DRIVE 46; WALKBLOW>RECOVER 41; RUNCARRY>DRIVE 5 (e.g. 47,534>47,540; 86,282>86,287); WALKBLOW>DRIVE 4 (24,227>24,231; 29,681>29,685); DRIVE>KICKDIR 4 (32,764>32,787; 74,656>74,679); RECOVER>RUNCARRY 5. Same-candidate repeats: RECOVER>RECOVER 202, DRIVE>DRIVE 158. After a fist contact, the same body went into a wall or another body within 30 frames: with DRIVE 73/347 (21%), without DRIVE 168/733 (23%). Nothing shows that DRIVE raises the carry-ons (stance is a confound).

**Supposed.** (1) Most RECOVER "follow" is passive. In the tank, holding Up while jabbing points the pad along the blow, so his ordinary forward-held strings trigger it. Plant is the only branch the pad chooses, and he used it as a stop-then-evade (D, then A A), not stop-then-strike. (2) WALKBLOW fires on one tank swing in ten because he usually swings from a stand. (3) DRIVE is in practice a boxer and run effect.

**Said** (experiment JSONs only): of the kinetic cart, 2026-12-07: "dude this is feeling way better", "kinetics are making things real fun haha", "this last one is very funnnn". All about the cart as a whole; he judged no switch apart and said keep to none.

## Three kinetic carts (K1, K2 added)

**Provenance (observed).** K1: 20261207-194518 on `20261207-185904.kinetic.zol`, sum 0xe0c36246 matches. Started with card4 185857, film 185849, clean music. Seals hold to frame **108,687** of 113,500 (15,357 held; the first to part is at 108,688), the same point as the earlier lens trace. Read to 108,687. K2: 20261207-230136 on `20261207-194529.kinetic.zol`, sum 0x027ffca7 matches. Started with card4 194527, film 194518, clean music. Seals hold only to frame **24,654** of 138,895 (3,563 held; parts at 25,009). Read to 24,654, which is 5.4 active minutes, one run. Neither save left matches (K2 is not proven through its end; K1's end is after the break). Neither cart has `recover`, so RECOVER was not on K1 or K2. K1 also has no `step_m`, so no STEPRATE there.

**Kinetic usage on the earlier carts (observed, proven frames only).**

| | K1 (19.6 active min) | K2 (5.4) | K3 (21.4) |
|---|---|---|---|
| RUNCARRY entries (carried >1 u/s) | 53 (37) | 7 (3) | 22 (8) |
| WALKBLOW / tank fist swings | 75 / 1,016 (7.4%) | 21 / 224 (9.4%) | 99 / 1,027 (9.6%) |
| DRIVE / fist contacts | 337 / 1,029 (33%) | 52 / 197 (26%) | 347 / 1,080 (32%) |
| DRIVE / boxer fist contacts | 272 / 466 (58%) | 42 / 82 (51%) | 265 / 438 (61%) |
| flip kicks (kin_sweep_pose; KICKDIR only changes the pose) | 34 | 5 | 40 |
| body into wall/body within 30 after a fist contact: with DRIVE / without | 20% / 25% | 29% / 22% | 21% / 23% |
| chains RUNCARRY>DRIVE, WALKBLOW>DRIVE, DRIVE>KICKDIR | 12, 5, 5 | 2, 0, 3 | 5, 4, 4 |
| deaths; floor max per run | 3; 16, 29, 25, 22, 16 | 0; 25 | 4; 18, 23, 12, 26, 36 |

**Do the kinetic-vs-base differences hold? (observed)**
- **Holds on all three kinetic carts.** Entry speed into a direct contact: K1 5.18, K2 5.33, K3 5.47 u/s, against base 3.91 (A), 5.19 (D), 4.28 (E). Boxer share: 0.62 / 0.54 / 0.58, against 0.35 / 0.65 / 0.29. DRIVE's share of boxer contacts is steady at 51-61%.
- **But it does not separate the carts from his own boxer-heavy base run.** D (base cart, boxer 0.65) has entry speed 5.19, the same as K1. The higher entry speed follows boxer share, and every kinetic tape happened to be a boxer-heavy session.
- **Supposed:** the entry-speed difference is mostly where he fought (the boxer), not what the kinetic cart did to his feet. This tape set cannot settle it. One kinetic tape mostly in the tank, or a paired replay, would.
- **Does not hold.** K3's 61 distinct move edges: K1 has 74, K2 34. This follows the number of swings (K2 is short), so it is not a kinetic signature. DRIVE raising wall/body carry-ons: three carts, three different directions (−5, +7, −2 points).
- **Unchanged by the kinetic carts:** rhythm (gap median / MAD in free frames: K1 11/4, K2 12/5, K3 11/4; base 14/7, 12/5, 11/4), swings in reach that land (0.60 / 0.57 / 0.65 against 0.57-0.64), nearest body, speed median (4.46, the walk's cap, on K1-K3 and D).
- K1 changes stance more (32 a minute against 22 and 22 on K2/K3). Its tank>run and run>tank edges are 46/39, 2-5 times the others, so K1 is the run-heavy kinetic session (53 RUNCARRY entries).
- Gate 7.4 is still NOT met. K1-K3 are three different builds of the kinetic cart family, and no two runs share a build.

## Job 2 tables: all six runs (K1 to 108,687, K2 to 24,654, A to 14,259; D, E, K3 proven)

## Six dimensions, whole run (raw; active combat only)

| figure | K1 | K2 | K3 | A | D | E | between runs: spread/median | within runs: segment MAD/median | rank corr. with floor (segments) |
|---|---|---|---|---|---|---|---|---|---|
| near_median | 1.91 | 2.28 | 2.12 | 1.96 | 2.02 | 2.31 | 0.19 | 0.22 | 0.13 (n=59) |
| air_share | 0.144 | 0.139 | 0.133 | 0.138 | 0.119 | 0.168 | 0.35 | 0.38 | 0.44 (n=59) |
| approach_median_deg | 48 | 67 | 43 | 38 | 43 | 39 | 0.67 | 0.33 | 0.46 (n=59) |
| speed_median | 4.46 | 4.46 | 4.46 | 3.19 | 4.46 | 3.96 | 0.28 | 0.07 | 0.22 (n=59) |
| speed_p90 | 7.6 | 7.97 | 8.01 | 6.64 | 7.85 | 9.4 | 0.35 | 0.11 | 0.33 (n=59) |
| entry_speed_median | 5.18 | 5.33 | 5.47 | 3.91 | 5.19 | 4.28 | 0.3 | 0.13 | 0.13 (n=59) |
| slowed_share | 0.026 | 0.177 | 0.051 | 0.005 | 0.046 | 0.306 | 6.21 | 0.97 | 0.37 (n=59) |
| held_share | 0.178 | 0.15 | 0.188 | 0.168 | 0.163 | 0.137 | 0.31 | 0.15 | 0.42 (n=59) |
| contacts_in_slow_share | 0.004 | 0.08 | 0.016 | 0.003 | 0.001 | 0.198 | 19.7 | n/m | 0.22 (n=59) |
| direct_contacts_a_minute | 106.64 | 93.17 | 105.14 | 99.94 | 97.42 | 73.9 | 0.33 | 0.14 | 0.3 (n=59) |
| gap_free_median_within_120 | 11 | 12 | 11 | 14 | 12 | 11 | 0.26 | 0.08 | -0.33 (n=59) |
| gap_free_mad_within_120 | 4 | 5 | 4 | 7 | 5 | 4 | 0.67 | 0.2 | -0.05 (n=59) |
| gap_tick_median_within_120 | 11 | 12 | 11 | 14 | 12 | 10 | 0.35 | 0.14 | -0.27 (n=59) |
| hp_taken_a_minute | 412.13 | 352.13 | 504.81 | 339.03 | 343.96 | 297.2 | 0.6 | 0.35 | 0.63 (n=59) |
| hp_per_contact_median | 2 | 2 | 2 | 2 | 2 | 2 | 0 | 0 | 0.48 (n=59) |
| blow_share_of_contacts | 0.406 | 0.316 | 0.38 | 0.481 | 0.406 | 0.331 | 0.42 | 0.36 | -0.44 (n=59) |
| round_share_of_contacts | 0.384 | 0.485 | 0.386 | 0.345 | 0.37 | 0.437 | 0.36 | 0.27 | 0.17 (n=59) |
| floor_share_of_contacts | 0.013 | 0.006 | 0.036 | 0.016 | 0.011 | 0.021 | 2.07 | 1 | 0.46 (n=59) |
| wall_and_body_per_blow | 0.483 | 0.609 | 0.522 | 0.33 | 0.526 | 0.633 | 0.58 | 0.41 | 0.63 (n=59) |
| chain_median | 3 | 3 | 3 | 2 | 3 | 2 | 0.33 | 0.33 | 0.19 (n=59) |
| swings_in_reach_landed_share | 0.595 | 0.574 | 0.649 | 0.61 | 0.57 | 0.638 | 0.13 | 0.07 | -0.08 (n=54) |
| tank_share | 0.313 | 0.325 | 0.339 | 0.566 | 0.293 | 0.376 | 0.82 | 0.5 | -0.16 (n=59) |
| run_share | 0.065 | 0.14 | 0.08 | 0.085 | 0.057 | 0.329 | 3.3 | 1 | 0.36 (n=59) |
| boxer_share | 0.622 | 0.535 | 0.58 | 0.349 | 0.65 | 0.294 | 0.64 | 0.3 | -0.04 (n=59) |
| stance_changes_a_minute | 32.11 | 21.67 | 21.64 | 52 | 18.24 | 9.82 | 1.95 | 0.52 | -0.25 (n=59) |
| bodies_standing_mean | 3.37 | 3.79 | 3.49 | 3.59 | 3.33 | 4.06 | 0.21 | 0.12 | 0.44 (n=59) |
| floor | 14.5 | 12.5 | 18 | 9.5 | 14 | 17 | 0.6 | 0.35 | n/m (n=59) |
| rank_mean | 5.19 | 5.22 | 5.24 | 5.21 | 4.45 | 4.99 | 0.15 | 0.08 | 0.74 (n=59) |

### Denominators

| run | active wall frames | active min | free frames | ticks | direct-contact frames | contacts (all causes) | swings | segments |
|---|---|---|---|---|---|---|---|---|
| K1 | 70,623 | 19.62 | 58,031 | 56,837 | 2,092 | 2,817 | 1786 | 12 |
| K2 | 19,435 | 5.4 | 16,524 | 14,368 | 503 | 664 | 339 | 5 |
| K3 | 76,870 | 21.35 | 62,398 | 60,076 | 2,245 | 3,036 | 1687 | 18 |
| A | 12,392 | 3.44 | 10,311 | 10,269 | 344 | 441 | 302 | 3 |
| D | 29,599 | 8.22 | 24,762 | 23,859 | 801 | 1,111 | 700 | 7 |
| E | 55,732 | 15.48 | 48,095 | 37,714 | 1,144 | 1,548 | 705 | 14 |

## Rhythm (7.2): gaps between direct-contact frames, gaps <= 120 frames

| run | n gaps | free: median | free: MAD | tick: median | tick: MAD | wall: median | wall: MAD | pauses 60-180 free | segments: median of medians (free) | segments: MAD range (free) |
|---|---|---|---|---|---|---|---|---|---|---|
| K1 | 1879 | 11.0 | 4.0 | 11.0 | 4.0 | 15.0 | 4.0 | 189 | 11 | 1-7 |
| K2 | 453 | 12.0 | 5.0 | 12.0 | 5.0 | 16.0 | 4.0 | 49 | 12 | 3-9.5 |
| K3 | 2024 | 11.0 | 4.0 | 11.0 | 4.0 | 16.0 | 4.0 | 191 | 11.8 | 1-8 |
| A | 291 | 14.0 | 7.0 | 14.0 | 7.0 | 17.0 | 5.0 | 34 | 13 | 4-9 |
| D | 708 | 12.0 | 5.0 | 12.0 | 5.0 | 15.0 | 3.0 | 76 | 11.5 | 1-8 |
| E | 966 | 11.0 | 4.0 | 10.0 | 5.0 | 15.0 | 3.0 | 127 | 12 | 1-7.5 |

Histogram of free-frame gaps (bins 0-6, 6-10, 10-15, 15-20, 20-30, 30-45, 45-60, 60-120, >120):

- K1: [117, 635, 422, 110, 138, 190, 105, 162, 38]
- K2: [29, 128, 119, 30, 33, 49, 20, 45, 14]
- K3: [141, 673, 423, 90, 182, 233, 112, 169, 44]
- A: [13, 96, 42, 30, 25, 27, 28, 29, 9]
- D: [53, 234, 151, 32, 56, 82, 41, 59, 25]
- E: [122, 278, 230, 50, 68, 75, 54, 88, 90]

## Stance graph (edges, a minute, speed leaving -> entering, units/s)

| run | tank / run / boxer share | tank>run | run>tank | tank>boxer | boxer>tank | run>boxer | boxer>run |
|---|---|---|---|---|---|---|---|
| K1 | 0.313 / 0.065 / 0.622 | 46 (3.97->4.71) | 39 (7.89->5.56) | 272 (1.55->2.23) | 266 (5.08->4.84) | 1 (5.67->4.13) | 6 (4.88->3.66) |
| K2 | 0.325 / 0.14 / 0.535 | 7 (2.91->3.41) | 8 (6.35->4.44) | 52 (1.56->2.07) | 50 (4.81->4.47) | 0 | 0 |
| K3 | 0.339 / 0.08 / 0.58 | 22 (2.24->3.05) | 17 (5.8->4.58) | 211 (1.5->1.98) | 212 (5.03->4.94) | 0 | 0 |
| A | 0.566 / 0.085 / 0.349 | 24 (3.25->3.6) | 19 (6.72->4.69) | 68 (1.38->2.24) | 66 (4.34->4.21) | 1 (6.78->5.04) | 1 (7.63->5.62) |
| D | 0.293 / 0.057 / 0.65 | 14 (2.66->2.55) | 17 (5.11->4.55) | 62 (1.58->2.42) | 57 (4.59->4.3) | 0 | 0 |
| E | 0.376 / 0.329 / 0.294 | 15 (1.85->1.74) | 13 (5.82->3.58) | 60 (1.34->1.91) | 64 (4.4->4.08) | 0 | 0 |

## Move graph (swing -> next swing within 45 active frames; stance:move cell)

**K1**: 2,871 swings, 74 distinct edges, edge entropy 3.84 bits. Top edges: `boxer:gun > boxer:gun` 764; `tank:jab > tank:jab` 574; `boxer:jab > boxer:jab` 394; `tank:jab > tank:cross` 90; `tank:cross > tank:jab` 85; `boxer:gun > (pause)` 83; `boxer:jab > boxer:cross` 74; `tank:jab > (pause)` 73; `boxer:jab > (pause)` 70; `boxer:gun > boxer:jab` 69

**K2**: 630 swings, 34 distinct edges, edge entropy 3.24 bits. Top edges: `boxer:gun > boxer:gun` 220; `tank:jab > tank:jab` 134; `boxer:jab > boxer:jab` 64; `tank:jab > (pause)` 32; `boxer:gun > (pause)` 25; `tank:jab > tank:cross` 21; `tank:cross > tank:jab` 19; `boxer:jab > (pause)` 17; `boxer:jab > boxer:cross` 11; `boxer:cross > boxer:jab` 11

**K3**: 2,931 swings, 61 distinct edges, edge entropy 3.84 bits. Top edges: `boxer:gun > boxer:gun` 829; `tank:jab > tank:jab` 529; `boxer:jab > boxer:jab` 326; `tank:gun > tank:gun` 135; `tank:jab > tank:cross` 98; `tank:cross > tank:jab` 98; `boxer:gun > (pause)` 78; `boxer:gun > boxer:jab` 77; `tank:jab > (pause)` 73; `boxer:jab > (pause)` 67

**A**: 469 swings, 44 distinct edges, edge entropy 3.86 bits. Top edges: `tank:jab > tank:jab` 130; `tank:gun > tank:gun` 63; `boxer:gun > boxer:gun` 49; `tank:jab > (pause)` 29; `tank:jab > tank:cross` 25; `tank:cross > tank:jab` 25; `boxer:jab > boxer:jab` 25; `tank:gun > (pause)` 18; `boxer:gun > (pause)` 11; `boxer:gun > tank:jab` 10

**D**: 1,052 swings, 51 distinct edges, edge entropy 3.8 bits. Top edges: `boxer:gun > boxer:gun` 224; `boxer:jab > boxer:jab` 212; `tank:jab > tank:jab` 196; `tank:gun > tank:gun` 38; `boxer:jab > boxer:cross` 32; `boxer:gun > (pause)` 32; `boxer:jab > (pause)` 29; `boxer:cross > boxer:jab` 28; `boxer:gun > boxer:jab` 25; `tank:jab > (pause)` 24

**E**: 1,128 swings, 55 distinct edges, edge entropy 4.05 bits. Top edges: `tank:jab > tank:jab` 254; `boxer:gun > boxer:gun` 195; `boxer:jab > boxer:jab` 97; `tank:gun > tank:gun` 94; `tank:jab > (pause)` 48; `tank:cross > tank:jab` 48; `tank:jab > tank:cross` 48; `tank:gun > (pause)` 39; `boxer:gun > (pause)` 33; `tank:jab > tank:lead_hook` 31

## Segments (60 s of active combat)

| run | frames | floor | rank mean | near | speed med | entry speed | slowed | gap free med | MAD | boxer | run | rounds/contacts | wall+body/blow | landed in reach |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K1 | 298-4,662 | 3.5 | 2.77 | 2.28 | 4.46 | 5.73 | 0.024 | 8 | 1 | 0.662 | 0.009 | 0.128 | 0.153 | 0.651 |
| K1 | 11,296-15,070 | 11.5 | 4.99 | 1.57 | 4.26 | 4.46 | 0 | 11 | 4 | 0.467 | 0.028 | 0.199 | 0.487 | 0.641 |
| K1 | 26,382-29,999 | 9 | 4.74 | 1.46 | 4.46 | 5.15 | 0.037 | 14 | 7 | 0.645 | 0 | 0.292 | 0.338 | 0.689 |
| K1 | 29,999-33,906 | 14 | 5.48 | 1.55 | 3.38 | 4.46 | 0.068 | 10 | 4 | 0.433 | 0.029 | 0.234 | 0.5 | 0.593 |
| K1 | 33,906-37,654 | 18 | 5.67 | 1.64 | 3.95 | 4.46 | 0.074 | 8.5 | 2.5 | 0.368 | 0 | 0.209 | 0.417 | 0.62 |
| K1 | 37,654-41,605 | 21 | 5.99 | 2.04 | 4.46 | 5.21 | 0.017 | 10 | 3 | 0.596 | 0.101 | 0.381 | 0.354 | 0.587 |
| K1 | 41,605-45,606 | 24.5 | 5.95 | 1.74 | 4.46 | 5.37 | 0.015 | 12 | 5 | 0.729 | 0.07 | 0.401 | 0.736 | 0.524 |
| K1 | 45,606-49,464 | 27 | 5.58 | 2.01 | 4.46 | 5.5 | 0.023 | 11 | 5 | 0.676 | 0.109 | 0.481 | 0.56 | 0.585 |
| K1 | 60,155-64,287 | 9.5 | 5.79 | 1.73 | 4.46 | 4.91 | 0.036 | 13 | 6 | 0.686 | 0.079 | 0.5 | 0.5 | 0.424 |
| K1 | 76,697-80,489 | 19.5 | 5.97 | 1.95 | 4.46 | 5.92 | 0.03 | 10 | 3 | 0.767 | 0.083 | 0.478 | 0.547 | 0.484 |
| K1 | 88,703-92,910 | 7 | 5.52 | 2.63 | 5.67 | 6.2 | 0.072 | 11 | 5 | 0.583 | 0.332 | 0.543 | 0.795 | 0.769 |
| K1 | 92,910-96,605 | 17.5 | 6 | 2.49 | 4.88 | 5.85 | 0 | 11 | 4 | 0.879 | 0 | 0.511 | 1.12 | 0.595 |
| K2 | 4,384-8,382 | 5.5 | 3.17 | 2.49 | 4.46 | 5.46 | 0 | 14 | 5 | 0.571 | 0.046 | 0.554 | 0.322 | 0.538 |
| K2 | 8,382-12,093 | 12.5 | 6 | 1.96 | 4.46 | 5.28 | 0.029 | 9 | 3 | 0.635 | 0.026 | 0.296 | 0.324 | 0.613 |
| K2 | 12,093-15,732 | 16.5 | 5.7 | 2.53 | 4.46 | 4.68 | 0.321 | 12 | 4 | 0.387 | 0.157 | 0.535 | 0.65 | 0.667 |
| K2 | 15,732-19,612 | 19.5 | 5.32 | 1.84 | 4.46 | 5.62 | 0.052 | 12 | 5 | 0.729 | 0.095 | 0.497 | 1.13 | 0.468 |
| K2 | 19,612-23,424 | 22 | 6 | 2.3 | 4.46 | 4.65 | 0.472 | 14 | 9.5 | 0.284 | 0.337 | 0.494 | 0.625 | 0.636 |
| K3 | 5,218-9,021 | 10 | 4.6 | 1.31 | 3.35 | 4.37 | 0 | 8 | 1 | 0.186 | 0 | 0.051 | 0.402 | 0.63 |
| K3 | 9,021-12,812 | 13.5 | 5.21 | 1.43 | 3.96 | 4.71 | 0.001 | 12 | 5 | 0.436 | 0.026 | 0.26 | 0.322 | 0.72 |
| K3 | 15,846-20,049 | 4 | 3.14 | 2.11 | 4.03 | 4.52 | 0.06 | 8 | 1 | 0.391 | 0 | 0.172 | 0.079 | 0.68 |
| K3 | 20,049-23,732 | 10 | 5.72 | 1.72 | 4.46 | 4.64 | 0.005 | 13 | 6 | 0.617 | 0.037 | 0.217 | 0.306 | 0.655 |
| K3 | 25,687-29,389 | 16.5 | 6 | 1.82 | 4.46 | 5.79 | 0.011 | 10 | 3 | 0.643 | 0.009 | 0.341 | 0.647 | 0.656 |
| K3 | 29,389-33,106 | 20.5 | 5.73 | 1.61 | 4.46 | 4.92 | 0.006 | 11 | 4 | 0.641 | 0.016 | 0.398 | 0.808 | 0.566 |
| K3 | 39,835-43,916 | 4.5 | 3.65 | 1.96 | 4.25 | 5.49 | 0.001 | 12 | 5 | 0.541 | 0.037 | 0.371 | 0.238 | 0.706 |
| K3 | 47,161-51,302 | 4 | 3.61 | 2.82 | 4.89 | 5.98 | 0 | 15 | 8 | 0.702 | 0.009 | 0.434 | 0.475 | 0.576 |
| K3 | 51,302-55,168 | 11 | 5.23 | 2.12 | 4.82 | 6.46 | 0.004 | 13 | 6 | 0.705 | 0.04 | 0.439 | 0.423 | 0.677 |
| K3 | 55,168-58,777 | 16.5 | 5.77 | 2.29 | 5.76 | 6.22 | 0 | 12 | 5 | 0.944 | 0 | 0.503 | 0.58 | 0.625 |
| K3 | 58,777-62,775 | 21 | 5.74 | 2.02 | 4.46 | 5.59 | 0.079 | 11 | 6 | 0.653 | 0.118 | 0.443 | 0.934 | 0.543 |
| K3 | 62,775-66,583 | 24.5 | 6 | 2.65 | 6.61 | 6.63 | 0.006 | 12 | 4 | 0.659 | 0.312 | 0.514 | 1.2 | 0.769 |
| K3 | 66,832-70,843 | 5 | 4.5 | 2.58 | 5.09 | 6.28 | 0.004 | 12 | 5 | 0.865 | 0 | 0.592 | 0.186 | 0.667 |
| K3 | 70,843-74,542 | 12.5 | 6 | 2.31 | 4.16 | 4.46 | 0.338 | 10 | 4 | 0.436 | 0.059 | 0.473 | 0.6 | 0.581 |
| K3 | 74,542-78,332 | 18.5 | 6 | 2.8 | 4.46 | 4.46 | 0.106 | 12 | 8 | 0.586 | 0.228 | 0.573 | 0.733 | 0.357 |
| K3 | 78,332-81,938 | 24.5 | 6 | 3.18 | 4.46 | 5.42 | 0.182 | 11 | 5 | 0.677 | 0.225 | 0.533 | 0.889 | 0.7 |
| K3 | 81,938-86,649 | 29.5 | 6 | 3.16 | 4.46 | 4.51 | 0.096 | 11.5 | 5.5 | 0.502 | 0.217 | 0.382 | 0.675 | 0.55 |
| K3 | 86,649-91,298 | 34 | 5.99 | 3.01 | 5.19 | 6.5 | 0.15 | 9.5 | 5.5 | 0.479 | 0.379 | 0.548 | 1.33 | n/m |
| A | 346-4,345 | 4.5 | 4.43 | 2.96 | 2.83 | 3.55 | 0.013 | 16 | 9 | 0.329 | 0.04 | 0.552 | 0.205 | 0.633 |
| A | 4,345-8,679 | 11.5 | 5.6 | 2.02 | 2.37 | 2.89 | 0.003 | 13 | 6 | 0.203 | 0.145 | 0.316 | 0.452 | 0.595 |
| A | 8,679-12,530 | 15.5 | 5.46 | 1.47 | 3.43 | 4.39 | 0.003 | 11 | 4 | 0.351 | 0.107 | 0.197 | 0.264 | 0.628 |
| D | 320-4,334 | 4 | 3.06 | 2.28 | 4.25 | 6.29 | 0.008 | 12 | 5 | 0.815 | 0 | 0.449 | 0.188 | 0.564 |
| D | 4,334-8,301 | 10 | 4.31 | 1.65 | 4.46 | 5.26 | 0.033 | 14.5 | 8 | 0.792 | 0.069 | 0.403 | 0.276 | 0.63 |
| D | 8,301-12,056 | 14 | 5.54 | 1.86 | 4.46 | 4.63 | 0.017 | 11.5 | 4.5 | 0.653 | 0 | 0.376 | 0.682 | 0.655 |
| D | 12,056-15,791 | 18 | 5.48 | 1.57 | 4.18 | 5.43 | 0.041 | 8 | 6 | 0.368 | 0.278 | 0.293 | 0.671 | 0.48 |
| D | 15,791-19,798 | 21 | 5.11 | 1.55 | 3.07 | 4.36 | 0.242 | 8 | 3 | 0.219 | 0.112 | 0.245 | 0.451 | 0.688 |
| D | 19,798-23,398 | 24.5 | 6 | 3.33 | 4.46 | 5.82 | 0.028 | 12 | 7 | 0.831 | 0 | 0.579 | 1.5 | 0.467 |
| D | 35,909-39,900 | 2 | 1.54 | 2.73 | 5.63 | 5.18 | 0.004 | 8 | 1 | 0.807 | 0 | 0.208 | 0.152 | 0.47 |
| E | 171-4,435 | 3.5 | 2.65 | 2.31 | 3.28 | 3.5 | 0.055 | 12 | 4 | 0.401 | 0 | 0.346 | 0.209 | 0.579 |
| E | 4,435-8,603 | 9 | 4.07 | 2.34 | 3.75 | 4.09 | 0.035 | 13 | 6 | 0.493 | 0.011 | 0.337 | 0.312 | 0.623 |
| E | 8,603-12,243 | 12.5 | 5.16 | 1.57 | 4.15 | 4.46 | 0.004 | 14.5 | 7.5 | 0.461 | 0 | 0.246 | 0.6 | 0.58 |
| E | 12,243-16,003 | 16 | 4.5 | 2.04 | 3.94 | 3.83 | 0.007 | 12 | 6 | 0.173 | 0.134 | 0.336 | 0.5 | 0.582 |
| E | 16,003-19,616 | 20 | 6 | 2.07 | 5.05 | 6.45 | 0.007 | 12.5 | 5.5 | 1 | 0 | 0.506 | 0.796 | 0.66 |
| E | 19,616-23,216 | 23 | 5.47 | 1.78 | 4.46 | 6.69 | 0.336 | 12 | 4 | 0.882 | 0 | 0.352 | 0.675 | 0.659 |
| E | 23,216-26,911 | 25 | 5.32 | 2.83 | 3.96 | 4.43 | 0.248 | 8 | 1 | 0.341 | 0 | 0.411 | 0.405 | 0.735 |
| E | 26,911-30,694 | 27 | 6 | 2.93 | 4.4 | 0 | 0.639 | 12 | 5 | 0.27 | 0.417 | 0.692 | 2.36 | 0.25 |
| E | 30,694-35,244 | 29.5 | 5.96 | 4.33 | 6.21 | 5.88 | 0.312 | 6 | 3 | 0.055 | 0.545 | 0.404 | 0.777 | 0.533 |
| E | 35,244-38,844 | 31.5 | 5.89 | 2.98 | 3.68 | 2.67 | 0.222 | 8 | 1 | 0.014 | 0.17 | 0.104 | 0.447 | 0.786 |
| E | 49,077-53,071 | 4.5 | 3.57 | 3.27 | 0.45 | 1.31 | 0.499 | 14 | 4 | 0.219 | 0.404 | 0.843 | 1.8 | n/m |
| E | 53,071-56,980 | 11 | 5.77 | 2.79 | 3.51 | 0.03 | 0.795 | 14 | 6.5 | 0 | 1 | 0.698 | 0.9 | n/m |
| E | 56,980-60,838 | 13.5 | 4.69 | 2.49 | 3.56 | 0.04 | 0.871 | 11 | 3 | 0 | 1 | 0.673 | 0.555 | n/m |
| E | 60,838-64,541 | 16.5 | 5.67 | 1.62 | 7.85 | 9.11 | 0.599 | 2 | 1 | 0 | 1 | 0.485 | 2.19 | n/m |

## Representative sequences (robust distance from the run's own segment median over: near_median, speed_median, entry_speed_median, slowed_share, gap_free_median_within_120, boxer_share, run_share, round_share_of_contacts, wall_and_body_per_blow, swings_in_reach_landed_share)

- K1 typical: frames 45,606-49,464 (distance 0.46): boxer 0.676, run 0.109, slowed 0.023, gap 11 MAD 5, rounds 0.481, floor 27, rank 5.58
- K1 furthest: frames 88,703-92,910 (distance 2.49; most apart on run_share, slowed_share, swings_in_reach_landed_share): boxer 0.583, run 0.332, slowed 0.072, gap 11 MAD 5, rounds 0.543, floor 7, rank 5.52
- K1 furthest: frames 33,906-37,654 (distance 1.76; most apart on slowed_share, boxer_share, gap_free_median_within_120): boxer 0.368, run 0, slowed 0.074, gap 8.5 MAD 2.5, rounds 0.209, floor 18, rank 5.67
- K2 typical: frames 4,384-8,382 (distance 0.8): boxer 0.571, run 0.046, slowed 0, gap 14 MAD 5, rounds 0.554, floor 5.5, rank 3.17
- K2 furthest: frames 19,612-23,424 (distance 1.72; most apart on slowed_share, run_share, entry_speed_median): boxer 0.284, run 0.337, slowed 0.472, gap 14 MAD 9.5, rounds 0.494, floor 22, rank 6
- K2 furthest: frames 12,093-15,732 (distance 1.22; most apart on slowed_share, entry_speed_median, boxer_share): boxer 0.387, run 0.157, slowed 0.321, gap 12 MAD 4, rounds 0.535, floor 16.5, rank 5.7
- K3 typical: frames 39,835-43,916 (distance 0.67): boxer 0.541, run 0.037, slowed 0.001, gap 12 MAD 5, rounds 0.371, floor 4.5, rank 3.65
- K3 furthest: frames 70,843-74,542 (distance 6.49; most apart on slowed_share, boxer_share, gap_free_median_within_120): boxer 0.436, run 0.059, slowed 0.338, gap 10 MAD 4, rounds 0.473, floor 12.5, rank 6
- K3 furthest: frames 86,649-91,298 (distance 5.29; most apart on slowed_share, run_share, wall_and_body_per_blow): boxer 0.479, run 0.379, slowed 0.15, gap 9.5 MAD 5.5, rounds 0.548, floor 34, rank 5.99
- A typical: frames 8,679-12,530 (distance 0.66): boxer 0.351, run 0.107, slowed 0.003, gap 11 MAD 4, rounds 0.197, floor 15.5, rank 5.46
- A furthest: frames 4,345-8,679 (distance 1.85; most apart on swings_in_reach_landed_share, boxer_share, wall_and_body_per_blow): boxer 0.203, run 0.145, slowed 0.003, gap 13 MAD 6, rounds 0.316, floor 11.5, rank 5.6
- A furthest: frames 346-4,345 (distance 0.9; most apart on round_share_of_contacts, run_share, near_median): boxer 0.329, run 0.04, slowed 0.013, gap 16 MAD 9, rounds 0.552, floor 4.5, rank 4.43
- D typical: frames 4,334-8,301 (distance 0.39): boxer 0.792, run 0.069, slowed 0.033, gap 14.5 MAD 8, rounds 0.403, floor 10, rank 4.31
- D furthest: frames 15,791-19,798 (distance 4.46; most apart on slowed_share, boxer_share, speed_median): boxer 0.219, run 0.112, slowed 0.242, gap 8 MAD 3, rounds 0.245, floor 21, rank 5.11
- D furthest: frames 12,056-15,791 (distance 1.88; most apart on boxer_share, speed_median, gap_free_median_within_120): boxer 0.368, run 0.278, slowed 0.041, gap 8 MAD 6, rounds 0.293, floor 18, rank 5.48
- E typical: frames 12,243-16,003 (distance 0.42): boxer 0.173, run 0.134, slowed 0.007, gap 12 MAD 6, rounds 0.336, floor 16, rank 4.5
- E furthest: frames 60,838-64,541 (distance 3.95; most apart on speed_median, wall_and_body_per_blow, gap_free_median_within_120): boxer 0, run 1, slowed 0.599, gap 2 MAD 1, rounds 0.485, floor 16.5, rank 5.67
- E furthest: frames 49,077-53,071 (distance 2.81; most apart on speed_median, wall_and_body_per_blow, round_share_of_contacts): boxer 0.219, run 0.404, slowed 0.499, gap 14 MAD 4, rounds 0.843, floor 4.5, rank 3.57

## Effectiveness, kept apart (7.3)

| run | deaths | hp he lost | floor first/last/max | runs (>=10 s alive) | per run: floor max, rank mean, share at rank 6, ended in death |
|---|---|---|---|---|---|
| K1 | 3 | 1539 | [0, 16, 29] | 5 | 16, 3.83, 0.296, D; 29, 5.49, 0.729, D; 25, 5.48, 0.742, -; 22, 5.8, 0.911, D; 16, 5.28, 0.799, - |
| K2 | 0 | 336 | [0, 25, 25] | 1 | 25, 5.22, 0.724, - |
| K3 | 4 | 1554 | [0, 36, 36] | 5 | 18, 4.94, 0.547, D; 23, 5.24, 0.69, D; 12, 4.06, 0.248, D; 26, 5.27, 0.673, D; 36, 5.75, 0.923, - |
| A | 0 | 327 | [0, 19, 19] | 1 | 19, 5.21, 0.534, - |
| D | 1 | 811 | [0, 8, 28] | 2 | 28, 5.0, 0.571, D; 8, 2.38, 0.098, - |
| E | 2 | 1173 | [0, 2, 34] | 3 | 34, 5.09, 0.652, D; 21, 4.97, 0.649, D; 2, 0.93, 0.0, - |
