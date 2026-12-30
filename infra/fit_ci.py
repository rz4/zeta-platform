# THE FIT, AS A GATE. Runs inside ghcr.io/rz4/zeta-quartus: assemble
# the cart, regenerate silicon/gen from spec.py, compile the Pocket
# template, then hold the result to the discipline the discovery tree
# paid for: QUOTE ALL FOUR CORNERS (the 24-page lesson: a core that
# works warm and glitches cold reads as random corruption), and print
# the resource ledger. Exit nonzero on any negative setup/hold slack,
# a hold slack under THIN (0.05 ns: the chip, not the model, decides),
# a failed flow, or a bitstream that did not move (a report that did
# not run is ALIEN.md's oldest bug).
#
# Usage: python3 infra/fit_ci.py [cart.zol]      (default carts/examples/tear.zol)

import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from zeta import cabinet, deploy, silicon  # noqa: E402

cart_path = sys.argv[1] if len(sys.argv) > 1 else "carts/examples/tear.zol"
cart = cabinet.load_cart(str(ROOT / cart_path))

# the inputs Quartus reads: the baked fallback cart and the law's numbers
gen = ROOT / "pocket/gen"
gen.mkdir(parents=True, exist_ok=True)
deploy.write_cart_hex(cart, gen)
sil_gen = ROOT / "silicon/gen"
sil_gen.mkdir(exist_ok=True)
(sil_gen / "params.vh").write_text(silicon.gen_params())
(sil_gen / "sinq_init.vh").write_text(silicon.gen_sinq())

template = ROOT / "pocket/template"
# A SEED TO TRY (ZETA_FIT_SEED). The frame memory's pin path meets or
# misses by a tenth of a nanosecond with the placement (FRONTIER 19:
# seeds 3 and 19 met every corner, 7 and 11 did not). A fit dispatched
# with a seed rewrites the one line for this run only; the seed that is
# KEPT is still a commit to ap_core.qsf, with its reason.
import os  # noqa: E402

# EXPERIMENT SWITCHES (silicon/switches.txt, as zeta/silicon.py reads it): the same macros, to every file of the project
_sw = ROOT / "silicon/switches.txt"
_macros = [l.split("#")[0].strip() for l in _sw.read_text().splitlines() if l.split("#")[0].strip()] if _sw.exists() else []
if _macros:
    _q = template / "ap_core.qsf"
    _q.write_text(_q.read_text().rstrip("\n") + "\n" + "".join(
        f'set_global_assignment -name VERILOG_MACRO "{m if "=" in m else m + "=1"}"\n' for m in _macros))
    print("switches:", " ".join(_macros))
seed = os.environ.get("ZETA_FIT_SEED", "").strip()
if seed:
    qsf = template / "ap_core.qsf"
    text, n = re.subn(r"(set_global_assignment -name SEED )\d+",
                      lambda m: m.group(1) + str(int(seed)), qsf.read_text())
    if n != 1:
        sys.exit(f"FIT FAIL: expected one SEED line in ap_core.qsf, found {n}")
    qsf.write_text(text)
    print(f"seed {int(seed)} (ZETA_FIT_SEED), in place of the file's")
rbf = template / "output_files/ap_core.rbf"
started = time.time()
r = subprocess.run(["quartus_sh", "--flow", "compile", "ap_core"],
                   cwd=template, capture_output=True, text=True)
tail = (r.stdout + r.stderr)[-3000:]


def testimony():
    """WHAT RAN OUT, AND WHERE IT WENT. A flow that dies in the fitter
    says "can't fit design in device" and nothing else in its last 3,000
    characters; the reports say which resource, and synthesis has already
    counted every module and named every memory it did or did not infer.
    Print those, because a failed fit's reports are otherwise an artifact
    somebody has to be able to download."""
    out = template / "output_files"
    for name in ("ap_core.map.summary", "ap_core.fit.summary"):
        f = out / name
        if f.exists():
            print(f"---- {name} ----")
            print(f.read_text(errors="replace").strip())

    def section(report, title, keep=lambda l: True):
        f = out / report
        if not f.exists():
            return
        lines = f.read_text(errors="replace").splitlines()
        hits = [i for i, l in enumerate(lines) if l.startswith(";") and title in l]
        if not hits:
            return
        print(f"---- {report}: {title} ----")
        n = 0
        for l in lines[hits[-1]:]:
            if l.strip() == "" and n > 3:      # the table has ended
                break
            if n < 4 or keep(l):               # its heading, then what is ours
                print(l[:230])
            n += 1

    ours = lambda l: any(k in l for k in ("u_gpu", "u_seq", "u_top", "u_mesh",
                                          "zsnd", "zvm", "zimem", "u_core",
                                          "Compilation Hierarchy"))
    section("ap_core.map.rpt", "Analysis & Synthesis RAM Summary")
    section("ap_core.map.rpt", "Analysis & Synthesis Resource Utilization by Entity",
            keep=ours)
    section("ap_core.fit.rpt", "Fitter Resource Usage Summary")
    for rep in ("ap_core.fit.rpt", "ap_core.map.rpt"):
        f = out / rep
        if f.exists():
            errs = [l[:300] for l in f.read_text(errors="replace").splitlines()
                    if l.startswith("Error") or "requires" in l.lower()
                    and "but" in l.lower()]
            if errs:
                print(f"---- {rep}: errors ----")
                print("\n".join(errs[:40]))


