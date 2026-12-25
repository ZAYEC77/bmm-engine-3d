"""Catalog-to-scene contract and BMM/02Q service clearances."""

import json
import math
from collections import Counter

import pytest

from models import build as m
from models.collision_audit import overlap


def test_every_service_template_is_located_and_catalogued():
    parts = json.loads((m.ROOT / 'specs/bmm-parts.json').read_text())['parts']
    rows = list(m.detail_poses())
    assert len(rows) == len({name for _, name, _ in rows}) == 172
    keys = Counter(key for key, _, _ in rows)
    assert len(keys) == 115
    assert keys.keys() <= {key for p in parts for key in p['mesh_keys']}
    assert all(len(loc) == 3 and all(map(math.isfinite, loc)) for _, _, loc in rows)
    assert keys['pipe_clip'] == keys['pipe_clip_bolt'] == keys['radiator_o_ring'] == 2
    assert keys['pd_upper_ring'] == keys['pd_lower_ring'] == keys['pd_middle_ring'] == 4
    assert keys['cv_bolt'] == 6
    assert all(keys[k] == 1 for k in ('lead_g39','lead_g448','lead_g495','dpf_core',
                                      'pressure_stay','front_double_clamp'))
    assert keys['fan_main'] == keys['fan_right'] == 1


def test_manual_02q_and_equipment_options_are_distinct():
    parts = json.loads((m.ROOT / 'specs/bmm-parts.json').read_text())['parts']
    optional = set(m.vehicle_details.OPTIONS)
    excluded = {p['id'] for p in parts if optional.intersection(p['mesh_keys'])}
    assert excluded == {'remote.053', 'remote.054', 'cooling.018'}
    assert {k for p in parts if p['id'] in excluded for k in p['mesh_keys']} == optional
    assert optional.isdisjoint(m.vehicle_details.CONTEXT)
    assert sum(k not in optional for k, _, _ in m.detail_poses()) == 168


def test_g70_clamps_the_straight_duct_and_clears_the_heater():
    meter = m.vehicle_details.air_meter(m)
    duct = m.air_filter_to_turbo_duct()
    assert meter.val().isValid() and len(meter.solids().vals()) == 1
    assert overlap(meter, duct) <= .001
    assert meter.val().distance(duct.val()) == pytest.approx(0, abs=1e-6)
    branches = m.heater_details.shapes(m)
    for key in ('heater_supply', 'heater_back'):
        assert meter.val().distance(branches[key].val()) > 3


def test_shroud_fits_between_radiator_crimps():
    radiator = m.engine_radiator()
    shroud = m.cooling_details.shroud(m)
    assert len(shroud.solids().vals()) == 1 and shroud.val().isValid()
    assert overlap(shroud, radiator) <= .001
    assert shroud.val().distance(radiator.val()) == pytest.approx(0, abs=1e-6)


def test_clean_air_insert_and_servo_bore():
    x, y, z = m.maf_datum()
    duct = m.air_filter_to_turbo_duct()
    meter = m.vehicle_details.air_meter(m)
    # Sampling channel faces the stream. A small section just above it
    # must land in the blade, below the inner wall of the air duct.
    gauge = m.box(18, 9, 5, (x, y+6, z))
    assert overlap(meter, gauge) <= .001
    assert overlap(duct, gauge) <= .001
    assert overlap(meter, m.box(5, 4, 4, (x, y+17, z))) > 79
    servo = m.vehicle_details.cabin(m)['brake_servo']
    hose = m.booster_stub()
    assert overlap(servo, hose) <= .001
    assert servo.val().distance(hose.val()) == pytest.approx(0, abs=1e-6)
    bore = m.cyl(4.9, 43, (398, 307, m.vacuum_takeoff()[2]-28), 'y')
    for part in (servo, hose):
        assert part.val().isValid() and len(part.solids().vals()) == 1
        assert overlap(part, bore) <= .001
