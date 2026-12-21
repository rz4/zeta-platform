/* horror.c -- LIMIT-HORROR's game, a frame at a time (zeta/zcc.py; built by gen_horror.py).

   The player, 2026-12-19: fixed cameras over painted rooms, TANK CONTROLS, the generated city's locks and keys, the
   map screen, TND's fighter as a stand-in; "more cameras per rooms, and as many rooms as we can fit"; "Stream from
   SD"; then "~200 rooms, cache": the house is Terminal Limit's generator (house.py), each room cut into camera
   ZONES, its locks and keys -- each room's record in the CRAM, moved in at its door; most of its painted angles read
   off the card into a far-memory CACHE while he plays.

   TANK CONTROLS (his pick): UP walks forward, DOWN steps back, LEFT / RIGHT turn on the spot; B held with UP runs.
   A at a door opens it (a locked one only with its key); A at a key takes it. R held raises the gun (no shot yet).

   Positions are Q16.16 world units, the floor y = 0; a heading is 1024ths of a turn and faces (-sin, cos) in (x, z)
   -- the law's own convention, so the object's yaw IS his heading. Every table is the host's (gen_horror.py). */

extern int SIN[];        /* 1024 Q14 sines (spec.SIN_Q14) */
extern int RMAP[];       /* a room, three words: ncam | cam_at << 4;  ndoor | door_at << 4;  record (CRAM) | len << 22 */
extern int DTO[];        /* a door: to_room | to_door << 12 | lock << 16 (lock 0, or a COMBO: red | green << 2 |
                            yellow << 4, the keys of each kind it wants held -- a sector lock; a kind's own lock
                            asks for one of that kind) */
extern int KEY[];        /* room kind(1..3) x z, a key */
extern int ZR[], ZX[], ZZ[], ZH[], ZF[];   /* each pawn: room, x, z, heading, its walk counter (half-frames; -1 stands) */
extern int CLIP[];       /* start length, a clip */
extern int DESC[];       /* two cart-mesh descriptors (five words each) for him, then two for each pawn slot */
extern int HOLE_TO[];    /* a room: the room below its broken floor, or -1 */
extern int DDESC[];      /* an elevator car's counter: B, 1, 2, 3 (vertical.glyph), five words each */
extern int FLK[];        /* the title's lamp, a frame each of 256: 1 on, 0 off (title.flicker) */
extern int TLIT[];
extern int IDESC[];      /* the items' meshes (pause.py): the handgun, then the keys red, green, yellow; five words each */
extern int CDESC[];      /* the cursor: a red frame the size of a slot */
extern int MDESC[];      /* the map's rows: a descriptor each, written as the rooms showing in it say */
extern int SX[], SY[];   /* the eight slots' middles in the pause's world (its camera at the origin, looking +z) */
extern int KB[];         /* 1 << k */
extern int KCSK[];       /* an item lying in a room: its colour stream by kind (1..3 keys; 4..7 a floor's map) */
extern int MAPV[], MAPNV[], MAPF[], MAPC[], MAPN[];   /* a map row: its vertices; for each of 16 sets, its faces */
extern int ROOMMAP[];    /* a room: its map row | its column << 8 */
extern int RPX[], RPY[], RPZ[];   /* a room's place over its block on the map */       /* the title pawn's tint word down the corridor, a light cell of z each: lamp on, then off */

int booted;
int room, px, pz, head;  /* where he is */
int clip, cf;            /* which clip, which frame of it */
int fade, fade_room, fade_door;
int arrive;              /* a door's room record is on its way: place him from it when it lands (-1: none) */
int prev;                /* last frame's pad */
int tint[12];            /* the light each body wears, eased: r g b (0..31) for him, then each pawn slot */
int snap;                /* a new room: the light jumps, it does not ease */
int pf;                  /* the pawns' idle frame */
int cam;                 /* the camera (a global index) whose shot this is; -1: none yet */
int want;                /* the camera he should be seeing and is not, for want of its picture; -1 none */
int held;                /* the kinds he has: bit kind (the pause's items, the maps) */
int hc;                  /* the keys he has, counted: red | green << 2 | yellow << 4 (the sector locks) */
int got[NKEY];           /* each key: taken */
int spin;                /* a key turns */
int nope;                /* frames since a locked door said no (his feedback is to come) */
int title;               /* the start menu is up (title.py): his pick, "A room behind it" */
int tt, tz, tf;          /* its frame, its pawn's z (Q16) and walk counter */
int paused, tab, slot, exam, mfloor;   /* the pause (pause.py): its tab (0 ITEMS, 1 MAP), cursor, examine, lit floor */
int up;                  /* the item names put into the far memory so far (UP_CH runs, the first frames) */
int visited[NROOM];
int inv[4];
int mask[16];

/* THIS ROOM, as its record says (moved in from the CRAM at its door):
   x0 z0 x1 z1 gw gh nbox ndoor ncam | cameras, 10 words: bg x y z yaw pitch zone(x0 z0 x1 z1) | doors, 3: x z side |
   boxes, 4: x0 z0 x1 z1 | the light map, gw * gh */
int rb[RB_N];
int r_da, r_ba, r_la;    /* where its doors, boxes and light begin */
int r_xa, r_lev, r_fl, r_ld, r_ho, r_li;   /* its tail (vertical.py): levels, flights, ladders, holes, the car */

/* VERTICALITY (the player, 2026-12-20: "staircases that can we walked up, or ladders or elevators but not just a
   replacement of doors" -- "do all these"; vertical.py). He stands on a LEVEL of his room (lay) at a HEIGHT (py):
   the walk code under him says which levels a cell is, and whether it is on a staircase, where his height is the
   flight's slope. He takes a step only onto his level, and only if the height there is within STEP_MAX of his. */
