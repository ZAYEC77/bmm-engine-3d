"""External cooling interfaces, dimensions estimated in mm."""
import cadquery as cq
import pytest

from models.build import (block, cooling_shapes, cylinder_head, gallery_drill,
                          pump_return_cores)
from models.collision_audit import overlap


@pytest.fixture(scope='module')
def parts():
    return cooling_shapes()


def test_cooling_interfaces(parts):
    for chain in (
        'flange_seal coolant_flange radiator_upper radiator radiator_lower thermostat_housing',
        'thermostat_housing coolant_bypass radiator_upper',
        'radiator tank_vent expansion_tank tank_return radiator_lower',
        'tank_cap expansion_tank',
        'coolant_flange g62_seal g62 g62_clip',
        'thermostat_housing thermostat thermostat_seal',
    ):
        names = chain.split()
        for a, b in zip(names, names[1:]):
            assert parts[a].val().distance(parts[b].val()) < 1e-6, (a, b)
            assert overlap(parts[a], parts[b]) <= .001, (a, b)


def test_water_passages(parts):
    casting = block()
    for a, b in pump_return_cores():
        assert overlap(casting, gallery_drill(a, b, 3.49)) <= .001
    assert casting.val().distance(parts['thermostat_housing'].val()) < 1e-6
    assert cylinder_head().val().distance(parts['flange_seal'].val()) < 1e-6


def test_cooling_step(parts, tmp_path):
    for name, part in parts.items():
        assert part.val().isValid() and len(part.solids().vals()) == 1, name
        path = str(tmp_path / (name+'.step'))
        cq.exporters.export(part, path)
        restored = cq.importers.importStep(path)
        assert restored.val().isValid() and len(restored.solids().vals()) == 1, name
        assert restored.val().Volume(tol=1e-9) == pytest.approx(
            part.val().Volume(tol=1e-9), rel=1e-6), name


def test_two_distinct_heat_exchangers(parts):
    from models.build import alternator_housing, charge_shapes
    for item in [alternator_housing(), *charge_shapes().values()]:
        assert parts['radiator'].val().distance(item.val()) > .1
