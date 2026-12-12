import pytest
from models.build import M, RM, cap_bolt, main_cap, main_saddle, rod, rod_cap, rod_shell


@pytest.mark.parametrize('side', [-1, 1])
@pytest.mark.parametrize('kind', ['rod', 'main'])
def test_cap_bolt_seats(kind, side):
    bolt = cap_bolt(kind, side)
    assert bolt.val().isValid() and len(bolt.solids().vals()) == 1
    support = RM if kind == 'rod' else M
    assert bolt.val().Center().y == pytest.approx(side*support['bolt_offset'])
    cap = rod_cap() if kind == 'rod' else main_cap()
    others = [rod(), rod_shell(False)] if kind == 'rod' else [main_saddle()]
    for part in [cap, *others]:
        assert sum(s.Volume() for s in part.intersect(bolt).solids().vals()) < 1e-5
    # An inward shift must bring the flange into the bearing face.
    shifted = bolt.translate((0, 0, .1))
    assert sum(s.Volume() for s in cap.intersect(shifted).solids().vals()) > 1
