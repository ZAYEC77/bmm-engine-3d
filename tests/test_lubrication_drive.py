import math
import pytest
from models.build import (LM, oil_drive_layout, oil_drive_radius, oil_drive_chain,
    oil_drive_chain_tensioner, oil_drive_phases, pump_shapes, pump_poses,
    oil_sump, crank)
from models.collision_audit import placed, overlap
from models.timing_drive import Arc

def test_oil_chain_closed_route():
    path,_=oil_drive_layout()
    assert path.length==pytest.approx(66*6.35,abs=1e-7)
    for i,segment in enumerate(path.segments):
        p,t,n=segment.sample(segment.length)
        p2,t2,n2=path.segments[(i+1)%len(path.segments)].sample(0)
        assert p==pytest.approx(p2,abs=1e-7)
        assert t==pytest.approx(t2,abs=1e-7)
    chain=oil_drive_chain()
    assert chain.val().isValid()
    assert len(chain.solids().vals())==1

def test_oil_drive_ratio_and_phases():
    assert LM['oil_drive_crank_teeth']==LM['oil_drive_pump_teeth']==23
    initial=list(pump_poses(0))
    for deg in range(0,721,15):
        poses=list(pump_poses(deg))
        for i in (0,2,3):
            assert poses[i][3]-initial[i][3]==pytest.approx(-deg)
    path,_=oil_drive_layout()
    length=0
    phases=oil_drive_phases()
    for i,segment in enumerate(path.segments):
        if i in (0,2):
            s=math.ceil(length/LM['oil_drive_pitch'])*LM['oil_drive_pitch']
            angle=segment.start_angle+(s-length)/oil_drive_radius()
            assert math.cos(23*(angle-math.radians(phases[i//2])))==pytest.approx(-1,abs=1e-7)
        length+=segment.length

def test_oil_drive_sprocket_fit_and_clearance():
    shapes=pump_shapes()
    chain=oil_drive_chain()
    for q in shapes.values():
        assert q.val().isValid()
        assert len(q.solids().vals())==1
    for deg in (0,1,7,15,30,720):
        parts={k:placed(shapes[k],loc,angle) for k,name,loc,angle in pump_poses(deg)}
        for name,shaft in [('oil_drive_crank_sprocket',placed(crank(),(0,0,0),-deg)),
                          ('oil_drive_pump_sprocket',parts['oil_pump_drive_gear'])]:
            wheel=parts[name]
            assert overlap(wheel,shaft)<=.001
            assert min(wheel.val().BoundingBox().xmax,shaft.val().BoundingBox().xmax)-max(wheel.val().BoundingBox().xmin,shaft.val().BoundingBox().xmin)>=7.9
            assert overlap(chain,wheel)<=.001
            assert chain.val().distance(wheel.val())>=.15-1e-6
        assert overlap(parts['oil_pump_drive_gear'],oil_sump())<=.001

def test_oil_chain_tensioner_clearance():
    chain,shoe=oil_drive_chain(),oil_drive_chain_tensioner()
    assert shoe.val().isValid()
    assert len(shoe.solids().vals())==1
    assert overlap(chain,shoe)<=.001
    assert chain.val().distance(shoe.val())==pytest.approx(LM['oil_drive_shoe_clearance'],abs=1e-5)


def test_chain_guide_bracket_contacts_lower_skirt():
    from models.build import block
    shoe=oil_drive_chain_tensioner()
    skirt=block()
    assert overlap(shoe,skirt)<=.001
    assert shoe.val().distance(skirt.val())==pytest.approx(0,abs=1e-6)
