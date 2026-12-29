import pytest
import cadquery as cq
from models.build import (AM,CAM_Z,HM,tandem_fuel_shapes,tandem_pump_drive,
    tandem_drive_origin,tandem_mount_x,accessory_motion,fuel_line_sweep,
    fuel_line_points,camshaft,cylinder_head,cyl,charge_shapes,intake_shapes,air_filter_shapes)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import overlap,volume,placed,prepare,moving

def test_tandem_mount_and_cam_coupling():
    p=tandem_fuel_shapes()['tandem_pump_housing']
    h=cylinder_head()
    assert overlap(p,h)<=.001
    assert p.val().distance(h.val())==pytest.approx(0,abs=1e-6)
    loc,ratio=accessory_motion()['tandem_pump_drive']
    assert loc==tandem_drive_origin()
    assert ratio==-.5
    q=placed(tandem_pump_drive(),loc)
    c=placed(camshaft(),(0,0,CAM_Z))
    assert overlap(q,c)<=.001
    assert q.val().distance(c.val())==pytest.approx(0,abs=1e-6)
    assert overlap(q,p)<=.001
    assert overlap(c,p)<=.001

def test_fuel_line_ports_and_lumens():
    p=tandem_fuel_shapes()
    for feed,name in [(True,'fuel_supply_line'),(False,'fuel_return_line')]:
        q=p[name]
        assert overlap(q,fuel_line_sweep(feed,AM['fuel_line_id']/2))<=.001
        for v in (p['tandem_pump_housing'],p['fuel_filter_lid']):
            assert overlap(q,v)<=.001
            assert q.val().distance(v.val())==pytest.approx(0,abs=1e-6)
        start,end=fuel_line_points(feed)[0],fuel_line_points(feed)[-1]
        assert overlap(p['tandem_pump_housing'],cyl(2.9,4,start,'x'))<=.001
        assert overlap(p['fuel_filter_lid'],cyl(2.9,4,end))<=.001
    assert overlap(p['fuel_supply_line'],p['fuel_return_line'])<=.001

def test_fuel_packaging_and_bom():
    fixed,templates,shaft=prepare()
    assert len(fixed)+len(moving(templates,shaft,0)) == AUDIT_INSTANCES
    for name,q in tandem_fuel_shapes().items():
        for other,v in {**charge_shapes(),**intake_shapes(),**air_filter_shapes()}.items():
            assert overlap(q,v)<=.001,(name,other)

@pytest.mark.parametrize('name',['tandem_pump_housing','tandem_pump_drive','fuel_filter_housing','fuel_filter_lid','fuel_filter_element','fuel_filter_core','fuel_supply_line','fuel_return_line'])
def test_fuel_step_roundtrip(tmp_path,name):
    q={**tandem_fuel_shapes(),'tandem_pump_drive':tandem_pump_drive()}[name]
    assert q.val().isValid(),name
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


@pytest.mark.parametrize("sy,sz",[(-1,-1),(-1,1),(1,-1),(1,1)])
def test_tandem_housing_cast_corner_relief(sy,sz):
    from models.build import box
    q=tandem_fuel_shapes()['tandem_pump_housing']
    x=tandem_mount_x()+AM['tandem_length']/2
    y=AM['tandem_width']/2
    z=AM['tandem_height']/2
    def probe(dy,dz):
        return box(.4,.4,.4,(x,sy*(y-dy),CAM_Z+sz*(z-dz)))
    assert overlap(q,probe(.5,.5))<.001
    assert overlap(q,probe(1,7))>.063
    assert overlap(q,probe(7,1))>.063
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("y,z,bore,boss,outer",[
    (-AM['tandem_fuel_port_y'],CAM_Z+AM['tandem_fuel_port_z_offset'],
     AM['tandem_fuel_port_radius'],6,9),
    (AM['tandem_fuel_port_y'],CAM_Z+AM['tandem_fuel_port_z_offset'],
     AM['tandem_fuel_port_radius'],6,9),
    (0,CAM_Z+30,AM['tandem_vacuum_port_radius'],8,12),
])
def test_tandem_port_integral_boss(y,z,bore,boss,outer):
    q=tandem_fuel_shapes()['tandem_pump_housing']
    x=tandem_mount_x()+AM['tandem_length']
    def probe(depth,r):
        return cyl(.2,.2,(x-depth,y+r,z),'x')
    assert overlap(q,probe(.5,0))<.001
    assert overlap(q,probe(.5,(bore+boss)/2))>.024
    assert overlap(q,probe(.5,(boss+outer)/2))<.001
    assert overlap(q,probe(2.5,(boss+outer)/2))>.024
    assert overlap(q,probe(.5,outer+1))>.024
    assert overlap(q,cyl(bore-.1,14,(x-7,y,z),'x'))<.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("end",["lower","upper"])