if r.returncode != 0:
    print(tail)
    testimony()
    sys.exit(f"FIT FAIL: quartus_sh exited {r.returncode}")
if not rbf.exists() or rbf.stat().st_mtime < started:
    print(tail)
    sys.exit("FIT FAIL: the flow 'passed' but the bitstream did not move")

# THE FABRIC'S PLACES (2026-12-30): where the fitter put every cell, for the map of the chip (x, y) by owner. Back-annotation
# writes a location for every node into the project's settings; they are copied out to output_files/ap_core.places.txt and the
# settings file is put back as it was. Never fails the fit: a map is not a gate.
try:
    qsf = template / "ap_core.qsf"
    keep = qsf.read_text()
    got = ""
    for kind in ("lc", "lab"):
        b_ = subprocess.run(["quartus_cdb", "ap_core", f"--back_annotate={kind}"], cwd=template, capture_output=True, text=True)
        places = [l for l in qsf.read_text().splitlines() if l.startswith("set_location_assignment") and "_X" in l and l not in keep]
        if b_.returncode == 0 and len(places) > 1000:
            (template / "output_files/ap_core.places.txt").write_text("\n".join(places) + "\n")
            got = f"{len(places)} places ({kind})"
            break
        got = f"quartus_cdb --back_annotate={kind} gave {len(places)} places, exit {b_.returncode}: {(b_.stdout + b_.stderr).strip()[-300:]}"
    qsf.write_text(keep)
    print("---- the fabric's places:", got)
except Exception as e_:                                  # (a map is not a gate)
    print("---- the fabric's places: not written --", e_)

# the ledger
fitsum = (template / "output_files/ap_core.fit.summary").read_text()


def blocks_ledger():
    """WHERE THE BLOCK RAM IS. The fitter's own table of every memory it
    placed: its name, its shape, and how many M10K it took. Printed on a
    PASS as well, because the chip's last free block is spent and the
    next thing that wants one has to know what to ask to move over."""
    f = template / "output_files/ap_core.fit.rpt"
    if not f.exists():
        return
    lines = f.read_text(errors="replace").splitlines()
    hits = [i for i, l in enumerate(lines)
            if l.startswith(";") and "Fitter RAM Summary" in l]
    if not hits:
        return
    head = None
    rows = []
    for l in lines[hits[-1] + 1:]:
        if l.strip() == "" and rows:
            break
        if not l.startswith(";"):
            continue
        cells = [c.strip() for c in l.strip(";").split(";")]
        if head is None:
            if "Name" in cells[0]:
                head = cells
            continue
        rows.append(cells)
    if not head:
        return
    col = {n: i for i, n in enumerate(head)}
    need = ["Name", "Type", "Port A Depth", "Port A Width", "M10K blocks", "MLAB cells"]
    if any(n not in col for n in need[:5]):
        print("(fit.rpt's RAM summary has columns this gate does not know: "
              + ", ".join(head[:12]) + ")")
        return
    out = []
    for r in rows:
        name = r[col["Name"]].split("zeta_top:u_top|")[-1].split("|altsyncram")[0]
        name = name.split("|altdpram")[0].split(":auto_generated")[0][-46:]
        try:
            blk = int(r[col["M10K blocks"]])
        except ValueError:
            blk = 0
        out.append((blk, name, r[col["Port A Depth"]], r[col["Port A Width"]],
                    r[col["Type"]]))
    print("\n---- block RAM, by memory (M10K blocks, name, depth x width) ----")
    for blk, name, d, w, t in sorted(out, reverse=True):
        if blk:
            print(f"{blk:4d}  {name:<46} {d:>6} x {w:<4} {t}")
    print(f"{sum(b for b, *_ in out):4d}  in all")


