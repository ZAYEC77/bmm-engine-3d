"""Static 1Z packaging proxies. No ride-height or production fit certification."""
import math

import cadquery as cq
import pytest

from models import build as m, front_drive
from models.build import (HUB_DROP, Q_AXLE, Q_RIGHT_FACE, cyl,
                          exhaust_manifold_turbine_housing, hot_section,
                          q_bell, q_right_drive, vehicle_shapes)
from models.collision_audit import bounds, overlap


@pytest.fixture(scope='module')
def parts():
    return {**vehicle_shapes(), **front_drive.shapes(m)}


def mating(a,b):
    assert a.val().distance(b.val()) < 1e-5
    assert overlap(a,b) <= .001


def test_exhaust_and_drive(parts):
    mating(exhaust_manifold_turbine_housing(), parts['dpf_body'])
    mating(parts['dpf_body'], parts['exhaust_front'])
    shaft=parts['right_inner_cv']
    mating(q_right_drive(), shaft)
    y,z=Q_AXLE
    for i in range(6):
        a=math.radians(30+60*i)
        gauge=cyl(4.3,50,(Q_RIGHT_FACE-16,y+45*math.cos(a),z+45*math.sin(a)),'x')
        assert overlap(shaft,gauge) <= .001
        assert overlap(q_right_drive(),gauge) <= .001
    # Probe the original cup lips outside the cage at R38. The inner
    # races project 6 mm towards the shaft on opposite ends.
    outer = parts['right_outer_cv']
    for joint,lip,direction,height in ((shaft,-173.5,-1,z),(outer,-654,1,z-HUB_DROP)):
        assert joint.val().isInside((lip-direction*.1,y,height+38))
        assert not joint.val().isInside((lip+direction*.1,y,height+38))
    assert bounds(shaft)[0] == pytest.approx((-179.5,-133.5))
    assert bounds(outer)[0] == pytest.approx((-734.5,-648))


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
    for k in ('front_carrier','dpf_body','exhaust_front',*front_drive.COLORS):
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
                'exhaust_front',*front_drive.COLORS):
        assert bar.val().distance(parts[key].val()) >= 5, key
    pipe=hot_section(1)
    for key in frame_shapes():
        assert parts[key].val().distance(pipe.val()) >= 5, key


@pytest.mark.parametrize('side,sign',[('left',1),('right',-1)])
def test_cv_service_fittings(parts,side,sign):
    fittings = {k: v for k,v in parts.items() if k.startswith(side+'_')
                and ('_band_' in k or '_cv_bolt_' in k)}
    assert len(fittings) == 10
    flange = q_right_drive() if sign < 0 else m.q_flange()
    for name, part in fittings.items():
        assert len(part.solids().vals()) == 1 and part.val().isValid()
        if '_cv_bolt_' in name:
            mating(part, parts[side+'_inner_cv'])
            assert part.val().distance(fittings[side+'_inner_band_wide'].val()) >= .99
            assert part.val().distance(flange.val()) == pytest.approx(.4, abs=1e-5)
        else:
            mating(part, parts[name.split('_band_')[0]+'_boot'])
    tip = bounds(parts[side+'_outer_cv'])[0][int(sign > 0)]
    length = abs(tip-front_drive.inner_face(m,sign))
    assert length == pytest.approx(486 if sign > 0 else 601)
    # Section of the 36-tooth wheel end between the crest and root circles.
    x = front_drive.hub_face(m,sign) - sign*20
    y, z = Q_AXLE
    stub = parts[side+'_outer_cv'].val()
    assert stub.isInside((tip-sign*40.6, y+29.74, z-HUB_DROP))
    assert not stub.isInside((tip-sign*40.6, y+29.76, z-HUB_DROP))
    assert not stub.isInside((tip-sign*40.4, y+25, z-HUB_DROP))
    annulus = m.oil_ring(34.2, 33, 1, (x, y, z-HUB_DROP), 'x')
    assert len(parts[side+'_outer_cv'].intersect(annulus).solids().vals()) == 36
