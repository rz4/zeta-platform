"""THE INSTRUMENTS: what two carts do on one tape, and what a session touches.

They were written for one game (games/tnd/measure/, out of a session's scratch) and read nothing of it: a cart's
NAMES are the forge's own comments ("; name: N words at A"), so any forged cart can be put through them.

  same()      two carts on one tape, every named cell every frame. A change that should not change the game -- a
              table moved, a mesh cut, a routine rewritten -- is proved by it: the cells are the game's state. A
              cell whose value is an address inside a named thing, moved exactly as that thing moved, is a POINTER and is told apart.
  pictures()  the same two carts, every Nth frame painted by both and held together.
  reads()     which words of data memory a session ever reads (the program's loads and the GPU's walk): what a
              tape never reads is a candidate for cutting -- only a candidate (a table is read by index from its
              neighbour; a short tape reads little).

A tape proves what it exercises. Use the longest there is.
"""
from __future__ import annotations

import bisect
import re
from pathlib import Path

import numpy as np

from . import cabinet, gpu, spec, tape as ztape

_NAME = re.compile(r"^; (\w+): (\d+) words at (\d+)", re.M)


def names(zol) -> dict[str, tuple[int, int]]:
    """a forged cart's names: name -> (address, words); the first of a name is the one placed first"""
    out = {}
    for m in _NAME.finditer(Path(zol).read_text()):
        out.setdefault(m.group(1), (int(m.group(3)), int(m.group(2))))
    return out


def pads_of(tape) -> list[tuple]:
    """a tape's frames as the four pads' words: a .ztp, or a list of words or of four-tuples already"""
    if isinstance(tape, (str, Path)):
        return [ztape.four(p) for p in ztape.read4(tape)]
    return [tuple(p) if isinstance(p, (tuple, list)) else (int(p), 0, 0, 0) for p in tape]


def _machine(zol, sd=None):
    cart = cabinet.load_cart(zol)
    for slot, words in (sd or {}).items():
        cart.setdefault("sd", {})[slot] = list(words)
    return cabinet.VirtualMachine(cart)


class _Blind:
    """no pictures while it is held: the law's cells do not need them -- UNLESS the cart reads the glass's answers
    (VIS, WHERE ON THE GLASS, the gaze, the pick), which only a paint writes. senses=True: the depth and owner planes
    are painted and nothing else (gpu.SENSE_ONLY; every word of DMEM as a full paint's, at about half its cost)"""
    def __init__(self, senses=False):
        self.senses = senses

    def __enter__(self):
        self.keep, self.keep_s = gpu.render, gpu.SENSE_ONLY
        if self.senses:
            gpu.SENSE_ONLY = True
            return self.keep
        blank = np.zeros((spec.H, spec.W, 3), np.uint8)
        gpu.render = lambda *a, **k: blank
        return self.keep

    def __exit__(self, *a):
        gpu.render, gpu.SENSE_ONLY = self.keep, self.keep_s


def hold(text: str):
    """'name=1,2,4' or 'name>0': a cell of cart A that, while it holds, means state is being MOVED (a film laid
    in, plates run out a few words a frame) and the two carts may be a frame apart -- not compared then"""
    if ">" in text:
        n, v = text.split(">")
        return n, lambda x, v=int(v): x > v
    n, v = text.split("=")
    return n, lambda x, s={int(t) for t in v.split(",")}: x in s


