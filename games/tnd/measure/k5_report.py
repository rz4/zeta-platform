"""k5_report.py -- the K5 host report's TABLES from traces (signature.py's ledger + k5_kinetic.py's usage), as markdown.

    PYTHONPATH=$PWD python3 games/tnd/measure/k5_report.py OUT.md LABEL=TRACE.npz[:END] ... [--window 60] [--step 30]

LABEL names the run in the tables; :END reads only frames before END (a trace's proof says how far its seals hold:
pass proven_to_frame there for a run that is not proven whole). The tables only: the words that go round them are
written by hand, observed / supposed / said kept apart. One player: every comparison is WITHIN-PLAYER.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k5_kinetic as KK                                       # noqa: E402
import signature as S                                          # noqa: E402

KEYS = ("near_median", "speed_median", "entry_speed_median", "slowed_share", "gap_free_median_within_120",
        "boxer_share", "run_share", "round_share_of_contacts", "wall_and_body_per_blow", "swings_in_reach_landed_share")


def _f(x, nd=3):
    if x is None:
        return "n/m"
    if isinstance(x, float):
        return f"{x:.{nd}g}" if abs(x) < 1000 else f"{x:,.0f}"
    return f"{x:,}" if isinstance(x, int) else str(x)


def sig_at(path, end, window, step):
    t = S.Trace(path)
    R = S.Read(t)
    end = R.F if end is None else min(end, R.F)
    seg = S.segments(R, window, end, step)
    return t, R, {"proof": t.proof, "whole_run": S.ledger_of(R, 0, end), "end": end,
                  "segments": [{"frames": s["frames"], **S.flat(s)} for s in seg if "space" in s]}


def representative(segs, keys=KEYS):
    """the segment nearest the run's own median (robust z over its segments) and the two furthest from it"""
    if len(segs) < 3:
        return []
    M = np.array([[np.nan if s[k] is None else s[k] for k in keys] for s in segs], float)
    med = np.nanmedian(M, 0)
    mad = np.nanmedian(np.abs(M - med), 0)
    mad[~np.isfinite(mad) | (mad == 0)] = 1
    z = np.abs((M - med) / mad)
    d = np.nanmean(z, 1)
    order = np.argsort(d)
    pick = [("typical", order[0])] + [("furthest", i) for i in order[::-1][:2]]
    out = []
    for why, i in pick:
        s = segs[i]
        top = [keys[j] for j in np.argsort(-np.nan_to_num(z[i]))[:3]] if why != "typical" else []
        out.append((why, s, round(float(d[i]), 2), top))
    return out


