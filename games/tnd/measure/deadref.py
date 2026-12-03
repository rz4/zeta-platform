"""DMEM resources no program of the palace names: no immediate of the three pages, no word of another table,
falls inside them. (A pointer; the proof for each is the code's.)"""
import runpy, sys, re, json, bisect
import numpy as np
out = sys.argv[1]; seen_files = sys.argv[2:]
sys.argv = ["gen_tnd.py"]
g = runpy.run_path("games/tnd/gen_tnd.py", run_name="__main__")
cart = g["cart"]
toks = set()
for prog in (g["p_main"], g["q"], g["pz"]):
    for ln in prog._paged_body:
        for t in re.findall(r"-?\d+", ln.split(";")[0]):
            toks.add(int(t))
rows = [(int(s), len(r.words()), s.name, r) for s, r in cart._data if int(s) < 11700]
tabw = {}
for a, n, nm, r in rows:
    for w in r.words():
        w = int(w) & 0xFFFFFFFF
        if 0 < w < 16384: tabw.setdefault(w, set()).add(nm)
boots = getattr(cart, "_boot", [])
st = sorted(toks)
dead = []
for a, n, nm, r in rows:
    i = bisect.bisect_left(st, a)
    code = i < len(st) and st[i] < a + n
    tab = any(w in tabw and (tabw[w] - {nm}) for w in range(a, a + n))
    if not code and not tab:
        dead.append((n, a, nm))
dead.sort(reverse=True)
print("no program names:", len(dead), "resources,", sum(d[0] for d in dead), "words")
json.dump(dead, open(out, "w"))
for d in dead[:80]: print(d)
