"""tut_lab.py -- play the tutorial's scripts on a built cart and say what landed.

    PYTHONPATH=. python3 games/tnd/measure/tut_lab.py CART.zol [--pic OUT.png] [--only "NAME"] [--trace]

Each move of games/tnd/tutorial.py (as the file is NOW: its script is poked into the cart's CRAM, so a script can be
tried without a build) is played through one loop in the cart's own tutorial; the events are read from the game's cells:
his move and animation, a blow landed on the body (its hp), a blow taken, the body down or up, slow time, his stance,
the gun's shots. --pic: a sheet of each move's window at its first landed blow (or its middle).
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "games" / "tnd"))
from zeta import cabinet, gpu, measure, spec           # noqa: E402
import tutorial as TU                                  # noqa: E402

PMN = ["jab", "cross", "lead_hook", "rear_hook", "special", "lead_upper", "rear_upper", "gun", "gun_charged"]
TAPES = ROOT / "build/tapes/20261210-165628"


def s32(v):
    return v - (1 << 32) if v & (1 << 31) else v


class Lab:
    def __init__(self, cart_path):
        cart = cabinet.load_cart(cart_path); cart.setdefault("sd", {})
        w = lambda p: np.fromfile(p, "<u4").tolist()
        for slot, f in ((7, ".tnd-music.bin"), (6, ".film.bin"), (4, ".card4.bin")):
            cart["sd"][slot] = w(str(TAPES) + f)
        self.S = {n: a for n, (a, _) in measure.names(cart_path).items()}
        self.m = cabinet.VirtualMachine(cart); gpu.SENSE_ONLY = True
        self.d = self.m.vm.dmem
        for _ in range(1300):
            self.m.frame(0, 0, 0, 0)
        for b, wait in ((spec.PAD_DOWN, 12), (spec.PAD_DOWN, 12), (spec.PAD_A, 150)):
            for _ in range(4): self.m.frame(b, 0, 0, 0)
            for _ in range(wait): self.m.frame(0, 0, 0, 0)
        assert self.d[self.S["setup_open"]] == 4, "the tutorial did not open"
        built, _ = TU.words()
        c = np.asarray(self.m._cram)
        self.at = None
        for i in np.flatnonzero(c == built[0])[:2000]:              # (the table: found by its first move's words)
            if i + 64 <= len(c) and (c[i:i + 8] & 0x3FF == 0).all() and (c[i:i + 8] >> 16 == built[0] >> 16).all() and c[i - 1] >> 16 == 0:
                self.at = int(i); break
        assert self.at is not None, "the scripts' table is not in this cart's CRAM"

    def cell(self, n):
        return s32(self.d[self.S[n]])

    def pic(self):
        gpu.SENSE_ONLY = False; self.m.frame(0, 0, 0, 0)
        m, d = self.m, self.d
        im = np.array(gpu.compose(np.array(gpu.render(d, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)), d)).astype(np.uint8)
        gpu.SENSE_ONLY = True
        return im

    def play(self, g, r, pic_at=None, trace=False, loops=1):
        """group g's move r, as tutorial.py has it now -> (events, frames, picture or None)"""
        words, _ = TU.words()
        a = (g * TU.ROWS + r) * TU.SLOT
        self.m._cram[self.at + a:self.at + a + TU.SLOT] = words[a:a + TU.SLOT]
        for i in range(TU.SLOT):                                    # (the mover reads the machine's own copy)
            self.m.vm.cram[self.at + a + i] = words[a + i]
        name, keys, what, script, opt = TU.GROUPS[g][1][r]
        n = sum(k for k, _ in script)
        k = opt.get("k", TU.PAWN)
        d, S = self.d, self.S
        d[S["setup_row"]] = 0x100 | (g << 4) | r; d[S["knob_pv"]] = 0
        ev, im = [], None
        prev = None
        for f in range((n + 3) * loops):
            self.m.frame(0, 0, 0, 0)
            cur = dict(mv=self.cell("f_mv"), anim=self.cell("anim"), ehp=self.cell(f"e{k}_hp"), stun=self.cell(f"e{k}_stun"), est=self.cell(f"e{k}_st"), hp=self.cell("p_hp"),
                       slow=self.cell("slow_on"), sty=self.cell("f_sty"), shots=self.cell("gun_shots"), air=self.cell("f_py") > 0,
                       run=self.cell("f_frun"), lock=self.cell("locked"), act=s32(d[S["yard_act"] + k]), ex=self.cell("yard_execution") if "yard_execution" in S else 0,
                       spot=self.cell("t_spot"), evf=int(self.cell("f_evf") > 0) if "f_evf" in S else 0, yaw=(self.cell("yaw") + 64) // 128 % 8,
                       flip=self.cell("f_flipu") if "f_flipu" in S else 0, eup=int(s32(d[S["lab_ey"] + k]) > 6000), wj=self.cell("yard_walljump") if "yard_walljump" in S else 0, dive=self.cell("yard_air_dive"), lance=self.cell("yard_lance"))
            dist = round(float(np.hypot(self.cell("px") - self.cell(f"e{k}_pos"), self.cell("pz") - s32(d[S[f"e{k}_pos"] + 1]))) / 65536, 2)
            if prev is not None:
                if cur["anim"] != prev["anim"] or cur["mv"] != prev["mv"]:
                    ev.append((f, f"anim {cur['anim']} mv {PMN[cur['mv']] if 0 <= cur['mv'] < len(PMN) else cur['mv']}"))
                if cur["stun"] > prev["stun"] or cur["ehp"] < prev["ehp"] or cur["eup"] > prev["eup"]:
                    ev.append((f, f"HIT {prev['ehp'] - cur['ehp']} stun {cur['stun']} at {dist} (his mv {PMN[cur['mv']] if 0 <= cur['mv'] < len(PMN) else cur['mv']}, anim {cur['anim']})"))
                    if pic_at is None and im is None: im = self.pic()
                if cur["hp"] < prev["hp"]:
                    ev.append((f, f"TAKEN {prev['hp'] - cur['hp']}"))
                    if opt.get("fights") and im is None and pic_at is None: im = self.pic()
                for key, word in (("est", "body st"), ("slow", "slow"), ("sty", "stance"), ("shots", "shots"), ("air", "air"), ("run", "run"),
                                  ("lock", "locked"), ("act", "body act"), ("ex", "execution"), ("spot", "spot"), ("evf", "evade"),
                                  ("yaw", "facing (eighths)"), ("flip", "flip"), ("eup", "body in the air"), ("wj", "wall jump"), ("dive", "dive"), ("lance", "lance")):
                    if cur[key] != prev[key]:
                        ev.append((f, f"{word} {prev[key]}->{cur[key]}  (he is {dist} off)"))
            if trace:
                print(f, hex(d[1]), "px", round(self.cell("px") / 65536, 2), "py", round(self.cell("f_py") / 65536, 2), cur, "x", round(self.cell("f_px") / 65536, 2) if "f_px" in S else "", flush=True)
            if pic_at is not None and f == pic_at:
                im = self.pic()
            prev = cur
        if im is None:
            im = self.pic()
        return ev, n, im


