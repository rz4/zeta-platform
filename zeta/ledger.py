"""ledger.py -- what the machine's resources hold, and WHEN.

    zeta ledger REPORT_DIR      # a fit's output_files (ap_core.fit.rpt)

A fixed die's limit is the largest total demand at any one moment, not the sum of every part's largest
demand. A memory that holds nothing between frames, and is touched only while the picture is painted,
occupies its blocks only then; while the VM runs those blocks are idle, and could hold something else.
The ledger says, for every memory the fitter placed, which phases of the frame it must exist in
(silicon/ledger.json), and from the fit how many blocks it takes. From the two:

    R   = the blocks the fit spends (every memory, all the time) -- what is paid
    R*  = max over phases of the blocks that must exist in that phase -- what is needed
    R - R*  the capacity a schedule could lend

and per phase, which memories are idle in it: the candidates for a lease. It also says where the logic
and the multipliers are, by module, so a change can be weighed against the room there is.

Phases (a frame, in zeta_top's order):
  vm      the VM runs (and its page faults)
  setup   after the VM halts: request sweeps, DMA, the movers, the mesh loader, texture pages, plates
  geom    geometry and paint, band by band
  tail    after the paint: pick, gaze, perception, audio registers, events
  always  on its own clock or schedule (audio, scanout, card) -- in every phase
  boot    loading the cart, and never again

A memory's `lifetime`:
  persistent  its contents must survive from frame to frame: it exists in every phase
  frame       rebuilt every frame: it exists only in the phases it is used in
  cache       survives, but could be discarded without changing anything the law defines (at a cost
              in refills): it exists in its phases, and is lendable elsewhere at that cost
  boot        used while the cart loads

silicon/ledger.json is the curated half; `check(rtl)` refuses an entry whose memory is not in the RTL,
and `report` refuses a fit whose memories are not all ledgered -- a ledger that misses a memory is a
ledger that says capacity is free when it is not.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "silicon" / "ledger.json"
PHASES = ("vm", "setup", "geom", "tail")    # the frame's exclusive phases, in order ("always" is in all)
DEVICE = {"alm": 18480, "m10k": 308, "dsp": 66}


def load(path: Path = LEDGER) -> list[dict]:
    return json.loads(Path(path).read_text())["memories"]


def _key(fitter_name: str) -> str:
    """'core_top:ic|zeta_glass:u_zeta|zeta_top:u_top|zgpu:u_gpu|altsyncram:cmem_rtl_0|...' -> 'zgpu|cmem'"""
    parts = fitter_name.split("|")
    inst = next(p for p in parts if p.startswith(("altsyncram:", "altdpram:")))
    mem = inst.split(":", 1)[1]
    mem = re.sub(r"_rtl_\d+$", "", mem)
    mem = re.sub(r"\[.*$", "", mem)          # gtab[0][7]__3 -> gtab
    i = parts.index(inst)
    owner = parts[i - 1].split(":")[0] if i > 0 else "top"
    if owner == "mf_datatable":
        owner, mem = "core_bridge_cmd", "idt"
    return f"{owner}|{mem}"


def rams(rpt: str) -> list[dict]:
    """the Fitter RAM Summary: one row per placed memory"""
    i = rpt.index("; Fitter RAM Summary")
    out = []
    for line in rpt[i:].splitlines()[4:]:
        if line.startswith("+"):
            if out:
                break
            continue
        f = [x.strip() for x in line.strip().strip(";").split(";")]
        if len(f) < 20:
            break
        try:
            out.append({"key": _key(f[0]), "kind": f[1], "depth": int(f[4]), "width": int(f[5]),
                        "bits": int(f[12]), "m10k": int(f[18]), "mlab": int(f[19])})
        except (ValueError, StopIteration):
            continue
    return out


def entities(rpt: str) -> dict[str, dict]:
    """ALMs needed, M10Ks and DSP blocks by module (the first instance of each, with its children)"""
    i = rpt.index("; Fitter Resource Utilization by Entity")
    out: dict[str, dict] = {}
    for line in rpt[i:].splitlines()[4:]:
        if line.startswith("+") and out:
            break
        f = [x.strip() for x in line.strip().strip(";").split(";")]
        if len(f) < 16:
            continue
        node = f[0].lstrip("|")
        m = re.match(r"(\w+):", node)
        if not m or m.group(1) in out:
            continue
        try:
            out[m.group(1)] = {"alm": float(f[1].split()[0]), "m10k": int(f[10]), "dsp": int(f[11])}
        except ValueError:
            continue
    return out


def totals(rpt: str) -> dict:
    g = lambda pat: int(re.search(pat, rpt).group(1).replace(",", ""))
    return {"alm": g(r"Logic utilization \(in ALMs\)\s*;\s*([\d,]+)"),
            "m10k": g(r"Total RAM Blocks\s*;\s*([\d,]+)"),
            "dsp": g(r"Total DSP Blocks\s*;\s*([\d,]+)")}


def exists_in(e: dict, p: str) -> bool:
    """must this memory's storage exist during phase p?"""
    if e["lifetime"] == "persistent" or "always" in e["phases"]:
        return True
    if e["lifetime"] == "boot":
        return False
    return p in e["phases"]


