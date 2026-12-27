"""Run the original studies and an independent weeping matrix, without exporting."""
from pathlib import Path
from itertools import product
import hashlib
import json
from generate import build
from policy import audit

ROOT=Path(__file__).resolve().parents[1]
# Comparison of public procedural studies only. Includes the sorted joint graph.
BASELINE='453e4f919ed100ddfe963b0cc65f2fbb8e9bea9c899d4c8d3ea33f56f2dd2312'

def digest(obj):
    return hashlib.sha256(json.dumps(obj).encode()).hexdigest()

def checked(c):
    m=build(c)
    if (m['actual_size']!=m['target_size'] or m['config']!=c or audit(m)!=m['risks']
            or (not c['frozen_states'] and m['risks'])
            or (not c['decorations'] and any(r[3]=='detail' for r in m['roles']))):
        raise AssertionError((c['architecture'],c['seed'],c['view'] if 'view' in c else None))
    return m

def studies():
    results={}
    count=0
    for p in sorted((ROOT/'assets/studies').glob('*/config.json')):
        base=json.loads(p.read_text(encoding='utf8'))
        for seed,freeze in product(range(36),(False,True)):
            m=checked(dict(base,seed=seed,frozen_states=freeze))
            count+=sum(sum(i!=j for i,j in zip(a,b))==2 for a,b in m['joints'])
            green={tuple(r[:3]) for r in m['roles'] if r[3]=='canopy'}
            values=(m['branches'],m['actual_size'],m['reserved'],
                    [r for r in m['blocks'] if tuple(r[:3]) in green],m['joints'])
            results[str((p.parent.name,seed,freeze))]=list(map(digest,values))
    if digest(results)!=BASELINE:raise AssertionError('diagonal study regression')
    print('Original configurations:',len(results),'diagonal joints:',count,flush=True)

def weeping():
    base=json.loads((ROOT/'examples/weeping.json').read_text(encoding='utf8'))
    count=0
    for seed in range(14):
        for freeze,partial,detail in product((False,True),repeat=3):
            c=dict(base,seed=seed,frozen_states=freeze,non_full_blocks=partial,decorations=detail,
                   view=['north','east','south','west'][seed%4],
                   density=['sparse','moderate','lush'][seed%3],bias=[.3,-.25,0][seed%3])
            if seed%2:c['size_m']=dict(width=12,height=13.5,depth=11,clear_trunk=None)
            checked(c)
            count+=1
    print('Weeping configurations:',count,flush=True)

if __name__=='__main__':
    studies()
    weeping()
