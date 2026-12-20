from models.build import (D, HEAD_SEAT, HEAD_WASHER_H, HM, MAIN_XS, S,
                          head_bolt, head_bolt_washer, head_fastener_positions)
from models.collision_audit import overlap


def test_head_fastener_stack():
    stations = dict(head_fastener_positions())
    block = S['cast_block_model']
    assert set(stations) == set(range(1, 11))
    assert set(stations.values()) == {
        (x, sign * block['head_bolt_lateral_offset'], 0)
        for x in MAIN_XS for sign in (-1, 1)
    }
    assert HM['bolt_hole_diameter'] == block['head_bolt_hole_diameter'] == 12
    bolt, washer = head_bolt(), head_bolt_washer()
    for part in (bolt, washer):
        assert part.val().isValid() and len(part.solids().vals()) == 1
    assert overlap(bolt, washer) < .001
    assert D - block['head_bolt_depth'] < bolt.val().BoundingBox().zmin < D
    assert abs(washer.val().BoundingBox().zmin - HEAD_SEAT) < 1e-5
    assert abs(washer.val().BoundingBox().zmax - HEAD_SEAT - HEAD_WASHER_H) < 1e-5
