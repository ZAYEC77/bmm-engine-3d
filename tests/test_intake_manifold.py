import pytest
import cadquery as cq
from models.build import (TM,XS,cylinder_head,intake_shapes,intake_voids,
    intake_head_ports,intake_egr_port,exhaust_egr_port,egr_lumen,
    exhaust_manifold_turbine_housing,gallery_head_voids,gallery_drain_void,
    oil_filter_adapter)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import overlap,prepare,moving

def test_intake_solid_validity():
    for name,q in intake_shapes().items():
        assert q.val().isValid(),name
        assert len(q.solids().vals())==1,name
    fixed,templates,shaft=prepare()
    assert len(fixed)+len(moving(templates,shaft,0)) == AUDIT_INSTANCES

def test_intake_manifold_connectivity():
    q=intake_shapes()['intake_manifold']
    *runners,plenum,flap,egr=intake_voids()
    for r in runners:
        assert overlap(r,plenum)>0
        assert overlap(q,r)<=.001
    for v in (plenum,flap,egr):
        assert overlap(q,v)<=.001
    assert overlap(plenum,flap)>0
    assert overlap(plenum,egr)>0

def test_intake_mounting_fit():
    p=intake_shapes()
    head=cylinder_head()
    for a,b in [(head,p['intake_manifold_gasket']),
        (p['intake_manifold_gasket'],p['intake_manifold']),
        (p['intake_manifold'],p['egr_valve_and_pipe']),
        (p['egr_valve_and_pipe'],p['intake_flap_housing'])]:
        assert overlap(a,b)<=.001
        assert a.val().distance(b.val())==pytest.approx(0,abs=1e-6)
    for q in p.values():
        assert overlap(q,oil_filter_adapter())<=.001

def test_intake_flap_clearance():
    p=intake_shapes()
    assert overlap(p['intake_flap_housing'],p['intake_flap_disc'])<=.001

def test_egr_endpoints():
    p=intake_shapes()
    tube=p['egr_valve_and_pipe']
    lumen=egr_lumen(TM['egr_inner'])
    assert overlap(tube,lumen)<=.001
    for housing in (p['intake_manifold'],exhaust_manifold_turbine_housing()):
        assert overlap(tube,housing)<=.001
        assert tube.val().distance(housing.val())==pytest.approx(0,abs=1e-6)
    assert overlap(p['intake_manifold'],intake_egr_port())<=.001
    from models.build import _rear_side
    assert overlap(exhaust_manifold_turbine_housing(),_rear_side(exhaust_egr_port()))>1

def test_intake_preserves_head_interfaces():
    q=cylinder_head()
    original=cylinder_head(intake=False)
    for v in intake_head_ports():
        assert overlap(original,v)>0
        assert overlap(q,v)<=.001
        for oil in [*gallery_head_voids(),gallery_drain_void()]:
            assert overlap(v,oil)<=.001
    assert q.val().isValid()

def test_intake_step_roundtrip(tmp_path):
    for name,q in {**intake_shapes(),'head':cylinder_head(),'exhaust':exhaust_manifold_turbine_housing()}.items():
        path=tmp_path/(name+'.step')
        cq.exporters.export(q,str(path))
        restored=cq.importers.importStep(str(path))
        assert restored.val().isValid(),name
        assert len(restored.solids().vals())==1
        precise=lambda part: sum(s.Volume(tol=1e-9) for s in part.solids().vals())
        assert precise(restored)==pytest.approx(precise(q),rel=1e-6),name


@pytest.mark.parametrize("index",range(3))
def test_intake_mount_bolt_interface(index):
    from models.build import (intake_mount_bolt,intake_mount_xs,intake_mount_hole,
        intake_port_z,cyl)
    p=intake_shapes()
    q=intake_mount_bolt(index)
    x=intake_mount_xs()[index]
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    for name,v in p.items():
        if name!=f'intake_mount_bolt_{index}':
            assert overlap(q,v)<=.001,name
    assert overlap(q,cylinder_head())<=.001
    assert q.val().distance(p['intake_manifold'].val())==pytest.approx(0,abs=1e-6)
    assert overlap(intake_mount_hole(x),cylinder_head())<=.001
    for v in intake_head_ports()+list(gallery_head_voids())+[gallery_drain_void()]:
        assert overlap(intake_mount_hole(x),v)<=.001
    assert overlap(cylinder_head(),cyl(1,1,(x,60,intake_port_z()),'y'))>1
