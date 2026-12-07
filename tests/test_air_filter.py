import pytest
import cadquery as cq
from models.build import (AM,TM,airbox_layout,air_filter_shapes,air_filter_duct_profile,
    turbo_compressor_housing,charge_shapes,intake_shapes,box,cyl)
from models.collision_audit import overlap,volume,prepare,moving

def test_air_filter_mount_and_seal():
    p=air_filter_shapes()
    lower,lid,element=(p[k] for k in ('air_filter_box','air_filter_lid','air_filter_element'))
    for a,b in ((lower,lid),(lower,element),(lid,element)):
        assert overlap(a,b)<=.001
        assert a.val().distance(b.val())==pytest.approx(0,abs=1e-6)
    x,y,z,seam=airbox_layout()
    l,w,h=AM['airbox_size'];t=AM['airbox_wall']
    seal=box(l-2*t,w-2*t,1,(x,y,seam-1))
    assert volume(seal.intersect(element))==pytest.approx(volume(seal),rel=1e-6)

def test_air_filter_open_ports_and_duct():
    p=air_filter_shapes()
    x,y,z,seam=airbox_layout()
    l,w,h=AM['airbox_size']
    lower,lid,duct=(p[k] for k in ('air_filter_box','air_filter_lid','air_filter_to_turbo_duct'))
    assert overlap(lower,box(4,48,38,(x+l/2,y,seam-h/2)))<=.001
    assert overlap(lid,cyl(29,4,(x-l/2,y,z),'x'))<=.001
    assert overlap(duct,air_filter_duct_profile(True))<=.001
    for q in (lid,turbo_compressor_housing()):
        assert overlap(q,duct)<=.001
        assert q.val().distance(duct.val())==pytest.approx(0,abs=1e-6)

def test_air_filter_packaging_and_bom():
    fixed,templates,shaft=prepare()
    assert len(fixed)+len(moving(templates,shaft,0))==160
    for name,q in air_filter_shapes().items():
        for other,v in {**charge_shapes(),**intake_shapes()}.items():
            assert overlap(q,v)<=.001,(name,other)

@pytest.mark.parametrize('name',['air_filter_box','air_filter_lid','air_filter_element','air_filter_to_turbo_duct'])
def test_air_filter_step_roundtrip(tmp_path,name):
    q=air_filter_shapes()[name]
    assert q.val().isValid(),name
    assert len(q.solids().vals())==1
    path=tmp_path/(name+'.step')
    cq.exporters.export(q,str(path))
    v=cq.importers.importStep(str(path))
    assert v.val().isValid()
    assert len(v.solids().vals())==1
    assert volume(v)==pytest.approx(volume(q),rel=1e-6)
