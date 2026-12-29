import pytest
import cadquery as cq
from models.build import (TM,XS,HEAD_Z,box,cylinder_head,exhaust_shapes,
    exhaust_gas_voids,exhaust_head_ports,exhaust_manifold_gasket,
    exhaust_manifold_turbine_housing,gallery_head_voids,gallery_drain_void)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import overlap,volume,prepare,moving

def test_exhaust_solid_validity():
    for q in exhaust_shapes().values():
        assert q.val().isValid()
        assert len(q.solids().vals())==1
    fixed,templates,shaft=prepare()
    assert len(fixed)+len(moving(templates,shaft,0)) == AUDIT_INSTANCES

def test_exhaust_runner_connectivity():
    casting=exhaust_manifold_turbine_housing()
    runners=exhaust_gas_voids()
    collector,chamber,outlet=runners[4:]
    for q in runners:
        assert overlap(casting,q)<=.001
    for q in runners[:4]:
        assert overlap(q,collector)>0
    assert overlap(collector,chamber)>0
    assert overlap(chamber,outlet)>0
    assert outlet.val().BoundingBox().xmin<-TM['turbine_axial_length']/2

def test_exhaust_mount_and_gasket_fit():
    head=cylinder_head()
    gasket=exhaust_manifold_gasket()
    casting=exhaust_manifold_turbine_housing()
    for a,b in ((head,gasket),(gasket,casting),(head,casting)):
        assert overlap(a,b)<=.001
    assert head.val().distance(gasket.val())==pytest.approx(0,abs=1e-6)
    assert gasket.val().distance(casting.val())==pytest.approx(0,abs=1e-6)
    for q in exhaust_head_ports():
        assert overlap(gasket,q)<=.001

def test_exhaust_preserves_head_interfaces():
    head=cylinder_head()
    original=cylinder_head(exhaust=False)
    for q in exhaust_head_ports():
        assert overlap(original,q)>0
        assert overlap(head,q)<=.001
        for oil in [*gallery_head_voids(),gallery_drain_void()]:
            assert overlap(q,oil)<=.001
    assert head.val().isValid()
    assert len(head.solids().vals())==1

def test_exhaust_step_roundtrip(tmp_path):
    for name,q in {**exhaust_shapes(),'head':cylinder_head()}.items():
        path=tmp_path/(name+'.step')
        cq.exporters.export(q,str(path))
        restored=cq.importers.importStep(str(path))
        assert restored.val().isValid(),name
        assert len(restored.solids().vals())==1
        a,b=volume(q),volume(restored)
        if abs(a-b)>abs(a)*1e-6:
            precise=lambda part:sum(s.Volume(tol=1e-7) for s in part.solids().vals())
            a,b=precise(q),precise(restored)
        assert b==pytest.approx(a,rel=1e-6)


def test_collector_cast_profile_preserves_envelope_and_cavity():
    from models.build import exhaust_collector_casting_blank,collector_z,_rear_side
    center=(0,TM['collector_y'],collector_z())
    old=box(*TM['collector_outer'],center).edges('|X').fillet(5)
    new=exhaust_collector_casting_blank()
    assert new.val().isValid()
    assert len(new.solids().vals())==1
    assert volume(new)<volume(old)
    assert overlap(new,old)==pytest.approx(volume(new),rel=1e-6)
    for attr in ('xmin','xmax','ymin','ymax','zmin','zmax'):
        assert getattr(new.val().BoundingBox(),attr)==pytest.approx(getattr(old.val().BoundingBox(),attr),abs=1e-6)
    # Preserve at least 2 mm of material around the rectangular cavity.
    padded=box(*(v+4 for v in TM['collector_inner']),center)
    assert overlap(new,padded)==pytest.approx(volume(padded),rel=1e-6)
    for void in exhaust_gas_voids():
        assert overlap(exhaust_manifold_turbine_housing(),_rear_side(void))<=.001


def test_runner_cast_transitions():
    from models.build import (exhaust_runner_cast_transition,exhaust_port_xs,
        exhaust_runner,exhaust_collector_casting_blank,_rear_side)
    casting=exhaust_manifold_turbine_housing()
    for x in exhaust_port_xs():
        blend=exhaust_runner_cast_transition(x)
        runner=exhaust_runner(x,TM['runner_outer_radius'])
        assert blend.val().isValid()
        assert len(blend.solids().vals())==1
        assert overlap(blend,runner)>0
        assert overlap(blend,exhaust_collector_casting_blank())>0
        assert volume(blend)-overlap(blend,runner)>0
        assert overlap(casting,_rear_side(exhaust_runner(x,TM['runner_inner_radius'])))<=.001
