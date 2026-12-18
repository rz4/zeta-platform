# TEAR NOT DEMON — LENS
## Kinetic cinematography: implementation proposal for Claude Code

**Status:** proposed; not implemented or approved for the Pocket.  
**Baseline:** `tnd/palace`, commit `bbd28dd1f2cede4e12d4438fcdc17330e2425410` (2026-12-07).  
**Target:** Zeta / Analogue Pocket, 60 Hz.  
**Relationship:** INCARNATION defines the player's physical language; GENESIS defines opposing bodies; LENS makes the relationship between them intelligible.  
**Destination:** `games/tnd/docs/TND-LENS.md`.

## 0. The direction

The player should be the choreographer without becoming the cameraman.

The camera is not an observer standing outside the fight. It is the means by which the player inhabits the body, estimates trajectories, judges contact and anticipates consequences. A cinematic image is valuable when it is the natural result of playing well, rather than a reward that takes control away.

TND already contains the foundations: a shoulder-, stance-, action- and time-dependent lens, a predictive landing view, a close execution composition, a continuous spring and a simulation that reacts to visibility. Do not replace these with a generic third-person camera. Refine their grammar and make their interaction explicit.

The target experience is close, grounded and intimate on foot; expansive enough to read a fast trajectory; precise during gunplay; violently expressive at contact; and continuous throughout. The lens should have the economy of movement of the fighter. The streets, venues and bodies should feel like a single scene, not a succession of camera presets.

The camera must remain playable on the Pocket's 320 × 288 display. Favor silhouette, negative space and decisive composition over filmic effects that consume pixels, obscure contact or increase latency. The character's back remains his face. Follow THE SET's urban, musical and psychological direction rather than generic Gothic spectacle.

## 1. Start from the actual repository

Before editing, read `CLAUDE.md`, `games/tnd/docs/TND-PORT.md`, `TND-KINETIC.md`, `TND-DIRECTION.md`, `TND-STYLE.md`, `TND-ASCENSION.md`, `TND-AFTER-ASCENSION.md`, `games/tnd/IMPRINTS.md`, `games/tnd/experiments/REJECTED.md`, `games/tnd/measure/README.md`, and `docs/research/EXPERIENCE-IMPRINTING.md`. Read INCARNATION and GENESIS if present. Resolve discrepancies in favor of the latest approved player decision and current source, not the wording of this proposal.

The pinned baseline has a single Palace generator. Layers 0–14 have been retired; do not revive the obsolete contract to rebuild all layers. Preserve `games/tnd/tnd.zol`, the retired hashes and the pinned tag. For an allegedly behavior-preserving source change, use `games/tnd/measure/same_palace.py` and the repository's actual build conventions. A generator CRC change is not itself proof of gameplay change, but affects the compatibility of the title film. Account for this explicitly.

### 1.1 What is present

The following source ranges are from the pinned commit; locate symbols again in the working checkout.

| Component | Source / observation | Consequence |
|---|---|---|
| State grammar | `gen_tnd.py` 11083–11316: base yaw, latch, lock, aim, aerial landing, stance distance and shoulder, slow focus | Existing behavior is the reference grammar. |
| Strafe gun lens | `SHC`, `SHW`; aim-aligned shoulder; entry in 8 frames, exit in 32 | Protect line of fire and player facing on release. |
| Aerial framing | `LNDON`, `LNDX`, `LNDZ`, `LS2`, `AIR_SH` | Inner-turn positioning and prospective landing are design imprints. |
| Collision | approximately 11404–11492 and 11824–11923; wall and arena probes, offsets and re-aim | Existing safety rules need measurement, not wholesale replacement. |
| C1 spring | 11998–12067; `SM_O`, `SM_V`, `SM_A`, `SM_AV`, `SEAM_W=0.3`, `SEAM_W_LOCK=0.6` | Local offsets and wrapped angles; lock stiffens response. |
| Shake | 12069–12075; alternating world-X offset during hitstop | Candidate for replacement by bounded contact-oriented motion. |
| THERE | 12076–12102; 0.70 ground-distance share, easing out in air | Preserve intimate framing and aerial clearance. |
| Experimental fight camera | `TND_FCAM=1`, 12103 onward; fixed stand that turns and relocates | Experimental, not the default. Do not silently enable. |
| Execution lens | 12295–12355; stand and yaw/pitch interpolation; `EXW` | Final camera stage can modify the result after C1. |
| Camera coupling | C1 notes 12031 onward; visibility and attack token logic near 16472; visual culling around 13044 | Camera is part of gameplay. Cosmetic changes are not presumed cosmetic. |

