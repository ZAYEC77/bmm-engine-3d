import math
import pytest
from models.build import TD,timing_layout,timing_belt,box
from models.timing_drive import tooth_offset,tooth_breakpoints,belt_travel
from models.collision_audit import scan,volume,placed,overlap
from models.audit_schedule import shard_angles

def test_belt_has_104_teeth():
    path,_=timing_layout()
    pitch=TD['pitch']
    assert TD['belt_teeth']==104
    for deg in (0,15,720):
        travel=belt_travel(TD,deg)
        for j in range(104):
            s=travel+j*pitch
            assert tooth_offset(TD,s,deg)==pytest.approx(TD['backing_thickness']/2+TD['belt_tooth_depth'])
            assert tooth_offset(TD,s+pitch/2,deg)==pytest.approx(TD['backing_thickness']/2)
        assert tooth_offset(TD,0,deg)==pytest.approx(tooth_offset(TD,path.length,deg),abs=1e-8)
        assert tooth_breakpoints(path,TD,deg)[0]==0
        assert tooth_breakpoints(path,TD,deg)[-1]==path.length

def test_belt_geometry_changes_with_angle():
    a,b=(timing_belt(deg) for deg in (0,15))
    for shape in (a,b):
        assert shape.val().isValid()
        assert len(shape.solids().vals())==1
    assert volume(a)-overlap(a,b)>1

def test_belt_geometry_periodic_at_720():
    a,b=(timing_belt(deg) for deg in (0,720))
    assert b.val().isValid()
    assert len(b.solids().vals())==1
    assert overlap(a,b)==pytest.approx(volume(a),rel=1e-6)

def test_dynamic_belt_bypasses_rigid_cache():
    class ForbiddenCache:
        def volume(self,*args):
            raise AssertionError('deforming belt must not use persistent cache')
    fixed={'probe':box(4,4,4)}
    poses={'timing_belt':((0,0,0),0)}
    # Same names/pose, different geometry: second overlap must be recomputed.
    cache={}
    for size in (2,3):
        moving={'timing_belt':box(size,size,size)}
        reference=scan(fixed,moving,.001,reference=True)
        assert scan(fixed,moving,.001,transforms=poses,volumes=cache,
                    persistent=ForbiddenCache(),identities={})==reference
    assert cache=={}

def test_audit_includes_720_endpoint():
    assert sorted(a for shard in range(4) for a in shard_angles(15,shard,4))==list(range(0,721,15))


def test_belt_material_travel_44_pitches():
    assert belt_travel(TD,720)==pytest.approx(-44*TD['pitch'])

def test_dynamic_audit_matches_uncached():
    from models.build import timing_shapes,timing_poses
    templates=timing_shapes()
    cache={}
    for deg in (0,15,720):
        poses={name:(loc,angle) for k,name,loc,angle in timing_poses(deg)}
        belt=placed(timing_belt(deg),*poses['timing_belt'])
        wheels={name:placed(q,*poses[name]) for name,q in templates.items()
                if name!='timing_belt'}
        # Same real BREP geometry through optimized and reference paths.
        reference=scan(wheels,{'timing_belt':belt},.001,reference=True)
        assert scan(wheels,{'timing_belt':belt},.001,transforms=poses,volumes=cache)==reference
        assert reference==[]
    assert cache=={}

def test_viewer_path_payload_matches_model():
    from models.timing_drive import viewer_path_payload,Arc
    path,_=timing_layout()
    payload=viewer_path_payload(path,TD)
    assert payload['length']==pytest.approx(104*TD['pitch'])
    assert payload['travel_per_deg']*720==pytest.approx(-44*TD['pitch'])
    assert sum(s['length'] for s in payload['segments'])==pytest.approx(path.length)
    assert payload['teeth']==104
    for segment,encoded in zip(path.segments,payload['segments']):
        for fraction in (0,.25,.5,.99):
            u=encoded['length']*fraction
            if isinstance(segment,Arc):
                sign=math.copysign(1,encoded['sweep'])
                radius=abs(encoded['radius'])
                a=encoded['start_angle']+sign*u/radius
                y,z=encoded['center']
                point=(y+radius*math.cos(a),z+radius*math.sin(a))
                normal=(-sign*math.cos(a),-sign*math.sin(a))
            else:
                c,q=math.cos(encoded['angle']),math.sin(encoded['angle'])
                y,z=encoded['start']
                point=(y+u*c,z+u*q)
                normal=(-q,c)
            expected,_,n=segment.sample(u)
            assert point==pytest.approx(expected)
            assert normal==pytest.approx(n)