def logic_ledger():
    """...and where the logic is: the fitter's count by module."""
    f = template / "output_files/ap_core.fit.rpt"
    if not f.exists():
        return
    lines = f.read_text(errors="replace").splitlines()
    hits = [i for i, l in enumerate(lines)
            if l.startswith(";") and "Fitter Resource Utilization by Entity" in l]
    if not hits:
        return
    print("\n---- logic, by module (ALMs needed, registers, M10Ks, DSP) ----")
    head = None
    for l in lines[hits[-1] + 1:]:
        if l.strip() == "" and head:
            break
        if not l.startswith(";"):
            continue
        cells = [c.strip() for c in l.strip(";").split(";")]
        if head is None:
            if "Compilation Hierarchy Node" in cells[0]:
                head = {n: i for i, n in enumerate(cells)}
            continue
        node = cells[0]
        depth = len(l.split(";")[1]) - len(l.split(";")[1].lstrip())
        if depth > 16 or "|" not in node:
            continue
        if any(k in node for k in ("altsyncram", "altdpram", "lpm_", "dpram",
                                   "auto_generated", "mult", "scfifo")):
            continue
        g = lambda n: cells[head[n]] if n in head else "?"
        print(f"{node:<34} {g('ALMs needed [=A-B+C]'):>16} "
              f"{g('Dedicated Logic Registers'):>14} {g('M10Ks'):>6} {g('DSP Blocks'):>4}")
for key in ("Logic utilization", "Total block memory bits",
            "Total RAM Blocks", "Total DSP Blocks", "Total PLLs"):
    for line in fitsum.splitlines():
        if key in line:
            print(line.strip())
for ledger in (blocks_ledger, logic_ledger):
    try:
        ledger()
    except Exception as e:          # a ledger that cannot be read is said so,
        print(f"({ledger.__name__} could not read the report: {e})")   # not fatal

# ALL FOUR CORNERS. ap_core.sta.rpt carries one summary per timing
# model; every worst-case setup/hold slack in every model must be met.
sta = (template / "output_files/ap_core.sta.rpt").read_text(errors="replace")
corners = re.findall(
    r";\s*(Slow|Fast) (\S+) (-?\d+C) Model (Setup|Hold)(?: '[^']*')? Summary"
    r".*?; (\S+)\s+; (-?[\d.]+)\s+;", sta, re.S)
if not corners:
    sys.exit("FIT FAIL: no corner summaries found in ap_core.sta.rpt -- "
             "the parse is broken, which is not the same as passing")
worst: dict[tuple, float] = {}
for model_speed, mv, temp, kind, _clk, slack in corners:
    k = (model_speed, mv, temp, kind)
    worst[k] = min(worst.get(k, 9e9), float(slack))
fail = False
print(f"\n{'corner':<28} {'type':<6} slack")
for (speed, mv, temp, kind), s in sorted(worst.items()):
    flag = "" if s >= 0 else "   <-- VIOLATED"
    if s < 0:
        fail = True
    print(f"{speed} {mv} {temp:<16} {kind:<6} {s:+.3f}{flag}")
