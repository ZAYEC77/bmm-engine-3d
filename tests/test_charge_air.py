import pytest
import cadquery as cq
from itertools import combinations
from models.build import (TM,charge_shapes,charge_core_channels,charge_tank_voids,
    charge_sweep,cyl,turbo_compressor_housing,intake_flap_housing,
    charge_route,charge_route_points)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import overlap,prepare,moving,bounds,boxes_overlap,volume

def test_charge_core_passage_connectivity():
    parts=charge_shapes()
    core=parts['intercooler_core']
    channels=charge_core_channels()
    assert len(channels)==15
    for sign,name in [(1,'intercooler_inlet_tank'),(-1,'intercooler_outlet_tank')]:
        chamber,port=charge_tank_voids(sign)
        assert overlap(chamber,port)>0
        for q in channels:
            assert overlap(q,chamber)>0
            assert overlap(core,q)<=.001
        assert overlap(parts[name],chamber)<=.001
        assert overlap(parts[name],port)<=.001

def test_charge_tank_duct_interface_fit():
    p=charge_shapes()
    for a,b in [(p['intercooler_core'],p['intercooler_inlet_tank']),
                (p['intercooler_core'],p['intercooler_outlet_tank']),
                (p['inlet_hose'],p['intercooler_inlet_tank']),
                (p['cooler_hose'],p['intercooler_outlet_tank']),
                (p['cooler_hose'],p['charge_pipe_cold']),
                (p['flap_hose'],p['charge_pipe_cold']),
                (p['boost_seal'],p['boost_sender']),
                (p['boost_seal'],p['charge_pipe_cold']),
                (p['boost_sender'],p['charge_pipe_cold']),
                (p['cooler_band'],p['cooler_hose']),
                (p['flap_band'],p['flap_hose']),
                (p['compressor_ferrule'],turbo_compressor_housing()),
                (p['compressor_hose'],p['compressor_ferrule']),
                (p['compressor_hose'],p['charge_pipe_hot']),
                (p['flap_hose'],intake_flap_housing())]:
        assert overlap(a,b)<=.001
        assert a.val().distance(b.val())==pytest.approx(0,abs=1e-6)

def test_charge_hollow_sweep_validity():
    p=charge_shapes()
    for name,q in p.items():
        assert q.val().isValid(),name
        assert len(q.solids().vals())==1,name
    for hot,name in [(True,'charge_pipe_hot'),(False,'charge_pipe_cold')]:
        assert overlap(p[name],charge_sweep(hot,19))<=.001
        assert charge_route(hot).Length()>0
        assert TM['charge_bend_radius']>=35
    for name in ('cooler_hose','flap_hose'):
        assert overlap(p[name],charge_sweep(False,19))<=.001
    start=charge_route(True).startPoint()
    length=TM['charge_hot_transition_length']
    from models.build import outlet_frame
    bore=outlet_frame(cyl(19,length,(length/2,0,0),'x'))
    assert overlap(p['compressor_ferrule'],bore)<=.001
    assert overlap(p['compressor_hose'],bore)<=.001

@pytest.fixture(scope='module')
def charge_audit_geometry():
    fixed,templates,shaft=prepare()
    parts={name:fixed[name] for name in charge_shapes()}
    return fixed,templates,shaft,parts,{name:bounds(q) for name,q in parts.items()}

def test_charge_static_clearance(charge_audit_geometry):
    fixed,_,_,parts,bb=charge_audit_geometry
    fixed_bb={name:bounds(q) for name,q in fixed.items()}
    for name,q in parts.items():
        for other,v in fixed.items():
            if other!=name and boxes_overlap(bb[name],fixed_bb[other]):
                assert volume(q.intersect(v))<=.001,(name,other)

@pytest.mark.parametrize('deg',range(0,721,15))
def test_charge_clearance_and_bom(charge_audit_geometry,deg):
    fixed,templates,shaft,parts,bb=charge_audit_geometry
    movers=moving(templates,shaft,deg)
    assert len(fixed)+len(movers) == AUDIT_INSTANCES
    moving_bb={name:bounds(q) for name,q in movers.items()}
    for name,q in parts.items():
        for other,v in movers.items():
            if boxes_overlap(bb[name],moving_bb[other]):
                assert volume(q.intersect(v))<=.001,(deg,name,other)

@pytest.mark.parametrize('name',[
    'intercooler_core','intercooler_inlet_tank','intercooler_outlet_tank',
    'charge_pipe_hot','compressor_hose','compressor_ferrule','inlet_hose','hot_rear_lock','hot_rear_seal','hot_front_band',
    'charge_pipe_cold','cooler_hose', 'flap_hose', 'boost_sender', 'boost_seal', 'cooler_band', 'flap_band', 'cooler_face_seal', 'flap_seal', 'cooler_lock', 'flap_lock', 'cooler_end_seal', 'flap_end_seal', 'compressor_band', 'inlet_lock', 'inlet_end_seal'])
