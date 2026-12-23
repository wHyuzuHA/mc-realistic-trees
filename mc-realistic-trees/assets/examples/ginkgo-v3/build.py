"""MR-003 autumn ginkgo. Only tree-specific data, using the tested library exporter."""
import math,random,struct,gzip,json,collections,pathlib,ctypes.util
from PIL import Image,ImageDraw
P=pathlib.Path(__file__).parent;ASSET_NAME='MR-003_银杏_V3_简约枝干型';ASSET_LABEL='MR-003 / GINKGO V3'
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
def path(points,k):
 for a,b in zip(points,points[1:]):
  pts=line(a,b)
  for i,p in enumerate(pts):
   if p in tier and tier[p]<=k:continue
   q=pts[i+1] if i+1<len(pts) else pts[max(0,i-1)]
   axes[p]='xyz'[next((j for j in range(3) if p[j]!=q[j]),1)];tier[p]=k
# Tall, relatively slender ginkgo with a single central leader. Branches are individually
# placed and short enough not to become a cluster of heavy wall structures.
path([(0,0,0),(0,4,0),(0,7,0)],0)
path([(0,7,0),(0,12,0),(0,15,0),(0,17,0)],1)
path([(0,17,0),(0,20,0)],2)
branches=[
 [(0,5,0),(-1,6,-1),(-3,7,-2),(-5,9,-3)],
 [(0,6,0),(2,7,1),(4,9,1),(6,10,2)],
 [(0,7,0),(-1,8,2),(-2,10,4),(-3,11,5)],
 [(0,8,0),(1,9,-2),(2,11,-4),(3,12,-5)],
 [(0,10,0),(-2,11,0),(-4,13,1),(-5,14,2)],
 [(0,11,0),(2,12,1),(4,14,2),(5,15,3)],
 [(0,13,0),(-1,14,-1),(-3,15,-3),(-4,17,-3)],
 [(0,15,0),(1,16,-1),(3,18,-2)],
 [(0,16,0),(-1,17,1),(-2,19,2)]
]
for a in branches:
 path(a[:2],1)
 path(a[1:],2)
# Trim the branch net: just 8 terminal fork paths, not the previous 18 heavy intersections.
tips=[
 [(-3,7,-2),(-4,8,-1),(-5,10,-1)],
 [(4,9,1),(5,10,-1),(6,11,-2)],
 [(-2,10,4),(-4,11,4)],
 [(2,11,-4),(0,12,-5)],
 [(-4,13,1),(-5,14,-1)],
 [(4,14,2),(5,15,0)],
 [(-3,15,-3),(-2,17,-4)],
 [(0,18,0),(1,19,1)]
]
for a in tips:path(a,2)
tier[(-1,0,0)]=1;tier[(0,0,1)]=1
old_wood=set(tier)
def neigh(p):return [d for d,q in H.items() if add(p,q) in tier]
def wall(p):
 ds=neigh(p);v=any(add(p,d) in tier for d in [(0,-1,0),(0,1,0)])
 return state('mud_brick_wall',**{d:('low' if d in ds else 'none') for d in H},up=str(v or len(ds)!=2 or O[ds[0]]!=ds[1]).lower(),waterlogged='false')
for p,k in sorted(tier.items()):
 x,y,z=p;ds=neigh(p);up=add(p,(0,1,0)) in tier;down=add(p,(0,-1,0)) in tier
 if y==0 and p!=(0,0,0):
  V[p]=state('spruce_stairs',facing='east' if x<0 else 'north',half='bottom',shape='straight',waterlogged='false')
 elif y<=5 and x==0 and z==0:
  # One coherent dark gray-brown trunk, sparing texture patch not a multicolored stripe.
  b='dark_oak_wood' if y==0 else 'spruce_wood' if y!=3 else 'stripped_dark_oak_wood'
  V[p]=state(b,axis='y')
 elif k<=1 and x==0 and z==0 and y<=14:
  V[p]=wall(p)
 elif k<=1 and y<=8:
  # just the branch shoulder, not whole branch systems constructed from walls
  V[p]=state('spruce_stairs',facing=O.get(ds[0],'north') if ds else 'north',half='bottom',shape='straight',waterlogged='false')
 else:
  V[p]=state('spruce_fence' if y<13 else 'dark_oak_fence',**{d:str(d in ds).lower() for d in H},waterlogged='false')
