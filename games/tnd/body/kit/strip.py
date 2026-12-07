"""THE BAKED CLIPS, MADE THE CART'S: the joint markers taken off (kept beside, for measuring), and every face given one of
two tones by the light on it (the look he chose), in place of the archive's many."""
import sys, pathlib, json, numpy as np
src, dst, tier = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), np.load(sys.argv[3])
dst.mkdir(parents=True, exist_ok=True)
NV, NF = len(tier["V"]), len(tier["F"]); NH = int(tier["NH"])
C = tier["C"].astype(float).copy()
ref = np.load(src / "boxer.npz")["C"][:NF].astype(float)
C[NF - NH:] = ref[NF - NH:]                                  # (the old head's own colours: its hair dark brown, from the bake)
# (the player, 2026-12-06: "make him a bit tanner like the reference picture, hes a lighter skin mexican": his skin, on
#  the body and the old head alike, from the generator's (196, 148, 110) to a warm light brown)
TAN = np.array((180.0, 124.0, 84.0))
skin = np.abs(C - np.array((196.0, 148.0, 110.0))).sum(1) < 30
C[skin] = TAN
F = tier["F"]
KEY = np.array((0.2, 0.3, 0.93)); KEY /= np.linalg.norm(KEY)
dark = (C.sum(1) < 150)[:, None]
def tones(V):
    T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]
    lit = (n @ KEY > 0.15)[:, None]
    return np.clip(np.where(lit, C, C * np.where(dark, 0.5, 0.6)), 0, 255).astype(np.uint8)
GRIP = tier["GRIP"] if "GRIP" in tier.files else None
GUN_OUT = ("gun", "gun_charged", "ga_", "gb_", "sg_", "gl_", "run_gun")   # the clips with the piece in his hand: the holster is empty
def holster(V):
    """the grip drawn shut into the holster's mouth (its own lower four corners), where the piece is in his hand"""
    V = V.copy(); g = GRIP
    low = g[np.argsort(V[0][g][:, 2])[:4]] if False else None
    for i in range(len(V)):
        c = V[i][g].mean(0); zmin = V[i][g][:, 2].min()
        base = V[i][g][V[i][g][:, 2] <= np.sort(V[i][g][:, 2])[3] + 1e-6].mean(0)
        V[i][g] = base
    return V
for f in ("boxer", "acro", "react", "gunbody", "moves", "falls", "strafebody", "runlean", "kicks"):
    z = np.load(src / f"{f}.npz"); out = {}
    for k in z.files:
        a = z[k]
        if k == "F": a = a[:NF]
        elif k == "C": a = C.astype(z[k].dtype)
        elif k.startswith("V_") and a.ndim == 3 and a.shape[1] > NV:
            a = np.clip(a[:, :NV], -1.995, 1.995)
            if GRIP is not None and k[2:].startswith(GUN_OUT): a = holster(a.astype(float)).astype(z[k].dtype)
        elif False: pass     # (the cart holds a vertex in 16 bits: 2 units; the handspring's toe was 2.01)
        elif k.startswith("S_") and a.ndim == 3 and a.shape[1] > NF and ("V_" + k[2:]) in z.files and z["V_" + k[2:]].shape[1] > NV:
            a = np.stack([tones(v) for v in (holster(z["V_" + k[2:]][:, :NV].astype(float)) if GRIP is not None and k[2:].startswith(GUN_OUT) else z["V_" + k[2:]][:, :NV].astype(float))]).astype(z[k].dtype)
        out[k] = a
    if f == "boxer" and "HAND_R" in tier.files: out["HAND_R"] = tier["HAND_R"]          # (the gun hand's own vertices: the cart puts the piece in it)
    np.savez_compressed(dst / f"{f}.npz", **out)
print("stripped to %d vertices, %d faces" % (NV, NF))
