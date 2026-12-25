"""BMM 4×4 fuel service interfaces with the 1K0 127 400 K housing."""
import math

import pytest
from models import build as m
from models import vehicle_details as v
from models.collision_audit import overlap


@pytest.fixture(scope='module')
def fuel():
    return {**m.tandem_fuel_shapes(), **v.fuel(m)}


def seated(left, right):
    assert left.val().distance(right.val()) < 1e-6
    assert overlap(left, right) <= .001


def test_pu936_dimensions_and_end_seats(fuel):
    core = fuel['fuel_filter_core']
    paper = fuel['fuel_filter_element']
    bounds = core.val().BoundingBox()
    assert (bounds.xlen, bounds.ylen, bounds.zlen) == pytest.approx((84, 84, 116))
    x, y, z = m.fuel_filter_center()
    assert overlap(core, m.cyl(9.5, 118, (x, y, z))) <= .001
    assert overlap(core, m.cyl(9.7, 118, (x, y, z))) > 900
    # Radial galleries inside the pleats, with full support between rows.
    _, lower, upper, top = m.fuel_filter_cap_levels()
    assert overlap(core, m.cyl(3, 26, (x, y, (lower+upper)/2), 'x')) <= .001
    assert overlap(core, m.cyl(3, 26, (x, y, (lower+upper)/2+8), 'x')) > 100
    assert paper.val().BoundingBox().zmax == pytest.approx(upper)
    assert paper.val().BoundingBox().zmin == pytest.approx(lower)
    assert top - upper > 3
    for other in ('fuel_filter_housing', 'fuel_filter_lid', 'fuel_filter_element'):
        seated(core, fuel[other])


def test_lid_radial_seal_and_separate_return_passage(fuel):
    lid = fuel['fuel_filter_lid']
    x, y, _ = m.fuel_filter_center()
    top = m.AM['fuel_filter_top']
    span = m.AM['tandem_fuel_port_y']
    radius = m.AM['fuel_filter_diameter']/2 - m.AM['fuel_filter_wall']
    # The seal reaches the canister, with relief above it.
    assert overlap(lid, m.cyl(.3, 1, (x+radius-.4, y, top-7))) > .26
    assert overlap(lid, m.cyl(.3, 1, (x+radius-.4, y, top-4))) <= .001
    # Feed to the tandem pump and return to the tank are independent.
    for tool in (m.cyl(2.9, span, (x, y+span/2, top-6), 'y'),
                 m.cyl(2.9, 22, (x+11, y-span, top-6), 'x'),
                 m.cyl(2.9, 21, (x, y, top-16.5)),
                 m.cyl(2.9, 35, (x+22, y+span, top+3))):
        assert overlap(lid, tool) <= .001
    assert overlap(lid, m.cyl(2, .8, (x+11, y-span, top-11))) > 9


@pytest.mark.parametrize('feed,key', [(True, 'tank_feed'), (False, 'tank_return_fuel')])
def test_hollow_vehicle_lines_meet_lift_and_lid(fuel, feed, key):
    tube = fuel[key]
    assert tube.val().isValid() and len(tube.solids().vals()) == 1
    assert overlap(tube, v.tank_sweep(m, feed, 2.9)) <= .001
    path = v.tank_line_points(m, feed)
    for part, (x, y, z) in (('fuel_filter_lid', path[0]), ('tank_lift', path[-1])):
        seated(tube, fuel[part])
        assert overlap(fuel[part], m.cyl(2.9, 20, (x, y, z-8))) <= .001


def test_only_return_uses_the_cooler(fuel):
    cooler = fuel['diesel_cooler']
    seated(cooler, fuel['tank_return_fuel'])
    assert overlap(fuel['tank_return_fuel'], fuel['tank_feed']) <= .001
    x, y, z = v.cooler_path()[0]
    assert fuel['tank_feed'].val().distance(cooler.val()) > 10
    assert overlap(cooler, m.cyl(5, 160, (x, y-150, z), 'y')) <= .001
    assert overlap(cooler, m.cyl(6, 160, (x, y-150, z), 'y')) > 5300


def test_g81_tip_reaches_the_return_only(fuel):
    sender = fuel['g81']
    seated(sender, fuel['fuel_return_line'])
    assert overlap(sender, fuel['fuel_supply_line']) <= .001
    x, y, z = m.fuel_sender_center()
    assert overlap(sender, m.cyl(1, 1, (x, y, z+2.5))) > 3
    assert overlap(sender, m.cyl(1.95, 36, (x, y, z), 'x')) <= .001


def test_fuel_overlay_tracks_match_the_seats_and_physical_bends():
    clean, dirty, back, feed, ret = m.fuel_extensions()
    assert clean[2][0] == m.fuel_line_points(True)[-1]
    assert back[2][0] == m.fuel_line_points(False)[-1]
    for (_, direction, lid), (key, supply, line) in ((dirty, feed), (back, ret)):
        assert direction == supply
        assert key == ('tank_feed' if supply else 'tank_return_fuel')
        assert lid[-1] == line[0]
        assert line[-1] == v.tank_line_points(m, supply)[-1]
        actual = sum(m.formed_hose(pts, radius).Length()
                     for pts, radius in v.tank_line_sections(m, supply))
        length = sum(math.dist(a, b) for a, b in zip(line, line[1:]))
        assert length == pytest.approx(actual, rel=.00025)
