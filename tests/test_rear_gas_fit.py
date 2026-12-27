"""Rear gas path at the BMM cooler and valve interfaces."""
from models import build as m
from models.collision_audit import overlap


def test_cooler_return_assembly():
    cooler = m.egr_cooler()
    gasket = m.egr_pipe_gasket(1)
    pipe = m.egr_return_pipe()
    valve = m.egr_valve_and_pipe()
    for part in (cooler, gasket, pipe, valve):
        assert len(part.solids().vals()) == 1
        assert part.val().isValid()
    for a, b in ((cooler, gasket), (gasket, pipe), (pipe, valve)):
        assert a.val().distance(b.val()) < 1e-5
        assert overlap(a, b) <= .001
    assert overlap(pipe, m.egr_return_sweep(m.TM['egr_return_inner'] - .1)) <= .001
    assert overlap(cooler, m.turbo_support()) <= .001
    assert overlap(cooler, m.egr_bypass_actuator_housing()) <= .001
    assert overlap(pipe, m.air_filter_to_turbo_duct()) <= .001


def test_hot_collector_end_face():
    body = m.exhaust_manifold_turbine_housing()
    assert overlap(body, m.egr_pipe_gasket(0)) <= .001
    assert overlap(body, m.egr_feed_pipe()) <= .001


def test_n18_mixer_and_drive_contacts():
    body = m.egr_valve_and_pipe()
    flap = m.intake_flap_housing()
    plenum = m.intake_manifold()
    motor = m.egr_motor_housing()
    _, y, z = m.intake_plenum_center()
    seal = m.oil_ring(49, 43, 1.5, (-155.75, -y, z), 'x').edges('%CIRCLE').fillet(.6)
    for part in (plenum, motor, flap, seal):
        assert part.val().distance(body.val()) < 1e-5
        assert overlap(body, part) <= .001
    # Clear air entry and all four screw axes seated in the V157 flange.
    assert overlap(body, m.cyl(19.9, 7, (-155, -y, z), 'x')) <= .001
    for angle in (45, 135, 225, 315):
        dy, dz = m.mul_direction(m.TM['intake_flap_radius'], angle)
        probe = m.cyl(2, 5, (-158, -y+dy, z+dz), 'x')
        assert overlap(body, probe) > 62
        assert overlap(flap, probe) <= .001