def test_charge_step_roundtrip(tmp_path,name):
    q=charge_shapes()[name]
    path=tmp_path/(name+'.step')
    cq.exporters.export(q,str(path))
    v=cq.importers.importStep(str(path))
    assert v.val().isValid(),name
    assert len(v.solids().vals())==1
    # Preserve the 1e-6 acceptance limit. Avoid pathological 1e-9
    # integration of long loft/sweep faces: use OCCT's ordinary mass
    # properties first; refine only if the result needs clarification.
    a,b=volume(q),volume(v)
    if abs(a-b)>abs(a)*1e-6:
        precise=lambda part: sum(s.Volume(tol=1e-7) for s in part.solids().vals())
        a,b=precise(q),precise(v)
    assert b==pytest.approx(a,rel=1e-6),name


def test_separate_crossflow_and_timing_side_return():
    from models.build import intercooler_core, box
    core = intercooler_core()
    x, y, z = TM['charge_core_center']
    for i in range(14):
        row = z + (i - 6.5) * TM['charge_channel_pitch']
        assert overlap(core, box(4, 44, 3, (x, y, row))) <= .001
    length,depth,height=TM['charge_core_size']
    assert (length,depth,height)==(615,32,406)
    rib=(length-8)/18
    probe=box(1,depth,3,(x+rib,y,z+TM['charge_channel_pitch']/2))
    assert overlap(core,probe)==pytest.approx(depth*3,abs=.001)
    points = charge_route_points(False)
    hot=charge_route_points(True)[-1]
    assert points[0] == (-372.5,-376,215)
    assert hot == (372.5,-376,-55)
    assert hot[2]<z<points[0][2]
    assert max(p[2] for p in points) == points[-1][2]
    assert points[-1][0] == TM['intake_flap_x']-TM['intake_flap_length']/2
    assert max(p[0] for p in points) == -200
    assert min(p[2] for p in points) >= z
    from models.build import gas_flow_graph
    g=gas_flow_graph()
    assert g['nodes']['flap']==list(points[-1])
    stations=['flap','plenum']+[f'runner_mouth_{i}' for i in range(4)]
    for a,b in zip(stations,stations[1:]):
        assert g['nodes'][a][0] < g['nodes'][b][0]
        assert any(e['source']==a and e['target']==b for e in g['edges'])


def test_v157_seated_on_throttle():
    from models.build import v157_motor, intake_flap_housing
    motor, housing = v157_motor(), intake_flap_housing()
    assert motor.val().distance(housing.val()) < 1e-6
    assert overlap(motor, housing) <= .001


@pytest.mark.parametrize('end', ['cooler', 'flap'])
def test_pressure_pipe_seal_seats_on_both_faces(end):
    from models.build import cold_sections
    parts = charge_shapes()
    seal = parts['cooler_face_seal' if end == 'cooler' else 'flap_seal']
    center = cold_sections()[1][0 if end == 'cooler' else -1]
    assert overlap(seal, cyl(TM['charge_duct_inner_radius'], 4, center, 'y')) <= .001
    for name in ('charge_pipe_cold', end + '_hose'):
        mate = parts[name]
        assert overlap(seal, mate) <= .001
        assert seal.val().distance(mate.val()) < 1e-6
        # Both parts must have a recess, even with the seal removed.
        assert mate.val().distance(cq.Vertex.makeVertex(
            center[0] + 20.5, center[1], center[2])) > .9


@pytest.mark.parametrize('end', ['cooler', 'flap', 'inlet'])
def test_hose_quick_connect(end):
    from models.build import charge_end
    parts = charge_shapes()
    sign = 1 if end == 'inlet' else -1
    if end == 'flap':
        socket = intake_flap_housing()
    else:
        socket = parts['intercooler_inlet_tank' if end == 'inlet' else 'intercooler_outlet_tank']
    hose = parts['inlet_hose' if end == 'inlet' else end + '_hose']
    lock, seal = parts[end + '_lock'], parts[end + '_end_seal']
    for a, b in combinations((socket, hose, lock, seal), 2):
        assert overlap(a, b) <= .001
    for mate in (socket, hose):
        assert seal.val().distance(mate.val()) < 1e-6
    x, y, z = charge_end(end)
    bore = cyl(TM['charge_duct_inner_radius'], 18, (x+sign*8, y, z), 'x')
    for part in (socket, hose, lock, seal):
        assert overlap(part, bore) <= .001
    # The clip catches the shoulder when pulled. With it removed, sample
    # withdrawal of the hose and its captive seal through the receiver.
    assert overlap(hose.translate((sign*2, 0, 0)), lock) > 1
    for travel in (2, 9, 18):
        for part in (hose, seal):
            assert overlap(part.translate((sign*travel, 0, 0)), socket) <= .001


