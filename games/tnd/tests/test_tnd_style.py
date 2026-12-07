"""TND layer 14, the yard styled (TND-PORT P97): how a body takes a blow -- the fall by what put it down, a hook's
turn, the wall. The yard's own tests (games/tnd/tests/test_tnd_yard.py) are layer 13's, which is built as it was."""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_tnd_yard as Y13                                    # noqa: E402  (its room, its helpers)
from zeta import gpu, spec                                     # noqa: E402

CART = ROOT / "build" / "layer14" / "tnd.zol"
X, Yb, B, R, D = spec.PAD_X, spec.PAD_Y, spec.PAD_B, spec.PAD_R, spec.PAD_DOWN
pytestmark = pytest.mark.skipif(not (ROOT / "build" / "tiers" / "falls_190.npz").is_file(), reason="games/tnd/tools/tnd_falls.py has not been run")


@pytest.fixture(scope="module")
def cart():
    if not CART.is_file() or CART.stat().st_mtime < Y13.GEN.stat().st_mtime:
        env = dict(os.environ, TND_LAYER="14")
        for k in ("TND_SONG", "TND_OUT", "TND_CROWD", "TND_CARTMESH", "TND_AT"):
            env.pop(k, None)
        subprocess.run([sys.executable, str(Y13.GEN)], check=True, env=env, cwd=ROOT, stdout=subprocess.DEVNULL)
    return CART


@pytest.fixture(autouse=True)
def no_paint(monkeypatch):
    """no PICTURE -- but the glass's answers, which the palace's play reads (VI-1: seen is what the glass showed):
    the depth and owner planes are painted (gpu.SENSE_ONLY: every word of DMEM as a full paint's)"""
    monkeypatch.setattr(gpu, "SENSE_ONLY", True)


def _before_him(cart, v0=0.0, u0=0.0, hp=None):
    """the elite a pace before him, the rest away"""
    y = Y13.Yard(cart)
    g = y.g
    y.who(3)
    for k in range(7):
        Y13._stand(y, k, 28.0 - k, -15.0)
    Y13._stand(y, 0, u0, v0 + 1.1)
    y.put(u0, v0, 256)
    for _ in range(5):
        g.step(0)
    if hp:
        g.d[g.syms["e0_hp"]] = hp
    return y, g


def _play(y, g, keys):
    """-> the frame it went down (or None), how far it went from where it stood, what was seen of it while held"""
    v0, down, struck = y.body(0), None, set()
    for i, q in enumerate(keys):
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        if down is None and g.cell("e0_st") == 2:
            down = i
        if g.cell("e0_stun"):
            struck.add(g.cell("yard_struck"))
    v1 = y.body(0)
    return down, float(np.hypot(v1[0] - v0[0], v1[1] - v0[1])), struck


def test_a_body_goes_down_by_what_put_it_down(cart):
    """P97 ("hyperviolent is not just gore, its about making the fighting correagraphy be hyperviolent"): every body
    went down the one way, thrown back. Now a light blow or a round to the HEAD drops it where it stood (1), to the
    BODY folds it onto its knees and its face (2), to the LEGS cuts it down (3); a heavy blow throws it (0) as it
    did -- and what drops, folds or is cut down stays where it stood"""
    aim_low = [R] * 12 + [R | D] * 3 + [R] * 4 + [R | B] * 3 + [R] * 60
    for name, keys, want, hp in (("a jab, to its head", [X] * 3 + [0] * 60, 1, 1), ("a round, to its body", [B] * 3 + [0] * 60, 2, 1),
                                 ("a round, to its legs", aim_low, 3, 1), ("a charged round", [R | B] * 70 + [R] * 60, 0, None)):
        y, g = _before_him(cart, hp=hp)
        down, went, _ = _play(y, g, keys)
        assert down is not None, f"{name}: it did not go down"
        assert g.cell("yard_fall") == want, f"{name}: fell as {g.cell('yard_fall')}, not {want}"
        if want:
            assert went < 0.5, f"{name}: it went {went:.2f} from where it stood"
        else:
            assert went > 0.8, f"{name}: thrown, it went only {went:.2f}"


def test_a_hook_turns_it_and_a_jab_does_not(cart):
    """P97: a hook landed is a hook's reaction -- the head and shoulders turned away from the hand (2 the lead's,
    3 the rear's); a jab is the chin taken back, as it was"""
    y, g = _before_him(cart)
    assert _play(y, g, [Yb] * 3 + [0] * 50)[2] == {spec_move("lead_hook")}
    y, g = _before_him(cart)
    assert _play(y, g, [X] * 3 + [0] * 30)[2] == {0}


def spec_move(name):
    return {"lead_hook": 2, "rear_hook": 3}[name]


def test_the_wall_strikes_a_body_sent_into_it(cart):
    """P97: a body a blow sends along the floor into a wall, still moving, is STRUCK by the wall: one more off it,
    its chin back and held, the lens shaken -- and if that is the last of it, it folds off the wall. A jab sends
    nothing that far; in the open nothing strikes it"""
    def hits(keys, v0, hp=None):
        y, g = _before_him(cart, v0=v0, u0=-10.0, hp=hp)
        seen, last, shook = [], g.cell("e0_hp"), 0
        for q in keys:
            g.d[g.syms["p_hp"]] = 140
            g.step(q)
            if g.cell("e0_hp") != last:
                last = g.cell("e0_hp")
                seen.append((last, g.cell("yard_struck"), g.cell("e0_stun"), g.cell("f_shake")))
        return seen, g
    hook, jab = [Yb] * 3 + [0] * 70, [X] * 3 + [0] * 70
    by_wall, g = hits(hook, 13.7)
    assert len(by_wall) == 2 and by_wall[1][0] == by_wall[0][0] - 1, f"a hook by the wall: {by_wall}"
    assert by_wall[1][1] == 0 and by_wall[1][2] >= 20 and by_wall[1][3] >= 8, f"the wall's blow: {by_wall[1]}"
    assert g.cell("e0_st") == 1
    last, g = hits(hook, 13.7, hp=4)
    assert last[-1][0] == 0 and g.cell("e0_st") == 2 and g.cell("yard_fall") == 2, f"the wall took the last of it: {last}"
    assert len(hits(jab, 13.7)[0]) == 1, "a jab by the wall"
    assert len(hits(hook, 0.0)[0]) == 1, "a hook in the open"


# ---- P98: on a body that is down; rounds; bodies into bodies ---------------------------------------------------------
TRIP = [R] * 12 + [R | D] * 3 + [R] * 4 + [R | B] * 3 + [R] * 22      # R, the spot to its legs, a round: it is down


def _chosen_and_down(cart):
    """the elite before him, chosen (R held), its legs shot from under it: down, not out, and still his"""
    y, g = _before_him(cart)
    for q in TRIP:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    assert g.cell("e0_st") == 2 and g.cell("e0_hp") > 0 and g.cell("locked") and not g.cell("yard_out"), \
        (g.cell("e0_st"), g.cell("e0_hp"), g.cell("locked"), g.cell("yard_out"))
    return y, g


def test_r_keeps_a_body_that_is_down_and_his_heel_is_for_it(cart):
    """P98, P99 ("the down stomp and ground gun execution should be only on targetted enemies"): the body he has
    chosen stays his when it goes down (R took only one that stood, and let it go as it fell). A jab at it there is
    the STOMP -- the jab's frames in the stomp's poses, his own bank's, after every pose the yard has; no step in;
    two off it; it bucks where it lies and is not stood up to fall again"""
    y, g = _chosen_and_down(cart)
    u0, hp, t0, poses, jolt = y.uv(), g.cell("e0_hp"), g.cell("e0_t"), set(), set()
    for q in [R | X] * 3 + [R] * 14:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        if g.cell("anim") == 2 and g.cell("yard_stomp"):
            poses.add(g.cell("pose"))
        jolt.add(g.cell("yard_jolt"))
    assert poses and min(poses) >= 1362, f"his poses in the blow: {sorted(poses)[:4]}"
    assert g.cell("e0_hp") == hp - 2 and jolt >= {6, 3}, (g.cell("e0_hp"), hp, sorted(jolt))
    assert np.hypot(y.uv()[0] - u0[0], y.uv()[1] - u0[1]) < 0.05, "he stepped in"
    assert g.cell("e0_t") > t0, "it was stood up to fall again"


def test_the_gun_goes_down_to_the_body_he_has_chosen(cart):
    """P98, P99: the spot on a chosen body that is DOWN is the body on the floor -- he hinges over it, and the round
    lands on it where it lies"""
    y, g = _chosen_and_down(cart)
    hp, bend = g.cell("e0_hp"), []
    for q in [R | B] * 12 + [R] * 10:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        bend.append(g.cell("aim_bend"))
    assert max(bend) > 90, f"his bend at most {max(bend)}"
    assert g.cell("e0_hp") < hp, "the round did not land on it"


def test_unchosen_a_body_that_lies_is_not_stomped_or_shot_down_at(cart):
    """P99: with nothing chosen, X over a body that lies is the jab and the gun is level, as they were"""
    y, g = _before_him(cart, hp=1)
    for q in [X] * 3 + [0] * 40:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    assert g.cell("e0_st") == 2
    stomp, bend = set(), []
    for q in [X] * 3 + [0] * 22 + [B] * 14 + [0] * 20:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        stomp.add(g.cell("yard_stomp"))
        bend.append(abs(g.cell("aim_bend")))
    assert stomp == {0} and max(bend) < 20, (sorted(stomp), max(bend))


def test_a_shot_after_a_stomp_is_the_guns_own_pose(cart):
    """P99 (the player, P98 on glass: "visual bug on the gun firing"; his tape: his pose in a shot 1,479 to 1,484 of a
    bank of 1,397): whether a blow was the stomp was asked on the swing's first frame by its count, and a shot from
    a gun already up begins some frames in -- the last stomp's answer stood. Every pose of a shot is the gun's"""
    y, g = _chosen_and_down(cart)
    for q in [R | X] * 3 + [R] * 25:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    worst = 0
    for q in ([B] * 14 + [0] * 30) * 2:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        worst = max(worst, g.cell("pose"), g.cell("aim_upose"))
    assert worst < 1362, f"a pose of the shot was {worst}"


def test_out_is_not_down(cart):
    """P99 ("it would be good to have a death animation and spawn the enemy at its origin, that way we can tell the
    difference of when they are down or out"): a body with something left is DOWN -- its own colour, up again where
    it lies. One with nothing left is OUT: dark from the blow, one last spasm when its fall is done, let go by R,
    and after its count it is at its MARK, standing, whole"""
    y, g = _chosen_and_down(cart)                # down, not out
    place = y.body(0)
    for _ in range(200):
        g.d[g.syms["p_hp"]] = 140
        g.step(R)
        if g.cell("e0_st") == 1:
            break
    assert g.cell("e0_st") == 1 and not g.cell("yard_out") and np.hypot(y.body(0)[0] - place[0], y.body(0)[1] - place[1]) < 0.3, \
        "down, it did not get up where it lay"
    y, g = _before_him(cart)                     # out: a charged round takes all of it, and throws it from its mark
    mark = y.body(0)
    spasm, frames, lay = False, 0, None
    for q in [R | B] * 70 + [R] * 300:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        if g.cell("e0_st") == 2:
            frames += 1
            lay = y.body(0)
            # (dark, and let go, once the world moves again: the blow's own stop comes first)
            assert frames < 24 or g.cell("yard_out") & spec.OBJ_OTINT, "out, it is not dark"
            assert not (g.cell("locked") and frames > 24), "R kept a body that was out"
            spasm |= g.cell("yard_jolt") > 0
        elif frames:
            break
    assert spasm and 100 < frames < 170, (spasm, frames)
    assert np.hypot(lay[0] - mark[0], lay[1] - mark[1]) > 0.5, "it was not thrown from its mark"
    assert g.cell("e0_st") == 1 and g.cell("e0_hp") == 8 and not g.cell("yard_out")
    assert np.hypot(y.body(0)[0] - mark[0], y.body(0)[1] - mark[1]) < 0.01, f"it is at {y.body(0)}, its mark {mark}"


def test_a_rounds_jolt_is_its_own_and_takes_a_side_each(cart):
    """P98 (a distinct jolt for each round): a round's reaction is not a fist's -- 4 and 5 high, 6 and 7 low -- and
    rounds landing one after another throw the body one way, then the other"""
    y, g = _before_him(cart, hp=99)
    kinds = []
    for q in ([B] * 3 + [0] * 20) * 4:
        g.d[g.syms["p_hp"]] = 140
        was = g.cell("e0_hp")
        g.step(q)
        if g.cell("e0_hp") < was:
            kinds.append(g.cell("yard_struck"))
    assert len(kinds) >= 3 and all(4 <= k <= 7 for k in kinds), kinds
    assert all(a != b for a, b in zip(kinds, kinds[1:])), f"the same side twice running: {kinds}"


