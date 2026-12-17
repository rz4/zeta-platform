# Kinetic Character Action -- the physical expression of violence

The player's design philosophy for TND (2026-12-02), kept as he wrote it. It governs games/tnd/docs/TND-ASCENSION.md: every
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

---

# Part II -- A Theory of Embodied Combat

(His second note, the same day, kept as he wrote it. In §7 the symbols were lost in the paste; from his own list:
u input, K the player's physical state, E the enemy's state, W the environment, H relevant recent history. His
illustrations -- the airborne situation's continuations, the resistance curve, the combat phrase, the two state
graphs -- came through as captions only.)

I think there is a deeper distinction to make between TND and conventional character action.

Most action games give the player authority over a character's actions. TND is moving toward giving the player authority over a character's physical existence.

That is a different design problem.

The player is concerned with where the character's weight is, where his momentum is carrying him, how he is oriented, what phase of movement he occupies, what is within reach and what will happen if he makes contact with something.

The objective is to reach a point where the player no longer thinks predominantly in terms of moves. They begin to think in terms of physical possibilities.

A wall becomes a potential reversal. An enemy becomes a potential collision. Elevation becomes potential force. Stillness becomes preparation. A missed attack becomes movement that might be recovered and redirected.

The fundamental unit of kinetic character action is not the attack. It is the transformation of a physical situation.

### 1. From move space to possibility space

Consider the difference between learning a combo and learning to fight.

A combo is a known sequence of actions. Fighting requires recognizing what the current situation permits.

Traditional character action contains both, but the design of TND could increasingly emphasize the latter.

Suppose the protagonist is airborne, moving forward, with two demons beneath him and a wall ahead. The player has several possible intentions.

The important property is that the player did not enter an abstract menu of five attacks. Their preceding movement created the conditions in which these possibilities became available.

The possibilities are situated.

This suggests that the depth of a kinetic character-action game should not be measured by the number of moves in its command list. It should be measured by the number of meaningful situations its mechanics can generate, and the number of ways those situations can be transformed.

A relatively small vocabulary can produce an enormous expressive space if its actions are composable.

### 2. The grammar of the body

TND's existing controls suggest something more sophisticated than a conventional command system.

The same X button can produce a jab, a dive, a handspring or a slam. Its meaning is determined by the physical state of the protagonist.

I would develop this into a formal grammar of embodied action.

| Input       | Physical intention  | Contextual realization                    |
| ----------- | ------------------- | ----------------------------------------- |
| X — Carve   | Apply force         | Strike, dive, rebound, slam               |
| Y — Special | Resolve or redirect | Terminate a string, lance, slide          |
| A — Jump    | Reposition or evade | Jump, flip, dodge, reverse                |
| B — Shoot   | Project force       | Ordinary, charged, planted or aerial shot |

The physical intentions in this table are proposed design interpretations of the existing controls.

The buttons could increasingly represent fundamental intentions rather than specific techniques.

X means the player wants to impose their body's force upon the world. A means they want to change their physical relationship with it.

The machine determines the precise realization from the current state.

In linguistic terms, the button is a verb, the stance is its grammatical context, and the world provides the object.

This gives TND a language that players can learn intuitively.

It also creates a useful restriction on future development: a new move should ideally be understandable through the existing grammar. Players should occasionally discover that they can perform a new action simply because it seems like the natural thing to do in a particular situation.

That is a powerful form of discoverability.

### 3. Mastery as the perception of opportunities

There is a psychological dimension to this that I find particularly interesting.

A beginner and a master can look at exactly the same arena and perceive fundamentally different things.

**Beginner:** three enemies, a wall and the immediate need to attack.

**Master:** trajectories, collision chains, openings, rebound surfaces and possible sequences.

The game world has not changed. The player's perception of it has.

In ecological psychology, an affordance describes an opportunity for action arising from the relationship between an organism and its environment.

That concept is particularly useful here. A wall affords different actions to a character who can merely walk than it does to a character who can run, flip and rebound.

TND's mastery curve could be organized around the progressive discovery of affordances.

The player initially learns the controls. Then they learn how those controls relate to one another. Eventually, they begin to recognize opportunities that were always present but previously invisible to them.

This is a more satisfying form of progression than simply unlocking stronger attacks.

The experienced player inhabits a richer world without the game having to add anything to it.

### 4. Physical resistance and the sensation of power

One of the mistakes TND could make as it becomes faster and more elaborate is eliminating resistance.

Perfectly frictionless movement, instantaneous turns, universal animation cancellation and attacks without recovery might make a game more immediately responsive. They would also remove much of what gives physical movement its meaning.

