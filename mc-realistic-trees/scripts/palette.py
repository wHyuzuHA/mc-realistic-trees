"""Color-first material assignment after geometry. No example files are read."""
from pathlib import Path
from functools import lru_cache
from math import sqrt
import json
import hashlib

CATALOG=json.loads(Path(__file__).with_name('palette-colors-1.21.11.json').read_text())['roles']
BARE={n:tuple(d['rgb']) for pool in CATALOG.values() for n,d in pool.items()}
BARK={'deep_brown':(65,46,29),'warm_brown':(114,78,45),
      'gray_brown':(113,103,91),'pale_brown':(181,165,129)}
FOLIAGE={'green':(78,119,48),'fresh_green':(118,144,58),'deep_green':(44,80,55),
         'amber':(173,101,48),'gold':(193,151,63),'rust':(126,62,43)}
WARM={'amber','gold','rust'}

def bare(s):return s.removeprefix('minecraft:').split('[')[0]
def shape(s):
    n=bare(s)
    if n.endswith('_fence_gate'):return 'gate'
    for k in ('wood','slab','stairs','fence','wall','trapdoor'):
        if n.endswith('_'+k):return k
    return None

@lru_cache(None)
def lab(rgb):
    c=[v/255 for v in rgb]
    r,g,b=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c]
    xyz=[(r*.4124564+g*.3575761+b*.1804375)/.95047,
         r*.2126729+g*.7151522+b*.0721750,
         (r*.0193339+g*.1191920+b*.9503041)/1.08883]
    x,y,z=[v**(1/3) if v>216/24389 else (841/108)*v+4/29 for v in xyz]
    return (116*y-16,500*(x-y),200*(y-z))

@lru_cache(None)
def delta(a,b):
    return sqrt(sum((x-y)**2 for x,y in zip(lab(tuple(a)),lab(tuple(b)))))

def nearest(role,target,*,categories=None):
    target=tuple(target)
    pool=CATALOG[role]
    options=[n for n,d in pool.items() if categories is None or d['category'] in categories]
    if not options:raise ValueError('no compatible palette candidates')
    return min(options,key=lambda n:(delta(BARE[n],target),n))

def replace(s,n):
    from policy import state
    _,_,tail=s.partition('[')
    values=dict(x.split('=') for x in tail[:-1].split(',')) if tail else {}
    return state(n,**values)

def foliage_tone(c):
    explicit=c.get('foliage_tone','auto')
    if explicit!='auto':return explicit
    # Season alone does not encode one historical species/material palette.
    return {'autumn':'amber','spring':'fresh_green'}.get(c.get('season'),'green')

def bark_tone(c,mode):
    explicit=c.get('bark_tone','auto')
    if explicit!='auto':return explicit
    # A neutral fall-back, not a species-to-block lookup. Agent may choose
    # a more appropriate confirmed target using the current specimen.
    # Palm retains its unique measured fixed shapes (dripstone/composter).
    return 'warm_brown' if mode=='palm' or c.get('maturity')=='young' else 'deep_brown'

