import math
import pytest
from models.build import (LM,oil_pump_housing,oil_pump_cover,pump_shapes,
    pump_poses,pump_centers,pump_chamber_void,pump_suction_void,
    pump_discharge_void,oil_pickup_tube,oil_sump)
from models.collision_audit import overlap,placed

def test_pump_chamber_port_connectivity():
    chamber=pump_chamber_void()
    suction,discharge=pump_suction_void(),pump_discharge_void()
    assert overlap(chamber,suction)>0
    assert overlap(chamber,discharge)>0
    assert overlap(suction,discharge)<=.001
    housing=oil_pump_housing()
    for void in (chamber,suction,discharge):
        assert overlap(housing,void)<=.001
    tube=oil_pickup_tube()
    assert overlap(housing,tube)<=.001
    assert housing.val().distance(tube.val())==pytest.approx(0,abs=1e-6)

def test_pump_gear_ratio_and_phase():
    initial=list(pump_poses(0))
    assert math.dist(*pump_centers())==2*LM['pump_gear_pitch_radius']
    assert initial[1][3]==pytest.approx(180/LM['pump_gear_teeth'])
    for deg in range(0,721,15):
        a,b=list(pump_poses(deg))[:2]
        assert a[3]==-deg
        assert b[3]-initial[1][3]==deg

def test_pump_solids_and_mount_clearance():
    housing,cover=oil_pump_housing(),oil_pump_cover()
    for q in (housing,cover,*pump_shapes().values()):
        assert q.val().isValid()
        assert len(q.solids().vals())==1
    assert overlap(housing,cover)<=.001
    assert housing.val().distance(cover.val())==pytest.approx(0,abs=1e-6)
    for q in (housing,cover):
        assert overlap(q,oil_sump())<=.001

@pytest.fixture(scope='module')
def pump_clearance_shapes():
    return oil_pump_housing(),oil_pump_cover(),pump_shapes(),oil_sump()

# Finer than the main audit to exercise intermediate tooth phases.
@pytest.mark.parametrize('deg',range(0,31))
def test_pump_gear_clearance(deg,pump_clearance_shapes):
    housing,cover,shapes,sump=pump_clearance_shapes
    gears=[placed(shapes[k],loc,angle) for k,name,loc,angle in list(pump_poses(deg))[:2]]
    assert overlap(*gears)<=.001
    for q in gears:
        assert overlap(q,housing)<=.001
        assert overlap(q,cover)<=.001
        assert overlap(q,sump)<=.001
