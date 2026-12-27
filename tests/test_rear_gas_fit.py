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
