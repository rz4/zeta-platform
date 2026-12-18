# TEAR NOT DEMON: INCARNATION
## Engineering the defining kinetic character-action game

**Implementation handoff for Claude Code · 7 December 2026**  
**Repository:** `rz4/zeta-platform` · `tnd/palace`  
**Reference commit:** `38254a60a7a2596371ad30f86e07c760ad7f1bdc`  
**Suggested location:** `games/tnd/docs/TND-INCARNATION.md`  
**Status:** Proposed development program; not an authorization to change validated controls, alter the machine contract, discard legacy layers, or merge unjudged experiments.

## 0. Mandate to the agent

TND is to become the defining implementation of kinetic character action. The goal is not to add another large moveset to a conventional character-action game. The goal is to give the player a body whose movement, force, rhythm, time and contact constitute an expressive language. A fight should be composed in real time, not merely selected from authored sequences. The player should discover useful physical relationships the designer did not explicitly prescribe.

The existing Palace is the instrument, not a prototype to throw away. Its controls, pacing, animations, stance grammar and validated imprints are the foundation. Develop through small, isolated, measured experiments that can be judged on the Pocket. The player decides what feels right; a metric cannot substitute for that judgment.

Read the repository's own instructions first. In particular, `CLAUDE.md`, `docs/research/EXPERIENCE-IMPRINTING.md`, `methods/README.md`, `games/tnd/IMPRINTS.md`, `games/tnd/docs/TND-KINETIC.md`, `TND-DIRECTION.md`, `TND-ASCENSION.md`, `TND-AFTER-ASCENSION.md`, `TND-STYLE.md`, `TND-WORLD-STREAM.md`, the relevant portions of `TND-PORT.md`, and `games/tnd/measure/README.md`. Resolve paths against HEAD. These documents establish precedence over invented details in this proposal. Treat every numeric threshold and new symbol below as provisional unless it is already a machine contract.

**Do not implement the whole proposal in one pass.** Begin with K0 (measurement) and a single K1 experiment. Produce the evidence packet, a playable candidate cart, and a clear decision for the player. Proceed through subsequent gates one at a time. No automatic hardware redesign, migration, control remapping, or acceptance on the player's behalf.

## 1. The design law

A conventional move-centric system is approximately a graph of actions and authored transitions. TND should be a controlled dynamical system with actions as operators on a continuous physical history. This is a distinction of emphasis, not a claim that other games lack momentum or emergent combat.

Let the state at a simulation boundary be:

```text
S = (P, V, heading, steering, elevation, vertical_velocity,
     angular_state, stance, action_phase, support, commitment,
     contact, temporal_state, target, combat_history)
```

A command chooses an operator using the current state. The operator contributes a bounded change in state; it does not overwrite unrelated state simply because another animation begins. The world resolves the change, contact produces consequences, and the result becomes the input to the next action.

```text
intent -> select feasible action -> integrate motion -> resolve contact
       -> transfer consequence -> next support / recovery state
       -> next intent
```

The six dimensions define the scope of expression:

| Dimension | Player control | Consequence |
|---|---|---|
| Space | Distance, direction, elevation, positioning | Reach, angles, escape routes, geometry |
| Momentum | Acceleration, stopping, rotation, falling | Entry force, displacement, follow-through |
| Time | Slow motion, action timing, relative clocks | Repositioning, reading threats, commitment |
| Rhythm | Cadence, pauses, changes in tempo | Pressure, interruption, anticipation |
| Power | Concentration or transfer of force | Magnitude and form of impact |
| Contact | Interaction with bodies and surfaces | Support, rebound, redirection, collisions |

Three disciplines remain: Tank is stillness and alignment; Boxer is cadence and pressure; Run is trajectory and momentum. Their boundaries should be physically meaningful but permeable. A great player can use all three, but mastery need not imply equal use of each.

The central design question for every feature: **What can the player express through the body now that could not be expressed before?** If the answer is only more damage, more animation, a new button combination, or a larger number, reconsider the feature.

### Non-goals

- No realism for its own sake, full rigid-body engine, skeleton simulation on the FPGA, or indiscriminate conservation of energy. Supernatural motion is intentional; it must remain internally intelligible.
- No hidden universal stamina tax, forced variety quota, or blanket removal of invulnerable transitions. The pogo and other expressive discoveries are reference behaviors, not bugs merely because they are powerful.
- No animation-driven loss of control; no arbitrary cooldown added to conceal a bad physical interaction.
- No compulsory rhythm-game timing grid. Music follows the performance's arrangement and intensity while the record retains its own tempo.
- No neural network in the frame loop. Reciprocity begins as a deterministic, inspectable system; agent analysis can remain off-device.
- No claim of historical priority without a separate comparative study of existing games.

