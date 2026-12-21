import pytest
from models.build import block, TD, timing_layout, timing_shapes, timing_poses, timing_belt
from models.collision_audit import placed, overlap, volume

def test_backing_volume_and_validity():
    path,_=timing_layout()
    shapes=timing_shapes()
    assert len(shapes)==11
    for k,q in shapes.items():
        assert q.val().isValid(),k
        assert len(q.solids().vals())==1,k
    # Area of a constant-width symmetric band around a simple closed path.
    expected=path.length*TD['backing_thickness']*TD['belt_width']
    assert volume(timing_belt(backing_only=True))==pytest.approx(expected,rel=1e-6)
    assert volume(shapes['timing_belt'])>expected

def test_backing_clearance():
    shapes=timing_shapes()
    for deg in (0,15,45,90):
        parts={name:placed(shapes[k],loc,angle) for k,name,loc,angle in timing_poses(deg)}
        parts.pop('timing_belt')
        belt=placed(timing_belt(deg),(TD['belt_x'],0,0))
        for name,q in parts.items():
            assert overlap(belt,q)<=.001,name

def test_mount_positions():
    _,centers=timing_layout()
    pos={name:loc for k,name,loc,angle in timing_poses(0)}
    for name,i in [('timing_tensioner',4),('timing_idler',3),('timing_water_pump',1)]:
        assert pos[name]==(TD['belt_x'],*centers[i])

def test_belt_block_positive_clearance():
    shapes=timing_shapes()
    k,name,loc,angle=next(p for p in timing_poses(0) if p[0]=='timing_belt')
    belt=placed(shapes[k],loc,angle)
    casting=block()
    assert overlap(casting,belt)<=.001
    # Positive separation of the actual solid bounding boxes along X
    # guarantees positive Euclidean distance for every point of both solids.
    axial_gap=casting.val().BoundingBox().xmin-belt.val().BoundingBox().xmax
    assert axial_gap>=TD['block_axial_clearance_min']-1e-6
    assert casting.val().distance(belt.val())>=TD['block_axial_clearance_min']-1e-6


@pytest.mark.parametrize("key,wheel,seat",[
    ("timing_idler_bolt","timing_idler","head"),
    ("timing_tensioner_stud","timing_tensioner","block"),
    ("timing_pump_body","timing_water_pump","block"),
])
def test_fixed_mount_contacts_casting_and_clears_wheel(key,wheel,seat):
    from models.build import cylinder_head
    shapes=timing_shapes()
    poses=[{n:(loc,angle) for _,n,loc,angle in timing_poses(a)} for a in (0,137,720)]
    for pose in poses:
        assert pose[key]==(pose[wheel][0],0)
        assert pose[key]==poses[0][key]
    fixed=placed(shapes[key],*poses[0][key])
    casting=cylinder_head() if seat=='head' else block()
    assert fixed.val().distance(casting.val())==pytest.approx(0,abs=1e-6)
    assert overlap(fixed,casting)<=.001
    assert shapes[key].val().distance(shapes[wheel].val())>=.05-1e-6
    if key!='timing_pump_body':
        sleeve=shapes[wheel+'_inner_sleeve']
        assert sleeve.val().distance(shapes[key].val())==pytest.approx(0,abs=1e-6)
        assert overlap(sleeve,shapes[key])<=.001
