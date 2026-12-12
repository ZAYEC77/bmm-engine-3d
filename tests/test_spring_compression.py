import math
import unittest
from models.build import VM, spring, spring_height_at, top_poses, top_shape_at
from models.collision_audit import overlap, placed, scan
from models.build import box

class TestSpringCompression(unittest.TestCase):
    def test_full_cycle_seat_and_coil_spacing(self):
        v=VM
        wire=(v['spring_outer_radius']-v['spring_inner_radius'])/2
        for i in range(4):
            for kind in ('intake','exhaust'):
                heights=[spring_height_at(deg,i,kind) for deg in range(721)]
                self.assertAlmostEqual(min(heights),v['spring_height']-v['valve_lift'],delta=.01)
                self.assertAlmostEqual(max(heights),v['spring_height'])
                self.assertAlmostEqual(heights[0],heights[-1])
                self.assertGreater((min(heights)-2*(wire+v['spring_end_clearance']))/v['spring_turns'],2*wire)
                for deg,h in enumerate(heights):
                    poses={name:loc for _,name,loc,_ in top_poses(deg)}
                    self.assertAlmostEqual(poses[f'spring_{kind}_{i+1}'][2]+h,
                                           poses[f'retainer_{kind}_{i+1}'][2])
                    self.assertAlmostEqual(poses[f'retainer_{kind}_{i+1}'][2]+v['spring_retainer_thickness'],
                                           poses[f'tappet_{kind}_{i+1}'][2])

    def test_closed_and_compressed_solids(self):
        for h in (VM['spring_height'],VM['spring_height']-VM['valve_lift']):
            q=spring(h)
            self.assertTrue(q.val().isValid())
            self.assertEqual(len(q.solids().vals()),1)
            b=q.val().BoundingBox()
            self.assertGreaterEqual(b.zmin,-.001)
            self.assertLessEqual(b.zmax,h+.001)
            self.assertAlmostEqual(b.zlen,h-2*VM['spring_end_clearance'],delta=.15)
            self.assertLessEqual(overlap(q,box(8,8,h,(0,0,h/2))),.001)

    def test_deforming_pair_does_not_reuse_rigid_result(self):
        fixed={'obstacle':box(2,2,2)}
        poses={'spring_intake_1':((0,0,0),0)}
        cache={}
        for shape in (box(2,2,2,(1.5,0,0)),box(2,2,2,(.5,0,0))):
            moving={'spring_intake_1':shape}
            self.assertEqual(scan(fixed,moving,.001,transforms=poses,volumes=cache),
                             scan(fixed,moving,.001,reference=True))
        self.assertEqual(cache,{})
