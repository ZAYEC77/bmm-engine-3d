"""Cylinder order, stationary hardware and machined valve interfaces."""
import json

import cadquery as cq
import pytest

from models.build import (
    ROOT, XS, HEAD_Z, gas_flow_graph, top_poses, head_hardware,
    head_hardware_poses, valve, valve_insert, cover_shapes, spring,
)
from models.collision_audit import overlap, placed


def test_inventory_and_cylinder_order():
    catalog = json.loads((ROOT / 'specs/bmm-parts.json').read_text())
    rows = [p for p in catalog['parts'] if p['group'] == 'head']
    assert len(rows) == 31
    assert all(p['mesh_keys'] and p['status'] == 'represented' for p in rows)
    poses = list(head_hardware_poses())
    assert len(poses) == len({name for _, name, _ in poses}) == 65
    locations = {name: loc for _, name, loc in poses}
    graph = gas_flow_graph()
    for angle in (0, 270, 450, 720):
        moving = {name: (key, loc) for key, name, loc, _ in top_poses(angle)}
        for i, x in enumerate(XS):
            dx = 19 if i < 2 else -19
            for kind, key, axis in [('intake', 'valve', x+dx), ('exhaust', 'exhaust_valve', x-dx)]:
                name = f'{kind}_{i+1}'
                actual, pos = moving['valve_'+name]
                assert actual == key and pos[0] == axis
                assert moving['tappet_'+name][1][0] == axis
                assert locations['valve_guide_'+name] == (axis, 0, HEAD_Z)
                assert graph['nodes'][f'{kind[0]}v_{i}'][0] == axis


@pytest.mark.parametrize('kind,diameter,stem', [('intake', 35.95, 6.98), ('exhaust', 31.45, 6.965)])
def test_valve_seating(kind, diameter, stem):
    body = valve(kind)
    assert body.val().BoundingBox().xlen == pytest.approx(diameter, abs=1e-5)
    section = body.section(15).val()
    assert section.BoundingBox().xlen == pytest.approx(stem, abs=1e-5)
    seat = valve_insert(kind)
    for lift in (0, 1, 7):
        face = placed(body, (0, 0, 1-lift))
        assert overlap(face, seat) <= .001
        if lift == 0:
            assert face.val().distance(seat.val()) < 1e-6
        else:
            assert face.val().distance(seat.val()) > 0


def test_head_hardware_step(tmp_path):
    parts = {**head_hardware(), **cover_shapes(), 'inlet': valve(), 'outlet': valve('exhaust'),
             'spring_outer': spring(), 'spring_inner': spring(inner=True)}
    for name, q in parts.items():
        path = str(tmp_path / (name+'.step'))
        cq.exporters.export(q, path)
        restored = cq.importers.importStep(path)
        for shape in (q, restored):
            assert shape.val().isValid() and len(shape.solids().vals()) == 1, name
        assert restored.val().Volume(tol=1e-9) == pytest.approx(q.val().Volume(tol=1e-9), rel=1e-6), name
