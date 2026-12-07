"""Take each clip tool's baking program (the text it hands to a child Python) WITHOUT running it: the tool is run with
subprocess.run replaced by a catch, so nothing is baked and none of the tool's own outputs are touched."""
import sys, runpy, subprocess, json, pathlib
ROOT, ARCHIVE, OUTD = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
class Caught(Exception): pass
def catch(cmd, *a, **k):
    raise Caught(cmd)
real = subprocess.run
got = {}
for name in ("extract", "acro", "react", "gunbody", "moves", "falls", "strafebody", "runlean", "kicks"):
    tool = ROOT / "games" / "tnd" / "tools" / f"tnd_{name}.py"
    subprocess.run = catch; argv = sys.argv; sys.argv = [str(tool), ARCHIVE]
    try: runpy.run_path(str(tool), run_name="__main__")
    except Caught as e:
        cmd = e.args[0]; i = cmd.index("-c"); (OUTD / f"{name}.py").write_text(cmd[i + 1]); got[name] = [str(x) for x in cmd[i + 2:]]
    except SystemExit as e: got[name] = "EXIT " + str(e)[:200]
    finally: subprocess.run = real; sys.argv = argv
(OUTD / "args.json").write_text(json.dumps(got, indent=1)); print(json.dumps(got, indent=1))
