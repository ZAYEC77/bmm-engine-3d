import math
import pytest
from models.build import (LM, XS, pose, crank, rod, rod_cap, rod_shell,
                          cyl, oil_sump, oil_pickup_tube, oil_pickup_strainer,
                          pickup_sweep, pickup_centerline, strainer_holes)
from models.collision_audit import placed, overlap, volume

def test_pickup_lumen_continuity():
    tube,cup=oil_pickup_tube(),oil_pickup_strainer()
    for q in (tube,cup):
        assert q.val().isValid()
        assert len(q.solids().vals())==1
    lumen=pickup_sweep(LM['pickup_tube_id']/2-.1)
    assert lumen.val().isValid()
    assert len(lumen.solids().vals())==1
    assert overlap(lumen,tube)<=.001
    assert overlap(lumen,cup)<=.001
    assert overlap(tube,cup)<=.001
    assert tube.val().distance(cup.val())==pytest.approx(0,abs=1e-6)
    assert pickup_centerline().Length()==pytest.approx(24+55+math.pi*10)
    x,y=LM['pickup_strainer_xy']
    port=cyl(LM['pickup_tube_id']/2-.1,4,(x,y,LM['pickup_inlet_z']-1))
    assert overlap(port,cup)<=.001
    assert overlap(port,tube)<=.001

def test_strainer_open_area():
    cup=oil_pickup_strainer()
    x,y=LM['pickup_strainer_xy']
    z=LM['pickup_strainer_bottom']
    wall=LM['pickup_strainer_wall']
    radius=LM['pickup_perforation_diameter']/2
    holes=strainer_holes()
    assert len(holes)==49
    for dx,dy in holes:
        probe=cyl(radius-.05,wall+.5,(x+dx,y+dy,z+wall/2))
        assert overlap(cup,probe)<=.001
    # Compare the actual perforated floor slice against its full area.
    r=LM['pickup_strainer_diameter']/2
    floor=cyl(r,wall,(x,y,z+wall/2))
    removed=volume(floor)-overlap(floor,cup)
    assert removed/wall==pytest.approx(len(holes)*math.pi*radius**2,rel=1e-6)
    assert removed/(wall*math.pi*r*r)>.18

def test_pickup_floor_clearance():
    pan=oil_sump()
    tube,cup=oil_pickup_tube(),oil_pickup_strainer()
    assert cup.val().BoundingBox().zmin-(LM['sump_bottom']+LM['sump_floor'])==pytest.approx(10)
    for q in (tube,cup):
        assert overlap(pan,q)<=.001
        assert pan.val().distance(q.val())>=.15

def test_pickup_crank_clearance():
    pickup=(oil_pickup_tube(),oil_pickup_strainer())
    shaft=crank()
    templates=[rod(),rod_cap(),rod_shell(True),rod_shell(False)]
    top=max(q.val().BoundingBox().zmax for q in pickup)
    for deg in range(0,721,15):
        assert placed(shaft,(0,0,0),-deg).val().BoundingBox().zmin-top>=.15
        for i,x in enumerate(XS):
            y,z,_,angle=pose(math.radians(deg),i)
            for template in templates:
                q=placed(template,(x,y,z),angle)
                assert q.val().BoundingBox().zmin-top>=.15
