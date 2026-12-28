import pytest
import cadquery as cq
from models.build import (TM,turbo_service_shapes,turbo_oil_points,turbo_oil_sweep,
    turbo_block_return_void,turbo_center_housing,oil_sump,block,
    exhaust_manifold_turbine_housing,gas_flow_graph,turbine_center)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import overlap,volume,prepare,moving

def test_turbo_oil_ports_and_lumens():
    p=turbo_service_shapes()
    for feed,name in [(True,'turbo_oil_feed_line'),(False,'turbo_oil_return_line')]:
        q=p[name]
        prefix='turbo_oil_feed' if feed else 'turbo_oil_return'
        assert overlap(q,turbo_oil_sweep(feed,TM[prefix+'_id']/2))<=.001
        assert overlap(q,turbo_center_housing())<=.001
        assert q.val().distance(turbo_center_housing().val())==pytest.approx(0,abs=1e-6)
    q=p['turbo_oil_return_line']
    assert overlap(q,oil_sump())<=.001
    assert q.val().distance(oil_sump().val())>0
    assert q.val().distance(block().val())==pytest.approx(0,abs=1e-6)
    assert overlap(q,block())<=.001
    assert overlap(turbo_block_return_void(),block())<=.001

def test_turbo_support_fit():
    q=turbo_service_shapes()['turbo_support']
    for v in (block(),exhaust_manifold_turbine_housing()):
        assert overlap(q,v)<=.001
        assert q.val().distance(v.val())==pytest.approx(0,abs=1e-6)

def test_gas_graph_reachability():
    g=gas_flow_graph()
    adj={n:set() for n in g['nodes']}
    for e in g['edges']:
        assert e['points'][0]==g['nodes'][e['source']]
        assert e['points'][-1]==g['nodes'][e['target']]
        adj[e['source']].add(e['target'])
    seen=set();todo=['ambient']
    while todo:
        n=todo.pop()
        if n not in seen:
            seen.add(n);todo.extend(adj[n]-seen)
    assert seen==set(adj)
    assert 'dpf_interface' in seen
    assert sum(n.startswith('intake_') for n in seen)==4
    assert sum(n.startswith('core_in_') for n in seen)==15
    assert 'plenum' in adj['egr_out']
    assert any(e['physical'] for e in g['edges'])
    assert any(not e['physical'] for e in g['edges'])

def test_turbo_service_bom():
    fixed,templates,shaft=prepare()
    assert len(fixed)+len(moving(templates,shaft,0)) == AUDIT_INSTANCES
    assert not set(gas_flow_graph()['nodes']) & set(fixed)
    assert turbine_center()[1]==195

@pytest.mark.parametrize('name',['turbo_oil_feed_line','turbo_oil_return_line','turbo_support'])
def test_turbo_service_step_roundtrip(tmp_path,name):
    q=turbo_service_shapes()[name]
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


def test_gas_graph_separates_intake_and_exhaust_at_chamber():
    g=gas_flow_graph()
    for i in range(4):
        local=[e for e in g['edges'] if e.get('cylinder')==i]
        assert len(local)==6
        assert all(e['kind']==('cold' if e['valve']=='intake' else 'exhaust') for e in local)
        chamber=f'chamber_{i}'
        assert [(e['kind'],e['valve']) for e in local if e['target']==chamber]==[('cold','intake')]
        assert [(e['kind'],e['valve']) for e in local if e['source']==chamber]==[('exhaust','exhaust')]
        assert not any(e['source']==f'intake_{i}' and e['target']==f'exhaust_{i}' for e in g['edges'])


