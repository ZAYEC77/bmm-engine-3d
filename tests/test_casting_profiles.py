"""Photo-derived casting contours. Dimensions are model estimates in mm."""
from models.build import HEAD_Z, XS, block, cylinder_head, intake_port_xs, oil_sump


def test_crankcase_cast_fields_retain_backing():
    body=block().solids().val()
    for x,side,z in ((-159,-1,-42),(-136,1,13)):
        assert not body.isInside((x,side*94,z))
        assert body.isInside((x,side*91,z))


def test_head_cheeks_and_lower_intake_recesses():
    head=cylinder_head().solids().val()
    for x in XS:
        assert head.isInside((x,-69,HEAD_Z+45))
    for x in intake_port_xs():
        assert not head.isInside((x,63.5,HEAD_Z+15))
        assert head.isInside((x,61,HEAD_Z+15))


def test_pan_returns_shelf_and_recessed_end():
    pan=oil_sump().solids().val()
    # Two deep rear channels separate three projections around the drain.
    for x in (-38,14):
        assert not pan.isInside((x,75,-151))
        assert pan.isInside((x,69,-151))
    for x in (-62,-12,35):
        assert pan.isInside((x,102,-151))
    # The end wall retreats between the lower gearbox mounts.
    assert not pan.isInside((197,0,-150))
    assert pan.isInside((177,0,-150))
    # Continuous 4 mm floors either side of the rolled transition.
    for y,z in [(-57,-182),(28,-194)]:
        assert pan.isInside((-57,y,z+2))
        assert not pan.isInside((-57,y,z-1))
        assert not pan.isInside((-57,y,z+6))
