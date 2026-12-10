"""run_air_trace.py -- replay a tape on the law (signature.trace: seals proven frame by frame) and keep, besides the
signature's own cells, the run's air: his rise and its pull, the flip, the dive / lance / burst / handspring, the gun's
aim at the landing (the yellow mark land_x/z, the arc's walk), the rounds, the lock, the turn rate.

    PYTHONPATH=$PWD python3 games/tnd/measure/run_air_trace.py CART.zol TAPE.ztp OUT.npz --card4 C --film F [--music M]

Read only: nothing in the cart, the tape or the card is changed. Analysis: run_air.py.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import signature as S                                            # noqa: E402

EXTRA = ("f_pvy f_flipu f_tgt f_evx f_evz f_latch f_kdir f_acmb f_skip f_slow "
         "yard_lance yard_air_dive yard_burst yard_aim_down yard_aim_down_way yard_air_aim yard_apex yard_landed_from "
         "yard_spring_t yard_down_held yard_down_reach yard_lance_slide yard_his yard_way_stance "
         "land_x land_z land_y land_on land_t land_wall arc_tx arc_tz arc_ty arc_kind arc_n "
         "bul0_hit bul1_hit bul0_ex bul0_ez bul0_y bul1_ex bul1_ez bul1_y bul_next gun_reload "
         "park_flipping park_diving park_slide_q park_super_q park_turn_rate park_apex "
         "jmp_long jmp_held jmp_charge jmp_v0 jmp_rise jmp_fall run_land run_flipped "
         "slide_v slide_f p_iframes lock_brg").split()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("zol"); ap.add_argument("tape"); ap.add_argument("out")
    ap.add_argument("--card4"); ap.add_argument("--film"); ap.add_argument("--music", default=S.MUSIC)
    a = ap.parse_args()
    S.SCALARS = list(S.SCALARS) + [n for n in EXTRA if n not in S.SCALARS]
    S.trace(a.zol, a.tape, a.out, card4=a.card4, film=a.film, music=a.music)


if __name__ == "__main__":
    main()