@pytest.mark.parametrize("side", (-1,1))
def test_egr_collar_profile_and_lumen(side):
    from models.build import (egr_valve_and_pipe, egr_lumen, egr_centerline,
                              _rear_side, box)
    p=egr_centerline().positionAt(.5)
    x,y,z=p.x,-p.y,p.z
    q=egr_valve_and_pipe()
    # Inspect the unmodified side opposite the new lateral inlet.
    corner=box(.2,.2,.2,(x-15.85,y,z+side*3.85))
    land=box(.2,.2,.2,(x-14.5,y,z+side*3.85))
    assert overlap(q,corner)<=.001
    assert overlap(q,land)==pytest.approx(volume(land),rel=1e-6)
    assert overlap(q,_rear_side(egr_lumen(TM['egr_inner'])))<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("side", (-1,1))
def test_turbo_support_rounded_mounting_pads(side):
    from models.build import box, collector_z
    q=turbo_service_shapes()['turbo_support']
    z=collector_z()-TM['collector_outer'][2]/2
    # Both probes lie wholly within the original pad bounds.
    lower_corner=box(.2,.5,.2,(-110+side*5.85,95.5,60.15))
    lower_land=box(1,.5,1,(-110+side*3,95.5,65))
    upper_corner=box(.2,.2,.5,(-110+side*5.85,121.85,z-.5))
    upper_land=box(1,1,.5,(-110+side*3,113.5,z-.5))
    for corner in (lower_corner,upper_corner):
        assert overlap(q,corner)<=.001
    for land in (lower_land,upper_land):
        assert overlap(q,land)==pytest.approx(volume(land),rel=1e-6)
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("side",[-1,1])
def test_egr_end_chamfer_preserves_seating_land(side):
    from models.build import egr_valve_and_pipe,egr_centerline,egr_lumen,_rear_side,cyl
    p=egr_centerline().positionAt(0 if side==1 else 1)
    x,y,z=p.x,-p.y,p.z
    r=TM['egr_outer']
    q=egr_valve_and_pipe()
    def probe(depth,radial):
        return cyl(.05,.1,(x+radial,y,z+side*depth))
    assert overlap(q,probe(.1,r-.1))<.0001
    assert overlap(q,probe(.8,r-.1))>.0007
    assert overlap(q,probe(.1,r-1))>.0007
    assert overlap(q,_rear_side(egr_lumen(TM['egr_inner'])))<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("side",[-1,1])
def test_egr_poppet_chamber_and_collar_flats(side):
    from models.build import egr_valve_and_pipe,egr_centerline,cyl,box
    p=egr_centerline().positionAt(.5)
    x,y,z=p.x,-p.y,p.z
    q=egr_valve_and_pipe()
    rc=TM['egr_chamber_radius']
    half=TM['egr_chamber_half_height']
    assert overlap(q,cyl(.2,.2,(x+rc-1,y,z)))<.001
    assert overlap(q,cyl(.2,.2,(x+rc+1,y,z)))>.024
    # Both X-side seat probes are now clear of the +Y inlet.
    assert overlap(q,cyl(.2,.2,(x-rc+1,y,z+side*(half+1.2))))>.024
    assert overlap(q,cyl(.2,.2,(x+rc-1,y,z+side*(half+1.2))))>.024
    # Sample the machined flats away from the new inlet axis.
    assert overlap(q,box(.2,.2,.2,(x+TM['egr_return_outer']+.8,y+side*15,z)))<.001
    assert overlap(q,box(.2,.2,.2,(x+TM['egr_return_outer']+.8,y+side*14,z)))>.007
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("fraction",[-.5,-.25,0,.25,.5])
def test_egr_poppet_demo_travel(fraction):
    from models.build import egr_poppet,egr_valve_and_pipe,intake_shapes
    q=egr_poppet().translate((0,0,fraction*TM['egr_demo_travel']))
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    import math
    from models.build import egr_axes
    parts=intake_shapes()
    angle=-math.degrees(math.asin(fraction*TM['egr_demo_travel']/6))
    prev=None
    for i,((x,z,r),ratio) in enumerate(zip(egr_axes(),(-1.5,1,-1.5,1))):
        key=f'egr_gear_{i}'
        gear=parts[key].rotate((x,0,z),(x,1,z),angle*ratio)
        assert gear.val().isValid()
        for other in ('egr_gear_case','egr_position_sensor','egr_motor_housing','egr_valve_and_pipe'):
            assert overlap(gear,parts[other])<=.001,(key,other)
        if prev is not None:
            assert overlap(gear,prev)<=.001
        parts[key]=prev=gear
    assert prev.val().distance(q.val())<1e-5
    for name,v in parts.items():
        if name!='egr_poppet':
            assert overlap(q,v)<=.001,name
    assert overlap(q,exhaust_manifold_turbine_housing())<=.001