## 2. Baseline, contracts and resource discipline

The reference commit reports 445 collected TND tests, 57 passing style/music tests with three skipped, and two pre-existing shelf failures (tear and hall). Collection is not execution. The commit also reports the definitive Palace builds byte-identically to the card cart and every other layer remains byte-identical after relocation. Re-establish the actual facts at HEAD before editing.

`CLAUDE.md` states the frame contract is **864,000 clocks at 60 Hz**. Use the checked-out machine law and applicable hardware generation to confirm it. Earlier 720,000-clock figures from discussion are not authoritative. The December 3 world-streaming document records a busy frame at 87%, only seven free DMEM words in that card build, and 64 MiB of far memory. These are historical measurements, not present capacity estimates.

The generator is roughly 1.2 MB of source at the reference commit. Do not enlarge it indiscriminately. Prefer existing fields, existing motion/pose paths, fixed tables, phase-local scratch, bounded loops and host-side analysis. If modularization is necessary, perform it separately, and verify semantic identity before introducing mechanics. The plan to prune historical layers is a separate decision requiring the player's approval; until then preserve layers 0–14 and the default full cart exactly (`TND_LAYER=9` is the default, not a judged layer).

### K0: baseline deliverables

1. Record HEAD, dirty state, generator and tool versions, hardware build, layer, build flags, cartridge hash, body bake hash, card-file hashes, and availability of local assets. Never overwrite the player's actual card or save.
2. Rebuild the current definitive Palace using `games/tnd/build_palace.sh` with the flags that match the intended hardware. The script clears `TND_*` flags except those it explicitly preserves: do not assume passing an experiment flag to the wrapper works. Establish a separate reproducible candidate-build entry point or extend the wrapper deliberately and test its default behavior. `TND_EDGEPAL=1` is for build 110 and later according to the script; verify the selected generation. If recorded music, body bakes or tapes are absent, state the blocker and make a clearly labelled substitute baseline; do not claim card equivalence.
3. Run the relevant test suite, capture existing failures, and preserve the baseline hashes for all judged layers and the full cart. Use `same_layers.sh` after checking its actual path and usage. Do not mask failing tests to make a green summary.
4. Establish baseline resource ledgers: IMEM per overlay, DMEM by persistent/transient region, far-memory assets and mover use, object/geometry limits, sound/SD usage, measured worst frame and its breakdown, and frame counts by mode. Use `zeta budget`, `zeta profile`, and the local massacre/meter tools as appropriate; check command help and current tool names first.
5. Gather the December 2 reference tape (floor 35), the November 25–26 pogo tapes, at least one recent definitive Palace tape, and new deterministic Crucible fixtures. If unavailable, request them or use synthetic fixtures labelled as such. Do not invent tapes or replay observations.
6. Validate replay against the correct cart and card contents. Existing tapes can compare unchanged branches and local state prefixes; after intended behavior changes, divergence is expected and must be attributed rather than suppressed.

### Resource gates

| Item | Rule |
|---|---|
| Frame time | No frame may exceed the machine's hard limit. Report measured maximum, p95, p99, and context of the maximum; empirical samples are not a proof of all possible states. |
| Headroom | Proposed target: at most 90% of frame budget in defined stress fixtures, preferably below 85%. If baseline already exceeds the target, isolate the cause and do not silently loosen the gate. |
| Memory | No overlap, unbounded allocation, or growth beyond an audited region. Report incremental words used by each experiment. |
| Determinism | Fixed-point or integer operations with defined overflow, rounding, saturation and tie order; no host wall clock, nondeterministic iteration or external latency in simulation decisions. |
| Hardware | A spec-first extension requires conformance witnesses, cross/suite checks and four-corner fit. A successful simulation is not a fitted hardware claim. |
| Legacy carts | Non-target layer and full-cart byte identity; no exception unless separately approved. |
| Presentation | No extra cost of high-frequency telemetry on the shipping path unless measured and justified. Prefer reconstruction from tapes off-device. |

## 3. K1 — Kinetic continuity

### K1a. Inventory and observe

Find the actual named cells and routines for movement, stance changes, steering/body headings, altitude, acceleration, landing, aerial attacks, slow time, contact and recovery. Produce a map of who writes each cell and why. Audit resets of velocity or phase at state boundaries. Distinguish purposeful stops from representational resets.

Use `games/tnd/observe.py`, the SDK's `zeta same` / `zeta reads`, existing symbol tools and tape decoding. Build a host-side transition trace with frame, input, action before/after, stance before/after, velocity/elevation before/after and contact reason. No new simulation fields required for this substep.

