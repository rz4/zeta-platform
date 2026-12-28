// zvm.v -- the Zeta CPU in silicon. Its behavior is DEFINED by zeta/vm.py;
// every branch here mirrors a branch there, and `zeta cross` holds the two
// bit-equal. All constants come from params.vh, generated from zeta/spec.py
// -- this file owns no numbers.
//
// Memories are BLOCK-RAM SHAPED: IMEM and DMEM reads are synchronous
// (address at one edge, data after the next), so Quartus can map them.
// The stack lives in registers. Cost: one cycle per instruction, two for
// load/loadi. Fuel counts INSTRUCTIONS, exactly as vm.py counts them.
`default_nettype none

module zvm #(
    parameter PAW = 20                // program address width: spec.VPM_BITS (build 125: the program may be the cart's)
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,        // pulse: run one frame from pc 0
    input  wire        vpm,          // spec.VPM_BASE latched nonzero: pc reaches a megaword; else IMEM's 32,768
    output reg         running,
    output reg         trapped,      // sticky: a trapped core skips frames
    // external DMEM port (boot writes, pad latch, GPU display-list reads);
    // reads are REGISTERED: data for ext_addr arrives after the next edge
    input  wire        ext_we,       // honored only while the VM is idle
    input  wire [13:0] ext_addr,
    input  wire [31:0] ext_wdata,
    output wire [31:0] ext_rdata,
    // THE SEAL (spec.REG_SEAL): every store the program makes is folded
    // into it, and so is an external write made while seal_ext is up
    // (the frame's number and the pads, as they are latched)
    input  wire        seal_ext,
    output reg  [31:0] seal,
    // THE PROGRAM IS IN THE SRAM (frontier 19): a miss asks zimem for its
    // line, and the refill arrives a word at a time
    output reg            ic_req,
    output reg  [PAW-1:3] ic_line,
    input  wire           ic_we,
    input  wire [2:0]     ic_wo,
    input  wire [31:0]    ic_wd,
    input  wire           ic_done,
    input  wire           ic_flush,
    // ISA GENERATION 5 (build 126): THE FAR MEMORY A WORD AT A TIME. ldf/stf
    // ask (vf_req, a pulse) and wait for the word's ack; the top level hands
    // the request to zfar while the VM runs (the movers are idle then)
    // ISA GENERATION 6 (build 127): THE LEASE. ldg/stg ask the same way, with vf_g high: the top level sends
    // them to the sequencer's vertex cache, idle while the VM runs, instead of the far memory
    output wire           vf_g,
    output wire           vf_req,       // (a pulse, the instruction's own cycle: tos and nos are
    output wire           vf_wr,        //  the address and the word then, latched by the top level)
    output wire [23:0]    vf_addr,
    output wire [31:0]    vf_wd,
    input  wire           vf_ack,
    input  wire [31:0]    vf_rd
);
  `include "params.vh"
  generate if (PAW != VPM_BITS) begin : paw_check
    PAW_must_equal_VPM_BITS_from_params_vh u_fail();    // (an elaboration error)
  end endgenerate

  // ---- THE INSTRUCTION CACHE (frontier 19) --------------------------------
  // 1,024 words, direct-mapped, four-word lines: 256 lines, a 5-bit tag
  // each. Measured on the law's own fetches over 2,400 frames of real play,
  // the worst frame missed 1,144 times -- 29,744 clocks, 3.4% of a frame.
  // A cache changes WHEN an instruction arrives, never what it does: the
  // cross holds the result bit-equal to vm.py, which has no cache at all.
  //
  // 4,096 NOW (2026-11-29): 1,024 lines, a 3-bit tag each. The yard and
  // the park walk far more program a frame than the 1,024 words this was
  // sized for on the lab (experiments/streams: 3.58 clocks an instruction
  // where one is the machine's own), and the sound gave back the blocks.
  // BACK TO 1,024 (FRONTIER 35). 4,096 words was 742 ALMs and 12 blocks --
  // the valid bits are flops and the tags sit beside them -- for 3% of
  // TND's busiest frame (458,383 clocks to 443,607). On a device with 200
  // ALMs left that is the dearest 3% on it.
  localparam CI = 10;                       // index bits: 1,024 words
  (* ramstyle = "M10K" *) reg [31:0] cdata [0:(1 << CI)-1];
