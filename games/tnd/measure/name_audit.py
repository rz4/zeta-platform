"""THE NAME AUDIT (docs/research/ZETA-N-INSPECTION.md). gen_tnd.py is one flat namespace: a name given a cell twice, outside an
if's two arms, means code after the second means the second -- the bug behind YGS (the gun's hold writing the elite's
seen) and YBR (the bowling in the yard's bearing scratch). Every such name, with its lines; read each pair: most are
an if's arms nested deeper than this sees, sequential reuse, or a constant overridden on purpose.
    python3 games/tnd/measure/name_audit.py [games/tnd/gen_tnd.py]"""
import ast, collections, sys
from pathlib import Path

CELL = {"var", "data", "_above", "_kept", "tail_top", "cram", "GeneratorExp", "int"}


def audit(path):
    tree = ast.parse(Path(path).read_text())
    seen = collections.defaultdict(list)

    def kind(v):
        if isinstance(v, ast.Call):
            f = v.func
            return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
        return type(v).__name__

    def walk(body, ctx):
        for st in body:
            if isinstance(st, ast.Assign):
                for t in st.targets:
                    if isinstance(t, ast.Name):
                        seen[t.id].append((st.lineno, kind(st.value), ctx))
                    elif isinstance(t, ast.Tuple):
                        vals = st.value.elts if isinstance(st.value, ast.Tuple) and len(st.value.elts) == len(t.elts) \
                            else [st.value] * len(t.elts)
                        for nm, v in zip(t.elts, vals):
                            if isinstance(nm, ast.Name):
                                seen[nm.id].append((st.lineno, kind(v), ctx))
            if isinstance(st, ast.If):
                walk(st.body, ctx + (f"if@{st.lineno}",))
                walk(st.orelse, ctx + (f"else@{st.lineno}",))
            elif isinstance(st, (ast.For, ast.While, ast.With, ast.Try)):
                for f in ("body", "orelse", "finalbody"):
                    walk(getattr(st, f, []) or [], ctx)

    def exclusive(c1, c2):
        for a, b in zip(c1, c2):
            if a != b:
                return a.split("@")[1] == b.split("@")[1]
        return False

    walk(tree.body, ())
    out = []
    for n, a in seen.items():
        cl = [x for x in a if x[1] in CELL]
        if len(cl) >= 2 and n.isupper() and any(not exclusive(x[2], y[2]) for i, x in enumerate(cl) for y in cl[i + 1:]):
            out.append((cl[0][0], n, [(x[0], x[1]) for x in cl]))
    return sorted(out)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[1] / "gen_tnd.py")
    rows = audit(path)
    for _, n, cl in rows:
        print(f"{n:14s} {cl[:5]}")
    print(f"{len(rows)} names given a cell twice outside an if's two arms")
