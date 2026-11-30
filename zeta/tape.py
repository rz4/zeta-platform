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

         Header word 3, reserved in ZTP0, is THE SEAL (spec.REG_SEAL,
         frontier 39): the word the machine held as the last recorded
         frame began -- everything asked of it and everything its
         program stored, up to that frame. A replay that reaches the
         same frame with a different seal was not the same session:
         another cart, another card, another machine. 0 is "not kept".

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
PAD_MASK = 0xFFFF
#: the recorder's tape: 64 KiB of the Pocket's 256 KiB SRAM
#: (pocket/zeta_tape.v LOG_WORDS) -- 16,380 runs
WORDS = 1 << 14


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
           form: int = 1, seal: int = 0) -> bytes:
    """The image the recorder holds after these pads: ZTP1, or with
    `form` 0 the ZTP0 a recorder before four pads held (one pad only).
    A frame is a pad word or up to four of them."""
    head = [spec.LOADER_BUILD if build is None else build,
            cart_sum_ & 0xFFFFFFFF, seal & 0xFFFFFFFF if form else 0]
    if form == 0:
        if any(four(p)[1:] != (0, 0, 0) for p in pads):
            raise ValueError("ZTP0 holds one pad")
        words = [MAGIC0] + head
        words += [(n << 16) | p for n, p in runs(pads, RUN_MAX0)]
    else:
        words = [MAGIC] + head
        for n, (a, b, c, d) in runs4(pads):
            if b or c or d:
                words += [MORE | (n << 16) | a, (c << 16) | b, d]
            else:
                words.append((n << 16) | a)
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
        return blob[4 * (n - 1):4 * n] + blob[:4 * (n - 1)]
    return blob


def decode4(blob: bytes) -> tuple[dict, list[tuple]]:
    """-> ({'build', 'cart_sum', 'runs', 'form'}, four pad words a frame)."""
    n = len(blob) // 4
    if n < HEADER_WORDS:
        raise ValueError("too short to be a tape")
    words = struct.unpack(f"<{n}I", blob[:4 * n])
    if words[0] not in MAGICS:
        raise ValueError(f"not a ZTP0 or ZTP1 tape (magic {words[0]:#010x})")
    form = MAGICS.index(words[0])
    pads: list[tuple] = []
    count, i = 0, HEADER_WORDS
    while i < n:
        w = words[i]
        frames = (w >> 16) & (RUN_MAX if form else RUN_MAX0)
        if frames == 0:
            break
        rest = (0, 0, 0)
        if form and w & MORE:
            if i + 2 >= n:                  # cut inside a run: it is not one
                break
            rest = (words[i + 1] & PAD_MASK, words[i + 1] >> 16,
                    words[i + 2] & PAD_MASK)
            i += 2
        i += 1
        pads += [(w & PAD_MASK,) + rest] * frames
        count += 1
    return {"build": words[1], "cart_sum": words[2], "runs": count,
            "form": form, "seal": words[3] if form else 0}, pads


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
    m.tape_seal = 0                  # what a recorder would have written:
    for f, p in enumerate(pads):     # the seal as the last frame began
        m.tape_seal = m.vm.seal
        m.frame(*four(p))
        if each:
            each(f, m)
    return m


def sealed(header: dict, machine) -> str | None:
    """Why this replay is not the session the tape recorded, or None.
    (A tape without a seal -- ZTP0, or word 3 zero -- proves nothing
    either way, and says nothing.)"""
    want = header.get("seal", 0)
    if want and want != machine.tape_seal:
        return (f"the tape was sealed {want:#010x} at its last frame and "
                f"this replay holds {machine.tape_seal:#010x}")
    return None


def check(header: dict, cart: dict) -> str | None:
    """Why this tape should not be trusted against this cart, or None."""
    if header["build"] != spec.LOADER_BUILD:
        return (f"recorded on build {header['build']}, and this is "
                f"{spec.LOADER_BUILD}")
    want = cart_sum(cart)
    if header["cart_sum"] not in (0, want):
        return (f"recorded against a cart summing {header['cart_sum']:#010x}; "
                f"this one sums {want:#010x}")
    return None
