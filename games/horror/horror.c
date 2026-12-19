/* horror.c -- LIMIT-HORROR's game, a frame at a time (zeta/zcc.py; built by gen_horror.py).

   The player, 2026-12-19: fixed cameras over painted rooms, TANK CONTROLS, the generated city's locks and keys, the
   map screen, TND's fighter as a stand-in; "more cameras per rooms, and as many rooms as we can fit": the house is
   Terminal Limit's generator at sixteen rooms (house.py), each room cut into camera ZONES, its locks and keys.

   TANK CONTROLS (his pick): UP walks forward, DOWN steps back, LEFT / RIGHT turn on the spot; B held with UP runs.
   A at a door opens it (a locked one only with its key); A at a key takes it. R held raises the gun (no shot yet).

   Positions are Q16.16 world units, the floor y = 0; a heading is 1024ths of a turn and faces (-sin, cos) in (x, z)
   -- the law's own convention, so the object's yaw IS his heading. Every table is the host's (gen_horror.py). */

extern int SIN[];        /* 1024 Q14 sines (spec.SIN_Q14) */
extern int ROOM[];       /* ncam cam_at x0 z0 x1 z1 nbox box_at ndoor door_at light_at gw gh */
extern int CAM[];        /* bg x y z yaw pitch, then its zone x0 z0 x1 z1 */
extern int KEY[];        /* room kind(1..3) x z, a key */
extern int BOX[];        /* x0 z0 x1 z1, Q16.16 */
extern int DOOR[];       /* x z (its centre, on the wall) side to_room to_door lock(0, or a key kind 1..3) */
extern int CLIP[];       /* start length, a clip */
extern int DESC[];       /* two cart-mesh descriptors (five words each) for him, then two for each pawn */
extern int LIGHT[];      /* each room's body light: a word a GRID cell, row by row along z, already OTINT-shifted */
extern int PAWN[];       /* room x z heading, a pawn */

int booted;
int room, px, pz, head;  /* where he is */
int clip, cf;            /* which clip, which frame of it */
int fade, fade_room, fade_door;
int prev;                /* last frame's pad */
int tint[75];            /* the light each body wears, eased: r g b (0..31) for him, then each pawn */
int snap;                /* a new room: the light jumps, it does not ease */
int pf;                  /* the pawns' idle frame */
int cam;                 /* the camera (CAM's index) whose shot this is; -1: choose */
int held;                /* the keys he has: bit kind */
int spin;                /* a key turns */
int nope;                /* frames since a locked door said no (his feedback is to come) */
int zr[24], zx[24], zz[24], zh[24], zf[24];   /* each pawn: room, x, z, heading, its walk counter (half-frames) */

/* THE LIGHT ON A BODY. A cart mesh's faces are its own colours; what the room's lamps do to it is one tint word
   (OBJ_OTINT), read here from the painter's light map (paint.body_light) at where the body stands, and eased a
   level a frame so a step into a pillar's shadow dims rather than blinks. Pawns wear TND's pawn tint times it. */
int light_at(int x, int z) {
    int b, cx, cz, gw, gh;
    b = room * ROOM_W;
    gw = ROOM[b + 11];
    gh = ROOM[b + 12];
    cx = (x - ROOM[b + 2]) >> GRID_SH;
    cz = (z - ROOM[b + 3]) >> GRID_SH;
    if (cx < 0) cx = 0;
    if (cx >= gw) cx = gw - 1;
    if (cz < 0) cz = 0;
    if (cz >= gh) cz = gh - 1;
    return LIGHT[ROOM[b + 10] + cz * gw + cx] >> TINT_SHIFT;
}

int ease(int now, int want) {
    if (snap) return want;
    if (now < want) return now + 1;
    if (now > want) return now - 1;
    return now;
}

/* body k's tint word: ease toward the light at (x, z), scaled by (r, g, b) / 32 */
int lit(int k, int x, int z, int r, int g, int bl) {
    int w, t;
    w = light_at(x, z);
    t = k * 3;
    tint[t] = ease(tint[t], ((w >> 10) & 31) * r >> 5);
    tint[t + 1] = ease(tint[t + 1], ((w >> 5) & 31) * g >> 5);
    tint[t + 2] = ease(tint[t + 2], (w & 31) * bl >> 5);
    return OBJ_OTINT | ((tint[t] << 10 | tint[t + 1] << 5 | tint[t + 2]) << TINT_SHIFT);
}

