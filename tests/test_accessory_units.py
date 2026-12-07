import pytest
import cadquery as cq
from models.build import (AM,accessory_fixed_shapes,accessory_unit_moving_shapes,
    accessory_motion,block)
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

def test_unit_bom_and_clearance():
    fixed,templates,shaft=prepare()
    parts=moving(templates,shaft,0)
    assert len(fixed)+len(parts)==148
    for name,q in accessory_unit_moving_shapes().items():
        loc,ratio=accessory_motion()[name]
        for deg in (0,15,90,180,360,720):
            v=placed(q,loc,ratio*deg)
            for other in accessory_fixed_shapes().values():
                assert overlap(v,other)<=.001

@pytest.mark.parametrize('name',[
    'accessory_mount_bracket','alternator_housing','alternator_rotor',
    'alternator_pulley','ac_compressor_housing','ac_compressor_pulley'])
def test_unit_step_roundtrip(tmp_path,name):
    q={**accessory_fixed_shapes(),**accessory_unit_moving_shapes()}[name]
    assert q.val().isValid(),name
    assert len(q.solids().vals())==1,name
    path=tmp_path/(name+'.step')
    cq.exporters.export(q,str(path))
    v=cq.importers.importStep(str(path))
    assert v.val().isValid()
    assert len(v.solids().vals())==1
    assert volume(v)==pytest.approx(volume(q),rel=1e-6)
