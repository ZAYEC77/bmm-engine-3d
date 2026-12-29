import pytest
from models.build import XS, D, HEAD_Z, HM, S, block, cylinder_head, box
from models.collision_audit import overlap, volume

@pytest.mark.parametrize("x", XS)
def test_exterior_casting_reliefs(x):
    for q, y, z, height in (
        (block(), S['cast_block_model']['deck_width']/2, D-10, 4),
        (cylinder_head(), HM['head_width']/2, HEAD_Z+83, 14),
    ):
        assert q.val().isValid()
        assert len(q.solids().vals()) == 1
        pocket = box(4, 1, 1, (x, y-1, z))
        backing = box(4, 1, 1, (x, y-3, z))
        assert overlap(q, pocket) <= .001
        assert overlap(q, backing) == pytest.approx(volume(backing), rel=1e-6)
        land = box(4, 1, 1, (x, y-1, z+height/2+1))
        assert overlap(q, land) == pytest.approx(volume(land), rel=1e-6)


@pytest.mark.parametrize("x", XS)
def test_radiator_side_upper_head_casting_panels(x):
    head=cylinder_head()
    y=-HM['head_width']/2
    z=HEAD_Z+72
    assert head.val().isValid()
    assert len(head.solids().vals())==1
    pocket=box(4,1,1,(x,y+1,z))
    backing=box(4,1,1,(x,y+3,z))
    assert overlap(head,pocket)<=.001
    assert overlap(head,backing)==pytest.approx(volume(backing),rel=1e-6)
    for dz in (-10,10):
        land=box(4,1,1,(x,y+1,z+dz))
        assert overlap(head,land)==pytest.approx(volume(land),rel=1e-6)


@pytest.mark.parametrize("sx", (-1,1))
@pytest.mark.parametrize("sy", (-1,1))
def test_upper_head_casting_corner_relief(sx,sy):
    head=cylinder_head()
    x=sx*(HM['head_length']/2-.35)
    y=sy*(HM['head_width']/2-.35)
    h=HM['head_height']
    removed=box(.3,.3,1,(x,y,HEAD_Z+h/2))
    assert overlap(head,removed)<=.001
    for z in (HEAD_Z+10, HEAD_Z+h-2):
        land=box(.3,.3,1,(x,y,z))
        assert overlap(head,land)==pytest.approx(volume(land),rel=1e-6)
    backing=box(.5,.5,1,(sx*(HM['head_length']/2-5),y,HEAD_Z+h/2))
    assert overlap(head,backing)==pytest.approx(volume(backing),rel=1e-6)
    assert head.val().isValid()
    assert len(head.solids().vals())==1


from models.build import MAIN_XS

@pytest.mark.parametrize("x", MAIN_XS[1:-1])
def test_head_web_aligned_casting_ribs(x):
    head=cylinder_head()
    y=-HM['head_width']/2
    z=HEAD_Z+44
    for dx in (-8,8):
        pocket=box(2,.5,2,(x+dx,y+.75,z))
        backing=box(2,.5,2,(x+dx,y+2.5,z))
        assert overlap(head,pocket)<=.001
        assert overlap(head,backing)==pytest.approx(volume(backing),rel=1e-6)
    rib=box(4,.5,2,(x,y+.75,z))
    assert overlap(head,rib)==pytest.approx(volume(rib),rel=1e-6)
    assert head.val().isValid()
    assert len(head.solids().vals())==1


@pytest.mark.parametrize("x", XS)
def test_block_radiator_side_deck_relief(x):
    q=block()
    y=-S['cast_block_model']['deck_width']/2
    z=D-8
    pocket=box(4,.5,1,(x,y+.75,z))
    backing=box(4,.5,1,(x,y+2.5,z))
    assert overlap(q,pocket)<=.001
    assert overlap(q,backing)==pytest.approx(volume(backing),rel=1e-6)
    for dz in (-4.5,4.5):
        land=box(4,.5,1,(x,y+.75,z+dz))
        assert overlap(q,land)==pytest.approx(volume(land),rel=1e-6)
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("sx", (-1,1))
@pytest.mark.parametrize("sy", (-1,1))
def test_block_deck_corner_relief(sx,sy):
    c=S['cast_block_model']
    q=block()
    x=sx*(c['deck_length']/2-.25)
    y=sy*(c['deck_width']/2-.25)
    z=D-c['deck_thickness']/2
    removed=box(.2,.2,1,(x,y,z))
    assert overlap(q,removed)<=.001
    for land_z in (D-1,D-c['deck_thickness']+1):
        land=box(.2,.2,1,(x,y,land_z))
        assert overlap(q,land)==pytest.approx(volume(land),rel=1e-6)
    backing=box(.4,.4,1,(sx*(c['deck_length']/2-4),y,z))
    assert overlap(q,backing)==pytest.approx(volume(backing),rel=1e-6)
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("x", XS)
@pytest.mark.parametrize("side", (-1,1))
def test_block_horizontal_rib_rounded_lip(x,side):
    c=S['cast_block_model']
    q=block()
    r=c['barrel_radius']+5
    for z in c['rib_levels']:
        # At the middle of the rib its original radial extent remains.
        mid=box(.2,.2,.2,(x,side*(r-.15),z))
        assert overlap(q,mid)==pytest.approx(volume(mid),rel=1e-6)
        # Near the top edge the R1 lip removes the sharp outer corner.
        corner=box(.2,.2,.2,(x,side*(r-.15),z+c['rib_thickness']/2-.15))
        assert overlap(q,corner)<=.001
        core=box(.2,.2,.2,(x,side*(r-1.5),z+c['rib_thickness']/2-.15))
        assert overlap(q,core)==pytest.approx(volume(core),rel=1e-6)
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("x", MAIN_XS)
@pytest.mark.parametrize("side", (-1,1))
def test_block_vertical_rib_rounded_section(x,side):
    c=S['cast_block_model']
    q=block()
    # Between the horizontal ribs, above the lower bridge and below deck.
    z=(c['rib_levels'][0]+c['rib_levels'][1])/2
    mid=box(.2,.2,1,(x,side*57.85,z))
    corner=box(.2,.2,1,(x+4.35,side*57.85,z))
    core=box(.2,.2,1,(x+3,side*57.85,z))
    assert overlap(q,mid)==pytest.approx(volume(mid),rel=1e-6)
    assert overlap(q,corner)<=.001
    assert overlap(q,core)==pytest.approx(volume(core),rel=1e-6)
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("x", MAIN_XS[1:-1])
@pytest.mark.parametrize("side", (-1,1))
def test_block_rib_junction_neck(x,side):
    c=S['cast_block_model']
    q=block()
    for z in c['rib_levels']:
        # Outside both adjacent circular rib envelopes and below the
        # vertical reinforcement's inner edge (|Y|=40).
        neck=box(2,1,1,(x,side*37,z))
        assert overlap(q,neck)==pytest.approx(volume(neck),rel=1e-6)
        gap=box(2,1,1,(x,side*37,z+5))
        assert overlap(q,gap)<=.001
        web=box(2,1,1,(x,side*44,z))
        assert overlap(q,web)==pytest.approx(volume(web),rel=1e-6)
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("sx", (-1,1))
@pytest.mark.parametrize("sz", (-1,1))
def test_accessory_bracket_mounting_land(sx,sz):
    from models.build import accessory_mount_bracket
    q=accessory_mount_bracket()
    corner=box(.2,1,.2,(-150+sx*11.85,-100,sz*73.85))
    core=box(2,1,2,(-150+sx*8,-95.5,sz*70))
    assert overlap(q,corner)<=.001
    assert overlap(q,core)==pytest.approx(volume(core),rel=1e-6)
    bb=q.val().BoundingBox()
    assert (bb.xlen,bb.ylen,bb.zlen)==pytest.approx((24,10,148))
    assert bb.ymax==pytest.approx(-95)
    assert overlap(q,block())<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("sx", (-1,1))