int py, lay;             /* his height (Q16) and level */
int clim;                /* on a ladder: its number + 1; 0 not */
int carf[NROOM];         /* each elevator car: the floor it stands at (its door that opens) */
int pm, sel, ride, tgt;  /* in a car: at the panel (pm), the floor chosen, the ride's frames left, where to */
int fallx, fallz;        /* a broken floor: where he lands below */
int fallt;               /* frames of the fall still to show before the black (he sinks through it) */
int r_cam, r_door;       /* its first camera's and first door's global index */

/* the stream and the cache */
int sbuf[1024];          /* a card chunk lands here */
int slot_of[NSTREAM];    /* the far slot a streamed angle is in, or -1 */
int ang_of[NSLOT];       /* the angle a slot holds, or -1 */
int sprog[NSLOT];        /* chunks of it in (NCH: whole) */
int sroom[NSLOT];        /* its room */
int ord[NROOM];          /* rooms by doors from his: the order the card is read in */
int rank[NROOM];         /* a room's place in ord */
int vis[NROOM];
int nord, stamp, pk;     /* pk: how far down ord the reading has got */
int pend, pend_s, pend_a, pend_c;   /* a chunk in flight: its slot, angle, chunk */
/*HEAD{*/int shead;               /* the stream's header (HEAD_W): 0 unread, 1 asked, 2 this cart's, 3 not -- never streamed *//*}HEAD*/
int loads, evicts;       /* counts, for readers */

int sinq(int a) { return SIN[a & 1023]; }
int cosq(int a) { return SIN[(a + 256) & 1023]; }

/* ---- the picture: is camera c's in hand ------------------------------------------------------------------------ */
int ready(int c) {
    int s;
    if (c < NRES) return 1;
    s = slot_of[c - NRES];
    if (s < 0) return 0;
    return sprog[s] >= NCH;
}

/* rooms by doors from his room, breadth first (ord, rank); the card is read in this order */
void order_rooms() {
    int h, u, k, n, at, v;
    stamp = stamp + 1;
    ord[0] = room;
    vis[room] = stamp;
    rank[room] = 0;
    nord = 1;
    for (h = 0; h < nord; h++) {
        u = ord[h];
        n = RMAP[u * 3 + 1] & 15;
        at = RMAP[u * 3 + 1] >> 4;
        for (k = 0; k < n; k++) {
            v = DTO[at + k] & 4095;
            if (vis[v] != stamp) { vis[v] = stamp; rank[v] = nord; ord[nord] = v; nord = nord + 1; }
        }
        v = HOLE_TO[u];                                /* a broken floor's room below: as near as a door's */
        if (v >= 0 && vis[v] != stamp) { vis[v] = stamp; rank[v] = nord; ord[nord] = v; nord = nord + 1; }
    }
    pk = 0;
}

/* a slot for angle a (of room r): a free one, or the one whose room is farthest from him -- if that is farther than
   r. -1: every slot holds something at least as near (the cache is settled) */
int claim(int a, int r) {
    int s, far, fs;
    fs = -1;
    far = rank[r];
    for (s = 0; s < NSLOT; s++) {
        if (ang_of[s] < 0) { fs = s; far = 1 << 30; }
        else if (rank[sroom[s]] > far) { fs = s; far = rank[sroom[s]]; }
    }
    if (fs < 0) return -1;
    if (ang_of[fs] >= 0) { slot_of[ang_of[fs]] = -1; evicts = evicts + 1; }
    ang_of[fs] = a;
    slot_of[a] = fs;
    sprog[fs] = 0;
    sroom[fs] = r;
    return fs;
}

/* the next angle to read (a camera's global index): the one he wants, then down ord; -1: nothing to do */
int pick() {
    int u, k, n, at;
    if (want >= NRES && !ready(want)) return want;
    while (pk < nord) {
        u = ord[pk];
        n = RMAP[u * 3] & 15;
        at = RMAP[u * 3] >> 4;
        for (k = 0; k < n; k++)
            if (at + k >= NRES && !ready(at + k)) return at + k;
        pk = pk + 1;
    }
    return -1;
}

int room_of_cam(int c) {
    if (want == c) return room;
    if (pk < nord) return ord[pk];
    return room;
}

/* A CHUNK EVERY SECOND FRAME. The card is idle (its GO read back 0): a chunk that landed is summed and, if it checks
   and its slot still holds its angle, stored into the far memory (this frame's mover moves it before the next read
   lands); then the next is asked for. */
