// zgpu.v -- the Zeta rasterizer in silicon, defined by zeta/gpu.py's
// _fill(): SUBPIXEL vertices sampled at pixel centers, and a per-face
// DEPTH test against an on-die z-buffer -- the two precision laws that
// separate this machine from the PS1 it grew out of. Bit-equal to the
// Python spec, enforced by the cross.
//
// zseq feeds screen triangles (36-bit subpixel coordinates: a 32-bit DL
// coordinate shifted by SUB fits exactly) over a rdy/go handshake. One
// `start` clears frame and depth (one pixel per cycle); the walk runs a
// two-stage pipeline: stage 1 covers the pixel and reads its depth,
// stage 2 depth-tests and commits framebuffer and depth together.
`default_nettype none

module zgpu (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,       // pulse: clear, then accept triangles
    input  wire        flush_go,     // pulse: the FRAME's last band --
                                     // its clear never comes, so it
                                     // needs a standalone pass
    input  wire        first_band,   // nothing to flush behind this one
    output wire        flush_busy,
    input  wire [8:0]  tile_y0,     // first screen row this pass owns; the
                                    // depth plane covers TH rows from here
                                    // and nothing outside is touched
    input  wire        blit_mode,   // this frame clears to an IMAGE: the
                                    // backdrop (spec.BG_SRC) -- the same
                                    // clear pipeline, fed by a stream
    input  wire        blit_we,     // a backdrop word is presented
    input  wire [31:0] blit_word,   // {z16, 1'b?, rgb555}
    output wire        blit_take,   // ...and consumed this cycle
    // PLATES, PLACED (spec.PLATE_BASE): after the band's clear and before
    // its first face, zeta_top pumps rows of plate words at the cursor.
    // A word is a pixel -- depth, a clear bit, colour -- and goes to the
    // commit as a face's pixel does, tested and nobody's.
    input  wire        pump_on,     // this frame lists plates
    input  wire        pump_row,    // a row begins at (pump_x, pump_y)
    input  wire [8:0]  pump_x,
    input  wire [8:0]  pump_y,
    input  wire        pump_we,     // a word is presented
    input  wire [31:0] pump_word,
    input  wire        pump_end,    // the band's plates are done
    output wire        pump_take,   // ...and consumed this cycle
    output wire        pump_wait,   // in the pump: waiting on zeta_top
    input  wire        stall,       // freeze: the write FIFO needs a beat
    output wire [2:0]  m_st,        // METER (roadmap 15): this unit's
                                    // state, so zeta_top can time each
                                    // phase without reaching inside it
    output wire        rdy,         // cleared and idle: tri_go welcome
    input  wire        tri_go,
    input  wire signed [35:0] tx0, ty0, tx1, ty1, tx2, ty2,
    input  wire [50:0] tc0,         // the three channel bases at vertex
                                    // A, 17 bits each: {r5,g5,b5} for
                                    // color faces, {u5*w', v5*w', w'}
                                    // for textured (the crown's trio)
    input  wire signed [25:0] tcxr, tcyr,  // per-channel color gradients,
    input  wire signed [25:0] tcxg, tcyg,  // CFP fixed point -- zero for
    input  wire signed [25:0] tcxb, tcyb,  // flat faces, so flat is just
                                           // the degenerate case
    input  wire [15:0] tz0,         // depth at vertex A (0 for DL)
    input  wire signed [25:0] tzx,  // depth gradients, ZFP fixed point
    input  wire signed [25:0] tzy,
    // framebuffer writes (gutter-strided rows: ZW+1 words each)
    output wire        fb_we,
    output wire [16:0] fb_waddr,
    output wire [14:0] fb_wdata,
    // the pick register's tap (spec.PICK_*): every depth-buffer commit,
    // mirrored the cycle it lands -- clear/backdrop flagged, triangle
    // commits carrying the paint-order id the sequencer counted
    input  wire [15:0] tri_id,
    input  wire        t_tex,       // this triangle samples the page
    input  wire [14:0] t_tint,      // ...and is LIT by this, per face
    input  wire        t_tinton,
    input  wire [13:0] t_oid,       // {colour, edged, index+1}: nine bits of owner
    input  wire [44:0] edge_pal,    // spec.EDGE_PAL: outline colours 1, 2, 3 (5:5:5 each)
    // THE MATERIALS (spec.MAT_SRC, build 119): whether any is read this frame,
    // and the table's loader (a word a level: 5:5:5, what each channel's level becomes)
    input  wire        mat_on,
    input  wire        mat_we,
    input  wire [4:0]  mat_a,       // a LEVEL
    input  wire [44:0] mat_d,       // ...and the three materials' words of it, {3, 2, 1}
    input  wire  [8:0] vis_a,       // THE SENSOR's readout port
    output wire [16:0] vis_q,       // (spec.VIS_BASE)
    // THE GAZE (spec.GAZE_BASE): the watched pixels the law accepted,
    // loaded in order, and their answers read back after the last band
    input  wire        gz_we,
    input  wire  [2:0] gz_wa,
    input  wire [17:0] gz_wd,       // {y[8:0], x[8:0]}
    input  wire  [3:0] gz_n,        // how many there are, 0..GAZE_MAX
    input  wire  [2:0] gz_ra,
    output wire [24:0] gz_q,        // {owner[8:0], z16}
    // WHERE ON THE GLASS (spec.PERC_BASE): the window, and an object's
    // box and window count, read through the sensor's own readout port
    input  wire [31:0] fov_win,     // x0 | x1<<8 | y0<<16 | y1<<24, in twos
    output wire [48:0] per_q,       // {fov[16:0], maxy, miny, maxx, minx}
    input  wire [14:0] edge_rgb,    // ...and the colour an edge is drawn
    input  wire        t_otint,     // ...and OBJ_OTINT lights flat faces
    input  wire        t_span,      // OBJ_LODSPAN
    input  wire        anch_on,     // spec.TEX_ANCHOR: the crown at anchors
    input  wire [14:0] clear555,    // spec.CLEAR_SET: what the clear lays down
    input  wire        t_join,      // OBJ_JOIN: the high two pick the slot
    input  wire        t_wrap,      // OBJ_WRAP: the texel is the low five
                                    // bits of a seven-bit coordinate
    input  wire [4:0]  t_page,      // which of the TEX_PAGES pages
    input  wire        t_blend,     // OBJ_BLEND: composite, no depth
    input  wire [4:0]  t_alpha,     // ...in sixteenths, 16 = opaque
    input  wire        t_add,       // ...ADDITIVELY, if BLEND_ADD
    // ---- FOG (spec.FOG_*): the z-buffer already knows the distance ----
    input  wire [14:0] fog_rgb,     // what distance fades toward, 555
    input  wire        fog_dither,  // spec.FOG_DITHER: the fog's sum rounded by the pixel's place
    input  wire        fog_dinv,    // spec.FOG_DITHER_INV: ...by the pattern's complement
    input  wire [15:0] fog_near,    // where it begins
    input  wire [4:0]  fog_shift,   // 0 = off; else how fast it thickens
    input  wire        tex_we,      // the page's load port (one texel)
    input  wire [14:0] tex_a,
    input  wire [14:0] tex_d,
    output wire        zw_we,
    output wire [16:0] zw_addr,
    output wire [15:0] zw_data,
    output wire        zw_clr,
    output wire        zw_sh,      // THE SPARE BIT (spec.BG_SHADOW):
                                   // the plate's shadow mask at this
                                   // cleared pixel, for the pick tap
    output wire [15:0] zw_tri
);
  `include "params.vh"

  localparam S_IDLE = 3'd0, S_CLR = 3'd1, S_WAIT = 3'd2, S_WALK = 3'd3,
             S_FLUSH = 3'd4, S_PUMP = 3'd5;
  reg [2:0]  st;
  reg [16:0] fl;                    // flush cursor, band-local
  reg [16:0] fl_a;                  // ...and where it lands in CRAM
  reg        fl_v;
  // THE FLUSH RIDES THE CLEAR. A separate pass per band cost one whole
  // extra screen of cycles (+93,929 on cube = exactly one (ZW+2)*ZH
  // loop). It is avoidable: the clear already reads cmem one cycle
  // ahead of writing it through the s1 pipeline, so ONE loop hands the
  // previous band's pixel to CRAM while laying this band's clear value
  // down behind it. One extra pass per FRAME instead of per band.
  //
  // Three things had to be true and each was found the hard way:
  //   - the band base is captured when the CLEAR ends, not in S_WAIT
  //     (S_WAIT runs on after zeta_top advances tpass, so a capture
  //     there latched the NEXT band's base and every band flushed to
  //     the wrong rows);
  //   - only the frame's LAST band flushes standalone;
  //   - rdy must mean DRAINED (see above), or the clear starts reading
  //     cmem while the previous band's last writes are still in flight.
  reg [16:0] pv_base;               // CRAM base of the band being flushed
  reg        fl_arm;                // ...and whether there is one
  reg [16:0] clr;
  reg [16:0] bclr, bfl;              // ...the same cursors on die, where a row is ZW words
  reg [8:0]  ccol;                  // column within the row during clear:
                                    // backdrop words fill 0..ZW-1, the two
                                    // gutter cells always take clear/ZFAR
  wire       bpix = blit_mode && (ccol < ZW[8:0]);
  wire       cadv = (st == S_CLR) && (!bpix || blit_we);
  assign     blit_take = bpix && blit_we && !stall && (st == S_CLR);
  assign     pump_wait = (st == S_PUMP);
  assign     pump_take = (st == S_PUMP) && pump_we && !stall;
  reg signed [35:0] v [0:5];        // x0 y0 x1 y1 x2 y2, subpixel
  reg [50:0] c0;
  reg [15:0] fz0;
  reg signed [25:0] fzx, fzy;
  // THE HOLD FIX (build 102). zseq's tzy fed fzy register-to-register
  // across the module boundary, and the fitter PACKED fzy into the depth
  // multiplier's DSP input register -- a fixed site it cannot pad with
  // routing delay -- so at the fast corners the data arrived too early:
  // hold -0.073 ns at 0C, five bits of the bus violating. Same class as
  // discovery's s2_z -> zmem. The multiplier now takes fzy through an
  // AND with zarm: set when a triangle latches, cleared after the plane
  // products are taken, so it is 1 at the only beat zpy0 captures (nine
  // or more after the latch) and the product is UNCHANGED -- but fzy no
  // longer touches the DSP directly, so it cannot be packed there, and
  // the path to zpy0 runs through the whole multiplier. zarm is set by
  // its own sequence rather than derived from zpy0's enable, so
  // synthesis cannot prove the AND redundant and remove it.
  reg               zarm;
  wire signed [25:0] fzy_m = fzy & {26{zarm}};
  reg signed [25:0] fcx [0:2], fcy [0:2];   // r, g, b color gradients
  reg [8:0]  px, py, lx, hx, hy;    // walk cursor and clamped box (pixels);
                                    // lx: THIS row's anchor (see the walk)
  // ---- THE SPAN WALK (frontier B1) ---------------------------------------
  // The box walk stepped every pixel of every row from the box's left edge
  // to its right, and the census (tools/geo_census.py) put the cost: at
  // the TND brawl's peak frame 366,232 walked pixels for 162,834 covered
  // -- the walk landed on its triangle 0.44 of the time. A triangle is
  // CONVEX, so a row's coverage is one interval; the walk now visits that
  // interval and little else:
  //   START  each row begins at the ANCHOR, the previous row's first
  //          covered pixel (the box corner on the first row)
  //   SEEKL  covered there, and covered to its left: step left, drawing
  //          nothing, until the left neighbour is not -- then draw
  //   SEEKR  not covered there: step right; the first covered pixel
  //          draws at once (everything left of it was not covered)
  //   DRAW   left to right; the first uncovered pixel ENDS THE ROW
  // EXACT BY CONSTRUCTION: every pixel is still visited by stepping the
  // same accumulators by the same adds (a left step is the right step's
  // inverse, and int64 wrap commutes), each covered pixel commits exactly
  // once, left to right, rows top to bottom -- the order the law and the
  // span-level rule (OBJ_LODSPAN: the level from a row's FIRST covered
  // pixel) both read. Seek steps run no texture ladder at all.
  // An UNCOVERED anchor does not say which way the row's coverage lies --
  // a sliver leaning left, or the narrowing rows above a bottom vertex,
  // can sit wholly LEFT of the last row's left end -- but each failing
  // edge does: its function improves in the direction its x step points,
  // given the triangle's orientation (the sign of e0 + e1 + e2, which is
  // constant: twice the area). Failing edges that disagree, or one that
  // no x step can fix, mean the row holds nothing.
  //   SEEKLU  not covered, coverage to the left: step left until covered,
  //           then SEEKL on to the interval's left end
  // A degenerate triangle (zero area) keeps its anchor at the box's left
  // edge: every row seeks right from there.
  localparam [2:0] W_START = 3'd0, W_SEEKL = 3'd1, W_SEEKR = 3'd2, W_DRAW = 3'd3,
                   W_SEEKLU = 3'd4;
  reg [2:0]  wph;                   // the walk's phase in this row
  reg        ori_p, ori_n;          // orientation: positive, negative area
  reg [8:0]  bxl;                   // the box's left edge (seeks stop there)
  // FOUR BITS, and the width is deliberate: the sequence now runs 10 down
  // to 0 and a count a parameter drives never gets its width by luck
  // (the localparam [5:0] that wedged a frame in silence, build 90).
  reg [3:0]  boxing;                // 11: the extents, 10: box, 9..4: edge
                                    // seed, 2,1: planes
  integer i;

  function signed [35:0] min3(input signed [35:0] a, b, c);
    min3 = (a < b) ? ((a < c) ? a : c) : ((b < c) ? b : c);
  endfunction
  function signed [35:0] max3(input signed [35:0] a, b, c);
    max3 = (a > b) ? ((a > c) ? a : c) : ((b > c) ? b : c);
  endfunction

  // clamped pixel bounding box: subpixel min/max, arithmetic >> SUB --
  // exactly gpu.py's lo/hi
  wire signed [35:0] mnx = min3(v[0], v[2], v[4]) >>> SUB;
  wire signed [35:0] mxx = max3(v[0], v[2], v[4]) >>> SUB;
  wire signed [35:0] mny = min3(v[1], v[3], v[5]) >>> SUB;
  wire signed [35:0] mxy = max3(v[1], v[3], v[5]) >>> SUB;
  // THE EXTENTS, REGISTERED (frontier B5). At 51.84 MHz the worst path on
  // the die ran from the just-latched vertices through min3/max3, the
  // clamp, and the empty-box compare into the state register: 1.76 ns
  // over 19.29. Two compares and a decision are a cycle; four are not. So
  // the first beat (boxing 11) only takes the extents, and the box and its
  // verdict are made a beat later from these -- one clock a triangle, the
  // law unchanged.
  reg signed [35:0] bmnx, bmxx, bmny, bmxy;
  wire signed [35:0] lox = (bmnx < 0) ? 36'sd0 : bmnx;
  wire signed [35:0] hix = (bmxx > ZW - 1) ? ZW - 1 : bmxx;
  // THE TILE (roadmap 15, step 1): the box is clamped to the BAND of
  // rows this pass owns, so the depth plane only has to exist for that
  // band -- which is where 61% of this device's block memory was going.
  // Bands are FULL WIDTH on purpose: a triangle row is then either
  // wholly inside the tile or wholly outside, never split, so OBJ_LODSPAN
  // (which holds one mip across a row from its first covered pixel)
  // cannot pick a different level either side of a seam. Clamping the
  // walk is only safe while that holds; the moment tiles divide rows
  // (step 2), coverage has to be masked AFTER the span arithmetic
  // instead. gpu.py carries both forms -- see its `clip`/`naive_clip`.
  // (band_lo/band_hi, NOT ty0/ty1 -- those are already this module's
  //  triangle vertex-Y inputs, and shadowing them would compile)
  wire signed [35:0] band_lo = {27'd0, tile_y0};
  wire signed [35:0] band_hi = band_lo + TH - 1;
  wire signed [35:0] loy = (bmny < band_lo) ? band_lo : bmny;
  wire signed [35:0] hiy = (bmxy > band_hi) ? band_hi : bmxy;
  wire box_empty = (lox > hix) || (loy > hiy);

  // depth plane: z at the walk start point, then exact incremental
  // accumulation (+= gradient << SUB per step) -- addition-only, so it
  // equals the law's multiply form bit for bit. Setup is spread over two
  // boxing phases (products, then the sum) off the REGISTERED cursor --
  // the single-cycle version missed timing by half a nanosecond.
  wire signed [17:0] zdx = sx[17:0] - v[0][17:0];
  wire signed [17:0] zdy = sy[17:0] - v[1][17:0];
  reg signed [43:0] zpx0, zpy0;
  // THE EIGHT PLANE PRODUCTS, A MULTIPLIER EACH AGAIN (build 128). Build 127 had one take them in turn, to spare seven
  // DSP blocks for logic to come; the logic came, and it is the turns' muxes there is no room for, with 22 blocks idle.
  reg signed [45:0] zacc, zrow;
  wire [15:0] zsmp = zacc[45] ? 16'd0 :
                     (|zacc[44:24]) ? 16'hFFFF : zacc[23:8];
  // color planes: three clones of the depth interpolator (same CFP=8
  // fixed point, same clamped gradients), sampled clipped to 0..31
  reg signed [43:0] cpx0 [0:2], cpy0 [0:2];
  reg signed [45:0] cacc [0:2], crow [0:2];
  wire [4:0] csmp [0:2];
  genvar gc;
  generate for (gc = 0; gc < 3; gc = gc + 1) begin : csamp
    assign csmp[gc] = cacc[gc][45] ? 5'd0 :
                      (|cacc[gc][44:13]) ? 5'd31 : cacc[gc][12:8];
  end endgenerate

  // ---- THE CROWN: per-pixel perspective recovery ------------------------
  // The channels carry u*w', v*w', w' -- affine-legal -- so each pixel
  // must divide to get back true u,v. One divide per pixel is impossible
  // in one beat, so a textured pixel takes SEVEN, each a single small
  // operation: seed, Newton, scale, shift, gradient-LOD, sample. Flat and
  // Gouraud pixels are untouched at one beat. The rate is content's
  // problem; the picture is the law's.
  reg [3:0]  tph;
  reg [19:0] wcl, nn;
  reg [4:0]  emsb;
  reg [8:0]  rr0;
  reg [28:0] tt;
  reg [15:0] rr1;
  // U AND V TOGETHER, through TWO multipliers. It was one, and the
  // ladder spent four beats on it -- multiply u, shift it home,
  // multiply v, shift it home -- because there was nothing to spend.
  // Stage 3 freed nineteen DSP blocks and this is what an idle
  // multiplier is FOR: not a second feature, the same feature in
  // fewer beats. Two beats become one, twice.
  reg signed [43:0] praw_u, praw_v;
  reg [14:0] ucfp0, ucfp1;           // 7.8 under OBJ_WRAP, 5.8 otherwise
  reg        twrap, tjoin;
  // ---- THE CROWN AT ANCHORS (spec.TEX_ANCHOR) ----------------------------
  // A span-level textured face that is not joined takes the divide at the
  // row's first pixel and every sixteenth after, and a straight line
  // between. The ladder is not touched and nothing is muxed into it: for
  // the anchor AHEAD the plane accumulators themselves are moved sixteen
  // pixels on (AM_FWD), the ladder runs on them as it always does
  // (AM_LAD), and they are moved back (AM_BACK). Then sixteen pixels go
  // by at a beat each (AM_RUN), the coordinate an add.
  localparam [2:0] AM_FIRST = 3'd0, AM_FWD = 3'd1, AM_LAD = 3'd2,
                   AM_BACK = 3'd3, AM_RUN = 3'd4;
  reg        tanch;
  reg [2:0]  am;
  reg        afirst;                 // the row's first anchor is in hand
  reg signed [19:0] a0u, a0v, a1u, a1v;   // the anchors: signed, unclipped
  reg signed [25:0] accu, accv;      // sixteen times the coordinate
  reg signed [20:0] adu, adv;        // anchor to anchor
  reg [3:0]  aj;
  function signed [19:0] aclip(input signed [43:0] v);   // to +-2^19
    aclip = v[43] ? ((&v[43:19]) ? v[19:0] : 20'sh80000)
                  : ((|v[43:19]) ? 20'sh7FFFF : v[19:0]);
  endfunction
  function [14:0] sclip(input signed [25:0] a);   // acc >> 4, to 0..top
    sclip = a[25] ? 15'd0 :
            twrap ? ((|a[25:19]) ? 15'd32767 : a[18:4])
                  : ((|a[25:17]) ? 15'd8191 : {2'b00, a[16:4]});
  endfunction
  // THE PLANES' STEP, ITS SIZE CHOSEN. The planes move a pixel right, a
  // pixel left, sixteen on and sixteen back, never two of those at once:
  // one add and one subtract a plane, their operand a pixel's step or
  // sixteen. (The first anchors built four sums a plane and the build was
  // 94 ALMs over the device: CI runs 46240135771 and 46240137459.)
  wire go_left = seek_left || (!covered &&
                   (wph == W_SEEKLU || (wph == W_START && dir_l)));
  // (and the sum is CHOSEN late, not the sign: which way the walk steps
  // comes out of the edge functions near the end of the clock, and a sign
  // taken from it missed setup by 0.690 ns -- zgpu v -> cacc, CI run
  // 46246130746. The operand is from registers alone.)
  wire cbig = tanch && (am == AM_FWD || am == AM_BACK);
  wire signed [45:0] cplus [0:2], cminus [0:2];
  genvar gcm;
  generate for (gcm = 0; gcm < 3; gcm = gcm + 1) begin : g_cmove
    wire signed [45:0] dl_ = cbig ? {{12{fcx[gcm][25]}}, fcx[gcm], 8'd0}
                                  : {{16{fcx[gcm][25]}}, fcx[gcm], 4'd0};
    assign cplus[gcm]  = cacc[gcm] + dl_;
    assign cminus[gcm] = cacc[gcm] - dl_;
  end endgenerate
  // (the anchor's clip is taken once, and the pixel's own from it: what
  // lies within 0..top lies within +-2^19)
  wire signed [19:0] au_c = aclip(psh_u), av_c = aclip(psh_v);
  function [14:0] uclip20(input signed [19:0] a);
    uclip20 = a[19] ? 15'd0 :
              twrap ? ((|a[19:15]) ? 15'd32767 : a[14:0])
                    : ((|a[19:13]) ? 15'd8191 : {2'b00, a[12:0]});
  endfunction
  wire signed [25:0] accu_n = accu + {{5{adu[20]}}, adu};
  wire signed [25:0] accv_n = accv + {{5{adv[20]}}, adv};
  reg [4:0]  tpage5;                 // the object's page, for the join
  reg [14:0] tbase_px;               // THIS pixel's page base: the object's
                                     // (beat 0), or its neighbour's (beat 5)
  reg [42:0] gm;                     // the running gradient maximum
  reg        cov_r;                  // covered, LATCHED on beat 0: the
                                     // edge functions are 37-bit products,
                                     // and gating the ladder on them live
                                     // put that whole tree in the crown's
                                     // clock-enable (-2.233 ns, boot 69b)
  reg [1:0]  plod;
  wire signed [45:0] pw = cacc[2];
  wire [19:0] wc_c = pw[45] ? 20'd256 :               // clip(w, 256,
                     (|pw[44:20]) ? 20'hFFFFF :       //      2^20 - 1)
                     (pw[19:0] < 20'd256) ? 20'd256 : pw[19:0];
  wire [4:0] e_c = wc_c[19] ? 5'd19 : wc_c[18] ? 5'd18 : wc_c[17] ? 5'd17 :
                   wc_c[16] ? 5'd16 : wc_c[15] ? 5'd15 : wc_c[14] ? 5'd14 :
                   wc_c[13] ? 5'd13 : wc_c[12] ? 5'd12 : wc_c[11] ? 5'd11 :
                   wc_c[10] ? 5'd10 : wc_c[9]  ? 5'd9  : 5'd8;
  wire [19:0] n_c = wc_c << (5'd19 - e_c);
  wire [6:0]  rom_i = n_c[18:12];
  // the products, WIDENED: a Verilog multiply takes the width of its
  // operands, not of its result -- the 38-bit Newton product evaluated
  // at 29 bits is how the first crown came out a single flat texel
  wire [29:0] r0n = {21'd0, rr0} * {10'd0, nn};
  wire [37:0] r0t = {29'd0, rr0} * {9'd0, tt};
  wire [8:0]  rom_c = RECIP_ROM_V[{3'd0, rom_i} * 9 +: 9];
  function signed [26:0] pclip(input signed [45:0] v);   // clip to +-2^26
    pclip = v[45] ? ((v < -46'sd67108864) ? -27'sd67108864 : v[26:0])
                  : ((v > 46'sd67108863) ? 27'sd67108863 : v[26:0]);
  endfunction
  function [14:0] uclip(input signed [43:0] v);   // clip to 0..8191, or
    uclip = v[43] ? 15'd0 :                       // (OBJ_WRAP) to 0..32767
            twrap ? ((|v[43:15]) ? 15'd32767 : v[14:0])
                  : ((|v[43:13]) ? 15'd8191 : {2'b00, v[12:0]});
  endfunction
  // TWO scale multiplies, u and v on the same beat -- it was one, muxed
  // by tph, and the ladder paid two extra beats for the muxing.
  wire signed [43:0] pmul_u = pclip(cacc[0]) * $signed({1'b0, rr1})
                            + (44'sd1 <<< (emsb + 5'd6));
  wire signed [43:0] pmul_v = pclip(cacc[1]) * $signed({1'b0, rr1})
                            + (44'sd1 <<< (emsb + 5'd6));
`ifdef Z34_OLD_SHIFT
  wire signed [43:0] psh_u = praw_u >>> (emsb + 5'd7);
  wire signed [43:0] psh_v = praw_v >>> (emsb + 5'd7);
`else
  // W is clamped to [256,1048575]. The right shift is 15..26.
  // Prepare the variable part in beat 1, three beats before use.
  (* preserve *) reg [3:0] shift_tail;
  always @(posedge clk)
    if (st==S_WALK && !stall && boxing==0 && tph==4'd1)
      shift_tail <= emsb[3:0] - 4'd8;
  wire signed [43:0] psh_u = $signed(praw_u[43:15]) >>> shift_tail;
  wire signed [43:0] psh_v = $signed(praw_v[43:15]) >>> shift_tail;
`endif
  // the LOD by the quotient rule (thresholds multiplied through by W),
  // ONE term per beat through ONE multiplier: four beats, a running max.
  // Packed into a single beat this was the whole timing violation --
  // four multiplies, four absolutes and a max tree between two flops.
`ifdef Z34_OLD_GRAD
  wire [14:0] ua_sel = (tph <= 4'd8) ? ucfp0 : ucfp1;
  wire signed [25:0] gg_sel = (tph == 4'd7 || tph == 4'd9) ? fcx[2] : fcy[2];
`else
  // Only phases 7..10 consume the gradient. Keep their operands
  // independent of the commit/seek enable. At 4/5 prepare X, at
  // 7/8/9 prepare Y/X/Y. A stall must hold both selections.
  (* preserve *) reg signed [25:0] gg_sel;
  (* preserve *) reg use_v;
  always @(posedge clk)
    if (st==S_WALK && !stall) begin
      gg_sel <= (tph==4'd7 || tph==4'd9) ? fcy[2] : fcx[2];
      use_v <= tph==4'd8 || tph==4'd9;
    end
  wire [14:0] ua_sel = use_v ? ucfp1 : ucfp0;
`endif
  wire signed [25:0] gb_sel = (tph == 4'd7) ? fcx[0] :
                              (tph == 4'd8) ? fcy[0] :
                              (tph == 4'd9) ? fcx[1] : fcy[1];
  // (43 bits: a seven-bit coordinate's term is two bits wider than a
  // five-bit one's, and the law's is exact)
  // SIZED TO ITS OPERANDS (build 127): written as a 43 x 43 product (the concatenation made it unsigned) it
  // took two DSP blocks; it is a 16 x 26 signed product, exact in 42 bits, and one block.
  wire signed [41:0] gprod = $signed({1'b0, ua_sel}) * gg_sel;
  wire signed [42:0] gterm = {{9{gb_sel[25]}}, gb_sel, 8'd0}
                             - {gprod[41], gprod};
  wire [42:0] gabs41 = gterm[42] ? -gterm : gterm;
  wire [42:0] gmax_n = (tph == 4'd7 || gabs41 > gm) ? gabs41 : gm;
  wire [1:0] lod_c = {1'b0, gm >= {18'd0, wcl, 5'd0}}
                   + {1'b0, gm >= {17'd0, wcl, 6'd0}}
                   + {1'b0, gm >= {16'd0, wcl, 7'd0}};
  wire [4:0] u5 = ucfp0[12:8], v5 = ucfp1[12:8];
  // the joined slot: page + (u >> 5) + 4 * (v >> 5), past the last is 0
  wire [5:0] jsum = {1'b0, tpage5} + {4'd0, ucfp0[14:13]} + {2'd0, ucfp1[14:13], 2'd0};
  wire [4:0] jpage = (jsum < TEX_PAGES[5:0]) ? jsum[4:0] : 5'd0;
  wire [10:0] tex_addr = (plod == 2'd0) ? {1'b0, v5, u5} :
                         (plod == 2'd1) ? (11'd1024 + {3'd0, v5[4:1],
                                                       u5[4:1]}) :
                         (plod == 2'd2) ? (11'd1280 + {5'd0, v5[4:2],
                                                       u5[4:2]}) :
                                          (11'd1344 + {7'd0, v5[4:3],
                                                       u5[4:3]});
  // an uncovered pixel writes nothing, so it owes no texel: it pays beat
  // 0, then leaves -- roughly half of any bounding box, skipped

  // edge functions at the PIXEL CENTER ((p << SUB) + HALF): 37-bit exact
  // differences, 64-bit wrapping products -- numpy int64's own domain
  wire signed [36:0] sx = $signed({24'd0, px, 1'b1, {(SUB - 1){1'b0}}});
  wire signed [36:0] sy = $signed({24'd0, py, 1'b1, {(SUB - 1){1'b0}}});
  wire signed [36:0] d01x = {v[2][35], v[2]} - {v[0][35], v[0]};
  wire signed [36:0] d01y = {v[3][35], v[3]} - {v[1][35], v[1]};
  wire signed [36:0] d12x = {v[4][35], v[4]} - {v[2][35], v[2]};
  wire signed [36:0] d12y = {v[5][35], v[5]} - {v[3][35], v[3]};
  wire signed [36:0] d20x = {v[0][35], v[0]} - {v[4][35], v[4]};
  wire signed [36:0] d20y = {v[1][35], v[1]} - {v[5][35], v[5]};
  wire signed [36:0] f0x = sx - {v[0][35], v[0]};
  wire signed [36:0] f0y = sy - {v[1][35], v[1]};
  wire signed [36:0] f1x = sx - {v[2][35], v[2]};
  wire signed [36:0] f1y = sy - {v[3][35], v[3]};
  wire signed [36:0] f2x = sx - {v[4][35], v[4]};
  wire signed [36:0] f2y = sy - {v[5][35], v[5]};
  // ---- THE EDGE FUNCTIONS, STEPPED (roadmap GEN6 stage 3) --------------
  // These were six 37x37 products evaluated AT EVERY WALKED PIXEL, and the
  // only thing done with them is a sign test. The fitter attributed the
  // cost exactly -- zgpu Mult4..Mult9, four blocks each, TWENTY-FOUR of
  // the device's sixty-six -- and "the DSPs have been 66/66 since the
  // crown" is quoted in this tree as the reason three separate per-pixel
  // features had to be shaped around it.
  //
  // An edge function is AFFINE in (x, y): stepping x by one pixel adds
  // -d_iy << SUB, stepping y by one row adds +d_ix << SUB, and both are
  // shifts of registers the face setup already holds. So the products are
  // needed ONCE PER TRIANGLE, at the box corner, and one multiplier
  // sequenced over six phases does that.
  //
  // EXACTNESS IS THE TRAP AND IT IS NOT THE ARITHMETIC. gpu.py evaluates
  // these in numpy int64, which WRAPS, and this file assigned a 74-bit
  // product to a 64-bit wire, which truncates to match. Addition commutes
  // with that modulus, so an accumulator gives the identical answer --
  // PROVIDED it is exactly 64 bits and wraps. Widening it "to be safe"
  // breaks bit-equality on precisely the wide guard-band triangles the
  // risk names.
  reg signed [63:0] eacc [0:2];     // the edge at THIS pixel
  reg signed [63:0] erow [0:2];     // ...and at the start of this row
  reg signed [63:0] eseed [0:2];    // the corner value, being built
  // TWO holding registers, and the reason is the fitter's: with one, the
  // phase that produced the second product ALSO subtracted it, so the
  // path ran py -> sy -> f (a 37-bit subtract) -> a 37x37 multiply -> a
  // 64-bit subtract, all in one cycle. STA named it exactly: py[4] ->
  // eseed[2][60], the worst path in the device. Now the multiply's output
  // only ever reaches a register, and the subtract reads two registers.
  reg signed [63:0] emac, emac2;    // the shared multiplier's two terms
  wire signed [36:0] emA =
      (boxing == 4'd9) ? d01x : (boxing == 4'd8) ? d01y :
      (boxing == 4'd7) ? d12x : (boxing == 4'd6) ? d12y :
      (boxing == 4'd5) ? d20x : d20y;
  wire signed [36:0] emB =
      (boxing == 4'd9) ? f0y : (boxing == 4'd8) ? f0x :
      (boxing == 4'd7) ? f1y : (boxing == 4'd6) ? f1x :
      (boxing == 4'd5) ? f2y : f2x;
  // THE OPERANDS, REGISTERED (frontier B5). At 51.84 MHz the phase select,
  // the operand muxes and the 37x37 multiply together ran 1.53 ns over
  // (574 paths, boxing -> emac2). The muxes now feed registers and the
  // multiply reads them a beat later; the schedule had a beat to give --
  // the last one only subtracted -- so the seed takes the same seven.
  reg signed [36:0] emA_r, emB_r;
  wire signed [63:0] emP = emA_r * emB_r;
  // the steps: shifts of the same differences, sign-extended to the
  // accumulator's exact width
`ifdef Z34_OLD_STEP
  wire signed [63:0] edx0 = {{23{d01y[36]}}, d01y, {SUB{1'b0}}};
  wire signed [63:0] edx1 = {{23{d12y[36]}}, d12y, {SUB{1'b0}}};
  wire signed [63:0] edx2 = {{23{d20y[36]}}, d20y, {SUB{1'b0}}};
`else
  // Only Y deltas feed the left lookahead, seek and commit chain.
  // Capture once in the existing setup window, before the first pixel.
  (* preserve *) reg signed [36:0] step01, step12, step20;
  always @(posedge clk)
    if (st==S_WALK && boxing==4'd9 && !stall) begin
      step01 <= d01y; step12 <= d12y; step20 <= d20y;
    end
  wire signed [63:0] edx0 = {{23{step01[36]}}, step01, {SUB{1'b0}}};
  wire signed [63:0] edx1 = {{23{step12[36]}}, step12, {SUB{1'b0}}};
  wire signed [63:0] edx2 = {{23{step20[36]}}, step20, {SUB{1'b0}}};
`endif
  wire signed [63:0] edy0 = {{23{d01x[36]}}, d01x, {SUB{1'b0}}};
  wire signed [63:0] edy1 = {{23{d12x[36]}}, d12x, {SUB{1'b0}}};
  wire signed [63:0] edy2 = {{23{d20x[36]}}, d20x, {SUB{1'b0}}};
  wire covered = ((eacc[0] >= 0) && (eacc[1] >= 0) && (eacc[2] >= 0)) ||
                 ((eacc[0] <= 0) && (eacc[1] <= 0) && (eacc[2] <= 0));
  // frontier B1: the LEFT neighbour's coverage, one step back (x - 1 adds
  // +edx), so a seek never has to step out and back again
  wire signed [63:0] eL0 = eacc[0] + edx0;
  wire signed [63:0] eL1 = eacc[1] + edx1;
  wire signed [63:0] eL2 = eacc[2] + edx2;
  wire covered_l = ((eL0 >= 0) && (eL1 >= 0) && (eL2 >= 0)) ||
                   ((eL0 <= 0) && (eL1 <= 0) && (eL2 <= 0));
  wire seek_left = (wph == W_START || wph == W_SEEKL || wph == W_SEEKLU)
                   && covered_l && (px > bxl);
  wire commit    = covered && !seek_left;   // (SEEKR / DRAW: covered commits)
  // at an uncovered pixel, which way each failing edge wants: right if its
  // value grows stepping right (a right step adds -edx: edx's sign is d_y's)
  wire f0 = ori_p ? (eacc[0] < 0) : (eacc[0] > 0);
  wire f1 = ori_p ? (eacc[1] < 0) : (eacc[1] > 0);
  wire f2 = ori_p ? (eacc[2] < 0) : (eacc[2] > 0);
  // WHICH WAY EACH EDGE WANTS, FROM REGISTERS. The vertices stand still from the box to the row's end, so the signs of
  // their differences are taken while the box is set up (boxing 11..1) and held: the early row end no longer opens
  // with a 37-bit subtract and compare. (v -> crow missed setup by 1.311 ns: CI run 51181798684. Registering the
  // differences whole cost some 300 ALMs, and the device: run 51187607461.)
  reg [2:0] dpos, dneg;
  always @(posedge clk)
    if (boxing != 4'd0) begin
      dpos <= {d20y > 0, d12y > 0, d01y > 0};
      dneg <= {d20y < 0, d12y < 0, d01y < 0};
    end
  wire r0 = ori_p ? dneg[0] : dpos[0];
  wire r1 = ori_p ? dneg[1] : dpos[1];
  wire r2 = ori_p ? dneg[2] : dpos[2];
  wire l0 = ori_p ? dpos[0] : dneg[0];
  wire l1 = ori_p ? dpos[1] : dneg[1];
  wire l2 = ori_p ? dpos[2] : dneg[2];
  wire want_r = (f0 && r0) || (f1 && r1) || (f2 && r2);
  wire want_l = (f0 && l0) || (f1 && l1) || (f2 && l2);
  wire stuck  = (f0 && !r0 && !l0) || (f1 && !r1 && !l1) || (f2 && !r2 && !l2);
  wire degen  = !ori_p && !ori_n;
  wire dir_r  = degen || (want_r && !want_l && !stuck);
  wire dir_l  = !degen && want_l && !want_r && !stuck;
  // (frontier B1: a pixel the walk does not COMMIT owes no ladder at all;
  // the span walk's seeks pass over pixels without committing them)
  // THE EARLY REJECT (Zeta-1 D2b). A textured pixel that is HIDDEN owes
  // no texel either. The depth plane's word for this pixel has been on zq
  // since beat 1 -- the cursor stopped here a beat before -- so beat 1
  // takes the verdict into a register and beat 2 acts on it: the pixel
  // goes to the commit as it is, where the same compare (s2_pass) on the
  // same two words turns it away. Three beats, not six or thirteen.
  //   The one pixel that may not leave early is the span's first, while
  // it still owes the span its level: the law takes the level there,
  // hidden or not.
  reg  hid_r;
  // (under anchors a pixel is a beat already, and the ladder that runs is
  // an anchor's, which no pixel's depth may cut short)
  wire tdone = !ttex || !commit || (tph == 4'd1 && !cov_r) || (tph == 4'd12)
               || (tph == 4'd2 && hid_r && !(tspan && lod_dirty) && !tanch)
               || (tanch && am == AM_RUN);
  // the next row starts from the anchor -- or, when this very pixel is the
  // row's first AND its last, from here
  function fits30(input signed [35:0] a);
    fits30 = (a[35:29] == {7{a[29]}});
  endfunction
  reg seek_safe;
  always @(posedge clk)
    if (st == S_WALK && boxing == 4'd9 && !stall)
      seek_safe <= fits30(v[0]) && fits30(v[1]) && fits30(v[2])
                && fits30(v[3]) && fits30(v[4]) && fits30(v[5]);
  wire missed = seek_safe && !degen && !covered &&
                ((wph == W_SEEKR && want_l) || (wph == W_SEEKLU && want_r));
  wire use_cur = commit && (wph != W_DRAW) && !degen;
  wire signed [63:0] rb0 = use_cur ? eacc[0] : erow[0];
  wire signed [63:0] rb1 = use_cur ? eacc[1] : erow[1];
  wire signed [63:0] rb2 = use_cur ? eacc[2] : erow[2];
  wire signed [45:0] rbz = use_cur ? zacc : zrow;
  wire [8:0]         rbx = use_cur ? px : lx;

  assign m_st = st;
  assign flush_busy = (st == S_FLUSH);
  // RDY MEANS DRAINED, not merely "stopped walking". The commit runs a
  // two-stage pipeline, so when the walk's box is exhausted there are
  // still pixels in flight that have not reached cmem. Reporting ready
  // then let the next band's clear begin READING cmem before the last
  // writes landed -- a handful of wrong pixels a band, always
  // walk-written, never clear-written, which is exactly the shape of
  // the race. Costs one cycle a band and nothing else.
  assign rdy = (st == S_WAIT) && !s1_v && !s1_clr;   // accepting a tri writes nothing --
                                 // always safe; only walking freezes

  // ---- the depth buffer, gutter-strided like the framebuffer ------------
  // ---- THE BAND'S COLOUR, ON DIE (roadmap 15, step 4) ------------------
  // Blending needs the destination pixel, and the framebuffer lives in
  // CRAM behind a WRITE path -- the paint side has never been able to
  // read it back. That is the whole reason transparency was restricted
  // to rectangles at scanout (13b), and it is the one axis where this
  // machine sits behind a 1994 console.
  //
  // A BAND is small enough to hold. 322x32 x 15 bits = 154,560 bits,
  // about 15 of the 118 M10K blocks the shrink returned. Every write --
  // clear, backdrop, opaque face, and later a blended one -- lands here
  // at the band-local address; the whole band goes out to CRAM in one
  // pass when it closes.
  //
  // THIS STEP ADDS NO BLENDING. It moves the writes on die and flushes
  // them, and the picture must not change by a pixel. Blending is a
  // read-modify-write on top, once cross says the move itself is exact.
`ifdef F39_PACK_CMEM
  (* ramstyle = "M10K", max_depth = 2048 *) reg [14:0] cmem [0:ZW * TH - 1];
`else
  (* ramstyle = "M10K" *) reg [14:0] cmem [0:ZW * TH - 1];
`endif
  // THE IDENTITY PLANE (spec.OBJ_EDGE): who owns each pixel of this
  // band. Written where the depth is written -- only by OPAQUE faces,
  // for the same reason: a blended face is a veil, and outlining the
  // veil would draw a line around the glass instead of the thing.
  // TEN BITS, AND THE BLOCKS WERE ALREADY TEN WIDE (spec.OLX_PTR): a
  // band is 10,304 deep, which the fitter builds from 1,024 x 10 blocks
  // whether eight of the ten are used or all of them. Nine of owner,
  // one for the outline.
  //
  // max_depth, AND THE LEDGER IS WHY. The fitter cut this plane into
  // slices 4,096 deep and two bits wide -- three deep, five across,
  // FIFTEEN blocks for ten blocks' worth of bits (CI run 46189365470),
  // because a shallow stack of slices needs the smallest multiplexer on
  // the way out. This plane's way out is the flush and the outline, a
  // clock from anything urgent, so it is told to stack 1,024 deep: ten
  // bits across in one block, eleven of them.
  (* ramstyle = "M10K", max_depth = 1024 *) reg [9:0] idmem [0:ZW * TH - 1];
  // ...AND WHICH OUTLINE COLOUR ITS OWNER ASKED FOR (spec.EDGE_PAL, build
  // 110): two bits a pixel, beside the plane and not in it -- the plane's
  // blocks are ten across and full. COUNTED IN BITS: 10,304 x 2 = 20,608;
  // stacked 4,096 deep that is three blocks of the four the device had left.
  // ...AND WHICH MATERIAL (spec.MAT_SRC, build 119): two bits more, the same way. COUNTED IN BITS: 10,304 x 4 =
  // 41,216; stacked 4,096 deep (two bits a block) that is six blocks where the colour alone was three.
  (* ramstyle = "M10K", max_depth = 4096 *) reg [3:0] icmem [0:ZW * TH - 1];
  // ...and ONE ROW of it, delayed. The band is already walked pixel by
  // pixel on its way out (the previous band's flush rides the next
  // band's clear), and that walk is continuous in SCREEN order across
  // the whole frame -- so a line ZW+2 deep hands back the pixel one row
  // up, band boundaries included, for no clocks and one memory.
  // (It was "one MLAB" and was eleven: 322 deep. One M10K, read before
  // it is written at the same address -- frontier 39.)
  (* ramstyle = "M10K" *) reg [11:0] iprev [0:ZW + 1];
  reg [11:0] iq_l, iq_u;
  reg [13:0] iq_m;
  wire       gut = (wcol >= ZW[8:0]);   // a gutter cell: never on die, and it held nobody
  wire [13:0] iq = gut ? 14'd0 : iq_m;                    // (13:12 its material: this pixel's only)        // this pixel, its left, its up (11:10 the colour asked for)
  reg [8:0]  ip;                    // the delay line's pointer
  reg [8:0]  fcol, wcol;            // the column, walking and delayed
  reg        wrow0;                 // ...and whether this is screen row 0
  // SCREEN ROW 0 HAS NOTHING ABOVE IT, and the delay line at that point
  // holds the tail of the previous FRAME. The law declines the same
  // comparison, so both machines decline it together.
  wire frow0_w = (st == S_FLUSH) ? (tile_base == 17'd0 && fl < (ZW + 2))
                                 : (pv_base  == 17'd0 && clr < (ZW + 2));
  wire [8:0] wcol_w = (st == S_FLUSH) ? fcol : ccol;
  wire iadv = (st == S_FLUSH) || ((st == S_CLR) && cadv);
  reg [14:0] cq;

  // ONE BAND of depth, not a screen: (ZW+2)*TH instead of (ZW+2)*ZH.
  // This array was 61% of the device's block memory; at TH=144 it is
  // half that, and the shrink funds everything queued behind it.
`ifdef F46_PIN_RAMS
  (* ramstyle = "M10K" *)
`endif
  reg [15:0] zmem [0:ZW * TH - 1];
  reg [15:0] zq;

  // ---- two-stage commit pipeline ----------------------------------------
  // stage 1 (walk/clear cycle): cover the pixel, read its stored depth;
  // stage 2: depth test, commit framebuffer and depth writes together
  // rows are ZW+2 words since boot 35: the chip commits TWO trailing
  // beats per write burst (the edge instrument's 2px columns and the
  // x=319 -> next-row-x=0 bleed, witnessed), so the gutter is two words
  // wide and both land in dead storage whatever the mask pipeline does
  // TWO ADDRESSES, and they are no longer the same number. The FRAMEBUFFER
  // is still the whole screen (colour goes to CRAM as it always did), so
  // its address stays global; the depth plane is one band, so its index is
  // band-local. Before the tile these were one wire, and s1_a drove both.
  wire [16:0] tile_base = {8'd0, tile_y0} * (ZW[16:0] + 17'd2);       // (a block each again: build 128)
  wire [16:0] walk_addr = {8'd0, py} * (ZW[16:0] + 17'd2) + {8'd0, px};
  // THE BAND ON DIE HAS NO GUTTER (build 127). Its rows are ZW words, not ZW+2: the gutter exists for CRAM's
  // write bursts, and on die it was 64 words a band that took every plane past 8,192 deep -- 10,304 -- so each
  // bit column was one full 8K block and a second, nearly empty one (64 blocks for 45 bits a pixel; at 10,240
  // the remainder is 2,048 deep and five bits share one block). CRAM keeps its gutter; the clear and the flush
  // still step through it (clr, fl, ccol, fcol unchanged), but on die a gutter cell is never written, and what
  // it held -- the clear's ZFAR and nobody -- is put back on the way out (iq, the gaze's depth).
  wire [8:0]  brow      = py - tile_y0;
  wire [16:0] zwalk     = {brow, 8'd0} + {2'd0, brow, 6'd0} + {8'd0, px};   // brow * 320 + px
  reg        s1_v, s1_clr;
  reg        ttex;                   // latched with the id below
  reg [14:0] ttint;
  reg        tspan;
  reg [14:0] tpage_base;   // spec.TEX_STRIDE * page, resolved ONCE
  reg        tblend;
  reg [4:0]  talpha;
  reg        tadd;
  reg        lod_dirty;   // this span still owes a level
  reg        ttinton;
  reg        totint;
  reg [13:0] toid;
  // EIGHT PAGES + THEIR MIP CHAINS, 2,048 texels of stride each (1,360
  // used; a power-of-two stride makes the page index a concatenation
  // instead of a multiply, and this die has no multiplier to spare).
  // 8 x 2,048 x 15 = 245,760 bits, ~24 of the M10K blocks the tile
  // returned. One resident page was the most generation-typical limit
  // this machine had -- N64 fought a 4 KB texture cache for the same
  // reason its games look muddy.
  // THE PAGE STRIDE IS THE PAGE (spec.TEX_STRIDE). It was 2048 because
  // {page, addr} is free and a multiply is not -- and that convenience
  // held 8.1 M10K blocks of nothing, a third of the texture memory.
  // 1360 = 1024 + 256 + 64 + 16, so the multiply is four shifts and
  // three adds on a THREE-BIT page number.
`ifdef F39_PACK_TMEM
  (* ramstyle = "M10K", max_depth = 2048 *) reg [14:0] tmem [0:TEX_PAGES*TEX_STRIDE-1];
`else
  (* ramstyle = "M10K" *) reg [14:0] tmem [0:TEX_PAGES*TEX_STRIDE-1];
`endif
  // ...AND IT IS RESOLVED PER TRIANGLE, NOT PER PIXEL. The page latches
  // once at tri_go; putting the four-term add in the per-pixel address
  // cost 0.715 ns of setup for seven M10K blocks, which is the wrong way
  // round on a die where TIMING is the governing constraint. Registered
  // here, the pixel path is one 14-bit add.
  function [14:0] tbase(input [4:0] pg);
    tbase = {pg, 10'd0} + {2'd0, pg, 8'd0} + {4'd0, pg, 6'd0}
          + {6'd0, pg, 4'd0};
  endfunction
                                     // sampled through the color
                                     // interpolators' own 5-bit clamped
                                     // outputs -- u is the red channel,
                                     // v is the green channel
  reg [14:0] tq;
  reg        s1_tex;
  reg [15:0] tcur;                   // the id, LATCHED at tri_go: zseq
                                     // begins examining the next item
                                     // while this walk still runs, so a
                                     // live-sampled tag drifts +1 on the
                                     // walk's tail (the cross caught it)
  reg [15:0] s1_t;                   // ...riding the stall-gated stage
  reg [16:0] s1_a;                   // framebuffer: whole screen
  reg [16:0] s1_za;                  // depth: this band only
  reg [14:0] s1_d;
  reg [14:0] s1_tintv;
  reg        s1_tinton;
  reg        s1_otint;
  reg        s1_sh;      // the plate's shadow bit, riding the z write
  reg [13:0] s1_oid, s2_oid;   // ...and the owner, riding beside it
  reg        s2_clr;
  reg        s1_g, s2_g;         // this commit is a gutter cell: on die it goes nowhere
  reg        s1_blend;
  reg [4:0]  s1_alpha;
  reg        s1_add;
  reg        s2_v, s2_blend;
  reg [16:0] s2_za;
  // THE COLOUR'S LAST REGISTER (frontier B5). At 51.84 MHz the blend --
  // a subtract, the mode select, tmul's five adds, the sum and the clamp
  // -- ran 0.39 ns over into the tile's colour memory. The colour to
  // write takes a register and lands a clock later. Safe for the reason
  // stage 2 already was: a triangle writes each pixel once, the next one
  // spends a dozen clocks on its box before it reads anything, and the
  // flush cannot start for three clocks after the last commit.
  reg        s3_v;
  reg [16:0] s3_za;
  reg [14:0] s3_c;
  reg [15:0] s2_z;
  reg [14:0] s2_col, s2_dst;
  reg [4:0]  s2_alpha;
  reg        s2_add;
  reg [15:0] s1_z;
  // The blend is in SIXTEENTHS, so it is shifts and adds -- not thrift
  // for its own sake: every DSP on this die has been spoken for since the
  // crown, and a multiplier-free fog is the only kind still affordable.
  // Never applied to a clear or backdrop pixel: those are pre-rendered
  // content that already holds whatever air their author wanted, and
  // fogging a photograph is just haze.
  wire [16:0] fg_d = {1'b0, s1_z} - {1'b0, fog_near};
  // A VARIABLE shift, not a multiply, was the DSP thief: Quartus builds
  // barrel shifters out of DSP blocks, and this one cost nine of them on
  // a die with none to spare. Seventeen fixed shifts behind a mux is pure
  // logic and exactly as correct.
  wire [15:0] fg_r = fg_d[15:0];
  wire [15:0] fg_s = fg_d[16] ? 16'd0 :
      (fog_shift == 5'd0)  ? fg_r        : (fog_shift == 5'd1)  ? {1'b0,  fg_r[15:1]} :
      (fog_shift == 5'd2)  ? {2'b0,  fg_r[15:2]}  : (fog_shift == 5'd3)  ? {3'b0,  fg_r[15:3]} :
      (fog_shift == 5'd4)  ? {4'b0,  fg_r[15:4]}  : (fog_shift == 5'd5)  ? {5'b0,  fg_r[15:5]} :
      (fog_shift == 5'd6)  ? {6'b0,  fg_r[15:6]}  : (fog_shift == 5'd7)  ? {7'b0,  fg_r[15:7]} :
      (fog_shift == 5'd8)  ? {8'b0,  fg_r[15:8]}  : (fog_shift == 5'd9)  ? {9'b0,  fg_r[15:9]} :
      (fog_shift == 5'd10) ? {10'b0, fg_r[15:10]} : (fog_shift == 5'd11) ? {11'b0, fg_r[15:11]} :
      (fog_shift == 5'd12) ? {12'b0, fg_r[15:12]} : (fog_shift == 5'd13) ? {13'b0, fg_r[15:13]} :
      (fog_shift == 5'd14) ? {14'b0, fg_r[15:14]} : (fog_shift == 5'd15) ? {15'b0, fg_r[15]} :
                                                    16'd0;
  wire [4:0]  fg_t = (|fg_s[15:5]) ? 5'd16 :
                     (fg_s[4:0] > 5'd16) ? 5'd16 : fg_s[4:0];
  reg         s1_pmp;                // this pixel is a plate's: not fogged
  wire        fg_on = (fog_shift != 5'd0) && !s1_clr && !s1_pmp;
  // THE TINT: a textured pixel is LIT by its face's colour word instead
  // of replacing it. texel * (tint+1) >> 5, per 5-bit channel -- the +1
  // is what makes a tint of 31 pass the texel through EXACTLY rather
  // than darkening white to 30. Five conditional adds and one more, the
  // same shape fog's tmul already uses. Written when the DSPs were 66/66
  // and a multiply here would not fit; build 96 freed nineteen, so this
  // COULD now be a DSP -- it stays in logic because zero DSPs is still
  // cheaper than one, not because it has to.
  function [4:0] tmod(input [4:0] a, input [4:0] b);
    reg [10:0] p;
    begin
      p = {6'd0, a};                       // the +1 of (b+1)
      if (b[0]) p = p + {6'd0, a};
      if (b[1]) p = p + {5'd0, a, 1'b0};
      if (b[2]) p = p + {4'd0, a, 2'b0};
      if (b[3]) p = p + {3'd0, a, 3'b0};
      if (b[4]) p = p + {2'd0, a, 4'b0};
      tmod = p[9:5];
    end
  endfunction
  // OBJ_OTINT lights the UNTEXTURED branch too -- which is what actors
  // in this machine are made of. The source is muxed BEFORE the tint
  // rather than after, so one set of tmods serves both branches: the
  // flag costs three multiplexers, not three more multipliers.
  wire [14:0] tsrc = s1_tex ? tq : s1_d;
  wire        tlit = s1_tex ? s1_tinton : s1_otint;
  wire [14:0] tsrc_lit = {tmod(tsrc[14:10], s1_tintv[14:10]),
                          tmod(tsrc[9:5],   s1_tintv[9:5]),
                          tmod(tsrc[4:0],   s1_tintv[4:0])};
  wire [14:0] wq_raw = tlit ? tsrc_lit : tsrc;
  // c*(16-t) + f*t is 16c + t*(f-c): ONE multiply per channel, not two.
  // Written the first way it took 78 of the 66 DSPs this die has -- the
  // algebra is not a flourish, it is the difference between fitting and
  // not. multstyle keeps even these three in logic, because zero DSPs
  // are free and have been since the crown.
  wire signed [6:0]  fdif_10 = $signed({2'b0, fog_rgb[14:10]})
                             - $signed({2'b0, wq_raw[14:10]});
  wire signed [6:0]  fdif_5  = $signed({2'b0, fog_rgb[9:5]})
                             - $signed({2'b0, wq_raw[9:5]});
  wire signed [6:0]  fdif_0  = $signed({2'b0, fog_rgb[4:0]})
                             - $signed({2'b0, wq_raw[4:0]});
  // t is five bits, so t*(f-c) is five conditional adds. Written as a
  // multiply it was three more DSP blocks on a die that has had none
  // free since the crown; written this way it is guaranteed logic, and
  // no fitter has to be trusted to balance it away.
  function signed [12:0] tmul(input signed [6:0] d, input [4:0] t);
    begin
      tmul = (t[0] ? {{6{d[6]}}, d}        : 13'sd0)
           + (t[1] ? {{5{d[6]}}, d, 1'b0}  : 13'sd0)
           + (t[2] ? {{4{d[6]}}, d, 2'b0}  : 13'sd0)
           + (t[3] ? {{3{d[6]}}, d, 3'b0}  : 13'sd0)
           + (t[4] ? {{2{d[6]}}, d, 4'b0}  : 13'sd0);
    end
  endfunction
  // THE SMALL MULTIPLIES GO TO THE DSPs THAT ARE FREE (FRONTIER 34). Four
  // blocks have stood empty since the light table gave them back, and a
  // block is three 9 x 9s: the fog's three, the blend's three and the
  // tint's three were about 180 ALMs of conditional adds on a device that
  // had 65 left. The products are the same numbers.
  wire signed [12:0] fmul_10 = tmul(fdif_10, fg_t);
  wire signed [12:0] fmul_5  = tmul(fdif_5,  fg_t);
  wire signed [12:0] fmul_0  = tmul(fdif_0,  fg_t);
  // THE DITHER (spec.FOG_DITHER, build 120): c5 * 16 has four low bits of
  // zero, and the 4 x 4 ordered pattern of this pixel's place is WRITTEN INTO
  // THEM -- the same adders, the same width, no new sum. s1_xy is the walk's
  // cursor (its two low bits each way), riding beside s1_a.
  reg  [3:0] s1_xy;                  // {py[1:0], px[1:0]}
  reg  [3:0] fg_by;                  // spec.FOG_BAYER[y & 3][x & 3]
  always @(*) case (s1_xy)
    4'd0:  fg_by = 4'd0;   4'd1:  fg_by = 4'd8;   4'd2:  fg_by = 4'd2;   4'd3:  fg_by = 4'd10;
    4'd4:  fg_by = 4'd12;  4'd5:  fg_by = 4'd4;   4'd6:  fg_by = 4'd14;  4'd7:  fg_by = 4'd6;
    4'd8:  fg_by = 4'd3;   4'd9:  fg_by = 4'd11;  4'd10: fg_by = 4'd1;   4'd11: fg_by = 4'd9;
    4'd12: fg_by = 4'd15;  4'd13: fg_by = 4'd7;   4'd14: fg_by = 4'd13;  default: fg_by = 4'd5;
  endcase
  wire [3:0] fg_b = fog_dither ? (fg_by ^ {4{fog_dinv}}) : 4'd0;   // (15 - B is B's complement)
  wire signed [12:0] facc_10 = $signed({4'b0, wq_raw[14:10], fg_b})
                             + fmul_10;
  wire signed [12:0] facc_5  = $signed({4'b0, wq_raw[9:5], fg_b})
                             + fmul_5;
  wire signed [12:0] facc_0  = $signed({4'b0, wq_raw[4:0], fg_b})
                             + fmul_0;
  wire [14:0] wq_fog = {facc_10[8:4], facc_5[8:4], facc_0[8:4]};

  wire        s2_pass  = s1_clr || (s1_v && s1_z <= zq);
  reg        wq_we;
  reg [16:0] wq_a;
  reg [14:0] wq_d;
  always @(posedge clk) if (tri_go) begin
    tcur <= tri_id;
    ttex <= t_tex;
    ttint <= t_tint;
    tspan <= t_span;
    twrap <= t_wrap;
    tanch <= t_tex && t_span && !t_join && anch_on;
    tjoin <= t_join;
    tpage5 <= t_page;
    tpage_base <= tbase(t_page);
    tblend <= t_blend;
    talpha <= t_alpha;
    tadd   <= t_add;
    ttinton <= t_tinton;
    totint  <= t_otint;
    toid    <= t_oid;
  end
  always @(posedge clk) if (tex_we) tmem[tex_a] <= tex_d;   // tex_a is
                                    // {slot, texel}, driven by zeta_top
  always @(posedge clk) if (!stall) begin
    s1_clr <= rst_n && (st == S_CLR) && cadv;
    s1_v   <= rst_n && (((st == S_WALK) && (boxing == 0) && commit && tdone)
                    || ((st == S_PUMP) && pump_we && !pump_word[15]));
    s1_pmp <= (st == S_PUMP);
    s1_a   <= (st == S_CLR) ? (clr + tile_base) : walk_addr;
    s1_xy  <= {py[1:0], px[1:0]};
    s1_za  <= (st == S_CLR) ? bclr : zwalk;
    s1_g   <= (st == S_CLR) ? (ccol >= ZW[8:0]) : (px >= ZW[8:0]);
    s1_d   <= (st == S_CLR) ? (bpix ? blit_word[14:0] : clear555)
            : (st == S_PUMP) ? pump_word[14:0]
                            : {csmp[0], csmp[1], csmp[2]};
    s1_z   <= (st == S_CLR) ? (bpix ? blit_word[31:16] : ZFAR[15:0])
            : (st == S_PUMP) ? pump_word[31:16]
                            : zsmp;
    // Bit 15 was read by nothing until now. It rides out on the same
    // beat as the depth it was baked beside, and only during the clear:
    // where the room's sun falls does not change because an actor walked
    // in front of it.
    s1_sh  <= (st == S_CLR) && bpix && blit_word[15];
    s1_oid <= (st == S_CLR || st == S_PUMP) ? 14'd0 : toid;
    s1_t   <= tcur;
    s1_tex <= (st == S_WALK) && ttex;
    s1_tinton <= (st == S_WALK) && ttinton;
    s1_otint  <= (st == S_WALK) && totint;
    s1_blend  <= (st == S_WALK) && tblend;
    s1_alpha  <= talpha;
    s1_add    <= tadd;
    s1_tintv  <= ttint;
    tq     <= tmem[tbase_px + {4'd0, tex_addr}];
    // THE LAST BAND'S DEPTH GOES OUT TOO (spec.GAZE_BASE). The bands
    // that flush on the next band's clear already read their old depth
    // here, at clr, a clock before the clear lays its own down -- the
    // gaze takes it from where it was. Only the frame's last band
    // leaves through S_FLUSH, and for that one the read follows fl.
    zq     <= zmem[(st == S_CLR) ? bclr : (st == S_FLUSH) ? bfl : zwalk];
    // ---- A THIRD COMMIT STAGE, and the blend is why ------------------
    // The chain tmem -> texel -> tint(tmod) -> fog(tmul) -> blend(tmul)
    // -> cmem is TWO conditional-add multipliers in series behind a
    // texture fetch, and it missed the clock by 2.227 ns -- the fitter
    // named the path exactly (tmem write-enable to cmem data-in). So the
    // post-fog colour is REGISTERED here and the blend happens a cycle
    // later, which splits the two multipliers across cycles.
    //
    // Safe because the walk visits each pixel of a triangle exactly
    // once: consecutive commits are always different addresses, so
    // nothing reads a pixel this stage has not yet written. The depth
    // DECISION still happens at s2 (s2_pass, off s1_z vs zq); only the
    // write moves, so the pick tap and the fog are untouched.
    s2_v     <= s2_pass && !stall;
    s2_za    <= s1_za;
    s2_z     <= s1_z;
    s2_col   <= fg_on ? wq_fog : wq_raw;
    s2_blend <= s1_blend;
    s2_alpha <= s1_alpha;
    s2_add   <= s1_add;
    s2_oid   <= s1_oid;
    s2_clr   <= s1_clr;
    s2_g     <= s1_g;
    s2_dst   <= cq;
    // BOTH WRITES AT STAGE 3, and the alternative was measured. Keeping
    // depth at stage 2 fixes hold (+0.038) but drops Fmax to 42.23 MHz,
    // BELOW the 43.2 the video law fixes exactly -- trading a 5 ps hold
    // violation for a 1 MHz setup shortfall, which is the worse of the
    // two by a wide margin. So: both at stage 3.
    //   depth at s3:  Fmax 44.86,  hold -0.005
    //   depth at s2:  Fmax 42.23,  hold +0.038
    // The residual -0.005 is on s2_z -> zmem datain, a register feeding
    // memory with no logic between. Seeds moved it the wrong way and
    // OPTIMIZE_HOLD_TIMING could not route around it. It is five
    // picoseconds in the FAST corner and it is a KNOWN, RECORDED
    // violation, not an oversight -- the honest fix is to shorten the
    // s2_pass compare so depth can sit at stage 2 without costing Fmax,
    // and that is zseq/zgpu work for its own build.
    // THE BLEND-ORDER LAW (spec.py): a blended face tests depth and
    // writes NONE, so blended faces cannot occlude each other and their
    // composite order is exactly the display-list order the cart chose.
    if (s2_v && !s2_g) begin
      if (!s2_blend) begin
        zmem[s2_za]  <= s2_z;
        idmem[s2_za] <= s2_clr ? 10'd0 : s2_oid[9:0];   // the clear owns nobody
        icmem[s2_za] <= s2_clr ? 4'd0 : s2_oid[13:10];
      end
    end
    s3_v  <= s2_v && !s2_g;
    s3_za <= s2_za;
    s3_c  <= s2_blend ? bl_out : s2_col;
    if (s3_v) cmem[s3_za] <= s3_c;
    // reading the OLD band while the clear writes the new one behind it,
    // plus one standalone pass for the last band of the frame
    // ADDRESS AND DATA MUST BE SAMPLED FROM THE SAME CYCLE. cq lands one
    // cycle after the read is issued, so the address that goes with it is
    // the one the read used -- clr, NOT a delayed copy of clr. A `cl_d`
    // here put the address one behind the data and scattered a handful of
    // pixels a band into neighbouring rows. The S_FLUSH path opposite has
    // always used `fl` directly; the two must mirror each other.
    // ONE MUXED READ serves both jobs: the flush owns this port during
    // S_CLR and S_FLUSH, the blend during S_WALK, and those never
    // overlap. Issued with the same address the s1 stage latches, so the
    // destination pixel is waiting exactly when the commit needs it.
    if (!stall) cq <= cmem[(st == S_FLUSH) ? bfl
                         : (st == S_WALK)  ? zwalk : bclr];
    // THE OUTLINE, riding the same walk (spec.OBJ_EDGE). iq is this
    // pixel's owner, iq_l the one to its left (a single register, because
    // the walk is left to right) and iq_u the one above, out of a delay
    // line ZW+2 deep. The line is fed with iq rather than the fresh read
    // so that all three land on the same cycle as cq.
    // ONLY WHILE THE WALK IS ACTUALLY READING OUT. This block has state,
    // and clocking it through S_WALK and S_WAIT shifted the delay line by
    // however many cycles the triangles happened to take -- which put the
    // "pixel above" at the FIRST ROW OF EVERY BAND somewhere else
    // entirely, and drew 164 edges the law does not, in rows 160 and 192
    // and nowhere between. The colour read above it is stateless and did
    // not care; this does.
    if (!stall && iadv) begin
      iq_m <= {icmem[(st == S_FLUSH) ? bfl : bclr], idmem[(st == S_FLUSH) ? bfl : bclr]};
      iq_l <= iq[11:0];
      iq_u <= iprev[ip];
      iprev[ip] <= iq[11:0];
      // ZW+1 ENTRIES, NOT ZW+2. The line is fed with `iq`, which is
      // already one pixel behind the read, so the stage the register
      // itself contributes makes the total delay ZW+2 -- the row stride.
      // At ZW+2 entries it was ZW+3, one column too far back, and that
      // shows up only where an edge runs nearly HORIZONTAL: eight pixels
      // on a diagonal, out of fifteen thousand.
      ip   <= (ip == ZW[8:0]) ? 9'd0 : ip + 9'd1;
      wcol  <= wcol_w;
      wrow0 <= frow0_w;
    end
    fl_v <= !stall && ((st == S_FLUSH)
                    || ((st == S_CLR) && cadv && fl_arm));
    fl_a <= (st == S_FLUSH) ? (fl + tile_base) : (clr + pv_base);
  end
  // CRAM sees only the flush now. Nothing else writes the framebuffer.
  // THE BLEND IS THE FOG'S OWN ARITHMETIC, and reuses its adder.
  //   dst*(16-a) + src*a  ==  (dst << 4) + a*(src - dst)
  // which is exactly the shape wq_fog already computes, so tmul above --
  // five conditional adds -- serves both. Written as a real multiply it
  // cost THREE MORE DSP BLOCKS on a die that has had none free since the
  // crown: synthesis reported 79 of 66. That is the same reason the fog
  // was made multiplier-free, recorded three inches up this file, and I
  // still had to be told by the fitter.
  //
  // (The first version also sized the multiply to its 5-bit operands,
  // so `d * (16-a)` -- which needs nine bits -- wrapped, and cross
  // failed on 12,442 pixels. Both problems vanish with tmul.)
  wire signed [6:0] bd_10 = $signed({2'b0, s2_col[14:10]})
                          - $signed({2'b0, s2_dst[14:10]});
  wire signed [6:0] bd_5  = $signed({2'b0, s2_col[9:5]})
                          - $signed({2'b0, s2_dst[9:5]});
  wire signed [6:0] bd_0  = $signed({2'b0, s2_col[4:0]})
                          - $signed({2'b0, s2_dst[4:0]});
  // BLEND_ADD (spec.BLEND_MODE_SHIFT) rides the SAME multiply. Both
  // modes are dst*16 + M*a; the only difference is whether M is
  // (src - dst) or src, so the mode costs three multiplexers and not a
  // second blender -- the same trick OBJ_OTINT used one stage earlier.
  //
  // What it buys is the one thing the lerp cannot fake. A lerp can only
  // move a pixel TOWARD the source colour, so it can darken a bright
  // pixel and can never brighten one; additive is how a pixel ends up
  // brighter than either operand, which is what makes a glow read as
  // EMITTED rather than painted over.
  wire signed [6:0] bm_10 = s2_add ? $signed({2'b0, s2_col[14:10]}) : bd_10;
  wire signed [6:0] bm_5  = s2_add ? $signed({2'b0, s2_col[9:5]})   : bd_5;
  wire signed [6:0] bm_0  = s2_add ? $signed({2'b0, s2_col[4:0]})   : bd_0;
  // (the blend's three STAY in logic: as DSP multiplies s2_col -> s3_c
  // missed setup by 0.968 ns at seed 19 and 1.041 at seed 3, the only
  // family violated -- CI runs 46244047067, 46244049393)
  wire signed [12:0] bmul_10 = tmul(bm_10, s2_alpha);
  wire signed [12:0] bmul_5  = tmul(bm_5,  s2_alpha);
  wire signed [12:0] bmul_0  = tmul(bm_0,  s2_alpha);
  wire signed [12:0] bacc_10 = ($signed({2'b0, s2_dst[14:10]}) <<< 4) + bmul_10;
  wire signed [12:0] bacc_5  = ($signed({2'b0, s2_dst[9:5]}) <<< 4) + bmul_5;
  wire signed [12:0] bacc_0  = ($signed({2'b0, s2_dst[4:0]}) <<< 4) + bmul_0;
  // The lerp lands in [0, 496] and never needed this; additive reaches
  // 992, so bit 9 is the overflow and the clamp is what stops a bright
  // glow from wrapping to black. bsat is EXACTLY a[8:4] whenever the
  // value fits, so mode 0 is bit-identical to what shipped.
  function [4:0] bsat(input signed [12:0] a);
    bsat = a[12]         ? 5'd0  :
           (|a[12:9])    ? 5'd31 : a[8:4];
  endfunction
  wire [14:0] bl_out = {bsat(bacc_10), bsat(bacc_5), bsat(bacc_0)};

  // ---- THE PANEL AS A SENSOR (spec.VIS_BASE) --------------------------
  // The flush names an owner a clock, and counting them is a read, an
  // add and a write at one address. The first version got that in ONE
  // beat from a LUTRAM with a combinational read -- no hazard, no
  // forwarding, correct on the first try, and it cost 832 ALM, because
  // it wanted TWO async read ports (the counting one and the readback
  // one) and Quartus cannot make those from MLABs. It built 64 x 17
  // FLOPS and two 64-way muxes: 89% of the die to 93%.
  //
  // This is the same tally out of ONE M10K, ~70 ALM, and the whole cost
  // of that is the hazard the combinational read did not have.
  //
  // THE PORT IS SHARED, not duplicated. Counting happens during the
  // bands; the readback happens after the last one, in the frame's
  // setup states, so the two never want the port on the same clock.
  // When neither does, it serves the readback, which is free.
  //
  // THE HAZARD IS EXACTLY ONE DEEP, and it is worth writing down why,
  // because "add more forwarding until it works" is how this goes
  // wrong. A read issued on clock c returns memory as of BEFORE clock
  // c's write. The write in flight on clock c belongs to the pixel
  // BEFORE the one being read. So a read can miss exactly one write --
  // the immediately preceding pixel's -- and misses it only when that
  // pixel had the SAME owner. Which, on a span, is almost every pixel.
  // Two back is already visible in the memory, so a second stage would
  // be dead logic.
  //
  // Counted at FLUSH and not at commit, so what comes out is FINAL
  // visibility: what the panel showed, not what an object won before
  // something else drew over it. 17 bits holds a whole screen (92,160)
  // and a pixel is flushed once, so it cannot wrap.
  //
  // The zeroing walk rides the FIRST band's clear, where fl_arm is low
  // and nothing is being counted -- 64 clocks inside 10,304.
  // 512 x 17 IS STILL ONE BLOCK (spec.OLX_PTR): the tally was 64 deep
  // in a block that holds 512 of this width.
  (* ramstyle = "M10K" *) reg [16:0] vmem [0:511];
  reg  [9:0]  vclr;
  wire        vzero = !vclr[9];             // 512 clocks of the first clear
  // !stall, AND NOT MERELY fl_v. fb_we is a REQUEST that is HELD until
  // the CRAM write FIFO takes it -- address and data sit unchanged for
  // as long as the stall lasts. The framebuffer never noticed, because
  // writing the same word twice is writing it once. A COUNTER NOTICES:
  // measured, 92,736 real pixels arrived as 98,306 asserted beats, one
  // stall running fourteen clocks long. Count acceptances, not requests.
  wire        vhit  = fl_v && !stall && (iq[8:0] != 9'd0);
  // owner 1..OL_MAX becomes index 0..OL_MAX-1, and owner OL_MAX wraps
  // to OL_MAX-1 through the same subtract, which is the right answer
  wire [8:0]  a_sel = vzero ? vclr[8:0]
                    : vhit  ? (iq[8:0] - 9'd1)
                    :         vis_a;
  reg  [16:0] vq;                   // what came back, one clock later
  reg  [8:0]  b_sel;   reg b_hit;   // ...and whose it is
  reg  [8:0]  p_sel;   reg p_hit;   // the write still in flight
  reg  [16:0] p_val;
  wire [16:0] b_cur = (p_hit && (p_sel == b_sel)) ? p_val : vq;
  wire [16:0] b_val = b_cur + 17'd1;
  wire        vwe   = vzero || b_hit;
  wire [8:0]  vwa   = vzero ? vclr[8:0] : b_sel;
  wire [16:0] vwd   = vzero ? 17'd0     : b_val;
  always @(posedge clk) begin
    vq    <= vmem[a_sel];
    b_sel <= a_sel;
    b_hit <= rst_n && vhit;
    p_sel <= b_sel;
    p_hit <= rst_n && b_hit;
    p_val <= b_val;
    if (!rst_n) vclr <= 10'd0;
    else if (start && first_band) vclr <= 10'd0;
    else if (vzero) vclr <= vclr + 10'd1;
    if (rst_n && vwe) vmem[vwa] <= vwd;
  end
  assign vis_q = vq;

  // ---- THE GAZE (spec.GAZE_BASE) ---------------------------------------
  // EIGHT PIXELS FOR ONE COMPARATOR. The pick register is an ear: it
  // hears every depth commit and keeps the one at its pixel, which is
  // why there is one of it. The flush needs no ear. It walks the frame
  // a pixel a clock in SCREEN order -- the outline's delay line depends
  // on exactly that -- with the pixel's owner (iq) and, as of the mux
  // above, its depth (zq) arriving on the clock its address does. The
  // law accepts the list only in scan order, so the next pixel anyone
  // asked about is always the ONE at the pointer: compare the walk's
  // row and column against it, and on a match keep what is standing
  // there and step the pointer.
  //
  // ACCEPTANCES, NOT REQUESTS -- the sensor's lesson above. fl_v is held
  // through a stall with its data unmoving; a row counted on fl_v alone
  // would run ahead by however long the write FIFO was full.
  //
  // The rows are counted here because nothing else in this module knows
  // one: the cursors are band-local and the address is a product. A row
  // ends on its second gutter word (column ZW+1), which the flush sends
  // like any other.
  //
  // COUNTED IN BITS: 8 x 18 in, 8 x 25 out, a 9-bit row, a 4-bit
  // pointer. Both tables want one write port and one asynchronous read,
  // which an MLAB is.
  //
  // no_rw_check, AND THE FIRST FIT IS WHY. Without it Quartus would not
  // make a memory of a table read the clock it is asked: it built both
  // of these from flip-flops, 328 of them and their muxes, and the fit
  // came back ten LABs over the device (1,858 of 1,848; CI run
  // 46182778780). Neither table is ever read while it is written -- the
  // list loads in the request sweep and is read in the paint; the
  // answers are written in the paint and read after it.
  (* ramstyle = "MLAB, no_rw_check" *) reg [17:0] gzin  [0:7];
  (* ramstyle = "MLAB, no_rw_check" *) reg [24:0] gzans [0:7];
  reg  [8:0]  grow;
  reg  [3:0]  gptr;
  wire        gacc = fl_v && !stall;
  wire [17:0] gcur = gzin[gptr[2:0]];
  wire        ghit = gacc && (gptr != gz_n) && (gcur == {grow, wcol});
  always @(posedge clk) begin
    if (gz_we) gzin[gz_wa] <= gz_wd;
    if (!rst_n || (start && first_band)) begin
      grow <= 9'd0; gptr <= 4'd0;
    end else begin
      if (gacc && wcol == ZW[8:0] + 9'd1) grow <= grow + 9'd1;
      if (ghit) gptr <= gptr + 4'd1;
    end
    if (rst_n && ghit) gzans[gptr[2:0]] <= {iq[8:0], gut ? ZFAR[15:0] : zq};
  end
  assign gz_q = gzans[gz_ra];

  // ---- WHERE ON THE GLASS (spec.PERC_BASE) -----------------------------
  // THE SENSOR, AGAIN, WITH A WIDER WORD. The tally above reads an
  // owner's count, adds one and writes it back, a pixel a clock, and
  // carries the one write a read can miss. This does the same at the
  // same addresses on the same clocks -- a second memory beside the
  // first, sharing its address and its hazard -- and where the tally
  // adds one, this takes four minima and maxima and adds the window's
  // verdict. The pixel's place is the gaze's: wcol, and the row it
  // counts.
  //
  // COUNTED IN BITS: 8 + 8 + 8 + 8 + 17 = 49 an object, 512 deep, three
  // blocks. The zeroing walk writes an EMPTY box -- min 255, max 0 -- so
  // the first pixel needs no special case and an object the glass never
  // showed reads back as the law's PERC_UNSEEN without being told to.
  (* ramstyle = "M10K" *) reg [48:0] pmem [0:511];
  localparam [48:0] P_EMPTY = {17'd0, 8'd0, 8'd255, 8'd0, 8'd255};
  wire [7:0]  phx = wcol[8:1], phy = grow[8:1];
  wire        pin = (phx >= fov_win[7:0])   && (phx < fov_win[15:8])
                 && (phy >= fov_win[23:16]) && (phy < fov_win[31:24]);
  reg  [48:0] pq;                   // what came back, one clock later
  reg  [7:0]  bhx, bhy;  reg bpin;  // ...and the pixel it is for
  reg  [48:0] pp_val;               // the write still in flight
  wire [48:0] pb_cur = (p_hit && (p_sel == b_sel)) ? pp_val : pq;
  wire [7:0]  c_mnx = pb_cur[7:0],   c_mxx = pb_cur[15:8];
  wire [7:0]  c_mny = pb_cur[23:16], c_mxy = pb_cur[31:24];
  wire [16:0] c_fov = pb_cur[48:32];
  // THE ROWS NEED NO COMPARATOR. The flush walks the frame in SCREEN
  // order and `grow` only ever counts up between the first band's clear
  // and the frame's end, so for any owner the FIRST row written is its
  // topmost and the LAST is its bottommost: the top keeps the first value
  // it is given (an empty box's 255 is the only "not yet" -- a row in twos
  // is at most 143), the bottom simply takes every new one. Same words,
  // two 8-bit compare-and-muxes fewer. (Found by experiments/discovery's
  // search: first(hy) and last(hy) answer the law's top and bottom.)
  wire [48:0] pb_val = {c_fov + {16'd0, bpin},
                        bhy,
                        (c_mny == 8'd255) ? bhy : c_mny,
                        (bhx > c_mxx) ? bhx : c_mxx,
                        (bhx < c_mnx) ? bhx : c_mnx};
  always @(posedge clk) begin
    pq     <= pmem[a_sel];
    bhx    <= phx;  bhy <= phy;  bpin <= pin;
    pp_val <= pb_val;
    if (rst_n && vwe) pmem[vwa] <= vzero ? P_EMPTY : pb_val;
  end
  assign per_q = pq;

  assign fb_we    = fl_v;
  assign fb_waddr = fl_a;
  // THE OUTLINE. A pixel is an edge when its owner differs from the
  // owner to its left or above -- nothing else. Two outlined objects
  // meeting is an edge; an outlined object against the room is an edge;
  // the room against itself is not, because 0 equals 0.
  // THE OWNERS MUST DIFFER **AND** ONE MUST HAVE ASKED (bit 7).
  wire edge_l   = (wcol != 9'd0) && (iq[8:0] != iq_l[8:0]) && (iq[9] || iq_l[9]);
  wire edge_hit = edge_l
               || (!wrow0        && (iq[8:0] != iq_u[8:0])
                                  && (iq[9] || iq_u[9]));
  // WHOSE COLOUR (spec.EDGE_PAL): this pixel's, if its owner asked for a
  // line; else the left neighbour's, if the edge is against it and it
  // asked; else the one above's.
  wire [1:0]  edge_sel = iq[9] ? iq[11:10]
                       : (edge_l && iq_l[9]) ? iq_l[11:10] : iq_u[11:10];
  wire [14:0] edge_col = (edge_sel == 2'd0) ? edge_rgb
                       : (edge_sel == 2'd1) ? edge_pal[14:0]
                       : (edge_sel == 2'd2) ? edge_pal[29:15] : edge_pal[44:30];
  // THE MATERIAL (spec.MAT_SRC): a pixel whose owner named one leaves the band through that material's
  // curve -- each channel's level looked up on its own -- unless the outline takes the pixel.
  // THREE SMALL MEMORIES, ONE A CHANNEL, 32 LEVELS DEEP AND ALL THREE MATERIALS WIDE: a level's fifteen
  // bits are one word of a logic memory (32 x 20), so the table is three of them and the material is a
  // choice among what came back. (It was written 128 deep and five wide, a material in the address: four
  // logic memories a channel, twelve in all, 120 of the device's logic -- and build 119 was refused at
  // placement on all three seeds, 18,810 of 18,480.) Read where they stand: the flush is a clock from
  // anything urgent (the plane's own note).
  (* ramstyle = "MLAB, no_rw_check" *) reg [14:0] mat_r [0:31];
  (* ramstyle = "MLAB, no_rw_check" *) reg [14:0] mat_g [0:31];
  (* ramstyle = "MLAB, no_rw_check" *) reg [14:0] mat_b [0:31];
  always @(posedge clk) if (mat_we) begin
    mat_r[mat_a] <= {mat_d[44:40], mat_d[29:25], mat_d[14:10]};
    mat_g[mat_a] <= {mat_d[39:35], mat_d[24:20], mat_d[9:5]};
    mat_b[mat_a] <= {mat_d[34:30], mat_d[19:15], mat_d[4:0]};
  end
  wire [1:0]  mat_s  = mat_on ? iq[13:12] : 2'd0;
  // KEPT, a wire of its own: read straight from cq, synthesis took cq for these memories' address register
  // and left the band's colour memory (cmem) without its read register -- "uninferred due to asynchronous
  // read logic", 10,304 x 15 as registers, and no fit at all (CI run 48864173832).
  (* keep *) wire [14:0] mat_in = cq;
  wire [14:0] mat_qr = mat_r[mat_in[14:10]], mat_qg = mat_g[mat_in[9:5]], mat_qb = mat_b[mat_in[4:0]];
  wire [4:0]  mat_cr = (mat_s == 2'd0) ? cq[14:10] : (mat_s == 2'd1) ? mat_qr[4:0]
                     : (mat_s == 2'd2) ? mat_qr[9:5] : mat_qr[14:10];
  wire [4:0]  mat_cg = (mat_s == 2'd0) ? cq[9:5]   : (mat_s == 2'd1) ? mat_qg[4:0]
                     : (mat_s == 2'd2) ? mat_qg[9:5] : mat_qg[14:10];
  wire [4:0]  mat_cb = (mat_s == 2'd0) ? cq[4:0]   : (mat_s == 2'd1) ? mat_qb[4:0]
                     : (mat_s == 2'd2) ? mat_qb[9:5] : mat_qb[14:10];
  assign fb_wdata = edge_hit ? edge_col : {mat_cr, mat_cg, mat_cb};
  assign zw_we    = s2_pass && !stall;
  assign zw_addr  = s1_a;
  assign zw_data  = s1_z;
  assign zw_clr   = s1_clr || s1_pmp;   // a plate's pixel is nobody's too
  assign zw_sh    = s1_sh;
  assign zw_tri   = s1_t;

  always @(posedge clk) begin
    if (!rst_n) st <= S_IDLE;
    else case (st)
      S_IDLE: if (start) begin
        clr <= 0; bclr <= 0; ccol <= 0; st <= S_CLR; fl_arm <= !first_band;
      end
      S_CLR: if (!stall && cadv) begin  // rows are ZW+2 words: the double
        clr <= clr + 1'b1;              // gutter soaks BOTH trailing commits
        if (ccol < ZW[8:0]) bclr <= bclr + 1'b1;
        ccol <= (ccol == ZW[8:0] + 9'd1) ? 9'd0 : ccol + 9'd1;
        if (clr == (ZW + 2) * TH - 1) begin
          st <= pump_on ? S_PUMP : S_WAIT;             // one band's worth
          pv_base <= tile_base;      // captured HERE, not in S_WAIT
        end
      end
      // PLATES (spec.PLATE_BASE): the cursor is zeta_top's for a while. A
      // row is announced, then its words come; each taken moves the cursor
      // a pixel right. (pump_row and a word never share a clock.)
      S_PUMP: begin
        if (pump_row) begin px <= pump_x; py <= pump_y; end
        else if (pump_take) px <= px + 1'b1;
        if (pump_end) st <= S_WAIT;
      end
      S_FLUSH: if (!stall) begin       // the band goes out, a word a clock
        fl <= fl + 1'b1;
        if (fcol < ZW[8:0]) bfl <= bfl + 1'b1;
        fcol <= (fcol == ZW[8:0] + 9'd1) ? 9'd0 : fcol + 9'd1;
        if (fl == (ZW + 2) * TH - 1) st <= S_WAIT;
      end
      S_WAIT: begin                   // producing nothing: never freezes
        if (start) begin
          clr <= 0; bclr <= 0; ccol <= 0; st <= S_CLR; fl_arm <= !first_band;
        end
        else if (flush_go) begin fl <= 0; bfl <= 0; fcol <= 9'd0; st <= S_FLUSH; end
        else if (tri_go) begin
          v[0] <= tx0; v[1] <= ty0; v[2] <= tx1;
          v[3] <= ty1; v[4] <= tx2; v[5] <= ty2;
          c0 <= tc0;
          fcx[0] <= tcxr; fcy[0] <= tcyr;
          fcx[1] <= tcxg; fcy[1] <= tcyg;
          fcx[2] <= tcxb; fcy[2] <= tcyb;
          fz0 <= tz0; fzx <= tzx; fzy <= tzy;
          zarm <= 1'b1;                      // see THE HOLD FIX
          boxing <= 4'd11;
          st <= S_WALK;
        end
      end
      default: if (!stall) begin      // S_WALK
        if (boxing == 4'd11) begin    // the extents of the just-latched
          boxing <= 4'd10;            // vertices, and nothing else
          bmnx <= mnx; bmxx <= mxx; bmny <= mny; bmxy <= mxy;
        end else if (boxing == 4'd10) begin   // the box, from the extents
          boxing <= 4'd9;
          px <= lox[8:0]; py <= loy[8:0]; lx <= lox[8:0]; tph <= 4'd0;
          bxl <= lox[8:0]; wph <= W_START;
          lod_dirty <= 1'b1;          // a new triangle owes a level
          am <= AM_FIRST; afirst <= 1'b1;
          hx <= hix[8:0]; hy <= hiy[8:0];
          if (box_empty) st <= S_WAIT;
        end else if (boxing >= 4'd3) begin   // the edge seed, one product a
          boxing <= (boxing == 4'd3) ? 4'd2 : boxing - 4'd1;
          emA_r <= emA; emB_r <= emB;        // the NEXT beat's operands
          case (boxing)                      // phase through one multiplier
            4'd8: emac  <= emP;                        // d01x*f0y
            4'd7: emac2 <= emP;                        // d01y*f0x
            4'd6: begin eseed[0] <= emac - emac2; emac <= emP; end
            4'd5: emac2 <= emP;
            4'd4: begin eseed[1] <= emac - emac2; emac <= emP; end
            4'd3: emac2 <= emP;
            default: ;                                 // boxing == 9: operands only
          endcase
        end else if (boxing == 4'd2) begin   // plane products (depth and
          eseed[2] <= emac - emac2;          // (...and the third seed's sum)
          boxing <= 4'd1;                    // colors), off the registered
          zpx0 <= zdx * fzx;                 // cursor
          zpy0 <= zdy * fzy_m;               // fzy, unpackable (HOLD FIX)
          for (i = 0; i < 3; i = i + 1) begin
            cpx0[i] <= zdx * fcx[i];
            cpy0[i] <= zdy * fcy[i];
          end
        end else if (boxing == 4'd1) begin   // values at the start corner
          boxing <= 4'd0;
          zarm <= 1'b0;                      // products taken (HOLD FIX)
          for (i = 0; i < 3; i = i + 1) begin
            eacc[i] <= eseed[i]; erow[i] <= eseed[i];
          end
          ori_p <= (eseed[0] + eseed[1] + eseed[2]) > 0;   // the area's sign
          ori_n <= (eseed[0] + eseed[1] + eseed[2]) < 0;
          zacc <= {fz0, 8'd0} + {{2{zpx0[43]}}, zpx0}
                              + {{2{zpy0[43]}}, zpy0};
          zrow <= {fz0, 8'd0} + {{2{zpx0[43]}}, zpx0}
                              + {{2{zpy0[43]}}, zpy0};
          for (i = 0; i < 3; i = i + 1) begin
            // base + HALF: the sampler rounds to nearest instead of
            // flooring -- sub-quantum phase noise stops scintillating
            // one-texel features (the brick-line jitter, boot 66)
            cacc[i] <= {21'd0, c0[50 - 17*i -: 17], 1'b1, 7'd0}
                       + {{2{cpx0[i][43]}}, cpx0[i]}
                       + {{2{cpy0[i][43]}}, cpy0[i]};
            crow[i] <= {21'd0, c0[50 - 17*i -: 17], 1'b1, 7'd0}
                       + {{2{cpx0[i][43]}}, cpx0[i]}
                       + {{2{cpy0[i][43]}}, cpy0[i]};
          end
        end else if (!tdone && tanch && am == AM_FWD) begin
          // the planes go sixteen pixels on, for the anchor ahead; the
          // anchor that was ahead is now the one behind
          for (i = 0; i < 3; i = i + 1)
            cacc[i] <= cplus[i];
          if (!afirst) begin a0u <= a1u; a0v <= a1v; end
          am <= AM_LAD; tph <= 4'd0;
        end else if (!tdone && tanch && am == AM_BACK) begin
          // ...and back. The line from the anchor behind to the one ahead.
          for (i = 0; i < 3; i = i + 1)
            cacc[i] <= cminus[i];
          adu <= {a1u[19], a1u} - {a0u[19], a0u};
          adv <= {a1v[19], a1v} - {a0v[19], a0v};
          accu <= {{2{a0u[19]}}, a0u, 4'd0};
          accv <= {{2{a0v[19]}}, a0v, 4'd0};
          aj <= 4'd0; afirst <= 1'b0;
          am <= AM_RUN; tph <= 4'd0;
        end else if (!tdone) begin    // the crown's ladder, one small
          tph <= tph + 1'b1;          // operation per beat
          case (tph)
            4'd0: begin wcl <= wc_c; emsb <= e_c; nn <= n_c;
                        tbase_px <= tpage_base;
                        rr0 <= rom_c; cov_r <= covered; end
            4'd1: begin tt <= 30'h2000_0000 - r0n;   // 2^29 - r0*n
                        hid_r <= (zsmp > zq); end    // ...and is it hidden?
            4'd2: rr1 <= r0t >> 22;                  // one Newton step
            4'd3: begin praw_u <= pmul_u;            // u AND v, one beat
                        praw_v <= pmul_v; end
            // BEAT 4 IS THE FORK NOW, and it was beat 6. Beats 7..11 are
            // the four gradient maxima and the level they pick -- five
            // of the thirteen, spent per pixel. In span mode the row's
            // first covered pixel pays them and the rest of the span
            // jumps straight to the commit.
            4'd4: if (tanch && am == AM_LAD) begin   // the anchor ahead
              a1u <= au_c; a1v <= av_c;
              am <= AM_BACK; tph <= 4'd0;
            end else begin
              ucfp0 <= uclip20(au_c);                // ...both shifted
              ucfp1 <= uclip20(av_c);                //    home together
              a0u <= au_c; a0v <= av_c;              // (the row's first)
              tph <= tjoin ? 4'd5 :
                     (tspan && !lod_dirty) ? 4'd12 : 4'd7;
            end
            // BEAT 5, FOR A JOINED PAGE ONLY (spec.OBJ_JOIN): the
            // coordinates are home, and their high bits name the slot
            4'd5: begin
              tbase_px <= tbase(jpage);
              tph <= (tspan && !lod_dirty) ? 4'd12 : 4'd7;
            end
            4'd7, 4'd8, 4'd9, 4'd10: gm <= gmax_n;   // the four gradients
            default: begin plod <= lod_c; lod_dirty <= 1'b0;
              // (anchors: the first pixel has its level; now the anchor ahead)
              if (tanch) begin am <= AM_FWD; tph <= 4'd0; end
            end
                                        // 11: the level, gm now complete
                                        // (12 is the commit beat itself)
          endcase
        end else if ((commit && px == hx) ||
                     (!covered && (wph == W_DRAW || missed ||
                       ((wph == W_SEEKR || (wph == W_START && dir_r)) && px == hx) ||
                       ((wph == W_SEEKLU || (wph == W_START && dir_l)) && px == bxl) ||
                       (wph == W_START && !dir_r && !dir_l)))) begin
          // THE ROW ENDS: its last pixel drew; its coverage ran out (the
          // early exit); a seek reached the box's edge finding nothing; or
          // its failing edges say it holds nothing. The next row starts at
          // the anchor, one row down.
          px <= rbx; tph <= 4'd0; wph <= W_START;
          am <= AM_FIRST; afirst <= 1'b1;
          if (use_cur) lx <= px;
          lod_dirty <= 1'b1;          // ...and so does every new row
          zrow <= rbz + {{16{fzy[25]}}, fzy, 4'd0};
          zacc <= rbz + {{16{fzy[25]}}, fzy, 4'd0};
          erow[0] <= rb0 + edy0;  eacc[0] <= rb0 + edy0;
          erow[1] <= rb1 + edy1;  eacc[1] <= rb1 + edy1;
          erow[2] <= rb2 + edy2;  eacc[2] <= rb2 + edy2;
          for (i = 0; i < 3; i = i + 1) begin
            crow[i] <= (use_cur ? cacc[i] : crow[i]) + {{16{fcy[i][25]}}, fcy[i], 4'd0};
            cacc[i] <= (use_cur ? cacc[i] : crow[i]) + {{16{fcy[i][25]}}, fcy[i], 4'd0};
          end
          if (py == hy) st <= S_WAIT;
          else py <= py + 1'b1;
        end else if (go_left) begin
          // one step back, drawing nothing: SEEKL over the interval to its
          // left end, or SEEKLU over the uncovered gap to its right end
          px <= px - 1'b1; tph <= 4'd0; wph <= covered ? W_SEEKL : W_SEEKLU;
          zacc <= zacc - {{16{fzx[25]}}, fzx, 4'd0};
          eacc[0] <= eacc[0] + edx0;
          eacc[1] <= eacc[1] + edx1;
          eacc[2] <= eacc[2] + edx2;
          for (i = 0; i < 3; i = i + 1)
            cacc[i] <= cminus[i];
        end else begin                 // one step right (SEEKR, or DRAW)
          if (use_cur) begin           // this row's first pixel: the anchor
            lx <= px;
            erow[0] <= eacc[0]; erow[1] <= eacc[1]; erow[2] <= eacc[2];
            zrow <= zacc;
            for (i = 0; i < 3; i = i + 1) crow[i] <= cacc[i];
          end
          wph <= commit ? W_DRAW : W_SEEKR;
          px <= px + 1'b1; tph <= 4'd0;
          if (tanch && ttex && commit && am == AM_RUN) begin
            // a pixel under anchors: the next one's coordinate is an add
            accu <= accu_n; accv <= accv_n;
            ucfp0 <= sclip(accu_n); ucfp1 <= sclip(accv_n);
            aj <= aj + 4'd1;
            if (aj == 4'd15) am <= AM_FWD;   // ...or it is the next anchor
          end
          zacc <= zacc + {{16{fzx[25]}}, fzx, 4'd0};
          eacc[0] <= eacc[0] - edx0;
          eacc[1] <= eacc[1] - edx1;
          eacc[2] <= eacc[2] - edx2;
          for (i = 0; i < 3; i = i + 1)
            cacc[i] <= cplus[i];
        end
      end
    endcase
  end

endmodule
`default_nettype wire
