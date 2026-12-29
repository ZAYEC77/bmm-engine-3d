"""Stationary guards at the engine end of the installed 02Q, in mm."""

import pytest

from models import build as m
from models.collision_audit import bounds, overlap, volume


@pytest.fixture(scope="module")
def casting():
    return m.block()


def test_separator_stack_and_alignment(casting):
    a, b = m.END_FACE, m.END_FACE + m.Q_PLATE
    plate = m.q_intermediate_plate()
    assert bounds(plate)[0] == pytest.approx((a, b))
    for part in (casting, m.q_bell(), m.sealing_flange(True)):
        assert overlap(part, plate) <= .001
        assert plate.val().distance(part.val()) == pytest.approx(0, abs=1e-6)
    assert overlap(casting, m.accessory_details.starter(m)) <= .001
    for _, y, z in m.GEARBOX_SEATS:
        assert overlap(plate, m.q_axial(a-1, b+1, 8, y, z)) <= .001
        assert overlap(plate, m.q_axial(a-1, b+1, 10, y, z)) > 40
    for y,z in m.Q_EARS:
        radius = 5 if (y,z) in m.PAN_BELL_SEATS else 6
        assert overlap(plate, m.q_axial(a-1, b+1, radius, y, z)) <= .001
        assert overlap(plate, m.q_axial(a-1, b+1, 10, y, z)) > 60


def test_starter_access_and_engine_side_coverage():
    a = m.END_FACE
    bell = m.q_bell()
    plate = m.q_intermediate_plate()
    # The pilot is open from the gearbox side, closed on the block side.
    bore = m.q_axial(a+m.Q_PLATE, a+96, 32, *m.Q_START)
    assert overlap(bell, bore) <= .001
    assert overlap(plate, bore) <= .001
    starter = m.accessory_details.starter(m)
    for y,z in m.Q_START_BOLTS:
        assert overlap(bell, m.q_axial(a-1, a+97, 6, y,z)) <= .001
        gauge = m.q_axial(a-1, a+96, 5, y,z)
        assert overlap(starter, gauge) == pytest.approx(volume(gauge), abs=.001)
    # Inspect both exposed sectors of the GLB from 1689d4f4. Check
    # the full thickness at the starter nose, ring and lower drum.
    for y,z in [m.Q_START, (-137,40), (-124,-53), (-115,-70),
                (-95,15), (-95,-15), (-66,-100)]:
        probe = m.q_axial(a, a+m.Q_PLATE, 4, y,z)
        assert overlap(plate, probe) == pytest.approx(volume(probe), abs=.001)


def test_differential_guard_and_service_opening(casting):
    p, q = m.q_intermediate_plate(), m.q_flywheel_shield()
    port = m.q_axial(m.END_FACE-3, m.END_FACE+1, 5, 117,-48)
    assert overlap(p, port) <= .001
    assert overlap(q, port) > 20
    for part in (p, m.q_bell(), m.q_angle(), casting, m.oil_sump()):
        assert overlap(q, part) <= .001
    assert q.val().distance(p.val()) == pytest.approx(0, abs=1e-6)


def test_clearance_of_rotating_and_service_parts():
    a = m.FLYWHEEL_FACE
    # Axially stepped continuous bound on the primary drum and ring gear.
    tools = (m.q_axial(a, a+12, 49), m.q_axial(a+12, a+35, 144),
             m.engine_speed_sender(), m.accessory_details.starter(m))
    for part in (m.q_intermediate_plate(), m.q_flywheel_shield()):
        for tool in tools:
            assert overlap(part, tool) <= .001
