import pytest
import cadquery as cq
from itertools import combinations
from models.build import (TM,charge_shapes,charge_core_channels,charge_tank_voids,
    charge_sweep,charge_transition,turbo_compressor_housing,intake_flap_housing,
    charge_route,charge_route_points)
from models.collision_audit import overlap,prepare,moving

def test_charge_core_passage_connectivity():
    parts=charge_shapes()
    core=parts['intercooler_core']
    channels=charge_core_channels()
    assert len(channels)==15
    for sign,name in [(1,'intercooler_inlet_tank'),(-1,'intercooler_outlet_tank')]:
        chamber,port=charge_tank_voids(sign)
        assert overlap(chamber,port)>0
        for q in channels:
            assert overlap(q,chamber)>0
            assert overlap(core,q)<=.001
        assert overlap(parts[name],chamber)<=.001
        assert overlap(parts[name],port)<=.001

def test_charge_tank_duct_interface_fit():
    p=charge_shapes()
    for a,b in [(p['intercooler_core'],p['intercooler_inlet_tank']),
                (p['intercooler_core'],p['intercooler_outlet_tank']),
                (p['charge_pipe_hot'],p['intercooler_inlet_tank']),
                (p['charge_pipe_cold'],p['intercooler_outlet_tank']),
                (p['charge_pipe_hot'],turbo_compressor_housing()),
                (p['charge_pipe_cold'],intake_flap_housing())]:
        assert overlap(a,b)<=.001
        assert a.val().distance(b.val())==pytest.approx(0,abs=1e-6)

def test_charge_hollow_sweep_validity():
    p=charge_shapes()
    for name,q in p.items():
        assert q.val().isValid(),name
        assert len(q.solids().vals())==1,name
    for hot,name in [(True,'charge_pipe_hot'),(False,'charge_pipe_cold')]:
        assert overlap(p[name],charge_sweep(hot,19))<=.001
        assert charge_route(hot).Length()>0
        assert TM['charge_bend_radius']>=35
    assert overlap(p['charge_pipe_hot'],charge_transition(38,19))<=.001

def test_charge_clearance_and_bom():
    p=charge_shapes()
    fixed,templates,shaft=prepare()
    for name,q in p.items():
        for other,v in fixed.items():
            if other!=name: assert overlap(q,v)<=.001,(name,other)
    for deg in range(0,721,15):
        movers=moving(templates,shaft,deg)
        assert len(fixed)+len(movers)==136
        for name,q in p.items():
            for other,v in movers.items():
                assert overlap(q,v)<=.001,(deg,name,other)

def test_charge_step_roundtrip(tmp_path):
    for name,q in charge_shapes().items():
        path=tmp_path/(name+'.step')
        cq.exporters.export(q,str(path))
        v=cq.importers.importStep(str(path))
        assert v.val().isValid(),name
        assert len(v.solids().vals())==1
        precise=lambda part: sum(s.Volume(tol=1e-9) for s in part.solids().vals())
        assert precise(v)==pytest.approx(precise(q),rel=1e-6),name
