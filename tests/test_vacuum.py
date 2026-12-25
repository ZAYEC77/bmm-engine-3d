"""Static BMM control plumbing and water-jacket interfaces, in mm."""
import pytest
from models.build import (
    auxiliary_shapes, air_filter_to_turbo_duct, block, cyl, egr_bypass_actuator_housing,
    egr_coolant_hose, jacket_pipe_points, jacket_takeoff, service_sweep,
    tandem_pump_housing, turbo_vacuum_actuator, vacuum_takeoff,
)
from models.collision_audit import overlap


@pytest.fixture(scope='module')
def parts():
    return auxiliary_shapes()


def seat(a,b):
    assert overlap(a,b) <= .001
    assert a.val().distance(b.val()) == pytest.approx(0,abs=1e-6)


def test_control_ports(parts):
    assert len(parts)==14
    for name,part in parts.items():
        assert part.val().isValid() and len(part.solids().vals())==1, name
    for device, port in [('pump',tandem_pump_housing()),('vent',air_filter_to_turbo_duct()),
                         ('vnt',turbo_vacuum_actuator()),('bypass',egr_bypass_actuator_housing())]:
        seat(parts['vac_'+device],port)
    for name, outlet in [('n75','vnt'),('n345','bypass')]:
        for line in ('supply','vent',outlet,'bracket'):
            seat(parts['vac_'+name],parts['vac_'+line])
    for a,b in [('pump','check'),('check','supply'),('supply','reservoir'),
                ('reservoir','bracket'),('pump','servo_check'),('servo_check','booster')]:
        seat(parts['vac_'+a],parts['vac_'+b])
    _,_,z=vacuum_takeoff()
    for key in ('pump','servo_check','booster'):
        assert overlap(parts['vac_'+key],cyl(4.9,76,(298,0,z),'x')) <= .001


@pytest.mark.parametrize('side,key',[(-1,'water_feed'),(1,'water_return')])
def test_cooler_water_connection(parts,side,key):
    pipe=parts[key]
    if side<0:
        seat(pipe,egr_coolant_hose(side))
    else:
        # S19-0302 routes the EGR outlet through the cabin heater first.
        assert pipe.val().distance(egr_coolant_hose(side).val()) > 2
    seat(pipe,block())
    x,y,z=jacket_takeoff(side)
    assert overlap(block(),cyl(2.9,y-44,(x,(44+y)/2,z),'y')) <= .001
    assert overlap(pipe,service_sweep(jacket_pipe_points(side),3,10)) <= .001
