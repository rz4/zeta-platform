# TEAR NOT DEMON: Palace Ascension

## Technical development proposal for TND and the Zeta Platform

**Baseline:** P128, December 2, 2026 (`b15ccfb`, local)  
**Target:** Analogue Pocket, Zeta FPGA architecture  
**Development direction:** Hyperviolence, kinetic combat, mechanical mastery, audiovisual intensity, persistent progression and reciprocal intelligence.  
**Primary reference:** `TND Palace Systems.md`, P128 systems reference.

Develop TND into Zeta's equivalent of a first-party flagship title: a game whose requirements continually force improvements to the underlying console.

The Palace already has a sufficiently rich combat vocabulary. The next generation should make combat more destructive, physical, expressive and interconnected. It should also make TND feel like a complete commercial game, with its own menu architecture, progression, archives, training facilities, challenges and replay theater.

Hyperviolence should be the organizing aesthetic across the entire experience. Violence should have weight, momentum, consequence and escalation. At SSS, the player should feel as though the entire machine is responding to their performance.

This proposal is grounded in the P128 systems reference. New capabilities, budgets, interface concepts and architectural generations described below are proposed engineering work, not verified implemented features. Interactive examples from the discussion are represented here as static specifications, calculations, tables and diagrams suitable for a coding agent.

---

## I. Establish the next architectural baseline

| Resource | P128 baseline | Proposed target |
|---|---:|---:|
| IMEM utilization | 32,591 / 32,768 words (99.46%) | Below 85% per overlay |
| Content DMEM reserve | 341 words (11,343 / 11,684 used) | At least 1,536 words |
| Busy-frame utilization | 84.1% observed | Below 85% across a larger stress corpus |
| Frame-budget acceptance threshold | 90% | Preserve or tighten with evidence |
| Display frequency | 60 Hz | Preserve 60 Hz |
| Far memory | 64 MiB; one request per frame | Improve scheduling before expanding |
| Active combat bodies | 7 | 7 initially; expand experimentally |
| Recorded session duration | ~16 minutes observed | 60+ minutes minimum design goal |
| Verification | Cross and glass | Full regression and replay coverage |

The production executable is nearly full, with 177 instruction words remaining. The test executable has only two words remaining. Architectural restructuring is therefore a prerequisite for substantial expansion. The suggested 85% IMEM target corresponds to at most about 27,852 words per overlay, leaving approximately 4,916 words available.

The governing principle should remain that the Python specification defines Zeta, not the Verilog implementation. Every architectural extension should first acquire explicit semantics, resource limits and conformance tests.

The game should drive the hardware forward without compromising what makes Zeta distinct: reconstructibility.

**Reference:** P128 systems reference, lines 7–17, 21–80, 90–110.

---

## II. Reorganize TND into a multi-program game architecture

P128 already implements game, introduction and pause overlays. Generalize that mechanism into the foundation of the entire title.

```mermaid
flowchart TD
    A[TND boot: initialize and validate cartridge] --> B[Frontend]
    B --> C[Palace]
    B --> D[Campaign]
    B --> E[Training]
    B --> F[Archive]
    B --> G[Arsenal]
    B --> H[Trials]
    B --> I[Theater]
    B --> J[Settings]
    B --> K[Diagnostics]
```

All overlays share defined persistent state, asset management, audio and save services. Each major mode can own its executable overlay.

### 2.1 Bootstrap and overlay ABI

Replace the unpruned main executable as the initial boot image with a dedicated bootstrap, assuming the cartridge loader can support that transition.

The bootstrap should initialize persistent state, validate the cartridge, establish memory ownership, load essential assets and transfer execution to the frontend.

Introduce an overlay manifest along these lines:

```c
struct OverlayDescriptor {
    uint32_t id;
    uint32_t cram_address;
    uint32_t program_words;
    uint32_t state_layout_version;
    uint32_t required_assets;
    uint32_t entry_mode;
};
```

This is a proposed logical representation; its physical layout should use native Zeta words.

Every overlay should agree on a stable DMEM interface containing mode identifiers, input state, save metadata, transition requests, asset handles and other genuinely persistent information.

The rest of DMEM should be divided into overlay-local state, shared gameplay state and temporary scratch regions.

Overlay transitions must occur through a defined frame-boundary protocol. Do not assume that the current program's call stack or local variables survive replacement.

### 2.2 Data-driven combat execution

Much of the existing program appears to be generated from repeated templates and specialized branches. Introduce a compact interpreter for behaviors that genuinely share semantics.

```text
ACTION
  animation_start
  animation_length
  startup_frames
  active_frames
  recovery_frames
  cancel_mask
  damage_profile
  impulse_profile
  contact_profile
  event_track
  style_way
  sound_profile
  effect_profile
```

An event track would associate a particular animation frame with a discrete event, such as applying a lunge, opening a contact window, emitting an impact effect or changing the permitted cancellation mask.

This would separate combat content from executable control flow. Adding a new attack should become primarily a data operation rather than requiring another large block of emitted instructions.

The interpreter must be benchmarked against the current specialized implementation. Reduced IMEM consumption is valuable only if the runtime instruction cost remains acceptable.

### 2.3 Zeta frame scheduler

Formalize ownership of DMA1, DMA2, far-memory requests and overlay transitions. P128 already uses DMA2 for streamed music and shares other transfer resources among animation, HUD updates and state movement.

Introduce a deterministic request scheduler with fixed priorities and explicit deadlines.

| Priority | Transfer class |
|---:|---|
| 0 | Critical simulation and transition state |
| 1 | Audio with immediate playback deadline |
| 2 | Required animation and visible geometry |
| 3 | Immediate combat feedback and HUD |
| 4 | Predictive asset prefetch |
| 5 | Archive and nonurgent persistence |

Priorities must be evaluated per mover; this is not a suggestion to combine all existing transfer paths into one queue. Nonessential presentation should degrade before simulation correctness or audio continuity.

The current mover ordering permits a far-memory store to consume data that DMA has just deposited. Retain this capability and express such dependencies explicitly in transfer descriptors.

### 2.4 Instruction-set development

Use TND's compiled instruction histogram and dynamic execution traces to identify candidates for Gen 3 instructions.

Potential candidates include compact indexed loads, bitfield extraction, fixed-point saturation, paired arithmetic and memory-record operations. Do not add them simply because they are conventional processor features.