Output a transition graph annotated with observed counts, mean entry/exit speeds, unexplained losses, neutral returns and the active time domain. Where symbols cannot distinguish a transition, label it ambiguous instead of guessing.

### K1b. One meaningful carry

Select the largest *unintended*, player-relevant discontinuity supported by the trace. Candidate: the transition from Run momentum into a committed Boxer follow-through. Inspect the existing carry handoff before changing it; if it already works, choose another transition rather than duplicating it.

Implement a bounded carry in a single existing transition. Preserve input meaning and the pre-existing move's animation and damage at first. Use a table or simple fixed-point multiplier to transfer only the appropriate component of motion, with explicit caps and stop conditions. An example policy, not a mandatory equation:

```text
entry_velocity = project(previous_velocity, permitted_direction)
carry = clamp(entry_velocity * carry_fraction, -carry_cap, carry_cap)
next_velocity = existing_move_velocity + permitted_carry
```

The same action from a stand and from a run should remain recognizable as the same action, while the running entry has a meaningful physical consequence. A deliberate Tank plant can remove momentum: continuity means accountable transformation, not perpetual sliding.

Add a default-off experimental switch for this change. Verify off means baseline bytes (or document why a changed generator CRC precludes identical bytes, then compare payload and behavior with the existing contract; do not waive the full-cart contract). Ensure the non-Palace branches retain their old bytes. Compare paired trials in the Crucible: idle entry, walk entry, run entry, reverse entry, contact interrupted, slow time, and wall-adjacent entry. Preserve the existing pogo behavior in its dedicated fixture.

**Gate:** Player can intentionally carry or arrest motion; the movement is visibly readable; no unexplained teleport, unintended skating, camera pop, input latency, wall penetration or degraded known combo. Stop after this first playable experiment and present its evidence for judgment.

### K1c. Generalize after acceptance

Only after K1b, extend the same grammar to selected transitions: jump-to-dive, landing-to-slide, slide-to-recovery, aerial launch-to-pursuit, and stance-to-stance changes. Use one shared representation for inherited fields where it genuinely saves code. Do not add special cases without evidence that a common operator is insufficient.

## 4. K2 — Embodiment, support and expressive recovery

Recovery is where the player directs what remains of the previous action. Introduce a compact support/commitment model, derived from existing state whenever possible. Candidate support states: planted, stepping, airborne, rolling, sliding and reeling. Candidate commitment is a small bounded scalar or enum, not a new continuous physics engine. Establish its actual word cost before allocating it.

Keep the existing control layout. Use movement intent during an existing recovery to select physically feasible outcomes, only where it does not conflict with an established input. Any ambiguous control interpretation belongs to the player.

| Recovery family | What it preserves | What it gives up |
|---|---|---|
| Plant | Alignment and control | Translational momentum |
| Roll / handspring | Selected momentum and continuity | Immediate precision |
| Follow-through | Rotation or directed carry | Some freedom to reverse |
| Rebound | Redirected support impulse | Original trajectory |
| Settle | Predictable neutral state | Momentum-dependent opportunity |

Implementation order: derive support state in the trace; add one recovery choice; validate its physical and animation continuity; then consider a second. Do not mandate that every attack supports every recovery.

Use the existing body kit (`games/tnd/body/`) and baked clips. Pose interpolation, contact frames and support footprints must be audited against the same motion the simulation produces. New poses must not silently replace tuned clips. If a visual foot plant cannot match motion, prefer correcting the physical/visual agreement over adding a misleading animation.

**Experiments:** landing at three speeds, stopped and moving contact, direction reversal, interrupted recovery, repeated floor contacts, transitions during slow time. Look for stable transitions rather than uncontrolled state growth. No global recovery-time inflation.

**Gate:** A player can recover from the same attack in at least two meaningfully different, intelligible ways, without weakening the previously approved control response or forcing a new input.

## 5. K3 — Contact as the common causal language

Current style tests cover body-to-body impacts, wall impacts, slide carry/grind, aerial redirection, downed targets and distinct hit reactions. Build on those mechanisms rather than inventing another collision subsystem.

### Logical contact record

```text
ContactEvent = {
  frame, source_id, target_id_or_surface,
  action_id, contact_kind, hit_region,
  direction, bounded_magnitude, relative_motion,
  flags, time_domain
}
```

This is a logical interface, not a requirement to store all fields persistently. A record can be transient registers/scratch or a host reconstruction. Only materialize the minimum fields that genuinely need to cross a system boundary. Determine which current systems already share an event and remove redundant decisions incrementally.

