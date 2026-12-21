"""External shape and service clearances on the firewall side."""
import pytest

from models.build import (
    TM, box, egr_bypass_actuator_housing, egr_cooler, egr_feed_pipe,
    egr_feed_points, egr_motor_housing, exhaust_manifold_turbine_housing,
    intake_manifold, intake_plenum_center, turbine_center,
    turbo_compressor_housing,
)
from models.collision_audit import overlap


def test_rear_mount_clearances():
    inlet = intake_manifold()
    motor = egr_motor_housing()
    assert inlet.val().distance(motor.val()) > .5
    cooler, saddle = egr_cooler(), egr_bypass_actuator_housing()
    assert overlap(cooler, saddle) <= .001
    assert cooler.val().distance(saddle.val()) == pytest.approx(0, abs=1e-6)


def test_intake_rounded_shoulder_and_mount():
    q = intake_manifold()
    _, y, z = intake_plenum_center()
    # Outer roof corner relieved, flat retained at crown.
    assert overlap(q, box(1, 1, 1, (80, -y+22, z+20))) <= .001
    assert overlap(q, box(1, 1, 1, (80, -y, z+20))) > .99
    assert overlap(q, box(1, 1, 1, (57, -y+29, z))) <= .001
    assert overlap(q, box(1, 1, 1, (57, -y+29, z+4.5))) > .99


def test_outboard_scroll_crowns_and_egr_folds():
    _, y, z = turbine_center()
    for q, x, dy, dz in (
        (turbo_compressor_housing(), TM['turbo_compressor_x'], 44, 33),
        (exhaust_manifold_turbine_housing(), 5, 51, 4),
    ):
        assert overlap(q, box(1, 1, 1, (x, y+dy, z+dz))) > .99
    _, _, top, low, _ = egr_feed_points()
    x, y, z = low
    q = egr_feed_pipe()
    for i in range(-3, 4):
        mid = (top[2]+z)/2 + i*4
        assert overlap(q, box(1, 1, 1, (x+12, y, mid))) > .99
        assert overlap(q, box(.5, .5, .5, (x+12, y, mid+2))) <= .001
