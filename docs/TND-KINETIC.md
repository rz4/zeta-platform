# Kinetic Character Action -- the physical expression of violence

The player's design philosophy for TND (2026-12-02), kept as he wrote it. It governs docs/TND-ASCENSION.md: every
mechanic there is judged by the question at the end of this document.

(In the paste the symbols of section 5 were lost; from his own list they are, in order: p position, v velocity,
theta orientation, h elevation, s stance, phi the phase of the current action; u_t the player's input, W_t the
world. The two "illustrative" figures he refers to -- the attack sequences and the two fighting signatures -- did
not come through as data.)

---

### The physical expression of violence

I think there is a genuine design philosophy here worth formalizing, independently of TND and even independently of Zeta.

The central idea is that violence in a game can be a form of physical expression, in much the same way that dancing, boxing, gymnastics or parkour are forms of physical expression. What matters is not exclusively what the player accomplishes, but how they accomplish it through their command of the body, space, momentum and time.

Traditional character-action games offer expression primarily through an extensive vocabulary of attacks and their combinations. Kinetic character action would place greater emphasis on the physical conditions from which those attacks emerge.

The distinction is subtle but consequential.

In TND, the player can decide how to approach an enemy, how much momentum to carry, how to manipulate their own trajectory, when to slow time, which part of the enemy to strike and where to send the enemy afterward. These decisions are interconnected.

The attack is not necessarily the beginning of the action. It is the culmination of a physical sequence that may have begun several seconds earlier.

That is where I would establish the philosophical foundation of the subgenre.

### 1. The body as the primary instrument

In kinetic character action, the protagonist's body is the primary instrument through which the player expresses themselves.

Weapons extend that instrument. They do not define it.

TND already expresses this through its three stances:

**Tank — violence through stillness.** Deliberation, orientation, precision and commitment. The player controls the fight through disciplined positioning.

**Boxer — violence through cadence.** Pressure, proximity, repetition, interruption and timing. The player establishes a rhythm and breaks the enemy's rhythm.

**Run — violence through momentum.** Acceleration, elevation, trajectory and impact. The player's movement becomes the attack.

There is an almost martial philosophical distinction between these three modes.

Tank establishes control over space. Boxer establishes control over another body. Run establishes control over one's own movement.

The advanced player learns to unite them.

I would consider the seamless transition between these physical states more important to TND's identity than any particular weapon, special move or enemy.

### 2. Violence as a consequence of movement

An important distinction should be made between an attack animation and a physical action.

An attack animation represents a predefined movement that produces an expected result. A physical action operates within a system whose current conditions influence the result.

TND already contains elements of the latter.

The lance-to-slide mechanic, for instance, carries information about the height of the player's previous movement into the speed of the resulting slide. The slide can then alter the positions of multiple enemies.

That is a small but genuine causal chain.

I would expand this into a general design principle: movement should retain meaning after the movement has ended.

A jump should influence a landing. A landing should influence an attack. An attack should influence an enemy's trajectory. That trajectory should influence the next opportunity.

The game becomes a continuous exchange of physical consequences.

This does not require realistic physics. TND is supernatural, exaggerated and stylized. What it requires is consistent, discoverable physical logic.

A player should be able to anticipate what will happen, deliberately manipulate the conditions and recognize why the result occurred.

### 3. The six dimensions of kinetic expression

I would formalize kinetic character action around six dimensions of player control.

| Dimension | Player expression                                   |
| --------- | --------------------------------------------------- |
| Space     | Where violence occurs                               |
| Momentum  | How movement becomes force                          |
| Time      | When violence occurs and at what pace               |
| Rhythm    | How actions are organized into sequences            |
| Power     | How mastery changes destructive capability          |
| Contact   | How force is exchanged between bodies and the world |

Contact is an important addition to the original five dimensions we discussed. It distinguishes movement for its own sake from movement that acquires meaning through interaction.

A skilled player is not necessarily someone who maximizes every dimension simultaneously. Someone who fights almost entirely through stillness, timing and precise contact could be just as expressive as someone who spends most of the encounter airborne.

Kinetic character action should support multiple legitimate physical identities.

### 4. Rhythm as a signature of the player

The rhythm system may be one of TND's most original contributions to this philosophy.

There is a difference between mechanical repetition and rhythmic repetition.

A player randomly pressing X repeatedly is expressing relatively little control. A player establishing a deliberate cadence, interrupting that cadence with a heavy attack and returning to it is expressing something considerably more complex.

Music operates through a similar principle. Repetition creates anticipation. Variation acquires meaning because anticipation exists.

I would eventually develop the existing rhythm mechanic into a more general understanding of the player's cadence.

The system could recognize alternating intervals, recurring sequences, deliberate pauses, accelerations, syncopation and transitions between stances.

