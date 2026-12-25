import pytest
import cadquery as cq
from models.build import (AM,accessory_fixed_shapes,accessory_unit_moving_shapes,
    accessory_motion,block)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import prepare,moving,overlap,volume,placed

def test_unit_mounts():
    p=accessory_fixed_shapes()
    bracket=p['accessory_mount_bracket']
    for q in (block(),p['alternator_housing'],p['ac_compressor_housing']):
        assert overlap(bracket,q)<=.001
        assert bracket.val().distance(q.val())==pytest.approx(0,abs=1e-6)

def test_unit_pulley_alignment():
    m=accessory_motion()
    assert m['alternator_pulley'][0][0]==AM['damper_x']==m['ac_compressor_pulley'][0][0]
    assert m['alternator_rotor'][1]==m['alternator_pulley'][1]
    assert abs(m['alternator_pulley'][1])>abs(m['ac_compressor_pulley'][1])>1

@pytest.fixture(scope='module')
def unit_shapes():
    return accessory_fixed_shapes(),accessory_unit_moving_shapes()

def test_unit_bom():
    fixed,templates,shaft=prepare()
    parts=moving(templates,shaft,0)
    assert len(fixed)+len(parts) == AUDIT_INSTANCES

@pytest.mark.parametrize('deg',[0,15,90,180,360,720])
def test_unit_clearance(deg,unit_shapes):
    fixed,movers=unit_shapes
    motion=accessory_motion()
    for name,q in movers.items():
        loc,ratio=motion[name]
        v=placed(q,loc,ratio*deg)
        for other in fixed.values():
            assert overlap(v,other)<=.001

@pytest.mark.parametrize('name',[
    'accessory_mount_bracket','alternator_housing','alternator_rotor',
    'alternator_pulley','ac_compressor_housing','ac_compressor_pulley'])
def test_unit_step_roundtrip(tmp_path,name,unit_shapes):
    fixed,movers=unit_shapes
    q={**fixed,**movers}[name]
    assert q.val().isValid(),name
    assert len(q.solids().vals())==1,name
    path=tmp_path/(name+'.step')
    cq.exporters.export(q,str(path))
    v=cq.importers.importStep(str(path))
    assert v.val().isValid()
    assert len(v.solids().vals())==1
    assert volume(v)==pytest.approx(volume(q),rel=1e-6)
