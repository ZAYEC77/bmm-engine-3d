"""Regression for estimated PD bore isolation on the relocated manifold side."""
import pytest
from models.build import (XS,head_injector_void,exhaust_head_ports,intake_head_ports,
                          cylinder_head,HM,HEAD_Z,cyl)
from models.build import valve_dims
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
    seat=cyl(valve_dims(kind)[0]+1,6,
             (x+(-sign if i<2 else sign)*HM['valve_x_offset'],0,HEAD_Z+2))
    assert overlap(q,seat)>.001
    assert q.val().BoundingBox().ymax==pytest.approx(67,abs=1e-6)

@pytest.mark.parametrize('i',range(4))
def test_intake_bypass_elliptical_section(i):
    import math
    from models.build import TM,box
    from models.collision_audit import volume
    x=XS[i]+(20 if i<2 else -20)
    z=HEAD_Z+TM['intake_floor_z_offset']
    radius=TM['intake_internal_radius']
    # Straight portion of the bypass, away from transition bends.
    section=intake_head_ports()[i].intersect(box(20,.2,20,(x,32,z)))
    bb=section.val().BoundingBox()
    assert bb.xlen==pytest.approx(2*radius*.9,abs=1e-5)
    assert bb.zlen==pytest.approx(2*radius/.9,abs=1e-5)
    assert volume(section)==pytest.approx(math.pi*radius**2*.2,rel=1e-5)

@pytest.mark.parametrize('i',range(4))
@pytest.mark.parametrize('ports,sign,z_offset,end_y',[
    (exhaust_head_ports,1,10,0),
    (intake_head_ports,-1,8,2),
])
def test_terminal_port_aligned_with_valve_seat(i,ports,sign,z_offset,end_y):
    from models.build import box
    from models.collision_audit import volume
    x=XS[i]+(-sign if i<2 else sign)*HM['valve_x_offset']
    probe=box(2,1,2,(x,end_y+1,HEAD_Z+z_offset))
    assert overlap(ports()[i],probe)==pytest.approx(volume(probe),rel=1e-6)
    assert overlap(cylinder_head(),probe)<=.001

@pytest.mark.parametrize('i',range(4))
def test_cast_port_wall_clears_installed_pd_body(i):
    from models.build import injector,top_poses
    location=next(loc for key,name,loc,_ in top_poses(0)
                  if key=='injector' and name==f'injector_{i+1}')
    installed=injector().translate(location)
    assert overlap(cylinder_head(),installed)<=.001
    assert installed.val().distance(cylinder_head().val())>0
