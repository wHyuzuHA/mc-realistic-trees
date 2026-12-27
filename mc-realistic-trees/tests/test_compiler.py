"""Offline exporter budgets. No Java installation required for unittest discovery."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
S=ROOT/'scripts'
sys.path.insert(0,str(S))
import axiom_txt as txt
from generate import build

def sparse(count):
    # All cells isolated. More than 127 canonical states exercises multibyte NBT IDs.
    states=[]
    for block in ('mud_brick','nether_brick','andesite','brick','stone_brick','cobblestone','mossy_cobblestone'):
        for e,n,s,w in itertools.product(('none','low','tall'),repeat=4):
            states.append(f'minecraft:{block}_wall[east={e},north={n},south={s},up=true,waterlogged=false,west={w}]')
    rows=[[2*(i%160-80),2*(i//9600),2*((i//160)%60-30),states[i%512]] for i in range(count)]
    return {'blocks':rows,'wood':[p[:3] for p in rows[::7]]}

def stripes():
    rows=[[x,0,z,'minecraft:spruce_wood[axis=x]'] for z in (-1,0) for x in range(-8192,8192)]
    return {'blocks':rows,'wood':[p[:3] for p in rows]}

def cells(m):
    return {tuple(r[:3]):r[3] for r in m['blocks']}

def export(m,folder):
    source=folder.parent/(folder.name+'.json')
    source.write_text(json.dumps(m),encoding='utf-8')
    subprocess.run([sys.executable,S/'export_tree.py',source,folder],check=True)
    subprocess.run([sys.executable,S/'verify_tree.py',folder,'--require-lua'],check=True)
    return next(folder.glob('*Axiom.txt')).read_text(encoding='utf-8')

class CompilerTest(unittest.TestCase):
    def test_fault_and_stable_sizes(self):
        cfg=json.loads((ROOT/'examples/weeping.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            for freeze,total,run_count in [(True,1220,1170),(False,668,615)]:
                # Historical original crash fixture: preserve exact pre-palette model.
                fixture='weeping.json' if freeze else 'weeping_stable.json'
                model=json.loads((ROOT/'tests/fixtures/compiler-fix'/fixture).read_text(encoding='utf-8'))
                self.assertEqual(len(model['blocks']),total)
                src=export(model,Path(tmp)/str(freeze))
                self.assertEqual(sum(line.count(';') for line in src.splitlines() if line.startswith('emit("')),run_count)
                self.assertEqual(src.count('$once$'),1)
                self.assertEqual(src.count('setBlock('),1)
                self.assertEqual(src.count('local function '),2)
                self.assertLessEqual(src.count('\nemit("'),4)
                self.assertEqual(src,txt.render(model,dict(reversed(list(cells(model).items())))))
                self.assertNotIn('b[1]=',src)
                with self.assertRaises(ValueError):
                    txt.check_source(src+'put(0,0,0,1)\n',model,cells(model))

    def test_large_sparse_multistate(self):
        m=sparse(SPARSE_COUNT)
        with tempfile.TemporaryDirectory() as tmp:
            src=export(m,Path(tmp)/'sparse')
            n,length=txt.check_source(src,m,cells(m))
            self.assertGreater(src.count('\npalette("'),1)
            self.assertGreater(src.count('\nemit("'),70)
            self.assertEqual(n,96)
            self.assertLessEqual(length,4096)
            self.assertEqual(src,txt.render(m,dict(reversed(list(cells(m).items())))))

    def test_long_runs_and_signed_offsets(self):
        m=stripes()
        with tempfile.TemporaryDirectory() as tmp:
            src=export(m,Path(tmp)/'stripes')
            self.assertIn('emit("1,0,16384;1,16384,16384;")',src)

    def test_limits_and_lossless_schematic(self):
        too_many=sparse(32768)
        with self.assertRaisesRegex(ValueError,'96 段'):
            txt.render(too_many,cells(too_many))
        with self.assertRaisesRegex(ValueError,'32768'):
            txt.render({},dict.fromkeys(((i,0,0) for i in range(32769)),'minecraft:stone'))
        with self.assertRaisesRegex(ValueError,'512 种'):
            txt.render({},{(i,0,0):f'minecraft:block_{i}' for i in range(513)})
        with self.assertRaisesRegex(ValueError,'512 字节'):
            txt.render({},{(0,0,0):'minecraft:'+'a'*512})
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'source.json'
            p.write_text(json.dumps(too_many))
            dst=Path(tmp)/'safe'
            cmd=[sys.executable,S/'export_tree.py',p,dst]
            result=subprocess.run(cmd,capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('--schem-only',result.stderr)
            self.assertFalse(list(dst.iterdir()))
            subprocess.run([*cmd,'--schem-only'],check=True)
            self.assertFalse(list(dst.glob('*.txt')))
            subprocess.run([sys.executable,S/'verify_tree.py',dst,'--schem-only'],check=True)
            self.assertEqual(cells(json.loads((dst/'model.json').read_text())),cells(too_many))

    def test_coral_alternate_and_protection(self):
        m={'blocks':[[0,0,0,'minecraft:spruce_wood[axis=y]'],
                     [-3,4,1,'minecraft:horn_coral[waterlogged=false]'],
                     [1,2,-7,'minecraft:horn_coral_fan[waterlogged=false]'],
                     [2,2,-7,'minecraft:horn_coral_fan[waterlogged=false]']],
           'wood':[[0,0,0]]}
        with tempfile.TemporaryDirectory() as tmp:
            src=export(m,Path(tmp)/'coral')
            self.assertIn('$boolean(冻结黄色珊瑚,true)$',src)
            self.assertIn('$boolean(允许覆盖已有方块,false)$',src)
            self.assertIn('getBlock(',src)

SPARSE_COUNT=28500
if __name__=='__main__':
    unittest.main()
