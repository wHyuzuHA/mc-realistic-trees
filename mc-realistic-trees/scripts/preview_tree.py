"""Approximate isometric illustration; not Minecraft rendering. Requires Pillow."""
from sections import boxes as section_boxes
import argparse,json,math,pathlib
from PIL import Image,ImageDraw
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("model",type=pathlib.Path);p.add_argument("output",type=pathlib.Path)
p.add_argument('--focus',type=float,nargs=4,metavar=('X','Y','Z','SPAN'),help='bare close-up around X Y Z')
p.add_argument('--close',action='store_true',help='fit two bare frame views to structural bounds')
p.add_argument('--crown-y',type=int,help='report visible structural area from this layer')
a=p.parse_args();a.close=a.close or bool(a.focus);m=json.loads(a.model.read_text(encoding="utf-8"))
V={tuple(r[:3]):r[3] for r in m["blocks"]}
old_wood={tuple(p) for p in m.get("wood",[])}
joint_accents={tuple(p) for p in m.get("joint_accents",[])}
if not old_wood:raise ValueError("Supply explicit wood coordinates for the bare-skeleton panel.")
lo=tuple(min(p[i] for p in V) for i in range(3));hi=tuple(max(p[i] for p in V) for i in range(3))
w,h,l=(hi[i]-lo[i]+1 for i in range(3))
P=a.output.parent;P.mkdir(parents=True,exist_ok=True)
name=a.output.stem
ASSET_LABEL="TREE / "+str(m.get("scale","?"))+" blocks/m"
def add(a,b):return tuple(x+y for x,y in zip(a,b))
colors={'spruce_wood': [103, 76, 50], 'dark_oak_wood': [78, 57, 35], 'spruce_fence': [117, 83, 51], 'spruce_stairs': [111, 79, 48], 'oak_leaves': [76, 111, 44], 'dark_oak_leaves': [50, 82, 34], 'spruce_leaves': [56, 91, 64], 'azalea_leaves': [100, 131, 42], 'short_grass': [108, 145, 59], 'fern': [80, 125, 44], 'oak_sapling': [101, 150, 49], 'azure_bluet': [233, 238, 195], 'white_candle': [217, 221, 202], 'green_candle': [55, 105, 35], 'lime_candle': [123, 162, 45], 'mud_brick_wall': [115, 91, 71], 'mud_brick_stairs': [115, 91, 71], 'mud_brick_slab': [115, 91, 71], 'packed_mud': [134, 102, 76], 'stripped_spruce_wood': [122, 94, 61], 'stripped_dark_oak_wood': [100, 77, 48], 'dark_oak_fence': [87, 63, 42], 'spruce_slab': [111, 79, 48], 'dark_oak_button': [79, 55, 33], 'andesite_wall': [116, 119, 112], 'sponge': [207, 176, 47], 'yellow_wool': [238, 193, 35], 'yellow_terracotta': [185, 131, 31], 'spruce_trapdoor': [113, 81, 48], 'horn_coral': [237, 200, 48], 'horn_coral_fan': [222, 188, 40], 'yellow_stained_glass': [223, 198, 77], 'yellow_stained_glass_pane': [233, 195, 56], 'orange_stained_glass_pane': [221, 149, 43], 'yellow_carpet': [237, 195, 38], 'dandelion': [227, 190, 40], 'yellow_candle': [238, 194, 36], 'orange_candle': [217, 132, 35], 'short_dry_grass': [191, 151, 67], 'birch_fence': [179, 164, 113], 'birch_slab': [188, 171, 119], 'birch_stairs': [188, 171, 119], 'sandstone_wall': [182, 168, 124], 'sandstone_stairs': [182, 168, 124], 'sandstone': [188, 176, 137], 'stripped_birch_wood': [186, 169, 121], 'stripped_oak_wood': [160, 132, 80], 'brown_candle': [118, 82, 48]}
colors.update({k:tuple(v) for k,v in m.get("colors",{}).items()})
def color(s):
    return colors.get(s.split(":")[1].split("[")[0],(135,135,135))
