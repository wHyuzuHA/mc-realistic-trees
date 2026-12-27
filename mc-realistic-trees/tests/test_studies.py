"""Run with Python 3.10+, Pillow, jsonschema, Node and liblua5.4."""

import copy, json, subprocess, sys, tempfile, unittest
from pathlib import Path
import jsonschema

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "scripts"
sys.path.insert(0, str(S))
from generate import build, run
from policy import PARTIAL, RISK, audit, connected, connected_with_joints
from sections import gaps, joint_graph
from validate_config import SCHEMA, check


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def tool(name, *args):
    subprocess.run([sys.executable, S / name, *args], check=True)


def cells(m):
    return {tuple(row[:3]): row[3] for row in m["blocks"]}


def extents(pts):
    return tuple(max(v) - min(v) + 1 for v in zip(*pts))


def configs():
    for p in sorted((ROOT / "assets/studies").glob("*/config.json")):
        yield p.parent, load(p)


class Tests(unittest.TestCase):
    def test_legacy(self):
        c = load(ROOT / "configurator/example-draft.json")
        c["status"] = "confirmed"
        self.assertEqual(check(c), [])
        jsonschema.validate(c, SCHEMA)
        with tempfile.TemporaryDirectory() as tmp:
            for p in (ROOT / "assets/examples").glob("*/model.json"):
                tool("verify_tree.py", p.parent, "--require-lua")
                q = Path(tmp) / p.parent.name
                tool("export_tree.py", p, q)
                tool("verify_tree.py", q, "--require-lua")
                self.assertEqual(cells(load(p)), cells(load(q / "model.json")))

    def test_dual_export(self):
        self.assertEqual(len(list(configs())), 3)
        for folder, c in configs():
            jsonschema.validate(c, SCHEMA)
            tool("verify_tree.py", folder / "run", "--require-lua")
            for flag in (False, True):
                with tempfile.TemporaryDirectory() as tmp:
                    q = Path(tmp)
                    cfg = dict(c, frozen_states=flag)
                    run(cfg, q)
                    tool("verify_tree.py", q, "--require-lua")
                    m = load(q / "model.json")
                    self.assertEqual(bool(audit(m)), flag)
                    self.assertEqual(cells(m), cells(build(cfg)))
                    self.assertEqual(len(list(q.glob("*.txt"))), 1)
                    if flag:
                        # assets/studies is the frozen 2.1.1 baseline; verify candidate
                        # determinism against a second build, not historical bytes.
                        again=q/'repeat'
                        run(cfg,again)
                        for f in q.iterdir():
                            if f.suffix in (".json",".txt",".schem"):
                                self.assertEqual(f.read_bytes(),(again/f.name).read_bytes())
                    else:
                        self.assertFalse(
                            any(s[10:].split("[")[0] in RISK for s in cells(m).values())
                        )

    def test_shape(self):
        for _, c in configs():
            m = build(c)
            pts = cells(m)
            if m.get("sections")==3:
                frame={tuple(p):pts[tuple(p)] for p in m["wood"]}
                self.assertTrue(connected_with_joints(pts,m["joints"]))
                joint_graph(frame,m["joints"],rooted=True,diagonal=True)
                self.assertFalse(gaps(frame,m["joints"],diagonal=True))
            else:
                self.assertTrue(connected(pts, m["architecture"] == "palm"))
                self.assertTrue(connected(map(tuple, m["wood"])))
            self.assertTrue(m["reserved"])
            self.assertFalse(set(m["reserved"]) & pts.keys())
            self.assertFalse(build(dict(c, voids=0))["reserved"])
            self.assertNotEqual(pts, cells(build(dict(c, voids=0))))
            self.assertEqual(min(y for x, y, z in pts), 0)
            self.assertIn((0, 0, 0), pts)
            a = m["architecture"]
            self.assertEqual(
                extents(pts),
                {"tiered": (11, 27, 10), "bonsai": (25, 13, 11), "palm": (15, 27, 13)}[
                    a
                ],
            )
            arms = [b["controls"] for b in m["branches"] if b["order"] == 1]
            if a == "tiered":
                self.assertTrue(all((0, y, 0) in pts for y in range(27)))
                self.assertGreaterEqual(len({b[0][1] for b in arms}), 6)
                self.assertGreater(
                    max(abs(x) for x, y, z in pts if y < 12),
                    max(abs(x) for x, y, z in pts if y > 21),
                )
                self.assertTrue(any("trapdoor" in s for s in pts.values()))
                self.assertEqual(m["seed"], 606227)
            if a == "bonsai":
                self.assertGreater(
                    max(x for x, y, z in pts), 2 * abs(min(x for x, y, z in pts))
                )
                self.assertGreaterEqual(len({b[-1][1] for b in arms}), 3)
                self.assertGreaterEqual(
                    len({z for x, y, z in m["branches"][0]["controls"]}), 3
                )
            if a == "palm":
                self.assertEqual(len(arms), 11)
                self.assertGreaterEqual(
                    len({(x > 0, z > 0) for *_, (x, y, z) in arms}), 4
                )
                self.assertGreater(
                    sum(max(y for x, y, z in b) > b[-1][1] for b in arms), 6
                )
                self.assertTrue(all(x == z == 0 for x, y, z in pts if y < 15))
            west = build(
                dict(
                    c,
                    view="west",
                    size_m=dict(
                        c["size_m"],
                        width=c["size_m"]["depth"],
                        depth=c["size_m"]["width"],
                    ),
                )
            )
            self.assertEqual({(-z, y, x) for x, y, z in pts}, set(cells(west)))

    def test_switches(self):
        for _, c in configs():
            m = build(c)
            self.assertRaises(ValueError, build, dict(c, status="draft"))
            self.assertRaises(ValueError, build, dict(c, locks=["skeleton"]))
            self.assertRaises(
                ValueError, build, dict(c, locks=["detail"], frozen_states=False), m
            )
            locked = build(dict(c, locks=["skeleton"], density="sparse"), m)
            for p in m["wood"]:
                self.assertEqual(cells(locked)[p], cells(m)[p])
            self.assertTrue(build(dict(c, constraints="旧默认禁止冻结"))["risks"])
            for flag in (True, False):
                for partial in (True, False):
                    for decor in (True, False):
                        n = build(
                            dict(
                                c,
                                non_full_blocks=partial,
                                decorations=decor,
                                frozen_states=flag,
                            )
                        )
                        if not partial:
                            self.assertFalse(
                                any(
                                    s[10:].split("[")[0] in PARTIAL
                                    for s in cells(n).values()
                                )
                            )
                        if not decor:
                            self.assertFalse(any(r[3] == "detail" for r in n["roles"]))
                        if not flag:
                            self.assertEqual(audit(n), {})
            bad = copy.deepcopy(m)
            bad["config"]["frozen_states"] = False
            self.assertRaises(ValueError, audit, bad)
            bad = copy.deepcopy(m)
            bad["blocks"][0][3] = "minecraft:spruce_wood[axis=invalid]"
            self.assertRaises(ValueError, audit, bad)
            for seed in range(10):
                build(dict(c, seed=seed))
        self.assertEqual(build(dict(c, architecture="weeping"))["architecture"], "weeping")
        for k in ["fan", "natural", "spreading", "custom"]:
            self.assertRaises(ValueError, build, dict(c, architecture=k))

    def test_visual_roles_and_fallback(self):
        # Thresholds cover these three fixtures only. They detect a return to
        # solid radial spokes, exposed pad ends or wall-sized palm trunks.
        for folder,c in configs():
            name=folder.name
            on=build(c)
            off=build(dict(c,frozen_states=False))
            self.assertEqual(on["roles"],off["roles"])
            self.assertEqual(on["branches"],off["branches"])
            self.assertEqual(on["actual_size"],off["actual_size"])
            self.assertEqual(off["actual_size"],on["target_size"])
            self.assertEqual(audit(off),{})
            for m in (on,off):
                grid=cells(m)
                roles={tuple(row[:3]):row[3] for row in m["roles"]}
                ids={p:s[10:].split("[")[0] for p,s in grid.items()}
                active=m["config"]["frozen_states"]
                self.assertTrue(all(roles[p]=="canopy" or roles[p]=="detail"
                                    for p,k in ids.items() if k.endswith("_leaves")))
                if name=="tiered":
                    plates=[p for p,k in ids.items() if k.endswith(("_fence_gate","_trapdoor")) and roles[p]!="skeleton" and p not in set(map(tuple,m.get("joint_accents",[])))]
                    self.assertGreater(len(plates),4*len(m["wood"]))
                    self.assertTrue(all("open=true" in grid[p] and roles[p]!="skeleton" for p in plates))
                    self.assertLess(sum(k=="spruce_slab" for k in ids.values()),80)
                    self.assertTrue(any(k.endswith("_fence_gate") for k in ids.values()))
                elif name=="bonsai":
                    self.assertGreater(list(roles.values()).count("canopy"),2*len(m["wood"]))
                    self.assertTrue(any(x>=12 and order==1 and role=="skeleton"
                                        for x,y,z,role,order,b in m["roles"]))
                    self.assertGreater(sum(x>=12 and k.endswith("_leaves")
                                           for (x,y,z),k in ids.items()),15)
                else:
                    self.assertNotIn("mud_brick_wall",ids.values())
                    self.assertTrue(all(x==z==0 for x,y,z in m["wood"]))
                    for y in range(18):
                        s=grid[0,y,0]
                        if active:
                            self.assertTrue(s.startswith("minecraft:pointed_dripstone["))
                            self.assertIn("thickness="+("middle" if y%2 else "base"),s)
                            self.assertIn("vertical_direction=up",s)
                        else:
                            self.assertTrue(ids[0,y,0].endswith("_fence"))
                            self.assertEqual(ids[0,y,0],m["palette_selection"]["bark_shapes"]["fence"])
                    self.assertTrue(all(ids[0,y,0]=="composter" for y in (18,19)))
                    self.assertEqual(list(ids.values()).count("spruce_fence_gate"),4)
                    self.assertLess(sum(k.endswith("_leaves") for k in ids.values()),150)
            replacement_grid=cells(off)
            # Check actual replacement IDs independently of the risk catalog.
            for p,s in cells(on).items():
                old=s[10:].split("[")[0]
                alt=replacement_grid[p]
                if old in ("big_dripleaf","fern"):
                    self.assertTrue(alt.startswith("minecraft:oak_leaves[") and "persistent=true" in alt)
                if old=="orange_candle":
                    self.assertTrue("_trapdoor[" in alt and "open=true" in alt)
            if name=="palm":
                clean=build(dict(c,decorations=False))
                self.assertIn("pointed_dripstone",clean["risks"])
                self.assertNotIn("big_dripleaf",clean["risks"])
                self.assertRaises(ValueError,build,dict(c,frozen_states=False,locks=["skeleton"]),on)
                self.assertNotIn("pointed_dripstone",build(dict(c,non_full_blocks=False))["risks"])

    def test_crown_projection(self):
        # Meanings of these cut heights are documented in architecture.md.
        for folder,c in configs():
            y,limit={"tiered":(4,15),"bonsai":(3,27),"palm":(19,3)}[folder.name]
            with tempfile.TemporaryDirectory() as tmp:
                for flag in (True,False):
                    source=Path(tmp)/"model.json"
                    source.write_text(json.dumps(build(dict(c,frozen_states=flag))))
                    result=subprocess.check_output([sys.executable,S/"preview_tree.py",source,
                          Path(tmp)/"view.png","--crown-y",str(y)],text=True)
                    values=[float(row.split()[-1]) for row in result.splitlines()
                            if row.startswith("visible structural pixels")]
                    self.assertEqual(len(values),2)
                    self.assertLess(max(values),limit)

    def test_ui(self):
        subprocess.run(["node", ROOT / "tests/test_config.js"], check=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "index.html"
            tool("make_configurator.py", "--output", path)
            self.assertEqual(
                path.read_bytes(), (ROOT / "configurator/index.html").read_bytes()
            )
            c = load(ROOT / "configurator/example-draft.json")
            c["region"] = "</script><script>bad()</script>"
            f = path.with_suffix(".json")
            f.write_text(json.dumps(c))
            tool("make_configurator.py", "--draft", f, "--output", path)
            self.assertNotIn(c["region"], path.read_text())


if __name__ == "__main__":
    unittest.main()