def test_fuel_filter_canister_relief(end):
    from models.build import fuel_filter_center, fuel_filter_housing
    x,y,z=fuel_filter_center()
    h,r=AM['fuel_filter_height'],AM['fuel_filter_diameter']/2
    t=AM['fuel_filter_wall']
    station=z+(-h/2+12 if end=="lower" else h/2-18)
    q=fuel_filter_housing()
    def probe(radius,height):
        return cyl(.1,.2,(x+radius,y,height))
    assert overlap(q,probe(r-.3,station))<.001
    assert overlap(q,probe(r-1,station))>.006
    assert overlap(q,probe(r-.3,station+2.5))>.006
    assert overlap(q,probe(r-t-.3,station))<.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1

def test_fuel_filter_lower_rim_preserves_bottom_and_wall():
    from models.build import fuel_filter_center, fuel_filter_housing
    x,y,z=fuel_filter_center()
    h,r=AM['fuel_filter_height'],AM['fuel_filter_diameter']/2
    q=fuel_filter_housing()
    bottom=z-h/2
    assert overlap(q,cyl(.1,.2,(x+r-.2,y,bottom+.2)))<.001
    assert overlap(q,cyl(.1,.2,(x+r-2.5,y,bottom+.2)))>.006
    assert overlap(q,cyl(.1,.2,(x+r-.2,y,bottom+3)))>.006
    assert overlap(q,cyl(.1,.2,(x,y,bottom+1)))>.006


def test_fuel_filter_separate_components():
    from models.build import fuel_filter_center
    p=tandem_fuel_shapes()
    names=('fuel_filter_housing','fuel_filter_lid','fuel_filter_element','fuel_filter_core')
    for i,name in enumerate(names):
        for other in names[i+1:]:
            assert overlap(p[name],p[other])<=.001,(name,other)
    assert p[names[0]].val().distance(p[names[1]].val())==pytest.approx(0,abs=1e-6)
    assert p[names[2]].val().distance(p[names[3]].val())==pytest.approx(0,abs=1e-6)
    x,y,z=fuel_filter_center()
    h=AM['fuel_filter_element_height']
    r=AM['fuel_filter_element_inner_radius']
    assert overlap(p['fuel_filter_core'],cyl(r-2,h+2,(x,y,z)))<=.001
    assert overlap(p['fuel_filter_element'],cyl(r,h+2,(x,y,z)))<=.001
    for dx in (0,22):
        for side in (-1,1):
            assert overlap(p['fuel_filter_lid'],cyl(2.9,8,(x+dx,y+side*AM['tandem_fuel_port_y'],AM['fuel_filter_top'])))<=.001


@pytest.mark.parametrize("feed",[True,False])
def test_fuel_line_integral_end_collars(feed):
    from models.build import fuel_line
    q=fuel_line(feed)
    outer=AM['fuel_line_od']/2
    inner=AM['fuel_line_id']/2
    length=AM['fuel_line_collar_length']
    setback=AM['fuel_line_collar_setback']
    radius=outer+AM['fuel_line_collar_radial_height']/2
    pts=fuel_line_points(feed)
    for end,neighbor in ((pts[0],pts[1]),(pts[-1],pts[-2])):
        direction=(cq.Vector(*neighbor)-cq.Vector(*end)).normalized()
        axis='x' if abs(direction.x)>.99 else 'z'
        def probe(depth,r):
            center=cq.Vector(*end)+direction*depth+cq.Vector(0,r,0)
            return cyl(.15,.2,center.toTuple(),axis)
        assert overlap(q,probe(setback/2,radius))<.001
        assert overlap(q,probe(setback+length/2,radius))>.013
        assert overlap(q,probe(setback+length+1,radius))<.001
        assert overlap(q,probe(setback+length/2,inner-.5))<.001
    assert overlap(q,fuel_line_sweep(feed,inner))<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


def test_tandem_vacuum_barb_and_open_filter_nipples():
    from models.build import tandem_pump_housing, fuel_filter_lid
    pump = tandem_pump_housing()
    port = (tandem_mount_x()+AM['tandem_length']+9, 0, CAM_Z+30)
    assert overlap(pump, cyl(4.95, 19, port, 'x')) < .001
    assert overlap(pump, cyl(6.9, 12, port, 'x')) > 800
    lid = fuel_filter_lid()
    for side in (-1, 1):
        port = (AM['fuel_filter_x']+22, AM['fuel_filter_y']+side*AM['tandem_fuel_port_y'], AM['fuel_filter_top']+8)
        assert overlap(lid, cyl(2.95, 22, port)) < .001
        assert overlap(lid, cyl(4.9, 12, port)) > 500


@pytest.mark.parametrize("feed", [True, False])
def test_fuel_tracks_cross_to_timing_side(feed):
    from models.build import fuel_line_samples, fuel_line_wire, TANK_X, TANK_Y
    route = fuel_line_points(feed)
    samples = fuel_line_samples(feed)
    assert samples[0] == route[0] and samples[-1] == route[-1]
    assert route[0][0] > 0 > route[-1][0]
    assert TANK_X < 0 and AM['fuel_filter_y'] < TANK_Y
    wire = fuel_line_wire(feed)
    for i in range(0, len(samples), 8):
        assert samples[i] == pytest.approx(wire.positionAt(i/(len(samples)-1)).toTuple())
    # The two long spans run forward of the head.
    assert all(y < -80 for x,y,z in samples if abs(x) < 190)
