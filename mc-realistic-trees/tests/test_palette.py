"""The palette chooses color and section; examples never act as defaults."""
import json, pathlib, shutil, subprocess, sys, tempfile, unittest, itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate import build
from palette import BARE, BARK, FOLIAGE, nearest, delta, bare, shape
from sections import boxes
from policy import PARTIAL, audit

def cfg(name='tiered'):
    f=ROOT/'examples/weeping.json' if name=='weeping' else ROOT/'assets/studies'/name/'config.json'
    return json.loads(f.read_text(encoding='utf-8'))
def grid(m):return {tuple(r[:3]):r[3] for r in m['blocks']}
def canopy(m):
    g=grid(m)
    return {bare(g[tuple(r[:3])]) for r in m['roles'] if r[3]=='canopy'}

class PaletteTests(unittest.TestCase):
    def test_cross_material_color_and_section(self):
        root=BARE['spruce_wood']
        for role,old in [('slab','spruce_slab'),('wall','mud_brick_wall'),('fence','spruce_fence')]:
            best=nearest(role,root)
            self.assertLess(delta(root,BARE[best]),delta(root,BARE[old]))
        self.assertEqual(nearest('slab',root),'dark_oak_slab')
        self.assertNotEqual(nearest('wall',root),'mud_brick_wall')
        c=cfg('bonsai')
        before=build(dict(c,bark_tone='deep_brown'));after=build(dict(c,bark_tone='pale_brown'))
        self.assertEqual(before['roles'],after['roles'])
        self.assertEqual(before['joints'],after['joints'])
        self.assertEqual(before['branches'],after['branches'])
        for p in map(tuple,before['wood']):self.assertEqual(boxes(grid(before)[p]),boxes(grid(after)[p]))
        self.assertNotEqual(grid(before),grid(after))
    def test_warm_options_and_explicit_override(self):
        c=cfg()
        models={tone:build(dict(c,foliage_tone=tone,geometry='plates')) for tone in ('amber','gold','rust')}
        a,g,r=map(models.get,('amber','gold','rust'))
        for m in models.values():
            self.assertEqual(a['roles'],m['roles']);self.assertEqual(a['joints'],m['joints']);self.assertEqual(a['branches'],m['branches'])
            self.assertEqual(m['config']['foliage_tone'],m['palette_selection']['foliage_target'])
        self.assertTrue(any(n.startswith('acacia_') for n in canopy(a)))
        self.assertFalse(any(n.startswith('acacia_') for n in canopy(g)|canopy(r)))
        self.assertNotEqual(canopy(g),canopy(r))
        x=build(dict(c,season='autumn',foliage_tone='green',geometry='foliage'))
        self.assertTrue(all(n.endswith('_leaves') for n in canopy(x)))
        x=build(dict(c,season='auto',geometry='auto'))
        self.assertEqual(x['palette_selection']['foliage_target'],'green')
        self.assertTrue(all(n.endswith('_leaves') for n in canopy(x)))
    def test_example_independence_and_custom(self):
        c=dict(cfg(),goal='new user-defined target',reference_files=['private-reference.png'])
        a=build(c)
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp)
            shutil.copytree(ROOT/'scripts',t/'scripts',ignore=shutil.ignore_patterns('__pycache__'))
            (t/'configurator').mkdir();shutil.copyfile(ROOT/'configurator/config.schema.json',t/'configurator/config.schema.json')
            code='import sys,json;sys.path.insert(0,"scripts");from generate import build;print(json.dumps(build(json.load(sys.stdin))))'
            b=json.loads(subprocess.check_output([sys.executable,'-c',code],cwd=t,input=json.dumps(c).encode()))
            self.assertEqual(json.loads(json.dumps(a)),b)
        self.assertEqual(grid(a),grid(build(dict(c,reference_files=[]))))
        self.assertRaisesRegex(ValueError,'custom palette',build,dict(c,material='custom'))
        self.assertRaisesRegex(ValueError,'no historical example dimensions',build,dict(c,size_m=dict(c['size_m'],height=None)))
    def test_palette_switches_and_locks(self):
        for name in ('tiered','bonsai','palm','weeping'):
            c=cfg(name)
            for tone,f,p,d in itertools.product(('deep_brown','gray_brown','pale_brown'),(True,False),(True,False),(True,False)):
                n=build(dict(c,bark_tone=tone,frozen_states=f,non_full_blocks=p,decorations=d))
                self.assertEqual(audit(n),n['risks'])
                if not f:self.assertFalse(n['risks'])
                if not p:self.assertFalse(PARTIAL&{bare(r[3]) for r in n['blocks']})
                if not d:self.assertFalse(any(r[3]=='detail' for r in n['roles']))
            a=build(c)
            b=build(dict(c,bark_tone='pale_brown',locks=['skeleton']),a)
            self.assertEqual({p:grid(a)[p] for p in map(tuple,a['wood'])},{p:grid(b)[p] for p in map(tuple,b['wood'])})

    def test_explicit_green_mix(self):
        c=dict(cfg(),geometry='mixed',foliage_tone='green',season='summer')
        a=build(dict(c,geometry='foliage'))
        m=build(c)
        self.assertEqual(a['wood'],m['wood'])
        self.assertEqual(a['branches'],m['branches'])
        self.assertEqual(a['reserved'],m['reserved'])
        self.assertEqual(a['joints'],m['joints'])
        self.assertEqual(a['roles'],m['roles'])
        self.assertEqual(a['risks'],m['risks'])
        self.assertEqual(m,build(c))
        names=canopy(m)
        self.assertGreaterEqual(len(names),4)
        self.assertTrue(any(n.endswith('_trapdoor') for n in names))
        self.assertTrue(any(n.endswith('_slab') for n in names))
        for f,p,d,v in itertools.product((True,False),(True,False),(True,False),('all_blocks','vegetation_priority')):
            n=build(dict(c,frozen_states=f,non_full_blocks=p,decorations=d,material=v))
            self.assertEqual(audit(n),n['risks'])
            if not f:self.assertFalse(n['risks'])
            if not p or v!='all_blocks':self.assertTrue(all(s.endswith('_leaves') for s in canopy(n)))
            if not d:self.assertFalse(any(r[3]=='detail' for r in n['roles']))
        # Other supported shapes can use the explicit option, but no default is changed.
        for kind in ('bonsai','palm','weeping'):
            n=build(dict(cfg(kind),geometry='mixed',foliage_tone='green'))
            self.assertEqual(audit(n),n['risks'])
            self.assertTrue(any(x.endswith('_trapdoor') for x in canopy(n)),kind)
        self.assertRaisesRegex(ValueError,'green foliage target',build,dict(c,foliage_tone='gold'))

if __name__=='__main__':unittest.main()
