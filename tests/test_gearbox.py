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
