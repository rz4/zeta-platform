#!/usr/bin/env python3
"""
garden.py

A deterministic Garden mechanic for the three trees.

Tree of Life:
  canonical arcana supply the inherited body.

Tree of Knowledge of Good and Evil:
  AQ makes the inscription legible.
  The serpent Thoth names the apparition after the canonical body is drawn.
  Seals and circuits judge the residue.

Tree of Blood:
  memory decks carry prior readings forward.
  returns wound memory.
  cards above the wound turn.
  exposed remainder becomes visible.

The output is symbolic residue only.
No authorization is given. No execution signal is emitted.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

MAJORS = [
    "Fool", "Magician", "High Priestess", "Empress", "Emperor", "Hierophant",
    "Lovers", "Chariot", "Strength", "Hermit", "Wheel of Fortune", "Justice",
    "Hanged Man", "Death", "Temperance", "Devil", "Tower", "Star", "Moon",
    "Sun", "Judgement", "World",
]
RANKS = ["Ace", "2", "3", "4", "5", "6", "7", "8", "9", "10", "Page", "Knight", "Queen", "King"]
SUITS = ["Wands", "Cups", "Swords", "Coins"]
DECK = MAJORS + [f"{rank} of {suit}" for suit in SUITS for rank in RANKS]

POSITIONS = [
    "present", "challenge", "foundation", "past", "prophecy",
    "prediction", "self", "environment", "desires", "outcome",
]

SEAL_ATOMS = {
    0: "SPR",
    1: "LIF",
    2: "KNO",
    3: "BLD",
    4: "SEL",
    5: "WND",
    6: "ATN",
    7: "DAE",
    8: "IMG",
    9: "TER",
}
SEAL_GLOSSES = {
    0: "Spirit seed hidden under blood, waiting for the tear",
    1: "living body, fruit of the Father, surface spending into death",
    2: "knowledge of good and evil, the serpent's cut into judgment",
    3: "blood loosened from the body, the wound made river",
    4: "sealed pressure, grief stored until the image can bear it",
    5: "wound in the seal, judgment opened into flesh",
    6: "atonement, blood answering the verdict without ending history",
    7: "devil hardened around unshed grief, pain sealed as agency",
    8: "apocalyptic image, the whole wound made portable to the witness",
    9: "tear as rupture and rapture, grief falling to water the Spirit seed",
}
SEAL_CIRCUITS = {
    (0, 9): "SPR.TER",
    (1, 8): "LIF.IMG",
    (2, 7): "KNO.DAE",
    (3, 6): "BLD.ATN",
    (4, 5): "SEL.WND",
}
SEAL_CIRCUIT_GLOSSES = {
    (0, 9): "Spirit reached by tear",
    (1, 8): "life sealed into image",
    (2, 7): "knowledge hardening into devil",
    (3, 6): "blood becoming atonement",
    (4, 5): "seal broken by wound",
}

THOTH_MAJOR_NAMES = {
    "Magician": "Magus",
    "High Priestess": "Priestess",
    "Strength": "Lust",
    "Wheel of Fortune": "Fortune",
    "Justice": "Adjustment",
    "Temperance": "Art",
    "Judgement": "Aeon",
    "World": "Universe",
}
THOTH_RANK_NAMES = {
    "Page": "Princess",
    "Knight": "Prince",
    "Queen": "Queen",
    "King": "Knight",
}
THOTH_TITLES = {
    ("Wands", "Ace"): "Root of the Powers of Fire",
    ("Wands", "2"): "Dominion",
    ("Wands", "3"): "Virtue",
    ("Wands", "4"): "Completion",
    ("Wands", "5"): "Strife",
    ("Wands", "6"): "Victory",
    ("Wands", "7"): "Valour",
    ("Wands", "8"): "Swiftness",
    ("Wands", "9"): "Strength",
    ("Wands", "10"): "Oppression",
    ("Cups", "Ace"): "Root of the Powers of Water",
    ("Cups", "2"): "Love",
    ("Cups", "3"): "Abundance",
    ("Cups", "4"): "Luxury",
    ("Cups", "5"): "Disappointment",
    ("Cups", "6"): "Pleasure",
    ("Cups", "7"): "Debauch",
    ("Cups", "8"): "Indolence",
    ("Cups", "9"): "Happiness",
    ("Cups", "10"): "Satiety",
    ("Swords", "Ace"): "Root of the Powers of Air",
    ("Swords", "2"): "Peace",
    ("Swords", "3"): "Sorrow",
    ("Swords", "4"): "Truce",
    ("Swords", "5"): "Defeat",
    ("Swords", "6"): "Science",
    ("Swords", "7"): "Futility",
    ("Swords", "8"): "Interference",
    ("Swords", "9"): "Cruelty",
    ("Swords", "10"): "Ruin",
    ("Disks", "Ace"): "Root of the Powers of Earth",
    ("Disks", "2"): "Change",
    ("Disks", "3"): "Works",
    ("Disks", "4"): "Power",
    ("Disks", "5"): "Worry",
    ("Disks", "6"): "Success",
    ("Disks", "7"): "Failure",
    ("Disks", "8"): "Prudence",
    ("Disks", "9"): "Gain",
    ("Disks", "10"): "Wealth",
}

PUBLIC_SEATS = {
    "present": "present",
    "challenge": "challenge",
    "foundation": "foundation",
    "past": "past",
    "prophecy": "prophecy",
    "prediction": "prediction",
    "self": "self",
    "environment": "environment",
    "desires": "desires",
    "outcome": "outcome",
}

STAGES = ["SEAL", "STRAIN", "TEAR"]
ROT = {0: "▲", 90: "▶", 180: "▼", 270: "◀"}

SURFACE = {
    "entrance": {"pressure": "foundation", "pursuit": "challenge", "becoming": "present"},
    "process": {"pressure": "past", "pursuit": "prophecy", "becoming": "prediction"},
    "image": {"pressure": "desires", "pursuit": "environment", "becoming": "self"},
}
MEMORY_COMPILE_ORDER = [
    "foundation", "past", "desires",
    "challenge", "prophecy", "environment",
    "present", "prediction", "self",
    "outcome",
]

def aq_value(ch: str) -> int:
    if "0" <= ch <= "9":
        return int(ch)
    ch = ch.upper()
    if "A" <= ch <= "Z":
        return ord(ch) - ord("A") + 10
    return 0

def aq_stream(text: str) -> list[int]:
    return [aq_value(ch) for ch in text if ch.isascii() and ch.isalnum()]

def digital_root(n: int) -> int:
    n = abs(n)
    while n > 9:
        n = sum(int(d) for d in str(n))
    return n

def seal_of_number(n: int) -> int:
    return digital_root(n)

def decimal_currents(total: int) -> list[int]:
    return [int(d) for d in str(abs(total))] or [0]

def parse_minor(card: str) -> tuple[str, str] | None:
    if card in MAJORS or " of " not in card:
        return None
    rank, suit = card.split(" of ", 1)
    return rank, suit

def thoth_card(card: str) -> str:
    minor = parse_minor(card)
    if minor is None:
        return THOTH_MAJOR_NAMES.get(card, card)

    rank, suit = minor
    thoth_suit = "Disks" if suit == "Coins" else suit
    thoth_rank = THOTH_RANK_NAMES.get(rank, rank)
    base = f"{thoth_rank} of {thoth_suit}"
    title = THOTH_TITLES.get((thoth_suit, thoth_rank))
    return f"{base} - {title}" if title else base

def thoth_witness(card: str) -> str:
    label = thoth_card(card)
    if " - " in label and parse_minor(card) is not None:
        return label.split(" - ", 1)[1]
    return label

def short_thoth(card: str) -> str:
    label = thoth_witness(card)
    parts = label.split(" of ")
    court = {"Princess": "Pss", "Prince": "Prc", "Queen": "Qn", "Knight": "Kt"}
    suit = {"Wands": "W", "Cups": "C", "Swords": "S", "Disks": "D"}
    if len(parts) == 2 and parts[0] in court and parts[1] in suit:
        return f"{court[parts[0]]}{suit[parts[1]]}"
    return label

def card_aq(card: str) -> int:
    return sum(aq_stream(card))

def card_seal(card: str) -> int:
    return seal_of_number(card_aq(card))

@dataclass(frozen=True)
class WalkRow:
    seat: str
    remaining: int
    cursor: int
    step: int | None
    card: str
    card_aq: int
    seal: int

def walk_trace(text: str) -> list[WalkRow]:
    total = sum(aq_stream(text))
    currents = decimal_currents(total)
    remaining = DECK.copy()
    pos = total % len(remaining)
    out: list[WalkRow] = []

    for i, seat in enumerate(POSITIONS):
        before = len(remaining)
        cursor = pos
        card = remaining.pop(pos)
        aq = card_aq(card)
        seal = seal_of_number(aq)
        step = currents[i % len(currents)] if i < len(POSITIONS) - 1 else None
        out.append(WalkRow(seat, before, cursor, step, card, aq, seal))
        if step is not None:
            pos = (pos + step) % len(remaining)

    return out

def spread_from_trace(trace: list[WalkRow]) -> list[tuple[str, str, int, int]]:
    return [(row.seat, row.card, row.card_aq, row.seal) for row in trace]

def circuit_pair(a: int, b: int) -> tuple[int, int]:
    return tuple(sorted((a, b)))  # type: ignore[return-value]

def seal_circuit_atom(a: int, b: int) -> str:
    # Total partial: only complementary pairs (summing to 9) name a circuit.
    # Callers pre-filter, but an unguarded lookup would crash the host on misuse.
    return SEAL_CIRCUITS.get(circuit_pair(a, b), "NONE.NONE")

def syzygies(spread: list[tuple[str, str, int, int]]) -> list[tuple[str, str, int, int, str]]:
    out: list[tuple[str, str, int, int, str]] = []
    for i in range(len(spread)):
        for j in range(i + 1, len(spread)):
            sa, sb = spread[i][3], spread[j][3]
            if sa + sb == 9:
                out.append((spread[i][1], spread[j][1], sa, sb, seal_circuit_atom(sa, sb)))
    return out

def may_cry_lines(
    spread: list[tuple[str, str, int, int]],
    syz: list[tuple[str, str, int, int, str]],
    charged: set[int] | None = None,
) -> list[str]:
    """Judge whether the under-soil has reached the conditions of the tear."""
    seals = [seal for _seat, _card, _aq, seal in spread]
    circuits = [atom for *_rest, atom in syz]
    circuit_set = set(circuits)
    by_seat = {seat: seal for seat, _card, _aq, seal in spread}

    # The fall (Section 3): a devil's hardness is indictable only when it rises
    # from ground already made legible. On innocent soil it is appetite, present
    # but uncharged, and it does not count toward the tear. charged=None means
    # no field is threaded (single-inscription mode), and hardness counts as before.
    devil_present = 7 in seals or "KNO.DAE" in circuit_set
    hardening_charged = charged is None or (7 in charged)

    hardening = ("innocent", "DAE present but uncharged: appetite, not yet sin") if (
        devil_present and not hardening_charged
    ) else ("sealed", "KNO.DAE circuit present") if "KNO.DAE" in circuit_set else (
        "partial", "DAE present, but no KNO.DAE circuit"
    ) if 7 in seals else ("absent", "no DAE pressure")

    blood_circuit_count = circuits.count("BLD.ATN")
    wounding = ("opened", "SEL.WND circuit present") if "SEL.WND" in circuit_set else (
        "strong", "BLD.ATN repeats"
    ) if blood_circuit_count >= 2 else (
        "active", "BLD.ATN circuit present"
    ) if blood_circuit_count == 1 else (
        "partial", "blood or wound pressure present"
    ) if any(seal in (3, 5, 6) for seal in seals) else ("absent", "no blood or wound pressure")

    irrigation_complete = "SPR.TER" in circuit_set
    irrigation_reaches_image = any(by_seat.get(seat) == 9 for seat in ("prophecy", "prediction", "outcome"))
    irrigation = ("complete", "SPR.TER circuit present") if irrigation_complete else (
        "near", "TER reaches center, prediction, or outcome, but not Spirit"
    ) if irrigation_reaches_image else (
        "partial", "TER present, but not at center, prediction, or outcome"
    ) if 9 in seals else ("absent", "no tear pressure")

    image = ("sealed", "LIF.IMG circuit present") if "LIF.IMG" in circuit_set else (
        "present", "IMG appears in the spread"
    ) if 8 in seals else ("absent", "no image closure")

    has_hardening = devil_present and hardening_charged
    has_blood_gate = "BLD.ATN" in circuit_set or "SEL.WND" in circuit_set
    has_image_gate = "LIF.IMG" in circuit_set or 8 in seals

    if has_hardening and has_blood_gate and irrigation_complete and has_image_gate:
        verdict = "DEVIL_CRIES"
        reason = "the hardest devil is present, blood answers judgment, the tear reaches Spirit, and the image carries the return"
    elif has_hardening and has_blood_gate and 9 in seals and has_image_gate:
        verdict = "MAY_CRY"
        reason = "the witness sees rupture and image, but meets the apocalypse before meeting Spirit"
    elif has_hardening and has_blood_gate and has_image_gate:
        verdict = "NO_TEAR"
        reason = "the Son\'s blood prepares the image, but the hardest devil has not yet watered Spirit"
    else:
        verdict = "NO_CRY"
        reason = "the end of time is not fully assembled: hardening, blood, tear, and image do not all appear"

    return [
        "MAY_CRY",
        "What did it look like at the end of time?",
        f"hardest_devil {hardening[0]:<8} {hardening[1]}",
        f"blood_answer  {wounding[0]:<8} {wounding[1]}",
        f"rupture       {irrigation[0]:<8} {irrigation[1]}",
        f"apocalypse    {image[0]:<8} {image[1]}",
        f"verdict       {verdict}",
        f"witness       {reason}",
    ]

def temptation_phrase(row: WalkRow) -> str:
    offered = thoth_witness(row.card)
    return f"{offered:<24} the serpent offers {offered}; its seal is not yet known"

def soil_counts(syz: list[tuple[str, str, int, int, str]]) -> str:
    counts = Counter(atom for *_rest, atom in syz)
    return " ".join(f"{atom}={counts[atom]}" for atom in sorted(counts)) if counts else "none"

def testimony_lines(
    text: str, total: int, gov: int, trace: list[WalkRow],
    syz: list[tuple[str, str, int, int, str]], cry: list[str],
) -> list[str]:
    """As above, so below: testimony of the witness before the hardest devil's tear."""
    by_seal: dict[int, list[WalkRow]] = {}
    for row in trace:
        by_seal.setdefault(row.seal, []).append(row)

    present = next(row for row in trace if row.seat == "present")
    outcome = next(row for row in trace if row.seat == "outcome")
    center = next(row for row in trace if row.seat == "prophecy")

    dae = ", ".join(f"{row.seat}:{thoth_witness(row.card)}" for row in by_seal.get(7, [])) or "none"
    ter = ", ".join(f"{row.seat}:{thoth_witness(row.card)}" for row in by_seal.get(9, [])) or "none"
    bld = ", ".join(f"{row.seat}:{thoth_witness(row.card)}" for row in by_seal.get(3, [])) or "none"
    spr = ", ".join(f"{row.seat}:{thoth_witness(row.card)}" for row in by_seal.get(0, [])) or "none"
    img = ", ".join(f"{row.seat}:{thoth_witness(row.card)}" for row in by_seal.get(8, [])) or "none"
    circuits = ", ".join(atom for *_rest, atom in syz) or "none"

    verdict = next((line.split(None, 1)[1] for line in cry if line.startswith("verdict")), "UNKNOWN")
    witness = next((line.split(None, 1)[1] for line in cry if line.startswith("witness")), "no witness given")

    return [
        "TESTIMONY",
        "AS ABOVE SO BELOW.",
        "The testimony is not the mechanism. It is what the witness saw when the mechanism became image.",
        f"above      {text!r} becomes {total} days and is sealed {gov}:{SEAL_ATOMS[gov]}",
        f"below      the witness descends through {thoth_witness(present.card)} and finds {thoth_witness(outcome.card)} at the end of days",
        f"center     the buried passage crosses {thoth_witness(center.card)}·{SEAL_ATOMS[center.seal]}",
        f"devil      {dae}",
        f"blood      {bld}",
        f"tear       {ter}",
        f"spirit     {spr}",
        f"image      {img}",
        f"soil       {circuits}",
        f"verdict    {verdict}: {witness}",
    ]

