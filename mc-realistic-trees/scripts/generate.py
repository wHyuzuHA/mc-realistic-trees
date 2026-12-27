"""Original, seed-driven architecture studies. Coordinates are rooted at ground + 1."""

import argparse, json, random, subprocess, sys, tempfile
from math import sin, cos, pi, floor, hypot
from pathlib import Path
from shutil import copyfile
from sections import curve,fit,shoulders,limb,edge
from policy import audit, state, stable_posts
from validate_config import check, dimensions
from palette import assign, foliage_tone, WARM

HERE = Path(__file__).resolve().parent
ARCHITECTURES = {"weeping", "tiered", "bonsai", "palm"}
AUTO = {
    "垂柳":"weeping","柳树":"weeping","weeping willow":"weeping",
    "水杉": "tiered",
    "metasequoia": "tiered",
    "dawn redwood": "tiered",
    "迎客松": "bonsai",
    "盆景松": "bonsai",
    "枣椰": "palm",
    "枣椰树": "palm",
    "海枣": "palm",
    "date palm": "palm",
}
COLORS = {
    "dark_oak_trapdoor":[78,50,31],
    "dark_oak_fence_gate":[78,53,34],"dark_oak_stairs":[81,55,36],
    "pointed_dripstone": [146, 106, 83],
    "composter": [128, 83, 44],
    "acacia_fence_gate": [186, 86, 43],
    "spruce_fence_gate": [112, 81, 47],
    "dark_oak_fence": [74, 50, 31],
    "weathered_cut_copper_slab": [77, 137, 110],
    "waxed_weathered_cut_copper_slab": [77, 137, 110],
    "acacia_trapdoor": [195, 95, 45],
    "orange_terracotta": [191, 97, 40],
    "acacia_planks": [173, 88, 48],
    "birch_leaves": [111, 143, 70],
    "jungle_leaves": [66, 116, 38],
    "spruce_leaves": [44, 89, 67],
    "moss_block": [94, 125, 50],
    "big_dripleaf": [116, 152, 46],
    "dark_oak_slab": [69, 47, 26],
    "spruce_slab": [112, 81, 47],
}


def rnd(x):
    return floor(x + 0.5)


