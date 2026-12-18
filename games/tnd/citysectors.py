"""citysectors.py -- THE CITY AS SECTORS (the player, 2026-12-16). A design prototype: nothing in the cart reads it yet.

His words: "the unit of navigation is a sector, the sizing of the corridors is at the sector level. a courtyard is simply
a class of sector. the enemy set should correspond to a sector"; "certain passage ways are locked until you've gathered
the needed keys ... in narrow alleys an actual door, on wider streets a gate"; keys "lying in sectors"; a lock "a combo
of 3 kinds", and "some locks lead to shortcuts or special routes. makes the game less linear"; a region "a grouping of
sectors with the colors theme ... urban area, industrial, medical, laboratory, etc."

Over citybox.generate()'s city and citybox.sectors()'s cut:
  sectors     each courtyard its own sector (its mouths doors, its stubs its own); a fragment joins a neighbour
  class       COURT; ROOM (a leaf of the sector tree, small); ALLEY (little hangs beyond it); STREET (the rest)
  regions     a sector's theme its nodes' district (seven); a region the sectors of one theme that touch
  shortcuts   doors that are NOT the tree's: two sectors side by side on the grid, far apart by the streets -- all locked
  locks       tiers by how deep a door lies; a lock's combo counts of three kinds of key (held, not spent -- MY READING)
  keys        each lies in a sector reachable before the first lock that needs it, by preference a room or a dead end
  proof       solve(): from the start, taking every key in reach and opening what the keys allow, every sector is reached

    python3 games/tnd/citysectors.py [seed] [out.png]      a picture and a summary
"""
from __future__ import annotations

import collections
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybox  # noqa: E402

COURT, ROOM, ALLEY, STREET = "court", "room", "alley", "street"
KINDS = ("red", "green", "yellow")                         # (the palette's three: his alchemical colours)
THEMES = ("urban", "arcade", "laboratory", "medical", "industrial", "civic", "harbour")   # (placeholders but the four he named)
THEME_RGB = [(255, 58, 74), (255, 66, 214), (140, 74, 255), (58, 230, 255), (124, 255, 74), (255, 238, 190), (74, 140, 255)]
ROOM_MAX, ALLEY_BEYOND, TIERS, LOCK_SHARE, SHORTCUTS, FRAG_MIN = 10, 28, 9, 0.30, 14, 6