Separate authored intent from physical consequence. A light jab should not become a devastating blow from irrelevant residual velocity. Each action has bounded physical affordances: force orientation, transfer cap, allowed support and relevant approach component. The magnitude may depend on approach motion, leverage, contact normal and resistance. Fixed-point saturating arithmetic, explicit rounding and stable entity order are required.

```text
J = clamp(base_action_impulse + permitted_approach_contribution,
          action_minimum, action_maximum)
response = resolve(J, contact_direction, support, target_resistance)
```

Begin with one existing impact family. Confirm that damage, displacement, reaction pose, audio, camera, hit-stop and visual effects agree about what occurred. Derived effects may have different scales; none should invent a second unrelated impact. Cosmetic events must not recursively produce damage.

### Bounded contact solver

- Stable actor/surface IDs and explicit tie breaking. Define whether a particular contact can repeat within a frame or action phase.
- Reuse the current broad-phase and active-body limits. Do not introduce unbounded all-pairs cascades or additional mover requests per contact.
- Resolve primary contacts, then bounded secondary transfer using a fixed ordering; make overflow behavior explicit and measurable. A proposed initial limit is one secondary hop per source event, subject to compatibility with current behavior.
- Guard against divide-by-zero, signed overflow, repeated overlap damage, tunneling, contact chatter, and accumulated displacement through walls.
- Distinguish ordinary contact (a soft thud or separation) from damaging contact; preserve existing down/reel/get-up semantics.
- Maintain the player's and world's time rules. Hit-stop and slow motion must not cause a contact to be processed twice or lost.

**Gate:** A run approach, landing or body redirect can create a new chain of physically consistent consequences, and the player can reproduce it deliberately. Stress the maximum active population in a corner with multiple simultaneous contacts and show the cycle ledger. The same seed and inputs must give the same ordered contact outcomes.

## 6. K4 — Composition instead of a larger move list

Design around primitive relationships rather than authored cinematic combos. The current stances and controls are the vocabulary. The existing move remains a legitimate authored action; a physical operator adds the conditions under which it changes the next opportunity.

A compact move descriptor, if warranted by the existing generator and Ascension work, can encode:

```text
required support; allowed phase; intent; existing clip;
transfer policy; contact profile; recovery choices;
clock policy; style tag; presentation event
```

Do not introduce a generic interpreter merely for architectural neatness. A table is appropriate when it eliminates repeated emitted code and preserves frame cost. If the shared interpreter is slower or larger, retain specialized code and a common host-side schema.

Use the Crucible as a laboratory with controllable initial body positions, support, opponent types, and walls, plus resettable seed and input visualization. Add scenarios only if existing setup cannot express the experiment. Prefer an offline scripted search of short legal input sequences around interesting states to discover previously undocumented chains. Use deterministic enumeration or recorded PRNG seeds and strict trial bounds. Rank candidates by observable physical novelty and feasibility, not damage alone. The player must validate that a discovery is fun and reproducible.

Candidate discoveries to investigate (not scripted sequences to force):

| Family | Relationship to test |
|---|---|
| Arrest and release | Run energy becomes a planted attack or a deliberate stop |
| Counter-trajectory | A body redirected across another trajectory opens a new approach |
| Aerial relay | Launch, pursuit, airborne redirect and landing share a causal path |
| Surface exchange | Wall or floor contact changes the next available movement |
| Cadence change | A deliberate interruption changes pressure without requiring a new button |
| Time composition | Personal time allows redirection while world-time threats retain continuity |

Use the already discovered pogo as the positive control for emergence. Avoid a universal anti-repeat penalty. If a loop trivializes all resistance, introduce a readable contextual challenge or adjust a specific causal rule only with the player's approval. Strong expressive loops should remain valid somewhere in the game.

**Gate:** Produce at least one new player-validated interaction whose complete sequence was not explicitly authored. Record the inputs, physical explanation, reproducibility and performance cost. It is not an imprint until the player accepts it.

## 7. K5 — Fighting signatures and style as measurement

A style grade is not a fighting identity. Keep the existing rank while developing an independent measurement system off-device. The same SSS grade should be achievable through distinct physical languages. Begin by reconstructing features from tapes and the actual named simulation state. Avoid using animation IDs or button counts as the only proxy for physical expression.

### 7.1 Feature ledger

