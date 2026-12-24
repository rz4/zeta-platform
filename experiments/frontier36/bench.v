module bench(input clk,rst_n,core_en,ic_req,prog_we,req,wr,g_req,
 input [14:0] prog_addr,input [31:0] prog_wdata,input [11:0] ic_line,
 input [12:0] rlen,input [23:0] addr,input [31:0] wdata,
 output ic_we,ic_done,ic_flush,prog_busy,ready,ack,violation,g_gnt,
 output [2:0] ic_wo,output [31:0] ic_wd,rdata);
 wire [16:0] sram_a;
 wire [15:0] sram_do,sram_di,sd_dq_i,sd_dq_o;
 wire [12:0] sd_a;
 wire [1:0] sd_ba;
 wire sram_doe,sram_we_n,sram_oe_n,sd_dq_oe,sd_ras_n,sd_cas_n,sd_we_n;
 wire clk_rd=~clk;
 z36 #(.CLEAR(0),.INIT_WAIT(5)) dut(.g_a(17'h10000),.g_do(16'd0),.g_doe(1'b0),.g_oe_n(1'b1),.g_we_n(1'b1),.*);
 sram_model sr(.clk(clk),.a(sram_a),.d(sram_do),.oe_n(sram_oe_n),.we_n(sram_we_n),.q(sram_di));
 sdram_model sd(.clk(clk),.a(sd_a),.ba(sd_ba),.dq_i(sd_dq_o),.dq_oe(sd_dq_oe),.dq_o(sd_dq_i),
  .ras_n(sd_ras_n),.cas_n(sd_cas_n),.we_n(sd_we_n),.violation(violation));
endmodule
