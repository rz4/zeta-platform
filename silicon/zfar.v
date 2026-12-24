// zfar.v -- THE FAR MEMORY: the Pocket's SDRAM, a word at a time.
//
// Sixty-four megabytes wired to the core and tied off since the first
// build. This is its first use and deliberately a plain one: the mover
// asks for one 32-bit word, read or written, and waits. Nothing draws
// from this memory; no pixel and no sample ever waits on it; a frame's
// time depends on it only through moves the cart itself asked for
// (spec.FAR_GO), at the mover's own instant.
//
// THE PART (the Pocket's: 32M x 16, four banks of 8,192 rows of 1,024
// columns). A 32-bit word is two 16-bit columns of one row, low half
// first, so a word never straddles a row:
//
//     word address a[23:0]  ->  bank a[23:22], row a[21:9], columns
//                               {a[8:0], 0} and {a[8:0], 1}
//
// HOW IT IS DRIVEN. Burst length one, CAS latency two, one command a
// clock: a row is opened once and stays open while the words asked for
// keep landing in it, which is what a mover's run of consecutive words
// does. A word in an open row is 4 clocks to read and 4 to write; a new
// row costs a precharge and an activate first.
//
// REFRESH is the controller's own business and never the law's: a
// timer owes one every REF_EVERY clocks, and they are paid between
// words. A word asked for while one is being paid waits a dozen clocks.
// That moves WHEN a move finishes, never what it moves.
//
// THE CLOCK THE CHIP SEES is this one inverted (zeta_top's dram_clk), so
// what leaves here on a rising edge is steady at the chip's, and what
// the chip launches is sampled here on the falling edge that is the
// chip's own next edge -- t+2.5 after the READ's (CAS latency 2; build
// 114 -- before it, the rising edge at t+2, half a clock sooner). [ASSUMED until glass: nothing
// about this part's timing has been measured on the Pocket. The model
// in sdram_model.v is the sim-tier definition of the protocol this
// speaks, as cram_sync_chip.v was for the PSRAM.]
//
// ZERO AT POWER-ON, BY LAW. The far memory reads as zeros until written
// (spec.FAR_GO); the part powers up holding anything. With CLEAR set the
// controller writes every row before it answers its first request --
// 33.5 million columns, about two thirds of a second. The simulation's
// part starts at zero and CLEAR is 0 there.
`default_nettype none

module zfar #(
    parameter CLEAR = 1,
    parameter INIT_WAIT = 12000,       // 200 us at 51.84 MHz, and some
    parameter REF_EVERY = 380          // 8,192 refreshes in 60 ms
) (
    input  wire        clk,
    input  wire        clk_rd,         // clk half a clock late (below)
    input  wire        rst_n,
    // req is a pulse. A WRITE is one word, and ack is its pulse. A READ is
    // a RUN of rlen words from addr: an ack a word, in order, rdata valid
    // with each -- two clocks apart while the run stays in one row, the
    // commands going out back to back and the halves coming in behind.
    input wire physical,
    output wire side_read, side_write,
    output wire [14:0] side_addr, output wire [31:0] side_data,
    input wire side_done, input wire [31:0] side_rd,
    input  wire        req,
    input  wire        wr,
    input  wire [12:0] rlen,
    input  wire [23:0] addr,
    input  wire [31:0] wdata,
    output reg         ack,
    output reg  [31:0] rdata,
    output wire        ready,          // past the power-on sequence
    // the part's pins (the data bus as out / enable / in)
    // (HELD AT THE PINS, build 111. Every register that drives the part or
    // samples it was wherever the fitter put it: the fit report of builds
    // 109 and 110 both say "Input Register no, Output Register no" on
    // dram_*, and no timing constraint covers them. On build 110's fit the
    // player saw the far memory's plates go wrong and the game freeze --
    // SUPPOSED to be this, not shown. They stay in the I/O cells now, as
    // cram_burst's r_data does -- frontier 44.)
    (* altera_attribute = "-name FAST_OUTPUT_REGISTER ON" *)
    output reg  [12:0] sd_a,
    (* altera_attribute = "-name FAST_OUTPUT_REGISTER ON" *)
    output reg  [1:0]  sd_ba,
    (* altera_attribute = "-name FAST_OUTPUT_REGISTER ON" *)
    output reg  [15:0] sd_dq_o,
    (* altera_attribute = "-name FAST_OUTPUT_ENABLE_REGISTER ON" *)
    output reg         sd_dq_oe,
    input  wire [15:0] sd_dq_i,
    (* altera_attribute = "-name FAST_OUTPUT_REGISTER ON" *)
    output reg         sd_ras_n,
    (* altera_attribute = "-name FAST_OUTPUT_REGISTER ON" *)
    output reg         sd_cas_n,
    (* altera_attribute = "-name FAST_OUTPUT_REGISTER ON" *)
    output reg         sd_we_n
);
  // {ras_n, cas_n, we_n}
  localparam [2:0] C_NOP = 3'b111, C_ACT = 3'b011, C_RD = 3'b101,
                   C_WR = 3'b100, C_PRE = 3'b010, C_REF = 3'b001,
                   C_MRS = 3'b000;
  // CAS latency 2, sequential, burst length 1
  localparam [12:0] MODE = 13'b000_0_00_010_0_000;

  localparam [4:0] S_BOOT = 0, S_PALL = 1, S_REF0 = 2, S_MRS = 3,
                   S_EMRS = 4, S_CLR = 5, S_CLRW = 6, S_CLRP = 7,
                   S_IDLE = 8, S_PRE = 9, S_ACT = 10, S_RD0 = 11,
                   S_RD1 = 12, S_WR0 = 14, S_WR1 = 15,
                   S_WRW = 16, S_RFP = 17, S_RF = 18, S_WAIT = 19;
  reg [4:0]  st, st_after;
  reg [15:0] cnt;                      // waits
  reg [3:0]  nref;                     // power-on refreshes left
  reg        pend, p_wr;
  reg [23:0] p_addr;
  reg [31:0] p_wdata;
  reg        open;                     // a row is open
  reg [14:0] open_row;                 // {bank, row}
  reg [8:0]  ref_t;
  reg [3:0]  owed;
  reg [14:0] c_row;                    // the power-on clear's cursor
  reg [9:0]  c_col;
  reg [12:0] p_left;                   // words of a read run still to ask
  reg        t0v, t0h, q1v, q1h;       // a READ's half, on its way back: the
                                       // command at clock t, the data at t+2
  // ...sampled AT THE PINS by a register that does nothing else (so it
  // can sit in the I/O cell), and taken into rdata at t+3: a word's ack
  // is one clock later than build 110's.
  //
  // ON THE FALLING EDGE, build 114. The chip's clock is ours inverted, so
  // it drives a READ's word from its edge at t+1.5 (our falling edge),
  // valid an access time later (tAC, about 6 ns, plus the trip out and
  // back), and holds it until a little after its edge at t+2.5. Builds
  // 109-113 sampled on OUR rising edge at t+2: half a clock (9.6 ns) after
  // the chip's edge, against 6 ns of access time and whatever the clock
  // and the data spent on the way -- the near end of the window. Build
  // 112 wrote 295 words of a film with bit 6 wrong; build 113, the
  // register moved to the pin, broke the game in 4.5 seconds. The
  // falling edge at t+2.5 is the window's far end at the chip's own
  // edge, where the word is still held for the chip's hold time (tOH)
  // plus the clock's trip: a full clock after the word began, not half.
  // core_constraints.sdc now says these numbers to the timing analyser.
  // (No dont_retime: Quartus reads it as USER_DONT_TOUCH and then will not
  //  pack the register into the pin -- fits 111, 113, 114a/b all said "Can't
  //  pack node dq_in". The I/O cell is the whole point.)
  (* altera_attribute = "-name FAST_INPUT_REGISTER ON" *)
  reg [15:0] dq_in;
  reg        r2v, r2h;

  // The high FAR window starts at a row boundary. Re-check after
  // every row, including a burst crossing into the SRAM window.
  localparam [4:0] S_SIDE=20;
  reg raw;
  wire divert = !raw && (&p_addr[23:15]);
  assign side_read = st==S_SIDE && !p_wr;
  assign side_write = st==S_IDLE && owed==0 && pend && divert && p_wr;
  assign side_addr = p_addr[14:0];
  assign side_data = p_wdata;
  wire [14:0] want_row = p_addr[23:9];
  wire [9:0]  want_col = {p_addr[8:0], 1'b0};
  assign ready = (st >= S_IDLE);

  task cmd(input [2:0] c);
    begin sd_ras_n <= c[2]; sd_cas_n <= c[1]; sd_we_n <= c[0]; end
  endtask
  // hold NOPs for n clocks, then go to s
  task hold(input [15:0] n, input [4:0] s);
    begin cnt <= n; st_after <= s; st <= S_WAIT; end
  endtask

  // clk_rd is clk half a clock late: on the Pocket a PLL output at 180
  // degrees, so dq_in is a rising-edge register the fitter will put in
  // the pin's cell (it would not take a falling-edge one: fit 114a, 6.8 ns
  // of routing and -0.36 ns); in simulation, ~clk.
  always @(posedge clk_rd) dq_in <= sd_dq_i;    // t+2.5 (above)

  always @(posedge clk) begin
    ack <= 1'b0;
    cmd(C_NOP);
    sd_dq_oe <= 1'b0;
    t0v <= 1'b0; q1v <= t0v; q1h <= t0h;
    r2v <= q1v; r2h <= q1h;
    if (r2v) begin
      if (!r2h) rdata[15:0] <= dq_in;                // the low half lands
      else begin rdata[31:16] <= dq_in; ack <= 1'b1; end   // ...the high
    end
    // a refresh falls due on a timer and is paid when the bus is free
    if (ref_t == REF_EVERY[8:0] - 9'd1) begin
      ref_t <= 9'd0;
      if (owed != 4'd15) owed <= owed + 4'd1;
    end else ref_t <= ref_t + 9'd1;

    if (req) begin                     // one request at a time, by contract
      raw <= physical; pend <= 1'b1; p_wr <= wr; p_addr <= addr; p_wdata <= wdata;
      p_left <= wr ? 13'd1 : rlen;
    end

    if (!rst_n) begin
      st <= S_BOOT; cnt <= INIT_WAIT[15:0]; pend <= 1'b0; open <= 1'b0;
      t0v <= 1'b0; q1v <= 1'b0; r2v <= 1'b0; ack <= 1'b0;
      ref_t <= 9'd0; owed <= 4'd0; nref <= 4'd8;
      c_row <= 15'd0; c_col <= 10'd0;
      sd_a <= 13'd0; sd_ba <= 2'd0; sd_dq_o <= 16'd0;
    end else case (st)
      // ---- power on: wait, precharge all, eight refreshes, the mode -----
      S_BOOT: if (cnt == 0) st <= S_PALL; else cnt <= cnt - 16'd1;
      S_PALL: begin cmd(C_PRE); sd_a <= 13'h0400; hold(16'd3, S_REF0); end
      S_REF0: begin
        cmd(C_REF);
        nref <= nref - 4'd1;
        hold(16'd7, (nref == 4'd1) ? S_MRS : S_REF0);
      end
      S_MRS:  begin cmd(C_MRS); sd_ba <= 2'b00; sd_a <= MODE;
                    hold(16'd3, S_EMRS); end
      S_EMRS: begin cmd(C_MRS); sd_ba <= 2'b10; sd_a <= 13'd0;   // full array,
                    owed <= 4'd0;                                 // full drive
                    hold(16'd3, CLEAR ? S_CLR : S_IDLE); end
      // ---- the law's zeros: every row written once (CLEAR) -------------
      S_CLR: begin
        if (owed != 4'd0) begin
          owed <= owed - 4'd1; cmd(C_REF); hold(16'd7, S_CLR);
        end else begin
          cmd(C_ACT); sd_ba <= c_row[14:13]; sd_a <= c_row[12:0];
          c_col <= 10'd0; hold(16'd2, S_CLRW);
        end
      end
      S_CLRW: begin
        cmd(C_WR); sd_a <= {3'b000, c_col}; sd_dq_o <= 16'd0;
        sd_dq_oe <= 1'b1;
        c_col <= c_col + 10'd1;
        if (c_col == 10'd1023) hold(16'd2, S_CLRP);
      end
      S_CLRP: begin
        cmd(C_PRE); sd_a <= 13'h0400;
        c_row <= c_row + 15'd1;
        hold(16'd2, (c_row == 15'h7FFF) ? S_IDLE : S_CLR);
      end
      // ---- running ------------------------------------------------------
      S_IDLE: begin
        if (owed != 4'd0) st <= open ? S_RFP : S_RF;
        else if (pend) begin
          if (divert) st <= S_SIDE;
          else if (open && open_row == want_row) st <= p_wr ? S_WR0 : S_RD0;
          else st <= open ? S_PRE : S_ACT;
        end
      end
      S_SIDE: if(side_done) begin
        ack<=1; rdata<=side_rd;
        p_addr<=p_addr+1'b1; p_left<=p_left-1'b1;
        if(p_left==1) pend<=0;
        st<=S_IDLE;
      end
      S_PRE: begin cmd(C_PRE); sd_a <= 13'h0400; open <= 1'b0;
                   hold(16'd2, S_ACT); end
      S_ACT: begin
        cmd(C_ACT); sd_ba <= want_row[14:13]; sd_a <= want_row[12:0];
        open <= 1'b1; open_row <= want_row;
        hold(16'd2, p_wr ? S_WR0 : S_RD0);
      end
      // a read: two commands a word, word after word while the run stays
      // in this row. A row ends every 512 words at most -- 1,024 clocks,
      // under three refresh periods -- and the refreshes owed are paid
      // there, so a run never looks at the timer. Before anything else
      // may use the bus the last half is let land (two clocks; the part
      // would allow a precharge one clock sooner).
      S_RD0: begin cmd(C_RD); sd_a <= {3'b000, want_col};
                   t0v <= 1'b1; t0h <= 1'b0; st <= S_RD1; end
      S_RD1: begin
        cmd(C_RD); sd_a <= {3'b000, want_col | 10'd1};
        t0v <= 1'b1; t0h <= 1'b1;
        p_addr <= p_addr + 24'd1; p_left <= p_left - 13'd1;
        if (p_left == 13'd1) begin pend <= 1'b0; hold(16'd2, S_IDLE); end
        else if (p_addr[8:0] == 9'h1FF) hold(16'd2, S_IDLE);
        else st <= S_RD0;
      end
      // a write: two commands with their halves, then the write recovery
      S_WR0: begin cmd(C_WR); sd_a <= {3'b000, want_col};
                   sd_dq_o <= p_wdata[15:0]; sd_dq_oe <= 1'b1; st <= S_WR1; end
      S_WR1: begin cmd(C_WR); sd_a <= {3'b000, want_col | 10'd1};
                   sd_dq_o <= p_wdata[31:16]; sd_dq_oe <= 1'b1;
                   ack <= 1'b1; pend <= 1'b0;
                   hold(16'd2, S_IDLE); end
      // a refresh owed: close the row if one is open, refresh, wait
      S_RFP: begin cmd(C_PRE); sd_a <= 13'h0400; open <= 1'b0;
                   hold(16'd2, S_RF); end
      S_RF:  begin cmd(C_REF); owed <= owed - 4'd1; hold(16'd7, S_IDLE); end
      S_WAIT: if (cnt <= 16'd1) st <= st_after; else cnt <= cnt - 16'd1;
      default: st <= S_IDLE;
    endcase
  end
endmodule
`default_nettype wire

 // Frontier 36. Swap the low half of SRAM and the last 128 KiB of FAR.
 // The loader must never wait for SDRAM power-on clear. Copy only once,
 // when core_en promises that boot writes have stopped. Keep the recorder
 // on zimem's existing independent guest port throughout.
