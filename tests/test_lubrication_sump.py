import math
import pytest
from models.build import (S,LM,XS,pose,crank,rod,rod_cap,rod_shell,
                          block,box,cyl,oil_sump,oil_sump_gasket,
                          oil_drain_plug,lubrication_shapes,sump_top)
from models.collision_audit import placed,overlap

def test_sump_single_solid():
    shapes=lubrication_shapes()
    assert set(shapes)=={'oil_sump','oil_sump_gasket','oil_drain_plug','oil_pickup_tube','oil_pickup_strainer','oil_pump_housing','oil_pump_cover','oil_drive_chain','oil_drive_chain_tensioner','oil_filter_adapter','oil_filter','oil_filter_cap'}
    for name,q in shapes.items():
        assert q.val().isValid(),name
        assert len(q.solids().vals())==1,name

def test_sump_open_cavity():
    pan=oil_sump()
    # A central probe crosses the open flange into the reservoir.
    assert overlap(pan,box(20,20,50,(0,0,-120)))==pytest.approx(0,abs=1e-6)
    # Floor and walls still exist.
    assert overlap(pan,box(20,20,2,(0,0,LM['sump_bottom']+2)))>0
    assert pan.val().BoundingBox().zmax==pytest.approx(sump_top())

def test_sump_flange_and_gasket_fit():
    pan,seal,casting=oil_sump(),oil_sump_gasket(),block()
    assert overlap(pan,seal)<=.001
    assert overlap(seal,casting)<=.001
    assert overlap(pan,casting)<=.001
    assert pan.val().BoundingBox().zmax==pytest.approx(seal.val().BoundingBox().zmin)
    assert seal.val().BoundingBox().zmax==pytest.approx(S['cast_block_model']['rail_bottom'])
    assert pan.val().distance(seal.val())==pytest.approx(0,abs=1e-6)
    assert seal.val().distance(casting.val())==pytest.approx(0,abs=1e-6)

def test_drain_plug_fit():
    pan,plug=oil_sump(),oil_drain_plug()
    assert overlap(pan,plug)<=.001
    assert pan.val().distance(plug.val())==pytest.approx(0,abs=1e-6)
    x,y,z=LM['drain_xyz']
    assert y>95 and z==LM['sump_bottom']+12
    h=LM['drain_stem_length']
    probe=cyl(LM['drain_stem_diameter']/2,h+4,(x,y-h/2,z),'y')
    assert overlap(pan,probe)<=.001
    assert overlap(plug,probe)>0

def test_sump_crank_clearance():
    pan=oil_sump()
    shaft=crank()
    pan_top=pan.val().BoundingBox().zmax
    templates=[rod(),rod_cap(),rod_shell(True),rod_shell(False)]
    for deg in range(0,721,15):
        q=placed(shaft,(0,0,0),-deg)
        assert q.val().BoundingBox().zmin-pan_top>=.15
        for i,x in enumerate(XS):
            y,z,_,angle=pose(math.radians(deg),i)
            for template in templates:
                q=placed(template,(x,y,z),angle)
                assert q.val().BoundingBox().zmin-pan_top>=.15


def test_wet_cavity_is_closed_below_the_joint():
    # Blank the three service openings and separate the space under
    # the lip from the ambient space around the casting. This catches
    # a leak through a return, a flute or the roof of the sender recess.
    x, y, z = LM["drain_xyz"]
    a, b, c = LM["sender_xyz"]
    cap_z = sump_top() - LM["sump_flange_thickness"]/2
    space = box(430, 260, 100, (0, 0, cap_z-50))
    for blank in (cyl(6, 20, (-199, -9, -135), "x"),
                  cyl(20.8, 18, (a, b, c)), cyl(7.6, 40, (x, y-10, z), "y")):
        space = space.cut(blank)
    regions = space.cut(oil_sump()).solids().vals()
    wet = [r for r in regions if r.isInside((-55, 0, -161))]
    assert len(wet) == 1
    assert not wet[0].isInside((210, 0, -161))
    assert wet[0].BoundingBox().zmin == pytest.approx(LM["sump_bottom"] + LM["sump_floor"])