Power needs something to overcome.

A haymaker feels powerful because the body commits to it. A rapid turn is meaningful because the character has momentum to redirect. A planted shot matters because movement has been sacrificed for precision.

The three stances already encode different relationships with resistance.

Tank accepts inertia and commitment. Boxer works within short, disciplined intervals. Run accumulates momentum and requires the player to manage it.

The design objective is controllable resistance: the player should encounter physical constraints but possess the techniques necessary to overcome, redirect or exploit them.

This is why I would preserve the eccentricities of TND's control models.

Tank controls, for example, are frequently treated as an outdated limitation. In TND they can become a deliberate martial discipline. The player chooses a physically constrained mode because that constraint provides something valuable.

The ability to alternate between freedom and commitment makes both conditions more expressive.

### 5. Violence as punctuation

There is another way to understand hyperviolence.

Think about the structure of a musical phrase. It contains tension, movement, anticipation, accents and resolution.

A TND encounter could have the same structure.

The player approaches. Establishes a rhythm. Interrupts an enemy. Changes stance. Builds momentum. Delivers an overwhelming impact.

The violence is the punctuation of the sequence.

The implication is that an encounter should have a dynamic range.

Sometimes the protagonist should walk. Sometimes he should stand perfectly still. Sometimes he should fight with measured precision. Sometimes the entire arena should erupt into supernatural destruction.

If TND is always operating at maximum intensity, it cannot communicate escalation.

The most satisfying impact may occur after a prolonged moment of restraint.

This also explains why the adaptive soundtrack matters so much. The game is already beginning to compose an audiovisual interpretation of the player's performance.

I would eventually make the camera, impact effects, environmental responses and music understand the same combat phrase.

Not through predetermined cinematic sequences, but through their common observation of the player's actions.

### 6. The fight as a composition

I would distinguish three levels of combat design.

At the first level, the designer authors moves.

At the second level, the designer authors combinations of moves.

At the third level, the designer authors a system of physical relationships through which the player composes their own fight.

The third level is where TND should concentrate its development.

Consider these two players fighting the same Tyrant.

**The Executioner** — deliberate footwork, narrow movements, precise contacts, rhythmic pressure and sudden bursts of force. *Stillness · timing · precision.*

**The Acrobat** — wide trajectories, constant repositioning, aerial approaches, redirection and momentum-driven impacts. *Speed · elevation · continuity.*

Both players could achieve SSS. Both could use the same character, equipment and basic attack vocabulary.

Yet their performances would possess entirely different identities.

This is the difference between customization and expression.

Customization allows the player to select an identity before playing. Expression allows an identity to emerge through playing.

I would much rather have TND produce the latter.

### 7. The physical history of an action

One of the most valuable technical directions would be making the consequences of an action depend more meaningfully on its preceding history.

Currently, TND already carries some history through the height-dependent lance-to-slide conversion, jab counts, rhythm streaks and stance meters.

I would expand that principle.

Consider a strike as a function:

A = F(u, K, E, W, H)

Where u is input, K is the player's physical state, E is the enemy's state, W is the environment and H is relevant recent history.

Under this formulation, pressing X is only one component of the action.

The physical context determines the result.

| Historical property         | Possible consequence              |
| --------------------------- | --------------------------------- |
| Distance recently traveled  | Momentum available for conversion |
| Height recently reached     | Descent intensity                 |
| Recent change in direction  | Rotational commitment             |
| Previous stance             | Transition characteristics        |
| Established rhythm          | Timing and style payment          |
| Previous enemy collision    | Rebound opportunities             |
| Existing body damage        | Altered reaction and destruction  |
| Recent contact with terrain | Available movement continuations  |

These are proposed dimensions, not all implemented P128 mechanics.

The engineering challenge is to retain meaningful history without constructing an enormous simulation.

Zeta is particularly suitable for experimenting with compact state representations. A few carefully chosen fixed-point accumulators could preserve enough information to make an action feel connected to everything that preceded it.

The goal is that the player feels the history of their movement in its consequences.

### 8. How much freedom can a small machine contain?

There is a computer science question hiding inside kinetic character action.

How much expressive complexity can be generated from a small set of deterministic rules?

TND is already approaching this question through hardware constraints. You cannot casually add hundreds of independent gameplay systems when the executable is nearly full.

You have to discover primitives that interact productively.

Suppose a game has 30 attacks. If each attack operates independently, most of its complexity comes from the authored content of those 30 attacks.

Now consider a game with ten physical actions that can interact with momentum, elevation, orientation, enemy states, terrain, timing and one another.

Its content is partially generated by the interaction of those systems.