/* is a pawn of this room standing within reach of (x, z) */
int pawn_in_way(int x, int z) {
    int k;
    for (k = 0; k < NPAWN; k++) {
        if (zr[k] == room && __abs(zx[k] - x) < 2 * RADIUS && __abs(zz[k] - z) < 2 * RADIUS) return 1;
    }
    return 0;
}

int sinq(int a) { return SIN[a & 1023]; }
int cosq(int a) { return SIN[(a + 256) & 1023]; }

/* is (x, z) clear of this room's walls and boxes, by a body's radius */
int walls_ok(int x, int z) {
    int b, k, n, at;
    b = room * ROOM_W;
    if (x < ROOM[b + 2] + RADIUS || x > ROOM[b + 4] - RADIUS) return 0;
    if (z < ROOM[b + 3] + RADIUS || z > ROOM[b + 5] - RADIUS) return 0;
    n = ROOM[b + 6];
    at = ROOM[b + 7];
    for (k = 0; k < n; k++) {
        int q;
        q = (at + k) * 4;
        if (x > BOX[q] - RADIUS && x < BOX[q + 2] + RADIUS && z > BOX[q + 1] - RADIUS && z < BOX[q + 3] + RADIUS)
            return 0;
    }
    return 1;
}

/* is (x, z) somewhere he may stand: clear of walls, boxes and pawns */
int free_at(int x, int z) {
    return walls_ok(x, z) && !pawn_in_way(x, z);
}

/* THE SHAMBLE (the player, 2026-12-19: "shamble, its the traditional zombie"). A pawn in his room turns toward him a
   little a frame and, while he is ahead of it, shuffles forward at SHAMBLE -- half his walk -- with the walk clip at
   half rate so its feet keep the floor. At arm's reach (NEAR) it stands. What it does there is his to say. */
void shamble(int k) {
    int dx, dz, s, c, side, fw, nx, nz;
    dx = (px - zx[k]) >> 8;                         /* 1/256 units: the products below stay in 32 bits */
    dz = (pz - zz[k]) >> 8;
    s = sinq(zh[k]);
    c = cosq(zh[k]);
    fw = -s * dx + c * dz;                           /* how far ahead of its face he is */
    side = -c * dx - s * dz;                         /* > 0: a larger heading turns it toward him */
    if (fw <= 0 && side == 0) side = 1;
    if (side > (__abs(fw) >> 4)) zh[k] = (zh[k] + ZTURN) & 1023;
    else if (side < -(__abs(fw) >> 4)) zh[k] = (zh[k] - ZTURN) & 1023;
    if (__abs(px - zx[k]) < NEAR && __abs(pz - zz[k]) < NEAR) { zf[k] = -1; return; }
    if (fw <= 0) { zf[k] = -1; return; }
    nx = zx[k] - ((s * SHAMBLE) >> 14);
    nz = zz[k] + ((c * SHAMBLE) >> 14);
    if (walls_ok(nx, zz[k])) zx[k] = nx;
    if (walls_ok(zx[k], nz)) zz[k] = nz;
    if (zf[k] < 0) zf[k] = 0;
    zf[k] = zf[k] + 1;
    if (zf[k] >= CLIP[3] * 2) zf[k] = 0;
}

/* come out of door d of room r: a step in from it, facing into the room */
void enter(int r, int d) {
    int q, side;
    room = r;
    snap = 1;
    cam = -1;
    q = (ROOM[r * ROOM_W + 9] + d) * 6;
    side = DOOR[q + 2];
    px = DOOR[q];
    pz = DOOR[q + 1];
    if (side == 0) { pz = pz - STEP_IN; head = 512; }      /* north wall: he faces south (-z) */
    if (side == 1) { pz = pz + STEP_IN; head = 0; }        /* south: faces north (+z) */
    if (side == 2) { px = px - STEP_IN; head = 256; }      /* east: faces west (-x) */
    if (side == 3) { px = px + STEP_IN; head = 768; }      /* west: faces east (+x) */
}