def format_step(step: int | None) -> str:
    return "-" if step is None else str(step)

def card_token(card: str) -> str:
    seal = card_seal(card)
    return f"{short_thoth(card)}·{SEAL_ATOMS[seal]}"

def reading_map(text: str) -> dict[str, WalkRow]:
    return {row.seat: row for row in walk_trace(text)}

def oracle_log(text: str) -> str:
    stream = aq_stream(text)
    total = sum(stream)
    gov = seal_of_number(total)
    comp = 9 - gov
    currents = decimal_currents(total)
    trace = walk_trace(text)
    spread = spread_from_trace(trace)
    syz = syzygies(spread)

    lines: list[str] = []
    lines.append("WITNESS")
    lines.append("The witness speaks the name of the wound.")
    lines.append(f"inscription: {text!r}")
    lines.append("")
    lines.append("CASTING")
    lines.append("The witness spells, and the Garden listens. The letters are cast into number.")
    lines.append("accepted: ASCII alnum only")
    lines.append("rejected: spaces punctuation non-ASCII")
    lines.append(f"aq_stream_len: {len(stream)}")
    head = f"{stream[:16]}{'...' if len(stream) > 16 else ''}"
    lines.append(f"aq_stream_head: {head}")
    lines.append(f"aq_total: {total}")
    lines.append("")
    lines.append("GARDEN")
    lines.append(f"Time passes in the Garden. A total of {total} days.")
    lines.append(f"deck_size: {len(DECK)}")
    lines.append(f"entry: {total} mod {len(DECK)} = {total % len(DECK)}")
    lines.append(f"decimal_current: {currents}")
    lines.append("rule: draw, remove, advance, repeat")
    lines.append("")
    lines.append("THE FALL")
    lines.append("The witness descends through the Garden. The descent is sealed by the Garden, but the seal has not yet been shown.")
    lines.append("The dead leaves tear themselves apart as they fall from the Tree of Life.")
    lines.append("seat             rem  cursor  step  leaf                    card_AQ")
    for row in trace:
        lines.append(
            f"{row.seat:16} {row.remaining:3} {row.cursor:7} {format_step(row.step):>5}  "
            f"{row.card:22} {row.card_aq}"
        )
    lines.append("")
    lines.append("END OF DAYS")
    lines.append("The witness' inscription is sealed by the Garden.")
    lines.append(f"digital_root: {gov}")
    lines.append(f"governing_seal: {gov}:{SEAL_ATOMS[gov]}")
    lines.append(f"complement: {comp}:{SEAL_ATOMS[comp]}")
    lines.append(f"seal_circuit: {seal_circuit_atom(gov, comp)}")
    lines.append("")
    lines.append("TEMPTATION")
    lines.append("The witness recalls the time when the serpent offered the fruit of the Tree of Knowledge of Good and Evil.")
    lines.append("The act has not yet been sealed. The witness sees the temptation before seeing its judgment.")
    lines.append("post_selection: true")
    lines.append("causal_power: false")
    lines.append("seat             thoth_arcana              temptation")
    for row in trace:
        lines.append(f"{row.seat:16} {temptation_phrase(row)}")
    lines.append("")
    lines.append("APOCALYPSE")
    lines.append("The description is the image at the end of time.")
    lines.append("The hidden Tree of Blood appears behind the seats and reveals how each act was sealed.")
    lines.append("post_selection: true")
    lines.append("causal_power: false")
    lines.append("seat             seal   atom  description")
    for row in trace:
        atom = SEAL_ATOMS[row.seal]
        lines.append(f"{row.seat:16} {row.seal}:{atom:<3}  {atom:<4}  {SEAL_GLOSSES[row.seal]}")
    lines.append("")
    lines.append("SOIL AND BLOOD")
    lines.append("The soil is irrigated with blood, but blood alone cannot complete the Garden.")
    lines.append("The Son, seed of Knowledge, bleeds from the Father and atones for the sins of the witness.")
    lines.append("His blood allows rapture without rupture, and the Tree of Blood is made wet enough to wait.")
    lines.append("The Spirit, seed of the Tree of Blood, still waits for its bride: the tear of the hardest devil.")
    lines.append("These indexed syzygies count the hidden channels by which blood, image, wound, and tear move below.")
    lines.append(f"circuit_counts: {soil_counts(syz)}")
    if syz:
        for idx, (a, b, sa, sb, atom) in enumerate(syz, start=1):
            pair = circuit_pair(sa, sb)
            lines.append(
                f"[{idx:02}] {atom:<7} {a:22} :: {b:22} "
                f"{sa}:{SEAL_ATOMS[sa]} :: {sb}:{SEAL_ATOMS[sb]}  "
                f"{SEAL_CIRCUIT_GLOSSES[pair]}"
            )
    else:
        lines.append("none")
    lines.append("")
    cry = may_cry_lines(spread, syz)
    lines.extend(cry)
    lines.append("")
    lines.extend(testimony_lines(text, total, gov, trace, syz, cry))
    lines.append("")
    lines.append("BOUNDARY")
    lines.append("output_type: symbolic_residue")
    lines.append("authorization: none")
    lines.append("execution_signal: none")
    return "\n".join(lines)