void stream() {
    int i, s, c, a, k, sum;
    if (__peek(REG_FRAME) < CARD_AWAKE) return;              /* the card is not up in the first second */
    if (up < UP_CH) return;                                   /* the far memory's last words are the names' first */
    if (__peek(SD_GO)) return;                                /* one in flight */
/*HEAD{*/    if (HEAD_W) {
        if (shead == 0) {                                     /* block 0 first: is this file the cart's? */
            __poke(SD_SLOT, ROOMS_SLOT);
            __poke(SD_OFF, 0);
            __poke(SD_DST, sbuf);
            __poke(SD_LEN, SD_MAX);
            __poke(SD_GO, SD_ASK);
            shead = 1;
            return;
        }
        if (shead == 1) {
            shead = 3;
            if (sbuf[0] == STREAM_MAGIC && sbuf[1] == STREAM_ID && sbuf[2] == NSTREAM) shead = 2;
        }
        if (shead == 3) return;
    }
/*}HEAD*/    if (pend) {
        sum = CK_SEED;
        for (i = 0; i < CH; i = i + 3) sum = sum + sbuf[i] + sbuf[i + 1] + sbuf[i + 2];
        if (sum == sbuf[CH] && ang_of[pend_s] == pend_a && sprog[pend_s] == pend_c) {
            __poke(FAR_ADDR, pend_s * FAR_STRIDE + pend_c * CH);
            __poke(FAR_DMEM, sbuf);
            __poke(FAR_LEN, CH);
            __poke(FAR_GO, FAR_STORE);
            sprog[pend_s] = pend_c + 1;
            loads = loads + 1;
        }
        pend = 0;
    }
    k = pick();
    if (k < 0) return;
    a = k - NRES;
    s = slot_of[a];
    if (s < 0) s = claim(a, room_of_cam(k));
    if (s < 0) { pk = nord; return; }                      /* settled: nothing nearer is missing */
    c = sprog[s];
    __poke(SD_SLOT, ROOMS_SLOT);
    __poke(SD_OFF, /*HEAD{*/HEAD_W + /*}HEAD*/(a * NCH + c) * SD_MAX);
    __poke(SD_DST, sbuf);
    __poke(SD_LEN, SD_MAX);
    __poke(SD_GO, SD_ASK);
    pend = 1;
    pend_s = s;
    pend_a = a;
    pend_c = c;
}

/* ---- THE LIGHT ON A BODY. A cart mesh's faces are its own colours; what the room's lamps do to it is one tint word
   (OBJ_OTINT), read from the painter's light map (paint.body_light) at where the body stands, and eased a level a
   frame so a step into a pillar's shadow dims rather than blinks. Pawns wear TND's pawn tint times it. */
int light_at(int x, int z) {
    int cx, cz, gw, gh;
    gw = rb[4];
    gh = rb[5];
    cx = (x - rb[0]) >> GRID_SH;
    cz = (z - rb[1]) >> GRID_SH;
    if (cx < 0) cx = 0;
    if (cx >= gw) cx = gw - 1;
    if (cz < 0) cz = 0;
    if (cz >= gh) cz = gh - 1;
    return rb[r_la + cz * gw + cx] >> TINT_SHIFT;
}

int ease(int now, int want_) {
    if (snap) return want_;
    if (now < want_) return now + 1;
    if (now > want_) return now - 1;
    return now;
}

int lit(int k, int x, int z, int r, int g, int bl) {
    int w, t;
    w = light_at(x, z);
    t = k * 3;
    tint[t] = ease(tint[t], ((w >> 10) & 31) * r >> 5);
    tint[t + 1] = ease(tint[t + 1], ((w >> 5) & 31) * g >> 5);
    tint[t + 2] = ease(tint[t + 2], (w & 31) * bl >> 5);
    return OBJ_OTINT | ((tint[t] << 10 | tint[t + 1] << 5 | tint[t + 2]) << TINT_SHIFT);
}

/* ---- the walk code, and his height ------------------------------------------------------------------------------ */
int code_at(int x, int z) {
    int cx, cz, gw, gh;
    gw = rb[4];
    gh = rb[5];
    cx = (x - rb[0]) >> GRID_SH;
    cz = (z - rb[1]) >> GRID_SH;
    if (cx < 0) cx = 0;
    if (cx >= gw) cx = gw - 1;
    if (cz < 0) cz = 0;
    if (cz >= gh) cz = gh - 1;
    return rb[r_la + cz * gw + cx] & WALK_MASK;
}

int lev_h(int k) { return rb[r_lev + k]; }

/* his height at (x, z) on level l: a staircase's slope where it climbs between l and another; else l's floor */
int height(int x, int z, int l) {
    int c, q, lo, hi, p, num, den, fr;
    c = code_at(x, z);
    if (c & FLIGHT) {
        q = r_fl + 1 + ((c >> IDX_SH) & 7) * 6;
        lo = rb[q + 3];
        hi = rb[q + 4];
        if (l == lo || l == hi) {
            p = (rb[q] < 2) ? z : x;
            den = rb[q + 2] - rb[q + 1];
            num = (rb[q] & 1) ? rb[q + 2] - p : p - rb[q + 1];
            if (num < 0) num = 0;
            if (num > den) num = den;
            fr = ((num >> 4) * rb[q + 5]) >> 12;           /* num / den, 0..65536 (2^32 / den is in the record) */
            return lev_h(lo) + ((fr * ((lev_h(hi) - lev_h(lo)) >> 8)) >> 8);
        }
    }
    return lev_h(l);
}

/* past half a staircase's rise he is on its upper level */
int level_after(int x, int z, int l) {
    int c, q, lo, hi;
    c = code_at(x, z);
    if (c & FLIGHT) {
        q = r_fl + 1 + ((c >> IDX_SH) & 7) * 6;
        lo = rb[q + 3];
        hi = rb[q + 4];
        if (l == lo || l == hi) {
            if (height(x, z, l) * 2 > lev_h(lo) + lev_h(hi)) return hi;
            return lo;
        }
    }
    return l;
}

/* ---- where a body may stand ------------------------------------------------------------------------------------ */
int pawn_in_way(int x, int z) {
    int k;
    for (k = 0; k < NPAWN; k++) {
        if (ZR[k] == room && __abs(ZX[k] - x) < 2 * RADIUS && __abs(ZZ[k] - z) < 2 * RADIUS) return 1;
    }
    return 0;
}

int walls_ok(int x, int z) {
    int k, n, q;
    if (x < rb[0] + RADIUS || x > rb[2] - RADIUS) return 0;
    if (z < rb[1] + RADIUS || z > rb[3] - RADIUS) return 0;
    n = rb[6];
    for (k = 0; k < n; k++) {
        q = r_ba + k * 4;
        if (x > rb[q] - RADIUS && x < rb[q + 2] + RADIUS && z > rb[q + 1] - RADIUS && z < rb[q + 3] + RADIUS)
            return 0;
    }
    return 1;
}