@pytest.mark.parametrize("sz", (-1,1))
def test_oil_filter_mount_corner_and_land(sx,sz):
    from models.build import oil_filter_adapter, LM
    q=oil_filter_adapter()
    x=LM['filter_xy'][0]
    corner=box(.2,.5,.2,(x+sx*30.85,-95.5,40+sz*22.85))
    land=box(1,.5,1,(x+sx*28,-95.5,40+sz*20))
    assert overlap(q,corner)<=.001
    assert overlap(q,land)==pytest.approx(volume(land),rel=1e-6)
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,block())<=.001


@pytest.mark.parametrize("offset_key", ("filter_feed_x_offset","filter_return_x_offset"))
def test_oil_filter_mount_retains_port_and_surrounding_land(offset_key):
    from models.build import oil_filter_adapter, LM, cyl
    q=oil_filter_adapter()
    x=LM['filter_xy'][0]+LM[offset_key]
    z=LM['filter_bottom']
    r=LM['filter_port_radius']
    # Probe the adapter side of the mating plane and the local annulus.
    lumen=cyl(r-.1,.5,(x,-95.5,z),'y')
    annulus=cyl(r+1,.5,(x,-95.5,z),'y').cut(cyl(r+.1,1,(x,-95.5,z),'y'))
    assert overlap(q,lumen)<=.001
    assert overlap(q,annulus)==pytest.approx(volume(annulus),rel=1e-6)


def test_oil_filter_return_drills_clear_adapter():
    from models.build import oil_filter_adapter, filter_return_drills
    q=oil_filter_adapter()
    horizontal,vertical=filter_return_drills()
    assert overlap(horizontal,vertical)>1
    for drill in (horizontal,vertical):
        assert overlap(q,drill)<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("sx", (-1,1))
@pytest.mark.parametrize("sy", (-1,1))
def test_sump_lower_corner_and_flange_land(sx,sy):
    from models.build import oil_sump, oil_sump_gasket, sump_top, LM
    c=S['cast_block_model']
    q=oil_sump()
    x=sx*(c['rail_length']/2-.15)
    y=sy*(c['rail_width']/2-.15)
    z=LM['sump_bottom']+24
    # All four extremities of the old box are clear. The new flange
    # turns a radius around the corner but retains its machined land.
    solid=q.solids().val()
    assert not solid.isInside((x,y,z))
    assert not solid.isInside((x,y,sump_top()-1))
    assert solid.isInside((sx*189,sy*85,sump_top()-1))
    wall_x=-135 if sx<0 else 146
    assert solid.isInside((wall_x,sy*(86 if sy<0 else 84),z))
    assert overlap(q,oil_sump_gasket())<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("side", (-1,1))
def test_sump_floor_wall_reinforcement(side):
    from models.build import oil_sump, LM
    # The rolled heel bridges wall and floor on both levels of the pan.
    floor=LM['sump_bottom'] + (12 if side<0 else 0)
    edge=87 if side<0 else 85
    s=oil_sump().solids().val()
    assert not s.isInside((-115,side*(edge-1),floor+1))
    assert s.isInside((-115,side*(edge-3.5),floor+4.5))
    assert not s.isInside((-115,side*(edge-3.5),floor+10))
    assert s.isInside((-115,side*(edge-1),floor+10))
    assert s.isInside((-115,side*(edge-10),floor+2))
    assert not s.isInside((-115,side*(edge-10),floor+6))
