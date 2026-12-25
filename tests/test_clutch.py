"""Solid and mating checks at the two illustrated clutch end stops."""
import itertools
import math

import cadquery as cq
import pytest

from models import build as m, clutch
from models.collision_audit import bounds, overlap


@pytest.fixture(scope='module')
def parts():
    return clutch.shapes(m)


@pytest.fixture(scope='module')
def secondary():
    return m.flywheel_secondary()


def test_installed_parts_and_step(parts, tmp_path):
    assert set(parts) == set(clutch.LABELS) == set(clutch.COLORS)
    assert set(parts) == set(clutch.INPUT_KEYS) | set(clutch.CRANK_KEYS) | {'clutch_slave'}
    assert set(clutch.INPUT_KEYS).isdisjoint(clutch.CRANK_KEYS)
    for key, q in parts.items():
        assert q.val().isValid() and len(q.val().Solids()) == 1, key
        path = str(tmp_path / f'{key}.step')
        cq.exporters.export(q, path)
        restored = cq.importers.importStep(path)
        assert restored.val().isValid() and len(restored.solids().vals()) == 1, key
        assert restored.val().Volume(tol=1e-8) == pytest.approx(
            q.val().Volume(tol=1e-8), rel=1e-6), key


def test_spline_engagement_and_clocking(parts):
    hub, shaft = parts['clutch_hub'], parts['clutch_input']
    assert bounds(shaft)[0][1] == pytest.approx(m.Q_JOINT)
    # The driven hub must fit axially but cannot spin freely on the shaft.
    def rotated(teeth):
        return shaft.rotate((0, 0, 0), (1, 0, 0), teeth*360/23)
    assert overlap(hub, rotated(1)) <= .001
    assert overlap(hub, rotated(.5)) > 100


def test_cover_clamping_and_locator_pattern(parts, secondary):
    cover = parts['clutch_cover']
    assert cover.val().distance(secondary.val()) < 1e-5
    assert overlap(cover, secondary) <= .001
    for i in range(6):
        bolt = parts[f'clutch_bolt_{i+1}']
        assert bolt.val().distance(cover.val()) < 1e-5
        assert overlap(bolt, secondary) <= .001
        # The shank is inside the wheel's drilled land, not beside it.
        a = math.radians(60*i)
        drill = m.q_axial(m.FLYWHEEL_FACE+40, m.FLYWHEEL_FACE+49,
                          3.49, 126*math.cos(a), 126*math.sin(a))
        assert overlap(drill, bolt) > 295
        assert overlap(drill, secondary) <= .001
    shifted = cover.rotate((0, 0, 0), (1, 0, 0), 5)
    assert overlap(shifted, secondary) > 100


def test_bell_and_starter_envelope(parts):
    bell = m.q_bell()
    slave = parts['clutch_slave']
    assert slave.val().distance(bell.val()) < 1e-5
    assert overlap(slave, bell) <= .001
    # Enclose the entire cover sweep, independent of any sampled angle.
    face = m.FLYWHEEL_FACE + 52
    sweep = m.q_axial(face-1, face+31, 138)
    assert overlap(sweep, bell) <= .001
    assert overlap(sweep, m.accessory_details.starter(m)) <= .001


@pytest.mark.parametrize('released', [False, True])
def test_end_stops(parts, secondary, released):
    state = clutch.released_shapes(m) if released else parts
    assert state['clutch_diaphragm'].val().isValid()
    assert bounds(state['clutch_lining_front'])[1] == pytest.approx((-120, 120))
    for (k, a), (l, b) in itertools.combinations(state.items(), 2):
        assert overlap(a, b) <= .001, (k, l)
    for a, b in [('disc', 'hub'), ('disc', 'lining_front'), ('disc', 'lining_rear'),
                 ('pressure', 'cover'), ('pressure', 'diaphragm'), ('adjuster', 'cover'),
                 ('adjuster', 'diaphragm'), ('diaphragm', 'bearing'), ('bearing', 'slave')]:
        assert state['clutch_'+a].val().distance(state['clutch_'+b].val()) < 1e-5, (a, b)
    gap = .4 if released else 0
    for a, b in [(secondary, state['clutch_lining_front']),
                 (state['clutch_lining_rear'], state['clutch_pressure'])]:
        assert a.val().distance(b.val()) == pytest.approx(gap, abs=1e-5)
        assert overlap(a, b) <= .001
    assert bounds(state['clutch_bearing'])[0][0] == pytest.approx(
        m.FLYWHEEL_FACE + 82 - (2.4 if released else 0))
