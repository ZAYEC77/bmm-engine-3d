"""Regression checks for the estimated exterior of the BMM head."""
import pytest

from models.build import (CAM_Z, HEAD_Z, XS, box, cam_seal, cylinder_head,
                          glow_plug, head_outlet, mixing_tube, oil_ring,
                          rear_guard, tandem_pump_housing)
from models.collision_audit import overlap, placed, volume


@pytest.fixture(scope='module')
def head():
    return cylinder_head()


@pytest.mark.parametrize('side', [-1, 1])
def test_end_wall_and_recess(head, side):
    # Two different end profiles but a continuous wall behind both fields.
    y = 29 if side < 0 else 43
    for depth, solid in ((1, False), (4, True)):
        probe = box(1, 2, 2, (side*(190-depth), y, HEAD_Z+35))
        assert overlap(head, probe) == pytest.approx(volume(probe) if solid else 0, abs=.001)
    # The bearing web alone used to leave this upper land unsupported.
    land = box(1, 1, 1, (side*189, -30, HEAD_Z+81))
    assert overlap(head, land) == pytest.approx(volume(land), abs=.001)


def test_end_fittings(head):
    seal = placed(cam_seal(), (-187, 0, CAM_Z))
    water = oil_ring(18, 12, 2, (191, -32, HEAD_Z+9), 'x')
    for item in (seal, water, head_outlet(), tandem_pump_housing(), rear_guard()):
        assert overlap(head, item) <= .001
        assert head.val().distance(item.val()) < 1e-6
    assert overlap(head, mixing_tube()) <= .001
    for y in (-48, -16):
        pilot = box(5, 2, 2, (187, y, HEAD_Z+9))
        assert overlap(head, pilot) <= .001


@pytest.mark.parametrize('x', XS)
def test_front_plug_lands(head, x):
    assert overlap(head, placed(glow_plug(), (x, 0, HEAD_Z))) <= .001
    # No second row of eight fictitious drilled bosses.
    for dx in (-26, 26):
        assert overlap(head, box(3, 2, 3, (x+dx, -69, HEAD_Z+17))) <= .001
    root = box(1, 1, 1, (x+7, -67, HEAD_Z+21))
    assert overlap(head, root) == pytest.approx(volume(root), abs=.001)