def same(zol_a, zol_b, tape, *, skip=(), frames=None, lag=0, holds=(), max_words=4, sd_a=None, sd_b=None,
         senses=False) -> dict:
    """every cell both carts name (of max_words or fewer, the same size in both), each word, every frame.
    -> {frames, cells, pointers: [(name, word)], different: {(name, word): (first frame, frames, a, b)}}
    lag: B is run that many idle frames first (its boot is longer). holds: see hold()."""
    pads = pads_of(tape)[:frames]
    na, nb = names(zol_a), names(zol_b)
    holds = [hold(h) if isinstance(h, str) else h for h in holds]
    keys = [k for k in na if k in nb and na[k][1] == nb[k][1] and na[k][1] <= max_words and not k.startswith(tuple(skip))]
    # (a POINTER: A's value is an address inside something A names, and B's is the same place in B's layout)
    spans = sorted((at, at + k, nb[n][0] - at) for n, (at, k) in na.items() if n in nb)
    starts = [s_[0] for s_ in spans]

    def moved(x, y):
        i = bisect.bisect_right(starts, x) - 1
        return i >= 0 and x < spans[i][1] and y - x == spans[i][2]
    seen, quiet = {}, 0
    with _Blind(senses):
        a, b = _machine(zol_a, sd_a), _machine(zol_b, sd_b)
        for _ in range(lag):
            b.frame(0, 0, 0, 0)
        for f, p in enumerate(pads):
            a.frame(*p)
            b.frame(*p)
            da, db = a.vm.dmem, b.vm.dmem
            if any(n in na and test(da[na[n][0]]) for n, test in holds):
                quiet = 2
            if quiet:
                quiet -= 1
                continue
            for k in keys:
                for o in range(na[k][1]):
                    x, y = da[na[k][0] + o], db[nb[k][0] + o]
                    if x != y:
                        r = seen.setdefault((k, o), [f, 0, True, x, y])
                        r[1] += 1
                        if not moved(x, y):
                            r[2] = False
    return {"frames": len(pads), "cells": len(keys),
            "pointers": sorted(k for k, v in seen.items() if v[2]),
            "different": {k: (v[0], v[1], v[3], v[4]) for k, v in seen.items() if not v[2]}}


def pictures(zol_a, zol_b, tape, every=60, *, frames=None, lag=0, sd_a=None, sd_b=None, when=None) -> dict:
    """every `every`th frame painted by both. when(dmem of A) -> bool chooses the frames that count.
    -> {painted, differ, worst: (pixels, frame), lists: (A's median, A's most, B's median, B's most)}"""
    pads = pads_of(tape)[:frames]
    with _Blind() as real:
        a, b = _machine(zol_a, sd_a), _machine(zol_b, sd_b)

        def paint(m):
            return real(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)
        for _ in range(lag):
            b.frame(0, 0, 0, 0)
        n = diff = 0
        worst, la, lb = (0, -1), [], []
        for f, p in enumerate(pads):
            a.frame(*p)
            b.frame(*p)
            if when is not None and not when(a.vm.dmem):
                continue
            la.append(spec.object_list(a.vm.dmem)[1])
            lb.append(spec.object_list(b.vm.dmem)[1])
            if f % every:
                continue
            n += 1
            k = int((paint(a) != paint(b)).any(2).sum())
            if k:
                diff += 1
                worst = max(worst, (k, f))
    med = lambda v: int(np.median(v)) if v else 0
    return {"painted": n, "differ": diff, "worst": worst, "lists": (med(la), max(la, default=0), med(lb), max(lb, default=0))}


class _Track(list):
    def __init__(self, words, seen, on):
        super().__init__(words)
        self.seen, self.on = seen, on

    def __getitem__(self, k):
        if self.on[0]:
            if isinstance(k, slice):
                i, j, _ = k.indices(len(self))
                self.seen[i:j] = 1
            else:
                self.seen[k] = 1
        return list.__getitem__(self, k)


def reads(zol, tape, *, after=0, frames=None, sd=None) -> np.ndarray:
    """a byte a word of data memory: 1 where the session, from frame `after` on, ever read it"""
    pads = pads_of(tape)[:frames]
    seen, on = np.zeros(spec.DMEM_WORDS, np.uint8), [False]
    m = _machine(zol, sd)
    m.vm.dmem = _Track(m.vm.dmem, seen, on)
    for f, p in enumerate(pads):
        on[0] = f >= after
        m.frame(*p)
    return seen


def unread(zol, seen) -> list[tuple[str, int, int]]:
    """(name, words, words never read), for every name with a word the session did not read; the most first"""
    out = []
    for n, (at, k) in names(zol).items():
        miss = k - int(seen[at:at + k].sum())
        if miss:
            out.append((n, k, miss))
    return sorted(out, key=lambda r: -r[2])
