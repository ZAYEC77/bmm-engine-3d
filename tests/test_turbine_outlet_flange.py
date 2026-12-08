import pytest
from models.build import TM, turbine_center, exhaust_manifold_turbine_housing, box, exhaust_gas_voids
from models.collision_audit import overlap, volume

def test_turbine_outlet_flange_relief():
    q = exhaust_manifold_turbine_housing()
    x,y,z = turbine_center()
    face = x-TM['turbine_axial_length']/2
    flange = box(1,1,1,(face+2,y,z-43))
    relief = box(1,1,1,(face+8,y,z-43))
    backing = box(1,1,1,(face+8,y,z-39))
    for probe in (flange,backing):
        assert overlap(q,probe)==pytest.approx(volume(probe),rel=1e-6)
    assert overlap(q,relief)<=.001
    for void in exhaust_gas_voids():
        assert overlap(q,void)<=.001
    assert q.val().isValid()
    assert len(q.solids().vals())==1
