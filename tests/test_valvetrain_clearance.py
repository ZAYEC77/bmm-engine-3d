import unittest
import pytest
from models.build import VM, HEAD_Z, HM, XS, cylinder_head, top_shapes, top_poses, top_shape_at
from models.collision_audit import overlap, placed

class TestValvetrainClearance(unittest.TestCase):
    def test_closed_valve_seat_and_stem(self):
        self.assertGreaterEqual(VM['valve_closed_z'], 0)
        self.assertLessEqual(VM['valve_closed_z']+3, 5)
        self.assertAlmostEqual(VM['tappet_closed_z'],VM['valve_closed_z']+3+VM['stem_length'])
        self.assertAlmostEqual(VM['spring_seat_z']+VM['spring_seat_thickness']+VM['spring_height']+VM['spring_retainer_thickness'],VM['tappet_closed_z'])

@pytest.fixture(scope='module')
def clearance_shapes():
    return top_shapes(),cylinder_head()

@pytest.mark.parametrize('deg',range(0,720,30))
def test_local_clearance(deg,clearance_shapes):
    shapes,head=clearance_shapes
    parts={name:placed(top_shape_at(shapes,k,name,deg),loc,angle) for k,name,loc,angle in top_poses(deg)}
    for i in range(1,5):
        for kind in ('intake','exhaust'):
            v=parts[f'valve_{kind}_{i}']
            t=parts[f'tappet_{kind}_{i}']
            spring=parts[f'spring_{kind}_{i}']
            retainer=parts[f'retainer_{kind}_{i}']
            keepers=[parts[f'keeper_{side}_{kind}_{i}'] for side in ('pos','neg')]
            pairs=[(head,v),(v,t),(spring,t),(head,retainer),(v,retainer),(spring,retainer),(t,retainer),tuple(keepers)]
            pairs.extend((keeper,other) for keeper in keepers for other in (head,v,t,spring,retainer))
            inner=parts[f'spring_inner_{kind}_{i}']
            seat=parts[f'spring_seat_{kind}_{i}']
            pairs.extend((inner,other) for other in (spring,v,t,head,retainer,seat,*keepers))
            pairs.extend((seat,other) for other in (spring,v,t,head,retainer,*keepers))
            for a,b in pairs:
                assert overlap(a,b)<=.001,(deg,i,kind)
        for a,b in ((parts['camshaft'],parts[f'rocker_{i}']),
                    (parts[f'injector_{i}'],parts[f'plunger_{i}'])):
            assert overlap(a,b)<=.001,(deg,i)
