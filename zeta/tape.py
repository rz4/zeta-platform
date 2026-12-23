"""THE TAPE: a session as the pad words that drove it (docs/research/PLATFORM.md).

Every delay in the machine is legislated, so a cart, the save file it
started with and one pad word a frame reconstruct a session exactly. One
small file then serves three people: the player (ghosts, shared runs),
the developer (a bug that reproduces every time) and the hardware
designer (costs measured on real play instead of scripted routes).

TWO FORMS, one content.

  TEXT   witness.read_tape's: one pad word a line, line i driving frame i,
         '#' comments, an optional  @start N. What people read and edit.

  ZTP0   what the Pocket's recorder leaves in its memory, and what the
         OS writes to the card when the core exits. Little-endian 32-bit
         words:

             0   'ZTP0'
             1   LOADER_BUILD      the machine that recorded it
             2   the cart's sum    every word the loader delivered, added
                                   mod 2^32 -- which cart this was
             3   0                 reserved
             4+  runs              frames << 16 | pad -- "this pad word,
                                   held this many frames", 1..65,535

         A run of zero frames ends the tape, and so does the end of the
         file: the recorder's memory starts as zeros. THE RUN BEING HELD
         IS WRITTEN EVERY FRAME, in place, so the tape is whole at every
         instant -- there is no "finish" step for a power switch to beat.

  ZTP1   FOUR PADS (frontier 38). The same header under 'ZTP1', and a
         run that says whether anyone but the first pad spoke:

             more << 31 | frames << 16 | pad 1       frames 1..32,767
             pad 3 << 16 | pad 2                     } only when `more`
             pad 4                                   }

         A session on one pad costs the word a run it always did; one
         with company costs three. The recorder writes this form from
         the build that latches four pads; ZTP0 is still read, and is
         what every tape made before it is.

         THE SEAL, A RUN (spec.REG_SEAL, frontiers 39 and 41). Header
         word 3, reserved in ZTP0, is flags; bit 0 says every run ends
         with one more word:

             the seal as the run's LAST frame began

         -- everything asked of the machine and everything its program
         stored, up to that frame. It is rewritten in place each frame
         the run is held, like the count. A replay that reaches a run's
         last frame with another seal was not the same session, and the
         first run that says so names where: the session is proven up
         to the run before it. A solo run is then two words and a run
         with company four. Without the flag (a tape made by hand, or
         by a tool that had no machine) runs are as above and the tape
         proves nothing either way.

  ZTP2   HALF-WORDS, AND A SEAL EVERY EIGHTH RUN (build 115). His
         sessions of 2026-12-08 filled ZTP1's 128 KiB at 16,381 runs,
         27 and 33 minutes in, and he played on. Of those 32,762 runs
         93% changed ONE button and none had company, and every run
         carried a 32-bit seal. ZTP2 is the same header under 'ZTP2'
         (word 3: SEALED | the seal period << 16), then a stream of
         16-bit halves -- what the SRAM holds anyway, word w being
         halves 2w (low) and 2w + 1 -- in which a run is

             1 | bit (4) | frames (11)     pad 1 = the last run's pad 1
                                           with that one button flipped,
                                           pads 2-4 nobody; 1..2,047
             0 | more | frames (14)        1..16,383, then pad 1, and
                                           when `more` pads 2, 3 and 4

         -- the first form whenever it can be (the "last run" before the
         first is all zeros), chosen as the run BEGINS, and a run held
         past its form's limit goes on as a new run of the same pads
         (so the second form). Every SEAL_EVERY-th run, counting from
         the first, carries two more halves: its seal, low then high,
         as its last frame began -- rewritten as it is held, as in ZTP1.
         A zero half where a run would start ends the tape. Proof is
         coarser -- a parting is named to within eight runs, under a
         second of his play -- and the tape holds about three times as much
         of it (frontier 45).

`encode` is the reference recorder: the silicon's image must equal it,
word for word, for the same pads.
"""
from __future__ import annotations

import struct
from pathlib import Path

from . import spec