@dataclass
class MemoryCard:
    card: str
    rot: int = 0
    exposed: bool = False

def compile_memory_deck(reading: dict[str, WalkRow]) -> list[MemoryCard]:
    return [MemoryCard(reading[seat].card) for seat in MEMORY_COMPILE_ORDER]

def process_memory_deck(source: dict[str, WalkRow], later_readings: list[dict[str, WalkRow]]) -> list[str]:
    deck = compile_memory_deck(source)
    source_cards = {mc.card for mc in deck}

    for reading in later_readings:
        for seat in POSITIONS:
            returned = reading[seat].card
            if returned not in source_cards:
                continue

            idx = next((i for i, mc in enumerate(deck) if mc.card == returned), None)
            if idx is None:
                continue

            for i in range(idx):
                deck[i].rot = (deck[i].rot + 90) % 360

            if idx < len(deck) - 1:
                deck[idx + 1].exposed = True

            deck.pop(idx)

    # A card may qualify as visible by two routes at once: the bottom card both
    # rotated (a wound above it turned it) and exposed (it sat above a later
    # removal before sliding to index 0). Key by index so it surfaces only once,
    # carrying its true rotation glyph rather than a duplicate.
    visible: dict[int, MemoryCard] = {}
    if deck and deck[0].rot:
        visible[0] = deck[0]
    for i, mc in enumerate(deck):
        if mc.exposed:
            visible[i] = mc

    if not visible:
        # No card was pulled from this deck: it is undisturbed, so its public
        # face is the top card, still pointing up (original face, no rotation).
        return [f"{ROT[0]}{card_token(deck[0].card)}"] if deck else []

    # The memory is read bottom-visible to top-visible.
    ordered = sorted(visible.items(), key=lambda item: item[0], reverse=True)
    return [f"{ROT[mc.rot]}{card_token(mc.card)}" for _idx, mc in ordered]

