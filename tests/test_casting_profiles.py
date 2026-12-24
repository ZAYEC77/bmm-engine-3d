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


def test_pan_draft_step_and_inset_end():
    pan=oil_sump().solids().val()
    for side in (-1,1):
        assert not pan.isInside((124,side*79,-159))
        assert pan.isInside((124,side*76,-159))
        assert pan.isInside((124,side*79,-114))
    assert not pan.isInside((197,0,-150))
    assert pan.isInside((185,0,-150))
    assert pan.isInside((-57,-34,-171))
    assert not pan.isInside((-57,34,-171))
