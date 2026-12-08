"""Regression for estimated PD bore isolation on the relocated manifold side."""
import pytest
from models.build import (XS,head_injector_void,exhaust_head_ports,intake_head_ports,
                          cylinder_head,HM,HEAD_Z,cyl)
from models.collision_audit import overlap

@pytest.mark.parametrize('i',range(4))
@pytest.mark.parametrize('kind,ports,sign',[
    ('exhaust',exhaust_head_ports,1),
    ('intake',intake_head_ports,-1),
])
def test_pd_bore_isolation_and_port_continuity(i,kind,ports,sign):
    x=XS[i]
    q=ports()[i]
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,head_injector_void(x,1.0))<=.001
    assert overlap(q,head_injector_void(x))<=.001
    assert overlap(q,cylinder_head())<=.001
    seat=cyl(HM['valve_seat_diameter']/2,6,
             (x+sign*HM['valve_x_offset'],0,HEAD_Z+2))
    assert overlap(q,seat)>.001
    assert q.val().BoundingBox().ymax==pytest.approx(67,abs=1e-6)