module z36 #(parameter CLEAR=1, INIT_WAIT=12000)(
 input wire clk,clk_rd,rst_n,core_en,
 input wire ic_req, input wire [14:3] ic_line,
 output wire ic_we,output wire [2:0] ic_wo,output wire [31:0] ic_wd,
 output wire ic_done,ic_flush,
 input wire prog_we,input wire [14:0] prog_addr,input wire [31:0] prog_wdata,
 output wire prog_busy,
 input wire g_req,output wire g_gnt,input wire [16:0] g_a,input wire [15:0] g_do,
 input wire g_doe,g_oe_n,g_we_n,
 output wire [16:0] sram_a,output wire [15:0] sram_do,output wire sram_doe,
 input wire [15:0] sram_di,output wire sram_oe_n,sram_we_n,
 input wire req,wr,input wire [12:0] rlen,input wire [23:0] addr,
 input wire [31:0] wdata,output wire ack,output wire [31:0] rdata,output wire ready,
 output wire [12:0] sd_a,output wire [1:0] sd_ba,output wire [15:0] sd_dq_o,
 output wire sd_dq_oe,input wire [15:0] sd_dq_i, output wire sd_ras_n,sd_cas_n,sd_we_n
);
 localparam BOOT=0, COPY=1, DRAIN=2, LIVE=3, FILL=4, PATCH=5;
 reg [2:0] state;
 reg [14:0] cursor;
 reg [2:0] off;
 reg landed;
 wire raw_ready,raw_ack,sbusy,sdone,scommit;
 wire [31:0] sdata;
 wire side_read,side_write;
 wire [14:0] side_addr;
 wire [31:0] side_data;
 wire clone_word = state==COPY && sdone;
 wire launch = state==LIVE && ic_req && !prog_we && !req;
 wire edit = state==LIVE && prog_we;
 wire private_req = clone_word || launch || edit;
 wire [14:0] private_addr = clone_word ? cursor : edit ? prog_addr : {ic_line,3'd0};
 assign ready = state>=LIVE;
 assign prog_busy = ready ? (prog_we || state==PATCH) : sbusy;
 assign ic_flush = state==PATCH && raw_ack;
 assign ic_we = state==FILL && raw_ack;
 assign ic_wd = rdata;
 assign ic_wo = off;
 assign ic_done = ic_we && (&off);
 assign ack = state==LIVE && raw_ack;

 zimem u_imem(.clk(clk),.ic_req(state==COPY || side_read),
   .ic_line(state==COPY ? cursor : side_addr),.ic_done(sdone),.ic_wd(sdata),
   .ic_we(),.ic_wo(),.ic_flush(scommit),
   .prog_we((state==BOOT && prog_we) || clone_word || side_write),
   .prog_addr(state==BOOT ? prog_addr : clone_word ? cursor : side_addr),
   .prog_wdata(state==BOOT ? prog_wdata : clone_word ? 32'd0 : side_data),
   .prog_busy(sbusy),.g_req(g_req),.g_gnt(g_gnt),.g_a(g_a),.g_do(g_do),
   .g_doe(g_doe),.g_oe_n(g_oe_n),.g_we_n(g_we_n),.sram_a(sram_a),
   .sram_do(sram_do),.sram_doe(sram_doe),.sram_di(sram_di),
   .sram_oe_n(sram_oe_n),.sram_we_n(sram_we_n));

 zfar #(.CLEAR(CLEAR),.INIT_WAIT(INIT_WAIT)) u_far(
   .clk(clk),.clk_rd(clk_rd),.rst_n(rst_n),.physical(private_req),
   .side_read(side_read),.side_write(side_write),.side_addr(side_addr),
   .side_data(side_data),.side_done(sdone || scommit),.side_rd(sdata),
   .req(private_req || (state==LIVE && req)),.wr(private_req ? !launch : wr),
   .rlen(launch ? 13'd8 : rlen),.addr(private_req ? {9'h1ff,private_addr} : addr),
   .wdata(clone_word ? sdata : edit ? prog_wdata : wdata),
   .ack(raw_ack),.rdata(rdata),.ready(raw_ready),
   .sd_a(sd_a),.sd_ba(sd_ba),.sd_dq_o(sd_dq_o),.sd_dq_oe(sd_dq_oe),
   .sd_dq_i(sd_dq_i),.sd_ras_n(sd_ras_n),.sd_cas_n(sd_cas_n),.sd_we_n(sd_we_n));

 always @(posedge clk) begin
   if(!rst_n) begin state<=BOOT; cursor<=0; off<=0; landed<=0; end
   else case(state)
     BOOT: if(core_en && raw_ready && !sbusy) state<=COPY;
     COPY: if(sdone) begin state<=DRAIN; landed<=0; end
     DRAIN: begin
       if(raw_ack) landed<=1;
       if((landed || raw_ack) && !sbusy) begin
         cursor<=cursor+1'b1;
         state<=(&cursor) ? LIVE : COPY;
       end
     end
     LIVE: if(edit) state<=PATCH;
           else if(launch) begin state<=FILL; off<=0; end
     FILL: if(raw_ack) begin off<=off+1'b1; if(&off) state<=LIVE; end
     PATCH: if(raw_ack) state<=LIVE;
     default: state<=BOOT;
   endcase
 end
endmodule
