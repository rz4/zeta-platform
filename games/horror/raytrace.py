"""raytrace.py -- the painter's visibility by ray, for the rooms the machine's own pass paints wrong.

FOUND 2026-12-21, from his "i think the folded had a corruption": paint.law_pass draws a backdrop's pieces through the
machine's geometry pass, cut into CELL tiles -- and the machine drops a face with a corner nearer than ZNEAR whole
(spec: "a face touching closer is out"), the law, right for a game at 60 Hz. A tall room's shots stand close to
galleries, rails and walls: whole tiles near the lens vanish and what lies behind shows through as wedges and black.
Against a ray trace of the same pieces (swarm/horror/shaft/raysurvey.py, the folded house): tall-room shots a median
10% of the picture the wrong piece, the worst 71%; flat-room shots 0% (0.1% at worst).

A backdrop is painted once, on the desk; it need not be drawn as the machine draws. So for those rooms each pixel's
ray finds its nearest piece exactly, at any distance. The depth kept with the picture stays the machine's: camera z
>> ZSHIFT, i.e. 512 a unit, saturated at ZFAR -- the body is tested against it as before.
Switch HORROR_TRACE=1 (off); gen_horror.painted applies it to rooms that are not flat (house._flat).
"""
from __future__ import annotations

import os

import numpy as np

from zeta import spec

import paint

TRACE = os.environ.get("HORROR_TRACE", "0") == "1"
NEAR = 1e-3


def trace_pass(cam, ps):
    """(ids, zbuf) as paint.law_pass gives them -- the piece each pixel sees (-1 none), its depth in the machine's
    units -- by ray, exactly"""
    D = paint.rays(cam)                                  # camera z of each ray is 1: t is the camera depth
    C = np.array([cam.x, cam.y, cam.z])
    best = np.full(D.shape[:2], np.inf)
    ids = np.full(D.shape[:2], -1, np.int64)
    for i, p in enumerate(ps):
        den = D @ p.n
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((p.o - C) @ p.n) / den
        w = C + D * t[..., None]
        uu = (w - p.o) @ p.u / (p.u @ p.u)
        vv = (w - p.o) @ p.v / (p.v @ p.v)
        hit = (t > NEAR) & (uu >= 0) & (uu <= 1) & (vv >= 0) & (vv <= 1) & (t < best)
        best[hit] = t[hit]
        ids[hit] = i
    z = np.where(np.isfinite(best), np.minimum(np.floor(best * (1 << (16 - spec.ZSHIFT))), spec.ZFAR), spec.ZFAR)
    return ids, z.astype(np.int64)


class traced:
    """with traced(): paint.paint(room, cam) sees by ray (its meshes are not built at all)"""
    def __enter__(self):
        self.lp, self.ms = paint.law_pass, paint.meshes
        paint.meshes = lambda ps: ps
        paint.law_pass = trace_pass
        return self

    def __exit__(self, *a):
        paint.law_pass, paint.meshes = self.lp, self.ms
