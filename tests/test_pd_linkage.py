import math
import unittest
from models.build import VM, HM, pd_linkage, top_shapes, top_poses
from models.collision_audit import placed, overlap

class TestPDLinkage(unittest.TestCase):
    def test_contact_and_stroke(self):
        for i in range(4):
            heights=[]
            for deg in range(721):
                angle,roller,shoe=pd_linkage(deg,i)
                t=math.radians((deg-VM['firing_offsets'][i])/2)
                cy=VM['pd_eccentricity']*math.sin(t)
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

    def test_actual_roller_clearance(self):
        shapes=top_shapes()
        for deg in range(0,720,30):
            parts={name:placed(shapes[k],loc,angle) for k,name,loc,angle in top_poses(deg)}
            for i in range(1,5):
                with self.subTest(angle=deg,cylinder=i):
                    for a,b in [('camshaft',f'rocker_roller_{i}'),('rocker_axis',f'rocker_{i}'),
                                (f'rocker_{i}',f'rocker_roller_{i}'),(f'rocker_{i}',f'plunger_{i}')]:
                        self.assertLessEqual(overlap(parts[a],parts[b]),.001)
