import sys
def rep(n,f,skip):
    F=[];cur=[]
    for l in open(f):
        if l.startswith('BUS '): cur.append(list(map(int,l.split()[2:])))
        elif l.startswith('CLK '): F.append(cur[-3:]); cur=[]
    F=[x for x in F[skip:] if len(x)==3]; print(n,'frames',len(F))
    for p,t in enumerate(('program running','painting','other')):
        m=[sum(x[p][k] for x in F)/len(F) for k in range(6)]; print('  %-16s %8.0f clocks | SRAM %3.0f%% SDRAM %3.0f%% CRAM0 %3.0f%% CRAM1 %3.0f%% sequencer %3.0f%%'%(t,m[0],*[100*v/max(1,m[0]) for v in m[1:]]))
rep(*sys.argv[1:3],int(sys.argv[3]))