MAGIC0 = 0x5A545030             # 'ZTP0': one pad, runs to 65,535
MAGIC = 0x5A545031              # 'ZTP1': four pads, a seal a run (builds 106-114)
MAGIC2 = 0x5A545032             # 'ZTP2': halves, a seal an eighth run -- what is written now
MAGICS = (MAGIC0, MAGIC, MAGIC2)
SEAL_EVERY = 8                  # ZTP2: runs 0, 8, 16, ... carry the seal
FLIP = 1 << 15                  # ZTP2: a run that flipped one button
FLIP_MAX = 0x7FF
WHOLE_MAX = 0x3FFF
MORE2 = 1 << 14
HEADER_WORDS = 4
RUN_MAX0 = 0xFFFF
RUN_MAX = 0x7FFF
MORE = 1 << 31
SEALED = 1                      # header word 3, bit 0: a seal a run
PAD_MASK = 0xFFFF
#: the recorder's tape: 128 KiB of the Pocket's 256 KiB SRAM
#: (pocket/zeta_tape.v LOG_WORDS) -- 16,381 ZTP1 runs, about 27-33 minutes
#: of his play; as ZTP2 (build 115) 65,527 halves, about 50,000 of his runs
WORDS = 1 << 15
#: builds whose MACHINE is this one's -- only the recorder differs -- so a
#: tape they wrote replays here as exactly as one written today
SAME_LAW = (107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127)     # (128: 127 with the walker's early row end and the front end's shortcuts -- clocks only, every cart; 127: 126 and two instructions, ldg stg, to every cart that uses them not -- 124 to 126 were each the law before them and more, and were never added here; 124: 123 and one instruction, sinq, to every cart that uses it not; 123: 122 and the stick's sideways depth in the pad word's top four bits -- the pad's source only: a tape carries what the machine was given, and replays it exactly; 122: 121 and a docked analog stick baked into the d-pad's bits ahead of the pad word -- the pad's source only, nothing a cart or tape can tell apart; 121: 120 and FOG_DITHER_INV, to every cart that left FOG_RGB's bit 25 clear; 120: 119 and the fog's dither, to every cart that left FOG_RGB's bit 24 clear; 119: 118 and the materials, to every cart that left MAT_SRC nothing; 118: 117 and three instructions -- addk, seti, jnz -- to every cart that uses none of them; 117: 116 with the face bin in bands -- nothing a cart can see -- and two pointers past DMEM judged whole, as the law always did; 116: 115 and the view, to every cart that left CAM_ORTHO's tag alone; 115: 114 and the ZTP2 recorder -- recorder only; 113: 111 + 112; 114 samples the far memory's read on the falling edge and drives its clock from the pin -- timing only; 109, 112: the same machine to every cart that left the angles word's top two bits nothing -- spec.EDGE_PAL; 111: the pins' registers; 112: 109's line with the card bridge)


def cart_sum(cart: dict) -> int:
    """The sum of every word of the cart as deploy.write_zbin lays it out
    (IMEM, DMEM, then the segment) -- what the loader can add up as the
    words go by. Padding is zeros and adds nothing."""
    total = sum(int(w) for w in cart["imem"])
    total += sum(int(v) & spec.WORD_MASK for v in cart.get("dmem", {}).values())
    total += sum(int(v) & spec.WORD_MASK for v in cart.get("cram", {}).values())
    return total & 0xFFFFFFFF


def four(p) -> tuple[int, int, int, int]:
    """A frame's pads as four words: a bare word is the first pad's."""
    if isinstance(p, int):
        return (p & PAD_MASK, 0, 0, 0)
    q = tuple(int(x) & PAD_MASK for x in p)
    return (q + (0, 0, 0, 0))[:4]


def runs4(pads, run_max: int = RUN_MAX) -> list[tuple[int, tuple]]:
    """Frames as (count, four pad words) runs, none longer than run_max."""
    out: list[list] = []
    for p in pads:
        p = four(p)
        if out and out[-1][1] == p and out[-1][0] < run_max:
            out[-1][0] += 1
        else:
            out.append([1, p])
    return [(n, p) for n, p in out]


def runs(pads, run_max: int = RUN_MAX) -> list[tuple[int, int]]:
    """The first pad's words as (frames, pad) runs -- the runs of a
    session nobody else joined."""
    return [(n, p[0]) for n, p in runs4([four(p)[0] for p in pads], run_max)]