| Dimension | Candidate observations | Confounds to control |
|---|---|---|
| Space | Approach angles, distance bands, elevation use, wall-relative routing, deliberate repositioning | Arena size, enemy density, spawn pattern |
| Momentum | Entry speed at contact, retained/projected velocity, intentional stops, redirects | Stance availability and motion caps |
| Time | Slow-time fraction, timing of entry/exit, successful threat evasion, personal/world-time relation | Idle time, hit-stop, floor transitions |
| Rhythm | Inter-contact intervals, repeated motifs, cadence interruption and resumption | Music tempo, action duration, missed attacks |
| Power | Contact magnitude distribution, force conversion, damage per valid opportunity | Rank multipliers, enemy health, floor scaling |
| Contact | Contact chains, body-to-body and surface transfer, support changes | Geometry, target availability, repeated overlap events |

Report denominators and time domains. Count only active combat where appropriate. Normalize by comparable enemy and arena opportunities, not by an arbitrary global maximum. Report raw measurements alongside any normalized vector. Missing opportunities mean unavailable measurements, not low skill.

Use rolling segments as well as whole runs. A player may switch between signatures when the situation changes. A signature is a descriptive vector or distribution, not a class selection, personality inference, or hidden score. Do not infer intention from a tape alone; player commentary is separate evidence.

### 7.2 Rhythm analysis

Start from successful contact intervals measured in personal time. Distinguish intentional pauses and transitions from engine-induced freezes. Compare local periodicity, recurring short/long motifs, and deviation from the player's own recent cadence. Do not require the soundtrack's BPM. A repeated phrase followed by a deliberate break and return is a candidate rhythmic pattern; test against random mashing, identical repeated inputs and alternate play styles.

A simple initial host measure is the robust median inter-contact interval and median absolute deviation over a sufficiently populated window. More advanced motif analysis is justified only if it distinguishes observed examples and survives repeated runs. Never reward a fabricated beat that does not correspond to successful in-game action.

### 7.3 Effectiveness, expression and signature

- Effectiveness: survival, damage delivered/received, floor progress, and recovery from danger.
- Expression: context-sensitive use of available physical affordances, not compulsory diversity. Compare successful opportunities to opportunities actually offered.
- Signature: the distribution of physical choices and transitions conditioned on comparable situations.

Keep these separate. A player who is still learning may have a recognizable signature. A minimalist expert may be highly expressive. Repeated use of a strong technique may be legitimate mastery.

Do not change the live style formula during initial analysis. Once the player approves an offline measure, run a shadow score on tapes and ask whether it recognizes the player's definition of style. Only then consider the cheapest meaningful live statistic, behind a feature switch. Use the existing card record/versioning infrastructure if persistence becomes necessary; migrate or retain the old score safely and do not erase records as a side effect.

### 7.4 Evidence and presentation

Build a host report with the six-dimensional signature, transition graph, timeline, representative sequences and comparable-run differences. Pin the cart hash and card dependencies. An optional future in-game results page can show a concise signature after a run; do not consume fight-frame resources for a speculative dashboard.

**Gate:** Demonstrate that two different viable approaches can be distinguished without conflating the difference with performance. Repeated runs by the same player in comparable scenarios should be more stable than raw floor-dependent counts. No unsupported claims about identity or intent. If only one player is available, label the result within-player, not a population finding.

## 8. K6 — Resistance, enemy ecology and architecture

The body gains meaning through resistance. Enemy types should differ in physical affordances, not merely in HP and damage. Build from the current waiting/surge pressure system, down/reel/get-up states, existing double and Judgment floors. Preserve readable tells, ordinary contact, and the current personal-time rules.

| Archetype | Physical property | Counterplay | Failure mode to avoid |
|---|---|---|---|
| Anchor | Strong support; directional stability | Approach from a different angle, break support, redirect | Arbitrary immunity to favorite moves |
| Pursuer | Sustained motion and interception | Arrest, sidestep, use its trajectory | Off-screen unavoidable attacks |
| Counterfighter | Reacts to observable commitments | Delay, change cadence, feint via movement | Reading unexpressed controller inputs |
| Acrobat | Variable support/elevation | Intercept or redirect in the air | Permanently inaccessible enemy |
| Swarm | Shared spacing and pressure | Manage space, chain contacts, use geometry | Unbounded simultaneous collision work |
| Mirror | Recognizable physical motifs | Break your own recurring pattern | Omniscience or perfect copying |
| Tyrant | Several physical disciplines | Compose existing techniques | Inflated health with no new physical problem |

These are proposals, not a requirement to add seven models or increase active population. Start with one archetype by changing behavior and physical parameters of a current body. Compare it with the unchanged version. Enemy reaction depends on information the world law exposes, not future inputs. Bounded observation of recent action/contact history is allowed; it must be deterministic and fair.

### 8.1 The arena as a physical instrument