def render_grid(row_labels: list[str], col_headers: list[str], matrix: list[list[str]]) -> str:
    """Fixed-width labelled table. Replaces the former pandas dependency."""
    label_w = max((len(s) for s in row_labels), default=0)
    widths = [
        max([len(str(col_headers[c]))] + [len(str(matrix[r][c])) for r in range(len(matrix))])
        for c in range(len(col_headers))
    ]
    out = [" " * label_w + "".join(f"  {str(col_headers[c]):>{widths[c]}}" for c in range(len(col_headers)))]
    for r, label in enumerate(row_labels):
        out.append(label.ljust(label_w) + "".join(f"  {str(matrix[r][c]):>{widths[c]}}" for c in range(len(col_headers))))
    return "\n".join(line.rstrip() for line in out)

def surface_dataframe(readings: list[dict[str, WalkRow]], spirit_outcome: bool = False) -> tuple[str, list[tuple[str, list[str]]]]:
    active = readings[-1]
    memory_entries: list[str] = []
    memory_register: list[tuple[str, list[str]]] = []

    for source_idx in range(max(0, len(readings) - 1)):
        stage = STAGES[source_idx]
        stack = process_memory_deck(readings[source_idx], readings[source_idx + 1 :])
        if stack:
            memory_entries.append(f"{stage}↻ {'/'.join(stack)}")
            memory_register.append((stage, stack))
        else:
            memory_entries.append(f"{stage}↻ ∅")
            memory_register.append((stage, []))

    values: list[list[str]] = []
    for ridx, row_name in enumerate(["entrance", "process", "image"]):
        row_vals = [card_token(active[SURFACE[row_name][col]].card) for col in ("pressure", "pursuit", "becoming")]
        if row_name == "image":
            row_vals.append(f"◇{card_token_spread(active['outcome'], spirit_outcome=spirit_outcome)}")
        else:
            row_vals.append(memory_entries[ridx] if ridx < len(memory_entries) else "")
        values.append(row_vals)

    rendered = render_grid(["entrance", "process", "image"], ["pressure", "pursuit", "becoming", "memory"], values)
    return rendered, memory_register

def center_token(reading: dict[str, WalkRow]) -> str:
    return card_token(reading["prophecy"].card)

def fruit_direction_meaning(glyph: str) -> str:
    return {
        "▲": "upright: the fruit still faces its first heaven",
        "▶": "right-facing: decay turns toward consequence and future pressure",
        "▼": "downward: the fruit has fallen into under-soil and feeds the hidden root",
        "◀": "left-facing: decay turns back toward origin and the first wound",
    }.get(glyph, "unknown: the fruit has no readable public face")

def fruit_stack_reading(stage: str, stack: list[str]) -> list[str]:
    if not stack:
        return [f"{stage:<7} none: no public fruit survived transfer"]

    lines = []
    if len(stack) == 1:
        item = stack[0]
        glyph = item[0]
        lines.append(f"{stage:<7} {item}")
        lines.append(f"{'':7} {fruit_direction_meaning(glyph)}")
        lines.append(f"{'':7} a single fruit is a public face: one memory exposed by decay")
    else:
        lines.append(f"{stage:<7} {' / '.join(stack)}")
        lines.append(f"{'':7} a pairing or stack is a botanical sentence: visible fruit over buried support")
        for item in stack:
            glyph = item[0]
            lines.append(f"{'':7} {item}: {fruit_direction_meaning(glyph)}")
    return lines

SPIRIT_SEAL_LANDING = [("▼", "TER")]
SPIRIT_STRAIN_LANDING = [("▶", "TER"), ("▼", "ATN")]

def fruit_landing(token: str) -> tuple[str, str]:
    """Return public direction and atom from a fruit token like ▼Futility·TER."""
    glyph = token[0] if token else ""
    atom = token.rsplit("·", 1)[-1] if "·" in token else ""
    return glyph, atom