/* the door he is at and facing, or -1 */
int door_here() {
    int b, n, at, k;
    b = room * ROOM_W;
    n = ROOM[b + 8];
    at = ROOM[b + 9];
    for (k = 0; k < n; k++) {
        int q, dx, dz;
        q = (at + k) * 6;
        dx = __abs(DOOR[q] - px);
        dz = __abs(DOOR[q + 1] - pz);
        if (dx < REACH && dz < REACH) return k;
    }
    return -1;
}

/* is (x, z) in camera c's zone, grown by m */
int in_zone(int c, int x, int z, int m) {
    int q;
    q = c * CAM_W;
    return x >= CAM[q + 6] - m && x <= CAM[q + 8] + m && z >= CAM[q + 7] - m && z <= CAM[q + 9] + m;
}

/* RE's cut: the shot stays while he is in its zone (and HYST past its edge, so a step on the line does not flicker);
   out of it, the first of the room's cameras whose zone he is in */
void choose_camera() {
    int b, k, n, at;
    b = room * ROOM_W;
    n = ROOM[b];
    at = ROOM[b + 1];
    if (cam >= at && cam < at + n && in_zone(cam, px, pz, HYST)) return;
    cam = at;
    for (k = 0; k < n; k++)
        if (in_zone(at + k, px, pz, 0)) { cam = at + k; return; }
}

/* a key kind's bit in `held` (the machine shifts by constants only) */
int kbit(int k) {
    if (k == 1) return 2;
    if (k == 2) return 4;
    return 8;
}

/* the key of this room he has not taken, or -1 */
int key_here() {
    int k;
    for (k = 0; k < NKEY; k++)
        if (KEY[k * 4] == room && !(held & kbit(KEY[k * 4 + 1]))) return k;
    return -1;
}

void play(int c) {
    if (clip != c) { clip = c; cf = 0; }
}

