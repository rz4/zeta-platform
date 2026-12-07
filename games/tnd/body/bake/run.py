"""Run the captured bake programs: 'old' as they are (the check: they must give back the game's own clips), or 'new'
with the designed body and the corrected poses put in the pose generator's place first."""
import sys, json, subprocess, pathlib, os, time
mode, CH, OUTD, ARCHIVE = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), sys.argv[4]
only = sys.argv[5].split(",") if len(sys.argv) > 5 else None
OUTD.mkdir(parents=True, exist_ok=True)
args = json.loads((CH / "args.json").read_text())
PRE = ""
if mode == "new":
    PRE = "import sys\nsys.path.insert(0, %r)\nimport newbody\nnewbody.install(%r)\n" % (os.environ["KIT"], os.environ["TIER"])
env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
for name in ("extract", "acro", "react", "gunbody", "moves", "falls", "strafebody", "runlean", "kicks"):
    if only and name not in only: continue
    a = [str(OUTD / pathlib.Path(x).name) for x in args[name]]
    t0 = time.time()
    r = subprocess.run([sys.executable, "-c", PRE + (CH / f"{name}.py").read_text()] + a, cwd=ARCHIVE, env=env, capture_output=True, text=True)
    print("%-10s %s in %.0f s%s" % (name, "ok" if r.returncode == 0 else "FAILED", time.time() - t0, "" if r.returncode == 0 else "\n" + r.stderr[-1800:]), flush=True)
