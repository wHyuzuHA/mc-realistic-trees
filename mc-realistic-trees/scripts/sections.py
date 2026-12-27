"""Visual boxes in sixteenths. Only structural roles enter the contact graph."""
from functools import lru_cache
from math import floor


D={'east':(1,0,0),'west':(-1,0,0),'north':(0,0,-1),'south':(0,0,1)}
UP=(0,1,0)
AXES=(*D.values(),UP,(0,-1,0))
FULL=(0,0,0,16,16,16)
MIN_FACE=12
MIN_EDGE=4  # /16 block; real shared edge, not merely adjacent voxel centers

def plus(a,b):
    return tuple(x+y for x,y in zip(a,b))

def neg(d):
    return tuple(-i for i in d)

@lru_cache(None)
def boxes(s):
    k,_,t=s.split(':')[-1].partition('[')
    a=dict(v.split('=') for v in t[:-1].split(',')) if t else {}
    f=a.get('facing','north')
    upper=a.get('half')=='top'
    def cut(face,depth,y,h):
        x,_,z=D[face]
        return (16-depth if x>0 else 0,y,16-depth if z>0 else 0,
                depth if x<0 else 16,h,depth if z<0 else 16)
    if k.endswith('_slab'):
        return {'bottom':[(0,0,0,16,8,16)],'top':[(0,8,0,16,16,16)],'double':[FULL]}[a['type']]
    if k.endswith('_stairs'):
        if a.get('shape','straight')!='straight':
            raise ValueError('corner stairs require a dedicated section')
        return [(0,8,0,16,16,16),cut(f,8,0,8)] if upper else [(0,0,0,16,8,16),cut(f,8,8,16)]
    if k.endswith('_trapdoor'):
        if a.get('open')=='true':
            return [cut(dict(east='west',west='east',north='south',south='north')[f],3,0,16)]
        return [(0,13,0,16,16,16) if upper else (0,0,0,16,3,16)]
    if k.endswith('_fence_gate'):
        low=3 if a.get('in_wall')=='true' else 0
        parts=[(x,5-low,7,x+2,16-low,9) for x in (0,14)]
        if a.get('open')=='true':
            z=0 if f in ('north','west') else 8
            parts += [(x,y-low,z,x+2,y+3-low,z+8) for x in (0,14) for y in (6,12)]
        else:
            parts += [(2,y-low,7,14,y+3-low,9) for y in (6,12)]
        return parts if f in ('north','south') else [(z,y,x,w,v,u) for x,y,z,u,v,w in parts]
    if k.endswith(('_wall','_fence')):
        wall=k.endswith('_wall')
        r=4 if wall else 2
        out=[(8-r,0,8-r,8+r,16,8+r)] if a.get('up','true')=='true' else []
        for d,(x,_,z) in D.items():
            h=a.get(d,'none')
            if h not in ('low','tall','true'):continue
            w=3 if wall else 1
            for y,v in ([(0,16 if h=='tall' else 14)] if wall else [(6,9),(12,15)]):
                out.append((min(8-w,8+8*x),y,min(8-w,8+8*z),max(8+w,8+8*x),v,max(8+w,8+8*z)))
        return out
    if k=='pointed_dripstone':
        r={'base':4,'middle':3,'frustum':2}.get(a.get('thickness'),1)
        return [(8-r,0,8-r,8+r,16,8+r)]
    if k=='composter':
        return [(0,0,0,16,2,16)]+[cut(d,2,2,16) for d in D]
    if k.endswith(('_wood','_log','_planks','_terracotta','_leaves')) or k in ('moss_block','stone'):
        return [FULL]
    raise ValueError('unknown structural section '+k)

@lru_cache(None)
def mask(s,d):
    i=d.index(1) if 1 in d else d.index(-1)
    u,v=[j for j in range(3) if j!=i]
    bits=0
    for b in boxes(s):
        if (b[i+3]!=16 if d[i]>0 else b[i]!=0):continue
        for a in range(b[u],b[u+3]):
            bits |= ((1<<(b[v+3]-b[v]))-1)<<(16*a+b[v])
    return bits

def area(a,b,d):
    if d not in AXES:return 0
    return (mask(a,d)&mask(b,neg(d))).bit_count()

@lru_cache(None)
def diagonal_span(a,b,d):
    """Union of shared edge intervals (sixteenths), not projected overlap.

    Two changed axes must touch their respective cell boundaries. The third
    axis must overlap positively. A three-axis point is not a useful joint.
    """
    active=[i for i,x in enumerate(d) if x]
    if len(active)!=2 or any(abs(x)>1 for x in d):return 0
    free=next(i for i in range(3) if i not in active)
    def line(s,delta):
        bits=0
        for box in boxes(s):
            if all(box[i+3]==16 if delta[i]>0 else box[i]==0 for i in active):
                bits |= ((1<<(box[free+3]-box[free]))-1)<<box[free]
        return bits
    return (line(a,d)&line(b,neg(d))).bit_count()