The December 2 execution tape exposed turns up to 72 degrees in a single frame before the dedicated execution smoothing. C1 later exposed a different problem: a trailing camera caused a chosen body to spend more time at the edge of the glass, changing enemy behavior. The lock spring was stiffened in response. These are actual historical observations recorded in the repository, not benchmarks to assume for the current build.

The existing Boxer aiming regression tests shot direction and a particular unlock transition (maximum yaw delta below 3°/frame); the Run execution test checks lens blend release and facing alignment. They are useful but not global camera guarantees. Read them in `games/tnd/tests/test_tnd_style.py`.

## 2. Non-negotiable contracts

- Preserve the existing D-pad, shoulder and attack control scheme. A change to the control reference, lock rules, aim, or validated camera intent requires the player's decision.
- Do not lock input, warp the character, force aim, or create invulnerability to make a shot look good. Any proposed change to combat rules belongs in a separate experiment.
- No routine camera cuts during combat. Explicit discontinuities at approved black transitions (retry, load, teleport) may reset the camera. Safety corrections may be immediate, but must be counted as exceptions rather than called seamless.
- Reproduce a session bit-exactly given the same cartridge, input tape and required card assets. Fixed point, stable iteration, bounded work, no host timing or implicit random draws.
- A frame is 864,000 clocks at 60 Hz. Worst case, not mean. Preserve the existing approved budget and measure cycle, IMEM, DMEM, object list, vertex, face and mover pressure. A camera can be expensive indirectly because a different view changes geometry and pixel work.
- A hardware change is optional, not a prerequisite. If required, specify semantics, add a witness and a clipper witness where applicable, run `zeta cross` and `zeta suite`, and verify four-corner fit. Never claim a new bitstream works from simulation alone.
- All new choices here are proposals. A visually attractive frame is not a player verdict. Record staged, validated, rejected and unavailable results separately.

## 3. Camera architecture: one owner, several intentions

The current pipeline has legitimate state-specific behavior, but the main spring is followed by other transformations. The final camera is therefore the composition of multiple state machines, not a single fully constrained solution. Avoid a large rewrite. First establish traceability, then move one stage at a time behind a common interface.

```text
 frame-start snapshot (input / body / world / previous lens)
       |
 existing stance and action grammar
       |
 candidate shot and interests
       |
 bounded composition + desired pose
       |
 continuous local-space motion controller
       |
 presentation impulse (if allowed)
       |
 final geometry and readability constraints
       |
 atomic publish: camera pose + explicitly versioned consumers
       |
 draw / visibility / next-frame rules, per the audited schedule
```

This is a proposed logical schedule. The current order of steering, targeting, combat, culling, token assignment and camera publication must be traced before moving anything. If an existing consumer reads the previous frame, keep that latency in the compatibility path. Do not accidentally introduce a same-frame feedback cycle.

### 3.1 Three roles, not necessarily three camera instances

1. **Control reference:** the orientation against which a player's movement input is interpreted. Existing heading/latch/lock rules are authoritative.
2. **Observation reference:** the view used by rules for enemy visibility, watchfulness, target acquisition and similar decisions.
3. **Rendered reference:** the final pose that draws the scene.

Initially these remain aliases of the existing references, with explicit names and read sites. Separating names is not permission to separate behavior. A later experiment may use a stable observation reference while the rendered lens receives small presentational impulses, but only after replay analysis and player approval. Such separation could undermine the rule that enemies respond to what is visible; if the player wants the actual glass to govern the fight, that rule wins. No invisible threat or aim change disguised as cinematography.

