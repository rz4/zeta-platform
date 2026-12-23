"""Instrument a disposable simulator copy. Usage from repo root: python trace34.py OUTDIR"""
import sys,shutil
from pathlib import Path
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=False)
for d in ('silicon','zeta'):
    shutil.copytree(d,out/d,ignore=shutil.ignore_patterns('.git','__pycache__','obj_dir'))
p=out/'silicon/zeta_top.v'
s=p.read_text()
assert s.count('endmodule')==1 and 'Z34_TRACE' not in s
code=r'''
// Z34_TRACE: simulation-only port activity. No secondary scheduler.
integer traceclk=0;
reg [13:0] lastaddr;
reg [6:0] prevst;
reg waswrite;
always @(posedge clk) begin
  traceclk<=traceclk+1;
  lastaddr<=ext_addr; prevst<=st; waswrite<=ext_we;
  if (st==I_VK) $fdisplay(32'h80000002,"@ %0d VM %0d",traceclk,vpm_on);
  if (st==I_DRD && prevst==I_VW) $fdisplay(32'h80000002,"@ %0d END 0",traceclk);
  if (st==I_GK && tpass==0) $fdisplay(32'h80000002,"@ %0d GPU 0",traceclk);
  if (st==I_PW && prevst==I_GW) $fdisplay(32'h80000002,"@ %0d TAIL 0",traceclk);
  if (st==I_FIN) $fdisplay(32'h80000002,"@ %0d FIN 0",traceclk);
  if (vm_running && u_vm.a_we)
    $fdisplay(32'h80000002,"@ %0d W %0d",traceclk,u_vm.a_addr);
  if (u_vm.ex && (u_vm.op==u_vm.OP_LOAD || u_vm.op==u_vm.OP_LOADI || u_vm.op==u_vm.OP_SINQ))
    $fdisplay(32'h80000002,"@ %0d R %0d",traceclk,u_vm.a_addr);
  if (vm_running && vf_req) $fdisplay(32'h80000002,"@ %0d FAR 0",traceclk);
  if (vm_running && ic_req && !page_in && st==I_VW)
    $fdisplay(32'h80000002,"@ %0d MISS 0",traceclk);
  if (!vm_running && busy) begin
    if (ext_we) $fdisplay(32'h80000002,"@ %0d BW %0d",traceclk,ext_addr);
    else if (lastaddr!=ext_addr || waswrite || st!=prevst)
      $fdisplay(32'h80000002,"@ %0d BR %0d",traceclk,ext_addr);
  end
end
'''
p.write_text(s.replace('endmodule',code+'\nendmodule'))