def test_egr_cooler_isolated_passages():
    from models.build import egr_cooler,egr_cooler_center,egr_cooler_tube_axes,cyl
    q=egr_cooler()
    x,y,z=egr_cooler_center()
    l,r=TM['egr_cooler_length'],TM['egr_cooler_radius']
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    for ty,tz,ro,ri in egr_cooler_tube_axes():
        assert overlap(q,cyl(ri-.1,l-10,(x,ty,tz),'x'))<=.001
        assert overlap(q,cyl(.2,2,(x,ty+ri+.5,tz),'x'))>.24
    assert overlap(q,cyl(2,l-22,(x,y,z),'x'))<=.001
    for side in (-1,1):
        assert overlap(q,cyl(2.9,5,(x+side*25,y+r-1,z),'y'))<=.001
        # Check the full-width internal header before the outlet taper.
        assert overlap(q,cyl(TM['egr_inner']-.1,3,(x+side*(l/2-1.5),y,z),'x'))<=.001
        # Header/coolant partition remains solid outside the tube bores.
        assert overlap(q,cyl(.2,1,(x+side*(l/2-8.5),y,z),'x'))>.12


@pytest.mark.parametrize("side",[-1,1])
def test_egr_coolant_hose_interfaces(side):
    from models.build import egr_cooler,egr_coolant_hose,egr_coolant_sweep,egr_coolant_points,cyl
    q=egr_coolant_hose(side)
    cooler=egr_cooler()
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,egr_coolant_sweep(side,TM['egr_coolant_id']/2))<=.001
    assert overlap(q,cooler)<=.001
    assert q.val().distance(cooler.val())==pytest.approx(0,abs=1e-6)
    assert overlap(cooler,cyl(2.9,4,egr_coolant_points(side)[0],'y'))<=.001
    assert overlap(q,egr_coolant_hose(-side))<=.001


def test_egr_graph_uses_cooler_without_direct_shortcut():
    from models.build import egr_cooler,egr_cooler_center,egr_cooler_tube_axes,cyl
    graph=gas_flow_graph()
    edges={(e['source'],e['target']):e for e in graph['edges']}
    assert ('collector','egr_in') not in edges
    assert edges['collector','egr_collector_port']['physical']
    assert edges['egr_collector_port','egr_cooler_in']['physical']
    assert edges['egr_cooler_out','egr_return_port']['physical']
    assert not edges['egr_return_port','egr_in']['physical']
    assert not edges['egr_in','egr_out']['physical']
    x,y,z=egr_cooler_center()
    half=TM['egr_cooler_length']/2
    q=egr_cooler()
    for i,(ty,tz,ro,ri) in enumerate(egr_cooler_tube_axes()):
        a,b=f'egr_tube_in_{i}',f'egr_tube_out_{i}'
        assert ('egr_cooler_in',a) in edges and (b,'egr_cooler_out') in edges
        e=edges[a,b]
        assert e['physical']
        assert e['points']==[[x-half+5,ty,tz],[x+half-5,ty,tz]]
        assert overlap(q,cyl(ri-.1,2*half-10,(x,ty,tz),'x'))<=.001