Create small spaces with one dominant affordance and one escape route: parallel walls for lateral redirection; a shallow height change for elevation transfer; an open center for momentum; a narrow passage for controlled contact. Reuse geometry and current rendering paths. Do not add a large streaming dependency to the first experiment. Every obstacle must be readable at Pocket resolution and have a coherent collision surface.

The larger Palace may eventually use streamed districts and persistent state, as proposed in `TND-WORLD-STREAM.md`. Treat this as a separate capacity problem. Stage new kinetic spaces in the Crucible or existing plaza before assuming the world-streaming design is implemented. Profile dense geometry independently of busy combat.

### 8.2 Difficulty as a change in the conversation

Introduce more simultaneous physical questions as the player advances, not only faster attacks. A player who relies on a pogo should encounter situations where elevation, trajectory or space matters differently, without invalidating the pogo everywhere. A Tank specialist should find deliberate stability as legitimate as continuous movement.

**Gate:** At least two physical strategies can defeat the new enemy; its property is observable and its response reproducible. Existing reference encounters remain available unchanged. Test every new arena at maximum current population, with effects and music enabled where assets permit.

## 9. K7 — Reciprocity and the world that learns to resist

The reciprocal system is not a replacement for authored encounter design. It is a deterministic director that selects among authored, bounded encounter affordances according to observed play. Its purpose is to help the player explore their physical language, not to defeat them, manipulate engagement, or claim to understand their private intent.

### 9.1 Three levels of implementation

1. **Offline analyst:** reconstruct an accepted tape, extract features, identify recurring successful approaches and underused *available* affordances. Return observations, uncertainty, and suggested scenarios. This requires no device changes.
2. **Deterministic candidate director:** generate a small set of encounter descriptors from a versioned profile and seed. A descriptor is chosen between floors or at an existing safe transition. It specifies only supported parameters: enemy mix, bounded physical traits, approved arena ID and pressure pattern. The default Palace director remains the control.
3. **Persistent reciprocal Palace:** after player approval, persist only the minimal director state needed for consistency across sessions. Version, checksum and include it in replay dependencies. Give the player a fixed-seed/director-off mode and a clear reset. No silent changes to prior records or to the physical laws.

### 9.2 Selection policy

```text
profile = summarize(observed_combat, comparable_opportunities)
candidates = enumerate_approved_encounters(seed, progression_band)
for each candidate in stable order:
    score = opportunity_for_expression(profile, candidate)
          + appropriate_resistance(profile, candidate)
          - repetition_cost(candidate, recent_encounters)
          - unfairness_or_budget_risk(candidate)
select highest valid candidate; break ties by stable ID
```

This is a specification sketch. Begin with a tiny integer policy and no learning model. Every term must be interpretable in terms of existing game state. The system must sometimes offer familiar strengths, sometimes optional unfamiliar affordances, and never punish a player merely for having a recognizable style. Do not change an enemy's physical properties mid-exchange to counter the player.

Record profile version, initial profile, director state, encounter choices, seeds, cart and relevant card hashes. If adaptation uses any external artifact, that artifact becomes a replay dependency. Agent-produced encounters are data that must be validated against the same schema and budgets as authored encounters; no arbitrary generated code in the live game loop.

### 9.3 Paired evaluation

Compare fixed and reciprocal runs from equivalent progression bands, counterbalance the order, and collect the player's own verdict. Measure survival, diversity of viable responses, changes in physical choices, and whether the player recognizes why the world pushes back. A higher death rate is not evidence of better reciprocity. A new encounter that the player dislikes is a rejection, even if it raises a metric.

**Gate:** With the same initial director state, seed, cartridge and inputs, replay must reproduce the same choices exactly. The adaptive mode provides a new recognizable challenge without a budget regression, unfair response or forced style. The player explicitly accepts it before it becomes the default.

## 10. Presentation: one physical event, one perceptual truth

Coordinate this with `TND-STYLE.md` (THE SET), rather than launching a competing audio or aesthetic overhaul. Every important event should be expressed coherently through body motion, camera, sound, light, hit-stop and the world. The game is a performance whose player drives the mix, not a rhythm game that makes the player follow the record.

