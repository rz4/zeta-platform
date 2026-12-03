import runpy, sys, json
out = sys.argv[1]
sys.argv = ["gen_tnd.py"]
g = runpy.run_path("games/tnd/gen_tnd.py", run_name="__main__")
cart = g["cart"]
rows = [(int(s), len(r.words()), s.name, [int(w) & 0xFFFFFFFF for w in r.words()][:4]) for s, r in cart._data]
json.dump(rows, open(out, "w"))
print("rows", len(rows))