Map reads of `CAM_X`, `CAM_Y`, `CAM_Z`, `CAM_YAW`, `CAM_PITCH`, any derived sine/cosine registers, `YAW`, `HEAD`, lock and aim references, and visibility results. Include reads in the generator, VM/GPU and emitted code, not just textual searches. Document each consumer's frame phase and intended role. Ensure all render culling uses the actual render view; do not cull using an unrelated semantic camera.

### 3.2 Logical state and intent records

Start by reusing existing named cells. This is an interface sketch, not an instruction to allocate every field in DMEM:

```text
LensState:
    local_offset[3], local_velocity[3]
    angle[2], angular_velocity[2]     # wrapped yaw and pitch, high precision
    target_id, target_generation    # only if existing identity handling is insufficient
    blend_weight, collision_state
    control_ref, observation_ref    # alias existing state where possible

LensIntent:
    shot_id, reason_bits
    desired_offset[3], desired_yaw, desired_pitch
    primary_interest, secondary_interest
    shoulder_preference, distance_range
    response_class, allowed_effects
```

Do not allocate a history buffer or per-enemy camera state in resident memory unless profiling justifies it. Trace histories on the host from deterministic replay. Prefer scratch reuse, packed flags and constants in existing tables. Track register ownership; no accidental live-value clobbering. Keep expensive divisions and geometry queries bounded. Use stable target identifiers and explicit invalidation when a target dies, respawns, changes slot or becomes invalid.

## 4. The grammar of kinetic cinematography

The desired shot is a function of the physical state, not a cinematic script. Preserve the current shot calibrations as the initial reference values; the table below describes direction rather than overriding tuning.

| State / physical intention | What the lens should communicate | What must remain readable |
|---|---|---|
| Tank: plant, align, commit | stable horizon, restrained translation, grounded weight | own stance, reachable opponent, threats |
| Boxer: establish cadence | intimate framing, shoulder clearance, lateral continuity | both contact surfaces, opponent's tell, recovery |
| Run: accelerate, redirect | widening and trailing as needed; look ahead along motion | route, obstacle, target, exit |
| Aerial: rise, turn, descend | inside tangent of trajectory; prospective landing | own body, landing area, nearby obstacle |
| Locked: choose and approach | faster response, maintain target relationship | selected body, head/body/leg spot when relevant |
| Aimed or strafing shot | muzzle/laser/target alignment without forcing aim | line of fire, own silhouette, target |
| Held slow action | focus on the predicted contact area | decision space and alternate threats |
| Ground execution | downward, close shoulder composition; smooth departure | own gun, laser, grounded body |
| Reeling/down | compositional stability, enough distance to read recovery | attacker if visible, own recovery, escape space |
| Judgment | two-body composition, opponent's scale and tells | Tyrant's active limb, openings, boundaries |

Combine states through a deterministic priority policy. A proposed initial order is safety; immediate aiming or execution commitment; active contact/landing relevance; explicit lock; stance; atmosphere. Do not apply this order blindly: extract the existing precedence first and witness conflicts such as lock + slow + aerial, gun + strafe + wall, execution + release + incoming threat. The first resolver must reproduce the existing precedence, even where it appears inelegant. Reprioritize one conflict only after evidence and approval.

A shot should be a set of constraints and interests rather than a fixed transform. Prefer continuous weights for proximity, elevation, commitment and time state. Use hysteresis for transitions to prevent alternating modes every frame. Stable tie-breaking must not depend on renderer enumeration or host order. Avoid automatic shoulder changes that invert the player's spatial intuition; if a shoulder swap is necessary to preserve a shot, present it as a separate knob and test.

### 4.1 Compose bodies, not just points

Represent a contact with attacker and defender interests, and a small number of meaningful anchors: chest, active limb, selected body spot, landing point, or muzzle. Use existing fixed-point body and pose data; do not assume an expensive runtime skeleton or per-frame mesh extraction. Start with conservative body extents and existing target coordinates. Add pose-derived anchors only when available at low cost and with evidence that their precision matters.

Test an anchor's view-space projection against an inset screen rectangle (use actual projection law, depth and near-plane behavior). A shoulder that obscures the target can fail even when the target's centroid is on screen. Use the body's projected bounds and the target's relevant contact region rather than centroid alone. Host-rendered pixel measurements can establish an occlusion metric; an inexpensive runtime proxy may be used only after checking it against those observations.

