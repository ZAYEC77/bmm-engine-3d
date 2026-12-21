"""Packaging contracts for the estimated BMM firewall-side installation."""
from itertools import combinations

import pytest

from models.build import (
    TM, charge_route_points, egr_cooler, egr_cooler_center,
    egr_feed_points, egr_return_points, gas_flow_graph, shield_support,
    turbine_center, turbo_heat_shield, turbo_linkage, turbo_oil_points,
    turbo_support, turbo_vacuum_actuator,
)
from models.collision_audit import overlap


def test_capsule_linkage_and_heat_shields():
    capsule = turbo_vacuum_actuator()
    link = turbo_linkage()
    strap = shield_support()
    upper, lower = (turbo_heat_shield(side) for side in (True, False))
    parts = (capsule, link, strap, upper, lower)
    _, _, shaft_z = turbine_center()
    assert capsule.val().Center().z > shaft_z
    assert link.val().BoundingBox().zmin < shaft_z < link.val().BoundingBox().zmax
    for part in parts:
        assert part.val().isValid()
        assert len(part.solids().vals()) == 1
    for a, b in combinations(parts, 2):
        assert overlap(a, b) <= .001
    for a, b in ((link, capsule), (strap, capsule), (strap, upper), (strap, lower)):
        assert a.val().distance(b.val()) == pytest.approx(0, abs=1e-6)


def test_transverse_cooler_and_routes():
    x, y, z = egr_cooler_center()
    tx, ty, tz = turbine_center()
    assert abs(x-tx) < TM['egr_cooler_length']/2
    assert z+TM['egr_cooler_radius'] < tz-TM['turbine_outer_radius']
    assert min(p[0] for p in egr_feed_points()) > -190
    assert min(p[2] for p in egr_return_points()) == z
    assert max(p[1] for p in turbo_oil_points(True)) <= ty
    cooler, support = egr_cooler(), turbo_support()
    assert overlap(cooler, support) <= .001
    assert cooler.val().distance(support.val()) == pytest.approx(0, abs=1e-6)


def test_downward_charge_route_matches_viewer():
    points = charge_route_points(True)
    x, y, z = points[0]
    assert max(p[1] for p in points) == turbine_center()[1]
    assert points[1][:2] == (x, y) and points[1][2] < z
    graph = gas_flow_graph()
    assert graph['nodes']['hot_start'] == pytest.approx(points[0])
    assert graph['nodes']['compressor_out'] == pytest.approx(
        (x, y, z+TM['charge_hot_transition_length']))