@pytest.mark.parametrize("side",[-1,1])
def test_egr_gas_spigot_lumen_and_wall(side):
    from models.build import egr_cooler,egr_cooler_center,cyl
    q=egr_cooler()
    x,y,z=egr_cooler_center()
    half=TM['egr_cooler_length']/2
    ext=TM['egr_gas_spigot_length']
    px=x+side*(half+ext/2)
    if side == -1:
        assert overlap(q,cyl(TM['egr_inner']-.1,ext,(px,y,z),'x'))<=.001
        assert overlap(q,cyl(.2,1,(px,y+9,z),'x'))>.12
    else:
        face=x+half
        # Verify the entire tapered bore, not only the minimum aperture.
        probe=cq.Workplane(obj=cq.Solid.makeCone(
            TM['egr_inner']-.1,TM['egr_return_inner']-.1,ext,
            cq.Vector(face,y,z),cq.Vector(1,0,0)))
        assert overlap(q,probe)<=.001
        for f in (.2,.5,.8):
            ri=TM['egr_inner']*(1-f)+TM['egr_return_inner']*f
            ro=TM['egr_outer']*(1-f)+TM['egr_return_outer']*f
            assert overlap(q,cyl(.1,.1,(face+ext*f,y+(ri+ro)/2,z),'x'))>.003
    assert q.val().isValid()
    assert len(q.solids().vals())==1


def test_egr_collector_takeoff_lumen_and_seating_land():
    from models.build import egr_collector_takeoff_origin,exhaust_manifold_turbine_housing,cyl
    x,y,z=egr_collector_takeoff_origin()
    q=exhaust_manifold_turbine_housing()
    r=TM['egr_inner']
    assert overlap(q,cyl(r-.1,8,(x+3,y,z),'x'))<=.001
    assert overlap(q,cyl(.2,1,(x+2,y+r+2,z),'x'))>.12
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    edge=next(e for e in gas_flow_graph()['edges'] if e['target']=='egr_collector_port')
    assert edge['physical']
    assert edge['points'][-1]==list((x,y,z))


def test_egr_feed_pipe_interfaces_and_lumen():
    from models.build import egr_feed_pipe,egr_feed_sweep,egr_feed_points,egr_cooler
    q=egr_feed_pipe()
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,egr_feed_sweep(TM['egr_inner']))<=.001
    for v in (exhaust_manifold_turbine_housing(),egr_cooler()):
        assert overlap(q,v)<=.001
        assert q.val().distance(v.val())==pytest.approx(1,abs=1e-6)
    e=next(e for e in gas_flow_graph()['edges'] if e['source']=='egr_collector_port')
    assert e['physical']
    assert e['points'][0]==list(egr_feed_points()[0])
    assert e['points'][-1]==list(egr_feed_points()[-1])


def test_egr_return_pipe_lumen_and_valve_interface():
    from models.build import egr_return_pipe,egr_return_sweep,egr_return_points,egr_valve_and_pipe
    q=egr_return_pipe()
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,egr_return_sweep(TM['egr_return_inner']))<=.001
    v=egr_valve_and_pipe()
    assert overlap(q,v)<=.001
    assert q.val().distance(v.val())==pytest.approx(0,abs=1e-6)
    e=next(e for e in gas_flow_graph()['edges'] if e['source']=='egr_cooler_out')
    assert e['physical']
    assert e['points'][0]==list(egr_return_points()[0])
    assert e['points'][-1]==list(egr_return_points()[-1])


@pytest.mark.parametrize("angle",[0,15,30,45,60,75,90])
def test_egr_bypass_flap_clearance(angle):
    from models.build import egr_bypass_flap,egr_bypass_pivot,egr_cooler
    x,y,z=egr_bypass_pivot()
    q=egr_bypass_flap().rotate((x,y,z),(x,y,z+1),angle)
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,egr_cooler())<=.001


def test_egr_bypass_guide_isolated_bore():
    from models.build import egr_bypass_pivot,egr_bypass_guide_limits,egr_cooler,cyl
    x,y,z=egr_bypass_pivot()
    lo,hi=egr_bypass_guide_limits()
    q=egr_cooler()
    bore=TM['egr_bypass_guide_bore']
    assert overlap(q,cyl(bore-.05,hi-lo,(x,y,(lo+hi)/2),'z'))<=.001
    # A radial wall probe in the former water cavity must be solid.
    assert overlap(q,cyl(.15,.5,(x+1.6,y,lo+2),'z'))>.03
    assert q.val().isValid()
    assert len(q.solids().vals())==1