Importantly, TND should not become a rhythm game. The player should not be required to synchronize their attacks to a predetermined musical beat.

The player creates the rhythm.

The world listens.

The soundtrack could eventually respond to that rhythm, rather than merely responding to the player's rank. This would make two equally skilled players produce noticeably different audiovisual experiences.

### 5. The conservation of expression

I would introduce a design concept called kinetic continuity.

In physical terms, TND would track a set of properties describing the player's current condition:

K_t = (p, v, theta, h, s, phi)

-- position, velocity, orientation, elevation, stance, and the phase of the current action.

The next action should depend meaningfully on this condition, rather than always starting from an identical neutral state.

K_{t+1} = F(K_t, u_t, W_t)

Here, u_t represents player input and W_t represents the surrounding world.

The interesting design question is how much of the previous condition survives a transition.

If every attack resets momentum, orientation and movement, physical continuity is lost. Conversely, if every property is preserved without restriction, the character may become uncontrollable.

Kinetic continuity requires selective preservation.

For TND, this could mean that changing from Run to Boxer preserves a portion of forward momentum, allowing the opening strike to emerge from the preceding movement. Transitioning into Tank could convert that momentum into a deliberate planted position, sacrificing mobility for precision.

Every transition becomes a transformation of the player's physical condition.

This is not a proposal to abolish animation commitment. Commitment, recovery and deliberate braking are essential. The player should be able to feel the difference between redirecting momentum and bringing it to an abrupt end.

### 6. Enemies as physical participants

Enemies in kinetic character action should be more than sources of incoming attacks and reservoirs of health.

They should possess physical histories of their own.

Consider an encounter involving three demonic bodies.

In a conventional damage-oriented encounter, the player might eliminate them individually. In a kinetic encounter, the player could reposition one, interrupt another and use the resulting arrangement to create a completely different offensive opportunity.

The interesting variable is no longer exclusively remaining enemy health. It is the configuration of the encounter.

TND already has the foundations of this through bowling, dragging, knockback and wall collisions.

I would build upon those interactions before developing dozens of additional attacks.

Ten moves that meaningfully interact with one another, the environment and enemy states can produce more expressive possibilities than a hundred moves that operate independently.

That is how TND could achieve considerable mechanical depth without an enormous executable or animation library.

### 7. Hyperviolence as an aesthetic of consequence

Hyperviolence should not simply mean that TND has more gore than other games.

Its aesthetic should emerge from the relationship between the player's actions and their disproportionately powerful consequences.

The player establishes momentum, timing and position. The world responds through exaggerated physical reactions, destruction, sound, lighting and temporal distortion.

The violence communicates the player's degree of control.

I would establish an aesthetic progression:

- **D–C — Struggle.** Heavy movement, restrained impacts, oppressive atmosphere.
- **B–A — Control.** Increasingly coherent sequences and stronger physical reactions.
- **S–SS — Dominance.** Overwhelming momentum, destructive contacts and musical escalation.
- **SSS — Transcendence.** The full audiovisual intensity of the machine becomes available through mastery.

The lower ranks are important because they establish contrast. If every ordinary action produces an overwhelming audiovisual response, the player loses the ability to recognize exceptional performance.

Silence makes impact meaningful. Stillness makes speed meaningful. Restraint makes excess meaningful.

TND should be capable of all three.

I would also allow the environment to retain a history of combat. Stains, broken geometry, displaced objects and demonic remains could give each encounter a persistent visual identity.

The player should be able to stand in the arena after an extraordinary fight and recognize what they have done.

### 8. Style as an emergent condition

TND's style system already differs from a purely cosmetic scoring mechanic because it directly affects damage.

I would develop that concept further, treating style as an emergent condition of the player.

Imagine three stages of mastery:

- Mechanical mastery: The player understands how to perform individual actions.
- Kinetic mastery: The player understands how those actions transform physical conditions.
- Expressive mastery: The player develops a recognizable personal way of combining those transformations.

The highest levels of style should increasingly recognize the third stage.

Rather than endlessly adding scoring bonuses, the game could identify mechanically meaningful sequences. For example, moving through several stances while maintaining control of a single encounter, preserving momentum through transitions or deliberately manipulating enemy positions to create a subsequent opportunity.

However, there is a danger here.

If style becomes too closely associated with maximum damage, the most efficient scoring pattern could suppress experimentation. Players might discover a dominant rotation and repeat it indefinitely.

TND should reward both effectiveness and expression without making them perfectly synonymous.

An unusual, technically difficult sequence should remain satisfying even when it is not the fastest way to eliminate the Tyrant.

That distinction is essential if the game is intended to support genuine individuality.

### 9. The enemy as a dance partner

This is where the reciprocal intelligence becomes philosophically interesting.

Physical expression requires something to respond to it.