def test_compressor_cuff_captures_bead():
    from models.build import compressor_band, hot_section, riser_direction
    housing, hose, band = hot_section(1), hot_section(0), compressor_band()
    for a, b in combinations((housing, hose, band), 2):
        assert overlap(a, b) <= .001
    assert band.val().distance(hose.val()) < 1e-6
    assert band.val().distance(housing.val()) > 1
    # A rigid pull must hit the bead until the rubber stretches.
    assert overlap(hose.translate(riser_direction()*-2), housing) > 1


def test_oil_and_charge_mesh_keys_are_disjoint():
    from models.build import oil_hardware_poses
    assert not set(charge_shapes()).intersection(k for k, _, _ in oil_hardware_poses())


def test_hot_pipe_front_band():
    parts = charge_shapes()
    pipe, rubber, clamp = (parts[k] for k in ('charge_pipe_hot', 'inlet_hose', 'hot_front_band'))
    for a, b in combinations((pipe, rubber, clamp), 2):
        assert overlap(a, b) <= .001
    assert pipe.val().distance(rubber.val()) < 1e-6
    assert rubber.val().distance(clamp.val()) < 1e-6
    assert clamp.val().distance(pipe.val()) > 1
    assert overlap(rubber, charge_sweep(True, TM['charge_duct_inner_radius'])) <= .001


def test_compressor_clip_and_seal():
    from models.build import outlet_axis
    p = charge_shapes()
    socket = turbo_compressor_housing()
    insert, hose, clip, seal = (p[k] for k in (
        'compressor_ferrule', 'compressor_hose', 'hot_rear_lock', 'hot_rear_seal'))
    for a, b in combinations((socket, insert, hose, clip, seal), 2):
        assert overlap(a, b) <= .001
    for mate in (socket, insert):
        assert seal.val().distance(mate.val()) < 1e-6
    assert insert.val().distance(hose.val()) < 1e-6
    axis = outlet_axis()
    assert overlap(insert.translate(axis*2), clip) > 1
    for travel in (2, 9, 18):
        for part in (insert, hose, seal):
            assert overlap(part.translate(axis*travel), socket) <= .001
    for part in (insert, hose):
        assert overlap(part, charge_sweep(True, TM['charge_duct_inner_radius'])) <= .001


def test_short_elbow_and_rigid_riser():
    from models.build import formed_hose, hot_sections, outlet_landmarks
    face, knee, pipe = outlet_landmarks()
    elbow, riser, _ = hot_sections()
    assert elbow == [face, knee, pipe] and riser[0] == pipe
    length = formed_hose(elbow, TM['charge_bend_radius']).Length()
    assert 90 < length < 115
    assert 0 < pipe[2] < riser[1][2] < riser[2][2]
    assert (cq.Vector(*pipe)-cq.Vector(*knee)).normalized().dot(
        (cq.Vector(*riser[1])-cq.Vector(*pipe)).normalized()) == pytest.approx(1)


def test_hot_pipe_through_eyes_and_flange():
    from models.build import HOT_EYES, HOT_TAB, hot_section, oil_ring
    pipe = hot_section(1)
    for index, center in enumerate(HOT_EYES):
        axis = 'z' if index == 1 else 'x'
        assert overlap(pipe, cyl(4.4, 36, center, axis)) <= .001
        assert overlap(pipe, oil_ring(12, 10, 6, center, axis)) > 190
    assert len(HOT_EYES) == 3 and len(HOT_TAB) == 2
    for center in HOT_TAB:
        assert overlap(pipe, cyl(2.9, 22, center)) <= .001
        assert overlap(pipe, oil_ring(10, 7, 3, center)) > 110


def test_hot_run_reserves_estimated_transmission_space():
    from models.build import END_FACE
    # Layout gauges only. Neither real gearbox surfaces nor export bodies.
    gauges = {
        'bellhousing': cyl(174, 150, (END_FACE+75, 0, 0), 'x'),
        'gear_case': cyl(151, 200, (END_FACE+250, 0, 0), 'x'),
        'differential': cyl(100, 245, (END_FACE+122.5, 115, -42), 'x'),
    }
    parts = charge_shapes()
    for key in ('compressor_hose', 'compressor_ferrule', 'charge_pipe_hot', 'inlet_hose', 'hot_rear_lock',
                'hot_rear_seal', 'hot_front_band', 'compressor_band', 'inlet_lock', 'inlet_end_seal'):
        for name, gauge in gauges.items():
            assert parts[key].val().distance(gauge.val()) >= 5, (key, name)
