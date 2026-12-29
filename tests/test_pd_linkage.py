import math
import unittest
import pytest
from models.build import VM, HM, pd_linkage, top_shapes, top_poses
from models.collision_audit import placed, overlap

class TestPDLinkage(unittest.TestCase):
    def test_contact_and_stroke(self):
        for i in range(4):
            heights=[]
            for deg in range(721):
                angle,roller,shoe=pd_linkage(deg,i)
                t=math.radians((deg-VM['firing_offsets'][i])/2)
                cy=-VM['pd_eccentricity']*math.sin(t)
                cz=HM['cam_axis_height']+VM['pd_eccentricity']*math.cos(t)
                self.assertAlmostEqual(math.hypot(roller[0]-cy,roller[1]-cz),
                                       VM['pd_lobe_radius']+VM['rocker_roller_radius'],places=8)
                self.assertLess(abs(angle),20)
                self.assertLess(math.hypot(shoe[0]-VM['injector_y'],4),5)
                bottom=shoe[1]-VM['rocker_shoe_radius']-VM['plunger_length']
                self.assertGreaterEqual(bottom,52-VM['plunger_bore_depth'])
                self.assertLess(bottom,52)
                heights.append(shoe[1])
            self.assertGreater(max(heights)-min(heights),3)
            self.assertAlmostEqual(heights[0],heights[-1],places=8)

@pytest.fixture(scope='module')
def pd_shapes():
    return top_shapes()

@pytest.mark.parametrize('deg',range(0,720,30))
def test_actual_roller_clearance(deg,pd_shapes):
    parts={name:placed(pd_shapes[k],loc,angle) for k,name,loc,angle in top_poses(deg)}
    for i in range(1,5):
        for a,b in [('camshaft',f'rocker_roller_{i}'),('rocker_axis',f'rocker_{i}'),
                    (f'rocker_{i}',f'rocker_roller_{i}'),(f'rocker_{i}',f'plunger_{i}')]:
            assert overlap(parts[a],parts[b])<=.001,(deg,i,a,b)