Require every candidate instruction to demonstrate at least one of the following:

- Meaningful reduction in generated program size.
- Measurable reduction in executed instructions on combat-heavy tapes.
- Reduced memory traffic or improved deterministic scheduling.
- Simplification of a frequently repeated engine operation.

Build the compiler and software specification first, then evaluate FPGA area, timing and implementation complexity. This turns Zeta's ISA into something discovered empirically through the game.

---

## III. Hyperviolence as a physical simulation system

Violence in TND should emerge from what happens to bodies, the environment, sound, camera and time. It should not depend exclusively on adding more red particles.

A weak attack should feel weak. A precisely executed critical sequence should feel catastrophic.

### 3.1 Unified impact events

Introduce a compact event emitted whenever a meaningful collision, attack or environmental interaction occurs.

```c
struct ImpactEvent {
    uint32_t source_target;
    uint32_t action_zone_flags;
    int32_t  position_x;
    int32_t  position_y;
    int32_t  position_z;
    uint32_t packed_direction;
    uint32_t damage_impulse;
    uint32_t severity_seed;
};
```

One event should serve multiple consumers without requiring them to independently reconstruct the attack.

```mermaid
flowchart TD
    A[Impact event: damage, impulse, zone, severity] --> B[Physics: body reaction]
    A --> C[Graphics: fragments]
    A --> D[Audio: transient]
    A --> E[Camera: recoil]
    A --> F[Time: hitstop]
    A --> G[Style: payment]
    B --> H[Coordinated consequence]
    C --> H
    D --> H
    E --> H
    F --> H
    G --> H
```

The current damage pipeline already centralizes much of the relevant logic. The event architecture would make the visual, physical and audio consequences easier to expand without filling the damage routine with presentation-specific branches.

Gameplay-critical events and decorative effects should use separate bounded queues. A decorative queue overflow must never cause a missed damage event.

### 3.2 Violence severity hierarchy

Define a small severity scale controlling presentation and physical consequences.

| Level | Designation | Presentation |
|---:|---|---|
| 0 | Touch | Minor recoil and contact sound |
| 1 | Impact | Visible spray, hit reaction, short shake |
| 2 | Trauma | Strong knockback, directional particles |
| 3 | Rupture | Violent launch, fragments, stronger sound |
| 4 | Execution | Demonic body destruction, environmental staining |
| 5 | Catastrophe | Coordinated temporal, visual and musical climax |

Severity should depend on attack type, actual impulse, counter timing, style rank and the target's state. Use saturating integer calculations. Avoid making every attack spectacular at SSS; variation in intensity is necessary for the strongest moments to retain significance.

### 3.3 Procedural demonic destruction

Introduce segmented destruction assets for supernatural enemies. The initial implementation should not require fully deformable meshes or general mesh cutting. Those are disproportionately expensive for the current machine.

Instead, design enemies with prepared detachable mesh regions, alternative damaged meshes, separate body fragments and persistent damage flags.

- A defeated pawn can burst into a few low-poly fragments.
- Underlings can retain visibly damaged silhouettes while still fighting.
- Tyrants can progressively lose their pristine appearance over an encounter.
- Exceptional attacks can produce a larger rupture event with additional audiovisual treatment.
- Destroyed bodies can leave behind inert fragments or darkened remains.

Make the effects stylized, excessive and recognizably demonic. A destruction mask could determine which mesh regions remain visible, while detached parts use a small pooled physics representation.

Do not simulate individual fragments indefinitely. Once their velocity falls below a threshold or their lifetime expires, convert them to static environmental residues or reclaim them.

### 3.4 Contact particles and fragment physics

Initially allocate a pool of 64 effect records, each approximately eight words. That would require about 512 DMEM words, already exceeding P128's current 341-word free reserve. This feature depends on the memory restructuring in Phase I.

Effects pool sizing:

| Records | Words/record | DMEM words | Bytes | Additional reserve beyond 341 words |
|---:|---:|---:|---:|---:|
| 16 | 8 | 128 | 512 | 0 |
| 32 | 8 | 256 | 1,024 | 0 |
| 64 | 6 | 384 | 1,536 | 43 |
| 64 | 8 | 512 | 2,048 | 171 |
| 64 | 12 | 768 | 3,072 | 427 |
| 128 | 8 | 1,024 | 4,096 | 683 |
| 256 | 8 | 2,048 | 8,192 | 1,707 |

Formulas: pool words = records × words per record; pool bytes = 4 × pool words; additional reserve = max(0, pool words − 341). Record memory only; excludes geometry submission, bookkeeping and simulation code.

An effect record should contain quantized position, velocity, lifetime, type, colour, flags and deterministic seed information.

Use shared fragment meshes and billboard-like primitives wherever possible. Individual particles should not each consume expensive general-purpose object setup. This is an ideal workload for a future dedicated GPU particle command.

### 3.5 Persistent environmental violence

The arena should accumulate evidence of the fight. Introduce bounded pools for surface stains, impact marks, scorch effects, settled fragments and environmental damage.

A fresh Palace floor should look pristine compared with the arena after several minutes of intense combat.

| Layer | Lifetime | Representation |
|---|---|---|
| Transient | Frames to seconds | Simulated particles |
| Encounter | Current floor or run | Decals, fragments, damaged props |
| Historical | Across sessions where appropriate | Compact event summaries or world-state records |

For decals, consider small conforming polygons or an explicit decal primitive. P128's affine depth interpolation requires care: coplanar surfaces can exhibit depth errors, particularly on large triangles.

Provide deterministic depth-bias semantics before introducing a general-purpose decal pipeline.

The principle is that violence should leave a visible history rather than disappearing as soon as the next animation begins.

---

## IV. Expand combat into a momentum-and-state system

The existing tank, boxer and run stances should remain. Their interaction is already one of TND's defining mechanics. Make enemy state and player momentum the primary dimensions of further combat expansion.

### 4.1 Expand the enemy state model

Currently, a body can be gone, standing or down, with additional arrays representing stun, daze, hobble, velocity and related conditions.

Retain these existing fields where practical, but define an explicit combat-state model. The following is illustrative; recovery and alternate transitions must remain possible, and overlapping conditions may need independent flags rather than exclusive states.

```mermaid
flowchart TD
    A[Standing] --> B[Staggered]
    A --> C[Airborne]
    B --> D[Wall-slammed]
    C --> E[Knocked down]
    D --> F[Vulnerable]
    E --> F
    F --> G[Destroyed]
    F --> A
```