`ifdef F46_PIN_RAMS
  (* ramstyle = "M10K" *)
`endif
  reg [PAW-CI-1:0] ctag [0:(1 << (CI-3))-1];
  reg [(1 << (CI-3))-1:0] cval;             // valid bits: flops, cleared at once
  reg [PAW-CI-1:0] tq;                      // the tag read beside iq
  reg              vq;                      // ...and its valid bit
  reg [PAW-1:0]    fa_r;                    // the address iq was fetched from
  wire tag_hit = vq && (tq == fa_r[PAW-1:CI]);
  initial cval = {(1 << (CI-3)){1'b0}};
`ifdef F46_PIN_RAMS
  (* ramstyle = "M10K" *)
`endif
  reg [31:0] dmem [0:DMEM_WORDS-1];
`ifdef ZETA_BAKE_CART
  initial $readmemh("cart_dmem.hex", dmem);   // deploy bakes the cart in;
`endif                                        // sim boots over the port
  // ---- THE STACK DIET ----------------------------------------------------
  // The law's stack is 64 words deep, but a stack machine only ever touches
  // its top two: every op reads tos/nos and pushes or pops one (storei
  // pops two). Held as registers that was a 64x32 file with TWO write
  // ports (swap writes both tops), three write indices and two variable
  // read ports -- 2,048 flops and ~15,900 ALUTs of crossbar, 58% of the
  // whole machine for a VM this small. So the top two ARE registers, and
  // everything beneath them lives in one M10K, exactly the shape the paint
  // FIFO was cured into at boot 62.
  reg [31:0] t0, t1;                 // tos and nos themselves
`ifdef F46_PIN_RAMS
  (* ramstyle = "M10K" *)
`endif
  reg [31:0] sbody [0:STACK_MAX-1];  // stack[i] for i <= sp-3
  reg [31:0] sq;                     // the body's registered read
  reg        fwd_v;                  // ...forwarded when that read collided
  reg [31:0] fwd_d;                  // with the same cycle's push
  wire [31:0] below = fwd_v ? fwd_d : sq;
  reg [6:0]  sp;
  // (build 119: SAID to be a logic memory. Read where it stands and written on the clock, it was left as
  //  240 registers and their sixteen-way choice -- the map report's "uninferred due to asynchronous read
  //  logic" -- on a device with no logic to spare; it is one logic memory, 32 x 20.)
  (* ramstyle = "MLAB, no_rw_check" *)
  reg [PAW-1:0] rstack [0:RSTACK_MAX-1];   // call/ret return addresses only;
  reg [4:0]  rsp;                      // resets every frame, like vm.py's rs
  reg [PAW-1:0] pc;
  reg [16:0] fuel;   // sized to FUEL's RANGE, not to its value
  reg [31:0] iq;                     // fetched instruction
  reg [31:0] dq;                     // DMEM port A data (VM loads)
  reg [31:0] eq;                     // DMEM port B data (ext reads)
  reg        ld_replace;             // pending load: 1 = loadi (replace tos)
  reg        ld_neg;                 // ISA 4: sinq's lower half-turn -- the word negated
  assign ext_rdata = eq;

  localparam V_FETCH = 3'd0, V_EXEC = 3'd1, V_LOAD = 3'd2, V_ST2 = 3'd3,
             V_MISS = 3'd4,                 // waiting on a line from the SRAM
             V_FARL = 3'd5, V_FARS = 3'd6;  // waiting on the far memory's word: ldf's, stf's
  reg [2:0] vst;

  wire [7:0]  op  = iq[31:24];
  wire signed [31:0] imm = {{8{iq[23]}}, iq[23:0]};
  wire signed [31:0] tos = t0;            // b of a binary op (popped first)
  wire signed [31:0] nos = t1;            // a
  wire signed [63:0] prod = nos * tos;    // operands extend to 64 bits
  wire imm_bad_addr = (imm < 0) || (imm >= DMEM_WORDS);
  wire tos_bad_addr = (tos < 0) || (tos >= DMEM_WORDS);
  wire tos_bad_far  = |tos[31:24];        // (FAR_WORDS: 2^24 -- the law's a >= FAR_WORDS, unsigned)
  wire tos_bad_lease = |tos[31:12];       // (LEASE_WORDS: 2^12, unsigned)
  generate if (LEASE_WORDS != 4096) begin : lease_check
    LEASE_WORDS_must_be_4096 u_fail();
  end endgenerate
  wire is_g   = (op == OP_LDG) || (op == OP_STG);
  wire is_ld  = (op == OP_LDF) || (op == OP_LDG);     // the far word's and the lease's: one wait, one handshake
  wire is_st  = (op == OP_STF) || (op == OP_STG);
`ifdef F38_RESTART
  // In-order refill, one owner. Prefix length at the RAM READ edge,
  // excluding a concurrent write (no mixed-port forwarding assumption).
  reg [2:0] committed;
  reg prefix_hit, just_done;
  wire hit = (prefix_hit || tag_hit) && !(ic_req && (is_ld || is_st));
`else
  wire hit = tag_hit;
`endif
  wire bad_w  = is_g ? tos_bad_lease : tos_bad_far;
  wire imm_bad_sh   = (imm < 0) || (imm > 31);
  // ISA GENERATION 3: jnz is jz with the test turned over; they share
  // every wire of it
  wire jc = (op == OP_JZ) || (op == OP_JNZ);
  wire jc_cond = (tos == 32'd0) == (op == OP_JZ);
  wire jz_taken = jc && (sp != 0) && jc_cond;
  // ISA GENERATION 2: the compare-and-branches pop both and jump on the
  // compare's failure (exactly `lt`/`eq` then `jz`); the unary ops and the
  // wide constant's halves are one cycle each
  wire j2 = (op == OP_JNLT) || (op == OP_JNE);
  wire j2_cond = (op == OP_JNLT) ? !(nos < tos) : (nos != tos);
  wire j2_taken = j2 && (sp >= 2) && j2_cond;
  wire signed [31:0] imm_z = {8'd0, iq[23:0]};
  wire ret_taken = (op == OP_RET) && (rsp != 0);
  wire [PAW-1:0] rtgt = rstack[rsp[3:0] - 4'd1];
  // (build 125: a jump's target is the immediate's low twenty bits on the cart's program, its low fifteen on IMEM's)
  wire [PAW-1:0] imm_pc = vpm ? imm[PAW-1:0] : {{(PAW - IMEM_BITS){1'b0}}, imm[IMEM_BITS-1:0]};
  // (the law's pc < VPM_WORDS, or < IMEM_WORDS: the bits above the program's width, not a compare -- the fit came
  //  out ONE LAB over with five 32-bit compares against a chosen limit)
  wire imm_far  = vpm ? (|imm[31:PAW]) : (|imm[31:IMEM_BITS]);
  wire rtgt_far = !vpm && (|rtgt[PAW-1:IMEM_BITS]);
  // vm.py checks 0 <= pc < IMEM_WORDS after every step: running off the end
  // of IMEM this instruction is a trap (its effects still apply, as there)
  wire pc_over = (vpm ? (pc == {PAW{1'b1}}) : (pc == {{(PAW - IMEM_BITS){1'b0}}, IMEM_WORDS[IMEM_BITS-1:0] - 1'b1})) &&
                 !(op == OP_HALT || op == OP_JMP || jz_taken || j2_taken ||
                   op == OP_CALL || ret_taken);
  wire [PAW-1:0] pc_seq = pc + 1'b1;

  // synchronous read addresses, presented combinationally, latched each edge
  wire [PAW-1:0] fetch_addr = (vst == V_EXEC && op == OP_JMP) ? imm_pc :
                           (vst == V_EXEC && op == OP_CALL) ? imm_pc :
                           (vst == V_EXEC && jz_taken)     ? imm_pc :
                           (vst == V_EXEC && ret_taken)    ? rtgt :
                           (vst == V_EXEC)                 ? pc_seq :
                                                             pc;
  // ISA GENERATION 4: sinq is a loadi whose address is its table's (imm) plus the quarter wave's index from the angle
  // on top -- a&255, or 256 less it in the second quarter -- and whose word is negated in the lower half-turn
  wire [8:0] sq_i = tos[8] ? (9'd256 - {1'b0, tos[7:0]}) : {1'b0, tos[7:0]};
  wire signed [31:0] sq_a = imm + $signed({23'd0, sq_i});
  wire sq_bad = (sq_a < 0) || (sq_a >= DMEM_WORDS);
  wire [13:0] dread_addr = (op == OP_LOADI) ? tos[13:0] : (op == OP_SINQ) ? sq_a[13:0] : imm[13:0];

  // This VM retires ONE INSTRUCTION PER CYCLE (vst sits in V_EXEC), so a
  // pop needs the word beneath nos on the very next edge -- the body read
  // must therefore be addressed from the sp this cycle is about to become,
  // not the one it has. That is the whole reason sp_nxt exists.
  wire binop = (op == OP_ADD) || (op == OP_SUB) || (op == OP_MUL) ||
               (op == OP_MULQ) || (op == OP_AND) || (op == OP_OR) ||
               (op == OP_XOR) || (op == OP_LT) || (op == OP_EQ);
  wire ex = running && (vst == V_EXEC) && (fuel != 0) && hit;
  assign vf_req  = ex && ((is_ld && !(sp == 0 || bad_w)) || (is_st && !(sp < 2 || bad_w)));
  assign vf_wr   = is_st;
  assign vf_g    = is_g;
  assign vf_addr = tos[23:0];
  assign vf_wd   = nos;
  wire do_push = ex && ((op == OP_PUSH && sp != STACK_MAX) ||
                        (op == OP_PUSHH && sp != STACK_MAX) ||
                        (op == OP_DUP  && sp != 0 && sp != STACK_MAX) ||
                        (op == OP_OVER && sp >= 2 && sp != STACK_MAX));
  wire do_lpush = running && (vst == V_LOAD) && !ld_replace;
  wire do_pop = (ex && ((op == OP_STORE  && !(imm_bad_addr || sp == 0)) ||
                        (op == OP_STOREI && !(sp < 2 || tos_bad_addr)) ||
                        (is_st && !(sp < 2 || bad_w)) ||
                        (op == OP_DROP && sp != 0) ||
                        (jc && sp != 0) ||
                        (j2 && sp >= 2) ||
                        (binop && sp >= 2))) ||
                (running && (vst == V_ST2));   // storei's (and stf's) second pop
  wire [6:0] sp_nxt = (do_push || do_lpush) ? sp + 1'b1 :
                      do_pop                ? sp - 1'b1 : sp;
  wire [5:0] rd_i = sp_nxt[5:0] - 6'd3;
  wire       sb_we = do_push || do_lpush;
  wire [5:0] sb_wa = sp[5:0] - 6'd2;
  always @(posedge clk) begin
    if (sb_we) sbody[sb_wa] <= t1;      // the old nos sinks into the body
    sq    <= sbody[rd_i];
    fwd_v <= sb_we && (sb_wa == rd_i);  // a push always collides with the
    fwd_d <= t1;                        // read it makes necessary
  end

  `define TRAP begin trapped <= 1'b1; running <= 1'b0; vst <= V_FETCH; end

  // DMEM: Intel's two-process true-dual-port template, so it maps to M10K
  // (anything port-richer melts into a third of the FPGA as loose logic).
  // Port A is the VM's -- load/loadi read or store/storei write, never the
  // same cycle. Port B is the external port's -- GPU reads, boot/pad
  // writes, also never the same cycle by construction.
  wire st_store  = running && vst == V_EXEC && fuel != 0 && hit &&
                   op == OP_STORE  && !(imm_bad_addr || sp == 0);
  wire st_storei = running && vst == V_EXEC && fuel != 0 && hit &&
                   op == OP_STOREI && !(sp < 2 || tos_bad_addr);
  // ISA GENERATION 3: seti is a store whose value is in the instruction
  // (iq[23:14]) and whose address cannot be bad; the stack is not touched.
  // It rides port A and is sealed with the rest.
  wire st_seti   = running && vst == V_EXEC && fuel != 0 && hit &&
                   op == OP_SETI;
  wire        a_we   = st_store || st_storei || st_seti;
  wire [13:0] a_addr = a_we ? ((st_store || st_seti) ? imm[13:0] : tos[13:0]) : dread_addr;
  wire [31:0] a_data = st_seti ? {22'd0, iq[23:14]} : st_store ? tos : nos;
  always @(posedge clk) begin
    if (a_we) dmem[a_addr] <= a_data;
`ifdef F39_DMEM_CE
    // Port A's read result is consumed only in V_LOAD. Keep the enable
    // independent of hit and fuel to avoid extending their timing cone.
    else if (running && vst == V_EXEC &&
             (op == OP_LOAD || op == OP_LOADI || op == OP_SINQ))
      dq <= dmem[a_addr];
`else
    else dq <= dmem[a_addr];
`endif
  end
  always @(posedge clk) begin
    if (ext_we && !running) dmem[ext_addr] <= ext_wdata;
    else eq <= dmem[ext_addr];
  end
  // seal <- ((seal rotated left 5) xor address) + value: one adder, fed
  // from the registers a store is made of
  wire        f_we = a_we || (ext_we && !running && seal_ext);
  wire [13:0] f_a  = a_we ? a_addr : ext_addr;
  wire [31:0] f_d  = a_we ? a_data : ext_wdata;
  initial seal = 32'd0;
  always @(posedge clk)
    if (!rst_n) seal <= 32'd0;
    else if (f_we) seal <= ({seal[26:0], seal[31:27]} ^ {18'd0, f_a}) + f_d;

`ifdef F39_SKEW
  // Rotate each 1K-word region by -12 lines per region number.
  // Low two set bits stay untouched. Tags and word offsets are unchanged.
  function [6:0] f39_set(input [PAW-1:3] ln);
    reg [4:0] bank;
    begin
      bank = ln[9:5] - ln[14:10] - {ln[13:10],1'b0};
      f39_set = {bank,ln[4:3]};
    end
  endfunction
  wire [6:0] fetch_set = f39_set(fetch_addr[PAW-1:3]);
  wire [6:0] fill_set  = f39_set(ic_line);
`else
  wire [6:0] fetch_set = fetch_addr[CI-1:3];
  wire [6:0] fill_set  = ic_line[CI-1:3];
`endif

  always @(posedge clk) begin
    // THE CACHE: a refill writes, the fetch reads (a simple dual port)
    if (ic_we) cdata[{fill_set, ic_wo}] <= ic_wd;
    iq   <= cdata[{fetch_set,fetch_addr[2:0]}];
    tq   <= ctag[fetch_set];
`ifdef F38_RESTART
    if (!rst_n || ic_done || ic_flush || !ic_req) committed <= 0;
    else if (ic_we) committed <= ic_wo + 3'd1;
    just_done <= rst_n && ic_done;
    prefix_hit <= rst_n && ic_req && !ic_flush &&
                  fetch_addr[PAW-1:3] == ic_line && fetch_addr[2:0] < committed;
    vq <= cval[fetch_set] && !ic_flush &&
          !(ic_req && fetch_set == fill_set);
`else
    vq   <= cval[fetch_set] && !(ic_we || ic_done || ic_flush);
`endif
    fa_r <= fetch_addr;
    if (ic_done) begin
      ctag[fill_set] <= ic_line[PAW-1:CI];
      cval[fill_set] <= 1'b1;
      ic_req <= 1'b0;
    end
    if (ic_flush) cval <= {(1 << (CI-3)){1'b0}};

    if (!rst_n) begin
      running <= 1'b0; trapped <= 1'b0; sp <= 0; pc <= 0; fuel <= 0;
      vst <= V_FETCH; ic_req <= 1'b0;
    end else if (start && !trapped && !running) begin
      running <= 1'b1; pc <= 0; sp <= 0; rsp <= 0; fuel <= FUEL[16:0];
      vst <= V_FETCH;                // one cycle to latch imem[0] into iq
    end else if (running) case (vst)
      V_FETCH: vst <= V_EXEC;
`ifdef F38_RESTART
      V_MISS: if (ic_done || (ic_we && ic_wo == pc[2:0])) vst <= V_FETCH;
`else
      V_MISS:  if (ic_done) vst <= V_FETCH;   // the line is in: fetch it again
`endif
      V_FARL:  if (vf_ack) begin t0 <= vf_rd; vst <= V_EXEC; end   // ldf: the word replaces the address
      V_FARS:  if (vf_ack) vst <= V_ST2;      // stf: written; its second pop as storei's
      V_LOAD: begin                  // dq now holds the loaded word
        t0 <= ld_neg ? (32'd0 - dq) : dq;   // (the body write rides do_lpush; sinq's lower half negated)
        if (!ld_replace) begin t1 <= t0; sp <= sp + 1'b1; end
        vst <= V_EXEC;               // iq refetched from the updated pc
      end
      V_ST2: begin                   // storei's second pop: the body read
        t0 <= t1;                    // issued last cycle is exactly the
        t1 <= below;                 // word it needs
        sp <= sp - 1'b1;
        vst <= V_EXEC;
      end
      default: begin                 // V_EXEC: one vm.py loop iteration
        if (fuel == 0) begin running <= 1'b0; vst <= V_FETCH; end
        else if (!hit) begin         // a miss: nothing happens, the line comes
`ifdef F38_RESTART
          // Retain line ownership even on a branch or a FAR operation.
          if (ic_req || just_done)
            vst <= V_FETCH;
          else
`endif
          begin ic_req <= 1'b1; ic_line <= fa_r[PAW-1:3]; vst <= V_MISS; end
        end
        else begin
          fuel <= fuel - 1'b1;
          pc <= pc_seq;
          if (pc_over) `TRAP
          case (op)
            OP_HALT: begin running <= 1'b0; vst <= V_FETCH; end
            OP_PUSH:
              if (sp == STACK_MAX) `TRAP
              else begin t0 <= imm; t1 <= t0; sp <= sp + 1'b1; end
            OP_LOAD:
              if (imm_bad_addr || sp == STACK_MAX) `TRAP
              else begin ld_replace <= 1'b0; ld_neg <= 1'b0; vst <= V_LOAD; end
            OP_LOADI:
              if (sp == 0 || tos_bad_addr) `TRAP
              else begin ld_replace <= 1'b1; ld_neg <= 1'b0; vst <= V_LOAD; end
            OP_SINQ:                 // ISA 4: a loadi by the quarter wave
              if (sp == 0 || sq_bad) `TRAP
              else begin ld_replace <= 1'b1; ld_neg <= tos[9]; vst <= V_LOAD; end
            OP_STORE:                // the write itself rides DMEM port A
              if (imm_bad_addr || sp == 0) `TRAP
              else begin sp <= sp - 1'b1; t0 <= t1; t1 <= below; end
            OP_LDF, OP_LDG:          // ISA 5/6: the far memory's word or the lease's, the machine waiting on it
              if (sp == 0 || bad_w) `TRAP
              else vst <= V_FARL;
            OP_STF, OP_STG:          // ISA 5/6: nos into far[tos] or lease[tos]; pops two, as storei
              if (sp < 2 || bad_w) `TRAP
              else begin
                sp <= sp - 1'b1; t0 <= t1; t1 <= below;
                vst <= V_FARS;
              end
            OP_STOREI:               // pops two: one here, one in V_ST2
              if (sp < 2 || tos_bad_addr) `TRAP
              else begin
                sp <= sp - 1'b1; t0 <= t1; t1 <= below;
                vst <= V_ST2;
              end
            OP_ADD, OP_SUB, OP_MUL, OP_MULQ, OP_AND, OP_OR, OP_XOR,
            OP_LT, OP_EQ:
              if (sp < 2) `TRAP
              else begin
                case (op)            // the result IS the new tos, and the
                  OP_ADD:  t0 <= nos + tos;      // word beneath rises out
                  OP_SUB:  t0 <= nos - tos;      // of the body
                  OP_MUL:  t0 <= prod[31:0];
                  OP_MULQ: t0 <= prod[47:16];
                  OP_AND:  t0 <= nos & tos;
                  OP_OR:   t0 <= nos | tos;
                  OP_XOR:  t0 <= nos ^ tos;
                  OP_LT:   t0 <= (nos < tos) ? 32'd1 : 32'd0;
                  default: t0 <= (nos == tos) ? 32'd1 : 32'd0;
                endcase
                t1 <= below;
                sp <= sp - 1'b1;
              end
            OP_PUSHH:
              if (sp == STACK_MAX) `TRAP
              else begin t0 <= {iq[23:0], 8'd0}; t1 <= t0; sp <= sp + 1'b1; end
            OP_ORI:
              if (sp == 0) `TRAP
              else t0 <= tos | imm_z;
            OP_ABS:
              if (sp == 0) `TRAP
              else t0 <= tos[31] ? (32'd0 - tos) : tos;
            OP_NEG:
              if (sp == 0) `TRAP
              else t0 <= 32'd0 - tos;
            OP_MINI:
              if (sp == 0) `TRAP
              else t0 <= (tos < imm) ? tos : imm;
            OP_MAXI:
              if (sp == 0) `TRAP
              else t0 <= (tos < imm) ? imm : tos;
            OP_JNLT, OP_JNE:            // pops two: one here, one in V_ST2
              if (sp < 2) `TRAP
              else begin
                sp <= sp - 1'b1; t0 <= t1; t1 <= below;
                vst <= V_ST2;
                if (j2_cond) begin
                  if (imm < 0 || imm_far) `TRAP
                  else pc <= imm_pc;
                end
              end
            OP_SHL:
              if (sp == 0 || imm_bad_sh) `TRAP
              else t0 <= tos << imm[4:0];
            OP_SHR:
              if (sp == 0 || imm_bad_sh) `TRAP
              else t0 <= tos >>> imm[4:0];
            OP_DUP:
              if (sp == 0 || sp == STACK_MAX) `TRAP
              else begin t1 <= t0; sp <= sp + 1'b1; end   // dup: t0 stays
            OP_DROP:
              if (sp == 0) `TRAP
              else begin sp <= sp - 1'b1; t0 <= t1; t1 <= below; end
            OP_SWAP:
              if (sp < 2) `TRAP
              else begin t0 <= t1; t1 <= t0; end   // swap: now free
            OP_OVER:
              if (sp < 2 || sp == STACK_MAX) `TRAP
              else begin t0 <= t1; t1 <= t0; sp <= sp + 1'b1; end
            OP_JMP:
              if (imm < 0 || imm_far) `TRAP
              else pc <= imm_pc;
            OP_ADDK:                 // tos + imm: `push` then `add`
              if (sp == 0) `TRAP
              else t0 <= tos + imm;
            OP_SETI: ;               // (the write rides DMEM port A)
            OP_JZ, OP_JNZ:
              if (sp == 0) `TRAP
              else begin
                sp <= sp - 1'b1; t0 <= t1; t1 <= below;
                if (jc_cond) begin
                  if (imm < 0 || imm_far) `TRAP
                  else pc <= imm_pc;
                end
              end
            OP_CALL:
              if (rsp == RSTACK_MAX || imm < 0 || imm_far) `TRAP
              else begin
                rstack[rsp[3:0]] <= pc_seq;
                rsp <= rsp + 1'b1;
                pc <= imm_pc;
              end
            OP_RET:                    // a stored address can only be out
              if (rsp == 0) `TRAP      // of range via a call at the last
              else begin               // IMEM word: vm.py's post-step pc
                rsp <= rsp - 1'b1;     // check trips there, so trap too
                if (rtgt_far) `TRAP
                else pc <= rtgt;
              end
            default: `TRAP
          endcase
        end
      end
    endcase
  end

endmodule
`default_nettype wire
