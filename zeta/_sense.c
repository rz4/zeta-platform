/* THE SENSES' FILL, compiled (zeta/gpu.py SENSE_ONLY; replays only). The same arithmetic as gpu._fill's coverage,
   depth test and opaque commit, one pixel at a time: subpixel centres, the three edge functions (either winding),
   the depth plane in ZFP fixed point clamped to [0, ZFAR], draws iff z <= stored. A blended face tests and never
   writes. The tile clip masks the writes after the arithmetic (or, naive, shortens the box first). Returns 1 iff
   the watched pixel was committed by this face. Built on first use; without a compiler gpu.py keeps numpy's. */
#include <stdint.h>

#define SUB 4
#define HALF (1 << (SUB - 1))
#define ZFP 8
#define ZFAR 0xFFFF
#define W 320
#define H 288

static int64_t mn3(int64_t a, int64_t b, int64_t c) { int64_t m = a < b ? a : b; return m < c ? m : c; }
static int64_t mx3(int64_t a, int64_t b, int64_t c) { int64_t m = a > b ? a : b; return m > c ? m : c; }

int sense_fill(int64_t x0, int64_t y0, int64_t x1, int64_t y1, int64_t x2, int64_t y2,
               int64_t z0, int64_t dzdx, int64_t dzdy,
               int has_clip, int naive, int64_t cx0, int64_t cy0, int64_t cx1, int64_t cy1,
               int opaque, int64_t oid, int has_id, int64_t *zbuf, int64_t *idbuf, int64_t wy, int64_t wx)
{
    int64_t lo_x = mn3(x0, x1, x2) >> SUB, hi_x = mx3(x0, x1, x2) >> SUB;
    int64_t lo_y = mn3(y0, y1, y2) >> SUB, hi_y = mx3(y0, y1, y2) >> SUB;
    if (lo_x < 0) lo_x = 0;
    if (lo_y < 0) lo_y = 0;
    if (hi_x > W - 1) hi_x = W - 1;
    if (hi_y > H - 1) hi_y = H - 1;
    if (has_clip && naive) {
        if (cx0 > lo_x) lo_x = cx0;
        if (cy0 > lo_y) lo_y = cy0;
        if (cx1 < hi_x) hi_x = cx1;
        if (cy1 < hi_y) hi_y = cy1;
    }
    int hit = 0;
    for (int64_t y = lo_y; y <= hi_y; y++) {
        int64_t ys = (y << SUB) + HALF;
        for (int64_t x = lo_x; x <= hi_x; x++) {
            int64_t xs = (x << SUB) + HALF;
            int64_t e0 = (x1 - x0) * (ys - y0) - (y1 - y0) * (xs - x0);
            int64_t e1 = (x2 - x1) * (ys - y1) - (y2 - y1) * (xs - x1);
            int64_t e2 = (x0 - x2) * (ys - y2) - (y0 - y2) * (xs - x2);
            if (!((e0 >= 0 && e1 >= 0 && e2 >= 0) || (e0 <= 0 && e1 <= 0 && e2 <= 0)))
                continue;
            int64_t zfp = (z0 << ZFP) + (xs - x0) * dzdx + (ys - y0) * dzdy;
            int64_t z = zfp >> ZFP;
            if (z < 0) z = 0;
            if (z > ZFAR) z = ZFAR;
            int64_t *zp = zbuf + y * W + x;
            if (z > *zp)
                continue;
            if (has_clip && !naive && (x < cx0 || x > cx1 || y < cy0 || y > cy1))
                continue;
            if (opaque) {
                *zp = z;
                if (has_id)
                    idbuf[y * W + x] = oid;
            }
            if (y == wy && x == wx)
                hit = 1;
        }
    }
    return hit;
}