def joint_ok(a,b,d,diagonal=False):
    return (area(a,b,d)>=MIN_FACE if d in AXES
            else diagonal and diagonal_span(a,b,d)>=MIN_EDGE)


def edge(p, q, diagonal=False):
    """Undirected intended face step, or an explicitly allowed two-axis edge."""
    p, q = tuple(p), tuple(q)
    d=tuple(b-a for a,b in zip(p,q))
    valid=(d in AXES or diagonal and sum(bool(x) for x in d)==2 and max(map(abs,d))==1)
    if len(p)!=3 or len(q)!=3 or not valid:
        raise ValueError("joint must join two face neighbours" + (" or two-axis edge neighbours" if diagonal else ""))
    return (p,q) if p<q else (q,p)


def joint_graph(frame, joints=None, rooted=False, diagonal=False):
    # All-neighbour mode is for legacy models and unannotated single paths.
    if joints is None:
        joints=((p,plus(p,d)) for p in frame for d in (UP,D['east'],D['south'])
                if plus(p,d) in frame)
    graph={p:set() for p in frame}
    for a,b in joints:
        p,q=edge(a,b,diagonal)
        if p not in frame or q not in frame:
            raise ValueError("joint outside structural frame")
        graph[p].add(q)
        graph[q].add(p)
    if rooted:
        if (0,0,0) not in graph:raise ValueError("missing root")
        seen=set()
        todo=[(0,0,0)]
        while todo:
            p=todo.pop()
            if p not in seen:
                seen.add(p)
                todo.extend(graph[p]-seen)
        if len(seen)!=len(frame):
            raise ValueError("joint graph does not reach every branch from root")
    return graph


def gaps(frame, joints=None, diagonal=False):
    graph=joint_graph(frame, joints, diagonal=diagonal)
    faults=[]
    for p in sorted(graph):
        for q in sorted(graph[p]):
            if q<=p:continue
            d=plus(q,neg(p))
            contact=area(frame[p],frame[q],d) if d in AXES else diagonal_span(frame[p],frame[q],d)
            if not joint_ok(frame[p],frame[q],d,diagonal):
                faults.append((p,q,contact))
    return faults


def curve(points):
    """Cardinal spline through control points; traverse grid faces in crossing order."""
    path=[points[0]]
    for i,(a,b) in enumerate(zip(points,points[1:])):
        prev=points[max(i-1,0)]
        nxt=points[min(i+2,len(points)-1)]
        n=max(1,4*max(abs(x-y) for x,y in zip(a,b)))
        last=a
        for j in range(1,n+1):
            t=j/n
            cur=[]
            for x,y,z,w in zip(prev,a,b,nxt):
                k=y+(z-y)*t*t*(3-2*t)+.38*t*(1-t)*((1-t)*(z-x)-t*(w-y))
                cur.append(max(min(y,z),min(max(y,z),k)))
            end=tuple(floor(x+.5) for x in cur)
            start=path[-1]
            order=[k for k in range(3) if end[k]!=start[k]]
            order.sort(key=lambda k:((start[k]+end[k])/2-last[k])/(cur[k]-last[k]))
            for k in order:
                p=list(path[-1])
                p[k]=end[k]
                path.append(tuple(p))
            last=cur
    return path

def panel_states(name,preferred='north',half='bottom'):
    """Try the actual two horizontal levels, then the four upright planes."""
    from policy import state
    for h in (half,'top' if half=='bottom' else 'bottom'):
        yield state(name,facing=preferred,half=h)
    for face in dict.fromkeys((preferred,*D)):
        yield state(name,facing=face,open='true',half=half)


def seat_panel(s,contacts,other=()):
    """Solve a panel against all intended neighbours without bridging bystanders.
    Contacts are (direction from panel, neighbouring state) pairs.
    """
    name=s.split(':')[-1].split('[')[0]
    if not name.endswith('_trapdoor') or not contacts:return None
    face=next((f for f in D if 'facing='+f in s),'north')
    half='top' if 'half=top' in s else 'bottom'
    for t in dict.fromkeys((s,*panel_states(name,face,half))):
        if all(joint_ok(t,n,d,True) for d,n in contacts) and not any(
                area(t,n,d)>0 for d,n in other):
            return t
    return None


def accent_pair(p,s,frame,links):
    """Only the two ends of a real mixed-height edge can support its trim."""
    adjacent=[plus(p,d) for d in AXES if plus(p,d) in frame]
    hits=[q for q in adjacent if area(s,frame[q],plus(q,neg(p)))>0]
    if len(hits)!=2:return False
    a,b=hits
    return (a[1]!=b[1] and edge(a,b,True) in links and
            all(area(s,frame[q],plus(q,neg(p)))>=MIN_FACE for q in hits))


