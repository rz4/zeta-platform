// server.cpp -- the silicon frame server: the Verilated zeta_top behind the
// exact protocol the pygame cabinet speaks.
//
//   argv:   imem.hex dmem.hex [cram.hex]   (8-hex-digit words, one per
//           line; the third is the cart's CRAM segment, if it has one)
//   stdin:  8 bytes, 4 x 16 bits LE  the four pad words for the coming frame
//   stdout: ZW*ZH*3 bytes            the frame, raw RGB
//           then 800*2 bytes         the frame's 48 kHz samples, LE int16
//
// ZW/ZH arrive as -D flags from zeta/silicon.py, which reads spec.py --
// the single source of truth, as everywhere.
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>
#include "Vzeta_sim.h"
#include "Vzeta_sim___024root.h"   // (ZDBGMEM's peeks, and ZETA_SEQHIST's)
#include "verilated.h"

static Vzeta_sim* dut;
// THE FRAME METER. Enabled by the ZETA_CLK environment variable rather
// than a compile-time define, so ONE cached build serves both the gates
// and the measurement -- and so no gate's behaviour can depend on it.
// Every clock the machine spends between `start` and `frame_done` is a
// clock of the 864,000 the 60 Hz contract allows (51.84 MHz = 400*360*60*6).
static long g_clk = 0;
static void tick() {
    dut->clk = 0; dut->eval();
    dut->clk = 1; dut->eval();
    g_clk++;
}

static void boot(const char* path, int kind) {
    FILE* f = fopen(path, "r");
    if (!f) { fprintf(stderr, "cannot open %s\n", path); exit(2); }
    char line[64];
    unsigned addr = 0;
    while (fgets(line, sizeof line, f)) {
        dut->boot_kind = kind;
        dut->boot_addr = addr++;
        dut->boot_data = (unsigned)strtoul(line, nullptr, 16);
        dut->boot_we = 1;
        tick();
        dut->boot_we = 0;
        // a segment word becomes two CRAM halves (mirrored to both
        // chips); wait them out exactly as the real loader does
        long g = 40000;
        while (dut->boot_busy && g-- > 0) tick();
        if (g <= 0) { fprintf(stderr, "BOOT STUCK at %s word %u\n",
                              path, addr - 1); exit(4); }
    }
    dut->boot_we = 0;
    fclose(f);
}

