import unittest
from models.build import box
from models.collision_audit import angle_batches, pair_pose_key, scan

class TestReuse(unittest.TestCase):
    def test_batches(self):
        for step in (15,90,144,720):
            angles=list(range(0,720,step))
            batches=angle_batches(angles,2)
            self.assertEqual(sorted(x for b in batches for x in b),angles)
            for b in batches:
                for x in b:
                    if x+360 in angles:
                        self.assertIn(x+360,b)

    def test_pose_keys(self):
        a=((0,0,1),0)
        b=((0,0,2),0)
        self.assertEqual(pair_pose_key('a','b',{'a':a,'b':a}),
                         pair_pose_key('a','b',{'a':b,'b':b}))
        self.assertNotEqual(pair_pose_key('a','b',{'a':a}),
                            pair_pose_key('a','b',{'a':b}))

    def test_rigid_cache(self):
        a=box(4,4,4)
        b=box(4,4,4,(1,0,0))
        cache={}
        for z in (2,5):
            loc=(0,0,z)
            movers={'a':a.translate(loc),'b':b.translate(loc)}
            poses={'a':(loc,0),'b':(loc,0)}
            self.assertEqual(scan({},movers,.001,transforms=poses,volumes=cache),
                             scan({},movers,.001))
        self.assertEqual(len(cache),1)
