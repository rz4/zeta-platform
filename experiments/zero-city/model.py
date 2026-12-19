"""THE CITY WITNESS, AS A MODEL (Zeta Zero, Phase III-IV on the desktop; docs/research/ZETA-ZERO-CITY.md).

His laws (2026-12-19): the inhabitants are PAWNS; they react to THE PLAYER; the city works when ALL THREE AGREE
(eager, horizon, recombined), bit for bit. This model is A and B -- C is B with its workspace in the lease, which
changes where words live, not what they are, so it is the cart's to prove (A == B here is what C must reproduce).

The city is TND's box city (citybox.generate(64, 666142)): 4,096 nodes, a TREE, so a route is unique and a walk
along it is a function of time. A pawn walking is a record

    (src, dst, t0)          at frame t it stands on node  walk(src, dst, (t - t0) // P)
                            and arrives at dst at t0 + P * dist(src, dst), then sets out again for hop(id, leg)

A pawn within R nodes of the player (tree distance) is AWAKE: it chases him, a node every PC frames along the tree,
until he is more than R_OUT away; then it walks again from where it stands (src = there, t0 = now, a new dst).

  A  EAGER     every pawn every frame: walkers stepped a node every P frames, each checked against the player
  B  HORIZON   a walker is a record and a due frame; only records due now are touched (H9's due wheel). Due is
               the soonest of its arrival and the first frame it COULD be within R of him -- a bound from the two
               top speeds, P and Q, never an estimate: a pawn the bound skips cannot have woken.

Agreement: every frame, the awake set (who, where) of A and B must be equal; every CHECK frames, B materializes
every pawn from its record and the city must equal A's, pawn for pawn. Work: records touched a frame (the worst
frame counts) and tree-distance evaluations.

    python3 experiments/zero-city/model.py [--frames N] [--pops 64,256,...] [--scenarios idle,walk,...]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "games" / "tnd"))
import citybox  # noqa: E402

P, Q, PC = 48, 12, 16            # frames a node: a pawn walking, the player at top speed, a pawn chasing
R, R_OUT = 2, 6                   # wakes within R nodes of him; sleeps again past R_OUT
CAP = 256                         # his law (2026-12-19): at most 256 awake; the next WAITS WHERE IT STANDS, and wakes
                                  # the first frame a place frees, nearest first, then by identity (past R_OUT it
                                  # walks on, as the awake do)
MUTATE = 1                        # --mutate: the bound made 3x too generous (the check must catch it)
CHECK = 600                       # whole-city agreement every CHECK frames
LOG = 13                          # binary lifting levels (depth < 8192)


class Tree:
    def __init__(self, C):
        n = C.size * C.size
        self.n = n
        par = np.full(n, -1, np.int64)
        depth = np.zeros(n, np.int64)
        root = 0
        seen = np.zeros(n, bool); seen[root] = True
        order = [root]
        for u in order:
            for v in C.adj[u]:
                if not seen[v]:
                    seen[v] = True; par[v] = u; depth[v] = depth[u] + 1; order.append(v)
        assert seen.all(), "the city is one tree"
        par[root] = root
        up = np.zeros((LOG, n), np.int64); up[0] = par
        for k in range(1, LOG):
            up[k] = up[k - 1][up[k - 1]]
        self.up, self.depth, self.adj = up, depth, C.adj

    def anc(self, a, k):
        """the k-th ancestor of a (arrays)"""
        a = a.copy(); k = k.copy()
        for j in range(LOG):
            m = (k >> j) & 1 == 1
            a[m] = self.up[j][a[m]]
        return a

    def lca(self, a, b):
        da, db = self.depth[a], self.depth[b]
        sw = da < db
        a, b = np.where(sw, b, a), np.where(sw, a, b)
        a = self.anc(a, np.abs(da - db))
        for j in range(LOG - 1, -1, -1):
            ua, ub = self.up[j][a], self.up[j][b]
            m = ua != ub
            a = np.where(m, ua, a); b = np.where(m, ub, b)
        return np.where(a == b, a, self.up[0][a])

    def dist(self, a, b):
        c = self.lca(a, b)
        return self.depth[a] + self.depth[b] - 2 * self.depth[c]

    def walk(self, a, b, k):
        """the node k steps from a along the route to b (k clipped to the route)"""
        c = self.lca(a, b)
        up_len = self.depth[a] - self.depth[c]
        L = up_len + self.depth[b] - self.depth[c]
        k = np.minimum(k, L)
        first = k <= up_len
        return np.where(first, self.anc(a, np.where(first, k, 0)), self.anc(b, np.where(first, 0, L - k)))

    def toward(self, a, b):
        """one step from a toward b (a where a == b)"""
        return self.walk(a, b, np.ones_like(a))


class Maze:
    """TND's maze at any size (citybox's first steps: the snake and size**3 backbites), cached; adjacency only"""
    def __init__(self, size, seed=666142):
        import random
        cache = Path.home() / f"Workspace/limit/swarm/zero-city/maze{size}.npy"
        if cache.is_file():
            path = np.load(cache).tolist()
        else:
            rng = random.Random(seed)
            path, o = citybox.city_mod.snake_path(size)
            for _ in range(size ** 3):
                o = citybox.city_mod.mutate_path(path, o, rng)
            cache.parent.mkdir(parents=True, exist_ok=True)
            np.save(cache, np.array(path))
        self.size = size
        self.adj = [[] for _ in range(size * size)]
        for i, q in enumerate(path):
            if q != -1:
                self.adj[i].append(q); self.adj[q].append(i)


def admit(ids, d, cand, free):
    """of the candidates, who wakes: nearest first, then by identity -> (woken, waiting)"""
    c = np.nonzero(cand)[0]
    order = c[np.lexsort((ids[c], d[c]))]
    return order[:max(free, 0)], order[max(free, 0):]


def hop(ids, legs, n):
    """a pawn's next destination: a hash of its identity and its leg -- the same in every implementation"""
    h = (ids.astype(np.uint64) * np.uint64(0x9E3779B1) + legs.astype(np.uint64) * np.uint64(0x85EBCA77)) & np.uint64(0xFFFFFFFF)
    h ^= h >> np.uint64(15); h = (h * np.uint64(0x2C1B3C6D)) & np.uint64(0xFFFFFFFF); h ^= h >> np.uint64(12)
    return (h % np.uint64(n)).astype(np.int64)