if fail:
    # NAME THE CULPRIT before failing: the worst paths at every corner
    print("\n---- the failing fit's testimony (infra/worst_paths.tcl) ----")
    w = subprocess.run(["quartus_sta", "-t", "../../infra/worst_paths.tcl"],
                       cwd=template, capture_output=True, text=True)
    # keep the PATH lines -- the first version of this filter kept only
    # the slacks and threw the node names away, which is a testimony
    # that says how badly something failed but not what
    keep = [l for l in (w.stdout + w.stderr).splitlines()
            if l.startswith("========") or "Path #" in l
            or "From Node" in l or "To Node" in l
            or "Slack" in l or "Error" in l]
    # EVERY CORNER GETS ITS SAY. This printed the first 120 lines, and the
    # first corner's 400 setup paths are 1,200: a fit that failed at the
    # cold corner printed the warm one's passing paths and nothing else
    # (CI run 46230202290, -0.039 at Slow 0C, culprit unnamed). Eight
    # paths a section now, whichever corner it is.
    n_sec = 0
    for l in keep:
        if l.startswith("========"):
            n_sec = 0
            print(l)
        elif n_sec < 24:
            n_sec += 1
            print(l)
    # THE FAMILIES. A failing clock fails in groups of paths that share a
    # cause, and 400 path lines hide them: tally the VIOLATED setup paths
    # by (from, to) with the bit indices and the hierarchy stripped.
    fam: dict[tuple, list] = {}
    cur = None
    for l in keep:
        # (-detail summary prints "Slack : x"; a hold section's slacks are
        # positive when setup is what failed, and are skipped by the sign)
        m = (re.search(r"Setup slack is (-?[\d.]+)", l)
             or re.search(r"Slack\s*:\s*(-?[\d.]+)", l))
        if m:
            cur = [float(m.group(1)), None, None]
        elif cur and "From Node" in l:
            cur[1] = l.split(":", 2)[-1].strip()
        elif cur and "To Node" in l:
            cur[2] = l.split(":", 2)[-1].strip()
            if cur[0] < 0:
                key = tuple(re.sub(r"\[\d+\]|_OTERM\d+|~\S+", "", n.split("u_top|")[-1])
                            for n in cur[1:])
                fam.setdefault(key, []).append(cur[0])
            cur = None
    if fam:
        print("\n---- violated setup paths by family (all corners) ----")
        for (a, b), v in sorted(fam.items(), key=lambda kv: min(kv[1])):
            print(f"{min(v):+.3f}  x{len(v):<4} {a}  ->  {b}")
    sys.exit("FIT FAIL: a timing corner is violated. A fit quoted at one "
             "corner is not a fit.")

# A THIN MARGIN NAMES ITS PATH TOO. A fit that passes hold by picoseconds is a fit the next seed may fail,
# and the testimony above ran only on failure: build 127's DSP batch passed at +0.009 ns (Fast 0C, CI run
# 50404323052) with nothing to say which path. Under THIN ns of hold, the worst hold paths are printed.
THIN = 0.05
thin = [(k, s) for k, s in worst.items() if k[3] == "Hold" and s < THIN]
if thin:
    print(f"\n---- thin hold margin (< {THIN} ns): the worst hold paths (infra/worst_paths.tcl) ----")
    w = subprocess.run(["quartus_sta", "-t", "../../infra/worst_paths.tcl"],
                       cwd=template, capture_output=True, text=True)
    sec, n_sec = None, 0
    for l in (w.stdout + w.stderr).splitlines():
        if l.startswith("========"):
            sec, n_sec = ("HOLD" in l), 0
            if sec:
                print(l)
        elif sec and n_sec < 24 and ("Slack" in l or "From Node" in l or "To Node" in l or "Path #" in l):
            n_sec += 1
            print(l)
    # ...AND A THIN MARGIN IS NOT A FIT (2026-12-19). The +0.009 ns core went on his card; a 108-minute session
    # left the law mid-fight at frame ~102,000 (the RTL, simulated from the law's own state, did not) and froze on
    # the map at minute 108. A margin the model calls met is not one the chip keeps. Try another seed.
    k, s = min(thin, key=lambda ks: ks[1])
    sys.exit(f"FIT FAIL: hold {s:+.3f} ns at {k[0]} {k[1]} {k[2]} is under {THIN} ns -- met on paper, thin on "
             f"the chip. Another seed (fit.yml's seed input).")

# Write the deploy stamp exactly as deploy.run would, so a packaging
# pass after this does not pay a second identical compile. Honest to
# write only here: the compile above was verified by exit code, flow,
# AND a bitstream that moved.
import hashlib  # noqa: E402

from zeta import spec  # noqa: E402

SIL = ROOT / "silicon"
srcs = [SIL / f for f in ("zvm.v", "zimem.v", "zgpu.v", "zseq.v", "zmesh.v", "zsnd.v", "zfar.v",
                          "zeta_top.v")]
srcs += [ROOT / "pocket/zeta_glass.v", ROOT / "pocket/zeta_tape.v",
         ROOT / "silicon/gen/params.vh",
         template / "core/core_top.v", template / "ap_core.qsf"]
h = hashlib.sha256()
for p in sorted(srcs):
    h.update(p.read_bytes() if p.exists() else b"")
rbf.with_suffix(".srchash").write_text(f"{h.hexdigest()} "
                                       f"{spec.LOADER_BUILD}\n")

print(f"\nFIT PASS: {rbf.name} written, every corner met, "
      f"{time.time() - started:.0f}s")