def test_egr_cooler_return_reducer_interface():
    from models.build import egr_cooler,egr_return_pipe,egr_return_points,cyl
    cooler=egr_cooler()
    pipe=egr_return_pipe()
    x,y,z=egr_return_points()[0]
    assert cooler.val().isValid()
    assert len(cooler.solids().vals())==1
    assert overlap(cooler,pipe)<=.001
    assert cooler.val().distance(pipe.val())==pytest.approx(1,abs=1e-6)
    assert overlap(cooler,cyl(TM['egr_return_inner']-.05,1,(x-.5,y,z),'x'))<=.001
    assert overlap(cooler,cyl(.15,.2,(x-.2,y+(TM['egr_return_inner']+TM['egr_return_outer'])/2,z),'x'))>.005
    assert overlap(cooler,cyl(.15,.2,(x-.2,y+TM['egr_return_outer']+1,z),'x'))<=.001


def test_egr_return_pipe_clears_turbo_air_duct():
    from models.build import egr_return_pipe,air_filter_to_turbo_duct
    assert overlap(egr_return_pipe(),air_filter_to_turbo_duct())<=.001


def test_egr_lateral_inlet_preserves_open_bore_and_opposite_seat():
    from models.build import egr_valve_and_pipe,egr_centerline,cyl
    p=egr_centerline().positionAt(0)
    x,y,z=p.x,-p.y,p.z+TM['egr_return_inlet_height']
    q=egr_valve_and_pipe()
    end=y+TM['egr_return_boss_end_offset']
    start=y+13
    assert overlap(q,cyl(TM['egr_return_inner']-.1,end-start,(x,(start+end)/2,z),'y'))<=.001
    # The smaller drilling crosses the counterbore below the poppet.
    assert overlap(q,cyl(2.3,11,(x,y+9,p.z+3),'y'))<=.001
    assert overlap(q,cyl(.2,.2,(x,y+14,p.z+3)))<=.001
    assert overlap(q,cyl(.2,.2,(x,y-TM['egr_chamber_radius']+1,p.z+3)))>.024
    assert overlap(q,cyl(.2,.2,(x,y-TM['egr_chamber_radius']-1,z)))>.024


def test_egr_feed_and_turbo_oil_feed_envelopes_are_disjoint():
    from models.build import egr_feed_sweep
    # Full outer envelopes, not just hollow walls: forbid a pipe through
    # another pipe's lumen even if their solid material does not overlap.
    assert overlap(egr_feed_sweep(TM['egr_outer']),
                   turbo_oil_sweep(True,TM['turbo_oil_feed_od']/2))<=.001


@pytest.mark.parametrize('name',['intake_flap_housing','intake_flap_disc','turbo_oil_return_line'])
def test_egr_return_clearance_regression(name):
    from models.build import egr_return_sweep,intake_shapes
    q={**intake_shapes(),**turbo_service_shapes()}[name]
    if name=='turbo_oil_return_line':
        q=turbo_oil_sweep(False,TM['turbo_oil_return_od']/2)
    assert overlap(egr_return_sweep(3),q)<=.001,name


def test_egr_return_route_bends_have_positive_clearance():
    from models.build import egr_return_points
    pts=[cq.Vector(*p) for p in egr_return_points()]
    r=TM['egr_return_bend']
    assert r>3
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        assert (b-a).Length>r*(1 if i in (0,len(pts)-2) else 2)