def fit(frame,partial=True,joints=None):
    """Solve only intended face steps; no voxels are inserted to close gaps."""
    from policy import state,post_clear
    out=dict(frame)
    graph=joint_graph(frame,joints)
    links=[(p,q) for p in graph for q in graph[p] if p<q]
    if not partial:
        if gaps(out,links):raise ValueError('unresolved full-block joint')
        return out

    def directions(p):
        return [d for d in AXES if plus(p,d) in graph[p]]

    def free_sides(p):
        return post_clear(p,frame)

    # Work up from a terminal, stopping at a fork. A long blade reads as a
    # board. Use centred posts instead, with a short collar only in clear air.
    terminals=set()
    for p,s in frame.items():
        if '_slab[' not in s or directions(p)!=[UP]:continue
        line=[p]
        q=plus(p,UP)
        while q in graph and '_slab[' in frame[q] and set(directions(q))=={UP,neg(UP)}:
            line.append(q)
            q=plus(q,UP)
        stem='dark_oak' if 'dark_oak' in s else 'spruce'
        if len(line)==1:
            face=next((name for name,d in D.items() if plus(q,neg(d)) in graph[q]),'north')
            panel=state(stem+'_trapdoor',open='true',facing=face)
            if not any(plus(p,d) in frame and area(panel,frame[plus(p,d)],d) for d in D.values()):
                out[p]=panel
        else:
            for v in line:
                if free_sides(v):
                    out[v]=state(stem+'_fence')
            if len(line)>=4 and free_sides(line[-1]):
                out[line[-1]]=state('mud_brick_wall')
        terminals.update(line)

    # A vertical endpoint must reach its own joint regardless of nearby twigs.
    for p,s in list(out.items()):
        if '_slab[' not in s:continue
        ds=directions(p)
        if (UP in ds)!=(neg(UP) in ds):
            out[p]=state(s[10:].split('[')[0],type='top' if UP in ds else 'bottom')

    # On a plate/half-block seam retain a good slab and move the panel first.
    for p,s in list(out.items()):
        if '_trapdoor[' not in s:continue
        fixed=seat_panel(s,[(d,out[plus(p,d)]) for d in directions(p)],
                       [(d,out[plus(p,d)]) for d in AXES
                        if plus(p,d) in out and plus(p,d) not in graph[p]])
        if fixed:out[p]=fixed

    def options(p):
        s=out[p]
        stem='dark_oak' if 'dark_oak' in s else 'spruce'
        ds=directions(p)
        yield s
        if '_trapdoor[' in s:
            yield from panel_states(s[10:].split('[')[0])
        if 'pointed_dripstone' in s or 'composter' in s:return
        if '_slab[' in s or '_stairs[' in s or p in terminals:
            for half in ('bottom','top'):
                yield state(stem+'_slab',type=half)
            if not any('_stairs[' in out.get(plus(p,d),'') for d in D.values()):
                for face,d in D.items():
                    if d in ds:
                        for half in ('top','bottom'):
                            yield state(stem+'_stairs',facing=face,half=half)
            if set(ds)=={UP,neg(UP)} and free_sides(p):
                yield state(stem+'_fence')
        axis=max(range(3),key=lambda i:sum(abs(d[i]) for d in ds))
        yield state(stem+'_wood',axis='xyz'[axis])

    def costs(p,other):
        # Do not trade a good joint for a different broken one. Prefer thin
        # repairs and penalize closing an unrelated gap, even at a junction.
        for s in dict.fromkeys(options(p)):
            if s==out[p]:
                yield 0,s
                continue
            price=10 if '_wood[' in s else 3 if '_stairs[' in s else 1
            for d in AXES:
                v=plus(p,d)
                if v==other or v not in frame: continue
                new=area(s,out[v],d)
                if v in graph[p]:
                    if new<MIN_FACE and area(out[p],out[v],d)>=MIN_FACE:break
                elif new and not area(frame[p],frame[v],d):
                    price+=20
            else:
                yield price,s

    # Solve both ends together; an isolated half mismatch costs one flip.
    for p,q in sorted(links):
        d=plus(q,neg(p))
        if area(out[p],out[q],d)>=MIN_FACE:continue
        best=None
        for ca,a in costs(p,q):
            for cb,b in costs(q,p):
                if best and ca+cb>=best[0]:continue
                if '_stairs[' in a and '_stairs[' in b and not d[1]:continue
                if area(a,b,d)>=MIN_FACE:best=(ca+cb,a,b)
        if not best:raise ValueError(f'unsupported joint {p} to {q}')
        _,out[p],out[q]=best
    if gaps(out,links):raise ValueError('unsupported joint')
    return out