# ---- the player: a route a frame, at most a node every Q frames ---------------------------------------------------
def player_route(T: Tree, scenario: str, frames: int, rng) -> np.ndarray:
    pos = np.zeros(frames, np.int64)
    here = int(rng.integers(T.n))
    if scenario in ("idle", "cluster", "adversary"):
        pos[:] = here
        return pos
    every = {"walk": 3 * Q, "rapid": Q}[scenario]
    dst = here
    for f in range(frames):
        if f % every == 0:
            if dst == here:
                dst = int(rng.integers(T.n))
            here = int(T.toward(np.array([here]), np.array([dst]))[0])
        pos[f] = here
    return pos


def initial(T: Tree, scenario: str, N: int, player0: int, rng):
    ids = np.arange(N, dtype=np.int64)
    if scenario == "cluster":                     # they all set out for the same few streets, near him
        src = rng.integers(T.n, size=N)
        near = T.walk(np.full(8, player0), rng.integers(T.n, size=8), np.full(8, R + 3))
        dst = near[ids % 8]
    elif scenario == "adversary":                 # every one of them starts at his door
        src = T.walk(np.full(N, player0), rng.integers(T.n, size=N), np.full(N, R + 1))
        dst = hop(ids, np.zeros(N, np.int64), T.n)
    else:
        src = rng.integers(T.n, size=N)
        dst = hop(ids, np.zeros(N, np.int64), T.n)
    return ids, src.astype(np.int64), dst.astype(np.int64)


# ---- A: EAGER --------------------------------------------------------------------------------------------------
class Eager:
    def __init__(self, T, ids, src, dst):
        self.T, self.ids = T, ids
        self.node = src.copy()                 # where each stands
        self.dst = dst.copy()
        self.leg = np.zeros(len(ids), np.int64)
        self.phase = np.zeros(len(ids), np.int64)   # frames into the current node (walking: P a node)
        self.awake = np.zeros(len(ids), bool)
        self.wait = np.zeros(len(ids), bool)
        self.touched = 0

    def frame(self, f, me):
        T, N = self.T, len(self.ids)
        self.touched = N
        walk = ~self.awake & ~self.wait
        # walkers: a node every P frames; at the destination, the next leg
        self.phase[walk] += 1
        step = walk & (self.phase >= P)
        if step.any():
            i = np.nonzero(step)[0]
            self.phase[i] = 0
            self.node[i] = T.toward(self.node[i], self.dst[i])
            arrived = i[self.node[i] == self.dst[i]]
            self.leg[arrived] += 1
            self.dst[arrived] = hop(self.ids[arrived], self.leg[arrived], T.n)
        # the awake: a node toward him every PC frames
        aw = np.nonzero(self.awake)[0]
        if len(aw):
            self.phase[aw] += 1
            s = aw[self.phase[aw] >= PC]
            self.phase[s] = 0
            self.node[s] = T.toward(self.node[s], np.full(len(s), me))
        # every pawn against him
        d = T.dist(self.node, np.full(N, me))
        off = (self.awake | self.wait) & (d > R_OUT)          # too far: walks again from where it stands
        if off.any():
            i = np.nonzero(off)[0]
            self.awake[i] = False; self.wait[i] = False; self.phase[i] = 0
            self.leg[i] += 1
            self.dst[i] = hop(self.ids[i], self.leg[i], T.n)
        cand = self.wait | (~self.awake & ~self.wait & ~off & (d <= R))
        woke, waits = admit(self.ids, d, cand, CAP - int(self.awake.sum()))
        self.awake[woke] = True; self.wait[woke] = False; self.phase[woke] = 0
        self.wait[waits] = True
        return d

    def city(self):
        return self.node.copy(), self.awake.copy(), self.wait.copy()