The player deliberately manipulates enemies into different conditions. An uppercut becomes more than damage: it creates an airborne opportunity. A slide becomes a means of arranging bodies. A gunshot can extend an existing reaction. A wall becomes an offensive surface.

### 4.2 Contextual follow-through attacks

Expand the input grammar through enemy state rather than additional buttons.

| Situation | Proposed attack opportunity |
|---|---|
| Enemy launched | Air pursuit |
| Enemy pinned near wall | Wall follow-through |
| Enemy sliding across ground | Kinetic interception |
| Several enemies aligned | Sweeping attack |
| Enemy in tell | Precision counter |
| Enemy heavily staggered | Stance-specific execution |
| Enemy airborne above player | Downward interception |
| Player descending at speed | Momentum-amplified slam |

These should not become automatic cinematic sequences that repeatedly seize control from the player. The player should initiate the action, and the simulation should determine its result.

### 4.3 Aerial combat

P128's parkour and existing uppercuts provide enough foundation to develop genuine aerial combat.

Introduce enemy launch states with vertical velocity, gravity, air resistance, impact response and a limited set of aerial reactions.

Add aerial gunfire that can alter an enemy's trajectory, follow-up strikes that exchange momentum, wall rebounds and descending attacks that consume accumulated height or velocity.

The desired experience is closer to a continuously controllable fight in three dimensions than to a series of canned aerial combo animations.

Use deterministic juggle limits to prevent indefinite suspension. A body's susceptibility to further launches could diminish over successive contacts until it returns to the ground.

### 4.4 Combat choreography through momentum

A running player should deliver a different impact from a stationary player performing an otherwise similar move.

Illustrative damage and impulse formulation:

$$D = D_{\mathrm{base}} M_{\mathrm{style}} M_{\mathrm{critical}} M_{\mathrm{context}}$$

$$J = J_{\mathrm{base}} + k_v v_{\mathrm{relative}} + k_h h_{\mathrm{fall}}$$

Damage and physical impulse need not be identical. A technique can be valuable because it throws enemies into useful positions rather than simply removing health.

The current Zeta fixed-point arithmetic can express these rules without floating-point hardware. All coefficients should be calibrated in the same units used by the existing movement system.

### 4.5 Executions as a reward for mastery

Executions should be contextual, stance-specific and relatively short.

- **Tank:** deliberate, concentrated finishing attacks.
- **Boxer:** close-range sequences ending in overwhelming impact.
- **Run:** momentum-driven collisions, launches and destructive landings.

Give executions clear entry conditions, interruption rules, bounded duration and explicit resource costs where appropriate.

An execution should not automatically become the optimal response to every vulnerable enemy. It should be one option among continuing the combo, manipulating the enemy or using it against others.

Provide particularly violent presentation for executions without making them mandatory for progression.

### 4.6 Expand the meaning of SSS

Keep the existing rank hierarchy, but make reaching and maintaining the highest ranks affect more systems.

**SSS — SAINTS SHALL SCREAM**

| System | Response |
|---|---|
| Damage | Existing stance amplification |
| Sound | Full-intensity arrangement |
| Impact | Expanded visual consequences |
| World | Reactive lighting and atmosphere |

At maximum performance, the arena could become more visually charged. The seal accelerates, the atmosphere changes, music reaches its fullest arrangement and high-severity impacts receive their strongest treatment.

Keep enemy telegraphs legible and avoid affecting simulation merely because additional effects are present.

One useful extension would be an **Ascension state**, achieved only when all three individual stance meters reach SSS and the player maintains control for a defined interval.

Rather than simply multiplying damage again, Ascension could unlock special transition opportunities and increase the expressive potential of combat. The player would have to demonstrate mastery of all three control models to reach it.

---

## V. Push the GPU toward a dedicated character-action renderer

Zeta's current renderer is setup-bound. The Palace's reported frame-cost model suggests that submitting many individual faces is relatively expensive.

Prioritize reducing setup overhead, improving geometry admission and providing specialized rendering paths for the effects TND needs.

### 5.1 Proposed graphics extensions

| Extension | TND application | Architectural benefit |
|---|---|---|
| Particle batches | Spray, sparks, embers, fragments | Lower per-effect setup |
| Mesh instances | Repeated debris and enemies | Shared geometry descriptors |
| Decal primitive | Arena damage and staining | Consistent surface overlays |
| Segmented meshes | Enemy destruction | Region-level geometry control |
| Ribbon primitives | Attack trails, movement streaks | Efficient continuous effects |
| Bone-palette skinning | Larger animation repertoire | Potentially lower asset storage |
| Improved geometry culling | More elaborate arenas | Avoid unnecessary setup |
| Indexed image plates | Menus and animated HUD | Reduced transfer and storage costs |
| Depth-bias control | Decals and contact shadows | Stable surface layering |

These are candidates for hardware evaluation, not an assertion that all are affordable on the current Cyclone V implementation.

### 5.2 Batched particle rendering

A proposed particle command should allow a cart to submit a contiguous list of small effect descriptors. The GPU would generate the corresponding screen-facing triangles or quads internally instead of requiring the CPU to construct each one.

```text
PARTICLE
  position_xyz
  size
  rotation
  colour_alpha
  sprite_page
  flags
```

Begin with fixed-size particles, two blend modes and explicit depth semantics. Expand only after benchmarking.

Use separate budgets for opaque geometry and blended effects. A large rupture event should be allowed to consume an effects budget without starving the Tyrant or the player of essential geometry.

### 5.3 Geometry admission by semantic importance

P128 admits objects under fixed vertex and face limits. Enemy visibility and engagement are coupled to those decisions (P128 reference lines 279–291).

Formalize importance classes:

| Priority | Class | Admission policy |
|---|---|---|
| P0 | Player and active attackers | Reserved geometry capacity |
| P1 | Other combat bodies | Guaranteed minimum representations |
| P2 | Interactive environment | Distance-dependent admission |
| P3 | Combat effects | Elastic frame-budget allocation |
| P4 | Decorative environment | Discard or simplify under pressure |

Essential combat bodies should remain represented even if their mesh must fall back to a much simpler form.

Gameplay eligibility should be evaluated by a deterministic combat-visibility rule, not by whether decorative geometry happened to exhaust the renderer's submission capacity.

