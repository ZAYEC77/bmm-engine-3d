import math
import pytest
from models.build import TD, CAM_Z, crank, camshaft, timing_shapes, timing_poses, sprocket_profile
from models.collision_audit import placed, overlap

@pytest.mark.parametrize('teeth',[22,44])
def test_profile_period(teeth):
    points=sprocket_profile(teeth)
    n=TD['profile_samples_per_tooth']
    assert len(points)==teeth*n
    radii=[math.hypot(*p) for p in points]
    assert sum(radii[i]>radii[i-1] and radii[i]>radii[(i+1)%len(radii)] for i in range(len(radii)))==teeth
    assert max(radii)==pytest.approx(teeth*TD['pitch']/(2*math.pi)+TD['profile_tip_offset'])

def test_mounts_and_rotation():
    shapes=timing_shapes()
    shafts=[crank(),placed(camshaft(),(0,0,CAM_Z))]
    for q in shapes.values():
        assert q.val().isValid()
        assert len(q.solids().vals())==1
    initial=list(timing_poses(0))
    for deg in range(0,721,30):
        poses=list(timing_poses(deg))
        assert poses[0][3]-initial[0][3]==pytest.approx(-deg)
        assert poses[1][3]-initial[1][3]==pytest.approx(-deg/2)
        for (k,name,loc,angle),shaft in zip(poses,shafts):
            assert overlap(placed(shapes[k],loc,angle),shaft)<=.001
            a,b=placed(shapes[k],loc).val().BoundingBox(),shaft.val().BoundingBox()
            assert min(a.xmax,b.xmax)-max(a.xmin,b.xmin)>20