def runs2(pads) -> list[tuple[int, tuple, bool]]:
    """Frames as ZTP2's runs: (count, four pad words, flipped). A run's
    form is chosen as it begins -- one button flipped from the last run's
    pad 1 and nobody else, or not -- and caps its length."""
    out: list[list] = []
    last = 0
    for p in pads:
        p = four(p)
        if out and out[-1][1] == p and out[-1][0] < (FLIP_MAX if out[-1][2] else WHOLE_MAX):
            out[-1][0] += 1
            continue
        if out:
            last = out[-1][1][0]
        x = p[0] ^ last
        out.append([1, p, not any(p[1:]) and x != 0 and x & (x - 1) == 0])
    return [(n, p, fl) for n, p, fl in out]


def _encode2(pads, seals) -> list[int]:
    """ZTP2's halves after the header."""
    halves: list[int] = []
    f, prev = 0, 0
    for r, (n, p, flip) in enumerate(runs2(pads)):
        f += n
        if flip:
            bit = (p[0] ^ prev).bit_length() - 1
            halves.append(FLIP | bit << 11 | n)
        elif any(p[1:]):
            halves += [MORE2 | n, p[0], p[1], p[2], p[3]]
        else:
            halves += [n, p[0]]
        prev = p[0]
        if seals is not None and r % SEAL_EVERY == 0:
            s = seals[f - 1] & 0xFFFFFFFF
            halves += [s & 0xFFFF, s >> 16]
    return halves


def encode(pads, cart_sum_: int = 0, build: int | None = None,
           form: int = 2, seals=None) -> bytes:
    """The image the recorder holds after these pads: ZTP2; with `form`
    1 the ZTP1 builds 106-114 wrote, with 0 the ZTP0 a recorder before
    four pads held (one pad only).
    A frame is a pad word or up to four of them. `seals`, one a frame --
    the machine's seal as that frame BEGAN -- makes it the sealed tape
    the recorder writes; without them the runs carry none."""
    pads = list(pads)
    head = [spec.LOADER_BUILD if build is None else build,
            cart_sum_ & 0xFFFFFFFF, SEALED if (form and seals is not None) else 0]
    if seals is not None and len(seals) != len(pads):
        raise ValueError("a seal a frame, or none")
    if form == 2:
        if seals is not None:
            head[2] |= SEAL_EVERY << 16
        halves = _encode2(pads, seals)
        if HEADER_WORDS * 2 + len(halves) > 2 * WORDS - 1:      # (and the zero that ends it)
            raise ValueError(f"{len(halves)} halves of runs do not fit the "
                             f"recorder's {2 * (WORDS - HEADER_WORDS) - 1}")
        if len(halves) & 1:
            halves.append(0)                # the end, filling the last word
        return struct.pack(f"<{HEADER_WORDS}I{len(halves)}H", MAGIC2, *head, *halves)
    if form == 0:
        if any(four(p)[1:] != (0, 0, 0) for p in pads):
            raise ValueError("ZTP0 holds one pad")
        words = [MAGIC0] + head
        words += [(n << 16) | p for n, p in runs(pads, RUN_MAX0)]
    else:
        words = [MAGIC] + head
        f = 0
        for n, (a, b, c, d) in runs4(pads):
            f += n
            if b or c or d:
                words += [MORE | (n << 16) | a, (c << 16) | b, d]
            else:
                words.append((n << 16) | a)
            if seals is not None:
                words.append(seals[f - 1] & 0xFFFFFFFF)
    if len(words) > WORDS - 1:              # (and the zero that ends it)
        raise ValueError(f"{len(words) - HEADER_WORDS} words of runs do not "
                         f"fit the recorder's {WORDS - HEADER_WORDS - 1}")
    return struct.pack(f"<{len(words)}I", *words)


