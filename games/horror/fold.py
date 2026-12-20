"""fold.py -- the house's plan folded into floors by a Hilbert curve.

The player, 2026-12-20: "i was thinking we could use some of the hilbert curve tranform to make the map 3D from the 2d
layout" -- and, asked which, "1 but a size that maps NxN to MxMxM", then 8 x 8 -> 4 x 4 x 4.

    plan cell (x, y)  --2D Hilbert-->  i in 0..63  --3D Hilbert, inverse-->  (x, z, floor) in 4 x 4 x 4

A Hilbert curve's consecutive cells are neighbours, in two dimensions and in three; so cells i and i + 1 are next to
each other on the plan AND in the house. The generator's tree is a tree over the plan's neighbours; an edge of it
SURVIVES the fold when its two cells are still neighbours in the house (same floor: a door; one floor apart: a stair).
An edge that does not survive is cut; the house is joined again by the curve's own steps (i, i + 1), first-come, so
the result is a spanning tree of the 64 cells (every lock still needed -- there is no way round a gate in a tree).

THE CURVES ARE CHECKED BEFORE THEY ARE TRUSTED (as bench/curves.py does): both are permutations and every step of
both is one cell (check()). Everything here is MINE except the fold itself, which is his.
"""
from __future__ import annotations

N2, M3 = 8, 4                    # 8 x 8 = 4 x 4 x 4 = 64


def h2_d2xy(n: int, d: int) -> tuple[int, int]:
    """the canonical 2D Hilbert: the d-th cell of an n x n curve"""
    x = y = 0
    s, t = 1, d
    while s < n:
        rx = 1 & (t // 2)
        ry = 1 & (t ^ rx)
        if ry == 0:
            if rx == 1:
                x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        x += s * rx
        y += s * ry
        t //= 4
        s *= 2
    return x, y


def h3_d2xyz(bits: int, d: int) -> tuple[int, int, int]:
    """the d-th cell of a 3D Hilbert curve on a (2^bits)^3 cube: Skilling's TransposetoAxes (2004)"""
    n = 3
    X = [0, 0, 0]
    for b in range(bits):                       # the index's bits, dealt to the axes (the 'transpose')
        for k in range(n):
            bit = (d >> ((bits - 1 - b) * n + (n - 1 - k))) & 1
            X[k] |= bit << (bits - 1 - b)
    N = 2 << (bits - 1)
    t = X[n - 1] >> 1                            # Gray decode
    for k in range(n - 1, 0, -1):
        X[k] ^= X[k - 1]
    X[0] ^= t
    Q = 2                                        # undo the excess work
    while Q != N:
        P = Q - 1
        for k in range(n - 1, -1, -1):
            if X[k] & Q:
                X[0] ^= P
            else:
                t = (X[0] ^ X[k]) & P
                X[0] ^= t
                X[k] ^= t
        Q <<= 1
    return X[0], X[1], X[2]


def check():
    p2 = [h2_d2xy(N2, i) for i in range(N2 * N2)]
    p3 = [h3_d2xyz(2, i) for i in range(M3 ** 3)]
    assert len(set(p2)) == N2 * N2 and all(0 <= c < N2 for p in p2 for c in p), "the 2D curve is not a permutation"
    assert len(set(p3)) == M3 ** 3 and all(0 <= c < M3 for p in p3 for c in p), "the 3D curve is not a permutation"
    step = lambda a, b: sum(abs(u - v) for u, v in zip(a, b)) == 1
    assert all(step(p2[i], p2[i + 1]) for i in range(len(p2) - 1)), "the 2D curve jumps"
    assert all(step(p3[i], p3[i + 1]) for i in range(len(p3) - 1)), "the 3D curve jumps"
    return p2, p3


def fold(adj, size=N2):
    """the plan's tree (adj over node n = x + y * size) folded: for each node its house cell (x, z, floor), and the
    house's tree as edges (n, m, how): how is "n" "s" "e" "w" (a door on n's wall), "up" or "down" (a stair).
    Also the counts: kept (plan edges that survived), cut, joined (curve steps added)"""
    assert size == N2
    p2, p3 = check()
    idx = {p: i for i, p in enumerate(p2)}                       # plan (x, y) -> curve index
    cell = [p3[idx[(n % size, n // size)]] for n in range(size * size)]   # node -> (x, z, floor) (axis 2 is up)
    at = {c: n for n, c in enumerate(cell)}
    parent = list(range(size * size))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def how(n, m):
        (x, z, f), (x2, z2, f2) = cell[n], cell[m]
        return {(0, 1, 0): "n", (0, -1, 0): "s", (1, 0, 0): "e", (-1, 0, 0): "w", (0, 0, 1): "up",
                (0, 0, -1): "down"}.get((x2 - x, z2 - z, f2 - f))

    edges, kept, cut, joined = [], 0, 0, 0
    for n in range(size * size):
        for m in adj[n]:
            if m < n:
                continue
            if how(n, m) and find(n) != find(m):
                parent[find(n)] = find(m)
                edges.append((n, m))
                kept += 1
            else:
                cut += 1
    for i in range(len(p2) - 1):                                 # the curve rejoins what the fold cut
        n, m = at[p3[i]], at[p3[i + 1]]
        if find(n) != find(m):
            parent[find(n)] = find(m)
            edges.append((n, m))
            joined += 1
    assert len(edges) == size * size - 1
    return cell, [(n, m, how(n, m)) for n, m in edges], dict(kept=kept, cut=cut, joined=joined)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tnd"))
    import city
    check()
    C = city.generate(N2, int(sys.argv[1]) if len(sys.argv) > 1 else 3)
    cell, edges, st = fold(C.adj)
    print("curves checked: both permutations, every step one cell")
    print(f"plan tree edges kept {st['kept']}, cut {st['cut']}, curve steps joined {st['joined']}; "
          f"stairs {sum(1 for e in edges if e[2] in ('up', 'down'))}")
    for f in range(M3):
        print(f"floor {f}:")
        for z in range(M3 - 1, -1, -1):
            print("   " + " ".join(f"{next(n for n, c in enumerate(cell) if c == (x, z, f)):2d}" for x in range(M3)))