// ---- START FROM A STATE (spec.STATE_*, the ZSS0 image) -------------------
// The machine's whole state between two frames is legislated, so the
// silicon can begin at frame N of a session without living through the N
// before it: boot the cart (for its CRAM segment and its card), then set
// every legislated field where the RTL keeps it. A tape is then costed in
// windows, in parallel, each from the law's own snapshot -- and the cross
// that follows a load is the proof that the legislated state is ALL of
// the state (tests/test_rewind.py, the silicon half). The same fields, by
// the same names, are what the Pocket's save-state hand-over must reach.
#define ZSND(x) dut->rootp->zeta_sim__DOT__u_top__DOT__u_snd__DOT__##x
static void load_state(const char* path) {
    FILE* f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "no state %s\n", path); exit(6); }
    static std::vector<unsigned char> b;      // the image, and its far tail
    { unsigned char t[65536]; size_t g;
      while ((g = fread(t, 1, sizeof t, f)) > 0) b.insert(b.end(), t, t + g); }
    size_t n = b.size();
    fclose(f);
    auto u32 = [&](size_t o) { return (uint32_t)b[o] | (uint32_t)b[o+1] << 8
                                    | (uint32_t)b[o+2] << 16 | (uint32_t)b[o+3] << 24; };
    const size_t want = 4 * (9 + Z_IMEM + Z_DMEM + 16 + 32) + 2 * Z_TEX + 16 * 256;
    if (n < want || u32(0) != 0x5A535330) {
        fprintf(stderr, "not a state image (%zu bytes, want %zu)\n", n, want); exit(6);
    }
    // THE FAR TAIL (spec.FAR_STATE_MAGIC): the touched pages, whole. A far
    // word is two columns of the part, low half first (zfar.v), and the
    // controller keeps no copy of any of it: the chip is all there is to
    // set. In the sim the power-on clear is off, so the rest is zeros.
    if (n > want) {
        const size_t PAGE = 4096;
        uint32_t pages = n >= want + 8 ? u32(want + 4) : 0;
        if (u32(want) != 0x5A465230 || !pages
                || n != want + 4 * (2 + (size_t)pages * (1 + PAGE))) {
            fprintf(stderr, "not a far tail (%zu bytes after the image)\n", n - want);
            exit(6);
        }
        size_t t = want + 8;
        for (uint32_t k = 0; k < pages; k++) {
            uint32_t pg = u32(t); t += 4;
            for (size_t i = 0; i < PAGE; i++, t += 4) {
                size_t a = ((size_t)pg * PAGE + i) * 2;
                if (pg >= 4096) exit(6);
                if (a >= 0x1ff0000) {
                    a -= 0x1ff0000;
                    dut->rootp->zeta_sim__DOT__u_sram__DOT__mem[a] = u32(t) & 0xffff;
                    dut->rootp->zeta_sim__DOT__u_sram__DOT__mem[a+1] = u32(t) >> 16;
                    continue;
                }
                dut->rootp->zeta_sim__DOT__u_far_chip__DOT__mem[a] = u32(t) & 0xFFFF;
                dut->rootp->zeta_sim__DOT__u_far_chip__DOT__mem[a + 1] = u32(t) >> 16;
            }
        }
    }
    auto* r = dut->rootp;
    size_t o = 8;
    r->zeta_sim__DOT__u_top__DOT__frame_no = u32(o); o += 4;
    dut->trapped = u32(o) & 1; o += 4;
    ZSND(lfsr) = u32(o) & 0x7FFF; o += 4;
    r->zeta_sim__DOT__u_top__DOT__n_copy = u32(o) & 0xFF; o += 12;   // copied; staged
    r->zeta_sim__DOT__u_top__DOT__c_lat = u32(o) & 0xFF; o += 4;     // and counted are
    for (int i = 0; i < Z_IMEM; i++, o += 4) {                       // the card model's;
        r->zeta_sim__DOT__u_far_chip__DOT__mem[0x1ff0000 + 2 * i] = u32(o) & 0xFFFF;  // IMEM is in the
        r->zeta_sim__DOT__u_far_chip__DOT__mem[0x1ff0000 + 2 * i + 1] = u32(o) >> 16; // SRAM (frontier 19)
    }
    memset(&r->zeta_sim__DOT__u_top__DOT__u_vm__DOT__cval, 0,         // ...and the cache
           sizeof r->zeta_sim__DOT__u_top__DOT__u_vm__DOT__cval);     // forgets it all
    for (int i = 0; i < Z_DMEM; i++, o += 4)
        r->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[i] = u32(o);
    for (int c = 0; c < 16; c++, o += 4) ZSND(phm)[c] = u32(o) & 0xFFFFFF;
    ZSND(coldv) = 0;                        // (build 127: the phases are words now)
    // THE HEARD RING. heard[0] is what the next frame's program reads: the
    // silicon wrote it into DMEM during the frame just ended, where the law
    // writes it at the top of the next. heard[1] is the bank the frame
    // just ended filled, which the next frame's readback collects.
    for (int c = 0; c < 16; c++, o += 4)
        r->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[Z_AUD + c] = u32(o);
    // the seal is its own cell at a frame's end (spec.REG_SEAL)
    r->zeta_sim__DOT__u_top__DOT__seal =
        r->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[Z_SEAL];
    for (int c = 0; c < 16; c++, o += 4)
        ZSND(amem)[((ZSND(abank) ? 0 : 1) << 4) | c] = u32(o) & 0xFFFFFF;
    for (int i = 0; i < Z_TEX; i++, o += 2)
        r->zeta_sim__DOT__u_top__DOT__u_gpu__DOT__tmem[i] = (b[o] | b[o+1] << 8) & 0x7FFF;
    // the sixteen wave tables: one memory now, a voice's 64 words together.
    // The samples the mixer holds are FETCHED from it, so a round is asked
    // for (ri = 0) and runs before the first tick, as after any page load.
    for (int i = 0; i < 16; i++)
        for (int w = 0; w < 64; w++)
            ZSND(wmem)[64 * i + w] = u32(o + 256 * i + 4 * w);
    ZSND(ri) = 0; ZSND(adv) = 0; ZSND(pend) = 0;
    dut->eval();
}

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    if (argc < 3) { fprintf(stderr, "usage: sim imem.hex dmem.hex\n"); return 2; }
    dut = new Vzeta_sim;
    dut->rst_n = 0; dut->start = 0; dut->boot_we = 0; dut->core_en = 0;
    for (int i = 0; i < 4; i++) tick();
    dut->rst_n = 1; tick();
    // the hardware holds the CONSOLE in reset until the cart is complete,
    // while CRAM and its boot path stay awake -- boot exactly that way, or
    // a segment write that only works out of reset passes here and fails
    // on glass (build 29)
    dut->core_en = 0;
    boot(argv[1], 0);
    boot(argv[2], 1);
    if (argc > 3) boot(argv[3], 2);      // the CRAM segment
    dut->core_en = 1;
    for(int n=0;!dut->mem_live;++n) {
        if(n>2000000){fprintf(stderr,"F36 migration timeout\n");return 9;}
        tick();
    }                    // cart complete: run
    for (int i = 0; i < 8; i++) tick();
    if (const char* sp = getenv("ZETA_STATE")) load_state(sp);