# Loose horizontally fanned leaf clusters, branching upwards
clusters=[
 # lower tier (broader, distinct fan groups)
 (-5.2,9.0,-3.0,2.5,1.9,2.3),(-5.3,10.0,-.7,2.25,1.65,2.15),
 (5.7,10.0,1.9,2.5,1.85,2.35),(5.8,11.1,-1.9,2.2,1.7,2.05),
 (-2.8,11.0,5.0,2.35,1.8,2.1),(-4.1,11.5,3.8,2.0,1.6,1.85),
 (2.9,12.0,-5.0,2.4,1.7,2.15),(.3,12.5,-5.1,2.0,1.65,1.9),
 # middle tiers: enlarge lobe geometry rather than raising white-noise occupancy
 (-4.6,13.8,2.2,2.4,1.9,2.15),(-5.4,14.3,-1.2,2.1,1.65,2.15),
 (5.0,14.5,3.2,2.4,1.9,2.3),(5.0,15.3,0.2,2.25,1.7,2.05),
 (-3.7,16.5,-3.0,2.3,1.8,2.2),(-1.9,16.8,-4.0,2.05,1.65,2.0),
 (2.9,17.8,-2.0,2.1,1.65,2.05),(-2.0,18.6,2.0,2.2,1.8,2.0),
 (1.1,19.3,1.1,1.9,1.65,1.75),(0,20.3,-.5,1.55,1.3,1.65),
 # shallow interior lobe sleeves, avoid exposing a bald, straight leader through the middle.
 (-2.2,9.5,-.7,1.85,1.6,1.8),(2.4,10.6,1.0,1.85,1.55,1.8),
 (-1.5,12.4,2.7,1.9,1.55,1.85),(1.5,13.0,-2.4,1.9,1.6,1.9),
 (-1.8,14.6,-.9,1.9,1.65,1.9),(2.0,15.5,1.6,1.85,1.6,1.85),
 (-.8,17.2,1.2,1.75,1.65,1.7),(1.1,18.0,-1.1,1.6,1.4,1.7)
]
clusters=[(a*1.09,b,c*1.09,rx*1.11,ry,rz*1.11) for a,b,c,rx,ry,rz in clusters]
rng=random.Random(30219)
def connected(blocks):
 found={(0,0,0)};q=collections.deque(found)
 while q:
  p=q.popleft()
  for d in N:
   t=add(p,d)
   if t in blocks and t not in found:found.add(t);q.append(t)
 return found
cand={}
for y in range(7,22):
 for z in range(-9,10):
  for x in range(-9,10):
   p=(x,y,z)
   if p in V:continue
   q=min(((x-a)/rx)**2+((y-b)/ry)**2+((z-c)/rz)**2 for a,b,c,rx,ry,rz in clusters)
   if q<=1.03:cand[p]=q
# independent white-noise occupancy, below previous dense canopy limit.
# full-body material is capped; fractured, non-full leaf elements are preferentially used at the edges.
selected={p for p,q in cand.items() if rng.random()<(.87 if q<.33 else .74 if q<.65 else .57)}
# avoid disconnected groups first, retaining contiguous branch network
conn=connected(set(tier)|selected);selected&=conn
def pane(p,warm=False):
 ds=[d for d,delta in H.items() if add(p,delta) in selected or add(p,delta) in tier]
 if not ds:
  ds=['east','west'] if abs(p[0])>=abs(p[2]) else ['north','south']
 # do not rely on all four arms for all voxels, preserve actual irregular silhouette
 if len(ds)==4 and rng.random()<.50:ds=ds[:3]
 return state('orange_stained_glass_pane' if warm else 'yellow_stained_glass_pane',**{d:str(d in ds).lower() for d in H},waterlogged='false')
accents={}
# Coral plant and its fan shape render bright yellow branching leaf-like detail.
# Main compound foliage layers use coral plant first; no giant spherical/rectangular glass blocks.
# All coral states are DRY frozen decoration; no waterlogged water is generated.
# No Updates is essential; script provides a separate coral fallback toggle.
for p in sorted(selected):
 q=cand[p];u=rng.random()
 if u<.41:
  V[p]=state('horn_coral',waterlogged='false')
 elif u<.63:
  V[p]=state('horn_coral_fan',waterlogged='false')
 elif u<.76:
  V[p]=pane(p,warm=False)
 elif u<.84:
  V[p]=state('yellow_wool' if rng.random()<.6 else 'sponge') if q<.48 else state('horn_coral_fan',waterlogged='false')
 elif u<.90:
  b=state('short_dry_grass');V[p]=b;accents[p]=b
 elif u<.96:
  b=state('dandelion');V[p]=b;accents[p]=b
 else:
  b=state('yellow_candle',candles=1,lit='false',waterlogged='false');V[p]=b;accents[p]=b
