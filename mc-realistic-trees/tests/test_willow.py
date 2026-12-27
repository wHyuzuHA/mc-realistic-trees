"""Synthetic regressions for mixed contacts and independent hanging sprays."""
import itertools
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from diagonal_examples import fixture
from generate import build
from policy import state,audit,PARTIAL
from sections import D,UP,neg,plus,area,diagonal_span,seat_panel,joint_ok,fit

S=state('dark_oak_slab',type='bottom')
T=state('dark_oak_slab',type='top')
P=state('dark_oak_trapdoor',half='bottom')
W=state('spruce_wood')
O=(0,0,0)
CONFIG=json.loads((ROOT/'examples/weeping.json').read_text(encoding='utf8'))

class WillowTests(unittest.TestCase):
    def test_panel_section_and_flip(self):
        for name,d in D.items():
            self.assertEqual((area(P,S,d),area(P,T,d)),(48,0))
            opened=state('dark_oak_trapdoor',open='true',facing=name)
            for slab in (S,T):
                self.assertEqual(area(opened,slab,d),0)
                self.assertEqual(area(opened,slab,neg(d)),128)
                for v in D.values():
                    if v not in (d,neg(d)):self.assertEqual(area(opened,slab,v),24)
            self.assertEqual(fit({O:P,d:T},joints=[(O,d)]),{O:P.replace('bottom','top'),d:T})
            for up,slab,h in [(UP,S,'top'),(neg(UP),T,'bottom')]:
                panel=seat_panel(P,[(d,W),(up,slab)])
                self.assertIn('half='+h,panel)
                self.assertEqual(area(panel,slab,up),256)
                self.assertIsNone(seat_panel(P,[(d,W),(up,slab)],[(v,W) for v in D.values() if v!=d]))

    def test_real_edge_and_air(self):
        for d in D.values():
            for up,slab,wrong in [(UP,S,T),(neg(UP),T,S)]:
                a=plus(d,up)
                self.assertIsNone(seat_panel(P,[(a,wrong)]))
                panel=seat_panel(P,[(a,slab)])
                self.assertEqual(diagonal_span(panel,slab,a),16)
                self.assertTrue(joint_ok(slab,panel,neg(a),True))
                self.assertFalse(joint_ok(panel,slab,a,False))
        for x,z in itertools.product((-1,1),repeat=2):
            d=x,0,z
            self.assertEqual(diagonal_span(P,S,d),3)
            self.assertFalse(joint_ok(P,S,d,True))
            self.assertIn('open=true',seat_panel(P,[(d,S)]))
            for y in (-1,1):
                self.assertIsNone(seat_panel(P,[((x,y,z),W)]))

    def test_one_sided_trim_fails_at_export(self):
        m=fixture()[1]
        self.assertTrue(m['joint_accents'])
        self.assertEqual(audit(m),{})
        with self.assertRaisesRegex(ValueError,'unregistered'):
            audit(dict(m,joint_accents=[]))
        row=next(r for r in m['blocks'] if tuple(r[:3])==(-3,7,0))
        self.assertIn('half=top',row[3])
        row[3]=row[3].replace('half=top','half=bottom')
        with self.assertRaisesRegex(ValueError,'both intended ends'):audit(m)

    def test_weeping_modes(self):
        for f,p,d in itertools.product([True,False],repeat=3):
            c=dict(CONFIG,frozen_states=f,non_full_blocks=p,decorations=d)
            m=build(c)
            self.assertEqual(m['config'],c)
            self.assertEqual(m['actual_size'],[23,22,20])
            self.assertEqual(audit(m),m['risks'])
            names={r[3].split(':')[1].split('[')[0] for r in m['blocks']}
            if not p:self.assertFalse(PARTIAL&names)
            if not d:self.assertFalse(m['joint_accents'] or any(r[3]=='detail' for r in m['roles']))
            if not (f and p):self.assertFalse(m['risks'])
            else:self.assertTrue({'bamboo','big_dripleaf_stem','big_dripleaf'}<=names)
            if not f:
                self.assertFalse(names&{'bamboo','big_dripleaf_stem','big_dripleaf','moss_carpet'})
        with self.assertRaises(ValueError):
            audit(dict(build(CONFIG),config=dict(CONFIG,frozen_states=False)))

    def test_spray_budget_and_lock(self):
        def count(m):return sum(r[3]=='canopy' for r in m['roles'])
        m=build(CONFIG)
        self.assertEqual(m,build(CONFIG))
        self.assertTrue(m['reserved'])
        for key,a,b in [('drop',.1,.9),('density','sparse','lush')]:
            lo,hi=[build(dict(CONFIG,**{key:v})) for v in (a,b)]
            self.assertEqual(lo['branches'],hi['branches'])
            self.assertLess(count(lo),count(hi))
        same=build(dict(CONFIG,locks=['skeleton']),m)
        self.assertEqual(same['wood'],m['wood'])
        self.assertEqual(same['joints'],m['joints'])
        self.assertEqual(same['blocks'],m['blocks'])

    def test_auto_and_rotation(self):
        for face in D:
            m=build(dict(CONFIG,architecture='auto',species='垂柳',view=face,drop=None))
            self.assertEqual(m['architecture'],'weeping')
            self.assertEqual(m['actual_size'],m['target_size'])
            self.assertEqual(m['seed'],212071)
            self.assertEqual(audit(m),m['risks'])

if __name__=='__main__':unittest.main()
