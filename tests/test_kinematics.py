import math, unittest
from models.build import pose,R,L,S
class TestKinematics(unittest.TestCase):
    def test_stroke(self):
        for i in range(4):
            self.assertAlmostEqual(abs(pose(0,i)[2]-pose(math.pi,i)[2]),S['stroke'])
    def test_rod_length(self):
        for a in range(721):
            for i in range(4):
                y,z,pin,angle=pose(math.radians(a),i)
                self.assertAlmostEqual(math.hypot(y,pin-z),L)
                self.assertAlmostEqual(y-L*math.sin(math.radians(angle)),0)
    def test_displacement(self):
        self.assertAlmostEqual(math.pi*S['bore']**2/4*S['stroke']*4/1000,1968,delta=1)
    def test_phase(self):
        self.assertAlmostEqual(pose(.4,0)[2],pose(.4,3)[2])
        self.assertAlmostEqual(pose(.4,1)[2],pose(.4,2)[2])
if __name__=='__main__': unittest.main()
