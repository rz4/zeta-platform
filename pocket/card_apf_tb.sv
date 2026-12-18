`timescale 1ns/1ps
module tb;
  reg bclk = 0, cclk = 0, brst_n = 0, crst_n = 0;
  always #6.7 bclk = ~bclk;
  always #5   cclk = ~cclk;
  reg c_req = 0, c_save = 0; reg [15:0] c_slot = 0; reg [31:0] c_off = 0; reg [12:0] c_len = 0;
  reg ds_done = 0, ds_ack = 0;
  wire ds_read, ds_write; wire [15:0] ds_id; wire [31:0] ds_slotoffset, ds_bridgeaddr, ds_length, rd_data, d0, d1, d2, c_data; wire c_we, c_done;
  card_apf dut(.bclk(bclk), .brst_n(brst_n), .bridge_addr(32'd0), .bridge_wr(1'b0), .bridge_wr_data(32'd0), .bridge_rd(1'b0),
    .ds_read(ds_read), .ds_id(ds_id), .ds_slotoffset(ds_slotoffset), .ds_bridgeaddr(ds_bridgeaddr), .ds_length(ds_length),
    .ds_done(ds_done), .ds_write(ds_write), .rd_data(rd_data), .ds_ack(ds_ack), .ds_err(3'd0), .diag0(d0), .diag1(d1), .diag2(d2),
    .cclk(cclk), .crst_n(crst_n), .c_req(c_req), .c_save(c_save), .sw_we(1'b0), .sw_a(10'd0), .sw_d(32'd0),
    .c_slot(c_slot), .c_off(c_off), .c_len(c_len), .c_we(c_we), .c_data(c_data), .c_done(c_done));
  integer cmds = 0; reg [15:0] ids [0:7]; reg wr [0:7];
  always @(posedge bclk) if (ds_read || ds_write) begin ids[cmds] = ds_id; wr[cmds] = ds_write; cmds = cmds + 1; end
  task req(input s, input [15:0] sl, input [31:0] o, input [12:0] l);
    begin @(posedge cclk); c_req <= 1; c_save <= s; c_slot <= sl; c_off <= o; c_len <= l; @(posedge cclk); c_req <= 0; end
  endtask
  task finish; begin
    @(posedge bclk); ds_ack <= 1; @(posedge bclk); ds_ack <= 0; repeat (5) @(posedge bclk); ds_done <= 1; @(posedge bclk);
  end endtask
  reg bad = 0;
  initial begin
    repeat (4) @(posedge bclk); brst_n = 1; crst_n = 1; repeat (4) @(posedge bclk);
    req(1, 16'd6, 32'd1024, 13'd1024);           // a save to the film's slot
    repeat (20) @(posedge bclk);
    if (cmds != 1 || ids[0] != 6 || !wr[0]) bad = 1;
    ds_done <= 0;                                // (the level drops as a command is issued)
    req(0, 16'd7, 32'd5000, 13'd576);            // the music's read arrives while the save is still queued
    repeat (40) @(posedge bclk);
    if (cmds != 1) begin $display("FAIL: the read went out over the queued save"); bad = 1; end
    if (ds_id != 6 || ds_slotoffset != 32'd4096 || ds_length != 32'd4096) begin $display("FAIL: the save's parameters moved: id %0d off %0d len %0d", ds_id, ds_slotoffset, ds_length); bad = 1; end
    req(0, 16'd5, 32'd0, 13'd8);                 // and a third, while that one is held: the newest wins
    repeat (40) @(posedge bclk);
    finish;                                      // the OS finishes the save...
    repeat (20) @(posedge bclk);
    if (cmds != 2 || ids[1] != 5 || wr[1]) begin $display("FAIL: after the save, cmds %0d id %0d", cmds, ids[1]); bad = 1; end
    if (dut.n_held != 2 || dut.n_lost != 1) begin $display("FAIL: counts held %0d lost %0d", dut.n_held, dut.n_lost); bad = 1; end
    ds_done <= 0; finish;                        // ...and the held read
    repeat (20) @(posedge bclk);
    // nothing waits forever: a command the OS never finishes is given up
    ds_done <= 0; req(0, 16'd7, 32'd0, 13'd4);
    repeat (10) @(posedge bclk);
    force dut.age = 28'hFFFFFF0;
    @(posedge bclk); release dut.age;
    repeat (40) @(posedge bclk);
    if (dut.inflight || dut.n_late != 1) begin $display("FAIL: timeout inflight %0d late %0d", dut.inflight, dut.n_late); bad = 1; end
    req(0, 16'd4, 32'd0, 13'd4);
    repeat (20) @(posedge bclk);
    if (cmds != 4 || ids[3] != 4) begin $display("FAIL: after the timeout cmds %0d", cmds); bad = 1; end
    if (bad) $display("CARD TB: FAILED"); else $display("CARD TB: PASS (%0d commands: one at a time, parameters held, newest held wins, timeout frees it)", cmds);
    $finish;
  end
endmodule