A useful abstraction would be a directed graph in which nodes are meaningful physical situations and edges are available player actions.

**Reset-oriented combat:** actions largely return to a common condition.

**Kinetic combat:** each action can generate different subsequent possibilities.

The second graph produces depth through connectivity.

This suggests a new kind of benchmark for TND and Zeta: expressive complexity per computational resource.

Rather than asking exclusively how many polygons, entities or animations the machine supports, you could also investigate how many meaningfully different player performances emerge from a bounded computational system.

This would require a careful definition of meaningful difference. Raw state counts would be misleading because tiny numerical variations could inflate them enormously.

But the question itself is worthwhile.

TND could become an experiment in generating large behavioral spaces from compact computational laws.

### 9. Designing for improvisation

A masterful performance should not necessarily be a rehearsed performance.

Some of the most satisfying moments in physical activity occur when something unexpected happens and the person adapts without interrupting their movement.

The same should be possible in TND.

An enemy dodges an intended strike. The player redirects the resulting movement. Another enemy enters the trajectory. The player changes stance, finds a new opening and converts an apparent mistake into a successful sequence.

The fight becomes something the player discovers while performing it.

This requires a different approach to failure.

| Conventional failure      | Potential kinetic interpretation            |
| ------------------------- | ------------------------------------------- |
| Missed attack             | Unspent or redirected momentum              |
| Unsuccessful approach     | New orientation and position                |
| Interrupted sequence      | Opportunity to recover differently          |
| Unexpected enemy movement | Emerging collision or targeting opportunity |
| Poor landing              | Compromised but recoverable physical state  |

Not every mistake should be recoverable. Punishment is necessary, especially at high difficulty.

However, the player should sometimes have the opportunity to transform a mistake through skill.

I would call this expressive recovery.

It could become one of the defining characteristics of advanced TND play: recognizing an undesirable situation and physically transforming it into something useful.

A perfect combo demonstrates execution. A beautiful recovery demonstrates understanding.

### 10. Measuring expression without destroying it

This is probably the hardest design problem you will encounter.

The moment you define a score for expressive behavior, players begin optimizing that score.

If a particular sequence becomes the mathematically best way to reach SSS, some players will abandon everything else. The system intended to encourage individual expression can inadvertently eliminate it.

The solution may be to distinguish three categories of measurement.

**Effectiveness** — did the player survive, control the encounter and defeat the Tyrant?

**Execution** — did the player maintain timing, continuity, precision and defensive awareness?

**Expression** — what recognizable physical characteristics distinguished this performance from another?

The existing SSS system can continue measuring performance and rewarding power. A separate fighting-signature system could describe the player's expression without ranking every characteristic from bad to good.

For example, a player who spends little time airborne is not necessarily inferior to an aerial specialist.

The two players might simply prefer different relationships with space.

This is important for the reciprocal intelligence. It should learn the player's individual tendencies without reducing them to deficiencies that must be corrected.

### 11. The reciprocal: resistance that understands the player

There is a distinction between an adaptive difficulty system and the intelligence you have envisioned for Zeta.

Adaptive difficulty attempts to maintain an appropriate challenge level.

The reciprocal could attempt to maintain an interesting relationship.

That relationship would include recognition, resistance, familiarity, surprise and opportunities for discovery.

A traditional difficulty director might observe that the player relies heavily on slides and introduce enemies that resist sliding.

A reciprocal Palace could do something richer. It could construct situations in which the player's established slide technique has an entirely new application, or design an encounter where their familiar approach unexpectedly connects with another system.

The distinction is between an intelligence that merely prevents success and one that expands the player's understanding of the game.

This gives us a concrete research hypothesis:

> An environment that understands and responds to a player's physical expression can increase the diversity and depth of that expression over time.

That is measurable.

You could compare players interacting with a static Palace against players interacting with a reciprocal Palace. Examine whether they discover more techniques, develop more varied trajectories, sustain engagement, improvise more frequently or retain a stronger individual fighting signature.

The controller tapes give you a way to examine that behavior reproducibly.

This would not demonstrate consciousness. It would demonstrate whether persistent computational observation and adaptation can deepen the expressive relationship between a player and a simulated world.

That is already a substantial research problem.

### 12. The body, the machine and the world

I think the deepest philosophical connection between TND and Zeta lies in embodiment.

You, the physical person, interact with a physical machine through a controller. Your input is interpreted through a computational law. That law realizes another body inside another world.

Your physical intentions acquire a different physical existence.

Over time, the controller becomes less noticeable. The player begins anticipating the simulated body's movement as though its physical capabilities were an extension of their own.

