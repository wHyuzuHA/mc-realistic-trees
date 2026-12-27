"""Optional lightening pass on *intended* rasterized branch paths.

The legacy face route stays as a safe fallback. Never connect incidental
neighbours; remove one redundant corner only when actual sections meet.
"""
from collections import Counter
from sections import AXES,D,area,edge,gaps,joint_graph,joint_ok,plus,neg,panel_states,seat_panel,accent_pair
from policy import state,connected_with_joints

def delta(a,b):return plus(b,neg(a))

def simplify(cells, joints, *, partial, decorations, protected=(), order_key=None):
    """cells maps pos -> (state,role,order,branch). Returns new cells and edges.

    Existing canopy/decoration positions and control points are unchanged.
    No extra coordinate is introduced. A removable mixed-height bend may
    retain a much thinner bark accent if it touches both intended endpoints.
    """
    cells=dict(cells)
    frame={p:v[0] for p,v in cells.items() if v[1]=='skeleton'}
    graph=joint_graph(frame,joints,rooted=True)
    links={edge(a,b) for a,b in joints}
    protected=set(protected)|{(0,0,0)}
    key=order_key or {p:i for i,p in enumerate(cells)}.__getitem__
    counts=[Counter(p[i] for p in cells) for i in range(3)]
    extent=[(min(n),max(n)) for n in counts]
    changed=set()
    accents=set()
    removed=0

    def alternatives(p):
        s=frame[p]
        yield s
        if not partial or cells[p][2]==0:return
        # In the existing path only reorient half- or stair-sized ends.
        # A full member remains full, a fine post remains fine.
        name=s.split(':')[1].split('[')[0]
        if name.endswith('_trapdoor'):
            yield from panel_states(name)
            return
        if not name.endswith(('_slab','_stairs')):return
        stem=name.rsplit('_',1)[0]
        for half in ('bottom','top'):
            yield state(stem+'_slab',type=half)
        if name.endswith('_stairs'):
            # Preserve the original facing, avoid neighbouring corner stairs.
            face=next(v for v in D if 'facing='+v in s)
            for half in ('bottom','top'):
                yield state(stem+'_stairs',facing=face,half=half)

    def valid_end(p,s,other,mid):
        for q in graph[p]-{mid,other}:
            if not joint_ok(s,frame[q],delta(p,q),True):return False
        if s!=frame[p]:
            for d in AXES:
                q=plus(p,d)
                if q in frame and q not in graph[p] and q!=mid:
                    if area(s,frame[q],d)>area(frame[p],frame[q],d):return False
        return True

    def thin_accent(mid,a,b,sa,sb):
        if not (partial and decorations and a[1]!=b[1]):return None
        if any(sum(abs(i-j) for i,j in zip(mid,q))<=2 for q in accents):return None
        if not any('_wood[' in s or '_stairs[' in s for s in (sa,sb)):return None
        # Seat against the level of the upper/lower member first. A closed
        # plate at the opposite level can touch the side but leave 13/16 air.
        stem='dark_oak' if 'dark_oak' in cells[mid][0] else 'spruce'
        contacts=[(delta(mid,a),sa),(delta(mid,b),sb)]
        vertical=next(d for d,s in contacts if d[1])
        side=next(d for d,s in contacts if not d[1])
        face=next(k for k,v in D.items() if v==neg(side))
        s=state(stem+'_trapdoor',half='top' if vertical[1]>0 else 'bottom',facing=face)
        avoid=[(d,frame[q]) for d in AXES for q in [plus(mid,d)]
               if q in frame and q not in (a,b)]
        return seat_panel(s,contacts,avoid)

    for mid in sorted(frame,key=key):
        if mid in protected or cells[mid][2]==0 or len(graph[mid])!=2:continue
        # Endpoints and forks never disappear, nor do thick main/secondary
        # members. A full corner used by fit can be removed on a fine branch.
        if any(mid[i] in extent[i] and counts[i][mid[i]]==1 for i in range(3)):continue
        a,b=sorted(graph[mid],key=key)
        if a in changed or b in changed or mid in changed:continue
        if delta(mid,a) not in AXES or delta(mid,b) not in AXES:continue
        d=delta(a,b)
        if sum(bool(x) for x in d)!=2 or max(map(abs,d))!=1:continue
        if a in graph[b]:continue
        # Stay light/high-order. A primary fork of all thick timber reads
        # better with a broad face transition.
        if cells[mid][2]==1 and all('_wood[' in frame[p] for p in (a,mid,b)):continue
        # Both neighbour states are considered jointly; no insertion and no
        # full-block filler. Prefer unchanged endpoints or one half flip.
        best=None
        for sa in dict.fromkeys(alternatives(a)):
            if not valid_end(a,sa,b,mid):continue
            for sb in dict.fromkeys(alternatives(b)):
                if not valid_end(b,sb,a,mid):continue
                if not joint_ok(sa,sb,d,True):continue
                cost=(sa!=frame[a])+(sb!=frame[b])
                if best is None or cost<best[0]:best=(cost,sa,sb)
        if best is None:continue
        _,sa,sb=best
        new_links=(links-{edge(a,mid),edge(mid,b)})|{edge(a,b,True)}
        # Preserve access to foliage through faces or explicit diagonal
        # structural edges. In particular never orphan the only leaf anchor.
        remaining=cells.keys()-{mid}
        if not connected_with_joints(remaining,new_links):continue
        accent=thin_accent(mid,a,b,sa,sb)
        for p,s in ((a,sa),(b,sb)):
            frame[p]=s;cells[p]=(s,*cells[p][1:])
        graph[a].remove(mid);graph[b].remove(mid)
        graph[a].add(b);graph[b].add(a)
        del graph[mid];del frame[mid]
        old=cells.pop(mid)
        for i in range(3):counts[i][mid[i]]-=1
        if accent:
            # Keep as detail only, never counted as a structural edge.
            cells[mid]=(accent,'detail',4,old[3]);accents.add(mid)
            for i in range(3):counts[i][mid[i]]+=1
        links=new_links
        changed.update((a,b))
        removed+=1

    # Later edits may change a neighbouring profile. A cosmetic piece is
    # expendable, its geometric test is not.
    for p in accents:
        if not accent_pair(p,cells[p][0],frame,links):del cells[p]
    joint_graph(frame,links,rooted=True,diagonal=True)
    if gaps(frame,links,diagonal=True):raise ValueError('diagonal geometry regression')
    return cells, sorted(links), removed
