"""MR-002. Tree-specific geometry and palette only; shared asset exporter unchanged."""
import math,random,struct,gzip,json,collections,pathlib,ctypes.util
from PIL import Image,ImageDraw
P=pathlib.Path(__file__).parent
ASSET_NAME='MR-002_二球悬铃木_V2_丰冠型'
ASSET_LABEL='MR-002 / LONDON PLANE V2'
N=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
H={'east':(1,0,0),'west':(-1,0,0),'north':(0,0,-1),'south':(0,0,1)}
O={'east':'west','west':'east','north':'south','south':'north'}
def add(a,b):return tuple(i+j for i,j in zip(a,b))
def state(n,**p):return 'minecraft:'+n+('['+','.join(f'{k}={v}' for k,v in sorted(p.items()))+']' if p else '')
V={};tier={};axes={}
def line(a,b):
 p=list(a);d=[b[i]-a[i] for i in range(3)];done=[0]*3;out=[a]
 while tuple(p)!=b:
  i=min((j for j in range(3) if p[j]!=b[j]),key=lambda j:(done[j]+.5)/abs(d[j]));p[i]+=1 if d[i]>0 else -1;done[i]+=1;out.append(tuple(p))
 return out
def path(points,kind):
 for a,b in zip(points,points[1:]):
  pts=line(a,b)
  for i,p in enumerate(pts):
   if p in tier and tier[p]<=kind:continue
   q=pts[i+1] if i+1<len(pts) else pts[max(0,i-1)]
   axes[p]='xyz'[next((j for j in range(3) if p[j]!=q[j]),1)]
   tier[p]=kind
# Ground bole stops at open-centred cup; three unequal primary scaffold arms.
path([(0,0,0),(0,4,0),(0,5,0),(0,6,0)],0)
arms=[
 [(0,5,0),(-2,7,0),(-3,9,-1),(-5,12,-1),(-6,14,-2)],
 [(0,6,0),(2,7,1),(3,9,2),(5,11,4),(6,14,5)],
 [(0,6,0),(1,8,-2),(2,11,-4),(3,13,-5),(3,15,-6)]
]
for a in arms:
 path(a[:3],0);path(a[2:],1)
# Secondary fork network. No centre pole, elongated uplifted branch ends.
secondary=[
 [(-3,9,-1),(-5,10,1),(-7,12,2),(-8,15,3)],
 [(-5,12,-1),(-7,13,-3),(-9,15,-4)],
 [(-6,14,-2),(-5,16,-2),(-5,17,-1)],
 [(-5,10,1),(-4,12,4),(-4,14,6)],
 [(3,9,2),(4,11,0),(6,13,-1),(8,15,-1)],
 [(5,11,4),(4,13,6),(3,15,8)],
 [(6,14,5),(7,16,5),(7,17,4)],
 [(2,11,-4),(0,13,-5),(-2,15,-6)],
 [(3,13,-5),(5,14,-6),(7,16,-6)],
 [(3,15,-6),(2,16,-7),(2,18,-6)],
]
for a in secondary:
 path(a[:2],1);path(a[1:],2)
# Terminal tips give individual branch clusters rather than a merged globe.
tips=[
 [(-8,15,3),(-9,16,2)],[(-7,12,2),(-8,13,4)],
 [(-9,15,-4),(-8,17,-4)],[(-7,13,-3),(-7,15,-5)],
 [(-5,17,-1),(-4,18,0)],[(-5,16,-2),(-3,16,-3)],
 [(-4,14,6),(-5,16,7)],[(-4,12,4),(-2,13,5)],
 [(8,15,-1),(9,16,0)],[(6,13,-1),(7,14,-3)],
 [(3,15,8),(2,16,8)],[(4,13,6),(5,14,7)],
 [(7,17,4),(6,18,3)],[(7,16,5),(8,17,6)],
 [(-2,15,-6),(-3,16,-7)],[(0,13,-5),(-1,15,-4)],
 [(7,16,-6),(8,17,-5)],[(5,14,-6),(5,15,-8)],
 [(2,18,-6),(1,18,-5)],[(3,15,-6),(3,16,-4)],
]
for a in tips:path(a,2)
# Root flare, asymmetrically kept below pedestrian clearance.
tier[(-1,0,0)]=1;tier[(0,0,1)]=1
old_wood=set(tier)
def neigh(p):return [k for k,d in H.items() if add(p,d) in tier]
def wall(p,kind):
 ds=neigh(p);up=add(p,(0,1,0)) in tier;down=add(p,(0,-1,0)) in tier
 props={d:('tall' if (up or down) and tier[add(p,H[d])]<2 else 'low') if d in ds else 'none' for d in H}
 return state(kind,**props,up=str(up or down or len(ds)!=2 or O[ds[0]]!=ds[1]).lower(),waterlogged='false')