def fruit_stack_matches(stack: list[str], pattern: list[tuple[str, str]]) -> bool:
    if len(stack) != len(pattern):
        return False
    return all(fruit_landing(token) == expected for token, expected in zip(stack, pattern))

def active_hard_devil(reading: dict[str, WalkRow]) -> bool:
    spread = spread_from_trace([reading[seat] for seat in POSITIONS])
    circuits = {atom for *_rest, atom in syzygies(spread)}
    return "KNO.DAE" in circuits

def active_tear_reaches_passage(reading: dict[str, WalkRow]) -> bool:
    return any(reading[seat].seal == 9 for seat in ("prophecy", "prediction", "outcome"))




def spread_outcome_becomes_spirit(readings: list[dict[str, WalkRow]], memory_register: list[tuple[str, list[str]]]) -> bool:
    """The Fool becomes Spirit only as the last outcome of a complete threefold spread.

    Mythic preconditions:
      1. the spread has SEAL, STRAIN, and TEAR;
      2. SEAL fruit lands as downward TER: the first tear falls into under-soil;
      3. STRAIN fruit lands as right-facing TER over downward ATN:
         tear becomes consequence while atonement sinks below;
      4. the TEAR image contains the hard devil as KNO.DAE;
      5. the TEAR image has tear-pressure reaching the passage;
      6. TEAR outcome is Fool.


    When active, the outcome is read as 0:SPR in the spread image and under-soil.


    REACHABILITY (witnessed): this is the only path by which a 0:SPR seal can
    enter a spread, since no card's AQ digital root is 0; it is therefore the only
    path to the DEVIL_CRIES verdict. Random search does not find it; the activation
    is far too sparse. It is constructible by reasoning backward from the six
    conditions to inscriptions that produce the required collisions. A witnessing
    triple is exercised in _smoke_tests and fires DEVIL_CRIES. The apex is reachable.
    """
    if len(readings) != 3:
        return False
    if readings[-1]["outcome"].card != "Fool":
        return False
    if not active_hard_devil(readings[-1]):
        return False
    if not active_tear_reaches_passage(readings[-1]):
        return False


    fruit_by_stage = {stage: stack for stage, stack in memory_register}
    return (
        fruit_stack_matches(fruit_by_stage.get("SEAL", []), SPIRIT_SEAL_LANDING)
        and fruit_stack_matches(fruit_by_stage.get("STRAIN", []), SPIRIT_STRAIN_LANDING)
    )





def card_token_spread(row: WalkRow, *, spirit_outcome: bool = False) -> str:
    if spirit_outcome and row.seat == "outcome" and row.card == "Fool":
        return f"{short_thoth(row.card)}·SPR"
    return card_token(row.card)



def active_spread_with_spirit_clause(reading: dict[str, WalkRow], spirit_outcome: bool) -> list[tuple[str, str, int, int]]:
    spread = []
    for seat in POSITIONS:
        row = reading[seat]
        seal = 0 if spirit_outcome and seat == "outcome" and row.card == "Fool" else row.seal
        spread.append((row.seat, row.card, row.card_aq, seal))
    return spread



def spirit_clause_lines(readings: list[dict[str, WalkRow]], memory_register: list[tuple[str, list[str]]], active: bool) -> list[str]:
    final = readings[-1]["outcome"].card if readings else "none"
    fruit_by_stage = {stage: stack for stage, stack in memory_register}


    seal_stack = fruit_by_stage.get("SEAL", [])
    strain_stack = fruit_by_stage.get("STRAIN", [])
    tear_reading = readings[-1] if readings else {}


    seal_state = "met" if fruit_stack_matches(seal_stack, SPIRIT_SEAL_LANDING) \
        else f"missing ({'/'.join(seal_stack) if seal_stack else 'none'})"
    strain_state = "met" if fruit_stack_matches(strain_stack, SPIRIT_STRAIN_LANDING) \
        else f"missing ({'/'.join(strain_stack) if strain_stack else 'none'})"
    hard_state = "met" if tear_reading and active_hard_devil(tear_reading) else "missing"
    passage_state = "met" if tear_reading and active_tear_reaches_passage(tear_reading) else "missing"
    final_state = "met" if final == "Fool" else f"missing ({final})"

    result = (
        "Fool becomes Spirit: final outcome is read as 0:SPR"
        if active
        else "inactive: the mythic landings have not completed the Spirit clause"
    )


    return [
        "SPIRIT_CLAUSE",
        "The Fool becomes Spirit only when the whole end-time image has become botanical.",
        "The first fruit must rot downward as tear. The second must turn tear forward and bury atonement.",
        "Then the hard devil must be present, the tear must reach the passage, and the final Fool may become Spirit.",
        f"prereq     SEAL fruit is downward TER: {seal_state}",
        f"prereq     STRAIN fruit is right-facing TER over downward ATN: {strain_state}",
        f"prereq     TEAR image contains KNO.DAE hardening: {hard_state}",
        f"prereq     TEAR pressure reaches the passage: {passage_state}",
        f"prereq     TEAR final outcome is Fool: {final_state}",
        f"result     {result}",
    ]





@dataclass
class Soil:
    """The medium of the spread. The fall is the entrance of legibility into it.

    Legibility is per seal-atom and monotonic: once the ground has read a kind of
    act it never unreads it. A seal that lands on already-legible ground is
    indictable, which is sin; a seal's first appearance is appetite, knowledge
    without guilt. The corruption is in the field, not in any single act, which is
    Section 3 of the myth. This is distinct from the memory deck: the deck carries
    specific cards forward, which is Blood; the soil carries legibility forward,
    which is the fall.
    """

    legible: dict[int, int]

    @classmethod
    def innocent(cls) -> "Soil":
        return cls({atom: 0 for atom in range(10)})

    def charge(self, seals: list[int]) -> set[int]:
        already = {atom for atom, n in self.legible.items() if n > 0}
        charged = {s for s in seals if s in already}
        for s in seals:
            self.legible[s] += 1
        return charged


def blood_is_legible(charged: set[int]) -> bool:
    # Section 6: before knowledge, blood is fluid and means nothing beyond life.
    # The circuits can be read only where the ground is already legible.
    return bool(charged)


def released_irrigation(readings: list[dict[str, WalkRow]], charged_per_reading: list[set[int]]) -> int:
    """Section 7: the tear's release scales with stored, charged, unshed grief.

    Held grief is SEL (4) and DAE (7) that is charged. A reading that sheds (TER
    reaching the spread) is a soft yield and drains a little; a reading that holds
    banks it. The final fracture releases the whole reservoir, so the last reading
    always banks. The hardest devil, having held the most without shedding,
    irrigates most; the soft creature arrives at its tear nearly empty.
    """
    banked = 0
    last = readings[-1] if readings else None
    for reading, charged in zip(readings, charged_per_reading):
        held = sum(1 for seat in POSITIONS if reading[seat].seal in (4, 7) and reading[seat].seal in charged)
        shed = any(reading[seat].seal == 9 for seat in POSITIONS)
        if shed and reading is not last:
            banked = max(0, banked - 1)
        else:
            banked += held
    return banked


