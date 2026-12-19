# ZETA ZERO: the city witness (exp/zero-recombination)

The Recombination proposal's Phase III-IV (his paste of 2026-12-18; the through line: R* = max over time of the
summed demand, against R = the sum of each part's peak). Phase I, the lease, is build 127 (`ldg`/`stg`, ISA
generation 6; fitted seed 3, setup +0.920 ns, hold +0.101 ns, 17,853 ALMs, 295 blocks, 44 DSP; on his card
2026-12-19).

## His laws (2026-12-19, asked and answered)

- **An inhabitant is a pawn** (TND's pawn kind).
- **It reacts to the player** -- and to nothing else.
- **The city works when all three agree**: eager, horizon and recombined give bit-identical cities on every frame.

## The pawn's law

The city is TND's box city (`games/tnd/citybox.py`, 64 x 64, seed 666142): 4,096 nodes and a TREE, so a route is
unique and a walk along it is a function of time.

- **Walking**: a record (src, dst, t0, leg). At frame t it stands `(t - t0 + 1) // P` steps along the route from src
  to dst; at dst (a leg to where it stands still takes a step) it sets out for `hop(id, leg + 1)`, a hash -- the
  same in every implementation. P = 48 frames a node.
- **Waking**: within R = 2 nodes of the player (tree distance) it wakes and chases him, a node every PC = 16 frames.
- **Sleeping**: past R_OUT = 6 nodes it walks again from where it stands, from that frame, to a new hop.
- The player moves at most a node every Q = 12 frames (the game's law must hold this; a door or a load that moves
  him further is an event that re-files every record -- priced, not hidden).

(P, Q, PC, R, R_OUT are the model's first numbers, to be set from TND's own speeds when the cart is built.)

## The three implementations

| | where a walker lives | what a frame touches |
|---|---|---|
| A eager | stepped every frame | every pawn |
| B horizon | a record + a due frame on a wheel (H9) | the records due now, and the awake |
| C recombined | B, its due lists and the frame's materialized pawns in the lease (`ldg`/`stg`) | as B |

**The horizon is a bound, never an estimate**: a walker at tree distance d > R is next looked at
`max(1, (d - R - 2) * P * Q // (P + Q))` frames on -- both closing at top speed, a step each landing at most every P
(him, Q) frames, two steps of phase slack. A pawn the bound skips cannot have woken. An arrival changes its route but
not its speed, so it is not an event.

## The model (`experiments/zero-city/model.py`)

A and B in numpy, on the real city. Agreement every frame (the awake set: who and where) and every 600 frames the
whole city (B materializes every pawn from its record; it must equal A pawn for pawn). Work: records touched a frame;
the first frame (every record's first look) is the load and reported apart.

**The check can fail**: with the bound made 3x too generous (`--mutate`) A and B part within 60-684 frames whenever
the player moves (when he stands still the bound's speed term for him is spare, and they still agree -- as they
should).

**Results (2026-12-19, 3,600 frames = one minute of play each; every run AGREES, every frame):**

| scenario | pawns | eager: records a frame | horizon: due, worst / mean | awake, max |
|---|---|---|---|---|
| idle | 1,024 | 1,024 | 25 / 2.9 | 64 |
| idle | 65,536 | 65,536 | 1,242 / 199 | 4,639 |
| walk | 1,024 | 1,024 | 41 / 9.0 | 268 |
| walk | 65,536 | 65,536 | 2,510 / 521 | 16,244 |
| rapid | 65,536 | 65,536 | 2,275 / 483 | 9,494 |
| cluster | 65,536 | 65,536 | 1,917 / 257 | 4,670 |
| adversary | 65,536 | 65,536 | 65,439 / 2,055 | 8,420 |

(the full ladder 64 / 256 / 1,024 / 8,192 / 65,536 x five scenarios: all 25 agree;
`~/Workspace/limit/swarm/zero-city-ladder.txt`.)

**Observed.** The horizon's own work -- records falling due -- is 26x under eager at its worst and ~125x on average
at 65,536 walking pawns. What is left is the AWAKE: pawns within reach of him, each stepped every frame in every
implementation. At 65,536 pawns on 4,096 nodes (16 a node) a walk through the city wakes 16,244 -- a crowd the law
itself demands, not the horizon's cost. The adversary (all of them at his door) is the honest boundary: every record
is due at once.

**Supposed.** The horizon solves the city's persistence; the frame's ceiling is set by how many may be awake. That
is H9's own warning ("horizons raise the persistent count, not the frame's ceiling") measured.

**His answers (2026-12-19): yes to both** -- at most 256 awake; the next WAITS WHERE IT STANDS and wakes the first
frame a place frees, nearest first then by identity (past R_OUT a waiting pawn walks on, as the awake do -- mine, the
same rule; his to overturn); and the city at BOTH sizes, TND's 64 x 64 and the same maze at 256 x 256.

**Results with the cap (3,600 frames each; the bare maze -- citybox's snake and backbites, no plazas -- so the routes
are the tree's own; all 50 runs AGREE, awake, waiting and the whole city):**

| city | scenario | pawns | eager a frame | horizon worst / mean | due worst | awake max | waiting max |
|---|---|---|---|---|---|---|---|
| 64 x 64 | walk | 65,536 | 65,536 | 2,432 / 1,189 | 1,233 | 256 | 1,141 |
| 64 x 64 | rapid | 65,536 | 65,536 | 6,286 / 1,643 | 2,795 | 256 | 3,912 |
| 64 x 64 | adversary | 65,536 | 65,536 | 65,536 / 10,092 | 65,439 | 256 | 8,158 |
| 256 x 256 | idle | 65,536 | 65,536 | 831 / 406 | 121 | 256 | 487 |
| 256 x 256 | walk | 65,536 | 65,536 | 380 / 148 | 113 | 256 | 25 |
| 256 x 256 | rapid | 65,536 | 65,536 | 543 / 192 | 235 | 256 | 155 |
| 256 x 256 | cluster | 65,536 | 65,536 | 999 / 480 | 131 | 256 | 643 |
| 256 x 256 | adversary | 65,536 | 65,536 | 65,536 / 21,884 | 65,528 | 256 | 20,151 |

(`~/Workspace/limit/swarm/zero-city-cap-64.txt`, `-256.txt`.)

**Observed.** In the 256 x 256 city a walk among 65,536 pawns touches 380 records in its worst frame and 148 on
average -- 172x and 443x under eager. The cap holds the awake at 256; the WAITING are now the second cost (each is
looked at every frame: who may wake next). The adversary is still every record at once: that frame is the city's
honest limit, and its size is the population.

**Supposed.** On the Pocket the question becomes clocks: a due record is a far read (ldf), a distance (the tree's
ancestor jumps, ~13 steps), a write and a refile; an awake pawn is TND's pawn. The cart prices both.

**First for him to decide** (the law, not the machine):
1. **How many may be awake at once**, and what the rest do when the room is full -- the proposal's 256 local
   candidates / 7+ fully realized. A deterministic queue (nearest first, then by identity) keeps all three equal; a
   pawn that cannot wake must still do something exact (wait where it stands? keep walking?).
2. **The density**: 65,536 pawns in a 64 x 64 city is 16 a node. A 256 x 256 city (the same maze, bigger) is one a
   node.

## Next

1. **The cart** (`carts/witness/` or `games/zero-city/`): the same law in C (`zeta/zcc.py`; `__ldf`/`__stf` exist,
   `__ldg`/`__stg` to add), records in the far memory, three builds A/B/C from one source by a switch. `zeta same`
   on a tape: every named cell, every frame, A against B and C.
2. **Pressure on the Pocket's own budget**: the ladder 64 -> 65,536; the worst frame's fuel and clocks
   (`zeta budget`, `zeta profile`), against the 90% line. The eager reference runs offline where the Pocket cannot.
3. **The ledger's admission**: C's workspace is the vertex cache's VM-phase idle blocks (`zeta ledger`): no block
   added; the fit's ALMs against build 127's.