def stair(name,facing,half='bottom'):return state(name,facing=facing,half=half,shape='straight',waterlogged='false')
def slab(name,half='bottom'):return state(name,type=half,waterlogged='false')
for p,k in sorted(tier.items()):
 x,y,z=p;ds=neigh(p);up=add(p,(0,1,0)) in tier;down=add(p,(0,-1,0)) in tier;vert=up or down
 if y==0 and p!= (0,0,0):V[p]=stair('sandstone_stairs','east') if x<0 else slab('birch_slab');continue
 if k==0 and y<6:
  # Exfoliating olive-gray/cream mottled bark; greenish gray and sand, no birch black stripe.
  b=['stripped_oak_wood','stripped_birch_wood','sandstone','stripped_birch_wood','packed_mud','stripped_birch_wood'][y]
  V[p]=state(b,axis='y') if b.endswith('_wood') else state(b)
 elif k==0:
  if len(ds)>=3:V[p]=state('stripped_birch_wood',axis=axes[p])
  elif len(ds)==1 and up!=down:V[p]=stair('birch_stairs',O[ds[0]] if up else ds[0],'bottom' if up else 'top')
  else:V[p]=wall(p,'sandstone_wall' if (x+y+z)%5 else 'andesite_wall')
 elif k==1:
  if len(ds)==1 and up!=down and (x+y+z)%3==1:V[p]=stair('sandstone_stairs',O[ds[0]] if up else ds[0],'bottom' if up else 'top')
  elif not vert and len(ds)==2 and O[ds[0]]==ds[1] and (x+y+z)%4==0:V[p]=slab('birch_slab','top')
  else:V[p]=wall(p,'sandstone_wall')
 else:
  V[p]=state('birch_fence',**{d:str(d in ds).lower() for d in H},waterlogged='false')
# Independent clumps grouped by three branch tiers; density slightly higher than MR001 V3.
clusters=[
 # Lower spreading canopy ledges around the lower forks.
 (-7,13,2,2.25,1.6,2.15),(-5,14,5,2.2,1.75,2.25),(-2,14,5,1.9,1.65,1.85),
 (6,13,0,2.15,1.6,2.0),(5,14,7,2.25,1.6,1.8),(3,14,5,1.65,1.6,1.9),
 (-1,14,-4.5,2.0,1.6,2.0),(5,14,-7,2.3,1.5,1.7),
 # Middle and outer pads stretch irregularly wide.
 (-9,15.5,2,2.15,1.65,2.15),(-8,15,-4,2.35,1.7,2.05),
 (-6,16,-6,2.15,1.75,2.0),(-5,16,6.5,2.05,1.85,1.9),
 (9,15.5,0,1.95,1.6,2.05),(7,15,-3,2.1,1.6,1.8),
 (7,16,6,2.05,1.7,1.9),(2,16,8,2.2,1.65,1.8),
 (-3,16,-6.5,2.0,1.65,2.0),(7,16.5,-6,2.05,1.75,2.0),
 # Upper offset lobes grouped on each upward scaffold, with a shallow central opening.
 (-7,17.6,-3,2.15,1.9,2.2),(-4,17.6,0,2.25,1.9,2.3),
 (-4,17.2,5,2.15,1.8,2.1),(6,18,3,2.1,1.7,2.2),
 (8,17.2,-4.5,2.1,1.7,2.15),(2,18,-5.8,2.3,1.85,2.3),
 (0,16.6,-3,2.15,1.4,1.8),(3.5,17,5.5,2.0,1.55,2.0),
 # narrow interior sprays, not a central solid core
 (-3,15,-1,1.5,1.3,1.65),(4,15,0,1.7,1.35,1.85),
]
rng=random.Random(90213)
candidates=0
for y in range(10,21):
 for z in range(-10,11):
  for x in range(-11,12):
   p=(x,y,z)
   if p in V:continue
   q=min(((x-a)/rx)**2+((y-b)/ry)**2+((z-c)/rz)**2 for a,b,c,rx,ry,rz in clusters)
   if q>1.02:continue
   candidates+=1
   # V3 engine: core .84, mid .70, edge .48. Here +.05/.04/.05.
   if rng.random()<(.89 if q<.32 else .74 if q<.64 else .53):
    # Avoid discrete contrasting color fields. Plane's palette is bright, similar green.
    u=rng.random();n='oak_leaves' if u<.80 else 'azalea_leaves' if u<.91 else 'dark_oak_leaves'
    V[p]=state(n,distance=7,persistent='true',waterlogged='false')