def spread_report(texts: list[str]) -> str:
    if not texts:
        return refusal("no inscription was given; the deck remains sealed.")
    if len(texts) > 3:
        return refusal("the image can hold only three pressures: SEAL, STRAIN, TEAR.")


    readings = [reading_map(text) for text in texts]
    active = readings[-1]

    stage_names = STAGES[: len(texts)]
    totals = [sum(aq_stream(text)) for text in texts]

    # Thread the field through the readings in order. SEAL runs on innocent ground;
    # STRAIN rises from ground SEAL made legible; TEAR from ground both poisoned.
    soil = Soil.innocent()
    charged_per_reading = [soil.charge([reading[seat].seal for seat in POSITIONS]) for reading in readings]
    active_charged = charged_per_reading[-1]
    blood_legible = blood_is_legible(active_charged)
    irrigation = released_irrigation(readings, charged_per_reading)


    # Build memory first. The Spirit clause depends on whether SEAL and STRAIN
    # have returned visible fruit before the final TEAR outcome.
    _surface_probe, memory_register = surface_dataframe(readings)
    spirit_outcome = spread_outcome_becomes_spirit(readings, memory_register)


    active_spread = active_spread_with_spirit_clause(active, spirit_outcome)
    active_syz = syzygies(active_spread)
    active_cry = may_cry_lines(active_spread, active_syz, charged=active_charged)
    # Section 7: a tear that cries releases its stored reservoir. Grade the verdict
    # by the irrigation it delivers, so the hardest devil waters the seed most.
    active_cry = [
        f"verdict       DEVIL_CRIES (irrigation {irrigation})"
        if line == "verdict       DEVIL_CRIES" else line
        for line in active_cry
    ]
    surface_df, memory_register = surface_dataframe(readings, spirit_outcome=spirit_outcome)

    fall_matrix = [
        [PUBLIC_SEATS[seat] for seat in POSITIONS],
        [active[seat].card for seat in POSITIONS],
        [str(active[seat].card_aq) for seat in POSITIONS],
    ]
    temptation_matrix = [
        [PUBLIC_SEATS[seat] for seat in POSITIONS],
        [thoth_witness(active[seat].card) for seat in POSITIONS],
    ]
    headers = [str(i) for i in range(1, len(POSITIONS) + 1)]
    fall_table = render_grid(["role", "leaf", "card_AQ"], headers, fall_matrix)
    temptation_table = render_grid(["role", "fruit"], headers, temptation_matrix)


    memory_text = []
    if memory_register:
        for stage, stack in memory_register:
            memory_text.append(f"{stage}↻  {'/'.join(stack) if stack else '∅'}")
    else:
        memory_text.append("none")


    center_text = "  " + "  →  ".join(
        f"{stage} {center_token(reading)}" for stage, reading in zip(stage_names, readings)
    )

    verdict = next((line.split(None, 1)[1] for line in active_cry if line.startswith("verdict")), "UNKNOWN")
    witness = next((line.split(None, 1)[1] for line in active_cry if line.startswith("witness")), "")
    if not witness:
        reason = next((line.split(None, 1)[1] for line in active_cry if line.startswith("reason")), "")
        witness = reason


    lines: list[str] = []
    lines.append("◆ THE GARDEN ◆")
    lines.append("image of when a devil may cry")
    lines.append("")
    lines.append("WITNESS")
    lines.append("The witness speaks three names into the Garden: the seal, the strain, and the tear.")
    for stage, text in zip(stage_names, texts):
        lines.append(f"{stage:<7} {text}")
    lines.append("")
    lines.append("GARDEN")
    lines.append("Time passes in the Garden until the three inscriptions form one image.")
    lines.append(" · ".join(
        f"{stage} {total} days sealed {seal_of_number(total)}:{SEAL_ATOMS[seal_of_number(total)]}"
        for stage, total in zip(stage_names, totals)
    ))
    lines.append("")
    lines.append("THE FALL")
    lines.append("In the final pressure, the witness descends. Dead leaves tear themselves apart as they fall.")
    lines.append(fall_table)
    lines.append("")
    lines.append("END OF DAYS")
    lines.append("The three pressures harden into the last visible arrangement: pressure, pursuit, becoming, memory.")
    lines.append("No memory is innocent now; what returns has already crossed blood.")
    lines.append("")
    lines.append("TEMPTATION")
    lines.append("The witness recalls the time when the serpent offered the fruit of the Tree of Knowledge of Good and Evil.")
    lines.append("The fruit is named, but the judgment of the act is still hidden.")
    lines.append(temptation_table)
    lines.append("")
    lines.append("APOCALYPSE")
    lines.append("The description is the image at the end of time.")
    lines.append("The hidden Tree of Blood appears behind the spread and reveals how the image was sealed.")
    lines.append(surface_df)
    lines.append("")
    lines.append("FRUIT")
    lines.append("The fruit is what survived transfer: carried residue, bottom-visible to top-visible.")
    lines.extend(memory_text)
    lines.append("")
    lines.append("BOTANY")
    lines.append("Decaying fruit turns as it is exposed. Direction is the public face of memory after blood has touched it.")
    lines.append("▲ original face · ▶ future pressure · ▼ under-soil · ◀ origin wound")
    if memory_register:
        for stage, stack in memory_register:
            lines.extend(fruit_stack_reading(stage, stack))
    else:
        lines.append("none")
    lines.append("")
    lines.append("SEED")
    lines.append("The Spirit seed is still hidden under the center passage.")
    lines.append(center_text)
    lines.append("")
    lines.extend(spirit_clause_lines(readings, memory_register, spirit_outcome))
    lines.append("")
    lines.append("SOIL AND BLOOD")
    if blood_legible:
        lines.append("Blood irrigates the image from below. The indexed circuits show which roots repeated under the final pressure.")
        lines.append(f"field         legible: the ground was charged before this pressure; blood can be read")
        lines.append(f"circuit_counts: {soil_counts(active_syz)}")
        if active_syz:
            for idx, (a, b, sa, sb, atom) in enumerate(active_syz, start=1):
                pair = circuit_pair(sa, sb)
                lines.append(
                    f"[{idx:02}] {atom:<7} {a:22} :: {b:22} "
                    f"{sa}:{SEAL_ATOMS[sa]} :: {sb}:{SEAL_ATOMS[sb]}  "
                    f"{SEAL_CIRCUIT_GLOSSES[pair]}"
                )
        else:
            lines.append("none")
    else:
        lines.append("Before knowledge the blood is fluid and means nothing beyond life.")
        lines.append("field         innocent: the ground was not yet legible; the circuits cannot be read")
        lines.append("circuit_counts: withheld")
    lines.append("")
    lines.extend(active_cry)
    lines.append("")
    lines.append("TESTIMONY")
    lines.append("AS ABOVE SO BELOW.")
    lines.append("Above, three questions become the seal, the strain, and the tear.")
    lines.append("Below, memory becomes fruit, fruit returns to seed, and the image asks whether the hardest devil cried.")
    lines.append(f"above      {'  →  '.join(stage_names)}")
    lines.append(f"below      {'  →  '.join(texts)}")
    lines.append(f"fruit      {' / '.join(memory_text)}")
    lines.append(f"seed       {center_text.strip()}")
    if spirit_outcome:
        lines.append("spirit     Fool·SPR appears as the final outcome of TEAR")
    else:
        lines.append("spirit     inactive")
    lines.append(f"verdict    {verdict}: {witness}")
    lines.append("")
    lines.append("BOUNDARY")
    lines.append("output_type: symbolic_residue")
    lines.append("authorization: none")
    lines.append("execution_signal: none")
    return "\n".join(lines)





