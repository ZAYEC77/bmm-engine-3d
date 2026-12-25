"""Cross-module checks of the installed Octavia II 4x4 drive and viewer."""
import json
import shutil
import subprocess

import cadquery as cq
import pytest

from models import build as m, clutch, clutch_control as control, drivetrain as d, front_drive as front
from models.collision_audit import overlap, scan


def test_installed_keys_and_pose_sources():
    catalog = json.loads((m.ROOT/'specs/bmm-parts.json').read_text())
    nodes = {n['id'] for n in catalog['nodes'] if n['parent_id'] == 'assembly.gearbox'}
    mapped = {k for p in catalog['parts'] if p['parent_id'] in nodes for k in p['mesh_keys']}
    parts = d.shapes(m)
    assert parts.keys() == d.COLORS.keys() == {k for k in mapped if not k.startswith('q02_')}
    assert len(parts) == 144
    assert all(q.val().isValid() and len(q.val().Solids()) == 1 for q in parts.values())
    assert set(d.motion(m)) <= mapped
    assert parts['clutch_input'].val().distance(parts['gear_input'].val()) < 1e-5
    assert overlap(parts['clutch_input'], parts['gear_input']) <= .001
    assert parts['gear_sync_12'].val().distance(parts['gear_free_1'].val()) < 1e-5
    # Both angle and centre must enter the transform, including -Y vs +X outputs.
    at = {k: (axis, angle) for k, axis, angle in d.positions(m, 720)}
    for key in ('q02_prop', 'left_inner_cv', 'right_wheel_hub', 'awd_hub_right'):
        pivot, angle = at[key]
        assert angle % 360 != 0
        point = cq.Vector(*pivot[0])
        marker = m.cyl(1, 3, point.toTuple())
        assert (d.rotate(marker, pivot, angle).val().Center()-point).Length < 1e-6
    assert at['q02_prop'] == at['gear_bevel_pinion'] == at['awd_input']
    assert at['q02_right'] == at['q02_flange']
    assert at['q02_right'][0] != at['right_wheel_hub'][0]


@pytest.mark.parametrize('gear,wheel', [
    ('N', 0), ('1', 13/49*16/62), ('2', 23/48*16/62),
    ('3', 34/45*16/62), ('4', 45/41*16/62), ('5', 41/37*20/62),
    ('6', 45/34*20/62), ('R', -13/36*14/23*20/62),
])
def test_power_path(gear, wheel):
    r = d.rates(m, gear)
    assert r['clutch_disc'] == r['gear_input'] == 1
    assert r['q02_prop'] == pytest.approx(wheel*27/17)
    for key in ('left_wheel_hub', 'right_wheel_hub', 'awd_hub_right', 'awd_hub_left'):
        assert r[key] == pytest.approx(wheel)
    released = d.rates(m, gear, engaged=False)
    assert released['clutch_cover'] == 1
    assert all(v == 0 for k, v in released.items() if k not in clutch.CRANK_KEYS)
    uncoupled = d.rates(m, gear, coupled=False)
    assert uncoupled['awd_friction'] == r['q02_prop']
    assert uncoupled['awd_cage'] == uncoupled['awd_hub_right'] == 0


def test_pedal_and_hydraulic_line(tmp_path):
    parts = control.shapes(m)
    for k, q in parts.items():
        path = str(tmp_path/(k+'.step'))
        cq.exporters.export(q, path)
        copy = cq.importers.importStep(path).val()
        assert copy.isValid() and len(copy.Solids()) == 1
        assert copy.Volume(tol=1e-8) == pytest.approx(q.val().Volume(tol=1e-8), rel=1e-6)
    line = parts['clutch_line']
    for end in (m.q_bleeder(), parts['clutch_master']):
        assert line.val().distance(end.val()) < 1e-5
        assert overlap(line, end) <= .001
    for neighbour in (m.q_case(), m.q_mount(), m.accessory_details.starter(m), m.air_filter_box()):
        assert line.val().distance(neighbour.val()) > .1
    for angle in (0, control.RELEASE/2, control.RELEASE):
        q = parts.copy()
        tilt, dy = control.linkage(angle)
        q['clutch_pedal'] = d.rotate(q['clutch_pedal'], (control.PIVOT, 'x'), angle)
        q['clutch_pushrod'] = d.rotate(q['clutch_pushrod'], (control.SLIDER, 'x'), tilt).translate((0, dy, 0))
        assert scan(q, {}, .001, static=True) == []
        assert q['clutch_pedal'].val().distance(q['clutch_pushrod'].val()) == pytest.approx(.1, abs=1e-5)


def test_front_drives():
    parts = front.shapes(m)
    assert scan(parts, {}, .001, static=True) == []
    for side, sign, _ in front.SIDES:
        flange = m.q_right_drive() if sign < 0 else m.q_flange()
        prefix = side+'_'
        hub = parts[prefix+'wheel_hub']
        y,z = m.Q_AXLE
        plane = m.FRAME_X + sign*(1541/2+50)
        assert hub.val().isInside((plane-sign, y+44, z-m.HUB_DROP))
        assert not hub.val().isInside((plane+sign, y+44, z-m.HUB_DROP))
        previous = flange
        for key in ('inner_cv','inner_boot','halfshaft','outer_boot','outer_cv','wheel_hub','hub_bolt'):
            part = parts[prefix+key]
            assert previous.val().distance(part.val()) < 1e-5, key
            assert overlap(previous, part) <= .001
            previous = part
        for i in range(1, 7):
            screw = parts[f'{prefix}cv_bolt_{i}']
            assert screw.val().distance(parts[prefix+'inner_cv'].val()) < 1e-5
            assert overlap(screw, flange) <= .001


@pytest.mark.skipif(not shutil.which('node'), reason='Requires Node.js')
def test_viewer_phase_and_shifts():
    source = (m.ROOT/'viewer/template.html').read_text()
    js = source.split('// BEGIN drivetrain kinematics')[1].split('// END drivetrain kinematics')[0]
    js += '\nconst drive='+json.dumps(d.payload(m))+';\n'
    js += """
const assert = require('node:assert/strict');
const p={}, rates=driveRates(drive,'3',true,true);
advanceTransmission(p,rates,720);
assert.notEqual(p.awd_hub_left,0);
assert.equal(p.gear_free_3,p.gear_sync_34);
const front=p.q02_right, back=p.awd_hub_left;
advanceTransmission(p,driveRates(drive,'R',true,false),25);
assert.equal(p.awd_hub_left,back);
assert.ok(p.q02_right>front);
const before=p.clutch_disc;
advanceTransmission(p,driveRates(drive,'2',false,true),15);
assert.equal(p.clutch_disc,before);
assert.notEqual(p.clutch_disc,p.clutch_cover);
assert.equal(springFlex(drive,28),-2.4);
assert.equal(springFlex(drive,82),0);
assert.equal(springFlex(drive,96),.8);
assert.deepEqual(drive.shifts.N,{});
"""
    subprocess.run(['node','-'], input=js, text=True, check=True)