def build(size=64, seed=666142):
    C = citybox.generate(size, seed)
    N, rnd = size * size, random.Random(seed ^ 0x5EC7)
    sec0, _ = citybox.sectors(C)
    same_pl = lambda u, v: C.plaza[u] >= 0 and C.plaza[u] == C.plaza[v]
    tree = [[v for v in C.adj[u] if not same_pl(u, v)] for u in range(N)]
    # --- sectors: a courtyard its own; the rest, the old cut's pieces once the courtyards are lifted out
    lab, nsec = [-1] * N, 0
    for q in range(len(C.plazas)):
        for u in range(N):
            if C.plaza[u] == q:
                lab[u] = nsec
        nsec += 1
    ncourt = nsec
    for u in range(N):
        if lab[u] >= 0:
            continue
        lab[u], stack = nsec, [u]
        while stack:
            a = stack.pop()
            for b in tree[a]:
                if lab[b] < 0 and sec0[b] == sec0[u]:
                    lab[b] = nsec
                    stack.append(b)
        nsec += 1
    # a fragment under FRAG_MIN nodes joins a street neighbour (never a courtyard)
    changed = True
    while changed:
        changed = False
        size_of = collections.Counter(lab)
        for u in range(N):
            s = lab[u]
            if s >= ncourt and size_of[s] < FRAG_MIN:
                nb = [lab[v] for v in tree[u] if lab[v] != s and lab[v] >= ncourt]
                if not nb and all(lab[v] < ncourt for w in range(N) if lab[w] == s for v in tree[w] if lab[v] != s):
                    nb = [lab[v] for v in tree[u] if lab[v] != s]      # (a stub off a courtyard alone: the courtyard's own)
                if nb:
                    t = min(nb, key=lambda x: size_of[x])
                    for w in range(N):
                        if lab[w] == s:
                            lab[w] = t
                    changed = True
                    break
    ids = {s: i for i, s in enumerate(sorted(set(lab), key=lambda s: (s >= ncourt, s)))}
    lab = [ids[s] for s in lab]
    S = len(ids)
    nodes = [[] for _ in range(S)]
    for u in range(N):
        nodes[lab[u]].append(u)
    # --- the sector tree, rooted at the start's sector
    doors = {}                                             # (su, sv) sorted -> the node pair
    for u in range(N):
        for v in tree[u]:
            if u < v and lab[u] != lab[v]:
                doors[tuple(sorted((lab[u], lab[v])))] = (u, v)
    sadj = [[] for _ in range(S)]
    for a, b in doors:
        sadj[a].append(b)
        sadj[b].append(a)
    root = lab[C.start]
    depth, par, order = {root: 0}, {root: None}, [root]
    for s in order:
        for t in sadj[s]:
            if t not in depth:
                depth[t], par[t] = depth[s] + 1, s
                order.append(t)
    assert len(order) == S, "the sectors are not one tree"
    beyond = [0] * S                                       # nodes hanging beyond a sector (its subtree, less itself)
    for s in reversed(order):
        if par[s] is not None:
            beyond[par[s]] += beyond[s] + len(nodes[s])
    on_run = {lab[u] for u in C.route}
    cls = []
    for s in range(S):
        if any(C.plaza[u] >= 0 for u in nodes[s]):
            cls.append(COURT)
        elif len(sadj[s]) == 1 and len(nodes[s]) <= ROOM_MAX and s not in on_run:
            cls.append(ROOM)
        elif beyond[s] <= ALLEY_BEYOND and s not in on_run:
            cls.append(ALLEY)
        else:
            cls.append(STREET)
    theme = [collections.Counter(C.district[u] for u in nodes[s]).most_common(1)[0][0] for s in range(S)]
    danger = [round(sum(C.danger[u] for u in nodes[s]) / len(nodes[s])) for s in range(S)]
    # --- regions: sectors of one theme that touch on the grid
    touch = [set() for _ in range(S)]
    for u in range(N):
        x, y = u % size, u // size
        for v in ((u + 1) if x + 1 < size else None, (u + size) if y + 1 < size else None):
            if v is not None and lab[u] != lab[v]:
                touch[lab[u]].add(lab[v])
                touch[lab[v]].add(lab[u])
    region, nreg = [-1] * S, 0
    for s in range(S):
        if region[s] < 0:
            region[s], stack = nreg, [s]
            while stack:
                a = stack.pop()
                for b in touch[a]:
                    if region[b] < 0 and theme[b] == theme[s]:
                        region[b] = nreg
                        stack.append(b)
            nreg += 1
    # --- shortcuts: side by side on the grid, far apart by the sector tree; each sector in one at most
    def sdist(a, b):
        pa, x = {}, a
        while x is not None:
            pa[x] = len(pa)
            x = par[x]
        k, x = 0, b
        while x not in pa:
            x, k = par[x], k + 1
        return k + pa[x]
    cand = []
    for u in range(N):
        x, y = u % size, u // size
        for v in ((u + 1) if x + 1 < size else None, (u + size) if y + 1 < size else None):
            if v is None or lab[u] == lab[v] or v in tree[u]:
                continue
            a, b = lab[u], lab[v]
            if COURT in (cls[a], cls[b]) or ROOM in (cls[a], cls[b]):
                continue
            cand.append((sdist(a, b), u, v))
    cand.sort(reverse=True)
    shortcuts, used = {}, set()
    for dd, u, v in cand:
        a, b = lab[u], lab[v]
        if dd < 8 or a in used or b in used or len(shortcuts) >= SHORTCUTS:
            continue
        shortcuts[tuple(sorted((a, b)))] = (u, v)
        used |= {a, b}
    # --- locks: tiers by depth; a tree door locked by chance (never the start's own), every shortcut locked
    maxd = max(depth.values())
    tier_of_depth = lambda d_: 1 + min(TIERS - 1, (d_ - 1) * TIERS // max(maxd, 1))
    lock_tier = {}
    for (a, b) in doors:
        deep = a if depth[a] > depth[b] else b
        if depth[deep] >= 2 and rnd.random() < LOCK_SHARE:
            lock_tier[(a, b)] = tier_of_depth(depth[deep])
    def path_tier(s):                                      # the highest lock on the way from the start to s
        t, x = 0, s
        while par[x] is not None:
            t = max(t, lock_tier.get(tuple(sorted((x, par[x]))), 0))
            x = par[x]
        return t
    for (a, b) in shortcuts:
        lock_tier[(a, b)] = min(TIERS, max(path_tier(a), path_tier(b)) + 1)
    # a lock deeper than another on its own way is never of a lower tier
    for s in order:
        if par[s] is not None:
            k = tuple(sorted((s, par[s])))
            if k in lock_tier:
                lock_tier[k] = max(lock_tier[k], path_tier(par[s]))
    reach_tier = [path_tier(s) for s in range(S)]          # the tier of keys a sector needs to be stood in
    # --- keys: tier t brings a new key (kinds turn about); it lies where tier t - 1 reaches
    held, cum, keys = [0, 0, 0], {0: (0, 0, 0)}, []
    has_key = set()
    for t in range(1, TIERS + 1):
        kind = (t - 1) % 3
        held[kind] += 1
        cum[t] = tuple(held)
        pool = [s for s in range(S) if reach_tier[s] <= t - 1 and s not in has_key and cls[s] != COURT and s != root]
        fresh = [s for s in pool if reach_tier[s] == t - 1] or pool
        best = sorted(fresh, key=lambda s: (cls[s] != ROOM, cls[s] != ALLEY, -depth[s], rnd.random()))[:6]
        s = rnd.choice(best)
        has_key.add(s)
        ends = [u for u in nodes[s] if len(tree[u]) == 1] or nodes[s]
        keys.append(dict(kind=kind, tier=t, sector=s, node=rnd.choice(ends)))
    # a lock's combo: within what tier t holds, and needing tier t's own key
    combo = {}
    for k, t in lock_tier.items():
        kind = (t - 1) % 3
        c = [rnd.randint(0, cum[t][i]) for i in range(3)]
        c[kind] = cum[t][kind]
        combo[k] = tuple(c)
    city = dict(C=C, size=size, lab=lab, S=S, nodes=nodes, cls=cls, theme=theme, region=region, nreg=nreg, danger=danger,
                doors=doors, shortcuts=shortcuts, lock_tier=lock_tier, combo=combo, keys=keys, depth=depth, par=par,
                root=root, core=lab[C.core], beyond=beyond, sadj=sadj, on_run=on_run)
    city["solve"] = solve(city)
    return city


def solve(city):
    """from the start: take every key in reach, open every lock the keys allow, again; -> the steps, each
    (sectors in reach, keys held, locks that could be opened then) -- and every sector reached, or an error"""
    S, doors, shortcuts, combo = city["S"], city["doors"], city["shortcuts"], city["combo"]
    edges = {**doors, **shortcuts}
    adj = collections.defaultdict(list)
    for (a, b) in edges:
        adj[a].append(b)
        adj[b].append(a)
    opened, held, got, steps = set(), [0, 0, 0], set(), []
    while True:
        seen, stack = {city["root"]}, [city["root"]]
        while stack:
            a = stack.pop()
            for b in adj[a]:
                k = tuple(sorted((a, b)))
                if b not in seen and (k not in combo or k in opened):
                    seen.add(b)
                    stack.append(b)
        new = [i for i, k in enumerate(city["keys"]) if i not in got and k["sector"] in seen]
        for i in new:
            got.add(i)
            held[city["keys"][i]["kind"]] += 1
        can = [k for k, c in combo.items() if k not in opened and (k[0] in seen or k[1] in seen)
               and all(h >= n for h, n in zip(held, c))]
        steps.append((len(seen), tuple(held), len(can)))
        if not can and not new:
            break
        opened |= set(can)
    assert len(seen) == S, f"unsolvable: {len(seen)} of {S} sectors reached with {held}"
    return steps


def cart_locks(city):
    """THE LOCKS AS THE CART WALKS THEM (TND_CITYLOCKS). A node's word has six free bits (10-15); they hold a lock's
    combo, c0 | c1 << 2 | c2 << 4, and it governs BOTH the node's crossings (north, east -- the lower node of each
    crossing carries it). Four nodes had one crossing locked and the other not; those four locks are dropped (a lock
    dropped can only widen what is reached, so the city stays solvable -- proved below, over the streets themselves).
    Shortcuts have no street yet and are not here. -> (code by node, keys [(node, kind)], locks kept)"""
    C, lab, combo, size = city["C"], city["lab"], dict(city["combo"]), city["size"]
    N = size * size

    def crossings(u):
        return [v for v in (u + size, u + 1) if v < N and (v != u + 1 or (u + 1) % size) and v in C.adj[u]
                and lab[u] != lab[v]]
    while True:
        drop = set()
        for u in range(N):
            st = [combo.get(tuple(sorted((lab[u], lab[v])))) for v in crossings(u)]
            lk = {x for x in st if x}
            if lk and (len(lk) > 1 or None in st):
                drop |= {tuple(sorted((lab[u], lab[v]))) for v in crossings(u)} & set(combo)
        if not drop:
            break
        for k in drop:
            del combo[k]
    code = [0] * N
    for u in range(N):
        for v in crossings(u):
            c = combo.get(tuple(sorted((lab[u], lab[v]))))
            if c:
                code[u] = c[0] | c[1] << 2 | c[2] << 4
    keys = [(k["node"], k["kind"]) for k in city["keys"]]
    # the proof, over the streets: from the start, take every key in reach, again, until none is new
    start = city["nodes"][city["root"]][0]
    ok = lambda h, c: all((h >> 2 * i & 3) >= (c >> 2 * i & 3) for i in range(3))
    held, got = 0, set()
    while True:
        seen, st = {start}, [start]
        while st:
            a = st.pop()
            for b in C.adj[a]:
                c = code[min(a, b)] if lab[a] != lab[b] else 0
                if b not in seen and (not c or ok(held, c)):
                    seen.add(b)
                    st.append(b)
        new = [i for i, (n, _) in enumerate(keys) if i not in got and n in seen]
        for i in new:
            got.add(i)
            held += 1 << 2 * keys[i][1]
        if not new:
            break
    assert len({lab[u] for u in seen}) == city["S"], f"the cart's locks: {len({lab[u] for u in seen})} of {city['S']} sectors"
    return code, keys, combo


def summary(city):
    cl = collections.Counter(city["cls"])
    out = [f"sectors {city['S']}: " + ", ".join(f"{cl[c]} {c}s" for c in (COURT, ROOM, ALLEY, STREET)),
           f"regions {city['nreg']} of {len(set(city['theme']))} themes",
           f"doors {len(city['doors'])} of the streets, {len(city['shortcuts'])} shortcuts; locked {len(city['combo'])} "
           f"({sum(1 for k in city['combo'] if k in city['doors'])} doors, {len(city['shortcuts'])} shortcuts)",
           f"keys {len(city['keys'])}: " + ", ".join(f"{sum(1 for k in city['keys'] if k['kind'] == i)} {n}" for i, n in enumerate(KINDS)),
           "solved in steps (sectors in reach, keys held, locks openable): " + " ".join(f"{a}/{h}/{c}" for a, h, c in city["solve"])]
    run_locks = sum(1 for s in city["on_run"] if city["par"][s] is not None
                    and tuple(sorted((s, city["par"][s]))) in city["combo"] and city["par"][s] in city["on_run"])
    out.append(f"locks on the run itself {run_locks}; sectors off the run behind a lock "
               f"{sum(1 for s in range(city['S']) if s not in city['on_run'] and city['solve'] and _locked_way(city, s))}")
    return "\n".join(out)


def _locked_way(city, s):
    x = s
    while city["par"][x] is not None:
        if tuple(sorted((x, city["par"][x]))) in city["combo"]:
            return True
        x = city["par"][x]
    return False


def picture(city, path, px=14):
    from PIL import Image, ImageDraw
    C, size, lab, cls = city["C"], city["size"], city["lab"], city["cls"]
    W = size * px
    im = Image.new("RGB", (W + 250, W), (10, 8, 14))
    d = ImageDraw.Draw(im)
    half = {COURT: px // 2, ROOM: 4, ALLEY: 1, STREET: 3}
    centre = lambda u: ((u % size) * px + px // 2, (size - 1 - u // size) * px + px // 2)
    def col(s, k=1.0):
        r, g, b = THEME_RGB[city["theme"][s]]
        k *= {COURT: 1.0, ROOM: 0.9, ALLEY: 0.45, STREET: 0.7}[cls[s]]
        return int(r * k), int(g * k), int(b * k)
    for u in range(size * size):
        x, y = centre(u)
        s = lab[u]
        h = half[cls[s]]
        d.rectangle((x - h, y - h, x + h, y + h), fill=col(s))
        for v in C.adj[u]:
            if v > u and lab[v] == s:
                x2, y2 = centre(v)
                d.rectangle((min(x, x2) - h, min(y, y2) - h, max(x, x2) + h, max(y, y2) + h), fill=col(s))
    krgb = [(255, 60, 60), (70, 255, 90), (255, 225, 50)]
    def mark_door(pair, key, short):
        (u, v) = pair
        (x, y), (x2, y2) = centre(u), centre(v)
        mx, my = (x + x2) // 2, (y + y2) // 2
        if key in city["combo"]:
            if short:
                d.line((x, y, x2, y2), fill=(255, 255, 255), width=1)
            d.rectangle((mx - 4, my - 4, mx + 4, my + 4), fill=(0, 0, 0), outline=(255, 255, 255))
            dots = [i for i, n in enumerate(city["combo"][key]) for _ in range(n)][:6]
            for j, i in enumerate(dots):
                d.rectangle((mx - 3 + 2 * (j % 3), my - 3 + 4 * (j // 3), mx - 2 + 2 * (j % 3), my - 1 + 4 * (j // 3)), fill=krgb[i])
        else:
            d.line((x, y, x2, y2), fill=(90, 90, 100), width=1)
    for key, pair in city["doors"].items():
        mark_door(pair, key, False)
    for key, pair in city["shortcuts"].items():
        mark_door(pair, key, True)
    for k in city["keys"]:
        x, y = centre(k["node"])
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=krgb[k["kind"]], outline=(0, 0, 0))
        d.text((x + 6, y - 6), str(k["tier"]), fill=(255, 255, 255))
    for u, c_ in ((C.start, (255, 255, 255)), (C.core, (255, 255, 255))):
        x, y = centre(u)
        d.ellipse((x - 6, y - 6, x + 6, y + 6), outline=c_, width=2)
    d.text((centre(C.start)[0] + 8, centre(C.start)[1] - 4), "START", fill=(255, 255, 255))
    d.text((centre(C.core)[0] + 8, centre(C.core)[1] - 4), "END", fill=(255, 255, 255))
    y = 10
    for line in ("THE CITY AS SECTORS", f"seed {C.seed}", "") + tuple(summary(city).replace("; ", "\n").replace(": ", ":\n ").split("\n")):
        d.text((W + 8, y), line[:38], fill=(220, 220, 220))
        y += 13
    y += 8
    for i, n in enumerate(THEMES):
        d.rectangle((W + 8, y, W + 20, y + 10), fill=THEME_RGB[i])
        d.text((W + 26, y), n, fill=(220, 220, 220))
        y += 14
    y += 6
    for n, t in (("court: block", COURT), ("room: thick, a leaf", ROOM), ("street: medium", STREET), ("alley: thin, dim", ALLEY)):
        d.text((W + 8, y), n, fill=(220, 220, 220))
        y += 13
    y += 6
    for i, n in enumerate(KINDS):
        d.ellipse((W + 8, y, W + 18, y + 10), fill=krgb[i])
        d.text((W + 26, y), f"{n} key (its tier beside it)", fill=(220, 220, 220))
        y += 14
    d.rectangle((W + 8, y, W + 18, y + 10), fill=(0, 0, 0), outline=(255, 255, 255))
    d.text((W + 26, y), "lock: its combo as dots", fill=(220, 220, 220))
    y += 14
    d.text((W + 8, y), "white line: a shortcut", fill=(220, 220, 220))
    im.save(path)


if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 666142
    out = sys.argv[2] if len(sys.argv) > 2 else "citysectors.png"
    city = build(64, seed)
    print(summary(city))
    picture(city, out)
    print("picture:", out)
