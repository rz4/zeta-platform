"""needs.py -- the oldest core a cart can run on.

A generation never changes what an older cart means, so a cart runs on every core from the first that has everything
it uses. That core is read off the cart, not declared by hand:

  - the instructions its programs use (each instruction set arrived in a build -- below);
  - a program run from the cart (a store to spec.VPM_BASE: build 125);
  - and what a generator knows that the words cannot show -- programs it laid in the cart's memory, which a scan of
    IMEM does not see -- said in the cart's source as `.const ZETA_NEEDS <build>`.

`zeta needs CART` prints it; staging a card (deploy.stage_menu) refuses a cart whose core is older than it needs, in
words, instead of letting the Pocket freeze on an instruction its core does not have.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import spec

# the build each instruction arrived in (spec.OPS's generations; docs/research/ZETA0-FRONTIER.md)
SINCE = {**{op: 108 for op in ("pushh", "ori", "abs", "neg", "mini", "maxi", "jnlt", "jne")},   # ISA generation 2
         **{op: 118 for op in ("addk", "seti", "jnz")},                                          # 3
         "sinq": 124,                                                                            # 4
         "ldf": 126, "stf": 126,                                                                 # 5
         "ldg": 127, "stg": 127}                                                                 # 6
VPM_SINCE = 125
FLOOR = 107                              # (the oldest build this rule speaks for: every core on a card since)

_CODE = {code: name for name, (code, _) in spec.OPS.items()}


def of_words(words) -> tuple[int, list[str]]:
    """(build, why) for a program's words"""
    need, why = FLOOR, []
    used = set()
    for w in words:
        name = _CODE.get((int(w) >> 24) & 0xFF)
        if name in SINCE:
            used.add(name)
        if name == "store" and (int(w) & 0xFFFFFF) == spec.VPM_BASE:
            used.add("VPM_BASE")
    for name in sorted(used):
        b = VPM_SINCE if name == "VPM_BASE" else SINCE[name]
        if b > need:
            need = b
        why.append(f"{name} (build {b})")
    return need, why


def of_cart(cart: dict, source: Path | None = None) -> tuple[int, list[str]]:
    """(build, why) for a loaded cart, and its .zol source's ZETA_NEEDS if it has one"""
    need, why = of_words(cart.get("imem", []))
    if source is not None and Path(source).suffix == ".zol":
        m = re.search(r"^\.const\s+ZETA_NEEDS\s+(\d+)", Path(source).read_text(errors="replace"), re.M)
        if m and int(m.group(1)) > need:
            need = int(m.group(1))
            why.append(f"ZETA_NEEDS {need} (said by its generator)")
    return need, why


def core_build(core_from: Path) -> int | None:
    """the build of a staged core folder (its core.json's version, 0.BUILD.N)"""
    import json
    p = Path(core_from) / "Cores" / "CleanRoom.Zeta" / "core.json"
    if not p.is_file():
        return None
    v = json.loads(p.read_text())["core"]["metadata"]["version"]
    m = re.match(r"\d+\.(\d+)\.", v)
    return int(m.group(1)) if m else None
