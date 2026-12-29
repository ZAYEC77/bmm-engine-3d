"""Catalog service interfaces on the BMM fuel and vacuum assemblies."""
import itertools

import pytest

from models import build as m, pd_details as pd
from models.collision_audit import overlap, placed


@pytest.fixture(scope="module")
def installed():
    shapes=pd.shapes(m)
    locations=list(pd.poses(m))
    assert set(shapes)=={k for k,_,_ in locations}
    assert len({name for _,name,_ in locations})==len(locations)
    for k,part in shapes.items():
        assert len(part.solids().vals())==1 and part.val().isValid(),k
    return {name:placed(shapes[k],loc) for k,name,loc in locations}


def test_pd_seal_stack_and_loom(installed):
    body=placed(m.injector(),(m.XS[0],m.VM["injector_y"],m.HEAD_Z))
    for key in pd.SEALS:
        ring=installed[key+"_1"]
        assert overlap(body,ring)<=.001
        assert body.val().distance(ring.val())<1e-6
    for a,b in [("pd_needle","pd_nozzle"),("pd_circlip","pd_heat_seal"),
                ("pd_solenoid","pd_clamp"),("pd_clamp","pd_clamp_bolt")]:
        assert overlap(installed[a+"_1"],installed[b+"_1"])<=.001
    loom=installed["pd_harness"]
    assert overlap(loom,placed(m.head_bolt(),(0,m.HM["bolt_offset"],0)))<=.001
    assert overlap(loom,installed["pd_clamp_1"])<=.001
    for i in range(1,5):
        valve=installed[f"pd_solenoid_{i}"]
        assert overlap(loom,valve)<=.001
        assert loom.val().distance(valve.val())<1e-6


def test_pd_upper_hardware(installed):
    support=installed["pd_pedestal_1"]
    bolt=installed["pd_shaft_bolt_1"]
    assert overlap(support,bolt)<=.001
    assert support.val().distance(bolt.val())<1e-6
    for k,n,p,a in m.top_poses(0):
        if n=="rocker_axis":
            assert overlap(support,placed(m.rocker_axis(),p,a))<=.001
        if n=="plunger_1":
            assert overlap(installed["pd_return_spring_1"],placed(m.injector_plunger(),p,a))<=.001


def test_tandem_registers(installed):
    housing=m.tandem_pump_housing()
    pump={name:item for name,item in installed.items() if name.startswith("tandem_")}
    assert set(pd.PUMP_FIXINGS)<=set(pump)
    for name,item in pump.items():
        assert overlap(item,housing)<=.001,name
    for a,b in itertools.combinations(pump,2):
        assert overlap(pump[a],pump[b])<=.001,(a,b)
    assert overlap(installed["tandem_vacuum_stage"],
                   placed(m.tandem_pump_drive(),m.tandem_drive_origin()))<=.001


def test_tandem_inner_screw_clears_fuel_land(installed):
    y, dz, radius, reach = pd.PUMP_FIXINGS["tandem_upper_inner"]
    assert reach == m.AM["tandem_length"]
    z = m.HEAD_Z + dz
    port_z = m.CAM_Z + m.AM["tandem_fuel_port_z_offset"]
    # The through ear must leave the Ø18 port recess entirely unobstructed.
    spacing = ((y - m.AM["tandem_fuel_port_y"])**2 + (z - port_z)**2)**.5
    assert spacing > 9 + radius + 3
    screw = installed["tandem_upper_inner"]
    assert screw.val().distance(m.tandem_pump_housing().val()) < 1e-6
    assert screw.val().distance(m.fuel_line(True).val()) > 1
