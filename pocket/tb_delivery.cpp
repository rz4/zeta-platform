// tb_delivery.cpp -- how deep does the cart's queue get, and does every word land?
// The whole path (pocket/loaderglass_sim.v): the bridge at a chosen pace, the loader, the machine's own boot_busy with
// the chip models behind it. The words that leave the loader are compared, kind, address and data, with the file's.
//
//   sim cart.zbin GAP [WORDS] [SHUFFLE]
//     GAP      bclks from a word to the next; the bridge cannot do better than 32 (64 bits, 2 an edge, 74.25 MHz)
//     WORDS    stop there (0: the whole file); never fewer than the resident image
//     SHUFFLE  1: the file's 128-word blocks in a scrambled order, which the marks must carry
#include <cstdio>
#include <cstdlib>
#include <vector>
#include "Vloaderglass_sim.h"
#include "Vloaderglass_sim___024root.h"
#include "verilated.h"
#define L(x) dut->rootp->loaderglass_sim__DOT__u_cart__DOT__##x
static Vloaderglass_sim* dut;
static long long tb, tc;
static bool bv, cv;
static std::vector<unsigned> file;
static std::vector<unsigned char> seen;
static long bad, landed, twice, over;
static unsigned peak, peak_kind;
static long t_words, clocks, last_at[3], worst[3];
static void core_edge() {
    clocks++;
    if (!dut->rootp->loaderglass_sim__DOT__cl_we) return;
    unsigned k = dut->rootp->loaderglass_sim__DOT__cl_kind, a = dut->rootp->loaderglass_sim__DOT__cl_addr;
    size_t i = (k > 0 ? Z_IMEM : 0) + (k > 1 ? Z_DMEM : 0) + a;
    if (landed >= t_words) return;                       // the signature
    if (i >= file.size() || file[i] != dut->rootp->loaderglass_sim__DOT__cl_data) { bad++; }
    else if (seen[i]++) twice++;
    landed++;
}
static void bedge() {
    for (;;) {
        if (tb <= tc) { bv = !bv; dut->bclk = bv; tb += 6734; dut->eval(); if (bv) return; }
        else { cv = !cv; dut->clk = cv; tc += 9645; dut->eval(); if (cv) core_edge(); }
    }
}
int main(int argc, char** argv) {
    FILE* f = fopen(argv[1], "rb"); unsigned w;
    if (!f) return 2;
    while (fread(&w, 4, 1, f) == 1) file.push_back(w);
    fclose(f);
    int gap = atoi(argv[2]);
    size_t n = argc > 3 && atol(argv[3]) ? atol(argv[3]) : file.size();
    bool shuffle = argc > 4 && atoi(argv[4]);
    if (n > file.size()) n = file.size();
    if (shuffle) n &= ~size_t(127);
    file.resize(n); seen.assign(n, 0); t_words = n;
    dut = new Vloaderglass_sim;
    dut->brst_n = dut->rst_n = 0;
    for (int i = 0; i < 20; i++) bedge();
    dut->brst_n = dut->rst_n = 1; dut->dataslot_allcomplete = 1;
    size_t blocks = n / 128;
    const unsigned mask = (1u << (DEPTH_LOG + 1)) - 1;
    for (size_t j = 0; j < n; j++) {
        size_t i = shuffle ? ((j / 128) * 7919 % blocks) * 128 + j % 128 : j;
        dut->bridge_addr = 0x10000000u + 4u * i; dut->bridge_wr_data = file[i]; dut->bridge_wr = 1;
        bedge(); dut->bridge_wr = 0;
        for (int g = 1; g < gap; g++) bedge();
        unsigned occ = (L(wptr) - L(rptr)) & mask;
        if (occ > peak) { peak = occ; peak_kind = i < Z_IMEM ? 0 : i < Z_IMEM + Z_DMEM ? 1 : 2; }
        if (occ > (1u << DEPTH_LOG)) over++;
    }
    long guard = 3000000;
    while (!dut->cart_ready && guard--) bedge();
    long miss = 0; for (auto s : seen) miss += !s;
    bool ok = !bad && !miss && !twice && !over && dut->cart_ready && !dut->cram_violation;
    printf("%s gap %d%s: %zu words, %ld wrong, %ld missing, %ld twice; deepest %u of %u (kind %u), %ld over; ready %d\n",
           ok ? "DELIVERY PASS" : "DELIVERY FAIL", gap, shuffle ? " shuffled" : "", n, bad, miss, twice, peak, 1u << DEPTH_LOG,
           peak_kind, over, (int)dut->cart_ready);
    return ok ? 0 : 1;
}
