"""TND_CHESS (experiment, with TND_PARTS; the law's figures): the Forge's rows drawn as the fairy-chess kinds -- rigid parts out of the far
memory, as the player is. The asset (build/chess/kinds.npz: made on the desk, not carried in the repository) holds, for a row, its part
meshes and a record of every part for every frame of every clip the row's kit, reactions and falls have, in the cart's own clip names.
Here: the parts become pages after the player's image, the poses stand after them in the cart's order (kit, reactions, falls; then the
second form's kit and its passage), six words a part: mesh, place, turns, flags.
    build(path, slot0) -> rows: {row: n parts, stride, clip(name) -> frames, bank(clips) -> far address}; far {address: words}; image; far0"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import partlib
OBJ_CULL, OBJ_GOURAUD, OBJ_BLEND, OBJ_PART = 1, 2, 32, 1 << 11
VEIL = 9 << 24 | 1 << 29                                  # (a veil: added light, alpha 9 of 31 -- the lab's)
class Row:
    def __init__(s, z, row):
        s.row = row; s.parts = [str(n) for n in z[f'parts_{row}']]; s.n = len(s.parts); s.stride = 6 * s.n
        s.clips = {k[len(f'clip_{row}_'):]: z[k] for k in z.files if k.startswith(f'clip_{row}_')}
        s.forms = {k[len(f'form_{row}_'):]: z[k] for k in z.files if k.startswith(f'form_{row}_')}
        s.faces = sum(len(z[f'mesh_{row}_{i}_F']) for i in range(s.n)); s.at = {}
    def frames(s, clip, form=False): return len((s.forms if form else s.clips)[clip])
class NS: pass
def build(path, slot0):
    z = np.load(path); o = NS(); o.rows = {}; far = {}; slot = slot0; o.far0 = slot0 << 10
    for row in sorted({k.split('_')[1] for k in z.files if k.startswith('parts_')}):
        r = Row(z, row); r.desc = []; r.flags = []
        for i in range(r.n):
            P, F, C, veil = z[f'mesh_{row}_{i}_P'], z[f'mesh_{row}_{i}_F'].reshape(-1, 3), z[f'mesh_{row}_{i}_C'], bool(z[f'mesh_{row}_{i}_veil'])
            if not len(F): P = np.array([[-0.001, -9.0, 0], [0.001, -9.0, 0], [0, -9.0, 0.001]]); F = np.array([[0, 1, 2]]); C = np.zeros(3, np.int64)     # (a part with nothing realized: a speck under the floor)
            pages = partlib.page_words(P, F, [int(c) for c in C], fw=[VEIL] * len(F) if veil else None); a = slot
            for w in pages: far[slot << 10] = [int(x) & 0xffffffff for x in w]; slot += 1
            r.desc.append(0xA7000000 | len(pages) << 16 | a); r.flags.append(OBJ_PART | OBJ_GOURAUD | (OBJ_BLEND if veil else OBJ_CULL))
        o.rows[row] = r
    o.pose0 = slot << 10; o.words = []
    def bank(row, clips, form=False):
        """the far address of a bank: these clips' frames, one after another (stood once: asked again, the same place)"""
        r = o.rows[row]; key = (tuple(clips), form)
        if key not in r.at:
            assert not o.sealed, "a bank asked for after the image was laid out would stand outside it"
            r.at[key] = o.pose0 + len(o.words)
            for c in clips:
                for fr in (r.forms if form else r.clips)[c]:
                    for i in range(r.n):
                        x, y, z_, ya, pi, ro = fr[i]; o.words += [r.desc[i]] + [int(round(v * 65536)) & 0xffffffff for v in (x, y, z_)] + [(int(ya) & 1023) | (int(pi) & 1023) << 10 | (int(ro) & 1023) << 20, r.flags[i]]
        return r.at[key]
    o.bank = bank
    o.sealed = False
    def image():
        im = [w for a in sorted(far) for w in far[a]]; assert len(im) == o.pose0 - o.far0; o.sealed = True; return im + o.words
    o.image = image; o.far = far; o.pages = slot - slot0
    return o
