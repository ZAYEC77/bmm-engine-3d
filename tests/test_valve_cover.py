import pytest
import cadquery as cq
from models.build import (AM,HM,HEAD_Z,TM,cover_shapes,cover_roof_z,breather_points,
    breather_sweep,air_filter_to_turbo_duct,cylinder_head,egr_lumen,egr_centerline,
    egr_valve_and_pipe,cyl,box)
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
    assert len(fixed)+len(parts)==163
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

@pytest.mark.parametrize('name',['valve_cover','oil_filler_cap','crankcase_breather_hose','air_filter_to_turbo_duct','egr_valve_and_pipe'])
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
