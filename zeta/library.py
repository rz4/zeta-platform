"""library.py -- the card as a library of games, one folder a game (his "ok", 2026-12-21, to staging it).

The Zeta core's slots are ONE table for every game (deploy.MANIFESTS): slot 5 is `stream.bin` whoever boots, so two
games -- or two houses of one game -- cannot both stream, and whichever game ran last owns `tape.ztp`. openFPGA's
answer is the INSTANCE JSON (Analogue's data-json / instance-json pages, 2023): the first slot is flagged an
instance (parameters bit 4, with bit 1), the browser offers .json files instead of carts, and the chosen file names
the file each slot id gets this time. Slots marked `secondary` exist only when the instance names them; bit 2 names
a nonvolatile slot after the chosen file, so each game keeps its own tape.

THIS IS A PROBE, BESIDE the card's core, never instead of it: a second core folder, Cores/CleanRoom.ZetaLib, with
the same bitstream copied byte for byte and only its JSON different.

OBSERVED on his card (2026-12-21), the arcade cores that use instances (boogermann.galaga, obsidian.System1): the
.json lives in Assets/<platform>/<Author.Core>/, and the files it names resolve in Assets/<platform>/common/ --
their file slots have parameters 0 and no `secondary`. This core copies that pattern exactly. The slot IDS are the old core's, so every cart
runs unchanged; only which FILE stands behind an id moves into the game's folder:

    Cores/CleanRoom.ZetaLib/              the same zeta.rbf_r, this data.json
    Assets/zeta/CleanRoom.ZetaLib/
      <Title>.json                        the instance: what the browser lists
    Assets/zeta/common/
      <folder>/game.zbin                  slot 1
      <folder>/stream.bin                 slot 5 (and 2, 4, 6, 7 as a game needs them)
    Saves/zeta/CleanRoom.ZetaLib/<Title>.ztp   the tape, named by bit 2 (SUPPOSED: the name is the instance's)

What the docs do not say, and the first plug is to observe: what data_path resolves against (so none is used:
the docs say a slot's file is found from the instance's own folder, subfolders allowed); how the browser shows
instances; that cart_loader takes the cart when it arrives as a secondary slot (same address, so it should); and
the tape's name. Nothing here changes deploy.py's core.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import deploy

CORENAME = "ZetaLib"
COREDIR = f"Cores/{deploy.AUTHOR}.{CORENAME}"
ASSETS = f"Assets/zeta/{deploy.AUTHOR}.{CORENAME}"      # the instances (what the browser lists)
FILES_AT = "Assets/zeta/common"                             # the games' folders: where an instance's names resolve
SAVES = f"Saves/zeta/{deploy.AUTHOR}.{CORENAME}"

# parameters bits (Analogue, data-json)
RELOAD, OWN_FOLDER, NV_NAME, INSTANCE, NV_INIT, FULL_RELOAD = 1, 1 << 1, 1 << 2, 1 << 4, 1 << 5, 1 << 8

#: the slots, by the ids the carts already ask for (deploy.MANIFESTS). The instance's own slot sits first, as the
#: docs ask, at an address no part of the core decodes (cart_loader 0x1, card_apf 0x2, the tape 0x3): if the OS
#: sends the JSON's bytes at all, nobody takes them.
SLOTS = [
    {"name": "Game", "id": 0, "required": True, "extensions": ["json"],
     "parameters": hex(RELOAD | OWN_FOLDER | INSTANCE | FULL_RELOAD), "address": "0x50000000"},
    {"name": "Cart", "id": 1, "required": False, "extensions": ["zbin"],
     "parameters": "0x0", "address": "0x10000000"},
    {"name": "Card", "id": 2, "required": False,
     "parameters": "0x0", "address": "0x20000000"},
    {"name": "Card 4", "id": 4, "required": False,
     "parameters": "0x0", "address": "0x24000000"},
    {"name": "Stream", "id": 5, "required": False, "deferload": True,
     "parameters": "0x0", "address": "0x28000000"},
    {"name": "Card rate", "id": 6, "required": False,
     "parameters": "0x0", "address": "0x2C000000"},
    {"name": "Music", "id": 7, "required": False, "deferload": True,
     "parameters": "0x0", "address": "0x28000000"},
    # the tape: every game's, so not secondary. Named after the instance (bit 2), in the core's own Saves folder
    # (bit 1), and filled to full size if no file is there (bit 5) -- a save slot keeps the size it was loaded
    # with, and a guessed name that is wrong must still give a whole tape
    {"name": "Tape", "id": 3, "required": False, "nonvolatile": True, "extensions": ["ztp"],
     "parameters": hex(OWN_FOLDER | NV_NAME | NV_INIT), "address": "0x30000000",
     "size_maximum": hex(deploy.TAPE_BYTES)},
]

#: what a game may name: role -> slot id
ROLES = {"cart": 1, "card": 2, "card4": 4, "stream": 5, "cardrate": 6, "music": 7}
FILES = {"cart": "game.zbin", "card": "card.bin", "card4": "card4.bin", "stream": "stream.bin",
         "cardrate": "sdprobe.bin", "music": "music.bin"}


def manifests() -> dict:
    """deploy's definition files with this core's name and slot table; everything else is the old core's"""
    out = json.loads(json.dumps(deploy.MANIFESTS))
    meta = out["core.json"]["core"]["metadata"]
    meta["shortname"] = CORENAME
    meta["description"] = "Zeta, one folder a game: the game is an instance file naming its own cart and card files."
    out["data.json"]["data"]["data_slots"] = json.loads(json.dumps(SLOTS))
    return out