/* his footprint's four corners on cells of his level; on the floor, clear of furniture and pawns; and no step
   higher or lower than STEP_MAX */
int corner_ok(int x, int z, int hc) {
    int c;
    c = code_at(x, z);
    if (!(c & KB[lay])) return 0;
    if (!(c & FLIGHT) && __abs(lev_h(lay) - hc) > STEP_MAX) return 0;    /* (no foot beside a staircase, in air) */
    return 1;
}

int free_at(int x, int z) {
    int hc;
    if (x < rb[0] + RADIUS || x > rb[2] - RADIUS || z < rb[1] + RADIUS || z > rb[3] - RADIUS) return 0;
    hc = height(x, z, lay);
    if (__abs(hc - py) > STEP_MAX) return 0;
    if (!corner_ok(x - RADIUS, z - RADIUS, hc)) return 0;
    if (!corner_ok(x + RADIUS, z - RADIUS, hc)) return 0;
    if (!corner_ok(x - RADIUS, z + RADIUS, hc)) return 0;
    if (!corner_ok(x + RADIUS, z + RADIUS, hc)) return 0;
    if (lay == 0 && (!walls_ok(x, z) || pawn_in_way(x, z))) return 0;
    return 1;
}

/* a pawn keeps to the floor, off the staircases */
int pawn_ok(int x, int z) {
    return walls_ok(x, z) && !(code_at(x, z) & FLIGHT);
}

/* THE SHAMBLE (the player, 2026-12-19: "shamble, its the traditional zombie"). A pawn in his room turns toward him a
   little a frame and, while he is ahead of it, shuffles forward at SHAMBLE -- half his walk -- with the walk clip at
   half rate so its feet keep the floor. At arm's reach (NEAR) it stands. What it does there is his to say. */
void shamble(int k) {
    int dx, dz, s, c, side, fw, nx, nz;
    dx = (px - ZX[k]) >> 8;
    dz = (pz - ZZ[k]) >> 8;
    s = sinq(ZH[k]);
    c = cosq(ZH[k]);
    fw = -s * dx + c * dz;
    side = -c * dx - s * dz;
    if (fw <= 0 && side == 0) side = 1;
    if (side > (__abs(fw) >> 4)) ZH[k] = (ZH[k] + ZTURN) & 1023;
    else if (side < -(__abs(fw) >> 4)) ZH[k] = (ZH[k] - ZTURN) & 1023;
    if (__abs(px - ZX[k]) < NEAR && __abs(pz - ZZ[k]) < NEAR) { ZF[k] = -1; return; }
    if (fw <= 0) { ZF[k] = -1; return; }
    nx = ZX[k] - ((s * SHAMBLE) >> 14);
    nz = ZZ[k] + ((c * SHAMBLE) >> 14);
    if (pawn_ok(nx, ZZ[k])) ZX[k] = nx;
    if (pawn_ok(ZX[k], nz)) ZZ[k] = nz;
    if (ZF[k] < 0) ZF[k] = 0;
    ZF[k] = ZF[k] + 1;
    if (ZF[k] >= CLIP[3] * 2) ZF[k] = 0;
}

/* ---- rooms and doors ------------------------------------------------------------------------------------------- */
/* through a door into room r: its record (walls, cameras, doors, boxes, light) asked for from the CRAM -- it lands
   at the end of this frame, and he is placed from it on the next (place) */
void go_room(int r, int d) {
    room = r;
    visited[r] = 1;
    snap = 1;
    cam = -1;
    r_cam = RMAP[r * 3] >> 4;
    r_door = RMAP[r * 3 + 1] >> 4;
    __poke(DMA_SRC, RMAP[r * 3 + 2] & 4194303);
    __poke(DMA_DST, rb);
    __poke(DMA_LEN, (RMAP[r * 3 + 2] >> 22) & 1023);   /* (unsigned: a great hall is 645 words, the sign bit) */
    __poke(DMA_GO, 1);
    arrive = d;
    order_rooms();
}

/* the record is in: where its parts begin; him a step in from door d, facing into the room */
void place() {
    int q, side;
    r_da = 9 + rb[8] * 10;
    r_ba = r_da + rb[7] * 3;
    r_la = r_ba + rb[6] * 4;
    r_xa = r_la + rb[4] * rb[5];
    r_lev = r_xa + 1;
    r_fl = r_lev + rb[r_xa];
    r_ld = r_fl + 1 + rb[r_fl] * 6;
    r_ho = r_ld + 1 + rb[r_ld] * 9;
    r_li = r_ho + 1 + rb[r_ho] * 7;
    clim = 0;
    pm = 0;
    ride = 0;
    if (arrive == FALL_DOOR) {                         /* through a broken floor: he lands where it fell to */
        px = fallx;
        pz = fallz;
        lay = 0;
        py = 0;
        arrive = -1;
        return;
    }
    q = r_da + arrive * 3;
    side = rb[q + 2] & 3;
    if (rb[r_li]) { carf[room] = rb[q + 2] >> 2; lay = 0; }     /* into a car: it stands at his floor */
    else lay = rb[q + 2] >> 2;
    py = lev_h(lay);
    px = rb[q];
    pz = rb[q + 1];
    if (side == 0) { pz = pz - STEP_IN; head = 512; }
    if (side == 1) { pz = pz + STEP_IN; head = 0; }
    if (side == 2) { px = px - STEP_IN; head = 256; }
    if (side == 3) { px = px + STEP_IN; head = 768; }
    arrive = -1;
}