@pytest.mark.parametrize("angle",[0,15,30,45,60,75,90])
def test_egr_bypass_lever_fits_shaft_and_clears_cooler(angle):
    from models.build import egr_bypass_lever,egr_bypass_lever_center,egr_bypass_flap,egr_bypass_pivot,egr_cooler,cyl
    q=egr_bypass_lever()
    x,y,z=egr_bypass_lever_center()
    t=TM['egr_bypass_lever_thickness']
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,cyl(.7,t,(x,y,z)))<=.001
    assert overlap(q,cyl(1,t,(x+TM['egr_bypass_lever_length'],y,z)))<=.001
    a,b,c=egr_bypass_pivot()
    q=q.rotate((a,b,c),(a,b,c+1),angle)
    shaft=egr_bypass_flap().rotate((a,b,c),(a,b,c+1),angle)
    assert overlap(q,shaft)<=.001
    assert q.val().distance(shaft.val())==pytest.approx(0,abs=1e-6)
    assert overlap(q,egr_cooler())<=.001


def test_egr_bypass_actuator_housing_interfaces():
    from models.build import egr_bypass_actuator_housing,egr_bypass_actuator_center,egr_cooler,cyl
    q=egr_bypass_actuator_housing()
    x,y,z=egr_bypass_actuator_center()
    r=TM['egr_bypass_actuator_radius']
    h=TM['egr_bypass_actuator_length']
    t=TM['egr_bypass_actuator_wall']
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,cyl(r-t-.1,h-2*t-.1,(x,y,z),'x'))<=.001
    assert overlap(q,cyl(1.3,t,(x-h/2+t/2,y,z),'x'))<=.001
    assert overlap(q,cyl(.7,t+3,(x+h/2+1,y,z),'x'))<=.001
    assert overlap(q,egr_cooler())<=.001
    assert q.val().distance(egr_cooler().val())==pytest.approx(0,abs=1e-6)

@pytest.mark.parametrize("angle",[0,15,30,45,60,75,90])
def test_egr_bypass_actuator_clears_lever(angle):
    from models.build import egr_bypass_actuator_housing,egr_bypass_lever,egr_bypass_pivot
    x,y,z=egr_bypass_pivot()
    q=egr_bypass_lever().rotate((x,y,z),(x,y,z+1),angle)
    assert overlap(q,egr_bypass_actuator_housing())<=.001


@pytest.mark.parametrize("fraction",[-.5,-.25,0,.25,.5])
def test_egr_bypass_axial_internals_clearance(fraction):
    from models.build import (egr_bypass_actuator_housing,egr_bypass_diaphragm,
        egr_bypass_actuator_rod,egr_bypass_lever,egr_bypass_pivot,egr_cooler)
    shift=(fraction*TM['egr_bypass_rod_demo_travel'],0,0)
    membrane=egr_bypass_diaphragm().translate(shift)
    rod=egr_bypass_actuator_rod().translate(shift)
    housing=egr_bypass_actuator_housing()
    for q in (membrane,rod):
        assert q.val().isValid()
        assert len(q.solids().vals())==1
        assert overlap(q,housing)<=.001
        assert overlap(q,egr_cooler())<=.001
    assert overlap(membrane,rod)<=.001
    assert membrane.val().distance(rod.val())==pytest.approx(0,abs=1e-6)
    x,y,z=egr_bypass_pivot()
    for angle in (0,15,30,45,60,75,90):
        lever=egr_bypass_lever().rotate((x,y,z),(x,y,z+1),angle)
        assert overlap(rod,lever)<=.001


def test_egr_bypass_actuator_chamber_clears_cooler_envelope():
    from models.build import egr_bypass_actuator_center,egr_cooler_center,cyl
    x,y,z=egr_bypass_actuator_center()
    cx,cy,cz=egr_cooler_center()
    r=TM['egr_bypass_actuator_radius']
    h=TM['egr_bypass_actuator_length']
    capsule=cyl(r,h,(x,y,z),'x')
    envelope=cyl(TM['egr_cooler_radius'],TM['egr_cooler_length'],(cx,cy,cz),'x')
    assert overlap(capsule,envelope)<=.001
    assert capsule.val().distance(envelope.val())>=.5


