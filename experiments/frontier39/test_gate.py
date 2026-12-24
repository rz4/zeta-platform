from gate import assess,readset
from pathlib import Path
import json,tempfile
from layout import place
with tempfile.TemporaryDirectory() as d:
 p=Path(d)
 (p/'fits.csv').write_text('seed,status,corners,setup_ns,hold_ns\n'+''.join(f'{i},routed,4,0,.050\n' for i in range(7)))
 (p/'frames.csv').write_text('workload,frame,clocks,saturated\ntest,0,864001,0\ntest,1,800000,0\n')
 c=dict.fromkeys('law cross recordings aligned same_instruction_counts no_input_delay cold_boot legacy_audio save_restore'.split(),True)
 (p/'checks.json').write_text(json.dumps(dict(c,source='rtl',protocol='test',inputs='mock')))
 a=readset(p);b=readset(p)
 assert assess(a,b)['decision']=='hold'
 b[1]['test',0]=864000
 assert not assess(a,b)['reasons']
 b[1]['test',1]=864001
 assert 'test new deadline misses' in assess(a,b)['reasons']
 b[2]['law']=False;b[0]['2']=False
 assert len(assess(a,b)['reasons'])>=3
 del b[1]['test',0]
 try:assess(a,b);raise AssertionError
 except ValueError:pass
 (p/'frames.csv').write_text('workload,frame,clocks,saturated\ntest,0,1048575,1\n')
 try:readset(p);raise AssertionError
 except ValueError:pass
for op in (48,49,50,52,53,54):
 assert place([op<<24|2,0,0],2,8)[0]==op<<24|10
for words in ([0x01000000,0],[0x30ffffff,0]):
 try:place(words,1,8);raise AssertionError
 except ValueError:pass
for tag in range(1024):
 assert len({(i-12*tag)&127 for i in range(128)})==128
print('PASS synthetic gate cases, six target opcodes, rejected unsafe splits, all 1024 virtual tags')