#ifdef ZDBGMEM
    // peeks take LOGICAL half addresses; the restride translation
    // (cram_fb.v's law) maps them to where the fabric really put them
    auto tr = [](unsigned l) { return l + 2 * (l / 126); };
    for (unsigned a = 0x2007C; a < 0x20084; a++)
        fprintf(stderr, "PB2 a=%05x c0=%04x c1=%04x\n", a,
                dut->rootp->zeta_sim__DOT__u_chip0__DOT__mem[tr(a)],
                dut->rootp->zeta_sim__DOT__u_chip1__DOT__mem[tr(a)]);
    for (unsigned a = 0x20020; a < 0x20028; a++)
        fprintf(stderr, "POSTBOOT a=%05x c0=%04x c1=%04x\n", a,
                dut->rootp->zeta_sim__DOT__u_chip0__DOT__mem[tr(a)],
                dut->rootp->zeta_sim__DOT__u_chip1__DOT__mem[tr(a)]);
#endif

    static unsigned char fbuf[ZW * ZH * 3];
    unsigned char pb[8];
    while (fread(pb, 1, 8, stdin) == 8) {
        dut->pad = pb[0] | (pb[1] << 8);
        dut->pad_x = (uint64_t)(pb[2] | (pb[3] << 8))
                   | (uint64_t)(pb[4] | (pb[5] << 8)) << 16
                   | (uint64_t)(pb[6] | (pb[7] << 8)) << 32;
        static const bool meter = getenv("ZETA_CLK") != nullptr;
        long clk0 = g_clk;
        dut->start = 1; tick(); dut->start = 0;
        long guard = 50L * 1000 * 1000;
        // THE SEQUENCER'S STATE HISTOGRAM (frontier phase A): which of
        // zseq's states each clock of the frame was spent in, sampled here
        // in the harness -- no RTL counter, so nothing in the bitstream
        static const bool seqhist = getenv("ZETA_SEQHIST") != nullptr;
        static unsigned long hist[128], hold[16], top[64], gw[8], band[64][4];
        static unsigned long bh[16][128];
        if (seqhist) for (int i = 0; i < 16; i++) for (int j = 0; j < 128; j++) bh[i][j] = 0;
        if (seqhist) for (int i = 0; i < 64; i++) for (int j = 0; j < 4; j++) band[i][j] = 0;
        if (seqhist) for (int i = 0; i < 64; i++) top[i] = 0;
        if (seqhist) for (int i = 0; i < 8; i++) gw[i] = 0;
        if (seqhist) for (int i = 0; i < 128; i++) hist[i] = 0;
        if (seqhist) for (int i = 0; i < 16; i++) hold[i] = 0;
        static const bool vpmdbg = getenv("ZETA_VPMDBG") != nullptr;
        long pfn = 0;
        while (!dut->frame_done && guard-- > 0) {
            if (vpmdbg && (dut->rootp->zeta_sim__DOT__u_top__DOT__st & 127) == 103) pfn++;
            tick();
            if (seqhist) {
                unsigned q = dut->rootp->zeta_sim__DOT__u_top__DOT__u_seq__DOT__st & 127;
                hist[q]++;
                // a hold (S_DLE 5, S_FE 40) against the rasterizer's state:
                // WHAT the held triangle is waiting behind
                unsigned g = dut->rootp->zeta_sim__DOT__u_top__DOT__u_gpu__DOT__st & 7;
                if (q == 5) hold[g]++;
                if (q == 40) hold[8 + g]++;
                // THE FRAME'S OWN STATE, and inside the paint (I_GW = 6)
                // WHAT THE BAND IS WAITING ON, first cause wins:
                //   0 the sequencer   1 the rasterizer clearing
                //   2 walking         3 flushing   4 triangles still queued
                //   5 the write FIFO draining to PSRAM (fb_widle low)
                //   6 nothing (the band-end handshake itself)
                unsigned t = dut->rootp->zeta_sim__DOT__u_top__DOT__st & 63;
                top[t]++;
                if (t == 6) {
                    auto *r = dut->rootp;
                    bool sd = r->zeta_sim__DOT__u_top__DOT__seq_ran || r->zeta_sim__DOT__u_top__DOT__seq_done;
                    bool qe = r->zeta_sim__DOT__u_top__DOT__tq_wp == r->zeta_sim__DOT__u_top__DOT__tq_rp;
                    int c = !sd ? 0 : g == 1 ? 1 : g == 3 ? 2 : g == 4 ? 3
                          : !qe ? 4 : !r->zeta_sim__DOT__u_top__DOT__fb_widle ? 5 : 6;
                    gw[c]++;
                    // PER BAND: its clocks, the sequencer's share (not yet
                    // done), the rasterizer's walk, the sequencer's holds
                    unsigned b = r->zeta_sim__DOT__u_top__DOT__tpass & 63;
                    band[b][0]++;
                    bh[b & 15][q]++;
                    if (!sd) band[b][1]++;
                    if (g == 3) band[b][2]++;
                    if (q == 5 || q == 40) band[b][3]++;
                }
            }
        }
        if (seqhist) {
            fprintf(stderr, "SEQ");
            for (int i = 0; i < 128; i++) if (hist[i]) fprintf(stderr, " %d:%lu", i, hist[i]);
            fprintf(stderr, "\n");
            // gpu states: 0 idle, 1 clr, 2 wait, 3 walk, 4 flush
            fprintf(stderr, "HOLD dle");
            for (int i = 0; i < 8; i++) fprintf(stderr, " %lu", hold[i]);
            fprintf(stderr, " fe");
            
            for (int i = 0; i < 8; i++) fprintf(stderr, " %lu", hold[8 + i]);
            fprintf(stderr, "\n");
            for (int b = 0; b < 16; b++) {
                bool any = false;
                for (int i = 0; i < 128; i++) any |= bh[b][i] != 0;
                if (!any) continue;
                fprintf(stderr, "BH %d", b);
                for (int i = 0; i < 128; i++) if (bh[b][i]) fprintf(stderr, " %d:%lu", i, bh[b][i]);
                fprintf(stderr, "\n");
            }
            fprintf(stderr, "TOP");
            for (int i = 0; i < 64; i++) if (top[i]) fprintf(stderr, " %d:%lu", i, top[i]);
            for (int b = 0; b < 64; b++) if (band[b][0])
                fprintf(stderr, " | B%d %lu %lu %lu %lu", b, band[b][0], band[b][1], band[b][2], band[b][3]);
            fprintf(stderr, " | GW seq %lu clr %lu walk %lu flush %lu queued %lu fifo %lu none %lu\n",
                    gw[0], gw[1], gw[2], gw[3], gw[4], gw[5], gw[6]);
        }
        if (guard <= 0) { fprintf(stderr, "frame wedged\n"); return 3; }
        if (meter) {
            // meter is {blkd,seq,stall,idle,walk,clr}, six 32-bit fields
            const unsigned* m = (const unsigned*)&dut->meter;
            fprintf(stderr, "CLK %ld clr=%u walk=%u idle=%u stall=%u "
                            "seq=%u blkd=%u skp=%u evload=%u evfire=%u\n", g_clk - clk0,
                    m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8]);
        }