For each frame, choose a candidate from the existing grammar and at most a small, fixed set of corrective candidates (e.g. lateral offset, pull back, height correction). Do not run an unconstrained optimizer in the cart. Score candidates with fixed-point weights and a stable tie-breaker: safety, actionable anchor clearance, continuity, framing quality. The current candidate should be preferred if it is safe and sufficiently readable. Limit candidate generation and skip it when the existing shot is adequate. Only implement this if L0 demonstrates a recurring composition problem worth the cost.

## 5. Motion: continuous unless the world demands otherwise

Retain the C1 second-order spring in the compatibility path:

```text
error = desired - current
v_next = v + k * error - c * v
x_next = x + v_next
```

For angular states, compute shortest signed error with wrap before multiplication, keep sub-angle precision and publish rounded hardware units. Do not interpolate across the long arc at the wrap boundary. Preserve C1's `w=0.3` and locked `w=0.6` until baseline comparison; `k=w²`, `c=2w`. These are discrete coefficients used by the implementation, not a proof of continuous-time critical damping. Verify fixed-point overflow, negative rounding, settling, sign reversal and rapid lock toggling. A parameter change can alter discrete stability.

Use player-relative translation to avoid camera drag behind fast movement; distinguish genuine follow lag from intentional framing lag. For orbiting, an independently interpolated world-space offset can cut across the body. Measure minimum camera-body clearance and investigate interpolation in radial/azimuth/elevation coordinates only if that defect is observed. Do not introduce costly trigonometry or a new orbit scheme without comparison.

The existing spring snaps horizontal offsets inward whenever desired radius is smaller. That condition is broader than wall intrusion. Preserve it initially, then experimentally distinguish emergency contraction from ordinary shot tightening. A deliberate slow-time focus should be smooth; a camera about to cross a wall should prioritize safety. Add reason codes to identify each contraction.

The current cut rule resets when horizontal Manhattan displacement exceeds `SEAM_CUT=2.0` in one frame. Treat this as a fallback witness for teleports, not a universal semantic definition of a cut. Measure whether future INCARNATION movement could trip it during legitimate combat. Eventually use explicit, approved transition events for reset; keep a defensive fallback and count unexpected resets.

### 5.1 Final collision and constraints

Collision cannot be only a property of an intermediate desired pose. Check the final pose after all offsets, including execution, THERE and impact. Reuse the arena's existing collision routines where possible; first inspect their geometry and height semantics. Define a conservative clearance radius and minimum legal distance from the player; validate them against the actual mesh/camera near plane rather than making up units.

When constrained, immediately remove penetration. Allow re-extension slowly and with hysteresis. Project or clear the spring's inward velocity component on contact to avoid accumulated velocity or wall buzzing. If no safe preferred pose exists, select a deterministic legal fallback that preserves usable controls. Never put the camera inside the player or a solid object solely to maintain an elegant shot. Record the fallback and show it in the tape's diagnostic report.

Do not add unbounded ray tests. Begin with the existing probes and a fixed cap. In concave geometry, endpoint legality alone is insufficient; test a bounded sweep or conservative segment proxy from the previous valid pose when necessary. Compare the result against the renderer and collision truth. Safety and numerical invariants override the proposed soft motion limits.

## 6. Contact as the unit of cinematography

THE SET suggests replacing sideways shake with a push-in. INCARNATION proposes a unified contact event. LENS should eventually consume the same event as damage, body reaction, sound, light and time, not invent its own impact classification.

Do not create an additional competing event bus. Start with an adapter over the existing landed-hit, hitstop and severity state; migrate to the INCARNATION event contract when it exists. Minimum logical inputs: event sequence, world/contact location, source and recipient, impact direction, severity, and whether the contact involves the player. A contact position that is only approximate must be labeled as such.

Suggested effects, in order of experimentation:

- **Weight:** replace alternating world-X shake with a restrained displacement along the lens-to-contact line, and a controlled release.
- **Direction:** a small response along the projected impact direction, consistent with the body reaction rather than an arbitrary shake axis.
- **Commitment:** hold a readable composition through hitstop without holding the player's input or changing the world clock.
- **Consequence:** follow the thrown body's path just enough to show a wall or body collision, while keeping the player and threats readable.

