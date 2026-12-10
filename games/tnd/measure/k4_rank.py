"""K4: rank the search's trials by physical novelty and feasibility, dedupe by outcome, sort into the families.

    k4_rank.py OUTDIR [--top 6] [--write CANDIDATES.json] [--per 4]

Reads OUTDIR/search.jsonl (and mutate.jsonl if there). For each scenario an outcome (k4_lab.signature) is
counted; a trial's rank is its novelty times how rare its outcome is in its scenario (log), less a little for
length (a shorter way to the same outcome is the better candidate). The best trial of each outcome only.
Families (TND-INCARNATION section 6), by what was observed in the trial:
  aerial relay        two or more relays (a low point he springs 0.3 or more off), or 80+ frames aloft, with a contact
  surface exchange    a wall struck the body (kin_fly_walled), and he reached it again or it went on
  counter-trajectory  a body sent into another (yard_bowled)
  arrest and release  begun in the run; a stance change; a contact with momentum carried through 3+ changes
  time composition    he covered a unit or more in slowed time while a body moved, then a contact
  cadence change      a mash and a held press of the same button in one sequence, with a contact
The pogo control: the air scenario's trials with 100+ frames aloft and X mashed."""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_lab as K                                             # noqa: E402


def families(r):
    f, seq = r["feats"], K.parse(r["seq"])
    fam = []
    contact = f.get("hits", 0) + f.get("bowls", 0) + f.get("walls", 0) > 0
    if (f.get("relays", 0) >= 2 or f.get("max_air", 0) >= 80) and contact:
        fam.append("aerial relay")
    if f.get("walls", 0) >= 1 and (f.get("recontact", 0) or f.get("chain", 0) >= 3):
        fam.append("surface exchange")
    if f.get("bowls", 0) >= 1:
        fam.append("counter-trajectory")
    st0 = K.SCEN[r["scen"]]["stance"]
    if st0 == "R" and any(s[0] not in ("R", "RG") for s in seq) and f.get("carry_changes", 0) >= 3 and contact:
        fam.append("arrest and release")
    if f.get("slow_reposition", 0) >= 1.0 and contact:
        fam.append("time composition")
    btn = {}
    for s in seq:
        if s[2] != "-":
            btn.setdefault(s[2], set()).add("mash" if s[5] > 1 else ("held" if s[3] >= 16 else "tap"))
    if any(len(v) >= 2 and "mash" in v for v in btn.values()) and contact:
        fam.append("cadence change")
    return fam


def keys_of(f):
    """the features a perturbed run must reach to count as the same discovery (half the original's, at least 1)"""
    k = {}
    for n, lo in (("relays", 2), ("bowls", 1), ("walls", 1), ("recontact", 1), ("juggles", 1)):
        if f.get(n, 0) >= lo:
            k[n] = max(lo, f[n] // 2)
    if f.get("max_air", 0) >= 80:
        k["max_air"] = int(f["max_air"] * 0.6)
    if f.get("chain", 0) >= 3:
        k["chain"] = 3
    if f.get("carry_changes", 0) >= 4:
        k["carry_changes"] = 3
    return k


def load(outdir):
    recs = []
    for nm in ("search.jsonl", "mutate.jsonl"):
        p = Path(outdir) / nm
        if p.is_file():
            recs += [json.loads(x) for x in open(p) if x.strip()]
    for r in recs:
        r["sig"] = K.signature([tuple(e) for e in r["events"]], r["feats"], None)
    return recs


def rank(recs):
    freq = Counter((r["scen"], r["sig"]) for r in recs)
    tot = Counter(r["scen"] for r in recs)
    for r in recs:
        rar = math.log(tot[r["scen"]] / freq[(r["scen"], r["sig"])]) + 1.0
        r["rank"] = r["nov"] * rar - 0.01 * r["feats"].get("seq_frames", 0) - 0.3 * len(K.parse(r["seq"]))
        r["fam"] = families(r)
        r["freq"] = freq[(r["scen"], r["sig"])]
    best = {}
    for r in sorted(recs, key=lambda r: -r["rank"]):
        best.setdefault((r["scen"], r["sig"]), r)
    return sorted(best.values(), key=lambda r: -r["rank"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--per", type=int, default=4)
    ap.add_argument("--write")
    a = ap.parse_args()
    recs = load(a.outdir)
    print(f"{len(recs)} trials; outcomes: {len({(r['scen'], r['sig']) for r in recs})}")
    for s in K.SCEN:
        n = [r for r in recs if r["scen"] == s]
        if n:
            print(f"  {s}: {len(n)} trials, {len({r['sig'] for r in n})} outcomes; bowls in {sum(r['feats'].get('bowls', 0) > 0 for r in n)},"
                  f" walls in {sum(r['feats'].get('walls', 0) > 0 for r in n)}, recontact in {sum(r['feats'].get('recontact', 0) > 0 for r in n)},"
                  f" 80+ aloft in {sum(r['feats'].get('max_air', 0) >= 80 for r in n)}, blows taken in {sum(r['feats'].get('taken', 0) > 0 for r in n)}")
    top = rank(recs)
    pogo = [r for r in recs if r["scen"] == "air" and r["feats"].get("max_air", 0) >= 100 and any(s[2] == "X" and s[5] > 1 for s in K.parse(r["seq"]))]
    print(f"\npogo control: {len(pogo)} air trials with 100+ frames aloft and X mashed")
    for r in sorted(pogo, key=lambda r: -r["feats"]["max_air"])[:5]:
        print(f"   {r['id']} aloft {r['feats']['max_air']} of {r['feats']['frames']}, relays {r['feats']['relays']}: {r['seq']}")
    chosen = []
    for fam in ("aerial relay", "surface exchange", "counter-trajectory", "arrest and release", "time composition", "cadence change"):
        rs = [r for r in top if fam in r["fam"]]
        print(f"\n== {fam}: {len(rs)} outcomes")
        for r in rs[:a.per]:
            f = r["feats"]
            print(f"  {r['id']:12s} rank {r['rank']:6.1f} nov {r['nov']:5.1f} seen {r['freq']:3d}x | {r['sig']} | air {f.get('max_air')} relays {f.get('relays')}"
                  f" bowls {f.get('bowls')} walls {f.get('walls')} recon {f.get('recontact')} jug {f.get('juggles')} chain {f.get('chain')}:{f.get('chain_kinds')}"
                  f" carry {f.get('carry_changes')} slowmove {f.get('slow_reposition', 0):.1f} taken {f.get('taken')}")
            print(f"      {r['seq']}")
            if r not in chosen:
                chosen.append(r)
    if a.write:
        out = [dict(name=r["id"], scen=r["scen"], seq=r["seq"], keys=keys_of(r["feats"]), fam=r["fam"], sig=r["sig"]) for r in chosen
               if keys_of(r["feats"])]
        Path(a.write).write_text(json.dumps(out, indent=1))
        print(f"\n{len(out)} candidates written to {a.write}")


if __name__ == "__main__":
    main()