If offscreen attackers are permitted, introduce directional audio or visual warnings. The current attack restrictions serve a readability purpose that must not be lost during this separation.

### 5.4 Animation compression and procedural deformation

The 1,397 poses with 459 vertices each establish an impressive animation repertoire, but expanding it through full vertex poses alone will eventually become expensive.

| Representation | Advantages | Disadvantages |
|---|---|---|
| Full vertex poses | Simple, deterministic playback | Large asset footprint |
| Quantized vertex deltas | Reuses current geometry model | Requires decode or reconstruction |
| Skeletal animation | Reuses meshes across many poses | Requires transforms and skinning |

For an intermediate step, use shared base meshes with compressed per-pose deltas and a bounded decode path.

Then investigate GPU-supported skeletal deformation for selected assets, not necessarily the entire game. A low-poly character with a small bone palette and limited skinning influences could enable smoother interpolation, procedural aiming, hit reactions and stance blending.

This would be a substantial Zeta GPU extension. It should be justified through resource synthesis and measured rendering cost rather than animation sophistication alone.

### 5.5 Improve depth correctness

The current affine interpolation of camera depth creates problems on large triangles. This is already visible in how the seal must be subdivided (P128 reference lines 66–75).

Investigate reciprocal-depth interpolation or another perspective-consistent depth representation. Specify precision, clipping, tie-breaking and rounding rules before implementing it in hardware.

A depth-pipeline improvement would benefit larger architectural surfaces, decals, character overlap and destructible environments.

Maintain a legacy rendering mode if changing the rule would invalidate existing cartridges.

### 5.6 Character-action frame budgeting

Use the P128 fitted cost model to assign preliminary budgets, then validate them against actual hardware traces:

$$C \approx 97,175 + 70.0F + 43.6T + 1.1P$$

For additional effects:

$$\Delta C \approx 70.0\Delta F + 43.6\Delta T + 1.1\Delta P$$

where F is submitted faces, T is drawn triangles, and P is covered pixels including overdraw.

Example: 128 additional submitted faces, 256 additional drawn triangles and 8,000 additional covered pixels cost approximately 28,922 clocks according to this model. The model does not account for proposed batching, additional CPU work, memory contention or changed FPGA timing. Its reported residual standard deviation is approximately 13,900 clocks.

The renderer should ultimately support graceful degradation. Under an extreme combat workload, remove distant debris, simplify trails or reduce decorative particles before losing meaningful combat information.

Deterministic effect culling must not consume the gameplay random-number stream.

---

## VI. Build a more intelligent Palace

Increasing enemy counts is tempting, but first increase what seven enemies can collectively do.

### 6.1 Tactical enemy archetypes

The current hierarchy establishes differences in movement, attack strings and timing. Extend those into genuinely different tactical responsibilities.

| Enemy class | Tactical responsibility |
|---|---|
| Pawn | Consume space and create pressure |
| Pursuer | Challenge continuous running |
| Interceptor | Anticipate likely landing positions |
| Sentinel | Restrict particular regions of the arena |
| Duelist | Challenge repeated close-combat sequences |
| Herald | Alter the coordination of nearby enemies |
| Tyrant | Evaluate and disrupt dominant player tactics |

These are proposed archetypes. Existing bodies could express multiple roles through data-driven policy descriptors without requiring seven new meshes or independent AI programs.

Each enemy should have a recognizable behavior that the player can learn and exploit.

### 6.2 Hierarchical encounter coordination

Retain the cheap four-state enemy controller, but introduce a higher-level role allocator.

```text
Encounter director
    assign roles
    reserve engagement slots
    identify occupied regions
    select pressure level

Individual mind
    select target position
    choose permitted action
    execute action state
    recover or relinquish role
```

This separation allows local behavior to remain inexpensive while the encounter as a whole becomes more purposeful.

Use a small scoring function for role selection:

$$U(a)=w_dD(a)+w_sS(a)+w_rR(a)+w_pP(a)$$

The terms can represent distance suitability, spatial occupancy, role compatibility and recent player behavior. All inputs and scores should use bounded integer representations and deterministic tie-breaking.

### 6.3 Replace endless statistical escalation

Current floors progressively increase enemy health, pace, weight, attack frequency and dodge probability. Most variables eventually reach their caps while health continues growing. That risks converting late Palace gameplay into endurance against increasingly durable enemies.

Introduce structured encounter modifiers:

| Encounter | Design |
|---|---|
| THE HUNT | Pursuers challenge long uninterrupted runs. |
| THE JUDGMENT | Tyrant-centered duels with aggressive counterplay. |
| THE PROCESSION | Reinforcements arrive through coordinated waves. |
| THE ABYSS | Vertical arenas and restricted ground routes. |
| THE HERESY | Unusual combinations of enemy roles. |
| THE RECKONING | High-pressure encounters testing stance mastery. |

A floor should increasingly test a distinct skill rather than simply increase the amount of damage required.

### 6.4 Arena topology

The current plaza does not fully exploit TND's movement systems. Expand the Palace into a collection of procedural and authored combat chambers.

| Arena | Spatial design | Combat purpose |
|---|---|---|
| THE NAVE | Long central approaches and elevated aisles | Momentum, pursuit, controlled approaches |
| THE PIT | Concentric elevation changes, walls and bridging routes | Vertical traversal and wall rebounds |
| THE CLOISTER | Grid of pillars, obstacles and broken sightlines | Repositioning, interception, precision |
| THE ALTAR | Concentric rings and a central platform | Tyrant duels and crowd manipulation |

Conceptual layouts (top-down; not existing game geometry):

```text
THE NAVE          THE PIT           THE CLOISTER       THE ALTAR
+-----------+     +-----------+     +-----------+      +-----------+
|   |   |   |     | +-------+ |     | #   #   # |      |   _____   |
|== |   | ==|     | | +---+ | |     |           |      |  / ___ \  |
|   |   |   |     |=|=|   | | |     | #   #   # |      | | ( + ) | |
|== | + | ==|     | | |   |=|=|     |     +     |      |  \ --- /  |
|   |   |   |     | | +---+ | |     | #   #   # |      |   -----   |
+-----------+     +-----------+     +-----------+      +-----------+
```

