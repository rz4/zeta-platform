# The machine, in one page

This is a summary. The authority is `zeta/spec.py` (and `zeta/vm.py`, `zeta/gpu.py`, `zeta/audio.py`): every number
here is a constant there, with its reasoning written beside it. If this page and the law disagree, the law wins and
this page is wrong.

## At a glance

| | |
|---|---|
| Screen | 320 × 288, RGB555, a locked 60 frames a second |
| Clock | 51.84 MHz; a frame is **864,000 clocks** (`zeta budget` checks the worst frame) |
| CPU | a 32-bit stack machine: data stack 64 deep, return stack 16; **65,536 instructions a frame** (FUEL) |
| Program | 32,768 words in IMEM, or up to **1,048,576 words read from the cart** (`VPM_BASE`: the program cache, build 125) |
| Data memory | 16,384 32-bit words (DMEM): the game's state and every register |
| Cart memory | ~4 million words (CRAM): meshes, images, tables, program pages |
| Far memory | 16,777,216 words (SDRAM): the mover, 4,096 words a frame; or a word at a time with `ldf` / `stf` (build 126) |
| SD card | data slots, 1,024 words a request, landing on a legislated frame |
| 2D | a display list of up to 256 triangles a frame (HUD, text, flat shapes) |
| 3D | up to 64 objects (511 on the long list); meshes in DMEM or in the cart (2,048 vertices / 4,096 faces a frame from the cart) |
| Pixels | integer edge functions, exact to the pixel; flat, Gouraud, textured, lit faces; fog; outlines; depth-composited backdrops |
| Sound | 16 voices, 48 kHz, 800 samples a frame, sample-exact event lists and wave tables |
| Input | one pad word a frame (`REG_PAD`); four pads on the cabinet |

## How a frame runs

