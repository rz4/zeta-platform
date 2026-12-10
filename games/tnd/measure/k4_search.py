"""K4 (games/tnd/docs/TND-INCARNATION.md section 6): an offline scripted search for interactions nobody authored.

    k4_search.py CART.zol OUTDIR [--scen run_at,wall,...] [--n 1000] [--seed 20261208] [-j 10]
    k4_search.py CART.zol OUTDIR --mutate RESULTS.jsonl --top 40 --n 600     (a second pass round the best)

For each scenario (k4_lab.SCEN) the start state is made once; then N short legal input sequences, drawn from the
player's vocabulary (k4_lab: stance, pad, button, held, let go, times) by a recorded seed -- trial i of scenario s
is numpy's default_rng([seed, s, i]), so any trial can be drawn again -- are each played in a forked copy of the
machine (fork: the copy is the start state, exactly). Every trial writes one JSON line: the sequence, its events,
its features, its signature and novelty (k4_lab.features, k4_lab.novelty). Nothing about damage is ranked.

Human-shaped by construction: a button is held 4 frames or more (10 and more most often) and let go 4 or more; a
mash is a button pressed and let go at those lengths; the shoulder and the pad are held through a segment."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_lab as K                                             # noqa: E402

STANCES = ["T", "B", "R", "G", "RG"]
PADW = (["U", "-", "D", "L", "R", "UL", "UR"], [0.30, 0.14, 0.12, 0.11, 0.11, 0.11, 0.11])
BTNW = (["-", "A", "X", "Y", "B"], [0.10, 0.23, 0.27, 0.22, 0.18])
HOLDW = ([4, 6, 10, 16, 30], [0.15, 0.20, 0.30, 0.20, 0.15])
RELW = ([4, 8, 14], [0.40, 0.35, 0.25])
TIMESW = ([1, 3, 6], [0.70, 0.20, 0.10])
MAXF = 170                                                     # a sequence's frames at most (before the tail)


def pick(rng, w):
    return w[0][int(rng.choice(len(w[0]), p=w[1]))]


def segment(rng, prev):
    st = prev if rng.random() < 0.6 else STANCES[int(rng.integers(len(STANCES)))]
    return (st, pick(rng, PADW), pick(rng, BTNW), int(pick(rng, HOLDW)), int(pick(rng, RELW)), int(pick(rng, TIMESW)))


def frames(seq, st0):
    return len(K.expand(seq, st0)[0]) - K.TAIL


def draw(seed, si, i, st0):
    rng = np.random.default_rng([seed, si, i])
    for _ in range(50):
        n = int(rng.integers(3, 7))
        seq, prev = [], st0
        for _ in range(n):
            s = segment(rng, prev)
            seq.append(s)
            prev = s[0]
        if frames(seq, st0) <= MAXF:
            return seq
    return seq[:3]


def mutate(rng, seq, st0):
    """one change a thumb could make: a length, a button, the pad, a stance, a segment more or fewer"""
    for _ in range(50):
        s = [list(x) for x in seq]
        k = int(rng.integers(len(s)))
        r = rng.random()
        if r < 0.25:
            s[k][3] = int(pick(rng, HOLDW))
        elif r < 0.40:
            s[k][4] = int(pick(rng, RELW))
        elif r < 0.55:
            s[k][2] = pick(rng, BTNW)
        elif r < 0.70:
            s[k][1] = pick(rng, PADW)
        elif r < 0.80:
            s[k][0] = STANCES[int(rng.integers(len(STANCES)))]
        elif r < 0.88:
            s[k][5] = int(pick(rng, TIMESW))
        elif r < 0.94 and len(s) < 6:
            s.insert(k + 1, list(segment(rng, s[k][0])))
        elif len(s) > 2:
            del s[k]
        t = [tuple(x) for x in s]
        if t != list(seq) and frames(t, st0) <= MAXF:
            return t
    return list(seq)


def pool(lab, blob, jobs, out, j, tag):
    """play each (id, seq) in a forked copy of the machine as blob left it; one JSON line each, appended to out"""
    lab.load(blob)
    tmp = Path(str(out) + f".{tag}.parts")
    tmp.mkdir(parents=True, exist_ok=True)
    live, t0, done = {}, time.time(), 0
    it = iter(jobs)
    more = True
    while more or live:
        while more and len(live) < j:
            try:
                ident, scen, st0, seq = next(it)
            except StopIteration:
                more = False
                break
            pid = os.fork()
            if pid == 0:
                try:
                    ev, f, _, livek = K.run(lab, None, seq, st0)
                    rec = dict(id=ident, scen=scen, seq=K.fmt(seq), events=ev, feats=f,
                               sig=K.signature(ev, f, livek), nov=K.novelty(f))
                    (tmp / f"{ident}.json").write_text(json.dumps(rec))
                except BaseException:
                    import traceback
                    (tmp / f"{ident}.err").write_text(traceback.format_exc())
                finally:
                    os._exit(0)
            live[pid] = ident
        pid, _ = os.wait()
        ident = live.pop(pid, None)
        done += 1
        if done % 100 == 0:
            print(f"  {tag}: {done} trials, {time.time() - t0:6.0f} s", flush=True)
    with open(out, "a") as fo:
        for p in sorted(tmp.glob("*.json")):
            fo.write(p.read_text() + "\n")
            p.unlink()
    tmp.rmdir()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cart")
    ap.add_argument("outdir")
    ap.add_argument("--scen", default=",".join(K.SCEN))
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261208)
    ap.add_argument("-j", type=int, default=10)
    ap.add_argument("--mutate")
    ap.add_argument("--top", type=int, default=40)
    a = ap.parse_args()
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    lab = K.Lab(a.cart)
    names = list(K.SCEN)
    for scen in a.scen.split(","):
        si = names.index(scen)
        st0 = K.SCEN[scen]["stance"]
        blob = lab.start(scen)
        if a.mutate:
            recs = [json.loads(x) for x in open(a.mutate) if x.strip()]
            recs = [r for r in recs if r["scen"] == scen]
            best = {}
            for r in sorted(recs, key=lambda r: -r["nov"]):          # (the best of each outcome, not one outcome many times)
                best.setdefault(r["sig"], r)
            seeds = sorted(best.values(), key=lambda r: -r["nov"])[:a.top]
            rng = np.random.default_rng([a.seed, si, 99])
            jobs = []
            for i in range(a.n):
                base = K.parse(seeds[i % len(seeds)]["seq"])
                jobs.append((f"{scen}-m{i}", scen, st0, mutate(rng, base, st0)))
            target = out / "mutate.jsonl"
        else:
            jobs = [(f"{scen}-{i}", scen, st0, draw(a.seed, si, i, st0)) for i in range(a.n)]
            target = out / "search.jsonl"
        print(f"{scen}: {len(jobs)} trials", flush=True)
        pool(lab, blob, jobs, target, a.j, scen)


if __name__ == "__main__":
    main()
