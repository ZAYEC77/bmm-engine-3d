"""Local section probes in the photo-derived exterior, dimensions in mm."""
import cadquery as cq
import pytest

from models.build import block, box, cyl
from models.collision_audit import overlap, volume


@pytest.fixture(scope="module")
def casting():
    return block()


def check_sections(casting, material, voids):
    # Disjoint probes. A shortfall in any material probe or interference
    # with any empty probe cannot be cancelled by another station.
    def group(probes):
        return cq.Workplane(obj=cq.Compound.makeCompound([q.val() for q in probes]))

    solid = group(material)
    assert overlap(casting, solid) == pytest.approx(volume(solid), abs=.001)
    assert overlap(casting, group(voids)) <= .001


def test_manifold_recesses_leave_five_mm_wall(casting):
    bays = [(-123, -48), (-51, -45), (32, -48), (117, -38), (69, 25)]
    check_sections(casting,
                   [box(2, 4.9, 2, (x, 89.5, z)) for x, z in bays],
                   [box(2, 2, 2, (x, 93.5, z)) for x, z in bays])


def test_rib_paths_differ_on_opposing_faces(casting):
    webs = [(31, 98, 20.5), (25, -98, 20.5), (-94, -98, 20.5)]
    check_sections(casting,
                   [box(1, 1, 1, pt) for pt in webs],
                   [box(1, 1, 1, (x, -y, z)) for x, y, z in webs])


def test_drafted_shoulder_and_blind_seats(casting):
    panels = [(-132, -62), (-44, -62), (44, 62), (132, 62)]
    seats = [(145, 1, -78), (-12, 1, 52), (-68, -1, -11)]
    check_sections(casting,
                   [box(1, 1, 1, (x, y, 94)) for x, y in panels] +
                   [cyl(3, 1, (x, side*95, z), 'y') for x, side, z in seats],
                   [box(1, 1, 1, (x, y, 115)) for x, y in panels] +
                   [cyl(4, 10, (x, side*102, z), 'y') for x, side, z in seats])