int door_here() {
    int n, k, q;
    n = rb[7];
    if (clim || ride) return -1;
    for (k = 0; k < n; k++) {
        q = r_da + k * 3;
        if (rb[r_li]) { if ((rb[q + 2] >> 2) != carf[room]) continue; }
        else if ((rb[q + 2] >> 2) != lay) continue;
        if (__abs(rb[q] - px) < REACH && __abs(rb[q + 1] - pz) < REACH) return k;
    }
    return -1;
}

/* is (x, z) in this room's camera k's zone, grown by m */
int in_zone(int k, int x, int z, int m) {
    int q;
    q = 9 + k * 10;
    if (((rb[q + 4] >> 10)/*SHAFT{*/ & 3/*}SHAFT*/) != lay) return 0;
    return x >= rb[q + 6] - m && x <= rb[q + 8] + m && z >= rb[q + 7] - m && z <= rb[q + 9] + m;
}

/* the camera whose zone he stands in (HYST past the edge of the one he has, so a step on the line does not flicker) */
int zone_camera() {
    int k, n;
    n = rb[8];
/*SHAFT{*/
    for (k = 0; k < n; k++)                       /* a shaft shot (house._shaft_shots) takes his stair first */
        if ((rb[9 + k * 10 + 4] >> 12) && in_zone(k, px, pz, 0)) return r_cam + k;
/*}SHAFT*/
    if (cam >= r_cam && cam < r_cam + n && in_zone(cam - r_cam, px, pz, HYST)) return cam;
    for (k = 0; k < n; k++)
        if (in_zone(k, px, pz, 0)) return r_cam + k;
    return r_cam;
}

/* RE's cut -- to a picture in hand. One that is not yet read is WANTED: the card reads it first, and the shot holds
   (or, coming through a door, the black does) until it is in */
void choose_camera() {
    int t;
    t = zone_camera();
    want = -1;
    if (ready(t)) cam = t;
    else want = t;
}

int kbit(int k) { return KB[k]; }

/* does a lock's combo give way to the keys held */
int opens(int c) {
    return (hc & 3) >= (c & 3) && ((hc >> 2) & 3) >= ((c >> 2) & 3) && ((hc >> 4) & 3) >= ((c >> 4) & 3);
}

int key_here() {
    int k;
    for (k = 0; k < NKEY; k++)
        if (KEY[k * 4] == room && !got[k]) return k;
    return -1;
}

void play(int c) {
    if (clip != c) { clip = c; cf = 0; }
}

/* ---- THE START MENU. Terminal Limit's, made scary (title.py): one of two painted pictures, the lamp on or off by
   FLK; a pawn shambles down the corridor at him. Close enough, it waits there until the lamp goes out -- and when it
   comes back on, the pawn is at the far end again. A or START: NEW GAME (CONTINUE is painted grey: no saves yet).
   The card is read under it, the start room first. */
void title_frame(int press) {
    int lamp, h, o, g, cz, tw;
    tt = tt + 1;
    lamp = FLK[tt & 255];
    stream();
    if (press & (PAD_A | PAD_START)) {
        title = 0;
        fade = FADE / 2;                               /* he wakes as he comes through a door: out of the black */
        __poke(BG_SRC, 0);
        __poke(OL_BASE, 0);
        return;
    }
    if (tz > TNEAR) {
        tz = tz - SHAMBLE;
        tf = tf + 1;
        if ((tf >> 1) >= CLIP[3]) tf = 0;
        g = CLIP[2] + (tf >> 1);
    } else {
        if (!lamp) tz = TFAR;                          /* in the dark, gone */
        pf = pf + 1;
        if (pf >= CLIP[1]) pf = 0;
        g = CLIP[0] + pf;
    }
    __poke(CAM_X, TCAM_X);
    __poke(CAM_Y, TCAM_Y);
    __poke(CAM_Z, TCAM_Z);
    __poke(CAM_YAW, TCAM_YAW);
    __poke(CAM_PITCH, TCAM_PITCH);
    __poke(BG_SRC, lamp ? TBG_LIT : TBG_DIM);
    __poke(PLATE_BASE, 0);
    o = DESC_AT + 10;
    __poke(o + 1, V0 + g * VS0);
    __poke(o + 3, C0 + g * CS0);
    __poke(o + 6, V1 + g * VS1);
    __poke(o + 8, C1 + g * CS1);
    cz = tz >> GRID_SH;
    if (cz < 0) cz = 0;
    if (cz >= TL_GH) cz = TL_GH - 1;
    tw = TLIT[(lamp ? 0 : TL_GH) + cz];
    for (h = 0; h < 2; h++) {
        o = OL_BASE + 1 + h * 6;
        __poke(o, DESC_AT + 10 + h * 5);
        __poke(o + 1, TPAWN_X);
        __poke(o + 2, 0);
        __poke(o + 3, tz);
        __poke(o + 4, 512);
        __poke(o + 5, OBJ_CART | OBJ_CULL | tw);
    }
    __poke(OL_BASE, 2);
}

/* ---- THE PAUSE (pause.py): START, from play. Two tabs, L / R: ITEMS -- the handgun and the keys he holds turning in
   eight slots, a red cursor the d-pad moves, the chosen one turning in the window with its name (A brings it close,
   B lets it go); MAP -- the folded house's floors in layers, the rooms he has been in and the floors whose map he
   holds; UP / DOWN light a floor; a marker turns over his room. START or B: back to play. The card is read on. */
