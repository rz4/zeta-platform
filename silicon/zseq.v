`define ZETA_VIRTUAL
// LAW57's four pieces, each of which a pricing fit can leave out (LAW57_NOTAB, _NOREC, _NOBODY, _NOCOUNT)
`ifdef LAW57
`ifndef LAW57_NOTAB
`define LAW57_TAB
`endif
`ifndef LAW57_NOREC
`define LAW57_REC
`endif
`endif
// zseq.v -- the frame sequencer: walks the display list, then transforms
// and projects every object in the object list, feeding the rasterizer one
// screen triangle at a time. This is the silicon half of spec.py's GEOM
// contract; zeta/gpu.py's _geom() is the behavior it is held bit-equal to.
//
//   per vertex: yaw-rotate (Q14 quarter-wave ROM, folded exactly as the
//   spec builds SIN_Q14), translate by (obj - cam), camera-rotate, near
//   reject, and a truncate-toward-zero projection divide. The GUARD
//   reject bounds every quotient to 13 bits, so each divide is one
//   precheck plus a 13-step loop -- ~45 cycles per vertex, overlapped
//   with the rasterizer's frame clear.
//
//   per face: three vertex-cache lookups, index/validity checks, optional
//   backface cull on the screen-area sign, then a rdy/go handshake into
//   the rasterizer. Painter's order throughout: DL triangles first, then
//   objects in list order, faces in mesh order.
`default_nettype none

