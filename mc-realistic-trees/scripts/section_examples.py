"""Synthetic structural studies. No survey or species-specific identification."""
import json,sys,random,subprocess,tempfile
from pathlib import Path
from generate import COLORS,build,run
from sections import fit,limb,shoulders,curve
from policy import audit,state,stable_posts
S=Path(__file__).resolve().parent
ROOT=S.parent

def sample(hanging=False,*,diagonal=False):
    c=json.loads((ROOT/'assets/studies/bonsai/config.json').read_text())
    c.update(architecture='custom',species='垂枝测试' if hanging else '开展成树测试',
             goal='独立合成截面验证',diameter_m=.45 if hanging else 1.42,maturity='mature',
             seed=731 if hanging else 947,decorations=False,frozen_states=False)
    rng=random.Random(c['seed'])
    frame={}; tags={}; branches=[]; foliage={}
    joints=set()
    def branch(points,order,parent):
        b=len(branches)
        branches.append(dict(id=b,order=order,parent=parent,controls=points))
        for p,s in limb(points,order,True,'spruce' if hanging else 'dark_oak',joints=joints):
            if not order:s=state('spruce_wood' if hanging else 'dark_oak_wood')
            if p not in frame:
                frame[p]=s;tags[p]=('skeleton',order,b)
        return b
    branch([(0,0,0),(0,5,0),(-1,8,0),(0,11,1)],0,None)
    ends=[(10,8,2),(-7,9,-2),(4,12,-6),(-2,11,7),(-6,13,4),(2,14,1)]
    for i,(x,y,z) in enumerate(ends):
        start=[(0,5,0),(-1,8,0),(0,11,1)][i//2]
        mid=(round(x*.51),y-1,round(z*.6)+(-1 if i%2 else 1))
        main=branch([start,mid,(x,y,z)],1,0)
        for j,(u,v) in enumerate([(1,-1),(-2,1),(0,2)]):
            top=(x+u,y+1+(j%2),z+v)
            if hanging and j==2:continue
            path=[(x,y,z),top]
            if hanging:path.extend([(x+u*2,y,z+v),(x+u*2,y-2-j-i%2,z+v)])
            twig=branch(path,2,main)
            for a,h,b in (curve(path)[1:] + [(path[-1][0],path[-1][1]-1,path[-1][2])] if hanging else [top]):
                for dx in range(-2,3):
                    for dz in range(-2,3):
                        for dy in range(-1,2):
                            r=(dx*dx+dz*dz)/(1.8 if hanging else 6)+dy*dy*.73
                            if r<1.2 and rng.random()<.96-.4*r:
                                foliage[a+dx,h+dy,b+dz]=(state(rng.choice(['oak_leaves','azalea_leaves','spruce_leaves']),persistent='true'),twig)
    for x,y,z in shoulders(c,21,18,frame=frame,blocked=foliage,joints=joints):
        face='west' if x>0 else 'east' if x<0 else 'north' if z>0 else 'south'
        frame[x,y,z]=state('dark_oak_wood') if y==0 else state('dark_oak_stairs',facing=face)
        tags[x,y,z]=('skeleton',0,0)
    raw=dict(frame)
    frame=fit(frame,joints=joints)
    q=list(frame)
    while q:
        x,y,z=q.pop()
        for p in [(x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1)]:
            if p not in frame and p in foliage:
                frame[p],b=foliage[p];tags[p]=('canopy',3,b);q.append(p)
    if not c['frozen_states']:
        posts={p:frame[p] for p in raw}
        stable_posts(posts,frame,joints)
        frame.update(posts)
    size=[max(v)-min(v)+1 for v in zip(*frame)]
    c['size_m']=dict(zip(['width','height','depth','clear_trunk'],[*(v/c['scale'] for v in size),4]))
    m=dict(format='tree-2.1',sections=2,joints=sorted(joints),config=c,architecture='custom',colors=COLORS,scale=c['scale'],seed=c['seed'],
           actual_size=size,target_size=size,branches=branches,wood=list(raw),reserved=[],
           roles=[[*p,*tags[p]] for p in sorted(frame)],blocks=[[*p,v] for p,v in sorted(frame.items())])
    if diagonal:
        from diagonal import simplify
        grid={p:(s,*tags[p]) for p,s in frame.items()}
        protected={tuple(p) for b in branches for p in b['controls']}
        grid,links,_=simplify(grid,joints,partial=c['non_full_blocks'],decorations=c['decorations'],protected=protected)
        new_frame={p:v[0] for p,v in grid.items() if v[1]=='skeleton'}
        stable_posts(new_frame,{p:v[0] for p,v in grid.items()},links)
        for p,s in new_frame.items():grid[p]=(s,*grid[p][1:])
        m.update(sections=3,joints=links,wood=sorted(new_frame),
                 blocks=[[*p,v[0]] for p,v in sorted(grid.items())],
                 roles=[[*p,*v[1:]] for p,v in sorted(grid.items())])
    m['risks']=audit(m)
    return m,raw

def call(name,*args):
    subprocess.run([sys.executable,S/(name+'.py'),*args],check=True)

def main(out,baseline=None):
    out.mkdir(parents=True,exist_ok=True)
    for name,focus in [('spread',(0,1,0,6)),('pendant',(-10,8,-1,8)),('bonsai',(9,4,0,10)),('tiered',(0,9,0,9)),('palm',(0,18,0,8))]:
        dst=out/name
        dst.mkdir(exist_ok=True)
        if name in ('spread','pendant'):
            m,_=sample(name=='pendant',diagonal=True)
            before,_=sample(name=='pendant')
        else:
            folder=ROOT/'assets/studies'/name
            config=json.loads((folder/'config.json').read_text())
            m=build(config)
            before=build(config,diagonal=False)
        if baseline:
            before=json.loads((baseline/name/'model.json').read_text())
            if before['config']!=m['config']:raise ValueError("baseline config changed")
        print(name,m['actual_size'],len(m['joints']),'joints',flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'model.json'
            f.write_text(json.dumps(before))
            call('preview_tree',f,dst/'before.png','--focus',*map(str,focus))
            call('preview_tree',f,dst/'baseline.png')
            if name=='spread':call('preview_tree',f,dst/'arm_before.png','--focus','3.5','13','-5','6')
            if name=='pendant':call('preview_tree',f,dst/'joint_before.png','--focus','6.5','7.5','3','7')
            f.write_text(json.dumps(m))
            call('export_tree',f,dst,'--name',name)
            call('verify_tree',dst,'--require-lua')
            call('preview_tree',f,dst/'after.png','--focus',*map(str,focus))
            call('preview_tree',f,dst/'overview.png')
            if name=='spread':call('preview_tree',f,dst/'arm.png','--focus','3.5','13','-5','6')
            if name=='pendant':call('preview_tree',f,dst/'joint.png','--focus','6.5','7.5','3','7')
if __name__=='__main__':
    import argparse
    args=argparse.ArgumentParser()
    args.add_argument('out',type=Path)
    args.add_argument('--baseline',type=Path,help='extracted RC study directories')
    opt=args.parse_args()
    main(opt.out,opt.baseline)