Aggregate multiple simultaneous contacts deterministically. Prioritize player damage and player-caused decisive contacts over distant background effects; then severity and stable event ID. Clamp the total effect, do not stack one shake per enemy. A continuous chain must not build an unbounded offset. Keep the impact contribution separate from the follow velocity so an impulse does not poison the long-term shot. Preserve the original shake as a comparison flag until the player judges the replacement.

Use real display-frame time for lens recovery and impact decay, including slowed time and hitstop, consistent with current T2. Do not consume the music clock or alter action duration to synchronize an effect. Optional rhythm-sensitive framing should follow phrasing and pressure over several beats, never oscillate the camera on every beat or force the player into musical timing. It belongs after contact cinematography is judged.

## 7. Perception, fairness and reciprocity

The Palace already has observation-dependent behavior. This is the most valuable and dangerous part of the lens architecture. A small view change can change which enemy is eligible to attack and thereby change the entire fight. This is a legitimate game mechanic when intended, and a hidden regression when not.

For every camera experiment, classify each replay as:

- **Equivalent:** expected semantic gameplay state remains equal; only approved presentation fields, CRC and layout shifts differ.
- **Mechanically coupled:** the first differing observation/target/attack token is identified, and the subsequent divergent combat is explained. The change requires explicit judgment; later frames cannot be treated as comparable identical fights.
- **Broken:** control, aim, visibility truth, collision, performance or determinism violates a contract.

Do not choose a divergent tape solely because its score improves. A tape is one played history. Camera changes can change what the player would have done. Ask for new paired sessions after staged testing.

If GENESIS introduces the Witness or Image, establish a deterministic definition of being observed using approved view semantics, with clear tells and bounded latency. Test edge-of-frame cases, occlusion, fast camera changes, death, and transitions. Do not use hidden attention inference or arbitrary offscreen teleportation to punish a player for a camera they did not directly choose. An enemy's observation law must remain legible and learnable. Camera adaptation to fighting signatures is deferred until the fixed grammar is proven; a learned preference may influence framing within approved bounds, never secretly alter controls or enemy rules.

## 8. L0 — build the measurement instrument first

Add a host-side lens trace using existing replay and named-cell inspection tooling. Suggested destination: `games/tnd/measure/lens_trace.py`. Use the SDK's existing `zeta same` and measurement machinery when appropriate; do not duplicate it. Inspect actual CLI help and test fixtures before assuming a command signature. The trace must be reproducible from a cart, tape and card files, with hashes recorded. No production DMEM buffers simply to support this report.

Collect per frame where available:

- input bits, stance, action phase, player and target positions, player/body heading, lock and chosen target/spot;
- slow-time, hitstop, landing prediction, execution and shooter lens weights;
- desired camera pose, final pose, spring state, correction/reset reasons, angle wrap;
- target and landing visibility/projection, approximate body occlusion, selected target identity, active attack/tell eligibility;
- final camera-relative movement reference, shot direction, event/impact markers;
- cycle budget, object list and visible geometry counts; for selected frames, rendered images and diagnostic overlays.

Use host-derived differences with correct wrap: yaw/pitch velocity, angular acceleration, displacement relative to the player, jerk and shot settling. Record the maximum, percentiles, and the exact offending frames, not just averages. Record angular units explicitly (1024 units per revolution), Q-format, and displayed-frame versus world-tick time.

Build a contact sheet showing context immediately before, during and after the worst transition. A camera that looks smooth in a numeric report may still hide the enemy behind the shoulder. A screenshot cannot prove that a transition feels good. Provide both, then the Pocket experiment.

### 8.1 Baseline corpus

Use available exact carts, assets and tapes. Locate the December 2 reference Palace session and execution tape if retained; the history names them `20261202-214712` and `20261202-211059`. Do not pretend these replay on the new cart unchanged: the card file, asset version and film stamp matter. If unavailable, mark missing and use the nearest valid current session, plus deterministic Crucible fixtures.

