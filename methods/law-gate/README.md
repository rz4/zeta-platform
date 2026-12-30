# The law gate: how work on the chip is done off the law

Written 2026-12-30, after a week in which the paged-mesh line (the commit-series frontiers 29 to 57) grew in the silicon
alone. It moved between collaborators as zip kits holding a `zseq.v` patch, a stand-alone probe and synthetic scenes; the
law (`zeta/spec.py`, `zeta/gpu.py`, `zeta/vm.py`) stayed in the repository and did not travel. Each side tested against the
previous chip. A source that fitted at four corners and passed two parties' probes drew no ground: an unturned object took
the camera's yaw in the wrong pair of axes. The first cross against a written law found it in one run.

This is the protocol that follows. It applies to anyone who changes `silicon/`: a person, a model, a kit from outside.

## 1. The base is a commit that holds the law

A kit names ONE commit of this repository as its base and is a patch against it. The base carries the law, the witness
carts and this gate. A kit that bundles no repository still pins the commit; it is not complete without it.

## 2. Two kinds of change, and what each owes

**A change of cost** (clocks, cells, blocks: a shortcut, a schedule, a shared adder, a page layout). The law does not say
what a frame costs, so the law's files are untouched. It owes: the gate, passing, on EVERY switch combination it offers;
its cost numbers; a fit if it changes logic. It must never move a pixel, a sample, a pick answer or a visible-pixel count.

**A change of meaning** (anything a cart could tell apart: a new record form, a flag bit, a limit, an order). It owes, in
this order: the rule written in `zeta/spec.py` in the law's own style, with what is refused and what is left unsaid; its
implementation in `zeta/gpu.py` or `zeta/vm.py`; tests on the law alone; a witness cart whose claim fails with the rule's
switch off and which sends the feature through the clipper; then the silicon; then the gate with `LAW=1`.
The silicon is written to the rule. Where an existing chip disagrees with a clean rule, the chip is changed, not the rule.

## 3. The gate

    bash methods/law-gate/gate.sh [PATCH ...]

from the root of a clean checkout of the base. It applies the patches, refuses if the law's files moved (unless `LAW=1`),
then runs: the law's own tests; each witness on the law (it must hold, and fail under its mutation); the cross of each
witness cart, law against chip, every frame's framebuffer and sound. It prints one table and `LAW GATE: PASS` or `FAIL`.
Its whole output goes in the kit, unedited. `QUICK=1` runs four carts while iterating; the full list is the evidence.

Needs: Linux, Python 3 with NumPy and pytest, Verilator 5, a C++ compiler. The cross builds the whole console once per
switch set (about a minute) and then runs at a few frames a second.

## 4. What a probe is for

An isolated-sequencer probe measures clocks and finds a fault fast. It proves nothing about meaning: its reference is
another chip. Hashes taken from an implementation are a regression check, not an oracle. A kit may carry probe numbers
as cost evidence beside the gate's table, never instead of it.

## 5. Every offered configuration is gated

A switch that turns a feature off is a different machine. `FIT_NO_MODEL` was offered to save cells, was linted, and was
wrong. Each profile, ready patch or switch set a kit offers passes the gate itself, or is marked "not gated" in the kit.

## 6. A fault found becomes a witness

When a fault gets past the gate, the first repair is to the witness: add the case that would have failed. The ground in
`carts/witness/paged.zol` (object F: large faces, no turn, a moving camera) is there for the fault above.

## 7. What a kit says about its own standing

In the hypothesis's words (`docs/research/ZETA-N-HYPOTHESIS.md`): implemented (in the law and the silicon, crossed),
measured, hypothesised, proposed. A kit states which, per claim, and lists what it did not check. "Fitted" and "seen on a
Pocket" are stated separately from "crossed"; none stands in for another.

## 8. Known gaps between this law and this chip (2026-12-30)

The gate passes with these open because no witness yet exercises them. Each is a chip change owed, and each needs its
case added to a witness before it is closed:

| The law says | The chip does |
|---|---|
| a lit part is lit by its own heading and its body's, added | by its own heading alone |
| a part with no body before it in the frame draws nothing | uses the body the last frame left |
| a record of a figure that is not a part draws nothing | with FIT_HOLD, draws it at the body's place |
| a frame draws at most 127 parts | the part counter wraps |
| a page's nine header bits (26:18) are not read; bits 15:14 of the slot field and the 0xA8 form draw nothing | acts on them (band masks under conditions, yaw headers, trusted tracks) |
