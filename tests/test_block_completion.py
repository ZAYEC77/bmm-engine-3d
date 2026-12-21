"""The manual configuration keeps both masses rigid in the crank frame."""
import math
import cadquery as cq
import pytest
from models.build import (FLYWHEEL_FACE, JET_SEATS, flywheel_shapes, flywheel_poses,
                          piston_jet, jet_pressure_valve, oil_flow_graph, jet_path,
                          crank, cyl, thrust_half, main_cap, main_saddle)
from models.collision_audit import placed, overlap, moving_poses


def test_flywheel_stack_and_bolts():
    parts = flywheel_shapes()
    primary = parts['flywheel_primary']
    shaft = crank()
    for part in (shaft, parts['flywheel_secondary'], parts['starter_ring']):
        assert overlap(primary, part) <= .001
        assert primary.val().distance(part.val()) < 1e-6
    poses = list(flywheel_poses(0))
    assert len(poses) == len({name for _, name, _ in poses}) == 9
    for key, _, angle in poses[3:]:
        bolt = placed(parts[key], (0, 0, 0), angle)
        assert overlap(bolt, shaft) <= .001
        assert overlap(bolt, primary) <= .001
        assert bolt.val().distance(primary.val()) < 1e-6
        # Each shank actually engages a bore in the crank flange.
        probe = placed(cyl(4.99, 10, (FLYWHEEL_FACE-6, 32, 0), 'x'), (0, 0, 0), angle)
        assert overlap(probe, shaft) <= .001
    for deg in (0, 37, 360, 714):
        angles = {name:a for _, name, _, a in moving_poses({}, deg)}
        for _, name, phase in poses:
            assert angles[name] == pytest.approx(angles['crankshaft'] + phase)


def test_flywheel_exchange(tmp_path):
    for k, q in flywheel_shapes().items():
        path = str(tmp_path / (k+'.step'))
        cq.exporters.export(q, path)
        other = cq.importers.importStep(path)
        assert other.val().isValid() and len(other.solids().vals()) == 1
        assert other.val().Volume() == pytest.approx(q.val().Volume(), rel=1e-6)


def test_jet_pressure_feed_and_tip():
    valve, jet = jet_pressure_valve(), piston_jet()
    assert overlap(jet, valve) <= .001
    assert jet.val().distance(valve.val()) < 1e-6
    assert overlap(valve, cyl(1.2, 11, (0, 0, 2.5))) <= .001
    graph = oil_flow_graph()
    for i, xyz in enumerate(JET_SEATS, 1):
        tip = jet_path().endPoint() + cq.Vector(xyz)
        assert graph['nodes'][f'jet_out_{i}'] == pytest.approx(tip.toTuple())
        assert math.hypot(tip.y, tip.z) > 83.5


def test_thrust_faces_seat_on_middle_support():
    for upper, support in ((True, main_saddle()), (False, main_cap())):
        for positive in (True, False):
            half = thrust_half(positive, upper)
            assert overlap(half, support) <= .001
            assert half.val().distance(support.val()) < 1e-6