def name_of(folder: str, role: str) -> str:
    """a game's file, as its instance names it (from FILES_AT): in its own folder, or -- a folder name ending in
    '.' -- flat in FILES_AT with the folder as a prefix, which is exactly the arcade cores' bare names"""
    return f"{folder}{FILES[role]}" if folder.endswith(".") else f"{folder}/{FILES[role]}"


def instance(folder: str, roles: dict) -> dict:
    """the instance JSON for a game in `folder` (under FILES_AT) with files for `roles` ({role: ...})"""
    bad = set(roles) - set(ROLES)
    assert not bad, f"no such role: {bad}"
    return {"instance": {"magic": "APF_VER_1",
                         "data_slots": [{"id": ROLES[r], "filename": name_of(folder, r)}
                                        for r in sorted(roles, key=ROLES.get)]}}


def stage(out: Path, games: dict, core_from: Path) -> list[Path]:
    """A card tree for the library core. games = {title: (folder, {role: source file})}; the title is what the
    browser lists. The bitstream and images come from `core_from`'s Cores/CleanRoom.Zeta, copied, never refit."""
    src = Path(core_from) / f"Cores/{deploy.AUTHOR}.{deploy.CORENAME}"
    if not (src / "zeta.rbf_r").is_file():
        raise SystemExit(f"{core_from} holds no staged core ({src}/zeta.rbf_r)")
    out = Path(out)
    core = out / COREDIR
    core.mkdir(parents=True, exist_ok=True)
    for f in src.iterdir():
        if f.is_file() and not f.name.endswith(".json"):
            shutil.copy2(f, core / f.name)
    docs = manifests()
    if (src / "core.json").is_file():                 # the version is the copied bitstream's, not this tree's
        theirs = json.loads((src / "core.json").read_text()).get("core", {}).get("metadata", {})
        meta = docs["core.json"]["core"]["metadata"]
        for k in ("version", "date_release"):
            if k in theirs:
                meta[k] = theirs[k]
    for name, doc in docs.items():
        (core / name).write_text(json.dumps(doc, indent=1))
    written = []
    for title, (folder, roles) in games.items():
        assert "/" not in title and len(title) <= 200
        for role, path in roles.items():
            dst = out / FILES_AT / name_of(folder, role)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dst)
            written.append(dst)
        j = out / ASSETS / f"{title}.json"
        j.parent.mkdir(parents=True, exist_ok=True)
        j.write_text(json.dumps(instance(folder, roles), indent=1))
        written.append(j)
        t = out / SAVES / f"{title}.ztp"                  # a blank tape where we suppose the OS will look
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(bytes(deploy.TAPE_BYTES))
    return written


def tapes_home(card: Path, out_dir: Path | None = None) -> list[Path]:
    """every file the OS keeps for the library core (Saves/zeta/CleanRoom.ZetaLib, whatever it named them -- the
    name is one thing the first plug is to observe), copied home whole, the time and title in the name"""
    import time
    from . import sdcard
    out_dir = Path(out_dir or sdcard.TAPES)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    got = []
    root = Path(card) / "Saves/zeta"                     # all of it: where the OS puts a named save is to be seen
    for f in sorted(root.rglob("*")) if root.is_dir() else []:
        if f.is_file() and f.relative_to(root).as_posix() != "common/tape.ztp":
            dst = out_dir / f"{stamp}.lib.{f.name}"
            shutil.copy2(f, dst)
            print(f"  {f.relative_to(card)} ({f.stat().st_size:,} bytes, written "
                  f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(f.stat().st_mtime))}) -> {dst}")
            got.append(dst)
    return got
