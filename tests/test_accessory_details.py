"""Accessory service envelopes at the existing BMM/02Q mounting datums."""
import itertools
import math

import pytest

from models import accessory_details, build as m
from models.collision_audit import bounds, boxes_overlap, overlap, placed


@pytest.fixture(scope='module')
def details():
    return accessory_details.shapes(m)


def test_service_inventory(details):
    poses=list(accessory_details.poses(m,0))
    assert {key for key,_,_ in poses}==details.keys()
    assert len({name for _,name,_ in poses})==len(details)
    boxes={}
    for key,q in details.items():
        assert q.val().isValid() and len(q.solids().vals())==1,key
        boxes[key]=bounds(q)
    for a,b in itertools.combinations(details,2):
        if boxes_overlap(boxes[a],boxes[b]):
            assert overlap(details[a],details[b])<=.001,(a,b)


def test_concentric_envelopes(details):
    alternator=m.alternator_housing()
    compressor=m.ac_compressor_housing()
    rotor=placed(m.alternator_rotor(),m.AM['alternator_center'])
    shaft=placed(m.ac_compressor_pulley(),m.accessory_motion()['ac_compressor_pulley'][0])
    for key in ('alt_stator','alt_bearing_front','alt_bearing_rear','alt_regulator'):
        part=details[key]
        assert overlap(part,alternator)<=.001,key
        assert overlap(part,rotor)<=.001,key
        assert part.val().distance(alternator.val())<1e-5,key
    for key in ('ac_barrel','ac_control','ac_suction','ac_discharge'):
        part=details[key]
        assert overlap(part,compressor)<=.001,key
        assert overlap(part,shaft)<=.001,key
        assert part.val().distance(compressor.val())<1e-5,key


def test_starter_and_mounts(details):
    for key,seat in [('starter_motor',m.q_bell()),('mount_gearbox',m.q_mount()),
                     ('mount_timing',m.timing_support()),('belt_spring',m.accessory_tensioner_arm()),
                     ('cam_pickup',placed(m.guard_grommet(),(-192,45,354)))]:
        part=details[key]
        assert overlap(part,seat)<=.001,key
        assert part.val().distance(seat.val())<1e-5,key
    for other in (m.q_case(),m.hot_section(1),m.q_bleeder()):
        assert overlap(details['starter_motor'],other)<=.001
    # Continuous radial sweep including every tooth.
    ring=m.cyl(144,12,(m.FLYWHEEL_FACE+22,0,0),'x')
    assert overlap(details['starter_motor'],ring)<=.001
    rotor=m.cyl(52,1.8,(-198.6,0,m.CAM_Z),'x')
    assert details['cam_pickup'].val().distance(rotor.val())>.4


def test_socket_heads_follow_hub():
    hub=m.accessory_crank_damper_hub()
    for i in range(4):
        a=math.pi/4+i*math.pi/2
        y,z=25*math.cos(a),25*math.sin(a)
        assert overlap(hub,m.cyl(.5,2,(-15,y,z),'x'))<=.001
        assert overlap(hub,m.cyl(.5,2,(-15,y+5,z),'x'))>1


def test_spring_pack_between_block_rib_and_alternator(details):
    spring = details['belt_spring']
    y_min, y_max = bounds(spring)[1]
    assert y_min > m.AM['alternator_center'][1] + m.AM['alternator_radius']
    assert y_max < -95
    assert overlap(spring, m.block()) <= .001
    assert overlap(spring, m.alternator_housing()) <= .001