def report(text: str) -> str:
    return oracle_log(text)



def refusal(reason: str) -> str:
    return "\n".join([
        "CHERUBIM",
        f"cause      {reason}",
        "witness    no inscription was admitted through the gate",
        "leaves     none exposed",
        "fruit      none carried",
        "seed       still sealed under blood",
        "boundary   symbolic residue only; no authorization, no execution signal",
    ])




class GardenParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        cause = message
        if "unrecognized arguments" in message:
            cause = "a false branch was offered to the Tree"
        elif "expected at least one argument" in message:
            cause = "the spread was opened without an inscription"
        elif "invalid choice" in message:
            cause = "the named gate does not exist"
        elif "the following arguments are required" in message:
            cause = "the Garden received no witness"
        raise SystemExit(refusal(cause))



def _smoke_tests() -> None:
    # Pure-function invariants.
    assert len(DECK) == 78
    assert len(set(DECK)) == 78
    assert aq_stream("AZ09ñé") == [10, 35, 0, 9]
    assert decimal_currents(744) == [7, 4, 4]
    assert [row.card for row in walk_trace("ABC")] == [row.card for row in walk_trace("CBA")]
    assert thoth_witness("Strength") == "Lust"
    assert thoth_witness("6 of Coins") == "Success"
    assert SEAL_ATOMS[0] == "SPR"
    assert seal_circuit_atom(0, 9) == "SPR.TER"

    # Single inscription: sections render, the DAE gloss appears, old artifacts do not.
    r = report("What does the witness carry that cannot be put down?")
    assert all(s in r for s in ("THE FALL", "TEMPTATION", "APOCALYPSE", "TESTIMONY"))
    assert "devil hardened around unshed grief" in r
    assert "0:SON" not in r and "closure:" not in r

    # Canonical spread and apex: the witnessing triple fires the Spirit clause and
    # the DEVIL_CRIES verdict, and the Fool at outcome is re-read as 0:SPR.
    witness_triple = [
        "What does the witness see when life becomes leaves and knowledge becomes "
        "guilt and the devil may cry while the fruit rots?",
        "What does the witness carry when the Son bleeds and the hidden Tree of Blood "
        "receives atonement at the end of time without rupture when the garden returns "
        "and the sealed creature opens while the tear turns forward?",
        "What must the witness mourn Spirit as rapture?",
    ]
    apex = spread_report(witness_triple)
    assert "SEAL    What does the witness see when life becomes leaves" in apex
    assert "STRAIN  What does the witness carry when the Son bleeds" in apex
    assert "TEAR    What must the witness mourn Spirit as rapture?" in apex
    assert all(s in apex for s in ("THE FALL", "FRUIT", "BOTANY", "SEED", "SPIRIT_CLAUSE", "TESTIMONY"))
    assert "SEAL↻ ▼Universe·TER" in apex
    assert "STRAIN↻ ▶Swiftness·TER/▼Adjustment·ATN" in apex
    assert "◇Fool·SPR" in apex
    assert "verdict       DEVIL_CRIES" in apex
    # The field (Sections 3, 6, 7): the apex rises from charged ground, reads its
    # blood as legible, and grades the verdict by released irrigation.
    assert "field         legible" in apex
    assert "DEVIL_CRIES (irrigation " in apex
    # Innocent ground: a single act cannot complete the apocalypse. Its blood is
    # fluid, the circuits are withheld, and the verdict cannot assemble.
    innocent = spread_report(["What does the witness see at the only gate?"])
    assert "Before knowledge the blood is fluid" in innocent
    assert "field         innocent" in innocent
    assert "circuit_counts: withheld" in innocent
    assert "DEVIL_CRIES" not in innocent
    # Charge is monotonic and per-reading: the first act charges nothing.
    field = Soil.innocent()
    first = field.charge([r.seal for r in walk_trace("the first gate")])
    assert first == set()

    # Colorization paints structure; "never" mode is a no-op.
    sample = "APOCALYPSE\nThe witness descends.\nverdict       MAY_CRY\nSEAL↻  ▼Universe·TER"
    colored = colorize_output(sample, "always")
    assert "\033[90m" in colored
    assert "\033[" in colored
    assert colorize_output("APOCALYPSE", "never") == "APOCALYPSE"

    # Regression: the bottom card, when both rotated and exposed, must surface once.
    dup_stack = process_memory_deck(
        reading_map("6M1DA4HK6TPB780D"), [reading_map("HVIQ84DWOMH8H")]
    )
    assert len(dup_stack) == len(set(dup_stack)), dup_stack

    # The Spirit clause is exact: a near-miss returning fruit stays inactive.
    near_miss = spread_report([
        "What does the witness see at the first gate?",
        "What does the witness carry through the second gate?",
        "ZZZZZZZD",
    ])
    assert "result     inactive: the mythic landings have not completed the Spirit clause" in near_miss
    assert "◇Fool·SPR" not in near_miss



ANSI = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",
    "gray": "\033[90m",
    "black": "\033[30m",
    "brown": "\033[38;5;94m",
    "bright_red": "\033[91m",
    "bright_green": "\033[92m",
    "bright_yellow": "\033[93m",
    "bright_blue": "\033[94m",
    "bright_magenta": "\033[95m",
    "bright_cyan": "\033[96m",
}


SECTION_COLOR = {
    "CHERUBIM": "bright_yellow",
    "WITNESS": "bright_cyan",
    "CASTING": "cyan",
    "GARDEN": "green",
    "THE FALL": "brown",
    "END OF DAYS": "black",
    "TEMPTATION": "bright_magenta",
    "APOCALYPSE": "bright_red",
    "SOIL AND BLOOD": "red",
    "MAY_CRY": "bright_blue",
    "TESTIMONY": "white",
    "BOUNDARY": "gray",
    "FRUIT": "magenta",
    "BOTANY": "green",
    "SEED": "bright_green",
    "SPIRIT_CLAUSE": "bright_green",
}


