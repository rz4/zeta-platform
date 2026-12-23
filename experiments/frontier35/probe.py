"""Run on a disposable checkout only. Never include this file's changes in synthesis."""
from pathlib import Path
p=Path('silicon/zgpu.v')
s=p.read_text()
assert 'f35_serial' not in s
a,b=s.rsplit('endmodule',1)
p.write_text(a+"""
  integer f35_serial = 0;
  integer f35_time = 0;
  always @(posedge clk) begin
    f35_time <= f35_time+1;
    if (tri_go) f35_serial <= f35_serial+1;
    if (s2_v && !s2_g && !s2_blend) begin
      if (!s2_clr)
        $fdisplay(32'h80000002,"W35 %0d %0d %0d",f35_time,s2_za,s2_z);
      else if (s2_za == 0)
        $fdisplay(32'h80000002,"B35");
    end
    if (!stall && s1_v && !s1_g && !s1_pmp)
      $fdisplay(32'h80000002,"P35 %0d %0d %0d %0d %0d %0d",f35_time,f35_serial,s1_za,s1_z,zq,tanch);
  end
endmodule"""+b)