This is what I would regard as the highest achievement of kinetic character action.

The player stops consciously translating intention into button presses. They simply intend to move, evade, strike, redirect or accelerate.

The machine disappears from conscious attention precisely because its physical laws have become familiar.

And yet Zeta can preserve and reconstruct the entire experience.

That gives TND an unusual dual identity. It is an intensely subjective experience for the person playing it, but an objectively reproducible computational process for the machine.

### Where I would take TND next

I would concentrate the next generation of gameplay development on six principles:

| Principle                | Concrete direction                                                             |
| ------------------------ | ------------------------------------------------------------------------------ |
| Kinetic continuity       | Preserve meaningful momentum and orientation across stance transitions.        |
| Physical composition     | Expand interactions between bodies, surfaces and trajectories.                 |
| Expressive recovery      | Allow certain failed actions to become new opportunities.                      |
| Player-authored cadence  | Recognize richer rhythmic patterns without enforcing a musical beat.           |
| Hyperviolent consequence | Make impact intensity and destruction reflect the preceding physical sequence. |
| Individual identity      | Record fighting signatures independently of conventional scores.               |

These are more important to the proposed subgenre than increasing the number of weapons or moves.

They also create specific engineering requirements for Zeta: better animation transitions, more expressive collision systems, persistent state, low-latency execution, deterministic event histories and richer audiovisual responses.

I would treat these as hypotheses to test through actual play rather than doctrines that override what already makes P128 enjoyable.

### A definition of the genre

Kinetic character action is a form of action-game design in which the player's primary expressive medium is the continuous transformation of physical state, and combat emerges from the manipulation of movement, momentum, space, time, rhythm and contact.

Hyperviolence is not necessarily a requirement of the genre. Another kinetic character-action game could have a completely different aesthetic.

But hyperviolence is the artistic language through which TND expresses it.

| | |
|---|---|
| TEAR NOT DEMON | The physical expression of violence. |
| THE ART | Hyperviolence |
| THE LANGUAGE | Kinetic character action |
| THE INSTRUMENT | The body |
| THE MEDIUM | Zeta |
| THE AMBITION | Reciprocal expression |

Ultimately, I don't think the highest achievement of TND would be creating the most complicated combat system.

It would be creating a sufficiently coherent physical world that players begin inventing their own martial disciplines within it.

Techniques you never explicitly designed. Sequences you never anticipated. Fighting styles recognizable to other players. Performances worth preserving and studying.

At that point, you would have created something closer to a fictional martial art than a conventional combat system.

You would provide the laws of movement and violence.

The players would discover what those laws permit.

---

# Part III -- Kinetic Character Action as a Subgenre

(His third note, 2026-12-16, kept as he wrote it. In §6 the formula's symbols were lost in the paste after "Where";
from the formula they are S_t the current physical state, I_t the player's intention, E_t the environment and other
agents. In §4 the "illustrative kinetic style assessment" came through as its labels and numbers only: S S S --
continuity 94, momentum control 87, spatial dominance 96, improvisation 81, physical expression 92.)

I think kinetic character action is beginning to emerge as a coherent game design philosophy rather than merely a description of TND's combat.

Traditional character action is concerned with the expressive execution of violence. Kinetic character action is concerned with the physical expression of violence. That distinction has implications for practically every system in the game, from animation and enemy intelligence to the camera, scoring and architecture of the underlying console.

### 1. The body is the weapon

In conventional character action, the character possesses a vocabulary of attacks. The player learns that vocabulary and constructs sequences from it.

In kinetic character action, the character possesses a body with physical possibilities. Attacks are ways of expressing those possibilities.

Consider the difference:

| Character action      | Kinetic character action          |
| --------------------- | --------------------------------- |
| Attack selection      | Physical intention                |
| Combo execution       | Transfer of momentum              |
| Animation transitions | Continuity of bodily movement     |
| Hit confirmation      | Physical contact                  |
| Enemy stagger         | Disruption of equilibrium         |
| Combo mastery         | Mastery of physical circumstances |
| Arena as battleground | Arena as an instrument            |

A punch should have a different significance depending on whether the protagonist is stationary, advancing, rotating, retreating or recovering from another strike.

The same input should be capable of producing different physical consequences without necessarily invoking an entirely different attack.

The player's mastery comes from understanding what the body is capable of at that particular moment.

### 2. Combat as a continuous physical language

Conceptual model of a strike as a continuous physical event, rather than an isolated animation.

Every action has a history and produces a new set of physical circumstances.

A missed punch leaves the protagonist extended. A successful punch changes the opponent's balance. An evasive movement changes the angle of the next engagement. A collision changes the positions of everyone involved.