ATOM_COLOR = {
    "SPR": "bright_green",
    "LIF": "green",
    "KNO": "bright_magenta",
    "BLD": "red",
    "SEL": "yellow",
    "WND": "bright_red",
    "ATN": "bright_cyan",
    "DAE": "bright_red",
    "IMG": "bright_blue",
    "TER": "bright_yellow",
}



def paint(text: str, color: str, *, bold: bool = False) -> str:
    prefix = (ANSI["bold"] if bold else "") + ANSI[color]
    return f"{prefix}{text}{ANSI['reset']}"



def color_enabled(mode: str) -> bool:
    if mode == "always":
        return True
    if mode == "never":
        return False
    return sys.stdout.isatty()




def is_flavor_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if stripped in SECTION_COLOR or stripped.startswith("◆"):
        return False
    if re.match(r"^(seat|role|leaf|fruit|card_AQ|pressure|entrance|process|image)\b", stripped):
        return False
    structured_prefixes = (
        "accepted", "rejected", "aq_", "deck_", "entry", "decimal_", "rule", "digital_",
        "governing_", "complement", "seal_", "post_selection", "causal_power", "circuit_counts",
        "verdict", "witness", "hardest_devil", "blood_answer", "rupture", "apocalypse", "above",
        "below", "center", "devil", "blood", "tear", "spirit", "soil", "fruit", "seed", "cause",
        "leaves", "boundary", "output_type", "authorization", "execution_signal", "prereq", "result", "field",
    )
    if re.match(r"^(" + "|".join(structured_prefixes) + r")\b", stripped):
        return False
    if re.match(r"^\[[0-9]{2}\]", stripped):
        return False
    if re.match(r"^[A-Z]+↻", stripped):
        return False
    if re.match(r"^(SEAL|STRAIN|TEAR)\b", stripped):
        return False
    if " ::" in stripped or "::" in stripped:
        return False
    return bool(re.match(r"^[A-Z][A-Za-z ,;:'’\.\-]+[\.!?]?$", stripped))



def dim_flavor_line(line: str) -> str:
    return ANSI["gray"] + line + ANSI["reset"]



def colorize_output(text: str, mode: str = "auto") -> str:
    if not color_enabled(mode):
        return text


    lines = []
    for line in text.splitlines():
        raw = line
        flavor = is_flavor_line(raw)


        if raw in SECTION_COLOR:
            lines.append(paint(raw, SECTION_COLOR[raw], bold=True))
            continue

        if raw.startswith("◆ THE GARDEN ◆"):
            lines.append(paint(raw, "bright_green", bold=True))
            continue


        # Stage names in spread and testimony.
        raw = re.sub(r"\b(SEAL|STRAIN|TEAR)(?=\s)", lambda m: paint(m.group(1), "bright_yellow", bold=True), raw)


        # Fruit directions as tactile points.
        raw = raw.replace("▲", paint("▲", "bright_green", bold=True))
        raw = raw.replace("▶", paint("▶", "bright_yellow", bold=True))
        raw = raw.replace("▼", paint("▼", "bright_red", bold=True))
        raw = raw.replace("◀", paint("◀", "bright_magenta", bold=True))
        raw = raw.replace("◇", paint("◇", "bright_blue", bold=True))

        # Seal atoms and circuits.
        for atom, color in ATOM_COLOR.items():
            raw = re.sub(rf"(?<![A-Z]){atom}(?![A-Z])", lambda m, c=color: paint(m.group(0), c, bold=True), raw)


        # Verdicts.
        raw = raw.replace("DEVIL_CRIES", paint("DEVIL_CRIES", "bright_red", bold=True))
        raw = raw.replace("MAY_CRY", paint("MAY_CRY", "bright_yellow", bold=True))
        raw = raw.replace("NO_CRY", paint("NO_CRY", "gray", bold=True))
        raw = raw.replace("NO_TEAR", paint("NO_TEAR", "gray", bold=True))


        # Boundaries and refusals.
        if raw.startswith(("boundary", "output_type", "authorization", "execution_signal")):
            raw = paint(raw, "gray")
        if raw.startswith("cause"):
            raw = paint(raw, "bright_red")
        elif flavor:
            raw = dim_flavor_line(raw)
        lines.append(raw)

    return "\n".join(lines)




def main() -> None:
    parser = GardenParser(
        prog="garden",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "The Garden is called. The Cherubim greet the witness at the gate.\n\n"
            "They admit an inscription, not a command. Inside are three trees:\n\n"
            "  Life       spends leaves.\n"
            "  Knowledge  offers fruit.\n"
            "  Blood      irrigates the hidden seed until the image asks whether a devil may cry."
        ),
        epilog=(
            "MYTH\n"
            "  The witness speaks a wound-name. The Cherubim allow it into the Garden.\n"
            "  The Garden strips it to number, walks it through Life, recalls the serpent,\n"
            "  reveals the Tree of Blood, and asks whether the hardest devil cried.\n\n"
            "ALLOWED\n"
            "  garden INSCRIPTION\n"
            "      Cut one inscription. Return WITNESS, CASTING, THE FALL, END OF DAYS,\n"
            "      TEMPTATION, APOCALYPSE, SOIL AND BLOOD, MAY_CRY, and TESTIMONY.\n\n"
            "  garden --spread INSCRIPTION [INSCRIPTION ...]\n"
            "      Open the triplet gate. One to three inscriptions become SEAL, STRAIN,\n"
            "      and TEAR. Fruit, botany, seed, and testimony are shown as one image.\n\n"
            "COUNTED\n"
            "  ASCII letters and digits are counted by AQ. Spaces and punctuation may be\n"
            "  spoken, but they fall away before the Garden listens.\n\n"
            "NOT ALLOWED\n"
            "  No execution. No authorization. No prediction as command. No more than\n"
            "  three pressures. The Cherubim return symbolic residue only.\n\n"
            "COLOR\n"
            "  --color auto     color only when stdout is a terminal\n"
            "  --color always   force ANSI color\n"
            "  --color never    plain text"
        ),
    )
    parser.add_argument(
        "question",
        nargs="?",
        metavar="INSCRIPTION",
        help="one wound-name admitted through the gate",
    )
    parser.add_argument(
        "--spread",
        nargs="+",
        metavar="INSCRIPTION",
        help="open the triplet gate: SEAL, STRAIN, TEAR",
    )
    parser.add_argument(
        "--color",
        choices=("auto", "always", "never"),
        default="auto",
        help="ANSI color mode",
    )

    args = parser.parse_args()


    if args.spread:
        print(colorize_output(spread_report(args.spread), args.color))
        return


    if args.question is None:
        raise SystemExit(colorize_output(refusal("no inscription was given; the Cherubim keep the gate closed."), args.color))

    print(colorize_output(report(args.question), args.color))




if __name__ == "__main__":
    main()
