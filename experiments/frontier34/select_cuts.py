"""Set enabled timing experiments in a patched worktree. E.g. python select_cuts.py STEP GRAD"""
from pathlib import Path
import sys
files={'zgpu':['STEP','SHIFT','GRAD'],'zeta_top':['SKID']}
args=set(x.upper() for x in sys.argv[1:])
universe=set(sum(files.values(),[]))
if not args:raise SystemExit('Supply ALL, NONE or enabled cuts STEP SHIFT GRAD SKID')
if args=={'ALL'}:args=universe
if args=={'NONE'}:args=set()
if args-universe:raise SystemExit('Unknown switches')
payload={}
for unit,options in files.items():
    p=Path('silicon')/(unit+'.v');s=p.read_text()
    while s.startswith('`define Z34_OLD_'):
        line,s=s.split('\n',1)
        assert line[16:] in options
    assert all('`ifdef Z34_OLD_'+opt in s for opt in options)
    payload[p]=''.join('`define Z34_OLD_'+o+'\n' for o in options if o not in args)+s
for p,s in payload.items():p.write_text(s)
print('Enabled:',sorted(args))
