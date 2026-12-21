import pytest
from models.build import (TD, AM, timing_sprocket, timing_roller, timing_pump,
    accessory_crank_damper_hub, accessory_crank_damper_ring,
    alternator_pulley, ac_compressor_pulley, accessory_tensioner_roller, cyl)
from models.collision_audit import overlap

@pytest.mark.parametrize("make", [
    lambda: timing_sprocket(TD['cam_teeth'], TD['cam_bore_radius']),
    lambda: timing_sprocket(TD['crank_teeth'], TD['crank_bore_radius']),
    lambda: timing_roller(TD['idler_radius']),
    lambda: timing_roller(TD['tensioner_radius']),
    timing_pump, accessory_crank_damper_hub, accessory_crank_damper_ring,
    alternator_pulley, ac_compressor_pulley, accessory_tensioner_roller,
])
def test_refined_wheel_is_single_valid_solid(make):
    q=make()
    assert q.val().isValid()
    assert len(q.solids().vals())==1

def test_roller_front_relief_preserves_rear_and_rim():
    r=TD['idler_radius']-TD['roller_radial_clearance']
    w=TD['sprocket_face_width']
    q=timing_roller(TD['idler_radius'])
    assert overlap(q,cyl(.3,.5,(-w/2+.6,14,0),'x'))<.001
    assert overlap(q,cyl(.3,.5,(w/2-1.6,14,0),'x'))>.1
    assert overlap(q,cyl(.3,.5,(-w/2+.6,r-1,0),'x'))>.1


def test_roller_inner_sleeves_have_clearance_and_fixed_phase():
    from models.build import timing_shapes, timing_poses, accessory_motion, accessory_unit_moving_shapes
    for roller in ('timing_tensioner','timing_idler'):
        shapes=timing_shapes()
        assert overlap(shapes[roller],shapes[roller+'_inner_sleeve'])<.001
        for deg in (0,137,720):
            poses={name:(loc,angle) for _,name,loc,angle in timing_poses(deg)}
            assert poses[roller+'_inner_sleeve']==(poses[roller][0],0)
    shapes=accessory_unit_moving_shapes()
    assert overlap(shapes['accessory_tensioner_roller'],shapes['accessory_tensioner_inner_sleeve'])<.001
    motion=accessory_motion()
    assert motion['accessory_tensioner_inner_sleeve']==(motion['accessory_tensioner_roller'][0],0)


def test_inner_sleeve_chamfer_preserves_bore_and_rear_face():
    from models.build import roller_inner_sleeve
    q=roller_inner_sleeve(8.05,27,1.5)
    assert q.val().isValid()
    assert len(q.solids().vals())==1
    assert overlap(q,cyl(8.05,29,axis='x'))<.001
    assert overlap(q,cyl(.1,.1,(-13.45,9.45,0),'x'))<.001
    assert overlap(q,cyl(.1,.1,(13.35,9.0,0),'x'))>.001


@pytest.mark.parametrize("i", range(4))
def test_damper_fastener_counterbore_preserves_blind_seat(i):
    import math
    w=AM['damper_width']
    a=math.pi/4+i*math.pi/2
    y,z=25*math.cos(a),25*math.sin(a)
    q=accessory_crank_damper_hub()
    # Annular counterbore, underlying seating shoulder, blind pocket floor.
    assert overlap(q,cyl(.25,.4,(-w/2+.5,y+5,z),'x'))<.001
    assert overlap(q,cyl(.25,.4,(-w/2+1.5,y+5,z),'x'))>.07
    assert overlap(q,cyl(.25,.4,(-w/2+1.5,y,z),'x'))<.001
    assert overlap(q,cyl(.25,.4,(-w/2+2.5,y,z),'x'))>.07
    assert overlap(q,cyl(.25,.4,(-w/2+.5,y+7,z),'x'))>.07


@pytest.mark.parametrize("i", range(3))
def test_cam_sprocket_fastener_seating_relief(i):
    import math
    w=TD['sprocket_face_width']
    bore=TD['cam_bore_radius']
    r=bore+7
    a=2*math.pi*i/3
    y,z=r*math.cos(a),r*math.sin(a)
    # Tangential probes avoid the adjacent annular face recess.
    dy,dz=-math.sin(a),math.cos(a)
    q=timing_sprocket(TD['cam_teeth'],bore)
    def probe(depth,offset):
        return cyl(.2,.2,(-w/2+depth,y+offset*dy,z+offset*dz),'x')
    assert overlap(q,probe(.4,4))<.001
    assert overlap(q,probe(1.1,4))>.024
    assert overlap(q,probe(1.1,0))<.001
    assert overlap(q,probe(10.5,0))<.001
    assert overlap(q,probe(11.5,0))>.024
    assert overlap(q,probe(.4,5))>.024
    assert overlap(q,probe(w-.4,0))>.024


