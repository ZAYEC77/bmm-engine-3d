"""Exterior sections picked in the engine frame, estimated millimetres."""
import pytest

from models.build import block


@pytest.fixture(scope="module")
def casting():
    return block().solids().val()


def test_filter_side_arch_and_rear_rail(casting):
    # The front return rises over the pan. Only the rear land stays low.
    assert casting.isInside((96, -99, -79))
    assert not casting.isInside((96, -99, -95))
    assert casting.isInside((96, 99, -95))


def test_draft_and_support_seat(casting):
    # A section four mm above the horizontal web misses its narrow crest.
    assert casting.isInside((-47, 94, -7))
    assert not casting.isInside((-47, 101, -7))
    assert casting.isInside((-47, 101, -11))
    # Keep the turbo stay on the original face between raised shoulders.
    assert casting.isInside((-110, 94, 68))
    assert not casting.isInside((-110, 98, 68))
    assert casting.isInside((-85, 98, 68))


def test_thermostat_buttress_and_manifold_band(casting):
    assert casting.isInside((-68, -66, 125))
    assert not casting.isInside((-68, 66, 125))
    assert casting.isInside((22, 54, 132))
    assert casting.isInside((-149, -57, 161))