Arena design should create reasons to use every existing movement mechanic. Walls should provide opportunities for rebounds. Vertical chambers should reward control of landing trajectories. Narrow passages should make momentum and positioning consequential. Open chambers should allow extensive crowd manipulation.

Use a compact navigation and collision representation separate from render meshes. That separation becomes increasingly important if visual geometry, destruction and procedural world generation expand.

---

## VII. Turn TND into a complete game

Expand considerably beyond the existing Palace. Zeta needs workloads other than combat to expose deficiencies in text rendering, asset streaming, UI animation, persistence and general-purpose software development. TND should provide those workloads itself.

### 7.1 Main menu

Proposed visual direction: black and wine-crimson background, broad-nib bone-coloured lettering, thin blood-red rules, a rotating seal and live reconstruction of exceptional performances. Maintain legibility at the Pocket's native 320 × 288 resolution.

```text
┌────────────────────────────────────────┐
│ TND                                    │
│ T E A R  N O T  D E M O N              │
│ ────────────────────────────────────── │
│ > CONTINUE                             │
│   NEW DESCENT              ╱╲          │
│   THE PALACE             ╱    ╲        │
│   THE CRUCIBLE          │ SEAL │       │
│   ARSENAL                ╲    ╱        │
│   ARCHIVES                 ╲╱          │
│   THEATER                              │
│   CONFIGURATION                        │
│                                        │
│                      BEST FLOOR · 012  │
│             SSS · SAINTS SHALL SCREAM  │
│ ZETA / ASCENSION                       │
└────────────────────────────────────────┘
```

The menu should use the existing title-film reconstruction system as a dynamic background, alternating recorded performances with live-rendered scenes. This would also serve as a stress test for simultaneous UI, game simulation, audio streaming and overlay transitions.

### 7.2 Mode selection

| Mode | Description |
|---|---|
| THE PALACE — Endless ascent | Survive escalating chambers and destroy their Tyrants. |
| THE CRUCIBLE — Training and experimentation | Practice individual combat systems under controlled conditions. |
| THE DESCENT — Campaign | Travel through interconnected environments and encounters. |
| THE TRIALS — Authored challenges | Complete encounters under distinct constraints. |

These modes can share the same combat engine while owning different progression and encounter rules. The Crucible, in particular, doubles as an engineering facility for testing combat and enemy behavior.

### 7.3 The Crucible: interactive training laboratory

Include a dedicated training interface allowing the player to configure combat situations.

| Control | Options or range |
|---|---|
| Enemy archetype | Pawn, Common, Elite, Tyrant; later tactical roles |
| Active bodies | 1–7 initially |
| Enemy health | Presets or explicit bounded value |
| Starting stance | Tank, Boxer, Run |
| Critical stance | Tank, Boxer, Run |
| Starting style rank | D, C, B, A, S, SS, SSS |
| Enemy intelligence | Active / passive |
| Player health | Normal / unlimited |
| Enemy aggression | Configurable |
| Movement state | Ground, air, launched, down, etc. |
| Arena layout | Select from available chambers |

Example configuration from the interactive design prototype:

```json
{
  "enemy": "Tyrant",
  "bodies": 3,
  "stance": "Boxer",
  "rank": "SSS",
  "ai": true,
  "infiniteHealth": true
}
```

The actual game could offer optional frame-data overlays, contact-volume visualization, input history, damage statistics, frame advance and replay rewind through deterministic reconstruction. This would be particularly useful for debugging Zeta on physical hardware.

Training configurations should be serializable into reproducible encounter specifications for automated tests.

### 7.4 Arsenal and technique encyclopedia

The player should be able to inspect the game's entire combat vocabulary.

Example technique page:

```text
┌────────────────────────────────────────┐
│ ARSENAL                    BOXER / 04  │
│ ────────────────────────────────────── │
│                                        │
│        LIVE 3D CHARACTER PREVIEW       │
│              (pose loop)               │
│                                        │
│ REAR UPPERCUT                          │
│ [X] [X] [Y]     String terminator      │
│                                        │
│ STARTUP 13f   ACTIVE 4f   RECOVERY 22f  │
│ Launches a target. Base style: 28.     │
└────────────────────────────────────────┘
```

Rather than showing static illustrations, render the actual character and move animations inside the menu. This requires reusable animation playback, isolated preview scenes and data-driven action descriptions. Those become useful capabilities for the general Zeta SDK.

### 7.5 Post-run judgment screen

TND should record more than the highest floor. A proposed results screen:

```text
               THE PALACE / JUDGMENT
             SAINTS SHALL SCREAM
                      SSS

FLOOR REACHED     24     BODIES DESTROYED  137
MAXIMUM COMBO     86     SILVER STINGS      42
TIME SURVIVED  18:42     DAMAGE RECEIVED   219

STANCE DISTRIBUTION
TANK 32%  |  BOXER 44%  |  RUN 24%

REPLAY     DESCEND AGAIN     RETURN
```

These are illustrative statistics, not an actual recorded run.

Collect enough information to describe a player's fighting style. Possible measurements include stance distribution, effective action diversity, rhythm streaks, successful counters, evasions, environmental impacts, aerial contacts, critical damage and health lost.

This creates a natural connection between a satisfying player-facing progression system and the future reciprocal intelligence system.

### 7.6 Additional menus and facilities

| Menu | Purpose | Zeta capability exercised |
|---|---|---|
| Configuration | Audio, display, input and accessibility | Persistent settings |
| Save profiles | Multiple player histories | Storage management |
| Archives | Lore, enemy records and discoveries | Text and image composition |
| Theater | Replay browsing and playback | State reconstruction |
| Challenge editor | Configure encounter parameters | Data-driven world creation |
| Records | Personal bests and medals | Persistent statistics |
| Pause | Resume, restart, controls, diagnostics | Overlay transitions |
| System laboratory | Hardware counters and regression tools | Developer instrumentation |

Retain the main campaign as an independent game mode rather than forcing all narrative development into the endless Palace. The Palace should continue to function as the most concentrated expression of TND's combat systems.

---

## VIII. Develop a Zeta-native UI and menu engine

The menu proposals should not be implemented as isolated handcrafted screens. They should result in a reusable UI subsystem for Zeta.

P128's image-plate system is an appropriate starting point, but four plates and a word per pixel will become restrictive for richer interfaces.

