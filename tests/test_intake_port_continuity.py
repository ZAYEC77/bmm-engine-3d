import pytest
from models.build import XS, HM, HEAD_Z, TM, cylinder_head, intake_head_ports, cyl, box
from models.build import valve_dims
from models.collision_audit import overlap, volume

@pytest.mark.parametrize("i", range(4))
def test_intake_port_seat_continuity(i):
    x = XS[i]
    direction = -1 if i < 2 else 1
    px = x+direction*TM['intake_port_x_offset']
    port = intake_head_ports()[i]
    seat = cyl(valve_dims('intake')[0]+1, 6,
               (x-direction*HM['valve_x_offset'], 0, HEAD_Z+2))
    assert port.val().isValid()
    assert len(port.solids().vals()) == 1
    assert overlap(port, seat) > .001
    head = cylinder_head()
    # Sample the solid floor outside the existing PD injector bore at Y=32.
    probe = box(2, 2, 2, (px, 57, HEAD_Z+39))
    assert overlap(head, probe) <= .001
    bypass = box(2,2,2,(x-direction*20,32,HEAD_Z+8))
    assert overlap(head,bypass)<=.001
    assert overlap(port,bypass)==pytest.approx(volume(bypass),rel=1e-6)
    assert overlap(cylinder_head(intake=False), probe) == pytest.approx(volume(probe), rel=1e-6)
    # The inclined passage must not open into the cam chamber.
    for z in (25, 30, 35, 40, 45):
        wall = box(2, .5, .5, (px, 39.5, HEAD_Z+z))
        assert overlap(head, wall) == pytest.approx(volume(wall), rel=1e-6)
