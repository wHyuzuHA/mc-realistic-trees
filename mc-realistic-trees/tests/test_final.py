"""Minimal regressions for branch intent, pendant sections and root budgets."""
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate import build
from policy import audit, post_clear, stable_posts, state
from section_examples import sample
from sections import D, area, edge, fit, gaps, joint_graph, limb, shoulders

O=(0,0,0)
B=state('spruce_slab')
T=state('spruce_slab',type='top')
F=state('spruce_wood')


class Intent(unittest.TestCase):
    def test_parallel_twigs(self):
        # Two twigs from one fork. Their tips pass at different half heights.
        a,b,c=(1,0,0),(0,0,1),(1,0,1)
        fr={O:F,a:B,b:F,c:T}
        joints={edge(O,a),edge(O,b),edge(b,c)}
        joint_graph(fr,joints,rooted=True)
        self.assertEqual(gaps(fr),[(a,c,0)])
        self.assertEqual(fit(fr,joints=joints),fr)
        self.assertFalse(gaps(fr,joints))
        # An actual graft at this same spot needs just a half flip.
        joints.add(edge(a,c))
        repaired=fit(fr,joints=joints)
        self.assertFalse(gaps(repaired,joints))
        self.assertEqual(repaired.keys(),fr.keys())
        self.assertEqual(sum(fr[p]!=s for p,s in repaired.items()),1)
        self.assertIn(repaired[a],(B,T))
        self.assertIn(repaired[c],(B,T))

    def test_rooted_export(self):
        m,_=sample(True)
        # A visually adjacent neighbour must never stand in for a missing parent.
        tip=next(p for p,S in joint_graph(m['wood'],m['joints']).items()
                 if p!=O and len(S)==1)
        with self.assertRaisesRegex(ValueError,'reach every branch'):
            audit(dict(m,joints=[pair for pair in m['joints'] if tip not in pair]))
        with self.assertRaisesRegex(ValueError,'missing intended joints'):
            audit(dict(m,joints=None))
        with self.assertRaisesRegex(ValueError,'face neighbours'):
            audit(dict(m,joints=m['joints']+[(O,(1,1,0))]))

    def test_pendant_profile(self):
        # A long terminal passes beside a half slab without requiring a side arm.
        for dx,_,dz in D.values():
            joints=set()
            path=[(dx,6,dz),(0,6,0),(0,1,0)]
            raw=dict(limb(path,2,stem='spruce',joints=joints))
            raw[dx,3,dz]=B
            solved=fit(raw,joints=joints)
            stable_posts(solved,dict(solved),joints)
            self.assertEqual(raw.keys(),solved.keys())
            self.assertFalse(gaps(solved,joints))
            self.assertIn('_wall[',solved[0,5,0])
            for y in range(1,5):
                self.assertIn('_fence[',solved[0,y,0])
            self.assertEqual(area(solved[0,3,0],B,(dx,0,dz)),0)
        m,raw=sample(True)
        fr={tuple(p):s for *p,s in m['blocks'] if tuple(p) in raw}
        self.assertEqual(fr.keys(),raw.keys())
        self.assertFalse(gaps(fr,m['joints']))
        self.assertTrue(any('_fence[' in s for s in fr.values()))
        for (x,y,z),s in fr.items():
            if '_trapdoor[' in s:
                self.assertNotIn('_trapdoor[',fr.get((x,y+1,z),''))

    def test_normal_mode_neighbours(self):
        p=(1,0,0)
        post=state('spruce_fence')
        self.assertTrue(post_clear(O,{p:state('oak_leaves',persistent='true')}))
        for block in (F,post,state('spruce_fence_gate'),state('spruce_stairs')):
            self.assertFalse(post_clear(O,{p:block}))
        fr={O:post,p:post}
        with self.assertRaisesRegex(ValueError,'fuse separate limbs'):
            stable_posts(fr,dict(fr),set())

    def test_shoulders(self):
        c=dict(scale=1.25,diameter_m=1.42,maturity='mature',seed=42)
        east=[O,(4,5,0),(8,6,0)]
        west=[O,(-4,5,0),(-8,6,0)]
        def roots(cf=c,frame=east,**kw):
            return shoulders(cf,17,15,frame=frame,**kw)
        self.assertEqual(roots(),roots(frame=east[::-1]))
        self.assertIn((2,0,0),roots())
        self.assertIn((-2,0,0),roots(frame=west))
        variants={frozenset(roots(dict(c,seed=i))) for i in range(16)}
        self.assertGreater(len(variants),1)
        self.assertTrue(all(len(r)<=7 for r in variants))
        joints=set()
        bounded=roots(bounds=(0,1,-1,0),blocked={(1,1,0)},joints=joints)
        joint_graph([O,*bounded],joints,rooted=True)
        self.assertNotIn((1,1,0),bounded)
        self.assertTrue(all(0<=x<=1 and -1<=z<=0 for x,y,z in bounded))
        self.assertFalse(roots(dict(c,diameter_m=.32,maturity='old')))
        self.assertFalse(roots(dict(c,architecture='palm',diameter_m=2)))

    def test_palm_neck_and_tips(self):
        c=json.loads((ROOT/'assets/studies/palm/config.json').read_text())
        c.update(size_m=dict(width=7.6,depth=7.2,height=16,clear_trunk=None),scale=1.25,
                 seed=211625,fronds=10,neck=.74,peak=.43,drop=.78,bias=.08,taper=.65,voids=.6,
                 density='sparse',fragmentation='natural',decorations=False,geometry='foliage')
        for flag in (True,False):
            m=build(dict(c,frozen_states=flag))
            cells={tuple(p):s for *p,s in m['blocks']}
            self.assertEqual(m['actual_size'],m['target_size'])
            self.assertEqual(m['actual_size'],[10,20,9])
            self.assertEqual(sum(y==0 for x,y,z in cells),1)
            hub=m['branches'][0]['controls'][-1]
            self.assertIn('composter',cells[hub])
            self.assertIn('composter',cells[0,hub[1]-1,0])
            self.assertIn('pointed_dripstone' if flag else '_fence[',cells[O])
            tips={b['controls'][-1] for b in m['branches'][1:]}
            self.assertEqual(len(tips),10)
            self.assertTrue(all('_leaves[' in cells[p] for p in tips))
            if not flag:self.assertFalse(m['risks'])
