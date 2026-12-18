/* citystate.c -- the city's keys and save points, in C (zeta/zcc.py). TND_CSTATE=1.
 *
 * The first of TEAR NOT DEMON in C (the player, 2026-12-18: "so it works towards implementing Zeta games in C"): what
 * gen/11_objects.py's _fields_draw wrote as unrolled stack code for CITYLOCKS and CITYSAVE, the same game, word for
 * word in what it draws and keeps. The host gives the cells (extern), the numbers (#define) and the tables' values
 * (KEY_NODES, KEY_KINDS, SAVE_NODES); its cells come from the title film's freed words (FARSTATE).
 */

extern int KEYS;            /* bits 0-5 a count a kind, two bits each; bits 8-16 which key is taken */
extern int SVF;             /* the save point stood on (+1) in bits 0-3; 16 a save owed to the card */
extern int REC[];           /* the card's record: magic, version, save point, keys, ten words been-in, spare, sum */
extern int PX;
extern int PZ;
extern int CZ_OWN;          /* the block's plaza: x in bits 0-5, y in 6-11 */
extern int FRAME;
extern int NOBJ;

int key_node[NKEYS] = {KEY_NODES};
int key_kind[NKEYS] = {KEY_KINDS};
int key_bit[NKEYS] = {KEY_BITS};      /* 1 << (8 + q): taken */
int key_count[NKEYS] = {KEY_COUNTS};  /* 1 << (2 * kind): one more of its kind */
int save_node[NSAVES] = {SAVE_NODES};

/* a node's middle in this block's terms, Q16.16 */
int node_x(int n) { return ((OYA - 16 * ((n >> 6) + PY0)) + (((CZ_OWN >> 6) & 63) << 4)) << 16; }
int node_z(int n) { return (((((n & 63) + PX0) - (CZ_OWN & 63)) << 4) - OXA) << 16; }
int near(int x, int z) { return __abs(PX - x) + __abs(PZ - z) < NEAR; }

/* THE KEYS: one he stands on is his -- its bit, and its kind's count; the rest within forty units are drawn,
   turning and bobbing, outlined in the tell's yellow */
void keys_frame(int his) {
    int q;
    for (q = 0; q < NKEYS; q++) {
        int x, z;
        if (KEYS & key_bit[q]) continue;
        if (his == key_node[q]) { KEYS = KEYS + key_bit[q] + key_count[q]; continue; }
        x = node_x(key_node[q]);
        z = node_z(key_node[q]);
        if (!near(x, z)) continue;
        if (!(NOBJ < OL_CAP - 12)) continue;
        __object(LDW + 20 + 5 * key_kind[q], x,
                 __abs((((FRAME + 37 * q) << 3) & 1023) - 511) * BOB + BOB0, z,
                 (((FRAME + 97 * q) << 2) & 1023) | (1 << 30), OBJFLAGS);
    }
}

/* the record from the game as it stands at save point q: the sectors he has been in from the far memory */
void rec_build(int q) {
    int s, mask, sum, i;
    REC[0] = CS_MAGIC; REC[1] = CS_VER; REC[2] = q; REC[3] = KEYS;
    for (i = 4; i < 14; i++) REC[i] = 0;
    mask = 1;
    for (s = 0; s < 320; s++) {
        if (__ldf(CS_VFAR + s) == CS_VMAGIC) REC[4 + (s >> 5)] = REC[4 + (s >> 5)] | mask;
        mask = mask << 1;
        if (((s + 1) & 31) == 0) mask = 1;
    }
    REC[14] = 0;
    sum = 0;
    for (i = 0; i < 15; i++) sum = sum + REC[i];
    REC[15] = sum;
    SVF = SVF | 16;                       /* owed to the card */
}

/* THE SAVE POINTS: drawn within forty units; the one he stands on, if he was not on it, saves -- and its slab is
   green while he stays. Walked off, it may save again */
void saves_frame(int his) {
    int q, at;
    for (q = 0; q < NSAVES; q++)
        if ((SVF & 15) == q + 1 && his != save_node[q]) SVF = SVF & ~15;
    for (q = 0; q < NSAVES; q++) {
        int x, z;
        if (his == save_node[q] && (SVF & 15) != q + 1) {
            rec_build(q);
            SVF = (SVF & ~15) | (q + 1);
        }
        x = node_x(save_node[q]);
        z = node_z(save_node[q]);
        if (!near(x, z)) continue;
        if (!(NOBJ < OL_CAP - 12)) continue;
        at = (SVF & 15) == q + 1;
        __object(SVD + 5 * at, x, 0, z, 1 << 30, OBJFLAGS);
    }
}
