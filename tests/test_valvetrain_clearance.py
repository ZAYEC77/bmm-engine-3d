import unittest
from models.build import VM, HEAD_Z, HM, XS, cylinder_head, top_shapes, top_poses
from models.collision_audit import overlap, placed

class TestValvetrainClearance(unittest.TestCase):
    def test_closed_valve_seat_and_stem(self):
        self.assertGreaterEqual(VM['valve_closed_z'], 0)
        self.assertLessEqual(VM['valve_closed_z']+3, 5)
        self.assertAlmostEqual(VM['tappet_closed_z'],VM['valve_closed_z']+3+VM['stem_length'])
        self.assertLessEqual(21+VM['spring_height'],VM['tappet_closed_z']-VM['valve_lift'])

    def test_local_clearance(self):
        shapes=top_shapes()
        head=cylinder_head()
        for deg in range(0,720,30):
            parts={name:placed(shapes[k],loc,angle) for k,name,loc,angle in top_poses(deg)}
            for i in range(1,5):
                for kind in ('intake','exhaust'):
                    v=parts[f'valve_{kind}_{i}']
                    t=parts[f'tappet_{kind}_{i}']
                    spring=parts[f'spring_{kind}_{i}']
                    for a,b in ((head,v),(v,t),(spring,t)):
                        with self.subTest(angle=deg,cylinder=i,kind=kind):
                            self.assertLessEqual(overlap(a,b),.001)
                for a,b in ((parts['camshaft'],parts[f'rocker_{i}']),
                            (parts[f'injector_{i}'],parts[f'plunger_{i}'])):
                    with self.subTest(angle=deg,cylinder=i):
                        self.assertLessEqual(overlap(a,b),.001)