Ideally, no action completely resets the world to a neutral state.

This is where TND could become particularly interesting. Combos could emerge from the physical consequences of previous actions rather than exclusively from predetermined attack chains.

The player discovers opportunities instead of simply recalling sequences.

### 3. Violence has memory

This is perhaps the most distinctive direction for TND.

A fight should leave evidence of itself.

Blood, displaced enemies, damaged surfaces, exhausted bodies, altered enemy behavior and persistent environmental effects all become records of what has occurred.

Imagine entering an immaculate arena and fighting for ten minutes. By the end, the arena is almost unrecognizable. Its appearance is a consequence of your particular fighting style.

Even enemies could retain physical and behavioral memories:

* An enemy repeatedly struck from one direction begins guarding that direction.

* A wounded enemy changes its stance and movement.

* An enemy that witnesses another being overwhelmed becomes hesitant.

* An enemy repeatedly punished for retreating changes its tactics.

* Surviving enemies develop responses to the player's habits.

This connects directly to your previous ideas about reciprocal intelligence and world memory. The player expresses something through combat, and the world develops a response to that expression.

Combat becomes a relationship between agents rather than the execution of a unilateral performance.

### 4. Style as an emergent property

I would reconsider what the SSS ranking actually measures.

Traditional style systems tend to reward attack variety, sustained aggression, execution and avoidance of damage. TND could additionally reward physical ingenuity.

### S S S

Illustrative kinetic style assessment

Continuity

94

Momentum control

87

Spatial dominance

96

Improvisation

81

Physical expression

92

A player who redirects an enemy into another enemy, exploits the resulting disruption, changes direction and continues fighting without losing bodily continuity should be rewarded for understanding the situation.

Two players could use identical inputs in different circumstances and receive dramatically different style assessments.

Eventually, you might recognize individual players by how they fight.

One is economical and precise. Another is relentlessly aggressive. Another manipulates crowds. Another deliberately creates chaotic situations and improvises within them.

The game becomes a medium for developing a personal fighting style.

### 5. The camera is a cinematographer

The camera in the footage is already suggestive of this direction.

A kinetic character action camera should be sensitive to physical relationships. Distance, velocity, threat direction, contact and the magnitude of an impact could all influence its behavior.

A devastating strike might momentarily change the composition. A surrounded protagonist might cause the camera to withdraw. A rapid pursuit might stretch the distance between the protagonist and the camera.

Importantly, these effects should preserve the player's spatial understanding. The camera should communicate force without sacrificing control.

The objective is to produce something resembling choreographed fight cinematography without actually choreographing the fight.

### 6. Why the Zeta is particularly suited to it

There is a philosophical coherence between kinetic character action and your work on the Zeta.

You have repeatedly explored whether capabilities can emerge from interactions between relatively fundamental operations, rather than being individually prescribed.

The same principle can apply to combat.

Instead of implementing hundreds of bespoke moves, implement a smaller set of deeply interconnected physical laws. Let the relationships between them produce a much larger possibility space.

S_{t+1} = F(S_t, I_t, E_t)

Where S_t is the current physical state, I_t is the player's intention, and E_t represents the environment and other agents.

The important part is that physical history remains encoded in the evolving state. The controller communicates intention while the simulation determines its realization.

That could make the Pocket's limited number of buttons an advantage. Mechanical depth need not correspond to input complexity.

### 7. A formal definition

I would define the proposed subgenre as follows:

Kinetic character action is a form of character action in which expressive combat emerges from the continuous interaction of bodily movement, momentum, contact, spatial relationships and persistent physical consequences. Player mastery consists of manipulating these relationships to produce improvisational and stylistically distinct outcomes.

There are precedents for individual elements of this in God Hand, Sifu, Toribash, Overgrowth and Devil May Cry. I would not claim historical uniqueness without a more comprehensive comparison. What could distinguish TND is the deliberate synthesis of these principles into a unified design philosophy.

The footage suggests that direction aesthetically, although it cannot establish how much of this physical model is already implemented.

### 8. The meaning of Tear Not Demon

This makes your opening scene even more appropriate.

The protagonist declares that he has a sword, reaches for it, and discovers that all he has are his fists.

That is effectively a statement of the game's design philosophy disguised as a joke.

The protagonist enters the world without the instrument he believes will give him power. Instead, he has to discover what his own body can become through interaction with that world.

And the player undergoes the same discovery.

I would make this the central design rule of TND:

Every action leaves the body, the enemy, or the world in a different state. Every new state is another possibility for expression.

That is the foundation on which kinetic character action could become a genuinely distinct subgenre.
