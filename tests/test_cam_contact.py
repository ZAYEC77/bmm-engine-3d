import math
import unittest
import pytest
from models.build import VM, HM, valve_cam_profile, event_lift

class TestCamContact(unittest.TestCase):
    def test_support_matches_lift(self):
        points=valve_cam_profile()
        for deg in range(720):
            t=math.radians(deg/2)
            support=max(-y*math.sin(t)-z*math.cos(t) for y,z in points)
            expected=VM['valve_cam_base_radius']
            d=abs((deg+360)%720-360)
            half=VM['valve_event_half_width']
            if d<half:
                expected+=VM['valve_lift']*(1+math.cos(math.pi*d/half))/2
            self.assertLessEqual(abs(support-expected),.02)

    def test_stack_height(self):
        self.assertAlmostEqual(VM['tappet_closed_z']+VM['tappet_height'],
                               HM['cam_axis_height']-VM['valve_cam_base_radius'])

    def test_axial_isolation_and_contact_footprint(self):
        self.assertGreater(HM['valve_x_offset'],
                           VM['tappet_radius']+VM['cam_width']/2)
        # Check finite follower face at both axial edges of its own lobe.
        points=valve_cam_profile()
        for deg in range(720):
            t=math.radians(deg/2)
            y,z=max(points,key=lambda p:-p[0]*math.sin(t)-p[1]*math.cos(t))
            transverse=y*math.cos(t)-z*math.sin(t)
            self.assertLess(math.hypot(transverse,VM['cam_width']/2),
                            VM['tappet_radius'])

@pytest.fixture(scope='module')
def cam_shapes():
    from models.build import top_shapes
    return top_shapes()

@pytest.mark.parametrize('deg',range(0,720,15))
def test_full_shaft_tappet_interference(deg,cam_shapes):
    from models.build import top_poses
    from models.collision_audit import overlap, placed
    poses=list(top_poses(deg))
    k,name,loc,angle=poses[0]
    shaft=placed(cam_shapes[k],loc,angle)
    for k,name,loc,angle in poses:
        if k=='tappet':
            assert overlap(shaft,placed(cam_shapes[k],loc,angle))<=.001,(deg,name)
