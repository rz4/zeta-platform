// zeta_top.v -- the whole console: zvm + zgpu + framebuffer, sequenced per
// spec.py's frame contract. One `start` pulse = one frame:
//   latch frame counter and pad into DMEM -> run the VM -> paint the frame.
// A trapped VM (a cart bug) skips straight to painting, frozen, exactly as
// vm.py's frame() returns early -- the last good state stays on screen.
`default_nettype none

module zeta_top #(
    parameter FAR_CLEAR = 1,           // the far memory's zeros at power-on
    parameter FAR_INIT_WAIT = 12000    // (the simulation's part needs neither)
) (
    input  wire        clk,
    input  wire        far_clk_rd,     // clk half a clock late: zfar's read sample
    input  wire        rst_n,          // the machine: CRAM and its boot
                                       // path stay alive through loading
    input  wire        core_en,        // the CONSOLE: held off until the
                                       // cart is complete. Split because
                                       // the segment arrives while the
                                       // console is still held, and the
                                       // CRAM writer must be awake for it
                                       // (build 29: it was not, so the
                                       // segment never landed and neither
                                       // paged object rendered)
    input  wire        start,
    input  wire [15:0] pad,
    input  wire [47:0] pad_x,        // {pad 4, pad 3, pad 2} (frontier 38)
    // boot: stream the cart in before the first frame
    input  wire        boot_we,
    input  wire  [1:0] boot_kind,    // 0 IMEM, 1 DMEM, 2 CRAM segment
    input  wire        boot_done,   // the whole cart has arrived:
                                    // partial seg banks may flush
    input  wire [22:0] boot_addr,
    input  wire [31:0] boot_data,
    output reg         frame_done,   // 1-cycle pulse
    output wire        trapped,
    // THE TAPE'S TAP (pocket/zeta_tape.v): the pad word of this frame, at
    // the instant it is written to REG_PAD -- what a replay must feed back
    output wire        pad_stb,
    output wire [15:0] pad_word,
    output wire [47:0] pad_xword,    // ...and the other three, the same instant
    output wire [31:0] seal_word,    // ...and the seal as this frame began
    output reg         busy,
    output wire        boot_busy,      // hold the loader: a segment word
                                       // is still going into CRAM
    // THE PROGRAM'S SRAM (frontier 19, silicon/zimem.v): the console is its
    // master; a guest (the Pocket's tape recorder) borrows it through g_*
    output wire [16:0] sram_a,
    output wire [15:0] sram_do,
    output wire        sram_doe,
    input  wire [15:0] sram_di,
    output wire        sram_oe_n,
    output wire        sram_we_n,
    input  wire        g_req,
    output wire        g_gnt,
    input  wire [16:0] g_a,
    input  wire [15:0] g_do,
    input  wire        g_doe,
    input  wire        g_oe_n,
    input  wire        g_we_n,
    // sound: one sample per tick, from registers latched each frame
    input  wire        snd_tick,
    // the card port: a behavioral model in simulation, an APF adapter on
    // the Pocket -- the seam that keeps SD inside the cross
    output wire        sd_req,
    output wire        sd_save,      // this request writes the card
    output reg         sd_sw_we,     // ...and these carry the words to
    output reg  [9:0]  sd_sw_a,      // save, read out of DMEM at the
    output reg  [31:0] sd_sw_d,      // LATCH, before the command goes
    output wire [15:0] sd_slot,
    output wire [31:0] sd_off,
    output wire [12:0] sd_len,
    input  wire        sd_we,
    input  wire [31:0] sd_data,
    input  wire        sd_done,
    input  wire [31:0] card_diag0,   // the card's own counters, written
    input  wire [31:0] card_diag1,   // into DMEM each frame (CARD_DIAG)
    input  wire [31:0] card_diag2,
    output wire        snd_busy,   // events still pending this sample
`ifdef F38_STEREO
    output wire signed [15:0] snd_l, snd_r,
