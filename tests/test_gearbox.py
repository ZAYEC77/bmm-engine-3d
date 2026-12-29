"""Reference 02Q exterior and layout checks. Dimensions in mm."""
import pytest

from models.build import (
    END_FACE, GEARBOX_SEATS, Q_AXLE, Q_START, air_filter_to_turbo_duct,
    cyl, gearbox_shapes, hot_section, turbo_oil_line,
)
from models.collision_audit import bounds, overlap


@pytest.fixture(scope="module")
def parts():
    return gearbox_shapes()


def test_castings_and_seats(parts):
    for name, part in parts.items():
        assert part.val().isValid() and len(part.val().Solids()) == 1, name
    for parent, child in [('bell', 'case'), ('case', 'cover'), ('cover', 'cap'),
                          ('case', 'mount'), ('case', 'selector'), ('case', 'flange'),
                          ('bell', 'bleeder')]:
        a, b = parts['q02_'+parent], parts['q02_'+child]
        assert a.val().distance(b.val()) < 1e-5, (parent, child)
    bell = parts['q02_bell']
    assert bounds(bell)[0][0] == pytest.approx(END_FACE)
    for x, y, z in GEARBOX_SEATS:
        assert overlap(bell, cyl(8, 22, (x, y, z), 'x')) <= .001
        assert overlap(bell, cyl(10, 22, (x, y, z), 'x')) > 900
    for center, radius, length in [(Q_AXLE, 21, 42), (Q_START, 32, 96)]:
        assert overlap(bell, cyl(radius, length, (END_FACE+length/2, *center), 'x')) <= .001


def test_swept_flywheel_and_service_clearance(parts):
    bell = parts['q02_bell']
    # Continuous solid gauge includes the full 144 mm starter tooth radius.
    gauge = cyl(145, 50, (END_FACE+38, 0, 0), 'x')
    assert overlap(bell, gauge) <= .001
    pipe = hot_section(1)
    for name, other in [('bell', pipe), ('case', pipe), ('bell', turbo_oil_line(True)),
                        ('selector', air_filter_to_turbo_duct())]:
        assert parts['q02_'+name].val().distance(other.val()) >= 5, name


def test_hot_riser_reserves_right_axle_corridor():
    # Static layout gauge only, not a CV housing or a suspension sweep.
    from models.build import compressor_band
    gauge = cyl(30, 380, (END_FACE-190, *Q_AXLE), 'x')
    for part in (hot_section(0), compressor_band(), hot_section(1)):
        assert overlap(gauge, part) <= .001
        assert gauge.val().distance(part.val()) >= 5


def test_angle_drive_register_and_lugs(parts):
    from models.build import Q_ANGLE_LUGS
    y, z = Q_AXLE
    housing = parts['q02_angle']
    assert overlap(housing, cyl(21.9, 200, (104, y, z), 'x')) <= .001
    for dy, dz in Q_ANGLE_LUGS:
        pilot = cyl(5.4, 53, (END_FACE+10, y+dy, z+dz), 'x')
        for key in ('q02_angle', 'q02_bell'):
            assert overlap(parts[key], pilot) <= .001
        assert overlap(housing, cyl(8, 10, (END_FACE-6, y+dy, z+dz), 'x')) > 500


def test_angle_drive_mating_faces(parts):
    from models.build import block, Q_PROP_FACE, Q_RIGHT_FACE, Q_SUPPORT_Z, Q_SUPPORT_X
    housing = parts['q02_angle']
    support = parts['q02_support']
    for key in ('q02_right', 'q02_prop', 'q02_support', 'q02_bell'):
        assert housing.val().distance(parts[key].val()) < 1e-5, key
        assert overlap(housing, parts[key]) <= .001, key
    casting = block()
    assert support.val().distance(casting.val()) < 1e-5
    assert overlap(support, casting) <= .001
    for z in Q_SUPPORT_Z:
        gauge = cyl(4.2, 30, (Q_SUPPORT_X, 114, z), 'y')
        for part in (support, housing, casting):
            assert overlap(part, gauge) <= .001
    assert bounds(parts['q02_prop'])[1][1] == pytest.approx(Q_PROP_FACE)
    assert bounds(parts['q02_right'])[0][0] == pytest.approx(Q_RIGHT_FACE)


def test_charge_crossing_above_bell_and_inboard_of_selector(parts):
    from models.build import compressor_band, hot_sections
    housing = parts['q02_angle']
    for part in (hot_section(0), compressor_band(), hot_section(1)):
        assert part.val().distance(housing.val()) >= 5
    _, riser, _ = hot_sections()
    # The first crossing of the mating plane is above the bevel drive.
    assert riser[0][0] < END_FACE < riser[1][0]
    assert min(p[2] for p in riser[:2]) - 22 > bounds(housing)[2][1] + 5
    # Over the clutch, then ahead of the starter before dropping below Z=0.
    top, front = riser[2:4]
    assert top[1] > 0 > front[1]
    assert min(top[2], front[2]) - 23 > 174 + 5
    assert top[0] + 27 < bounds(parts['q02_selector'])[0][0]
    assert all(y < Q_START[0]-40 for x,y,z in riser if z <= 0)
    pipe = hot_section(1).val()
    for name in ('q02_selector', 'q02_bleeder', 'q02_mount'):
        assert pipe.distance(parts[name].val()) >= 5, name
    assert pipe.distance(air_filter_to_turbo_duct().val()) >= 5
    assert pipe.distance(turbo_oil_line(True).val()) >= 5


@pytest.mark.parametrize('key', [
    'q02_angle', 'q02_prop', 'q02_right', 'q02_support',
    'q02_intermediate_plate', 'q02_flywheel_shield',
])
def test_gearbox_step_roundtrip(parts, key, tmp_path):
    import cadquery as cq
    path = str(tmp_path / (key + '.step'))
    cq.exporters.export(parts[key], path)
    restored = cq.importers.importStep(path)
    assert restored.val().isValid() and len(restored.solids().vals()) == 1
    assert restored.val().Volume(tol=1e-8) == pytest.approx(
        parts[key].val().Volume(tol=1e-8), rel=1e-6)
