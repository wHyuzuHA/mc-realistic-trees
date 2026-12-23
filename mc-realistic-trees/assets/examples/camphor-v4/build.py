import math, random, struct, gzip, json, collections, pathlib, ctypes.util
from PIL import Image, ImageDraw, ImageFont
P = pathlib.Path(__file__).parent
random.seed(20261224)
SCALE=1.25
def scale_point(p):return tuple(int(math.floor(n*SCALE+0.5)) for n in p)
V = {}
wood=set()
twig=set()
N = [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
add = lambda p,q:tuple(a+b for a,b in zip(p,q))
def state(name,**kwargs): return 'minecraft:'+name+('['+','.join(f'{k}={v}' for k,v in sorted(kwargs.items()))+']' if kwargs else '')
def line(a,b):
    # 6-connected voxel path, prioritize the dimension that most closely follows segment.
    p=list(a); out=[tuple(p)]; d=[b[i]-a[i] for i in range(3)]; done=[0]*3
    while tuple(p)!=b:
        axis=min((i for i in range(3) if p[i]!=b[i]),key=lambda i:(done[i]+0.5)/abs(d[i]))
        p[axis]+=1 if d[axis]>0 else -1; done[axis]+=1;out.append(tuple(p))
    return out
def path(points, fine=False):
    points=[scale_point(p) for p in points]
    for a,b in zip(points,points[1:]):
        pts=line(a,b)
        for i,p in enumerate(pts):
            if p in wood:continue
            if fine:
                twig.add(p);continue
            q=pts[i+1] if i+1<len(pts) else pts[max(0,i-1)]
            axis='xyz'[next((j for j in range(3) if p[j]!=q[j]),1)]
            V[p]=state('spruce_wood' if random.random()>.18 else 'dark_oak_wood',axis=axis)
            wood.add(p);twig.discard(p)
# trunk: an erect clear bole, then branching from a slightly bent central axis.
path([(0,0,0),(0,3,0),(0,4,1),(0,6,1),(1,8,1),(1,10,1)])
# asymmetric lateral branches, with lower forks and raised endpoints
branches=[
 [(0,3,0),(-1,4,0),(-3,5,0),(-4,7,-1),(-5,8,-1)],
 [(0,4,1),(2,5,1),(3,6,2),(5,7,3),(5,9,3)],
 [(0,4,1),(0,5,-1),(1,7,-3),(1,8,-5)],
 [(0,5,1),(-1,6,3),(-2,7,4),(-3,9,5)],
 [(0,6,1),(2,7,0),(3,9,-1),(4,10,-2)],
 [(1,8,1),(0,9,0),(-1,10,0),(-2,11,-1)],
]
for pts in branches:
    path(pts[:3])
    path(pts[2:],fine=True)
# fine wood arms, ending inside leaf clusters. Distinct branching directions.
tips=[
 ((-3,5,0),(-5,6,2),(-6,7,2)),
 ((-4,7,-1),(-5,8,-3),(-6,9,-3)),
 ((-5,8,-1),(-5,10,0)),
 ((3,6,2),(6,7,1),(6,8,1)),
 ((5,7,3),(6,8,4)),
 ((5,9,3),(4,10,4)),
 ((1,7,-3),(-1,7,-4),(-2,8,-5)),
 ((1,8,-5),(3,9,-5)),
 ((-2,7,4),(-4,7,4),(-5,8,4)),
 ((-3,9,5),(-2,10,4)),
 ((0,5,2),(1,6,4),(1,7,5)),
 ((3,9,-1),(5,10,0)),
 ((4,10,-2),(3,11,-3)),
 ((-2,11,-1),(-3,12,-1)),
 ((1,10,1),(2,11,2),(2,12,2)),
 ((1,10,1),(0,11,0)),
]
for pts in tips:path(list(pts),fine=True)
# Ensure every secondary path starts from the face-connected woody skeleton.
connected={(0,0,0)}; checkq=collections.deque(connected)
allwood=wood|twig
while checkq:
    p0=checkq.popleft()
    for delta in N:
        t=add(p0,delta)
        if t in allwood and t not in connected:connected.add(t);checkq.append(t)
while connected!=allwood:
    a,b=min(((a,b) for a in allwood-connected for b in connected),key=lambda pair:sum(abs(x-y) for x,y in zip(*pair)))
    twig.update(line(a,b));allwood=wood|twig
    checkq=collections.deque(connected)
    while checkq:
        p0=checkq.popleft()
        for delta in N:
            t=add(p0,delta)
            if t in allwood and t not in connected:connected.add(t);checkq.append(t)
# Root flare: two subtle thin offsets, not huge buttress roots.
for p,face in [((-1,0,0),'east'),((0,0,1),'north')]:
    V[p]=state('spruce_stairs',facing=face,half='bottom',shape='straight',waterlogged='false');wood.add(p)
# Fence connectivity from branch geometry, no forced nonsensical connections.
for p in sorted(twig):
    if p in V:continue
    props={name:('true' if add(p,delta) in wood|twig else 'false') for name,delta in [('east',(1,0,0)),('west',(-1,0,0)),('north',(0,0,-1)),('south',(0,0,1))]}
    V[p]=state('spruce_fence',**props,waterlogged='false')
    wood.add(p)
# V3: independent stepped-lobe geometry with reproducible white noise occupancy.
# (x,y,z, rx,ry,rz) in model metres. Centers are staggered by branch tier,
# with deliberate gaps at the lateral and inner crown.
clusters=[
 # lower spreading branch tier, individual flattened foliage pads
 (-5.6,7.1,1.8,1.75,1.15,1.55),(-5.2,7.8,-1.1,1.7,1.22,1.6),
 (-2.9,6.9,3.8,1.5,1.1,1.5),(3.9,6.9,2.6,1.7,1.15,1.55),
 (5.7,7.7,.2,1.55,1.1,1.45),(1.2,7.2,-4.3,1.6,1.15,1.6),
 (-1.6,7.8,-4.7,1.6,1.25,1.5),(1.7,7.2,4.5,1.5,1.0,1.35),
 # intermediate branch layer, larger uneven clumps
 (-5.2,9.5,-3.1,1.8,1.45,1.65),(-3.9,9.8,.8,1.9,1.45,1.8),
 (-4.9,8.8,3.8,1.65,1.3,1.6),(-2.3,9.8,4.9,1.65,1.25,1.5),
 (5.25,9.1,3.4,1.8,1.25,1.65),(5.0,10.1,-.6,1.6,1.33,1.55),
 (3.1,9.5,-4.5,1.85,1.3,1.7),(-3.2,9.7,-2.9,1.4,1.2,1.55),
 (0.1,9.6,3.5,1.65,1.25,1.5),(1.0,9.6,-1.6,1.6,1.1,1.6),
 # upper crown: offset separately rounded lobes, not a uniformly layered sphere
 (-4.0,11.4,-.5,1.65,1.35,1.5),(-2.5,12.2,-2.0,1.8,1.42,1.65),
 (.7,12.35,1.2,1.9,1.38,1.65),(2.6,11.9,-3.0,1.8,1.3,1.65),
 (3.6,11.2,2.7,1.7,1.25,1.55),(-1.4,11.45,3.1,1.55,1.2,1.5),
 (0.0,11.0,-.1,1.5,1.1,1.55),
]
# transformed ellipsoids: scale position and shape consistently, carve layered gaps.
clusters=[tuple(v*SCALE for v in c) for c in clusters]
leaf_rng=random.Random(381203)
def leafstate(p,near):
    x,y,z=p
    # coherent green palette. No spruce leaves or blue-green conifer blocks.
    # subtle dark oak shade is blended at voxel level, never a whole isolated colour lobe.
    seed=leaf_rng.random()
    if seed<.20 and y<13:n='dark_oak_leaves'
    elif seed<.085 and y>=12:n='azalea_leaves'
    else:n='oak_leaves'
    return state(n,distance=7,persistent='true',waterlogged='false')
candidates={}
for y in range(5,18):
 for z in range(-9,10):
  for x in range(-10,11):
    p=(x,y,z)
    if p in V: continue
    scores=[((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2 for cx,cy,cz,rx,ry,rz in clusters]
    i=min(range(len(scores)),key=scores.__getitem__)
    q=scores[i]
    if q>1.02:continue
    # Every voxel receives an independent, seeded leaf/air draw within its closest lobe.
    # Dense but porous core, finer ragged perimeter; no solid fill path.
    probability=.84 if q<.32 else .70 if q<.64 else .48
    candidates[p]=(i,q,probability)
    if leaf_rng.random()<probability:V[p]=leafstate(p,i)
print('Pre-prune leaf/air mask:',len(candidates),'candidate cells;',sum('_leaves[' in a for a in V.values()),'leaf blocks')
# Remove any isolated disconnected components (face adjacency). Check every visible block belongs to tree.
seen={(0,0,0)};q=collections.deque(seen)
while q:
 p=q.popleft()
 for d in N:
  a=add(p,d)
  if a in V and a not in seen:seen.add(a);q.append(a)
for p in list(V):
 if p not in seen: V.pop(p)
assert wood<=set(V)
assert min(y for x,y,z in V)==0
# V2: selective canopy carving and fine silhouette accents.
# Keep all load-bearing wood and main lobe shapes, reduce dense fused foliage.
def component(blocks):
    seen={(0,0,0)}; q=collections.deque(seen)
    while q:
        p=q.popleft()
        for d in N:
            a=add(p,d)
            if a in blocks and a not in seen:seen.add(a);q.append(a)
    return seen
rng=random.Random(441)
leaves=[p for p,s in V.items() if '_leaves[' in s]
leafset=set(leaves)
# openings distribute around the lower and middle lobes; retain crown tips.
candidates=[p for p in leaves if 6<=p[1]<=15 and 2<=sum(add(p,d) in V for d in N)<=4]
rng.shuffle(candidates)
# Prioritize below-crown visual channels, not random holes through the top.
candidates.sort(key=lambda p: (p[1]>13, abs(p[0])+abs(p[2])<3))
carved=[]
for p in candidates:
    if len(carved)>=10:break
    old=V.pop(p)
    if len(component(V))!=len(V):V[p]=old;continue
    carved.append(p)
# Replace sparse leaf-edge cubes with crossed-plane foliage or slender botanical details.
accents={}
def accent(p,i):
    # Green foliage dominates; pale yellow/white accents only 5-7 per tree.
    n=i%17
    if n==0:return state('white_candle',candles=1,lit='false',waterlogged='false')
    if n==1:return state('azure_bluet')
    if n in (2,3):return state('green_candle',candles=1,lit='false',waterlogged='false')
    if n==4:return state('lime_candle',candles=1,lit='false',waterlogged='false')
    if n in (5,6):return state('oak_sapling',stage=0)
    if n in (7,8,9):return state('fern')
    if n in (10,11,12):return state('fern')
    return state('short_grass')
replacement=[p for p,s in V.items() if '_leaves[' in s and p[1]>=5 and sum(add(p,d) in V for d in N)<=4]
rng.shuffle(replacement)
for p in replacement:
    if len(accents)>=35:break
    # Thin details remain next to woody/leaf structural material; do not isolate whole lobes.
    if sum(add(p,d) in V for d in N)<1:continue
    old=V.pop(p)
    if len(component(V))!=len(V):V[p]=old;continue
    accents[p]=accent(p,len(accents))
# Add airy edge silhouettes at the ends of leaf clusters (no chunks of extra leaves).
surfaces=[]
for p in V:
    if '_leaves[' not in V[p]:continue
    for d in N:
        a=add(p,d)
        if a not in V and a not in accents and 5<=a[1]<=17 and -9<=a[0]<=9 and -8<=a[2]<=8:
            if sum(add(a,dd) in V for dd in N) in (1,2):surfaces.append(a)
surfaces=sorted(set(surfaces));rng.shuffle(surfaces)
for p in surfaces:
    if len(accents)>=85:break
    if any(sum(abs(a-b) for a,b in zip(p,q))<=1 for q in accents):continue
    accents[p]=accent(p,len(accents))
# Some carved openings may take thin foliage, intentionally leave the rest empty.
for p,s in accents.items():V[p]=s
assert len(component(V))==len(V)
print('Carved volume',len(carved),'fine details',len(accents))
# Make leaf distance property physically plausible for vanilla recomputation.
dist={p:0 for p,s in V.items() if 'wood[' in s or 'log[' in s}
queue=collections.deque(dist)
while queue:
 p=queue.popleft()
 if dist[p]>=6:continue
 for d in N:
  a=add(p,d)
  if a in V and '_leaves[' in V[a] and a not in dist:
   dist[a]=dist[p]+1;queue.append(a)
for p,s in list(V.items()):
 if '_leaves[' in s:V[p]=s.replace('distance=7','distance='+str(dist.get(p,7)))
# V4 bark palette and geometric taper. Keep V3 crown coordinates and all greenery.
old_wood={p:V[p] for p in wood}
hdirs={'east':(1,0,0),'west':(-1,0,0),'north':(0,0,-1),'south':(0,0,1)}
opp={'east':'west','west':'east','north':'south','south':'north'}
def adj(p):
    return [k for k,d in hdirs.items() if add(p,d) in old_wood]
def is_original_log(p):
    return p in old_wood and '_wood[' in old_wood[p]
def wall(p,bid='mud_brick_wall'):
    ds=adj(p)
    above=add(p,(0,1,0)) in old_wood
    below=add(p,(0,-1,0)) in old_wood
    # Directional wall arms taper from tall at the load-bearing junction to low at extremities.
    prop={d:('tall' if (above or below) and is_original_log(add(p,hdirs[d])) else 'low') if d in ds else 'none' for d in hdirs}
    post=above or below or len(ds)!=2 or opp[ds[0]]!=ds[1]
    return state(bid,**prop,up=str(post).lower(),waterlogged='false')
def stair(bid,face,half='bottom'):
    return state(bid,facing=face,half=half,shape='straight',waterlogged='false')
def slab(bid,half):
    return state(bid,type=half,waterlogged='false')
for p,old in sorted(old_wood.items()):
    x,y,z=p
    ds=adj(p); vert_up=add(p,(0,1,0)) in old_wood;vert_down=add(p,(0,-1,0)) in old_wood
    v=vert_up or vert_down
    # Ground root flare and a mature bark base, never a uniform wood cylinder.
    if y==0:
        if p==(0,0,0):V[p]=state('dark_oak_wood',axis='y')
        elif x==-1:V[p]=stair('mud_brick_stairs','east')
        else:V[p]=slab('spruce_slab','bottom')
        continue
    if y<=3:
        # Packed mud has fine non-directional mottling; stripped dark oak complements brown bark.
        if y==1:V[p]=state('spruce_wood',axis='y')
        elif y==2:V[p]=state('packed_mud')
        else:V[p]=state('stripped_dark_oak_wood',axis='y')
        continue
    if '_wood[' in old:
        # Branch forks: keep a few robust junctions, use partial blocks for sloping shoulders.
        if y<=6 and len(ds)>=3:
            V[p]=state('stripped_spruce_wood',axis='y') if (x+z+y)%2==0 else state('spruce_wood',axis='y')
        elif y<=8 and len(ds)==1 and vert_up!=vert_down:
            face=opp[ds[0]] if vert_up else ds[0]
            V[p]=stair('mud_brick_stairs' if y%2==0 else 'spruce_stairs',face,'bottom' if vert_up else 'top')
        elif len(ds)==2 and opp[ds[0]]==ds[1] and not v and (x+y+z)%3==0:
            V[p]=slab('mud_brick_slab','top')
        else:
            V[p]=wall(p)
    else:
        # Wide proximal twig segments use a half-width wall, then transition to thin fence;
        # the visible terminal tips keep a consistent brown wood tone.
        near_full=any(is_original_log(add(p,d)) for d in N)
        if near_full and (v or len(ds)>=2) and y<=12:
            V[p]=wall(p)
        elif len(ds)==2 and opp[ds[0]]==ds[1] and not v and (x+y+z)%5==0:
            V[p]=slab('spruce_slab','top')
        else:
            props={d:str(d in ds).lower() for d in hdirs}
            V[p]=state('dark_oak_fence' if y<=8 else 'spruce_fence',**props,waterlogged='false')
# Subtle small bark nodes: closed, unpowered wall-mounted buttons, one or two per trunk.
for p,face in [((1,1,0),'east'),((0,3,-1),'north')]:
    if p not in V:V[p]=state('dark_oak_button',face='wall',facing=face,powered='false')
print('V4 bark forms:',collections.Counter(V[p].split('[')[0] for p in old_wood))
# Sponge schematic v2, verified by round-trip using a separate NBT parser.
lo=tuple(min(p[i] for p in V) for i in range(3)); hi=tuple(max(p[i] for p in V) for i in range(3))
w,h,l=(hi[i]-lo[i]+1 for i in range(3))
pal=['minecraft:air']+sorted(set(V.values())); pi={s:i for i,s in enumerate(pal)}
def pack(fmt,*n):return struct.pack('>'+fmt,*n)
def st(s):
 b=s.encode();return pack('H',len(b))+b
def tag(t,k,data):return bytes([t])+st(k)+data
def integer(k,n):return tag(3,k,pack('i',n))
def short(k,n):return tag(2,k,pack('h',n))
def intarr(k,v):return tag(11,k,pack('i',len(v))+b''.join(pack('i',n) for n in v))
def bytearr(k,b):return tag(7,k,pack('i',len(b))+b)
def compound(k,contents):return tag(10,k,b''.join(contents)+b'\x00')
def emptylist(k):return tag(9,k,bytes([10])+pack('i',0))
def varint(n):
 b=[]
 while n>=128:b.append((n&127)|128);n>>=7
 return bytes(b+[n])
raw=b''.join(varint(pi[V.get((x,y,z),'minecraft:air')]) for y in range(lo[1],hi[1]+1) for z in range(lo[2],hi[2]+1) for x in range(lo[0],hi[0]+1))
nbt=compound('Schematic',[integer('Version',2),integer('DataVersion',4671),short('Width',w),short('Height',h),short('Length',l),intarr('Offset',lo),compound('Metadata',[integer('WEOffsetX',lo[0]),integer('WEOffsetY',lo[1]),integer('WEOffsetZ',lo[2])]),integer('PaletteMax',len(pal)),compound('Palette',[integer(s,i) for i,s in enumerate(pal)]),bytearr('BlockData',raw),emptylist('BlockEntities'),emptylist('Entities')])
name='MR-001_香樟_V4_异材枝干型'
(P/(name+'.schem')).write_bytes(gzip.compress(nbt,mtime=0))
# Optional Script Brush counterpart, exact same positions and state map, no air writes.
# Target surface (x,y,z) is the ground block; tree starts one block higher.
pnames={s:'b'+str(i) for i,s in enumerate(pal) if i}
def state_lua(s):
 a=s.removeprefix('minecraft:'); bid=a.split('[')[0]; val='blocks.'+bid
 if '[' in a:
  for prop in a.split('[')[1][:-1].split(','):val=f'withBlockProperty({val},"{prop}")'
 return val
lines=['$once$','-- MR-001 mature camphor, 1:1.25 scaled. Java 1.21.11 / Axiom.','-- Click the ground block at trunk center. Only air is modified.','-- Frozen detail blocks require Force Place / No Updates; test in a copy.','-- Same model as the .schem. No gamerule changes.','local overwrite=$boolean(允许覆盖已有方块,false)$','local frozen=$boolean(冻结装饰细节,true)$']
for s,b in pnames.items():lines.append('local '+b+'='+state_lua(s))
# Group points by state & contiguous x-runs to reduce script size and calls overhead.
groups=collections.defaultdict(list)
for p,s in V.items():groups[s].append(p)
lines+=['local function put(dx,dy,dz,b)','  if overwrite or getBlock(x+dx,y+1+dy,z+dz)==blocks.air then','    setBlock(x+dx,y+1+dy,z+dz,b)','  end','end','local function run(x0,x1,yy,zz,b)','  for xx=x0,x1 do put(xx,yy,zz,b) end','end']
for s in sorted(groups,key=lambda s:(2 if s in set(accents.values()) else 1 if '_leaves[' in s else 0,s)):
 isdetail=s in set(accents.values())
 if isdetail:lines.append('if frozen then')
 rows=collections.defaultdict(list)
 for xx,yy,zz in groups[s]:rows[yy,zz].append(xx)
 for (yy,zz),xs in sorted(rows.items()):
  xs=sorted(xs); start=prev=xs[0]
  for n in xs[1:]+[10**6]:
   if n!=prev+1:
    if start==prev:lines.append(f'put({start},{yy},{zz},{pnames[s]})')
    else:lines.append(f'run({start},{prev},{yy},{zz},{pnames[s]})')
    start=n
   prev=n
 if isdetail:lines.append('end')
(P/(name+'_Axiom.txt')).write_text('\n'.join(lines)+'\n',encoding='utf-8')
# render the exact voxel silhouette from two isometric views (schematic preview, not Minecraft screenshot)
colors={'spruce_wood':(103,76,50),'dark_oak_wood':(78,57,35),'spruce_fence':(117,83,51),'spruce_stairs':(111,79,48),'oak_leaves':(76,111,44),'dark_oak_leaves':(50,82,34),'spruce_leaves':(56,91,64),'azalea_leaves':(100,131,42),'short_grass':(108,145,59),'fern':(80,125,44),'oak_sapling':(101,150,49),'azure_bluet':(233,238,195),'white_candle':(217,221,202),'green_candle':(55,105,35),'lime_candle':(123,162,45),'mud_brick_wall':(115,91,71),'mud_brick_stairs':(115,91,71),'mud_brick_slab':(115,91,71),'packed_mud':(134,102,76),'stripped_spruce_wood':(122,94,61),'stripped_dark_oak_wood':(100,77,48),'dark_oak_fence':(87,63,42),'spruce_slab':(111,79,48),'dark_oak_button':(79,55,33)}
def color(s):return colors[s.split(':')[1].split('[')[0]]
def tint(c,a):return tuple(int(max(0,min(255,v*a))) for v in c)
def render(angle,bare=False):
 visible={p:s for p,s in V.items() if not bare or p in old_wood or 'button[' in s}
 im=Image.new('RGB',(600,560),(230,232,224));d=ImageDraw.Draw(im)
 ca,sa=math.cos(angle),math.sin(angle)
 sz=17
 def rot(x,z):return (ca*x-sa*z,sa*x+ca*z)
 def proj(x,y,z):
  a,b=rot(x,z);return (300+sz*a,440-sz*(.88*y+.52*b))
 # ground diamond
 ground=[proj(x,-.01,z) for x,z in [(-10,-9),(10,-9),(10,9),(-10,9)]]
 d.polygon(ground,fill=(198,204,191))
 faces=[]
 for p,s in visible.items():
  x,y,z=p;c=color(s); n=s.split(':')[1].split('[')[0]
  # full cubes for leaves/wood, exact-ish narrower fence posts and horizontal rails for branch rendering
  boxes=[(x-.5,y,z-.5,x+.5,y+1,z+.5)]
  if n in ('spruce_fence','dark_oak_fence'):
   boxes=[(x-.125,y,z-.125,x+.125,y+1,z+.125)]
   for key,dx,dz in [('east',1,0),('west',-1,0),('north',0,-1),('south',0,1)]:
    if key+'=true' in s:
     for by in (.38,.75):
      boxes.append((x+min(0,dx)*.5-.06,y+by,z+min(0,dz)*.5-.06,x+max(0,dx)*.5+.06,y+by+.13,z+max(0,dz)*.5+.06))
  if n in ('short_grass','fern','oak_sapling','azure_bluet'):
   boxes=[(x-.035,y,z-.035,x+.035,y+.80,z+.035)]
   for xx,zz,dy in [(-.23,0,.29),(.23,0,.47),(0,-.23,.35),(0,.23,.57),(-.12,.13,.69),(.18,-.12,.65)]:
    boxes.append((x+xx-.09,y+dy,z+zz-.075,x+xx+.09,y+dy+.08,z+zz+.075))
  if n.endswith('_candle'):
   boxes=[(x-.0625,y,z-.0625,x+.0625,y+.40,z+.0625)]
  if n in ('spruce_slab','mud_brick_slab'):
   y0=y+.5 if 'type=top' in s else y;boxes=[(x-.5,y0,z-.5,x+.5,y0+.5,z+.5)]
  if n=='mud_brick_wall':
   boxes=[(x-.25,y,z-.25,x+.25,y+1,z+.25)] if 'up=true' in s else []
   for key,dx,dz in [('east',1,0),('west',-1,0),('north',0,-1),('south',0,1)]:
    hv=1 if key+'=tall' in s else .875 if key+'=low' in s else 0
    if hv:boxes.append((x+min(0,dx)*.5-.1875*(dz!=0),y,z+min(0,dz)*.5-.1875*(dx!=0),x+max(0,dx)*.5+.1875*(dz!=0),y+hv,z+max(0,dz)*.5+.1875*(dx!=0)))
  if n in ('spruce_stairs','mud_brick_stairs'):
   top='half=top' in s;y0=y+.5 if top else y;y1=y if top else y+.5
   boxes=[(x-.5,y0,z-.5,x+.5,y0+.5,z+.5)]
   dx=-1 if 'facing=west' in s else 1 if 'facing=east' in s else 0
   dz=-1 if 'facing=north' in s else 1 if 'facing=south' in s else 0
   boxes.append((x-.5 if dx!=1 else x,y1,z-.5 if dz!=1 else z,x+.5 if dx!=-1 else x,y1+.5,z+.5 if dz!=-1 else z))
  if n=='dark_oak_button':
   dx=1 if 'facing=east' in s else 0;dz=-1 if 'facing=north' in s else 0
   bx=x-.46*dx;bz=z-.46*dz
   boxes=[(bx-(.04 if dx else .15),y+.35,bz-(.04 if dz else .15),bx+(.04 if dx else .15),y+.65,bz+(.04 if dz else .15))]

  for x0,y0,z0,x1,y1,z1 in boxes:
   # face normal, quad vertices. draw only top and two camera-facing sides.
   fs=[((0,1,0),((x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)),1.10),
       ((0,0,-1),((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)),.87),
       ((0,0,1),((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)),.87),
       ((-1,0,0),((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0)),.72),
       ((1,0,0),((x1,y0,z0),(x1,y0,z1),(x1,y1,z1),(x1,y1,z0)),.72)]
   for (dx,dy,dz),v,sh in fs:
    # camera is toward +y and -b; put closer faces last
    if dy==0 and sa*dx+ca*dz>=0: continue
    center=tuple(sum(k[i] for k in v)/4 for i in range(3))
    _,b=rot(center[0],center[2])
    depth=center[1]*.52-b*.88
    # draw surfaces only; full adjacent voxels obscure internal faces
    if n in ('oak_leaves','dark_oak_leaves','spruce_leaves','azalea_leaves','spruce_wood','dark_oak_wood') and add(p,(dx,dy,dz)) in visible and any(t in visible[add(p,(dx,dy,dz))] for t in ('_leaves[','_wood[')):continue
    faces.append((depth,[proj(*t) for t in v],tint(c,sh)))
 for _,poly,c in sorted(faces,key=lambda f:f[0]):d.polygon(poly,fill=c,outline=tint(c,.89),width=1)
 return im
ims=[render(math.radians(38)),render(math.radians(128)),render(math.radians(38),bare=True)]
out=Image.new('RGB',(1800,600),(230,232,224));out.paste(ims[0],(0,30));out.paste(ims[1],(600,30));out.paste(ims[2],(1200,30))
d=ImageDraw.Draw(out);d.text((25,10),'MR-001 / CAMPHOR v4 / 1:1.25    |    VOXEL PREVIEW - NOT IN-GAME',fill=(40,55,35))
d.text((25,570),f'W {w} x H {h} x D {l}   |   {len(V)} non-air blocks   |   view A',fill=(40,55,35));d.text((625,570),'View B / approx colors & partial-block shapes',fill=(40,55,35));d.text((1225,570),'Bare skeleton / V4 bark and partial blocks',fill=(40,55,35))
out.save(P/(name+'_预览.png'))
(P/'model.json').write_text(json.dumps({'lo':lo,'hi':hi,'palette':pal,'blocks':[[*p,s] for p,s in sorted(V.items())]},ensure_ascii=False))
print('dimensions:',w,h,l,'nonair:',len(V),'wood:',len(wood),'states:',len(pal),'lua lines:',len(lines),'bounds:',lo,hi)
print('counts:',collections.Counter(s.split('[')[0] for s in V.values()))
print('lua runtime:',ctypes.util.find_library('lua5.3'),ctypes.util.find_library('lua5.4'))