def connected(blocks):
 found={(0,0,0)};q=collections.deque(found)
 while q:
  p=q.popleft()
  for d in N:
   a=add(p,d)
   if a in blocks and a not in found:found.add(a);q.append(a)
 return found
conn=connected(V)
for p in list(V):
 if p not in conn:V.pop(p)
assert set(tier)<=set(V)
# Subtle twig details, not exaggerated showy flowers; fruit balls tiny brown accents.
accents={}
def deco(i):
 r=i%12
 if r in (0,1):return state('green_candle',candles=1,lit='false',waterlogged='false')
 if r==2:return state('brown_candle',candles=1,lit='false',waterlogged='false')
 if r in (3,4):return state('oak_sapling',stage=0)
 if r in (5,6,7):return state('fern')
 return state('short_grass')
# Replace a modest edge sample; add sparse cross-plane greenery in adjacent air.
cands=[p for p,s in V.items() if '_leaves[' in s and 1<=sum(add(p,d) in V for d in N)<=3];rng.shuffle(cands)
for p in cands:
 if len(accents)>=32:break
 old=V.pop(p)
 if len(connected(V))!=len(V):V[p]=old;continue
 accents[p]=deco(len(accents))
edges=set()
for p,s in V.items():
 if '_leaves[' not in s:continue
 for d in N:
  a=add(p,d)
  if a not in V and a not in accents and 10<=a[1]<=20 and -11<=a[0]<=11 and -10<=a[2]<=10 and sum(add(a,e) in V for e in N)<=2:edges.add(a)
edges=sorted(edges);rng.shuffle(edges)
for p in edges:
 if len(accents)>=90:break
 if any(sum(abs(x-y) for x,y in zip(p,q))<=1 for q in accents):continue
 accents[p]=deco(len(accents))
V.update(accents)
assert len(connected(V))==len(V)
# Vanilla persistent leaves, log distance computed from actual wood.
dist={p:0 for p,s in V.items() if '_wood[' in s}
q=collections.deque(dist)
while q:
 p=q.popleft()
 if dist[p]>=6:continue
 for d in N:
  a=add(p,d)
  if a in V and '_leaves[' in V[a] and a not in dist:dist[a]=dist[p]+1;q.append(a)
for p,s in list(V.items()):
 if '_leaves[' in s:V[p]=s.replace('distance=7','distance='+str(dist.get(p,7)))
