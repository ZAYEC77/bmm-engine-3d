"""Timing-side service hardware and geometry shared with the viewer."""
import math

import pytest

from models.build import (CAM_Z, guard_poses, guard_shapes, timing_service_poses,
                          timing_service_shapes, timing_poses, timing_pump_body,
                          TIMING_SEATS, TD)
from models.collision_audit import placed, overlap


def test_guard_inventory():
    fixed, driven = guard_shapes(), timing_service_shapes()
    for key, q in {**fixed, **driven}.items():
        assert q.val().isValid(), key
        assert len(q.solids().vals()) == 1, key
    seats = list(guard_poses())
    rotors = list(timing_service_poses(0))
    assert {k for k, _, _ in seats} == set(fixed)
    assert {k for k, _, _, _ in rotors} == set(driven)
    assert len(seats) == 23 and len(rotors) == 8
    assert len({row[1] for row in seats + rotors}) == 31


def test_timing_service_phase_and_bolt_orbits():
    for deg in range(0, 721, 15):
        phase = {k: a for k, _, _, a in timing_poses(deg)}
        poses = {n: (loc, angle) for _, n, loc, angle in timing_service_poses(deg)}
        assert poses['crank_center'][1] == -deg
        assert poses['pump_rotor'][1] == phase['timing_water_pump']
        cam = phase['timing_cam_sprocket']
        for name in ('cam_center', 'cam_driver', 'hall_rotor'):
            assert poses[name][1] == cam
        for i in range(3):
            (_, y, z), angle = poses[f'cam_screw_{i+1}']
            assert angle == cam
            a = math.radians(cam + i*120)
            r = TD['cam_bore_radius'] + 7
            assert (y, z-CAM_Z) == pytest.approx((r*math.cos(a), r*math.sin(a)), abs=1e-7)


def test_water_pump_bearing_fit():
    center = TIMING_SEATS[1]
    body = placed(timing_pump_body(), (TD['belt_x'], *center))
    fixed = guard_shapes()
    shaft = placed(timing_service_shapes()['pump_rotor'], (0, *center))
    for key in ('water_bearing', 'water_seal'):
        seat = placed(fixed[key], (0, *center))
        assert overlap(body, seat) <= .001
        assert seat.val().distance(body.val()) == pytest.approx(0, abs=1e-6)
        assert seat.val().distance(shaft.val()) >= .05


def test_rear_guard_grommet_clearance():
    from models.build import valve_cover
    guards = guard_shapes()
    grommet = next(placed(guards[k], loc) for k, _, loc in guard_poses()
                   if k == 'guard_grommet')
    assert grommet.val().distance(valve_cover().val()) >= .25
    assert overlap(grommet, guards['timing_back']) <= .001
    assert grommet.val().distance(guards['timing_back'].val()) < 1e-6
