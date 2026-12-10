"""K4: shrink a candidate to the fewest presses that still do it (as a property test shrinks a failing case).

    k4_shrink.py CART.zol CANDIDATES.json OUT.json [-j 10] [--rounds 4]

A random sequence carries presses that do nothing. Each round tries every variant one simplification away -- a
segment dropped, a mash made one press, a pad made Up or none, a stance made the one before it -- each from the
scenario's own start, and keeps the shortest (fewest segments, then frames) whose key features still reach their
least (k4_rank.keys_of). Writes the candidates back with their shrunk sequences (and the original as seq0)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_lab as K                                             # noqa: E402


def variants(seq):
    out = []
    for k in range(len(seq)):
        if len(seq) > 1:
            out.append(seq[:k] + seq[k + 1:])
        s = list(seq[k])
        if s[5] > 1:
            out.append(seq[:k] + [tuple(s[:5] + [1])] + seq[k + 1:])
        if s[1] not in ("U", "-"):
            for p in ("U", "-"):
                out.append(seq[:k] + [tuple([s[0], p] + s[2:])] + seq[k + 1:])
        if k > 0 and s[0] != seq[k - 1][0]:
            out.append(seq[:k] + [tuple([seq[k - 1][0]] + s[1:])] + seq[k + 1:])
        if s[2] != "-" and s[3] > 10:
            out.append(seq[:k] + [tuple(s[:3] + [10] + s[4:])] + seq[k + 1:])
    return out


def cost(seq, st0):
    return (len(seq), sum(s[5] for s in seq), len(K.expand(seq, st0)[0]))


def trial_many(lab, blob, seqs, st0, keys, j):
    """-> [ok] for each seq, played in forks of blob"""
    lab.load(blob)
    rfd = {}
    live = {}
    res = [False] * len(seqs)
    idx = 0
    while idx < len(seqs) or live:
        while idx < len(seqs) and len(live) < j:
            r, w = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(r)
                ok = False
                try:
                    _, f, _, _ = K.run(lab, None, seqs[idx], st0)
                    ok = all(f.get(k, 0) >= v for k, v in keys.items())
                finally:
                    os.write(w, b"1" if ok else b"0")
                    os._exit(0)
            os.close(w)
            live[pid] = (idx, r)
            idx += 1
        pid, _ = os.wait()
        i, r = live.pop(pid)
        res[i] = os.read(r, 1) == b"1"
        os.close(r)
    return res


def main():
    cart, cands, out = sys.argv[1:4]
    j = int(sys.argv[sys.argv.index("-j") + 1]) if "-j" in sys.argv else 10
    rounds = int(sys.argv[sys.argv.index("--rounds") + 1]) if "--rounds" in sys.argv else 4
    cands = json.load(open(cands))
    lab = K.Lab(cart)
    blobs = {}
    for c in cands:
        scen, st0 = c["scen"], K.SCEN[c["scen"]]["stance"]
        if scen not in blobs:
            blobs[scen] = lab.start(scen)
        seq = K.parse(c["seq"])
        c.setdefault("seq0", c["seq"])
        for _ in range(rounds):
            vs = sorted({tuple(v) for v in variants(seq)}, key=lambda v: cost(list(v), st0))
            vs = [list(v) for v in vs if cost(list(v), st0) < cost(seq, st0)]
            if not vs:
                break
            oks = trial_many(lab, blobs[scen], vs, st0, c["keys"], j)
            good = [v for v, ok in zip(vs, oks) if ok]
            if not good:
                break
            seq = good[0]
        c["seq"] = K.fmt(seq)
        print(f"{c['name']}: {c['seq0']}  ->  {c['seq']}", flush=True)
    Path(out).write_text(json.dumps(cands, indent=1))


if __name__ == "__main__":
    main()
