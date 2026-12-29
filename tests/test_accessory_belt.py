import math
import pytest
import cadquery as cq
from models.build import (AM,accessory_belt_layout,accessory_belt,accessory_motion,
    accessory_fixed_shapes,accessory_unit_moving_shapes,accessory_shapes,
    damper_groove_centers,belt_wire)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import overlap,volume,placed,prepare,moving

def test_accessory_path_closure_and_tangency():
    path=accessory_belt_layout()
    assert path.length>0
    for i,a in enumerate(path.segments):
        b=path.segments[(i+1)%len(path.segments)]
        p,t,_=a.sample(a.length);q,u,_=b.sample(0)
        assert math.dist(p,q)<1e-8
        assert math.dist(t,u)<1e-8
    assert path.segments[6].radius<0

def test_accessory_belt_ribs_and_width():
    q=accessory_belt()
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert q.val().BoundingBox().xlen==pytest.approx(23,abs=1e-5)
    assert AM['belt_rib_tip_offset']-AM['belt_outer_offset']==pytest.approx(4.5)
    path=accessory_belt_layout()
    centers=damper_groove_centers()
    assert len(centers)==6
    assert all(b-a==pytest.approx(3.56) for a,b in zip(centers,centers[1:]))
    for x in centers:
        for delta,expected in [(0,True),(1.78,False)]:
            xx=AM['damper_x']+x+delta-.05
            probe=cq.Workplane('XY').newObject([cq.Solid.extrudeLinear(
                belt_wire(path,0,xx),[belt_wire(path,.25,xx)],cq.Vector(.1,0,0))])
            probe=cq.Workplane('XY').newObject([p.mirror('XZ',(0,0,0)) for p in probe.vals()])
            assert (overlap(q,probe)>.001)==expected

def test_accessory_signed_speed_ratios():
    path=accessory_belt_layout()
    m=accessory_motion()
    for name,i in [('ac_compressor_pulley',2),('alternator_pulley',4),('accessory_tensioner_roller',6)]:
        assert m[name][1]*path.segments[i].radius==pytest.approx(-path.segments[0].radius)
    assert m['accessory_tensioner_roller'][1]>0

def test_accessory_tensioner_mount_and_clearance():
    fixed=accessory_fixed_shapes()
    arm=fixed['accessory_tensioner_arm'];belt=fixed['accessory_belt']
    bracket=fixed['accessory_mount_bracket']
    loc,_=accessory_motion()['accessory_tensioner_roller']
    roller=placed(accessory_unit_moving_shapes()['accessory_tensioner_roller'],loc)
    assert overlap(arm,bracket)<=.001
    assert arm.val().distance(bracket.val())==pytest.approx(0,abs=1e-6)
    sleeve=placed(accessory_unit_moving_shapes()['accessory_tensioner_inner_sleeve'],loc)
    assert overlap(arm,sleeve)<=.001
    assert arm.val().distance(sleeve.val())==pytest.approx(0,abs=1e-6)
    assert arm.val().distance(roller.val())>.2
    assert overlap(arm,roller)<=.001
    assert overlap(belt,roller)<=.001
    assert belt.val().distance(roller.val())==pytest.approx(.15,abs=1e-5)

def test_accessory_belt_pulley_clearance_and_bom():
    fixed,templates,shaft=prepare()
    parts=moving(templates,shaft,0)
    assert len(fixed)+len(parts) == AUDIT_INSTANCES
    belt=fixed['accessory_belt']
    for name in ['accessory_crank_damper_ring','alternator_pulley','ac_compressor_pulley']:
        q=parts[name]
        assert overlap(belt,q)<=.001,name
        assert 0<q.val().distance(belt.val())<.5,name

@pytest.mark.parametrize('name',['accessory_tensioner_arm','accessory_tensioner_roller','accessory_belt'])
def test_accessory_belt_step_roundtrip(tmp_path,name):
    q={**accessory_fixed_shapes(),**accessory_unit_moving_shapes()}[name]
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    path=tmp_path/(name+'.step')
    cq.exporters.export(q,str(path))
    v=cq.importers.importStep(str(path))
    assert v.val().isValid()
    assert len(v.solids().vals())==1
    a,b=volume(q),volume(v)
    if abs(a-b)>abs(a)*1e-6:
        precise=lambda part:sum(s.Volume(tol=1e-7) for s in part.solids().vals())
        a,b=precise(q),precise(v)
    assert b==pytest.approx(a,rel=1e-6)
