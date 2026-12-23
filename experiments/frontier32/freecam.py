"""200 free cameras (turn, tilt, position, distance; the model turned too) over a streamed model: clocks, and a digest a frame.
Run from each checkout's root and compare the digests. argv: model.obj, order | compact, cull 0/1, out.csv"""
import sys,os,random,tempfile,hashlib
from pathlib import Path
sys.path[:0]=['.',str(Path(__file__).resolve().parent)]
from zeta import cabinet,silicon,spec,asm
import pack31
v,f=pack31.read(Path(sys.argv[1])); pages,_=pack31.layout(v,f,sys.argv[2]=='order'); n=len(pages); r=random.Random(3); N=int(os.getenv("N","200")); B=spec.OL_BASE+1
cams=[(r.randrange(-30000,30000),r.randrange(-30000,30000),r.randrange(-60000,70000),r.randrange(-40,40)&1023,r.randrange(-60,60)&1023,r.randrange(1024)) for _ in range(N)]
prog=[]; dm={B-1:1,B:0xA7000000|n<<16,B+3:262144,B+5:int(sys.argv[3])}
for k,a in enumerate((spec.CAM_X,spec.CAM_Y,spec.CAM_Z,spec.CAM_YAW,spec.CAM_PITCH,B+4)):
    prog+=['load 1',f'addk {100+k*N}','loadi',f'store {a}']; dm.update({100+k*N+i:c[k]&0xffffffff for i,c in enumerate(cams)})
q=Path(tempfile.mkdtemp())/'c.zol'; q.write_text('\n'.join(prog)+'\nhalt\n'); c=asm.assemble(q); c['dmem']={str(a):w for a,w in dm.items()}
b=cabinet.VirtualMachine(c); b.vm.far.update({i*1024+j:w&0xffffffff for i,p in enumerate(pages) for j,w in enumerate(p) if w})
e=tempfile.TemporaryFile('w+'); s=silicon.SiliconMachine(c,state=b.pack(),env={'ZETA_CLK':'1'},stderr=e); d=[]
for i in range(N): s.frame(i); d.append(hashlib.sha256(s.framebuffer().tobytes()).hexdigest()[:16])
s.close(); e.seek(0); k=[int(l.split()[1]) for l in e if l.startswith('CLK ')]
Path(sys.argv[4]).write_text('\n'.join(f'{i},{a},{b}' for i,(a,b) in enumerate(zip(k,d)))+'\n'); z=sorted(k)
print(os.path.basename(os.getcwd()),*sys.argv[2:4],'pages',n,'median',z[N//2],'p95',z[N*95//100],'max',z[-1],'over 864000:',sum(x>864000 for x in k),'of',N,'pictures',len(set(d)),flush=True)