An empty arena can allow the player to demonstrate movement. But a living encounter allows them to demonstrate judgment, improvisation and adaptation.

The enemy's function is therefore not simply to obstruct progress. It is to provide resistance against which the player's expression acquires meaning.

A predictable opponent can be mastered. A responsive opponent can continually reveal new dimensions of mastery.

The eventual adaptive Palace should learn how the player likes to move, how they establish rhythm, when they become aggressive and how they respond to pressure.

But it should not simply counter every preferred behavior. That would be frustrating rather than expressive.

Sometimes the world should present an opportunity perfectly suited to the player's strengths. Sometimes it should introduce an unfamiliar situation. Sometimes it should disrupt an established rhythm and invite improvisation.

The intelligence should be evaluated by whether it helps the player discover new ways of playing.

That would give the reciprocal a concrete purpose.

### 10. What separates kinetic character action as a subgenre?

I would avoid defining the genre through speed, violence or acrobatics alone. Many existing games possess those qualities.

Instead, I would establish a set of structural distinctions.

| Design dimension   | Conventional character action emphasis | Kinetic character action emphasis      |
| ------------------ | -------------------------------------- | -------------------------------------- |
| Primary vocabulary | Attacks and weapons                    | Physical states and transformations    |
| Movement           | Positions the player for combat        | Constitutes combat                     |
| Combo              | Sequence of selected moves             | Continuous chain of consequences       |
| Animation          | Execution of a technique               | Expression of a physical condition     |
| Style              | Variety and execution quality          | Variety, rhythm and kinetic continuity |
| Environment        | Stage for combat                       | Participant in combat                  |
| Enemies            | Opposition                             | Opposition and physical opportunity    |
| Mastery            | Knowledge and execution of techniques  | Manipulation of physical relationships |
| Identity           | Preferred moves and weapons            | Preferred way of inhabiting the world  |

These are differences in emphasis, not absolute boundaries. Existing character-action games already contain kinetic elements.

For the proposed subgenre to become meaningful, those elements need to become the organizing principle of the entire game.

A useful test would be this:

> Can two players perform nominally the same attacks, yet produce substantially different fights because of their different use of movement, timing, momentum and physical interaction?

If the answer is consistently yes, the game is approaching kinetic character action.

### 11. The relationship with Zeta

There is something particularly appropriate about developing this genre on your own console.

Zeta expresses computational behavior through explicit state transitions. TND expresses physical behavior through explicit combat transitions.

The two projects share a structural affinity.

Every frame, the player's input changes the state of the machine. Across thousands of frames, those changes collectively produce an individual performance.

Zeta can retain the conditions under which that performance occurred and reconstruct it later.

This means that a TND controller tape is potentially more than a replay. It is a compact record of someone's physical expression inside a computational world.

You could eventually compare two players without reducing them to their scores.

A player's fighting signature could become something they develop over time. Other players could study it, reconstruct it, learn from it or encounter AI opponents partially informed by it.

This is where TND's game design, Zeta's deterministic architecture and your reciprocal intelligence research could converge.

It remains a research ambition, but the underlying recording and reconstruction mechanism already exists.

### The Kinetic Character Action Manifesto

1. The body is the primary instrument. Weapons are extensions of physical expression.
2. Movement is combat. Traversal, positioning and attacks belong to a continuous system.
3. Momentum carries meaning. Previous actions influence subsequent possibilities.
4. Time is controllable. Speed, stillness, commitment and interruption are expressive tools.
5. Rhythm belongs to the player. Repetition can demonstrate mastery.
6. Contact transforms the world. Violence creates physical consequences beyond damage.
7. Enemies provide resistance and opportunity. Their behavior enables improvisation.
8. Power is earned through performance. Mastery changes the sensation of playing.
9. Expression precedes optimization. Multiple individual fighting identities must remain viable.
10. The world remembers. A performance can leave physical, historical and behavioral traces.

The tenth principle is especially relevant to TND and Zeta. I would consider the first nine sufficient foundations for the broader subgenre, even on machines without deterministic replay or adaptive intelligence.

### The identity of Tear Not Demon

**The physical expression of violence.**

Space. Momentum. Time. Rhythm. Power. Contact.

I would use kinetic character action as the mechanical identity and the physical expression of violence as the artistic identity.

The former describes what the player does. The latter describes what the experience means.

And I would establish one question as the governing criterion for every future mechanic:

**Does this give the player a new way to express themselves physically?**

If a new weapon, enemy, graphical capability, animation or environmental interaction satisfies that criterion, it belongs in TND. If it merely increases the quantity of content, its value is secondary.

The most compelling eventual outcome would be watching two experienced players fight their way through the same Palace and being able to distinguish them purely by their movements.

Not by their character appearance, equipment or score.

By the way they fight.