A full 320 × 288 plate contains 92,160 words, approximately 360 KiB. Loading one through the current maximum 4,096-word far-memory transfer requires at least 23 requests, excluding setup and contention. That is nearly 0.4 seconds if one request occurs per frame.

### 8.1 Proposed UI architecture

Create a retained, lightweight interface model supporting containers, text, image panels, focusable elements, scrolling lists and animation tracks.

```text
UI_NODE
  type
  parent
  position
  dimensions
  style
  content_reference
  focus_neighbors
  animation_reference
  flags
```

The CPU manages layout, state and D-pad navigation. The renderer consumes the resulting presentation commands.

Use integer coordinates, explicit clipping and deterministic transition curves. Floating-point layout is unnecessary for the Pocket's display.

### 8.2 Indexed plates and font atlases

Investigate extending the GPU's plate format to support palette-indexed images.

| Full-screen format | Theoretical storage | Relative to existing plate |
|---|---:|---:|
| 32-bit plate | 360 KiB | 100% |
| RGB555 packed | 180 KiB | 50% |
| 8-bit indexed | 90 KiB | 25% |
| 4-bit indexed | 45 KiB | 12.5% |

These values exclude palettes, depth, transparency metadata and alignment. A 4-bit indexed menu asset would occupy one eighth of the current full-word plate storage before auxiliary metadata.

For menu and HUD elements, a constant depth value per rectangle may be sufficient rather than storing depth with every pixel.

Introduce separate transparency semantics for indexed assets, such as a reserved transparent index or an explicit coverage mask.

Font atlases, glyph placement and palette-based colour changes could replace large collections of individually rendered text images. Preserve the existing broad-nib TND typography as an actual font resource.

This would improve both the game and the console's general application-development capability.

### 8.3 Presentation features

| Primitive | Applications |
|---|---|
| Glyph run | Text, lore, technique descriptions |
| Indexed sprite | Icons, menu images |
| Scissor rectangle | Scrolling lists and panels |
| Stretchable panel | Dialogs and selection backgrounds |
| Affine sprite | Rotating seals and emblems |
| Palette modulation | Rank colours and animation |
| Layer blending | Menu transitions |
| Rectangular wipe | Scene changes |

These can initially be compiled into existing Zeta commands in software. Hardware acceleration should follow once the menu engine identifies which primitives actually consume significant frame time.

The same approach used for developing the CPU ISA should govern UI hardware development.

---

## IX. Audio: make combat sound overwhelming

The existing adaptive soundtrack is an important foundation, particularly because rank changes happen at musical bar boundaries.

The next audio system should treat music, impact sound and environmental sound as coordinated but separate layers.

### 9.1 Impact synthesis

Each impact event should select a sound profile constructed from several components:

| Layer | Temporal character | Purpose |
|---|---|---|
| Transient | Sharp, short, high-energy onset | Contact definition |
| Body resonance | Lower-frequency decaying pulse | Physical weight |
| Fragment texture | Irregular, noisy decay | Demonic destruction |
| Environmental tail | Longer, attenuated resonance | Space and aftermath |

A high-severity strike would have a sharp transient, a lower-frequency impact, a textured destruction sound and an appropriate environmental tail.

Use deterministic variation derived from the impact event seed so repeated attacks do not sound identical. These profiles are conceptual sound design, not measured or generated TND audio.

### 9.2 Dynamic music arrangement

Extend rank-based section selection into an arrangement system.

A possible three-layer arrangement:

- Foundation: persistent harmonic or rhythmic bed.
- Pressure: percussion, bass and aggression layers.
- Ascension: additional instrumentation activated by sustained mastery.

The layers should remain musically synchronized.

P128 currently streams one recorded song page per frame through DMA2. Multiple simultaneous streamed stems would require additional bandwidth, memory and audio scheduling capacity.

Evaluate compressed stems, cached phrase segments and procedural percussion before expanding the physical streaming system.

### 9.3 Audio spatialization

Investigate inexpensive stereo panning, distance attenuation and low-pass filtering for enemy movement and attacks.

Sound should tell the player about nearby threats even outside the close camera's view. Give the Tyrant, underlings and pawns distinct movement and attack signatures.

This is both atmosphere and gameplay communication.

### 9.4 Temporal audio effects

During slowdown and hitstop, the audio system could selectively alter pitch, decay, filtering and music intensity.

Do not automatically slow the entire soundtrack with the simulation clock. Maintain a distinct audio clock, preserving sample-accurate event scheduling.

A deliberate contrast between suspended motion and uninterrupted musical momentum could make TND's temporal mechanics considerably more dramatic.

### 9.5 Potential Zeta audio extensions

If profiling justifies them, investigate additional wave-page streaming support, sample interpolation, per-channel panning, envelope generation, deterministic filters and simple ADPCM decoding.

The audio engine should be tested independently with stress cartridges before these capabilities are incorporated into the main game.

---

## X. Persistent progression, save architecture and world memory

The current Palace has known issues in how runs and best ranks are saved. These should be corrected before introducing a comprehensive progression system.

### 10.1 Versioned save records

Use a versioned, validated format rather than extending arbitrary fixed addresses indefinitely.

```text
TND_SAVE
  magic
  format_version
  generation
  profile_id
  payload_length
  checksum
  profile
  settings
  progression
  discoveries
  statistics
  replay_index
  adaptive_world_state
```

The proposed format should be designed against the actual SD-slot and save-device semantics. Use redundant save generations or another atomic-commit scheme so an interrupted write does not destroy the previous valid record.

Because the current SD path has multi-frame latency, persistence should operate through an explicit state machine rather than blocking gameplay.

The existing card-deployment procedure must continue preserving `card.bin`.

### 10.2 Progression without undermining mastery

Avoid making the player's principal combat advantage come from permanent statistical upgrades. The Palace is compelling because the player's skill is the progression system.

Permanent unlocks could instead include new chambers, encounter variants, technique challenges, alternate appearances, soundtrack arrangements, historical records and different starting conditions.

If new weapons or combat abilities are introduced, favor sidegrades that alter the player's tactical vocabulary over straightforward damage inflation.

### 10.3 Semantic performance records

In addition to controller tapes, store compact summaries of player behavior.

```text
RUN_SUMMARY
  cartridge_identity
  encounter_seed
  final_floor
  elapsed_frames
  stance_occupancy[3]
  stance_transition_counts[9]
  move_histogram
  target_zone_histogram
  damage_sources
  rhythm_statistics
  successful_counters
  evasion_statistics
  environmental_impacts
  replay_reference
```