`endif
    output wire signed [15:0] snd_sample,
    // framebuffer line access (the CRAM front buffer): request a line,
    // wait for line_rdy, then read pixels at {line parity, x}; px_rgb is
    // REGISTERED (valid the cycle after px_addr)
    input  wire        line_req,
    input  wire [8:0]  line_no,
    output wire        line_rdy,
    input  wire [9:0]  px_addr,
    output wire [23:0] px_rgb,
    input  wire        swap_gate,    // level: buffer flip allowed (sim: 1)
    output wire        swap_pending, // a frame kick must wait this out
    // the CRAM chip pair
    input  wire        c0_wait,
    output wire [5:0]  c0_a,
    output wire [15:0] c0_dq_o,
    output wire        c0_dq_oe,
    input  wire [15:0] c0_dq_i,
    output wire c0_clk_en, c0_adv_n, c0_cre, c0_ce_n, c0_we_n, c0_oe_n,
    output wire c0_ce1_n,              // the second die (build 105)
    output wire c0_ub_n, c0_lb_n,
    input  wire        c1_wait,
    output wire [5:0]  c1_a,
    output wire [15:0] c1_dq_o,
    output wire        c1_dq_oe,
    input  wire [15:0] c1_dq_i,
    output wire c1_clk_en, c1_adv_n, c1_cre, c1_ce_n, c1_we_n, c1_oe_n,
    output wire c1_ce1_n,
    output wire c1_ub_n, c1_lb_n
,
    // GRADING (spec.GRADE_SRC): the video head's curve, written a level
    // at a time once per frame. The table lives THERE and not here,
    // because 32 words of registers on a bus is 1,024 flops and one
    // MLAB read at pixel rate is not.
    output reg         gr_on,    // ...and whether the curve is live
    output reg         gr_we,
    output reg  [4:0]  gr_a,
    output reg  [23:0] gr_d,
    output wire [415:0] co_flat,  // the compositor block,
                                  // for the video head
    output wire [287:0] meter,    // METER: {evfire,evload,skp,blkd,seq,stall,idle,walk,clr}
    // THE FAR MEMORY's part (spec.FAR_GO, silicon/zfar.v): the Pocket's
    // SDRAM. Its clock is this one inverted, made where the pins are.
    output wire [12:0] dram_a,
    output wire [1:0]  dram_ba,
    output wire [15:0] dram_dq_o,
    output wire        dram_dq_oe,
    input  wire [15:0] dram_dq_i,
    output wire        dram_ras_n,
    output wire        dram_cas_n,
    output wire        dram_we_n
);
  `include "params.vh"

  localparam I_IDLE = 7'd0, I_WF = 7'd1, I_WP = 7'd2, I_VK = 7'd3,
             I_VW = 7'd4, I_GK = 7'd5, I_GW = 7'd6, I_AUW = 7'd7,
             I_AUC = 7'd8, I_FIN = 7'd9,
             // the mover: read the four request cells, then stream the
             // segment into DMEM, all before the paint starts
             I_DRD = 7'd10, I_DCK = 7'd11, I_DBURST = 7'd12,
             I_DWAIT = 7'd13, I_DCLR = 7'd14, I_PW = 7'd15,
             // the texture page loader: 512 words -> 1024 texels,
             // after the mover, before the paint (spec.TEX_SRC)
             I_TXC = 7'd16, I_TXC2 = 7'd17, I_TXR = 7'd18,
             I_TXW = 7'd19, I_TXD = 7'd20, I_TXD2 = 7'd21,
             // the wave page loader: WAV_WORDS words, latched with the
             // audio registers so page and pitch land in one instant
             I_WVC = 7'd22, I_WVC2 = 7'd23, I_WVR = 7'd24,
             I_WVW = 7'd25, I_WVD = 7'd26,
             // the card: evaluated at the mover's own instant, then
             // copied out of staging when the legislated frame arrives
             I_CARD = 7'd27, I_CGO = 7'd28, I_CCLR = 7'd29,
             I_CRD = 7'd30, I_CWR = 7'd31, I_CWR2 = 7'd32,
             I_CDG = 7'd33, I_CDG2 = 7'd34, I_CDG3 = 7'd35,
             I_CDG4 = 7'd36, I_CSV = 7'd37, I_CSV2 = 7'd38,
             I_OVL = 7'd39, I_OCLR = 7'd40,
             // reading TEX_PAGE: which slot the next page load fills
             I_TXP = 7'd41, I_TXP2 = 7'd42, I_TXP3 = 7'd43,
             // the audio event list: count then two words each
             I_EVW = 7'd44, I_EVC = 7'd45,
             I_WVN = 7'd46,         // next voice's page (checked: 0..45
             // GRADING (spec.GRADE_SRC): read the pointer, then walk
             // GRADE_WORDS levels into the video head's table. Same
             // shape as the event list: present, wait, commit.
             I_GRP = 7'd47, I_GRR = 7'd48, I_GRR2 = 7'd49,
             I_GRW = 7'd50, I_GRC = 7'd51,
             I_VIS = 7'd52, I_AUD = 7'd53,    // (0..46 were taken)
             I_ARW = 7'd54, I_ARC = 7'd55, I_ARZ = 7'd56,   // spec.AU_RESET
             I_D2 = 7'd57,                    // spec.DMA2_*: the second request
             // spec.OBJ_CART (frontier 20): the cart mesh's loader
             I_ML = 7'd58, I_MRD = 7'd59, I_MCK = 7'd60, I_MCHK = 7'd61,
             I_MSTR = 7'd62, I_MNX = 7'd63,
             // SEVEN BITS NOW (2026-11-29): all sixty-four of the six were
             // taken, and the far mover (spec.FAR_GO) needs states of its own
             I_FRD = 7'd64, I_FCK = 7'd65, I_FGO = 7'd66, I_FRUN = 7'd67,
             I_FCLR = 7'd68,
             // the aims (spec.TEXF_BASE): pages from the far memory, after
             // TEX_SRC's and before the paint
             I_TFN = 7'd69, I_TFN2 = 7'd70, I_TFN3 = 7'd71,
             I_TFE = 7'd72, I_TFE2 = 7'd73, I_TFE3 = 7'd74,
             I_TFR = 7'd75, I_TFH = 7'd76,
             I_TBP = 7'd77, I_TBP2 = 7'd78, I_TBP3 = 7'd79,
             I_TBN = 7'd80, I_TBN2 = 7'd81, I_TBN3 = 7'd82,
             // the plates (spec.PLATE_BASE): read and made ready, once a frame
             I_PLN = 7'd83, I_PLN2 = 7'd84, I_PLN3 = 7'd85,
             I_PLW = 7'd86, I_PLW2 = 7'd87, I_PLW3 = 7'd88,
             I_PLS = 7'd89, I_PLK = 7'd90,
             I_PLT = 7'd91, I_PLT2 = 7'd92, I_PLT3 = 7'd93, I_PLT4 = 7'd94,
             I_WPX = 7'd95,                 // pads 2, 3, 4 (frontier 38)
             // THE MATERIALS (spec.MAT_SRC, build 119): the pointer, then MAT_WORDS
             // levels into the rasteriser's table -- once a frame, when DMEM is
             // final and before anything is drawn. The grade's shape.
             I_MTP = 7'd96, I_MTR = 7'd97, I_MTR2 = 7'd98,
             I_MTW = 7'd99, I_MTC = 7'd100,
             // VIRTUAL PROGRAM MEMORY (build 125, spec.VPM_BASE): its cell read
             // as the frame begins; a page of the cart's program brought into
             // its SRAM frame while the VM waits on it
             I_VB = 7'd101, I_VBR = 7'd102, I_PF = 7'd103, I_PFW = 7'd104,
             I_PFD = 7'd105;
                                    // were taken, and a duplicate here
                                    // wedges the frame in silence)
  localparam [13:0] A_FRAME = REG_FRAME, A_PAD = REG_PAD;

  reg [6:0]  st;
  reg [4:0]  aui;        // 32 audio words now, not 8
  reg [7:0]  evi;        // 1 + 2*AU_EV_MAX event words
  reg [13:0] g_addr;     // the grade table's walk
  reg [13:0] m_addr;     // the materials' walk (spec.MAT_SRC)
  reg [4:0]  mt_l;       // ...its level, 0..31
  reg [1:0]  mt_j;       // ...and whose: the walk is LEVEL BY LEVEL, the three materials' words of one
                         // level (32 apart in the table) gathered and written as one (zgpu's note)
  reg        mat_on;     // the pointer was good: materials are read this frame
  reg        mat_we;
  reg [4:0]  mat_a;
  reg [44:0] mat_d;      // {material 3, 2, 1}, 5:5:5 each
  reg [5:0]  gi;
  reg        ev_we;
  reg [7:0] ev_a;  reg [31:0] ev_d;
  reg [13:0] au_addr;
  reg [31:0] frame_no;
  reg [15:0] pad_l;
  wire [31:0] seal;                // spec.REG_SEAL: zvm's fold, written at the frame's end
  // (the strobe is at I_WF, a clock before the pad's own write: the pads
  // are latched by then, and the seal has not yet folded this frame in)
  assign pad_stb  = (st == I_WF);
  assign seal_word = seal;
  assign pad_word = pad_l;
  // THE OTHER THREE PADS (spec.REG_PAD2..4): latched with the first, and
  // written in the three clocks after it -- pxi counts them.
  reg [47:0] padx_l;
  reg [1:0]  pxi;
  assign pad_xword = padx_l;
  wire [13:0] A_PADX = (pxi == 2'd0) ? REG_PAD2 : (pxi == 2'd1) ? REG_PAD3 : REG_PAD4;
  wire [15:0] padx_w = (pxi == 2'd0) ? padx_l[15:0] : (pxi == 2'd1) ? padx_l[31:16]
                                                    : padx_l[47:32];

  wire        vm_running;
  wire [31:0] dl_data;
  wire [13:0] seq_addr;
  wire        seq_done, gpu_rdy;
  wire        tri_go;
  wire        seq_item;
  wire        seq_skip;
  wire [10:0] seq_skip_n;
  wire        t_tex, t_tinton, t_otint, t_span, t_blend, t_add, t_wrap, t_join;
  wire [13:0] t_oid;
  wire [16:0] vis_q;
  reg   [9:0] visi;          // spec.VIS_BASE: the readback walk
  // ---- THE LONG LIST (spec.OLX_PTR) -------------------------------------
  // One cell says where the object list is. The verdict is on the POINTER
  // alone -- nonzero, and low enough that the longest list still ends
  // inside DMEM -- so it is known before a single object is read, and the
  // sequencer and the cart-mesh loader are simply handed a base.
  reg  [31:0] d_olx;
  // THE ORTHOGRAPHIC CAMERA (spec.CAM_ORTHO): on if the cell holds a depth
  // the divider can take -- at least ZNEAR, top bit clear.
  reg  [31:0] d_ortho;
  // THE LIGHT TABLE (spec.LIGHT_TAB): on if 64 words fit where it points.
  reg  [31:0] d_ltab;
  // WHERE ON THE GLASS (spec.PERC_BASE): the window, and -- nonzero --
  // the asking. The answers ride a second walk after the tallies': an
  // object a beat to present, a beat for its box, a beat for its count.
  reg  [31:0] d_fwin;
  reg         d_anch;                // spec.TEX_ANCHOR: nonzero
  reg  [14:0] d_clear;               // spec.CLEAR_SET: the clear's colour, 5:5:5
  // ---- THE FAR MOVER (spec.FAR_GO) ---------------------------------------
  // One run between the far memory and DMEM, a word at a time, after the
  // mover's two and before the overlay. The request is judged whole, here,
  // before a word moves; GO is cleared whatever it held.
  reg  [31:0] d_fa, d_fm, d_fl, d_fg;
  reg  [12:0] f_i;
  reg         f_req;
  reg  [31:0] f_wd;
  wire        f_ack;
  wire [31:0] f_rd;
  wire        f_store = (d_fg == 32'd2);
  wire [24:0] f_aend = {1'b0, d_fa[23:0]} + {12'd0, d_fl[12:0]};
  wire [14:0] f_mend = {1'b0, d_fm[13:0]} + {2'd0, d_fl[12:0]};
  wire        f_ok = (d_fg == 32'd1 || d_fg == 32'd2)
                  && (d_fl != 32'd0) && (d_fl <= FAR_MAX)
                  && (d_fa[31:24] == 8'd0) && (f_aend <= 25'h1000000)
                  && (d_fm[31:14] == 18'd0) && (f_mend <= DMEM_WORDS[14:0]);
  wire [13:0] f_dm = d_fm[13:0] + {1'b0, f_i};
  // ---- THE AIMS (spec.TEXF_BASE) -----------------------------------------
  // n, then (slot << 24) | far address. Each aim is 680 far words into its
  // slot, a word a request: the low texel as the word arrives, the high
  // one the clock after. The far mover's port, borrowed while it is idle.
  reg  [4:0]  tf_n, tf_k;
  reg  [23:0] tf_a;
  reg  [14:0] tf_hi;
  wire        tf_on = (st == I_TFR || st == I_TFH);
  // the aims a band (spec.TEXB_PTR): where the list is, how long, how far
  // through it the bands above have come, and whether this is a band's
  // first look at it
  reg  [13:0] tb_base;
  reg  [7:0]  tb_n, tb_k;
  reg         tb_mode, tb_first;
  wire        tf_last = tb_mode ? (tb_k + 8'd1 == tb_n)
                                : (tf_k + 5'd1 == tf_n);
  // ---- PLATES, PLACED (spec.PLATE_BASE) ----------------------------------
  // Read once a frame into four entries of a small memory, each already
  // judged and brought to its first row on the glass:
  //   {valid, far address of the next row's first word, the next glass row,
  //    the row after its last, x (signed), w, stride}
  // A band's pump (below) takes each plate as far down as the band goes and
  // writes back where it stopped.
  reg  [2:0]  pl_n;
  reg  [1:0]  pl_i, pl_c;
  reg  [23:0] q_a;
  reg  [10:0] q_x, q_y, q_k;
  reg  [9:0]  q_w, q_h;
  reg  [11:0] q_s;
  reg         q_ok, q_lit, pl_anylit;
  // LIGHT A PIXEL: the table's 256 levels, each already read as at most
  // LIGHT_FULL, and whether a table stands this frame
  reg  [5:0]  lt_w;
  reg  [1:0]  lt_b;
  reg  [31:0] lt_word;
  // (A BLOCK, NOT LOGIC: 256 deep is eight MLABs and their read mux, about
  // 80 ALMs, where one M10K was lying free -- frontier 39. The read is its
  // own statement so that nothing but the memory drives as_lev.)
  (* ramstyle = "M10K, no_rw_check" *) reg [5:0] plt [0:255];
  wire        lt_we = (st == I_PLT4);
  always @(posedge clk)
    if (lt_we) plt[{lt_w, lt_b}] <= (lt_word[7:0] > 8'd32) ? 6'd32 : lt_word[5:0];
  function pl_s16(input [15:0] v);     // a signed 16 bits within +-1023
    pl_s16 = (v[15:10] == 6'd0) || (v[15:10] == 6'h3F && v[9:0] != 10'd0);
  endfunction
  wire signed [11:0] q_bot = $signed({q_y[10], q_y}) + $signed({2'b00, q_h});
  wire signed [11:0] q_rgt = $signed({q_x[10], q_x}) + $signed({2'b00, q_w});
  wire        q_vis = q_ok && (q_y[10] || q_y[9:0] < ZH) && (q_bot > 12'sd0)
                           && (q_x[10] || q_x[9:0] < ZW) && (q_rgt > 12'sd0);
  wire [8:0]  q_row0 = q_y[10] ? 9'd0 : q_y[8:0];
  wire [8:0]  q_end  = (q_bot > $signed(ZH[11:0])) ? ZH[8:0] : q_bot[8:0];
  localparam PLW = 2 + 24 + 9 + 9 + 11 + 10 + 12;
  (* ramstyle = "MLAB, no_rw_check" *) reg [PLW-1:0] plm [0:3];
  wire        pm_we = (st == I_PLK) && !(q_vis && q_k != 11'd0);
  wire [PLW-1:0] pm_wd = {q_lit, q_vis, q_a, q_row0, q_end, q_x, q_w, q_s};
  reg         pf_we;
  reg  [2:0]  pf_i;                  // 0..PLATE_MAX: it must reach the count
  reg  [PLW-1:0] pf_wd;
  always @(posedge clk)
    if (pm_we || pf_we) plm[pm_we ? pl_i : pf_i[1:0]] <= pm_we ? pm_wd : pf_wd;
  // ---- the band's pump: rows of plate words, far memory -> zgpu ----------
  // zgpu waits in its pump state after each band's clear. For each plate,
  // each of its rows inside the band: the cursor is set, then the row's
  // words are asked of the far memory eight at a time and handed over
  // through a sixteen-word FIFO, as fast as the commit takes them.
  wire        pump_wait, pump_take;
  reg         pump_row, pump_end;
  reg  [8:0]  pump_x, pump_y;
  localparam [2:0] P_IDLE = 3'd0, P_LOAD = 3'd1, P_ROW = 3'd2, P_RUN = 3'd3,
                   P_NEXT = 3'd4, P_DONE = 3'd5;
  reg  [2:0]  pf_st;
  reg         c_v, c_lit;
  reg  [23:0] c_a;
  reg  [8:0]  c_row, c_end;
  reg  [10:0] c_x;
  reg  [9:0]  c_w;
  reg  [11:0] c_s;
  reg  [23:0] r_addr;
  reg  [9:0]  r_left;                // words: two a pixel on a lit plate
  reg         pf_req, pf_busy;
  reg  [3:0]  pf_len, pf_due;
  (* ramstyle = "MLAB, no_rw_check" *) reg [31:0] pff [0:15];
  reg  [3:0]  pff_w, pff_r;
  reg  [4:0]  pff_n;
  wire        pf_act = (pf_st != P_IDLE);
  // THE PIXEL, ASSEMBLED. A plain plate's word goes over as it is. A lit
  // plate's pixel is two words: the first is held, the second's low byte
  // reads the table's copy, and the colour goes over already lit.
  reg         o_v;
  reg  [31:0] o_word, as_w0;
  reg  [1:0]  as_ph;
  reg  [7:0]  as_idx;
  reg  [5:0]  as_lev;
  wire [31:0] pff_q = pff[pff_r];
  wire [31:0] pump_word = o_word;
  wire        pump_we = o_v && !pump_row;
  wire        as_can = !o_v || pump_take;
  wire        pff_pop = (pff_n != 5'd0)
                     && ((as_ph == 2'd0 && as_can) || as_ph == 2'd1);
  wire [5:0]  as_l = lt_on ? as_lev : 6'd32;
  // (the three channels' levels: three 9 x 9s, one DSP block)
  (* multstyle = "dsp" *) wire [10:0] lm_10 = {6'd0, as_w0[14:10]} * {5'd0, as_l};
  (* multstyle = "dsp" *) wire [10:0] lm_5  = {6'd0, as_w0[9:5]}   * {5'd0, as_l};
  (* multstyle = "dsp" *) wire [10:0] lm_0  = {6'd0, as_w0[4:0]}   * {5'd0, as_l};
  wire [9:0]  band_bot = {1'b0, tile_y0} + TH[9:0];
  wire signed [11:0] c_rgt = $signed({c_x[10], c_x}) + $signed({2'b00, c_w});
  wire [8:0]  c_xs  = c_x[10] ? 9'd0 : c_x[8:0];
  wire [9:0]  c_xe  = (c_rgt > $signed(ZW[11:0])) ? ZW[9:0] : c_rgt[9:0];
  wire [8:0]  c_len = c_xe[8:0] - c_xs;       // 1..ZW: a valid plate has some
  wire [10:0] c_off = c_x[10] ? (11'd0 - c_x) : 11'd0;
  wire [3:0]  r_take = (r_left > 10'd8) ? 4'd8 : r_left[3:0];
  wire [PLW-1:0] plq = plm[pf_i[1:0]];
  always @(posedge clk) as_lev <= plt[as_idx];   // as_idx holds from phase 1 on
  always @(posedge clk) if (f_ack && pf_act) pff[pff_w] <= f_rd;
  always @(posedge clk) begin
    pump_row <= 1'b0; pump_end <= 1'b0; pf_req <= 1'b0; pf_we <= 1'b0;
    if (!core_rst_n) begin
      pf_st <= P_IDLE; pff_w <= 4'd0; pff_r <= 4'd0; pff_n <= 5'd0;
      pf_busy <= 1'b0; pf_i <= 3'd0; o_v <= 1'b0; as_ph <= 2'd0;
    end else begin
      // the FIFO's two ends
      if (f_ack && pf_act) begin
        pff_w <= pff_w + 4'd1;
        pf_due <= pf_due - 4'd1;
        if (pf_due == 4'd1) pf_busy <= 1'b0;
      end
      if (pff_pop) pff_r <= pff_r + 4'd1;
      pff_n <= pff_n + {4'd0, (f_ack && pf_act)} - {4'd0, pff_pop};
      if (pump_take) o_v <= 1'b0;
      case (as_ph)
        2'd0: if (pff_pop) begin
          if (c_lit) begin as_w0 <= pff_q; as_ph <= 2'd1; end
          else begin o_word <= pff_q; o_v <= 1'b1; end
        end
        2'd1: if (pff_pop) begin as_idx <= pff_q[7:0]; as_ph <= 2'd2; end
        2'd2: as_ph <= 2'd3;          // (as_lev <- plt[as_idx], below)
        default: if (as_can) begin
          o_word <= {as_w0[31:15], lm_10[9:5], lm_5[9:5], lm_0[9:5]};
          o_v <= 1'b1; as_ph <= 2'd0;
        end
      endcase
      case (pf_st)
        P_IDLE: if (pump_wait) begin pf_i <= 3'd0; pf_st <= P_LOAD; end
        P_LOAD:
          if (pf_i == pl_n) begin pump_end <= 1'b1; pf_st <= P_DONE; end
          else begin
            {c_lit, c_v, c_a, c_row, c_end, c_x, c_w, c_s} <= plq;
            pf_st <= P_ROW;
          end
        P_ROW:
          if (!c_v || c_row >= c_end || {1'b0, c_row} >= band_bot) begin
            pf_we <= 1'b1;              // as far as this band goes: put back
            pf_wd <= {c_lit, c_v, c_a, c_row, c_end, c_x, c_w, c_s};
            pf_st <= P_NEXT;
          end else begin
            pump_row <= 1'b1; pump_x <= c_xs; pump_y <= c_row;
            r_addr <= c_a + (c_lit ? {12'd0, c_off, 1'b0} : {13'd0, c_off});
            r_left <= c_lit ? {c_len, 1'b0} : {1'b0, c_len};
            pf_st <= P_RUN;
          end
        P_RUN:
          if (r_left != 10'd0) begin
            if (!pf_busy && !pf_req && pff_n <= 5'd8) begin
              pf_req <= 1'b1; pf_busy <= 1'b1;
              pf_len <= r_take; pf_due <= r_take;
              r_left <= r_left - {6'd0, r_take};
            end
          end else if (!pf_busy && !pf_req && pff_n == 5'd0 && !o_v
                       && as_ph == 2'd0) begin
            c_row <= c_row + 9'd1; c_a <= c_a + {12'd0, c_s};
            pf_st <= P_ROW;
          end
        P_NEXT: begin pf_i <= pf_i + 3'd1; pf_st <= P_LOAD; end
        default: if (!pump_wait) pf_st <= P_IDLE;     // P_DONE
      endcase
      // the far address of a run moves on as the run is asked for
      if (pf_req) r_addr <= r_addr + {20'd0, pf_len};
    end
  end
  wire [24:0] tf_end = {1'b0, dl_data[23:0]} + 25'd680;
  wire        perc_on = (d_fwin != 32'd0);
  wire [48:0] per_q;
  reg         pwalk;
  reg  [8:0]  pv;
  reg  [1:0]  pph;
  wire        lt_on = (d_ltab[31:14] == 18'd0) && (d_ltab[13:0] != 14'd0)
                   && (d_ltab[13:0] <= LIGHT_TAB_LIM[13:0]);
  wire        ortho = !d_ortho[31] && (d_ortho[30:0] >= ZNEAR[30:0]);
  // spec.VIEW_TAG: the same word, its top bit set and tagged, a shrink asked
  wire        view_on = (d_ortho[31:24] == VIEW_TAG[7:0])
                     && (d_ortho[23:22] == 2'd0) && (d_ortho[21:20] != 2'd0);
  wire        ol_long = (d_olx[31:14] == 18'd0) && (d_olx[13:0] != 14'd0)
                     && (d_olx[13:0] <= OLX_LIM[13:0]);
  wire [13:0] ol_base = ol_long ? d_olx[13:0] : OL_BASE[13:0];
  // ---- THE GAZE (spec.GAZE_BASE) ----------------------------------------
  // The list is judged HERE, as its words come off DMEM in the request
  // sweep, by the law's own rule: on the glass and strictly after the
  // entry before it, or the list ends. What reaches zgpu is already the
  // accepted list, in order, and its length.
  reg         gz_on;         // the cart asked (n != 0): answers are written
  reg   [3:0] gz_cnt;        // n as asked, clamped to GAZE_MAX
  reg   [3:0] gz_n;          // entries accepted so far
  reg         gz_cut;        // ...and whether the list has ended
  reg  [17:0] gz_last;       // the last accepted {y, x}
  reg         gz_we;
  reg   [2:0] gz_wa;
  reg  [17:0] gz_wd;
  wire [24:0] gz_q;
  wire  [3:0] gz_i   = dsel[3:0] - 4'd12;        // dsel 44..51 -> 0..7
  wire [17:0] gz_yx  = {dl_data[24:16], dl_data[8:0]};
  wire        gz_ok  = !gz_cut && (gz_i < gz_cnt)
                    && (dl_data[15:0]  < 16'd320)
                    && (dl_data[31:16] < 16'd288)
                    && (gz_n == 4'd0 || gz_yx > gz_last);
  // THE READBACK WALK (I_VIS), 520 beats: beat b presents object b's
  // tally and writes object b-1's, for objects 0..510; then eight beats
  // for the gaze's answers. Objects past the 64th go to VISX_BASE, and
  // only while the long list is on.
  wire        gz_beat = visi[9];                 // beats 512..519
  wire  [2:0] gz_ra   = visi[2:0];
  wire [31:0] gz_word = ({1'b0, gz_ra} < gz_n) ? {7'd0, gz_q}
                                               : 32'hFFFFFFFF;
  wire        vx_beat = (visi > OL_MAX[9:0]);    // an object past the 64th
  wire        vis_wr  = gz_beat ? gz_on
                      : (visi != 10'd0) && (!vx_beat || ol_long);
  reg   [4:0] audi;          // spec.AUD_BASE: and the other one
  // ---- THE LIGHT (spec.OBJ_LIT) ------------------------------------
  // Read once a frame with the rest of the register block. The
  // DIRECTION is handed to zseq ALREADY SCALED BY THE DIFFUSE GAIN,
  // which costs three multiplies a frame and takes one out of the
  // per-vertex chain -- and is exact, not an approximation:
  //     dif * max(0, N.L)  ==  max(0, N.(L*dif))   for dif >= 0
  // so the shift and the clamp that follow are unchanged.
  reg  [23:0] l_dir;
  reg   [5:0] l_amb, l_dif;
  function signed [13:0] lscale(input [7:0] c, input [5:0] g);
    lscale = $signed({{6{c[7]}}, c}) * $signed({1'b0, g});
  endfunction
  // REGISTERED, not wires. As combinational they put a multiply here
  // feeding a multiply in zseq's dot product with a module boundary in
  // between and nothing to break the chain. They move once a frame; a
  // register costs 42 flops and buys the whole path.
  reg signed [13:0] lx, ly, lz;
  always @(posedge clk) begin
    lx <= lscale(l_dir[23:16], l_dif);
    ly <= lscale(l_dir[15:8],  l_dif);
    lz <= lscale(l_dir[7:0],   l_dif);
  end
  wire [23:0] aud_q;
  wire        zw_sh;
  wire [4:0]  t_alpha;
  wire [4:0]  t_page;   // five bits: TEX_PAGES is 24
  wire [14:0] t_tint;
  wire signed [35:0] tx0, ty0, tx1, ty1, tx2, ty2;
  wire [50:0] tc0;
  wire signed [25:0] tcxr, tcyr, tcxg, tcyg, tcxb, tcyb;
  wire [15:0] tz0;
  wire signed [25:0] tzx, tzy;
  reg         seq_ran;               // latched seq_done for this frame
  reg         gpu_flushed;           // this band's colour has gone out
  // ---- the mover (spec.DMA_*): CRAM segment -> DMEM, once a frame -----
  reg [5:0]  dsel;                   // which request cell we are reading
  reg        swept2;                 // the sweep runs TWICE a frame: once
                                     // before the movers (their params),
                                     // once after (what the paint sees).
                                     // The law's paint reads DMEM after
                                     // the movers' instant, so a launch
                                     // that DMAs into register cells --
                                     // BG_SRC in a shelved game's image
                                     // -- must reach the pump THIS frame.
                                     // One sweep read stale registers for
                                     // 101 builds and nothing could tell,
                                     // because nothing had ever moved a
                                     // register cell with the mover.
                                     // (6 bits since the compositor:
                                     //  21..33 latch its block)
  reg [31:0] d_src, d_dst, d_len, d_go, d_bg;
  reg [31:0] d_seg;              // SEG_BASE: the segment window, added to
                                 // every presented CRAM offset (DMA, OVL,
                                 // the pump). Fetched with the params.
  // ---- the write-window probe (an instrument, not law): a cart that
  // writes 0x5EEB to the high half of DMEM[11789] arms a mask-lift
  // KNOB swept by the frame counter (K = frame[9:6], ~1 s per step,
  // 16-step cycle). Cart and core derive K from the same counter, so
  // the screen can label what the silicon is doing. Normal carts
  // leave the cell zero and get build-55 behavior exactly.
  reg [31:0] d_wp;
  reg [3:0]  k_lat;
  // ---- the pick register (spec.PICK_*): watch one pixel through the
  // paint; answer with the visible owner's paint-order id and depth
  reg [31:0] d_px, d_py;
  reg [13:0] t_src;                  // the page image's DMEM base
  reg [9:0]  t_i;                    // word cursor, 0..679
  // spec.TEX_STRIDE: the page stride is the PAGE, not the next power
  // of two, so the loader multiplies where it used to concatenate.
  // 1360 = 1024 + 256 + 64 + 16, on a three-bit slot.
  // TEX_STRIDE * slot, one bit wider now: 16 x 1360 = 21,760 needs 15.
  wire [14:0] tslot_base = {t_slot, 10'd0} + {2'd0, t_slot, 8'd0}
                         + {4'd0, t_slot, 6'd0} + {6'd0, t_slot, 4'd0};
  reg        tex_we;
  reg [31:0] s_slot, s_off, s_dst, s_len, s_go;   // the card's request
  reg [31:0] o_src, o_dst, o_len, o_go;           // the overlay's
  reg [31:0] co_reg [0:12];   // the compositor block, latched
  assign co_flat = {co_reg[12], co_reg[11], co_reg[10], co_reg[9],
                    co_reg[8],  co_reg[7],  co_reg[6],  co_reg[5],
                    co_reg[4],  co_reg[3],  co_reg[2],  co_reg[1],
                    co_reg[0]};
                                     // once a frame like the AU regs
  reg [31:0] f_rgb, f_near, f_shift, f_lod;       // and the fog's
  reg [31:0] e_rgb;                               // OBJ_EDGE's colour
  reg [30:0] e_pal0;                              // spec.EDGE_PAL: colours 1 (14:0) and 2 (30:16)
  reg [14:0] e_pal1;                              // ...and 3
  reg        dma_imem;               // this burst lands in IMEM, not DMEM
  reg        dma_ret;                // ...and returns to the overlay path
  // spec.DMA2_*: the second request, latched with the rest and then
  // loaded into d_* so the SAME engine (and req_ok) serves it
  reg [31:0] m2_src, m2_dst, m2_len, m2_go;
  reg        dma_two;                // the engine is serving request 2
  // ---- THE CART MESH'S LOADER (spec.OBJ_CART; frontier 20) ---------------
  // After the second sweep -- DMEM is what the paint will see -- walk the
  // object list. A cart object's five descriptor words are read, the
  // law's refusals applied (gpu.py _cart_mesh, in its order), and an
  // admitted one's three streams are burst into zmesh's store by the
  // mover's own engine: dma_mesh says the words are the store's, not
  // DMEM's. Every object gets a verdict, so the store's table is never
  // stale for an object the sequencer will ask about.
  reg [9:0]  ml_o, ml_n;             // the object in hand, and how many
  reg [2:0]  msel;                   // which word of it is being read
  reg [13:0] ml_e;                   // its first word in the list
  reg [31:0] ml_mesh;
  reg [31:0] ml_d0, ml_d1, ml_d2, ml_d3, ml_d4;
  reg [12:0] ml_uv;                  // vertices admitted this frame
  reg [12:0] ml_uf;                  // ...and faces
  reg [2:0]  ml_str;                 // the stream in hand: 1 v, 2 f, 3 c (4: done)
  reg [1:0]  dma_mesh;               // this burst lands in the store
  reg        ml_new, ml_obj, ml_okr;
  wire [15:0] ml_nv = ml_d0[15:0];
  wire [15:0] ml_nf = ml_d0[31:16];
  wire [31:0] ml_vw = ({22'd0, ml_nv[8:0], 1'b0} + {23'd0, ml_nv[8:0]} + 32'd1) >> 1;
  wire [31:0] ml_fw = {22'd0, ml_nf[9:0]};
  wire [31:0] ml_cw = ({22'd0, ml_nf[9:0]} + 32'd1) >> 1;
`ifdef Z33_OLD_STREAM
  wire [31:0] ml_e1 = ml_d1 + d_seg, ml_e2 = ml_d2 + d_seg, ml_e3 = ml_d3 + d_seg;
  wire       ml_valid = (ml_nv <= MESH_NV_MAX) && (ml_nf <= MESH_NF_MAX) &&
                        (ml_d4[31:4] == 28'd0) &&
                        !ml_d1[31] && !ml_e1[31] && (ml_e1 + ml_vw <= CRAM_WORDS) &&
                        !ml_d2[31] && !ml_e2[31] && (ml_e2 + ml_fw <= CRAM_WORDS) &&
                        !ml_d3[31] && !ml_e3[31] && (ml_e3 + ml_cw <= CRAM_WORDS) &&
                        ({1'b0, ml_uv} + {5'd0, ml_nv[8:0]} <= CM_VMAX) &&
                        ({1'b0, ml_uf} + {4'd0, ml_nf[9:0]} <= CM_FMAX);
`else
  // Z33. The three source fields arrive two clocks apart. Use the
  // intervening I_MRD to add the signed segment, then validate at I_MCK.
  // The last verdict lands with the shift word, before I_MCHK.
  reg [31:0] stream_raw, stream_eff;
  reg [9:0] stream_len;
  reg stream_negative, stream_bad;
  wire [31:0] ml_e1 = ml_d1, ml_e2 = ml_d2, ml_e3 = ml_d3;
  wire stream_reject = stream_negative || |stream_eff[31:22] ||
       ({1'b0,stream_eff[21:0]} + {13'd0,stream_len} > CRAM_WORDS[22:0]);
  always @(posedge clk) begin
    if (st==I_MRD) begin
      stream_eff <= stream_raw + d_seg;
      stream_negative <= stream_raw[31];
      stream_len <= msel==5 ? ml_vw[9:0] : msel==6 ? ml_fw[9:0] : ml_cw[9:0];
    end
    if (st==I_MCK) begin
      stream_raw <= dl_data;
      if (msel==4) stream_bad <= 0;
      else if (msel>=5) stream_bad <= stream_bad || stream_reject;
    end
  end
  wire       ml_valid = !stream_bad && (ml_nv <= MESH_NV_MAX) && (ml_nf <= MESH_NF_MAX) &&
                        (ml_d4[31:4] == 28'd0) &&
                        ({1'b0, ml_uv} + {5'd0, ml_nv[8:0]} <= CM_VMAX) &&
                        ({1'b0, ml_uf} + {4'd0, ml_nf[9:0]} <= CM_FMAX);
`endif
  wire [31:0] ml_eff = (ml_str == 3'd1) ? ml_e1 : (ml_str == 3'd2) ? ml_e2 : ml_e3;
  wire [31:0] ml_len = (ml_str == 3'd1) ? ml_vw : (ml_str == 3'd2) ? ml_fw : ml_cw;
  wire [13:0] ml_addr = (msel == 3'd0) ? ol_base :
                        (msel == 3'd1) ? ml_e :
                        (msel == 3'd2) ? ml_e + 14'd5 :
                                         ml_mesh[13:0] + {11'd0, msel} - 14'd3;
  wire [31:0] mesh_q;                // zmesh's answer to the sequencer
  wire        seq_cart, cm_ok;
  wire [8:0]  seq_obj;
  reg [15:0] c_slot_r;               // ...latched, so a cart rewriting
  reg [31:0] c_off_r;                // the cells mid-flight changes
  reg [13:0] c_dst_r;                // nothing
  reg [12:0] c_len_r;
  reg [5:0]  c_wait;                 // frames left, the legislated wait
  reg [7:0]  c_go_r;                 // the request's own SD_GO word (re-asserted if the cart clears it)
  reg [7:0]  c_age;                  // frames since this request was
  reg [7:0]  c_lat;                  // latched; and the MEASURED latency
  reg        c_seen;                 // of the last one to actually land
  reg [7:0]  n_copy;                 // words the CONSOLE wrote into DMEM
  reg        c_save_r;               // this request writes the card
  reg [12:0] c_j;                    // the save cursor
  reg        c_busy;
  reg [12:0] c_i;                    // the copy cursor
  reg        card_we;
  reg [13:0] w_src;                  // the wave BANK's DMEM base
  reg [5:0]  w_i;                    // word cursor, 0..WAV_WORDS-1
  reg [3:0]  w_ch;                   // which voice is being filled
  // FORTY-EIGHT BITS IN A TEN-THOUSAND-BIT BLOCK: the fitter gave this
  // table a whole M10K (CI run 46189365470's ledger). It is registers.
  (* ramstyle = "logic" *)
  reg [2:0]  wpg [0:AU_CHANNELS-1];  // each voice's chosen page, latched
  reg        wav_we;                 // from its ctrl word during I_AUC
  // spec.AU_RESET, read after the event list: a ONE-CLOCK pulse into the
  // engine, before any of this frame's samples (they tick after the latch)
  reg        au_rst;
  reg [3:0]  wav_ch;
  reg [5:0]  wav_a;
  reg [31:0] wav_d;
  // pg * WAV_WORDS: a 3-bit operand against the 14-bit parameter, so the
  // product is 14 bits wide and its largest value (7 * 64 = 448) fits.
  // Widths are sized to OPERANDS in Verilog, never to results -- three
  // separate pictures in this project have been wrong for forgetting it.
  wire [13:0] w_off = wpg[w_ch] * WAV_WORDS[13:0];
  wire [16:0] w_end = {3'd0, w_src} + {3'd0, w_off} + WAV_WORDS[16:0];
  wire        w_bad = w_end > DMEM_WORDS[16:0];   // this voice keeps its own
  reg [14:0] tex_a;        // slot*TEX_STRIDE + texel
  reg [4:0]  t_slot;   // TEX_PAGES pages
  reg [14:0] tex_d;
  reg        watch_en;
  reg [16:0] watch_addr;
  reg [15:0] tri_ctr, cur_tri;
  // ---- THE TRIANGLE QUEUE (frontier B2) ----------------------------------
  // zseq handed zgpu one triangle at a time through a one-deep register,
  // so each waited on the other: with B1 in, the sequencer's state
  // histogram against the rasterizer's state (ZETA_SEQHIST) showed the
  // sequencer finishing ONE triangle and then sitting out every band's
  // clear -- 97,538 clocks of the TND brawl's frame 466, 94,468 of frame
  // 226 -- and the two taking turns for the rest (213k of holding against
  // 246k of starving at 226). A queue lets the sequencer work THROUGH the
  // clear and the long walks, and the rasterizer drain it through the
  // clipper's long thinks.
  //
  // NOTHING THE LAW READS CHANGES: the same triangles, in the same order,
  // each with everything zgpu latches at tri_go (and the pick register's
  // id, cur_tri, captured at the sequencer's own tri_go as it always was).
  // The rasterizer sees the handshake it saw before -- rdy observed, go
  // one clock later -- from the queue's head instead of zseq.
  //
  // 546 BITS AN ENTRY, COUNTED (216 vertices, 51 + 156 colour, 68 depth,
  // 16 id, 39 flags): as flip-flops a 2-deep queue is ~550 ALMs. As MLAB
  // it is 28 MLABs, 32 deep for the same price -- and M10K is 308 of 308,
  // so it MUST say MLAB (verify in the map report). (True until 127: see below.)
  localparam TQ_W = 554;             // (build 110: the owner's word is twelve bits, the outline's colour in it)
`ifndef TQ_LG
`define TQ_LG 5
`endif
  localparam TQ_LG = `TQ_LG;          // log2 of the depth (5: one MLAB deep)
  wire [TQ_W-1:0] tq_in;
  // MOST OF IT IN BLOCKS (build 128). The band without its gutter (127) gave M10Ks back; the ten thousand faces'
  // front end wants the logic. The read was registered already -- the head is held for zgpu -- which is what a block
  // is: the low TQ_M10K * 40 bits lie in blocks, the head's register theirs, and the rest in MLABs as before. An
  // entry is never read in the clock it is written: the queue is empty until the write pointer has moved.
`ifndef TQ_BLOCKS
`define TQ_BLOCKS 12
`endif
  localparam TQ_B = `TQ_BLOCKS * 40;
  (* ramstyle = "M10K, no_rw_check" *) reg [TQ_B-1:0] tq_blk [0:(1 << TQ_LG) - 1];
`ifdef Z33_OLD_QUEUE
  (* ramstyle = "MLAB, no_rw_check" *) reg [TQ_W-1:TQ_B] tq_mem [0:(1 << TQ_LG) - 1];
`else
  (* ramstyle = "M10K, no_rw_check" *) reg [TQ_W-1:TQ_B] tq_mem [0:(1 << TQ_LG) - 1];
`endif
  reg  [TQ_B-1:0] tq_lo;              // the head, held for zgpu
  reg  [TQ_W-1:TQ_B] tq_hi;
  wire [TQ_W-1:0] tq_out = {tq_hi, tq_lo};
  reg  [TQ_LG:0] tq_wp, tq_rp;        // one wrap bit each
  reg         tq_go;                  // zgpu's tri_go
  wire [TQ_LG:0] tq_n  = tq_wp - tq_rp;
  wire        tq_empty = (tq_wp == tq_rp);
  // zseq sees ready at t and writes at t+1: keep one slot in hand, so a
  // write already in flight can never land on a full queue
  wire        tq_rdy   = (tq_n < (1 << TQ_LG) - 1);
  wire        gpu_rdy_w;
  wire        tq_pop   = gpu_rdy_w && !tq_empty && !tq_go;
  // F37: sample the pending write halfway before its original edge.
  // Reader and ownership updates stay on the rising edge.
`ifdef F37_RISE_QUEUE
  always @(posedge clk) begin
`else
  always @(negedge clk) begin
`endif
    if (tri_go) tq_mem[tq_wp[TQ_LG-1:0]] <= tq_in[TQ_W-1:TQ_B];
  end
  always @(posedge clk) begin
    if (tq_pop) tq_hi <= tq_mem[tq_rp[TQ_LG-1:0]];
  end
  // F37: sample the pending write halfway before its original edge.
  // Reader and ownership updates stay on the rising edge.
`ifdef F37_RISE_QUEUE
  always @(posedge clk) begin
`else
  always @(negedge clk) begin
`endif
    if (tri_go) tq_blk[tq_wp[TQ_LG-1:0]] <= tq_in[TQ_B-1:0];
  end
  always @(posedge clk) begin
    if (tq_pop) tq_lo <= tq_blk[tq_rp[TQ_LG-1:0]];
  end
  always @(posedge clk) begin
    if (!core_rst_n || st == I_GK) begin   // every band starts empty
      tq_wp <= 0; tq_rp <= 0; tq_go <= 1'b0;
    end else begin
      if (tri_go) tq_wp <= tq_wp + 1'b1;
      if (tq_pop) tq_rp <= tq_rp + 1'b1;
      tq_go <= tq_pop;
    end
  end
  // the band is painted when the rasterizer is idle AND nothing is queued
  // or in flight toward it
  assign gpu_rdy = gpu_rdy_w && tq_empty && !tq_go && !tri_go;
  wire signed [35:0] qx0, qy0, qx1, qy1, qx2, qy2;
  wire [50:0] qc0;
  wire signed [25:0] qcxr, qcyr, qcxg, qcyg, qcxb, qcyb;
  wire [15:0] qz0;
  wire signed [25:0] qzx, qzy;
  wire [15:0] q_tri;
  wire        q_tex, q_tinton, q_otint, q_span, q_blend, q_add, q_wrap, q_join;
  wire [14:0] q_tint;
  wire [13:0] q_oid;
  wire [4:0]  q_alpha, q_page;
  assign tq_in = {tx0, ty0, tx1, ty1, tx2, ty2, tc0,
                  tcxr, tcyr, tcxg, tcyg, tcxb, tcyb, tz0, tzx, tzy,
                  cur_tri, t_tex, t_tint, t_tinton, t_otint, t_span,
                  t_blend, t_add, t_oid, t_alpha, t_page, t_wrap, t_join};
  assign {qx0, qy0, qx1, qy1, qx2, qy2, qc0,
          qcxr, qcyr, qcxg, qcyg, qcxb, qcyb, qz0, qzx, qzy,
          q_tri, q_tex, q_tint, q_tinton, q_otint, q_span,
          q_blend, q_add, q_oid, q_alpha, q_page, q_wrap, q_join} = tq_out;
  reg [31:0] pick_id;
  reg [15:0] pick_z;
  reg        pick_sh;
  reg [1:0]  pws;                    // which result cell writes at I_PW
  wire        zw_we, zw_clr;
  wire [16:0] zw_addr;
  wire [15:0] zw_data, zw_tri;
  wire       sweep_en = (d_wp[31:16] == 16'h5EEB);
  // fine mode: bit 15 of the low half holds K at the cart's own value
  // (dpad-stepped at typing speed) instead of the timer sweep
  wire [3:0] k_eff = d_wp[15] ? d_wp[3:0] : k_lat;
  // ---- the backdrop pump: the room streamed into zgpu's clear ---------
  // THE TILE, step 1: the paint runs once per BAND of TH rows. zseq needs
  // no change at all for this -- it walks the object list from the top on
  // every `start`, so re-pulsing start is the whole replay mechanism.
  // ---- THE PER-STAGE METER (roadmap 15) --------------------------------
  // The band penalty did not track face count -- lodspan has a quarter of
  // fabric's faces and thirty-five times the cost -- and three hypotheses
  // died against measurement. So stop guessing and count: where does a
  // band's time actually go? Six counters, reset at the frame's first
  // band, read out by the ZETA_CLK meter in server.cpp.
  //   m_clr   rasterizer clearing (per band, so TROWS x a partial screen)
  //   m_walk  rasterizer walking a triangle
  //   m_idle  rasterizer in S_WAIT: STARVED, nothing to draw
  //   m_stall rasterizer frozen by the write FIFO
  //   m_seq   sequencer working
  //   m_blkd  sequencer holding a triangle the rasterizer will not take
  // Starved high => sequencer-bound. Blocked high => rasterizer-bound.
  wire [2:0] gpu_m_st;
  wire       gpu_flush_busy;
  reg        gpu_flush_go;
  wire       seq_m_act, seq_m_blk, seq_m_skp;
  reg [31:0] m_clr, m_walk, m_idle, m_stall, m_seq, m_blkd, m_skp;
  reg [31:0] m_evload, m_evfire;
  // SIX BITS, NOT FOUR. At TILE_H=16 there are 18 bands and `TROWS[3:0]`
  // silently truncated 18 to 2: the frame painted two bands, called itself
  // done, and every gate would have compared a two-ninths picture. Nine
  // bands fit in four bits and hid it completely. This machine has been
  // here before (`localparam [5:0]` and the wedged frame); widths on a
  // count that a parameter drives are never left to fit by luck.
  reg [5:0]  tpass;                  // which band is being painted
  localparam BAND_WORDS = ZW * TH;   // backdrop words one band consumes
  // WIDTHS SPELLED OUT. A Verilog multiply is sized to its OPERANDS, not
  // its result, and a silent truncation here would paint a plausible
  // picture from the wrong half of the backdrop. Both products are
  // written wide enough on purpose: 9 bits holds (TROWS-1)*TH = 144, and
  // 22 bits holds (TROWS-1)*2*BAND_WORDS = 92,160 half-addresses.
  wire [8:0]  tile_y0   = {3'd0, tpass} * TH[8:0];
  wire [22:0] band_half = {17'd0, tpass} * (2 * BAND_WORDS);
  reg        blit_on;                // this frame clears to the image
  reg        b_run;                  // pump active
  reg        b_infl;                 // a burst is in flight
  reg [17:0] b_left;                 // cart words still to stream
  reg [31:0] b_lo;                   // low half awaiting its partner
  reg        b_hi;
  // the skid: a burst may land while zgpu is stalled by the write FIFO.
  // BRAM with a one-word prefetch (sk_q) -- as a register file the
  // 128x32 array plus its async mux cost ~250 LABs and build 36 blew
  // the device by exactly that order. sk_n counts a cycle late (sk_wd)
  // so the prefetch never reads the word the RAM is committing.
`ifdef F48_FIFO
  // 0..127 backdrop, 128..191 overlay. One synchronous reader and writer.
  (* ramstyle = "M10K, no_rw_check" *) reg [31:0] transfer_ram [0:191];
  reg [31:0] transfer_q;
`else
`ifdef F46_PIN_RAMS
  (* ramstyle = "M10K" *)
`endif
  reg [31:0] skid [0:127];
`endif
`ifdef Z34_OLD_SKID
  reg [31:0] sk_q;
`else
  // Reversible encoding puts a functional LUT on the low-half
  // RAM input path. Retain the same synchronous read and FIFO cadence.
`ifdef F48_FIFO
  wire [31:0] sk_encoded = transfer_q;
`else
  reg [31:0] sk_encoded;
`endif
  wire [31:0] sk_q = {sk_encoded[31:16],sk_encoded[15:0]^sk_encoded[31:16]};
`endif
  reg [7:0]  sk_w, sk_r;
  reg        sk_wd;                  // write landed last cycle
  reg [7:0]  sk_n;
  wire       skid_room = (sk_n <= 8'd64);
  wire       blit_we_w = (sk_n != 8'd0);
  wire       blit_take;
  reg [22:0] dma_addr;               // CRAM half-word cursor (23 bits:
                                     // two dies a chip, build 105)
  reg [IMEM_BITS-1:0] dma_dst;       // DMEM word cursor -- or IMEM's, for an
                                     // overlay: as wide as IMEM (frontier 19)
`ifdef Z33_OLD_LIMITS
  reg [31:0] dma_left;               // cart words still to move
`else
  reg [15:0] dma_left;  // largest legal transfer is OVL_MAX = 32768
`endif
  reg [7:0]  dma_len;
  reg        dma_go, dma_hi;
  reg [7:0]  bh;                     // halves accepted this burst
  reg        d_fin;                  // latched dma_done: the
                                     // burst's end is a pulse
  reg [15:0] dma_lo;                 // low half, waiting for its partner
  reg        dma_we;                 // a whole 32-bit word is ready
  reg [31:0] dma_word;
  wire       dma_step, dma_done, dma_ack;
`ifdef F48_FIFO
`else
  always @(posedge clk)
`ifdef Z34_OLD_SKID
    sk_q <= skid[blit_take ? sk_r[6:0] + 7'd1 : sk_r[6:0]];
`else
    sk_encoded <= skid[blit_take ? sk_r[6:0] + 7'd1 : sk_r[6:0]];
`endif
`endif
  wire [15:0] dma_data;
  // THE SEGMENT WINDOW (SEG_BASE): every presented CRAM offset is read
  // as offset + d_seg. The presented value keeps its old refusals (a
  // negative source, BG_SRC == 0); the BOUNDS move to the effective.
  wire [31:0] eff_dma = d_src + d_seg;
  wire [31:0] eff_ovl = o_src + d_seg;
  wire [31:0] eff_bg  = d_bg  + d_seg;
`ifdef Z33_OLD_LIMITS
  wire       req_ok = (d_len != 0) && (d_len <= DMA_MAX) &&
                      !d_src[31] && !d_dst[31] && !eff_dma[31] &&
                      (eff_dma + d_len <= CRAM_WORDS) &&
                      (d_dst + d_len <= DMEM_WORDS);
`else
  // Check the high half before reducing each unsigned range sum.
  wire       req_ok = (d_len != 0) && (d_len <= DMA_MAX) &&
                      !d_src[31] && !(|eff_dma[31:22]) && !(|d_dst[31:14]) &&
                      ({1'b0,eff_dma[21:0]} + {10'd0,d_len[12:0]} <= CRAM_WORDS[22:0]) &&
                      ({1'b0,d_dst[13:0]} + {2'd0,d_len[12:0]} <= DMEM_WORDS[14:0]);
`endif
  wire        gfb_we;
  wire [16:0] gfb_a;
  wire [14:0] gfb_d;
  wire        fb_ready, fb_stall, fb_widle;
  wire [14:0] px_q;

  // the VM's external DMEM port: boot writes, then the cabinet's two latch
  // writes, then GPU display-list reads -- never concurrent by construction
  wire        boot_dmem = boot_we && (boot_kind == 2'd1);
  wire        boot_cram = boot_we && (boot_kind == 2'd2);
  // a segment word crosses in ONE pulse, 32 bits wide -- the halving
  // now happens inside cram_fb's flush stream. The old two-pulse split
  // cost ~6 clocks per word and capped delivery near 8 MB/s; the
  // bridge can burst past that.
  reg         bc_we;
  reg  [22:0] bc_addr;
  reg  [31:0] bc_data;
  wire        boot_cram_we   = bc_we;
  wire [22:0] boot_cram_addr = CRAM_CART_BASE[22:0] + {bc_addr[21:0], 1'b0};
  wire [31:0] boot_cram_data = bc_data;
  wire        boot_cram_busy;
  // ...and until the far memory holds the law's zeros (silicon/zfar.v) THE
  // CONSOLE waits (core_rst_n, below) -- NOT THE LOADER. It was the loader:
  // boot_busy carried !f_ready, so for the two thirds of a second the clear
  // takes nothing left the loader's FIFO. The Pocket loads the core and
  // sends the cart at once and cannot be made to wait; the FIFO is 2,048
  // words; the rest of what arrived in that time was lost, the program's
  // first words among it. On glass (2026-11-30): a blank screen, a tape of
  // one frame, and a cart sum that was different every time. The
  // simulation clears nothing (FAR_CLEAR 0), so no gate ever saw it.
  wire        f_ready;
  assign      boot_busy = boot_cram || bc_we || boot_cram_busy || prog_busy;
  always @(posedge clk) begin
    bc_we <= 1'b0;
    if (rst_n && boot_cram) begin
      bc_addr <= boot_addr; bc_data <= boot_data; bc_we <= 1'b1;
    end
  end
  wire        ext_we    = boot_dmem || st == I_WF || st == I_WP || st == I_WPX ||
                          st == I_FIN ||
                          (dma_we && !dma_imem && dma_mesh == 2'd0) || st == I_DCLR ||
                          st == I_OCLR || st == I_PW ||
                          card_we || st == I_CCLR || st == I_CGO ||
                          st == I_CDG || st == I_CDG2 || st == I_CDG3 ||
                          st == I_CDG4 || (st == I_VIS && (pwalk ? (pph != 2'd0) : vis_wr))
                          || st == I_FCLR || (st == I_FRUN && f_ack && !f_store)
                          || (st == I_AUD && audi != 5'd0) || st == I_ARZ;
  wire [13:0] ext_addr  = boot_dmem   ? boot_addr[13:0] :
                          (st == I_VB || st == I_VBR) ? VPM_BASE[13:0] :
                          (st == I_FCLR) ? FAR_GO[13:0] :
                          (st == I_FRD || st == I_FCK || st == I_FRUN) ? f_dm :
                          (st == I_VIS)
                              ? (pwalk ? (PERC_BASE[13:0] + {4'd0, pv, 1'b0}
                                          + {13'd0, pph[1]})
                                 : gz_beat ? (GAZE_ANS[13:0] + {11'd0, gz_ra})
                                 : vx_beat ? (VISX_BASE[13:0] + {4'd0, visi}
                                              - 14'd1 - OL_MAX[13:0])
                                 : (VIS_BASE[13:0] + {4'd0, visi} - 14'd1)) :
                          (st == I_AUD)
                              ? (AUD_BASE[13:0] + {9'd0, audi} - 14'd1) :
                          (st == I_WF) ? A_FRAME :
                          (st == I_WP) ? A_PAD :
                          (st == I_WPX) ? A_PADX :
                          (st == I_FIN) ? REG_SEAL[13:0] :
                          (dma_we && dma_mesh == 2'd0) ? dma_dst[13:0] :
                          (st == I_MRD || st == I_MCK) ? ml_addr :
                          (st == I_DCLR) ? (dma_two ? DMA2_GO[13:0]
                                                    : DMA_GO[13:0]) :
                          (st == I_OCLR) ? OVL_GO[13:0] :
                          card_we ? c_dst_r + {1'b0, c_i} :
                          (st == I_CCLR || st == I_CGO) ? SD_GO[13:0] :
                          (st == I_CDG)  ? CARD_DIAG[13:0] :
                          (st == I_CDG2) ? CARD_DIAG[13:0] + 14'd1 :
                          (st == I_CDG3) ? CARD_DIAG[13:0] + 14'd2 :
                          (st == I_CDG4) ? CARD_DIAG[13:0] + 14'd3 :
                          (st == I_PW)   ? ((pws == 2'd0) ? PICK_ID[13:0]
                                          :  (pws == 2'd1) ? PICK_Z[13:0]
                                          :                  PICK_SH[13:0]) :
                          (st == I_DRD || st == I_DCK) ? dreq_addr :
                          (st == I_TXP || st == I_TXP2) ? TEX_PAGE[13:0] :
                          (st == I_TXC || st == I_TXC2) ? TEX_SRC[13:0] :
                          (st == I_TFN || st == I_TFN2) ? TEXF_BASE[13:0] :
                          (st == I_TFE || st == I_TFE2)
                              ? (tb_mode ? tb_base + 14'd1 + {6'd0, tb_k}
                                         : TEXF_BASE[13:0] + 14'd1 + {9'd0, tf_k}) :
                          (st == I_TBP || st == I_TBP2) ? TEXB_PTR[13:0] :
                          (st == I_PLN || st == I_PLN2) ? PLATE_BASE[13:0] :
                          (st == I_PLT || st == I_PLT2) ? d_ltab[13:0] + {8'd0, lt_w} :
                          (st == I_PLW || st == I_PLW2)
                              ? PLATE_BASE[13:0] + 14'd1 + {10'd0, pl_i, pl_c} :
                          (st == I_TBN || st == I_TBN2) ? tb_base :
                          (st == I_TXW || st == I_TXD) ? t_src + {4'd0, t_i} :
                          (st == I_CSV || st == I_CSV2)
                              ? c_dst_r + {1'b0, c_j} :
                          (st == I_WVC || st == I_WVC2) ? WAV_SRC[13:0] :
                          (st == I_WVW || st == I_WVD)
                              ? w_src + w_off + {8'd0, w_i} :
                          (st == I_ARW || st == I_ARC || st == I_ARZ)
                              ? AU_RESET[13:0] :
                          (st == I_GRP || st == I_GRR) ? GRADE_SRC[13:0] :
                          (st == I_GRW || st == I_GRC) ? g_addr :
                          (st == I_MTP || st == I_MTR) ? MAT_SRC[13:0] :
                          (st == I_MTW || st == I_MTC) ? m_addr :
                          (st == I_AUW || st == I_AUC ||
                           st == I_EVW || st == I_EVC) ? au_addr : seq_addr;
  // 21.. walks the compositor block straight through, one cell a state,
  // instead of thirteen more lines of mux: the block is contiguous by law
  wire [13:0] dreq_cell;             // (the chain below, named so the
                                     // long list's cell joins it at ONE
                                     // width: the lint ratchet's catch)
  wire [13:0] dreq_addr = (dsel == 6'd63) ? (EDGE_PAL[13:0] + 14'd1) :
                          (dsel == 6'd62) ? EDGE_PAL[13:0] :
                          (dsel == 6'd61) ? CLEAR_SET[13:0] :
                          (dsel == 6'd60) ? TEX_ANCHOR[13:0] :
                          (dsel >= 6'd56)
                            ? (FAR_ADDR[13:0] + {8'd0, dsel} - 14'd56) :
                          (dsel == 6'd55) ? FOV_WIN[13:0] :
                          (dsel == 6'd54) ? LIGHT_TAB[13:0] :
                          (dsel == 6'd53) ? CAM_ORTHO[13:0] :
                          (dsel == 6'd52) ? OLX_PTR[13:0] : dreq_cell;
  assign      dreq_cell = (dsel >= 6'd43)
                            ? (GAZE_BASE[13:0] + {8'd0, dsel} - 14'd43) :
                          (dsel >= 6'd39)
                            ? (DMA2_SRC[13:0] + {8'd0, dsel} - 14'd39) :
                          (dsel == 6'd38) ? SEG_BASE[13:0] :
                          (dsel == 6'd37) ? LIGHT_DIF[13:0] :
                          (dsel == 6'd36) ? LIGHT_AMB[13:0] :
                          (dsel == 6'd35) ? LIGHT_DIR[13:0] :
                          (dsel == 6'd34) ? EDGE_RGB[13:0] :
                          (dsel >= 6'd21)
                            ? (CO_BASE[13:0] + {8'd0, dsel} - 14'd21) :
                          (dsel == 6'd20) ? LOD_FLAT[13:0] :
                          (dsel == 6'd19) ? FOG_SHIFT[13:0] :
                          (dsel == 6'd18) ? FOG_NEAR[13:0] :
                          (dsel == 6'd17) ? FOG_RGB[13:0] :
                          (dsel == 6'd16) ? OVL_GO[13:0] :
                          (dsel == 6'd15) ? OVL_LEN[13:0] :
                          (dsel == 6'd14) ? OVL_DST[13:0] :
                          (dsel == 6'd13) ? OVL_SRC[13:0] :
                          (dsel == 6'd12) ? SD_GO[13:0] :
                          (dsel == 6'd11) ? SD_LEN[13:0] :
                          (dsel == 6'd10) ? SD_DST[13:0] :
                          (dsel == 6'd9)  ? SD_OFF[13:0] :
                          (dsel == 6'd8)  ? SD_SLOT[13:0] :
                          (dsel == 6'd7) ? PICK_Y[13:0] :
                          (dsel == 6'd6) ? PICK_X[13:0] :
                          (dsel == 6'd5) ? 14'd11789 :
                          (dsel == 6'd4) ? BG_SRC[13:0]
                                          : DMA_SRC[13:0] + {9'd0, dsel};
  wire [31:0] ext_wdata = (st == I_FCLR) ? 32'd0 :
                          (st == I_FIN) ? seal :
                          (st == I_FRUN) ? f_rd :
                          (st == I_VIS) ? (pwalk ? (pph[1] ? {15'd0, per_q[48:32]}
                                                           : per_q[31:0])
                                           : gz_beat ? gz_word : {15'd0, vis_q}) :
                          (st == I_AUD) ? { 8'd0, aud_q} :
                          boot_dmem   ? boot_data :
                          dma_we       ? dma_word :
                          (st == I_DCLR || st == I_ARZ) ? 32'd0 :
                          (st == I_OCLR) ? 32'd0 :
                          card_we ? card_q :
                          (st == I_CCLR) ? 32'd0 :
                          (st == I_CGO)  ? {24'd0, c_go_r} :
                          (st == I_CDG)  ? card_diag0 :
                          (st == I_CDG2) ? card_diag1 :
                          (st == I_CDG3) ? card_diag2 :   // the crossing
                                          // is proven; this half now
                                          // carries what the SAVE fill
                                          // wrote (card_apf's w0/w1)
                          (st == I_CDG4) ? {16'd0, n_copy, c_lat} :
                          (st == I_PW)   ? ((pws == 2'd0) ? pick_id
                                          :  (pws == 2'd1) ? {16'd0, pick_z}
                                          :                  {31'd0, pick_sh}) :
                          (st == I_WF) ? frame_no :
                          (st == I_WPX) ? {16'd0, padx_w} : {16'd0, pad_l};

  wire core_rst_n = rst_n && core_en && f_ready;   // (the far memory's zeros first: see boot_busy)

  // ---- THE PROGRAM, IN THE SRAM (frontier 19) ----------------------------
  // The loader's words go straight to zimem (the loader waits on boot_busy).
  // An overlay arrives from CRAM in 64-word bursts far faster than the
  // SRAM takes it, so its words queue in OFIFO and drain one at a time;
  // the mover asks for its next burst only once the queue is empty.
  wire        ic_req, ic_we, ic_done, ic_flush;
  wire        vf_req, vf_wr, vf_g;          // ISA 5: the VM's far word (ISA 6: or its lease's, vf_g)
  wire        lg_ack;                       // the lease's answer, from the sequencer
  reg         g_wait;                       // (latched at the request: see below the VM)
  wire [31:0] lg_rd;
  wire [23:0] vf_addr;
  wire [31:0] vf_wd;
  wire [VPM_BITS-1:3] ic_line;          // (the VM's line: a virtual address on the cart's program)
  // ---- THE PAGES (build 125): the SRAM's 32 frames of 1,024 words, page v in
  // frame v mod 32 while spec.VPM_BASE is latched nonzero. A line is passed to
  // zimem only when its page is in; otherwise the mover brings the page (I_PF)
  // and the VM's refill waits on it. A new base empties every frame.
  reg  [31:0] vpm_lat = 32'd0;          // VPM_BASE, as this frame began
  wire        vpm_on = (vpm_lat != 32'd0);
  (* ramstyle = "MLAB, no_rw_check" *) reg [VPM_BITS-IMEM_BITS-1:0] ptag [0:VPM_FRAMES-1];
  reg  [VPM_FRAMES-1:0] pval = {VPM_FRAMES{1'b0}};
  wire [4:0]  pf_frame = ic_line[IMEM_BITS-1:10];
  wire [VPM_BITS-IMEM_BITS-1:0] pf_tag = ic_line[VPM_BITS-1:IMEM_BITS];
  wire        page_in = !vpm_on || (pval[pf_frame] && ptag[pf_frame] == pf_tag);
  reg         pf_ret = 1'b0;            // the burst is a page's: back to the VM's wait
  reg         vpm_new = 1'b0;           // a new base this frame: the VM's line cache emptied too (its lines are
                                        // tagged by the program's address, not by whose program it is)
  wire        zi_req = ic_req && page_in && !pf_ret && st != I_PF && st != I_PFW && st != I_PFD;
  wire [2:0]  ic_wo;
  wire [31:0] ic_wd;
  wire        prog_busy;
`ifdef F48_FIFO
`else
`ifdef Z33_OLD_OVERLAY
  (* ramstyle = "MLAB, no_rw_check" *) reg [31:0] ofifo [0:63];
`else
  (* ramstyle = "M10K, no_rw_check" *) reg [31:0] ofifo [0:63];
`endif
`endif
  reg  [6:0]  of_w = 7'd0, of_r = 7'd0;
  reg  [IMEM_BITS-1:0] od_addr;      // where the next queued word lands
  reg         od_we = 1'b0;          // a drained word, offered to zimem
  reg         od_g = 1'b0;           // ...and the cycle after (zimem's busy
`ifdef F48_FIFO
  wire [31:0] od_data = transfer_q;
`else
  reg  [31:0] od_data;               // rises then: no second offer)
`endif
  wire        of_empty = (of_w == of_r);
`ifdef F48_FIFO
  wire ov_read = !of_empty && !prog_busy && !od_we && !od_g;
  wire ov_write = dma_we && dma_imem;
  wire bg_write = dma_step && b_run && b_hi;
  wire [7:0] tx_rd = ov_read ? {2'b10,of_r[5:0]} :
                      {1'b0,(blit_take ? sk_r[6:0]+7'd1 : sk_r[6:0])};
  wire [7:0] tx_wr = ov_write ? {2'b10,of_w[5:0]} : {1'b0,sk_w[6:0]};
  wire [31:0] tx_data = ov_write ? dma_word : {dma_data,b_lo[15:0]^dma_data};
  always @(posedge clk) begin
    if (ov_write || bg_write) transfer_ram[tx_wr] <= tx_data;
    transfer_q <= transfer_ram[tx_rd];
    // synthesis translate_off
    if (core_rst_n && ((ov_write && bg_write) || (ov_read && b_run)))
      $fatal(1,"F48 transfer port collision");
    // synthesis translate_on
  end
`endif
  always @(posedge clk) begin
    od_we <= 1'b0;
    od_g  <= od_we;
    if (dma_we && dma_imem) begin
`ifdef F48_FIFO
`else
      ofifo[of_w[5:0]] <= dma_word;
`endif
      of_w <= of_w + 7'd1;
    end
    if (!of_empty && !prog_busy && !od_we && !od_g) begin
`ifdef F48_FIFO
`else
      od_data <= ofifo[of_r[5:0]];
`endif
      od_we   <= 1'b1;
      of_r    <= of_r + 7'd1;
    end
    if (od_we) od_addr <= od_addr + 1'b1;
    if (st == I_OVL) od_addr <= o_dst[IMEM_BITS-1:0];
    if (st == I_PF)  od_addr <= {pf_frame, 10'd0};
  end
  wire boot_prog = boot_we && (boot_kind == 2'd0);
  zvm #(.PAW(VPM_BITS)) u_vm (
    .clk(clk), .rst_n(core_rst_n),
    .start(st == I_VK), .vpm(vpm_on), .running(vm_running), .trapped(trapped),
    .ext_we(ext_we), .ext_addr(ext_addr), .ext_wdata(ext_wdata),
    .ext_rdata(dl_data),
    .seal_ext(st == I_WF || st == I_WP || st == I_WPX), .seal(seal),
    .ic_req(ic_req), .ic_line(ic_line), .ic_we(ic_we), .ic_wo(ic_wo),
    .ic_wd(ic_wd), .ic_done(ic_done), .ic_flush(ic_flush || vpm_new),
    .vf_g(vf_g), .vf_req(vf_req), .vf_wr(vf_wr), .vf_addr(vf_addr), .vf_wd(vf_wd),
    .vf_ack(vm_far && (g_wait ? lg_ack : f_ack)), .vf_rd(g_wait ? lg_rd : f_rd));
  // WHICH MEMORY THE VM WAITS ON, latched at its request: vf_g is decoded from the instruction register, which
  // has moved on by the time the answer comes (the first build waited on the far memory for a lease word)
  always @(posedge clk) if (vf_req) g_wait <= vf_g;

  // ---- A MODEL IN THE FAR MEMORY, A PAGE AT A TIME (experimental: ZETA_VIRTUAL; see zseq.v, S_PAGE) ----
  wire page_we,page_map;
  wire [10:0] page_wa,page_ra;
  wire [31:0] page_q;
`ifdef Z30_SHARED
  localparam VG_SEPARATE = 0;
`else
  localparam VG_SEPARATE = 1;
`endif
  zmesh #(.SEPARATE_PAGES(VG_SEPARATE)) u_mesh (
    .page_we(page_we), .page_map(page_map), .page_wa(page_wa),
    .page_ra(page_ra), .page_q(page_q), .page_data(f_rd),
    .clk(clk),
    .ld_new(ml_new), .ld_obj(ml_obj), .ld_o(ml_o[8:0]), .ld_ok(ml_okr),
    .ld_nv(ml_nv[8:0]), .ld_nf(ml_nf[9:0]), .ld_sh(ml_d4[3:0]),
    .ld_sel(dma_mesh), .ld_we(dma_we && dma_mesh != 2'd0), .ld_word(dma_word),
    .rd_obj(seq_obj), .rd_addr(seq_addr), .cm_ok(cm_ok), .rd_data(mesh_q));

  // The plate pump gets exclusive SDRAM use before the page loader.
  reg vg_turn;
`ifdef F46_PLATE_BANDS
  // q_end is exclusive. Skip BOTH the consumer and its FAR reservation.
  reg [TROWS-1:0] plate_bands;
  genvar pb;
  generate for (pb=0; pb<TROWS; pb=pb+1) begin : g_plate_bands
    always @(posedge clk)
      if (!core_rst_n || st==I_PLN3) plate_bands[pb] <= 1'b0;
      else if (pm_we && q_vis && q_row0 < (pb+1)*TH && q_end > pb*TH)
        plate_bands[pb] <= 1'b1;
  end endgenerate
  wire band_pump = plate_bands[tpass];
`endif
`ifdef Z128_NO_PLATES
  wire vg_plates=1'b0;
`else
  wire vg_plates=1'b1;
`endif
  always @(posedge clk)
    if (!core_rst_n) vg_turn<=0;
`ifdef F46_PLATE_BANDS
    else if (st==I_GK) vg_turn<=!band_pump;
`else
    else if (st==I_GK) vg_turn<=(pl_n==0);
`endif
    else if (pf_st==P_DONE && !pump_wait) vg_turn<=1;
  wire vg_req;
  wire [23:0] vg_addr;
  wire [12:0] vg_len;
  zseq u_seq (
    .page_we(page_we), .page_map(page_map), .page_wa(page_wa),
    .page_ra(page_ra), .page_q(page_q),
    .vg_allow((VG_SEPARATE != 0 || (ml_uv==0 && ml_uf==0)) &&
              (pl_n==0 || vg_plates)),
    .vg_turn(vg_turn), .vg_req(vg_req), .vg_addr(vg_addr), .vg_len(vg_len),
    .vg_ack(f_ack), .vg_data(f_rd),
    .clk(clk), .rst_n(core_rst_n),
    .start(st == I_GK), .done(seq_done),
    .lg_req(vm_far && vf_req && vf_g), .lg_wr(vf_wr), .lg_a(vf_addr[11:0]), .lg_wd(vf_wd),
    .lg_ack(lg_ack), .lg_rd(lg_rd),
    .m_act(seq_m_act), .m_blk(seq_m_blk), .m_skp(seq_m_skp),
    .tile_y0(tile_y0), .first_pass(tpass == 6'd0),
    .rd_addr(seq_addr), .base_data(seq_cart ? mesh_q : dl_data),
    .rd_cart(seq_cart), .rd_obj(seq_obj), .cm_ok(cm_ok), .base_dmem(dl_data),
    .ol_base(ol_base), .ol_long(ol_long),
    .ortho_z(d_ortho[30:0]), .ortho(ortho),
    .view_on(view_on), .view_s(view_on ? d_ortho[21:20] : 2'd0),
    .view_cx(d_ortho[9:0]), .view_cy(d_ortho[19:10]),
    .lt_base(d_ltab[13:0]), .lt_on(lt_on),
    .lod_flat((f_lod[31] || f_lod > 32'hFFFF) ? 16'd0 : f_lod[15:0]),
    .tri_rdy(tq_rdy), .tri_go(tri_go), .seq_item(seq_item), .seq_skip(seq_skip),
    .seq_skip_n(seq_skip_n),
    .t_tex(t_tex), .t_tint(t_tint), .t_tinton(t_tinton), .t_otint(t_otint), .t_span(t_span), .t_wrap(t_wrap), .t_join(t_join),
    .t_blend(t_blend), .t_add(t_add), .t_oid(t_oid),
    .l_x(lx), .l_y(ly), .l_z(lz), .l_amb(l_amb),
    .t_alpha(t_alpha), .t_page(t_page),
    .tx0(tx0), .ty0(ty0), .tx1(tx1), .ty1(ty1), .tx2(tx2), .ty2(ty2),
    .tc0(tc0), .tcxr(tcxr), .tcyr(tcyr), .tcxg(tcxg), .tcyg(tcyg),
    .tcxb(tcxb), .tcyb(tcyb), .tz0(tz0), .tzx(tzx), .tzy(tzy));

  // ISA 5 (build 126): while the VM runs the far mover is idle, and its own
  // request registers carry the VM's word (I_VW, below): no new path to zfar
  // -- the first fits came out six to ten LABs over with one
  wire vm_far = (st == I_VW) && !pf_act;
  z36 #(.CLEAR(FAR_CLEAR), .INIT_WAIT(FAR_INIT_WAIT)) u_mem (
    .core_en(core_en),
    .ic_req(zi_req), .ic_line(ic_line[IMEM_BITS-1:3]), .ic_we(ic_we), .ic_wo(ic_wo),
    .ic_wd(ic_wd), .ic_done(ic_done), .ic_flush(ic_flush),
    .prog_we(boot_prog || od_we),
    .prog_addr(od_we ? od_addr : boot_addr[IMEM_BITS-1:0]),
    .prog_wdata(od_we ? od_data : boot_data),
    .prog_busy(prog_busy),
    .g_req(g_req), .g_gnt(g_gnt), .g_a(g_a), .g_do(g_do), .g_doe(g_doe),
    .g_oe_n(g_oe_n), .g_we_n(g_we_n),
    .sram_a(sram_a), .sram_do(sram_do), .sram_doe(sram_doe), .sram_di(sram_di),
    .sram_oe_n(sram_oe_n), .sram_we_n(sram_we_n),
    .clk(clk), .clk_rd(far_clk_rd), .rst_n(rst_n),
    .req(f_req | pf_req | vg_req), .wr(!vg_req && f_store && !tf_on && !pf_act),
    .rlen(vg_req ? vg_len : pf_act ? {9'd0, pf_len} : tf_on ? 13'd680 : d_fl[12:0]),
    .addr(vg_req ? vg_addr : pf_act ? r_addr : tf_on ? tf_a + {14'd0, t_i} : d_fa[23:0] + {11'd0, f_i}),
    .wdata(f_wd), .ack(f_ack), .rdata(f_rd), .ready(f_ready),
    .sd_a(dram_a), .sd_ba(dram_ba), .sd_dq_o(dram_dq_o),
    .sd_dq_oe(dram_dq_oe), .sd_dq_i(dram_dq_i),
    .sd_ras_n(dram_ras_n), .sd_cas_n(dram_cas_n), .sd_we_n(dram_we_n));

  zgpu u_gpu (
    .clk(clk), .rst_n(core_rst_n),
    .start(st == I_GK), .tile_y0(tile_y0), .rdy(gpu_rdy_w), .stall(fb_stall),
    .flush_go(gpu_flush_go), .flush_busy(gpu_flush_busy),
    .first_band(tpass == 6'd0),
    .m_st(gpu_m_st),
    .blit_mode(blit_on), .blit_we(blit_we_w),
    .blit_word(sk_q), .blit_take(blit_take),
    .anch_on(d_anch), .clear555(d_clear),
`ifdef F46_PLATE_BANDS
    .pump_on(band_pump),
`else
    .pump_on(pl_n != 3'd0),
`endif
    .pump_row(pump_row), .pump_x(pump_x), .pump_y(pump_y),
    .pump_we(pump_we), .pump_word(pump_word), .pump_end(pump_end),
    .pump_take(pump_take), .pump_wait(pump_wait),
    .tri_go(tq_go),                      // from the queue's head (B2)
    .tx0(qx0), .ty0(qy0), .tx1(qx1), .ty1(qy1), .tx2(qx2), .ty2(qy2),
    .tc0(qc0), .tcxr(qcxr), .tcyr(qcyr), .tcxg(qcxg), .tcyg(qcyg),
    .tcxb(qcxb), .tcyb(qcyb), .tz0(qz0), .tzx(qzx), .tzy(qzy),
    .fb_we(gfb_we), .fb_waddr(gfb_a), .fb_wdata(gfb_d),
    .tri_id(q_tri), .t_tex(q_tex), .t_tint(q_tint), .t_tinton(q_tinton), .t_otint(q_otint), .t_span(q_span), .t_wrap(q_wrap), .t_join(q_join),
    .vis_a(pwalk ? pv : visi[8:0]), .vis_q(vis_q),
    .fov_win(d_fwin), .per_q(per_q),
    .gz_we(gz_we), .gz_wa(gz_wa), .gz_wd(gz_wd), .gz_n(gz_n),
    .gz_ra(gz_ra), .gz_q(gz_q),
    .t_blend(q_blend), .t_add(q_add), .t_oid(q_oid),
    .t_alpha(q_alpha), .t_page(q_page),
    .fog_rgb({f_rgb[23:19], f_rgb[15:11], f_rgb[7:3]}),
    .fog_dither(f_rgb[24]),
    .fog_dinv(f_rgb[25]),
    .edge_rgb({e_rgb[23:19], e_rgb[15:11], e_rgb[7:3]}),
    .edge_pal({e_pal1, e_pal0[30:16], e_pal0[14:0]}),
    .mat_on(mat_on), .mat_we(mat_we), .mat_a(mat_a), .mat_d(mat_d),
    .fog_near(f_near[15:0]),
    .fog_shift((f_shift[31] || f_shift > 32'd16) ? 5'd0 : f_shift[4:0]),
    .tex_we(tex_we), .tex_a(tex_a), .tex_d(tex_d),
    .zw_we(zw_we), .zw_addr(zw_addr), .zw_data(zw_data),
    .zw_clr(zw_clr), .zw_sh(zw_sh), .zw_tri(zw_tri));

  // SD_GO = direction | wait << 4 (spec, THE WAIT IS THE CART'S TO NAME): the low four bits say which way, bits
  // 7:4 how many frames until it lands (0: SD_LATENCY), and anything above is no request
  wire        go_read = (s_go[3:0] == SD_READ[3:0]), go_save = (s_go[3:0] == SD_SAVE[3:0]);
  wire [5:0]  go_wait = (s_go[7:4] == 4'd0) ? SD_LATENCY[5:0] : {2'd0, s_go[7:4]};
  wire        req_ok_sd = (go_read || go_save) && (s_go[31:8] == 24'd0)
                          && !(s_len == 32'd0 || s_len > SD_MAX[31:0] ||
`ifdef Z33_OLD_LIMITS
                               s_slot[31] || s_off[31] || s_dst[31] ||
                               s_dst + s_len > DMEM_WORDS[31:0]);
`else
                               s_slot[31] || s_off[31] || |s_dst[31:14] ||
                               {1'b0,s_dst[13:0]} + {2'd0,s_len[12:0]} > DMEM_WORDS[14:0]);
`endif
  // a save must hand its words over BEFORE the command goes out, so the
  // request pulse waits until the buffer is filled (state I_CSV)
  wire        card_req = ((st == I_CARD) && !c_busy && (s_go != 32'd0)
                          && req_ok_sd && !go_save)
                       || (st == I_CSV2 && c_j == c_len_r);
  assign      sd_save = c_save_r;
  wire        card_ready;
  wire [15:0] card_nstage;
  wire [31:0] card_q;
  zcard u_card (
    .clk(clk), .rst_n(rst_n),
    .req(card_req), .slot(s_slot[15:0]), .off(s_off),
    .len(s_len[12:0]),
    .ready(card_ready), .n_stage(card_nstage), .raddr(c_i), .rdata(card_q),
    .c_req(sd_req), .c_slot(sd_slot), .c_off(sd_off), .c_len(sd_len),
    .c_we(sd_we), .c_data(sd_data), .c_done(sd_done));

  // PRICING ONLY (frontier 58): the stream's inputs driven by live signals so synthesis keeps its logic. NOT a player.
  zsnd u_snd (
    .pcm_data(f_rd), .pcm_valid(f_ack), .pcm_play(ev_d[0]), .pcm_ready(), .pcm_fill(), .pcm_starved(),
    .clk(clk), .rst_n(core_rst_n),
    .reg_we(st == I_AUC), .reg_idx(aui), .reg_data(dl_data),
`ifdef F38_STEREO
    .left(snd_l), .right(snd_r),
`endif
    .tick(snd_tick), .sample(snd_sample), .busy(snd_busy),
    .aud_rd(st == I_AUD), .aud_a(audi[3:0]), .aud_q(aud_q),
    .frame_go(st == I_GK && tpass == 6'd0),
    .phase_rst(au_rst),
    .ev_we(ev_we), .ev_a(ev_a), .ev_d(ev_d),
    .wav_we(wav_we), .wav_ch(wav_ch), .wav_a(wav_a), .wav_d(wav_d));

  cram_fb u_fb (
    .clk(clk), .rst_n(rst_n), .ready(fb_ready),
    .wr_we(gfb_we), .wr_addr(gfb_a), .wr_data(gfb_d),
    .wr_stall(fb_stall), .wr_idle(fb_widle),
    .line_req(line_req), .line_no(line_no), .line_rdy(line_rdy),
    .px_addr(px_addr), .px_q(px_q),
    .ld_we(boot_cram_we), .ld_addr(boot_cram_addr), .boot_done(boot_done),
    .swp_en(sweep_en), .swp_k(k_eff),
    .ld_data(boot_cram_data), .ld_busy(boot_cram_busy),
    .dma_go(dma_go), .dma_chip1(b_run), .dma_addr(dma_addr),
    .dma_len(dma_len),
    .dma_ack(dma_ack), .dma_step(dma_step), .dma_data(dma_data),
    .dma_done(dma_done), .fb_front(),
    .swap_req(st == I_FIN), .swap_gate(swap_gate),
    .swap_pending(swap_pending),
    .c0_wait(c0_wait), .c1_wait(c1_wait),
    .c0_a(c0_a), .c0_dq_o(c0_dq_o), .c0_dq_oe(c0_dq_oe), .c0_dq_i(c0_dq_i),
    .c0_clk_en(c0_clk_en), .c0_adv_n(c0_adv_n), .c0_cre(c0_cre),
    .c0_ce_n(c0_ce_n), .c0_ce1_n(c0_ce1_n), .c0_we_n(c0_we_n), .c0_oe_n(c0_oe_n),
    .c0_ub_n(c0_ub_n), .c0_lb_n(c0_lb_n),
    .c1_a(c1_a), .c1_dq_o(c1_dq_o), .c1_dq_oe(c1_dq_oe), .c1_dq_i(c1_dq_i),
    .c1_clk_en(c1_clk_en), .c1_adv_n(c1_adv_n), .c1_cre(c1_cre),
    .c1_ce_n(c1_ce_n), .c1_ce1_n(c1_ce1_n), .c1_we_n(c1_we_n), .c1_oe_n(c1_oe_n),
    .c1_ub_n(c1_ub_n), .c1_lb_n(c1_lb_n));
  assign px_rgb = {px_q[14:10], px_q[14:12],     // 555 -> 888 replication,
                   px_q[9:5],   px_q[9:7],       // exactly display_rgb()
                   px_q[4:0],   px_q[4:2]};

  always @(posedge clk) begin
    frame_done <= 1'b0;
    gpu_flush_go <= 1'b0;   // one-clock pulse
    dma_go <= 1'b0;                     // one-clock request
    dma_we <= 1'b0;                     // one-clock DMEM write
    ml_new <= 1'b0;                     // one-clock words to zmesh
    ml_obj <= 1'b0;
    tex_we <= 1'b0;
    gz_we  <= 1'b0;
    f_req  <= 1'b0;
    ev_we <= 1'b0;
    gr_we <= 1'b0;
    mat_we <= 1'b0;
    wav_we <= 1'b0;
    card_we <= 1'b0;
    sd_sw_we <= 1'b0;
    if (card_we && ~&n_copy) n_copy <= n_copy + 8'd1;
    if (!core_rst_n) begin
      st <= I_IDLE; frame_no <= 0; busy <= 1'b0;
      dma_mesh <= 2'd0;
      dma_hi <= 1'b0; d_fin <= 1'b0; tpass <= 6'd0; au_rst <= 1'b0;
      tb_mode <= 1'b0; tb_first <= 1'b0; tb_n <= 8'd0; tb_k <= 8'd0;
      pl_n <= 3'd0;
      m_clr <= 0; m_walk <= 0; m_idle <= 0;
      m_stall <= 0; m_seq <= 0; m_blkd <= 0; m_skp <= 0;
    end else begin
      // THE METER TICKS ONLY DURING THE PAINT, and zeroes at the frame's
      // first band so each frame's numbers stand alone.
      au_rst <= 1'b0;                     // a pulse: I_ARC raises it
      if (st == I_GK && tpass == 6'd0) begin
        m_clr <= 0; m_walk <= 0; m_idle <= 0;
        m_stall <= 0; m_seq <= 0; m_blkd <= 0; m_skp <= 0;
        m_evload <= 0;   // m_evfire is a RUNNING total: the audio
                         // ticks happen after frame_done, so a
                         // per-frame counter is zeroed before it
                         // can ever be read
      end else if (st == I_GK || st == I_GW) begin
        if (gpu_m_st == 2'd1) m_clr   <= m_clr   + 32'd1;
        if (gpu_m_st == 2'd3) m_walk  <= m_walk  + 32'd1;
        if (gpu_m_st == 2'd2) m_idle  <= m_idle  + 32'd1;
        if (fb_stall)         m_stall <= m_stall + 32'd1;
        if (seq_m_act)        m_seq   <= m_seq   + 32'd1;
        if (seq_m_blk)        m_blkd  <= m_blkd  + 32'd1;
        if (seq_m_skp)        m_skp   <= m_skp   + 32'd1;
      end
      if (ev_we)        m_evload <= m_evload + 32'd1;
      if (snd_busy) m_evfire <= m_evfire + 32'd1;
      // the mover's data path runs alongside the states below: CRAM
      // hands over 16 bits at a time, DMEM takes 32
      // boot 45: the pairing accepts EXACTLY dma_len halves per burst
      // and drops boundary strays -- w63 was landing an extra
      // {h128,h128} pair at every burst handoff while the words on
      // either side stayed perfect: not the chip, the LISTENER.
      if (dma_step && !b_run && st == I_DWAIT && bh != dma_len) begin
        bh <= bh + 8'd1;
        if (!dma_hi) begin dma_lo <= dma_data; dma_hi <= 1'b1; end
        else begin
          dma_word <= {dma_data, dma_lo};
          dma_we   <= 1'b1;
          dma_hi   <= 1'b0;
        end
      end
      // ---- the pump's half of the stream: pairs into the skid ---------
      if (dma_step && b_run) begin
        if (!b_hi) begin b_lo <= {16'd0, dma_data}; b_hi <= 1'b1; end
        else begin
`ifdef F48_FIFO
`else
`ifdef Z34_OLD_SKID
          skid[sk_w[6:0]] <= {dma_data, b_lo[15:0]};
`else
          skid[sk_w[6:0]] <= {dma_data, b_lo[15:0]^dma_data};
`endif
`endif
          sk_w <= sk_w + 8'd1;
          b_hi <= 1'b0;
        end
      end
      sk_wd <= dma_step && b_run && b_hi;
      sk_n  <= sk_n + {7'd0, sk_wd} - {7'd0, blit_take};
      if (blit_take) sk_r <= sk_r + 8'd1;
      if (b_run) begin
        // !dma_ack: re-pulsing in the ack cycle latched a GHOST request
        // (b_infl lands a cycle late) which fired after the stream ended
        // and hosed DMEM's zero page through the mover's pairing path
        if (!b_infl && !dma_ack && b_left != 18'd0 && skid_room) begin
          dma_len <= 8'd128;            // 64 words; cram_burst's splitter
          dma_go  <= 1'b1;              // makes any span legal (boot 42)
        end
        if (dma_ack)  b_infl <= 1'b1;
        if (dma_done && b_infl) begin
          b_infl   <= 1'b0;
          dma_addr <= dma_addr + 23'd128;
          b_left   <= b_left - 18'd64;
        end
        if (b_left == 18'd0 && sk_n == 8'd0) b_run <= 1'b0;
      end
      // ---- the pick register's ear: every z commit, one compare ----
      if (seq_item) begin
        cur_tri <= tri_ctr;
        tri_ctr <= tri_ctr + 16'd1;
      end else if (seq_skip) begin
        // an object the band bin skipped still spent its places in the
        // walk -- the law counted them, so the silicon must too
        tri_ctr <= tri_ctr + {5'd0, seq_skip_n};
      end
      if (zw_we && watch_en && zw_addr == watch_addr) begin
        pick_z  <= zw_data;
        pick_id <= zw_clr ? 32'hFFFFFFFF : {16'd0, zw_tri};
        // ...and the plate's own answer, taken ONLY on the clear. The
        // ear was already here; it simply had nothing to hear.
        if (zw_clr) pick_sh <= zw_sh;
      end
      if (dma_we) begin                 // one cart word committed
        dma_dst  <= dma_dst + 1'b1;
        dma_left <= dma_left - 1'b1;
      end
      // THE MOVER'S CURSOR, AND ONLY THE MOVER'S. This was ungated, and
      // dma_addr is SHARED with the backdrop pump -- so a pump burst
      // completing one cycle after a band re-armed added dma_len halves
      // to the address the arm had just written, and that band streamed
      // from 64 words too far into the plate. Measured: the silicon's
      // band 1 is the law's band 1 rolled by exactly -64 words, 99.4%
      // identical, which is one burst precisely.
      //   It needed a backdrop AND two objects with different meshes to
      // show, because that is what moves the sequencer's per-band timing
      // enough to land a done on the wrong side of the arm -- so every
      // single-object backdrop cart in the tree (hall, room) missed it.
      //   The pump advances its own cursor under b_infl below; b_run says
      // which engine owns dma_addr, and the two are disjoint by
      // construction (the mover runs before the paint, the pump during).
      if (dma_done && !b_run) begin
        dma_addr <= dma_addr + {14'd0, dma_len};
        d_fin    <= 1'b1;
      end else if (dma_done) begin
        d_fin    <= 1'b1;
      end
      case (st)
      I_IDLE: if (start && fb_ready) begin   // wait out the chip config
        busy <= 1'b1; pad_l <= pad; padx_l <= pad_x; pxi <= 2'd0;
        // (a trapped frame runs no program, and still loads its pages: the
        // law's cabinet does, and with aims a band a frame's pages are not
        // what the frame before left)
        st <= trapped ? I_TXP : I_WF;     // vm.py: trapped frame() is a no-op
      end
      I_WF: begin st <= I_WP;             // dmem[REG_FRAME] <= frame_no
        k_lat <= frame_no[9:6];           // the cart sees this same
      end                                 // number: K stays in sync
      I_WP: begin frame_no <= frame_no + 1'b1; st <= I_WPX; end  // dmem[REG_PAD]
      I_WPX: begin pxi <= pxi + 2'd1;     // dmem[REG_PAD2], [REG_PAD3], [REG_PAD4]
        if (pxi == 2'd2) st <= I_VB;
      end
      I_VB: st <= I_VBR;                  // VPM_BASE presented
      I_VBR: begin                        // ...and readable: latched for the frame
        if (dl_data != vpm_lat) pval <= {VPM_FRAMES{1'b0}};   // (a new program: every frame empty)
        vpm_new <= (dl_data != vpm_lat);
        vpm_lat <= dl_data;
        st <= I_VK;
      end
      I_VK: begin st <= I_VW; vpm_new <= 1'b0; end   // vm start pulse
      I_VW: if (vm_far && vf_req && !vf_g) begin
        // ISA 5: the VM's far word, through the far mover's own registers (they
        // are read anew from their cells after the VM halts)
        d_fa <= {8'd0, vf_addr}; d_fl <= 32'd1; d_fg <= vf_wr ? 32'd2 : 32'd1;
        f_wd <= vf_wd; f_i <= 13'd0; f_req <= 1'b1;
      end else if (vm_running && ic_req && !page_in) begin
        // A PAGE FAULT: the VM wants a line of a page its frame does not hold.
        // The mover brings the page -- the cart's words from VPM_BASE + v*1,024
        // into frame v mod 32 -- through the overlay's queue, and the VM waits.
        st <= I_PF;
`ifdef F38_RESTART
      end else if (!vm_running && !ic_req) begin  // drain before any mover or overlay
`else
      end else if (!vm_running) begin     // halt, fuel out, or trap:
`endif
        dsel <= 3'd0; swept2 <= 1'b0;     // first the mover, then render
        dma_two <= 1'b0;
        st <= I_DRD;
      end
      I_DRD: st <= I_DCK;                 // request cell dsel presented
      I_DCK: begin                        // ...and readable this cycle
        case (dsel)
          4'd0: d_src <= dl_data;
`ifdef Z33_OLD_FIELDS
          4'd1: d_dst <= dl_data;
          4'd2: d_len <= dl_data;
          4'd3: d_go <= dl_data;
`else
          4'd1: d_dst <= {17'd0, |dl_data[31:14], dl_data[13:0]};
          4'd2: d_len <= {18'd0, |dl_data[31:13], dl_data[12:0]};
          4'd3: d_go <= {31'd0, |dl_data};
`endif
          4'd4: d_bg <= dl_data;            // the backdrop source
          4'd5: d_wp <= dl_data;            // the probe cell
`ifdef Z33_OLD_FIELDS
          4'd6: d_px <= dl_data;            // the watched pixel
          4'd7: d_py <= dl_data;
`else
          4'd6: d_px <= {22'd0, |dl_data[31:9], dl_data[8:0]};            // the watched pixel
          4'd7: d_py <= {22'd0, |dl_data[31:9], dl_data[8:0]};
`endif
          4'd8: s_slot <= dl_data;          // ...and the card's five
          4'd9: s_off <= dl_data;
`ifdef Z33_OLD_FIELDS
          4'd10: s_dst <= dl_data;
          4'd11: s_len <= dl_data;
          4'd12: s_go <= dl_data;
`else
          4'd10: s_dst <= {17'd0, |dl_data[31:14], dl_data[13:0]};
          4'd11: s_len <= {18'd0, |dl_data[31:13], dl_data[12:0]};
          4'd12: s_go <= {23'd0, |dl_data[31:8], dl_data[7:0]};
`endif
          5'd13: o_src <= dl_data;         // ...and the overlay's four
`ifdef Z33_OLD_FIELDS
          5'd14: o_dst <= dl_data;
          5'd15: o_len <= dl_data;
          5'd16: o_go <= dl_data;
`else
          5'd14: o_dst <= {16'd0, |dl_data[31:15], dl_data[14:0]};
          5'd15: o_len <= {15'd0, |dl_data[31:16], dl_data[15:0]};
          5'd16: o_go <= {31'd0, |dl_data};
`endif
          5'd17: f_rgb <= dl_data;         // ...and the fog's three
          // the law takes the whole word: below 0 is 0, and past the last
          // depth there is no fog. Its low half alone turned 65,536 -- fog
          // starting beyond everything -- into fog on everything.
          5'd18: f_near <= dl_data[31] ? 32'd0 : {16'd0, dl_data[15:0] | {16{|dl_data[30:16]}}};
`ifdef Z33_OLD_FIELDS
          6'd19: f_shift <= dl_data;
          6'd20: f_lod <= dl_data;
`else
          6'd19: f_shift <= {26'd0, |dl_data[31:5], dl_data[4:0]};
          6'd20: f_lod <= {15'd0, |dl_data[31:16], dl_data[15:0]};
`endif
          6'd34: e_rgb <= dl_data;         // ...and the outline's colour
          6'd35: l_dir <= dl_data[23:0];   // ...and the light's three
          6'd36: l_amb <= (dl_data[31:0] > 32) ? 6'd32 : dl_data[5:0];
          6'd37: l_dif <= (dl_data[31:0] > 32) ? 6'd32 : dl_data[5:0];
          6'd38: d_seg <= dl_data;         // ...and the segment window
          6'd39: m2_src <= dl_data;        // ...and the second request
`ifdef Z33_OLD_FIELDS
          6'd40: m2_dst <= dl_data;
          6'd41: m2_len <= dl_data;
          6'd42: m2_go  <= dl_data;
`else
          6'd40: m2_dst <= {17'd0, |dl_data[31:14], dl_data[13:0]};
          6'd41: m2_len <= {18'd0, |dl_data[31:13], dl_data[12:0]};
          6'd42: m2_go  <= {31'd0, |dl_data};
`endif
          // ---- the gaze: n, then eight words, judged as they arrive ----
          6'd43: begin
            gz_on  <= (dl_data != 32'd0);
            gz_cnt <= (dl_data > 32'd8) ? 4'd8 : dl_data[3:0];
            gz_n   <= 4'd0;
            gz_cut <= 1'b0;
          end
`ifdef Z33_OLD_FIELDS
          6'd52: d_olx <= dl_data;         // ...and where the list is
`else
          6'd52: d_olx <= {17'd0, |dl_data[31:14], dl_data[13:0]};         // ...and where the list is
`endif
          6'd53: d_ortho <= dl_data;       // ...and the orthographic depth
`ifdef Z33_OLD_FIELDS
          6'd54: d_ltab <= dl_data;        // ...and the light table
`else
          6'd54: d_ltab <= {17'd0, |dl_data[31:14], dl_data[13:0]};        // ...and the light table
`endif
          6'd55: d_fwin <= dl_data;        // ...and the window
`ifdef Z33_OLD_FIELDS
          6'd56: d_fa <= dl_data;          // ...and the far mover's four
          6'd57: d_fm <= dl_data;
          6'd58: d_fl <= dl_data;
          6'd59: d_fg <= dl_data;
`else
          6'd56: d_fa <= {7'd0, |dl_data[31:24], dl_data[23:0]};          // ...and the far mover's four
          6'd57: d_fm <= {17'd0, |dl_data[31:14], dl_data[13:0]};
          6'd58: d_fl <= {18'd0, |dl_data[31:13], dl_data[12:0]};
          6'd59: d_fg <= {29'd0, |dl_data[31:2], dl_data[1:0]};
`endif
          6'd60: d_anch <= (dl_data != 32'd0);   // ...and the crown at anchors
          6'd62: e_pal0 <= dl_data[30:0];        // ...and the outline's other colours
          6'd63: e_pal1 <= dl_data[14:0];        //    (the sweep's last two codes)
          6'd61: d_clear <= (dl_data[23:0] == 24'd0)   // ...and the clear's colour:
                   ? {CLEAR_RGB[23:19], CLEAR_RGB[15:11], CLEAR_RGB[7:3]}   // zero is
                   : {dl_data[23:19], dl_data[15:11], dl_data[7:3]};        // the constant
          6'd44, 6'd45, 6'd46, 6'd47, 6'd48, 6'd49, 6'd50, 6'd51:
            if (gz_ok) begin
              gz_we <= 1'b1; gz_wa <= gz_n[2:0]; gz_wd <= gz_yx;
              gz_last <= gz_yx;
              gz_n <= gz_n + 4'd1;
            end else gz_cut <= 1'b1;
          default: co_reg[dsel - 6'd21] <= dl_data;
        endcase
        if (dsel == 6'd63) st <= swept2 ? I_MTP : I_DCLR;   // (the materials, then   // (frontier 20: the
                                          // cart meshes, once DMEM is final)
        else begin dsel <= dsel + 1'b1; st <= I_DRD; end
      end
      // ---- THE MATERIALS (spec.MAT_SRC) -----------------------------
      // 0, or a pointer any of whose table would lie past DMEM (the WHOLE
      // word is judged: frontier 47), and no object has a material this
      // frame -- which is every cart written before this one.
      I_MTP: st <= I_MTR;
      I_MTR: st <= I_MTR2;
      I_MTR2:
        if (dl_data == 32'd0 || (|dl_data[31:14])
            || dl_data[13:0] > (DMEM_WORDS[13:0] - MAT_WORDS[13:0]))
          begin mat_on <= 1'b0; st <= I_ML; end
        else begin
          mat_on <= 1'b1;
          m_addr <= dl_data[13:0]; mt_l <= 5'd0; mt_j <= 2'd0; st <= I_MTW;
        end
      I_MTW: st <= I_MTC;               // registered-read wait
      I_MTC: begin                      // one level of one material; the third writes the level
        case (mt_j)
          2'd0: begin mat_d[14:0]  <= dl_data[14:0]; m_addr <= m_addr + 14'd32; mt_j <= 2'd1; st <= I_MTW; end
          2'd1: begin mat_d[29:15] <= dl_data[14:0]; m_addr <= m_addr + 14'd32; mt_j <= 2'd2; st <= I_MTW; end
          default: begin
            mat_d[44:30] <= dl_data[14:0]; mat_we <= 1'b1; mat_a <= mt_l;
            m_addr <= m_addr - 14'd63; mt_j <= 2'd0; mt_l <= mt_l + 5'd1;
            st <= (mt_l == 5'd31) ? I_ML : I_MTW;
          end
        endcase
      end
      I_DCLR:                             // GO clears whether or not the
        if (d_go == 0) st <= dma_two ? I_FGO : I_D2;   // request was
        else if (!req_ok) st <= dma_two ? I_FGO : I_D2; // usable (spec)
        else begin
          dma_addr <= CRAM_CART_BASE[22:0] + {eff_dma[21:0], 1'b0};
          dma_dst  <= {{(IMEM_BITS - 14){1'b0}}, d_dst[13:0]};
          dma_left <= d_len;
          dma_hi   <= 1'b0;
          dma_imem <= 1'b0;
          dma_ret  <= 1'b0;
          st <= I_DBURST;
        end
      I_DBURST: if (!dma_imem || (of_empty && !prog_busy && !od_we && !od_g)) begin
                                          // (an overlay: once its queue drains)
                                          // 64 words per request; the
        bh <= 8'd0;                       // fresh half-count per burst
        dma_len <= (dma_left >= 32'd64)   // splitter serves it legally
                   ? 8'd128 : {dma_left[6:0], 1'b0};
        dma_go  <= 1'b1;
        d_fin   <= 1'b0;
        st <= I_DWAIT;
      end
      I_DWAIT: if (d_fin && !dma_hi && !dma_we) begin
        d_fin <= 1'b0;                    // every half of this burst is
        st <= (dma_left == 0) ? (dma_mesh != 2'd0 ? I_MSTR : pf_ret ? I_PFW :
                                 dma_ret ? I_OCLR : dma_two ? I_FGO : I_D2)
                              : I_DBURST;           // landed now
        if (dma_left == 0 && dma_mesh != 2'd0) ml_str <= ml_str + 3'd1;
      end
      // ---- the cart mesh's loader (see its registers, above) ----------
      I_ML: begin
        ml_o <= 10'd0; ml_uv <= 13'd0; ml_uf <= 13'd0; msel <= 3'd0;
        ml_e <= ol_base + 14'd1; ml_new <= 1'b1; dma_mesh <= 2'd0;
        st <= I_MRD;
      end
      I_MRD: st <= I_MCK;                 // the word presented
      I_MCK: begin                        // ...and readable this cycle
        st <= I_MRD;
        case (msel)
          3'd0: begin
            ml_n <= ol_long
                    ? ((dl_data > OLX_MAX) ? OLX_MAX[9:0] : dl_data[9:0])
                    : ((dl_data > OL_MAX)  ? OL_MAX[9:0]  : dl_data[9:0]);
            msel <= 3'd1;
            if (dl_data == 32'd0) st <= I_TXP;
          end
          3'd1: begin ml_mesh <= dl_data; msel <= 3'd2; end
          3'd2:                           // its flags: a cart mesh, its
            if (dl_data[14] && !ml_mesh[31] &&         // descriptor in DMEM?
                ml_mesh <= DMEM_WORDS - CMESH_WORDS) msel <= 3'd3;
            else begin ml_obj <= 1'b1; ml_okr <= 1'b0; st <= I_MNX; end
          3'd3: begin ml_d0 <= dl_data; msel <= 3'd4; end
`ifdef Z33_OLD_STREAM
          3'd4: begin ml_d1 <= dl_data; msel <= 3'd5; end
          3'd5: begin ml_d2 <= dl_data; msel <= 3'd6; end
          3'd6: begin ml_d3 <= dl_data; msel <= 3'd7; end
`else
          3'd4: msel <= 3'd5;
          3'd5: begin ml_d1 <= stream_eff; msel <= 3'd6; end
          3'd6: begin ml_d2 <= stream_eff; msel <= 3'd7; end
`endif
`ifdef Z33_OLD_STREAM
          default: begin ml_d4 <= dl_data; st <= I_MCHK; end
`else
          default: begin ml_d3 <= stream_eff; ml_d4 <= dl_data; st <= I_MCHK; end
`endif
        endcase
      end
      I_MCHK: begin                       // the verdict (gpu.py _cart_mesh)
        ml_obj <= 1'b1; ml_okr <= ml_valid;
        if (ml_valid) begin
          ml_uv <= ml_uv + {4'd0, ml_nv[8:0]};
          ml_uf <= ml_uf + {3'd0, ml_nf[9:0]};
          ml_str <= 3'd1;
          st <= I_MSTR;
        end else st <= I_MNX;
      end
      I_MSTR:                             // its streams, one burst run each
        if (ml_str == 3'd4) begin dma_mesh <= 2'd0; st <= I_MNX; end
        else if (ml_len == 32'd0) ml_str <= ml_str + 3'd1;
        else begin
          dma_addr <= CRAM_CART_BASE[22:0] + {ml_eff[21:0], 1'b0};
          dma_left <= ml_len;
          dma_hi   <= 1'b0;
          dma_imem <= 1'b0;
          dma_ret  <= 1'b0;
          dma_mesh <= ml_str[1:0];
          st <= I_DBURST;
        end
      I_MNX: begin
        ml_o <= ml_o + 10'd1; ml_e <= ml_e + OL_STRIDE[13:0]; msel <= 3'd1;
        st <= (ml_o + 10'd1 == ml_n) ? I_TXP : I_MRD;
      end
      // ---- the second request (spec.DMA2_*): the same engine, again --
      // ---- the far mover (spec.FAR_GO): after the mover's two -----------
      I_FGO: st <= (d_fg == 32'd0 || swept2) ? I_OVL : I_FCLR;
      I_FCLR: begin                       // GO cleared, whatever it held
        f_i <= 13'd0;
        if (!f_ok) st <= I_OVL;
        else if (f_store) st <= I_FRD;    // a store reads DMEM first
        else begin f_req <= 1'b1; st <= I_FRUN; end
      end
      I_FRD: st <= I_FCK;                 // registered-read wait
      I_FCK: begin f_wd <= dl_data; f_req <= 1'b1; st <= I_FRUN; end
      I_FRUN: if (f_ack) begin            // (a fetch's word is written to
        f_i <= f_i + 13'd1;               //  DMEM by ext_we, this clock)
        if (f_i + 13'd1 == d_fl[12:0]) st <= I_OVL;
        else if (f_store) st <= I_FRD;    // (a fetch is one run: the words
                                          //  keep coming, an ack each)
      end
      I_D2: begin
        d_src <= m2_src; d_dst <= m2_dst; d_len <= m2_len; d_go <= m2_go;
        dma_two <= 1'b1;
        st <= I_DCLR;
      end
      // ---- overlays: the same burst, into PROGRAM space ---------------
      // Safe by the frame model, not by a rule: the VM has halted and the
      // next frame starts at PC 0, so a cart cannot overwrite the code it
      // is standing on.
      I_PF: begin
          dma_addr <= CRAM_CART_BASE[22:0] + {vpm_lat[21:0] + {2'd0, ic_line[VPM_BITS-1:10], 10'd0}, 1'b0};
          dma_dst  <= {pf_frame, 10'd0};
          dma_left <= VPM_PAGE;
          dma_hi   <= 1'b0;
          dma_imem <= 1'b1;
          dma_ret  <= 1'b0;
          pf_ret   <= 1'b1;
          st <= I_DBURST;
        end
      I_PFW: if (of_empty && !prog_busy && !od_we && !od_g) begin   // (the page's last word has landed)
        dma_imem <= 1'b0; st <= I_PFD;
      end
      I_PFD: begin
        ptag[pf_frame] <= pf_tag; pval[pf_frame] <= 1'b1; pf_ret <= 1'b0;
        st <= I_VW;
      end
      I_OVL:
        if (o_go == 32'd0) st <= I_CARD;
        else if (vpm_on ||                // (spec.VPM_BASE: the SRAM is the program's cache -- nothing moves under it)
                 o_len == 32'd0 || o_len > OVL_MAX[31:0] || o_src[31] ||
`ifdef Z33_OLD_LIMITS
                 o_dst[31] || eff_ovl[31] ||
                 eff_ovl + o_len > CRAM_WORDS[31:0] ||
                 o_dst + o_len > IMEM_WORDS[31:0]) st <= I_OCLR;
`else
                 |o_dst[31:15] || |eff_ovl[31:22] ||
                 {1'b0,eff_ovl[21:0]} + {7'd0,o_len[15:0]} > CRAM_WORDS[22:0] ||
                 {1'b0,o_dst[14:0]} + o_len[15:0] > IMEM_WORDS[15:0]) st <= I_OCLR;
`endif
        else begin
          dma_addr <= CRAM_CART_BASE[22:0] + {eff_ovl[21:0], 1'b0};
          dma_dst  <= o_dst[IMEM_BITS-1:0];
          dma_left <= o_len;
          dma_hi   <= 1'b0;
          dma_imem <= 1'b1;
          dma_ret  <= 1'b1;
          st <= I_DBURST;
        end
      I_OCLR: if (of_empty && !prog_busy && !od_we && !od_g) begin
        dma_imem <= 1'b0; st <= I_CARD;  // (the last queued word has landed)
      end

      // ---- the card, at the mover's instant (spec.SD_*) ---------------
      // The wait is counted in FRAMES here, which is the whole of the
      // determinism: the staging buffer may have been full for ages, but
      // nothing is visible to the cart until the frame the law names.
      I_CARD:
        if (c_busy) begin
          if (~&c_age) c_age <= c_age + 8'd1;
          if (card_ready && !c_seen) begin   // the card finished HERE --
            c_seen <= 1'b1;                  // whatever the law says the
            c_lat  <= c_age + 8'd1;          // deadline is
          end
          if (c_wait == 6'd1) begin       // this is the frame it lands,
            c_i <= 13'd0;                 // and it lands whatever is in
            c_busy <= c_save_r ? 1'b0 : c_busy;
            st <= c_save_r ? I_CCLR : I_CRD;   // a save has nothing to
          end else begin                       // copy back -- see I_CRD
            c_wait <= c_wait - 6'd1;
            st <= (s_go == 32'd0) ? I_CGO : I_CDG;
          end
        end else if (s_go == 32'd0) st <= I_CDG;
        else if (!req_ok_sd) st <= I_CCLR;
        else begin                        // latched: a cart rewriting the
          c_age    <= 8'd0;               // cells now changes nothing
          c_seen   <= 1'b0;
          c_slot_r <= s_slot[15:0];
          c_off_r  <= s_off;
          c_dst_r  <= s_dst[13:0];
          c_len_r  <= s_len[12:0];
          c_busy   <= 1'b1;
          c_save_r <= go_save;
          c_go_r   <= s_go[7:0];
          c_wait   <= go_wait;
          c_j      <= 13'd0;
          st <= go_save ? I_CSV : I_CDG;
        end
      I_CGO: st <= I_CDG;                 // re-assert GO: the cart does
                                          // not get to cancel physics
      I_CCLR: st <= I_CDG;                // refused: GO cleared, no move
      // the counters, every frame, so a probe cart can say WHERE a card
      // read stops instead of us inferring it from a colour
      // a save reads DMEM at the LATCH and hands each word to the card's
      // buffer, so what lands is what the cart had when it asked -- a
      // cart that scribbles over the source mid-flight cannot corrupt it
      I_CSV: st <= I_CSV2;              // registered-read wait
      I_CSV2: begin
        if (c_j != c_len_r) begin
          sd_sw_we <= 1'b1;
          // APF asks for word 0 (measured: its first address IS the one
          // we give it) and captures the slot ABOVE it -- stable across
          // both a combinational and a registered read, so this is the
          // bridge's own pipelining, not ours. Fill one slot up and every
          // word lands under the address that fetches it.
          sd_sw_a  <= c_j[9:0] + 10'd1;
          sd_sw_d  <= dl_data;
          c_j <= c_j + 13'd1;
          st <= I_CSV;
        end else st <= I_CDG;           // filled: card_req fires here
      end
      I_CDG: st <= I_CDG2;
      I_CDG2: st <= I_CDG3;
      I_CDG3: st <= I_CDG4;
      I_CDG4: begin                       // the movers are done: sweep
        swept2 <= 1'b1;                   // again so the paint sees what
        dsel <= 6'd0;                     // they left, not what they found
        st <= I_DRD;
      end
      // The legislated frame has come, so the data lands -- ready or not.
      //
      // This state used to wait on card_ready, on the reasoning that a
      // slow card should stretch the frame rather than hand over short
      // data. That reasoning built an UNBOUNDED WAIT ON AN EXTERNAL
      // DEVICE into the frame machine: on glass the first card request
      // never completed, frame_done never fired, and the console showed
      // black forever. No simulation could catch it -- card_model.v
      // always completes, so the model that made the timing test harsh
      // also made failure impossible to reach.
      //
      // The law lands at frame N + SD_LATENCY unconditionally, and now so
      // does this. A card that misses the deadline yields wrong pixels,
      // which spec.py already names as a fault to find on glass. Wrong
      // pixels can be seen and debugged; a hung console cannot.
      I_CRD: st <= I_CWR;                 // (card_ready is diagnostic now)
      I_CWR: begin                        // ...and commit it to DMEM
        card_we <= 1'b1;
        st <= I_CWR2;
      end
      I_CWR2: begin
        c_i <= c_i + 13'd1;
        if (c_i + 13'd1 == c_len_r) begin
          c_busy <= 1'b0;
          st <= I_CCLR;                   // landed: clear GO, the protocol
        end else st <= I_CWR;
      end
      I_TXP: st <= I_TXP2;              // present TEX_PAGE
      I_TXP2: st <= I_TXP3;
      I_TXP3: begin                     // which slot this load fills
        // out of range reads as page 0 (spec.tex_page): TEX_PAGES is
        // 24 and the field holds 0..31, so this cannot just mask
        t_slot <= (dl_data[4:0] < TEX_PAGES[4:0]) ? dl_data[4:0] : 5'd0;
                                        // every cart that
        st <= I_TXC;                    // never heard of pages says 0
      end
      I_TXC: st <= I_TXC2;              // present TEX_SRC
      I_TXC2: st <= I_TXR;
      I_TXR:
        if (dl_data == 32'd0 || dl_data[31] ||
            dl_data[30:0] + 31'd680 > DMEM_WORDS[30:0]) st <= I_TFN;
        else begin
          t_src <= dl_data[13:0]; t_i <= 10'd0; st <= I_TXW;
        end
      I_TXW: st <= I_TXD;               // registered-read wait
      I_TXD: begin                      // low texel this cycle...
        tex_we <= 1'b1; tex_a <= tslot_base + {4'd0, t_i, 1'b0};
        tex_d <= dl_data[14:0];
        st <= I_TXD2;
      end
      I_TXD2: begin                     // ...high texel the next
        tex_we <= 1'b1; tex_a <= tslot_base + {4'd0, t_i, 1'b1};
        tex_d <= dl_data[30:16];
        t_i <= t_i + 10'd1;
        st <= (t_i == 10'd679) ? I_TFN : I_TXW;
      end
      // ---- the aims (spec.TEXF_BASE): pages out of the far memory -------
      // ...and the aims a band (spec.TEXB_PTR), through the same states with
      // tb_mode up: their list is entered again at every band's start and
      // left at the first aim that belongs to the band after.
      I_TFN: st <= I_TFN2;              // present the count
      I_TFN2: st <= I_TFN3;
      I_TFN3: begin
        tf_n <= (dl_data > TEXF_MAX) ? TEXF_MAX[4:0] : dl_data[4:0];
        tf_k <= 5'd0;
        st <= (dl_data == 32'd0) ? I_TBP : I_TFE;
      end
      I_TFE: st <= I_TFE2;              // present the aim
      I_TFE2: st <= I_TFE3;
      I_TFE3:
        // (a band's list) TEXB_NEXT: this aim is the next band's. It stays
        // where it is -- unless it is the first looked at for a band past
        // the first, which is exactly the one that was left.
        if (tb_mode && dl_data[31] && !(tb_first && tpass != 6'd1))
          st <= I_GK;
        else begin
          tb_first <= 1'b0;
          if ((tb_mode && dl_data[30]) || tf_end > 25'h1000000) begin
            // TEXB_NONE, or off the far end: passed over
            if (tb_mode) tb_k <= tb_k + 8'd1; else tf_k <= tf_k + 5'd1;
            st <= !tf_last ? I_TFE : tb_mode ? I_GK : I_TBP;
          end else begin
            t_slot <= (dl_data[28:24] < TEX_PAGES[4:0]) ? dl_data[28:24] : 5'd0;
            tf_a <= dl_data[23:0]; t_i <= 10'd0;
            f_req <= 1'b1; st <= I_TFR;
          end
        end
      I_TFR: if (f_ack) begin           // the word: its low texel now...
        tex_we <= 1'b1; tex_a <= tslot_base + {4'd0, t_i, 1'b0};
        tex_d <= f_rd[14:0]; tf_hi <= f_rd[30:16];
        st <= I_TFH;
      end
      I_TFH: begin                      // ...the high one, and the next word
        tex_we <= 1'b1; tex_a <= tslot_base + {4'd0, t_i, 1'b1};
        tex_d <= tf_hi;
        t_i <= t_i + 10'd1;
        if (t_i != 10'd679) st <= I_TFR;  // one run: the next word's ack
                                          // is no sooner than this clock
        else begin
          if (tb_mode) tb_k <= tb_k + 8'd1; else tf_k <= tf_k + 5'd1;
          st <= !tf_last ? I_TFE : tb_mode ? I_GK : I_TBP;
        end
      end
      // ---- where the band list is, and how long (spec.TEXB_PTR) ---------
      I_TBP: st <= I_TBP2;              // present the pointer
      I_TBP2: st <= I_TBP3;
      I_TBP3: begin
        tb_base <= dl_data[13:0]; tb_k <= 8'd0; tb_n <= 8'd0;
        st <= (dl_data != 32'd0 && dl_data <= TEXB_LIM) ? I_TBN : I_PLN;
      end
      I_TBN: st <= I_TBN2;              // present its count
      I_TBN2: st <= I_TBN3;
      I_TBN3: begin
        tb_n <= (dl_data > TEXB_MAX) ? TEXB_MAX[7:0] : dl_data[7:0];
        st <= I_PLN;
      end
      // ---- the plates (spec.PLATE_BASE): four words each, judged, and
      // their first row on the glass found ---------------------------------
      I_PLN: st <= I_PLN2;              // present the count
      I_PLN2: st <= I_PLN3;
      I_PLN3: begin
        pl_n <= (dl_data > PLATE_MAX) ? PLATE_MAX[2:0] : dl_data[2:0];
        pl_i <= 2'd0; pl_c <= 2'd0; pl_anylit <= 1'b0;
        st <= (dl_data == 32'd0) ? I_GK : I_PLW;
      end
      I_PLW: st <= I_PLW2;              // present word pl_c of plate pl_i
      I_PLW2: st <= I_PLW3;
      I_PLW3: begin
        pl_c <= pl_c + 2'd1;
        st <= (pl_c == 2'd3) ? I_PLS : I_PLW;
        case (pl_c)
          2'd0: begin q_a <= dl_data[23:0]; q_ok <= (dl_data[31:24] == 8'd0); end
          2'd1: begin                   // x, y: signed, within +-1023
            q_x <= dl_data[10:0]; q_y <= dl_data[26:16];
            q_ok <= q_ok && pl_s16(dl_data[15:0]) && pl_s16(dl_data[31:16]);
          end
          2'd2: begin                   // w, h: at most 1023
            q_w <= dl_data[9:0]; q_h <= dl_data[25:16];
            // (a size of nothing needs no refusing: it has no row or no
            // column on the glass, and draws none)
            q_ok <= q_ok && (dl_data[15:10] == 6'd0) && (dl_data[31:26] == 6'd0);
          end
          default: begin                // the stride: 0 is w (2w, lit); at
            // most 4095; and bit 31, PLATE_LIT: two words a pixel
            q_lit <= dl_data[31];
            q_s <= (dl_data[30:0] != 31'd0) ? dl_data[11:0] :
                   dl_data[31] ? {1'b0, q_w, 1'b0} : {2'b00, q_w};
            q_ok <= q_ok && (dl_data[30:12] == 19'd0);
            if (dl_data[31]) pl_anylit <= 1'b1;
          end
        endcase
      end
      I_PLS: begin                      // where it stands: rows above the
        // glass are stepped over a row a clock (I_PLK), the address wrapping
        q_k <= q_y[10] ? (11'd0 - q_y) : 11'd0;
        st <= I_PLK;
      end
      I_PLK:
        if (q_vis && q_k != 11'd0) begin
          q_a <= q_a + {12'd0, q_s}; q_k <= q_k - 11'd1;
        end else begin                  // (plm takes it: see pm_we)
          pl_i <= pl_i + 2'd1;
          lt_w <= 6'd0;
          st <= ({1'b0, pl_i} + 3'd1 != pl_n) ? I_PLW :
                (pl_anylit && lt_on) ? I_PLT : I_GK;
        end
      // ---- LIGHT A PIXEL: the light table, copied where the pump can read
      // it (DMEM is the geometry's while the bands are painted). 64 words,
      // four levels each, only in a frame that lists a lit plate.
      I_PLT: st <= I_PLT2;              // present word lt_w of the table
      I_PLT2: st <= I_PLT3;
      I_PLT3: begin lt_word <= dl_data; lt_b <= 2'd0; st <= I_PLT4; end
      I_PLT4: begin                     // (plt takes a level a clock: lt_we)
        lt_b <= lt_b + 2'd1;
        lt_word <= {8'd0, lt_word[31:8]};
        if (lt_b == 2'd3) begin
          lt_w <= lt_w + 6'd1;
          st <= (lt_w == 6'd63) ? I_GK : I_PLT;
        end
      end

      I_GK: begin
        seq_ran <= 1'b0; gpu_flushed <= 1'b0;
        watch_en <= !d_px[31] && !d_py[31] &&
                    (d_px < 32'd320) && (d_py < 32'd288);
        watch_addr <= {d_py[8:0], 8'd0} + {2'd0, d_py[8:0], 6'd0}
                      + {7'd0, d_py[8:0], 1'b0} + {8'd0, d_px[8:0]};
        // tri_ctr DOES reset per band: each band replays the identical
        // submission sequence, so a triangle's index is the same number
        // whichever band it lands in -- which is exactly what PICK_ID
        // means. The pick ANSWER must not reset, though: the watched
        // pixel lives in one band only, and zeroing this on the second
        // pass would throw away a hit the first pass found.
        tri_ctr <= 16'd0; cur_tri <= 16'd0;
        if (tpass == 6'd0) begin
          pick_id <= 32'hFFFFFFFF; pick_z <= 16'hFFFF; pick_sh <= 1'b0;
        end
        // the backdrop: valid source arms the pump for this frame's clear
        blit_on <= 1'b0;
        b_run   <= 1'b0;
        if (!d_bg[31] && d_bg != 32'd0 && !eff_bg[31] &&
            eff_bg + BG_WORDS <= CRAM_WORDS) begin
          blit_on  <= 1'b1;
          b_run    <= 1'b1;
          b_infl   <= 1'b0;
          b_hi     <= 1'b0;
          sk_w     <= 8'd0; sk_r <= 8'd0;
          sk_n     <= 8'd0; sk_wd <= 1'b0;
          // one band's slice of the backdrop, at its own offset: the
          // pump streams row-major, so band p starts p*BAND_WORDS in
          b_left   <= BAND_WORDS[17:0];
          dma_addr <= CRAM_CART_BASE[22:0] + {eff_bg[21:0], 1'b0} + band_half;
        end
        st <= I_GW;
      end
      I_GW: begin                         // band painted when the sequencer
        if (seq_done) seq_ran <= 1'b1;    // is done AND its last triangle
        // THE BAND'S COLOUR LIVES ON DIE NOW, so a finished band has to be
        // streamed to CRAM before the next one overwrites the buffer.
        // Only the frame's LAST band flushes standalone; every other
        // band's colour rides out on the next band's clear.
        if ((seq_ran || seq_done) && gpu_rdy && fb_widle && !gpu_flushed
            && tpass == TROWS[5:0] - 6'd1)
          begin gpu_flush_go <= 1'b1; gpu_flushed <= 1'b1; end
        else if ((seq_ran || seq_done) && !gpu_flush_go && !gpu_flush_busy
                 && gpu_rdy && fb_widle
                 && (tpass != TROWS[5:0] - 6'd1 || gpu_flushed)) begin
          gpu_flushed <= 1'b0;
          if (tpass != TROWS[5:0] - 6'd1) begin
            tpass <= tpass + 6'd1;        // the next band: I_GK re-pulses
            // ...after the band's aims, if any are left (spec.TEXB_PTR)
            tb_mode <= 1'b1; tb_first <= 1'b1;
            st <= (tb_k != tb_n) ? I_TFE : I_GK;   // start, and zseq walks the same
          end else begin                  // object list again from the top
            tb_mode <= 1'b0;
            tpass <= 6'd0;                // ready for the next FRAME -- the
            aui <= 0;                     // one place this is cleared, so
            au_addr <= AU_BASE[13:0];     // the three paths INTO I_GK do
            pws <= 2'd0; st <= I_PW;      // not each need to remember
          end
        end
      end
      I_AUW: st <= I_AUC;                 // registered-read wait
      I_AUC: begin                        // one AU word into the engine
        // the odd words are ctrl: bits 10:8 name this voice's page. Read
        // HERE, from the register, and never from an event -- a page is
        // 2 Kbit copied between frames, not a value a sample can change.
        if (aui[0]) wpg[aui[4:1]] <=
            dl_data[AU_PAGE_SHIFT + 2 : AU_PAGE_SHIFT];
        aui <= aui + 1'b1;
        au_addr <= au_addr + 1'b1;
        if (aui == 5'd31) begin
          evi <= 8'd0; au_addr <= AU_EV_BASE[13:0]; st <= I_EVW;
        end else st <= I_AUW;
      end
      I_EVW: st <= I_EVC;                 // registered-read wait
      I_EVC: begin                        // one event word into the engine
        ev_we <= 1'b1; ev_a <= evi; ev_d <= dl_data;
        evi <= evi + 8'd1;
        au_addr <= au_addr + 1'b1;
        st <= (evi == 2 * AU_EV_MAX) ? I_ARW : I_EVW;
      end
      I_ARW: st <= I_ARC;                 // registered-read wait
      I_ARC: if (dl_data != 32'd0) begin  // a cold start asked for
               au_rst <= 1'b1; st <= I_ARZ;
             end else st <= I_GRP;
      I_ARZ: st <= I_GRP;                 // ...and the cell cleared
      I_PW:                             // the pick's answer, THREE cells
        if (pws != 2'd2) pws <= pws + 2'd1;   // PICK_ID, PICK_Z, PICK_SH
        else begin visi <= 10'd0; pwalk <= 1'b0; st <= I_VIS; end
      // ---- THE SENSOR'S ANSWER (spec.VIS_BASE) -----------------------
      // OL_MAX cells, one an object, straight out of the rasterizer's
      // own tally. A frame late by construction -- the count is not
      // finished until the last band is, same as the pick.
      // ONE CLOCK BEHIND ITS ADDRESS. The tally moved off a LUTRAM
      // with a combinational read onto an M10K with a registered one
      // (832 ALM to ~70), so visi PRESENTS an address on its clock and
      // the word arrives on the next. It therefore runs 0..OL_MAX --
      // one more beat than there are cells -- writing cell visi-1 on
      // every beat but the first.
      I_VIS: begin
        if (!pwalk) begin
`ifdef F40_VIS_SKIP
          // Beat OL_MAX still commits the last registered short-list tally.
          // For short lists vis_wr is false on every beat from 65 to 511.
          // Keep all eight gaze slots and the independent perception walk.
          if (!ol_long && visi == OL_MAX[9:0]) visi <= 10'd512;
          else
`endif
          visi <= visi + 10'd1;
          // 512 beats for the tallies, then GAZE_MAX for the gaze's answers
          if (visi == 10'd511 + GAZE_MAX[9:0]) begin
            if (perc_on) begin pwalk <= 1'b1; pv <= 9'd0; pph <= 2'd0; end
            else begin audi <= 5'd0; st <= I_AUD; end
          end
        end else begin
          // ...then, if asked, where each object was (spec.PERC_BASE)
          pph <= (pph == 2'd2) ? 2'd0 : pph + 2'd1;
          if (pph == 2'd2) begin
            pv <= pv + 9'd1;
            if (pv == OLX_MAX[8:0] - 9'd1) begin
              pwalk <= 1'b0; audi <= 5'd0; st <= I_AUD;
            end
          end
        end
      end
      // ---- THE MIXER'S ANSWER (spec.AUD_BASE) ------------------------
      // One word a voice, and a frame late for the same reason as the
      // pick and the pixel count: the total is not finished until the
      // frame's last sample is. It reads the bank the mixer is NOT
      // filling, so nothing has to be timed against the audio clock.
      I_AUD: begin
        audi <= audi + 5'd1;
        if (audi == AU_CHANNELS[4:0]) st <= I_AUW;
      end
      // ---- THE GRADE TABLE (spec.GRADE_SRC) --------------------------
      // 0 or a pointer that would run past DMEM leaves the table alone
      // and the glass ungraded, which is what every cart written before
      // this one does without knowing it.
      I_GRP: st <= I_GRR;
      I_GRR: st <= I_GRR2;
      I_GRR2:
        // THE WHOLE POINTER IS JUDGED (build 117). Only its low fourteen
        // bits were, and DMEM is exactly 2^14 words: a pointer of 0x4000
        // + a was "inside" here and the table was loaded from a, where
        // the law (gpu.grade: 0 < src <= DMEM_WORDS - GRADE_WORDS) leaves
        // the glass ungraded. carts/witness/stray.zol is that cart.
        if (dl_data == 32'd0 || dl_data[31] || (|dl_data[30:14])
            || dl_data[13:0] > (DMEM_WORDS[13:0] - GRADE_WORDS[13:0]))
          begin gr_on <= 1'b0; st <= I_WVC; end
        else begin
          gr_on <= 1'b1;
          g_addr <= dl_data[13:0]; gi <= 6'd0; st <= I_GRW;
        end
      I_GRW: st <= I_GRC;               // registered-read wait
      I_GRC: begin                      // one level into the video head
        gr_we <= 1'b1; gr_a <= gi[4:0]; gr_d <= dl_data[23:0];
        gi <= gi + 6'd1;
        g_addr <= g_addr + 1'b1;
        st <= (gi == GRADE_WORDS[5:0] - 6'd1) ? I_WVC : I_GRW;
      end
      I_WVC: st <= I_WVC2;              // present WAV_SRC
      I_WVC2: st <= I_WVR;
      I_WVR:                            // 0 or negative: the whole bank
        // (build 117: and a pointer past DMEM -- the law adds a page to
        //  the WHOLE word and every voice keeps what it had; the low
        //  fourteen bits alone named a page inside, and it was loaded)
        if (dl_data == 32'd0 || dl_data[31] || (|dl_data[30:14])) st <= I_FIN;
        else begin w_src <= dl_data[13:0]; w_ch <= 4'd0; st <= I_WVN; end
      I_WVN: begin                      // this voice's page, or skip it
        w_i <= 6'd0;
        if (w_bad) begin                // past DMEM: keep what it had,
          w_ch <= w_ch + 4'd1;          // exactly WAV_SRC's old rule,
          st <= (w_ch == AU_CHANNELS[3:0] - 4'd1) ? I_FIN : I_WVN;
        end else st <= I_WVW;
      end
      I_WVW: st <= I_WVD;               // registered-read wait
      I_WVD: begin                      // one word: four signed samples
        wav_we <= 1'b1; wav_ch <= w_ch; wav_a <= w_i; wav_d <= dl_data;
        w_i <= w_i + 6'd1;
        if (w_i == WAV_WORDS[5:0] - 6'd1) begin
          w_ch <= w_ch + 4'd1;
          st <= (w_ch == AU_CHANNELS[3:0] - 4'd1) ? I_FIN : I_WVN;
        end else st <= I_WVW;
      end
      I_FIN: begin frame_done <= 1'b1; busy <= 1'b0; st <= I_IDLE; end
      default: st <= I_IDLE;
      endcase
    end
  end

  assign meter = {m_evfire, m_evload, m_skp, m_blkd, m_seq, m_stall, m_idle, m_walk, m_clr};
endmodule
`default_nettype wire