def test_pump_hub_rear_chamfer_preserves_bore_and_seating_land():
    w=TD['sprocket_face_width']
    h=TD['pump_hub_length']
    r=TD['pump_hub_radius']
    bore=TD['pump_bore_radius']
    q=timing_pump()
    x=w/2+h
    def probe(axial,radial):
        return cyl(.1,.2,(axial,radial,0),'x')
    assert overlap(q,probe(x-.2,r-.2))<.001
    assert overlap(q,probe(x-1.2,r-.2))>.006
    assert overlap(q,probe(x-.2,r-1.2))>.006
    assert overlap(q,cyl(bore,w+2*h+2,axis='x'))<.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1


@pytest.mark.parametrize("make,w,r,bore", [
    (lambda: timing_roller(TD['idler_radius']), TD['sprocket_face_width'],
     TD['idler_radius']-TD['roller_radial_clearance'], TD['roller_bore_radius']+1.5+.05),
    (lambda: timing_roller(TD['tensioner_radius']), TD['sprocket_face_width'],
     TD['tensioner_radius']-TD['roller_radial_clearance'], TD['roller_bore_radius']+1.5+.05),
    (accessory_tensioner_roller, AM['tensioner_width'],
     AM['tensioner_radius'], AM['tensioner_bore_radius']+2.5+.05),
])
def test_roller_rear_relief_retains_running_surface(make,w,r,bore):
    q=make()
    radius=(bore+1+r*.70)/2
    assert overlap(q,cyl(.2,.2,(w/2-.3,radius,0),'x'))<.001
    assert overlap(q,cyl(.2,.2,(w/2-1.3,radius,0),'x'))>.024
    assert overlap(q,cyl(.2,.2,(w/2-.3,r-1,0),'x'))>.024
    assert overlap(q,cyl(bore,w+2,axis='x'))<.001

def test_accessory_tensioner_arm_rounded_edges():
    from models.build import accessory_tensioner_arm, box
    y,z=AM['tensioner_yz']
    q=accessory_tensioner_arm()
    mid=(z+74)/2
    assert overlap(q,box(.2,.2,.2,(-155.8,y+4.8,mid)))<.001
    assert overlap(q,box(.2,.2,.2,(-155,y,mid)))>.007
    assert overlap(q,box(.2,.2,.2,(-150,y,74.2)))>.007
    assert q.val().isValid()
    assert len(q.solids().vals())==1


def test_alternator_cast_rims_and_vent_slots():
    from models.build import alternator_housing, box
    x,y,z=AM['alternator_center']
    l,r=AM['alternator_length'],AM['alternator_radius']
    q=alternator_housing()
    # Sample the negative-Y side, away from the mounting ear.
    assert overlap(q,cyl(.1,.2,(x-l/2+.2,y-r+.2,z),'x'))<.001
    assert overlap(q,cyl(.1,.2,(x-l/2+2,y-r+.2,z),'x'))>.006
    # Rear slot center remains open; rounded corners retain casting.
    assert overlap(q,box(.2,.2,.2,(x+l/2-2,y,z+43)))<.001
    assert overlap(q,box(.2,.2,.2,(x+l/2-2,y+3.8,z+51.8)))>.007
    assert overlap(q,cyl(AM['alternator_bore_radius'],l+2,(x,y,z),'x'))<.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1

@pytest.mark.parametrize("offset_sign",[-1,1])
def test_ac_housing_casing_seams(offset_sign):
    from models.build import ac_compressor_housing
    x,y,z=AM['ac_center']
    l,r=AM['ac_length'],AM['ac_radius']
    q=ac_compressor_housing()
    station=x+offset_sign*l/4
    assert overlap(q,cyl(.1,.2,(station,y-r+.3,z),'x'))<.001
    assert overlap(q,cyl(.1,.2,(station+2,y-r+.3,z),'x'))>.006
    assert overlap(q,cyl(.1,.2,(station,y-r+1.3,z),'x'))>.006
    assert overlap(q,cyl(.1,.2,(x-l/2+.2,y-r+.2,z),'x'))<.001
    assert overlap(q,cyl(AM['ac_bore_radius'],l+2,(x,y,z),'x'))<.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1

@pytest.mark.parametrize("name,center",[
    ("alternator_housing",(-150,-105,65)),
    ("ac_compressor_housing",(-150,-105,-65)),
])
def test_accessory_housing_mounting_land(name,center):
    from models import build
    x,y,z=center
    q=getattr(build,name)()
    assert overlap(q,build.box(.2,.2,.2,(x,y-.2,z)))>.007
    assert overlap(q,build.box(.2,.2,.2,(x+11.8,y-.2,z+8.8)))<.001
