import pytest
from models.build import (TD, AM, timing_sprocket, timing_roller, timing_pump,
    accessory_crank_damper_hub, accessory_crank_damper_ring,
    alternator_pulley, ac_compressor_pulley, accessory_tensioner_roller, cyl)
from models.collision_audit import overlap

@pytest.mark.parametrize("make", [
    lambda: timing_sprocket(TD['cam_teeth'], TD['cam_bore_radius']),
    lambda: timing_sprocket(TD['crank_teeth'], TD['crank_bore_radius']),
    lambda: timing_roller(TD['idler_radius']),
    lambda: timing_roller(TD['tensioner_radius']),
    timing_pump, accessory_crank_damper_hub, accessory_crank_damper_ring,
    alternator_pulley, ac_compressor_pulley, accessory_tensioner_roller,
])
def test_refined_wheel_is_single_valid_solid(make):
    q=make()
    assert q.val().isValid()
    assert len(q.solids().vals())==1

def test_roller_front_relief_preserves_rear_and_rim():
    r=TD['idler_radius']-TD['roller_radial_clearance']
    w=TD['sprocket_face_width']
    q=timing_roller(TD['idler_radius'])
    assert overlap(q,cyl(.3,.5,(-w/2+.6,14,0),'x'))<.001
    assert overlap(q,cyl(.3,.5,(w/2-.6,14,0),'x'))>.1
    assert overlap(q,cyl(.3,.5,(-w/2+.6,r-1,0),'x'))>.1
