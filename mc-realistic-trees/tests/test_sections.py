import sys,unittest,json,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate import build
from sections import area,fit,gaps,UP,D,MIN_FACE,limb,curve,plus,shoulders
from policy import state,audit,connected
O=(0,0,0)
B=state('spruce_slab')
T=state('spruce_slab',type='top')
F=state('spruce_wood')

class Sections(unittest.TestCase):
    def test_halves(self):
        for a,b,d in [(B,T,D['east']),(T,B,D['south']),(B,B,UP),(T,T,UP),(B,T,UP)]:
            raw={O:a,d:b}
            self.assertEqual(area(a,b,d),0)
            self.assertTrue(gaps(raw))
            self.assertFalse(gaps(fit(raw)))
        self.assertEqual(area(T,B,UP),256)
        self.assertEqual(area(B,B,D['south']),128)
        self.assertEqual(area(F,F,(1,1,0)),0)
    def test_profiles(self):
        for name,d in D.items():
            stair=state('dark_oak_stairs',facing=name,half='bottom')
            self.assertEqual(area(stair,T,d),128)
            self.assertEqual(area(stair,T,tuple(-i for i in d)),0)
            self.assertEqual(area(state('spruce_fence'),F,d),0)
            self.assertEqual(area(state('mud_brick_wall',**{name:'low'}),F,d),84)
            self.assertEqual(area(state('spruce_fence',**{name:'true'}),F,d),12)
            self.assertEqual(area(state('acacia_trapdoor',open='true',facing=name),F,d),0)
        self.assertEqual(area(state('spruce_fence'),F,UP),16)
        self.assertEqual(area(state('spruce_stairs',half='top'),F,UP),256)
        self.assertEqual(area(state('acacia_trapdoor',half='top'),F,UP),256)
    def test_free_curves(self):
        for tip in [(12,1,0),(9,5,5),(8,-6,-2),(-7,3,-6)]:
            pts=[O,(3,1,0),(4,2,2),tip]
            raw=dict(limb(pts,2))
            self.assertTrue(connected(raw))
            self.assertFalse(gaps(fit(raw)))
        self.assertEqual(shoulders(dict(scale=1.5,maturity='old',diameter_m=.3),18,18),[])
        self.assertGreater(len(shoulders(dict(scale=1.25,diameter_m=1.4),16,16)),3)
    def test_matrix(self):
        for f in (ROOT/'assets/studies').glob('*/config.json'):
            c=json.loads(f.read_text())
            for view,freeze,partial,detail in itertools.product(['north','south','east','west'],*[ [True,False] ]*3):
                m=build(dict(c,view=view,frozen_states=freeze,non_full_blocks=partial,decorations=detail))
                self.assertEqual(m['seed'],c['seed'])
                self.assertEqual(m['config']['density'],c['density'])
                if not freeze:self.assertFalse(m['risks'])
                self.assertEqual(audit(m),m['risks'])
    def test_studies(self):
        from section_examples import sample
        for hanging in (True,False):
            m,raw=sample(hanging)
            self.assertTrue(gaps(raw))
            audit(m)
            self.assertEqual(sum(y==0 for x,y,z in m["wood"])==1,hanging)
            if hanging:self.assertTrue(any("_trapdoor[" in s for _,_,_,s in m["blocks"]))
            invalid=dict(m,blocks=[[*r[:3],raw.get(tuple(r[:3]),r[3])] for r in m["blocks"]])
            with self.assertRaisesRegex(ValueError,"insufficient contact"):
                audit(invalid)

    def test_palm(self):
        c=json.loads((ROOT/'assets/studies/palm/config.json').read_text())
        c.update(size_m=dict(width=7.6,depth=7.2,height=16,clear_trunk=None),scale=1.25,
                 seed=211625,fronds=10,neck=.74,peak=.43,drop=.78,bias=.08,taper=.65,voids=.6,
                 density='sparse',fragmentation='natural',decorations=False,geometry='foliage')
        for flag in (True,False):
            m=build(dict(c,frozen_states=flag))
            self.assertEqual(m['actual_size'],[10,20,9])
            self.assertEqual(len(m['branches']),11)
            self.assertFalse(any(t[3]=='detail' for t in m['roles']))
if __name__=='__main__':unittest.main()
