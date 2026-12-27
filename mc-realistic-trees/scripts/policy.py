"""Strict palette for the three V2.1 procedural paths, independent of legacy models."""

from pathlib import Path
import json
from validate_config import check

STATES = json.loads(Path(__file__).with_name("states-4671.json").read_text())
RISK = {
    "pointed_dripstone": "thickness/support",
    "orange_candle": "support/update",
    "fern": "support/update",
    "big_dripleaf": "tilt/support",
}
PARTIAL = set(RISK) | {
    "composter",
    "acacia_fence_gate",
    "spruce_fence_gate",
    "dark_oak_fence",
    "weathered_cut_copper_slab",
    "waxed_weathered_cut_copper_slab",
    "spruce_fence",
    "mud_brick_wall",
    "acacia_trapdoor",
    "spruce_slab",
    "dark_oak_slab",
}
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
        or not connected(wood)
        or not connected(cells, m["architecture"] == "palm")
    ):
        raise ValueError("disconnected model or frame")
    if any(tuple(p) in cells for p in m["reserved"]):
        raise ValueError("occupied negative space")
    risks = {}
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
            if not c["frozen_states"] or role != (
                "skeleton" if name == "pointed_dripstone" else "detail"
            ):
                raise ValueError("freeze-dependent state prohibited")
            risks[name] = risks.get(name, 0) + 1
        if name.endswith("_leaves") and props["persistent"] != "true":
            raise ValueError("decaying leaves")
        if (
            props.get("waterlogged", "false") != "false"
            or props.get("powered", "false") != "false"
        ):
            raise ValueError("fluid/power unsupported")
        if name in ("spruce_fence", "dark_oak_fence", "mud_brick_wall") and s != state(
            name
        ):
            raise ValueError("forced connection unsupported")
        if name in ("spruce_fence", "dark_oak_fence", "mud_brick_wall") and any(
            tuple(a + b for a, b in zip(p, v)) in cells for v in DIR.values()
        ):
            if not c["frozen_states"]:
                raise ValueError("connection-sensitive junction")
            risks["junction"] = risks.get("junction", 0) + 1
        if name.endswith("_slab") and props["type"] == "double":
            raise ValueError("unexpected slab")
    if m.get("risks", risks) != risks:
        raise ValueError("risk list mismatch")
    return risks