def from_card(blob: bytes) -> bytes:
    """The file the Pocket wrote, as the image the recorder held.

    BUILD 106 WRITES THE IMAGE ROTATED BY ONE WORD (first seen on glass,
    2026-11-20): file word i is tape word i + 1, and the magic is the
    file's LAST word. core_top fetches each word a read ahead, on the
    reading of io_bridge_peripheral.v that a device's data is sampled
    before its read strobe; on the Pocket every read returned the word
    its own strobe fetched. Why is not established. It is a rotation --
    nothing is lost -- so it is undone here, and a core that writes the
    image straight passes through untouched."""
    n = len(blob) // 4
    if n < HEADER_WORDS + 1:
        return blob
    first, last = (struct.unpack("<I", blob[o:o + 4])[0] for o in (0, 4 * (n - 1)))
    if first not in MAGICS and last in MAGICS:
        blob = blob[4 * (n - 1):4 * n] + blob[:4 * (n - 1)]
    # THE MAGIC'S LOW BIT COMES BACK CLEAR (on glass, 2026-11-30, fix/far-boot's core at both seeds and every
    # sealed tape since): the recorder writes 'ZTP1' and the file's rotated last word reads 'ZTP0'. Why is not
    # established -- it is the one word fetched after the image's end. A ZTP0 recorder never set header word 3
    # (it wrote 0 there), so a 'ZTP0' whose word 3 says SEALED is a ZTP1 tape, and is read as one.
    if n >= HEADER_WORDS:
        w0, w3 = struct.unpack("<I", blob[:4])[0], struct.unpack("<I", blob[12:16])[0]
        # ...and build 115's 'ZTP2' came back 'ZTP1' (on glass, 2026-12-09: the first ZTP2 tape). Only ZTP2 puts
        # a seal spacing in word 3's high half, so a ZTP0/ZTP1 magic with one there is a ZTP2 tape.
        if w0 in (MAGIC0, MAGIC) and w3 >> 16:
            blob = struct.pack("<I", MAGIC2) + blob[4:]
        elif w0 == MAGIC0 and w3 & SEALED:
            blob = struct.pack("<I", MAGIC) + blob[4:]
    return blob


def decode4(blob: bytes) -> tuple[dict, list[tuple]]:
    """-> ({'build', 'cart_sum', 'runs', 'form', 'seals'}, four pad words
    a frame). 'seals' is [(frame, seal)]: for each run of a sealed tape,
    its last frame and the machine's seal as that frame began."""
    n = len(blob) // 4
    if n < HEADER_WORDS:
        raise ValueError("too short to be a tape")
    words = struct.unpack(f"<{n}I", blob[:4 * n])
    if words[0] not in MAGICS:
        raise ValueError(f"not a ZTP0, ZTP1 or ZTP2 tape (magic {words[0]:#010x})")
    form = MAGICS.index(words[0])
    if form == 2:
        return _decode2(blob, words)
    sealed_ = bool(form and words[3] & SEALED)
    pads: list[tuple] = []
    seals: list[tuple[int, int]] = []
    count, i = 0, HEADER_WORDS
    while i < n:
        w = words[i]
        frames = (w >> 16) & (RUN_MAX if form else RUN_MAX0)
        if frames == 0:
            break
        more = bool(form and w & MORE)
        size = 1 + 2 * more + sealed_
        if i + size > n:                    # cut inside a run: it is not one
            break
        rest = (0, 0, 0)
        if more:
            rest = (words[i + 1] & PAD_MASK, words[i + 1] >> 16,
                    words[i + 2] & PAD_MASK)
        pads += [(w & PAD_MASK,) + rest] * frames
        if sealed_:
            seals.append((len(pads) - 1, words[i + size - 1]))
        i += size
        count += 1
    return {"build": words[1], "cart_sum": words[2], "runs": count,
            "form": form, "seals": seals, "used": i}, pads      # used: the image's words, header and runs