/* byte i of w (the machine shifts by constants only) */
int byte_of(int w, int i) {
    if (i == 0) return w & 255;
    if (i == 1) return (w >> 8) & 255;
    if (i == 2) return (w >> 16) & 255;
    return (w >> 24) & 255;
}

int put(int n, int desc, int x, int y, int z, int yaw, int fl) {
    int o;
    o = OL_BASE + 1 + n * 6;
    __poke(o, desc);
    __poke(o + 1, x);
    __poke(o + 2, y);
    __poke(o + 3, z);
    __poke(o + 4, yaw);
    __poke(o + 5, fl);
    return n + 1;
}

void pause_frame(int press) {
    int k, n, ni, it, w, row, m, d;
    if (press & PAD_START) { paused = 0; return; }
    if (press & PAD_B) {
        if (exam) exam = 0;
        else { paused = 0; return; }
    }
    if (HAS_MAP && (press & (PAD_L | PAD_R))) { tab = 1 - tab; exam = 0; }
    stream();
    spin = (spin + 5) & 1023;
    n = 0;
    __poke(PLATE_BASE, 0);
    if (tab == 0) {
        ni = 1;
        inv[0] = 0;                                    /* the handgun */
        for (k = 1; k < 4; k++)
            if (held & KB[k]) { inv[ni] = k; ni = ni + 1; }
        if (!exam) {
            if (press & (PAD_LEFT | PAD_RIGHT)) slot = slot ^ 1;
            if ((press & PAD_UP) && slot >= 2) slot = slot - 2;
            if ((press & PAD_DOWN) && slot < 6) slot = slot + 2;
        }
        if ((press & PAD_A) && slot < ni) exam = 1 - exam;
        __poke(CAM_X, 0); __poke(CAM_Y, 0); __poke(CAM_Z, 0); __poke(CAM_YAW, 0); __poke(CAM_PITCH, 0);
        __poke(BG_SRC, PBG_ITEMS);
        for (k = 0; k < ni; k++) n = put(n, IDESC + inv[k] * 5, SX[k], SY[k], UIZ, spin, OBJ_CART);
        if (!exam) n = put(n, CDESC, SX[slot], SY[slot], UIZ, 0, OBJ_CART);
        if (slot < ni) {
            it = inv[slot];
            n = put(n, IDESC + it * 5, exam ? EXXN : EXX, exam ? EXYN : EXY, exam ? EXZN : EXZ, (spin * 2) & 1023, OBJ_CART);
            __poke(PLATE_BASE, 1);
            __poke(PLATE_BASE + 1, FAR_UI + it * NAME_WORDS);
            __poke(PLATE_BASE + 2, NAME_AT);
            __poke(PLATE_BASE + 3, NAME_WH);
            __poke(PLATE_BASE + 4, 0);
        }
    } else {
        if ((press & PAD_UP) && mfloor < 3) mfloor = mfloor + 1;
        if ((press & PAD_DOWN) && mfloor > 0) mfloor = mfloor - 1;
        __poke(CAM_X, MCAM_X); __poke(CAM_Y, MCAM_Y); __poke(CAM_Z, MCAM_Z);
        __poke(CAM_YAW, MCAM_YAW); __poke(CAM_PITCH, MCAM_PITCH);
        __poke(BG_SRC, PBG_MAP);
        for (k = 0; k < 16; k++) mask[k] = 0;
        for (k = 0; k < NROOM; k++) {                  /* a room's cells, a byte each: 128 | column << 4 | row */
            w = ROOMMAP[k];
            for (d = 0; d < 4; d++) {
                m = byte_of(w, d);
                if (m & 128) {
                    row = m & 15;
                    if (visited[k] || (held & KB[4 + (row >> 2)])) mask[row] = mask[row] | KB[(m >> 4) & 7];
                }
            }
        }
        for (k = 0; k < 16; k++) {
            m = k * 16 + mask[k];
            if (MAPN[m]) {
                d = k * 5;
                MDESC[d] = MAPNV[k] | MAPN[m] << 16;
                MDESC[d + 1] = MAPV[k];
                MDESC[d + 2] = MAPF[m];
                MDESC[d + 3] = MAPC[m];
                MDESC[d + 4] = MAP_SHIFT;
                n = put(n, MDESC + d, 0, 0, 0, 0, OBJ_CART | ((k >> 2) == mfloor ? 0 : MAP_DIM));
            }
        }
        if (ROOMMAP[room]) n = put(n, IDESC + 5, RPX[room], RPY[room] + lay * LAYER_Q, RPZ[room], spin, OBJ_CART);
    }
    __poke(OL_BASE, n);
}

