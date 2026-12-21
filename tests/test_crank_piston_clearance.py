import math
import unittest
from models.build import S, XS, pose, crank, piston
from models.collision_audit import overlap, placed

class TestCrankPistonClearance(unittest.TestCase):
    def test_sampled_sweep(self):
        shaft=crank()
        variants=(piston(),piston(True))
        for deg in range(0,360,15):
            q=placed(shaft,(0,0,0),-deg)
            for i,x in enumerate(XS):
                _,_,pin,_=pose(math.radians(deg),i)
                with self.subTest(angle=deg,cylinder=i+1):
                    self.assertLessEqual(overlap(q,placed(variants[i//2],(x,0,pin))),0.001)

    def test_relief_preserves_nominal_height(self):
        self.assertAlmostEqual(piston().val().BoundingBox().zlen,
                               S['piston_height'],places=5)
