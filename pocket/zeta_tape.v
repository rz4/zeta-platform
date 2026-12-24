// zeta_tape.v -- THE RECORDER: a session as its pad words, in the SRAM.
//
// Every delay in the machine is legislated, so a cart, the save file it
// started with and one pad word a frame reconstruct a session exactly
// (zeta/tape.py). This module writes that tape while the game runs, into
// the Pocket's SRAM -- 256 KiB wired to the core and tied off since the
// first build -- and answers the bridge when the OS reads it back as a
// nonvolatile slot on the way out.
//
// IT NEVER TOUCHES THE GAME'S CARD. The card is one channel with a
// legislated latency (spec.SD_LATENCY); a recorder that shared it could
// delay a game's own request, and then the session being recorded would
// not be the session that would have happened. The tape goes out by a
// different door: the OS reads this memory when the core exits.
//
// THE IMAGE is zeta/tape.py's ZTP2, word for word (encode() there is the
// reference; build 115 -- ZTP1 before, a 32-bit word and a 32-bit seal a
// run, filled his sessions at 16,381 runs). Four header words, then a
// stream of 16-bit halves, half h at SRAM word h (a tape word w is halves
// 2w, low, and 2w + 1). A run is ONE half when it flipped a single button
// of pad 1 and nobody else spoke -- 1 | bit << 11 | frames, to 2,047 --
// and otherwise 0 | more << 14 | frames, to 16,383, then pad 1, then
// pads 2, 3 and 4 when `more`. The form is chosen as the run begins; a
// run held to its limit goes on as a new one. Every eighth run, from the
// first, adds THE SEAL as its latest frame began (low half, high half),
// rewritten each frame the run is held (frontiers 41, 46).
//
// WHOLE AT EVERY INSTANT. The run being held is rewritten in place each
// frame -- one half-word, its count, then its seal if it has one -- and a
// new run writes the zero that ends the tape BEFORE itself, then the
// rest of its halves, and its own first half LAST (see NEW below): until
// that lands the tape still ends where it did. So there is no
// "finish" step: whenever the OS reads, or the power goes, what is there
// is a valid tape of everything up to the last frame.
//
// THE SRAM'S FIRST USE, and deliberately a slow one. Nothing about the
// part's speed has been measured on glass, so a write holds its address
// and data for five console clocks with WE low for two in the middle
// (39 ns at 51.84 MHz), and a read waits three clocks before it samples.
// The recorder needs a handful of accesses a frame out of 864,000 clocks.
// What this learns about the part is what program memory will need to
// know before it moves in.
`default_nettype none

module zeta_tape #(
    parameter LOG_WORDS = 15            // 2^15 32-bit words: 128 KiB of tape (build 108; 14 before)
) (
    input  wire        clk,             // the console clock
    input  wire        run,             // low while the cart loads
    // what the loader delivers, for the cart's sum
    input  wire        boot_we,
    input  wire [1:0]  boot_kind,       // 0 IMEM, 1 DMEM, 2 the segment
    input  wire [22:0] boot_addr,
    input  wire [31:0] boot_data,
    // the frame's pad word, as the machine latches it into REG_PAD
`ifdef F38_METER
    input  wire        meter_done,
