"""THE PALACE'S START SCREEN: a stretch of the player's own play, cut from a tape (P113).

    python3 games/tnd/tools/tnd_title_film.py TAPE.ztp BUILD.zol FIRST FRAMES [--card CARD.bin]

BUILD is the cart the tape was PLAYED ON (build/tapes keeps it beside the tape). The tape is replayed on it to the
frame FIRST, and what is written to assets/tnd/title_film.npz is:

  names, offsets, values   every symbol of that build's DMEM, by name, as it stood before frame FIRST -- the palace's
                           generator lays them over its own boot image by NAME, so a later build (new cells, moved
                           cells) still starts the stretch where he was
  boot                     the same words as that build BOOTS them: only a word play has changed is carried over --
                           a word still at its boot value may be an ADDRESS in that build's layout (a size's row
                           points at its strings), and the new build's own is the right one
  runs                     his pads over the stretch, run-length: pad | frames << 16
  frame0                   the frame counter as its first frame saw it (the minds read it: the cart offsets it)
  px, pz                   where he was each frame of it -- the gate that the stretch still plays as he played it

The tape and the cut are his play: assets/ is not tracked.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from zeta import cabinet, deploy, gpu, spec, tape as ztape, experience as X  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tape")
    ap.add_argument("build")
    ap.add_argument("first", type=int)
    ap.add_argument("frames", type=int)
    ap.add_argument("--card", default=str(ROOT / "build" / "tapes" / "20261121-172911.card.bin"))
    ap.add_argument("--out", default=str(ROOT / "assets" / "tnd" / "title_film.npz"))
    a = ap.parse_args()
    gpu.render = lambda *x, **k: np.zeros((spec.H, spec.W, 3), np.uint8)   # (the game never reads the pick)
    _, pads = ztape.decode(Path(a.tape).read_bytes())
    syms = X.symbols(Path(a.build).read_text())
    c = cabinet.load_cart(Path(a.build))
    c["sd"] = deploy.card_images(a.card)
    m = cabinet.VirtualMachine(c)
    for f in range(a.first):
        m.frame(pads[f])
    dmem = np.asarray(m.vm.dmem, np.uint32)
    boot = np.zeros(spec.DMEM_WORDS, np.uint32)                        # (the build's own boot image)
    for adr, v in c["dmem"].items():
        boot[int(adr)] = int(v) & 0xFFFFFFFF
    names, offs, vals, boots = [], [0], [], []
    for k, (adr, n) in syms.items():
        if adr + n > spec.DMEM_WORDS:                 # (a CRAM symbol: not state)
            continue
        names.append(k)
        vals.extend(dmem[adr:adr + n].tolist())
        boots.extend(boot[adr:adr + n].tolist())
        offs.append(len(vals))
    px, pz, frame0 = [], [], None
    seg = [int(p) for p in pads[a.first:a.first + a.frames]]
    for p in seg:
        m.frame(p)
        if frame0 is None:                            # (the frame counter as the stretch's first frame saw it)
            frame0 = int(m.vm.dmem[spec.REG_FRAME])
        px.append(spec.s32(m.vm.dmem[syms["px"][0]]))
        pz.append(spec.s32(m.vm.dmem[syms["pz"][0]]))
    runs = []
    for p in seg:
        p &= 0xFFFF
        if runs and runs[-1] & 0xFFFF == p and runs[-1] >> 16 < 0x7FFF:
            runs[-1] += 1 << 16
        else:
            runs.append(p | 1 << 16)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.out, names=np.array(names), offsets=np.array(offs, np.int64), values=np.array(vals, np.uint32), boot=np.array(boots, np.uint32),
                        runs=np.array(runs, np.uint32), frame0=frame0, px=np.array(px, np.int64), pz=np.array(pz, np.int64),
                        source=np.array([str(a.tape), str(a.build), a.first, a.frames], dtype=object))
    print(f"{a.out}: {len(names)} symbols, {len(runs)} runs of pads over {len(seg)} frames")


if __name__ == "__main__":
    main()
