"""Removable lubrication hardware, common to CAD, viewer and interference checks."""
from collections import Counter

import pytest

from models.build import (oil_hardware, oil_hardware_poses, oil_filter_adapter,
                          oil_sump, pump_poses)
from models.collision_audit import placed


@pytest.fixture(scope='module')
def hardware():
    return oil_hardware()


def test_oil_installation(hardware):
    poses = list(oil_hardware_poses())
    counts = Counter(k for k, _, _ in poses)
    assert set(counts) == set(hardware)
    assert len(poses) == len({n for _, n, _ in poses}) == 56
    assert counts['pan_screw'] == 20
    assert counts['holder_screw'] == 4
    assert counts['sender_screw'] == 3
    assert counts['pump_dowel'] == 2
    assert counts['pan_bell_screw'] == 2
    assert counts['cooler_seal'] == counts['cooler_plug_seal'] == 1
    assert counts['cap_stem_seal'] == counts['cap_seal'] == counts['holder_seal'] == 1
    for name, q in hardware.items():
        assert q.val().isValid(), name
        assert len(q.solids().vals()) == 1, name


def test_service_seats(hardware):
    adapter, pan = oil_filter_adapter(), oil_sump()
    for name, seat in [('plate_cooler', adapter), ('switch_seal', adapter),
                       ('level_sender', pan), ('drain_washer', pan), ('dip_guide', hardware['dip_seal'])]:
        assert hardware[name].val().distance(seat.val()) == pytest.approx(0, abs=1e-6)
    for key, name, loc in oil_hardware_poses():
        if key == 'holder_screw':
            screw = placed(hardware[key], loc).val()
            assert screw.distance(adapter.val()) == pytest.approx(0, abs=1e-6), name
            assert sum(s.Volume() for s in screw.intersect(adapter.val()).Solids()) <= .001


def test_sprocket_fastener_tracks_shaft():
    for angle in range(0, 721, 15):
        poses = {k: (loc, phase) for k, _, loc, phase in pump_poses(angle)}
        bolt, phase = poses['pump_sprocket_bolt']
        shaft, drive_phase = poses['oil_pump_drive_gear']
        assert bolt[1:] == shaft[1:]
        assert phase == drive_phase


def test_pickup_seal_seats_between_pump_and_tube(hardware):
    from models.build import oil_pickup_tube, oil_pump_housing, pump_suction_void
    from models.collision_audit import overlap
    seal = hardware['pickup_seal']
    for part in (oil_pickup_tube(), oil_pump_housing()):
        assert overlap(part, seal) <= .001
        assert part.val().distance(seal.val()) == pytest.approx(0, abs=1e-6)
    assert overlap(pump_suction_void(), seal) <= .001


def test_dipstick_runs_through_the_block_and_clears_tray_and_pan(hardware):
    from models import build as m
    from models.collision_audit import overlap

    tip = m.dip_end(m.DIP_TIP_Z)
    # Overall aftermarket reference follows the bent centerline to grip top.
    stick = hardware['oil_dipstick']
    top = stick.val().BoundingBox().zmax
    assert m.dip_route(top, tip).Length() == pytest.approx(616, abs=.01)
    assert stick.solids().val().isInside((tip.x, tip.y, tip.z + 1))
    assert tip.z < hardware['windage_tray'].val().BoundingBox().zmin
    for part in (hardware['dip_guide'], hardware['windage_tray'], m.oil_sump()):
        assert overlap(stick, part) <= .001
        assert part.val().distance(stick.val()) > .15
    funnel = hardware['dip_funnel']
    for part in (hardware['dip_guide'], stick):
        assert overlap(part, funnel) <= .001
        assert part.val().distance(funnel.val()) == pytest.approx(0, abs=1e-6)


def test_guide_seats_at_two_crankcase_interfaces(hardware):
    from models import build as m
    from models.collision_audit import overlap, volume

    # Inspect the front wall around the tilted bore and the drilled lug.
    wall = m.block().intersect(m.box(54, 82, 188, (0, -92, -12)))
    seal, guide = hardware['dip_seal'], hardware['dip_guide']
    for part in (seal, guide):
        assert overlap(wall, part) <= .001
        assert part.val().distance(wall.val()) == pytest.approx(0, abs=1e-6)
    seat = m.dip_section(9.6, 0, 5, 6.35)
    assert overlap(wall, seat) == pytest.approx(volume(seat), rel=1e-6)
    assert overlap(wall, m.dip_section(2, -4, 99)) <= .001
    assert overlap(wall, hardware['oil_dipstick']) <= .001
    pilot = m.cyl(3.2, 14, (4, -106, 52), 'y')
    for part in (guide, wall):
        assert overlap(part, pilot) <= .001
