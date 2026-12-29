import pytest
import cadquery as cq
from models.build import (TM,turbo_rotor,turbo_fixed_shapes,turbo_swept_envelope,
    turbo_pose,turbo_advance,turbo_world,exhaust_manifold_turbine_housing,
    compressor_voids)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import prepare,moving,placed,overlap,volume
from itertools import combinations

def test_turbo_rotor_single_solid():
    for q in [turbo_rotor(),*turbo_fixed_shapes().values()]:
        assert q.val().isValid()
        assert len(q.solids().vals())==1

def test_turbo_rotor_mount():
    fixed=turbo_fixed_shapes()
    chra=fixed['turbo_center_housing']
    turbine=exhaust_manifold_turbine_housing()
    compressor=fixed['turbo_compressor_housing']
    assert turbine.val().distance(chra.val())==pytest.approx(0,abs=1e-6)
    assert chra.val().distance(compressor.val())==pytest.approx(0,abs=1e-6)
    assert chra.val().distance(fixed['turbo_vacuum_actuator'].val())==pytest.approx(0,abs=1e-6)
    # All static turbo interfaces, including the collector, must remain clear.
    for (a,q),(b,v) in combinations({'exhaust':turbine,**fixed}.items(),2):
        assert overlap(q,v)<=.001,(a,b)
    assert turbine.val().distance(compressor.val())>.15

@pytest.fixture(scope='module')
def assembly():
    return prepare()

@pytest.fixture(scope='module')
def rotor_envelope():
    rotor=turbo_rotor()
    envelope=turbo_swept_envelope()
    return rotor,envelope,turbo_world(envelope)

def test_turbo_rotor_envelope_contains_rotor(rotor_envelope):
    rotor,envelope,_=rotor_envelope
    assert volume(rotor)-overlap(rotor,envelope)<.001

def test_turbo_rotor_static_clearance(assembly,rotor_envelope):
    fixed,_,_=assembly
    _,_,swept=rotor_envelope
    for name,q in fixed.items():
        assert overlap(swept,q)<=.001,name

@pytest.mark.parametrize('deg',range(0,721,15))
def test_turbo_rotor_moving_clearance(deg,assembly,rotor_envelope):
    _,templates,shaft=assembly
    _,_,swept=rotor_envelope
    for name,q in moving(templates,shaft,deg).items():
        if name!='turbo_rotor':
            assert overlap(swept,q)<=.001,(deg,name)

@pytest.mark.parametrize('phase',range(0,360,5))
def test_turbo_rotor_phase_containment(phase,rotor_envelope):
    rotor,_,swept=rotor_envelope
    q=placed(rotor,*turbo_pose(phase))
    assert volume(q)-overlap(q,swept)<.001

def test_turbo_rotor_independent_kinematics(assembly):
    assert turbo_advance(0,.25,120)==pytest.approx(180)
    assert turbo_advance(35,1,0)==35
    assert turbo_advance(0,.5,120)==pytest.approx(0)
    fixed,templates,shaft=assembly
    for deg in (0,15,720):
        transforms={}
        parts=moving(templates,shaft,deg,transforms)
        assert transforms['turbo_rotor']==turbo_pose(0)
        assert len(parts)+len(fixed) == AUDIT_INSTANCES

def test_turbo_gas_path():
    cavity,inlet,shaft,outlet=compressor_voids()
    assert overlap(cavity,inlet)>0
    assert overlap(cavity,outlet)>0
    assert overlap(cavity,shaft)>0
    housing=turbo_fixed_shapes()['turbo_compressor_housing']
    for q in (cavity,inlet,shaft,outlet):
        assert overlap(housing,turbo_world(q))<=.001

def test_turbo_step_roundtrip(tmp_path):
    for name,q in {**turbo_fixed_shapes(),'rotor':turbo_rotor()}.items():
        path=tmp_path/(name+'.step')
        cq.exporters.export(q,str(path))
        restored=cq.importers.importStep(str(path))
        assert restored.val().isValid(),name
        assert len(restored.solids().vals())==1
        # Use converged integration for curved trimmed surfaces on both sides.
        # Keep the original relative acceptance tolerance, not a looser one.
        precise=lambda part: sum(s.Volume(tol=1e-9) for s in part.solids().vals())
        assert precise(restored)==pytest.approx(precise(q),rel=1e-6),name


def test_turbine_neck_connectivity():
    from models.build import turbine_neck,exhaust_gas_voids
    neck=turbine_neck(True)
    collector,chamber,_=exhaust_gas_voids()[4:]
    assert overlap(neck,collector)>0
    assert overlap(neck,chamber)>0
    assert overlap(neck,exhaust_manifold_turbine_housing())<=.001

@pytest.mark.parametrize("side", (-1,1))
def test_turbine_outer_axial_rim(side):
    from models.build import turbine_center, box, exhaust_gas_voids, _rear_side
    x,y,z=turbine_center()
    r=TM['turbine_outer_radius']
    h=TM['turbine_axial_length']/2
    q=exhaust_manifold_turbine_housing()
    # Probe the side opposite the collector neck, outside the outlet bore.
    corner=box(.2,.2,.2,(x+side*(h-.15),y+r-.15,z))
    land=box(.2,.2,.2,(x+side*(h-.15),y+r-1.5,z))
    assert overlap(q,corner)<=.001
    assert overlap(q,land)==pytest.approx(volume(land),rel=1e-6)
    for void in exhaust_gas_voids():
        assert overlap(q,_rear_side(void))<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("sx", (-1,1))
@pytest.mark.parametrize("sz", (-1,1))
def test_turbine_neck_outer_transition(sx,sz):
    from models.build import turbine_center, turbine_neck, box, _rear_side
    x,y,z=turbine_center()
    ox,oy,oz=TM['turbine_neck_offset']
    w,l,h=TM['turbine_neck_outer']
    cx,cy,cz=x+ox,y-oy,z+oz
    # Probe the neck primitive directly: adjacent housing material can
    # legitimately occupy the same corner coordinates after union.
    corner=box(.2,1,.2,(cx+sx*(w/2-.15),cy,cz+sz*(h/2-.15)))
    land=box(.2,1,.2,(cx+sx*(w/2-2.5),cy,cz+sz*(h/2-.15)))
    neck=_rear_side(turbine_neck())
    assert overlap(neck,corner)<=.001
    assert overlap(neck,land)==pytest.approx(volume(land),rel=1e-6)
    assert volume(_rear_side(turbine_neck(True)))-overlap(neck,_rear_side(turbine_neck(True)))<=.001
    q=exhaust_manifold_turbine_housing()
    # The assembled passage stays open after all Boolean operations.
    assert overlap(q,_rear_side(turbine_neck(True)))<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("side", (-1,1))
def test_compressor_outer_rim(side):
    from models.build import box
    x=TM['turbo_compressor_x']
    h=TM['turbo_compressor_length']/2
    r=TM['turbo_compressor_radius']
    q=turbo_fixed_shapes()['turbo_compressor_housing']
    corner=turbo_world(box(.2,.2,.2,(x+side*(h-.15),r-.15,0)))
    land=turbo_world(box(.2,.2,.2,(x+side*(h-.15),r-1.5,0)))
    assert overlap(q,corner)<=.001
    assert overlap(q,land)==pytest.approx(volume(land),rel=1e-6)
    for void in compressor_voids():
        assert overlap(q,turbo_world(void))<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1