1. The machine latches the pad and the frame counter into DMEM (`REG_PAD`, `REG_FRAME`).
2. The program runs from address 0 until `halt`, or until its 65,536 instructions are spent (a lawful stop, not a
   crash). It reads and writes DMEM and asks for transfers by writing request registers (DMA from the cart, the far
   memory's mover, the SD card).
3. The GPU paints what DMEM describes: the backdrop, the object list, the display list. The sound engine plays 800
   samples from the voices' registers and event list.
4. Requested transfers land at the frame boundary, where the law says they do. Nothing the program can see depends on
   timing the law does not define, so every machine that runs the cart shows the same frames and plays the same
   samples.

What the machine showed and heard comes back as input to the next frame: `VIS_BASE` (how many pixels of each object
were drawn) and `AUD_BASE` (how loud each voice was).

## Memory map (the parts a cart touches first)

| address | what |
|---|---|
| 0 | `REG_FRAME`: the frame counter |
| 1 | `REG_PAD`: the pad word |
| 2-5 | the pick register: ask which triangle owns a pixel; the answer arrives next frame |
| 16 on | `USER_BASE`: where the cart's own variables begin |
| 12,288 | `DL_BASE`: the display list -- a count, then 7 words a triangle (`x0 y0 x1 y1 x2 y2 rgb`) |
| 14,084 | `OL_BASE`: the object list -- a count, then 6 words an object (`mesh x y z angles flags`) |
| 14,656 / 14,720 | `VIS_BASE` / `AUD_BASE`: what was seen and heard last frame |
| 16,229-16,232 | the far memory's mover: address, DMEM place, length, go |
| 16,283 | `VPM_BASE`: nonzero runs the program from the cart, from this cart address |

Every register, its rules and its history: `zeta/spec.py`.

## Instructions

The instruction set, generated from `spec.OPS`. An immediate is 24 bits, sign-extended; `push32` in the forge and the
assembler's large constants use `pushh` / `ori`.

| op | code | immediate | what it does |
|---|---|---|---|
| `halt` | 0x00 |  | end the frame |
| `push` | 0x01 | yes | push sign-extended imm24 |
| `load` | 0x02 | yes | push DMEM[imm] |
| `store` | 0x03 | yes | DMEM[imm] = pop |
| `loadi` | 0x04 |  | a=pop; push DMEM[a] |
| `storei` | 0x05 |  | a=pop; v=pop; DMEM[a]=v |
| `add` | 0x10 |  |  b=pop; a=pop; push a+b (wrapping) |
| `sub` | 0x11 |  |  b=pop; a=pop; push a-b |
| `mul` | 0x12 |  | low 32 bits of signed product |
| `mulq` | 0x13 |  | (a*b)>>16 of signed product: Q16.16 multiply |
| `and` | 0x14 |  |  push a & b |
| `or` | 0x15 |  |  push a \| b |
| `xor` | 0x16 |  |  push a ^ b |
| `shl` | 0x17 | yes | push(pop << imm) |
| `shr` | 0x18 | yes | push(pop >> imm), arithmetic |
| `lt` | 0x19 |  | push(1 if a<b else 0), signed |
| `eq` | 0x1A |  |  push(1 if a==b else 0) |
| `dup` | 0x20 |  |  push a copy of the top |
| `drop` | 0x21 |  |  discard the top |
| `swap` | 0x22 |  |  exchange the top two |
| `over` | 0x23 |  | push copy of second-from-top |
| `jmp` | 0x30 | yes | pc = imm |
| `jz` | 0x31 | yes | if pop==0: pc = imm |
| `call` | 0x32 | yes | rstack.push(pc); pc = imm |
| `ret` | 0x33 |  | pc = rstack.pop() |
| `pushh` | 0x06 | yes | push (imm24 & 0xFFFFFF) << 8: a constant's high 24 bits |
| `ori` | 0x07 | yes | tos \|= imm24 & 0xFFFFFF: ...and its low byte |
| `abs` | 0x1B |  | tos = \|tos\| (wrapping: \|-2^31\| is -2^31, as 0 - tos is) |
| `neg` | 0x1C |  | tos = 0 - tos |
| `mini` | 0x1D | yes | tos = min(tos, imm), signed |
| `maxi` | 0x1E | yes | tos = max(tos, imm), signed |
| `jnlt` | 0x34 | yes | b=pop; a=pop; if not a<b (signed): pc = imm |
| `jne` | 0x35 | yes | b=pop; a=pop; if a != b: pc = imm |
| `addk` | 0x08 | yes | tos = tos + imm (wrapping) |
| `seti` | 0x09 | yes | DMEM[imm & 0x3FFF] = (imm >> 14) & 0x3FF |
| `jnz` | 0x36 | yes | if pop != 0: pc = imm |
| `sinq` | 0x0A | yes | a=pop; i = a&255, or 256-(a&255) if a&256; v = DMEM[imm+i]; push (a&512 ? -v : v) |
| `ldf` | 0x0B |  | a=pop; push far[a] |
| `stf` | 0x0C |  | a=pop; v=pop; far[a] = v |


## The machines that run a cart

- **The law** (`zeta/vm.py`, `zeta/gpu.py`, `zeta/audio.py`): Python, the definition. `zeta run`, `zeta dump`.
- **The silicon** (`silicon/*.v`): the Verilog that is put on the FPGA, run under Verilator by `zeta cross`, which
  demands the frames *and* the audio be bit-equal to the law's, every frame.
- **The Pocket**: the same Verilog, fitted for the Analogue Pocket's Cyclone V (18,480 ALMs) on CI
  (`.github/workflows/fit.yml`), timed at four corners, packaged by `zeta deploy`.

## Generations

The machine grows by generations, each a build number (`LOADER_BUILD`, 126 today), each one witnessed by a cart that
fails without it, crossed against the silicon, and fitted. A cart written for an older build means the same thing on a
newer one. The record of what each generation added, and what it cost: `docs/research/ZETA0-FRONTIER.md`.
