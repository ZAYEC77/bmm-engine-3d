"""Check the KXU study in the installed engine frame, lengths in mm."""
from itertools import combinations
import math

import cadquery as cq
import pytest

from models import build as m, transaxle as tx
from models.collision_audit import bounds, overlap


@pytest.fixture(scope='module')
def gear():
    return tx.shapes(m)


def test_installed_inventory_and_step(gear, tmp_path):
    assert gear.keys() == tx.LABELS.keys() == tx.COLORS.keys() == tx.axes(m).keys()
    for name, part in gear.items():
        path = str(tmp_path / (name+'.step'))
        cq.exporters.export(part, path)
        restored = cq.importers.importStep(path)
        for q in (part, restored):
            assert q.val().isValid() and len(q.solids().vals()) == 1, name
        assert restored.val().Volume(tol=1e-8) == pytest.approx(
            part.val().Volume(tol=1e-8), rel=1e-6), name


def test_actual_teeth_and_shared_planes(gear):
    # Four straight flanks/lands per tooth on the outer contour.
    counts = {**{'fixed_'+k: v for k, v in zip('12345', [13, 23, 34, 45, 41])},
              **{'free_'+k: v for k, v in zip('123456R', [49, 48, 45, 41, 37, 34, 23])},
              'ring': 62, 'final_1': 16, 'final_2': 20}
    for key, count in counts.items():
        face = gear['gear_'+key].faces('>X').val()
        assert len(face.outerWire().Edges()) == 4*count, key
    for fixed, partners in [('1', '1'), ('2', '2'), ('3', '3'), ('4', '46'), ('5', '5')]:
        for k in partners:
            assert bounds(gear['gear_fixed_'+fixed])[0] == pytest.approx(
                bounds(gear['gear_free_'+k])[0])


def test_signed_ratios_and_positive_sleeve_contact(gear):
    assert tx.RATIOS == pytest.approx(dict(zip('123456R', [
        49/13, 48/23, 45/34, 41/45, 37/41, 34/45, -36*23/(13*14)])))
    neutral = tx.speeds(1, 0)
    assert neutral.keys() == gear.keys()
    assert neutral['gear_out_1'] == neutral['gear_out_2'] == neutral['gear_ring'] == 0
    assert neutral['gear_reverse'] == pytest.approx(-13/36)
    assert neutral['gear_free_R'] == pytest.approx(13*14/(36*23))
    for k, ratio in tx.RATIOS.items():
        final = 62/16 if k in '1234' else 62/20
        assert tx.FINAL[k] == pytest.approx(final)
        # Demand one full forward turn at the road in all seven selections.
        turns = tx.speeds(ratio*final, 1)
        sleeve, dx = tx.SHIFTS[k]
        free = 'gear_free_'+k
        assert turns[sleeve] == pytest.approx(turns[free])
        assert turns['gear_bevel_pinion'] == pytest.approx(27/17)
        assert turns['gear_left'] == turns['gear_right'] == turns['gear_carrier'] == 1
        assert tx.axes(m)[sleeve] == tx.axes(m)[free]
        moving = gear[sleeve]
        assert moving.val().distance(gear[free].val()) == pytest.approx(abs(dx))
        selected = moving.translate((dx, 0, 0))
        assert selected.val().distance(gear[free].val()) < 1e-5
        assert overlap(selected, gear[free]) <= .001
        # An extra mm of travel would drive the sleeve inside the wheel.
        assert overlap(selected.translate((math.copysign(1, dx), 0, 0)), gear[free]) > 1


def test_running_envelopes_and_case(gear):
    sweep = tx.swept(m)
    # Spider, pin and cage share a common phase. Use the actual cross
    # bores and pin in their mutual checks, the full OD for other bodies.
    rigid = set(gear)-set(sweep)
    assert rigid == {'gear_cross', 'gear_sat_a', 'gear_sat_b'}
    for key in rigid:
        assert tx.axes(m)[key] == tx.axes(m)['gear_carrier']
        for other in gear.keys()-{key}:
            assert overlap(gear[key], gear[other]) <= .001, (key, other)
    for (a, qa), (b, qb) in combinations(sweep.items(), 2):
        assert overlap(qa, qb) <= .001, (a, b)
    for casting in (m.q_case, m.q_angle, m.q_bell):
        shell = casting()
        for name, q in sweep.items():
            assert overlap(shell, q) <= .001, (casting.__name__, name)
    for name, seat in [('gear_right', m.q_right_drive()), ('gear_left', m.q_flange()),
                       ('gear_bevel_pinion', m.q_prop_drive()),
                       ('gear_bevel_ring', gear['gear_carrier'])]:
        assert seat.val().distance(gear[name].val()) < 1e-5
        assert overlap(seat, gear[name]) <= .001
