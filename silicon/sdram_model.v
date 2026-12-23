// sdram_model.v -- a protocol-CHECKING model of the Pocket's SDRAM, in
// cram_sync_chip.v's tradition: it refuses on violations instead of being
// a memory with the right pin names. This model IS the sim-tier
// definition of the protocol zfar.v speaks; the hardware tier stays
// [assumed] until glass.
//
// The chip's clock is the console's, inverted: everything here happens on
// the FALLING edge of clk.
//
// Checks: nothing but the power-on sequence before the mode register is
// written (precharge all, at least two refreshes, a mode of CAS latency 2
// and burst length 1); no ACTIVATE on an open bank or within tRP of its
// precharge; no READ or WRITE on a closed bank or within tRCD of its
// activate; no command but NOP within tRFC of a refresh; no PRECHARGE
// within tWR of a write, nor the clock after a read (it would cut the
// data off); the controller not driving the bus when read
// data is on it; and refresh never more than MAX_OWED behind.
//
// The memory starts at zero, as the law's far memory does.
`default_nettype none

module sdram_model #(
    parameter T_RCD = 2, T_RP = 2, T_RFC = 6, T_WR = 2,
    parameter REF_EVERY = 405,          // 64 ms / 8,192 at 51.84 MHz
    parameter MAX_OWED = 64
) (
    input  wire        clk,
    input  wire [12:0] a,
    input  wire [1:0]  ba,
    input  wire [15:0] dq_i,            // from the controller
    input  wire        dq_oe,           // ...when it drives
    output reg  [15:0] dq_o,            // to the controller (below: late)
    input  wire        ras_n, cas_n, we_n,
    output reg         violation
);
  reg [15:0] mem [0:(1 << 25) - 1];
  wire [2:0] c = {ras_n, cas_n, we_n};
  localparam [2:0] C_NOP = 3'b111, C_ACT = 3'b011, C_RD = 3'b101,
                   C_WR = 3'b100, C_PRE = 3'b010, C_REF = 3'b001,
                   C_MRS = 3'b000;
  reg        moded, palled;
  reg [3:0]  refs;
  reg [3:0]  open;
  reg [12:0] row [0:3];
  integer    since_act [0:3], since_pre [0:3], since_wr [0:3];
  integer    since_ref, ref_t, owed;
  // THE WORD ARRIVES LATE AND STAYS A LITTLE (build 114). The part drives a
  // READ's word from its edge after the READ's, but valid only an access
  // time later, and holds it a hold time past the edge after that. Here:
  // on the bus from the controller's rising edge between the two (as late
  // as the access time could make it, over the trip out and back) until
  // its next rising edge. A controller that samples on its rising edge two
  // clocks after the READ (builds 109-113) reads the word before; zfar's
  // falling edge between reads this one.
  reg [15:0] dq_n;                      // ...on the part's own pins
  always @(posedge clk) dq_o <= dq_n;
  reg [15:0] p1;                        // the CAS-latency pipe: a READ taken
  reg        v1, vo;                    // at one edge is on the bus from the
                                        // next until the one after (CL 2)
  integer    k;

  initial begin
    violation = 1'b0; moded = 1'b0; palled = 1'b0; refs = 4'd0;
    open = 4'd0; v1 = 1'b0; vo = 1'b0; dq_o = 16'd0; dq_n = 16'd0;
    since_ref = 1000; ref_t = 0; owed = 0;
    for (k = 0; k < 4; k = k + 1) begin
      since_act[k] = 1000; since_pre[k] = 1000; since_wr[k] = 1000;
    end
  end

  task bad(input [511:0] why);
    begin
      if (!violation) $display("SDRAM VIOLATION: %0s (a=%h ba=%h)", why, a, ba);
      violation = 1'b1;
    end
  endtask

  always @(negedge clk) begin
    for (k = 0; k < 4; k = k + 1) begin
      // (they stop: a bank left alone for 2^31 clocks -- forty seconds of
      // a cart that never touches it -- rolled over to a negative age, and
      // its next command was refused as too soon)
      if (since_act[k] < 1000) since_act[k] = since_act[k] + 1;
      if (since_pre[k] < 1000) since_pre[k] = since_pre[k] + 1;
      if (since_wr[k] < 1000) since_wr[k] = since_wr[k] + 1;
    end
    if (since_ref < 1000) since_ref = since_ref + 1;
    if (moded) begin
      ref_t = ref_t + 1;
      if (ref_t >= REF_EVERY) begin ref_t = 0; owed = owed + 1; end
      if (owed > MAX_OWED) bad("refresh starved");
    end
    // read data out, CAS latency 2
    dq_n <= p1; vo <= v1; v1 <= 1'b0;
    if (vo && dq_oe) bad("bus fight: controller drives during read data");

    if (c != C_NOP && since_ref < T_RFC) bad("command inside tRFC");
    case (c)
      C_PRE: begin
        if (v1) bad("precharge cuts a read short");
        if (a[10]) begin
          for (k = 0; k < 4; k = k + 1) begin
            if (since_wr[k] < T_WR) bad("precharge inside tWR");
            since_pre[k] = 0;
          end
          open <= 4'd0; palled <= 1'b1;
        end else begin
          if (since_wr[ba] < T_WR) bad("precharge inside tWR");
          open[ba] <= 1'b0; since_pre[ba] = 0;
        end
      end
      C_REF: begin
        if (v1 || vo) bad("refresh with read data on its way");
        if (open != 4'd0) bad("refresh with a row open");
        if (!palled) bad("refresh before precharge-all");
        since_ref = 0;
        if (!moded) refs <= refs + 4'd1;
        else if (owed > 0) owed = owed - 1;
      end
      C_MRS: begin
        if (ba == 2'b00) begin
          if (refs < 4'd2) bad("mode before two refreshes");
          if (a[6:4] != 3'd2 || a[2:0] != 3'd0) bad("mode is not CL2, BL1");
          moded <= 1'b1;
        end
      end
      C_ACT: begin
        if (!moded) bad("activate before the mode register");
        if (open[ba]) bad("activate on an open bank");
        if (since_pre[ba] < T_RP) bad("activate inside tRP");
        open[ba] <= 1'b1; row[ba] <= a; since_act[ba] = 0;
      end
      C_RD: begin
        if (!open[ba]) bad("read on a closed bank");
        if (since_act[ba] < T_RCD) bad("read inside tRCD");
        p1 <= mem[{ba, row[ba], a[9:0]}]; v1 <= 1'b1;
      end
      C_WR: begin
        if (!open[ba]) bad("write on a closed bank");
        if (since_act[ba] < T_RCD) bad("write inside tRCD");
        if (!dq_oe) bad("write with the bus undriven");
        mem[{ba, row[ba], a[9:0]}] <= dq_i; since_wr[ba] = 0;
      end
      default: ;
    endcase
  end
endmodule
`default_nettype wire