def _decode2(blob: bytes, words) -> tuple[dict, list[tuple]]:
    """ZTP2: the halves after the header, as encode() lays them."""
    nh = len(blob) // 2
    h = struct.unpack(f"<{nh}H", blob[:2 * nh])
    sealed_ = bool(words[3] & SEALED)
    every = max(1, words[3] >> 16)
    pads: list[tuple] = []
    seals: list[tuple[int, int]] = []
    count, i, prev = 0, 2 * HEADER_WORDS, 0
    while i < nh:
        w = h[i]
        if w == 0:
            break
        seal = sealed_ and count % every == 0
        if w & FLIP:
            frames, size = w & FLIP_MAX, 1
        else:
            frames, size = w & WHOLE_MAX, (5 if w & MORE2 else 2)
        if frames == 0:                     # no run is of no frames
            break
        if i + size + 2 * seal > nh:        # cut inside a run: it is not one
            break
        if w & FLIP:
            p = (prev ^ (1 << ((w >> 11) & 15)), 0, 0, 0)
        elif w & MORE2:
            p = tuple(h[i + 1:i + 5])
        else:
            p = (h[i + 1], 0, 0, 0)
        pads += [p] * frames
        i += size
        if seal:
            seals.append((len(pads) - 1, h[i] | h[i + 1] << 16))
            i += 2
        prev = p[0]
        count += 1
    return {"build": words[1], "cart_sum": words[2], "runs": count,
            "form": 2, "seals": seals, "used": (i + 1) // 2}, pads


def decode(blob: bytes) -> tuple[dict, list[int]]:
    """-> (header, the FIRST pad's words, one a frame): what a tape was
    before four pads, and what a one-player session still is."""
    head, pads = decode4(blob)
    return head, [p[0] for p in pads]


def _is_image(blob: bytes) -> bool:
    return len(blob) >= 4 and struct.unpack("<I", blob[:4])[0] in MAGICS


def read4(path) -> list[tuple]:
    """Four pad words a frame from either form: an image, or the text
    tape (a line is one to four words; the missing ones are nobody)."""
    blob = Path(path).read_bytes()
    if _is_image(blob):
        return decode4(blob)[1]
    pads = []
    for raw in blob.decode().splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("@start"):
            if int(line.split()[1], 0):
                raise ValueError(f"{path} starts at frame {line.split()[1]}: "
                                 f"a replay needs the session from its first frame")
            continue
        pads.append(four([int(t, 0) for t in line.split()]))
    return pads


def read(path) -> list[int]:
    """The first pad's words from either form."""
    return [p[0] for p in read4(path)]


def write_text(pads, path, note: str = "") -> None:
    """The text form, with runs commented so a person can find their way.
    A frame only the first pad spoke in is one word, as it always was."""
    def words(p):
        return " ".join(f"{x:#06x}" for x in (p if any(p[1:]) else p[:1]))
    lines = [f"# {note}"] if note else []
    f = 0
    for n, p in runs4(pads):
        lines.append(f"# frame {f}: {words(p)} for {n}")
        lines += [words(p)] * n
        f += n
    Path(path).write_text("\n".join(lines) + "\n")


def replay(cart: dict, pads, each=None):
    """The session again, on the reference machine: the cart from its first
    frame, a frame's pads at a time (a word, or four). -> the machine as the session left it
    (its picture, its sound, and `.vm.sd`, the card as the game wrote it).
    `each(frame, machine)` is called after every frame."""
    from . import cabinet
    m = cabinet.VirtualMachine(cart)
    m.frame_seals = []               # what a recorder would have been handed:
    for f, p in enumerate(pads):     # the seal as each frame began
        m.frame_seals.append(m.vm.seal)
        m.frame(*four(p))
        if each:
            each(f, m)
    return m


def sealed(header: dict, machine) -> str | None:
    """Why this replay is not the session the tape recorded, or None.
    The first run whose seal differs says where: everything up to the
    run before it happened as recorded. (A tape that kept no seals
    proves nothing either way, and says nothing.)"""
    proven = -1
    for f, want in header.get("seals", ()):
        if f >= len(machine.frame_seals):
            break
        got = machine.frame_seals[f]
        if got != want:
            return (f"the replay is the recorded session up to frame "
                    f"{proven + 1} and is another by frame {f + 1}: the tape "
                    f"was sealed {want:#010x} there and this holds {got:#010x}")
        proven = f
    return None


def check(header: dict, cart: dict) -> str | None:
    """Why this tape should not be trusted against this cart, or None."""
    if header["build"] != spec.LOADER_BUILD and header["build"] not in SAME_LAW:
        return (f"recorded on build {header['build']}, and this is "
                f"{spec.LOADER_BUILD}")
    want = cart_sum(cart)
    if header["cart_sum"] not in (0, want):
        return (f"recorded against a cart summing {header['cart_sum']:#010x}; "
                f"this one sums {want:#010x}")
    return None
