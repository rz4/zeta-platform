#!/usr/bin/env python3
"""gen_far.py -- writes carts/witness/far.zol: spec.FAR_GO's witness.

SIXTEEN MILLION WORDS, BY THE MOVER. Every frame the cart fills a block
of DMEM with a pattern no other frame makes, and asks the far mover for
one thing, turn about:

    a STORE    the block, to a far address that changes every time --
               chosen to run across the end of a row of the part, and
               from bank to bank
    a FETCH    from far memory nothing has ever written -- the same row
               of the bank beside the store's: zeros, by law
    a FETCH    of what was stored, into another block
    a REQUEST THAT DOES NOT FIT   too long, or running off the end of the
               far memory: nothing moves -- the block keeps what the
               fetch before left in it -- and GO is cleared all the same

HOW IT WITNESSES ITSELF. What comes back is numbers in DMEM, and the
cross compares pictures. So the block that fetches land in, and the GO
cell, are xored and folded, and the marker stands where the fold puts
it -- seen.zol's way. One word of one fetch wrong, or a refused request
that moved anyway, or a GO left standing, and the marker is elsewhere.

Run me after changing anything: python3 carts/witness/gen_far.py
"""
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import carts as _carts                         # noqa: E402
_carts.on_path()                 # sibling generators, wherever they live
from zeta import spec                          # noqa: E402
from gen_cube import cube_mesh, data_lines, ground_mesh   # noqa: E402

ONE = 65536
GROUND_AT, CUBE_AT = 512, 1400
P, ACC, H = 16, 17, 18                         # scratch

_OBJ = [spec.OL_BASE + 1 + k * spec.OL_STRIDE for k in range(4)]
_X, _Z = 1, 3                                  # field offsets in a record
SRC, DST, I = 3000, 3200, 19                  # two blocks of 64, a counter
RUN = 64

PROGRAM = f"""
load {P}
push 1
add
store {P}

; ---- fill SRC: word i = P*40503 + i*2654435 xor i<<7 -----------------
push 0
store {I}
fill:
load {P}
push 40503
mul
load {I}
push 2654435
mul
add
load {I}
shl 7
xor
push {SRC}
load {I}
add
storei
load {I}
push 1
add
dup
store {I}
push {RUN}
lt
jz filled
jmp fill
filled:

; ---- the far address this turn: rows' ends, and every bank -----------
; a = ((P>>2) & 31) * 500 + 480  +  ((P>>2) & 3) << 22
load {P}
shr 2
push 31
and
push 500
mul
push 480
add
load {P}
shr 2
push 3
and
shl 22
add
store {spec.FAR_ADDR}
push {RUN}
store {spec.FAR_LEN}

; ---- turn about, by P & 3 --------------------------------------------
load {P}
push 3
and
dup
jz do_store
dup
push 1
eq
jz not_blank
drop
; a fetch from where nothing was ever written: THE SAME ROW OF THE BANK
; BESIDE IT. A controller that kept a row open and forgot which bank it
; was in would hand back what the store just wrote.
; ...beginning at the store's LAST word, which is the row the store
; left open (a run may cross a row's end; its last word names the row)
load {spec.FAR_ADDR}
push {RUN - 1}
add
pushh 16384
xor
store {spec.FAR_ADDR}
push {DST}
store {spec.FAR_DMEM}
push {spec.FAR_FETCH}
store {spec.FAR_GO}
jmp asked
not_blank:
dup
push 2
eq
jz do_bad
drop
push {DST}
store {spec.FAR_DMEM}
push {spec.FAR_FETCH}
store {spec.FAR_GO}
jmp asked
do_bad:
drop
; a request that does not fit: off the end of the far memory on one
; turn, too long on the next. DST must keep what it held.
push {DST}
store {spec.FAR_DMEM}
load {P}
push 4
and
jz too_long
pushh 65535
ori 240
store {spec.FAR_ADDR}
push {spec.FAR_FETCH}
store {spec.FAR_GO}
jmp asked
too_long:
push 5000
store {spec.FAR_LEN}
push {spec.FAR_FETCH}
store {spec.FAR_GO}
jmp asked
do_store:
drop
push {SRC}
store {spec.FAR_DMEM}
push {spec.FAR_STORE}
store {spec.FAR_GO}
asked:

; ---- the fold: DST's 64 words as LAST frame's request left them, and
; what GO held when this program began (it must have been cleared) -----
load {ACC}
store {H}
push 0
store {I}
push 0
store {ACC}
fold:
load {ACC}
push {DST}
load {I}
add
loadi
xor
load {I}
shl 3
add
store {ACC}
load {I}
push 1
add
dup
store {I}
push {RUN}
lt
jz folded
jmp fold
folded:

load {ACC}
load {ACC}
shr 5
xor
load {ACC}
shr 11
xor
load {ACC}
shr 17
xor
load {ACC}
shr 23
xor
store {H}

load {H}
push 7
and
shl 16
push 196608
sub
store {_OBJ[3] + _X}

load {H}
shr 3
push 7
and
shl 16
push 262144
add
store {_OBJ[3] + _Z}
halt
"""


def main():
    g_verts, g_faces = ground_mesh(10, 1)
    c_verts, c_faces = cube_mesh()
    g_lines, g_len = data_lines(GROUND_AT, g_verts, g_faces)
    c_lines, c_len = data_lines(CUBE_AT, c_verts, c_faces)
    assert GROUND_AT + g_len <= CUBE_AT and CUBE_AT + c_len <= spec.DL_BASE

    objs = [
        # 0: the ground. A big count, so the fold's HIGH bits get used
        (GROUND_AT, 0, 0, 0, 0, spec.OBJ_CULL),
        # 1: the subject, standing still and being hidden
        (CUBE_AT, 0, 0, int(3.2 * ONE), 0, spec.OBJ_CULL),
        # 2: the occluder, sweeping. CLOSE, so that mid-crossing it
        #    hides the subject entirely and the count reaches zero
        (CUBE_AT, 0, 0, int(1.15 * ONE), 0, spec.OBJ_CULL | spec.OBJ_EDGE),
        # 3: the marker, standing where the counts put it
        (CUBE_AT, 0, 0, int(4.0 * ONE), 0, spec.OBJ_CULL | spec.OBJ_EDGE),
    ]
    ol = " ".join(str(v) for o in objs for v in o)

    out = ["; far.zol -- spec.FAR_GO's witness. GENERATED by",
           "; carts/witness/gen_far.py -- edit that, not this.",
           ";",
           "; The marker cube stands where the frame's visible-pixel counts",
           "; put it. Both machines count off their own identity plane; if",
           "; either is off by a pixel the marker lands somewhere else.",
           "",
           ".data 8 0 91750 -262144 0    ; camera: x 0, y 1.4, z -4",
           f".data {spec.EDGE_RGB} 16316096   ; 0xF8F8C0",
           f".data {spec.AU_BASE + 4} 38448 6",
           "",
           f"; object list: {len(objs)} objects",
           f".data {spec.OL_BASE} {len(objs)} {ol}",
           "",
           f"; ---- ground mesh: {g_len} words ----"]
    out += g_lines
    out += ["", f"; ---- cube mesh: {c_len} words ----"] + c_lines
    out.append(PROGRAM)
    path = Path(__file__).parent / "far.zol"
    path.write_text("\n".join(out))
    print(f"wrote {path}: {len(objs)} objects, ground {g_len}w, cube {c_len}w")


if __name__ == "__main__":
    main()