module zseq (
    output wire page_we, page_map,
    output wire [10:0] page_wa, page_ra,
    input wire [31:0] page_q,
    input wire vg_allow, vg_turn, vg_ack,
    input wire [31:0] vg_data,
    output wire vg_req,
    output wire [23:0] vg_addr,
    output wire [12:0] vg_len,
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,       // pulse: sequence one band
    input  wire [8:0]  tile_y0,     // first screen row this band owns
    input  wire        first_pass,  // band 0: MEASURE each object's span.
                                    // Later bands READ it and skip whole
                                    // objects that cannot touch them.
    input  wire [15:0] lod_flat,    // depth past which Gouraud goes flat
                                    // (0 = never). The far half of the
                                    // fog's bargain: interpolating colour
                                    // across a face about to be fogged
                                    // into one is the EXPENSIVE work --
                                    // four divider passes against one.
    output wire        m_skp,       // METER: a face the bin skipped
    output wire        m_act,       // METER: sequencing (not idle)
    output wire        m_blk,       // METER: ...and BLOCKED, holding a
                                    // triangle the rasterizer will not
                                    // take. m_act high with m_blk low is
                                    // the sequencer being the bottleneck;
                                    // both high is the rasterizer being it
    output reg         done,        // pulse
    // DMEM external read port (registered: data 2 states after address)
    output reg  [13:0] rd_addr,
    input  wire [31:0] base_data,
    // spec.OBJ_CART (frontier 20): with rd_cart up, rd_addr is a word of
    // object rd_obj's mesh AS THE STORE HOLDS IT -- [nv, nf, 3 a vertex,
    // 2 a face], a DMEM mesh's own layout -- and zmesh answers on rd_data
    // in the same two states. cm_ok: the loader admitted this object.
    output reg         rd_cart,
    output wire [8:0]  rd_obj,
    // THE LONG LIST (spec.OLX_PTR): where the object list is this frame,
    // and whether it is the long one. Judged once by zeta_top, on the
    // pointer alone.
    input  wire [13:0] ol_base,
    input  wire        ol_long,
    // THE ORTHOGRAPHIC CAMERA (spec.CAM_ORTHO): the one depth every vertex
    // is projected at, and whether there is one. Judged by zeta_top.
    input  wire [30:0] ortho_z,
    input  wire        ortho,
    // THE VIEW (spec.VIEW_TAG): the picture at 1/2^view_s about the pixel
    // (view_cx, view_cy), and whether there is one. Judged by zeta_top
    // from the same word; view_s is zero when there is none. The DIVISOR
    // of the x and y divides is shifted (the same quotient as a shorter
    // focal length); the crown's w divide keeps the vertex's own depth.
    input  wire        view_on,
    input  wire [1:0]  view_s,
    input  wire [9:0]  view_cx,
    input  wire [9:0]  view_cy,
    // THE LIGHT TABLE (spec.LIGHT_TAB): where it is, and whether there is
    // one. Judged by zeta_top.
    input  wire [13:0] lt_base,
    input  wire        lt_on,
    input  wire        cm_ok,
    // ...and DMEM's own word, unmuxed, for the one long path a read feeds:
    // the lit normal's three multiplies. A cart mesh is never lit, so that
    // path need not wait for the store's answer (the first fit that placed
    // failed there: zmesh's RAM -> nlev, a nanosecond over).
    input  wire [31:0] base_dmem,
    // triangle handshake to the rasterizer
    input  wire        tri_rdy,
    output reg         tri_go,
    output reg         seq_item,
    // THE WALK'S PLACES, NOT THE DRAWN ONES. A pick id is a face's
    // position in the walk "drawn or not" (gpu.py), and the law walks
    // every object because the law has no bands. When the object bin
    // skips a whole object on a later band, its faces still occupy their
    // places -- so the count is bumped by nf instead of pulsed nf times.
    output reg         seq_skip,
    output reg  [10:0] seq_skip_n,
    output reg         t_tex,       // the emitted item samples the page
    output reg  [14:0] t_tint,      // ...and modulates it by THIS, the
    output reg         t_tinton,    // face's own colour word, if OBJ_TINT
    output reg  [13:0] t_oid,        // {colour (spec.EDGE_PAL), edged, index+1}: which object owns
                                     // pixels this triangle commits, or
                                     // 0 for "nobody asked for an outline"
    output reg         t_otint,      // ...or by the OBJECT's, if OBJ_OTINT,
                                     // which lights untextured faces too
    input  wire signed [13:0] l_x, l_y, l_z,  // spec.OBJ_LIT: the light,
    input  wire [5:0]  l_amb,       // pre-scaled by the diffuse gain
    output reg  [4:0]  t_page,      // which texture page this samples
    output reg         t_add,       // BLEND_ADD: bits 30:29 of the same
                                    // word pick the mode
    output reg  [4:0]  t_alpha,     // OBJ_BLEND: the face's sixteenths,
    output reg         t_blend,     // from bits 28:24 of its colour word
    output reg         t_span,      // OBJ_LODSPAN: one mip level a row
    output reg         t_wrap,      // OBJ_WRAP: u, v repeat (or join)
    output reg         t_join,      // OBJ_JOIN: their high bits pick a slot
                                    // a countable item begins: one pulse
                                    // per DL entry and per GEOM face
                                    // EXAMINED, drawn or not -- the pick
                                    // register's stable id stream
    output reg signed [35:0] tx0, ty0, tx1, ty1, tx2, ty2,
    output reg  [50:0] tc0,         // the three channel bases at vertex
                                    // A: {12'd0,r5}x3 for color faces,
                                    // {u5*w', v5*w', w'} for textured
                                    // (the crown's affine-legal trio)
    output reg signed [25:0] tcxr, tcyr,  // per-channel color gradients,
    output reg signed [25:0] tcxg, tcyg,  // CFP fixed point (all 0 for
    output reg signed [25:0] tcxb, tcyb,  // flat faces and DL triangles)
    output reg  [15:0] tz0,         // depth at vertex A (0 for DL)
    output reg signed [25:0] tzx,   // depth gradients, ZFP fixed point
    output reg signed [25:0] tzy,   // (0 for DL)
    // THE LEASE (ISA 6, build 127): the VM's ldg/stg, while the VM runs and this sequencer is idle
    input  wire        lg_req,      // a pulse
    input  wire        lg_wr,
    input  wire [11:0] lg_a,
    input  wire [31:0] lg_wd,
    output reg         lg_ack,
    output reg  [31:0] lg_rd
);
  wire [31:0] rd_data, rd_dmem;
  `include "params.vh"
  wire opt4 = 1'b0;
  wire opt5 = 1'b1;
  wire opt6 = 1'b1;
  wire opt7 = 1'b0;
  wire opt8 = 1'b1;
  wire opt9 = 1'b0;
  wire opt10 = 1'b0;


  // ---- the quarter-wave sine ROM, folded per the spec ---------------------
  reg signed [15:0] sq [0:256];
  `include "sinq_init.vh"
  reg  [9:0]  areg;
  wire [1:0]  quad = areg[9:8];
  wire [8:0]  aeff = quad[0] ? (9'd256 - {1'b0, areg[7:0]})
                             : {1'b0, areg[7:0]};
  wire signed [15:0] araw = sq[aeff];
  wire signed [15:0] aval = quad[1] ? -araw : araw;

  // ---- the vertex cache: {w[16:0], valid, sx[15:0], sy[15:0], z[15:0]} ----
  // (the crown appends the projection reciprocal ABOVE the old word, so
  // every existing field extraction survives verbatim)
  // ---- THE TRANSFORMED-VERTEX BUFFER (roadmap 15, step 1.5 part two) ----
  // This was a 256-entry cache indexed by vertex index WITHIN the current
  // mesh, so it was invalidated per object -- fine when the frame walked
  // the object list once, useless once it walks it once per band. Every
  // band re-ran the projection, whose divide loop is ~34 cycles a vertex,
  // and that is where the +29%/+45% the object bin could not touch was.
  //
  // Now it is indexed GLOBALLY: object o's vertices live at obase_v[o]+i,
  // so band 0 transforms and later bands read what band 0 left. No copy
  // and no second memory -- the face path reads exactly as before, only
  // the address changed.
  //
  // 2,304 entries x 66 bits = 14.9 M10K, paid for by the 72 the shrink
  // freed. Slots 0..2047 are the per-frame cache (fabric's worst frame
  // needs 1,833); 2048..2303 are SCRATCH for an object that does not fit,
  // which then behaves exactly as it did before -- re-transformed every
  // band, correct but slow. Overflow degrades, it does not break.
  //
  // 3,832 NOW, AND THE RAM WAS ALREADY THERE (2026-11-28). The fitter
  // places this memory 4,096 deep whatever is declared (36 blocks: its
  // 72-bit word in slices 512 deep, eight of them a column) and 2,312
  // of those were used. The cache takes the rest: 3,832, then the same
  // 256 of scratch and the clipper's eight, to the last word. A frame
  // of more vertices than 2,048 no longer re-transforms what overflows
  // in every band it touches.
`ifdef F46_VC8K
  // FRONTIER 46: the cache 6,144 deep. A close-up of 6,112 corners left 22 pages out of 3,832 and
  // re-transformed 3,979 corners in the later bands (layer/out/pgtrace). One more address bit, same word.
  // 6,144 DEEP AND NOT 8,192 (first fit, 2026-12-28): 8,192 is 60 blocks of this word and the device ended
  // at 309 of 308. Three slices of 2,048 are 45. Blocks are the limit here, not bits (84 % of the bits).
  localparam VAW = 13;
  localparam VDEPTH = 6144;
  localparam VB_CACHE = 5880, VB_SCRATCH = 5880;
`else
  localparam VAW = 12;
  localparam VDEPTH = 4096;
  localparam VB_CACHE = 3832, VB_SCRATCH = 3832;
`endif
  // ...plus eight slots above the scratch for THE CLIPPER's own vertices
  // (CL_SLOT), so a clipped face and an overflowed object cannot collide
  // 72 AND NOT 66: bits 71:66 are spec.OBJ_LIT's LEVEL for this
  // vertex, PREPENDED so that every existing field keeps its place.
`ifdef Z128_NO_PACK
  (* ramstyle = "M10K" *) reg [71:0] vc [0:VDEPTH-1];
`else
  (* ramstyle = "M10K", max_depth = 2048 *) reg [71:0] vc [0:VDEPTH-1];
`endif
  reg [VAW-1:0] vc_wa, vc_ra;
  reg [71:0] vc_wd, vc_q;
  // VERTEX C, REGISTERED (build 101). At 51.84 MHz the worst path on
  // the die ran from this cache's read port through gx/gy, the area
  // multiply, cull_box and f_reject into the state register at S_FN:
  // 24.1 ns against 22.4. A RAM read feeding a multiply feeding a
  // compare feeding a decision is three things too many for one
  // cycle, so S_FT and S_CLFT now only LATCH the corner here and the
  // decision is made a cycle later from pc, the way pa and pb were
  // always registered. One clock a face; the law is unchanged.
  reg [71:0] pc;
  reg        vc_we;
  reg [VAW-1:0] vb_base;             // where this object's vertices start
  reg        vb_ok;                  // ...and whether they fit the cache
  // ---- ONE RECORD AN OBJECT, IN BLOCK RAM (spec.OLX_PTR) --------------
  // Band 0 learns five things about each object and the later bands read
  // them back: where its vertices went in the cache and whether they fit,
  // the same for its faces' bins, how many places it spends in the walk,
  // and the screen rows it reached. They were five small tables and two
  // 64-bit registers, each read the clock it was asked -- which is cheap
  // at 64 objects and is 22 MLABs and two 512-way muxes at 512.
  //
  // COUNTED IN BITS: 12 + 1 + 12 + 1 + 11 + 18 = 55 an object, 512 deep,
  // three blocks. One word, so ONE write: band 0 holds an object's
  // answers in registers as it finds them and commits the lot when the
  // object ends (S_ONXT).
  //
  // THE READ IS A CLOCK LATE AND NOTHING SEES IT. `o` steps at S_ONXT and
  // the next object's six list words are read before anything asks about
  // it; and a band never reads what it wrote -- band 0 only writes, the
  // rest only read.
  // (56 with F46_VC8K: the base's thirteenth bit rides on top, every other field in its place)
  (* ramstyle = "M10K, no_rw_check" *) reg [42+VAW:0] orec [0:511];
  reg  [42+VAW:0] or_q, or_wd;
  reg         or_we;
  reg  [8:0]  or_wa;
  reg  [10:0] onf_c;                 // this object's, held until it ends
  reg  [25:0] oab_c;
  reg         oab_hi;                // (F46_VC8K: the base's thirteenth bit, held with oab_c)
`ifdef F46_VC8K
  wire [VAW-1:0] q_obase = {or_q[55], or_q[11:0]};
`else
  wire [11:0] q_obase   = or_q[11:0];
`endif
  wire        q_ocached = or_q[12];
  wire [11:0] q_fbase   = or_q[24:13];
  wire        q_fcached = or_q[25];
  wire [10:0] q_onf     = or_q[36:26];
  // 16. Reuse projected slot zero for exact translated instances
  // of the first DMEM mesh. Do not claim another cache allocation.
  reg inst;
  wire [VAW-1:0] vb_at = inst ? {VAW{1'b0}} : (vb_ok ? vb_base : VB_SCRATCH[VAW-1:0]);
  // the mesh's section bases, as WIRES: S_OCHK needs fbase in the same
  // cycle it assigns it, to jump straight to the faces on a later band
  wire [13:0] w_cbase = mb_s[13:0] + 14'd2 + {nv[9:0], 1'b0} + nv[9:0];
  wire [13:0] w_fbase = w_cbase + ((gour || texf) ? nv[9:0] : 10'd0);
  wire        vb_fits = ({1'b0, vb_base} + {{(VAW-10){1'b0}}, nv[10:0]})
                        <= {1'b0, VB_CACHE[VAW-1:0]};

  // ---- THE FACE-LEVEL BIN, REGISTERED ---------------------------------
  // Band 0 records each face's screen rows; later bands skip a face they
  // cannot touch before fetching it. A culled face is stored EMPTY, so
  // those are skipped too.
  //
  // THE READ IS REGISTERED, and that is not a detail. Written with a
  // combinational read this array was "uninferred due to asynchronous
  // read logic" -- 4,096 x 18 bits as 73,728 flip-flops and a 4,096-way
  // mux, on a device with ~32,000 ALMs. Block RAM reads are registered,
  // so the address is set one state early (S_FN, for the NEXT face; the
  // face loop always passes through it) and the answer is waiting at
  // S_FW. Same shape as the vertex cache above, which infers cleanly.
  //
  // Worth 4.4 points of frame time at nine bands (worst cart +10.6% ->
  // +6.2%) for 7.2 M10K. At TWO bands it was worth almost nothing --
  // 4.4 cycles a face -- because each face is examined once more per
  // band, so the bin's value scales with band count while its cost does
  // not.
  //
  // BANDS, NOT ROWS (build 117). An entry was the face's first and last
  // ROW, nine bits each -- and the only thing ever asked of it is "does
  // this face reach this band". A band is TH rows and TH is a power of
  // two, so its first row's low bits are all 0 and its last row's all 1:
  //     hi < tile_y0   is exactly   hi / TH < band
  //     lo > tile_y1   is exactly   lo / TH > band
  // and the entry need hold only the two BAND numbers, four bits each.
  // A face that reaches nothing (rejected, or lo > hi) is written as the
  // one pair no face has: first band all ones, last band 0. Eighteen
  // bits across at 4,096 deep was NINE M10K (two bits a block at that
  // depth; build 116's fit); eight bits is four. The answer to every
  // question the sequencer asks of it is the same.
  localparam FB_MAX = 4096;
`ifdef F46_FBINS
  // FRONTIER 46: STREAMED PAGES GET BINS TOO. 12,288 entries; a page's base and whether it has bins ride
  // in its span entry. Measured on a 10,703-face close-up: 26,924 later-band face visits, 6,027 of them drew.
  // Ordinary objects keep their twelve-bit base in the object record, so they bin only below 4,096.
  localparam FAW = 14;
  localparam FDEPTH = 10240;     // (five blocks of five bits; 12,288 put the device at 309 of 308)
`else
  localparam FAW = 12;
  localparam FDEPTH = FB_MAX;
`endif
  localparam FB_SH  = $clog2(TH);            // rows a band, as a shift
  localparam FB_BW  = 9 - FB_SH;             // bits of a band's number
  // synthesis translate_off
  initial if (TH != (1 << FB_SH)) begin
    $display("zseq: the face bin needs TH a power of two"); $finish;
  end
  // synthesis translate_on
`ifdef F46_FBINS
  // FIVE BITS AN ENTRY AND NOT EIGHT (second fit, 2026-12-28): at eight this was twelve blocks, synthesis
  // ran short and built cram_fb's memories from 40,800 registers. Five bits are 2,048 a block: six blocks.
  // {first band, also the next}; first band 15 = culled, 14 = three bands or more (never skipped).
  localparam FBW = 5;
  function [4:0] fb_enc(input [3:0] lo, input [3:0] hi, input cull);
`ifdef F49_SPAN
    // F49, 2026-12-28. Only bands 1..8 consume a bin. 30 and 31
    // are impossible four-band intervals starting at 7 or 8.
    reg [3:0] start_band, span_delta, index0;
    begin
      start_band = lo == 0 ? 4'd1 : lo;
      span_delta = hi - start_band;
      index0 = start_band - 4'd1;
      if (cull || hi == 0) fb_enc = 5'd31;
      else if (hi > 8 || start_band > hi || span_delta > 3) fb_enc = 5'd30;
      else fb_enc = {span_delta[1:0], index0[2:0]};
    end
`else
    fb_enc = cull ? 5'b11111 : (hi == lo) ? {lo, 1'b0} : (hi == lo + 4'd1) ? {lo, 1'b1} : 5'b11100;
`endif
  endfunction
`else
  localparam FBW = 2*FB_BW;
`endif
  (* ramstyle = "M10K" *) reg [FBW-1:0] fbin [0:FDEPTH-1];
  reg [FAW-1:0] fb_ra, fb_wa;
  reg [FBW-1:0] fb_q, fb_wd;
  wire [FB_BW-1:0] fb_band = tile_y0[8:FB_SH];
  reg        fb_we;
  reg [FAW-1:0] fb_base;
  reg        fb_ok;
  reg        sfb_ok;                 // (F46_FBINS: the streamed page's, sampled with its span)
  // HOW MANY PLACES THIS OBJECT SPENDS IN THE WALK, remembered by band 0.
  // A later band that skips the object whole still owes them: the pick id
  // is a face's position in the walk "drawn or not", and the law walks
  // every object because the law has no bands. Recorded here because the
  // skip happens at S_OT1, BEFORE the mesh header is read -- rd_data
  // there is an object-list word, not nf, which is the mistake this
  // array exists to make impossible.
  always @(posedge clk) begin
    if (fb_we) fbin[fb_wa] <= fb_wd;
    fb_q <= fbin[fb_ra];
  end
`ifdef F46_FBINS
`ifdef F49_SPAN
  wire [3:0] f49_distance = fb_band - {1'b0, fb_q[2:0]} - 4'd1;
  wire        fb_skip = !first_pass && fb_ok && fb_band >= 1 && fb_band <= 8
                     && (fb_q == 5'd31 || (fb_q != 5'd30 &&
                         f49_distance > {2'b00, fb_q[4:3]}));
`else
  wire        fb_skip = !first_pass && fb_ok
                     && ((fb_q[4:1] == 4'd15)
                      || (fb_q[4:1] != 4'd14 && ((fb_band < fb_q[4:1])
                                              || ({1'b0, fb_band} > {1'b0, fb_q[4:1]} + {4'd0, fb_q[0]}))));
`endif
`else
  wire        fb_skip     = !first_pass && fb_ok
                     && ((fb_q[2*FB_BW-1:FB_BW] > fb_q[FB_BW-1:0])   // culled
                      || (fb_q[FB_BW-1:0] < fb_band)              // above the band
                      || (fb_q[2*FB_BW-1:FB_BW] > fb_band));      // below it
`endif
  // STRICTLY LESS, AND A FRAME OF EXACTLY 4,096 FACES IS WHY (2026-11-28).
  // This read "<= FB_MAX" and the cursor is twelve bits: an object that
  // brought the running total to 4,096 exactly was admitted, the cursor
  // stepped to 4,096 and became 0, and every object after it "fitted"
  // from the bottom again, writing its rows over the first objects'.
  // Later bands then skipped faces by another object's rows. The law has
  // no bin, so it drew them: 22,596 pixels on a crowd of 280 cubes and
  // 229 tetrahedra (3,360 + 4 x 184 = 4,096). It needs the total to land
  // on the number, which sixty-four objects seldom did and five hundred
  // small ones do. The last slot is given up: the cursor never reaches
  // the top.
`ifdef F46_FBINS
  wire        fb_fits = ({1'b0, fb_base} + {4'd0, nf[10:0]}) < 15'd4096;
`else
  wire        fb_fits = ({1'b0, fb_base} + {2'd0, nf[10:0]})
                        < {1'b0, FB_MAX[12:0]};
`endif
  // the face's own verdict, named so the bin and the branch cannot drift
  wire no_sample;
  wire        f_reject = no_sample || !idx_ok || !pa[48] || !pb[48] || !pc[48]
                      || cull_box || (oflags[0] && (area[36] || area == 0));
  always @(posedge clk) begin
    if (vc_we) vc[vc_wa] <= vc_wd;
    vc_q <= vc[vc_ra];
  end

  // ---- THE LEASE'S VALID MAP (spec.LEASE_WORDS) ------------------------------------------------------------------
  // The law: a lease word not written in THIS frame reads 0. The cache holds the last frame's vertices when the VM
  // starts, so each word has a bit here, set by stg and all cleared as band 0 begins -- 128 words, 128 clocks, in a
  // phase when the lease cannot be asked for. (Not a frame stamp in vc's spare bits: the geometry writes those
  // bits with vertex data, which could equal a stamp.) Cleared at reset too, before any VM runs.
  // A read: the request clock presents the address (vc_ra above, lv here); the next, vc_q lands and the bit is
  // picked; the next, the word or 0 is registered with the ack. A write: vc is written and the bit set a clock on.
  (* ramstyle = "M10K" *) reg [31:0] lv [0:127];
  reg [31:0] lvq;
  reg [7:0]  lv_n;                  // clear: words left
  reg [6:0]  lv_ci;
  reg        lq_v, lq_wr, l1_v, l1_hit;
  reg [11:0] lq_a;
  // ONE write port, or the fitter cannot make lv a block (two write sites built it from 4,096 registers and
  // their muxes: +8,500 ALMs). The clear runs as band 0 begins, when the VM -- the lease's only asker -- is
  // halted, so the two never meet; the clear still has the port first.
  wire       lv_clr = (lv_n != 8'd0);
  wire       lv_we  = lv_clr || (lq_v && lq_wr);
  wire [6:0] lv_wa  = lv_clr ? lv_ci : lq_a[11:5];
  wire [31:0] lv_wd = lv_clr ? 32'd0 : (lvq | (32'd1 << lq_a[4:0]));
  always @(posedge clk) begin
    if (lv_we) lv[lv_wa] <= lv_wd;
    lvq <= lv[lg_a[11:5]];
  end
  always @(posedge clk) begin
    lg_ack <= 1'b0;
    lq_v <= 1'b0; l1_v <= 1'b0;
    if (!rst_n || (start && first_pass)) begin lv_n <= 8'd128; lv_ci <= 7'd0; end
    else if (lv_clr) begin lv_ci <= lv_ci + 1'b1; lv_n <= lv_n - 1'b1; end
    if (rst_n && lg_req && st == S_IDLE && !start) begin
      lq_v <= 1'b1; lq_wr <= lg_wr; lq_a <= lg_a;
    end
    if (lq_v) begin
      if (lq_wr) lg_ack <= 1'b1;
      else begin l1_v <= 1'b1; l1_hit <= lvq[lq_a[4:0]]; end
    end
    if (l1_v) begin lg_rd <= l1_hit ? vc_q[31:0] : 32'd0; lg_ack <= 1'b1; end
  end

  // ---- per-frame / per-object state ---------------------------------------
  reg [8:0]  n_dl, t;
  reg [2:0]  wi, ci;
  reg [13:0] dl_a, obase, vbase, fbase, faddr, cbase;
  reg [9:0]  n_ol, o;      // 10 bits: OLX_MAX is 511
  reg signed [31:0] cx, cy, cz;
  reg signed [15:0] s_c, c_c, s_o, c_o;
  reg signed [15:0] s_p, c_p, s_r, c_r;   // object pitch and roll
  reg signed [15:0] s_cp, c_cp;           // camera pitch (inverse baked)
  reg signed [15:0] s_cr, c_cr;           // ...and camera ROLL, the bank
  reg [1:0]  rpair;                       // the rotation pair: 0 (x,y)
                                          // roll, 1 (y,z) pitch, 2 (x,z)
  reg signed [31:0] mb_s, ox, oy, oz;
  reg [9:0]  oyaw, opit, orol;
  reg [31:0] oflags;
  // ---- F50_PARTS: A PART OF THE OBJECT BEFORE (flags bit 11, on an object that is neither textured nor a cart mesh).
  // Its place and its three turns are in the frame of the last object listed WITHOUT the bit (the body): a corner is
  // turned by the part's roll, pitch, yaw, moved to the part's place, then turned by the body's roll, pitch, yaw and
  // moved to the body's place. Its pixels are the body's (one owner: one outline round the whole figure, one count).
`ifdef F50_PARTS
  wire       partf = oflags[11] && !oflags[2] && !oflags[14];
  wire       part_now = rd_data[11] && !rd_data[2] && !rd_data[14];
  reg signed [31:0] pox, poy, poz;
  reg [9:0]  pyaw, ppit, prol, po;
  reg signed [15:0] ps_o, pc_o, ps_p, pc_p, ps_r, pc_r;
  reg        parts_seen;
  // ---- F50_FARLIST: LIST RECORDS OUT OF THE FAR MEMORY. A record whose first word's top byte is 0xA9 draws nothing; the
  // N (its low byte) list places after it take their six words from the far memory, from the address in its second word
  // on, six words a place. What the data memory holds at those places is not read. A record read so is never a body.
  // A FIGURE (flags bit 10, untextured, not a cart mesh): this object is a body that draws nothing itself. Its first word is a
  // data-memory address m: the low byte of dmem[m] is how many parts it has, dmem[m + 1] the far address of their records.
  // The parts take NO places in the list and do not count in its length: the object after the figure is the next record.
  // (So a program that walks its own list meets nothing new. The pointer-record form above took places whose stale words
  // the game's own list walk read as cart meshes.) Parts are numbered from 384 up, a frame's figures together: at most 127.
  wire       fig_now = rd_data[10] && !rd_data[2] && !rd_data[14];
  wire       figf = oflags[10] && !oflags[2] && !oflags[14];
  reg [9:0]  od;            // the data memory's record now being read (o is the object's number: od, or 384 + a part's turn)
  reg [6:0]  ofar;
  reg        cur_far, pa_done;
`ifdef LAW57
  // ---- LAW57: what zeta/spec.py's figure rule says and the chip did not do (2026-12-30).
  //   body_ok   a body has been read in THIS pass: a part with none before it draws nothing
  //   pcount    the frame's places for parts taken so far (spec.FIGURE_PARTS = 127): one by each data-memory part with a body,
  //             one by each record of a figure; what comes after the last draws nothing
  //   pl_s/c    sine and cosine of a lit part's heading: its own yaw and its body's, added (spec.LIGHT_TAB turns by the heading)
  //   a record of a figure that is no part draws nothing
  reg        body_ok;
`ifdef LAW58
  // (spec.figure_look: the figure's light and outline, said to the records it brings)
  // Three bits. The figure's own words are still in oflags and osel when its first record arrives, and nothing else
  // writes them until its last: a field the figure speaks for is simply NOT loaded from the record. (The first cut kept
  // 19 bits of the figure aside and chose between them and the record's: nine seeds, none fitted, 15 LABs over.)
  reg        flk_t, flk_e, flk_m;
`endif
  reg [7:0]  pcount;
`ifdef LAW57_NOBODY
  localparam LB = 1'b0;
`else
  localparam LB = 1'b1;
`endif
`ifdef LAW57_NOCOUNT
  wire       part_full = 1'b0;
`else
  wire       part_full = pcount >= 8'd127;
`endif
`ifdef LAW57_HEAD
  // (the heading the light turns by, kept in registers of its own for EVERY object -- copied from the object's own sine and
  //  cosine as they are looked up, replaced for a lit part by those of the two headings added. Registers, so that no selector
  //  stands in front of the multipliers: the first form, with one, did not fit on any of five seeds.)
  reg signed [15:0] pl_s, pl_c;
`endif
`endif
  reg [7:0]  fl_left;
  reg [23:0] fl_addr;
  wire       fl_part = vg_data[11] && !vg_data[2] && !vg_data[14];
  // (ONE subtractor set for "place minus camera", shared by the list's records and the far memory's, body or part: the first
  //  fit was one ALM over with four of them)
`ifdef FIT_HOLD
  wire signed [31:0] dx_w=ox-cx, dy_w=oy-cy, dz_w=oz-cz;
`else
  wire       dx_part = (st==S_FREC) ? fl_part : part_now;
  wire signed [31:0] dx_w = (dx_part ? pox : ox) - cx, dy_w = (dx_part ? poy : oy) - cy, dz_w = (dx_part ? poz : oz) - cz;
`endif
`else
  wire       partf = 1'b0;
`endif
`ifdef Z32_WIDE
  reg [31:0] nv, nf;
`else
  // Saturate an invalid vertex header before S_OCHK. nf is validated
  // on the full bus there and never consumed for rejected objects.
  reg [10:0] nv, nf;
`endif
  assign rd_obj = o[8:0];
  // F37: sample the pending write halfway before its original edge.
  // Reader and ownership updates stay on the rising edge.
`ifdef F37_RISE_OBJECT
  always @(posedge clk) begin
`else
  always @(negedge clk) begin
`endif
`ifdef Z32_STAGE
    if (or_we) orec[or_wa] <= or_wd;
`else
    // No reader consumes the result during the publishing pass.
    // Commit directly using the still-current object index.
    if (rst_n && first_pass && st==S_ONXT && !streaming)
`ifdef F46_VC8K
      orec[o[8:0]] <= {oab_hi,o_lo,o_hi,onf_c,oab_c};
`else
      orec[o[8:0]] <= {o_lo,o_hi,onf_c,oab_c};
`endif
`endif
  end
  always @(posedge clk) begin
    or_q <= orec[o[8:0]];
  end
  reg signed [31:0] dxr, dyr, dzr;
  reg [8:0]  vi;
  reg [1:0]  vi3;
  reg signed [31:0] vx, vy, vz;
  reg [9:0]  fi;
  reg [31:0] fidx;
  reg [71:0] pa, pb;
  // ---- LIGHT ACROSS A SURFACE (spec.OBJ_LIT) -------------------------
  // A LIT MESH IS A GOURAUD MESH whose vertex word happens to be a
  // NORMAL. Everything downstream -- the layout, the clipper, the three
  // channel gradients, the fill -- is the path gouraud already built,
  // and the only new thing is the one wire that turns the word into a
  // colour as it comes off the mesh. So `gour` simply includes it.
  // spec.OBJ_CART: a cart mesh is FLAT -- its gouraud, lit, texture, face-
  // tint and blend bits are not read (gpu.py masks the same five)
  wire       cartf = oflags[14];
  wire       litf = oflags[13] && !cartf;
  wire       gour = (oflags[1] && !cartf) || litf;   // OBJ_GOURAUD: the mesh LAYOUT, which
                                    // decides what to fetch and must not
                                    // depend on a depth nobody knows yet
  reg        far;                   // this face is past LOD_FLAT: fetch
                                    // as usual, but skip the colour
                                    // gradients -- the expensive part
  wire       texf = oflags[2] && !cartf;   // OBJ_TEX: the block carries uv
  // OBJ_OTINT: the light is ONE WORD in the object slot rather than nf
  // words in the mesh, so an actor can be re-lit every frame from where
  // it is standing. The object wins over the face when both are set.
  // OBJ_EDGE: the identity plane's value for this object. Index + 1, so
  // that 0 is the clear, the backdrop, the display list and every
  // object that did not ask -- and two DIFFERENT outlined objects
  // touching is an edge with no special case.
  // EVERY object is recorded; the flag says only whether a line is
  // DRAWN. It was 0 for un-outlined objects, which conflated "nobody
  // asked" with "nothing here" and made spec.VIS_BASE impossible.
  reg  [1:0] osel;                  // the angles word's top two bits: which outline colour
  // (build 119, spec.MAT_SRC: and its MATERIAL above them -- the page's bits of an object that is not textured)
  wire [13:0] oidv = {oflags[2] ? 2'd0 : oflags[9:8], oflags[7] ? osel : 2'd0, oflags[7],
`ifdef F50_PARTS
                      (partf ? po[8:0] : o[8:0]) + 9'd1};
`else
                      o[8:0] + 9'd1};
`endif
  wire       otintf = oflags[6];
  wire [14:0] otintv = oflags[31:17];   // 5:5:5, R 31:27 G 26:22 B 21:17
  wire       tintf = oflags[3] && !cartf;  // OBJ_TINT: ...and the face's colour
                                    // word LIGHTS it instead of being
                                    // discarded, which is what a
                                    // textured face did until build 89
  // WHICH PAGE. Five bits for TEX_PAGES = 24, so a cart can name a
  // page that does not exist; it reads as 0, which every cart has.
  // Clamping to the last slot instead would show whatever that slot
  // happened to hold -- a bug that moves when unrelated code does.
  wire [4:0] pagesel = oflags[12:8];
  wire [4:0] pagef = (pagesel < TEX_PAGES[4:0]) ? pagesel : 5'd0;
                                    // sixteen were
                                    // resident now, and zero is what
                                    // every older cart says
  wire       blendf = oflags[5] && !cartf; // OBJ_BLEND: this object composites
                                    // against what is already there and
                                    // writes NO depth, so blended faces
                                    // cannot occlude each other and their
                                    // order is the cart's own
  // OBJ_WRAP (spec): u, v are seven bits and w' is normalized two bits
  // lower, so u*w' is still seventeen. Everything that reads a uv field
  // reads it through uvf.
  wire       joinf = oflags[15] && texf;   // OBJ_JOIN: wide the same way
  wire       wrapf = (oflags[16] || oflags[15]) && texf;
  function [6:0] uvf(input [6:0] f);
    uvf = wrapf ? f : {2'b00, f[4:0]};
  endfunction
  wire       spanf = oflags[4];     // OBJ_LODSPAN: the level once per
                                    // span, not once per pixel
  reg [14:0] tint;
  reg [4:0]  f_alpha;               // this face's sixteenths
  reg        f_add;                 // ...and its blend MODE
                                    // words instead (u | v<<8, 5-bit
                                    // texel space -- a color channel's
                                    // exact width, by design)
  reg [23:0] ca_r, cb_r, cc_r;      // the three vertex colors of a face
  reg [23:0] frgb8;                 // ...and the face's own 8:8:8, kept
                                    // because a LIT vertex wears it
  // N.L, with L ALREADY SCALED BY THE DIFFUSE GAIN in zeta_top -- three
  // multiplies a frame instead of one a vertex, and exact rather than
  // approximate, because dif * max(0, N.L) == max(0, N.(L*dif)) for a
  // gain that cannot be negative.
  wire signed [7:0]  nn_x = rd_dmem[23:16];
  wire signed [7:0]  nn_y = rd_dmem[15:8];
  wire signed [7:0]  nn_z = rd_dmem[7:0];
  wire signed [23:0] ndot = $signed({{16{nn_x[7]}}, nn_x}) * $signed({{10{l_x[13]}}, l_x})
                          + $signed({{16{nn_y[7]}}, nn_y}) * $signed({{10{l_y[13]}}, l_y})
                          + $signed({{16{nn_z[7]}}, nn_z}) * $signed({{10{l_z[13]}}, l_z});
  wire        [23:0] nmag = ndot[23] ? 24'd0 : ndot;   // facing away = 0
  // NINE bits, not eight. The shifted dot saturates at 255 and the
  // ambient adds up to 32, and 287 in eight bits is 31 -- a vertex
  // pointing straight at the light coming back nearly BLACK. Sized to
  // the sum and not to either addend.
  wire        [8:0]  nsum = {1'b0, ((|nmag[23:22]) ? 8'd255 : nmag[21:14])}
                          + {3'd0, l_amb};
  wire        [5:0]  nlvl = (nsum > 9'd32) ? 6'd32 : nsum[5:0];
  // ch * lvl >> 5, and lvl maxes at 32, so 255 comes back as 255 exactly
  // and there is nothing to clamp
  function [7:0] dim(input [7:0] ch, input [5:0] lv);
    reg [13:0] m;
    begin m = ch * lv; dim = m[12:5]; end
  endfunction
  function [23:0] dim3(input [23:0] rgb, input [5:0] lv);
    dim3 = {dim(rgb[23:16], lv), dim(rgb[15:8], lv), dim(rgb[7:0], lv)};
  endfunction
  // THE DOT PRODUCT LIVES IN THE VERTEX STAGE, not here. Done per FACE
  // it put three 8x14 multiplies, two 24-bit adds, a saturate, an add
  // and a clamp on the same edge that latches the vertex colour, and
  // the fit came back at -4.478 ns at 85C and -5.409 at 0C -- nearly
  // 20% over, on a change costing 88 ALM. All depth, no area.
  //
  // A vertex's level does not depend on the FACE, so it is computed
  // once where the vertex is transformed -- a stage with slack -- and
  // rides the vertex cache in bits 71:66. What is left here is three
  // 8x6 multiplies and a shift.
  reg  [5:0]  nlev;                 // this vertex's level, cached
  // ---- THE LIGHT TABLE (spec.LIGHT_TAB) -------------------------------
  // The normal turned by the object's heading -- the sine and cosine the
  // object looked up for its own vertices -- then cut to eight bits by
  // taking the tops of its three components, and that byte's level read
  // out of DMEM where the cart left the table. No table of the machine's
  // own, no loader: one more read a lit corner, three clocks.
  reg  signed [24:0] ln_x, ln_z;     // x', z' in Q14
  reg  signed [7:0]  ln_y;
  wire [7:0]  ln_idx = {ln_x[21:19], ln_y[7:5], ln_z[21:20]};
  reg  [1:0]  ln_b;
`ifdef LAW57_TAB
  // (the light table is the DATA MEMORY's, whatever the mesh is read from: for a page, rd_dmem is the page's own word, and a lit
  //  page read its level out of itself -- black. Found by the figure rule's witness, 2026-12-30.)
  wire [7:0]  ln_byte = (ln_b == 2'd0) ? base_dmem[7:0]   :
                        (ln_b == 2'd1) ? base_dmem[15:8]  :
                        (ln_b == 2'd2) ? base_dmem[23:16] : base_dmem[31:24];
`else
  wire [7:0]  ln_byte = (ln_b == 2'd0) ? rd_dmem[7:0]   :
                        (ln_b == 2'd1) ? rd_dmem[15:8]  :
                        (ln_b == 2'd2) ? rd_dmem[23:16] : rd_dmem[31:24];
`endif
  reg  [5:0]  lc_r;                 // vertex c's level, beside cw_r
  // ONE dim3, NOT THREE. Written as vw_a/vw_b/vw_c it read well and
  // instantiated NINE multipliers -- three a wire, all live at once,
  // when only one of them is ever consumed on a clock. DSP went 48 to
  // 62 and the fitter gave up: "Can't fit design in device", at 91%
  // logic and 94% of both the RAM and the DSP.
  //
  // The three assignments happen in three different STATES, so the
  // state is what selects the level, and there is one multiplier set.
  wire [5:0]  lv_sel = (st == S_FLB) ? pa[71:66]
                     : (st == S_FT)  ? pb[71:66]
                     :                 lc_r;
  wire [23:0] vword = litf ? dim3(frgb8, lv_sel) : rd_data[23:0];
  reg [16:0] wv;                    // this vertex's w = 2^30 / vz
  reg [16:0] cw_r;                  // corner c's w, latched off the cache
  reg [11:0] wp_a, wp_b, wp_c;      // octave-normalized w' per corner
  reg [16:0] ua17, va17, ub17, vb17, uc17, vc17;  // u5*w', v5*w'
  wire [16:0] aw = pa[65:49], bw = pb[65:49];
  wire [16:0] wq_or = aw | bw | cw_r; // msb of the OR is msb of the max
  wire [4:0]  wmsb =
      wq_or[16] ? 5'd16 : wq_or[15] ? 5'd15 : wq_or[14] ? 5'd14 :
      wq_or[13] ? 5'd13 : wq_or[12] ? 5'd12 : wq_or[11] ? 5'd11 :
      wq_or[10] ? 5'd10 : wq_or[9]  ? 5'd9  : wq_or[8]  ? 5'd8  :
      wq_or[7]  ? 5'd7  : wq_or[6]  ? 5'd6  : wq_or[5]  ? 5'd5  :
      wq_or[4]  ? 5'd4  : wq_or[3]  ? 5'd3  : wq_or[2]  ? 5'd2  :
      wq_or[1]  ? 5'd1  : 5'd0;
  wire signed [5:0] wsh = {1'b0, wmsb} - (wrapf ? 6'sd9 : 6'sd11);
  function [11:0] wnrm(input [16:0] w, input signed [5:0] sh);
    wnrm = (sh >= 0) ? w >> sh : w << (-sh);
  endfunction
  // u5*w' and v5*w' at 17 bits: both operands widened, or the products
  // land at the operands' width (12 bits) and the page reads one texel
  // A BLOCK A CORNER'S COORDINATE AGAIN (build 128; in 127 one pair took the corners in turn, by muxes).
  wire [16:0] mua = {10'd0, uvf(ca_r[6:0])}  * {5'd0, wp_a};
  wire [16:0] mva = {10'd0, uvf(ca_r[14:8])} * {5'd0, wp_a};
  wire [16:0] mub = {10'd0, uvf(cb_r[6:0])}  * {5'd0, wp_b};
  wire [16:0] mvb = {10'd0, uvf(cb_r[14:8])} * {5'd0, wp_b};
  wire [16:0] muc = {10'd0, uvf(cc_r[6:0])}  * {5'd0, wp_c};
  wire [16:0] mvc = {10'd0, uvf(cc_r[14:8])} * {5'd0, wp_c};

  // ---- rotate datapath (operands latched into rs/rc before each use) ------
  reg signed [15:0] rs, rc;
  wire signed [31:0] ra = (rpair == 2'd1) ? vy : vx;
  wire signed [31:0] rb = (rpair == 2'd0) ? vy : vz;
  // THE PRODUCTS, REGISTERED (frontier B5). At 51.84 MHz the pair select,
  // four 32x16 multiplies and the 48-bit sum ran 0.60 ns over into vz
  // (719 paths). The products take a register and each rotation two
  // beats: the first only multiplies (rph low), the second sums and
  // moves on. Six clocks a vertex, of a frame that has gained 144,000.
  reg signed [47:0] rp_ac, rp_bs, rp_as, rp_bc;
  reg               rph;
  always @(posedge clk) begin
    rp_ac <= ra * rc;  rp_bs <= rb * rs;
    rp_as <= ra * rs;  rp_bc <= rb * rc;
  end
  wire signed [47:0] rot_a = rp_ac - rp_bs;
  wire signed [47:0] rot_b = rp_as + rp_bc;

  // ---- divider: q = |n|<<8 / z, z >= ZNEAR; GUARD keeps q under 2^13 ------
  // Classic restoring shift-left form: the divisor stays put, the
  // remainder shifts -- one 32-bit compare/subtract per cycle, no barrel
  // shifter (the barrel-shift form was this design's first Fmax miss).
  // The precheck (dividend's high 27 bits >= divisor) is exactly
  // "quotient would need a 14th bit", which the GUARD forbids anyway.
  reg  [36:0] rem;
  reg  [24:0] low;
  reg  [35:0] dvs;
  reg  [25:0] q;
  reg  [4:0]  k;
  reg         sgn;
  wire [36:0] rsh  = {rem[35:0], low[24]};
  wire [37:0] rsub = {1'b0, rsh} - {2'b0, dvs};
  // ---- RADIX-4: the same quotient, half the beats ----------------------
  // Two bits a step instead of one. The invariant rem < dvs holds either
  // way, so shifting TWO makes rsh2 < 4*dvs and the digit is 0..3 -- one
  // compare against each of dvs, 2*dvs, 3*dvs, taken in parallel and
  // picked by a mux. Three subtractors where there was one; the loop
  // count halves.
  //
  // WIDTHS FROM THE RANGE, NOT FROM TODAY'S NUMBERS: dvs < 2^36, so
  // 3*dvs needs 38 bits and rsh2 = 4*rem + 2 bits reaches 2^38. Sizing
  // these to the 37 bits the radix-2 form uses would wrap silently and
  // produce a plausible picture.
  wire [37:0] rsh2 = {rem[35:0], low[24:23]};
  wire [37:0] dvs2 = {dvs, 1'b0};
  wire [37:0] dvs3 = dvs2 + {2'd0, dvs};
  wire [38:0] rs1  = {1'b0, rsh2} - {3'd0, dvs};
  wire [38:0] rs2  = {1'b0, rsh2} - {1'b0, dvs2};
  wire [38:0] rs3  = {1'b0, rsh2} - {1'b0, dvs3};
  wire [1:0]  dig  = !rs3[38] ? 2'd3 : !rs2[38] ? 2'd2 :
                     !rs1[38] ? 2'd1 : 2'd0;
  wire [37:0] rem4 = !rs3[38] ? rs3[37:0] : !rs2[38] ? rs2[37:0] :
                     !rs1[38] ? rs1[37:0] : rsh2;
  // ---- RADIX-16 (frontier B6): a SECOND radix-4 stage in the same beat --
  // The first stage's remainder (< dvs again) takes the next two dividend
  // bits and yields the next digit: four quotient bits a beat, the same
  // restoring quotient. 17 bits = four of these and the radix-2 beat;
  // 25 = six and one. Beats: 9 -> 5, 13 -> 7.
  wire [37:0] rshB = {rem4[35:0], low[22:21]};
  wire [38:0] rb1  = {1'b0, rshB} - {3'd0, dvs};
  wire [38:0] rb2  = {1'b0, rshB} - {1'b0, dvs2};
  wire [38:0] rb3  = {1'b0, rshB} - {1'b0, dvs3};
  wire [1:0]  digB = !rb3[38] ? 2'd3 : !rb2[38] ? 2'd2 :
                     !rb1[38] ? 2'd1 : 2'd0;
  wire [37:0] remB = !rb3[38] ? rb3[37:0] : !rb2[38] ? rb2[37:0] :
                     !rb1[38] ? rb1[37:0] : rshB;

  // THE ODD BIT. A quotient of 17 bits is eight radix-4 steps and ONE
  // radix-2 step, not nine radix-4 steps -- nine would make 18 and the
  // extra bit is not free to discard. Same for 25 = twelve and one.
  // Beats: 17 -> 9, 25 -> 13, which is where the projection and the
  // gradient ladder each spend their time.
  wire [31:0] nabx = vx[31] ? -vx : vx;
  wire [31:0] naby = vy[31] ? -vy : vy;
  // 12. Exact camera divisor of 1, 2, 4, 8 or 16 world units.
  // Preserve the high-bit overflow test in PCX/PCY and the signed
  // guard test in SX/SY. Other denominators use the original divider.
  function [25:0] project_shift(input [31:0] mag, input [35:0] den);
    case (den)
      36'd65536: project_shift = mag[29:4];
      36'd131072: project_shift = mag[30:5];
      36'd262144: project_shift = mag[31:6];
      36'd524288: project_shift = {1'b0,mag[31:7]};
      default: project_shift = {2'b0,mag[31:8]};
    endcase
  endfunction
  // (LEFT OUT here, with 13 and 16: measured alone they are worth 61, 0 and 0 clocks of 844,300 on ten thousand faces,
  //  and nothing in Hall; the device has no room for what does not pay. Tied off, so the fitter drops them.)
  wire shift_xy = 1'b0;
  reg signed [17:0] sxr;
  // the x and y divides' divisor: the frame's one depth (ortho), or the
  // vertex's own, shifted by the view's shrink (zero: as ever)
  wire [35:0] dvs_xy = ortho ? {5'd0, ortho_z}
                             : ({5'd0, vz[30:0]} << view_s);
  wire signed [17:0] view_x0 = view_on ? {4'd0, view_cx, 4'd0} : 18'sd2560;
  wire signed [17:0] view_y0 = view_on ? {4'd0, view_cy, 4'd0} : 18'sd2304;
  reg signed [15:0] sx16;
  reg [15:0] vz16;
`ifdef FIT_OLD_LAST
  wire signed [17:0] qsgn = sgn ? -{1'd0, q[16:0]} : {1'd0, q[16:0]};
`else
  // F54: consume the final binary digit in the screen offset state.
  wire [16:0] screen_mag = shift_xy ? q[16:0] : {q[15:0], ~rsub[37]};
  wire signed [17:0] qsgn = sgn ? -{1'd0, screen_mag} : {1'd0, screen_mag};
`endif

  // ---- face test: a and b from pa/pb, c straight off the cache port -------
  // cache word: [48]=vld [47:32]=sx [31:16]=sy [15:0]=z
  wire signed [16:0] ax = {pa[47], pa[47:32]}, ay = {pa[31], pa[31:16]};
  wire signed [16:0] bx = {pb[47], pb[47:32]}, by = {pb[31], pb[31:16]};
  wire signed [16:0] gx = {pc[47], pc[47:32]},
                     gy = {pc[31], pc[31:16]};
  // SIZED TO THE OPERANDS (build 127). Written in area's 37-bit context, each subtraction and product was
  // widened to 37 bits and the fitter built two 37 x 37 multiplies from three 27 x 27 blocks apiece. The
  // differences of two 16-bit coordinates are 17 bits exactly; the products, 34.
  wire signed [16:0] ar_bx = bx - ax, ar_gy = gy - ay, ar_by = by - ay, ar_gx = gx - ax;
  wire signed [33:0] ar_p = ar_bx * ar_gy, ar_q = ar_by * ar_gx;
  wire signed [36:0] area = ar_p - ar_q;

  // 09. Strictly between two neighbouring sample centres on either
  // axis. Guard degenerate geometry, whose edge tests have different rules.
  function gap(input signed [16:0] a,b,c);
    reg signed [16:0] u,v,w;
    begin
      u=a-17'sd8; v=b-17'sd8; w=c-17'sd8;
      gap=(u[16:4]==v[16:4]) && (u[16:4]==w[16:4]) &&
          (|u[3:0]) && (|v[3:0]) && (|w[3:0]);
    end
  endfunction
  assign no_sample = opt9 && (area != 0) && (gap(ax,bx,gx) || gap(ay,by,gy));

  // THE FRUSTUM CULL. The guard band is +/-2048 PIXELS -- six screens
  // either side -- so a face far off to the left survives every check
  // and pays full setup, the whole gradient ladder included, to paint
  // nothing. Measured on the fabric: 928 of 1,385 faces, 67%. Six
  // comparisons against the screen box replace all of it, and the
  // rejection is PIXEL-EXACT by construction: a triangle whose bounding
  // box misses the screen cannot cover a pixel.
  localparam signed [16:0] SCR_W = ZW << SUB;   // from the law,
  localparam signed [16:0] SCR_H = ZH << SUB;   // never typed twice

  // ---- THE OBJECT BIN (roadmap 15, step 1.5) ----------------------------
  // The paint runs once per band, and without a bin every band re-walks
  // the WHOLE object list -- re-transforming every vertex and re-culling
  // every face. Measured at build 91: ~120,000 clocks per extra band,
  // linear, which makes 45 tiles 7.8x the frame budget.
  //
  // A full face-level bin wants a per-frame transformed-vertex buffer
  // (1,833 vertices worst case = 11.8 M10K) and cannot be afforded until
  // the shrink pays for it. THIS is the version that fits today: remember
  // each object's SCREEN-ROW SPAN as the first band computes it, then let
  // later bands skip whole objects that cannot touch them. 64 objects x 18
  // bits = 1,152 bits, which is nothing, and it skips an object's CULLED
  // faces too -- which is where the cost actually is (fabric submits 2,982
  // faces to rasterise 469).
  //
  // It is worth exactly as much as the content is spatially separated:
  // measured, 12% of fabric's faces sit in objects spanning both bands,
  // 0% of lodspan's and flight's, but 61-71% of orbit's and bunny's --
  // those are a few big objects and this cannot help them. The vertex
  // buffer is what helps them, later.
  // 11. A valid projected hull confined to one later band needs
  // neither a first-pass face walk nor a face bin. All vertices must
  // project normally. A clipped or offscreen vertex vetoes the shortcut.
  reg hull_valid;
  reg [3:0] hull_band;
  reg [8:0]  o_lo, o_hi;             // accumulated across this object
  wire [8:0] tile_y1 = tile_y0 + TH[8:0] - 9'd1;
  wire [8:0] ob_lo = or_q[54:46];     // {first row, last row}, band 0's
  wire [8:0] ob_hi = or_q[45:37];
  wire       band_hit = (ob_lo <= ob_hi)          // drew anything at all
                     && (ob_hi >= tile_y0) && (ob_lo <= tile_y1);
  // this face's screen rows, clamped -- the accumulator's input
  wire signed [16:0] fy_mn = (ay < by) ? ((ay < gy) ? ay : gy)
                                       : ((by < gy) ? by : gy);
  wire signed [16:0] fy_mx = (ay > by) ? ((ay > gy) ? ay : gy)
                                       : ((by > gy) ? by : gy);
  wire signed [16:0] fy_mn_p = fy_mn >>> SUB;
  wire signed [16:0] fy_mx_p = fy_mx >>> SUB;
  wire [8:0] fy_lo = fy_mn_p[16] ? 9'd0
                   : (fy_mn_p > ZH - 1) ? (ZH[8:0] - 9'd1) : fy_mn_p[8:0];
  wire [8:0] fy_hi = fy_mx_p[16] ? 9'd0
                   : (fy_mx_p > ZH - 1) ? (ZH[8:0] - 9'd1) : fy_mx_p[8:0];
  wire cull_box = (ax[16] && bx[16] && gx[16])          // all left of 0
               || (ay[16] && by[16] && gy[16])          // all above 0
               || (ax >= SCR_W && bx >= SCR_W && gx >= SCR_W)
               || (ay >= SCR_H && by >= SCR_H && gy >= SCR_H);
  // gradient numerators (plane equation), computed over registered face
  // vertices; ZFP fixed point via << 8 into the dividend
  reg signed [16:0] fza, fzb, fzc;
  reg signed [17:0] e01x, e01y, e02x, e02y;   // (x1-x0) etc, registered
  reg               gph;              // 0: d/dx pass, 1: d/dy pass
  reg        [1:0]  gch;              // channel: 0=z, then 1=r 2=g 3=b
  // per-channel plane values at A,B,C: depth uses the cached z16; colors
  // pull the matching 5-bit field of the vertex-color words (>>3, the
  // same quantize the law applies)
  wire [4:0] c5a = (gch == 2'd1) ? ca_r[23:19] :
                   (gch == 2'd2) ? ca_r[15:11] : ca_r[7:3];
  wire [4:0] c5b = (gch == 2'd1) ? cb_r[23:19] :
                   (gch == 2'd2) ? cb_r[15:11] : cb_r[7:3];
  wire [4:0] c5c = (gch == 2'd1) ? cc_r[23:19] :
                   (gch == 2'd2) ? cc_r[15:11] : cc_r[7:3];
  // textured faces run u5*w', v5*w', w' through the SAME ladder -- 17-bit
  // values, 18-bit signed operands; |gnum| stays under 2^34 in 36 bits
  wire signed [17:0] fa_c = (gch == 2'd0) ? {fza[16], fza} :
      texf ? ((gch == 2'd1) ? {1'b0, ua17} :
              (gch == 2'd2) ? {1'b0, va17} : {6'd0, wp_a}) :
             {13'd0, c5a};
  wire signed [17:0] fb_c = (gch == 2'd0) ? {fzb[16], fzb} :
      texf ? ((gch == 2'd1) ? {1'b0, ub17} :
              (gch == 2'd2) ? {1'b0, vb17} : {6'd0, wp_b}) :
             {13'd0, c5b};
  wire signed [17:0] fc_c = (gch == 2'd0) ? {fzc[16], fzc} :
      texf ? ((gch == 2'd1) ? {1'b0, uc17} :
              (gch == 2'd2) ? {1'b0, vc17} : {6'd0, wp_c}) :
             {13'd0, c5c};
  // ---- THE GRADIENT NUMERATOR, SPLIT (roadmap 23, corrected) ---------
  // This was ONE state: vertex-cache data -> three selects -> two 18x18
  // multiplies -> a subtract. gnum_r already registered the OUTPUT (see
  // its comment), but the chain INTO it was still the machine's longest,
  // and the fitter named it every time slack got thin: vc's write-enable
  // register to tcyb/tcxb, -0.644 ns with the texture pages in.
  //
  // Now the two PRODUCTS are registered and the subtract happens the
  // state after. One extra state per quotient; up to eight quotients a
  // face, so ~8 cycles a face -- about 0.5% of frame on fabric, against
  // the ~2 MHz of Fmax it buys back.
  //
  // WIDTHS SPELLED OUT because 18x18 needs 36 and Verilog would size
  // this to 18 if either operand were left narrow.
  // ...AND THE OPERANDS TOO (build 127): the subtractions were in the products' 36-bit context, so each
  // multiply took 36-bit inputs and two DSP blocks. fa_c..fc_c are 0..2^17-1, so a difference is 18 bits.
  wire signed [17:0] gd_ca = fc_c - fa_c, gd_ba = fb_c - fa_c;
  wire gn_y = st == S_GN2;             // (17: the y products are taken while x's numerator is saved)
  wire signed [17:0] gd_1 = gn_y ? gd_ca : gd_ba, gd_2 = gn_y ? gd_ba : gd_ca;
  wire signed [17:0] ge_1 = gn_y ? e01x : e02y,   ge_2 = gn_y ? e02x : e01y;
  wire signed [35:0] gp_a = gd_1 * ge_1;
  wire signed [35:0] gp_b = gd_2 * ge_2;
  reg  signed [35:0] gm_a, gm_b;
  wire signed [35:0] gnum = gm_a - gm_b;
  wire       far_w = (lod_flat != 16'd0) && (pa[15:0] >= lod_flat);
  reg signed [35:0] gnum_r;         // registered: the multiply chain was
  wire [35:0] gabs = gnum_r[35] ? -gnum_r : gnum_r;   // the critical path
  reg signed [36:0] farea;
  wire [36:0] aabs = farea[36] ? -farea : farea;
  wire        gsgn = gnum_r[35] ^ farea[36];
  wire [25:0] qret = (st == S_GD) ? {q[24:0], ~rsub[37]} : q;
  wire signed [25:0] qclamp =
      (qret > 26'd16777216) ? 26'sd16777216 : $signed(qret);
  wire signed [25:0] qfin = gsgn ? -qclamp : qclamp;
  wire idx_ok = ({22'd0, fidx[9:0]} < nv) && ({22'd0, fidx[19:10]} < nv) &&
                ({22'd0, fidx[29:20]} < nv);

  // ======================= THE CLIPPER (zeta/clip.py) =====================
  // The oldest player-visible defect: a face with any vertex the rasteriser
  // cannot address was dropped WHOLE, so the ground tile under the camera
  // vanished. Now it is cut against the five view-space planes instead,
  // Sutherland-Hodgman, in the law's own plane order.
  //
  // ONLY FACES THAT WERE BEING DROPPED TAKE THIS PATH, so nothing that
  // renders today can move: a face whose three vertices already project
  // inside the guard never meets any of it.
  //
  // WHERE THE VIEW COORDINATES COME FROM. The vertex cache stores PROJECTED
  // values -- the clipper needs view space, which is discarded one state
  // later. The roadmap's fork was "widen the cache (+96 bits) or
  // re-transform on demand", and it priced the cache against a 256-entry
  // array. That array is 2,304 entries now, so widening costs ~22 M10K of
  // the 63 free, while RE-TRANSFORM costs ~45 cycles on the 0.5-3% of faces
  // that clip and no memory at all. The arithmetic moved under the fork;
  // take the re-transform. The rotate chain (S_VW..S_R2C) is re-entered
  // with cl_xf set, which is the whole "second path" the fork feared and it
  // is four lines.
  localparam CL_SLOT = VDEPTH - 8;        // 8 cache slots for clipped vertices,
                                    // clear of VB_SCRATCH so an overflowed
                                    // object can still be clipped
  // MLAB: three sixteen-word tables were three M10K blocks (build 98),
  // and their reads below are asynchronous, which is what LUT RAM is.
  (* ramstyle = "no_rw_check, MLAB" *)
  reg signed [31:0] clx [0:15];     // two banks of 8: [0..7] and [8..15],
  (* ramstyle = "no_rw_check, MLAB" *)
  reg signed [31:0] cly [0:15];     // ping-ponged per plane. A triangle cut
  (* ramstyle = "no_rw_check, MLAB" *)
  reg signed [31:0] clz [0:15];     // by five planes is at most 3+5 = 8
  reg        [23:0] cla [0:15];     // vertices, so eight is the BOUND, not
                                    // a measurement -- attrs keep the
                                    // source word's layout so the existing
                                    // setup path reads them unchanged
`ifdef Z33_OLD_EDGE
  reg signed [49:0] cld [0:7];      // this plane's distance per vertex
`else
  (* ramstyle = "M10K, no_rw_check" *) reg signed [49:0] cld [0:7];      // this plane's distance per vertex
`endif
  reg [3:0]  cl_n, cl_m;            // input / output vertex counts
  reg        cl_bk;                 // which bank is the input
  reg [2:0]  cl_i, cl_di, cl_vi, cl_t;
  reg [2:0]  cl_pl;                 // plane 0..4, the law's order
  reg [2:0]  cl_k;                  // which coordinate is being lerped
  reg        cl_on;                 // this face is being clipped
  reg        vinv_near;             // why the last vertex was invalidated:
                                    // 1 = behind the near plane, 0 = a
                                    // guard or int16 breach. See f_allnear.
  reg        cl_xf;                 // ...and the rotate chain is on loan
  reg        cl_prj;                // ...and so is the projection chain
  reg [9:0]  cl_idx;                // the vertex index being re-transformed
  reg [8:0]  cl_lo, cl_hi;          // union of the emitted rows, for the bin
  wire [3:0] cl_ib = {cl_bk, 3'd0};
  wire [3:0] cl_ob = {~cl_bk, 3'd0};
  wire [2:0] cl_nx = ({1'b0, cl_i} + 1'b1 == cl_n) ? 3'd0 : cl_i + 1'b1;
  // how many attribute channels ride along: the law interpolates exactly
  // the fields vattr() returns, and no more
  wire [2:0] cl_nk = texf ? 3'd5 : (gour ? 3'd6 : 3'd3);

  // ---- the plane, as constants -------------------------------------------
  // a and b are 0 or +/-F with F = 1<<12, so the xy term is a SHIFT; only
  // the z coefficient is a general constant, and it is multiplied in LOGIC
  // because the DSPs have been 66/66 since the crown.
  // ONE READ PORT, and this is the whole difference between fitting and
  // not. Written with a mux per use -- distances at cl_di, edge ends at
  // cl_i and cl_i+1, the projection at cl_vi, three attribute words in the
  // fan -- it was FIFTEEN 16-way muxes over 120-bit vertices and cost
  // 7,893 combinational ALUTs, 105% of the device. That is the FIFO diet's
  // lesson at a smaller scale: a register file read at many indices is
  // crossbar, and crossbar is the expensive thing. Now every read goes
  // through cl_ri and lands in a holder.
  reg [3:0] cl_ri;
  wire signed [31:0] rd_x = clx[cl_ri];
  wire signed [31:0] rd_y = cly[cl_ri];
  wire signed [31:0] rd_z = clz[cl_ri];
  wire        [23:0] rd_a = cla[cl_ri];
  reg signed [31:0] ha_x, ha_y, ha_z;    // the edge's two ends, held so
  reg        [23:0] ha_a;                // the lerp can read them without
  reg signed [31:0] hb_x, hb_y, hb_z;    // indexing anything
  reg        [23:0] hb_a;
  wire signed [31:0] dvx = rd_x, dvy = rd_y, dvz = rd_z;
  wire signed [31:0] dvxy = CLIP_ISY[cl_pl] ? dvy : dvx;
  wire signed [43:0] cl_xysh = {dvxy, 12'd0};        // v * (F = 1<<12)
  wire signed [44:0] cl_xy_w = !CLIP_XY[cl_pl] ? 45'sd0 :
      CLIP_NEG[cl_pl] ? -{cl_xysh[43], cl_xysh} : {cl_xysh[43], cl_xysh};
  // C*vz WITHOUT A MULTIPLIER, and this is not an optimisation -- a 17x32
  // multiply inferred THREE DSPs on a device whose 66 have all been spoken
  // for since the crown. The map report read 69/66 and the fit would have
  // failed; the multstyle attribute did not hold it back. Every plane
  // coefficient is a CONSTANT, exactly as clip.py's own header says, so
  // each is four hard-wired shifts:
  //     near    1      =  2^0
  //     left    35312  =  2^15 + 2^11 + 2^9 - 2^4
  //     right   30192  =  2^15 - 2^11 - 2^9 - 2^4
  //     bottom  35056  =  2^15 + 2^11 + 2^8 - 2^4
  //     top     30448  =  2^15 - 2^11 - 2^8 - 2^4
  // gen_params asserts those five sums against the law's own PLANES, so a
  // coefficient that moves fails at generation instead of quietly here.
  wire signed [49:0] vz50 = {{18{dvz[31]}}, dvz};
  wire signed [49:0] pz_n = vz50;
  wire signed [49:0] pz_l = (vz50<<<15) + (vz50<<<11) + (vz50<<<9) - (vz50<<<4);
  wire signed [49:0] pz_r = (vz50<<<15) - (vz50<<<11) - (vz50<<<9) - (vz50<<<4);
  wire signed [49:0] pz_b = (vz50<<<15) + (vz50<<<11) + (vz50<<<8) - (vz50<<<4);
  wire signed [49:0] pz_t = (vz50<<<15) - (vz50<<<11) - (vz50<<<8) - (vz50<<<4);
  wire signed [49:0] cl_pz_w =
      (cl_pl == 3'd0) ? pz_n : (cl_pl == 3'd1) ? pz_l :
      (cl_pl == 3'd2) ? pz_r : (cl_pl == 3'd3) ? pz_b : pz_t;
  reg signed [49:0] cl_pz;
  reg signed [44:0] cl_pxy;
  wire [15:0] znear_w = ZNEAR;
  wire signed [49:0] cl_dsum = cl_pz + {{5{cl_pxy[44]}}, cl_pxy}
      + ((cl_pl == 3'd0) ? -$signed({34'd0, znear_w}) : 50'sd0);

  // ---- the crossing: va + tdiv((vb-va)*da, da-db), exactly the law -------
  // Widths are the RANGE's, not today's measurements: view coordinates are
  // signed 32, the plane coefficients push a distance to 50 bits, so the
  // product reaches 82 and the divisor 51. The quotient cannot exceed the
  // coordinate difference itself (|da| <= |da-db| at any crossing), which
  // is what lets the divide skip straight to the low 33 bits.
  reg signed [49:0] cl_da;
  reg [49:0] cl_dam;                // |da|
  reg [50:0] cl_den;                // |da - db|
  reg        cl_sgn;                // sign of the quotient
  reg signed [31:0] cl_va;          // the coordinate being interpolated
  // THE CROSSING'S MULTIPLY (frontier B3). It was one bit a beat -- 33
  // beats of shift-and-add for EACH coordinate of EACH crossing -- written
  // when the device had no DSP to spare. It had ten (56 of 66), and the
  // band histogram put the price: 43,164 clocks of the TND brawl's frame
  // 226 (436 crossings x 3 coordinates x 33), all of it inside band 0,
  // where the rasterizer can only wait for the sequencer.
  //
  // ONE BEAT NOW: |vb-va| (33 bits) x |da| (50) as one product, taken
  // modulo 2^82 exactly as the 82-bit accumulator took it. Four DSP
  // blocks, and it fitted SMALLER than the serial form (zseq 9,376 ALUTs
  // against 9,403, 232 fewer registers).
  //
  // THE DIVIDE STAYS SERIAL, on evidence: a radix-4 form of it was built,
  // crossed and fitted (16 beats a coordinate saved) and cost between 300
  // and 2,000 ALUTs depending on the run, on a device 98% placed. The
  // multiply is two thirds of the gain for none of the price.
  reg [81:0] cl_mac;
  reg [32:0] cl_mul;
  reg        cl_dasg;               // sign(da) ^ sign(den), fixed per edge
  reg [51:0] cl_rem;
  reg [32:0] cl_low, cl_q;
  reg [5:0]  cl_ck;
  wire [51:0] cl_rsh  = {cl_rem[50:0], cl_low[32]};
  wire [52:0] cl_rsub = {1'b0, cl_rsh} - {2'b0, cl_den};
  wire signed [33:0] cl_qs = cl_sgn ? -{1'b0, cl_q} : {1'b0, cl_q};
  wire signed [31:0] cl_res = cl_va + cl_qs[31:0];
  // da - db in full width; at a crossing the two have opposite signs, so
  // this cannot cancel and |den| >= |da|
`ifdef Z33_OLD_EDGE
  wire signed [50:0] cl_dsub = {cld[cl_i][49], cld[cl_i]}
                             - {cld[cl_nx][49], cld[cl_nx]};
`else
  // Read the two distances in the same order as the two vertices.
  // Only a crossing reaches CLX0. Then |a-b|=|a|+|b| and sign(a-b)
  // equals sign(a), including the zero endpoint on the inside.
  reg [49:0] edge_q, edge_mag;
  reg edge_a_neg, edge_b_neg;
  wire [49:0] edge_abs = edge_q[49] ? (~edge_q + 50'd1) : edge_q;
  always @(posedge clk) begin
    edge_q <= cld[st==S_CLE0 ? cl_i : cl_nx];
    edge_mag <= edge_abs;
    if (st==S_CLE1) edge_a_neg <= edge_q[49];
    if (st==S_CLE2) edge_b_neg <= edge_q[49];
  end
`endif
  // the coordinate this step is interpolating, off the HOLDERS -- a field
  // select, not an indexed lookup
  wire [3:0] cl_ai = {1'b0, cl_i}  | {cl_bk, 3'd0};
  wire [3:0] cl_bi = {1'b0, cl_nx} | {cl_bk, 3'd0};
  wire signed [31:0] cl_ca =
      (cl_k == 3'd0) ? ha_x : (cl_k == 3'd1) ? ha_y :
      (cl_k == 3'd2) ? ha_z :
      (cl_k == 3'd3) ? (texf ? {25'd0, uvf(ha_a[6:0])} : {24'd0, ha_a[23:16]}) :
      (cl_k == 3'd4) ? (texf ? {25'd0, uvf(ha_a[14:8])} : {24'd0, ha_a[15:8]}) :
                       {24'd0, ha_a[7:0]};
  wire signed [31:0] cl_cb =
      (cl_k == 3'd0) ? hb_x : (cl_k == 3'd1) ? hb_y :
      (cl_k == 3'd2) ? hb_z :
      (cl_k == 3'd3) ? (texf ? {25'd0, uvf(hb_a[6:0])} : {24'd0, hb_a[23:16]}) :
      (cl_k == 3'd4) ? (texf ? {25'd0, uvf(hb_a[14:8])} : {24'd0, hb_a[15:8]}) :
                       {24'd0, hb_a[7:0]};
  wire signed [32:0] cl_delta = {cl_cb[31], cl_cb} - {cl_ca[31], cl_ca};
  wire [32:0] cl_dmag = cl_delta[32] ? -cl_delta : cl_delta;
  // a clipped face's three source vertices, and their attribute words
  wire [9:0] cl_src = (cl_vi == 3'd0) ? fidx[9:0] :
                      (cl_vi == 3'd1) ? fidx[19:10] : fidx[29:20];
  wire [23:0] cl_att = (cl_vi == 3'd0) ? ca_r : (cl_vi == 3'd1) ? cb_r : cc_r;
  // ---- THE NEAR REJECT ---------------------------------------------------
  // The clipper is exact and it is not cheap, and most of what it is handed
  // is a face ENTIRELY BEHIND THE EYE, which it cuts against five planes in
  // order to produce nothing. Measured on the fabric: of ~1,540 faces
  // entering the clipper each frame, ~1,456 emit no triangle at all.
  //
  // Sutherland-Hodgman on a triangle whose three vertices are all outside
  // ONE half-space emits the empty polygon at that plane, and clip.py then
  // returns [] on its `len(poly) < 3` check before touching the other four.
  // So dropping such a face is not an approximation of the law -- it IS the
  // law, arrived at sooner. The near plane is tested FIRST there, which is
  // why one bit is enough.
  //
  // ONE BIT, NOT FIVE. A vertex can also be invalidated at the divider
  // guard (S_PCX/S_PCY, |q| >= 2^13) or at the int16 clamp (S_SX/S_SY), and
  // those are NOT the clipper's planes -- the guard is GUARD px, the law's
  // side planes are that inset by CLIP_MARGIN, and S_SY's y is inverted, so
  // a "vertex is outside the left plane" bit inferred from them is exact
  // only by luck of implication direction. The NEAR test is the same
  // comparison in both machines (vz < ZNEAR), so only that reason is
  // carried, in the otherwise-dead low bit of an invalid cache word.
  wire f_allnear = !pa[48] && !pb[48] && !pc[48]
                &&  pa[0]  &&  pb[0]  &&  pc[0];
  // THE CLIP TRIGGER, and it is exactly the law's: a face is cut when any
  // vertex failed to project, which is the same test that used to drop it.
  // ...minus the ones the clipper would only empty. Those fall through to
  // f_reject below, which already writes their empty bin entry.
  // ...AND NOT IN AN ORTHOGRAPHIC VIEW (spec.CAM_ORTHO): the clipper's
  // planes are a frustum's. Such a face takes the path it took before
  // there was a clipper -- f_reject, an empty bin entry, the next face.
  wire f_clip = idx_ok && (!pa[48] || !pb[48] || !pc[48]) && !f_allnear
                && !ortho;

  localparam [6:0]     // 7 bits since the bank: at [5:0] the new
                       // states 64.. truncated silently to S_IDLE and
                       // the frame wedged with no error anywhere
    S_IDLE = 0,  S_DLN_W = 1,  S_DLN = 2,   S_DLT_W = 3,  S_DLT = 4,
    S_DLE = 5,   S_CAM_W = 6,  S_CAM = 7,   S_CT1 = 8,    S_CT2 = 9,
    S_OLN_W = 10, S_OLN = 11,  S_OBJ_W = 12, S_OBJ = 13,  S_OT1 = 14,
    S_OT2 = 15,  S_HD_W = 16,  S_HD0 = 17,  S_HD1 = 18,   S_OCHK = 19,
    S_VW = 20,   S_VC = 21,    S_R1 = 22,   S_ADD = 23,   S_R2 = 24,
    S_NEAR = 25, S_PCX = 26,   S_DX = 27,   S_SX = 28,    S_PCY = 29,
    S_DY = 30,   S_SY = 31,    S_VST = 32,  S_VINV = 33,  S_FW = 34,
    S_F0 = 35,   S_F1 = 36,    S_FLA = 37,  S_FLB = 38,   S_FT = 39,
    S_FE = 40,   S_FN = 41,    S_ONXT = 42, S_FIN = 43,
    S_GZ = 44,   S_GP = 45,    S_GD = 46,   S_GQ = 47,   S_GN = 48,
    S_CP_W = 49, S_CP = 50,    S_CP1 = 51,  S_CP2 = 52,
    S_OT2B = 53, S_OT3 = 54,   S_OT4 = 55,  S_OT5 = 56,   S_OT6 = 57,
    S_RR = 58,   S_RP = 59,    S_R2B = 60,  S_DW = 61,
    S_LN1 = 100, S_LN2 = 101,  S_LN3 = 102,
    S_TW = 62,   S_TM = 63,
    // the 6-bit state register was exactly full at S_TM; the bank needs
    // five more (one fetch chain, one rotation) so it is 7 bits now
    S_CR_W = 64, S_CR = 65,   S_CR1 = 66,  S_CR2 = 67,  S_R2C = 68,
    // 69, not 64: 64 is S_CR_W. The list is not in numeric order
    // and a value picked without reading all of it collides in
    // silence -- the frame simply wedges, exactly as the note at
    // the top of this block says it did before.
    S_GN2 = 69,
    // THE CLIPPER. 70..87, and the highest previously used was 69 -- read
    // the whole list before picking, because a collision here does not
    // error, it wedges the frame in silence (S_TM = 63 and CAM_ROLL both
    // taught this).  st is 7 bits, so 127 is the ceiling.
    S_CLC = 70,   S_CLXA = 71,  S_CLXB = 72,  S_CLST = 73,
    S_CLP = 74,   S_CLD1 = 75,  S_CLD2 = 76,  S_CLE = 77,
    S_CLX0 = 78,  S_CLM0 = 79,  S_CLM = 80,   S_CLV0 = 81,
    S_CLDV = 82,  S_CLXS = 83,  S_CLN = 84,   S_CLPR = 85,
    S_CLPN = 86,  S_CLFA = 87,  S_CLFB = 88,  S_CLFC = 89,
    S_CLFD = 90,  S_CLFT = 91,  S_CLNX = 92,  S_CLDN = 93,
    // ...and the states that serialise the polygon reads through cl_ri
    S_CLE0 = 94,  S_CLE1 = 95,  S_CLE2 = 96,  S_CLPR0 = 97,
    // vertex c registered (build 101): 98 and 99, the highest so far
    S_FT2 = 98,   S_CLFT2 = 99,
    // F50_PARTS: 110..119 (100..102 are the light table's, and S_PAGE = 103 is declared apart, further down:
    // 103 here sent every part into the page state, drawing nothing)
    S_PT1 = 110,  S_PT2 = 111,  S_PT3 = 112,  S_PT4 = 113,  S_PT5 = 114,
    S_PT6 = 115,  S_PA = 116,   S_PRR = 117,  S_PRP = 118,  S_PR1 = 119,
    S_FREC_W = 120, S_FREC = 121,   // F50_FARLIST
    S_FG1 = 122, S_FG2 = 123, S_FG3 = 124, S_FG4 = 125,   // a figure's count and its records' address
    S_PT7 = 126, S_PT8 = 127;   // LAW57: a lit part's heading (st is 7 bits: the list is now full)
  reg [6:0] st;
  // 04. Entire integer DL box misses this band. The item still
  // consumes its PICK number, but never enters the triangle FIFO.
  wire signed [35:0] dl_lo = {23'd0,tile_y0,4'd0};
  wire signed [35:0] dl_end = {23'd0,tile_y1,4'd0};
  wire dl_miss = opt4 && (((ty0 < dl_lo) && (ty1 < dl_lo) && (ty2 < dl_lo)) ||
                           ((ty0 > dl_end) && (ty1 > dl_end) && (ty2 > dl_end)));
  // 06. Exact identity in the machine's Q14 rotation units.
  wire model_id = opt6 && s_r==0 && s_p==0 && s_o==0 &&
                   c_r==16'sd16384 && c_p==16'sd16384 && c_o==16'sd16384 && !partf;
  wire view_id = opt6 && s_c==0 && s_cp==0 && s_cr==0 &&
                  c_c==16'sd16384 && c_cp==16'sd16384 && c_cr==16'sd16384;
  // F53. Exact Q14 identities only. Every retained multiply still truncates separately.
`ifdef FIT_NO_MODEL
  wire f53_yaw_only = 1'b0;
`else
  wire f53_yaw_only = s_r==0 && c_r==16'sd16384 && s_p==0 && c_p==16'sd16384;
`endif
`ifdef FIT_NO_VIEW
  wire f53_nobank = 1'b0;
`else
  wire f53_nobank = s_cr==0 && c_cr==16'sd16384;
`endif
`ifdef FIT_NO_VIEW
  wire f53_nopan = 1'b0;
`else
  wire f53_nopan = s_c==0 && c_c==16'sd16384;
`endif
  // The prototype is valid only this frame. Every projected vertex
  // must be exactly divisible, share one dyadic divisor, be valid,
  // and fall in [0,512) pixels. Restrict translation to [-512,512)
  // pixels. Thus every translated vertex stays inside the guard and
  // truncation commutes with translation even across zero.
  reg proto;
  reg [13:0] proto_mb;
  reg [31:0] proto_x,proto_y,proto_z,proto_den;
  reg [12:0] proto_lo,proto_hi;
  reg [2:0] proto_mode;
  wire [31:0] unit_mask = (proto_den >> 12) - 32'd1;
  wire signed [31:0] mx = dxr - proto_x;
  wire signed [31:0] my = proto_y - dyr;
  wire signed [31:0] txd = mx >>> (proto_den[16] ? 4 : proto_den[17] ? 5 :
                                    proto_den[18] ? 6 : proto_den[19] ? 7 : 8);
  wire signed [31:0] tyd = my >>> (proto_den[16] ? 4 : proto_den[17] ? 5 :
                                    proto_den[18] ? 6 : proto_den[19] ? 7 : 8);
  wire can_inst = 1'b0 && proto && o != 0 && !cartf && mb_s[13:0] == proto_mb &&
                  model_id && dzr == proto_z && {litf,gour,texf} == proto_mode &&
                  (((mx|my)&unit_mask)==0) &&
                  (txd[31:13]=={19{txd[13]}}) && (tyd[31:13]=={19{tyd[13]}});
  reg [15:0] ix,iy;
  wire [71:0] shifted_v = {vc_q[71:48], vc_q[47:32]+ix, vc_q[31:16]+iy, vc_q[15:0]};
  wire signed [15:0] iylo = {3'd0,proto_lo} + tyd[15:0];
  wire signed [15:0] iyhi = {3'd0,proto_hi} + tyd[15:0];
  // THE METER. S_DLE and S_FE are the only two states that hold a finished
  // triangle waiting on tri_rdy, so "active but not in one of those" is
  // the sequencer doing its own work and nothing else's.
  assign m_skp = (st == S_F0) && fb_skip;
  assign m_act = (st != S_IDLE);
  // A7 | count[7:0] | first 1024-word slot[13:0] (bit 14 selects yaw headers).
  // A page header supplies mask, nf, nv. Plates have priority.
  // Page payload excludes the two local count words, which are synthesized.
  localparam S_PAGE=103;
  localparam P_OFF=0,P_HEADER=1,P_META=2,P_READ=3,P_BODY=4,P_READY=5,P_REC=6,P_RECB=7;
  reg [2:0] loader;
  reg [13:0] slot;
  reg [7:0] remaining;
  reg [8:0] pn,pf,active_n,active_f;
  reg [10:0] words;
  reg [9:0] pos;
  // Bit 14 opts into 32 headers per page. The first remains at 0,
  // the others descend from 1023, leaving payload 1..992 contiguous.
  reg mask_ok, atlas;
  reg [4:0] sector;
  reg wrbank, rdbank, omit, streaming, mapped;
  assign page_we = loader==P_BODY && vg_ack;
  assign page_map = mapped;
  // Rotate writes within each bank. Count words at logical 0 and 1
  // are synthesized. Logical 1024 reads physical 0, not a count.
`ifdef Z30_OLD_ADDR
  assign page_wa = {wrbank,pos};
`else
  assign page_wa = {wrbank,(pos + 10'd2)};
`endif
  assign page_ra = {rdbank,offset};
`ifdef Z30_OLD_ADDR
  wire [9:0] offset = rd_addr[9:0] - 10'd2;
`else
  wire [9:0] offset = rd_addr[9:0];
`endif
`ifdef Z30_ADDR_HDR
  reg [1:0] hdr_q;
  always @(posedge clk) begin
    hdr_q <= rd_addr == 0 ? 1 : rd_addr == 1 ? 2 : 0;
  end
`else
  // Only these two states consume synthetic headers. Address zero
  // alone is insufficient because page data may wrap within the bank.
  wire [1:0] hdr_q = {st==S_OCHK,st==S_HD0};
`endif
  wire [31:0] local_word = hdr_q==1 ? {23'd0,active_n} :
                           hdr_q==2 ? {23'd0,active_f} : page_q;
  assign rd_data = mapped ? local_word : base_data;
  assign rd_dmem = mapped ? local_word : base_dmem;
  wire [8:0] hn=vg_data[8:0], hf=vg_data[17:9];
  wire [11:0] payload = {1'b0,hn,2'b0} - ((gour||texf) ? 12'd0 : {3'd0,hn}) + {2'd0,hf,1'b0};
  wire [8:0] bands = vg_data[26:18];
  // A8 trusted track: count[23:19], pose[18:14], slot[13:0].
// LAW57_PLAIN: A PAGE RUN IS ONLY WHAT zeta/spec.py SAYS IT IS (PAGE_TAG). The 0xA8 trusted track, the yaw headers (bit 14),
// the every-height masks (bit 15) and the header's band bits read as a mask under a certified pose were experiments the law
// never took: it refuses the first three and does not read the fourth. With the switch the chip refuses and ignores them
// too, and the logic that served them is gone. (The measured masks of F52 are the machine's own and stay.)
`ifdef LAW57_PLAIN
  wire track = 1'b0;
  wire plain_ok = mb_s[15:14]==2'b00;
`else
  wire plain_ok = 1'b1;
`ifdef Z30_NO_TRACK
  wire track = 1'b0;
`else
  wire track = mb_s[31:24]==8'hA8;
`endif
`endif
  wire [7:0] page_count = track ? {3'd0,mb_s[23:19]} : mb_s[23:16];
  wire [14:0] slot_end = {1'b0,mb_s[13:0]} + {7'd0,page_count};
  // Experimental format. Stock builds keep the original invalid pointer behavior.
`ifdef ZETA_VIRTUAL
  wire want_page = st==S_OT1 && vg_allow && !cartf &&
`ifdef Z128_NO_MULTI
                   n_ol==1 &&
`endif
`ifdef Z128_NO_WINDOW
                   !mb_s[15] &&
`endif
                   ((mb_s[31:24]==8'hA7 && !mb_s[23] && plain_ok) || track) &&
                   page_count!=0 && slot_end<=16384;
  wire launch = want_page && vg_turn;
`else
  wire want_page=1'b0, launch=1'b0;
`endif
  // F31. Track page occurrences, never physical slots: two instances
  // may share the same bytes and project to different rows. The loader
  // can run one page ahead. Only a consumed page advances the ordinal.
`ifdef Z31_NO_SPAN
  wire measured_miss = 1'b0;
`else
`ifdef F46_FBINS
  localparam SPW = VAW + 8 + FAW + 1;
`else
  localparam SPW = VAW + 8;
`endif
  // 512 x 20 fits one M10K. The upper twelve bits encode either
  // a valid base (<3832) or all ones. Never trust a masked entry.
`ifdef F51_SUFFIX
  // One additional high bit per occurrence. Keep all old field offsets.
  reg f51_clip;
  always @(posedge clk)
    if (!rst_n || (st==S_PAGE && loader==P_READY)) f51_clip<=0;
    else if (streaming && st==S_FT2 && f_clip) f51_clip<=1;
  (* ramstyle = "M10K, no_rw_check" *) reg [SPW:0] spans [0:511];
`else
  (* ramstyle = "M10K, no_rw_check" *) reg [SPW-1:0] spans [0:511];
`endif
  // ONE COUNTER. While page k is drawn, ordinal is k + 1 and stays so: page k's
  // entry is written at k + 1, and page k is asked about, before it is consumed,
  // at ordinal + 1 -- the same cell. It stops at 513, a value no page of the
  // table has: stopped at 512 with the drawing index held at 511, page 513
  // wrote its rows over page 512's (experiments/frontier31/overflow512.py).
  wire f57_drop;
  reg [9:0] ordinal;
  wire [9:0] ordinal1 = ordinal + 10'd1;
  wire       past = ordinal[9] && ordinal[0];
`ifdef F51_SUFFIX
  reg [SPW:0] span_q;
`else
  reg [SPW-1:0] span_q;
`endif
`ifdef F46_FBINS
  wire [FAW-1:0] span_fbase = span_q[VAW+8+FAW-1:VAW+8];
  wire           span_fok   = span_q[VAW+8+FAW];
  wire publish_f = fb_ok && o_hi >= TH[8:0];
`endif
  wire [VAW-1:0] span_base = span_q[VAW+7:8];
  wire publish_v = vb_ok && o_hi >= TH[8:0];
`ifdef F52_MASK
  // Replace the two span nibbles. Bit k-1 covers late band k.
  reg [7:0] f52_hits;
  wire f52_take = (st==S_FT2 && !f_clip && !f_reject) ||
                 (st==S_CLFT2 && !cull_box && !(oflags[0] && (area[36] || area==0)));
  genvar f52_k;
  generate for (f52_k=0; f52_k<8; f52_k=f52_k+1) begin : g_f52
    always @(posedge clk)
      if (!rst_n || (st==S_PAGE && loader==P_READY)) f52_hits[f52_k]<=0;
      else if (first_pass && streaming && f52_take &&
               fy_lo < (f52_k+2)*32 && fy_hi >= (f52_k+1)*32)
        f52_hits[f52_k]<=1;
  end endgenerate
  wire [7:0] f52_rows = f52_hits;
  wire [2:0] f52_index = tile_y0[7:5]-3'd1;
  wire [7:0] f52_read = span_q[7:0];
`else
  wire [7:0] f52_rows = {o_lo[8:5],o_hi[8:5]};
`endif
  always @(posedge clk) begin
    if (!rst_n || (st==S_IDLE && start)) ordinal<=0;
    else if (st==S_FREC && f57_drop) ordinal<=ordinal1;
    else if (st==S_PAGE && loader==P_READY && !past) ordinal<=ordinal1;
    // The next header always has a request cycle before P_META.
    span_q<=spans[ordinal1[8:0]];
    if (first_pass && streaming && st==S_ONXT && !past)
`ifdef F46_FBINS
      spans[ordinal[8:0]]<={
`ifdef F51_SUFFIX
        f51_clip,
`endif
        publish_f, fb_base, publish_v ? vb_base : {VAW{1'b1}},f52_rows};
`else
      spans[ordinal[8:0]]<={publish_v ? vb_base : {VAW{1'b1}},o_lo[8:5],o_hi[8:5]};
`endif
  end
  // Invalid headers never use the entry. A masked stream keeps its
  // established masks on every pass. Remaining pages walk on overflow.
  wire row_miss =
`ifdef F52_MASK
      (tile_y0[8:5]>=1 && tile_y0[8:5]<=8 && !f52_read[f52_index]);
`else
      (tile_y0[8:5]<span_q[7:4] || tile_y0[8:5]>span_q[3:0]);
`endif
  wire measured_miss = !first_pass && !ordinal[9] && !mask_ok && row_miss;
`endif
`ifdef Z31_NO_SPAN
  wire [VAW-1:0] span_base = {VAW{1'b1}};
  wire past = 1'b1;
  wire [9:0] ordinal = 10'd513;
`endif
`ifdef Z32_NO_KEEP
  wire keep_pages = 1'b0;
`else
  wire keep_pages = 1'b1;
`endif
`ifdef F51_TRACE
  // synthesis translate_off
  integer f51_frame;
  always @(posedge clk) begin
    if (!rst_n) f51_frame <= 0;
    else if (start && first_pass) f51_frame <= f51_frame+1;
    if (rst_n && loader==P_READ)
      $display("F51,%0d,%0d,%0d,%0d,%0d,%0d,%0d",f51_frame,tile_y0[8:5],ordinal,slot,pn,pos,words);
  end
  // synthesis translate_on
`endif
`ifdef F52_TRACE
  // synthesis translate_off
  integer f52_frame, f52_visit;
  reg f52_pending, f52_short;
  reg [10:0] f52_len;
  reg [9:0] f52_offset;
  always @(posedge clk) begin
    if (!rst_n) begin
      f52_frame<=0; f52_visit<=0; f52_pending<=0; f52_short<=0;
    end else begin
      if (start) begin
        f52_visit<=0;
        if (first_pass) f52_frame<=f52_frame+1;
      end
      if (loader==P_READ) begin
        f52_pending<=pos!=0; f52_len<=words; f52_offset<=pos;
        if (pos!=0 && (first_pass || ordinal[9] || mask_ok || pos!=3*pn))
          $fatal(1,"F52 bad short burst");
      end
      if (st==S_PAGE && loader==P_READY) begin
        $display("Z52,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",f52_frame,tile_y0[8:5],f52_visit,slot,pn,pf,omit,mask_ok,ordinal);
        if (!omit) $display("Z52B,%0d,%0d,%0d,%0d,%0d",f52_frame,tile_y0[8:5],f52_visit,f52_offset,f52_len);
        f52_visit<=f52_visit+1;
        f52_short<=!omit && f52_pending;
      end
      if (streaming && f52_short && (st==S_VW || (st==S_FT2 && f_clip)))
        $fatal(1,"F52 XYZ needed after shortened burst");
      if (streaming && first_pass && st==S_FT2 && f_clip)
        $display("Z52C,%0d,%0d",f52_frame,f52_visit-1);
      if (streaming && first_pass && ((st==S_FT2 && !f_clip && !f_reject) ||
          (st==S_CLFT2 && !cull_box && !(oflags[0] && (area[36] || area==0)))))
        $display("Z52R,%0d,%0d,%0d,%0d",f52_frame,f52_visit-1,fy_lo,fy_hi);
      if (streaming && st==S_ONXT && first_pass)
        $display("Z52A,%0d,%0d,%0d,%0d,%0d",f52_frame,f52_visit-1,publish_v,publish_f,f52_rows);
    end
  end
  // synthesis translate_on
`endif
  // F57. A one-page far part can retire before its record request.
  // Row 510 is outside the 288-row display. q_onf holds its face count.
  reg f57_single;
  wire f57_tag = ob_lo==9'd510 && ob_hi==0;
  assign f57_drop = !first_pass && f57_tag && !ordinal[9] && row_miss;
  wire rec_skip = !first_pass && (f57_tag ? f57_drop : !band_hit);
  wire rec_start = st==S_FREC && loader==P_OFF && vg_allow && vg_turn && !rec_skip;
  wire rec_done = st==S_FREC && loader==P_RECB && vg_ack && ci==3'd5;
  assign vg_req = loader==P_HEADER || loader==P_READ || loader==P_REC;
  wire [9:0] header_offset = 10'd0 - {5'd0,sector};
`ifdef F51_SUFFIX
  // Only for the F49-all configuration (F46_FBINS, spans and keep enabled).
  wire f51_ok = !first_pass && !ordinal[9] && !mask_ok && keep_pages &&
                !(&span_base) && !span_q[SPW];
  wire [9:0] f51_xyz = f51_ok ? ({hn,1'b0}+{1'b0,hn}) : 10'd0;
  // pos is the logical payload offset. Preserve the original bank rotation.
  assign vg_addr = loader==P_REC ? fl_addr : {slot,loader==P_READ ? pos+10'd1 : header_offset};
`else
  assign vg_addr = loader==P_REC ? fl_addr : {slot,loader==P_READ ? 10'd1 : header_offset};
`endif
  assign vg_len = loader==P_REC ? 13'd6 : loader==P_HEADER ? 13'd1 : {2'd0,words};
  always @(posedge clk)
    if (!rst_n) loader<=P_OFF;
    else if (launch) begin
      // A7: the fast mask is certified for the asset at Y=0, Z=4 in the
      // default camera. Bit 15 requires masks covering every relative Y
      // from -8192 through 8191. Other poses fetch all valid pages.
`ifdef LAW57_PLAIN
      atlas<=1'b0; sector<=5'd0; mask_ok<=1'b0;
`else
      atlas<=track || mb_s[14];
      sector<=track ? mb_s[18:14] : (mb_s[14] ? oyaw[9:5] : 5'd0);
      mask_ok<=track ? (mb_s[18:14]!=0 && !view_on && !ortho) :
               view_id && !view_on && !ortho && (mb_s[14] || oyaw==0) && opit==0 &&
               orol==0 && (mb_s[15] ? (dyr[31:13]=={19{dyr[13]}}) : oy==cy)
               && dzr==32'sd262144;
`endif
      slot<=mb_s[13:0]; remaining<=page_count; wrbank<=0; loader<=P_HEADER;
    end else case(loader)
      P_OFF: if (rec_start) loader<=P_REC;
      P_REC: loader<=P_RECB;
      P_RECB: if (rec_done) loader<=P_OFF;
      P_HEADER: loader<=P_META;
      P_META: if (vg_ack) begin
`ifdef F51_SUFFIX
        pn<=hn; pf<=hf; words<=payload[10:0]-{1'b0,f51_xyz}; pos<=f51_xyz;
`else
        pn<=hn; pf<=hf; words<=payload[10:0]; pos<=0;
`endif
        if (hn==0 || hn>256 || hf==0 || payload>(atlas ? 992 : 1023) || measured_miss || (mask_ok && !bands[tile_y0[8:5]])) begin
          omit<=1; loader<=P_READY;
        end else begin omit<=0; loader<=P_READ; end
      end
      P_READ: loader<=P_BODY;
      P_BODY: if (vg_ack) begin
        pos<=pos+1'b1;
`ifdef F51_SUFFIX
        words<=words-11'd1;
        if (words==11'd1) loader<=P_READY;
`else
        if ({1'b0,pos}+11'd1==words) loader<=P_READY;
`endif
      end
      P_READY: if (st==S_PAGE) begin
        if (!omit) begin rdbank<=wrbank; wrbank<=!wrbank; active_n<=pn; active_f<=pf; end
        remaining<=remaining-1'b1; slot<=slot+1'b1;
        loader<=remaining==1 ? P_OFF : P_HEADER;
      end
      default: ;
    endcase

  assign m_blk = ((st == S_DLE && !dl_miss) || (st == S_FE)) && !tri_rdy;

  always @(posedge clk) begin
    done <= 1'b0;
    tri_go <= 1'b0;
    seq_item <= 1'b0;
    seq_skip <= 1'b0;
    vc_we <= 1'b0;
    fb_we <= 1'b0;
    or_we <= 1'b0;
    if (!rst_n) begin           // (m_act/m_blk are assigned below the case)
      mapped <= 0; streaming <= 0;
      rd_cart <= 1'b0;
      rph <= 1'b0;
      st <= S_IDLE;
      cl_on <= 1'b0; cl_xf <= 1'b0; cl_prj <= 1'b0;
    end
    else case (st)
      // the clipper's three "chain on loan" flags are cleared at every band
      // start as well as at reset: a flag surviving a wedged frame would
      // route the NEXT frame's ordinary vertices into the clipper's states
      S_IDLE: if (start) begin
        rd_cart <= 1'b0;
        rd_addr <= DL_BASE[13:0];
        cl_on <= 1'b0; cl_xf <= 1'b0; cl_prj <= 1'b0;
        st <= S_DLN_W;
      end else if (lg_req) begin        // THE LEASE: the cache's ports are the VM's while nothing else is here
        vc_ra <= lg_a; vc_wa <= lg_a;
        vc_wd <= {40'd0, lg_wd}; vc_we <= lg_wr;
      end

      // ---- display list: n, then 7 words per triangle -------------------
      S_DLN_W: st <= S_DLN;
      S_DLN: begin
        n_dl <= (rd_data > DL_MAX) ? DL_MAX[8:0] : rd_data[8:0];
        t <= 0; wi <= 0; ci <= 0;
        dl_a <= DL_BASE[13:0] + 1'b1;
        rd_addr <= (rd_dmem == 0) ? CAM_X[13:0] : DL_BASE[13:0] + 1'b1;   // DMEM's word: rd_cart is down here
        st <= (rd_data == 0) ? S_CAM_W : S_DLT_W;
      end
      S_DLT_W: begin // 05. Issue word two while the first read returns.
        if (opt5 && (1'b1)) rd_addr <= rd_addr + 1'b1;
        st <= S_DLT;
      end
      S_DLT: begin                    // x0 y0 x1 y1 x2 y2 rgb
        case (wi)
          3'd0: tx0 <= {rd_data, 4'b0};  3'd1: ty0 <= {rd_data, 4'b0};
          3'd2: tx1 <= {rd_data, 4'b0};  3'd3: ty1 <= {rd_data, 4'b0};
          3'd4: tx2 <= {rd_data, 4'b0};  3'd5: ty2 <= {rd_data, 4'b0};
          default: begin
            tc0 <= {12'd0, rd_data[23:19], 12'd0, rd_data[15:11],
                    12'd0, rd_data[7:3]};
            tcxr <= 26'sd0; tcyr <= 26'sd0;
            tcxg <= 26'sd0; tcyg <= 26'sd0;
            tcxb <= 26'sd0; tcyb <= 26'sd0;
            tz0 <= 16'd0; tzx <= 26'sd0; tzy <= 26'sd0;
            t_tex <= 1'b0; t_tinton <= 1'b0; t_span <= 1'b0; t_wrap <= 1'b0; t_join <= 1'b0;
            t_otint <= 1'b0; t_oid <= 14'd0;
            t_blend <= 1'b0; t_alpha <= 5'd0; t_page <= 5'd0;
            t_add <= 1'b0;
          end
        endcase
        if (wi == 6) begin seq_item <= 1'b1; st <= S_DLE; end
        else begin
          wi <= wi + 1'b1; rd_addr <= rd_addr + 1'b1; st <= opt5 ? S_DLT : S_DLT_W;
        end
      end
      S_DLE: if (tri_rdy || dl_miss) begin
        tri_go <= !dl_miss;
        t <= t + 1'b1; wi <= 0; ci <= 0;
        dl_a <= dl_a + DL_STRIDE[13:0];
        if (t + 1'b1 == n_dl) begin
          rd_addr <= CAM_X[13:0]; st <= S_CAM_W;
        end else begin
          rd_addr <= dl_a + DL_STRIDE[13:0]; st <= S_DLT_W;
        end
      end

      // ---- camera: cells 8..11, then its two trig values ----------------
      S_CAM_W: st <= S_CAM;
      S_CAM: begin
        case (ci)
          3'd0: cx <= rd_data;
          3'd1: cy <= rd_data;
          3'd2: cz <= rd_data;
          default: ;                  // ci==3 is the yaw word, taken below
        endcase
        if (ci == 3) begin areg <= 10'd0 - rd_data[9:0]; st <= S_CT1; end
        else begin ci <= ci + 1'b1; rd_addr <= rd_addr + 1'b1; st <= S_CAM_W;
        end
      end
      S_CT1: begin s_c <= aval; areg <= areg + 10'd256; st <= S_CT2; end
      S_CT2: begin c_c <= aval; rd_addr <= CAM_PITCH[13:0]; st <= S_CP_W; end
      S_CP_W: st <= S_CP;
      S_CP: begin areg <= 10'd0 - rd_data[9:0]; st <= S_CP1; end
      S_CP1: begin s_cp <= aval; areg <= areg + 10'd256; st <= S_CP2; end
      S_CP2: begin c_cp <= aval; rd_addr <= CAM_ROLL[13:0]; st <= S_CR_W; end
      S_CR_W: st <= S_CR;
      S_CR: begin areg <= 10'd0 - rd_data[9:0]; st <= S_CR1; end
      S_CR1: begin s_cr <= aval; areg <= areg + 10'd256; st <= S_CR2; end
      S_CR2: begin c_cr <= aval; rd_addr <= ol_base; st <= S_OLN_W; end
      S_OLN_W: st <= S_OLN;
      S_OLN: begin
        if (first_pass) proto <= 0;
        n_ol <= ol_long ? ((rd_data > OLX_MAX) ? OLX_MAX[9:0] : rd_data[9:0])
                        : ((rd_data > OL_MAX)  ? OL_MAX[9:0]  : rd_data[9:0]);
        o <= 0; ci <= 0; vb_base <= 12'd0; vb_ok <= 1'b0;
`ifdef F50_PARTS
        if (first_pass) parts_seen <= 1'b0;
`ifdef LAW57
        body_ok <= 1'b0; pcount <= 8'd0;
`endif
        fl_left <= 8'd0; od <= 10'd0; ofar <= 7'd0; cur_far <= 1'b0; pa_done <= 1'b0;
`endif
        fb_base <= 12'd0; fb_ok <= 1'b0;
        obase <= ol_base + 1'b1;
        rd_addr <= ol_base + 1'b1;
        st <= (rd_data == 0) ? S_FIN : S_OBJ_W;
      end

      // ---- one object: 6 words, validation, trig, mesh header -----------
      S_OBJ_W: begin // 05. Issue word two while the first read returns.
        if (opt5 && (1'b1)) rd_addr <= rd_addr + 1'b1;
        st <= S_OBJ;
      end
      // S_OBJ_W clocked orec. Later bands can retire a miss now.
      S_OBJ:
`ifndef Z128_NO_EARLY
`ifdef F50_PARTS
        // (a frame with parts reads every record whole in every band: a part needs its body's place and turns even
        // where the body itself is passed over. The same skip, five reads later.)
        if (!first_pass && !band_hit && (parts_seen ? ci==5 : ci==0) && !(ci==5 && fig_now)) begin
          if (ci==5 && !part_now) begin
`ifdef FIT_HOLD
            dxr<=dx_w; dyr<=dy_w; dzr<=dz_w;
`endif
            pox<=ox; poy<=oy; poz<=oz; pyaw<=oyaw; ppit<=opit; prol<=orol; po<=o; end
`ifdef LAW57
          if (ci==5 && !part_now) body_ok <= 1'b1;
          if (ci==5 && part_now && (body_ok || !LB) && !part_full) pcount <= pcount + 1'b1;
`endif
`else
        if (!first_pass && ci==0 && !band_hit) begin
`endif
          vb_ok<=0; fb_ok<=0;
          seq_skip<=1; seq_skip_n<=q_onf;
          st<=S_ONXT;
        end else
`endif
        begin
        case (ci)
          3'd0: mb_s <= rd_data;  3'd1: ox <= rd_data;
          3'd2: oy <= rd_data;    3'd3: oz <= rd_data;
          3'd4: begin
            oyaw <= rd_data[9:0];
            opit <= rd_data[19:10];
            orol <= rd_data[29:20];
            osel <= rd_data[31:30];
          end
          default: oflags <= rd_data;
        endcase
        if (ci == 5) begin
`ifdef F50_DEBUG
          if (o<5) $fdisplay(32'h80000002, "OBJ o=%0d fp=%0d part=%0d hit=%0d seen=%0d rd=%0h", o, first_pass, part_now, band_hit, parts_seen, rd_data);
`endif
`ifdef F50_PARTS
`ifdef FIT_HOLD
          if (!part_now)
`endif
          begin dxr <= dx_w; dyr <= dy_w; dzr <= dz_w; end
          if (part_now) parts_seen <= 1'b1;
          else begin pox<=ox; poy<=oy; poz<=oz; pyaw<=oyaw; ppit<=opit; prol<=orol; po<=o; end
`else
          dxr <= ox - cx; dyr <= oy - cy; dzr <= oz - cz;
`endif
          o_lo <= 9'd511; o_hi <= 9'd0;   // empty: lo > hi, so a object
          st <= S_OT1;                    // that draws nothing is skipped
`ifdef F50_PARTS
          if (part_now) begin areg <= pyaw; st <= S_PT1; end   // the body's six trig values first
          if (fig_now) begin rd_addr <= mb_s[13:0]; st <= S_FG1; end
`ifdef LAW58
          if (fig_now) begin flk_t <= rd_data[6]; flk_e <= rd_data[7]; flk_m <= (rd_data[9:8] != 2'd0); end
`endif
`ifdef LAW57
          if (!part_now) body_ok <= 1'b1;
          if (part_now) begin
            if ((LB && !body_ok) || part_full) begin     // no body before it, or no place left: nothing, as an object the machine refuses
              vb_ok <= 1'b0; fb_ok <= 1'b0; if (first_pass) onf_c <= 11'd0; st <= S_ONXT;
            end else pcount <= pcount + 1'b1;
          end
`endif
`endif
        end else begin
          ci <= ci + 1'b1; rd_addr <= rd_addr + 1'b1; st <= opt5 ? S_OBJ : S_OBJ_W;
        end
      end
`ifdef F50_PARTS
      S_FG1: st <= S_FG2;
      S_FG2: begin fl_left <= rd_data[7:0]; rd_addr <= mb_s[13:0] + 1'b1; st <= S_FG3; end
      S_FG3: st <= S_FG4;
      S_FG4: begin                      // (it draws nothing and claims nothing, as an object the machine refuses)
        fl_addr <= rd_data[23:0]; vb_ok <= 1'b0; fb_ok <= 1'b0;
        if (first_pass) onf_c <= 11'd0;
        st <= S_ONXT;
      end
      S_FREC_W: st <= S_FREC;
      S_FREC:
        if (rec_skip) begin         // a later band it cannot reach: passed over, not fetched
          vb_ok<=0; fb_ok<=0; seq_skip<=1; seq_skip_n<=q_onf;
          fl_left <= fl_left - 1'b1; fl_addr <= fl_addr + 24'd6; st<=S_ONXT;
        end else if (loader==P_RECB && vg_ack) begin
          case (ci)
            3'd0: mb_s <= vg_data;  3'd1: ox <= vg_data;
            3'd2: oy <= vg_data;    3'd3: oz <= vg_data;
`ifdef LAW58
            // (LAW58's three pieces, each of which a pricing fit can leave out: LAW58_NOTINT, _NOEDGE, _NOMAT)
            3'd4: begin oyaw <= vg_data[9:0]; opit <= vg_data[19:10]; orol <= vg_data[29:20];
`ifdef LAW58_NOEDGE
              osel <= vg_data[31:30];
`else
              if (!flk_e) osel <= vg_data[31:30];
`endif
            end
            default: begin
`ifdef LAW58_NOTINT
              oflags[31:17] <= vg_data[31:17]; oflags[6] <= vg_data[6];
`else
              if (!flk_t) oflags[31:17] <= vg_data[31:17];
              oflags[6] <= vg_data[6] | flk_t;
`endif
              oflags[16:10] <= vg_data[16:10];
`ifdef LAW58_NOMAT
              oflags[9:8] <= vg_data[9:8];
`else
              if (!flk_m) oflags[9:8] <= vg_data[9:8];
`endif
`ifdef LAW58_NOEDGE
              oflags[7] <= vg_data[7];
`else
              oflags[7] <= vg_data[7] | flk_e;
`endif
              oflags[5:0] <= vg_data[5:0];
            end
`else
            3'd4: begin oyaw <= vg_data[9:0]; opit <= vg_data[19:10]; orol <= vg_data[29:20]; osel <= vg_data[31:30]; end
            default: oflags <= vg_data;
`endif
          endcase
          if (ci == 5) begin
            fl_left <= fl_left - 1'b1; fl_addr <= fl_addr + 24'd6;
            o_lo <= 9'd511; o_hi <= 9'd0;
`ifndef FIT_HOLD
            dxr <= dx_w; dyr <= dy_w; dzr <= dz_w;
`endif
            if (fl_part) begin parts_seen <= 1'b1; areg <= pyaw; st <= S_PT1; end
`ifdef LAW57_REC
            else begin vb_ok <= 1'b0; fb_ok <= 1'b0; if (first_pass) onf_c <= 11'd0; st <= S_ONXT; end   // a figure's record that is no part
`else
            else st <= S_OT1;
`endif
          end else ci <= ci + 1'b1;
        end
`endif
      S_OT1: begin
        areg <= oyaw;
`ifdef F50_DEBUG
        if (first_pass && o>=1 && o<4) $fdisplay(32'h80000002, "OT1 o=%0d mb=%0h want=%0d launch=%0d fl=%0h", o, mb_s, want_page, launch, oflags);
`endif
        // THE SKIP: a later band that this object's measured span cannot
        // reach costs one state instead of a full mesh walk.
        if (want_page && !vg_turn) st<=S_OT1;
        else if (launch) begin
          f57_single <= cur_far && partf && page_count==1 && !ordinal[9];
          streaming<=1; mb_s<=0; vb_ok<=0; fb_ok<=0; inst<=0; st<=S_PAGE;
        end else if (mb_s[31] || mb_s >= DMEM_WORDS - 2 || (cartf && !cm_ok)) begin
          vb_ok <= 1'b0;                          // (a cart mesh the loader
          // ...AND IT CLAIMS NO BINS. fb_ok was left as the object before
          // had it, so an object passed over here still moved the bin
          // cursor on by a face count that was not its own. Nothing
          // showed while the total stayed under the bins: at 4,096 cart
          // faces a mesh listed AFTER a refused one wrote its bins round
          // the end and onto the first object's (cartfaces.zol, 19 pixels).
          fb_ok <= 1'b0;
          if (first_pass) onf_c <= 11'd0;         // refused: gpu.py continues too)
          st <= S_ONXT;
        end else if (!first_pass && !band_hit) begin
          // nf is on rd_data THIS cycle, which is why the bump can be
          // local: the skip and the count it owes happen together
          vb_ok <= 1'b0;
          seq_skip <= 1'b1; seq_skip_n <= q_onf;
          st <= S_ONXT;
        end
        else begin
          // an admitted cart mesh: from here its mesh is the store's, read
          // as a DMEM mesh at address 0 would be
          if (cartf) begin mb_s <= 32'd0; rd_cart <= 1'b1; end
          st <= S_OT2;
        end
      end
      S_PAGE: begin
        if (loader==P_OFF) begin
          // The loader accounted for face IDs page by page. Force
          // an object-list visit in every later band, reusing no bins.
          mapped<=0; streaming<=0; vb_ok<=0; fb_ok<=0;
          o_lo<=0; o_hi<=ZH[8:0]-9'd1; onf_c<=0; oab_c<=0;
`ifndef F57_NO_DROP
          if (f57_single && !mask_ok && !omit) begin
            o_lo<=9'd510; o_hi<=0; onf_c<={2'b0,active_f};
          end
`endif
          st<=S_ONXT;
        end
        else if (loader==P_READY) begin
`ifdef F50_DEBUG
          if (first_pass && o>=1 && o<4) $fdisplay(32'h80000002, "PAGE o=%0d omit=%0d pn=%0d pf=%0d", o, omit, pn, pf);
`endif
          if (omit) begin seq_skip<=1; seq_skip_n<={2'd0,pf}; end
          else begin
            mapped<=1; areg<=oyaw; st<=S_OT2;
            // Sample before the ordinal advances to the prefetched page.
            if (!first_pass) begin
              vb_ok <= keep_pages && !mask_ok && !ordinal[9] && !(&span_base);
              vb_base <= span_base;
`ifdef F46_FBINS
              fb_base <= span_fbase; sfb_ok <= !mask_ok && !ordinal[9] && span_fok;
`endif
            end
          end
        end
      end
`ifdef LAW57_HEAD
      S_OT2: begin s_o <= aval; if (!(partf && litf)) pl_s <= aval; areg <= oyaw + 10'd256; st <= S_OT2B; end
      S_OT2B: begin c_o <= aval; if (!(partf && litf)) pl_c <= aval; areg <= opit; st <= S_OT3; end
`else
      S_OT2: begin s_o <= aval; areg <= oyaw + 10'd256; st <= S_OT2B; end
      S_OT2B: begin c_o <= aval; areg <= opit; st <= S_OT3; end
`endif
      S_OT3: begin s_p <= aval; areg <= opit + 10'd256; st <= S_OT4; end
      S_OT4: begin c_p <= aval; areg <= orol; st <= S_OT5; end
      S_OT5: begin s_r <= aval; areg <= orol + 10'd256; st <= S_OT6; end
`ifdef F50_PARTS
      S_OT6: begin
        c_r <= aval;
        rd_addr <= mb_s[13:0]; st <= S_HD_W;
      end
      S_PT1: begin
`ifdef F50_DEBUG
        if (first_pass && o<4) $fdisplay(32'h80000002, "PT1 o=%0d", o);
`endif
        ps_o <= aval; areg <= pyaw + 10'd256; st <= S_PT2; end
      S_PT2: begin pc_o <= aval; areg <= ppit; st <= S_PT3; end
      S_PT3: begin ps_p <= aval; areg <= ppit + 10'd256; st <= S_PT4; end
      S_PT4: begin pc_p <= aval; areg <= prol; st <= S_PT5; end
      S_PT5: begin ps_r <= aval; areg <= prol + 10'd256; st <= S_PT6; end
      S_PT6: begin
`ifdef F50_DEBUG
        if (first_pass && o<4) $fdisplay(32'h80000002, "PT6 o=%0d ps=%0d %0d %0d %0d %0d", o, ps_o, pc_o, ps_p, pc_p, ps_r);
`endif
        pc_r <= aval; st <= S_OT1;       // (before the page loader is asked: its timing from S_OT1 on is untouched)
`ifdef LAW57_HEAD
        if (litf) begin areg <= oyaw + pyaw; st <= S_PT7; end   // a lit part: its heading is its own yaw and its body's
`endif
      end
`ifdef LAW57_HEAD
      S_PT7: begin pl_s <= aval; areg <= oyaw + pyaw + 10'd256; st <= S_PT8; end
      S_PT8: begin pl_c <= aval; st <= S_OT1; end
`endif
`else
      S_OT6: begin c_r <= aval; rd_addr <= mb_s[13:0]; st <= S_HD_W; end
`endif
      S_HD_W: st <= S_HD0;
      S_HD0: begin
`ifdef Z32_WIDE
        nv <= rd_data;
`else
        nv <= {|rd_data[31:10],rd_data[9:0]};
`endif
        rd_addr <= mb_s[13:0] + 1'b1;
        st <= S_HD1;
      end
      S_HD1: st <= S_OCHK;
      S_OCHK: begin
        inst <= 0; ix <= 0; iy <= 0;
        hull_valid <= first_pass && !streaming;
`ifdef Z32_WIDE
        nf <= rd_data;
`else
        nf <= rd_data[10:0];
`endif
        // THE NEXT ADDRESS DOES NOT WAIT FOR THE VERDICT. Set inside the
        // tests below it hung off rd_data -- the cart store's RAM, its shifter
        // and a 32-bit compare -- and closed a loop round zmesh that was the
        // worst path of most failed fits. A refused object goes to S_ONXT,
        // which loads rd_addr itself, so what is put here is never read.
        rd_addr <= streaming ? ((!first_pass && vb_ok) ? w_fbase : 14'd2) :
                   (can_inst || (!first_pass && q_ocached)) ? w_fbase : mb_s[13:0] + 2'd2;
        if (nv > MESH_NV_MAX || rd_data > MESH_NF_MAX ||
            ({1'b0, mb_s[13:0]} + 15'd2 +
             {5'd0, nv[8:0], 1'b0} + {6'd0, nv[8:0]} +
             ((gour || texf) ? {6'd0, nv[8:0]} : 15'd0) +
             {4'd0, rd_data[9:0], 1'b0} > DMEM_WORDS[14:0]))
          begin
            vb_ok <= 1'b0;
            if (first_pass) onf_c <= 11'd0;        // the law skips it too
            st <= S_ONXT;
          end
        else begin
          if (first_pass) onf_c <= rd_data[10:0];
          if (!streaming && first_pass && o == 0 && !cartf && model_id && view_id &&
              !ortho && !view_on && nv != 0 && vb_fits) begin
            proto <= 1; proto_mb <= mb_s[13:0];
            proto_x <= dxr; proto_y <= dyr; proto_z <= dzr;
            proto_mode <= {litf,gour,texf};
            proto_lo <= 13'h1fff; proto_hi <= 0;
          end
          vbase <= mb_s[13:0] + 2'd2;
          cbase <= w_cbase;
          fbase <= w_fbase;
          vi <= 0; vi3 <= 0;
          if (streaming) begin
`ifdef F46_FBINS
            // band 0: bins if they fit (rd_data is nf this clock); later: what band 0 published for this page
            fb_ok <= first_pass ? (!mask_ok && !past && (({1'b0, fb_base} + {4'd0, rd_data[10:0]}) < FDEPTH[14:0]))
                                : sfb_ok;
            fb_ra <= fb_base;
`else
            fb_ok<=0;
`endif
            if (first_pass) vb_ok<=keep_pages && !mask_ok && !past && vb_fits;
            // Keep full page data available for clipping and attributes.
            if (!first_pass && vb_ok) begin
              fi<=0; faddr<=w_fbase; st<=S_FW;
            end else st<=S_VW;
          end else if (can_inst) begin
            inst <= 1; ix <= txd[15:0]; iy <= tyd[15:0];
            vb_ok <= 0; fb_ok <= 0; oab_c <= 0;
            fi <= 0; faddr <= w_fbase;
            if (first_pass && iylo >= 16'sd512 && iyhi < 16'sd4608 &&
                iylo[12:9] == iyhi[12:9] && TH == 32) begin
              o_lo <= iylo[12:4]; o_hi <= iyhi[12:4];
              seq_skip <= 1; seq_skip_n <= rd_data[10:0];
              st <= S_ONXT;
            end else st <= (rd_data == 0) ? S_ONXT : S_FW;
          end else if (first_pass) begin
            // BAND 0 TRANSFORMS, and records where it put the vertices so
            // the other bands can find them. An object that will not fit
            // the cache is marked uncached and works out of the scratch
            // slots -- re-transformed every band, exactly as before.
            oab_c <= {1'b0, fb_base[11:0], vb_fits, vb_base[11:0]}; oab_hi <= vb_base[VAW-1];
            vb_ok <= vb_fits;
            fb_ok <= 1'b0;                // (whether its bins fit: the next clock's to say, at S_VW)
            st <= (nv == 0) ? S_ONXT : S_VW;
          end else begin
            vb_base <= q_obase;
            vb_ok   <= q_ocached;
            fb_base <= q_fbase;
            fb_ok   <= q_fcached;
            fb_ra   <= q_fbase;           // face 0, ready at S_FW
            if (q_ocached) begin
              // ALREADY TRANSFORMED. Straight to the faces -- this jump
              // is the whole point of the buffer: it skips the projection
              // divide, ~34 cycles a vertex, for every band after the
              // first.
              fi <= 0; faddr <= w_fbase;
              st <= (rd_data == 0) ? S_ONXT : S_FW;
            end else begin
              st <= (nv == 0) ? S_ONXT : S_VW;
            end
          end
        end
      end

      // ---- one vertex: read, rotate, translate, rotate, project ---------
      S_VW: begin // 05. Issue word two while the first read returns.
        // DO THIS OBJECT'S BINS FIT -- BY ITS OWN FACES (build 128). It was asked at S_OCHK, in the clock that latches
        // nf: so by the count of the object BEFORE. A small one and then a big one, near 4,096 faces, was let in, ran
        // round the end and wrote its rows over the first object's (carts/witness/binlast.zol: 181 pixels on every
        // build from the bin's first to 127). nf is this object's from here on; a mesh with no vertices has no bins.
        if (first_pass && !streaming && vi == 0) begin fb_ok <= fb_fits; oab_c[25] <= fb_fits; end
        if (opt5 && (vi3==0)) rd_addr <= rd_addr + 1'b1;
        st <= S_VC;
      end
      S_VC: begin
        case (vi3)
          2'd0: vx <= rd_data;  2'd1: vy <= rd_data;
          2'd2: vz <= rd_data;
          // ---- spec.OBJ_LIT: A FOURTH READ, and only for a lit mesh.
          // The normal is not beside the position -- it is in the
          // per-vertex word block at cbase + i -- so it costs its own
          // address and its own two states. Two clocks a vertex, once
          // a frame, against three dot products a FACE if it were done
          // there instead: 128 of them for this sphere rather than 756,
          // and out of the path that was 4.5 ns over.
          default: begin
            nlev <= nlvl;
`ifdef LAW57_HEAD
            ln_x <= nn_x * pl_c - nn_z * pl_s;
            ln_z <= nn_x * pl_s + nn_z * pl_c;
`else
            ln_x <= nn_x * c_o - nn_z * s_o;
            ln_z <= nn_x * s_o + nn_z * c_o;
`endif
            ln_y <= nn_y;
          end
        endcase
        if (vi3 == 2 && litf) begin
          rd_addr <= cbase + {5'd0, vi[8:0]};
          vi3 <= 2'd3; st <= S_VW;
        end
        else if (vi3 == 3 && lt_on) st <= S_LN1;   // the table, not the dot
        else if (vi3 == 2 || vi3 == 3) begin
          if (!litf) nlev <= 6'd0;
          rs <= model_id ? s_c : (f53_yaw_only ? s_o : s_r);
          rc <= model_id ? c_c : (f53_yaw_only ? c_o : c_r);
          rpair <= (model_id || f53_yaw_only) ? 2'd2 : 2'd0;   // (an unturned object goes straight to the camera's yaw, the (x,z) pair: with FIT_NO_MODEL this read 0 and the ground was turned in (x,y))
          st <= model_id ? S_ADD : (f53_yaw_only ? S_R1 : S_RR);
        end
        else begin
          vi3 <= vi3 + 1'b1; rd_addr <= rd_addr + 1'b1; st <= opt5 ? S_VC : S_VW;
        end
      end
      // ---- spec.LIGHT_TAB: the turned normal's byte, out of DMEM ---------
      S_LN1: begin
        rd_addr <= lt_base + {8'd0, ln_idx[7:2]};
        ln_b <= ln_idx[1:0];
        st <= S_LN2;
      end
      S_LN2: st <= S_LN3;             // registered-read wait
      S_LN3: begin
        nlev <= (ln_byte > 8'd32) ? 6'd32 : ln_byte[5:0];
        rs <= model_id ? s_c : (f53_yaw_only ? s_o : s_r);
          rc <= model_id ? c_c : (f53_yaw_only ? c_o : c_r);
          rpair <= (model_id || f53_yaw_only) ? 2'd2 : 2'd0;   // (an unturned object goes straight to the camera's yaw, the (x,z) pair: with FIT_NO_MODEL this read 0 and the ground was turned in (x,y))
          st <= model_id ? S_ADD : (f53_yaw_only ? S_R1 : S_RR);
      end
      S_RR: begin                     // roll: (x,y)
        rph <= !rph;                  // beat one: the products only
        if (rph) begin
          vx <= rot_a[45:14]; vy <= rot_b[45:14];
          rs <= pa_done ? ps_p : s_p; rc <= pa_done ? pc_p : c_p; rpair <= 2'd1;
          st <= S_RP;
        end
      end
      S_RP: begin                     // pitch: (y,z)
        rph <= !rph;                  // beat one: the products only
        if (rph) begin
          vy <= rot_a[45:14]; vz <= rot_b[45:14];
          rs <= pa_done ? ps_o : s_o; rc <= pa_done ? pc_o : c_o; rpair <= 2'd2;
          st <= S_R1;
        end
      end
      S_R1: begin                     // yaw: (x,z)
        rph <= !rph;                  // beat one: the products only
        if (rph) begin
          vx <= rot_a[45:14]; vz <= rot_b[45:14];
          rs <= s_c; rc <= c_c;
          st <= S_ADD;
        end
      end
      S_ADD: begin
`ifdef FIT_SHARE
        vx<=vx+((partf && !pa_done) ? ox : dxr);
        vy<=vy+((partf && !pa_done) ? oy : dyr);
        vz<=vz+((partf && !pa_done) ? oz : dzr);
`endif
        if (partf && !pa_done) begin
`ifndef FIT_SHARE
          vx<=vx+ox; vy<=vy+oy; vz<=vz+oz;
`endif
          pa_done<=1;
`ifdef FIT_NO_BODY
          if (1'b0) begin
`else
          if (prol==0 && ppit==0) begin
`endif
            if (pyaw==0) begin rs<=s_c; rc<=c_c; st<=S_ADD; end
            else begin rs<=ps_o; rc<=pc_o; rpair<=2'd2; st<=S_R1; end
          end else begin rs<=ps_r; rc<=pc_r; rpair<=0; st<=S_RR; end
        end else begin
        pa_done<=0;
`ifndef FIT_SHARE
        vx <= vx + dxr; vy <= vy + dyr; vz <= vz + dzr;
`endif
        if (view_id) st <= cl_xf ? S_CLST : S_NEAR;
        else if (f53_nopan) begin
          rs<=s_cp; rc<=c_cp; rpair<=2'd1; st<=S_R2B;
        end else st<=S_R2;
        end
      end
      S_R2: begin                     // camera yaw, then camera pitch
        rph <= !rph;                  // beat one: the products only
        if (rph) begin
          vx <= rot_a[45:14]; vz <= rot_b[45:14];
          rs <= s_cp; rc <= c_cp; rpair <= 2'd1;
          st <= S_R2B;
        end
      end
      S_R2B: begin                    // ...and finally the BANK, about
        rph <= !rph;                  // beat one: the products only
        if (rph) begin
          vy <= rot_a[45:14];           // the view axis, which is what makes
          vz <= rot_b[45:14];           // it a bank: rolling any earlier
          rs <= s_cr; rc <= c_cr;       // would tilt the axis the pitch then
          rpair <= 2'd0;                // turns about
          st <= f53_nobank ? (cl_xf ? S_CLST : S_NEAR) : S_R2C;
        end
      end
      S_R2C: begin
        rph <= !rph;                  // beat one: the products only
        if (rph) begin
          vx <= rot_a[45:14]; vy <= rot_b[45:14];
          // the clipper borrows this chain to recover VIEW space, which the
          // projection below is about to throw away
          st <= cl_xf ? S_CLST : S_NEAR;
        end
      end
      S_NEAR:
        if (vz < ZNEAR) begin vinv_near <= 1'b1; st <= S_VINV; end
        else begin
          // spec.CAM_ORTHO, whole: the divisor of this vertex's three
          // divides is the frame's one depth and not its own. The depth
          // it STORES (vz16, below) stays its own.
          dvs <= {5'd0, ortho ? ortho_z : vz[30:0]};
          rem <= 37'd8192;            // the crown divide first: dividend
          low <= 25'd0;               // 2^30, head 2^30>>17, tail zero --
          q <= 0; k <= 5'd4;         // no precheck needed (8192 < ZNEAR)
          // A normalized head smaller than the divisor contributes four zero bits.
          if ((ortho ? ortho_z : vz[30:0]) > 31'd131072) begin
            rem <= 37'd131072; k <= 3;
          end
          vz16 <= (|vz[30:23]) ? 16'hFFFF : vz[22:7];    // z >> ZSHIFT, sat
          // 08. Reciprocal W feeds only the texture path.
          if (opt8 && !texf) begin
            rem <= {10'd0,nabx[31:5]}; low <= {nabx[4:0],20'd0};
            dvs <= dvs_xy; sgn <= vx[31]; st <= S_PCX;
          end else st <= S_DW;
        end
      S_DW: begin                     // w = 2^30 / vz, the same datapath;
        q <= {q[24:0], ~rsub[37]};    // the exit cycle loads X's dividend
        if (k == 0) begin
          rem <= {10'd0, nabx[31:5]}; // dividend (|vx|<<12) bits [43:17]
          low <= {nabx[4:0], 12'd0, 8'd0};   // dividend bits [16:0], high
          sgn <= vx[31];
          dvs <= dvs_xy;              // spec.VIEW: x's divisor, shifted
          st <= S_PCX;
        end else begin
          rem <= remB[36:0];
          q   <= {q[21:0], dig, digB};
          low <= {low[20:0], 4'b0};
          k <= k - 1'b1;
        end
      end
      S_PCX: begin                    // high part >= divisor: q needs an
        wv <= (q == 26'd0) ? 17'd1 : q[16:0];   // ...and w lands here
        if (rem >= {1'b0, dvs}) begin vinv_near <= 1'b0; st <= S_VINV; end
        else if (shift_xy) begin q <= project_shift(nabx,dvs); st <= S_SX; end
`ifndef FIT_NO_EARLY
        // F54: skip eight leading zero bits if the remaining quotient fits nine.
        else if ({1'b0,nabx,3'b0} < dvs) begin
          rem <= {2'b0,nabx,3'b0}; low <= 0;
          q <= 0; k <= 2; st <= S_DX;
        end
`endif
        else if ({5'd0,nabx [31:1]} < dvs) begin
          rem <= {6'd0,nabx [31:1]}; low <= {nabx[0],24'd0};
          q <= 0; k <= 3; st <= S_DX;
        end
        else begin q <= 0; k <= 5'd4; st <= S_DX; end
      end
`ifdef FIT_OLD_LAST
      S_DX: if (k == 0) begin           // the final RADIX-2 beat
        rem <= rsub[37] ? rsh : rsub[36:0];
        q <= {q[24:0], ~rsub[37]};
        low <= {low[23:0], 1'b0};
        st <= S_SX;
      end else begin
`else
      S_DX: begin
        if (k == 1) st <= S_SX;
`endif
        rem <= remB[36:0];
        q   <= {q[21:0], dig, digB};
        low <= {low[20:0], 4'b0};
        k <= k - 1'b1;
      end
      S_SX: begin
        sxr = view_x0 + qsgn;                 // (W/2) << SUB, or the view's
        if (sxr < -18'sd32768 || sxr > 18'sd32767)
          begin vinv_near <= 1'b0; st <= S_VINV; end
        else begin
          sx16 <= sxr[15:0];
          // ...AND HERE, for y. The divisor is loaded again before the
          // third divide, and the first cut of spec.CAM_ORTHO changed only
          // the load above: x came out flat and y in perspective, 46,306
          // pixels of the witness's first frame.
          dvs <= dvs_xy;
          rem <= {10'd0, naby[31:5]};
          low <= {naby[4:0], 12'd0, 8'd0};
          sgn <= vy[31];
          st <= S_PCY;
        end
      end
      S_PCY:
        if (rem >= {1'b0, dvs}) begin vinv_near <= 1'b0; st <= S_VINV; end
        else if (shift_xy) begin q <= project_shift(naby,dvs); st <= S_SY; end
`ifndef FIT_NO_EARLY
        // F54: skip eight leading zero bits if the remaining quotient fits nine.
        else if ({1'b0,naby,3'b0} < dvs) begin
          rem <= {2'b0,naby,3'b0}; low <= 0;
          q <= 0; k <= 2; st <= S_DY;
        end
`endif
        else if ({5'd0,naby [31:1]} < dvs) begin
          rem <= {6'd0,naby [31:1]}; low <= {naby[0],24'd0};
          q <= 0; k <= 3; st <= S_DY;
        end
        else begin q <= 0; k <= 5'd4; st <= S_DY; end
`ifdef FIT_OLD_LAST
      S_DY: if (k == 0) begin
        rem <= rsub[37] ? rsh : rsub[36:0];
        q <= {q[24:0], ~rsub[37]};
        low <= {low[23:0], 1'b0};
        st <= S_SY;
      end else begin
`else
      S_DY: begin
        if (k == 1) st <= S_SY;
`endif
        rem <= remB[36:0];
        q   <= {q[21:0], dig, digB};
        low <= {low[20:0], 4'b0};
        k <= k - 1'b1;
      end
      S_SY: begin
        sxr = view_y0 - qsgn;
        if (first_pass && o == 0 && !cl_prj) begin
          if (vi == 0) proto_den <= dvs[31:0];
          if (!shift_xy || (vi != 0 && dvs != {4'd0,proto_den}) ||
              (((vx|vy)&((dvs[31:0] >> 12)-32'd1)) != 0) ||
              (|sx16[15:13]) || (|sxr[17:13])) proto <= 0;
          if (sxr[12:0] < proto_lo) proto_lo <= sxr[12:0];
          if (sxr[12:0] > proto_hi) proto_hi <= sxr[12:0];
        end
        if (!cl_prj) begin
          if (vi == 0) hull_band <= sxr[12:9];
          if (sxr < 18'sd512 || sxr >= 18'sd4608 ||
              (vi != 0 && hull_band != sxr[12:9])) hull_valid <= 1'b0;
        end                 // (H/2) << SUB, or the view's
        if (sxr < -18'sd32768 || sxr > 18'sd32767)
          begin vinv_near <= 1'b0; st <= S_VINV; end
        else begin
          vc_we <= 1'b1;
          vc_wa <= cl_prj ? (CL_SLOT[VAW-1:0] + {{(VAW-3){1'b0}}, cl_vi})
                          : (vb_at + {4'd0, vi[7:0]});
          vc_wd <= {nlev, wv, 1'b1, sx16, sxr[15:0], vz16};
          st <= cl_prj ? S_CLPN : S_VST;
        end
      end
      S_VINV: begin
        if (first_pass && o == 0) proto <= 0;
        hull_valid <= 1'b0;
        // A CLIPPED VERTEX CANNOT LAND HERE, and that is CLIP_MARGIN's whole
        // job: Sutherland-Hodgman puts a new vertex exactly ON its plane,
        // the guard test is strict on the far side, and truncation pushes
        // outward -- so the law insets the four side planes by one pixel.
        // vz >= ZNEAR holds too, because truncation toward zero moves an
        // interpolated coordinate back toward the inside vertex. If this
        // ever fires for a clipped vertex the cross will say so loudly.
        vc_we <= 1'b1;
        vc_wa <= cl_prj ? (CL_SLOT[VAW-1:0] + {{(VAW-3){1'b0}}, cl_vi})
                        : (vb_at + {4'd0, vi[7:0]});
        // ...AND ITS LEVEL STAYS (spec.OBJ_LIT, bits 71:66). This wrote
        // zeros there: a vertex that cannot be projected -- behind the
        // near plane, or past the guard band -- had NO LIGHT, and a face
        // sent to the clipper is exactly a face with such a corner. The
        // clipper interpolates the corners' COLOURS (S_FLB, S_FT, S_CLC:
        // the face's colour dimmed by each corner's level), so a wall cut
        // by the lens faded to black toward its unseen end, and one with
        // all three corners out of reach was black. The law lights every
        // corner before it cuts (gpu.py, vattr).
        vc_wd <= {nlev, 65'd0, vinv_near};
        st <= cl_prj ? S_CLPN : S_VST;
      end
      S_VST: begin
        vi <= vi + 1'b1; vi3 <= 0;
        if ({23'd0, vi} + 1'b1 == nv) begin
          fi <= 0; faddr <= fbase; rd_addr <= fbase;
          fb_ra <= fb_base;             // face 0, ready at S_FW
          if (hull_valid && first_pass && nf != 0 && TH == 32) begin
            o_lo <= {hull_band,5'd0}; o_hi <= {hull_band,5'd31};
            fb_ok <= 1'b0; oab_c[25] <= 1'b0;
            seq_skip <= 1'b1; seq_skip_n <= nf[10:0];
            st <= S_ONXT;
          end else st <= (nf == 0) ? S_ONXT : S_FW;
        end else begin
          rd_addr <= vbase + {vi[8:0], 1'b0} + {2'd0, vi[8:0]} + 14'd3;
          st <= S_VW;
        end
      end

      // ---- one face: two words, three lookups, test, emit ---------------
      // Prefetch face i+1 while the registered bin and index for i
      // return. If i misses this band, consume it and stay in S_F0.
      // S_FW and every nonterminal miss issue exactly one item pulse.
      // Only the low 12 address bits reach the bin. Speculation past
      // the last face is read-only and its result is never consumed.
      S_FW: begin
        seq_item <= 1'b1;
        fb_ra <= fb_ra + 12'd1;
        rd_addr <= faddr + 14'd2;
        st <= S_F0;
      end
      S_F0: begin
        if (fb_skip) begin
          fi <= fi + 1'b1;
          faddr <= faddr + 14'd2;
          fb_ra <= fb_ra + 12'd1;
          rd_addr <= faddr + 14'd4;
          if ({22'd0, fi} + 1'b1 == nf)
            st <= S_ONXT;
          else begin
            seq_item <= 1'b1;
            st <= S_F0;
          end
        end else begin
          fidx <= rd_data;
          vc_ra <= vb_at + {4'd0, rd_data[7:0]};
          rd_addr <= faddr + 1'b1;
          st <= S_F1;
        end
      end
      S_F1: begin                     // (gour: start streaming the three
        vc_ra <= vb_at + {4'd0, fidx[17:10]};    //  vertex colors, same path
        if (gour || texf)
          rd_addr <= cbase + {2'd0, fidx[9:0]};   //  2-state pipe)
        st <= S_FLA;
      end
      S_FLA: begin
        pa <= shifted_v;
        // the face's rgb word is on rd_data in THIS state whatever the
        // mesh is; the else-branch below only reads it for flat faces,
        // so a textured face used to let it go by untouched
        tint <= {rd_data[23:19], rd_data[15:11], rd_data[7:3]};
        frgb8 <= rd_data[23:0];   // spec.OBJ_LIT wears this
        // the same word carries OBJ_BLEND's alpha in 28:24 -- clamped
        // here so 17..31 mean opaque rather than wrapping the lerp
        f_alpha <= (rd_data[28:24] > 5'd16) ? 5'd16 : rd_data[28:24];
        f_add   <= (rd_data[30:29] == 2'd1);   // mode 1 = BLEND_ADD
        vc_ra <= vb_at + {4'd0, fidx[27:20]};    // vertex c
        if (gour || texf) rd_addr <= cbase + {2'd0, fidx[19:10]};
        else                          // rgb word lands here; gour ignores
          tc0 <= {12'd0, rd_data[23:19], 12'd0, rd_data[15:11],
                  12'd0, rd_data[7:3]};
        st <= S_FLB;
      end
      S_FLB: begin
        pb <= shifted_v;
        if (gour || texf) begin       // vertex a's word lands here --
          ca_r <= vword;               // and it IS the face's base value
          // ...AND SO IS tc0, which is the value the rasterizer starts
          // from. Left reading rd_data it painted the raw NORMAL as a
          // colour -- a blue-green ball, the vertex words shown as
          // themselves -- while ca_r/cb_r/cc_r carried the right
          // gradients around it. Two ways of saying the same vertex,
          // and only one of them had been told about the light.
          // (So it is said ONCE now: tc0 is loaded from ca_r at S_GZ.)
          rd_addr <= cbase + {2'd0, fidx[29:20]};
        end
        st <= S_FT;
      end
      S_FT: begin                     // vc_q = vertex c this cycle:
        pc <= shifted_v;                   // latch it (see pc above)
        cb_r <= vword;                // vertex b's word lands THIS
        st <= S_FT2;                  // cycle, dimmed by pb's level
      end
      S_FT2:                          // pc = vertex c, registered
        // THE FACE-LEVEL BAND REJECT. Without it a later band pays the
        // full gradient setup -- the texture divides included -- for every
        // face of every object it touches, and then hands the rasterizer a
        // triangle whose box is empty. The face's rows are already known
        // here (fy_lo/fy_hi, computed for the object bin), so this costs
        // nothing and is exactly equivalent: a face outside the band
        // contributes no pixel to it either way.
        // seq_item has ALREADY pulsed at S_FW, so the pick register's item
        // count is unchanged -- it counts faces EXAMINED, and this face
        // still was.
        begin
        if (f_clip) begin
          // THE CLIPPER TAKES OVER, and only for a face that was being
          // DROPPED -- everything in the else below is the fast path,
          // untouched to the bit. A clipped face's screen rows are not
          // known until its triangles come out, so its bin entry is
          // deferred to S_CLDN and accumulated in cl_lo/cl_hi.
          cl_on <= 1'b1;                 // (cb_r was taken at S_FT)
          cl_lo <= 9'd511; cl_hi <= 9'd0;
          // VERTEX C'S LEVEL, for S_CLC's cc_r <= vword (spec.OBJ_LIT).
          // It was latched only in the fast path below, so a lit face
          // sent to the clipper dimmed its third corner by whatever the
          // LAST face left in lc_r -- another face's level, or an unlit
          // object's stray bits -- and the gradient that made, carried
          // across a wall cut by the near plane, was a strip of black or
          // the wrong colour down the side of the glass. On the Pocket
          // from the day the town was lit; never in the law.
          lc_r <= pc[71:66];
          st <= S_CLC;
        end else begin
        // THE OBJECT'S SPAN IS MEASURED HERE, before the band reject --
        // it must cover every band the object reaches, not just this one,
        // or band 0 would record a span only band 0 can see and every
        // later band would skip the object wrongly.
        if (!f_reject) begin
          if (fy_lo < o_lo) o_lo <= fy_lo;
          if (fy_hi > o_hi) o_hi <= fy_hi;
        end
        if (first_pass && fb_ok) begin      // one entry per face examined
          fb_we <= 1'b1;
          fb_wa <= fb_base + {2'd0, fi};
`ifdef F46_FBINS
          fb_wd <= fb_enc(fy_lo[8:5], fy_hi[8:5], f_reject || fy_lo > fy_hi);
`else
          fb_wd <= (f_reject || fy_lo > fy_hi)
                   ? {{FB_BW{1'b1}}, {FB_BW{1'b0}}}
                   : {fy_lo[8:FB_SH], fy_hi[8:FB_SH]};
`endif
        end
        // AND BAND 0 REJECTS TOO. It used to carry `!first_pass`, so band
        // 0 set up and submitted every accepted face on the whole screen
        // and the rasterizer discarded the ones outside its band -- the
        // duplicated setup the meter finally located. Band 0 must WALK
        // everything (to fill the bins) but it need not DRAW everything.
        if (f_reject || fy_hi < tile_y0 || fy_lo > tile_y1)
          st <= S_FN;
        else begin
          tx0 <= {{19{ax[16]}}, ax}; ty0 <= {{19{ay[16]}}, ay};
          tx1 <= {{19{bx[16]}}, bx}; ty1 <= {{19{by[16]}}, by};
          tx2 <= {{19{gx[16]}}, gx}; ty2 <= {{19{gy[16]}}, gy};
          tz0 <= pa[15:0];
          far <= far_w;
          fza <= {1'b0, pa[15:0]}; fzb <= {1'b0, pb[15:0]};
          fzc <= {1'b0, pc[15:0]};     // (cb_r was taken at S_FT)
          if (!gour || far_w) begin   // flat, or far enough that flat is
            tcxr <= 26'sd0; tcyr <= 26'sd0;   // indistinguishable
            tcxg <= 26'sd0; tcyg <= 26'sd0;
            tcxb <= 26'sd0; tcyb <= 26'sd0;
          end
          if (0) begin
            tcxg <= 26'sd0; tcyg <= 26'sd0;
            tcxb <= 26'sd0; tcyb <= 26'sd0;
          end
          e01x <= bx - ax; e01y <= by - ay;
          e02x <= gx - ax; e02y <= gy - ay;
          farea <= area;
          cw_r <= pc[65:49];
          lc_r <= pc[71:66];    // ...and its LEVEL (spec.OBJ_LIT)
          st <= texf ? S_TW : S_GZ;
        end
        end
        end
      S_TW: begin                     // corner c's uv word lands HERE for
        // ...unless the clipper supplied it: a clipped vertex's attributes
        // are INTERPOLATED, not in DMEM, and were written at S_CLFC
        if (!cl_on) cc_r <= vword;            // (2 states after
        wp_a <= wnrm(aw, wsh);        // S_FLB); normalize all three w
        wp_b <= wnrm(bw, wsh);
        wp_c <= wnrm(cw_r, wsh);
        st <= S_TM;
      end
      S_TM: begin                     // the affine-legal trio per corner
        ua17 <= mua;  va17 <= mva;
        ub17 <= mub;  vb17 <= mvb;
        uc17 <= muc;  vc17 <= mvc;
        tc0 <= {mua, mva, {5'd0, wp_a}};
        st <= S_GZ;
      end
      S_GZ: begin                     // gradient setup: dzdx pass first
        // THE CORNER THE FILL STARTS FROM, off the same register the
        // gradients are taken from. Loaded back at S_F2 it was the PARENT
        // face's vertex a, and stayed so for the pieces of a clipped face --
        // whose first corner is a cut, whenever a itself is what was cut off
        // (carts/witness/gourclip.zol). Texture has its own, from S_TM.
        if (gour && !texf) tc0 <= {12'd0, ca_r[23:19], 12'd0, ca_r[15:11], 12'd0, ca_r[7:3]};
        if (farea == 0) begin
          t_tex <= texf; t_tinton <= tintf | otintf;
          t_otint <= otintf; t_tint <= otintf ? otintv : tint;
          t_oid <= oidv;
          t_span <= spanf; t_wrap <= wrapf; t_join <= joinf;
          t_blend <= blendf; t_alpha <= f_alpha; t_page <= pagef;
          t_add <= f_add;
                                      // area 0 still samples corner a's
                                      // texel (the law's degenerate case)
          tzx <= 26'sd0; tzy <= 26'sd0;
          tcxr <= 26'sd0; tcyr <= 26'sd0;
          tcxg <= 26'sd0; tcyg <= 26'sd0;
          tcxb <= 26'sd0; tcyb <= 26'sd0;
          st <= S_FE;
        end else begin
          if (!cl_on) cc_r <= vword;            // vertex c's word lands here
          t_tex <= texf; t_tinton <= tintf | otintf;
          t_otint <= otintf; t_tint <= otintf ? otintv : tint;
          t_oid <= oidv;
          t_span <= spanf; t_wrap <= wrapf; t_join <= joinf;
          t_blend <= blendf; t_alpha <= f_alpha; t_page <= pagef;
          t_add <= f_add;
          gph <= 1'b0;
          // 13. Constant depth needs neither numerator nor divide.
          dvs <= aabs[35:0];
          if (1'b0) begin                  // (13: left out)
            tzx <= 0; tzy <= 0;
            gch <= 2'd1;
            st <= ((gour && !far) || texf) ? S_GN : S_FE;
          end else begin gch <= 2'd0; st <= S_GN; end
        end
      end
      S_GP: begin                     // dividend = |gnum| << ZFP (44-bit):
        rem <= {18'd0, gabs[35:17]};  // head bits [43:25]
        low <= {gabs[16:0], 8'd0};    // bits [24:0]
        if (opt7 && gabs == 0 && dvs != 0) begin
          // 07. Exact zero gradient needs no divide.
          q <= 0; st <= S_GQ;
        end else if (gabs < (dvs >> 3)) begin
          // 18. Skip twenty dividend bits when the shifted head is
          // still smaller than the divisor. Last five input bits zero.
          rem <= {gabs[33:0],3'b0}; low <= 0; q <= 0; k <= 1; st <= S_GD;
        end else if ({1'd0,gabs[35:1]} < dvs) begin
          // Skip 16 leading zero digits, leaving 9 bits of dividend.
          rem <= {2'd0,gabs[35:1]}; low <= {gabs[0],24'd0};
          q <= 0; k <= 2; st <= S_GD;
        end else if (opt10 && {5'd0,gabs[35:5]} < dvs) begin
          // 10. First twelve quotient bits provably zero. Consume
          // those dividend bits together, leaving thirteen steps.
          rem <= {6'd0,gabs[35:5]}; low <= {gabs[4:0],20'd0};
          q <= 0; k <= 5'd3; st <= S_GD;
        end else if ({9'd0,gabs[35:9]} < dvs) begin
          rem <= {10'd0,gabs[35:9]}; low <= {gabs[8:0],16'd0};
          q <= 0; k <= 4; st <= S_GD;
        end else if ({13'd0,gabs[35:13]} < dvs) begin
          rem <= {14'd0,gabs[35:13]}; low <= {gabs[12:0],12'd0};
          q <= 0; k <= 5; st <= S_GD;
        end else if ({18'd0, gabs[35:17]} >= {1'b0, dvs}) begin
          q <= 26'd16777216;          // steeper than ZGRAD_MAX: clamp
          st <= S_GQ;
        end else begin q <= 0; k <= 5'd6; st <= S_GD; end
      end
      // Retire the final binary digit immediately. S_GQ still handles
      // zero and saturated quotients that bypass the divider.
      S_GD: if (k == 0) begin
        case ({gch, gph})             // channel and phase, then loop --
          3'b000: tzx  <= qfin;       // z, r, g, b; d/dx then d/dy each
          3'b001: tzy  <= qfin;
          3'b010: tcxr <= qfin;
          3'b011: tcyr <= qfin;
          3'b100: tcxg <= qfin;
          3'b101: tcyg <= qfin;
          3'b110: tcxb <= qfin;
          default: tcyb <= qfin;
        endcase
        if (!gph) begin gph <= 1'b1; gnum_r <= gnum; st <= S_GP; end
        else if (((gour && !far) || texf) && gch != 2'd3) begin
          gch <= gch + 1'b1; gph <= 1'b0; st <= S_GN;
        end else st <= S_FE;
      end else begin
        rem <= remB[36:0];
        q   <= {q[21:0], dig, digB};
        low <= {low[20:0], 4'b0};
        k <= k - 1'b1;
      end
      S_GN: begin
        gm_a <= gp_a; gm_b <= gp_b;
        // 14. Equal quantized corner attributes have two zero slopes.
        if (!gph && gch != 0 && fa_c == fb_c && fa_c == fc_c) begin
          case (gch)
            2'd1: begin tcxr <= 0; tcyr <= 0; end
            2'd2: begin tcxg <= 0; tcyg <= 0; end
            default: begin tcxb <= 0; tcyb <= 0; end
          endcase
          gch <= gch + 1'b1;
          st <= gch == 3 ? S_FE : S_GN;
        end else st <= S_GN2;
      end
      S_GN2: begin
        // 17. Save the X numerator and use the free product slots
        // for Y. Keep those products stable until X has retired.
        gnum_r <= gnum; gm_a <= gp_a; gm_b <= gp_b; st <= S_GP;
      end
      S_GQ: begin                     // one quotient done: store by
        case ({gch, gph})             // channel and phase, then loop --
          3'b000: tzx  <= qfin;       // z, r, g, b; d/dx then d/dy each
          3'b001: tzy  <= qfin;
          3'b010: tcxr <= qfin;
          3'b011: tcyr <= qfin;
          3'b100: tcxg <= qfin;
          3'b101: tcyg <= qfin;
          3'b110: tcxb <= qfin;
          default: tcyb <= qfin;
        endcase
        if (!gph) begin gph <= 1'b1; gnum_r <= gnum; st <= S_GP; end
        else if (((gour && !far) || texf) && gch != 2'd3) begin
          gch <= gch + 1'b1; gph <= 1'b0; st <= S_GN;
        end else st <= S_FE;
      end
      S_FE: if (tri_rdy) begin
        tri_go <= 1'b1;
        st <= cl_on ? S_CLNX : S_FN;   // a clipped face emits a FAN
      end
      S_FN: begin
        fi <= fi + 1'b1;
        fb_ra <= fb_base + {2'd0, fi} + 12'd1;   // NEXT face, registered

        faddr <= faddr + 2'd2;
        rd_addr <= faddr + 2'd2;
        st <= ({22'd0, fi} + 1'b1 == nf) ? S_ONXT : S_FW;
      end

      // ================= THE CLIPPER, state by state ===================
      S_CLC: begin                    // vertex c's attribute word lands here
        cc_r <= vword;
        cl_vi <= 3'd0;
        st <= S_CLXA;
      end
      // ---- recover view space by re-running the rotate chain -----------
      S_CLXA: begin                   // vertex cl_vi of this face, again
        rd_addr <= vbase + {3'd0, cl_src, 1'b0} + {4'd0, cl_src};
        vi3 <= 2'd0;
        cl_xf <= 1'b1;
        st <= S_VW;                   // ...and S_R2C hands it to S_CLST
      end
      S_CLST: begin
        clx[{1'b0, cl_vi}] <= vx;
        cly[{1'b0, cl_vi}] <= vy;
        clz[{1'b0, cl_vi}] <= vz;
        cla[{1'b0, cl_vi}] <= cl_att;
        if (cl_vi == 3'd2) begin      // bank A holds the whole triangle
          cl_xf <= 1'b0; cl_bk <= 1'b0;
          cl_n <= 4'd3; cl_pl <= 3'd0;
          st <= S_CLP;
        end else begin
          cl_vi <= cl_vi + 1'b1;
          st <= S_CLXA;
        end
      end
      // ---- Sutherland-Hodgman, one plane at a time ---------------------
      S_CLP:                          // the law tests this BEFORE each
        if (cl_n < 4'd3) st <= S_CLDN;          // plane, so an empty
        else begin                              // polygon short-circuits
          cl_di <= 3'd0; cl_m <= 4'd0;
          cl_ri <= {cl_bk, 3'd0};               // vertex 0, ready next state
          st <= S_CLD1;
        end
      S_CLD1: begin                   // a*vx + b*vy + c*vz + d, in two
        cl_pz <= cl_pz_w;             // beats so the shift chain is not
        cl_pxy <= cl_xy_w;            // in series with the adds
        st <= S_CLD2;
      end
      S_CLD2: begin
        cld[cl_di] <= cl_dsum;
        if ({1'b0, cl_di} + 1'b1 == cl_n) begin cl_i <= 3'd0; st <= S_CLE0; end
        else begin
          cl_di <= cl_di + 1'b1;
          cl_ri <= {cl_bk, 3'd0} | {1'b0, cl_di + 3'd1};
          st <= S_CLD1;
        end
      end
      // the edge's two ends, read one at a time into the holders
      S_CLE0: begin cl_ri <= cl_ai; st <= S_CLE1; end
      S_CLE1: begin
        ha_x <= rd_x; ha_y <= rd_y; ha_z <= rd_z; ha_a <= rd_a;
        cl_ri <= cl_bi; st <= S_CLE2;
      end
      S_CLE2: begin
`ifdef Z33_OLD_EDGE
        hb_x <= rd_x; hb_y <= rd_y; hb_z <= rd_z; hb_a <= rd_a;
`else
        hb_x <= rd_x; hb_y <= rd_y; hb_z <= rd_z; hb_a <= rd_a;
        cl_dam <= edge_mag;
`endif
        st <= S_CLE;
      end
`ifdef Z33_OLD_EDGE
      S_CLE: begin
`else
      S_CLE: begin
        cl_den <= {1'b0,cl_dam} + {1'b0,edge_mag};
`endif
        // the law emits vertex a when it is inside, THEN the crossing when
        // the edge changes side -- both can happen on one edge, in that
        // order, which is why cl_m may advance twice
`ifdef Z33_OLD_EDGE
        if (!cld[cl_i][49]) begin
`else
        if (!edge_a_neg) begin
`endif
          clx[cl_ob | {1'b0, cl_m[2:0]}] <= ha_x;
          cly[cl_ob | {1'b0, cl_m[2:0]}] <= ha_y;
          clz[cl_ob | {1'b0, cl_m[2:0]}] <= ha_z;
          cla[cl_ob | {1'b0, cl_m[2:0]}] <= ha_a;
          cl_m <= cl_m + 1'b1;
        end
`ifdef Z33_OLD_EDGE
        if (cld[cl_i][49] != cld[cl_nx][49]) st <= S_CLX0;
`else
        if (edge_a_neg != edge_b_neg) st <= S_CLX0;
`endif
        else st <= S_CLN;
      end
      S_CLX0: begin                   // one crossing: |da|, |den|, signs
`ifdef Z33_OLD_EDGE
        cl_dam <= cld[cl_i][49] ? (~cld[cl_i][49:0] + 1'b1) : cld[cl_i][49:0];
        cl_den <= cl_dsub[50] ? (~cl_dsub[50:0] + 1'b1) : cl_dsub[50:0];
        cl_dasg <= cl_dsub[50] ^ cld[cl_i][49];
`else
        cl_dasg <= 1'b0;
`endif
        cl_k <= 3'd0;
        st <= S_CLM0;
      end
      S_CLM0: begin                   // coordinate cl_k: |vb-va| * |da|
        cl_va  <= cl_ca;
        cl_mul <= cl_dmag;
        cl_sgn <= cl_dasg ^ cl_delta[32];
        st <= S_CLM;
      end
      S_CLM: begin                    // one beat: the product, mod 2^82
        cl_mac <= cl_mul * cl_dam;
        st <= S_CLV0;
      end
      S_CLV0: begin                   // THE DIVIDE SKIPS 49 BEATS. |q| can
        cl_rem <= {3'd0, cl_mac[81:33]};   // never exceed |vb-va| < 2^33,
        cl_low <= cl_mac[32:0];            // so the top 49 quotient bits
        cl_q   <= 33'd0;                   // are provably zero and the
        cl_ck  <= 6'd32;                   // preload is exact, not a guess
        st <= S_CLDV;
      end
      S_CLDV: begin                   // restoring divide, truncating --
        cl_q   <= {cl_q[31:0], ~cl_rsub[52]};       // spec.tdiv's magnitude
        cl_rem <= cl_rsub[52] ? cl_rsh : cl_rsub[51:0];
        cl_low <= {cl_low[31:0], 1'b0};
        if (cl_ck == 6'd0) st <= S_CLXS;
        else cl_ck <= cl_ck - 1'b1;
      end
      S_CLXS: begin                   // va + q, into the output vertex
        case (cl_k)
          3'd0: clx[cl_ob | {1'b0, cl_m[2:0]}] <= cl_res;
          3'd1: cly[cl_ob | {1'b0, cl_m[2:0]}] <= cl_res;
          3'd2: clz[cl_ob | {1'b0, cl_m[2:0]}] <= cl_res;
          3'd3: if (texf) cla[cl_ob | {1'b0, cl_m[2:0]}][6:0]   <= cl_res[6:0];
                else      cla[cl_ob | {1'b0, cl_m[2:0]}][23:16] <= cl_res[7:0];
          3'd4: if (texf) cla[cl_ob | {1'b0, cl_m[2:0]}][14:8]  <= cl_res[6:0];
                else      cla[cl_ob | {1'b0, cl_m[2:0]}][15:8]  <= cl_res[7:0];
          default:        cla[cl_ob | {1'b0, cl_m[2:0]}][7:0]   <= cl_res[7:0];
        endcase
        if ({1'b0, cl_k} + 1'b1 == {1'b0, cl_nk}) begin
          cl_m <= cl_m + 1'b1; st <= S_CLN;
        end else begin
          cl_k <= cl_k + 1'b1; st <= S_CLM0;
        end
      end
      S_CLN:                          // next edge, or next plane
        if ({1'b0, cl_i} + 1'b1 == cl_n) begin
          cl_n <= cl_m; cl_bk <= ~cl_bk;
          if (cl_pl == 3'd4) begin
            cl_vi <= 3'd0;
            st <= (cl_m < 4'd3) ? S_CLDN : S_CLPR0;
          end else begin
            cl_pl <= cl_pl + 1'b1;
            st <= S_CLP;
          end
        end else begin
          cl_i <= cl_i + 1'b1; st <= S_CLE0;
        end
      // ---- project the survivors through the ordinary chain ------------
      S_CLPR0: begin                  // cl_bk was flipped by S_CLN, so the
        cl_ri <= {cl_bk, 3'd0} | {1'b0, cl_vi};   // last plane's OUTPUT is
        st <= S_CLPR;                             // the input bank now
      end
      S_CLPR: begin
        vx <= rd_x; vy <= rd_y; vz <= rd_z;
        cl_prj <= 1'b1;
        st <= S_NEAR;
      end
      S_CLPN: begin
        cl_vi <= cl_vi + 1'b1;
        if ({1'b0, cl_vi} + 1'b1 == cl_n) begin
          cl_prj <= 1'b0; cl_t <= 3'd0; st <= S_CLFA;
        end else st <= S_CLPR0;
      end
      // ---- fan: v0 with each adjacent pair, through the setup path -----
      // the attributes come out of the CLIPPER, not DMEM -- read one a
      // state, through the same single port
      S_CLFA: begin
        vc_ra <= CL_SLOT[VAW-1:0];
        cl_ri <= {cl_bk, 3'd0};
        st <= S_CLFB;
      end
      S_CLFB: begin
        vc_ra <= CL_SLOT[VAW-1:0] + {{(VAW-3){1'b0}}, cl_t} + 12'd1;
        ca_r <= rd_a;
        cl_ri <= {cl_bk, 3'd0} | {1'b0, (cl_t + 3'd1)};
        st <= S_CLFC;
      end
      S_CLFC: begin
        pa <= vc_q;
        vc_ra <= CL_SLOT[VAW-1:0] + {{(VAW-3){1'b0}}, cl_t} + 12'd2;
        cb_r <= rd_a;
        cl_ri <= {cl_bk, 3'd0} | {1'b0, (cl_t + 3'd2)};
        st <= S_CLFD;
      end
      S_CLFD: begin pb <= vc_q; cc_r <= rd_a; st <= S_CLFT; end
      S_CLFT: begin pc <= vc_q; st <= S_CLFT2; end   // latch the corner
      S_CLFT2:                        // pc = the third corner, registered
        // the law culls and area-tests each FANNED PIECE, not the parent
        if (cull_box || (oflags[0] && (area[36] || area == 0)))
          st <= S_CLNX;
        else begin
          if (fy_lo < o_lo) o_lo <= fy_lo;
          if (fy_hi > o_hi) o_hi <= fy_hi;
          if (fy_lo < cl_lo) cl_lo <= fy_lo;
          if (fy_hi > cl_hi) cl_hi <= fy_hi;
          if (fy_hi < tile_y0 || fy_lo > tile_y1) st <= S_CLNX;
          else begin
            tx0 <= {{19{ax[16]}}, ax}; ty0 <= {{19{ay[16]}}, ay};
            tx1 <= {{19{bx[16]}}, bx}; ty1 <= {{19{by[16]}}, by};
            tx2 <= {{19{gx[16]}}, gx}; ty2 <= {{19{gy[16]}}, gy};
            tz0 <= pa[15:0];
            far <= far_w;
            fza <= {1'b0, pa[15:0]}; fzb <= {1'b0, pb[15:0]};
            fzc <= {1'b0, pc[15:0]};
            if (!gour || far_w) begin
              tcxr <= 26'sd0; tcyr <= 26'sd0;
              tcxg <= 26'sd0; tcyg <= 26'sd0;
              tcxb <= 26'sd0; tcyb <= 26'sd0;
            end
            e01x <= bx - ax; e01y <= by - ay;
            e02x <= gx - ax; e02y <= gy - ay;
            farea <= area;
            cw_r <= pc[65:49];
            lc_r <= pc[71:66];    // ...and its LEVEL (spec.OBJ_LIT)
            st <= texf ? S_TW : S_GZ;
          end
        end
      S_CLNX:                         // cl_n - 2 triangles in the fan
        if ({1'b0, cl_t} + 4'd1 == cl_n - 4'd2) st <= S_CLDN;
        else begin cl_t <= cl_t + 1'b1; st <= S_CLFA; end
      S_CLDN: begin
        // ONE bin entry per face, covering every triangle the clip
        // produced: a later band must not skip a face whose clipped
        // geometry reaches it, and must skip one whose does not
        if (first_pass && fb_ok) begin
          fb_we <= 1'b1;
          fb_wa <= fb_base + {2'd0, fi};
`ifdef F46_FBINS
          fb_wd <= fb_enc(cl_lo[8:5], cl_hi[8:5], cl_lo > cl_hi);
`else
          fb_wd <= (cl_lo > cl_hi) ? {{FB_BW{1'b1}}, {FB_BW{1'b0}}}
                                   : {cl_lo[8:FB_SH], cl_hi[8:FB_SH]};
`endif
        end
        cl_on <= 1'b0;
        st <= S_FN;
      end

      S_ONXT: if (streaming) begin
        // Same end pointer as ordinary objects. Dead pages give the
        // tentative interval back without advancing the high-water mark.
        if (first_pass && vb_ok && o_hi >= TH[8:0])
          vb_base <= vb_base + {1'd0,nv[10:0]};
`ifdef F46_FBINS
        if (first_pass && fb_ok && o_hi >= TH[8:0])
          fb_base <= fb_base + {3'd0,nf[10:0]};
`endif
`ifndef Z31_NO_SPAN
        o_lo<=9'd511; o_hi<=0;
`endif
        st<=S_PAGE;
      end else begin
        // Band 0 publishes what it measured. Later bands must NOT write:
        // they only saw the faces inside their own band, so re-storing
        // would narrow the span and make band 2 skip what band 1 drew.
        if (first_pass) begin
          or_we <= 1'b1; or_wa <= o[8:0];
`ifdef F46_VC8K
          or_wd <= {oab_hi, o_lo, o_hi, onf_c, oab_c};
`else
          or_wd <= {o_lo, o_hi, onf_c, oab_c};
`endif
        end
        // the running base advances ONLY for an object band 0 really
        // cached: a rejected or overflowed one leaves vb_ok low above,
        // so its slots are never claimed and the next object gets them
        // Later bands reject every descriptor ending below TH.
        // Assumes build 128's can_inst remains tied off.
        if (first_pass
`ifndef Z128_NO_RELEASE
            && o_hi >= TH[8:0]
`endif
        ) begin
          if (vb_ok) vb_base <= vb_base + {1'd0, nv[10:0]};
          if (fb_ok) fb_base <= fb_base + {1'd0, nf[10:0]};
        end
`ifdef F50_PARTS
        ci <= 0; rd_cart <= 1'b0;
        if (!cur_far) begin od <= od + 1'b1; obase <= obase + OL_STRIDE[13:0]; rd_addr <= obase + OL_STRIDE[13:0]; end
`ifdef LAW57
        if (fl_left != 0 && !part_full) begin   // a record of the figure is next: its own number, one of the frame's places
          o <= 10'd384 + {3'd0, ofar}; ofar <= ofar + 1'b1; cur_far <= 1'b1; st <= S_FREC_W; pcount <= pcount + 1'b1;
        end else begin
          fl_left <= 8'd0;                      // (no place left: the figure's remaining records draw nothing)
`else
        if (fl_left != 0) begin         // a part is next: its own number, no place in the list
          o <= 10'd384 + {3'd0, ofar}; ofar <= ofar + 1'b1; cur_far <= 1'b1; st <= S_FREC_W;
        end else begin
`endif
          o <= cur_far ? od : od + 1'b1; cur_far <= 1'b0;
          if (cur_far) rd_addr <= obase;   // (a part's pages moved the read address: back to the list)
          st <= ((cur_far ? od : od + 1'b1) == n_ol) ? S_FIN : S_OBJ_W;
        end
`else
        o <= o + 1'b1; ci <= 0;
        rd_cart <= 1'b0;                  // the next object's six words are DMEM's
        obase <= obase + OL_STRIDE[13:0];
        rd_addr <= obase + OL_STRIDE[13:0];
        st <= (o + 1'b1 == n_ol) ? S_FIN : S_OBJ_W;
`endif
      end
      S_FIN: begin done <= 1'b1; st <= S_IDLE; end
      default: st <= S_IDLE;
    endcase
  end

endmodule
`default_nettype wire
