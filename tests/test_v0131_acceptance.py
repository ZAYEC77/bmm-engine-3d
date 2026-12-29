"""Final v0.13.1 refinement acceptance checks; no OEM accuracy claim."""
import pytest
import cadquery as cq

from models.build import (
    block, oil_sump, oil_filter_adapter, accessory_mount_bracket,
    exhaust_manifold_turbine_housing, turbo_compressor_housing,
    egr_valve_and_pipe, turbo_support, turbine_center, turbo_swept_envelope,
    turbo_world, turbo_center_housing, oil_sump_gasket,
)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import overlap, volume, prepare, moving


REFINED = {
    "block": block,
    "oil_sump": oil_sump,
    "oil_filter_adapter": oil_filter_adapter,
    "accessory_mount_bracket": accessory_mount_bracket,
    "exhaust_manifold_turbine_housing": exhaust_manifold_turbine_housing,
    "turbo_compressor_housing": turbo_compressor_housing,
    "egr_valve_and_pipe": egr_valve_and_pipe,
    "turbo_support": turbo_support,
}


@pytest.mark.parametrize("name", sorted(REFINED))
def test_refined_casting_step_roundtrip(tmp_path, name):
    original = REFINED[name]()
    assert original.val().isValid()
    assert len(original.solids().vals()) == 1
    path = tmp_path / (name + ".step")
    cq.exporters.export(original, str(path))
    restored = cq.importers.importStep(str(path))
    assert restored.val().isValid()
    assert len(restored.solids().vals()) == 1
    a, b = volume(original), volume(restored)
    assert a > 0
    if abs(a-b) > a*1e-6:
        precise = lambda q: sum(s.Volume(tol=1e-9) for s in q.solids().vals())
        a, b = precise(original), precise(restored)
    assert b == pytest.approx(a, rel=1e-6)
    for bound in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax"):
        assert getattr(restored.val().BoundingBox(), bound) == pytest.approx(
            getattr(original.val().BoundingBox(), bound), abs=1e-5)


def test_refined_assembly_interfaces():
    for a, b in (
        (oil_sump(), oil_sump_gasket()),
        (oil_filter_adapter(), block()),
        (accessory_mount_bracket(), block()),
        (exhaust_manifold_turbine_housing(), turbo_center_housing()),
        (turbo_compressor_housing(), turbo_center_housing()),
        (turbo_support(), block()),
        (turbo_support(), exhaust_manifold_turbine_housing()),
    ):
        assert overlap(a, b) <= .001
        assert a.val().distance(b.val()) == pytest.approx(0, abs=1e-6)
    swept = turbo_world(turbo_swept_envelope())
    for fn in (exhaust_manifold_turbine_housing, turbo_compressor_housing,
               turbo_center_housing, turbo_support):
        assert overlap(swept, fn()) <= .001


@pytest.mark.parametrize("angle", (0, 180, 360, 540, 720))
def test_refined_assembly_inventory_and_layout(angle):
    fixed, templates, shaft = prepare()
    movers = moving(templates, shaft, angle)
    assert not set(fixed) & set(movers)
    assert len(fixed) + len(movers) == AUDIT_INSTANCES
    assert set(REFINED) <= set(fixed)
    assert turbine_center()[1] == 195
    assert fixed["oil_filter_adapter"].val().BoundingBox().ymax < 0
    assert fixed["accessory_mount_bracket"].val().BoundingBox().ymax < 0