- **Contact:** derive immediate accents from the shared event, with bounded amplitude/duration and stable ordering. Audible light, heavy and surface contacts must be distinct. Reuse the current mixer and effect paths. No compulsory quantization of impacts to the song grid.
- **Camera:** preserve steering/body heading independence and the seamless lens. A motion-dependent push, recoil or settling movement must not obscure a tell or corrupt targeting. Reuse springs and caps; avoid combining several simultaneous shocks without a defined clamp.
- **Animation:** feet and contact pose should communicate support and physical history. Preserve the approved new body and baked clips. Change one pose family at a time, with frame-by-frame audit and Pocket judgment.
- **Music:** the proposal for independently mixed stems is not assumed implemented. Measure voices, bytes per frame, card scheduling and fallback first; do not add stem traffic to the first kinetic experiment. Keep real music smooth. Contact accents and arrangement changes are independent of the song's immutable tempo.
- **Visual consequences:** keep them stylized and coherent with rank, contact and trajectory. Do not spend the frame budget on effects that communicate nothing new. Fixed pools and explicit overflow; old effects can be discarded according to existing rules, not nondeterministic allocation.

Aesthetic decisions are subordinate to readable control. No simulated force should become invisible because the presentation is busy. Conversely, no presentation effect should falsely imply a physical affordance that does not exist.

## 11. Verification protocol

Use four different forms of proof; do not conflate them.

| Proof | Question | Evidence |
|---|---|---|
| Semantic | Does this mechanic follow its rules? | Deterministic fixtures and exact state assertions |
| Preservation | Did unrelated established behavior survive? | Legacy hashes, unchanged fixture traces, named-cell comparisons |
| Machine | Does it run under the real Zeta contract? | Maximum observed frame cost, cross/suite, hardware fit if changed, Pocket run |
| Experience | Is this physical possibility desirable? | Player judgment, observed play, accepted/rejected experiment record |

### Fixture matrix (extend existing tests rather than duplicating coverage)

- Known reference behaviors: two headings; X count/Y finish; held-button slow time; precise targeting; locked tangent run; pogo; wall slam/grind; body transfer; current save/menu/Crucible semantics.
- Transition pairs: stopped/moving, positive/reverse direction, each relevant stance, airborne/grounded, different elevations, contact/no-contact, interrupted action and recovery. Assert expected preserved fields as well as changed fields.
- Time: normal, slowed, hit-stop, transitions across clocks; monotonic event ordering; no duplicated contact, no extra forced input latency, no indefinite world stop.
- Numerical: fixed-point extremes, saturation, zero relative velocity, equal target distances, simultaneous contact, overflow policy and stable order.
- Stress: full active roster, walls, dense effects, maximum object list, music and card activity where applicable; prolonged scripted replay to reveal accumulation and state leaks.
- Persistence: record compatibility, director off, deterministic fresh/reset profile, card unavailable or delayed, valid replay dependencies.

Use `zeta same` for semantics-preserving changes and traces restricted to relevant states for intended mechanic changes. A single divergence does not mean the change failed; find the earliest intended difference and verify that subsequent consequences follow from it. Do not simply ignore differing fields globally. Use a separate fresh replay of each candidate to prove its own repeatability. For render-only changes, compare simulation state independently of pictures; for refactors, compare pictures where relevant.

For hardware changes, extend the Python law first, implement witness carts including a disabled-feature failure and clipper path where relevant, run cross and suite, and obtain the actual four-corner fit for the branch. The Pocket is the final experiential test. Do not report unperformed checks as passed.

## 12. Experiment record and review cadence

Use the current experiment JSON schema and conventions; do not create a conflicting second registry. Map the following information into that schema or add a clearly versioned extension only if necessary:

```yaml
experiment: K1b-example
status: candidate
baseline_commit: <actual SHA>
baseline_cart: <actual digest>
candidate_commit: <actual SHA or working-tree manifest>
candidate_cart: <actual digest>
hypothesis: preserving a bounded approach component creates deliberate follow-through
changed_factor: one existing transition
fixed_factors: controls, clip, damage, enemy, arena, clocks
inputs_and_card_dependencies: <actual fixtures, tapes, hashes>
observed: <counts, frames, trace differences>
interpretation: <what those observations suggest>
player_words: <verbatim judgment, or not yet judged>
verification: <commands and actual results>
resource_delta: <IMEM, DMEM, frame, far memory, objects, audio/SD>
known_failures: <actual failures and blockers>
rollback: <flag, cart, commit or patch>
verdict: pending
```

Keep observations, interpretation and player statements separate. Record rejected experiments in `games/tnd/experiments/REJECTED.md`; a rejected feature must not reappear under a new name without addressing the rejection. For a kept feature, link the experiment and tape to an entry in `games/tnd/IMPRINTS.md` only after the player's decision.

Each gate should produce a concise review packet: the physical problem, before/after behavior, how to reproduce it on the Pocket, key trace evidence, resource cost, failures, and the exact question for the player. Archive the baseline and candidate carts so comparison is possible. The player should be able to choose keep, tune, reject, or investigate.

