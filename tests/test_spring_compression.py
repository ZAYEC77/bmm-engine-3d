import math
import unittest
from models.build import VM, spring, spring_height_at, top_poses, top_shape_at, spring_parameters, spring_pitch_law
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
                for inner in (False,True):
                    _,rw,turns,gap,_=spring_parameters(inner)
                    rise=min(heights)-2*(rw+gap)
                    self.assertAlmostEqual(spring_pitch_law(0,rise,turns,rw)[0],-.45*rw)
                    self.assertAlmostEqual(spring_pitch_law(turns,rise,turns,rw)[0],rise+.45*rw)
                    self.assertTrue(all(spring_pitch_law(turns*j/100,rise,turns,rw)[1]>2*rw for j in range(101)))
                for deg,h in enumerate(heights):
                    poses={name:loc for _,name,loc,_ in top_poses(deg)}
                    self.assertAlmostEqual(poses[f'spring_{kind}_{i+1}'][2]+h,
                                           poses[f'retainer_{kind}_{i+1}'][2])
                    self.assertAlmostEqual(poses[f'retainer_{kind}_{i+1}'][2]+v['spring_retainer_thickness'],
                                           poses[f'tappet_{kind}_{i+1}'][2])

    def test_closed_and_compressed_solids(self):
        for h in (VM['spring_height'],VM['spring_height']-VM['valve_lift']):
            outer=spring(h); inner=spring(h,inner=True)
            self.assertLessEqual(overlap(outer,inner),.001)
            for q in (outer,inner):
                self.assertTrue(q.val().isValid())
                self.assertEqual(len(q.solids().vals()),1)
                # OCC can bound the untrimmed sweep after grinding. Check
                # both flat faces and the exact material beyond each plane.
                gap=VM['spring_end_clearance']
                planes=sorted(f.Center().z for f in q.faces('|Z').vals())
                self.assertEqual(len(planes),2)
                for surface,target,direction in zip(planes,(gap,h-gap),(-1,1)):
                    self.assertAlmostEqual(surface,target,places=6)
                    outside=box(30,30,20,(0,0,target+direction*10))
                    self.assertLessEqual(overlap(q,outside),.001)
                self.assertLessEqual(overlap(q,box(6,6,h,(0,0,h/2))),.001)

    def test_deforming_pair_does_not_reuse_rigid_result(self):
        fixed={'obstacle':box(2,2,2)}
        poses={'spring_intake_1':((0,0,0),0)}
        cache={}
        for shape in (box(2,2,2,(1.5,0,0)),box(2,2,2,(.5,0,0))):
            moving={'spring_intake_1':shape}
            self.assertEqual(scan(fixed,moving,.001,transforms=poses,volumes=cache),
                             scan(fixed,moving,.001,reference=True))
        self.assertEqual(cache,{})
