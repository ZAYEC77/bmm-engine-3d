import pytest
from models.build import XS, D, HEAD_Z, HM, S, block, cylinder_head, box
from models.collision_audit import overlap, volume

@pytest.mark.parametrize("x", XS)
def test_exterior_casting_reliefs(x):
    for q, y, z, height in (
        (block(), S['cast_block_model']['deck_width']/2, D-10, 4),
        (cylinder_head(), HM['head_width']/2, HEAD_Z+60, 16),
    ):
        assert q.val().isValid()
        assert len(q.solids().vals()) == 1
        pocket = box(4, 1, 1, (x, y-1, z))
        backing = box(4, 1, 1, (x, y-3, z))
        assert overlap(q, pocket) <= .001
        assert overlap(q, backing) == pytest.approx(volume(backing), rel=1e-6)
        land = box(4, 1, 1, (x, y-1, z+height/2+1))
        assert overlap(q, land) == pytest.approx(volume(land), rel=1e-6)


@pytest.mark.parametrize("x", XS)
def test_radiator_side_upper_head_casting_panels(x):
    head=cylinder_head()
    y=-HM['head_width']/2
    z=HEAD_Z+72
    assert head.val().isValid()
    assert len(head.solids().vals())==1
    pocket=box(4,1,1,(x,y+1,z))
    backing=box(4,1,1,(x,y+3,z))
    assert overlap(head,pocket)<=.001
    assert overlap(head,backing)==pytest.approx(volume(backing),rel=1e-6)
    for dz in (-10,10):
        land=box(4,1,1,(x,y+1,z+dz))
        assert overlap(head,land)==pytest.approx(volume(land),rel=1e-6)