The controller tape remains the canonical record of inputs. Semantic records provide efficient indexing and interpretation.

They should be reproducible from the tape and corresponding cartridge rather than becoming an independent and potentially inconsistent history.

### 10.4 Longer controller tapes

The recent recordings stopped at 8,189 input runs, approximately 16 minutes of observed play.

First identify the actual allocation constraint. Then introduce segmented recording with validated chunks and asynchronous flushing where the hardware permits it.

Useful additions include periodic state checkpoints, per-chunk integrity hashes and a replay index. A checkpoint might contain compressed state sufficient to resume deterministic execution without replaying the entire session from boot.

This enables long recordings, replay seeking, reconstruction of individual encounters and recovery from partially written recordings.

For distributed replay sharing, add a genuine cryptographic digest covering the cart identity, tape chunks, configuration and initial state.

The existing lightweight frame seal remains useful for fast differential debugging, but it should not be treated as a security primitive.

---

## XI. The reciprocal Palace

This is the longer-term research direction that distinguishes TND from simply developing another character-action game.

The Palace can eventually remember the player, recognize their habits and construct experiences that respond to them.

```mermaid
flowchart TD
    A[Reconstruct: recover actual performance from tape] --> B[Interpret: extract mechanical and behavioral tendencies]
    B --> C[Remember: update compact persistent player model]
    C --> D[Respond: select new encounters and world conditions]
    D --> E[Verify: measure player response]
    E --> A
```

The intelligence does not initially need to be a neural network. It needs a reliable representation of player behavior and a means of evaluating possible responses.

### 11.1 A compact player model

Represent the player through several distributions rather than a single skill rating.

The following profiles illustrate possible modeling dimensions on a hypothetical five-point scale. Actual dimensions should be learned and validated using recorded play.

| Profile | Precision | Fist combat | Mobility | Aerial control | Rhythm | Defense |
|---|---:|---:|---:|---:|---:|---:|
| Kinetic specialist | 2 | 3 | 5 | 5 | 2 | 4 |
| Technical boxer | 3 | 5 | 2 | 2 | 5 | 4 |
| Precision fighter | 5 | 3 | 2 | 2 | 4 | 5 |
| Balanced master | 4 | 4 | 4 | 4 | 4 | 4 |

A real model would derive these measurements from opportunities as well as outcomes. For example, low aerial attack frequency does not necessarily mean poor aerial skill if the arena provided few aerial opportunities.

The Palace should distinguish what the player prefers, what they can do and what they have not yet discovered.

### 11.2 Encounter selection as an optimization problem

Given a compact player model, generate a small set of valid encounter candidates.

Score candidates according to their expected challenge, novelty, opportunities for expression, repetition and hardware cost.

Illustrative objective:

$$U(e)=w_1C(e)+w_2N(e)+w_3E(e)-w_4R(e)-w_5B(e)$$

- C represents suitability of challenge.
- N represents novelty.
- E represents expressive opportunities.
- R penalizes recently repeated encounters.
- B represents estimated resource-budget pressure.

The world should not simply identify the player's favorite strategy and invalidate it. Sometimes it should challenge that strategy. Sometimes it should reward it. Sometimes it should present circumstances where an unfamiliar technique becomes attractive.

### 11.3 Implementation stages

Start with deterministic player statistics and authored encounter policies. Then introduce learned or optimized policy tables. Finally investigate small quantized models running directly on Zeta if the earlier stages demonstrate that additional model capacity is necessary.

This provides a legitimate AI workload for the console without making a neural accelerator an architectural prerequisite.

If an external AI agent generates encounters, the resulting encounter specification must be versioned and captured in the replay record. A nondeterministic external service should not silently become part of the game's execution law.

The desired result is a world that exhibits persistent responsiveness to its player while remaining experimentally reproducible.

---

## XII. Push Zeta on every architectural front

TND should become a collection of demanding architectural workloads, not simply one increasingly large cartridge.

| Zeta subsystem | TND workload driving development |
|---|---|
| CPU | Combat interpreters, enemy minds, UI, adaptive policies |
| ISA | Instruction density and fixed-point operations |
| Compiler | Overlay linking, code generation, data-driven behavior |
| Memory | Animation streaming, persistent world state |
| GPU geometry | Bodies, destruction, elaborate arenas |
| GPU rasterization | Decals, trails, particles, blending |
| GPU presentation | Fonts, menus, image plates, transitions |
| Audio | Adaptive music, layered impacts, spatial sound |
| Storage | Save profiles, replay archives, world memory |
| Input | Contextual gestures, remapping, timing analysis |
| Verification | Deterministic simulation and hardware equivalence |
| AI | Player modeling and encounter synthesis |
| SDK | Reusable tools derived from the actual game engine |

### Proposed Zeta architectural generations

| Generation | Mandate |
|---|---|
| Zeta-0 — Foundation | Preserve the existing machine and its specification. Recover program headroom, improve overlays, establish stable engine interfaces and complete TND using the current architecture wherever feasible. |
| Zeta-1 — Expression | Proposed graphics, instruction-density, audio and UI extensions. Support richer geometry, destruction, effects and presentation. Keep changes compatible where practical. |
| Zeta-2 — Memory | Proposed persistent world modeling, larger replay histories, efficient policy evaluation and reciprocal environment generation. |

These generation names are suggested architectural milestones, not established Zeta releases. Whether any particular extension fits the Pocket's FPGA must be determined through synthesis, timing closure, memory-bandwidth measurements and physical testing.

---

## XIII. Verification and engineering discipline

The expansion should preserve the regression practices already established by P128 and extend them to cover the new systems.

Every feature should have a witness: a deterministic sequence of inputs that demonstrates its behavior.

### Required verification suites

| Suite | What it must establish |
|---|---|
| Combat | Damage, contact, cancellation and state transitions |
| Destruction | Correct fragment spawning and resource reclamation |
| Effects | Bounded queues and deterministic presentation |
| Enemy AI | Legal actions, coordination and recovery |
| Temporal | Correct behavior across slowdown and hitstop |
| Rendering | Depth, clipping, blending and geometry admission |
| Audio | Sample timing, streaming and transition correctness |
| Menus | Navigation, asset loading and overlay transitions |
| Persistence | Interrupted writes, migration and recovery |
| Replay | Reproduction, checkpoints and integrity |
| Adaptation | Reproducible encounter selection |
| Hardware | FPGA resource utilization and frame timing |