void frame() {
    int pad, press, sp, nx, nz, d, b, g, h, k, n, tw, j, t;
    if (!booted) {
        booted = 1;
        for (k = 0; k < NSTREAM; k++) slot_of[k] = -1;
        for (k = 0; k < NSLOT; k++) ang_of[k] = -1;
        want = -1;
        arrive = -1;
        fade = FADE / 2;                               /* he wakes as he comes through a door: out of the black */
        fade_room = START_ROOM;
        fade_door = START_DOOR;
        clip = 0;
        if (TITLE) {                                   /* the start menu first; the card read from the start room */
            title = 1;
            fade = 0;
            room = START_ROOM;
            order_rooms();
            tz = TFAR;
        }
    }
    pad = __peek(PAD);
    press = pad & ~prev;
    prev = pad;
    sp = 0;
    if (up < UP_CH) {                                  /* the item names, into the far memory's last words */
        __poke(DMA2_SRC, UIW + up * 1024);
        __poke(DMA2_DST, sbuf);
        __poke(DMA2_LEN, (up == UP_CH - 1) ? UP_N - up * 1024 : 1024);
        __poke(DMA2_GO, 1);
        __poke(FAR_ADDR, FAR_UI + up * 1024);
        __poke(FAR_DMEM, sbuf);
        __poke(FAR_LEN, (up == UP_CH - 1) ? UP_N - up * 1024 : 1024);
        __poke(FAR_GO, FAR_STORE);
        up = up + 1;
    }
    if (paused) {
        pause_frame(press);
        return;
    }
    if (title) {
        title_frame(press);
        return;
    }

    if (arrive >= 0) place();                          /* the record landed at the end of the last frame */
    if (fade) {
        if (fade == FADE / 2) go_room(fade_room, fade_door);
        if (fade == FADE / 2 - 1 && cam < 0) {
            /* the black holds: the picture behind the door is still on its way from the card */
        } else {
            fade = fade - 1;
        }
        play(0);
    } else if ((press & PAD_START) && arrive < 0 && cam >= 0) {
        paused = 1;
        tab = 0;
        exam = 0;
        slot = 0;
        if (ROOMMAP[room]) mfloor = (byte_of(ROOMMAP[room], lay) & 15) >> 2;
        __poke(PLATE_BASE, 0);
        __poke(OL_BASE, 0);
        return;
    } else if (fallt) {                                /* through the floor: he sinks, then the black */
        py = py - FALLV;
        fallt = fallt - 1;
        if (!fallt) { fade = FADE; py = 0; }
        play(0);
    } else if (clim) {                                 /* ON A LADDER: UP climbs, DOWN goes down; at an end he steps off */
        k = r_ld + 1 + (clim - 1) * 9;
        if (pad & PAD_UP) {
            py = py + CLIMB;
            play(1);
            if (py >= lev_h(rb[k + 4])) {
                py = lev_h(rb[k + 4]);
                lay = rb[k + 4];
                px = rb[k + 7];
                pz = rb[k + 8];
                clim = 0;
            }
        } else if (pad & PAD_DOWN) {
            py = py - CLIMB;
            play(1);
            if (py <= lev_h(rb[k + 3])) {
                py = lev_h(rb[k + 3]);
                lay = rb[k + 3];
                px = rb[k + 5];
                pz = rb[k + 6];
                head = (head + 512) & 1023;
                clim = 0;
            }
        } else play(0);
        for (k = 0; k < NPAWN; k++)
            if (ZR[k] == room) shamble(k);
    } else if (pm || ride) {                           /* AN ELEVATOR CAR: at the panel, UP / DOWN choose the floor,
                                                          A rides there, B steps back; riding, the counter steps */
        play(0);
        if (ride) {
            ride = ride - 1;
            if ((ride & (RIDE_F - 1)) == 0) carf[room] = carf[room] + ((tgt > carf[room]) ? 1 : -1);
            if (!ride) carf[room] = tgt;
        } else {
            n = rb[r_li + 3];
            if ((press & PAD_UP) && sel < n - 1) sel = sel + 1;
            if ((press & PAD_DOWN) && sel > 0) sel = sel - 1;
            if (press & PAD_B) pm = 0;
            if (press & PAD_A) {
                pm = 0;
                if (sel != carf[room]) { tgt = sel; ride = __abs(sel - carf[room]) * RIDE_F; }
            }
        }
    } else {
        if (pad & PAD_R) {
            play(3);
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
            if (free_at(nx, pz)) { px = nx; py = height(px, pz, lay); }
            if (free_at(px, nz)) { pz = nz; py = height(px, pz, lay); }
            k = level_after(px, pz, lay);              /* (only where he fits on the other level) */
            if (k != lay) {
                n = lay;
                lay = k;
                if (!free_at(px, pz)) lay = n;
            }
            n = rb[r_ho];                              /* a broken floor under him: he goes through */
            for (k = 0; k < n && lay == 0; k++) {
                b = r_ho + 1 + k * 7;
                if (px > rb[b] && px < rb[b + 2] && pz > rb[b + 1] && pz < rb[b + 3]) {
                    fallt = FALL_T;
                    fade_room = rb[b + 4];
                    fade_door = FALL_DOOR;
                    fallx = rb[b + 5];
                    fallz = rb[b + 6];
                }
            }
        }
        for (k = 0; k < NPAWN; k++)
            if (ZR[k] == room) shamble(k);
        if ((press & PAD_A) && !fallt) {
            d = key_here();
            n = rb[r_ld];
            b = -1;                                    /* a ladder's foot or head in reach: he takes hold */
            for (k = 0; k < n; k++) {
                t = r_ld + 1 + k * 9;
                if (lay == rb[t + 3] && __abs(rb[t + 5] - px) < REACH && __abs(rb[t + 6] - pz) < REACH) b = k;
                if (lay == rb[t + 4] && __abs(rb[t + 7] - px) < REACH && __abs(rb[t + 8] - pz) < REACH) b = k;
            }
            if (b >= 0) {
                t = r_ld + 1 + b * 9;
                clim = b + 1;
                if (lay == rb[t + 4]) py = lev_h(rb[t + 4]);
                else py = lev_h(rb[t + 3]);
                lay = rb[t + 3];                       /* (on it, he is of its foot's level: its shots) */
                px = rb[t];
                pz = rb[t + 1];
                head = rb[t + 2];
                d = -2;
            } else if (rb[r_li] && __abs(rb[r_li + 1] - px) < REACH && __abs(rb[r_li + 2] - pz) < REACH) {
                pm = 1;                                /* the car's panel */
                sel = carf[room];
                d = -2;
            }
            if (d == -2) {
            } else if (d >= 0 && lay == 0 && __abs(KEY[d * 4 + 2] - px) < REACH && __abs(KEY[d * 4 + 3] - pz) < REACH) {
                got[d] = 1;
                held = held | kbit(KEY[d * 4 + 1]);
                if (KEY[d * 4 + 1] < 4) hc = hc + KB[(KEY[d * 4 + 1] - 1) * 2];
            } else {
                d = door_here();
                if (d >= 0) {
                    t = DTO[r_door + d];
                    if ((t >> 16) && !opens(t >> 16)) {
                        nope = 1;
                    } else {
                        fade = FADE;
                        fade_room = t & 4095;
                        fade_door = (t >> 12) & 15;
                    }
                }
            }
        }
        if (nope) nope = nope + 1;
        if (nope > 40) nope = 0;
    }

    /* the clip: a frame a frame, round and round (back steps play the walk backward) */
    cf = cf + 1;
    if (cf >= CLIP[clip * 2 + 1]) cf = (clip == 3) ? CLIP[7] - 1 : 0;
    g = CLIP[clip * 2] + ((sp < 0 && clip == 1) ? CLIP[3] - 1 - cf : cf);
    __poke(DESC_AT + 1, V0 + g * VS0);
    __poke(DESC_AT + 3, C0 + g * CS0);
    __poke(DESC_AT + 6, V1 + g * VS1);
    __poke(DESC_AT + 8, C1 + g * CS1);
    pf = pf + 1;
    if (pf >= CLIP[1]) pf = 0;
    spin = (spin + 9) & 1023;

    /* the shot: the camera whose picture is in hand; black while a door turns or its record is in the air */
    if (arrive < 0) choose_camera();
    stream();
    if (fade || cam < 0 || arrive >= 0) {
        __poke(BG_SRC, 0);
        __poke(PLATE_BASE, 0);
        __poke(OL_BASE, 0);
        return;
    }
    b = 9 + (cam - r_cam) * 10;
    __poke(CAM_X, rb[b + 1]);
    __poke(CAM_Y, rb[b + 2]);
    __poke(CAM_Z, rb[b + 3]);
    __poke(CAM_YAW, rb[b + 4] & 1023);
    __poke(CAM_PITCH, rb[b + 5]);
    if (cam < NRES) {                                  /* in the CRAM: the backdrop */
        __poke(BG_SRC, rb[b]);
        __poke(PLATE_BASE, 0);
    } else {                                           /* read off the card: a plate the size of the glass */
        __poke(BG_SRC, 0);
        __poke(PLATE_BASE, 1);
        __poke(PLATE_BASE + 1, slot_of[cam - NRES] * FAR_STRIDE);
        __poke(PLATE_BASE + 2, 0);
        __poke(PLATE_BASE + 3, GLASS_WH);
        __poke(PLATE_BASE + 4, 0);
    }
    n = 0;
    tw = lit(0, px, pz, 32, 32, 32);
    for (h = 0; h < 2; h++) {
        int o;
        o = OL_BASE + 1 + n * 6;
        __poke(o, DESC_AT + h * 5);
        __poke(o + 1, px);
        __poke(o + 2, py);
        __poke(o + 3, pz);
        __poke(o + 4, head);
        __poke(o + 5, OBJ_CART | OBJ_CULL | tw);
        n = n + 1;
    }
    j = 0;
    for (k = 0; k < NPAWN; k++) {
        int dk, pg;
        if (ZR[k] == room && j < PAWN_SLOTS) {
            dk = DESC_AT + (j + 1) * 10;
            if (ZF[k] >= 0) pg = CLIP[2] + (ZF[k] >> 1);
            else {
                pg = pf + k * 23;
                while (pg >= CLIP[1]) pg = pg - CLIP[1];
                pg = pg + CLIP[0];
            }
            __poke(dk + 1, V0 + pg * VS0);
            __poke(dk + 3, C0 + pg * CS0);
            __poke(dk + 6, V1 + pg * VS1);
            __poke(dk + 8, C1 + pg * CS1);
            tw = lit(j + 1, ZX[k], ZZ[k], PAWN_R, PAWN_G, PAWN_B);
            for (h = 0; h < 2; h++) {
                int o;
                o = OL_BASE + 1 + n * 6;
                __poke(o, dk + h * 5);
                __poke(o + 1, ZX[k]);
                __poke(o + 2, 0);
                __poke(o + 3, ZZ[k]);
                __poke(o + 4, ZH[k]);
                __poke(o + 5, OBJ_CART | OBJ_CULL | tw);
                n = n + 1;
            }
            j = j + 1;
        }
    }
    d = key_here();
    if (d >= 0) {
        int o, kd;
        kd = KEY[d * 4 + 1];
        __poke(KDESC_AT + 3, KCSK[kd]);
        o = OL_BASE + 1 + n * 6;
        __poke(o, KDESC_AT);
        __poke(o + 1, KEY[d * 4 + 2]);
        __poke(o + 2, KEY_Y);
        __poke(o + 3, KEY[d * 4 + 3]);
        __poke(o + 4, spin);
        __poke(o + 5, OBJ_CART);
        n = n + 1;
    }
    if (rb[r_li]) {                                    /* the car's counter: the floor it is at, or the one chosen */
        int o, fl;
        fl = pm ? sel : carf[room];
        if (!pm || (spin & 64)) {
            o = OL_BASE + 1 + n * 6;
            __poke(o, DDESC + rb[r_li + 4 + fl] * 5);
            __poke(o + 1, CTR_X);
            __poke(o + 2, CTR_Y);
            __poke(o + 3, CTR_Z);
            __poke(o + 4, 0);
            __poke(o + 5, OBJ_CART);
            n = n + 1;
        }
    }
    __poke(OL_BASE, n);
    snap = 0;
}
