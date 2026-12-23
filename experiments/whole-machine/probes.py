"""argv: OUT. See README.md."""
import sys,shutil
from pathlib import Path
o=Path(sys.argv[1]); [shutil.copytree(d,o/d,ignore=shutil.ignore_patterns('__pycache__')) for d in('silicon','zeta')]
def add(f,code): p=o/'silicon'/f; a,b=p.read_text().rsplit('endmodule',1); p.write_text(a+code+'\nendmodule'+b)
add('zvm.v','''
  integer nrun=0,nex=0,nmiss=0,nline=0; reg pr=0; reg pm=0;
  always @(posedge clk) begin
    pr<=running; pm<=(vst==V_MISS);
    if (running) begin nrun<=nrun+1; if (ex) nex<=nex+1; if (vst==V_MISS) begin nmiss<=nmiss+1; if(!pm) nline<=nline+1; end end
    if (pr && !running) begin $fdisplay(32'h80000002,"CPU %0d %0d %0d %0d",nrun,nex,nmiss,nline); nrun<=0; nex<=0; nmiss<=0; nline<=0; end
  end''')
add('zeta_top.v','''
  integer bc[0:2][0:5]; integer bi,bj; reg painting=0; wire [1:0] bph = vm_running ? 2'd0 : painting ? 2'd1 : 2'd2;
  initial for (bi=0;bi<3;bi=bi+1) for (bj=0;bj<6;bj=bj+1) bc[bi][bj]=0;
  always @(posedge clk) begin
    if (st==I_GK) painting<=1; if (st==I_PW) painting<=0;
    if (busy) begin
      bc[bph][0]<=bc[bph][0]+1;
      if (u_imem.st==3'd1||u_imem.st==3'd2) bc[bph][1]<=bc[bph][1]+1;
      if (u_far.st!=5'd8) bc[bph][2]<=bc[bph][2]+1;
      if (!(c0_ce_n&&c0_ce1_n)) bc[bph][3]<=bc[bph][3]+1;
      if (!(c1_ce_n&&c1_ce1_n)) bc[bph][4]<=bc[bph][4]+1;
      if (seq_m_act) bc[bph][5]<=bc[bph][5]+1;
    end
    if (st==I_FIN) begin for (bi=0;bi<3;bi=bi+1) $fdisplay(32'h80000002,"BUS %0d %0d %0d %0d %0d %0d %0d",bi,bc[bi][0],bc[bi][1],bc[bi][2],bc[bi][3],bc[bi][4],bc[bi][5]); for (bi=0;bi<3;bi=bi+1) for (bj=0;bj<6;bj=bj+1) bc[bi][bj]<=0; end
  end''')
