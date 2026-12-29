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
    nodes = {n['id'] for n in catalog['nodes'] if n['parent_id'] in {'assembly.gearbox','group.chassis'}}
    mapped = {k for p in catalog['parts'] if p['parent_id'] in nodes for k in p['mesh_keys']}
    parts = d.shapes(m)
    assert parts.keys() == d.COLORS.keys() == {k for k in mapped if not k.startswith('q02_')}
    assert len(parts) == 278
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
        # Both journals seat in the races even when the boots are hidden.
        shaft = parts[prefix+'halfshaft']
        for joint in ('inner_star','outer_star'):
            cv = parts[prefix+joint]
            assert shaft.val().distance(cv.val()) < 1e-5
            assert sum(f.geomType()=='SPHERE' for f in cv.val().Faces()) >= 6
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
const assert=require('node:assert/strict');
const close=(a,b,eps=1e-8)=>assert.ok(Math.abs(a-b)<eps,a+' != '+b);
const basis=shaftBasis(drive);
const controls={rpm:30,pedal:0,brake:false,coupled:true};
const init=g=>transmissionState(drive,g,30,0,false,true);
function step(state,seconds,changes={},delta=seconds*180){
 return stepTransmission(state,{...controls,...changes},seconds,delta);
}
// Every shaft must reproduce the existing locked CAD motion, including
// free gears, propshaft, reverse and both final drives. Preserve phase.
for(const [gear,rates] of Object.entries(drive.rates)){
 const s=init(gear),phases={};
 const motion=step(s,4);
 advanceTransmission(phases,basis,720,motion);
 for(const [key,rate] of Object.entries(rates)){
  const error=phases[key]-720*rate;
  close(error,360*Math.round(error/360));
 }
 if(gear==='3'){
  assert.notEqual(phases.awd_hub_left,0);
  close(phases.gear_free_3,phases.gear_sync_34);
 }
 if(gear==='N')continue;
 const previous=s.wheel;
 const free=step(s,.3,{pedal:1});
 assert.ok(Math.abs(s.wheel)<Math.abs(previous) && s.wheel*previous>0);
 close(s.input,s.wheel/rates.q02_right);
 close(free.input,free.wheel/rates.q02_right);
 close(free.rear,free.wheel);
}
// Stop the neutral input independently. Re-select a gear while rolling
// with pedal down: the wheel speed determines the input, not engine rpm.
const s=init('4');
assert.ok(engageGear(s,drive,'N'));
const rolling=step(s,5,{pedal:1});
assert.equal(s.input,0);
assert.ok(s.wheel>0 && rolling.input>0);
const p={};
advanceTransmission(p,basis,180,step(s,1,{pedal:1}));
assert.equal(p.clutch_disc,0);
assert.equal(p.gear_input,0);
assert.notEqual(p.clutch_disc,p.clutch_cover);
assert.notEqual(p.gear_sync_34,0);
assert.notEqual(p.q02_prop,0);
const road=s.wheel;
assert.ok(engageGear(s,drive,'2'));
assert.equal(s.wheel,road);
close(s.input,road/drive.rates['2'].q02_right);
assert.ok(s.input>30);
const fast=s.input;
step(s,.1,{pedal:.48});
assert.ok(s.input<fast && s.input>30);
step(s,3);
close(s.input,30);
assert.equal(engageGear(s,drive,'R'),false);
assert.equal(s.gear,'2');
step(s,2,{pedal:1,brake:true});
assert.equal(s.wheel,0);
assert.equal(s.input,0);
assert.ok(engageGear(s,drive,'R'));
step(s,.3,{pedal:.5});
assert.ok(s.input>0 && s.input<30 && s.wheel<0);
step(s,2);
close(s.input,30);
assert.ok(s.wheel<0);
assert.equal(engageGear(s,drive,'1'),false);
// Independent rear coast. The front axle and propshaft keep turning.
const uncoupled=init('R'),phases={};
step(uncoupled,30,{coupled:false});
assert.equal(uncoupled.rear,0);
advanceTransmission(phases,basis,25,step(uncoupled,25/180,{coupled:false}));
assert.equal(phases.awd_hub_left,0);
assert.ok(phases.q02_right<0 && phases.q02_prop<0);
// No hidden elapsed time or rotation of an open disc on manual scrubs.
const paused=init('1'),saved={...paused};
assert.deepEqual(step(paused,0,{pedal:1},45),{input:0,wheel:0,rear:0});
assert.deepEqual(saved,paused);
close(step(paused,0,{},-90).input,-90);
assert.equal(grip(0),1);
assert.equal(grip(CLUTCH_FREE),0);
assert.ok(grip(.25)>grip(.5) && grip(.5)>grip(.65));
const held=transmissionState(drive,'1',30,1,false,true);
step(held,2,{brake:true});
assert.equal(held.wheel,0);
step(held,2,{pedal:.7});
assert.equal(held.wheel,0);
step(held,.1);
assert.ok(held.input>0 && held.input<30);
step(held,1);
close(held.input,30);
const coastAt=fps=>{
 const state=init('2');let angle=0;
 for(let i=0;i<fps;i++)angle+=step(state,1/fps,{pedal:1}).input;
 return angle;
};
close(coastAt(10),coastAt(144),.05);
assert.equal(springFlex(drive,28),-2.4);
assert.equal(springFlex(drive,82),0);
assert.equal(springFlex(drive,96),.8);
assert.deepEqual(drive.shifts.N,{});
// The pedal pin and the moving clevis must coincide throughout travel.
{
 const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,a+' != '+b);
 const radius=drive.pedal[2]-drive.slider[2],length=drive.pedal[1]-drive.slider[1];
 let prev=0;
 for(let i=0;i<=100;i++){
  const p=i/100,q=clutchPose(drive,p),dx=k=>clutchShift(drive,k,q);
  const theta=q.angle*Math.PI/180,tilt=q.tilt*Math.PI/180;
  near(drive.slider[1]+q.dy+length*Math.cos(tilt),drive.pedal[1]+radius*Math.sin(theta));
  near(drive.slider[2]+length*Math.sin(tilt),drive.pedal[2]-radius*Math.cos(theta));
  assert.ok(q.stroke>=prev && q.stroke<=1);
  prev=q.stroke;
  assert.equal(dx('clutch_pressure')>0,p>CLUTCH_FREE);
  near(dx('clutch_pressure'),2*dx('clutch_disc'));
  for(const key of ['clutch_lining_front','clutch_lining_rear','clutch_hub'])near(dx(key),dx('clutch_disc'));
  near(dx('clutch_input'),0);
  near(springFlex(drive,28,q.stroke,q.lift),dx('clutch_bearing'));
  near(springFlex(drive,82,q.stroke,q.lift),0);
  near(springFlex(drive,96,q.stroke,q.lift),dx('clutch_pressure'));
 }
 const end=clutchPose(drive,1);
 near(end.tilt,drive.rod[0]);near(end.dy,drive.rod[1]);
 for(const [key,x] of Object.entries(drive.release)){
  near(clutchShift(drive,key,clutchPose(drive,0)),0);
  near(clutchShift(drive,key,end),x);
 }
}
"""
    subprocess.run(['node','-'], input=js, text=True, check=True)