Required fixtures: stationary turning; Tank→Boxer→Run; rapid shoulder toggles; Boxer strafe gun lock/unlock; lock loss on death; target change during a turn; aimed shot behind the body; aerial left/right turn and landing; slide into wall; execution entry/release; stacked contacts; down/recovery; Judgment; retry and title-film entry/exit. Include normal play at a wall/corner and a crowded scene. Test keyboard/emulator and Pocket behavior separately when applicable.

## 9. Staged implementation order

One factor at a time wherever possible. Give each candidate its own switch, record the exact build and its intended effect. Suggested switches are proposals; check existing names for conflicts. Do not silently promote experiments to the default.

| Stage | Deliverable | Acceptance before next stage |
|---|---|---|
| L0 — Witness | Camera consumer map, replay trace, worst-frame contact sheets, resource baseline | Reproduce the baseline; identify at least one measurable defect or uncertainty. |
| L1 — One lens | Extract desired pose and final publication interface; keep existing order and modifiers in a compatibility path | Same-stamp byte equality where achievable; otherwise exact per-frame state/pixel comparisons and a documented reason for the difference. No intentional gameplay change. |
| L2 — Seam | Bring one downstream modifier at a time into the resolver; distinguish soft tightening from collision | No unapproved semantic divergence; no geometry penetration in fixtures; quantify improvement versus the original. |
| L3 — Anticipation | Improve one aerial or high-speed framing defect using existing trajectory data | Landing/route readability improves without control or timing changes; Pocket verdict. |
| L4 — Contact | Isolated push-in or direction-aware impulse experiment, old shake as control | Clearer contact and bounded return; no unexpected attack/aim changes; Pocket verdict. |
| L5 — Composition | Bounded body/target clearance correction in the most troublesome existing shot | Less occlusion and loss of actionable anchors; stress budget holds; new tape validates feel. |
| L6 — Judgment / world | Reuse grammar for Tyrants, club and dense interiors; optional rhythm and environmental compositions | Preserve readable opponent tells, controls, collision and stable replay. |
| L7 — Observation | Explicit approved observation rules for GENESIS; optional preference adaptation | Mechanically intended differences explained and deterministic; no hidden fairness regressions. |

L1 is not a mandatory physical rewrite if measurement shows that a thin interface suffices. L3–L7 can be reprioritized based on actual defects, subject to player approval. Do not let the camera work block INCARNATION or require a hardware generation merely for aesthetic novelty.

## 10. Acceptance contract

Establish current numbers in L0 before choosing global thresholds. The following are suggested starting goals, not measurements or existing guarantees.

| Dimension | Requirement / proposed goal |
|---|---|
| Determinism | Same cart, same tape and card contents → exact same state and frames, no nondeterministic input. |
| Compatibility | Existing Boxer aim fixture retains >8 tracked rounds and <4° maximum error; unlock yaw stays <3°/frame in that fixture; execution blend reaches zero and release steps remain ≤1. |
| Smoothness | Compare p95/p99/max angular speed, acceleration and jerk against the same fixture; seek lower unexplained spikes without increasing aim lag. Avoid imposing <3° globally on intentional fast turns. |
| Safety | Zero camera geometry penetrations in specified fixtures; no invalid projection or player-through-camera shot outside documented transition exceptions. |
| Legibility | For actionable visible lock/aim/landing opportunities, measure primary anchor clipping, occlusion and time outside safe framing; improve on baseline without suppressing valid targets. |
| Agency | No new frames with disabled input or changed input-reference semantics; no hidden auto-aim. |
| Time | No change to impact count, slow-time or combat tick semantics in presentation-only experiments. |
| Resources | Every tested frame fits 864,000 clocks. Compare worst-case against current approved margin, not just absolute fit. Set numerical per-stage IMEM/DMEM/cycle ceilings after measurement. |
| Hardware | Emulator/cross evidence and, when relevant, four-corner fit and Pocket validation. |
| Judgment | Player explicitly accepts the feel before the experiment becomes an imprint. |

Where an aesthetic change legitimately changes visible enemies, report the first divergent frame and the reason. A comparison that excludes camera-related state is not automatically evidence of gameplay equivalence. Do not relax existing test tolerances just to pass a new lens.

