import pytest
import cadquery as cq
from models.build import (AM,TM,airbox_layout,air_filter_shapes,air_filter_duct_profile,
    turbo_compressor_housing,charge_shapes,intake_shapes,box,cyl,
    air_filter_bend_points,turbine_center,gas_flow_graph)
from expected_assembly import AUDIT_INSTANCES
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
    assert overlap(lower,box(48,4,38,(x-15,y-w/2,seam-h/2)))<=.001
    assert overlap(lid,cyl(29,4,(x-l/2,y,z),'x'))<=.001
    assert overlap(duct,air_filter_duct_profile(True))<=.001
    for q in (lid,turbo_compressor_housing()):
        assert overlap(q,duct)<=.001
        assert q.val().distance(duct.val())==pytest.approx(0,abs=1e-6)

def test_air_filter_packaging_and_bom():
    fixed,templates,shaft=prepare()
    assert len(fixed)+len(moving(templates,shaft,0)) == AUDIT_INSTANCES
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


def test_airbox_forward_layout_and_flow_route():
    x,y,z,_=airbox_layout()
    _,ty,tz=turbine_center()
    assert x>0 and y<0 and ty>0
    assert y+AM['airbox_size'][1]/2<0
    points=air_filter_bend_points()
    assert points[0][1]==ty and points[-1]==(x-AM['airbox_size'][0]/2,y,z)
    assert points[1][0]==points[2][0]
    graph=gas_flow_graph()
    edge=next(e for e in graph['edges'] if e['source']=='duct_in' and e['target']=='compressor_in')
    assert edge['points'][0]==list(points[-1])
    assert edge['points'][-1]==[100,ty,tz]
    assert len(edge['points'])>3


def test_airbox_moulded_lid_and_socket():
    from models.build import air_filter_lid
    lid = air_filter_lid()
    x, y, z, _ = airbox_layout()
    roof = z + AM['airbox_lid_height']/2
    for dy in (-51, 0, 51):
        assert overlap(lid, box(2, 20, 2, (x-53.5, y+dy, roof+2))) > 79
        assert overlap(lid, box(2, 20, 2, (x, y+dy, roof+2))) <= .001
    for side in (-1, 1):
        boss_y = y + side*(AM['airbox_size'][1]/2+2)
        assert overlap(lid, cyl(1.6, 1.5, (x, boss_y, roof+1.5))) <= .001
        assert overlap(lid, cyl(2, 6, (x, boss_y, roof-3))) > 75
        assert overlap(lid, cyl(1, 6, (x+5, boss_y, roof-3))) > 18


def test_airbox_fuel_canister_clearance():
    from models.build import air_filter_box, air_filter_lid, fuel_filter_housing
    fuel = fuel_filter_housing()
    for part in (air_filter_box(), air_filter_lid()):
        assert part.val().distance(fuel.val()) >= 1.99