`endif
    input  wire        pad_stb,
    input  wire [15:0] pad_word,
    input  wire [47:0] pad_xword,       // {pad 4, pad 3, pad 2}, the same instant
    // THE SEAL (spec.REG_SEAL) as this frame began: the last word of the
    // run this frame belongs to
    input  wire [31:0] seal_word,
    // THE COLLECTION HAS BEGUN (the OS is reading the tape out): record
    // nothing more. The bridge samples a core's read data four of ITS
    // clocks after the address lands -- far too soon for this memory --
    // so core_top fetches each word a read AHEAD, and a tape that was
    // still growing would be read with one frame missing from its
    // middle, which shifts every pad after it. Asynchronous; level.
    input  wire        freeze,
    // the bridge's read of tape word rd_addr: a toggle in, a toggle back
    input  wire        rd_req,
    input  wire [LOG_WORDS-1:0] rd_addr,
    output reg  [31:0] rd_data,
    output reg         rd_ack,
    // THE SRAM IS BORROWED (frontier 19): the program lives there now and
    // the console owns it; the recorder asks (g_req, held through a job)
    // and waits for the grant before each access. Its addresses are its
    // own -- core_top lifts them into the SRAM's top 128 KiB, above the
    // program's 128 KiB (build 108; the top 64 KiB before).
    output wire        g_req,
    input  wire        g_gnt,
    // the SRAM (both byte lanes always)
    output reg  [16:0] sram_a,
    output reg  [15:0] sram_do,
    output reg         sram_doe,
    input  wire [15:0] sram_di,
    output reg         sram_oe_n,
    output reg         sram_we_n
);
  `include "params.vh"

  localparam [31:0] MAGIC = 32'h5A545032;                 // 'ZTP2'
  localparam HW = LOG_WORDS + 1;                          // a half's index
  localparam [HW-1:0] FIRST = 8;                          // after the header
  localparam [HW-1:0] LAST  = {HW{1'b1}};                 // the final half
  localparam [13:0] FLIP_MAX = 14'h07FF, WHOLE_MAX = 14'h3FFF;

  // ---- the cart's sum: every word the loader delivers, except the
  // signature it writes about itself (two reserved DMEM windows that the
  // file holds as zeros). Never reset by the cart's own reset: it has to
  // survive the load it is summing. A reload is a full restart of the
  // core (deploy.MENU_SLOT), which starts this at zero again.
  reg [31:0] csum;
  initial csum = 32'd0;
  wire sig_w = (boot_kind == 2'd1) &&
               ((boot_addr >= LOADER_SIG  && boot_addr < LOADER_SIG  + 8) ||
                (boot_addr >= LOADER_SIG2 && boot_addr < LOADER_SIG2 + 8));
  always @(posedge clk) if (boot_we && !sig_w) csum <= csum + boot_data;

  // ---- what there is to do, as half-word accesses ----------------------
  //   HEAD  the four header words and the zero that ends an empty tape
  //   NEW   a run begins: the zero AFTER it first, then the rest of its
  //         halves, then its own first half -- in that order, so a tape
  //         read between any two writes still ends where it did
  //   HOLD  the held run's count, then its seal if it carries one
  //   READ  both halves of one word, for the bridge
  localparam [2:0] J_IDLE = 3'd0, J_HEAD = 3'd1, J_NEW = 3'd2,
                   J_HOLD = 3'd3, J_READ = 3'd4;
`ifdef F38_METER
  // Prefix grows up, timings down. Footer is the committed count.
  localparam [2:0] J_TIME=3'd5;
  reg [19:0] elapsed = 0;
  reg [19:0] held = 0;                // the frame just ended, until its three halves are written
  reg counting = 0, pending_time = 0;
  reg [HW-2:0] samples = 0;
  wire [HW-1:0] boundary = LAST - {samples,1'b0} - 2'd2;
  wire meter_busy = pending_time || job==J_TIME;
`endif
  reg [2:0]  job;
  reg [3:0]  step;                    // HEAD's half-word; READ's half
  reg [2:0]  o;                       // NEW and HOLD: the half, from the run's first
  reg [2:0]  ph;                      // the access's own beats
  reg        headed;                  // the header is down
  reg        full;                    // the tape reached its last half
  reg        first;                   // no run has begun yet
  reg [HW-1:0] idx;                   // the held run's first half
  reg [15:0] cur_pad;                 // (the last run's pad 1: zeros before the first)
  reg [47:0] cur_x;                   // pads 2, 3, 4 of the held run
  reg [13:0] cur_n;
  reg        cur_flip;                // the held run is one half: a button flipped
  reg [3:0]  cur_bit;                 // ...which one
  reg        cur_seal;                // the held run carries the seal
  reg [2:0]  rc;                      // runs begun, mod 8: the eighth carries the seal
  reg        pend_pad;                // a frame arrived mid-access
  reg [15:0] pend_word;
  reg [47:0] pend_x;
  reg [31:0] pend_seal;               // (held a whole frame: no second copy)
  wire       cur_more = |cur_x;       // the held run has pads 2-4
  wire       new_more = |pend_x;
  // a new run flips one button when pad 1 differs from the last run's in
  // exactly one bit and nobody else speaks
  wire [15:0] flipx = pend_word ^ cur_pad;
  wire       new_flip = !new_more && (flipx != 16'd0) && ((flipx & (flipx - 16'd1)) == 16'd0);
  wire [3:0] new_bit = {|(flipx & 16'hFF00), |(flipx & 16'hF0F0),
                        |(flipx & 16'hCCCC), |(flipx & 16'hAAAA)};
  wire       new_seal = (rc == 3'd0);
  // a run's halves: its own (1, 2 or 5) and the seal's two
  wire [2:0] cur_body = cur_flip ? 3'd1 : (cur_more ? 3'd5 : 3'd2);
  wire [2:0] cur_size = cur_body + (cur_seal ? 3'd2 : 3'd0);
  wire [2:0] new_size = (new_flip ? 3'd1 : (new_more ? 3'd5 : 3'd2)) + (new_seal ? 3'd2 : 3'd0);
  // where a new run would start, and whether it and the zero after it fit
  wire [HW-1:0] ni = first ? FIRST : idx + cur_size;
  wire [HW:0]   ne = {1'b0, ni} + new_size;
  reg [2:0]  fz_s;                    // freeze, synchronised
  reg [2:0]  rq_s;                    // rd_req, synchronised
  reg        pend_rd;
  reg [15:0] rd_lo;

  initial begin
    job = J_IDLE; step = 0; o = 0; ph = 0; headed = 0; full = 0; first = 1;
    idx = 0; cur_pad = 0; cur_n = 0; pend_pad = 0; pend_word = 0;
    cur_flip = 0; cur_bit = 0; cur_seal = 0; rc = 0;
    cur_x = 0; pend_x = 0; pend_seal = 0;
    rq_s = 0; fz_s = 0; pend_rd = 0; rd_ack = 0; rd_data = 0; rd_lo = 0;
    sram_a = 0; sram_do = 0; sram_doe = 0; sram_oe_n = 1; sram_we_n = 1;
  end

  // the half-word a job's step writes: {address, data}, and what follows it
  wire [HW-1:0] wh = idx + o;
  reg [16:0] wa;
  reg [15:0] wd;
  reg        w_last;                  // this access ends the job
  reg [2:0]  o_next;
  wire [2:0] o_up = (o == cur_size) ? 3'd1 : o + 3'd1;    // NEW: the zero, 1, 2, ..., 0
  always @(*) begin
    wa = {{(17 - HW){1'b0}}, wh}; wd = 16'd0; w_last = 1'b0; o_next = 3'd0;
    case (job)
      J_HEAD: begin
`ifdef F38_METER
        w_last = (step == 4'd9);
`else
        w_last = (step == 4'd8);
`endif
        wa = {13'd0, step};
        case (step)
          4'd0: wd = MAGIC[15:0];         4'd1: wd = MAGIC[31:16];
          4'd2: wd = LOADER_BUILD[15:0];  4'd3: wd = 16'd0;
          4'd4: wd = csum[15:0];          4'd5: wd = csum[31:16];
`ifdef F38_METER
          4'd6: wd = 16'd3;
          4'd9: begin wa = LAST; wd = 0; end
`else
          4'd6: wd = 16'd1;
`endif
               // flags: sealed (tape.SEALED)...
          4'd7: wd = 16'd8;               // ...every eighth run (tape.SEAL_EVERY)
          default: wd = 16'd0;            // ...and the tape's end
        endcase
      end
`ifdef F38_METER
      J_TIME: begin
        w_last = step==2;
        case(step)
          0: begin wa=boundary; wd=held[15:0]; end
          1: begin wa=boundary+1'b1; wd={12'hc38,held[19:16]}; end
          default: begin wa=LAST; wd=samples+1'b1; end
        endcase
      end
`endif
      J_NEW, J_HOLD: begin
        if (job == J_NEW && o == cur_size) wd = 16'd0;                 // the end, moved on
        else if (o == 3'd0) wd = cur_flip ? {1'b1, cur_bit, cur_n[10:0]}
                                          : {1'b0, cur_more, cur_n};  // the run's first half
        else if (o == cur_body) wd = pend_seal[15:0];                  // its seal
        else if (o == cur_body + 3'd1) wd = pend_seal[31:16];
        else case (o)
          3'd1: wd = cur_pad;
          3'd2: wd = cur_x[15:0];
          3'd3: wd = cur_x[31:16];
          default: wd = cur_x[47:32];
        endcase
        if (job == J_NEW) begin
          w_last = (o == 3'd0);                                        // its first half LAST
          o_next = (o_up == cur_size) ? 3'd0 : o_up;
        end else begin
          w_last = (o == 3'd0) ? !cur_seal : (o != cur_body);
          o_next = (o == 3'd0) ? cur_body : o + 3'd1;
        end
      end
      default: ;
    endcase
  end

  wire rq_edge = rq_s[2] ^ rq_s[1];
  assign g_req = (job != J_IDLE);

  always @(posedge clk) begin
    rq_s <= {rq_s[1:0], rd_req};
    fz_s <= {fz_s[1:0], freeze};
    if (rq_edge) pend_rd <= 1'b1;
`ifdef F38_METER
    // I_WF (pad_stb) is the second accepted frame edge. frame_done is
    // registered at I_FIN and observed one edge after that last edge.
    if (counting && !meter_done && !(&elapsed)) elapsed <= elapsed+1'b1;
    if (meter_done && counting) begin
      counting <= 0;
      if (!fz_s[2] && !full) begin pending_time <= 1; held <= elapsed; end
    end
    // A PAD IS NEVER REFUSED FOR THE METER (as sent, it was: a frame that ends inside the vblank is followed by the
    // next frame's pad three clocks later, the time's write was still pending, and that pad never reached the tape --
    // on exactly the frames that ran long). The finished time waits in `held`; the count starts again at once.
    if (pad_stb && run && !fz_s[2] && !full) begin counting<=1; elapsed<=20'd2; end
`endif
    if (pad_stb && run && !fz_s[2]) begin
      pend_pad <= 1'b1; pend_word <= pad_word; pend_x <= pad_xword;
      pend_seal <= seal_word;
    end

    case (job)
      J_IDLE: begin
        sram_we_n <= 1'b1; sram_oe_n <= 1'b1; sram_doe <= 1'b0;
        step <= 4'd0; ph <= 3'd0;
        if (run && !headed) job <= J_HEAD;
`ifdef F38_METER
        else if (pending_time && !pend_pad && !full) begin
          pending_time<=0;
          if (!fz_s[2]) job<=J_TIME;
        end
        else if (pend_pad && headed && !full && ni >= boundary) begin
          pend_pad<=0; full<=1;
        end
`endif
        else if (pend_pad && headed && !full) begin
          pend_pad <= pad_stb && run && !fz_s[2];   // (one arriving this very clock stays)
          if (first || pend_word != cur_pad || pend_x != cur_x
              || cur_n == (cur_flip ? FLIP_MAX : WHOLE_MAX)) begin
            // a new run -- unless there is no half left to end the tape in
`ifdef F38_METER
            if (ne >= {1'b0,boundary}) full<=1;
`else
            if (ne > {1'b0, LAST}) full <= 1'b1;
`endif
            else begin
              idx <= ni;
              first <= 1'b0;
              cur_pad <= pend_word; cur_x <= pend_x; cur_n <= 14'd1;
              cur_flip <= new_flip; cur_bit <= new_bit; cur_seal <= new_seal;
              rc <= rc + 3'd1;
              o <= new_size;          // (the zero first: new_size is the size it will have)
              job <= J_NEW;
            end
          end else begin
            cur_n <= cur_n + 14'd1;
            o <= 3'd0;
            job <= J_HOLD;
          end
        end
        else if (pend_rd) begin pend_rd <= rq_edge; job <= J_READ; end
      end

      J_READ: if (g_gnt) begin          // low half, then high: 3 beats each
        sram_doe <= 1'b0; sram_we_n <= 1'b1; sram_oe_n <= 1'b0;
        sram_a <= {{(16 - LOG_WORDS){1'b0}}, rd_addr, step[0]};
        ph <= ph + 3'd1;
        if (ph == 3'd3) begin
          ph <= 3'd0;
          if (!step[0]) begin rd_lo <= sram_di; step <= 4'd1; end
          else begin
            rd_data <= {sram_di, rd_lo};
            rd_ack <= ~rd_ack;
            sram_oe_n <= 1'b1;
            job <= J_IDLE;
          end
        end
      end

      default: if (g_gnt) begin         // a write: five beats a half-word
        sram_oe_n <= 1'b1;
        sram_a <= wa; sram_do <= wd; sram_doe <= 1'b1;
        sram_we_n <= !(ph == 3'd1 || ph == 3'd2);    // low for beats 2 and 3
        ph <= ph + 3'd1;
        if (ph == 3'd4) begin
          ph <= 3'd0;
          if (w_last) begin
`ifdef F38_METER
            if (job == J_TIME) samples<=samples+1'b1;
`endif
            if (job == J_HEAD) headed <= 1'b1;
            job <= J_IDLE;
          end
          step <= step + 4'd1;
          o <= o_next;
        end
      end
    endcase
  end
endmodule
`default_nettype wire