@pytest.mark.parametrize("angle",[0,15,30,45,60,75,90])
def test_egr_bypass_lever_ball_stud(angle):
    from models.build import (egr_bypass_lever_pin,egr_bypass_lever,
        egr_bypass_pivot,egr_bypass_actuator_rod,egr_bypass_actuator_housing,
        egr_bypass_joint_centers,egr_cooler)
    a,b=egr_bypass_joint_centers()
    assert a[2]==pytest.approx(b[2])
    x,y,z=egr_bypass_pivot()
    def rotate(q):
        return q.rotate((x,y,z),(x,y,z+1),angle)
    q=rotate(egr_bypass_lever_pin())
    lever=rotate(egr_bypass_lever())
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,lever)<=.001
    assert q.val().distance(lever.val())==pytest.approx(0,abs=1e-6)
    for other in (egr_cooler(),egr_bypass_actuator_housing()):
        assert overlap(q,other)<=.001
    for fraction in (-.5,0,.5):
        rod=egr_bypass_actuator_rod().translate((fraction*TM['egr_bypass_rod_demo_travel'],0,0))
        assert overlap(q,rod)<=.001


@pytest.mark.parametrize("name,shaft_radius",[
    ("egr_bypass_actuator_rod",1.2),("egr_bypass_lever_pin",1)])
def test_egr_ball_stud_analytic_volume_and_step(name,shaft_radius,tmp_path):
    import math
    from models.build import intake_shapes,egr_bypass_joint_centers,egr_bypass_lever_center
    q=intake_shapes()[name]
    r=TM['egr_bypass_joint_radius']
    join=math.sqrt(r*r-shaft_radius**2)
    a,b=egr_bypass_joint_centers()
    if name=="egr_bypass_actuator_rod":
        length=TM['egr_bypass_actuator_length']/2+TM['egr_bypass_rod_extension']+TM['egr_bypass_diaphragm_thickness']/2+1
        extra=math.pi*(2.5**2-shaft_radius**2)
    else:
        length=a[2]-egr_bypass_lever_center()[2]+TM['egr_bypass_lever_thickness']/2
        extra=0
    expected=math.pi*(r*r*(join+r)-(join**3+r**3)/3+shaft_radius**2*(length-join))+extra
    path=tmp_path/(name+'.step')
    cq.exporters.export(q,str(path))
    restored=cq.importers.importStep(str(path))
    for part in (q,restored):
        assert part.val().isValid()
        assert len(part.solids().vals())==1
        assert sum(s.Volume(tol=1e-9) for s in part.solids().vals())==pytest.approx(expected,rel=1e-6)


@pytest.mark.parametrize("angle",[0,5,10,15,20])
def test_egr_bypass_rigid_link_pose(angle):
    import math
    from models.build import (egr_bypass_link_pose,egr_bypass_joint_centers,egr_bypass_link,
        egr_bypass_pivot,egr_bypass_lever_pin,egr_bypass_lever,egr_bypass_actuator_rod,
        egr_bypass_diaphragm,egr_bypass_actuator_housing,egr_cooler)
    a,b=egr_bypass_joint_centers()
    tip,slider,rotation,shift=egr_bypass_link_pose(angle)
    assert math.dist(tip,slider)==pytest.approx(math.dist(a,b),abs=1e-9)
    assert abs(shift)<=TM['egr_bypass_rod_demo_travel']/2
    q=egr_bypass_link().rotate(a,(a[0],a[1],a[2]+1),rotation).translate(tuple(v-u for u,v in zip(a,tip)))
    x,y,z=egr_bypass_pivot()
    pin=egr_bypass_lever_pin().rotate((x,y,z),(x,y,z+1),angle)
    lever=egr_bypass_lever().rotate((x,y,z),(x,y,z+1),angle)
    rod=egr_bypass_actuator_rod().translate((shift,0,0))
    membrane=egr_bypass_diaphragm().translate((shift,0,0))
    housing=egr_bypass_actuator_housing()
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    for other in (pin,lever,rod,membrane,housing,egr_cooler()):
        assert overlap(q,other)<=.001
    for joint in (pin,rod):
        assert q.val().distance(joint.val())==pytest.approx(0,abs=1e-6)
    assert overlap(rod,housing)<=.001
    assert overlap(membrane,housing)<=.001


