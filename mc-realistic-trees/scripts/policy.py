"""Strict palette for the procedural paths, independent of legacy models."""

from pathlib import Path
import json
from validate_config import check

STATES = json.loads(Path(__file__).with_name("states-4671.json").read_text())
RISK = {
    "bamboo": "growth/support", "big_dripleaf_stem": "support", "moss_carpet": "support",
    "pointed_dripstone": "thickness/support",
    "orange_candle": "support/update",
    "fern": "support/update",
    "big_dripleaf": "tilt/support",
}
PARTIAL = set(RISK) | {
    "spruce_stairs","dark_oak_stairs","dark_oak_fence_gate",
    "composter",
    "acacia_fence_gate",
    "spruce_fence_gate",
    "dark_oak_fence",
    "weathered_cut_copper_slab",
    "waxed_weathered_cut_copper_slab",
    "spruce_fence",
    "mud_brick_wall","nether_brick_wall",
    "acacia_trapdoor","spruce_trapdoor","dark_oak_trapdoor",
    "spruce_slab",
    "dark_oak_slab",
}
PARTIAL.update(n for n in STATES if n.endswith(("_slab","_stairs","_wall","_fence","_fence_gate","_trapdoor")))
DIR = {"east": (1, 0, 0), "south": (0, 0, 1), "west": (-1, 0, 0), "north": (0, 0, -1)}


def state(name, **values):
    allowed, defaults = STATES[name]
    props = {**defaults, **values}
    if set(props) != set(allowed) or any(v not in allowed[k] for k, v in props.items()):
        raise ValueError((name, props))
    tail = ",".join(f"{k}={v}" for k, v in sorted(props.items()))
    return "minecraft:" + name + ("[" + tail + "]" if tail else "")


def connected(points, diagonal=False):
    rest = set(points)
    rest.remove((0, 0, 0))
    q = [(0, 0, 0)]
    while q:
        x, y, z = q.pop()
        neighbours = (
            (x + 1, y, z),
            (x - 1, y, z),
            (x, y + 1, z),
            (x, y - 1, z),
            (x, y, z + 1),
            (x, y, z - 1),
        )
        if diagonal:
            neighbours = (
                (x + i, y + j, z + k)
                for i in (-1, 0, 1)
                for j in (-1, 0, 1)
                for k in (-1, 0, 1)
            )
        for p in neighbours:
            if p in rest:
                rest.remove(p)
                q.append(p)
    return not rest


def reachable_with_joints(points,joints):
    """Face graph plus only declared structural diagonal edges.

    Geometry of declared edges is independently checked by audit.
    """
    rest=set(points)
    if (0,0,0) not in rest:return set()
    rest.remove((0,0,0))
    ext={}
    for a,b in joints:
        a,b=tuple(a),tuple(b)
        ext.setdefault(a,set()).add(b)
        ext.setdefault(b,set()).add(a)
    todo=[(0,0,0)]
    for p in todo:
        x,y,z=p
        for q in (*ext.get(p,()),(x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1)):
            if q in rest:
                rest.remove(q);todo.append(q)
    return set(todo)


def connected_with_joints(points,joints):
    pts=set(points)
    return reachable_with_joints(pts,joints)==pts


def clear_side(n):
    # Local approximation for default posts in the supported palette.
    return (n is None or ("_leaves[" in n and "persistent=true" in n)
            or ("_slab[" in n and ("type=bottom" in n or "type=top" in n)))


def post_clear(p,cells):
    return all(clear_side(cells.get(tuple(a+b for a,b in zip(p,d))))
               for d in DIR.values())


def plain_post(p,cells):
    """Check the actual side of straight stairs adjacent to an unarmed post."""
    from sections import plus,mask,neg
    for d in DIR.values():
        s=cells.get(plus(p,d))
        if clear_side(s):continue
        if '_stairs[' in s and 'shape=straight' in s and mask(s,neg(d)).bit_count()<256:
            continue
        return False
    return True


def stable_posts(frame,cells,joints):
    """Never depend on a forced side mask when freezing is off."""
    from sections import plus,edge,area,seat_panel,AXES
    links={edge(a,b,True) for a,b in joints}
    for p,s in frame.items():
        if not ("_wall[" in s or "_fence[" in s) or plain_post(p,cells):
            continue
        block=state("dark_oak_wood" if "dark_oak" in s else "spruce_wood")
        for d in DIR.values():
            q=plus(p,d)
            if clear_side(frame.get(q)) or edge(p,q) in links:
                continue
            if area(block,frame[q],d) or "_wall[" in frame[q] or "_fence[" in frame[q]:
                # Prefer a single offset upright over a post that would grow
                # a side arm. Both structural seats must still touch.
                contacts=[(v,frame[plus(p,v)]) for v in AXES if edge(p,plus(p,v)) in links]
                other=[(v,frame[plus(p,v)]) for v in AXES if plus(p,v) in frame
                       and edge(p,plus(p,v)) not in links]
                name="dark_oak_trapdoor" if "dark_oak" in s else "spruce_trapdoor"
                plate=seat_panel(state(name,open='true'),contacts,other)
                if plate is None:raise ValueError("post replacement would fuse separate limbs")
                block=plate
                break
        frame[p]=block


