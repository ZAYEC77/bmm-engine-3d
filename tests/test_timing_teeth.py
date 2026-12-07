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

def test_belt_is_single_valid_solid_and_changes():
    a,b,c=(timing_belt(deg) for deg in (0,15,720))
    for shape in (a,b,c):
        assert shape.val().isValid()
        assert len(shape.solids().vals())==1
    assert volume(a)-overlap(a,b)>1
    assert overlap(a,c)==pytest.approx(volume(a),rel=1e-6)

def test_dynamic_belt_bypasses_both_rigid_caches():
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