def limb(points, order, partial=True, stem='dark_oak', taper=.6, *, joints=None):
    """Propose oriented branch blocks before solving all junctions together."""
    from policy import state
    path=curve(points)
    for i,p in enumerate(path):
        if i and joints is not None:joints.add(edge(path[i-1],p))
        d=tuple(a-b for a,b in zip(p,path[max(i-1,0)]))
        axis='x' if d[0] else 'z' if d[2] else 'y'
        if partial and (order>1 or i>=len(path)*(.6-.35*taper)):
            s=state(stem+'_slab',type='top' if i+1<len(path) and path[i+1][1]>p[1] else 'bottom')
        else:
            s=state(stem+'_wood',axis=axis)
        yield p,s

def shoulders(c,width,depth,*,frame=(),bounds=None,blocked=(),joints=None):
    """Use local structural load and asymmetric limits, never tree height alone."""
    import random
    if c.get('architecture')=='palm':return []
    maturity=c.get('maturity','auto')
    diameter=c.get('diameter_m')
    if diameter is None:
        if maturity!='old':return []
        diameter=min(width,depth)*.055/c['scale']
    size=diameter*c['scale']
    if size<(1.55 if maturity=='young' else 1.05):return []

    rng=random.Random('shoulder:'+str(21001 if c.get('seed') is None else c['seed']))
    xmin,xmax,zmin,zmax=bounds or (-(width//2),(width-1)//2,-(depth//2),(depth-1)//2)
    frame=set(frame)
    occupied=set(blocked)|frame
    # Outlying limbs exert more influence than the central vertical column.
    sx=sz=0
    for x,y,z in frame:
        sx+=x*(abs(x)+abs(z))
        sz+=z*(abs(x)+abs(z))
    strength=max(abs(sx),abs(sz),1)
    def allowed(p):
        x,y,z=p
        return xmin<=x<=xmax and zmin<=z<=zmax and p not in occupied
    scores={d:(d[0]*sx+d[2]*sz)/strength+rng.uniform(-.36,.36)
            for d in D.values() if allowed(d)}
    if not scores:return []
    directions=sorted(scores,key=scores.get,reverse=True)
    main=directions[0]
    flank=next((d for d in directions[1:] if d!=neg(main)),None)
    result=[]
    def attach(parent,p):
        if not allowed(p) or (parent!=(0,0,0) and parent not in result):return
        result.append(p)
        occupied.add(p)
        if joints is not None:joints.add(edge(parent,p))
    for d in (main,flank or neg(main)):
        attach((0,0,0),d)
    attach(main,plus(main,UP))
    if size>=1.45:
        attach((0,0,0),neg(main))
        if flank:
            attach(flank,plus(flank,UP))
            # Budget one offset toe. Let it follow the long or the short side
            # without widening both feet or growing past the available space.
            alternatives=[(main,plus(main,neg(flank))),(flank,plus(flank,neg(main)))]
            if rng.random()<.4:alternatives.reverse()
            for parent,toe in alternatives:
                if allowed(toe):
                    attach(parent,toe)
                    break
        attach(main,plus(main,main))
    if size>=2:
        attach(plus(main,UP),plus(plus(main,UP),UP))
        attach(neg(main),plus(neg(main),UP))
        if flank:attach((0,0,0),neg(flank))
    return result


def taper_members(cells,links,*,frozen):
    """Narrow real risers, short offshoots and elbows without breaking their graph.
    A shaped side arm is explicit, can only follow a face joint, and needs freeze.
    Leave accepted thin diagonal edges, forks, trim seats and main wood intact.
    """
    from policy import state,post_clear
    frame={p:v[0] for p,v in cells.items() if v[1]=='skeleton'}
    graph=joint_graph(frame,links,diagonal=True)
    for p in frame:
        s,role,order,idx=cells[p]
        ds=[plus(q,neg(p)) for q in graph[p]]
        if not order or not ds or len(ds)>2 or any(d not in AXES for d in ds):continue
        if any(cells.get(plus(p,d),('',None))[1]=='detail' for d in AXES):continue
        sides=[name for name,d in D.items() if d in ds]
        if sides and not frozen:continue
        if len(sides)==2 and (order<2 or neg(ds[0])!=ds[1]):continue
        if not sides and not frozen and not post_clear(p,{q:v[0] for q,v in cells.items()}):continue
        if order==1 and '_wood[' in s and sides and all(not d[1] for d in ds):continue
        if not any(x in s for x in ('_wood[','_stairs[','_slab[')):continue
        fence=state('dark_oak_fence',**{name:'true' for name in sides})
        wall=state('nether_brick_wall',**{name:'tall' for name in sides})
        for t in ((fence,wall) if order>=2 else (wall,fence)):
            if all(joint_ok(t,frame[plus(p,d)],d) for d in ds):
                frame[p]=t
                cells[p]=(t,role,order,idx)
                break