void frame() {
    int pad, press, sp, nx, nz, d, b, g, h, k, n, tw;
    if (!booted) {
        booted = 1;
        for (k = 0; k < NPAWN; k++) {
            zr[k] = PAWN[k * 4];
            zx[k] = PAWN[k * 4 + 1];
            zz[k] = PAWN[k * 4 + 2];
            zh[k] = PAWN[k * 4 + 3];
            zf[k] = -1;
        }
        enter(START_ROOM, START_DOOR);
        clip = 0;
    }
    pad = __peek(PAD);
    press = pad & ~prev;
    prev = pad;

    if (fade) {
        fade = fade - 1;
        if (fade == FADE / 2) enter(fade_room, fade_door);
        play(0);
    } else {
        sp = 0;
        if (pad & PAD_R) {
            play(3);                                  /* the gun up: he stands */
        } else {
            if (pad & PAD_LEFT) head = (head + TURN) & 1023;
            if (pad & PAD_RIGHT) head = (head - TURN) & 1023;
            if (pad & PAD_UP) sp = (pad & PAD_B) ? RUN : WALK;
            else if (pad & PAD_DOWN) sp = -BACK;
            if (sp > 0) play((pad & PAD_B) ? 2 : 1);
            else if (sp < 0) play(1);
            else play(0);
        }
        if (sp) {
            nx = px - ((sinq(head) * sp) >> 14);
            nz = pz + ((cosq(head) * sp) >> 14);
            if (free_at(nx, pz)) px = nx;             /* each axis alone: he slides along a wall */
            if (free_at(px, nz)) pz = nz;
        }
        for (k = 0; k < NPAWN; k++)
            if (zr[k] == room) shamble(k);
        if (press & PAD_A) {
            d = key_here();
            if (d >= 0 && __abs(KEY[d * 4 + 2] - px) < REACH && __abs(KEY[d * 4 + 3] - pz) < REACH) {
                held = held | kbit(KEY[d * 4 + 1]);
            } else {
                d = door_here();
                if (d >= 0) {
                    int q;
                    q = (ROOM[room * ROOM_W + 9] + d) * 6;
                    if (DOOR[q + 5] && !(held & kbit(DOOR[q + 5]))) {
                        nope = 1;                         /* locked */
                    } else {
                        fade = FADE;
                        fade_room = DOOR[q + 3];
                        fade_door = DOOR[q + 4];
                    }
                }
            }
        }
        if (nope) nope = nope + 1;
        if (nope > 40) nope = 0;
    }

    /* the clip: a frame a frame, round and round (back steps play the walk backward) */
    cf = cf + 1;
    if (cf >= CLIP[clip * 2 + 1]) cf = (clip == 3) ? CLIP[7] - 1 : 0;   /* the gun holds its last frame */
    g = CLIP[clip * 2] + ((sp < 0 && clip == 1) ? CLIP[3] - 1 - cf : cf);
    __poke(DESC_AT + 1, V0 + g * VS0);
    __poke(DESC_AT + 3, C0 + g * CS0);
    __poke(DESC_AT + 6, V1 + g * VS1);
    __poke(DESC_AT + 8, C1 + g * CS1);
    pf = pf + 1;
    if (pf >= CLIP[1]) pf = 0;

    /* the shot: this room's camera and painting; black while the door turns */
    choose_camera();
    b = cam * CAM_W;
    __poke(CAM_X, CAM[b + 1]);
    __poke(CAM_Y, CAM[b + 2]);
    __poke(CAM_Z, CAM[b + 3]);
    __poke(CAM_YAW, CAM[b + 4]);
    __poke(CAM_PITCH, CAM[b + 5]);
    spin = (spin + 9) & 1023;
    if (fade) {
        __poke(BG_SRC, 0);
        __poke(OL_BASE, 0);
    } else {
        __poke(BG_SRC, CAM[b]);
        n = 0;
        tw = lit(0, px, pz, 32, 32, 32);
        for (h = 0; h < 2; h++) {
            int o;
            o = OL_BASE + 1 + n * 6;
            __poke(o, DESC_AT + h * 5);
            __poke(o + 1, px);
            __poke(o + 2, 0);
            __poke(o + 3, pz);
            __poke(o + 4, head);
            __poke(o + 5, OBJ_CART | OBJ_CULL | tw);
            n = n + 1;
        }
        for (k = 0; k < NPAWN; k++) {
            int dk, pg;
            if (zr[k] == room) {
                dk = DESC_AT + (k + 1) * 10;
                if (zf[k] >= 0) pg = CLIP[2] + (zf[k] >> 1);     /* shambling: the walk at half rate */
                else {
                    pg = pf + k * 23;                             /* standing: the idle, each pawn its own phase */
                    while (pg >= CLIP[1]) pg = pg - CLIP[1];
                    pg = pg + CLIP[0];
                }
                __poke(dk + 1, V0 + pg * VS0);
                __poke(dk + 3, C0 + pg * CS0);
                __poke(dk + 6, V1 + pg * VS1);
                __poke(dk + 8, C1 + pg * CS1);
                tw = lit(k + 1, zx[k], zz[k], PAWN_R, PAWN_G, PAWN_B);
                for (h = 0; h < 2; h++) {
                    int o;
                    o = OL_BASE + 1 + n * 6;
                    __poke(o, dk + h * 5);
                    __poke(o + 1, zx[k]);
                    __poke(o + 2, 0);
                    __poke(o + 3, zz[k]);
                    __poke(o + 4, zh[k]);
                    __poke(o + 5, OBJ_CART | OBJ_CULL | tw);
                    n = n + 1;
                }
            }
        }
        d = key_here();
        if (d >= 0) {                                     /* a key, turning at hip height, in its own colour */
            int o, kd;
            kd = KEY[d * 4 + 1];
            __poke(KDESC_AT + 3, (kd == 1) ? KCS0 : ((kd == 2) ? KCS1 : KCS2));
            o = OL_BASE + 1 + n * 6;
            __poke(o, KDESC_AT);
            __poke(o + 1, KEY[d * 4 + 2]);
            __poke(o + 2, KEY_Y);
            __poke(o + 3, KEY[d * 4 + 3]);
            __poke(o + 4, spin);
            __poke(o + 5, OBJ_CART);
            n = n + 1;
        }
        __poke(OL_BASE, n);
        snap = 0;
    }
}
