"""Installed rear drivetrain, 0BR and Haldex IV. All lengths in mm."""
import math

import cadquery as cq
import pytest

from models import awd, build as m
from models.collision_audit import bounds, overlap, scan


@pytest.fixture(scope='module')
def parts():
    return awd.shapes(m)


def test_installation_and_motion(parts):
    assert parts.keys() == awd.COLORS.keys() == awd.LABELS.keys()
    assert set(parts) == set(awd.FIXED) | set(awd.axes(m))
    assert not awd.FIXED.keys() & awd.axes(m).keys()
    assert awd.rear_axis(m) == (m.Q_AXLE[0]+2578, m.Q_AXLE[1]-m.HUB_DROP)
    assert awd.RATIO == pytest.approx(27/17)
    # 17 straight wheel revolutions, coupling engaged. The three groups
    # share motion only when the two plate packs have the same speed.
    for sign in (-1, 1):
        motion = awd.speeds(17*sign, 27*sign)
        assert motion.keys() == awd.axes(m).keys()
        for key, p in awd.axes(m).items():
            if key in awd.Y_AXIS:
                assert p == (m.Q_PROP_X, 0, m.Q_AXLE[1])
                assert motion[key] == pytest.approx(27*sign)
            else:
                assert p == (0, *awd.rear_axis(m))
                assert motion[key] == 17*sign
    disconnected = awd.speeds(0, 1)
    assert disconnected['awd_friction'] == 1
    assert disconnected['awd_cage'] == disconnected['awd_pinion'] == 0


def test_driveline_clearance(parts):
    assert scan(parts, {}, .001, static=True) == []
    neighbours = m.roll_bar(), m.front_carrier(), m.exhaust_front()
    for key in ('awd_front_tube', 'awd_front_flex'):
        for neighbour in neighbours:
            assert parts[key].val().distance(neighbour.val()) > 5, key


def test_load_path_and_mounts(parts):
    def check_chain(*keys):
        for k, l in zip(keys, keys[1:]):
            assert parts['awd_'+k].val().distance(parts['awd_'+l].val()) < 1e-5, (k, l)

    front = parts['awd_front_flex']
    spindle = m.q_prop_drive()
    assert overlap(front, spindle) <= .001
    assert front.val().distance(spindle.val()) < 1e-5
    check_chain('front_flex', 'front_tube', 'centre_cv', 'rear_tube', 'rear_flex',
                'input', 'friction', 'cage', 'pinion', 'crown', 'carrier')
    check_chain('centre_cv', 'centre_boot', 'rear_tube', 'bearing', 'hanger')
    check_chain('damper', 'rear_flex')
    check_chain('haldex_case', 'spring', 'piston', 'cage')
    check_chain('input', 'haldex_case', 'final_case')
    for part in ('pump', 'valve', 'filter', 'control', 'accumulator'):
        check_chain('haldex_case', part)
    for mount in ('front', 'left', 'right'):
        check_chain('final_case', 'mount_'+mount)
    for sat in ('upper', 'lower'):
        check_chain('carrier', sat)
    for side, sign, _ in awd.SIDES:
        check_chain(*(k+'_'+side for k in ('output', 'inner', 'shaft', 'outer', 'hub')))
        check_chain(*(k+'_'+side for k in ('inner', 'boot_in', 'shaft', 'boot_out', 'outer')))
        for end in ('inner','outer'):
            joint = parts['awd_'+end+'_'+side]
            assert sum(f.geomType()=='SPHERE' for f in joint.val().Faces()) >= 6
        check_chain('hub_'+side, 'hub_bolt_'+side)
        for i in range(1, 7):
            check_chain('inner_'+side, f'cv_bolt_{side}_{i}')
        # Verify actual track at the wheel seats and rear axle flange OD.
        hub = parts['awd_hub_'+side]
        x = m.FRAME_X + sign*(1514/2 + awd.WHEEL_OFFSET)
        y, z = awd.rear_axis(m)
        assert hub.val().isInside((x-sign, y+45, z))
        assert not hub.val().isInside((x+sign, y+45, z))
        flange = parts['awd_output_'+side]
        assert bounds(flange)[1] == pytest.approx((y-50, y+50))


@pytest.mark.parametrize('side,sign,length,offset', [('left', 1, 594, 212), ('right', -1, 631, 175)])
def test_rear_replacement_shafts(parts, side, sign, length, offset):
    # Independent GSP reference from the inner face to the stub end.
    flange = bounds(parts['awd_inner_'+side])[0][0 if sign > 0 else 1]
    outer = parts['awd_outer_'+side]
    tip = bounds(outer)[0][1 if sign > 0 else 0]
    assert (flange-m.FRAME_X)*sign == pytest.approx(offset)
    assert (tip-flange)*sign == pytest.approx(length)
    assert parts['awd_output_'+side].val().distance(parts['awd_final_case'].val()) < 1e-5
    y, z = awd.rear_axis(m)
    assert outer.val().isInside((tip-sign*45, y+29.74, z))
    assert not outer.val().isInside((tip-sign*45, y+29.76, z))
    assert outer.val().isInside((tip-sign*40.1, y+25, z))
    assert not outer.val().isInside((tip-sign*39.9, y+25, z))
    # 40 mm pin with a 2 mm lead at the shoulder.
    roots = []
    for face in outer.val().Faces():
        if face.geomType() != 'PLANE':
            continue
        _, u, v = face.Center().toTuple()
        if abs(math.hypot(u-y, v-z)-15.5) < 1e-5:
            roots.append(face.BoundingBox().xlen)
    assert len(roots) == 36
    assert roots == pytest.approx([38]*36)


def test_awd_step(parts, tmp_path):
    for key, q in parts.items():
        path = str(tmp_path / (key+'.step'))
        cq.exporters.export(q, path)
        restored = cq.importers.importStep(path).val()
        for obj in (q.val(), restored):
            assert obj.isValid() and len(obj.Solids()) == 1, key
        assert restored.Volume(tol=1e-8) == pytest.approx(
            q.val().Volume(tol=1e-8), rel=1e-6), key
