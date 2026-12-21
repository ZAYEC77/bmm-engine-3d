import json
import math
from pathlib import Path
import pytest
from models.timing_drive import layout, solve_path, Arc, CONTACT_ORDER

S=json.loads((Path(__file__).resolve().parents[1]/'specs/bmm.json').read_text())
V=S['timing_drive_model']
CAM_Z=S['stroke']/2+S['rod_length']+S['compression_height']+S['deck_clearance']+S['head_model']['gasket_thickness']+S['head_model']['cam_axis_height']

def test_integer_pitch_and_ratio():
    path,centers=layout(V,CAM_Z)
    assert V['cam_teeth']==2*V['crank_teeth']
    assert path.length==pytest.approx(V['belt_teeth']*V['pitch'],abs=.01)
    assert abs(centers[-1][0]-V['tensioner_yz'][0])<=V['tensioner_travel']
    arcs=[s for s in path.segments if isinstance(s,Arc)]
    assert len(arcs)==5
    assert arcs[3].radius==pytest.approx(2*arcs[0].radius)
    assert [a.radius>0 for a in arcs]==[True,False,True,True,False]
    assert [a.center for a in arcs]==[centers[i] for i in CONTACT_ORDER]
    assert all(abs(a.sweep)>math.radians(10) for a in arcs)

def test_closed_tangent_continuous_path():
    path,_=layout(V,CAM_Z)
    for i,s in enumerate(path.segments):
        next_segment=path.segments[(i+1)%len(path.segments)]
        assert s.length>0
        point,tangent,normal=s.sample(s.length)
        p,t,n=next_segment.sample(0)
        assert point==pytest.approx(p,abs=1e-8)
        assert tangent==pytest.approx(t,abs=1e-8)
        assert normal==pytest.approx(n,abs=1e-8)
    for s in (0,1,42,path.length-.1):
        assert path.sample_at_s(s)[0]==pytest.approx(path.sample_at_s(s+path.length)[0])

def test_sampled_path_clearance_and_no_crossing():
    path,centers=layout(V,CAM_Z)
    arcs=[s for s in path.segments if isinstance(s,Arc)]
    # Dense polygon sampling is an additional check, not exact clearance proof.
    points=[path.sample_at_s(path.length*i/1000)[0] for i in range(1000)]
    for c,a in zip((centers[i] for i in CONTACT_ORDER),arcs):
        assert min(math.dist(p,c) for p in points)>=abs(a.radius)-1e-7
    def cross(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    for i,a in enumerate(points):
        b=points[(i+1)%len(points)]
        for j in range(i+2,len(points)):
            if i==0 and j==len(points)-1:
                continue
            c,d=points[j],points[(j+1)%len(points)]
            assert not (cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0)

def test_reject_overlap():
    with pytest.raises(ValueError,match='overlapping'):
        solve_path([(0,0),(1,0),(0,10)],[2,2,-2])
