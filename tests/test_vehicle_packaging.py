"""Static 1Z packaging proxies. No ride-height or production fit certification."""
import math

import cadquery as cq
import pytest

from models.build import (HUB_DROP, Q_AXLE, Q_RIGHT_FACE, cyl,
                          exhaust_manifold_turbine_housing, hot_section,
                          q_bell, q_right_drive, vehicle_shapes)
from models.collision_audit import bounds, overlap


@pytest.fixture(scope='module')
def parts():
    return vehicle_shapes()


def mating(a,b):
    assert a.val().distance(b.val()) < 1e-5
    assert overlap(a,b) <= .001


def test_exhaust_and_drive(parts):
    mating(exhaust_manifold_turbine_housing(), parts['dpf_body'])
    mating(parts['dpf_body'], parts['exhaust_front'])
    shaft=parts['right_halfshaft']
    mating(q_right_drive(), shaft)
    y,z=Q_AXLE
    for i in range(6):
        a=math.radians(30+60*i)
        gauge=cyl(4.3,50,(Q_RIGHT_FACE-16,y+45*math.cos(a),z+45*math.sin(a)),'x')
        assert overlap(shaft,gauge) <= .001
        assert overlap(q_right_drive(),gauge) <= .001
    assert bounds(shaft)[0] == pytest.approx((-635,-34))


@pytest.mark.parametrize('side',['rear','centre','front'])
def test_proposed_pipe_supports(parts,side):
    seat=parts['pipe_seat_'+side]
    screw=parts['pipe_screw_'+side]
    pipe=hot_section(1)
    mating(pipe,seat)
    mating(pipe,screw)
    mating(q_bell(),seat)
    assert seat.val().distance(screw.val()) == pytest.approx(.2,abs=1e-5)
    assert overlap(seat,screw) <= .001


def test_road_scenarios(parts):
    pipe=hot_section(1)
    for k in ('front_carrier','right_halfshaft','dpf_body','exhaust_front'):
        assert pipe.val().distance(parts[k].val()) >= 5
    # Assumed loaded radius and flange-to-hub offsets, all in mm.
    low=bounds(pipe)[2][0]
    assert low == pytest.approx(-98,abs=.1)
    assert low-bounds(parts['front_carrier'])[2][0] == pytest.approx(90,abs=.1)
    for drop,expected in ((0,234),(30,264),(HUB_DROP,279),(60,294)):
        road=Q_AXLE[1]-drop-300
        assert low-road == pytest.approx(expected,abs=.1)


def test_vehicle_step(parts,tmp_path):
    for name,q in parts.items():
        path=str(tmp_path/(name+'.step'))
        cq.exporters.export(q,path)
        copy=cq.importers.importStep(path).val()
        for obj in (q.val(),copy):
            assert obj.isValid() and len(obj.Solids()) == 1, name
        assert copy.Volume(tol=1e-8) == pytest.approx(q.val().Volume(tol=1e-8),rel=1e-6), name


@pytest.mark.parametrize('side,sign',[('left',1),('right',-1)])
def test_carrier_fastener_axes(parts,side,sign):
    from models.build import BAR_DX, BAR_Y, FRAME_LAPS, FRAME_X
    casting=parts['front_carrier']
    console=parts['frame_console_'+side]
    bush=parts['roll_bush_'+side]
    clamp=parts['roll_clamp_'+side]
    mating(casting,console)
    mating(casting,bush)
    mating(casting,clamp)
    mating(clamp,bush)
    mating(bush,parts['roll_bar'])
    for dx,y,upper in [*((dx,y,console) for dx,y in FRAME_LAPS),
                       (BAR_DX,BAR_Y-36,clamp),(BAR_DX,BAR_Y+36,clamp)]:
        axis=(FRAME_X+sign*dx,y,-145)
        for obj in (upper,casting):
            assert overlap(obj,cyl(6.9,110,axis)) <= .001
            assert overlap(obj,cyl(8,110,axis)) > 100


def test_carrier_mount_and_static_gaps(parts):
    from models.build import frame_shapes
    mating(parts['front_carrier'],parts['frame_insert'])
    bar=parts['roll_bar']
    for key in ('frame_console_right','frame_console_left','front_carrier',
                'right_halfshaft','exhaust_front'):
        assert bar.val().distance(parts[key].val()) >= 5, key
    pipe=hot_section(1)
    for key in frame_shapes():
        assert parts[key].val().distance(pipe.val()) >= 5, key


def test_cv_service_fittings(parts):
    from models import build as m
    from models.collision_audit import placed
    shapes = m.driveline_details()
    fittings = {name: placed(shapes[key], pos) for key, name, pos in m.driveline_poses()}
    assert len(fittings) == 10
    shaft = parts['right_halfshaft']
    for name, part in fittings.items():
        assert len(part.solids().vals()) == 1 and part.val().isValid()
        mating(part, shaft)
        if name.startswith('cv_bolt'):
            assert part.val().distance(fittings['cv_band_1'].val()) >= .99
            assert part.val().distance(q_right_drive().val()) == pytest.approx(.4, abs=1e-5)
    # Section of the 36-tooth wheel end between the crest and root circles.
    x = Q_RIGHT_FACE - 580
    y, z = Q_AXLE
    annulus = m.oil_ring(34.2, 33, 1, (x, y, z-HUB_DROP), 'x')
    assert len(shaft.intersect(annulus).solids().vals()) == 36
