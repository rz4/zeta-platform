"""Select enabled cuts in a patched disposable worktree. Only edit our own define prefix."""
import sys,hashlib
from pathlib import Path
groups={'zeta_top':'STREAM FIELDS LIMITS OVERLAY QUEUE'.split(),'zseq':['EDGE']}
allcuts=set(sum(groups.values(),[]))
args=set(s.upper() for s in sys.argv[1:])
if args=={'ALL'}:args=allcuts
if args=={'NONE'}:args=set()
if not sys.argv[1:] or args-allcuts:raise SystemExit('Use all, none or enabled cuts from '+str(sorted(allcuts)))
files={}
for unit,cuts in groups.items():
    p=Path('silicon')/(unit+'.v')
    src=p.read_text()
    while src.startswith('`define Z33_OLD_'):
        prefix,src=src.split('\n',1)
        assert prefix.split('Z33_OLD_')[1] in cuts
    assert all('`ifdef Z33_OLD_'+c in src for c in cuts)
    files[p]=''.join('`define Z33_OLD_'+c+'\n' for c in cuts if c not in args)+src
for path,src in files.items():
    path.write_text(src);print(path,hashlib.sha256(src.encode()).hexdigest())
print('Enabled',sorted(args))