def audit(m):
    c = m["config"]
    import re

    if (
        check(c)
        or c["status"] != "confirmed"
        or not re.search(r"(?<![.0-9])1\.21\.11(?![.0-9])", c["version"])
    ):
        raise ValueError("confirmed 1.21.11 config required")
    cells = {tuple(row[:3]): row[3] for row in m["blocks"]}
    tags = {tuple(row[:3]): row[3:] for row in m["roles"]}
    wood = {tuple(p) for p in m["wood"]}
    branches = m["branches"]
    for i, branch in enumerate(branches):
        if branch["id"] != i or (i and not 0 <= branch["parent"] < i):
            raise ValueError("invalid branch parent")
    if (
        len(cells) != len(m["blocks"])
        or len(tags) != len(m["roles"])
        or cells.keys() != tags.keys()
    ):
        raise ValueError("duplicate or missing roles")
    if (
        wood != {p for p, t in tags.items() if t[0] == "skeleton"}
        or (m.get("sections")!=3 and not connected(wood))
        or (not connected_with_joints(cells,m.get("joints") or []) if m.get("sections")==3 and m["architecture"]!="palm" else not connected(cells, m["architecture"] == "palm"))
    ):
        raise ValueError("disconnected model or frame")
    if any(tuple(p) in cells for p in m["reserved"]):
        raise ValueError("occupied negative space")
    risks = {}
    paths={frozenset(map(tuple,pair)) for pair in (m.get("joints") or [])}
    for p, s in cells.items():
        role, order, branch = tags[p]
        if not 0 <= branch < len(branches):
            raise ValueError("missing branch")
        if role not in ("skeleton", "canopy", "detail") or (
            role == "detail" and not c["decorations"]
        ):
            raise ValueError("role prohibited")
        name, _, tail = s.removeprefix("minecraft:").partition("[")
        props = dict(item.split("=") for item in tail[:-1].split(",")) if tail else {}
        if name not in STATES or state(name, **props) != s:
            raise ValueError("unsupported state " + s)
        if name in PARTIAL and not c["non_full_blocks"]:
            raise ValueError("non-full block disabled")
        if name.endswith("_fence_gate") and props["in_wall"] != "false":
            raise ValueError("forced gate connection")
        if name in RISK:
            required="skeleton" if name=="pointed_dripstone" else "detail"
            if name in ("bamboo","big_dripleaf_stem") or (name=="big_dripleaf" and m["architecture"]=="weeping"):
                required="canopy"
            if not c["frozen_states"] or role!=required:
                raise ValueError("freeze-dependent state prohibited")
            risks[name] = risks.get(name, 0) + 1
        if name.endswith("_leaves") and props["persistent"] != "true":
            raise ValueError("decaying leaves")
        if (
            props.get("waterlogged", "false") != "false"
            or props.get("powered", "false") != "false"
        ):
            raise ValueError("fluid/power unsupported")
        if name.endswith(("_fence","_wall")) and s != state(
            name
        ):
            from sections import plus
            if (not c['frozen_states'] or role!='skeleton' or m.get('architecture')!='weeping'
                    or props.get('up','true')!='true'):
                raise ValueError("forced connection unsupported")
            for side,d in DIR.items():
                if props[side] in ('true','low','tall') and frozenset((p,plus(p,d))) not in paths:
                    raise ValueError("artificial side arm outside intended path")
            risks['shaped_post']=risks.get('shaped_post',0)+1
        if name.endswith(("_fence","_wall")) and (
            not plain_post(p,cells) if m.get("sections") in (2,3) else
            any(tuple(a + b for a, b in zip(p, v)) in cells for v in DIR.values())
        ):
            if not c["frozen_states"]:
                raise ValueError("connection-sensitive junction")
            risks["junction"] = risks.get("junction", 0) + 1
        if name.endswith("_slab") and props["type"] == "double":
            raise ValueError("unexpected slab")
    if m.get("risks", risks) != risks:
        raise ValueError("risk list mismatch")
    if "joints" in m and m.get("sections") not in (2,3):raise ValueError("joint version mismatch")
    if m.get("sections") in (1,2,3):
        from sections import gaps,joint_graph
        frame={p:cells[p] for p in wood}
        links=None
        if m["sections"] in (2,3):
            links=m.get("joints")
            if not isinstance(links,list):raise ValueError("missing intended joints")
            joint_graph(frame,links,rooted=True,diagonal=m["sections"]==3)
        faults=gaps(frame,links,diagonal=m["sections"]==3)
        if faults:raise ValueError(f"insufficient contact (face area / 256 or edge span / 16): {faults[:3]}")
        if m["sections"]==3:
            from sections import edge,accent_pair
            intended={edge(a,b,True) for a,b in links}
            accents=[tuple(p) for p in m.get("joint_accents",[])]
            if m.get('palette_selection'):
                # Coherent bark panels may belong to any supported material.
                # Nonstructural leaf-proxy trapdoors remain separate.
                bark_names={m['palette_selection'].get('bark_shapes',{}).get('trapdoor')}
                plates={p for p,s in cells.items() if tags[p][0]=='detail'
                        and s.removeprefix('minecraft:').split('[')[0] in bark_names
                        and accent_pair(p,s,frame,intended)}
            else:
                plates={p for p,s in cells.items() if tags[p][0]=='detail'
                        and ('dark_oak_trapdoor[' in s or 'spruce_trapdoor[' in s)}
            if plates-set(accents):raise ValueError("unregistered bark panel")
            if len(set(accents))!=len(accents):raise ValueError("duplicate joint accent")
            for p in accents:
                if p not in cells or tags[p][0]!="detail" or not c["decorations"]:
                    raise ValueError("joint accent must be optional detail")
                if "_trapdoor[" not in cells[p] or not accent_pair(p,cells[p],frame,intended):
                    raise ValueError("joint accent must touch both intended ends")
    return risks
