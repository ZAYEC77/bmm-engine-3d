import pytest
import cadquery as cq
from models.build import (AM,HM,HEAD_Z,TM,cover_shapes,cover_roof_z,breather_points,
    breather_sweep,air_filter_to_turbo_duct,cylinder_head,egr_lumen,egr_centerline,
    egr_valve_and_pipe,cyl,box)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import overlap,volume,prepare,moving

def test_cover_mount_and_cap():
    p=cover_shapes();q=p['valve_cover'];cap=p['oil_filler_cap']
    for a,b in [(q,cylinder_head()),(q,cap)]:
        assert overlap(a,b)<=.001
        assert a.val().distance(b.val())==pytest.approx(0,abs=1e-6)
    x,y=AM['filler_xy']
    assert overlap(q,cyl(14,AM['filler_neck_height']+5,(x,y,cover_roof_z()+4)))<=.001

def test_breather_lumen_and_interfaces():
    p=cover_shapes();hose=p['crankcase_breather_hose'];duct=air_filter_to_turbo_duct()
    assert overlap(hose,breather_sweep(AM['breather_id']/2))<=.001
    for q in (p['valve_cover'],duct):
        assert overlap(q,hose)<=.001
        assert q.val().distance(hose.val())==pytest.approx(0,abs=1e-6)
    x,y,z=breather_points()[-1]
    assert overlap(duct,box(17,17,4,(x,y,z-1)))<=.001

def test_cover_egr_clearance():
    q=cover_shapes()['valve_cover']
    egr=egr_valve_and_pipe()
    assert overlap(q,egr)<=.001
    assert q.val().distance(egr.val())>0
    assert overlap(egr,egr_lumen(TM['egr_inner']))<=.001

@pytest.fixture(scope='module')
def assembly():
    return prepare()

@pytest.mark.parametrize('deg',[0,90,180,270,360,450,540,630,720])
def test_cover_moving_clearance(deg,assembly):
    fixed,templates,shaft=assembly
    parts=moving(templates,shaft,deg)
    assert len(fixed)+len(parts) == AUDIT_INSTANCES
    q=fixed['valve_cover']
    # Explicit positive clearance for both previously intersecting shafts.
    for name in ('camshaft','rocker_axis'):
        v=parts[name]
        assert overlap(q,v)<=.001,name
        assert q.val().distance(v.val())>0,name
    for name,v in parts.items():
        a=q.val().BoundingBox();b=v.val().BoundingBox()
        if a.xmax<=b.xmin or b.xmax<=a.xmin or a.ymax<=b.ymin or b.ymax<=a.ymin or a.zmax<=b.zmin or b.zmax<=a.zmin:
            continue
        assert overlap(q,v)<=.001,name

@pytest.mark.parametrize('name',['valve_cover','oil_filler_cap','oil_separator','vent_regulator','crankcase_breather_hose','air_filter_to_turbo_duct','egr_valve_and_pipe'])
def test_cover_step_roundtrip(tmp_path,name):
    q={**cover_shapes(),'air_filter_to_turbo_duct':air_filter_to_turbo_duct(),'egr_valve_and_pipe':egr_valve_and_pipe()}[name]
    assert q.val().isValid(),name
    assert len(q.solids().vals())==1,name
    path=tmp_path/(name+'.step')
    cq.exporters.export(q,str(path))
    v=cq.importers.importStep(str(path))
    assert v.val().isValid(),name
    assert len(v.solids().vals())==1,name
    a,b=volume(q),volume(v)
    if abs(a-b)>abs(a)*1e-6:
        precise=lambda part:sum(s.Volume(tol=1e-7) for s in part.solids().vals())
        a,b=precise(q),precise(v)
    assert b==pytest.approx(a,rel=1e-6)

def test_cover_rounded_roof_and_ribs():
    q=cover_shapes()['valve_cover']
    roof=cover_roof_z()
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    # The old square upper corner is now relieved; lower footprint retained.
    l,w=HM['head_length'],HM['head_width']
    assert overlap(q,box(1,1,1,(l/2-1,w/2-1,roof-1)))<=.001
    for x in AM['cover_reinforcement_rib_x']:
        probe=box(2,20,1,(x,0,roof+1))
        assert overlap(q,probe)==pytest.approx(volume(probe),rel=1e-6)
    assert overlap(q,cylinder_head())<=.001
    assert q.val().distance(cylinder_head().val())==pytest.approx(0,abs=1e-6)


def test_photo_order_and_vent_lands():
    from models.build import VENT_PADS
    parts=cover_shapes()
    roof=cover_roof_z()
    cap=parts['oil_filler_cap'].val().BoundingBox()
    assert (cap.center.x,cap.xlen)==pytest.approx((-132,68),abs=1e-5)
    assert VENT_PADS['oil_separator']==[-36,-6,48]
    assert VENT_PADS['vent_regulator']==[76,-10,38]
    for key,(x,y,r) in VENT_PADS.items():
        body=parts[key]
        assert body.val().isValid() and len(body.solids().vals())==1
        assert body.val().distance(parts['valve_cover'].val())<1e-6
        assert overlap(body,parts['valve_cover'])<=.001
        bore=cyl(r-6.5,8,(x,y,roof))
        assert overlap(parts['valve_cover'],bore)<=.001
        assert overlap(body,bore)<=.001


def test_regulator_to_breather_throat():
    parts=cover_shapes()
    roof=cover_roof_z()
    x,y=AM['breather_cover_xy']
    regulator=parts['vent_regulator']
    shell=parts['valve_cover']
    assert regulator.val().distance(shell.val())<1e-6
    # Span both sides of the moulded joint, from bowl to vertical bore.
    path=cyl(3,30,(x,y-15,roof+6),'y')
    for body in (regulator,shell):
        assert overlap(body,path)<=.001
    for side in (-1,1):
        wall=box(1,5,1,(x+side*6,30,roof+6))
        assert overlap(regulator,wall)+overlap(shell,wall)==pytest.approx(volume(wall),rel=1e-6)
    assert overlap(shell,cyl(8.9,16,(x,y,roof+7)))<=.001


def test_filler_seal_and_neck():
    x,y=AM['filler_xy']
    parts=cover_shapes()
    seal=parts['filler_seal']
    for key in ('valve_cover','oil_filler_cap'):
        assert overlap(parts[key],seal)<=.001
        assert parts[key].val().distance(seal.val())<1e-6
    assert overlap(parts['valve_cover'],cyl(19.95,16,(x,y,cover_roof_z()+3)))<=.001
