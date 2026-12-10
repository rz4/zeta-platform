"""K4: is a candidate a discovery or one exact frame? Each candidate played from perturbed starts.

    k4_repro.py CART.zol CANDIDATES.json OUT.jsonl [-j 10]

CANDIDATES.json: [{"name", "scen", "seq", "keys": {feature: least}}] (k4_rank.py writes it). Every candidate is
played from its scenario's start and from PERTURB's: the prelude a few frames shorter or longer (so his place, his
pace and the phase of everything when the first press comes all differ) and the bodies moved a quarter of a unit
each way. A perturbed run REPRODUCES when every key feature reaches its least. One JSON line a (candidate, start)."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_lab as K                                             # noqa: E402

PERTURB = [(0, 0.0, 0.0), (-3, 0.0, 0.0), (-1, 0.0, 0.0), (1, 0.0, 0.0), (3, 0.0, 0.0),
           (0, 0.25, 0.0), (0, -0.25, 0.0), (0, 0.0, 0.25), (0, 0.0, -0.25), (2, 0.15, -0.15), (-2, -0.15, 0.15)]


def holds(f, keys):
    return all(f.get(k, 0) >= v for k, v in keys.items())


def main():
    cart, cands, out = sys.argv[1:4]
    j = int(sys.argv[sys.argv.index("-j") + 1]) if "-j" in sys.argv else 10
    cands = json.load(open(cands))
    lab = K.Lab(cart)
    tmp = Path(out + ".parts")
    tmp.mkdir(parents=True, exist_ok=True)
    live, t0 = {}, time.time()
    for scen in sorted({c["scen"] for c in cands}):
        mine = [c for c in cands if c["scen"] == scen]
        for pi, (dpre, du, dv) in enumerate(PERTURB):
            lab.load(lab.start(scen, dpre, du, dv))
            for c in mine:
                while len(live) >= j:
                    pid, _ = os.wait()
                    live.pop(pid, None)
                pid = os.fork()
                if pid == 0:
                    try:
                        ev, f, _, lk = K.run(lab, None, K.parse(c["seq"]), K.SCEN[scen]["stance"])
                        rec = dict(name=c["name"], scen=scen, perturb=[dpre, du, dv], ok=holds(f, c["keys"]),
                                   feats=f, events=ev, sig=K.signature(ev, f, lk))
                        (tmp / f"{c['name']}-{pi}.json").write_text(json.dumps(rec))
                    except BaseException:
                        import traceback
                        (tmp / f"{c['name']}-{pi}.err").write_text(traceback.format_exc())
                    finally:
                        os._exit(0)
                live[pid] = c["name"]
        print(f"{scen}: forked, {time.time() - t0:.0f} s", flush=True)
    while live:
        pid, _ = os.wait()
        live.pop(pid, None)
    with open(out, "w") as fo:
        for p in sorted(tmp.glob("*.json")):
            fo.write(p.read_text() + "\n")
    summary = {}
    for p in sorted(tmp.glob("*.json")):
        r = json.loads(p.read_text())
        summary.setdefault(r["name"], []).append(r["ok"])
    for n, oks in summary.items():
        print(f"{n}: {sum(oks)}/{len(oks)}")


if __name__ == "__main__":
    main()