### 10.1 New regression tests

Extend the Palace's current tests; use the established bot and named-cell conventions. Proposed test intent names:

```text
test_lens_wraps_angles_by_the_short_arc
test_lens_has_no_uncommanded_cut_on_stance_transitions
test_lens_releases_execution_without_changing_aim
test_lens_does_not_drag_controls_when_it_moves
test_lens_final_pose_clears_the_wall_after_impact
test_lens_does_not_accumulate_collision_velocity
test_lens_tracks_a_landing_without_hiding_the_ground
test_lens_invalidates_a_dead_or_reused_target
test_lens_contact_effect_is_bounded_in_a_dense_fight
test_lens_impact_recovers_in_display_time
test_lens_observation_change_is_identified_on_replay
test_lens_retry_and_title_film_reset_the_right_state
```

Test fixed-point extrema, ±half-turn tie behavior, target exactly at camera or player, zero-length contact vector, multiple events, abrupt target invalidation and tight corners. Assert expected failure with feature disabled where a new feature warrants a witness. Include a worst-geometry pose; an attractive low-cost empty-room demonstration is insufficient.

## 11. What to deliver for the first Pocket judgment

1. A baseline commit/cart/tape/card hash manifest and build instructions that actually worked. State missing local assets honestly.
2. A compact camera pipeline map with consumer read phases, especially the observation/steering feedback loop.
3. A lens trace report for the worst available current transition: numbers, first offending frame, and a contact sheet.
4. A single proposed correction if warranted, with a clearly labeled A/B build. Do not start a general cinematic overhaul.
5. Test results, byte or state equivalence results where required, worst frame and resource deltas. Explain any divergence and its consequences.
6. A concrete question for the player: e.g. “Does this preserve the shot and landing control while removing the snap?” Record the player's actual answer, not a inferred preference.

Use the existing experiment records and `IMPRINTS.md` only after the player judges the change. Add rejected variants to `experiments/REJECTED.md` with the evidence. Keep camera policy distinct from engine changes; generalize a reusable SDK lens only after a second game or mode demonstrates that the abstraction is real.

## 12. Source anchors

- [Pinned Palace commit](https://github.com/rz4/zeta-platform/commit/bbd28dd1f2cede4e12d4438fcdc17330e2425410)
- [CLAUDE.md, current contracts](https://github.com/rz4/zeta-platform/blob/bbd28dd1f2cede4e12d4438fcdc17330e2425410/CLAUDE.md)
- [Camera generator, state grammar through execution](https://github.com/rz4/zeta-platform/blob/bbd28dd1f2cede4e12d4438fcdc17330e2425410/games/tnd/gen_tnd.py#L11083-L12356)
- [C1 spring and visibility note](https://github.com/rz4/zeta-platform/blob/bbd28dd1f2cede4e12d4438fcdc17330e2425410/games/tnd/gen_tnd.py#L11998-L12067)
- [Palace camera/aim tests](https://github.com/rz4/zeta-platform/blob/bbd28dd1f2cede4e12d4438fcdc17330e2425410/games/tnd/tests/test_tnd_style.py#L650-L775)
- [Development history](https://github.com/rz4/zeta-platform/blob/bbd28dd1f2cede4e12d4438fcdc17330e2425410/games/tnd/docs/TND-PORT.md)
- [THE SET](https://github.com/rz4/zeta-platform/blob/bbd28dd1f2cede4e12d4438fcdc17330e2425410/games/tnd/docs/TND-STYLE.md)

## Instruction to Claude

Read this alongside the current repository contracts and validated imprints. Begin at L0. Work from the pinned definitive Palace and inspect the current checkout before changing anything. Preserve the existing camera grammar, controls and deterministic semantics. Instrument the lens before rewriting it. In particular, do not treat the camera as an exclusively visual subsystem: the glass is an input to the fight.

Bring me the most consequential observed defect, its evidence, and one isolated, playable experiment that corrects it. Do not proceed to a wider redesign until I judge that experiment on the Pocket.

The lens should anticipate the player's action, reveal its contact, and carry its consequence. Cinematography must arise from the fight itself.