## 13. Execution roadmap and dependencies

| Gate | Work | Blocking dependency | Exit evidence |
|---|---|---|---|
| K0 | Baseline, symbol map, fixtures, headroom | Correct cart/assets/tapes or explicitly labelled substitutes | Reproducible baseline and ledger |
| K1 | One carry, then accepted continuity operators | K0 | Intentional preservation/arrest of momentum |
| K2 | Support and recovery choices | Accepted K1 transition | Two intelligible recoveries from one action |
| K3 | Contact consequences and shared event | K0/K1; K2 where needed | Reproducible bounded chain and cost |
| K4 | Composable interactions and discovery | K1–K3 accepted pieces | Player-discovered interaction |
| K5 | Offline signatures, optional shadow/live score | K0 tapes; later gates improve features | Distinct valid approaches recognized |
| K6 | Physical enemy and arena resistance | K3/K4 accepted affordances | Multiple viable answers to a readable challenge |
| K7 | Reciprocal director and replay-safe persistence | K5/K6 validated | Reproducible, accepted adaptive encounter |

K5 offline work may proceed alongside early mechanics after K0; it must not require a live game change. K3 may be split around K2 if the current contact model already supports the experiment. Do not confuse these conceptual phases with repository `TND_LAYER` values. The Palace remains layer 15; other layers keep their standing contract.

### Immediate work order for Claude

1. Inspect HEAD and report any changes since the reference commit. Read repository contracts and previous imprints. Identify whether modularization/legacy pruning has since been approved; do not assume it.
2. Establish the K0 baseline and locate current motion/stance/contact symbols and write sites. Verify resources, known failures and asset/tape availability.
3. Generate a host-side transition trace for available tapes and deterministic Crucible scenarios. Select one unintended discontinuity supported by the evidence. If none is supported, report that finding and propose a new controlled experiment rather than invent a fault.
4. Implement one default-off K1b candidate using the existing generator and test conventions. Isolate it to Palace. Preserve the input layout and existing tuned presentation.
5. Run applicable tests, same-layer comparisons, replay comparisons, stress/profile checks and cross checks. Do not change the hardware for this candidate unless a separate proposal and approval establish that it is necessary.
6. Build a candidate cart for the appropriate hardware if local assets are available. Record exact instructions to reproduce the test and provide a review packet. Stop at the player-judgment gate; do not proceed to K2 until the decision is made.

## 14. Definition of success

INCARNATION succeeds when the player can intentionally manipulate physical history, when recovery is itself expressive, when contacts create new possibilities, when distinct fighting styles can be recognized without ranking one as universally superior, and when the Palace offers intelligible resistance to that physical language. It must achieve those goals on the actual Zeta machine, under the deterministic replay contract, without sacrificing the experience the player has already approved.

The long-term test is not the number of moves or polygons. Give two experienced players the same body, the same encounter and the same controls. If each can solve the encounter in a physically recognizable way, and the machine can reconstruct the difference, TND has acquired the defining property of kinetic character action.

**Character action is the mastery of a character's abilities. Kinetic character action is the mastery of a character's physical existence.**

## Source anchors for the agent

The following are pinned to the reference commit so the baseline can be distinguished from later changes. Read current HEAD equivalents as well.

- [Repository instructions](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/CLAUDE.md)
- [Reference commit](https://github.com/rz4/zeta-platform/commit/38254a60a7a2596371ad30f86e07c760ad7f1bdc)
- [Definitive Palace commit](https://github.com/rz4/zeta-platform/commit/27e346b54b77b0833111a36beeb02c0827b5dc68)
- [Validated experience imprints](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/games/tnd/IMPRINTS.md)
- [Kinetic philosophy](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/games/tnd/docs/TND-KINETIC.md)
- [Ascension](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/games/tnd/docs/TND-ASCENSION.md)
- [After Ascension](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/games/tnd/docs/TND-AFTER-ASCENSION.md)
- [THE SET](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/games/tnd/docs/TND-STYLE.md)
- [World-streaming plan and measurements](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/games/tnd/docs/TND-WORLD-STREAM.md)
- [Style tests](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/games/tnd/tests/test_tnd_style.py)
- [Measurement instruments](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/games/tnd/measure/README.md)
- [Palace build script](https://github.com/rz4/zeta-platform/blob/38254a60a7a2596371ad30f86e07c760ad7f1bdc/games/tnd/build_palace.sh)

This proposal was prepared from selected source, tests, design documents and commit metadata, not from an independently compiled cartridge or new hardware measurements. Implementation details and provisional thresholds must be reconciled against the current repository and the player's judgment.