# Coral is geometrically an independent volume: its non-full silhouette is the point of the design.
# Detached plant accents are culled, without deleting otherwise connected bright fan groups.
base={p:s for p,s in V.items() if p not in accents};reach=connected(base)
for p in list(base):
 if p not in reach: V.pop(p);base.pop(p)
for p in list(accents):
 if not any(add(p,d) in base for d in N):V.pop(p);accents.pop(p)
assert set(tier)<=set(base) and len(connected(V))==len(V)
# V3 only: replace the 13 shoulder stairs in the mid-trunk, leaving root steps,
# golden crown, small accents and all other wood positions unchanged.
prior=dict(V)
slabs={(-1,6,-1):'top',(0,7,1):'top',(2,7,1):'bottom',(0,8,-1):'top'}
traps={(-1,5,0):'east',(1,6,0):'west',(-1,8,1):'south'}
for p,old in prior.items():
 if p[1]<=0 or 'spruce_stairs[' not in old:continue
 if p in slabs:
  V[p]=state('spruce_slab',type=slabs[p],waterlogged='false')
 elif p in traps:
  V[p]=state('spruce_trapdoor',facing=traps[p],half='bottom',open='true',powered='false',waterlogged='false')
 else:
  ds=neigh(p);V[p]=state('spruce_fence',**{d:str(d in ds).lower() for d in H},waterlogged='false')
changes={p:(old,V[p]) for p,old in prior.items() if old!=V[p]}
assert len(changes)==13 and set(V)==set(prior)
print('V3 mid-trunk changes',collections.Counter(new.split('[')[0] for old,new in changes.values()))
wood=old_wood
FOLIAGE_STATES={state(x) for x in ['sponge','yellow_wool']}|{state('horn_coral',waterlogged='false'),state('horn_coral_fan',waterlogged='false')}
EXTRA_COLORS={'andesite_wall':(122,122,116),'packed_mud':(134,102,76),'stripped_dark_oak_wood':(100,77,48),'mud_brick_wall':(112,90,71),'mud_brick_stairs':(112,90,71),'sponge':(207,176,47),'yellow_wool':(238,193,35),'yellow_terracotta':(185,131,31),'spruce_slab':(111,79,48),'spruce_trapdoor':(113,81,48),'horn_coral':(237,200,48),'horn_coral_fan':(222,188,40),'yellow_stained_glass':(223,198,77),'yellow_stained_glass_pane':(233,195,56),'orange_stained_glass_pane':(221,149,43),'yellow_carpet':(237,195,38),'dandelion':(227,190,40),'yellow_candle':(238,194,36),'orange_candle':(217,132,35),'short_dry_grass':(191,151,67)}
counts=collections.Counter(s.split('[')[0] for p,s in V.items() if p not in tier)
print('candidate envelope',len(cand),'foliage+accents',sum(counts.values()),'white-noise occupancy',round(sum(counts.values())/len(cand),3),'partial accents',len(accents),'palette',counts)
exec((P/'export_asset.py').read_text())

# Minimal on-world correction: click the same ORIGINAL ground block.
# Check the existing trunk and replace only the known V2 stairs; never write air.
patch=['$once$','-- MR003 V2 to V3 branch-only upgrade. Click original ground block.','-- All 548 crown blocks are untouched. Enable No Updates for oriented states.']
patch.append('if getBlock(x,y+1,z)~=blocks.dark_oak_wood or getBlock(x,y+2,z)~=blocks.spruce_wood then return end')
patch.append('local function fix(dx,dy,dz,b)')
patch.append('  if getBlock(x+dx,y+1+dy,z+dz)==blocks.spruce_stairs then setBlock(x+dx,y+1+dy,z+dz,b) end')
patch.append('end')
for p,(old,new) in sorted(changes.items()):
 patch.append('fix('+','.join(map(str,p))+','+state_lua(new)+')')
(P/'MR-003_银杏_V2至V3_枝干原位补丁.txt').write_text('\n'.join(patch)+'\n',encoding='utf-8')