wood=old_wood
EXTRA_COLORS={'birch_fence':(179,164,113),'birch_slab':(188,171,119),'birch_stairs':(188,171,119),'sandstone_wall':(182,168,124),'sandstone_stairs':(182,168,124),'sandstone':(188,176,137),'andesite_wall':(116,119,112),'stripped_birch_wood':(186,169,121),'stripped_oak_wood':(160,132,80),'brown_candle':(118,82,48)}
# V2 selective canopy extension. Preserve every accepted V1 voxel and its state.
prior=dict(V)
rnd=random.Random(22024)
expanded=[(a,b,c,rx*1.14,ry*1.06,rz*1.14) for a,b,c,rx,ry,rz in clusters]
# These smaller inset foliage groups span the gap between the upward main limbs;
# they do not fill the entire open crown or change the branch structure.
bridges=[(-2.0,15.4,0.8,2.2,1.75,2.1),(2.0,16.2,1.8,2.15,1.65,2.05),
         (-.4,16.6,-1.8,1.8,1.55,1.9)]
def score(p,cs):
 x,y,z=p
 return min(((x-a)/rx)**2+((y-b)/ry)**2+((z-c)/rz)**2 for a,b,c,rx,ry,rz in cs)
options=[]
for y in range(10,21):
 for z in range(-11,12):
  for x in range(-12,13):
   p=(x,y,z)
   if p in V:continue
   q=score(p,expanded);qb=score(p,bridges)
   if min(q,qb)>1.0:continue
   # Explicit independent acceptance draw: don't turn a cluster into solid fill.
   if rnd.random() > (.80 if min(q,qb)<.5 else .61):continue
   options.append((p,q,qb,rnd.random()))
# Add lobe shoulders first, then modest inter-lobe leaf strands on existing foliage;
# 112 net new leaves = ~29%, no removals/modifications of the old tree.
added={}
def can_attach(p):
 leaf_n=sum(add(p,d) in V and '_leaves[' in V[add(p,d)] for d in N)
 occupied=sum(add(p,d) in V for d in N)
 return occupied>=1 and 1<=leaf_n<=4
def add_leaf(p):
 u=rnd.random();b='oak_leaves' if u<.84 else 'azalea_leaves' if u<.93 else 'dark_oak_leaves'
 V[p]=state(b,distance=7,persistent='true',waterlogged='false');added[p]=V[p]
# Force a bounded number of new outer cells (not an oversize spherical cap).
outer=sorted([z for z in options if max(abs(z[0][0])/11,abs(z[0][2])/9)>.85 and z[1]<1],key=lambda t:t[3]+.25*t[1])
bridge=sorted([z for z in options if z[2]<1 and z[0][1]>=14],key=lambda t:t[3]+.25*t[2])
other=sorted(options,key=lambda t:t[3]+.20*min(t[1],t[2]))
def select(pool,limit):
 for _ in range(3):
  for p,*_ in pool:
   if len(added)>=limit:return
   if p in V or not can_attach(p):continue
   add_leaf(p)
select(outer,43)
select(bridge,76)
select(other,112)
# Extend four already-established outer lobes by one voxel, with irregular tips.
for p in [(-12,15,2),(-12,16,2),(-12,16,3),(11,15,0),(12,16,0),(12,15,0),
          (2,16,10),(3,16,10),(3,17,10),(-3,16,-9),(-3,16,-10),(-4,16,-9)]:
 if p not in V and can_attach(p):add_leaf(p)
# Compute plausible vanilla distances for the additional leaves only.
dist={p:0 for p,s in V.items() if '_wood[' in s}
queue=collections.deque(dist)
while queue:
 p=queue.popleft()
 if dist[p]>=6:continue
 for d in N:
  a=add(p,d)
  if a in V and '_leaves[' in V[a] and a not in dist:dist[a]=dist[p]+1;queue.append(a)
for p in added:V[p]=V[p].replace('distance=7','distance='+str(dist.get(p,7)))
assert all(V[p]==s for p,s in prior.items())
assert len(connected(V))==len(V)
print('V2 additional leaves',len(added),'all V1 states retained',len(prior))
# Do not regenerate exports/verification per species: same known working engine.
print('Candidate volume',candidates,'clumps',len(clusters),'accents',len(accents),'leaf density',sum('_leaves[' in b for b in V.values())/candidates)
exec((P/'export_asset.py').read_text())