#ifdef ZDBGMEM
        {
            static int fn = 0;
            fprintf(stderr, "SEGWORDS f%d w63=%08x w64=%08x w0=%08x w1=%08x\n", fn,
                dut->rootp->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[15616+63],
                dut->rootp->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[15616+64],
                dut->rootp->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[15616+0],
                dut->rootp->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[15616+1]);
            fprintf(stderr, "F%d fb0=%04x,%04x fb1=%04x,%04x "
                    "c1seg=%04x,%04x,%04x,%04x blit_on=%d "
                    "front=%d bleft=%d\n", fn++,
                    dut->rootp->zeta_sim__DOT__u_chip0__DOT__mem[0],
                    dut->rootp->zeta_sim__DOT__u_chip0__DOT__mem[1],
                    dut->rootp->zeta_sim__DOT__u_chip1__DOT__mem[0],
                    dut->rootp->zeta_sim__DOT__u_chip1__DOT__mem[1],
                    dut->rootp->zeta_sim__DOT__u_chip1__DOT__mem[0x20020 + 2 * (0x20020 / 126)],
                    dut->rootp->zeta_sim__DOT__u_chip1__DOT__mem[0x20021 + 2 * (0x20021 / 126)],
                    dut->rootp->zeta_sim__DOT__u_chip1__DOT__mem[0x20022 + 2 * (0x20022 / 126)],
                    dut->rootp->zeta_sim__DOT__u_chip1__DOT__mem[0x20023 + 2 * (0x20023 / 126)],
                    (int)dut->rootp->zeta_sim__DOT__u_top__DOT__blit_on,
                    (int)dut->rootp->zeta_sim__DOT__u_top__DOT__u_fb__DOT__front,
                    (int)dut->rootp->zeta_sim__DOT__u_top__DOT__b_left);
        }
