"""Check the reconstructed skin and estimated 02Q interface in engine mm."""
import cadquery as cq
import pytest

from models.build import (CORE_SEATS, END_FACE, GEARBOX_SEATS, Q_EARS,
                          UPPER_SEATS, XS, block, box, cyl, end_point, q_bell)
from models.collision_audit import overlap, volume


@pytest.fixture(scope="module")
def casting():
    return block()


def probes(parts):
    return cq.Workplane(obj=cq.Compound.makeCompound([p.val() for p in parts]))


def test_upper_bell_seats_and_centre_relief(casting):
    assert end_point(0, 0, 0) == (END_FACE, 0, 0)
    assert UPPER_SEATS == Q_EARS[:3]
    assert len(GEARBOX_SEATS) == 2
    assert len(set(Q_EARS)) == 8
    # A probe crosses the joint along X. Pilot radius is a visual
    # estimate shared by these seats, not a factory drill specification.
    pilots = probes(cyl(5.9, 23, end_point(4, y, z), 'x') for y,z in UPPER_SEATS)
    bell = q_bell()
    assert overlap(casting, pilots) <= .001
    assert overlap(bell, pilots) <= .001
    assert overlap(casting, bell) <= .001
    for part, depth in [(casting, 1), (bell, -1)]:
        seats = probes(box(1, 1, 1, end_point(depth, y+10, z)) for y,z in UPPER_SEATS)
        assert overlap(part, seats) == pytest.approx(volume(seats), abs=.001)
    assert overlap(casting, box(4, 20, 20, end_point(4, 0, 125))) <= .001
    back = box(1, 20, 20, end_point(12, 0, 125))
    assert overlap(casting, back) == pytest.approx(volume(back), abs=.001)


def test_cup_surrounds_and_deck_returns(casting):
    seats = probes(cyl(13.9, 10, (x, y+1, z), 'y') for x,y,z in CORE_SEATS)
    assert overlap(casting, seats) <= .001
    edges = probes([box(.6, 1, 1, (x+15.4, y+3, z)) for x,y,z in CORE_SEATS] +
                   [box(1, 1, 1, (x, side*55, 218)) for x in XS for side in (-1,1)])
    assert overlap(casting, edges) == pytest.approx(volume(edges), abs=.001)


def test_post_roots_flare_towards_jacket(casting):
    roots = probes([box(.5, .5, .5, (-152+11, -52, 198)),
                    box(.5, .5, .5, (69-11, 52, 182))])
    assert overlap(casting, roots) == pytest.approx(volume(roots), abs=.001)
