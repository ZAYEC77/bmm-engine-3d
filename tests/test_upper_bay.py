from models import build as m
from models.collision_audit import overlap


def seated(a, b):
    assert a.val().distance(b.val()) < 1e-5
    assert overlap(a, b) <= .001


def test_airbox_and_battery():
    battery = m.battery()
    snorkel = m.vehicle_details.duct(m)
    assert abs(snorkel.val().BoundingBox().ymin + 397) < .001
    seated(snorkel, m.air_filter_box())
    seated(m.air_filter_lid(), m.air_filter_box())
    seated(battery, m.accessory_details.side_mount(m, False))
    assert battery.val().distance(m.air_filter_lid().val()) > 1
    assert battery.val().distance(m.vehicle_details.electrics(m)['fuse_box'].val()) > 1


def test_upper_comb():
    parts = m.cooling_details.bleed_parts(m)
    for x in m.VENT_CLIPS:
        clip = parts['pipe_clip'].translate((x, m.VENT_Y, m.VENT_Z))
        assert len(clip.solids().vals()) == 1
        for tube in (parts['upper_pipe'], m.fuel_line(True), m.fuel_line(False)):
            seated(clip, tube)
    sender = m.vehicle_details.fuel_sender(m)
    seated(sender, m.fuel_line(False))
    assert overlap(sender, parts['upper_pipe']) <= .001
    assert overlap(sender, m.fuel_line(True)) <= .001


def test_washer_neck_and_cap():
    tank = m.washer_tank()
    seated(tank, m.washer_cap())
    assert overlap(tank, m.service_sweep(m.washer_inlet(), 12.9, 19)) <= .001
    assert overlap(tank, m.fuel_filter_housing()) <= .001
