"""Installed oil service interfaces for the 2.0 PD and manual 02Q."""
import cadquery as cq
import pytest

from models import build as m
from models.collision_audit import overlap, placed


@pytest.fixture(scope="module")
def parts():
    hw = m.oil_hardware()
    return {name: placed(hw[key], pos) for key, name, pos in m.oil_hardware_poses()}


def contact(a, b):
    assert a.val().distance(b.val()) == pytest.approx(0, abs=1e-6)
    assert overlap(a, b) <= .001


def test_pan_seal_tracks_inside_all_twenty_through_holes():
    # A continuous applied bead has one interior opening. A sheet with
    # twenty punched screw holes would have a different face topology.
    bead = m.oil_sump_gasket()
    top = bead.faces(">Z").val()
    assert len(top.innerWires()) == 1
    assert bead.val().isValid() and len(bead.val().Solids()) == 1
    z = m.sump_top() + m.LM["gasket_thickness"] / 2
    for x, y in m.PAN_FIXINGS:
        end = abs(x) == 193
        dx = 4.5 * (1 if x > 0 else -1) if end else 0
        dy = 0 if end else 4.5 * (1 if y > 0 else -1)
        assert bead.val().isInside((x-dx, y-dy, z))
        assert not bead.val().isInside((x+dx, y+dy, z))
    clearance = cq.Compound.makeCompound(
        [m.cyl(3.4, 2, (x, y, z)).val() for x, y in m.PAN_FIXINGS])
    assert overlap(bead, cq.Workplane(obj=clearance)) <= .001


def test_lower_02q_screws_seat_through_bell_and_enter_pan(parts):
    bell, pan = m.q_bell(), m.oil_sump()
    contact(bell, pan)
    for i, (y, z) in enumerate(m.PAN_BELL_SEATS, 1):
        fastener = parts[f"pan_bell_screw_{i}"]
        contact(fastener, bell)
        assert fastener.val().BoundingBox().xmin == pytest.approx(
            m.END_FACE + m.PAN_BELL_DEPTH - 50)
        assert overlap(fastener, pan) <= .001
        # Check annular backing around the blind shank, not an air gap.
        pilot = m.cyl(5, 10, (m.END_FACE-5, y, z), "x")
        boss = m.oil_ring(16, 11, 8, (m.END_FACE-5, y, z), "x")
        assert overlap(pan, pilot) <= .001
        assert overlap(pan, boss) == pytest.approx(boss.val().Volume(), rel=1e-6)


def test_profiled_gasket_and_four_holder_bosses(parts):
    adapter, casting = m.oil_filter_adapter(), m.block()
    sheet = parts["holder_seal"]
    for part in (adapter, casting):
        contact(sheet, part)
    for i, (x, z) in enumerate(m.FILTER_FIXINGS, 1):
        screw = parts[f"holder_screw_{i}"]
        contact(screw, adapter)
        assert overlap(screw, sheet) <= .001
        assert overlap(screw, casting) <= .001
        web = m.oil_ring(9, 8, 3, (x, -90, z), "y")
        assert overlap(casting, web) == pytest.approx(web.val().Volume(), rel=1e-6)
    for tool in (m.filter_feed_void(), m.filter_return_void()):
        assert overlap(sheet, tool) <= .001


def test_filter_standpipe_register(parts):
    adapter, cap = m.oil_filter_adapter(), m.oil_filter_cap()
    for ring in ("cap_seal", "cap_stem_seal"):
        contact(parts[ring], cap)
        contact(parts[ring], adapter)
    assert overlap(cap, m.filter_return_void()) <= .001
    bore = m.cyl(6.4, 140, (*m.LM["filter_xy"], 102))
    assert overlap(cap, bore) <= .001


def test_cooler_both_seals_and_separate_oil_and_coolant_ducts(parts):
    adapter = m.oil_filter_adapter()
    cooler, plug = parts["plate_cooler"], parts["cooler_plug"]
    for ring, seat in [("cooler_seal", adapter), ("cooler_plug_seal", plug)]:
        contact(parts[ring], seat)
        contact(parts[ring], cooler)
    contact(cooler, adapter)
    contact(cooler, plug)
    assert overlap(adapter, plug) <= .001
    for x, y in m.COOLER_PORTS:
        probe = m.cyl(4.4, 80, (x, y, -20))
        for part in (adapter, cooler, parts["cooler_seal"], plug):
            assert overlap(part, probe) <= .001
    for y, z, radius in [(-170, -52, 5.9), (-148, -62, 3.9)]:
        probe = m.cyl(radius, 28, (100, y, z), "x")
        assert overlap(cooler, probe) <= .001
    partition = m.box(21, 3, 6, (100, -158, -57))
    assert overlap(cooler, partition) == pytest.approx(partition.val().Volume(), rel=1e-6)


def test_filter_adapter_assembly_step(tmp_path):
    # A tangent edge in the clean return passed the pre-export checks but
    # invalidated the adapter in the assembled STEP after re-import.
    adapter = m.oil_filter_adapter()
    assembly = cq.Assembly(name='filter')
    assembly.add(adapter, name='oil_filter_adapter')
    step = str(tmp_path/'filter.step')
    assembly.export(step)
    readback = cq.importers.importStep(step).val()
    assert readback.isValid() and len(readback.Solids()) == 1
    assert readback.Volume(tol=1e-8) == pytest.approx(
        adapter.val().Volume(tol=1e-8), rel=1e-6)