missing=sorted({s.split(":")[1].split("[")[0] for s in V.values()}-colors.keys())
if missing:print("Approximate neutral preview colors (supply RGB):",", ".join(missing))
def tint(c,a):return tuple(int(max(0,min(255,v*a))) for v in c)
def render(angle,bare=False):
 bare=bare or a.close
 visible={p:s for p,s in V.items() if not bare or p in old_wood or p in joint_accents or 'button[' in s}
 im=Image.new('RGB',(600,560),(230,232,224));d=ImageDraw.Draw(im)
 ca,sa=math.cos(angle),math.sin(angle)
 sz=min(19,300/max(h,1),420/max(w+l,1))
 cx=cz=0
 if m.get('format')=='tree-2.1':
  cx=(lo[0]+hi[0])/2
  cz=(lo[2]+hi[2])/2
  sx=abs(ca)*(w+2)+abs(sa)*(l+2)
  sy=.88*h+.52*(abs(sa)*(w+2)+abs(ca)*(l+2))
  sz=min(535/sx,490/sy)
 if a.focus:
  cx,cy,cz,span=a.focus
  sz=465/max(1,span)
 def rot(x,z):return (ca*x-sa*z,sa*x+ca*z)
 focus=a.focus
 def proj(x,y,z):
  a,b=rot(x-cx,z-cz)
  baseline=280+.44*h*sz if m.get('format')=='tree-2.1' else 440
  if focus:baseline=280+.88*cy*sz
  return (300+sz*a,baseline-sz*(.88*y+.52*b))
 # ground diamond
 ground=[proj(x,-.01,z) for x,z in [(lo[0]-1,lo[2]-1),(hi[0]+1,lo[2]-1),(hi[0]+1,hi[2]+1),(lo[0]-1,hi[2]+1)]]
 if not focus:d.polygon(ground,fill=(198,204,191))
 faces=[]
 mask=Image.new('L',im.size)
 md=ImageDraw.Draw(mask)
 for p,s in visible.items():
  x,y,z=p;c=color(s); n=s.split(':')[1].split('[')[0]
  # full cubes for leaves/wood, exact-ish narrower fence posts and horizontal rails for branch rendering
  boxes=[(x-.5,y,z-.5,x+.5,y+1,z+.5)]
  if n=='bamboo':
   boxes=[(x-.07,y,z-.07,x+.07,y+1,z+.07)]
   r=.39 if 'leaves=large' in s else .25
   for sign in (-1,1):
    boxes.extend([(x-r,y+.6,z-.06,x+r,y+.71,z+.06),
                  (x-.065,y+.3,z-r,x+.065,y+.46,z+r),
                  (x+sign*r*.7-.09,y+.48,z-.08,x+sign*r*.7+.09,y+.66,z+.08)])
  if n=='big_dripleaf_stem':
   boxes=[(x-.07,y,z-.07,x+.07,y+1,z+.07)]
  if n=='big_dripleaf':
   boxes=[(x-.05,y,z-.05,x+.05,y+.64,z+.05),(x-.43,y+.57,z-.38,x+.43,y+.68,z+.38)]
  if n.endswith('_fence'):
   boxes=[(x-.125,y,z-.125,x+.125,y+1,z+.125)]
   for key,dx,dz in [('east',1,0),('west',-1,0),('north',0,-1),('south',0,1)]:
    if key+'=true' in s:
     for by in (.38,.75):
      boxes.append((x+min(0,dx)*.5-.06,y+by,z+min(0,dz)*.5-.06,x+max(0,dx)*.5+.06,y+by+.13,z+max(0,dz)*.5+.06))
  if n in ('short_grass','fern','oak_sapling','azure_bluet','short_dry_grass','tall_dry_grass','dandelion','dead_bush'):
   boxes=[(x-.035,y,z-.035,x+.035,y+.80,z+.035)]
   for xx,zz,dy in [(-.23,0,.29),(.23,0,.47),(0,-.23,.35),(0,.23,.57),(-.12,.13,.69),(.18,-.12,.65)]:
    boxes.append((x+xx-.09,y+dy,z+zz-.075,x+xx+.09,y+dy+.08,z+zz+.075))
  if n in ('horn_coral','horn_coral_fan'):
   height=.75 if n=='horn_coral' else .48
   boxes=[(x-.035,y,z-.035,x+.035,y+height,z+.035)]
   for xx,zz,dy in [(-.28,0,.18),(.28,0,.21),(0,-.26,.23),(0,.26,.27),(-.19,.19,.39),(.19,-.19,.36),(.18,.16,.46),(-.18,-.18,.41)]:
    yy=y+dy*height/.75
    boxes.append((x+xx-.07,yy,z+zz-.075,x+xx+.07,yy+.12,z+zz+.075))
   # show realistic fan spread qualitatively, not literal game texture
  if n.endswith('_stained_glass_pane'):
   boxes=[(x-.055,y,z-.055,x+.055,y+1,z+.055)]
   for key,dx,dz in [('east',1,0),('west',-1,0),('north',0,-1),('south',0,1)]:
    if key+'=true' in s:
     boxes.append((x+min(0,dx)*.5-.05*(dz!=0),y,z+min(0,dz)*.5-.05*(dx!=0),x+max(0,dx)*.5+.05*(dz!=0),y+1,z+max(0,dz)*.5+.05*(dx!=0)))
  if n.endswith('_carpet'):boxes=[(x-.5,y,z-.5,x+.5,y+.0625,z+.5)]
  if n.endswith('_candle'):
   boxes=[(x-.0625,y,z-.0625,x+.0625,y+.40,z+.0625)]
  if n.endswith('_slab'):
   y0=y+.5 if 'type=top' in s else y;boxes=[(x-.5,y0,z-.5,x+.5,y0+.5,z+.5)]
  if n.endswith('_wall'):
   boxes=[(x-.25,y,z-.25,x+.25,y+1,z+.25)] if 'up=true' in s else []
   for key,dx,dz in [('east',1,0),('west',-1,0),('north',0,-1),('south',0,1)]:
    hv=1 if key+'=tall' in s else .875 if key+'=low' in s else 0
    if hv:boxes.append((x+min(0,dx)*.5-.1875*(dz!=0),y,z+min(0,dz)*.5-.1875*(dx!=0),x+max(0,dx)*.5+.1875*(dz!=0),y+hv,z+max(0,dz)*.5+.1875*(dx!=0)))
  if n.endswith('_stairs'):
   top='half=top' in s;y0=y+.5 if top else y;y1=y if top else y+.5
   boxes=[(x-.5,y0,z-.5,x+.5,y0+.5,z+.5)]
   dx=-1 if 'facing=west' in s else 1 if 'facing=east' in s else 0
   dz=-1 if 'facing=north' in s else 1 if 'facing=south' in s else 0
   boxes.append((x-.5 if dx!=1 else x,y1,z-.5 if dz!=1 else z,x+.5 if dx!=-1 else x,y1+.5,z+.5 if dz!=-1 else z))
  if n.endswith('_button'):
   dx=1 if 'facing=east' in s else 0;dz=-1 if 'facing=north' in s else 0
   bx=x-.46*dx;bz=z-.46*dz
   boxes=[(bx-(.04 if dx else .15),y+.35,bz-(.04 if dz else .15),bx+(.04 if dx else .15),y+.65,bz+(.04 if dz else .15))]

  if n=='pointed_dripstone':
   r=.245 if 'thickness=base' in s else .174
   boxes=[(x-r,y,z-r,x+r,y+1,z+r)]
  if n=='composter':
   boxes=[(x-.43,y,z-.43,x+.43,y+.94,z+.43)]
  if n.endswith('_fence_gate') and 'open=true' in s:
   boxes=[]
   for sign in [-1,1]:
    # Uprights on the pair of open leaves.
    if 'facing=east' in s or 'facing=west' in s:
     boxes.append((x-.06,y+.25,z+sign*.38-.07,x+.06,y+1,z+sign*.38+.07))
    else:
     boxes.append((x+sign*.38-.07,y+.25,z-.06,x+sign*.38+.07,y+1,z+.06))
    for y0 in [.3,.68]:
     if 'facing=east' in s or 'facing=west' in s:
      boxes.append((x-.37,y+y0,z+sign*.38-.07,x+.37,y+y0+.16,z+sign*.38+.07))
     else:
      boxes.append((x+sign*.38-.07,y+y0,z-.37,x+sign*.38+.07,y+y0+.16,z+.37))
  if n.endswith('_trapdoor') or (m.get("sections") in (1,2,3) and (p in old_wood or p in joint_accents)):
   boxes=[(x-.5+i/16,y+j/16,z-.5+k/16,x-.5+u/16,y+v/16,z-.5+w/16)
          for i,j,k,u,v,w in section_boxes(s)]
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
    # Legacy green axis blocks must not count as visually exposed timber.
    role=2 if p in old_wood and not n.endswith('_leaves') else 1
    if a.crown_y is None or p[1]<a.crown_y:role=0
    faces.append((depth,[proj(*t) for t in v],tint(c,sh),role))
 for _,poly,c,role in sorted(faces,key=lambda f:f[0]):
  d.polygon(poly,fill=c,outline=tint(c,.89),width=1)
  md.polygon(poly,fill=role)
 if a.crown_y is not None and not bare:
  _,foliage,wood=mask.histogram()[:3]
  print('visible structural pixels / crown pixels',wood,foliage+wood,round(100*wood/max(1,foliage+wood),2))
 return im
ims=[render(math.radians(38)),render(math.radians(128)),render(math.radians(38),bare=True)]
out=Image.new('RGB',(1800,600),(230,232,224));out.paste(ims[0],(0,30));out.paste(ims[1],(600,30));out.paste(ims[2],(1200,30))
d=ImageDraw.Draw(out);d.text((25,10),ASSET_LABEL+' | VOXEL PREVIEW - NOT IN-GAME',fill=(40,55,35))
if not a.close:d.text((25,570),f'W {w} x H {h} x D {l}   |   {len(V)} non-air blocks   |   view A',fill=(40,55,35));d.text((625,570),'View B / approx colors & partial-block shapes',fill=(40,55,35));d.text((1225,570),'Bare skeleton / supplied wood coordinates',fill=(40,55,35))
if a.close:
 out=out.crop((0,30,1200,590))
out.save(a.output)