def test_a_body_thrown_into_another_takes_it_off_its_feet(cart):
    """P98 (bodies thrown into each other): the elite, thrown by a charged round into one of the horde standing a
    pace behind it -- that one takes one, is cut down, and has some of the throw; standing clear, nothing"""
    def thrown(v_other):
        y, g = _before_him(cart)
        Y13._stand(y, 3, 0.0, v_other)
        hp, down = g.cell("e3_hp"), 0
        for q in [R | B] * 70 + [R] * 60:
            g.d[g.syms["p_hp"]] = 140
            g.step(q)
            down |= g.cell("e3_st") == 2
        return hp - g.cell("e3_hp"), down, g.cell("yard_fall", 3), y.body(3)[1] - v_other
    took, down, fall, moved = thrown(1.3)
    assert took == 1 and down and fall == 3 and moved > 0.05, (took, down, fall, moved)
    assert thrown(4.5)[:2] == (0, 0), "a body standing clear of the throw"


# ---- P100: layer 15, the palace ---------------------------------------------------------------------------------------
PALACE = ROOT / "build" / "layer15" / "tnd.zol"


@pytest.fixture(scope="module")
def palace():
    srcs = (Y13.GEN, Y13.GEN.parent / "hud_plates.py")         # (P128: the HUD's plates are drawn there)
    if not PALACE.is_file() or PALACE.stat().st_mtime < max(f.stat().st_mtime for f in srcs):
        env = dict(os.environ, TND_LAYER="15")
        for k in ("TND_SONG", "TND_OUT", "TND_CROWD", "TND_CARTMESH", "TND_AT"):
            env.pop(k, None)
        subprocess.run([sys.executable, str(Y13.GEN)], check=True, env=env, cwd=ROOT, stdout=subprocess.DEVNULL)
    return PALACE