def test_egr_motor_housing_interfaces():
    from models.build import egr_motor_housing,egr_motor_center,egr_valve_and_pipe,cyl,intake_shapes
    q=egr_motor_housing()
    x,y,z=egr_motor_center()
    r,h,t=(TM[k] for k in ('egr_motor_radius','egr_motor_length','egr_motor_wall'))
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,cyl(r-t-.1,h-2*t-.1,(x,y,z),'y'))<=.001
    assert overlap(q,cyl(1.1,t,(x,y+h/2-t/2,z),'y'))<=.001
    valve=egr_valve_and_pipe()
    from models.build import egr_gear_case
    case=egr_gear_case()
    assert q.val().distance(case.val())==pytest.approx(0,abs=1e-6)
    assert case.val().distance(valve.val())==pytest.approx(0,abs=1e-6)
    for name,other in intake_shapes().items():
        if name!='egr_motor_housing':
            assert overlap(q,other)<=.001,name


def test_egr_motor_connector_recess_and_latch():
    from models.build import egr_motor_housing,egr_motor_center,box
    x,y,z=egr_motor_center()
    face=y-TM['egr_motor_length']/2
    w,d,h=TM['egr_motor_connector_size']
    t=TM['egr_motor_connector_wall']
    q=egr_motor_housing()
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,box(w-2*t-.1,d-t-.1,h-2*t-.1,
        (x,face-d+(d-t-.1)/2,z)))<=.001
    assert overlap(q,box(w-.1,t/2,h-.1,(x,face-t/2,z)))>0
    assert overlap(q,box(w*.5,d*.4,.2,(x,face-d*.55,z+h/2+.2)))>0


@pytest.mark.parametrize("side",[0,-1,1])
def test_egr_sealing_ring_interfaces(side):
    from models.build import (egr_pipe_gasket,egr_gasket_dimensions,egr_feed_pipe,
        egr_return_pipe,egr_cooler,exhaust_manifold_turbine_housing,cyl)
    q=egr_pipe_gasket(side)
    center,ro,ri=egr_gasket_dimensions(side)
    pipe=egr_return_pipe() if side==1 else egr_feed_pipe()
    housing=exhaust_manifold_turbine_housing() if side==0 else egr_cooler()
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert q.val().Volume()==pytest.approx(3.141592653589793*(ro**2-ri**2),rel=1e-6)
    assert overlap(q,cyl(ri,3,center,'x'))<=.001
    for v in (pipe,housing):
        assert overlap(q,v)<=.001
        assert q.val().distance(v.val())==pytest.approx(0,abs=1e-6)


def test_turbo_feed_meets_clean_filter_port_and_flow_direction():
    from models.build import oil_filter_adapter, oil_flow_graph, cyl, LM
    adapter = oil_filter_adapter()
    pipe = turbo_service_shapes()['turbo_oil_feed_line']
    assert overlap(adapter, pipe) < .001
    assert adapter.val().distance(pipe.val()) == pytest.approx(0, abs=1e-6)
    x,y,z = turbo_oil_points(True)[-1]
    assert (x,y) == tuple(LM['filter_xy'])
    assert overlap(adapter, cyl(1.95, 20, (x,y,z+9))) < .001
    graph = oil_flow_graph()
    edge = next(e for e in graph['edges'] if e['target']=='turbo_in')
    assert edge['source']=='filter_clean' and edge['physical']
    assert edge['points'][1] == pytest.approx((x,y,z))
    assert graph['nodes']['turbo_in'] == pytest.approx(turbo_oil_points(True)[0])
    assert graph['nodes']['turbo_block'] == pytest.approx(turbo_oil_points(False)[-1])
