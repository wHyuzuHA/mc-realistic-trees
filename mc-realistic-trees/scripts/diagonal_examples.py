"""One compact original junction specimen, not a species model."""
import json,sys
from pathlib import Path
from generate import COLORS
from policy import audit,state
from sections import edge,fit
from diagonal import simplify
from section_examples import call
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]

def fixture():
    c=json.loads((ROOT/'assets/studies/bonsai/config.json').read_text())
    c.update(species='斜接局部试件',goal='45° 多朝向及跨高度修饰离线验证',
             architecture='custom',frozen_states=False,decorations=True,seed=123)
    routes=[
        (0,[(0,y,0) for y in range(6)]),
        (2,[(0,3,0),(1,3,0),(1,3,1),(2,3,1),(2,3,2),(3,3,2),(3,3,3)]),
        (1,[(0,5,0),(-1,5,0),(-1,6,0),(-2,6,0),(-2,7,0),(-3,7,0),(-3,8,0)]),
        (2,[(0,2,0),(0,2,-1),(0,1,-1),(0,1,-2),(0,1,-3),(0,0,-3)]),
        (2,[(0,4,0),(0,4,1),(0,5,1),(-1,5,1),(-1,5,2),(-2,5,2),(-2,6,2)])
    ]
    grid={};links=set();branches=[]
    for idx,(order,path) in enumerate(routes):
        branches.append(dict(id=idx,parent=0 if idx else None,order=order,controls=[path[0],path[-1]]))
        for i,p in enumerate(path):
            if order==0:s=state('dark_oak_wood')
            elif order==1 and i==1:s=state('dark_oak_wood',axis='x')
            else:s=state('dark_oak_slab',type='top' if i+1<len(path) and path[i+1][1]>p[1] else 'bottom')
            grid.setdefault(p,(s,'skeleton',order,idx))
            if i:links.add(edge(path[i-1],p))
    fitted=fit({p:v[0] for p,v in grid.items()},joints=links)
    grid={p:(fitted[p],*v[1:]) for p,v in grid.items()}
    size=[max(a)-min(a)+1 for a in zip(*grid)]
    c['size_m']=dict(zip(['width','height','depth','clear_trunk'],[*(i/c['scale'] for i in size),1]))
    new,edges,n=simplify(grid,links,partial=True,decorations=True,
                        protected={p for b in branches for p in b['controls']})
    def model(cells,edges,version):
        m=dict(format='tree-2.1',sections=version,joints=sorted(edges),architecture='custom',config=c,
               colors=COLORS,scale=c['scale'],seed=c['seed'],actual_size=size,target_size=size,
               branches=branches,reserved=[],wood=sorted(p for p,v in cells.items() if v[1]=='skeleton'),
               blocks=[[*p,v[0]] for p,v in sorted(cells.items())],roles=[[*p,*v[1:]] for p,v in sorted(cells.items())])
        if version==3:m['joint_accents']=sorted(p for p,v in cells.items() if v[1]=='detail')
        m['risks']=audit(m)
        return m
    return model(grid,links,2),model(new,edges,3)

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    before,after=fixture()
    print('fixture',len(before['wood']),len(after['wood']), 'wood; accents:',after['joint_accents'])
    with TemporaryDirectory() as tmp:
        f=Path(tmp)/'model.json'
        f.write_text(json.dumps(before))
        call('preview_tree',f,out/'before.png','--close')
        call('preview_tree',f,out/'baseline.png')
        f.write_text(json.dumps(after))
        call('export_tree',f,out,'--name','diagonal-joints')
        call('verify_tree',out,'--require-lua')
        call('preview_tree',f,out/'after.png','--close')
        call('preview_tree',f,out/'overview.png')

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    main(p.parse_args().out)