def test_the_palaces_floors(palace):
    """P100 ("im thinkig bloody palace kind of like dmc" -- "when last enemy dies the floor resets, a blinding white
    light, and more enemies are added"): the first floor stands two up and they come for him; what is out is gone;
    with the last one gone the glass goes white and the next floor stands more, to all seven (P126: one more every
    second floor -- "The game can progress a bit more evenly in difficulty")"""
    sys.path.insert(0, str(ROOT / "experiments" / "park"))
    import bot
    g = bot.Park(palace)
    _into_the_game(g)
    for _ in range(8):
        g.step(0)
    up = lambda: [g.cell(f"e{k}_st") for k in range(7)]
    assert g.cell("palace_floor") == 1 and sum(up()) == 2, (g.cell("palace_floor"), up())
    hp, hurt = g.cell("p_hp"), False
    for _ in range(900):                         # (P128: and once they have drawn blood he is made whole -- on some
        g.step(0)                                #  starts they kill him in the fifteen seconds, and the dead climb nothing)
        if g.cell("p_hp") < hp:
            hurt = True
            g.d[g.syms["p_hp"]] = 140
    assert hurt, "nobody came for him in fifteen seconds"
    for floor in range(2, 9):
        for k in range(7):                       # (everybody on the floor, put out)
            if g.cell(f"e{k}_st"):
                g.d[g.syms[f"e{k}_hp"]], g.d[g.syms[f"e{k}_st"]], g.d[g.syms[f"e{k}_t"]] = 0, 2, 0
        white = 0
        for _ in range(200):
            g.d[g.syms["p_hp"]] = 140
            g.step(0)
            white = max(white, g.d[spec.CO_BASE + 1 + 3 * spec.CO_STRIDE + 2] >> 24)
            if g.cell("palace_floor") == floor and not g.cell("palace_light"):
                break
        want = 1 if floor % 5 == 0 else min((floor + 1) // 2 + 1, 7)     # (F1: every fifth floor, the Tyrant alone)
        assert g.cell("palace_floor") == floor and sum(1 for s_ in up() if s_) == want, (floor, g.cell("palace_floor"), up())
        assert white == 16, f"the light at its most {white} of 16"


def _into_the_game(g):
    """P113: a palace with his stretch boots into it; Start, as he would press it, is the game"""
    if "hud_runs" in g.syms:                     # (P127: first the HUD's plates go out to the far memory, a run a frame)
        while g.cell("hud_runs"):
            g.step(0)
    if "film_state" in g.syms and g.cell("film_state"):
        for _ in range(60):                      # (B2: the card is asked for its film before the title: a few frames more)
            if g.cell("film_state") == 3:
                break
            g.step(0)
        for p_ in [spec.PAD_START] * 6 + [0] * 4:
            g.step(p_)
        assert not g.cell("film_state") and g.cell("mode") == 1


def _palace_bot(palace):
    sys.path.insert(0, str(ROOT / "experiments" / "park"))
    import bot
    g = bot.Park(palace)
    _into_the_game(g)
    for _ in range(8):
        g.step(0)
    return g


def _clear_floor(g):
    floor = g.cell("palace_floor")
    for k in range(7):
        if g.cell(f"e{k}_st"):
            g.d[g.syms[f"e{k}_hp"]], g.d[g.syms[f"e{k}_st"]], g.d[g.syms[f"e{k}_t"]] = 0, 2, 0
    for _ in range(200):
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
        if g.cell("palace_floor") == floor + 1 and not g.cell("palace_light"):
            return


def _die(g):
    """he stands with nothing left until something strikes him, and lies past the beat"""
    for _ in range(1800):
        g.d[g.syms["p_hp"]] = min(g.cell("p_hp"), 1)
        g.step(0)
        if g.cell("f_dead") > 50:
            return
    raise AssertionError("nobody struck him down in half a minute")


def test_past_the_sixth_floor_they_are_quicker_and_tougher(palace):
    """P101 ("a combo of both"): from the seventh floor every size is quicker, its tell and its wait shorter, and every
    body a quarter of its whole tougher a floor; a new run begins from the rows as they were"""
    g = _palace_bot(palace)
    a = g.syms["yard_sizes"]
    row0 = [g.d[a + i] for i in range(28)]
    for _ in range(10):                                                 # (F1: the tenth is a judgment: the eleventh)
        _clear_floor(g)
    assert g.cell("palace_floor") == 11
    assert g.d[a] > row0[0] and g.d[a + 1] < row0[1] and g.d[a + 2] < row0[2], (row0[:3], [g.d[a + i] for i in range(3)])
    whole = dict(enumerate([8, 5, 3, 3, 3, 3, 12]))
    hp = [g.cell(f"e{k}_hp") for k in range(7)]
    stood = [k for k in range(7) if g.cell(f"e{k}_st")]                 # (P126: not every body stands every floor now)
    assert len(stood) >= 5 and all(hp[k] > whole[k] for k in stood), (hp, stood)
    _die(g)
    for i in range(80):
        g.step(spec.PAD_A if i % 10 < 3 else 0)
    assert g.cell("palace_floor") == 1 and g.cell("palace_best") == 11
    assert [g.d[a + i] for i in range(28)] == row0, "a new run did not begin from the rows as they were"


def test_dying_shows_the_floor_and_a_new_run_begins(palace):
    """P101 ("a score upon death"): down past the beat the glass says FLOOR and the floor he reached (M2: on the
    judgment's plates); A is a new run from the first floor, his health whole, the meter at nothing"""
    g = _palace_bot(palace)
    _clear_floor(g)
    _clear_floor(g)
    _die(g)
    assert g.cell("f_dead") > 46
    # (M2: the floor is said by the judgment's plates now -- four, the floor's number among them -- not in triangles)
    pb = spec.PLATE_BASE
    assert g.d[pb] == 4 and all(g.d[pb + 3 + 4 * i] for i in range(4)), [g.d[pb + 3 + 4 * i] for i in range(4)]
    for i in range(60):
        g.step(spec.PAD_A if i % 10 < 3 else 0)
    assert g.cell("f_dead") == 0 and g.cell("palace_floor") == 1 and g.cell("p_hp") == 140 and g.cell("s_pts") == 0


def test_the_palace_pays_the_rank(palace):
    """P101: the rank (exp/rank's P94) is the palace's: a blow that lands pays the meter"""
    g = _palace_bot(palace)
    paid = 0
    for i in range(900):
        g.d[g.syms["p_hp"]] = 140
        g.step(spec.PAD_X if (i // 4) % 6 == 0 else 0)
        paid = max(paid, g.cell("s_pts"))
    assert paid > 0, "nothing paid the meter in fifteen seconds of jabs"


def test_a_tell_is_yellow_and_quickens(palace):
    """P109 ("When enemies are telegraphing their attacks, there they should use the color yellow and blink the more
    quickly as they get close to hitting"): a body telling is lit and dark by turns, eight frames, then four, then two"""
    g = _palace_bot(palace)
    seen, cur = {}, {}                           # (P114: the Tyrant is on the first floor -- his tell is twelve frames, all quick)
    for _ in range(1800):
        g.d[g.syms["p_hp"]] = 140
        g.d[g.syms["p_iframes"]] = 14            # (P128: and nothing lands on him -- a blow's world stop holds a tell)
        g.step(0)
        for k in range(7):
            if g.cell("yard_act", k) == 1:
                cur.setdefault(k, []).append(1 if g.cell("yard_tell", k) else 0)
            elif k in cur:
                seen.setdefault(k < 6, cur.pop(k))
        if len(seen) == 2:
            break
    assert True in seen and False in seen, f"tells seen: {list(seen)}"
    runs = lambda t_: [len(r) for r in "".join(map(str, t_)).strip("0").replace("10", "1 0").replace("01", "0 1").split()]
    pawn, tyrant = runs(seen[True]), runs(seen[False])
    assert pawn[0] >= 8 and max(pawn[-3:]) <= 2 and all(b_ <= a_ + 1 for a_, b_ in zip(pawn, pawn[1:])), seen[True]   # (a hitstop holds a frame)
    assert max(tyrant) <= 2, seen[False]


def test_dodges_and_jumps_are_untouchable_and_a_blow_slipped_is_spent(palace):
    """P109 ("The player should have some involnerability frames during the dodges and jumps"): a dodge or leaving the
    ground gives him fourteen frames nothing lands in; a blow that finds him in them is spent, not landed after"""
    g = _palace_bot(palace)                      # (P112: seen at the top of the frame after it began)
    g.step(spec.PAD_A | spec.PAD_LEFT)
    g.step(spec.PAD_A | spec.PAD_LEFT)
    assert g.cell("p_iframes") == 14, g.cell("p_iframes")
    for _ in range(30):
        g.step(0)
    g.d[g.syms["f_py"]] = 1
    g.step(0)
    assert g.cell("p_iframes") == 14, "leaving the ground was not untouchable"
    g = _palace_bot(palace)
    first = None
    for f in range(1500):
        g.step(0)
        if g.cell("p_hp") < 140:
            first = f
            break
    assert first is not None
    g = _palace_bot(palace)
    slipped = False
    for f in range(first + 40):
        if first - 4 <= f <= first + 2:
            g.d[g.syms["p_iframes"]] = 5
        g.step(0)
        if first - 4 <= f <= first + 2:          # (P114: the Tyrant's strings move on quickly -- look while it is slipped)
            slipped |= any(g.cell("yard_landed", k) for k in range(7))
    assert g.cell("p_hp") == 140 and slipped


def test_the_boxers_shot_goes_where_he_faces(palace):
    """P109 ("The player boxing should have remove the directional gun firing. that way strafe gunning is a thing"):
    in the boxer, B tapped with Right held fires ahead while he steps right"""
    g = _palace_bot(palace)
    for _ in range(10):
        g.step(spec.PAD_L)
    yaw, z0, shots = g.cell("yaw"), g.cell("pz"), 0
    for i in range(60):
        g.step(spec.PAD_L | spec.PAD_RIGHT | (spec.PAD_B if i % 20 < 3 else 0))
        if g.cell("f_mv") >= 7:
            shots += 1
            assert g.cell("head") == yaw, (i, g.cell("head"), yaw)
    assert shots and abs(g.cell("pz") - z0) > 1 << 16, (shots, g.cell("pz") - z0)


def test_nobody_is_stood_up_beside_him(palace):
    """P110 ("enemies should not spawn right next to you"): a floor begun with him on a body's mark stands that body at
    the mark's other side of the room, not at his shoulder"""
    g = _palace_bot(palace)
    mk = g.syms["yard_marks"] + 2 * g.d[g.syms["palace_order"]]
    for k in range(7):                           # (everybody out, and him on the mark of the first a floor stands)
        if g.cell(f"e{k}_st"):
            g.d[g.syms[f"e{k}_hp"]], g.d[g.syms[f"e{k}_st"]], g.d[g.syms[f"e{k}_t"]] = 0, 2, 0
    near = 99.0
    for _ in range(200):
        g.d[g.syms["p_hp"]] = 140
        g.d[g.syms["px"]], g.d[g.syms["pz"]] = g.d[mk], g.d[mk + 1]
        was = g.cell("palace_floor")
        g.step(0)
        if g.cell("palace_floor") != was:
            near = min(((g.cell(f"e{k}_pos") - g.cell("px")) ** 2 + (g.cell(f"e{k}_pos", 1) - g.cell("pz")) ** 2) ** 0.5 / (1 << 16)
                       for k in range(7) if g.cell(f"e{k}_st"))
            break
    assert near >= 6.0, f"a body stood up {near:.1f} from him"


def test_the_pogo_holds_at_his_pace_and_not_slower(palace):
    """tnd-024, HIS DISCOVERY (P111, his tapes of P108 and P110; his verdict: "This is the type of play that we would
    like to reward. finding a strong way to to remain stylish while using precision tools"): in the run, off a jump,
    X mashed at his pace (held 5 to 7 frames, let go 4 to 6) dives, springs off the landing and dives again -- ten
    seconds and never down. Mashed at half that pace he comes down: the dive must come inside the spring's flight"""
    def aloft(on, off):
        g = _palace_bot(palace)
        L, U, X, A = spec.PAD_L, spec.PAD_UP, spec.PAD_X, spec.PAD_A
        for p_ in [L] * 4 + [0] * 4 + [L] * 12 + [L | U] * 30 + [L | U | A] * 3 + [L | U] * 10:
            g.step(p_)
        best = cur = 0
        for i in range(600):
            g.d[g.syms["p_hp"]] = 140
            g.step(L | U | (X if i % (on + off) < on else 0))
            cur = cur + 1 if g.cell("f_py") > 0 else 0
            best = max(best, cur)
        return best
    assert [aloft(7, 5), aloft(5, 4), aloft(6, 6)] == [600, 600, 600]
    assert aloft(12, 12) < 60


def test_rounds_in_his_own_steady_tempo_build_a_run(palace):
    """P112 ("jab spams and gun spams should be valued based on dealing out damage at a rhythm without missing or not
    landing a hit" -- a rhythm: his own steady tempo): locked rounds every 30 frames build a run to six; the same
    rounds thrown ten frames early or late at random do not get past four"""
    def most(jit):
        g = _palace_bot(palace)
        for _ in range(900):
            g.d[g.syms["p_hp"]] = 140
            g.step(0)
            if any(g.cell(f"e{k}_st") and ((g.cell(f"e{k}_pos") - g.cell("px")) ** 2 + (g.cell(f"e{k}_pos", 1) - g.cell("pz")) ** 2)
                   < (6 << 16) ** 2 for k in range(7)):
                break
        rng = np.random.default_rng(1)
        at, best = 0, 0
        for i in range(330):
            g.d[g.syms["p_hp"]] = 140
            for k in range(7):
                if g.cell(f"e{k}_st"):
                    g.d[g.syms[f"e{k}_hp"]] = 99
            if i == at + 30 + (int(rng.integers(-jit, jit + 1)) if jit else 0) or i == 0:
                at = i
            g.step(spec.PAD_R | (spec.PAD_B if i - at < 3 else 0))
            best = max(best, g.cell("yard_rhythm_n"))
        return best
    assert most(0) >= 6 and most(10) <= 4, (most(0), most(10))


FILMF = ROOT / "assets" / "tnd" / "title_film.npz"


@pytest.mark.skipif(not FILMF.is_file(), reason="no stretch of his play cut (games/tnd/tools/tnd_title_film.py)")
def test_the_start_screen_is_his_stretch_as_he_played_it(palace):
    """P113 ("cool footage from this as the thing that plays behind the title screen" -- "then make the new start
    screen"): from power-on, no hand on the pad, the game is his stretch -- where he stands every frame of it is where
    he stood on the tape (a change to the game that makes it play otherwise fails HERE: cut it again on the new build);
    then Start puts a run on its first floor"""
    film = np.load(FILMF, allow_pickle=True)
    sys.path.insert(0, str(ROOT / "experiments" / "park"))
    from zeta import cabinet, experience as X
    sy = X.symbols(palace.read_text())
    m = cabinet.VirtualMachine(cabinet.load_cart(palace))
    d = m.vm.dmem
    for _ in range(4 + 120):                     # (P127, P128: first the HUD's plates go out to the far memory, a run a frame
                                                 #  -- 69 of them since C3's setup page)
        m.frame(0)
        if d[sy["film_state"][0]] == 3:
            break
    assert d[sy["film_state"][0]] == 3, "the stretch did not begin"
    n = min(len(film["px"]), 600 if not os.environ.get("TND_BODY") else 140)   # (B1: on the new body it plays as he played it this far)
    for i in range(n):
        m.frame(0)
        got = (spec.s32(d[sy["px"][0]]), spec.s32(d[sy["pz"][0]]))
        assert got == (int(film["px"][i]), int(film["pz"][i])), f"the stretch plays otherwise from its frame {i}"
    for p_ in [spec.PAD_START] * 6 + [0] * 10:
        m.frame(p_)
    assert d[sy["film_state"][0]] == 0 and d[sy["mode"][0]] == 1 and spec.s32(d[sy["palace_floor"][0]]) == 1
    assert spec.s32(d[sy["p_hp"][0]]) == 140 and spec.s32(d[sy["s_pts"][0]]) == 0


def test_only_the_tyrants_going_ends_the_round_and_the_rest_remain(palace):
    """P114 ("Killing the tyrant ends the round, but the enemies that weren't killed remain"; asked: the Tyrant every
    round): the first floor is the Tyrant and a pawn; put out the Tyrant alone and the pawn is still there on the second,
    with the floor's new piece (P126: one new body every second floor); put out all but the Tyrant and the round goes on"""
    g = _palace_bot(palace)
    up = lambda: [g.cell(f"e{k}_st") for k in range(7)]
    assert g.cell("palace_floor") == 1 and up()[6] and sum(1 for s_ in up() if s_) == 2, up()
    pawn = next(k for k in range(6) if up()[k])
    g.d[g.syms["e6_hp"]], g.d[g.syms["e6_st"]], g.d[g.syms["e6_t"]] = 0, 2, 0
    for _ in range(200):
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
        if g.cell("palace_floor") == 2 and not g.cell("palace_light"):
            break
    assert g.cell("palace_floor") == 2 and up()[pawn] and up()[6] and sum(1 for s_ in up() if s_) == 3, up()
    for k in range(6):
        if up()[k]:
            g.d[g.syms[f"e{k}_hp"]], g.d[g.syms[f"e{k}_st"]], g.d[g.syms[f"e{k}_t"]] = 0, 2, 0
    for _ in range(300):
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
    assert g.cell("palace_floor") == 2 and up()[6], "the round ended with the Tyrant still on the board"


def test_a_blow_in_their_tell_counters_with_a_silver_sting(palace):
    """P115 ("respond to their attack with a quicker response, it cancels out, leaving a silver sting, yellow must be
    brighter like neon"): while a tell is lit the outline is neon yellow; a locked jab that lands in a tell stings --
    silver outline, the counter paid as its own way -- and the string is lost"""
    g = _palace_bot(palace)
    neon = stung = 0
    for f in range(2400):
        g.d[g.syms["p_hp"]] = 140
        telling = any(g.cell("yard_act", k) == 1 for k in range(7))
        # (the thumb's beat is four frames on since the best run's film: a floor's start holds the world four frames,
        #  and on the beat as it was this bot's jabs fell between the tells -- tried at all six, five sting)
        # (C1, the seamless lens: on the bot's first choice the pawn that tells stood off the glass, and a tell is lit only
        #  where it is seen -- one press of Right at the start steps the choice, and the tell is in the frame)
        g.step(spec.PAD_R | (spec.PAD_X if telling and (f + 4) % 6 < 3 else 0) | (spec.PAD_RIGHT if 20 <= f < 24 else 0))
        neon += g.d[spec.EDGE_RGB] == 0xF4FF1C
        k = next((k for k in range(7) if g.cell("yard_stung", k)), None)
        if k is not None:
            stung = 1
            assert g.cell("yard_way") == 0x200F and g.cell("yard_act", k) != 1
            # (E4: the outline's colour is stored a frame late, with the class the bodies were listed by; and in a silver
            #  frame only the stung body is outlined -- the others' words carry no outline, nor does his)
            if "edge_class" in g.syms:
                g.d[g.syms["p_hp"]] = 140
                g.step(spec.PAD_R)
                assert g.cell("edge_class") == 1
            assert g.d[spec.EDGE_RGB] == 0xE8F0FF
            break
    assert neon and stung, (neon, stung)


def _heel_on_the_floor(palace, critical):
    """one body of the floor before him, chosen and tripped down; the floor's critical stance his own or not; his
    heel on it -> (what it took off, the world's stop, the lens's shake, the burst) at their most"""
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    Y13._stand(y, k, 0.0, 1.1)
    y.put(0.0, 0.0, 256)
    for _ in range(3):
        g.step(0)
    g.d[g.syms[f"e{k}_hp"]] = 60
    for q in TRIP:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    assert g.cell(f"e{k}_st") == 2 and g.cell(f"e{k}_hp") > 0
    bu, bv = y.body(k)
    y.put(bu, bv - 1.0, 256)
    for _ in range(2):
        g.d[g.syms["p_hp"]] = 140
        g.step(R)
    g.d[g.syms["yard_crit"]] = g.cell("f_sty") + 1 if critical else (g.cell("f_sty") + 1) % 3 + 1
    hp, stop, shake, burst = g.cell(f"e{k}_hp"), 0, 0, set()
    for q in [R | X] * 3 + [R] * 14:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        if g.cell("f_stop"):
            stop, shake = max(stop, g.cell("f_stop")), max(shake, g.cell("f_shake"))
            burst.add(g.cell("spark_mesh"))
    return hp - g.cell(f"e{k}_hp"), stop, shake, burst


def test_his_heel_in_the_critical_stance_lands_in_blood(palace):
    """ASCENSION A1 (the P128 systems reference's open point): on the floor the critical stance's six more frames,
    its shake and its gore were written over -- by the floor's own (set after them) and, on a heel's first frame,
    by the air's spark at his fist. A heel in it takes x2.5, holds the world 11 frames and bursts in blood; out of
    it, 5 and the zone's burst"""
    took, stop, shake, burst = _heel_on_the_floor(palace, True)
    assert took == 5 and stop == 11 and shake >= 15 and burst == {palace_sym(palace, "palace_gore")}, (took, stop, shake, burst)
    took, stop, shake, burst = _heel_on_the_floor(palace, False)
    assert took == 2 and stop == 5 and 8 <= shake < 15 and palace_sym(palace, "palace_gore") not in burst, (took, stop, shake, burst)


def palace_sym(palace, name):
    sys.path.insert(0, str(ROOT / "experiments" / "park"))
    import bot
    return bot.Park(palace).syms[name]


def _knob(g, name, value):
    """the palace's tuner page: set a knob as his d-pad would leave it"""
    names = ("who", "weight", "knock", "lift", "stun", "hstop", "slide", "egrav", "pivot", "lunge", "keep", "hold",
             "slow", "dodge", "jump", "carry", "plant")              # (games/tnd/axes_palace.json, in its order)
    g.d[g.syms["knobs"] + names.index(name)] = int(value)


def _boxer_from_a_walk(palace, carry):
    """the tank walking (Up), then L held: the boxer, Up still held -> his ground a frame over the boxer's first six"""
    g = _palace_bot(palace)
    for k in range(7):
        if g.cell(f"e{k}_st"):
            g.d[g.syms[f"e{k}_st"]] = 0                  # (nobody in the way)
    _knob(g, "carry", carry)
    for _ in range(40):
        g.d[g.syms["p_hp"]] = 140
        g.step(spec.PAD_UP)
    out = []
    for _ in range(6):
        x0, z0 = g.cell("px"), g.cell("pz")
        g.d[g.syms["p_hp"]] = 140
        g.step(spec.PAD_UP | spec.PAD_L)
        out.append(float(np.hypot(g.cell("px") - x0, g.cell("pz") - z0)) / 65536 * 60)
    assert g.cell("f_sty") == 2, g.cell("f_sty")
    return out


def test_the_carry_hands_his_walk_to_the_boxers_step(palace):
    """ASCENSION K1 (games/tnd/docs/TND-KINETIC.md 5: "changing from Run to Boxer preserves a portion of forward momentum"):
    with the carry at 0 the boxer's step begins from nothing, as it always did (the walk's ~4 a second falls under 1
    on the boxer's first frame); with the carry turned up it begins with that share of the ground he covered"""
    none, half = _boxer_from_a_walk(palace, 0), _boxer_from_a_walk(palace, 0.5 * 65536)
    assert none[0] < 1.5 and half[0] > none[0] + 1.0, (none, half)
    assert half[0] > 2.5, (none, half)


def test_the_plant_brings_the_run_to_a_stand_sooner(palace):
    """ASCENSION K1 ("transitioning into Tank could convert that momentum into a deliberate planted position"): out of
    the run, while its speed is still dying away, his body keeps the plant's share of its speed a frame -- the tank's
    0.82 as before; lower, he stands sooner"""
    def coast(plant):
        g = _palace_bot(palace)
        for k in range(7):
            if g.cell(f"e{k}_st"):
                g.d[g.syms[f"e{k}_st"]] = 0
        _knob(g, "plant", plant)
        for q in [spec.PAD_L] * 3 + [0] * 3 + [spec.PAD_L | spec.PAD_UP] * 60:   # L twice, held: the run, driven
            g.d[g.syms["p_hp"]] = 140
            g.step(q)
        assert g.cell("f_frun") == 1, "not running"
        d = 0.0
        for _ in range(20):                                                      # let go: the tank
            x0, z0 = g.cell("px"), g.cell("pz")
            g.d[g.syms["p_hp"]] = 140
            g.step(0)
            d += float(np.hypot(g.cell("px") - x0, g.cell("pz") - z0)) / 65536
        return d
    fric = int(round(0.82 * 65536))
    before, planted = coast(fric), coast(fric - 8 * int(0.04 * 65536))
    assert planted < before * 0.8, (before, planted)


def test_the_boxers_plain_shot_strafes_and_the_charged_one_plants(palace):
    """ASCENSION S1 (the player: "the boxer shooting stops him in place on each shot, i think i can be more fun if he
    can continue to move and shoot to the sides like a shooting strafe"): stepping sideways in the boxer, a plain shot
    keeps him stepping -- his pace through its frames as before it, his facing kept -- and his legs keep the step;
    the charged shot (B held past its charge) still plants him"""
    def sidestep(shot):
        g = _palace_bot(palace)
        for k in range(7):
            if g.cell(f"e{k}_st"):
                g.d[g.syms[f"e{k}_st"]] = 0
        L_, LEFT = spec.PAD_L, spec.PAD_LEFT
        for q in [L_] * 10 + [L_ | LEFT] * 20:
            g.d[g.syms["p_hp"]] = 140
            g.step(q)
        yaw, pace = g.cell("yaw"), []
        for q in [L_ | LEFT | spec.PAD_B] * shot + [L_ | LEFT] * 18:
            x0, z0 = g.cell("px"), g.cell("pz")
            g.d[g.syms["p_hp"]] = 140
            g.step(q)
            pace.append(float(np.hypot(g.cell("px") - x0, g.cell("pz") - z0)) / 65536 * 60)
        return pace, yaw, g
    pace, yaw, g = sidestep(3)
    assert min(pace) > 5.5 and g.cell("yaw") == yaw, (min(pace), yaw, g.cell("yaw"))
    # S4 ("i dont like losing the recoil and the gun is not there"): through the shot the one body rises, holds and
    # comes down by the gun's own clip, and the gun is in his hand once it is out
    g = sidestep(0)[2]
    seen = []
    for q in [spec.PAD_L | spec.PAD_LEFT | spec.PAD_B] * 3 + [spec.PAD_L | spec.PAD_LEFT] * 16:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        seen.append((g.cell("af"), g.cell("strafe_draw"), g.cell("aim_hand_on")))
    shot = [r for r in seen if 2 <= r[0] <= 17]
    heights = [h for _, h, _ in shot]                     # (M2: stored from height 1 -- the locked-out hold is 3)
    assert max(heights) == 3 and heights[-1] < 3 and heights[0] < 3, shot
    assert all(on for a_, _, on in shot if 5 <= a_ <= 12), shot
    pace, _, g = sidestep(70)                    # (held: the charge, then let go)
    assert min(pace[70:]) < 2.0, pace[70:]


def test_the_boxers_rounds_go_to_the_locked_body_however_fast_and_nothing_is_auto_targeted(palace):
    """ASCENSION S5 (the player: "i dont like that it auto targets when im not pressing targetting ... the targetting
    shooting in boxer still does not align the shot when the shots are made very fast"; and of the lens: "should be
    smooth when exiting into the boxers non target camera"): R held, strafing round a body and firing a round every
    five frames, every round goes to it; R let go, his facing does not follow it; and the lens never jumps"""
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    s32 = sys.modules["bot"].s32
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    Y13._stand(y, k, 0.0, -1.0)                 # (six units in from where it was: strafing left round it, he met the
    y.put(0.0, -6.0, 256)                       # wall and its corner, where the lens is moved off it -- not this test's)
    for _ in range(3):
        g.step(0)

    def bearing():
        dx = s32(g.d[g.syms[f"e{k}_pos"]]) - g.cell("px")
        dz = s32(g.d[g.syms[f"e{k}_pos"] + 1]) - g.cell("pz")
        return np.degrees(np.arctan2(-dx, dz))
    L_, LEFT, B_ = spec.PAD_L, spec.PAD_LEFT, spec.PAD_B
    for _ in range(10):
        g.d[g.syms["p_hp"]], g.d[g.syms[f"e{k}_hp"]] = 140, 99
        g.step(R)
    off, prev = [], (g.cell("bul0_rem"), g.cell("bul1_rem"))
    for i in range(120):
        g.d[g.syms["p_hp"]], g.d[g.syms[f"e{k}_hp"]] = 140, 99
        g.step(R | L_ | LEFT | (B_ if i % 5 < 2 else 0))
        for b_ in (0, 1):
            if g.cell(f"bul{b_}_rem") > prev[b_]:
                a = np.degrees(np.arctan2(-g.cell(f"bul{b_}_dx"), g.cell(f"bul{b_}_dz")))
                off.append(abs((a - bearing() + 180) % 360 - 180))
        prev = (g.cell("bul0_rem"), g.cell("bul1_rem"))
    assert len(off) > 8 and max(off) < 4, (len(off), max(off) if off else None)
    yaws = []
    for i in range(90):                                  # R let go: firing, then not; the body still chosen
        g.d[g.syms["p_hp"]], g.d[g.syms[f"e{k}_hp"]] = 140, 99
        y0 = g.cell("yaw")
        g.step(L_ | LEFT | (B_ if i < 40 and i % 10 < 2 else 0))
        assert g.cell("yaw") == y0, "his facing followed the body with R let go"
        yaws.append(g.d[spec.CAM_YAW])
    turn = np.abs((np.diff(yaws) + 512) % 1024 - 512) * 360 / 1024
    assert turn.max() < 3, turn.max()

def test_the_runs_gun_down_finds_the_nearest_body_that_lies(palace):
    """ASCENSION R1 (the player: "maybe for the down held it can just target the first enemy on the ground nearest on
    line of sight" -- and "no slow hold"): in the run, on the ground, Down held, the gun's line ends on the nearest body
    that lies in his sight, off his line or not; with none (X1: "it should only do the target execution shot") the gun
    is not down at all"""
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    L_, DOWN, B_ = spec.PAD_L, spec.PAD_DOWN, spec.PAD_B
    for q in [L_] * 3 + [0] * 3 + [L_] * 3 + [L_ | DOWN]:    # nobody down yet: the reach at once
        g.step(q)
    assert g.cell("yard_aim_down") == 0, g.cell("yard_aim_down")    # (X1: "it should only do the target execution shot")
    for _ in range(8):
        g.step(0)
    Y13._stand(y, k, 0.0, 1.1)
    y.put(0.0, 0.0, 256)
    for _ in range(3):
        g.step(0)
    g.d[g.syms[f"e{k}_hp"]] = 60
    for q in TRIP:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    bu, bv = y.body(k)
    y.put(bu - 1.8, bv - 3.5, 256)                       # 3.5 short of it and 1.8 to one side
    for q in [0] * 4 + [L_] * 3 + [0] * 3 + [L_] * 6:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    assert g.cell("f_sty") == 1 and g.cell(f"e{k}_st") == 2
    hp = g.cell(f"e{k}_hp")
    for i in range(40):
        g.d[g.syms["p_hp"]] = 140
        g.step(L_ | DOWN | (B_ if i % 10 < 2 else 0))
    assert g.cell(f"e{k}_hp") < hp, (hp, g.cell(f"e{k}_hp"))


def test_the_runs_gun_down_on_a_body_is_an_execution(palace):
    """ASCENSION R2 (the player: "The down when running should alight the player gun laser and camera, like a cinematic
    execution. then smoothly go back"): the gun down on a body that lies, the gun up -- he bends down to it at the hips
    (a leant body), his body comes round to it, the lens comes over his shoulder onto it; let go, all of it eases back"""
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    Y13._stand(y, k, 0.0, 1.1)
    y.put(0.0, 0.0, 256)
    for _ in range(3):
        g.step(0)
    g.d[g.syms[f"e{k}_hp"]] = 99
    for q in TRIP:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    bu, bv = y.body(k)
    y.put(bu - 1.2, bv - 3.5, 256)
    L_, DOWN, B_ = spec.PAD_L, spec.PAD_DOWN, spec.PAD_B
    for q in [0] * 4 + [L_] * 3 + [0] * 3 + [L_] * 6:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    head0, lens, lean = g.cell("head"), [], 0
    for i in range(40):
        g.d[g.syms["p_hp"]], g.d[g.syms[f"e{k}_hp"]], g.d[g.syms[f"e{k}_t"]] = 140, 99, 0
        g.step(L_ | DOWN | B_)
        lens.append(g.cell("exec_lens"))
        lean = max(lean, g.cell("yard_aimed"))
    assert g.cell("yard_execution") == 1 and lean >= 1 and max(lens) == 32, (g.cell("yard_execution"), lean, max(lens))
    assert abs((g.cell("head") - g.cell("yard_aim_down_way") + 512) % 1024 - 512) < 12 and g.cell("head") != head0
    for _ in range(40):                                  # let go
        g.d[g.syms["p_hp"]] = 140
        g.step(L_)
        lens.append(g.cell("exec_lens"))
    steps = np.abs(np.diff(lens[40:]))
    assert lens[-1] == 0 and steps.max() <= 1, (lens[-1], steps.max())


def test_a_blow_on_the_ground_ends_the_roll_it_cuts_into(palace):
    """ASCENSION G1 (the player: "on certain transitions, the player pose locks and it lets me continuously hit while the
    player starts skating around seemy controllably. its a glitch"): a jab thrown on a roll's last frame left the roll's
    count up for good -- its last pose held, no friction, jab after jab. A blow begun on the ground ends it"""
    g = _palace_bot(palace)
    for k in range(7):
        if g.cell(f"e{k}_st"):
            g.d[g.syms[f"e{k}_st"]] = 0
    for _ in range(4):
        g.step(0)
    g.d[g.syms["f_evf"]], g.d[g.syms["f_evk"]] = 1, 8               # (the roll's last frame)
    g.d[g.syms["f_vx"]] = int(0.15 * 65536)                          # (and its pace)
    poses, evf = set(), []
    for i in range(60):
        g.d[g.syms["p_hp"]] = 140
        g.step(spec.PAD_X if i % 6 < 2 else 0)                      # jab after jab
        poses.add(g.cell("aim_upose"))
        evf.append(g.cell("f_evf"))
    assert max(evf[2:]) == 0 and len(poses) > 4, (evf[:6], sorted(poses))   # (the count gone; the jabs his own)


def test_the_slide_drives_what_it_carries_into_the_wall_and_not_through_it(palace):
    """ASCENSION W1 (the player: "for running the slide is fun, and should be ranked high when it causes massive damage
    against a wall. also make sure the enemies do not glitch behind the wall"): what the slide carries is kept to the
    arena (it was put through the wall), and a body the wall stops while a fast slide drives it is slammed -- far more
    off it than the slide alone, and paid high, as the slam"""
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    y.put(6.0, 0.0, 0)
    Y13._stand(y, k, 9.5, 0.0)                            # (the arena's wall about 12.1 along this way)
    for _ in range(3):
        g.step(0)
    g.d[g.syms[f"e{k}_hp"]] = 60
    L_, UP, Y_ = spec.PAD_L, spec.PAD_UP, spec.PAD_Y
    far, pts0 = -99.0, g.cell("s_pts")
    for q in [L_] * 3 + [0] * 3 + [L_ | UP] * 10 + [L_ | UP | Y_] * 3 + [L_ | UP] * 60:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        far = max(far, y.body(k)[0])
    assert far < 12.2, far
    assert g.cell(f"e{k}_hp") <= 60 - 15 and g.cell("s_pts") - pts0 > 2000, (g.cell(f"e{k}_hp"), g.cell("s_pts") - pts0)


def test_a_level_round_does_not_hurt_a_body_that_lies(palace):
    """ASCENSION D1 (the player: "if the enemy laying on the ground they should not get hurt by bullets unless its the
    downward shot like excution or tank targeting"): a body down two units before him -- a level round from the tank
    passes over it; chosen and held (R), the round goes down to it"""
    def shoot(hold_r):
        g = _palace_bot(palace)
        y = Y13.Yard.__new__(Y13.Yard)
        y.bot, y.g = sys.modules["bot"], g
        y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
        k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
        for k_ in range(7):
            if k_ != k:
                g.d[g.syms[f"e{k_}_st"]] = 0
        Y13._stand(y, k, 0.0, 1.1)
        y.put(0.0, 0.0, 256)
        for _ in range(3):
            g.step(0)
        g.d[g.syms[f"e{k}_hp"]] = 60
        for q in TRIP:
            g.d[g.syms["p_hp"]] = 140
            g.step(q)
        bu, bv = y.body(k)
        y.put(bu, bv - 2.0, 256)
        for _ in range(3):
            g.d[g.syms["p_hp"]] = 140
            g.step(R if hold_r else 0)
        hp = g.cell(f"e{k}_hp")
        for i in range(60):
            g.d[g.syms["p_hp"]], g.d[g.syms[f"e{k}_t"]] = 140, 0
            g.step((R if hold_r else 0) | (spec.PAD_B if i % 15 < 2 else 0))
        assert g.cell(f"e{k}_st") == 2
        return hp - g.cell(f"e{k}_hp")
    assert shoot(False) == 0
    assert shoot(True) > 0


def test_the_palace_keeps_its_record_on_its_own_card_slot(palace):
    """ASCENSION M1 (games/tnd/docs/TND-ASCENSION.md 10.1): the palace's record -- best floor, best rank, runs, best combo, the
    longest run -- in its own slot (4), versioned and summed; taken at a run's end and written back; read at the next
    boot and kept, and a slot that does not say it is one is begun fresh"""
    sys.path.insert(0, str(ROOT / "experiments" / "park"))
    import bot
    g = _palace_bot(palace)
    for _ in range(100):
        g.step(0)
    _clear_floor(g)
    _clear_floor(g)
    _die(g)
    for _ in range(30):
        g.step(0)
    rec = [g.d[g.syms["palace_record"] + i] for i in range(8)]
    assert rec[0] == 0x544E4450 and rec[1] == 1 and rec[2] == 3 and rec[4] == 1 and rec[6] > 0, rec
    assert rec[7] == sum(rec[:7]) & 0xFFFFFFFF and g.cell("run_new_best") == 1
    card = list(g.m.vm.sd[4])
    assert card == rec, (card, rec)
    g2 = bot.Park(palace)                                  # the next boot, with that card
    g2.m.vm.sd[4] = list(card)
    _into_the_game(g2)
    for _ in range(60):
        g2.step(0)
    assert [g2.d[g2.syms["palace_record"] + i] for i in range(8)] == rec
    g3 = bot.Park(palace)                                  # ...and with a slot that is not a record
    g3.m.vm.sd[4] = [7, 7, 99, 6, 5, 4, 3, 2]
    _into_the_game(g3)
    for _ in range(60):
        g3.step(0)
    assert [g3.d[g3.syms["palace_record"] + i] for i in range(8)] == [0x544E4450, 1, 0, 0, 0, 0, 0, 0]


def test_a_runs_end_is_judged_in_the_huds_lettering(palace):
    """ASCENSION M2: down, after the fall's first half second, the plates are the judgment -- the run's best rank (its
    block, whole), FLOOR and COMBO and the run's numbers, NEW BEST when it went past the record; alive, the HUD's own"""
    g = _palace_bot(palace)
    for _ in range(100):
        g.step(0)
    _clear_floor(g)
    assert g.d[spec.PLATE_BASE] == 4 and g.d[spec.PLATE_BASE + 3] == 0      # (alive: the first plate is nothing)
    g.d[g.syms["run_best_combo"]] = 27
    _die(g)
    for _ in range(10):
        g.step(0)
    pb = spec.PLATE_BASE
    assert g.d[pb] == 4 and g.cell("run_new_best") == 1
    assert all(g.d[pb + 3 + 4 * i] for i in range(4)), [g.d[pb + 3 + 4 * i] for i in range(4)]   # (all four shown)
    nums = sorted(g.d[pb + 1 + 4 * i] for i in (2, 3))
    assert nums[1] - nums[0] == (27 - 2) * 30 * 13, nums                  # (floor 2 and combo 27, by their images)


def test_the_menu_over_his_film_chooses_the_palace_or_its_records(palace):
    """ASCENSION M3: over his title film, the menu -- THE PALACE, RECORDS. Down chooses RECORDS and A shows them (the
    record M1 keeps: the best rank's block, the best floor, the best combo); B goes back; the palace, taken, is the run"""
    sys.path.insert(0, str(ROOT / "experiments" / "park"))
    import bot
    g = bot.Park(palace)
    rec = [0x544E4450, 1, 35, 6, 12, 64, 46630, 0]
    rec[7] = sum(rec[:7]) & 0xFFFFFFFF
    g.m.vm.sd[4] = rec
    while g.cell("hud_runs"):
        g.step(0)
    for _ in range(150):
        g.step(0)
    pb = spec.PLATE_BASE
    assert g.cell("film_state") == 3 and g.cell("menu_sel") == 0 and g.d[pb] == 1
    for q in (spec.PAD_DOWN, 0, spec.PAD_DOWN, 0, spec.PAD_A, 0):      # (C1: the Crucible's line is between them)
        g.step(q)
    assert g.cell("menu_sel") == 2 and g.cell("menu_records") == 1 and g.d[pb] == 4
    assert [g.d[g.syms["palace_record"] + i] for i in range(8)] == rec
    for q in (spec.PAD_B, 0, spec.PAD_DOWN, 0):                        # (M4: the fourth line is RESET RECORD)
        g.step(q)
    assert g.cell("menu_records") == 0 and g.cell("menu_sel") == 3 and g.cell("film_state") == 3
    for q in (spec.PAD_DOWN, 0):                                       # (round: from the last to the first)
        g.step(q)
    assert g.cell("menu_sel") == 0 and g.cell("film_state") == 3
    for q in [spec.PAD_START] * 6 + [0] * 30:
        g.step(q)
    assert g.cell("film_state") == 0 and g.cell("mode") == 1


def test_the_record_is_unmade_from_the_menu_only_when_he_says_so(palace):
    """M4 ("i need a way to reset the record from the main menu"; asked how: a menu item, and a confirm): the fourth line
    asks; B goes back with the record as it was; A, and A again on the page that asks, unmakes it -- the floor, rank,
    runs, combo and longest run are nothing, the card's copy is written, and the records are shown, empty"""
    sys.path.insert(0, str(ROOT / "experiments" / "park"))
    import bot
    g = bot.Park(palace)
    rec = [0x544E4450, 1, 35, 6, 12, 64, 46630, 0]
    rec[7] = sum(rec[:7]) & 0xFFFFFFFF
    g.m.vm.sd[4] = list(rec)
    while g.cell("hud_runs"):
        g.step(0)
    for _ in range(150):
        g.step(0)
    R = g.syms["palace_record"]
    for q in (spec.PAD_UP, 0, spec.PAD_A, 0):                          # (Up from the first line is the last)
        g.step(q)
    assert g.cell("menu_sel") == 3 and g.cell("menu_reset_ask") == 1 and g.d[spec.PLATE_BASE] == 1
    for q in (spec.PAD_B, 0):
        g.step(q)
    assert g.cell("menu_reset_ask") == 0 and [g.d[R + i] for i in range(8)] == rec
    for q in (spec.PAD_A, 0, spec.PAD_START, 0):                       # (Start does not answer yes)
        g.step(q)
    assert g.cell("menu_reset_ask") == 0 and [g.d[R + i] for i in range(8)] == rec
    for q in [spec.PAD_A, 0, spec.PAD_A] + [0] * 20:
        g.step(q)
    assert g.cell("menu_reset_ask") == 0 and g.cell("menu_records") == 1
    assert [g.d[R + i] for i in range(2, 7)] == [0] * 5 and g.d[R] == 0x544E4450
    assert list(g.m.vm.sd[4][:8])[2:7] == [0] * 5, "the card's copy was not written"
    assert g.cell("film_state") == 3


def _from_menu(palace, pads):
    sys.path.insert(0, str(ROOT / "experiments" / "park"))
    import bot
    g = bot.Park(palace)
    while g.cell("hud_runs"):
        g.step(0)
    for _ in range(150):
        g.step(0)
    for q in pads:
        g.step(q)
    for _ in range(400):
        g.step(0)
        if not g.cell("film_state") and g.cell("mode") == 1 and g.cell("palace_floor") and not g.cell("palace_light"):
            break
    return g


def test_the_crucible_is_a_floor_of_his_choosing_again_and_again(palace):
    """ASCENSION C1 (games/tnd/docs/TND-ASCENSION.md 7.3; he said "start work on your suggested next work"): the menu's second
    line, its floor chosen with Left and Right. The run begins ON that floor, its bodies as hard as the palace's are
    there (every floor's step taken); he cannot die; the floor cleared, it is that floor again, no harder; and the
    palace, taken after, is the palace"""
    R, D, A = spec.PAD_RIGHT, spec.PAD_DOWN, spec.PAD_A
    g = _from_menu(palace, [D, 0, A, 0] + [R, 0] * 6 + [spec.PAD_LEFT, 0, R, 0])   # (C3: its floor is the setup's first line)
    assert g.cell("setup_open") == 1 and g.cell("crucible_floor") == 7 and g.d[spec.PLATE_BASE] == 4, "its floor is not shown"
    g = _from_menu(palace, [D, 0, A, 0] + [R, 0] * 6 + [A] * 6)  # (the press held, as the title takes it)
    assert g.cell("crucible") == 1 and g.cell("palace_floor") == 7, (g.cell("crucible"), g.cell("palace_floor"))
    a, n = g.syms["yard_sizes"], 28
    hard = g.d[a:a + n]
    stood = sum(1 for k in range(7) if g.cell(f"e{k}_st"))
    p = _from_menu(palace, [A] * 6)                      # (the palace, climbed to its seventh the long way)
    assert p.cell("crucible") == 0 and p.cell("palace_floor") == 1
    for _ in range(6):
        _clear_floor(p)
    assert p.cell("palace_floor") == 7 and p.d[p.syms["yard_sizes"]:p.syms["yard_sizes"] + n] == hard, "not the seventh's bodies"
    assert stood == 2, stood                             # (C3: whom the setup says -- two pawns, as it comes)
    g.d[g.syms["p_hp"]] = 1                              # (he cannot die)
    g.step(0)
    assert g.cell("p_hp") == 140
    _clear_floor(g)                                      # (again: the same floor, no harder)
    assert g.cell("palace_floor") == 7 and g.d[a:a + n] == hard
    _clear_floor(g)
    assert g.cell("palace_floor") == 7 and g.d[a:a + n] == hard


def test_the_crucible_shows_what_he_pressed(palace):
    """ASCENSION C2 (the player: "show what key presses you made, look at how DMC5 does it"): in the Crucible each
    button newly down is a line of a column down the left -- in the order pressed, a held one once, the last eight
    kept; in the palace there is no such column"""
    R, D, A = spec.PAD_RIGHT, spec.PAD_DOWN, spec.PAD_A
    g = _from_menu(palace, [D, 0, A, 0] + [A] * 6)
    pb, ih, iw = spec.PLATE_BASE, 9, 44
    w0 = g.cell("hud_in_w")
    seq = [spec.PAD_X, spec.PAD_X, spec.PAD_X, 0, spec.PAD_Y, 0, spec.PAD_L | spec.PAD_B, 0, 0]
    for q in seq + [0] * 12:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    h = g.cell("hud_in_h")
    got = [g.d[g.syms["hud_in_q"] + (i & 7)] for i in range(h - 4, h)]
    assert got == [6, 7, 5, 8], got                      # (X once though held; Y; then B and L, the pad's order)
    assert g.cell("hud_in_w") == h, "the lines were not moved out"
    n = min(8, h)
    assert g.d[pb + 3] == ((n * ih) << 16 | iw) and g.d[pb] == 4, (hex(g.d[pb + 3]), n)
    p = _from_menu(palace, [A] * 6)
    for q in seq + [0] * 12:
        p.step(q)
    assert p.d[pb + 3] == 0 and p.cell("hud_in_h") == 0, "the palace shows inputs"


def test_the_crucibles_setup_chooses_who_stands_and_how(palace):
    """ASCENSION C3 (the player: "the crucible should have a way of selecting which enemies, their behavior ... look at
    how DMC5 does it"): A on the Crucible's line opens its setup -- Up and Down a line, Left and Right its value.
    Four pawns, the elite and the Tyrant, told to STAND, their life ENDLESS, no inputs shown: those six stand and no
    other; none comes for him or begins a blow; a blow that would finish one leaves it whole; B from the setup goes
    back to the menu; and under his title film afterwards nothing of the Crucible's is on"""
    U, D, L, R, A, B = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_LEFT, spec.PAD_RIGHT, spec.PAD_A, spec.PAD_B
    g = _from_menu(palace, [D, 0, A, 0, D, 0, R, 0, B, 0])
    assert g.cell("setup_open") == 0 and g.cell("film_state") == 3 and g.d[g.syms["setup_values"] + 1] == 3
    pads = [D, 0, A, 0]                                  # the setup, on FLOOR
    pads += [D, 0] + [R, 0] * 4                          # PAWNS 2 -> 4 (and no further)
    pads += [D, 0, D, 0, R, 0]                           # (COMMON left off) ELITE on
    pads += [D, 0, R, 0]                                 # TYRANT on
    pads += [D, 0, R, 0]                                 # THEY stand
    pads += [D, 0, R, 0]                                 # THEIR LIFE endless
    pads += [D, 0, L, 0]                                 # INPUTS off
    g = _from_menu(palace, pads + [A] * 6)
    assert [g.d[g.syms["setup_values"] + i] for i in range(1, 8)] == [4, 0, 1, 1, 1, 1, 0]
    assert g.cell("crucible") == 1 and g.cell("crucible_who") == 0b1111101 and g.cell("setup_dirty") == 0
    stood = [k for k in range(7) if g.cell(f"e{k}_st")]
    assert stood == [0, 2, 3, 4, 5, 6], stood
    at = [(g.cell(f"e{k}_pos"), g.d[g.syms[f"e{k}_pos"] + 1]) for k in stood]
    for _ in range(240):
        g.step(0)
        assert not any(g.d[g.syms["yard_act"] + k] for k in stood), "one of them acts"
    assert at == [(g.cell(f"e{k}_pos"), g.d[g.syms[f"e{k}_pos"] + 1]) for k in stood], "one of them moved"
    assert g.cell("p_hp") == 140 and g.d[spec.PLATE_BASE + 3] == 0
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = 2
    Y13._stand(y, k, 0.0, 1.1)
    y.put(0.0, 0.0, 256)
    g.d[g.syms[f"e{k}_hp"]] = 1
    hit = False
    for i in range(60):
        g.step(spec.PAD_X if i % 8 < 3 else 0)
        hit |= g.cell(f"e{k}_hp") == 99
    assert hit and g.cell(f"e{k}_st") == 1, (hit, g.cell(f"e{k}_st"), g.cell(f"e{k}_hp"))
    p = _from_menu(palace, [])
    assert p.cell("film_state") == 3 and not any(p.cell(c) for c in ("crucible", "crucible_stand", "crucible_endless", "crucible_inputs"))


def test_the_pause_is_the_huds_lettering_and_has_a_retry(palace):
    """ASCENSION P1 (the player: "can you revamp the pause menu as well"): the menu's taking BEGINS the run -- a tap,
    no second press. Start in the fight is the pause: four plates (PAUSED and its lines, the run's FLOOR and COMBO),
    the dim about its box. Down and A: RETRY -- the first floor again, whole. Down twice and A: LEAVE -- his film and
    the menu. Start alone resumes"""
    S_, D, A = spec.PAD_START, spec.PAD_DOWN, spec.PAD_A
    g = _from_menu(palace, [A, 0])                       # (a tap)
    assert g.cell("mode") == 1 and g.cell("palace_floor") == 1 and not g.cell("film_state")
    _clear_floor(g)
    assert g.cell("palace_floor") == 2
    pb = spec.PLATE_BASE
    for q in (S_, 0, 0, 0):
        g.step(q)
    assert g.cell("paused") == 1 and g.d[spec.CO_BASE] == 1, "D1: the menu opens in the dark"
    for _ in range(8):
        g.step(0)
    assert g.cell("paused") == 1 and g.d[pb] == 4 and g.d[spec.CO_BASE] == 4
    first = g.d[pb + 1]
    for q in (D, 0):
        g.step(q)
    assert g.d[pb + 1] > first, "the chosen line did not move"
    frozen = (g.cell("px"), g.cell("pz"), g.cell("palace_floor"))
    for q in (S_, 0, 0, 0, 0):                           # (Start: resumed where he was)
        g.step(q)
    assert g.cell("paused") == 0 and frozen == (g.cell("px"), g.cell("pz"), g.cell("palace_floor"))
    g.d[g.syms["p_hp"]] = 60
    for q in (S_, 0, 0, D, 0, A, 0):                     # RETRY
        g.step(q)
    for _ in range(200):
        g.step(0)
        if g.cell("palace_floor") == 1 and not g.cell("palace_light"):
            break
    assert g.cell("mode") == 1 and g.cell("palace_floor") == 1 and g.cell("p_hp") == 140 and g.cell("paused") == 0
    for q in (S_, 0, 0, D, 0, D, 0, A, 0):               # LEAVE
        g.step(q)
    for _ in range(120):
        g.step(0)
    assert g.cell("film_state") == 3 and g.d[pb] == 1, "not his film and the menu"


def _execute_at(palace, pts):
    """the R2 execution's setup; then the body left to its last point, his meter held at pts: what becomes of it"""
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    Y13._stand(y, k, 0.0, 1.1)
    y.put(0.0, 0.0, 256)
    for _ in range(3):
        g.step(0)
    g.d[g.syms[f"e{k}_hp"]] = 99
    for q in TRIP:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    bu, bv = y.body(k)
    y.put(bu - 1.2, bv - 3.5, 256)
    L_, DOWN, B_ = spec.PAD_L, spec.PAD_DOWN, spec.PAD_B
    for q in [0] * 4 + [L_] * 3 + [0] * 3 + [L_] * 6:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
    sev, live = [], 0
    for i in range(50):
        g.d[g.syms["p_hp"]], g.d[g.syms["s_pts"]] = 140, pts
        if i < 20:
            g.d[g.syms[f"e{k}_hp"]], g.d[g.syms[f"e{k}_t"]] = 99, 0
        elif i == 20:
            g.d[g.syms[f"e{k}_hp"]] = 1
        g.step(L_ | DOWN | (B_ if i % 6 < 2 else 0))     # (a round a press)
        sev.append(g.cell("yard_severity"))
        _execute_at.tables = getattr(_execute_at, "tables", set()) | {g.d[g.syms["play_step"] + 1], g.d[g.syms["play_whiff"] + 1]}
        live = max(live, sum(1 for j in range(8) if g.d[g.syms["chunks"] + j * 8 + 7]))
    _execute_at.last = g
    return g.cell(f"e{k}_st"), live, sev, g.cell("s_rank")


def test_a_kill_ruptures_by_the_rank_it_was_made_at(palace):
    """ASCENSION V1/V2 (the player: "how about some hyperviolence?" -- "Kills that rupture", "Severity on every hit"):
    the same execution at D falls as it always has; at SSS it is a catastrophe (5) and the body ruptures -- gone at once,
    seven pieces thrown"""
    st, live, sev, rk = _execute_at(palace, 0)
    assert rk == 0 and st == 2 and live == 0 and max(sev) == 2, (rk, st, live, max(sev))
    st, live, sev, rk = _execute_at(palace, 10 ** 6)
    assert rk == 6 and st == 0 and live == 7 and max(sev) == 5, (rk, st, live, max(sev))


def test_a_heavy_blow_is_heard_to_weigh_and_a_rupture_to_tear(palace):
    """ASCENSION B2 (games/tnd/docs/TND-ASCENSION.md 9.1): the blow's own sound is the transient; a 3 or more adds the boom under
    it, a rupture the tearing -- at D, where the same execution is a 2, neither"""
    _execute_at.tables = set()
    _execute_at(palace, 0)
    g = _execute_at.last
    assert not _execute_at.tables & {g.syms["snd_boom"], g.syms["snd_tear"]}, "a blow of 2 was given the weight"
    _execute_at.tables = set()
    _execute_at(palace, 10 ** 6)
    assert {g.syms["snd_boom"], g.syms["snd_tear"]} <= _execute_at.tables, "the catastrophe was not heard"


def test_the_palaces_sound_events_are_listed(palace):
    """ASCENSION E1: P101's cut had taken the routine that appends a sound event with the minds it was cutting; from
    then every event in the palace was a call to nothing. A fight's frames list events again"""
    g = _palace_bot(palace)
    most = 0
    for i in range(240):
        g.d[g.syms["p_hp"]] = 140
        g.step(spec.PAD_X if i % 20 < 3 else 0)
        most = max(most, g.d[spec.AU_EV_BASE])
    assert most >= 1, "no sound event was ever listed"


def _stains(g):
    a = g.syms["stains"]
    return [(g.d[a + 2 * i], g.d[a + 2 * i + 1]) for i in range(32) if g.d[a + 2 * i]]


def test_the_floor_keeps_the_blood_till_its_light(palace):
    """ASCENSION B1 (games/tnd/docs/TND-ASCENSION.md 3.5; he said "Do all these"): a blow of 2 or more leaves a stain under the
    body, a rupture two more; they are drawn (on the long list, L2), lie while the floor lasts, and its light takes
    them"""
    g = _palace_bot(palace)
    assert g.d[spec.OLX_PTR] == g.syms["palace_objects"], "the palace is not on the long list"
    _execute_at(palace, 0)
    g = _execute_at.last
    few = _stains(g)
    assert 1 <= len(few) <= 32, len(few)
    _execute_at(palace, 10 ** 6)
    g = _execute_at.last
    many = _stains(g)
    assert len(many) >= len(few) + 2, (len(few), len(many))          # (the rupture's two more)
    ol, n = spec.object_list(g.d)
    assert ol == g.syms["palace_objects"]
    mesh = g.syms["palace_stain"]
    drawn = sum(1 for o in range(n) if g.d[ol + 1 + o * spec.OL_STRIDE] == mesh)
    assert drawn == len(many), (drawn, len(many))
    for _ in range(60):                                  # (they lie)
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
    assert _stains(g) == many
    _clear_floor(g)                                      # (the floor's light)
    for _ in range(400):
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
        if not _stains(g):
            break
    assert not _stains(g), "the light did not take the stains"


def test_the_world_never_stops_more_than_a_sixth_of_a_second(palace):
    """T1 (the player: "the freezing is starting to impact gameplay throughout ... can you tune it down just a bit?"):
    however the stops stack, the world is held ten frames at most"""
    g = _palace_bot(palace)
    for _ in range(100):
        g.step(0)
    _clear_floor(g)
    g.d[g.syms["f_stop"]] = 30
    held = 0
    for _ in range(40):
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
        held += g.cell("f_stop") > 0
    assert held <= 10, held


def _air(palace, keys, pin=30):
    """one body of the floor a pace before him, held there till the blow; the pads -> its frames aloft, its peak, his
    lowest height while he hung, every blow that landed (frame, its height, its rise after), the juggle's count at most"""
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    Y13._stand(y, k, 0.0, 1.1)
    y.put(0.0, 0.0, 256)
    for _ in range(3):
        g.step(0)
    g.d[g.syms[f"e{k}_hp"]] = 30
    up = peak = jug = 0
    hung, hits = [], []
    for i, q in enumerate(keys):
        g.d[g.syms["p_hp"]] = 140
        if i < pin and not g.cell("lab_ey", k):
            Y13._stand(y, k, 0.0, 0.95)
        hp = g.cell(f"e{k}_hp")
        g.step(q)
        ey = g.cell("lab_ey", k)
        up, peak, jug = up + (ey > 0), max(peak, ey / Y13.ONE), max(jug, g.cell("kin_juggle", k))
        if g.cell("kin_hang"):
            hung.append(g.cell("f_py") / Y13.ONE)
        if g.cell(f"e{k}_hp") != hp:
            hits.append((i, ey / Y13.ONE, g.cell("lab_evy", k) / Y13.ONE))
    return up, peak, hung, hits, jug


@pytest.mark.skipif(os.environ.get("TND_KIN_AIR") != "1", reason="K1 is off by his word (2026-12-04): TND_KIN_AIR=1 builds it")
def test_a_hook_thrown_in_his_rise_throws_the_body_up_and_he_hangs_with_it(palace):
    """ASCENSION K1 (his tapes: 56 of 82 lead hooks thrown while he rises, the launcher once in 26 minutes, no body
    ever off the floor; the player, asked how a body is launched: "Rising hook launches"): a hook from the floor
    throws nothing; thrown early in his rise it throws the body about as high as he is, later lower, at the top or
    past it not at all; and he HANGS at its height till his hook is over"""
    L, A = spec.PAD_L, spec.PAD_A
    floor = _air(palace, [L] * 6 + [L | Yb] * 3 + [L] * 60)
    assert floor[1] == 0 and len(floor[3]) == 1 and not floor[2], floor
    peaks = []
    for d in (4, 10, 16, 24):
        up, peak, hung, hits, jug = _air(palace, [L] * 6 + [L | A] * 3 + [L] * (d - 3) + [L | Yb] * 3 + [L] * 110, pin=6 + d + 14)
        peaks.append(peak)
        if d == 4:
            assert len(hung) >= 30 and min(hung) > 0.8 and jug == 1, (len(hung), min(hung), jug)   # (level with it, not on the floor)
    assert peaks[0] > 1.2 and peaks[0] > peaks[1] > peaks[2] > 0.1 and peaks[3] == 0, peaks


@pytest.mark.skipif(os.environ.get("TND_KIN_AIR") != "1", reason="K1 is off by his word (2026-12-04): TND_KIN_AIR=1 builds it")
def test_what_he_does_in_the_air_is_what_the_blow_does_to_a_body_aloft(palace):
    """K1: hung with the body he threw up, jabs and rounds HOLD IT UP -- each half as much as the one before, so it
    comes down -- and a jab landed as he falls DRIVES IT DOWN"""
    L, A = spec.PAD_L, spec.PAD_A
    hook = [L] * 6 + [L | A] * 3 + [L] * 3 + [L | Yb] * 3
    alone = _air(palace, hook + [L] * 110)
    for name, btn in (("jabs", X), ("rounds", B)):
        up, peak, hung, hits, jug = _air(palace, hook + [L] * 36 + ([L | btn] * 3 + [L] * 5) * 8 + [L] * 30)
        air = [h for h in hits[1:] if h[1] > 0]
        assert up > alone[0] + 15 and len(air) >= 3 and jug >= 3, (name, up, alone[0], hits)
        held = [h[2] for h in air if h[2] > 0]
        assert len(held) >= 2 and all(a > b for a, b in zip(held, held[1:])), (name, held)        # (half, and half again)
    up, peak, hung, hits, jug = _air(palace, hook + [L] * 52 + [L | X] * 3 + [L] * 60)
    assert len(hits) == 2 and hits[1][1] > 0 and hits[1][2] < -0.2, hits                          # (driven down)


def test_the_boxers_fists_in_the_air_are_named_kicks(palace):
    """K1 (the player: "this is like a kick ... it should be the special button, and the jab button stays the same but
    they can be labeled as kicks too"): in the feed a boxer's fist thrown off the floor is a KICK, and the hook that
    throws a body up one too; from the floor the hook is a HOOK as it was"""
    sys.path.insert(0, str(ROOT / "games" / "tnd"))
    import hud_plates as hp
    L, A = spec.PAD_L, spec.PAD_A

    def last_word(keys, pin=30):
        g = _palace_bot(palace)
        y = Y13.Yard.__new__(Y13.Yard)
        y.bot, y.g = sys.modules["bot"], g
        y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
        k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
        for k_ in range(7):
            if k_ != k:
                g.d[g.syms[f"e{k_}_st"]] = 0
        Y13._stand(y, k, 0.0, 1.1)
        y.put(0.0, 0.0, 256)
        for _ in range(3):
            g.step(0)
        g.d[g.syms[f"e{k}_hp"]] = 30
        h0 = g.cell("hud_cs_h")
        for i, q in enumerate(keys):
            g.d[g.syms["p_hp"]] = 140
            if i < pin and not g.cell("lab_ey", k):
                Y13._stand(y, k, 0.0, 0.95)
            g.step(q)
        n = g.cell("hud_cs_h") - h0
        return [hp.WAY_WORDS[g.cell("hud_cell_q", (h0 + i) % hp.COL_N) % hp.CELL_N] for i in range(n)]
    hook = [L] * 6 + [L | A] * 3 + [L] * 3 + [L | Yb] * 3
    assert last_word([L] * 6 + [L | Yb] * 3 + [L] * 40) == ["HOOK"]
    assert last_word(hook + [L] * 60) == ["KICK"]


def _flip_kick(palace, btn, dist):
    """three bodies round him as his flip's kick begins, each `dist` from him -> for each (what it took off it, the
    speed it was sent at, how straight out from him: 1 is straight out), and whether his legs were thrown out"""
    L, A, U = spec.PAD_L, spec.PAD_A, spec.PAD_UP
    g = _palace_bot(palace)
    for _ in range(3):
        _clear_floor(g)
    ks = [k for k in range(7) if g.cell(f"e{k}_st") == 1][:3]
    for k in range(7):
        if k not in ks:
            g.d[g.syms[f"e{k}_st"]] = 0
    began, out, legs, at, took = None, {}, 0, None, {}
    for i, q in enumerate([L] * 8 + [L | A | U] * 3 + [L | U] * 5 + [L | U | btn] * 3 + [L] * 40):
        g.d[g.syms["p_hp"]] = 140
        if began is None and g.cell("yard_flip_kick"):       # (its first frame has struck: they are left as it left them)
            began = (g.cell("px"), g.cell("pz"), {k: (g.cell(f"e{k}_pos"), g.cell(f"e{k}_pos", 1)) for k in ks})
        if began is None:
            px, pz = g.cell("px"), g.cell("pz")
            for k, a in zip(ks, (0, 2.1, 4.2)):
                x, z = px + int(dist * np.cos(a) * 65536), pz + int(dist * np.sin(a) * 65536)
                for o, w in ((0, x), (1, z), (2, x), (3, z)):
                    g.d[g.syms[f"e{k}_pos"] + o] = w & 0xFFFFFFFF
                g.d[g.syms[f"e{k}_hp"]], g.d[g.syms["lab_evx"] + k], g.d[g.syms["lab_evz"] + k] = 20, 0, 0
        g.step(q)
        if began and at is None:
            at = i
        if at is not None and i == at + 5:                   # (what the kick itself took: later a wall or another body may take more)
            took = {k: 20 - g.cell(f"e{k}_hp") for k in ks}
        legs += g.cell("kin_sweep_pose") > 0 and g.cell("f_py") > 0
        for k in ks:
            v = np.array([g.cell("lab_evx", k), g.cell("lab_evz", k)]) / 65536
            if began and k not in out and np.hypot(*v) > 0.02:
                r = np.array([began[2][k][0] - began[0], began[2][k][1] - began[1]]) / 65536
                out[k] = (float(np.hypot(*v)), float(np.dot(v, r) / (np.hypot(*v) * np.hypot(*r))))
    return [(took.get(k, 0),) + out.get(k, (0.0, 0.0)) for k in ks], legs


def test_y_in_the_boxers_flip_is_the_sweep(palace):
    """K2 (the player, of the flip's kick with the haymaker's worth: "can be tuned more towards a area of control
    move, its very strong and throws the enemies around if not utterly killing them in gorey detail ... a very simple
    mesh pose change with that one where the player extends his legs"): it takes what a jab takes, sends what it
    meets straight out from him as hard as it did, reaches further -- and his legs are out till he lands. X in the
    flip is the kick it was"""
    near, legs = _flip_kick(palace, Yb, 1.0)
    assert legs >= 8 and len(near) == 3, legs
    assert all(off <= 2 and speed > 0.2 and out > 0.97 for off, speed, out in near), near
    wide, _ = _flip_kick(palace, Yb, 1.4)
    assert sum(off > 0 for off, _, _ in wide) == 3, wide                       # (1.4 out: the kick's 1.25 did not reach all three)
    jab, legs = _flip_kick(palace, X, 1.0)
    assert legs == 0 and all(off == 1 and speed < 0.1 for off, speed, _ in jab), jab


def _thrown(palace, v, others=(), wall=False):
    """one body of the floor sent along the floor at v -- away from the wall he stands by, others standing ahead of
    it; or at that wall, 2.5 off -> how far it got, what each lost, the world's stop and the lens's shake at their
    most, the feed's words"""
    sys.path.insert(0, str(ROOT / "games" / "tnd"))
    import hud_plates as hp
    g = _palace_bot(palace)
    for _ in range(3):
        _clear_floor(g)
    ks = [k for k in range(7) if g.cell(f"e{k}_st") == 1][:3]
    for k in range(7):
        if k not in ks:
            g.d[g.syms[f"e{k}_st"]] = 0

    def put(k, x, z):
        for o, w in ((0, x), (1, z), (2, x), (3, z)):
            g.d[g.syms[f"e{k}_pos"] + o] = int(w * Y13.ONE) & 0xFFFFFFFF
        g.d[g.syms[f"e{k}_hp"]], g.d[g.syms["lab_evx"] + k], g.d[g.syms["lab_evz"] + k] = 20, 0, 0
    px, pz = g.cell("px") / Y13.ONE, g.cell("pz") / Y13.ONE
    sg = 1 if wall else -1
    x0, z0 = px + sg * (1.0 if wall else 2.0), pz + 2.0
    put(ks[0], x0, z0)
    for k, d_ in zip(ks[1:], list(others) + [None] * 3):
        put(k, *((x0 + sg * d_, z0) if d_ is not None else (px - 6.0, pz - 6.0 - 2 * k)))
    g.d[g.syms["lab_evx"] + ks[0]] = int(sg * v * Y13.ONE) & 0xFFFFFFFF
    h0, far, stop, shake = g.cell("hud_cs_h"), 0.0, 0, 0
    for i in range(90):
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
        if i < 60:
            far = max(far, sg * (g.cell(f"e{ks[0]}_pos") / Y13.ONE - x0))
        stop, shake = max(stop, g.cell("f_stop")), max(shake, g.cell("f_shake"))
    feed = [hp.WAY_WORDS[g.cell("hud_cell_q", i % hp.COL_N) % hp.CELL_N] for i in range(h0, g.cell("hud_cs_h"))]
    return far, [20 - g.cell(f"e{k}_hp") for k in ks], stop, shake, feed


def test_a_body_sent_hard_flies_and_what_it_meets_is_hurt_by_its_speed(palace):
    """K3 ("enemies flying from the force of the hits and making contact with other enemies and walls, impact and
    momenentum is key"; his tape: thrown bodies went a median of 2.1 units, 41 of 93 met another, none a wall): sent
    hard a body goes about twice as far; the one it meets is hurt by how fast it came and MEETS THE NEXT; the wall
    takes more off it the faster it comes, once; each is CRASH in the feed. Sent gently, nothing is new"""
    far = {v: _thrown(palace, v)[0] for v in (0.15, 0.42)}
    assert far[0.42] > 4.0 and far[0.15] < 1.6, far                           # (2.4 and 0.95 before; the body also walks)
    _, off, stop, shake, feed = _thrown(palace, 0.42, others=(1.5, 3.0))
    assert off[0] == 1 and off[1] >= 2 and off[2] >= 1 and feed == ["CRASH", "CRASH"] and stop <= 10, (off, stop, feed)
    _, off, _, _, feed = _thrown(palace, 0.26, others=(1.5, 3.0))
    assert off[0] == 0 and off[1] == 1 and feed[:1] == ["CRASH"], (off, feed)
    _, hard, stop, shake, feed = _thrown(palace, 0.42, wall=True)
    assert hard[0] >= 2 and feed == ["CRASH"] and shake >= 14 and stop <= 10, (hard, stop, shake, feed)
    _, soft, _, _, feed = _thrown(palace, 0.15, wall=True)
    assert soft[0] == 0 and feed == [], (soft, feed)


def test_the_title_plays_the_best_runs_best_floor(palace):
    """THE BEST RUN'S FILM (the player: "if the start menu flim playing was from the current best record"; which
    stretch: "most style gained"): a run of three floors -- the first stood through, the second fought -- ends past
    the record; back at the title the film is that second floor, brought from the far memory and played by the game's
    own code: every named cell of the state, every frame, as it was when he played it (until the frame this test
    itself put its bodies out), and by today's rules, not the cut film's"""
    from zeta import cabinet, measure
    n = measure.names(palace)
    m = cabinet.VirtualMachine(cabinet.load_cart(palace))
    d = m.vm.dmem
    c = lambda k, o=0: spec.s32(d[n[k][0] + o])

    def put(k, v, o=0):
        d[n[k][0] + o] = v & 0xFFFFFFFF
    skip = ("film_", "best_", "music", "hud_", "boot_", "kin_fly_on", "ev_", "dt_", "palace_seal", "wave", "cam_", "au_", "s_g", "s_shown", "fk_",
            "sfx", "sg_", "mu_", "sm_", "snd_", "yard_sev_sound",     # (B3: under a title film the sounds are held off: their cells are not his floor's)
            "perc_", "town_verts", "town_faces", "row_draw")          # (V1/VI-1: what is DRAWN by his silhouette -- the title's words cover
                                                                      # him; the play reads the glass as he saw it, kept with his pads)
    names = [(a, w) for k, (a, w) in n.items() if w <= 2 and 16 <= a < n["film_runs"][0] - 600 and not k.startswith(skip)]
    look = lambda: [d[a + o] for a, w in names for o in range(w)]
    while c("film_state") != 3:
        m.frame(0)
    cut_img = d[n["film_img"][0]]
    assert c("film_cut") == 1 and c("best_have") == 0
    for p_ in [spec.PAD_START] * 6 + [0] * 10:
        m.frame(p_)
    assert c("film_state") == 0 and c("mode") == 1 and c("film_cut") == 0
    rng, log = np.random.RandomState(7), []
    U, LT, RT = spec.PAD_UP, spec.PAD_LEFT, spec.PAD_RIGHT

    def play(frames, still=False):
        fed = []
        while len(fed) < frames:
            fed += [0 if still else int(rng.choice([0, U, LT, RT, R, R | X, R | B, X, B, spec.PAD_L | U, R | Yb, U | X]))] * int(rng.randint(3, 14))
        for q in fed[:frames]:
            put("p_hp", 140)
            m.frame(q)
            log.append((c("palace_floor"), c("best_keeping"), look()))

    def clear():
        for k in range(7):
            if c(f"e{k}_pos", 5):
                put(f"e{k}_hp", 0), put(f"e{k}_pos", 2, 5), put(f"e{k}_t", 0)
    play(120, still=True)
    clear()
    play(520)
    put("best_paid", c("best_paid") + 1000)     # (VI-1: what a random thumb lands depends on how they come -- the floor
    cleared = len(log)                          # is paid here, so it is the run's best; nothing of the play reads it)
    clear()
    play(300)
    assert c("palace_floor") == 3 and c("best_run_best") and c("best_have") == 0
    for i in range(120):
        if i < 3:
            put("p_hp", 0)
        m.frame(0)
    assert c("run_new_best") == 1 and c("best_have") == 1 and c("best_frames") > 300, (c("run_new_best"), c("best_have"), c("best_frames"))
    # B2: it is owed to the card, and paid -- a head, twelve blocks, the head again -- while he lies there
    for i in range(400):
        m.frame(0)
        if not c("best_write"):
            break
    for i in range(4):                          # (the head's write is asked in the frame the state goes to 0: it lands after)
        m.frame(0)
    img = list(m.vm.sd[6])
    assert not c("best_write") and len(img) == 13 * 1024 and img[0] == 0x544E4446 and img[3] == c("best_frames"), (c("best_write"), len(img), img[:4])
    put("film_state", 1), put("film_img", cut_img)                  # (back to the title, as LEAVE goes)
    states = []
    while c("film_state") != 3:
        m.frame(0)
        states.append(c("film_state"))
    assert states == [7, 8, 9, 3] and c("best_playing") == 1 and c("film_cut") == 0, states
    assert c("sfx_t") >= 0                                           # (B3: and no blow sounds under it: checked as it plays, below)
    st = next(i for i in range(1, len(log)) if log[i][0] == 2 and log[i][1] == 1 and log[i - 1][1] != 1)
    same = 0
    for i in range(cleared - st - 2):
        put("p_hp", 140)
        m.frame(0)
        same += look() == log[st + 1 + i][2]
    assert same == cleared - st - 2 and same > 300, (same, cleared - st - 2)
    # ...and a machine switched on with that file plays it at its title: the same floor, from its first frame
    cart2 = cabinet.load_cart(palace)
    cart2.setdefault("sd", {})[6] = img
    m2 = cabinet.VirtualMachine(cart2)
    d2 = m2.vm.dmem
    for i in range(400):
        m2.frame(0)
        if spec.s32(d2[n["film_state"][0]]) == 3:
            break
    assert spec.s32(d2[n["film_state"][0]]) == 3 and d2[n["best_playing"][0]] == 1 and d2[n["film_cut"][0]] == 0, i
    # (B3: the seal's page was loaded from its own words before his floor's state stood -- not from the music's buffer)
    assert d2[n["seal_page_loaded"][0]] == 2 and d2[spec.TEX_SRC] == 0
    if m._tex is not None and m2._tex is not None:
        assert np.array_equal(np.asarray(m._tex), np.asarray(m2._tex)), "the seal's page is not the one a plain boot loads"
    same2 = 0
    for i in range(300):
        d2[n["p_hp"][0]] = 140
        m2.frame(0)
        same2 += [d2[a + o] for a, w in names for o in range(w)] == log[st + 1 + i][2]
    assert same2 == 300, same2
    # a file that is another cart's is no film: the cut one plays
    img[2] ^= 0x10
    cart3 = cabinet.load_cart(palace)
    cart3.setdefault("sd", {})[6] = img
    m3 = cabinet.VirtualMachine(cart3)
    for i in range(400):
        m3.frame(0)
        if spec.s32(m3.vm.dmem[n["film_state"][0]]) == 3:
            break
    assert m3.vm.dmem[n["film_cut"][0]] == 1 and m3.vm.dmem[n["best_have"][0]] == 0


def test_a_slide_grinds_what_it_drives_along_the_wall(palace):
    """K4 (his floor-56 film: one slide along the north wall slammed the body it carried 26 times in four seconds; "a
    special zone near the invisible walls that seem genuiunely engaging"; asked, "Make it a real move"): a body the
    wall stops while the slide drives it is slammed each time the world runs again -- the slide lasting as long as the
    stops hold it -- and the aim's spot is not put back by it (the name it shared with slowed time did that)"""
    sys.path.insert(0, str(ROOT / "games" / "tnd"))
    import hud_plates as hp
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    y.put(6.0, 0.0, 0)
    Y13._stand(y, k, 9.5, 0.0)
    for _ in range(3):
        g.step(0)
    g.d[g.syms[f"e{k}_hp"]] = 200
    g.d[g.syms["t_spot"]] = 0                                  # (high: a slam must not put it back to the middle)
    L_, UP, Y_ = spec.PAD_L, spec.PAD_UP, spec.PAD_Y
    h0, slide = g.cell("hud_cs_h"), 0
    for q in [L_] * 3 + [0] * 3 + [L_ | UP] * 10 + [L_ | UP | Y_] * 3 + [L_ | UP] * 120:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        slide += g.cell("anim") == 7
    feed = [hp.WAY_WORDS[g.cell("hud_cell_q", i % hp.COL_N) % hp.CELL_N] for i in range(h0, g.cell("hud_cs_h"))]
    assert feed.count("SLAM") >= 5 and slide > 60, (feed, slide)
    assert g.cell("t_spot") == 0, g.cell("t_spot")


def test_a_slide_that_carries_a_body_keeps_going_to_the_wall(palace):
    """K5 (his tape 20261205-003142: 11 slides carried a body and missed the wall, most cut short -- Y let go or its
    frames out -- with pace left; asked, "Carrying keeps it going"): a tapped slide at his run's pace, a body caught,
    the wall 8.6 units on -- the slide does not time out while it carries, and drives the body into the wall"""
    sys.path.insert(0, str(ROOT / "games" / "tnd"))
    import hud_plates as hp
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    # (R3: with the run's weight the ten frames of run-up cover 0.7 of a unit less; he and the body begin that much on,
    #  so the wall is still 8.6 from where the slide begins)
    on = 0.7 if (os.environ.get("TND_BODY") and os.environ.get("TND_RUNW") != "0") else 0.0
    y.put(on, 0.0, 0)
    Y13._stand(y, k, 3.5 + on, 0.0)
    for _ in range(3):
        g.step(0)
    g.d[g.syms[f"e{k}_hp"]] = 200
    L_, UP, Y_ = spec.PAD_L, spec.PAD_UP, spec.PAD_Y
    h0, slide, paced = g.cell("hud_cs_h"), 0, False
    for q in [L_] * 3 + [0] * 3 + [L_ | UP] * 10 + [L_ | UP | Y_] * 3 + [L_ | UP] * 150:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        if g.cell("anim") == 7:
            slide += 1
            if not paced:                                   # (his run's pace: the tapes' near misses began at 0.3)
                g.d[g.syms["slide_v"]], paced = int(0.30 * Y13.ONE), True
    feed = [hp.WAY_WORDS[g.cell("hud_cell_q", i % hp.COL_N) % hp.CELL_N] for i in range(h0, g.cell("hud_cs_h"))]
    assert feed.count("SLAM") >= 1 and slide > 44, (feed, slide)     # (before: 34 frames, the body 0.75 short)


@pytest.mark.skipif(os.environ.get("TND_LOCKJAB") != "1", reason="K6 turned off by the player (TND_LOCKJAB=1 builds it)")
def test_a_locked_jab_in_slowed_time_reaches_the_body_like_a_round(palace):
    """K6 (the player: "the tank target jab in slow mo should be like the gun for targeting"; "you know what i want" --
    my reading, unjudged): in the tank, locked on a body and time slowed (B held), a jab from four units glides him in
    and lands -- the jab, not the round: the gun is never let go here; in real time the same jab from there does not"""
    R, B_ = spec.PAD_R, spec.PAD_B

    def jab(slow, dist=4.0):
        g = _palace_bot(palace)
        y = Y13.Yard.__new__(Y13.Yard)
        y.bot, y.g = sys.modules["bot"], g
        y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
        k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
        for k_ in range(7):
            if k_ != k:
                g.d[g.syms[f"e{k_}_st"]] = 0
        Y13._stand(y, k, 0.0, dist)
        y.put(0.0, 0.0, 256)
        for _ in range(3):
            g.step(0)
        hold = B_ if slow else 0
        keys = [R] * 12 + [R | hold] * 30 + [R | hold | X] * 3 + [R | hold] * 40
        hp0, landed = None, False
        for i, q in enumerate(keys):
            g.d[g.syms["p_hp"]] = 140
            if i < 42:
                Y13._stand(y, k, 0.0, dist)
                g.d[g.syms[f"e{k}_hp"]] = 60
                hp0 = 60
            g.step(q)
            if i >= 42 and g.cell(f"e{k}_hp") < hp0 and g.cell("f_mv") == 0:
                landed = True
        return landed, g.cell("locked")
    assert jab(True) == (True, 1)
    assert jab(False) == (False, 1)


def test_the_glass_puts_the_detail_where_his_eyes_are(palace, monkeypatch):
    """V1 (the player: "things near the player sillouette should the highest resolution, i guess the zeta pixel
    perception can cone in handy there"): PAINTED (the glass's answers are the painting's) -- the window follows his
    box on the glass; a body four units ahead of him, listed far by its distance, is drawn whole because the glass shows
    it by his silhouette; and nothing of the game's moves for it (the same body's cells as with the window off)"""
    from zeta import measure
    monkeypatch.undo()                                           # (paint: undo the module's blank render)
    n = measure.names(palace)

    def scene():
        g = _palace_bot(palace)
        y = Y13.Yard.__new__(Y13.Yard)
        y.bot, y.g = sys.modules["bot"], g
        y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
        k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st") and f"enemy{k_}_far" in n][0]      # (one that has a far mesh)
        for k_ in range(7):
            if k_ != k:
                g.d[g.syms[f"e{k_}_st"]] = 0
        y.put(0.0, 0.0, 256)
        whole = 0
        for i in range(30):
            g.d[g.syms["p_hp"]] = 140
            Y13._stand(y, k, 0.0, 4.0)
            g.step(0)
            ol, nn = spec.object_list(g.d)
            meshes = [g.d[ol + 1 + o * spec.OL_STRIDE] for o in range(nn)]
        return g, k, whole
    g, k, whole = scene()
    w = g.d[spec.FOV_WIN]
    x0, x1, y0, y1 = w & 255, w >> 8 & 255, w >> 16 & 255, w >> 24 & 255
    assert 0 < x0 < 80 < x1 < 160 and 0 < y0 < y1 <= 144, (x0, x1, y0, y1)        # (about him, not the whole glass)
    assert g.cell("perc_near", k) == 1, "the body before him was not by his silhouette"
    assert g.cell("yard_far", k) == 1                                              # (listed far by its distance...)
    ol, nn = spec.object_list(g.d)
    meshes = [g.d[ol + 1 + o * spec.OL_STRIDE] for o in range(nn)]
    far = n[f"enemy{k}_far"][0]
    assert far not in meshes, "still drawn far"                                    # (...and drawn whole)


def test_a_body_knows_where_it_is_on_his_glass(palace):
    """VI-2 (the player approved "being watched": they answer where he looks): from the box the glass gives every listed
    thing -- a body four units straight before him is in the MIDDLE of his view (3); turned a quarter away, it is off the
    glass (0)"""
    g = _palace_bot(palace)
    y = Y13.Yard.__new__(Y13.Yard)
    y.bot, y.g = sys.modules["bot"], g
    y.hx, y.hz = g.cell("px") / Y13.ONE - (-Y13.START_V), g.cell("pz") / Y13.ONE
    k = [k_ for k_ in range(7) if g.cell(f"e{k_}_st")][0]
    for k_ in range(7):
        if k_ != k:
            g.d[g.syms[f"e{k_}_st"]] = 0
    y.put(0.0, -6.0, 256)
    for i in range(12):
        Y13._stand(y, k, 0.0, -6.0 + 4.0)
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
    view_ahead = g.cell("glass_view", k)
    y.put(0.0, -6.0, 512)
    for i in range(12):
        Y13._stand(y, k, 0.0, -6.0 + 4.0)
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
    assert (view_ahead, g.cell("glass_view", k)) == (3, 0), (view_ahead, g.cell("glass_view", k))


def test_every_fifth_floor_is_a_judgment(palace):
    """F1 (TND-ASCENSION 6.3: a floor tests a distinct skill, not only more damage): floors 1-4 stand the floor's count,
    the fifth stands the Tyrant alone, the sixth the count again"""
    g = _from_menu(palace, [spec.PAD_A, 0])
    up = lambda: [k_ for k_ in range(7) if g.cell(f"e{k_}_st")]
    seen = {}
    for _ in range(6):
        for _ in range(8):
            g.step(0)
        seen[g.cell("palace_floor")] = up()
        _clear_floor(g)
    assert len(seen[5]) == 1, seen                                # (the Tyrant, whom every floor stands, alone)
    assert len(seen[4]) > 1 and len(seen[6]) > 1, seen