def mix_green(result,c,target):
    """Explicit green mixed-material crown: stable proxies on foliage edges.
    Coordinate-local selection never changes the branch graph or RNG stream.
    No sample asset, fixed tree species, or optional decoration is consulted.
    """
    from policy import state
    leafpool=sorted((n for n in CATALOG['green'] if n.endswith('_leaves')),
                    key=lambda n:(delta(BARE[n],target),n))
    compatible=[n for n in leafpool if delta(BARE[n],target)<=delta(BARE[leafpool[0]],target)+13][:3]
    # The green proxy shortlist is derived from actual greenish colors, not a wood species.
    pools={r:sorted((n for n in CATALOG[r] if n.startswith('waxed_') and BARE[n][1]>BARE[n][0]),
                    key=lambda n:(delta(BARE[n],target),n)) for r in ('trapdoor','slab')}
    # Frozen/partial/material policy: no non-full proxies under restrictive settings.
    use_partial=c['non_full_blocks'] and c['material']=='all_blocks'
    dirs=((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
    names={}
    for p,(s,role,order,b) in list(result.items()):
        if role!='canopy' or not bare(s).endswith('_leaves'):
            continue
        # Stable small-scale variation, stronger at the edge; don't expand nominal bounds.
        h=hashlib.blake2b(f"{c.get('seed')}:{p}:{b}".encode(),digest_size=8).digest()
        exposed=sum(tuple(x+d for x,d in zip(p,v)) not in result for v in dirs)
        probability=(.44 if exposed>=2 else .24 if exposed==1 else .10)
        t=h[0]/256
        # Keep the original leaf-like clearance next to branch walls/fences.
        # Replacing leaves there with solid thin shapes can trigger new arms.
        near_post=any(bare(result.get(tuple(x+d for x,d in zip(p,v)),('',))[0]).endswith(('_wall','_fence'))
                      for v in dirs if v[1]==0)
        if use_partial and not near_post and t<probability:
            # Avoid all plates in a row and vary orientation. Waxed copper
            # stays the selected color; no power or water state is forced.
            if h[1]%5==0:
                n=pools['slab'][0]
                s=state(n,type='top' if h[2]%2 else 'bottom')
            else:
                n=pools['trapdoor'][0]
                s=state(n,facing=('north','east','south','west')[h[2]%4],
                        half='top' if h[3]%2 else 'bottom',
                        open='false' if h[4]%3==0 else 'true')
        else:
            n=compatible[0 if h[1]%10<6 else min(len(compatible)-1,1+h[2]%2)]
            s=state(n,persistent='true')
        result[p]=(s,role,order,b)
        names[n]=names.get(n,0)+1
    return {'green_mix_counts':names,'green_mix_partial':use_partial}

def assign(result,c,mode,trim_accents):
    """Replace like shape/state with like, after joint solve and before locks.
    Choose wood closest to current bark target, then the other cross-sections
    against its *actual visible bark* rather than its wood-family name.
    """
    bkey=bark_tone(c,mode)
    btarget=BARK[bkey]
    stem=nearest('wood',btarget)
    anchor=BARE[stem]
    # The specialized palm neck and frozen tapered dripstone cannot be
    # recolored without changing shape; match conventional pieces to them.
    if mode=='palm' and c['non_full_blocks'] and c.get('bark_tone','auto')=='auto':
        anchor=BARE['pointed_dripstone'] if c['frozen_states'] else BARE['composter']
    bark={r:nearest(r,anchor) for r in ('wood','slab','stairs','wall','fence','trapdoor','gate')}
    # A wall commonly sits at a transition from trunk to a half block or fence.
    # Compare the actual neighboring section colors too, not simply the log.
    # This general ranking can favor nether brick over gray masonry for a dark
    # brown branch, while pale/warm bark is free to pick other wall materials.
    bark['wall']=min(CATALOG['wall'],key=lambda n:(
        delta(BARE[n],anchor)+.6*delta(BARE[n],BARE[bark['slab']])+
        .3*delta(BARE[n],BARE[bark['fence']]),n))
    # Vegetation-priority constrains canopy. Structural color matching still
    # permits non-wood supports, as documented in the configuration.
    fkey=foliage_tone(c)
    ftarget=FOLIAGE[fkey]
    iswarm=fkey in WARM and c['material']=='all_blocks'
    fcats={'wood','metal','mineral'} if c['material']=='all_blocks' else {'wood'}
    selection={}
    for r in ('trapdoor','gate','slab','full_canopy'):
        selection[r]=nearest(r,ftarget,categories=fcats)
    colors={}
    from sections import boxes
    for p,(s,role,order,b) in list(result.items()):
        key=shape(s)
        replacement=None
        if role=='skeleton' or p in trim_accents or (mode=='palm' and role=='canopy' and order==2 and key=='gate'):
            if key in bark:
                replacement=replace(s,bark[key])
                # Same shape and properties are mandatory, not just same size.
                if boxes(replacement)!=boxes(s):raise ValueError('palette changed structural section')
        elif role in ('canopy','detail'):
            if key in ('trapdoor','gate','slab') and (iswarm or c.get('geometry')=='plates'):
                # Radius/axis of the leaf proxy does not change.
                replacement=replace(s,selection[key])
                if boxes(replacement)!=boxes(s):raise ValueError('palette changed leaf proxy section')
            elif bare(s) in CATALOG['full_canopy'] and iswarm:
                replacement=replace(s,selection['full_canopy'])
            elif c.get('foliage_tone','auto') in ('green','fresh_green','deep_green') and bare(s).endswith('_leaves'):
                replacement=replace(s,min((n for n in CATALOG['green'] if n.endswith('_leaves')),key=lambda n:(delta(BARE[n],ftarget),n)))
        if replacement:
            result[p]=(replacement,role,order,b)
            colors[bare(replacement)]=list(BARE[bare(replacement)])
    # The explicit mode is optional and only for a green target: no historic
    # materials become defaults. Warm multi-shape design remains a custom task.
    mixed={}
    if c.get('geometry')=='mixed' and fkey not in WARM:
        mixed=mix_green(result,c,ftarget)
    elif c.get('geometry')=='mixed':
        raise ValueError('mixed green geometry requires a green foliage target; use custom for warm mixed foliage')
    # Accurate side texture averages for the actual material set.
    for s,*_ in result.values():
        if bare(s) in BARE:colors[bare(s)]=list(BARE[bare(s)])
    return colors,{'bark_target':bkey,'bark_rgb':list(btarget),'bark_anchor_rgb':list(anchor),
                   'bark_shapes':bark,'foliage_target':fkey,'foliage_rgb':list(ftarget),
                   'foliage_shapes':selection,**mixed,'source':'vanilla texture color estimates; no reference asset loaded',
                   'limitations':['unique palm neck/dripstone shapes retained when chosen',
                                  'vegetation-priority warm targets may not be representable by untinted persistent leaves']}
