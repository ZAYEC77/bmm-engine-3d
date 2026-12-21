"""Assembly contacts and service interfaces for the estimated block ends."""
import cadquery as cq
import pytest

from models.build import (block, block_fittings, block_fitting_poses, crank,
                          crank_encoder, magnetic_track, cylinder_head, head_gasket, head_bolt,
                          CORE_SEATS, HEAD_DOWELS, core_plug, head_dowel)
from models.collision_audit import moving_poses, overlap, placed


def fit(a, b, clearance=0):
    assert overlap(a, b) <= .001
    assert a.val().distance(b.val()) == pytest.approx(clearance, abs=1e-5)


def test_end_stack():
    parts = block_fittings()
    casting, shaft = block(), crank()
    for side in ('front', 'rear'):
        cover = parts[side+'_sealing_flange']
        seal = parts[side+'_crank_seal']
        fit(cover, casting)
        fit(cover, seal)
        fit(seal, shaft, .12)
    sender = parts['engine_speed_sender']
    wheel = crank_encoder()
    fit(sender, parts['rear_sealing_flange'])
    fit(wheel, shaft)
    fit(wheel, magnetic_track())
    fit(magnetic_track(), sender, 1)
    fit(wheel, parts['rear_sealing_flange'], .3)


def test_block_instances_and_drive():
    poses = list(block_fitting_poses())
    assert len({name for _, name, _ in poses}) == len(poses) == 36
    for angle in (0, 47, 360, 719):
        transforms = {name:(pos, rot) for _, name, pos, rot in moving_poses({}, angle)}
        assert transforms['magnetic_track'] == transforms['crank_encoder'] == transforms['crankshaft']


def test_plugs_and_dowels():
    casting = block()
    for station in CORE_SEATS:
        fit(placed(core_plug(), station), casting)
    for x, y, z in HEAD_DOWELS:
        sleeve = placed(head_dowel(), (x, y, z))
        fit(sleeve, casting)
        fit(sleeve, head_gasket(), .2)
        fit(sleeve, cylinder_head(), .05)
        fit(sleeve, placed(head_bolt(), (x, y, 0)), .55)


def test_fittings_step_roundtrip(tmp_path):
    for key, part in dict(block_fittings(), crank_encoder=crank_encoder(), magnetic_track=magnetic_track()).items():
        path = str(tmp_path / (key+'.step'))
        cq.exporters.export(part, path)
        restored = cq.importers.importStep(path)
        assert len(restored.solids().vals()) == 1 and restored.val().isValid(), key
        assert restored.val().Volume(tol=1e-9) == pytest.approx(part.val().Volume(tol=1e-9), rel=1e-6), key


def test_open_jet_valve_stack():
    parts = block_fittings()
    spring, ball, body = (parts[k] for k in ('jet_spring', 'jet_ball', 'jet_pressure_valve'))
    fit(spring, body)
    fit(spring, ball)
    assert .15 < body.val().distance(ball.val()) < .61


def test_block_inventory_complete():
    import json
    from models.build import ROOT
    inventory = json.loads((ROOT / 'specs/bmm-parts.json').read_text())['parts']
    rows = [p for p in inventory if p['group'] == 'block']
    assert len(rows) == 34
    assert all(p['status'] == 'represented' and p['mesh_keys'] for p in rows)
