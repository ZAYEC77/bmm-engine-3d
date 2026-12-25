import math
import pytest
import cadquery as cq
from models.build import AM,accessory_shapes,accessory_poses,damper_groove_centers,crank,cyl
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import prepare,moving,placed,overlap,volume

def test_damper_single_solids():
    for name,q in accessory_shapes().items():
        assert q.val().isValid(),name
        assert len(q.solids().vals())==1,name

def test_damper_mount():
    parts=accessory_shapes()
    hub,ring,elastomer=[placed(parts[k],(AM['damper_x'],0,0)) for k in (
        'accessory_crank_damper_hub','accessory_crank_damper_ring','accessory_crank_damper_elastomer')]
    shaft=crank()
    for a,b in ((shaft,hub),(hub,elastomer),(elastomer,ring)):
        assert overlap(a,b)<=.001
        assert a.val().distance(b.val())==pytest.approx(0,abs=1e-6)
    assert overlap(shaft,ring)<=.001
    assert overlap(shaft,elastomer)<=.001

def test_damper_six_grooves():
    ring=accessory_shapes()['accessory_crank_damper_ring']
    centers=damper_groove_centers()
    assert len(centers)==6
    assert all(b-a==pytest.approx(3.56) for a,b in zip(centers,centers[1:]))
    r=AM['damper_outer_radius']
    for x in centers:
        probe=cyl(r-.25,.2,(x,0,0),'x').cut(cyl(r-1,.4,(x,0,0),'x'))
        assert overlap(ring,probe)<=.001
    for a,b in zip(centers,centers[1:]):
        probe=cyl(r-.25,.2,((a+b)/2,0,0),'x').cut(cyl(r-1,.4,((a+b)/2,0,0),'x'))
        assert overlap(ring,probe)>0

def test_damper_crank_kinematics_and_bom():
    fixed,templates,shaft=prepare()
    for deg in (0,15,180,360,720):
        transforms={}
        parts=moving(templates,shaft,deg,transforms)
        assert len(fixed)+len(parts) == AUDIT_INSTANCES
        for k,name,loc,angle in accessory_poses(deg):
            if k not in accessory_shapes(): continue
            assert transforms[name]==(loc,angle)
            assert angle==transforms['crankshaft'][1]

@pytest.mark.parametrize('name',list(accessory_shapes()))
def test_damper_step_roundtrip(tmp_path,name):
    q=accessory_shapes()[name]
    path=tmp_path/(name+'.step')
    cq.exporters.export(q,str(path))
    v=cq.importers.importStep(str(path))
    assert v.val().isValid()
    assert len(v.solids().vals())==1
    assert volume(v)==pytest.approx(volume(q),rel=1e-6)
