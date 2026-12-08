"""THE TAPE: a session as the pad words that drove it (docs/PLATFORM.md).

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

`encode` is the reference recorder: the silicon's image must equal it,
word for word, for the same pads.
"""
from __future__ import annotations

import struct
from pathlib import Path

from . import spec

MAGIC0 = 0x5A545030             # 'ZTP0': one pad, runs to 65,535
MAGIC = 0x5A545031              # 'ZTP1': four pads -- what is written now
MAGICS = (MAGIC0, MAGIC)
HEADER_WORDS = 4
RUN_MAX0 = 0xFFFF
RUN_MAX = 0x7FFF
MORE = 1 << 31
SEALED = 1                      # header word 3, bit 0: a seal a run
PAD_MASK = 0xFFFF
#: the recorder's tape: 128 KiB of the Pocket's 256 KiB SRAM
#: (pocket/zeta_tape.v LOG_WORDS) -- up to 32,763 runs (16,381 sealed ones,
#: about 8,190 more than build 107's 64 KiB, which his longest sessions filled)
WORDS = 1 << 15
#: builds whose MACHINE is this one's -- only the recorder differs -- so a
#: tape they wrote replays here as exactly as one written today
SAME_LAW = (107, 108, 109, 110, 111, 112)     # (109, 112: the same machine to every cart that left the angles word's top two bits nothing -- spec.EDGE_PAL; 111: the pins' registers; 112: 109's line with the card bridge)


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


def encode(pads, cart_sum_: int = 0, build: int | None = None,
           form: int = 1, seals=None) -> bytes:
    """The image the recorder holds after these pads: ZTP1, or with
    `form` 0 the ZTP0 a recorder before four pads held (one pad only).
    A frame is a pad word or up to four of them. `seals`, one a frame --
    the machine's seal as that frame BEGAN -- makes it the sealed tape
    the recorder writes; without them the runs carry none."""
    pads = list(pads)
    head = [spec.LOADER_BUILD if build is None else build,
            cart_sum_ & 0xFFFFFFFF, SEALED if (form and seals is not None) else 0]
    if form == 0:
        if any(four(p)[1:] != (0, 0, 0) for p in pads):
            raise ValueError("ZTP0 holds one pad")
        words = [MAGIC0] + head
        words += [(n << 16) | p for n, p in runs(pads, RUN_MAX0)]
    else:
        if seals is not None and len(seals) != len(pads):
            raise ValueError("a seal a frame, or none")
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
        if w0 == MAGIC0 and w3 & SEALED:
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
        raise ValueError(f"not a ZTP0 or ZTP1 tape (magic {words[0]:#010x})")
    form = MAGICS.index(words[0])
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
