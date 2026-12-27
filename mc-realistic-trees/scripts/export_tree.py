"""Export a sparse Java 1.21.11 tree model to Sponge v2 and Axiom TXT."""
import argparse, gzip, json, pathlib, re, struct
from axiom_txt import render
if not __debug__: raise RuntimeError("export requires Python without -O")
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("model",type=pathlib.Path)
parser.add_argument("output",type=pathlib.Path)
parser.add_argument("--name",default="tree")
parser.add_argument("--schem-only",action="store_true",help="write the complete schematic and model, without a brush")
args=parser.parse_args()
P=args.output; P.mkdir(parents=True,exist_ok=True)
if args.schem_only and any(P.glob('*Axiom.txt')):
    raise ValueError("choose a fresh directory without an old TXT")
name=args.name
assert re.fullmatch(r"[^/\\]+",name) and name not in (".","..")
m=json.loads(args.model.read_text(encoding="utf-8"))
if m.get('format')=='tree-2.1':
    from policy import audit
    audit(m)
elif isinstance(m.get('config'),dict) and any(m['config'].get(k) is False for k in ('frozen_states','non_full_blocks','decorations')):
    raise ValueError('Unclassified legacy model: audit or migrate before restricted export')
V={}
for x,y,z,s in m["blocks"]:
    p=x,y,z
    assert all(type(n) is int for n in p) and y>=0
    assert p not in V, f"repeat: {p}"
    assert re.fullmatch(r"minecraft:[a-z0-9_]+(?:\[[a-z0-9_]+=[a-z0-9_]+(?:,[a-z0-9_]+=[a-z0-9_]+)*\])?",s),s
    assert s not in ("minecraft:air","minecraft:cave_air","minecraft:void_air"),s
    if '[' in s:
        base,props=s[:-1].split('[')
        parts=props.split(',')
        assert len({t.split('=')[0] for t in parts})==len(parts)
        s=base+'['+','.join(sorted(parts))+']'
    V[p]=s
assert (0,0,0) in V, "trunk origin missing"
lo=tuple(min(p[i] for p in V) for i in range(3)); hi=tuple(max(p[i] for p in V) for i in range(3))
w,h,l=(hi[i]-lo[i]+1 for i in range(3))
assert all(0<n<=32767 for n in (w,h,l)) and w*h*l<=5_000_000, "check bounds"
pal=['minecraft:air']+sorted(set(V.values())); pi={s:i for i,s in enumerate(pal)}
# Complete preflight before writing either output. Never truncate a model to fit.
script=None if args.schem_only else render(m,V)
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
(P/(name+'.schem')).write_bytes(gzip.compress(nbt,mtime=0))
if script is not None:
    (P/(name+'_Axiom.txt')).write_bytes(script.encode('utf-8'))
else:
    print('Schem only: no TXT requested.')
(P/'model.json').write_text(json.dumps({**m,'lo':lo,'hi':hi,'palette':pal,'blocks':[[*p,s] for p,s in sorted(V.items())]},ensure_ascii=False),encoding='utf-8')
print(f'{name}: {w} x {h} x {l}, {len(V)} non-air, {len(pal)-1} states')
print('Exported files; run verify_tree.py for offline verification.')