#endif
        for (int y = 0; y < ZH; y++) {         // line-buffered readout
            dut->line_no = y;
            dut->line_req = 1; tick(); dut->line_req = 0;
            long lg = 4000;
            while (!dut->line_rdy && lg-- > 0) tick();
            if (lg <= 0) { fprintf(stderr, "line %d wedged\n", y); return 4; }
            for (int x = 0; x < ZW; x++) {
                dut->px_addr = ((y & 1) << 9) | x;
                tick();                    // registered read: one edge
                unsigned rgb = dut->px_rgb;
                int i = y * ZW + x;
                fbuf[3 * i]     = (rgb >> 16) & 0xFF;
                fbuf[3 * i + 1] = (rgb >> 8) & 0xFF;
                fbuf[3 * i + 2] = rgb & 0xFF;
            }
        }
        if (dut->cram_violation) { fprintf(stderr, "CRAM VIOLATION\n"); return 5; }
        if (vpmdbg) {
            auto *r = dut->rootp;
            fprintf(stderr, "VPM lat=%u pval=%08x trapped=%d pf_ticks=%ld ok=%u bad=%u nfr=%u mark0=%u\n",
                    (unsigned)r->zeta_sim__DOT__u_top__DOT__vpm_lat, (unsigned)r->zeta_sim__DOT__u_top__DOT__pval,
                    (int)dut->trapped, pfn,
                    (unsigned)r->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[13000],
                    (unsigned)r->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[13001],
                    (unsigned)r->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[13003],
                    (unsigned)r->zeta_sim__DOT__u_top__DOT__u_vm__DOT__dmem[13010]);
        }
        fwrite(fbuf, 1, sizeof fbuf, stdout);
        static unsigned char abuf[800 * 2];
        for (int s = 0; s < 800; s++) {          // one tick per sample
            // THE EVENT LIST needs clocks. On glass the ticks are ~900
            // apart and a whole frame's events drain between them; here
            // they were back to back, so wait the engine out. Free when
            // a frame carries no events, which is most of them.
            long eg = 1000;
            while (dut->snd_busy && eg-- > 0) tick();
            dut->snd_tick = 1; tick(); dut->snd_tick = 0;
            tick();                 // the mixer sums in two beats (B5): the
                                    // sample lands one clock after its tick
            unsigned v = dut->snd_sample & 0xFFFF;
            abuf[2 * s] = v & 0xFF;
            abuf[2 * s + 1] = (v >> 8) & 0xFF;
        }
        fwrite(abuf, 1, sizeof abuf, stdout);
        fflush(stdout);
    }
    delete dut;
    return 0;
}