# ---- B: HORIZON --------------------------------------------------------------------------------------------------
class Horizon:
    """records (src, dst, t0, phase0, leg) and a due frame; a due wheel of WHEEL slots (H9)"""
    WHEEL = 4096

    def __init__(self, T, ids, src, dst):
        self.T, self.ids = T, ids
        N = len(ids)
        self.src, self.dst = src.copy(), dst.copy()
        self.t0 = np.zeros(N, np.int64)          # the frame its walk's clock started (phase 0 at t0 - 1)
        self.leg = np.zeros(N, np.int64)
        self.awake = np.zeros(N, bool)
        self.wait = np.zeros(N, bool)
        self.node = src.copy()                   # valid for the awake (stepped) and at materialization
        self.phase = np.zeros(N, np.int64)
        self.due = np.zeros(N, np.int64)         # every one due at frame 0: the first look
        self.wheel = [[] for _ in range(self.WHEEL)]
        self.wheel[0] = list(range(N))
        self.far = []                            # dues past the wheel's turn: re-filed as it comes round
        self.touched = 0

    def where(self, i, f):
        """a walker's node at frame f, from its record alone -- and its legs taken since, folded in"""
        T = self.T
        src, dst, t0, leg = self.src[i].copy(), self.dst[i].copy(), self.t0[i].copy(), self.leg[i].copy()
        while True:
            L = T.dist(src, dst)
            Lm = np.maximum(L, 1)                 # (a leg to where it stands is still a step long: A's arrival)
            k = (f - t0 + 1) // P                 # steps taken by frame f (a step lands every P frames)
            done = k >= Lm
            if not done.any():
                return T.walk(src, dst, k), src, dst, t0, leg
            j = np.nonzero(done)[0]
            # arrived at t0 - 1 + P * Lm: the next leg's clock starts there
            t0[j] = t0[j] + P * Lm[j]
            src[j] = dst[j]
            leg[j] += 1
            dst[j] = hop(self.ids[i][j], leg[j], T.n)

    def frame(self, f, me):
        T = self.T
        slot = self.wheel[f % self.WHEEL]
        keep, now = [], []
        for i in slot:                            # an entry is live while its pawn's due still points here
            dd = self.due[i]
            if self.awake[i] or self.wait[i] or dd % self.WHEEL != f % self.WHEEL or dd < f:
                continue                          # (stale: refiled, or awake)
            (now if dd == f else keep).append(i)  # (a turn or more away: it waits in its slot)
        self.wheel[f % self.WHEEL] = keep
        due = np.unique(np.array(now, np.int64))
        touched = len(due)
        self.due_n = len(due)
        N = len(self.ids)
        dd = np.full(N, 1 << 30, np.int64)                       # this frame's distances, where looked at
        # the awake: stepped as A steps them
        aw = np.nonzero(self.awake)[0]
        if len(aw):
            self.phase[aw] += 1
            s = aw[self.phase[aw] >= PC]
            self.phase[s] = 0
            self.node[s] = T.toward(self.node[s], np.full(len(s), me))
        held = np.nonzero(self.awake | self.wait)[0]             # the awake and the waiting, against him
        if len(held):
            dd[held] = T.dist(self.node[held], np.full(len(held), me))
            sl = held[dd[held] > R_OUT]
            if len(sl):                                          # too far: a walk from here, from now
                self.awake[sl] = False; self.wait[sl] = False; self.phase[sl] = 0
                self.leg[sl] += 1
                self.src[sl] = self.node[sl]
                self.dst[sl] = hop(self.ids[sl], self.leg[sl], T.n)
                self.t0[sl] = f + 1
                self._file(sl, np.full(len(sl), f + 1))
            touched += len(held)
        near = np.zeros(N, bool)
        if len(due):
            node, src, dst, t0, leg = self.where(due, f)
            self.src[due], self.dst[due], self.t0[due], self.leg[due] = src, dst, t0, leg
            d = T.dist(node, np.full(len(due), me))
            dd[due] = d
            w = due[d <= R]
            self.node[w] = node[d <= R]; near[w] = True
            rest = due[d > R]
            if len(rest):
                dr = d[d > R]
                # the first frame it could be within R: both close at top speed, a step each lands at most
                # every P (him Q) frames; (dr - R - 2) steps of slack before it is possible
                # (an arrival need not be an event: a new route moves it no faster than a node every P frames)
                lead = np.maximum(1, MUTATE * ((dr - R - 2) * P * Q) // (P + Q))
                self._file(rest, f + lead)
        cand = self.wait | near
        woke, waits = admit(self.ids, dd, cand, CAP - int(self.awake.sum()))
        self.awake[woke] = True; self.wait[woke] = False; self.phase[woke] = 0
        self.wait[waits] = True
        self.touched = touched

    def _file(self, i, when):
        self.due[i] = when
        for a, w in zip(i.tolist(), when.tolist()):
            self.wheel[w % self.WHEEL].append(a)   # (a due a turn away waits in its slot; the check skips it)

    def city(self, f):
        N = len(self.ids)
        node = self.node.copy()
        sl = np.nonzero(~self.awake & ~self.wait)[0]
        if len(sl):
            node[sl] = self.where(sl, f)[0]
        return node, self.awake.copy(), self.wait.copy()


def run(scenario: str, N: int, frames: int, seed: int = 1, size: int = 64):
    T = Tree(Maze(size))
    rng = np.random.default_rng(seed)
    me = player_route(T, scenario, frames, rng)
    ids, src, dst = initial(T, scenario, N, int(me[0]), rng)
    A, B = Eager(T, ids, src, dst), Horizon(T, ids, src, dst)
    worst_a = worst_b = 0
    due_w = due_s = 0
    wait_max = 0
    sum_b = 0
    awake_max = 0
    for f in range(frames):
        A.frame(f, int(me[f]))
        B.frame(f, int(me[f]))
        # the awake: who and where, every frame
        held = A.awake | A.wait
        if (not np.array_equal(A.awake, B.awake) or not np.array_equal(A.wait, B.wait)
                or not np.array_equal(A.node[held], B.node[held])):
            bad = np.nonzero((A.awake != B.awake) | (A.wait != B.wait) | (held & (A.node != B.node)))[0][:5]
            return dict(scenario=scenario, N=N, ok=False, frame=f, why=f"awake differ: pawns {bad.tolist()}")
        if f % CHECK == CHECK - 1 or f == frames - 1:
            na, aa, wa = A.city()
            nb, ab, wb = B.city(f)
            if not np.array_equal(na, nb):
                bad = np.nonzero(na != nb)[0][:5]
                return dict(scenario=scenario, N=N, ok=False, frame=f, why=f"city differs: pawns {bad.tolist()}")
        if f == 0:
            boot_b = B.touched                   # (the first look at every record: the load, not a frame of play)
            continue
        worst_a = max(worst_a, A.touched); worst_b = max(worst_b, B.touched); sum_b += B.touched
        due_w = max(due_w, B.due_n); due_s += B.due_n
        awake_max = max(awake_max, int(A.awake.sum())); wait_max = max(wait_max, int(A.wait.sum()))
    return dict(scenario=scenario, N=N, ok=True, frames=frames, eager=worst_a, horizon_worst=worst_b,
                horizon_mean=sum_b / (frames - 1), awake_max=awake_max, boot=boot_b, due_worst=due_w, due_mean=due_s / (frames - 1), wait_max=wait_max)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=3600)
    ap.add_argument("--pops", default="64,256,1024,8192,65536")
    ap.add_argument("--scenarios", default="idle,walk,rapid,cluster,adversary")
    ap.add_argument("--mutate", action="store_true")
    ap.add_argument("--size", type=int, default=64, help="the maze's side: 64 is TND's city, 256 one pawn a node")
    a = ap.parse_args()
    global MUTATE
    MUTATE = 3 if a.mutate else 1
    print(f"{'scenario':<10}{'pawns':>7}  {'agree':<6}{'eager/frame':>12}{'horizon worst':>14}{'mean':>9}{'awake max':>10}"
          f"{'due worst':>10}{'due mean':>9}{'waiting':>9}")
    for sc in a.scenarios.split(","):
        for N in map(int, a.pops.split(",")):
            t0 = time.time()
            r = run(sc, N, a.frames, size=a.size)
            if not r["ok"]:
                print(f"{sc:<10}{N:>7}  DIFFER at frame {r['frame']}: {r['why']}", flush=True)
                continue
            print(f"{sc:<10}{N:>7}  {'yes':<6}{r['eager']:>12,}{r['horizon_worst']:>14,}{r['horizon_mean']:>9.1f}"
                  f"{r['awake_max']:>10}{r['due_worst']:>10,}{r['due_mean']:>9.1f}{r['wait_max']:>9}   ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