### Stress-test cartridges and tapes

Create specialized workloads in addition to ordinary TND gameplay.

| Workload | Stress target |
|---|---|
| ZETA MASSACRE | Maximum-impact combat, overlapping bodies, particles, destruction and environmental residue. |
| ZETA CATHEDRAL | Large architectural geometry, depth precision, culling, decals and vertical movement. |
| ZETA ORCHESTRA | Maximum audio-channel activity, streamed music, effects and sample-positioned events. |
| ZETA TERMINAL | Dense interface rendering, text, scrolling, animations and overlay transitions. |
| ZETA MEMORY | Extended recording, asset prefetch, far-memory scheduling and interrupted persistence. |
| ZETA RECIPROCAL | Persistent player modeling and deterministic adaptive encounter selection. |

These could eventually become a public Zeta conformance and performance suite.

Record FPGA resource utilization, timing margins, maximum frame cost, instruction fuel consumption, cache stalls, memory-transfer contention, geometry rejection and queue high-water marks.

Do not rely only on average frame rates. P128's four sampled busy frames are insufficient to establish a comprehensive worst-case performance bound.

---

## XIV. Recommended implementation sequence

| Phase | Focus | Scope | Acceptance criterion |
|---|---|---|---|
| 01 — Liberation | Architectural restructuring | Bootstrap overlay, memory ownership, compact combat descriptors, transfer scheduling and existing bug fixes. | Recover sufficient IMEM and DMEM reserve. |
| 02 — Hyperviolence | Impact and destruction | Unified impact events, bounded particles, fragments, persistent arena damage and layered impact audio. | Stress-test the most destructive legal encounter. |
| 03 — Kinetic supremacy | Combat expansion | Aerial enemy states, contextual attacks, momentum transfer, stance links and execution opportunities. | Demonstrate new mechanics without compromising existing responsiveness. |
| 04 — The complete title | Menus and progression | Frontend, Crucible, Arsenal, Archives, Theater, settings, save profiles and post-run judgment. | Validate all transitions and persistence on hardware. |
| 05 — The living Palace | World and enemy expansion | Vertical chambers, tactical archetypes, encounter modifiers and varied floor progression. | Establish materially different encounters using the same combat vocabulary. |
| 06 — Zeta ascends | Hardware development | Profile the expanded game and implement justified GPU, ISA, memory and audio extensions. | Demonstrate measured improvements under the same workloads. |
| 07 — The reciprocal | Adaptive intelligence | Extended tapes, semantic performance records, persistent player models and adaptive encounter selection. | Demonstrate reproducible adaptation across multiple sessions. |

Phases are suggested milestones rather than a rigid release schedule. Earlier hardware changes may be necessary if measurements establish that a feature cannot meet its budget on the current machine.

---

## XV. Initial implementation directive

The following is the immediate mandate for the coding agent working on Zeta.

### TND Ascension — Engineering Mandate

Use the P128 Palace implementation as the behavioral baseline. Preserve the existing cartridge, deterministic execution law, cross-verification requirements and 60 Hz presentation.

Evolve Tear Not Demon into a complete, hyperviolent character-action flagship that deliberately exercises every major subsystem of Zeta.

Begin by auditing the generated executable, memory allocations, overlay organization, transfer scheduling and dynamic instruction traces. Recover architectural headroom before introducing major additional systems.

The first new gameplay subsystem shall be a unified impact-event architecture. Damage, physical reaction, destruction effects, particles, camera, hitstop, audio and style shall consume coordinated impact information under explicit deterministic resource limits.

Develop stylized demonic destruction, persistent environmental residue, aerial combat, momentum-dependent reactions and contextual executions. Preserve the player's control and the mechanical significance of the tank, boxer and run stances.

In parallel, generalize the existing overlay architecture into a reusable frontend and mode system. Implement the main menu, Palace selection, training laboratory, technique encyclopedia, replay theater, post-run statistics, archives and persistent configuration. Render character and combat previews using the actual game engine where practical.

Use these requirements to identify architectural improvements to Zeta. Evaluate instruction-density improvements, particle batching, mesh instancing, indexed plates, glyph rendering, animation compression, depth correctness, audio streaming and persistent memory services. Specify and benchmark each extension before modifying the hardware implementation.

The Palace shall increasingly challenge the player through enemy behavior, environmental topology and encounter composition rather than indefinite statistical inflation.

Preserve the controller tape as the canonical history of player input. Introduce versioned semantic performance records and eventually use them to drive deterministic adaptive encounters.

Maintain compatibility with existing cartridges where practical. Every new capability must include regression tests, resource accounting, reproducible witnesses and an explicit description of its effects on the Zeta execution law.

Do not sacrifice correctness for additional features. Do not hide resource failures through unpredictable behavior. Do not expand hardware merely to imitate existing consoles.

**Let the requirements of TND determine what Zeta needs to become.**

---

## The ultimate vision

> TEAR NOT DEMON: ASCENSION  
> A ZETA ORIGINAL
>
> THE BODY — Violence  
> THE MACHINE — Expression  
> THE WORLD — Memory

Position TND somewhere between the mechanical expression of *Devil May Cry*, the physical brutality of *God Hand*, the spatial violence of *Ninja Gaiden* and the oppressive atmosphere of *Resident Evil*, while maintaining its own movement language and technological identity.

The important distinction is that those games were built for established machines. TND and Zeta are being developed simultaneously.

The most interesting outcome would not be merely a game that demonstrates how many polygons Zeta can draw. It would be a game that continually forces Zeta to acquire new computational capabilities: richer bodies, better animation, greater persistence, more expressive interfaces and eventually an intelligence that understands how the player inhabits its world.

### Engineering qualification

This proposal introduces substantial new software and hardware capabilities. Menu mockups, resource targets, encounter archetypes and architectural generations are design proposals. Their feasibility has not been verified against the actual Verilog, FPGA synthesis reports or current repository beyond the supplied P128 reference. The first implementation priority remains recovering headroom and establishing measurements before expanding the machine.

The original chat's interactive controls, charts and illustrative visuals have been converted into static tables, formulas, textual wireframes and Mermaid diagrams for portability. This document specifies a direction; it does not claim that the proposed changes have been implemented.
