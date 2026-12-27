"""Bounded Script Brush source. Two decoder functions and a capped list of data calls."""
from collections import defaultdict
import json
import re

CHUNK_BYTES = 4096
MAX_CHUNKS = 96               # palette + placement calls combined
MAX_BLOCKS = 32768
MAX_STATES = 512
MAX_STATE_BYTES = 512
MAX_SOURCE_BYTES = 400 * 1024
MARKER = '-- MC-TREE RLE1'
STATE = re.compile(r'minecraft:([a-z0-9_]+)(?:\[([a-z0-9_]+=[a-z0-9_]+(?:,[a-z0-9_]+=[a-z0-9_]+)*)\])?')

# No concatenation of chunk literals (compilers may fold it). No per-state
# expressions. Each record is wholly inside a single ASCII string constant.
DECODER = """local states={}
local n=0
local function palette(s)
  for item in string.gmatch(s,"[^;]+") do
    local name=string.match(item,"^[%w_]+")
    if not coral and (name=="horn_coral" or name=="horn_coral_fan") then
      name="yellow_stained_glass_pane"
      item="east=true,north=true,south=true,waterlogged=false,west=true"
    end
    local b=blocks[name]
    for prop in string.gmatch(item,"[%w_]+=[%w_]+") do
      b=withBlockProperty(b,prop)
    end
    n=n+1
    states[n]=b
  end
end
local function emit(s)
  for idx,at,count in string.gmatch(s,"(%d+),(%d+),(%d+);") do
    local b=states[tonumber(idx)]
    local pos=tonumber(at)
    local row=math.floor(pos/width)
    local level=math.floor(row/depth)
    local xx=x+minX+pos-row*width
    local yy=y+1+minY+level
    local zz=z+minZ+row-level*depth
    for k=0,tonumber(count)-1 do
      if overwrite or getBlock(xx+k,yy,zz)==blocks.air then
        setBlock(xx+k,yy,zz,b)
      end
    end
  end
end"""

def require(ok, reason):
    if not ok:
        raise ValueError("Axiom TXT 未导出（编译安全检查）：" + reason +
                         "。请用空目录和 --schem-only 保留完整 Schem。")

def chunks(records):
    buf = ''
    for record in records:
        require(record.isascii() and len(record)<=CHUNK_BYTES, '数据记录过长')
        if len(buf)+len(record)>CHUNK_BYTES:
            yield buf
            buf = ''
        buf += record
    if buf:
        yield buf

def palette_records(states):
    for s in states:
        require(len(s)<=MAX_STATE_BYTES, f'单状态超过 {MAX_STATE_BYTES} 字节')
        match=STATE.fullmatch(s)
        require(match is not None, '状态含非法字符')
        name,props=match.groups()
        yield name+(','+props if props else '')+';'

def runs(cells,wood,ids,lo,width,depth):
    # Same total order as the original exporter. Row boundaries are explicit.
    groups=defaultdict(list)
    for (x,y,z),s in cells.items():
        groups[((x,y,z) not in wood,ids[s],y,z)].append(x)
    for (_,idx,y,z),xs in sorted(groups.items()):
        xs.sort()
        start=xs[0]
        row=((y-lo[1])*depth+(z-lo[2]))*width
        for i,x in enumerate(xs):
            if i+1<len(xs) and xs[i+1]==x+1:
                continue
            yield f'{idx},{row+start-lo[0]},{x-start+1};'
            if i+1<len(xs):
                start=xs[i+1]

def render(model,cells):
    require(0<len(cells)<=MAX_BLOCKS, f'非空气格须为 1–{MAX_BLOCKS}')
    wood={tuple(p) for p in model.get('wood',[])}
    require(wood<=cells.keys(), '缺少枝架格')
    states=sorted(set(cells.values()))
    require(len(states)<=MAX_STATES, f'状态超过 {MAX_STATES} 种')
    ids={s:i for i,s in enumerate(states,1)}
    lo=tuple(map(min,zip(*cells)))
    hi=tuple(map(max,zip(*cells)))
    width,height,depth=(b-a+1 for a,b in zip(lo,hi))
    require(all(type(v) is int for p in cells for v in p) and (0,0,0) in cells
            and lo[1]>=0 and max(width,height,depth)<=32767
            and width*height*depth<=5_000_000, '原点或尺寸超限')
    header=['$once$',MARKER,'-- Java 1.21.11 / Axiom，点击树干基部正下方地面。',
            '-- 默认只写入空气。特殊状态可能需要 No Updates / Force Place。',
            'local overwrite=$boolean(允许覆盖已有方块,false)$']
    if model.get('format')=='tree-2.1':
        header.extend(['-- 冻结风险  '+json.dumps(model['risks'],sort_keys=True),'local coral=true'])
    else:
        header.append('local coral=$boolean(冻结黄色珊瑚,true)$')
    header.extend([f'local minX,minY,minZ={lo[0]},{lo[1]},{lo[2]}',
                   f'local width,depth={width},{depth}', DECODER])
    payload=[]
    for func,records in [('palette',palette_records(states)),('emit',runs(cells,wood,ids,lo,width,depth))]:
        for part in chunks(records):
            require(len(payload)<MAX_CHUNKS, f'调色板与行程合计超过 {MAX_CHUNKS} 段')
            payload.append(f'{func}("{part}")')
    script='\n'.join(header+payload)+'\n'
    require(len(script.encode('utf-8'))<=MAX_SOURCE_BYTES,'脚本总长超限')
    return script

def check_source(source,model,cells):
    """Reject stale, expanded or truncated scripts even without a Lua runtime."""
    require(source==render(model,cells), 'TXT 与受限模板或模型不一致')
    calls=re.findall(r'^(palette|emit)\("([a-z0-9_,;=]+)"\)$',source,re.M)
    require(2<=len(calls)<=MAX_CHUNKS and all(len(s)<=CHUNK_BYTES for _,s in calls),
            '分段数量或字符串常量超限')
    return len(calls),max(len(s) for _,s in calls)
