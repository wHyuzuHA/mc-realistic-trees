import pathlib, json, struct, gzip, re, ctypes, ctypes.util, collections
import sys
P=pathlib.Path(sys.argv[1])
m=json.loads((P/'model.json').read_text())
if not __debug__: raise RuntimeError('verification requires Python without -O')
if m.get('format')=='tree-2.1':
 from policy import audit
 audit(m)
expected={(x,y,z):s for x,y,z,s in m['blocks']}
f=next(P.glob('*.schem')); data=gzip.decompress(f.read_bytes()); index=0
def rd(fmt):
 global index
 result=struct.unpack_from('>'+fmt,data,index);index+=struct.calcsize('>'+fmt)
 return result[0] if len(result)==1 else result
def txt():
 global index
 n=rd('H');b=data[index:index+n];index+=n;return b.decode()
def payload(t):
 global index
 if t==2:return rd('h')
 if t==3:return rd('i')
 if t==7:
  n=rd('i'); b=data[index:index+n]; index+=n;return b
 if t==8:return txt()
 if t==9:
  ty=rd('B');n=rd('i');return [payload(ty) for _ in range(n)]
 if t==10:
  d={}
  while (ty:=rd('B')):
   key=txt();d[key]=payload(ty)
  return d
 if t==11:
  n=rd('i');return [rd('i') for _ in range(n)]
 raise ValueError(t)
assert rd('B')==10 and txt()=='Schematic'
s=payload(10)
assert len(data)==index and s['Version']==2 and s['DataVersion']==4671
assert s['Offset']==m['lo']
palette={v:k for k,v in s['Palette'].items()}
assert len(palette)==s['PaletteMax']
values=[]; value=shift=0
for b in s['BlockData']:
 value|=(b&127)<<shift
 if b&128:shift+=7
 else:values.append(value);value=shift=0
assert not shift
w,h,l=s['Width'],s['Height'],s['Length'];assert len(values)==w*h*l
actual={}
lo=s['Offset']
for i,n in enumerate(values):
 p=(lo[0]+i%w,lo[1]+i//(w*l),lo[2]+i//w%l)
 if n:actual[p]=palette[n]
assert actual==expected, 'schem mismatch'
if m.get('format')=='tree-2.1':
 assert [w,h,l]==m['actual_size']
 assert len(expected)==len(m['blocks'])
 assert (0,0,0) in expected
# Lua 5.4 execution against independent stubs. Target y=80 ground, tree placed y+1.
lib=ctypes.util.find_library("lua5.4")
if not lib and '--require-lua' in sys.argv:sys.exit('liblua5.4 required')
if not lib:
 print("PASS NBT round-trip; Lua runtime missing, Lua simulation NOT VERIFIED");sys.exit(0)
lua=ctypes.CDLL(lib)
lua.luaL_newstate.restype=ctypes.c_void_p
lua.luaL_openlibs.argtypes=[ctypes.c_void_p]
lua.luaL_loadstring.argtypes=[ctypes.c_void_p,ctypes.c_char_p];lua.luaL_loadstring.restype=ctypes.c_int
lua.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p];lua.lua_pcallk.restype=ctypes.c_int
lua.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)];lua.lua_tolstring.restype=ctypes.c_void_p
lua.lua_close.argtypes=[ctypes.c_void_p]
src=next(P.glob('*Axiom.txt')).read_text()
def run_script(blocked=False, frozen=True, coral=True):
 L=lua.luaL_newstate();lua.luaL_openlibs(L)
 pre='''x=100; y=80; z=-100
blocks=setmetatable({}, {__index=function(t,k) return "minecraft:"..k end})
local placed={}
function withBlockProperty(b,p)
 local base, props=b:match("^(.-)%[(.-)%]$")
 if not base then base=b;props="" end
 local t={} 
 for k,v in props:gmatch("([^=,]+)=([^,]+)") do t[k]=v end
 local k,v=p:match("([^=]+)=(.+)");t[k]=v
 local items={} for kk,vv in pairs(t) do table.insert(items,kk.."="..vv) end
 table.sort(items);return base.."["..table.concat(items,",").."]"
end
function getBlock(a,b,c)
 local k=a..","..b..","..c
 return placed[k] or "minecraft:air"
end
function setBlock(a,b,c,s)
 local key=a..","..b..","..c
 assert(not placed[key], "duplicate")
 placed[key]=s
end
'''
 if blocked:pre+='placed["100,81,-100"]="minecraft:stone"\n'
 script=re.sub(r'\$boolean\(([^,]+),(true|false)\)\$',lambda m: ('true' if coral else 'false') if '珊瑚' in m[1] else (m[2] if frozen else 'false'),src.replace('$once$',''))
 post='\nlocal out={} for k,v in pairs(placed) do table.insert(out,k.." "..v) end return table.concat(out,"\\n")'
 code=lua.luaL_loadstring(L,(pre+'\n'+script+post).encode())
 if code==0:code=lua.lua_pcallk(L,0,1,0,0,None)
 n=ctypes.c_size_t(); ptr=lua.lua_tolstring(L,-1,ctypes.byref(n));result=ctypes.string_at(ptr,n.value).decode() if ptr else ''
 lua.lua_close(L)
 assert code==0,result
 out={}
 for row in result.splitlines():
  p,b=row.split(' ',1); xx,yy,zz=map(int,p.split(','));out[xx-100,yy-81,zz+100]=b
 return out
assert run_script()==expected, "lua differs from schematic"
blocked=run_script(True)
assert blocked[(0,0,0)]=="minecraft:stone" and len(blocked)==len(expected)
assert all(blocked[p]==s for p,s in expected.items() if p!=(0,0,0))
fallback=run_script(coral=False)
assert set(fallback)==set(expected)
for p,s in expected.items():
 if s.split("[")[0] in ("minecraft:horn_coral","minecraft:horn_coral_fan"):
  assert fallback[p].startswith("minecraft:yellow_stained_glass_pane[")
 else:
  assert fallback[p]==s
print("PASS: NBT round-trip; Lua simulated placement exactly matches; existing-block guard; optional legacy alternate")
print("NOT VERIFIED: actual Minecraft block registry, visual textures, scheduled updates or Axiom client")
