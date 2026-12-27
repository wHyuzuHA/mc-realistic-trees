"""Geometric edge-contact regressions, independent of tree names."""
from pathlib import Path
import unittest,sys,json,itertools
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from diagonal import simplify
from sections import edge,diagonal_span,joint_ok,joint_graph,gaps,neg,plus,AXES
from policy import state,connected_with_joints,audit
from generate import build

O=(0,0,0)
B=state('dark_oak_slab',type='bottom')
T=state('dark_oak_slab',type='top')
F=state('dark_oak_wood')
P=state('dark_oak_fence')

class Diagonal(unittest.TestCase):
    def test_all_signed_planes(self):
        for u,v in ((0,2),(0,1),(1,2)):
            for a,b in itertools.product((-1,1),repeat=2):
                d=tuple(a if i==u else b if i==v else 0 for i in range(3))
                self.assertEqual(diagonal_span(F,F,d),16)
                self.assertTrue(joint_ok(F,F,d,True))
                self.assertEqual(diagonal_span(P,F,d),0) # centered post cannot reach corner
                if d[1]==0:
                    good=(T,T);bad=(T,B)
                    self.assertEqual(diagonal_span(*good,d),8)
                else:
                    good=(T,B) if d[1]>0 else (B,T)
                    bad=good[::-1]
                    self.assertEqual(diagonal_span(*good,d),16)
                self.assertEqual(diagonal_span(*bad,d),0)
                self.assertTrue(joint_ok(*good,d,True))
                self.assertFalse(joint_ok(*bad,d,True))
                self.assertEqual(diagonal_span(*good,d),diagonal_span(*good[::-1],neg(d)))
                raw={O:good[0],d:good[1]}
                joint_graph(raw,[(O,d)],rooted=True,diagonal=True)
                self.assertFalse(gaps(raw,[(O,d)],diagonal=True))
                with self.assertRaises(ValueError):joint_graph(raw,[(O,d)],rooted=True)
        self.assertFalse(joint_ok(F,F,(1,1,1),True))
        with self.assertRaises(ValueError):edge(O,(1,1,1),True)

    def fixture(self,d=(1,0,0),decor=False):
        mid=d;tip=plus(d,(0,1,0))
        cells={O:(F,'skeleton',0,0),mid:(T,'skeleton',1,1),tip:(B,'skeleton',1,1)}
        links=[edge(O,mid),edge(mid,tip)]
        return cells,links,mid,tip,simplify(cells,links,partial=True,decorations=decor)

    def test_trim_and_optional_accent(self):
        for d in AXES[:4]:
            raw,links,mid,tip,(out,edges,num)=self.fixture(d)
            self.assertEqual(num,1)
            self.assertEqual(out.keys(),{O,tip})
            self.assertEqual(edges,[edge(O,tip,True)])
            self.assertTrue(connected_with_joints(out,edges))
            raw,links,mid,tip,(out,edges,num)=self.fixture(d,True)
            self.assertEqual(num,1)
            self.assertEqual(out[mid][1],'detail')
            self.assertIn('_trapdoor[',out[mid][0])
            self.assertEqual(edges,[edge(O,tip,True)])
            locked,ed,n=simplify(raw,links,partial=True,decorations=True,protected=[mid])
            self.assertEqual(n,0)
            self.assertEqual(locked,raw)
            # A canopy cell whose sole neighbour is the elbow must survive.
            support=plus(mid,d)
            with_leaf=dict(raw);with_leaf[support]=(state('oak_leaves',persistent='true'),'canopy',3,1)
            protected,ed,n=simplify(with_leaf,links,partial=True,decorations=False)
            self.assertEqual(n,0)

    def test_no_incidental_or_three_axis_joint(self):
        frame={O:F,(1,0,0):B,(0,0,1):T,(1,0,1):T}
        links=[edge(O,(1,0,0)),edge(O,(0,0,1)),edge((0,0,1),(1,0,1))]
        self.assertFalse(gaps(frame,links,diagonal=True))
        self.assertEqual(diagonal_span(B,T,(1,0,1)),0)
        with self.assertRaisesRegex(ValueError,'reach every branch'):
            joint_graph(frame,links[:-1],True,True)

    def test_generated_preservation(self):
        for name in ('tiered','bonsai','palm'):
            config=json.loads((ROOT/'assets/studies'/name/'config.json').read_text())
            for decor in (False,True):
                c=dict(config,decorations=decor)
                old=build(c,diagonal=False);new=build(c)
                def by_role(m,r):
                    coords={tuple(p[:3]) for p in m['roles'] if p[3]==r}
                    return {tuple(p[:3]):p[3] for p in m['blocks'] if tuple(p[:3]) in coords}
                self.assertEqual(by_role(old,'canopy'),by_role(new,'canopy'))
                self.assertEqual(old['actual_size'],new['actual_size'])
                self.assertEqual(old['branches'],new['branches'])
                self.assertEqual(old['reserved'],new['reserved'])
                self.assertEqual(old['config'],new['config'])
                self.assertEqual(new['risks'],audit(new))
                if name=='palm':self.assertEqual(old,new)
                else:self.assertLess(len(new['wood']),len(old['wood']))
                if not decor:self.assertFalse(new.get('joint_accents'))
                if decor and name=='bonsai':self.assertTrue(new.get('joint_accents'))
                locked=build(dict(c,locks=['skeleton']),old)
                self.assertEqual(by_role(old,'skeleton'),by_role(locked,'skeleton'))

if __name__=='__main__':unittest.main()
