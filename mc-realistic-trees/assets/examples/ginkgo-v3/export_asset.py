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
name=ASSET_NAME
(P/(name+'.schem')).write_bytes(gzip.compress(nbt,mtime=0))
# Optional Script Brush counterpart, exact same positions and state map, no air writes.
# Target surface (x,y,z) is the ground block; tree starts one block higher.
pnames={s:'b'+str(i) for i,s in enumerate(pal) if i}
def state_lua(s):
 a=s.removeprefix('minecraft:'); bid=a.split('[')[0]; val='blocks.'+bid
 if '[' in a:
  for prop in a.split('[')[1][:-1].split(','):val=f'withBlockProperty({val},"{prop}")'
 return val
lines=['$once$','-- '+ASSET_LABEL+' 1:1.25 scale. Java 1.21.11 / Axiom.','-- Click the ground block at trunk center. Only air is modified.','-- Frozen detail blocks require Force Place / No Updates; test in a copy.','-- Same model as the .schem. No gamerule changes.','local overwrite=$boolean(允许覆盖已有方块,false)$','local frozen=$boolean(冻结装饰细节,true)$','local coral=$boolean(冻结珊瑚碎叶,true)$','if not frozen then coral=false end']
for s,b in pnames.items():
 expr=state_lua(s)
 if 'horn_coral' in s:
    # Same geometric cell, non-coral alternate if game does not preserve dry coral.
    alternate=state_lua(state('yellow_stained_glass_pane',north='true',south='true',east='true',west='true',waterlogged='false')) if 'fan' in s else state_lua(state('yellow_stained_glass_pane',east='true',west='true',north='false',south='false',waterlogged='false'))
    expr=f'(coral and {expr} or {alternate})'
 lines.append('local '+b+'='+expr)
# Group points by state & contiguous x-runs to reduce script size and calls overhead.
groups=collections.defaultdict(list)
for p,s in V.items():groups[s].append(p)
lines+=['local function put(dx,dy,dz,b)','  if overwrite or getBlock(x+dx,y+1+dy,z+dz)==blocks.air then','    setBlock(x+dx,y+1+dy,z+dz,b)','  end','end','local function run(x0,x1,yy,zz,b)','  for xx=x0,x1 do put(xx,yy,zz,b) end','end']
for s in sorted(groups,key=lambda s:(2 if s in set(accents.values()) else 1 if ('_leaves[' in s or '_stained_glass' in s or s in FOLIAGE_STATES) else 0,s)):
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
colors.update(EXTRA_COLORS)
def color(s):return colors[s.split(':')[1].split('[')[0]]
def tint(c,a):return tuple(int(max(0,min(255,v*a))) for v in c)
def render(angle,bare=False):
 visible={p:s for p,s in V.items() if not bare or p in old_wood or 'button[' in s}
 im=Image.new('RGB',(600,560),(230,232,224));d=ImageDraw.Draw(im)
 ca,sa=math.cos(angle),math.sin(angle)
 sz=min(19,300/max(h,1))
 def rot(x,z):return (ca*x-sa*z,sa*x+ca*z)
 def proj(x,y,z):
  a,b=rot(x,z);return (300+sz*a,440-sz*(.88*y+.52*b))
 # ground diamond
 ground=[proj(x,-.01,z) for x,z in [(lo[0]-1,lo[2]-1),(hi[0]+1,lo[2]-1),(hi[0]+1,hi[2]+1),(lo[0]-1,hi[2]+1)]]
 d.polygon(ground,fill=(198,204,191))
 faces=[]
 for p,s in visible.items():
  x,y,z=p;c=color(s); n=s.split(':')[1].split('[')[0]
  # full cubes for leaves/wood, exact-ish narrower fence posts and horizontal rails for branch rendering
  boxes=[(x-.5,y,z-.5,x+.5,y+1,z+.5)]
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
  if n.endswith('_trapdoor'):
   dx='facing=east' in s or 'facing=west' in s
   side=1 if ('facing=east' in s or 'facing=south' in s) else -1
   if 'open=true' in s:
    bx=x+side*.41 if dx else x;bz=z+side*.41 if not dx else z
    boxes=[(bx-(.09 if dx else .5),y,bz-(.5 if dx else .09),bx+(.09 if dx else .5),y+1,bz+(.5 if dx else .09))]
   else:boxes=[(x-.5,y,z-.5,x+.5,y+.1875,z+.5)]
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
d=ImageDraw.Draw(out);d.text((25,10),ASSET_LABEL+' / 1:1.25    |    VOXEL PREVIEW - NOT IN-GAME',fill=(40,55,35))
d.text((25,570),f'W {w} x H {h} x D {l}   |   {len(V)} non-air blocks   |   view A',fill=(40,55,35));d.text((625,570),'View B / approx colors & partial-block shapes',fill=(40,55,35));d.text((1225,570),'Bare skeleton / bark and partial blocks',fill=(40,55,35))
out.save(P/(name+'_预览.png'))
(P/'model.json').write_text(json.dumps({'lo':lo,'hi':hi,'palette':pal,'blocks':[[*p,s] for p,s in sorted(V.items())]},ensure_ascii=False))
print('dimensions:',w,h,l,'nonair:',len(V),'wood:',len(wood),'states:',len(pal),'lua lines:',len(lines),'bounds:',lo,hi)
print('counts:',collections.Counter(s.split('[')[0] for s in V.values()))
print('lua runtime:',ctypes.util.find_library('lua5.3'),ctypes.util.find_library('lua5.4'))
