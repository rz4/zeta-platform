"""Set the complete active field list on an already patched tree."""
from pathlib import Path
import sys,re
p=Path('silicon/zeta_top.v')
s=p.read_text()
fields='CYR ZX CYG CYB X1 X2'.split()
args=sys.argv[1:]
if args==['default']:args=fields[:2]
if args==['none']:args=[]
if args==['all']:args=fields
if len(sys.argv)<2 or not set(args)<=set(fields):raise SystemExit('Use default, all, none or one or more of '+str(fields))
for field in fields:
    s,n=re.subn("(localparam F35_"+field+" = 1'b)[01];",lambda m:m[1]+str(int(field in args))+';',s)
    if n!=1:raise ValueError(field)
p.write_text(s)