def report(out_dir: Path, ledger: list[dict] | None = None) -> str:
    out_dir = Path(out_dir)
    rpt = (out_dir / "ap_core.fit.rpt").read_text(errors="replace")
    ledger = load() if ledger is None else ledger
    by = {e["name"]: e for e in ledger}
    placed = rams(rpt)
    missing = sorted({r["key"] for r in placed} - set(by))
    if missing:
        raise SystemExit("LEDGER REFUSED: placed but not ledgered (silicon/ledger.json): " + ", ".join(missing))
    blocks: dict[str, int] = {}
    for r in placed:
        blocks[r["key"]] = blocks.get(r["key"], 0) + r["m10k"]
    t = totals(rpt)
    lines = [f"fit: {t['alm']:,} / {DEVICE['alm']:,} ALMs, {t['m10k']} / {DEVICE['m10k']} M10K, "
             f"{t['dsp']} / {DEVICE['dsp']} DSP", ""]
    lines.append(f"{'module':<16}{'ALMs':>9}{'M10K':>6}{'DSP':>5}")
    for mod, v in sorted(entities(rpt).items(), key=lambda kv: -kv[1]["alm"]):
        if mod in ("zeta_glass", "core_top", "zeta_top") or v["alm"] < 50:
            continue
        lines.append(f"{mod:<16}{v['alm']:>9,.0f}{v['m10k']:>6}{v['dsp']:>5}")
    paid = sum(blocks.values())
    need = {p: sum(b for k, b in blocks.items() if exists_in(by[k], p)) for p in PHASES}
    lines += ["", "M10K by phase (what must exist):"]
    for p in PHASES:
        lines.append(f"  {p:<6}{need[p]:>5}")
    peak = max(need.values())
    lines.append(f"  paid R = {paid}, needed R* = {peak}: {paid - peak} blocks a schedule could lend")
    if paid != t["m10k"]:
        lines.append(f"  (the RAM summary lists {paid} blocks against {t['m10k']} placed: memories that share "
                     f"blocks are counted once each)")
    for p in PHASES:
        idle = sorted(((blocks[k], k, by[k]) for k in blocks
                       if blocks[k] and not exists_in(by[k], p) and by[k]["domain"] == "core"),
                      reverse=True)
        if not idle:
            continue
        lines += ["", f"idle during {p} (lendable then):"]
        for b, k, e in idle:
            lines.append(f"  {b:>4}  {k:<22} {e['lifetime']:<10} {e['purpose']}")
    caches = [(blocks[k], k, by[k]) for k in blocks if by[k]["lifetime"] == "cache" and blocks[k]]
    if caches:
        lines += ["", "caches (lendable at a refill cost):"]
        for b, k, e in sorted(caches, reverse=True):
            lines.append(f"  {b:>4}  {k:<22} {e.get('refill', '')}")
    return "\n".join(lines)


def check(ledger: list[dict] | None = None, root: Path = ROOT) -> list[str]:
    """entries whose memory is not declared in the RTL, or whose fields are not the ledger's"""
    ledger = load() if ledger is None else ledger
    src = "\n".join(p.read_text(errors="replace")
                    for d in ("silicon", "pocket") for p in (root / d).rglob("*.v"))
    bad = []
    for e in ledger:
        mod, mem = e["name"].split("|")
        if mod != "core_bridge_cmd" and not re.search(rf"reg\s+(signed\s+)?(\[[^\]]+\]\s*)?{mem}\s*\[", src):
            bad.append(f"{e['name']}: no `reg ... {mem} [` in silicon/ or pocket/")
        if e["lifetime"] not in ("persistent", "frame", "cache", "boot"):
            bad.append(f"{e['name']}: lifetime {e['lifetime']!r}")
        if not set(e["phases"]) <= {*PHASES, "always", "boot"}:
            bad.append(f"{e['name']}: phases {e['phases']!r}")
    return bad