def main(argv):
    out_md = argv[0]
    window = int(argv[argv.index("--window") + 1]) if "--window" in argv else 60
    step = int(argv[argv.index("--step") + 1]) if "--step" in argv else None
    runs = []
    for a in argv[1:]:
        if "=" not in a:
            continue
        lab, rest = a.split("=", 1)
        path, end = (rest.rsplit(":", 1) + [None])[:2] if rest.count(":") else (rest, None)
        runs.append((lab, path, int(end) if end else None))
    L = []
    sigs, labels, kin = [], [], {}
    L.append("## Provenance\n\n| run | tape | cart sha256 (12) | seals held / on tape | proven to frame | save left matches | read to |")
    L.append("|---|---|---|---|---|---|---|")
    for lab, path, end in runs:
        t, R, s = sig_at(path, end, window, step)
        p = t.proof
        L.append(f"| {lab} | {Path(p.get('tape', '?')).name} | {p.get('cart_sha256', '?')[:12]} | {p.get('seals_held')} / "
                 f"{p.get('seals_on_tape')} | {p.get('proven_to_frame')} | {p.get('save_left_matches')} | {s['end']:,} |")
        sigs.append(s)
        labels.append(lab)
        k = KK.K(path, 30, s["end"])
        ev = k.events()
        kin[lab] = {"usage": KK.summarise(k, ev), "chains": KK.chains(k, ev), "runs": k.runs(), "has": {
            n: k.has(c) for n, c in (("RUNCARRY", "runcarry_d"), ("RECOVER", "recover"), ("DRIVE", "kin_drive_a"),
                                     ("STEPRATE", "step_m"), ("TYRANT", "tyrant_phase"))}}
    # six dimensions, whole run, raw
    table, stats = S.compare(sigs, labels)
    L.append("\n## Six dimensions, whole run (raw; active combat only)\n")
    L.append(table)
    # denominators
    L.append("\n### Denominators\n\n| run | active wall frames | active min | free frames | ticks | direct-contact frames | contacts (all causes) | swings | segments |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for lab, s in zip(labels, sigs):
        w = s["whole_run"]
        L.append(f"| {lab} | {w['domain']['active_wall_frames']:,} | {w['domain']['active_minutes']} | {w['domain']['free_frames']:,} | "
                 f"{w['domain']['ticks']:,} | {w['rhythm']['direct_contact_frames']:,} | {w['contact']['contacts']:,} | "
                 f"{w['power'].get('swings', {}).get('thrown_not_gun', 'n/m')} | {len(s['segments'])} |")
    # rhythm
    L.append("\n## Rhythm (7.2): gaps between direct-contact frames, gaps <= 120 frames\n")
    L.append("| run | n gaps | free: median | free: MAD | tick: median | tick: MAD | wall: median | wall: MAD | pauses 60-180 free | segments: median of medians (free) | segments: MAD range (free) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for lab, s in zip(labels, sigs):
        r = s["whole_run"]["rhythm"]
        g, gt, gw = r.get("gap_free_frames", {}), r.get("gap_tick_frames", {}), r.get("gap_wall_frames", {})
        sm = [x["gap_free_median_within_120"] for x in s["segments"] if x["gap_free_median_within_120"] is not None]
        sd = [x["gap_free_mad_within_120"] for x in s["segments"] if x["gap_free_mad_within_120"] is not None]
        L.append(f"| {lab} | {g.get('n_within_120')} | {g.get('median_within_120')} | {g.get('mad_within_120')} | "
                 f"{gt.get('median_within_120')} | {gt.get('mad_within_120')} | {gw.get('median_within_120')} | {gw.get('mad_within_120')} | "
                 f"{r.get('pauses_60_to_180_free_frames')} | {_f(float(np.median(sm))) if sm else 'n/m'} | "
                 f"{(_f(min(sd)) + '-' + _f(max(sd))) if sd else 'n/m'} |")
    L.append("\nHistogram of free-frame gaps (bins 0-6, 6-10, 10-15, 15-20, 20-30, 30-45, 45-60, 60-120, >120):\n")
    for lab, s in zip(labels, sigs):
        L.append(f"- {lab}: {s['whole_run']['rhythm'].get('gap_free_histogram_6_10_15_20_30_45_60_120_more')}")
    # stance graph
    L.append("\n## Stance graph (edges, a minute, speed leaving -> entering, units/s)\n")
    L.append("| run | tank / run / boxer share | " + " | ".join(["tank>run", "run>tank", "tank>boxer", "boxer>tank", "run>boxer", "boxer>run"]) + " |")
    L.append("|---|---|" + "---|" * 6)
    for lab, s in zip(labels, sigs):
        sg = s["whole_run"]["stance_graph"]
        sh = sg["stance_share_of_active_wall"]
        cells = []
        for e in ("tank>run", "run>tank", "tank>boxer", "boxer>tank", "run>boxer", "boxer>run"):
            x = sg["edges"].get(e)
            cells.append(f"{x['count']} ({x['speed_leaving_mean']}->{x['speed_entering_mean']})" if x else "0")
        L.append(f"| {lab} | {sh['tank']} / {sh['run']} / {sh['boxer']} | " + " | ".join(cells) + " |")
    # move graph
    L.append("\n## Move graph (swing -> next swing within 45 active frames; stance:move cell)\n")
    for lab, s in zip(labels, sigs):
        mg = s["whole_run"].get("move_graph")
        if not mg:
            continue
        tot = sum(mg["edges_top"].values())
        L.append(f"**{lab}**: {mg['swings']:,} swings, {mg['distinct_edges']} distinct edges, edge entropy {mg['edge_entropy_bits']} bits. Top edges: "
                 + "; ".join(f"`{k}` {v}" for k, v in list(mg["edges_top"].items())[:10]))
        L.append("")
    # segments
    L.append(f"## Segments ({window} s of active combat" + (f", a new one every {step} s" if step else "") + ")\n")
    L.append("| run | frames | floor | rank mean | near | speed med | entry speed | slowed | gap free med | MAD | boxer | run | rounds/contacts | wall+body/blow | landed in reach |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for lab, s in zip(labels, sigs):
        for g in s["segments"]:
            L.append(f"| {lab} | {g['frames'][0]:,}-{g['frames'][1]:,} | {_f(g['floor'])} | {_f(g['rank_mean'])} | {_f(g['near_median'])} | "
                     f"{_f(g['speed_median'])} | {_f(g['entry_speed_median'])} | {_f(g['slowed_share'])} | {_f(g['gap_free_median_within_120'])} | "
                     f"{_f(g['gap_free_mad_within_120'])} | {_f(g['boxer_share'])} | {_f(g['run_share'])} | {_f(g['round_share_of_contacts'])} | "
                     f"{_f(g['wall_and_body_per_blow'])} | {_f(g['swings_in_reach_landed_share'])} |")
    # representative
    L.append("\n## Representative sequences (robust distance from the run's own segment median over: " + ", ".join(KEYS) + ")\n")
    for lab, s in zip(labels, sigs):
        for why, g, d, top in representative(s["segments"]):
            L.append(f"- {lab} {why}: frames {g['frames'][0]:,}-{g['frames'][1]:,} (distance {d}" + (f"; most apart on {', '.join(top)}" if top else "") +
                     f"): boxer {_f(g['boxer_share'])}, run {_f(g['run_share'])}, slowed {_f(g['slowed_share'])}, gap {_f(g['gap_free_median_within_120'])}"
                     f" MAD {_f(g['gap_free_mad_within_120'])}, rounds {_f(g['round_share_of_contacts'])}, floor {_f(g['floor'])}, rank {_f(g['rank_mean'])}")
    # effectiveness
    L.append("\n## Effectiveness, kept apart (7.3)\n\n| run | deaths | hp he lost | floor first/last/max | runs (>=10 s alive) | per run: floor max, rank mean, share at rank 6, ended in death |")
    L.append("|---|---|---|---|---|---|")
    for lab, s in zip(labels, sigs):
        e = s["whole_run"]["effectiveness_kept_apart"]
        rr = kin[lab]["runs"]["runs"]
        per = "; ".join(f"{r['floor_first_last_max'][2]}, {r['rank_mean_max'][0]}, {r['rank_share_at_6']}, {'D' if r['ended_in_death'] else '-'}" for r in rr)
        L.append(f"| {lab} | {e['deaths']} | {e['hp_he_lost']} | {e['floor_first_last_most']} | {len(rr)} | {per} |")
    Path(out_md).write_text("\n".join(L) + "\n")
    Path(out_md + ".json").write_text(json.dumps({"stats": stats, "kinetic": kin,
                                                  "whole": {l_: s["whole_run"] for l_, s in zip(labels, sigs)},
                                                  "segments": {l_: s["segments"] for l_, s in zip(labels, sigs)}}, indent=1, default=int))
    print(out_md)


if __name__ == "__main__":
    main(sys.argv[1:])
