import math
import unittest
from models.build import VM, HM, valve_cam_profile, event_lift

class TestCamContact(unittest.TestCase):
    def test_support_matches_lift(self):
        points=valve_cam_profile()
        for deg in range(720):
            t=math.radians(deg/2)
            support=max(y*math.sin(t)-z*math.cos(t) for y,z in points)
            expected=VM['valve_cam_base_radius']
            d=abs((deg+360)%720-360)
            half=VM['valve_event_half_width']
            if d<half:
                expected+=VM['valve_lift']*(1+math.cos(math.pi*d/half))/2
            self.assertLessEqual(abs(support-expected),.02)

    def test_stack_height(self):
        self.assertAlmostEqual(VM['tappet_closed_z']+VM['tappet_height'],
                               HM['cam_axis_height']-VM['valve_cam_base_radius'])
