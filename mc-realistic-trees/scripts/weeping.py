"""Seeded arching boughs, hanging leaf sprays and open sightlines."""
from math import sin, cos, pi
from random import Random
from policy import state
from sections import limb, plus, edge, D, UP


def build_weeping(c,seed,bounds,base,taper,chance,void,clip,world,direction):
    left,right,back,front,H=bounds
    W,L=right-left+1,front-back+1
    rng=Random(seed)
    partial=c['non_full_blocks']
    fine=partial and c['frozen_states'] and c.get('geometry') not in ('foliage','mixed')
    drop=c.get('drop')
    if drop is None:drop=.74
    scale=H-1-base
    offset=(right+left)*.25
    cells,links,branches,reserve={},set(),[],set()
    anchors=[]

    def branch(points,order,parent):
        idx=len(branches)
        branches.append(dict(id=idx,order=order,parent=parent,controls=list(map(world,points))))
        path=[]
        for p,s in limb(points,order,partial,'dark_oak',taper):
            if path:
                links.add(edge(path[-1],p))
            if not order:
                s=state('spruce_wood')
                if partial and p[1]>base+scale*(.64-.36*taper):
                    s=state('mud_brick_wall')
            elif '_wood[' in s and path:
                x,y,z=world(tuple(a-b for a,b in zip(p,path[-1])))
                s=state('dark_oak_wood',axis='x' if x else 'z' if z else 'y')
            cells.setdefault(p,(s,'skeleton',order,idx))
            path.append(p)
        return idx,path

    # A low fork, a leaning leader and several different heights of re-branching.
    trunk=[(0,0,0),(0,base,0),
           clip(offset-.08*W,base+.31*scale,.06*L),
           clip(offset+.055*W,base+.60*scale,-.08*L),
           clip(offset, H-2,.04*L)]
    _,leader=branch(trunk,0,None)
    n=min(15,max(7,round((W+L)*.24)))
    angles=[j*pi/2 for j in range(4)]
    angles.extend((j+.5)*2*pi/(n-4)+rng.uniform(-.21,.21) for j in range(n-4))
    for j,angle in enumerate(angles):
        u,v=cos(angle),sin(angle)
        height=base if not j else base+scale*rng.uniform(.08,.52)
        start=min(leader,key=lambda p:abs(p[1]-height))
        r=1 if j<4 else rng.uniform(.62,.96)
        x=u*(right if u>0 else -left)*r
        z=v*(front if v>0 else -back)*r
        # Endpoints touch the configured bounds, without a ring of equal-length arms.
        sweep=rng.choice((-1,1))*rng.uniform(.08,.24)*min(W,L)
        peak=min(H-2,max(start[1]+1,base+round(scale*rng.uniform(.48,.94))))
        tip=clip(x-v*sweep*.38,peak-max(1,round(scale*rng.uniform(.07,.23))),z+u*sweep*.38)
        elbow=clip(.54*x-v*sweep*.56,peak-.06*scale,.54*z+u*sweep*.56)
        crest=clip(.78*x-v*sweep,peak,.78*z+u*sweep)
        idx,arm=branch([start,elbow,crest,tip],1,0)
        anchors.extend([(tip,idx,1.),(crest,idx,.85)])
        # Off-axis secondaries split the arch; the hanging leaf is not a wooden pole.
        # Higher inboard sprays cover the transition to the leader.
        anchors.append((elbow,idx,.70))
        for sign in (-1,1):
            p=arm[round((len(arm)-1)*rng.uniform(.44,.83))]
            width=rng.uniform(.10,.23)*min(W,L)*sign
            q=clip(p[0]+u*1.5-v*width, p[1]+rng.choice([-1,0,1]),p[2]+v*1.5+u*width)
            if q==p:continue
            hinge=clip((p[0]+q[0])*.5,p[1]+rng.uniform(0,1.4),(p[2]+q[2])*.5)
            twig,_=branch([p,hinge,q],2,idx)
            anchors.extend([(q,twig,rng.uniform(.52,1.)),(hinge,twig,.5)])
    anchors.append((trunk[-1],0,.4))
    for i in range(3):
        a=i*(2*pi/3)+.4
        start=leader[-min(len(leader),3+i)]
        q=clip(offset+.21*W*cos(a),H-2-i*.62,.22*L*sin(a))
        idx,path=branch([start,q],2,0)
        anchors.extend([(q,idx,.56),(path[len(path)//2],idx,.42)])

    def green(r):
        return state(r.choice(('oak_leaves','azalea_leaves','jungle_leaves')),persistent='true')

    def leaf(p,s,idx):
        if p in cells or p in reserve or p!=clip(*p) or p[1]<1:return False
        cells[p]=(s,'canopy',3,idx)
        return True

    # Keep one oblique inner window below the boughs. It never cuts the skeleton.
    for y in range(1,base+round(.48*scale)):
        for z in range(1,front+1):
            radius=void*min(W,L)*(.06+.055*z/max(1,front))
            for x in range(left,right+1):
                p=(x,y,z)
                if abs(x-.32*z)<radius and p not in cells:reserve.add(p)

    leaf(plus(trunk[-1],UP),green(rng),0)
    for i,(p,idx,weight) in enumerate(anchors):
        # Per-spray streams: changing leaf budget leaves the branch graph intact.
        r=Random(f'{seed}/spray/{i}')
        cap=plus(p,UP)
        leaf(cap,green(r),idx)
        sides=list(D.values())
        r.shuffle(sides)
        for k,d in enumerate(sides):
            q=plus(p,d)
            face=direction(d[0],d[2])
            if q!=clip(*q) or q in cells or q in reserve:continue
            # Fine stems need more independent strands than one-metre leaf cubes.
            prob=chance*(1.32 if fine else .62)*(.72+.32*weight)
            if r.random()>(max(.65,prob) if k==0 else prob):continue
            if r.random()<void*.38 and k>=2:continue
            count=round((q[1]-1)*drop*weight*r.uniform(.46,1.15))
            if not fine:count=round(count*.73)
            if k>=2:count=round(count*.67)
            if fine:
                top=state('big_dripleaf',facing=face,tilt=r.choice(('partial','full')))
            else:top=green(r)
            if not leaf(q,top,idx):continue
            above=plus(q,UP)
            if cap in cells and r.random()<chance*.8:leaf(above,green(r),idx)
            length=0
            x,_,z=q
            for j in range(1,count+1):
                # Full leaf cubes read much thicker. Break up the longest
                # columns with a supported, off-axis turn near the tip.
                if not fine and count>=4 and j==count//2+1:
                    sideways=[v for v in sides if v[0]*d[0]+v[2]*d[2]==0]
                    r.shuffle(sideways)
                    for u,_,v in sideways:
                        turn=(x+u,q[1]-j+1,z+v)
                        if leaf(turn,green(r),idx):
                            x,z=x+u,z+v
                            break
                    else:break
                at=(x,q[1]-j,z)
                material=green(r)
                if fine:
                    material=state('bamboo',leaves='small' if j>=count-1 or r.random()<.32 else 'large')
                if not leaf(at,material,idx):break
                length+=1
            # A neighbouring, shorter strand tapers out before the leading tip.
            if fine and length>1 and r.random()<chance+.16:
                side=r.choice([v for v in sides if d[0]*v[0]+d[2]*v[2]==0])
                for j in range(1,1+r.randint(max(1,length//2),length-1)):
                    at=plus((q[0],q[1]-j,q[2]),side)
                    if not leaf(at,state('big_dripleaf_stem',facing=face),idx):break

    # Small accents are not needed to keep the tree connected.
    if partial and c['decorations'] and c['frozen_states']:
        for p,(s,role,order,idx) in list(cells.items()):
            q=plus(p,UP)
            if (role=='canopy' and '_leaves[' in s and q not in cells and q not in reserve
                    and q[1]<H and rng.random()<.18):
                cells[q]=(state('moss_carpet'),'detail',4,idx)
    return cells,links,branches,reserve