def main():
    a = sys.argv[1:]
    cart = a.pop(0)
    out = a[a.index("--pic") + 1] if "--pic" in a else None
    only = a[a.index("--only") + 1] if "--only" in a else None
    lab = Lab(cart)
    ims = []
    for g, (gname, moves) in enumerate(TU.GROUPS):
        for r, mv in enumerate(moves):
            if only and only.upper() not in mv[0].upper() and only.upper() != gname.upper():
                continue
            LOOPS = 3
            ev, n, im = lab.play(g, r, trace="--trace" in a, loops=LOOPS)
            per = n + 2                                             # (a loop: its frames, the END word, the first frame)
            tally = [[sum(1 for f, t in ev if w in t and f // per == i) for i in range(LOOPS)] for w in ("HIT", "TAKEN")]
            same = "the same every loop" if len(set(tally[0])) == 1 and len(set(tally[1])) == 1 else "LOOPS DIFFER"
            print(f"== {gname} / {mv[0]}  [{mv[1]}]  {n} frames: landed {tally[0]}, taken {tally[1]} -- {same}")
            for f, t in ev:
                if f // per == LOOPS - 1:
                    print(f"   {f % per:4d} {t}")
            ims.append(im[26:170, 124:284])
    if out and ims:
        from PIL import Image
        cols = 6
        while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
        sheet = np.concatenate([np.concatenate(ims[i:i + cols], 1) for i in range(0, len(ims), cols)], 0)
        Image.fromarray(sheet).resize((sheet.shape[1] * 2, sheet.shape[0] * 2), Image.NEAREST).save(out)


if __name__ == "__main__":
    main()