def build(c, previous=None, *, diagonal=True):
    errors = check(c)
    if errors or c["status"] != "confirmed":
        raise ValueError(errors or "confirm first")
    mode = c.get("architecture", "auto")
    if mode == "auto":
        mode = AUTO.get(c["species"].strip().lower())
        if mode is None and c.get('shape')=='weeping':mode='weeping'
    if mode not in ARCHITECTURES:
        raise ValueError(
            "Use the species-specific Skill workflow for this architecture"
        )
    if (
        mode == "palm"
        and c["size_m"]["clear_trunk"] is not None
        and c.get("neck") is not None
    ):
        raise ValueError("choose either neck or clear_trunk")
    if c["material"] == "custom":
        raise ValueError("custom palette requires species-specific workflow")

    def val(k, default):
        return default if c.get(k) in (None, "auto") else c[k]

    seed = val("seed", 21001)
    rng = random.Random(seed)
    turn = ["south", "west", "north", "east"].index(val("view", "south"))
    W, H, D = dimensions(c)
    if None in (W,H,D):
        raise ValueError("Resolve current specimen height, width and depth from research; no historical example dimensions are used.")
    # Dimensions are world X/Y/Z. Local +u is right as seen from the south.
    if turn % 2:
        W, D = D, W
    if min(W, D) < 7 or H < 10:
        raise ValueError("need width/depth >=7, height >=10")
    off = val("bias", 0)
    reach = val("reach", 0.73)
    origin = rnd((W - 1) * (1 - reach if mode == "bonsai" else 0.5 - off * 0.24))
    left, right = -origin, W - 1 - origin
    back, front = -(D // 2), (D - 1) // 2

    def clip(x, y, z):
        return (
            max(left, min(right, rnd(x))),
            max(0, min(H - 1, rnd(y))),
            max(back, min(front, rnd(z))),
        )

    def world(p):
        x, y, z = p
        for _ in range(turn):
            x, z = -z, x
        return x, y, z

    def direction(dx, dz):
        x, _, z = world((dx, 0, dz))
        if abs(x) >= abs(z):
            return "east" if x >= 0 else "west"
        return "south" if z >= 0 else "north"

    void = val("voids", 0.48)
    taper = val("taper", 0.6 if c["trunk"] == "simple" else 0.75)
    partial = c["non_full_blocks"]
    autumn = foliage_tone(c) in WARM and c["material"] == "all_blocks"
    plates = (
        partial
        and val(
            "geometry",
            "plates" if mode == "tiered" and autumn else "foliage",
        )
        == "plates"
    )
    chance = (
        {"sparse": 0.48, "moderate": 0.71, "lush": 0.91}[c["density"]]
        + {"low": 0.08, "natural": 0, "high": -0.08}[c["fragmentation"]]
        + {"young": -0.08, "old": 0.04}.get(c.get("maturity"), 0)
    )
    base = c["size_m"]["clear_trunk"]
    base = (
        rnd(base * c["scale"])
        if base is not None
        else rnd(H * {"weeping": .24, "tiered": 0.16, "bonsai": 0.24, "palm": val("neck", 0.69)}[mode])
    )
    if base > H - 5 and c["size_m"]["clear_trunk"] is None and c.get("neck") is None:
        base = H - 5
    if base > H - 5:
        raise ValueError("leave at least five layers for crown")
    cells = {}
    reserve = set()
    branches = []
    joints = set()

    def put(p, s, role, order, b):
        if p in reserve or p in cells:
            return
        cells[p] = (s, role, order, b)

    def trunk(y, ratio):
        if partial and mode == "palm":
            if y >= base - 1:
                return state("composter")
            if c["frozen_states"]:
                return state(
                    "pointed_dripstone", thickness="middle" if y % 2 else "base"
                )
            return state("spruce_fence" if y % 2 else "dark_oak_fence")
        if partial and mode == "tiered" and ratio > 0.62 - 0.46 * taper:
            return state(
                "spruce_fence" if ratio > 0.92 - 0.23 * taper else "mud_brick_wall"
            )
        if partial and ratio > 1 - 0.57 * taper:
            return state(
                "spruce_fence" if ratio > 1 - 0.22 * taper else "mud_brick_wall"
            )
        return state(
            "dark_oak_wood"
            if mode == "bonsai" or (mode == "palm" and y % 3 == 0)
            else "spruce_wood"
        )

    def trace(points, level, parent=0):
        path=curve(points)
        if mode=='bonsai' and level:
            proposal=list(limb(points,level,partial,taper=taper))
        b = len(branches)
        branches.append(
            dict(
                id=b,
                parent=parent if b else None,
                order=level,
                controls=list(map(world, points)),
            )
        )
        for j, p in enumerate(path):
            x, y, z = p
            if not level:
                s = trunk(y, j / max(1, len(path) - 1))
                if mode == "bonsai" and (j < 0.68 * len(path) or not partial):
                    s = state(
                        "dark_oak_wood",
                        axis=(
                            "y"
                            if not j or y != path[j - 1][1]
                            else "x" if world(p)[0] != world(path[j - 1])[0] else "z"
                        ),
                    )
                if mode == "palm" and not partial and j == len(path) - 1:
                    s = state("dark_oak_wood")
            elif mode == "tiered" and (
                level == 2 or j > max(1, rnd((len(path) - 1) * 0.36))
            ):
                # The distal spray is a leaf surface, not a continuous wooden spoke.
                dx, dz = path[-1][0] - path[0][0], path[-1][2] - path[0][2]
                leaf(p, b, dx, dz)
                continue
            elif mode == "bonsai" and level == 2 and j >= max(1, len(path) // 2):
                leaf(p, b, x - path[0][0], z - path[0][2])
                continue
            elif mode=="bonsai":
                s=proposal[j][1]
                if "_wood[" in s:
                    dx,_,dz=world((x-path[max(0,j-1)][0],0,z-path[max(0,j-1)][2]))
                    s=state("dark_oak_wood",axis="x" if dx else "z" if dz else "y")
            elif not partial:
                dx, _, dz = world((x - path[j - 1][0], 0, z - path[j - 1][2]))
                s = state(
                    "dark_oak_wood" if mode == "bonsai" else "spruce_wood",
                    axis="x" if dx else "z" if dz else "y",
                )
            else:
                s = state(
                    "dark_oak_slab" if mode == "bonsai" else "spruce_slab",
                    type=(
                        "top" if j + 1 < len(path) and path[j + 1][1] > y else "bottom"
                    ),
                )
            # An earlier spray may cross the base of a later branch.
            # Give the actual support priority without overwriting other wood.
            if p in cells and cells[p][1] == "canopy":
                del cells[p]
            put(p, s, "skeleton", level, b)
            if j:
                joints.add(edge(path[j-1],p))
        return b, path

    sprays = []

    def leaf(p, b, dx, dz):
        if p in cells or p in reserve:
            return
        face = direction(dx, dz)
        if plates and not autumn:
            s = state("waxed_weathered_cut_copper_slab", type="top" if b % 2 else "bottom")
        elif plates and (b + 3 * p[0] + p[1] + 2 * p[2]) % 5 < 2:
            s = state("acacia_fence_gate", facing=face, open="true")
        elif plates:
            s = state(
                "acacia_trapdoor",
                facing=face,
                open="true",
                half="bottom" if (b + p[1]) % 3 else "top",
            )
        elif autumn and c["material"] == "all_blocks":
            s = state(rng.choice(["orange_terracotta", "acacia_planks"]))
        else:
            k = rng.choice(
                ["spruce_leaves", "spruce_leaves", "oak_leaves"]
                if mode != "palm"
                else ["azalea_leaves", "jungle_leaves", "oak_leaves"]
            )
            s = state(k, persistent="true")
        put(p, s, "canopy", 3, b)

    if mode=="weeping":
        from weeping import build_weeping
        cells,joints,branches,reserve=build_weeping(
            c,seed,(left,right,back,front,H),base,taper,chance,void,clip,world,direction)
    elif mode == "tiered":
        trace([(0, 0, 0), (0, H - 1, 0)], 0)
        count = val("tiers", max(3, round((H - base) / 3)))
        if count > H - base - 1:
            raise ValueError("too many tiers")
        for i in range(count):
            f = i / count
            y = base + rnd((H - 2 - base) * f)
            start = i * val("twist", 61) * pi / 180
            n = 4 if i == 0 else max(2, round(4.5 - 2.5 * f))
            for j in range(n):
                a = start + 2 * pi * (j + rng.uniform(-0.16, 0.16)) / n
                dx, dz = cos(a), sin(a)
                length = (1 - f) ** (0.55 + 0.42 * taper) * rng.uniform(0.84, 1.13)
                x = dx * (right if dx >= 0 else -left) * length
                z = dz * (front if dz >= 0 else -back) * length
                # Establish cardinal extent on staggered basal arms only.
                if i == 0 and j < 4:
                    x, z = [(right, 1), (-1, front), (left, -1), (1, back)][j]
                    dx, dz = x, z
                    a = j * pi / 2
                rise = val("lift", 1) * rng.uniform(0.4, 1.4)
                b, path = trace(
                    [
                        (0, y, 0),
                        clip(x * 0.58, y + rng.choice([0, 0, 1]), z * 0.58),
                        clip(x, y + rise, z),
                    ],
                    1,
                )
                for p in path[1:]:
                    sprays.append((p, b, dx, dz, 1))
                if len(path) > 4:
                    x0, y0, z0 = path[len(path) // 2]
                    side = rng.choice([-1, 1])
                    q, twig = trace(
                        [
                            (x0, y0, z0),
                            clip(
                                x0 + dx * 0.18 - side * sin(a) * 1.6,
                                y0 + 1,
                                z0 + dz * 0.18 + side * cos(a) * 1.6,
                            ),
                        ],
                        2,
                        b,
                    )
                    sprays.extend((p, q, dx, dz, 1) for p in twig[1:])
        for y in range(H - 4, H - 1):
            sprays.append(((0, y, 0), 0, 1, 0, 1))
    elif mode == "bonsai":
        bend = val("bend", 0.68)
        elbow = clip(left * bend * 0.6, base, back * 0.25)
        fork = clip(right * 0.18, base + (H - 1 - base) * 0.47, front * 0.25)
        top = clip(left * 0.2 + off * W * 0.24, H - 2, back * 0.27)
        trace([(0, 0, 0), elbow, fork, top], 0)
        count = val("pads", 5)
        for j in range(count):
            if j == 0:
                start, end = elbow, clip(right, base + 2, front * 0.18)
            elif j == 1:
                start, end = elbow, clip(left, base + 2, back * 0.55)
            elif j == 2:
                start, end = fork, top
            else:
                f = (j - 2) / (count - 2)
                start = fork
                end = clip(
                    right * (0.8 - f * 0.64) + off * 2,
                    base + (H - base) * (0.2 + 0.55 * f),
                    front * 0.77 if j % 2 else back * 0.77,
                )
            x, y, z = end
            mid = clip(
                (x + start[0]) * 0.5, (y + start[1]) * 0.5 - 1, (z + start[2]) * 0.45
            )
            if j == 0:
                mid = clip(right * 0.38, base + 1, back * 0.52)
                start = elbow
            controls = [start, mid, end]
            if j == 0:
                controls = [
                    start,
                    clip(right * 0.12, base + 2, 0),
                    mid,
                    clip(right * 0.7, base, front * 0.2),
                    end,
                ]
            b, path = trace(controls, 1)
            if j == 0:
                q, twig = trace([mid, clip(mid[0] + 2, base + 2, back * 0.8)], 2, b)
                sprays.extend((p, q, 1, -1, 1) for p in twig)
            radius = max(2, rnd(W * (0.12 if j else 0.17)))
            for k in range(5):
                a = k * 2 * pi / 5 + j
                target = clip(x + cos(a) * radius, y + (k % 2), z + sin(a) * D * 0.23)
                q, twig = trace([end, target], 2, b)
                sprays.extend((p, q, cos(a), sin(a), val("thickness", 2)) for p in twig)
    else:
        hub = (0, base, 0)
        trace([(0, 0, 0), hub], 0)
        if partial:
            for u, v in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                put(
                    (u, base, v),
                    state("spruce_fence_gate", open="true", facing=direction(u, v)),
                    "canopy",
                    2,
                    0,
                )
        count = val("fronds", 11)
        peak = val("peak", 0.48)
        # Assign distinct outer axes to the four horizontal bounds.
        outer=[j for j in range(count) if j%3!=2]
        anchors={}
        for side in range(4):
            pick=max(outer,key=lambda j:cos(j*2*pi/count-side*pi/2))
            anchors[pick]=side
            outer.remove(pick)
        for j in range(count):
            a = (j * 2 * pi / count) + rng.uniform(-0.09, 0.09)
            dx, dz = cos(a), sin(a)
            inner = j % 3 == 2
            radius = rng.uniform(0.55, 0.72) if inner else 1
            x = dx * (right if dx >= 0 else -left) * radius
            z = dz * (front if dz >= 0 else -back) * radius
            if not inner and abs(dz) > 0.84:
                z = front if dz > 0 else back
            high = (H - 1 - base) * (1 if inner else rng.uniform(0.4, 0.72))
            drop = val("drop", 0.68) * (H - 1 - base) * (0.26 if inner else 0.72)
            controls = [hub]
            for step in range(1, 10):
                t = step / 9
                h = (
                    high * (1 - (1 - t / peak) ** 2)
                    if t <= peak
                    else high - drop * ((t - peak) / (1 - peak)) ** 2
                )
                tip=clip(x*t+off*t,base+h,z*t)
                if step==9 and j in anchors:
                    side=anchors[j]
                    tip=(right if side==0 else left if side==2 else tip[0],
                         tip[1],front if side==1 else back if side==3 else tip[2])
                controls.append(tip)
            # Sample one voxel per Chebyshev step. Never fill all three
            # cartesian intermediates of an oblique leaf with solid wood.
            b = len(branches)
            branches.append(
                dict(id=b, parent=0, order=1, controls=list(map(world, controls)))
            )
            path = [hub]
            for end in controls[1:]:
                prev = path[-1]
                n = max(abs(v - u) for u, v in zip(prev, end))
                for step in range(1, n + 1):
                    path.append(
                        tuple(rnd(u + (v - u) * step / n) for u, v in zip(prev, end))
                    )
            for k, p in enumerate(path[1:], 1):
                if partial and k == 1 and p[1] == base:
                    put(
                        p,
                        state(
                            "spruce_fence_gate", open="true", facing=direction(dx, dz)
                        ),
                        "canopy",
                        2,
                        b,
                    )
                else:
                    leaf(p, b, dx, dz)
                if k==len(path)-1 and not inner and len(path)>3:
                    # Thicken just one inner leaflet next to the drooping tip.
                    u,v=((0,1) if abs(dx)>abs(dz) else (1,0))
                    sign=1 if j%2 else -1
                    x0,y0,z0=path[-2]
                    fringe=clip(x0+sign*u,y0,z0+sign*v)
                    if hypot(fringe[0],fringe[2])>1 and chance>.3:
                        leaf(fringe,b,dx,dz)
                if k % 2 == 0 and k < len(path) - 1:
                    sprays.append((p, b, dx, dz, 1))

    # Explicit masks exclude foliage, after centreline placement and before sampling.
    def gap(p):
        x, y, z = p
        if not void:
            return False
        if mode == "tiered":
            f = (y - base) * count / (H - 2 - base)
            return hypot(x, z) > 1.5 and 0.14 < f % 1 < 0.14 + 0.58 * void
        if mode == "bonsai":
            return (
                right * 0.2 < x < right * 0.69
                and abs(y - base - (H - base) * 0.34) < 0.5 + void * 1.5
            )
        from math import atan2

        return (
            hypot(x, z) > 2
            and abs(((atan2(z, x) * count / (2 * pi)) % 1) - 0.5) < void * 0.34
        )

    if mode == "bonsai":
        # Cap the distal wood, retaining the open underside of the main arm.
        for (x, y, z), (_, role, order, b) in list(cells.items()):
            if (
                role == "skeleton"
                and order
                and (order == 2 or x >= right * 0.7 or x <= left * 0.65)
            ):
                target = clip(x, y + 1, z)
                if not gap(target):
                    leaf(target, b, x, z)
    for p, b, dx, dz, layers in sprays:
        x, y, z = p
        sides = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if mode == "palm":
            sides = sides[2:] if abs(dx) > abs(dz) else sides[:2]
        for u, v in sides + [(0, 0)]:
            for dy in range(layers):
                h = dy + int((u, v) == (0, 0))
                target = clip(x + u, y + h, z + v)
                if target in cells:
                    continue
                if gap(target):
                    reserve.add(target)
                    continue
                if h and (target[0], target[1] - 1, target[2]) not in cells:
                    continue
                prob = chance * {"tiered": 1.19, "bonsai": 1.08, "palm": 0.38}[mode]
                if rng.random() < prob:
                    leaf(target, b, dx, dz)
    # Decorative stream is independent: toggling it cannot perturb structure.
    if mode!="weeping" and partial and c["decorations"]:
        for (x, y, z), (_, role, _, b) in list(cells.items()):
            p = (x, y + 1, z)
            if (
                role != "canopy"
                or y >= H - 1
                or p in cells
                or gap(p)
                or rng.random() > (0.14 if mode == "tiered" else 0.22)
            ):
                continue
            if c["frozen_states"]:
                s = {
                    "palm": state(
                        "big_dripleaf", tilt="partial", facing=direction(x, z)
                    ),
                    "bonsai": state("fern"),
                    "tiered": (
                        state("orange_candle", candles="3") if autumn else state("fern")
                    ),
                }[mode]
            else:
                s = (
                    state("acacia_trapdoor", open="true", facing=direction(x, z))
                    if plates and autumn
                    else state("oak_leaves", persistent="true")
                )
            put(p, s, "detail", 4, b)
    if mode!="palm":
        wood={p for p,v in cells.items() if v[1]=="skeleton"}
        for pos in shoulders(c,W,D,frame=wood,bounds=(left,right,back,front),
                             blocked=set(cells)|reserve,joints=joints):
            if clip(*pos)!=pos:continue
            block=state("dark_oak_wood" if mode=="bonsai" else "spruce_wood")
            if partial and pos[1]>0:
                block=state("dark_oak_stairs" if mode=="bonsai" else "spruce_stairs",
                            facing=direction(-pos[0],-pos[2]))
            put(pos,block,"skeleton",0,0)
    result = {world(p): v for p, v in cells.items()}
    links=sorted(edge(world(a),world(b)) for a,b in joints)
    frame=fit({p:v[0] for p,v in result.items() if v[1]=="skeleton"},partial,links)
    for p,s in frame.items():
        result[p]=(s,*result[p][1:])
    locked = c.get("locks", [])
    version=2
    trim_accents=set()
    if diagonal and mode!="palm":
        from diagonal import simplify
        protected={p for b in branches for p in b["controls"]}
        # Iterate in local insertion order, not world lexicographic order.
        rank={world(p):i for i,p in enumerate(cells)}
        result,links,_=simplify(result,links,partial=partial,decorations=c["decorations"],
                                protected=protected,order_key=rank.__getitem__)
        trim_accents={p for p in frame if p in result and result[p][1]=="detail"}
        version=3
    if mode=="weeping" and partial:
        from sections import taper_members
        taper_members(result,links,frozen=c["frozen_states"])
    frame={p:v[0] for p,v in result.items() if v[1]=="skeleton"}
    if not c["frozen_states"]:
        stable_posts(frame,{p:v[0] for p,v in result.items()},links)
    for p,s in frame.items():
        result[p]=(s,*result[p][1:])
    if trim_accents:
        from sections import accent_pair
        final_links=set(links)
        for p in trim_accents:
            if not accent_pair(p,result[p][0],frame,final_links):
                del result[p]
    palette_colors, palette_info = assign(result,c,mode,trim_accents)
    if locked:
        if not previous or previous.get("architecture") != mode:
            raise ValueError("locks require matching V2.1 model")
        audit(previous)
        old = {tuple(r[:3]): r[3] for r in previous["blocks"]}
        kept = {
            tuple(r[:3]): (old[tuple(r[:3])], *r[3:])
            for r in previous["roles"]
            if r[3] in locked
        }
        result = {p: v for p, v in result.items() if v[1] not in locked}
        if "skeleton" in locked:
            for p in result.keys() & kept.keys() & trim_accents:
                del result[p]
        if result.keys() & kept.keys():
            raise ValueError("locked module collision")
        if json.loads(json.dumps(previous["branches"])) != json.loads(
            json.dumps(branches)
        ):
            raise ValueError("locked branch graph changed")
        result.update(kept)
        for old_state, *_ in kept.values():
            old_name=old_state.removeprefix("minecraft:").split("[")[0]
            if old_name in previous.get("colors",{}): palette_colors[old_name]=previous["colors"][old_name]
        if "skeleton" in locked:
            # Preserve the old graph with its wood. Never infer new edges on a lock.
            links=previous.get("joints")
            version=previous.get("sections",1)
            if version==3 and mode!="palm":
                from policy import reachable_with_joints
                orphaned=result.keys()-reachable_with_joints(result,links)
                if any(result[p][1] in locked for p in orphaned):
                    raise ValueError("locked module loses its attachment")
                # Density changes can expose isolated canopy that previously
                # touched a removed corner. Only discard unlocked foliage.
                for p in orphaned:
                    del result[p]
    if "green_mix_counts" in palette_info:
        from collections import Counter
        palette_info["green_mix_counts"]=dict(sorted(Counter(
            v[0].removeprefix("minecraft:").split("[")[0] for v in result.values() if v[1]=="canopy").items()))
    m = dict(
        format="tree-2.1",sections=version if links is not None else 1,
        config=c,
        scale=c["scale"],
        seed=seed,
        architecture=mode,
        colors=dict(COLORS,**palette_colors),
        palette_selection=palette_info,
        branches=branches,
        reserved=sorted(map(world, reserve)),
        wood=sorted(p for p, v in result.items() if v[1] == "skeleton"),
        blocks=[[*p, v[0]] for p, v in sorted(result.items())],
        roles=[[*p, *v[1:]] for p, v in sorted(result.items())],
    )
    if links is not None:m["joints"]=links
    if version==3:
        # Carry accepted accents through a detail lock as well.
        candidates=set(trim_accents)
        if previous and "detail" in locked:
            candidates={tuple(p) for p in previous.get("joint_accents",[])}
        m["joint_accents"]=sorted(p for p in candidates if p in result and result[p][1]=="detail")
    if mode=="weeping":
        m["colors"]=dict(m["colors"],bamboo=[116,149,56],big_dripleaf_stem=[78,112,39],
                         moss_carpet=[99,134,52])
    m["risks"] = audit(m)
    m["actual_size"] = [max(v) - min(v) + 1 for v in zip(*result)]
    m["target_size"] = [D, H, W] if turn % 2 else [W, H, D]
    return m


def run(c, out, previous=None):
    m = build(c, previous)
    if out.exists() and any(out.iterdir()):
        raise ValueError("choose an empty output directory")
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        model = d / "model.json"
        model.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")

        def tool(name, *args):
            subprocess.run([sys.executable, str(HERE / name), *args], check=True)

        tool("export_tree.py", model, d, "--name", m["architecture"])
        tool("verify_tree.py", d)
        if "preview" in c["outputs"]:
            tool("preview_tree.py", model, d / "preview.png")
        out.mkdir(parents=True, exist_ok=True)
        for f in d.iterdir():
            if f.suffix == ".txt" and "axiom_txt" not in c["outputs"]:
                continue
            if f.suffix == ".schem" and "schem" not in c["outputs"]:
                continue
            copyfile(f, out / f.name)
        print(
            "actual/target",
            m["actual_size"],
            m["target_size"],
            "seed",
            m["seed"],
            "freeze risks",
            m["risks"],
            "reserved",
            len(m["reserved"]),
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("config", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--previous", type=Path)
    a = ap.parse_args()
    load = lambda f: json.loads(f.read_text(encoding="utf-8"))
    run(load(a.config), a.output, load(a.previous) if a.previous else None)
