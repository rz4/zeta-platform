from gate import readset,assess
from pathlib import Path
import tempfile,json
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    flags=dict.fromkeys('law cross recordings aligned same_instruction_counts no_input_delay cold_boot legacy_audio save_restore rgb audio seals dmem overflow pocket_boot pocket_replay sleep_dock'.split(),True)
    (p/'checks.json').write_text(json.dumps(dict(flags,source='rtl',protocol='mock',inputs='test')))
    (p/'fits.csv').write_text('seed,status,corners,setup_ns,hold_ns\n'+''.join(f'{i},routed,4,0,.050\n' for i in range(7)))
    frames='workload,frame,clocks,saturated\n'+''.join(f'TND,{i},800000,0\n' for end in (699,10499,12299,15899,17999,20799,21199,21999) for i in range(end-99,end+1))
    (p/'frames.csv').write_text(frames)
    a,b=readset(p),readset(p)
    k='TND',21139
    a[1][k]=869811
    assert not assess(a,b)['reasons']
    b[1][k]=864001
    assert 'deadline miss' in assess(a,b)['reasons']
    b[1][k]=864000
    b[2]['audio']=False
    b[0]['1']=False
    assert len(assess(a,b)['reasons'])==2
    for f in [frames.replace('TND,21139','TND,21140'),frames.replace('TND,21139','other,21139'),frames.replace(',0\n',',1\n')]:
        (p/'frames.csv').write_text(f)
        try:readset(p)
        except ValueError:continue
        raise AssertionError('accepted invalid evidence')
print('PASS synthetic qualification, overrun, audio, timing regression, duplicate, missing and saturated frames')
